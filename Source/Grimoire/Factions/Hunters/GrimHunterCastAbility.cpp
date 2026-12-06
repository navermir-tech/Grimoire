#include "Factions/Hunters/GrimHunterCastAbility.h"
#include "Factions/Hunters/GrimHunter.h"
#include "Abilities/Tasks/AbilityTask_WaitDelay.h"

UGrimHunterCastAbility::UGrimHunterCastAbility()
{
	InstancingPolicy = EGameplayAbilityInstancingPolicy::InstancedPerActor;
	NetExecutionPolicy = EGameplayAbilityNetExecutionPolicy::ServerOnly;
	NetSecurityPolicy = EGameplayAbilityNetSecurityPolicy::ServerOnly;
}

void UGrimHunterCastAbility::ActivateAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo, const FGameplayAbilityActivationInfo ActivationInfo, const FGameplayEventData* TriggerEventData)
{
	AGrimHunter* Hunter = ActorInfo ? Cast<AGrimHunter>(ActorInfo->AvatarActor.Get()) : nullptr;
	if (!Hunter || !Hunter->HasAuthority() || !CommitAbility(Handle, ActorInfo, ActivationInfo))
	{
		EndAbility(Handle, ActorInfo, ActivationInfo, false, true);
		return;
	}
	const float Windup = Hunter->BeginCastServer();
	if (Windup <= KINDA_SMALL_NUMBER)
	{
		HandleRelease();
		return;
	}
	UAbilityTask_WaitDelay* Wait = UAbilityTask_WaitDelay::WaitDelay(this, Windup);
	Wait->OnFinish.AddDynamic(this, &ThisClass::HandleRelease);
	Wait->ReadyForActivation();
}

void UGrimHunterCastAbility::HandleRelease()
{
	if (AGrimHunter* Hunter = Cast<AGrimHunter>(GetAvatarActorFromActorInfo()))
	{
		Hunter->ReleaseCastServer();
	}
	EndAbility(CurrentSpecHandle, CurrentActorInfo, CurrentActivationInfo, false, false);
}

void UGrimHunterCastAbility::EndAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo, const FGameplayAbilityActivationInfo ActivationInfo, bool bReplicateEndAbility, bool bWasCancelled)
{
	if (AGrimHunter* Hunter = ActorInfo ? Cast<AGrimHunter>(ActorInfo->AvatarActor.Get()) : nullptr)
	{
		Hunter->EndCastServer();
	}
	Super::EndAbility(Handle, ActorInfo, ActivationInfo, bReplicateEndAbility, bWasCancelled);
}
