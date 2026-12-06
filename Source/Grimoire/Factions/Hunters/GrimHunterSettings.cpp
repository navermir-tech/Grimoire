#include "Factions/Hunters/GrimHunterSettings.h"
#include "Items/GrimItemSettings.h"
#include "Magic/GrimSpellDefinition.h"

namespace GrimHunterSettingsLocal
{
	FGrimHunterCatalog& Catalog()
	{
		static FGrimHunterCatalog Instance;
		return Instance;
	}

	bool& Loaded()
	{
		static bool bLoaded = false;
		return bLoaded;
	}

	TSet<FString>& ReportedSpells()
	{
		static TSet<FString> Reported;
		return Reported;
	}
}

const FGrimHunterCatalog& UGrimHunterSettings::GetCatalog()
{
	if (!GrimHunterSettingsLocal::Loaded())
	{
		ReloadCatalog();
	}
	return GrimHunterSettingsLocal::Catalog();
}

void UGrimHunterSettings::ReloadCatalog()
{
	using namespace GrimHunterSettingsLocal;
	Loaded() = true;
	FGrimHunterCatalog Fresh;
	TArray<FString> Problems;
	const UGrimHunterSettings* Settings = Get();
	FString Text;
	if (UGrimItemSettings::LoadContentFile(Settings->HuntersCSV, Text))
	{
		GrimHunterMath::ParseHuntersCSV(Text, Fresh.Hunters, Problems);
	}
	else
	{
		Problems.Add(FString::Printf(TEXT("%s 을(를) 못 읽었다"), *Settings->HuntersCSV));
	}
	if (UGrimItemSettings::LoadContentFile(Settings->HunterLootCSV, Text))
	{
		GrimHunterMath::ParseLootCSV(Text, Fresh.Loot, Problems);
	}
	else
	{
		Problems.Add(FString::Printf(TEXT("%s 을(를) 못 읽었다"), *Settings->HunterLootCSV));
	}
	for (const TPair<FName, FGrimHunterDef>& Pair : Fresh.Hunters)
	{
		if (!Pair.Value.Loot.IsNone() && !Fresh.Loot.Contains(Pair.Value.Loot))
		{
			Problems.Add(FString::Printf(TEXT("%s: 전리품 줄 %s 가 HunterLoot.csv 에 없다"), *Pair.Key.ToString(), *Pair.Value.Loot.ToString()));
		}
	}
	for (const FString& Problem : Problems)
	{
		UE_LOG(LogGrimHunters, Warning, TEXT("사냥꾼 표: %s"), *Problem);
	}
	UE_LOG(LogGrimHunters, Log, TEXT("사냥꾼 표: 종류 %d · 전리품 %d 줄"), Fresh.Hunters.Num(), Fresh.Loot.Num());
	Catalog() = MoveTemp(Fresh);
	ReportedSpells().Reset();
}

const UGrimSpellDefinition* UGrimHunterSettings::ResolveSpell(const FString& NameOrPath) const
{
	if (NameOrPath.IsEmpty())
	{
		return nullptr;
	}
	const FString AssetName = SpellAssetPrefix + NameOrPath;
	const FString Path = NameOrPath.StartsWith(TEXT("/")) ? NameOrPath : FString::Printf(TEXT("%s/%s.%s"), *SpellFolder, *AssetName, *AssetName);
	const UGrimSpellDefinition* Definition = Cast<UGrimSpellDefinition>(FSoftObjectPath(Path).TryLoad());
	if (!Definition && !GrimHunterSettingsLocal::ReportedSpells().Contains(Path))
	{
		GrimHunterSettingsLocal::ReportedSpells().Add(Path);
		UE_LOG(LogGrimHunters, Warning, TEXT("사냥꾼 마법 정의를 못 찾음: %s (Scripts/Factions/make_hunter_spells.py 로 만든다)"), *Path);
	}
	return Definition;
}
