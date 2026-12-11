# 마법탑 튜토리얼 · 퀘스트

> 기획: [세력 · 서사 — 마법탑](../spec/factions#마법탑-r08)(튜토리얼 흐름 R31). 작업 분할: [M2 후반](./m2b-plan) 갈래 T.
> 코드: `Source/Grimoire/Quest/`(퀘스트) · `Source/Grimoire/Factions/`(마법탑 NPC · 시험 표적 · 전투 금지 볼륨 · 상점). 표: `Content/Grimoire/Data/`. 맵: `Content/Grimoire/Maps/L_Tower`(튜토리얼 맵 — 게임 기본 맵은 `Content/Grimoire/Maps/L_MainMenu`, 메뉴에서 시작하는 게임 맵은 `[/Script/Grimoire.GrimOnlineSettings] GameMap` = L_OpenBeta — 그 안의 탑에서도 같은 튜토리얼이 돈다). 튜토리얼은 설정 `AutoStartMaps`(L_Tower · L_OpenBeta)에서 저절로 시작한다.
>
> 상태: 구현됨. 0 ~ 24 단계 모두 게임 시스템이 판정한다.

## 한눈에

| 조각 | 클래스 · 파일 | 하는 일 |
|---|---|---|
| 표 | `Content/Grimoire/Data/Quests.csv` · `QuestSteps.csv` · `QuestObjectives.csv` · `TowerNpcs.csv` · `TowerDialogue.csv`(설정 `[/Script/Grimoire.GrimQuestSettings]`) | 퀘스트 · 단계 · 목표 · NPC · 대사 전부. 런타임에 읽는다(숙련도 등급표와 같은 방식), 콘솔 `Grim.Quest.Reload` |
| 순수 계산 | `FGrimQuestDatabase`(표 읽기 · 검사) · `FGrimQuestModel`(시작 · 신호 · 조회 · 단계 넘김 · 시간 초과) — `Source/Grimoire/Quest/GrimQuestTypes.h`, `FGrimDialogueDatabase`(대사 고르기) — `Source/Grimoire/Factions/GrimFactionTypes.h` | 액터를 모른다 — 자동화 테스트 `Grimoire.Quest.*` |
| 진행 | `UGrimQuestComponent`(`Source/Grimoire/Quest/GrimQuestComponent.h`) | 플레이어 한 명의 진행(`FGrimQuestLog`). **PlayerState 에 런타임으로 붙는다**(Core 를 고치지 않으려고, 이름 고정 `GrimQuest`). 소유 클라이언트에만 복제. 세이브 `IGrimSaveParticipant`(Player, `Quest.Log`) |
| 세계 | `UGrimQuestSubsystem`(`Source/Grimoire/Quest/GrimQuestSubsystem.h`, 월드 서브시스템, 서버) | PlayerState 가 생기면 컴포넌트를 붙인다(세이브가 읽기 전에), 0.25초마다 조회형 목표, 밤 건너뛰기 → 신호, 단계 시작의 시각 · 소품 · 줄 것 |
| 화면 | `UGrimQuestTrackerWidget`(오른쪽 위 추적 창 · 알림) · `UGrimDialogueWidget`(대화 창 · 서비스 메뉴) | C++ 위젯 트리(WBP 없음), 소유 클라이언트 |
| NPC | `AGrimTowerNPC`(탑의 스승 「마렌」) · `AGrimQuestBoard`(퀘스트 게시판) — 둘 다 `Source/Grimoire/Factions/GrimTowerNPC.h`. 마렌의 외형은 [커스터마이징](./customization) 규칙 `Tower_Instructor` | 다가가 **F**(설정 `TalkKey`) — 침대와 같은 방식(`WasInputKeyJustPressed`). 정식 상호작용 키는 조작 갈래 몫 |
| 소품 | `AGrimTrialTarget`(과녁 · 시험 표적, 더미 + 명중 세기 · `HitsToBreak` 번 맞으면 부서짐) · `AGrimCropPlot`(작물 자리, 농사 M4 전) · `AGrimQuestTriggerVolume`(들어오면 퀘스트 시작) — `Source/Grimoire/Quest/GrimTutorialProps.h` · `AGrimNoCombatVolume`(탑 실내 = `Zone.NoCombat`). 냄비는 아이템 쪽 `AGrimCookingPot` | 맵에 놓는다 |

## 퀘스트 표

- **Quests.csv**: 행 이름 = 퀘스트 ID. `Kind`(Main · Trial · Side), `AutoStart`(설정 `AutoStartMaps` 의 맵에서만), `TrialCircle`(시험이면 통과 때 오르는 서클), `RequireCircleConditions`(시험 시작에 승급 자격 — 서클 표의 숙련도 조건, Q122 — 도 볼까. 지금 두 시험 모두 True), `RequiresQuest` · `RequiresStep`(그 퀘스트를 끝냈거나 그 단계 이상 진행 중), `RewardXP`(`UGrimLevelComponent::AwardExperience`, 출처 `XPSource.Quest`), `RewardSpell`(스킬북 하나를 쓴 것처럼), `RewardSol`(솔 — 화폐 아이템으로 가방에, 넘치면 발밑. Q335 ②: 튜토리얼 30 · 2서클 시험 50 · 3서클 시험 80 · 사냥꾼의 흔적 40), `RewardItems`(`아이템ID:개수` 를 `|` 로 — 2서클 시험 → `Wand_Oak:1`, 완드는 만들지 않고 보상 · 상점으로 — Q337), `NextQuest`.
- **QuestSteps.csv**: `Quest` · `Step`(0 부터 빈틈 없이) · `Text`(추적 창) · `TimeLimitSeconds`(넘기면 퀘스트 실패 — 다시 청할 수 있다) · `TimeOfDayOnStart`(`Dusk+0.2` = 해넘이 + 0.2시간, `Dawn` · `Noon` · `Midnight` · 숫자 시) · `PropsTag`(이 태그의 소품을 단계 시작에 처음 상태로 되돌리고 켠다, 끝나면 끈다) · `Give`(아래).
- **QuestObjectives.csv**: 한 단계의 목표를 **모두** 채우면 다음 단계. 한 번 채운 목표는 그 단계 동안 남는다(켰던 양초가 꺼져도 「켰다」).

| 목표 종류 | 판정 | Target · State · Value · Count |
|---|---|---|
| `ElementalState` | 조회 — 태그 Target 사물의 상태 State 세기가 Compare(AtLeast · AtMost) Value 인 것이 Count 개 | 액터 태그 · `State.Burning` … |
| `KnowSpell` | 조회 — 마법을 배웠다 | 마법 ID(에셋 `DA_Spell_<ID>`) |
| `ProficiencyGrade` | 조회 — 숙련도 등급 번호 ≥ Value(D=0 …) | 마법 ID |
| `ReachCircle` | 조회 — 서클 ≥ Value | — |
| `ReachLocation` | 조회 — 태그 Target 표지 액터에서 Value cm 안 | 표지 태그 |
| `Attribute` | 조회 — 어트리뷰트가 Compare Value | 이름(`Fatigue` · `Hunger` …) |
| `CompleteQuest` | 조회 — 그 퀘스트를 끝냈다 | 퀘스트 ID |
| `TalkToNpc` | 신호 — 대화를 끝까지 읽었다(서버가 거리 검사) | NPC ID |
| `SleepThroughNight` | 신호 — 잠든 채 밤 건너뛰기를 맞았다(페이드 시작 때 잠들어 있던 사람) | — |
| `HitTarget` · `BreakTarget` | 신호 — 시험 표적이 마법에 맞았다 · 부서졌다 | 표적 태그 |
| `Event` | 신호 — 다른 시스템이 `UGrimQuestComponent::NotifyQuestEvent(플레이어, 이벤트 ID)` | 이벤트 ID |

- 새 단계는 **다음 주기부터** 조회한다 — 단계 시작의 세계 쪽 일(소품 되돌리기)이 끝난 뒤에 보려고(되돌리기 전의 켜진 양초로 시험이 바로 끝나지 않게).
- **Give**(단계 시작에 주는 것, `|` 로 여럿): `Skillbook:<마법 ID>`(**가방에 스킬북 아이템 `Skillbook_<마법 ID>` 를 넣는다** — 아이템 표에 그 행이 없을 때만 예전처럼 월드에 책을 놓는다, 태그 `Given_Skillbook_<ID>`), `Bedroll`(침낭, 태그 `Given_Bedroll`), `Item:<ID>`(플레이어 가방에 하나 — `UGrimItemStatics::GiveItem`. ID 가 아이템이 아니라 건축 조각이면 — 지금은 거점 핵 `BaseCore` — 그것을 놓을 재료를 건축 표 `Cost` 만큼 준다. 둘 다 아니면 기록만). 뒤에 `@<태그>` 를 붙이면 그 액터 곁, 없으면 플레이어 앞 1.5m. 마법 정의(`DA_Spell_<ID>`, 설정 `SpellAssetDirectory`)가 없는 마법은 경고만 하고 넘어간다 — 지금은 튜토리얼 마법 모두(`BasicAttack` · `Ember` · `WaterJet` · `Breeze` · `Pactum`) 정의가 있다.

### 이벤트(다른 시스템이 부르는 신호)

| 이벤트 ID | 부르는 곳 | 상태 |
|---|---|---|
| `UI.Inventory.Opened` | 가방 화면을 열었을 때 — `UGrimInventoryComponent` | 있음 |
| `Creature.Killed.Small` | 생물을 잡은 플레이어 — `AGrimCreature`(`Creature.Killed.<크기 분류>`, 접두는 생물 설정 `KilledEventPrefix`) | 있음(M3 갈래 C) |
| `Item.Obtained.Meat` | 고기 묶음(`Meat`) 아이템을 가방에 넣었을 때 — 줍기 · 지급 모두(`Item.Obtained.<ID>` 도 같이) | 있음(갈래 I) |
| `Creature.Weakened.Small` | 마지막으로 때린 플레이어, 생물 체력 30% 이하 — `AGrimCreature`(`WeakenedEventPrefix`) | 있음(M3 갈래 C) |
| `Creature.Tamed.Small` | 파크툼(길들이기) 성공 — `UGrimTamingSubsystem`(`TamedEventPrefix`) | 있음(M3 갈래 C) |
| `Cooking.IngredientsAdded` · `Cooking.Completed` · `Food.Eaten` | 아궁이 위 냄비(`Tut_CookingPot`, `AGrimCookingPot`)에 재료를 넣음 · 요리 완성(넣은 사람들) · 음식을 먹음 | 있음(갈래 I) |
| `Alchemy.IngredientsAdded` · `Alchemy.Completed` · `Potion.Drunk` | 연금 솥(`AGrimCauldron`, Q231)에 약초를 넣음 · 물약 완성(넣은 사람들) · 물약을 마심. 튜토리얼 요리 단계(`Cooking.*`)와 섞이지 않게 이름을 나눴다 | 있음(쓰는 퀘스트는 아직 없음) |
| `Base.CorePlaced` | 거점 핵을 놓은 플레이어 — `UGrimBuilderComponent::PlacePiece`(이름 `GrimBaseEvents::CorePlaced`) | 있음(M4) |
| `HunterCamp.Cleared.<야영지>` | 야영지 사람이 모두 쓰러짐 — `UGrimHunterCampSubsystem`. 야영지 곁(`QuestShareRadius` 60 m 와 접는 거리 중 큰 것) 사람 모두 + 쓰러뜨린 사람 | 있음(M6 갈래 Q) |
| `Hunter.Defeated.<종류>` | 사냥꾼 하나가 쓰러짐(`Tracker` · `Butcher` · `Officer` …) — `UGrimQuestWorldEvents`. 쓰러진 자리 60 m 안 사람 모두 + 쓰러뜨린 사람 + 마지막으로 친 사람 | 있음(M6 갈래 Q) |
| `Dungeon.Entered.<던전>` | 던전(땅 아래 레벨)에 새로 들어온 사람 — `UGrimQuestWorldEvents` 가 1초마다 본다 | 있음(M6 갈래 Q) |
| `Boss.Defeated.<보스>` | 보스가 쓰러짐(`AGrimCreature::OnCreatureDiedNative`) — 던전 안이면 그 던전 안 사람 모두, 밖이면 60 m 안 + 쓰러뜨린 사람 | 있음(M6 갈래 Q) |

없는 신호는 콘솔 `Grim.Quest.At <초> Event <ID>` 로 채운다.

### 세계 이벤트 — 함께 싸운 사람 {#world-events}

사냥꾼 · 야영지 · 던전 · 보스의 이벤트는 **곁에 있던 사람 모두**에게 간다(M6 갈래 Q — 참가자가 쓰러뜨려도 함께 있던 호스트의 목표가 오른다). 서버의 월드 서브시스템 `UGrimQuestWorldEvents`(`Source/Grimoire/Quest/GrimQuestWorldEvents.*`)가 사냥꾼 쓰러짐(`AGrimHunter::OnAnyHunterDown`) · 보스 죽음 · 던전 들어감을 듣고 `NotifyPlayersNear` 로 나눈다. 한 사람에게 한 이벤트는 한 번(겹친 사람 셈 없음). 퀘스트 보상은 퀘스트가 끝날 때 한 번이라 여럿이 받아도 사람마다 한 번이다.

- **퀘스트 표지** `AGrimQuestAnchor`: 맵에 놓지 않고 각 컴퓨터가 띄우는 보이지 않는 액터(복제 안 함). 던전 문(`DungeonGate_<던전>`, 자리 = `Dungeons.csv` 의 `Entrance`)과 야영지 가운데(`HunterCamp_<야영지>`)에 하나씩. 태그에 그곳의 이벤트 이름(`Dungeon.Entered.OldRuin` · 그 던전 보스의 `Boss.Defeated.RuinGuardian` · `HunterCamp.Cleared.EastBank` · 그 야영지 종류의 `Hunter.Defeated.*`)도 붙는다.
- **지도**: 추적 중인 퀘스트의 `Event` 목표는 그 이벤트 이름을 태그로 가진 퀘스트 표지에 퀘스트 아이콘을 띄운다(`UGrimMapSubsystem` — 위치 · 대화 목표처럼). 그래서 「동쪽 둑 야영지 사냥꾼 모두」 목표에도 지도에 갈 곳이 보인다.
- 설정 `[/Script/Grimoire.GrimQuestSettings]` 의 `BossDefeatedEventPrefix` · `BossShareRadius` · `DungeonEnteredEventPrefix` · `DungeonGateTagPrefix`, 사냥꾼 쪽은 `GrimHunterSettings` 의 `DefeatedEventPrefix` · `QuestShareRadius`.
- 서버 로그 `[Server] 퀘스트 이벤트 <ID> → <사람 수> 명(반경 … m)` · `→ 던전 안 <n> 명` 으로 몇 사람이 받았는지 본다.

## 튜토리얼 흐름 (Tutorial)

시작할 때 아는 마법이 없다 — 모두 스킬북(`Give`)으로 받는다. 완드는 처음부터 **기본 완드**(`Wand_Basic` — 실제 장비, Q71)를 쥐고 있다(시작 장비 `UGrimBaseSettings::StartingEquipment`, [건축 · 장비](./building#내구도-·-수리-·-인챈트-r18-·-r19)) — 그래서 1 · 2단계 기본 공격 흐름이 그대로다. 대사는 `TowerDialogue.csv`(퀘스트 · 단계마다 한 행).

| 단계 | 할 일 | 목표 | 판정 |
|---|---|---|---|
| 0 | (23 m 기숙사에서 깨어) 우물의 떠오르는 원판을 타고 1층 대홀로 내려가 스승에게 말 걸기(완드) | TalkToNpc Master | 진짜 |
| 1 | 가방 열기 · 기본 공격 스킬북 사용 | Event `UI.Inventory.Opened`(가방 화면을 열면 소유 클라이언트가 서버로 알림) + KnowSpell BasicAttack (Give → 가방) | 진짜 |
| 2 | 지하 1층 수련실 과녁을 기본 공격으로 부수기 | BreakTarget Tut_TrainingTarget(과녁 `HitsToBreak` = 3) | 진짜 |
| 3 | 스승에게 | TalkToNpc | 진짜 |
| 4 | 플라미스 · 아쿠엘 · 벤투스 스킬북 읽기 | KnowSpell × 3 (Give) | 진짜 |
| 5~7 | 9 m 회랑의 양초 켜기 → 벤투스로 키우기(세기 2) → 아쿠엘로 끄기(꺼짐 + 젖음) | ElementalState Tut_Candle | 진짜 |
| 8 | 홀 화단 작물 셋에 물 | ElementalState Tut_Crop State.Wet × 3 | 진짜(작물 자리 — 작물 M4) |
| 9 | 앞마당으로 | ReachLocation Tut_Yard | 진짜 |
| 10 · 11 | 소형 생물 사냥 · 고기 줍기 | Event | 진짜 — 사냥은 갈래 C, 줍기(`Item.Obtained.Meat`)는 갈래 I. 앞마당에 생물을 놓는 것은 맵 스크립트에 없다(표지 `Tut_CreatureSpot` 만) |
| 12 | 파크툼 스킬북 읽기 | KnowSpell Pactum (Give) | 진짜 |
| 13 · 14 | 체력 30% 이하 · 파크툼으로 길들이기 | Event | 진짜(갈래 C) |
| 15 · 16 | 지하 1층 주방으로 · 플라미스로 아궁이 | ReachLocation · ElementalState Tut_Stove | 진짜 |
| 17 · 18 | 재료 받기(Give `Item:Herb · Salt · Grain`) · 냄비에 넣고 완성 · 스튜 먹기 | Event | 진짜(갈래 I) |
| 19 | 스승에게(체온 · 피로 소개) | TalkToNpc | 진짜 |
| 20 | (해넘이로) 앞마당 모닥불 피우기 — 곁에 침낭(Give `Bedroll@Tut_CampSite`) | ElementalState Tut_Campfire | 진짜 |
| 21 | 침낭에서 밤 넘기기 · 피로 풀기 | SleepThroughNight + Attribute Fatigue ≤ 10 | 진짜 |
| 22 | 아침 — 스승에게(거점 핵 재료, 이제 승급 시험을 청할 수 있다) | TalkToNpc | 진짜 |
| 23 · 24 | 거점 세울 곳으로(Give `Item:BaseCore` → 돌 5 · 나무 5) · 건축(B)에서 거점 핵을 놓기 | ReachLocation Tut_BaseSite · Event `Base.CorePlaced` | 진짜 |

- **길 안내 글**(2026-12-03, 새 탑에 맞춤): 안내 글과 마렌의 대사가 옛 탑(4층 내 방 · 아트리움 대계단 · 홀 남쪽 문 · 북동쪽 주방)을 가리키던 것을 지금 맵의 자리로 바꿨다. 층 번호 대신 **기숙사 · 대홀 · 회랑 · 지하 1층**으로 부른다. 시험 맵 L_Tower 는 옛 배치라 글과 자리가 다르다.
- **0단계 글**(Q234 답 2026-11-30, 길은 12-03 고침): 추적 창 「1층 대홀의 스승 마렌에게 다가가 말을 건다(F) — 기숙사에서 깨어났다면 탑 가운데의 떠오르는 원판에 올라, 아래 버튼(▼) 앞에서 F 를 눌러 대홀로 내려간다」, 마렌의 첫 대사 「깨어났구나 … 네가 깬 기숙사는 모두가 함께 쓰는 잠자리다 — 지치면 거기 침대에서 쉬어라」. 1층 하나뿐인 L_Tower(홀 곁 시작 방에서 깬다)에서도 맞게 「깨어났다면」으로 적었다. 「내 방에 가 보라」 단계 · 상자 열쇠 보상은 두지 않는다(Q234 답) — 단계 번호 · 목표는 그대로라 `check_tutorial.ps1` · `Grimoire.Quest.TutorialFlow` 가 바뀌지 않는다.
- **23 · 24 단계(거점)**: 표가 기다리던 `Base.Founded` 를 보내는 코드가 없어 튜토리얼이 끝나지 않았다(2026-12-03 고침). 거점 코드에 새 이벤트를 더하지 않고 **표를 코드가 이미 보내는 `Base.CorePlaced` 로 맞췄다** — 거점 핵은 플레이어당 하나라 「핵을 놓음」이 곧 「첫 거점」이고, 「첫 거점」을 따로 쓰는 업적 · 퀘스트가 없다.
  - **먼저 놓은 사람**: 24 단계 전에 핵을 놓으면 하나 제한 때문에 신호를 다시 받을 길이 없다. 그래서 이 이벤트는 조회로도 채운다 — 내가 주인인 핵이 서 있으면 24 단계가 시작되고 다음 주기에 끝난다(`FGrimQuestModel::Advance` + `GrimQuestComponent.cpp` 의 `QueryLastingEvent`). 옛 이름 때문에 24 단계에 멈춘 세이브도 이것으로 풀린다.
  - **멀티**: 핵을 놓은 사람의 퀘스트만 넘어간다. 핵끼리 50 m(`CoreSpacing`) 떨어져야 하므로 둘째 사람은 밧줄을 두른 터가 아닌 다른 곳에 놓아야 한다 — 24 단계는 자리를 보지 않는다.
  - 끝나면 경험치 100 · 솔 30. 이어지는 퀘스트(`NextQuest`)는 없고 사냥꾼 첫 등장이 열린다.
- **승급 시험**(튜토리얼 밖, 스승의 서비스 「서클 승급 시험」 — 첫 밤 뒤): `Trial_Circle2` = 시험의 방으로 → 40초 안에 양초 셋(소품 `Trial2_Prop` 을 처음 상태로), 보상 이그니스 스킬북. `Trial_Circle3` = 60초 안에 움직이는 표적 세 번 + 젖은 양초(젖음 2) 말려 켜기. 통과 = `UGrimProgressionComponent::TryCircleUp(강제)`. 시험을 청할 때 승급 자격(Q122 — 2서클 = 숙련도 C 이상 마법 둘, 3서클 = B 이상 둘, 그중 지금 서클 마법 하나 이상)을 본다(`RequireCircleConditions = True`). 모자라면 스승 대사 `Trial.NotReady` + HUD 위쪽 까닭 한 줄(마법 실패 알림 `PromotionGrade` · `PromotionCurrentCircle`) — [마법 — 서클](./magic#승급-—-숙련도-자격-시험-q122).
- **사냥꾼 첫 등장**(`Hunter_FirstEncounter`): 튜토리얼을 끝낸 뒤 사냥꾼 거점(탑 곁 130 m 의 빈 거점 — 싸우는 사냥꾼은 없다)의 발동 볼륨에 들어가면 시작 → 거점 살펴보기 → 스승에게 알리기. 스승이 동쪽 둑 야영지를 일러 주며 아래 줄기로 이어진다.

### 사냥꾼 줄기 — 야영지 → 유적 → 수호자 {#hunter-chain}

M6 갈래 Q(2026-12-11). 모두 `Main`, 앞 퀘스트가 끝나면 `NextQuest` 로 저절로 시작한다. 목표는 모두 `Event`(위 [세계 이벤트](#world-events)) · `TalkToNpc` 라 함께 싸운 사람 모두가 넘어간다. 야영지 자리는 [사냥꾼 — 야영지](./hunters#camps).

| 퀘스트 | 단계 | 목표 | 보상(잠정) |
|---|---|---|---|
| `Hunter_FirstEncounter` 사냥꾼의 흔적 | 0 거점 살펴보기 · 1 스승에게 | ReachLocation `Hunter_Camp` · TalkToNpc | 솔 40 |
| `Hunter_CampRaid` 사냥꾼 야영지 | 0 동쪽 둑 야영지 사냥꾼 모두 · 1 스승에게 | Event `HunterCamp.Cleared.EastBank` · TalkToNpc | 경험치 80 · 솔 60 |
| `Hunter_FindRuin` 유적의 그림자 | 0 유적 입구 야영지의 대장 · 1 유적 안으로 | Event `Hunter.Defeated.Officer` · Event `Dungeon.Entered.OldRuin` | 경험치 100 · 솔 40 |
| `Hunter_RuinGuardian` 유적의 수호자 | 0 수호자 이기기 · 1 스승에게 | Event `Boss.Defeated.RuinGuardian` · TalkToNpc | 경험치 200 · 솔 150 |

- 대사(`TowerDialogue.csv` 의 `Master_Hunter1` · `Master_Camp*` · `Master_Ruin*` · `Master_Guardian*` · `Master_HunterDone`)가 다음 자리와 대장의 약점(빛 · 신성 — 몸이 어둠)을 일러 준다.
- **다음 갈 곳이 분명하게**(메인 12-11): 「사냥꾼의 흔적」 을 마치면 추적 창이 「탑 북동쪽 동쪽 둑의 야영지(지도 표시) … 동쪽 길을 따라가면 모닥불 연기가 보인다」로 바뀌고, 지도에는 야영지 퀘스트 표지에 아이콘이 뜬다. 길에서는 야영지 꾸밈의 연기가 보인다([야영지 — 꾸밈](./hunters#camps)).
- **첫 폐허 상자로 잇기**: 동쪽 둑을 흩은 뒤 「스승에게」 단계 글이 「야영지 북쪽의 무너진 방앗간 오두막에 들러 봐도 좋다. 옛 폐허에는 돌 상자가 남아 있곤 하다」를 덧붙인다(141 m 북쪽, [폐허 상자](./dungeon#ruin-chests)). 목표는 아니다 — 들르지 않아도 줄기가 이어진다.
- 유적은 탑의 **북쪽**(지도 Y 가 북) 2.6 km 그늘 계곡이다. 처음 적은 「남쪽 유적」 글을 고쳤다.
- 퀘스트 없이 유적에 먼저 들어가도 된다(m6-plan). 그때는 대장 단계 뒤에 한 번 더 들어가면 넘어간다. 퀘스트 단계보다 먼저 대장을 쓰러뜨렸으면, 유적 입구 야영지가 다 잡힌 채라도 그 사람이 가까이 오면 바로 다시 나온다([야영지 — 퀘스트 막힘 방지](./hunters#camps)).
- 자동화 `Grimoire.Quest.TutorialFlow` 가 튜토리얼 · 시험 · 사냥꾼 넷을 끝까지 밟는다(다른 야영지 · 사냥꾼 하나로는 안 넘어감, 대장 전에 들어간 것은 안 셈, 끝낸 퀘스트는 다시 못 함).

## 마법탑 NPC · 서비스

- 말을 걸면 진행에 맞는 대사(행 고르기: 그 단계 > 진행 중 > 끝냄 > 기본, 같은 조건은 `Priority`) → 끝까지 읽으면 서버에 대화 신호 → 서비스 메뉴.
- 대화 창이 열리면 입력은 UI 전용(이동 · 시전 멈춤) — 키 F · 스페이스 · Enter 다음, 1~9 고르기, Esc · Tab 닫기, 마우스로도 누른다.
- 서비스(`TowerNpcs.csv` 의 `Services`, 서버가 처리 → 대사 맥락으로 답):

| 서비스 | 하는 일 | 답 맥락 |
|---|---|---|
| `Trial` | 지금 서클 + 1 의 시험을 시작 | `Trial.Started` · `Trial.Busy` · `Trial.Locked` · `Trial.NotReady` · `Trial.None` |
| `Purify:<트리>` | 정화 의식 — `UGrimSkillTreeComponent::ResetTree(트리)`, 트리마다 메뉴 하나(Q31). 비용은 아직 무료(TODO 재화) | `Purify` · `Purify.Empty` |
| `Repair` | 대리 수리 — 입은 장비를 솔로 고친다(`GrimTowerShop::TryRepair`, [건축 · 장비 설계](./building)) | `Repair` · `Repair.NoMoney` · `Repair.Nothing` |
| `Erase` | 지우기 — 인챈트(M5) 전이라 「아직 할 수 없다」 대사만 | `Erase` |
| `Shop` | 상점 창을 연다(Q317 — 서고지기) — 서버는 그 사람의 장부(오늘 판 수)를 먼저 보내고 첫 한 줄 맥락을 돌려준다. 창은 클라이언트가 그린다(`UGrimDialogueWidget` 의 상점 단계) | `Shop` |
| `Buy:<아이템>` | 하나 사기 — 가방의 솔리두스(`Solidus`)로(`GrimTowerShop::TryBuy`, 값 `GrimTowerShop::FindPrice`). 서비스 목록에 적거나, `Shop` 이 있는 NPC 면 목록(`GetCatalog`)에 있는 물건을 받는다 | `Buy` · `Buy.NoMoney` · `Buy.BagFull` · `Refused` |
| `Sell:<아이템>` | 하나 팔기(Q318 — `Shop` 이 있는 NPC 만) — 아이템 표 `SellSol`, 오늘 판 수로 값이 내려간다(`UGrimShopComponent::SellOne` → `GrimTowerShop::TrySell`), 솔을 가방에 넣는다(물건을 먼저 빼고 솔이 다 안 들어가면 되돌림) | `Sell` · `Sell.Refused`(안 사는 물건) · `Sell.None`(가방에 없음) · `Sell.BagFull` |

### 마렌 · 서고지기 (Q317 · Q318 · Q319 확정 2026-12-01)

- `TowerNpcs.csv`: **마렌**(`Master`) = `Trial` · `Purify:<트리>` × 4 · `Repair` · `Erase`(일곱 줄), **서고지기 「베다」**(`Librarian`) = `Shop` 한 줄. 외형은 `NpcAppearance.csv` 의 `Librarian` → 규칙 `Tower_Librarian`. 대사 `TowerDialogue.csv` 의 `Librarian_*`(Talk · Menu · Refused · Shop · Buy · Sell 의 결과들).
- 대사 표 검사(`FGrimDialogueDatabase::Build`)는 NPC 가 가진 서비스의 결과 맥락만 요구한다(`GrimDialogueContexts::RequiredForServices(서비스)` — 서고지기는 시험 대사가 없다).
- **상점 목록**(`GrimTowerShop::GetCatalog`, 처음 한 번 읽어 둠): `[/Script/Grimoire.GrimShopSettings]` `SkillbookListCSV`(스킬북 목록)에서 `Sources` 에 `ShopSourceTag`(`TowerShop`)가 든 행의 `Name` · `PriceSol` + `Prices`(책이 아닌 물건 — 기본 완드 10, 같은 ID 면 `Prices` 가 이김). 아이템 표에 없는 책(아직 안 만든 것)은 뺀다(로그 한 줄). 싼 것부터.
- **팔기 장부** `UGrimShopComponent`(PlayerState 의 기본 컴포넌트, 복제하지 않음): 서버가 `FGrimSalesLedger`(게임 날짜 · 아이템별 판 수)를 들고 세이브(Player 「Shop.Sales」 v1)에 남긴다. 소유 클라이언트에는 창을 열 때 · 팔 때 퀘스트 컴포넌트의 `Client_SalesLedger` RPC 로 보낸다(NPC 답보다 먼저 — 창이 맞는 값을 보인다). 값 `FGrimShopMath::GetSellPrice(SellSol, 오늘 판 수, SellFullPriceCount 10, SellDeclinePerItem 0.1, SellMinFactor 0.25)`.
- 아이템 표 `FGrimItemRow::SellSol`(Q335 — 살 값의 1/4 안팎, 생물 재료 · 채집물만. 값은 채집 세션).
- `AGrimTowerNPC::NpcId` 는 처음 한 번 복제한다(`COND_InitialOnly`) — 맵에 놓인 NPC 는 맵에서 읽으니 기본값과 같으면 보내지 않고, 런타임에 둔 NPC(콘솔 `Grim.Quest.Run SpawnNpc Librarian`)만 클라이언트가 누구인지 안다.
- **자리**: L_OpenBeta 탑 1층 서고(문 쪽 214° · 읽기 탁자를 비켜 대홀 쪽을 봄) — `Scripts/Tutorial/tower2_plan.py` 의 `GAMEPLAY["Npc_Librarian"]` 를 `Scripts/Factions/place_librarian.py` 가 읽어 놓는다(없으면 만들고 있으면 옮김, World Partition 외부 액터 파일 하나만 저장 — 라벨 · 태그 `Npc_Librarian`, `tower2_apply.py` 의 게임 액터 루프도 다음 판에 같이 옮긴다). 마법탑 리디자인 뒤 대홀 중이층 상점 자리(Q349)로 그 줄만 바꿔 다시 돌린다([마법탑 실내 — 구현 결과](../art/tower-interior#구현-결과-2026-11-30)의 순서). **L_Tower 에는 놓지 않는다**(빠른 시험 맵 · 단일 .umap — 바이너리 충돌) — 거기서는 콘솔 `Grim.Quest.Run SpawnNpc Librarian`. 마렌은 1층 대홀 고정(Q319 — 일과 없음).
- 콘솔: `Grim.Quest.Run SpawnNpc <NPC> [거리]`(맵에 없는 NPC 를 첫 플레이어 앞에), `Grim.Shop.SetSellSol <아이템> <솔>`(이 프로세스의 팔 값 — 시험용), `Grim.Shop.Dump`(솔 · 가방 · 오늘 판 수 · 목록).
- 확인: 자동화 `Grimoire.Shop.Math` · `.Data` · `.Trade`, 2인 `Scripts/Factions/net_check_shop.ps1`.

## 마법탑 구조(리디자인)

> L_OpenBeta 의 탑은 리디자인 회색 뼈대 — **다 안**(Q368, 2026-12-02: 기단 Ø50 · 대홀 18 m — [다 안 뼈대](../art/tower-redesign#build-da)). 돌은 아직 입히지 않았다. L_Tower 는 옛 그레이박스 구조 그대로(빠른 시험 맵).

- **층**: 지하 1층(−6 m, 주방 · 저장 · 사육 · 수련) · 대홀(0 m, 천장 18 m, 여섯 속성 마법진 · 바깥벽에 붙은 벽 기둥 여덟과 아치 천장 — 홀 안에 선 기둥 없음 · 정문 안 문턱 단 +1.5 m · 회랑 밑 칸에 `Tut_Crop` 셋 · 320° 바깥벽에 `QuestBoard`) · 중이층(9 m 회랑 = 벽 기둥 사이 열린 칸: 촛불 공부방 20 ~ 65° · 상점 65 ~ 110° · 고치기 110 ~ 155°, 큰 창 칸 155 ~ 275° 는 두 층 트임 · 벽 기둥 앞면 곁 큰 계단 → 9 m 계단참 · 서쪽 칸 위층 계단 → 18 m 테라스) · 몸 18 ~ 68 m(18 m 거실 · 23 m 기숙사 · 28 연금실 · 33 온실 · 38 공부방 · 기록실 · 43 빈 층 · 48 옛 스승들 · 53 서고 위층 · 58 서재 · 63 스승의 방 · 봉인실 · 68 공방 — 층 id 는 1 단계 이름 S14 ~ S64 그대로) · 74 m 등실. 높이 0 = 대홀 바닥 = 곶 평지 + 3 m. 자리 자료는 `Scripts/Tutorial/tower3_plan.py`(옛 2 · 3판은 `tower2_plan.py`).
- **게임 액터 자리**: 튜토리얼 표의 라벨 · 태그는 그대로이고 자리만 옮겼다 — 주방 · 수련실 → 지하 1층, 마렌 · 게시판 · 작물 → 대홀, 양초 · 서고지기 → 중이층, 튜토리얼 침대 → 23 m 기숙사 1(다 안). 표는 [구현](../art/tower-redesign#build-1).
- **떠오르는 원판**(Q347): `Source/Grimoire/World/GrimTowerDisc.h` 의 `AGrimTowerDisc`. 서버가 정하고 출발 · 도착 번호와 서버 시각만 복제해 모든 기계가 같은 높이를 계산한다. 원판 위에 위(▲, 동쪽) · 아래(▼, 서쪽) 버튼이 하나씩 있고 그 앞 1.3 m 안에서 F 로 한 층씩 간다(Q387 — 안내 글 「원판 위로 — 연금실」, 층 이름은 지도의 층 이름). 서는 곳은 지하 1층 · 대홀 · 9 m 회랑 · 몸 층 열하나 · 등실로 열다섯이고, 어디서나 F 는 「원판 부르기」다(계단참 3 m 안, 대홀 · 지하 1층은 원판 자리 가장자리 1.5 m 안). 서 있을 때만 빛 다리가 켜지고 그 계단참 난간 틈의 문(보이지 않는 벽 + 놋쇠 난간 문 `GateMesh`)이 열린다. 대홀 바닥 구멍은 원판이 없을 때 덮개(`CoverMesh`)가 막고, 9 m 회랑의 긴 빛 다리에 사람이 있으면 원판이 떠나지 않는다. 콘솔 `Grim.Tower.Disc <번호>`, 테스트 `Grimoire.World.TowerDisc.Math`.
- **첫 스폰 태그**: 기숙사 침대 여덟 곁 PlayerStart `TowerDorm1 ~ 8`, 설정 `[/Script/Grimoire.GrimSpawnSettings] TowerRoomTagPrefix=TowerDorm`(12-02). 「처음 깬 기숙사 침대 가운데 무작위」 부활은 아래 「시작 자리」.

## 맵 L_Tower

`Scripts/Tutorial/build_tower_map.py`(헤드리스 파이썬, 다시 돌려도 같은 결과). 배치(좌표 · 방 · 태그)는 `Scripts/Tutorial/tower_greybox.py` 에 있고, L_OpenBeta(`Scripts/Terrain/build_openbeta.py`)도 같은 함수로 탑을 짓는다. +X = 동쪽.

- **탑 1층**(32 × 24m, 벽 5m · 지붕): 시작 방(북, 탁자 위 양초 `Tut_Candle` · PlayerStart), 숙소(북서, 침대 둘), 주방(북동, 아궁이 `Tut_Stove` · 냄비 `Tut_CookingPot`), 홀(스승 `Npc_Master` · 게시판 `QuestBoard` · 화단 작물 `Tut_Crop` × 3), 서고(서), 수련실 · 시험의 방(남 — 과녁 `Tut_TrainingTarget`, 시험 양초 `Trial2_Candle` × 3, 움직이는 표적 `Trial3_Target`, 젖은 양초 `Trial3_WetCandle`). 위에 첨탑(원통 · 원뿔).
- **전투 금지**: 북쪽 방들 · 홀 · 서고에 `AGrimNoCombatVolume` 두 개 — 안에 있으면 폰 ASC 에 `Zone.NoCombat`(복제 루스 태그). 수련실과 탑 밖은 뺐다. 실내에서도 양초 · 아궁이 · 작물에는 마법을 써야 하니 **피해만** 막는다 — 구현: `Source/Grimoire/Magic/GrimSpellAbility.h` 의 `UGrimSpellAbility::IsCombatBlocked`(시전자나 대상이 이 태그를 가지면 피해 없음). 시전 자체는 막지 않는다.
- **L_OpenBeta 의 탑은 2판**(2026-11-30, [마법탑 실내 레벨 디자인](../art/tower-interior)): 같은 게임 액터(태그 그대로)를 지름 33 m 둥근 탑 1층의 새 방으로 옮겼다 — 자리는 `Scripts/Tutorial/tower2_plan.py` 의 `GAMEPLAY`, 배치는 `tower2_apply.py`. 위 「탑 1층」 좌표는 L_Tower(튜토리얼 맵 · `check_tutorial.ps1` 기본) 기준. L_OpenBeta 에서 같은 단계를 밟으려면 `check_tutorial.ps1 -Map /Game/Grimoire/Maps/L_OpenBeta`. **L_OpenBeta 에서는 4층 탑 방에서 깬다**(아래 「시작 자리」).

## 시작 자리 (Q230 · Q234)

처음 접속한 플레이어가 나는 자리. 구현: `AGrimGameMode::ChoosePlayerStart`(`Source/Grimoire/Core/GrimGameMode.h`), 고르기는 순수 `FGrimSpawnMath`(`Source/Grimoire/Core/GrimSpawnSettings.h`), 설정 `UGrimSpawnSettings` — `[/Script/Grimoire.GrimSpawnSettings]`.

- **맵과의 약속**: `APlayerStart` 여덟의 `PlayerStartTag` = `TowerDorm1` ~ `TowerDorm8`(앞부분 `TowerRoomTagPrefix` = `TowerDorm` — 2026-12-02 마법탑 리디자인, 그 전 `TowerRoom`. 뒤는 1 이상 숫자 · 대소문자 무시). 기숙사 1 의 침대 1 ~ 4 · 기숙사 2 의 5 ~ 8 곁(Q346 1-나 — 다 안에서 23 m). L_OpenBeta 에 `Scripts/Tutorial/tower3_apply.py` 가 놓는다.
- **고르기**: 다른 플레이어 폰이 `OccupiedRadius`(400 cm) 안에 가장 적은 방, 같으면 번호가 작은 방. 혼자면 늘 1번, 둘째 사람은 2번 …, 여덟 방이 다 찼으면 가장 덜 붐비는 방(같으면 작은 번호).
- 맵에 태그 붙은 PlayerStart 가 없으면(L_Tower — 이름 없는 PlayerStart 하나) 엔진 기본 고르기 그대로. 태그 붙은 것이 있으면 이름 없는 PlayerStart(L_OpenBeta 1층 「시작 방」의 옛 것)는 고르지 않는다.
- 기숙사는 튜토리얼 동안 서버 모두가 함께 쓰는 **임시 거점**(Q230 답) — 침대 · 상자뿐, 사람마다 묶지 않고(세이브 없음) 이름표도 없다.
- **부활**([생존 — 쓰러짐 · 죽음 · 부활](./survival#쓰러짐-·-죽음-·-부활)): 마지막으로 잔 침대 옆 → 없으면 **처음 깬 기숙사의 침대 가운데 무작위**(Q242 확정 2026-12-01 — 「침대 없이 죽으면 처음 깬 4층 방중 랜덤으로」 → 리디자인 1-나 「처음 깬 기숙사」, main 12-02. `AGrimGameMode::ChooseRespawnStart` — 처음 고른 방 번호를 세션 동안 플레이어 열쇠(`FGrimPlayerIdentity`)로 기억하고, 번호를 `RespawnGroupSize`(4)씩 묶은 같은 무리 1 ~ 4 · 5 ~ 8 안에서 `FGrimSpawnMath::ChooseRespawnRoomInGroup`. 후보 `RespawnRoomNumbers` — 비면 태그 붙은 방 모두. 처음 깬 방을 모르거나 그 무리에 후보가 없으면 후보 모두) → 탑 방이 없는 맵은 `FindPlayerStart`(처음 고른 PlayerStart — 엔진 `StartSpot`) → 없으면 제자리. 처음 깨는 자리(위 「고르기」)는 그대로 가장 빈 방이다. 확인: 자동화 `Grimoire.Core.Spawn.TowerRoom` · `.GameMode`, 2인 `Scripts/Survival/net_check_respawn.ps1`.
- 다시 접속하면 세이브의 마지막 위치(`[/Script/Grimoire.GrimSaveSettings]` 「Player.Transform」)가 이긴다 — 시작 자리는 세이브가 없는 첫 접속에만 쓰인다.
- 로그: `[Server] 시작 자리: <컨트롤러> → <PlayerStart>(탑 방 n, 후보 n · 다른 플레이어 n)`(`LogGrimoire`). 확인: 자동화 `Grimoire.Core.Spawn.TowerRoom`(태그 읽기 · 고르기) · `Grimoire.Core.Spawn.GameMode`(맵 훑기 · L_Tower 대체).
- **탑 밖**: 앞마당(`Tut_Yard`, 생물 자리 `Tut_CreatureSpot`, 모닥불 `Tut_Campfire`, 침낭 자리 `Tut_CampSite`), 초원(양초 둘 · 마른 풀 · 지붕 쉼터 · 나무), 거점 세울 곳(북동쪽, 말뚝과 밧줄을 두른 터 `Tut_BaseSite`), 사냥꾼 거점(먼 남동 `Hunter_Camp` — 천막 · 상자 · 발동 볼륨). 하늘 `GrimSkyController`, 기후 볼륨 Meadow.

## 콘솔 · 확인

- `Grim.Quest.Dump` · `Grim.Quest.Run <명령> …` · `Grim.Quest.At <초> <명령> …` — 명령: `Dump`, `Talk <NPC>`, `Service <NPC> <서비스>`, `Teleport <태그|NPC> [거리]`(대상 높이 + 1 m 에 놓는다 — 2026-11-30 전엔 폰 높이를 써서 언덕 많은 L_OpenBeta 에서 낮은 곳에 갔다 오면 탑 바닥 밑에 놓였다), `Stimulus <태그> <Element.X> [세기]`(마법 자극, 쏜 쪽 = 첫 플레이어), `Start <퀘스트>`, `Skip [퀘스트]`(지금 단계를 채움), `Fail <퀘스트>`, `Event <ID> [수]`. `Grim.Quest.Reload` — 표 다시 읽기.
- `Scripts/Tutorial/check_tutorial.ps1` — 헤드리스 단독 게임으로 튜토리얼 · 시험 둘 · 사냥꾼 퀘스트를 끝까지 밟고 PASS/FAIL. 기본 공격 · 파크툼 스킬북 단계는 `Skip`, 생물 · 요리 단계는 `Event` 로 넘긴다. 거점 단계는 받은 재료로 핵을 실제로 놓는다(`Grim.Base.At … Core`)(정의 · 시스템이 생기기 전에 짠 그대로 — 스크립트 머리 주석도 옛 사정).
- 자동화 테스트: `Grimoire.Quest.Table`(저장소 표 검사) · `TableProblems` · `TimeOfDay` · `Model` · `Timeout` · `Dialogue` · `Save` · `BaseStep`(마지막 단계의 이벤트 이름 = 거점 코드가 보내는 이름, 핵 재료 지급) · `TutorialFlow`(저장소 표로 처음부터 끝까지).
