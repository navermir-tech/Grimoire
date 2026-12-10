#include "Misc/AutomationTest.h"
#include "Targeting/GrimTargetingMath.h"
#include "Targeting/GrimTargetingSettings.h"
#include "Interaction/GrimElementalReactionLibrary.h"
#include "Interaction/GrimInteractionSettings.h"
#include "Core/GrimElementalTypes.h"
#include "Core/GrimGameplayTags.h"
#include "Dressing/GrimDressingTags.h"
#include "Misc/Paths.h"
#include "UObject/StrongObjectPtr.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace GrimTargetingTestsPrivate
{
	constexpr EAutomationTestFlags TestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;

	FGrimTargetCandidate MakeCandidate(EGrimTargetCategory Category, float Angle, float Distance, bool bCurrent, const FGrimTargetScoreWeights& Weights)
	{
		FGrimTargetCandidate Candidate;
		Candidate.Category = Category;
		Candidate.AngleDegrees = Angle;
		Candidate.Distance = Distance;
		Candidate.bIsCurrent = bCurrent;
		FGrimTargetingMath::ScoreCandidate(Candidate, 25.f, 2500.f, Weights);
		return Candidate;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimTargetingConeTest, "Grimoire.Targeting.Cone", GrimTargetingTestsPrivate::TestFlags)
bool FGrimTargetingConeTest::RunTest(const FString& Parameters)
{
	const FVector Origin = FVector::ZeroVector;
	const FVector Axis = FVector::ForwardVector;

	TestEqual(TEXT("정면은 0도"), FGrimTargetingMath::AngleFromAxisDegrees(Origin, Axis, FVector(1000.f, 0.f, 0.f)), 0.f, 1e-3f);
	TestEqual(TEXT("옆은 90도"), FGrimTargetingMath::AngleFromAxisDegrees(Origin, Axis, FVector(0.f, 500.f, 0.f)), 90.f, 1e-3f);
	TestEqual(TEXT("뒤는 180도"), FGrimTargetingMath::AngleFromAxisDegrees(Origin, Axis, FVector(-10.f, 0.f, 0.f)), 180.f, 1e-3f);
	TestEqual(TEXT("45도"), FGrimTargetingMath::AngleFromAxisDegrees(Origin, Axis, FVector(100.f, 100.f, 0.f)), 45.f, 1e-3f);
	TestEqual(TEXT("축 길이는 상관없다"), FGrimTargetingMath::AngleFromAxisDegrees(Origin, Axis * 37.f, FVector(100.f, 100.f, 0.f)), 45.f, 1e-3f);
	TestEqual(TEXT("같은 점은 0"), FGrimTargetingMath::AngleFromAxisDegrees(Origin, Axis, Origin), 0.f);

	// 반각 25°: tan(25°) ≈ 0.466 → 1000cm 앞 · 옆 400cm(21.8°)는 안, 옆 500cm(26.6°)는 밖.
	const float Inside = FGrimTargetingMath::AngleFromAxisDegrees(Origin, Axis, FVector(1000.f, 400.f, 0.f));
	const float Outside = FGrimTargetingMath::AngleFromAxisDegrees(Origin, Axis, FVector(1000.f, 500.f, 0.f));
	TestTrue(TEXT("21.8°는 원뿔 안"), FGrimTargetingMath::IsInsideCone(Inside, 1000.f, 25.f, 2500.f));
	TestFalse(TEXT("26.6°는 원뿔 밖"), FGrimTargetingMath::IsInsideCone(Outside, 1000.f, 25.f, 2500.f));
	TestFalse(TEXT("사거리 밖"), FGrimTargetingMath::IsInsideCone(0.f, 2600.f, 25.f, 2500.f));
	TestTrue(TEXT("경계는 안"), FGrimTargetingMath::IsInsideCone(25.f, 2500.f, 25.f, 2500.f));
	// 지금 대상 여유 반각(+5°)이면 26.6° 도 유지된다.
	TestTrue(TEXT("지금 대상 여유"), FGrimTargetingMath::IsInsideCone(Outside, 1000.f, 30.f, 2500.f));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimTargetingCategoryTest, "Grimoire.Targeting.Priority.Category", GrimTargetingTestsPrivate::TestFlags)
bool FGrimTargetingCategoryTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("적"), FGrimTargetingMath::Categorize(EGrimTargetKind::Enemy, false), EGrimTargetCategory::Enemy);
	TestEqual(TEXT("반응 사물"), FGrimTargetingMath::Categorize(EGrimTargetKind::Object, true), EGrimTargetCategory::ReactiveObject);
	TestEqual(TEXT("그 밖의 사물"), FGrimTargetingMath::Categorize(EGrimTargetKind::Object, false), EGrimTargetCategory::Object);
	TestEqual(TEXT("생물"), FGrimTargetingMath::Categorize(EGrimTargetKind::Creature, true), EGrimTargetCategory::Creature);
	TestEqual(TEXT("아군은 잡지 않는다"), FGrimTargetingMath::Categorize(EGrimTargetKind::Ally, false), EGrimTargetCategory::None);
	TestEqual(TEXT("종류 없음"), FGrimTargetingMath::Categorize(EGrimTargetKind::None, true), EGrimTargetCategory::None);

	const FGrimTargetScoreWeights Weights;
	TestTrue(TEXT("적 > 반응 사물"), FGrimTargetingMath::GetCategoryWeight(EGrimTargetCategory::Enemy, Weights) > FGrimTargetingMath::GetCategoryWeight(EGrimTargetCategory::ReactiveObject, Weights));
	TestTrue(TEXT("반응 사물 > 그 밖의 사물"), FGrimTargetingMath::GetCategoryWeight(EGrimTargetCategory::ReactiveObject, Weights) > FGrimTargetingMath::GetCategoryWeight(EGrimTargetCategory::Object, Weights));
	TestEqual(TEXT("None 은 0"), FGrimTargetingMath::GetCategoryWeight(EGrimTargetCategory::None, Weights), 0.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimTargetingScoreTest, "Grimoire.Targeting.Score", GrimTargetingTestsPrivate::TestFlags)
bool FGrimTargetingScoreTest::RunTest(const FString& Parameters)
{
	FGrimTargetScoreWeights Weights;
	Weights.Center = 1.f;
	Weights.Distance = 0.5f;
	Weights.Kind = 1.f;
	Weights.Keep = 0.3f;
	Weights.EnemyKind = 1.f;
	Weights.ReactiveObjectKind = 0.5f;
	Weights.ObjectKind = 0.1f;

	// 정중앙 · 거리 0 · 적 · 지금 대상 = 1 + 0.5 + 1 + 0.3
	TestEqual(TEXT("최대 점수"), FGrimTargetingMath::Score(0.f, 25.f, 0.f, 2500.f, EGrimTargetCategory::Enemy, true, Weights), 2.8f, 1e-4f);
	// 반각 끝 · 사거리 끝 · 그 밖의 사물 = 종류 가중만
	TestEqual(TEXT("가장자리"), FGrimTargetingMath::Score(25.f, 25.f, 2500.f, 2500.f, EGrimTargetCategory::Object, false, Weights), 0.1f, 1e-4f);
	// 반 각 · 반 거리 · 반응 사물 = 0.5 + 0.25 + 0.5
	TestEqual(TEXT("가운데"), FGrimTargetingMath::Score(12.5f, 25.f, 1250.f, 2500.f, EGrimTargetCategory::ReactiveObject, false, Weights), 1.25f, 1e-4f);
	// 여유 반각 밖(30°)이어도 중앙 항은 0 에서 멈춘다(음수 아님)
	TestEqual(TEXT("반각 밖은 0 으로 자름"), FGrimTargetingMath::Score(30.f, 25.f, 2500.f, 2500.f, EGrimTargetCategory::Object, true, Weights), 0.4f, 1e-4f);

	// 화면 중앙에 가까울수록 · 가까울수록 높다
	TestTrue(TEXT("중앙 우선"), FGrimTargetingMath::Score(2.f, 25.f, 1000.f, 2500.f, EGrimTargetCategory::Object, false, Weights)
		> FGrimTargetingMath::Score(20.f, 25.f, 1000.f, 2500.f, EGrimTargetCategory::Object, false, Weights));
	TestTrue(TEXT("가까운 쪽 우선"), FGrimTargetingMath::Score(10.f, 25.f, 300.f, 2500.f, EGrimTargetCategory::Object, false, Weights)
		> FGrimTargetingMath::Score(10.f, 25.f, 2000.f, 2500.f, EGrimTargetCategory::Object, false, Weights));

	// 유지 가산: 거의 같은 두 후보면 지금 대상이 이긴다(자주 바뀌지 않게)
	TestTrue(TEXT("지금 대상 유지"), FGrimTargetingMath::Score(6.f, 25.f, 1000.f, 2500.f, EGrimTargetCategory::Object, true, Weights)
		> FGrimTargetingMath::Score(4.f, 25.f, 1000.f, 2500.f, EGrimTargetCategory::Object, false, Weights));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimTargetingSortTest, "Grimoire.Targeting.Priority.SortAndCap", GrimTargetingTestsPrivate::TestFlags)
bool FGrimTargetingSortTest::RunTest(const FString& Parameters)
{
	using namespace GrimTargetingTestsPrivate;
	const FGrimTargetScoreWeights Weights;

	// 반응 사물(꺼진 양초)이 정중앙 · 가까이, 적은 원뿔 가장자리 · 멀리
	TArray<FGrimTargetCandidate> Candidates;
	Candidates.Add(MakeCandidate(EGrimTargetCategory::Object, 3.f, 500.f, false, Weights));
	Candidates.Add(MakeCandidate(EGrimTargetCategory::ReactiveObject, 1.f, 400.f, false, Weights));
	Candidates.Add(MakeCandidate(EGrimTargetCategory::Enemy, 24.f, 2400.f, false, Weights));

	TArray<FGrimTargetCandidate> ScoreOnly = Candidates;
	FGrimTargetingMath::SortAndCap(ScoreOnly, false, 32);
	TestEqual(TEXT("점수만: 반응 사물이 1등"), ScoreOnly[0].Category, EGrimTargetCategory::ReactiveObject);
	TestEqual(TEXT("점수만: 반응 사물 > 그 밖의 사물"), ScoreOnly[1].Category, EGrimTargetCategory::Object);

	TArray<FGrimTargetCandidate> EnemiesFirst = Candidates;
	FGrimTargetingMath::SortAndCap(EnemiesFirst, true, 32);
	TestEqual(TEXT("적 우선: 적이 1등"), EnemiesFirst[0].Category, EGrimTargetCategory::Enemy);
	TestEqual(TEXT("적 우선: 그다음은 점수 순"), EnemiesFirst[1].Category, EGrimTargetCategory::ReactiveObject);

	// 상한 32
	TArray<FGrimTargetCandidate> Many;
	for (int32 Index = 0; Index < 50; ++Index)
	{
		Many.Add(MakeCandidate(EGrimTargetCategory::Object, Index * 0.4f, 1000.f, false, Weights));
	}
	FGrimTargetingMath::SortAndCap(Many, true, 32);
	TestEqual(TEXT("상한 32"), Many.Num(), 32);
	TestEqual(TEXT("가장 중앙이 1등"), Many[0].AngleDegrees, 0.f);
	bool bSorted = true;
	for (int32 Index = 1; Index < Many.Num(); ++Index)
	{
		bSorted &= Many[Index - 1].Score >= Many[Index].Score;
	}
	TestTrue(TEXT("점수 내림차순"), bSorted);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimTargetingOcclusionTest, "Grimoire.Targeting.Occlusion", GrimTargetingTestsPrivate::TestFlags)
bool FGrimTargetingOcclusionTest::RunTest(const FString& Parameters)
{
	// 0.05초 간격 선정, 허용 0.3초
	FGrimOcclusionTimer Timer;
	TestTrue(TEXT("보이면 유지"), Timer.Update(true, 0.05f, 0.3f));
	bool bKept = true;
	for (int32 Step = 0; Step < 5; ++Step) // 0.25초 가림
	{
		bKept = Timer.Update(false, 0.05f, 0.3f);
	}
	TestTrue(TEXT("0.3초 안은 유지"), bKept);
	TestFalse(TEXT("0.3초를 넘으면 풀림"), Timer.Update(false, 0.1f, 0.3f));

	// 잠깐 가렸다 다시 보이면 처음부터
	FGrimOcclusionTimer Flicker;
	Flicker.Update(false, 0.2f, 0.3f);
	Flicker.Update(true, 0.05f, 0.3f);
	TestEqual(TEXT("보이면 0 으로"), Flicker.OccludedSeconds, 0.f);
	TestTrue(TEXT("다시 0.2초 가려도 유지"), Flicker.Update(false, 0.2f, 0.3f));

	Flicker.Reset();
	TestEqual(TEXT("Reset"), Flicker.OccludedSeconds, 0.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimTargetingSwitchTest, "Grimoire.Targeting.Lock.Switch", GrimTargetingTestsPrivate::TestFlags)
bool FGrimTargetingSwitchTest::RunTest(const FString& Parameters)
{
	const FVector2D From(960.f, 540.f);
	// 0: 오른쪽 가까이, 1: 오른쪽 멀리, 2: 왼쪽, 3: 위(화면 y 작음), 4: 지금 대상과 같은 자리
	const TArray<FVector2D> Screen = {
		FVector2D(1160.f, 560.f),
		FVector2D(1700.f, 540.f),
		FVector2D(600.f, 540.f),
		FVector2D(960.f, 200.f),
		FVector2D(960.f, 540.f)
	};

	TestEqual(TEXT("오른쪽 → 가까운 오른쪽"), FGrimTargetingMath::FindSwitchTarget(From, FVector2D(1.f, 0.f), Screen, 60.f), 0);
	TestEqual(TEXT("왼쪽"), FGrimTargetingMath::FindSwitchTarget(From, FVector2D(-1.f, 0.f), Screen, 60.f), 2);
	TestEqual(TEXT("위"), FGrimTargetingMath::FindSwitchTarget(From, FVector2D(0.f, -1.f), Screen, 60.f), 3);
	TestEqual(TEXT("아래엔 없음"), FGrimTargetingMath::FindSwitchTarget(From, FVector2D(0.f, 1.f), Screen, 30.f), INDEX_NONE);
	TestEqual(TEXT("방향 0 이면 없음"), FGrimTargetingMath::FindSwitchTarget(From, FVector2D::ZeroVector, Screen, 60.f), INDEX_NONE);

	// 카메라 평면 투영: 정면 +X 카메라에서 오른쪽(+Y)은 x +, 위(+Z)는 y −, 뒤는 실패
	FVector2D Plane;
	TestTrue(TEXT("앞 오른쪽 투영"), FGrimTargetingMath::ProjectToViewPlane(FVector::ZeroVector, FRotator::ZeroRotator, FVector(1000.f, 500.f, 0.f), Plane));
	TestEqual(TEXT("오른쪽 = x +"), static_cast<float>(Plane.X), 500.f, 1e-3f);
	FGrimTargetingMath::ProjectToViewPlane(FVector::ZeroVector, FRotator::ZeroRotator, FVector(1000.f, 0.f, 200.f), Plane);
	TestEqual(TEXT("위 = y −"), static_cast<float>(Plane.Y), -200.f, 1e-3f);
	TestFalse(TEXT("카메라 뒤"), FGrimTargetingMath::ProjectToViewPlane(FVector::ZeroVector, FRotator::ZeroRotator, FVector(-100.f, 0.f, 0.f), Plane));
	// 카메라가 돌아 있어도(요 90°, +Y 를 봄) 오른쪽은 −X
	FGrimTargetingMath::ProjectToViewPlane(FVector::ZeroVector, FRotator(0.f, 90.f, 0.f), FVector(-300.f, 1000.f, 0.f), Plane);
	TestEqual(TEXT("돈 카메라의 오른쪽"), static_cast<float>(Plane.X), 300.f, 1e-2f);

	// 시점 입력 → 화면 방향: 요 + = 오른쪽, 피치 + (위로 봄) = 화면 위(y −)
	TestEqual(TEXT("요 입력"), FGrimTargetingMath::LookInputToScreenDirection(FVector2D(1.f, 0.f)), FVector2D(1.f, 0.f));
	TestEqual(TEXT("피치 입력"), FGrimTargetingMath::LookInputToScreenDirection(FVector2D(0.f, 1.f)), FVector2D(0.f, -1.f));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimTargetingFlickTest, "Grimoire.Targeting.Lock.Flick", GrimTargetingTestsPrivate::TestFlags)
bool FGrimTargetingFlickTest::RunTest(const FString& Parameters)
{
	FGrimLookFlickDetector Flick;
	FVector2D Direction;

	// 문턱 6: 2 + 2 로는 아직, + 3 에서 넘김(오른쪽)
	TestFalse(TEXT("모자람"), Flick.AddInput(FVector2D(2.f, 0.f), 6.f, Direction));
	TestFalse(TEXT("아직"), Flick.AddInput(FVector2D(2.f, 0.f), 6.f, Direction));
	TestTrue(TEXT("문턱 넘음"), Flick.AddInput(FVector2D(3.f, 0.f), 6.f, Direction));
	TestEqual(TEXT("방향 = 오른쪽"), Direction, FVector2D(1.f, 0.f));
	TestEqual(TEXT("넘긴 뒤 비움"), Flick.Accumulated, FVector2D::ZeroVector);

	// 쿨다운 동안은 무시
	Flick.StartCooldown(0.35f);
	TestFalse(TEXT("쿨다운 중"), Flick.AddInput(FVector2D(10.f, 0.f), 6.f, Direction));
	Flick.Tick(0.4f, 0.2f);
	TestTrue(TEXT("쿨다운 뒤"), Flick.AddInput(FVector2D(-10.f, 0.f), 6.f, Direction));
	TestEqual(TEXT("방향 = 왼쪽"), Direction, FVector2D(-1.f, 0.f));

	// 천천히 흘린 입력은 넘김이 아니다(쉬는 동안 버림)
	Flick.Reset();
	Flick.AddInput(FVector2D(4.f, 0.f), 6.f, Direction);
	Flick.Tick(0.25f, 0.2f);
	TestFalse(TEXT("쉰 뒤 처음부터"), Flick.AddInput(FVector2D(4.f, 0.f), 6.f, Direction));

	// 요 · 피치가 따로 들어와도 합쳐서 본다
	Flick.Reset();
	Flick.AddInput(FVector2D(0.f, 4.5f), 6.f, Direction);
	TestTrue(TEXT("대각선 합"), Flick.AddInput(FVector2D(4.5f, 0.f), 6.f, Direction));
	TestEqual(TEXT("대각선 방향"), static_cast<float>(Direction.X), static_cast<float>(Direction.Y), 1e-4f);
	return true;
}

// 조준점 우선(12-10 신전): 조준한 퍼즐 표적(촛불)이 곁의 적에게 밀리지 않고, 적을 조준하면 곁의 풀이 아니라 적, 조준 각 안에 아무것도 없으면 적 우선.
// 퍼즐 표적이 아닌 주변 풀은 조준점 아래 있어도 곁의 적을 가로채지 않는다(12-10 검은 개 판)
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimTargetingAimPriorityTest, "Grimoire.Targeting.Priority.Aim", GrimTargetingTestsPrivate::TestFlags)
bool FGrimTargetingAimPriorityTest::RunTest(const FString& Parameters)
{
	using namespace GrimTargetingTestsPrivate;
	const FGrimTargetScoreWeights Weights;
	const UGrimTargetingSettings* Settings = GetDefault<UGrimTargetingSettings>();
	const float Aim = Settings->AimPriorityHalfAngleDegrees;
	const float Keep = Settings->AimPriorityKeepDegrees;
	TestTrue(TEXT("조준점 각은 8 ~ 10°(DefaultGame.ini)"), Aim >= 8.f && Aim <= 10.f);
	TestFalse(TEXT("퍼즐 표적 태그가 정해져 있다(DefaultGame.ini)"), Settings->AimPriorityActorTag.IsNone());
	auto Puzzle = [](FGrimTargetCandidate C) { C.bPuzzle = true; return C; };

	// ① 적이 가깝고(곁 14°, 6 m) 젖은 촛불이 조준점(1°, 12 m)
	{
		TArray<FGrimTargetCandidate> C;
		C.Add(MakeCandidate(EGrimTargetCategory::Enemy, 14.f, 600.f, false, Weights));
		C.Add(Puzzle(MakeCandidate(EGrimTargetCategory::ReactiveObject, 1.f, 1200.f, false, Weights)));
		TArray<FGrimTargetCandidate> Old = C;
		FGrimTargetingMath::SortAndCap(Old, true, 32);
		TestEqual(TEXT("① 예전(각 0): 적이 1등 — 고친 까닭"), Old[0].Category, EGrimTargetCategory::Enemy);
		FGrimTargetingMath::SortAndCap(C, true, 32, Aim, Keep);
		TestEqual(TEXT("① 조준한 촛불이 1등"), C[0].Category, EGrimTargetCategory::ReactiveObject);
	}
	// ①-2 적이 지금 대상이어도(곁 14°) 조준한 촛불
	{
		TArray<FGrimTargetCandidate> C;
		C.Add(MakeCandidate(EGrimTargetCategory::Enemy, 14.f, 600.f, true, Weights));
		C.Add(Puzzle(MakeCandidate(EGrimTargetCategory::ReactiveObject, 1.f, 1200.f, false, Weights)));
		FGrimTargetingMath::SortAndCap(C, true, 32, Aim, Keep);
		TestEqual(TEXT("①-2 지금 대상인 적보다 조준한 촛불"), C[0].Category, EGrimTargetCategory::ReactiveObject);
	}
	// ①-3 주변 풀(퍼즐 아님)이 조준점(1°, 4 m)이고 적이 곁(14°) → 적. 같은 자리라도 퍼즐 표적이면 → 퍼즐 표적
	{
		TArray<FGrimTargetCandidate> C;
		C.Add(MakeCandidate(EGrimTargetCategory::Enemy, 14.f, 900.f, false, Weights));
		C.Add(MakeCandidate(EGrimTargetCategory::ReactiveObject, 1.f, 400.f, false, Weights));
		FGrimTargetingMath::SortAndCap(C, true, 32, Aim, Keep);
		TestEqual(TEXT("①-3 조준점 아래 주변 풀보다 곁의 적"), C[0].Category, EGrimTargetCategory::Enemy);
		TArray<FGrimTargetCandidate> P;
		P.Add(MakeCandidate(EGrimTargetCategory::Enemy, 14.f, 900.f, false, Weights));
		P.Add(Puzzle(MakeCandidate(EGrimTargetCategory::ReactiveObject, 1.f, 400.f, false, Weights)));
		FGrimTargetingMath::SortAndCap(P, true, 32, Aim, Keep);
		TestEqual(TEXT("①-3 같은 자리의 퍼즐 표적(굴 어귀 풀)은 적보다 먼저"), P[0].Category, EGrimTargetCategory::ReactiveObject);
		TArray<FGrimTargetCandidate> N;
		N.Add(MakeCandidate(EGrimTargetCategory::ReactiveObject, 1.f, 400.f, false, Weights));
		N.Add(MakeCandidate(EGrimTargetCategory::Creature, 20.f, 900.f, false, Weights));
		FGrimTargetingMath::SortAndCap(N, true, 32, Aim, Keep);
		TestEqual(TEXT("①-3 적이 없으면 조준점 근처 주변 풀(예전대로)"), N[0].Category, EGrimTargetCategory::ReactiveObject);
	}
	// ①-4 퍼즐 표적이 조준점(5°)이고 적이 더 조준점(1°) → 적(덤 안에서는 조준점에 가까운 순)
	{
		TArray<FGrimTargetCandidate> C;
		C.Add(Puzzle(MakeCandidate(EGrimTargetCategory::ReactiveObject, 5.f, 600.f, false, Weights)));
		C.Add(MakeCandidate(EGrimTargetCategory::Enemy, 1.f, 900.f, false, Weights));
		FGrimTargetingMath::SortAndCap(C, true, 32, Aim, Keep);
		TestEqual(TEXT("①-4 조준점에 더 가까운 적"), C[0].Category, EGrimTargetCategory::Enemy);
	}
	// ①-5 한 줄에 선 등잔 둘(신전 회랑 들머리 C2 · C4, 12-10 갈래 R 사슬 23) — 카메라 170 cm, 등잔 불 60 cm(받침 위), 맞음 상자 반 25 cm.
	//      가까운 것 3 m · 먼 것 10 m. 조준점은 가까운 등잔 몸 위(가운데에서 20 cm 위)이고 먼 등잔이 그 조준선 위에 선다
	{
		const FVector Eye(0.f, 0.f, 170.f);
		const FVector NearLamp(300.f, 0.f, 60.f);
		const FVector Axis = (NearLamp + FVector(0.f, 0.f, 20.f) - Eye).GetSafeNormal();
		const FVector FarLamp = Eye + Axis * FVector::Dist(Eye, FVector(1000.f, 0.f, 60.f));
		const float LampRadius = 25.f;
		auto Lamp = [&](const FVector& P, bool bApparent)
		{
			FGrimTargetCandidate L = Puzzle(MakeCandidate(EGrimTargetCategory::ReactiveObject, FGrimTargetingMath::AngleFromAxisDegrees(Eye, Axis, P), FVector::Dist(Eye, P), false, Weights));
			L.RadiusDegrees = bApparent ? FGrimTargetingMath::ApparentRadiusDegrees(LampRadius, FVector::Dist(Eye, P)) : 0.f;
			return L;
		};
		TestTrue(TEXT("①-5 가까운 등잔의 가운데 각은 겉보기 반지름 안(몸 위)"), Lamp(NearLamp, true).AngleDegrees < Lamp(NearLamp, true).RadiusDegrees);
		TArray<FGrimTargetCandidate> Old;
		Old.Add(Lamp(NearLamp, false));
		Old.Add(Lamp(FarLamp, false));
		FGrimTargetingMath::SortAndCap(Old, true, 32, Aim, Keep);
		TestTrue(TEXT("①-5 가운데 각만 보면 한 줄 뒤 먼 등잔 — 고친 까닭"), Old[0].Distance > 500.f);
		TArray<FGrimTargetCandidate> C;
		C.Add(Lamp(FarLamp, true));
		C.Add(Lamp(NearLamp, true));
		FGrimTargetingMath::SortAndCap(C, true, 32, Aim, Keep);
		TestTrue(TEXT("①-5 조준점이 가까운 등잔 몸 위면 가까운 등잔"), C[0].Distance < 500.f);
		// 먼 등잔 쪽으로 각을 옮김: 조준선이 먼 등잔 가운데, 가까운 등잔은 그 조준선에서 8° 비낌
		const FVector FarAxis = (FarLamp - Eye).GetSafeNormal();
		const FVector NearOff = Eye + FarAxis.RotateAngleAxis(8.f, FVector::UpVector) * FVector::Dist(Eye, NearLamp);
		auto LampOn = [&](const FVector& P)
		{
			FGrimTargetCandidate L = Puzzle(MakeCandidate(EGrimTargetCategory::ReactiveObject, FGrimTargetingMath::AngleFromAxisDegrees(Eye, FarAxis, P), FVector::Dist(Eye, P), false, Weights));
			L.RadiusDegrees = FGrimTargetingMath::ApparentRadiusDegrees(LampRadius, FVector::Dist(Eye, P));
			return L;
		};
		TArray<FGrimTargetCandidate> F;
		F.Add(LampOn(NearOff));
		F.Add(LampOn(FarLamp));
		FGrimTargetingMath::SortAndCap(F, true, 32, Aim, Keep);
		TestTrue(TEXT("①-5 조준점을 먼 등잔으로 옮기면 먼 등잔"), F[0].Distance > 500.f);
		TestEqual(TEXT("①-5 겉보기 반지름 각 = atan(25 / 300)"), FGrimTargetingMath::ApparentRadiusDegrees(25.f, 300.f), FMath::RadiansToDegrees(FMath::Atan(25.f / 300.f)), 0.01f);
		TestEqual(TEXT("①-5 반지름 0 이면 0"), FGrimTargetingMath::ApparentRadiusDegrees(0.f, 300.f), 0.f);
	}
	// ①-6 지금 대상 덤(Keep 2°)은 조준점이 다른 표적 몸 위인 것을 이기지 못한다(12-11 신전 판 15 — 걸어오며 잡힌 먼 등잔 C4 가
	//      조준점 아래의 가까운 등잔 C2 를 이김). 몸 위가 아니면 덤은 그대로(떨림 막기)
	{
		auto L = [&](float Angle, float Radius, float Dist, bool bCurrent)
		{
			FGrimTargetCandidate C = Puzzle(MakeCandidate(EGrimTargetCategory::ReactiveObject, Angle, Dist, bCurrent, Weights));
			C.RadiusDegrees = Radius;
			return C;
		};
		TArray<FGrimTargetCandidate> OnBody;
		OnBody.Add(L(2.0f, 0.8f, 1000.f, true));    // 먼 등잔 — 지금 대상, 몸 밖 1.2°
		OnBody.Add(L(1.0f, 4.0f, 300.f, false));    // 가까운 등잔 — 조준점이 몸 위
		FGrimTargetingMath::SortAndCap(OnBody, true, 32, Aim, Keep);
		TestTrue(TEXT("①-6 조준점이 몸 위인 가까운 등잔이 덤 받은 지금 대상을 이김"), OnBody[0].Distance < 500.f);
		TArray<FGrimTargetCandidate> Near;
		Near.Add(L(2.0f, 0.8f, 1000.f, true));      // 지금 대상, 몸 밖 1.2°
		Near.Add(L(2.0f, 1.5f, 300.f, false));      // 다른 것도 몸 밖 0.5° — 덤으로 지금 대상 유지
		FGrimTargetingMath::SortAndCap(Near, true, 32, Aim, Keep);
		TestTrue(TEXT("①-6 둘 다 몸 밖이면 덤으로 지금 대상 유지(떨림 막기)"), Near[0].bIsCurrent);
	}
	// ② 적이 조준점(1°), 마른 풀이 곁(6°, 더 가까움)
	{
		TArray<FGrimTargetCandidate> C;
		C.Add(Puzzle(MakeCandidate(EGrimTargetCategory::ReactiveObject, 6.f, 300.f, false, Weights)));
		C.Add(MakeCandidate(EGrimTargetCategory::Enemy, 1.f, 900.f, false, Weights));
		FGrimTargetingMath::SortAndCap(C, true, 32, Aim, Keep);
		TestEqual(TEXT("② 조준한 적이 1등(곁의 풀이 빼앗지 않음)"), C[0].Category, EGrimTargetCategory::Enemy);
	}
	// ③ 조준 각 안에 아무것도 없음 — 적(20°) · 반응 사물(12°) → 적 우선
	{
		TArray<FGrimTargetCandidate> C;
		C.Add(MakeCandidate(EGrimTargetCategory::ReactiveObject, 12.f, 400.f, false, Weights));
		C.Add(MakeCandidate(EGrimTargetCategory::Enemy, 20.f, 1500.f, false, Weights));
		FGrimTargetingMath::SortAndCap(C, true, 32, Aim, Keep);
		TestEqual(TEXT("③ 조준 각 밖이면 적 우선"), C[0].Category, EGrimTargetCategory::Enemy);
	}
	// ③-2 반응 없는 사물(돌)이 조준점이어도 곁의 적이 먼저(쏴도 아무 일 없는 것은 앞세우지 않음)
	{
		TArray<FGrimTargetCandidate> C;
		C.Add(Puzzle(MakeCandidate(EGrimTargetCategory::Object, 1.f, 500.f, false, Weights)));
		C.Add(MakeCandidate(EGrimTargetCategory::Enemy, 14.f, 900.f, false, Weights));
		FGrimTargetingMath::SortAndCap(C, true, 32, Aim, Keep);
		TestEqual(TEXT("③-2 반응 없는 사물은 조준해도 적보다 뒤"), C[0].Category, EGrimTargetCategory::Enemy);
	}
	// ④ 흔들림 막기: 지금 대상인 적(4°) 곁에 다른 적(3°) — 1° 차이로는 넘어가지 않고, 3° 넘게 차이 나면 넘어간다
	{
		TArray<FGrimTargetCandidate> C;
		C.Add(MakeCandidate(EGrimTargetCategory::Enemy, 3.f, 800.f, false, Weights));
		C.Add(MakeCandidate(EGrimTargetCategory::Enemy, 4.f, 800.f, true, Weights));
		FGrimTargetingMath::SortAndCap(C, true, 32, Aim, Keep);
		TestTrue(TEXT("④ 1° 차이 — 지금 대상 유지"), C[0].bIsCurrent);
		TArray<FGrimTargetCandidate> D;
		D.Add(MakeCandidate(EGrimTargetCategory::Enemy, 0.5f, 800.f, false, Weights));
		D.Add(MakeCandidate(EGrimTargetCategory::Enemy, 4.f, 800.f, true, Weights));
		FGrimTargetingMath::SortAndCap(D, true, 32, Aim, Keep);
		TestFalse(TEXT("④ 3.5° 차이 — 조준점 쪽으로 넘어감"), D[0].bIsCurrent);
	}
	return true;
}

// 시전할 마법 기준 반응(12-11 탑 문턱 13차): 숫자 키 시전은 고른 마법을 바꾸지 않는다 — 불이 골라진 채 물 슬롯을 눌러도
// 대상은 「물에 반응하나」로 다시 고른다(UGrimTargetingComponent::GetCurrentAimForSpell). 여기서는 반응 표 → 갈래 → 조준점 우선 사슬을 본다.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimTargetingCastSpellTest, "Grimoire.Targeting.Priority.CastSpell", GrimTargetingTestsPrivate::TestFlags)
bool FGrimTargetingCastSpellTest::RunTest(const FString& Parameters)
{
	using namespace GrimTargetingTestsPrivate;
	TArray<FString> Problems;
	TStrongObjectPtr<UDataTable> Table(FGrimElementalReactionLibrary::LoadTableFromCSVFile(
		FPaths::Combine(FPaths::ProjectContentDir(), GetDefault<UGrimInteractionSettings>()->ReactionTableCSV), Problems));
	if (!TestNotNull(TEXT("반응 표를 읽는다"), Table.Get()))
	{
		return false;
	}
	// 시든 목마른 덤불(D03_ThirstyBush): 물에는 규칙(Thirsty_Revive)이 있고 불에는 없다
	FGrimElementalStateArray Wilted;
	TArray<FGrimElementalStateChange> Changes;
	Wilted.SetIntensity(GrimDressingTags::State_Wilted, 1.f, Changes);
	const FGameplayTagContainer Thirsty(GrimDressingTags::Material_Thirsty);
	FGrimElementalStimulus Water;
	Water.Element = GrimTags::Element_Water;
	FGrimElementalStimulus Fire;
	Fire.Element = GrimTags::Element_Fire;
	const bool bReactsWater = FGrimElementalReactionLibrary::FindStimulusRule(Table.Get(), Wilted, Thirsty, Water) != nullptr;
	const bool bReactsFire = FGrimElementalReactionLibrary::FindStimulusRule(Table.Get(), Wilted, Thirsty, Fire) != nullptr;
	TestTrue(TEXT("시든 덤불은 물에 반응"), bReactsWater);
	TestFalse(TEXT("시든 덤불은 불에 반응 없음"), bReactsFire);

	const FGrimTargetScoreWeights Weights;
	const UGrimTargetingSettings* Settings = GetDefault<UGrimTargetingSettings>();
	auto Pick = [&](bool bReacts)
	{
		TArray<FGrimTargetCandidate> C;
		FGrimTargetCandidate Bush = MakeCandidate(FGrimTargetingMath::Categorize(EGrimTargetKind::Object, bReacts), 1.f, 450.f, false, Weights);
		Bush.bPuzzle = true;                 // 조준점 아래(가운데 각 1°, 몸 반지름 4°)
		Bush.RadiusDegrees = 4.f;
		C.Add(MakeCandidate(EGrimTargetCategory::Creature, 6.f, 300.f, false, Weights));   // 곁의 볼퍼팅어(6°, 더 가까움)
		C.Add(Bush);
		FGrimTargetingMath::SortAndCap(C, true, 32, Settings->AimPriorityHalfAngleDegrees, Settings->AimPriorityKeepDegrees);
		return C[0].Category;
	};
	// 시전할 마법(물) 기준이면 조준점 아래 덤불이 곁의 생물을 이긴다
	TestEqual(TEXT("물을 시전하면 조준점 아래 물 반응 덤불"), static_cast<int32>(Pick(bReactsWater)), static_cast<int32>(EGrimTargetCategory::ReactiveObject));
	// 반응 없는 사물(고른 마법 = 불 기준)은 퍼즐이어도 덤이 없다 — 예전 버그의 모습: 곁의 생물이 물을 받았다
	TestEqual(TEXT("반응 없는 사물은 덤 없음 — 곁의 생물"), static_cast<int32>(Pick(bReactsFire)), static_cast<int32>(EGrimTargetCategory::Creature));
	return true;
}

#endif
