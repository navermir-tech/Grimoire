// 데이터 층 — 표 읽기 · 검증 · 쓰기. 화면(server.mjs)과 Claude(cli.mjs)가 같은 것을 쓴다.
import crypto from 'node:crypto'
import fs from 'node:fs'
import path from 'node:path'
import { Root, SavedDir, ToolDir, gitState, isInside, loadConfig, readJson, toPosix, writeFileAtomic } from './config.mjs'
import { formatCsv, makeCell, parseCsv } from './csv.mjs'
import { scanSource } from './cpp.mjs'
import { isNone, readCell, resolveMeta } from './grammar.mjs'

const NumberTypes = new Set(['int32', 'int64', 'uint8', 'float', 'double'])
const hash = (text) => crypto.createHash('sha1').update(text).digest('hex').slice(0, 12)

/** 사용자에게 그대로 보여도 되는 오류 */
export class UserError extends Error {
	constructor(message, detail = {}) { super(message); Object.assign(this, detail); this.isUserError = true }
}

export class DataStore {
	constructor(config = loadConfig()) {
		this.config = config
		this.dir = path.join(Root, config.dataDir)
		this.cache = new Map()
		this.source = null
		this.assets = null
	}

	// ── 스키마 ──

	refreshSource() { this.source = null; this.schemaFile = null; this.schemas = null; this.assets = null }

	getSource() { return (this.source ??= scanSource()) }

	getSchemaFile() { return (this.schemaFile ??= readJson(path.join(ToolDir, 'schema.json'))) }

	listTables() {
		if (this.tables && Date.now() - this.tablesAt < 500) return this.tables
		const schema = this.getSchemaFile()
		const files = fs.readdirSync(this.dir, { recursive: true }).map((f) => toPosix(String(f))).filter((f) => f.endsWith('.csv'))
		const order = Object.keys(schema.tables)
		const rank = (name) => (order.includes(name) ? order.indexOf(name) : order.length)
		this.tables = files.map((file) => ({ name: path.basename(file, '.csv'), file })).sort((a, b) => rank(a.name) - rank(b.name) || a.name.localeCompare(b.name))
		this.tablesAt = Date.now()
		return this.tables
	}

	tableFile(name) {
		const found = this.listTables().find((t) => t.name === name)
		if (!found) throw new UserError(`「${name}」 표가 없다. 있는 표: ${this.listTables().map((t) => t.name).join(', ')}`)
		const file = path.join(this.dir, found.file)
		if (!isInside(path.join(Root, 'Content'), file)) throw new UserError(`${name} 표가 이 체크아웃 밖에 있다`)
		return file
	}

	getSchema(name) {
		this.schemas ??= new Map()
		const table = this.getTable(name)
		const key = `${name}:${table.columns.join(',')}`
		if (this.schemas.has(key)) return this.schemas.get(key)
		const meta = this.getSchemaFile().tables[name] ?? {}
		const source = this.getSource()
		const struct = new Map((source.structs[meta.struct] ?? []).map((c) => [c.name, c]))
		const columns = table.columns.slice(1).map((column) => {
			const field = struct.get(column)
			const extra = meta.columns?.[column] ?? {}
			const type = field?.type ?? this.inferType(table, column)
			const values = extra.values?.map((v) => ({ name: v, help: '' })) ?? source.enums[type]
			return { name: column, label: column, help: '', ...field, type, ...extra, values, inStruct: Boolean(field) }
		})
		const schema = {
			name, label: meta.label ?? name, group: meta.group ?? '그 밖', title: meta.title, key: table.columns[0],
			struct: meta.struct, unused: meta.unused, warning: meta.warning, ordered: meta.ordered, sequence: meta.sequence, nameRef: meta.nameRef,
			reload: meta.reload ?? [], applies: meta.reload?.length ? 'now' : meta.applies ?? 'none', file: toPosix(path.relative(Root, table.file)), columns,
			missing: [...struct.keys()].filter((c) => !table.columns.includes(c)),
		}
		this.schemas.set(key, schema)
		return schema
	}

	inferType(table, column) {
		const values = table.rows.map((r) => r.values[column]).filter((v) => v !== '')
		if (values.length && values.every((v) => /^(true|false)$/i.test(v))) return 'bool'
		if (values.length && values.every((v) => /^-?\d+(\.\d+)?$/.test(v))) return values.some((v) => v.includes('.')) ? 'float' : 'int32'
		return 'FString'
	}

	// ── 읽기 ──

	getTable(name) {
		const file = this.tableFile(name)
		const stat = fs.statSync(file)
		const cached = this.cache.get(name)
		if (cached && cached.mtimeMs === stat.mtimeMs && cached.size === stat.size) return cached
		const text = fs.readFileSync(file, 'utf8')
		const table = { ...this.parseTable(name, text), file, mtimeMs: stat.mtimeMs, size: stat.size }
		this.cache.set(name, table)
		return table
	}

	parseTable(name, text) {
		const doc = parseCsv(text)
		if (!doc.rows.length) throw new UserError(`「${name}」 표가 비었다`)
		const columns = doc.rows[0].map((c) => c.value.trim())
		const rows = []
		doc.rows.forEach((cells, line) => {
			if (line === 0 || (cells.length === 1 && cells[0].value === '')) return
			rows.push({ id: cells[0].value, line, values: Object.fromEntries(columns.map((c, i) => [c, cells[i]?.value ?? ''])), cellCount: cells.length })
		})
		return { name, text, doc, columns, rows, rev: hash(text) }
	}

	getRow(name, id) {
		const row = this.getTable(name).rows.find((r) => r.id === id)
		if (!row) throw new UserError(`${name} 에 「${id}」 행이 없다`)
		return row
	}

	/** 표 이름 또는 특별한 목록(@spell · @species · @tag · Items.Groups · A+B)에 있는 이름들 */
	listIds(target, column) {
		if (!target) return []
		if (target.includes('+')) return [...new Set(target.split('+').flatMap((t) => this.listIds(t)))]
		if (target === '@tag') return this.getSource().tags
		if (target.startsWith('@')) {
			this.assets ??= {
				'@spell': this.listAssets('Content/Grimoire/Magic/Spells', 'DA_Spell_'),
				'@species': this.listAssets('Content/Grimoire/Creatures/Species', 'DA_Creature_'),
			}
			return this.assets[target] ?? []
		}
		if (target.includes('.')) {
			const [table, col] = target.split('.')
			return [...new Set(this.getTable(table).rows.flatMap((r) => r.values[col].split('|').map((v) => v.trim()).filter(Boolean)))]
		}
		const table = this.getTable(target)
		return column && column !== table.columns[0] ? table.rows.map((r) => r.values[column]) : table.rows.map((r) => r.id)
	}

	listAssets(dir, prefix) {
		const full = path.join(Root, dir)
		if (!fs.existsSync(full)) return []
		return fs.readdirSync(full).filter((f) => f.startsWith(prefix) && f.endsWith('.uasset')).map((f) => f.slice(prefix.length, -'.uasset'.length))
	}

	// ── 검증 ──

	/** @returns {{level:'error'|'warn', table, row, column, message}[]} */
	validateTable(name) { return this.checkTable(name, this.getTable(name)) }

	checkTable(name, table) {
		const schema = this.getSchema(name)
		const out = []
		const add = (level, row, column, message) => out.push({ level, table: name, row, column, message })
		const events = this.getSchemaFile().events
		const idCache = new Map()
		const has = (ref) => {
			const key = `${ref.table}|${ref.column ?? ''}`
			if (!idCache.has(key)) idCache.set(key, new Set(this.listIds(ref.table, ref.column).map((v) => v.toLowerCase())))
			return idCache.get(key).has(ref.id.toLowerCase())
		}

		if (schema.struct) {
			for (const column of schema.columns) if (!column.inStruct) add('warn', '', column.name, `게임 코드(${schema.struct})에 없는 열이라 무시된다`)
			for (const column of schema.missing) add('warn', '', column, `게임 코드에는 있는데 표에 없는 열이다(기본값이 쓰인다)`)
		}
		const seen = new Map()
		for (const row of table.rows) {
			if (!row.id) add('error', row.id, schema.key, `${row.line + 1}번째 줄의 행 이름이 비었다`)
			else if (/[\s,"]/.test(row.id)) add('error', row.id, schema.key, '행 이름에 빈칸 · 쉼표 · 따옴표를 쓸 수 없다')
			const lower = row.id.toLowerCase()
			if (seen.has(lower)) add('error', row.id, schema.key, '같은 이름의 행이 또 있다(대소문자는 안 가린다)')
			seen.set(lower, row)
			if (row.cellCount !== table.columns.length) add('error', row.id, '', `칸이 ${row.cellCount}개다 — 열은 ${table.columns.length}개`)
			if (schema.nameRef && row.id && !has({ table: schema.nameRef, id: row.id })) add('error', row.id, schema.key, `${this.labelOf(schema.nameRef)}에 같은 이름이 없다`)
			for (const column of schema.columns) {
				const value = row.values[column.name] ?? ''
				const meta = resolveMeta(column, row.values)
				if (meta.required && isNone(value.trim())) { add('error', row.id, column.name, '비울 수 없다'); continue }
				if (value.trim() === '') continue
				if (NumberTypes.has(column.type)) {
					const number = Number(value)
					if (!Number.isFinite(number)) { add('error', row.id, column.name, `수가 아니다: 「${value}」`); continue }
					if (column.type.includes('int') && !Number.isInteger(number)) add('error', row.id, column.name, `정수여야 한다: ${value}`)
					if (column.min !== undefined && number < column.min) add('error', row.id, column.name, `${column.min} 이상이어야 한다: ${value}`)
					if (column.max !== undefined && number > column.max) add('error', row.id, column.name, `${column.max} 이하여야 한다: ${value}`)
				}
				if (column.type === 'bool' && !/^(true|false|0|1|yes|no)$/i.test(value)) add('error', row.id, column.name, `True 또는 False 여야 한다: 「${value}」`)
				if (column.values && !column.values.some((v) => v.name.toLowerCase() === value.trim().toLowerCase())) add('error', row.id, column.name, `고를 수 없는 값 「${value}」 — ${column.values.map((v) => v.name).join(' · ')}`)
				if (column.pattern && !new RegExp(column.pattern).test(value)) add('error', row.id, column.name, `쓸 수 없는 꼴 「${value}」`)
				const { refs, problems } = readCell(value, meta, { events })
				for (const problem of problems) add('error', row.id, column.name, problem)
				for (const ref of refs) if (!has(ref)) add('error', row.id, column.name, `${this.labelOf(ref.table)}에 「${ref.id}」 가 없다`)
			}
		}
		if (schema.sequence) this.checkSequence(schema, table, add)
		if (name === 'QuestSteps') {
			const done = new Set(this.getTable('QuestObjectives').rows.map((r) => `${r.values.Quest}/${Number(r.values.Step)}`))
			for (const row of table.rows) if (!done.has(`${row.values.Quest}/${Number(row.values.Step)}`)) add('error', row.id, 'Step', '이 단계에 목표가 하나도 없다 — 지나갈 수 없다')
		}
		if (name === 'QuestObjectives') {
			const steps = new Set(this.getTable('QuestSteps').rows.map((r) => `${r.values.Quest}/${Number(r.values.Step)}`))
			for (const row of table.rows) if (!steps.has(`${row.values.Quest}/${Number(row.values.Step)}`)) add('error', row.id, 'Step', `${row.values.Quest} 에 ${row.values.Step} 단계가 없다`)
		}
		if (name === 'Quests') {
			const started = new Set(this.getTable('QuestSteps').rows.map((r) => r.values.Quest))
			for (const row of table.rows) if (!started.has(row.id)) add('error', row.id, schema.key, '단계가 하나도 없다')
		}
		return out
	}

	checkSequence(schema, table, add) {
		const { by, column, from } = schema.sequence
		const groups = Map.groupBy(table.rows, (r) => r.values[by])
		for (const [group, rows] of groups) {
			const numbers = rows.map((r) => Number(r.values[column])).sort((a, b) => a - b)
			numbers.forEach((number, i) => {
				if (number !== from + i) {
					const row = rows.find((r) => Number(r.values[column]) === number)
					if (numbers.indexOf(number) === numbers.lastIndexOf(number) || numbers.indexOf(number) !== i) add('error', row.id, column, `${group} 의 번호가 이어지지 않는다 — ${from + i} 이어야 하는데 ${number}`)
				}
			})
		}
	}

	validateAll() { return this.listTables().flatMap((t) => this.validateTable(t.name)) }

	labelOf(target) {
		const special = { '@spell': '주문 에셋(DA_Spell_…)', '@species': '생물 종(DA_Creature_…)', '@tag': '등록된 태그' }
		if (special[target]) return special[target]
		if (target?.includes('+')) return target.split('+').map((t) => this.labelOf(t)).join(' · ')
		if (target?.includes('.')) return '아이템 묶음'
		return `${this.getSchemaFile().tables[target]?.label ?? target} 표`
	}

	// ── 따라가기 ──

	outgoing(name, id) {
		const row = this.getRow(name, id)
		const events = this.getSchemaFile().events
		const out = []
		for (const column of this.getSchema(name).columns) {
			const { refs } = readCell(row.values[column.name], resolveMeta(column, row.values), { events })
			for (const ref of refs) {
				const table = ref.table?.split('+').find((t) => this.listIds(t).some((v) => v.toLowerCase() === ref.id.toLowerCase())) ?? ref.table
				out.push({ ...ref, table, column: column.name, label: column.label })
			}
		}
		return out
	}

	incoming(name, id) {
		const out = []
		const lower = id.toLowerCase()
		const events = this.getSchemaFile().events
		for (const { name: other } of this.listTables()) {
			const schema = this.getSchema(other)
			if (schema.nameRef === name && this.getTable(other).rows.some((r) => r.id.toLowerCase() === lower)) out.push({ table: other, row: id, column: schema.key, label: schema.label })
			const columns = schema.columns.filter((c) => c.ref || c.grammar || c.when)
			if (!columns.length) continue
			for (const row of this.getTable(other).rows) {
				for (const column of columns) {
					const { refs } = readCell(row.values[column.name], resolveMeta(column, row.values), { events })
					if (refs.some((r) => r.table?.split('+').includes(name) && r.id.toLowerCase() === lower)) {
						out.push({ table: other, row: row.id, column: column.name, label: `${schema.label} · ${column.label}`, title: schema.title ? row.values[schema.title] : '' })
					}
				}
			}
		}
		return out
	}

	search(query, { table } = {}) {
		const words = query.toLowerCase().split(/\s+/).filter(Boolean)
		const out = []
		for (const t of this.listTables()) {
			if (table && t.name !== table) continue
			const schema = this.getSchema(t.name)
			for (const row of this.getTable(t.name).rows) {
				const text = Object.values(row.values).join('\n').toLowerCase()
				if (words.every((w) => text.includes(w))) {
					const hit = Object.entries(row.values).find(([, v]) => v.toLowerCase().includes(words[0]))
					out.push({ table: t.name, label: schema.label, row: row.id, title: schema.title ? row.values[schema.title] : '', column: hit?.[0], value: hit?.[1] })
				}
			}
		}
		return out
	}

	// ── 쓰기 ──

	/**
	 * 바꾸기 여럿을 한 번에. 새 오류가 생기면 아무것도 쓰지 않는다(force 로 넘긴다).
	 * op: {type:'set', table, row, values:{열:값}, expect?:{열:보고 있던 값}}
	 *     {type:'add', table, row, values, after?}
	 *     {type:'delete', table, row}   {type:'rename', table, row, to}   {type:'move', table, row, after|null}
	 * revs: {표: 읽었을 때의 해시}. 그 뒤로 파일이 바뀌었으면 쓰지 않고 알린다.
	 */
	apply(ops, { who = '', force = false, dry = false, revs = {} } = {}) {
		if (!dry) this.checkWritable()
		return this.withLock(() => {
			const names = [...new Set(ops.map((op) => op.table))]
			const stale = names.filter((name) => revs[name] && revs[name] !== this.getTable(name).rev)
			if (stale.length) throw new UserError(`읽은 뒤로 ${stale.map((name) => this.getSchema(name).label).join(' · ')} 표가 다른 곳에서 바뀌었다. 덮어쓰지 않았다`, { conflict: true, stale })
			const before = new Map(names.map((name) => [name, this.getTable(name).text]))
			const errorKey = (p) => `${p.table}|${p.row}|${p.column}|${p.message}`
			const related = this.listTables().map((t) => t.name)
			const known = new Set(related.flatMap((name) => this.validateTable(name)).filter((p) => p.level === 'error').map(errorKey))

			const docs = new Map(names.map((name) => [name, parseCsv(before.get(name))]))
			for (const op of ops) this.applyOp(docs.get(op.table), op)
			const after = new Map([...docs].map(([name, doc]) => [name, formatCsv(doc)]))

			const saved = new Map(names.map((name) => [name, this.cache.get(name)]))
			let problems
			try {
				for (const name of names) this.cache.set(name, { ...this.parseTable(name, after.get(name)), file: saved.get(name).file, mtimeMs: saved.get(name).mtimeMs, size: saved.get(name).size })
				problems = related.flatMap((name) => this.checkTable(name, this.cache.get(name) ?? this.getTable(name))).filter((p) => p.level === 'error' && !known.has(errorKey(p)))
			} finally {
				for (const [name, table] of saved) this.cache.set(name, table)
			}
			if (problems.length && !force) throw new UserError(`저장하면 오류 ${problems.length}개가 새로 생긴다`, { problems })
			const changed = names.filter((name) => before.get(name) !== after.get(name))
			const reload = [...new Set(changed.flatMap((name) => this.getSchema(name).reload))]
			if (dry || !changed.length) return { changed, reload, problems, dry }
			const entry = { time: new Date().toISOString(), who, summary: ops.map(describeOp), files: changed.map((name) => ({ name, before: before.get(name), after: hash(after.get(name)) })) }
			// 엑셀 · git 처럼 잠금을 모르는 것이 그 사이 썼는지 마지막으로 한 번 더 본다
			for (const name of changed) if (fs.readFileSync(this.tableFile(name), 'utf8') !== before.get(name)) throw new UserError(`저장하는 사이 ${name} 표가 바뀌었다. 아무것도 쓰지 않았다`, { conflict: true, stale: [name] })
			for (const name of changed) { writeFileAtomic(this.tableFile(name), after.get(name)); this.cache.delete(name) }
			const id = this.writeHistory(entry)
			return { changed, reload, problems, id, revs: Object.fromEntries(changed.map((name) => [name, hash(after.get(name))])), applies: Object.fromEntries(changed.map((name) => [name, this.getSchema(name).applies])) }
		})
	}

	/** git 이 합치는 중이면 쓰지 않는다 — 충돌 표시가 든 파일을 망가뜨리거나 합치기 커밋에 섞인다 */
	checkWritable() {
		const state = gitState()
		if (state.merging) throw new UserError(`지금 이 체크아웃(${state.branch || '떨어진 HEAD'})은 git 이 합치는 중이라 저장할 수 없다. 합치기가 끝난 뒤 다시 한다`, { merging: true })
	}

	/** 퀘스트 하나를 단계 · 목표 · 대사까지 통째로 새 이름으로 베끼는 일들 */
	cloneQuest(from, to, title) {
		const quest = this.getRow('Quests', from)
		if (!/^[A-Za-z]\w*$/.test(to ?? '')) throw new UserError('퀘스트 이름은 영어로 시작해 영어 · 숫자 · _ 로 짓는다')
		if (this.getTable('Quests').rows.some((r) => r.id.toLowerCase() === to.toLowerCase())) throw new UserError(`「${to}」 퀘스트가 이미 있다`)
		const { Name, [this.getTable('Quests').columns[0]]: _, ...values } = quest.values
		// 저절로 시작 · 서클 시험 · 다음 퀘스트는 원본만의 것이다 — 그대로 베끼면 둘이 부딪힌다
		Object.assign(values, { Title: title || `${values.Title} (사본)`, AutoStart: 'False', NextQuest: 'None' })
		if (values.Kind === 'Trial') Object.assign(values, { Kind: 'Side', TrialCircle: '0', RequireCircleConditions: 'False' })
		const ops = [{ type: 'add', table: 'Quests', row: to, after: from, values }]
		for (const table of ['QuestSteps', 'QuestObjectives', 'TowerDialogue']) {
			const { rows, columns } = this.getTable(table)
			for (const row of rows.filter((r) => r.values.Quest === from)) {
				const { [columns[0]]: id, ...cells } = row.values
				ops.push({ type: 'add', table, row: id.startsWith(from) ? to + id.slice(from.length) : `${to}_${id}`, values: { ...cells, Quest: to } })
			}
		}
		return ops
	}

	/** 이 에셋 · 원본 파일을 쓰는 표의 줄 */
	rowsUsing(packages, file) {
		const needles = [...packages, file].filter(Boolean).map((n) => n.toLowerCase())
		const out = []
		const uses = (value) => needles.some((n) => { const at = value.toLowerCase().indexOf(n); return at >= 0 && !/[\w/]/.test(value[at + n.length] ?? '') })
		for (const { name } of this.listTables()) {
			const schema = this.getSchema(name)
			for (const row of this.getTable(name).rows) {
				const column = schema.columns.find((c) => row.values[c.name]?.includes('/') && uses(row.values[c.name]))
				if (column) out.push({ table: name, row: row.id, column: column.name, label: `${schema.label} · ${column.label}`, title: schema.title ? row.values[schema.title] : '' })
			}
		}
		for (const item of packages) {
			const special = /\/DA_(Spell|Creature)_(\w+)$/.exec(item)
			if (special) out.push(...this.incoming(special[1] === 'Spell' ? '@spell' : '@species', special[2]))
		}
		return out
	}

	applyOp(doc, op) {
		const columns = doc.rows[0].map((c) => c.value.trim())
		const find = (id) => doc.rows.findIndex((cells, i) => i > 0 && cells[0].value === id)
		const quotedColumn = (index) => {
			const cells = doc.rows.slice(1).map((r) => r[index]).filter((c) => c && c.value !== '')
			return cells.length > 0 && cells.filter((c) => c.raw.startsWith('"')).length * 2 > cells.length
		}
		const setCell = (row, column, value) => {
			const index = columns.indexOf(column)
			if (index < 0) throw new UserError(`${op.table} 에 「${column}」 열이 없다. 있는 열: ${columns.join(', ')}`)
			if (row[index]?.value === String(value)) return
			row[index] = makeCell(value, row[index] ? row[index].raw.startsWith('"') : quotedColumn(index))
		}
		const index = find(op.row)
		if (op.type === 'add') {
			if (!op.row) throw new UserError('새 행의 이름이 비었다')
			if (index >= 0) throw new UserError(`${op.table} 에 「${op.row}」 가 이미 있다`)
			const row = columns.map((column, i) => (i === 0 ? makeCell(op.row) : makeCell(op.values?.[column] ?? '', quotedColumn(i) && op.values?.[column] !== undefined)))
			for (const column of Object.keys(op.values ?? {})) if (!columns.includes(column)) throw new UserError(`${op.table} 에 「${column}」 열이 없다`)
			const at = op.after ? find(op.after) : -1
			const blankTail = doc.rows.length > 1 && doc.rows.at(-1).length === 1 && doc.rows.at(-1)[0].value === '' ? 1 : 0
			doc.rows.splice(at >= 0 ? at + 1 : doc.rows.length - blankTail, 0, row)
			return
		}
		if (index < 0) throw new UserError(`${op.table} 에 「${op.row}」 행이 없다`, { conflict: true })
		const row = doc.rows[index]
		if (op.type === 'set') {
			for (const [column, expected] of Object.entries(op.expect ?? {})) {
				const now = row[columns.indexOf(column)]?.value ?? ''
				if (now !== expected && now !== String(op.values[column])) throw new UserError(`그 사이 「${op.row}」 의 ${column} 이 바뀌었다: 지금 「${now}」`, { conflict: true })
			}
			for (const [column, value] of Object.entries(op.values)) {
				if (column === columns[0]) throw new UserError('행 이름은 「이름 바꾸기」로 바꾼다')
				setCell(row, column, value)
			}
		} else if (op.type === 'delete') doc.rows.splice(index, 1)
		else if (op.type === 'rename') {
			if (find(op.to) >= 0) throw new UserError(`「${op.to}」 가 이미 있다`)
			row[0] = makeCell(op.to, row[0].raw.startsWith('"'))
		} else if (op.type === 'move') {
			doc.rows.splice(index, 1)
			doc.rows.splice(op.after ? find(op.after) + 1 : 1, 0, row)
		} else throw new UserError(`모르는 일: ${op.type}`)
	}

	// ── 기록 · 되돌리기 ──

	get historyDir() { return path.join(SavedDir, 'history') }

	writeHistory(entry) {
		const id = entry.time.replace(/[:.]/g, '-')
		writeFileAtomic(path.join(this.historyDir, `${id}.json`), JSON.stringify(entry))
		const files = fs.readdirSync(this.historyDir).filter((f) => f.endsWith('.json')).sort()
		for (const file of files.slice(0, Math.max(0, files.length - this.config.historyKeep))) fs.rmSync(path.join(this.historyDir, file))
		return id
	}

	listHistory(limit = 50) {
		if (!fs.existsSync(this.historyDir)) return []
		return fs.readdirSync(this.historyDir).filter((f) => f.endsWith('.json')).sort().reverse().slice(0, limit).map((file) => {
			const entry = readJson(path.join(this.historyDir, file))
			return { id: file.slice(0, -5), time: entry.time, who: entry.who, summary: entry.summary, tables: entry.files.map((f) => f.name) }
		})
	}

	undo(id, { who = '' } = {}) {
		this.checkWritable()
		return this.withLock(() => {
			const target = id ?? this.listHistory(1)[0]?.id
			if (!target || !/^[\w-]+$/.test(target)) throw new UserError('되돌릴 것이 없다')
			const entry = readJson(path.join(this.historyDir, `${target}.json`))
			for (const file of entry.files) if (this.getTable(file.name).rev !== file.after) throw new UserError(`${file.name} 표가 그 뒤로 또 바뀌어 되돌릴 수 없다`, { conflict: true })
			const files = entry.files.map((f) => ({ name: f.name, before: this.getTable(f.name).text, after: hash(f.before) }))
			for (const file of entry.files) { writeFileAtomic(this.tableFile(file.name), file.before); this.cache.delete(file.name) }
			this.writeHistory({ time: new Date().toISOString(), who, summary: [`되돌림: ${entry.summary.join(' · ')}`], files })
			return { changed: entry.files.map((f) => f.name), reload: [...new Set(entry.files.flatMap((f) => this.getSchema(f.name).reload))] }
		})
	}

	withLock(work) {
		const lock = path.join(SavedDir, 'data.lock')
		fs.mkdirSync(SavedDir, { recursive: true })
		const until = Date.now() + 5000
		for (;;) {
			try { fs.closeSync(fs.openSync(lock, 'wx')); break } catch (error) {
				if (error.code !== 'EEXIST' && error.code !== 'EPERM') throw error
				// 쓰다 죽은 프로세스가 남긴 잠금은 10초 뒤 푼다
				const age = Date.now() - (fs.statSync(lock, { throwIfNoEntry: false })?.mtimeMs ?? Date.now())
				if (age > 10000) { fs.rmSync(lock, { force: true }); continue }
				if (Date.now() > until) throw new UserError('다른 곳에서 데이터를 쓰는 중이다. 잠시 뒤 다시 한다')
				Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 50)
			}
		}
		try { return work() } finally { fs.rmSync(lock, { force: true }) }
	}
}

function describeOp(op) {
	if (op.type === 'set') return `${op.table}/${op.row}: ${Object.entries(op.values).map(([k, v]) => `${k}=${String(v).slice(0, 40)}`).join(', ')}`
	if (op.type === 'add') return `${op.table}/${op.row} 더함`
	if (op.type === 'delete') return `${op.table}/${op.row} 지움`
	if (op.type === 'rename') return `${op.table}/${op.row} → ${op.to}`
	return `${op.table}/${op.row} 옮김`
}
