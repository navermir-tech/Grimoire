# QA — 문서 사이트

[QA 절차](../dev/qa) · 만드는 법 [문서 사이트 · 배포 — 「미결 질문」 카드](../dev/docs-site#미결-질문-카드)

방법 ②: `npm run docs:build` 뒤 `npm run docs:preview` 로 **빌드 결과**를 브라우저에서 본다. 폭은 데스크톱 1440 · 모바일 375.

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-DOC-001 | | 「미결 질문」이 데스크톱 · 모바일에서 가로 스크롤 없이 읽힌다 | ② [결정 기록 · 미결 질문](../spec/decisions#미결-질문) 을 두 폭으로 열어 `documentElement.scrollWidth` 와 카드 안 요소 오른쪽 끝을 잰다 | 페이지 넘침 없음, 카드 밖으로 나가는 요소 0 | ✅ 2026-11-08 | 1440 · 375 에서 `scrollWidth = clientWidth`, 넘침 0(이전: 표 내용 944 px 에 본문 688 · 327 px). 그림 아래 |
| QA-DOC-002 | | 번호 · 상태가 한눈에 보이고 필터가 맞게 거른다 | ② 처음 열어 미결 · 답변됨 · 전체를 번갈아 누른다. 결정 칸 앞글자로 상태를 나눈다(`✅` 답변 · `⏸` 보류 · `→` 넘김 · 나머지 미결) | 처음은 미결만. 개수가 단추와 맞는다 | ✅ 2026-11-08 | 카드 117 = 미결 37 · 보류 1 · 답변 78 · 넘김 1, 단추 미결 38 · 답변됨 79 · 전체 117 |
| QA-DOC-003 | | Q 번호로 바로 간다 — 필터에 가려진 카드도 | ② `#q12`(답변됨)를 새로 열기 · 다른 페이지 링크로 오기 · 검색창 Enter, `#q48`(미결)을 새로 열기 | 가려진 카드면 필터가 전체로 풀리고 그 카드가 보인다. 미결이면 필터 그대로 | ✅ 2026-11-08 | 세 경로 모두 전체 + `#q12` 가 화면 안(상단 124~134 px). `#q101` 새로 열기는 필터 미결 그대로 |
| QA-DOC-004 | | 사이트 검색이 카드 단위로 찾는다 | ② 검색창에 `Q12` | 「미결 질문 > Q12 …」 결과가 나오고 주소가 `#q12` | ✅ 2026-11-08 | 결과 2번째가 `/Grimoire/spec/decisions#q12` |
| QA-DOC-005 | | 셀 안 Markdown 이 그대로 렌더되고 다른 표는 안 바뀐다 | ② Q100 · Q102 의 링크 · 인라인 코드, 같은 페이지 「결정 기록」 표, 다른 페이지의 표 | 링크 · 코드 정상. 표로 남는다 | ✅ 2026-11-08 | Q100 링크 `../qa/character` · 코드 `Scripts/Character/make_input.py`, 「결정 기록」은 `table` 그대로, [세계](../spec/world) 표 4개 그대로 |
| QA-DOC-006 | | 라이트 · 다크 양쪽에서 읽힌다 | ② 두 테마로 카드 뱃지 · 왼쪽 띠 · 글자를 본다 | 대비가 무너지지 않는다 | ✅ 2026-11-08 | 그림 아래 |
| QA-DOC-007 | Q50 | [마법 생물 콘셉트](../art/creature-concepts) 그림 카드가 다 뜨고 크게 보기 링크가 맞는다 | ① `npm run docs:build` 뒤 `dist/art/creature-concepts.html` 의 `href` · ③ `docs:dev` 로 열어 모든 `img` 의 `naturalWidth` | 카드 26 · 그림 28 · 깨진 그림 0, 링크가 `/Grimoire/art/creatures/<id>.jpg` | ✅ 2026-11-18 | 카드 26 · 그림 28 · broken 0, href `/Grimoire/art/creatures/jackalope.jpg` |
| QA-DOC-008 | Q50 | 생물 카드가 데스크톱 · 모바일에서 넘치지 않는다 | ③ 1440 · 375 폭에서 `scrollWidth` · 카드 오른쪽 끝 · `grid-template-columns` | 페이지 넘침 없음, 데스크톱 3열 · 모바일 1열 | ✅ 2026-11-18 | 1440: `scrollWidth = clientWidth` 1425, 3열 331 px · 375: 375 = 375, 1열 327 px, 넘친 카드 0 |
| QA-DOC-009 | Q215 | [마스코트 후보](../art/mascot-concepts) — 「반려에서 배운 것」 표 · v5 보드 · 흑백 실루엣 · 쳐낸 섬네일 그림이 뜨고, 접힌 옛 기준 · v4 · v3 · v2 · v1 을 펴면 그 그림이 다 뜨며 크게 보기 링크가 맞고, 미결 Q215 · Q226 · Q227 · Q228 카드와 맨 위 결정 기록 「v4 반려 → v5」가 보인다 | ① `npm run docs:build` 뒤 `dist/art/mascot-concepts.html` 의 `href` · `img src` · ③ `docs:dev` 로 열어 접힘을 모두 펴고 모든 `img` 의 `naturalWidth`, `#lessons` · `#v5` 앵커, 375 폭에서 `scrollWidth`, 「미결 질문」 `#q215` · `#q226` · `#q227` · `#q228` | 깨진 그림 0, 첫 링크가 `/Grimoire/art/mascot/mascot-board-v5.jpg`, 모바일 넘침 0, 카드 보임 | 🟡 2026-11-27 | ① 정적 검사만: 빌드 결과의 그림 38(보드 · 실루엣 · 쳐낸 보드 + 접힌 v4 · v3 · v2 · v1) · 링크 66(v5 섬네일 원본 28 포함)이 모두 `dist` 에 파일로 있음(깨짐 0), 첫 href `/Grimoire/art/mascot/mascot-board-v5.jpg`, 앵커 `#lessons` · `#v5` · `#old-criteria` · `#v4` · `#v3` · `#v2` 있음, 접힘 5, 결정 페이지 `#q215` · `#q226` · `#q227` · `#q228` 와 맨 위 v5 줄 있음. ③ 브라우저 확인(naturalWidth · 375 폭 넘침)은 **못 함** — 미리보기 서버를 여는 승인을 받지 못했다(원격 제어 중). 표가 바뀐 것은 v5 줄뿐이라 넘침 위험은 낮지만 다음에 확인한다 |

## 그림

| 데스크톱 · 라이트 | 모바일 · 다크 |
|---|---|
| ![](/qa/qa-decisions-cards-desktop.jpg) | ![](/qa/qa-decisions-cards-mobile-dark.jpg) |
