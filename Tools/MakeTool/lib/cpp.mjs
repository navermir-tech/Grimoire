// C++ 헤더에서 표의 행 구조체 · enum · 태그를 읽는다. 컴파일러가 아니라 이 프로젝트의 글쓰기 꼴에 맞춘 읽기다.
import fs from 'node:fs'
import path from 'node:path'
import { Root } from './config.mjs'

function walk(dir, ext, out = []) {
	for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
		const full = path.join(dir, entry.name)
		if (entry.isDirectory()) walk(full, ext, out)
		else if (ext.test(entry.name)) out.push(full)
	}
	return out
}

const cleanComment = (text) => text
	.replace(/^\/\*\*?/, '').replace(/\*\/$/, '')
	.split('\n').map((line) => line.replace(/^\s*(\*|\/\/+<?)\s?/, '').trim()).filter(Boolean).join('\n')

export function parseEnums(text) {
	const enums = {}
	for (const match of text.matchAll(/UENUM\([^)]*\)\s*enum\s+class\s+(\w+)[^{]*\{([\s\S]*?)\}\s*;/g)) {
		const values = []
		for (const item of match[2].matchAll(/((?:\/\*\*[\s\S]*?\*\/|\/\/[^\n]*\n)\s*)?\b([A-Za-z_]\w*)\s*(?:=\s*[^,\n}]+?)?\s*(UMETA\([^)]*\))?\s*(?:,|$|(?=\s*\/\/)|\s*$)/g)) {
			if (/UMETA\([^)]*Hidden/.test(item[3] ?? '')) continue
			values.push({ name: item[2], help: item[1] ? cleanComment(item[1].trim()) : '' })
		}
		enums[match[1]] = values
	}
	return enums
}

export function parseRowStructs(text) {
	const structs = {}
	for (const match of text.matchAll(/struct\s+(?:\w+_API\s+)?(\w+)\s*:\s*public\s+FTableRowBase\s*\{([\s\S]*?)\n\};/g)) {
		const columns = []
		const body = match[2]
		const pattern = /((?:\/\*\*(?:(?!\*\/)[\s\S])*\*\/|(?:\/\/[^\n]*\n\s*)+)\s*)?UPROPERTY\(((?:[^()]|\((?:[^()]|\([^()]*\))*\))*)\)\s*([\w:<>,\s*]+?)\s+(\w+)\s*(?:=\s*([^;]+)|\{([^}]*)\})?;/g
		for (const item of body.matchAll(pattern)) {
			const clamp = /ClampMin\s*=\s*"?(-?[\d.]+)/.exec(item[2])
			const clampMax = /ClampMax\s*=\s*"?(-?[\d.]+)/.exec(item[2])
			columns.push({
				name: item[4],
				type: item[3].trim(),
				help: item[1] ? cleanComment(item[1].trim()) : '',
				default: (item[5] ?? item[6] ?? '').trim().replace(/^TEXT\("(.*)"\)$/, '$1').replace(/^(-?[\d.]+)f$/, '$1').replace(/^\w+::/, ''),
				...(clamp ? { min: Number(clamp[1]) } : {}),
				...(clampMax ? { max: Number(clampMax[1]) } : {}),
			})
		}
		structs[match[1]] = columns
	}
	return structs
}

export function scanSource() {
	const enums = {}
	const structs = {}
	const tags = new Set()
	const source = path.join(Root, 'Source')
	for (const file of walk(source, /\.(h|cpp)$/)) {
		const text = fs.readFileSync(file, 'utf8').replaceAll('\r\n', '\n')
		if (file.endsWith('.h')) {
			Object.assign(enums, parseEnums(text))
			if (text.includes('FTableRowBase')) Object.assign(structs, parseRowStructs(text))
		}
		for (const m of text.matchAll(/UE_DEFINE_GAMEPLAY_TAG\w*\(\s*\w+\s*,\s*(?:TEXT\()?"([^"]+)"/g)) tags.add(m[1])
	}
	for (const file of walk(path.join(Root, 'Config'), /\.ini$/)) {
		for (const m of fs.readFileSync(file, 'utf8').matchAll(/Tag="([^"]+)"/g)) tags.add(m[1])
	}
	return { enums, structs, tags: [...tags].sort() }
}
