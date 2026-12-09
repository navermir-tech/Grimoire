#include "World/Dungeon/GrimChest.h"
#include "World/Dungeon/GrimChestLook.h"
#include "World/Dungeon/GrimDungeonMath.h"
#include "World/Dungeon/GrimDungeonRewardComponent.h"
#include "World/Dungeon/GrimDungeonSettings.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "World/Dungeon/GrimDungeonTicket.h"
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

#define LOCTEXT_NAMESPACE "GrimDungeon"

AGrimChest::AGrimChest()
{
	bReplicates = true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	// 나무 상자 몸통 + 뚜껑 + 쇠 띠 · 놋쇠 자물쇠(docs/systems/dungeon.md 「상자 · 문 생김새」). 깊이 60 · 너비 100 · 높이 45 + 뚜껑 14 cm
	FGrimChestLook Look;
	Look.BodySize = FVector(60.0, 100.0, 45.0);
	Look.LidHeight = 14.0;
	const FGrimChestLook::FParts Parts = Look.Build(this, RootComponent);
	Box = Parts.Box;
	LidHinge = Parts.LidHinge;
	Lid = Parts.Lid;
	OnRep_Open();
}

void AGrimChest::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AGrimChest, bOpen);
}

void AGrimChest::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	FGrimChestLook::RepairLid(Lid, LidHinge);
}

void AGrimChest::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	FGrimChestLook::RepairLid(Lid, LidHinge);
}

void AGrimChest::BeginPlay()
{
	Super::BeginPlay();
	GetWorld()->GetSubsystem<UGrimInteractableSubsystem>()->Register(this);
}

void AGrimChest::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UGrimInteractableSubsystem* Interactables = GetWorld()->GetSubsystem<UGrimInteractableSubsystem>())
	{
		Interactables->Unregister(this);
	}
	Super::EndPlay(EndPlayReason);
}

bool AGrimChest::GetInteractionOffer(const APawn* Pawn, FGrimInteractionOffer& OutOffer) const
{
	OutOffer.Distance = FVector::Dist(Pawn->GetActorLocation(), Box->Bounds.Origin);
	OutOffer.Prompt = LOCTEXT("OpenChest", "상자 열기");
	return OutOffer.Distance <= GetDefault<UGrimDungeonSettings>()->InteractDistance;
}

bool AGrimChest::Interact(APawn* Pawn, int32 Token)
{
	FGrimInteractionOffer Offer;
	const FGrimChestRow* Row = UGrimDungeonSubsystem::FindChest(ChestId);
	UGrimDungeonRewardComponent* Rewards = Pawn && HasAuthority() ? UGrimDungeonRewardComponent::Ensure(Pawn->GetPlayerState()) : nullptr;
	if (!Rewards || !GetInteractionOffer(Pawn, Offer))
	{
		return false;
	}
	if (!Row)
	{
		UE_LOG(LogGrimDungeon, Warning, TEXT("[Server] %s: 상자 표에 %s 가 없다"), *GetName(), *ChestId.ToString());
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
	if (!LastDay)
	{
		Give(Pawn, Row->FirstItems);
	}
	Give(Pawn, Row->Items);
	Rewards->OpenedDays.Add(ChestId, Today);
	UE_LOG(LogGrimDungeon, Display, TEXT("[Server] 상자 %s — %s 가 엶(%d일째)"), *ChestId.ToString(), *GetNameSafe(Pawn->GetPlayerState()), Today);
	SetOpen(true);
	GetWorldTimerManager().SetTimer(CloseTimer, FTimerDelegate::CreateUObject(this, &ThisClass::SetOpen, false), GetDefault<UGrimDungeonSettings>()->ChestCloseSeconds, false);
	return true;
}

void AGrimChest::Give(APawn* Pawn, const TArray<FGrimChestItem>& Items) const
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

void AGrimChest::SetOpen(bool bInOpen)
{
	if (HasAuthority() && bOpen != bInOpen)
	{
		bOpen = bInOpen;
		OnRep_Open();
		ForceNetUpdate();
	}
}

void AGrimChest::OnRep_Open()
{
	// 뒤 모서리 경첩을 축으로 젖힌다
	LidHinge->SetRelativeRotation(FRotator(bOpen ? FGrimChestLook::OpenPitch : 0.0, 0.0, 0.0));
}

#undef LOCTEXT_NAMESPACE
