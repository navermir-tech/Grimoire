#include "Misc/AutomationTest.h"
#include "Character/GrimCameraSelfHide.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace GrimCameraSelfHideTestsPrivate
{
	constexpr EAutomationTestFlags TestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCameraSelfHideTest, "Grimoire.Character.CameraSelfHide", GrimCameraSelfHideTestsPrivate::TestFlags)
bool FGrimCameraSelfHideTest::RunTest(const FString& Parameters)
{
	// 캡슐 반높이 96 · 반지름 42(플레이어 캡슐) — 가운데 원점
	const FVector Center = FVector::ZeroVector;
	const float Half = 96.f, Radius = 42.f;
	TestEqual(TEXT("옆 100 cm = 겉면 58"), FGrimCameraSelfHideMath::DistanceToCapsule(FVector(100.f, 0.f, 0.f), Center, Half, Radius), 58.f, 0.01f);
	TestEqual(TEXT("머리 위 200 = 꼭대기(96)에서 104"), FGrimCameraSelfHideMath::DistanceToCapsule(FVector(0.f, 0.f, 200.f), Center, Half, Radius), 104.f, 0.01f);
	TestTrue(TEXT("캡슐 안이면 0 아래"), FGrimCameraSelfHideMath::DistanceToCapsule(FVector(10.f, 0.f, 30.f), Center, Half, Radius) < 0.f);
	// 평소 구도(뒤 270 · 오른쪽 55 · 위 65)와 줌(붐 160)은 숨기지 않는다
	TestTrue(TEXT("평소 구도는 먼 편"), FGrimCameraSelfHideMath::DistanceToCapsule(FVector(-270.f, 55.f, 65.f), Center, Half, Radius) > 200.f);
	TestTrue(TEXT("줌 구도도 문턱 밖"), FGrimCameraSelfHideMath::DistanceToCapsule(FVector(-160.f, 55.f, 65.f), Center, Half, Radius) > 70.f);

	// 문턱 둘(55 숨김 · 70 보임) — 사이에서는 지금 상태를 지킨다
	TestFalse(TEXT("보이는 중 · 60 = 그대로 보임"), FGrimCameraSelfHideMath::ShouldHide(false, 60.f, 55.f, 70.f));
	TestTrue(TEXT("보이는 중 · 50 = 숨김"), FGrimCameraSelfHideMath::ShouldHide(false, 50.f, 55.f, 70.f));
	TestTrue(TEXT("숨긴 중 · 60 = 그대로 숨김"), FGrimCameraSelfHideMath::ShouldHide(true, 60.f, 55.f, 70.f));
	TestFalse(TEXT("숨긴 중 · 75 = 보임"), FGrimCameraSelfHideMath::ShouldHide(true, 75.f, 55.f, 70.f));
	TestTrue(TEXT("몸속(-20) = 숨김"), FGrimCameraSelfHideMath::ShouldHide(false, -20.f, 55.f, 70.f));
	// 보임 문턱을 숨김보다 작게 잘못 적어도 깜빡이지 않게(큰 쪽을 쓴다)
	TestTrue(TEXT("잘못 적은 문턱 — 숨긴 중 · 52 = 숨김"), FGrimCameraSelfHideMath::ShouldHide(true, 52.f, 55.f, 40.f));
	return true;
}

#endif
