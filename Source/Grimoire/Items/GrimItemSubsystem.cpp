#include "Items/GrimItemSubsystem.h"
#include "Items/GrimInventoryComponent.h"
#include "Items/GrimItemPickup.h"
#include "Items/GrimItemSettings.h"
#include "Core/GrimPlayerState.h"
#include "Save/GrimPlayerIdentity.h"
#include "Engine/World.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/Pawn.h"
#include "TimerManager.h"

bool UGrimItemSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

bool UGrimItemSubsystem::IsServer() const
{
	const UWorld* World = GetWorld();
	return World && World->GetNetMode() != NM_Client;
}

void UGrimItemSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (!IsServer())
	{
		return;
	}

	// 표를 미리 읽어 문제를 시작 로그에 남긴다.
	UGrimItemSettings::GetDatabase();

	ActorSpawnedHandle = InWorld.AddOnActorSpawnedHandler(FOnActorSpawned::FDelegate::CreateWeakLambda(this, [this](AActor* Actor)
	{
		if (APlayerState* PlayerState = Cast<APlayerState>(Actor))
		{
			EnsureInventory(PlayerState);
		}
	}));
	if (const AGameStateBase* GameState = InWorld.GetGameState())
	{
		for (APlayerState* PlayerState : GameState->PlayerArray)
		{
			EnsureInventory(PlayerState);
		}
	}

	const UGrimItemSettings* Settings = UGrimItemSettings::Get();
	if (Settings->bAutoPickup)
	{
		InWorld.GetTimerManager().SetTimer(AutoPickupTimer, FTimerDelegate::CreateWeakLambda(this, [this]()
		{
			RunAutoPickup();
		}), FMath::Max(0.05f, Settings->AutoPickupInterval), true);
	}
	if (Settings->PickupLifetimeGameDays > 0.f)
	{
		InWorld.GetTimerManager().SetTimer(ExpireTimer, FTimerDelegate::CreateWeakLambda(this, [this]()
		{
			ExpireDuePickups(AGrimItemPickup::GetGameDayNow(GetWorld()));
		}), FMath::Max(0.5f, Settings->PickupExpireCheckInterval), true);
	}
}

int32 UGrimItemSubsystem::ExpireDuePickups(double NowDay)
{
	if (!IsServer())
	{
		return 0;
	}
	int32 Expired = 0;
	// 없애는 동안 EndPlay → Unregister 로 배열이 바뀌므로 복사본을 돈다
	const TArray<TWeakObjectPtr<AGrimItemPickup>> Snapshot = Pickups;
	for (const TWeakObjectPtr<AGrimItemPickup>& Weak : Snapshot)
	{
		if (AGrimItemPickup* Pickup = Weak.Get(); Pickup && Pickup->ExpireIfDue(NowDay))
		{
			++Expired;
		}
	}
	return Expired;
}

void UGrimItemSubsystem::Deinitialize()
{
	if (UWorld* World = GetWorld())
	{
		World->RemoveOnActorSpawnedHandler(ActorSpawnedHandle);
		World->GetTimerManager().ClearTimer(AutoPickupTimer);
		World->GetTimerManager().ClearTimer(ExpireTimer);
	}
	Pickups.Reset();
	Super::Deinitialize();
}

UGrimInventoryComponent* UGrimItemSubsystem::EnsureInventory(APlayerState* PlayerState)
{
	if (!PlayerState || !IsServer() || !Cast<AGrimPlayerState>(PlayerState))
	{
		return nullptr;
	}
	if (UGrimInventoryComponent* Existing = PlayerState->FindComponentByClass<UGrimInventoryComponent>())
	{
		return Existing;
	}
	UGrimInventoryComponent* Inventory = NewObject<UGrimInventoryComponent>(PlayerState, UGrimInventoryComponent::StaticClass(), UGrimInventoryComponent::ComponentName);
	PlayerState->AddInstanceComponent(Inventory);
	Inventory->RegisterComponent();
	UE_LOG(LogGrimItems, Log, TEXT("[Server] %s 에 가방을 붙였다(%d 칸)"), *GetNameSafe(PlayerState), UGrimItemSettings::Get()->PlayerSlotCount);
	return Inventory;
}

// ───── 저절로 줍기 (Q151) ─────

void UGrimItemSubsystem::RegisterPickup(AGrimItemPickup* Pickup)
{
	if (Pickup && IsServer())
	{
		Pickups.AddUnique(Pickup);
	}
}

void UGrimItemSubsystem::UnregisterPickup(AGrimItemPickup* Pickup)
{
	Pickups.RemoveSingleSwap(Pickup);
}

int32 UGrimItemSubsystem::CollectPickup(AGrimItemPickup* Pickup, APawn* Receiver)
{
	if (!IsServer() || !IsValid(Pickup) || Pickup->IsActorBeingDestroyed() || Pickup->GetItem().IsEmpty() || !Receiver)
	{
		return 0;
	}
	UGrimInventoryComponent* Inventory = UGrimInventoryComponent::FindForActor(Receiver);
	if (!Inventory)
	{
		return 0;
	}
	const FString Key = FGrimPlayerIdentity::ResolveServerSide(Receiver->GetPlayerState());
	if (!Pickup->IsPriorityAllowed(Key))
	{
		return 0;
	}
	const FGrimItemInstance Item = Pickup->GetItem();
	if (FGrimInventoryModel::GetAddableCount(Inventory->GetSlots(), UGrimItemSettings::GetDatabase(), Item.ItemId) <= 0)
	{
		// 0.25초마다 알림이 쏟아지지 않게 — 그 픽업 · 그 사람에게 한 번만
		if (!Pickup->MarkBagFullNotified(Key))
		{
			Inventory->SendNotice(EGrimItemNotice::BagFull, Item.ItemId, Item.Count);
		}
		return 0;
	}
	// 가방의 줍기 그대로 — 넣은 만큼 픽업이 줄고(다 넣으면 사라진다), 얻음 알림 · 퀘스트 이벤트가 난다. 거리는 부르는 쪽이 봤다.
	const int32 Added = Inventory->PickUp(Pickup, false);
	if (Added > 0)
	{
		UE_LOG(LogGrimItems, Display, TEXT("[Server] 저절로 줍기: %s ← %s × %d"), *GetNameSafe(Receiver), *Item.ItemId.ToString(), Added);
	}
	return Added;
}

int32 UGrimItemSubsystem::RunAutoPickup()
{
	Pickups.RemoveAllSwap([](const TWeakObjectPtr<AGrimItemPickup>& Weak) { return !Weak.IsValid(); });
	UWorld* World = GetWorld();
	const AGameStateBase* GameState = World ? World->GetGameState() : nullptr;
	if (!IsServer() || !GameState || Pickups.Num() == 0 || !UGrimItemSettings::Get()->bAutoPickup)
	{
		return 0;
	}

	// 받을 수 있는 사람: 가방이 있는 플레이어의 폰
	struct FReceiver
	{
		APawn* Pawn = nullptr;
		FString Key;
	};
	TArray<FReceiver, TInlineAllocator<8>> Receivers;
	for (APlayerState* PlayerState : GameState->PlayerArray)
	{
		APawn* Pawn = PlayerState ? PlayerState->GetPawn() : nullptr;
		if (Pawn && !Pawn->IsActorBeingDestroyed() && PlayerState->FindComponentByClass<UGrimInventoryComponent>())
		{
			Receivers.Add({ Pawn, FGrimPlayerIdentity::ResolveServerSide(PlayerState) });
		}
	}
	if (Receivers.Num() == 0)
	{
		return 0;
	}

	int32 Collected = 0;
	// 줍는 동안 픽업이 사라지며(EndPlay → Unregister) 배열이 바뀌므로 복사본을 돈다
	const TArray<TWeakObjectPtr<AGrimItemPickup>> Snapshot = Pickups;
	for (const TWeakObjectPtr<AGrimItemPickup>& Weak : Snapshot)
	{
		AGrimItemPickup* Pickup = Weak.Get();
		if (!Pickup || Pickup->IsActorBeingDestroyed())
		{
			continue;
		}
		// 둘이 함께 다가가면 더 가까운 사람
		const FReceiver* Best = nullptr;
		float BestDistSq = TNumericLimits<float>::Max();
		for (const FReceiver& Receiver : Receivers)
		{
			if (!Pickup->CanAutoCollect(Receiver.Pawn, Receiver.Key))
			{
				continue;
			}
			const float DistSq = FVector::DistSquared(Receiver.Pawn->GetActorLocation(), Pickup->GetActorLocation());
			if (DistSq < BestDistSq)
			{
				BestDistSq = DistSq;
				Best = &Receiver;
			}
		}
		if (Best && CollectPickup(Pickup, Best->Pawn) > 0)
		{
			++Collected;
		}
	}
	return Collected;
}
