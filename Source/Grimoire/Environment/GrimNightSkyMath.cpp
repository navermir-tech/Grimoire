#include "Environment/GrimNightSkyMath.h"
#include "Environment/GrimTimeOfDayMath.h"

int32 FGrimNightSkyMath::GetNightNumber(double TotalDays)
{
	return FMath::FloorToInt32(TotalDays + 0.5);
}

float FGrimNightSkyMath::GetNightProgress(float TimeOfDay, float DayRatio)
{
	return FGrimTimeOfDayMath::IsNight(TimeOfDay, DayRatio)
		? FMath::Clamp((FGrimTimeOfDayMath::GetSunAngleDegrees(TimeOfDay, DayRatio) - 180.f) / 180.f, 0.f, 1.f)
		: -1.f;
}

float FGrimNightSkyMath::GetMoonPhase(int32 NightNumber, float PhaseNights, float PhaseOffset)
{
	const double Phase = NightNumber / static_cast<double>(FMath::Max(PhaseNights, 1.f)) + PhaseOffset;
	return static_cast<float>(Phase - FMath::FloorToDouble(Phase));
}

float FGrimNightSkyMath::GetMoonFullness(float Phase)
{
	return 0.5f - 0.5f * FMath::Cos(Phase * UE_TWO_PI);
}

FVector FGrimNightSkyMath::GetSecondMoonDirection(const FVector& East, int32 NightNumber, float NightProgress,
	float TiltDegrees, float LagDegrees, float LagSwingDegrees, float SwingNights)
{
	const double Swing = FMath::Sin(UE_DOUBLE_TWO_PI * NightNumber / FMath::Max(SwingNights, 1.f));
	const double Angle = FMath::DegreesToRadians(NightProgress * 180.0 - (LagDegrees + LagSwingDegrees * Swing));
	const FVector Up = FVector::UpVector.RotateAngleAxis(TiltDegrees, East);
	return (East * FMath::Cos(Angle) + Up * FMath::Sin(Angle)).GetSafeNormal();
}

bool FGrimNightSkyMath::IsAuroraNight(int32 NightNumber, float Chance, float Offset)
{
	constexpr double GoldenRatio = 0.6180339887498949;      // 황금비 — 가장 고르게 흩어지는 걸음
	const double Value = NightNumber * GoldenRatio + Offset;
	return Value - FMath::FloorToDouble(Value) < Chance;
}

float FGrimNightSkyMath::GetAuroraEnvelope(float NightProgress, float Start, float End, float Fade)
{
	const float Length = FMath::Max(Fade, KINDA_SMALL_NUMBER);
	return FMath::SmoothStep(Start, Start + Length, NightProgress) * (1.f - FMath::SmoothStep(End - Length, End, NightProgress));
}

float FGrimNightSkyMath::GetSkyTurn(float SunAngleDegrees, float OffsetTurns)
{
	return FMath::Frac(OffsetTurns - (SunAngleDegrees - 180.f) / 360.f);
}

float FGrimNightSkyMath::GetCloudOpacity(float NightBlend, float StarVisibility, float CloudyStarVisibility, float ClearNightOpacity)
{
	const float Clear = FMath::GetRangePct(FMath::Min(CloudyStarVisibility, 0.99f), 1.f, StarVisibility);
	return FMath::Lerp(1.f, ClearNightOpacity, FMath::Clamp(NightBlend, 0.f, 1.f) * FMath::Clamp(Clear, 0.f, 1.f));
}
