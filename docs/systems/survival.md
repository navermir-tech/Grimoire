# 생존 시스템

> 스펙: [생존](../spec/survival) (R03), [세계 · 환경](../spec/world) (R04)
>
> 상태: M2 구현됨(2026-11-06 코드 대조). 코드 `Source/Grimoire/Survival/`, 수치 `Config/DefaultGame.ini` `[/Script/Grimoire.GrimSurvivalSettings]`.

## 어트리뷰트

구현: `Source/Grimoire/Survival/GrimVitalAttributeSet.h` 의 `UGrimVitalAttributeSet` — ASC 에 부착, 플레이어 · 생물 공용. 마나는 `UGrimMagicAttributeSet`(Magic 시스템). PlayerState 를 고치지 않으려고 M2 어트리뷰트도 이 셋에 더했다.

| 어트리뷰트 | 범위 | 비고 |
|---|---|---|
| `Health` / `MaxHealth` | 0~Max, Max ≥ 1 | 0 → 쓰러짐(`Status.Downed`) → 사망 · 부활 |
| `Hunger` | 0~`MaxHunger`(100) | 100 = 배부름. 분당 감소 |
| `BodyTemperature` | 섭씨, `MinBodyTemperature`~`MaxBodyTemperature`(25~45) | **보이는 게이지**. 판정은 모자람 등급(아래) |
| `Fatigue` | 0~`MaxFatigue`(100) | 0 = 쌩쌩. 깨어 있으면 증가, 밤 ×1.5 |
| `HeatResist` · `ColdResist` | 제한 없음(음수 가능) | 음식 버프 · 스킬 트리 보너스(`Source/Grimoire/Progression/GrimProgressionEffects.h`) · 시험 GE 가 더한다(장비 · 인챈트는 나중). 정수처럼 쓴다 |
| `DiseaseResist` | 0~100 | 질병 확률 × (1 − 값/100) |
| `MoveSpeedScale` · `CastSpeedScale` · `ManaCostScale` | ≥ 0, 기본 1 | 패널티 GE 가 곱한다. 이동은 생존 컴포넌트가 폰에 반영, 시전 시간(`CastSpeedScale` — 시전 시간이 있는 마법만, 쿨다운엔 걸리지 않는다, Q166) · 마나 소모는 **마법 쪽이 읽는다** |

- 클램프는 `PreAttributeBaseChange` · `PreAttributeChange` 에서, 범위는 설정에서 읽는다.
- 초기값(`InitialMaxHealth` · `InitialHunger` · `InitialBodyTemperature` · 피곤함 0 · `InitialDiseaseResist`)은 서버가 PlayerState 마다 **한 번** 넣는다(폰이 바뀌어도 유지).

생물은 `Hunger`, `Fatigue` 만 쓴다(일꾼 관리용). 생물의 체온은 종의 적응 기후로 단순화(▢).

## 설정 `UGrimSurvivalSettings`

구현: `Source/Grimoire/Survival/GrimSurvivalSettings.h`, 계산 `Source/Grimoire/Survival/GrimSurvivalModel.h`.

`DefaultGame.ini` 의 `[/Script/Grimoire.GrimSurvivalSettings]` 에 묶음마다 한 줄 — `Tuning` · `Climate` · `Fatigue` · `Disease` · `Sleep` · `Downed` · `Bleeding`(+ `+BleedSources` 줄들). 순수 계산 `FGrimSurvivalModel` 과 테스트는 이것을 모은 `FGrimSurvivalRules` 를 받는다(`UGrimSurvivalSettings::GetRules()`). 기본값:

| 묶음 · 항목 | 값 | 뜻 |
|---|---|---|
| `Tuning.TickIntervalSeconds` | 1 | 생존 틱 간격 |
| `Tuning.HungerDrainPerMinute` · `HungryThreshold` | 1 · 20 | 가득 찬 배가 100분(약 이틀) 간다. 20 미만 = 배고픔 |
| `Tuning.HealthRegenPerSecond` · `HealthRegenBonusCap` | 0.5 · 0.5 | 배고프지 않고 피해가 없을 때. × (1 + 어트리뷰트 `HealthRegenBonus`, 상한 50 % — 들풀 반지 +10 %, Q163) |
| `Tuning.StarvingDamagePerSecond` · `ExposureDamagePerSecond` | 0.5 · 0.2 | 굶주림 · 체온 3단계(`.Severe`) 때 HP 감소 |
| `Tuning.NormalBodyTemperature` · `BodyTemperatureTimeConstantSeconds` | 37 · 120 | 게이지 목표 · 수렴(2분이면 차이가 37% 로) |
| `Tuning.HypothermiaThreshold` · `HyperthermiaThreshold` | 35 · 39 | 게이지 안전 범위 표시(HUD 색)만 — 판정은 등급 |
| `Tuning.HeatSourceRadius` | 600cm | 이 안에 `State.Burning` 액터가 있으면 「열원 근처」 |
| `Climate.WetCold` · `BurningHeat` · `NearHeatSourceCold` · `SwimmingHeat` | 1 · 2 · 2 · 1 | 개인 몫: 젖음 추위 +1, 불붙음 더위 +2, 열원 근처 추위 −2, 물속 더위 −1 |
| `Climate.BodyTemperaturePerDeficit` | 1.5 | 목표 체온 = 37 ∓ 1.5 × 모자람 |
| `Climate.ModerateDeficit` · `SevereDeficit` | 2 · 3 | 단계 경계 |
| `Climate.Chilly…Scale` · `Hypothermia…Scale` | 0.9 · 0.75 | 추위 1 · 2단계 이동 · `CastSpeedScale` 배율 — 「시전 느려짐」은 시전 시간이 있는 마법의 시전 시간만 늘린다(Q166, 쿨다운 그대로) |
| `Climate.WarmManaCostScale` · `HyperthermiaManaCostScale` | 1.15 · 1.35 | 더위 1 · 2단계 마나 소모 배율 |
| `Climate.ModerateFatigueRateScale` | 1.5 | 2단계 이상이면 피곤함이 빨리 쌓인다 |
| `Fatigue.GainPerMinute` · `NightGainScale` | 1.5 · 1.5 | 하루(낮 30분 + 밤 18분)를 꼬박 새면 약 85 |
| `Fatigue.TiredThreshold` · `TiredCastTimeScale` · `TiredCastTimeMinSeconds` | 50 · 1.3 · 0.25 | `Status.Tired`(지침, Q132) — 시전 시간 ≥ 0.25초인 마법만 시전 시간 ×1.3(즉발 · 쿨다운 그대로). 0.25초는 「시전 시간이 있는 마법」의 기준 하나 — 시전 속도(Q166)도 쓴다. Q165 확정 |
| `Fatigue.TiredMissChanceMin` · `TiredMissChanceMax` | 0.1 · 0.3 | 지침 빗나감 확률 — 피곤함 50 에서 10 %, 탈진 문턱으로 갈수록 30 % 쪽(곧게). Q165 확정 |
| `Fatigue.ExhaustedThreshold` · `ExhaustedMoveSpeedScale` | 80 · 0.7 | `Status.Exhausted`(탈진) — 지친 걸음 이동 ×0.7. 시전 차단은 마법 쪽 `MagicBlockingTags`(Q116) |
| `Fatigue.SleepRecoveryPerSecond` | 5 | 자는 동안 회복 |
| `+FatigueDrinks=(ItemId,FatigueRestore,DailyLimit)` | 깨움차 25 · 2 / 각성 강장제 50 · 1 | 피곤함을 푸는 음료(Q164) — 마시면 피곤함 −, 같은 게임 날짜에 제한 잔 수까지(아래 「피곤함」) |
| `Disease.RawFoodStomachChance` · `StomachDurationSeconds` · `StomachHungerDrainScale` | 0.3 · 180 · 2 | 배탈 |
| `Disease.ExposureSicknessSeconds` · `ExposureSicknessChance` | 300 · 1 | 체온 질병(R29 · Q115): 모자람 3(`Climate.SevereDeficit`) 이상이 5분 이어지면 추위 감기 · 더위 열병(확률 × (1 − 질병 저항)) |
| `Disease.ExposureRecoverySeconds` · `ColdManaRegenPenaltyPerSecond` | 300 · 1 | 감기 · 열병 낫는 시간(정상 체온일 때만 흐름 — Q190) · 감기 마나 회복 감소 |
| `Disease.FeverManaRegenPenaltyPerSecond` · `FeverFatigueRateScale` | 1 · 1.5 | 열병(Q190 확정): 마나 회복 감소 + 피곤함 가속 |
| `Sleep.SleepSkipRatio` | 1.0 | 서버 옵션 — 잠든 비율(1 = 전원). Q114(2026-11-18)로 남긴다 — 기본 1(`Grimoire.Survival.Sleep` 이 ini 값을 확인) |
| `Sleep.SkipFadeSeconds` · `SkippedHungerScale` · `WakeAfterDawn` | 3 · 0.5 · 0.005 | 건너뛰기 페이드 · 배고픔 · 깨는 시각(해돋이 + 하루 비율) |
| `Sleep.HostileBlockRadius` · `BedInteractRadius` · `BedInteractKey` | 1500 · 250 · F | 적 검사 · 침대 거리 · 눕기 키 |
| `Sleep.SleepingMoveSpeedScale` | 0 | 자는 동안 못 움직인다 |
| `Downed.DownedSeconds` · `DownedMoveSpeedScale` | 60 · 0.25 | 쓰러짐 지속 · 기어가기 |
| `Downed.ReviveHealthFraction` · `RespawnHealthFraction` · `RespawnMinHunger` | 0.3 · 0.5 · 30 | 일으킴 · 부활 HP, 부활 때 배고픔 바닥 |
| `Bleeding.DamagePerSecondPerWound` · `MaxWounds` · `WoundSeconds` | 0.5 · 3 · 60 | 출혈(Q295): 상처 하나당 초당 HP 감소 · 상처 수 상한 · 상처 하나가 저절로 멎는 시간(0 이하 = 저절로 안 멎음) — 아래 「출혈」 |
| `Bleeding.bBlocksHealthRegen` · `StopItemGroup` | True · `Bandage` | 피가 나는 동안 HP 자연 회복 멈춤 · 이 묶음(Items.csv `Groups`)의 아이템을 쓰면 출혈이 모두 멎는다(붕대) |
| `+BleedSources=(SpeciesId,AttackName,Chance)` | 검은 개 「그림자 물기」 0.25 · 재칼로프 「뿔 돌진」 0.2 · 맨드레이크 「뿌리 할퀴기」 0.1 | 출혈을 거는 생물 공격(종 ID + 공격 이름) · 피해가 들어갔을 때 확률 |

## 주기 효과 (서버 전용) — `UGrimSurvivalComponent`

구현: `Source/Grimoire/Survival/GrimSurvivalComponent.h` (PlayerState 의 기본 하위 객체), GE 는 `Source/Grimoire/Survival/GrimSurvivalTickEffect.h`.

- PlayerState 의 `OnAbilityActorInfoReady` 에서 서버가 초기값을 넣고 `TickIntervalSeconds` 타이머를 건다. 이동 배율 반영은 서버 · 클라이언트 모두.
- 틱마다 입력(HP · 배고픔 · 체온 · 피곤함 · 마나 · 등급 · 저항 · 밤 · 잠 · 쓰러짐 · 질병)을 모아 `FGrimSurvivalModel::ComputeTick` 으로 변화량을 구하고 **즉시 GE** 두 개로 적용한다(C++ CDO, 에셋 없음, SetByCaller 베이스 가산):
  - `UGrimSurvivalTickEffect` — `Survival.Health` · `Survival.Hunger` · `Survival.BodyTemperature`
  - `UGrimSurvivalExtraTickEffect` — `Survival.Fatigue` · `Survival.Mana`(감기). 0 이 아닐 때만.
- HP: 쓰러져 있으면 그대로. 굶주림(배고픔 0) · 체온 3단계 · 출혈(상처 수 — 입력 `BleedWounds`)이면 감소, 아니고 배고프지 않고 피가 안 나면 자연 회복(최대치까지). **전투가 끝난 뒤 1분** 동안 HP 회복 ×1.5 · 마나는 기본 회복(`ManaRegenPerSecond`)의 0.5배를 `Survival.Mana` 로 더한다(입력 `RecoveryScale` · `BaseManaRegenPerSecond` — 공용 전투 상태 `GetRecoveryScale`, Q339 ② — [전투 상태](./combat-state)).
- 상태 태그(`Survival/GrimSurvivalTags`, 복제 루스 태그 `TagOnly` — 모든 클라이언트가 본다):

| 태그 | 조건 |
|---|---|
| `Status.Hungry` · `Status.Starving` | 배고픔 < 20 · = 0 |
| `Status.Chilly` · `Status.Warm` | 추위 · 더위 모자람 1 |
| `Status.Hypothermia` · `Status.Hyperthermia` | 모자람 2 이상 |
| `Status.Hypothermia.Severe` · `Status.Hyperthermia.Severe` | 모자람 3 이상(위 태그와 함께) |
| `Status.Exhausted` | 피곤함 ≥ 80 — 탈진(달리기 · 마법 시전 불가, 지친 걸음). 기절 태그 `Status.Collapsed` 는 Q116 에서 지웠다 |
| `Status.Sleeping` · `Status.Downed` | 자는 중 · 쓰러짐 |
| `Status.Sick.Stomach` · `Status.Sick.Cold` | 질병 GE 가 준다(상위 `Status.Sick`) |

- **패널티 GE** `UGrimSurvivalPenaltyEffect`(무한, `MultiplyCompound` SetByCaller 3개): 상태 → `FGrimSurvivalModel::ComputeModifiers` → 이동 · 시전 · 마나 소모 배율. 배율이 바뀌면 떼고 새 값으로 붙인다(동시에 하나).
  - 추위 1 · 2단계: 이동 · 시전 ×0.9 · ×0.75 / 더위 1 · 2단계: 마나 소모 ×1.15 · ×1.35 / Exhausted: 시전 ×0.7 / 잠: 이동 ×0 / 쓰러짐: 이동 ×0.25.
  - 이동: 컴포넌트가 `MoveSpeedScale` 변화를 듣고 폰의 `MaxWalkSpeed` 를 **비율로** 바꾼다(서버 · 소유 클라이언트, 바닥 0.01). 다른 감속(줌 조준)도 비율이면 서로 덮어쓰지 않는다.
  - 시전 시간 · 마나 소모: Magic 이 읽는다 — `UGrimSpellAbility::GetCasterMultipliers`(`Source/Grimoire/Magic/GrimSpellAbility.cpp`)가 마나 비용 × `ManaCostScale`, `GetCasterCastSpeed` · `GetCastTime` 이 시전 시간이 있는 마법의 시전 시간 ÷ (`CastSpeedScale` × 완드 `CastSpeed`)(어트리뷰트 이름은 `UGrimSpellbookSettings` 의 `ManaCostScaleAttribute` · `CastSpeedScaleAttribute`). 쿨다운에는 걸리지 않는다 — 쿨다운을 줄이는 것은 숙련도뿐(Q166 — 2026-11-30 코드 고침).
- 마나 회복은 Magic 시스템 몫 — 회복 GE 가 `Status.Hungry` 태그를 보고 멈춘다(`Source/Grimoire/Magic/GrimMagicEffects.cpp`). 감기는 회복이 도는 동안(배고프지 않고 덜 찼을 때) 초당 `ColdManaRegenPenaltyPerSecond` 를 깎는다.

## 체온 모델 — 등급 방식 (M2)

스펙 「더위 · 추위 등급과 저항」. 게이지(섭씨)는 보이는 연출이고 판정은 정수 등급이라, 장비를 갈아입으면 바로 결과가 맞는다.

```
날씨 몫   World    = UGrimWeatherSubsystem::GetClimateExposure(Location)   // { Heat, Cold } 정수, 날씨 갈래가 속을 바꾼다
개인 몫   Personal = 젖음 추위 +1, 불붙음 더위 +2, 열원 근처 추위 −2, 물속 더위 −1
등급      Exposure = max(0, World + Personal)                               // 더위 · 추위 따로, 소유 클라이언트에 복제(HUD)
모자람    Deficit  = max(0, ceil(Exposure − Resist))                        // Resist = HeatResist · ColdResist 어트리뷰트
목표 체온 = 37 − Deficit.Cold × 1.5 + Deficit.Heat × 1.5                    // 25~45 로 자름
BodyTemp += (목표 − BodyTemp) × (1 − exp(−dt / 120초))                       // 틱 간격과 무관한 지수 수렴
```

- 날씨 몫은 기후 표(`Content/Grimoire/Data/ClimateRegions.csv`)의 지역 · 시간대 등급 + 날씨 가산이다([환경](./environment) 「등급」) — 초원은 낮 0 · 밤 추위 1(쌀쌀함), 더위 · 추위는 서로 깎인다. 비가 오면 야외 폰이 젖어 개인 몫 추위 +1 이 붙는다. 모닥불 옆이면 추위 −2.
- 열원: `OverlapMultiByObjectType`(모든 오브젝트 타입, 반경 `HeatSourceRadius`) → 액터의 `UGrimElementalStatics::GetStateIntensity(State.Burning) > 0`. **열원 액터는 질의 콜리전이 켜진 컴포넌트가 있어야 잡힌다.**
- 물속: `State.Swimming` 태그 또는 캐릭터 이동의 `IsSwimming`.
- 실내(지붕)면 날씨 몫을 뺀다 — `UGrimWeatherSubsystem::IsActorSheltered(Pawn)` 가 참이면 `GetClimateExposureBreakdown(Location).Sheltered`(지역 몫만), 아니면 `.Total`(`UGrimSurvivalComponent::GatherClimateExposure`).
- 저항: 장비(M4) 전에는 `UGrimClimateResistEffect`(무한, `Survival.Resist.Heat` · `.Cold` 가산)로 확인한다 — 콘솔 `grim.Survival.Resist <더위> <추위>`. 지금 실제로 더하는 것은 음식 버프(`UGrimFoodBuffEffect`)와 스킬 트리 보너스. 장비 · 인챈트 · 「온기」 버프도 같은 모양의 GE(나중).
- 화면에는 「추위 +3 · 내 저항 +2」 — `GetClimateExposure()` 와 `ColdResist` 어트리뷰트를 UI 가 읽는다(`GetClimateDeficit()` 도 있다).
- 지역 표 · 날씨 가산은 날씨 갈래의 데이터(`DT_ClimateExposure`), 개인 몫 · 패널티는 `UGrimSurvivalSettings.Climate`. 섭씨 기온은 작물 생장 · 얼음 · 녹기 같은 상호작용에 계속 쓴다.
- 불 마법으로 몸 데우기(「온기」 추위저항 +2 — R16)는 마법 쪽이 저항 GE 로(나중).

## 피곤함

- 깨어 있으면 분당 `GainPerMinute`, 밤 ×`NightGainScale`, 체온 2단계 이상 ×`ModerateFatigueRateScale`, 열병 ×`FeverFatigueRateScale`. 자는 동안 초당 `SleepRecoveryPerSecond` 회복, 쓰러져 있으면 그대로.
- `≥ 80 → Status.Exhausted` = **탈진**(R29 · Q116 확정 2026-11-08): 달리기 막힘(`AGrimPlayerCharacter::IsSprintBlocked`), 지친 걸음(이동 ×`ExhaustedMoveSpeedScale` 0.7 — 패널티 GE 의 `MoveSpeedScale`), **마법 시전 불가**. 100 이 되어도 **기절(강제 수면)은 없다** — 탈진 그대로 걷는다. 잠(침대 · 밤)만이 푼다.
- 시전 막힘(`[/Script/Grimoire.GrimSpellbookSettings]`): `Status.Sleeping` · `Status.Downed`(+ 건축 모드)는 `CastBlockingTags` — 마법 · 기본 공격 · 주먹질을 모두 막고 알리지 않는다. `Status.Exhausted` 는 `MagicBlockingTags` — **마법만** 막는다: 슬롯 마법은 실패 알림 「너무 지쳐 마법을 쓸 수 없다 — 잠을 자야 풀린다」(`EGrimCastFailReason::Exhausted`), 기본 공격 입력은 주먹질이 대신 나간다(마법이 아니므로 — 구현에서 정한 것).
- **지침** `Status.Tired`(50 이상 · 탈진 전, R29 · Q132 — 2026-11-18 구현): 이동 · 시전 속도 배율은 건드리지 않는다.
  - **시전 시간**: 시전 시간이 있는 마법만 늘어난다 — `UGrimSpellAbility::GetCastTime` = `FGrimSurvivalModel::ComputeTiredCastTime(정의의 CastWindup, 피곤함)`. `CastWindup` 이 `TiredCastTimeMinSeconds`(0.25초) 아래면 즉발로 보고 그대로(지금 마법은 모두 0.1초 이하라 즉발 — 어떤 마법이 시전 시간을 가질지는 Q285). 쿨다운은 그대로. 서버(발사 대기 `SplitLag`)와 시전자 클라이언트(가짜 볼트 시각)가 복제된 피곤함으로 같은 값을 쓴다. 완드 끝 섬광 큐는 아직 정의의 `CastWindup` 을 그대로 읽는다(즉발에는 차이 없음).
  - **빗나감**: 서버 `UGrimSpellAbility::ApplySpellHit` 가 맞는 판정 뒤 `RollTiredMiss` — 시전자 피곤함으로 `ComputeTiredMissChance`(50 에서 10 % → 탈진 문턱 쪽 30 %)를 굴린다. 대상이 생물 · 플레이어(ASC 가 있는 것)일 때만. 빗나가면 피해 · 속성 상태 · 숙련도 경험이 없고 `UGrimSpellbookComponent::ClientShowMiss`(시전자에게만, Unreliable)가 맞은 자리 위에 **「MISS」 피해 숫자**(`AGrimMissText` — 떠올라 1초에 줄며 사라지는 글, 빛을 받지 않는 `UnlitText` 머티리얼 — 기본 글 머티리얼은 불씨 터짐 빛에 하얗게 떠 뭉개졌다, 수치 `[/Script/Grimoire.GrimMagicSettings] MissText`)를 띄운다. 물줄기처럼 잦은 판정은 같은 자리 0.35초 안의 글을 건너뛴다. 사물(양초 · 풀 · 문 — ASC 없음)에 주는 속성 자극은 늘 된다(R16). 파크툼(계약 볼트 — 자기 판정)과 주먹질은 빗나가지 않는다. 조준 퍼짐은 쓰지 않는다.
  - 확인: `Grimoire.Survival.Tired`(문턱 · 확률 곡선 · 시전 시간), `Grimoire.Magic.Tired.Miss`(서버 굴림 · 「MISS」 글), `Grimoire.Magic.CastSpeed.Split`(지침 · 추위 · 성장 트리가 시전 시간에만 — 쿨다운 그대로), [QA-SUR-066 · 067](../qa/survival). 수치는 Q165 확정(2026-11-30).
- 옛 「탈진 시전 −30%」(`ExhaustedCastSpeedScale`)는 시전이 막히므로 지웠다. 바람 마법 「각성」은 나중.
- **피곤함을 푸는 음료**(Q53 · Q164 — 2026-11-30 구현): 피곤함은 잠 말고는 거점에서 만든 깨움차 · 각성 강장제로만 푼다(인챈트 · 장신구 · 마법은 안 됨) — [생존 — 피곤함을 푸는 법](../spec/survival#피곤함을-푸는-법-—-잠과-깨는-음료-q53).
  - **데이터**: 음료는 아이템 표의 음식 행(`WakeTea` · `WakeTonic` — Kind `Food`, 묶음 `Drink`, 배고픔 2 · 5)이고, 피곤함 회복 · 하루 제한은 `[/Script/Grimoire.GrimSurvivalSettings]` 의 `+FatigueDrinks=(ItemId,FatigueRestore,DailyLimit)` 줄(`FGrimFatigueDrink` — 깨움차 25 · 2잔, 강장제 50 · 1잔)에 둔다. 아이템 표에 열을 더하지 않은 까닭: 다른 갈래가 같은 표의 모든 줄을 고치고 있어 열을 더하면 합칠 때 줄마다 부딪힌다 — 생존 규칙(회복 · 하루 제한)은 생존 설정에 두는 편이 맞기도 하다. 만드는 길(깨움콩 · 볶은 깨움콩 · 꿀 · 조리법 · 작물)은 `Items.csv` · `Recipes.csv` · `Crops.csv` 에 줄로 더했다.
  - **마시기(서버)**: 가방 사용 → `UGrimInventoryComponent::EatFood` 가 `UGrimSurvivalSettings::FindFatigueDrink(아이템 ID)` 로 음료인지 보고 `UGrimSurvivalComponent::TryDrinkFatigueDrink` 를 먼저 부른다. 오늘 제한 안이면 피곤함 기본값을 `FatigueRestore` 만큼 깎고(0 아래로 안 감, 탈진 중에도) 한 잔을 적는다 → 보통 먹기(배고픔 · 아이템 하나 줄임) → 알림 `Drank`(Count = 오늘 몇 잔째) — 「깨움차 을(를) 마셨다 — 피곤함이 25 풀렸다(오늘 1/2잔)」. 제한에 걸리면 **아무것도 바꾸지 않고**(아이템 · 피곤함 그대로) 알림 `DailyLimitReached`(Count = 제한) — 「… 오늘 2잔을 다 마셨다 — 더 마셔도 듣지 않는다. 날이 바뀌면 다시 마실 수 있다(피곤함은 잠으로)」, 사용 결과 `CannotUse`. 지침 · 탈진 태그는 다음 생존 틱(1초)에 풀린다. 가방 설명에 「피곤함 -25 · 하루 2잔까지」.
  - **하루 기록**: `FGrimDailyUseLog`(`Survival/GrimSurvivalModel.h` — 게임 날짜 + 아이템 ID 별 잔 수). 날짜는 `UGrimTimeOfDaySubsystem::GetDayIndex`(누적 일수의 정수부 — **자정**에 바뀐다). 기록한 날짜와 오늘이 다르면 0 으로 보고, 다음에 적을 때 비운다 — 밤을 자서 건너뛰면 자정을 지나니 아침엔 다시 마신다. 서버만 들고(복제 안 함 — 알림이 잔 수를 알려 준다) 세이브 `Survival.Vitals` v3 에 남는다. 사람마다 따로.
  - 확인: `Grimoire.Survival.Drink.DailyLog`(순수 기록 · ini 값 · 아이템 · 조리법), `Grimoire.Survival.Drink.Use`(가방에서 마시기 · 제한 · 날짜 바뀜 · 세이브 v3 · v2 읽기), [QA-SUR-039 ~ 041](../qa/survival).

## 질병

- `UGrimDiseaseEffect`(시간은 SetByCaller `Survival.Disease.Duration`) 하위 클래스 3종. 이미 걸린 병은 다시 걸지 않는다. 배탈은 지속형(시간으로 낫는다), 감기 · 열병은 **무한** — 정상 체온에서만 흐르는 낫는 시간을 생존 컴포넌트가 센다(Q190, 아래).

| 질병 | 원인 | 효과 |
|---|---|---|
| 배탈 `UGrimDiseaseStomachEffect` → `Status.Sick.Stomach` | 날것 섭취(아이템 표 `DiseaseChance`, 기본 30% — 아래 「먹기」) | 배고픔 감소 ×2, 180초 |
| 감기 `UGrimDiseaseColdEffect` → `Status.Sick.Cold` | **추위 모자람 3 이상이 5분**(R29 · Q115 — 젖음은 추위 등급 +1 로만 거든다) | 마나 회복 −1/초. 정상 체온에서 300초면 낫는다(Q190). 「시전 가끔 끊김」은 태그만 — 마법 쪽이 읽는다 |
| 열병 `UGrimDiseaseFeverEffect` → `Status.Sick.Fever` | **더위 모자람 3 이상이 5분**(Q115) | 마나 회복 −1/초 + 피곤함 ×1.5(Q190 확정 — 체온 게이지 오름은 뺐다). 감기와 같은 규칙으로 낫는다 |

- 확률 × (1 − `DiseaseResist`/100). 원인 확률 · 지속은 `UGrimSurvivalSettings.Disease`.
- 체온 질병 시계(`FGrimSurvivalModel::AccumulateExposureSickness`): 추위 · 더위 따로 모자람 3 이상인 틱마다 쌓고, 5분을 채우면 굴린 뒤 처음부터. 3 아래로 내려가면 0. 예전 「젖은 채 추위 모자람 1 이상 60초마다 35 %」 규칙은 지웠다(Q115 — R29 에 없는 규칙). 그늘 더위 −1 은 넣지 않는다(Q115 — 물속 −1 만). 확인: `Grimoire.Survival.Disease`, [QA-SUR-004](../qa/survival).
- 치료: 해독 물약 · 들꽃차(아래), 신성 치료 **쿠라**(Q296 — 대상에게 `UGrimCureDiseaseEffect` 를 건다, [마법 — 쿠라](./magic#쿠라-—-아군-치료-q296)). 독 · 저주 정화(푸르가 4서클)는 나중.

### 감기 · 열병 — 정상 체온에서만 낫는다 (Q190 확정 · 구현 2026-11-30)

- **효과**: 감기 = 마나 회복 −`ColdManaRegenPenaltyPerSecond`. 열병 = 마나 회복 −`FeverManaRegenPenaltyPerSecond`(1) + 피곤함 ×`FeverFatigueRateScale`(1.5) — 둘 다 앓으면 마나 감소를 더한다. 옛 `FeverBodyTemperatureRise`(게이지 +1.5 ℃)는 지웠다 — 「정상 체온이면 낫는다」와 게이지가 어긋나 보이므로.
- **지속 → 낫는 시간**: 감기 · 열병 GE 는 **무한**으로 바꾸고, 낫는 시간은 `UGrimSurvivalComponent` 가 질병별로 센다(`ColdRecoveryLeft` · `FeverRecoveryLeft`, 읽기 `GetSicknessRecoveryLeft`). 서버 틱마다 `Deficit.Cold == 0 && Deficit.Heat == 0`(체온 정상)일 때만 `Dt` 만큼 줄이고, 0 이 되면 그 GE 를 지운다. 정상이 아니면 멈춘다(되돌리지 않음). 처음 값 = `Disease.ExposureRecoverySeconds`(300 — 예전 지속과 같다). 계산은 `FGrimSurvivalModel::TickSicknessRecovery` · `IsBodyTemperatureNormal`(순수 함수), 컴포넌트 `TickSicknessRecovery`(서버 틱 · 테스트), 다 나으면 로그 「… 이(가) 나았다 — 정상 체온에서 시간이 지났다」.
- 이미 앓는 병은 다시 걸지 않는다(`ApplyDisease` 가 태그가 있으면 그대로 둔다 — 낫는 시간도 그대로).
- **약**: 아이템 표 `bCuresDisease`(해독 물약 — 연금 솥)는 `CureAllDiseases()` 로 바로 낫는다. 들꽃차는 `[/Script/Grimoire.GrimSurvivalSettings] +SicknessRemedies=(ItemId="PetalTea",RecoverySeconds=150)` — 앓는 감기 · 열병의 남은 낫는 시간을 그만큼 줄인다(0 이 되면 낫는다, 앓지 않으면 먹기만) — `UGrimSurvivalComponent::ReduceSicknessRecovery`, 알림 `Remedied`(「감기 · 열병이 150초 빨리 낫는다」). 깨는 음료와 같은 길(먹기 → 생존 컴포넌트, 서버).
- **신성 치료**: `UGrimCureDiseaseEffect`(즉시 GE — `URemoveOtherGameplayEffectComponent` 로 `Status.Sick` 을 주는 GE 를 지운다) + 태그 `Effect.Cure.Disease`. 쿠라(Q296 — 2026-12-02 구현)가 정의의 `AllyEffects` 로 대상에게 이 GE 를 건다. `CureAllDiseases()` 도 이 GE 를 거는 것으로 바꿔 약 · 마법 · 콘솔이 한 길을 쓴다.
- **낫는 체온 기준은 지금대로**(Q289 확정 2026-12-02 「ㅇㅇ」 — 제안대로): 정상(추위 · 더위 모자람 둘 다 0)일 때만 흐르고, 쌀쌀함(모자람 1)만 돼도 멈춘다. 코드 변경 없음.
- **세이브**: `Survival.Vitals` 의 감기 · 열병 「남은 초」 칸을 그대로 쓰되 뜻이 「남은 낫는 시간」으로 바뀐다(예전 세이브의 남은 지속을 그대로 남은 낫는 시간으로 읽는다 — 버전 그대로).
- 확인: `Grimoire.Survival.Disease`(순수 — 열병 효과 · 낫는 시간 멈춤 · 되돌리지 않음), `Grimoire.Survival.Effects`(감기 무한 · 치료 GE), `Grimoire.Survival.Sickness.Recovery`(컴포넌트 — 추운 데 안 나음 · 세이브 · 들꽃차 · 해독 물약 · 치료 GE · 정상 체온 5분), [QA-SUR-052](../qa/survival).
- 생물 공격 · 오염 지역 원인은 생물 · 지역 시스템이 `ApplyDisease` 를 부른다(나중).

## 출혈 (Q295 확정 · 구현 2026-12-02)

> 사용자 답(2026-12-02): 「붕대는 출혈이라는 디버프를 없애는데에 쓰자. 회복 물약이랑은 겹치지 않게.」 — 붕대의 즉시 HP +20 을 없애고, 새 디버프 「출혈」을 멎게 하는 데 쓴다. 세부(거는 생물 · 확률 · 저절로 멎는지)는 아래 **제안 기본값 그대로 확정**(2026-12-02, [Q367](../spec/decisions#q367) 「367 제안대로」)([스펙 — 출혈](../spec/survival#출혈-q295-확정-2026-12-02)).

- **상처 = GE 하나** `UGrimBleedingEffect`(`Survival/GrimSurvivalTickEffect.h`, 겹치지 않는 GE — 상처마다 따로): `Status.Bleeding` 을 준다, 시간은 SetByCaller `Survival.Bleeding.Duration` = `Bleeding.WoundSeconds`(60, 0 이하면 아주 긴 시간 — 저절로 안 멎음). 상처 수 = 이 GE 개수(`UGrimSurvivalComponent::GetBleedWounds` — 서버 · 소유 클라이언트. ASC 가 Mixed 라 다른 사람은 태그만 본다).
- **피해**: 생존 틱의 입력 `BleedWounds` → `FGrimSurvivalModel::ComputeTick` 이 상처마다 `DamagePerSecondPerWound`(0.5/초)를 굶주림 · 체온 피해에 더한다. 출혈 몫은 `MinHealth` 아래로 깎지 않는다 — 기본 0 = **출혈만으로도 쓰러질 수 있다**(1 로 두면 HP 1 에서 멈춘다, Q367 갈래). `bBlocksHealthRegen` 이면 피가 나는 동안 자연 회복이 멈춘다(피해가 0 이어도). 쓰러져 있으면 그대로(쓰러짐과 같은 규칙).
- **상처를 내는 곳**: `UGrimSurvivalComponent::AddBleedWound`(서버) — 쓰러졌거나 슈퍼치트면 안 낸다. 상처가 `MaxWounds`(3)면 가장 먼저 멎을 상처를 지우고 새로 낸다(상처 수 그대로, 시간만 다시). 생물 공격(`UGrimCreatureAttackAbility`)이 피해를 넣은 뒤 `TryBleedFromAttack(대상, 종 ID, 공격 이름)` — `+BleedSources` 에 있으면 그 확률로(대상이 플레이어일 때만 — 생존 컴포넌트가 있는 쪽. 생물 · 길들인 생물 · 젬냥은 출혈에 걸리지 않는다 — 기본값, Q367 갈래). 사냥꾼(칼 · 화살)은 무기가 생기면 표에 더한다.
- **멎게 하는 길** — 모두 `UGrimStopBleedingEffect`(즉시 GE, 에셋 태그 `Effect.Cure.Bleeding`, `Status.Bleeding` 을 주는 GE 를 지운다) 한 길:
  - **붕대**: 아이템 표에서 `Groups` 에 `Bleeding.StopItemGroup`(`Bandage`)이 든 물약 — `UGrimInventoryComponent::DrinkPotion` 이 묶음을 보고 `StopBleeding()`. **HP 는 채우지 않는다**(Items.csv `HealthRestore` 0 — 회복 물약과 겹치지 않게). 피가 안 나면 감지 않는다(아이템 그대로, 알림 `NotBleeding` 「피가 나지 않는다 — 붕대 은(는) 출혈을 멎게 할 때 쓴다」), 감으면 알림 `Bandaged`(「붕대 을(를) 감았다 — 피가 멎었다(상처 n)」). 쓰러진 사람은 못 감는다(물약과 같다). 가방 설명 「출혈을 모두 멎게 한다 — 사용하면 감는다(피가 날 때만)」.
  - **쿠라**(신성 3서클 — Q296): 정의의 `AllyEffects` 에 이 GE([마법 — 쿠라](./magic#쿠라-—-아군-치료-q296)).
  - **붕대와 쿠라의 차이**: 같은 일(출혈 모두 멎음)을 붕대는 **마나 · 서클 없이 누구나 · 싸게**(솜씨앗 3), 쿠라는 **신성 3서클 · 마나 25** 로 하되 HP 조금 · 질병까지 함께 · 멀리 있는 아군에게. 아이템 설명 · 가방 도움말에 「마나 · 서클 없이」를 적었다.
  - **저절로**: 상처마다 `WoundSeconds` 뒤. **쓰러지면** 모두 지운다(`EnterDowned` — 쓰러짐 시간이 따로 흐른다). 슈퍼치트면 틱마다 지운다.
  - 잠은 멎게 하지 않는다(피가 나면 맞은 지 얼마 안 된 때라 전투 중 — 어차피 못 잔다).
- **세이브**: 남기지 않는다(상처는 1분 안팎의 짧은 상태 — 다시 들어오면 멎어 있다).
- **화면**: HUD 막대 아래 상태 줄 「출혈 ×2」(`UGrimUISettings::StatusLine` — 태그 · 이름 · 색 · 개수를 셀 GE, 질병 「배탈 · 감기 · 열병」도 같은 줄. `UGrimHUDWidget::DescribeStatuses`). 생존 디버그 글 · 덤프에 `Bleeding` · `Wounds=n`.
- 콘솔: `grim.Survival.Bleed <n>`(상처 n 개, 0 = 모두 멎게 — 시험용).
- 확인: `Grimoire.Survival.Bleeding.Model`(순수 — 상처당 피해 · 굶주림과 더함 · 회복 멈춤 · ini 값), `Grimoire.Survival.Bleeding.Wounds`(컴포넌트 — 상처 3 상한 · 60초 · 생물 공격 표 · 붕대 · 멎게 하는 GE · HUD 줄), 혼자 `Scripts\Survival\check_sickness.ps1`, 2인 `Scripts\Survival\net_check_bleeding.ps1`, [QA-SUR](../qa/survival).

## 먹기 · 요리

아이템 · 가방은 [건축 시스템 — 인벤토리 · 아이템](./building#인벤토리-·-아이템)(M3 갈래 I, `Source/Grimoire/Items/`).

### 먹기 (서버 — `UGrimInventoryComponent::UseItem` → 음식)

- 배고픔 회복: 생존 틱 GE(`UGrimSurvivalTickEffect`, SetByCaller `Survival.Hunger` = 표의 `HungerRestore`) — 상한은 어트리뷰트 셋이 `MaxHunger` 로 자른다. 익힌 것이 날것보다 훨씬 많이 채운다(구운 고기 30 · 날고기 8).
- 날것(`bRaw`)이면 배탈 굴림: 표의 `DiseaseChance`(음수면 `Disease.RawFoodStomachChance` 30%) × (1 − `DiseaseResist`/100) → `ApplyDisease(Stomach)`. 굴림은 아이템 쪽이 하고 생존 쪽은 `ApplyDisease` 만 부른다(아이템마다 확률이 달라서 — `NotifyFoodEaten(bRaw)` 은 콘솔 `EatRaw` 용으로 남는다).
- 버프(`BuffSeconds` > 0): `UGrimFoodBuffEffect`(지속형, SetByCaller 시간 · 추위 · 더위 · 질병 저항, 태그 `Status.Buff.Food`). 새로 먹으면 전 버프를 떼고 다시 건다(겹치지 않음). 스튜 = 추위 저항 +1 · 5분.
- 하나 소모 → 퀘스트 `Food.Eaten` → 소유 클라이언트에 알림(「배탈이 났다!」).
- **물약**(Q231 — 종류 `Potion`, 연금 솥 `AGrimCauldron` 에서 달인다): 같은 길로 마신다(`DrinkPotion`). HP 회복은 같은 생존 틱 GE 의 SetByCaller `Survival.Health` = 표의 `HealthRestore`(최대 HP 로 자름), 버프는 음식 버프와 같은 GE(겹치지 않고 바꿔 건다 — 체온 물약을 마시면 스튜의 추위 저항이 빠진다. **한 칸 그대로**가 Q240 확정 2026-12-01 — 먹고 마시는 것만으로 다 챙기지 못하게 해 치유 · 정화 마법의 쓸모가 커지도록), `bCuresDisease` 면 `CureAllDiseases`(배탈 · 감기 · 열병). 쓰러져 있으면 마시지 못한다(일으키기는 아래 「쓰러짐」). 퀘스트 `Potion.Drunk`.

### 요리 (R16 — 불 자극)

- **바닥 · 불 위의 날것**(`AGrimItemPickup`, 표에 `CookResult`): 서버 타이머(`CookCheckInterval`)마다 열을 본다 —
  - 근처 불: 반경 `CookHeatRadius` 안 `State.Burning` 세기가 있는 사물(모닥불 · 아궁이 · 타는 풀. 양초 · 폰 · 픽업 제외)의 가장 센 세기.
  - 직접 불: 불 마법(투사체가 픽업에 맞음 → `IGrimElementalReceiver`)이 닿으면 `DirectFireHeatSeconds` 동안 그 세기(1~3)로. 물 · 흙 자극은 식힌다.
  - 진행 += 초 × (1 + (세기 − 1) × `ExtraCookRatePerIntensity`) — 바람으로 키운 불(세기 3)은 두 배 빠르다. 불이 없으면 멈추고 진행은 남는다(색이 결과 색으로 조금씩 바뀐다).
  - 진행 ≥ `CookSeconds` → `State.Cooked`(픽업이 세기 1 로 알림) → 같은 개수의 `CookResult` 로 바뀐다. 결과는 더 익지 않는다(태우기는 M4).
- **냄비**(`AGrimCookingPot`, 아궁이 위): 내용물이 레시피(`Recipes.csv`, Station = `CookingPot`)와 정확히 맞고 아래(`PotHeatRadius`)에 불이 있으면 같은 식으로 끓는다(레시피의 `CookSeconds`). 불이 꺼지면 멈춘다. 다 끓으면 재료가 사라지고 결과(스튜)가 냄비 앞(`OutputOffset`)에 픽업으로 놓이며 넣은 사람들에게 `Cooking.Completed`. 끓는 중에는 꺼낼 수 없다.
- 튜토리얼 6단계(15~18): 주방 → 플라미스로 아궁이(`Tut_Stove`) 불 → 지급(허브 · 소금 · 곡물이 가방에) → 냄비에 F(고기와 재료 — `Cooking.IngredientsAdded`) → 완성(`Cooking.Completed`) → 스튜 줍기 · 먹기(`Food.Eaten`).

## 잠 · 밤 건너뛰기

- **침낭은 아이템으로 바꾸는 것이 확정(Q297 「제안대로」 2026-12-02 — 다음 단계)**: 가방에서 꺼내 깔고 다시 걷는다 · 펼 때마다 닳는다, 튜토리얼에서 하나 주는 것도 그때. **지금은 건축 조각 그대로**(솜씨앗 8 · 재칼로프 털 1, 체력 50). 바꿀 때 눕는 자세 · 잠 카메라(곁잠 Q354 — `Survival/GrimSleepPose`)가 펼친 침낭에도 그대로 붙어야 한다.
- **`AGrimBed`**(`Source/Grimoire/Survival/GrimBed.h`, 침대 · 침낭 겸용 — `bBedroll` 이면 납작, 엔진 기본 큐브 임시). 「마법으로 상호작용」의 예외: 로컬 플레이어가 `BedInteractRadius` 안이면 침대가 머리 위에 `[F] Sleep` 을 띄우고, 컨트롤러의 키 상태(`WasInputKeyJustPressed(BedInteractKey)`)를 직접 읽어 생존 컴포넌트의 서버 RPC(`ServerRequestSleep(Bed)` · `ServerRequestWake`)를 부른다. 캐릭터 입력을 고치지 않으려는 임시 길 — 캐릭터 상호작용 키가 생기면 그쪽에서 같은 RPC 를 부른다.
- 서버 `StartSleeping`: 쓰러짐 · 이미 잠 · 거리(`BedInteractRadius` + 100) · **전투 중**(공용 전투 상태 `State.InCombat` — `EGrimSleepResult::InCombat`, 까닭 「가까이에 검은 개(9 m)」 · 「방금 싸웠다 — 조용히 n초 더」를 `ClientSleepResult(결과, 까닭)` 이 HUD 알림으로, Q339 ①) · 반경 `HostileBlockRadius` 안 적대(지금은 `IGrimTargetable` 종류 Enemy)를 보고 거부한다. 받아들이면 `Status.Sleeping`, 진행 중 능력 취소, 이동 ×0. **침대에서 자면 그 침대 옆(`RespawnOffset`)이 부활 지점**(생존 컴포넌트 = PlayerState 에 저장, 세이브에도 들어간다 — 아래 「세이브」). 결과는 `ClientSleepResult` → `OnSleepResult`.
- 자다가 적이 다가오거나 전투가 시작되면(맞음) 깬다. 낮잠은 피곤함이 0 이 되면 저절로 깬다.
- **`UGrimSleepSubsystem`**(`Source/Grimoire/Survival/GrimSleepSubsystem.h`, 서버): 1초마다 · 누가 눕거나 일어날 때 접속자(관전자 · 비활성 제외) 중 잠든 비율을 센다. `≥ SleepSkipRatio` 이고 밤이면 페이드 시작 — 소유 클라이언트에 `OnNightSkipFade(3초)`(화면 연출은 UI 몫), 서버 `OnNightSkipBegin`. 페이드 중 비율이 깨지면 취소(`OnNightSkipCancelled`). 끝나면 다시 확인하고:
  - 시각 → 해돋이 + `WakeAfterDawn`. `SetTimeOfDay` 가 날짜를 유지해서, 자정 전이면 하루 끝(0.9999)으로 갔다가 날짜가 바뀐 뒤 목표로 옮긴다(**날씨 갈래에 앞으로만 가는 `SkipTo` 요청** — 아직 없다, 코드 TODO).
  - 잠든 사람: `Fatigue = 0`, 배고픔 −(건너뛴 하루 비율 × 하루 길이(분) × `HungerDrainPerMinute` × `SkippedHungerScale`), 깨운다. `OnNightSkipped`.
- 다 못 채우면 잠든 사람만 자는 동안 피곤함이 풀린다.

### 잠 자세 · 잠 카메라 (Q354)

`UGrimSleepPoseSubsystem`(`Source/Grimoire/Survival/GrimSleepPose.h`, 틱 월드 서브시스템 — 젬냥 동행 세션이 새 파일로 더함, 기존 생존 파일은 고치지 않음). 복제되는 `Status.Sleeping` 태그만 보고 **모든 기기가 같은 자세**를 만든다(RPC 없음). 설정 `[/Script/Grimoire.GrimSleepPoseSettings]`.

- 누우면: 반경 `BedSearchRadius`(3 m) 안 가장 가까운 침대 · 침낭의 매트리스(바닥 면적이 가장 큰 메시) 위에 **몸 메시를 눕힌다** — 얼굴이 위, 머리가 베개 쪽(침대 +X), 몸 가운데가 매트리스 가운데(`BodyLength` 176), 등 높이 `BackLift`. 이동을 멈추고(`DisableMovement`, 이동 보간 끔), 몸에 붙은 액터(마법서 · 완드)를 숨긴다. 이동 보간 · 복제 보정이 메시 자리를 다시 쓸 수 있어 매 틱 덮는다.
- 서버는 캡슐을 매트리스 위로 옮기고, 깨면 눕기 전 선 자리로 돌린다. 침대 없이 그 자리에서 자면(개발 콘솔) 발밑 바닥에 앞을 머리 쪽으로 눕는다.
- **잠 카메라**(누운 사람의 기기만): 가슴 뼈(`ChestBone` `spine_05`)에서 위 `CameraHeight` 150 · 발 쪽 `CameraBack` 120 · 옆 `CameraSide` 70 에서 가슴을 비스듬히 내려다본다(FOV 70, 넘어가기 · 돌아오기 `CameraBlendSeconds` 0.8 초). 복제하지 않는 지역 카메라 액터 하나. **지금 게임은 3인칭만**이라 1인칭 분기(가슴 쪽 내려다보기)는 없다.
- **누운 자세는 임시**: 눕는 동작 애셋이 없어, 누운 동안 메시의 애님 인스턴스를 `UGrimSleepPoseAnimInstance`(그래프 없는 프록시)로 바꿔 끼운다 — 기준 자세(A 자세)에서 설정 `Bones` 의 뼈를 차례로 돌린다: 뼈마다 「그 뼈에서 자식 뼈로 가는 방향」(`Direction`, 마네킹 컴포넌트 공간 +X 왼쪽 · +Y 앞 · +Z 위)과 덧돌림(`Turn`). 지금은 두 팔을 몸 옆에(오른손은 가슴께) · 무릎 조금 굽힘 · 고개 조금 옆. 깨면 원래 애님 클래스(`ABP_GrimPlayer`)로 돌린다(새로 만들어진다 — 시전 쪽은 애님 인스턴스를 그때그때 찾는다). 눕는 동작이 생기면 그것으로 바꾼다.
- 젬냥 곁잠은 `GetChestTransform`(가슴 뼈 자리 · 머리 쪽 X)으로 가슴 위 자리를 묻는다([동행 「곁잠」](companion#곁잠-·-모닥불-—-연출만-q260-④)).
- 확인: `Scripts/Companion/shoot_gemew_rest.ps1 [-Night]` → `docs/public/qa/gemew-sleep-board.jpg`([QA](../qa/creatures)).

## 쓰러짐 · 죽음 · 부활

- `Health ≤ 0`(어트리뷰트 변화 · 틱) → `Status.Downed` `DownedSeconds`(60초), 진행 중 능력 취소, 이동 ×0.25, HP 회복 · 피해 멈춤. 남은 시간은 `GetDownedSecondsRemaining()`(복제).
- 그 안에 `Revive()` → MaxHealth × 0.3 으로 일어난다. 지금은 콘솔 `grim.Survival.Revive` — 동료의 빛 마법 치료가 생기면 그쪽이 부른다.
- 시간이 끝나면 사망(`OnDied` — 가방 일부 드롭은 M4. 가방 기초는 M3 에 들어갔다) → 부활: 마지막 침대 옆, 없으면 **탑 기숙사 침대 가운데 무작위**(Q242 확정 2026-12-01 — 서버 `AGrimGameMode::ChooseRespawnStart`: 태그 `TowerDorm<번호>` PlayerStart 가운데 `[/Script/Grimoire.GrimSpawnSettings] RespawnRoomNumbers`(비면 모두 — 지금 1 ~ 8 모두 기숙사 침대)에 든 것을 고르게 하나. 사람이 서 있는 방도 후보다 — 캡슐이 밀어낸다. `bRandomRespawnRoom=False` 면 처음 깬 방(엔진 StartSpot). 탑 방이 없는 맵(L_Tower · 샌드박스)은 `FindPlayerStart` — [튜토리얼 — 시작 자리](./tutorial#시작-자리-q230-·-q234)), 그것도 없으면 제자리. 로그 `[Server] 부활 자리: <컨트롤러> → <PlayerStart>(탑 방 n 무작위, 후보 방 n) at=<위치>`. **폰을 새로 만들지 않고 옮긴다**(PlayerState · 마법서 유지). HP = MaxHealth × 0.5, 체온 정상, 배고픔 최소 30. `OnRespawned`.
- 거점 핵 · 마법탑 부활 지점 고르기는 거점 시스템 뒤.

## 세이브

`UGrimSurvivalComponent` 가 `IGrimSaveParticipant`(`Source/Grimoire/Core/GrimSaveTypes.h`) — Player 범위 `Survival.Vitals` v3: HP · 최대 HP · 배고픔 · 체온 · 피곤함 · 질병 저항(기본값), 질병 남은 시간(배탈 · 감기 · 열병), 체온 질병 시계(추위 · 더위), 부활 지점, 피곤함 음료 하루 기록(v3 — 날짜 · 잔 수, Q164). v2(음료 기록 없음) · v1(열병 없음 · 젖은 채 추운 누적)도 읽는다 — 옛 누적은 뜻이 달라 버린다. 잠 · 쓰러짐은 저장하지 않는다(다시 들어오면 깨어 있다).

## 슈퍼치트

`GrimSuperCheat 1`(`Source/Grimoire/Core/Cheats/GrimSuperCheat.cpp`)이 HP · 마나 · 배고픔 · 체온 값을 고정하고, 생존 틱이 `Cheat.Super` 태그를 보고 나머지를 막는다: 등급 0(패널티 · 체온 태그 없음), 피곤함 0 으로, 질병 치료 · 새로 안 걸림, 쓰러짐 없음(쓰러져 있었으면 일으킴).

## 콘솔 (개발 빌드)

콘솔은 로컬에서 돌므로 친 플레이어의 생존 컴포넌트 `ServerDebugCommand` RPC 로 서버에서 적용한다(`Survival/GrimSurvivalDebug.cpp`). 대소문자는 가리지 않는다.

| 명령 | 뜻 |
|---|---|
| `grim.Survival.Sleep` · `grim.Survival.Wake` | 눕기(반경 안 침대, 없으면 그 자리) · 일어나기 |
| `grim.Survival.Fatigue <값>` | 피곤함 설정 |
| `grim.Survival.Down` · `grim.Survival.Revive` · `grim.Survival.Die` | HP 0(쓰러짐) · 일으키기 · 바로 사망 → 부활 |
| `grim.Survival.EatRaw` · `grim.Survival.Sick <0 배탈 / 1 감기 / 2 열병>` · `grim.Survival.Cure` | 질병 |
| `grim.Survival.Resist <더위> <추위>` | 시험용 저항 버프(0 0 이면 뗀다) |
| `grim.Survival.SpawnBed [1]` | 내 앞 1.5m 에 침대(1 = 침낭) — 맵 배치 전 시험용 |
| `grim.Survival.Dump` · `grim.Survival.At <초> <명령> [A] [B]` | 플레이어별 상태 로그 · 몇 초 뒤 명령(헤드리스 `-ExecCmds` 용, 명령 = `Dump` · `Sleep` · `Down` …) |
| `grim.Survival.ShowDebug 0` | 디버그 표시 끄기 |

## 디버그 표시

PlayerState 의 소유 로컬 플레이어 화면 왼쪽 위에 시각 · HP · 마나 · 배고픔 · 피곤함 · 체온 · 주변 기온 · 등급과 저항 · 배율 · 상태 태그 · 쓰러짐 남은 시간을 그린다(`UDebugDrawService` "Game" 채널, HUD 클래스 불필요). 엔진 디버그 글꼴에 한글이 없어 라벨은 영어. 정식 HUD 는 UI 시스템 몫.

## 범위

- M1: HP · 배고픔 · 체온(섭씨 식).
- M2(이 문서, 구현됨): 체온 등급 · 저항, 피곤함, 질병 2종, 잠 · 밤 건너뛰기, 쓰러짐 · 부활, 실내 판정 연결. 세이브(부활 지점 · 어트리뷰트)도 들어갔다.
- 아직 없음: 장비 저항(M4), 사망 시 가방 드롭(M4), 빛 마법 치료 · 일으킴, 약초 치료, 앞으로만 가는 `SkipTo`, 정식 침대 메시(엔진 기본 큐브).

### 테스트

`Source/Grimoire/Survival/Tests/` — `Grimoire.Survival.Climate.Exposure` · `.Climate.Status` · `.BodyTemperature.Converge` · `.BodyTemperature.Exposure` · `.Hunger` · `.Fatigue` · `.Penalty` · `.Disease` · `.Sleep` · `.AttributeClamp` · `.Effects`(빈 월드 ASC 로 GE 확인).

2인 헤드리스 확인: `Scripts/Survival/net_check_survival.ps1`(리슨 서버 + 클라이언트) — 호스트 침대 눕기 → 클라이언트 눕기로 전원 충족 → 밤 건너뜀, 클라이언트 저항 · 쓰러짐 · 일으킴, 호스트 사망 → 침대 옆 부활, 피곤함 패널티를 양쪽 덤프로 본다.

침대 없는 부활 2인(Q242): `Scripts/Survival/net_check_respawn.ps1` — L_OpenBeta 에서 호스트 · 클라이언트가 번갈아 다섯 번씩 죽고, 서버 「부활 자리」 로그(방 번호 · 위치)와 양쪽 생존 덤프 위치를 벽시계로 맞춰 본다(시간표 시계는 견주지 않는다 — 서버는 클라이언트 컨트롤러가 생기면 맵 로드 전에 둘로 센다). 고르기 자동화는 `Grimoire.Core.Spawn.TowerRoom` · `.GameMode`.
