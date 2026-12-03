// 퀘스트 화면 — 네 표(퀘스트 · 단계 · 목표 · 대사)를 한 흐름으로 본다
import { leave, rowEditor } from './editor.js'
import { api, ask, bus, fail, go, h, link, post, save } from './ui.js'

const Kinds = { Main: '주', Trial: '시험', Side: '곁' }
const number = (value) => Number(value) || 0

export async function questsView(view, [quest, table, row]) {
	const [quests, steps, objectives, dialogue] = await Promise.all(['Quests', 'QuestSteps', 'QuestObjectives', 'TowerDialogue'].map((name) => api('/api/table', { name })))
	quest = quests.rows.some((r) => r.id === quest) ? quest : quests.rows[0]?.id
	const problems = [quests, steps, objectives, dialogue].flatMap((t) => t.problems)
	const ownRows = (id) => new Set([id, ...[steps, objectives, dialogue].flatMap((t) => t.rows.filter((r) => r.values.Quest === id).map((r) => r.id))])
	const errorsOf = (id) => { const rows = ownRows(id); return problems.filter((p) => p.level === 'error' && rows.has(p.row)).length }

	const create = async () => {
		const id = await ask('새 퀘스트', { hint: '퀘스트 이름(ID)은 영어 · 숫자 · _ 로 짓는다. 제목은 만든 뒤에 적는다.' })
		if (!id) return
		const ops = [
			{ type: 'add', table: 'Quests', row: id, values: { Title: '새 퀘스트', Kind: 'Side', AutoStart: 'False', TrialCircle: '0', RequireCircleConditions: 'False', RequiresQuest: 'None', RequiresStep: '0', RewardXP: '0', RewardSpell: 'None', NextQuest: 'None', RewardSol: '0' } },
			{ type: 'add', table: 'QuestSteps', row: `${id}_00`, values: { Quest: id, Step: '0', Text: '무엇을 하는 단계인지 적는다', TimeLimitSeconds: '0', PropsTag: 'None' } },
			{ type: 'add', table: 'QuestObjectives', row: `${id}_00_Talk`, values: { Quest: id, Step: '0', Type: 'TalkToNpc', Target: 'Master', State: 'None', Compare: 'AtLeast', Value: '0', Count: '1', Text: '스승과 대화' } },
		]
		if (await save(ops)) go('quests', id, 'Quests', id)
	}

	const side = h('aside.side', h('button.wide', { type: 'button', onclick: () => create().catch(fail) }, '새 퀘스트'),
		h('section', quests.rows.map((r) => { const errors = errorsOf(r.id); return h(`a.entry.tall${r.id === quest ? '.on' : ''}`, { href: link('quests', r.id) }, h('span', r.values.Title || r.id, h('small', `${Kinds[r.values.Kind] ?? r.values.Kind} · ${steps.rows.filter((s) => s.values.Quest === r.id).length}단계`)), errors > 0 && h('b.errors', { title: `오류 ${errors}` }, errors)) })))
	const flow = h('section.flow')
	const detail = h('div.detail', { hidden: !row })
	view.className = 'three'
	view.replaceChildren(side, flow, detail)
	if (!quest) return flow.append(h('p', '아직 퀘스트가 없다. 왼쪽에서 만든다.'))

	const current = quests.rows.find((r) => r.id === quest)
	const open = (t, r) => link('quests', quest, t, r)
	const bad = (id) => problems.some((p) => p.level === 'error' && p.row === id)
	const on = (t, r) => (t === table && r === row ? '.on' : '') + (bad(r) ? '.bad' : '')
	const mySteps = steps.rows.filter((r) => r.values.Quest === quest).sort((a, b) => number(a.values.Step) - number(b.values.Step))

	/** at 번 단계부터 뒤를 by 만큼 민다 — 단계 · 목표 · 대사 · 다른 퀘스트의 시작 조건까지 */
	const shift = (at, by) => [
		...[['QuestSteps', steps], ['QuestObjectives', objectives], ['TowerDialogue', dialogue]].flatMap(([name, data]) => data.rows.filter((r) => r.values.Quest === quest && number(r.values.Step) >= at).map((r) => ({ type: 'set', table: name, row: r.id, values: { Step: String(number(r.values.Step) + by) } }))),
		...quests.rows.filter((r) => r.values.RequiresQuest === quest && number(r.values.RequiresStep) >= at && number(r.values.RequiresStep) < 900).map((r) => ({ type: 'set', table: 'Quests', row: r.id, values: { RequiresStep: String(number(r.values.RequiresStep) + by) } })),
	]
	const freeName = (data, base) => { let name = base; for (let i = 2; data.rows.some((r) => r.id === name); i++) name = `${base}_${i}`; return name }
	const addStep = async (at) => {
		const pad = String(at).padStart(2, '0')
		const stepName = freeName(steps, `${quest}_${pad}`)
		const previous = mySteps[at - 1]
		const before = objectives.rows.filter((r) => r.values.Quest === quest && number(r.values.Step) === at - 1).at(-1)
		const ops = [...shift(at, 1),
			{ type: 'add', table: 'QuestSteps', row: stepName, after: previous?.id, values: { Quest: quest, Step: String(at), Text: '무엇을 하는 단계인지 적는다', TimeLimitSeconds: '0', PropsTag: 'None' } },
			{ type: 'add', table: 'QuestObjectives', row: freeName(objectives, `${stepName}_Talk`), after: before?.id, values: { Quest: quest, Step: String(at), Type: 'TalkToNpc', Target: 'Master', State: 'None', Compare: 'AtLeast', Value: '0', Count: '1', Text: '스승과 대화' } }]
		if (await save(ops)) go('quests', quest, 'QuestSteps', stepName)
	}
	const removeStep = async (step) => {
		const at = number(step.values.Step)
		const owned = [['QuestObjectives', objectives], ['TowerDialogue', dialogue]].flatMap(([name, data]) => data.rows.filter((r) => r.values.Quest === quest && number(r.values.Step) === at).map((r) => ({ type: 'delete', table: name, row: r.id })))
		if (!(await ask(`${at}단계를 지울까?`, { input: false, danger: true, confirm: '지우기', hint: `목표 · 대사 ${owned.length}줄도 함께 지우고 뒤 단계 번호를 당긴다. 「기록」에서 되돌릴 수 있다.` }))) return
		if (await save([{ type: 'delete', table: 'QuestSteps', row: step.id }, ...owned, ...shift(at + 1, -1)])) go('quests', quest)
	}
	const addObjective = async (step) => {
		const name = freeName(objectives, `${step.id}_Goal`)
		const last = objectives.rows.filter((r) => r.values.Quest === quest && number(r.values.Step) === number(step.values.Step)).at(-1)
		if (await save([{ type: 'add', table: 'QuestObjectives', row: name, after: last?.id, values: { Quest: quest, Step: step.values.Step, Type: 'TalkToNpc', Target: 'Master', State: 'None', Compare: 'AtLeast', Value: '0', Count: '1', Text: '새 목표' } }])) go('quests', quest, 'QuestObjectives', name)
	}

	const clone = async () => {
		let free = `${quest}_2`
		for (let i = 3; quests.rows.some((r) => r.id === free); i++) free = `${quest}_${i}`
		const to = await ask(`「${current.values.Title}」 을 복제해 새로 만들기`, { value: free, confirm: '복제', hint: `단계 ${mySteps.length}개와 그 목표 · 대사를 통째로 베낀다. 새 퀘스트 이름(ID)은 영어 · 숫자 · _ 로 짓는다.` })
		if (to && await save(null, { run: (force) => post('/api/clone-quest', { from: quest, to, force }) })) go('quests', to, 'Quests', to)
	}

	const v = current.values
	const fact = (label, value, href) => value && value !== 'None' && value !== '0' && h('div', h('dt', label), h('dd', href ? h('a', { href }, value) : value))
	const requires = quests.rows.find((r) => r.id === v.RequiresQuest)
	const next = quests.rows.find((r) => r.id === v.NextQuest)
	flow.append(h(`header.quest${on('Quests', quest)}`, h('a.cover', { href: open('Quests', quest), 'aria-label': '퀘스트 고치기' }), h('p.where', `${Kinds[v.Kind] ?? v.Kind} 퀘스트 · ${quest}`), h('h1', v.Title || quest), h('p', v.Summary),
		h('dl', fact('먼저 할 것', requires && `${requires.values.Title}${v.RequiresStep !== '0' ? ` · ${number(v.RequiresStep) >= 900 ? '끝낸 뒤' : v.RequiresStep + '단계부터'}` : ''}`, requires && link('quests', requires.id)),
			fact('경험치', v.RewardXP), fact('솔', v.RewardSol), fact('마법', v.RewardSpell), fact('아이템', v.RewardItems.replaceAll('|', ', ')), fact('이어지는 퀘스트', next?.values.Title, next && link('quests', next.id))),
		h('div.actions', h('button', { type: 'button', onclick: () => clone().catch(fail) }, '복제해서 새로 만들기'))))

	const list = h('ol.steps')
	for (const step of mySteps) {
		const at = number(step.values.Step)
		const same = (r) => r.values.Quest === quest && number(r.values.Step) === at
		list.append(h(`li${on('QuestSteps', step.id)}`, { 'data-step': at },
			h('div.step', h('a.text', { href: open('QuestSteps', step.id) }, step.values.Text || '(설명 없음)'),
				h('p.facts', number(step.values.TimeLimitSeconds) > 0 && h('span', `${step.values.TimeLimitSeconds}초 안에`), step.values.TimeOfDayOnStart && h('span', `시각 ${step.values.TimeOfDayOnStart}`), step.values.Give && h('span', `받음 ${step.values.Give.replaceAll('|', ', ')}`)),
				h('ul.goals', objectives.rows.filter(same).map((o) => h(`li${on('QuestObjectives', o.id)}`, h('a', { href: open('QuestObjectives', o.id) }, h('b', o.values.Text || o.values.Type), h('small', `${o.values.Type} ${o.values.Target === 'None' ? '' : o.values.Target}${number(o.values.Count) > 1 ? ` × ${o.values.Count}` : ''}`))))),
				dialogue.rows.filter(same).map((d) => h(`a.talk${on('TowerDialogue', d.id)}`, { href: open('TowerDialogue', d.id) }, h('small', d.values.Npc === 'None' ? '모두' : d.values.Npc), d.values.Lines.split('|')[0])),
				h('div.step-actions', h('button.quiet', { type: 'button', onclick: () => addObjective(step).catch(fail) }, '목표 더하기'), h('button.quiet', { type: 'button', onclick: () => addStep(at + 1).catch(fail) }, '다음에 단계 넣기'), h('button.quiet.danger', { type: 'button', onclick: () => removeStep(step).catch(fail) }, '단계 지우기')))))
	}
	flow.append(list)
	if (!mySteps.length) flow.append(h('button', { type: 'button', onclick: () => addStep(0).catch(fail) }, '첫 단계 만들기'))
	const loose = dialogue.rows.filter((r) => r.values.Quest === quest && number(r.values.Step) < 0)
	if (loose.length) flow.append(h('section.loose', h('h3', '진행 중 · 끝낸 뒤 대사'), loose.map((d) => h(`a.talk${on('TowerDialogue', d.id)}`, { href: open('TowerDialogue', d.id) }, h('small', number(d.values.Step) === -1 ? '진행 중' : '끝낸 뒤'), d.values.Lines.split('|')[0]))))

	if (row) {
		try {
			detail.append(await rowEditor({ table, row, onsaved: () => bus.dispatchEvent(new Event('refresh')), onclosed: () => go('quests', quest) }))
			flow.querySelector('.on')?.scrollIntoView({ block: 'nearest' })
		} catch { detail.hidden = true }
	}
	return { leave: () => leave(detail), busy: () => Boolean(detail.querySelector('[data-dirty="1"]')), scroll: flow }
}
