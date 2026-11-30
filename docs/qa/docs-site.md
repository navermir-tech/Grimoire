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
| QA-DOC-009 | Q215 · Q229 | [마스코트 후보](../art/mascot-concepts) — 「반려에서 배운 것」 표 · v5 1차 · 2차 · 3차 전령 새 · 4차 까치류(49~64) 보드 · 실루엣 · 쳐낸 보드가 뜨고, 접힌 옛 기준 · v4 · v3 · v2 · v1 을 펴면 그 그림이 다 뜨며 크게 보기 링크가 맞고, 미결 Q215 · Q226 · Q227 · Q228 · Q229 카드와 결정 기록 맨 위 4차 줄이 보인다 | ① `npm run docs:build` 뒤 `dist/art/mascot-concepts.html` 의 `img src` · `href` 가 모두 `dist` 에 파일로 있는지, 앵커 · 카드 · ③ 배포 페이지에서 모든 그림의 응답 코드 · 375 폭에서 `scrollWidth` | 깨진 그림 0, 첫 링크가 `/Grimoire/art/mascot/mascot-board-v5.jpg`, 모바일 넘침 0, 카드 보임 | ✅ 2026-11-28 | ③ 메인 세션이 배포 페이지(85a7395e, 3차까지)에서 확인: 그림 44장 모두 200, 375 폭 가로 넘침 없음, Q229 카드 보임. ① 4차를 더한 빌드: 그림 47장 · 큰 그림 링크 157개가 모두 dist 에 파일로 있음(깨짐 0), 첫 링크 `/Grimoire/art/mascot/mascot-board-v5.jpg`, 앵커 #lessons · #v5 · #v5-1 ~ #v5-4 · #old-criteria · #v4 · #v3 · #v2 있음, Q229 카드 · Q215(까치류 41 · 49~64) · 결정 기록 4차 줄 있음, `docs:check` 오류 0 — 4차 배포본의 브라우저 확인은 push 뒤 |
| QA-DOC-010 | Q245 · Q246 · Q247 | [마스코트 — 확정](../art/mascot-concepts#final) 맨 위에 C 원본 · 설정 · 이름 후보 표 · 얼굴 시트 · 4면 시트 · 크기 비교 · 아이콘 포즈 · 아이콘 크기 시험 · 쳐낸 그림이 뜨고, 크게 보기 링크가 맞으며, 미결 Q245~Q247 카드와 Q215 · Q220 「답변됨」, 결정 기록 맨 위 줄이 보인다. 생물 콘셉트 · 생물 명단의 카벙클 줄이 마스코트로 이어진다 | ① `npm run docs:build` 뒤 `dist/art/mascot-concepts.html` 의 `img src` · `href` 가 모두 `dist` 에 파일로 있는지, 앵커 `final` · `final-names` · 카드 · ③ 배포 페이지 그림 응답 코드 · 375 폭 `scrollWidth` | 깨진 그림 0, 앵커 · 카드 있음, 모바일 넘침 0 | 🟡 2026-11-30 | ① 빌드 정적 확인 통과 — 그림 56장 · 링크 167개 모두 `dist` 에 있음(깨짐 0), 「확정」 그림 9장, 앵커 `final` · `final-lore` · `final-names` · `mc-face` · `mc-turn` · `mc-scale` · `mc-icon` · `mc-icon-head` · `final-cut` 있음, Q245~Q247 카드 · Q215 답 · 결정 기록 줄 · 생물 콘셉트 「마스코트가 됨」 · 명단 「카벙클 → 마스코트」 보임, `docs:check` 오류 0. ③ 브라우저(375 폭 · 응답 코드)는 미리보기 승인이 없어(원격 제어 중) 못 함 — push 뒤 배포본에서 |

## 그림

| 데스크톱 · 라이트 | 모바일 · 다크 |
|---|---|
| ![](/qa/qa-decisions-cards-desktop.jpg) | ![](/qa/qa-decisions-cards-mobile-dark.jpg) |
