#include "Magic/GrimSpellDefinition.h"
#include "Magic/GrimMagicSettings.h"
#include "GameplayTagsManager.h"

UGrimSpellDefinition::UGrimSpellDefinition()
{
}

FPrimaryAssetId UGrimSpellDefinition::GetPrimaryAssetId() const
{
	return FPrimaryAssetId(TEXT("Spell"), GetFName());
}

FName UGrimSpellDefinition::GetSpellId() const
{
	FString Name = GetName();
	Name.RemoveFromStart(TEXT("DA_Spell_"));
	return FName(*Name);
}

FText UGrimSpellDefinition::GetDisplayName() const
{
	if (const FString* Override = UGrimMagicSettings::Get()->FindSpellDisplayName(GetSpellId()))
	{
		return FText::FromString(*Override);
	}
	return DisplayName;
}

FGameplayTag UGrimSpellDefinition::RequestTagByName(FName TagName)
{
	return UGameplayTagsManager::Get().RequestGameplayTag(TagName, false);
}
