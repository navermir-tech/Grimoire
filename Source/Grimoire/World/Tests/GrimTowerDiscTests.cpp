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
	// 버튼: 한 층씩, 끝에서는 더 못 간다(지하 1층 · 대홀 · 회랑 · 18 ~ 68 m · 등실 = 15 곳)
	TestEqual(TEXT("위 버튼"), FGrimTowerDiscMath::NextStop(5, 15, 1), 6);
	TestEqual(TEXT("아래 버튼"), FGrimTowerDiscMath::NextStop(5, 15, -1), 4);
	TestEqual(TEXT("꼭대기에서 위"), FGrimTowerDiscMath::NextStop(14, 15, 1), INDEX_NONE);
	TestEqual(TEXT("맨 아래에서 아래"), FGrimTowerDiscMath::NextStop(0, 15, -1), INDEX_NONE);
	TestEqual(TEXT("버튼 앞이 아니면 없음"), FGrimTowerDiscMath::NextStop(5, 15, 0), INDEX_NONE);
	// 버튼 앞에 서야 눌린다
	TestEqual(TEXT("위 버튼 앞"), FGrimTowerDiscMath::ButtonAt(FVector2D(0, 100), 175.f, 130.f), 1);
	TestEqual(TEXT("아래 버튼 앞"), FGrimTowerDiscMath::ButtonAt(FVector2D(30, -120), 175.f, 130.f), -1);
	TestEqual(TEXT("원판 가운데"), FGrimTowerDiscMath::ButtonAt(FVector2D(0, 0), 175.f, 130.f), 0);
	// 안내 글
	const TArray<FString> Floors = { TEXT("대홀"), TEXT("견습생 거실"), TEXT("기숙사") };
	TestEqual(TEXT("위로 글"), FGrimTowerDiscMath::RidePrompt(Floors, 1, 2), FString(TEXT("원판 위로 — 기숙사")));
	TestEqual(TEXT("아래로 글"), FGrimTowerDiscMath::RidePrompt(Floors, 1, 0), FString(TEXT("원판 아래로 — 대홀")));
	// 대홀 바닥 덮개: 원판이 그 높이를 지날 때만 연다
	TestFalse(TEXT("원판이 대홀에 있으면 원판이 막는다"), FGrimTowerDiscMath::IsCoverClosed(0.f, 0.f));
	TestFalse(TEXT("탄 사람 머리가 지나는 동안"), FGrimTowerDiscMath::IsCoverClosed(-200.f, 0.f));
	TestTrue(TEXT("지하 1층"), FGrimTowerDiscMath::IsCoverClosed(-568.f, 0.f));
	TestTrue(TEXT("위층"), FGrimTowerDiscMath::IsCoverClosed(900.f, 0.f));
	return true;
}

#endif
