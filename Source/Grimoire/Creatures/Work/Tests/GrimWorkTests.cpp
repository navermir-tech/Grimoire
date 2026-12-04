// 일꾼 자동화 테스트 — Grimoire.Work.*

#include "Creatures/Work/GrimWorkPath.h"
#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimWorkPathSearchTest, "Grimoire.Work.Path", EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FGrimWorkPathSearchTest::RunTest(const FString& Parameters)
{
	using EResult = FGrimWorkPathSearch::EResult;
	const FVector Start(0.f, 0.f, 0.f);
	const FVector Goal(1000.f, 0.f, 0.f);

	// 빈 터: 곧은 길.
	FGrimWorkPathSearch Open;
	Open.Begin(Start, Goal, 100.f, 50.f, 4000.f, 6000);
	auto Anywhere = [](const FVector&, const FVector& To, FVector& OutFoot) { OutFoot = To; return true; };
	TestEqual(TEXT("빈 터는 찾는다"), Open.Step(6000, Anywhere), EResult::Found);
	TestEqual(TEXT("곧은 길 칸 수"), Open.GetPath().Num(), 18);

	// x = 500 에 벽, y = 600 위로만 열려 있다.
	auto Wall = [](const FVector&, const FVector& To, FVector& OutFoot) { OutFoot = To; return FMath::Abs(To.X - 500.f) > 30.f || To.Y > 600.f; };
	FGrimWorkPathSearch Around;
	Around.Begin(Start, Goal, 100.f, 50.f, 4000.f, 6000);
	TestEqual(TEXT("조금씩 나눠 풀면 아직 찾는 중"), Around.Step(5, Wall), EResult::Searching);
	TestEqual(TEXT("돌아가는 길을 찾는다"), Around.Step(6000, Wall), EResult::Found);
	bool bThroughGap = false;
	for (const FVector& Point : Around.GetPath())
	{
		bThroughGap |= FMath::Abs(Point.X - 500.f) <= 30.f && Point.Y > 600.f;
	}
	TestTrue(TEXT("열린 곳으로 지난다"), bThroughGap);

	// 다 막힘: 실패로 끝난다(끝없이 돌지 않는다).
	auto Closed = [](const FVector&, const FVector& To, FVector& OutFoot) { OutFoot = To; return To.Size2D() < 300.f; };
	FGrimWorkPathSearch Stuck;
	Stuck.Begin(Start, Goal, 100.f, 50.f, 4000.f, 6000);
	TestEqual(TEXT("막히면 실패"), Stuck.Step(6000, Closed), EResult::Failed);
	return true;
}

#endif
