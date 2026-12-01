#include "Creatures/GrimCreatureEffects.h"
#include "Creatures/GrimCreatureTags.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "GameplayEffectComponents/TargetTagsGameplayEffectComponent.h"

namespace GrimCreatureEffects
{
	const FName DurationName(TEXT("Creature.Sound.Duration"));
	const FName MoveScaleName(TEXT("Creature.Sound.MoveScale"));
}

namespace GrimCreatureEffectsPrivate // 유니티 빌드에서 다른 파일의 도우미와 부딪히지 않게
{
	void SetupDuration(UGameplayEffect& Effect)
	{
		Effect.DurationPolicy = EGameplayEffectDurationType::HasDuration;
		FSetByCallerFloat Duration;
		Duration.DataName = GrimCreatureEffects::DurationName;
		Effect.DurationMagnitude = FGameplayEffectModifierMagnitude(Duration);
		// 겹쳐 걸리면 따로 센다(태그 수가 늘 뿐 — 가장 늦게 끝나는 것까지 걸려 있다).
	}

	FGameplayModifierInfo MakeMoveScale(const FGameplayEffectModifierMagnitude& Magnitude)
	{
		FGameplayModifierInfo Modifier;
		Modifier.Attribute = UGrimVitalAttributeSet::GetMoveSpeedScaleAttribute();
		Modifier.ModifierOp = EGameplayModOp::MultiplyCompound;
		Modifier.ModifierMagnitude = Magnitude;
		return Modifier;
	}
}

UGrimCreatureStunEffect::UGrimCreatureStunEffect()
{
	using namespace GrimCreatureEffectsPrivate;
	SetupDuration(*this);
	// 걸음 배율 0 — 생존 컴포넌트가 바닥(0.01)으로 자른다.
	Modifiers.Add(MakeMoveScale(FGameplayEffectModifierMagnitude(FScalableFloat(0.f))));
	UTargetTagsGameplayEffectComponent* TargetTags = CreateDefaultSubobject<UTargetTagsGameplayEffectComponent>(TEXT("StunTag"));
	FInheritedTagContainer Granted;
	Granted.Added.AddTag(GrimCreatureTags::Status_Stunned);
	TargetTags->SetAndApplyTargetTagChanges(Granted);
	GEComponents.Add(TargetTags);
}

UGrimCreatureConfuseEffect::UGrimCreatureConfuseEffect()
{
	using namespace GrimCreatureEffectsPrivate;
	SetupDuration(*this);
	FSetByCallerFloat MoveScale;
	MoveScale.DataName = GrimCreatureEffects::MoveScaleName;
	Modifiers.Add(MakeMoveScale(FGameplayEffectModifierMagnitude(MoveScale)));
	UTargetTagsGameplayEffectComponent* TargetTags = CreateDefaultSubobject<UTargetTagsGameplayEffectComponent>(TEXT("ConfuseTag"));
	FInheritedTagContainer Granted;
	Granted.Added.AddTag(GrimCreatureTags::Status_Confused);
	TargetTags->SetAndApplyTargetTagChanges(Granted);
	GEComponents.Add(TargetTags);
}
