---
aside: false
---

# 마법 생물 3D — 1번 지역

> 상태: **2단계 진행 중** · 2026-11-30 · 1단계 시트(GPT 이미지) → 2단계 Tripo 6종 · 블렌더 · 언리얼 · 게임 안 메시 교체 3종([2단계](#tripo)). 남은 Tripo 3종(볼퍼팅어 · 흙닭 · 바로메츠 — Q250 A)은 크레딧 충전 뒤. 메인 검수(같은 날)에서 「덩어리로 정리하다 대표 부위가 빠져 평범한 동물로 보인다」는 지적으로 켈피 · 재칼로프 · 구릉 멧돼지 시트를 다시 뽑고, 종마다 [마법 층](#layers) 표와 완성 예상 그림을 더했다. Tripo 크레딧은 아직 쓰지 않았다 — 시트를 사용자가 확인한 뒤 2단계(Tripo → 블렌더 → 언리얼)로 간다.
>
> 대상: [마법 생물 콘셉트 「1. 마법탑 · 온난 지대」](./creature-concepts#region-1) 10종. 카벙클은 마스코트 세션이 다루므로 뺐다(1번 지역 명단에 원래 없다 — 새 종 후보).
>
> 만드는 길은 [1번 지역 — 필요한 3D 모델 「읽는 법」](./region1-assets#읽는-법)의 **Tripo**(GPT 시트 → Tripo 멀티뷰 → 블렌더 정리 → 언리얼)다. 프롬프트는 `art/creatures/sheets3d.py`(조건 `SHEET_RULES` · 종별 메모 `SHEET_3D`)가 쓰고, `art/creatures/make_prompts.py` 가 `prompts/<id>-sheet.txt` 로 낸다.

<script setup>
import { withBase } from 'vitepress'  // 그림 링크(href)는 base(/Grimoire/)가 저절로 붙지 않는다 — img src 는 붙는다
const sheets = [
  ['jackalope-sheet', '재칼로프'], ['kelpie-sheet', '켈피'], ['black-dog-sheet', '검은 개'], ['wolpertinger-sheet', '볼퍼팅어'],
  ['erdhenne-sheet', '흙닭 에르트헨'], ['barometz-sheet', '바로메츠 양(Q250 A)'],
  ['wisp-moth-sheet', '위스프 나방(블렌더 참고)'], ['mandrake-sheet', '맨드레이크'], ['foxfire-fox-sheet', '불씨여우'], ['hill-boar-sheet', '구릉 멧돼지'],
]
const checks = [
  ['BlackDog', '검은 개'], ['BlackDog-close', '검은 개 — 가까이'], ['Jackalope', '재칼로프'], ['Jackalope-close', '재칼로프 — 가까이'],
  ['Kelpie', '켈피'], ['Kelpie-close', '켈피 — 가까이'], ['HillBoar', '구릉 멧돼지'], ['HillBoar-close', '구릉 멧돼지 — 가까이'],
  ['Mandrake', '맨드레이크'], ['Mandrake-close', '맨드레이크 — 가까이'], ['FoxfireFox', '불씨여우'], ['FoxfireFox-close', '불씨여우 — 가까이'],
  ['WispMoth', '위스프 나방'], ['WispMoth-close', '위스프 나방 — 가까이(날갯짓 WPO)'],
]
const lives = [
  ['live-Jackalope-day', '재칼로프 — 낮(깨어 있음)'], ['live-Jackalope-day-dead', '재칼로프 — 낮, 죽어 누움'],
  ['live-Kelpie-day', '켈피 — 낮'], ['live-Kelpie-day-dead', '켈피 — 낮, 죽어 누움'],
  ['live-Jackalope-night', '재칼로프 — 밤(잠든 자세)'], ['live-Jackalope-night-dead', '재칼로프 — 밤, 죽어 누움'],
  ['live-Kelpie-night', '켈피 — 밤(잠든 자세 — 떠 보이던 경우)'], ['live-Kelpie-night-dead', '켈피 — 밤, 죽어 누움'],
  ['live-BlackDog-night', '검은 개 — 밤'], ['live-BlackDog-night-dead', '검은 개 — 밤, 죽어 누움'],
]
const layers = [
  ['jackalope', '재칼로프'], ['kelpie', '켈피'], ['black-dog', '검은 개'], ['wolpertinger', '볼퍼팅어'], ['erdhenne', '흙닭 에르트헨'],
  ['barometz', '바로메츠 양(A)'], ['wisp-moth', '위스프 나방'], ['mandrake', '맨드레이크'], ['foxfire-fox', '불씨여우'], ['hill-boar', '구릉 멧돼지'],
]
</script>

<style>
.sheet-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 12px; margin: 12px 0 24px; }
.sheet-grid figure { margin: 0; border: 1px solid var(--vp-c-divider); border-radius: 8px; overflow: hidden; background: var(--vp-c-bg-soft); }
.sheet-grid img { display: block; width: 100%; height: auto; }
.sheet-grid figcaption { padding: 6px 10px; font-size: 13px; }
.sheet-grid.layers { grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); }
</style>

## 좋은 Tripo 입력 시트 {#sheet-rules}

Tripo 멀티뷰는 **정면 · 왼쪽 · 뒤 · 오른쪽** 네 장을 받아 한 물체로 맞춘다. 네 장이 서로 어긋나면(무늬 · 다리 수 · 크기) 모델이 갈라지거나 뭉개진다. 그래서 콘셉트 그림(마법 쓰는 순간의 연출 그림)을 그대로 넣지 않고, 같은 개체를 3D 모델러가 읽기 좋은 **모델링 시트**로 다시 그린다.

| 조건 | 왜 | 시트에서 |
|---|---|---|
| **한 장에 모든 시점** | 따로 그린 그림은 디테일이 어긋난다(바위 시트 때 확인) | 1536 × 1024 한 장을 3 × 2 칸: 위 줄 정면 · 왼쪽 옆 · 뒤, 아래 줄 오른쪽 옆 · 3/4 앞 · 3/4 뒤. Tripo 는 앞의 넷만 쓰고, 3/4 두 칸은 검수 · 블렌더 정리 참고 |
| **같은 축척 · 같은 바닥선** | Tripo 는 시점별 그림의 크기 비가 곧 물체 비율이다 | 정면 · 옆 · 뒤의 키가 같고, 모든 칸의 발바닥이 같은 높이. 자를 때 크기를 따로 맞추지 않는다(같은 캔버스 · 같은 축척) |
| **원근 없음** | 원근이 있으면 가까운 쪽이 커져 비율이 틀어진다 | 몸통 높이 눈높이의 정투영 |
| **중립 자세** | 리깅 · 애니메이션은 중립 자세에서 시작한다. 겹친 부위는 Tripo 가 붙여 버린다 | 네발은 곧게 선 자세 · 입 다묾, 두 발은 A 자세(팔 40°). 날개 · 꼬리 · 갈기는 몸 · 다리와 떨어지게, 다리 사이로 배경이 보이게 |
| **평평한 조명 · 회색 단색 배경** | 그림에 구운 빛 · 그림자가 텍스처에 남는다(Tripo `delight` 로도 다 못 지움). 배경이 단색이어야 자르기가 깨끗하다 | 구름 낀 날 같은 빛, 하이라이트 · 가장자리 빛 없음, 연회색(#BDBDBD 쯤) 한 바탕, 바닥 그림자 없음 |
| **몸만** | FX · 소품이 몸에 붙어 메시가 된다 | 안개 · 물보라 · 불티 · 빛가루 · 떠 있는 장식 · 사람 실루엣 · 색 변이 띠 · 글자 없음. 마법은 몸의 재질 · 무늬로만 |
| **덩어리로 정리** | 털 낱가닥 · 반투명 · 가는 조각은 Tripo 가 망친다(구멍 · 가시 · 뭉개짐) | 털 · 깃 · 갈기 · 잎은 큼직한 다발, 수염 · 더듬이 · 가는 줄기는 빼거나 굵게, 물 · 유리는 불투명하게 칠하고 투명감은 언리얼 재질로 |
| **마법 부위는 줄이지 않는다** | 덩어리로 정리하다 대표 부위가 줄면 Tripo 결과가 평범한 동물이 된다(메인 검수 — 켈피 갈기 · 재칼로프 뿔 · 멧돼지 능선) | 뿔 · 갈기 · 능선 · 비막 · 숯 꼬리는 콘셉트의 크기 · 부피 · 길이 · 색 대비 그대로. 몸 메시로 못 만드는 투명감 · 빛 · 흩어지는 것만 [마법 층](#layers)으로 넘긴다 |
| **빛나는 부위는 색만** | 발광은 언리얼 재질(이미시브 마스크)로 낸다 | 밝은 색으로 칠하되 빛 번짐 · 광채 없음 |
| **콘셉트와 같은 개체** | 사용자가 고른 디자인이 정본 | 콘셉트 그림을 참고 그림으로 주고, 동작 · 효과 · 배경만 버리게 한다 |
| **자를 수 있게** | Tripo 에는 시점별 낱장으로 넣는다 | `sheets3d.py cut` 이 배경과 다른 구간으로 여섯 생물을 찾아(이웃 칸과 맞닿으면 칸 나눔으로) 같은 정사각 캔버스(바닥선 92 %)에 놓고, 일관성 수치를 `check.json` 에 남긴다 |

**자를 때 바로잡는 것**: ① 키 — 수직축으로 돌린 정투영이면 시점마다 키(바닥 ~ 꼭대기)가 같아야 하므로, 네 시점 키의 중앙값에 여섯 장을 맞춘다(GPT 가 정면을 옆보다 작게 그리는 일이 있다 — 볼퍼팅어 0.26). ② 오른쪽 — 좌우 대칭 생물이라 Tripo 오른쪽 입력은 **왼쪽 옆 거울**(`right-mirror.png`)이 기본이다. 그린 오른쪽 옆은 GPT 가 디자인을 이해했는지 보는 검사용이다.

**일관성 수치**(`check.json`): 키 차이(자르기 전, 0 = 같음), 정면 · 뒤 너비 차이, 좌우 옆 너비 차이, 바닥선 차이(px), 왼쪽 옆과 거울로 뒤집은 오른쪽 옆의 실루엣 겹침 IoU(키를 맞춘 뒤, 1 = 같음). 기준은 키 차이 ≤ 0.08(넘으면 맞춘 결과를 눈으로 본다) · IoU ≥ 0.75(꼬리 각도 차이 정도) — 수치는 눈 검수를 돕는 것이고 판정은 눈 검수다.

**왼쪽 · 오른쪽**: 시트의 「왼쪽 옆」은 생물의 왼쪽 옆구리(머리가 그림 왼쪽)다. Tripo 의 `left` 가 이것과 같은지는 2단계 시범에서 확인한다(틀리면 넣을 때 둘을 바꾼다).

## 디자인 정본 {#canon}

정본은 [생물 콘셉트](./creature-concepts#region-1)의 **지금 판 그림**(v2, 2026-11-19 「킥」 규칙)과 [결정 기록](../spec/decisions)의 사용자 피드백이다. 글(생김새)과 그림이 다르면 사용자가 본 그림을 따랐다(바로메츠만 둘 다 뽑음 — Q250).

| 종 | 정본 판 | 사용자 확인 | 길 | Tripo |
|---|---|---|---|---|
| 재칼로프 `jackalope` | v2 | ✅ 「재칼로프 연두색 뿔 좋아」(11-19, 변이마다 뿔 색) | Tripo | 대상 |
| 켈피 `kelpie` | v2 | ✅ 「그나마 켈피가 젤 확실하게 마법 생물」(11-19) | Tripo | 대상 |
| 검은 개 `black-dog` | v2(늑대 체형으로 고침) | ✅ 시트로 확정(Q251, 11-30 「ㅇㅇ그러자」) | Tripo | 대상 |
| 볼퍼팅어 `wolpertinger` | v3(날다람쥐 체형 · 혈맥 비막으로 고침) | ✅ 시트로 확정(Q251, 11-30 「ㅇㅇ그러자」) | Tripo | 대상 |
| 흙닭 에르트헨 `erdhenne` | v2(축척 고침) | ✅ 시트로 확정(Q251, 11-30 「ㅇㅇ그러자」) | Tripo + 블렌더(떠 있는 돌 셋) | 대상 |
| 바로메츠 양 `barometz` | v2 · 시트 A | ✅ Q250 「A · 양털 + 이끼 망토」(11-30) | Tripo + 블렌더(등 꼬투리 줄기) | 대상(볼퍼팅어 · 흙닭 뒤) |
| 위스프 나방 `wisp-moth` | v2 | — 피드백 없음 | **블렌더 + FX**(Q252 ✅ 「그렇게 하자」) | 대상 아님 |
| 맨드레이크 `mandrake` | v2(걷는 인삼 뿌리 사람) | ✅ 「맨드레이크 좋아」(11-19) | Tripo | 대상 |
| 불씨여우 `foxfire-fox` | v2 | ✅ 시트로 확정(Q251) | Tripo + FX(여우불 구슬) | 대상 |
| 구릉 멧돼지 `hill-boar` | v2 | ✅ 「멧돼지는 좋아」(11-19) | Tripo | 대상(필드 보스) |

**위스프 나방이 블렌더인 까닭**(Q252): 날개 폭 0.15 m 의 작은 몸, 반투명 날개 넷 · 가는 다리 · 깃털 더듬이, 게임에서는 떼로 날며 빛나는 생물이다. Tripo 는 얇은 날개를 두꺼운 불투명 판으로 만들고 다리 · 더듬이를 녹인다. 블렌더로 몸 덩어리 + 날개 평면 카드 넷(시트의 등 쪽 그림을 알파 · 발광 텍스처로) + 날갯짓 본 둘을 만들고, 떼 · 빛 자취는 나이아가라로 낸다 — 크레딧 0.

## 시트 보드 {#board}

종마다 왼쪽부터 **콘셉트 정본 · 통과한 모델링 시트(Tripo 입력) · 마법 층 완성 예상**(시트의 몸에 [마법 층](#layers)의 따로 만드는 부위 · 발광 재질 · FX 를 얹은 GPT 그림 — 게임 에셋이 아니라 「몸만 나오고 나머지가 빠지지 않게」 보는 목표 그림). 바로메츠는 A. 그림을 누르면 크게 열린다.

<a :href="withBase('/art/creatures-3d/board.jpg')" target="_blank"><img src="/art/creatures-3d/board.jpg" alt="콘셉트 · 모델링 시트 · 마법 층 완성 예상 보드"></a>

**자른 시점**(`sheets3d.py cut` 결과, 키를 맞춘 뒤) — 왼쪽부터 정면 · 왼쪽 · 뒤 · 오른쪽(그린 것) · 오른쪽(왼쪽 거울, Tripo 기본) · 3/4 앞. 위에서부터 재칼로프 · 켈피 · 검은 개 · 볼퍼팅어 · 흙닭 · 바로메츠(A) · 맨드레이크 · 불씨여우 · 구릉 멧돼지.

<a :href="withBase('/art/creatures-3d/views.jpg')" target="_blank"><img src="/art/creatures-3d/views.jpg" alt="자른 시점" style="max-width: 640px"></a>

## 바로메츠 양 — A 로 확정(Q250) {#barometz-ab}

바로메츠 양의 **털을 어떻게 할까** — 2026-11-30 사용자 답 **A(하얀 양털 위에 이끼 · 고사리 망토)**. A 만 3D 로 만들고, B 는 쳐낸 판으로 남긴다. 명단 글(「양털 대신 이끼」)도 A 에 맞게 고쳤다.

| ✅ A — 하얀 양털 위에 이끼 · 고사리 망토(확정) | B — 양털 없이 온몸이 이끼 · 고사리(쳐냄) |
|---|---|
| <a :href="withBase('/art/creatures-3d/barometz-sheet.jpg')" target="_blank"><img src="/art/creatures-3d/barometz-a-thumb.jpg" alt="A"></a> | <a :href="withBase('/art/creatures-3d/barometz-sheet-b.jpg')" target="_blank"><img src="/art/creatures-3d/barometz-b-thumb.jpg" alt="B"></a> |
| 한눈에 양으로 보인다. 처음 고른 콘셉트 그림이 이 모습이다 | 「풀로 된 양」 느낌이 더 세다. 옛 명단 설명 글(「양털 대신 이끼 · 고사리 털」)이 이 모습이었다 |

그림을 누르면 여섯 방향 시트가 크게 열린다. 둘 다 등의 솜털 꼬투리 줄기는 따로 만들어 붙인다([마법 층](#layers)).

## 검수 {#review}

기준: ① 시점 사이 일관성(같은 무늬 · 다리 수 · 크기) ② 콘셉트와 같은 개체 ③ [시트 조건](#sheet-rules) ④ 유명 IP 와 닮지 않음. 수치는 `check.json` — 키 차이는 자르기 전, IoU 는 키를 맞춘 뒤.

| 종 | 통과 판 | 키 차이 | IoU | 판정 · 메모 | IP 닮음 검사 |
|---|---|---|---|---|---|
| 재칼로프 | **3번째** | 0.014 | 0.77 | ✅ 통과(보강). 뿔이 콘셉트 크기 — 귀 끝 높이까지 닿는 가지 셋 · 넷 사슴뿔, 밝은 연두로 몸과 확 갈린다. 뒷다리 · 꼬리 털 다발 끝이 연두. 쳐낸 판: 1번째 뿔이 작고 흐린 세이지색(「그냥 산토끼」 — 메인 검수), 2번째 색은 살았지만 뿔이 귀의 1/3 | 실제 산토끼 비율, 마스코트풍 아님 |
| 켈피 | **3번째** | 0.014 | 0.73 | ✅ 통과(보강). 갈기 · 꼬리가 콘셉트 부피 · 길이의 물풀 리본(넓적한 잎 가닥이 하나하나 갈라짐), 청 → 연두 그라데이션, 몸에 물결 맥. 그린 오른쪽 꼬리 각도가 달라 IoU 가 낮다(Tripo 는 왼쪽 거울). 쳐낸 판: 1번째 짧은 덩어리 + 몸 줄무늬(「그냥 청록 말」 — 메인 검수), 2번째 부피는 살았지만 말갈기 머리카락 결 | 불꽃 · 뿔 없는 말 |
| 검은 개 | 1번째 | 0.011 | 0.85 | ✅ 통과. 숯 결 틈의 불씨는 주황 무늬 — 발광 마스크로 쓴다 | 뿔 · 해골 장식 없는 늑대 |
| 볼퍼팅어 | **4번째** | 0.259 → 맞춤 | 0.80 | ✅ 통과. 쳐낸 판: 1번째 큰 사슴뿔(콘셉트는 작은 노루 뿔), 2번째 털이 옅은 갈색 · 비막 베이지, 3번째 머리 · 귀가 커져 만화풍 + 아래 줄 칸이 맞닿음. 4번째는 정면 · 뒤를 옆보다 작게 그려 자르기에서 키를 맞췄다 | 노랑 · 검정 줄무늬 · 큰 만화 눈 없음 |
| 흙닭 에르트헨 | 1번째 | 0.022 | 0.81 | ✅ 통과. 떠 있는 돌 셋을 빼고 머리에 작은 돌 비늘 장식만 — 떠 도는 돌은 따로. 꽁지깃 큰 부채는 콘셉트대로 | — |
| 바로메츠 양 | **A** 1번째 | 0.014 | 0.72 | ✅ 통과 — Q250 답 A(크림 양털 + 이끼 · 고사리 망토). B(3번째 — 온몸 이끼 덤불)와 2번째(A 와 B 사이)는 쳐냄. 등의 가는 줄기 + 솜털 꼬투리는 몸에서 뺐다 | 둥근 양털 공 캐릭터와 다름 |
| 위스프 나방 | 2번째 | — | — | ✅ 블렌더 참고 그림으로 통과(Tripo 아님). 1번째는 종별 배치(위 · 아래 시점)를 안 따라 쳐냄. 2번째는 위 · 옆 · 정면 · 아래 · 3/4 · 뒤에 가깝다 — 등 쪽 날개 무늬를 날개 텍스처로 쓴다. 날개가 반투명하게 나왔다(블렌더 텍스처엔 오히려 맞음) | — |
| 맨드레이크 | 1번째 | 0.017 | 0.87 | ✅ 통과. A 자세, 뿌리 손가락이 굵다(사람 손 아님). 입은 둥근 구멍 | 늙은 인삼 질감 — 둥근 몸 · 큰 눈의 잎 머리 캐릭터들과 다름 |
| 불씨여우 | 1번째 | 0.061 | 0.78 | ✅ 통과. 여우불 구슬은 FX. 3/4 두 칸이 옆모습에 가깝다(Tripo 는 안 씀). 그린 오른쪽 옆의 꼬리 각도가 조금 달라 Tripo 엔 거울을 넣는다 | **꼬리 하나** · 불꽃 아닌 숯불 |
| 구릉 멧돼지 | **4번째** | 0.079 | 0.88 | ✅ 통과(보강). 등 바위 능선이 콘셉트 높이 — 정면에서 머리 위로 솟고, 돌판 사이 · 밑동의 금만 주황(발광 마스크 자리), 털엔 주황 없음. 쳐낸 판: 1번째 돌판이 낮음, 2번째 옆구리 주황 줄무늬, 3번째 능선이 여전히 낮고 작음(메인 검수) | 흰 털 · 거대 신 멧돼지 느낌 없음, 등 선돌 산맥이 고유 |

통과 10(바로메츠는 Q250 답으로 A). 뽑은 시트 23장 = 남긴 것 10 + 쳐냄 13(보강 때 5). 쳐낸 판은 아래에 접어 둔다.

<details><summary>쳐낸 시트 13장 보기</summary>

| 종 | 판 | 까닭 |
|---|---|---|
| 볼퍼팅어 | <a :href="withBase('/art/creatures-3d/wolpertinger-sheet-r1.jpg')" target="_blank"><img src="/art/creatures-3d/wolpertinger-sheet-r1.jpg" alt="볼퍼팅어 1번째" style="max-width: 360px"></a> | 1번째 — 큰 사슴뿔 |
| 볼퍼팅어 | <a :href="withBase('/art/creatures-3d/wolpertinger-sheet-r2.jpg')" target="_blank"><img src="/art/creatures-3d/wolpertinger-sheet-r2.jpg" alt="볼퍼팅어 2번째" style="max-width: 360px"></a> | 2번째 — 털 · 비막 색이 콘셉트와 다름 |
| 볼퍼팅어 | <a :href="withBase('/art/creatures-3d/wolpertinger-sheet-r3.jpg')" target="_blank"><img src="/art/creatures-3d/wolpertinger-sheet-r3.jpg" alt="볼퍼팅어 3번째" style="max-width: 360px"></a> | 3번째 — 만화풍 머리 · 귀, 칸 맞닿음 |
| 구릉 멧돼지 | <a :href="withBase('/art/creatures-3d/hill-boar-sheet-r1.jpg')" target="_blank"><img src="/art/creatures-3d/hill-boar-sheet-r1.jpg" alt="멧돼지 1번째" style="max-width: 360px"></a> | 1번째 — 등 돌판이 낮음 |
| 구릉 멧돼지 | <a :href="withBase('/art/creatures-3d/hill-boar-sheet-r2.jpg')" target="_blank"><img src="/art/creatures-3d/hill-boar-sheet-r2.jpg" alt="멧돼지 2번째" style="max-width: 360px"></a> | 2번째 — 옆구리 주황 줄무늬 |
| 재칼로프 | <a :href="withBase('/art/creatures-3d/jackalope-sheet-r1.jpg')" target="_blank"><img src="/art/creatures-3d/jackalope-sheet-r1.jpg" alt="재칼로프 1번째" style="max-width: 360px"></a> | 1번째 — 뿔이 작고 흐린 세이지색(메인 검수) |
| 재칼로프 | <a :href="withBase('/art/creatures-3d/jackalope-sheet-r2.jpg')" target="_blank"><img src="/art/creatures-3d/jackalope-sheet-r2.jpg" alt="재칼로프 2번째" style="max-width: 360px"></a> | 2번째 — 색은 살았지만 뿔이 귀의 1/3 |
| 켈피 | <a :href="withBase('/art/creatures-3d/kelpie-sheet-r1.jpg')" target="_blank"><img src="/art/creatures-3d/kelpie-sheet-r1.jpg" alt="켈피 1번째" style="max-width: 360px"></a> | 1번째 — 짧은 갈기 덩어리 + 몸 줄무늬(메인 검수) |
| 켈피 | <a :href="withBase('/art/creatures-3d/kelpie-sheet-r2.jpg')" target="_blank"><img src="/art/creatures-3d/kelpie-sheet-r2.jpg" alt="켈피 2번째" style="max-width: 360px"></a> | 2번째 — 부피는 살았지만 머리카락 결(물풀 리본 아님) |
| 구릉 멧돼지 | <a :href="withBase('/art/creatures-3d/hill-boar-sheet-r3.jpg')" target="_blank"><img src="/art/creatures-3d/hill-boar-sheet-r3.jpg" alt="멧돼지 3번째" style="max-width: 360px"></a> | 3번째 — 능선이 콘셉트보다 낮고 작음(메인 검수) |
| 바로메츠 양 | <a :href="withBase('/art/creatures-3d/barometz-sheet-r2.jpg')" target="_blank"><img src="/art/creatures-3d/barometz-sheet-r2.jpg" alt="바로메츠 2번째" style="max-width: 360px"></a> | 2번째 — A 와 B 사이(가슴 · 다리만 양털) |
| 바로메츠 양 | <a :href="withBase('/art/creatures-3d/barometz-sheet-b.jpg')" target="_blank"><img src="/art/creatures-3d/barometz-sheet-b.jpg" alt="바로메츠 B" style="max-width: 360px"></a> | B(3번째) — 온몸 이끼 덤불. Q250 에서 A 를 골라 쳐냄 |
| 위스프 나방 | <a :href="withBase('/art/creatures-3d/wisp-moth-sheet-r1.jpg')" target="_blank"><img src="/art/creatures-3d/wisp-moth-sheet-r1.jpg" alt="나방 1번째" style="max-width: 360px"></a> | 1번째 — 위 · 아래 시점 없음 |

</details>

### 종별 시트

<div class="sheet-grid">
<figure v-for="s in sheets" :key="s[0]">
<a :href="withBase('/art/creatures-3d/' + s[0] + '.jpg')" target="_blank"><img :src="withBase('/art/creatures-3d/' + s[0] + '.jpg')" :alt="s[1]" loading="lazy"></a>
<figcaption>{{ s[1] }}</figcaption>
</figure>
</div>

## 마법 층 {#layers}

Tripo 는 **몸 메시 하나**만 만든다. 그 종을 마법 생물로 만드는 나머지 — 따로 만드는 부위 · 발광 · 색 변이 재질 마스크 · FX — 가 빠지면 「평범한 동물」이 된다. 그래서 종마다 네 층으로 나눠 적고, 2단계(블렌더 정리 · 언리얼)에서 층마다 만든다. 정본은 `art/creatures/sheets3d.py` 의 `MAGIC_LAYERS`(이 표는 `sheets3d.py layers-md` 로 뽑음), 완성 예상 그림은 [시트 보드](#board)의 셋째 칸이다.

- **Tripo 몸 메시**: 실루엣을 만드는 것 — 대표 부위의 부피 · 길이는 여기서 지킨다(켈피 갈기 속심 · 재칼로프 뿔 · 멧돼지 능선).
- **따로 만드는 부위**: 블렌더로 만들어 소켓 · 본에 붙인다 — 떠 있는 것 · 가는 것 · 반투명 가닥.
- **재질 마스크**: Tripo 텍스처 위에 블렌더에서 칠하는 마스크(정점 색이나 마스크 텍스처) → 언리얼 머티리얼 인스턴스의 발광 · 색 변이 · 맥박 파라미터. 재질 슬롯은 몸 / 마법 부위로 나눈다.
- **FX**: 나이아가라 · 데칼 — 흩어지는 것은 모두 여기.

| 종 | Tripo 몸 메시 | 따로 만드는 부위(블렌더) | 발광 · 색 변이 재질 마스크 | FX |
|---|---|---|---|---|
| 재칼로프 | 산토끼 몸 · 콘셉트 크기의 가지 적은 사슴뿔 한 쌍 · 끝이 연두로 물든 뒷다리 털 다발 | 없음(뿔은 몸 메시에 — 재질 슬롯만 몸 털과 나눈다) | **뿔 마스크** — 색 변이 파라미터(기본 연두 · 암수 하늘 · 돌연변이 호박 / 보라), 은은한 발광 + 뿔 속을 흐르는 바람 결 무늬(UV 패닝). 뒷다리 털끝 연두 마스크(뿔과 같은 색 파라미터) | 뒷발 아래 바람 고리(도약 때) · 몸을 따라 흐르는 바람 줄기 · 맴도는 씨앗 |
| 켈피 | 말 몸 · 갈기와 꼬리의 **부피 덩어리**(콘셉트 길이 · 부피의 불투명 속심 — 실루엣을 지킨다) | **물풀 가닥**(블렌더 — 갈기 · 꼬리 속심 겉에 겹치는 리본 카드 · 가는 튜브 15 ~ 25 가닥, 목 · 꼬리 본 사슬에 붙여 달릴 때 흔들림) | **갈기 · 꼬리 물 재질** — 가닥은 반투명 · 굴절 흉내 · 가장자리 빛(프레넬) · 흐르는 물결 노멀 패닝, 속심은 밝은 청록 발광 그라데이션. 몸 털의 물결 결 은은한 발광 | 발굽 아래 물 원판(물 위 달리기) · 뒤로 남는 물보라 자취 · 갈기 · 꼬리 끝 물방울 |
| 검은 개 | 큰 늑대 몸 · 숯 결 털 덩어리 | 없음 | **숯 틈 불씨 발광**(맥박 파라미터 — 밤 경비 때 밝아짐) · 눈 호박색 발광 | **그림자 안개**(다리 · 등에서 피어오름) · 발밑 그림자 웅덩이(데칼) · 발자국의 불씨 |
| 볼퍼팅어 | 날다람쥐 몸 · 접힌 비막 · 작은 노루 뿔 · 고리 무늬 꼬리 | **활공 비막** — 비막 본(앞 · 뒷다리 사이)으로 펴는 리깅, 안 되면 활공 전용 펼친 메시로 바꿔 끼움(2단계 리깅 조사에서 정함) | **비막 혈맥 발광**(잎맥 무늬, 활공 때 밝아짐) · 뿔 색 | 뒤로 남는 바람 자취 · 맴도는 나뭇잎 |
| 흙닭 에르트헨 | 묵직한 들닭 몸 · 머리의 작은 돌 비늘 장식 · 깃털 장화 · 비늘 깃 | **떠 도는 돌 셋**(블렌더 납작한 흙빛 돌 3 — 머리 소켓에 붙인 회전 컴포넌트, 울 때 빨라짐) | 깃 끝 흙빛 금속 광택(메탈릭 마스크) · 떠 도는 돌의 은은한 금빛 금(울 때 발광) | 발밑 금빛 동심원 진동 무늬(데칼 — 울 때) · 튀어 오르는 흙 알갱이 |
| 바로메츠 양 | 양 몸 · 이끼 · 고사리 털 덩어리 · 덩굴 감긴 숫양 뿔(크림 양털 + 이끼 · 고사리 망토 — Q250 A) | **등의 가는 줄기 + 솜털 꼬투리**(블렌더 곡선 줄기 5 ~ 6 + 꼬투리, 흔들림 본) · 밤에 내리는 발굽 뿌리(블렌더 뿌리 메시, 쉴 때만 보임) | 이끼 사이 빛나는 녹색 맥(밤에 발광) · 꼬투리 은은한 발광 | 땅 위로 퍼지는 빛나는 맥(데칼 — 뿌리 내릴 때) · 떠오르는 포자 |
| 위스프 나방 | 없음 — Tripo 를 쓰지 않는다(Q252) | **블렌더 전부**: 가슴 · 배 마디 덩어리 + 날개 카드 넷(시트의 등 쪽 그림) + 깃털 더듬이 카드 + 날갯짓 본 2 | **배 · 가슴 호박 등불 발광** · 날개 빛줄기 무늬 발광 + 알파(반투명) | **떼**(나이아가라 메시 파티클 3 ~ 5 마리) · 나방이 남기는 빛 자취 · 빛가루 |
| 맨드레이크 | 걷는 인삼 뿌리 몸 · 잎 다발 머리 · 보랏빛 꽃 · 주황 열매 | 가는 잔뿌리 수염(선택 — 블렌더 카드) · 잎 흔들림 본 | 없음(자연물 — 사실 재질만). 열매 아주 약한 광택 | **비명 음파 고리**(뽑힐 때 — 둘레 기절 범위를 보이게) · 튀는 흙먼지 · 잔돌 |
| 불씨여우 | 붉은여우 몸 · **숯 꼬리 덩어리**(꼬리 반 이상이 검게 탄 숯 털) | **여우불 구슬 셋**(블렌더 작은 구 메시 + 점광 — 머리 둘레 궤도 컴포넌트, FX 와 함께) | **숯 꼬리 불씨 발광**(맥박 — 불 지필 때 밝아짐) · 눈 호박색 | 여우불 구슬 빛 · 꼬리 불티 · 풀끝에 옮겨붙는 불씨 |
| 구릉 멧돼지 | 소만 한 멧돼지 몸 · **등 바위 능선**(콘셉트 높이 · 일고여덟 장) · 돌 엄니 | 없음(능선은 몸 메시 — 우두머리 보스는 크기 파라미터로 키움) | **돌판 사이 금 발광**(돌진 때 맥박) · 털 / 돌 재질 슬롯 나눔 | 갈라지며 솟는 땅 · 떠오르는 흙덩이 · 돌 조각 · 발자국마다 피는 들꽃 |

**완성 예상**(GPT — 시트의 몸 + 위 표의 부위 · 재질 · FX. 목표 그림이지 에셋이 아니다. 프롬프트 `prompts/<id>-layers.txt`, 참고 그림 = 시트 · 콘셉트):

<div class="sheet-grid layers">
<figure v-for="s in layers" :key="s[0]">
<a :href="withBase('/art/creatures-3d/' + s[0] + '-layers.jpg')" target="_blank"><img :src="withBase('/art/creatures-3d/' + s[0] + '-layers.jpg')" :alt="s[1] + ' 마법 층 완성 예상'" loading="lazy"></a>
<figcaption>{{ s[1] }}</figcaption>
</figure>
</div>

## 2단계 — Tripo 결과 {#tripo}

> 2026-11-30 · Tripo Studio 웹(사용자 크롬 — 이 PC, 새 탭에서 · 끝나고 닫음). **6종 생성 · 180 크레딧**, 잔액 269 → **89**(마법탑 세션 몫 60 남김). 결제 · 크레딧 구매 · 플랜 변경 없음, 커뮤니티 모델 안 씀.

<a :href="withBase('/art/creatures-3d/result-board.jpg')" target="_blank"><img src="/art/creatures-3d/result-board.jpg" alt="콘셉트 · 시트 · 블렌더 정리 · 언리얼 확인 맵"></a>

왼쪽부터 콘셉트 · 모델링 시트 · 블렌더 정리(Tripo → 실제 크기) · 언리얼 확인 맵(0 · 90 · 180 · 270° 돌린 넷, 발광 재질). 위스프 나방은 Tripo 가 아니라 블렌더(Q252).

### 길과 설정 {#tripo-setup}

- **API 대신 웹**: API 키 잔액은 0 이다(API 크레딧과 Studio 크레딧은 따로). Studio 「멀티 뷰 이미지 3D 변환」(상자 아이콘)에 `sheets3d.py cut` 의 넷을 넣는다 — 앞 `front.png` · 왼쪽 `left.png` · 오른쪽 `right-mirror.png` · 뒷면 `back.png`. **주의**: 그 옆 아이콘 「이미지 일괄 3D 변환」은 그림마다 모델을 하나씩 만든다(넷이면 크레딧 4 배 — 생성 버튼이 220 으로 바뀐다). 생성 전에 버튼의 크레딧을 본다.
- **왼쪽 · 오른쪽**: Studio 칸의 그림(왼쪽 = 얼굴이 그림 왼쪽)이 시트의 「왼쪽 옆」(머리가 그림 왼쪽)과 같다. API 문서에는 방향 정의가 없다.
- **값 고르기(시범 = 검은 개)**: 모델 H3.5 프리뷰 60 · H3.1 55 · **H3.0 40**, 텍스처 4K → **2K 면 H3.0 이 30**. 검은 개를 H3.0 · 2K · 조명 제거 · PBR · 삼각형 50만으로 뽑아 보니 털 다발 · 숯 틈 · 실루엣이 시트대로라 나머지도 이 값으로 했다. 내보내기(GLB 2K)는 무료. 무료 재시도 3 번이 남아 있다.
- **생성은 서버에서 동시에** 돌아 다섯을 줄지어 걸어 두고 끝난 것부터 내보냈다(한 종 약 1 ~ 2 분).

| 종 | 작업 번호(`tripo/task.json`) | 크레딧 | 잔액 | 결과 |
|---|---|---|---|---|
| 검은 개 | `e6a695c2-…` | 30 | 239 | ✅ 숯 결 털 덩어리 · 등 · 어깨 불씨 틈 · 호박 눈. 면 48.6만 |
| 재칼로프 | `9b8619fc-…` | 30 | 209 | ✅ 귀 끝까지 오는 연두 사슴뿔이 귀와 떨어져 섬, 뒷다리 연두 털 다발. 수염이 가는 조각으로 남음 |
| 켈피 | `9131c67a-…` | 30 | 179 | ✅ 물풀 리본 갈기 · 꼬리 부피 그대로, 청 → 연두, 몸 물결 맥 |
| 구릉 멧돼지 | `dcf3ee30-…` | 30 | 149 | ✅ 바위 능선이 콘셉트 높이, 능선 틈 주황 |
| 맨드레이크 | `9e2a7525-…` | 30 | 119 | ✅ A 자세 · 옹이 얼굴 · 잎 다발 · 꽃 · 열매 |
| 불씨여우 | `2be3fccc-…` | 30 | 89 | ✅ 꼬리 하나 · 숯 꼬리 불씨 · 검은 다리 |
| 볼퍼팅어 · 흙닭 | — | 각 30 | — | ⏸ 오늘 크레딧(마법탑 몫 60 남김)을 넘어 내일 충전 뒤 — **60** |
| 바로메츠 양 | — | 30 | — | ⏸ Q250 A 확정 — 볼퍼팅어 · 흙닭 뒤 **30**(오늘 남은 29 로는 모자람) |
| 위스프 나방 | — | 0 | — | ✅ 블렌더 + FX(아래 「위스프 나방」) |

### 블렌더 정리 {#cleanup}

`art/tools/blender_cleanup.py <raw.glb> art/creatures/<종> SM_<종> <높이cm> --faces 150000` — 실제 크기(가장 높은 쪽 = 문서 몸 크기에서 잡은 높이), 바닥 가운데 기준점, 면 줄임. 원본 `tripo/<종>_raw.glb`(17 MB 안팎)는 gitignore — Studio 「내 자산」에서 다시 받는다(`task.json` 의 작업 번호).

| 종 | 높이(설정) | 결과 크기(폭 × 길이 × 높이) | 근거 |
|---|---|---|---|
| 검은 개 | 115 | 46 × 142 × 115 cm | 어깨 0.9 m + 머리 · 귀 |
| 재칼로프 | 55 | 28 × 56 × 55 cm | 몸길이 0.5 m 산토끼 + 뿔 |
| 켈피 | 210 | 84 × 283 × 210 cm | 어깨 1.6 m + 든 머리(길이는 꼬리까지) |
| 구릉 멧돼지 | 195 | 113 × 266 × 195 cm | 어깨 1.5 m + 바위 능선. 우두머리(보스)는 크기 배율로 키운다 |
| 맨드레이크 | 40 | 32 × 21 × 40 cm | 키 0.4 m(잎 포함) |
| 불씨여우 | 52 | 22 × 90 × 52 cm | 몸길이 0.6 m 들여우 + 귀(길이는 꼬리까지) |

- **면 수는 15만**: 5만으로 줄이면 UV 이음매가 갈라져 털 끝에 흰 점이 박혔다(검은 개에서 또렷 — 50만 · 15만 · 5만 비교). 15만은 깨끗하다. 지금은 정적 Nanite 메시라 15만이 부담이 아니고, 리깅할 때는 리토폴로지(Tripo 「스마트 메시」 · 블렌더)로 따로 낮춘다.

### 언리얼 — 가져오기 · 재질 {#import}

- `Scripts/Creatures/import_creature_mesh.py`(`GRIM_CREATURE_BATCH` 로 여럿) → `/Game/Grimoire/Creatures/<종>/SM_<종>/StaticMeshes/SM_<종>`(Nanite 켬) · `Textures/T_<종>_BC · _N · _RM`.
- `Scripts/Creatures/make_creature_materials.py` → 마스터 **`/Game/Grimoire/Creatures/Shared/M_GrimCreature`** + 종마다 **`MI_<종>`**. [마법 층](#layers)의 「발광 · 색 변이 재질 마스크」를 **손으로 칠하지 않고 색으로 고른다**: 기본색의 색상(Hue) 범위 · 채도 · 밝기 + 몸 안 자리(물체 로컬 경계 상자의 비율 — 여우는 꼬리 쪽 42 %, 멧돼지는 위쪽 38 %)로 마스크 → 발광(`GlowStrength` · `GlowTint`) · 색 변이(`VariantHueShift` — 재칼로프 뿔 색 변이 자리). Tripo 텍스처가 바뀌어도 그대로 맞는다.

| 종 | 마스크(색상 · 자리) | 발광 |
|---|---|---|
| 검은 개 | 주황(0.05 ± 0.05), 채도 ≥ 0.55 | 숯 틈 불씨 × 8 |
| 재칼로프 | 연두(0.26 ± 0.09) | 뿔 · 털끝 약하게 × 0.6 · 색 변이 자리 |
| 켈피 | 청록(0.52 ± 0.10), 밝기 ≥ 0.5(짙은 몸 빼고 갈기만) | 갈기 · 꼬리 × 2 |
| 구릉 멧돼지 | 주황(0.09 ± 0.06) × 위쪽 38 % | 능선 틈 × 6 |
| 불씨여우 | 주황(0.04 ± 0.05) × 꼬리 쪽 42 %(털도 주황이라 자리로 가름) | 숯 꼬리 불씨 × 6 |
| 맨드레이크 | — | 없음 |

### 발광 세기 — 낮엔 색, 밤엔 은은하게 {#glow}

메인 검수(11-30): 「켈피 갈기가 한낮에 형광 청록으로 빛나 아트 방향(회화적 · 사실적 PBR)보다 세다 — 낮에는 거의 색만, 밤에 은은하게」. 처음 값은 밤에 갈기 빛이 바닥까지 비췄다(Lumen 이 발광을 빛으로 쓴다).

| 종 | `GlowStrength` 전 → 후 | 그 밖 |
|---|---|---|
| 켈피 | 2 → **0.12** | 갈기 색조 덜 진하게, **마스크 안 채도 −35 % · 밝기 × 0.85**(`MaskDesaturate` · `MaskValueScale` — 형광 대신 젖은 물풀) |
| 검은 개 | 8 → **1.2** | 색조 덜 진하게 |
| 구릉 멧돼지 | 6 → **0.8** | 〃 |
| 불씨여우 | 6 → **0.9** | 〃 |
| 재칼로프 | 0.6 → **0.05** | 뿔은 색만(색 변이 자리) |

<a :href="withBase('/art/creatures-3d/glow-compare.jpg')" target="_blank"><img src="/art/creatures-3d/glow-compare.jpg" alt="발광 전후 — 낮 · 밤"></a>

왼쪽부터 낮 전 · 낮 후 · 밤 전 · 밤 후(위에서부터 검은 개 · 켈피 · 멧돼지 · 여우). 밤은 확인 맵의 밤 판 `L_CreatureCheck_Night`(어둡고 푸른 달빛 · 같은 카메라 — `build_creature_check_map.py` 를 `GRIM_CHECK_NIGHT=1` 로, `shoot_creature_check.ps1 -Night`). 레벨의 진짜 밤(하늘 컨트롤러 · 자동 노출)에선 다시 볼 일이 남는다.

### 확인 맵 촬영 {#check-map}

- 맵 **`/Game/Grimoire/Maps/L_CreatureCheck`**(`Scripts/Creatures/build_creature_check_map.py`): 종마다 자리 하나 — 같은 메시를 0 · 90 · 180 · 270° 로 돌린 넷(옆 · 앞 · 옆 · 뒤) + 1.8 m 마네킹(`SKM_Manny_Simple`). 고정 빛 · 회색 바닥 · 노출 고정.
- 촬영 `powershell -File Scripts\Creatures\shoot_creature_check.ps1` → `check-<종>.jpg`(사람 크기 비교) · `check-<종>-close.jpg`(가까이). `-Live` 는 게임 안 생물(아래 「게임 안 메시 교체」)을 불러내 찍는다.

<div class="sheet-grid">
<figure v-for="s in checks" :key="s[0]">
<a :href="withBase('/art/creatures-3d/check-' + s[0] + '.jpg')" target="_blank"><img :src="withBase('/art/creatures-3d/check-' + s[0] + '.jpg')" :alt="s[1]" loading="lazy"></a>
<figcaption>{{ s[1] }}</figcaption>
</figure>
</div>

### 아트 톤 평가 {#art-tone}

[아트 방향 「Painterly High-Fidelity Stylized Realism」](../spec/art-direction) 여덟 키워드로 스스로 매겼다(3 맞음 · 2 대체로 · 1 모자람 · — 이 확인 맵에서 볼 수 없음). 확인 맵은 중립 조명이라 화면 쪽 키워드(색 보정 · 시네마틱 빛 · 환경 · 대기 원근)는 레벨에 놓은 뒤 본다.

| 키워드 | 검은 개 | 재칼로프 | 켈피 | 구릉 멧돼지 | 맨드레이크 | 불씨여우 | 위스프 나방 |
|---|---|---|---|---|---|---|---|
| High-Fidelity 3D Modeling(블록이 아닌 실루엣 · 결) | 3 | 3 | 3 | 3 | 3 | 3 | 2(평면 날개 카드) |
| Stylized Realism(형태 과장 · 재질 사실) | 3 | 3 | 3 | 3 | 3 | 3 | 2 |
| Painterly Color Grading | — | — | — | — | — | — | — |
| Realistic PBR Materials(구운 빛 없이) | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| Cinematic Lighting | — | — | — | — | — | — | — |
| Detailed Environment Art | — | — | — | — | — | — | — |
| Atmospheric Perspective | — | — | — | — | — | — | — |
| Fantasy Aesthetic(마법 빛 · 떠 있는 것) | 3 | 2 | 3 | 3 | 2 | 3 | 3 |

- **PBR 이 2 인 까닭**: Tripo 「조명 제거」를 켰어도 털 다발 사이 그늘이 기본색에 조금 남는다(특히 켈피 몸 · 멧돼지 털). 레벨 빛에서 두 번 어두워 보이면 MI 에서 기본색 밝기를 올리거나 텍스처 들뜨기(AO 빼기)를 한다.
- **재칼로프 · 맨드레이크 Fantasy 2**: 재칼로프는 뿔 빛이 약하고(바람 결 무늬 · 색 변이는 아직 파라미터 자리뿐), 맨드레이크는 마법 효과(비명 음파)가 FX 몫이라 몸만으로는 「걷는 뿌리」 생김새가 전부다.
- 마스코트풍 · 다른 게임 생물 닮음은 1단계 시트 검수 그대로 없음.

### 마법 층 — 한 것과 남은 것 {#layers-status}

| 종 | Tripo 몸 | 따로 만드는 부위 | 재질 마스크 | FX |
|---|---|---|---|---|
| 검은 개 | ✅ | — | ✅ 숯 틈 발광 | ⏸ 그림자 안개 · 웅덩이 데칼 · 발자국 불씨 |
| 재칼로프 | ✅ | — | ✅ 뿔 · 털끝 마스크(발광 약하게) · 색 변이 파라미터 자리 | ⏸ 바람 고리 · 줄기 · 씨앗 |
| 켈피 | ✅ 갈기 · 꼬리 속심 | ⏸ **반투명 물풀 가닥**(블렌더 리본 카드 15 ~ 25 · 목 · 꼬리 본) | ✅ 갈기 발광(반투명 · 물결 노멀은 가닥과 함께) | ⏸ 물 원판 · 물보라 · 물방울 |
| 구릉 멧돼지 | ✅ 바위 능선 | — | ✅ 능선 틈 발광 | ⏸ 솟는 땅 · 흙덩이 · 들꽃 |
| 맨드레이크 | ✅ | ⏸ 잔뿌리 카드(선택) | — | ⏸ 비명 음파 · 흙먼지 |
| 불씨여우 | ✅ 숯 꼬리 | ⏸ 여우불 구슬 셋(작은 구 + 빛) | ✅ 꼬리 불씨 발광 | ⏸ 구슬 빛 · 불티 |
| 위스프 나방 | (블렌더 ✅) | ✅ 날개 카드 · 더듬이 | ✅ 배 · 날개 맥 발광 · 날갯짓 WPO | ⏸ 떼 · 빛 자취 |
| 볼퍼팅어 · 흙닭 · 바로메츠(A) | ⏸ Tripo 대기 | ⏸ 활공 비막 · 떠 도는 돌 셋 · 등 꼬투리 | ⏸ | ⏸ |

⏸ 은 다음 일이다 — FX 는 FX 세션, 켈피 가닥 · 여우불 구슬 · 흙닭 돌 셋은 블렌더 부위 세션이 이 표대로 만든다(Q254 와 함께 메인이 나눈다).

### 게임 안 메시 교체 {#in-game}

기존 게임 데이터가 있는 **재칼로프 · 켈피 · 검은 개**를 기본 도형 몸에서 진짜 메시로 바꿨다.

- C++: `FGrimCreatureBodyPart` 에 **`CustomMesh`**(정적 메시 소프트 참조) 한 칸 — 있으면 기본 도형 대신 그 메시를 부위로 쓰고, 색 영역은 칠하지 않는다(메시 재질 `MI_<종>` 그대로). 메시는 비동기로 싣고(스폰 때 동기로 실으면 멈칫), 그리지 않는 프로세스(-nullrhi 점검)에선 싣지 않는다.
- **땅에 붙이기**(`AGrimCreature::RefreshPose`): 메시 몸은 기준점이 발이라 캡슐 가운데를 축으로 돌리거나 누르면 뜬다. 어느 자세든 부위들의 가장 낮은 점을 캡슐 바닥 − 바닥 거리(캐릭터 이동이 캡슐을 1 ~ 2 cm 띄움)에 붙인다.
  - **잠든 자세**: 기본 도형 몸은 높이를 0.7 로 누르는데, 메시 몸을 누르면 납작해지고 발이 떴다 — 메인 검수에서 「켈피가 떠 보임」으로 나온 것이 이것(밤 촬영이라 켈피가 잠들어 있었다). 메시 몸은 누르지 않는다(리깅 뒤 눕는 동작으로).
  - **죽은 자세**: 옆으로 눕힌 경계 상자는 갈기 · 다리까지 덮어 실제 옆구리보다 넓다 — 상자 바닥을 땅에 붙인 뒤 상자 높이 × `DeadMeshSinkRatio`(0.2, `Config/DefaultGame.ini` `[GrimCreatureSettings]`)만큼 더 내린다.
- **검은 상자**: 죽은 생물 둘레의 체크무늬 상자 · 원뿔 · 공은 옛 몸 부위가 아니라 **전리품 줍기 아이템**(`GrimItemPickup` — 아이템 갈래의 자리표시 모양, 로그 「픽업 GrimItemPickup_0: JackalopeMeat × 1」)이다. 메시 몸 종은 기본 도형 부위를 만들지 않는다(살아 있을 때 그림엔 없다). 아이템 모양을 바꾸는 것은 아이템 쪽 일로 남긴다.
- 데이터: `Scripts/Creatures/make_creature_species.py` 의 `REAL_MESH` — 메시가 있으면 부위를 「몸(메시)」 하나로(캡슐 바닥 `-HalfHeight` · Yaw −90 — 메시 머리 +Y 를 액터 앞 +X 로). 캡슐 · 능력치 · AI 는 그대로.
- **남은 흠**: ① 리깅 전이라 다리가 움직이지 않고 미끄러져 간다(기본 도형 몸과 같음 — Q253) ② 개체 색(성별 · 돌연변이 팔레트)과 성별 부위(수컷 큰 뿔 · 긴 갈기 · 큰 목털)가 메시에 안 칠해진다 — Q254 ③ 검은 개 그림자 걸음 때 「불씨 눈만 보이기」가 몸 전체와 함께 숨는다(눈 소켓 부위가 필요) ④ 메시 몸이 캡슐보다 크다(켈피 높이 210 vs 캡슐 170 — 길이 방향은 캡슐이 짧아 머리 · 꼬리가 벽을 뚫고 들어갈 수 있다). ⑤ 죽어 누운 자세는 몸을 통째로 90° 돌린 것이라 다리가 공중으로 뻗는다(리깅 뒤 죽는 동작으로).

**땅에 닿는지 — 낮게 옆에서**(`shoot_creature_check.ps1 -Live -LiveTime 0.45` 낮 · `0.02` 밤, 불러내기 전에 시간을 멈추고 산 채로 → 그 종만 죽여 같은 자리):

<a :href="withBase('/art/creatures-3d/live-ground.jpg')" target="_blank"><img src="/art/creatures-3d/live-ground.jpg" alt="낮게 옆에서 — 낮 · 밤 · 죽음" style="max-width: 720px"></a>

<div class="sheet-grid">
<figure v-for="s in lives" :key="s[0]">
<a :href="withBase('/art/creatures-3d/check-' + s[0] + '.jpg')" target="_blank"><img :src="withBase('/art/creatures-3d/check-' + s[0] + '.jpg')" :alt="s[1]" loading="lazy"></a>
<figcaption>{{ s[1] }}</figcaption>
</figure>
</div>

### 2단계 진행 기록 {#stage2-log}

| 때 | 한 일 | 크레딧 |
|---|---|---|
| 11-30 | API 키 잔액 확인 — **0**(Tripo API 크레딧과 Studio 웹 크레딧은 따로다. 약 269 는 Studio 쪽). `tripo.py` 가 Cloudflare 에 막히던 것(403 · error code 1010 — 파이썬 기본 User-Agent)을 User-Agent 를 붙여 고침. 앱 내장 브라우저는 Tripo 에 로그인돼 있지 않아 어느 브라우저로 Studio 를 쓸지 사용자에게 물음 | 0 |
| 11-30 | **위스프 나방**(Q252 ✅ 블렌더 + FX) — 아래 「위스프 나방」 | 0 |
| 11-30 | 메인 「크롬으로」 → 사용자 크롬(이 PC) 새 탭에서 Studio. 시범 검은 개(H3.0 · 2K = 30) 뒤 다섯 줄지어 생성 · 내보내기, 탭 닫음 | 180(잔액 89) |
| 11-30 | 블렌더 정리(15만 면) · 언리얼 가져오기 · `M_GrimCreature` · 확인 맵 촬영 · 게임 안 메시 교체(재칼로프 · 켈피 · 검은 개) | 0 |

### 위스프 나방 — 블렌더 + 언리얼 {#wisp-moth}

<a :href="withBase('/art/creatures-3d/wisp-moth-blender.jpg')" target="_blank"><img src="/art/creatures-3d/wisp-moth-blender.jpg" alt="위스프 나방 블렌더 모델 · 텍스처" style="max-width: 720px"></a>

- **텍스처** `art/creatures/wisp_moth_textures.py`: 시트 왼쪽 위 칸(위에서 본 모습)을 그대로 쓴다. 배경 회색은 가장자리부터 번져 지워 알파로(날개 속 회녹색은 남는다), 호박 · 금빛(색상 25 ~ 60°, 채도 · 밝기 높음)을 발광 마스크로. 더듬이는 그림 아래 빈 귀퉁이로 옮겼다 — 날개 평면이 더듬이 자리까지 덮어 더듬이가 두 번(납작하게 · 들려서) 보였기 때문.
- **메시** `art/tools/blender_wisp_moth.py` → `art/creatures/wisp-moth/SM_WispMoth.glb`: 날개 폭 15.2 cm · 면 1,160. 몸 타원체 셋(머리 · 가슴 · 배, 위 투영 UV) + 좌우 날개 평면(12 × 12 격자) + 35° 들린 더듬이 띠 둘. 기준점은 가슴 가운데(나는 생물).
- **언리얼** `Scripts/Creatures/import_creature_mesh.py`(`GRIM_CREATURE_KIND=moth`) → `/Game/Grimoire/Creatures/WispMoth/`: `SM_WispMoth`(Nanite 끔) · `T_WispMoth_D` · `T_WispMoth_E` · **`M_WispMoth`** — 마스크 · 양면, 발광 = 색 × 마스크 × `GlowStrength`(12) × `GlowTint`, **날갯짓 WPO** = 날개 가중치 × sin(시간 × `FlapSpeed` 16 + 물체 위치 위상) × `FlapAmplitudeCm` 3.5. 나이아가라 메시 파티클에선 재질의 Vertex Color 노드가 파티클 색을 돌려주므로 날개 가중치를 정점 색이 아니라 **로컬 X 거리**(뿌리 0.68 cm → 끝 7.1 cm)와 UV(더듬이 아틀라스 제외)로 낸다. 뼈대 없이 떼(나이아가라)로 쓸 수 있다.
- 남은 것: 떼 나이아가라 `NS_WispMoth_Swarm`(3 ~ 5 마리 · 빛 자취 · 빛가루)과 병에 담는 등불 — FX 세션 몫으로 남긴다.
- **흠**: 가까이 보면 날개가 납작한 잎처럼 보인다(평면 카드 하나 — 날개 두께 · 휨 · 반투명 겹침이 없다). 손바닥만 한 종이고 떼로 멀리서 보이므로 지금은 두고, 가까이 볼 일(병에 담은 등불 · 도감)이 생기면 날개를 휜 면 + 반투명 재질로 다시 만든다.

## 리깅 · 애니메이션 길 {#rigging}

조사(2026-11-30):

| 무엇 | 지금 | 뜻 |
|---|---|---|
| 게임의 생물 몸 | `AGrimCreature` 는 종 정의 `BodyParts`(엔진 기본 도형 Cube · Sphere · Cylinder · Cone)를 `BodyRoot` 아래 정적 메시 부위로 만들고 색 영역을 칠한다. 캐릭터 스켈레탈 메시는 숨겨 둔다. 종 정의에 메시를 가리키는 칸이 없다 | 바로 바꾸려면 C++ 한 칸이 필요하다(아래 ①) |
| 로컬 팩 | 동물 뼈대 · 애니메이션 없음(사람 마네킹뿐) | 마켓 팩으로 메우려면 새로 받아야 한다 |
| Tripo 결과 | 뼈대 없는 정적 메시(GLB) | 움직이려면 리깅이 따로 필요 |

**길 세 가지**(제안 순):

1. ✅ **정적 메시로 먼저 바꾼다**(2026-11-30 재칼로프 · 켈피 · 검은 개 — [게임 안 메시 교체](#in-game)): `FGrimCreatureBodyPart` 에 `CustomMesh`(정적 메시 소프트 참조)를 더해, 있으면 기본 도형 대신 그 메시를 부위로 쓴다(헤더 한 칸 — 에디터 닫고 빌드). 종 데이터 `make_creature_species.py` 에서 메시가 생긴 종은 부위를 메시 하나로 바꾼다. 지금 기본 도형 몸도 다리를 움직이지 않으므로 「미끄러져 가는 몸」은 같다 — 생김새만 먼저 바뀐다.
2. **Tripo 자동 리깅 + 기본 동작**(Studio 왼쪽 메뉴 「리깅」 · 「애니메이션」 작업 공간이 있다 — 값은 열어 보지 않았다. 네발 · 두 발 리깅과 걷기 · 뛰기 · 가만히 같은 기본 동작): 시범 한 종에서 값 · 결과를 보고 고른다. 뼈대가 종마다 달라 애님 BP 를 종마다 만든다.
3. **블렌더 Rigify 네발 메타리그**(말 · 늑대 · 고양이 · 새) + 자동 가중치 → 걷기 · 뛰기를 손으로(또는 절차적으로) — 크레딧 0, 손이 많이 든다. 늑대 · 여우 · 멧돼지 · 말은 하나의 「네발 뼈대」를 함께 쓰고 IK 리타깃으로 몸 비율만 맞추면 애니메이션을 나눠 쓸 수 있다.

종마다 고르는 일은 Q253.

## 다시 만들기 {#reproduce}

```bash
python -X utf8 art/creatures/make_prompts.py        # prompts/<id>-sheet.txt (조건 · 종별 메모는 sheets3d.py)
# prompts/<id>-sheet.refs 에 콘셉트 그림 경로(메인 체크아웃 art/creatures/raw/<id>.png)를 쓴 뒤
bash art/tools/run_batch.sh art/creatures 3 jackalope-sheet kelpie-sheet   # 한 장 = codex 세션 하나, 자기 세션 그림인지 검사
python -X utf8 art/creatures/sheets3d.py cut art/creatures/raw/<id>-sheet.png <폴더>   # 시점 낱장 + check.json
```

2단계(Tripo 뒤):

```powershell
# 블렌더 정리(종마다) — 높이는 「블렌더 정리」 표
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P art/tools/blender_cleanup.py -- art/creatures/kelpie/tripo/kelpie_raw.glb art/creatures/kelpie SM_Kelpie 210 --faces 150000
# 언리얼 가져오기 → 재질 → 종 데이터(진짜 메시) → 확인 맵 → 촬영
$env:GRIM_CREATURE_BATCH = "<…>\SM_Kelpie.glb|Kelpie/SM_Kelpie|;…"   # 커맨드렛 -run=pythonscript 로 Scripts\Creatures\import_creature_mesh.py
#   Scripts\Creatures\make_creature_materials.py · make_creature_species.py · build_creature_check_map.py (같은 커맨드렛)
powershell -File Scripts\Creatures\shoot_creature_check.ps1          # check-<종>.jpg · check-<종>-close.jpg
powershell -File Scripts\Creatures\shoot_creature_check.ps1 -Live    # 게임 안 생물 check-live-*.jpg
# 위스프 나방
python -X utf8 art/creatures/wisp_moth_textures.py
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P art/tools/blender_wisp_moth.py -- art/creatures/wisp-moth
```

- 바로메츠 B(쳐냄)는 `SHEET_3D["barometz"]["alt"]` 로 note 첫 두 문장을 바꿔 뽑았다.
- 원본 PNG(`art/creatures/raw/<id>-sheet.png` · 쳐낸 판 `raw/rejected/`)는 gitignore 다 — 이 워크트리 `raw/` 를 메인 체크아웃 `art/creatures/raw/` 로 옮겨 둔다. 문서 그림은 `docs/public/art/creatures-3d/`(시트 1200 px · 쳐낸 판 800 px JPG).
- 셋을 동시에 돌리면 codex 가 남의 세션 그림을 `raw/` 로 옮기는 일이 이번에도 셋 있었다(켈피 · 검은 개 · 불씨여우) — `run_codex_job.sh` 의 세션 검사가 모두 자기 그림으로 바꿨고, 끝난 뒤 시트 해시가 모두 서로 다름을 확인했다.
