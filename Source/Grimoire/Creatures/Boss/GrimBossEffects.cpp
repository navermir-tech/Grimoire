#include "Creatures/Boss/GrimBossEffects.h"
#include "Magic/GrimMagicEffects.h"
#include "Magic/GrimMagicTags.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "GameplayEffectComponents/ImmunityGameplayEffectComponent.h"

UGrimBossSleepEffect::UGrimBossSleepEffect()
{
	DurationPolicy = EGameplayEffectDurationType::Infinite;
	UImmunityGameplayEffectComponent* Immunity = CreateDefaultSubobject<UImmunityGameplayEffectComponent>(TEXT("SleepImmunity"));
	FGameplayEffectQuery Query;
	Query.EffectDefinition = UGrimGE_SpellDamage::StaticClass();
	Immunity->ImmunityQueries.Add(Query);
	GEComponents.Add(Immunity);
}

UGrimBossHealthAdjustEffect::UGrimBossHealthAdjustEffect()
{
	DurationPolicy = EGameplayEffectDurationType::Instant;
	FSetByCallerFloat SetByCaller;
	SetByCaller.DataTag = GrimMagicTags::SetByCaller_Damage;
	FGameplayModifierInfo Info;
	Info.Attribute = UGrimVitalAttributeSet::GetHealthAttribute();
	Info.ModifierOp = EGameplayModOp::AddBase;
	Info.ModifierMagnitude = FGameplayEffectModifierMagnitude(SetByCaller);
	Modifiers.Add(Info);
}
