---
aside: false
---

# 마법 생물 3D — 1번 지역

> 상태: **1단계(모델링 시트) 검수용** · 2026-11-30 · GPT 이미지(Codex CLI). Tripo 크레딧은 아직 쓰지 않았다 — 시트를 사용자가 확인한 뒤 2단계(Tripo → 블렌더 → 언리얼)로 간다.
>
> 대상: [마법 생물 콘셉트 「1. 마법탑 · 온난 지대」](./creature-concepts#region-1) 10종. 카벙클은 마스코트 세션이 다루므로 뺐다(1번 지역 명단에 원래 없다 — 새 종 후보).
>
> 만드는 길은 [1번 지역 — 필요한 3D 모델 「읽는 법」](./region1-assets#읽는-법)의 **Tripo**(GPT 시트 → Tripo 멀티뷰 → 블렌더 정리 → 언리얼)다. 프롬프트는 `art/creatures/sheets3d.py`(조건 `SHEET_RULES` · 종별 메모 `SHEET_3D`)가 쓰고, `art/creatures/make_prompts.py` 가 `prompts/<id>-sheet.txt` 로 낸다.

<script setup>
import { withBase } from 'vitepress'  // 그림 링크(href)는 base(/Grimoire/)가 저절로 붙지 않는다 — img src 는 붙는다
const sheets = [
  ['jackalope-sheet', '재칼로프'], ['kelpie-sheet', '켈피'], ['black-dog-sheet', '검은 개'], ['wolpertinger-sheet', '볼퍼팅어'],
  ['erdhenne-sheet', '흙닭 에르트헨'], ['barometz-sheet', '바로메츠 양 — A(콘셉트 그림)'], ['barometz-sheet-b', '바로메츠 양 — B(글)'],
  ['wisp-moth-sheet', '위스프 나방(블렌더 참고)'], ['mandrake-sheet', '맨드레이크'], ['foxfire-fox-sheet', '불씨여우'], ['hill-boar-sheet', '구릉 멧돼지'],
]
</script>

<style>
.sheet-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 12px; margin: 12px 0 24px; }
.sheet-grid figure { margin: 0; border: 1px solid var(--vp-c-divider); border-radius: 8px; overflow: hidden; background: var(--vp-c-bg-soft); }
.sheet-grid img { display: block; width: 100%; height: auto; }
.sheet-grid figcaption { padding: 6px 10px; font-size: 13px; }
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
| 검은 개 `black-dog` | v2(늑대 체형으로 고침) | 🔸 고친 뒤 다시 확인 없음 — Q251 | Tripo | 대상(Q251 확인과 함께) |
| 볼퍼팅어 `wolpertinger` | v3(날다람쥐 체형 · 혈맥 비막으로 고침) | 🔸 고친 뒤 다시 확인 없음 — Q251 | Tripo | 대상(Q251) |
| 흙닭 에르트헨 `erdhenne` | v2(축척 고침) | 🔸 고친 뒤 다시 확인 없음 — Q251 | Tripo + 블렌더(떠 있는 돌 셋) | 대상(Q251) |
| 바로메츠 양 `barometz` | v2 | — 피드백 없음, 그림 ≠ 글 | Tripo + 블렌더(등 꼬투리 줄기) | **보류 — Q250**(A · B 고름) |
| 위스프 나방 `wisp-moth` | v2 | — 피드백 없음 | **블렌더 + FX**(Q252) | 대상 아님 |
| 맨드레이크 `mandrake` | v2(걷는 인삼 뿌리 사람) | ✅ 「맨드레이크 좋아」(11-19) | Tripo | 대상 |
| 불씨여우 `foxfire-fox` | v2 | — 피드백 없음 — Q251 | Tripo + FX(여우불 구슬) | 대상(Q251) |
| 구릉 멧돼지 `hill-boar` | v2 | ✅ 「멧돼지는 좋아」(11-19) | Tripo | 대상(필드 보스) |

**위스프 나방이 블렌더인 까닭**(Q252): 날개 폭 0.15 m 의 작은 몸, 반투명 날개 넷 · 가는 다리 · 깃털 더듬이, 게임에서는 떼로 날며 빛나는 생물이다. Tripo 는 얇은 날개를 두꺼운 불투명 판으로 만들고 다리 · 더듬이를 녹인다. 블렌더로 몸 덩어리 + 날개 평면 카드 넷(시트의 등 쪽 그림을 알파 · 발광 텍스처로) + 날갯짓 본 둘을 만들고, 떼 · 빛 자취는 나이아가라로 낸다 — 크레딧 0.

## 시트 보드 {#board}

왼쪽은 콘셉트 정본, 오른쪽은 통과한 모델링 시트(바로메츠는 A). 그림을 누르면 크게 열린다.

<a :href="withBase('/art/creatures-3d/board.jpg')" target="_blank"><img src="/art/creatures-3d/board.jpg" alt="콘셉트와 모델링 시트 보드"></a>

**자른 시점**(`sheets3d.py cut` 결과, 키를 맞춘 뒤) — 왼쪽부터 정면 · 왼쪽 · 뒤 · 오른쪽(그린 것) · 오른쪽(왼쪽 거울, Tripo 기본) · 3/4 앞. 위에서부터 재칼로프 · 켈피 · 검은 개 · 볼퍼팅어 · 흙닭 · 바로메츠(A) · 맨드레이크 · 불씨여우 · 구릉 멧돼지.

<a :href="withBase('/art/creatures-3d/views.jpg')" target="_blank"><img src="/art/creatures-3d/views.jpg" alt="자른 시점" style="max-width: 640px"></a>

## 검수 {#review}

기준: ① 시점 사이 일관성(같은 무늬 · 다리 수 · 크기) ② 콘셉트와 같은 개체 ③ [시트 조건](#sheet-rules) ④ 유명 IP 와 닮지 않음. 수치는 `check.json` — 키 차이는 자르기 전, IoU 는 키를 맞춘 뒤.

| 종 | 통과 판 | 키 차이 | IoU | 판정 · 메모 | IP 닮음 검사 |
|---|---|---|---|---|---|
| 재칼로프 | 1번째 | 0.009 | 0.89 | ✅ 통과. 뿔이 콘셉트보다 흐린 세이지색 — 뿔 색은 변이마다 바꾸는 재질 파라미터라 언리얼에서 뿔 마스크로 칠한다. 옆에서 뿔이 귀 앞에 겹쳐 보인다(정면에선 떨어짐) | 실제 산토끼 비율, 마스코트풍 아님 |
| 켈피 | 1번째 | 0.007 | 0.91 | ✅ 통과. 갈기 · 꼬리는 불투명 청록 리본 — 콘셉트의 맑은 물빛 · 투명감은 언리얼 재질(갈기 마스크에 반투명 · 흐르는 무늬) | 불꽃 · 뿔 없는 말 |
| 검은 개 | 1번째 | 0.011 | 0.85 | ✅ 통과. 숯 결 틈의 불씨는 주황 무늬 — 발광 마스크로 쓴다 | 뿔 · 해골 장식 없는 늑대 |
| 볼퍼팅어 | **4번째** | 0.259 → 맞춤 | 0.80 | ✅ 통과. 쳐낸 판: 1번째 큰 사슴뿔(콘셉트는 작은 노루 뿔), 2번째 털이 옅은 갈색 · 비막 베이지, 3번째 머리 · 귀가 커져 만화풍 + 아래 줄 칸이 맞닿음. 4번째는 정면 · 뒤를 옆보다 작게 그려 자르기에서 키를 맞췄다 | 노랑 · 검정 줄무늬 · 큰 만화 눈 없음 |
| 흙닭 에르트헨 | 1번째 | 0.022 | 0.81 | ✅ 통과. 떠 있는 돌 셋을 빼고 머리에 작은 돌 비늘 장식만 — 떠 도는 돌은 따로. 꽁지깃 큰 부채는 콘셉트대로 | — |
| 바로메츠 양 | A 1번째 · B 3번째 | 0.014 · 0.023 | 0.72 · 0.83 | 🔸 **보류(Q250)**. A = 콘셉트 그림(크림 양털 + 이끼 · 고사리 망토), B = 글(온몸 이끼 덤불). 둘 다 시트 조건은 통과. 2번째(A 와 B 사이)는 쳐냄. 등의 가는 줄기 + 솜털 꼬투리는 몸에서 뺐다 | 둥근 양털 공 캐릭터와 다름 |
| 위스프 나방 | 2번째 | — | — | ✅ 블렌더 참고 그림으로 통과(Tripo 아님). 1번째는 종별 배치(위 · 아래 시점)를 안 따라 쳐냄. 2번째는 위 · 옆 · 정면 · 아래 · 3/4 · 뒤에 가깝다 — 등 쪽 날개 무늬를 날개 텍스처로 쓴다. 날개가 반투명하게 나왔다(블렌더 텍스처엔 오히려 맞음) | — |
| 맨드레이크 | 1번째 | 0.017 | 0.87 | ✅ 통과. A 자세, 뿌리 손가락이 굵다(사람 손 아님). 입은 둥근 구멍 | 늙은 인삼 질감 — 둥근 몸 · 큰 눈의 잎 머리 캐릭터들과 다름 |
| 불씨여우 | 1번째 | 0.061 | 0.78 | ✅ 통과. 여우불 구슬은 FX. 3/4 두 칸이 옆모습에 가깝다(Tripo 는 안 씀). 그린 오른쪽 옆의 꼬리 각도가 조금 달라 Tripo 엔 거울을 넣는다 | **꼬리 하나** · 불꽃 아닌 숯불 |
| 구릉 멧돼지 | **3번째** | 0.052 | 0.81 | ✅ 통과. 쳐낸 판: 1번째 등 돌판이 낮아 콘셉트의 산맥 실루엣이 약함, 2번째 옆구리 · 다리 털에 주황 줄무늬가 번짐. 3번째는 아래 줄 칸이 맞닿아 칸 나눔으로 잘랐다(3/4 앞에 이웃 조각 — Tripo 는 안 씀) | 흰 털 · 거대 신 멧돼지 느낌 없음, 등 선돌 산맥이 고유 |

통과 9 · 보류 1(바로메츠 A · B — Q250). 뽑은 시트 18장 = 남긴 것 11(바로메츠 A · B 포함) + 쳐냄 7. 쳐낸 판은 아래에 접어 둔다.

<details><summary>쳐낸 시트 7장 보기</summary>

| 종 | 판 | 까닭 |
|---|---|---|
| 볼퍼팅어 | <a :href="withBase('/art/creatures-3d/wolpertinger-sheet-r1.jpg')" target="_blank"><img src="/art/creatures-3d/wolpertinger-sheet-r1.jpg" alt="볼퍼팅어 1번째" style="max-width: 360px"></a> | 1번째 — 큰 사슴뿔 |
| 볼퍼팅어 | <a :href="withBase('/art/creatures-3d/wolpertinger-sheet-r2.jpg')" target="_blank"><img src="/art/creatures-3d/wolpertinger-sheet-r2.jpg" alt="볼퍼팅어 2번째" style="max-width: 360px"></a> | 2번째 — 털 · 비막 색이 콘셉트와 다름 |
| 볼퍼팅어 | <a :href="withBase('/art/creatures-3d/wolpertinger-sheet-r3.jpg')" target="_blank"><img src="/art/creatures-3d/wolpertinger-sheet-r3.jpg" alt="볼퍼팅어 3번째" style="max-width: 360px"></a> | 3번째 — 만화풍 머리 · 귀, 칸 맞닿음 |
| 구릉 멧돼지 | <a :href="withBase('/art/creatures-3d/hill-boar-sheet-r1.jpg')" target="_blank"><img src="/art/creatures-3d/hill-boar-sheet-r1.jpg" alt="멧돼지 1번째" style="max-width: 360px"></a> | 1번째 — 등 돌판이 낮음 |
| 구릉 멧돼지 | <a :href="withBase('/art/creatures-3d/hill-boar-sheet-r2.jpg')" target="_blank"><img src="/art/creatures-3d/hill-boar-sheet-r2.jpg" alt="멧돼지 2번째" style="max-width: 360px"></a> | 2번째 — 옆구리 주황 줄무늬 |
| 바로메츠 양 | <a :href="withBase('/art/creatures-3d/barometz-sheet-r2.jpg')" target="_blank"><img src="/art/creatures-3d/barometz-sheet-r2.jpg" alt="바로메츠 2번째" style="max-width: 360px"></a> | 2번째 — A 와 B 사이(가슴 · 다리만 양털) |
| 위스프 나방 | <a :href="withBase('/art/creatures-3d/wisp-moth-sheet-r1.jpg')" target="_blank"><img src="/art/creatures-3d/wisp-moth-sheet-r1.jpg" alt="나방 1번째" style="max-width: 360px"></a> | 1번째 — 위 · 아래 시점 없음 |

</details>

### 종별 시트

<div class="sheet-grid">
<figure v-for="s in sheets" :key="s[0]">
<a :href="withBase('/art/creatures-3d/' + s[0] + '.jpg')" target="_blank"><img :src="withBase('/art/creatures-3d/' + s[0] + '.jpg')" :alt="s[1]" loading="lazy"></a>
<figcaption>{{ s[1] }}</figcaption>
</figure>
</div>

## 몸 메시에서 뺀 것 {#parts}

| 종 | 뺀 것 | 만드는 길 |
|---|---|---|
| 재칼로프 | 뿔 색 변이 · 바람 결 | 뿔 마스크 재질 파라미터(색 변이), 바람 고리 · 줄기는 FX |
| 켈피 | 물 갈기의 투명감 · 물방울 · 발굽 물 원판 | 갈기 · 꼬리 마스크에 반투명 · 흐르는 무늬 재질, 물보라 · 원판은 FX |
| 검은 개 | 그림자 안개 · 발밑 웅덩이 · 불씨 발광 | 안개 FX · 웅덩이 데칼 · 숯 틈 발광 마스크 |
| 볼퍼팅어 | 활공할 때 펴지는 비막 | 서 있는 자세의 접힌 비막만 메시 — 활공은 리깅(앞 · 뒷다리 사이 비막 본) 또는 활공 전용 메시. 2단계 리깅 조사에서 정한다 |
| 흙닭 에르트헨 | 머리 위에 떠 도는 돌 셋 | 블렌더 작은 돌 셋 + 머리 소켓에서 도는 컴포넌트 |
| 바로메츠 양 | 등의 가는 줄기 + 솜털 꼬투리, 발굽 뿌리털 | 블렌더 곡선 줄기 + 꼬투리(또는 카드), 뿌리털 · 빛나는 맥은 데칼 · FX |
| 위스프 나방 | (전부) | 블렌더 + 나이아가라 — Q252 |
| 맨드레이크 | 비명 음파 · 흙먼지 · 가는 잔뿌리 | FX, 잔뿌리는 굵은 몇 가닥만 메시 |
| 불씨여우 | 여우불 구슬 셋 · 꼬리 불티 | FX(구슬은 빛 + 작은 구 메시), 숯 틈 발광 마스크 |
| 구릉 멧돼지 | 솟는 땅 · 흙덩이 · 발자국 들꽃 · 돌 틈 빛 | FX · 데칼, 돌 틈 발광 마스크 |

## 2단계 — Tripo 계획과 크레딧 {#tripo-plan}

> 1단계에서 쓴 Tripo 크레딧은 **0** 이다. 아래는 계획이다 — 메인 「진행」 뒤에만 한다. 한도는 이 작업 전체 **200**.

- **넣는 것**: `sheets3d.py cut` 의 `front.png` · `left.png` · `back.png` · `right-mirror.png` → `python art/tools/tripo.py multiview <front> <left> <back> <right> <결과 폴더>`. 시범에서 Tripo `left` 가 시트의 왼쪽 옆(머리가 그림 왼쪽)과 같은지 본다.
- **시범**: 켈피(정본 확인 · 형태 단순 · 기존 데이터) 한 종을 `--fast`(기하 · 텍스처 standard)로 먼저 — 결과 `task.json` 의 `consumed_credit` 로 실제 단가를 잰다. 모자라면 텍스처만 detailed 로 한 번 더. 가장 싼 쓸 만한 설정으로 나머지를 돈다.
- **순서**: 켈피 → 검은 개 → 재칼로프(기존 게임 데이터) → 구릉 멧돼지(필드 보스) → 맨드레이크 → 볼퍼팅어 · 흙닭 · 불씨여우(Q251 뒤) → 바로메츠(Q250 뒤).

| 설정 | 한 종 예상 | 9종(나방 빼고) | 200 안에서 |
|---|---|---|---|
| 최고(기하 · 텍스처 detailed, `tripo.py` 기본) | 약 50 ~ 60(앞마당 소품 넷 240 = 하나 60, Studio HD 55) | 약 450 ~ 540 | 3종 |
| 텍스처만 detailed | 약 35 ~ 45(추정) | 약 315 ~ 405 | 4 ~ 5종 |
| standard(`--fast`) | 약 25 ~ 35(추정) | 약 225 ~ 315 | 5 ~ 7종 |

단가는 추정이다(API 단가표를 이 세션에서 확인하지 않았다) — 시범 한 번의 `consumed_credit` 로 바로잡는다. 계정 잔액 약 269 중 60 은 마법탑 세션 몫이라 이 작업 한도는 200 이다. **200 으로 9종을 다 하려면 한 종 22 이하**여야 해서 standard 로도 2 ~ 4종은 남을 수 있다 — 남는 종과 필요한 크레딧은 2단계 보고에 적는다.

## 다시 만들기 {#reproduce}

```bash
python -X utf8 art/creatures/make_prompts.py        # prompts/<id>-sheet.txt (조건 · 종별 메모는 sheets3d.py)
# prompts/<id>-sheet.refs 에 콘셉트 그림 경로(메인 체크아웃 art/creatures/raw/<id>.png)를 쓴 뒤
bash art/tools/run_batch.sh art/creatures 3 jackalope-sheet kelpie-sheet   # 한 장 = codex 세션 하나, 자기 세션 그림인지 검사
python -X utf8 art/creatures/sheets3d.py cut art/creatures/raw/<id>-sheet.png <폴더>   # 시점 낱장 + check.json
```

- 바로메츠 B 는 `SHEET_3D["barometz"]["alt"]` 로 note 첫 두 문장을 바꿔 뽑았다.
- 원본 PNG(`art/creatures/raw/<id>-sheet.png` · 쳐낸 판 `raw/rejected/`)는 gitignore 다 — 이 워크트리 `raw/` 를 메인 체크아웃 `art/creatures/raw/` 로 옮겨 둔다. 문서 그림은 `docs/public/art/creatures-3d/`(시트 1200 px · 쳐낸 판 800 px JPG).
- 셋을 동시에 돌리면 codex 가 남의 세션 그림을 `raw/` 로 옮기는 일이 이번에도 셋 있었다(켈피 · 검은 개 · 불씨여우) — `run_codex_job.sh` 의 세션 검사가 모두 자기 그림으로 바꿨고, 끝난 뒤 시트 해시가 모두 서로 다름을 확인했다.
