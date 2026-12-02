# 마법탑 건축 — 조사와 다시 세우기 계획

> **2026-12-02 미결 정리 — Q320~Q329 는 리디자인으로 정리했다**(정해짐 Q320 · Q321 · Q322 · Q324 · Q326 · Q329, 없어짐 Q328, 다시 물음 Q323 · Q325 · Q327 — 아래 「(g)」). 2026-12-01 리디자인으로 보류했었다. 원리는 유지. 사용자가 탑을 판타지 쪽으로 새로 디자인하기로 해 외관 · 실내 원화를 먼저 뽑는다([마법탑 리디자인 원화](./tower-redesign)). 아래의 돌 쌓기 · 셸 + 겉켜 · 받침의 이유 · 풍화 원리는 새 원화에도 그대로 쓴다.

> 상태: **계획(구현 전)** · 2026-12-01 · 사용자 판정 「마탑은 좀 심각함」
>
> 사용자 비판: ① 돌벽돌이 서로 맞물리지 않아 밤에 빛이 샌다 ② 절단면이 너무 날카로워 「누가 봐도 AI 자동 생성 돌린 느낌」이고 품질이 낮다 ③ 콘셉트를 흉내 낸다고 붙인 튀어나온 다리 · 지지대는 왜 있는지 모르겠다 — 「건축에 너무 무지하다」.
>
> 이 문서는 실제 건축 원리와 레퍼런스를 조사해 **무엇을 · 왜 · 어떻게** 바꿀지 정한다. 메시 · 맵은 아직 고치지 않았다. [Q320~Q329](../spec/decisions#미결-질문)는 리디자인 뒤 정리했고(아래 「(g)」), 남은 Q323 · Q325 · Q327 에 답하면 마법탑 세션이 구현한다. 관련: [마법탑 구역 아트 시범](./tower-art) · [마법탑 실내 레벨 디자인](./tower-interior) · [아트 방향](../spec/art-direction).

## 한 화면 요약

| | 지금(3판) | 바꿀 것 | 까닭(조사) |
|---|---|---|---|
| **벽** | 곧은 상자 돌 수천 개를 원 둘레에 늘어놓음. 줄눈 2.4 cm 가 벽을 꿰뚫고, 그 뒤를 숨긴 띠 하나가 막는다 | **속이 꽉 찬 이어진 벽(셸)** 위에 겉켜 돌을 얹는다. 돌 겉면은 원을 따라 굽고, 줄눈은 1~1.5 cm 로 모르타르가 채운다 | 실제 벽은 겉켜 · 속채움 · 안켜로 꽉 차 있다. 마름돌 줄눈은 몇 mm ~ 13 mm 다 |
| **돌 모양** | 모든 돌에 같은 무작위(같은 단 높이 · 깨짐 60 % · 평면으로 벤 귀퉁이 · 40° 하드 엣지) | 밑동 · 몸 · 테돌로 **위계**를 나누고, 깨짐 · 닳음 · 이끼는 **원인이 있는 자리**에만(밑동 · 모서리 · 물길 · 위를 보는 면) | 큰 돌은 밑과 모서리에 쓴다. 물이 흐르고 고이는 곳이 닳고 이끼 낀다 |
| **비례** | 지름 38 m · 꼭대기 약 75 m(높이 : 지름 ≈ 2), 층마다 안으로 들어가는 「케이크」 | **넓은 기단(1~2층) + 가는 몸(지름 22 m)**, 꼭대기 약 90 m. 멀리서는 콘셉트의 가는 탑으로 읽힌다 | 콘셉트 높이 : 지름 ≈ 4. 실제 높은 탑(시에나 87 m · 볼로냐 97 m)도 몸이 가늘다 |
| **지지대** | 1층 둘레 큰 버팀벽 넷 + 작은 열여섯(통돌 상자를 계단처럼), 받치는 것 없는 까치발 64 개씩 | 버팀벽을 빼고 **밑동 비탈(talus) + 박차(spur)**. 까치발은 **발코니 · 회랑 · 망루처럼 내민 것 밑에만** | 버팀벽은 볼트가 벽을 옆으로 미는 곳에 선다. 둥근 탑은 그런 힘이 없어 성탑은 밑동을 두껍게 한다 |
| **꼭대기** | 내민 관측층 고리 · 돔 · 혼천의 | **「곶 위의 마법 등대」** — 까치발 띠가 받치는 회랑 + 유리 등실 + 종 모양 지붕 + 혼천의 빛, 망루 하나 | 바닷가 곶 위의 높은 탑 = 등대. 회랑은 돌출 총안(machicolation)처럼 까치발이 받친다 |
| **만드는 법** | 블렌더 스크립트가 돌을 낱개로 찍음 | **셸 + 손 닿는 띠(0~12 m)는 돌 메시 + 위는 타일 마름돌 재질과 변위 + 테돌 키트 + 풍화 마스크** | 게임 성 키트는 트림 시트 · 정점 색 · 변위로 만든다. 틈이 구조적으로 생길 수 없다 |

![](/art/tower-architecture/diag-board.jpg)

*콘셉트(왼쪽 위)와 지금 탑 스샷(2026-12-01, `Saved/Gallery/tower-1201` — 02 · 12 · 10).*

## (a) 지금 탑 진단 — 왜 「AI 자동 생성」처럼 보이나

마법탑 세션의 「벽돌 점검」(2026-12-01, 키트 코드를 읽기만 한 점검)과 이 세션이 키트(`art/tools/tower_kit/kit_common.py` · `kit_tower2.py`, 치수 `Scripts/Tutorial/tower2_plan.py`)를 읽은 결과다.

### 핵심 셋

1. **벽이 「벽」이 아니라 「상자 더미」다.** 바깥벽 한 바퀴가 이어진 면 없이 직육면체 돌(두께 = 벽 두께 0.8 ~ 1.1 m)을 원 둘레에 접선으로 놓은 것이다(`ashlar_ring`). 쐐기꼴이 아니라서 바깥 면에서 이웃 돌 사이가 **V 자로 벌어진다**(1층 r 19 m · 돌 0.8 ~ 1.4 m → 세로 틈 약 4.5 ~ 6.5 cm). 여기에 일부러 넓힌 줄눈 2.4 cm 와 둥근 깎임 6 cm 가 더해져 겉에서는 **폭 10 cm 넘는 홈**이 된다. 가로 줄눈 2.4 cm 도 벽 두께 전체를 꿰뚫고, 모르타르 메시는 없다. 틈 너머는 벽 속에 숨긴 어두운 띠(`backing`) 하나가 막는데, 이 띠를 **3° 칸 단위**(r 19 m 에서 약 1 m)로 만들어 창 · 발코니 문 둘레의 칸을 통째로 뺀다 — 창틀 바깥 **30 ~ 80 cm 띠에는 막이가 없어** 밤에 실내 빛이 돌 틈으로 샌다. 창마다 생긴다.
2. **까닭 없는 고른 무작위.** 단 높이 0.40 ~ 0.52 m, 돌 길이 0.8 ~ 1.4 m 를 모든 층 · 모든 자리에서 같은 분포로 뽑는다. 큰 돌 · 작은 돌의 위계, 모서리돌 · 아치 쐐기돌 · 층 띠 위아래의 다른 쌓기가 없다. 돌마다 noise 변위(±1.4 ~ 2.4 cm) · 꼭짓점 흔들기(±0.7 cm)를 따로 줘 이웃 돌 면이 서로 다른 평면이고, 바깥 돌의 60 %(+35 %)는 귀퉁이를 **평면 하나로 비스듬히 잘라**(`_chip` — `bisect_plane`) 칼로 벤 면이 생긴다. 그 뒤 40° 넘는 모서리를 모두 하드 엣지로 만들어 잘린 면 경계가 날카로운 선으로 선다. 장식도 같다 — 단 밑 까치발 **64 개 × 단마다**, 옥상 처마 받침 64 × 2, 관측층 까치발 48 · 60, 첨탑 스무 개가 완전한 등간격이다. 「규칙 하나 + 고른 소음」이 사람이 「자동 생성」이라고 느끼는 바로 그 무늬다.
3. **구조 논리 없는 장식과 비례.** 1층 둘레 큰 버팀벽 넷(`BIG_BUTTRESS`)은 단마다 **통돌 상자 하나**(예: 4.3 × 2.1 × 2.6 m)에 18° 기운 갓판을 얹은 것이고, 받칠 것(볼트 · 아치 · 지붕 무게)이 없는 높이에서 끝난다. 작은 버팀벽 열여섯은 1층 창 사이마다 튀어나와 「다리」로 읽힌다. 근거는 3판 검수의 「사일로」 평을 고치려고 콘셉트의 벌어진 밑동을 **모양만 따라 넣은 것**이었다(점검 보고). 그리고 탑 전체가 지름 38 m · 꼭대기 약 75 m(높이 : 지름 ≈ 2)에 두 층마다 안으로 들어가는 「층층 케이크」라, 콘셉트의 가늘고 높은 탑(높이 : 지름 ≈ 4)과 실루엣부터 다르다.

![](/art/tower-architecture/fig-wall-plan.svg)

![](/art/tower-architecture/fig-courses.svg)

### 그 밖에

- **텍스처**: 스캔 돌 재질을 돌마다 UV 를 따로 펴 무늬가 돌 경계에서 끊긴다(재질은 형태 문제를 가리지 못한다 — 점검 보고).
- **창**: 창 테가 벽 두께를 덮어 둘레 돌 어긋남을 가린다(`KE.window(depth=depth + 0.02)`). 그래서 창이 벽 **겉에 붙은 테**처럼 보이고, 두꺼운 돌벽의 깊이(벌어진 안쪽 면)가 읽히지 않는다.
- **시간의 흔적이 없다**: 탑이 완전한 원통이고 기울기 · 닳음 · 물 자국 · 얼룩이 없다(덩굴 넷만).
- **칸막이**(`ashlar_wall`)는 뒤 막이가 아예 없어 방끼리 틈이 비친다(밖에선 안 보임).

## (b) 조사 요약

### 1. 석조 원리

| 주제 | 실제 | 우리에게 |
|---|---|---|
| 마름돌 · 막돌 | 마름돌(ashlar)은 반듯하게 다듬은 돌을 켜(course)로 쌓은 것, 막돌(rubble)은 다듬지 않은 돌. 두꺼운 벽은 **겉을 마름돌로, 속을 막돌 + 모르타르로 채우는** 것이 흔했다 — 겉켜 · 속채움 · 안켜가 함께 올라가고 모르타르를 부어 단단한 속을 만든다 | 벽 = 속이 꽉 찬 덩어리. 겉 돌은 그 위의 「옷」 |
| 줄눈 폭 | 마름돌은 줄눈이 아주 가늘다 — 몇 mm(Historic England). 옛 교본은 3/16 ~ 1/2 인치(약 5 ~ 13 mm), 1/4 인치(약 6 mm)가 보기 좋다고 했다 | 1 ~ 1.5 cm(양식화로 조금 키움), **모르타르가 채우고 돌 면보다 0.5 ~ 1 cm 들어간다**. 꿰뚫린 틈은 없다 |
| 켜 높이 · 돌 크기 | 지역 석조 설계 지침은 켜 높이를 정해 쌓고, **큰 돌은 벽 밑동과 모서리(quoin)에 아꼈다** | 밑동 큰 돌 → 몸 → 위로 갈수록 낮은 켜. 한 켜는 둘레 전체가 같은 높이 |
| 엇갈려 쌓기 | 세로 줄눈이 위아래 켜에서 겹치지 않게 엇갈린다(break joint). 모서리돌은 몸 벽보다 앞서 올리고 옆 벽을 계단처럼 물린다 | 세로 줄눈은 아래 켜와 돌 길이의 1/3 이상 엇갈림 |
| 맞물림 | 바다 한가운데 등대는 돌을 **장부(dovetail)로 서로 끼워** 맞췄다 — 스미턴 탑(1759) · 벨록 등대(아래 30 ft 가 맞물린 화강암 덩이) | 「돌끼리 맞물린다」의 가장 센 예. 우리 탑은 바닷가 곶이니 밑동에 어울린다 |
| 두꺼운 벽의 창 | 벌어진 창(splayed opening): 벽 한쪽은 좁고 다른 쪽은 넓다 — 중세 건축의 특징, 빛이 더 넓게 든다 | 바깥은 좁고 안은 넓게. 벽 두께가 창마다 보인다 |
| 층 띠 · 물 끊기 | 층 띠(string course)는 벽을 가로지르는 내민 띠 — 빗물이 벽을 타고 흐르지 않게 하는 쓸모(drip mould)와 꾸밈. 창 위의 것은 비 막이 테(hood mould) | 띠 밑에 물 끊기 홈. 띠 바로 아래는 깨끗하고, 문지방 양 끝 아래에 물 자국 |
| 풍화 · 이끼 | 석조 문제의 대부분은 물이다. 젖은 돌은 얼고 녹으며 상한다. 이끼는 습기가 있다는 표시이고 습기를 붙잡아 둔다 | 위를 보는 면 · 밑동 · 그늘 쪽에 이끼, 돌출부 아래에 물 자국, 손 닿는 모서리 닳음 |

### 2. 둥글고 높은 탑의 구조

| 요소 | 무엇 · 왜 | 출처 |
|---|---|---|
| 밑동 비탈(batter · talus) | 성벽 밑의 경사면. 벽을 두껍게 해 무너뜨리기 · 기어오르기 어렵게 하고 떨어뜨린 돌이 튄다 | Wikipedia「Talus」·「Batter」 |
| 박차(spur) | 둥근 탑 밑을 받치는 삼각 버팀(네모 밑 → 둥근 몸). 굿리치 성은 각진 네모 기단이 피라미드꼴로 원통에 스며든다 — 땅굴 파기를 막으려고 | English Heritage 굿리치 성 용어집 · Herefordshire 지명 사전 |
| 버팀벽(buttress) | 벽을 옆으로 미는 힘(볼트 추력)을 받아 땅으로 내린다 — **힘이 오는 자리에만**, 아래로 갈수록 두껍게. 둥근 벽은 힘을 둘레(고리)로 나눠 받아 따로 기둥이 필요 없다(조사 결과로 확인한 문장은 아니고 일반 원리 — 아래 그림 ②) | Wikipedia「Buttress」·「Flying buttress」 |
| 까치발(corbel) | 벽에서 내민 받침돌 — 지붕 · 아치 · 내민 벽을 받친다. 벽돌 규정은 한 켜 내밈 ≤ 높이 ½ · 두께 ⅓, 전체 내밈 ≤ 벽 두께 ½ | British History 용어집 · Brick Industry Association |
| 내민 총안(machicolation) | 까치발 사이에 바닥 구멍을 낸, 탑 · 벽 꼭대기의 내민 회랑 | Pitt 중세 미술 용어집 · Wikipedia |
| 망루(bartizan) | 성벽 · 탑 윗부분에서 내민, 벽에 매달린 작은 탑(모서리에 흔하다) | World History Encyclopedia 용어집 |
| 원뿔 지붕 | 아일랜드 원형탑은 돌 원뿔 갓, 스코틀랜드 탑집은 까치발 띠 위의 원뿔 지붕 망루(크레이기바) | Wikipedia「Irish round tower」· Canmore |

![](/art/tower-architecture/fig-structure.svg)

### 3. 실제 예

| 건물 | 볼 것 | 크기(출처) |
|---|---|---|
| [아일랜드 원형탑](https://en.wikipedia.org/wiki/Irish_round_tower) — 예: [킬마크두아](https://commons.wikimedia.org/wiki/Category:Kilmacduagh_Round_Tower) | 가장 단순한 높은 원통 돌탑. 문이 땅에서 2 ~ 3 m 위(밑은 꽉 찬 돌), 돌 원뿔 갓 | 20 ~ 40 m · 밑 지름 5 ~ 6 m · 벽 0.9 ~ 1.4 m. 킬마크두아 34.8 m · 5.7 m · 밑 벽 약 2 m |
| [벨록 등대](https://en.wikipedia.org/wiki/Bell_Rock_Lighthouse) · [스미턴 탑](https://en.wikipedia.org/wiki/Smeaton%27s_Tower) | 아래로 벌어지는 곡선 몸, 맞물린 화강암 밑동, 꼭대기 등실 | 벨록 35 m · 지름 12.8 → 4.6 m, 아래 켜 화강암 |
| [굿리치 성](https://en.wikipedia.org/wiki/Goodrich_Castle) | 둥근 탑 밑의 박차 — 콘셉트 「벌어진 밑동」의 실제 문법 | — |
| [크레이기바 성](https://en.wikipedia.org/wiki/Craigievar_Castle)(스코틀랜드 탑집) | **아래는 단순하고 위에서 피어난다** — 까치발 띠 위에 원뿔 지붕 모서리 망루 · 계단 박공이 몰린다 | 7층 L 자 탑집 |
| [피에르퐁 성](https://en.wikipedia.org/wiki/Ch%C3%A2teau_de_Pierrefonds) | 비올레르뒤크의 19세기 복원 — 탑 여덟 · 내민 총안 · 회랑 · 슬레이트 지붕. 14세기 군사 건축 지식으로 바깥을 되살렸고 안은 창작이 많다 | — |
| [노이슈반슈타인 성](https://en.wikipedia.org/wiki/Neuschwanstein_Castle) | 벽돌로 지은 몸에 밝은 석회암을 **겉에만 붙였다** — 「속이 꽉 찬 셸 + 겉켜 돌」과 같은 생각 | — |
| [호엔촐레른 성](https://en.wikipedia.org/wiki/Hohenzollern_Castle) | 19세기 신고딕 — 가는 둥근 탑 여럿이 뭉친 실루엣 | — |
| [토레 델 만자](https://en.wikipedia.org/wiki/Torre_del_Mangia)(시에나) · [아시넬리 탑](https://en.wikipedia.org/wiki/Asinelli_Tower)(볼로냐) | 높이 90 m 안팎의 실제 돌 · 벽돌 탑. 몸이 가늘고 밑 벽이 두껍다. 볼로냐 탑은 두 겹 벽 사이를 돌 · 모르타르로 채웠다(「a sacco」) | 만자 87 m(피뢰침 포함 102) · 벽 약 3 m / 아시넬리 97.2 m · 밑 벽 2 ~ 3 m |
| 호그와트 레거시(링크만) | 영화가 쓴 건물은 [알닉 성](https://commons.wikimedia.org/wiki/Category:Alnwick_Castle) · [더럼 대성당](https://commons.wikimedia.org/wiki/Category:Durham_Cathedral) · 옥스퍼드 크라이스트 처치다. **게임 팀이 이 건물을 참고했다는 공식 출처는 찾지 못했다** — 공식 기사는 스코틀랜드 케언을 키워 던전으로 만든 예만 든다 | [Wizarding World 기사](https://www.wizardingworld.com/news/exploring-the-art-and-making-of-hogwarts-legacy) · [80.lv 인게임 환경](https://80.lv/articles/an-in-engine-look-at-hogwarts-legacy-s-environments) |

사진: 위키미디어 공용 분류 — [굿리치 성](https://commons.wikimedia.org/wiki/Category:Goodrich_Castle) · [크레이기바 성](https://commons.wikimedia.org/wiki/Category:Craigievar_Castle) · [피에르퐁 성](https://commons.wikimedia.org/wiki/Category:Ch%C3%A2teau_de_Pierrefonds) · [노이슈반슈타인](https://commons.wikimedia.org/wiki/Category:Neuschwanstein_Castle) · [호엔촐레른](https://commons.wikimedia.org/wiki/Category:Burg_Hohenzollern) · [토레 델 만자](https://commons.wikimedia.org/wiki/Category:Torre_del_Mangia) · [벨록 등대](https://commons.wikimedia.org/wiki/Category:Bell_Rock_Lighthouse) · [스미턴 탑](https://commons.wikimedia.org/wiki/Category:Smeaton%27s_Tower) · [아일랜드 원형탑](https://commons.wikimedia.org/wiki/Category:Round_towers_in_Ireland) · [내민 총안](https://commons.wikimedia.org/wiki/Category:Machicolations) · [망루](https://commons.wikimedia.org/wiki/Category:Bartizans) · [까치발](https://commons.wikimedia.org/wiki/Category:Corbels) · [마름돌](https://commons.wikimedia.org/wiki/Category:Ashlar). 사진을 이 사이트에 올리는 일은 [Q328](../spec/decisions#미결-질문)로 남겼다(지금은 링크만, 그림은 모두 우리가 그린 도해).

### 4. 게임 아트 제작 방식

| 방식 | 하는 일 | 우리에게 |
|---|---|---|
| **모듈 키트 + 트림 시트** | 벽 · 띠 · 테를 몇 가지 조각으로 나누고, 띠 · 테 무늬는 한 장의 트림 시트(조각 · 칠해 구움)를 여럿이 나눠 쓴다 — 가볍고 통일된다 | 층 띠 · 문지방 · 문설주 · 쐐기돌 · 까치발을 테돌 키트로 |
| **정점 색으로 돌마다 다르게** | 양식화 성 키트(블렌더 지오메트리 노드로 곡선을 따라 성을 짓는 것)는 재질이 정점 색으로 돌마다 밝기 · 이끼 · 때 · 색조를 바꾼다 | 이미 `M_GrimEnv_Master` 가 정점 색 R(돌마다 밝기)을 쓴다 → 물 자국 · 이끼 · 닳음 채널을 더한다 |
| **타일 석재 + 변위** | 높이 맵으로 평평한 벽을 실제로 들어 올린다. 언리얼 나나이트 테셀레이션(5.3 에 실험으로 들어옴, 5.6 문서까지 「실험」 표기 — 5.8 상태는 구현 때 확인). 비용은 변위 크기에 비례하니 높이 맵을 0 ~ 1 로 채워 쓰라는 조언, 굽는 방식(메시에 미리 변위)도 있다. 「벽돌 벽은 낱개 돌 메시 + 노멀이 더 낫다」는 의견도 있다 | 가까이 보는 띠는 돌 메시, 멀리 보는 몸은 변위 재질 — 둘을 섞는다 |
| **낱개 돌 메시** | 가장 깊고 진짜 같지만, 돌이 많을수록 비용 · 틈 · 반복이 늘어난다 | 손 닿는 0 ~ 12 m 와 밑동만 |
| **틈 · 빛 샘 막기** | 이어진 셸(속이 꽉 찬 벽)을 먼저 두고 돌은 그 겉에 얹는다 — 노이슈반슈타인이 벽돌 몸에 석회암을 붙인 것과 같다 | 틈이 「막아야 할 것」이 아니라 **생길 수 없게** |

## (c) 콘셉트 요소를 실제 건축으로 읽기

콘셉트(`tower-exterior`)의 요소마다 실제 건축에서 무엇인지, 우리 탑에 **남김 · 다시 해석 · 뺌** 중 무엇인지.

| # | 콘셉트 요소 | 실제 건축으로 읽으면 | 판정 | 구조적 까닭 · 어떻게 |
|---|---|---|---|---|
| 1 | 가늘고 높은 원통 몸(높이 : 지름 ≈ 4) | 원형탑 · 종탑 · 등대 | **남김** | 랜드마크는 실루엣이 정체성. [제안 A](#d-세계관에-맞게-어레인지한-탑-설계)로 기단 위 몸을 지름 22 m 로 |
| 2 | 아래로 벌어진 밑동 · 왼쪽 비스듬한 큰 지지대 | 밑동 비탈(talus) · 박차(spur) — 굿리치 성 | **다시 해석** | 버팀벽(볼트 추력용)이 아니라 **밑을 두껍게** 하는 것. 비탈 1 : 6 쯤 3 m 높이, 박차 넷(곶 비탈 · 바다 쪽 둘을 크게). 박차는 벽과 같은 켜로 쌓아 몸에 물린다 |
| 3 | 층마다 금빛 띠 | 층 띠(string course) · 물 끊기 | **다시 해석** | 돌 띠로(물 끊기 홈), 놋쇠 상감은 기단 꼭대기 · 까치발 띠 두 곳만 — 금빛은 「마법」 자리에 아낀다 |
| 4 | 층마다 꽃 · 철 난간 발코니 | 돌 까치발 발코니 · 내민 회랑 | **다시 해석** | **쓰는 방 앞만**(4 ~ 6 개). 3켜 까치발이 받치고, 꼬리는 내민 길이보다 길게 벽 속에. 층마다 두르지 않는다 |
| 5 | 둥근 창 · 뾰족 아치 창이 세로 줄로 | 세로로 쌓은 창(위 무게가 창을 비켜 내려간다), 벌어진 안쪽, 쐐기돌 아치 | **남김** | 문설주는 긴 돌 · 짧은 돌이 번갈아 벽에 물리고, 문지방 물 끊기 · 비 막이 테. 테는 벽 두께를 덮지 않는다(안쪽 벌어짐이 보이게) |
| 6 | 꼭대기 난간 회랑 | 내민 총안(machicolation)식 까치발 띠 위의 회랑 | **남김** | 까치발 띠가 회랑을 받친다(실제로 받치는 것이 있는 등간격) |
| 7 | 유리 관측실 | 등대 등실(lantern) | **다시 해석** | 바닷가 곶 위의 높은 탑 = **마법 등대**. 놋쇠 문살 · 유리, 그 위 종 모양 슬레이트 지붕 |
| 8 | 원뿔 지붕 작은 탑 | 망루(bartizan) — 까치발 원뿔로 벽에서 내민 작은 탑 | **다시 해석** | 땅에서 올라오지 않고 위에서 내민다(크레이기바). 하나만 — 실루엣에 비대칭 한 점 |
| 9 | 혼천의 + 마나 빛줄기 | 등대의 빛 — 판타지 몫 | **남김** | 「마탑 = 곶 위 마법 등대」의 빛. 멀리서 보이는 표지(Q238) |
| 10 | 덩굴 한 줄 | 담쟁이 — 그늘 · 습기 쪽 | **남김** | 바다 반대 · 그늘 쪽에 한두 줄. 고르게 흩지 않는다 |
| 11 | 남색 박공 현관 · 둥근 놋쇠 문 · 계단 | 앞 건물(forebuilding) | **남김** | 탑 벽에 물린 지붕 — 박공이 벽에 닿는 자리에 물막이 띠 |
| 12 | 깃발 | — | **남김** | 벽에 붙여(지금 「벽 속 장식 검사」 그대로) |
| — | (우리가 더한 것) 두 층마다 안으로 들어가는 단 + 슬레이트 비탈 갓 | — | **뺌** | 콘셉트에 없고 「케이크」로 읽힌다. 몸은 밑이 살짝 벌어진 매끈한 원통(등대 곡선) |
| — | 큰 버팀벽 넷 · 작은 버팀벽 열여섯 | 볼트 없는 둥근 탑엔 필요 없다 | **뺌** | 2번(비탈 · 박차)으로 |
| — | 단 밑 까치발 64 개씩 · 옥상 처마 받침 64 × 2 | 받치는 것이 없다 | **뺌** | 까치발은 내민 것 밑에만 |
| — | 옥상 테라스 첨탑 여덟 · 버팀벽 꼭대기 첨탑 | — | **뺌** | 실루엣을 어지럽힌다. 망루 하나 · 혼천의로 끝을 모은다 |

## (d) 세계관에 맞게 어레인지한 탑 설계

### 생각

- **「곶 위의 마법 등대」**: 바닷가 곶 위의 높은 돌탑은 실제로는 등대다. 마탑을 「바다와 계곡을 함께 비추는 마법 등대」로 읽으면, 등대처럼 밑이 벌어진 몸 · 맞물린 밑동 · 꼭대기 유리 등실 · 빛(혼천의 · 마나 빛줄기)이 모두 까닭을 갖는다. 멀리서도 보이게(Q238)는 등대의 본래 일이다.
- **아래는 묵직하고 단순, 위에서 피어난다**: 스코틀랜드 탑집처럼 아래(밑동 · 기단)는 큰 돌 · 적은 구멍 · 무거운 색, 위로 갈수록 창이 커지고 발코니 · 까치발 띠 · 망루 · 놋쇠 · 유리가 모인다. 콘셉트도 꼭대기가 가장 화려하다.
- **보는 거리마다 읽히는 것이 다르다**: 300 m 에서는 켜 무늬(0.6 m)가 화면에서 2 px 안팎이라 안 보인다 — 실루엣 · 층 띠 · 창 줄 · 꼭대기 빛이 읽힌다. 50 m 에서는 켜와 테돌이, 5 m 안에서는 돌 모서리 · 줄눈 · 풍화가 읽힌다. 거리마다 맡는 것을 나눈다.

### 실루엣과 높이 — 제안 A「기단 + 가는 몸」

![](/art/tower-architecture/fig-silhouette.svg)

| 부분 | 크기 | 들어가는 것 |
|---|---|---|
| 밑동 비탈 · 박차 | 0 ~ 3 m, 지름 42 → 38 m. 박차 넷(높이 9 ~ 10 m) | 큰 거친 돌(켜 0.8 m) · 맞물린 밑돌 |
| **기단**(지금 1 · 2층) | 지름 38 m · 높이 14 m, 지붕은 난간 두른 **테라스** | 지금 1 · 2층 평면 그대로(대홀 · 대홀 창가 · 주방 · 공부방 · 침실 · 서고 · 수련실 / 2층 방들). 아트리움은 기단 안 |
| **몸** | 지름 22 m(밑 1 ~ 3 m 만 등대 곡선으로 25 m 까지 벌어짐), 14 → 68 m. 층고 5 m 약 10 층 | 3 ~ 6층 방을 다시 배치(가운데 **작은 아트리움 지름 8 m** + 둘레 나선 계단 — 등대 계단 우물). 한 층 약 220 ~ 260 m² |
| 까치발 띠 · 회랑 | 68 ~ 70 m, 지름 26 m 로 내밈 | 바다 · 계곡 전망(지금 관측 발코니) |
| 유리 등실 · 지붕 | 70 ~ 84 m, 지름 14 m | 관측실(꾸밈, Q232) |
| 혼천의 · 빛 | 꼭대기 약 **90 m** + 마나 빛줄기 | 멀리서 보이는 표지 |
| 망루 하나 | 몸 위쪽(58 ~ 76 m)에 까치발 원뿔로 내밈 | 꾸밈(들어가지 않음) |

- **비례**: 기단 위 76 m : 몸 지름 22 m ≈ 3.5, 탑 전체 90 m : 22 m ≈ 4 — 콘셉트 비례. 지금(높이 : 지름 ≈ 2)보다 멀리서 확실히 「높은 탑」이다. 높이 90 m 는 실제 돌탑(시에나 87 m · 볼로냐 97 m)과 같은 급이라 「있을 법한 가장 높은 탑」이다.
- **안과 밖이 맞다**: 넓은 방이 필요한 1 · 2층은 기단에 그대로 두고, 위층(3 ~ 6층 방 합 약 2,250 m²)은 가는 몸에 층을 늘려 넣는다. 방 수 · 크기를 줄일지, 기단을 3층으로 올릴지는 [Q329](../spec/decisions#미결-질문).
- **다른 안**: B — 지름 38 m 그대로 높이만 115 m 쯤(높이 : 지름 3, 빈 윗탑이 길다, 평면 그대로). C — 탑 전체 지름 28 m · 100 m(1 · 2층 방도 줄인다). A 가 콘셉트 실루엣 · 평면 보존 · 일의 양 사이에서 가장 낫다고 본다([Q320](../spec/decisions#미결-질문)).

### 층 구성과 입면

![](/art/tower-architecture/fig-elevation.svg)

- **층 띠**: 몸은 층마다 가는 돌 띠(물 끊기 홈, 내밈 0.25 m), 기단 꼭대기 · 까치발 띠는 굵은 띠 + 놋쇠 상감 한 줄.
- **창**: 층마다 같은 세로 줄(창 위에 창). 기단은 크고 적게(대홀 큰 아치 창 셋은 그대로), 몸은 위로 갈수록 크게. 둥근 창은 계단 · 작은 방 자리에. 모두 **안쪽을 벌린다**.
- **발코니**: 쓰는 방 앞만 — 예: 4층 내 방 · 연금실 · 스승의 서재 · 거실(4 ~ 6 개, Q323). 3켜 까치발 · 돌 바닥 · 철 난간 · 꽃 상자.
- **현관**: 지금 현관(박공 · 둥근 놋쇠 문)을 기단 앞에 그대로 — 지붕이 기단 벽에 닿는 자리에 물막이 띠.

### 돌 쌓기와 재질

| 부분 | 쌓기 | 돌 | 색 · 재질 |
|---|---|---|---|
| 밑동(0 ~ 3 m) · 박차 | 큰 거친 마름돌 2 ~ 3 켜(켜 0.8 m · 길이 1.4 ~ 2.3 m), 맨 위 비탈 갓돌 | 겉면을 거칠게 친 돌(rock-faced), 바다 쪽 밑돌은 서로 맞물린 모양이 보이게 | 회색빛 짙은 돌 · 젖음 띠 · 소금 얼룩 · 이끼 |
| 기단 · 몸 | 켜마다 높이 하나, 위로 갈수록 낮게(0.66 → 0.50 m), 길이는 켜 높이의 1.5 ~ 2.5 배. 세로 줄눈 1/3 이상 엇갈림 | 다듬은 마름돌 — 겉면이 원을 따라 굽고 0.5 ~ 1.5 cm 배부름, 모서리 둥글게 2 ~ 3 cm | 콘셉트의 따뜻한 크림색(Q324). 돌마다 밝기 ±5 ~ 8 %, **덩어리로**(소금 뿌린 듯 흩지 않는다) |
| 테돌(문설주 · 쐐기돌 · 문지방 · 층 띠 · 까치발) | 문설주는 긴 돌 · 짧은 돌 번갈아, 아치는 쐐기돌 부채꼴 + 이맛돌 | 고운 돌, 모서리 선명하지만 둥글게 1 cm | 몸보다 한 단 밝은 크림 |
| 줄눈 | 1 ~ 1.5 cm, 돌 면보다 0.5 ~ 1 cm 들어감 | 모르타르 | 돌보다 조금 밝고 따뜻한 회색 |
| 지붕 | 원뿔 · 종 모양(처마가 살짝 들림) | 남색 슬레이트(지금 재질) | — |
| 마법 | 놋쇠 상감 두 줄 · 등실 문살 · 혼천의 · 유리 | — | 금빛은 여기에만 |

**풍화 · 이끼는 원인이 있는 자리에만** — 물 자국(돌출부 아래), 이끼(위를 보는 면 · 밑동 · 그늘), 젖음 띠(땅에서 0.5 ~ 1 m), 손 닿는 모서리 닳음, 높은 볕 쪽 지의류 점. 지금처럼 모든 돌에 같은 확률로 깨짐을 주지 않는다.

![](/art/tower-architecture/fig-weathering.svg)

## (e) 제작 방식

![](/art/tower-architecture/fig-production.svg)

### 도구 · 공정

블렌더 파이썬 키트(지금 길)는 그대로 쓰되 **벽을 만드는 방식**을 바꾼다. 새 모듈(예: `art/tools/tower_kit/kit_masonry.py`):

1. **셸** — `shell_ring(프로필, 구멍)`: 층마다 바깥 면 · 안 면 · 창 벌어짐 · 문지방까지 **하나의 닫힌 고체**(구멍은 창 · 문뿐). 표면 색은 줄눈 색. 만든 뒤 `bmesh` 로 닫힘(manifold) 검사 — 틈은 구조적으로 생길 수 없다. 뒤 막이(`backing`)는 필요 없어진다.
2. **켜 계획** — `course_plan(z0, z1)`: 켜 높이를 **층 단위로 먼저 정해** 둘레 전체가 같은 켜를 쓴다(위로 갈수록 낮게). 층 띠 · 문지방 · 아치 시작 높이를 켜 줄에 맞춘다.
3. **겉켜 돌(손 닿는 띠 0 ~ 12 m · 밑동 · 박차)** — 돌 하나 = 원통 조각(겉면은 원호, 옆면은 반지름 방향 — 쐐기꼴), 깊이 0.25 m 만(겉켜). 셸 면에서 1 cm 앞으로 나와 줄눈이 들어가 보인다. 겉면은 낮은 주파수 배부름, 모서리는 둥근 깎임 + 가중 노멀(하드 엣지 없음). 깨짐은 평면 자르기 대신 노이즈 낀 커터로 **구역 확률**(밑동 · 모서리 · 바다 쪽 높게).
4. **몸(12 ~ 68 m)** — 같은 겉켜 생성기로 평면 타일(예: 8 m × 4 m, 가로로 이어짐)을 만들어 **높이 · 노멀 · AO · 돌 ID** 를 2K 로 굽는다. 셸에 원통 펼침 UV(U = 둘레 길이 m, V = 높이 m)를 줘 켜가 둘레를 따라 이어지게 하고, 나나이트 테셀레이션(5.8 에서 쓸 만하면) 또는 낮은 진폭 구운 변위 + 노멀로 깊이를 낸다. 스캔 표면(Fab 무료, 이미 허용)은 돌 속 잔결만.
5. **테돌 키트** — 쐐기돌 · 이맛돌 · 문설주(긴 · 짧은) · 문지방 · 층 띠 프로필 · 까치발 3켜 · 비탈 갓돌 · 박차 돌. 몇 종 × 변형 셋을 손질해(사용자가 블렌더에서 다듬을 수 있게) 인스턴스로 되풀어 쓴다.
6. **풍화 마스크** — 블렌더가 정점 색 · 마스크로 구운다: 위를 보는 면, 돌출부 아래 물길, 땅에서 높이, 바다 방향, 모서리 곡률. `M_GrimEnv_Master` 에 물 자국 · 젖음 · 모서리 닳음 손잡이를 더한다(이끼 · AO 색 · 큰 무늬는 이미 있다).
7. **꼭대기 · 현관** — 지금 키트의 혼천의 · 유리 · 슬레이트 · 현관 · 깃발을 살려 새 덩어리에 맞춘다.

| 살림 | 버림 |
|---|---|
| 방 자료(`tower2_plan.ROOMS`) → 창 · 문 · 발코니 자리, 충돌 전용 메시 방식(BUG-013 교훈), 현관 · 깃발 · 혼천의 · 유리 · 슬레이트 · 실내 가구, 마스터 재질과 손잡이, 벽 속 장식 검사, 스캔 재질 | 상자 돌 `ashlar_ring` 의 바깥벽 쓰임, 뒤 막이 띠, 평면 귀퉁이 깨기 `_chip`, 40° 하드 엣지, 통돌 버팀벽 · 작은 버팀벽, 64 개 등간격 받침돌 · 첨탑, 두 층마다 들이는 단 |

### 돌 옆면 텍스처 늘어남 막기 {#uv-stretch}

사용자(2026-12-02, 구현 시작): 「특히 벽돌 측면에 질감이 잔뜩 늘어나서 오류처럼 보이는거 없게 확인하면서 해줘」. 이 절은 그날 더했다 — 앞에는 「돌마다 UV 를 따로 펴 무늬가 돌 경계에서 끊긴다」([(a) 그 밖에](#그-밖에))만 적혀 있었다.

**왜 생기나**: 돌 메시 UV 를 한 방향(겉면)으로만 투영하면, 그 방향과 나란한 옆면 · 윗면 · 깨진 면은 UV 넓이가 0 에 가까워 텍스처가 줄무늬로 늘어난다. 돌마다 UV 를 0 ~ 1 에 꽉 채우면 작은 돌일수록 무늬가 커져 돌마다 밀도도 달라진다.

- **면 방향별 펼침**: 돌 · 테돌 메시의 면을 노멀 방향으로 나눠 방향마다 평면 투영한다(블렌더 큐브 투영 · 각 한도를 낮춘 스마트 UV). 원통 조각 돌은 겉면 = 원통 펼침(U = 둘레 m, V = 높이 m), 옆면(반지름 방향) = 반지름 × 높이, 윗면 · 밑면 = 위에서 본 평면으로 따로 편다.
- **텍셀 밀도 하나**: 셸 · 겉켜 돌 · 테돌을 모두 같은 「m 당 UV 크기」로 편다(값은 구현 때 2K 텍스처 기준으로 하나 정해 키트 상수로 — 예: 512 px/m). 돌마다 UV 를 0 ~ 1 로 늘리지 않는다.
- **월드 정렬은 대신 쓰는 길**: 펼침이 어려운 깨진 면 · 커터 면은 `M_GrimEnv_Master` 돌 슬롯에 월드 정렬(삼면 투영) 스위치를 두어 월드 좌표로 칠한다. 텍스처를 세 번 읽어 비싸므로 손 닿는 띠 · 밑동 돌에만.
- **검사**(아래 「구현 때 검증할 것」 한 줄): 블렌더 스크립트가 면마다 (UV 넓이 ÷ 3D 넓이)를 목표 밀도와 견줘, 0.5 ~ 2 배 밖인 면이 있는 메시를 이름과 함께 실패로 낸다. 언리얼에서는 체커 재질 · 텍스처 밀도 뷰 모드로 돌 옆면 · 창 벌어짐 · 깨진 모서리를 2 m 근접 샷.

### 성능 영향(예상 — 구현 때 잰다)

- **줄어드는 것**: 바깥벽이 층마다 돌 수천 개 → 셸 하나 + 겉켜 띠 하나 + 키트 인스턴스. 위쪽 몸의 나나이트 삼각형이 크게 준다. 재질 슬롯이 줄어 드로 콜도 준다(앞마당 드로 콜이 3판에서 1,990 으로 예산 2,000 에 붙어 있다 — [실내 문서 「성능 (3판)」](./tower-interior#성능-3판)).
- **느는 것**: 나나이트 테셀레이션은 GPU 비용이 변위 크기에 비례한다. 2K 텍스처 한 세트(약 20 MB)가 는다. 탑이 90 m 로 높아져 그림자 · 먼 거리 그리기 범위가 는다.
- **잴 자리**: 지금 `measure.ps1 -TowerOnly` 자리 + 먼 초원(300 m)에서 탑. 예산 GPU 7 ms · 렌더 스레드 10 ms · 비-나나이트 드로 콜 2,000([성능 예산](../systems/performance)).

### 구현 때 검증할 것(QA 초안)

| 무엇을 | 어떻게 | 기대 |
|---|---|---|
| 빛 샘 | 밤(시각 0.0), 실내 조명 켬, 탑 둘레 8 방향 · 창 옆 3 m 근접 샷 | 창 유리 말고는 벽에서 빛이 안 보인다 |
| 셸 닫힘 | 블렌더 스크립트가 층 셸마다 `is_manifold` · 경계 변 = 창 · 문 구멍만 | 통과 로그 |
| 줄눈 · 모서리 | 5 m · 2 m 근접 샷(낮 · 해 질 녘) | V 틈 · 들쭉날쭉한 면 · 칼자국 없음, 줄눈 1 ~ 1.5 cm |
| 비례 · 실루엣 | 300 m 초원 · 바다 · 25 m 남동 고개(01 · 02 · 03 구도), 콘셉트와 나란히(`compare_concept.py`) | 「가는 높은 탑」으로 읽힌다 |
| 점수표 | [아트 톤 점수표](../spec/art-direction#아트-톤-점수표-—-모든-아트-작업의-검수-관문-2026-11-30) 여덟 기준 | ✗ 없음 · ✓ 다섯 이상 |
| 옆면 텍스처 늘어남(12-02 사용자) | 블렌더 텍셀 밀도 검사(면마다 UV 넓이 ÷ 3D 넓이) + 언리얼 체커 재질 · 2 m 근접 샷(돌 옆면 · 창 벌어짐 · 깨진 모서리) — [막는 법](#uv-stretch) | 목표 밀도 0.5 ~ 2 배 밖인 면 0, 줄무늬처럼 늘어난 면 없음 |
| 게임 | PIE · `-game` 시작 방 스폰, 계단 · 발코니 걷기, 충돌 | 지금과 같게 동작 |

## (f) 단계와 대략의 작업량

| 단계 | 하는 일 | 결과 | 작업량(세션 일) |
|---|---|---|---|
| 0 | 사용자 결정 Q320 ~ Q329 | 방향 확정 | — |
| 1 | **시험 벽 조각**: 곡면 벽 8 m × 12 m(밑동 · 창 둘 · 층 띠 · 발코니 하나 · 셸 + 겉켜 + 테돌 + 풍화) → 시험 맵에서 낮 · 밤 · 근접 · 점수표 | 「이 돌이면 된다」를 먼저 확인(Q327) | 1 ~ 2 |
| 2 | (Q320 A 면) **평면 다시**: `tower2_plan` 의 기단 · 몸 · 층 수, 3 ~ 6층 방 다시 배치, 계단 우물, 충돌, 게임 액터 자리, 실내 문서 | 새 덩어리의 평면 · 단면 | 3 ~ 5 |
| 3 | **바깥벽 짓기**: 셸 · 겉켜 · 몸 타일 재질 · 테돌 키트 · 밑동 비탈 · 박차, 버팀벽 · 등간격 받침돌 뺌 | 새 탑 몸 | 2 ~ 3 |
| 4 | **꼭대기**: 까치발 띠 · 회랑 · 유리 등실 · 지붕 · 망루 · 혼천의 · 빛 | 실루엣 완성 | 1 ~ 2 |
| 5 | **풍화 · 덩굴 · 색**: 마스크 · 마스터 재질 손잡이 · 덩굴 · 이끼 · 색 맞춤 | 점수표 통과 시도 | 1 ~ 2 |
| 6 | 성능 측정 · QA · 문서 · 점수표 | main 합치기 | 1 |

합 **약 9 ~ 15 세션 일**. Q320 이 A 면 2 단계를 3 단계보다 먼저 한다 — 지금 덩어리에 새 벽을 입혔다가 덩어리를 바꾸면 일이 두 번이다. B 면 2 단계가 짧아진다(평면 그대로 · 층만 더함).

## (g) 사용자가 정할 것

[결정 · 미결](../spec/decisions#미결-질문)의 **Q320 ~ Q329**. 2026-12-01 「마법탑 새롭게 리디자인」으로 보류했다가, 리디자인 원화 4판 · 구조도(안 1-나 · Q351)가 끝난 뒤 다시 봤다(2026-12-02).

구현이 시작됐다(12-02 사용자 「구조부터」). 표의 「구조를 막나」는 뼈대(셸 · 층 · 계단 · 창 · 기단 · 켜)를 세우기 전에 정해야 하는지다.

| # | 질문 | 처음 제안 | 지금(2026-12-02) | 구조를 막나 |
|---|---|---|---|---|
| Q320 | 탑 덩어리 | **A** 기단 + 가는 몸 | **정해짐** — 리디자인 A 가 이 안이다: 밑동 비탈 0 ~ 3 m · 기단 Ø38 × 14 m · 몸 Ø22, 14 → 68 m | 구조 — 정해짐 |
| Q321 | 높이 | 혼천의 꼭대기 약 90 m | **정해짐** — 회랑 68 ~ 70 · 등실 70 ~ 77 · 혼천의 약 92 m | 구조 — 정해짐 |
| Q322 | 버팀벽 · 받침돌 | 밑동 비탈 + 박차 넷 | **정해짐** — 버팀벽 · 등간격 받침돌 · 첨탑 없음, 밑동 비탈 + 받치는 곳의 까치발만. 박차는 원화에 없어 넣지 않는다 | 구조 — 정해짐(밑동 비탈 · 까치발 자리) |
| Q323 | 발코니 | 쓰는 방 앞만 4 ~ 6 개 | **다시 물음** — 원화 몸엔 발코니가 없고 4판 서재(54 m)에만 작은 발코니. 제안: 서재 하나만 / 대안: 연금실 · 온실 앞에도 | 막지 않음 — 꾸밈 단계에서 다시(셸에 서재 쪽 문 구멍만) |
| Q324 | 돌 · 색 | 크림 마름돌 · 회색 밑동 · 밝은 테돌 · 놋쇠 두 줄 | **정해짐** — 원화 색: 크림 · 꿀색 마름돌(밑동도 같은 계열 큰 돌) · 남색 망루 지붕 · 놋쇠는 고리 · 혼천의 · 창살 | 켜 높이 · 테돌 치수는 구조 — 정해짐 / 색 · 풍화는 꾸밈 |
| Q325 | 제작 방식 | 셸 + 띠 돌 메시 + 위 타일 재질 + 테돌 키트 + 풍화 | **제안대로 확정**(2026-12-02, 사용자 — 둘째 시험 조각 UV 넘은 면 0 · 밤 빛 샘 0) — 같은 방식에 룬 고리 · 혼천의 · 등실 유리를 따로 만든 메시로(Q345 돌 틈 빛 샘 없음) | 정해짐 |
| Q326 | 꼭대기 해석 | 「곶 위의 마법 등대」 | **정해짐** — A 안 꼭대기(회랑 · 유리 등실 · 혼천의 · 빛기둥 · 망루 하나) | 구조 — 정해짐 |
| Q327 | 순서 | 시험 벽 조각 먼저 | **정해짐**(사용자 「구조부터」) — 전 층 뼈대 먼저, 곡면 시험 조각(밑동 · 큰 아치 창 · 층 띠 · 세로 유리창 · 까치발)은 돌 단계의 첫 일. 낮 · 밤 · 근접 · 옆면 UV 검사 · 점수표를 main 과 사용자가 본 뒤 탑 전체에 | 정해짐 |
| Q328 | 실제 건물 사진 | 링크만 | **없어짐** — 탑은 리디자인 원화를 따르니 링크만 | 상관없음 |
| Q329 | (A 면) 위층 방 | 층을 늘려 넣는다 | **정해짐** — 안 1-나 층 배치(우물 둘레 방 고리, [4판 12층](./tower-redesign#v4-final)) | 구조 — 정해짐 |

## 출처

석조 원리

- Historic England, 집주인용 안내(2017) — 마름돌 줄눈은 몇 mm, 품질이 높을수록 줄눈이 가늘다: [Stone conservation](https://historicengland.org.uk/images-books/publications/stone-conservation/stone-marketing-spreads)
- 옛 시공 교본 — 마름돌 줄눈 3/16 ~ 1/2 인치, 1/4 인치가 보기 좋다: [Ashlar Laying Out (chestofbooks)](https://chestofbooks.com/architecture/Construction-Superintendence/204-Ashlar-Laying-Out.html)
- West Oxfordshire 석조 설계 지침 — 켜 높이, 큰 돌은 밑동 · 모서리(quoin)에: [8 design guide stonework (PDF)](https://westoxon.gov.uk/media/b1indaju/8-design-guide-stonework.pdf)
- 속채움 벽: [Rubble masonry (Britannica)](https://www.britannica.com/technology/rubble-masonry) · [Rubble masonry (Wikipedia)](https://en.wikipedia.org/wiki/Rubble_masonry) · [Core-and-veneer (Wikipedia)](https://en.wikipedia.org/wiki/Core-and-veneer) · [Rubble-filled walls 논문 (WIT Press, 1997)](https://witpress.com/Secure/elibrary/papers/STR97/STR97040FU.pdf)
- 맞물린 돌: [Bell Rock Lighthouse and Smeaton's Tower (ICE)](https://www.ice.org.uk/what-is-civil-engineering/what-do-civil-engineers-do/bell-rock-lighthouse-and-smeatons-tower) · [Eddystone Lighthouse (ASCE)](https://ASCE.org/about-civil-engineering/history-and-heritage/historic-landmarks/eddystone-lighthouse) · [Smeaton's beacons (Royal Society)](https://royalsociety.org/blog/2025/10/smeatons-beacons)
- 벌어진 창: [Splayed opening (Wikipedia)](https://en.wikipedia.org/wiki/Splayed_opening) · [Embrasure (Designing Buildings)](https://www.designingbuildings.co.uk/wiki/Embrasure)
- 층 띠 · 물 끊기: [String course (Canterbury Archaeological Trust)](https://www.canterbury-archaeology.org.uk/string-course) · [Hood mould (Designing Buildings)](https://designingbuildings.co.uk/wiki/Drip_mould) · [Belt course (Wikipedia)](https://en.wikipedia.org/wiki/Belt_course)
- 이끼 · 습기: [Control of biological growth on masonry (Historic England)](https://historicengland.org.uk/whats-new/research/back-issues/control-of-biological-growth-on-masonry) · [Managing Biological Growth on Buildings (Building Conservation)](https://www.buildingconservation.com/articles/bio/bio.htm) · [The role of flashing in masonry](https://www.masonrymagazine.com/the-role-of-flashing-in-masonry/)
- 용어: [Ashlar](https://en.wikipedia.org/wiki/Ashlar) · [Quoin](https://en.wikipedia.org/wiki/Quoin) · [Voussoir](https://en.wikipedia.org/wiki/Voussoir) · [Hood mould](https://en.wikipedia.org/wiki/Hood_mould)

탑 구조

- [Talus (fortification)](https://en.wikipedia.org/wiki/Talus_(fortification)) · [Batter (walls)](https://en.wikipedia.org/wiki/Batter_(walls))
- 박차: [Goodrich Castle glossary (English Heritage, PDF)](https://www.english-heritage.org.uk/siteassets/home/visit/places-to-visit/goodrich-castle/school-visits/goodrich-castle-glossary.pdf) · [Goodrich Castle (Herefordshire Through Time)](https://htt.herefordshire.gov.uk/herefordshires-past/the-medieval-period/castles/gazetteer-of-herefordshire-castles/parishes-g/goodrich-castle) · [Spur (architecture)](https://en.wikipedia.org/wiki/Spur_(architecture))
- 버팀벽: [Buttress](https://en.wikipedia.org/wiki/Buttress) · [Flying buttress](https://en.wikipedia.org/wiki/Flying_buttress)
- 까치발: [Brick masonry details — corbels (Brick Industry Association, PDF)](https://www.gobrick.com/media/file/36a-brick-masonry-details-caps-and-copings-corbels-and-racking.pdf) · [Corbel](https://en.wikipedia.org/wiki/Corbel)
- 내민 총안 · 망루: [Machicolation (Pitt 중세 미술 용어집)](https://sites.pitt.edu/~medart/menuglossary/machicolation.htm) · [Machicolation](https://en.wikipedia.org/wiki/Machicolation) · [An Illustrated Glossary of Castle Architecture (World History Encyclopedia)](https://www.worldhistory.org/article/1233/an-illustrated-glossary-of-castle-architecture) · [Bartizan](https://en.wikipedia.org/wiki/Bartizan)

실제 예

- [Irish round tower](https://en.wikipedia.org/wiki/Irish_round_tower) · [The Round Towers of Ireland (sacredsites)](https://sacredsites.com/the-round-towers-of-ireland.html) · [Kilmacduagh (Megalithic Ireland)](https://www.megalithicireland.com/Kilmacduagh%20Round%20Tower,%20Galway.html)
- [Bell Rock Lighthouse (NRS)](https://nrscotland.gov.uk/learning-and-events/for-the-safety-of-all-scotlands-lighthouses/the-bell-rock-lighthouse/) · [Canmore 36215](https://canmore.org.uk/site/36215)
- [Craigievar Castle (Canmore)](https://canmore.org.uk/site/17471) · [Historic Environment Scotland LB9229](https://portal.historicenvironment.scot/designation/LB9229) · [Scottish baronial architecture](https://en.wikipedia.org/wiki/Scottish_baronial_architecture) · [Tower house](https://en.wikipedia.org/wiki/Tower_house)
- [Château de Pierrefonds](https://en.wikipedia.org/wiki/Ch%C3%A2teau_de_Pierrefonds)
- [Neuschwanstein — Building history (공식)](https://www.neuschwanstein.de/englisch/palace/history.htm)
- [Torre del Mangia](https://en.wikipedia.org/wiki/Torre_del_Mangia) · [Visit Tuscany](https://visittuscany.com/en/attractions/mangia-tower) · [Towers of Bologna](https://en.wikipedia.org/wiki/Towers_of_Bologna)
- 호그와트 레거시: [Exploring the art and making of Hogwarts Legacy (Wizarding World)](https://www.wizardingworld.com/news/exploring-the-art-and-making-of-hogwarts-legacy) · [An in-engine look at Hogwarts Legacy's environments (80.lv)](https://80.lv/articles/an-in-engine-look-at-hogwarts-legacy-s-environments) — 스크린샷은 올리지 않는다

게임 아트 제작

- [Stylized Castle Kit and Generator (Superhive)](https://superhivemarket.com/products/stylized-castle-kit-and-generator) — 지오메트리 노드 · 정점 색(돌마다 밝기 · 이끼 · 때)
- 트림 시트 키트 예: [Fab 목록](https://www.fab.com/listings/31828daa-c4ac-4823-a2af-9d20f66bf68e) · [Making assets (Project Chengyu devlog)](https://mages-institute-xr.itch.io/project-chengyu/devlog/950291/making-assets-pt1)
- 나나이트 · 변위: [Nanite Virtualized Geometry (Epic 문서)](https://dev.epicgames.com/documentation/en-us/unreal-engine/nanite-virtualized-geometry-in-unreal-engine) · [Nanite Tessellation & Displacement 5.4 튜토리얼](https://forums.unrealengine.com/t/community-tutorial-nanite-tessellation-displacement-ue-5-4-step-by-step-tutorial-any-asset-not-just-landscapes/1771594) · [Nanite Displacement for Environment Modular Workflow](https://forums.unrealengine.com/t/community-tutorial-nanite-displacement-for-environment-modular-workflow/2698803) · [What are the alternatives to the Nanite Displacement?](https://forums.unrealengine.com/t/what-are-the-alternatives-to-the-nanite-displacement/2521134)
- 케나: [The magic of creating Kena (Unreal Engine)](https://www.unrealengine.com/developer-interviews/the-magic-of-creating-kena-bridge-of-spirits) · [Visual identity development of Kena (80.lv)](https://80.lv/articles/visual-identity-development-of-kena-bridge-of-spirits)

도해는 모두 `docs/public/art/tower-architecture/make_figures.py` 가 그린다(`python docs/public/art/tower-architecture/make_figures.py` — 진단 모음 `diag-board.jpg` 는 마법탑 워크트리의 스샷 폴더가 있을 때만).
