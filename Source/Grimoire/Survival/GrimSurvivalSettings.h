#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "InputCoreTypes.h"
#include "GrimSurvivalSettings.generated.h"

/** 생존 기본 수치 (R03) — HP · 배고픔 · 체온 게이지. */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimSurvivalTuning
{
	GENERATED_BODY()

	// 초기값
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Initial")
	float InitialMaxHealth = 100.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Initial")
	float InitialHunger = 100.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Initial")
	float InitialBodyTemperature = 37.f;

	// 주기
	/** 생존 틱 간격(초). 이 간격마다 서버가 GE 로 배고픔 · HP · 체온 · 피곤함 변화를 적용한다. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Tick", meta = (ClampMin = "0.1"))
	float TickIntervalSeconds = 1.f;

	// 배고픔
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hunger")
	float MaxHunger = 100.f;

	/** 분당 감소량. 1 이면 가득 찬 배가 100분(하루 48분 기준 약 이틀) 간다. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hunger", meta = (ClampMin = "0"))
	float HungerDrainPerMinute = 1.f;

	/** 이 값 미만이면 Status.Hungry(HP 자연 회복 정지). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hunger")
	float HungryThreshold = 20.f;

	// HP
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Health", meta = (ClampMin = "0"))
	float HealthRegenPerSecond = 0.5f;

	/** HP 자연 회복 보너스(어트리뷰트 HealthRegenBonus)의 상한 — 0.5 = +50 %(인챈트 「생기」 상한과 같다, 장신구도 이 안에서 함께 센다 — Q163). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Health", meta = (ClampMin = "0"))
	float HealthRegenBonusCap = 0.5f;

	/** 배고픔 0(Status.Starving)일 때 초당 HP 감소. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Health", meta = (ClampMin = "0"))
	float StarvingDamagePerSecond = 0.5f;

	/** 체온 모자람 3 이상(.Severe)일 때 초당 HP 감소. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Health", meta = (ClampMin = "0"))
	float ExposureDamagePerSecond = 0.2f;

	// 체온 게이지 (판정은 등급 — FGrimClimateTuning)
	/** 모자람 0 일 때의 목표 체온. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BodyTemperature")
	float NormalBodyTemperature = 37.f;

	/** 수렴 시정수(초): 이만큼 지나면 목표와의 차이가 약 37% 로 준다. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BodyTemperature", meta = (ClampMin = "1"))
	float BodyTemperatureTimeConstantSeconds = 120.f;

	/** 어트리뷰트 클램프. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BodyTemperature")
	float MinBodyTemperature = 25.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BodyTemperature")
	float MaxBodyTemperature = 45.f;

	/** 게이지의 안전 범위 표시(HUD 색). 상태 판정은 모자람 등급으로 한다. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BodyTemperature")
	float HypothermiaThreshold = 35.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BodyTemperature")
	float HyperthermiaThreshold = 39.f;

	/** 이 반경(cm) 안의 State.Burning 액터가 열원이다(「열원 근처」 추위 감산). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BodyTemperature", meta = (ClampMin = "0"))
	float HeatSourceRadius = 600.f;
};

/**
 * 더위 · 추위 등급 (스펙 「체온 모델 — 더위 · 추위 등급과 저항」). 날씨 몫은 UGrimWeatherSubsystem::GetClimateExposure,
 * 개인 몫 · 모자람 → 목표 체온 · 패널티는 여기. (나중에 DT_ClimateExposure 로 옮길 수 있다.)
 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimClimateTuning
{
	GENERATED_BODY()

	// 개인 몫
	/** State.Wet 이면 추위 +. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Personal")
	int32 WetCold = 1;

	/** State.Burning(자기 몸)이면 더위 +. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Personal")
	int32 BurningHeat = 2;

	/** HeatSourceRadius 안에 불붙은 것이 있으면 추위 −. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Personal")
	int32 NearHeatSourceCold = 2;

	/** State.Swimming 이면 더위 −(물속). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Personal")
	int32 SwimmingHeat = 1;

	// 모자람 → 체온 · 단계
	/** 모자람 1 당 목표 체온 변화(℃). 목표 = 정상 − 추위 모자람 × 이 값 + 더위 모자람 × 이 값. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Deficit", meta = (ClampMin = "0"))
	float BodyTemperaturePerDeficit = 1.5f;

	/** 이 모자람부터 Status.Hypothermia / Hyperthermia(2단계). 그 아래(1 이상)는 Chilly / Warm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Deficit", meta = (ClampMin = "1"))
	int32 ModerateDeficit = 2;

	/** 이 모자람부터 .Severe(HP 감소). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Deficit", meta = (ClampMin = "1"))
	int32 SevereDeficit = 3;

	// 패널티 (배율 — 1 = 그대로)
	/** 추위 1단계: 이동 · 시전 속도 배율. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Penalty", meta = (ClampMin = "0"))
	float ChillyMoveSpeedScale = 0.9f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Penalty", meta = (ClampMin = "0"))
	float ChillyCastSpeedScale = 0.9f;

	/** 추위 2단계 이상. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Penalty", meta = (ClampMin = "0"))
	float HypothermiaMoveSpeedScale = 0.75f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Penalty", meta = (ClampMin = "0"))
	float HypothermiaCastSpeedScale = 0.75f;

	/** 더위 1단계: 마나 소모 배율. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Penalty", meta = (ClampMin = "0"))
	float WarmManaCostScale = 1.15f;

	/** 더위 2단계 이상. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Penalty", meta = (ClampMin = "0"))
	float HyperthermiaManaCostScale = 1.35f;

	/** 2단계 이상(어느 쪽이든)일 때 피곤함 증가 배율. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Penalty", meta = (ClampMin = "0"))
	float ModerateFatigueRateScale = 1.5f;
};

/** 피곤함 (R03). */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimFatigueTuning
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fatigue")
	float MaxFatigue = 100.f;

	/** 깨어 있을 때 분당 증가. 1.5 면 낮 30분 + 밤 18분(×1.5)을 꼬박 새면 약 85. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fatigue", meta = (ClampMin = "0"))
	float GainPerMinute = 1.5f;

	/** 밤에는 이 배율로 쌓인다. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fatigue", meta = (ClampMin = "0"))
	float NightGainScale = 1.5f;

	/** 이 값 이상(탈진 전까지)이면 Status.Tired 「지침」(Q132): 시전 시간이 있는 마법이 느려지고, 맞혀도 가끔 빗나간다(「MISS」). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fatigue")
	float TiredThreshold = 50.f;

	/** 지침: 시전 시간(정의의 CastWindup)에 곱한다. 쿨다운은 바꾸지 않는다(Q132). 수치 제안 ×1.3(Q165) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fatigue", meta = (ClampMin = "1"))
	float TiredCastTimeScale = 1.3f;

	/** 시전 시간이 이 값(초) 이상인 마법만 「시전 시간이 있는 마법」 — 그보다 짧은 시전 대기는 즉발로 보고 늘리지 않는다(Q132 · Q166) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fatigue", meta = (ClampMin = "0", Units = "s"))
	float TiredCastTimeMinSeconds = 0.25f;

	/** 지침 빗나감 확률: 피곤함 TiredThreshold 에서 Min, 탈진 문턱 바로 아래에서 Max 로 곧게(제안 10 % → 30 % — Q165) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fatigue", meta = (ClampMin = "0", ClampMax = "1"))
	float TiredMissChanceMin = 0.1f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fatigue", meta = (ClampMin = "0", ClampMax = "1"))
	float TiredMissChanceMax = 0.3f;

	/** 이 값 이상이면 Status.Exhausted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fatigue")
	float ExhaustedThreshold = 80.f;

	/** Exhausted(탈진) 이동 속도 배율 — 지친 걸음(R29 · Q116). 탈진은 달리기 불가 · 마법 시전 불가(시전 차단은 마법 쪽 MagicBlockingTags). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fatigue", meta = (ClampMin = "0"))
	float ExhaustedMoveSpeedScale = 0.7f;

	/** 자는 동안 초당 회복. 밤 건너뛰기는 한 번에 0 으로. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fatigue", meta = (ClampMin = "0"))
	float SleepRecoveryPerSecond = 5.f;
};

/** 질병 (R03 · R29) — 배탈 · 감기 · 열병. 배탈은 시간, 감기 · 열병은 정상 체온에서 시간(Q190). 약 · 신성 치료는 바로 낫게 한다. */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimDiseaseTuning
{
	GENERATED_BODY()

	/** 어트리뷰트 DiseaseResist(0~100) 초기값. 확률 × (1 − 저항/100). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Disease")
	float InitialDiseaseResist = 0.f;

	// 배탈 Status.Sick.Stomach — 날것 섭취
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stomach", meta = (ClampMin = "0", ClampMax = "1"))
	float RawFoodStomachChance = 0.3f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stomach", meta = (ClampMin = "0"))
	float StomachDurationSeconds = 180.f;

	/** 배탈 중 배고픔 감소 배율. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stomach", meta = (ClampMin = "0"))
	float StomachHungerDrainScale = 2.f;

	// 체온 질병(R29 · Q115): 모자람이 심한 단계(Climate.SevereDeficit, 3) 이상인 채로 이만큼 이어지면 — 추위는 감기, 더위는 열병.
	// 모자람이 그 아래로 내려가면 시계는 처음부터. 걸리면(또는 이미 앓고 있으면) 다시 처음부터 잰다.
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Exposure", meta = (ClampMin = "1", Units = "s"))
	float ExposureSicknessSeconds = 300.f;

	/** 시간이 차면 걸릴 확률(× (1 − 질병 저항/100)). 1 = 반드시 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Exposure", meta = (ClampMin = "0", ClampMax = "1"))
	float ExposureSicknessChance = 1.f;

	// 감기 · 열병(Q190): 정상 체온(추위 · 더위 모자람 둘 다 0)인 동안만 낫는 시간이 흐른다 — 그 밖에서는 멈춘다(되돌리지 않음).
	// 약(아이템 표 bCuresDisease)과 신성 치료(UGrimCureDiseaseEffect)는 바로 낫게 하고, SicknessRemedies 는 남은 시간을 줄인다.
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Exposure", meta = (ClampMin = "0", Units = "s"))
	float ExposureRecoverySeconds = 300.f;

	// 감기 Status.Sick.Cold — 오래 추움
	/** 감기 중 초당 마나 회복 감소(회복이 도는 동안만 — 배고프면 회복이 이미 멈춰 있다). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cold", meta = (ClampMin = "0"))
	float ColdManaRegenPenaltyPerSecond = 1.f;

	// 열병 Status.Sick.Fever — 오래 더움(Q190: 마나 회복 느려짐 + 피곤함 빨리)
	/** 열병 중 초당 마나 회복 감소(감기와 같은 방식 — 둘 다 앓으면 더한다) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fever", meta = (ClampMin = "0"))
	float FeverManaRegenPenaltyPerSecond = 1.f;

	/** 열병 중 피곤함이 쌓이는 배율 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fever", meta = (ClampMin = "1"))
	float FeverFatigueRateScale = 1.5f;
};

/**
 * 출혈(Q295) — 생물에게 물리 · 베이면 걸리는 디버프. 상처 하나 = UGrimBleedingEffect 하나(Status.Bleeding), 상처마다 HP 가 준다.
 * 붕대(아이템 묶음 StopItemGroup) · 신성 치료(쿠라 — UGrimStopBleedingEffect)가 모두 멎게 한다. 회복 물약과 겹치지 않게 HP 는 채우지 않는다.
 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimBleedingTuning
{
	GENERATED_BODY()

	/** 상처 하나당 초당 HP 감소 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bleeding", meta = (ClampMin = "0"))
	float DamagePerSecondPerWound = 0.5f;

	/** 한 번에 날 수 있는 상처 수. 넘으면 가장 오래된 상처를 새것으로 바꾼다(시간만 다시) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bleeding", meta = (ClampMin = "1", ClampMax = "10"))
	int32 MaxWounds = 3;

	/** 상처 하나가 저절로 멎는 시간(초). 0 이하 = 저절로 멎지 않는다(붕대 · 치료로만) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bleeding", meta = (Units = "s"))
	float WoundSeconds = 60.f;

	/** 출혈로는 HP 가 이 아래로 내려가지 않는다. 0 = 출혈만으로도 쓰러질 수 있다(기본), 1 = 1 에서 멈춘다(굶주림 · 체온 피해는 따로) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bleeding", meta = (ClampMin = "0"))
	float MinHealth = 0.f;

	/** 피가 나는 동안 HP 자연 회복이 멈추는가 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bleeding")
	bool bBlocksHealthRegen = true;

	/** 이 묶음(Items.csv Groups)의 아이템을 쓰면 출혈이 모두 멎는다 — 피가 안 나면 쓰지 않는다(아이템 그대로) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bleeding")
	FName StopItemGroup = TEXT("Bandage");
};

/** 출혈을 거는 공격 하나(Q295) — 종 ID + 공격 이름(종 데이터 FGrimCreatureAttack::AttackName) + 맞혔을 때 확률 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimBleedSource
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bleeding")
	FName SpeciesId;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bleeding")
	FName AttackName;

	/** 피해가 들어갔을 때 상처가 날 확률(0~1) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bleeding", meta = (ClampMin = "0", ClampMax = "1"))
	float Chance = 0.f;
};

/** 잠 · 밤 건너뛰기. */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimSleepTuning
{
	GENERATED_BODY()

	/** 서버 옵션(Q114): 접속자 중 잠든 비율이 이 값 이상이면 밤을 건너뛴다. 기본 1 = 전원(밤이 있다), 서버 주인만 낮춘다. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sleep", meta = (ClampMin = "0.01", ClampMax = "1"))
	float SleepSkipRatio = 1.f;

	/** 건너뛰기 전 페이드(초). 이벤트만 낸다 — 화면 연출은 UI 몫. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sleep", meta = (ClampMin = "0"))
	float SkipFadeSeconds = 3.f;

	/** 건너뛴 시간(실시간 환산 분) × 분당 배고픔 감소 × 이 값만큼 배고픔이 준다. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sleep", meta = (ClampMin = "0"))
	float SkippedHungerScale = 0.5f;

	/** 해 뜬 뒤 조금 지난 시각으로(하루 비율). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sleep", meta = (ClampMin = "0"))
	float WakeAfterDawn = 0.005f;

	/** 이 반경(cm) 안에 적대(IGrimTargetable 종류 Enemy)가 있으면 잘 수 없고, 자다가도 깬다. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sleep", meta = (ClampMin = "0"))
	float HostileBlockRadius = 1500.f;

	/** 침대 · 침낭과 이 거리(cm) 안이면 눕기 키가 뜬다. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sleep", meta = (ClampMin = "0"))
	float BedInteractRadius = 250.f;

	/** 침대 근처에서 누르는 키(눕기 · 일어나기). E · Q 는 마법 고르기라 F. 캐릭터 상호작용 키가 생기면 그쪽으로 옮긴다. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sleep")
	FKey BedInteractKey = EKeys::F;

	/** 자는 동안 · 기절 중 이동 속도 배율. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sleep", meta = (ClampMin = "0"))
	float SleepingMoveSpeedScale = 0.f;
};

/** 쓰러짐 · 죽음 · 부활 (스펙 「죽음」 제안). */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimDownedTuning
{
	GENERATED_BODY()

	/** HP 0 → Status.Downed 지속(초). 그 안에 일으키지 않으면 사망 → 부활. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Downed", meta = (ClampMin = "0"))
	float DownedSeconds = 60.f;

	/** 쓰러진 동안 이동(기어가기) 배율. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Downed", meta = (ClampMin = "0"))
	float DownedMoveSpeedScale = 0.25f;

	/** 동료가 일으키면 MaxHealth × 이 값. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Downed", meta = (ClampMin = "0.01", ClampMax = "1"))
	float ReviveHealthFraction = 0.3f;

	/** 부활하면 MaxHealth × 이 값. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Downed", meta = (ClampMin = "0.01", ClampMax = "1"))
	float RespawnHealthFraction = 0.5f;

	/** 부활 때 배고픔이 이보다 낮으면 여기까지 채운다(굶어 죽고 바로 또 죽지 않게). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Downed", meta = (ClampMin = "0"))
	float RespawnMinHunger = 30.f;
};

/** 순수 계산(FGrimSurvivalModel)과 테스트가 받는 수치 묶음. 설정의 각 줄을 모은 것. */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimSurvivalRules
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Survival")
	FGrimSurvivalTuning Vital;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Survival")
	FGrimClimateTuning Climate;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Survival")
	FGrimFatigueTuning Fatigue;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Survival")
	FGrimDiseaseTuning Disease;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Survival")
	FGrimSleepTuning Sleep;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Survival")
	FGrimDownedTuning Downed;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Survival")
	FGrimBleedingTuning Bleeding;
};

/**
 * 피곤함을 푸는 음료 하나(Q53 · Q164) — 아이템 표(Items.csv)의 음식 행을 아이템 ID 로 가리킨다.
 * 마시면 피곤함을 FatigueRestore 만큼 바로 푼다(탈진 중에도). 잠을 대신하지 못하게 같은 게임 날짜에 DailyLimit 잔까지 —
 * 넘으면 마시지 못하고(아이템이 그대로 남는다) 안내가 뜬다. 게임 날짜(Day n)가 바뀌면 처음으로.
 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimFatigueDrink
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drink")
	FName ItemId;

	/** 피곤함을 이만큼 푼다(0 아래로는 안 내려간다) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drink", meta = (ClampMin = "0"))
	float FatigueRestore = 0.f;

	/** 같은 게임 날짜에 마실 수 있는 잔 수(0 이하 = 제한 없음) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drink")
	int32 DailyLimit = 0;
};

/** 감기 · 열병을 빨리 낫게 하는 먹을거리(Q190 · Q202 — 들꽃차) — 먹으면 앓는 감기 · 열병의 남은 낫는 시간을 줄인다. */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimSicknessRemedy
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Remedy")
	FName ItemId;

	/** 남은 낫는 시간을 이만큼 줄인다(0 이 되면 낫는다) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Remedy", meta = (ClampMin = "0", Units = "s"))
	float RecoverySeconds = 0.f;
};

/** 생존 설정. 정본은 Config/DefaultGame.ini 의 [/Script/Grimoire.GrimSurvivalSettings] — 묶음마다 한 줄. */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Survival"))
class GRIMOIRE_API UGrimSurvivalSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	virtual FName GetCategoryName() const override { return TEXT("Grimoire"); }

	/** 설정 줄들을 한 묶음으로(값 복사). */
	FGrimSurvivalRules MakeRules() const;

	static FGrimSurvivalRules GetRules() { return GetDefault<UGrimSurvivalSettings>()->MakeRules(); }

	UPROPERTY(Config, EditAnywhere, Category = "Survival")
	FGrimSurvivalTuning Tuning;

	UPROPERTY(Config, EditAnywhere, Category = "Survival")
	FGrimClimateTuning Climate;

	UPROPERTY(Config, EditAnywhere, Category = "Survival")
	FGrimFatigueTuning Fatigue;

	UPROPERTY(Config, EditAnywhere, Category = "Survival")
	FGrimDiseaseTuning Disease;

	UPROPERTY(Config, EditAnywhere, Category = "Survival")
	FGrimSleepTuning Sleep;

	UPROPERTY(Config, EditAnywhere, Category = "Survival")
	FGrimDownedTuning Downed;

	/** 피곤함을 푸는 음료(Q164) — ini 에 +FatigueDrinks=(ItemId=…,FatigueRestore=…,DailyLimit=…) 한 줄씩 */
	UPROPERTY(Config, EditAnywhere, Category = "Survival")
	TArray<FGrimFatigueDrink> FatigueDrinks;

	/** 아이템 ID 로 음료를 찾는다(없으면 nullptr — 보통 음식). */
	const FGrimFatigueDrink* FindFatigueDrink(FName ItemId) const;

	/** 감기 · 열병 약(Q190) — ini 에 +SicknessRemedies=(ItemId=…,RecoverySeconds=…) 한 줄씩 */
	UPROPERTY(Config, EditAnywhere, Category = "Disease")
	TArray<FGrimSicknessRemedy> SicknessRemedies;

	const FGrimSicknessRemedy* FindSicknessRemedy(FName ItemId) const;

	/** 출혈(Q295) — 한 줄 Bleeding=(…) */
	UPROPERTY(Config, EditAnywhere, Category = "Bleeding")
	FGrimBleedingTuning Bleeding;

	/** 출혈을 거는 생물 공격 — ini 에 +BleedSources=(SpeciesId=…,AttackName="…",Chance=…) 한 줄씩 */
	UPROPERTY(Config, EditAnywhere, Category = "Bleeding")
	TArray<FGrimBleedSource> BleedSources;

	/** 종 · 공격으로 출혈 확률을 찾는다(없으면 0) */
	float FindBleedChance(FName SpeciesId, FName AttackName) const;
};
