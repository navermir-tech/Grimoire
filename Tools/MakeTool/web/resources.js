// 리소스 화면 — 찾기 · 미리보기 · 어디 쓰이는지
import { api, date, engineState, fail, go, h, link, post, size, toast } from './ui.js'

const Kinds = { '': '전부', image: '그림', gif: 'GIF', model: '3D', sound: '소리', video: '영상', asset: '언리얼 에셋' }
const ClassNames = { StaticMesh: '메시', SkeletalMesh: '뼈대 메시', Texture2D: '텍스처', Material: '머티리얼', MaterialInstanceConstant: '머티리얼 인스턴스', AnimSequence: '애니메이션', NiagaraSystem: '이펙트', SoundWave: '소리', World: '맵', Blueprint: '블루프린트', GrimSpellDefinition: '주문', GrimCreatureSpecies: '생물 종' }
const state = { q: '', kind: '', root: '', folder: '', sort: 'new' }
const ModelThumbLimit = 24 << 20

const thumbUrl = (item) => `/api/thumb?id=${encodeURIComponent(item.id)}&v=${item.mtime}`
const fileUrl = (item) => `/api/file?id=${encodeURIComponent(item.id)}&v=${item.mtime}`

/** 작은 그림. 에셋은 원본 그림으로 대신할 수 없으면 종류만 적는다. */
function thumb(item) {
	const label = h('span.kind', item.kind === 'asset' ? ClassNames[item.class] ?? item.class ?? item.ext : item.ext.toUpperCase())
	const box = h('div.thumb', label)
	if (['image', 'gif', 'model'].includes(item.kind)) {
		const image = h('img', { loading: 'lazy', alt: '', src: thumbUrl(item), onload: () => box.classList.add('ready') })
		image.addEventListener('error', async () => {
			image.remove()
			if (item.ext !== 'glb' || item.size > ModelThumbLimit) return
			const seen = new IntersectionObserver(async ([entry]) => {
				if (!entry.isIntersecting) return
				seen.disconnect()
				try {
					const { drawThumb } = await import('./model.js')
					if (!box.isConnected) return
					const data = await drawThumb(fileUrl(item))
					box.prepend(h('img', { alt: '', src: data }))
					box.classList.add('ready')
					await post('/api/thumb', { id: item.id, data })
				} catch { /* 못 그리는 것은 종류 글씨로 남는다 */ }
			})
			seen.observe(box)
		}, { once: true })
		box.prepend(image)
	}
	return box
}

export async function resourcesView(view, [id]) {
	const folders = await api('/api/folders')
	const side = h('aside.side')
	const main = h('section.shelf')
	const detail = h('div.detail', { hidden: !id })
	view.className = 'three'
	view.replaceChildren(side, main, detail)

	const pick = (root, folder) => { Object.assign(state, { root, folder }); drawSide(); load() }
	const drawSide = () => side.replaceChildren(h('button.entry', { type: 'button', className: `entry${state.root ? '' : ' on'}`, onclick: () => pick('', '') }, h('span', '모든 리소스'), h('small', folders.reduce((sum, r) => sum + r.total, 0).toLocaleString())),
		...folders.map((root) => h('section', h('h3', root.label, root.localOnly && h('em.local', '로컬 전용')),
			h('button', { type: 'button', className: `entry${state.root === root.id && !state.folder ? ' on' : ''}`, onclick: () => pick(root.id, '') }, h('span', '전체'), h('small', root.total.toLocaleString())),
			root.folders.filter((f) => {
				const depth = f.folder.split('/').length
				if (depth === 1) return true
				const parent = f.folder.slice(0, f.folder.lastIndexOf('/'))
				return state.root === root.id && (state.folder === parent || state.folder.startsWith(parent + '/'))
			}).map((f) => h('button', { type: 'button', className: `entry depth${f.folder.split('/').length}${state.root === root.id && state.folder === f.folder ? ' on' : ''}`, onclick: () => pick(root.id, f.folder) }, h('span', f.folder.split('/').at(-1)), h('small', f.count))))))

	const search = h('input', { type: 'search', placeholder: '이름 · 폴더로 찾기(재칼로프, tower, T_ …)', value: state.q, 'aria-label': '리소스 찾기' })
	let timer
	search.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(() => { state.q = search.value; load() }, 200) })
	const chips = h('div.chips')
	const drawChips = () => chips.replaceChildren(...Object.entries(Kinds).map(([kind, label]) => h(`button.chip${state.kind === kind ? '.on' : ''}`, { type: 'button', 'aria-pressed': String(state.kind === kind), onclick: () => { state.kind = kind; drawChips(); load() } }, label)))
	const sort = h('select', { 'aria-label': '차례', onchange: () => { state.sort = sort.value; load() } }, h('option', { value: 'new' }, '새것부터'), h('option', { value: 'name' }, '이름순'), h('option', { value: 'size' }, '큰 것부터'))
	sort.value = state.sort
	const count = h('small')
	const cards = h('div.cards')
	const more = h('button', { type: 'button', hidden: true, onclick: () => load(true) }, '더 보기')
	main.append(h('div.bar', h('h1', '리소스'), count, search, sort), chips, h('div.scroll', cards, more))

	let request = 0
	let shown = 0
	async function load(append = false) {
		const mine = ++request
		if (!append) shown = 0
		const result = await api('/api/resources', { ...state, offset: shown, limit: 60 })
		if (mine !== request) return
		const list = result.items.map((item) => h(`a.card${item.id === id ? '.on' : ''}`, { href: link('resources', item.id), title: item.path ?? item.id }, thumb(item), h('b', item.name), h('small', `${size(item.size)} · ${date(item.mtime)}`), item.localOnly && h('em.local', '로컬 전용')))
		if (append) cards.append(...list)
		else { cards.replaceChildren(...list); cards.parentElement.scrollTop = 0 }
		shown += result.items.length
		count.textContent = `${result.total.toLocaleString()}개`
		more.hidden = shown >= result.total
		if (!result.total) cards.append(h('p.none', '맞는 리소스가 없다. 낱말을 줄이거나 종류를 「전부」로 바꾼다.'))
	}
	drawSide()
	drawChips()
	await load()
	if (id) await showDetail(detail, id).catch((error) => detail.replaceChildren(h('p.issue', error.message)))
	// 같은 화면 안에서 고를 때는 목록을 그대로 두고 오른쪽만 바꾼다
	return { update: async ([next]) => {
		id = next
		detail.hidden = !id
		for (const card of cards.querySelectorAll('.card')) card.classList.toggle('on', Boolean(id) && card.getAttribute('href') === link('resources', id))
		if (id) await showDetail(detail, id)
	}, refresh: () => load() }
}

async function showDetail(panel, id) {
	const item = await api('/api/resource', { id })
	const preview = h('div.preview')
	const facts = h('dl.meta')
	const fact = (label, value) => facts.append(h('div', h('dt', label), h('dd', value)))
	const group = (title, list, draw) => list?.length > 0 && h('details.refs', { open: list.length <= 10 }, h('summary', `${title} ${list.length}`), h('ul', list.map((x) => h('li', draw(x)))))
	const asset = (pkg) => h('span', h('b', pkg.split('/').at(-1)), h('small', pkg.replace('/Game/', '')))
	const copy = () => navigator.clipboard.writeText(item.path ?? item.id).then(() => toast('경로를 베꼈다'), fail)
	const reimport = () => post('/api/engine/reimport', { source: item.path }).then(() => toast('에디터가 다시 가져오는 중'), fail)
	const browse = (pkg) => post('/api/engine/browse', { asset: pkg }).then(() => toast('에디터의 콘텐츠 브라우저에 띄웠다'), fail)
	const packageName = item.package ?? item.made?.[0]?.package

	panel.replaceChildren(h('section.editor',
		h('div.editor-head', h('div', h('p.where', item.kind === 'asset' ? ClassNames[item.class] ?? item.class ?? '에셋' : Kinds[item.kind]), h('h2', item.name)), h('button.quiet', { type: 'button', onclick: () => go('resources') }, '닫기')),
		item.localOnly && h('p.note.local', '로컬 전용 · 게시 금지 — 저장소나 밖으로 내보내지 않는다.'),
		preview, facts,
		h('div.actions', h('button', { type: 'button', onclick: copy }, '경로 베끼기'),
			item.path && item.made?.length > 0 && h('button', { type: 'button', disabled: !engineState.online, title: engineState.online ? '' : '언리얼 에디터가 꺼져 있다', onclick: reimport }, '다시 가져오기'),
			packageName && h('button', { type: 'button', disabled: !engineState.online, title: engineState.online ? '' : '언리얼 에디터가 꺼져 있다', onclick: () => browse(packageName) }, '에디터에서 보기')),
		group('이 원본으로 만든 에셋', item.made, (m) => h('a', { href: link('resources', m.id) }, h('b', m.name.replace('.uasset', '')), h('small', ClassNames[m.class] ?? m.class))),
		group('원본', item.sources, (s) => (s.id ? h('a', { href: link('resources', s.id) }, s.path) : h('span', s.path, s.missing && h('small', '이 PC 에 없다')))),
		group('쓰는 표의 줄', item.rows, (r) => h('a', { href: link('data', r.table, r.row) }, h('b', r.title || r.row), h('small', r.label))),
		group('쓰는 에셋 · 맵', item.usedBy, (pkg) => h('a', { href: link('resources', pkg) }, asset(pkg))),
		group('나오는 문서 · 스크립트', item.docs, (d) => h('span', d)),
		group('관련 있을 수 있는 QA', item.qa, (q) => h('span', `${q.result || '·'} `, h('b', q.id), h('small', q.text)))))

	fact('크기', size(item.size))
	fact('바뀐 날', new Date(item.mtime).toLocaleString('ko'))
	fact('경로', item.path ?? item.id)
	if (item.kind === 'image' || item.kind === 'gif') {
		const image = h('img', { src: ['tga', 'psd'].includes(item.ext) ? '' : fileUrl(item), alt: item.name, onload: () => fact('픽셀', `${image.naturalWidth} × ${image.naturalHeight}`) })
		preview.append(h('a', { href: fileUrl(item), target: '_blank', title: '새 탭에서 크게' }, image))
	} else if (item.kind === 'sound') preview.append(h('audio', { controls: true, src: fileUrl(item) }))
	else if (item.kind === 'video') preview.append(h('video', { controls: true, loop: true, src: fileUrl(item) }))
	else {
		// 에셋은 원본 파일로 대신 보여 준다
		const source = item.kind === 'asset' ? item.sources?.find((s) => s.id && /\.(glb|png|jpe?g|webp)$/i.test(s.path)) : item.ext === 'glb' ? item : null
		if (source && /\.glb$/i.test(source.path ?? source.name)) {
			preview.append(h('p.none', '3D 를 여는 중'))
			const { showModel } = await import('./model.js')
			await showModel(preview, `/api/file?id=${encodeURIComponent(source.id)}&v=${item.mtime}`, ({ triangles, animations, play }) => {
				fact('삼각형', triangles.toLocaleString())
				if (animations.length) { const select = h('select', { 'aria-label': '동작', onchange: () => play(select.value) }, animations.map((a) => h('option', a))); fact('동작', select) }
			}).catch((error) => preview.replaceChildren(h('p.none', `3D 를 열지 못했다: ${error.message}`)))
		} else if (source) preview.append(h('img', { src: `/api/file?id=${encodeURIComponent(source.id)}`, alt: item.name }))
		else preview.append(h('p.none', item.ext === 'blend' || item.ext === 'fbx' ? `${item.ext.toUpperCase()} 는 여기서 못 연다` : '원본 파일이 없어 미리보기가 없다. 「에디터에서 보기」로 연다.'))
	}
}
