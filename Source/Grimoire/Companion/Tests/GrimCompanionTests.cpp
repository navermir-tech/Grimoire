#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Companion/GrimCompanionMath.h"
#include "Companion/GrimCompanionSettings.h"
#include "Companion/GrimCompanionTags.h"
#include "Companion/GrimGemewAnimInstance.h"
#include "Companion/GrimGemewBody.h"
#include "Engine/DataTable.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/SkeletalMeshSocket.h"
#include "Items/GrimItemStatics.h"

namespace GrimCompanionTestsLocal
{
	constexpr EAutomationTestFlags PureFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;

	FGrimGemewFollowTuning Tuning()
	{
		FGrimGemewFollowTuning T;
		T.StartDistance = 300.f;
		T.StopDistance = 170.f;
		T.RunDistance = 650.f;
		T.TeleportDistance = 4000.f;
		T.TeleportStuckSeconds = 6.f;
		T.MaxStepUp = 100.f;
		T.BlockedFlySeconds = 0.8f;
		T.OwnerFallGlideSeconds = 0.45f;
		T.GlideDownHeight = 250.f;
		return T;
	}

	FGrimGemewLineRow Line(FName Branch, int32 Variant, FName Mood = NAME_None, EGrimGemewLineKind Kind = EGrimGemewLineKind::Talk)
	{
		FGrimGemewLineRow Row;
		Row.Branch = Branch;
		Row.Variant = Variant;
		Row.Mood = Mood;
		Row.Kind = Kind;
		Row.Text = TEXT("x");
		return Row;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCompanionFollowTest, "Grimoire.Companion.Math.Follow", GrimCompanionTestsLocal::PureFlags)
bool FGrimCompanionFollowTest::RunTest(const FString& Parameters)
{
	using namespace GrimCompanionMath;
	const FGrimGemewFollowTuning T = GrimCompanionTestsLocal::Tuning();
	FGrimGemewFollowInput In;

	In.Distance2D = 200.f;
	TestEqual(TEXT("멈춰 있으면 시작 거리 안은 그대로"), DecideFollowMove(In, T), EGrimGemewMove::Stay);
	In.bMoving = true;
	TestEqual(TEXT("움직이는 중이면 멈춤 거리까지 간다"), DecideFollowMove(In, T), EGrimGemewMove::Walk);
	In.Distance2D = 160.f;
	TestEqual(TEXT("멈춤 거리 안 — 선다"), DecideFollowMove(In, T), EGrimGemewMove::Stay);
	In.Distance2D = 900.f;
	TestEqual(TEXT("멀면 뛴다"), DecideFollowMove(In, T), EGrimGemewMove::Run);
	In.Distance2D = 5000.f;
	TestEqual(TEXT("너무 멀면 옮긴다"), DecideFollowMove(In, T), EGrimGemewMove::Teleport);

	// 날기 — 1 m 넘는 턱 · 막힘 · 물 · 활공
	In = FGrimGemewFollowInput();
	In.Distance2D = 150.f;
	In.HeightDiff = 140.f;
	TestEqual(TEXT("주인이 1 m 넘는 턱 위 — 가까워도 난다"), DecideFollowMove(In, T), EGrimGemewMove::Fly);
	In.HeightDiff = 60.f;
	TestEqual(TEXT("60 cm 턱은 걸어 오른다(가까우면 그대로)"), DecideFollowMove(In, T), EGrimGemewMove::Stay);
	In.Distance2D = 500.f;
	In.BlockedSeconds = 1.f;
	TestEqual(TEXT("앞이 막혀 못 가면 날아 넘는다"), DecideFollowMove(In, T), EGrimGemewMove::Fly);
	In.BlockedSeconds = 7.f;
	TestEqual(TEXT("오래 막히면 옮긴다"), DecideFollowMove(In, T), EGrimGemewMove::Teleport);
	In = FGrimGemewFollowInput();
	In.Distance2D = 100.f;
	In.bWater = true;
	TestEqual(TEXT("물 위 — 멈춰 있어도 떠 있다"), DecideFollowMove(In, T), EGrimGemewMove::HoverWater);
	In.bWater = false;
	In.OwnerFallingSeconds = 0.6f;
	TestEqual(TEXT("주인이 떨어진다 — 따라 활공"), DecideFollowMove(In, T), EGrimGemewMove::Glide);
	In.OwnerFallingSeconds = 0.2f;
	TestEqual(TEXT("잠깐 뛰는 것은 활공 아님"), DecideFollowMove(In, T), EGrimGemewMove::Stay);
	In.OwnerFallingSeconds = 0.f;
	In.Distance2D = 400.f;
	In.HeightDiff = -400.f;
	TestEqual(TEXT("주인이 절벽 아래 — 활공해 내려간다"), DecideFollowMove(In, T), EGrimGemewMove::Glide);
	TestTrue(TEXT("날기 이동 표시"), IsFlyingMove(EGrimGemewMove::HoverWater) && IsFlyingMove(EGrimGemewMove::Glide) && !IsFlyingMove(EGrimGemewMove::Run));

	const FVector Right = CalcFollowSpot(FVector::ZeroVector, 0.f, FVector2D(-120.f, 110.f), true);
	const FVector Left = CalcFollowSpot(FVector::ZeroVector, 90.f, FVector2D(-120.f, 110.f), false);
	TestTrue(TEXT("오른쪽 뒤"), Right.Equals(FVector(-120.f, 110.f, 0.f), 0.1f));
	TestTrue(TEXT("주인이 +Y 를 보면 왼쪽 뒤 = (110, -120)"), Left.Equals(FVector(110.f, -120.f, 0.f), 0.1f));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCompanionSpeakTest, "Grimoire.Companion.Math.Speak", GrimCompanionTestsLocal::PureFlags)
bool FGrimCompanionSpeakTest::RunTest(const FString& Parameters)
{
	using namespace GrimCompanionMath;
	TestTrue(TEXT("평소엔 말한다"), CanSpeak(EGrimGemewLineKind::Talk, false, false));
	TestFalse(TEXT("싸움 중엔 인사 안 함"), CanSpeak(EGrimGemewLineKind::Talk, true, false));
	TestFalse(TEXT("싸움 중엔 발견 알리기 안 함"), CanSpeak(EGrimGemewLineKind::Discovery, true, false));
	TestTrue(TEXT("싸움 중에도 위험 알리기는 한다"), CanSpeak(EGrimGemewLineKind::Danger, true, false));
	TestFalse(TEXT("대화 · 컷신 중엔 위험도 말하지 않는다"), CanSpeak(EGrimGemewLineKind::Danger, false, true));
	TestTrue(TEXT("말한 적 없음"), IsBranchReady(-1.0, 30.f, 5.0));
	TestFalse(TEXT("쉬는 시간 안"), IsBranchReady(10.0, 30.f, 30.0));
	TestTrue(TEXT("쉬는 시간 끝"), IsBranchReady(10.0, 30.f, 40.0));

	using namespace GrimCompanionTestsLocal;
	const FGrimGemewLineRow G0 = Line(TEXT("Gift"), 0);
	const FGrimGemewLineRow G1 = Line(TEXT("Gift"), 1);
	const FGrimGemewLineRow GSulky = Line(TEXT("Gift"), 3, TEXT("Sulky"));
	const FGrimGemewLineRow Other = Line(TEXT("Pet"), 0);
	TArray<TPair<FName, const FGrimGemewLineRow*>> Rows = { { TEXT("Gift_0"), &G0 }, { TEXT("Gift_1"), &G1 }, { TEXT("Gift_3"), &GSulky }, { TEXT("Pet_0"), &Other } };
	TestEqual(TEXT("서운하면 서운한 줄"), PickLine(Rows, TEXT("Gift"), EGrimGemewMood::Sulky, INDEX_NONE, 0.f), FName(TEXT("Gift_3")));
	TestEqual(TEXT("평온 — 기분 없는 줄 중 첫째"), PickLine(Rows, TEXT("Gift"), EGrimGemewMood::Calm, INDEX_NONE, 0.f), FName(TEXT("Gift_0")));
	TestEqual(TEXT("바로 앞 변형은 다시 안 고른다"), PickLine(Rows, TEXT("Gift"), EGrimGemewMood::Calm, 0, 0.f), FName(TEXT("Gift_1")));
	TestEqual(TEXT("Roll 끝 = 마지막"), PickLine(Rows, TEXT("Gift"), EGrimGemewMood::Calm, INDEX_NONE, 1.f), FName(TEXT("Gift_1")));
	TestEqual(TEXT("줄 하나뿐이면 앞 변형이라도"), PickLine(Rows, TEXT("Pet"), EGrimGemewMood::Calm, 0, 0.5f), FName(TEXT("Pet_0")));
	TestEqual(TEXT("없는 갈래"), PickLine(Rows, TEXT("Nope"), EGrimGemewMood::Calm, INDEX_NONE, 0.5f), FName(NAME_None));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCompanionGiftTest, "Grimoire.Companion.Math.Gift", GrimCompanionTestsLocal::PureFlags)
bool FGrimCompanionGiftTest::RunTest(const FString& Parameters)
{
	using namespace GrimCompanionMath;
	FGrimGemewGiftRow Rare;
	Rare.Item = TEXT("MandrakeLeaf");
	Rare.Source = EGrimGemewGiftSource::Rare;
	Rare.Weight = 20.f;
	FGrimGemewGiftRow Food;
	Food.Item = TEXT("Apple");
	Food.Source = EGrimGemewGiftSource::Food;
	Food.Weight = 10.f;
	FGrimGemewGiftRow Fallback;
	Fallback.Item = TEXT("Stone");
	Fallback.Source = EGrimGemewGiftSource::Fallback;
	Fallback.Weight = 30.f;
	Fallback.CountMin = 1;
	Fallback.CountMax = 3;
	const TArray<const FGrimGemewGiftRow*> Rows = { &Rare, &Food, &Fallback };

	// 채집점 80 · 드문 것 20 · 먹을 것 10 = 110 (대신할 것은 채집점이 있으면 빠짐)
	FGiftChoice Choice = ChooseGift(TEXT("Herb"), 1, 2, 80.f, Rows, false, 6.f, 0.f, 0.f);
	TestEqual(TEXT("앞 0 = 채집점 것"), Choice.Item, FName(TEXT("Herb")));
	TestTrue(TEXT("채집점 표시"), Choice.bFromHarvest);
	TestEqual(TEXT("개수 최소"), Choice.Count, 1);
	Choice = ChooseGift(TEXT("Herb"), 1, 2, 80.f, Rows, false, 6.f, 0.75f, 0.99f);
	TestEqual(TEXT("0.75 × 110 = 82.5 → 드문 것"), Choice.Item, FName(TEXT("MandrakeLeaf")));
	Choice = ChooseGift(TEXT("Herb"), 1, 2, 80.f, Rows, false, 6.f, 0.95f, 0.f);
	TestEqual(TEXT("0.95 × 110 = 104.5 → 먹을 것"), Choice.Item, FName(TEXT("Apple")));
	// 배고프면 먹을 것 ×6 = 60 → 80 · 20 · 60 = 160, 0.7 × 160 = 112 → 먹을 것
	Choice = ChooseGift(TEXT("Herb"), 1, 2, 80.f, Rows, true, 6.f, 0.7f, 0.f);
	TestEqual(TEXT("배고프면 먹을 것 쪽"), Choice.Item, FName(TEXT("Apple")));
	// 채집점이 없으면 대신할 것도 — 20 · 10 · 30 = 60, 0.9 × 60 = 54 → 돌
	Choice = ChooseGift(NAME_None, 1, 1, 80.f, Rows, false, 6.f, 0.9f, 0.99f);
	TestEqual(TEXT("채집점 없음 — 대신할 것"), Choice.Item, FName(TEXT("Stone")));
	TestEqual(TEXT("개수 최대(3)"), Choice.Count, 3);
	TestFalse(TEXT("표 것"), Choice.bFromHarvest);
	Choice = ChooseGift(NAME_None, 1, 1, 80.f, {}, false, 6.f, 0.5f, 0.5f);
	TestEqual(TEXT("아무것도 없으면 빈손"), Choice.Item, FName(NAME_None));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCompanionMoodTest, "Grimoire.Companion.Math.Mood", GrimCompanionTestsLocal::PureFlags)
bool FGrimCompanionMoodTest::RunTest(const FString& Parameters)
{
	using namespace GrimCompanionMath;
	FGrimGemewMoodTuning Tuning;
	Tuning.TickSeconds = 5.f;
	Tuning.EmotionDecayPerSecond = 0.1f;
	Tuning.SulkyBelow = 25.f;
	Tuning.JoyAbove = 85.f;
	Tuning.RestMood = 60.f;
	Tuning.RestPerTick = 1.f;

	FGrimGemewMoodEventRow Pet;
	Pet.Emotion = TEXT("Affection");
	Pet.Strength = 0.8f;
	Pet.MoodDelta = 10.f;
	Pet.BondDelta = 0.5f;
	Pet.CooldownSeconds = 8.f;
	Pet.DailyCap = 2;
	FGrimGemewMoodEventRow Wet;
	Wet.Emotion = TEXT("Sulky");
	Wet.Strength = 0.6f;
	Wet.MoodDelta = -50.f;
	Wet.BondDelta = -5.f; // 유대는 내리지 않는다

	FGrimGemewMoodState State;
	State.Mood = 60.f;
	TestTrue(TEXT("쓰다듬기 셈"), ApplyMoodEvent(State, TEXT("Pet"), Pet, 0.0, 1));
	TestEqual(TEXT("기분 +10"), State.Mood, 70.f);
	TestEqual(TEXT("유대 +0.5"), State.Bond, 0.5f);
	TestEqual(TEXT("감정 = 애정"), ResolveMood(State, false, Tuning), EGrimGemewMood::Affection);
	TestFalse(TEXT("쉬는 시간 안엔 안 셈"), ApplyMoodEvent(State, TEXT("Pet"), Pet, 3.0, 1));
	TestTrue(TEXT("둘째"), ApplyMoodEvent(State, TEXT("Pet"), Pet, 10.0, 1));
	TestFalse(TEXT("하루 두 번까지"), ApplyMoodEvent(State, TEXT("Pet"), Pet, 30.0, 1));
	TestTrue(TEXT("다음 날 다시"), ApplyMoodEvent(State, TEXT("Pet"), Pet, 40.0, 2));
	const float BondBefore = State.Bond;
	TestTrue(TEXT("젖음"), ApplyMoodEvent(State, TEXT("Wet"), Wet, 50.0, 2));
	TestEqual(TEXT("유대는 내리지 않는다"), State.Bond, BondBefore);
	TestEqual(TEXT("감정 = 서운함"), ResolveMood(State, false, Tuning), EGrimGemewMood::Sulky);
	// 감정이 식으면 바탕 감정 — 기분 값이 낮지 않으면 평온
	State.EmotionStrength = 0.f;
	State.Mood = 50.f;
	TestEqual(TEXT("바탕 = 평온"), ResolveMood(State, false, Tuning), EGrimGemewMood::Calm);
	TestEqual(TEXT("밤 · 할 일 없음 = 졸림"), ResolveMood(State, true, Tuning), EGrimGemewMood::Sleepy);
	State.Mood = 10.f;
	TestEqual(TEXT("기분 값이 낮으면 바탕 = 서운함(그래도 떠나지 않음)"), ResolveMood(State, false, Tuning), EGrimGemewMood::Sulky);
	State.Mood = 95.f;
	TestEqual(TEXT("높으면 기쁨"), ResolveMood(State, false, Tuning), EGrimGemewMood::Joy);
	// 주기: 세기 줄고 기분 값은 쉬는 값 쪽으로
	State.EmotionStrength = 0.5f;
	TickMood(State, 5.f, Tuning);
	TestTrue(TEXT("세기 0.5 → 0"), FMath::IsNearlyZero(State.EmotionStrength));
	TestEqual(TEXT("95 → 94(주기마다 1)"), State.Mood, 94.f);
	TestTrue(TEXT("밤 23시 졸린 시간"), IsSleepyHour(23.f, 22.f, 5.f));
	TestTrue(TEXT("새벽 3시 졸린 시간"), IsSleepyHour(3.f, 22.f, 5.f));
	TestFalse(TEXT("낮 12시 아님"), IsSleepyHour(12.f, 22.f, 5.f));

	EGrimGemewMood Parsed;
	for (EGrimGemewMood Mood : TEnumRange<EGrimGemewMood>())
	{
		TestTrue(*FString::Printf(TEXT("이름 왕복 %s"), *MoodName(Mood).ToString()), ParseMood(MoodName(Mood), Parsed) && Parsed == Mood);
		TestTrue(TEXT("태그 Companion.Mood.*"), MoodTag(Mood).MatchesTag(GrimCompanionTags::Companion_Mood));
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCompanionRulesTest, "Grimoire.Companion.Math.Rules", GrimCompanionTestsLocal::PureFlags)
bool FGrimCompanionRulesTest::RunTest(const FString& Parameters)
{
	using namespace GrimCompanionMath;
	TestEqual(TEXT("주인 — 좋아함"), DecidePet(true, 0, 5), EPetReaction::Accept);
	TestEqual(TEXT("주인 — 다섯 번 넘으면 귀찮음(연출만)"), DecidePet(true, 5, 5), EPetReaction::TooMuch);
	TestEqual(TEXT("남 — 피함"), DecidePet(false, 0, 5), EPetReaction::Dodge);
	TestEqual(TEXT("이름 다듬기"), SanitizeName(TEXT("  나비\n "), 12), FString(TEXT("나비")));
	TestEqual(TEXT("이름 길이"), SanitizeName(TEXT("아주아주아주아주긴이름입니다"), 6), FString(TEXT("아주아주아주")));
	TestEqual(TEXT("빈 이름"), SanitizeName(TEXT("   "), 12), FString());
	TestEqual(TEXT("20 단계 = 나타남"), MeetStepFor(TEXT("Tutorial"), 20, TEXT("Tutorial"), 20, 22), EMeetStep::Appear);
	TestEqual(TEXT("22 단계 = 따라오기"), MeetStepFor(TEXT("Tutorial"), 22, TEXT("Tutorial"), 20, 22), EMeetStep::StartFollow);
	TestEqual(TEXT("21 단계 = 없음"), MeetStepFor(TEXT("Tutorial"), 21, TEXT("Tutorial"), 20, 22), EMeetStep::None);
	TestEqual(TEXT("다른 퀘스트"), MeetStepFor(TEXT("Trial_Circle2"), 20, TEXT("Tutorial"), 20, 22), EMeetStep::None);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCompanionDataTest, "Grimoire.Companion.Data", GrimCompanionTestsLocal::PureFlags)
bool FGrimCompanionDataTest::RunTest(const FString& Parameters)
{
	UGrimCompanionSettings::ReloadTables();
	const TArray<FString> Problems = UGrimCompanionSettings::ValidateTables();
	for (const FString& Problem : Problems)
	{
		AddError(Problem);
	}
	const UDataTable* Lines = UGrimCompanionSettings::GetLinesTable();
	const UDataTable* Mood = UGrimCompanionSettings::GetMoodTable();
	if (!TestNotNull(TEXT("대사 표"), Lines) || !TestNotNull(TEXT("기분 사건 표"), Mood) || !TestNotNull(TEXT("선물 표"), UGrimCompanionSettings::GetGiftsTable()))
	{
		return false;
	}
	// 코드가 부르는 갈래 · 사건은 표에 있어야 한다
	const TCHAR* Branches[] = { TEXT("Meet"), TEXT("Morning"), TEXT("Return"), TEXT("FoundHarvest"), TEXT("FoundHidden"), TEXT("FoundCreature"), TEXT("DangerCreature"),
		TEXT("DangerWeather"), TEXT("Gift"), TEXT("Pet"), TEXT("PetTooMuch"), TEXT("Feed"), TEXT("Wet"), TEXT("SleepTogether"), TEXT("Wake"), TEXT("Campfire"),
		TEXT("Named"), TEXT("Wait"), TEXT("Follow") };
	for (const TCHAR* Branch : Branches)
	{
		bool bFound = false;
		bool bDanger = false;
		for (const TPair<FName, uint8*>& Pair : Lines->GetRowMap())
		{
			const FGrimGemewLineRow* Row = reinterpret_cast<const FGrimGemewLineRow*>(Pair.Value);
			if (Row->Branch == FName(Branch))
			{
				bFound = true;
				bDanger |= Row->Kind == EGrimGemewLineKind::Danger;
			}
		}
		TestTrue(*FString::Printf(TEXT("대사 갈래 %s"), Branch), bFound);
		if (FString(Branch).StartsWith(TEXT("Danger")))
		{
			TestTrue(*FString::Printf(TEXT("%s 는 위험 종류(싸움 중에도)"), Branch), bDanger);
		}
	}
	const TCHAR* Events[] = { TEXT("Pet"), TEXT("PetTooMuch"), TEXT("Fed"), TEXT("FedFavorite"), TEXT("Campfire"), TEXT("SleepTogether"), TEXT("Discovery"), TEXT("Danger"),
		TEXT("WonTogether"), TEXT("LongCombat"), TEXT("Wet"), TEXT("Alone"), TEXT("Greet"), TEXT("GiftGiven"), TEXT("DayTogether"), TEXT("Named"), TEXT("DodgeStranger") };
	for (const TCHAR* Event : Events)
	{
		TestNotNull(*FString::Printf(TEXT("기분 사건 %s"), Event), Mood->FindRow<FGrimGemewMoodEventRow>(Event, TEXT("test"), false));
	}
	// 몸 DataAsset — 메시 · 동작 24 자리 모두 채워져 있고 실린다(경로 · 이름은 코드가 모른다)
	const UGrimGemewBody* Body = UGrimCompanionSettings::LoadBody();
	if (TestNotNull(TEXT("몸 DataAsset(설정 Body)"), Body))
	{
		TestNotNull(TEXT("메시"), Body->Mesh.LoadSynchronous());
		const TArray<FSoftObjectPath> Paths = UGrimGemewAnimInstance::GetClipPaths(Body);
		TestEqual(TEXT("동작 자리 24"), Paths.Num(), UGrimGemewAnimInstance::GetClipCount());
		for (int32 i = 0; i < Paths.Num(); ++i)
		{
			const TCHAR* Slot = UGrimGemewAnimInstance::ClipName(static_cast<EGrimGemewClip>(i));
			TestTrue(*FString::Printf(TEXT("동작 %s 가 실린다"), Slot), Paths[i].IsValid() && Paths[i].TryLoad() != nullptr);
		}
		TestFalse(TEXT("입 소켓 이름"), Body->MouthSocket.IsNone());
		// 몸 DataAsset 의 뼈 · 소켓 이름이 지금 메시에 있다(리깅이 다시 들어와 이름이 바뀌면 여기서 걸린다 — 고개 돌리기 · 입에 물기가 소리 없이 빠지지 않게)
		if (const USkeletalMesh* Mesh = Body->Mesh.LoadSynchronous())
		{
			const FReferenceSkeleton& Ref = Mesh->GetRefSkeleton();
			TestTrue(*FString::Printf(TEXT("목 뼈 %s"), *Body->NeckBone.ToString()), Ref.FindBoneIndex(Body->NeckBone) != INDEX_NONE);
			TestTrue(*FString::Printf(TEXT("머리 뼈 %s"), *Body->HeadBone.ToString()), Ref.FindBoneIndex(Body->HeadBone) != INDEX_NONE);
			TestTrue(*FString::Printf(TEXT("입 소켓 %s"), *Body->MouthSocket.ToString()), Ref.FindBoneIndex(Body->MouthSocket) != INDEX_NONE || Mesh->FindSocket(Body->MouthSocket) != nullptr);
		}
	}
	// 결정 빛 발광 — 얼굴 시트 색에서 색상은 그대로, 채도 · 세기만 감정별로(Q355)
	for (EGrimGemewMood Each : TEnumRange<EGrimGemewMood>())
	{
		const FLinearColor Sheet = UGrimCompanionSettings::Get()->GetCrystalColor(Each).LinearRGBToHSV();
		const FLinearColor Glow = UGrimCompanionSettings::Get()->GetCrystalGlow(Each).LinearRGBToHSV();
		if (Sheet.G > 0.02f && Glow.B > 0.01f)
		{
			const float HueDiff = FMath::Abs(FMath::Fmod(Sheet.R - Glow.R + 540.f, 360.f) - 180.f);
			TestTrue(*FString::Printf(TEXT("결정 빛 색상 유지 %s"), *GrimCompanionMath::MoodName(Each).ToString()), HueDiff < 2.f);
		}
	}
	for (const FName Food : UGrimCompanionSettings::Get()->FavoriteFoods)
	{
		TestTrue(*FString::Printf(TEXT("좋아하는 먹이 %s 는 아이템 표에"), *Food.ToString()), UGrimItemStatics::IsKnownItem(Food));
	}
	return true;
}

#endif
