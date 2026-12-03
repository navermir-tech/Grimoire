// CSV 를 글자 그대로 되쓰는 읽기 · 쓰기. 고친 칸만 바뀌고 따옴표 · 줄끝 · 행 순서는 그대로 남는다.
// 문법은 언리얼 FCsvParser 와 같다: 칸은 쉼표로, 따옴표 안의 따옴표는 두 번.

/** @returns {{bom:string, eol:string, endsWithEol:boolean, rows:{raw:string,value:string}[][]}} */
export function parseCsv(text) {
	const bom = text.startsWith('﻿') ? '﻿' : ''
	let i = bom.length
	const eol = text.includes('\r\n') ? '\r\n' : '\n'
	const rows = []
	let row = []
	const n = text.length
	if (i >= n) return { bom, eol, endsWithEol: false, rows }
	let endsWithEol = false
	for (;;) {
		const start = i
		let value = ''
		if (text[i] === '"') {
			i++
			for (;;) {
				if (i >= n) break
				if (text[i] === '"') {
					if (text[i + 1] === '"') { value += '"'; i += 2; continue }
					i++
					break
				}
				value += text[i++]
			}
			// 닫는 따옴표 뒤에 글자가 더 있으면 그대로 붙인다
			while (i < n && text[i] !== ',' && text[i] !== '\n' && text[i] !== '\r') value += text[i++]
		} else {
			while (i < n && text[i] !== ',' && text[i] !== '\n' && text[i] !== '\r') i++
			value = text.slice(start, i)
		}
		row.push({ raw: text.slice(start, i), value })
		if (i < n && text[i] === ',') { i++; continue }
		rows.push(row)
		row = []
		if (i >= n) break
		if (text[i] === '\r') i++
		if (text[i] === '\n') i++
		if (i >= n) { endsWithEol = true; break }
	}
	return { bom, eol, endsWithEol, rows }
}

export function formatCsv(doc) {
	const body = doc.rows.map((row) => row.map((cell) => cell.raw).join(',')).join(doc.eol)
	return doc.bom + body + (doc.endsWithEol ? doc.eol : '')
}

/** 새 값의 칸. quoted 가 참이면 이웃처럼 따옴표로 감싼다. */
export function makeCell(value, quoted = false) {
	const text = String(value ?? '')
	const need = /[",\r\n]/.test(text) || text !== text.trim()
	return { raw: need || quoted ? '"' + text.replaceAll('"', '""') + '"' : text, value: text }
}
