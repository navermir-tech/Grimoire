#include "Misc/AutomationTest.h"
#include "World/Dungeon/GrimDungeonMath.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDungeonPlaceTest, "Grimoire.Dungeon.Place",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FGrimDungeonPlaceTest::RunTest(const FString& Parameters)
{
	const double Far = 1e7, Below = 2e5;
	const FVector Entrance(-50000.0, 30000.0, 8000.0);
	for (const EGrimDungeonPlace Place : { EGrimDungeonPlace::Far, EGrimDungeonPlace::Below })
	{
		TestTrue(TEXT("던전 안"), FGrimDungeonMath::IsInDungeonArea(FGrimDungeonMath::GetOrigin(Place, Entrance, Far, Below), Entrance, Far, Below));
	}
	// 2 × 4 km 땅의 네 귀퉁이와 바다 밑 · 하늘은 던전이 아니다
	for (const double X : { -400000.0, 400000.0 })
	{
		for (const double Z : { -30000.0, 100000.0 })
		{
			TestFalse(TEXT("바깥 땅"), FGrimDungeonMath::IsInDungeonArea(Entrance + FVector(X, X, Z), Entrance, Far, Below));
		}
	}
	return true;
}

#endif
