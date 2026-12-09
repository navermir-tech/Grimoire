#include "Enchant/GrimEnchantSettings.h"
#include "Items/GrimItemSettings.h"
#include "HAL/IConsoleManager.h"

namespace GrimEnchantSettingsLocal // 유니티 빌드 이름 충돌 방지
{
	FGrimEnchantDatabase GDatabase;
	bool GLoaded = false;

	FAutoConsoleCommand GReloadCommand(
		TEXT("Grim.Enchant.Reload"),
		TEXT("인챈트 · 단계 표(CSV)를 다시 읽는다"),
		FConsoleCommandDelegate::CreateStatic(&UGrimEnchantSettings::ReloadData));
}

const FGrimEnchantDatabase& UGrimEnchantSettings::GetDatabase()
{
	using namespace GrimEnchantSettingsLocal;
	if (GLoaded)
	{
		return GDatabase;
	}
	GLoaded = true;
	const UGrimEnchantSettings* Settings = Get();
	FString Enchants, Levels;
	if (!UGrimItemSettings::LoadContentFile(Settings->EnchantsCSV, Enchants))
	{
		UE_LOG(LogGrimEnchant, Error, TEXT("인챈트 표를 열 수 없다: %s"), *Settings->EnchantsCSV);
	}
	if (!UGrimItemSettings::LoadContentFile(Settings->LevelsCSV, Levels))
	{
		UE_LOG(LogGrimEnchant, Error, TEXT("인챈트 단계 표를 열 수 없다: %s"), *Settings->LevelsCSV);
	}
	TArray<FString> Problems;
	FGrimEnchantDatabase::BuildFromCSV(Enchants, Levels, GDatabase, Problems);
	for (const FString& Problem : Problems)
	{
		UE_LOG(LogGrimEnchant, Error, TEXT("인챈트 표: %s"), *Problem);
	}
	UE_LOG(LogGrimEnchant, Log, TEXT("인챈트 표: %d줄(켬 %d) · 단계 %d"), GDatabase.Enchants.Num(), GDatabase.CountEnabled(), GDatabase.GetLevelCount());
	return GDatabase;
}

void UGrimEnchantSettings::ReloadData()
{
	GrimEnchantSettingsLocal::GLoaded = false;
	GetDatabase();
}

FName UGrimEnchantSettings::GetElementKey(const FGameplayTag& AttackElement) const
{
	return GetElementKeyByName(AttackElement.IsValid() ? AttackElement.GetTagName() : NAME_None);
}

FName UGrimEnchantSettings::GetElementKeyByName(FName AttackElementName) const
{
	static const FName Arcane(TEXT("Arcane"));
	if (AttackElementName.IsNone())
	{
		return Arcane;
	}
	for (const FGrimEnchantElementKey& Entry : ElementKeys)
	{
		if (Entry.Tag == AttackElementName)
		{
			return Entry.Key;
		}
	}
	return Arcane;
}

FString UGrimEnchantSettings::GetMaterialFor(FName Element) const
{
	for (const FGrimEnchantMaterial& Entry : ElementMaterials)
	{
		if (Entry.Element == Element && !Entry.Item.IsEmpty())
		{
			return Entry.Item;
		}
	}
	return DefaultMaterial;
}

FString UGrimEnchantSettings::GetGroupDisplayName(FName Group) const
{
	for (const FGrimEnchantGroupName& Entry : GroupNames)
	{
		if (Entry.Group == Group)
		{
			return Entry.DisplayName;
		}
	}
	return Group.ToString();
}
