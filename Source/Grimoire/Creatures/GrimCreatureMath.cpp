#include "Creatures/GrimCreatureMath.h"
#include "Core/GrimCombatSettings.h"
#include "Creatures/GrimCreatureSettings.h"
#include "Creatures/GrimCreatureSpecies.h"

namespace GrimCreatureMathLocal
{
	const TArray<FLinearColor>& EmptyPalette()
	{
		static const TArray<FLinearColor> Empty;
		return Empty;
	}

	EGrimCreaturePersonality RollPersonality(FRandomStream& Rng)
	{
		const UEnum* Enum = StaticEnum<EGrimCreaturePersonality>();
		// None(0) 과 숨은 _MAX 를 뺀 값 중 하나.
		const int32 Count = Enum ? Enum->NumEnums() - 2 : 0;
		if (Count <= 0)
		{
			return EGrimCreaturePersonality::None;
		}
		return static_cast<EGrimCreaturePersonality>(1 + Rng.RandRange(0, Count - 1));
	}
}

FLinearColor GrimCreatureMath::JitterColor(const FLinearColor& Base, FRandomStream& Rng, float HueDeg, float Sat, float Val)
{
	// 감마 공간(sRGB)에서 HSV 로 흔든다 — 사람 눈에 고른 흔들림.
	const FLinearColor Hsv = Base.LinearRGBToHSV();
	FLinearColor Out = Hsv;
	Out.R = FMath::Fmod(Hsv.R + Rng.FRandRange(-HueDeg, HueDeg) + 360.f, 360.f);
	Out.G = FMath::Clamp(Hsv.G * (1.f + Rng.FRandRange(-Sat, Sat)), 0.f, 1.f);
	Out.B = FMath::Max(0.f, Hsv.B * (1.f + Rng.FRandRange(-Val, Val)));
	FLinearColor Rgb = Out.HSVToLinearRGB();
	Rgb.A = Base.A;
	return Rgb;
}

float GrimCreatureMath::CalcStatScale(float SizeScale, bool bGiant, const FGrimCreatureRollTuning& Tuning)
{
	if (bGiant)
	{
		// 거대 개체: 보통 크기의 위쪽(1.1) 몫에 거대 배율을 곱한다.
		return FMath::Max(0.1f, (1.f + (SizeScale - 1.f) * Tuning.StatPerSize) * Tuning.GiantStatMultiplier);
	}
	return FMath::Max(0.1f, 1.f + (SizeScale - 1.f) * Tuning.StatPerSize);
}

bool GrimCreatureMath::IsPartForSex(EGrimCreatureSexFilter Filter, EGrimCreatureSex Sex)
{
	switch (Filter)
	{
	case EGrimCreatureSexFilter::FemaleOnly: return Sex == EGrimCreatureSex::Female;
	case EGrimCreatureSexFilter::MaleOnly: return Sex == EGrimCreatureSex::Male;
	default: return true;
	}
}

FLinearColor GrimCreatureMath::CalcMeshBodyTint(const FLinearColor& InstanceColor, const FLinearColor& Reference, float Strength, float Min, float Max)
{
	const float S = FMath::Clamp(Strength, 0.f, 1.f);
	const float Lo = FMath::Max(0.f, Min);
	const float Hi = FMath::Max(Lo, Max);
	auto Channel = [&](float Value, float Ref)
	{
		// 기준색 채널이 0 가까우면(검은 개의 검정) 비율이 터진다 — 아주 작은 바닥값을 둔다
		const float Ratio = FMath::Max(0.f, Value) / FMath::Max(Ref, 1e-3f);
		return FMath::Clamp(FMath::Lerp(1.f, Ratio, S), Lo, Hi);
	};
	return FLinearColor(Channel(InstanceColor.R, Reference.R), Channel(InstanceColor.G, Reference.G), Channel(InstanceColor.B, Reference.B), 1.f);
}

float GrimCreatureMath::CalcMeshHueShift(const FLinearColor& InstanceColor, const FLinearColor& Reference)
{
	// 색상은 sRGB 쪽 HSV(재질 GrimVariantHue 가 텍스처 기본색 — sRGB 디코드 뒤 선형 — 에 돌리는 것과 같은 바퀴 단위, 0~1)
	const float H = InstanceColor.LinearRGBToHSV().R / 360.f;
	const float HRef = Reference.LinearRGBToHSV().R / 360.f;
	float D = H - HRef;
	D -= FMath::RoundToFloat(D);
	return D;
}

float GrimCreatureMath::CalcWalkPlayRate(float Speed, float WalkAnimSpeed, float SizeScale, float IdleSpeed, float MinRate, float MaxRate)
{
	if (Speed < FMath::Max(0.f, IdleSpeed))
	{
		return 0.f;
	}
	const float Stride = FMath::Max(1.f, WalkAnimSpeed) * FMath::Max(0.1f, SizeScale);
	const float Lo = FMath::Max(0.f, MinRate);
	return FMath::Clamp(Speed / Stride, Lo, FMath::Max(Lo, MaxRate));
}

int32 GrimCreatureMath::CalcRigGait(float Speed, float IdleSpeed, float RunMinSpeed, bool bHasRunAnim)
{
	if (Speed < FMath::Max(0.f, IdleSpeed))
	{
		return 0;
	}
	return (bHasRunAnim && Speed >= FMath::Max(IdleSpeed, RunMinSpeed)) ? 2 : 1;
}

int32 GrimCreatureMath::CalcRigFlightMode(int32 Prev, bool bAirborne, float DescendSpeed, float GlideDescendSpeed, bool bOneShotDone,
	bool bHasFlap, bool bHasGlide, bool bHasTakeoff, bool bHasLand)
{
	if (!bHasFlap && !bHasGlide && !bHasTakeoff && !bHasLand)
	{
		return 0;
	}
	if (bAirborne)
	{
		// 막 떴거나(땅 · 착지 중이었다) 이륙이 아직 안 끝났다
		if (bHasTakeoff && (Prev == 3 ? !bOneShotDone : (Prev == 0 || Prev == 4)))
		{
			return 3;
		}
		const float Threshold = FMath::Max(0.f, GlideDescendSpeed) * (Prev == 2 ? 0.5f : 1.f);
		if (bHasGlide && (DescendSpeed >= Threshold || !bHasFlap))
		{
			return 2;
		}
		return bHasFlap ? 1 : 0;
	}
	// 막 내려앉았거나(공중이었다) 착지가 아직 안 끝났다
	if (bHasLand && (Prev == 4 ? !bOneShotDone : (Prev == 1 || Prev == 2 || Prev == 3)))
	{
		return 4;
	}
	return 0;
}

FString GrimCreatureMath::MakeLocalRigBodyPath(const FString& Root, FName SpeciesId)
{
	FString Clean = Root.TrimStartAndEnd();
	while (Clean.EndsWith(TEXT("/")))
	{
		Clean.LeftChopInline(1);
	}
	if (Clean.Len() < 2 || !Clean.StartsWith(TEXT("/")) || SpeciesId.IsNone())
	{
		return FString();
	}
	const FString Id = SpeciesId.ToString();
	return FString::Printf(TEXT("%s/%s/DA_%s_LocalBody.DA_%s_LocalBody"), *Clean, *Id, *Id, *Id);
}

FBox GrimCreatureMath::CalcRestBodyBox(const FBoxSphereBounds& RestBounds, const FTransform& ComponentToWorld)
{
	return RestBounds.TransformBy(ComponentToWorld).GetBox();
}

const TArray<FLinearColor>& GrimCreatureMath::GetPaletteForSex(const FGrimCreatureColorRegion& Region, EGrimCreatureSex Sex)
{
	if (Sex == EGrimCreatureSex::Male && !Region.MalePalette.IsEmpty())
	{
		return Region.MalePalette;
	}
	if (Sex == EGrimCreatureSex::Female && !Region.FemalePalette.IsEmpty())
	{
		return Region.FemalePalette;
	}
	return Region.BasePalette;
}

FGrimCreatureInstance GrimCreatureMath::RollInstance(const UGrimCreatureSpecies& Species, int32 Seed, const FGrimCreatureRollTuning& Tuning)
{
	FRandomStream Rng(Seed);
	FGrimCreatureInstance Instance;
	Instance.SpeciesId = Species.SpeciesId.IsNone() ? Species.GetFName() : Species.SpeciesId;
	Instance.Seed = Seed;

	// 굴리는 순서를 바꾸면 같은 씨앗의 개체가 바뀐다 — 순서를 지킨다: 성별 → 거대 → 크기 → 돌연변이 → 색 → 성격.
	Instance.Sex = Rng.FRand() < Species.MaleRatio ? EGrimCreatureSex::Male : EGrimCreatureSex::Female;
	Instance.bGiant = Rng.FRand() < Species.GiantChance;
	Instance.SizeScale = Instance.bGiant
		? Rng.FRandRange(Tuning.GiantSizeMin, Tuning.GiantSizeMax)
		: Rng.FRandRange(Tuning.SizeMin, Tuning.SizeMax);
	Instance.StatScale = CalcStatScale(Instance.SizeScale, Instance.bGiant, Tuning);

	const bool bMutantRoll = Rng.FRand() < Tuning.WildMutantChance;
	const int32 RegionCount = Species.ColorRegions.Num();
	const int32 MutantRegion = (bMutantRoll && RegionCount > 0 && !Species.MutantPalette.IsEmpty()) ? Rng.RandRange(0, RegionCount - 1) : INDEX_NONE;
	Instance.bMutant = MutantRegion != INDEX_NONE;

	Instance.Colors.SetNum(RegionCount);
	for (int32 i = 0; i < RegionCount; ++i)
	{
		const FGrimCreatureColorRegion& Region = Species.ColorRegions[i];
		FGrimCreatureRegionColor& Out = Instance.Colors[i];
		const TArray<FLinearColor>& Palette = (i == MutantRegion) ? Species.MutantPalette : GetPaletteForSex(Region, Instance.Sex);
		if (Palette.IsEmpty())
		{
			Out.Color = FLinearColor(0.5f, 0.5f, 0.5f);
			continue;
		}
		const int32 Index = Rng.RandRange(0, Palette.Num() - 1);
		Out.PaletteIndex = static_cast<uint8>(Index);
		Out.bMutant = (i == MutantRegion);
		// 흔들림은 늘 굴린다(영역 설정과 상관없이 같은 개수) — 씨앗 재현성.
		const FLinearColor Jittered = JitterColor(Palette[Index], Rng, Tuning.HueJitterDegrees, Tuning.SaturationJitter, Tuning.ValueJitter);
		Out.Color = Region.bJitter ? Jittered : Palette[Index];
	}

	Instance.Personality = GrimCreatureMathLocal::RollPersonality(Rng);
	return Instance;
}

TArray<FGrimCreatureLootDrop> GrimCreatureMath::RollLoot(const TArray<FGrimCreatureLootEntry>& Table, bool bGiant, float GiantMultiplier, FRandomStream& Rng)
{
	TArray<FGrimCreatureLootDrop> Drops;
	for (const FGrimCreatureLootEntry& Entry : Table)
	{
		if (Entry.ItemId.IsNone() || Rng.FRand() >= Entry.Chance)
		{
			continue;
		}
		int32 Count = Rng.RandRange(FMath::Min(Entry.MinCount, Entry.MaxCount), FMath::Max(Entry.MinCount, Entry.MaxCount));
		if (bGiant)
		{
			Count = FMath::RoundToInt(Count * GiantMultiplier);
		}
		if (Count <= 0)
		{
			continue;
		}
		if (FGrimCreatureLootDrop* Existing = Drops.FindByPredicate([&Entry](const FGrimCreatureLootDrop& Drop) { return Drop.ItemId == Entry.ItemId; }))
		{
			Existing->Count += Count;
		}
		else
		{
			Drops.Add({ Entry.ItemId, Count });
		}
	}
	return Drops;
}

bool GrimCreatureMath::IsActiveTime(EGrimCreatureActivity Activity, bool bNight, float Hours, float DuskStartHour, float DuskEndHour)
{
	switch (Activity)
	{
	case EGrimCreatureActivity::Diurnal: return !bNight;
	case EGrimCreatureActivity::Nocturnal: return bNight;
	case EGrimCreatureActivity::DayAndDusk: return !bNight || (Hours >= DuskStartHour && Hours < DuskEndHour);
	default: return true;
	}
}

EGrimCreatureAIState GrimCreatureMath::Decide(const FGrimCreatureSenses& Senses, const FGrimCreatureTemperamentInfo& Info)
{
	// 0. 종 행동: 기절 · 붙잡힘 → 제자리 / 묻힘 → 그대로(깨우는 것은 피해 처리) / 노래 중 → 끝까지.
	if (Senses.bStunned)
	{
		return EGrimCreatureAIState::Stunned;
	}
	if (Senses.bBuried)
	{
		return EGrimCreatureAIState::Buried;
	}
	if (Senses.bSinging)
	{
		return EGrimCreatureAIState::Sing;
	}
	// 1. 불붙으면 공황.
	if (Senses.bBurning)
	{
		return EGrimCreatureAIState::Flee;
	}
	// 1-1. 계약(파크툼)에 저항해 화나면 덤빈다(공격이 없으면 도망).
	if (Senses.bEnraged)
	{
		return Info.bCanAttack ? EGrimCreatureAIState::Fight : EGrimCreatureAIState::Flee;
	}
	// 2. 빛을 피하는 종(검은 개)은 불빛에서 물러난다.
	if (Info.bAvoidsLight && Senses.bLightNear)
	{
		return EGrimCreatureAIState::Flee;
	}
	const bool bThreatened = Senses.bThreatNear || Senses.bProvoked;
	// 3. 체력이 낮으면 누구든 물러난다.
	if (bThreatened && Senses.HealthRatio <= Info.FleeHealthRatio)
	{
		return EGrimCreatureAIState::Flee;
	}
	// 4. 겁 많은 종은 위협만 보여도.
	if (Info.Temperament == EGrimCreatureTemperament::Timid && bThreatened)
	{
		return EGrimCreatureAIState::Flee;
	}
	// 빛을 피하는 종은 불빛 안의 상대에게 들어가지 않고 가장자리에서 서성인다(Q203).
	const bool bFightBlockedByLight = Info.bAvoidsLight && Senses.bFightTargetInLight;
	// 5. 맞으면 맞선다(공격이 없으면 도망).
	if (Senses.bProvoked)
	{
		if (!Info.bCanAttack)
		{
			return EGrimCreatureAIState::Flee;
		}
		return bFightBlockedByLight ? EGrimCreatureAIState::Wary : EGrimCreatureAIState::Fight;
	}
	// 6. 공격적 종은 먼저 덤빈다(활동 시간에만 — 잠든 개는 덤비지 않는다).
	if (Info.Temperament == EGrimCreatureTemperament::Aggressive && Info.bCanAttack && Senses.bActiveTime && Senses.bHostileInAggroRange)
	{
		return bFightBlockedByLight ? EGrimCreatureAIState::Wary : EGrimCreatureAIState::Fight;
	}
	// 6-1. 경계 종(세이렌)은 가까이 온 플레이어에게 울음으로 경고하고 거리를 둔다(활동 시간에만).
	if (Info.bWarns && Senses.bActiveTime && Senses.bWarnNear)
	{
		return EGrimCreatureAIState::Wary;
	}
	// 7. 활동 시간 밖이면 잔다.
	if (!Senses.bActiveTime)
	{
		return EGrimCreatureAIState::Sleep;
	}
	// 8. 육식은 먹이를 쫓는다.
	if (Info.Diet == EGrimCreatureDiet::Carnivore && Info.bCanAttack && Senses.bPreyNear)
	{
		return Info.bAvoidsLight && Senses.bPreyInLight ? EGrimCreatureAIState::Wary : EGrimCreatureAIState::Hunt;
	}
	return EGrimCreatureAIState::Idle;
}

FVector GrimCreatureMath::CalcLightEdgePoint(const FVector& LightCenter, const FVector& Target, const FVector& Me, float LightRadius, float Margin)
{
	// 내 쪽 가장자리 — 표적 쪽으로 가면 빛을 가로지른다. 내가 빛 가운데면 표적 쪽.
	FVector Dir = (Me - LightCenter) * FVector(1.f, 1.f, 0.f);
	if (Dir.SizeSquared() < 1.f)
	{
		Dir = (Target - LightCenter) * FVector(1.f, 1.f, 0.f);
	}
	if (Dir.SizeSquared() < 1.f)
	{
		Dir = FVector::ForwardVector;
	}
	const FVector Edge = LightCenter + Dir.GetSafeNormal() * (FMath::Max(0.f, LightRadius) + FMath::Max(0.f, Margin));
	return FVector(Edge.X, Edge.Y, Me.Z);
}

bool GrimCreatureMath::IsInsideLight(const FVector& Point, const FVector& LightCenter, float LightRadius)
{
	return FVector::DistSquared2D(Point, LightCenter) <= FMath::Square(FMath::Max(0.f, LightRadius));
}

float GrimCreatureMath::CalcSoundSeconds(float BaseSeconds, bool bWet, float WetScale)
{
	return FMath::Max(0.f, BaseSeconds) * (bWet ? FMath::Max(1.f, WetScale) : 1.f);
}

FVector2D GrimCreatureMath::CalcStaggerInput(int32 Seed, float Elapsed, float Period)
{
	// 씨드에서 위상 셋(무리수 곱의 소수부 — 씨드가 이웃해도 퍼진다)
	const double U = static_cast<double>(static_cast<uint32>(Seed));
	const float P0 = static_cast<float>(FMath::Frac(U * 0.6180339887)) * UE_TWO_PI;
	const float P1 = static_cast<float>(FMath::Frac(U * 0.7548776662)) * UE_TWO_PI;
	const float P2 = static_cast<float>(FMath::Frac(U * 0.5698402910)) * UE_TWO_PI;
	const float Safe = FMath::Max(0.1f, Period);
	const float T = FMath::Max(0.f, Elapsed);
	const float Angle = P0 + UE_TWO_PI * T / Safe + 0.9f * FMath::Sin(UE_TWO_PI * T / (Safe * 1.7f) + P1);
	const float Strength = 0.35f + 0.65f * FMath::Abs(FMath::Sin(UE_PI * T / (Safe * 0.8f) + P2));
	return FVector2D(FMath::Cos(Angle), FMath::Sin(Angle)) * Strength;
}

bool GrimCreatureMath::IsCombatOver(float SecondsSinceCombat, float QuietSeconds, float NearestThreatDistance, float ClearRadius)
{
	return FGrimCombatMath::IsCombatOver(SecondsSinceCombat, QuietSeconds, NearestThreatDistance, ClearRadius); // 공용(Q338)
}

bool GrimCreatureMath::ShouldStartSong(bool bSongEnabled, bool bCooldownReady, EGrimCreatureAIState Decided, float TargetDistance, float TriggerRange)
{
	return bSongEnabled && bCooldownReady && Decided == EGrimCreatureAIState::Fight && TargetDistance >= 0.f && TargetDistance <= TriggerRange;
}

bool GrimCreatureMath::IsAffectedBySound(float Distance, float Radius, bool bEarsCovered)
{
	return !bEarsCovered && Distance >= 0.f && Distance <= Radius;
}

bool GrimCreatureMath::ShouldRebury(bool bBurrowEnabled, bool bTamed, float CalmSeconds, float ReburyCalmSeconds)
{
	return bBurrowEnabled && !bTamed && ReburyCalmSeconds > 0.f && CalmSeconds >= ReburyCalmSeconds;
}

bool GrimCreatureMath::IsAfterRain(float RainAmount, float RainMinAmount, double Now, double LastRainTime, float AfterRainSeconds)
{
	if (RainAmount > 0.f && RainAmount >= RainMinAmount)
	{
		return true;
	}
	return LastRainTime >= 0.0 && Now - LastRainTime <= AfterRainSeconds;
}

int32 GrimCreatureMath::CalcEffectiveCap(int32 Cap, float DryCapScale, bool bAfterRain)
{
	if (Cap <= 0 || bAfterRain || DryCapScale >= 1.f)
	{
		return FMath::Max(0, Cap);
	}
	return FMath::Clamp(FMath::RoundToInt(Cap * FMath::Max(0.f, DryCapScale)), 1, Cap);
}

float GrimCreatureMath::CalcHoverVerticalSpeed(float CurrentZ, float GroundZ, float HoverHeight, float CapsuleHalfHeight, float CorrectionRate, float MaxSpeed)
{
	const float TargetZ = GroundZ + HoverHeight + CapsuleHalfHeight;
	return FMath::Clamp((TargetZ - CurrentZ) * CorrectionRate, -MaxSpeed, MaxSpeed);
}

float GrimCreatureMath::CalcTailWaveOffset(float BackDistance, float TimeSeconds, float Amplitude, float Period, float WaveLength, float TailLength)
{
	if (BackDistance <= 0.f || TailLength <= 0.f)
	{
		return 0.f;
	}
	// 뒤로 갈수록 크게(꼬리 끝 = 진폭), 물결은 머리에서 꼬리로 흐른다.
	const float Weight = FMath::Clamp(BackDistance / TailLength, 0.f, 1.f);
	const float Phase = UE_TWO_PI * (TimeSeconds / FMath::Max(0.1f, Period) - BackDistance / FMath::Max(1.f, WaveLength));
	return Amplitude * Weight * FMath::Sin(Phase);
}

EGrimCreatureAIState GrimCreatureMath::PickCalmActivity(float Roll, EGrimCreatureDiet Diet, const FVector& Weights)
{
	const float IdleW = FMath::Max(0.f, Weights.X);
	const float WanderW = FMath::Max(0.f, Weights.Y);
	const float GrazeW = Diet == EGrimCreatureDiet::Herbivore ? FMath::Max(0.f, Weights.Z) : 0.f;
	const float Total = IdleW + WanderW + GrazeW;
	if (Total <= 0.f)
	{
		return EGrimCreatureAIState::Idle;
	}
	const float Pick = FMath::Clamp(Roll, 0.f, 1.f) * Total;
	if (Pick < IdleW)
	{
		return EGrimCreatureAIState::Idle;
	}
	if (Pick < IdleW + WanderW || GrazeW <= 0.f)
	{
		return EGrimCreatureAIState::Wander;
	}
	return EGrimCreatureAIState::Graze;
}

int32 GrimCreatureMath::StepRegrow(int32 Current, int32 Cap, float& InOutTimer, float Dt, float RegrowSeconds)
{
	if (Current >= Cap)
	{
		InOutTimer = 0.f;
		return 0;
	}
	if (RegrowSeconds <= 0.f)
	{
		InOutTimer = 0.f;
		return Cap - Current;
	}
	InOutTimer += FMath::Max(0.f, Dt);
	int32 Added = 0;
	while (InOutTimer >= RegrowSeconds && Current + Added < Cap)
	{
		InOutTimer -= RegrowSeconds;
		++Added;
	}
	if (Current + Added >= Cap)
	{
		InOutTimer = 0.f;
	}
	return Added;
}

bool GrimCreatureMath::ShouldUnfold(float NearestPlayerDistance, float SpawnRadius, bool bActiveTime, bool bHideOutsideActiveTime, int32 TotalActive, int32 MaxActive)
{
	if (TotalActive >= MaxActive)
	{
		return false;
	}
	if (bHideOutsideActiveTime && !bActiveTime)
	{
		return false;
	}
	return NearestPlayerDistance <= SpawnRadius;
}

bool GrimCreatureMath::ShouldFold(float NearestPlayerDistance, float DespawnRadius, bool bActiveTime, bool bHideOutsideActiveTime)
{
	if (bHideOutsideActiveTime && !bActiveTime)
	{
		return true;
	}
	return NearestPlayerDistance > DespawnRadius;
}

int32 GrimCreatureMath::RollHerdSize(int32 Min, int32 Max, int32 Remaining, FRandomStream& Rng)
{
	const int32 Lo = FMath::Max(1, FMath::Min(Min, Max));
	const int32 Hi = FMath::Max(Lo, FMath::Max(Min, Max));
	return FMath::Clamp(Rng.RandRange(Lo, Hi), 1, FMath::Max(1, Remaining));
}

FString GrimCreatureMath::DescribeWorkTags(const FGameplayTagContainer& WorkTags)
{
	TArray<FString> Names;
	for (const FGameplayTag& Tag : WorkTags)
	{
		const FString Name = Tag.ToString();
		if (Name == TEXT("Creature.Work.Handiwork.Farming"))
		{
			Names.Add(TEXT("손재주(농사)"));
		}
		else if (Name.StartsWith(TEXT("Creature.Work.Handiwork")))
		{
			Names.Add(TEXT("손재주"));
		}
		else if (Name == TEXT("Creature.Work.Guard"))
		{
			Names.Add(TEXT("방범"));
		}
		else if (Name == TEXT("Creature.Work.Watering"))
		{
			Names.Add(TEXT("물 주기"));
		}
		else if (Name == TEXT("Creature.Work.Ranching"))
		{
			Names.Add(TEXT("목축"));
		}
		else
		{
			Names.Add(Name.RightChop(Name.Find(TEXT("."), ESearchCase::IgnoreCase, ESearchDir::FromEnd) + 1));
		}
	}
	return FString::Join(Names, TEXT(" · "));
}
