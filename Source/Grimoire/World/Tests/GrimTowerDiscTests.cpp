// 마법탑 떠오르는 원판(Q347) 계산 테스트 — docs/systems/tower.md 「원판」, docs/qa/level.md
#include "Misc/AutomationTest.h"
#include "World/GrimTowerDisc.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimTowerDiscMathTest, "Grimoire.World.TowerDisc.Math",
	EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)

bool FGrimTowerDiscMathTest::RunTest(const FString& Parameters)
{
	// 대홀(0) → 19 m 기숙사(1900 cm), 초당 6 m
	TestEqual(TEXT("걸리는 시간"), FGrimTowerDiscMath::TravelTime(0.f, 1900.f, 600.f), 1900.0 / 600.0, 1e-6);
	TestEqual(TEXT("출발 전"), FGrimTowerDiscMath::HeightAt(0.f, 1900.f, -1.0, 600.f), 0.f);
	TestEqual(TEXT("1 초 뒤"), FGrimTowerDiscMath::HeightAt(0.f, 1900.f, 1.0, 600.f), 600.f, 0.01f);
	TestEqual(TEXT("도착 뒤"), FGrimTowerDiscMath::HeightAt(0.f, 1900.f, 10.0, 600.f), 1900.f);
	TestEqual(TEXT("내려가기"), FGrimTowerDiscMath::HeightAt(7000.f, 1400.f, 2.0, 600.f), 5800.f, 0.01f);
	TestEqual(TEXT("속도 0 은 바로 도착"), FGrimTowerDiscMath::HeightAt(0.f, 500.f, 0.0, 0.f), 500.f);
	// 층 고르기: 13 곳(대홀 · 14 ~ 64 · 등실)
	TestEqual(TEXT("대홀에선 위로"), FGrimTowerDiscMath::NextStop(0, 13, -60.f), 1);
	TestEqual(TEXT("꼭대기에선 아래로"), FGrimTowerDiscMath::NextStop(12, 13, 30.f), 11);
	TestEqual(TEXT("앞을 보면 위로"), FGrimTowerDiscMath::NextStop(5, 13, 0.f), 6);
	TestEqual(TEXT("내려다보면 아래로"), FGrimTowerDiscMath::NextStop(5, 13, -45.f), 4);
	TestEqual(TEXT("서는 곳 하나면 없음"), FGrimTowerDiscMath::NextStop(0, 1, 0.f), INDEX_NONE);
	TestEqual(TEXT("범위 밖"), FGrimTowerDiscMath::NextStop(13, 13, 0.f), INDEX_NONE);
	// 안내 글: 가운데 층에서는 위 · 아래 두 길이 다 나온다(기숙사에서 대홀로 내려가는 법을 글로 알린다)
	const TArray<FString> Floors = { TEXT("대홀"), TEXT("견습생 거실"), TEXT("기숙사"), TEXT("연금실") };
	TestEqual(TEXT("기숙사 · 앞을 볼 때"), FGrimTowerDiscMath::RidePrompt(Floors, 2, 3), FString(TEXT("원판 위 층으로 — 연금실 (발밑을 내려다보면 아래 층 견습생 거실)")));
	TestEqual(TEXT("거실 · 내려다볼 때"), FGrimTowerDiscMath::RidePrompt(Floors, 1, 0), FString(TEXT("원판 아래 층으로 — 대홀 (앞을 보면 위 층 기숙사)")));
	TestEqual(TEXT("대홀 — 위만"), FGrimTowerDiscMath::RidePrompt(Floors, 0, 1), FString(TEXT("원판 위 층으로 — 견습생 거실")));
	return true;
}

#endif
