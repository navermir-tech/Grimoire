#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Creatures/Breeding/GrimBreedingMath.h"
#include "Creatures/Breeding/GrimBreedingPen.h"
#include "Creatures/Breeding/GrimBreedingSettings.h"
#include "Creatures/GrimCreatureMath.h"
#include "Creatures/GrimCreatureSettings.h"
#include "Creatures/GrimCreatureSpecies.h"
#include "Creatures/GrimTamingMath.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"

namespace GrimBreedingTest // 유니티 빌드 이름 충돌 방지
{
	constexpr EAutomationTestFlags Flags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	FGrimCreatureRegionColor MakeColor(uint8 Index, const FLinearColor& Color, bool bMutant = false)
	{
		FGrimCreatureRegionColor Out;
		Out.PaletteIndex = Index;
		Out.Color = Color;
		Out.bMutant = bMutant;
		return Out;
	}

	/** 영역 넷 — 어미는 빨강 계열, 아비는 파랑 계열(영역마다 다른 번호) */
	void MakeParents(FGrimCreatureInstance& Mother, FGrimCreatureInstance& Father)
	{
		Mother = FGrimCreatureInstance();
		Mother.SpeciesId = TEXT("Kelpie");
		Mother.Seed = 101;
		Mother.Sex = EGrimCreatureSex::Female;
		Mother.SizeScale = 0.92f;
		Mother.StatScale = 0.96f;
		Mother.OwnerId = TEXT("P1");
		Mother.Loyalty = 60.f;
		Father = Mother;
		Father.Seed = 202;
		Father.Sex = EGrimCreatureSex::Male;
		Father.SizeScale = 1.08f;
		Father.StatScale = 1.04f;
		for (int32 Region = 0; Region < 4; ++Region)
		{
			Mother.Colors.Add(MakeColor(static_cast<uint8>(Region), FLinearColor(0.8f, 0.1f * Region, 0.1f)));
			Father.Colors.Add(MakeColor(static_cast<uint8>(4 + Region), FLinearColor(0.1f, 0.1f * Region, 0.8f)));
		}
	}

	bool SameColor(const FGrimCreatureRegionColor& A, const FGrimCreatureRegionColor& B)
	{
		return A.PaletteIndex == B.PaletteIndex && A.bMutant == B.bMutant && A.Color.Equals(B.Color, 1e-6f);
	}

	FGrimBreedingTuning DefaultTuning()
	{
		// 설정 파일과 같은 값으로 고정 — ini 를 바꿔도 이 테스트는 스펙 값(Q8)을 본다.
		FGrimBreedingTuning Tuning;
		Tuning.BreedSeconds = 1200.f;
		Tuning.LegendaryTimeScale = 3.f;
		Tuning.MinLoyalty = 50.f;
		Tuning.MaleChance = 0.5f;
		Tuning.SizeSpread = 0.05f;
		Tuning.MutantChance = 0.03f;
		Tuning.MutantChancePerMutantParent = 0.03f;
		return Tuning;
	}

	const TArray<FLinearColor>& MutantPalette()
	{
		static const TArray<FLinearColor> Palette = { FLinearColor(0.1f, 0.9f, 0.2f), FLinearColor(0.9f, 0.9f, 0.1f), FLinearColor(0.7f, 0.1f, 0.9f) };
		return Palette;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimBreedingInheritTest, "Grimoire.Breeding.Math.Inherit", GrimBreedingTest::Flags)
bool FGrimBreedingInheritTest::RunTest(const FString& Parameters)
{
	using namespace GrimBreedingTest;
	FGrimCreatureInstance Mother;
	FGrimCreatureInstance Father;
	MakeParents(Mother, Father);
	const FGrimBreedingTuning Tuning = DefaultTuning();
	const FGrimCreatureRollTuning Roll;
	const TArray<bool> Jitter = { true, true, true, true };

	constexpr int32 Rolls = 10000;
	int32 Males = 0;
	int32 Mutants = 0;
	int32 BadColor = 0;
	int32 BadSize = 0;
	int32 BadStat = 0;
	int32 FromMother = 0;
	int32 PickedParentStat = 0;
	TSet<int32> Seeds;
	FRandomStream Rng(424242);
	for (int32 i = 0; i < Rolls; ++i)
	{
		const FGrimCreatureInstance Child = GrimBreedingMath::MakeChild(Mother, Father, Rng, Tuning, Roll, MutantPalette(), Jitter);
		Males += Child.Sex == EGrimCreatureSex::Male ? 1 : 0;
		Mutants += Child.bMutant ? 1 : 0;
		Seeds.Add(Child.Seed);
		for (int32 Region = 0; Region < 4; ++Region)
		{
			const FGrimCreatureRegionColor& C = Child.Colors[Region];
			const bool bMother = SameColor(C, Mother.Colors[Region]);
			const bool bFather = SameColor(C, Father.Colors[Region]);
			FromMother += bMother ? 1 : 0;
			// 돌연변이가 든 영역만 부모 밖 색이 될 수 있다.
			BadColor += (!bMother && !bFather && !C.bMutant) ? 1 : 0;
		}
		const float Average = (Mother.SizeScale + Father.SizeScale) * 0.5f;
		BadSize += (Child.SizeScale < Average - 0.05f - KINDA_SMALL_NUMBER || Child.SizeScale > Average + 0.05f + KINDA_SMALL_NUMBER) ? 1 : 0;
		BadStat += (Child.StatScale < Mother.StatScale - KINDA_SMALL_NUMBER || Child.StatScale > Father.StatScale + KINDA_SMALL_NUMBER) ? 1 : 0;
		PickedParentStat += (FMath::IsNearlyEqual(Child.StatScale, Mother.StatScale) || FMath::IsNearlyEqual(Child.StatScale, Father.StatScale)) ? 1 : 0;
		if (i == 0)
		{
			TestEqual(TEXT("세대 = 부모 큰 세대 + 1"), Child.Generation, 1);
			TestEqual(TEXT("어미 씨앗"), Child.MotherSeed, Mother.Seed);
			TestEqual(TEXT("아비 씨앗"), Child.FatherSeed, Father.Seed);
			TestEqual(TEXT("주인은 부모의 주인"), Child.OwnerId, Mother.OwnerId);
			TestEqual(TEXT("처음 충성도 50"), Child.Loyalty, 50.f);
			TestEqual(TEXT("종은 부모의 종"), Child.SpeciesId, Mother.SpeciesId);
			TestNotEqual(TEXT("씨앗은 0 이 아니다"), Child.Seed, 0);
		}
	}
	const float MaleRatio = static_cast<float>(Males) / Rolls;
	const float MutantRatio = static_cast<float>(Mutants) / Rolls;
	AddInfo(FString::Printf(TEXT("1만 번: 수컷 %.2f %% · 돌연변이 %.2f %% · 어미 색 %.1f %% · 능력치 부모 그대로 %.1f %%"), MaleRatio * 100.f, MutantRatio * 100.f,
		FromMother * 100.f / (Rolls * 4), PickedParentStat * 100.f / Rolls));
	TestTrue(TEXT("성별 48 ~ 52 %"), MaleRatio >= 0.48f && MaleRatio <= 0.52f);
	TestTrue(TEXT("돌연변이 2.5 ~ 3.5 %"), MutantRatio >= 0.025f && MutantRatio <= 0.035f);
	TestEqual(TEXT("색은 영역마다 부모 가운데 하나(돌연변이 영역 빼고)"), BadColor, 0);
	TestTrue(TEXT("색은 어미 · 아비 반반쯤(45 ~ 55 %)"), FromMother >= Rolls * 4 * 0.45f && FromMother <= Rolls * 4 * 0.55f);
	TestEqual(TEXT("크기는 부모 평균 ± 0.05"), BadSize, 0);
	TestEqual(TEXT("능력치는 부모 하나 또는 그 사이"), BadStat, 0);
	TestTrue(TEXT("능력치를 부모 그대로 받는 일이 있다(40 ~ 60 %)"), PickedParentStat >= Rolls * 0.4f && PickedParentStat <= Rolls * 0.6f);
	TestTrue(TEXT("씨앗이 거의 겹치지 않는다"), Seeds.Num() >= Rolls - 2);

	// 돌연변이 부모 — 한 마리당 +3 %. 물려받은 돌연변이 색도 돌연변이로 친다.
	FGrimCreatureInstance MutantMother = Mother;
	MutantMother.bMutant = true;
	TestTrue(TEXT("돌연변이 부모 하나 = 6 %"), FMath::IsNearlyEqual(GrimBreedingMath::GetMutantChance(MutantMother, Father, Tuning), 0.06f));
	FGrimCreatureInstance MutantFather = Father;
	MutantFather.bMutant = true;
	TestTrue(TEXT("둘 다 = 9 %"), FMath::IsNearlyEqual(GrimBreedingMath::GetMutantChance(MutantMother, MutantFather, Tuning), 0.09f));
	MutantMother.Colors[2] = MakeColor(1, MutantPalette()[1], true);
	int32 NewMutations = 0;
	int32 Inherited = 0;
	FRandomStream Rng2(77);
	for (int32 i = 0; i < Rolls; ++i)
	{
		const FGrimCreatureInstance Child = GrimBreedingMath::MakeChild(MutantMother, Father, Rng2, Tuning, Roll, MutantPalette(), Jitter);
		const bool bInheritedColor = SameColor(Child.Colors[2], MutantMother.Colors[2]);
		Inherited += bInheritedColor ? 1 : 0;
		const int32 MutantRegions = Child.Colors.FilterByPredicate([](const FGrimCreatureRegionColor& C) { return C.bMutant; }).Num();
		NewMutations += (MutantRegions > (bInheritedColor ? 1 : 0)) ? 1 : 0;
		if (bInheritedColor && !Child.bMutant)
		{
			AddError(TEXT("돌연변이 색을 물려받았는데 돌연변이가 아니다"));
			break;
		}
	}
	AddInfo(FString::Printf(TEXT("돌연변이 어미: 새 돌연변이 %.2f %% · 변이 색 물림 %.1f %%"), NewMutations * 100.f / Rolls, Inherited * 100.f / Rolls));
	TestTrue(TEXT("돌연변이 어미 → 새 돌연변이 5 ~ 7 %(영역이 겹치면 조금 덜 보인다)"), NewMutations >= Rolls * 0.045f && NewMutations <= Rolls * 0.07f);

	// 같은 난수 = 같은 새끼(서버 굴림 재현)
	FRandomStream A(9);
	FRandomStream B(9);
	const FGrimCreatureInstance C1 = GrimBreedingMath::MakeChild(Mother, Father, A, Tuning, Roll, MutantPalette(), Jitter);
	const FGrimCreatureInstance C2 = GrimBreedingMath::MakeChild(Mother, Father, B, Tuning, Roll, MutantPalette(), Jitter);
	TestEqual(TEXT("같은 난수 → 같은 씨앗"), C1.Seed, C2.Seed);
	TestEqual(TEXT("같은 난수 → 같은 색"), GrimBreedingMath::DescribeColors(C1), GrimBreedingMath::DescribeColors(C2));

	// 겹치지 않는 씨앗
	TSet<int32> Taken = { 0, 5, 6 };
	FRandomStream SeedRng(1);
	TestEqual(TEXT("겹치지 않으면 그대로"), GrimBreedingMath::PickFreshSeed(7, Taken, SeedRng), 7);
	const int32 Fresh = GrimBreedingMath::PickFreshSeed(5, Taken, SeedRng);
	TestTrue(TEXT("겹치면 새로(0 도 아님)"), !Taken.Contains(Fresh) && Fresh != 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimBreedingGiantTest, "Grimoire.Breeding.Math.Giant", GrimBreedingTest::Flags)
bool FGrimBreedingGiantTest::RunTest(const FString& Parameters)
{
	using namespace GrimBreedingTest;
	FGrimCreatureInstance Mother;
	FGrimCreatureInstance Father;
	MakeParents(Mother, Father);
	const FGrimCreatureRollTuning Roll;
	Father.bGiant = true;
	Father.SizeScale = 1.4f;
	Father.StatScale = 1.05f * Roll.GiantStatMultiplier;
	const FGrimBreedingTuning Tuning = DefaultTuning();
	int32 Giants = 0;
	int32 BadRange = 0;
	FRandomStream Rng(3);
	for (int32 i = 0; i < 10000; ++i)
	{
		const FGrimCreatureInstance Child = GrimBreedingMath::MakeChild(Mother, Father, Rng, Tuning, Roll, MutantPalette(), {});
		Giants += Child.bGiant ? 1 : 0;
		const bool bInRange = Child.bGiant ? (Child.SizeScale >= Roll.GiantSizeMin && Child.SizeScale <= Roll.GiantSizeMax)
			: (Child.SizeScale >= Roll.SizeMin && Child.SizeScale <= Roll.SizeMax);
		// 바탕 능력치는 부모의 바탕 사이(0.96 ~ 1.05), 거대 새끼만 거대 배율.
		const float Base = GrimBreedingMath::GetBaseStat(Child, Roll);
		BadRange += (!bInRange || Base < 0.96f - KINDA_SMALL_NUMBER || Base > 1.05f + KINDA_SMALL_NUMBER) ? 1 : 0;
	}
	AddInfo(FString::Printf(TEXT("거대 아비: 거대 새끼 %.1f %%"), Giants / 100.f));
	TestTrue(TEXT("거대 부모 하나 → 거대 새끼 8 ~ 12 %"), Giants >= 800 && Giants <= 1200);
	TestEqual(TEXT("크기 · 능력치가 범위 안"), BadRange, 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimBreedingPairTest, "Grimoire.Breeding.Math.Pair", GrimBreedingTest::Flags)
bool FGrimBreedingPairTest::RunTest(const FString& Parameters)
{
	using namespace GrimBreedingTest;
	FGrimCreatureInstance Mother;
	FGrimCreatureInstance Father;
	MakeParents(Mother, Father);
	TestEqual(TEXT("암수 · 같은 종 · 충성도 60 · 같은 주인 = 됨"), GrimBreedingMath::CheckPair(Mother, Father, 50.f, TEXT("P1")), EGrimBreedingBlock::Ok);
	TestEqual(TEXT("수 · 암 차례도 됨"), GrimBreedingMath::CheckPair(Father, Mother, 50.f, TEXT("P1")), EGrimBreedingBlock::Ok);

	FGrimCreatureInstance Other = Father;
	Other.SpeciesId = TEXT("Jackalope");
	TestEqual(TEXT("다른 종은 막힘"), GrimBreedingMath::CheckPair(Mother, Other, 50.f, TEXT("P1")), EGrimBreedingBlock::DifferentSpecies);
	Other = Father;
	Other.Sex = EGrimCreatureSex::Female;
	TestEqual(TEXT("같은 성별은 막힘"), GrimBreedingMath::CheckPair(Mother, Other, 50.f, TEXT("P1")), EGrimBreedingBlock::SameSex);
	Other = Father;
	Other.Loyalty = 49.f;
	TestEqual(TEXT("충성도 49 는 막힘"), GrimBreedingMath::CheckPair(Mother, Other, 50.f, TEXT("P1")), EGrimBreedingBlock::LowLoyalty);
	Other.Loyalty = 50.f;
	TestEqual(TEXT("충성도 50 은 됨"), GrimBreedingMath::CheckPair(Mother, Other, 50.f, TEXT("P1")), EGrimBreedingBlock::Ok);
	TestEqual(TEXT("남의 생물은 막힘"), GrimBreedingMath::CheckPair(Mother, Father, 50.f, TEXT("P2")), EGrimBreedingBlock::NotOwner);
	Other = Father;
	Other.OwnerId = TEXT("P2");
	TestEqual(TEXT("주인이 다른 둘은 막힘"), GrimBreedingMath::CheckPair(Mother, Other, 50.f, FString()), EGrimBreedingBlock::NotOwner);
	TestEqual(TEXT("같은 개체 둘"), GrimBreedingMath::CheckPair(Mother, Mother, 50.f, TEXT("P1")), EGrimBreedingBlock::SameCreature);
	TestEqual(TEXT("하나만 고름"), GrimBreedingMath::CheckPair(Mother, FGrimCreatureInstance(), 50.f, TEXT("P1")), EGrimBreedingBlock::Missing);
	// 까닭은 차례대로 먼저 걸린 것 하나: 종 → 성별 → 충성도
	Other = Mother;
	Other.Seed = 303;
	Other.SpeciesId = TEXT("Jackalope");
	Other.Loyalty = 10.f;
	TestEqual(TEXT("종 · 성별 · 충성도가 다 틀리면 종"), GrimBreedingMath::CheckPair(Mother, Other, 50.f, TEXT("P1")), EGrimBreedingBlock::DifferentSpecies);
	TestFalse(TEXT("까닭 글이 있다"), GrimBreedingMath::BlockText(EGrimBreedingBlock::LowLoyalty, 50.f).IsEmpty());
	TestTrue(TEXT("충성도 까닭에 기준 50"), GrimBreedingMath::BlockText(EGrimBreedingBlock::LowLoyalty, 50.f).ToString().Contains(TEXT("50")));

	// 시간
	const FGrimBreedingTuning Tuning = DefaultTuning();
	TestEqual(TEXT("보통 20분"), GrimBreedingMath::GetBreedSeconds(EGrimCreatureSizeClass::Medium, Tuning), 1200.f);
	TestEqual(TEXT("전설 60분"), GrimBreedingMath::GetBreedSeconds(EGrimCreatureSizeClass::Legendary, Tuning), 3600.f);
	TestEqual(TEXT("남은 시간 글"), GrimBreedingMath::FormatRemaining(1199.2f), FString(TEXT("20:00")));
	TestEqual(TEXT("한 시간 넘음"), GrimBreedingMath::FormatRemaining(3600.f), FString(TEXT("1:00:00")));
	TestEqual(TEXT("진행"), GrimBreedingMath::GetProgress(600.f, 1200.f), 0.5f);

	// 설정 파일 값이 스펙과 같다
	const FGrimBreedingTuning& Ini = UGrimBreedingSettings::Get()->Tuning;
	TestEqual(TEXT("ini 20분(Q8)"), Ini.BreedSeconds, 1200.f);
	TestEqual(TEXT("ini 전설 3배(Q161)"), Ini.LegendaryTimeScale, 3.f);
	TestEqual(TEXT("ini 충성도 50"), Ini.MinLoyalty, 50.f);
	TestEqual(TEXT("ini 돌연변이 3 %"), Ini.MutantChance, 0.03f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimBreedingSaveTest, "Grimoire.Breeding.Save", GrimBreedingTest::Flags)
bool FGrimBreedingSaveTest::RunTest(const FString& Parameters)
{
	using namespace GrimBreedingTest;
	FGrimCreatureInstance Mother;
	FGrimCreatureInstance Father;
	MakeParents(Mother, Father);
	FRandomStream Rng(5);
	FGrimBreedingTuning Tuning = DefaultTuning();
	Tuning.MutantChance = 1.f;
	const FGrimCreatureInstance Child = GrimBreedingMath::MakeChild(Mother, Father, Rng, Tuning, FGrimCreatureRollTuning(), MutantPalette(), {});
	TestTrue(TEXT("확률 100 % 면 돌연변이"), Child.bMutant);

	// 개체 기록 v2 — 색 · 크기 · 돌연변이 · 세대가 그대로
	TArray<FGrimOwnedCreatureRecord> Records;
	Records.AddDefaulted_GetRef().Instance = Child;
	TArray<uint8> Bytes;
	FMemoryWriter Writer(Bytes, true);
	TestTrue(TEXT("쓰기"), GrimTamingMath::SerializeOwnedRecords(Writer, Records));
	TArray<FGrimOwnedCreatureRecord> Loaded;
	FMemoryReader Reader(Bytes, true);
	if (!TestTrue(TEXT("읽기"), GrimTamingMath::SerializeOwnedRecords(Reader, Loaded)) || !TestEqual(TEXT("수"), Loaded.Num(), 1))
	{
		return false;
	}
	const FGrimCreatureInstance& Back = Loaded[0].Instance;
	TestEqual(TEXT("색 그대로"), GrimBreedingMath::DescribeColors(Back), GrimBreedingMath::DescribeColors(Child));
	TestTrue(TEXT("흔들린 색까지 그대로"), Back.Colors.Num() == Child.Colors.Num() && Back.Colors[0].Color == Child.Colors[0].Color);
	TestEqual(TEXT("크기 그대로"), Back.SizeScale, Child.SizeScale);
	TestEqual(TEXT("능력치 그대로"), Back.StatScale, Child.StatScale);
	TestEqual(TEXT("돌연변이 그대로"), Back.bMutant, Child.bMutant);
	TestEqual(TEXT("씨앗 그대로"), Back.Seed, Child.Seed);
	TestEqual(TEXT("세대"), Back.Generation, 1);
	TestEqual(TEXT("어미"), Back.MotherSeed, Mother.Seed);
	TestEqual(TEXT("아비"), Back.FatherSeed, Father.Seed);

	// 옛 형식(v1) — 핏줄 세 값이 없다. 지금 값 그대로 읽고 핏줄은 0(야생).
	TArray<uint8> OldBytes = Bytes;
	OldBytes.SetNum(OldBytes.Num() - 3 * sizeof(int32));
	TArray<FGrimOwnedCreatureRecord> OldLoaded;
	FMemoryReader OldReader(OldBytes, true);
	if (TestTrue(TEXT("v1 읽기"), GrimTamingMath::SerializeOwnedRecords(OldReader, OldLoaded, 1)) && TestEqual(TEXT("v1 수"), OldLoaded.Num(), 1))
	{
		TestEqual(TEXT("v1 색 그대로"), GrimBreedingMath::DescribeColors(OldLoaded[0].Instance), GrimBreedingMath::DescribeColors(Child));
		TestEqual(TEXT("v1 크기 그대로"), OldLoaded[0].Instance.SizeScale, Child.SizeScale);
		TestEqual(TEXT("v1 세대 0"), OldLoaded[0].Instance.Generation, 0);
		TestEqual(TEXT("v1 어미 0"), OldLoaded[0].Instance.MotherSeed, 0);
		TestEqual(TEXT("v1 충성도 그대로"), OldLoaded[0].Instance.Loyalty, Child.Loyalty);
	}
	// v1 바이트를 v2 로 읽으면 모자란다(버전을 꼭 넘겨야 하는 까닭).
	TArray<FGrimOwnedCreatureRecord> Wrong;
	FMemoryReader WrongReader(OldBytes, true);
	TestFalse(TEXT("v1 바이트를 v2 로 읽으면 실패"), GrimTamingMath::SerializeOwnedRecords(WrongReader, Wrong, 2));

	// 번식장 세이브: 기다리는 새끼 · 지난 시간
	EGrimBreedingState State = EGrimBreedingState::Waiting;
	FName Species = TEXT("Kelpie");
	int32 MotherSeed = 0;
	int32 FatherSeed = 0;
	FString Owner = TEXT("P1");
	float Elapsed = 0.f;
	float Total = 0.f;
	FGrimOwnedCreatureRecord Waiting;
	Waiting.Instance = Child;
	int32 Count = 3;
	TArray<uint8> PenBytes;
	FMemoryWriter PenWriter(PenBytes, true);
	TestTrue(TEXT("번식장 쓰기"), AGrimBreedingPen::SerializeState(PenWriter, 1, State, Species, MotherSeed, FatherSeed, Owner, Elapsed, Total, Waiting, Count));
	EGrimBreedingState S2 = EGrimBreedingState::Empty;
	FName Sp2;
	int32 M2 = 0;
	int32 F2 = 0;
	FString O2;
	float E2 = 0.f;
	float T2 = 0.f;
	FGrimOwnedCreatureRecord W2;
	int32 C2 = 0;
	FMemoryReader PenReader(PenBytes, true);
	TestTrue(TEXT("번식장 읽기"), AGrimBreedingPen::SerializeState(PenReader, 1, S2, Sp2, M2, F2, O2, E2, T2, W2, C2));
	TestEqual(TEXT("상태"), S2, EGrimBreedingState::Waiting);
	TestEqual(TEXT("기다리는 새끼 색"), GrimBreedingMath::DescribeColors(W2.Instance), GrimBreedingMath::DescribeColors(Child));
	TestEqual(TEXT("기다리는 새끼 씨앗"), W2.Instance.Seed, Child.Seed);
	TestEqual(TEXT("낳은 수"), C2, 3);

	// 번식 중 — 지난 시간이 이어진다
	State = EGrimBreedingState::Breeding;
	MotherSeed = 101;
	FatherSeed = 202;
	Elapsed = 734.5f;
	Total = 1200.f;
	Waiting = FGrimOwnedCreatureRecord();
	PenBytes.Reset();
	FMemoryWriter PenWriter2(PenBytes, true);
	AGrimBreedingPen::SerializeState(PenWriter2, 1, State, Species, MotherSeed, FatherSeed, Owner, Elapsed, Total, Waiting, Count);
	FMemoryReader PenReader2(PenBytes, true);
	TestTrue(TEXT("번식 중 읽기"), AGrimBreedingPen::SerializeState(PenReader2, 1, S2, Sp2, M2, F2, O2, E2, T2, W2, C2));
	TestEqual(TEXT("번식 중"), S2, EGrimBreedingState::Breeding);
	TestEqual(TEXT("지난 시간 그대로"), E2, 734.5f);
	TestEqual(TEXT("걸리는 시간 그대로"), T2, 1200.f);
	TestEqual(TEXT("부모"), M2 * 1000 + F2, 101 * 1000 + 202);
	TestFalse(TEXT("기다리는 새끼 없음"), W2.Instance.IsValid());

	// 잘린 바이트는 실패
	TArray<uint8> Cut = PenBytes;
	Cut.SetNum(Cut.Num() / 2);
	FMemoryReader CutReader(Cut, true);
	TestFalse(TEXT("잘린 번식장 세이브는 실패"), AGrimBreedingPen::SerializeState(CutReader, 1, S2, Sp2, M2, F2, O2, E2, T2, W2, C2));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimBreedingKelpieTest, "Grimoire.Breeding.Kelpie", GrimBreedingTest::Flags)
bool FGrimBreedingKelpieTest::RunTest(const FString& Parameters)
{
	const UGrimCreatureSettings* Settings = UGrimCreatureSettings::Get();
	const UGrimCreatureSpecies* Kelpie = Settings->FindSpecies(TEXT("Kelpie"));
	if (!TestNotNull(TEXT("켈피 종"), Kelpie))
	{
		return false;
	}
	// 실제 종 데이터로 굴린 암수 → 새끼 색이 부모 가운데 하나, 돌연변이 확률 100 % 면 변이 팔레트 색.
	FGrimCreatureInstance Mother;
	FGrimCreatureInstance Father;
	for (int32 Seed = 6100; Seed < 6300 && (!Mother.IsValid() || !Father.IsValid()); ++Seed)
	{
		const FGrimCreatureInstance I = GrimCreatureMath::RollInstance(*Kelpie, Seed, Settings->Roll);
		FGrimCreatureInstance& Slot = I.Sex == EGrimCreatureSex::Male ? Father : Mother;
		if (!Slot.IsValid() && !I.bMutant)
		{
			Slot = I;
		}
	}
	if (!TestTrue(TEXT("암수를 찾음"), Mother.IsValid() && Father.IsValid()))
	{
		return false;
	}
	Mother.OwnerId = Father.OwnerId = TEXT("P1");
	Mother.Loyalty = Father.Loyalty = 60.f;
	TArray<bool> Jitter;
	for (const FGrimCreatureColorRegion& Region : Kelpie->ColorRegions)
	{
		Jitter.Add(Region.bJitter);
	}
	TestTrue(TEXT("켈피에 변이 팔레트가 있다(돌연변이 일꾼 「M5 완료」)"), !Kelpie->MutantPalette.IsEmpty());
	FGrimBreedingTuning Tuning = UGrimBreedingSettings::Get()->Tuning;
	Tuning.MutantChance = 1.f;
	FRandomStream Rng(11);
	int32 Bad = 0;
	for (int32 i = 0; i < 200; ++i)
	{
		const FGrimCreatureInstance Child = GrimBreedingMath::MakeChild(Mother, Father, Rng, Tuning, Settings->Roll, Kelpie->MutantPalette, Jitter);
		Bad += Child.bMutant ? 0 : 1;
		for (int32 Region = 0; Region < Child.Colors.Num(); ++Region)
		{
			const FGrimCreatureRegionColor& C = Child.Colors[Region];
			const bool bParent = C.Color == Mother.Colors[Region].Color || C.Color == Father.Colors[Region].Color; // Equals(x, 0) 은 「차이 < 0」 이라 늘 거짓
			Bad += (bParent || C.bMutant) ? 0 : 1;
		}
		// 함정: 씨앗으로 다시 굴리면 다른 색이 된다 — 몸은 기록의 색을 써야 한다.
		if (i == 0)
		{
			const FGrimCreatureInstance Rerolled = GrimCreatureMath::RollInstance(*Kelpie, Child.Seed, Settings->Roll);
			AddInfo(FString::Printf(TEXT("새끼 %s · 같은 씨앗을 다시 굴리면 %s"), *GrimBreedingMath::DescribeColors(Child), *GrimBreedingMath::DescribeColors(Rerolled)));
		}
	}
	TestEqual(TEXT("모두 돌연변이 · 색은 부모 또는 변이"), Bad, 0);
	return true;
}

#endif
