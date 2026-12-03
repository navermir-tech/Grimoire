import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

export const ToolDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
/** 이 툴이 든 체크아웃(메인 또는 워크트리). 데이터는 늘 여기 것을 고친다. */
export const Root = process.env.GRIM_MAKETOOL_ROOT ?? path.resolve(ToolDir, '..', '..')
export const SavedDir = path.join(Root, 'Saved', 'MakeTool')

export const toPosix = (p) => p.split(path.sep).join('/')

let mainRoot
/** 메인 체크아웃 — 마켓 팩은 거기에만 있다. git 이 없으면 자기 자신. */
export function getMainRoot() {
	if (mainRoot) return mainRoot
	try {
		const common = execFileSync('git', ['rev-parse', '--path-format=absolute', '--git-common-dir'], { cwd: Root, encoding: 'utf8', windowsHide: true, stdio: ['ignore', 'pipe', 'ignore'] }).trim()
		mainRoot = path.dirname(path.resolve(common))
	} catch {
		mainRoot = Root
	}
	return mainRoot
}

/** 지금 고치는 체크아웃의 브랜치와, 합치는 중인지 */
export function gitState() {
	try {
		const dot = path.join(Root, '.git')
		const dir = fs.statSync(dot).isDirectory() ? dot : path.resolve(Root, fs.readFileSync(dot, 'utf8').replace(/^gitdir:\s*/, '').trim())
		const head = fs.readFileSync(path.join(dir, 'HEAD'), 'utf8').trim()
		const busy = ['MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'rebase-merge', 'rebase-apply'].find((name) => fs.existsSync(path.join(dir, name)))
		return { root: Root, branch: head.replace(/^ref: refs\/heads\//, ''), merging: Boolean(busy) }
	} catch {
		return { root: Root, branch: '', merging: false }
	}
}

/** 정션 · 링크를 푼 실제 자리가 이 폴더 안인가 */
export function isInside(dir, file) {
	try {
		const relative = path.relative(fs.realpathSync(dir), fs.realpathSync(file))
		return relative !== '' && !relative.startsWith('..') && !path.isAbsolute(relative)
	} catch {
		return false
	}
}

export const readJson = (file, fallback) => {
	try {
		return JSON.parse(fs.readFileSync(file, 'utf8'))
	} catch (error) {
		if (fallback !== undefined && error.code === 'ENOENT') return fallback
		throw new Error(`${file}: ${error.message}`)
	}
}

/** 저장소 밖 폴더 목록. 자기 체크아웃에 없으면 메인 체크아웃 것을 읽는다. */
export function localConfigPath() {
	const own = path.join(ToolDir, 'local.config.json')
	if (fs.existsSync(own)) return own
	const main = path.join(getMainRoot(), 'Tools', 'MakeTool', 'local.config.json')
	return fs.existsSync(main) ? main : own
}

export function loadConfig() {
	const config = readJson(path.join(ToolDir, 'config.json'))
	const local = readJson(localConfigPath(), {})
	config.server = { ...config.server, ...local.server }
	const roots = [...config.resources.roots, ...(local.folders ?? []).map((f) => ({ ...f, localOnly: true, external: true }))]
	config.resources.roots = roots
		.map((root) => ({ ...root, dir: path.resolve(root.fromMain ? getMainRoot() : Root, root.path) }))
		.filter((root) => fs.existsSync(root.dir))
	return config
}

/** 쓰다 만 파일이 보이지 않게 옆에 쓰고 바꿔 끼운다. */
export function writeFileAtomic(file, data) {
	fs.mkdirSync(path.dirname(file), { recursive: true })
	const temp = `${file}.${process.pid}.tmp`
	fs.writeFileSync(temp, data)
	fs.renameSync(temp, file)
}
