// 한 칸에 여럿을 적는 열의 문법. 각 문법은 그 칸이 가리키는 것(refs)과 틀린 곳(problems)을 낸다.
// 게임 쪽 읽기와 같은 규칙이다(Source/Grimoire/Quest · Items 의 Parse 함수).

const pieces = (text, sep = '|') => text.split(sep).map((piece) => piece.trim()).filter(Boolean)
const isNone = (text) => !text || text === 'None'

const Grammars = {
	// 아이템ID:개수 를 | 로. groups 가 있으면 #묶음:개수 도 된다.
	idCount(text, meta) {
		const refs = [], problems = []
		for (const piece of pieces(text)) {
			const match = /^(#?)([^:]+?)(?::(\d+))?$/.exec(piece)
			if (!match || (match[3] !== undefined && Number(match[3]) < 1)) { problems.push(`「${piece}」 — 「ID:개수」 꼴이 아니다`); continue }
			if (match[1]) {
				if (meta.groups) refs.push({ table: meta.groups, id: match[2] })
				else problems.push(`「${piece}」 — 여기에는 묶음(#)을 못 쓴다`)
			} else refs.push({ table: meta.ref, id: match[2], column: meta.refColumn })
		}
		return { refs, problems }
	},

	idList(text, meta) {
		return { refs: pieces(text).map((id) => ({ table: meta.ref, id })), problems: [] }
	},

	// 아이템:최소-최대:무게
	reward(text, meta) {
		const refs = [], problems = []
		for (const piece of pieces(text)) {
			const match = /^([^:]+)(?::(\d+)(?:-(\d+))?)?(?::([\d.]+))?$/.exec(piece)
			if (!match) problems.push(`「${piece}」 — 「아이템:최소-최대:무게」 꼴이 아니다`)
			else {
				if (match[3] && Number(match[3]) < Number(match[2])) problems.push(`「${piece}」 — 최대가 최소보다 작다`)
				refs.push({ table: meta.ref, id: match[1] })
			}
		}
		return { refs, problems }
	},

	// Skillbook:<마법> · Item:<아이템 또는 건축 조각 — 조각이면 그것을 놓을 재료를 준다> · Bedroll, 뒤에 @액터태그
	give(text) {
		const refs = [], problems = []
		for (const piece of pieces(text)) {
			const match = /^(?:(Skillbook|Item):([^@:]+)|Bedroll)(?:@(.+))?$/.exec(piece)
			if (!match) problems.push(`「${piece}」 — Skillbook:<마법> · Item:<아이템> · Bedroll 가운데 하나여야 한다`)
			else if (match[1] === 'Item') refs.push({ table: 'Items+BuildPieces', id: match[2] })
			else if (match[1] === 'Skillbook') refs.push({ table: '@spell', id: match[2] })
		}
		return { refs, problems }
	},

	spellOrSkill(text) {
		if (isNone(text) || text.startsWith('Skill:')) return { refs: [], problems: [] }
		return { refs: [{ table: '@spell', id: text }], problems: [] }
	},

	event(text, meta, context) {
		if (isNone(text)) return { refs: [], problems: [] }
		const events = context.events ?? { exact: [], prefix: {} }
		if (events.exact.includes(text)) return { refs: [], problems: [] }
		for (const [prefix, table] of Object.entries(events.prefix)) {
			if (text.startsWith(prefix) && text.length > prefix.length) {
				return { refs: table ? [{ table, id: text.slice(prefix.length) }] : [], problems: [] }
			}
		}
		return { refs: [], problems: [`게임이 보내지 않는 이벤트 「${text}」 — 이 목표는 채울 수 없다`] }
	},
}

/** 칸 하나가 가리키는 것들. */
export function readCell(value, meta, context = {}) {
	const text = (value ?? '').trim()
	if (meta.grammar) return Grammars[meta.grammar](text, meta, context)
	if (meta.ref && !isNone(text)) return { refs: [{ table: meta.ref, id: text }], problems: [] }
	return { refs: [], problems: [] }
}

/** 다른 열의 값에 따라 달라지는 뜻(when)을 풀어 이 행에서의 열 정보를 낸다. */
export function resolveMeta(meta, values) {
	if (!meta?.when) return meta ?? {}
	const { when, ref, grammar, ...rest } = meta
	const found = when.cases[values[when.column]]
	return found ? { ...rest, ...found } : rest
}

export { isNone }
