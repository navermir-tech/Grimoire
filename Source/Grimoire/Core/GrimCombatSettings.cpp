#include "Core/GrimCombatSettings.h"

bool FGrimCombatMath::IsCombatOver(float SecondsSinceCombat, float QuietSeconds, float NearestThreatDistance, float ClearRadius)
{
	const bool bQuiet = SecondsSinceCombat < 0.f || SecondsSinceCombat >= QuietSeconds;
	const bool bClear = NearestThreatDistance < 0.f || NearestThreatDistance > ClearRadius;
	return bQuiet && bClear;
}

float FGrimCombatMath::ResolveTuning(float Override, float Default)
{
	return Override > 0.f ? Override : Default;
}

bool FGrimCombatMath::StepCombatState(bool bInCombat, bool bOverNow, bool& bPendingEnd)
{
	if (!bInCombat)
	{
		bPendingEnd = false;
		return false;
	}
	if (!bOverNow)
	{
		bPendingEnd = false;
		return true;
	}
	if (bPendingEnd)
	{
		bPendingEnd = false;
		return false;
	}
	bPendingEnd = true;
	return true;
}

float FGrimCombatMath::GetRecoveryScale(bool bInCombat, float SecondsSinceEnded, float WindowSeconds, float Scale)
{
	if (bInCombat)
	{
		return 1.f;
	}
	const float Bonus = FMath::Max(1.f, Scale);
	if (WindowSeconds <= 0.f)
	{
		return Bonus;
	}
	return SecondsSinceEnded >= 0.f && SecondsSinceEnded < WindowSeconds ? Bonus : 1.f;
}
