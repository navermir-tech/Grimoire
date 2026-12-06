#include "Creatures/Boss/GrimBossChest.h"
#include "Creatures/Boss/GrimBossTypes.h"
#include "World/Dungeon/GrimDungeonMath.h"
#include "World/Dungeon/GrimDungeonRewardComponent.h"
#include "World/Dungeon/GrimDungeonSettings.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "World/Dungeon/GrimDungeonTypes.h"
#include "Creatures/GrimTamerComponent.h"
#include "Environment/GrimTimeOfDaySubsystem.h"
#include "Items/GrimItemStatics.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerState.h"
#include "Materials/MaterialInterface.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

#define LOCTEXT_NAMESPACE "GrimBoss"

AGrimBossChest::AGrimBossChest()
{
	bReplicates = true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Wood(TEXT("/Game/Grimoire/Terrain/MI_Terrain_TreeTrunk.MI_Terrain_TreeTrunk"));
	Box = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Box"));
	Lid = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Lid"));
	for (UStaticMeshComponent* Part : { Box.Get(), Lid.Get() })
	{
		Part->SetupAttachment(RootComponent);
		Part->SetStaticMesh(Cube.Object);
		Part->SetMaterial(0, Wood.Object);
	}
	// 들머리 상자보다 크다(수호자의 상자)
	Box->SetRelativeLocation(FVector(0.0, 0.0, 35.0));
	Box->SetRelativeScale3D(FVector(0.8, 1.4, 0.7));
	Lid->SetRelativeScale3D(FVector(0.8, 1.4, 0.12));
	OnRep_State();
}

void AGrimBossChest::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AGrimBossChest, bLocked);
	DOREPLIFETIME(AGrimBossChest, bOpen);
}

void AGrimBossChest::BeginPlay()
{
	Super::BeginPlay();
	GetWorld()->GetSubsystem<UGrimInteractableSubsystem>()->Register(this);
}

void AGrimBossChest::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UGrimInteractableSubsystem* Interactables = GetWorld()->GetSubsystem<UGrimInteractableSubsystem>())
	{
		Interactables->Unregister(this);
	}
	Super::EndPlay(EndPlayReason);
}

bool AGrimBossChest::GetInteractionOffer(const APawn* Pawn, FGrimInteractionOffer& OutOffer) const
{
	OutOffer.Distance = FVector::Dist(Pawn->GetActorLocation(), Box->GetComponentLocation());
	OutOffer.Prompt = bLocked ? LOCTEXT("LockedChest", "잠긴 상자") : LOCTEXT("OpenGuardianChest", "수호자의 상자 열기");
	return OutOffer.Distance <= GetDefault<UGrimDungeonSettings>()->InteractDistance + 40.f;
}

bool AGrimBossChest::Interact(APawn* Pawn, int32 Token)
{
	FGrimInteractionOffer Offer;
	if (!Pawn || !HasAuthority() || !GetInteractionOffer(Pawn, Offer))
	{
		return false;
	}
	if (bLocked)
	{
		if (UGrimTamerComponent* Notice = UGrimTamerComponent::FindForActor(Pawn))
		{
			Notice->SendNotice(TEXT("잠겨 있다 — 수호자가 지킨다"));
		}
		return false;
	}
	const FGrimChestRow* Row = UGrimDungeonSubsystem::FindChest(ChestId);
	UGrimDungeonRewardComponent* Rewards = UGrimDungeonRewardComponent::Ensure(Pawn->GetPlayerState());
	if (!Row || !Rewards)
	{
		UE_LOG(LogGrimBoss, Warning, TEXT("[Server] 수호자의 상자: 상자 표에 %s 가 없다(또는 사람 기록 없음)"), *ChestId.ToString());
		return false;
	}
	const int32 Today = GetWorld()->GetSubsystem<UGrimTimeOfDaySubsystem>()->GetDayIndex();
	const int32* LastDay = Rewards->OpenedDays.Find(ChestId);
	if (!FGrimDungeonMath::CanOpenChest(LastDay, Today, Row->ResetDays))
	{
		if (UGrimTamerComponent* Notice = UGrimTamerComponent::FindForActor(Pawn))
		{
			Notice->SendNotice(Row->ResetDays > 0 ? TEXT("비어 있다. 다음 날 다시 찬다") : TEXT("비어 있다"));
		}
		return false;
	}
	const bool bFirst = LastDay == nullptr;
	if (bFirst)
	{
		Give(Pawn, Row->FirstItems);
	}
	Give(Pawn, Row->Items);
	Rewards->OpenedDays.Add(ChestId, Today);
	UE_LOG(LogGrimBoss, Display, TEXT("[Server] 수호자의 상자 %s — %s 가 엶(%d일째%s)"), *ChestId.ToString(), *GetNameSafe(Pawn->GetPlayerState()), Today, bFirst ? TEXT(" · 처음") : TEXT(""));
	SetOpen(true);
	GetWorldTimerManager().SetTimer(CloseTimer, FTimerDelegate::CreateUObject(this, &ThisClass::SetOpen, false), GetDefault<UGrimDungeonSettings>()->ChestCloseSeconds, false);
	return true;
}

void AGrimBossChest::Give(APawn* Pawn, const TArray<FGrimChestItem>& Items) const
{
	for (const FGrimChestItem& Item : Items)
	{
		const int32 Count = FMath::RandRange(Item.Min, Item.Max);
		const int32 Left = Count - (Count > 0 ? UGrimItemStatics::GiveItem(Pawn, Item.ItemId, Count) : 0);
		if (Left > 0)
		{
			UGrimItemStatics::SpawnPickup(GetWorld(), Item.ItemId, Left, Pawn->GetActorLocation());
		}
	}
}

void AGrimBossChest::Unlock()
{
	if (HasAuthority() && bLocked)
	{
		bLocked = false;
		OnRep_State();
		ForceNetUpdate();
		UE_LOG(LogGrimBoss, Display, TEXT("[Server] 수호자의 상자 %s 풀림"), *ChestId.ToString());
	}
}

void AGrimBossChest::SetOpen(bool bInOpen)
{
	if (HasAuthority() && bOpen != bInOpen)
	{
		bOpen = bInOpen;
		OnRep_State();
		ForceNetUpdate();
	}
}

void AGrimBossChest::OnRep_State()
{
	// 뒤쪽 모서리를 축으로 젖힌다
	Lid->SetRelativeLocationAndRotation(bOpen ? FVector(-38.0, 0.0, 112.0) : FVector(0.0, 0.0, 76.0), FRotator(bOpen ? 80.0 : 0.0, 0.0, 0.0));
}

#undef LOCTEXT_NAMESPACE
