#pragma once

#include "CoreMinimal.h"

/**
 * 밤하늘(별 · 은하수 · 달 둘 · 오로라)의 순수 계산. 월드 없이 테스트한다(Grimoire.Environment.Sky.NightSky).
 * 모두 누적 일수(TotalDays)에서 나오므로 같은 게임 시각이면 모든 머신이 같은 하늘이다 — 새로 복제할 값이 없다.
 * 설명 · 그림은 docs/art/night-sky.md.
 */
struct GRIMOIRE_API FGrimNightSkyMath
{
	/** 몇 번째 밤인가. 정오에 바뀐다(자정에 달 모양 · 오로라가 튀지 않게). 새 게임의 첫 밤 = 1 */
	static int32 GetNightNumber(double TotalDays);

	/** 밤의 진행: 해넘이 0 → 해돋이 1. 낮이면 -1 */
	static float GetNightProgress(float TimeOfDay, float DayRatio);

	/** 달 모양: 0 그믐 · 0.25 상현 · 0.5 보름 · 0.75 하현. 한 밤 동안은 그대로 */
	static float GetMoonPhase(int32 NightNumber, float PhaseNights, float PhaseOffset);

	/** 달이 얼마나 찼나: 그믐 0 → 보름 1 */
	static float GetMoonFullness(float Phase);

	/**
	 * 둘째 달이 있는 쪽(단위 벡터, Z < 0 이면 아직 안 떴음). 첫째 달과 같은 곳에서 떠서 TiltDegrees 만큼 기운 길을 LagDegrees 뒤에서 따라간다.
	 * 늦는 정도는 SwingNights 밤을 주기로 ±LagSwingDegrees 씩 달라진다.
	 */
	static FVector GetSecondMoonDirection(const FVector& East, int32 NightNumber, float NightProgress,
		float TiltDegrees, float LagDegrees, float LagSwingDegrees, float SwingNights);

	/**
	 * 오늘 밤 오로라가 뜨나(Chance 0 = 안 뜸, 1 = 늘). 밤마다 0 ~ 1 값 하나를 황금비로 고르게 흩어 견주므로 오래 안 뜨는 일이 없고,
	 * 확률이 낮은 곳에 뜬 밤에는 높은 곳에도 꼭 뜬다.
	 */
	static bool IsAuroraNight(int32 NightNumber, float Chance, float Offset);

	/** 밤이 깊으며 오로라가 켜지고 꺼지는 정도(0 ~ 1): Start 에서 Fade 동안 켜져 End 에 다 꺼진다(모두 밤의 진행 0 ~ 1) */
	static float GetAuroraEnvelope(float NightProgress, float Start, float End, float Fade);

	/** 별 · 은하수가 돈 정도(바퀴, 해넘이에 OffsetTurns). 해와 같은 축 · 같은 각으로 돌아 별과 달이 함께 흐른다 */
	static float GetSkyTurn(float SunAngleDegrees, float OffsetTurns);

	/**
	 * 하늘 구름 카드의 짙기 배율: 맑은 밤이면 ClearNightOpacity, 낮과 흐린 날씨는 1(그대로).
	 * 별이 보이는 정도가 흐린 날씨의 값(CloudyStarVisibility) 이하면 흐린 것으로 본다.
	 */
	static float GetCloudOpacity(float NightBlend, float StarVisibility, float CloudyStarVisibility, float ClearNightOpacity);
};
