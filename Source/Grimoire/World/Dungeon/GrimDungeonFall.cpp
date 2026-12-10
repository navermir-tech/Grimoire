#include "World/Dungeon/GrimDungeonFall.h"
#include "World/Dungeon/GrimDungeonMath.h"
#include "World/Dungeon/GrimDungeonSettings.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "World/Dungeon/GrimDungeonTicket.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureTamingComponent.h"
#include "Magic/GrimSpellAbility.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "AbilitySystemComponent.h"
#include "Components/ArrowComponent.h"
#include "Components/BoxComponent.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Controller.h"
#include "GameFramework/PlayerState.h"

const FName UGrimDungeonFallEffect::HealthMagnitudeName(TEXT("Dungeon.Fall"));

UGrimDungeonFallEffect::UGrimDungeonFallEffect()
{
	DurationPolicy = EGameplayEffectDurationType::Instant;
	FSetByCallerFloat SetByCaller;
	SetByCaller.DataName = HealthMagnitudeName;
	FGameplayModifierInfo Modifier;
	Modifier.Attribute = UGrimVitalAttributeSet::GetHealthAttribute();
	Modifier.ModifierOp = EGameplayModOp::AddBase;
	Modifier.ModifierMagnitude = FGameplayEffectModifierMagnitude(SetByCaller);
	Modifiers.Add(Modifier);
}

namespace GrimDungeonFallLocal
{
	/** 표지 바닥에서 캡슐 가운데까지(cm) */
	constexpr double StandHeight = 100.0;

	void ConfigureOverlapBox(UBoxComponent* Box)
	{
		Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		Box->SetCollisionObjectType(ECC_WorldStatic);
		Box->SetCollisionResponseToAllChannels(ECR_Ignore);
		Box->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
		Box->SetGenerateOverlapEvents(true);
		Box->SetCanEverAffectNavigation(false);
	}

	bool MoveTo(APawn* Pawn, const FVector& Location, float Yaw)
	{
		const FRotator Facing(0.f, Yaw, 0.f);
		if (!Pawn->TeleportTo(Location, Facing))
		{
			Pawn->TeleportTo(Location, Facing, false, true);
		}
		if (ACharacter* Character = Cast<ACharacter>(Pawn))
		{
			Character->GetCharacterMovement()->StopMovementImmediately();
		}
		if (AController* Controller = Pawn->GetController())
		{
			Controller->ClientSetRotation(Facing);
		}
		return true;
	}
}

// ── 섬 입구 표지 ──

AGrimDungeonRespawnPoint::AGrimDungeonRespawnPoint()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = false;
	Trigger = CreateDefaultSubobject<UBoxComponent>(TEXT("Trigger"));
	SetRootComponent(Trigger);
	Trigger->InitBoxExtent(FVector(300.f, 300.f, 150.f));
	Trigger->ShapeColor = FColor(80, 200, 255);
	GrimDungeonFallLocal::ConfigureOverlapBox(Trigger);
	Facing = CreateDefaultSubobject<UArrowComponent>(TEXT("Facing"));
	Facing->SetupAttachment(Trigger);
}

void AGrimDungeonRespawnPoint::BeginPlay()
{
	Super::BeginPlay();
	if (HasAuthority())
	{
		Trigger->OnComponentBeginOverlap.AddDynamic(this, &ThisClass::HandleOverlap);
	}
}

FTransform AGrimDungeonRespawnPoint::GetReturnTransform() const
{
	// 상자 바닥 가운데에 선다
	const FVector Feet = GetActorLocation() - FVector(0.0, 0.0, Trigger->GetScaledBoxExtent().Z);
	return FTransform(FRotator(0.f, GetActorRotation().Yaw, 0.f), Feet + FVector(0.0, 0.0, GrimDungeonFallLocal::StandHeight));
}

void AGrimDungeonRespawnPoint::HandleOverlap(UPrimitiveComponent*, AActor* OtherActor, UPrimitiveComponent*, int32, bool, const FHitResult&)
{
	const APawn* Pawn = Cast<APawn>(OtherActor);
	if (Pawn && Pawn->GetPlayerState() && !Cast<AGrimCreature>(Pawn) && Pawn->GetController())
	{
		if (UGrimDungeonSubsystem* Dungeon = GetWorld()->GetSubsystem<UGrimDungeonSubsystem>())
		{
			Dungeon->SetRespawnPoint(Pawn->GetController(), this);
		}
	}
}

// ── 구름 바다 ──

AGrimDungeonFallVolume::AGrimDungeonFallVolume()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = false;
	Area = CreateDefaultSubobject<UBoxComponent>(TEXT("Area"));
	SetRootComponent(Area);
	Area->InitBoxExtent(FVector(10000.f, 10000.f, 500.f));
	Area->ShapeColor = FColor(120, 120, 255);
	GrimDungeonFallLocal::ConfigureOverlapBox(Area);
}

void AGrimDungeonFallVolume::BeginPlay()
{
	Super::BeginPlay();
	if (HasAuthority())
	{
		Area->OnComponentBeginOverlap.AddDynamic(this, &ThisClass::HandleOverlap);
	}
}

void AGrimDungeonFallVolume::HandleOverlap(UPrimitiveComponent*, AActor* OtherActor, UPrimitiveComponent*, int32, bool, const FHitResult&)
{
	Recover(Cast<APawn>(OtherActor));
}

bool AGrimDungeonFallVolume::Recover(APawn* Pawn)
{
	using namespace GrimDungeonFallLocal;
	UWorld* World = Pawn ? Pawn->GetWorld() : nullptr;
	if (!World || World->GetNetMode() == NM_Client)
	{
		return false;
	}

	// 길들인 생물은 주인 곁으로(주인이 없으면 그대로 떨어진다)
	if (const AGrimCreature* Creature = Cast<AGrimCreature>(Pawn))
	{
		const UGrimCreatureTamingComponent* Taming = Creature->GetTaming();
		const APlayerState* Owner = Taming && Taming->IsTamed() ? Taming->GetOwnerPlayerState() : nullptr;
		const APawn* OwnerPawn = Owner ? Owner->GetPawn() : nullptr;
		if (!OwnerPawn)
		{
			return false;
		}
		return MoveTo(Pawn, OwnerPawn->GetActorLocation() - OwnerPawn->GetActorForwardVector() * 200.0, OwnerPawn->GetActorRotation().Yaw);
	}
	if (!Pawn->GetPlayerState())
	{
		return false;
	}

	// 마지막으로 밟은 섬 → 없으면 가장 가까운 섬 입구
	const UGrimDungeonSubsystem* Dungeon = World->GetSubsystem<UGrimDungeonSubsystem>();
	AGrimDungeonRespawnPoint* Point = Dungeon ? Dungeon->GetRespawnPoint(Pawn->GetController()) : nullptr;
	if (!Point)
	{
		double Best = TNumericLimits<double>::Max();
		for (TActorIterator<AGrimDungeonRespawnPoint> It(World); It; ++It)
		{
			const double Distance = FVector::DistSquared(It->GetActorLocation(), Pawn->GetActorLocation());
			if (Distance < Best)
			{
				Best = Distance;
				Point = *It;
			}
		}
	}
	if (!Point)
	{
		UE_LOG(LogGrimDungeon, Warning, TEXT("[Server] %s 가 떨어졌는데 섬 입구 표지가 없다"), *GetNameSafe(Pawn));
		return false;
	}
	const FTransform Return = Point->GetReturnTransform();
	MoveTo(Pawn, Return.GetLocation(), Return.Rotator().Yaw);

	if (UAbilitySystemComponent* ASC = UGrimSpellAbility::FindTargetASC(Pawn))
	{
		const float Damage = FGrimDungeonMath::GetFallDamage(ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetHealthAttribute()),
			ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetMaxHealthAttribute()), GetDefault<UGrimDungeonSettings>()->FallDamageFraction);
		const FGameplayEffectSpecHandle Spec = ASC->MakeOutgoingSpec(UGrimDungeonFallEffect::StaticClass(), 1.f, ASC->MakeEffectContext());
		if (Spec.IsValid() && Damage > 0.f)
		{
			Spec.Data->SetSetByCallerMagnitude(UGrimDungeonFallEffect::HealthMagnitudeName, -Damage);
			ASC->ApplyGameplayEffectSpecToSelf(*Spec.Data.Get());
		}
	}
	UE_LOG(LogGrimDungeon, Display, TEXT("[Server] %s 떨어짐 → %s 로 되돌림"), *GetNameSafe(Pawn), *Point->GetName());
	return true;
}
