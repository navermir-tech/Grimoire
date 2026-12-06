#include "Magic/GrimMagicEffects.h"
#include "Magic/GrimMagicAttributeSet.h"
#include "Magic/GrimMagicTags.h"
#include "Magic/GrimDamageExecution.h"
#include "Survival/GrimSurvivalTags.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "Creatures/GrimCreatureTags.h"
#include "GameplayEffectComponents/TargetTagRequirementsGameplayEffectComponent.h"
#include "GameplayEffectComponents/TargetTagsGameplayEffectComponent.h"

namespace
{
	FGameplayEffectModifierMagnitude MakeSetByCaller(const FGameplayTag& Tag)
	{
		FSetByCallerFloat SetByCaller;
		SetByCaller.DataTag = Tag;
		return FGameplayEffectModifierMagnitude(SetByCaller);
	}

	/** 대상 하나에 하나만 — 다시 걸면 시간만 처음부터(저주 · 감전). 돌려준 태그 컴포넌트는 부르는 쪽(GE 생성자)이 GEComponents 에 넣는다 */
	UTargetTagsGameplayEffectComponent* MakeRefreshingStatus(UGameplayEffect* Effect, const FGameplayTagContainer& GrantedTags, const FName ComponentName)
	{
		Effect->DurationPolicy = EGameplayEffectDurationType::HasDuration;
		Effect->DurationMagnitude = MakeSetByCaller(GrimMagicTags::SetByCaller_Duration);
		// 5.8 은 StackingType 을 감추는 중인데 바꾸는 함수(SetStackingType)는 에디터 전용이라 게임 빌드에서 못 쓴다 — 직접 넣는다
		PRAGMA_DISABLE_DEPRECATION_WARNINGS
		Effect->StackingType = EGameplayEffectStackingType::AggregateByTarget;
		PRAGMA_ENABLE_DEPRECATION_WARNINGS
		Effect->StackLimitCount = 1;
		Effect->StackDurationRefreshPolicy = EGameplayEffectStackingDurationPolicy::RefreshOnSuccessfulApplication;
		Effect->StackPeriodResetPolicy = EGameplayEffectStackingPeriodPolicy::NeverReset;
		Effect->StackExpirationPolicy = EGameplayEffectStackingExpirationPolicy::ClearEntireStack;

		UTargetTagsGameplayEffectComponent* Tags = Effect->CreateDefaultSubobject<UTargetTagsGameplayEffectComponent>(ComponentName);
		FInheritedTagContainer Granted;
		Granted.Added.AppendTags(GrantedTags);
		Tags->SetAndApplyTargetTagChanges(Granted);
		return Tags;
	}

	FGameplayModifierInfo MakeAddModifier(const FGameplayAttribute& Attribute, const FGameplayTag& SetByCallerTag)
	{
		FGameplayModifierInfo Info;
		Info.Attribute = Attribute;
		Info.ModifierOp = EGameplayModOp::AddBase;
		Info.ModifierMagnitude = MakeSetByCaller(SetByCallerTag);
		return Info;
	}
}

UGrimGE_SpellCost::UGrimGE_SpellCost()
{
	DurationPolicy = EGameplayEffectDurationType::Instant;
	Modifiers.Add(MakeAddModifier(UGrimMagicAttributeSet::GetManaAttribute(), GrimMagicTags::SetByCaller_ManaCost));
}

UGrimGE_SpellCooldown::UGrimGE_SpellCooldown()
{
	DurationPolicy = EGameplayEffectDurationType::HasDuration;
	DurationMagnitude = MakeSetByCaller(GrimMagicTags::SetByCaller_Cooldown);
}

UGrimGE_SpellDamage::UGrimGE_SpellDamage()
{
	DurationPolicy = EGameplayEffectDurationType::Instant;

	FGameplayEffectExecutionDefinition Execution;
	Execution.CalculationClass = UGrimDamageExecution::StaticClass();
	Executions.Add(Execution);
}

UGrimGE_ManaRegen::UGrimGE_ManaRegen()
{
	DurationPolicy = EGameplayEffectDurationType::Infinite;
	// 주기는 구조(1초 단위 회복)라 여기 둔다. 회복량은 설정의 ManaRegenPerSecond.
	Period = 1.f;
	bExecutePeriodicEffectOnApplication = false;
	Modifiers.Add(MakeAddModifier(UGrimMagicAttributeSet::GetManaAttribute(), GrimMagicTags::SetByCaller_ManaRegen));

	// 배고프면 마나 회복이 멈춘다(스펙 생존 표). 태그가 사라지면 다시 돈다.
	UTargetTagRequirementsGameplayEffectComponent* Requirements =
		CreateDefaultSubobject<UTargetTagRequirementsGameplayEffectComponent>(TEXT("HungerStopsRegen"));
	Requirements->OngoingTagRequirements.IgnoreTags.AddTag(GrimSurvivalTags::Status_Hungry);
	GEComponents.Add(Requirements);
}

UGrimGE_Curse::UGrimGE_Curse()
{
	GEComponents.Add(MakeRefreshingStatus(this, FGameplayTagContainer(GrimMagicTags::Status_Cursed), TEXT("CursedTag")));
	// 걸린 동안 대상 몸의 표지(처리기 UGrimCueNotify_Curse — MagicFX). 처리기가 없어도 게임은 돈다.
	FGameplayEffectCue Cue;
	Cue.GameplayCueTags.AddTag(GrimMagicTags::GameplayCue_Magic_Curse);
	GameplayCues.Add(Cue);
}

UGrimGE_Shock::UGrimGE_Shock()
{
	// Status.Stunned = 시전 · 주먹질 막음(CastBlockingTags), 걸음 배율 0(생존 컴포넌트 — 바닥 0.01): 맨드레이크 비명의 기절과 같은 길.
	// 생물 · 사냥꾼은 생존 컴포넌트가 없어 걸음 배율을 안 읽는다 — 그쪽 몸은 UGrimSpellAbility 가 이동을 잠깐 멈춘다(서버).
	FGameplayTagContainer Granted(GrimMagicTags::Status_Shocked);
	Granted.AddTag(GrimCreatureTags::Status_Stunned);
	GEComponents.Add(MakeRefreshingStatus(this, Granted, TEXT("ShockedTag")));

	FGameplayModifierInfo MoveScale;
	MoveScale.Attribute = UGrimVitalAttributeSet::GetMoveSpeedScaleAttribute();
	MoveScale.ModifierOp = EGameplayModOp::MultiplyCompound;
	MoveScale.ModifierMagnitude = FGameplayEffectModifierMagnitude(FScalableFloat(0.f));
	Modifiers.Add(MoveScale);
}
