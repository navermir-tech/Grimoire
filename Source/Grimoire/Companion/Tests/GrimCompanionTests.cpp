#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Companion/GrimCompanionMath.h"
#include "Companion/GrimGemewTail.h"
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
	TestEqual(TEXT("멀면(FlyDistance 넘게) 날아간다"), DecideFollowMove(In, T), EGrimGemewMove::Escort);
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
	TestTrue(TEXT("날기 이동 표시"), IsFlyingMove(EGrimGemewMove::HoverWater) && IsFlyingMove(EGrimGemewMove::Glide) && IsFlyingMove(EGrimGemewMove::Escort) && !IsFlyingMove(EGrimGemewMove::Run) && !IsFlyingMove(EGrimGemewMove::Trot));

	const FVector Right = CalcFollowSpot(FVector::ZeroVector, 0.f, FVector2D(-120.f, 110.f), true);
	const FVector Left = CalcFollowSpot(FVector::ZeroVector, 90.f, FVector2D(-120.f, 110.f), false);
	TestTrue(TEXT("오른쪽 뒤"), Right.Equals(FVector(-120.f, 110.f, 0.f), 0.1f));
	TestTrue(TEXT("주인이 +Y 를 보면 왼쪽 뒤 = (110, -120)"), Left.Equals(FVector(110.f, -120.f, 0.f), 0.1f));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCompanionGaitTest, "Grimoire.Companion.Math.Gait", GrimCompanionTestsLocal::PureFlags)
bool FGrimCompanionGaitTest::RunTest(const FString& Parameters)
{
	// 속도 사다리(Q360): 남은 거리 → 걷기 · 트롯 · 갤럽, 걸음 속도, 걸음 애님 문턱 머뭇거림
	using namespace GrimCompanionMath;
	FGrimGemewFollowTuning T = GrimCompanionTestsLocal::Tuning();
	T.bEscortEnabled = false;
	FGrimGemewFollowInput In;
	In.bMoving = true;
	In.Distance2D = 200.f;
	TestEqual(TEXT("마지막 몇 발(남은 30) — 한 발씩 걷기"), DecideFollowMove(In, T), EGrimGemewMove::Walk);
	In.Distance2D = 400.f;
	TestEqual(TEXT("남은 230 — 트롯"), DecideFollowMove(In, T), EGrimGemewMove::Trot);
	In.Distance2D = 900.f;
	TestEqual(TEXT("남은 730 — 갤럽(날아 따라가기 꺼짐)"), DecideFollowMove(In, T), EGrimGemewMove::Run);
	TestEqual(TEXT("걷기 속도 28"), GroundGaitSpeed(EGrimGemewMove::Walk, false, T), 28.f);
	TestEqual(TEXT("트롯 속도 105(애님 100 · 쓸 수 있는 86 ~ 120)"), GroundGaitSpeed(EGrimGemewMove::Trot, false, T), 105.f);
	TestEqual(TEXT("갤럽 속도 200(애님 180 ~ 240)"), GroundGaitSpeed(EGrimGemewMove::Run, false, T), 200.f);
	TestEqual(TEXT("물고는 나르기 속도"), GroundGaitSpeed(EGrimGemewMove::Run, true, T), 18.f);

	// 출발 · 멈춤 — 루트 곡선 읽기 · 걷기 위상 지남
	const TArray<float> Frames = { 0.f, 1.f, 4.f };
	TestEqual(TEXT("곡선 처음"), SampleFrames(Frames, 2.f, 0.f), 0.f);
	TestEqual(TEXT("곡선 사이"), SampleFrames(Frames, 2.f, 1.5f), 2.5f);
	TestEqual(TEXT("곡선 끝 뒤"), SampleFrames(Frames, 2.f, 9.f), 4.f);
	TestTrue(TEXT("위상 0 지남(한 바퀴)"), CrossedPhase(0.98f, 0.01f, 0.f));
	TestTrue(TEXT("위상 0.54 지남"), CrossedPhase(0.52f, 0.55f, 0.5385f));
	TestFalse(TEXT("아직"), CrossedPhase(0.3f, 0.33f, 0.5385f));
	TestFalse(TEXT("안 움직임"), CrossedPhase(0.5f, 0.5f, 0.5f));
	// 화면 밖(시간 0.9) → 다시 화면(애님 0.2 에 멈춰 있었음): 건너뛴 사이의 0 을 지난 것으로 세지 않는다
	TestTrue(TEXT("건너뜀을 그대로 보면 0 을 지남"), CrossedPhase(0.9f, 0.2f, 0.f));
	TestFalse(TEXT("출처가 바뀐 프레임의 건너뜀은 안 셈"), CrossedPhase(PhaseBefore(0.9f, 0.2f, true), 0.2f, 0.f));
	TestTrue(TEXT("출처가 바뀌어도 이어지면 셈"), CrossedPhase(PhaseBefore(0.98f, 0.01f, true), 0.01f, 0.f));
	TestTrue(TEXT("출처가 그대로면 셈"), CrossedPhase(PhaseBefore(0.9f, 0.2f, false), 0.2f, 0.f));

	// 걸음 애님 — 트롯 45 / 33, 갤럽 150 / 138(머뭇거림 12)
	TestEqual(TEXT("걷기 40 → 걷기"), PickGaitAnim(40.f, 0, 45.f, 150.f, 12.f, true), 0);
	TestEqual(TEXT("걷기 50 → 트롯"), PickGaitAnim(50.f, 0, 45.f, 150.f, 12.f, true), 1);
	TestEqual(TEXT("트롯 36 → 트롯(머뭇거림)"), PickGaitAnim(36.f, 1, 45.f, 150.f, 12.f, true), 1);
	TestEqual(TEXT("트롯 30 → 걷기"), PickGaitAnim(30.f, 1, 45.f, 150.f, 12.f, true), 0);
	TestEqual(TEXT("트롯 145 → 트롯"), PickGaitAnim(145.f, 1, 45.f, 150.f, 12.f, true), 1);
	TestEqual(TEXT("트롯 155 → 갤럽"), PickGaitAnim(155.f, 1, 45.f, 150.f, 12.f, true), 2);
	TestEqual(TEXT("갤럽 140 → 갤럽(머뭇거림)"), PickGaitAnim(140.f, 2, 45.f, 150.f, 12.f, true), 2);
	TestEqual(TEXT("갤럽 130 → 트롯"), PickGaitAnim(130.f, 2, 45.f, 150.f, 12.f, true), 1);
	TestEqual(TEXT("트롯 애님 없음 — 100 은 걷기"), PickGaitAnim(100.f, 0, 45.f, 150.f, 12.f, false), 0);
	TestEqual(TEXT("트롯 애님 없음 — 155 는 갤럽"), PickGaitAnim(155.f, 0, 45.f, 150.f, 12.f, false), 2);
	TestTrue(TEXT("문턱이 빈 속도대 안(31 ~ 86 · 120 ~ 180)"), 45.f > 31.f && 45.f - 12.f > 31.f && 45.f < 86.f && 150.f > 120.f && 150.f - 12.f > 120.f && 150.f < 180.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCompanionEscortTest, "Grimoire.Companion.Math.Escort", GrimCompanionTestsLocal::PureFlags)
bool FGrimCompanionEscortTest::RunTest(const FString& Parameters)
{
	// 날아 따라가기 — 언제 뜨고 언제 내리나(머뭇거림 · 최소 시간 · 예외)
	using namespace GrimCompanionMath;
	const FGrimGemewFollowTuning T = GrimCompanionTestsLocal::Tuning();
	FGrimGemewFollowInput Base;
	Base.bTargetIsOwner = true;
	Base.bMoving = true;
	Base.Distance2D = 250.f;

	FGrimGemewFollowInput In = Base;
	In.OwnerMovingSeconds = 0.3f;
	In.OwnerTravel = 150.f;
	TestEqual(TEXT("주인이 막 움직임(0.3 초) — 뜨지 않고 트롯"), DecideFollowMove(In, T), EGrimGemewMove::Trot);
	In.OwnerMovingSeconds = 0.8f;
	In.OwnerTravel = 200.f;
	TestEqual(TEXT("짧게 몇 걸음(200 cm) — 뜨지 않음"), DecideFollowMove(In, T), EGrimGemewMove::Trot);
	In.OwnerTravel = 300.f;
	TestEqual(TEXT("0.5 초 넘게 · 250 cm 넘게 움직임 — 뜬다"), DecideFollowMove(In, T), EGrimGemewMove::Escort);
	In.GroundSeconds = 0.5f;
	TestEqual(TEXT("막 내려앉았다(땅 1 초 안) — 아직 안 뜬다"), DecideFollowMove(In, T), EGrimGemewMove::Trot);
	In.GroundSeconds = 0.5f;
	In.Distance2D = 700.f;
	TestEqual(TEXT("그래도 멀면(500 넘게) 뜬다"), DecideFollowMove(In, T), EGrimGemewMove::Escort);
	In = Base;
	In.OwnerMovingSeconds = 2.f;
	In.OwnerTravel = 900.f;
	In.bLowCeiling = true;
	TestEqual(TEXT("천장이 낮으면(실내) 뜨지 않음"), DecideFollowMove(In, T), EGrimGemewMove::Trot);

	FGrimGemewFollowInput Fly = Base;
	Fly.bEscorting = true;
	Fly.EscortSeconds = 4.f;
	Fly.Distance2D = 100.f;
	Fly.OwnerStillSeconds = 1.f;
	TestEqual(TEXT("주인이 멈춘 지 1 초 — 맴돈다"), DecideFollowMove(Fly, T), EGrimGemewMove::Escort);
	Fly.OwnerStillSeconds = 2.f;
	TestEqual(TEXT("멈춘 지 1.8 초 넘음 — 내려앉는다"), DecideFollowMove(Fly, T), EGrimGemewMove::Stay);
	Fly.EscortSeconds = 1.f;
	TestEqual(TEXT("뜬 지 2.5 초 안 — 아직 난다"), DecideFollowMove(Fly, T), EGrimGemewMove::Escort);
	Fly.EscortSeconds = 4.f;
	Fly.bCombat = true;
	TestEqual(TEXT("싸움 중 — 내려앉지 않고 맴돈다"), DecideFollowMove(Fly, T), EGrimGemewMove::Escort);
	Fly.bCombat = false;
	Fly.Distance2D = 400.f;
	TestEqual(TEXT("멈췄어도 아직 멀다(250 넘게) — 날아 다가간다"), DecideFollowMove(Fly, T), EGrimGemewMove::Escort);
	Fly.Distance2D = 100.f;
	Fly.OwnerStillSeconds = 0.f;
	Fly.bLowCeiling = true;
	TestEqual(TEXT("날다가 실내 — 내린다"), DecideFollowMove(Fly, T), EGrimGemewMove::Stay);
	Fly.bLowCeiling = false;
	Fly.Distance2D = 400.f;
	Fly.OwnerStillSeconds = 0.f;
	Fly.HeightDiff = -300.f;
	TestEqual(TEXT("날아 따라가는 높이(주인보다 3 m 위)로는 활공에 걸리지 않음"), DecideFollowMove(Fly, T), EGrimGemewMove::Escort);
	Fly.HeightDiff = -500.f;
	TestEqual(TEXT("주인이 정말 한참 아래(5 m) — 활공"), DecideFollowMove(Fly, T), EGrimGemewMove::Glide);
	Fly.HeightDiff = 0.f;

	// 선물 자리(주인 아님) — 주인 움직임은 보지 않는다
	FGrimGemewFollowInput Gift;
	Gift.bMoving = true;
	Gift.Distance2D = 800.f;
	TestEqual(TEXT("먼 선물 자리 — 날아간다"), DecideFollowMove(Gift, T), EGrimGemewMove::Escort);
	Gift.Distance2D = 300.f;
	TestEqual(TEXT("가까운 선물 자리 — 땅 걸음"), DecideFollowMove(Gift, T), EGrimGemewMove::Trot);
	Gift.bEscorting = true;
	Gift.EscortSeconds = 3.f;
	Gift.Distance2D = 240.f;
	TestEqual(TEXT("날아 와서 선물 자리 가까이(250 안) — 내린다"), DecideFollowMove(Gift, T), EGrimGemewMove::Trot);

	// 물고 돌아오기 — 멀면 문 채 날고 주인 앞 120 cm 안에서 내려 걷는다(땅에서 다시 뜨는 문턱 200)
	FGrimGemewFollowTuning TC = T;
	TC.StopDistance = 60.f; // GiftReturn 은 주인 앞 60 cm 까지
	FGrimGemewFollowInput Carry = Base;
	Carry.bCarrying = true;
	Carry.Distance2D = 300.f;
	TestEqual(TEXT("물고 멀다 — 날아 온다"), DecideFollowMove(Carry, TC), EGrimGemewMove::Escort);
	Carry.Distance2D = 150.f;
	TestEqual(TEXT("물고 땅에서 150 — 걸어 온다(속도는 나르기)"), DecideFollowMove(Carry, TC), EGrimGemewMove::Trot);
	Carry.bEscorting = true;
	TestEqual(TEXT("물고 날다 150 — 아직 난다"), DecideFollowMove(Carry, TC), EGrimGemewMove::Escort);
	Carry.Distance2D = 100.f;
	TestNotEqual(TEXT("물고 날다 100 — 내린다"), DecideFollowMove(Carry, TC), EGrimGemewMove::Escort);

	// 나는 속도 — 주인 속도 + 따라잡기, 120 ~ 950
	TestEqual(TEXT("주인 달리기 800 · 200 뒤 — 950 까지"), CalcEscortSpeed(800.f, 200.f, T), 950.f);
	TestEqual(TEXT("주인 걷기 500 · 붙어 있음 — 500"), CalcEscortSpeed(500.f, 0.f, T), 500.f);
	TestEqual(TEXT("주인 멈춤 · 붙어 있음 — 맴돌기 최소 120"), CalcEscortSpeed(0.f, 0.f, T), 120.f);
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

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCompanionTailTest, "Grimoire.Companion.Math.Tail", GrimCompanionTestsLocal::PureFlags)
bool FGrimCompanionTailTest::RunTest(const FString& Parameters)
{
	// 런타임 꼬리 — 몸이 돌고 멈추는 데 대한 반응(좌우 + = 끝이 오른쪽, 위아래 + = 위)
	FGrimGemewTailTuning T;
	T.Hz = { 6.f, 5.f, 3.8f, 2.8f };
	T.Damping = { 0.5f, 0.45f, 0.35f, 0.25f };
	T.Share = { 0.2f, 0.25f, 0.3f, 0.25f };
	T.TurnHold = 0.25f;
	T.TurnKick = 0.2f;
	T.Brake = 0.22f;
	T.Side = 0.15f;
	struct FRun
	{
		FVector2f Min = FVector2f(1e6f, 1e6f);
		FVector2f Max = FVector2f(-1e6f, -1e6f);
		FVector2f End = FVector2f::ZeroVector;
		/** 밑동 · 끝 마디가 가장 크게 오른 때(초) */
		float BasePeak = 0.f;
		float TipPeak = 0.f;
	};
	const float Dt = 1.f / 60.f;
	auto Run = [&](TFunctionRef<float(float)> Turn, TFunctionRef<float(float)> Forward, float From, float To, float StepSeconds)
	{
		FGrimGemewTailState State;
		FGrimGemewTailInput In;
		In.Weight = 1.f;
		FRun Out;
		float BaseBest = -1e6f;
		float TipBest = -1e6f;
		for (float Time = -1.f; Time < To; Time += StepSeconds)
		{
			In.TurnRate = Turn(Time);
			In.Velocity.X = Forward(Time);
			State.Tick(In, T, StepSeconds);
			if (Time < From)
			{
				continue;
			}
			const FVector2f Tip = State.GetTip();
			Out.Min = FVector2f(FMath::Min(Out.Min.X, Tip.X), FMath::Min(Out.Min.Y, Tip.Y));
			Out.Max = FVector2f(FMath::Max(Out.Max.X, Tip.X), FMath::Max(Out.Max.Y, Tip.Y));
			Out.End = Tip;
			if (State.Nodes[0].Angle.Y > BaseBest) { BaseBest = State.Nodes[0].Angle.Y; Out.BasePeak = Time; }
			if (State.Nodes.Last().Angle.Y > TipBest) { TipBest = State.Nodes.Last().Angle.Y; Out.TipPeak = Time; }
		}
		return Out;
	};
	auto Zero = [](float) { return 0.f; };
	auto Walk = [](float) { return 100.f; };
	auto TurnRight = [](float Time) { return Time >= 0.f ? 200.f : 0.f; };
	TestTrue(TEXT("오른쪽으로 돌기 시작 — 먼저 왼쪽으로 휘두름"), Run(TurnRight, Walk, 0.f, 0.15f, Dt).Min.X < -3.f);
	TestTrue(TEXT("도는 동안 — 안쪽(오른쪽)으로 휨"), Run(TurnRight, Walk, 0.f, 1.2f, Dt).End.X > 15.f);
	TestTrue(TEXT("도는 동안 좌우 한도 안(출렁 포함 +20 %)"), Run(TurnRight, Walk, 0.f, 2.f, Dt).Max.X < T.MaxYaw * 1.2f);
	const FRun Left = Run([&](float Time) { return -TurnRight(Time); }, Walk, 0.f, 1.2f, Dt);
	TestNearlyEqual(TEXT("왼쪽 돌기는 거울"), Left.End.X, -Run(TurnRight, Walk, 0.f, 1.2f, Dt).End.X, 0.01f);

	auto Stop = [](float Time) { return 204.f * FMath::Clamp(1.f - Time / 0.15f, 0.f, 1.f); };
	const FRun Braked = Run(Zero, Stop, 0.f, 1.2f, Dt);
	TestTrue(TEXT("급정지 — 위로 듦"), Braked.Max.Y > 10.f);
	TestTrue(TEXT("급정지 — 끝이 밑동보다 늦게"), Braked.TipPeak > Braked.BasePeak);
	TestTrue(TEXT("멈춘 뒤 가라앉음"), FMath::Abs(Braked.End.Y) < 1.f);
	const FRun Started = Run(Zero, [](float Time) { return Time >= 0.f ? 100.f : 0.f; }, 0.f, 1.2f, Dt);
	TestTrue(TEXT("출발 — 조금 아래(땅에 안 닿게 한도)"), Started.Min.Y < -2.f && Started.Min.Y > -T.MaxDown * 1.4f);
	TestNearlyEqual(TEXT("프레임이 느려도 같은 모양(20 fps)"), Run(Zero, Stop, 0.f, 1.2f, 0.05f).Max.Y, Braked.Max.Y, 3.f);

	FGrimGemewTailState Still;
	FGrimGemewTailInput In;
	In.Weight = 1.f;
	for (int32 i = 0; i < 60; ++i) { Still.Tick(In, T, Dt); }
	TestNearlyEqual(TEXT("가만히면 더하지 않음"), Still.GetTip().Size(), 0.f, 0.001f);
	In.TurnRate = 200.f;
	In.Weight = 0.f;
	for (int32 i = 0; i < 60; ++i) { Still.Tick(In, T, Dt); }
	TestNearlyEqual(TEXT("앉기 · 잠(세기 0)이면 더하지 않음"), Still.GetTip().Size(), 0.f, 0.001f);
	Still.Tick(In, T, 5.f);
	TestNearlyEqual(TEXT("오래 멈췄다 돌면 새로 시작"), Still.Nodes.Last().Angle.Size(), 0.f, 0.001f);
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
	// 몸 DataAsset — 메시 · 동작 30 자리(트롯 포함) 모두 채워져 있고 실린다(경로 · 이름은 코드가 모른다)
	const UGrimGemewBody* Body = UGrimCompanionSettings::LoadBody();
	if (TestNotNull(TEXT("몸 DataAsset(설정 Body)"), Body))
	{
		TestNotNull(TEXT("메시"), Body->Mesh.LoadSynchronous());
		const TArray<FSoftObjectPath> Paths = UGrimGemewAnimInstance::GetClipPaths(Body);
		TestEqual(TEXT("동작 자리 30"), Paths.Num(), UGrimGemewAnimInstance::GetClipCount());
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
