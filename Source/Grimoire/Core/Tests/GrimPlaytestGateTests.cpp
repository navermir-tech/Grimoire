#include "Misc/AutomationTest.h"
#include "Core/GrimPlaytestGate.h"

#if WITH_DEV_AUTOMATION_TESTS

// 2026-12-09: 젬냥 이름 창이 열린 채 각본이 걸었다(사람의 W 는 창의 글 칸으로 간다). 각본 줄마다 창을 먼저 다루는 규칙.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimPlaytestGateTest, "Grimoire.Core.Playtest.NameWindowGate",
	EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)
bool FGrimPlaytestGateTest::RunTest(const FString& Parameters)
{
	// 창이 없으면 무엇이든 그대로
	for (const TCHAR* Verb : { TEXT("walk"), TEXT("look"), TEXT("pitch"), TEXT("key"), TEXT("wait"), TEXT("shot"), TEXT("say"), TEXT("name") })
	{
		TestTrue(FString::Printf(TEXT("창 없음 · %s → 그대로"), Verb), FGrimPlayGate::Decide(Verb, false) == EGrimPlayGate::Go);
	}
	// 창이 떠 있으면 키 · 마우스를 넣는 줄은 먼저 「나중에」
	for (const TCHAR* Verb : { TEXT("walk"), TEXT("look"), TEXT("pitch"), TEXT("key") })
	{
		TestTrue(FString::Printf(TEXT("창 떠 있음 · %s → 나중에"), Verb), FGrimPlayGate::Decide(Verb, true) == EGrimPlayGate::NameLater);
	}
	// 누르지 않는 줄 · name 줄은 창을 그대로 둔다(창을 찍거나 이름을 짓는다)
	for (const TCHAR* Verb : { TEXT("wait"), TEXT("shot"), TEXT("say"), TEXT("name") })
	{
		TestTrue(FString::Printf(TEXT("창 떠 있음 · %s → 그대로"), Verb), FGrimPlayGate::Decide(Verb, true) == EGrimPlayGate::Go);
	}
	return true;
}

#endif
