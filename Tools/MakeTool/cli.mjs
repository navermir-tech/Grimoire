#!/usr/bin/env node
// 메이크 툴 CLI — 서버 없이 데이터 · 리소스를 읽고 고친다(Claude 세션 · 사람 공용).
import { spawnSync } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'
import { ToolDir, readJson, writeFileAtomic } from './lib/config.mjs'
import { DataStore } from './lib/data.mjs'
import { callEngine, engineStatus, lastEventId, waitForReload } from './lib/engine.mjs'
import { ResourceIndex } from './lib/resources.mjs'

const Help = `메이크 툴 — node Tools/MakeTool/cli.mjs <일> …

데이터
  tables                              표 목록
  schema <표>                         열 · 종류 · 고를 수 있는 값 · 도움말
  show <표> [행 …]                    표를 훑거나 행을 자세히
  find <낱말 …> [--table 표]          모든 표에서 찾기
  refs <표> <행>                      이 행이 가리키는 것 · 이 행을 쓰는 곳
  check [표]                          검증(오류가 있으면 종료 코드 1)
쓰기 (값에 빈칸이 있으면 따옴표: Title="새 이름")
  set <표> <행> 열=값 …               고치기
  add <표> <새 행> 열=값 … [--after 행]
  delete <표> <행>      rename <표> <행> <새 이름>      move <표> <행> [--after 행]
  apply <파일.json | ->               여러 일을 한 번에([{type,table,row,values}, …])
  clone-quest <퀘스트> <새 이름> [--title 제목]   단계 · 목표 · 대사까지 통째로
  history      undo [id]
리소스
  res <낱말 …> [--kind image|gif|model|sound|asset] [--root art|docs|game|packs] [--class StaticMesh] [--sort new] [--limit n]
  res-info <경로>                     만든 에셋 · 쓰는 곳 · 문서 · QA
엔진 (이 체크아웃의 프로젝트를 연 에디터)
  engine [status | log | reload <표 …> | reimport <원본 경로> | save <에셋 …> | open <에셋>]
그 밖
  local add <폴더> --label 이름       저장소 밖 폴더를 리소스로(이 PC 에만, 게시 금지 표시)

옵션: --json | --text 출력 꼴(터미널이 아니면 JSON)  --rev 해시(schema 가 알려 준다) 읽은 뒤로 표가 바뀌었으면 쓰지 않기
      --dry 쓰지 않고 보기  --force 새 오류가 생겨도 저장`

const args = []
const options = {}
for (let i = 2; i < process.argv.length; i++) {
	const arg = process.argv[i]
	if (!arg.startsWith('--')) { args.push(arg); continue }
	const key = arg.slice(2)
	options[key] = ['json', 'text', 'dry', 'force', 'help'].includes(key) ? true : process.argv[++i]
}
const [command, ...rest] = args
const store = new DataStore()
// 터미널에서 사람이 보면 글, 다른 프로그램(Claude)이 읽으면 JSON
const json = options.json || (!options.text && !process.stdout.isTTY)
const print = (data, text) => console.log(json ? JSON.stringify(data) : text)
const cut = (text, n = 90) => { const flat = String(text ?? '').replace(/\s+/g, ' '); return flat.length > n ? flat.slice(0, n - 1) + '…' : flat }
const problemLine = (p) => `${p.level === 'error' ? '오류' : '주의'}  ${p.table}/${p.row || '-'} ${p.column}: ${p.message}`
const pairs = (list) => Object.fromEntries(list.map((item) => {
	const at = item.indexOf('=')
	if (at < 1) throw new Error(`「${item}」 — 열=값 꼴이어야 한다`)
	return [item.slice(0, at), item.slice(at + 1).replaceAll('\\n', '\n')]
}))
const need = (count, usage) => { if (rest.length < count) throw new Error(`쓰는 법: ${usage}`) }

async function write(ops) {
	const since = options.dry ? 0 : await lastEventId()
	const result = store.apply(ops, { who: 'CLI', force: options.force, dry: options.dry, revs: options.rev ? Object.fromEntries(ops.map((op) => [op.table, options.rev])) : {} })
	await report(result, since)
}

async function report(result, since) {
	const lines = [result.changed.length ? `${result.dry ? '(쓰지 않음) ' : ''}바뀐 표: ${result.changed.join(', ')}` : '바뀐 것 없음']
	for (const problem of result.problems ?? []) lines.push(problemLine(problem))
	if (!result.dry && result.reload.length) {
		const engine = await waitForReload(result.changed, since)
		lines.push(engine.done ? `엔진: ${engine.events.map((e) => e.text).join(' / ')}` : engine.online ? '엔진: 켜져 있지만 아직 다시 읽지 않았다(engine log 로 본다)' : '엔진: 꺼짐 — 다음에 켤 때 반영된다')
		result.engine = engine
	}
	print(result, lines.join('\n'))
}

const Commands = {
	tables() {
		const tables = store.listTables().map(({ name }) => ({ name, rows: store.getTable(name).rows.length, ...store.getSchema(name) }))
		print(tables.map(({ columns, ...t }) => t), tables.map((t) => `${t.name.padEnd(20)} ${String(t.rows).padStart(4)}행  ${t.label}${t.unused ? `  — ${t.unused}` : ''}`).join('\n'))
	},
	schema() {
		need(1, 'schema <표>')
		const schema = { ...store.getSchema(rest[0]), rev: store.getTable(rest[0]).rev }
		print(schema, [`${schema.label} (${schema.file}) 다시 읽기: ${schema.reload.join(' · ') || '없음'}`, ...schema.columns.map((c) => `  ${c.name} [${c.values ? c.values.map((v) => v.name).join('|') : c.type}]${c.required ? ' 필수' : ''}${c.ref ? ` → ${c.ref}` : ''}${c.grammar ? ` 문법 ${c.grammar}` : ''}  ${c.label === c.name ? '' : c.label} ${cut(c.help, 140)}`)].join('\n'))
	},
	show() {
		need(1, 'show <표> [행 …]')
		const [name, ...ids] = rest
		const schema = store.getSchema(name)
		if (!ids.length) {
			const rows = store.getTable(name).rows
			return print(rows.map((r) => r.values), rows.map((r) => `${r.id}  ${cut(schema.title ? r.values[schema.title] : Object.values(r.values).slice(1).filter(Boolean).join(' · '))}`).join('\n'))
		}
		const rows = ids.map((id) => store.getRow(name, id))
		print(rows.map((r) => r.values), rows.map((r) => `■ ${name}/${r.id}\n` + schema.columns.filter((c) => r.values[c.name] !== '').map((c) => `  ${c.name} = ${r.values[c.name]}`).join('\n')).join('\n'))
	},
	find() {
		need(1, 'find <낱말 …>')
		const hits = store.search(rest.join(' '), { table: options.table })
		print(hits, hits.slice(0, 60).map((h) => `${h.table}/${h.row}  ${h.column}: ${cut(h.value)}`).join('\n') || '없음')
	},
	refs() {
		need(2, 'refs <표> <행>')
		const out = store.outgoing(...rest)
		const into = store.incoming(...rest)
		print({ out, in: into }, [`가리키는 것 ${out.length}`, ...out.map((r) => `  ${r.column} → ${r.table}/${r.id}`), `쓰는 곳 ${into.length}`, ...into.map((r) => `  ${r.table}/${r.row} ${r.column}  ${cut(r.title, 60)}`)].join('\n'))
	},
	check() {
		const problems = rest[0] ? store.validateTable(rest[0]) : store.validateAll()
		const errors = problems.filter((p) => p.level === 'error').length
		print(problems, [...problems.map(problemLine), `오류 ${errors} · 주의 ${problems.length - errors}`].join('\n'))
		if (errors) process.exitCode = 1
	},
	set() { need(3, 'set <표> <행> 열=값 …'); return write([{ type: 'set', table: rest[0], row: rest[1], values: pairs(rest.slice(2)) }]) },
	add() { need(2, 'add <표> <새 행> 열=값 …'); return write([{ type: 'add', table: rest[0], row: rest[1], values: pairs(rest.slice(2)), after: options.after }]) },
	delete() { need(2, 'delete <표> <행>'); return write([{ type: 'delete', table: rest[0], row: rest[1] }]) },
	rename() { need(3, 'rename <표> <행> <새 이름>'); return write([{ type: 'rename', table: rest[0], row: rest[1], to: rest[2] }]) },
	move() { need(2, 'move <표> <행> --after 행'); return write([{ type: 'move', table: rest[0], row: rest[1], after: options.after }]) },
	apply() { need(1, 'apply <파일.json | ->'); return write(JSON.parse(fs.readFileSync(rest[0] === '-' ? 0 : rest[0], 'utf8'))) },
	'clone-quest'() { need(2, 'clone-quest <퀘스트> <새 이름>'); return write(store.cloneQuest(rest[0], rest[1], options.title)) },
	history() {
		const list = store.listHistory()
		print(list, list.map((h) => `${h.id}  ${h.who}  ${cut(h.summary.join(' · '), 120)}`).join('\n') || '없음')
	},
	async undo() { const since = await lastEventId(); await report(store.undo(rest[0], { who: 'CLI' }), since) },
	res() {
		const found = new ResourceIndex().search({ q: rest.join(' '), kind: options.kind, root: options.root, cls: options.class, sort: options.sort, limit: Number(options.limit ?? 40) })
		print(found, [`${found.total}개`, ...found.items.map((i) => `${i.localOnly ? '[로컬 전용] ' : ''}${i.path ?? i.id}  ${i.class ?? ''} ${(i.size / 1024).toFixed(0)} KB  ${new Date(i.mtime).toLocaleDateString('sv')}`)].join('\n'))
	},
	'res-info'() {
		need(1, 'res-info <경로>')
		const info = new ResourceIndex().build().detail(rest[0])
		if (!info) throw new Error(`「${rest[0]}」 가 없다`)
		info.rows = store.rowsUsing(info.packages, info.path)
		const section = (title, list, line) => (list?.length ? [`${title} ${list.length}`, ...list.slice(0, 15).map((x) => '  ' + line(x))] : [])
		print(info, [`${info.path ?? info.id}  ${info.class ?? info.kind} ${(info.size / 1048576).toFixed(2)} MB${info.localOnly ? '  [로컬 전용 · 게시 금지]' : ''}`,
			...section('이 원본으로 만든 에셋', info.made, (x) => `${x.package} ${x.class ?? ''}`), ...section('원본', info.sources, (x) => x.path + (x.missing ? ' (없음)' : '')),
			...section('쓰는 표의 줄', info.rows, (x) => `${x.table}/${x.row} ${x.column}`), ...section('쓰는 곳', info.usedBy, (x) => x), ...section('나오는 문서 · 스크립트', info.docs, (x) => x), ...section('관련 있을 수 있는 QA', info.qa, (x) => `${x.result} ${x.id} ${cut(x.text, 100)}`)].join('\n'))
	},
	async engine() {
		const [what = 'status', ...list] = rest
		if (what === 'status') {
			const status = await engineStatus()
			return print(status, status.online ? (status.busy ? `켜짐(바쁨): ${status.message}` : `켜짐 · 맵 ${status.map}${status.playing ? ' · 플레이 중' : ''} · 저장 안 된 에셋 ${status.dirty.length} · 살피는 원본 ${status.sources}`) : '꺼짐')
		}
		if (what === 'log') {
			const events = await callEngine('/events', { since: 0 })
			return print(events, events.slice(-30).map((e) => `${new Date(e.time * 1000).toLocaleTimeString('sv')}  ${e.text}`).join('\n'))
		}
		const bodies = { reload: { tables: list }, reimport: { source: list[0] }, save: { assets: list }, open: { asset: list[0], open: true } }
		if (!bodies[what]) throw new Error('engine status | log | reload | reimport | save | open')
		print(await callEngine(what === 'open' ? '/browse' : `/${what}`, bodies[what]), '에디터에 맡겼다(engine log 로 결과를 본다)')
	},
	local() {
		if (rest[0] !== 'add' || !rest[1]) throw new Error('local add <폴더> --label 이름')
		const file = path.join(ToolDir, 'local.config.json')
		const local = readJson(file, {})
		const dir = path.resolve(rest[1])
		if (!fs.statSync(dir, { throwIfNoEntry: false })?.isDirectory()) throw new Error(`폴더가 없다: ${dir}`)
		local.folders = [...(local.folders ?? []).filter((f) => f.path !== dir), { id: `local${(local.folders?.length ?? 0) + 1}`, label: options.label ?? path.basename(dir), path: dir }]
		writeFileAtomic(file, JSON.stringify(local, null, '\t') + '\n')
		console.log(`${file} 에 적었다(git 에 안 올라간다)`)
	},
	serve() { process.exitCode = spawnSync(process.execPath, [path.join(ToolDir, 'server.mjs')], { stdio: 'inherit' }).status },
}

try {
	if (!Commands[command] || options.help) console.log(Help)
	else await Commands[command]()
} catch (error) {
	if (json) console.log(JSON.stringify({ error: error.message, problems: error.problems, stale: error.stale }))
	else console.error(error.message)
	if (!json) for (const problem of error.problems ?? []) console.error('  ' + problemLine(problem))
	if (error.problems && !json) console.error('그래도 저장하려면 --force')
	if (!error.isUserError && process.env.DEBUG) console.error(error)
	process.exitCode = 1
}
