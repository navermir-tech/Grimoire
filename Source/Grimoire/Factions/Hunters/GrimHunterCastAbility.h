#pragma once

#include "CoreMinimal.h"
#include "Abilities/GameplayAbility.h"
#include "GrimHunterCastAbility.generated.h"

/**
 * 사냥꾼 시전 — 완드 빛(Hunters.csv 의 CastWindup, 0.8초 제안) → 발사. 서버에서만 돈다(보고 피할 틈).
 * 플레이어 마법 어빌리티는 마법서를 읽어 쓰므로 사냥꾼에게 맞지 않아 따로 둔다. 대상 · 마법은 AGrimHunter 가 정해 둔다.
 */
UCLASS()
class GRIMOIRE_API UGrimHunterCastAbility : public UGameplayAbility
{
	GENERATED_BODY()

public:
	UGrimHunterCastAbility();

	virtual void ActivateAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo, const FGameplayAbilityActivationInfo ActivationInfo, const FGameplayEventData* TriggerEventData) override;
	virtual void EndAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo, const FGameplayAbilityActivationInfo ActivationInfo, bool bReplicateEndAbility, bool bWasCancelled) override;

protected:
	UFUNCTION()
	void HandleRelease();
};
