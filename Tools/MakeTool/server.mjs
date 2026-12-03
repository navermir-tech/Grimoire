// 메이크 툴 서버 — 화면(web/)과 API. 127.0.0.1 에만 묶는다.
//   node Tools/MakeTool/server.mjs [--port 5190]
import { execFile } from 'node:child_process'
import crypto from 'node:crypto'
import fs from 'node:fs'
import http from 'node:http'
import path from 'node:path'
import { Root, SavedDir, ToolDir, gitState, loadConfig, writeFileAtomic } from './lib/config.mjs'
import { DataStore, UserError } from './lib/data.mjs'
import { callEngine, engineStatus } from './lib/engine.mjs'
import { ResourceIndex } from './lib/resources.mjs'

const config = loadConfig()
const portArg = process.argv.indexOf('--port')
const port = portArg > 0 ? Number(process.argv[portArg + 1]) : Number(process.env.PORT) || config.server.port
const host = config.server.host
const store = new DataStore(config)
const resources = new ResourceIndex(config)
const sharp = await import('sharp').then((m) => m.default, () => null)
if (!sharp) console.warn('작은 그림을 만들 수 없다 — Tools/MakeTool 에서 npm install 을 한 번 한다')

const Types = {
	html: 'text/html; charset=utf-8', js: 'text/javascript; charset=utf-8', mjs: 'text/javascript; charset=utf-8', css: 'text/css; charset=utf-8', json: 'application/json; charset=utf-8',
	png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg', webp: 'image/webp', gif: 'image/gif', svg: 'image/svg+xml', glb: 'model/gltf-binary', gltf: 'model/gltf+json',
	wav: 'audio/wav', mp3: 'audio/mpeg', ogg: 'audio/ogg', mp4: 'video/mp4', webm: 'video/webm', mov: 'video/quicktime', wasm: 'application/wasm',
}

// ── 바뀐 것 알리기(SSE) ──

const listeners = new Set()
const broadcast = (type, data = {}) => { for (const response of listeners) response.write(`event: ${type}\ndata: ${JSON.stringify(data)}\n\n`) }

const timers = new Map()
const debounce = (key, wait, work) => { clearTimeout(timers.get(key)); timers.set(key, setTimeout(work, wait)) }
const watch = (dir, work) => {
	if (!fs.existsSync(dir)) return
	fs.watch(dir, { recursive: true }, (_, name) => name && work(String(name))).on('error', (error) => console.warn(`감시를 멈췄다: ${dir} — ${error.message}`))
}
watch(store.dir, (name) => { if (name.endsWith('.csv')) debounce('data', 150, () => broadcast('data')) })
watch(path.join(Root, 'Source'), (name) => { if (name.endsWith('.h')) debounce('source', 1000, () => { store.refreshSource(); broadcast('data') }) })
watch(ToolDir, (name) => { if (name === 'schema.json') debounce('source', 300, () => { store.refreshSource(); broadcast('data') }) })
for (const root of config.resources.roots) {
	if (root.id === 'packs') continue
	watch(root.dir, (name) => {
		if (!resources.items || !resources.kindOf.has(path.extname(name).slice(1).toLowerCase())) return
		debounce('resources', 1500, () => { resources.items = null; store.assets = null; broadcast('resources') })
	})
}

// 에디터의 기록을 화면으로 나른다(보는 사람이 있을 때만)
let engineLast = 0
let engineKey = ''
let whereKey = ''
setInterval(async () => {
	if (!listeners.size) return
	const where = gitState()
	if (JSON.stringify(where) !== whereKey) { whereKey = JSON.stringify(where); broadcast('where', where) }
	const status = await engineStatus()
	const key = JSON.stringify(status)
	if (key !== engineKey) { engineKey = key; broadcast('engine', status) }
	if (!status.online || status.busy) { if (!status.online) engineLast = 0; return }
	try {
		const events = await callEngine('/events', { since: engineLast }, 3000)
		if (events.length) { engineLast = events.at(-1).id; broadcast('engine-log', events) }
	} catch { /* 다음 번에 */ }
}, 1500).unref()

// ── API ──

const bodyOf = async (request) => {
	const chunks = []
	let size = 0
	for await (const chunk of request) {
		size += chunk.length
		if (size > 8 << 20) throw new UserError('너무 크다')
		chunks.push(chunk)
	}
	return chunks.length ? JSON.parse(Buffer.concat(chunks).toString('utf8')) : {}
}

const tableSummary = () => {
	const problems = store.validateAll()
	return store.listTables().map(({ name }) => {
		const schema = store.getSchema(name)
		const own = problems.filter((p) => p.table === name)
		return { name, label: schema.label, group: schema.group, rows: store.getTable(name).rows.length, errors: own.filter((p) => p.level === 'error').length, warnings: own.filter((p) => p.level === 'warn').length, unused: schema.unused, live: schema.reload.length > 0 }
	})
}

const Get = {
	'/api/tables': () => ({ groups: store.getSchemaFile().groups, tables: tableSummary(), root: path.basename(Root) }),
	'/api/table': ({ name }) => {
		const table = store.getTable(name)
		return { schema: store.getSchema(name), rev: table.rev, rows: table.rows.map((r) => ({ id: r.id, values: r.values })), problems: store.validateTable(name) }
	},
	'/api/where': () => gitState(),
	'/api/problems': () => store.validateAll(),
	'/api/refs': ({ table, row }) => ({ out: store.outgoing(table, row), in: store.incoming(table, row) }),
	'/api/ids': ({ target }) => store.listIds(target).map((id) => {
		const schema = /^\w+$/.test(target) ? store.getSchema(target) : null
		return { id, title: schema?.title ? store.getRow(target, id).values[schema.title] : '' }
	}),
	'/api/search': ({ q, table }) => store.search(q ?? '', { table }).slice(0, 200),
	'/api/history': () => store.listHistory(),
	'/api/resources': (query) => resources.search({ ...query, offset: Number(query.offset ?? 0), limit: Math.min(Number(query.limit ?? 60), 300) }),
	'/api/folders': () => resources.folders(),
	'/api/resource': ({ id }) => { const item = resources.detail(id) ?? notFound(id); return { ...item, rows: store.rowsUsing(item.packages, item.path) } },
	'/api/engine': () => engineStatus(),
}

const Post = {
	'/api/apply': ({ ops, force, dry, revs }) => store.apply(ops, { who: '화면', force, dry, revs }),
	'/api/clone-quest': ({ from, to, title, force }) => store.apply(store.cloneQuest(from, to, title), { who: '화면', force }),
	'/api/undo': ({ id }) => store.undo(id, { who: '화면' }),
	'/api/engine/reimport': (body) => callEngine('/reimport', body),
	'/api/engine/save': (body) => callEngine('/save', body),
	'/api/engine/browse': (body) => callEngine('/browse', body),
	'/api/engine/reload': (body) => callEngine('/reload', body),
	'/api/thumb': ({ id, data }) => {
		const item = resources.find(id) ?? notFound(id)
		const match = /^data:image\/(?:webp|png);base64,([\w+/=]+)$/.exec(data ?? '')
		if (item.kind !== 'model' || !match) throw new UserError('3D 의 작은 그림만 받는다')
		writeFileAtomic(thumbFile(item), Buffer.from(match[1], 'base64'))
		return { ok: true }
	},
}

function notFound(id) { throw new UserError(`「${id}」 가 없다`, { status: 404 }) }

const thumbFile = (item) => path.join(SavedDir, 'thumbs', crypto.createHash('sha1').update(`${item.file}|${item.size}|${item.mtime}`).digest('hex') + '.webp')

async function sendThumb(response, id) {
	const item = resources.find(id) ?? notFound(id)
	if (!resources.fileOf(item)) notFound(id)
	const file = thumbFile(item)
	// sharp 가 없으면(npm install 전) 원본을 그대로 보낸다
	if (!sharp && ['png', 'jpg', 'jpeg', 'webp', 'gif'].includes(item.ext)) return sendFile(response, item.file)
	if (!fs.existsSync(file)) {
		if (!sharp || !['image', 'gif'].includes(item.kind) || ['tga', 'psd'].includes(item.ext)) return response.writeHead(204, { 'Cache-Control': 'no-store' }).end() // 404 는 브라우저 콘솔에 오류로 쌓인다
		const size = config.resources.thumbnailSize
		const image = await sharp(item.file, { animated: false, limitInputPixels: 1 << 29 }).resize(size, size, { fit: 'inside', withoutEnlargement: true }).webp({ quality: 78 }).toBuffer()
		writeFileAtomic(file, image)
	}
	sendFile(response, file, 'private, max-age=31536000, immutable')
}

// ── 보내기 ──

function send(response, status, data) {
	response.writeHead(status, { 'Content-Type': Types.json, 'Cache-Control': 'no-store' })
	response.end(JSON.stringify(data))
}

function sendFile(response, file, cache = 'no-cache', request) {
	const stat = fs.statSync(file, { throwIfNoEntry: false })
	if (!stat?.isFile()) return send(response, 404, { error: '파일이 없다' })
	const headers = { 'Content-Type': Types[path.extname(file).slice(1).toLowerCase()] ?? 'application/octet-stream', 'Cache-Control': cache, 'X-Content-Type-Options': 'nosniff', 'Content-Security-Policy': file.endsWith('.svg') ? "default-src 'none'; style-src 'unsafe-inline'" : "default-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self' blob: data:" }
	const range = /^bytes=(\d+)-(\d*)$/.exec(request?.headers.range ?? '')
	if (range && Number(range[1]) < stat.size) {
		const start = Number(range[1])
		const end = range[2] ? Math.min(Number(range[2]), stat.size - 1) : stat.size - 1
		response.writeHead(206, { ...headers, 'Content-Range': `bytes ${start}-${end}/${stat.size}`, 'Content-Length': end - start + 1 })
		return fs.createReadStream(file, { start, end }).pipe(response)
	}
	response.writeHead(200, { ...headers, 'Content-Length': stat.size })
	fs.createReadStream(file).pipe(response)
}

/** 폴더 밖으로 나가지 못하게 */
function safeJoin(dir, name) {
	const file = path.resolve(dir, name)
	return file.startsWith(dir + path.sep) ? file : null
}

const allowedHosts = new Set([`127.0.0.1:${port}`, `localhost:${port}`])

const server = http.createServer(async (request, response) => {
	try {
		// 다른 사이트가 브라우저를 시켜 보내는 요청을 막는다
		if (!allowedHosts.has(request.headers.host) || (request.headers.origin && !allowedHosts.has(request.headers.origin.replace(/^https?:\/\//, '')))) return send(response, 403, { error: '이 PC 에서만 쓸 수 있다' })
		const url = new URL(request.url, `http://${request.headers.host}`)
		const name = decodeURIComponent(url.pathname)
		const query = Object.fromEntries(url.searchParams)
		if (request.method === 'POST') {
			if (!Post[name] || !request.headers['content-type']?.startsWith('application/json')) return send(response, 404, { error: '없는 일' })
			return send(response, 200, await Post[name](await bodyOf(request)))
		}
		if (request.method !== 'GET') return send(response, 405, { error: 'GET · POST 만' })
		if (Get[name]) return send(response, 200, await Get[name](query))
		if (name === '/api/thumb') return await sendThumb(response, query.id)
		if (name === '/api/file') return sendFile(response, resources.fileOf(resources.find(query.id) ?? notFound(query.id)) ?? notFound(query.id), 'no-cache', request)
		if (name === '/api/events') {
			response.writeHead(200, { 'Content-Type': 'text/event-stream', 'Cache-Control': 'no-store', Connection: 'keep-alive' })
			response.write('retry: 2000\n\n')
			listeners.add(response)
			engineKey = whereKey = ''
			request.on('close', () => listeners.delete(response))
			return
		}
		const file = safeJoin(path.join(ToolDir, 'web'), name === '/' ? 'index.html' : name.slice(1))
		return file ? sendFile(response, file) : send(response, 404, { error: '없다' })
	} catch (error) {
		if (!error.isUserError) console.error(error)
		if (!response.headersSent) send(response, error.status ?? (error.isUserError ? (error.conflict ? 409 : 400) : 500), { error: error.message, problems: error.problems, conflict: error.conflict, stale: error.stale, offline: error.offline })
		else response.end()
	}
})

server.on('error', (error) => {
	console.error(error.code === 'EADDRINUSE' ? `${port} 번이 이미 쓰이고 있다 — 다른 창에서 켜 둔 메이크 툴이 있거나 --port 로 바꾼다` : error)
	process.exit(1)
})
server.listen(port, host, () => {
	console.log(`메이크 툴 http://${host}:${port}/  (${Root})`)
	if (process.argv.includes('--open')) execFile('cmd', ['/c', 'start', '', `http://${host}:${port}/`], { windowsHide: true })
	setTimeout(() => { const started = Date.now(); resources.build(); console.log(`리소스 ${resources.items.length}개 색인 (${Date.now() - started} ms)`) }, 50)
})
