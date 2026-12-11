# 마법 · 상호작용 시스템

> 스펙: [마법](../spec/magic) (R01 · R05 · R06 · R07 · R16)
>
> 상태: **구현 문서** (2026-11-06 코드 대조). 코드 `Source/Grimoire/Magic/` · `Source/Grimoire/MagicFX/` · `Source/Grimoire/Targeting/` · `Source/Grimoire/Interaction/`. 아직 없는 것은 절마다 「계획」 · 「(미구현)」으로 밝힌다.

## GAS 위에 올리는 방식

| 스펙 개념 | GAS 구현 |
|---|---|
| 마법 하나 | `UGameplayAbility` 서브클래스(`UGrimSpellAbility`) + 정의 데이터 `UGrimSpellDefinition` |
| 마나 소모 · 쿨다운 | Ability 의 Cost GE · Cooldown GE(서클 격 차이 · 숙련도 · 완드 보정은 GE 의 SetByCaller) |
| 피해 · 화상 · 젖음 등 | `UGameplayEffect`(즉시 / 지속 / 주기) + 부여 태그 `State.*` |
| 속성 | GameplayTag `Element.Fire` 등. 마법 · 완드 · 생물 · GE 모두 이 태그를 단다 |
| 서클 | `Circle` 어트리뷰트(마법 정의의 `Circle` 과 비교). 승급은 `UGrimProgressionComponent` |
| 배운 마법 | ASC 의 `GiveAbility` + `UGrimSpellbookComponent` 의 목록(저장용) · 숙련도(마법별 XP) · 단축 슬롯 |
| 상성 | 피해 계산 `UGrimDamageExecution`(GameplayEffectExecutionCalculation)에서 공격 속성 × 대상 속성 → 배율 |

ASC 는 **플레이어는 `AGrimPlayerState`**, **생물은 `AGrimCreature` 자신**이 소유한다. 플레이어 캐릭터가 죽어도 서클 · 마법은 남는다.

## 마법 정의 `UGrimSpellDefinition`

`Source/Grimoire/Magic/GrimSpellDefinition.h` — `UPrimaryDataAsset`, Asset Manager 타입 `Spell`.

| 속성 | 뜻 |
|---|---|
| `DisplayName` · `Description` · `Icon` | 표시용 |
| `SpellTag` | `Spell.*` 이름 태그. 피해 GE 의 에셋 태그로 붙는다 |
| `Element` | 공격 속성 `Element.*` — 상성 계산 |
| `Circle` | 필요 서클 1~10. 배울 때 · 시전할 때 확인 |
| `AbilityClass` | 비우면 공용 `UGrimSpellAbility` |
| `ManaCost` · `ChannelManaPerSecond` · `Cooldown` · `CooldownTag` | 시전 비용 · 누르는 동안 초당 비용(Stream 만, Q19) · 쿨다운(`Cooldown.Spell.*`, 마법마다 달라야 서로 막지 않음) |
| `CastMontage` · `CastWindup` · `bChanneled` | 시전 동작(연출 쪽이 Cast 큐에서 재생) · 입력부터 실제 발사까지 초(시전 시간 — 0.25초 아래는 즉발로 본다, 지침이면 그 이상만 ×1.3: `UGrimSpellAbility::GetCastTime`) · 누르고 있는 동안 지속 |
| `Delivery` | `Bolt` · `Stream` · `Cone` · `Beam` · `Lob`(포물선 — 중력 ×1 을 받는 투사체, 조준점에 떨어지게 낮은 호로 던진다: 라피스) · `Ally`(아군 하나 — 날아가지 않음, Q296 쿠라) — [투사체 · 시전 감각](./spell-feel#전달-방식-delivery-다시-정의) |
| `Radius` · `Range` | 판정 반지름(Bolt 구 · Stream 구간 스윕 · Beam 스윕) · 사거리(조준 트레이스 · 락온 거리 · Bolt 수명) |
| `ProjectileClass` · `BoltSpeed` · `HomingStrength` | Bolt: 비우면 `AGrimSpellProjectile` · 속도 · 락온 대상 유도(초당 최대 회전 각, 0 = 없음) |
| `StreamLaunchSpeed` · `StreamGravityScale` · `StreamTickInterval` · `StreamSegments` · `StreamSplashRadius` · `StreamStimulusInterval` | Stream: 뿜는 속도 · 중력 배율 · 서버 판정 주기 · 포물선 구간 수 · 떨어진 곳 물보라 반지름 · 한 대상에 자극을 주는 간격 |
| `ConeHalfAngle` · `ConeRange` · `ConeFalloff` | Cone: 반각 · 거리 · 거리별 자극 세기 `FGrimConeFalloff { NearDistance, NearIntensity, FarIntensity, Exponent }` |
| `Damage` · `ImpactEffect` | 기본 피해(0 이면 피해 없음). 비우면 `UGrimGE_SpellDamage` |
| `AllyHeal` · `AllyEffects` | Ally: 대상 HP 를 채우는 양(× 서클 위력 배율, 쓰러진 대상은 안 채움) · 대상에게 거는 GE 목록(쿠라 = `UGrimCureDiseaseEffect` · `UGrimStopBleedingEffect`) |
| `BeamMaxTargets` | Beam: 맞히는 대상(ASC 가 있는 것) 수. 0 = 다 지나가며 맞힘, 풀멘 = 1(첫 대상에서 멈춘다) |
| `HitEffects` · `HitEffectSeconds` | 맞은 대상에 거는 지속 GE 목록 · 시간(`SetByCaller.Magic.Duration`). 피해가 들어가는 대상에만, 피해 **뒤에** 건다(마쿨라 = `UGrimGE_Curse` 10초) |
| `WetShockDamageScale` · `WetShockSeconds` · `WetChainRadius` · `WetChainMaxTargets` · `WetChainDamageScale` | 젖은 대상 감전(풀멘): `State.Wet` 이면 피해 × 앞의 값 + 감전 · 둘레 반지름 안의 젖은 대상 몇까지 튀고 튄 피해 배율. 0 = 감전 없음 — [라피스 · 풀멘 · 마쿨라](#lane-c-spells) |
| `Stimulus` | 사물에 주는 속성 자극 `FGrimElementalStimulus`(속성 · 세기 · 출처). Cone 은 세기를 `ConeFalloff` 로 바꾼다 |
| `VisualSet` | 연출 묶음 `UGrimSpellVisualSet`(`Source/Grimoire/Core/GrimSpellFXTypes.h`). 연출 쪽(MagicFX) 큐 처리기가 읽는다. 비어도 게임은 돈다 |
| `Color` | VisualSet 이 없을 때 투사체 임시 구 색(엔진 기본 구 + `BasicShapeMaterial` 의 `Color`). 스킬북 표지 색 |
| `bTracksProficiency` · `ProficiencyProfile` · `ProficiencyExtraEffect` | 숙련도를 쌓는가(기본 공격 = false) · 경험 곡선 바꾸기 · 추가 효과 — [숙련도](#숙련도-q26) |

- 에셋 `Content/Grimoire/Magic/Spells/DA_Spell_*` 은 스크립트가 만든다 — **스크립트가 수치의 정본**이다: `Scripts/Magic/make_spells.py`(플라미스 · 아쿠엘 · 벤투스 · 이그니스 · 쿠라 · 라피스 · 풀멘 · 마쿨라), `Scripts/Magic/make_basic_attack.py`(기본 공격), `Scripts/Magic/make_pactum_spells.py`(파크툼 6 — 목록 `Content/Grimoire/Data/PactumSpells.csv`, [생물 — 파크툼 주문](./creatures#파크툼-주문)). 파크툼 볼트는 `Source/Grimoire/Magic/GrimPactumProjectile.h` 의 `AGrimPactumProjectile`(생물에 맞으면 피해 대신 포획 판정).
- 하나의 `UGrimSpellAbility` 클래스가 여러 마법을 낸다: 마법서가 `GiveAbility` 할 때 Spec 의 `SourceObject` 에 정의를 넣고, 어빌리티는 Spec 에서 정의를 꺼낸다.

### 시작 마법 (M1.5 제안값)

게임에서는 **시작할 때 아는 마법이 없다**(R31 — 기본 공격까지 튜토리얼 스킬북으로 배운다). 아래 셋은 설정 `bGrantStartingSpells`(기본 false)가 켜졌거나 명령줄에 `-GrimStartingSpells` 가 있을 때만 준다(`UGrimMagicSettings::ShouldGrantStartingSpells` — 헤드리스 확인 스크립트가 쓴다). 표시 이름은 데이터: 불씨 = 플라미스 · 물줄기 = 아쿠엘 · 미풍 = 벤투스.

| 에셋 | 마법 | 속성 | 전달 | 마나 | 쿨다운 | Windup | 피해 | 자극 세기 | 사거리 |
|---|---|---|---|---|---|---|---|---|---|
| `DA_Spell_Ember` | 불씨 | 불 | Bolt 7500cm/s, 반지름 10, 유도 60°/s | 10 | 0.6s | 0.1s | 10 | 1.0 | 25m |
| `DA_Spell_WaterJet` | 물줄기 | 물 | Stream(누르는 동안) 1400cm/s, 중력 ×1, 0.1초 · 8구간, 반지름 15, 물보라 40 | 2 + 초당 10 | 0.3s | 0.05s | 자극마다 4 | 1.0, 대상마다 1초에 한 번 | 12m |
| `DA_Spell_Breeze` | 미풍 | 바람 | Cone 반각 30° · 10m | 6 | 0.8s | 0.1s | 3 | 1.5m 안 2.8 → 10m 0.6 | 10m |

미풍 세기는 양초 규칙(바람 0.3~2.5 키움, 2.5 이상 꺼짐)에 맞춘 거리 곡선이다: 시작점(완드 끝)에서 약 2.7m 안이면 돌풍(끔), 그 밖은 키움. 물줄기는 처음 닿는 순간 자극을 주므로 양초는 한 번 스치면 꺼진다.

## 수치 설정 `UGrimMagicSettings`

`Config/DefaultGame.ini` 의 `[/Script/Grimoire.GrimMagicSettings]`(프로젝트 설정 > Game > Grimoire Magic). 구현: `Source/Grimoire/Magic/GrimMagicSettings.h` 의 `UGrimMagicSettings`.

| 키 | M1 값 |
|---|---|
| `StartingSpells` · `bGrantStartingSpells` | 불씨 · 물줄기 · 미풍 · false — 개발 옵션일 때만 준다(위 「시작 마법」) |
| `StartingWandClass` · `WandSocketName` | `AGrimWand` · `hand_r` — 손에 붙는 완드 **액터**(모양 · 완드 끝). 쥐었는지는 장비 칸이 정한다([완드](#완드-agrimwand)) |
| `StartingCircle` · `MaxManaByCircle` | 1 · 100 / 130 / 160 / 200 / 250 / 300 / 360 / 430 / 510 / 600 — 표는 처음 마나(시작 서클 값)로만 쓰인다([서클](#서클)) |
| `ManaRegenPerSecond` | 2 |
| `bFriendlyFire` | false — 플레이어끼리는 피해 없음(속성 자극은 준다) |
| `DefaultAffinity` · `ElementAffinities` | 1.0 · 상성 표(아래) |
| `MaxLagCompensation` | 0.15 — 서버 Bolt 를 시전자 지연만큼 앞으로 당기는 상한(초) |
| `CloseAimDistance` · `ChestHeight` | 200 · 40 — 조준점이 2m 안이면 가슴(폰 위치 + 40cm)에서 쏜다 |
| `HomingMaxAngle` | 60 — Bolt 유도: 대상이 진행 방향에서 이보다 벗어나면 휘지 않는다 |
| `MaxConeTargets` · `StreamKeepTargetAngle` | 16 · 45 — Cone 대상 상한 · Stream 이 시작 때 잡은 대상을 계속 따라가는 각 |
| `MaxAimOriginError` · `MaxAimAngleError` · `AimRangeSlack` | 800 · 60 · 300 — 서버의 TargetData 검증 허용치 |

## 시전 흐름

구현: `Source/Grimoire/Magic/GrimSpellAbility.h` 의 `UGrimSpellAbility`, 순수 계산 `Source/Grimoire/Magic/GrimSpellDelivery.h`(`GrimSpellDelivery`), 투사체 `Source/Grimoire/Magic/GrimSpellProjectile.h` 의 `AGrimSpellProjectile`, GE `Source/Grimoire/Magic/GrimMagicEffects.h`.

1. 입력: 캐릭터가 `UGrimAbilitySystemComponent::AbilityInputTagPressed(Input.Spell.BasicAttack | Input.Spell.Slot1~4)`. 서버가 **지금 세트의 칸 i 에 놓인 마법 Spec 에만** `Input.Spell.Slot(i+1)`, 기본 공격 Spec 에 `Input.Spell.BasicAttack` 을 동적 태그로 붙여 두므로(아래 [조작](#조작-q29)) 그 마법만 발동한다.
2. `UGrimSpellAbility`(InstancedPerActor · LocalPredicted):
   - `CanActivateAbility` — 정의 있음 · 완드 있음(장비 완드 칸이 비었거나 부러졌으면 없음 — 기본 공격 입력은 주먹질, Q71 · Q22) · `Circle` ≥ 정의의 서클 · 쿨다운 · 비용. 막히면 [마법 실패 알림](#마법-실패-알림-q64)이 까닭을 알린다.
   - `CommitAbility` — 비용 `UGrimGE_SpellCost`(즉시, `Mana += SetByCaller.Magic.ManaCost`), 쿨다운 `UGrimGE_SpellCooldown`(지속 `SetByCaller.Magic.Cooldown` 초, `CooldownTag` 를 Spec 의 `DynamicGrantedTags` 로). 클라이언트도 예측 적용한다.
   - 완드 · 숙련도 보정: 비용 = `ManaCost × (1 − ManaEfficiency) × 숙련도 ManaCostMultiplier`, 쿨다운 = `Cooldown × 숙련도 CooldownMultiplier`(`GrimMagicMath::CalcCooldown` · [숙련도](#숙련도-q26)) — **쿨다운을 줄이는 것은 숙련도뿐**(Q166). 완드 `CastSpeed` 는 시전 시간에만 걸린다(아래 「시전 시간」). 누르는 마법은 시작할 때 `ManaCost` + 첫 판정 몫이 있어야 한다.
3. 조준 · 네트워크 — 자세한 표는 [투사체 · 시전 감각 — 네트워크](./spell-feel#네트워크-—-내-화면에서는-즉시):
   - **시전자(로컬)**: `UGrimTargetingStatics::FindAimProvider(폰)->GetCurrentAim(사거리)`(Cone 은 `ConeRange`), 제공자가 없으면 카메라 정면 Visibility 트레이스 → `FGrimAimResult`. 원격 클라이언트는 먼저 지금 시선(컨트롤 회전)을 `UGrimAbilitySystemComponent::Server_SyncAimView`(신뢰 RPC)로 보내고, 이어서 이것을 `FGameplayAbilityTargetData_SingleTargetHit`(TraceStart = 시선 시작, Location = 조준점, Actor = 대상, Item = 모드)로 서버에 보내고, 바로 **Cast 큐(예측)** · Stream 이면 **Channel 큐(예측, 끝나면 거둠)** 를 띄우고, Bolt 면 `CastWindup` 뒤 **가짜 볼트**를 쏜다.
   - **서버**: TargetData 를 받으면 검증(`IsClientAimPlausible` — 시선 시작이 폰 근처, 조준점이 사거리 안, 방향이 폰 조준과 60° 안. 대상은 `CanBeTargetedBy` · 거리를 다시 보고 조준점을 서버에서 다시 구함). 어긋나면 서버 조준(카메라 캐시 · 컨트롤 회전) — 경고 줄에 어느 검사에 걸렸는지(`시선시작오차` · `조준점거리` · `각` · 서버 · 클라이언트 yaw)를 남긴다.
   - **시선 먼저 보내기(2026-12-01)**: 서 있는 원격 클라이언트의 시선은 캐릭터 이동 갱신(`ServerMove`)으로만 서버에 가서, 제자리에서 홱 돌아 바로 쏘면 서버가 아직 옛 시선을 보고 「방향 60° 밖」으로 거부했다(2인 점검에서 160° 돌아 쏘기). `Server_SyncAimView` 는 TargetData 와 같은 액터 채널(플레이어 스테이트의 ASC)의 신뢰 RPC 라 **TargetData 보다 먼저** 도착해 서버 컨트롤 회전을 지금 값으로 맞추고, 받은 시선 · 시각을 ASC 에 둔다. 그 전에 보낸 이동 갱신(비신뢰 · 폰 채널)이 늦게 와 컨트롤 회전을 옛 값으로 되돌릴 수 있어, 방향 검사는 「지금 서버 시선」에 걸리면 **1초 안에 받은 보낸 시선**으로 한 번 더 본다(같은 60°). 경고 줄에 `보낸시선 yaw=…(n초 전)` 도 남긴다. 컨트롤 회전은 원래 클라이언트가 정하는 값(`ServerMove` 가 그대로 싣는다)이라 새로 믿는 것은 없고, 검증 기준(800 cm · 60° · 사거리 + 300)은 그대로다. 콘솔 `Grim.Magic.SyncAimView 0` = 예전 동작(전후 확인용). 그 콜백 안(클라이언트 예측 키 창)에서 같은 Cast · Channel 큐를 실행 → 시전자는 두 번 보지 않는다. 지연 = 핑 ÷ 2 로 `SplitLag` → 남은 Windup 만큼 기다렸다가 판정, 이미 지난 시간은 Bolt 를 앞으로 당김(`CatchUp`, 상한 0.15초).
   - 리슨 서버 호스트 · 단독은 TargetData 없이 바로 서버 경로.
   - Bolt · Cone · Beam 은 **서버가 판정 뒤 어빌리티를 끝낸다**(복제). 끝 복제가 안 오면 2초 뒤 스스로 끝낸다. Stream 은 시전자가 떼면(`InputReleased`) 끝낸다 — 서버는 판정을 한 번도 못 했으면 끝나기 전에 한 번 한다(`EndAbility` 안에서 아직 안 쐈으면 쏜다 — Bolt 도 같다).
   - 예외: **기본 공격**은 원격 시전자가 가짜 볼트를 쏘자마자 끝낸다. 끝 RPC 는 조준(TargetData) RPC 뒤에 가므로 서버는 이미 쏠 수 있고, 판정 전에 끝이 오면 위의 「끝나기 전에 한 번」으로 나간다 — 연타 리듬(0.3초)이 왕복 지연에 묶이지 않게.
4. 판정(서버, 시작점 · 방향은 시차 보정 `GrimSpellDelivery::ComputeLaunch` — 완드 끝 → 조준점, 2m 안은 가슴에서):
   - **Bolt**: `AGrimSpellProjectile` 스폰(복제 · 위치 복제). 지형 · 사물(WorldStatic/Dynamic)에 막히고 폰 · 물리체는 겹쳐 맞는다. 시전자는 무시. 수명 = `Range ÷ BoltSpeed`. 대상이 있으면 틱마다 `SteerTowards`(초당 `HomingStrength`°, 60° 넘게 빗나가면 안 휨). 맞으면 Impact 큐.
   - **Stream**: `StreamTickInterval` 마다 `TraceStreamArc` — 조준점을 지나는 낮은 호(`SolveLaunchDirection`)를 `StreamSegments` 구간으로 구 스윕, 첫 지형 · 사물에서 끝나고 그 자리 `StreamSplashRadius`(40cm) 안의 것도 맞는다(바닥의 양초를 낮게 스칠 때 바닥이 먼저 닿으므로). 걸린 대상마다 `StreamStimulusInterval` 에 한 번 자극 · 피해 · Impact 큐(처음 닿으면 바로). 틱마다 `ChannelManaPerSecond × 주기` 마나, 모자라면 끝. 시작 때 잡은 대상이 폰 조준에서 45° 안이면 계속 따라가고, 아니면 지금 시선으로.
   - **Cone**: 시작점에서 `ConeRange` 구 오버랩 → 받는 쪽(속성 사물) · ASC 가 있는 것 중 `IsInCone`(반각) · 시야(벽 너머 제외) → 가까운 순 16개까지, 거리별 세기 `ConeIntensityAt` 로 자극 · Impact 큐.
   - **Beam**: 구 스윕(`SweepMultiByObjectType`) — 폰 · 물리체는 지나가며 맞히고, 첫 지형 · 사물에서 멈춘다. 맞은 곳마다 Impact 큐.
   - 네 방식 모두 **감지용 영역**(질의 전용이고 아무것도 막지 않는 트리거 상자 — 전투 금지 구역 · 퀘스트 발동 · 서식 구역)은 맞은 것으로 치지 않고 지나간다(`AGrimSpellProjectile::IsSensorComponent`, 2026-11-05 플레이 테스트에서 마법탑 실내 상자에 맞아 몸 앞에서 터지던 버그).
   - 조준점 · 유도: 대상이 있으면 발사 때 대상의 지금 조준점을 다시 읽고 Bolt 는 대상 쪽으로 휜다. **줌인 조준(`Mode = Zoom`)이면 대상이 있어도 따라가지 않고 겨눈 곳으로 곧게**(`UGrimSpellAbility::FollowsTarget`, R24).
5. 맞은 대상마다 `UGrimSpellAbility::ApplySpellHit`:
   - **지침 빗나감**(Q132, 2026-11-18): 대상에 ASC 가 있고(생물 · 플레이어) 시전자가 지침(피곤함 50~79)이면 먼저 `RollTiredMiss` — 빗나가면 피해 · 속성 자극 · 숙련도 경험 없이 끝나고 시전자 화면에 「MISS」(`UGrimSpellbookComponent::ClientShowMiss` → `AGrimMissText`). 사물은 늘 맞는다. 시전 시간(`GetCastTime` — 시전 시간 0.25초 이상인 마법만 ×1.3)도 지침을 본다 — [생존 — 피곤함](./survival#피곤함).
   - 대상 ASC(액터 → 폰이면 PlayerState 순으로 찾음)가 있으면 피해 GE 적용. 플레이어끼리는 `bFriendlyFire` 가 아니면 피해 없음. **전투 금지 구역**: 시전자나 대상 ASC 에 `Zone.NoCombat`(마법탑 실내 — `Source/Grimoire/Factions/GrimNoCombatVolume.h` 의 `AGrimNoCombatVolume` 이 붙인다)이 있으면 피해만 막고 속성 자극은 준다(`UGrimSpellAbility::IsCombatBlocked`, 주먹질도 같다). 피해 Spec 은 `SetByCaller.Magic.Damage = Damage × 완드 속성 위력` 과 에셋 태그 `Element.*` · `Spell.*` 를 가진다.
   - 피해가 들어가는 대상에는 이어서 `HitEffects`(마쿨라 저주)를 걸고, 젖은 대상이면 감전 · 둘레로 튐(풀멘) — 본체는 `ApplySpellHitScaled`, [라피스 · 풀멘 · 마쿨라](#lane-c-spells).
   - `UGrimElementalStatics::ApplyStimulusToActor(대상, Stimulus, 시전 폰)` — 받는 쪽(`IGrimElementalReceiver`)이 있으면 반응 규칙. Magic 은 구현체를 모른다. Cone 은 세기를 거리별 값으로 바꿔 준다.

### 연출 큐 (GameplayCue)

Magic 은 그리지 않고 `GrimCueTags`(`Source/Grimoire/Core/GrimSpellFXTypes.h`) 큐를 **실행만** 한다. 처리기(MagicFX)가 없어도 게임은 돈다. 파라미터는 `UGrimSpellAbility::MakeSpellCueParameters`: `SourceObject` = 정의, `Location` · `Normal`, `AggregatedSourceTags` 에 `Element.*`, `Instigator` · `EffectCauser` = 시전 폰. ASC 는 시전자의 것(PlayerState — 늘 관련성 있음).

| 큐 | 어디서 | Location · Normal |
|---|---|---|
| `GameplayCue.Spell.Cast` (Execute) | 시전자: `ActivateAbility`(예측) / 서버: TargetData 콜백 · 호스트는 `BeginAuthorityCast`. **누르는 순간** 한 번 — 실제 발사는 `CastWindup` 뒤라 섬광은 처리기가 그만큼 늦춰도 된다 | 시작점(완드 끝 또는 가슴) · 발사 방향 |
| `GameplayCue.Spell.Channel` (Add/Remove) | Stream(`bChanneled`)만. Cast 와 같은 곳에서 `K2_AddGameplayCueWithParams(.., bRemoveOnAbilityEnd)` → 어빌리티가 끝나면 거둔다 | 시작 때의 시작점 · 방향. 줄기 모양은 처리기가 `UGrimSpellAbility::TraceStreamArc` 로 매 프레임 같은 식을 그린다 |
| `GameplayCue.Spell.Impact` (Execute) | 서버 확정 뒤(예측 키 없음 → 시전자 포함 모두): Bolt 투사체 명중, Stream 자극 때, Cone 대상마다, Beam 맞은 곳마다(아무것도 안 맞으면 끝점에 한 번), 풀멘이 튄 대상마다 | 맞은 곳 · 표면 법선(Cone 은 −발사 방향). Beam · 튄 번개는 **시작점**(완드 끝 · 앞 대상)을 효과 문맥의 Origin 에 싣는다 — 큐 인자에는 그 칸이 없다. 처리기가 Origin 에서 맞은 곳까지 `VisualSet.LaunchStreak` 을 긋는다 |
| `GameplayCue.Magic.Fizzle` (Execute) | 마법이 걸리지 않음(Q64) — 서버 판정 뒤(모두). 처리기 `UGrimCueNotify_Fizzle`(`Source/Grimoire/Magic/GrimCastFailure.h`), 에셋 `GC_Magic_Fizzle`(`/Game/Grimoire/Magic/Cues`, `Scripts/Magic/make_fizzle_cue.py`) | 완드 끝(완드가 없으면 손 앞) · 계약 실패면 생물 자리, `RawMagnitude` = 까닭 |

- Bolt 의 **꼬리**는 큐가 아니라 투사체(진짜 · 가짜 모두)가 `VisualSet.Trail` 을 직접 붙인다(움직이는 액터라서). 색은 `UGrimSpellVisualSet::TintNiagara`(`Source/Grimoire/Core/GrimSpellFXTypes.h`)가 Niagara 사용자 변수 중 이름에 `Color` 가 든 것 모두에 `ElementColor` 를 넣는다(팩마다 이름이 달라서 — 연기 · 흙 · 먼지 색은 둔다). VisualSet 의 `bHideProjectileMesh` 가 켜져 있으면 투사체의 색 구를 숨긴다(볼트 이펙트가 머리 빛까지 그릴 때 — 불씨 · 기본 공격). VisualSet 이 없으면 속성색 구만.
- 시전자 클라이언트에서는 진짜 투사체 복제본을 숨기고(가짜가 대신 보인다), 진짜가 사라지면 같은 마법의 가장 오래된 가짜도 지운다. 가짜는 판정 없이 지형 · 사물에서 멈춰 사라지고, 터짐은 서버 Impact 큐가 그린다.

### 디버그 · 2인 확인

- 콘솔(`Source/Grimoire/Magic/GrimMagicDebug.cpp`) `Grim.Magic.Cast <마법 이름 일부> [대상 클래스|None] [누르는 초] [지연초]` — 로컬 플레이어가 원점에 가장 가까운 그 클래스 액터를 고정 조준해 시전(0.5초 뒤 누름). 대상 「OtherPlayer」 = 나 말고 가장 가까운 다른 플레이어(아군 마법 — 쿠라 2인 점검). `Grim.Magic.Place <대상 클래스> <거리cm> [지연초]` — 서버가 원격 클라이언트 폰을 그 대상 −X 쪽에 두고 대상을 보게. `Grim.FX.Bolt <마법 정의 이름> <X> <Y> <Z> <요> [피치] [터질 거리cm]` — 시전 없이 그 자리에서 볼트 연출만(판정 없는 가짜 투사체 + 섬광, 거리를 주면 거기서 터짐 연출 — `Scripts/MagicFX/capture_bolt.ps1` 이 쓴다).
- 헤드리스 확인 스크립트는 시작 마법이 있어야 하므로 `-GrimStartingSpells` 를 붙여 띄운다.
- `Grim.Magic.DumpTargets <클래스 이름 일부> [지연초]` — 이 프로세스에서 본 그 클래스의 ASC 가진 액터마다 `MagicTarget <클래스> hp=… cursed=… shocked=… wet=…` 한 줄(2인 확인에서 서버 · 클라이언트가 같은 피해 · 상태를 보는지).
- `Scripts/Integration/net_check_delivery.ps1` — 헤드리스 리슨 서버 + 클라이언트에서 원격 클라이언트가 불씨 → 먼 미풍 → 가까운 미풍 → 불씨 → 물줄기(1.5초)를 양초에 쏘고 양쪽 `Grim.Interaction.Dump` 를 비교한다. 이어서(M6 갈래 C) 서버가 유니콘(HP 1500)을 세우고 원격 클라이언트가 라피스 · 풀멘 · 마쿨라 책을 읽고 서클을 강제로 3 까지 올린 뒤 마쿨라 → 라피스 → (서버가 적심) → 풀멘을 쏘고 양쪽 `Grim.Magic.DumpTargets Creature` 를 비교한다. 결과 `Saved/NetCheck/delivery_*.log`. **함정 — 클라이언트 시계가 앞선다**: 클라이언트의 `Grim.At` 시각은 접속에 걸린 시간만큼(1.3 ~ 3.5 초) 서버 시간표보다 일찍 온다. 서버 일(책 놓기 · 적시기)은 그것에 기대는 클라이언트 일보다 5 초쯤 앞에 둔다(`ClientAt`). `Grim.Magic.Cast … Creature` · `DumpTargets` 는 컨트롤러를 건너뛰고(서버에는 `GrimCreatureAIController` 도 이름에 Creature 가 든다), 덤프 줄 끝에 자리(`at=`)를 적는다.
- 조작(실제 입력과 같은 길): `Grim.Input.Press <Basic|Slot1~4|Protego|Dodge> [대상 클래스|None] [누르는 초] [지연초] [횟수] [간격초]` · `Grim.Input.SlotSet <1부터> [지연초]` · `Grim.Input.Dump [지연초]`(플레이어마다 보이는 세트 · Spec 입력 태그 · 연타 번째). `Scripts/Integration/net_check_controls.ps1`(`-Shift 60` 선택) — 원격 클라이언트가 배우기 전 기본 공격 입력(= 주먹질) → 기본 공격 스킬북 읽기 → 슬롯 1(Bolt) → 기본 공격 4연타 → 슬롯 2(Stream) → 세트 2 의 빈 칸 → 세트 1 → 너무 빠른 연타를 하고 양쪽 로그를 비교한다. 결과 `Saved/NetCheck/controls_*.log`. 기기가 바빠 맵 로드가 늦으면 `-Shift` 로 시간표를 미룬다.

## 조작 (Q29)

> **M2 갈래 K** — 호그와트 레거시 배치를 그대로 따른다(키보드 · 마우스와 패드 둘 다). 근거 · 불확실한 짝은 [레퍼런스 — 조작](../spec/references#호그와트-레거시-—-조작-q29). 구현: `Source/Grimoire/Magic/GrimSpellSlotInput.h`(`GrimSpellSlotInput` · `FGrimSpellSlotInputMath` · `UGrimSpellInputSettings`), 입력 받기는 `Source/Grimoire/Character/GrimPlayerCharacter.h`, 콘솔 `Source/Grimoire/Magic/GrimSpellInputDebug.cpp`.

| 동작 | 키보드 · 마우스 | 패드 | 입력 에셋 → 태그 |
|---|---|---|---|
| 기본 공격 | 좌클릭 | R2/RT **짧게**(0.2초 안에 뗌 — `Tap`) | `IA_BasicAttack` · `IA_BasicAttackPad` → `Input.Spell.BasicAttack` |
| 지금 세트 슬롯 1~4 바로 시전 | 1 ~ 4 | R2/RT **누른 채** Y · B · A · X (△ · ○ · ✕ · □) | `IA_SpellSlot1~4` · `IA_SpellSlotPad1~4`(`IA_SpellSetHold` Chord) → `Input.Spell.Slot1~4` |
| 세트 고르기 | F1 ~ F4(UI 갈래 `IA_SpellSet1~4`) | R2/RT 누른 채 십자키 ↑ → ↓ ← | `IA_SpellSetPad1~4`(Chord) → `RequestSlotSet` |
| 다음 · 이전 세트(보조) | 마우스 휠 | — | `IA_SpellSetNext/Prev` → `CycleSlotSet`(`bMouseWheelCyclesSets`) |
| 방어(Protego 자리) | Q | Y/△ | `IA_Protego` → `Input.Action.Protego` — **자리만**(어빌리티 없음) |
| 회피 구르기 | 왼쪽 Ctrl | B/○ | `IA_Dodge` → `Input.Action.Dodge` — **자리만** |
| 점프 | Space | A/✕ | 템플릿 `IA_Jump` |

- 키는 `Content/Grimoire/Input` 의 `IMC_Spell`(`Scripts/Character/make_input.py` — 패드 칸 · 세트 순서는 `PAD_SLOT_KEYS` · `PAD_SET_KEYS`). 트리거는 액션에 둔다: 패드 기본 공격 = `Tap`(0.2초), 패드 슬롯 · 세트 = `ChordAction(IA_SpellSetHold)`, 나머지는 트리거 없음(누름 = Started, 뗌 = Completed — 물줄기가 뗌을 받는다). 조준 입력(`IA_LockOn` · `IA_AimZoom` · `IMC_Targeting`)은 그대로.
- **세트 활성(패드)**: `IA_SpellSetHold`(R2/RT) 를 누르는 동안 캐릭터의 `bSpellSetHeld` — 얼굴 버튼은 슬롯이 되고 점프 · 방어 · 회피로 가지 않는다(C++ 에서 거른다). 누른 사이 슬롯 · 세트를 썼으면 뗄 때의 Tap 은 기본 공격으로 치지 않는다. HUD 는 그동안 슬롯 테두리를 밝힌다.
- **슬롯 입력 태그(서버)**: `GrimSpellSlotInput::RefreshSlotInputTags(ASC, 마법서)` — Spec 마다 `FGrimSpellSlotInputMath::ComputeInputTag`(기본 공격 → `BasicAttack`, 지금 세트 칸 i → `Slot(i+1)`, 아니면 없음)를 붙이고 관리 태그(슬롯 1~4 · 기본 공격)만 지운다. 바뀐 Spec 만 `MarkAbilitySpecDirty` → 소유 클라이언트로 복제되어 예측 발동도 같은 마법을 고른다. 부르는 곳: 캐릭터가 마법서 `OnSelectedSpellChanged`(배움 · 슬롯 배치)를 받을 때, 그리고 틱마다 `ActiveSlotSet` 이 바뀌었는지 보고(세트는 OnRep 이 없어 캐릭터가 본다). 세트를 바꾼 직후 태그가 복제되기 전(왕복 지연)의 누름은 앞 세트 마법이 나갈 수 있다.
- 옛 방식(「선택된 마법만 `Input.Spell.Cast`」 · 휠 = 다음/이전 마법)은 입력에서 뺐다. 마법서의 `SelectSpell` · `UGrimSpellSelectAbility`(`Input.Spell.Next/Prev`)는 남아 있지만 그 태그를 보내는 입력이 없다 — 그리모어 화면의 「지금 마법」 고르기에만 쓰인다(마법서 · UI 갈래 몫, 정리는 통합 때).
- 그리모어 책 촤르륵(R21)은 이제 **세트를 바꿀 때** — 캐릭터가 세트 변경을 보고 `FlipTo(세트, 그 세트 첫 마법 색)`(모든 기기, 세트는 복제된다).
- 설정 `[/Script/Grimoire.GrimSpellInputSettings]`: HUD 키 글자 `KeyboardSlotLabels`(1~4) · `GamepadSlotLabels`(RT+Y · RT+B · RT+A · RT+X) · `KeyboardBasicAttackLabel`(좌클릭) · `GamepadBasicAttackLabel`(RT) · `LabelSeparator` · `bMouseWheelCyclesSets`.

## 기본 공격 (R26)

> **M2 갈래 K** — 정의 `DA_Spell_BasicAttack`(`Scripts/Magic/make_basic_attack.py`), 어빌리티 `UGrimBasicAttackAbility`(`Source/Grimoire/Magic/GrimBasicAttackAbility.h`, `UGrimSpellAbility` 자식), 볼트 `AGrimBasicAttackProjectile`(`Source/Grimoire/Magic/GrimBasicAttackProjectile.h`), 대신 나가는 주먹질 `UGrimFistAbility`(`Source/Grimoire/Magic/GrimFistAbility.h`), 설정 · 순수 계산 `Source/Grimoire/Magic/GrimBasicAttackTypes.h`. 표시 이름은 데이터(정의의 `DisplayName`) — 코드는 이름을 모른다.

- **정의**: 표시 이름 「기본 공격」(데이터), `Spell.BasicAttack`, 무속성 `Element.None`(자극도 무속성 — 반응 규칙표 · 상성표에 행이 없어 사물엔 「충격」만, 속성 상태는 그대로), 1서클, Bolt(반지름 8 · 사거리 25m · 9000cm/s · 유도 60°/s), 마나 0 · 쿨다운 0(쿨다운 태그 없음), `CastWindup` 0, 피해 5, `bTracksProficiency = false`(그리모어 맨 앞 「기본」, 슬롯에 안 들어감, 숙련도 없음), 연출 `VS_BasicAttack`(옅은 하늘빛 `#CFE3FF`, 책장 0.15초).
- **스킬북으로 배운다**(사용자 스펙 변경, 2026-11-05): 시작 지급이 아니라 튜토리얼 첫 단계의 「기본 공격 스킬북」(가방 아이템 `Skillbook_BasicAttack`, `TeachesSpell = BasicAttack` — 월드 책 `AGrimSkillbook` 으로도 된다) — 보통 스킬북과 같은 `UseSkillbook` 길(1서클, 숙련도 없음 → 배우면 끝, 다시 읽으면 「이미 앎」). `UGrimBasicAttackSettings::BasicAttackSpell` 은 그 정의가 무엇인지 알려 주는 자리(튜토리얼 · 테스트가 읽는다).
- **연타 리듬**: 한 발 사이 `AttackInterval`(0.3초). 쿨다운이 아니라 `CanActivateAbility` 가 인스턴스의 마지막 발 시각으로 막는다 — 시전자는 그대로, 서버는 원격 시전자에게 `ServerIntervalTolerance`(0.08초)를 봐준다(거절되면 `[Server] 기본 공격 거절` 로그).
- **4연타 강타**(Q120): **마지막 발부터** `ComboWindow`(1초) 안에 이어 친 `ComboLength`(4) 번째가 강타 — 피해 × `HeavyDamageMultiplier`(3), 볼트 크기 × `HeavyBoltScale`(1.6, 모두에게), 맞은 대상 밀어냄(캐릭터 `LaunchCharacter` 수평 900 · 위 250cm/s, 물리 사물 속도 변화 600cm/s, 플레이어끼리는 아군 피해 설정을 따름). 창을 넘기거나 강타 뒤면 1번째부터. **사이에 쓴 슬롯 마법(스쿠툼 · 누르는 마법 포함)은 끊지도 세지도 않는다** — `UGrimSpellAbility` 가 기본 공격이 아니면 시작 · 끝에 `UGrimBasicAttackAbility::KeepComboAlive` 로 창만 다시 잰다(`FGrimBasicAttackMath::KeepAlive` — 이미 끊긴 연타는 되살리지 않음). 회피 어빌리티는 아직 없고(입력 자리만), 생기면 같은 함수를 부른다. 서버와 시전자가 **각자 시계로 같은 규칙**을 센다 — 판정 · 피해는 서버 값, 시전자 값은 가짜 볼트 크기 · HUD 「n/4」에만(`FGrimBasicAttackMath`).
- **조준 · 책**: 부모 그대로(소프트 락온 쪽으로 휨, 줌인 조준이면 곧게, Cast 큐 → 책장 한 장 · 무속성 문양 · 튕기기 동작).
- **주먹질 `UGrimFistAbility`(Q4 · Q71)**: 기본 공격을 **아직 배우지 않았거나 완드가 없을 때**(장비 완드 칸이 비었거나 부러진 완드 — `Status.WandMissing` · `Status.WandBroken`) 같은 입력(`Input.Spell.BasicAttack`)이 주먹질이 된다. 마법 정의가 없는 어빌리티라 캐릭터가 서버에서 한 번 준다(`EnsureGranted`, 태그 관리 밖). 기본 공격 Spec(그 입력 태그를 가진 마법)이 있고 완드가 있으면 `CanActivate` 가 물러나고, 기본 공격은 완드가 없으면 부모 검사로 막힌다 — 둘 중 하나만 나간다. 서버가 앞쪽 `FistRange`(130cm) · 반지름 `FistRadius`(35cm) 구 스윕, 받는 쪽 · ASC 가 있는 첫 대상에 피해 `FistDamage`(3, 플레이어끼리는 아군 피해 설정) · 무속성 자극 `FistStimulusIntensity`(0.5). 리듬은 같은 `AttackInterval`, 강타 · 동작 · 책장 · 이펙트 없음.
- 부모에 더한 고리(최소): `UGrimSpellAbility::MakeDamageSpec` 을 virtual 로, `OnSpellProjectileSpawning`(FinishSpawning 직전 — 진짜 · 가짜), `AGrimSpellProjectile::HandleHit` 을 virtual 로.
- 설정 `[/Script/Grimoire.GrimBasicAttackSettings]`: `BasicAttackSpell` · `AttackInterval` · `ServerIntervalTolerance` · `ComboWindow` · `ComboLength` · `HeavyDamageMultiplier` · `HeavyKnockbackSpeed` · `HeavyKnockbackUpSpeed` · `HeavyPhysicsSpeed` · `HeavyBoltScale` · `FistRange` · `FistRadius` · `FistDamage` · `FistStimulusIntensity`.
- 테스트: `Grimoire.Input.SlotMath` · `.Labels` · `.SpecTags`(주먹질 한 번 지급 · 기본 공격 스킬북으로 배움 · 마법서 · ASC 로 세트를 바꾸며 태그가 옮겨 붙음), `Grimoire.Magic.BasicAttack.Rhythm` · `.Combo` · `.Definition`(에셋 값).

## 마법서 `UGrimSpellbookComponent`

구현: `Source/Grimoire/Magic/GrimSpellbookComponent.h` 의 `UGrimSpellbookComponent`. `AGrimPlayerState` 의 하위 객체이자 플레이어 세이브 참여자(`IGrimSaveParticipant`, `Magic.Spellbook` — 배운 마법 · 숙련도 · 슬롯). `BeginPlay` 에서 `OnAbilityActorInfoReady` 를 구독한다(이미 초기화돼 있으면 바로 처리).

- **처음 한 번(서버)**: `Circle = StartingCircle`, `MaxMana = Mana = MaxManaByCircle[서클]`, 마나 회복 `UGrimGE_ManaRegen`(무한 · 1초 주기 `Mana += ManaRegenPerSecond`), 선택 어빌리티 `UGrimSpellSelectAbility` 를 `Input.Spell.Next` · `Input.Spell.Prev` 태그로 두 번, 개발 옵션(`ShouldGrantStartingSpells`)일 때만 `StartingSpells` 를 `LearnSpell`.
- **폰이 바뀔 때마다(서버)**: 완드가 없으면 스폰하고 `Owner = 폰`, 폰 스켈레탈 메시의 `WandSocketName`(본 · 소켓 모두)에 `SnapToTargetNotIncludingScale` 로 부착(완드 루트 = 소켓, 상대 변환 없음). 메시 · 소켓이 없으면 폰 루트. 부착은 완드의 움직임 복제로 클라이언트에 간다.
  - `KeepRelativeTransform` 을 쓰면 안 된다 — 스폰한 월드 좌표가 그대로 손 기준 오프셋이 되어 완드가 몸에서 떨어진다(M1 통합 때 실제로 난 버그).
- `LearnSpell(Spell)` — 서클 확인 → `GiveAbility(SourceObject = Spell)` → `KnownSpells` 에 추가(복제) → 숙련도 칸 · 첫 빈 단축 슬롯. 첫 마법이면 선택. 스킬북은 `UseSkillbook`([스킬북](#스킬북-·-배우기)).
- `Server_SelectSpell(i)` — 그리모어 화면에서 고르기. 숙련도 · 단축 슬롯은 [숙련도](#숙련도-q26) · [UI](#ui).
- `CycleSelection(±1)` · `SelectSpell(i)` — 선택 Spec 에만 `Input.Spell.Cast` 를 넣고 바뀐 Spec 을 `MarkAbilitySpecDirty`. `SelectedIndex` 복제, `OnSelectedSpellChanged`(서버 · 클라이언트) 로 HUD 갱신. **M2 갈래 K 부터 이 태그 · `Input.Spell.Next/Prev` 를 보내는 입력은 없다** — 시전은 슬롯 입력 태그([조작](#조작-q29)).
- `UGrimSpellSelectAbility` 는 ServerOnly — 입력은 클라이언트, 선택 변경은 서버, 결과는 복제.

## 숙련도 (Q26)

> 스펙: [마법 — 숙련도](../spec/magic#숙련도-q26-확정). **M2 갈래 G 에서 구현.** 코드 `Source/Grimoire/Magic/GrimProficiencyTypes.h` · `Source/Grimoire/Magic/GrimProficiencySettings.h`(`UGrimProficiencySettings` · `UGrimProgressionSettings` · `UGrimSpellbookSettings` 가 이 파일에 함께 있다) · `Source/Grimoire/Magic/GrimSpellbookComponent.h`.

**밸런스는 표 하나(CSV)와 설정 섹션으로만 바꾼다.** 코드에는 등급 수 · 수치를 적지 않는다.

### 데이터

| 무엇 | 형식 | 내용 |
|---|---|---|
| 등급표 `ProficiencyGrades.csv` | `Content/Grimoire/Data/` CSV → 런타임 DataTable(`FGrimProficiencyGradeRow`) | 행 이름 = 등급 글자(D · C · B · A · S), 열 `DisplayName`(입문 … 마스터) · `XPToReach`(누적, 배율 전) · `ManaCostMultiplier` · `CooldownMultiplier` · `ExtraEffectScale`. **행 순서가 등급 순서** — 등급을 늘리거나 줄여도 코드는 그대로. 반응 규칙표와 같은 이유로 CSV 가 정본(바이너리 없음 · 테스트가 같은 파일을 읽음). 에디터에서 다루고 싶으면 `DT_ProficiencyGrades` 로 임포트해 설정 `GradeTableAsset` 에 지정. 개발 중 다시 읽기: 콘솔 `Grim.Magic.ReloadProficiency` |
| `UGrimProficiencyProfile` | DataAsset(선택) | 마법 묶음별로 바꿀 때: `GradeTable`(비우면 공용 표) · `Curve`(`FGrimProficiencyCurve { XPScale, XPPerCast, XPPerMeaningfulHit }`). 지금 만든 에셋은 없다 — 서클별 기본 곡선으로 충분 |
| `UGrimSpellDefinition` 추가 필드 | | `bTracksProficiency`(기본 true — 기본 공격(R26)처럼 숙련도 없는 항목은 false: 경험 · 배율 없음, 그리모어에 「—」), `ProficiencyProfile`(비우면 서클별 기본 곡선), `ProficiencyExtraEffect { EffectTag, MaxValue }`(계약 포획 확률 같은 추가 효과 — 필드만, 생물은 M3) |
| `UGrimProficiencySettings` | `[/Script/Grimoire.GrimProficiencySettings]` | `GlobalXPRate`(1 — 콘솔 `Grim.Magic.XPRate` 로 서버에서 바꿀 수 있다), `RepeatTargetDecay`(0.5), `RepeatWindowSeconds`(30), `DefaultCurveByCircle[1..10]`, `GradeTableCSV` · `GradeTableAsset` |

M2 값(제안 — 밸런스 표에서 바꾼다):

```
Grade,DisplayName,XPToReach,ManaCostMultiplier,CooldownMultiplier,ExtraEffectScale
D,입문,0,1.00,1.00,0.0
C,익숙,100,0.95,0.95,0.25
B,숙달,300,0.90,0.90,0.5
A,능숙,700,0.85,0.85,0.75
S,마스터,1500,0.75,0.80,1.0
```

| 서클 | XPScale(문턱 배율) | XPPerCast | XPPerMeaningfulHit |
|---|---|---|---|
| 1 · 2 · 3 · 4 · 5 | 1.0 · 1.6 · 2.5 · 3.5 · 5 | 1 | 4 |
| 6 · 7 · 8 · 9 · 10 | 7 · 10 · 14 · 20 · 30 | 1 | 4 |

1서클 마법은 의미 있게 맞히는 시전 약 20번에 C, 60번에 B, 140번에 A, 300번에 S(반복 감쇠 전).

### 계산 · 적용

- 저장: `UGrimSpellbookComponent` 의 `FGrimSpellProficiencyArray`(FastArray `{ Spell, XP }`, **소유자에게만 복제**, 플레이어 세이브 대상). 등급은 저장하지 않고 XP 와 표로 **매번 계산**한다 → 표를 바꾸면 기존 세이브도 새 기준을 따른다. 배울 때 칸이 생긴다(XP 0).
- 순수 계산 `FGrimProficiencyMath`(액터 모름, 테스트가 직접 부름): `ReadGrades(표)` · `GetGradeIndex(XP, 등급들, XPScale)` · `GetMultipliers(등급들, i)` · `MakeView(XP, 등급들, XPScale)` → `FGrimProficiencyView`(등급 · 이름 · 지금/다음 문턱 · 막대 · 최고 여부 · 배율) · `ComputeXPGain(기본, 반복 수, 감쇠, 전역 배율)` · `ComputeSkillbookXP(뷰, 비율, 고정)`. 반복 기록 `FGrimRepeatTracker`(순수).
- **문턱 = `XPToReach × XPScale`**(높은 서클 마법일수록 더 든다). 쌓이는 양 = `기본 × RepeatTargetDecay^반복 수 × GlobalXPRate`. (설계 초안의 「얻는 경험 × XPScale」은 높은 서클을 오히려 빠르게 만들어서 문턱 쪽으로 옮겼다.)
- 경험 지급(서버만):
  - **시전 확정** — `UGrimSpellAbility::BeginAuthorityCast`(서버가 조준을 정한 순간)에서 `AwardCastXP(정의, 조준 대상)`. 누르는 마법(물줄기)은 시작할 때 한 번.
  - **의미 있는 명중** — `ApplySpellHit` 에서 `IsMeaningfulHit` 이면 `AwardHitXP(정의, 맞은 액터)`. 의미 있음 = 조준 종류 적 · 생물(`IGrimTargetable`), 플레이어가 아닌 ASC(협동 플레이어는 아님 — `bFriendlyFire` 면 예외), **이 마법 자극에 맞는 규칙이 있는 속성 사물**(반응 규칙표를 조회만 — 자극을 주기 **전에** 본다. 젖은 양초에 불씨처럼 반응이 없으면 아님).
  - 같은 (마법, 대상) 쌍은 `RepeatWindowSeconds` 안에서 이어 쓸수록 줄어든다(시전 대상 없음 = 「허공」도 한 대상으로 센다). 시전 경험과 명중 경험은 따로 센다(한 번 쏘아 맞히면 둘 다 온전히). 창이 지나면 다시 처음 값.
- 마나: 비용 = `ManaCost × (1 − 완드 ManaEfficiency) × ManaCostMultiplier × 생존 ManaCostScale`. 누르는 마법의 초당 마나에도 곱한다. 쿨타임 = `Cooldown × CooldownMultiplier`(숙련도만 — Q166). **시전 시간** = `CastWindup`(정의) — `CastWindup` 이 `TiredCastTimeMinSeconds`(0.25초, 생존 설정 — 「시전 시간이 있는 마법」의 기준 하나) 이상일 때만 `× 지침 TiredCastTimeScale ÷ (완드 CastSpeed × 어트리뷰트 CastSpeedScale)`, 아래면 즉발로 그대로(`UGrimSpellAbility::GetCastTime` · `GetCasterCastSpeed`, `GrimMagicMath::CalcCastTime`). 서버 발사 대기와 시전자 가짜 볼트가 같은 값을 쓴다. 완드 끝 섬광 큐는 아직 정의의 `CastWindup` 을 읽는다(즉발에는 차이 없음 — 시전 시간이 있는 마법을 만들 때 고친다). 2026-11-30 전에는 완드 · 생존 `CastSpeed…` 가 쿨다운을 나눴다. `UGrimSpellAbility::GetEffectiveManaCost(정의, 완드, 배율)` · `GetEffectiveCooldown(정의, 배율)` · `GetCasterMultipliers(정의, ASC)`(숙련도 × 생존 마나 × 격 차이) — `CheckCost` · `ApplyCost` · `ApplyCooldown` · `StreamTick` 의 비용 자리에서만 곱한다(전달 방식 코드는 그대로). 클라이언트 예측도 복제된 XP 로 같은 값을 쓴다.
- 생존 쪽 연결(이름으로 — 없으면 1 · 무시, `[/Script/Grimoire.GrimSpellbookSettings]`): 어트리뷰트 `ManaCostScale`(더위) · `CastSpeedScale`(추위 「시전 느려짐」 · 성장 트리 「빠른 손 · 영창 다루기(5서클 노드 — Q288)」 — 시전 시간에만, Q166. 피곤함은 이 배율을 쓰지 않고 지침 시전 시간 배율로 따로 건다), 시전 차단 태그 `CastBlockingTags` = `Status.Sleeping` · `Status.Downed` · `State.BuildMode`(마법 · 주먹질 모두), 마법만 막는 `MagicBlockingTags` = `Status.Exhausted`(탈진 — Q116, 기본 공격 입력은 주먹질이 대신 나간다)(`CanActivateAbility`). 감기(`Status.Sick.Cold`)의 「가끔 끊김」은 통합 뒤.
- 추가 효과: `GetProficiencyExtraEffect(정의)` = `ProficiencyExtraEffect.MaxValue × ExtraEffectScale`.
- 등급이 오르면 `OnProficiencyGradeUp(마법서, 정의, 등급 번호)` — 서버는 계산 직후, 소유 클라이언트는 FastArray 복제 콜백(처음 받은 값은 기준으로만 삼고 알리지 않는다). HUD 가 알림을 띄운다. 등급은 내려가지 않는다(XP 는 줄지 않는다).

### 테스트

`Grimoire.Magic.Proficiency.Grade`(경계값 · XPScale · 막대) · `.Multipliers`(어빌리티 비용 식까지) · `.RepeatDecay`(감쇠 · 창) · `.TableEdit`(CSV 를 읽고 행을 고치거나 등급을 더하면 결과가 따라 바뀜, 실제 `ProficiencyGrades.csv`) · `.SkillbookXP` · `.CircleUp`(승급 조건) · `.Spellbook`(PlayerState 를 띄워 배움 · 경험 · 반복 감쇠 · 스킬북 세 경우 · 슬롯 · 강제 승급 — 최대 마나 그대로).

### 콘솔 (개발 빌드, 끝의 [지연초]는 헤드리스용)

`Grim.Magic.Proficiency [지연초]`(로컬 플레이어의 서클 · 마나 · 마법별 등급/XP/배율 · 다음 서클 조건) · `Grim.Magic.AddXP <마법 이름 일부> <양> [지연초]`(클라이언트면 서버 RPC) · `Grim.Magic.XPRate [배율]` · `Grim.Magic.ReloadProficiency`.

## 마법 어트리뷰트 `UGrimMagicAttributeSet`

`Source/Grimoire/Magic/GrimMagicAttributeSet.h`. `Mana` · `MaxMana` · `Circle`(복제). `Mana` 는 현재값 · 기본값 모두 `[0, MaxMana]` 로 자르고, `MaxMana` 가 줄면 `Mana` 도 줄인다. `CastSpeed` · `SpellPower` · 속성별 위력 어트리뷰트는 아직 없다 — 완드 보정은 완드 액터 값을 직접 읽는다.

## 완드 `AGrimWand`

- 구현: `Source/Grimoire/Magic/GrimWand.h` 의 `AGrimWand`. 장비 액터(복제 · 움직임 복제). M1 모양은 엔진 기본 실린더(가늘게, 길이 35cm).
- 컴포넌트: `Root`(Scene, 변환 없음 — 소켓에 그대로 붙는다) → `Grip`(손 안에서 쥐는 자세, +X = 완드 끝) → `Mesh`(회전 · 비균일 스케일은 여기만) · `Muzzle`(Grip 아래 +X 27.5cm). 루트나 Muzzle 의 부모에 스케일을 걸지 않는다 — 자식이 찌그러진다.
- `Grip` 기본값은 마네킹 `hand_r` 축을 재서 정했다: 손가락 −X, 손바닥 +Y, 엄지 쪽 +Z → 위치 (−9, 3.5, 0), 회전 Pitch 90(완드가 주먹에서 엄지 쪽으로 나옴). 캐릭터 뼈대 · 완드 모양이 바뀌면 블루프린트 자식에서 `Grip` 변환을 고친다. 콘솔 `Grim.Magic.DumpWands [지연초]` 가 부착 부모 · 손에서 떨어진 거리 · 손 공간 축을 찍는다.
- 보정은 클래스 기본값: `ElementPower`(`TMap<Element, 배율>`, 없으면 1) · `ManaEfficiency`(0~1) · `CastSpeed`(시전 시간이 있는 마법의 시전 시간을 나눈다 — 즉발 · 쿨다운엔 걸리지 않는다, Q166). 완드 종류는 블루프린트 자식으로 만든다.
- **쥔 완드 = 장비 완드 칸(Q71 답 2026-11-07)**: 「보이지 않는 기본 완드로 시전」은 없앴다. 완드 칸(`UGrimEquipmentComponent`, [건축 · 장비 — 내구도](./building#내구도-·-수리-·-인챈트-r18-·-r19))이 비면 `Status.WandMissing`, 부러지면 `Status.WandBroken`(복제 루스 태그) — `UGrimSpellAbility::GetWand` 가 둘 다 「완드 없음」으로 보고, 기본 공격 입력은 주먹질이 된다. 마법서가 붙인 완드 액터는 그대로 두고, 두 태그가 바뀔 때마다 서버가 손에서 숨긴다/보인다(`RefreshWandVisibility`, `bHidden` 복제, 로그 `[Server] … 손의 완드 숨김(주먹질)` · `보임`).
  - **기본 완드 `Wand_Basic`**: 실제 아이템(`Items.csv` 「기본 완드」, `Equipment.csv` 완드 칸 · 내구도 200 · 시전마다 1 · 수리 재료 나무 — 다른 장비와 같은 M4 규칙: 수리마다 최대 −10%, 하한 50%, 부러지면 칸에 남고 「수리」로 되살림). 처음 들어온 플레이어는 이것을 입고 시작한다(`UGrimBaseSettings::StartingEquipment` — 튜토리얼 첫 단계 전부터 쥐고 있어 흐름이 그대로다). 마법탑 스승 서고지기가 **늘** 판다(상점 창 — 10 솔, `GrimShopSettings` `Prices`. 2026-12-01 전엔 마렌의 `Buy:Wand_Basic`).
  - 완드 액터 하나가 모든 완드 아이템의 모양 · 보정을 맡는다 — 아이템마다 다른 액터 · 보정(참나무 완드 등)은 아직 없다.
- 계획(미구현): `UGrimWandDefinition`(아이템 정의의 하위) · 등급, 장착 시 `GE_WandBonus` 로 어트리뷰트에 싣기, 완드 아이템 → 완드 액터 클래스.

## 마법 실패 알림 (Q64)

> 사용자 결정(2026-11-07, Q64 답): 마법이 걸리지 않으면 **왜 안 되는지** 플레이어에게 알린다. 호그와트 레거시처럼 마법 실패 연출을 넣을 자리를 둔다.

구현: `Source/Grimoire/Magic/GrimCastFailure.h` 의 `GrimCastFailure`(분류 · 판정 · 알림) · `UGrimCastFailureSettings` · 큐 처리기 `UGrimCueNotify_Fizzle`, 고리는 `UGrimAbilitySystemComponent`(`Source/Grimoire/Core/GrimAbilitySystemComponent.h`), 글은 `UGrimHUDWidget` 위쪽 알림 한 줄(색 `UGrimUISettings::CastFailColor`).

- **까닭 `EGrimCastFailReason`** — 순수 분류 `GrimCastFailure::Classify(FGrimCastFailInputs)`, 이 순서로 처음 걸린 것:

| 까닭 | 언제 | HUD 글(값) |
|---|---|---|
| `Exhausted` | 탈진(`MagicBlockingTags` — Q116): 「너무 지쳐 마법을 쓸 수 없다 — 잠을 자야 풀린다」. 기본 공격은 주먹질이 나가므로 알리지 않음 | 피식 |
| (알리지 않음) | 잠 · 쓰러짐 · 건축 모드(`CastBlockingTags`), 기본 공격의 완드 없음 · 탈진(주먹질이 대신 나감), 기본 공격 연타 간격 | — |
| `NoWand` · `WandBroken` | 완드 칸 빔(Q71) · 부러짐(Q22) | 「완드가 없다 — 주먹만 나간다. 마법탑에서 기본 완드를 살 수 있다」 · 「완드가 부러졌다 — 「수리」로 고치거나 …」 |
| `CircleTooLow` | 서클 < 정의의 서클 | 「n서클 마법이다 — 아직 다룰 수 없다」 |
| `Cooldown` | 쿨다운 태그 | 「아직 다시 쓸 수 없다 — n초」(남은 초 올림) |
| `NotEnoughMana` | `CheckCost` 실패 | 「마나가 모자라다 (필요 n)」 |
| `RepairLocked` · `BaseRepairLocked` | 수리 해금 전(Q121) — 작업대 「수리」 탭 · 조각 수리 / 거점 핵 「전체 수리」([건축 — 수리](./building#내구도-·-수리-·-인챈트-r18-·-r19)). 마법이 아니라 연출 없이 글만 | 「수리는 「레스티투오」를 배워야 할 수 있다 — 그전엔 마법탑 스승에게 솔을 내고 맡긴다」 · 「거점 전체 수리는 「레스티투오 막시마」를 배워야 열린다」 |
| `TameNoRoom` · `TameCircleTooLow` · `TameRefused` | 파크툼이 맞았는데 계약이 안 걸림([생물 — 새로 길들일 때](./creatures#새로-길들일-때-ugrimtamingsubsystem-trytame)) | 「데리고 다님 · 보관함 · 생물 상자가 모두 가득 — 계약이 걸리지 않는다」 등 |

- **서버 판정 → 소유 클라이언트 알림**:
  1. 발동 실패는 GAS 가 그 기기의 `NotifyAbilityFailed` 를 부른다 — `UGrimAbilitySystemComponent` 가 받아 `GrimCastFailure::HandleAbilityFailed`(마법 어빌리티만 — 주먹질 · 선택 어빌리티는 아님).
  2. **소유 클라이언트**(예측 발동이 자기 쪽에서 막힘): 복제된 값으로 같은 `Judge` 를 돌려 알릴 까닭이 있을 때만(연타 간격 같은 None 은 거름) `Server_ReportCastFailed(Spec 핸들)`(Unreliable, `ClientReportIntervalSeconds` 0.2초에 한 번). 글은 띄우지 않는다.
  3. **서버**: 그 Spec 이 이 ASC 것인지 보고 `GrimCastFailure::Judge`(서버 값 — 완드 태그 · 서클 · `CheckCooldown` · `CheckCost`)로 까닭을 정한다. 서버 자신이 막은 경우(예측이 서버에서 거절 · 리슨 호스트 · 계약)는 바로 여기.
  4. `GrimCastFailure::Report`: 같은 까닭은 `NoticeIntervalSeconds`(0.75초) 안에 한 번 → `Client_CastFailed(까닭, 값)`(Reliable, 소유 클라이언트) → `OnCastFailedNotice` → HUD 글. 그리고 `GameplayCue.Magic.Fizzle` 을 Execute(모두 — 다른 플레이어도 피식 꺼지는 것을 본다).
  - 로그: 서버 `[Server] 마법 실패 <PlayerState> <까닭> 값=n`, 받은 쪽 `[Client|Server] 마법 실패 알림 <까닭>: <글>`, 연출 `[…] 마법 실패 연출 <폰> <까닭> at <곳> 이펙트=0|1 몽타주=0|1`.
- **실패 연출 자리**(임시): 큐 처리기가 작은 회색 파티클(`FizzleFX` — 엔진 기본 템플릿 `DirectionalBurstLightweight`, 크기 0.35 · 0.5초)을 완드 끝(완드가 없으면 손 앞 · 계약이면 생물 자리)에 띄우고, 몸짓 몽타주 `FizzleMontage`(지금 비어 있음 — 애니메이션 에셋이 생기면 ini 에 넣는다. 슬롯은 몽타주가 정하고 `ABP_GrimPlayer` 에 그 슬롯이 있어야 보인다)를 재생한다. 진짜 「피식」 이펙트는 이펙트 갈래가 `FizzleFX` 만 바꾸면 된다.
- 가방에서 마법 스킬북을 읽다 서클이 모자라면 [봉인된 책](#봉인된-책-q122)으로 기록한다(가방 알림 `EGrimItemNotice::Sealed`). 이미 봉인된 책 · 노말 스킬(쿠스토디아 · 레스티투오 막시마)은 예전처럼 `EGrimItemNotice::CircleTooLow`(「<책> — n서클이 되어야 읽을 수 있다」, 서버 `ReadSkillbook` → `Client_Notice`). 마법 스킬북은 HUD 의 배움 결과 알림도 함께 뜬다.
- 서클 승급 자격 · 장비 착용 등급(Q122)도 같은 길로 알린다(연출 없음): `PromotionGrade` · `PromotionCurrentCircle` · `PromotionAtMax` · `EquipTierTooLow` — [서클](#서클).
- 설정 `[/Script/Grimoire.GrimCastFailureSettings]`: `NoticeIntervalSeconds` 0.75 · `ClientReportIntervalSeconds` 0.2 · `FizzleMontage`(비움) · `FizzleMontagePlayRate` 1 · `FizzleFX` · `FizzleFXScale` 0.35 · `FizzleColor` 회색 · `FizzleFXSeconds` 0.5 · `bFizzleOnCooldown` True.
- 테스트 `Grimoire.Magic.CastFailure.Classify`(순서 · 글 · 연출 · ini) · `.BasicWand`(기본 완드 표 · 시작 장비 · 닳기 → 부러짐 · 빈 칸 태그 · 판정 NoWand · 주먹질 · 알림 한 번 · 세이브 v1/v2). 2인 `Scripts/Magic/net_check_castfail.ps1`(호스트 · 클라이언트가 기본 완드로 시작 → 쿨타임 · 마나 부족 · 2서클 스킬북 · 완드 벗기(주먹질) → 다시 입기, `NETCHECK_RESULT fail=0`), 화면 `Scripts/QA/shoot_qa.ps1 -Set Fizzle`.

## 스킬북 · 배우기

> 스펙: [마법 — 스킬북으로 배우기](../spec/magic#스킬북으로-배우기-r05). **M2 갈래 G.**

- 스킬북은 「아이템을 사용」해서 배운다. **사용 로직은 아이템과 무관한 함수 하나** — `UGrimSpellbookComponent::UseSkillbook(정의)`(서버). 부르는 곳:
  - **가방**: 스킬북 아이템(`Content/Grimoire/Data/Items.csv` 의 `Skillbook_<마법 ID>`, `Kind = Skillbook`, `TeachesSpell = 마법 ID`)을 쓰면 `UGrimInventoryComponent::ReadSkillbook`(`Source/Grimoire/Items/GrimInventoryComponent.h`) → `UseSkillbook`, `Learned` · `ProficiencyGained` 면 한 권 줄어든다. `TeachesSpell = Skill:<ID>` 는 마법이 아닌 노말 스킬(쿠스토디아 = `Skill:CreatureStorage` — [생물](./creatures)).
  - **튜토리얼 · 퀘스트**: 스킬북 지급은 가방에 `Skillbook_<ID>` 를 넣는다(`UGrimQuestSubsystem`, 아이템 표에 없으면 아래 월드 책을 놓는다). 퀘스트 보상 마법(`RewardSpell`)은 `UseSkillbook` 을 바로 부른다.
  - **월드 책** `AGrimSkillbook`(아래) — 콘솔 · 표에 없는 책.
  - 모르는 마법 → 서클 확인 → `LearnSpell`(`GiveAbility(SourceObject = 정의)` → `KnownSpells` 복제 → 숙련도 칸 · 빈 단축 슬롯) → `Learned`.
  - 이미 아는 마법 → 숙련도 경험 `ComputeSkillbookXP` = (다음 문턱 − 지금 문턱) × `SkillbookXPFractionOfGrade`(0.4) + `SkillbookFlatXP`(0) → `ProficiencyGained`.
  - 이미 S → `AlreadyMastered`(쓸 수 없다, 책이 남는다). 숙련도 없는 항목(기본 공격) → `AlreadyKnown`. 서클 모자람 → `CircleTooLow`, 주운 책(가방 · 월드 · 퀘스트 보상)이면 [봉인된 책](#봉인된-책-q122) `Sealed`(책 소모).
  - 결과는 `OnLearnResult(마법서, 정의, EGrimLearnResult)` — 서버 · 소유 클라이언트(`Client_LearnResult`). HUD 알림.
  - 미리 보기 `PreviewSkillbook(정의)`(HUD 안내 · 테스트).
- 월드 액터 `AGrimSkillbook`(`Source/Grimoire/Magic/GrimSkillbook.h` — 가방이 생기기 전의 「아이템」 자리, 지금은 콘솔 · 대체용): 엔진 기본 상자(책 크기 22 × 30 × 5cm, 바닥 1m 위) + 속성색 표지(`BasicShapeMaterial` `Color` = 정의의 `Color`), 초당 30° 돈다. 책 메시는 충돌 없음, 집기 구는 오브젝트 종류 `Destructible` · 폰 겹침만(마법 판정 · 조준에 걸리지 않는다). 겹친 채 스폰돼도 `BeginPlay` 에서 겹친 폰을 바로 집는다. `TeachesSpell`(복제) · `PickupRadius`(90cm, 폰 겹침 구) · `ReadRadius`(250cm — 콘솔 · HUD 안내 거리) · `ServerReadSlack`(150cm).
  - **집기 = 사용**: 폰이 겹침 구에 들어오면(서버) `PickUpSkillbook(책, 폰)` → 거리 확인 → `UseSkillbook(봉인 허용)` → `Learned` · `ProficiencyGained` · `Sealed` 면 책이 사라진다(`ConsumeBook` = `Destroy`, 복제). 못 쓰면 남고 알림만.
  - 「모든 상호작용은 마법」(R16)의 직접 상호작용 예외(침대와 같이, 제안). 상호작용 키는 쓰지 않는다(겹침).
- 필사는 없다(Q5 미채택). 스킬북은 탑 · 던전 · 유적 · 전리품으로만 얻는다.
- 시험용 스킬북 마법 `DA_Spell_Fireball`「화염구」(표시 이름 이그니스): 2서클 · 불 · Bolt 5000cm/s · 반지름 25 · 유도 40°/s · 마나 25 · 쿨 2초 · Windup 0.15 · 피해 30 · 자극 2.0 · 30m. 불씨를 수치만 키웠다(`Scripts/Magic/make_spells.py`, `GRIM_SPELLS=DA_Spell_Fireball` 로 그것만 다시 만든다). 시작 마법에는 없다. VisualSet 은 비어 있어 연출 쪽이 속성(불)으로 `VS_Ember` 를 고른다.
- 콘솔: `Grim.Magic.SpawnSkillbook <마법 이름 일부> [앞cm] [지연초]`(서버 — 플레이어마다 앞에 책) · `Grim.Magic.ReadSkillbook [지연초]`(로컬 플레이어가 `ReadRadius` 안의 가장 가까운 책을 집는다 — 클라이언트면 `Server_PickUpSkillbook`).

### 쿠라 — 아군 치료 (Q296)

> 사용자 답(2026-12-02): 「제안대로. 써클이 올라갈수록 좋은 쿠라가 있을 수 있게 해줘.」 — 신성 3서클 「쿠라」(대상 하나 · HP 조금 + 질병 모두 나음), 독 · 저주는 4서클 정화(푸르가) 따로. 사다리는 [스킬북 목록 — 신성](../spec/skillbooks#신성-—-상투스-10).

- **이름 · 식별자**: 마법 ID 는 뜻으로 `Cure`(에셋 `DA_Spell_Cure` · 책 `Skillbook_Cure` · 태그 `Spell.Cure` — 이름이 바뀌어도 그대로), 화면 이름 「쿠라」는 **ini 한 줄** `[/Script/Grimoire.GrimMagicSettings] SpellDisplayNames=(("Cure", "쿠라"))` 이 정한다(`UGrimSpellDefinition::GetDisplayName` — 마법서 · HUD · 그리모어가 이것을 쓴다, 스킬북 아이템 이름 「스킬북: 쿠라」도 따라온다 `FGrimItemDefinition::GetDisplayName`). 이름은 **「쿠라」 그대로**([Q366](../spec/decisions#q366) 2026-12-02 사용자 「Q366 쿠라 ㄱㄱ」 — 이름 규칙 R31 의 예외, 영어판을 낼 때 영어 표기는 다시 본다). 바꾸게 되면 그 줄만 바꾼다(주문 CURA · 스킬북 목록 표는 문서라 함께 고친다).
- **정의** `DA_Spell_Cure`(`Scripts/Magic/make_spells.py` — `GRIM_SPELLS=DA_Spell_Cure` 로 그것만): 3서클 · `Element.Light.Holy`(새 네이티브 태그 — `Core/GrimGameplayTags`) · `Delivery = Ally` · 사거리 15m · 반지름 60 · 마나 25 · 쿨 6초 · Windup 0.1(즉발) · 피해 0 · `AllyHeal` 15 · `AllyEffects` = 질병 낫기 + 출혈 멎음. 연출은 이미 있는 빛 묶음 `VS_Light`(비어 있을 때만 스크립트가 넣는다 — 새 이펙트 없음). 태그 `Spell.Cure` · `Cooldown.Spell.Cure`.
- **대상**(`UGrimSpellAbility::FindAllyTarget`, 서버): 아군 = 다른 플레이어 · **길들인 생물**(누구의 것이든 — 협동, 죽지 않은) · **젬냥**. 잡힌 대상이 아군이면 그것 → 아니면 시선(클라이언트 조준 — 서버가 검사한 것)을 따라 사거리만큼 폰 스윕(반지름 ≥ 60)해 처음 닿는 아군 → 없으면 **나**. 생물 · 젬냥에겐 HP 만 찬다(질병 · 출혈이 없다). 멀티플렉스가 길들인 생물을 포함하니 쿠라도 맞췄다(main 권고 2026-12-02).
- **효과**(`ApplyAllyEffects`, 서버): HP +`AllyHeal` × 서클 위력 배율(`GetCirclePowerMultiplier` — 서클이 높을수록 조금 더), 생존 틱 GE(`UGrimSurvivalTickEffect` 의 `Survival.Health`)로 — 최대치로 자른다. 쓰러진 대상(`Status.Downed`)은 HP 를 채우지 않는다(일으키기는 사나 · 동료). 그다음 `AllyEffects` 를 차례로 건다. 대상 자리에 `GameplayCue.Spell.Impact`. 로그 「[Server] DA_Spell_Cure 아군 → <대상> HP a → b」.
- **얻기**: `Items.csv` `Skillbook_Cure`(3서클이 되어야 읽는다), 스킬북 목록 출처 `Boss` — 유적 수호자 상자(`Chests.csv` `OldRuin_Guardian`)가 사람마다 첫 승리에 한 번 준다(Q422 · Q424, [유적 수호자](./ruin-guardian)). 12-06 까지는 서고지기가 300 솔에 팔았다. 푸르가는 3 → 4서클로 옮겼다(목록만 — 아직 없음).
- 5서클 쿠라 멀티플렉스 · 7서클 쿠라 막시마는 목록에만 있다(그 서클 · 전달 방식 `Aura` 가 열릴 때).
- 확인: `Grimoire.Magic.Cure`(효과 · 쓰러진 대상 · 상점 목록 · 에셋 값), 2인 `Scripts\Survival\net_check_bleeding.ps1`(호스트가 클라이언트에게 — 콘솔 `Grim.Magic.Cast Cure OtherPlayer`), [QA-MAG](../qa/magic).

### 라피스 · 풀멘 · 마쿨라 (M6 갈래 C) {#lane-c-spells}

> 기획: [스킬북 — 오픈 베타 17권](../spec/skillbooks#openbeta-books), 작업: [M6 갈래 C](./m6-plan#lane-c). 수치는 제안값(스크립트 `Scripts/Magic/make_spells.py` 가 정본 — `GRIM_SPELLS=DA_Spell_Lapis,DA_Spell_Fulmen,DA_Spell_Macula`).

| 에셋 | 마법 | 속성 · 서클 | 전달 | 마나 | 쿨 | Windup | 피해 | 그 밖 |
|---|---|---|---|---|---|---|---|---|
| `DA_Spell_Lapis` | 라피스 — 돌덩이 | 땅 · 1 | **Lob** 1800cm/s, 반지름 20, 25m | 10 | 1.0s | 0.1s | 14 | 땅 자극 1.0 — 불붙은 것은 흙으로 덮여 꺼지고(`Earth_Smother`), 깨지는 것(금 간 항아리 `Material.Fragile`)은 부서진다(`Fragile_BreakStone`) |
| `DA_Spell_Fulmen` | 풀멘 — 번개 | 빛 · 3 | **Beam** 반지름 20, 25m, 첫 대상에서 멈춤(`BeamMaxTargets` 1) | 30 | 2.5s | 0.15s | 32 | 젖은 대상: 피해 ×1.5 + 0.5초 감전, 둘레 5m 의 젖은 대상 둘까지 튐(튄 피해 ×0.5) |
| `DA_Spell_Macula` | 마쿨라 — 저주 | 어둠 · 3 | Bolt 5000cm/s, 반지름 20, 유도 40°/s, 25m | 25 | 3.0s | 0.15s | 12(이그니스 30 의 반 아래) | 10초 저주 — 받는 피해 ×1.15 |

- **속성 태그**: 세 주문은 계열 태그 `Element.Earth` · `Element.Light` · `Element.Dark` 를 쓴다(스킬북 목록의 하위 이름 `Earth.Stone` · `Light.Radiance` · `Dark.Hex` 가 아님). 상성 찾기(`UGrimMagicSettings::FindAffinity`)가 정확히 같은 태그만 보고 하위 태그는 아직 등록되지 않았기 때문이다 — 10속성을 코드에 넣을 때 함께 옮긴다. 반응 규칙 · 연출 묶음 찾기는 부모 태그로 내려가므로 지금도 맞는다. 스킬북 목록의 각인(시길)은 하위 이름 그대로.
- **포물선(Lob)** — `UGrimSpellAbility::ComputeLaunch` 가 발사 방향을 `GrimSpellDelivery::ComputeLobDirection`(조준점을 지나는 낮은 호 — 닿지 않으면 그 쪽 45°, `SolveLaunchDirection` 과 같은 식)으로 바꾼다. 투사체(`AGrimSpellProjectile`)는 Lob 이면 중력 ×1, 속력 상한 없음, 수명 = 사거리 ÷ 속력 × `LobLifeSpanScale`(ini, 3 — 땅 · 벽에 막혀 끝나는 것이 보통이라 안전장치). 땅 · 벽(`WorldStatic` · `WorldDynamic`)에 막히면 거기서 터진다. 연출은 이미 있는 땅 묶음 `VS_Earth`.
- **번개(Beam) 한 대상** — `DeliverBeam` 은 맞은 것 가운데 ASC 가 있는 것을 세어 `BeamMaxTargets` 에서 멈춘다(사물은 세지 않고 자극만 주며 지나간다). 아무것도 막지 않았으면 끝점에 Impact 큐 한 번(빛줄기가 허공까지 그어지게).
- **감전** — `ApplySpellHitScaled`(서버): 자극을 주기 **전에** 대상의 `State.Wet` 을 본다(`IsWetShockTarget`). 젖었으면 피해 Spec 사본의 `SetByCaller.Magic.Damage` 를 `WetShockDamageScale` 배(`ScaleDamageSpec`), 그 뒤 `UGrimGE_Shock`(`WetShockSeconds` 초 — `Status.Shocked` + `Status.Stunned`(시전 · 주먹질 막음, `CastBlockingTags`) + 걸음 배율 ×0). 생물 · 사냥꾼은 생존 컴포넌트가 없어 걸음 배율을 안 읽으므로, 서버가 그 캐릭터(플레이어가 아닌 `ACharacter`)의 이동을 같은 시간 멈췄다가 되돌린다(죽은 생물은 안 되돌림). 사냥꾼은 태그를 보고 예고를 끊고 새 시전을 안 한다(대장은 풀린 뒤 6 초 면역 — [사냥꾼 — 감전 · 기절](./hunters#cast)). 생물은 공격이 끊기지 않는다. 튐: 맞은 대상의 조준점 둘레 `WetChainRadius` 안의 폰 · 물리체 가운데 ASC 가 있고 젖은 것을 가까운 순으로 `WetChainMaxTargets` 까지(`GrimSpellDelivery::PickWetChainTargets`) — 앞 대상에서 그 대상까지 Impact 큐(빛줄기)를 긋고 피해 배율 × `WetChainDamageScale` 로 다시 맞힌다(튄 대상은 다시 안 튄다). 협동: 플레이어가 쏜 번개는 다른 플레이어에게 튀지 않는다(`bFriendlyFire` 가 꺼져 있을 때). 젖음은 감전한다고 지우지 않는다.
- **저주** — `UGrimGE_Curse`(`Source/Grimoire/Magic/GrimMagicEffects.h`): 지속 `SetByCaller.Magic.Duration` 초, 대상에 `Status.Cursed`. 같은 대상에 다시 걸면 하나로 묶여 시간만 처음부터(겹쳐 세지 않는다 — 감전도 같다). 피해 뒤에 걸므로 거는 한 방은 늘어난 피해를 받지 않는다. 걸린 동안 `GameplayCue.Magic.Curse` — 처리기 `UGrimCueNotify_Curse`(MagicFX, 에셋 `GC_Magic_Curse`)가 대상 발치에 `CurseMarkFX`(`NS_Curse_Mark` — 보랏빛 가닥 · 티끌 · 옅은 고리, 몸 크기에 맞춰 0.6 ~ 3배)를 붙이고, 풀리면 끈다. 색 `CurseMarkColor`(보라)는 **빨강을 쓰지 않는다** — 적 공격 경고(빨강)와 헷갈리지 않게.
- 스킬북 목록의 마쿨라 효과 칸에 있는 「회복 −50 %」는 아직 없다(후속).
- **얻기**: 라피스 = 서고지기 60 솔(넷째 책), 풀멘 = 3서클 승급 시험 보상(`Quests.csv` `Trial_Circle3` 의 `RewardSpell`), 마쿨라 = 사냥꾼 전리품(`HunterLoot.csv` — 책 아이템이 생겨 이제 떨어진다). 책 아이템 `Skillbook_Lapis` · `Skillbook_Fulmen` · `Skillbook_Macula`(`Items.csv`).
- 확인: `Grimoire.Magic.Curse` · `.WetShock` · `.Delivery.Lob`(벽에 막힘 — 실제 투사체를 월드에서 날린다) · `.Lapis.Stimulus`(규칙표 그대로) · `.SkillbookSpells`(에셋 값 · 책 아이템) · `.SkillbookSources`(12권의 얻는 길) · `Grimoire.Factions.LibraryBooks` · `Grimoire.MagicFX.Beam.DrawTime`, 2인 `Scripts/Integration/net_check_delivery.ps1`, [QA-MAG](../qa/magic).

## 서클

> 스펙: [마법 — 서클 제도](../spec/magic#서클-제도-r06) · [성장 — 세 축의 역할(Q122)](../spec/progression#세-축의-역할-q122). M2 갈래 G(1→3서클), Q122(2026-11-07 — 서클 표 · 숙련도 자격 · 서클 보상).

- 서클은 `UGrimMagicAttributeSet::Circle`(복제). `Circle.N` 태그는 아직 쓰지 않는다(정의의 `Circle` 과 어트리뷰트를 바로 비교).
- **서클 표** `Content/Grimoire/Data/Circles.csv`(행 = 서클 1~10, 구조체 `FGrimCircleRow` — `Source/Grimoire/Magic/GrimCircleTypes.h`). 서클이 주는 것과 그 서클로 오르는 자격이 **모두 이 표**에 있다 — 코드에는 수치가 없다. 읽기 `UGrimProgressionSettings::GetCircleTable()`(에셋 `CircleTableAsset` → CSV `CircleTableCSV`, 한 번 읽어 둔다, 콘솔 `Grim.Magic.ReloadCircles`), 순수 계산 `FGrimCircleMath`.

| 칸 | 뜻(값은 스펙 제안 그대로) | 쓰는 곳 |
|---|---|---|
| `GapPowerPerCircle` · `GapPowerCap` | 격 차이 위력 — (내 서클 − 마법 서클) × 0.03, 상한 0.15. 내 서클의 줄을 쓴다 | `UGrimSpellAbility::MakeDamageSpec` 이 `SetByCaller.Magic.Damage` 에 곱한다(서버) — **연결** |
| `GapManaPerCircle` · `GapManaCap` | 격 차이 마나 효율 — 같은 차이로 마나 × (1 − 0.03 × 차이), 상한 −0.15. 숙련도 배율과 곱 | `UGrimSpellAbility::GetCasterMultipliers` 의 `ManaCost` — Cost GE · `CheckCost` · 그리모어 표시가 같이 쓴다 — **연결** |
| `MaxEnchantTier` | 각인대 인챈트 후보 최고 단계(1~3 Ⅰ · 4~6 Ⅱ · 7+ Ⅲ) | 조회 `FGrimCircleMath::GetMaxEnchantTier` 만 — **미연결**(각인대 · 인챈트 코드 없음, M5) |
| `SlotSets` | 열린 단축 슬롯 세트(1 · 2 · 3 · 4 …, 마법서 설정 `SpellSlotSets` 4 를 넘지 않음) | `UGrimSpellbookComponent::GetUnlockedSlotSets` — 자동 슬롯 · `AssignSlot` · `SetActiveSlotSet` · 세트 돌리기 · HUD · 그리모어(잠긴 세트 흐림) — **연결** |
| `MaxSustainedSpells` | 동시에 유지하는 마법(장벽 · 장판 · 몸 둘레) 수 | 조회 `GetMaxSustainedSpells` 만 — **미연결**(유지 마법이 아직 없다) |
| `EquipTier` | 입을 수 있는 장비 재료 등급 | `UGrimEquipmentComponent::EquipFromBag` 이 `Equipment.csv` 의 `Tier` 와 비교(`FGrimCircleMath::CanWearTier`), 막히면 실패 알림 `EquipTierTooLow` — **연결**(지금 장비는 모두 1등급이라 막히는 일 없음) |
| `Unlocks` · `UnlockText` | 새로 열리는 곳 · 것의 ID(`Access.Dungeon` 등, `|` 로 여럿 — 한 번 열리면 위 서클도 열림)와 화면 글 | 조회 `FGrimCircleMath::IsUnlocked` · `GetUnlockCircle` 만 — **미연결**(분탑 서고 · 던전 · 성소 출입 시스템 없음). 파크툼 막시마(`Pactum.Maxima`)도 ID 만 |
| `PromotionGrades` · `PromotionCurrentCircleSpells` · `PromotionTask` | 그 서클로 오르는 숙련도 자격(`B:3|A:1`) · 그중 지금 서클 마법 수(1) · 시험 과제 글 | 아래 「승급」 — **연결** |

- 생물 몫(계약 종 서클 ≤ 내 서클 — Q118, 데리고 다님 · 보관함 칸 — Q60 · Q61)은 **이미 생물 설정이 정본**이라 서클 표에 두지 않는다(`UGrimTamingSettings` · `UGrimCreatureStorageSettings` 의 `PartyLimitByCircle` · `StorageCapacityByCircle` — [생물](./creatures)). 성장 트리 큰 노드 · 셋째 줄의 서클 조건도 `SkillTreeNodes.csv` 의 `RequiredCircle` 이 정본이다. 그리모어 「서클」 탭은 그 값을 읽어 함께 보여 준다.
- 격 차이는 내 서클이 마법 서클보다 **높을 때만** 붙는다(낮으면 0). 피해 Spec 은 서버가 만들고(`MakeDamageSpec` — 기본 공격도 같은 길), 마나는 서버 · 소유 클라이언트가 같은 표 · 같은 복제 서클로 같은 값을 낸다.

### 승급 — 숙련도 자격 + 시험 (Q122)

- `UGrimProgressionComponent`(`Source/Grimoire/Magic/GrimProgressionComponent.h` — `AGrimPlayerState` 의 하위 객체 `Progression`, 세이브 참여자).
  - `EvaluateNextCircle()` → `FGrimCircleCheck`(지금 · 다음 서클, 등급 조건마다 필요 · 지금 수, 지금 서클 마법 수, 시험 과제 글, 충족). 마법서의 `GetProficiencyEntries`(숙련도를 쌓는 배운 마법마다 서클 · 등급 번호)를 `FGrimCircleMath::EvaluatePromotion` 에 넘긴다.
  - **등급 조건은 누적으로 센다**: `B:3|A:1` = 「B 이상 마법 3개, 그 가운데 A 이상 1개」(A 마법은 B 이상에도 든다 — 스펙 「B 이상 3개 + A 1개」를 이렇게 읽었다). 등급 이름은 공용 숙련도 등급표(`ProficiencyGrades.csv`) 순서로 비교한다.
  - **지금 서클 마법**: 가장 낮은 등급 조건을 채운 마법 가운데 서클이 지금 서클 이상인 것이 `PromotionCurrentCircleSpells`(1) 개 있어야 한다 — 낮은 마법만 갈고닦아 오르지 못하게.
  - `TryCircleUp(bForce)`(서버): 자격이 맞으면(강제면 무시) `Circle + 1` → 마법서 `HandleCircleRaised`(봉인 풀기 · 새 세트 채우기) → `OnCircleUpResult`. 자격이 모자라면 `ReportPromotionFailure` 가 까닭을 [마법 실패 알림](#마법-실패-알림-q64)으로(연출 없이 글만): `PromotionGrade`(Param = `PackGradeParam(등급 번호, 필요, 지금)` → 「승급 자격이 모자라다 — 숙련도 B 이상인 마법 1/2개」) · `PromotionCurrentCircle`(「…하나는 지금 2서클의 마법이어야 한다」) · `PromotionAtMax`.
  - **최대 마나는 서클에 묶지 않는다**(Q30) — 레벨이 정한다(`UGrimLevelComponent`, [성장](./progression)). `UGrimMagicSettings::MaxManaByCircle` 은 처음 마나로만 쓰인다.
  - 결과 `OnCircleUpResult(승급, 서클, 성공)` — 서버 · 소유 클라이언트(`Client_CircleUpResult`). `Server_RequestCircleUp(bForce)` · `RequestCircleUp` — `bForce` 는 개발 빌드에서만 듣는다.
- **시험**: 마법탑 스승의 「서클 승급 시험」(`Quests.csv` 의 `Trial_Circle2` · `Trial_Circle3`, 이제 `RequireCircleConditions = True`)이 시작할 때 자격을 본다 — 모자라면 스승 대사 `Trial.NotReady` + 위 까닭 한 줄. 통과 = `TryCircleUp(강제)`. 4서클 이상 시험 과제(지역 과제 · 던전 · 간부 격파 …)는 퀘스트가 아직 없어 표의 글로만 보인다(**미연결** — 그 서클 시험은 `Trial.None`).
- 지금 표의 자격(스펙 제안): 2 = C 이상 2 · 3 = B 이상 2 · 4 = B 3 · 5 = B 3 + A 1 · 6 = B 4 + A 2 · 7 = A 3 · 8 = A 3 + S 1 · 9 = A 4 + S 2 · 10 = S 3, 모두 지금 서클 마법 하나 이상. 예전 조건(배운 마법 수 · 등급 합, ini `CircleRequirements`)은 없앴다.
- 사냥꾼의 「금지된 승급」은 같은 컴포넌트의 다른 경로(`AbsorbMana`, R09) — 아직 없음.

### 봉인된 책 (Q122)

- 서클이 모자란 스킬북을 **주우면**(월드 책 `PickUpSkillbook` · 가방 `ReadSkillbook` · 퀘스트 보상 `RewardSpell`) `UseSkillbook(정의, bSealIfCircleTooLow = true)` 가 `SealedSpells`(소유 클라이언트에만 복제)에 기록하고 결과 `EGrimLearnResult::Sealed` — 책은 소모된다(가방 알림 `EGrimItemNotice::Sealed`, HUD 「봉인된 책 「…」 — 그 서클에 오르면 저절로 읽는다」). 같은 책이 이미 봉인돼 있으면 예전처럼 `CircleTooLow`(책이 남는다).
- 서클이 오르면 `HandleCircleRaised(새 서클)` 가 닿는 책을 주운 순서대로 읽는다(`UseSkillbook` → `Learned` 알림). 스펙의 「봉인이 풀려 바로 읽을 수 있다」를 **저절로 읽기**로 했다(버튼 없음).
- 세이브 `Magic.Spellbook` **v2** 가 봉인 목록(마법 경로)을 더한다. 읽은 뒤에도 서클이 닿는 봉인은 풀고, 잠긴 세트(옛 세이브)에 있던 마법은 열린 빈 칸으로 옮긴다(`FillEmptySlots`).
- 화면: 그리모어 「서클」 탭 끝에 「봉인된 책 — n권」 · 이름 · 서클 · 속성. HUD 의 책 곁 안내는 「집으면 「봉인된 책」으로 그리모어에 기록한다」.

- 콘솔 `Grim.Magic.CircleUp [강제 0|1] [지연초]` · `Grim.Magic.Proficiency [지연초]`(자격 · 열린 슬롯 세트 · 봉인 수도 찍는다) · `Grim.Magic.ReloadCircles`.
- 테스트 `Grimoire.Magic.Circle.Table`(테스트 표 · 실제 표 10서클 · 잘못된 표) · `.GapBonus` · `.Unlocks` · `.Promotion`(누적 · 지금 서클 마법 · 실패 Param · 연출 없음) · `.Spellbook`(잠긴 세트 · 봉인 · 자격 승급 · 봉인 풀림 · 새 세트 채움 · 격 차이 · 세이브 v2), `Grimoire.Magic.Proficiency.CircleUp`. 2인 `Scripts/Magic/net_check_circle.ps1`.

## 속성 태그 · 상성 표

- 속성 태그 `Element.Water / Fire / Wind / Earth / Light / Dark` 는 `Source/Grimoire/Core/GrimGameplayTags.h`(네이티브). 그 밖에 지금 등록된 것: `Element.None`(무속성 — `Source/Grimoire/Magic/GrimMagicTags.h`), `Element.Earth.Plant` · `Element.Dark.Shadow`(생물이 먼저 써서 `Source/Grimoire/Creatures/GrimCreatureTags.h`). Magic 전용 태그(`SetByCaller.Magic.*` · `Cooldown.Spell.*` · `Spell.*`)는 `Source/Grimoire/Magic/GrimMagicTags.h`, 파크툼의 `Spell.Pactum.*` · `Cooldown.Spell.Pactum.*` 는 `Source/Grimoire/Creatures/GrimTamingTags.h`.
- 피해 계산 `UGrimDamageExecution`(`UGrimGE_SpellDamage` 의 실행): `Health −= SetByCaller.Magic.Damage × 상성(공격 속성, 대상 속성) × 받는 피해 배율`. 받는 피해 배율은 `CalcDamageTakenScale` — 대상에 `Status.Cursed`(마쿨라 저주)가 있으면 `UGrimDamageSettings::CursedDamageTakenMultiplier`(ini 1.15), 없으면 1. **곱하는 곳은 여기 한 곳**이다(생물 · 사냥꾼 · 보스의 공격도 같은 실행을 지나므로 저주는 그 피해도 키운다). 공격 속성 = Spec 에셋 태그의 `Element.*`, 대상 속성 = 대상 ASC 태그의 `Element.*`(없으면 무속성 ×1).
- 상성 표는 `UGrimMagicSettings::ElementAffinities`(ini). 표만 바꾸면 밸런스가 바뀐다(Q2 · Q3).
- **10속성 확정(Q2 · Q3, 코드 반영 전)**: 스펙이 무속성 + 6계열 10속성과 상성표(극성 ×1.5)를 정했다([마법 — 속성과 상성](../spec/magic#속성과-상성-r07)). 태그를 계열 아래로 나눈다 — `Element.None` · `Element.Water.Liquid` · `Element.Water.Ice` · `Element.Fire` · `Element.Wind` · `Element.Earth.Stone` · `Element.Earth.Plant` · `Element.Light.Holy` · `Element.Light.Radiance`(빛 — 번개류) · `Element.Dark.Hex`(흑마법) · `Element.Dark.Shadow`(그림자술). 태그 이름은 코드에 넣을 때 정한다(지금 네이티브로 있는 하위 태그는 `Element.Earth.Plant` · `Element.Dark.Shadow` 둘 — 나머지 `Water.Liquid` · `Water.Ice` · `Earth.Stone` · `Light.Holy` · `Light.Radiance` · `Dark.Hex` 는 (미구현), 부속성 표지 `SubElement.*` 만 미리 있다). 극성은 갈래 짝 `Holy ↔ Hex` · `Radiance ↔ Shadow` 만 표에 넣고, 계열 태그(`Element.Light` ↔ `Element.Dark`) 행은 없앤다. `Element.None` 은 표에 행이 없어 늘 `DefaultAffinity`(×1.0). 반응 규칙표는 하위 태그도 맞으므로 `Element.Water` 규칙은 물 · 얼음 둘 다에 걸린다. 번개 + 젖음 = 감전은 상성이 아니라 반응 규칙 한 줄이다.
- 지금 코드 값(6속성, 10속성 확정 전):

| 공격 → 대상 | 배율 |
|---|---|
| 물 → 불 · 불 → 바람 · 바람 → 땅 · 땅 → 물 | ×1.5 |
| 불 → 물 · 바람 → 불 · 땅 → 바람 · 물 → 땅 | ×0.75 |
| 빛 → 어둠 · 어둠 → 빛 | ×1.5 |
| 그 외(같은 속성 포함) | ×1.0 (`DefaultAffinity`) |

- **두 속성 대상(Q35, M3 갈래 C)**: 대상 ASC 가 `Element.*` 를 둘 가지면 그중 **부속성은 같은 이름의 표지 태그 `SubElement.*`** 도 함께 가진다(예: `Element.Earth.Plant` + `SubElement.Earth.Plant`). `UGrimDamageExecution::ResolveDefenderElements` 가 표지 없는 쪽을 주, 표지 있는 쪽을 부로 가리고, 배율 = 상성(공격, 주) × (1 + W × (상성(공격, 부) − 1)), W = `UGrimDamageSettings::SecondaryElementWeight`(ini `[/Script/Grimoire.GrimDamageSettings]`, 0.5). 표지 없이 둘이면 태그 순서대로(정하지 않은 동작 — 생물은 늘 표지를 단다). `Element.None` 은 대상 속성으로 치지 않는다. 표지 태그는 10속성 하위 이름까지 `Source/Grimoire/Magic/GrimDamageExecution.cpp` 에 미리 등록돼 있다. 자세히는 [생물 시스템 — 두 속성](./creatures#두-속성-상성-q35).
- 테스트: `Grimoire.Magic.Affinity` · `Grimoire.Magic.Cost` · `Grimoire.Magic.Effects`(GE 실제 적용) · `Grimoire.Magic.StartingSpells`(에셋 값) · `Grimoire.Magic.Delivery.*`(시차 보정 · 유도 · 포물선 · 원뿔 · 거리별 세기 · 지연 보정 · TargetData 검증 · 시작 마법 전달 방식 · 줌인 조준은 대상을 따라가지 않음 `.ZoomAim` · 라피스 포물선이 벽에 막힘 `.Lob`) · `Grimoire.Magic.Curse` · `Grimoire.Magic.WetShock` · `Grimoire.Magic.Lapis.Stimulus` · `Grimoire.Magic.SkillbookSpells` · `Grimoire.Magic.SkillbookSources` — `Source/Grimoire/Magic/Tests/`.

## 속성 상호작용 엔진 (R16)

> 코드: `Source/Grimoire/Interaction/` · 규칙표 원본: `Content/Grimoire/Data/ElementalReactions.csv` · 테스트: `Grimoire.Interaction.*`

### 구성

| 클래스 | 하는 일 |
|---|---|
| `UGrimElementalStateComponent` | 기반 `IGrimElementalReceiver` 구현. 사물 · 생물 · 플레이어가 가진다. 서버에서 자극 → 규칙 → 상태 변화, 복제, 델리게이트 |
| `FGrimElementalState` / `FGrimElementalStateArray` | 상태 하나 `{ StateTag, Intensity, RemainingTime }`(음수 = 무한) · FastArraySerializer 배열 |
| `FGrimElementalReactionRow` | 규칙표 행(`FTableRowBase`) |
| `FGrimElementalReactionLibrary` | 규칙 조회 · 적용 · 시간 진행. 액터 · 월드를 모르는 순수 로직(테스트가 직접 부른다) |
| `UGrimElementalPropagationSubsystem` | 전파 스케줄러(TickableWorldSubsystem, 게임 · PIE 월드). 출처가 없으면 틱하지 않는다 |
| `UGrimInteractionSettings` | 전역 예산 · 상한(`DefaultGame.ini` 의 `[/Script/Grimoire.GrimInteractionSettings]` — 지금 ini 에 섹션이 없어 C++ 기본값) |
| `AGrimElementalObject` → `AGrimCandle` · `AGrimCampfire` · `AGrimDryGrass` | `Source/Grimoire/Interaction/GrimElementalObject.h`. 엔진 기본 도형 + 상태 컴포넌트 + 불꽃(판 + `M_Grim_Flame`, 만들기 `Scripts/Interaction/make_flame_material.py`) + 포인트 라이트. 튜토리얼 밭 `AGrimCropPlot`(`Source/Grimoire/Quest/GrimTutorialProps.h`)도 이 자식 |
| `GrimInteractionTags` | `Material.Flammable / Consumable / Conductive / Absorbent`, `State.Charred` |

- 자극은 기반의 `FGrimElementalStimulus { Element, Intensity, Source }` 하나. 마법 · 날씨는 `UGrimElementalStatics::ApplyStimulusToActor` 로만 보낸다(구현체를 몰라도 된다).
- 컴포넌트 `Material`(태그 컨테이너)이 재질 조건, `InitialStates` 는 BeginPlay 때 서버가 넣는 상태(처음부터 켜진 모닥불 등), `ReactionTable` 을 비우면 기본 규칙표.
- 상태 변화 델리게이트 `OnStateChanged`(BP) · `OnStateChangedNative`(C++): `(Component, StateTag, Old, New)`, New 0 = 사라짐. **서버는 계산 직후, 클라이언트는 FastArray 복제 콜백**(`PostReplicatedAdd / Change`, `PreReplicatedRemove`)에서 불린다 → 연출은 이 델리게이트 하나에 묶는다.
- `RemainingTime` 은 서버에서 계속 줄지만 항목을 더럽히지 않는다. 복제되는 값은 세기가 바뀔 때의 스냅숏(연출 참고용)이다.

### 반응 규칙표

**원본은 CSV, 런타임에 DataTable 로 읽는다**(`UDataTable::CreateTableFromCSVString`). 파이썬 헤드리스 임포트 대신 이 길을 고른 이유:

- 원본이 하나다 — `.uasset` 결과물이 없어 CSV 와 에셋이 어긋날 일이 없고, 바이너리 충돌도 없다(갈래 병렬 작업 · 리뷰가 텍스트 diff).
- 테스트가 게임과 똑같은 파일을 읽는다. 에디터 · 헤드리스 단계 없이 빌드만 하면 규칙이 바뀐다. 개발 중에는 콘솔 `Grim.Interaction.ReloadReactions` 로 다시 읽는다.
- 나중에 에디터에서 다루고 싶으면 CSV 를 `DT_ElementalReactions` 로 임포트하고 설정 `ReactionTableAsset` 에 지정하면 그쪽을 쓴다(행 구조체가 같다).
- 대가: 패키징 시 CSV 를 함께 넣어야 한다 — `DefaultGame.ini` `[/Script/UnrealEd.ProjectPackagingSettings]` 에 `+DirectoriesToAlwaysStageAsUFS=(Path="Grimoire/Data")`(들어가 있다 — `Content/Grimoire/Data/` 의 다른 CSV 도 같이 실린다).

| 열 | 뜻 |
|---|---|
| `Name` · `Note` | 행 이름 · 사람용 설명 |
| `Trigger` | `Stimulus`(자극이 들어올 때) · `Expire`(시간이 다 된 상태가 사라질 때 — `RequiredState` 가 그 상태) |
| `RequiredState` | 이 상태가 있어야 한다(`None` = 상관없음) |
| `BlockedByStates` | 이 중 하나라도 있으면 안 맞는다 — 예: 젖으면 불이 안 붙는다. `(State.Wet,State.Charred)` |
| `RequiredMaterial` | 재질 조건(`None` = 상관없음) |
| `Element` · `MinIntensity` | 들어온 자극 속성(하위 태그도 맞음) · 세기 하한 |
| `ClearStates` | 먼저 지울 상태들 |
| `ResultState` · `IntensityDelta` · `MaxIntensity` | 결과 상태 세기 += Delta(상한 0 = 없음). 0 이하면 사라진다 |
| `Duration` | 결과 상태의 남은 시간(초). 0 = 새 상태는 무한, 있던 상태는 그대로 |
| `Propagate` | `(Element, TargetMaterial, Radius, IntensityScale)` — 결과 상태가 살아 있는 동안 이웃에 줄 자극 |
| `Cue` | GameplayCue 태그(M1 은 비움) |

**위에서부터 검사해 처음 맞는 행 하나만 적용한다.** 그래서 강한 조건(돌풍)을 약한 조건(바람) 위에 두고, "젖은 것에 센 불"은 마르기만 하고 같은 자극으로 불이 붙지 않는다.

M1 규칙(11행 — 원본은 CSV):

| 행 | 조건 | 결과 |
|---|---|---|
| `Gust_Extinguish` | Burning + Wind ≥ 2.5 | Burning 지움(돌풍에 꺼짐) |
| `Wind_Feed` | Burning + Wind ≥ 0.3 | Burning +1, 최대 3 |
| `Water_Douse` | Burning + Water ≥ 0.3 | Burning 지움, Wet +1(최대 3, 20초) |
| `Earth_Smother` | Burning + Earth ≥ 0.5 | Burning 지움 |
| `Dark_Dim` | Burning + Dark ≥ 0.5 | Burning −1 |
| `Fire_Dry` | Wet + Fire ≥ 1.0 | Wet −1(마름) |
| `Wind_Dry` | Wet + Wind ≥ 0.5 | Wet −1 |
| `Water_Soak` | Water ≥ 0.3 | Wet +1(최대 3, 20초) |
| `Grass_Ignite` | Consumable, Wet · Burning · Charred 아님, Fire ≥ 0.5 | Burning +1(8초), 2.5m 전파 ×1.0 |
| `Flammable_Ignite` | Flammable, Wet · Burning · Charred 아님, Fire ≥ 0.5 | Burning +1(무한), 1.2m 전파 ×0.5 |
| `Grass_BurnOut` | Expire Burning, Consumable | Charred 1(다시 안 탄다) |

초원 꾸밈(2026-11-18)이 `Water_Soak` 바로 위에 다섯 행을 더했다 — `Seedhead_Scatter` · `Thirsty_Revive` · `Paper_Blown` · `Swarm_Scatter` · `Floating_Struck`(재질 `Material.Seedhead` · `Thirsty` · `Paper` · `Swarm` · `Floating`). 뜻은 [초원 꾸밈 — 반응 규칙](./meadow-dressing#반응-규칙-elementalreactions-csv-에-더한-다섯-행).

스펙의 「양초 예시」는 모두 이 표로 나온다: 켜짐 · 바람으로 커짐(최대 3) · 돌풍에 꺼짐 · 물로 꺼지고 젖음 · 젖으면 불 안 붙음 · 불 · 바람 · 시간(20초)으로 마름 · 어둠에 작아짐. `Grimoire.Interaction.CandleExample` 이 한 줄씩 확인한다.

### 전파

- 규칙의 `Propagate` 가 있는 결과 상태를 가진 컴포넌트가 `UGrimElementalPropagationSubsystem` 에 출처로 등록된다(상태가 사라지면 빠진다).
- 출처마다 `PropagationInterval`(1초)마다 한 번, 몸 위치에서 구 오버랩(모든 오브젝트 타입) → `TargetMaterial` 을 가진 이웃에 `{ Element, 세기 × IntensityScale, Source = Propagation }` 자극.
- 예산: 프레임당 쿼리 `MaxPropagationQueriesPerFrame`(200), 쿼리당 이웃 `MaxNeighborsPerQuery`(16), 반경 상한 `MaxPropagationRadius`(10m). 예산이 모자라면 다음 프레임에 이어 간다(라운드 로빈).
- 처음 번지는 건 불이 붙고 한 간격 뒤. 이미 타는 이웃은 `BlockedByStates` 로 막혀 되먹임이 없다 → 마른 풀 불은 8초 뒤 꺼지고 탄다.
- 전용 콜리전 채널(`ECC_Elemental`)은 M1 에서 쓰지 않는다(`DefaultEngine.ini` 를 건드리지 않으려고). 사물이 많아지면 채널을 만들어 쿼리를 좁힌다.

### 사물 액터

| 액터 | 모양 | 재질 | 특징 |
|---|---|---|---|
| `AGrimCandle` | 원기둥 지름 6cm · 높이 20cm | Flammable | 빛 15cd × 불꽃 세기 |
| `AGrimCampfire` | 원기둥 지름 80cm · 높이 15cm | Flammable | 빛 120cd × 세기. 생존 쪽 열원(`GetStateIntensity(State.Burning)`) |
| `AGrimDryGrass` | 1m × 1m × 10cm 판 | Flammable + Consumable | 폰은 겹쳐 지나가고 그 밖은 막는다(마법 판정 · 전파 쿼리를 받음). 8초 타고 Charred |

- 공통(`AGrimElementalObject`): 루트 아래 `BodyMesh` · `FlameMesh`(원뿔, 충돌 없음, 크기 = 기준 × √세기) · `FlameLight`(포인트 라이트, 세기 = Burning × cd) · `ElementalState`. `OnStateChanged` → `RefreshElementalVisuals()`(서버 · 클라이언트 공통, 데디케이티드 서버는 건너뜀).
- 젖음: 몸체 `BasicShapeMaterial` 의 `Color` 파라미터를 `WetColor` 쪽으로(젖음 2 에서 끝까지). 탐 = `CharredColor`.
- 수치(크기 · 빛 · 색)는 액터 기본값(UPROPERTY)이라 블루프린트 자식이나 배치 인스턴스에서 바꾼다. 나중에 불꽃은 Niagara(`NS_Flame_Small`)로 갈아 끼운다.

### 성능 · 네트워크 규칙

- 컴포넌트는 **틱하지 않는다**. 시간 제한 상태(젖음 · 풀 불)가 있을 때만 `StateUpdateInterval`(0.25초) 루핑 타이머, 없어지면 끈다. 무한 상태(켜진 양초)만 있으면 타이머도 없다.
- 사물 액터는 `DORM_DormantAll` 로 시작하고, 상태가 바뀔 때만 컴포넌트가 `FlushNetDormancy` 로 깨워 보낸다. 플레이어 · 생물(휴면 안 함)에 달아도 같은 코드다.
- **깨우기는 값을 바꾸기 "전"에 한다.** 엔진은 깨울 때 그 순간의 값을 "클라이언트가 이미 가진 값"으로 삼는다(`UNetConnection::FlushDormancyForObject` 가 현재 상태로 새 복제자를 만든다). 바꾼 뒤에 깨우면 변화가 기준에 묻혀 원격 클라이언트에 영영 가지 않는다 — M1 2인 PIE 에서 "호스트에는 불빛이 보이는데 원격 클라이언트에는 하나도 안 보이던" 원인. 그래서 상태 배열의 `SetIntensity` · `Remove` 가 실제로 바꾸기 직전에 `NotifyPreChange` → 컴포넌트 `HandlePreStateChange` → `FlushNetDormancy` 를 부른다. 접속 전에 바뀐 상태(처음부터 켠 모닥불)는 첫 복제에 실려 가서 이 버그가 가려졌다.
- 클라이언트 제거 콜백 `PreReplicatedRemove` 는 항목이 배열에서 빠지기 전에 불린다 → 세기를 먼저 0 으로 두고 델리게이트를 부른다(`Has` 도 세기 0 을 없는 것으로 본다). 안 그러면 원격 클라이언트에서 꺼진 불이 계속 보인다.
- 확인: `Scripts/Integration/net_check.ps1` — 헤드리스 리슨 서버 + 클라이언트를 띄워 서버에서 `Grim.Interaction.Stimulus <속성> <세기> [지연초] [클래스]` 로 점화 · 바람 · 물을 주고, 양쪽 `Grim.Interaction.Dump [지연초]`(상태 · 불꽃 · 빛) 줄이 같은지 본다. 결과 로그는 `Saved/NetCheck/`.
- 상태를 바꾸는 건 서버뿐(`HasAuthority` 아니면 무시).

### 날씨 · 생물과의 연결

- 비: 구현 — `Source/Grimoire/Environment/GrimWeatherSubsystem.h` 의 `UGrimWeatherSubsystem::RunRainPass` 가 비가 올 때 **야외**(지붕 없음: 위로 트레이스) 사물에 주기적으로 `Element.Water` 자극(`Source = Weather`)을 준다 → 불이 꺼진다. 번개: 구현 — 낙뢰 대상에 `Element.Light` 자극 하나(설계안의 `Wind + Light` 두 자극이 아니다). 자세히는 [환경](./environment).
- 생물 · 플레이어도 같은 컴포넌트를 단다. 생물의 `State.Burning` 은 `AGrimCreature` 가 스스로 초당 불 피해로 바꾼다(`Source/Grimoire/Creatures/GrimCreature.h` — 주기 GE 브리지가 아니다). 플레이어의 젖음 · 불붙음은 생존 체온 계산이 읽는다([생존](./survival)). (미구현) `State.Wet` 이면 `UGrimDamageExecution` 이 번개 · 얼음 피해를 올리는 것, 플레이어의 `State.Burning` 주기 피해.

## 소프트 락온 (R17)

> 스펙: [조준 · 소프트 락온](../spec/magic#조준-소프트-락온-r17). 레퍼런스: 호그와트 레거시. **M1.5** 갈래 B 에서 구현 — 투사체 재설계와 한 묶음([투사체 · 시전 감각](./spell-feel)). 코드 `Source/Grimoire/Targeting/`, 공용 타입(`FGrimAimResult` · `IGrimAimProvider` · `IGrimTargetable` · `UGrimTargetingStatics`)은 `Source/Grimoire/Core/GrimTargetingTypes.h`. `IGrimTargetable` 구현: `AGrimElementalObject` · `AGrimCreature`(`Source/Grimoire/Creatures/GrimCreature.h`) · `AGrimTargetDummy`.

### 구성

| 부품 | 위치 | 역할 |
|---|---|---|
| `UGrimTargetingComponent` | `AGrimPlayerController` 의 기본 하위 객체(`Targeting`). 로컬 컨트롤러에서만 고른다(틱에서 `IsLocalController` 확인). 전용 서버에서도 틱은 돈다 — 원격 플레이어의 줌 폰 효과만 맞춘다 | `IGrimAimProvider` 구현. **0.05초 간격**(`SelectionInterval`)으로 후보를 모아 점수를 매기고 현재 대상을 정한다. 고정 락온 · 카메라 추적 · 옆 대상 넘기기 · 대상 표식 · [줌인 조준](#줌인-조준-r24) |
| `FGrimTargetingMath` | `Targeting/GrimTargetingMath` | 순수 계산 — 원뿔 각도 · 점수 · 분류 · 정렬/상한 · 화면상 넘김 대상, 가림 타이머(`FGrimOcclusionTimer`), 튕김 감지(`FGrimLookFlickDetector`) |
| `FGrimZoomAimMath` 외 | `Targeting/GrimZoomAim` | 줌인 조준 순수 계산 — 모드 결정, 누르기/토글 입력(`FGrimZoomInputState`), 카메라 보간(`FGrimZoomBlend`), 폰 값 바꾸고 되돌리기(`FGrimZoomSpeedOverride` · `FGrimZoomFlagOverride`) |
| `IGrimTargetable` | 적 · 생물 · 상호작용 사물 | 조준점(`GetTargetPoint`), 종류(`EGrimTargetKind`), 대상이 될 수 있는지(`CanBeTargetedBy` — 죽음 · 숨음이면 false). 사물은 `AGrimElementalObject`(종류 Object, 조준점 = 몸체 바운드 가운데에서 반높이 × `TargetPointHeightRatio` 0.6 위) |
| `AGrimTargetDummy` | `Targeting/GrimTargetDummy` | 생물 · 적이 생기기 전 시험용 대상(구체, 기본 종류 Enemy, 왕복 이동 옵션) |
| `UGrimTargetingSettings` | `DefaultGame.ini` `[/Script/Grimoire.GrimTargetingSettings]` | 아래 「수치」 |
| 대상 표식 | `UGrimTargetingComponent::DrawTargetMarker` | **임시**: 대상 조준점에 카메라를 보는 속성색 링(디버그 선, 출시 빌드엔 안 그려짐). 고정이면 바깥 링 하나 더. 정식 위젯은 HUD 작업 때 — `OnTargetChanged`(대상 · 모드) 를 듣는다 |

### 선정 (로컬)

1. 후보 수집: 캐릭터 위치에서 **사거리 구 오버랩**(오브젝트 종류 `CandidateObjectChannels` = WorldDynamic · Pawn · PhysicsBody — 전용 충돌 채널은 만들지 않았다) → 액터 또는 그 컴포넌트의 `IGrimTargetable` 만. 자기 폰과 폰에 붙은 것(완드)은 뺀다. 사거리 = 선택된 마법의 `Range`(없으면 `DefaultSelectionRange` 2500).
2. 거르기: `CanBeTargetedBy`, **아군(`Ally`) · 종류 없음 제외**, 원뿔(반각 25°, 지금 대상은 +5° 여유), 사거리, 캐릭터 뒤(카메라와 캐릭터 사이) 제외.
3. 점수: `Center × (1 − 각도 / 반각) + Distance × (1 − 거리 / 사거리) + Kind × 종류 가중 + Keep × (지금 대상이면 1)`, 각 항은 0~1 로 자른다. 종류 가중은 적 1.0 · 반응 사물 0.5 · 생물 0.4 · 그 밖의 사물 0.1. **반응 사물** = 선택된 마법의 자극(`Stimulus`, 속성이 비면 `Element`)으로 반응 규칙표에 맞는 행이 있는 사물(`FGrimElementalReactionLibrary::FindStimulusRule` 조회만 — 휴면을 깨우지 않는다).
4. 정렬 · 상한 {#aim-priority}: **조준점 우선(12-10)** — 조준점에서 `AimPriorityHalfAngleDegrees`(9°) 안에 든 **적과 퍼즐 표적**이 먼저, 그 안에서는 조준점에 가까운 순(지금 대상은 `AimPriorityKeepDegrees` 2° 덤 — 조준점 근처 두 후보 사이에서 떨지 않게). 그 각 밖은 예전대로 `bEnemiesBeforeObjects`(기본 켬)면 **보이는 적이 있으면 점수와 상관없이 적이 먼저**(스펙 「전투 중에는 적이 사물보다 먼저」), 그 안에서 점수 순. 후보 상한 32.
   - 왜: 「산 적 우선」만이면 퍼즐 표적(덩굴 · 젖은 촛불)을 조준점 한가운데 두고 쏴도 옆 · 뒤의 적에게 불이 갔다(탑 문턱 · 신전 판, 12-10 메인 검토). **「반응 사물 먼저」로 바꾸지 않은 까닭**: 싸움 한가운데 발밑 마른 풀 · 등잔이 적을 가로채면 안 된다 — 사람이 조준점으로 「이것」이라고 고른 것만 이긴다. 그래서 같은 규칙이 적에게도 적용된다(조준점 위의 적이 곁의 풀을 이김).
   - **퍼즐 표적** = 액터 태그 `Grim.Target.Puzzle`(ini `AimPriorityActorTag`)가 있고 지금 마법에 반응하는 사물. 배치 스크립트가 단다 — 신전의 젖은 촛불 · 덩굴 · 인장(신전 갈래 `build_ruin.py`), 탑 문턱 흥미지점의 화로 · 등잔 · 모닥불 · 목마른 꽃 · 굴 어귀 마른 풀 · 항아리(`tower_poi_place.py` 의 `PUZZLE_PROPS`). 같은 표 행(`D02_DryGrass`)이라도 굴 어귀는 퍼즐, 들판은 주변 소품이다 — 그래서 표 칸이 아니라 자리마다 붙는 액터 태그다.
   - **주변 소품(태그 없음 — 들판 마른 풀 · 덤불)과 생물은 덤이 없다**: 처음(12-10 오전)에는 각 안의 반응 사물 모두에 덤을 줬는데, 들판 검은 개 판에서 조준점을 조금 내리자 발밑 풀이 둘레를 도는 개를 3 번 가로챘다(소프트 락온이 적에게 붙어 주던 도움이 사라지는 회귀, QA-CHR-025). 적이 아예 없으면 조준점 근처 풀이 잡히는 것은 예전대로(점수 순).
   - **겉보기 반지름(12-10 밤)**: 조준점 각 = max(0, 가운데까지의 각 − atan(경계 반지름 / 거리)) — 조준점이 표적의 몸 위면 0. 둘 다 0(조준점이 둘의 몸 위)이면 **가까운 것**(앞의 것이 뒤의 것을 가린다). 반지름은 충돌 컴포넌트 경계 상자의 가장 긴 반, 상한 `AimPriorityRadiusMaxCm`(100 cm — 큰 생물이 각을 다 먹지 않게). 끄기 `bAimPriorityUseApparentRadius`. 왜: 신전 회랑 들머리 (1750, -100) 에서 가까운 등잔 C2 를 겨눴는데 거의 한 줄 뒤의 C4 가 가운데 각이 더 작아 잡혔고 회랑 문이 안 열렸다(갈래 R 사슬 23, 막힘 95) — 화면에서는 C2 가 훨씬 큰데 가운데 각만 봤다. 테스트 ①-5(카메라 170 cm, 등잔 불 60 cm · 반 25 cm, 3 m · 10 m 한 줄: 예전 규칙은 먼 것, 새 규칙은 가까운 것, 조준을 먼 것으로 옮기면 먼 것).
   - **지금 대상 덤의 한계(12-11)**: 덤 `AimPriorityKeepDegrees` 는 조준점이 다른 표적의 몸 위(조준점 각 0)인 것까지는 이기지 못한다 — 지금 대상의 조준점 각은 덤을 빼도 0 바로 위(0.001°)에서 멈춘다. 둘 다 몸 위면 가까운 것, 둘 다 몸 밖이면 덤 그대로(떨림 막기). 왜: 신전 판 15 에서 걸어오며 잡힌 먼 등잔 C4(몸 밖 2° 안)가 덤으로 음수가 되어 조준점 아래의 가까운 등잔 C2 를 이겼다 — 사람이 C2 를 정확히 겨눠도 같았을 것. 테스트 ①-6.
   - 각본 판의 겨눔은 **카메라 광선**으로 계산한다: 카메라는 폰에서 오른쪽 55 cm · 위 65 cm · 뒤 270 cm(CameraBoom)라, 폰에서 잰 요로 겨누면 3.5 m 앞 표적에서 약 9° 비껴 조준점 우선 각 밖이 된다(탑 문턱 10차 — 꽃 셋 중 둘을 놓침). `Scripts/LevelDesign/make_tour.py` 의 `camera_aim`(시점이 돌림 따라 움직이므로 몇 번 되풀이).
   - 점검 로그: 콘솔 `Grim.Targeting.LogChoice 1` — 소프트 락온 대상이 바뀔 때 앞 후보 셋의 가운데 각 · 반지름 각 · 갈래 · 퍼즐 표적 · 거리 · 시야(보임 / 가림 — 시야를 본 후보만)를 `LogGrimTargeting` 에 남긴다(각본 판: `run_tour.ps1 -Extra "0|Grim.Targeting.LogChoice 1"`). **시전 순간**(시전할 마법 기준 다시 고르기)은 대상이 그대로여도 `시전 대상(마법) →` 로 남긴다 — 탑 문턱 14차에서 앞 덤불이 뒤 덤불을 「가림」으로 만든 것을 이걸로 봤다. `2` = 거기에 더해 **적이 후보인 고르기마다 한 줄**(`적 후보 표` — 고른 것 · 적 순위 · 각 · 거리 · 시야 · 틱/시전), 「적이 후보일 때 적을 고른 비율」을 센다(QA-CHR-025).
   - 반응하지 않는 사물(종류 `Object`)은 퍼즐 표적이어도 덤을 받지 않는다(지금 마법에 반응하지 않는 것이 적을 가로채지 않게).
   - **시전할 마법 기준(12-11)**: 「반응하나」(와 고르는 사거리)는 평소 화면 표시에는 고른 마법(주문서 선택) 기준이지만, **시전하는 순간에는 시전할 마법 기준으로 그 자리에서 다시 고른다** — 어빌리티가 `IGrimAimProvider::GetCurrentAimForSpell(사거리, 마법)` 을 부르고, `UGrimTargetingComponent` 는 소프트 락온(줌 · 고정 아님)이면 그 마법을 잠시 고른 마법 자리에 넣고 소프트 선택을 한 번 바로 돌린 뒤(지금 대상도 그것으로 바뀐다) 조준을 돌려준다. 줌 · 고정 락온은 사람이 고른 대상 그대로. 고르기는 여전히 소유 클라이언트에서만, 서버는 아래 6 처럼 시선 · 사거리만 다시 본다. 왜: 숫자 키 시전은 고른 마법을 바꾸지 않아, 불이 골라진 채 2(물)를 누르면 시든 꽃 덤불이 「사물」로 쳐져 곁의 생물 · 땅이 물을 받았다(탑 문턱 13차 — 꽃 셋 중 하나). 테스트 `Grimoire.Targeting.Priority.CastSpell`(반응 표에서 시든 목마른 덤불은 물에 반응 · 불에 없음 → 물이면 조준점 아래 덤불이 곁의 생물을 이기고, 반응 없으면 덤 없이 생물).
   - **이동 기준(`Movement`)에서는 끈다** — 조준점이 아니라 이동 방향이 축이라 「조준점에 둔 것」이 없다. 고정 락온 처음 고르기도 예전 규칙 그대로. 각을 0 으로 하면 예전 동작과 똑같다.
   - 순수 수학 `FGrimTargetingMath::SortAndCap(…, AimHalfAngle, AimKeep)` — 테스트 `Grimoire.Targeting.Priority.Aim`.
5. 시야: 점수 상위 **8개만** 원뿔 꼭짓점 → 조준점 라인 트레이스(`VisibilityChannel` = Visibility). 처음 보이는 것이 대상. 지금 대상은 **0.3초까지** 가려져도 유지하고, 넘으면 풀린다.
6. 대상은 **로컬에서만** 고른다(입력 반응성). 시전할 때 어빌리티가 `TargetData`(대상 액터 + 조준점)를 서버로 보낸다 — `FGameplayAbilityTargetData_SingleTargetHit` 하나에 시선 시작 · 조준점 · 대상 · 모드를 싣고, 서버는 시선 · 사거리 · 대상 가능 여부를 다시 검사해 어긋나면 서버 조준으로 바꾼다(치트 방지 최소한, [시전 흐름](#시전-흐름) 3). 서버는 원격 시전자에 대해 조준 제공자를 부르지 않는다.

**선정 기준 옵션** (호그와트 레거시의 Camera Relative Targeting): `Camera`(기본) = 카메라 위치 · 정면이 원뿔. `Movement` = 캐릭터 눈높이에서 **이동 입력 방향**(입력이 없으면 캐릭터 정면)이 축, 요 각도만 본다. `SetTargetingReference` · 콘솔 `Grim.Targeting.Reference Camera|Movement`.

**소프트 락온 끄기 (Q18)**: `SetSoftLockEnabled(false)` · 콘솔 `Grim.Targeting.SoftLock 0`. 꺼지면 자동 대상이 없고 마법은 화면 중앙으로. 고정 락온은 여전히 쓸 수 있다(토글하면 그 순간 한 번 골라 고정). 기본값은 `bSoftLockEnabledByDefault`, 플레이어 옵션(`Source/Grimoire/Online/GrimUserOptions.h` 의 `FGrimUserOptions`, `GameUserSettings.ini` — 소프트 락온 · 줌 토글 · 줌 감도, 메뉴의 설정 패널)이 덮어쓴다.

### 조준 결과 (`GetCurrentAim(MaxRange)`)

위에서부터 먼저 맞는 줄(`FGrimZoomAimMath::DecideAimMode`).

| 상태 | `Mode` | `Target` · `AimPoint` |
|---|---|---|
| 줌인 조준 중 | `Zoom` | 자동 대상 없음. `AimPoint` = 화면 가운데 트레이스가 닿은 **바로 그 지점**(없으면 사거리 끝, 트레이스는 `Free` 와 같음). `Target` = 맞은 액터(또는 그것이 붙은 부모)가 `IGrimTargetable` 이고 대상이 될 수 있으면(아군 · 종류 없음 · `CanBeTargetedBy` false 제외) 그 액터, 아니면 없음 |
| 고정 락온 | `Locked` | 고정 대상 · 조준점. **사거리와 상관없이** 돌려준다(마법 쪽이 사거리에서 자른다) |
| 소프트 대상이 있고 캐릭터에서 `MaxRange` 안 | `Soft` | 대상 · 조준점 |
| 그 밖 | `Free` | 없음 · 카메라 정면 트레이스가 닿은 곳(없으면 사거리 끝). 트레이스는 캐릭터 깊이에서 시작해 사거리만큼(카메라와 캐릭터 사이 것을 맞히지 않게) |

`ViewOrigin` 은 언제나 카메라 위치. 시전할 때는 `GetCurrentAimForSpell(MaxRange, 마법)` — 소프트면 그 마법 기준으로 대상을 다시 고른 뒤 위 표대로([시전할 마법 기준](#aim-priority)).

### 시전 연결 (갈래 A)

- `UGrimSpellAbility` 가 활성화될 때 `IGrimAimProvider::GetCurrentAim` 결과를 TargetData 로 담는다. 제공자가 없거나 Free 면 카메라 정면. Locked 대상이 마법 사거리 밖이면 대상을 버리고 카메라 정면으로.
- 캐릭터 회전: 시전 순간 대상 방향으로 몸을 돌린다(서버 확정, 0.15초 보간) — 캐릭터 쪽 몫(M1.5 갈래 C), 어빌리티는 하지 않는다.
- 투사체 유도: `AGrimSpellProjectile` 이 틱마다 속도 방향을 대상 조준점 쪽으로 초당 `HomingStrength`° 까지 돌린다(`GrimSpellDelivery::SteerTowards`, 속력 그대로, `HomingMaxAngle` 넘게 빗나가면 안 휨 — 유턴 없음). 0 = 유도 없음. 스펙의 "살짝 휨"(Q16 확정). 엔진 `HomingAccelerationMagnitude` 대신 각속도로 한 건 속력이 바뀌지 않고 순수 함수로 테스트하려고.
- 미풍은 Cone 이 되어 대상 쪽 원뿔로 판정한다. 광선(Beam)은 후속 빛 속성용으로 남겼다.

### 고정 락온 (Q17)

- 입력 `IA_LockOn`(PC **Caps Lock** · 패드 **R3** = `Gamepad_RightThumbstick`, 토글 — 호그와트 레거시와 같음) → 컨트롤러 → `ToggleLock`. 지금 소프트 대상을 고정한다. 대상이 없으면 그 순간 한 번 골라(소프트 락온이 꺼져 있어도) 고정, 그래도 없으면 아무것도 안 함. 다시 누르면 풀리고 대상은 소프트 대상으로 남는다.
- 고정 중에는 선정을 건너뛰고 대상만 검사한다: 죽음 · 사라짐 · `CanBeTargetedBy` false, 캐릭터에서 `max(LockedMaxRange 3000, 마법 사거리)` 밖, `LockedOcclusionGraceSeconds`(1초) 넘게 가림 → **자동 해제**.
- 카메라: 매 프레임 스프링암 피벗(`AGrimPlayerCharacter::GetCameraBoom()` 위치)에서 대상을 보는 회전으로 **컨트롤 회전을 보간**(`RInterpTo`, 속도 `LockCameraInterpSpeed` 8, 피치 +`LockCameraPitchOffset` −5°, −60°~40° 제한). 캐릭터 파일은 고치지 않는다 — 스프링암이 컨트롤 회전을 따른다.
- 옆 대상 넘기기: 컨트롤러가 `AddYawInput` · `AddPitchInput` 을 가로채 고정 중이면 카메라를 돌리지 않고 `HandleLookInput` 으로 보낸다(마우스 · 오른쪽 스틱이 같은 길). 입력을 모아 `LockSwitchInputThreshold`(6)를 넘으면 그 방향(화면 좌표)으로 `LockSwitchMaxAngleDegrees`(60°) 안의 화면상 후보(카메라 평면 투영 `ProjectToViewPlane` — 뷰포트 없이 계산해 헤드리스에서도 된다, 시야각 밖은 뺌) 중 `거리 × (1 + 각/허용각)` 이 가장 작은 것으로 넘긴다(가려졌으면 다음 것). 입력이 0.2초 없으면 모은 값을 버리고(천천히 흘린 입력은 넘김이 아님), 넘긴 뒤 0.35초 쿨다운.

### 줌인 조준 (R24)

> 스펙: [조준 방식 네 가지](../spec/magic#조준-방식-네-가지-r24-—-호그와트-레거시-레퍼런스). M1.5 마무리(갈래 Z). 캐릭터 파일은 고치지 않고 조준 컴포넌트가 폰 · `GetCameraBoom()` 을 런타임에 조절하고 되돌린다.

- **입력** `IA_AimZoom`(PC 오른쪽 마우스 · 패드 L2, `IMC_Targeting`) → 컨트롤러가 Started/Completed 를 `HandleZoomInput(눌림/뗌)` 으로. **누르는 동안**이 기본, 옵션 `bZoomAimToggleByDefault` · `SetZoomToggleMode` 로 토글(눌림 = 뒤집기, 뗌 = 무시). 폰이 없으면 켜지지 않고, 폰을 잃으면 꺼진다.
- **선정**: 줌 중에는 소프트 선정을 하지 않는다. 매 프레임 화면 가운데 트레이스 한 번(`TraceZoomAim`) — 맞은 대상(위 표의 `Zoom` 규칙)이 `CurrentTarget` 이 되고 `OnTargetChanged` 가 `Mode = Zoom` 으로 알린다. 떼면 다음 틱에 바로 소프트 선정을 다시 한다.
- **고정 락온과 겹침**: 고정 중 누르면 고정 대상을 기억하고 풀었다가(카메라가 대상을 따라가지 않게), 떼면 그 대상이 아직 대상이 될 수 있고 고정 사거리 안이면 다시 고정한다. 줌 중 `ToggleLock`(Caps Lock · R3)은 「떼고 나서 고정할 대상」만 바꾼다 — 기억한 고정이 있으면 버리고, 없으면 조준점 아래 대상을 예약.
- **카메라**(로컬만): 당기기 시작할 때 캐릭터의 스프링암 `TargetArmLength` · `SocketOffset` 과 카메라 `FieldOfView` 를 기억하고, `ZoomBlendSeconds`(0.2초) 동안 SmoothStep 으로 `ZoomTargetArmLength` 160 · `ZoomSocketOffset` (0, 55, 50) · `ZoomFieldOfView` 65° 로 옮긴다. 떼면 같은 시간에 기억한 값으로 돌아온다(되돌아가는 중에 다시 누르면 그 자리에서 다시 당긴다). 폰이 바뀌면 옛 폰은 바로 되돌린다.
- **조준 감도**: 컨트롤러의 `AddYawInput` · `AddPitchInput` 이 줌 중에 `ZoomLookSensitivityScale`(0.6)을 곱한다(`SetZoomLookSensitivityScale` 옵션).
- **이동 · 몸 방향**(소유 클라이언트와 서버 둘 다 — 컨트롤러 `Server_SetZoomAiming` RPC 로 서버에 알린다. 한쪽만 바꾸면 서버 이동 판정이 위치를 되돌리고 다른 사람 화면에서 몸이 이동 방향을 본다):
  - `MaxWalkSpeed` → `min(ZoomMaxWalkSpeed 230, 평소)`. 줌 중에 다른 시스템이 값을 바꾸면 그 값을 새 기준으로 삼고 떼면 그 값으로 둔다(`FGrimZoomSpeedOverride`).
  - `bOrientRotationToMovement` 끔 · `bUseControllerDesiredRotation` 켬 → 몸이 조준(컨트롤) 방향을 본다. 떼면 되돌린다(`FGrimZoomFlagOverride`).
  - 캐릭터의 「시전 때 몸 돌리기」(`FaceAimForCast`)도 `bOrientRotationToMovement` 를 잠깐 껐다 되돌린다. 겹쳐도 꼬이지 않게: 줌 중에 누가 값을 바꾸면 그것을 되돌릴 값으로 기억하고 다시 줌 값을 넣는다. 떼고 나서 `ZoomRestoreGuardSeconds`(0.6초 — 몸 돌리기 0.1 + 0.4초보다 길게) 끝에 값이 줌 값(끔)으로 돌아가 있으면(줌 중에 시작한 몸 돌리기가 줌 값을 기억했다가 끝나며 넣은 것) 한 번 바로잡는다.
- **`State.Aiming`**(`GrimMagicFXTags`) — 줌 동안 폰의 ASC(플레이어 스테이트)에 루스 태그 1개. 서버는 `TagOnly` 복제(모두에게 — 다른 사람 화면의 그리모어), 소유 클라이언트는 바로 붙인다(서버 복제가 같은 값으로 덮는다). 그리모어가 탈것 위에서도 떠오르는 판정(Q25)이 읽는다.
- **임시 화면 표시**(디버그 캔버스 `UDebugDrawService` "Game", 출시 빌드엔 안 그려짐): 화면 가운데 흰 **원 조준점**(반지름 `ZoomReticleRadius` 9px · 세로 1080 기준), 조준점 아래 대상에 **흰 링**(`ZoomHoverRingRadius` 26px) + 그 아래 **속성 상태 글자**(`ZoomStateLabels` — 기본 `State.Wet` 「젖음」 · `State.Burning` 「불붙음」 · `State.Charred` 「다 탐」, `UGrimElementalStatics::GetStateIntensity` 가 `ZoomStateMinIntensity` 0.05 넘는 것만 「·」로 잇는다). 줌 중에는 평소 대상 표식(속성색 링)을 그리지 않는다. 투명도는 카메라 보간을 따른다. 정식은 하얀 외곽선 — HUD 작업 때 `OnTargetChanged` · `IsZoomAiming` · `GetZoomBlendAlpha` 를 읽는다.

### 카메라 자기 숨김 {#camera-self-hide}

> 12-11 갈래 R(메인 결정). 벽을 등지면 스프링암 충돌이 카메라를 피벗(캡슐 가운데 — 바닥 위 98 cm, 허리 높이)까지 당겨 화면이 허리주머니 · 옷자락 속이 된다 — 신전 영상 판 3 에서 E1 남서 구석(벽에서 42 cm)에 선 봇. 사람도 똑같이 겪고, 탑 안 · 좁은 길 어디서나.

- **무엇**: 카메라가 캡슐 겉면에서 `HideBelowCm`(55) 안이면 **내 화면에서만** 내 몸을 숨기고, `ShowAboveCm`(70) 밖으로 나가야 다시 보인다(문턱 둘 — 깜빡임 막기). 평소 구도(붐 오른쪽 55 · 위 65 · 뒤 270)와 피벗은 그대로.
- **어떻게**: `UGrimCameraSelfHideComponent`(`Character/GrimCameraSelfHide.h`, 캐릭터 하위 객체 `CameraSelfHide`)가 `TG_PostUpdateWork` 틱에서 카메라 매니저 자리 ↔ 캡슐 거리(`FGrimCameraSelfHideMath::DistanceToCapsule`)로 판정(`ShouldHide`). 로컬 컨트롤러가 이 캐릭터를 시야 대상으로 볼 때만 — 관전 · 다른 시야 대상이면 숨기지 않고 되돌린다.
- **숨기는 것**: 캐릭터와 붙은 액터(완드 · 그리모어 — `Owner` 가 캐릭터) 의 모든 `UMeshComponent` 에 `OwnerNoSee` 를 켠다. 숨긴 동안 새로 붙은 메시(꾸밈 조각 바꿈 · 완드 꺼냄)도 틱마다 더한다. 이 컴포넌트가 켠 것만 되돌린다. 서버 · 다른 플레이어 화면은 그대로(복제 없음 · 꾸밈).
- **그림자는 남긴다**: `OwnerNoSee` 만 켜면 내 화면에서 그림자도 같이 사라졌다(12-11 테라스 `temple_camshadow_*` 그림). 그림자를 드리우던 메시(`CastShadow`)에 `bCastHiddenShadow` 를 같이 켜고 되돌릴 때 끈다 — 엔진 `FPrimitiveSceneProxy::IsShadowCast` 에서 이 값이 OwnerNoSee 보다 앞선다. 몸 없이 그림자만 남는 쪽이 덜 어색하다(메인 결정 12-11).
- **다른 카메라와**: 줌인 조준(붐 160)은 겉면 약 120 cm 라 문턱 밖, 탑승은 붐이 더 길다. 숨김 판정은 카메라 매니저의 실제 자리라 줌 · 탑승 · 쓰러짐 연출이 붐을 바꿔도 그대로 따른다.
- **수치**: `Config/DefaultGame.ini` 의 `[/Script/Grimoire.GrimCameraSettings]`(`bSelfHide` · `HideBelowCm` · `ShowAboveCm`). 바뀔 때 로그 `카메라 자기 숨김 켬/끔 (캡슐 겉면 N cm)`. 콘솔 `Grim.Camera.SelfHide`(개발 빌드): -1 = ini 대로, 0 = 끔, 1 = 켬, 2 = 거리와 상관없이 늘 숨김(밝은 곳에서 그림자 확인).
- **테스트**: `Grimoire.Character.CameraSelfHide`(겉면 거리 · 평소 · 줌 구도는 숨기지 않음 · 문턱 둘 · 문턱을 거꾸로 적어도 깜빡이지 않음). 화면 [QA-CHR-026](../qa/character).

### 수치 (`UGrimTargetingSettings`)

| 항목 | 기본 | 뜻 |
|---|---|---|
| `SelectionInterval` | 0.05초 | 선정 간격 |
| `ConeHalfAngleDegrees` · `CurrentTargetExtraHalfAngleDegrees` | 25° · 5° | 원뿔 반각, 지금 대상 여유 |
| `DefaultSelectionRange` | 2500cm | 마법이 없을 때 거리 |
| `MaxCandidates` · `MaxVisibilityTraces` | 32 · 8 | 후보 상한, 시야 트레이스 상한 |
| `OcclusionGraceSeconds` | 0.3초 | 소프트 대상 가림 허용 |
| `Weights` | Center 1 · Distance 0.5 · Kind 1 · Keep 0.3 · 적 1 · 생물 0.4 · 반응 사물 0.5 · 사물 0.1 | 점수 |
| `bEnemiesBeforeObjects` | 켬 | 보이는 적 우선(조준점 각 밖) |
| `AimPriorityHalfAngleDegrees` · `AimPriorityKeepDegrees` · `AimPriorityActorTag` | 9° · 2° · `Grim.Target.Puzzle` | [조준점 우선](#aim-priority) 각(0 = 끔, 예전 동작) · 지금 대상 덤 · 퍼즐 표적 액터 태그 |
| `bAimPriorityUseApparentRadius` · `AimPriorityRadiusMaxCm` | 켬 · 100 cm | 조준점 각에서 표적의 겉보기 반지름 각을 뺌(가까운 큰 표적이 한 줄 뒤에 지지 않게) · 그 반지름 상한 |
| `LockedMaxRange` · `LockedOcclusionGraceSeconds` | 3000cm · 1초 | 고정 해제 조건 |
| `LockCamera*` | 속도 8 · 피치 −5° · −60°~40° | 고정 카메라 |
| `LockSwitch*` | 문턱 6 · 쉼 0.2초 · 쿨다운 0.35초 · 60° | 옆 대상 넘기기 |
| `Marker*` · `ElementColors` | 반지름 20cm + 거리 × 0.012, 고정 × 1.4. 물 `#3A7BD5` · 불 `#E0582B` · 바람 `#7CC9A6` | 임시 표식 |
| `bZoomAimToggleByDefault` · `ZoomLookSensitivityScale` | 끔(누르는 동안) · 0.6 | 줌 옵션 기본값 |
| `ZoomBlendSeconds` | 0.2초 | 카메라 당기기 · 되돌리기 |
| `ZoomTargetArmLength` · `ZoomSocketOffset` · `ZoomFieldOfView` | 160cm · (0, 55, 50) · 65° | 줌 카메라 |
| `ZoomMaxWalkSpeed` | 230cm/s | 줌 중 이동 속력 상한 |
| `ZoomRestoreGuardSeconds` | 0.6초 | 떼고 난 뒤 몸 방향 감시 |
| `ZoomReticleRadius` · `ZoomReticleThickness` · `ZoomHoverRingRadius` | 9px · 1.5 · 26px | 임시 조준점 · 대상 링 |
| `ZoomStateMinIntensity` · `ZoomStateLabels` | 0.05 · 젖음 · 불붙음 · 다 탐 | 상태 글자 |

### 콘솔 (개발 빌드)

`Grim.Targeting.SoftLock <0|1>` · `Grim.Targeting.Reference <Camera|Movement>` · `Grim.Targeting.Lock`(토글) · `Grim.Targeting.Look <요> <피치>`(시점 입력 한 번 — 넘기기 확인) · `Grim.Targeting.Zoom <0|1>`(입력 방식 무시하고 줌 켜기/끄기) · `Grim.Targeting.ZoomToggle <0|1>`(누르기/토글 옵션) · `Grim.Targeting.DumpServer`(서버에서 원격 플레이어 컨트롤러까지) · `Grim.Targeting.DumpAimingTags`(이 기계가 보는 모든 폰의 `State.Aiming` — 복제 확인) · `Grim.Targeting.Dump`(상태 + 줌 · 스프링암 · 시야각 · 걷기 속력 · 몸 방향 · `State.Aiming` + `GetCurrentAim` 결과) · `Grim.Targeting.SpawnDummy [앞cm] [오른쪽cm] [종류]` · 변수 `Grim.Targeting.Debug 1`(후보 · 점수 그리기). 끝에 지연(초)을 붙이면 헤드리스 `-ExecCmds` 에서도 쓸 수 있다.

### 멀티 · 성능

- 선정은 각 클라이언트가 자기 화면 기준으로 한다. 서버는 시전 때 검증만 한다. 조준 컴포넌트는 복제하지 않는다.
- 줌 상태만 컨트롤러 RPC(`Server_SetZoomAiming`, Reliable)로 서버에 간다 — 서버는 그 플레이어 폰의 걷기 속력 · 몸 방향 · `State.Aiming` 을 맞추고, 카메라는 건드리지 않는다. 줌 중 트레이스는 로컬에서 프레임마다 한 번.
- 후보 상한 32, 시야 트레이스는 점수 상위 8개만, 선정은 0.05초마다(카메라 추적 · 표식만 매 프레임).
- 사물은 `IGrimTargetable` 을 구현하되 휴면 상태를 깨우지 않는다(바운드 · 상태 조회만).

### 아직 없는 것

- 줌인 조준의 정식 표시(대상 하얀 외곽선 · 조준점 위젯) — HUD 작업 때. 지금은 디버그 캔버스.
- (들어옴) 줌 중 「유도 없이 조준점으로 곧게」 — 마법 쪽 `UGrimSpellAbility::FollowsTarget` 이 `Mode = Zoom` 이면 대상을 따라가지 않는다([시전 흐름](#시전-흐름) 4, 테스트 `Grimoire.Magic.Delivery.ZoomAim`).
- 「나를 노리는 적 가산」 — 적 AI 가 생기면 종류 가중에 더한다.
- 정식 대상 표식 위젯 · 선정 기준(`Camera` / `Movement`) 옵션 저장. (소프트 락온 끄기 · 줌 토글 · 줌 감도는 플레이어 옵션에 들어왔다.)

### 테스트

- 순수 계산은 자동화 테스트 `Grimoire.Targeting.*` — `Cone` · `Score` · `Priority.Category` · `Priority.SortAndCap` · `Occlusion` · `Lock.Switch` · `Lock.Flick`, 줌인 조준 `Zoom.Mode` · `Zoom.Input`(누르기 · 토글 · 취소) · `Zoom.Blend`(0.2초 보간 · 중간에 되돌리기) · `Zoom.Speed`(감속 · 다른 시스템의 기준 변경) · `Zoom.Orient`(몸 방향 되돌리기 · 시전 몸 돌리기와 겹침).

## UI

> **M2 갈래 G** — 코드 `Source/Grimoire/UI/`. 위젯 트리는 C++ 가 짠다(WBP 없음 — 헤드리스로 만들 바이너리가 없고, 리뷰가 텍스트 diff). 모양을 다듬을 때는 이 클래스를 부모로 WBP 를 만들어도 된다.

| 클래스 | 하는 일 |
|---|---|
| `UGrimUISubsystem` | `ULocalPlayerSubsystem`. 0.25초마다 로컬 컨트롤러가 바뀌었는지 보고, 바뀌면 HUD 를 띄우고 **Enhanced Input 에 `IMC_UI` 를 더하고 자기 입력 컴포넌트를 컨트롤러 입력 스택에 올린다** — 컨트롤러 · 캐릭터 파일을 고치지 않는다. 그리지 못하는 프로세스(`-nullrhi` · 전용 서버)는 위젯을 만들지 않는다 |
| `UGrimHUDWidget` | 왼쪽 아래: 서클 · 호칭 + 막대들. 가운데 아래: **기본 공격 자리(R26 — 연타 「n/4」)** + **지금 세트의 단축 슬롯 4칸**(키 글자 · 속성색 · 패드 세트 활성 테두리 · 쿨다운 막과 초 · 숙련도 등급 글자, S 는 금색). 위: 알림(등급 오름 · 배움 · 스킬북 · 승급). 가운데 아래 위: 스킬북 곁이면 안내(배운다 / 숙련도 / 이미 통달 / 서클 모자람) |
| `UGrimGrimoireWidget` | 그리모어 화면 — 탭 넷. 머리: 서클 · 호칭 · 최대 마나 + 다음 서클 자격 한 줄(「다음 2서클 자격 — 숙련도 C 이상 마법 1/2 · 그중 지금 1서클 마법 1/1 ✓ · 자격이 모자라다」). **마법**: 완드 보정(마나 절약 · 시전 속도), 단축 슬롯 배치(세트 버튼 → 마법 줄 누르기 → 칸 누르기, 같은 마법 칸을 누르면 비움 — 서클이 열지 않은 세트 버튼은 흐리고 눌리지 않음), 속성 필터(전체 + 설정의 속성), 목록(숙련도 없는 항목 「기본」 → 서클별 머리 「1서클 — 견습」 → 배운 순서). 줄마다 속성색 띠 · 이름 · 속성 · 서클 · 등급 글자(없으면 「—」) · 등급 이름 · 다음 등급 막대 · 경험 · 실제 마나/쿨타임(완드 · 숙련도 반영) · 「지금 마법」. S 는 금테. 줄을 누르면 그 마법을 고른다(`Server_SelectSpell`). **성장 트리**: `UGrimSkillTreeWidget`(`Source/Grimoire/UI/GrimSkillTreeWidget.h` — [성장](./progression)). **도감**: 빈 자리(다음 묶음). **서클**(Q122, 글만): 지금 서클 · 다음 서클이 주는 것(① 수치 보정 — 격 차이 위력 · 마나, 1서클 마법이 받는 값, 각인 최고 단계 ② 해금 — 슬롯 세트 · 동시 유지 · 장비 등급 · 계약 생물 서클 · 데리고 다님 · 보관함 칸 · 열리는 곳), 승급 자격(조건마다 지금/필요 · 시험 과제), 봉인된 책 목록 |
| `UGrimIdButton` | 자기 번호를 알리는 버튼(목록 · 필터 · 탭 · 슬롯) |
| `FGrimUIMath` | 순수 계산: 막대 비율 · 어트리뷰트 이름 나누기 · 쿨다운 비율/글 · 속성 필터 · 그리모어 순서 · 슬롯 배치 · 등급 글자 |
| `GrimUIData` | 어트리뷰트를 이름으로 찾기(`"Health"` · `"GrimVitalAttributeSet.Health"`) · 쿨다운 남은 초(쿨다운 태그 GE) · 속성색 · 위젯 만들기 도우미 |
| `UGrimUISettings` | `[/Script/Grimoire.GrimUISettings]` — 아래 |

- 막대(`VitalBars`): HP(Health/MaxHealth) · 마나(Mana/MaxMana) · 배고픔(Hunger/MaxHunger, 없으면 100) · 체온(BodyTemperature, 30~44°C) · 피곤함(Fatigue/MaxFatigue). **어트리뷰트를 이름으로 읽고 없으면 그 줄을 숨긴다**(1초마다 다시 찾는다) — 생존 갈래가 `Fatigue` 를 만들면 저절로 나타난다. 생존 값은 읽기만 한다.
- 기존 생존 디버그 글(`grim.Survival.ShowDebug`)은 지우지 않았다. HUD 를 띄우면 `bHideSurvivalDebugWithHUD` 로 0 으로 바꾸고, 콘솔 `grim.Survival.ShowDebug 1` 로 다시 켠다.
- 단축 슬롯(호그와트 레거시 — 4칸 세트 여러 개): 데이터는 마법서 `SlotSpells`(세트 × 칸, 모두에게 복제) · `ActiveSlotSet`, 수는 `[/Script/Grimoire.GrimSpellbookSettings] SpellSlotsPerSet`(4) · `SpellSlotSets`(4 — 최대) · `bAutoAssignSlots`(새로 배운 마법을 열린 첫 빈 칸에). **열린 세트 수는 서클 표 `SlotSets`**(1서클 1 · 2서클 2 · 3서클 3 · 4서클+ 4, Q122) — `GetUnlockedSlotSets()`, 잠긴 세트에는 놓지도 바꾸지도 못하고 서클이 오르면 슬롯 없는 마법이 새 세트 빈 칸에 들어간다. 같은 마법은 한 칸에만. 서버 `AssignSlot` · `SetActiveSlotSet`, 클라이언트 `Server_AssignSlot` · `Server_SetActiveSlotSet`. 숙련도 없는 항목은 슬롯에 넣지 않고 HUD 의 기본 공격 자리에(`bSeparateBasicAttackSlot`).
  - **슬롯 바로 시전(1~4 키 · 패드 R2 + 얼굴 버튼)** · 패드 세트 고르기(R2 + 십자키)는 M2 갈래 K — [조작](#조작-q29). HUD 칸마다 키 글자(「1 · RT+Y」, 기본 공격 「좌클릭 · RT」), 패드 세트 활성 중엔 테두리가 밝고, 기본 공격 칸의 등급 자리에 연타 번째(「2/4」).
- 입력(`Content/Grimoire/UI`, `Scripts/UI/make_ui_input.py`, 호그와트 레거시 배치): `IA_ToggleGrimoire` = **T · 패드 십자키 →**(호그와트의 마법 배치 메뉴 자리 — R2 를 누른 채면 세트 고르기라 열지 않는다), `IA_SpellSet1~4` = F1~F4(패드 세트 고르기는 캐릭터의 `IMC_Spell`). 컨텍스트 `IMC_UI`(우선순위 1).
- 그리모어가 열리면 Game+UI 입력 · 마우스 커서 · 시점 고정(`SetIgnoreLookInput`), 키는 게임으로 계속 가서 같은 키로 닫는다. 왼손 책이 다가오는 연출(스펙 「제안」)은 연출 쪽 몫.
- 콘솔: `Grim.UI.HUD 0|1` · `Grim.UI.Grimoire [0|1]` · `Grim.UI.GrimoireTab <0~3>`(열고 그 탭 — 3 = 서클) · `Grim.UI.SlotSet <1부터>` · `Grim.UI.Level [0|1]`(레벨 · 경험 막대 단독 — [성장](./progression)).
- 테스트 `Grimoire.UI.*`: `BarFraction`(쿨다운 글 포함) · `AttributeName`(실제 ASC 에서 이름으로 찾기) · `ElementFilter` · `GrimoireOrder` · `SlotLayout` · `Settings`(ini 값).
- 아직 없는 것: 조준점 · 대상의 속성 상태 표시(「젖음」), 마법 아이콘(정의의 `Icon` 이 비어 이름 글자로), 도감 기록(반응 규칙을 발견하면 쓰기), 옵션 화면(조준 옵션은 메뉴 갈래의 `UGrimMenuSettingsPanel` 에 일부 — [월드 · 멀티플레이](./world-multiplayer)).

## M1 범위

불씨 · 물줄기 · 미풍 3개 마법, 완드 1종, 양초 · 모닥불 · 마른 풀 3개 사물, 반응 규칙표 11행, 상성 표. 서클 UI 는 숫자만.

아직 없는 것(M1 기준): 완드 정의 데이터 · 장착 해제. 그리모어 UI · 스킬북 · 서클 승급 · 숙련도는 M2 갈래 G 에서 들어왔다(위 각 절). 시전 동작 · 섬광 · 터짐 연출은 M1.5 갈래 C(MagicFX, `Source/Grimoire/MagicFX/`)가 큐 처리기로 붙였다([투사체 · 시전 감각](./spell-feel)).
