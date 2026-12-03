// 행 하나를 고치는 칸 묶음. 데이터 화면과 퀘스트 화면이 같이 쓴다.
import { api, ask, fail, go, h, link, save } from './ui.js'

const idLists = new Map()
async function idsOf(target) {
	if (!idLists.has(target)) { idLists.set(target, api('/api/ids', { target })); setTimeout(() => idLists.delete(target), 5000) }
	return idLists.get(target)
}

/** 이 행에서 열의 뜻(다른 열 값에 따라 달라진다) */
function resolve(column, values) {
	if (!column.when) return column
	const { when, ref, grammar, ...rest } = column
	const found = when.cases[values[when.column]]
	return found ? { ...rest, ...found } : rest
}

let listId = 0
function picker(target, value, change, { placeholder = '' } = {}) {
	const id = `ids-${++listId}`
	const list = h('datalist', { id })
	const note = h('small.picked')
	const input = h('input', { type: 'text', value, list: id, placeholder, autocomplete: 'off', spellcheck: false })
	const show = async () => {
		const ids = await idsOf(target)
		if (!list.childElementCount) list.append(...ids.map((i) => h('option', { value: i.id }, i.title ?? '')))
		const hit = ids.find((i) => i.id.toLowerCase() === input.value.toLowerCase())
		note.textContent = hit?.title ?? ''
		const asset = { '@spell': '/Game/Grimoire/Magic/Spells/DA_Spell_', '@species': '/Game/Grimoire/Creatures/Species/DA_Creature_' }[target]
		const table = /^\w+$/.test(target) ? target : null
		jump.hidden = !hit || !(table || asset)
		if (hit) jump.href = asset ? link('resources', asset + hit.id) : link('data', table ?? '', hit.id)
	}
	const jump = h('a.jump', { hidden: true, title: '이 행으로 가기' }, '열기')
	input.addEventListener('input', () => { change(input.value); show().catch(() => {}) })
	show().catch(() => {})
	return h('div.picker', input, list, note, jump)
}

/** 「ID:개수 | ID:개수」 를 줄로 */
function countList(column, value, change) {
	const rows = value.split('|').map((p) => p.trim()).filter(Boolean).map((p) => { const m = /^(.*?)(?::(\d+))?$/.exec(p); return { id: m[1], count: m[2] ?? '1' } })
	const box = h('div.counts')
	const emit = () => change(rows.filter((r) => r.id).map((r) => `${r.id}:${r.count || 1}`).join('|'))
	const draw = () => {
		box.replaceChildren(...rows.map((row, index) => h('div.count-row',
			picker(column.ref, row.id, (id) => { row.id = id; emit() }, { placeholder: column.groups ? '아이템 또는 #묶음' : '아이템' }),
			h('input.count', { type: 'number', min: 1, value: row.count, 'aria-label': '개수', oninput: (e) => { row.count = e.target.value; emit() } }),
			h('button.quiet', { type: 'button', title: '빼기', 'aria-label': '빼기', onclick: () => { rows.splice(index, 1); emit(); draw() } }, '빼기'))),
		h('button.quiet', { type: 'button', onclick: () => { rows.push({ id: '', count: '1' }); draw(); box.querySelectorAll('input[type=text]')[rows.length - 1]?.focus() } }, '더하기'))
	}
	draw()
	return box
}

function control(column, value, change) {
	if (column.values) {
		const help = h('small.picked')
		const select = h('select', { onchange: () => { change(select.value); show() } },
			!column.values.some((v) => v.name === value) && h('option', { value }, value || '(비움)'),
			column.values.map((v) => h('option', { value: v.name }, v.name)))
		select.value = value
		const show = () => { help.textContent = column.values.find((v) => v.name === select.value)?.help ?? '' }
		show()
		return h('div', select, help)
	}
	if (column.type === 'bool') {
		const on = /^(true|1|yes)$/i.test(value)
		return h('label.check', h('input', { type: 'checkbox', checked: on, onchange: (e) => change(e.target.checked ? 'True' : 'False') }), '예')
	}
	if (column.grammar === 'idCount' && !column.refColumn) return countList(column, value, change)
	if (column.ref) return picker(column.ref, value, change)
	if (column.lines) {
		const area = h('textarea', { rows: Math.max(2, value.split(column.lines).length + 1), value: value.split(column.lines).join('\n'), oninput: () => change(area.value.split('\n').map((l) => l.trim()).filter(Boolean).join(column.lines)) })
		return h('div', area, h('small.picked', '한 줄이 대사 한 번'))
	}
	if (column.multiline || (value.length > 60 && !value.startsWith('/Game/'))) {
		const area = h('textarea', { rows: Math.min(8, Math.ceil(value.length / 34) + 1), value, oninput: () => change(area.value.replaceAll('\n', ' ')) })
		return area
	}
	const asset = /\/Game\/[\w\/-]+/.exec(value)?.[0]
	if (asset) return h('div.picker', h('input', { type: 'text', value, autocomplete: 'off', spellcheck: false, oninput: (e) => change(e.target.value) }), h('a.jump', { href: link('resources', asset) }, '에셋 보기'))
	const numeric = /^(int32|float)$/.test(column.type)
	return h(`input${numeric ? '.number' : ''}`, { type: 'text', inputMode: numeric ? 'decimal' : 'text', value, autocomplete: 'off', oninput: (e) => change(e.target.value) })
}

/**
 * @param {{table:string, row:string, onsaved?:Function, onclosed?:Function}} options
 * @returns {Promise<HTMLElement>}
 */
export async function rowEditor({ table, row, onsaved, onclosed }) {
	const [{ schema, rows, problems }, refs] = await Promise.all([api('/api/table', { name: table }), api('/api/refs', { table, row })])
	const record = rows.find((r) => r.id === row)
	const original = record.values
	const values = { ...original }
	const own = problems.filter((p) => p.row === row)
	const panel = h('section.editor', { 'aria-label': `${schema.label} ${row}` })
	const bar = h('div.savebar', { hidden: true })
	const dirty = () => Object.keys(values).filter((k) => values[k] !== original[k])

	const submit = async () => {
		const changed = dirty()
		if (!changed.length) return
		const result = await save([{ type: 'set', table, row, values: Object.fromEntries(changed.map((k) => [k, values[k]])), expect: Object.fromEntries(changed.map((k) => [k, original[k]])) }])
		if (result) { panel.dataset.dirty = ''; onsaved?.() }
	}
	const update = () => {
		const changed = dirty()
		panel.dataset.dirty = changed.length ? '1' : ''
		bar.hidden = !changed.length
		bar.replaceChildren(h('span', `${changed.length}칸 바뀜`), h('button', { type: 'button', onclick: () => { panel.dataset.dirty = ''; onsaved?.() }, ariaLabel: '고친 칸 취소' }, '취소'), h('button.primary', { type: 'button', onclick: submit, title: '저장 (Ctrl+S)', ariaLabel: '고친 칸 저장' }, '저장'))
	}
	panel.addEventListener('keydown', (event) => { if ((event.ctrlKey || event.metaKey) && event.key === 's') { event.preventDefault(); submit() } })

	const field = (column) => {
		const meta = resolve(column, values)
		const issues = own.filter((p) => p.column === column.name)
		const box = h(`div.field${issues.length ? '.bad' : ''}`, { 'data-column': column.name },
			h('div.label', h('span', meta.label), meta.label !== column.name && h('code', column.name)),
			control(meta, values[column.name] ?? '', (value) => {
				values[column.name] = value
				update()
				for (const other of schema.columns) if (other.when?.column === column.name) panel.querySelector(`[data-column="${other.name}"]`)?.replaceWith(field(other))
			}),
			column.help && h('p.help', column.help), issues.map((p) => h(`p.issue.${p.level}`, p.message)))
		return box
	}

	const empty = (column) => (original[column.name] ?? '') === '' && !resolve(column, values).required && !own.some((p) => p.column === column.name)
	const filled = schema.columns.filter((c) => !empty(c))
	const rest = schema.columns.filter(empty)
	const remove = async () => {
		const warning = refs.in.length ? `이 행을 쓰는 곳이 ${refs.in.length}군데 있다. 지우면 거기가 깨진다.` : '「기록」에서 되돌릴 수 있다.'
		if (!(await ask(`「${row}」 를 지울까?`, { input: false, hint: warning, confirm: '지우기', danger: true }))) return
		if (await save([{ type: 'delete', table, row }])) { panel.dataset.dirty = ''; onclosed?.() }
	}
	const copy = async () => {
		const name = await ask(`「${row}」 를 베껴 새 행 만들기`, { value: `${row}_2`, hint: '행 이름은 영어 · 숫자 · _ 로 짓는다.' })
		if (name && await save([{ type: 'add', table, row: name, after: row, values: Object.fromEntries(schema.columns.map((c) => [c.name, original[c.name]])) }])) go('data', table, name)
	}
	const rename = async () => {
		const name = await ask('행 이름 바꾸기', { value: row, hint: refs.in.length ? `쓰는 곳 ${refs.in.length}군데의 이름은 저절로 바뀌지 않는다.` : '이 행을 쓰는 표는 없다. 코드 · 세이브가 이 이름을 쓰는지는 보지 않는다.', confirm: '바꾸기' })
		if (name && name !== row && await save([{ type: 'rename', table, row, to: name }])) go('data', table, name)
	}

	panel.append(
		h('div.editor-head', h('div', h('p.where', schema.label), h('h2', (schema.title && original[schema.title]) || row), h('code', row)), h('button.quiet', { type: 'button', onclick: () => onclosed?.() }, '닫기')),
		...[schema.warning && h('p.note', schema.warning), schema.unused && h('p.note', schema.unused)].filter(Boolean),
		...own.filter((p) => !schema.columns.some((c) => c.name === p.column)).map((p) => h(`p.issue.${p.level}`, p.message)),
		h('div.fields', filled.map(field)),
		...(rest.length ? [h('details.more', h('summary', `비어 있는 칸 ${rest.length}개`), h('div.fields', rest.map(field)))] : []),
		...(refs.in.length ? [h('details.refs', { open: refs.in.length <= 12 }, h('summary', `쓰는 곳 ${refs.in.length}`), h('ul', refs.in.map((r) => h('li', h('a', { href: link('data', r.table, r.row) }, r.title || r.row), h('small', r.label)))))] : []),
		h('div.actions', h('button.quiet', { type: 'button', onclick: () => copy().catch(fail) }, '베끼기'), h('button.quiet', { type: 'button', onclick: () => rename().catch(fail) }, '이름 바꾸기'), h('button.quiet.danger', { type: 'button', onclick: () => remove().catch(fail) }, '지우기')),
		bar)
	return panel
}

/** 저장 안 한 칸이 있으면 떠나기 전에 묻는다 */
export async function leave(container) {
	if (!container.querySelector('.editor[data-dirty="1"]')) return true
	return Boolean(await ask('저장하지 않은 칸이 있다. 버릴까?', { input: false, confirm: '버리기', danger: true }))
}
