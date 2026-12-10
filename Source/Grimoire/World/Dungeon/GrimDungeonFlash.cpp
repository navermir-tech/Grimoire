#include "World/Dungeon/GrimDungeonFlash.h"
#include "Creatures/GrimCreature.h"
#include "Components/BoxComponent.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"

AGrimDungeonFlash::AGrimDungeonFlash()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = false;
	Area = CreateDefaultSubobject<UBoxComponent>(TEXT("Area"));
	SetRootComponent(Area);
	Area->InitBoxExtent(FVector(60.f, 200.f, 200.f));
	Area->ShapeColor = FColor(255, 250, 220);
	Area->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Area->SetCollisionObjectType(ECC_WorldStatic);
	Area->SetCollisionResponseToAllChannels(ECR_Ignore);
	Area->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	Area->SetGenerateOverlapEvents(true);
	Area->SetCanEverAffectNavigation(false);
}

void AGrimDungeonFlash::BeginPlay()
{
	Super::BeginPlay();
	if (HasAuthority())
	{
		Area->OnComponentBeginOverlap.AddDynamic(this, &ThisClass::HandleOverlap);
	}
}

void AGrimDungeonFlash::HandleOverlap(UPrimitiveComponent*, AActor* OtherActor, UPrimitiveComponent*, int32, bool, const FHitResult&)
{
	FlashFor(Cast<APawn>(OtherActor));
}

bool AGrimDungeonFlash::FlashFor(APawn* Pawn)
{
	APlayerController* Player = Pawn && !Cast<AGrimCreature>(Pawn) ? Cast<APlayerController>(Pawn->GetController()) : nullptr;
	UWorld* World = GetWorld();
	if (!Player || !World || World->GetNetMode() == NM_Client)
	{
		return false;
	}
	const double Now = World->GetTimeSeconds();
	if (const double* Last = LastFlash.Find(Player); Last && Now - *Last < Cooldown)
	{
		return false;
	}
	LastFlash.Add(Player, Now);
	const FColor FadeColor = Color.ToFColor(true);
	// 번지고(붙잡아 둠) → InSeconds 뒤 걷힌다
	Player->ClientSetCameraFade(true, FadeColor, FVector2D(0.0, 1.0), InSeconds, false, true);
	FTimerHandle Handle;
	TWeakObjectPtr<APlayerController> WeakPlayer(Player);
	const float Out = OutSeconds;
	World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateLambda([WeakPlayer, FadeColor, Out]()
	{
		if (APlayerController* P = WeakPlayer.Get())
		{
			P->ClientSetCameraFade(true, FadeColor, FVector2D(1.0, 0.0), Out, false, false);
		}
	}), InSeconds, false);
	return true;
}
