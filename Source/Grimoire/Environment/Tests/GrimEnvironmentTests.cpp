#include "Misc/AutomationTest.h"
#include "Environment/GrimEnvironmentSettings.h"
#include "Environment/GrimNightSkyMath.h"
#include "Environment/GrimSkyController.h"
#include "Environment/GrimTimeOfDayMath.h"
#include "Environment/GrimWeatherSettings.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace
{
	constexpr EAutomationTestFlags GrimEnvironmentTestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimTimeExtrapolationTest, "Grimoire.Environment.TimeOfDay.Extrapolation", GrimEnvironmentTestFlags)
bool FGrimTimeExtrapolationTest::RunTest(const FString& Parameters)
{
	const double DayLength = 48.0 * 60.0;

	// 서버 100초에 0.25(06:00)였으면, 하루의 1/4(720초) 뒤에는 정오.
	const double Noon = FGrimTimeOfDayMath::ExtrapolateTotalDays(0.25, 100.0, 100.0 + DayLength / 4.0, DayLength);
	TestEqual(TEXT("하루 1/4 뒤 정오"), Noon, 0.5, 1e-9);

	// 날짜를 넘기면 DayIndex 가 오르고 시각은 소수부.
	const double NextDay = FGrimTimeOfDayMath::ExtrapolateTotalDays(0.9, 0.0, DayLength * 0.2, DayLength);
	TestEqual(TEXT("다음 날"), FGrimTimeOfDayMath::GetDayIndex(NextDay), 1);
	TestEqual(TEXT("다음 날 시각"), FGrimTimeOfDayMath::GetTimeOfDay(NextDay), 0.1f, 1e-4f);

	// 클라이언트 시계가 스냅숏보다 늦어도 시간은 거꾸로 가지 않는다.
	TestEqual(TEXT("과거 시각은 스냅숏 그대로"), FGrimTimeOfDayMath::ExtrapolateTotalDays(0.3, 50.0, 49.0, DayLength), 0.3, 1e-9);

	// 같은 스냅숏에서 외삽한 두 시점은 경과 시간에 비례한다(클라이언트 · 서버가 같은 식을 쓴다).
	const double A = FGrimTimeOfDayMath::ExtrapolateTotalDays(1.0, 10.0, 70.0, DayLength);
	const double B = FGrimTimeOfDayMath::ExtrapolateTotalDays(1.0, 10.0, 130.0, DayLength);
	TestEqual(TEXT("1분 차이"), (B - A) * DayLength, 60.0, 1e-6);

	// 기본 설정: 48분, 낮 비율 0.625.
	const UGrimEnvironmentSettings* Defaults = GetDefault<UGrimEnvironmentSettings>();
	TestTrue(TEXT("하루 길이 설정"), Defaults->DayLengthMinutes > 0.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimTimeNightTest, "Grimoire.Environment.TimeOfDay.Night", GrimEnvironmentTestFlags)
bool FGrimTimeNightTest::RunTest(const FString& Parameters)
{
	const float Ratio = 0.625f;
	TestEqual(TEXT("해돋이 04:30"), FGrimTimeOfDayMath::GetDawn(Ratio), 0.1875f, 1e-5f);
	TestEqual(TEXT("해넘이 19:30"), FGrimTimeOfDayMath::GetDusk(Ratio), 0.8125f, 1e-5f);

	TestTrue(TEXT("자정은 밤"), FGrimTimeOfDayMath::IsNight(0.f, Ratio));
	TestFalse(TEXT("정오는 낮"), FGrimTimeOfDayMath::IsNight(0.5f, Ratio));
	TestFalse(TEXT("해돋이 순간은 낮"), FGrimTimeOfDayMath::IsNight(0.1875f, Ratio));
	TestTrue(TEXT("해넘이 순간은 밤"), FGrimTimeOfDayMath::IsNight(0.8125f, Ratio));

	TestEqual(TEXT("해돋이 각 0"), FGrimTimeOfDayMath::GetSunAngleDegrees(0.1875f, Ratio), 0.f, 1e-3f);
	TestEqual(TEXT("정오 각 90"), FGrimTimeOfDayMath::GetSunAngleDegrees(0.5f, Ratio), 90.f, 1e-3f);
	TestEqual(TEXT("해넘이 각 180"), FGrimTimeOfDayMath::GetSunAngleDegrees(0.8125f, Ratio), 180.f, 1e-3f);
	TestEqual(TEXT("자정 각 270"), FGrimTimeOfDayMath::GetSunAngleDegrees(0.f, Ratio), 270.f, 1e-3f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimAmbientTemperatureTest, "Grimoire.Environment.Temperature.TimeCurve", GrimEnvironmentTestFlags)
bool FGrimAmbientTemperatureTest::RunTest(const FString& Parameters)
{
	const float Min = 6.f, Max = 22.f, Coldest = 0.2f, Warmest = 0.6f;
	auto Temp = [&](float T) { return FGrimTimeOfDayMath::GetAmbientTemperature(T, Min, Max, Coldest, Warmest); };

	TestEqual(TEXT("가장 추운 시각 = 최저"), Temp(Coldest), Min, 1e-3f);
	TestEqual(TEXT("가장 더운 시각 = 최고"), Temp(Warmest), Max, 1e-3f);
	TestTrue(TEXT("자정이 정오보다 춥다"), Temp(0.f) < Temp(0.5f));
	TestTrue(TEXT("밤 22시가 낮 14시보다 춥다"), Temp(22.f / 24.f) < Temp(14.f / 24.f));

	// 하루 내내 범위 안, 자정을 넘을 때 끊기지 않는다.
	for (int32 i = 0; i <= 96; ++i)
	{
		const float T = Temp(i / 96.f);
		TestTrue(TEXT("범위 안"), T >= Min - 1e-3f && T <= Max + 1e-3f);
	}
	TestEqual(TEXT("자정 연속"), Temp(0.f), Temp(0.99999f), 1e-2f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimNightBlendTest, "Grimoire.Environment.Sky.NightBlend", GrimEnvironmentTestFlags)
bool FGrimNightBlendTest::RunTest(const FString& Parameters)
{
	// 밤 화면(Q101 · BUG-008)은 밤 섞임만큼 걸린다: 낮에는 정확히 0(낮 화면을 건드리지 않는다), 밤에는 1, 사이는 끊김 없이.
	const AGrimSkyController* Sky = GetDefault<AGrimSkyController>();
	const UGrimEnvironmentSettings* Settings = GetDefault<UGrimEnvironmentSettings>();
	const float Fade = Sky->HorizonFade;

	TestEqual(TEXT("한낮은 0"), FGrimTimeOfDayMath::GetNightBlend(0.9f, Fade), 0.f);
	TestEqual(TEXT("해넘이 순간(해가 지평선)도 0 — 해질녘 화면 그대로"), FGrimTimeOfDayMath::GetNightBlend(0.f, Fade), 0.f);
	TestEqual(TEXT("한밤은 1"), FGrimTimeOfDayMath::GetNightBlend(-0.9f, Fade), 1.f);
	TestEqual(TEXT("해가 2 × HorizonFade 아래면 1"), FGrimTimeOfDayMath::GetNightBlend(-2.f * Fade, Fade), 1.f);
	TestEqual(TEXT("그 가운데는 절반"), FGrimTimeOfDayMath::GetNightBlend(-Fade, Fade), 0.5f, 1e-4f);
	TestEqual(TEXT("낮 섞임: 지평선은 절반"), FGrimTimeOfDayMath::GetDayBlend(0.f, Fade), 0.5f, 1e-4f);
	TestTrue(TEXT("해와 밤이 같이 다 켜지지 않는다"), FGrimTimeOfDayMath::GetDayBlend(-0.05f, Fade) + FGrimTimeOfDayMath::GetNightBlend(-0.05f, Fade) <= 1.f + 1e-4f);

	// 하루를 0.6초(48분 하루) 간격으로 걸어 본다 — 해 높이는 하늘 컨트롤러와 같은 식(사인 × 궤도 기울기의 코사인).
	const float TiltCos = FMath::Cos(FMath::DegreesToRadians(Sky->OrbitTiltDegrees));
	auto BlendAt = [&](float TimeOfDay)
	{
		const float Angle = FMath::DegreesToRadians(FGrimTimeOfDayMath::GetSunAngleDegrees(TimeOfDay, Settings->DayRatio));
		return FGrimTimeOfDayMath::GetNightBlend(FMath::Sin(Angle) * TiltCos, Fade);
	};
	const int32 Steps = 4800;
	float MaxStep = 0.f;
	for (int32 i = 0; i < Steps; ++i)
	{
		const float A = BlendAt(static_cast<float>(i) / Steps);
		const float B = BlendAt(static_cast<float>(i + 1) / Steps);
		TestTrue(TEXT("범위 0~1"), A >= 0.f && A <= 1.f);
		MaxStep = FMath::Max(MaxStep, FMath::Abs(B - A));
	}
	TestTrue(TEXT("해질녘 · 새벽에 튀지 않는다(0.6초에 5% 미만)"), MaxStep < 0.05f);
	TestEqual(TEXT("정오"), BlendAt(0.5f), 0.f);
	TestEqual(TEXT("자정"), BlendAt(0.f), 1.f);

	// 달빛 최저 높이: 해가 막 졌을 때(맞은편 달이 지평선) 달은 같은 방위에서 최저 높이로, 높이 뜬 달은 그대로 맞은편.
	const FVector SunJustSet = FVector(1.0, 0.0, -0.05).GetSafeNormal();
	const FVector LowMoon = FGrimTimeOfDayMath::GetMoonDirection(SunJustSet, 30.f);
	TestEqual(TEXT("낮은 달은 30도로 올린다"), LowMoon.Z, 0.5, 1e-4);
	TestTrue(TEXT("방위는 해의 맞은편"), LowMoon.X < -0.8 && FMath::Abs(LowMoon.Y) < 1e-4);
	TestEqual(TEXT("단위 벡터"), LowMoon.Size(), 1.0, 1e-4);
	const FVector SunDeep = FVector(0.3, 0.0, -0.95).GetSafeNormal();
	TestTrue(TEXT("높이 뜬 달은 그대로 맞은편"), FGrimTimeOfDayMath::GetMoonDirection(SunDeep, 30.f).Equals(-SunDeep, 1e-4));
	TestTrue(TEXT("0도면 늘 맞은편"), FGrimTimeOfDayMath::GetMoonDirection(SunJustSet, 0.f).Equals(-SunJustSet, 1e-4));
	TestTrue(TEXT("기본 최저 높이"), Sky->MoonMinElevationDegrees > 0.f && Sky->MoonMinElevationDegrees < 80.f);

	// 값: 노출 하한은 엔진 기본(-10 = 끝없이 끌어올림)보다 높아야 밤이 낮처럼 보이지 않는다. 채도는 0~1.
	TestTrue(TEXT("밤 노출 하한이 묶여 있다"), Settings->NightExposureMinEV100 > -10.f && Settings->NightExposureMinEV100 < 10.f);
	TestTrue(TEXT("해넘이 노출 하한 → 밤 노출 하한으로 오른다(어스름이 밤보다 밝게 끌어올려지지 않음)"),
		Settings->TwilightExposureMinEV100 > -10.f && Settings->TwilightExposureMinEV100 <= Settings->NightExposureMinEV100);
	// Q298 바탕 노출: 실내 하한은 엔진 기본보다 높고(어두운 방을 끝없이 끌어올리지 않음), 바깥(실내 정도 0)은 엔진 그대로 · 실내 1 은 설정값.
	TestTrue(TEXT("실내 노출 하한이 묶여 있다"), Settings->IndoorExposureMinEV100 > FGrimTimeOfDayMath::EngineExposureMinEV100);
	TestEqual(TEXT("바깥은 엔진 기본"), FGrimTimeOfDayMath::GetIndoorExposureMin(0.f, -3.f), FGrimTimeOfDayMath::EngineExposureMinEV100);
	TestEqual(TEXT("실내는 설정값"), FGrimTimeOfDayMath::GetIndoorExposureMin(1.f, -3.f), -3.f);
	TestEqual(TEXT("반쯤은 사이"), FGrimTimeOfDayMath::GetIndoorExposureMin(0.5f, -4.f), -7.f);
	TestTrue(TEXT("노출 따라오는 속도"), Settings->ExposureSpeedUp > 0.f && Settings->ExposureSpeedDown > 0.f);
	TestTrue(TEXT("밤 채도"), Settings->NightSaturation > 0.f && Settings->NightSaturation <= 1.f);
	TestTrue(TEXT("밤 어두운 영역 채도가 전체보다 낮다"), Settings->NightShadowSaturation >= 0.f && Settings->NightShadowSaturation <= Settings->NightSaturation);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimNightSkyTest, "Grimoire.Environment.Sky.NightSky", GrimEnvironmentTestFlags)
bool FGrimNightSkyTest::RunTest(const FString& Parameters)
{
	const UGrimEnvironmentSettings* Settings = GetDefault<UGrimEnvironmentSettings>();
	const AGrimSkyController* Sky = GetDefault<AGrimSkyController>();
	const float Ratio = Settings->DayRatio;

	// 밤 번호: 첫 밤(0 일째 저녁 ~ 1 일째 새벽) = 1, 자정에 안 바뀌고 정오에 바뀐다.
	TestEqual(TEXT("첫날 저녁"), FGrimNightSkyMath::GetNightNumber(0.9), 1);
	TestEqual(TEXT("자정을 넘어도 같은 밤"), FGrimNightSkyMath::GetNightNumber(1.1), 1);
	TestEqual(TEXT("다음 저녁"), FGrimNightSkyMath::GetNightNumber(1.9), 2);

	TestEqual(TEXT("낮에는 밤의 진행이 없다"), FGrimNightSkyMath::GetNightProgress(0.5f, Ratio), -1.f);
	TestEqual(TEXT("자정은 밤의 절반"), FGrimNightSkyMath::GetNightProgress(0.f, Ratio), 0.5f, 1e-3f);

	// 달 모양: 큰 달은 여덟 밤, 작은 달은 다섯 밤에 한 바퀴. 둘 다 보름인 밤은 40 밤에 한 번.
	auto Phase = [](const FGrimMoonLook& Look, int32 Night) { return FGrimNightSkyMath::GetMoonPhase(Night, Look.PhaseNights, Look.PhaseOffset); };
	TestEqual(TEXT("큰 달은 여덟 밤"), Settings->MoonLook.PhaseNights, 8.f);
	TestEqual(TEXT("네 번째 밤은 보름"), Phase(Settings->MoonLook, 4), 0.5f, 1e-4f);
	TestEqual(TEXT("여덟 밤 뒤 같은 모양"), Phase(Settings->MoonLook, 3), Phase(Settings->MoonLook, 11), 1e-4f);
	TestEqual(TEXT("음수 밤도 0 ~ 1"), FGrimNightSkyMath::GetMoonPhase(-1, 8.f, 0.f), 0.875f, 1e-4f);
	TestEqual(TEXT("그믐은 안 참"), FGrimNightSkyMath::GetMoonFullness(0.f), 0.f, 1e-4f);
	TestEqual(TEXT("보름은 다 참"), FGrimNightSkyMath::GetMoonFullness(0.5f), 1.f, 1e-4f);
	int32 BothFull = 0;
	for (int32 Night = 1; Night <= 120; ++Night)
	{
		BothFull += FMath::IsNearlyEqual(Phase(Settings->MoonLook, Night), 0.5f, 1e-3f) && FMath::IsNearlyEqual(Phase(Settings->SecondMoonLook, Night), 0.5f, 1e-3f);
	}
	TestEqual(TEXT("함께 보름인 밤은 40 밤에 한 번"), BothFull, 3);

	// 두 달이 겹치지 않고, 작은 달도 밤의 대부분 떠 있다(해 길은 하늘 컨트롤러와 같은 식).
	const FVector East = FRotator(0.f, Sky->SunriseYawDegrees, 0.f).Vector();
	const FVector Up = FVector::UpVector.RotateAngleAxis(Sky->OrbitTiltDegrees, East);
	double Closest = 180.0;
	int32 Risen = 0, Samples = 0;
	for (int32 Night = 1; Night <= 120; ++Night)
	{
		for (float Progress = 0.01f; Progress < 1.f; Progress += 0.02f, ++Samples)
		{
			const double Angle = PI * Progress;
			const FVector First = FGrimTimeOfDayMath::GetMoonDirection(-(East * FMath::Cos(Angle) + Up * FMath::Sin(Angle)), Sky->MoonMinElevationDegrees);
			const FVector Second = FGrimNightSkyMath::GetSecondMoonDirection(East, Night, Progress, Settings->SecondMoonTiltDegrees,
				Settings->SecondMoonLagDegrees, Settings->SecondMoonLagSwingDegrees, Settings->SecondMoonSwingNights);
			if (Second.Z > 0.0)
			{
				++Risen;
				Closest = FMath::Min(Closest, FMath::RadiansToDegrees(FMath::Acos(FVector::DotProduct(First, Second))));
			}
		}
	}
	TestTrue(FString::Printf(TEXT("두 달이 10도 넘게 떨어져 있다(%.1f도)"), Closest), Closest > 10.0);
	TestTrue(TEXT("작은 달이 밤의 70 % 넘게 떠 있다"), Risen > Samples * 0.7);

	// 하늘 구름(Q430): 맑은 밤에만 옅어지고 낮 · 흐린 밤은 그대로
	const UGrimWeatherSettings* WeatherSettings = GetDefault<UGrimWeatherSettings>();
	const float Cloudy = WeatherSettings->CloudyProfile.StarVisibility;
	TestEqual(TEXT("맑은 밤의 구름은 옅다"), FGrimNightSkyMath::GetCloudOpacity(1.f, WeatherSettings->ClearProfile.StarVisibility, Cloudy, 0.1f), 0.1f, 1e-4f);
	TestEqual(TEXT("흐린 밤의 구름은 그대로"), FGrimNightSkyMath::GetCloudOpacity(1.f, Cloudy, Cloudy, 0.1f), 1.f);
	TestEqual(TEXT("비 오는 밤의 구름은 그대로"), FGrimNightSkyMath::GetCloudOpacity(1.f, WeatherSettings->RainProfile.StarVisibility, Cloudy, 0.1f), 1.f);
	TestEqual(TEXT("맑은 낮의 구름은 그대로"), FGrimNightSkyMath::GetCloudOpacity(0.f, 1.f, Cloudy, 0.1f), 1.f);

	// 오로라: 다른 곳은 다섯 밤에 한 번, 북부 고지는 세 밤에 한 번(Q417). 다른 곳에 뜬 밤에는 고지에도 뜨고, 오래 쉬지 않는다.
	const FGrimSkyLook& Meadow = Settings->FindSkyLook(TEXT("Sec_Pasture"), TEXT("Meadow"));
	const FGrimSkyLook& Highland = Settings->FindSkyLook(TEXT("Sec_Highland"), TEXT("Meadow"));
	TestEqual(TEXT("구역 줄이 없으면 기후 지역 줄"), Settings->FindSkyLook(NAME_None, TEXT("SnowPeak")).AuroraChance, 1.f);
	int32 MeadowNights = 0, HighlandNights = 0, LastMeadow = 0, LongestGap = 0;
	bool bNested = true;
	for (int32 Night = 1; Night <= 3000; ++Night)
	{
		const bool bMeadow = FGrimNightSkyMath::IsAuroraNight(Night, Meadow.AuroraChance, Settings->AuroraNightOffset);
		const bool bHighland = FGrimNightSkyMath::IsAuroraNight(Night, Highland.AuroraChance, Settings->AuroraNightOffset);
		MeadowNights += bMeadow;
		HighlandNights += bHighland;
		bNested &= !bMeadow || bHighland;
		if (bMeadow)
		{
			LongestGap = FMath::Max(LongestGap, Night - LastMeadow);
			LastMeadow = Night;
		}
	}
	TestTrue(TEXT("다른 곳은 다섯 밤에 한 번"), FMath::Abs(MeadowNights - 600) <= 10);
	TestTrue(TEXT("북부 고지는 세 밤에 한 번"), FMath::Abs(HighlandNights - 1000) <= 10);
	TestTrue(TEXT("다른 곳에 뜬 밤에는 고지에도 뜬다"), bNested);
	TestTrue(TEXT("여덟 밤 넘게 쉬지 않는다"), LongestGap <= 8);
	TestFalse(TEXT("확률 0 은 안 뜬다"), FGrimNightSkyMath::IsAuroraNight(2, 0.f, Settings->AuroraNightOffset));
	TestTrue(TEXT("확률 1 은 늘 뜬다"), FGrimNightSkyMath::IsAuroraNight(5, 1.f, Settings->AuroraNightOffset));

	// 켜지고 꺼질 때 튀지 않는다 · 해넘이와 해돋이에는 꺼져 있다 · 한밤에는 다 켜져 있다.
	auto Envelope = [&](float Progress) { return FGrimNightSkyMath::GetAuroraEnvelope(Progress, Settings->AuroraStart, Settings->AuroraEnd, Settings->AuroraFade); };
	TestEqual(TEXT("해넘이"), Envelope(0.f), 0.f);
	TestEqual(TEXT("해돋이"), Envelope(1.f), 0.f);
	TestEqual(TEXT("한밤"), Envelope(0.5f), 1.f);
	TestEqual(TEXT("낮"), Envelope(-1.f), 0.f);
	float MaxStep = 0.f;
	for (int32 i = 0; i < 1000; ++i)
	{
		MaxStep = FMath::Max(MaxStep, FMath::Abs(Envelope((i + 1) / 1000.f) - Envelope(i / 1000.f)));
	}
	TestTrue(TEXT("한 번에 5 % 넘게 튀지 않는다"), MaxStep < 0.05f);

	// 별은 자정 · 해넘이 · 해돋이에 끊기지 않고 하루 한 바퀴 돈다.
	auto Turn = [&](float TimeOfDay) { return FGrimNightSkyMath::GetSkyTurn(FGrimTimeOfDayMath::GetSunAngleDegrees(TimeOfDay, Ratio), Settings->SkyTurnOffset); };
	for (int32 i = 0; i < 2000; ++i)
	{
		const float Delta = FMath::Abs(Turn((i + 1) / 2000.f) - Turn(i / 2000.f));
		if (FMath::Min(Delta, 1.f - Delta) > 0.002f)
		{
			AddError(FString::Printf(TEXT("별이 튄다 — 시각 %.4f"), i / 2000.f));
			break;
		}
	}

	// 날씨: 맑으면 다 보이고 비 오면 안 보인다.
	const UGrimWeatherSettings* Weather = GetDefault<UGrimWeatherSettings>();
	TestEqual(TEXT("맑은 밤"), Weather->GetProfile(EGrimWeatherType::Clear).StarVisibility, 1.f);
	TestEqual(TEXT("비 오는 밤"), Weather->GetProfile(EGrimWeatherType::Rain).StarVisibility, 0.f);
	TestTrue(TEXT("오로라 밤에는 은하수가 물러난다"), Settings->AuroraNightMilkyWayLuminance < Settings->MilkyWayLuminance * 0.5f);
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
