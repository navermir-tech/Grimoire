// 리소스 색인 — 폴더를 훑어 목록을 만들고, 누가 쓰는지 · 어느 문서와 QA 에 나오는지 찾는다. 읽기만 한다.
import fs from 'node:fs'
import path from 'node:path'
import { Root, SavedDir, isInside, loadConfig, readJson, toPosix, writeFileAtomic } from './config.mjs'
import { readAsset } from './uasset.mjs'

const CacheFile = path.join(SavedDir, 'assets.json')
const CacheVersion = 3

export class ResourceIndex {
	constructor(config = loadConfig()) {
		this.config = config
		this.kindOf = new Map(Object.entries(config.resources.kinds).flatMap(([kind, exts]) => exts.map((e) => [e, kind])))
		this.items = null
		this.excluded = (config.resources.exclude ?? []).map(globPattern)
	}

	// ── 훑기 ──

	build() {
		const skip = new Set(this.config.resources.skipDirs)
		const items = []
		for (const root of this.config.resources.roots) {
			const exclude = new Set(root.exclude ?? [])
			const visit = (dir, rel) => {
				let entries
				try { entries = fs.readdirSync(dir, { withFileTypes: true }) } catch { return }
				for (const entry of entries) {
					const relPath = rel ? `${rel}/${entry.name}` : entry.name
					// 정션 · 링크는 따라가지 않는다
					if (entry.isSymbolicLink() || this.excluded.some((p) => p.test(relPath) || p.test(`${relPath}/`))) continue
					if (entry.isDirectory()) {
						if (!skip.has(entry.name) && !(rel === '' && exclude.has(entry.name))) visit(path.join(dir, entry.name), relPath)
						continue
					}
					const ext = path.extname(entry.name).slice(1).toLowerCase()
					const kind = this.kindOf.get(ext)
					if (!kind || (rel === '' && root.exclude)) continue
					const stat = fs.statSync(path.join(dir, entry.name), { throwIfNoEntry: false })
					if (!stat) continue
					items.push({
						id: `${root.id}:${relPath}`, root: root.id, name: entry.name, folder: rel, kind, ext, size: stat.size, mtime: Math.round(stat.mtimeMs),
						path: root.external ? null : `${root.path}/${relPath}`, ...(root.localOnly ? { localOnly: true } : {}), file: path.join(dir, entry.name),
					})
				}
			}
			visit(root.dir, '')
		}
		this.items = items
		this.byId = new Map(items.map((item) => [item.id, item]))
		this.texts = null
		this.readAssets()
		return this
	}

	ensure() { return this.items ? this : this.build() }

	/** 우리 에셋과 마켓 팩의 머리를 읽는다. 바뀐 파일만 다시 본다. */
	readAssets() {
		const cache = readJson(CacheFile, {})
		const old = cache.version === CacheVersion ? cache.files : {}
		const files = {}
		const placed = []
		// 맵에 놓인 액터는 파일이 따로 있다(__ExternalActors__/<맵>/…) — 「어느 맵에 놓였나」를 위해 같이 본다
		const actorRoot = path.join(Root, 'Content', '__ExternalActors__')
		if (fs.existsSync(actorRoot)) {
			for (const rel of fs.readdirSync(actorRoot, { recursive: true })) {
				if (!String(rel).endsWith('.uasset')) continue
				const file = path.join(actorRoot, String(rel))
				const map = toPosix(String(rel)).split('/').slice(0, -3).join('/')
				placed.push({ file, package: `/Game/${map}` })
			}
		}
		const assets = this.items.filter((item) => item.kind === 'asset')
		for (const item of assets) item.package = '/Game/' + (item.root === 'packs' ? '' : 'Grimoire/') + `${item.folder ? item.folder + '/' : ''}${item.name.replace(/\.\w+$/, '')}`
		const all = [...assets.map((item) => ({ file: item.file, item })), ...placed]
		for (const entry of all) {
			const stat = entry.item ? { size: entry.item.size, mtimeMs: entry.item.mtime } : fs.statSync(entry.file)
			const stamp = `${stat.size}-${Math.round(stat.mtimeMs)}`
			const key = entry.file
			const info = old[key]?.stamp === stamp ? old[key] : { stamp, ...this.tryRead(entry.file) }
			files[key] = info
			if (entry.item) Object.assign(entry.item, { class: info.class || classByName(entry.item.name), sources: info.sources, deps: info.deps, ...(info.lfs ? { lfs: true } : {}) })
			else entry.deps = info.deps
		}
		writeFileAtomic(CacheFile, JSON.stringify({ version: CacheVersion, files }))

		this.madeFrom = new Map()
		this.usedBy = new Map()
		const push = (map, key, value) => { const list = map.get(key); if (!list) map.set(key, [value]); else if (!list.includes(value)) list.push(value) }
		for (const item of assets) {
			for (const source of item.sources ?? []) push(this.madeFrom, this.sourceKey(source), item.id)
			for (const dep of item.deps ?? []) if (dep !== item.package) push(this.usedBy, dep, item.package)
		}
		for (const actor of placed) for (const dep of actor.deps ?? []) if (dep !== actor.package) push(this.usedBy, dep, actor.package)
	}

	tryRead(file) {
		try { return readAsset(file) } catch { return { class: '', sources: [], deps: [] } }
	}

	/** 다른 체크아웃에서 가져왔어도 같은 원본으로 보게 저장소 기준 경로로 맞춘다. */
	sourceKey(file) {
		const posix = toPosix(path.normalize(file)).toLowerCase()
		const at = posix.search(/\/(art|docs|content)\//)
		return at >= 0 ? posix.slice(at + 1) : posix
	}

	// ── 찾기 ──

	search({ q = '', kind = '', root = '', folder = '', cls = '', sort = 'name', offset = 0, limit = 60 } = {}) {
		this.ensure()
		const aliases = this.getAliases()
		const words = q.toLowerCase().split(/\s+/).filter(Boolean).map((word) => {
			const alias = Object.entries(aliases).find(([name]) => name.toLowerCase() === word)
			return alias ? [word, ...[alias[1]].flat().map((a) => a.toLowerCase())] : [word]
		})
		const flat = (text) => text.toLowerCase().replace(/[-_ ]/g, '')
		let found = this.items.filter((item) => {
			if (kind && item.kind !== kind) return false
			if (root && item.root !== root) return false
			if (cls && item.class !== cls) return false
			if (folder && item.folder !== folder && !item.folder.startsWith(folder + '/')) return false
			if (!words.length) return true
			const text = `${item.folder}/${item.name} ${item.class ?? ''}`.toLowerCase()
			const plain = flat(text)
			return words.every((options) => options.some((w) => text.includes(w) || plain.includes(flat(w))))
		})
		const compare = { name: (a, b) => a.name.localeCompare(b.name, 'ko', { numeric: true }), new: (a, b) => b.mtime - a.mtime, size: (a, b) => b.size - a.size }[sort] ?? (() => 0)
		found = found.sort(compare)
		return { total: found.length, items: found.slice(offset, offset + limit).map(publicItem) }
	}

	folders() {
		this.ensure()
		return this.config.resources.roots.map((root) => {
			const counts = new Map()
			let total = 0
			for (const item of this.items) {
				if (item.root !== root.id) continue
				total++
				const parts = item.folder.split('/').filter(Boolean)
				for (let depth = 1; depth <= Math.min(parts.length, 3); depth++) {
					const key = parts.slice(0, depth).join('/')
					counts.set(key, (counts.get(key) ?? 0) + 1)
				}
			}
			return { id: root.id, label: root.label, localOnly: Boolean(root.localOnly), total, folders: [...counts].map(([folder, count]) => ({ folder, count })).sort((a, b) => a.folder.localeCompare(b.folder)) }
		})
	}

	find(idOrPath) {
		this.ensure()
		const wanted = idOrPath.replaceAll('\\', '/')
		return this.byId.get(wanted) ?? this.items.find((item) => item.path === wanted || item.package === wanted)
	}

	/** 내줘도 되는 파일인지 — 등록한 폴더의 실제 자리 안이어야 한다 */
	fileOf(item) {
		const root = this.config.resources.roots.find((r) => r.id === item.root)
		return root && isInside(root.dir, item.file) ? item.file : null
	}

	/** 한 리소스의 모든 것 — 만든 에셋 · 쓰는 곳 · 문서 · QA */
	detail(idOrPath) {
		const item = this.find(idOrPath)
		if (!item) return null
		const made = item.path ? (this.madeFrom.get(item.path.toLowerCase()) ?? []).map((id) => this.byId.get(id)) : []
		const packages = item.package ? [item.package] : made.map((m) => m.package)
		const usedBy = [...new Set(packages.flatMap((p) => this.usedBy.get(p) ?? []))].filter((p) => !packages.includes(p)).sort()
		const sources = (item.sources ?? []).map((source) => {
			const key = this.sourceKey(source)
			const own = this.items.find((i) => i.path?.toLowerCase() === key)
			return own ? { id: own.id, path: own.path } : { path: toPosix(source), missing: !fs.existsSync(source) }
		})
		return { ...publicItem(item), packages, made: made.map(publicItem), sources, usedBy, uses: item.deps?.filter((d) => d !== item.package).sort(), ...this.mentions(item, packages) }
	}

	mentions(item, packages) {
		this.texts ??= ['docs', 'Scripts', 'Content/Grimoire/Data', 'Config'].flatMap((dir) => {
			const base = path.join(Root, dir)
			if (!fs.existsSync(base)) return []
			return fs.readdirSync(base, { recursive: true }).map(String)
				.filter((f) => /\.(md|py|ps1|csv|json|ini)$/.test(f) && !/node_modules|\.vitepress/.test(f))
				.map((f) => ({ path: `${dir}/${toPosix(f)}`, text: fs.readFileSync(path.join(base, f), 'utf8') }))
		})
		const stem = item.name.replace(/\.\w+$/, '')
		const needles = [item.path, item.path?.startsWith('docs/public/') ? item.path.slice('docs/public'.length) : null, ...packages, stem.length >= 8 || /[_-]/.test(stem) ? stem : null].filter(Boolean)
		const docs = this.texts.filter((t) => needles.some((n) => t.text.includes(n))).map((t) => t.path)
		// QA 는 파일 이름보다 주제(폴더 이름 · 에셋 이름)로 적힌 일이 많다 — 관련 있을 수 있는 줄로만 보여 준다
		const subject = [stem.replace(/^(SM|SK|T|M|MI|DA|NS|AS|BP)_/, '').split(/[_.]/)[0], ...item.folder.split('/').slice(-2)].filter((s) => s.length >= 4 && !/^(public|views|rig|tripo|textures?|meshes|raw|Grimoire|creatures?|materials?)$/i.test(s))
		const patterns = [...new Set(subject.map((s) => s.toLowerCase()))].map((s) => new RegExp(`(^|[^a-z])${s.replace(/[-_]/g, '[-_ ]?').replace(/[.*+?^${}()|\\]/g, '\\$&')}`, 'i'))
		const qa = []
		for (const text of this.texts) {
			if (!text.path.startsWith('docs/qa/')) continue
			for (const line of text.text.split('\n')) {
				const id = /^\|\s*\**(QA-[A-Z]+-\d+|BUG-\d+)/.exec(line)?.[1]
				if (!id) continue
				const exact = needles.some((n) => line.includes(n))
				if (!exact && !patterns.some((p) => p.test(line))) continue
				const cells = line.split(/(?<!\\)\|/).map((c) => c.trim())
				const result = cells.slice(4).find((c) => /^(✅|❌|⏸|▢)/u.test(c)) ?? ''
				qa.push({ id, exact, result: result.slice(0, 1) || '', text: cells[3]?.slice(0, 160), path: text.path })
			}
		}
		qa.sort((a, b) => Number(b.exact) - Number(a.exact))
		return { docs: docs.slice(0, 40), qa: qa.slice(0, 20) }
	}

	/** 한국어 이름으로도 찾게 — 문서의 이름표(생물 콘셉트)와 config.json 의 aliases */
	getAliases() {
		if (this.aliases) return this.aliases
		const aliases = { ...this.config.resources.aliases }
		const file = path.join(Root, 'docs', 'art', 'creature-concepts.md')
		if (fs.existsSync(file)) {
			for (const m of fs.readFileSync(file, 'utf8').matchAll(/(?:<span class="name">|\*\*)([가-힣 ]+)(?:<\/span>|\*\*) (?:<code>|`)([a-z][a-z-]+)/g)) aliases[m[1].replaceAll(' ', '')] ??= m[2]
		}
		return (this.aliases = aliases)
	}
}

/** 머리를 못 읽는 옛 판 에셋(마켓 팩)은 이름 접두로 짐작한다 */
const Prefixes = { SM: 'StaticMesh', SK: 'SkeletalMesh', SKM: 'SkeletalMesh', T: 'Texture2D', M: 'Material', MI: 'MaterialInstanceConstant', NS: 'NiagaraSystem', BP: 'Blueprint', A: 'AnimSequence', AS: 'AnimSequence' }
const classByName = (name) => (name.endsWith('.umap') ? 'World' : Prefixes[name.split('_')[0]])

function globPattern(glob) {
	const body = glob.replace(/[.+^${}()|[\]\\]/g, '\\$&').replace(/\*\*\/|\*\*|\*/g, (m) => (m === '**/' ? '(?:.*/)?' : m === '**' ? '.*' : '[^/]*'))
	return new RegExp(`^${body}$`, 'i')
}

/** 이 PC 의 절대 경로와 덩치 큰 목록은 밖으로 내지 않는다 */
function publicItem({ file, deps, sources, ...item }) { return item }
