#include "Enchant/GrimEnchantAttributeSet.h"
#include "Enchant/GrimEnchantTypes.h"

const TArray<TPair<FName, FGameplayAttribute>>& UGrimEnchantAttributeSet::GetAllStats()
{
	static const TArray<TPair<FName, FGameplayAttribute>> Stats = []()
	{
		TArray<TPair<FName, FGameplayAttribute>> Out;
		Out.Emplace(GrimEnchantStats::PowerKey(TEXT("Water")), GetWaterPowerAttribute());
		Out.Emplace(GrimEnchantStats::PowerKey(TEXT("Ice")), GetIcePowerAttribute());
		Out.Emplace(GrimEnchantStats::PowerKey(TEXT("Fire")), GetFirePowerAttribute());
		Out.Emplace(GrimEnchantStats::PowerKey(TEXT("Wind")), GetWindPowerAttribute());
		Out.Emplace(GrimEnchantStats::PowerKey(TEXT("Earth")), GetEarthPowerAttribute());
		Out.Emplace(GrimEnchantStats::PowerKey(TEXT("Plant")), GetPlantPowerAttribute());
		Out.Emplace(GrimEnchantStats::PowerKey(TEXT("Holy")), GetHolyPowerAttribute());
		Out.Emplace(GrimEnchantStats::PowerKey(TEXT("Light")), GetLightPowerAttribute());
		Out.Emplace(GrimEnchantStats::PowerKey(TEXT("Hex")), GetHexPowerAttribute());
		Out.Emplace(GrimEnchantStats::PowerKey(TEXT("Shadow")), GetShadowPowerAttribute());
		Out.Emplace(GrimEnchantStats::PowerKey(TEXT("Arcane")), GetArcanePowerAttribute());
		Out.Emplace(GrimEnchantStats::SpellPower, GetSpellPowerAttribute());
		Out.Emplace(GrimEnchantStats::TakenKey(TEXT("Water")), GetWaterTakenAttribute());
		Out.Emplace(GrimEnchantStats::TakenKey(TEXT("Ice")), GetIceTakenAttribute());
		Out.Emplace(GrimEnchantStats::TakenKey(TEXT("Fire")), GetFireTakenAttribute());
		Out.Emplace(GrimEnchantStats::TakenKey(TEXT("Wind")), GetWindTakenAttribute());
		Out.Emplace(GrimEnchantStats::TakenKey(TEXT("Earth")), GetEarthTakenAttribute());
		Out.Emplace(GrimEnchantStats::TakenKey(TEXT("Plant")), GetPlantTakenAttribute());
		Out.Emplace(GrimEnchantStats::TakenKey(TEXT("Holy")), GetHolyTakenAttribute());
		Out.Emplace(GrimEnchantStats::TakenKey(TEXT("Light")), GetLightTakenAttribute());
		Out.Emplace(GrimEnchantStats::TakenKey(TEXT("Hex")), GetHexTakenAttribute());
		Out.Emplace(GrimEnchantStats::TakenKey(TEXT("Shadow")), GetShadowTakenAttribute());
		Out.Emplace(GrimEnchantStats::DamageTaken, GetAllTakenAttribute());
		return Out;
	}();
	return Stats;
}

FGameplayAttribute UGrimEnchantAttributeSet::FindStatAttribute(FName Stat)
{
	for (const TPair<FName, FGameplayAttribute>& Entry : GetAllStats())
	{
		if (Entry.Key == Stat)
		{
			return Entry.Value;
		}
	}
	return FGameplayAttribute();
}

FGameplayAttribute UGrimEnchantAttributeSet::GetPowerAttributeFor(FName ElementKey)
{
	return FindStatAttribute(GrimEnchantStats::PowerKey(ElementKey));
}

FGameplayAttribute UGrimEnchantAttributeSet::GetTakenAttributeFor(FName ElementKey)
{
	return FindStatAttribute(GrimEnchantStats::TakenKey(ElementKey));
}
