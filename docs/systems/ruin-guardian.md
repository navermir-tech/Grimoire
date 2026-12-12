# 유적 수호자 — 보스 싸움

> 상태: **구현 중**(M6 갈래 G, 2026-12-06). 기획은 [M6 계획 — 갈래 G](./m6-plan#lane-g), 몸 · 동작은 [생물 — 유니콘](./creatures#unicorn), 본 것은 [QA — 던전](../qa/dungeon).

옛 마법사 유적의 끝에서 **새벽 유니콘**이 선 채 잠들어 있다. 방 가운데로 가면 깨어나 싸우고, 지쳐서 고개를 숙인 2 ~ 3초 동안 뿔을 때리면 피해가 두 배다. 쓰러뜨리면 그 뒤의 상자가 열려 **쿠라 책**(사람마다 첫 승리에 한 번)과 **각인석**(사람마다 게임 하루에 한 번)이 나온다. 유니콘 몸에서는 아무것도 떨어지지 않는다.

## 무엇이 어디에 {#parts}

| 것 | 코드(`Source/Grimoire/Creatures/Boss/`) | 하는 일 |
|---|---|---|
| 보스 관리 | `UGrimBossSubsystem` | 던전 레벨이 뜨면 표를 읽어 보스 · 상자 · 둥지를 스폰한다. 한 번 연 던전에서 한 번만 |
| 둥지 | `AGrimBossLair` | 보스의 집 자리. 표가 「임시 방」이면 둥근 방 · 기둥 · 빛을 각 컴퓨터가 만든다(R 의 방이 오기 전). 12-09 부터 임시 방은 꺼져 있고(`bTempArena` False) 집은 유적의 **수호자의 방** 가운데다 |
| 보스 | `AGrimBossCreature` | 생물(`AGrimCreature`)을 물려받는다. 상태를 복제하고, 각 컴퓨터가 동작 · 뿔 빛 · 공격 빛을 그린다 |
| 보스 AI | `AGrimBossAIController` | 생물 AI 를 물려받는다. 생물 판단 대신 서버에서 잠 → 깨어남 → 공격 → 지침을 돌린다 |
| 약한 곳 | `AGrimBossWeakSpot` | 뿔에 붙은 맞는 자리(서버에만). 맞으면 보스에게 피해를 넘기고 「뿔에 맞음」을 알린다 |
| 상자 | `AGrimBossChest` | 보스가 살아 있는 동안 잠겨 있다. 보상 길은 [던전 상자](./dungeon#parts)와 같다(`Chests.csv` · 사람마다 기록). 생김새는 던전 상자보다 큰 나무 상자 + 금빛 자물쇠 · 모서리([상자 · 문 생김새](./dungeon#looks)) |
| 체력 막대 | `UGrimBossBarWidget` | 깨어난 보스 곁에 있으면 화면 위 24 px 에 이름과 체력(성나면 주황). HUD 알림(위 90 px)보다 위라 겹치지 않는다 |
| 순수 계산 | `FGrimBossMath` | 사람 수 체력 · 깨어남 · 약한 곳 배율 · 반 체력 · 되돌아감 · 공격 고르기 — 자동화 테스트 `Grimoire.Boss.*` |

수치는 코드가 아니라 여기에 있다.

| 파일 | 내용 |
|---|---|
| `Content/Grimoire/Data/Bosses.csv` | 보스 한 줄: 종 · 어느 던전의 어디 · 체력 · 사람 수 배율 · 깨어나는 거리 · 지침 시간 · 약한 곳 배율 · 공격 셋 · 상자 · 뿔 빛 · 임시 방 |
| `Content/Grimoire/Data/Chests.csv` 의 `OldRuin_Guardian` | 상자 내용(늘 각인석, 처음만 쿠라 책, 하루마다 다시 참) |
| `Config/DefaultGame.ini` 의 `[/Script/Grimoire.GrimBossSettings]` | 표 경로 · 막대를 띄우는 거리 · 붉은 예고의 색 · 세기 · 층(`Telegraph*`) |

## 상태 {#states}

| 상태 | 서버가 하는 일 | 보이는 것(동작) | 피해 |
|---|---|---|---|
| **잠듦** | 아무도 안 친다. 누가 `WakeRadius` 안에 들어오거나 마법을 맞히면 깨운다 | `sleep` | 안 받는다(면역 GE) |
| **깨어남** | 그때 던전 안의 사람 수로 최대 체력을 정하고 가득 채운다 | `wake`(2초) | 받는다 |
| **준비** | 가장 가까운 사람을 보고 돈다. 너무 멀면 걷는다 | `idle` · `walk` | 받는다 |
| **공격** | 표의 공격 하나(아래) | 공격 동작 | 받는다 |
| **지침** | 공격이 끝나면 `TiredSeconds` 동안 서 있다. **이때만 뿔이 약한 곳** | `tired`, 뿔이 청백색 | 뿔은 `WeakSpotMultiplier` 배 |
| **쓰러짐** | 생물의 죽음 그대로(전리품 없음). 상자를 연다 | `death`(큰 몸 쓰러짐) | — |

- **체력 반 아래**(`EnrageHealthRatio`)가 되면 한 번만 「성남」이 켜진다 — 뿔 빛이 세지고 넓게(앞발 구르기)가 더해진다. 다시 잠들 때만 꺼진다.
- **되돌아감**: 깨어 있는데 방(`ArenaRadius`) 안에 서 있는 사람(쓰러지지 않은)이 `ResetSeconds` 동안 없으면 집 자리로 돌아가 체력을 채우고 다시 잠든다. 모두 쓰러지면 밖에서 일어나므로(던전 규칙) 이것이 「모두 쓰러지면 처음부터」다. 방을 버리고 달아나도 같다.
- **다시 나오기**(Q425): 보스는 던전 레벨이 뜰 때 함께 생긴다. 모두 나가고 30초 뒤 던전이 내려가면 둥지 · 보스 · 상자가 함께 사라지고, 다음에 열 때 새로 생긴다. 이긴 뒤 안에 남아 있으면 다시 나오지 않는다. 죽음은 저장하지 않는다.
- **길들이기**(Q421 · Q222): 막는 코드가 없다. 지금 확률식이 3서클에서 0 이라 굴리지 않고 「서클이 너무 모자라다」고 알린다(QA-DGN-025).

## 공격 셋 {#attacks}

공격마다 몸짓과 빛이 맞기 **0.8초 넘게** 먼저 보인다(`WindupSeconds` ≥ 0.8 — 자동화 테스트가 표를 본다). 고르는 차례는 표의 줄 순서이고, 줄마다 거리 · 성남 조건 · 몇 번에 한 번(`Every`)을 본다.

| 공격 | 동작 | 먼저 보이는 것 | 맞는 것 |
|---|---|---|---|
| **넓게** — 앞발 구르기(성남부터) | `stomp` | 뒷발로 선다. 노린 사람 발밑에 **붉은 원**이 가운데에서 밖으로 1.58초 동안 차오른다 | 앞굽이 닿는 때 원 안의 사람. 금빛 기둥이 빨리 솟고 가늘어지며 사라진다(0.5초) |
| **가까이** — 돌진 | `chargeup` → `charge` | 뿔을 낮추고 땅을 두 번 긁는다(1.5초), 뿔이 붉어진다. 달릴 길이 **붉은 직사각형**으로 몸 쪽에서 앞으로 차오른다 | 1,200 cm/s 로 곧게 달리며 앞에 닿은 사람(한 번씩), 밀려남. 거리(1,800 cm) · 시간 · 방 끝 · 막힘(이동 속도가 ¼ 아래로 0.15초)에서 멈추고, 멈춘 까닭을 로그에 남긴다 |
| **멀리** — 뿔 빛 부채꼴 | `beam` | 고개를 치켜든다(1.0초), 뿔이 붉어진다. 쓸 땅이 **붉은 부채꼴**로 꼭짓점에서 밖으로 차오른다 | 1.0 ~ 2.1초에 고개를 오른 28° → 왼 28° 로 쓸며 뿔에서 빛줄기. 기둥 뒤는 안 맞는다 |

- 공격력은 사람 수와 상관없이 그대로다. 피해는 생물 공격과 같은 피해 GE(신성)로 준다.
- 부하는 부르지 않는다.
- 붉은 표시가 다 차는 순간이 맞는 순간이다 — 아래 [예고](#telegraph).

## 예고 — 붉은 바닥 표시 {#telegraph}

> **화면 확인**(12-07): 방 · 바깥 낮 · 빛기둥 위에서 붉게 읽힌다 — [QA-DGN-030](../qa/dungeon) 그림. 첫 그림에서 엔진 노출이 방 안 채움을 살구색으로 바래게 해 재질이 노출을 되돌린다(아래 값).

[Q437](../spec/decisions#q437) 다(12-06): 「스킬 예고는 붉은색으로 — 다른 게임들의 레퍼런스를 확인해 봐」. 공격 셋의 맞는 땅을 **붉은 바닥 표시**로 미리 보이고, 맞는 빛(빛줄기 · 빛기둥 · 뿔)은 지금처럼 금빛으로 둔다 — 「붉은 것 = 곧 맞을 자리, 금빛 = 지금 맞는 것」.

### 다른 게임은 어떻게 보이나 {#telegraph-research}

글과 링크로만 남긴다(다른 게임 화면은 저장소 · 문서에 넣지 않는다 — 분위기 참고만).

| 게임(갈래) | 색 | 모양 · 차오름 | 피할 수 없는 것 | 색맹 · 설정 | 출처 |
|---|---|---|---|---|---|
| 파이널 판타지 XIV(MMO) | 주황(적의 범위), 나머지 표식은 모양으로 | 원 · 부채꼴 · 직사각형 · 도넛. 표시가 사라지는 순간 맞는다, 보스 시전 막대가 시간을 알림 | 바닥 표시 없이 시전 이름 + 막대(방 전체 공격) | 모양 · 머리 위 표식으로 뜻을 나눔 | [AoE](https://ffxiv.consolegameswiki.com/wiki/AoE) · [표식 정리](https://ffxiv.consolegameswiki.com/wiki/Common_mechanics_and_markers) |
| 월드 오브 워크래프트(MMO) | 11.1 의 「소용돌이」 다시 그림 — 가장자리만 뚜렷하게 | 가운데는 옅고 테두리가 선명. 효과 밀도를 줄이는 설정(다른 사람 주문 덜 보이기) | 화면 가장자리 붉은 빛 · 경고 글 | 색맹 필터(게임 설정) | [11.1 변경](https://thefilibusterblog.com/significant-changes-to-raid-mechanics-in-world-of-warcraft-patch-111/) · [소용돌이 그림](https://www.gameleap.com/articles/wow-tww-new-swirly-graphic-on-11-1-ptr) · [공식 소식](https://worldofwarcraft.blizzard.com/news/17964863) · [효과 밀도](https://www.pcgamer.com/games/world-of-warcraft/wow-snaps-up-one-of-ff14s-best-features-by-letting-players-choose-how-many-particle-effects-they-want-swamping-their-screens-during-raids) |
| 길드 워 2(MMO) | 주황 · 빨강 원 | **가운데에서 밖으로 차오르는 원** — 다 차면 맞는다 | 「피할 수 없음」은 따로 표시가 없어 사람들이 헷갈려 함 | — | [표식 질문 1](https://en-forum.guildwars2.com/topic/103261-can-someone-explain-the-aoe-differet-markers-to-me/) · [표식 질문 2](https://en-forum.guildwars2.com/topic/24605-what-does-this-mark-of-damage-mean-whats-the-difference/) |
| 엘더스크롤 온라인(MMO) | 적 범위는 붉은 바닥 | 원 · 부채꼴 | — | **적 범위 색을 사용자가 고름**(색맹 요청이 많았음) | [색 질문](https://forums.elderscrollsonline.com/en/discussion/358912/colored-combat-cues) |
| 쓰론 앤 리버티(MMO) | 붉은 바닥 | **줄어드는 원**(밖에서 안으로) — 다 줄면 맞음. 보라 = 강한 공격(분노) | 보라 바닥은 막을 수 없음 | — | [분노 공격](https://maxroll.gg/throne-and-liberty/getting-started/fury-attack-guide) · [코넬리우스](https://alcasthq.com/tl-cornelius-guild-boss-guide) |
| 로스트아크(액션 MMO) | **색이 뜻** — 빨강 = 피할 것, 노랑 = 막을 수 있음, 파랑 = 끊을 수 있음 | 부채꼴 · 원 · 선. 앞 · 뒤 공격(뒤 잡기) 색을 고를 수 있음 | 빨강은 피하는 것뿐 | 앞 · 뒤 표시 색 설정 | [전투 기술](https://vulkk.com/2022/02/11/how-to-use-advanced-combat-mechanics-in-lost-ark) · [설정](https://vulkk.com/2022/02/20/lost-ark-settings-and-ui-guide-what-should-you-change/) · [레이드 기본](https://maxroll.gg/lost-ark/resources/general-raid-guide) |
| 디아블로 IV(액션 RPG) | 붉은 땅 | 원 · 선, 보스 패턴마다 | — | 접근성 설정(대비 · 색맹 · 효과 밝기) | [릴리트](https://segmentnext.com/diablo-4/bosses/lilith) · [접근성](https://news.blizzard.com/en-us/article/23954932/combatting-demons-with-accessibility-in-diablo-iv) |
| 패스 오브 엑자일 2(액션 RPG) | 바닥 표시는 아껴 씀, 몸짓 위주 | — | — | 풀 · 땅 무늬가 표시를 가린다는 불만 → 경기장 풀을 걷어냄(0.2.0e) | [포럼](https://pathofexile.com/forum/view-thread/3626389) · [0.2.0e](https://opera.sportskeeda.com/mmo/path-exile-2-0-2-0e-patch-notes-poe2-massive-minion-buffs-monster-speed-reduction-big-qol-changes) · [읽기 쉬움](https://www.gamedeveloper.com/game-platforms/designing-for-difficulty-readability-in-arpgs) |
| V 라이징(생존 · 액션) | 붉은 원 · 선 | 보스 몸짓(뒤로 젖힘) + 붉은 바닥, 차오름 | — | — | [보스 목록](https://gamerguides.com/v-rising/guide/bosses/v-blood-soul-shard-bosses) · [탈주르](https://itemlevel.net/v-rising-1-0-talzur-the-winged-horror-brutal-mode-guide) |
| 엘든 링 · 세키로(대비) | 표시 없음 — 몸짓뿐. 세키로는 막을 수 없는 공격에 붉은 「위」 글자 | — | 붉은 글자 + 소리 | — | [세키로 전투](https://sekiroshadowsdietwice.wiki.fextralife.com/Combat) |

함께 본 원칙: [적 공격과 예고](https://gamedeveloper.com/design/enemy-attacks-and-telegraphing)(몸짓 → 멈칫 → 공격), [색만으로 알리지 않기](https://gameaccessibilityguidelines.com/ensure-no-essential-information-is-conveyed-by-a-fixed-colour-alone/)(Game Accessibility Guidelines), 겨눔 줄([Laser Sight](https://www.tvtropes.org/pmwiki/pmwiki.php/Main/LaserSight) — 쏘기 직전에 고정되는 줄).

**정리**: 붉은(또는 주황) 땅 + **차오름이 끝나는 순간 = 맞는 순간**이 가장 흔하다. 가운데가 옅고 테두리가 선명해야 효과가 많을 때도 읽힌다(WoW 11.1). 뜻은 색 하나가 아니라 **모양**으로 나눈다(FFXIV · 로스트아크). 피할 수 없는 공격은 바닥 표시 대신 글 · 화면 가장자리로. 색맹을 위해 밝기 대비 · 무늬 · 색 설정(ESO · 디아블로 IV).

### 우리 예고 {#telegraph-design}

| 공격 | 모양 | 차오름 | 맞는 때 |
|---|---|---|---|
| 멀리 — 빛 부채꼴 | **부채꼴** — 뿔 아래(머리 앞) 꼭짓점, 반지름 = 빛줄기 길이, 각 = 쓰는 각(±28°) + 굵기 | 꼭짓점에서 바깥으로(예고 1.0초에 다 참) | 다 차면 빛줄기가 쓸기 시작 — 쓰는 동안 표시는 옅게(0.55) 남고 금빛 줄기가 그 위를 지난다 |
| 가까이 — 돌진 | **긴 직사각형** — 몸 앞에서 달릴 길 끝(1,800 cm, 방 끝이면 거기)까지, 너비 = 몸 + 닿는 거리 | 몸 쪽에서 앞으로(1.5초) | 다 차면 달린다 |
| 넓게 — 앞발 구르기 | **원** — 노린 사람 발밑, 반지름 450 + 40 cm | 가운데에서 밖으로(1.58초) | 다 차면 앞굽이 닿고 금빛 기둥이 솟는다(0.5초 — 빨리 솟고 가늘어지며 사라짐) |

- **그림 하나**: 재질 `M_GrimBoss_Telegraph`(반투명 · 빛을 받지 않음 · 양면, `Scripts/World/make_boss_telegraph.py` 가 만든다) 를 평평한 판 하나에 씌우고, 모양 · 크기 · 차오름을 재질 값으로 준다. 판은 땅에서 4 cm 위, 다른 반투명보다 먼저 그린다.
- **층**(안에서 밖으로): 옅은 바탕(28 %) → 차오른 곳(60 %) → **밝은 테두리 띠**(20 cm, 90 %) → **어두운 바깥 줄**(12 cm, 55 % — 밝은 땅 · 밝은 효과 위에서 테두리를 떼어 보이게). 차오름의 앞줄(10 cm)도 테두리처럼 밝다 — 「얼마나 남았나」를 앞줄로 읽는다.
- **색맹**: 붉은색 하나에 기대지 않는다 — 모양(부채꼴 · 직사각형 · 원)이 공격을 가르고, 어두운 바깥 줄 · 밝은 테두리의 **밝기 대비**와 차오름 앞줄로 시간을 읽는다. 색 · 세기는 ini 라 나중에 설정 메뉴(색 · 불투명도 고르기 — ESO · 디아블로 IV 처럼)로 열 수 있다.
- **뿔도 붉게**: 예고 동안 뿔 빛의 색을 붉은색 쪽으로 85 % 옮긴다(`HornWindupTintBlend`) — 땅을 안 보고 보스만 봐도 「온다」. 지침의 청백색 · 성남 세기는 그대로.
- 값은 모두 `Config/DefaultGame.ini` 의 `[/Script/Grimoire.GrimBossSettings]` 「Telegraph」(색 `TelegraphColor` · 세기 `TelegraphGlow` · 층마다 불투명도 · 띠 너비 · 높이). 재질 기본 값은 쓰지 않는다 — 각 컴퓨터가 동적 재질 인스턴스에 표 값을 넣는다.
- **노출에 상관없이 같은 붉은색**: 재질이 빛에 노출의 역수를 곱한다(`EyeAdaptationInverse`, 재질 값 `ExposureLock` 1). 그래서 `TelegraphGlow` 1 ≈ 화면의 흰 점이다. 12-07 첫 그림에서 바깥 낮은 붉게 읽혔지만 어두운 방은 엔진이 노출을 올려 채움이 살구색 · 흰색으로 날아가고 테두리만 붉었다(세기 4 · 바탕 18 % · 채움 42 %). 예고 고리(사냥꾼 문서 [예고](./hunters#telegraph))도 같은 재질이다.

### 옛 그림의 「흰 공」과 반투명 기둥 {#telegraph-old}

옛 예고 그림(`docs/public/qa/dungeon-g-telegraph.jpg`, 12-06 오전)에 보이던 둘:

- **흰 공** = 임시 방의 **빛 문**(돌아가는 문). 세운 원판(지름 1.6 m, 옅은 파랑 · 밝기 2.5)인데 틀이 없어 떠 있는 빛 공으로 읽혔다. → 돌 기둥 둘 · 위 돌(문틀)을 둘러 「문」으로 읽히게 했다(둥지 `AGrimBossLair`, 막는 충돌 있음).
- **반투명 기둥** = 앞발 구르기의 **맞는 빛기둥**(지름 = 고리, 높이 9 m, 불투명도 0.15). 0.5초 내내 같은 굵기로 서 있어 「유리 원기둥」처럼 보였다. → 빨리 솟고(높이 900 cm × 솟음), 가늘어지며(지름 0.9 → 0.25 배), 사라진다(불투명도 0.28 × (1 − 시간)). 맞는 땅은 이제 붉은 원이 알린다.

## 약한 곳 — 뿔 {#weak-spot}

- 뿔 자리(`horn` 뼈 — 그리지 않는 서버는 표의 어림 자리)에 **맞는 공**이 하나 있다. 마법의 투사체 · 줄기 · 부채꼴 · 주먹이 이 공에 맞으면 피해는 보스에게 가고, 보스는 그것이 뿔에 맞은 것임을 안다.
- **지침 동안만** 뿔에 맞은 피해에 `WeakSpotMultiplier - 1` 배를 더 준다(같은 사람의 GE 로 — 마지막 일격이 그 사람 몫). 피해 계산 코드(`GrimDamageExecution.cpp`)는 고치지 않았다.
- 한 마법이 몸과 뿔을 함께 맞히면(부채꼴 · 줄기) 한 번으로 친다 — 뿔 쪽 몫을 돌려주고, 지침이면 배율만 더한다.
- 그 밖에는 뿔도 몸과 같다(1배). 뿔은 부러지지 않는다.

## 사람 수 — 체력만 {#scaling}

깨어날 때 던전 안의 사람 수로 최대 체력 = `BaseHealth × 배율`. 표의 점(1명 **0.8** · 2명 1.6 · 4명 2.6 · 8명 4.5 — 1명은 [Q442](../spec/decisions#q442) 나, 12-07 자동 플레이테스트로 중간 실력이 가까이서 반쯤 이기는 값: 1.0 은 17 %, 0.8 은 57 %, [자동 플레이테스트](../dev/playtest#recommend). 12-09 [Q451](../spec/decisions#q451) ① 로 결정 값 — 1인전 목표는 「2분 반쯤에 반쯤 이김」) 사이는 곧게 잇고, 8명 넘게는 4.5 다. 싸우는 중에 사람이 들어와도 바뀌지 않는다.

**2인 봇 판(12-12 사슬 79 · 80 · 81, 값은 그대로)**: 3서클 Mid 둘 · 치트 없음 · 한 바퀴 끝 지팡이(호스트 130 · 참가자 305)로 **0/7 이김**, 수호자 체력 30 ~ 41 % 남음. 호스트 지팡이가 여섯 판에서 94 ~ 124 초에 부러지고, 쓰러진 짝을 일으키는 길은 게임에 아직 없다. 지팡이를 둘 다 가득(400) 채워도 **0/4**(수호자 7 ~ 55 % 남음, 사슬 82) — 지팡이는 주된 까닭이 아니다. 판 동안만 배율을 1.2(1800)로 낮춰도 **0/5**(13 ~ 46 % 남음, 참가자 봇 몫 가운데 45 %, 사슬 83) — 판마다 표는 [옛 유적 신전 판 기록](../dev/ruin-temple#duo-guardian).

## 뿔 빛 {#glow}

재질 `MI_Unicorn` 의 기본 값(`GlowTint` · `GlowStrength` — 사용자가 지금대로 두기로 했다, [Q435](../spec/decisions#q435))은 고치지 않는다. 각 컴퓨터가 동적 재질 인스턴스로 **기본 값에 곱해서** 얹는다 — 기본 값이 바뀌면 따라간다.

| 때 | 색 | 세기 |
|---|---|---|
| 평소 | 기본 그대로 | 기본 |
| 잠듦 | 기본 그대로 | 기본 × `SleepGlowScale`(지금 1 — 잠들어도 희미하게 빛난다. 뿔 빛은 지금대로 둔다, Q435) |
| 공격 예고 | 기본에서 붉은 예고 색(`TelegraphColor`) 쪽으로 85 %(`HornWindupTintBlend`) | 기본 × `WindupGlowScale` |
| 성남 | 기본 그대로 | 기본 × `EnragedGlowScale` |
| **지침** | `TiredTint`(청백색) | 기본 × `TiredGlowScale` |

## 콘솔 · 확인 {#console}

| 명령(서버 · 호스트) | 하는 일 |
|---|---|
| `Grim.Boss.Go [all\|host\|guests]` | 던전에 들어가(안이면 그대로) 보스 방 입구 쪽으로 |
| `Grim.Boss.Wake` · `Grim.Boss.Tire` · `Grim.Boss.Kill` | 깨우기 · 바로 지치게 · 쓰러뜨리기 |
| `Grim.Boss.Respawn [here [보스]]` | 보스를 지우고 잠든 보스를 새로(쓰러진 뒤에도 — [자동 플레이테스트](../dev/playtest)). `here` 면 호스트 앞 15 m 바깥에 호스트를 보게 — 그 자리가 집(낮 예고 확인) |
| `Grim.Boss.Damage <양> [horn]` | 호스트의 피해 GE 로 몸(또는 약한 곳)을 친다 — 마법이 맞을 때와 같은 차례 |
| `Grim.Boss.Attack <번호\|이름>` | 깨어 있는 보스가 표의 공격 하나를 지금(가장 가까운 사람에게). `Grim.Boss.Hold 1` 과 함께 쓰면 예고만 보이고 맞지도 움직이지도 않는다 |
| `Grim.Boss.Cam <거리> <앞에서 돈 각> <높이> [바라볼 높이\|horn] [FOV] [앞으로]` | 보스를 보는 고정 카메라(`Grim.Cam`). `horn` 이면 뿔을 보고 높이도 뿔에서 잰다, 앞으로 = 보스가 보는 쪽으로 옮긴 자리(돌진 길). 인자 없으면 끔(참가자도 된다) |
| `Grim.Boss.Exposure <하한> [상한]` | 이 컴퓨터의 임시 방 자동 노출(EV100)을 바꿔 본다 — 상한을 빼면 고정. 임시 방이 꺼진 12-09 부터는 효과 없음 — 수호자 방의 노출은 맵의 `DgnLookGuardian`(표 두 칸을 `build_ruin.py` 가 넣음) |
| `Grim.Boss.Dump` | 이 컴퓨터가 보는 보스 · 상자(참가자도 된다) |
| `Grim.Boss.Test` | 2인 확인을 차례로 돌려 두 쪽을 견준다 → `BOSSTEST_RESULT` 줄 |

- 2인 점검 `Scripts/World/net_check_dungeon.ps1 -Boss`, 화면 확인 `Scripts/World/shoot_boss.ps1`(잠듦 · 다리 세기 · 뿔 빛 · 예고 · 돌진 · 막대 · 파크툼 · 쓰러짐 → `Saved/QA/boss/`, `-Set telegraph` 는 붉은 예고를 어두운 방 · 바깥 낮에서, `-Set exposure` 는 자동 노출 전후), 자동화 테스트 `Grimoire.Boss.*`.

## 지금의 한계 {#limits}

- **12-09 부터 수호자는 유적의 수호자의 방에 있다**: R 이 방 여섯을 만들어 표의 `HomeOffset` 을 `(X=12300,Y=0,Z=0)`(둥근 방 가운데), `bTempArena` 를 False 로 바꿨다. 들머리에서 걸어서 닿고, 둥지는 방 · 빛 문 · 후처리 상자를 만들지 않는다(`AGrimBossLair::Build` 가 아무것도 안 함). 방 밝기는 맵의 `DgnLookGuardian` 이 표의 노출 두 칸(−1 · −99)을 쓴다 — [방 설계](../dev/ruin-rooms). 아래 한 줄은 그 전(12-06 ~ 12-09)의 기록이다.
- (12-09 까지) R 의 방이 오기 전에는 보스가 **임시 방**(지름 36 m · 높이 14 m · 기둥 여섯, 기본 도형)에 있다. 던전 레벨 밖(같은 깊이, 첫 방에서 36 m)이라 걸어서는 안 이어지고, 첫 방 북쪽 양초 문 뒤의 막다른 칸에 선 **빛 문**에서 F 로 임시 방의 빛 문으로 간다(돌아오는 것도 같다 — 2.2 m 안 · 보이는 곳에서만, 닫힌 양초 문 너머로는 안 된다). 콘솔은 `Grim.Boss.Go`. 임시 방은 첫 방의 후처리 상자 밖이라 둥지가 자동 노출 하한 · 상한(`ArenaMinExposure` · `ArenaMaxExposure`)을 가진 후처리 상자를 함께 만든다 — 없으면 어두운 방이 낮처럼 밝아져 뿔 빛이 묻힌다(12-06 화면에서 봄). 12-06 오전에는 하한 −1 · 상한 0(EV100)으로 묶었다(EV 0 ~ 4 를 찍어 보니 2 부터는 몸이 거의 안 보였고, −1 은 첫 방의 `DgnLook` 하한과 같다). [Q437](../spec/decisions#q437) 라(12-06 「자동 노출로」)에 따라 표 값을 **−99 · −99** 로 바꿨다 — −50 아래는 「덮어쓰지 않음」이라 엔진 자동 노출에 맡긴다(`Grim.Boss.Exposure -99 -99` 로도 본다). 12-07 그림(아래 「정한 값」)으로 다시 물어 **12-09 하한 −1 · 상한 풂(−1 · −99)으로 정했다**([Q449](../spec/decisions#q449) ③). 상자는 충돌을 「묻기만」으로 켜 둔다: 후처리가 카메라가 안에 있는지를 상자의 충돌 몸으로 재므로, 충돌을 끄면 늘 밖으로 읽혀 노출이 먹지 않았다. 빛 문으로 들어서면 문에서 5.5 m 안쪽에 선다 — 2.5 m 이면 어깨 뒤 카메라가 빛 문 원판 너머에서 보아 화면이 파랗게 흐려졌다. R 이 방을 만들면 표의 `HomeOffset` 을 그 자리로 바꾸고 `TempArena` 를 끈다. 그 뒤로는 둥지가 후처리 상자를 안 만들고, 맵 스크립트 `Scripts/Dungeon/build_ruin.py` 가 표의 이 두 칸을 읽어 수호자 방의 후처리 상자에 넣는다 — 값을 바꾸면 `build_ruin.ps1` 을 다시 돌린다([방 설계 — 빛 · 노출](../dev/ruin-rooms#light)).
- **안 본 것**(12-06): 두 사람 화면에서의 뿔 빛(상태가 복제되어 같은 빛이 되는 구조만 봄), 사람이 걸어서 빛 문을 지나는 것(콘솔로만 옮김), 움직이는 영상으로 본 돌진 중 찢어짐(정지 그림 셋에서는 안 보임 — 다듬을 것 19). [QA-DGN-023 · 027](../qa/dungeon).
- **정한 값**([Q437](../spec/decisions#q437), 12-06): 체력 1500, 피해 빛줄기 20 · 돌진 30 · 구르기 35, 각인석 2 ~ 3 은 지금 값으로 간다. 방 밝기는 범위(−1 · 0)를 풀고 자동 노출에 맡겼다(12-06, 표 −99 · −99). **12-07 그림**: 엔진이 어두운 방에서 노출을 올려 유니콘이 하얗게 뜨고 근육 음영이 사라지며 빛기둥 위 붉은 원이 살구색으로 옅다 — 옛 고정 · 엔진 · 자동 + 상한(하한 −1 만) 셋을 견줬다([QA-DGN-031](../qa/dungeon)) — 자동 + 상한은 이 방에서 옛 고정과 거의 같아 그것을 권하고(표 −1 · −99) 사용자에게 다시 물었다([Q449](../spec/decisions#q449)). **12-09 사용자 답 「추천으로 하자」 → 표 −1 · −99**(자동이되 −1 아래로 더 밝히지 않음). 공격 예고는 붉은색으로 바꾸고 다른 게임의 예고 표기를 조사한다. 보스전 값은 Claude 가 직접 싸워 재고 영상을 남긴다([Q440](../spec/decisions#q440) 의 규칙).
