#include "Creatures/Boss/GrimBossChest.h"
#include "Creatures/Boss/GrimBossTypes.h"
#include "World/Dungeon/GrimChestLook.h"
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
	// 던전 상자보다 크고 자물쇠 · 모서리가 금빛(수호자의 상자). 깊이 80 · 너비 140 · 높이 60 + 뚜껑 18 cm
	FGrimChestLook Look;
	Look.BodySize = FVector(80.0, 140.0, 60.0);
	Look.LidHeight = 18.0;
	Look.bGuardian = true;
	const FGrimChestLook::FParts Parts = Look.Build(this, RootComponent);
	Box = Parts.Box;
	LidHinge = Parts.LidHinge;
	Lid = Parts.Lid;
	OnRep_State();
}

void AGrimBossChest::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AGrimBossChest, bLocked);
	DOREPLIFETIME(AGrimBossChest, bOpen);
}

void AGrimBossChest::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	FGrimChestLook::RepairLid(Lid, LidHinge);
}

void AGrimBossChest::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	FGrimChestLook::RepairLid(Lid, LidHinge);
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
	OutOffer.Distance = FVector::Dist(Pawn->GetActorLocation(), Box->Bounds.Origin);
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
	// 뒤 모서리 경첩을 축으로 젖힌다
	LidHinge->SetRelativeRotation(FRotator(bOpen ? FGrimChestLook::OpenPitch : 0.0, 0.0, 0.0));
}

#undef LOCTEXT_NAMESPACE
