#include "Creatures/Breeding/GrimBreedingMath.h"
#include "Creatures/Breeding/GrimBreedingSettings.h"
#include "Creatures/GrimCreatureMath.h"
#include "Creatures/GrimCreatureSettings.h"

#define LOCTEXT_NAMESPACE "GrimBreeding"

namespace GrimBreedingMathLocal // 유니티 빌드 이름 충돌 방지
{
	/**
	 * 1 ~ MAX_int32 의 씨앗. RandHelper 는 float 비율(가수 24비트)이라 큰 범위에서 1600만 가지뿐이고 256 걸러 하나만 나온다
	 * (1만 번에 몇 번씩 겹쳤다) → 32비트 정수를 그대로 쓴다.
	 */
	int32 RollSeed(FRandomStream& Rng)
	{
		const int32 Seed = static_cast<int32>(Rng.GetUnsignedInt() & 0x7FFFFFFFu);
		return Seed != 0 ? Seed : 1;
	}

	EGrimCreaturePersonality RollPersonality(FRandomStream& Rng)
	{
		// 야생 굴림(GrimCreatureMath)과 같은 고르기 — None 과 숨은 _MAX 를 뺀 값 중 하나.
		const UEnum* Enum = StaticEnum<EGrimCreaturePersonality>();
		const int32 Count = Enum ? Enum->NumEnums() - 2 : 0;
		return Count > 0 ? static_cast<EGrimCreaturePersonality>(1 + Rng.RandRange(0, Count - 1)) : EGrimCreaturePersonality::None;
	}
}

EGrimBreedingBlock GrimBreedingMath::CheckPair(const FGrimCreatureInstance& A, const FGrimCreatureInstance& B, float MinLoyalty, const FString& RequesterId)
{
	if (!A.IsValid() || !B.IsValid())
	{
		return EGrimBreedingBlock::Missing;
	}
	if (A.SpeciesId == B.SpeciesId && A.Seed == B.Seed)
	{
		return EGrimBreedingBlock::SameCreature;
	}
	if (A.SpeciesId != B.SpeciesId)
	{
		return EGrimBreedingBlock::DifferentSpecies;
	}
	if (A.Sex == B.Sex)
	{
		return EGrimBreedingBlock::SameSex;
	}
	if (A.Loyalty < MinLoyalty || B.Loyalty < MinLoyalty)
	{
		return EGrimBreedingBlock::LowLoyalty;
	}
	if (!A.IsTamed() || A.OwnerId != B.OwnerId || (!RequesterId.IsEmpty() && A.OwnerId != RequesterId))
	{
		return EGrimBreedingBlock::NotOwner;
	}
	return EGrimBreedingBlock::Ok;
}

FText GrimBreedingMath::BlockText(EGrimBreedingBlock Block, float MinLoyalty)
{
	switch (Block)
	{
	case EGrimBreedingBlock::Ok: return LOCTEXT("Ok", "넣을 수 있다.");
	case EGrimBreedingBlock::Missing: return LOCTEXT("Missing", "암컷과 수컷을 한 마리씩 고른다.");
	case EGrimBreedingBlock::DifferentSpecies: return LOCTEXT("Species", "종이 다르다 — 같은 종끼리만 새끼를 낳는다.");
	case EGrimBreedingBlock::SameSex: return LOCTEXT("Sex", "성별이 같다 — 암컷과 수컷이 한 마리씩 있어야 한다.");
	case EGrimBreedingBlock::LowLoyalty: return FText::Format(LOCTEXT("Loyalty", "충성도가 모자란다 — 둘 다 {0} 이상이어야 한다."), FText::AsNumber(FMath::RoundToInt(MinLoyalty)));
	case EGrimBreedingBlock::NotOwner: return LOCTEXT("Owner", "내가 길들인 생물끼리만 넣는다.");
	case EGrimBreedingBlock::SameCreature: return LOCTEXT("Same", "같은 생물을 두 번 골랐다.");
	default: return FText::GetEmpty();
	}
}

float GrimBreedingMath::GetBreedSeconds(EGrimCreatureSizeClass SizeClass, const FGrimBreedingTuning& Tuning)
{
	const float Base = FMath::Max(1.f, Tuning.BreedSeconds);
	return SizeClass == EGrimCreatureSizeClass::Legendary ? Base * FMath::Max(0.01f, Tuning.LegendaryTimeScale) : Base;
}

FString GrimBreedingMath::FormatRemaining(float Seconds)
{
	const int32 Total = FMath::Max(0, FMath::CeilToInt(Seconds));
	const int32 Hours = Total / 3600;
	const int32 Minutes = (Total / 60) % 60;
	const int32 Secs = Total % 60;
	return Hours > 0 ? FString::Printf(TEXT("%d:%02d:%02d"), Hours, Minutes, Secs) : FString::Printf(TEXT("%02d:%02d"), Minutes, Secs);
}

float GrimBreedingMath::GetMutantChance(const FGrimCreatureInstance& Mother, const FGrimCreatureInstance& Father, const FGrimBreedingTuning& Tuning)
{
	const int32 MutantParents = (Mother.bMutant ? 1 : 0) + (Father.bMutant ? 1 : 0);
	return FMath::Clamp(Tuning.MutantChance + Tuning.MutantChancePerMutantParent * MutantParents, 0.f, 1.f);
}

float GrimBreedingMath::GetBaseStat(const FGrimCreatureInstance& Instance, const FGrimCreatureRollTuning& Roll)
{
	const float Giant = Instance.bGiant ? FMath::Max(0.01f, Roll.GiantStatMultiplier) : 1.f;
	return Instance.StatScale / Giant;
}

FGrimCreatureInstance GrimBreedingMath::MakeChild(const FGrimCreatureInstance& Mother, const FGrimCreatureInstance& Father, FRandomStream& Rng,
	const FGrimBreedingTuning& Tuning, const FGrimCreatureRollTuning& Roll, const TArray<FLinearColor>& MutantPalette, const TArray<bool>& RegionJitter)
{
	FGrimCreatureInstance Child;
	Child.SpeciesId = Mother.SpeciesId;

	// 굴리는 차례를 바꾸면 같은 난수에서 다른 새끼가 난다 — 테스트가 이 차례를 믿는다.
	// 1. 성별 반반
	Child.Sex = Rng.FRand() < Tuning.MaleChance ? EGrimCreatureSex::Male : EGrimCreatureSex::Female;

	// 2. 색 — 영역마다 부모 한쪽(흔들린 색까지 그대로)
	const int32 RegionCount = FMath::Max(Mother.Colors.Num(), Father.Colors.Num());
	Child.Colors.SetNum(RegionCount);
	for (int32 Region = 0; Region < RegionCount; ++Region)
	{
		const bool bFromFather = Rng.FRand() < 0.5f;
		const bool bHasMother = Mother.Colors.IsValidIndex(Region);
		const bool bHasFather = Father.Colors.IsValidIndex(Region);
		const FGrimCreatureInstance& Source = (bFromFather && bHasFather) || !bHasMother ? Father : Mother;
		Child.Colors[Region] = Source.Colors[Region];
	}

	// 3. 거대 — 거대 부모 한 마리마다 조금
	const int32 GiantParents = (Mother.bGiant ? 1 : 0) + (Father.bGiant ? 1 : 0);
	Child.bGiant = Rng.FRand() < FMath::Clamp(Tuning.GiantInheritChancePerParent * GiantParents, 0.f, 1.f);

	// 4. 크기 — 부모 평균 ± SizeSpread. 거대 아닌 새끼는 보통 범위, 거대 새끼는 거대 범위로 자른다
	const float Average = (Mother.SizeScale + Father.SizeScale) * 0.5f;
	const float Spread = FMath::Max(0.f, Tuning.SizeSpread);
	const float Size = Average + Rng.FRandRange(-Spread, Spread);
	Child.SizeScale = Child.bGiant
		? FMath::Clamp(Size, Roll.GiantSizeMin, Roll.GiantSizeMax)
		: FMath::Clamp(Size, Roll.SizeMin, Roll.SizeMax);

	// 5. 능력치 — 부모 하나 또는 그 사이(바탕 능력치), 새끼가 거대면 거대 배율
	const float MotherStat = GetBaseStat(Mother, Roll);
	const float FatherStat = GetBaseStat(Father, Roll);
	float BaseStat;
	if (Rng.FRand() < Tuning.StatPickParentChance)
	{
		BaseStat = Rng.FRand() < 0.5f ? MotherStat : FatherStat;
	}
	else
	{
		BaseStat = FMath::Lerp(MotherStat, FatherStat, Rng.FRand());
	}
	Child.StatScale = BaseStat * (Child.bGiant ? FMath::Max(0.01f, Roll.GiantStatMultiplier) : 1.f);

	// 6. 돌연변이 — 영역 하나를 변이 팔레트 색으로
	const bool bMutantRoll = Rng.FRand() < GetMutantChance(Mother, Father, Tuning);
	if (bMutantRoll && RegionCount > 0 && !MutantPalette.IsEmpty())
	{
		const int32 Region = Rng.RandRange(0, RegionCount - 1);
		const int32 Index = Rng.RandRange(0, MutantPalette.Num() - 1);
		const FLinearColor Jittered = GrimCreatureMath::JitterColor(MutantPalette[Index], Rng, Roll.HueJitterDegrees, Roll.SaturationJitter, Roll.ValueJitter);
		FGrimCreatureRegionColor& Out = Child.Colors[Region];
		Out.PaletteIndex = static_cast<uint8>(Index);
		Out.bMutant = true;
		Out.Color = (!RegionJitter.IsValidIndex(Region) || RegionJitter[Region]) ? Jittered : MutantPalette[Index];
	}
	Child.bMutant = Child.Colors.ContainsByPredicate([](const FGrimCreatureRegionColor& Color) { return Color.bMutant; });

	// 7. 성격은 새로(Q27 — 개체마다)
	Child.Personality = GrimBreedingMathLocal::RollPersonality(Rng);

	// 8. 이름 · 길들이기 · 핏줄
	Child.OwnerId = Mother.OwnerId.IsEmpty() ? Father.OwnerId : Mother.OwnerId;
	Child.Loyalty = FMath::Clamp(Tuning.ChildLoyalty, 0.f, 100.f);
	Child.Generation = FMath::Max(Mother.Generation, Father.Generation) + 1;
	Child.MotherSeed = Mother.Seed;
	Child.FatherSeed = Father.Seed;
	Child.Seed = GrimBreedingMathLocal::RollSeed(Rng);
	return Child;
}

int32 GrimBreedingMath::PickFreshSeed(int32 Wanted, const TSet<int32>& Taken, FRandomStream& Rng)
{
	int32 Seed = Wanted != 0 ? Wanted : GrimBreedingMathLocal::RollSeed(Rng);
	// 21억 가운데 몇 백이 차 있을 뿐이라 거의 늘 한 번에 끝난다. 그래도 끝없이 돌지 않게 센다.
	for (int32 Try = 0; Try < 1000 && Taken.Contains(Seed); ++Try)
	{
		Seed = GrimBreedingMathLocal::RollSeed(Rng);
	}
	return Seed;
}

float GrimBreedingMath::GetProgress(float Elapsed, float Total)
{
	return Total > 0.f ? FMath::Clamp(Elapsed / Total, 0.f, 1.f) : 0.f;
}

FString GrimBreedingMath::DescribeColors(const FGrimCreatureInstance& Instance)
{
	TArray<FString> Parts;
	for (int32 Region = 0; Region < Instance.Colors.Num(); ++Region)
	{
		const FGrimCreatureRegionColor& Color = Instance.Colors[Region];
		Parts.Add(FString::Printf(TEXT("%d:%d%s#%s"), Region, Color.PaletteIndex, Color.bMutant ? TEXT("m") : TEXT(""), *Color.Color.ToFColor(true).ToHex().Left(6)));
	}
	return FString::Join(Parts, TEXT(" "));
}

#undef LOCTEXT_NAMESPACE
