// 떠 있는 언리얼 에디터(Plugins/GrimMakeTool)와 이야기한다. 에디터가 없으면 조용히 「꺼짐」.
import http from 'node:http'
import path from 'node:path'
import { SavedDir, readJson } from './config.mjs'
import { UserError } from './data.mjs'

const InfoFile = path.join(SavedDir, 'engine.json')

export function engineInfo() {
	try { return readJson(InfoFile, null) } catch { return null }
}

export function callEngine(route, body = {}, timeout = 60000) {
	const info = engineInfo()
	if (!info) return Promise.reject(new UserError('언리얼 에디터가 꺼져 있다(이 체크아웃의 프로젝트를 열면 저절로 이어진다)', { offline: true }))
	const payload = Buffer.from(JSON.stringify(body))
	return new Promise((resolve, reject) => {
		const request = http.request({ host: '127.0.0.1', port: info.port, path: route, method: 'POST', timeout, headers: { 'Content-Type': 'application/json', 'Content-Length': payload.length, 'X-Grim-Token': info.token } }, (response) => {
			const chunks = []
			response.on('data', (chunk) => chunks.push(chunk))
			response.on('end', () => {
				try {
					const data = JSON.parse(Buffer.concat(chunks).toString('utf8'))
					if (response.statusCode === 200) resolve(data.value)
					else reject(new UserError(`에디터: ${data.error}`))
				} catch (error) { reject(error) }
			})
		})
		request.on('timeout', () => request.destroy(new UserError('에디터가 바빠 답하지 않는다', { busy: true })))
		request.on('error', (error) => reject(error.code === 'ECONNREFUSED' || error.code === 'ECONNRESET' ? new UserError('언리얼 에디터가 꺼져 있다', { offline: true }) : error))
		request.end(payload)
	})
}

export async function engineStatus() {
	try {
		return { online: true, ...(await callEngine('/status', {}, 12000)) }
	} catch (error) {
		if (error.offline) return { online: false }
		return { online: true, busy: true, message: error.message }
	}
}

/**
 * 표를 저장한 뒤 에디터가 다시 읽었는지 기다려 본다. 에디터가 스스로 파일을 살피므로 여기서 시키지는 않는다.
 * @returns {Promise<{online:boolean, events:object[]}>}
 */
export async function waitForReload(tables, since, timeout = 4000) {
	const until = Date.now() + timeout
	const left = new Set(tables)
	const events = []
	let last = since
	try {
		while (left.size && Date.now() < until) {
			for (const event of await callEngine('/events', { since: last }, 3000)) {
				last = event.id
				if (event.kind !== 'table') continue
				events.push(event)
				for (const name of event.tables ?? []) left.delete(name)
			}
			if (left.size) await new Promise((r) => setTimeout(r, 120))
		}
		return { online: true, events, done: !left.size }
	} catch (error) {
		return { online: false, events, message: error.message }
	}
}

export async function lastEventId() {
	try { return (await callEngine('/events', { since: 0 }, 3000)).at(-1)?.id ?? 0 } catch { return 0 }
}
