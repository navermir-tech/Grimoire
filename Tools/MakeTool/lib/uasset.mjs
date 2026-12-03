// .uasset · .umap 의 앞부분에서 종류 · 원본 파일 · 쓰는 에셋을 읽기만 한다(고치지 않는다).
// 에디터가 꺼져 있어도 「이 원본을 누가 쓰나」를 답하려는 것이고, 정본은 엔진의 에셋 등록부다.
import fs from 'node:fs'
import path from 'node:path'

const Magic = 0x9e2a83c1
const MaxHeader = 4 << 20

function readHeader(file) {
	const handle = fs.openSync(file, 'r')
	try {
		const size = fs.fstatSync(handle).size
		const start = Buffer.alloc(64)
		fs.readSync(handle, start, 0, 64, 0)
		if (start.readUInt32LE(0) !== Magic) return start.toString('latin1', 0, 8) === 'version ' ? 'lfs' : null
		// UE 5.6 부터 머리 크기가 44번째 바이트에 있다. 옛 꼴이면 앞 512 KB 를 본다.
		const known = start.readInt32LE(4) <= -9 ? start.readInt32LE(44) : 512 << 10
		const length = Math.min(size, MaxHeader, known > 64 && known <= size ? known : 512 << 10)
		const header = Buffer.alloc(length)
		fs.readSync(handle, header, 0, length, 0)
		return header.toString('latin1')
	} finally {
		fs.closeSync(handle)
	}
}

/** @returns {{class:string, sources:string[], deps:string[], lfs?:boolean}} sources 는 절대 경로 */
export function readAsset(file) {
	const header = readHeader(file)
	if (header === 'lfs') return { class: '', sources: [], deps: [], lfs: true }
	if (!header) return { class: '', sources: [], deps: [] }
	const stem = path.basename(file).replace(/\.(uasset|umap)$/, '')
	const at = /^[\x20-\x7e]+$/.test(stem) ? new RegExp(stem.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '\\0[\\s\\S]{4}/Script/[\\w]+\\.(\\w+)\\0').exec(header) : null
	const sources = []
	for (const match of header.matchAll(/"?RelativeFilename"? ?: ?"([^"]+)"/g)) {
		const name = Buffer.from(match[1], 'latin1').toString('utf8')
		sources.push(path.isAbsolute(name) ? name : path.resolve(path.dirname(file), name))
	}
	const deps = new Set()
	for (const match of header.matchAll(/\/(?:Game)\/[\w\-/]+/g)) deps.add(match[0])
	return { class: at?.[1] ?? (file.endsWith('.umap') ? 'World' : ''), sources: [...new Set(sources)], deps: [...deps] }
}
