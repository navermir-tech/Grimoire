# 메이크 툴의 엔진 다리 — 표 · 리소스 원본이 바뀌면 떠 있는 에디터에 바로 반영한다.
#
#   감시 스레드: 파일의 바뀐 시각만 본다(언리얼 함수를 부르지 않는다).
#   메인 스레드: 슬레이트 틱에서 할 일을 하나씩 꺼내 한다(언리얼 함수는 여기서만).
#   창구: 127.0.0.1 의 HTTP. 열쇠는 Saved/MakeTool/engine.json 에 있고 켤 때마다 바뀐다.
#
# 설정은 Tools/MakeTool/config.json 의 engine, 표마다의 다시 읽기 명령은 schema.json 의 reload.
import hashlib
import json
import os
import queue
import re
import secrets
import threading
import time
import traceback

import unreal

ROOT = os.path.normpath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
TOOL_DIR = os.path.join(ROOT, 'Tools', 'MakeTool')
SAVED_DIR = os.path.join(ROOT, 'Saved', 'MakeTool')
INFO_FILE = os.path.join(SAVED_DIR, 'engine.json')

# 다시 가져올 수 있는 에셋. 메시를 먼저 — 같은 원본의 텍스처가 뒤따른다.
REIMPORT_CLASSES = ['StaticMesh', 'SkeletalMesh', 'Texture2D', 'SoundWave']


def read_json(path, fallback):
    try:
        with open(path, encoding='utf-8') as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return fallback


def mtime(path):
    try:
        return os.stat(path).st_mtime_ns
    except OSError:
        return 0


def file_md5(path):
    digest = hashlib.md5()
    with open(path, 'rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


class Bridge:
    def __init__(self):
        self.jobs = queue.Queue()          # 메인 스레드에서 할 일 (함수, 받을 곳)
        self.events = []                   # 툴에 보여 줄 기록
        self.event_id = 0
        self.lock = threading.Lock()
        self.running = True
        self.token = secrets.token_hex(16)
        self.sources = {}                  # 원본 절대 경로 → [{'asset','class','md5','file'}]
        self.sources_dirty = True
        self.importing = {}                # 다시 가져오는 중인 에셋 → 시작 시각
        self.imported_md5 = {}             # 이번에 다시 가져온 원본의 지문(저장 전이라 등록부에는 옛 값이 남는다)
        self.tick_handle = None
        self.server = None
        self.load_config()

    def load_config(self):
        config = read_json(os.path.join(TOOL_DIR, 'config.json'), {})
        self.engine = config.get('engine', {})
        self.data_dir = os.path.join(ROOT, *config.get('dataDir', 'Content/Grimoire/Data').split('/'))
        self.tables = read_json(os.path.join(TOOL_DIR, 'schema.json'), {}).get('tables', {})

    # ── 기록 ──

    def log(self, kind, text, **extra):
        with self.lock:
            self.event_id += 1
            self.events.append(dict(id=self.event_id, time=time.time(), kind=kind, text=text, **extra))
            del self.events[:-300]
        (unreal.log_warning if kind == 'error' else unreal.log)('[MakeTool] ' + text)

    # ── 메인 스레드 ──

    def tick(self, _delta):
        try:
            work, reply = self.jobs.get_nowait()
        except queue.Empty:
            return
        try:
            reply['value'] = work()
        except Exception as error:
            reply['error'] = str(error) or type(error).__name__
            unreal.log_warning('[MakeTool] ' + traceback.format_exc())
        reply['done'].set()

    def post(self, work):
        """메인 스레드에 맡기고 기다리지 않는다."""
        reply = {'done': threading.Event()}
        self.jobs.put((work, reply))
        return reply

    def call(self, work, timeout=60.0):
        """메인 스레드에서 하고 답을 받는다(다른 스레드에서만 부른다)."""
        reply = self.post(work)
        if not reply['done'].wait(timeout):
            raise RuntimeError('에디터가 바빠 %d초 안에 답하지 못했다' % timeout)
        if 'error' in reply:
            raise RuntimeError(reply['error'])
        return reply['value']

    # ── 하는 일 (모두 메인 스레드에서) ──

    def world(self):
        editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        return editor.get_game_world() or editor.get_editor_world()

    def is_playing(self):
        return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world() is not None

    def console(self, command):
        allowed = self.engine.get('consoleAllow', ['Grim.'])
        if not any(command.startswith(prefix) for prefix in allowed):
            raise RuntimeError('허용한 명령이 아니다: %s' % command)
        unreal.SystemLibrary.execute_console_command(self.world(), command)

    def reload_tables(self, names, changed_at=None):
        commands = []
        for name in names:
            for command in self.tables.get(name, {}).get('reload', []):
                if command not in commands:
                    commands.append(command)
        if not commands:
            self.log('table', '%s 표가 바뀌었다 — 다시 읽기 명령이 없어 아직 반영되지 않았다(플레이나 에디터를 다시 시작한다)' % ', '.join(names), tables=names)
            return commands
        started = time.perf_counter()
        for command in commands:
            self.console(command)
        elapsed = time.perf_counter() - started
        extra = {'since_change': round(time.time() - changed_at, 3)} if changed_at else {}
        self.log('table', '%s 표를 다시 읽었다 (%s)%s' % (', '.join(names), ' · '.join(commands), ' — 파일이 바뀌고 %.2f초' % extra['since_change'] if extra else ''),
                 tables=names, commands=commands, seconds=round(elapsed, 3), playing=self.is_playing(), **extra)
        return commands

    def scan_sources(self):
        """에셋마다 적힌 원본 파일을 모은다(에셋을 불러오지 않고 등록부에서)."""
        registry = unreal.AssetRegistryHelpers.get_asset_registry()
        sources = {}
        content = os.path.normpath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()))
        for data in registry.get_assets_by_path('/Game/Grimoire', recursive=True):
            class_name = str(data.asset_class_path.asset_name)
            if class_name not in REIMPORT_CLASSES:
                continue
            info = data.get_tag_value('AssetImportData')
            if not info:
                continue
            try:
                entries = json.loads(str(info))
            except ValueError:
                continue
            package = str(data.package_name)
            file = os.path.join(content, *package[len('/Game/'):].split('/')) + '.uasset'
            for entry in entries:
                relative = entry.get('RelativeFilename', '')
                if not relative:
                    continue
                path = relative if os.path.isabs(relative) else os.path.join(os.path.dirname(file), relative)
                path = os.path.normcase(os.path.normpath(path))
                sources.setdefault(path, []).append({'asset': package, 'class': class_name, 'md5': entry.get('FileMD5', ''), 'file': file})
        for assets in sources.values():
            assets.sort(key=lambda a: REIMPORT_CLASSES.index(a['class']))
        self.sources = sources
        # 에디터를 막 켰을 때는 목록이 덜 찼다 — 다 읽힐 때까지 다시 센다
        self.sources_dirty = registry.is_loading_assets()
        return len(sources)

    def reimport(self, packages, source=None, changed_at=None):
        manager = unreal.InterchangeManager.get_interchange_manager_scripted()
        started = []
        for package in packages:
            asset = unreal.load_asset(package)
            if not asset:
                self.log('error', '에셋을 열 수 없다: %s' % package)
                continue
            parameters = unreal.ImportAssetParameters()
            parameters.set_editor_property('is_automated', True)
            parameters.on_asset_done.bind_callable(self.on_reimported)
            self.importing[package] = {'at': time.perf_counter(), 'changed_at': changed_at, 'source': source}
            if manager.scripted_reimport_asset_async(asset, parameters):
                started.append(package)
            else:
                self.importing.pop(package, None)
                self.log('error', '다시 가져오지 못했다: %s — 에디터에서 원본 경로를 확인한다' % package, assets=[package])
        return started

    def on_reimported(self, asset):
        if not asset:
            return
        package = str(asset.get_outermost().get_name())
        state = self.importing.pop(package, None)
        self.sources_dirty = True
        if not state:
            return
        text = '%s 를 다시 가져왔다' % package.rsplit('/', 1)[-1]
        extra = {'seconds': round(time.perf_counter() - state['at'], 3)}
        if state['changed_at']:
            extra['since_change'] = round(time.time() - state['changed_at'], 3)
            text += ' — 파일이 바뀌고 %.2f초' % extra['since_change']
        self.log('reimport', text + '. 아직 저장 전이다', assets=[package], source=state['source'], **extra)

    def dirty_packages(self):
        library = unreal.EditorLoadingAndSavingUtils
        return [str(p.get_name()) for p in list(library.get_dirty_content_packages()) + list(library.get_dirty_map_packages())]

    def status(self):
        editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        world = editor.get_editor_world() or editor.get_game_world()
        return {
            'root': ROOT.replace('\\', '/'), 'pid': os.getpid(), 'engine': unreal.SystemLibrary.get_engine_version(),
            'map': re.sub(r'/UEDPIE_\d+_', '/', str(world.get_outermost().get_name())) if world else '', 'playing': self.is_playing(),
            'dirty': self.dirty_packages(), 'sources': len(self.sources), 'importing': list(self.importing),
            'autoReimport': bool(self.engine.get('autoReimport', True)),
        }

    def save(self, packages):
        dirty = set(self.dirty_packages())
        saved = []
        for package in packages:
            if package not in dirty:
                continue
            if package.startswith('/Game/Grimoire/Maps/'):
                raise RuntimeError('맵은 여기서 저장하지 않는다: %s' % package)
            if unreal.EditorAssetLibrary.save_asset(package, only_if_is_dirty=True):
                saved.append(package)
        self.log('save', '에셋 %d개를 저장했다' % len(saved), assets=saved)
        return saved

    def browse(self, package, open_editor=False):
        if not unreal.EditorAssetLibrary.does_asset_exist(package):
            raise RuntimeError('에셋이 없다: %s' % package)
        unreal.EditorAssetLibrary.sync_browser_to_objects([package])
        if open_editor:
            unreal.get_editor_subsystem(unreal.AssetEditorSubsystem).open_editor_for_assets([unreal.load_asset(package)])
        return package

    # ── 감시 스레드 ──

    def table_files(self):
        found = {}
        for directory, _, names in os.walk(self.data_dir):
            for name in names:
                if name.endswith('.csv'):
                    path = os.path.join(directory, name)
                    found[path] = mtime(path)
        return found

    def watch(self):
        tables = self.table_files()
        configs = {os.path.join(TOOL_DIR, n): mtime(os.path.join(TOOL_DIR, n)) for n in ('config.json', 'schema.json')}
        times = {}
        asset_times = {}
        pending = {}
        next_source = 0.0
        while self.running:
            time.sleep(self.engine.get('tablePollSeconds', 0.5))
            try:
                if any(mtime(path) != old for path, old in configs.items()):
                    configs = {path: mtime(path) for path in configs}
                    self.load_config()
                now = self.table_files()
                changed = [path for path, stamp in now.items() if tables.get(path) != stamp]
                tables = now
                if changed:
                    names = [os.path.splitext(os.path.basename(path))[0] for path in changed]
                    changed_at = max(now[path] for path in changed) / 1e9
                    self.post(lambda names=names, at=changed_at: self.reload_tables(names, at))

                if time.monotonic() < next_source:
                    continue
                next_source = time.monotonic() + self.engine.get('sourcePollSeconds', 2.0)
                # 끝났다는 소식이 안 오는 일(취소 · 실패)이 있어도 살피기는 이어진다
                for package, state in list(self.importing.items()):
                    if time.perf_counter() - state['at'] > 120:
                        self.importing.pop(package, None)
                        self.log('error', '%s 를 다시 가져오는 일이 끝나지 않았다 — 에디터의 출력 로그를 본다' % package.rsplit('/', 1)[-1], assets=[package])
                if self.sources_dirty and not self.importing:
                    self.call(self.scan_sources)
                for path, assets in list(self.sources.items()):
                    stamp = mtime(path)
                    if not stamp:
                        continue
                    if path not in times:
                        times[path] = stamp
                        asset_times[path] = {a['file']: mtime(a['file']) for a in assets}
                    elif times[path] != stamp:
                        # 다 쓸 때까지 한 번 더 기다린다(큰 GLB 는 쓰는 데 시간이 걸린다)
                        if pending.get(path) != stamp:
                            pending[path] = stamp
                            next_source = 0.0
                            continue
                        pending.pop(path, None)
                        times[path] = stamp
                        self.source_changed(path, assets, asset_times.get(path, {}), stamp)
                        asset_times[path] = {a['file']: mtime(a['file']) for a in assets}
            except Exception as error:
                self.log('error', '감시 중 오류: %s' % error)
                time.sleep(2.0)

    def source_changed(self, path, assets, old_times, stamp):
        short = os.path.relpath(path, os.path.normcase(ROOT)).replace('\\', '/')
        if any(mtime(a['file']) != old_times.get(a['file'], mtime(a['file'])) for a in assets):
            self.log('source', '%s — 에셋 파일도 함께 바뀌어(병합 등) 다시 가져오지 않았다' % short, source=short)
            return
        digest = file_md5(path)
        targets = [a['asset'] for a in assets if self.imported_md5.get(a['asset'], a['md5'].lower()) != digest]
        if not targets:
            return
        excluded = any(short.startswith(prefix.lower()) for prefix in self.engine.get('autoReimportExclude', []))
        if excluded or not self.engine.get('autoReimport', True):
            self.log('source', '%s 가 바뀌었다 — 자동으로 가져오지 않는 폴더다. 툴의 「다시 가져오기」로 한다' % short, source=short, assets=targets)
            return
        self.imported_md5.update({target: digest for target in targets})
        self.post(lambda: self.reimport(targets, short, stamp / 1e9))

    # ── 창구 ──

    def route(self, path, body):
        if path == '/status':
            return self.call(self.status, 10.0)
        if path == '/events':
            with self.lock:
                return [e for e in self.events if e['id'] > int(body.get('since', 0))]
        if path == '/reload':
            return self.call(lambda: self.reload_tables(body['tables']))
        if path == '/console':
            return self.call(lambda: self.console(body['command']))
        if path == '/reimport':
            if body.get('source'):
                self.call(self.scan_sources)
                key = os.path.normcase(os.path.normpath(os.path.join(ROOT, body['source'])))
                targets = [a['asset'] for a in self.sources.get(key, [])]
                if not targets:
                    raise RuntimeError('이 원본으로 만든 에셋이 없다: %s' % body['source'])
            else:
                targets = body['assets']
            return self.call(lambda: self.reimport(targets, body.get('source')))
        if path == '/save':
            return self.call(lambda: self.save(body['assets']))
        if path == '/browse':
            return self.call(lambda: self.browse(body['asset'], body.get('open', False)))
        raise KeyError(path)

    def make_server(self):
        import http.server  # 읽는 데 오래 걸려 시작을 늦추지 않게 따로 도는 스레드에서
        bridge = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                if self.headers.get('X-Grim-Token') != bridge.token:
                    return self.answer(403, {'error': '열쇠가 다르다'})
                try:
                    length = int(self.headers.get('Content-Length') or 0)
                    body = json.loads(self.rfile.read(length) or b'{}')
                    self.answer(200, {'value': bridge.route(self.path, body)})
                except KeyError as error:
                    self.answer(404, {'error': '없는 일: %s' % error})
                except Exception as error:
                    self.answer(500, {'error': str(error)})

            def answer(self, code, data):
                payload = json.dumps(data, ensure_ascii=False).encode('utf-8')
                self.send_response(code)
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.send_header('Content-Length', str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *args):
                pass

        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        server.daemon_threads = True
        return server

    def start(self):
        self.tick_handle = unreal.register_slate_post_tick_callback(self.tick)
        threading.Thread(target=self.serve, name='GrimMakeToolHttp', daemon=True).start()
        threading.Thread(target=self.watch, name='GrimMakeToolWatch', daemon=True).start()
        unreal.register_python_shutdown_callback(self.stop)

    def serve(self):
        self.server = self.make_server()
        os.makedirs(SAVED_DIR, exist_ok=True)
        with open(INFO_FILE, 'w', encoding='utf-8') as handle:
            json.dump({'port': self.server.server_address[1], 'token': self.token, 'pid': os.getpid(), 'started': time.time()}, handle)
        self.log('start', '메이크 툴 다리를 켰다 (127.0.0.1:%d)' % self.server.server_address[1])
        self.server.serve_forever()

    def stop(self):
        self.running = False
        if self.tick_handle:
            unreal.unregister_slate_post_tick_callback(self.tick_handle)
            self.tick_handle = None
        if self.server:
            self.server.shutdown()
            self.server = None
        if read_json(INFO_FILE, {}).get('token') == self.token:
            os.remove(INFO_FILE)


_bridge = None


def skip_reason():
    """사람이 쓰는 에디터에서만 켠다. 커맨드렛 · 자동화 · 스크립트 실행은 건드리지 않는다(-GrimMakeTool 로 켤 수 있다).
    끄기: 환경 변수 GRIM_MAKETOOL=0, 또는 Tools/MakeTool/local.config.json 에 {"engine": {"enabled": false}}"""
    if os.environ.get('GRIM_MAKETOOL') == '0':
        return 'GRIM_MAKETOOL=0'
    if read_json(os.path.join(TOOL_DIR, 'local.config.json'), {}).get('engine', {}).get('enabled') is False:
        return 'local.config.json 에서 끔'
    line = unreal.SystemLibrary.get_command_line().lower()
    if '-grimmaketool' in line:
        return None
    words = ('-run=', '-unattended', '-executepythonscript', '-game', '-server', '-nullrhi', 'automation runtests')
    return next((word for word in words if word in line), None)


def start():
    global _bridge
    if _bridge:
        return
    reason = skip_reason()
    if reason:
        unreal.log('[MakeTool] 켜지 않았다 (%s)' % reason)
        return
    started = time.perf_counter()
    _bridge = Bridge()
    _bridge.start()
    unreal.log('[MakeTool] 켜는 데 %.0f ms' % ((time.perf_counter() - started) * 1000))


def stop():
    global _bridge
    if _bridge:
        _bridge.stop()
        _bridge = None
