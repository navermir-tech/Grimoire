# 마법 이펙트 한눈에

> 상태: **볼트 전체 다듬음**(2026-12-02 ~ 03, 사용자 「298 볼트 전체」 · 「어두운 곳의 자동 노출도 같이봐.」 — [Q298](../spec/decisions#q298) 답). 다듬은 뒤는 바로 아래 「볼트 다듬기 전 · 후」, 어두운 곳의 자동 노출은 [환경 「바탕 노출 · 밤 국소 노출 · 모닥불 불빛」](./environment). 그 아래 「한 장으로」 부터는 다듬기 전에 찍은 그대로다.

2026-12-02, 사용자 「298 이펙트 보여줘봐. 지금까지 구현된 마법 이펙트 다 보여줘.」([Q298](../spec/decisions#q298) — 바람 · 빛 볼트 덧그림이 비슷하다). 이펙트를 **고치지 않고 있는 그대로** 모두 같은 구도로 찍었다. 고칠 점은 아래 「본 것」에 적기만 했다. 설계는 [투사체 · 시전 감각](./spell-feel) · [마법 이펙트 자체 제작](./magic-fx-authoring) · [마법](./magic#연출-큐-gameplaycue), 확인은 [QA — 이펙트](../qa/fx)(QA-FX-015 ~ 018).

## 볼트 다듬기 전 · 후 (Q298 답, 2026-12-02 ~ 03)

볼트 여덟을 [속성 볼트 틀](./magic-fx-authoring#속성-볼트-틀-q298-「볼트-전체」-2026-12-02-~-03)로 다시 만들었다. 같은 촬영 스크립트로 고치기 전(「전」)과 뒤(「후」)를 찍었다. 확인 [QA-FX-019 ~ 025](../qa/fx).

**게임 카메라**(L_OpenBeta 를 `-game` 으로만 — 저장 안 함, 플레이어 뒤, 7 m 앞에서 터짐, 칸 = 시전 · 날아감 둘 · 맞음 · 남는 것):

![게임 카메라 — 불 · 바람](/fx-showcase/q298-fix/gamecam.jpg)

![게임 카메라 — 기본 공격 · 무속성 · 물](/fx-showcase/q298-fix/gamecam-batch1.jpg)

![게임 카메라 — 땅 · 어둠 · 빛](/fx-showcase/q298-fix/gamecam-batch2.jpg)

**흑백**(색을 가려도 꼴로 갈리나 — 처음 목표): 고치기 전 여덟은 같은 흰 바늘이었다. 뒤는 머리 꼴로 갈린다 — 기본 꽃잎 덩이 · 무속성 십자 고리 · 불 불꽃 혜성 · 땅 쐐기 돌 · 어둠 검은 알 + 연기 · 물 고리 낀 구슬 · 바람 줄 다발 · 빛 십자 별. 모두에 흰 심 꼬리를 얹어(낮 밝기 대비) 몸통 줄은 서로 비슷하다.

![볼트 여덟 — 흑백, 전 · 후](/fx-showcase/q298-fix/elements-gray.jpg)

![볼트 여덟 — 색, 전 · 후](/fx-showcase/q298-fix/elements.jpg)

**서클 사다리**(같은 속성 1 · 3 · 5 서클 — `Grim.FX.Bolt <정의>#<서클>`): 머리 55 → 90 → 135 cm, 터짐 반지름 80 → 125 → 180 cm.

![서클 사다리 — 불 · 물 · 빛](/fx-showcase/q298-fix/ladder.jpg)

**낮에 읽히나**(1080p 게임 카메라, 빈 판과의 차이 — 표 전체와 잡음은 `docs/public/fx-showcase/q298-fix/daytest.md`): 낮 10 m 세 배경(흙길 · 풀밭 · 하늘)에서 날아감 · 터짐의 지름 · 밝기 차를 고치기 전과 견준다. 1 서클 터짐은 보이는 지름 108 ~ 294 px 로 정한 지름(132 px)의 70 %(92 px)를 넘는다. 고치기 전보다 작은 칸(▼)이 48 칸 중 26 칸이지만, 같은 장면을 두 번 재면 날아감 지름 ±30 % · ΔL ±20 이 흔들려 대부분은 잡음과 가르지 못한다. 잡음보다 큰 것: 바람 밝기 대비(굴절 · 청록 — 알고 받음), 기본 공격 흙길, 물 · 빛 풀밭 날아감 지름. 남은 약한 칸은 넷 다 이펙트 퀄업 단계로 미뤘다([Q445](../spec/decisions#q445), 12-09 보류).

![낮에 읽히나 — 10 m](/fx-showcase/q298-fix/daytest.jpg)

**단계 · GIF**(스튜디오 옆, 밝은 방 · 어두운 방 × 전 · 후): `stages-<장면>.jpg` · `gif-<장면>-bright.gif` — [기본](/fx-showcase/q298-fix/stages-basic.jpg) · [무속성](/fx-showcase/q298-fix/stages-pactum.jpg) · [불](/fx-showcase/q298-fix/stages-ember.jpg) · [땅](/fx-showcase/q298-fix/stages-pactum_terra.jpg) · [어둠](/fx-showcase/q298-fix/stages-pactum_umbra.jpg) · [물](/fx-showcase/q298-fix/stages-pactum_aqua.jpg) · [바람](/fx-showcase/q298-fix/stages-pactum_ventus.jpg) · [빛](/fx-showcase/q298-fix/stages-light.jpg).

**8 명 연타**(여덟 속성을 0.3 초마다 6 초, 캐시가 데워진 실행): GPU 시간은 쏘기 전과 같다(밝은 방 3.62 → 3.60 · 어두운 방 3.37 → 3.32 ms — 전 3.91 → 4.17 · 4.08 → 4.18), 게임 스레드 +0.8 ms(전 +1.4 · +0.5). 끊김이 한 번(55 · 57 ms — 전 0)이다. 굴절 · 반투명이 늘었지만 오프스크린 1280 × 720 에서 GPU 차는 측정 잡음 안.

![8 명 연타 — 화면 · 셰이더 복잡도](/fx-showcase/q298-fix/volley.jpg)

## 한 장으로

칸마다 이름 · 속성 · 서클과 상태 띠(완성 · 임시 · 같은 이펙트 · 없음 · 자리만). 그림 아래 「본 것」 줄은 찍으면서 본 것이다.

![전체 — 밝은 방](/fx-showcase/board-all-bright.jpg)

![전체 — 어두운 방](/fx-showcase/board-all-dark.jpg)

## Q298 — 바람 볼트 · 빛 볼트(+ 물 볼트)

같은 카메라 · 같은 거리 · 같은 순간(느린 시간 1/50, 한 장 = 게임 0.005 초). 바람 볼트는 「파크툼 벤투스」, 빛 볼트는 빛 마법이 아직 없어 파크툼 정의를 복사해 속성만 빛으로 바꾼 것(`Grim.FX.Bolt DA_Spell_Pactum@Element.Light`)이다.

![Q298 — 바람 · 빛 · 물 볼트, 밝은 방 · 어두운 방](/fx-showcase/q298-wind-light.jpg)

![Q298 GIF — 위 바람 · 아래 빛, 왼쪽 밝은 방 · 오른쪽 어두운 방](/fx-showcase/q298-wind-light.gif)

- **밝은 방**: 바람은 민트빛 몸통에 비스듬한 긴 줄이 엇갈려 붙고, 빛은 금빛 몸통에 짧은 바늘 + 흩어지는 불티가 붙는다. 색과 줄의 길이 · 결이 조금 다르지만 둘 다 「가는 흰 줄 다발」이라 한눈에는 색으로 갈린다.
- **어두운 방**: 자동 노출이 올라가 둘 다 흰빛으로 바래 거의 같아 보인다(빛이 조금 더 노랗다). 터짐도 둘 다 흰 별 덩이.
- **물 볼트**: 몸통 위에 작은 물방울 구슬이 줄지어 붙는다. 밝은 방에서는 구슬이 작고 옅어 몸통만 보이기 쉽다(Q298 의 「밝은 방에서 물방울 꼬리도 옅다」 그대로).

## 볼트 속성 견줌

여덟 볼트를 같은 카메라 · 같은 느린 시간으로, 볼트 머리가 길의 3분의 2쯤인 장을 한 칸씩.

![볼트 속성 견줌 — 밝은 방 · 어두운 방](/fx-showcase/board-bolt-elements.jpg)

## 목록

「연출 묶음」은 `Content/Grimoire/MagicFX/VisualSets/` 의 `VS_*`(만드는 스크립트 `Scripts/MagicFX/make_magicfx_assets.py`). 정의에 묶음이 없으면 속성으로 고른다(`Config/DefaultGame.ini` 의 `DefaultBoltVisualSets` — 볼트 먼저). 단계 칸: 섬광 = 시전 순간 완드 끝(`NS_Bolt_Cast`), 몸통 = 날아가는 것, 맞음 = 터짐, 남는 것 = 데칼 · 꺼져 가는 고리.

| 이름 | 식별자 | 속성 | 서클 | 종류 | 연출 묶음 · 에셋 | 섬광 · 몸통 · 맞음 · 남는 것 | 상태 | 그림 |
|---|---|---|---|---|---|---|---|---|
| 기본 공격 | `DA_Spell_BasicAttack` | 무 | 1 | 볼트 | `VS_BasicAttack` — `NS_Bolt_Cast` · `NS_Bolt_Trail` · `NS_Bolt_Impact` | 있음 · 있음 · 흰 별 덩이 + 고리 · 고리 | 완성 | [보드](/fx-showcase/basic.jpg) · [GIF](/fx-showcase/basic.gif) |
| 기본 공격 4연타 강타 | 같음(넷째 발) | 무 | 1 | 볼트 ×1.6 | 같음 | 큰 흰 터짐 · 굵은 고리 | 완성 | [보드](/fx-showcase/cast_heavy.jpg) · [GIF](/fx-showcase/cast_heavy.gif) |
| 플라미스 | `DA_Spell_Ember` | 불 | 1 | 볼트 | `VS_Ember` — 같은 `NS_Bolt_*` + 그을음 데칼 | 주황 불티 · 주황 바늘 · 주황 고리 · 그을음 | 완성 | [보드](/fx-showcase/ember.jpg) · [GIF](/fx-showcase/ember.gif) |
| 이그니스 | `DA_Spell_Fireball` | 불 | 2 | 볼트 | 없음 → `VS_Ember` | **플라미스와 같은 이펙트**(크기도 같음) | 같은 이펙트 | 플라미스 그림 |
| 파크툼 이그니스 | `DA_Spell_Pactum_Ignis` | 불 | 2 | 볼트(계약) | 없음 → `VS_Ember` | **플라미스와 같은 이펙트** | 같은 이펙트 | 플라미스 그림 |
| 파크툼 | `DA_Spell_Pactum` | 무 | 1 | 볼트(계약) | 없음 → `VS_Arcane` | 옅은 금빛 · 금빛 고리 | 완성 | [보드](/fx-showcase/pactum.jpg) · [GIF](/fx-showcase/pactum.gif) |
| 레스티투오 | `DA_Spell_Repair` | 무 | 2 | 볼트(수리) | 없음 → `VS_Arcane` | **파크툼과 같은 이펙트** | 같은 이펙트 | 파크툼 그림 |
| 파크툼 아쿠아 | `DA_Spell_Pactum_Aqua` | 물 | 2 | 볼트(계약) | 없음 → `VS_Water`(덧그림 `NS_Bolt_Droplet`) | 파랑 · 물방울 구슬 · 파랑 고리 | 완성 | [보드](/fx-showcase/pactum_aqua.jpg) · [GIF](/fx-showcase/pactum_aqua.gif) |
| 파크툼 벤투스 | `DA_Spell_Pactum_Ventus` | 바람 | 1 | 볼트(계약) | 없음 → `VS_Wind`(`NS_Bolt_Haze`) | 민트 · 비스듬한 긴 줄 · 민트 고리 | 완성 | [보드](/fx-showcase/pactum_ventus.jpg) · [GIF](/fx-showcase/pactum_ventus.gif) |
| 파크툼 테라 | `DA_Spell_Pactum_Terra` | 땅 | 2 | 볼트(계약) | 없음 → `VS_Earth`(`NS_Bolt_Dust`) + 흙 데칼 | 흙빛 · 짧은 알갱이 · 흙빛 고리 | 완성 | [보드](/fx-showcase/pactum_terra.jpg) · [GIF](/fx-showcase/pactum_terra.gif) |
| 파크툼 움브라 | `DA_Spell_Pactum_Umbra` | 어둠(그림자) | 3 | 볼트(계약) | 없음 → `VS_Dark`(`NS_Bolt_Smoke`) | 보라 · 지그재그 연기 가닥 · 보라 고리 | 완성 | [보드](/fx-showcase/pactum_umbra.jpg) · [GIF](/fx-showcase/pactum_umbra.gif) |
| 빛 볼트(마법 없음) | `VS_Light` | 빛 | — | 볼트 묶음만 | `VS_Light`(`NS_Bolt_Needle`) | 금빛 · 짧은 바늘 + 불티 · 금빛 고리 | 완성(쓰는 마법 없음) | [보드](/fx-showcase/light.jpg) · [GIF](/fx-showcase/light.gif) |
| 라피스 | `DA_Spell_Lapis` | 땅 | 1 | 포물선(Lob) | `VS_Earth`(`NS_BoltEl_Earth_*` · 흙 데칼) | 땅 볼트와 같은 쐐기 돌이 호를 그리며 날아 흙 고리 · 흙 자국 | 땅 볼트 묶음 그대로(M6 갈래 C) — 흙빛 돌 · 흰 꼬리, 포물선은 4 m 에서 얕다 | [보드](/qa/magic-lane-c-colors.jpg) |
| 풀멘 | `DA_Spell_Fulmen` | 빛 | 3 | 광선(Beam) | `VS_Fulmen` — 빛 섬광 · 빛 터짐 + `LaunchStreak` = `NS_Beam_Fulmen`(흰 심 · 금빛 겉 · 꺾인 가지 · 끝 번쩍임) | 완드 끝 → 맞은 곳까지 번개 한 줄(0.04 초 안팎에 긋고 0.2 초에 깜빡이며 사라짐), 튄 번개도 앞 대상 → 다음 대상으로 같은 줄 | 새로 만듦(M6 갈래 C) — 꺾인 가지가 이 거리에서 안 보여 창처럼 읽힘(사용자 판단) | [보드](/qa/magic-lane-c-colors.jpg) |
| 마쿨라 · 저주 표지 | `DA_Spell_Macula` · `GameplayCue.Magic.Curse` · `GC_Magic_Curse` | 어둠 | 3 | 볼트 + 걸린 동안 | `VS_Dark`(보라 볼트) + `NS_Curse_Mark`(설정 `CurseMarkFX` · `CurseMarkColor` 보라) | 보라 볼트 · 맞은 대상 발치에 10 초 동안 도는 보랏빛 가닥 · 티끌 · 옅은 고리 — 빨강 없음(적 공격 경고와 헷갈리지 않게) | 새로 만듦(M6 갈래 C) — 표지가 흰빛에 가깝고 밝은 방에서 옅음(사용자 판단) | [보드](/qa/magic-lane-c-colors.jpg) · [표지 확대](/qa/magic-lane-c-curse.jpg) |
| 아쿠엘 | `DA_Spell_WaterJet` | 물 | 1 | 줄기(누름) | `VS_WaterJet` — `NS_Stream_Trail` · `NS_Stream_Impact` + 물 데칼 | 섬광 · 포물선 빛줄기 · 물보라 고리 | 완성 | [보드](/fx-showcase/waterjet.jpg) · [GIF](/fx-showcase/waterjet.gif) |
| 벤투스 | `DA_Spell_Breeze` | 바람 | 1 | 원뿔 | `VS_Breeze` — `NS_Cone_Trail` · `NS_Cone_Impact` | 섬광 · 깃털 빛줄기 부채꼴 · 고리 | 완성 | 옆 [보드](/fx-showcase/breeze.jpg) · [GIF](/fx-showcase/breeze.gif), 위 [보드](/fx-showcase/breeze_top.jpg) · [GIF](/fx-showcase/breeze_top.gif) |
| 발사 빛줄기 | `NS_Bolt_Launch` | (볼트 색) | — | 볼트 둘레 | 볼트 묶음의 `LaunchStreak` | 원격 지연으로 앞당긴 볼트에만(혼자 · 호스트는 없음, Q110) | 완성 | [보드](/fx-showcase/launch.jpg) · [GIF](/fx-showcase/launch.gif) |
| 시전 순간 — 완드 섬광 · 책장 · 문양 | Cast 큐 · `AGrimGrimoireBook` | (마법 색) | — | 시전 둘레 | `NS_Bolt_Cast` · 책장 넘김 · 문양 | 왼손 책이 속성색으로 빛나며 넘어가고 완드 끝 섬광 — 문양 무늬는 이 거리에서 알아보기 어렵다 | 완성 | [보드](/fx-showcase/cast_book.jpg) · [GIF](/fx-showcase/cast_book.gif) · 실제 시전 옆 [보드](/fx-showcase/cast_ember.jpg) |
| 적중 데칼 | 묶음의 `ImpactDecal` | 불 · 물 · 땅 | — | 남는 것 | `M_GrimFX_Decal` | 아래 「본 것」 | 완성 | [플라미스](/fx-showcase/decal_ember.jpg) · [테라](/fx-showcase/cast_terra.jpg) · [아쿠아](/fx-showcase/cast_aqua.jpg) |
| 마법 실패 | `GameplayCue.Magic.Fizzle` · `GC_Magic_Fizzle` | — | — | 실패 알림 | 엔진 기본 `DirectionalBurstLightweight` 회색(`FizzleFX`) | 완드 끝에 작은 회색 불티 | **임시** | [보드](/fx-showcase/fizzle.jpg) · [GIF](/fx-showcase/fizzle.gif) |
| 양초 · 모닥불 불꽃 | `State.Burning` | 불 | — | 상태 표시 | `AGrimElementalObject` 의 판 한 장 + `M_Grim_Flame`(12-03, 보드는 그 전 그림) + 포인트 라이트(세기 1~3) | 불꽃이 커진다 | 완성 | [보드](/fx-showcase/state.jpg) |
| 양초 · 모닥불 젖음 | `State.Wet` | 물 | — | 상태 표시 | 몸 색을 `WetColor` 쪽으로 | 몸이 조금 어두워짐 | **임시** | [보드](/fx-showcase/state.jpg) |
| 생물 · 플레이어 불붙음 | `State.Burning` | 불 | — | 상태 | — | 겉모습 없음(초당 피해 · 도망만) | **없음** | 찍을 것 없음 |
| 생물 · 플레이어 젖음 | `State.Wet` | 물 | — | 상태 | — | 겉모습 없음 | **없음** | 찍을 것 없음 |
| 감전 | `Status.Shocked`(풀멘이 젖은 대상에) | 빛 | — | 상태 | — | 0.5 초라 몸 겉모습은 없다 — 번개 줄 · 튄 번개 줄로 보인다 | **없음**(몸) | 풀멘 그림 |
| 파크툼 글라키에스 · 플로라 · 상투스 · 룩스 · 말레디카 | `Content/Grimoire/Data/PactumSpells.csv` 의 `bImplemented=False` | 얼음 · 풀 · 신성 · 빛 · 흑마법 | 3 · 2 · 4 · 3 · 4 | 볼트(계약) | — | 정의 에셋이 없다 | **자리만** | 찍을 것 없음 |

애매해서 표 밖에 둔 것(마법 이펙트가 아니라 생물 행동 · 표정 · 꾸밈이라 이번에 다시 찍지 않았다):

| 무엇 | 왜 표 밖 | 지금 그림 |
|---|---|---|
| 생물 소리 고리 — 세이렌 노래 · 맨드레이크 비명(`AGrimCreatureSoundRing`) | 생물 행동 연출(점 고리) | [세이렌 노래](/qa/behavior-siren-song.jpg)(2026-12-01) |
| 젬냥 결정 빛(기분 색) | 표정 재질 | [결정 빛 보드](/qa/gemew-crystal-board.jpg)(2026-12-02) |
| 반응 꾸밈 — 바람솜꽃 · 목마른 들꽃 · 낮 나비(`Content/Grimoire/Data/ReactiveProps.csv`) | 마법에 반응하는 꾸밈 | [초원 꾸밈](./meadow-dressing) |
| 시험 이펙트 `NS_GrimEmber_*` · `NS_GrimBasic_*` | 마법에 연결 안 됨(게임에서 안 나옴) | [자체 제작 — 결과 먼저](./magic-fx-authoring#결과-먼저) |
| 날씨 번개 · 비 | 날씨(마법 아님) | — |

## 장면별 보드 · GIF

보드는 장면마다 밝은 방 · 어두운 방 두 블록, 블록마다 2 × 2(시전 · 날아감 · 맞음 · 남는 것). GIF 는 왼쪽 밝은 방 · 오른쪽 어두운 방을 나란히(하나에 3 MB 아래). 볼트 보드만 여기 싣고 나머지는 위 표의 링크로.

| | |
|---|---|
| ![기본 공격](/fx-showcase/basic.jpg) | ![플라미스](/fx-showcase/ember.jpg) |
| ![파크툼](/fx-showcase/pactum.jpg) | ![파크툼 아쿠아](/fx-showcase/pactum_aqua.jpg) |
| ![파크툼 벤투스](/fx-showcase/pactum_ventus.jpg) | ![파크툼 테라](/fx-showcase/pactum_terra.jpg) |
| ![파크툼 움브라](/fx-showcase/pactum_umbra.jpg) | ![빛 볼트](/fx-showcase/light.jpg) |
| ![아쿠엘](/fx-showcase/waterjet.jpg) | ![벤투스](/fx-showcase/breeze.jpg) |

![플라미스 GIF — 왼쪽 밝은 방 · 오른쪽 어두운 방](/fx-showcase/ember.gif)

![아쿠엘 GIF](/fx-showcase/waterjet.gif)

![벤투스 위에서 GIF](/fx-showcase/breeze_top.gif)

![시전 순간 GIF — 완드 · 책장 · 문양](/fx-showcase/cast_book.gif)

## 본 것 (고치지 않음)

- **속성 색이 잘 안 읽힌다.** 밝은 방에서는 볼트 몸통이 모두 흰빛에 가깝다. 속성 색은 꼬리 덧그림과 터짐 고리에서만 조금 보이고, 물(파랑) · 불(주황)이 그나마 갈린다. 무속성 · 땅 · 빛은 모두 옅은 금빛이라 서로 비슷하다.
- **어두운 방에서는 더 바랜다.** 방 빛을 끄면 자동 노출이 올라가 화면이 푸른 회색으로 밝아지고, 볼트 · 터짐이 하얗게 날아간다. 속성 색이 밝은 방보다 덜 읽힌다. 불 볼트를 실제로 쏘면 그 빛이 방 전체를 분홍빛으로 물들인다.
- **비슷해 보이는 것.** 바람 ↔ 빛(Q298 — 위 견줌). 터짐은 모든 볼트가 같은 「별 섬광 + 고리」에 색만 다르다. 이그니스 · 파크툼 이그니스 = 플라미스, 레스티투오 = 파크툼은 같은 묶음이라 화면으로 구별되지 않는다(2서클 이그니스도 1서클 플라미스와 같은 묶음 크기 — 판정 반지름만 25 대 10 으로 다르다).
- **임시인 것.** 마법 실패는 엔진 기본 회색 불티라 작고, 실패인지 알아보기 어렵다. 젖음은 몸 색이 조금 어두워질 뿐이다.
- **작아서 안 보이는 것.** 적중 데칼은 플라미스 그을음이 표적 옆에 옅게 남을 뿐이고, 땅 · 물 자국은 흰 표적에서 보이지 않는다. 책의 문양 무늬는 가까운 카메라에서도 빛 덩이로만 보인다.
- **깨져 보이는 것.** 어두운 방에서 양초 · 모닥불이 꺼지면 자동 노출이 따라오는 몇 초 동안 화면이 새까맣다(상태 보드 어두운 방 넷째 칸).
- **이펙트가 아예 없는 것.** 생물 · 플레이어의 불붙음 · 젖음 겉모습, 감전의 몸 겉모습(상태는 M6 에 생겼다 — 0.5 초), 파크툼 다섯(자리만). 빛 볼트 묶음 `VS_Light` 는 여전히 쓰는 마법이 없다(풀멘은 `VS_Fulmen`).

## M6 갈래 C — 라피스 · 풀멘 · 마쿨라 {#m6-lane-c}

> 마법 값 · 동작은 [마법 시스템 — 라피스 · 풀멘 · 마쿨라](./magic#lane-c-spells). QA [QA-MAG-078](../qa/magic).

- **라피스** — 새 이펙트 없이 땅 볼트 묶음 `VS_Earth` 를 쓴다(쐐기 돌 · 흙 고리 · 흙 데칼). 다른 것은 날아가는 길만(포물선).
- **풀멘** — `VS_Fulmen`(`make_magicfx_assets.py` 의 `lane_c` 걸음): 빛 볼트 묶음의 섬광 · 터짐에 발사 빛줄기 `LaunchStreak` = `NS_Beam_Fulmen`(명세 `art/fx/specs/spell/beam_fulmen.json`). Beam 은 투사체가 없어 Impact 큐가 완드 끝(큐 효과 맥락의 Origin)부터 맞은 곳까지 줄을 긋는다 — 긋는 시간 = 길이 ÷ `BeamDrawSpeed`(아래로 `BeamMinDrawTime`), 0.2 초에 깜빡이며 사라짐. 튄 번개는 앞 대상 → 다음 대상으로 같은 줄. 색은 빛 속성색(금빛) + 흰 심.
  - **함정 — 시전 동작은 Flick**: 시전 동작을 비워 두면(AUTO) Beam 은 `Sweep` 이 되고, Sweep 시전은 묶음의 `Trail` 을 완드 끝에 붙여 `OneShotStopSeconds` 뒤 끈다. 묶음 모두 이 값이 0 이라 꺼지지 않아, 빛 볼트의 반복 `Trail` 이 쏜 뒤에도 완드 끝에 금빛 번쩍임으로 남았다(12-07 화면). `VS_Fulmen` 은 `cast_motion` = Flick, `Trail` · `TrailAccent` 없음으로 만든다. 다른 Beam · Cone 마법이 반복 `Trail` 을 쓰면 같은 일이 난다.
- **마쿨라 · 저주 표지** — 볼트는 어둠 볼트 묶음 `VS_Dark`. 걸린 동안 `GC_Magic_Curse`(`UGrimCueNotify_Curse`)가 대상 몸에 `NS_Curse_Mark`(명세 `art/fx/specs/spell/curse_mark.json`)를 붙인다 — 발치에서 도는 보랏빛 가닥 · 위로 뜨는 티끌 · 옅게 퍼지는 고리, 크기는 몸 크기, 색은 설정 `CurseMarkColor`(보라). 저주가 풀리면 끈다.
- 약한 칸(저주 표지 · 풀멘 가지 · 라피스 포물선)은 퀄업 단계로 미뤘다([Q448](../spec/decisions#q448), 12-09 보류).
  - 표지는 어빌리티 시스템이 있는 대상에만 걸린다 — 시험 표적 `GrimTrialTarget` 에는 안 보인다. 장면 `cast_macula_creature` 가 재칼로프를 2 m 앞 바닥에 세워(`Grim.Magic.Bring` — 소환은 하늘에서 바닥을 찾아 이 방에서는 지붕 위 Z 554 에 놓였다, 그 뒤 `Grim.Taming.Hold`) 맞힌다. `Grim.Magic.Cast … Creature` 는 컨트롤러를 건너뛴다(전에는 서버에서 `GrimCreatureAIController` 를 겨눠 볼트가 소환 자리로 날아갔다, 12-07).
- **빨강을 쓰지 않는다** — 적의 공격 경고(빨강)와 헷갈리지 않게 세 마법 모두 속성색만 쓴다.
- 찍기: 장면 `cast_lapis` · `cast_fulmen` · `cast_macula` · `cast_macula_creature`(기본 목록 밖 — `--only cast_ember,cast_lapis,cast_fulmen,cast_macula_creature` 로 불씨 옆에서), 밝은 방 · 어두운 방. 12-07 결과 [QA-MAG-078](../qa/magic).

## 찍는 법 (다시 돌리기)

- 맵 `Content/Grimoire/Maps/L_FXShowcase` — `Scripts/MagicFX/build_fx_showcase_map.py` 가 엔진 기본 도형으로 만든다(`python Scripts/MagicFX/fx_showcase.py buildmap`). L_Tower 수련실과 같은 거리 · 재질: 표적 `GrimTrialTarget`(300, 0, 120), 시전자 4 m 앞, 지붕까지 닫힌 방, 방 빛은 천장 스포트라이트 셋. 서쪽 끝에 양초 · 모닥불 받침. `L_OpenBeta` · `L_Tower` 는 쓰지 않는다.
- 찍기 `python Scripts/MagicFX/fx_showcase.py capture --light bright|dark [--only 장면,…]` — 장면 목록 `SCENES` 가 시간표(`Saved/FXShowcase/<방>/cmds.txt`)가 되고, 게임 창(`-RenderOffscreen`)이 `exec` 로 읽어 `HighResShot … filename=` 으로 장면 폴더에 찍는다. 어두운 방 = `ShowFlag.SpotLights 0`(양초 · 모닥불 · 마법 빛은 남는다).
  - 볼트: `Grim.FX.Bolt`(연출만, 1.9 m 에서 터짐) — slomo 0.02 로 16 장, 0.1 로 16 장. 줄기 · 원뿔: `Grim.FX.Spawn`(실제 시전은 고정 카메라에서 조준이 카메라 쪽으로 간다 — [QA-FX-008](../qa/fx)). 시전 순간 · 데칼 · 강타 · 실패: 실제 시전 `Grim.Magic.Cast`(2서클 마법은 `Grim.Magic.CircleUp 1` 뒤 스킬북으로 배움). 상태: `Grim.Interaction.Stimulus`.
  - 카메라: 옆(+Y 벽 쪽에서 −Y), 위(원뿔), 시전자 앞 왼쪽(책장), 표적 앞(데칼), 상태 받침.
- 보드 · GIF `python Scripts/MagicFX/fx_showcase.py make` → `docs/public/fx-showcase/`. 장 고르기는 `Scripts/MagicFX/fx_showcase_picks.json`(밑그림 `make --only contact`), 「본 것」 줄도 그 파일의 `notes`.
- 언리얼은 동시에 둘까지라 `Scripts/MagicFX/run_when_free.ps1 -Run "<명령>"` 으로 자리가 날 때 띄운다. 한 번 찍기는 약 5 분(장면 20, 640 장 안팎).

### 함정

- `exec <파일>` 은 경로 앞에 `../../Binaries/` 를 붙인다 — 절대 경로가 안 먹어 엔진 `Engine/Binaries` 기준 상대 경로로 준다(`fx_showcase.exec_path`). `-ExecCmds` 하나에 다 넣으면 명령줄 32K 를 넘는다.
- 파이썬 `subprocess` 에 인자 목록을 주면 `"-ExecCmds=…"` 를 통째로 따옴표로 감싸 언리얼이 값을 첫 칸에서 자른다 — 명령줄을 문자열로 준다.
- 반지름 25 볼트(파크툼 계열)는 연출만 띄울 때 표적에 먼저 닿아 사라진다 — 터질 거리를 표적 앞(1.9 m)으로(QA-FX-012 와 같다).
- 실제 시전 장면은 느린 시간을 맞기 전까지 이어야 한다 — 파크툼은 시전 대기 0.12 초 · 45 m/s 라 플라미스보다 늦게 닿는다.
- `Grim.Magic.CircleUp` 은 인자 없이 승급 자격을 따진다 — 찍을 때는 `Grim.Magic.CircleUp 1`(강제). 자격 없이 2서클 책을 읽으면 봉인된 책으로 사라진다.
- `HighResShot` 이 가끔 한 장을 거른다(장면마다 0 ~ 2 장) — 장 번호는 파일 이름 차례로 센다.
