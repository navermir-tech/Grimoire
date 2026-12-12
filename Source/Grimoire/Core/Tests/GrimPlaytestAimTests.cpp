#include "Misc/AutomationTest.h"
#include "Core/Playtest/GrimPlaytestBotMath.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace
{
	// 같은 프레임 시간으로 Seconds 동안 돌렸을 때 보낸 걸음 수
	int32 CountAimSteps(float FrameSeconds, double Seconds)
	{
		double Accum = 0.0;
		int32 Steps = 0;
		const int32 Frames = FMath::RoundToInt(Seconds / FrameSeconds);
		for (int32 Frame = 0; Frame < Frames; ++Frame)
		{
			Steps += FGrimBotMath::AimTick(Accum, FrameSeconds) ? 1 : 0;
		}
		return Steps;
	}
}

// 2026-12-12: 봇 겨눔이 프레임마다 한 걸음이라 실시간 판(약 200 fps)은 12-07 표준 표(30 fps 고정)보다 조준이 7 배 빨랐다.
// 겨눔은 초당 30 걸음 — 30 fps 에서는 예전과 똑같고, 프레임 수가 달라도 1 초 걸음 수가 같아야 한다
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimPlaytestAimStepTest, "Grimoire.Core.Playtest.AimStepFrameRate",
	EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)
bool FGrimPlaytestAimStepTest::RunTest(const FString& Parameters)
{
	// 한 걸음의 양은 예전 값 그대로(남은 각의 35 %, 최대 14)
	TestEqual(TEXT("10° → 3.5"), FGrimBotMath::AimStepAmount(10.f), 3.5f, 1e-4f);
	TestEqual(TEXT("-100° → -14(한 걸음 최대)"), FGrimBotMath::AimStepAmount(-100.f), -14.f, 1e-4f);

	// 30 fps: 프레임마다 한 걸음(들판 표준 판이 안 바뀜)
	{
		double Accum = 0.0;
		bool bEvery = true;
		for (int32 Frame = 0; Frame < 300; ++Frame)
		{
			bEvery &= FGrimBotMath::AimTick(Accum, 1.f / 30.f);
		}
		TestTrue(TEXT("30 fps 는 300 프레임 모두 한 걸음"), bEvery);
	}

	// 60 fps: 두 프레임에 한 걸음 = 30 fps 한 프레임
	{
		double Accum = 0.0;
		const bool bFirst = FGrimBotMath::AimTick(Accum, 1.f / 60.f);
		const bool bSecond = FGrimBotMath::AimTick(Accum, 1.f / 60.f);
		TestFalse(TEXT("60 fps 첫 프레임은 쉼"), bFirst);
		TestTrue(TEXT("60 fps 둘째 프레임에 한 걸음"), bSecond);
	}

	// 1 초 걸음 수: 30 · 60 · 144 · 200 fps 모두 30 ± 1
	for (const float Fps : { 30.f, 60.f, 144.f, 200.f })
	{
		const int32 Steps = CountAimSteps(1.f / Fps, 10.0);
		TestTrue(FString::Printf(TEXT("%.0f fps 10 초 걸음 %d ≈ 300"), Fps, Steps), FMath::Abs(Steps - 300) <= 1);
	}

	// 200 fps: 여섯 ~ 일곱 프레임에 한 걸음
	{
		double Accum = 0.0;
		int32 Since = 0;
		int32 MinGap = MAX_int32;
		int32 MaxGap = 0;
		bool bSeen = false;
		for (int32 Frame = 0; Frame < 2000; ++Frame)
		{
			++Since;
			if (FGrimBotMath::AimTick(Accum, 1.f / 200.f))
			{
				if (bSeen)
				{
					MinGap = FMath::Min(MinGap, Since);
					MaxGap = FMath::Max(MaxGap, Since);
				}
				bSeen = true;
				Since = 0;
			}
		}
		TestTrue(FString::Printf(TEXT("200 fps 걸음 사이 %d ~ %d 프레임 = 6 ~ 7"), MinGap, MaxGap), MinGap >= 6 && MaxGap <= 7);
	}

	// 20 fps(영상 판)는 프레임마다 한 걸음 — 한 프레임에 두 걸음을 겹치지 않는다(초당 20 걸음)
	TestEqual(TEXT("20 fps 10 초 걸음 = 200"), CountAimSteps(1.f / 20.f, 10.0), 200);

	// 큰 끊김(0.5 초) 뒤에도 한 걸음만, 모아 둔 시간을 몰아 쏘지 않는다
	{
		double Accum = 0.0;
		TestTrue(TEXT("끊김 프레임 한 걸음"), FGrimBotMath::AimTick(Accum, 0.5f));
		TestTrue(TEXT("끊김 뒤 남은 시간은 한 주기 안"), Accum < FGrimBotMath::AimStepInterval);
		const int32 After = CountAimSteps(1.f / 200.f, 0.0);
		TestEqual(TEXT("0 초는 걸음 0"), After, 0);
	}
	return true;
}

#endif
