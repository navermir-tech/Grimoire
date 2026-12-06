#include "Core/Playtest/GrimPlaytestSettings.h"

const FGrimBotTier* UGrimPlaytestSettings::FindTier(FName Name) const
{
	return Tiers.FindByPredicate([Name](const FGrimBotTier& Tier) { return Tier.Name == Name; });
}

const FGrimBotScenario* UGrimPlaytestSettings::FindScenario(FName Name) const
{
	return Scenarios.FindByPredicate([Name](const FGrimBotScenario& Scenario) { return Scenario.Name == Name; });
}
