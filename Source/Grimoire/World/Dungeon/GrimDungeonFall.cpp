#include "World/Dungeon/GrimDungeonFall.h"
#include "World/Dungeon/GrimDungeonDoor.h"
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
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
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

	/** 비켜 다시 해 보는 걸음(cm) · 횟수 — TeleportTo 가 겹쳐 실패하면 위로 */
	constexpr double LiftStep = 50.0;
	constexpr int32 LiftTries = 6;
	/** 바닥 찾기: 표지 상자 위에서 상자 아래 이만큼 더(cm)까지 */
	constexpr double FloorSearchBelow = 400.0;
	/** 캡슐 밑과 바닥 사이 여유(cm) */
	constexpr double FloorClearance = 5.0;

	/** From 에서 아래로 사람이 밟는 것(Pawn 채널을 막는 것)을 찾는다. Ignore 는 빼고 */
	bool FindFloor(const UWorld* World, const FVector& From, double Down, const AActor* Ignore, FVector& OutFeet)
	{
		if (!World)
		{
			return false;
		}
		FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimDungeonRespawnFloor), false, Ignore);
		FHitResult Hit;
		if (World->LineTraceSingleByChannel(Hit, From, From - FVector(0.0, 0.0, Down), ECC_Pawn, Params) && !Cast<APawn>(Hit.GetActor()))
		{
			OutFeet = Hit.ImpactPoint;
			return true;
		}
		return false;
	}

	bool MoveTo(APawn* Pawn, const FVector& Location, float Yaw)
	{
		const FRotator Facing(0.f, Yaw, 0.f);
		// 겹치면 바닥 속에 넣지 않고 위로 조금씩 비켜 다시 해 본다 — 12-11 신전 영상 판: 표지가 바닥 높이라 검사 없이 넣어 바닥 50 cm 속에 끼었다
		bool bMoved = false;
		for (int32 Try = 0; Try <= LiftTries && !bMoved; ++Try)
		{
			bMoved = Pawn->TeleportTo(Location + FVector(0.0, 0.0, LiftStep * Try), Facing);
		}
		if (!bMoved)
		{
			UE_LOG(LogGrimDungeon, Warning, TEXT("[Server] %s 되돌릴 자리 %s 가 %d 번 비켜도 막혀 검사 없이 넣음"), *GetNameSafe(Pawn), *Location.ToCompactString(), LiftTries);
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
	// 표지 상자 위에서 아래로 쏘아 밟을 바닥을 찾는다 — 표지를 바닥 높이 · 상자 가운데 · 더 위 어디에 두어도 바닥 위에 선다(12-11).
	// 못 찾으면 상자 바닥 가운데
	using namespace GrimDungeonFallLocal;
	const double Half = Trigger->GetScaledBoxExtent().Z;
	FVector Feet = GetActorLocation() - FVector(0.0, 0.0, Half);
	FindFloor(GetWorld(), GetActorLocation() + FVector(0.0, 0.0, Half), Half * 2.0 + FloorSearchBelow, this, Feet);
	return FTransform(FRotator(0.f, GetActorRotation().Yaw, 0.f), Feet + FVector(0.0, 0.0, StandHeight));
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

bool AGrimDungeonFallVolume::IsActive() const
{
	return !ActiveWhileClosed || !ActiveWhileClosed->IsOpen();
}

void AGrimDungeonFallVolume::HandleOverlap(UPrimitiveComponent*, AActor* OtherActor, UPrimitiveComponent*, int32, bool, const FHitResult&)
{
	if (IsActive())
	{
		Recover(Cast<APawn>(OtherActor));
	}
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
	// 캡슐 반높이 + 여유만큼 바닥 위(표지는 StandHeight 를 가정한다)
	FVector At = Return.GetLocation();
	if (const ACharacter* Character = Cast<ACharacter>(Pawn); Character && Character->GetCapsuleComponent())
	{
		At.Z += Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + FloorClearance - StandHeight;
	}
	MoveTo(Pawn, At, Return.Rotator().Yaw);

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
