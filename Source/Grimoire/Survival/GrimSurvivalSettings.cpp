#include "Survival/GrimSurvivalSettings.h"

FGrimSurvivalRules UGrimSurvivalSettings::MakeRules() const
{
	FGrimSurvivalRules Rules;
	Rules.Vital = Tuning;
	Rules.Climate = Climate;
	Rules.Fatigue = Fatigue;
	Rules.Disease = Disease;
	Rules.Sleep = Sleep;
	Rules.Downed = Downed;
	Rules.Bleeding = Bleeding;
	return Rules;
}

const FGrimFatigueDrink* UGrimSurvivalSettings::FindFatigueDrink(FName ItemId) const
{
	if (ItemId.IsNone())
	{
		return nullptr;
	}
	return FatigueDrinks.FindByPredicate([ItemId](const FGrimFatigueDrink& Drink) { return Drink.ItemId == ItemId; });
}

const FGrimSicknessRemedy* UGrimSurvivalSettings::FindSicknessRemedy(FName ItemId) const
{
	if (ItemId.IsNone())
	{
		return nullptr;
	}
	return SicknessRemedies.FindByPredicate([ItemId](const FGrimSicknessRemedy& Remedy) { return Remedy.ItemId == ItemId; });
}

float UGrimSurvivalSettings::FindBleedChance(FName SpeciesId, FName AttackName) const
{
	const FGrimBleedSource* Source = BleedSources.FindByPredicate([SpeciesId, AttackName](const FGrimBleedSource& Row)
	{
		return Row.SpeciesId == SpeciesId && Row.AttackName == AttackName;
	});
	return Source ? FMath::Clamp(Source->Chance, 0.f, 1.f) : 0.f;
}