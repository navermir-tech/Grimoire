# 젬냥 동행 — 계약 전 동행 구현

> 기획: [젬냥 동행](../spec/companion)(Q248 · Q260 ~ Q264). 3D · 리깅 · 동작: [젬냥 3D](../art/mascot-3d#rig). 확인: [QA — 젬냥 계약 전 동행](../qa/creatures#젬냥-계약-전-동행-q263-묶음-1).
>
> 코드: `Source/Grimoire/Companion/`. 표: `Content/Grimoire/Data/GemewLines.csv` · `GemewGifts.csv` · `GemewMood.csv`. 설정: `Config/DefaultGame.ini` 의 `[/Script/Grimoire.GrimCompanionSettings]`.
>
> 상태: **묶음 1(오픈 베타 전 — Q263) 구현**, 2026-12-02 브랜치 `claude/gemew-companion-f9e553`. 정식 계약 · 성장 트리(묶음 2)는 계획(출시 뒤).

## 한눈에

| 조각 | 클래스 · 파일 | 하는 일 |
|---|---|---|
| 젬냥 | `AGrimGemew`(`Source/Grimoire/Companion/GrimGemew.h`, 판단 `GrimGemewBrain.cpp`) | 플레이어마다 한 마리 캐릭터. 서버 상태 기계 — 따라오기 · 날기 · 기다려 · 선물 · 알리기 · 곁잠 · 모닥불 · 쓰다듬기 반응. 복제: 상태 · 날기 단계 · 기분 · 몸짓 번호 · 문 물건 · 이름 · 시선 · 말 시각 |
| 주인 몫 | `UGrimCompanionComponent`(`GrimCompanionComponent.h`) | PlayerState 에 런타임으로 붙음(이름 고정 `GrimCompanion`). 세이브(Player 「Companion.Gemew」 — 캐릭터에 묶임) · 첫 만남 · 요청 RPC(쓰다듬기 · 먹이 · 이름 · 기다려 / 따라와) · 대사 Client RPC(주인 연결만) · 자막 |
| 세계 몫 | `UGrimCompanionSubsystem`(`GrimCompanionSubsystem.h`) | 서버: PlayerState 가 생기면 컴포넌트를 붙인다(세이브가 읽기 전에). 그리는 기기: 메시 · 동작 36 을 미리 비동기로 싣는다. 시작 로그에 표 검사 |
| 애님 | `UGrimGemewAnimInstance`(`GrimGemewAnimInstance.h`) | C++ 네이티브 프록시(애님 BP 에셋 없음) — 몸 상태 섞기 + 얼굴 덧칠 + 날개 섞기 + 고개 돌리기 |
| 순수 계산 | `GrimCompanionMath`(`GrimCompanionMath.h`) | 따라오기 · 날기 판단, 말해도 되나 · 대사 고르기, 선물 고르기, 기분 사건 · 주기 · 감정, 쓰다듬기 반응, 이름 다듬기, 튜토리얼 단계 → 만남. 자동화 `Grimoire.Companion.*` |
| 설정 · 표 | `UGrimCompanionSettings`(`GrimCompanionSettings.h`) · `GrimCompanionTypes.h` | 수치 전부 + CSV 셋 읽기 · 검사 |
| 태그 | `GrimCompanionTags.h` | `Companion.Ability.*`(지금 하는 행동) · `Companion.Mood.*`(여덟 감정) — 젬냥 ASC 에 복제 루스 태그(`TagOnly`) |
| 콘솔 | `GrimCompanionDebug.cpp` | `Grim.Gemew.*`(아래 「콘솔 · 확인」) |

### 왜 생물 폰(`AGrimCreature`)을 상속하지 않나

기획은 「젬냥도 생물 폰이고 종 데이터 하나」라고 적었지만, 생물 액터는 **생태계 등록(활성 상한 40) · 조준 대상(Enemy · Creature) · 파크툼 · 길들이기 · 야생 AI · 단일 노드 애님**에 묶여 있다. 상속하면 공용 파일(`Source/Grimoire/Creatures/GrimCreature.h` 등)에 「젬냥이면 빼기」를 여럿 넣어야 하고, 다른 갈래와 같은 파일을 고치게 된다. 그래서 따로 된 `ACharacter` 로 두고, 생물 쪽의 **방식**을 다시 쓴다.

- 세계 생물 상한 40 과 **따로** 한 자리(Q262): 생태계 서브시스템이 젬냥을 모른다 — 4명이면 넷.
- 파크툼 확률 0 · 「잡히지 않는다」: 생물이 아니므로 파크툼 투사체 · 길들이기 대상이 아니다(굴림 자체가 없다). 계약은 묶음 2 의 이야기 사건으로만.
- 파티 · 보관함 · 거점 상자에 세지 않고 넣을 수도 없다 — 그 시스템들은 길들인 `AGrimCreature` 만 다룬다.
- 다시 쓰는 것: 순수 판단 함수 + 서버 상태 기계(생물 AI 와 같은 꼴), 충성도 사건 방식(표만 따로), 채집점 표 · 줍기 우선권 · 저절로 줍기, CSV 읽기(`FGrimDressingData::LoadCSV`), 속성 자극 인터페이스(물만), F 대상 인터페이스.

## 서버 권위 · 멀티

| 무엇 | 누가 바꾸나 | 어떻게 보이나 |
|---|---|---|
| 만들기 · 위치 · 상태 · 날기 · 기분 · 유대 · 선물 · 이름 | 서버(`AGrimGemew` · `UGrimCompanionComponent`) | 복제 — 캐릭터 이동, 상태 enum, 기분 태그 |
| 쓰다듬기 · 먹이 · 이름 · 기다려 / 따라와 | 클라이언트는 **요청만** — `Server_Command` · `Server_Feed` · `Server_SetName`, F(쓰다듬기)는 가방의 `Server_Interact` → `AGrimGemew::Interact` | 서버가 반응을 정해 몸짓 번호로 |
| 표정 · 결정 빛 · 몸짓 · 고개 돌리기 · 입 움직임 | 각 기기가 복제된 상태 · 태그 · 번호를 보고 낸다(연출을 RPC 로 뿌리지 않는다 — 네트워크 규칙) | 모두에게 |
| 대사 · 자막 · 목소리 | 서버가 고르고 **주인 연결로만** `Client_Line`(리슨 호스트면 바로) | 주인 기기에만. 남에게는 말 없는 소리(입 움직임 + 자리표시 소리)만 |
| 선물 | 서버가 주인 발치에 픽업 + 주인만 줍는 우선권(`OwnerOnlySeconds`) + 그 뒤 사라짐 | 모두에게 보이지만 주인만 줍는다 |

- **플레이어마다 한 마리, 캐릭터에 묶임**: 기록(`FGrimGemewRecord`)이 Player 세이브에 있어 다른 사람 세계에도 따라간다. 주인이 나가면 젬냥도 사라진다(`EndPlay`).
- **주인만 돕는다**: 선물은 주인 발치 · 주인 우선권, 알리기 대사는 주인 기기만, 쓰다듬기는 주인만 받아 준다(남은 피한다 — 묶음 2 에서 파티 친구 허락).
- 남의 젬냥: 보이고(이름표 · 결정 빛 · 몸짓), 말 없는 소리를 듣고, F 로 쓰다듬으려 하면 폴짝 비켜난다.

## 상태

`EGrimGemewState`(복제) — 서버 판단은 `ThinkSeconds`(0.25 초) 타이머, 이동 입력만 서버 틱.

| 상태 | 하는 일 | 몸 동작 | 태그 |
|---|---|---|---|
| `FirstNight` | 튜토리얼 첫 밤 모닥불 건너편에 웅크림(따라오지 않음) | `SleepCurl` | `Companion.Ability.Campfire` |
| `Follow` | 따라오기(아래). 선물 시각 · 모닥불 곁 · 쓰다듬기 멈춤을 여기서 본다 | 걷기 · 뛰기 · 가만히(오래 서면 앉기) · 날기 | `.Follow` |
| `Wait` | 「기다려」 — 그 자리에서 잔다. 오래(`AloneSeconds`) 혼자 두고 돌아오면 등 돌린 채 한마디 | `SleepCurl` | `.Wait` |
| `GiftGo` → `GiftPick` → `GiftReturn` → `GiftDrop` | 선물(아래) | 걷기 → `FetchPick` → `FetchCarry` → `FetchDrop` | `.Gift` + `.Follow` |
| `SleepBelly` → `WakeUp` | 곁잠 — 주인이 누운 침대 위 → 깨면 내려옴 | `SleepBelly` → `Land` | `.SleepTogether` |
| `Campfire` | 주인이 불 곁에 `CampfireIdleSeconds` 가만히 있으면 불 곁에 웅크림 | `SleepCurl` | `.Campfire` |
| `Dodge` | 남이 쓰다듬으려 함 → 폴짝 비켜남 | `Startle` | `.Pet` |

날기 단계 `EGrimGemewFly`(복제): `TakeOff` → `Forward` · `Hover` · `Glide` → `Land`. 날 때는 `Companion.Ability.Fly` 를 함께 단다.

### 따라오기 · 날기 (#rig-fly 「언제 나나」)

`GrimCompanionMath::DecideFollowMove` — 입력: 목표까지 수평 거리 · 높이 차 · 떨어지는 시간 · 물 · 막힌 시간 · 움직이는 중, 그리고 날아 따라가기 몫(주인이 움직인 · 멈춘 시간과 옮긴 거리 · 날던 · 땅에 있던 시간 · 머리 위 천장 · 싸움 · 물고 있나).

| 우선 | 조건 | 결과 |
|---|---|---|
| 1 | `TeleportDistance`(40 m) 넘음 · `TeleportStuckSeconds` 넘게 막힘 | 주인 뒤로 옮김 |
| 2 | 주인이 `OwnerFallGlideSeconds` 넘게 떨어짐 · 주인이 `GlideDownHeight` 넘게 아래 | 따라 **활공**(뛰어오르기 없이 바로) |
| 3 | 젬냥 아래 · 주인이 물(물 볼륨 `bWaterVolume`) | **물 위를 낮게 떠서**(멈춰 있어도 떠 있음) |
| 4 | 주인이 `MaxStepUp`(1 m) 넘게 위 | 뛰어오르기 → **앞으로 날기** → 내려앉기 |
| 5 | **날아 따라가기**(`Escort`, 아래 「속도 사다리 · 날아 따라가기」) — 머리 위 `CeilingCheck` 안이 막히지 않았을 때만 | 뜸 · 맴돎 · 날아 따라감 |
| 6 | 멈춤 거리 안(움직이는 중이면 `StopDistance`, 서 있으면 `StartDistance` — 머뭇거림 막기) | 선다 |
| 7 | 걸어서 `BlockedFlySeconds` 넘게 못 나감(낮은 담 · 바위) | 날아 넘는다(걸린 자리보다 2.5 m 위까지) |
| 8 | 나머지 — 남은 거리(멈춤 거리 밖) | `WalkRemaining`(40) 안 한 발씩 걷기 · `TrotRemaining`(350) 안 트롯 · 넘으면 갤럽 |

#### 속도 사다리 · 날아 따라가기 (Q360 · Q362 · Q369)

젬냥 다리(엉덩이 높이 22 cm)로 낼 수 있는 땅 속도는 재생 배율 1 · 발 안 밀림 기준으로 걷기 ≤ 31 · 트롯 86 ~ 120 · 갤럽 180 ~ 240 cm/s 다(리깅 세션 측정 — 공유 노트 `gemew-s1/speed-ladder.md`). 플레이어는 걷기 500 · 달리기 800 이라 **발로는 못 따라간다 → 주인이 움직이는 동안은 날아서 따라간다**([Q369](../spec/decisions#q369) — 2026-12-02 사용자 확정 「날아서 따라감」).

| 걸음 | 이동 속도(ini `Follow`) | 애님 | 애님 땅 속도(`DA_Gemew_Body`) | 언제 |
|---|---|---|---|---|
| 한 발씩 걷기 | `WalkSpeed` 28(재생 배율 1.27) | `Walk` | `WalkAnimSpeed` 22 | 곁 자리 잡기 · 마지막 몇 발 |
| 트롯 | `TrotSpeed` 105 | `Trot`(리깅 795fe021 에서 새로) | `TrotAnimSpeed` 100 | 다가가기 · 짧게 몇 걸음 따라붙기 |
| 갤럽 | `RunSpeed` 200 | `Run` | `RunAnimSpeed` 204 | 멀리 떨어진 땅 · 실내 |
| 나르기 | `CarrySpeed` 18 | `FetchCarry` | `CarryAnimSpeed` 18 | 물고 마지막 몇 발 |
| 날아 따라가기 | 주인 속도 + 남은 거리 × `EscortCatchUpPerCm` → `EscortMinSpeed` 120 ~ `FlyMaxSpeed` 950 | `FlyForward` · `Hover` | 날갯짓 박자 = 속도 / `FlyAnimSpeed` 800(0.81 ~ 1.19 배 — 800 cm/s 에 4.5 Hz) | 주인이 움직이는 동안 · 먼 목표 |

- 애님은 실제 속도로 고른다(`GrimCompanionMath::PickGaitAnim`) — 트롯은 45 부터(내려올 때 33), 갤럽은 150 부터(내려올 때 138). 문턱은 빈 속도대(31 ~ 86 · 120 ~ 180) 안에 있어 목표 속도에서는 깜빡이지 않고, 재생 배율은 `MinGaitRate` 0.75 ~ `MaxGaitRate` 1.33 로 자른다(가감속 중에만 1 에서 벗어남). 걸음끼리 바뀔 때는 같은 주기 위상에서 이어 받는다.
- **걷기 출발 · 멈춤 · 제자리 돌기**(`GrimGemewStep.cpp` — 서버): 동작과 **같은 루트 곡선**(`DA_Gemew_Body` 의 `RootMotion` — 원본 `art/mascot/gemew_root_motion.py`)대로 액터를 밀고 돌려 디딘 발이 땅에서 안 미끄러진다. 출발은 끝나면 걷기를 그 위상(`WalkStartEndPhase`)에서 잇고, 멈춤은 걷던 발이 디딤 두 위상 중 다음 것에 올 때까지 걷다가 멈춤 동작으로 들어간다. 걷기보다 빨리 가야 하거나(트롯 · 날기) 땅을 떠나면 끝까지 기다리지 않는다. 서서 방향을 `TurnInPlaceMinYaw` 20° 넘게 바꾸면 제자리 돌기 동작으로 돈다. 동작은 30 · 60 · 90° 셋이고 돌 각에 가까운 것을 조금 늘이거나 줄여 쓴다 — 90° 하나를 줄여 쓰면 46° 돌 때 5 cm, 45° 틀어진 채 바로 걸으면 14 cm 쓸렸다. 액터 원점은 엉덩이 뒤라 **몸 가운데(`TurnPivotX` 15.3 cm 앞)를 축으로** 돈다 — 원점을 축으로 돌리면 앞발이 9 cm 쓸렸다. 마지막 40 cm 만 걷기(`WalkRemaining`)라 출발 동작은 짧게 옮길 때만 나온다 — 멀리 갈 때는 트롯으로 바로 시작한다. **뛰어오르기**는 웅크려 박차는 `TakeOffPushSeconds` 0.33 초 동안 제자리에 있다가 뜨고, **내려앉기**는 서 있으면 동작이 끝날 때까지 이어 튼다. 걷기 위상은 젬냥을 그리는 동안만 애님에서 읽고, 방장 화면 밖(애님이 멈춤) · 전용 서버는 시간으로 센다.
- **앉기 ↔ 서기**: 서 있은 지 `SitAfterSeconds` 10 초가 지나면 앉는다. 앉고 설 때 뒷발을 한 발씩 떼어 옮기는 `SitDown` · `SitUp`(0.75 초)을 끼운다 — 자세를 섞기만 하면 뒷발이 9 cm 쓸렸다. 앉아 있다가 걸어야 하면 서버가 `Rise` 단계로 먼저 일어선 뒤 걷는다(날거나 뛰어야 하면 기다리지 않는다). 쓰다듬는 동안(`PurrUntil`)도 앉은 것으로 친다.
- **런타임 꼬리**(`GrimGemewTail.*` — 이 기기에서만, 복제 · 판정 없음): 구운 동작 위에 꼬리 12 마디를 용수철로 더 휜다. 돌기 시작에 반대쪽으로 한 번 휘두르고 도는 동안 안쪽으로 버티며, 급정지에는 들리고 출발에는 내려간다. 날다 돌면 몸도 기운다. 값은 모두 `DA_Gemew_Body` 의 `TailDynamics`(휨 한도 좌우 35 · 위 25 · 아래 8°는 걷기 · 달리기 기준, 동작마다 세기 `ClipWeights`). 꼬리를 땅에 두는 동작(앉기 · 잠 · 물기)과 꼬리가 이미 구워진 동작(출발 · 멈춤 · 돌기)은 세기 0. 끄고 견주기: `Grim.Gemew.Tail 0`. 순수 계산은 `Grimoire.Companion.Math.Tail` 이 지킨다.
- **뜨기**: 주인 땅 속도(0.25 초 평활)가 `OwnerMoveSpeed` 240 넘게 `FlyAfterOwnerMoveSeconds` 0.5 초 이어지고 그동안 `ShortMoveDistance` 250 cm 넘게 옮겼을 때 — 짧게 몇 걸음은 뜨지 않고 트롯 · 갤럽으로 따라붙는다. 목표가 `FlyDistance` 500 넘게 멀면 주인이 서 있어도 뜬다. 내려앉은 뒤 `MinGroundSeconds` 1 초는 다시 뜨지 않는다(멀면 무시).
- **날기**: 높이 `EscortHeight` 70(캡슐 바닥 — 애님 뿌리 60 이 더해져 주인 어깨 옆 뒤, 싸움 중 `CombatEscortHeight` 130). 곁 자리 가까이에서 주인이 걷지 않으면 맴돌기(`Hover`).
- **내려앉기**: 주인이 `OwnerStillSpeed` 40 아래로 `LandAfterOwnerStillSeconds` 1.8 초 머물고 목표가 `EscortLandDistance` 250 안이면. `DescendAfterOwnerStillSeconds` 0.9 초부터 높이를 낮춰 착지를 짧게 한다. 뜬 뒤 `MinFlySeconds` 2.5 초는 내리지 않는다. 내려앉는 동안(`Land`)은 걷지 않고, 끝나면 걸음으로 이어진다.
- **예외**: 머리 위 `CeilingCheck` 220 cm 안이 막히면(실내 · 낮은 천장) 뜨지 않고, 날던 중이면 내린다(턱 · 막힘 날기는 그대로) — 멀어지면 전처럼 카메라 밖 순간 이동. **싸움 중**엔 내려앉지 않고 높이 맴돈다(선물은 그대로 싸움 중엔 시작 안 함). **물어 오기**: 선물 자리가 멀면 날아가 내려앉아 물고, 돌아올 때 주인 앞 `CarryFlyDistance` 120 cm 넘게 멀면 문 채 날아 와서 내려 걸어 온다(땅에서 다시 뜨는 문턱은 200 — 경계에서 뜨고 내리기 반복 막기). 물 · 떨어짐 · 턱(위 표 2 ~ 4)이 먼저다.
- 끄기: `bEscortEnabled=False` 면 땅 걸음만(갤럽 + 멀면 순간 이동).
- 복제: 날기 단계 `Fly` · 문 물건은 이미 복제, 속도는 캐릭터 이동 복제 — 남의 기기 애님도 같은 문턱으로 같은 걸음 · 날기. 메시 자리 · 방향은 몸을 붙일 때 `CacheInitialMeshOffset` 으로 알린다 — 빠뜨리면 손님 화면에서만 옆으로 돌고 뜬다.

- 반가움 · 놀람(`Greet` · `Startle` 몸짓)엔 땅에서 `EmoteHoverSeconds` 떠 있다가 내려앉는다(동작 안의 뿌리 높이로 — 캡슐은 그대로).
- 젬냥 자신이 높은 턱에서 미끄러지면(아래로 3.5 m/s 넘게) 바로 활공으로 바꾼다.
- 따라 설 자리는 주인 뒤 옆(`FollowOffset`), 멈췄다 다시 갈 때만 옆을 정한다. 캡슐은 폰 · 카메라 채널을 무시 — 주인 길을 막지 않는다.
- 내비 메시 없이 곧게 간다(생물 AI 와 같음). 막히면 날고, 그래도 막히면 옮긴다.

### 선물 물어 오기 (Q260 ①)

1. `Follow` 에서 `NextGiftTime`(240 ~ 420 초, 첫 선물은 만난 뒤 96 ~ 168 초)이 되고 싸움 중이 아니면 시작. **기분과 상관없다**(Q264).
2. 주인 둘레 `SearchRadius`(25 m)의 채집점 중 **주인이 아직 거두지 않은** 점 하나를 무작위로 고른다(`AGrimHarvestCell::IsHarvestedFor`). 채집점은 **비우지 않는다** — 따로 굴린다.
3. `GrimCompanionMath::ChooseGift`: 채집점 표(`HarvestNodes.csv`)의 그 점 `Item` 무게 `HarvestGiftWeight`(80) + 젬냥 선물 표(`GemewGifts.csv`)의 드문 것(`Rare`) · 먹을 것(`Food` — 주인 배고픔이 `HungryRatio` 아래면 `HungryFoodScale` 배) · 채집점이 없을 때만 대신할 것(`Fallback`).
4. 채집점(없으면 6 ~ 10 m 덤불 속)으로 가서 물고(`FetchPick` 중간에 `CarriedItem` — 각 기기가 입 소켓 `mouth_socket` 에 기본 도형 + 표 색을 붙인다) 주인 앞으로 돌아와 내려놓는다.
5. 내려놓기: `UGrimItemStatics::SpawnPickup` + `SetOwnerPriority(주인, OwnerOnlySeconds 20)` + 수명 20.5 초. 주인이 가까우면 저절로 줍기(Q151)가 가방에 넣고, **가방이 가득이면 발치에 남는다**(「가방이 찼다」 한 번). 20 초 뒤 사라진다. 주인이 받으면 기분 사건 `GiftGiven`.
6. 한마디(`Gift` — 서운하면 「(등 돌린 채) …거기 둔다.」).

### 알리기 — 목소리 (Q260 ②)

`Scan`(1 초) — 한 번에 하나, 위에서부터.

| 차례 | 무엇 | 언제 | 갈래 · 기분 사건 |
|---|---|---|---|
| ① | 적대 생물(`IGrimTargetable` 종류 Enemy, `DangerRadius` 22 m) | **늘**(싸움 중에도) | `DangerCreature` · `Danger`(청록) |
| ② | 위험 날씨(뇌우 · 눈 · 모래폭풍)가 섞이기 시작함(`WeatherWeight` 0.15) | 늘 | `DangerWeather` · `Danger` |
| ③ | 처음 보는 생물(기록 `SeenSpecies` 에 없는 종, `DiscoveryRadius` 14 m) | 따라오는 중 · 싸움 아님 | `FoundCreature` · `Discovery`(연초록) |
| ④ | 숨은 것 — 주인이 아직 찾지 않은 작은 흥미지점(도감 줄이 있는 반응 소품) | 〃 | `FoundHidden` · `Discovery` |
| ⑤ | 채집물 — 주인이 아직 안 거둔 채집점 | 〃 | `FoundHarvest` · `Discovery` |

- **방향**: 시선(`LookTarget` · `LookUntil` 복제 → 애님이 목 · 머리를 그쪽으로), 귀(알리기 몸짓 · 경계 표정), 결정 빛(기분 색). **무엇**: 대사(주인 기기).
- 같은 대상은 `SameTargetSeconds`(180 초) 안에 다시 알리지 않는다. 갈래마다 쉬는 시간은 대사 표의 `CooldownSeconds`.
- 말 규칙(`GrimCompanionMath::CanSpeak`): 싸움 중엔 위험 종류만, **NPC 대화 창 · 컷신(시네마틱 모드) 중엔 주인 기기가 말하지 않는다**(`UGrimCompanionComponent::IsSpeechBlockedLocal` — `AGrimTowerNPC::IsConversationOpen`). 몸짓 · 시선 · 결정 빛은 그래도 한다.

### 대사 · 목소리 (Q330 미결)

- 대사 표 `GemewLines.csv`: `Branch`(갈래) · `Kind`(`Talk` · `Discovery` · `Danger`) · `Variant` · `Mood`(비면 아무 기분) · `Text`(자막) · `Voice`(사운드 경로 — **비어 있음**) · `CooldownSeconds`(갈래마다 같아야 — 검사). 고르기: 기분이 맞는 줄 > 기분 없는 줄, 바로 앞 변형은 빼고 무작위.
- 지금은 **톤 견본** 40 줄(갈래 19). 녹음 · TTS 방식은 정하지 않았다(Q330) — 외부 TTS 서비스 · 계정 · 키는 쓰지 않는다. `Voice` 가 채워지면 주인 기기가 2D 로 튼다.
- 사용자 답(2026-12-02): 목소리는 **사용자 본인 목소리(전직 성우)를 가공**해 만들고, 주인에게만 들리며 남에게는 가끔 「냥냥」만. 길 견줌(로컬 복제 TTS · 클라우드 · 직접 녹음 · 섞기) · 라이선스 · 이 PC(AMD)에서 되나 · 녹음 안내 · 넣는 길은 [젬냥 목소리 — 내 목소리로 만들기(조사)](../dev/gemew-voice).
- 자막: 주인 기기 화면 아래 가운데(Slate — 「이름: 대사」, `SubtitleBaseSeconds` + 글자 × `SubtitleSecondsPerChar`). 자막을 끄는 설정은 아직 없다(옵션 화면 몫).
- 말 없는 소리: 남의 기기에서 말할 때 `Talk` — **같은 젬냥은 `OthersTalkSoundSeconds` 20 초에 한 번만**(Q330 「다른 사람에게는 가끔 냥냥」 — 그 사이 말은 거름), 몸짓에 `Purr` · `Hmph` · `Hiss` · `Chirp` · `Shake` — 설정 `NonVerbalSounds`(종류 → 사운드) **자리표시**(비어 있으면 로그 한 줄만).

### 기분 · 유대 — 연출만 (Q264)

- **충성도 사건 방식을 표만 따로** 다시 쓴다: `GemewMood.csv` 한 줄 = 사건(감정 · 세기 · 기분 값 변화 · 유대 변화 · 쉬는 시간 · 하루 횟수). 서버 5 초 주기(`TickMoodServer`)가 감정 세기를 줄이고 기분 값을 쉬는 값 쪽으로 돌린다.
- 보일 감정(`ResolveMood`): 사건 감정(세기 > 0.05) > 졸림(밤 22 ~ 5시 · 할 일 없음) > 바탕(기분 값 < 25 서운함 · > 85 기쁨 · 나머지 평온). 0 이 되어도 떠나지 않는다.
- 유대: 쌓이기만 한다(음수 변화는 무시) — 함께 지낸 날 · 선물 받기 · 곁잠 · 이름 · 쓰다듬기. 묶음 2(계약 이야기 3막 문턱 · 성장 경험치)에서 쓴다.
- 기분이 바꾸는 것: **표정 · 결정 빛 · 몸짓 · 대사 고르기만**. 선물 · 알리기 빈도에는 닿지 않는다.
- 쓰다듬기(F 짧게 — 주인은 아래 「조작」): 주인 — 하루 `PetsPerDay`(5) 번까지 좋아함(골골 · 애정), 넘으면 「그만. 털 망가져.」(연출만). 남 — 피함. 먹이(`Server_Feed`): 가방의 음식 하나, `FavoriteFoods` 면 `FedFavorite`.
- 젖음: 비(지붕 밖, 비 양 > 0.3) · 물 자극(아쿠엘) → `Wet` 사건 · 털 털기(날갯짓) · 투덜. 새 규칙 없음(속성 상태 반응표는 건드리지 않는다).

### 곁잠 · 모닥불 — 연출만 (Q260 ④)

- 주인 ASC 에 `Status.Sleeping` 이 `ClimbDelay` 넘게 있고 주인 곁 `BedSearchRadius` 안에 침대 · 침낭이 있으면 **누운 주인의 가슴 위**(잠 자세 서브시스템 `UGrimSleepPoseSubsystem::GetChestTransform` — 가슴 뼈 `spine_05` + `ChestOffset`(발 쪽 36 cm — 얼굴을 덮지 않게 가슴 가운데로), 머리를 주인 머리 쪽으로)로 올라가 `SleepBelly`(Q354). 잠 자세가 꺼져 있으면 예전처럼 매트리스 위 가운데(`BellyOffset`). 침대 없이 그 자리에서 잔 것(개발 콘솔)이면 올라가지 않는다. **주인이 누운 침대에만**(다른 사람 침대는 그 주인의 젬냥 몫).
- 깨면(`Status.Sleeping` 이 빠지면) 침대 옆(부활 자리)으로 내려와 `WakeUp`(`Land` 동작 — 기지개 동작은 아직 없음, 아래 「남은 것」), 「흐아암. …더 자도 되는데.」. 배 위가 아니었으면(따라오던 중) 아침 인사(`Morning` + 반가움).
- **눕는 자세 · 잠 카메라(Q354)**: 플레이어가 침대 · 침낭에 누우면 몸이 침대 길이로 눕고 위에서 비스듬히 가슴을 내려다보는 잠 카메라로 바뀐다 — [생존 「잠 자세 · 잠 카메라」](survival#잠-자세-·-잠-카메라-q354). **눕는 애님은 임시**(동작 애셋 없이 기준 자세에서 뼈 몇 개만 돌린 간단한 누운 자세 — 팔을 몸 옆에 · 한 손은 가슴께 · 무릎 조금 굽힘 · 고개 조금 옆). 지금 게임은 3인칭만이라 1인칭 분기는 없다. 젬냥은 액터를 붙이지 않고 그 자리에 둔다(붙이면 깰 때 몸이 다시 서는 한 틱 동안 끌려 올라간다).
- 모닥불: 주인 `CampfireRadius`(4.5 m) 안 불붙은 모닥불(`AGrimCampfire` 의 `State.Burning`) + 주인이 `CampfireIdleSeconds` 가만히 → 불 곁(`CampfireDistance`)에 멈추고, 돌고, 웅크림. 웅크리면 얼굴이 몸 뒤로 말리므로 몸을 `SleepCurlFaceYaw` 180° 돌려 얼굴이 불 쪽에 오게 눕는다. 주인이 움직이면 다시 따라온다. 피곤함 · 체온 효과 없음.

### 조작 — 주인 기기 (Q356)

`FGrimCompanionControls`(`Source/Grimoire/Companion/GrimCompanionControls.h` — UObject 아님, 동행 컴포넌트가 주인 기기에서만 만든다). 요청은 모두 컴포넌트의 서버 RPC.

- **F 짧게 = 쓰다듬기, F 길게(`MenuHoldSeconds` 0.4 초) = 동행 원형 메뉴**: 위 쓰다듬기 · 오른쪽 기다려 / 따라와(지금 상태의 반대) · 아래 먹이 · 왼쪽 이름. 메뉴가 떠 있는 동안 시점이 멈추고(`SetIgnoreLookInput`) 마우스를 그 쪽으로 밀면(`MenuDeadZone` 25) 칸이 밝아지며, F 를 떼면 한다. 1 ~ 4 키로 바로 고를 수도 있다. 가운데에서 떼면 닫힘.
- <a id="interact-priority"></a>**F 안내 우선순위(12-10)**: F 대상(`IGrimInteractable`)의 제안 `FGrimInteractionOffer` 에 `Priority` 가 있다 — 세계 물건(상자 · 문 · 채집물 · 소품)은 0, 젬냥 쓰다듬기는 `PetInteractPriority`(DefaultGame.ini, 기본 -1). `UGrimInteractableSubsystem::FindBest` 는 **우선순위가 높은 것 중 가장 가까운 것**을 고른다(`IsPreferred`). 그래서 바로 옆을 따라오는 젬냥이 더 가까워도 상자 · 문이 닿는 거리 안이면 그쪽 안내가 뜨고, 다른 안내가 없을 때만 「젬냥 쓰다듬기」가 뜬다. 고르기는 누르는 기기에서 하고 서버는 고른 대상의 `Interact` 가 자기 제안(거리)을 다시 검사한다 — 서버 권위는 전과 같다. 까닭: 탑 문턱 받침 상자 앞에서 F 가 젬냥을 쓰다듬음([탑 문턱](../dev/tower-poi)). 자동화 `Grimoire.Interaction.Priority` · `Grimoire.Interaction.ChestVsPet`, QA-GEM-014.
- F 가 젬냥을 가리킬 때만 잡는다 — 가방 위젯과 같은 차례(주울 것 → 냄비 → F 대상 중 우선순위 · 거리로 고른 것)로 다시 골라 보고, 가방 · 창이 커서를 띄웠으면 손대지 않는다. 가방 위젯의 F(누르는 순간 `Server_Interact`)는 **주인 젬냥이면 서버에서 건너뛴다**(`AGrimGemew::Interact`) — 그러지 않으면 길게 눌러도 쓰다듬어진다. 남의 젬냥은 예전처럼 F 로 바로(피함).
- 먹이: 가방에서 `FavoriteFoods` 차례로, 없으면 가방 앞쪽의 음식. 없으면 「가방에 줄 먹이가 없다.」 안내.
- 이름 창: 글 입력(`MaxNameLength` 글자) · 「정하기」(Enter) · 「나중에」 — 여는 동안 UI 입력 · 커서, 닫으면 게임 입력. 「나중에」면 「이름은 젬냥 곁에서 F 를 길게 눌러 언제든 지을 수 있다.」. 첫 아침에 서버가 `Client_NamePrompt` 로 청하고, 메뉴 「이름」으로 언제든. 창이 떠 있는 동안 사람은 움직일 수 없다(키가 글 칸으로 간다 — 일부러 그렇다, 단추 · Enter 로 닫는다). 각본 실행 `Grim.Play.Run` 은 걷기 전에 사람처럼 「나중에」를 누른다([QA 절차](../dev/qa)).
- 그리지 않는 기기(-nullrhi 점검)는 위젯 없이 같은 길을 탄다 — 점검은 `Grim.Gemew.Hold` · `Grim.Gemew.NameWindow`.

### 첫 만남 (Q248)

- 퀘스트 컴포넌트의 단계 사건(`UGrimQuestComponent::OnNotice` — `StepStarted`)을 받는다: `MeetQuestId`(Tutorial) `AppearStep`(20 — 모닥불 피우기)에 모닥불(태그 `Tut_Campfire`) 건너편에 `FirstNight` 로 나타나고, `FollowStep`(22 — 아침)에 반가움 + 「…뭘 봐. 아침이야.」로 따라오기 시작. 20 을 건너뛰고 22 가 오면 그때 나타나 바로 따라온다.
- 이름 짓기: 따라오기 시작할 때(첫 아침) 주인 기기에 **이름 창**(아래 「조작」 — Q356). 요청 `Server_SetName` → 이름표(머리 위, 화면 공간 위젯) · 세이브.
- 튜토리얼을 이미 끝냈거나 튜토리얼이 없는 맵: 만나지 않은 플레이어는 **다음 잠에서 깬 아침**에 만난다(`bMeetOnWakeIfNoTutorial` — Q352 확정).

## 애님 (C++ — #rig-plan 의 `ABP_Gemew` 자리)

`UGrimGemewAnimInstance` + `FGrimGemewAnimProxy`: 그래프 없이 프록시의 `Evaluate` 가 동작을 직접 뽑아 섞는다(애님 BP 에셋 없음). **메시 · 동작 · 소켓 · 메시 자리 · 동작 속도는 몸 DataAsset `DA_Gemew_Body`(`UGrimGemewBody` — `Source/Grimoire/Companion/GrimGemewBody.h`)** 가 가리킨다 — 코드는 에셋 경로 · 이름을 모르고 「동작 자리 이름(Idle · Walk · … · SitDown 36) → 시퀀스」 표만 본다. 리깅 · 동작이 다시 들어와도(리깅 품질 세션 — 뼈 이름 · 위계는 그대로) 같은 이름이면 그대로 맞고, 이름 · 폴더가 바뀌면 `Scripts/Companion/make_gemew_body.py` 의 경로만 고쳐 다시 돌린다. 설정은 `Body` 한 줄.

| 층 | 무엇 | 뼈 |
|---|---|---|
| 몸 | 상태 · 날기 단계 · 몸짓 · 속도 → 동작 하나(0.2 초 교차 섞기). 걷기 · 트롯 · 갤럽 · 나르기는 실제 속도로 고르고(문턱 머뭇거림) 재생 배율 = 속도 ÷ 몸 DataAsset 의 애님 땅 속도(`WalkAnimSpeed` 22 · `TrotAnimSpeed` 100 · `RunAnimSpeed` 204 · `CarryAnimSpeed` 18 — 0.75 ~ 1.33 배로 자름), 걸음끼리 바뀔 때는 주기 위상을 이어 받음. 앞으로 날기는 날갯짓 박자 = 속도 ÷ `FlyAnimSpeed` 800(0.81 ~ 1.19 배 — 650 → 3.7 Hz · 950 → 5.3 Hz 꼴, 활공 · 떠 있기 · 뛰어오르기 · 내려앉기는 1) — 위 「속도 사다리」 | 모두 |
| 얼굴 — 감정 | 기쁨 · 애정 = `MouthSmile`, 호기심 · 경계 = `Alert` 귀 · 눈, 놀람 = `Startle`, 서운함 = `Sulk` 귀 · 눈(고정 시각), 졸림 · 애정 = 눈꺼풀 반 | 입 · 눈꺼풀 · 귀 |
| 얼굴 — 깜빡임 · 말하기 | 2.5 ~ 6 초마다 `Blink`, 말하는 동안 `Talk`(턱 · 입꼬리 · 볼) | 눈꺼풀 · 입 |
| 날개 | 펴기(경계 · 놀람 · 호기심 — `Alert` 1.4 초 자세) · 날갯짓 한 번(털 털기 · 반가움) | `wing*` |
| 고개 | 알릴 때 그쪽으로(좌우 ±75° · 위아래 −25 ~ 35°, 목 40 % · 머리 60 %) | `spine_010` · `spine_011`(몸 DataAsset) |

- 메시: 몸 DataAsset 의 `Mesh`(`SK_Gemew`) · `MeshRotation`(머리가 액터 +X) · 입 소켓 `MouthSocket` · 고개 뼈 `NeckBone` · `HeadBone`, 캡슐 반지름 22 · 반높이 24(설정). 동작 안에 날기 뿌리 높이가 있어 고정 경계를 1.8 배로.
- 안 그려지면 뼈 계산을 안 하고(`OnlyTickPoseWhenRendered`) 멀면 듬성듬성(URO). 그리지 않는 프로세스(-nullrhi 점검 · 전용 서버)는 메시 · 애님을 싣지 않는다.
- **털 재질은 양면 + 뒷면 노멀을 뒤집지 않음**(`M_Gemew_Body_S` 의 `TwoSidedSign` 곱): 털 다발 밑면이 한 면 재질에선 구멍으로, 보통 양면에선 새까만 점으로 보였다. 몸 노멀을 매끄러운 대리 메시에서 바깥 방향으로 옮겨 온 탓이다. 다발끼리 드리우는 가는 그림자는 남는다.
- 꼬리 털 카드는 이번 범위 밖(사용자 확인 뒤).
- **결정 빛(Q355)**: 기분이 바뀌면 `CrystalColorParameter`(`CrystalGlow`) 벡터를 몸 재질의 다이내믹 인스턴스에 칠한다(감정 여덟 색 `CrystalColors`). 결정 고리 · 매달린 구슬은 색 텍스처에만 그려져 있고(마스크 · 버텍스 색 없음, 털은 떨어진 다발 8천여 개) 메시는 리깅 세션 몫이라 **마스크 텍스처를 따로 굽는다**: `Scripts/Companion/bake_gemew_crystal_mask.py` 가 블렌더로 원본 glb 를 읽기만 해서 목 둘레 면 가운데 **거칠기(ORM G)가 0.5 아래인 면**(결정은 0.3 ~ 0.45, 털은 0.7 ~ 0.9)을 UV 로 그려 `T_Gemew_CrystalMask`(R = 결정, G = 둘레로 넓게 번진 값)를 만든다. `Scripts/Companion/make_gemew_crystal.py` 가 그것을 가져와 `M_Gemew_Body_S` 에 노드를 더한다 — 발광 = `CrystalGlow` × `CrystalGlowStrength` × 결정 밝기(기본색 회색조) × (R + G × `CrystalSpill` 5 %). 색은 기분 색만이 정한다(기본색에 곱하지 않음 — 분홍 결정 위에서도 여덟 색이 갈리게). 칠하는 값은 `GetCrystalGlow` — 얼굴 시트 색(`CrystalColors`)에서 **색상은 그대로 두고 감정별로 채도(`CrystalGlowSaturation`)만 올리고 세기(`CrystalGlowIntensity`)를 곱한 것**(평온 옅은 분홍 0.75 · 놀람 밝은 흰 푸름 1.5 · 서운함 어둡고 푸르게 0.35 · 애정 진한 분홍 1.35 — 시트 색이 옅어 밤에 평온 · 놀람 · 서운함이 흰빛으로 모였다, 메인 검수). 수치는 MI 에, 다시 돌리면 수치만 바뀐다. 메시 UV 가 바뀌면(리깅이 다시 들어와 UV 가 달라지면) 두 스크립트를 다시 돌린다. 비용: 마스크 텍스처 한 장(2048, BC 마스크) 표본 하나 · 산술 몇 개.
- 처음 한 번은 새 재질 셰이더를 컴파일하는 동안 기본 재질(회색 얼룩)로 그려질 수 있다 — 촬영 스크립트는 몇 초 기다렸다 찍는다. (첫 시도는 바인드 자세 위치 타원 × 채도로 재질만으로 가르려 했으나 흰 목털을 못 갈라 목털 전체가 빛났다 — 메인 검수 ✗ → 마스크 텍스처로 바꿈.)

## 데이터

| 표 · 설정 | 내용 |
|---|---|
| `Content/Grimoire/Data/GemewLines.csv` | 대사(위). 톤 견본 — Q330 |
| `Content/Grimoire/Data/GemewGifts.csv` | 선물 표 — 드문 것(만드레이크 잎 · 들꽃잎 · 바람솜), 먹을 것(사과 · 꿀), 대신할 것(약초 · 돌 · 나무). **지금 아이템 표에 있는 것만**(Q353 — 새 아이템을 만들지 않는다, 표 검사가 아이템 표에 없는 것을 잡는다) |
| `Content/Grimoire/Data/GemewMood.csv` | 기분 · 유대 사건 18 |
| `Content/Grimoire/Creatures/Gemew/DA_Gemew_Body` | 몸 — 메시 · 동작 36(트롯 · 출발 · 멈춤 둘 · 돌기 여섯 · 앉기 · 일어서기 …) · 루트 곡선(`RootMotion`) · 런타임 꼬리(`TailDynamics`) · 소켓 · 메시 자리 · 고개 뼈 · 애님 땅 속도 · 걸음 문턱 · 날갯짓 박자(`Scripts/Companion/make_gemew_body.py`). 지금 뼈 이름은 밑줄(`spine_010` — 리깅 판이 바뀌며 점이 밑줄로; 자동화가 이름을 메시와 맞춰 본다) |
| `M_Gemew_Body_S` · `MI_Gemew_Body_Rig` · `T_Gemew_CrystalMask` | 결정 빛 노드 · 수치 · 마스크(`bake_gemew_crystal_mask.py` → `make_gemew_crystal.py`) |
| `[/Script/Grimoire.GrimCompanionSettings]` | 몸 DataAsset 경로(`Body`) · 캡슐 · `Follow` · `Gift` · `Callout` · `Mood`(감정별 결정 빛 `CrystalColors` 는 비면 기본값, 발광용 채도 · 세기 `CrystalGlowSaturation` · `CrystalGlowIntensity`) · `Rest`(`ChestOffset` 가슴 자리) · 쓰다듬기 · 조작(`MenuHoldSeconds` · `MenuDeadZone` · `MenuRadius`) · 첫 만남 · 말(`OthersTalkSoundSeconds`). `Follow` 에 걸음 속도 사다리 · 날아 따라가기 수치 |

세이브 `Companion.Gemew` v1(Player): 만남 · 따라옴 · 이름 · 기분 값 · 유대 · 함께 지낸 날 · 마지막으로 센 날 · 본 종 · 개체 씨앗.

## 콘솔 · 확인

| 명령 | 하는 일 |
|---|---|
| `Grim.Gemew.Meet [Follow\|Night] [All\|Host\|Client]` | 서버: 만난다(기본 바로 따라옴) |
| `Grim.Gemew.Act <Wait\|Follow\|Pet\|Interact\|Feed <아이템>\|Name <이름>>` | 로컬 플레이어 요청(클라이언트에서도 같은 RPC 길). `Interact` = F 와 같은 길(가장 가까운 F 대상 → `Server_Interact`) |
| `Grim.Gemew.Gift` · `Grim.Gemew.Say <갈래>` · `Grim.Gemew.Mood <사건>` · `Grim.Gemew.Emote <몸짓>` · `Grim.Gemew.Wet` · `Grim.Gemew.Teleport` | 서버 시험(뒤에 `[All\|Host\|Client]`) |
| `Grim.Gemew.MovePlayer <Host\|Client> <HostGemew\|ClientGemew> [거리]` | 서버: 플레이어를 어느 젬냥 앞에(2인 점검 — 남이 쓰다듬기) |
| `Grim.Gemew.Cam <Front\|Side\|Back\|Q34\|Top\|Off> [거리] [높이] [FOV] [Track]` · `Grim.Gemew.GoTo <Water\|Campfire\|Harvest\|Bed>` · `Grim.Gemew.Ledge <높이>` · `Grim.Gemew.Fire` | 촬영 · 시험: 젬냥 기준 카메라(Track 1 = 따라감), 플레이어를 연못 · 모닥불 · 채집점 · 침대 곁에, 턱 블록, 불붙은 모닥불 |
| `Grim.Gemew.Hold <초> [Pet\|WaitOrFollow\|Feed\|Name]` · `Grim.Gemew.NameWindow [이름\|Later]` | 이 기기: F 를 그만큼 누른 것처럼(실제 키와 같은 길 — 짧게 = 쓰다듬기, 길게 = 메뉴에서 그 칸) · 이름 창 열기 / 그 이름으로 정하기 / 나중에 |
| `Grim.Gemew.ForceMood <기분> [초] [All\|Host\|Client]` | 서버: 기분을 붙잡음(결정 빛 여덟 색 촬영) |
| `Grim.Gemew.Grid [길이m=60] [폭m=16] [높이cm=40]` · `Grim.Gemew.OwnerSpeed <cm/s\|Reset>` | 서버: 첫 플레이어 발밑부터 앞으로 밝은 판 + 0.5 m 마다 짙은 가로줄 · 1 m 마다 세로줄(발 밀림 보기)을 깔고 그 위로 · 첫 플레이어 걷기 속도(촬영 — 달리기 800 을 입력 없이) |
| `Grim.Gemew.Trace [초=10]` | 이 기기: 젬냥 액터 자리 · 동작 · 걷기 위상 · 발끝 뼈 자리를 매 프레임 로그로 — `Scripts/Companion/read_gemew_trace.py` 가 발 밀림 표로 |
| `Grim.Gemew.Tail <1\|0>` · `Grim.Gemew.Clip <번호\|-1>` · `Grim.Gemew.HideOwner <1\|0>` | 이 기기: 런타임 꼬리 끔(견줌) · 몸 동작 붙잡기(촬영 — `EGrimGemewClip` 차례) · 내 캐릭터 숨김(촬영) |
| `Grim.Gemew.Cinematic <1\|0>` · `Grim.Gemew.Hide <1\|0>` | 시네마틱 모드(컷신 자리 — 말 막기 시험) · 이 기기에서 젬냥 숨김(비용 견줌) |
| `Grim.Gemew.Dump` | 서버 = 상태 · 날기 · 이동 판단(`Escort` · `Trot` 포함) · 기분 · 유대 · 문 것 · 선물 수 · 알린 수, 클라이언트 = 복제된 값 · 속도 · 걸음(애님 문턱) · 지금 몸 동작, 이 기기 자막 수 |
| `Grim.Gemew.Reload` | 표 다시 읽기 + 검사 |

- 자동화: `Grimoire.Companion.Math.Follow` · `.Gait`(남은 거리 → 걸음 · 걸음 속도 · 애님 문턱 머뭇거림) · `.Escort`(뜨기 · 맴돌기 · 내려앉기 · 최소 시간 · 천장 · 싸움 · 선물 · 물고 오기 · 나는 속도) · `.Speak` · `.Gift` · `.Mood` · `.Rules` · `Grimoire.Companion.Data`(저장소 표 · 코드가 부르는 갈래 · 사건 · 좋아하는 먹이 · 동작 36 경로 · 루트 곡선 · 몸 DataAsset 의 목 · 머리 뼈 · 입 소켓이 메시에 있는가).
- 2인: `Scripts/Companion/net_check_gemew.ps1`(리슨 서버 + 클라이언트, 헤드리스) — 각자 따라오기 · 남이 쓰다듬으면 피함 · 자막은 주인 기기만 · 선물은 주인만 · 클라이언트 F 길게 메뉴 · 짧게 쓰다듬기 · 호스트가 누우면 클라이언트도 눕힘 · 호스트가 걸으면 호스트 젬냥이 날고 멈추면 내려앉음(클라이언트도 봄) · 짧게 몇 걸음은 땅 걸음 · 남의 기기 냥냥 20 초 거름 31 항목(잠 구간은 F 확인 뒤 — 침대가 클라이언트 곁에 놓여 F 대상을 가로채지 않게).
- 2인 화면 견줌: `Scripts/Companion/pie_gemew_net.ps1`(**언리얼 하나** 안에서 리슨 서버 + 손님 에디터 플레이, 손님 화면도 찍음) → `compare_gemew_net.py`(동작 때 · 자리 · **몸 방향 · 발 높이** 차). 걸음 장면만 보통 속도로 볼 때는 `net_check_gemew_step.ps1`(기본 언리얼 하나), 언리얼 둘로 보는 판은 거기에 `-Two` — 사용자가 그때마다 허락한 때에만([Q380](../spec/decisions#q380)). 로그의 상태 · 자리가 같아도 손님 화면의 메시만 어긋날 수 있어 화면을 함께 본다.
- 조작: `Scripts/Companion/check_gemew_controls.ps1`(헤드리스 혼자 — F 짧게 · 길게 메뉴 · 먹이 · 이름 창 · 가방 위젯 F 건너뜀 12 항목).
- 첫 만남 · 이름 · 컷신 중 말 막기 · 세이브 왕복: `Scripts/Companion/check_gemew_meet.ps1`(헤드리스 L_Tower 두 번, 슬롯 `?SaveSlot=GemewMeetCheck` — 무인 실행은 슬롯이 없으면 세이브가 꺼진다).
- 그림: `Scripts/Companion/shoot_gemew_companion.ps1 [-Night]`(L_OpenBeta 서쪽 해안 초원 · 연못, 낮 · 밤 같은 자리) → `Scripts/Companion/make_gemew_board.py --board`(장면 JPG · GIF · 콘셉트 나란히 보드 `docs/public/qa/gemew-companion-board.jpg`).
- 결정 빛 · 곁잠 그림: `Scripts/Companion/shoot_gemew_rest.ps1 [-Night]`(같은 초원, 기분 여덟 색 · 침대 · 침낭 곁잠 — 잠 카메라 · 옆 · 비스듬히) → `Scripts/Companion/make_gemew_rest_board.py --board`(`gemew-crystal-board.jpg` · `gemew-crystal-q34.jpg` · `gemew-sleep-board.jpg`).
- 걸음 · 날아 따라가기 GIF: `Scripts/Companion/shoot_gemew_gait.ps1 -Tag <before|after>`(L_M1_Sandbox 평지에 격자 판 · 옆 카메라 · 늦춤 0.2 로 게임 0.1 초마다 — 전은 지금 main 을 이 워크트리에 잠깐 꺼내 격자 · 주인 속도 명령만 더해 빌드해 찍었다 — 서 있음 → 걷기 → 달리기 → 멈춤 → 짧게 몇 걸음 → 물어 오기) → `Scripts/Companion/make_gemew_gait_gif.py`(`docs/public/qa/gemew-gait-<장면>.gif` — 전 | 후).
- 출발 · 멈춤 · 돌기 · 모닥불: `Scripts/Companion/shoot_gemew_step.ps1`(격자 판 · 옆 카메라 · 늦춤 0.25 — 실행에서만 `WalkRemaining` 을 늘려 길게 걷게 함) → `python Scripts/Companion/read_gemew_trace.py Saved/QA/shoot-gemew-step.log`(동작마다 간 거리 · 돈 각 · 디딘 발 밀림 cm).
- 쉼 자세 다섯 방향: `Scripts/Companion/shoot_gemew_pose.ps1 [-Night]`(`Grim.Gemew.Clip <번호>` 로 동작을 붙잡음, 격자 방향을 고정해 해가 늘 같은 쪽).
- 런타임 꼬리: `Scripts/Companion/shoot_gemew_tail.ps1` → `make_gemew_tail_gif.py`(옆 · 위 · 게임 카메라) · `read_gemew_tail.py`(프레임마다 더한 휨 · 꼬리 끝 자리 표).
- 비용: `Scripts/Perf/measure_gemew_companion.ps1`(아래 「성능」).

## 성능

`L_GemewPerf` 리슨 서버, 같은 카메라에서 젬냥만 숨겨(`Grim.Gemew.Hide`) 견줌 — 12-02, RX 9070 · 1080p, 다른 언리얼 0([측정 기록](../qa/perf)).

| 경우 | 프레임 ms | GPU ms | 게임 ms | 드로 콜 |
|---|---|---|---|---|
| 3 m(동행 거리 — LOD0) 젬냥 · 숨김 | 4.63 · 4.54 | 3.57 · 3.56 | 2.52 · 2.01 | 127 · 118 |
| 8.7 m(플레이 카메라) 젬냥 · 숨김 | 4.97 · 4.92 | 3.90 · 3.83 | 2.02 · 2.50 | 157 · 149 |

- 한 마리: 프레임 +0.05 ~ 0.09 ms · GPU ≤ +0.07 ms · 드로 콜 +8 ~ 9. 게임 스레드는 가까이서 +0.5 ms(LOD0 동작 평가 · 섞기 층 최대 여섯) — 플레이 거리에서는 잡음(±0.5) 안. 서버 판단은 0.25 초 타이머 · 훑기 1 초(생물 ≤ 40 · 채집 셀 · 반응 소품 거리 비교).
- 그리지 않으면 뼈 계산을 안 하고(`OnlyTickPoseWhenRendered`) 멀면 듬성듬성(URO). 4명이면 넷 — 거점에 모일 때는 LOD 거리를 당겨 본다.

## 함정

- `AGrimCreature` 를 찾는 시스템(생태계 · 미니맵 · 알리기)은 젬냥을 모른다 — 일부러다. 미니맵의 「내 동행」 점(`EGrimMapIconKind::Companion`)은 길들인 생물 것이라 젬냥은 아직 지도에 없다(미구현 — 필요하면 지도 쪽에서 `AGrimGemew` 를 더한다).
- 동작 안 뿌리 높이(떠 있기 45 · 날기 60 cm)는 그대로 둔다 — 캡슐 높이(코드)는 「목표 발 + `HoverClearance`」, 보이는 높이는 거기에 동작 몫이 더해진다.

## 남은 것

- 기지개(깨서 내려오기) · 올라오기 동작 — #rig-plan 에 있는데 기본 24 에 없다. 지금은 `Land` 로 대신(마스코트 세션 몫).
- 누운 자세 동작 애셋(지금은 뼈 몇 개만 돌린 임시 자세), 더 좋은 선물(결정 부스러기 · 스킬북 조각 등 — Q353 에서 뒤로 미룸), 원형 메뉴 · 이름 창의 패드 조작 · UI 스킨(지금 Slate 기본 모양), 「새 지역」 기분 사건(`NewPlace` — 표에만 있음, 구역 시스템 사건을 잇지 않음).
- 계획(묶음 2 — 출시 뒤): 정식 계약 이야기 · 성장 트리(`Companion.Effect.*`) · 파티 친구 쓰다듬기 허락.
