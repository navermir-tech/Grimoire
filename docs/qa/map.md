# QA — 지도 · 미니맵

> [지도 · 미니맵 구현](../systems/map-minimap)(Q167 · Q168 · Q169 · Q290 ~ Q294). 절차는 [QA 절차](../dev/qa). 마지막 실행 2026-12-01(main `2c125f29` 합친 뒤), 브랜치 `claude/minimap-1a96c5`.
> 결과: 통과 20 · 실패 0(만들며 고친 것 1 — 아래) · 보류 1(실제 마우스 · 키 입력). **사용자 검토 그림**: [아래 「그림」](#그림).

## 자료 · 계산

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-MAP-001 | Q168 | 게임이 읽는 지도 자료가 레이아웃 · 탑 평면과 같다 | ① `Grimoire.World.Map.DataMatchesLayout` · ② `python Scripts/UI/make_map_data.py --check` | 표식 = 레이아웃 Landmarks 8 + Pois 56 = 64, 그림 파일 있음, 원점 = 구역 표, 탑 9 층이 틈 없이 / 「같다」 | ✅ 11-30 | 자동화 217/217 · `--check` 「같다」 |
| QA-MAP-002 | — | 지도 자료 읽기 · 잘못된 자료 거부 | ① `Grimoire.World.Map.Parse` | 표식 · 실내 · 층(높이 순) · 방 이름표, 겹친 Id · 크기 0 지도 거부 | ✅ 11-30 | 자동화 |
| QA-MAP-003 | Q167 | 좌표 · 돌림 · 테두리 · 핀 계산 | ① `Grimoire.World.Map.Math` | 북 = 위(북쪽 고정), 보는 쪽 = 위(돌아감), 되돌림 · 거리 보존, 원 밖은 테두리로 | ✅ 11-30 | 자동화 |
| QA-MAP-004 | Q168 | 80 m 안을 지나면 표식이 생긴다 | ① `Grimoire.World.Map.Reveal` | 60 m 샘 ○, 200 m 사당 ✕, 79 m 앞이면 ○, 이미 본 것 다시 안 셈 | ✅ 11-30 | 자동화 |
| QA-MAP-005 | Q169 | 마법탑 실내 · 층 판정 | ① `Grimoire.World.Map.Interior` | 높이 → 층, 반지름 밖 · 탑 아래 땅 · 지붕 위는 밖, 옥상 테라스 반지름 | ✅ 11-30 | 자동화 |
| QA-MAP-006 | Q168 | 가 본 곳 · 핀 세이브 `World.Map` | ① `Grimoire.World.Map.Save` | 쓰고 읽으면 합친다, 가까운 핀 누르면 지움, 상한 16(오래된 것부터) | ✅ 11-30 | 자동화 |
| QA-MAP-007 | Q169 | 아이콘 모양 · 색이 사용자 답대로 | ① `Grimoire.World.Map.IconStyles` | NPC 연두 사람 · 적 빨간 삼각형 · 선공 생물 빨간 원 · 아닌 생물 하늘색 원, 지름 20 %, 80 m, 돌아감 | ✅ 11-30 | 자동화 |
| QA-MAP-008 | — | 아이콘 모양 그림 | ① `Grimoire.UI.Map.Shapes` | 귀퉁이 · 위 끝은 비어 테두리 자리, 삼각형 위 뾰족, 사람 머리 · 어깨 나뉨, 화살표 꼬리 홈 | ✅ 11-30 | 자동화 |

## 화면

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-MAP-010 | Q167 | 낮 앞마당 미니맵 — 자리 · 크기 · 돌아감 · 북쪽 · 아래 띠 | ③ `powershell -File Scripts\QA\shoot_qa.ps1 -Set Map` 장면 `qa-minimap-day` | 오른쪽 아래 둥근 지도(지름 = 화면 높이 20 %), 가운데 흰 화살표, 테두리 「N」, 아래 띠 「마탑 곶 · 마탑 앞마당 hh:mm 낮」, 종이 지도 바탕 | ✅ 11-30 | `qa-minimap-day.jpg`(아래) — 띠 「마탑 곶 · 마탑 앞마당 11:04 낮」 |
| QA-MAP-011 | Q169 | NPC · 적 · 마법 생물 아이콘 | 같은 장면(생물 표시는 `Grim.Map Creatures 1` 로 켬 — 비교용) · `Grim.Map Where` 로그 | 연두 사람(탑 안 스승) · 빨간 삼각형(시험 표식 2) · 빨간 원(검은 개) · 하늘색 원(재칼로프) | ✅ 11-30 | `shoot.log` 「아이콘 … NPC 2 적 2 선공 2 비선공 3 … 목표 1」(NPC = 탑 안 스승 + 시험 표식 「상인」). 스승 자리엔 퀘스트 목표(금빛 마름모)가 겹친다 |
| QA-MAP-012 | Q169 · Q290 | 마법 생물 표시를 끄면 원이 사라진다(Q290 부터 이것이 기본) | 같은 스크립트 `qa-minimap-creatures-off`(`Grim.Map Creatures 0`) | 빨간 · 하늘색 원만 없고 NPC · 적은 그대로 | ✅ 11-30 | 「선공 0 비선공 0」, NPC · 적 그대로 — `qa-map-creatures-compare.jpg` |
| QA-MAP-013 | Q167 | 북쪽 고정 | `qa-minimap-north`(`Grim.Map North 1`) | 「N」이 위, 화살표가 보는 쪽으로 돈다 | ✅ 11-30 | `qa-minimap-north.jpg` |
| QA-MAP-014 | Q168 | 큰 지도 — 가 본 곳만 이름 · 아이콘, 안 가 본 곳은 땅만 | `qa-map-world`(고목에 다녀온 뒤 M, 4.3 km) | 마탑 곶 · 중부 구릉 이름 · 경계, 탑 · 고목 둘레 흥미지점, 북쪽은 땅 · 물 · 길만. 핀 · 범례 · 「가 본 곳 n / 64」 | ✅ 11-30 — 처음 실행에서 큰 지도가 멈춤(❌, 아래 「만들며 고친 것」) → 고쳐 통과 | `qa-map-world.jpg` — 「가 본 곳 3 / 64」(탑 · 고목 · 고목 꼭대기), 마탑 곶 · 중부 구릉 이름 · 경계 · 핀 |
| QA-MAP-015 | Q168 | 큰 지도 가까이 — 흥미지점 이름 | `qa-map-world-near`(0.9 km) | 흥미지점 이름 · 소구역 이름 | ✅ 11-30 | `qa-map-world-near.jpg` — 「마탑 앞마당」 소구역 이름, 상인(NPC) 이름 |
| QA-MAP-016 | Q169 | 마법탑 안 미니맵 = 층 평면도 | `qa-map-tower-minimap`(시작 방) | 탑 1층 평면(방 · 회랑 · 계단 · 현관), 위 「1층」, 아래 띠 「마법탑 · 1층」, 바깥 지도는 어둡게 | ✅ 11-30 | `qa-map-tower-minimap.jpg` — Where 「마법탑 1층(바닥 위 0.2 m)」 |
| QA-MAP-017 | Q169 | 큰 지도 층 지도 · 층 바꾸기 | `qa-map-tower-big-f1` · `qa-map-tower-big-f4`(`Grim.Map Floor 0 3`) | 층 단추(관측층 ~ 1층, 지금 층 「● 여기」), 방 이름표, 4층 「내 방 1 ~ 8」 | ✅ 11-30 | `qa-map-tower-big-f1.jpg` · `qa-map-tower-big-f4.jpg` |
| QA-MAP-018 | — | 마우스 휠 · 끌기 · 클릭으로 핀 · Tab · PageUp 키 | 사람 — 에디터 PIE 에서 M | 휠 확대 · 끌기 옮김 · 클릭 핀 · Tab 층 지도 · Esc 닫기 | ⏸ 실제 마우스 · 키 입력 | — |
| QA-MAP-022 | Q290 | 기본 상태에서 야생 마법 생물을 띄우지 않는다 | ① `Grimoire.World.Map.IconStyles`(새 검사) · ③ `shoot_qa.ps1 -Set Map` 의 `qa-minimap-north`(생물을 켜지 않고 찍음) | 설정 `bShowWildCreatures` 거짓, 미니맵에 연두 사람 · 빨간 삼각형만 있고 빨간 · 하늘색 원 없음, 내 길들인 생물은 그대로 | ✅ 12-01 | 자동화 235/235 · `shoot.log` 「선공 0 비선공 0」, `qa-minimap-north.jpg`(아래) |

## 서버 · 멀티

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-MAP-020 | Q168 | 가 본 곳은 서버가 정하고 그 사람에게만 | ④ `powershell -File Scripts\QA\net_check_map.ps1` | 서버 로그 「… 의 지도에 「…」」가 플레이어마다, 클라이언트 `Grim.Map Where` 의 가 본 곳 수 = 서버 값, 다른 사람 것은 안 받음 | ✅ 11-30 — PASS 7/7 | `Saved\QA
etmap_server.log`: 「GrimPlayerState_0 의 지도에 「마법탑」」 · 「GrimPlayerState_1 …」, 클라이언트 Where 「가 본 곳 1/64」 |
| QA-MAP-021 | Q169 | 일행 위치 · 핀 공유 | ④ 같은 스크립트 | 클라이언트가 호스트를 일행으로 본다(아이콘 1), 호스트가 찍은 핀이 클라이언트에 1 | ✅ 11-30 — PASS 7/7 | 서버 · 클라이언트 Where 모두 「핀 1(모두 2) · 아이콘 일행 1」 |

## 성능

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-MAP-030 | — | 미니맵이 렌더 예산을 넘지 않는다 | `Scripts\Perf\measure.ps1 -Only Render` | [성능 예산](./perf) 안, main 과 비슷 | ✅ 11-30 — GPU 같음, 메모리 +약 40 MB | 아래 「성능」 |

## 만들며 고친 것

- 큰 지도를 처음 연 순간 멈춤(`Assertion failed … container element which already comes from the container being modified`) — 구역 경계 선을 닫으려고 `Points.Add(Points[0])` 를 했는데 배열이 늘며 자기 원소를 가리켰다. 첫 점을 따로 꺼내 더하도록 고쳤다(`Source/Grimoire/UI/GrimWorldMapWidget.cpp`).
- 큰 지도 위로 퀘스트 추적 창이 보였다 — 큰 지도를 플레이어 화면 층이 아니라 뷰포트 12 층에 올렸다. 큰 지도 바탕을 불투명하게.

## 성능

`Scripts\Perf\measure.ps1 -Only Render` 를 같은 바이너리로 두 번 — 미니맵 켬(`minimap-on`) · 끔(`-ExtraCmds "Grim.Map Show 0"`, `minimap-off`).

| | GPU ms(7자리) | 게임 ms | 메모리 MB |
|---|---|---|---|
| 미니맵 켬 | 4.62 ~ 4.91 | 3.21 ~ 4.29 | 3,263 ~ 3,428 |
| 미니맵 끔 | 4.50 ~ 4.85 | 2.84 ~ 3.88 | 3,228 ~ 3,394 |

- GPU 는 오차 안(그리기 몇 개 · 부채꼴 72 조각). 메모리 약 +35 ~ 45 MB(바탕 그림 1016 × 2032 밉 ≈ 11 MB + 층 그림 · 아이콘 그림 + 위젯). 예산([성능 예산](./perf)) 안.
- 렌더 스레드(프레임 ms)는 두 번 모두 자리 셋이 9.7 ~ 10.8 ms 로 튀었는데 튄 자리가 서로 다르다(켬: 계곡 · 생물 · 비, 끔: 문 앞 · 길 200 m · 언덕) — 이 PC 에서 다른 세션의 에디터 · 빌드가 같이 돌았다. 미니맵 탓이 아니다. 조용할 때 다시 잴 것.

## 그림

**사용자 검토 보드** — ① 낮 미니맵(NPC · 적 · 마법 생물) ② 큰 지도(전체 · 가까이) ③ 마법탑 층 지도(미니맵 · 큰 지도 4층) ④ 마법 생물 표시 켬 · 끔

![지도 · 미니맵 검토 보드](/qa/qa-map-review.jpg)

| 마법 생물 표시 켬(비교) · 끔(Q290 기본) | 북쪽 고정(`Grim.Map North 1`, 기본 — 생물 원 없음) |
|---|---|
| ![](/qa/qa-map-creatures-compare.jpg) | ![](/qa/qa-minimap-north.jpg) |
| **큰 지도 — 전체(4.3 km)** | **큰 지도 — 가까이(0.9 km)** |
| ![](/qa/qa-map-world.jpg) | ![](/qa/qa-map-world-near.jpg) |
| **큰 지도 — 탑 1층(「● 여기」)** | **큰 지도 — 탑 4층** |
| ![](/qa/qa-map-tower-big-f1.jpg) | ![](/qa/qa-map-tower-big-f4.jpg) |
