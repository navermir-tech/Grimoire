#include "Creatures/Boss/GrimBossWeakSpot.h"
#include "Creatures/Boss/GrimBossCreature.h"
#include "Components/SphereComponent.h"

AGrimBossWeakSpot::AGrimBossWeakSpot()
{
	PrimaryActorTick.bCanEverTick = true;
	// 보스가 움직인 뒤 뿔을 따라간다
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;
	bReplicates = false;

	Sphere = CreateDefaultSubobject<USphereComponent>(TEXT("Sphere"));
	Sphere->InitSphereRadius(55.f);
	Sphere->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Sphere->SetCollisionObjectType(ECC_PhysicsBody);
	Sphere->SetCollisionResponseToAllChannels(ECR_Ignore);
	// 마법 화살(WorldDynamic)과 겹친다. 보이기를 막아야 조준 줄이 뿔에 닿고, 화살이 「감지용 상자」로 여겨 지나가지 않는다.
	Sphere->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Overlap);
	Sphere->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Sphere->SetGenerateOverlapEvents(true);
	Sphere->SetCanEverAffectNavigation(false);
	Sphere->SetHiddenInGame(true);
	RootComponent = Sphere;
}

void AGrimBossWeakSpot::InitWeakSpot(AGrimBossCreature* InBoss, float Radius)
{
	Boss = InBoss;
	Sphere->SetSphereRadius(FMath::Max(5.f, Radius));
	if (InBoss)
	{
		Sphere->IgnoreActorWhenMoving(InBoss, true);
		SetActorLocation(InBoss->GetHornLocation());
	}
}

void AGrimBossWeakSpot::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	AGrimBossCreature* BossActor = Boss.Get();
	if (!BossActor || BossActor->IsDead())
	{
		Destroy();
		return;
	}
	SetActorLocation(BossActor->GetHornLocation());
}

UAbilitySystemComponent* AGrimBossWeakSpot::GetAbilitySystemComponent() const
{
	const AGrimBossCreature* BossActor = Boss.Get();
	return BossActor && !BossActor->IsDead() ? BossActor->GetAbilitySystemComponent() : nullptr;
}

void AGrimBossWeakSpot::ApplyElementalStimulus(const FGrimElementalStimulus& Stimulus, AActor* StimulusInstigator)
{
	if (AGrimBossCreature* BossActor = Boss.Get(); BossActor && HasAuthority())
	{
		BossActor->NotifyHornHit(Stimulus, StimulusInstigator);
	}
}

float AGrimBossWeakSpot::GetElementalStateIntensity(const FGameplayTag& StateTag) const
{
	const AGrimBossCreature* BossActor = Boss.Get();
	return BossActor ? BossActor->GetElementalStateIntensity(StateTag) : 0.f;
}
