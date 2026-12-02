#include "Factions/GrimShopComponent.h"
#include "Factions/GrimFactionTypes.h"
#include "Environment/GrimTimeOfDaySubsystem.h"
#include "Items/GrimInventoryComponent.h"
#include "Items/GrimItemSettings.h"
#include "Quest/GrimQuestComponent.h"
#include "Engine/World.h"
#include "GameFramework/Controller.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerState.h"

UGrimShopComponent::UGrimShopComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(false);
}

UGrimShopComponent* UGrimShopComponent::FindForActor(const AActor* Actor)
{
	const APlayerState* PlayerState = Cast<APlayerState>(Actor);
	if (!PlayerState)
	{
		if (const APawn* Pawn = Cast<APawn>(Actor))
		{
			PlayerState = Pawn->GetPlayerState();
		}
		else if (const AController* Controller = Cast<AController>(Actor))
		{
			PlayerState = Controller->PlayerState;
		}
	}
	return PlayerState ? PlayerState->FindComponentByClass<UGrimShopComponent>() : nullptr;
}

int32 UGrimShopComponent::GetCurrentDay() const
{
	const UWorld* World = GetWorld();
	const UGrimTimeOfDaySubsystem* TimeOfDay = World ? World->GetSubsystem<UGrimTimeOfDaySubsystem>() : nullptr;
	return TimeOfDay ? TimeOfDay->GetDayIndex() : 0;
}

FName UGrimShopComponent::SellOne(FName ItemId, int32* OutPrice)
{
	const FName Context = GrimTowerShop::TrySell(UGrimInventoryComponent::FindForActor(GetOwner()), Ledger, GetCurrentDay(), ItemId, OutPrice);
	if (Context == GrimDialogueContexts::Sell)
	{
		SendLedgerToOwner();
	}
	return Context;
}

void UGrimShopComponent::SendLedgerToOwner()
{
	if (!GetOwner() || !GetOwner()->HasAuthority())
	{
		return;
	}
	Ledger.Roll(GetCurrentDay());
	TArray<FName> Items;
	TArray<int32> Counts;
	for (const TPair<FName, int32>& Pair : Ledger.SoldToday)
	{
		Items.Add(Pair.Key);
		Counts.Add(Pair.Value);
	}
	if (UGrimQuestComponent* Quest = UGrimQuestComponent::FindForActor(GetOwner()))
	{
		Quest->SendSalesLedger(Ledger.Day, Items, Counts);
	}
	OnLedgerChanged.Broadcast(this);
}

void UGrimShopComponent::ApplyLedgerFromServer(int32 Day, const TArray<FName>& Items, const TArray<int32>& Counts)
{
	Ledger.Day = Day;
	Ledger.SoldToday.Reset();
	for (int32 Index = 0; Index < Items.Num() && Counts.IsValidIndex(Index); ++Index)
	{
		Ledger.SoldToday.Add(Items[Index], Counts[Index]);
	}
	OnLedgerChanged.Broadcast(this);
}

int32 UGrimShopComponent::GetSellPriceNow(FName ItemId) const
{
	const FGrimItemDefinition* Def = UGrimItemSettings::GetDatabase().Find(ItemId);
	if (!Def || Def->Row.SellSol <= 0)
	{
		return 0;
	}
	const UGrimShopSettings* Shop = UGrimShopSettings::Get();
	// 클라이언트는 받은 장부의 날짜를 그대로 쓴다(시각은 복제되지만 날짜가 막 바뀐 틈은 다음 장부가 맞춘다)
	const int32 Day = GetOwner() && GetOwner()->HasAuthority() ? GetCurrentDay() : Ledger.Day;
	return FGrimShopMath::GetSellPrice(Def->Row.SellSol, Ledger.GetSold(ItemId, Day), Shop->SellFullPriceCount, Shop->SellDeclinePerItem, Shop->SellMinFactor);
}

void UGrimShopComponent::WriteSaveData(FArchive& Ar)
{
	int32 Day = Ledger.Day;
	int32 Num = Ledger.SoldToday.Num();
	Ar << Day << Num;
	for (TPair<FName, int32>& Pair : Ledger.SoldToday)
	{
		FString Id = Pair.Key.ToString();
		int32 Count = Pair.Value;
		Ar << Id << Count;
	}
}

void UGrimShopComponent::ReadSaveData(FArchive& Ar, int32 Version)
{
	int32 Day = -1;
	int32 Num = 0;
	Ar << Day << Num;
	FGrimSalesLedger Loaded;
	Loaded.Day = Day;
	for (int32 Index = 0; Index < FMath::Clamp(Num, 0, 10000) && !Ar.IsError(); ++Index)
	{
		FString Id;
		int32 Count = 0;
		Ar << Id << Count;
		Loaded.SoldToday.Add(UGrimItemSettings::ResolveItemId(FName(*Id)), Count);
	}
	if (!Ar.IsError())
	{
		Ledger = MoveTemp(Loaded);
	}
}
