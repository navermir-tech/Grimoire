// 데이터 화면 — 표 목록 · 격자 · 행 편집
import { leave, rowEditor } from './editor.js'
import { api, ask, bus, fail, go, h, link, post, save, toast } from './ui.js'

const filters = new Map()

export async function dataView(view, [table, row]) {
	const { groups, tables } = await api('/api/tables')
	if (!table) table = 'Items'
	const known = [...groups, '그 밖']
	const side = h('aside.side', known.map((group) => {
		const own = tables.filter((t) => t.group === group)
		return own.length > 0 && h('section', h('h3', group), own.map((t) => h(`a.entry${t.name === table ? '.on' : ''}`, { href: link('data', t.name), title: t.unused ?? t.name }, h('span', t.label), t.errors ? h('b.errors', { title: `오류 ${t.errors}` }, t.errors) : h('small', t.rows))))
	}))
	const grid = h('section.grid')
	const detail = h('div.detail')
	view.className = 'three'
	view.replaceChildren(side, grid, detail)
	side.querySelector('.on')?.scrollIntoView({ block: 'nearest' })

	const { schema, rows, problems } = await api('/api/table', { name: table })
	const broken = Map.groupBy(problems.filter((p) => p.row), (p) => p.row)
	const search = h('input', { type: 'search', placeholder: `${schema.label}에서 거르기`, value: filters.get(table) ?? '', 'aria-label': '거르기', oninput: () => { filters.set(table, search.value); draw() } })
	const body = h('tbody')
	const columns = [...schema.columns].sort((a, b) => Number(b.name === schema.title) - Number(a.name === schema.title))
	const counter = h('small')

	const draw = () => {
		const words = search.value.toLowerCase().split(/\s+/).filter(Boolean)
		const shown = rows.filter((r) => { const text = Object.values(r.values).join('\n').toLowerCase(); return words.every((w) => text.includes(w)) })
		counter.textContent = shown.length === rows.length ? `${rows.length}행` : `${shown.length} / ${rows.length}행`
		body.replaceChildren(...shown.map((r) => h(`tr${r.id === row ? '.on' : ''}${broken.has(r.id) ? '.bad' : ''}`, { onclick: () => go('data', table, r.id) },
			h('th', { scope: 'row', title: broken.get(r.id)?.map((p) => p.message).join('\n') ?? '' }, h('a', { href: link('data', table, r.id) }, r.id)),
			columns.map((c) => { const value = r.values[c.name] ?? ''; return h(`td${/int32|float/.test(c.type) ? '.num' : ''}${value === 'None' || value === '' ? '.none' : ''}`, { title: value.length > 40 ? value : '' }, value) }))))
	}
	draw()
	const create = async () => {
		const name = await ask(`${schema.label} 새 행`, { hint: '행 이름은 영어 · 숫자 · _ 로 짓는다. 게임이 이 이름으로 찾는다.' })
		if (!name) return
		const values = Object.fromEntries(schema.columns.filter((c) => c.default !== undefined && c.default !== '').map((c) => [c.name, c.type === 'bool' ? (c.default === 'true' ? 'True' : 'False') : c.default]))
		for (const c of schema.columns) if (c.required && !values[c.name]) values[c.name] = c.values?.[0].name ?? (c.ref || c.grammar ? '' : name)
		if (await save([{ type: 'add', table, row: name, values, after: row }])) go('data', table, name)
	}
	grid.append(h('div.bar', h('h1', schema.label), counter, search, h('button', { type: 'button', onclick: () => create().catch(fail) }, '새 행')),
		...[schema.unused, schema.warning].filter(Boolean).map((text) => h('p.note', text)),
		h('div.scroll', h('table', h('thead', h('tr', h('th', schema.key), columns.map((c) => h('th', { title: [c.name, c.help].filter(Boolean).join('\n') }, c.label)))), body)))

	const close = () => go('data', table)
	if (row && rows.some((r) => r.id === row)) {
		detail.append(await rowEditor({ table, row, onsaved: () => bus.dispatchEvent(new Event('refresh')), onclosed: close }))
		body.querySelector('.on')?.scrollIntoView({ block: 'nearest' })
	} else detail.hidden = true
	return { leave: () => leave(detail), busy: () => Boolean(detail.querySelector('[data-dirty="1"]')) }
}

export async function problemsView(view) {
	const problems = await api('/api/problems')
	view.className = 'page'
	const tables = Map.groupBy(problems, (p) => p.table)
	view.replaceChildren(h('h1', problems.length ? `고칠 것 ${problems.length}` : '고칠 것이 없다'),
		...[...tables].map(([table, list]) => h('section', h('h3', table), h('ul.list', list.map((p) => h('li', h('a', { href: link('data', p.table, p.row) }, p.row || p.column), h('code', p.column), h(`span.issue.${p.level}`, p.message)))))))
}

export async function historyView(view) {
	const list = await api('/api/history')
	view.className = 'page'
	const undo = (entry) => post('/api/undo', { id: entry.id }).then(() => { toast('되돌렸다'); bus.dispatchEvent(new Event('refresh')) }, fail)
	view.replaceChildren(h('h1', '고친 기록'), h('p.note', '이 PC 에만 남는 기록이다. 커밋은 하지 않는다 — 다음 커밋 때 다른 파일과 함께 올라간다.'),
		list.length ? h('ul.list.history', list.map((entry) => h('li', h('time', new Date(entry.time).toLocaleString('ko')), h('small', entry.who), h('span', entry.summary.slice(0, 4).join(' · ') + (entry.summary.length > 4 ? ` 외 ${entry.summary.length - 4}` : '')), h('button.quiet', { type: 'button', onclick: () => undo(entry), ariaLabel: `되돌리기: ${entry.summary[0] ?? ''}` }, '되돌리기'))))
			: h('p', '아직 고친 것이 없다. 데이터나 퀘스트 화면에서 저장하면 여기에 쌓인다.'))
}
