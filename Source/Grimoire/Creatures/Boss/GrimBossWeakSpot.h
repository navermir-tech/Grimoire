#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AbilitySystemInterface.h"
#include "Core/GrimElementalTypes.h"
#include "GrimBossWeakSpot.generated.h"

class AGrimBossCreature;
class USphereComponent;

/**
 * 보스의 약한 곳(뿔) — 서버에만 있는 맞는 공(복제 안 함). 마법은 이것을 따로 맞힌다:
 * - 피해는 보스의 ASC 로 들어가고(IAbilitySystemInterface), 자극은 보스에게 「뿔에 맞음」으로 넘긴다.
 * - 배율(지친 동안 ×2)과 몸 · 뿔 겹침은 보스가 장부로 센다(FGrimBossHitLedger).
 * 충돌: 물리체(겹침 — 마법 화살 · 범위가 찾는다) + 보이기 막음(조준 줄이 뿔에 닿는다).
 */
UCLASS(NotPlaceable)
class GRIMOIRE_API AGrimBossWeakSpot : public AActor, public IAbilitySystemInterface, public IGrimElementalReceiver
{
	GENERATED_BODY()

public:
	AGrimBossWeakSpot();

	void InitWeakSpot(AGrimBossCreature* InBoss, float Radius);
	AGrimBossCreature* GetBoss() const { return Boss.Get(); }

	virtual void Tick(float DeltaSeconds) override;

	// IAbilitySystemInterface
	virtual UAbilitySystemComponent* GetAbilitySystemComponent() const override;

	// IGrimElementalReceiver
	virtual void ApplyElementalStimulus(const FGrimElementalStimulus& Stimulus, AActor* StimulusInstigator) override;
	virtual float GetElementalStateIntensity(const FGameplayTag& StateTag) const override;

protected:
	UPROPERTY(VisibleAnywhere, Category = "Boss")
	TObjectPtr<USphereComponent> Sphere;

private:
	TWeakObjectPtr<AGrimBossCreature> Boss;
};
