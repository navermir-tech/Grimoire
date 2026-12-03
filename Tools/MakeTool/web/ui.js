// 화면이 같이 쓰는 작은 도구들

/** 읽었을 때의 표 해시 — 저장할 때 같이 보내 그 사이 바뀌었으면 막는다 */
const revs = {}

export async function api(path, query) {
	const url = new URL(path, location.origin)
	for (const [key, value] of Object.entries(query ?? {})) if (value !== undefined && value !== '') url.searchParams.set(key, value)
	const data = await answer(await fetch(url))
	if (path === '/api/table') revs[query.name] = data.rev
	return data
}

export async function post(path, body) {
	return answer(await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }))
}

async function answer(response) {
	const data = await response.json()
	if (!response.ok) throw Object.assign(new Error(data.error ?? response.statusText), data)
	return data
}

/** h('div.card', {onclick}, '글', 자식…) */
export function h(spec, ...rest) {
	const [tag, ...classes] = spec.split('.')
	const element = document.createElement(tag || 'div')
	if (classes.length) element.className = classes.join(' ')
	const props = rest[0] && typeof rest[0] === 'object' && !(rest[0] instanceof Node) && !Array.isArray(rest[0]) ? rest.shift() : {}
	for (const [key, value] of Object.entries(props)) {
		if (value === undefined || value === null || value === false) continue
		if (key.startsWith('on')) element.addEventListener(key.slice(2), value)
		else if (key in element && !['list', 'style', 'form'].includes(key)) element[key] = value
		else element.setAttribute(key, value === true ? '' : value)
	}
	element.append(...rest.flat(3).filter((child) => child !== null && child !== undefined && child !== false))
	return element
}

export function toast(message, { kind = '', action, label, time = 5000 } = {}) {
	const box = h(`div.toast${kind ? '.' + kind : ''}`, h('span', message))
	const close = () => box.remove()
	if (action) box.append(h('button', { type: 'button', onclick: () => { close(); action() }, ariaLabel: `${label}: ${message}` }, label))
	document.getElementById('toasts').append(box)
	setTimeout(close, kind === 'error' ? 9000 : time)
	return box
}

export const fail = (error) => toast(error.message, { kind: 'error' })

export const size = (bytes) => (bytes > 1048576 ? `${(bytes / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`)
export const date = (time) => new Date(time).toLocaleDateString('sv')
export const go = (...parts) => { location.hash = '#/' + parts.map(encodeURIComponent).join('/') }
export const link = (...parts) => '#/' + parts.map(encodeURIComponent).join('/')

/** 바뀐 것을 알리는 통로(app.js 가 서버의 알림을 넣는다) */
export const bus = new EventTarget()

/** 저장하고, 에디터가 켜져 있으면 실제로 다시 읽을 때까지 지켜본다 */
export async function save(ops, { force, run } = {}) {
	try {
		const started = performance.now()
		const result = run ? await run(force) : await post('/api/apply', { ops, force, revs: Object.fromEntries(ops.map((op) => [op.table, revs[op.table]])) })
		Object.assign(revs, result.revs)
		if (!result.changed.length) { toast('바뀐 것이 없다'); return result }
		const undo = { label: '되돌리기', action: () => post('/api/undo', { id: result.id }).then(() => toast('되돌렸다'), fail) }
		const later = Object.values(result.applies).includes('restart') ? ' · 에디터를 다시 열어야 반영된다' : Object.values(result.applies).includes('replay') ? ' · 플레이를 다시 시작해야 반영된다' : ''
		const box = toast(engineState.online && result.reload.length ? '저장했다 · 에디터에 반영하는 중' : `저장했다${later}`, { ...undo, time: 8000 })
		if (engineState.online && result.reload.length) {
			const seen = (event) => {
				const hit = event.detail.find((e) => e.kind === 'table' && e.tables?.some((t) => result.changed.includes(t)))
				if (!hit) return
				box.firstChild.textContent = `저장했다 · 에디터에 반영됐다 (${((hit.since_change ?? (performance.now() - started) / 1000)).toFixed(1)}초)`
				bus.removeEventListener('engine-log', seen)
			}
			bus.addEventListener('engine-log', seen)
			setTimeout(() => bus.removeEventListener('engine-log', seen), 10000)
		}
		return result
	} catch (error) {
		if (error.stale) {
			const safe = ops?.every((op) => op.type === 'set' && op.expect)
			const again = await ask(error.message, { input: false, confirm: safe ? '내 칸만 저장' : '새로 읽기', hint: safe ? '지금 표에 내가 고친 칸만 얹는다. 같은 칸이 바뀌었으면 그때도 막는다.' : '화면을 새로 읽은 뒤 다시 한다.' })
			for (const table of error.stale) delete revs[table]
			if (again && safe) return save(ops, { force })
			if (again) bus.dispatchEvent(new Event('refresh'))
			return null
		}
		if (error.problems && !force) {
			return new Promise((resolve) => {
				let forced = false
				const list = h('ul', error.problems.slice(0, 8).map((p) => h('li', `${p.table}/${p.row} · ${p.column}: ${p.message}`)))
				const dialog = h('dialog.ask', h('h2', error.message), list,
					h('div.buttons', h('button.primary', { type: 'button', onclick: () => dialog.close() }, '고치러 가기'),
						h('button.danger', { type: 'button', onclick: () => { forced = true; dialog.close() } }, '그래도 저장')))
				dialog.addEventListener('close', () => { dialog.remove(); resolve(forced ? save(ops, { force: true, run }) : null) })
				document.body.append(dialog)
				dialog.showModal()
			})
		}
		fail(error)
		return null
	}
}

export const engineState = { online: false }

/** 한 줄 묻기. 빈 답이나 취소면 null */
export function ask(title, { value = '', hint = '', confirm = '만들기', input = true, danger = false } = {}) {
	return new Promise((resolve) => {
		let result = null
		const field = input && h('input', { type: 'text', value, autocomplete: 'off', 'aria-label': title })
		const dialog = h('dialog.ask', h('form', { method: 'dialog', onsubmit: () => { result = input ? field.value.trim() || null : true } },
			h('h2', title), hint && h('p', hint), field,
			h('div.buttons', h('button', { type: 'button', onclick: () => dialog.close() }, '취소'), h(`button.${danger ? 'danger' : 'primary'}`, { type: 'submit' }, confirm))))
		dialog.addEventListener('close', () => { dialog.remove(); resolve(result) })
		document.body.append(dialog)
		dialog.showModal()
		if (field) field.select()
	})
}
