#include "Survival/GrimSurvivalModel.h"

DEFINE_LOG_CATEGORY(LogGrimSurvival);

FGrimClimateExposure FGrimSurvivalModel::ComputePersonalExposure(const FGrimPersonalClimate& Personal, const FGrimClimateTuning& Climate)
{
	FGrimClimateExposure Exposure;
	if (Personal.bWet)
	{
		Exposure.Cold += Climate.WetCold;
	}
	if (Personal.bNearHeatSource)
	{
		Exposure.Cold -= Climate.NearHeatSourceCold;
	}
	if (Personal.bBurning)
	{
		Exposure.Heat += Climate.BurningHeat;
	}
	if (Personal.bSwimming)
	{
		Exposure.Heat -= Climate.SwimmingHeat;
	}
	return Exposure;
}

FGrimClimateExposure FGrimSurvivalModel::CombineExposure(const FGrimClimateExposure& World, const FGrimClimateExposure& Personal)
{
	FGrimClimateExposure Exposure;
	Exposure.Heat = FMath::Max(0, World.Heat + Personal.Heat);
	Exposure.Cold = FMath::Max(0, World.Cold + Personal.Cold);
	return Exposure;
}

FGrimClimateExposure FGrimSurvivalModel::ComputeDeficit(const FGrimClimateExposure& Exposure, float HeatResist, float ColdResist)
{
	// 저항은 정수처럼 쓰지만 float 어트리뷰트다 — 2.5 는 3 을 다 막지 못한다(모자람 1).
	auto Deficit = [](int32 Grade, float Resist)
	{
		return FMath::Max(0, FMath::CeilToInt32(static_cast<float>(Grade) - Resist - KINDA_SMALL_NUMBER));
	};
	FGrimClimateExposure Result;
	Result.Heat = Deficit(Exposure.Heat, HeatResist);
	Result.Cold = Deficit(Exposure.Cold, ColdResist);
	return Result;
}

float FGrimSurvivalModel::ComputeTargetBodyTemperature(const FGrimClimateExposure& Deficit, const FGrimSurvivalRules& Rules)
{
	const float Target = Rules.Vital.NormalBodyTemperature
		+ (Deficit.Heat - Deficit.Cold) * Rules.Climate.BodyTemperaturePerDeficit;
	return FMath::Clamp(Target, Rules.Vital.MinBodyTemperature, Rules.Vital.MaxBodyTemperature);
}

float FGrimSurvivalModel::StepBodyTemperature(float Current, float Target, float DeltaSeconds, const FGrimSurvivalTuning& Tuning)
{
	const float TimeConstant = FMath::Max(1.f, Tuning.BodyTemperatureTimeConstantSeconds);
	const float Alpha = 1.f - FMath::Exp(-FMath::Max(0.f, DeltaSeconds) / TimeConstant);
	return Current + (Target - Current) * Alpha;
}

FGrimSurvivalStatus FGrimSurvivalModel::EvaluateStatus(float Hunger, const FGrimClimateExposure& Deficit, float Fatigue, const FGrimSurvivalRules& Rules)
{
	const FGrimClimateTuning& Climate = Rules.Climate;
	const int32 Moderate = FMath::Max(1, Climate.ModerateDeficit);
	const int32 Severe = FMath::Max(Moderate, Climate.SevereDeficit);

	FGrimSurvivalStatus Status;
	Status.bStarving = Hunger <= 0.f;
	Status.bHungry = Hunger < Rules.Vital.HungryThreshold;

	Status.ColdGrade = FMath::Max(0, Deficit.Cold);
	Status.HeatGrade = FMath::Max(0, Deficit.Heat);

	// 1단계는 따로, 2단계 이상은 Hypothermia, 3단계 이상은 그 위에 Severe.
	Status.bChilly = Status.ColdGrade >= 1 && Status.ColdGrade < Moderate;
	Status.bHypothermia = Status.ColdGrade >= Moderate;
	Status.bHypothermiaSevere = Status.ColdGrade >= Severe;
	Status.bWarm = Status.HeatGrade >= 1 && Status.HeatGrade < Moderate;
	Status.bHyperthermia = Status.HeatGrade >= Moderate;
	Status.bHyperthermiaSevere = Status.HeatGrade >= Severe;

	Status.bExhausted = Fatigue >= Rules.Fatigue.ExhaustedThreshold;
	Status.bTired = !Status.bExhausted && Fatigue >= Rules.Fatigue.TiredThreshold;
	return Status;
}

FGrimSurvivalModifiers FGrimSurvivalModel::ComputeModifiers(const FGrimSurvivalStatus& Status, bool bSleeping, bool bDowned, const FGrimSurvivalRules& Rules)
{
	const FGrimClimateTuning& Climate = Rules.Climate;
	FGrimSurvivalModifiers Modifiers;

	if (Status.bHypothermia)
	{
		Modifiers.MoveSpeed *= Climate.HypothermiaMoveSpeedScale;
		Modifiers.CastSpeed *= Climate.HypothermiaCastSpeedScale;
	}
	else if (Status.bChilly)
	{
		Modifiers.MoveSpeed *= Climate.ChillyMoveSpeedScale;
		Modifiers.CastSpeed *= Climate.ChillyCastSpeedScale;
	}

	if (Status.bHyperthermia)
	{
		Modifiers.ManaCost *= Climate.HyperthermiaManaCostScale;
	}
	else if (Status.bWarm)
	{
		Modifiers.ManaCost *= Climate.WarmManaCostScale;
	}

	if (Status.bExhausted)
	{
		// 지친 걸음. 시전은 속도가 아니라 차단(마법 쪽 MagicBlockingTags 의 Status.Exhausted).
		Modifiers.MoveSpeed *= Rules.Fatigue.ExhaustedMoveSpeedScale;
	}
	if (bSleeping)
	{
		Modifiers.MoveSpeed *= Rules.Sleep.SleepingMoveSpeedScale;
	}
	if (bDowned)
	{
		Modifiers.MoveSpeed *= Rules.Downed.DownedMoveSpeedScale;
	}
	return Modifiers;
}

float FGrimSurvivalModel::ComputeFatigueDelta(float Fatigue, float DeltaSeconds, bool bSleeping, bool bDowned, bool bNight, bool bModerateExposure, const FGrimSurvivalRules& Rules, bool bFever)
{
	const FGrimFatigueTuning& Tuning = Rules.Fatigue;
	const float Dt = FMath::Max(0.f, DeltaSeconds);
	if (bDowned)
	{
		return 0.f;
	}
	if (bSleeping)
	{
		return -FMath::Min(FMath::Max(0.f, Fatigue), Tuning.SleepRecoveryPerSecond * Dt);
	}

	float Rate = Tuning.GainPerMinute / 60.f;
	if (bNight)
	{
		Rate *= Tuning.NightGainScale;
	}
	if (bModerateExposure)
	{
		Rate *= Rules.Climate.ModerateFatigueRateScale;
	}
	if (bFever)
	{
		Rate *= Rules.Disease.FeverFatigueRateScale;
	}
	return FMath::Min(FMath::Max(0.f, Tuning.MaxFatigue - Fatigue), Rate * Dt);
}

float FGrimSurvivalModel::ComputeTiredMissChance(float Fatigue, const FGrimSurvivalRules& Rules)
{
	const FGrimFatigueTuning& Tuning = Rules.Fatigue;
	if (Fatigue < Tuning.TiredThreshold || Fatigue >= Tuning.ExhaustedThreshold)
	{
		return 0.f;
	}
	const float Span = FMath::Max(Tuning.ExhaustedThreshold - Tuning.TiredThreshold, KINDA_SMALL_NUMBER);
	const float Alpha = FMath::Clamp((Fatigue - Tuning.TiredThreshold) / Span, 0.f, 1.f);
	return FMath::Clamp(FMath::Lerp(Tuning.TiredMissChanceMin, Tuning.TiredMissChanceMax, Alpha), 0.f, 1.f);
}

float FGrimSurvivalModel::ComputeTiredCastTime(float CastTime, float Fatigue, const FGrimSurvivalRules& Rules)
{
	const FGrimFatigueTuning& Tuning = Rules.Fatigue;
	const bool bTired = Fatigue >= Tuning.TiredThreshold && Fatigue < Tuning.ExhaustedThreshold;
	if (!bTired || CastTime <= 0.f || CastTime < Tuning.TiredCastTimeMinSeconds)
	{
		return FMath::Max(CastTime, 0.f);
	}
	return CastTime * FMath::Max(Tuning.TiredCastTimeScale, 1.f);
}

FGrimSurvivalDeltas FGrimSurvivalModel::ComputeTick(const FGrimSurvivalInputs& Inputs, float DeltaSeconds, const FGrimSurvivalRules& Rules)
{
	const FGrimSurvivalTuning& Vital = Rules.Vital;
	FGrimSurvivalDeltas Deltas;
	const float Dt = FMath::Max(0.f, DeltaSeconds);

	// 상태는 이번 틱 시작 값으로 판단한다.
	const FGrimClimateExposure Deficit = ComputeDeficit(Inputs.Exposure, Inputs.HeatResist, Inputs.ColdResist);
	const FGrimSurvivalStatus Status = EvaluateStatus(Inputs.Hunger, Deficit, Inputs.Fatigue, Rules);

	// 배고픔: 배탈이면 빨리 준다. 0 아래로 내려가지 않는다.
	const float DrainScale = Inputs.bStomachSick ? Rules.Disease.StomachHungerDrainScale : 1.f;
	Deltas.Hunger = -FMath::Min(FMath::Max(0.f, Inputs.Hunger), Vital.HungerDrainPerMinute / 60.f * DrainScale * Dt);

	// 체온 게이지: 모자람이 정한 목표 쪽으로 수렴.
	const float Target = ComputeTargetBodyTemperature(Deficit, Rules);
	Deltas.BodyTemperature = StepBodyTemperature(Inputs.BodyTemperature, Target, Dt, Vital) - Inputs.BodyTemperature;

	Deltas.Fatigue = ComputeFatigueDelta(Inputs.Fatigue, Dt, Inputs.bSleeping, Inputs.bDowned, Inputs.bNight, Status.IsModerateExposure(), Rules, Inputs.bFeverSick);

	// HP: 쓰러져 있으면 그대로(일으키거나 시간이 끝날 때까지). 굶주림 · 심한 체온 이상이면 감소, 아니고 배고프지 않으면 회복.
	if (!Inputs.bDowned)
	{
		float Damage = 0.f;
		if (Status.bStarving)
		{
			Damage += Vital.StarvingDamagePerSecond * Dt;
		}
		if (Status.IsSevereExposure())
		{
			Damage += Vital.ExposureDamagePerSecond * Dt;
		}
		// 출혈(Q295): 상처마다 HP 가 준다 — 굶주림 · 체온 피해와 더한다. 피가 나는 동안 자연 회복은 멈춘다(설정)
		const int32 Wounds = FMath::Max(0, Inputs.BleedWounds);
		if (Wounds > 0)
		{
			// 출혈 몫은 MinHealth 아래로 깎지 않는다(0 = 쓰러질 수 있음 — 새 Q 갈래)
			const float Room = FMath::Max(0.f, Inputs.Health - Damage - FMath::Max(0.f, Rules.Bleeding.MinHealth));
			Damage += FMath::Min(Room, Rules.Bleeding.DamagePerSecondPerWound * Wounds * Dt);
		}
		const bool bRegenBlocked = Wounds > 0 && Rules.Bleeding.bBlocksHealthRegen;

		if (Damage > 0.f)
		{
			Deltas.Health = -FMath::Min(FMath::Max(0.f, Inputs.Health), Damage);
		}
		else if (!Status.bHungry && !bRegenBlocked && Inputs.Health > 0.f)
		{
			const float RegenScale = 1.f + FMath::Clamp(Inputs.HealthRegenBonus, 0.f, Vital.HealthRegenBonusCap);
			const float Recovery = FMath::Max(1.f, Inputs.RecoveryScale); // 전투 뒤 ×1.5(Q339 ②)
			Deltas.Health = FMath::Min(FMath::Max(0.f, Inputs.MaxHealth - Inputs.Health), Vital.HealthRegenPerSecond * RegenScale * Recovery * Dt);
		}
	}

	// 감기 · 열병(Q190): 마나 회복이 도는 동안(배고프지 않고 덜 찼을 때) 회복을 깎는다 — 둘 다 앓으면 더한다. 회복 자체는 Magic 의 GE 몫.
	const float ManaPenalty = (Inputs.bColdSick ? Rules.Disease.ColdManaRegenPenaltyPerSecond : 0.f)
		+ (Inputs.bFeverSick ? Rules.Disease.FeverManaRegenPenaltyPerSecond : 0.f);
	// 전투 뒤 마나 회복 ×1.5(Q339 ②): 기본 회복(Magic 의 GE — 배고프면 멈춤)에 넘는 몫을 더한다. 감기 · 열병 깎기와 합친다.
	const float ManaBonus = FMath::Max(0.f, Inputs.BaseManaRegenPerSecond) * (FMath::Max(1.f, Inputs.RecoveryScale) - 1.f);
	if ((ManaPenalty > 0.f || ManaBonus > 0.f) && !Status.bHungry && Inputs.Mana < Inputs.MaxMana)
	{
		const float Net = (ManaBonus - ManaPenalty) * Dt;
		Deltas.Mana = Net < 0.f ? -FMath::Min(FMath::Max(0.f, Inputs.Mana), -Net) : FMath::Min(Inputs.MaxMana - Inputs.Mana, Net);
	}
	return Deltas;
}

float FGrimSurvivalModel::ComputeDiseaseChance(float BaseChance, float DiseaseResist)
{
	return FMath::Clamp(BaseChance * (1.f - FMath::Clamp(DiseaseResist, 0.f, 100.f) / 100.f), 0.f, 1.f);
}

bool FGrimSurvivalModel::TickSicknessRecovery(float& RecoveryLeft, float DeltaSeconds, const FGrimClimateExposure& Deficit)
{
	if (RecoveryLeft > 0.f && IsBodyTemperatureNormal(Deficit))
	{
		RecoveryLeft = FMath::Max(0.f, RecoveryLeft - FMath::Max(0.f, DeltaSeconds));
	}
	return RecoveryLeft <= 0.f;
}

bool FGrimSurvivalModel::AccumulateExposureSickness(float& AccumulatedSeconds, float DeltaSeconds, int32 DeficitGrade, const FGrimSurvivalRules& Rules)
{
	const int32 Severe = FMath::Max(1, FMath::Max(Rules.Climate.ModerateDeficit, Rules.Climate.SevereDeficit));
	if (DeficitGrade < Severe)
	{
		AccumulatedSeconds = 0.f;
		return false;
	}
	AccumulatedSeconds += FMath::Max(0.f, DeltaSeconds);
	if (AccumulatedSeconds >= FMath::Max(1.f, Rules.Disease.ExposureSicknessSeconds))
	{
		AccumulatedSeconds = 0.f;
		return true;
	}
	return false;
}

bool FGrimSurvivalModel::ShouldSkipNight(int32 SleepingCount, int32 PlayerCount, float Ratio, bool bNight)
{
	if (!bNight || PlayerCount <= 0 || SleepingCount <= 0)
	{
		return false;
	}
	// 비율을 사람 수로 올림: 3명 중 50% = 2명.
	const int32 Required = FMath::Clamp(FMath::CeilToInt32(PlayerCount * FMath::Clamp(Ratio, 0.f, 1.f) - KINDA_SMALL_NUMBER), 1, PlayerCount);
	return SleepingCount >= Required;
}

float FGrimSurvivalModel::ComputeDaysUntil(float NowTimeOfDay, float TargetTimeOfDay)
{
	const float Days = FMath::Fmod(TargetTimeOfDay - NowTimeOfDay + 1.f, 1.f);
	return Days < 0.f ? Days + 1.f : Days;
}

float FGrimSurvivalModel::ComputeSkippedHungerLoss(float SkippedDays, float DayLengthSeconds, const FGrimSurvivalRules& Rules)
{
	const float SkippedMinutes = FMath::Max(0.f, SkippedDays) * FMath::Max(0.f, DayLengthSeconds) / 60.f;
	return SkippedMinutes * Rules.Vital.HungerDrainPerMinute * Rules.Sleep.SkippedHungerScale;
}
