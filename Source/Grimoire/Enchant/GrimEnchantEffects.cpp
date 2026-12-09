#include "Enchant/GrimEnchantEffects.h"
#include "Enchant/GrimEnchantAttributeSet.h"
#include "Magic/GrimMagicAttributeSet.h"
#include "Magic/GrimMagicSettings.h"
#include "Survival/GrimSurvivalTags.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "AbilitySystemComponent.h"
#include "GameplayEffectComponents/TargetTagRequirementsGameplayEffectComponent.h"

const FName UGrimEnchantManaSpringEffect::MagnitudeName(TEXT("Enchant.ManaSpring"));

FName GrimEnchantEffects::MagnitudeName(FName Stat)
{
	return FName(*(TEXT("Enchant.") + Stat.ToString()));
}

const TArray<GrimEnchantEffects::FBinding>& GrimEnchantEffects::GetBindings()
{
	static const TArray<FBinding> Bindings = []()
	{
		TArray<FBinding> Out;
		for (const TPair<FName, FGameplayAttribute>& Entry : UGrimEnchantAttributeSet::GetAllStats())
		{
			Out.Add({ Entry.Key, Entry.Value, false, 1.f });
		}
		Out.Add({ GrimEnchantStats::MaxHealth, UGrimVitalAttributeSet::GetMaxHealthAttribute(), false, 1.f });
		// HP 회복은 어트리뷰트가 비율(0.1 = +10 %)이라 % 를 100 으로 나눈다.
		Out.Add({ GrimEnchantStats::HealthRegen, UGrimVitalAttributeSet::GetHealthRegenBonusAttribute(), false, 0.01f });
		Out.Add({ GrimEnchantStats::ColdResist, UGrimVitalAttributeSet::GetColdResistAttribute(), false, 1.f });
		Out.Add({ GrimEnchantStats::HeatResist, UGrimVitalAttributeSet::GetHeatResistAttribute(), false, 1.f });
		Out.Add({ GrimEnchantStats::DiseaseResist, UGrimVitalAttributeSet::GetDiseaseResistAttribute(), false, 1.f });
		Out.Add({ GrimEnchantStats::MaxMana, UGrimMagicAttributeSet::GetMaxManaAttribute(), false, 1.f });
		// 마나 소모는 출처끼리 곱한다(스펙 「쌓기 규칙」 4) — 1 + %/100.
		Out.Add({ GrimEnchantStats::ManaCost, UGrimVitalAttributeSet::GetManaCostScaleAttribute(), true, 0.01f });
		return Out;
	}();
	return Bindings;
}

UGrimEnchantEffect::UGrimEnchantEffect()
{
	DurationPolicy = EGameplayEffectDurationType::Infinite;
	for (const GrimEnchantEffects::FBinding& Binding : GrimEnchantEffects::GetBindings())
	{
		FSetByCallerFloat SetByCaller;
		SetByCaller.DataName = GrimEnchantEffects::MagnitudeName(Binding.Stat);
		FGameplayModifierInfo Modifier;
		Modifier.Attribute = Binding.Attribute;
		Modifier.ModifierOp = Binding.bMultiply ? EGameplayModOp::MultiplyCompound : EGameplayModOp::AddBase;
		Modifier.ModifierMagnitude = FGameplayEffectModifierMagnitude(SetByCaller);
		Modifiers.Add(Modifier);
	}
}

UGrimEnchantManaSpringEffect::UGrimEnchantManaSpringEffect()
{
	DurationPolicy = EGameplayEffectDurationType::Infinite;
	Period = 1.f;
	bExecutePeriodicEffectOnApplication = false;
	// 기본 마나 회복과 같이 배고프면 멈춘다(UGrimGE_ManaRegen 과 같은 조건).
	UTargetTagRequirementsGameplayEffectComponent* Requirements =
		CreateDefaultSubobject<UTargetTagRequirementsGameplayEffectComponent>(TEXT("HungerStopsSpring"));
	Requirements->OngoingTagRequirements.IgnoreTags.AddTag(GrimSurvivalTags::Status_Hungry);
	GEComponents.Add(Requirements);
	FSetByCallerFloat SetByCaller;
	SetByCaller.DataName = MagnitudeName;
	FGameplayModifierInfo Modifier;
	Modifier.Attribute = UGrimMagicAttributeSet::GetManaAttribute();
	Modifier.ModifierOp = EGameplayModOp::AddBase;
	Modifier.ModifierMagnitude = FGameplayEffectModifierMagnitude(SetByCaller);
	Modifiers.Add(Modifier);
}

void GrimEnchantEffects::EnsureAttributeSet(UAbilitySystemComponent* ASC)
{
	if (ASC && ASC->GetOwner() && ASC->GetOwner()->HasAuthority() && !ASC->GetSet<UGrimEnchantAttributeSet>())
	{
		ASC->AddAttributeSetSubobject(NewObject<UGrimEnchantAttributeSet>(ASC->GetOwner(), TEXT("GrimEnchantAttributes")));
	}
}

void GrimEnchantEffects::Refresh(UAbilitySystemComponent* ASC, const FGrimEnchantTotals& Totals, FActiveGameplayEffectHandle& InOutMain, FActiveGameplayEffectHandle& InOutManaSpring)
{
	if (!ASC)
	{
		return;
	}
	for (FActiveGameplayEffectHandle* Handle : { &InOutMain, &InOutManaSpring })
	{
		if (Handle->IsValid())
		{
			ASC->RemoveActiveGameplayEffect(*Handle);
			Handle->Invalidate();
		}
	}
	if (Totals.IsEmpty())
	{
		return;
	}
	EnsureAttributeSet(ASC);
	const FGameplayEffectSpecHandle Spec = ASC->MakeOutgoingSpec(UGrimEnchantEffect::StaticClass(), 1.f, ASC->MakeEffectContext());
	if (Spec.IsValid())
	{
		// 모든 키에 값을 넣는다(없는 SetByCaller 는 GE 가 경고한다) — 더하기는 0, 곱하기는 1 이 「그대로」.
		for (const FBinding& Binding : GetBindings())
		{
			const float Value = Totals.Get(Binding.Stat) * Binding.Scale;
			Spec.Data->SetSetByCallerMagnitude(MagnitudeName(Binding.Stat), Binding.bMultiply ? 1.f + Value : Value);
		}
		InOutMain = ASC->ApplyGameplayEffectSpecToSelf(*Spec.Data.Get());
	}
	const float SpringPercent = Totals.Get(GrimEnchantStats::ManaRegen);
	if (SpringPercent > 0.f)
	{
		const FGameplayEffectSpecHandle Spring = ASC->MakeOutgoingSpec(UGrimEnchantManaSpringEffect::StaticClass(), 1.f, ASC->MakeEffectContext());
		if (Spring.IsValid())
		{
			const float Period = Spring.Data->GetPeriod() > 0.f ? Spring.Data->GetPeriod() : 1.f;
			Spring.Data->SetSetByCallerMagnitude(UGrimEnchantManaSpringEffect::MagnitudeName, UGrimMagicSettings::Get()->ManaRegenPerSecond * SpringPercent / 100.f * Period);
			InOutManaSpring = ASC->ApplyGameplayEffectSpecToSelf(*Spring.Data.Get());
		}
	}
}
