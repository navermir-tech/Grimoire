// 상점 콘솔(개발 빌드, Q317 · Q318) — 헤드리스 점검 Scripts/Factions/net_check_shop.ps1 이 쓴다.
//   Grim.Shop.SetSellSol <아이템> <솔> — 이 프로세스의 아이템 표에서 팔 값을 바꾼다(채집 세션이 SellSol 열을 채우기 전 시험용. 서버 · 클라이언트 둘 다에 친다)
//   Grim.Shop.Dump                    — 이 프로세스에서 본 각 플레이어의 솔 · 가방 · 오늘 판 수 · 상점 목록
#include "Factions/GrimShopComponent.h"
#include "Factions/GrimShopSettings.h"
#include "Core/GrimPlayerState.h"
#include "Items/GrimInventoryComponent.h"
#include "Items/GrimItemSettings.h"
#include "Quest/GrimQuestTypes.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/GameStateBase.h"
#include "HAL/IConsoleManager.h"

#if !UE_BUILD_SHIPPING

namespace GrimShopDebugLocal
{
	void SetSellSol(const TArray<FString>& Args)
	{
		if (Args.Num() < 2)
		{
			UE_LOG(LogGrimQuest, Warning, TEXT("사용: Grim.Shop.SetSellSol <아이템> <솔>"));
			return;
		}
		const FGrimItemDefinition* Def = UGrimItemSettings::GetDatabase().Find(FName(*Args[0]));
		if (!Def)
		{
			UE_LOG(LogGrimQuest, Warning, TEXT("Grim.Shop.SetSellSol: 아이템 없음 %s"), *Args[0]);
			return;
		}
		const_cast<FGrimItemDefinition*>(Def)->Row.SellSol = FMath::Max(0, FCString::Atoi(*Args[1]));
		UE_LOG(LogGrimQuest, Display, TEXT("Grim.Shop.SetSellSol %s = %d"), *Args[0], Def->Row.SellSol);
	}

	void Dump()
	{
		if (!GEngine)
		{
			return;
		}
		const UGrimShopSettings* Shop = UGrimShopSettings::Get();
		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			UWorld* World = Context.World();
			if (!World || !World->IsGameWorld() || !World->GetGameState())
			{
				continue;
			}
			const TCHAR* Role = World->GetNetMode() == NM_Client ? TEXT("Client") : TEXT("Server");
			for (APlayerState* PlayerState : World->GetGameState()->PlayerArray)
			{
				const UGrimInventoryComponent* Inventory = UGrimInventoryComponent::FindForActor(PlayerState);
				const UGrimShopComponent* Ledger = UGrimShopComponent::FindForActor(PlayerState);
				if (!Inventory)
				{
					continue;
				}
				FString Bag;
				TArray<FName> Seen;
				for (const FGrimItemInstance& Slot : Inventory->GetSlots())
				{
					if (!Slot.IsEmpty() && !Seen.Contains(Slot.ItemId))
					{
						Seen.Add(Slot.ItemId);
						Bag += FString::Printf(TEXT("%s:%d "), *Slot.ItemId.ToString(), Inventory->CountOf(Slot.ItemId));
					}
				}
				FString Sold;
				if (Ledger)
				{
					for (const TPair<FName, int32>& Pair : Ledger->GetLedger().SoldToday)
					{
						Sold += FString::Printf(TEXT("%s:%d(다음 %d) "), *Pair.Key.ToString(), Pair.Value, Ledger->GetSellPriceNow(Pair.Key));
					}
				}
				UE_LOG(LogGrimQuest, Display, TEXT("[ShopDump %s] %s sol=%d day=%d sold={%s} bag={%s}"), Role, *PlayerState->GetPlayerName(),
					Inventory->CountOf(Shop->CurrencyItem), Ledger ? Ledger->GetLedger().Day : -1, *Sold.TrimEnd(), *Bag.TrimEnd());
			}
		}
		FString Catalog;
		for (const FGrimShopPrice& Entry : GrimTowerShop::GetCatalog())
		{
			Catalog += FString::Printf(TEXT("%s:%d "), *Entry.ItemId.ToString(), Entry.Price);
		}
		UE_LOG(LogGrimQuest, Display, TEXT("[ShopDump] 목록 {%s}"), *Catalog.TrimEnd());
	}

	FAutoConsoleCommand GSetSellSolCommand(TEXT("Grim.Shop.SetSellSol"), TEXT("<아이템> <솔> — 이 프로세스의 아이템 표 팔 값(시험용)"),
		FConsoleCommandWithArgsDelegate::CreateStatic(&SetSellSol));
	FAutoConsoleCommand GDumpCommand(TEXT("Grim.Shop.Dump"), TEXT("각 플레이어의 솔 · 가방 · 오늘 판 수 · 상점 목록"),
		FConsoleCommandDelegate::CreateStatic(&Dump));
}

#endif
