// 표를 망가뜨리지 않는지 — 사본에서만 쓴다(실제 데이터는 읽기만)
import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { after, test } from 'node:test'
import { fileURLToPath } from 'node:url'

const Repo = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..')
const Copy = fs.mkdtempSync(path.join(os.tmpdir(), 'maketool-'))
after(() => fs.rmSync(Copy, { recursive: true, force: true }))
fs.cpSync(path.join(Repo, 'Content/Grimoire/Data'), path.join(Copy, 'Content/Grimoire/Data'), { recursive: true })
fs.cpSync(path.join(Repo, 'Source'), path.join(Copy, 'Source'), { recursive: true })
fs.cpSync(path.join(Repo, 'Config'), path.join(Copy, 'Config'), { recursive: true })
for (const dir of ['Content/Grimoire/Magic/Spells', 'Content/Grimoire/Creatures/Species']) {
	fs.mkdirSync(path.join(Copy, dir), { recursive: true })
	for (const file of fs.readdirSync(path.join(Repo, dir))) if (file.startsWith('DA_')) fs.writeFileSync(path.join(Copy, dir, file), '')
}
fs.mkdirSync(path.join(Copy, '.git'))
fs.writeFileSync(path.join(Copy, '.git/HEAD'), 'ref: refs/heads/test\n')
process.env.GRIM_MAKETOOL_ROOT = Copy

const { DataStore } = await import('../lib/data.mjs')
const { formatCsv, parseCsv } = await import('../lib/csv.mjs')
const store = new DataStore()
const read = (name) => fs.readFileSync(store.tableFile(name))
const changedLines = (a, b) => { const [x, y] = [a, b].map((t) => t.toString('utf8').split('\n')); assert.equal(x.length, y.length); return x.filter((line, i) => line !== y[i]).length }

test('모든 표: 고치지 않고 되쓰면 한 바이트도 안 바뀐다', () => {
	const tables = store.listTables()
	assert.ok(tables.length >= 35)
	for (const { name } of tables) assert.ok(Buffer.from(formatCsv(parseCsv(read(name).toString('utf8')))).equals(read(name)), name)
})

test('모든 표: 한 칸을 고치면 그 줄만 바뀌고, 되돌리면 처음과 같다', () => {
	for (const { name } of store.listTables()) {
		const before = read(name)
		const row = store.getTable(name).rows.at(-1)
		const column = store.getTable(name).columns.at(-1)
		const { id } = store.apply([{ type: 'set', table: name, row: row.id, values: { [column]: '고침, "따옴표"' } }], { force: true })
		assert.equal(changedLines(before, read(name)), 1, name)
		store.undo(id)
		assert.ok(before.equals(read(name)), name)
	}
})

test('읽은 뒤로 파일이 바뀌었으면 쓰지 않는다', () => {
	const { rev, rows } = store.getTable('Items')
	const file = store.tableFile('Items')
	const original = fs.readFileSync(file)
	fs.writeFileSync(file, original.toString('utf8').replace(/\r?\n$/, '') + '\nOther,다른 세션이 더함' + ','.repeat(21) + '\n')
	const now = read('Items')
	assert.throws(() => store.apply([{ type: 'set', table: 'Items', row: rows[0].id, values: { DisplayName: '덮어쓰기' } }], { revs: { Items: rev }, force: true }), (e) => e.stale?.[0] === 'Items')
	assert.ok(now.equals(read('Items')))
	fs.writeFileSync(file, original)
})

test('보던 값이 바뀐 칸은 덮어쓰지 않는다', () => {
	const row = store.getTable('Items').rows[0]
	assert.throws(() => store.apply([{ type: 'set', table: 'Items', row: row.id, values: { DisplayName: 'x' }, expect: { DisplayName: '예전 값' } }]), (e) => e.conflict)
})

test('git 이 합치는 중이면 저장 · 되돌리기를 막는다', () => {
	const flag = path.join(Copy, '.git/MERGE_HEAD')
	fs.writeFileSync(flag, '0')
	const row = store.getTable('Items').rows[0]
	assert.throws(() => store.apply([{ type: 'set', table: 'Items', row: row.id, values: { DisplayName: 'x' } }]), (e) => e.merging)
	assert.throws(() => store.undo(), (e) => e.merging)
	fs.rmSync(flag)
})

test('없는 것을 가리키면 저장을 막는다', () => {
	const row = store.getTable('Recipes').rows[0]
	const column = store.getSchema('Recipes').columns.find((c) => c.ref === 'Items' || c.grammar === 'idCount').name
	assert.throws(() => store.apply([{ type: 'set', table: 'Recipes', row: row.id, values: { [column]: 'NoSuchThing:1' } }]), (e) => e.problems?.length > 0)
})

test('퀘스트 복제: 단계 · 목표 · 대사까지 새 이름으로, 새 오류 없이', () => {
	for (const quest of store.getTable('Quests').rows) {
		const to = `${quest.id}_Copy`
		const known = store.validateAll().filter((p) => p.level === 'error').length
		const count = (table, id) => store.getTable(table).rows.filter((r) => r.values.Quest === id).length
		const result = store.apply(store.cloneQuest(quest.id, to), { force: true })
		// 원본에 있던 오류는 사본에도 그대로 있을 수 있지만 다른 것이 새로 생기면 안 된다
		const own = store.validateAll().filter((p) => p.level === 'error' && p.row.startsWith(quest.id) && !p.row.startsWith(to)).length
		assert.ok(result.problems.length <= own, `${quest.id}: ${JSON.stringify(result.problems)}`)
		for (const table of ['QuestSteps', 'QuestObjectives', 'TowerDialogue']) assert.equal(count(table, to), count(table, quest.id))
		store.undo(result.id)
		assert.equal(store.validateAll().filter((p) => p.level === 'error').length, known)
	}
})

test('퀘스트가 주는 것: 아이템과 건축 조각(놓을 재료)은 되고 없는 이름은 막는다', () => {
	const row = store.getTable('QuestSteps').rows[0].id
	const give = (value) => store.apply([{ type: 'set', table: 'QuestSteps', row, values: { Give: value } }], { dry: true, force: true }).problems.map((p) => p.message)
	assert.deepEqual(give(`Item:${store.getTable('Items').rows[0].id}`), [])
	assert.deepEqual(give(`Item:${store.getTable('BuildPieces').rows[0].id}`), [])
	assert.equal(give('Item:NoSuch').length, 1)
})
