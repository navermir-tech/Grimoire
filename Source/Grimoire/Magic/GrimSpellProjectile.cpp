#include "Magic/GrimSpellProjectile.h"
#include "MagicFX/GrimMagicFXSettings.h"
#include "Magic/GrimSpellAbility.h"
#include "Magic/GrimSpellDefinition.h"
#include "Magic/GrimSpellDelivery.h"
#include "Magic/GrimMagicSettings.h"
#include "Magic/GrimSpellbookComponent.h"
#include "Magic/GrimWand.h"
#include "Core/GrimPlayerState.h"
#include "Core/GrimSpellFXTypes.h"
#include "MagicFX/GrimMagicFXStatics.h"
#include "AbilitySystemComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/ProjectileMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "Particles/ParticleSystem.h"
#include "Particles/ParticleSystemComponent.h"
#include "UObject/ConstructorHelpers.h"

AGrimSpellProjectile::AGrimSpellProjectile()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	bReplicates = true;
	SetReplicatingMovement(true);

	Collision = CreateDefaultSubobject<USphereComponent>(TEXT("Collision"));
	Collision->InitSphereRadius(10.f);
	Collision->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Collision->SetCollisionObjectType(ECC_WorldDynamic);
	Collision->SetCollisionResponseToAllChannels(ECR_Ignore);
	// 지형 · 사물에는 막히고(맞음), 폰 · 물리체는 겹치며 맞는다.
	Collision->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
	Collision->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
	Collision->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	Collision->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Overlap);
	Collision->SetGenerateOverlapEvents(true);
	RootComponent = Collision;

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Collision);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetGenerateOverlapEvents(false);
	Mesh->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (Sphere.Succeeded())
	{
		Mesh->SetStaticMesh(Sphere.Object);
	}

	Movement = CreateDefaultSubobject<UProjectileMovementComponent>(TEXT("Movement"));
	Movement->UpdatedComponent = Collision;
	Movement->ProjectileGravityScale = 0.f;
	Movement->bRotationFollowsVelocity = true;
	Movement->bShouldBounce = false;
}

void AGrimSpellProjectile::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME_CONDITION(AGrimSpellProjectile, Definition, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(AGrimSpellProjectile, HomingTarget, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(AGrimSpellProjectile, LaunchAdvanceSeconds, COND_InitialOnly);
}

const UGrimSpellVisualSet* AGrimSpellProjectile::GetVisualSet() const
{
	if (CachedVisualSetFor != Definition)
	{
		CachedVisualSetFor = Definition;
		CachedVisualSet = nullptr;
		if (Definition)
		{
			CachedVisualSet = Definition->VisualSet ? Definition->VisualSet.Get()
				: UGrimMagicFXStatics::FindDefaultVisualSet(Definition->Element, true, false);
		}
	}
	return CachedVisualSet;
}

void AGrimSpellProjectile::InitSpell(const UGrimSpellDefinition* InDefinition, UAbilitySystemComponent* InSourceASC, const FGameplayEffectSpecHandle& InDamageSpec, AActor* InHomingTarget)
{
	Definition = InDefinition;
	SourceASC = InSourceASC;
	DamageSpec = InDamageSpec;
	HomingTarget = InHomingTarget;
	ApplyDefinitionVisuals();
}

void AGrimSpellProjectile::InitFake(const UGrimSpellDefinition* InDefinition, AActor* InHomingTarget)
{
	bFake = true;
	SetReplicates(false);
	SetReplicatingMovement(false);

	// 판정 없음: 겹침 이벤트를 끄고 폰 · 물리체는 지나간다. 지형 · 사물에서는 멈춰 사라진다(터짐은 서버 Impact 큐가 그린다).
	Collision->SetGenerateOverlapEvents(false);
	Collision->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	Collision->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Ignore);

	Definition = InDefinition;
	HomingTarget = InHomingTarget;
	ApplyDefinitionVisuals();
}

void AGrimSpellProjectile::BeginPlay()
{
	Super::BeginPlay();
	LaunchOrigin = GetActorLocation();

	if (APawn* InstigatorPawn = GetInstigator())
	{
		Collision->IgnoreActorWhenMoving(InstigatorPawn, true);
	}

	if (Definition && Definition->BoltSpeed > 0.f && Definition->Range > 0.f && (HasAuthority() || bFake))
	{
		// Lob(포물선)은 호가 길고 조준점 아래로도 떨어진다 — 땅 · 벽에 막혀 끝나는 것이 보통이라 수명은 넉넉히(안전장치)
		const float LifeScale = Definition->Delivery == EGrimSpellDelivery::Lob ? UGrimMagicSettings::Get()->LobLifeSpanScale : 1.f;
		SetLifeSpan(Definition->Range / Definition->BoltSpeed * LifeScale);
	}

	if (HasAuthority() && !bFake)
	{
		Collision->OnComponentBeginOverlap.AddDynamic(this, &ThisClass::OnSphereOverlap);
	}
	Movement->OnProjectileStop.AddDynamic(this, &ThisClass::OnProjectileStop);

	if (IsHiddenForLocalCaster())
	{
		SetActorHiddenInGame(true);
	}
	else
	{
		StartTrail();
		// 서버(호스트)의 보이는 사본은 CatchUp 에서 당긴 뒤 긋는다 — 여기서는 복제받은 사본만(당긴 시간이 함께 온다).
		if (!HasAuthority())
		{
			SpawnLaunchStreak();
		}
	}

	SetActorTickEnabled(HomingTarget.IsValid() && Definition && Definition->HomingStrength > 0.f);
	// 유도는 이동보다 먼저 속도를 바꾼다.
	Movement->AddTickPrerequisiteActor(this);
}

void AGrimSpellProjectile::Destroyed()
{
	// 시전자 클라이언트: 진짜가 끝나면(맞음 · 수명) 같은 마법의 가장 오래된 가짜도 끝낸다 — 그 자리는 Impact 큐가 맡는다.
	if (!HasAuthority() && !bFake && GetWorld() && IsHiddenForLocalCaster())
	{
		AGrimSpellProjectile* Oldest = nullptr;
		for (TActorIterator<AGrimSpellProjectile> It(GetWorld()); It; ++It)
		{
			if (It->bFake && It->Definition == Definition && It->GetInstigator() == GetInstigator() && !It->IsActorBeingDestroyed())
			{
				if (!Oldest || It->CreationTime < Oldest->CreationTime)
				{
					Oldest = *It;
				}
			}
		}
		if (Oldest)
		{
			Oldest->Destroy();
		}
	}
	Super::Destroyed();
}

bool AGrimSpellProjectile::IsHiddenForLocalCaster() const
{
	if (bFake || HasAuthority())
	{
		return false;
	}
	const APawn* InstigatorPawn = GetInstigator();
	return InstigatorPawn && InstigatorPawn->IsLocallyControlled();
}

void AGrimSpellProjectile::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	AActor* Target = HomingTarget.Get();
	if (!Target || !Definition || Definition->HomingStrength <= 0.f)
	{
		SetActorTickEnabled(false);
		return;
	}
	Movement->Velocity = GrimSpellDelivery::SteerTowards(Movement->Velocity, GetActorLocation(), UGrimSpellAbility::GetTargetPointOf(Target),
		Definition->HomingStrength, UGrimMagicSettings::Get()->HomingMaxAngle, DeltaSeconds);
}

void AGrimSpellProjectile::CatchUp(float Seconds)
{
	if (Seconds <= 0.f || IsActorBeingDestroyed())
	{
		return;
	}
	LaunchAdvanceSeconds = Seconds;
	// 유도 한 번 + 그만큼 이동(스윕 · 겹침 판정 포함). UT 의 CatchupTick 과 같은 방식.
	if (AActor* Target = HomingTarget.Get(); Target && Definition && Definition->HomingStrength > 0.f)
	{
		Movement->Velocity = GrimSpellDelivery::SteerTowards(Movement->Velocity, GetActorLocation(), UGrimSpellAbility::GetTargetPointOf(Target),
			Definition->HomingStrength, UGrimMagicSettings::Get()->HomingMaxAngle, Seconds);
	}
	Movement->TickComponent(Seconds, LEVELTICK_All, nullptr);

	// 호스트 화면: 원격 시전자의 볼트가 완드 앞에서 나타난다 — 그 틈을 긋는다(Q110). 당기는 중에 맞아 사라져도 맞은 곳까지.
	if (!IsHiddenForLocalCaster())
	{
		SpawnLaunchStreak();
	}
}

void AGrimSpellProjectile::OnRep_Definition()
{
	ApplyDefinitionVisuals();
}

void AGrimSpellProjectile::ApplyDefinitionVisuals()
{
	if (!Definition)
	{
		return;
	}

	if (Definition->Radius > 0.f)
	{
		Collision->SetSphereRadius(Definition->Radius);
		// 기본 구 메시는 지름 100.
		Mesh->SetRelativeScale3D(FVector(Definition->Radius / 50.f));
	}
	const UGrimSpellVisualSet* VisualSet = GetVisualSet();
	Mesh->SetVisibility(!(VisualSet && VisualSet->bHideProjectileMesh));

	if (Definition->Delivery == EGrimSpellDelivery::Lob)
	{
		Movement->ProjectileGravityScale = 1.f;
	}

	if (Definition->BoltSpeed > 0.f)
	{
		Movement->InitialSpeed = Definition->BoltSpeed;
		// Lob 은 떨어지며 빨라진다 — 속력 상한을 두지 않는다(0 = 없음)
		Movement->MaxSpeed = Definition->Delivery == EGrimSpellDelivery::Lob ? 0.f : Definition->BoltSpeed;
		// 이미 시작한 클라이언트 사본도 앞으로 날게 한다 — 위치는 복제가 바로잡는다.
		if (Movement->HasBegunPlay() || (!HasAuthority() && !bFake))
		{
			Movement->Velocity = GetActorForwardVector() * Definition->BoltSpeed;
		}
	}

	if (UMaterialInstanceDynamic* MID = Mesh->CreateDynamicMaterialInstance(0))
	{
		const FLinearColor Color = VisualSet ? VisualSet->ElementColor : Definition->Color;
		MID->SetVectorParameterValue(TEXT("Color"), Color);
	}
}

UFXSystemComponent* AGrimSpellProjectile::SpawnAttachedFX(UFXSystemAsset* Asset, const FLinearColor& Color)
{
	if (UNiagaraSystem* Niagara = Cast<UNiagaraSystem>(Asset))
	{
		UNiagaraComponent* Component = UNiagaraFunctionLibrary::SpawnSystemAttached(Niagara, Collision, NAME_None, FVector::ZeroVector, FRotator::ZeroRotator, EAttachLocation::SnapToTarget, true);
		if (Component)
		{
			UGrimSpellVisualSet::TintNiagara(Component, Color);
			// 서클 사다리(Q298): 몸통도 서클 배율로 — 속성 볼트 Niagara 가 Engine.Owner.Scale 로 크기를 곱한다
			Component->SetRelativeScale3D(FVector(UGrimMagicFXSettings::GetCircleVisualScale(Definition)));
		}
		return Component;
	}
	if (UParticleSystem* Cascade = Cast<UParticleSystem>(Asset))
	{
		UParticleSystemComponent* Component = UGameplayStatics::SpawnEmitterAttached(Cascade, Collision, NAME_None, FVector::ZeroVector, FRotator::ZeroRotator, EAttachLocation::SnapToTarget, true);
		if (Component)
		{
			Component->SetColorParameter(TEXT("Color"), Color);
		}
		return Component;
	}
	return nullptr;
}

void AGrimSpellProjectile::StartTrail()
{
	const UGrimSpellVisualSet* VisualSet = GetVisualSet();
	if (TrailComponent || !VisualSet || GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	TrailComponent = SpawnAttachedFX(VisualSet->Trail, VisualSet->ElementColor);
	if (VisualSet->TrailAccent)
	{
		TrailAccentComponent = SpawnAttachedFX(VisualSet->TrailAccent, VisualSet->ElementColor);
	}
}

void AGrimSpellProjectile::SpawnLaunchStreak()
{
	const UGrimSpellVisualSet* VisualSet = GetVisualSet();
	UNiagaraSystem* Streak = VisualSet ? Cast<UNiagaraSystem>(VisualSet->LaunchStreak) : nullptr;
	UWorld* World = GetWorld();
	// Q110: 원격 지연으로 앞당긴 볼트만. 혼자 · 호스트(당김 0)는 볼트가 완드 끝에서 날아가므로 긋지 않는다.
	if (!Streak || !World || GetNetMode() == NM_DedicatedServer || Definition->BoltSpeed <= 0.f || LaunchAdvanceSeconds <= 0.f)
	{
		return;
	}

	// 시작 = 시전자 완드 끝(없으면 스폰 자리). 볼트는 지연을 당긴 만큼 앞에서 나타난다 — 그 틈(Gap)을 잇는다.
	const FVector BoltLocation = GetActorLocation();
	const FVector Forward = GetActorForwardVector();
	FVector Start = LaunchOrigin;
	const APawn* InstigatorPawn = GetInstigator();
	if (const AGrimPlayerState* PlayerState = InstigatorPawn ? InstigatorPawn->GetPlayerState<AGrimPlayerState>() : nullptr)
	{
		const UGrimSpellbookComponent* Spellbook = PlayerState->GetSpellbook();
		if (const AGrimWand* Wand = Spellbook ? Spellbook->GetWand() : nullptr)
		{
			Start = Wand->GetMuzzleTransform().GetLocation();
		}
	}
	const float Gap = FVector::Dist(Start, BoltLocation);
	const FVector Aim = BoltLocation;
	const FVector Direction = (Aim - Start).GetSafeNormal(UE_SMALL_NUMBER, Forward);

	// 그 사이에 맞을 것(지형 · 사물 · 폰)이 있으면 거기까지만 — 가까운 표적에서 빛줄기가 표적을 뚫고 지나가지 않게.
	float HitDistance = 0.f;
	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(ECC_WorldStatic);
	Objects.AddObjectTypesToQuery(ECC_WorldDynamic);
	Objects.AddObjectTypesToQuery(ECC_Pawn);
	Objects.AddObjectTypesToQuery(ECC_PhysicsBody);
	FCollisionQueryParams Query(SCENE_QUERY_STAT(GrimLaunchStreak), false, this);
	Query.AddIgnoredActor(InstigatorPawn);
	TArray<FHitResult> Hits;
	World->LineTraceMultiByObjectType(Hits, Start, Start + Direction * (FVector::Dist(Start, Aim) + 1.f), Objects, Query);
	for (const FHitResult& Hit : Hits)
	{
		if (!IsSensorComponent(Hit.GetComponent()) && Hit.GetActor() != GetOwner())
		{
			HitDistance = FMath::Max(Hit.Distance, 1.f);
			break;
		}
	}

	const float Length = GrimSpellDelivery::CalcLaunchStreakLength(LaunchAdvanceSeconds, Gap, HitDistance);
	if (Length <= 1.f)
	{
		return;
	}

	FFXSystemSpawnParameters Spawn;
	Spawn.WorldContextObject = this;
	Spawn.SystemTemplate = Streak;
	Spawn.Location = Start;
	Spawn.Rotation = FRotationMatrix::MakeFromZ(Direction).Rotator();
	Spawn.bAutoDestroy = true;
	Spawn.bAutoActivate = false;
	Spawn.PoolingMethod = EPSCPoolMethod::AutoRelease; // 기본 공격 연타 — 성능 규칙 24 풀링
	if (UNiagaraComponent* Component = UNiagaraFunctionLibrary::SpawnSystemAtLocationWithParams(Spawn))
	{
		UGrimSpellVisualSet::TintNiagara(Component, VisualSet->ElementColor);
		Component->SetVariableFloat(TEXT("Length"), Length);
		Component->SetVariableFloat(TEXT("DrawTime"), FMath::Clamp(Length / Definition->BoltSpeed, 0.02f, 0.12f));
		Component->Activate(true);
	}
}

void AGrimSpellProjectile::OnSphereOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult)
{
	// 감지용 영역(전투 금지 구역 · 퀘스트 발동 · 서식 구역 같은 트리거 상자)은 맞은 것이 아니다 — 지나간다.
	// (2026-11-05 플레이 테스트: 마법탑 실내의 전투 금지 상자에 불씨 · 기본 공격이 맞아 몸 앞에서 터졌다)
	if (IsSensorComponent(OtherComp))
	{
		return;
	}
	HandleHit(OtherActor, SweepResult, bFromSweep);
}

bool AGrimSpellProjectile::IsSensorComponent(const UPrimitiveComponent* Component)
{
	if (!Component)
	{
		return false;
	}
	// 물리로 막는 것이 하나도 없는 질의 전용 도형 = 감지용. 폰 · 물리체(겹침으로 맞는 대상)는 몸이 무언가를 막는다.
	const bool bQueryOnly = Component->GetCollisionEnabled() == ECollisionEnabled::QueryOnly;
	const bool bBlocksAnything = Component->GetCollisionResponseToChannels().GetResponse(ECC_WorldStatic) == ECR_Block
		|| Component->GetCollisionResponseToChannels().GetResponse(ECC_WorldDynamic) == ECR_Block
		|| Component->GetCollisionResponseToChannels().GetResponse(ECC_Pawn) == ECR_Block
		|| Component->GetCollisionResponseToChannels().GetResponse(ECC_Visibility) == ECR_Block;
	return bQueryOnly && !bBlocksAnything;
}

void AGrimSpellProjectile::OnProjectileStop(const FHitResult& ImpactResult)
{
	if (bFake)
	{
		Destroy();
		return;
	}
	HandleHit(ImpactResult.GetActor(), ImpactResult, true);
}

void AGrimSpellProjectile::HandleHit(AActor* HitActor, const FHitResult& Hit, bool bHasHitResult)
{
	if (!HasAuthority() || bFake || IsActorBeingDestroyed() || !Definition)
	{
		return;
	}
	if (HitActor && (HitActor == GetInstigator() || HitActor == GetOwner() || HitActor == this))
	{
		return;
	}
	if (HitActor)
	{
		if (HitActors.Contains(HitActor))
		{
			return;
		}
		HitActors.Add(HitActor);
		UGrimSpellAbility::ApplySpellHit(Definition, SourceASC.Get(), DamageSpec, GetInstigator(), HitActor);
	}

	// 터짐은 서버 확정 뒤 큐로 모두에게(시전자 포함).
	const FVector Location = bHasHitResult && !Hit.ImpactPoint.IsNearlyZero() ? FVector(Hit.ImpactPoint) : GetActorLocation();
	const FVector Normal = bHasHitResult && !Hit.ImpactNormal.IsNearlyZero() ? FVector(Hit.ImpactNormal) : -GetActorForwardVector();
	UGrimSpellAbility::ExecuteSpellCue(SourceASC.Get(), GrimCueTags::Spell_Impact, Definition, GetInstigator(), Location, Normal);
	UE_LOG(LogGrimMagic, Display, TEXT("[Bolt] %s 맞음 %s"), *Definition->GetName(), *GetNameSafe(HitActor));

	Destroy();
}
