# 마법 생물 · 생태계 시스템

> 스펙: [마법 생물](../spec/creatures) (R02 · R14 · R15 · R23 · R35) · 코드: `Source/Grimoire/Creatures/` · 테스트: `Grimoire.Creatures.*`
>
> M3 묶음 1(갈래 C)에서 **종 정의 · 생물 폰 · AI · 생태계 스폰 · 두 속성 상성 · 튜토리얼 이벤트**까지 만들었다. 묶음 2(갈래 T)에서 **길들이기(파크툼) · 충성도 · 성격 · 명령 · 탑승 · 세이브**를 더했다 — 아래 「길들이기」 · 「충성도」 · 「탑승」. 테스트: `Grimoire.Taming.*`.
> R38(2026-11-06)에서 **데리고 다니는 수 · 생물 보관함(노말 스킬) · 거점 생물 상자 · 소지품 「생물」 탭**을 더했다 — 아래 「데리고 다니기 · 보관함 · 거점 상자」. 테스트: `Grimoire.Creatures.Storage.*`.
> 2026-12-06 **번식 · 돌연변이**(갈래 B): 번식장 · 새끼 기록 · 개체 기록 v2(세대 · 부모 씨앗) — 아래 [번식](#breeding). 테스트: `Grimoire.Breeding.*`.
> 2026-11-30 **종 행동**(Q203 · Q210 · Q211): 맨드레이크(묻힘 · 비명) · 어인 세이렌(공중 유영 · 홀림 노래 · 경고 울음 · 방범) · 검은 개(켜진 등잔 피하기)와 런타임 서식 구역 표 — 아래 「종 행동」. 스펙 [생물 행동](../spec/creature-behaviors). 테스트: `Grimoire.Creatures.Behavior.*`.

## 한눈에

| 클래스 · 파일 | 하는 일 |
|---|---|
| `UGrimCreatureSpecies` (PrimaryDataAsset, 타입 `CreatureSpecies`) | 종 정의 — 도감 · 능력치 · 공격 · 생태 · 전리품 · 색 영역 · 임시 모델 부위 · 길들이기 자리 |
| `FGrimCreatureInstance` | 개체 기록(성별 · 색 · 크기 · 거대 · 돌연변이 · 성격 · 길들이기 자리). 서버가 굴리고 복제 · 접힌 기록이 그대로 쓴다 |
| `AGrimCreature` (Character) | 생물 폰 — ASC · 체력 · 속성 태그 · 속성 상태 · 조준 · 피해 · 죽음 · 전리품 · 고유 능력 |
| `AGrimCreatureAIController` (AAIController) | 서버 AI — 감각을 모아 순수 판단 `GrimCreatureMath::Decide` → 상태 · 이동 |
| `UGrimCreatureAttackAbility` (GameplayAbility) | 생물 공격 하나 = 속성 하나. 마법 피해 GE + 자극 + 넉백 |
| `AGrimHabitatVolume` | 서식 구역 상자 — 종 · 상한 · 시간대 · 회복 |
| `UGrimEcosystemSubsystem` (WorldSubsystem, 서버) | 개체군 기록 · 회복 · 접기 · 펼치기 · 먹이 관계 표 |
| `GrimCreatureMath` | 순수 계산(개체 굴림 · 전리품 · 활동 시간 · AI 판단 · 개체군) — 테스트가 직접 부른다 |
| `UGrimCreatureSettings` | 수치 — `Config/DefaultGame.ini` `[/Script/Grimoire.GrimCreatureSettings]` |
| `GrimCreatureTags` | `Creature.Ability.*` · `Creature.State.*` · `Habitat.*` · `Element.Earth.Plant`(풀) · `Element.Dark.Shadow`(그림자술) |
| 에셋 | `Content/Grimoire/Creatures/Species/DA_Creature_{Jackalope, Kelpie, BlackDog, Mandrake, Siren, ThunderHawk, Erdhenne, Wolpertinger}` — `Scripts/Creatures/make_creature_species.py` 가 정본 |
| `GrimCreatureBehavior.cpp` (`AGrimCreature` 멤버) | 종 행동 — 묻힘 · 튀어나옴 · 비명 · 기절 · 노래 · 울음 · 공중 유영 높이 · 꼬리 물결(아래 「종 행동」) |
| `UGrimCreatureStunEffect` · `UGrimCreatureConfuseEffect` (`GrimCreatureEffects.h`) | 생물 소리가 플레이어에게 거는 GE — 기절 `Status.Stunned` · 혼란 `Status.Confused`(걸음 배율 · 시간 SetByCaller, 비틀거림 씨드 = 효과 레벨) |
| `UGrimCreatureStatusFXSubsystem` (`GrimCreatureStatusFX.h`) | 혼란의 각 기기 몫(데디케이티드 서버엔 없음) — 걸린 모든 플레이어의 몸 숙임 · 흔들림 · 머리 위 점, 걸린 본인의 먹먹함(저역 통과 SoundMix) · 웅웅거림 · 비틀거림 입력 |
| `AGrimCreatureSoundRing` | 소리 고리 FX — 각 기기가 자기 화면에만 띄우는 점 고리(복제 없음) |
| 표 · 소리 | `Content/Grimoire/Data/CreatureHabitats.csv`(런타임 서식 구역) · `Content/Grimoire/Creatures/Sounds/S_Creature_*`(`Scripts/Creatures/make_creature_sounds.py` 가 합성) |
| 표 | `Content/Grimoire/Data/CreatureEcology.csv` — 먹이 관계(`Predator, Prey, Priority`) |
| `UGrimCreatureTamingComponent` (생물의 기본 하위 객체) | 길들이기 · 충성도 상태 — 명령 · 최근 까닭 · 기절 복제, 서버 주기(지침 · 굶김 · 쉼 …), 단계 태그 |
| `UGrimMountComponent` (생물의 기본 하위 객체) | 탈것 — 탄 사람 복제 · 붙이기 · 입력 중계 · 물 위 달리기 · 떨어뜨림 |
| `UGrimRidePoseSettings` · `GrimRidePose` | 탄 사람의 앉은 자세 — 플레이어 애님 프록시가 그래프 뒤에 다리 · 팔 · 골반 · 윗몸 뼈를 돌린다([탄 자세](#ride-pose)) |
| `UGrimTamerComponent` (PlayerState, 런타임 "GrimTamer") | 플레이어의 가진 개체 기록 · 명령 RPC · 세이브 `Creatures.Owned` · F 안내 · 탑승 입력 보내기 |
| `UGrimTamingSubsystem` (WorldSubsystem, 서버) | 길들이기 컴포넌트 붙이기 · 포획 판정 `TryTame` · 함께 이김 · 죽음 · 놓아줌 기록 |
| `UGrimCreatureMenuWidget` | 생물 메뉴(C++ 위젯 트리) — 충성도 막대 · 까닭 세 줄 · 따라오기 · 기다리기 · 타기 · 먹이 · 이름 · 놓아주기 |
| `AGrimPactumProjectile` (`Magic/`) | 파크툼 볼트 — 생물에 맞으면 피해 대신 포획 판정 |
| `GrimTamingMath` | 순수 계산(포획 확률 · 충성도 · 단계 · 성격 · 순종 · 길들인 AI 판단 · 세이브 기록) |
| `UGrimTamingSettings` | 수치 — `[/Script/Grimoire.GrimTamingSettings]` |
| `GrimTamingTags` | `Creature.Loyalty.*` · `Creature.State.{Tamed, Exhausted, Enraged, KnockedOut, Ridden}` · `Taming.CaptureBonus` · `Spell.Pactum.*` · `Cooldown.Spell.Pactum.*` |
| 파크툼 | `Content/Grimoire/Magic/Spells/DA_Spell_Pactum{, _Ignis, _Aqua, _Ventus, _Terra, _Umbra}` — `Scripts/Magic/make_pactum_spells.py`, 목록 표 `Content/Grimoire/Data/PactumSpells.csv` |
| `UGrimCreatureStorageComponent` (PlayerState, 런타임 "GrimCreatureStorage") | 데리고 다니는 수 · 생물 보관함(노말 스킬) · 옮기기 RPC · 세이브 `Creatures.Storage` · 거점 상자 화면(R38, 아래 「데리고 다니기 · 보관함 · 거점 상자」) |
| `AGrimCreatureBox` | 거점 생물 상자(팰 상자 자리) — 칸 복제 · 풀어놓기 · 세계 세이브 `CreatureBox.<이름>` |
| `UGrimCreatureStorageWidget` | 생물 목록 화면 — 소지품 「생물」 탭 · 상자 관리 화면 둘 다 |
| `UGrimCreatureStorageTab` | 소지품 화면의 「생물」 탭(M4 탭 틀 `UGrimInventoryTab`, ini `+InventoryTabClasses=`, 순서 15) — 위 위젯을 끼우고 보일 때 · 숨을 때 알린다 |
| `AGrimBreedingPen` · `GrimBreedingMath` · `UGrimBreedingTab` (`Creatures/Breeding/`) | 번식장(거점 시설) · 새끼 만들기(순수 계산) · 소지품 「번식장」 탭 — 아래 [번식](#breeding) |
| `GrimCreatureStorageMath` · `UGrimCreatureStorageSettings` | 순수 계산(상한 · 옮기기 판정 · 갈 곳 · 보관 중 회복 · 상자 세이브) · 수치 `[/Script/Grimoire.GrimCreatureStorageSettings]` |

## 종 정의 `UGrimCreatureSpecies`

| 묶음 | 필드 |
|---|---|
| 도감 | `SpeciesId`(개체 기록 · 서식 구역 · 먹이 관계 표 · 콘솔이 쓰는 이름), `DisplayName`, `Origin`, `PrimaryElement` · `SecondaryElement`(R35 — 주 = 전투 역할, 부 = 생태 특징), `SizeClass`(Small · Medium · Large · Legendary), `AbilityTags`(고유 능력 `Creature.Ability.*` 하나) |
| 능력치 | `MaxHealth`, `Power`(공격 배율), `WalkSpeed` · `RunSpeed`, `Temperament`(Timid · Docile · Aggressive), `PerceptionRadius`, `AggroRadius`, `FleeHealthRatio`(0 = 설정값), `Attacks[]` |
| 공격 `FGrimCreatureAttack` | `AttackName`, `Element`(하나), `Damage`, `Range`(캡슐 겉면까지), `Cooldown`, `Knockback`, `StimulusIntensity`, `Weight` — 주속성 기술 · 부속성 기술이 따로 |
| 생태 | `Diet`(Herbivore · Carnivore · Manavore), `Activity`(Diurnal · Nocturnal · DayAndDusk · Always), `bHideOutsideActiveTime`(시간 밖이면 사라짐), `bAvoidsLight`, `HerdSizeMin/Max`, `HabitatTags`(`Habitat.*`), `WaterMovement`(Swim · RunOnSurface), `Loot[]` |
| 전리품 `FGrimCreatureLootEntry` | `ItemId`(FName — 갈래 I 의 아이템 id) · `MinCount` · `MaxCount` · `Chance` |
| 개체 차이 | `ColorRegions[]`(영역 2~6: `BasePalette` · `MalePalette` · `FemalePalette` · `bJitter`), `MutantPalette`(3~5색), `MaleRatio`, `GiantChance`(2%) |
| 임시 모델 | `CapsuleRadius` · `CapsuleHalfHeight`, `BodyParts[]`(`Shape` = 엔진 기본 도형 Cube · Sphere · Cylinder · Cone, 위치 · 회전 · 배율, `ColorRegion`, `Sex` = Any · FemaleOnly · MaleOnly, `bVisibleWhenHidden`) |
| 길들이기 자리 | `bTameable`, `TamingCircle`, `PreferredPactElement`(잘 듣는 파크툼 속성), `bMountable` |

- 에디터 검사(`IsDataValid`): 종 id, 주속성 있음(무속성 생물 없음), 부속성 ≠ 주속성, 색 영역 1~6, 부위의 색 영역 번호, 무리 최소 ≤ 최대, 공격마다 속성.
- **진짜 메시(2026-11-30)**: 부위에 `CustomMesh`(정적 메시)가 있으면 기본 도형 대신 그 메시를 쓰고 색 영역은 칠하지 않는다(메시 재질 `MI_<종>` — `M_GrimCreature` 의 색 마스크 발광). 재칼로프 · 켈피 · 검은 개는 `make_creature_species.py` 의 `REAL_MESH` 로 「몸(메시)」 부위 하나(캡슐 바닥 · Yaw −90). 메시 몸은 어느 자세든 가장 낮은 점을 캡슐 바닥(− 바닥 거리)에 붙이고, 잠든 자세에서 누르지 않으며, 죽어 누울 때는 눕힌 상자 높이 × `DeadMeshSinkRatio`(0.2)만큼 더 내린다. 메시는 비동기로 싣고 -nullrhi 에선 싣지 않는다. 리깅 몸 · 개체 색은 아래 [진짜 메시 몸](#mesh-body).

### 진짜 메시 몸 — 리깅 · 개체 색 (Q253 · Q254) {#mesh-body}

2026-12-01. 아트 쪽 기록은 [마법 생물 3D — 게임 안 리깅 몸](../art/creature-3d#rig-ingame).

| 칸 | 뜻 |
|---|---|
| `RigBody`(`FGrimCreatureRigBody`, 묶음 Body) | `Mesh`(스켈레탈) · `WalkAnim` · `IdleAnim`(없으면 걷기 첫 프레임에 선다) · `WalkAnimSpeed`(걷기 1배속에서 발이 안 미끄러지는 속도, 크기 1) · `MinPlayRate` 0.6 · `MaxPlayRate` 2.5 · `IdleSpeed` 15 cm/s · `Location` · `Rotation`(머리 +Y 메시 → Yaw −90) · `Scale`. `Mesh` 가 있으면 `BodyParts` 를 만들지 않는다 |
| `RigBody` 공용 동작(Q340) · 암컷 몸(Q342) | `RunAnim` · `RunAnimSpeed`(달리기 1배속 속도) · `RunMinSpeed`(이 속도부터 달리기, 기본 450) · `DeathAnim`(한 번 재생 · 끝 프레임에 멈춤 — 있으면 몸을 따로 눕히지 않는다) · `FemaleMesh`(암컷 몸 — 같은 · 호환 스켈레톤이라 애님을 같이 씀) |
| `MeshVariation`(`FGrimCreatureMeshVariation`, 묶음 Variation) | `BodyTintRegion` · `MaskHueRegion`(색 영역 번호, −1 = 안 씀) · `TintStrength` · `TintMin` 0.4 · `TintMax` 2.5 · `MaleSexPuff` · `FemaleSexPuff`(cm) |

- **만들기**(`AGrimCreature::BuildBodyParts` → `BuildRigBody`, 각 기기 · 데디케이티드 서버 제외): 메시 · 애님을 비동기로 싣고(-nullrhi 에선 안 실음 — 몸은 충돌 없는 그림), `USkeletalMeshComponent` 하나를 `BodyRoot` 아래에. 충돌 없음 · 단일 노드 애님 · `OnlyTickPoseWhenRendered` · URO · `bComponentUseFixedSkelBounds`(가져온 경계 — 물리 애셋 몸체 경계는 발 아래가 넉넉해 땅 붙이기가 몸을 띄웠다). 동작이 그 상자 밖으로 나가는 몸(나는 새)은 메시 경계를 가로 · 위로 넓혀 둔다 — 안 넓히면 바닥에 옛 그림자 조각이 남는다([경계 넓히기](../art/rigging-guide#bounds-ext), 값은 `import_rig_bodies.ps1` 의 `BoundsExt`).
- **걸음**(Q340): `GrimCreatureMath::CalcRigGait`(멈춤 · 걷기 · 달리기 — 달리기 애님이 있고 `RunMinSpeed` 이상) → 걷기 · 달리기는 각자 1배속 속도로 재생 속도를 맞춘다. 죽으면 `DeathAnim`.
- **걷기**(`TickRigAnimation` — 리깅 몸이 있으면 각 기기 틱을 켠다): 재생 속도 = `GrimCreatureMath::CalcWalkPlayRate`(수평 속도 ÷ (`WalkAnimSpeed` × 개체 크기), 멈춤 속도 아래 0, [하한, 상한]). 0 이면 `IdleAnim`, 없으면 걷기 첫 프레임에 멈춤. 죽음 · 잠 · 묻힘은 멈춤(`RefreshPose` 도 부른다). 그림자 걸음 중엔 몸 전체를 숨긴다(정적 몸처럼 불씨 눈만 남기지 못함).
- **애님 · 이동 속도 맞추기(Q362 — 사용자 「발이 안 밀리고 모션도 이상하지 않도록 알아서」, 앞으로도 이 기준으로 정하고 묻지 않음)**: ① 종 걷기 · 달리기 속도 = 그 애님 땅 속도(재생 배율 1, 발이 안 밀림) ② 애님 박자는 자연 주기의 0.75 배 이상(보폭 λ = 2.3 · 엉덩이 높이 · Fr^0.3 — 발을 떨리듯 빨리 놀리지 않음, [리깅 기준 「네발 걸음」](../art/rigging-guide#quad-gait)) ③ `RunMinSpeed` 는 걷기 애님이 2 배 넘게 빨라지기 전(걷기 속도 × 2). 검은 개: 걷기 자리 트롯 300 cm/s 는 다리가 닿는 디딤 39 cm 로 주기 0.29 s(자연의 0.5 배)였다 → **트롯 150 cm/s(주기 0.58 s · 자연 0.76 배) · 종 걷기 150 · `WalkAnimSpeed` 150 · `RunMinSpeed` 300**, 달리기(갤럽 800)는 그대로. 행동 영향: 걷기 속도는 돌아다니기 · 돌아가기 같은 달리지 않는 이동에만 쓰여(쫓기 · 도망은 달리기 800) 검은 개가 어슬렁거리는 빠르기만 절반이 된다. 재칼로프(뜀 220 · 빠른 뜀 650 — 작은 몸이라 한 번 뛰기 0.25 s 는 토끼 4 Hz 와 같음) · 세이렌(헤엄 — 발 없음, 230 · 620 에서 1 배)은 같은 기준으로 그대로.
- **땅 붙이기 · 묻힘 깊이**: `GetBodyBounds`(정적 부위 + 리깅 몸) — 메시 몸과 같은 규칙. 리깅 몸은 컴포넌트의 `Bounds` 가 아니라 **메시의 가져온 경계(쉰 자세)를 컴포넌트 자리로만 옮긴 상자**(`GrimCreatureMath::CalcRestBodyBox`)로 잰다(12-04). 엔진의 고정 경계는 뿌리 뼈가 움직인 만큼 따라 움직여서(`CalcMeshBound` — 경계 원점 + 뿌리 뼈 이동), 뿌리 뼈를 올리는 동작(날갯짓 · 활공)이 도는 중에 상태가 바뀌면 `RefreshPose` 가 그만큼 몸을 내려 붙였고 내려앉은 뒤 다리가 묻혔다. 뿌리 뼈가 안 움직이는 동작에서는 두 값이 같다. 테스트 `Grimoire.Creatures.Math.Movement` 의 「쉰 자세 바닥」 줄, 게임 확인 [QA-CRE-195](../qa/creatures).
- **개체 색 · 성별**(`ApplyMeshVariation`, 진짜 메시 부위 · 리깅 몸): **커스텀 프리미티브 데이터** — 0~2 털 색조 곱 − 1(`CalcMeshBodyTint` = 개체 색 ÷ 그 영역 기본 팔레트 첫 색, 채널마다, 세기로 1 쪽으로, [하한, 상한]) · 3 마스크 안 색상 돌림(`CalcMeshHueShift`, −0.5 ~ 0.5 바퀴) · 4 성별 부풀림 cm × 개체 크기. 재질 `M_GrimCreature` 가 이 칸을 읽는다(안 넣으면 0 = 종 그대로). 개체마다 MID 를 만들지 않는 까닭: 나나이트 재질 묶음이 개체 수만큼 갈라진다.
- **성별 부풀림 재질**: 정적 스위치 `UseSexPuff` 가 켜진 MI(리깅 몸 `MI_<종>_Rig`)만 WPO = 정점 색 R × SexPuff × 법선. 정점 색 R 은 블렌더가 칠한 마스크(`blender_rig_cleanup.py --mask-bones`) — 마스크 없는 스켈레탈 메시는 정점 색이 흰색이라 부풀림을 0 으로 둔다.
- **콘솔**: `Grim.Creature.MeshVariation 0/1` — 끄면 종 그대로, 바꾸면 그 프로세스의 모든 생물에 다시 넣는다(`RefreshMeshVariation` — 같은 개체 전후 촬영). `Grim.Creature.MeshSexOverride 0/1/2` — 겉모습 성별만 바꿔 보기(성별 부풀림 · 암컷 몸, 개체 기록은 그대로).
- **암컷 몸(Q342)**: `GetRigMeshForLook` — 암컷(겉모습)이고 `FemaleMesh` 가 있으면 그 메시. 런타임 모프 타깃은 깊이 · 속도 패스가 모프 전 모양으로 그려 버렸다([암컷 뿔](../art/creature-3d#female-antler)).
- **테스트**: `Grimoire.Creatures.MeshLook`(색조 곱 · 색상 돌림 · 재생 속도 · 걸음 고르기), `Grimoire.Creatures.SpeciesAssets`(검은 개 리깅 메시 · 걷기 · 달리기 · 죽기 실림, 달리기 속도 > 걷기, 수컷 부풀림 > 암컷, 재칼로프 암컷 몸이 호환 스켈레톤 · 더 낮음).
- **종 데이터**(`make_creature_species.py` 의 `RIG_BODY` · `MESH_VARIATION`): 검은 개(Tripo 걷기 73 cm/s · 상한 3 · 색조 세기 0.35 · 수컷 8 cm), 재칼로프(블렌더 hop 85 cm/s · 상한 3 · 색조 세기 1), 켈피(12-04 — `SK_Kelpie_set` 뼈 31: 걷기 칸 = 트롯 250 cm/s · 달리기 = 갤럽 900 cm/s · 달리기로 넘어가는 속도 450 · 상한 2 · 죽기. 개체 색 칸은 안 넣음 — [리깅 기준 — 켈피](../art/rigging-guide#kelpie)), 맨드레이크(12-04 — `SK_Mandrake_set` 두 발 사람 꼴 뼈 30: 걷기 칸 = 종종걸음 160 cm/s · 달리기 = 243 cm/s 로 구운 것을 종 달리기 520 에서 2.14 배로 · 달리기로 넘어가는 속도 300 · 상한 2.3 · 죽기. 경계 넓히기는 가로만 30(위 0 — 묻힘 깊이가 경계 높이를 쓴다) — [리깅 기준 — 맨드레이크](../art/rigging-guide#mandrake)).

#### 리깅 몸 나는 동작 {#rig-flight}

2026-12-03(리깅 품질 — 새 갈래). 새 몸은 땅 동작 넷(멈춤 · 걷기 · 달리기 · 죽기) 말고 **나는 동작 네 칸**을 더 가진다. 행동 코드(언제 뜨고 내리는지)는 그대로다 — 몸은 이동 모드만 보고 동작을 고른다.

| 칸(`FGrimCreatureRigBody`, 묶음 Rig · Flight) | 언제 |
|---|---|
| `FlapAnim` | 나는 중(이동 모드 `MOVE_Flying`) 되풀이 |
| `GlideAnim` | 나는 중 내려올 때 — 내림 속도 ≥ `GlideDescendSpeed`(기본 100 cm/s), 그 절반 아래로 느려지면 다시 날갯짓(문턱에서 깜박이지 않게). 날갯짓 칸이 비면 나는 내내 활공 |
| `TakeoffAnim` | 땅 → 공중으로 바뀔 때 한 번. 끝나면 날갯짓 · 활공 |
| `LandAnim` | 공중 → 땅으로 바뀔 때 한 번. 끝나면 땅 규칙. 재생 중 다시 뜨면 바로 이륙 |

- **고르기**: `GrimCreatureMath::CalcRigFlightMode(앞 상태, 공중인가, 내림 속도, 문턱, 한 번 재생이 끝났나, 칸 넷이 있나)` → 0 없음(땅 규칙) · 1 날갯짓 · 2 활공 · 3 이륙 · 4 착지. 순수 함수 — `TickRigAnimation` 이 틱마다 부르고 `RigAnimMode` 4 ~ 7 로 옮긴다(0 ~ 3 은 예전 그대로 멈춤 · 걷기 · 달리기 · 죽기).
- **칸이 다 비면 넣기 전과 똑같다**: `HasFlightAnims()` 가 거짓이면 이 함수를 부르지도 않고, 불러도 늘 0 이다. 번개매를 뺀 종 다섯(검은 개 · 재칼로프 · 켈피 · 맨드레이크 · 세이렌)은 모두 비어 있다 — 늘 `MOVE_Flying` 인 세이렌도 헤엄 동작 그대로.
- **처음 나타날 때**: 앞 상태가 없으면(−1) 이륙 · 착지를 틀지 않는다(공중에서 태어난 새가 이륙부터 하지 않게).
- **죽음이 먼저**: 죽으면 나는 중이어도 죽기 동작.
- **테스트** `Grimoire.Creatures.RigFlight`: 칸이 다 빈 몸은 어떤 입력에도 0 · 기본 몸은 `HasFlightAnims()` 거짓 · 이륙 → 날갯짓 → 활공(문턱 · 절반 되돌림) → 착지 → 땅 차례 · 칸이 일부만 있을 때 · 로컬 몸 경로 규칙 · 로컬 몸이 없는 종은 제 몸.
- **나는 종은 번개매 하나**(Q382): 언제 뜨고 내리는지는 [나는 종](#flight)이 정한다. 나머지 새는 확인 맵(`L_RigCheck*` — `build_rig_check_map.py`)에서 클립으로 본다.

#### 로컬 전용 리깅 몸 {#local-rig-body}

2026-12-03(Q377 ① — 판매자 메시 · 뼈 · 키가 든 파일은 원본도 파생도 커밋하지 않는다). 사 온 에셋에서 옮겨 만든 몸(예: 번개매 날개 통째 이식 — [리깅 기준](../art/rigging-guide#robin-graft-th))은 **이 PC 에만** 두고, 있으면 그 PC 화면에서만 종의 리깅 몸을 **통째로**(메시 + 동작 한 벌) 바꿔 보인다.

- **자리**: `[/Script/Grimoire.GrimCreatureSettings] LocalRigBodyRoot`(기본 `/Game/FabDerived` = `Content\FabDerived\` — `.gitignore` 의 `/Content/*` 가 통째로 무시). 종마다 `<뿌리>/<종 Id>/DA_<종 Id>_LocalBody`(`UGrimCreatureLocalBody` — `RigBody` 한 칸). 경로 규칙은 `GrimCreatureMath::MakeLocalRigBodyPath`. 종 데이터(`.uasset`)는 고치지 않는다.
- **읽기**: `UGrimCreatureSpecies::GetRigBody()` — 종마다 한 번 찾아(`FPackageName::DoesPackageExist`) 있으면 로컬 묶음, 없으면 종 데이터의 `RigBody`. 리깅 몸을 읽는 곳(`BuildRigBody` · `TickRigAnimation` · `GetRigMeshForLook` · 죽기 동작)은 모두 이 함수를 거친다 — 메시와 동작이 섞이지 않는다.
- **로그**: 종마다 한 줄 `LogGrimCreatures: [<종>] 리깅 몸 = 로컬 <경로>(메시 …)` 또는 `… = 종 데이터(메시 …)`.
- **보이는 것만 바뀐다**: `FGrimCreatureRigBody` 에는 메시 · 동작 · 재생 속도 · 그리는 자리뿐이다. 캡슐 · 이동 속도 · 판정 · AI 는 종 데이터의 다른 칸이라 로컬 몸이 닿지 않는다. 그리지 않는 프로세스(데디케이티드 서버 · `-nullrhi`)는 로컬 몸을 찾지도 않는다. 로컬 몸이 달라지는 것은 그림의 경계(`GetBodyBounds` — 발을 땅에 붙이는 그림 자리)까지다.
- **패키지 빌드**: 지금은 **로컬 몸이 패키지에 들어갈 수 있다**. `Config/DefaultGame.ini` 에 쿡할 맵 · 폴더 목록도, 빼는 폴더 목록도 없다. 그러면 엔진은 `Content\` 전체를 쿡하므로, `Content\FabDerived` 가 있는 체크아웃(메인이나 팩 정션을 건 워크트리)에서 쿡하면 함께 들어간다(엔진 소스로 확인, 쿡은 안 돌려 봄). [첫 패키지 빌드](./openbeta-plan#package)는 정션 없는 워크트리에서 만들고, 그 세션이 쿡 목록을 정한다.
- **끄기**: 콘솔 변수 `Grim.Creature.LocalRigBody 0` — 종마다 처음 읽을 때 한 번만 본다(도는 중에 바꾸면 이미 만든 몸의 메시와 동작이 다른 묶음에서 올 수 있다) → 실행 인자 `-ExecCmds` 의 첫머리에 넣는다. 또는 폴더를 치운다.
- **종마다 끄기**: 설정 `LocalRigBodySkip`(종 id 목록 — `Config/DefaultGame.ini` `+LocalRigBodySkip=`)에 든 종은 로컬 몸이 있어도 찾지 않는다. **커밋된 몸이 정본이 된 종**을 넣는다 — 지금 볼퍼팅어 하나다(우리 메시라 세트를 커밋했다. 이 PC 의 `Content\FabDerived\Wolpertinger\` 는 뿌리 올림을 지우기 전의 옛 확인용 몸이라 기본으로 보이면 내려앉은 뒤 묻혔다 — 폴더는 지우지 않았다). 로그는 `리깅 몸 = 종 데이터`([QA-CRE-196](../qa/creatures)).
- **워크트리**: 폴더는 메인 체크아웃에만 있고 워크트리는 정션으로 본다(다른 팩과 같다 — 정션을 거쳐 지우거나 git 명령이 닿게 하지 않는다).
- **만들기**: `Scripts/Creatures/import_local_body.ps1 -Species <종> -Glb <로컬 GLB> [-Tint r,g,b] [-BoundsExt 가로,위] [-As <다른 종>] [-OwnSlots "<슬롯>=<재질 경로>"]` — 두 번 가져오기(메시 · 애님 → 재질 · 데이터 에셋). 우리 몸 슬롯은 `MI_<종>` 의 자식, 기증자 슬롯(깃 · 팔 살)은 잘라내기(Mask) 재질에 바탕색 곱으로 몸 색에 맞춘다. `-As` 는 이미 가져온 몸을 다른 종 이름으로 건다(종 데이터가 없는 새를 게임에서 볼 때). `-BoundsExt` 는 메시 경계를 넓힌다(cm) — 게임은 쉰 자세 상자를 고정 경계로 쓰므로, 나는 동작이 그 밖으로 나가는 몸은 넓혀 두지 않으면 바닥에 옛 그림자 조각이 남는다. 아래쪽은 넓히지 않는다(경계 바닥이 발을 땅에 붙이는 기준). `-OwnSlots` 는 따로 리깅한 부위의 슬롯(흙닭 뜬 돌)을 몸 재질 대신 제 재질의 자식으로 만든다. 걷기 · 달리기 애님 속도, 달리기로 넘어가는 속도, 재생 배율 상한은 그 종 데이터의 리깅 몸 값을 그대로 옮긴다(다리 · 몸 키가 우리 세트 것이라 땅 속도가 같다 — `-WalkSpeed` 를 주면 걷기만 그 값. 12-04 에 넣었고 언리얼 확인은 QA-RIG-144).

### M3 생물 3종 (`make_creature_species.py`)

| | 재칼로프 `Jackalope` | 켈피 `Kelpie` | 검은 개 `BlackDog` |
|---|---|---|---|
| 속성 | 바람 · 풀(`Element.Earth.Plant`) | 물 · 바람 | 그림자술(`Element.Dark.Shadow`) · 불 |
| 분류 · 기질 | Small · 초식 · 겁 많음 | Medium · 초식 · 온순 · 탈것 | Medium · 육식 · 공격적 |
| 체력 · 힘 · 걷기/달리기 | 30 · 1.0 · 220/650 | 90 · 1.2 · 250/900 | 70 · 1.4 · **150**/800(Q362 — 걷기 300 → 150, 아래) |
| 공격 | 뿔 돌진(바람 4, 0.9m, 넉백 500) · 풀씨 뿌리기(풀 2, 1.5m) | 물 뿜기(물 8, 4m, 넉백 700) · 돌풍 걷어차기(바람 6, 1.2m) | 그림자 물기(그림자술 9, 0.8m) · 불씨 눈빛(불 6, 3.5m) |
| 고유 능력 | 씨앗 퍼뜨리기 | 물 위 달리기 | 그림자 걸음 |
| 활동 · 무리 | 낮 · 3~6 | 낮 + 해 질 녘 · 2~3 | 밤(낮엔 사라짐) · 1~2, 불빛을 피함 |
| 전리품(아이템 id) | `JackalopeMeat` 1~2 · `JackalopeFur` 70% · `JackalopeAntler` 35% | `KelpieMane` 1~2 · `KelpieWaterEssence` 50% (고기 없음) | `BlackDogHide` · `BlackDogFang` 1~2 60% |
| 색 영역 | 털 · 배 · 뿔(수컷 팔레트) · 눈 | 몸 · 갈기(수컷 팔레트) · 발굽 · 눈 | 털 · 불씨 눈 · 목털(수컷 팔레트) · 발 |
| 성별 부위 | 수컷 갈라진 큰 뿔 / 암컷 뿔 돌기 | 수컷 긴 갈기 / 암컷 짧은 갈기 | 수컷 큰 목털 / 암컷 작은 목털 |
| 길들이기 자리 | 1서클 · 벤투스(바람) | 2서클 · 아쿠아(물) | 3서클 · 그림자술 |

- 아이템 id 는 갈래 I 의 아이템 표와 이름을 맞춘다(통합 때 한쪽을 고친다).

## 개체 기록 `FGrimCreatureInstance` (R23)

`SpeciesId, Seed, Sex, Colors[] { PaletteIndex, bMutant, Color }, SizeScale, bGiant, bMutant, Personality, StatScale` + 길들이기 `OwnerId(FString — 세이브 PlayerId, 빈 문자열 = 야생), Loyalty(0~100), Nickname` + 번식 `Generation(0 = 야생), MotherSeed, FatherSeed`(개체 기록 v2 — [번식](#breeding)).

- **굴림**(`GrimCreatureMath::RollInstance(종, 씨앗, 설정 Roll)`): 서버가 생성 때 굴린다. 같은 종 + 같은 씨앗 = 같은 개체. 순서 고정: 성별(`MaleRatio`) → 거대(`GiantChance`) → 크기(0.9~1.1, 거대 1.3~1.5) → 돌연변이(`WildMutantChance` 3%, 영역 하나가 변이 팔레트) → 영역마다 팔레트 색 + 흔들림(색조 ±4° · 채도 · 밝기 ±8%, `bJitter` 끄면 그대로) → 성격(None 밖에서 하나).
- 능력치 배율 `StatScale` = 1 + (크기 − 1) × `StatPerSize`(0.5 → ±5%), 거대면 × `GiantStatMultiplier`(1.5). 체력 = 종 `MaxHealth` × `StatScale`, 공격 피해 = `Damage × Power × StatScale`. 거대 개체는 `Creature.Ability.GiantRoar` 태그(기술 하나 더 — 효과는 자리만).
- 성별 팔레트: 그 성별 팔레트가 비어 있지 않으면 그것, 아니면 기본. 성별 부위는 그 성별일 때만 만든다.
- 클라이언트는 복제된 기록으로 칠한다(굴리지 않는다). 최종 색까지 복제 — 서버 · 클라이언트 색이 비트까지 같다.
- **몸은 늘 기록의 색 · 크기로 만든다.** 씨앗은 개체를 가리키는 이름이다 — 굴림을 다시 하지 않는다. 번식장에서 난 새끼는 굴리지 않고 물려받은 색이라, 씨앗으로 다시 굴리면 다른 색이 된다([번식](#breeding)).
- 능력치는 아직 `StatScale` 하나다. 여섯 개(체력 · 마나 · 힘 · 속도 · 지능 · 작업)로 나누기는 뒤로 미뤘다([M5 범위](./m5-plan#scope)).

## 생물 폰 `AGrimCreature`

- **컴포넌트**: `UGrimAbilitySystemComponent`(Minimal 복제) + `UGrimVitalAttributeSet`(Health · MaxHealth) + `UGrimElementalStateComponent`(재사용) + `BodyRoot`(기본 도형 부위의 부모). 스켈레탈 메시는 비어 있다.
- **복제**: `Species`(에셋 참조) · `Instance` · `AIState` · `bShadowHidden` · `Death { bDead, Drops[], KillerPlayer, KillerName }`. 이동은 Character 복제.
- **속성 태그**: 서버 · 클라이언트 각자 루즈 태그 `Element.<주>` · `Element.<부>` · `SubElement.<부>`(아래 두 속성) · 종 `AbilityTags`. 종에서 정해지므로 복제하지 않는다.
- **속성 상태**: 재질 = 설정 `ElementMaterials` 에서 **두 속성 몫을 합친 것**(풀 → `Material.Flammable` · `Material.Absorbent`, 물 → `Material.Conductive`). 자극은 `IGrimElementalReceiver` 를 구현한 생물이 받아 상태 컴포넌트에 넘기고(규칙표 그대로), 덧붙여 — 빛 · 불 자극이면 그림자 걸음을 풀고, 마법 자극이면 쏜 이에게 반응한다.
- **불붙음**: `State.Burning` 이면 초당 `BurnDamagePerSecond × 세기` 불 피해(마지막으로 때린 이의 ASC 로 — 타 죽어도 사냥한 플레이어 몫), `BurnSelfExtinguishSeconds`(5초) 뒤 흙에 뒹굴어 끈다(`Element.Earth` 자극 → 반응 규칙 `Earth_Smother`). AI 는 공황(도망).
- **조준**: `IGrimTargetable` — 종류 Creature(공격적 종이면 Enemy), 조준점 = 캡슐 가운데 위 30%, 죽음 · 그림자 걸음 중엔 조준 안 됨.
- **피해 · 죽음**(서버): Health 변화 델리게이트 → 때린 이 기억(`ProvokedMemorySeconds`) → 체력 ≤ `WeakenedHealthRatio`(30%) 처음이면 `Creature.State.Weakened` + 튜토리얼 이벤트 → 0 이면 죽음: 전리품 굴림 → `Death` 복제 → `OnCreatureDied` · `OnLootDropped`(아이템 id · 개수 · 위치) → 튜토리얼 이벤트 → 생태계에 알림 → `CorpseSeconds`(6초) 뒤 사라짐. 클라이언트는 `OnRep_Death` 로 눕히고 같은 전리품을 안다.
- **전리품 → 줍기 아이템**: `SpawnLootPickups(Drops, PriorityPlayerKey)` 가 몸 둘레 40 cm 에 `UGrimItemStatics::SpawnPickup` 으로 떨군다(+ 이벤트 · 로그). 마지막 일격의 플레이어(길들인 생물이 잡았으면 그 주인)가 `OwnerPriorityWindow`(10초) 먼저 줍고, 그 뒤엔 가까이 간 누구나 저절로 줍는다. 아무도 안 주우면 게임 하루 뒤 사라진다(Q280 · Q284 — [초원 꾸밈 — 저절로 줍기](./meadow-dressing#저절로-줍기-ugrimitemsubsystem-·-agrimitempickup)).

### 튜토리얼 이벤트

`UGrimQuestComponent::NotifyQuestEvent(플레이어, 이벤트)` — 이름 = 설정 접두 + 크기 분류.

| 때 | 이벤트 | 누구에게 |
|---|---|---|
| 처음 체력 30% 이하 | `Creature.Weakened.<분류>` (소형 = `Creature.Weakened.Small`) | 마지막으로 때린 플레이어 |
| 죽음 | `Creature.Killed.<분류>` (소형 = `Creature.Killed.Small`) | 죽인 플레이어(GE 컨텍스트의 Instigator = PlayerState). 다른 생물 · 환경이 죽이면 없음 |

### 두 속성 상성 (Q35)

- 공격은 늘 속성 하나. 대상이 둘이면 배율 = 상성(공격, 주) × (1 + 0.5 × (상성(공격, 부) − 1)) — `UGrimDamageExecution`(마법 · 생물 공격 모두 같은 GE).
- **주 · 부 구분 방법**: 부속성에는 표지 태그 `SubElement.<같은 이름>` 을 함께 단다(`UGrimDamageExecution::GetSecondaryMarkerTag`). 피해 계산은 대상 태그에서 `Element.*`(Element.None 제외)를 모아 **표지가 붙은 것 = 부, 나머지 첫째 = 주**. 태그 묶음 순서(ASC 태그 개수 컨테이너는 순서를 지키지 않는다)에 기대지 않으려고 표지를 썼다. 표지 없이 둘이면 순서대로(정하지 않은 동작).
- 반영 비율 0.5 는 `UGrimDamageSettings::SecondaryElementWeight`(ini).
- 지금 상성 표는 6속성(10속성 표는 코드 반영 전)이라 풀 · 그림자술 행이 없다 → 그 둘은 ×1. 10속성 표가 들어오면 식은 그대로 맞는다.

## 고유 능력

| 능력 | 지금 하는 것 | 다음 |
|---|---|---|
| 씨앗 퍼뜨리기 (`Creature.Ability.SeedSpread`) | `SeedSpreadInterval`(2초)마다 발밑 `SeedSpreadRadius`(1.5m) 안의 `SeedSpreadMaterial`(`Material.Consumable` — 마른 풀) 사물에 `Element.Earth.Plant` 자극(출처 Creature, 세기 0.5). 잠 · 싸움 중엔 안 한다 | 반응 규칙표에 「탄 풀 + 풀 자극 → 다시 남」 행이 들어오면 눈에 보인다(Interaction 갈래 몫 — 지금은 행이 없어 아무 일 없다) |
| 물 위 달리기 (`Creature.Ability.WaterRun`, `WaterMovement = RunOnSurface`) | 안 탔을 때: 물 볼륨 안에서 부력 `WaterRunBuoyancy`(1.6)로 수면에 떠 달리기 속도로 헤엄. 탄 채: 수면에 붙여 `MOVE_Flying` 으로 달림(아래 「탑승」) | 진짜 물 · 지형이 오면(갈래 W) 볼륨 · `Grim.Water` 표면을 놓고 사람이 본다 |
| 그림자 걸음 (`Creature.Ability.ShadowStep`) | 사냥 · 싸움 중, 밤 + 불빛 없음 + 표적이 `ShadowStepMinTargetDistance`(4m) 밖이면 `ShadowStepSeconds`(3초) 숨음(`Creature.State.ShadowHidden`, 눈만 보임, 조준 · 포식자 감지 안 됨). 덮치거나 · 맞거나 · 빛(`Element.Light`) · 불 자극이면 풀리고 `ShadowStepCooldown`(8초) | 빛 마법 · 신성이 10속성으로 나뉘면 `ShadowRevealElements` 만 고친다 |

## AI (서버)

- **StateTree · BT 를 쓰지 않고 C++ 상태 기계 + 순수 판단 함수**로 했다. 까닭: (1) StateTree · BT 는 바이너리 에셋이라 헤드리스 파이썬으로 만들기 · 리뷰하기가 어렵고 사람이 에디터에서 손봐야 한다(CLAUDE.md — 블루프린트 변경은 사용자 몫), (2) 판단을 `GrimCreatureMath::Decide(감각, 기질)` 순수 함수로 두면 자동화 테스트로 바로 검증된다, (3) M3 의 상태 7개는 우선순위 한 줄로 충분하다. 상태가 늘거나(영역 다툼 · 작업 · 탑승) 디자이너가 손봐야 하면 `Decide` 를 StateTree 조건 · 평가자로 옮긴다 — 감각 구조체 · 상태 이름이 그대로 StateTree 의 입력 · 상태가 된다.
- 주기 `ThinkInterval`(0.25초, 생물마다 시작을 흩음)마다 감각 `FGrimCreatureSenses` 를 모은다: 체력 비율, 불붙음, 활동 시간, 위협(플레이어 · 포식자가 `PerceptionRadius` 안 — 잠들면 × `SleepPerceptionScale`), 덤빌 거리(`AggroRadius`), 맞음(기억 안의 때린 이, `ChaseGiveUpDistance` 안), 먹이(먹이 관계 표 · `HuntRadius`), 불빛(타는 것 `LightAvoidRadius` 안 — 빛 피함 · 그림자 걸음 종만).
- **판단 우선순위**: 불붙음 → Flee / 빛 피함 + 불빛 → Flee / 위협 + 체력 ≤ 도망 비율 → Flee / 겁 많음 + 위협 · 맞음 → Flee / 맞음 → Fight(공격 없으면 Flee) / 공격적 + 활동 시간 + 덤빌 거리 → Fight / 활동 시간 밖 → Sleep / 육식 + 먹이 → Hunt / 그 밖 → 한가함(Idle · Wander · Graze 를 `CalmWeights` · `CalmActivitySeconds` 로 번갈아 — 풀 뜯기는 초식만).
- **행동**: Flee = 위협 반대쪽 `MoveStepDistance` 앞(±30° 흔듦), `FleeSafeDistance` 밖이면 멈춤. Fight · Hunt = 달려가 사거리 × 0.9 안이면 멈춰 `TryAttack`(준비된 공격 중 가중치로 하나). Wander = 집(처음 자리) 둘레 `WanderRadius`. Sleep = 멈춤(웅크림 연출).
- **이동**: 매 프레임 목표로 `AddMovementInput`(내비 메시 없이 곧게). 지형 통합(갈래 W) 때 내비 메시가 생기면 `MoveToLocation` 으로 바꾼다.
- 먹이 관계 `CreatureEcology.csv`: `BlackDog → Jackalope`(Priority 1). 포식자는 피식자에게 위협이 된다(재칼로프는 검은 개를 보면 도망 — 숨은 개는 못 본다).
- 날씨 반응(비 → 불 생물 숨음) · 영역 다툼은 아직 없다.

## 종 행동 — 맨드레이크 · 세이렌 · 검은 개

> 스펙: [생물 행동](../spec/creature-behaviors)(Q203 · Q210 · Q211), 참고 조사 [팰월드 수상 팰](../spec/palworld-water-pals). 코드: `Source/Grimoire/Creatures/GrimCreatureBehavior.cpp`(AGrimCreature 멤버) · `GrimCreatureAIController.cpp`(`ThinkBehavior` · `ThinkGuard`) · 순수 판단 `GrimCreatureMath`. 테스트 `Grimoire.Creatures.Behavior.{Math, Assets, Mandrake, Siren, Guard, LampAvoid}`.

### 종 정의 필드(묶음 Behavior)

| 필드 | 쓰는 종 | 값(맨드레이크 / 세이렌) |
|---|---|---|
| `Burrow` `FGrimCreatureBurrowTuning` | 맨드레이크 | 켬 · 땅속 비율 0.78 · 튀어나옴 0.6초 · 비명 400cm · 기절 2초 · 전투 끝 뒤 다시 묻힘 30초 · 전투 끝 = 조용 10초 + 반경 1200cm 비움(Q312) · 생물도 기절(Q300) |
| `Hover` `FGrimCreatureHoverTuning` | 세이렌 | 켬 · 뜨는 높이 80cm · 높이 맞춤 4/초 · 떠오르내림 8cm/2.4초 · 꼬리 물결 14cm/1.3초/140cm |
| `Song` `FGrimCreatureSongTuning` | 세이렌 | 켬 · 반경 1000cm · 노래 3초 · 혼란 3초(젖음 ×1.5) · 걸음 ×0.6 · 생물 붙잡힘 3초 · 쿨다운 15초 · 시작 거리 900cm |
| `Watch` `FGrimCreatureWatchTuning` | 세이렌 | 경고 700cm · 경고 울음 6초마다 · 방범 반경 1500cm(거점 밖에서만 — 거점 안이면 거점 영역) · 주인 알림 30초마다 · 주인을 때린 상대 기억 10초 |
| `WorkTags` (`Creature.Work.*`) | 둘 다 | `Creature.Work.Handiwork.Farming` / `Creature.Work.Guard` — 생물 메뉴 「일: 손재주(농사)」 · 「일: 방범」. 거점에서 이 적성의 일을 한다([거점 일꾼](./creature-work)) |
| `DryCapScale` | 맨드레이크 | 0.34 — 비 오지 않을 때 구역 상한 × 이 값(비 온 뒤 많이) |

공통 수치는 `[/Script/Grimoire.GrimCreatureSettings] Behavior` — 귀 막음 태그 `State.EarsCovered` · 젖음 `State.Wet` · 빛 가장자리 여유 200cm · 비 문턱 0.2 · 비 온 뒤 1200초 · 비 온 뒤 돋음 ×4 · 소리 고리 점 20 · 0.7초 · 소리 넷(비명 · 노래 · 울음 · 혼란 웅웅거림) · 혼란 비틀거림 입력 0.55 · 주기 1.2초 · 혼란 먹먹함 900 Hz · 음량 ×0.75 · 몸 숙임 18° · 흔들림 7° · 머리 위 점 3.

### AI 상태(뒤에 더함 — 번호는 그대로)

`Buried`(묻힘) · `Emerging`(튀어나옴) · `Stunned`(기절 · 붙잡힘) · `Sing`(노래) · `Wary`(거리를 두고 지켜봄 — 불빛 가장자리 서성임 · 경고 울음). AI 상태는 이미 복제되므로 각 기기는 상태가 바뀔 때(`HandleLocalStateFX`) 겉모습 · 소리를 낸다 — 새 복제 값은 울음 수 `CryCount`(uint8) 하나뿐이다.

판단 `GrimCreatureMath::Decide` 맨 앞에 **기절 → 묻힘 → 노래**(불붙음보다 먼저 — 그 상태가 끝날 때까지 그대로). 그다음 기존 순서에 둘을 끼웠다: 빛 피하는 종은 **싸울 상대 · 먹이가 켜진 불빛 안이면 `Wary`**(Fight · Hunt 대신), 경계 종(`Watch.WarnRadius` > 0)은 활동 시간에 플레이어가 경고 거리 안이면 `Wary`.

### 맨드레이크 — 묻힘 · 비명

1. 서버: 야생이면 `InitBehaviorServer` 가 `Buried` 로 시작한다(접혔다 펼쳐도). 묻힌 동안 판단은 늘 `Buried` — 위협에도 도망치지 않는다.
2. 각 기기: `RefreshPose` 가 부위 경계 높이 × `SinkRatio` 만큼 몸(BodyRoot)을 땅속으로 — 진짜 메시(3D 세션 `SM_Mandrake`)의 잎 다발만 보인다. 캡슐 · 조준점은 그대로라 잎 다발을 겨눠 때릴 수 있다.
3. 피해(`HandleHealthChanged` — 마법 · 기본 공격 · 생물) 또는 파크툼 볼트(`UGrimTamingSubsystem::TryTame` 이 굴림 전에)가 `WakeFromBurrow(때린 이)` → `Emerging` + `ScreamNow()`: 반경 안 플레이어마다 `UGrimCreatureStunEffect`(2초 — 걸음 배율 0(바닥 0.01) · `Status.Stunned` → ini `CastBlockingTags` 가 시전 · 주먹질을 막음, 귀 막음 태그가 있으면 건너뜀), `Burrow.bStunCreatures` 면 둘레 생물마다 `StunCreature(2초)`(AI `Stunned`). 각 기기는 `Emerging` 을 받아 비명 소리 · 연둣빛 소리 고리를 내고 0.6초 동안 몸을 끌어올린다.
4. 0.6초 뒤 `FinishEmerge` → 다음 판단에서 겁 많은 종 규칙대로 때린 이에게서 도망.
   - **리깅 몸(12-04)**: 묻힘 · 솟음은 `BodyRoot` 를 옮기고 리깅 몸(`RigBodyMesh`)은 그 자식이라 코드 변경 없이 그대로 돈다. 몸 높이는 뼈대 메시의 쉰 자세 경계(`GetBodyBounds` — 위쪽 경계 넓히기 포함)라 맨드레이크는 위쪽 넓히기를 0 으로 둔다(묻히는 깊이 31 cm 그대로). 묻힌 동안 · 솟는 동안은 `idle` 동작, 달아날 때 `run`(520 cm/s), 가라앉으면 `walk` — 확인 `shoot_creature_burrow.ps1`([QA-CRE-201](../qa/creatures)). 솟는 동작 · 비명 자세는 아직 없다([퀄업 13](../art/rigging-guide#later-polish)).
5. **전투 끝 → 30초 → 다시 묻힘**(Q301 · Q312 · Q338): 「전투 끝」은 공용 전투 상태([전투 상태](./combat-state) — `UGrimCombatStateComponent`, 생물 기본 컴포넌트)가 정한다. 맞음(상대 있는 피해) · 공격 발동(`TryAttack`) · 화남(`NoteAttacker`) · 땅에서 끌려 나옴(`WakeFromBurrow`)이 싸움을 알리고, 컨트롤러는 판단마다 `GetCombatState()->IsCombatOverAt`(조용 10초 · 12 m 안 위협 — 화나게 한 이 · 플레이어 · 야생 공격적 종 · 화난 생물 — 없음, 종 `CombatQuietSeconds` · `CombatClearRadius` 가 0 보다 크면 덮어씀)을 보고, 처음 끝난 때를 `CalmSince` 로 적어(로그 「전투 끝」) `ShouldRebury`(30초)면 `Rebury()` → 다시 `Buried`. 그사이 위협이 들어오면 처음부터 다시 센다.

### 세이렌 — 공중 유영 · 노래 · 울음 · 방범

- **공중 유영**: `InitBehaviorServer` 가 `MOVE_Flying` · 비행 감속 1200 · `MaxFlySpeed` = 걷기/달리기(`SetRunning` 이 함께 바꾼다). 서버 틱(`TickHoverServer`)이 아래로 WorldStatic 트레이스 → `CalcHoverVerticalSpeed`(목표 = 바닥 + 80cm × 크기 + 캡슐 반높이, ±400cm/s) 만큼 `SafeMoveUpdatedComponent` 로 위아래만 옮긴다 — 수평은 AI 이동 입력 그대로, 위치는 Character 이동 복제. 물 볼륨 안이면 `MOVE_Swimming`(헤엄). 바닥이 멀면(낭떠러지 · 바다 위) 천천히 내려온다.
- **겉모습**(각 기기 틱 — 복제 없음): BodyRoot 떠오르내림(사인, 개체마다 위상), 부위마다 처음 자리에서 몸 뒤쪽 거리에 따라 `CalcTailWaveOffset` 만큼 옆으로 — 머리에서 꼬리로 흐르는 물결. 꼬리는 충돌이 없어 지형에 끼이지 않는다(팰월드 Jormuntide 사례).
- **홀림 노래**(야생): 판단이 `Fight` 이고 상대가 900cm 안 · 쿨다운 끝이면 `StartSong(false)` → `Sing` 3초(쿨다운은 시작부터 15초). 노래 중 맞으면 `CancelSong`. 끝나는 순간 `FinishSong` 이 반경 1000cm 안 플레이어마다 **혼란** `UGrimCreatureConfuseEffect`(Q302 — 3초, 젖었으면 ×1.5: 이끌림의 규칙을 `CalcSoundSeconds` 로 그대로, 걸음 ×0.6, `Status.Confused`). 각 기기는 `Sing` 동안 0.9초마다 청록 소리 고리, 첫 고리에 노래 소리.

### 혼란(Q302) — 머리 감싸기 · 먹먹함 · 비틀거림

- **서버**: 혼란 GE 스펙에 SetByCaller 로 시간 · 걸음 배율, **효과 레벨에 씨드**(1 ~ 2^20, 서버 난수)를 싣는다 — SetByCaller 는 `TMap` 이라 클라이언트로 복제되지 않는다(처음엔 씨드를 SetByCaller 에 실었다가 클라이언트가 0 을 읽었다). 레벨은 이 효과의 다른 값에 쓰지 않는다. 비틀거림 세기 0.55 · 주기 1.2초는 공통 ini(`Behavior.ConfuseStaggerInput` · `ConfuseStaggerPeriod`). 로그 「소리 GrimCreatureConfuseEffect → <폰> 3.0초 씨드=N」. 시전은 막지 않는다(`CastBlockingTags` 에 없음 — 기절과 다름).
- **복제**: 플레이어 ASC 는 Mixed — 효과(스펙의 레벨 · 길이 · `StartServerWorldTime`)는 걸린 본인에게, 태그 `Status.Confused` 는 모두에게. **새 복제 값 없음.**
- **각 기기**(`UGrimCreatureStatusFXSubsystem` 틱): 게임 상태의 플레이어마다 태그를 보고
  - 걸린 모든 플레이어: 캐릭터 메시를 부모 공간에서 앞으로 18° 숙이고 좌우 ±7° 흔든다 + 청록 점 셋이 **머리 뼈(`head`) 위 30 cm** 를 반지름 30 cm 로 돈다(숙이면 같이 내려온다 — 캡슐 꼭대기 기준이면 숙인 머리에서 떨어져 보였고, 반지름이 작으면 큰 모자에 가렸다) — **임시 머리 감싸기**(애니메이션 몽타주가 생기면 바꾼다). 풀리면 원래 회전으로.
  - 걸린 본인(로컬 조종 폰): ① `GetConfusion` — 가장 늦게 끝나는 혼란 효과의 씨드(레벨) · 경과(서버 월드 초 − 효과 시작 시각) → `GrimCreatureMath::CalcStaggerInput(씨드, 경과, 주기)`(크기 0.35~1 의 휘청이는 2D 방향, 같은 씨드 · 같은 초면 어느 기기나 같다) × 세기 0.55 를 `AddMovementInput` — **소유 기기가 더하는 입력**이라 이동 예측이 서버로 보내 같은 결과(서버가 밀지 않으니 보정으로 끊기지 않는다). ② 먹먹함: 런타임 `USoundMix`(Master · 기본 사운드 클래스와 그 아래 모두, 저역 통과 900 Hz · 음량 ×0.75, 들어감 0.25초 · 빠짐 0.6초)를 push, ③ 웅웅거림 `S_Creature_ConfuseHum`(2초 되풀이 합성음 — **임시**)을 2D 로. 풀리면 pop · 멈춤. 로그 「혼란 시작 <폰> 씨드=N」 · 「혼란 끝」.
- **경고 울음**(야생): `Wary` 이면 6초마다 `Cry()`(울음 수 +1 → 각 기기 울음 소리 · 하늘색 고리), 경고 거리의 0.7 안이면 물러선다.
- **방범**(길들임, Q304): `ThinkTamed` 앞에서 `ThinkGuard` — 명령이 기다리기 · 풀어놓음(`Roam`)일 때 집(상자 → 집 자리 → 기다린 자리)을 기준으로 **지키는 곳**을 정한다: 집이 거점 안이면(`UGrimBaseSubsystem::FindBaseAt`) 그 거점 영역(`AGrimBaseCore::IsInside` — `BaseRadius`), 아니면 집 둘레 `GuardRadius` 1500cm. 노리는 순서
  1. (b) **주인을 때린 상대** — 주인의 `UGrimTamerComponent`(서버)가 PlayerState ASC 의 체력이 줄 때 효과 원인(원래 시전자 → 없으면 일으킨 것)을 적어 둔다(`NoteOwnerHurtBy` — 플레이어 · 자기는 적지 않음). `GetRecentAttacker(10초)` 이고 **맞은 자리가 지키는 곳 안**이면 그 상대.
  2. (a) 지키는 곳 안의 **야생 적대 생물**(공격적 종 · 화난 생물, 숨은 것 제외)과 **침입자 폰**(생물 · 플레이어가 아닌 폰 중 `Faction.Intruder` 를 ASC 태그나 액터 태그로 단 것 — [사냥꾼](./hunters)이 둘 다 단다(2026-12-06), 나중의 약탈자 NPC 도), 가장 가까운 것.
  찾으면 ① 울음 + 주인 알림 「<이름> 이(가) 침입자(<이름>)를 알린다」 · 「… 주인을 때린 <이름> 에게 달려든다」(30초마다, 주인이 접속해 있으면 어디 있든) ② `StartSong(true)` — 끝에 반경 안 적대 생물만 3초 붙잡힘 ③ 싸움(`TryAttack` — 생물이 아닌 상대도). 로그 「방범 … 영역=거점|집 둘레」. 물이 없어도 된다.
- **말하지 않는다**: 대사 · 자막 · 말소리 경로가 없다. 소리는 `S_Creature_SirenSong`(3초 허밍 선율) · `S_Creature_SirenCry`(0.7초 울음) 둘.

### 검은 개 — 켜진 등잔 피하기(Q203)

- 감각(`GatherSenses`, 빛 피하는 종만): 싸울 상대(때린 이 → 덤빌 거리 안 플레이어)와 먹이 둘레 `LightAvoidRadius`(900cm — 돌 등잔 불빛 반경과 같다) 안에 `State.Burning` 인 것(돌 등잔 `AGrimReactiveProp` · 모닥불 · 타는 것)이 있나 → `bFightTargetInLight` · `bPreyInLight`. 자기가 불빛 안이면 전처럼 `Flee` 가 먼저.
- `Wary`: `CalcLightEdgePoint`(빛 가운데 → **자기 쪽**, 반경 + 200cm — 상대 쪽으로 잡으면 빛을 가로질러 들어간다)로 걸어가 서성인다. 상대가 빛 밖으로 나오면 다음 판단(0.25초)에서 `Fight`. 등잔이 꺼지면(돌풍 · 물 · 비 · 아침) 바로 덤빈다.
- 배회 목표가 켜진 불빛 안이면 그 배회를 건너뛴다.
- 등잔 쪽 코드는 바꾸지 않았다(상태 복제 · `GetStateIntensity` 그대로).

### 런타임 서식 구역 · 비 온 뒤

- 맵 파일(`L_OpenBeta` — 마법탑 세션 몫)을 고치지 않고 생물을 놓으려고, 서버가 맵을 시작할 때(`OnWorldBeginPlay`) `CreatureHabitats.csv`(`FGrimCreatureHabitatRow` — 맵 · 종 · 가운데 · 반크기 · 상한 · 태그 · 씨앗)에서 그 맵 줄마다 `AGrimHabitatVolume` 을 스폰한다(`SpawnRuntimeHabitats`). 지금 줄 열: 맨드레이크 서쪽 연못 갈대(상한 3) · 작은 농가 밭(3), 세이렌 탑 곶 남서 바닷가(2), 흙닭 에르트헨 작은 농가 밭(4) · 탑 둘레 북동 기슭(3 — [흙닭 에르트헨](#erdhenne)), 볼퍼팅어 서쪽 풀밭 허브 자리 곁(3 — [볼퍼팅어](#wolpertinger)), 불씨여우 봉화 언덕 서쪽 비탈 돌집 터 곁(2 — [불씨여우](#foxfire-fox)), 구릉 멧돼지 거대 고목 언덕 남쪽 기슭(1 — [구릉 멧돼지](#hill-boar)), 바로메츠 양 꽃길 초원 동쪽(4 — [바로메츠 양](#barometz)), 위스프 나방 서쪽 연못 갈대 곁(6 · 밤에만 — [위스프 나방](#wisp-moth)), 재칼로프 탑 문턱 묶음 4번 굴 곁(3 — 탑 둘레 흥미지점, [탑 문턱 묶음](../dev/tower-poi), Q452 나 ①). 성능 측정 자리(`Scripts/Perf/measure.ps1`)에서 110 m 넘게 떨어뜨렸다(펼침 반경 60 m).
- **함정 — 줄의 가운데 Z**: 펼칠 때 땅은 기록 자리의 Z + `GroundTraceUp`(10 m)에서 Z − `GroundTraceDown`(50 m)까지만 찾는다(`FindGround`). 땅이 그 창보다 높으면 땅속에서 쏘게 되어 「바닥이 없다」로 기록이 접힌 채 남는다 — 구역은 생기고 개체군도 차 있는데 아무것도 안 나오고, `Grim.Creature.Eco` 에 「펼침 0 · 접힘 N」 이 찍힌다. 2026-12-04 에 작은 농가 밭이 그랬다: 가운데 Z 3000 인데 땅은 41 ~ 47 m(지형 스냅숏에서 읽음 — 탑 둘레 줄은 Z 3500 · 땅 38 m 라 펼쳐졌다) → 에르트헨 밭 줄은 Z 4400 으로 올렸다([QA-CRE-180](../qa/creatures)). 같은 자리의 맨드레이크 밭 줄(`OpenBeta_Mandrake_SmallFarm`)도 같은 까닭으로 접힌 채였다 — 같은 날 Z 3000 → 4400 으로 올렸고, 다시 보니 두 줄 다 펼쳐진다(밭에 흙닭 4 · 맨드레이크 1 — [QA-CRE-183](../qa/creatures)). 새 줄은 가운데 Z 를 그 자리 땅 높이 언저리에 둔다.
- 비 온 뒤: `DryCapScale` < 1 종이 있는 구역은 갱신마다 `UGrimWeatherSubsystem::GetRainAmountAt(구역)` 이 0.2 이상이면 마지막 비 시각을 적고, `IsAfterRain`(지금 비 · 그친 뒤 1200초)이면 상한 그대로 · 돋는 시간 ÷4, 아니면 상한 × 0.34(최소 1). 마른 날 넘친 수는 회복 시간마다 접힌 기록 하나씩 줄인다(펼친 것은 건드리지 않는다).
- 복제 객체: 서식 구역은 복제하지 않는다. 생물은 그대로 전역 상한 `MaxActiveCreatures`(40) 안이고, 새 복제 값은 울음 수 하나.

### 나는 종 — 번개매 {#flight}

Q382 ①(2026-12-03). 새를 게임에서 보려는 최소 행동이다: **떠오름 → 돌아다님 → 내려앉음 → 땅에서 쉼 · 걷기 → 다시 뜸**. 싸움 · 사냥 · 비행 탈것은 아직 없다. 코드 `GrimCreatureFlight.*`, 값은 종 데이터의 `Flight`(`FGrimCreatureFlightTuning` — `bEnabled` 가 꺼진 종은 달라지는 것이 없다).

- **단계는 서버만 안다**(`FGrimCreatureFlightBrain` — AI 컨트롤러가 하나 들고 있다). 공중에서는 `MOVE_Flying` 이고 이동 모드 · 자리 · 속도가 캐릭터 이동 복제로 가므로, 손님 화면도 같은 값으로 날갯짓 · 활공을 고른다. 따로 복제하는 변수는 없다.

| 단계 | 무엇을 | 다음 |
|---|---|---|
| `Ground` | 공통 판단이 그대로(쉼 · 걷기 · 잠) | `GroundSeconds` 가 지나면 떠오름. 달아날 때는 바로 |
| `Takeoff` | 앞으로 가며 `ClimbSpeed` 로 오름 | 순항 높이의 0.9 |
| `Cruise` | 처음 자리 둘레 `WanderRadius` 안을 돌아다님 | `AirSeconds` 가 지나면 내려앉음. 달아나는 동안은 안 내려앉음 |
| `Land` | 설 수 있는 마른 땅을 골라 비스듬히 내려옴 | 발이 바닥에 닿으면 땅. `StuckSeconds` 넘게 못 내리면 다시 돌아다님 |

- **내려앉을 자리**: 기본은 처음 자리 둘레(`WanderRadius` × 0.6) 안에서 지금 자리와 가장 먼 마른 땅 — 멀리 날아가 길게 미끄러져 내려온다(번개매 5 ~ 6 초). `bLandAhead` 를 켠 종(볼퍼팅어 — 12-04)은 **보는 쪽 앞, 지금 높이 ÷ `ApproachSlope` + `SlowSpeed` × 0.5 거리**(`GrimCreatureFlightMath::CalcLandAheadDistance` — 내려앉는 길의 높이가 꼭 지금 높이가 되는 거리라 들자마자 내려가기 시작한다)에서 고른다 → 내려앉는 시간이 높이에 비례한다. 앞이 막혔으면(물 · 벼랑) 좌우 35° · 70° 를 차례로 보고, 다 막혔으면 기본 방식으로 찾는다.

- **언제 나나**: 공통 판단(`Decide`)이 한가함이거나 도망일 때만. 싸움 · 잠(밤) · 기절 · 길들임이면 내려앉은 뒤 공통 판단이 맡는다. 번개매는 공격이 비어 있어 맞으면 떠서 달아난다.
- **움직임**: 새는 보는 쪽으로만 나아간다 — 매 프레임 몸을 목표로 조금 돌리고(`TurnDegreesPerSecond`) 그쪽으로 속도를 바로 준다(이동 입력은 쓰지 않는다). 높이는 아래 땅(물이면 수면)과 1초 앞 땅 가운데 높은 쪽에서 잰다.
- **공중에서 죽으면** 이동을 끄는 대신 떨어진다(`HandleDied`). 전리품은 몸에서 10 m 아래까지만 땅을 찾으므로 순항 높이는 그보다 낮게 둔다 — 낭떠러지 위에서 죽으면 공중에 남을 수 있다.
- **콘솔**: `Grim.Creature.Spawn ThunderHawk` 로 불러내고 `Grim.Creature.Act Fly ThunderHawk` 로 바로 뜨거나 내려앉힌다.
- **따라가는 카메라**: `Grim.Creature.Cam <종> [거리] [높이] [FOV] [둘레 각]`. `Grim.Creature.Dump` 의 ai 줄에 이동 모드 · 동작 · 자리 · 속도가 나온다.
- **동작 붙들기**(`AGrimCreature::RigBodyAssets`): 종 데이터는 부드러운 참조라, 비동기로 불러온 메시 · 동작을 액터가 붙들지 않으면 지금 안 트는 동작이 가비지 수집에 치워진다(공중에서 죽어도 날갯짓하던 까닭). 리깅 몸이 있는 모든 종에 해당한다.
- **테스트** `Grimoire.Creatures.Flight.Math`(단계 차례 · 높이 · 내려앉는 길 · 앞쪽 내려앉기 거리 · 돌기) · `Flight.World`(실제 월드에서 뜨고 내려앉기 — 번개매 값이 그대로인지도 본다) · `Flight.Hop`(볼퍼팅어의 한 번 뛰기가 3.5 ~ 6.5 초, 내려앉기 2.5 초 안). 촬영 `shoot_creature_flight.ps1`, 2인 확인 `pie_creature_flight.ps1`(언리얼 하나) — [QA-CRE-173 ~ 177](../qa/creatures).

### 날지 않는 새 — 흙닭 에르트헨 {#erdhenne}

Q386(2026-12-04 — 사용자 「당장 1지역에 나오는 애로 넣어봐. 번개매의 날개와 리소스를 참고해서 만들고 모델링에 따라 독특한 파츠는 따로 리깅해줘야해」). 리깅해 둔 새 다섯 가운데 1 번 지역(마법탑 · 온난 지대) 종인 흙닭 에르트헨을 **스스로 나오는 게임 종**으로 넣었다. 새 게임 코드는 없다 — 종 데이터 · 표 · 몸뿐이다(자동화 테스트의 종 수만 7 로 고쳤다).

| 무엇 | 값 · 자리 | 본으로 쓴 것 |
|---|---|---|
| 종 데이터 | `DA_Creature_Erdhenne`(`make_creature_species.py` 의 `ERDHENNE`) — 땅 · 풀, 소형, 온순, 낮, 초식, 무리 2 ~ 4, 체력 20, 걷기 36 · 달리기 180 cm/s, 캡슐 반지름 20 · 반 높이 30 cm(키 0.6 m), 공격 없음 → 맞으면 달아난다, 길들이기 1 서클 · 테라, 전리품 없음 | 번개매 줄의 짜임(`Flight` 는 꺼 둠 — 날지 않는 새) |
| 경보 | `Watch.WarnRadius` 450 · `WarnCryInterval` 5 — 낮에 플레이어가 4.5 m 안에 오면 `Wary` 가 되어 5 초마다 울고 물러선다 | 세이렌 경계 행동과 같은 코드 |
| 리깅 몸 | `RIG_BODY["Erdhenne"]` — `SK_Erdhenne_set` + `walk` · `run` · `idle` · `death`. 애님 땅 속도 = 이동 속도(36 · 180 → 재생 배율 1), 달리기로 넘어가는 속도 100, 배율 상한 2 | 번개매 줄(나는 칸 넷은 비움) · 경계 넓힘 35 · 5 cm |
| 독특한 부위 | 머리 위 **뜬 돌 셋**을 따로 뼈(`stone_1 ~ 3`) · 무게 · 키 · 재질 슬롯으로 — [리깅 기준 — 흙닭 게임 종](../art/rigging-guide#erdhenne-game) | — |
| 서식지 | `CreatureHabitats.csv` 두 줄 — `OpenBeta_Erdhenne_SmallFarm`(작은 농가 밭, 상한 4) · `OpenBeta_Erdhenne_TowerSide`(탑 언덕 북동 기슭, 상한 3). 성능 측정 자리에서 126 m 넘게 떨어뜨렸다. `L_OpenBeta` 는 저장하지 않았다 | 맨드레이크 · 세이렌 줄 |
| 먹이 사슬 | `CreatureEcology.csv` `BlackDog_Erdhenne` — 검은 개가 밤에 노린다(순위 2, 재칼로프 다음 — 로스터 먹이 사슬 1 번) | 재칼로프 줄 |
| 설정 | `DefaultGame.ini` `+Species=` 일곱째 | — |

- **없는 것**: 로스터의 「목축(알)」 · 「밤 습격 전에 운다」(거점 경보)는 없다 — 다가오면 우는 것까지다. 우는 동안 트는 동작 칸도 리깅 몸에 없어(`idle` · `walk` · `run` · `death` 넷) 세트의 선 날갯짓(`wingflap`)은 게임에서 안 나온다.
- **걷기 36 cm/s** 는 세트 `walk` 클립의 땅 속도에 맞춘 값이다(재칼로프 220 · 검은 개 150 에 견주면 느린 어슬렁). 빠르게 하려면 클립을 그 속도로 다시 굽는다(`blender_bird_actions.py --walk-speed`) — 종 값만 올리면 발이 미끄러진다.
- **로컬 전용 몸**: 이 PC 에는 Robin 날개를 이식한 `DA_Erdhenne_LocalBody` 가 걸려 있어 화면에는 그 몸이 보인다. 12-04 에 새 세트(뜬 돌 · 달리기 포함)에서 다시 이식해 가져왔고 게임에서 걷기 · 달리기 · 죽기가 안 깨진다([리깅 기준 — 로컬 몸](../art/rigging-guide#erdhenne-local) · [QA-CRE-182](../qa/creatures)). 문서 그림은 `Grim.Creature.LocalRigBody 0`(커밋된 몸)으로 찍었다.
- **확인**: `shoot_creature_ground.ps1 -Species Erdhenne …`(확인 맵에 불러내거나 `-Map L_OpenBeta -Go "Grim.Go Habitat.Erdhenne"` 로 스스로 나온 것을) — [QA-CRE-178 ~ 184](../qa/creatures). 경보 울음은 3 m 앞에 불러내 「울음 Erdhenne」 줄이 5 초마다 찍히는 것으로 봤다(QA-CRE-181).

<img src="/art/rigging/erdhenne-openbeta.jpg" alt="L_OpenBeta 탑 둘레 서식지에 스스로 나온 흙닭 에르트헨 — 옆 · 앞 · 3/4 · 죽음(커밋된 몸)">

### 비막 활공 — 볼퍼팅어 {#wolpertinger}

Q389 ①(2026-12-03 — 사용자 「389 ① 바로 넣음」). 볼퍼팅어도 1 번 지역 게임 종이다(12-04 — 종 에셋 `DA_Creature_Wolpertinger` · 설정 `+Species=` 여덟째 · 서식지 줄 · 자동화 테스트의 종 수 8). 종 값의 정본은 `make_creature_species.py` 의 `WOLPERTINGER` · `RIG_BODY["Wolpertinger"]`. 새 게임 코드는 없다. 활공은 [Q391](../spec/decisions#q391) ①(2026-12-04 — 사용자 「391 1번으로 ㄱㄱ」: 낮게 뛰어올라 짧게 활공)로 정했다 — 아래 활공 값이 그 값이다.

| 무엇 | 값 · 자리 | 왜 |
|---|---|---|
| 종 데이터 | 바람 · 땅, 소형, 겁 많음(알아챔 9 m), 낮, 초식, 무리 2 ~ 3, 체력 15, 걷기(한가할 때 뜀) 85 · 달리기 135 cm/s, 캡슐 반지름 15 · 반 높이 15 cm(키 0.3 m · 꼬리까지 0.6 m), 공격 없음, 길들이기 1 서클 · 벤투스, 전리품 없음 | 로스터의 「경계」 에 맞는 기질 값이 없다(`Timid` · `Docile` · `Aggressive`) → 겁 많음으로 두고 알아채는 거리를 재칼로프(14 m)보다 줄였다 — 더 가까이 가야 달아난다 |
| 리깅 몸 | `SK_Wolpertinger_set`(뼈 41 · 슬롯 몸 + 막 — [리깅 기준 — 비막](../art/rigging-guide#patagium)) + `hop`(걷기 칸) · `run` · `idle` · `death`. 애님 땅 속도 = 이동 속도(85 · 135 → 재생 배율 1 — 걷기 칸은 한가할 때 뜀 0.5 초 · 한 뜀 42 cm, 달리기는 다람쥐 뜀 0.42 초 · 한 뜀 56 cm, 죽기는 1.25 초, 12-04), 달리기로 넘어가는 속도 110(앞 70), 멈춤 문턱 `IdleSpeed` 8(기본 15) | 세트 클립을 `rig_check.py` 로 잰 땅 속도 |
| 활공 | [나는 종](#flight) 짜임을 낮고 짧게 쓴다: `Flight` 순항 높이 **1.3 m** · 속도 380 · 오름 260 · 내림 200 cm/s · 높이 따라가기 3 /초 · 내려오는 기울기 0.6 · **앞쪽에 내려앉기**(`bLandAhead` — 약 2.8 m 앞) · 도는 빠르기 120°/s · 돌아다니는 반경 18 m · 땅 25 ~ 45 초 · 미끄러지기 2 ~ 3 초(한가할 때 — 한 번 뛰기 전체는 5 초 안팎) — 「땅에서 떠올라 난다」 가 아니라 「뛰어올라 짧게 미끄러진다」 로 읽히게 낮췄다(메인 12-04. 짜임이 받는 최저 순항 높이는 1 m 이고, 비탈에서 다음 판단 전에 땅이 올라오는 몫으로 0.3 m 를 더 뒀다). 나는 칸 = 이륙 `spread`(막 펴기 0.5 초 한 번) · 날갯짓 `glide`(되풀이) · 착지 `fold`(막 접기 0.5 초 한 번). 활공 칸은 비운다 | 메인 「활공을 AI 가 언제 쓰는지는 지금 있는 행동 짜임 안에서 가장 단순한 것으로」. 같은 클립을 날갯짓 · 활공 두 칸에 넣으면 내려오기 시작할 때 칸이 바뀌며 처음부터 다시 돈다 |
| 서식지 | `CreatureHabitats.csv` `OpenBeta_Wolpertinger_HerbPatch` — 서쪽 풀밭 허브 자리 곁(지도 905 · 585, 월드 X 20500 · Y −9500), 땅 36.6 ~ 40.6 m → 가운데 Z 3900, 반경 12 m, 상한 3, `Habitat.Meadow`. 성능 측정 자리에서 119 m 넘게 떨어짐(door 190 · path200 119 · pond 220 · toweryard 181 · tower 225 m) | 로스터의 「고목 · 숲 가장자리」 에 맞는 태그가 없다(서식지 태그는 C++ 네이티브 — 새 태그는 Source 변경) → 풀밭으로 |

- **알고 넣는 것**: `Flight` 가 켜진 종은 달아날 때 달리지 않고 바로 뜬다(번개매와 같다) — 야생 볼퍼팅어의 `run` 은 날 수 없을 때(길들인 뒤 따라오기)만 나온다. 땅에서 스스로 뛰어올라 미끄러지는 것도 날다람쥐답지는 않다(높은 데서 뛰어내려 미끄러지는 것이 맞다) — 이대로 둘지 · 뺄지 · 올라가 뛰어내리는 행동을 새로 만들지를 [Q391](../spec/decisions#q391) 로 물었고, 답은 ①(이대로 — 낮게 뛰어올라 짧게 활공)이다.
- **달아날 때는 계속 떠 있다**: 나는 종은 달아나는 동안 내려앉지 않는다(`GrimCreatureFlightMath::NextPhase` — 「공중 2 ~ 3 초」 는 한가할 때만 맞다). 공중에서는 위협에서 멀어지는 쪽으로 가는 것이 아니라 처음 자리 둘레(`WanderRadius`)의 아무 점으로 가므로, 플레이어가 알아채는 거리(9 m) 안에 있는 동안 1.3 m 높이로 그 둘레를 돈다. 맞았으면 때린 쪽을 잊을 때까지(공용 AI 설정 `ProvokedMemorySeconds` · `ChaseGiveUpDistance`)도 떠 있다. **종 값만으로 달아날 때의 공중 시간을 묶을 수는 없다** — 간접으로 줄이는 값 둘뿐이다: 알아채는 거리(9 m — 좁을수록 빨리 끝남)와 돌아다니는 반경(12 → 18 m 로 넓힘 — 9 m 밖의 점이 많아져 빨리 벗어남). 「몇 초 활공 → 착지 → 다시 뜀」 은 Source 를 고쳐야 하고, 고치지 않는다([Q391](../spec/decisions#q391) ① — 달아날 때는 달아나기가 끝날 때까지 그 둘레를 떠서 도는 것으로 정함).
- **한 번 뛰기 = 5 초 안팎(12-04 고침 — Source + 종 값)**: 처음 넣은 값으로는 한가할 때 한 번 뛰어오르면 **공중에 9.7 ~ 11.8 초** 있었다(네 번) — 사용자가 Q391 ① 에서 고른 말은 「공중 2 ~ 3 초」 인데 그것은 순항 몫만이었고, 떠오르기 1.75 초 + 순항 2.5 ~ 3 초 + 내려앉기 5.2 ~ 7.3 초였다. 내려앉기가 긴 까닭은 내려앉을 자리를 처음 자리 둘레의 **먼 곳**(5 ~ 15 m 밖)에서 골라 1.3 m 높이로 거기까지 날아갔기 때문이다(번개매에 맞춘 짜임). 그래서 떠다니는 것처럼 보였다. 고친 것: 내려앉을 자리를 보는 쪽 **앞 약 2.8 m**(지금 높이 ÷ 기울기 0.6 + 0.7 m — [나는 종 — 내려앉을 자리](#flight) `bLandAhead`)에서 고르고, 높이를 늦지 않게 따라가도록 `HeightRate` 1.5 → 3 · `DescendSpeed` 120 → 200 cm/s · `ApproachSlope` 0.3 → 0.6. **고친 뒤 게임에서 잰 값**: 네 번 뛰어 5.50 · 5.00 · 5.25 · 5.04 초(뛰어오르기 0.8 ~ 1.0 초 + 미끄러지기 2.25 ~ 3.0 초 + 내려앉기 1.5 ~ 1.75 초 — 판단 주기 0.25 초 단위). 맞은 뒤에는 0.19 초에 뜨고 11 초 떠서 돌다 1.75 초에 내려앉았다. 자동화 `Flight.Hop`: 세 번 4.15 · 4.15 · 4.40 초(내려앉기 1.30 ~ 1.35 초 · 가장 높이 130 cm). 번개매 값은 그대로다(`bLandAhead` 기본 꺼짐 — `Flight.World` 가 값을 본다). 달아날 때 「달아나기가 끝날 때까지 떠서 돎」 은 그대로 뒀다(사용자가 고른 것). 순항 때 캡슐 높이 Z 144(땅에서 약 1.3 m — 선 사람의 가슴께). 맞으면 0.03 초 뒤 뜨고 12.1 초 뒤에야 내려앉기 시작한다. 플레이어가 6 m 곁에 서 있으면 바로 떠서 달아나는데, 두 번 찍어 한 번은 22 초 내내 떠 있었고(`Land → Cruise` 네 번) 한 번은 14.6 초 뒤 15 m 밖에 내려앉아 걸었다. `L_OpenBeta` 에서는 셋이 가운데에서 14 ~ 17 m 까지 나가고, 비탈 위에서는 활공이 땅에서 더 높아 보이며, 땅에서는 30 cm 몸이 풀에 거의 가린다.
- **착지 뒤 몸이 땅에 묻히던 것(12-04 고침 — 데이터)**: 처음 넣은 세트는 `spread` · `glide` · `fold` 가 뿌리 뼈를 13.5 cm 들어 올렸다(블렌더에서 떠 보이게). 게임의 땅 붙이기(`RefreshPose`)는 **상태가 바뀔 때만** 몸의 가장 낮은 점을 땅에 맞추고, 리깅 몸의 경계 상자는 뿌리 뼈가 움직인 만큼 따라 움직인다(엔진 — 고정 경계 + 뿌리 뼈 이동). 그래서 활공 클립이 도는 중에 상태가 바뀌면 몸을 13.5 cm 내려 붙였고, 내려앉아 뿌리가 내려오면 다음에 걷기 시작할 때까지 다리가 땅에 8 ~ 13 cm 묻혔다(착지 셋 중 둘). 게임에서는 캡슐이 떠 있어 클립 안의 올림이 필요 없으므로 세 클립의 뿌리 올림을 지웠다(`art/tools/glb_root_lift.py` — [리깅 기준](../art/rigging-guide#wolp-root-lift)). 고친 뒤 착지 넷 모두 발이 땅에 닿는다. **같은 함정이 다른 종에도 있다** — 번개매 세트는 날갯짓 · 활공이 뿌리를 85 ~ 103 cm 올린다(이번에 본 착지 한 번은 멀쩡했다). 클립마다 지우지 않고 한 번에 막도록 **땅 붙이기가 뿌리 뼈 이동을 빼고 재게 고쳤다**(12-04 — `GetBodyBounds` 가 쉰 자세 경계를 쓴다, 위 「땅 붙이기 · 묻힘 깊이」). 번개매로 게임에서 봄: 맞고 떠서 달아남 → 날갯짓 중에 한가함으로 돌아옴 → 스스로 내려앉은 뒤 발 · 그림자가 땅에 붙는다(죽은 자리 z = 땅 z). 다만 이 장면은 옛 코드에서도 묻히지 않았다(상태가 바뀌는 순간의 자세에 달린 일이라 늘 나오지는 않는다) — 앞뒤 차이는 뿌리 올림 13.5 cm 인 옛 볼퍼팅어 로컬 몸으로 봤다: 옛 코드는 내려앉은 뒤 배까지 묻혀 다리가 안 보이고, 고친 코드는 네 발이 땅에 닿는다([QA-CRE-195](../qa/creatures)).
- **죽기(12-04 다시 구움 — 사용자 「볼퍼팅어 죽는 모션 왜저래?」)**: 앞 동작은 0.54 초 멈칫하다 0.17 초에 넘어가고, 다리를 쉼 자세(옆으로 벌린 별 꼴)로 되돌려 아래쪽 두 발끝에 몸이 걸친 채 끝났다(몸통이 땅에서 약 18 cm · 가장 높은 발끝 41 cm). 새 동작(1.25 초)은 첫 프레임부터 주저앉고 → 점점 빨리 옆으로 넘어가 다 눕고(90°) → 다리는 배 쪽으로 느슨하게, 머리 · 꼬리는 땅에 닿을 때까지 내려앉는다(끝 자세 가장 높은 점 18.6 cm = 몸 너비). 게임은 한 번 재생하고 끝 프레임에 멈춘다(`PlayAnimation(DeathClip, false)`). 땅에서 죽은 때 · 공중에서 죽은 때 모두 옆으로 누운 몸이 땅 · 그림자에 닿는다([QA-CRE-191](../qa/creatures)). 점검 표 · 앞뒤 프레임 줄 · 남은 것은 [리깅 기준 — 볼퍼팅어 죽기 · 다람쥐 뜀](../art/rigging-guide#wolp-bound).
- **달리기 = 다람쥐 뜀(12-04 다시 구움 — 사용자 「다람쥐들 뛰는 모션 … 토끼처럼 깡총깡총」)**: 앞 달리기는 회전 갤럽 0.29 초(네 발이 따로 · 종종걸음으로 보임)였다. 지금은 뒷발 둘이 함께 차고 → 길게 뜨고(0.125 초) → 앞발 둘이 함께 닿고 → 등을 둥글게 말며 뒷발이 앞발 떠난 자리 곁(0.8 cm 뒤)에 닿는 뜀이다 — 한 뜀 0.42 초 · 56 cm, 135 cm/s 에서 재생 배율 1(발 미끄러짐 0.4 cm). 꼬리는 닿을 때 서고 뜰 때 눕는다. 자세의 차례는 사용자가 가리킨 영상에서, 시간 · 거리 · 높이는 게임 속도에서 정한 설계 값이다(영상의 뛰는 장면이 모두 느린 화면이라 실제 박자는 못 쟀다). 뛰는 높이를 뿌리 뼈가 아니라 골반 뼈가 옮기게 구워(`--lift-bone`) 뛰는 중에 상태가 바뀌어도 몸이 묻히거나 뜨지 않는다. 야생 볼퍼팅어는 달아날 때 바로 뜨므로 이 달리기는 날 수 없을 때(길들인 뒤 따라오기)만 나온다([QA-CRE-192 · 193](../qa/creatures)). 걷기 칸은 같은 날 한가할 때 뜀으로 바꿨다(아래).
- **한가할 때 = 뜀(12-04 — 메인 「깡총깡총이 야생에서 보이게」)**: 달리기 뜀은 날 수 없을 때만 나와 야생에서는 거의 안 보였다. 그래서 돌아다닐 때(`Wander`) 쓰는 걷기 칸에 **뜀 클립 `hop`** 을 넣고 걷기 속도를 22 → 85 cm/s 로 올렸다(달리기로 넘어가는 속도 70 → 110) — **종 데이터만** 바꿨다. `hop` 은 달리기와 같은 다람쥐 뜀 짜임을 느리고 높게 따로 구운 것이다: 한 뜀 0.5 초(12 프레임) · 42 cm, 뜬 3 프레임에 땅과의 틈 4.3 → 7.1 → 6.1 cm(달리기는 1.7 ~ 4.1 cm) · 모음 4.8 cm([리깅 기준 — 한가할 때 뜀](../art/rigging-guide#wolp-hop)). 달리기 클립(`run`)과 네발 걷기 클립(`walk` 21.8 cm/s)은 세트에 그대로 있다 — 네발 걷기는 칸이 없어 야생에서 안 나온다(풀 뜯는 느린 걸음이 없어진 것이 이 길의 값). 돌아다니기 ↔ 멈춤은 전역 `CalmActivitySeconds`(3 ~ 8 초)를 따른다 → 한 번에 많게는 6 ~ 16 뜀(2.5 ~ 6.8 m) 뒤 3 ~ 8 초 멈춰 선다. 「두세 번 뛰고 멈춤」 까지 줄이려면 종마다 돌아다니는 시간을 두는 Source 가 있어야 한다(하지 않음). 게임에서 본 것: 돌아다닐 때 `anim=SK_Wolpertinger_sethop` · 속도 85.0 cm/s, 옆에서 2.25 초 서 있다가 3.6 초 뛰고(약 7 뜀 · 2.8 m) 다시 6 초쯤 섬 — 뒷발로 차고 → 몸을 펴고 뜨고(그림자와 떨어짐) → 앞발로 닿으며 엉덩이가 들리는 차례가 보인다. 앞 보기 12 초 동안은 내내 서 있어 앞에서 본 뜀은 게임 그림에 못 담았다(블렌더 그림에 있음)([QA-CRE-198](../qa/creatures)).
- **밤**: 낮 종이라 밤에는 `Sleep` — 잠 자세 클립이 없어 선 채 `idle` 이 돌고, `Grim.Creature.Act Fly` 에도 뜨지 않는다. 몸은 어둡고 막의 혈맥만 연녹으로 빛난다.
- **로컬 전용 몸은 쓰지 않는다(12-04)**: 이 PC 의 `Content\FabDerived\Wolpertinger\` 에 옛 확인용 몸(`DA_Wolpertinger_LocalBody` — 뿌리 올림을 지우기 전 세트)이 남아 있어 기본으로 그 몸이 보였다(내려앉은 뒤 묻히는 몸). 볼퍼팅어는 커밋된 몸이 정본이라 설정 `LocalRigBodySkip` 에 넣어 로컬 몸을 찾지 않게 했다([로컬 전용 리깅 몸 — 종마다 끄기](#local-rig-body)). `-Pre "Grim.Creature.LocalRigBody 0"` 없이도 커밋된 몸이 나온다. 폴더는 그대로 뒀다.
- **칸이 없는 동작**: 세트의 네발 걷기(`walk` — 12-04 부터, 걷기 칸을 뜀이 씀) · 느린 걷기(`walkslow`) · 막 가만히(`membrane_idle`)는 게임에 넣을 칸이 리깅 몸에 없다.
- **없는 것**: 도토리 저장고(굴을 파면 씨앗 · 견과) · 전리품(비막 조각) · 먹이 사슬 줄.
- **확인**: `shoot_creature_ground.ps1 -Species Wolpertinger -Distance 200 -Height 25 -Fly 22 -Run 14 -Pre "Grim.Creature.LocalRigBody 0"`(뜨기 → 내려앉기 · 맞은 뒤 12 초) · `-KeepPlayer`(플레이어가 곁에 있을 때) · 밤(`-Map L_CreatureCheck_Night -Time 0.02`) · `L_OpenBeta` 서식지(`-Go "Grim.Go Habitat.Wolpertinger"`) — [QA-CRE-185 ~ 190](../qa/creatures). 달리기 클립은 `GRIM_CREATURE_NO_FLIGHT=1` 로 종 에셋을 한 번 나는 짜임 없이 저장해 찍고 되돌렸다(시험용 — 그 에셋은 커밋하지 않는다). 죽기 · 달리기를 프레임 줄로 볼 때는 `-Run 12 -RunEvery 0.1 -FallShots 10 -FallEvery 0.15`([QA-CRE-191 ~ 193](../qa/creatures)). Q391 에 올린 그림 셋은 공유 노트 `wolpertinger-game/` 의 `q391-1-calm-hop` · `q391-2-player-near` · `q391-3-after-hit`.

<img src="/art/rigging/wolpertinger-game.jpg" alt="볼퍼팅어 게임 루프 — 땅 · 활공 · 죽음(새 죽기 — 옆으로 누움)을 옆 · 앞 · 3/4 에서(커밋된 몸)">

<img src="/art/rigging/wolpertinger-death-game.jpg" alt="볼퍼팅어 새 죽기 · 다람쥐 뜀 달리기를 게임에서 — 위 달리기 옆 보기 0.1 초 간격, 아래 죽기 0.15 초 간격과 끝 자세(커밋된 몸)">

### 1번 지역 새 종 — 불씨여우 {#foxfire-fox}

메인 12-04 「1번 지역 10종 가운데 남은 종」 — 명단의 불씨여우를 **스스로 나오는 게임 종**으로 넣었다(종 에셋 `DA_Creature_FoxfireFox` · 설정 `+Species=` 아홉째 · 서식지 줄 · 자동화 테스트의 종 수 9). 새 게임 코드는 없다 — 종 데이터 · 표 · 몸뿐이다. 범위는 **걷고 · 맞서고 · 죽는 데까지**다: 명단의 「기능」(포식 — 재칼로프 · 흙닭 사냥, 속성 작업 — 불 지피기)은 없다.

아래 수치는 모두 **임시 값(2026-12-04, 리깅 세션 제안 · 사용자 확인 전)**이다 — 명단([마법 생물 명단](../spec/creature-roster))에는 크기 · 성격 · 서식 · 시간만 있고 숫자가 없어, 재칼로프(체력 30) · 검은 개(70) 사이에서 잡은 제안을 메인이 「제안대로 넣되 임시 값」 으로 받았다. 정본은 `make_creature_species.py` 의 `FOXFIRE_FOX` · `RIG_BODY["FoxfireFox"]`.

| 무엇 | 값 · 자리 | 까닭 |
|---|---|---|
| 종 데이터 | 불 · 바람, 소형, **온순**(먼저 안 덤빔 · 맞으면 맞섬), **밤**(낮에는 잠듦 — 사라지지 않음), 육식, 무리 1 ~ 2, 체력 40 · 힘 1.0, 걷기 105 · 달리기 450 cm/s, 알아챔 12 m · 덤빔 반경 0, 캡슐 반지름 18 · 반 높이 24 cm(메시 폭 0.22 · 길이 0.90 · 키 0.52 m), 길들이기 2 서클 · 이그니스(명단), 전리품 없음 | 「경계」 = 온순(세이렌과 같은 처리). 「해 질 녘 · 밤」 은 칸이 없어 밤만 — [명단과 다른 점](../art/rigging-guide#later-polish) |
| 공격 | 불씨 물기 하나 — 불 · 피해 6 · 사거리 70 cm · 쿨 1.6 초 · 밀침 100 · 자극 0.6 | 검은 개 그림자 물기(피해 9 · 밀침 200)의 2/3 · 절반 |
| 몸 | `RigBody` = `SK_FoxfireFox_set`(뼈 31). 걷기 칸 = 트롯 105 cm/s(재생 배율 1) · 달리기 칸 = 갤럽 408 cm/s(450 에서 1.10 배) · 달리기로 넘어가는 속도 200 · 상한 2.0 | [리깅 기준 — 불씨여우 게임 종](../art/rigging-guide#foxfire-fox-game) |
| 서식지 | `CreatureHabitats.csv` 의 `OpenBeta_FoxfireFox_BeaconRuin` — 봉화 언덕 서쪽 비탈의 돌집 터 곁(지도 800 · 880 = 월드 X 50000 · Y −20000), 반크기 18 m, 상한 2, `Habitat.Meadow`, 씨앗 3107. 땅 46 ~ 60 m(비탈 12° — 지형 스냅숏) → 가운데 Z 5300 | 명단 「초원 · 구릉 굴」. 측정 자리 `hilltop` 에서 113 m · `path200` 347 m · `pond` 388 m, 다른 서식지 가운데와 309 m 넘게, 흙닭 서식지(작은 농가 496 m · 탑 둘레 528 m)에서 150 m 넘게. 다듬은 땅(마탑 구간) 안 |

- **게임에서 본 것**([QA-CRE-203 · 204](../qa/creatures)): 확인 맵에서 시각을 밤으로 두면 `Wander`(`settrot` 105 cm/s) · `Idle`(`setidle`) → 피해 1 → `Fight`(`setrun` 450 cm/s 로 때린 쪽에 달려듦) → 닿지 못하면 멈춰 섬 → 다시 `Wander` → 죽이면 `Dead`(`setdeath` — 옆으로 누움). 낮에는 `Sleep`(선 채 `setidle`). `L_OpenBeta` 에서는 밤에 「런타임 서식 구역 OpenBeta_FoxfireFox_BeaconRuin — FoxfireFox 상한 2 (50000, -20000)」 · 펼친 생물 2 — 둘이 비탈(땅 53.3 ~ 55.8 m)에서 트롯으로 돌아다니고 꼬리 불씨 무늬가 붉게 빛난다.
- **알고 넣는 것**: 온순 종이라 맞으면 달아나지 않고 때린 쪽으로 달려든다(`Fight` — 달리기 동작이 여기서 나온다). 체력이 낮아도 달아나지 않는다(`flee_health_ratio` 0 — 켈피와 같음). 낮에는 `Sleep`(선 채 `idle`)이고 맞으면 깬다.

### 1번 지역 새 종 — 구릉 멧돼지 {#hill-boar}

메인 12-04 「1번 지역 10종 가운데 남은 종」 — 명단의 구릉 멧돼지를 **스스로 나오는 게임 종**으로 넣었다(종 에셋 `DA_Creature_HillBoar` · 설정 `+Species=` 열째 · 서식지 줄 · 자동화 테스트의 종 수 10). 새 게임 코드는 없다 — 종 데이터 · 표 · 몸뿐이다. 범위는 **걷고 · 덤비고 · 죽는 데까지**다: 명단의 「기능」(우두머리 필드 보스 · 돌진 탈것 · 밭 · 운반)은 없다.

아래 수치는 모두 **임시 값(2026-12-04, 리깅 세션 제안 · 사용자 확인 전)**이다 — 명단([마법 생물 명단](../spec/creature-roster))에는 크기 · 성격 · 서식 · 시간만 있고 숫자가 없어 리깅 세션 제안을 메인이 「제안대로 넣되 임시 값」 으로 받았다. 정본은 `make_creature_species.py` 의 `HILL_BOAR` · `RIG_BODY["HillBoar"]`.

| 무엇 | 값 · 자리 | 까닭 |
|---|---|---|
| 종 데이터 | 땅 · 풀, 대형, **공격적**(덤빔 반경 8 m 안에 들어오면 먼저 덤빔), **낮**(밤에는 잠듦 — 사라지지 않음), 초식, 무리 1, 체력 220 · 힘 2.0, 걷기 90(12-04 메인 — 걷기 클립에 맞춰 120 에서 내림) · 달리기 700 cm/s, 알아챔 15 m, 달아나는 체력 0(끝까지 맞섬), 캡슐 반지름 55 · 반 높이 90 cm(메시 폭 1.13 · 길이 2.66 · 키 1.95 m), 길들이기 3 서클 · 테라(명단), 탈것 아님, 전리품 없음 | 「영역」 = 공격적, 반경은 검은 개(10 m)보다 좁게. 제안 표에 없던 칸(달아나는 체력 · 캡슐 · 식성)도 임시다 |
| 공격 | 엄니 돌진 하나 — 땅 · 피해 14 · 사거리 150 cm · 쿨 3 초 · 밀침 600 · 자극 0.8 | 밀침 · 자극은 제안 표에 없던 임시 값(켈피 걷어차기 900 · 0.8 보다 약하게). 힘 2.0 이 곱해져 실제 피해는 26 ~ 28(개체 크기 따라) |
| 몸 | `RigBody` = `SK_HillBoar_set`(뼈 31 · 면 4만). 걷기 칸 = 네 박 걷기 87 cm/s(종 걷기 90 에서 1.03 배 — 120 이던 때는 1.38 배) · 달리기 칸 = 갤럽 700 cm/s(1.0 배) · 달리기로 넘어가는 속도 240 · 상한 2.5 | [리깅 기준 — 구릉 멧돼지](../art/rigging-guide#hill-boar) |
| 서식지 | `CreatureHabitats.csv` 의 `OpenBeta_HillBoar_GreatTreeFoot` — 거대 고목 언덕 남쪽 기슭(지도 1090 · 1730 = 월드 X 135000 · Y 9000, 고목 가운데에서 250 m), 반크기 25 m, 상한 1, `Habitat.Meadow`, 씨앗 3108. 땅 58 ~ 63 m(비탈 1° 안 — 지형 스냅숏) → 가운데 Z 6000 | 명단 「구릉 · 고목 둘레」. **먼저 덤비는 종이라** 탑 정문에서 1.31 km · 작은 농가에서 1.2 km · 처음 걷는 길(탑 → 농가 → 연못)에서 1 km 넘게, 큰길(`Path_Main`)에서 동쪽으로 약 190 m. 측정 자리 `hilltop` 807 m · `valley` 970 m, 다른 서식지 가운데와 500 m 넘게(켈피 표식 540 m). 다듬은 땅(마탑 구간) 밖이지만 풀 · 나무 · 꽃이 깔려 있다(기본 도형 구역 아님 — 서식지 그림) |

- **게임에서 본 것**([QA-CRE-207 · 208](../qa/creatures)): 확인 맵 — 불러낸 자리(6 m)가 덤빔 반경 안이라 바로 「생물 공격 HillBoar(엄니 돌진) → GrimPlayerCharacter_0 Element.Earth 피해 26.7」, 플레이어를 치우면 `Idle` · `Graze`(`setidle`) · 걷기 → 피해 1 → `Fight`(`setrun` 700 cm/s 로 때린 쪽에 달려듦 — 또 들이받음) → 죽이면 `Dead`(`setdeath` — 옆으로 누움, 전리품 없음). `L_OpenBeta` — 「런타임 서식 구역 OpenBeta_HillBoar_GreatTreeFoot — HillBoar 상한 1 (135000, 9000)」 · 「구역 … HillBoar 현재 1/1」 — 한 마리가 나무 사이 풀밭에서 `Wander`(`setwalk` 119.8 cm/s) · `Graze`.
- **알고 넣는 것**: 공격에 동작이 없다(달려와 닿으면 피해만). 체력이 낮아도 달아나지 않는다. 50 마리에 한 마리는 거대 개체(크기 1.47 을 한 번 봄 — 피해 51.8)다 — 보스로 쓰는 처리는 없다. 밤에는 `Sleep`(선 채 `idle`)일 것이나 안 봤다.

### 1번 지역 새 종 — 바로메츠 양 {#barometz}

메인 12-04 「1번 지역 10종 가운데 남은 종」 — 명단의 바로메츠 양을 **스스로 나오는 게임 종**으로 넣었다(종 에셋 `DA_Creature_Barometz` · 설정 `+Species=` 열한째 · 서식지 줄 · 자동화 테스트의 종 수 11). 새 게임 코드는 없다 — 종 데이터 · 표 · 몸뿐이다. 범위는 **걷고 · 달아나고 · 죽는 데까지**다: 명단의 「기능」(목축 — 털 · 젖, 풀밭 깎기)과 밤에 뿌리 내리는 모습은 없다.

아래 수치는 모두 **임시 값(2026-12-04, 리깅 세션 제안 · 사용자 확인 전)**이다 — 명단([마법 생물 명단](../spec/creature-roster))에는 크기 · 성격 · 서식 · 시간만 있고 숫자가 없어 리깅 세션 제안을 메인이 「제안대로 넣되 임시 값」 으로 받았다. 정본은 `make_creature_species.py` 의 `BAROMETZ` · `RIG_BODY["Barometz"]`.

| 무엇 | 값 · 자리 | 까닭 |
|---|---|---|
| 종 데이터 | 풀 · 땅, 중형, **온순 · 공격 없음**(먼저 안 덤비고, 맞으면 달아남 — 흙닭과 같은 처리), **낮**(밤에는 잠듦 — 사라지지 않음), 초식, 무리 3 ~ 5, 체력 60 · 힘 0.8, 걷기 60 · 달리기 420 cm/s, 알아챔 10 m, 캡슐 반지름 35 · 반 높이 60 cm(메시 폭 0.76 · 길이 1.59 · 키 1.25 m), 길들이기 1 서클 · 풀(명단 「1서클 파크툼」), 탈것 아님, 전리품 없음 | 「온순」 = 온순 + 공격 목록 비움. 제안 표에 없던 칸(캡슐 · 색 · 거대 확률 0.02 · 길들이기 속성)도 임시다 |
| 몸 | `RigBody` = `SK_Barometz_set`(뼈 31 · 면 4만). 걷기 칸 = 네 박 걷기 60 cm/s · 달리기 칸 = 갤럽 420 cm/s(둘 다 1.0 배) · 달리기로 넘어가는 속도 120 · 상한 2.0 | [리깅 기준 — 바로메츠 양](../art/rigging-guide#barometz) |
| 서식지 | `CreatureHabitats.csv` 의 `OpenBeta_Barometz_FlowerMeadowEast` — 꽃길 초원 동쪽 · 풍차 언덕 서쪽 기슭(지도 1250 · 800 = 월드 X 42000 · Y 25000), 반크기 20 m, 상한 4, `Habitat.Meadow`, 씨앗 3109. 땅 33 ~ 41 m(비탈 2° 안 — 지형 스냅숏) → 가운데 Z 3700 | 명단 「구릉 초원」. 측정 자리 `path200` 296 m · `door` 455 m · `hilltop` 389 m, 작은 농가 서식지 가운데에서 248 m · 재칼로프 표식에서 206 m, 동쪽 길(`Path_East`)에서 약 50 m. 다듬은 땅(마탑 구간) 안 — 풀 · 꽃 · 나무가 깔려 있다(서식지 그림) |

- **게임에서 본 것**([QA-CRE-210 · 211](../qa/creatures)): 확인 맵 — `Idle` · `Graze`(`setidle`) · `Wander`(`setwalk` 60.0 cm/s) → 피해 1 → `Flee`(`setrun` 420 cm/s) → 죽이면 `Dead`(`setdeath` — 옆으로 누움, 전리품 없음). `L_OpenBeta` — 「런타임 서식 구역 OpenBeta_Barometz_FlowerMeadowEast — Barometz 상한 4 (42000, 25000)」 · 「구역 … Barometz 현재 4/4 (펼침 4)」 — 암 · 수 네 마리(크기 0.94 ~ 1.04)가 나무 사이 풀밭에서 `Graze` · `Wander`.
- **알고 넣는 것**: 밤에는 `Sleep`(선 채 `idle`)일 것이나 안 봤다 — 뿌리 내리는 모습이 아니다. 풀 뜯기에 고개 숙임이 없다. 50 마리에 한 마리는 거대 개체다(이번에는 안 나옴).

### 1번 지역 새 종 — 위스프 나방 {#wisp-moth}

메인 12-04 「1번 지역 10종 가운데 남은 종」 — 명단의 위스프 나방을 **밤에 스스로 나오는 게임 종**으로 넣었다(종 에셋 `DA_Creature_WispMoth` · 설정 `+Species=` 열두째 · 서식지 줄 · 자동화 테스트의 종 수 12). 새 게임 코드는 없다 — 있던 칸만 썼다: 뜨기 = 세이렌의 공중 유영(`hover`), 낮에 사라짐 = `hide_outside_active_time`, 길들이기 없음 = `tameable` 끔. 몸은 뼈 없는 정적 메시(날갯짓은 재질 WPO)다. 범위는 **떠서 돌아다니고 · 달아나고 · 죽는 데까지**다: 명단의 「따라가면 숨은 상자 · 길」 과 「병에 담아 등불」 은 없다.

아래 수치는 모두 **임시 값(2026-12-04, 리깅 세션 제안 · 사용자 확인 전)**이다 — 정본은 `make_creature_species.py` 의 `WISP_MOTH`.

| 무엇 | 값 · 자리 | 까닭 |
|---|---|---|
| 넣는 꼴 | 한 마리 = 생물 액터 하나, 무리 4 ~ 6 | 명단의 「나방 떼」 를 무리 크기로. 이펙트로 떼를 만드는 길은 범위 밖 |
| 종 데이터 | 빛 · 바람, 소형, **겁 많음**(알아챔 5 m 안에 위협이 보이면 달아남), 공격 없음, **밤 + 낮에는 사라짐**, 체력 3 · 힘 0.1, 걷기 60 · 달리기 250 cm/s, 캡슐 반지름 8 · 반 높이 8 cm, **길들이기 없음**, 탈것 아님, 전리품 없음, 식성 = 마나(풀 뜯기 상태가 안 나오게) | 제안 표의 값(무리 · 체력 · 속도 · 성격 · 활동 · 길들이기). 표에 없던 칸(힘 · 알아챔 · 캡슐 · 식성 · 거대 확률 0)도 임시다 |
| 뜨기 | `hover` — 땅에서 110 cm(허리 높이) · 높이 맞춤 4 /초 · 떠오르내림 10 cm / 1.6 초 · 꼬리 물결 끔(부위가 하나) | 세이렌과 같은 코드 길: 서버가 높이를 지키고(`move=Flying`) 떠오르내림은 각 기기의 겉모습 |
| 몸 | `REAL_MESH["WispMoth"]` = 정적 메시 `SM_WispMoth` + 재질 `M_WispMoth`. 리깅 몸 없음 → 동작 칸 없음 | [리깅 기준 — 위스프 나방](../art/rigging-guide#wisp-moth) |
| 서식지 | `CreatureHabitats.csv` 의 `OpenBeta_WispMoth_PondReeds` — 서쪽 연못 갈대 군락 곁(지도 665 · 635 = 월드 X 25500 · Y −33500), 반크기 12 m, 상한 6, `Habitat.Waterside`, 씨앗 3110. 땅 28 ~ 33 m → 가운데 Z 3100 | 명단 「연못 · 습지 둘레」. 맨드레이크 `PondReeds` 가운데에서 29 m(메인이 허락한 예외 — 같은 갈대밭), 측정 자리 `pond` 135 m. 다듬은 땅 안 |

- **게임에서 본 것**([QA-CRE-213 · 214](../qa/creatures)): 확인 맵 — `Idle` · `Wander`(`move=Flying` 60.0 cm/s, 캡슐 가운데 Z 116 ~ 118 = 땅 + 110 + 8) → 피해 1 → `Flee`(250.0 cm/s) → 죽이면 `Dead`(전리품 없음). `L_OpenBeta` 밤 — 「런타임 서식 구역 OpenBeta_WispMoth_PondReeds — WispMoth 상한 6 (25500, -33500)」 · 「구역 … WispMoth 현재 6/6 (펼침 6)」 · hp 3/3, 갈대와 풀 위에서 빛나며 떠다닌다. 낮 — 「WispMoth 현재 6/6 (펼침 0 · 접힘 6)」(나오지 않음).
- **알고 넣는 것**: 「안개 낀 밤」 조건이 없다(밤이면 나옴 — 조건 칸은 Source). **죽은 나방이 공중에 뜬 채 6 초 남는다**(뜨는 종 공통 — 고치려면 `GrimCreature.cpp` 죽음 처리). 날갯짓 빠르기가 상태에 따라 바뀌지 않는다.

### 유적 수호자 — 유니콘 {#unicorn}

Q431(사용자 12-04 「리깅에 넘겨」) · 메인 12-04 「유니콘 메시를 지금 그대로 리깅 — 뼈대 맞춤 → 걸음 다시 굽기 → 새 동작 여섯 + 큰 몸 죽음 → 종 데이터 · 게임에 넣기까지」. 명단의 유니콘을 **종 데이터 + 리깅 몸**으로 넣었다(종 에셋 `DA_Creature_Unicorn` · 설정 `+Species=` 열셋째 · 자동화 테스트의 종 수 13). 기획은 [Q415 · Q418 ~ Q425](../spec/decisions#q418) — 새벽 유니콘 · 어깨 2.8 m, 명단의 유니콘과 같은 종, **유적의 수호자로만 나온다**(서식지 줄이 없다 — `CreatureHabitats.csv` 는 그대로, 스스로 나오지 않는다), 이기면 죽는다, 길들일 수 있되 3 서클로는 0 %. 이 절의 종 데이터는 보스가 쓰는 **몸 · 동작 · 기본 칸**이다. 보스 싸움(공격 셋 · 잠듦 · 지침 · 사람 수에 따른 체력 · 던전을 다시 열 때 다시 나옴 · 상자의 쿠라 책)은 **[유적 수호자](./ruin-guardian)**(M6 갈래 G — `Source/Grimoire/Creatures/Boss/` · `Bosses.csv`)가 이 종을 물려받아 만든다(`AGrimBossCreature : AGrimCreature`, 보스 AI 는 생물 AI 를 물려받음). 던전 밖에서 `Grim.Creature.Spawn Unicorn` 으로 부르면 지금도 야생 AI 로만 움직인다.

아래 수치는 모두 **임시 값(2026-12-04, 리깅 세션 — 사용자 확인 전)**이다 — 명단에는 숫자가 없고 보스 수치는 보스 갈래의 표가 정한다. 정본은 `make_creature_species.py` 의 `UNICORN` · `RIG_BODY["Unicorn"]`.

| 무엇 | 값 · 자리 | 까닭 |
|---|---|---|
| 종 데이터 | 신성 · 빛(명단), 대형, **온순**(먼저 안 덤빔 — 맞으면 맞선다), 늘 깨어 있음, 초식, 무리 1, 체력 1,500 · 힘 4.0, 걷기 147 · 달리기 1,200 cm/s, 알아챔 25 m, 공격 「뿔 받기」(신성 · 피해 25 · 닿는 거리 2.6 m · 쉼 3 초), 캡슐 반지름 85 · 반 높이 160 cm(메시 폭 1.38 · 길이 4.9 · 키 4.28 m — 몸통 · 어깨까지, 머리 · 뿔은 캡슐 밖), 전리품 없음, 거대 개체 0, 서식지 태그 없음 | 걷기 · 달리기는 구운 클립의 땅 속도(재생 배율 1). 체력 · 힘 · 공격 · 알아챔 · 캡슐 · 색은 야생 AI 로 불렀을 때만 쓰이는 임시 값. 보상은 상자에서(제안 — [M6 계획](./m6-plan#guardian-brief)), 거대 개체 감점은 오픈 베타 뒤 |
| 길들이기 | 켬 · **10 서클** · 신성(명단) · 탈것 끔 | Q421 「길들일 수 있다」 + 명단 10 서클 → 3 서클(오픈 베타)에서는 서클 차 −7 이 창(4) 밖이라 서클 배율 0 → 확률 0 %(아래 「포획 확률」 — `TameCircleTooLow` 알림). 탈것은 길든 뒤 일이라 지금 끔 |
| 몸 | `RigBody` = `SK_Unicorn_set`(뼈 32 = 공용 네발 31 + 뿔 뼈 `horn` · 면 2.4만). 걷기 칸 = 네 박 걷기 147 cm/s · 달리기 칸 = 갤럽 1,200 cm/s(둘 다 1.0 배) · 달리기로 넘어가는 속도 300 · 상한 2.0 · 죽기 = 큰 몸 쓰러짐 2.75 초 | [리깅 기준 — 유니콘](../art/rigging-guide#unicorn) |
| 재질 | `MI_Unicorn`(→ `MI_Unicorn_Set`): 밤에 뿔만 금빛으로 은은하게 — **색으로 고른다**(뿔과 털은 색상이 같고 채도만 다르다: `MaskHueCenter 0.11 ± 0.08` · `MaskMinSat 0.14` · `MaskMinVal 0.50`), 다리의 누런 결은 자리로 뺀다(`RegionMin (0, 0, 0.33)` — 아래 33 %). `GlowTint (1.0, 0.78, 0.35)` · `GlowStrength 0.35`. 머리 쪽 자리 상자는 쓰지 않는다 — 고개를 숙이면 뿔이 벗어난다 | [콘셉트](../art/ruin-guardian#act) 「평소 금빛, 지치면 청백색」 — 지쳤을 때는 보스 갈래가 `GlowTint` · `GlowStrength` 를 바꾼다(동적 재질 인스턴스). **누우면 꺼짐 — 자리 33 % 때문, 임시**(잠 · 지침은 선 자세라 켜짐) |

**보스 갈래에 넘기는 동작 에셋**(`/Game/Grimoire/Creatures/Unicorn/Rig/SK_Unicorn_set/SkeletalMeshes/` — 길이는 24 fps, 때는 [리깅 기준 표](../art/rigging-guide#unicorn)):

| 에셋 | 길이 | 쓰임 · 때 |
|---|---|---|
| `SK_Unicorn_setsleep` | 4.0 초 되풀이 | 잠듦(선 채 고개 낮춤) |
| `SK_Unicorn_setwake` | 2.0 초 한 번 | 깨어남 — `sleep` 자세에서 `idle` 자세로 |
| `SK_Unicorn_settired` | 2.5 초 되풀이 | 지침(약한 곳 = 뿔) |
| `SK_Unicorn_setbeam` | 2.5 초 한 번 | 멀리 — 뿔 빛 부채꼴. 빛이 나가는 구간 1.0 ~ 2.1 초, 고개가 오른 28° → 왼 28° |
| `SK_Unicorn_setchargeup` | 1.5 초 한 번 | 가까이 — 돌진 예고(뿔을 낮추고 땅을 두 번 긁음). 끝 자세가 `charge` 와 이어진다 |
| `SK_Unicorn_setcharge` | 0.5 초 되풀이 | 돌진하는 동안(땅 속도 1,200 cm/s 에서 1.0 배) |
| `SK_Unicorn_setstomp` | 2.25 초 한 번 | 넓게 — 앞발 구르기. 앞굽이 땅에 닿는 때 1.58 초 |
| `SK_Unicorn_settrot` | 1.0 초 되풀이 | 350 cm/s 걸음(지금 안 씀) |

- 뿔 뼈 `horn`(머리뼈 `spine.011` 의 자식 — 밑동에서 끝으로): 보스의 약한 곳 · 빛줄기가 나오는 자리. 소켓은 없다(보스가 뼈 자리를 그대로 읽는다 — 서버도 몸 자세를 늘 갱신).
- **게임에서 본 것**([QA-CRE-220 · 221](../qa/creatures)): 확인 맵 — `Idle` · `Graze`(`setidle`) · `Wander`(`setwalk` 147.0 cm/s) → 피해 1 → `Fight`(`setrun` 1,200 cm/s 로 달려듦) → 죽이면 `Dead`(`setdeath` — 앞무릎 꺾임 → 옆으로 누움, 전리품 없음). 체력 1,503(크기 · 개체 차). 뿔 빛(재질 `MI_Unicorn` — 세기 · 색은 임시 값)은 **밤에 뿔만 난다**([QA-CRE-222](../qa/creatures) ✅ — 12-05 에 색 마스크로 고침): 뿔 밝기가 얼굴의 5.1 ~ 5.6 배(게임 밤) · 2.2 ~ 2.9 배(확인 맵 — 대기 · 걷기 · 달리기 · 지침 · 잠 · 돌진 · 빔, 정적 메시 2.4 배), 뿔 밖에서 빛나는 덩어리 0(굽 · 눈 · 갈기 · 다리), 낮의 털 색은 전과 같다. **누우면 꺼짐 — 자리 33 % 때문, 임시**(잠은 선 채 자는 자세라 켜져 있다 — 눕는 것은 쓰러짐뿐)이고, 뿔의 나선 홈은 빛나지 않아 가까이서 얼룩져 보인다. 처음의 머리 쪽 자리 상자가 왜 안 됐는지와 그림은 [리깅 기준 — 유니콘](../art/rigging-guide#unicorn).
- **알고 넣는 것**: 야생 AI 로 부르면 「풀 뜯기」 상태가 나온다(초식 — 고개 숙임 없이 `idle`). 보스 방에서는 보스 AI 가 생물 판단을 끄고 잠 → 깨어남 → 공격 → 지침을 돌리며, 동작은 보스가 상태마다 직접 고른다(`sleep` · `wake` · `tired` · `beam` · `chargeup` → `charge` · `stomp`, 준비 중에는 `idle` · `walk` · `run`). 죽은 몸은 다른 종처럼 얼마 뒤 사라지고, 「던전을 다시 열면 다시 있음」(Q425)은 보스가 던전 레벨과 함께 생겨서다 — [유적 수호자 — 상태](./ruin-guardian#states).
- **뿔 빛 — 보스에서**: `MI_Unicorn` 의 기본 값은 그대로 두고, 보스가 각 컴퓨터에서 동적 재질 인스턴스로 기본 값에 곱한다(지침 = 청백색 · 세기 ×3, 공격 예고 ×2, 성남 ×1.6 — [유적 수호자 — 뿔 빛](./ruin-guardian#glow)). 약한 곳은 `horn` 뼈 자리의 맞는 공이다(소켓을 더하지 않았다).

## 생태계 (R14)

### 서식 구역 `AGrimHabitatVolume`

- 상자(`Bounds`, 충돌 · 복제 없음) + `Species[] { Species, MaxCount, bOverrideActivity · Activity, RegrowSeconds }` + `HabitatTags` + `bStartFull` + `RandomSeed`. 서버 BeginPlay 에 생태계에 등록.
- 종의 `HabitatTags` 와 구역 태그가 안 맞으면 경고만 하고 놓는다.

### 개체군 · 접기 · 펼치기 `UGrimEcosystemSubsystem`

- 구역 · 종마다 개체군 `{ 상한 Cap, 접힌 기록 Folded[], 펼친 액터 Active[], 회복 타이머 }`, 현재 = 접힘 + 펼침.
- 등록 때(`bStartFull`) 상한만큼 **무리 단위로** 기록을 굴린다: 무리 크기 = 종 `HerdSizeMin~Max`, 가운데 한 점 + `HerdRadius` 둘레. 무리에 거대 개체가 있으면 첫째 자리(우두머리).
- `UpdateInterval`(1초)마다:
  1. **회복** `StepRegrow`: 현재 < 상한이면 `RegrowSeconds`(240초)마다 하나(남은 무리 곁에). 멸종 없음.
  2. **접기**: 펼친 액터가 모든 플레이어에게서 `DespawnRadius`(80m) 밖이거나, 숨는 종(`bHideOutsideActiveTime`)이 활동 시간 밖이면 기록(개체 · 위치 · 체력 비율 · 무리)으로 접고 액터를 지운다.
  3. **펼치기**: 기록이 플레이어 `SpawnRadius`(60m) 안이면 바닥(WorldStatic 아래로 트레이스)을 찾아 액터로. **서버 성능 상한**: 세계 전체 `MaxActiveCreatures`(40), 갱신당 `MaxSpawnsPerUpdate`(6). 펼침 < 접음 반경으로 되풀이를 막는다.
- 죽으면 개체군에서 빠진다(현재 −1 → 회복 시작). 콘솔로 놓은 생물(`Grim.Creature.Spawn`)은 구역이 없어 접히지 않는다.
- 길들이면 `HandleCreatureTamed` 로 개체군에서 빠진다(현재 −1 → 회복 시작, 접히지 않는다). 놓아준 생물은 개체군에 돌아가지 않는 떠돌이다.
- 세이브: 길들인 개체는 주인 플레이어 세이브(`Creatures.Owned`, 아래 「길들이기」). 구역 개체군(접힌 기록)의 세계 세이브는 아직 없다(생물 액터는 레벨에 놓인 것이 아니라 세이브 수집에서 빠진다).

## 길들이기 (갈래 T)

### 파크툼 주문

| 정의(DA_Spell_…) | 이름 | 속성 | 서클 | 스킬북 아이템 |
|---|---|---|---|---|
| `Pactum` | 파크툼 | 무속성(`Element.None`) | 1 | `Skillbook_Pactum`(튜토리얼 12단계 `Skillbook:Pactum`) |
| `Pactum_Ventus` | 파크툼 벤투스 | 바람 | 1(Q118 — 1서클 종 재칼로프에 맞춤, 탑 서고 60 솔) | `Skillbook_Pactum_Ventus` |
| `Pactum_Ignis` · `Pactum_Aqua` · `Pactum_Terra` | 파크툼 이그니스 · 아쿠아 · 테라 | 불 · 물 · 땅 | 2 | `Skillbook_Pactum_<속성>` |
| `Pactum_Umbra` | 파크툼 움브라 | 그림자술(`Element.Dark.Shadow`) | 3 | `Skillbook_Pactum_Umbra` |
| `Pactum_Glacies` · `Flora` · `Sanctus` · `Lux` · `Maledicta` | (얼음 · 풀 · 신성 · 빛 · 흑마법) | — | — | 표(`PactumSpells.csv`)에 행만 — `bImplemented=False` |

- 모두 **피해 없는 볼트**(마나 12 · 쿨다운 2.5초 · 4500cm/s · 유도 90°/s · 사거리 22m, 자극 세기 0). 투사체 `AGrimPactumProjectile` 이 생물에 맞으면 `UGrimTamingSubsystem::TryTame`(서버)을 부르고 숙련도 명중 경험을 준다. 다른 것에 맞으면 터지기만 한다.
- 숙련도 추가 효과(Q26): `ProficiencyExtraEffect = { Taming.CaptureBonus, MaxValue 0.1 }` — S 등급에서 포획 확률 +10%p(등급 배율 `ExtraEffectScale` 이 곱해진다).
- 수치의 정본: 목록 · 이름 · 속성 · 서클 · 색 = `PactumSpells.csv`, 공통 수치 = `Scripts/Magic/make_pactum_spells.py` 의 `COMMON`.

### 포획 확률 `GrimTamingMath::CalcCaptureChance`

Q118(2026-11-08)부터 **조건은 더하고 등급 · 거대 · 서클은 곱한다** — 팰월드 포획 곡선을 빌렸다. 스펙과 예시 표: [마법 생물 — 포획 확률 곡선](../spec/creatures#포획-확률-곡선-q118-확정-—-팰월드-포획-곡선-참고).

```
조건(Ease) = 기본 0.30
     + 약해짐(체력 ≤ 30%) 0.20 + 약한 정도 0.15 × (1 − 체력 ÷ 0.3)
     + 잠듦(AI Sleep) 0.15 + 지침(Creature.State.Exhausted) 0.10
     + 먹이(FedMemorySeconds 120초 안에 이 플레이어가 줌) 0.10 — 좋아하는 먹이면 0.20
     + 속성 일치(파크툼 속성이 잘 듣는 파크툼 · 주 · 부속성과 맞음) 0.25
     + 완드 친화 min((완드의 그 생물 주속성 위력 − 1) × 0.5, 0.15)
     + 숙련도 추가 효과 + 장신구(M4 자리)
등급(GradeScale) = (1 − SizeClassPenalty[소형 0 · 중형 0.15 · 대형 0.35 · 전설 0.7]) × (거대면 1 − GiantPenalty 0.3)
     파크툼 막시마(GiantPactSpells)로 거대 개체에 걸면 × 0.7 이 없고 조건에 속성 일치 0.25 를 더한다(Q133)
서클(CircleScale) = CalcCircleScale(내 서클 − 요구 서클)   — 요구 서클: 전설 등급은 모두 LegendaryRequiredCircle 7(Q134)
     차 ≥ 0 : min(1 + 차 × CircleSurplusScalePerCircle 0.1, CircleSurplusMaxScale 1.3)
     차 < 0 : (1 + 차 ÷ CircleDeficitWindow 4) ^ CircleDeficitExponent 9, 0 아래면 0
확률 = clamp(조건 × 등급 × 서클, 0, MaxChance 0.95)   — 하한 없음(옛 MinChance 0.02 는 지웠다)
서클 배율이 0 이면 bCircleTooLow: 굴리지 않고 TameCircleTooLow(값 = 요구 서클) 알림, 생물도 화내지 않는다.
```

- 예: 1서클 플레이어가 체력 20% 재칼로프(소형 · 요구 1)에 파크툼 → (0.30 + 0.20 + 0.05) × 1 × 1 = **55%**, 파크툼 벤투스면 80%, 좋아하는 먹이(허브 · 곡물)까지 주면 95%.
- 예: 6서클이 체력 15% 전설(요구 7)에 속성 맞는 파크툼 → 0.825 × 0.3 × 0.075 = **1.9%**, 1서클이면 차 −6 → **0**(시도 불가).
- **전설도 길들일 수 있다**(Q48 답 2026-11-18): 코드가 전설을 따로 막는 곳은 없다 — 계약을 거절하는 것은 종 정의의 `bTameable` 이 거짓일 때뿐이고(`UGrimTamingSubsystem::TryTame` → `NotTameable`), 지금 있는 세 종은 모두 참이다. 전설 종 데이터를 만들 때 `tameable=True` · `SizeClass` = `Legendary` 로 둔다. 전설 전용 조건(체력 30 % 문턱 · 재등장 · 번식)은 스펙 제안 Q160 · Q161 이라 코드가 없다(계획).
- **전설 요구 서클 · 파크툼 막시마**(Q134 · Q133 확정 · 데이터 규칙 2026-11-18): 전설 등급(`SizeClass = Legendary`) 종은 정의의 `TamingCircle` 과 상관없이 요구 서클 **7**(`[/Script/Grimoire.GrimTamingSettings] Capture.LegendaryRequiredCircle`, `GrimTamingMath::ResolveRequiredCircle`) — 어려움은 등급 배율 ×0.3 · 거대 · 사는 곳으로 낸다. 파크툼 막시마(6서클 · M6, 정의 `DA_Spell_Pactum_Maxima` 는 아직 없다)는 이름을 `Capture.GiantPactSpells` 에 두었다 — 그 정의로 **거대 개체**에 걸면 거대 깎기 ×0.7 이 없고 속성 일치 몫 +0.25 를 받는다(무속성이라 어느 생물에게나, 거대가 아니면 기본 파크툼과 같다). 지금은 전설 종 · 막시마 정의가 없어 규칙만 있다. 확인: `Grimoire.Taming.GiantPact`.
- 로그 `[Server] 계약 … 확률 1.86% (조건 0.83 = …) × 등급 0.30 × 서클 0.0751`. 알림의 확률 글은 `GrimTamingMath::FormatChancePercent`(10% 이상 정수, 1~10% 소수 한 자리, 1% 아래 소수 두 자리).
- **성공**: 개체 기록 `OwnerId` = 그 플레이어 PlayerId(`UGrimSaveSubsystem::GetPlayerId` — 세이브 파일 이름과 같은 값), 충성도 50, 까닭 「계약」, 체력 50% 까지, 개체군에서 빼기(`UGrimEcosystemSubsystem::HandleCreatureTamed` — 회복이 시작된다), 주인 기록에 넣기, 퀘스트 이벤트 `Creature.Tamed.<분류>`(소형 = 튜토리얼 14단계 `Creature.Tamed.Small`).
- **실패 = 저항**: `EnrageSeconds`(6초) 동안 `Creature.State.Enraged` — AI 판단 1-1 순위로 **겁 많은 종도 시전자에게 덤빈다**(공격이 없으면 도망).
- 먹이 주기: 야생에게도 F(먹일 것이 가방에 있을 때만 안내) — 좋아하는 먹이(`FoodRules.FavoriteItems`) 먼저, 없으면 먹는 묶음(`AcceptedGroups` → 없으면 먹이 습성 기본 `DietGroups`) 중 하나를 가방에서 하나 빼고 기록한다. 재칼로프 = 허브 · 곡물(풀 · 요리 재료), 켈피 = 수초(풀), 검은 개 = 재칼로프 고기(고기).
- 지침: 모든 생물이 도망 · 싸움 · 사냥 · 탑승 중 초당 1씩 고단함이 쌓이고(쉬면 0.5씩 풀림) 90 이면 `Creature.State.Exhausted`.
- 개발: `Grim.Taming.ForceRoll <0~1>` 로 굴림 고정(음수 = 끔).

### 길들인 생물

- 주인 곁 AI(`AGrimCreatureAIController::ThinkTamed` → 순수 판단 `GrimTamingMath::DecideTamed`): 탔음 → `Ridden`(입력은 탈것 컴포넌트) / 기절 → `Sleep` / 불붙음 → `Flee` / 다른 생물에게 맞음 → 겁 많거나 체력 낮으면 주인 쪽으로 `Flee`, 아니면 `Fight` / 기다리기 → `Stay` / 거점에 풀어놓음(`Roam`, R38) → `Wander`(집 둘레 배회) / 따라오기 → 3.5m 밖이면 `Follow`(9m 밖이면 달림, 50m 밖이면 주인 뒤로 옮김) · 안이면 `Idle`. 플레이어(주인 · 친구)에게 맞은 것은 화내지 않는다.
- 플레이어는 길들인 생물을 겨누지 않는다(`CanBeTargetedBy` — 요청자가 플레이어 폰이면 false).
- 체력 0 → 죽지 않고 **쓰러진다**(`Creature.State.KnockedOut` · 충성도 「기절」), 20초 뒤 체력 20% 로 일어난다. 디버그 처치처럼 정말 죽으면 주인 기록에서 지운다.
- 명령(F 메뉴 · RPC `UGrimTamerComponent::Server_Action`): 따라오기 · 기다리기는 단계의 **순종 확률**로 굴려 실패하면 「명령을 무시했다」. 놓아주기는 늘 된다(메뉴에서 두 번 눌러 확인) — 주인 · 충성도 · 이름을 지우고 그 자리를 집으로 야생이 된다(다시 잡을 수 있다, 개체군에는 돌아가지 않는 「떠돌이」).
- 이름: 메뉴 「이름 짓기」(글 상자 + Enter) 또는 콘솔 `Grim.Taming.Act Name <종> <이름>` — 앞뒤 공백 · 줄바꿈을 지우고 16자.

### 세이브 · 다시 부르기

- `UGrimTamerComponent` 가 Player 참여자 `Creatures.Owned` v1: `int32 수` + 항목마다 개체 기록 전체(종 · 씨앗 · 성별 · 색 · 크기 · 거대 · 돌연변이 · 성격 · 능력치 배율 · 주인 · 충성도 · 이름) · 체력 비율 · 명령 · 최근 까닭 · 저장 UTC 시각(`GrimTamingMath::SerializeOwnedRecord`).
- 저장할 때 세계의 내 생물로 기록을 고쳐 쓴다. 불러오면(접속) 기록 중 세계에 없는 것을 **주인 뒤 반원 3m** 에 스폰하고, 접속하지 않은 시간 한 시간마다 「주인 부재」(최대 5). 이미 있으면 상태만 맞춘다(`Grim.Save.Load` 다시 불러오기).
- 주인이 나가면(PlayerState 파괴) 세이브가 먼저 쓰인 뒤 세계의 그 생물을 거둔다. 위치는 저장하지 않는다(늘 주인 곁으로 — 거점 배치는 M4).
- `Creatures.Owned` 는 **데리고 다니는 생물만** 담는다. 보관함은 `Creatures.Storage`(플레이어), 거점 상자 · 풀어놓은 생물은 상자의 세계 세이브(아래 R38). 다시 부를 때 데리고 다니는 수를 넘는 기록은 보관함(자리가 있으면 — 쿠스토디아를 배우지 않아도 기본 10칸)으로 들어간다 — 둘 다 안 되면 잃지 않게 그대로 부른다.

## 데리고 다니기 · 보관함 · 거점 상자 (R38)

> 스펙: [마법 생물 — 데리고 다니기 · 보관함 · 거점 생물 상자](../spec/creatures#데리고-다니기-·-보관함-·-거점-생물-상자-r38). 테스트: `Grimoire.Creatures.Storage.*`. 수치는 제안(Q60~Q64) — 단 **Q42 답(2026-11-07)**: 보관함은 처음부터(쿠스토디아 없이) 10마리, 인벤토리처럼 쓴다. 10마리를 넘기려면 노말 스킬 「쿠스토디아」를 배운다(늘어나는 칸은 기존 설계 수치).

### 네 자리 `EGrimCreaturePlace`

| 자리 | 어디에 있나 | 기록을 누가 들고 있나 |
|---|---|---|
| `Party` 데리고 다님 | 세계 — 명령 따라오기 · 기다리기 | 생물 액터 + 주인의 `UGrimTamerComponent::Records`(세이브 `Creatures.Owned`) |
| `Storage` 보관함 | 세계에 없음 | `UGrimCreatureStorageComponent::Stored`(가진 개체 기록 `FGrimOwnedCreatureRecord` 그대로, 소유 클라이언트에 복제, 세이브 `Creatures.Storage`) |
| `Box` 상자 안 | 세계에 없음 | `AGrimCreatureBox::Entries`(`FGrimCreatureBoxEntry` = 기록 + 풀어놓음, 모두에게 복제, 세이브 `CreatureBox.<이름>`) |
| `Released` 풀어놓음 | 세계 — 명령 `Roam`, 길들이기 컴포넌트 `HomeBox` = 상자(복제) | 상자 칸(`bReleased`) + 생물 액터. 저장 · 거둘 때 액터에서 기록을 고쳐 쓴다 |

- 개체 기록(성별 · 색 · 크기 · 거대 · 돌연변이 · 성격 · 능력치 배율 · 주인 · 충성도 · 이름) · 체력 비율 · 최근 까닭은 어느 자리로 옮겨도 그대로다(생태계 접힌 기록과 같은 `FGrimCreatureInstance`). 보관함 · 상자에 넣은 때(`SavedUtcSeconds`, 복제)를 적어 두고 세계로 나올 때 `GrimCreatureStorageMath::GetHealedRatio`(분당 `StoredHealPerMinute` 20%)로 체력을 채운다 — 넣어 둔 동안은 틱이 없다(굶김 · 충성도 사건 없음).
- **데리고 다니는 수** = `GetPartyCreatures()` — 세계에서 `OwnerId` 가 내 PlayerId 이고 `HomeBox` 가 없는 살아 있는 생물. 풀어놓은 생물 · 죽은 생물은 빠진다.

### 상한 — 진행이 올리는 자리

- 서버가 `LimitRefreshSeconds`(1초)마다 셈해 소유 클라이언트에 복제: `PartyLimit = ComputeLimit(PartyLimitByCircle, 서클, PartyLimitTagBonuses, ASC 태그, PartyLimitMax)`.
- 보관함 칸(Q42): `StorageCapacity = ComputeStorageCapacity(StorageBaseCapacity, 쿠스토디아 배움, StorageCapacityByCircle, 서클, StorageCapacityTagBonuses, ASC 태그, StorageCapacityMax)` = 기본 10 + (배웠으면 서클 표 8 · 12 · 16 + 노드 +4), 기본 칸 ~ 40 으로 자른다. 안 배우면 서클 · 노드와 상관없이 10. 배우는 순간 다시 셈한다.
- 서클 표: 맞는 구간 중 `MinCircle` 이 가장 큰 것. 태그 보너스: 플레이어 ASC 에 그 태그가 있으면 더한다 — 성장 트리 노드 효과 키 `CreatureParty` · `CreatureStorage`(태그 `Progression.Node.CreatureParty` · `.CreatureStorage`, `GrimTamingTags` 에 등록)를 트리 표(`SkillTreeNodes.csv`)에 넣으면 노드가 상한을 올린다. 키 하나 = 태그 하나라 겹쳐 쌓이지 않는다 — 더 올리려면 태그(`CreatureParty2` …)를 ini 표에 더한다.

### 옮기기 `UGrimCreatureStorageComponent::Transfer(상자, 종, 씨앗, From, To, bCheckReach)` (서버)

1. 상자가 끼면(From · To 가 Box · Released) 상자가 있고 `BoxManageRadius`(3m) + `BoxServerReachSlack` 안이어야 한다(`NoBox`).
2. From 자리에 그 개체(종 + 씨앗)가 있나 — 상자 칸은 주인이 나여야 한다(`NotFound`).
3. 순수 판정 `GrimCreatureStorageMath::CheckTransfer`: 같은 곳 `Invalid` · 데리고 다님 가득 `PartyFull` · 보관함 가득 `StorageFull`(쿠스토디아를 안 배웠으면 `StorageFullUnlearned` — 「배우면 칸이 늘어난다」 안내) · 상자 가득 `BoxFull`(풀어놓은 것을 거두는 건 칸이 그대로) · 풀어놓기 상한 `ReleasedFull`.
4. 상자 안 ↔ 풀어놓음은 상자 안에서(`ReleaseEntry` · `RecallEntry`). 그 밖은 빼기(데리고 다님이면 내리기 → 기록 → 주인 기록에서 빼기 → 액터 지우기) → 넣기(데리고 다님이면 주인 뒤 3m 에 스폰 · `RestoreOwned` · 따라오기 · 주인 기록에 넣기, 풀어놓기면 상자 둘레에 스폰). 넣기가 실패하면 잃지 않게 보관함에 둔다.
5. 알림(「이름 → 보관함」 · 거절 까닭 — `UGrimTamerComponent::SendNotice`) · 로그 `[Server] 생물 옮김 <종> seed=<씨앗> <From> → <To> (데리고 다님 n/m · 보관함 n/m · 상자 n/m)`.

- 클라이언트는 `RequestTransfer` → `Server_Transfer`(Reliable). 생물 메뉴(F) 「보관함에 넣기」(배웠을 때) · 소지품 「생물」 탭 · 상자 화면 · 콘솔이 같은 RPC 를 부른다.

### 새로 길들일 때 (`UGrimTamingSubsystem::TryTame`)

- 굴림 **전에** `DecideNewTame()`: 데리고 다님 자리 → `Party` / 보관함(자리 — 안 배워도 기본 10칸) → `Storage` / 세계의 자리 있는 상자(`bSendOverflowToBox`, 주인에게 가장 가까운 것) → `Box` / 없으면 `Refused` → 결과 `EGrimTamingResult::NoRoom`, 굴리지 않아 생물이 화내지 않는다(Q64 순서 그대로).
- 계약이 걸리지 않으면 **왜 안 됐는지** 알린다(Q64 답) — 서버가 [마법 실패 알림](./magic#마법-실패-알림-q64)으로: 갈 곳 없음 `TameNoRoom` 「데리고 다님 · 보관함 · 생물 상자가 모두 가득 — 계약이 걸리지 않는다」, 계약 서클이 너무 모자람(확률 0 — Q118 창 밖) `TameCircleTooLow` 「N서클 생물이다 — 서클이 너무 모자라 계약이 걸리지 않는다」, 받지 않는 생물 `TameRefused`. 소유 클라이언트 HUD 위쪽 한 줄 + 생물 자리에서 `GameplayCue.Magic.Fizzle`(모두에게).
- 성공 뒤 `Party` 가 아니면 `PlaceNewlyTamed` 가 **다음 틱**(파크툼 명중 처리 도중에 액터를 지우지 않게) 보관함 · 상자로 보낸다. 퀘스트 이벤트 `Creature.Tamed.<분류>` 는 그대로 나간다.

### 생물 보관함 = 노말 스킬

- 보관함 자체는 처음부터 있다(기본 10칸, Q42). 쿠스토디아는 칸을 늘리는 노말 스킬이다. 생물 메뉴(F) 「보관함에 넣기」 · 가방 「생물」 탭은 배우지 않아도 쓴다 — 안 배웠으면 「스킬북: 쿠스토디아를 읽으면 보관함 칸이 늘어난다」 안내 한 줄.
- 마법이 아닌 「배우면 쓸 수 있는 능력」. 스킬북 아이템의 `TeachesSpell` 에 `Skill:<ID>` 를 쓰면 노말 스킬 책이다(`GrimCreatureStorageMath::ParseNormalSkill`) — 열 추가 없이 아이템 표를 그대로 쓰려고. 가방 「사용」(`UGrimInventoryComponent::ReadSkillbook`) → `UGrimCreatureStorageComponent::LearnNormalSkill` → `StorageSkillId`(`CreatureStorage`)면 `LearnStorageSkill`(서클 `StorageRequiredCircle` 확인 · 이미 배움이면 못 씀 = 책 남음). 앞으로 「수리」 · 「지우기」가 노말 스킬이면 같은 갈래(`LearnNormalSkill`)에 ID 를 더한다.
- 아이템 `Skillbook_Custodia`(「스킬북: 쿠스토디아」, `Skill:CreatureStorage`) · 화폐 아이템 `Solidus`(솔, Q38 — 화폐는 아직 가방 아이템).
- **상점**: 마법탑 서고지기(Q317 — 서비스 `Shop` 의 상점 창)가 판다 — 쿠스토디아 120 솔은 [스킬북 목록](../spec/skillbooks)의 출처 「탑 서고」 · 값에서 읽는다(`GrimTowerShop::GetCatalog` — [튜토리얼 설계 — 마렌 · 서고지기](./tutorial#마렌-·-서고지기-q317-·-q318-·-q319-확정-2026-12-01)). 화폐는 솔리두스.

### 거점 생물 상자 `AGrimCreatureBox`

- 놓인 곳 어디서나 쓰는 독립 액터(기본 도형 상자 + 뚜껑 + 초록 문장). 칸 `BoxCapacity`(60, 액터 `CapacityOverride`)는 모든 플레이어 합, 화면은 내 칸만(`OwnerPlayerId` 로 고름). 상자 둘레 3m 에서 F → 관리 화면(생물 안내보다 먼저).
- **풀어놓기**: 상자 둘레 `BoxRoamRadius`(20m)의 25~60% 원 위에 스폰, 집 = 그 자리, 명령 `Roam` → 길들인 AI 판단 `Wander`(집 둘레 `RoamWanderRadius` 6m 를 3~8초마다 걷거나 멈춤), 상자에서 반경 × `RoamLeashScale`(1.5) 밖이면 집으로 옮긴다. 상자마다 `BoxMaxReleased`(10).
- 풀어놓은 생물: 굶김 · 주인 부재를 세지 않는다(M5 먹이 상자 때 다시), 생물 메뉴는 먹이 · 이름 · 놓아주기만(따라오기 · 기다리기 · 타기는 「상자에서 데리고 다니기」 안내). 주인이 나가도 남고(`DespawnOwned` 가 건너뜀), 주인이 접속하면 상자 · 보관함 컴포넌트가 주인 PlayerState 를 다시 잇는다(2초 · 1초 주기). 놓아줌 · 떠남 · 죽음이면 상자 칸에서도 지운다(`ForgetCreature`).
- 세이브 `CreatureBox.<액터 이름>` v1 = `GrimCreatureStorageMath::SerializeBoxEntries`(수 + 항목마다 풀어놓음 + 가진 개체 기록). 쓸 때 풀어놓은 생물 액터로 기록을 고치고, 읽으면 `SyncReleased`(없는 액터를 다시 내놓고 칸에 없는 액터는 거둔다). 게임 중 놓은 상자는 세이브 시스템의 「스폰 액터」로 다시 만들어진다.
- **건축으로 놓기(M4)**: 조각 표 `BuildPieces.csv` 의 시설 `CreatureBox`(「생물 상자」, 나무 10 · 돌 4, 체력 200) → `AGrimBaseCreatureBox`(`Base/GrimBaseStations`) = 이 상자 + `UGrimStructureComponent`(노후 · 불 · 「수리」 · 철거). 시설이라 거점 밖에도 놓이지만 밖은 빨리 닳는다(Q66 · Q74).
- 지은 상자가 부서지거나 헐리면 칸마다 꺼내 **가까운 다른 상자(자리 있는) → 주인의 보관함**(접속 중 · 자리 — 안 배워도 기본 10칸) 순으로 옮긴다. 둘 다 안 되면 그 생물은 사라진다(경고 로그). 레벨에 놓은 상자 · 콘솔 상자(`AGrimCreatureBox`)는 부서지지 않는다 — 게임 중 지워지면 예전처럼 기록이 함께 사라진다.
- **남은 것**: `GetRoamRadius()` 를 거점 반경으로, `FindNearestWithRoom` 을 「내 거점의 상자」로, 생물을 잃는 경우(상자 · 보관함 모두 꽉 참 · 주인 접속 안 함)의 규칙(「칸이 비어야 철거」 · 그 자리에 풀어놓기 등). 상자 액터 · 칸 · 세이브 형식은 그대로 둔다. M5 일꾼은 `Released` 생물에서 고른다(작업 보드).

### 화면 `UGrimCreatureStorageWidget`

- 한 클래스, 두 쓰임: 소지품(L)의 탭 「생물」(`UGrimCreatureStorageTab` 이 `BuildContent` 에서 만들어 끼우고 `OnShown` · `OnHidden` 에 `SetTabActive`), 상자 관리 화면(`SetStandaloneScreen`, F · Esc 로 닫음, 멀어지면 닫음).
- 칸: 데리고 다님 · 생물 보관함 · (상자 화면이면) 거점 생물 상자. 줄 = 색 칸(영역마다) + 「이름 (종) · 암/수 · 돌연변이 / 크기 ×1.05 거대 · 충성도 72 충직 · 체력 80%」 + 단추(보관함에 넣기 · 데리고 다니기 · 상자로 · 풀어놓기 · 거두기). 머리 줄 「데리고 다님 n/m · 보관함 n/m」(안 배워도 보관함 n/10). 쿠스토디아를 안 배웠으면 「읽으면 보관함 칸이 늘어난다」 안내 한 줄(마렌에게서 산다).
- 0.5초마다 다시 읽고, 줄(자리 · 종 · 씨앗)이 바뀌었을 때만 줄을 다시 만든다(누르는 도중에 단추가 사라지지 않게). 단추는 포커스를 받지 않는다(가방 키 · F 가 계속 게임으로).

### 설정 `[/Script/Grimoire.GrimCreatureStorageSettings]` (제안)

| 값 | 기본 |
|---|---|
| `PartyLimitByCircle` · `PartyLimitTagBonuses` · `PartyLimitMax` | 1서클 3 · 3서클 4 · 5서클 5 / `Progression.Node.CreatureParty` +1 / 8 |
| `StorageSkillId` · `StorageRequiredCircle` | `CreatureStorage` · 1 |
| `StorageBaseCapacity` | 10 — 쿠스토디아 없이 처음부터(Q42 답) |
| `StorageCapacityByCircle` · `StorageCapacityTagBonuses` · `StorageCapacityMax` | 배우면 더하는 칸 8 · 12 · 16 / `Progression.Node.CreatureStorage` +4(배웠을 때만) / 전체 상한 40 |
| `StoredHealPerMinute` | 0.2(분당 최대 체력 20%) |
| `BoxCapacity` · `BoxManageRadius` · `BoxServerReachSlack` | 60 · 300cm · 250cm |
| `BoxRoamRadius` · `BoxMaxReleased` · `RoamWanderRadius` · `RoamLeashScale` | 2000cm · 10 · 600cm · 1.5 |
| `bSendOverflowToBox` · `LimitRefreshSeconds` | True · 1초 |

`[/Script/Grimoire.GrimShopSettings]`: `CurrencyItem=Solidus`, 책 값은 스킬북 목록(`SkillbookListCSV` · `ShopSourceTag=TowerShop`), `Prices=(Wand_Basic, 10)`(기본 완드 — [완드](./magic#완드-agrimwand), Q71).

### 콘솔 · 확인

| 명령 | 하는 일 |
|---|---|
| `Grim.Taming.Storage <From> <To> [종 id\|*] [지연초]` | 로컬 플레이어: 그 자리(Party · Storage · Box · Released)의 첫 개체를 옮긴다(곁의 상자) — RPC 그대로 |
| `Grim.Taming.SpawnBox [거리cm] [지연초] [Host\|Client]` | 서버: 그 플레이어 앞에 거점 생물 상자 |
| `Grim.Taming.StorageLearn [1\|0] [지연초]` | 서버: 모든 플레이어의 보관함 배움(스킬북 없이) |
| `Grim.Taming.Box <Open\|Close> [지연초]` | 로컬 플레이어: 곁의 상자 관리 화면 |
| `Grim.Taming.StorageDump [지연초] [Local\|Remote]` | 이 프로세스가 본 그 플레이어의 상한 · 목록(`storage` · `storagerow` 줄 — 비교용, `storagetext` 화면 글) |

- `Scripts/Creatures/net_check_storage.ps1` — 리슨 서버 + 클라이언트 헤드리스: 호스트 · 클라이언트가 각자 파크툼으로 길들임 → 스킬북 아이템 읽기 → 넣기 → 목록 → 꺼내기 → 상자 → 풀어놓기 → 데리고 다니기. 서버가 본 클라이언트 목록(Remote)과 클라이언트가 본 목록(Local)을 다섯 번 비교하고, 양쪽 단계별 기대 줄 · 서버 로그(두 플레이어 몫)를 본다(`NETCHECK_RESULT fail=0`). 클라이언트 · 호스트 파크툼 직전에 서버가 그 재칼로프를 4초 제자리에 묶는다(`Grim.Taming.Hold` 5.1 · 9.1초) — 달아난 재칼로프가 사거리를 벗어나 빗나가던 것(2026-12-01).
- 테스트 `Grimoire.Creatures.Storage.*`: `Limits`(서클 표 · 태그 보너스 · ini) · `Rules`(옮기기 판정 · 갈 곳 · 회복 · 노말 스킬 · 상점 이름 · 대사 표 검사) · `Serialize`(상자 세이브 왕복 · 깨진 데이터) · `Actor`(안 배움 10칸 → 스킬북으로 배움 18칸 → 상한 → 넘친 계약은 보관함 → 넣기 · 꺼내기 개체 기록 그대로 → 보관함 · 데리고 다님 가득 → 상자 · 풀어놓기 · 거두기 · 남의 칸 → 상자 가득 → 보관함 · 상자 세이브 왕복) · `ReleasedSave`(풀어놓은 생물 다시 불러오기 · 놓아주면 칸에서 지움) · `Shop`(솔 모자람 · 산다 · 팔지 않음 · 기본 완드 10 솔 두 번) · `BaseCapacity`(Q42 — 안 배워도 넣고 꺼냄 → 10마리 → `StorageFullUnlearned` → 상자 없으면 계약 거절 · 상자 있으면 상자 → 배우면 18칸).

## 충성도 (갈래 T)

- 0~100, 길들인 직후 50. 사건 하나 = 기본 변화량(`Loyalty.EventDeltas`) × 성격 배율 × 세기, 0~100 으로 자른다. 실제 바뀐 값을 까닭 맨 앞에 넣고 세 줄만 남긴다(복제 — 메뉴 「최근에 오르내린 까닭」).
- 단계 태그 `Creature.Loyalty.{Devoted, Normal, Discontent, Rebellious, Gone}` + `Creature.State.Tamed` 는 각 기기가 복제된 충성도로 붙인다. 0 이 되면 **떠난다**(야생으로, 주인 기록에서 지움).

| 사건 | 변화 | 언제(서버, `TickSeconds` 5초마다 셈) |
|---|---|---|
| 먹이 · 좋아하는 먹이 | +3 · +6 | F 먹이 주기 |
| 쉼 | +2 | 기다리기 · 잠이 120초 이어짐 |
| 치료 | +4 | 플레이어가 준 회복이 최대 체력 10% 이상(신성 치유 마법 자리) |
| 함께 싸워 이김 | +3 | 주인이나 그 생물이 쓰러뜨린 생물이 25m 안 |
| 함께 탐험 | +2 | 주인 곁(40m 안)에서 지난 지점보다 60m 옮김 |
| 맞는 환경 | +1 | 서식지 태그가 맞는 서식 구역 안 240초 |
| 함께 지낸 날 | +1 | 1440초마다 |
| 굶김 | −5 | 먹이 없이 900초, 그 뒤 180초마다 |
| 혹사 | −4 | 지쳤는데(고단함 90) 싸움 · 탑승 30초 |
| 다친 채 | −3 | 체력 50% 아래 180초 |
| 기절 | −8 | 체력 0 |
| 맞지 않는 환경 | −2 | 불 주속성이 젖음 · 물 주속성이 불붙음 60초 |
| 다툼 | −2 | 다른 생물과 싸움(60초에 한 번) |
| 주인 부재 | −3 | 주인 80m 밖 300초, 그 뒤 300초마다 · 접속하지 않은 한 시간마다 |

| 단계 | 충성도 | 순종 | 탑승 속도 | 작업 속도(M5 자리) | 타기 거부 | 떨어뜨림(8초마다) |
|---|---|---|---|---|---|---|
| 충직 | 80~100 | 100% | ×1.15 | ×1.2 | 0 | 0 |
| 보통 | 50~79 | 100% | ×1 | ×1 | 0 | 0 |
| 불만 | 20~49 | 75% | ×0.9 | ×0.8 | 10% | 0 |
| 반항 | 1~19 | 40% | ×0.8 | ×0(일 거부) | 60% | 25% |
| 떠남 | 0 | — | — | — | — | — |

- **성격(Q27)** `Personalities[]` — 사건별 배율(없으면 오름 · 내림 배율): 먹보(먹이 ×2 · 굶김 ×2) · 일벌레(혹사 ×0.5 · 쉼 ×0.5 · 작업 ×1.2) · 겁쟁이(기절 ×2 · 다툼 ×1.5 · 함께 이김 ×0.5) · 싸움꾼(함께 이김 ×2 · 다툼 ×0.5 · 쉼 ×0.75) · 잠꾸러기(쉼 ×2 · 혹사 ×1.5 · 작업 ×0.8). 개체 기록의 `Personality` 는 갈래 C 가 굴린다.
- 「충직 — 주인이 쓰러지면 지킨다」 · 번식 조건(50 이상)은 M4~M5 자리.

## 탑승 (갈래 T)

- **Possess 대신 탄 사람 입력 중계**. 처음 설계(생물 폰 Possess)를 바꿨다 — 까닭: ASC 는 PlayerState 에 있지만 아바타 · 조준 제공자(컨트롤러의 조준 컴포넌트) · 카메라 · 가방 · 세이브(`PlayerState->GetPawn()` 으로 위치 · 생존) · HUD 가 모두 「컨트롤러의 폰 = 플레이어 캐릭터」에 기대고 있어, 폰을 바꾸면 탄 채 시전 · 저장이 깨진다. 그래서:
  1. F 메뉴 「타기」 → 서버 `UGrimMountComponent::TryMount`(탈것 종 · 주인 · 기절 아님 · 단계의 거부 굴림).
  2. 복제되는 `Rider` 를 각 기기가 받아 캐릭터를 생물 캡슐(메시에 `Saddle` 소켓이 생기면 그 소켓)에 `MountProfiles.SaddleOffset`(켈피 −10,0,72 × 크기 — [탄 자세](#ride-pose))으로 붙이고, 캐릭터 이동 컴포넌트 틱 · 충돌을 끈다. 생물 캡슐은 `WorldDynamic`(마법 볼트)을 무시한다 — 탄 사람의 볼트가 자기 탈것을 맞히지 않게.
  3. 탄 사람 화면: 이동 입력은 그대로 캐릭터에 쌓이고(`AddMovementInput`), `UGrimTamerComponent` 가 매 틱 `ConsumeMovementInputVector` 해서 서버로(`Server_MountInput`, 비신뢰 · 33ms 간격 또는 바뀔 때). 서버가 생물에 `AddMovementInput` — 0.3초 안 오면 멈춘다. 리슨 호스트는 바로.
  4. 탑승 속도 = 종 달리기 속도 × 프로필 `SpeedScale` × 단계 배율. 카메라 붐 +180cm(탄 사람 화면만).
- **리깅 몸과 탑승(12-04)**: 켈피가 리깅 몸이 된 뒤에도 붙는 곳은 그대로 생물 캡슐이다(메시에 `Saddle` 소켓이 없다) — 탄 사람은 트롯 · 갤럽에서 등 가운데 같은 자리에 온전히 붙어 있고 등뼈 오르내림은 따르지 않는다. 탄 채 속도에 따라 몸 동작이 바뀐다: 멈춤 `idle` · 450 cm/s 아래 `trot` · 그 위 `run`(끝 속도 1,035 = 900 × 단계 1.15 → 재생 배율 1.15). 탄 사람은 앉은 자세로 등 위에 앉는다 — [탄 자세](#ride-pose)(그 전에는 선 자세로 발이 등 속에 약 30 cm 묻혔다 · `SaddleOffset` Z 125). 확인 `shoot_creature_mount.ps1`([QA-CRE-200](../qa/creatures)).
- **탄 채 시전(Q9)**: 컨트롤러 · 캐릭터 · ASC 가 그대로라 시전 입력 · 조준 · 판정이 걷는 때와 같은 길이다.
- **그리모어(Q25)**: 탄 사람 ASC 에 `State.Mounted`(루즈 — 각 기기가 붙임) → MagicFX 의 거두기 판정이 「그냥 달릴 때 허리춤, 조준 · 시전하면 띄우고 `MountedCombatHoldSeconds` 4초 뒤 거둠」을 한다.
- **물 위 달리기**: 켈피(`WaterMovement = RunOnSurface`)가 탄 채 물 볼륨(PhysicsVolume `bWaterVolume`)에 들어가 헤엄 상태가 되면 `MOVE_Flying` 으로 바꿔 볼륨 윗면 + 2cm 에 붙여 달린다. 발아래가 물이 아니면 내려선다. 물 볼륨이 없는 맵은 `WaterSurfaceTag`(`Grim.Water`) 태그 표면을 밟고 달린다(충돌 있는 표면 — 자리, 로그만). 안 탔을 때는 갈래 C 의 부력 헤엄 그대로.
- 내리기: F(탄 동안 안내 「[F] 내리기」) → 생물 오른쪽 160cm 에 선다. 반항 단계면 8초마다 25% 로 떨어뜨린다. 탈것이 쓰러지거나 놓아지면 내려진다.

### 탄 자세 (12-04) {#ride-pose}

사용자 12-04: 「리깅 뒤에」 — 1번 지역 남은 종 리깅(6/6) 뒤 일곱째 일. 통과 기준은 [QA-CRE-200](../qa/creatures) 의 ⚠️(탄 사람이 선 자세 · 발이 등 속 30 cm)를 닫는 것.

<img src="/art/rigging/kelpie-ride.jpg" alt="켈피에 탄 견습생 — 첫 줄 선 채(옆 · 뒤 · 앞 · 3/4), 둘째 줄 천천히(트롯), 셋째 줄 달리기(갤럽). 앉은 자세로 등 위에 앉아 허벅지가 앞 · 바깥으로 벌어지고 장화가 몸통 양옆으로 내려간다">

크기 0.92 개체(씨앗 12359 — 가장 낮은 등)에 탄 견습생. 첫 줄 선 채 · 둘째 줄 천천히(트롯 310 cm/s) · 셋째 줄 달리기(갤럽 1,035 cm/s), 보기는 옆 · 뒤 · 앞 · 3/4. **그림에서 센 수** — 탄 사람: 옆 머리 1 · 팔 2 · 다리 1(건너편은 탈것 몸에 가림) / 뒤 머리 1 · 팔 2 · 다리 2 / 앞 머리 1 · 팔 2 · 다리 2 / 3/4 머리 1 · 팔 2 · 다리 1. 켈피: 옆 다리 4 · 귀 2 · 꼬리 1 / 뒤 다리 2(앞다리는 가림 — 그림은 탄 사람에 맞춰 잘라 다리 아래가 화면 밖) · 꼬리 1 / 앞 다리 4 · 귀 2 / 3/4 다리 4 · 귀 2 · 꼬리 1. 엉덩이가 등에 닿고(옷자락이 등 위로 덮인다) 무릎 · 정강이는 몸통 밖, 발은 배 옆으로 내려가 발끝이 앞을 본다. 팩 · 판매자 에셋은 화면에 없다(캐릭터 몸 · 옷 · 켈피 · 확인 맵 모두 우리 것).

- **무엇**: 탈것에 탄 플레이어 캐릭터가 **앉은 자세**(다리를 벌려 탈것 몸통 양옆으로 내리고 손은 갈기 쪽)로 보이고, 다리 · 발이 탈것 몸에 묻히지 않는다. 선 채 · 걷기 · 달리기 내내 같은 자세다(탈것 속도에 따라 바뀌지 않는다).
- **애셋 · 블루프린트 변경 없음**: 앉는 동작 클립도, 애님 블루프린트 `ABP_GrimPlayer` 변경도 없다 — 자세는 ini 수치(뼈 방향)이고 C++ 가 입힌다. 캐릭터 뼈대는 엔진 템플릿 마네킹(`Content/Characters/Mannequins`)에 우리 몸 `SKM_Body_A` 라 마켓 팩 파일(Q377 ①)과 얽히지 않는다.
- **어디서**: `ABP_GrimPlayer` 의 C++ 부모 `UGrimSpellPoseAnimInstance` 의 프록시가 그래프(이동 · 점프 — 탄 동안엔 이동이 꺼져 서서 대기)를 평가한 뒤, [시전 자세](spell-feel)를 입히기 **앞**에 `GrimRidePose::Apply`(`Source/Grimoire/Creatures/GrimRidePose.h` · `.cpp`)를 부른다. 켜는 조건은 탄 사람 ASC 의 `State.Mounted`(각 기기가 붙이는 루즈 태그) — 무게 0 → 1 을 `BlendSeconds` 동안 넘긴다(타고 내리는 동작은 없다).
- **하는 일**(컴포넌트 공간 — 마네킹 +X 왼쪽 · +Y 앞 · +Z 위):
  1. **골반**: 탄 사람 액터가 탈것에서 돈 각(`RelativeYaw` = 탄 사람 요 − 탈것 요)만큼 되돌려, 골반 아래는 늘 탈것 앞을 본다. 위치는 기준 자세 자리에 둔다(`bPinPelvis` — 아래 「내려앉음」).
  2. **윗몸**: 시전 중이거나 그리모어가 떠 있는 동안만 `TwistBones` 에 고르게 나눠 `MaxTwistDegrees` 까지 조준 쪽으로 돌아본다(`TwistInterpSpeed`). 끝나면 앞을 본다.
  3. **다리 · 팔**: `Bones` 의 뼈마다 「뼈 → 자식 뼈」 방향을 `Direction` 으로 돌린다(뼈 축을 몰라도 됨 — 시전 자세 · 누운 자세와 같은 방식). `Side` 가 있으면 기준 자세에서 풀어 비틀림까지 정한다 — 무릎 경첩이 허벅지 · 정강이가 이루는 면에 맞는다(다리). `Side` 가 비면 지금 자세에서 가장 짧게 돌린다(팔 — 대기 동작의 흔들림이 남는다). 방향은 탈것 기준이고 `bTorso` 면 돌아본 윗몸 기준(팔).

| `[/Script/Grimoire.GrimRidePoseSettings]` (`Config/DefaultGame.ini`) | 값 | 뜻 |
|---|---|---|
| `bEnabled` | True | 끄면 예전처럼 선 채 탄다 |
| `BlendSeconds` | 0.25 | 타고 내릴 때 자세가 넘어가는 시간(초) |
| `PelvisBone` · `bPinPelvis` | `pelvis` · True | 되돌리는 골반 뼈 · 위치를 기준 자세 자리에 고정 |
| `TwistBones` | `spine_01` ~ `spine_05` | 윗몸이 돌아볼 때 각을 나눠 갖는 뼈(부모 먼저) |
| `MaxTwistDegrees` · `TwistInterpSpeed` | 75 · 8 | 윗몸이 돌아보는 끝 각(도) · 빠르기 |
| `Bones` — `thigh_l/r` | 방향 (±0.69, 0.50, −0.52) | 허벅지: 바깥 · 앞 · 아래(몸통 반폭 28 ~ 35 cm 를 넘게 벌림) |
| `Bones` — `calf_l/r` | (±0.10, −0.20, −0.97) | 정강이: 거의 곧게 아래, 조금 뒤 |
| `Bones` — `foot_l/r` | (±0.15, 0.97, −0.20) | 발: 앞, 발끝 조금 아래 |
| `Bones` — `upperarm_l/r` · `lowerarm_l/r` | (±0.25, 0.25, −0.93) · (∓0.30, 0.90, −0.30), `bTorso` | 팔: 위팔은 몸 옆으로 내리고 아래팔은 앞 · 안쪽(갈기 쪽) |

- **안장 높이**: 탑승 프로필 `SaddleOffset` = 켈피 (X −10, Y 0, Z 72) × 개체 크기(그 전 0, 0, 125). 셈(우리 켈피 GLB 를 블렌더에서 잰 값, 크기 1): 등 위(엉덩이 ~ 등 가운데) 149 ~ 153 cm − 캡슐 가운데 85 = 65, 골반 뼈는 앉은 자리보다 9 cm 위 → 74, 2 cm 눌러 앉혀 **72**. X −10 은 기갑(앞으로 165 ~ 178 cm 까지 솟는다) 뒤 등 가운데.
- **내려앉음(작은 개체) — `bPinPelvis`**: 캐릭터 애님 그래프(템플릿에서 온 발 IK)는 서 있는 발 아래 가까이에 땅이 있으면 골반을 끌어내린다. 안장을 125 → 72 로 낮추자 크기 0.92 개체에서 그래프의 서 있는 발이 땅 위 49 cm 가 되어 걸렸고, 탄 사람이 50 cm 쯤 내려앉아 윗몸이 등을 뚫고 나왔다(크기 1.00 = 61 cm · 1.06 = 72 cm 에서는 안 걸렸다 — 블루프린트를 읽은 것이 아니라 잰 값으로 미룬 것). 그래프는 건드리지 않고 탄 동안 골반 위치를 기준 자세 자리에 둔다. 확인 값은 `Grim.Taming.Dump` 의 `seat`(골반 뼈가 탈것 캡슐 가운데보다 위인 cm) = 안장 Z × 크기 근처(0.92 → 66 · 1.06 → 77. 같은 개체도 판에 따라 64 ~ 66 — 플레이어 겉모습이 판마다 달라서로 보이나 확인하지 않았다). 같은 개체를 다시 부르려고 `Grim.Creature.Spawn` 에 `[씨앗]` 을 더했다.
- **탄 채 시전**: `AGrimPlayerCharacter::FaceAimForCast` 가 시전 때 액터를 조준 쪽으로 돌리는데, 탄 동안엔 이동이 꺼져 있어 되돌아오지 않는다(캐릭터 코드는 그대로 뒀다). 자세가 이를 받는다 — 골반 아래는 탈것 앞, 윗몸만 75° 까지, 시전이 끝나면 앞. 처음에는 온몸이 138° 돌아 다리가 몸통을 가로질렀고 시전 뒤에도 뒤를 보고 앉아 달렸다. 마지막 빌드(크기 0.92 · 씨앗 12359, 34 장 PASS): 시전 「DA_Spell_Ember 시전(Bolt)」 중 `relYaw=-17 twist=-17 seat=64` → 시전 뒤 `relYaw=-17 twist=-0`(탈것이 17° 돌아 서 있던 판). 큰 각은 골반 고정 앞 빌드에서 봄(크기 1.00, 34 장 PASS): 시전 중 `relYaw=138 twist=75`(끝 각에서 잘림) → 뒤 `twist=0`.
- **호스트가 보는 남의 탄 모습**: `ACharacter` 는 리슨 서버에서 원격 플레이어 메시에 `bOnlyAllowAutonomousTickPose` 를 켠다(이동 패킷이 올 때만 자세가 돈다). 탄 동안엔 이동 패킷이 없어 호스트 화면의 탄 사람이 선 자세에서 얼었다(`pose=0.05`). `UGrimMountComponent::AttachRider` 가 탄 동안 끄고 `DetachRider` 가 되돌린다. 마지막 빌드: `[Server] ride seed=28095 rider=GrimPlayerCharacter_1 pose=1.00 relYaw=-23 twist=-23 seat=68` · `[Client] ride seed=28095 rider=GrimPlayerCharacter_0 pose=1.00 relYaw=-24 twist=-24 seat=69`, 덤프 6/6 같음, `NETCHECK_RESULT fail=0`.
- **알고 둔 것**([나중 퀄업 18](../art/rigging-guide#later-polish)): 붙는 곳이 캡슐이라 등 오르내림을 안 따른다 · 종마다 다른 자세가 없다(자세 하나 + 종마다 안장 높이) · 타고 내리는 동작이 없다 · 머리는 윗몸 75° 넘게 조준을 따라가지 않는다 · 시전 뒤 액터 요는 돈 채 남는다(보이는 몸만 앞).
- **확인**: 자동화 `Grimoire.Creatures.RidePose`(회전 셈 · 무게 · 윗몸 각 · ini 자세 값이 말이 되는가), 그림 · 로그 [QA-CRE-200 · 215 ~ 218](../qa/creatures).

## 길들이기 화면 · 입력

- F(`Behavior.MenuKey`): 4m 안 내 생물 → 「[F] <이름> 돌보기」 → 메뉴. 야생이고 먹일 것이 있으면 「[F] <종> 에게 먹이 주기」. 줍기 · 냄비(같은 F)가 가까우면 그쪽이 먼저(생물 안내를 내지 않는다).
- 메뉴(`UGrimCreatureMenuWidget`, UI 전용 입력): 이름 · 종 · 성별 · 거대 · 돌연변이 · 성격 · 체력 · 명령, 충성도 막대 + 단계, 최근 까닭 세 줄, 1 따라오기 · 2 기다리기 · (3 타기) · 먹이 주기 · 이름 짓기 · 놓아주기 · 닫기. 멀어지거나 놓아지면 닫힌다.
- 알림 한 줄(서버 → 소유 클라이언트 `Client_Notice`): 길들였다 · 저항 · 서클 모자람 · 명령 무시 · 먹이 · 이름 · 탔다 · 거부 · 떠남.

## 설정 `[/Script/Grimoire.GrimTamingSettings]`

| 묶음 | 값(기본) |
|---|---|
| `Capture` | 위 「포획 확률」(조건 몫 · `CircleSurplusScalePerCircle` · `CircleSurplusMaxScale` · `CircleDeficitWindow` · `CircleDeficitExponent` · `SizeClassPenalty` · `GiantPenalty` · `MaxChance`) + `FedMemorySeconds` 120 · `EnrageSeconds` 6 · `TamedHealToRatio` 0.5 |
| `Loyalty` | `InitialLoyalty` 50 · `EventDeltas[]` · `Stages[]` · `TickSeconds` 5 · 굶김 900/180 · 쉼 120 · 다친 채 0.5/180 · `HealMinRatio` 0.1 · 고단함 1/0.5/90 · 혹사 30 · 함께 이김 25m · 탐험 60m · 환경 240/60 · 날 1440 · 다툼 60 · 부재 80m/300/300 · 접속 안 함 최대 5 · 기절 20초/0.2 · 떨어뜨림 8초 · 까닭 3줄 |
| `Personalities[]` | 성격 6(None 포함) |
| `Behavior` | 따라오기 3.5m · 달림 9m · 옮김 50m · 부르기 3m · F 거리 4m · 서버 여유 2.5m · `MenuKey` F · 이름 16자 |
| `Mount` | `Profiles[]`(켈피) · 입력 시간 0.3초 · 보내기 33ms · 수면 +2cm · `WaterSurfaceTag` |
| `FoodRules[]` · `DietGroups[]` | 위 「먹이 주기」 |
| `CaptureBonusEffectTag` · `TamedEventPrefix` | `Taming.CaptureBonus` · `Creature.Tamed.` |

## 콘솔 — 길들이기 (개발 빌드)

| 명령 | 하는 일 |
|---|---|
| `Grim.Taming.Grant [서클=3] [지연초]` | 서버: 모든 플레이어 서클을 올리고 파크툼 6개를 가르친다 |
| `Grim.Taming.Cast <마법 에셋> <종 id\|*> [누르는 초] [지연초]` | 로컬 플레이어: 그 종의 가장 가까운 야생 생물을 겨눠 시전(탄 채도) |
| `Grim.Taming.Act <Follow\|Wait\|Mount\|Feed\|Release\|Dismount\|Name> [종 id\|*] [이름] [지연초]` | 로컬 플레이어: 가장 가까운 내 생물에게(먹이는 야생도) — RPC 그대로 |
| `Grim.Taming.Move <앞> <옆> <초> [지연초]` | 로컬 플레이어: 카메라 기준 이동 입력(헤드리스 탑승 이동) |
| `Grim.Taming.Loyalty <사건\|Set> [값] [종 id\|*] [지연초]` | 서버: 길들인 생물에 충성도 사건(세기) 또는 값 |
| `Grim.Taming.Dump [지연초]` | 이 프로세스에서 본 생물의 주인 · 충성도 · 이름 · 명령 · 탄 사람 · `State.Mounted` · 붙음 · 까닭 · 단계 태그 + 위치 줄. 탄 사람이 있으면 `ride` 줄(탄 자세 무게 `pose` · 탈것에서 돈 각 `relYaw` · 윗몸 각 `twist` · 골반 높이 `seat`) |
| `Grim.Taming.ForceRoll <0~1>` (콘솔 변수) | 포획 굴림 고정, 음수 = 끔 |

- `Scripts/Creatures/net_check_taming.ps1` — 리슨 서버 + 클라이언트 헤드리스: 클라이언트가 물줄기 · 플라미스로 재칼로프를 약하게 → 파크툼 → 따라오기 → 켈피 파크툼 아쿠아 → 이름 → 타기 → 타고 달리기 → 탄 채 플라미스 → 내리기 → 기다리기. 덤프 여섯 번을 서버 · 클라이언트끼리 비교하고 꼭 있어야 할 줄(길들임 · 퀘스트 이벤트 · 탔다 · 내렸다 · 탄 채 발동)을 본다(`NETCHECK_RESULT fail=0`). 켈피를 타고 간 끝이 맵 가장자리면 `SpawnNearClient` 가 시선 앞 대신 좌우 · 뒤(45° 씩) · 가까운 거리(0.6배)로 바닥 있고 보이는 자리를 다시 찾는다. 포트가 쓰이고 있으면 빈 포트로 옮기고, 서버 로그에 `Join succeeded` 가 없으면(다른 실행의 서버에 붙음) 실패로 센다. 시간표는 두 플레이어가 모인 때부터(`Grim.Taming.AfterJoin`) 세고, 파크툼 직전에 서버가 클라이언트를 다시 재칼로프 앞에 두고 그 재칼로프를 3초 제자리에 묶으며(`Grim.Taming.Hold`), 켈피는 클라이언트 뒤(쫓아온 반대 = 맵 안쪽)에 놓는다 — 달아나는 재칼로프 · 맵 가장자리 때문에 흔들리던 것(2026-12-01).
- 테스트 `Grimoire.Taming.*`: `Chance`(몫 · 곱하는 등급 · 거대 · 창 밖 0) · `CircleCurve`(Q118 곡선 모서리 — 차 0 · ±1 · −3 · −4(정확히 0) · 상한, 단조 증가, 사용자 목표: 1서클 전설 0 · 6서클 전설 0~3% · 7~10서클 오름, 보통 생물 넉넉함 · 가파름, 0~상한, 알림 글, ini) · `Loyalty`(사건 · 자르기 · 단계 · 까닭 · ini 표) · `Personality`(배율 · ini 성격) · `Commands`(길들인 AI 판단 · 화난 야생 · 순종 · 거부 · 떨어뜨림 · 이름) · `SaveRoundTrip`(기록 왕복 · 깨진 데이터) · `Assets`(파크툼 6 · 스킬북 · 켈피 · 먹이 표) · `Actor`(길들임 → 태그 → 기절 → 떠남).

## 설정 `[/Script/Grimoire.GrimCreatureSettings]`

| 묶음 | 값(기본) |
|---|---|
| 종 | `Species[]`(7종 에셋), `EcologyCSV`, `ElementMaterials[]` |
| `Roll` | 크기 0.9~1.1 · 거대 1.3~1.5 · `StatPerSize` 0.5 · `GiantStatMultiplier` 1.5 · `WildMutantChance` 0.03 · 흔들림 4° / 0.08 / 0.08 · `GiantLootMultiplier` 2 |
| `AI` | `ThinkInterval` 0.25 · `FleeHealthRatio` 0.25 · `ProvokedMemorySeconds` 12 · `ChaseGiveUpDistance` 30m · `HuntRadius` 25m · `WanderRadius` 8m · `CalmActivitySeconds` 3~8 · `CalmWeights` 1/2/2 · `SleepPerceptionScale` 0.5 · `MoveStepDistance` 6m · `FleeSafeDistance` 20m · `LightAvoidRadius` 9m · 해 질 녘 17~21시 |
| `Abilities` | 씨앗 2초 · 1.5m · 0.5 · `Material.Consumable` / 그림자 걸음 3초 · 8초 · 4m · 드러내는 속성 `Element.Light` · `Element.Fire` / 물 위 부력 1.6 · 속도 1 / 불 피해 2 · 5초 뒤 끔 |
| `Ecosystem` | 갱신 1초 · 펼침 60m · 접음 80m · **상한 40** · 갱신당 6 · 회복 240초 · 무리 반경 4m · 시체 6초 · 바닥 트레이스 위 10m / 아래 50m |
| `Body` | `LocalRigBodyRoot` `/Game/FabDerived`([로컬 전용 리깅 몸](#local-rig-body) — 비우면 찾지 않음) · `LocalRigBodySkip` `Wolpertinger`(로컬 몸이 있어도 쓰지 않는 종) |
| 퀘스트 | `WeakenedHealthRatio` 0.3 · `KilledEventPrefix` `Creature.Killed.` · `WeakenedEventPrefix` `Creature.Weakened.` |

두 속성 반영 비율은 `[/Script/Grimoire.GrimDamageSettings] SecondaryElementWeight=0.5`.

## 콘솔 (개발 빌드)

| 명령 | 하는 일 |
|---|---|
| `Grim.Creature.Spawn <종 id> [수] [지연초] [거리cm] [씨앗]` | 서버: 첫 플레이어 앞에 개체를 굴려 놓는다. 씨앗을 주면 같은 개체(크기 · 색 · 성별)가 다시 나온다(0 = 무작위) |
| `Grim.Creature.Habitat <종 id> [상한] [지연초] [거리cm] [반크기cm]` | 서버: 첫 플레이어 앞에 서식 구역 |
| `Grim.Creature.Damage <양> [지연초] [종 id\|*] [Element.*]` | 서버: 첫 플레이어가 쏜 것처럼 마법 피해 |
| `Grim.Creature.Stimulus <Element.*> <세기> [지연초] [종 id\|*]` | 서버: 마법 출처 속성 자극 |
| `Grim.Creature.Kill [지연초] [종 id\|*]` | 서버: 첫 플레이어가 죽인 것으로 |
| `Grim.Creature.Time <0~1> [지연초]` | 서버: 시각(0 자정 · 0.5 정오) |
| `Grim.Creature.Dump [지연초]` | 이 프로세스에서 본 생물(seed · 성별 · 크기 · 색 · 체력 · 죽음 · 전리품 + AI 상태) |
| `Grim.Creature.Eco [지연초]` | 서버: 구역 개체군(현재 · 펼침 · 접힘 · 죽음 · 회복) |

## 스크립트 · 확인

- `Scripts/Creatures/make_creature_species.py` — 3종 에셋을 만든다 / 고친다(값의 정본).
- `Scripts/Creatures/place_creature_test.py` — `L_M1_Sandbox` 를 사본 `/Game/Grimoire/Creatures/Test/L_CreatureTest` 로 떠서 서식 구역 3곳(재칼로프 초원 25m · 켈피 물가 · 검은 개 밤길 30m) + 마른 풀 6 + 켜진 모닥불을 놓는다. 원본 맵은 저장하지 않는다. 사본은 커밋하지 않는다. 통합 때는 `GRIM_CREATURE_TEST_MAP` 을 대상 맵으로 주고 돌린다(지형 맵에는 갈래 W 의 서식 구역 자리에).
- `Scripts/Creatures/net_check_creatures.ps1` — 리슨 서버 + 클라이언트 헤드리스. 스폰 · 서식 구역 펼치기 · 약해짐 · 죽음 · 전리품 · 밤 사냥 · 개체군을 돌리고 덤프 다섯 번을 서버 · 클라이언트끼리 비교한다(`NETCHECK_RESULT fail=0`). 시간표는 두 플레이어가 모인 때부터(`Grim.Taming.AfterJoin`) 세고 클라이언트 덤프는 서버보다 0.5초 뒤 — 예전 고정 시계(클라이언트 = 서버 − 12초)는 클라이언트가 빨리 들어오면 덤프가 서버 피해보다 먼저 찍혔다(2026-12-01).
- 테스트 `Grimoire.Creatures.Behavior.*`(종 행동): `Math`(판단 우선순위 · 불빛 가장자리 · 노래 · 소리 · 혼란 시간 · 비틀거림(같은 씨드 · 같은 초 = 같은 입력, 크기, 부드러움) · 전투 끝 · 다시 묻힘 · 비 온 뒤 · 유영 높이 · 꼬리 물결 · 일 적성 글) · `Assets`(두 종 · 사용자 답 값 · 아이템 · 소리 넷 · 서식 구역 표 · 기절이 시전을 막음) · `Mandrake`(묻힘 → 맞음 → 비명 기절 → 다 나옴 → 다시 묻힘 → 맞은 뒤 38초엔 그대로 · 41.5초엔 다시 묻힘) · `Confuse`(혼란 GE → 태그 · 씨드 · 경과 · 같은 흔들림 → 3초 뒤 풀림) · `Siren`(Flying · 뜨는 높이 · 방범 노래 → 적대 생물만 붙잡힘 · 맞으면 끊김 · 울음) · `Guard`(길들여 기다리기 → 겁 많은 생물엔 가만, 검은 개가 오면 울음 · 노래로 붙잡음) · `GuardBase`(거점 안이면 방범 반경 밖 거점 영역의 검은 개도 · `Faction.Intruder` 폰 · 주인을 때린 상대 기록 10초) · `LampAvoid`(켜진 등잔 빛 안으로 들어가지 않음 → 꺼지면 덤빔).
- `Scripts/Creatures/import_local_body.ps1` · `.py` — [로컬 전용 리깅 몸](#local-rig-body)을 가져오고 `DA_<종>_LocalBody` 를 만든다(결과는 `Content\FabDerived` 에만 — 커밋되지 않는다).
- `Scripts/Creatures/shoot_rig_ingame_seq.ps1 -Species <종> -OutDir <폴더> [-Pre "<콘솔 명령>"]` — `L_CreatureCheck` 에 그 종을 놓고 살아 있는 동안 · 죽인 뒤를 이어 찍고, 「리깅 몸 = 」 로그 줄을 보여 준다(로컬 몸 확인용).
- `Scripts/Creatures/shoot_creature_burrow.ps1 -OutDir <폴더> [-Species Mandrake] [-RunSlomo 0.1] [-CalmWait 10] [-Distance 300 -Height 30 -Fov 30]` — 묻히는 종 행동 촬영(12-04): 확인 맵에 불러내(묻힌 채) 묻힘 → `Grim.Creature.Damage` 로 깨워 솟음 · 비명(느리게) → 달아남(더 느리게) → 가라앉아 돌아다님 → `Grim.Creature.Act Rebury` → 다시 깨워 `Grim.Creature.Kill` → 죽은 몸을 옆 · 앞 · 3/4 에서 찍는다(53 장). 로그에 「깨어남」 · 「비명」 이 두 번, 「다시 묻힘」 이 한 번 없으면 FAIL. `Grim.At` 은 실제 시간이라 느린 장면의 게임 시간 간격은 「간격 × slomo」 다.
- `Scripts/Creatures/shoot_creature_mount.ps1 -OutDir <폴더> [-Species Kelpie] [-Slow 0.3] [-Distance 1150 -Height 160] [-ViewList "side:90,back:180,front:0,q34:45"] [-Seed <씨앗>] [-StartingSpells -Pre "<콘솔 명령>"]` — 탈것 탄 채 촬영(12-04). `-ViewList` 는 보기(이름:카메라 방위 — 앉은 자세의 다리 벌림은 뒤 · 앞에서 본다), `-Seed` 는 같은 개체 다시 부르기(작은 · 큰 개체의 안장 높이), `-StartingSpells` 는 시작 마법을 쥔 채(탄 채 시전: `-Pre "Grim.At 32 Grim.Magic.Cast Ember None 3"`). 불러낸 개체는 0.3 초 뒤 바로 길들여 세우고(야생은 돌아다녀 상호작용 거리 밖으로 나간다), 로그에 「탔다」 가 없으면 장 수가 맞아도 FAIL: 확인 맵에 불러내 길들이고(`Grim.Creature.Act Tame` · 충성도 100) 타서(`Grim.Taming.Act Mount`) 선 채 → 이동 입력 `-Slow`(걷기 칸 동작) → 입력 1(달리기) → 내리기를 옆 · 앞 · 3/4 에서 찍는다(37 장). 로그에서 탑승 · `anim=` 줄을 뽑는다. 언리얼을 강제로 끊지 않는다(`wait_unreal.ps1`).
- `Scripts/Creatures/shoot_creature_ground.ps1 -Species <종> -OutDir <폴더> [-Map L_OpenBeta -Go "Grim.Go Habitat.<종>" -Start 60] [-Pre "<콘솔 명령>"] [-Time <0~1>] [-Fly <장 수>] [-KeepHud]` — 땅 종 게임 루프 촬영: 한가함(대기 · 걷기) → 맞고 달아남(달리기) → 죽음을 따라가는 카메라(`Grim.Creature.Cam`)로 옆 · 앞 · 3/4 에서 잇달아 찍고, 로그에서 리깅 몸 · 서식 구역 · ai 줄을 뽑아 준다. `-Go` 를 주면 불러내지 않고 그 명령으로 서식 구역 곁에 가서 스스로 나온 것을 찍는다(같은 종 구역이 여럿이면 `Grim.Go` 는 첫 줄 — 다른 줄은 `-Go "BugItGo <X> <Y> <Z> 0 0 0"`). `-Fly <장 수>` 는 나는 종에 보기마다 「뜨기(`Grim.Creature.Act Fly`) → 내려앉기」 장면을 더하고, `-Time` 은 시각(밤 그림은 밤 맵과 같이)이다. 그림에 개발용 표식이 안 찍히게 기본으로 HUD(`Grim.UI.HUD 0`)와 소프트 락온의 흰 고리(`Grim.Targeting.SoftLock 0`)를 끄고, 불러낸 뒤 플레이어를 옆 · 위로 치운다(`ghost` + `BugItGo` — `-KeepHud` 로 그대로 둠). 불러낸 뒤 플레이어는 6 m 옆 · `-ParkUp`(기본 12 m) 위로 치운다 — 더 멀리 치우면 때린 쪽이 `FleeSafeDistance`(20 m) 밖이 되어 생물이 맞고도 달아나지 않는다(12-04 에 두 번 그랬다). `-KeepPlayer` 는 치우지 않고 곁에 둔다(플레이어가 곁에 있을 때의 행동을 볼 때). [QA-CRE-184](../qa/creatures).
- `Scripts/Creatures/wait_unreal.ps1` — 이 폴더의 촬영 스크립트(`shoot_*.ps1` 열 · `pie_creature_flight.ps1`)가 점 불러오기로 쓰는 기다림 도우미(`Wait-GrimUnreal` · `Write-GrimUnrealStuck`). 띄운 언리얼을 **강제로 끊지 않는다**: 끝날 때까지 기다리고, 평소의 세 배(적어도 10 분)를 넘기면 죽이지 않고 PID · 지난 시간 · 로그 마지막 줄을 찍은 뒤 스크립트가 종료 코드 3 으로 끝난다(12-04 — 맵을 여는 도중에 끊긴 에디터가 프로세스로 남아 PC 전체를 막았다. [QA 절차 — 함정](../dev/qa)).
- `Scripts/Creatures/make_creature_sounds.py` — 생물 소리 셋을 코드로 합성(파이썬 `wave`)해 `/Game/Grimoire/Creatures/Sounds` 로 가져온다.
- 테스트 `Grimoire.Creatures.*`: `Roll`(개체 굴림) · `DualAffinity`(Q35 식 · 주 · 부 가리기 · 실제 GE) · `Loot` · `AIDecide`(활동 시간 · 판단) · `Population`(회복 · 접기 · 펼치기 · 무리) · `SpeciesAssets`(3종 에셋 · 먹이 관계 표 · 설정) · `Actor`(스폰 → 태그 · 체력 · 재질 → 약해짐 → 죽음 · 전리품 이벤트) · `Ecosystem`(구역 등록 · 접힌 기록).

## 번식 · 돌연변이 (갈래 B) {#breeding}

> 스펙 [마법 생물 「번식 · 돌연변이」](../spec/creatures#번식-·-돌연변이-r15) · 계획 [갈래 B](./m5-plan#lane-b) · 코드 `Source/Grimoire/Creatures/Breeding/` · 테스트 `Grimoire.Breeding.*`

**게임에서 보이는 것**

1. 거점에 「번식장」(건축 · 시설, 나무 12 · 돌 4 · 솜씨앗 4)을 짓는다.
2. 생물 상자에서 같은 종 암수를 풀어놓는다.
3. 번식장에서 F → 「번식장」 탭. 풀어놓은 내 생물이 한 줄씩 나온다. 두 마리를 누르면 넣을 수 있는지 바로 보인다. 안 되면 까닭이 한 줄 나온다: 종 → 성별 → 충성도 → 주인 차례로 먼저 걸린 것.
4. 「넣기」 → 실제 20분(전설은 60분) 뒤 새끼가 주인의 생물 보관함에 들어간다. 부모는 그대로 풀어놓은 채 일한다.
5. 보관함이 가득이거나 아직 안 배웠거나 주인이 접속해 있지 않으면 새끼는 번식장에서 기다린다. 5초마다 다시 넣어 본다. 둥지가 새끼의 첫 영역 색으로 바뀐다.

| 무엇 | 어디 |
|---|---|
| 새끼 만들기 · 조건 · 시간(순수 계산) | `GrimBreedingMath` — `MakeChild(어미, 아비, 난수, …)` · `CheckPair` · `GetBreedSeconds` · `PickFreshSeed` |
| 번식장 — 고르기 · 시간 세기 · 새끼 넣기 · 세이브 | `AGrimBreedingPen`(`AGrimStationBase` 를 상속, 조각 표 `BreedingPen`) |
| 넣기 · 그만두기(서버 판정) | `UGrimBreedingOrderComponent`(PlayerState, 번식장이 붙인다) — 시설 거리 + 2 m 안 · 내 생물만 |
| 화면 | `UGrimBreedingTab`(ini `+InventoryTabClasses=`, 순서 46) |
| 수치 | `Config/DefaultGame.ini` `[/Script/Grimoire.GrimBreedingSettings] Tuning` |

**새끼 기록** `GrimBreedingMath::MakeChild` — 굴리는 차례: 성별 → 영역 색 → 거대 → 크기 → 능력치 → 돌연변이 → 성격 → 씨앗.

| 무엇 | 규칙 | 값(ini) |
|---|---|---|
| 성별 | 반반(종의 `MaleRatio` 는 야생 굴림만) | `MaleChance` 0.5 |
| 색 | 영역마다 어미 · 아비 가운데 한쪽 색을 **그대로**(팔레트 번호 · 흔들린 색 · 돌연변이 표시까지). 흔들림을 새로 굴리지 않는다 | — |
| 크기 | 부모 평균 ± 값(고르게). 보통 0.9 ~ 1.1, 거대 1.3 ~ 1.5 로 자른다 | `SizeSpread` 0.05 |
| 거대 | 거대 부모 한 마리마다(제안) | `GiantInheritChancePerParent` 0.1 |
| 능력치 | 반은 부모 한쪽 값 그대로, 반은 두 값 사이. 거대 배율을 뺀 「바탕 능력치」로 물려주고 새끼가 거대면 다시 곱한다 | `StatPickParentChance` 0.5 |
| 돌연변이 | 3 % + 돌연변이 부모 한 마리마다 3 %(Q8). 걸리면 영역 하나를 종의 변이 팔레트 색으로. **물려받은 변이 색이 하나라도 있으면 새끼도 돌연변이**다 | `MutantChance` · `MutantChancePerMutantParent` 0.03 |
| 성격 · 충성도 | 성격은 새로, 충성도는 길들인 직후와 같은 50 | `ChildLoyalty` 50 |
| 핏줄 | 세대 = 부모 큰 세대 + 1, 어미 · 아비 씨앗 | — |

**씨앗이 겹치면 안 된다** — 씨앗은 「종 + 씨앗」으로 개체를 가리키는 이름이다(옮기기 · 일꾼 끈 일 · 몸 다시 만들기). 번식장은 같은 종의 세계 생물 · 상자 칸 · 접속한 사람의 보관함 · 가진 기록 · 다른 번식장의 새끼가 쓰는 씨앗을 모아 피한다(`PickFreshSeed`). 새 씨앗은 32비트 정수로 굴린다(`GetUnsignedInt` 의 31비트) — `RandHelper(MAX_int32)` 는 float 비율이라 256 걸러 하나만 나와 1만 번에 몇 번씩 겹쳤다(테스트 `Grimoire.Breeding.Math.Inherit` 가 잡음).

**시간** — 실제 `BreedSeconds` 1200초(Q8), 전설 × `LegendaryTimeScale` 3(Q161). 서버가 켜져 있는 동안 `TickSeconds` 1초마다 센다. 꺼져 있던 시간은 세지 않는다. 부모가 풀어놓은 자리에 없거나(상자로 거둠 · 데리고 다님 · 죽음) 조건이 깨지면(충성도가 50 아래로) 「멈춤」 — 시간이 서고 까닭이 보인다. 돌아오면 이어 센다. 넣은 사람은 새끼가 나기 전에 「그만두기」 할 수 있다.

**후보** — 번식장이 거점 안이면 그 거점 안의 상자, 밖이면 `CandidateRadius` 30 m 안의 상자에서 풀어놓은 생물. 다른 번식장에 든 생물은 「번식 중」으로 보이고 넣을 수 없다.

**복제 · 세이브**

- 번식장의 상태 · 종 · 부모 씨앗 · 주인 · 지난 시간 · 걸리는 시간 · 기다리는 새끼 · 마지막 새끼 · 낳은 수를 모두에게 복제한다. 화면과 두 쪽 견주기가 이것을 쓴다.
- World 「BreedingPen.<이름>」 v1: 위 값 + 기다리는 새끼(개체 기록 v2). 다시 켜면 남은 시간부터 이어진다.
- **개체 기록 v2**(`GrimTamingMath::OwnedRecordVersion`): 기록 끝에 세대 · 어미 · 아비 씨앗을 더했다. 이 기록을 담는 세이브 셋의 버전을 올렸다 — `Creatures.Owned` v2 · `Creatures.Storage` v2 · `CreatureBox.<이름>` v2. 옛 v1 은 지금 값 그대로 읽고 핏줄은 0(야생)이다. 읽는 쪽은 세이브 버전을 기록 버전으로 넘겨야 한다(v1 바이트를 v2 로 읽으면 모자라 실패한다 — 테스트가 본다).

**콘솔**(개발 빌드)

| 명령 | 하는 일 |
|---|---|
| `Grim.Breed.Stage [Host\|Client] [종=Kelpie] [충성도=60] [밭 1\|0]` | (서버) 그 플레이어 곁에 거점 핵 · 생물 상자 · 번식장 · 저장고 · 밭을 놓고 그 플레이어의 암수 한 쌍을 풀어놓는다. 생물 보관함도 배우게 한다 |
| `Grim.Breed.Start [Host\|Client]` | (서버) 곁의 번식장에 첫 암수 한 쌍을 넣는다. 클라이언트에서 치면 화면 「넣기」와 같은 길(복제된 후보 → `ServerStart`)로 부탁한다 |
| `Grim.Breed.Skip [초=1200]` | (서버) 모든 번식장의 시간을 당긴다 |
| `Grim.Breed.Loyalty <값> [종]` | (서버) 길들인 생물의 충성도를 정한다 |
| `Grim.Breed.Check [<종A> <씨앗A> <종B> <씨앗B>]` | 두 마리를 넣을 수 있나 — 화면과 같은 판정 · 까닭. 인자가 없으면 곁 번식장 후보의 첫 암수 |
| `Grim.Breed.Release [Host\|Client]` | (서버) 보관함의 마지막 새끼를 곁의 상자에 풀어놓는다 |
| `Grim.Breed.Mouse <글자>` | (로컬 · 창 모드) 소지품 화면에서 그 글자의 버튼(탭 · 번식장 줄 · 넣기) 가운데에 슬레이트 마우스 누름 · 뗌 — OS 마우스 메시지가 들어오는 함수를 그대로 불러 창 찾기 · 맞히기까지 실제 입력과 같은 길(OS 커서는 안 움직임) |
| `Grim.Breed.Stow [Host\|Client]` | (서버) 곁 상자에 풀어놓은 그 플레이어의 부모(0세대)를 모두 보관함으로 — 「M5 완료」 확인에서 새끼만 일꾼으로 남긴다 |
| `grim.Breed.MutantChance <0~1>` | (개발 빌드 cvar) 돌연변이 확률을 이 값으로 고정하고 부모 덧붙임을 끈다. −1 = 끔(ini 값) |
| `Grim.Breed.Pick <줄\|Start\|Cancel>` | (로컬) 열린 「번식장」 탭에서 그 줄(0부터) · 넣기 · 그만두기를 누른 셈 — 화면 찍기(`Scripts/Creatures/capture_breeding.ps1`) |
| `Grim.Breed.Dump [Local\|Remote]` | 번식장 · 보관함의 새끼 · 세계의 새끼 — 색 「영역:팔레트[m]#RRGGBB」 |

2인 확인: `Scripts/Creatures/net_check_breeding.ps1` — 서버가 클라이언트 곁에 켈피 한 쌍을 놓고, 클라이언트가 조건을 본 뒤(충성도 40 이면 그 까닭) 화면과 같은 RPC 로 넣고, 시간을 당겨 새끼가 클라이언트 보관함으로 → 풀어놓기. 번식장 · 보관함의 새끼 · 풀어놓은 새끼의 몸 색을 서버가 본 것과 클라이언트가 본 것으로 견준다. 저장: `Scripts/Creatures/check_breeding_save.ps1` — 번식 중에 끄고 켜도 남은 시간이 이어지고, 새끼 기록이 다시 켜도 같다. 「M5 완료」: `Scripts/Creatures/check_mutant_worker.ps1` — 돌연변이 확률 1 로 켈피 새끼를 내고 부모를 보관함에 넣은 뒤 새끼만 풀어놓아, 새끼 씨앗이 마른 밭에 물을 주는지 일꾼 덤프로 본다.

**계획과 달라진 것 · 정할 것**

- 부모를 번식장 안으로 옮기지 않는다. 풀어놓은 채 일하고, 번식장은 「종 + 씨앗」만 쥔다. 그래서 부모를 거두면 멈춘다.
- 새끼는 번식장에서 바로 세계로 나오지 않고 보관함으로 간다(계획대로). 보관함을 아직 안 배웠으면 기다린다.
- 「물려받은 변이 색도 돌연변이」는 이 갈래가 고른 것이다. 돌연변이 일꾼은 1.5배 빠르니(Q433) 돌연변이끼리 낳으면 돌연변이가 자주 난다 — 정할 것으로 올렸다. 거대 대물림 10 %, 새끼의 충성도 50 · 성격 새로 굴림과 함께 [Q447](../spec/decisions#q447) 에서 물었고, 12-09 셋 다 지금 값으로 정했다(가 ① · 나 ① · 다 ①).

## M3 범위

- 묶음 1(이번): 위 전부 — 3종 · 생태계 스폰 · AI · 두 속성 상성 · 튜토리얼 이벤트.
- 묶음 2(갈래 T, 이번): 길들이기(파크툼 6) · 충성도 · 성격 · 명령 · 탑승(켈피) · 세이브 참여 · 튜토리얼 `Creature.Tamed.Small` — 위 「길들이기」 · 「충성도」 · 「탑승」.
- 영역 다툼 · 날씨 반응은 다음. 번식은 [번식](#breeding), 노동은 [거점 일꾼](./creature-work).

## 나중 설계(M4~M5)

- **노동**은 만들었다 — [거점 일꾼](./creature-work). 일꾼의 배고픔 · 피곤함은 아직 계획이다.
- **번식**은 만들었다 — [번식](#breeding). 남은 것: 능력치 여섯 개(IV)와 돌연변이 IV 상한, 번식군(다른 종끼리), 알 · 자라는 과정.
- 충성도 · 탑승은 M3 갈래 T 에서 만들었다(위). 일꾼의 작업 속도는 `GrimTamingMath::GetWorkSpeedScale`(단계 × 성격)을 쓴다.
- **영역 다툼**: 대형 종 `TerritoryRadius` — 다른 대형 종이 들어오면 서로 공격, 체력 30% 이하면 후퇴.
