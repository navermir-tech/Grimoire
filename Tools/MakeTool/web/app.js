import { dataView, historyView, problemsView } from './data.js'
import { questsView } from './quests.js'
import { resourcesView } from './resources.js'
import { api, bus, engineState, fail, h, link, post, toast } from './ui.js'

const Views = { quests: questsView, data: dataView, resources: resourcesView, history: historyView, problems: problemsView }
const view = document.getElementById('view')
let current = { name: '', hash: '', handle: null }
let drawing = 0

const parse = () => location.hash.replace(/^#\//, '').split('/').filter(Boolean).map(decodeURIComponent)

async function render({ keep = false } = {}) {
	const [name = 'quests', ...args] = parse()
	if (current.hash === location.hash && !keep) return
	if (!keep && current.handle?.leave && !(await current.handle.leave())) { history.replaceState(null, '', current.hash); return }
	const mine = ++drawing
	const same = current.name === name
	for (const a of document.querySelectorAll('#nav a')) a.classList.toggle('on', a.dataset.view === name)
	current.hash = location.hash
	try {
		if (same && !keep && current.handle?.update) return await current.handle.update(args)
		const scrolls = same ? [...view.querySelectorAll('.side, .grid .scroll, .flow')].map((e) => [e.className, e.scrollTop, e.scrollLeft]) : []
		const draft = h('div')
		const handle = await (Views[name] ?? questsView)(draft, args)
		if (mine !== drawing) return
		current = { name, hash: location.hash, handle }
		view.className = draft.className
		view.replaceChildren(...draft.childNodes)
		for (const [cls, top, left] of scrolls) { const e = view.getElementsByClassName(cls)[0]; if (e) { e.scrollTop = top; e.scrollLeft = left } }
		const on = view.querySelector('.flow .on, .grid tr.on')
		const area = on?.closest('.flow, .scroll')
		if (on && area) { const a = area.getBoundingClientRect(), b = on.getBoundingClientRect(); if (b.top < a.top || b.top > a.bottom - 40) on.scrollIntoView({ block: 'center' }) }
	} catch (error) {
		if (mine === drawing) { view.className = 'page'; view.replaceChildren(h('h1', '열지 못했다'), h('p', error.message), h('p', h('a', { href: '#/quests' }, '처음으로'))) }
	}
	countProblems()
}

const countProblems = async () => {
	const tables = (await api('/api/tables').catch(() => ({ tables: [] }))).tables
	const errors = tables.reduce((sum, t) => sum + t.errors, 0)
	const box = document.getElementById('problems')
	box.hidden = !errors
	box.textContent = `고칠 것 ${errors}`
}

addEventListener('hashchange', () => render())
addEventListener('beforeunload', (event) => { if (document.querySelector('.editor[data-dirty="1"]')) event.preventDefault() })

// 다른 곳(Claude · 엑셀 · git)에서 바뀌어도 화면이 따라간다. 고치던 칸이 있으면 건드리지 않는다.
const refresh = () => {
	if (document.querySelector('.editor[data-dirty="1"]') || document.querySelector('dialog[open]')) return
	render({ keep: true })
}
bus.addEventListener('refresh', refresh)

// ── 전체 찾기 ──

const find = document.getElementById('find')
const found = document.getElementById('found')
let findTimer
find.addEventListener('input', () => { clearTimeout(findTimer); findTimer = setTimeout(search, 150) })
async function search() {
	const q = find.value.trim()
	if (!q) { found.hidden = true; return }
	const [rows, files] = await Promise.all([api('/api/search', { q }), api('/api/resources', { q, limit: 6 })])
	if (q !== find.value.trim()) return
	found.replaceChildren(...rows.slice(0, 14).map((r) => h('a', { href: link('data', r.table, r.row) }, h('b', r.title || r.row), h('small', `${r.label} · ${r.row}`))),
		...(files.items.length ? [h('h3', '리소스'), ...files.items.map((f) => h('a', { href: link('resources', f.id) }, h('b', f.name), h('small', f.folder)))] : []),
		...(rows.length || files.items.length ? [] : [h('p', '찾은 것이 없다')]))
	found.hidden = false
}
found.addEventListener('click', (event) => { if (event.target.closest('a')) found.hidden = true })
addEventListener('click', (event) => { if (!event.target.closest('#finder')) found.hidden = true; if (!event.target.closest('#engine, #engine-panel')) panel.hidden = true })
addEventListener('keydown', (event) => {
	if ((event.ctrlKey || event.metaKey) && event.key === 'k') { event.preventDefault(); find.select() }
	if (event.key === 'Escape') { found.hidden = true; panel.hidden = true }
	if (event.key === 'ArrowDown' && !found.hidden && event.target === find) { event.preventDefault(); found.querySelector('a')?.focus() }
})

// ── 에디터 ──

const button = document.getElementById('engine')
const panel = document.getElementById('engine-panel')
const log = []
button.addEventListener('click', () => { panel.hidden = !panel.hidden; drawPanel() })

function drawEngine(status) {
	for (const key of Object.keys(engineState)) delete engineState[key]
	Object.assign(engineState, status)
	button.className = status.online ? (status.busy ? 'busy' : 'live') : ''
	button.querySelector('span').textContent = !status.online ? '에디터 꺼짐' : status.busy ? '에디터 바쁨' : status.playing ? '에디터 · 플레이 중' : `에디터${status.dirty?.length ? ` · 저장 전 ${status.dirty.length}` : ' 이어짐'}`
	drawPanel()
}

function drawPanel() {
	if (panel.hidden) return
	const s = engineState
	if (!s.online) { panel.replaceChildren(h('p', '이 프로젝트를 언리얼 에디터로 열면 저절로 이어진다. 그 전에 고친 것도 파일에 남아 다음에 켤 때 반영된다.')); return }
	const assets = (s.dirty ?? []).filter((d) => !d.startsWith('/Game/Grimoire/Maps/'))
	const saveAll = () => post('/api/engine/save', { assets }).then((saved) => toast(`에셋 ${saved.length}개를 저장했다`), fail)
	panel.replaceChildren(h('p', `맵 ${s.map?.split('/').at(-1) ?? ''} · 살피는 원본 ${s.sources ?? 0}개`),
		...(assets.length ? [h('h3', `저장 전 에셋 ${assets.length}`), h('ul', assets.slice(0, 8).map((d) => h('li', d.split('/').at(-1)))), h('button', { type: 'button', onclick: saveAll }, '에셋 저장')] : []),
		h('h3', '한 일'), log.length ? h('ul.log', log.slice(-12).reverse().map((e) => h(`li.${e.kind}`, h('time', new Date(e.time * 1000).toLocaleTimeString('sv')), e.text))) : h('p', '아직 없다'))
}

const live = {
	where({ root, branch, merging }) {
		document.getElementById('where').replaceChildren(h('span', root), h('b', branch || '브랜치 없음'), merging ? h('em', 'git 이 합치는 중 — 저장이 막혀 있다') : '')
	},
	data: refresh,
	resources() { if (current.name === 'resources') current.handle?.refresh?.() },
	engine: drawEngine,
	'engine-log'(list) {
		const fresh = list.filter((e) => !log.some((l) => l.id === e.id && l.time === e.time))
		const first = !log.length
		log.push(...fresh)
		bus.dispatchEvent(new CustomEvent('engine-log', { detail: fresh }))
		if (!first) for (const e of fresh) if (e.kind === 'reimport' || e.kind === 'error') toast(e.text, { kind: e.kind === 'error' ? 'error' : '' })
		drawPanel()
	},
}

// 서버가 꺼지면 2초부터 1분까지 간격을 늘려 다시 붙는다(브라우저에 맡기면 몇 초마다 콘솔에 오류가 쌓인다). 창으로 돌아오면 바로 붙는다.
let wait = 2000, retry = 0
function connect() {
	clearTimeout(retry)
	retry = 0
	const events = new EventSource('/api/events')
	for (const [name, handle] of Object.entries(live)) events.addEventListener(name, (event) => handle(JSON.parse(event.data)))
	events.addEventListener('open', () => { if (wait > 2000) refresh(); wait = 2000 })
	events.addEventListener('error', () => {
		events.close()
		document.getElementById('where').replaceChildren(h('em', '메이크 툴 서버가 꺼졌다 — MakeTool.cmd 로 다시 연다'))
		retry = setTimeout(connect, wait)
		wait = Math.min(wait * 2, 60000)
	})
}
addEventListener('focus', () => { if (retry) connect() })
connect()

if (!location.hash) history.replaceState(null, '', '#/quests')
render()
