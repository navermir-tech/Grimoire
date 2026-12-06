#include "Factions/Hunters/GrimHunterProjectile.h"
#include "Factions/Hunters/GrimHunter.h"
#include "Factions/Hunters/GrimHunterSettings.h"
#include "Core/GrimSpellFXTypes.h"
#include "Magic/GrimSpellAbility.h"
#include "Magic/GrimSpellDefinition.h"
#include "AbilitySystemComponent.h"

int32 AGrimHunterProjectile::BlockedCount = 0;

AGrimHunterProjectile::AGrimHunterProjectile()
{
}

bool AGrimHunterProjectile::IsShielded(const AActor* Actor)
{
	if (!Actor)
	{
		return false;
	}
	const UAbilitySystemComponent* ASC = UGrimSpellAbility::FindTargetASC(const_cast<AActor*>(Actor));
	if (!ASC)
	{
		return false;
	}
	// ini 가 비었으면 기본 방어막 태그
	const FGameplayTagContainer& Tags = UGrimHunterSettings::Get()->BlockingTags;
	return Tags.IsEmpty() ? ASC->HasMatchingGameplayTag(GrimHunterTags::State_Shielded) : ASC->HasAnyMatchingGameplayTags(Tags);
}

EGrimHunterHit AGrimHunterProjectile::ClassifyHitActor(const AActor* HitActor)
{
	// 같은 자리에서 함께 쏜 사냥꾼 볼트끼리도 지나간다(12-06 화면 확인: 대장이 부른 추적자 둘의 볼트가 서로 맞아 하나가 사라짐)
	const bool bFriendly = Cast<AGrimHunter>(HitActor) != nullptr || Cast<AGrimHunterProjectile>(HitActor) != nullptr;
	return GrimHunterMath::ClassifyHit(bFriendly, IsShielded(HitActor));
}

void AGrimHunterProjectile::HandleHit(AActor* HitActor, const FHitResult& Hit, bool bHasHitResult)
{
	if (!HasAuthority() || IsFake() || IsActorBeingDestroyed() || !GetDefinition())
	{
		return;
	}
	switch (ClassifyHitActor(HitActor))
	{
	case EGrimHunterHit::PassThrough:
		// 사냥꾼끼리는 안 맞는다 — 그대로 지나간다.
		return;

	case EGrimHunterHit::Blocked:
	{
		++BlockedCount;
		const FVector Location = bHasHitResult && !Hit.ImpactPoint.IsNearlyZero() ? FVector(Hit.ImpactPoint) : GetActorLocation();
		const FVector Normal = bHasHitResult && !Hit.ImpactNormal.IsNearlyZero() ? FVector(Hit.ImpactNormal) : -GetActorForwardVector();
		UGrimSpellAbility::ExecuteSpellCue(SourceASC.Get(), GrimCueTags::Spell_Impact, GetDefinition(), GetInstigator(), Location, Normal);
		UE_LOG(LogGrimHunters, Display, TEXT("[Server] 사냥꾼 볼트 %s 막음 — %s(방어막)"), *GetNameSafe(GetDefinition()), *GetNameSafe(HitActor));
		Destroy();
		return;
	}

	default:
		if (HitActor)
		{
			UE_LOG(LogGrimHunters, Display, TEXT("[Server] 사냥꾼 볼트 %s 맞음 %s"), *GetNameSafe(GetDefinition()), *GetNameSafe(HitActor));
		}
		Super::HandleHit(HitActor, Hit, bHasHitResult);
		return;
	}
}
