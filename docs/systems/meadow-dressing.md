# 초원 꾸밈 · 작은 흥미지점 — 구현

> 관련 요구사항: R16(모든 상호작용은 마법으로) · R03 · R04 · R14. 기획(무엇)은 [스펙 — 초원 꾸밈](../spec/meadow-dressing), 이 문서는 어떻게 만들었나다.
>
> 상태: **1차 묶음 구현(2026-11-18)** — 요소 11(D01 · D02 · D03 · D04 · D10 · D16 · D20 · D21 · D26 · D27 · D29)과 공통 기반 둘(반응 소품 공통 액터 · 채집 셀 관리자)을 `L_OpenBeta` 마탑 구간에 놓았다. 줍기 · 보상 · 다시 나기 · 불 번짐 값은 기획안 제안을 쓴 **잠정값 — Q151~Q157** 이며 모두 표(CSV)에 있다.

## 한 줄로

소품마다 클래스를 만들지 않는다. **반응 소품 공통 액터 하나**(`AGrimReactiveProp`)가 표의 한 행(`PropId`)으로 생김새 · 보상 · 되돌리기를 정하고, 불 · 물 · 바람 · 충격 반응은 [속성 상태 단일 시스템](./magic#속성-상호작용-엔진-r16)(`UGrimElementalStateComponent` + `ElementalReactions.csv`)이 한다. 줍는 것은 **셀(256 m)마다 액터 하나**(`AGrimHarvestCell`)가 ISM 과 「거둔 점」 FastArray 로 맡는다.

## 구조

| 클래스 | 하는 일 | 복제 | 구현 |
|---|---|---|---|
| `AGrimReactiveProp` | 반응 소품 공통 액터. `AGrimElementalObject`(몸 · 불꽃 · 빛 · 상태 컴포넌트 · 소프트 락온)를 이어받아 표의 메시 · 재질 · 맞는 상자(HitBox) · 바뀐 모습 · 덧붙은 메시 · 고리/한 번 이펙트 · 보상 · 되돌리기 · 바람에 날려 감 · 튀어 오름 · 수집(F)을 입힌다 | 휴면 — 맵에 놓인 것은 처음 휴면(`DORM_Initial`, 바뀌기 전까지 복제 목록에서 빠짐 — [성능](./performance) 규칙 18), 스폰한 것은 DormantAll. `PropId` · `JournalOverride` · 처음 상태 덮어쓰기(처음만) · `CollectedBy` · 자리(날려 갈 때만 깨운다) · 상태는 상태 컴포넌트의 FastArray | `Source/Grimoire/Dressing/GrimReactiveProp.h` |
| `AGrimHarvestCell` | 채집 셀 관리자(손 채집 — F 로 바로 가방). 점(종류 · 변환)은 레벨 데이터, 종류별 ISM 으로 그리고, 거둔 점만 FastArray 로 복제. 공유 · 사람별 · 여러 번 쳐야 하는 것 · 게임 일수/아침/시간 재생 | 휴면, `Points`(처음만) · `Harvested`(FastArray). 늘 로드(`bIsSpatiallyLoaded` 끔 — 16 개 남짓) | `Source/Grimoire/Dressing/GrimHarvestCell.h` |
| `UGrimJournalComponent` | 도감 「발견」 임시 목록(도감 탭 전). 새 줄은 HUD 위쪽 알림, 쪽(Page)이 설정만큼 찰 때마다 한 번 보상 | 소유자만 | `Source/Grimoire/Dressing/GrimJournalComponent.h` |
| `UGrimDressingSubsystem` | 서버: PlayerState 가 생기자마자 도감을 붙인다(가방 `UGrimItemSubsystem` 과 같은 방식 — PlayerState 파일을 고치지 않는다) | — | `Source/Grimoire/Dressing/GrimDressingSubsystem.h` |
| `IGrimInteractable` · `UGrimInteractableSubsystem` | F 대상 약속(Core). 픽업 · 냄비가 없을 때 가방 위젯이 가장 가까운 대상을 고르고 `UGrimInventoryComponent::Server_Interact` 로 서버가 거리를 다시 재고 한다 | — | `Source/Grimoire/Core/GrimInteractable.h` |
| `UGrimDressingSettings` | 표 경로 · 줍기 거리 · 쪽 보상(잠정 — Q152) · 자원 재생 게임 일수(`ResourceRespawnGameDays` 3 — 서버 설정) | — | `Source/Grimoire/Dressing/GrimDressingSettings.h` |

상태 컴포넌트에 `UGrimElementalStateComponent::ResetStates`(규칙을 거치지 않고 처음 상태로 — 아침 되돌리기)를 더했다.

### 액터마다 처음 상태 {#initial-override}

표의 `InitialState` · `InitialIntensity` 는 그 행의 모든 소품에 같다. **어떤 자리만 다르게 시작**하려면 액터에 덮어쓰기를 켠다(2026-12-09 — 유적 회랑의 켜진 돌 등잔).

| 속성(C++ / 배치 Python) | 뜻 |
|---|---|
| `bOverrideInitialState` / `override_initial_state` | 켜면 아래 둘이 표 대신 이 액터의 처음 상태 |
| `InitialStateOverride` / `initial_state_override` | 처음 상태 태그. **비우면 아무 상태 없이 시작**(표에서 시든 꽃 D03 을 이 자리만 멀쩡하게) |
| `InitialIntensityOverride` / `initial_intensity_override` | 세기(기본 1) |

- 처음 상태를 쓰는 곳이 모두 이것을 따른다: 상태 컴포넌트의 `InitialStates`(시작할 때 입힘) · `IsAtInitialState` · 되돌림(`ResetToInitial` — 아침 · 초 · 게임 3일) · 퀘스트의 「처음 상태인가」. 세이브는 상태 컴포넌트가 지속 상태만 저장하므로(불 `State.Burning` 도 지속), 켜진 채 시작한 등잔을 끈 채 저장하면 꺼진 채 읽히고 다음 아침에 다시 켜진다.
- 세 값 모두 처음만 복제한다(`COND_InitialOnly`) — 서버에서 스폰한 소품도 클라이언트가 같은 처음 상태를 안다.
- 코드: 에디터 세부 패널 「Dressing」, 스폰 전 `SetInitialStateOverride(태그, 세기)` · `ClearInitialStateOverride()`, 읽기 `GetInitialState`.
- 배치 스크립트 예(`build_ruin.py` 의 `tag()` 를 쓴다):

  ```python
  lamp.set_editor_property("prop_id", unreal.Name("D04_StoneLamp"))
  lamp.set_editor_property("override_initial_state", True)
  lamp.set_editor_property("initial_state_override", tag("State.Burning"))
  lamp.set_editor_property("initial_intensity_override", 1.0)
  ```

- 확인: 자동화 `Grimoire.Dressing.InitialOverride`([QA — 초원](../qa/meadow)).

### 자리마다 덧 보상 · 나오는 생물 {#per-instance-reward}

표의 보상은 그 행 모두에 같다. 어떤 자리만 더 주거나 생물을 내려면 액터 값을 쓴다(2026-12-10 — 탑 문턱 흥미지점, `tower_poi_place.py`).

| 속성(C++ / 배치 Python) | 뜻 |
|---|---|
| `ExtraRewards` / `extra_rewards` | 표의 보상(`Rewards` · `BonusRewards`)에 더해 보상 상태에서 모두 놓는 것 「아이템:최소-최대\|…」(BonusRewards 문법). 예: 약초 밭 목마른 꽃 `ManagrassSeed:1` |
| `CreaturesOnReward` / `creatures_on_reward` | 보상 상태(`RewardState`)가 되는 순간 서버가 소품 둘레 60 cm 에 내는 생물 「종:최소-최대\|…」. 나온 생물은 제 성질대로 움직인다(겁 많은 재칼로프는 곁의 사람을 보고 달아남). 예: 굴 어귀 마른 풀 `Jackalope:1` — 다 타면 재칼로프가 튀어나옴 |

- 서버만, 보상과 같은 때(세이브에서 되돌린 상태는 새 일이 아니라 다시 내지 않는다). 종 · 아이템 id 가 없으면 경고 로그(`LogGrimDressing`)만 남기고 건너뛴다. 개체는 소품의 보상 난수(`RewardStream`)로 굴려 같은 씨앗이면 같다.
- 복제하지 않는다(서버만 쓰는 값). 배치 스크립트: `a.set_editor_property("creatures_on_reward", "Jackalope:1")`.
- 나오는 자리(2026-12-10 9차): 반경 `CreatureSpawnTowardPlayerRadius`(30 m) 안의 가장 가까운 플레이어 쪽 ±35° 로 `CreatureSpawnDistance`(90 cm), 그 사람을 보고 선다. `CreatureSpawnPauseSeconds`(1 초) 동안 멈춰 있다가(생물 기절과 같은 멈춤 — 별 · 소리 없음) 제 성질대로 움직인다. 값은 `DefaultGame.ini` 의 `[/Script/Grimoire.GrimDressingSettings]`. 플레이어가 없으면 아무 쪽. 굴 어귀 풀 너머에 나오면 둔덕에 가려 화면에 안 잡혔다(8차).
- 들꽃 덤불 `D03_ThirstyBush`(표 행, 2026-12-10): 목마른 들꽃(D03)의 탑 문턱 약초 밭 변형. 피면 솜씨앗 터짐(`NS_Meadow_CottonBurst` — 환경 이펙트는 `EFT_Grim_Ambient` 여야 해서 마법 맞음 효과는 못 쓴다, `Grimoire.Dressing.Tables`) · 꽃 덤불(`AccentMesh` Flower_Clump_1, 핀 때만). 핀 몸 · 꽃 덤불은 들판에 없는 보랏빛 `MI_Grim_FlowerViolet`(마나 꽃 재질의 꽃잎 색만 바꿈 — 배치 스크립트 `tower_poi_place.py` 가 만든다)으로, 허리 높이(약 1 m — 꽃 덤불 배율 1.8 · 1.8 · 2.6). 노랑 · 흰 덤불은 들판 꽃에 묻혔다(9차). 들판의 D03 은 그대로다.

### 걷히는 막 — 몸이 숨으면 안 막는다 {#veil}

바뀐 모습이 몸을 숨기는 소품(행 `bAltHidesBody`)은 **그 모습일 때 폰을 막지 않는다** — 막는 상자(`BlockExtent`)도 맞음 상자의 폰 막기(`bBlocksPawn`)도 끈다. 서버 · 클라이언트가 상태가 바뀔 때마다 같이 맞춘다(`AGrimReactiveProp::UpdateBlocking`, 12-09). 지금 이 규칙에 걸리는 행은 막는 것이 없던 마른 풀(D02)과 새 막뿐이라 다른 소품은 그대로다. 같은 모습이면 **락온 후보도 아니다**(`CanBeTargetedBy` 거짓, 12-10 — 다 탄 덩굴을 락온이 계속 잡아 불의 인장 주문이 헛맞던 것, 신전 1인 판). 켜진 등잔처럼 몸이 남는 바뀐 모습은 그대로 잡는다(끌 수 있다).

| 행 | 하는 일 |
|---|---|
| `D01_CottonVeil` 바람솜 막 | 던전 별빛 신전의 바람 탑 꼭대기 길을 막는 솜 덩이(몸 = 솜 송이 메시 × (3, 1.5, 3), 막는 상자 240 × 60 × 240 cm). 바람 0.5 이상(`Seedhead_Scatter`)에 `State.Spent` → 흩날림 연출, 몸이 숨고 길이 열린다. 보상 없음, 다시 나지 않음(`Never`). 크기 · 모양은 맵에서 액터 배율로 |

- 마른 풀로 막을 짓고 싶으면 D02 처럼 `Material.Flammable` + `AltState=State.Charred` + `bAltHidesBody` 에 `BlockExtent` 를 주면 불로 걷히는 막이 된다(행만 더하면 됨).
- 확인: 자동화 `Grimoire.Dressing.Veil`([QA — 초원](../qa/meadow) QA-MDW-083). 쓰는 곳은 [던전 — 바람솜 막](./dungeon#veil).

### 상태 → 모습 · 보상

1. 서버: 자극 → 규칙표 → 상태 변화(복제) → 소품의 `OnStateChangedNative` 처리기
   - `RewardState` 가 새로 생기면 `Rewards`(「아이템:최소-최대:무게|…」 + `NothingWeight`)에서 하나를 굴리고, `BonusRewards`(「아이템:최소-최대|…」)는 모두 — 각각 픽업으로 `RewardOffset` 둘레 `RewardScatter` 안에 흩어 놓는다(공격 채집 → 땅, [채집 · 줍기 · 다시 나기](#채집-·-줍기-·-다시-나기-q151-·-q153-·-q154-—-2026-11-30)). 그 상태를 만든 자극의 시전자가 플레이어면 그 사람에게 줍기 우선권.
   - `DriftState`(책장 State.Blown)가 새로 생기면 가장 가까운 플레이어 반대쪽(대개 시전자)으로 `DriftDistance` 만큼 옮기고 바닥에 앉힌다.
   - `ResetRule` = `Respawn` 이면 처음과 달라진 뒤 게임 시간 `ResourceRespawnGameDays`(3일) 뒤에 처음 상태로(자원 — Q153), `Dawn` 이면 해 뜸(`UGrimTimeOfDaySubsystem::OnNightEnd` — 등잔), `Seconds` 면 처음과 달라진 뒤 `ResetSeconds`(나비).
2. 모두(서버 · 클라이언트): `AltState` 가 있으면 `AltMesh` · `AltMaterial` · `AltScale` · `AltRotation` · `bAltHidesBody`, 덧붙은 메시는 `AccentShow`(Always · Default · Alt), 고리 이펙트는 `LoopFXWhen`(Always · Day · Night · Alt) 이고 `LoopFXHideState` 가 있으면 끈다. `BurstState` 가 새로 생기면 `BurstFX` 한 번, `KickState` 면 몸이 튀어 올랐다 돌아온다(그 1.2초만 틱).
3. 불(State.Burning)은 공통 액터의 불꽃 · 점광(그림자 끔 · `LightMaxDrawDistance` 30 m). 불 붙은 소품은 생존의 열원 규칙(둘레 불)과 요리(픽업 곁 불)에 그대로 잡힌다.

### 반응 규칙(ElementalReactions.csv 에 더한 일곱 행)

모두 `Water_Soak` 위(처음 맞는 행 하나만 — 시든 꽃이 물에 「젖음」 대신 「핌」). 재질 태그 · 상태 태그는 `Source/Grimoire/Dressing/GrimDressingTags.h`.

| 행 | 재질 | 자극 | 결과 |
|---|---|---|---|
| `Seedhead_Scatter` | `Material.Seedhead` | 바람 0.5 이상(젖었으면 위의 `Wind_Dry` 가 먼저 말린다) | `State.Spent`(지속) |
| `Thirsty_Revive` | `Material.Thirsty` + `State.Wilted` | 물 0.3 이상(비 0.5 포함) | Wilted 지우고 `State.Bloomed` |
| `Paper_Blown` | `Material.Paper` | 바람 1.0 이상 | `State.Blown` 1.5초 |
| `Swarm_Scatter` | `Material.Swarm` | 바람 0.3 이상 | `State.Scattered` 20초 |
| `Floating_Struck` | `Material.Floating` | 충격(무속성 `Element.None`) | `State.Struck` 1.2초 |
| `FruitTree_ShakeWind` | `Material.FruitTree` | 바람 0.5 이상 | `State.Spent`(지속 — 열매가 떨어졌다) |
| `FruitTree_ShakeStrike` | `Material.FruitTree` | 충격(기본 공격 0.3 이상) | `State.Spent` |

마른 풀(D02) · 등잔(D04) · 모닥불(D20)은 있던 행(`Grass_Ignite` · `Grass_BurnOut` · `Flammable_Ignite` · `Gust_Extinguish` · `Water_Douse`)을 그대로 쓴다 — 마른 풀은 8초 타며 2.5 m 안의 불붙는 것으로 번지고(Q154 확정: 마른 풀 · 불붙는 소품만, 땅의 풀밭은 안 탄다 — 밭 가장자리 · 건초가 생기면 같은 `Material.Consumable` + `Material.Flammable` 로), 다 타면 `State.Charred`.

## 채집 · 줍기 · 다시 나기 (Q151 · Q153 · Q154 — 2026-11-30)

Q280~Q284 답(12-01)을 더했다. 규칙(무엇)은 [생존 — 채집 · 줍기 · 다시 나기](../spec/survival#채집-·-줍기-·-다시-나기-확정-2026-11-30-—-q151-·-q153-·-q154). 여기는 어떻게.

**두 길은 이미 다른 액터다.** 손 채집 = `AGrimHarvestCell`(F → `UGrimItemStatics::GiveItem` 으로 바로 가방, 넘친 것만 발밑 픽업), 공격 채집 = `AGrimReactiveProp`(속성 자극 → 규칙표 → `RewardState` → 픽업을 땅에). 새로 만든 것은 그 사이의 **저절로 줍기**와 **게임 일수 재생**이다.

### 저절로 줍기 (`UGrimItemSubsystem` · `AGrimItemPickup`)

- 서버 전용. 픽업은 `BeginPlay` 에 서브시스템에 등록하고 `EndPlay` 에 뺀다. 서브시스템이 `AutoPickupInterval`(0.25초) 타이머로 **플레이어 폰 × 등록된 픽업**을 본다 — 플레이어 몇 · 픽업 수십이라 거리 비교만(겹침 이벤트 · 틱 없음). 픽업의 폰 겹침은 껐다(겹침 이벤트 비용도 없앴다).
- 픽업마다: `AutoPickupRadius`(200 cm) 안 · 생긴 지 `AutoPickupDelay`(0.6초) 넘음 · 버린 사람 막음(`DropAutoPickupDelay` 3초) · 우선권(아래)을 통과한 폰 중 **가장 가까운** 한 명 → `UGrimItemSubsystem::CollectPickup(Pickup, Receiver)`.
- `CollectPickup` 은 받는 사람 가방에 넣을 수 있는 만큼(`FGrimInventoryModel::GetAddableCount`)만 `UGrimInventoryComponent::PickUp`(얻음 알림 · 퀘스트 이벤트 그대로)으로 옮긴다. 0 이면 그 픽업 · 그 사람에게 「가방이 찼다」를 **한 번만** 알리고 땅에 남긴다(0.25초마다 알림이 쏟아지지 않게).
- **우선권**(멀티): `AGrimItemPickup::SetOwnerPriority(PlayerKey, Seconds)` — 반응 소품 보상은 그 상태를 만든 자극의 시전자(폰이거나 투사체의 Instigator)가 플레이어면 그 사람에게 `OwnerPriorityWindow`(10초). 그동안은 그 사람만 저절로 줍고(F 줍기도 같은 규칙), 지나면 누구나. 키는 `FGrimPlayerIdentity::ResolveServerSide`(세이브 · 채집 셀과 같은 PlayerId). 시전자 기록은 `UGrimElementalStateComponent::GetLastStimulusInstigator`(자극을 처리하는 동안만 의미 — 상태 변화 처리기가 같은 호출 안에서 읽는다).
- **생물 전리품 우선권**(Q280 — 12-01): `AGrimCreature::Die` 가 마지막 일격의 PlayerState(`Death.KillerPlayer`)를, 없고 죽인 것이 **길들인 생물**이면 그 주인(`UGrimCreatureTamingComponent::GetOwnerPlayerState`)을 골라 `SpawnLootPickups(Drops, PriorityPlayerKey)` 로 넘긴다 → 픽업마다 같은 `SetOwnerPriority(Key, OwnerPriorityWindow)`. 야생끼리 · 환경에 죽으면 우선권 없음. 퀘스트 이벤트 · 죽인 이 이름은 바꾸지 않았다(전리품 우선권만).
- **마스코트 자리**: `CollectPickup(Pickup, Receiver)` 는 「누가 집었나」와 「누구 가방에 넣나」를 나누지 않는다 — 마스코트는 자기 자리에서 같은 함수를 주인 폰으로 부르면 된다(우선권 · 가방 참 규칙 그대로). `CanAutoCollect(Pawn, PlayerKey, Now)` 로 집을 수 있는지 먼저 본다.
- F 줍기(`Server_PickUp`)는 그대로 둔다(자동을 끈 서버 · 가방 정리 뒤 바로 줍기).

### 안 주운 것은 게임 하루 뒤 사라짐 (Q284 — 12-01)

- 게임 중 생긴 픽업(`SpawnPickup` — 전리품 · 공격 채집 · 버린 것 · 요리 결과 · 가방이 넘친 것)은 `BeginPlay` 에 `ExpireDay = 지금 게임 날 + PickupLifetimeGameDays`(1 = 48분)를 적는다. 기준은 재생과 같은 `UGrimTimeOfDaySubsystem::GetTotalDays()`(잠 건너뛰기 포함, 서브시스템이 없으면 월드 초 ÷ 하루 길이 — `AGrimItemPickup::GetGameDayNow`).
- 서버 `UGrimItemSubsystem` 이 `PickupExpireCheckInterval`(5초) 타이머로 등록된 픽업의 날짜만 비교해 지난 것을 `Destroy` — 픽업 수만큼 비교 한 번(틱 · 순회 없음). 지우면 복제로 클라이언트에서도 사라진다. 복제 객체 예산(300)에 땅의 픽업이 쌓이지 않게 하는 것이 목적(11-30 측정 여유 10).
- **맵에 놓은 픽업**(`UGrimSaveSubsystem::IsPlacedActor` — 레벨에서 읽힌 것)은 `-1`(안 사라짐): 지우면 다시 불러올 때 레벨에서 되살아나 어긋난다. 수치 0 이면 아무것도 안 사라진다.
- 세이브 v2 = v1(아이템 · 요리 진행) + **사라질 날(절대)** — 서버를 다시 켜도 남은 시간이 이어진다. v1 을 읽으면 읽은 때부터 하루. 일부만 주워 개수가 줄거나 익어서 아이템이 바뀌어도 날은 그대로(새로 떨어진 것만 새 하루).
- 값: `[/Script/Grimoire.GrimItemSettings] PickupLifetimeGameDays=1.0 · PickupExpireCheckInterval=5.0`.

### 게임 일수 재생 (`EGrimPropReset::Respawn`)

- 기준은 게임 시간 누적 일수 `UGrimTimeOfDaySubsystem::GetTotalDays()`(세이브됨 · 잠 건너뛰기 포함). 거둔(바뀐) 순간 `RespawnDay = 지금 + ResourceRespawnGameDays` 를 적고, 서버가 **시가 바뀔 때마다**(`OnHourChanged` — 48분 하루면 2분마다) `지금 ≥ RespawnDay` 인 것을 되돌린다. 하루 길이를 바꿔도 「게임 3일」이 지켜진다.
- 값: `[/Script/Grimoire.GrimDressingSettings] ResourceRespawnGameDays=3.0` — 데디케이티드 서버는 자기 `Saved/Config/<플랫폼>/Game.ini` 에서 덮어쓴다. 콘솔 `Grim.Meadow RespawnDays <일>`(서버, 이번 실행만 — 이미 적힌 시각은 그대로).
- 채집 셀: 항목에 `RespawnDay`(서버 전용). 세이브 v2 = 점 · 사람 · 친 횟수 · 남은 초(Seconds 규칙) · **재생 일(절대)**. v1 세이브를 읽으면 `Respawn` 행은 읽은 때부터 3일.
- 반응 소품: 세이브 v2 = v1 + 재생 일. 상태는 상태 컴포넌트가 지속 상태만 저장하니(`State.Spent` · `State.Charred` · `State.Bloomed`) 둘이 맞물려 「열매 없는 나무 · 남은 날」이 그대로 돌아온다. 저장한 재생 일이 이미 지났으면 읽은 뒤 첫 시 바뀜에 되돌린다.
- **눈앞에서 다시 나도 된다**(Q283 — 12-01, 제안대로): 시가 바뀔 때 날짜만 보고 그 자리에서 되돌린다(이미 있는 액터 · 셀 점의 상태와 모습만 바꾼다 — 새로 스폰하거나 사람을 피할 자리를 찾지 않는다). 그래서 **서버 부담이 없다**: 시 바뀜마다 재생 행 수만큼 날짜 비교, 바뀌는 것만 휴면을 깨워 한 번 복제. 「가까이(50 m) 사람이 있으면 다음 시로 미룸」은 어색하다는 말이 나오면 더한다(그때는 시 바뀜마다 플레이어 수 × 미룬 것 거리 비교가 붙는다).
- 표: 곁가지 · 돌멩이(D10) · 솜꽃(D01) · 마른 풀(D02) · 들꽃(D03) · 사과나무(D33) = `Respawn`. 등잔(D04) = `Dawn`(자원이 아니다), 나비(D16) = `Seconds`, 모닥불 · 책장 · 떠 있는 돌 = `Never`. 수집품(책장 `CollectedBy` · 채집 셀 `PerPlayer`)은 사람별 한 번이고 다시 나지 않는다(`PerPlayer` 행은 `Never` 로 둔다 — 표 검사 테스트가 본다).

### 사과나무(D33 — 공격 채집 예)

**표 세 행**(2026-12-01 연결): `D33_AppleTree` · `D33_AppleTree2` · `D33_AppleTree3` — 몸 · 열매는 마법탑 갈래의 참나무 생성기 사과 종 `SM_GrimApple<n>` · `SM_GrimApple<n>_Fruit`(`/Game/Grimoire/Environment/Trees`, 같은 원점 — 열매 재질 `M_GrimApple` 이 메시에 있어 `AccentMaterial` 은 비움). `AccentShow=Default` 라 `State.Spent` 면 열매 메시만 숨는다(열매 없는 나무). 반응 · 보상 · 다시 나기는 셋이 같다 — 재질 `Material.FruitTree` → 바람 0.5 · 충격 0.3 이상이면 `State.Spent` → `BonusRewards` `Apple:2-3|Wood:1-2` 를 줄기 둘레 3 m 안에 흩어 떨군다 → 가까이 가면 저절로 줍기(친 사람 10초 먼저) → 게임 3일 뒤 열매가 다시, 안 주운 것은 게임 하루 뒤 사라짐.

| 행 | 몸 | 키 · 갓(잰 값) | 맞는 상자 `HitExtent` / `HitOffset` | 줄기 상자 `BlockExtent` / `BlockOffset` |
|---|---|---|---|---|
| `D33_AppleTree` | `SM_GrimApple1` | 8.4 m · 7.9 × 9.6 m | (316, 383, 420) / (−58, −38, 420) | (22, 22, 82) / (0, 0, 74) |
| `D33_AppleTree2` | `SM_GrimApple2` | 6.6 m · 7.2 × 8.8 m | (289, 351, 329) / (−135, −61, 329) | (22, 22, 70) / (0, 0, 61) |
| `D33_AppleTree3` | `SM_GrimApple3` | 8.3 m · 7.6 × 10.9 m | (304, 436, 417) / (88, −105, 417) | (22, 22, 91) / (0, 0, 83) |

- 맞는 상자 = 몸 경계의 가로 80 % · 땅부터 꼭대기(갓이 한쪽으로 치우쳐 가운데를 옮김) — 멀리서 쏜 마법이 갓 어디에 닿아도 반응한다. 폰은 겹치기만(큰 상자가 막으면 보이지 않는 벽).
- **줄기 상자**(Q282): 몸 메시의 줄기 캡슐(반지름 18 cm)보다 4 cm 크게 → 컴포넌트 `PawnBlocker`(WorldStatic, **폰만 막고** 마법 투사체 · 비 · 시야 · 카메라는 지나간다). `BlockExtent` 가 0 인 행은 충돌이 꺼진다. 보이는 몸 메시는 반응 소품에서 충돌이 없다(줄기 캡슐 충돌도 쓰지 않는다).
- 안내 글은 없다 — `GetInteractionOffer` 는 도감 줄(`JournalId`)이 있는 소품(책장)만 F 를 띄우고, 사과나무는 마법에만 반응한다(Q281 「안내 없이」).
- 예전 몸(StyleHex 활엽수 · 블렌더 `SM_Meadow_AppleCluster` · `MI_Meadow_Apple`)은 표에서 빠졌다(에셋은 남음 — `make_apple_assets.py`).

**어디에**(Q282): **여덟 그루** — 마탑 근처 셋(`L_OpenBeta` 탑 동쪽 앞마당, 튜토리얼 동선 양옆 — N1 · N2 · S1) + 농가 터 다섯(12-01 — 풍차 농가 F1 ~ F3 · 작은 농가 SF1 · SF2, 좌표는 채집 갈래가 정하고 마법탑 갈래가 세움). 자리 · 겉은 마법탑 갈래의 `Scripts/Environment/apple_trees.py`(자리 표 `apple_trees.json` — 탑 시야 · 튜토리얼 자리 · 길 7 m · 액터 상자 겹침을 검사, 둘레 4 m 참나무 폴리지를 걷는다)가 정적 액터(몸 · 열매)로 세우고, **`Scripts/Dressing/attach_apple_trees.py` 가 그 자리를 반응 소품으로 바꾼다** — 태그 「GrimAppleTree」 · 「D33Pos」 액터를 이름(`AppleTree_<자리>_Body|Fruit`)으로 묶어, 몸의 자리 · 돌림 · 크기 그대로 `AGrimReactiveProp`(몸 메시 번호 → `D33_AppleTree<n>`, 이름 `AppleTree_<자리>`, 태그에 `D33Prop` 더함)를 놓고 정적 둘을 지운다. 여러 번 돌려도 같다(이미 소품이면 PropId 만 맞춘다). 순서: `apple_trees.py`(다시 돌리면 태그 액터를 모두 걷고 정적으로 다시 세운다) → `attach_apple_trees.py`. 결과 `Saved/AppleTrees/attach.json`.

| 자리 | 행 | 자리(탑 원점 cm) · 돌림 · 크기 |
|---|---|---|
| N1 | `D33_AppleTree` | (4072, 3344, 4468) · 25° · 1.00 |
| N2 | `D33_AppleTree3` | (5686, 3551, 4308) · 140° · 0.95 |
| S1 | `D33_AppleTree2` | (4700, −2400, 4471) · 300° · 1.05 |
| F1 — 풍차 농가 밀밭 서쪽 가장자리 | `D33_AppleTree2` | (34800, 30500) · 70° · 1.00 |
| F2 — 풍차 방아 앞 | `D33_AppleTree` | (40200, 44800) · 200° · 0.95 |
| F3 — 무너진 방앗간 오두막 뒤 | `D33_AppleTree3` | (39106, 53930) · 310° · 1.05(나선 찾기로 4 m 옮김) |
| SF1 — 작은 농가 터 북서 | `D33_AppleTree` | (20569, 16612) · 15° · 1.00(7.5 m 옮김) |
| SF2 — 작은 농가 양 우리 동쪽 | `D33_AppleTree2` | (18411, 23775) · 160° · 0.90(3.5 m 옮김) |

- 자리 좌표는 탑 원점 cm(월드 X = 북, Y = 동 — `openbeta_layout.json` 의 (동, 북) m 를 `build_openbeta.py` 의 `map_to_world` 로 바꾼 값). 농가 자리는 layout 의 작은 농가 평지 · 양 우리 · 밀밭 담 · 방아 평지 · 방앗간 오두막 곁.
- `meadow_place.py` 는 탑 둘레 260 m 를 비우고 `MeadowDress` 태그 액터만 걷는다 — 사과나무는 그 태그를 쓰지 않는다(다시 돌려도 지워지지 않는다).
- 맵의 반응 소품이라 원소 사물처럼 처음 휴면(`DORM_Initial`, 성능 규칙 18)으로 시작한다.

### 첫 얻는 곳 (Q335 · Q336) — 항아리 · 둥지 · 채집 풀

사용자 답(12-01): Q335 · Q336 제안대로 — 솔 · 꿀 · 깨움콩 씨앗 · 소금 · 들판 풀 넷이 세계에 난다. 목록 · 수는 [채집물 · 획득물](../spec/items-sources).

| 행 | 종류 | 반응 · 보상 | 몸(지금) |
|---|---|---|---|
| `D07_CrackedPot` 금 간 항아리 | 반응 소품 | 재질 `Material.Fragile` — 무속성 충격 0.3 이상(기본 공격 · 주먹)에 `State.Broken`(규칙 `Fragile_Break`, 바람 · 불은 안 깬다). `Rewards=Solidus:1-5:1` · `NothingWeight=2` → **셋 중 하나에 솔 1~5 한 무더기**(공격 채집 — 친 사람 10초 먼저). 깨지면 납작한 모습(`AltScale`), 게임 3일 뒤 다시 | `EnchantedPotionRoom` 항아리 × 0.7(무릎 높이), 줄기처럼 폰만 막는 상자 |
| `D14_BeeNest` 들벌 둥지 | 반응 소품 | 사과나무와 같은 `Material.FruitTree`(바람 0.5 · 충격 0.3) → `State.Spent`, 덤 `Honey:1-2` 를 밑 1.2 m 안에 | 임시 — 엔진 구 + `MI_Meadow_BeeNest`(Tripo 대기) |
| `D12_Herb` · `D12_Managrass` · `D12_Waterweed` · `D12_Grain` | 채집 셀 점(손) | F → 허브 1~2 · 마나초 1 · 수초 1~2 · 곡물 1~2 | StyleHex 풀 · 덤불(마나초 `MI_Meadow_Managrass` 푸른 풀, 수초 `MI_Meadow_Waterweed`, 밀 `MI_Meadow_DryGrass`) |
| `D34_WakeBeanBush` 야생 깨움콩 덤불 | 채집 셀 점(손) | F → 깨움콩 씨앗 1~2 | StyleHex 덤불 |
| `D35_SaltRock` 소금 바위 | 채집 셀 점(손) | F → 소금 1~2 | StyleHex 작은 바위 + `MI_Meadow_Salt`(흰 결정) |

- 모두 세계 공유 · 게임 3일(Q153). 셀 점은 곁가지 · 돌멩이와 같은 `AGrimHarvestCell`(256 m 셀 · ISM · 거둔 것만 FastArray).
- 점검용 콘솔 변수 `Grim.Dressing.ForceRewardRoll`(개발 · 치트, 기본 −1): 0~1 이면 「하나 고르기」 굴림을 그 값으로 — 0 = 표의 첫 보상(항아리의 솔). 2인 점검이 셋 중 하나를 고정한다.
- 「벌에 쏘임」(곁 4 m 짧은 피해) · 마른 풀 연기를 바람으로 보내 벌을 쫓는 조합(스펙 D14)은 벌 연출이 생길 때 — 지금은 흔들면 바로 꿀.
- **배치**(`Scripts/Dressing/gather_place.py` — 태그 `GatherDress`, `meadow_place.py` 와 따로): 항아리 12(짐수레 3 · 길가 사당 2 · 부유석 폐허 2 · 방앗간 오두막 3 · 봉화 상자 2) · 둥지 3(벌 POI 둘레 큰 나무 줄기 0.7 m · 높이 1.8 m) · 허브 18(탑 연못 동쪽 허브 터 6 + 나무 그늘 12) · 마나초 8(탑 서쪽 연못 둘레 · 탑 개울 물가 2~10 m) · 수초 12(갈대 POI · 같은 연못 · 탑 개울 가장자리 0~2.5 m) · 밀 6(풍차 밀밭 · 작은 농가) · 덤불 6(작은 농가 · 방앗간 오두막 · 밀밭 가) · 소금 바위 6(탑 곶 남서 바닷가 땅 0.4~4.5 m). 탑 둘레 240 m 는 비운다(사과나무 셋만). `GRIM_GATHER_DRY=1` 이면 자리만 골라 `Saved/GatherPlace/report.json` — 맵 담당(마법탑 갈래)에 넘기는 좌표. 2026-12-01 마법탑 갈래가 71 곳을 세웠다(`113b1bbf`, 셀 12).

### 벌목 · 채광 (Q281 — 설계)

사용자 답(12-01): 화면에 「공격으로 친다」 같은 안내를 띄우지 않는다 — 플레이어가 나무 · 바위에 그냥 마법을 쏘면 반응한다. 설계는 제안대로, 실제 연결은 마탑 둘레 새 참나무(마법탑 갈래 `tower_trees.py` — 폴리지 `FT_GrimOak_*`)가 `main` 에 들어온 뒤.
- **채집 셀에 「친다」 점**: `HarvestNodes.csv` 에 `Method`(`Hand` = 지금 F 채집 · `Strike` = 마법으로 친다). `Strike` 점은 F 안내를 띄우지 않고(`GetInteractionOffer` 가 건너뜀) 속성 자극에 반응한다. 셀은 이미 ISM 점 + 거둔 것만 담은 FastArray · 휴면 · 세계 공유 · 3일 재생 · 세이브를 갖췄다 — 나무가 많아도 복제는 친 · 쓰러진 점만(성능 규칙 18 · 20).
- **한 번 칠 때**: 원소별 배율(무속성 기본 공격 · 땅 1.0, 바람 0.25, 물 0)× 세기 ≥ 0.3 이면 친 횟수 +1 · 작은 몫(나무 1 · 껍질 확률)을 맞은 쪽 땅에, `HitsToHarvest` 째에 쓰러지거나 부서지며 큰 몫(나무 4~6 등)을 둘레 3 m 에. 불은 치지 않고 태운다 — 숯 몫 · 그루터기. 친 사람 10초 우선권(지금 공격 채집과 같다), 게임 3일 뒤 그 자리에 다시 선다.
- **어느 점을 맞았나**: 지금 자극(`FGrimElementalStimulus`)에는 맞은 자리가 없다 → `Location`(맞은 점 · 광역은 중심)을 더하고 셀이 그 자리에서 가장 가까운 살아 있는 점(줄기 반경 안)을 고른다. 마법 · 코어 쪽 한 줄 변경이라 연결 때 함께.
- **어떤 나무를 벨 수 있나 — 제안: 표시한 일부만**. 1,246(참나무 · 덤불)을 다 벌목 대상으로 하지 않는다.
  - 이유 ① 폴리지 인스턴스에는 개별 상태가 없다 — 다 베게 하려면 폴리지 인스턴스 → 셀 점 대응을 서버 · 클라이언트에 따로 두거나 폴리지를 지우고 셀로 옮겨야 하는데, 1,246 개를 셀로 옮기면 셀 액터 80 여 개(16 점씩) · 세이브 항목이 늘고, 덤불은 벨 것이 아니다. ② 탑 둘레 숲은 시야 규칙(숲 덩이 · 탑이 보이는 틈)으로 놓였다 — 아무 나무나 쓰러지면 그림이 무너진다.
  - 그래서: 생성기가 **길 가까운 숲 가장자리의 작은 · 중간 참나무**(`Small` · `Mid` 변형) 중 일부를 「벌목」으로 골라 폴리지 대신 `Strike` 셀 점으로 낸다(같은 메시 — 겉으로 구분하지 않는다, 자연스럽게). 마탑 600 m 안 60~120 그루 · 셀당 16 점 이하(셀 4~8 개). 큰 참나무 · 덤불 · 시야 틈을 만드는 나무는 배경 폴리지 그대로.
  - 쓰러진 자리: 처음엔 그 점을 숨기고 먼지 한 번(GameplayCue), 그루터기 메시는 아트가 생기면 덧붙인다.
- 채광(바위 · 광석 — Q125 Megaplants)도 같은 `Strike` 점 — 땅 · 무속성이 잘 듣고 불 · 바람은 안 듣는다.

## 데이터

| 표 · 에셋 | 내용 | 만드는 것 |
|---|---|---|
| `Content/Grimoire/Data/ReactiveProps.csv` | 반응 소품 13 행(D33 사과나무 — 11-30, 변형 셋 · D07 금 간 항아리 · D14 들벌 둥지 — 12-01)(행 = PropId) — 몸 · 상자 · 재질 태그 · 처음 상태 · 바뀐 모습 · 덧붙은 메시 · 이펙트 · 불 · 보상 · 되돌리기 · 움직임 · 도감 | `Scripts/Dressing/make_meadow_tables.py`(값의 정본, CSV 를 손으로 고쳐도 된다) |
| `Content/Grimoire/Data/HarvestNodes.csv` | 채집점 종류(곁가지 셋 · 돌멩이 둘 · 12-01 허브 · 마나초 · 수초 · 밀 · 깨움콩 덤불 · 소금 바위) — 메시 · 아이템 · 개수 · 친 횟수 · 소유 · 재생 · 닿는 거리 | 같은 스크립트 |
| `Content/Grimoire/Data/Journal.csv` | 도감 줄(책장 20 쪽 「들판 일지」 — 잠정, Q157) | 같은 스크립트 |
| `Content/Grimoire/Data/Items.csv` | 새 재료 `WindCotton`(솜씨앗) · `WildPetal`(들꽃잎) · `Ash`(재), 음식 `Apple`(사과 — 11-30) | 손 |
| `Content/Grimoire/Dressing/` | 메시 `SM_Meadow_*` 8(블렌더) · 재질 `M_Meadow_Painted` · `M_Meadow_FloatStone`(WPO — 떠서 돈다) · `M_Meadow_Butterfly`(날갯짓 스프라이트) · `M_Meadow_Puff` · 색만 바꾼 `MI_Meadow_*` · `NS_Meadow_Butterflies` · `NS_Meadow_CottonBurst` · 폴리지 타입 `FT_Meadow_Blossom*`(3) · `FT_Meadow_Flower*`(8) | `art/tools/blender_meadow_kit.py` → `art/tools/make_meadow_textures.py` → `Scripts/Dressing/make_meadow_assets.py` **꽃 색(Q205, 2026-12-01)**: 꽃밭(D27) · 시든 들꽃(D03 — 시든 `MI_Meadow_Wilted` · 핀 `MI_Meadow_Bloom`)은 팩 꽃 재질 대신 자체 `M_GrimFlower` — 아틀라스 위 줄(꽃잎)만 색, 색은 고정(`PetalColor`) 또는 위치 색 지도(`T_GrimFlower_ZoneMap`, `Scripts/Dressing/make_flower_zone_map.py`), `Wilt` 로 마른 색. 값의 정본 `Scripts/Dressing/make_flower_material.py`(`make_meadow_assets.py` 가 부른다) |
| `Content/Grimoire/Environment/FX/EFT_Grim_Ambient` | 환경 이펙트 Effect Type — 거리 컬 60 m · 전체 40 · 시스템당 24 · 멀어지면 끄고 다가오면 다시(성능 규칙 24, [BUG-006](../qa/bugs) 의 환경 몫) | `Scripts/Dressing/make_meadow_assets.py` |

설정(`Config/DefaultGame.ini` 에 섹션이 없으면 기본값): `[/Script/Grimoire.GrimDressingSettings]` — `ReactivePropsCSV` · `HarvestNodesCSV` · `JournalCSV` · `CollectRadius`(220) · `ServerReachSlack`(150) · `PageMilestoneEvery`(5) · `PageMilestoneItem`(ManagrassSeed) · `PageMilestoneCount`(2) · `ResourceRespawnGameDays`(3). 줍기 · 사라짐은 `[/Script/Grimoire.GrimItemSettings]` — `bAutoPickup` · `AutoPickupRadius`(200) · `AutoPickupDelay`(0.6) · `AutoPickupInterval`(0.25) · `OwnerPriorityWindow`(10) · `DropAutoPickupDelay`(3) · `PickupLifetimeGameDays`(1) · `PickupExpireCheckInterval`(5).

에셋은 사 오지 않았다(art-direction 「리소스 만드는 길」): 등잔 · 솜꽃 · 곁가지 · 재 자국 · 장작은 블렌더 스크립트, 나비 · 솜 텍스처는 처음엔 PIL — 2026-12-01(Q204)부터 GPT 그림(codex 이미지, `art/meadow/prompts/butterflies.txt` · `cotton.txt` → `art/tools/make_meadow_cards.py` 가 크로마키를 알파로: 나비 3종 아틀라스 `T_Meadow_Butterflies` — 귤빛부전나비 · 노랑나비 · 푸른 부전나비, 파티클 난수로 칸을 고르고 칸 가운데 축으로 날갯짓, 솜 송이 2 × 2 `T_Meadow_CottonSeed`; 재질만 다시는 `GRIM_MEADOW_CARDS_ONLY=1 make_meadow_assets.py`), 나머지는 이미 쓰던 StyleHex 메시의 색만 바꾼 재질 인스턴스와 `EnchantedPotionRoom`(4 MB) 모닥불 돌 · 종이. Tripo 는 쓰지 않았다(크레딧 0).

### 잠정값(Q151~Q157 — 표에서 바꾼다)

| Q | 지금 넣은 값 | 어디 |
|---|---|---|
| Q151 줍기와 R16 | ✅ 확정 11-30 — 손(F: 곁가지 · 돌멩이 · 책장)은 바로 가방, 공격(마법 · 기본 공격: 솜 · 꽃잎 · 사과 · 마른 풀 밑 돌)은 땅에 떨어지고 2 m 안에 가면 저절로 줍기 | `HarvestNodes.csv` · `ReactiveProps.csv` 의 `Rewards` · `BonusRewards` · `UGrimItemSettings` `AutoPickup*` |
| Q152 모으면 무엇을 | 새 화폐 없이 책장 5 쪽마다 마나초 씨앗 2(제안 확정 2026-11-30 — 잠정. 가방 칸을 주된 보상으로 하는 것은 Q273 ✅ 2026-12-01 확정, 가방 칸 늘리기 기능이 생길 때 바꾼다) | `UGrimDressingSettings` `PageMilestone*` |
| Q153 다시 나기 · 멀티 소유 | ✅ 확정 11-30 — 자원은 게임 3일 뒤(서버 설정) 세계 공유로 다시(`ResetRule=Respawn`), 등잔만 아침에 꺼짐, 책장은 사람별 한 번 | `ResetRule` · `Ownership` · `CollectedBy` · `ResourceRespawnGameDays` |
| Q154 불 번짐 | ✅ 확정 11-30(제안대로) — 마른 풀 8초 · 2.5 m 안 불붙는 것만, 땅 풀밭은 안 탄다. 지금 규칙 그대로(바꾼 것 없음) | `ElementalReactions.csv` `Grass_Ignite` |
| Q155 에셋 | 팩(StyleHex · EnchantedPotionRoom) 먼저, 나머지는 블렌더(확정 2026-11-30 — 별로면 재검토) | 위 표 |
| Q156 마법 흔적 | 떠 있는 돌 14 · 나비 · 솜만(시골 쪽이 많다). 확정 비율(2026-11-30 — 소형 평범 약 6 : 마법 약 4)로 다시 나누는 것은 [초원 꾸밈 — 마법 흔적의 비율](../spec/meadow-dressing#마법-흔적의-비율-q156) · Q272 | 배치 수 |
| Q157 누가 살았나 | 책장 20 쪽 — 탑을 드나들던 길손 · 떠난 농가 · 사냥꾼의 옅은 복선. 이야기 초안 확정(2026-11-30 — [1번 지역 이야기](../spec/world#_1번-지역-이야기-—-초안-q157))에 맞춰 쪽 글을 다시 쓴다(남은 일) | `Journal.csv` |

## 배치 (`Scripts/Dressing/meadow_place.py`)

`L_OpenBeta` 를 열어 지난번 것(태그 `MeadowDress` 액터 · `FT_Meadow_*` 인스턴스)을 걷고, 시드 고정 규칙으로 다시 놓는다(손 배치 없음). 같은 시드면 같은 자리.

- **비우는 곳**: 남쪽 바닷가(해안선 북쪽 20 m · 땅 높이 4 m 아래 — 구간 다각형이 모래까지 들어온다), `dress_openbeta.clear_of` 와 같은 길 · 개울 · 연못 · 랜드마크 · POI · 거점 터 · 측정 자리 + **마법탑 둘레 260 m**(탑 실외 · 앞마당 · 석등 줄은 다른 브랜치가 고치는 중) + 전망대 터(`Pads`) + 맵의 돌담 돌 · 바위 · 통나무 · 블록아웃 소품 · 나무 둥치(폴리지 인스턴스 자리를 읽어 잰다).
- **분포 규칙**(스펙 「4」): 같은 종류의 멈추는 것은 120 m 안에 하나(꽃밭 60 · 책장 70 · 꽃나무 150), 등잔만 줄(굽이 바깥 3~5 개, 9~11 m), 떠 있는 돌은 부유석 쪽으로 갈수록 촘촘하고 옆으로 흔든다(곧은 줄 금지), 색은 구역마다 하나(서쪽 분홍 · 가운데 흰빛 · 동쪽 노랑, 물가 꽃밭만 푸른빛).
- **가르치는 순서**: 바람솜꽃 · 마른 풀 · 들꽃은 탑에서 가까운 쪽부터, 등잔은 탑에서 300~900 m 굽이 — 기획안의 「0~300 m」 띠는 탑 비움(260 m) 때문에 그 바깥으로 밀렸다.
- 끝에 `Saved/MeadowPlace/report.json`(종류별 수 · 자리)을 남긴다. `dress_openbeta.py` · `build_openbeta.py` 로 맵을 다시 만들면 이것도 다시 돌린다.

배치 수(2026-11-18 실행, 기획안 수 그대로): 바람솜꽃 16 · 마른 풀 24 · 목마른 들꽃 12 · 돌 등잔 26(굽이 7 곳) · 나비 18 · 식은 모닥불 10 · 책장 20(넷은 모닥불 곁 — 장면 S1) · 떠 있는 돌 14 · 곁가지 40 · 돌멩이 40(셀 17) · 꽃나무 10 · 꽃 띠 30(폴리지 524). 맵 외부 액터 +157. 처음 규칙(120 m 간격 · 길가 3~12 m · 굽이 18° 이상)으로는 마른 풀 15 · 등잔 3 곳 · 모닥불 8 · 떠 있는 돌 4 라, 마른 풀은 길에서 150 m 까지 · 그래도 모자라면 90 m 간격, 등잔은 굽이 10° 이상 · 탑에서 1 km 까지, 떠 있는 돌은 방향 ±30° 로 넓혔다.

## 콘솔 · 확인

- 콘솔(개발 빌드): `Grim.Meadow Dump` · `Grim.Meadow Spawn <PropId> [앞 cm] [Host|Client|All]` · `Grim.Meadow SpawnCell <Kind> …` · `Grim.Meadow Hit <Element> <세기> [반경] [PropId]` · `Grim.Meadow Dawn` · `Grim.Meadow Interact` · `Grim.Meadow Go <PropId|Cell> [번째] [거리]` · `Grim.Meadow Reload` · `Grim.Journal` — [테스트 치트](../dev/cheats).
- 자동화: `Grimoire.Dressing.Tables`(표 · 에셋 · 보상 문법 · EFT) · `.Rewards` · `.ReactionRules`(규칙표의 다섯 행 + 마른 풀 · 등잔) · `.PropReact`(소품마다 반응 · 보상 · 아침 되돌리기 · 날려 감) · `.InitialOverride`(액터마다 처음 상태 — 켜진 채 시작하는 등잔이 물에 꺼졌다 아침에 다시 켜짐 · 세이브 왕복 · 빈 덮어쓰기) · `.Veil`(바람솜 막 — 처음엔 막고 바람에 걷히면 지나감, 켜진 등잔은 그대로 막음) · `.HarvestRespawn`(공유 · 사람별 · 두 번 · 초 · 게임 3일 · 수집품은 안 남 · 세이브 v2 · v1 왕복) · `.AppleTree`(사용자 예 — 바람 · 충격 → 땅 → 가까이 가면 저절로 → 3일 뒤 · 세이브에서 보상 안 겹침) · `.FirstSources`(Q335 · Q336 — 채집점 여섯 행 · 항아리는 바람에 안 깨지고 기본 공격에 깨져 솔 한 무더기 · 빈 항아리 · 3일 뒤 · 둥지 꿀 1~2) · `Grimoire.Items.AutoPickup`(거리 · 0.6초 · 가까운 사람 · 버린 사람 · 우선권 · 가방 참 · 마스코트 길) · `.PickupExpire`(게임 하루 · 세이브 v2 · v1 · 다른 날) · `.LootPriority`(전리품 — 마지막 일격 · 길들인 생물의 주인 · 환경은 없음) · `.Replication`(복제 · 휴면 설정, 서버 → 클라이언트 콜백으로 셀 모습). 테스트는 `Source/Grimoire/Dressing/Tests/GrimDressingTests.cpp`.
- 2인: `Scripts/Dressing/net_check_meadow.ps1`(리슨 + 클라이언트 — 상태 복제 · 클라이언트 F 채집 · 사람별 책장 · 클라이언트 앞 픽업 저절로 줍기 · 남이 친 열매는 10초 못 줍기 · 아침엔 그대로 · 게임 3일 뒤 재생 · 안 주운 것은 게임 하루 뒤 양쪽에서 사라짐).
- 첫 얻는 곳 2인: `Scripts/Dressing/net_check_gather.ps1 [-Placed]`(`-Placed` = `L_OpenBeta` 에 놓인 것으로 — 스폰 없이 `Grim.Meadow Go <PropId|채집점 종류>` 로 데려간다. 놓인 것끼리 수백 m 라 클라이언트에는 곁의 것만 복제되므로 확인할 곳마다 데려가고, 3일 뒤 검사는 첫 항아리 둘레 50 m 만. 기본은 `L_M1_Sandbox` — 호스트가 기본 공격으로 깬 항아리의 솔은 곁의 클라이언트가 10초 뒤에야 · 호스트가 바람으로 흔든 둥지의 꿀 · 클라이언트가 F 로 허브 · 깨움콩 씨앗 · 소금을 바로 가방에 · 3일 뒤 깨진 항아리가 다시).
- 사과나무 그림: `Scripts/Dressing/shoot_apple.ps1`(실제 벤투스 시전 → 떨어짐 → 걸어가 줍기 → 3일 뒤 — 콘솔로 스폰한 나무).
- 맵에 놓인 사과나무 2인: `Scripts/Dressing/net_check_apple.ps1 [-PropId <행>] [-Nth <째>]`(`L_OpenBeta` — 그 종류 나무를 모두 바람으로 치고 n 째 곁에 클라이언트, 기본 `D33_AppleTree` 0 째 = N1 · 호스트 10 m 밖 바람 → 땅에 사과 · 곁의 클라이언트는 10초 못 줍고 그 뒤 저절로 · 3일 뒤 열매 · 안 주운 사과는 게임 하루 뒤 양쪽에서 사라짐).
- QA 항목: [QA — 초원 꾸밈](../qa/meadow).

## 결과

결과 표 · 스크린숏 · 성능은 [QA — 초원 꾸밈](../qa/meadow).

## 남은 것 · 함정

- 남은 것: 등잔을 켜 두면 검은 개가 피하는 것(D04 의 밤 의미 — 생물 쪽), 2차 묶음(D11 · D13 · D15 · D17~D19 · D22~D24 · D32 — D12 는 12-01 표 · 배치 스크립트)과 장면 S1 · S2 · S5 조립, 나무 · 바위 벌목 · 채광(Q281 — 위 「벌목 · 채광」 설계대로, 마탑 참나무가 `main` 에 들어온 뒤), 비탈의 돌집 터 · 다른 떠난 집에도 사과나무를 둘지(지금 여덟 그루).
- 함정: 팩 풀 · 꽃 메시는 충돌이 없다 — 소품은 보이는 메시에 충돌을 두지 않고 `HitBox`(WorldDynamic, 폰은 겹치기)로 마법 · 비 · 불 번짐을 받는다. 레벨에 놓인 액터는 게임에서 `OnConstruction` 이 다시 돌지 않는다 — 표 값은 `PostInitializeComponents` 에서도 입힌다. `UMaterialEditingLibrary.set_material_instance_*_parameter_value` 가 돌려주는 값은 5.8 에서 믿을 수 없다(늘 False) — 이름이 부모에 있는지로 본다.
