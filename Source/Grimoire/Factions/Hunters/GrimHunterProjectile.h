#pragma once

#include "CoreMinimal.h"
#include "Magic/GrimSpellProjectile.h"
#include "Factions/Hunters/GrimHunterTypes.h"
#include "GrimHunterProjectile.generated.h"

/**
 * 사냥꾼이 쏘는 볼트 — 마법 투사체(AGrimSpellProjectile) 그대로 맞되 둘이 다르다(docs/systems/hunters 「시전」).
 *  - 다른 사냥꾼은 지나간다(피해 · 자극 없음).
 *  - 방어막 태그(UGrimHunterSettings::BlockingTags)가 붙은 대상에는 막힌다 — 피해 0, 자극 없음, 터짐 큐만.
 * 마법 쪽 코드는 고치지 않는다(갈래 H 는 부르기만).
 */
UCLASS()
class GRIMOIRE_API AGrimHunterProjectile : public AGrimSpellProjectile
{
	GENERATED_BODY()

public:
	AGrimHunterProjectile();

	/** 이 볼트가 HitActor 에 맞으면 어떻게 되나(서버 · 테스트) */
	static EGrimHunterHit ClassifyHitActor(const AActor* HitActor);

	/** 대상이 방어막을 폈나 */
	static bool IsShielded(const AActor* Actor);

	/** 마지막으로 막힌 · 맞은 수(테스트 · 2인 확인 덤프) */
	static int32 GetBlockedCount() { return BlockedCount; }

protected:
	virtual void HandleHit(AActor* HitActor, const FHitResult& Hit, bool bHasHitResult) override;

	static int32 BlockedCount;
};
