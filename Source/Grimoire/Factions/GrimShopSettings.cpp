#include "Factions/GrimShopSettings.h"
#include "Base/GrimEquipmentComponent.h"
#include "Factions/GrimFactionTypes.h"
#include "Items/GrimInventoryComponent.h"
#include "Items/GrimItemSettings.h"
#include "Quest/GrimQuestTypes.h"
#include "Serialization/Csv/CsvParser.h"

// ───────────────────────── 하루 판 수 · 계산 ─────────────────────────

void FGrimSalesLedger::Roll(int32 InDay)
{
	if (InDay != Day)
	{
		Day = InDay;
		SoldToday.Reset();
	}
}

int32 FGrimSalesLedger::GetSold(FName ItemId, int32 InDay) const
{
	const int32* Found = InDay == Day ? SoldToday.Find(ItemId) : nullptr;
	return Found ? *Found : 0;
}

int32 FGrimShopMath::GetSellPrice(int32 SellSol, int32 SoldBefore, int32 FullPriceCount, float DeclinePerItem, float MinFactor)
{
	if (SellSol <= 0)
	{
		return 0;
	}
	const int32 Over = FMath::Max(0, SoldBefore - FMath::Max(0, FullPriceCount) + 1);
	const float Factor = FMath::Max(FMath::Clamp(MinFactor, 0.f, 1.f), 1.f - FMath::Max(0.f, DeclinePerItem) * Over);
	return FMath::Max(1, FMath::RoundToInt(SellSol * FMath::Min(1.f, Factor)));
}

bool FGrimShopMath::ParseSkillbookCatalog(const FString& CSV, const FString& Tag, TArray<FGrimShopPrice>& OutCatalog, TArray<FString>& OutProblems)
{
	const FCsvParser Parser(CSV);
	const FCsvParser::FRows& Rows = Parser.GetRows();
	if (Rows.Num() == 0)
	{
		OutProblems.Add(TEXT("스킬북 목록이 비었다"));
		return false;
	}
	int32 NameCol = INDEX_NONE;
	int32 SourcesCol = INDEX_NONE;
	int32 PriceCol = INDEX_NONE;
	for (int32 Col = 0; Col < Rows[0].Num(); ++Col)
	{
		const FString Header(Rows[0][Col]);
		NameCol = Header == TEXT("Name") ? Col : NameCol;
		SourcesCol = Header == TEXT("Sources") ? Col : SourcesCol;
		PriceCol = Header == TEXT("PriceSol") ? Col : PriceCol;
	}
	if (NameCol == INDEX_NONE || SourcesCol == INDEX_NONE || PriceCol == INDEX_NONE)
	{
		OutProblems.Add(TEXT("스킬북 목록 머리 줄에 Name · Sources · PriceSol 이 없다"));
		return false;
	}
	for (int32 Row = 1; Row < Rows.Num(); ++Row)
	{
		const TArray<const TCHAR*>& Cells = Rows[Row];
		if (!Cells.IsValidIndex(FMath::Max3(NameCol, SourcesCol, PriceCol)))
		{
			continue;
		}
		TArray<FString> Sources;
		FString(Cells[SourcesCol]).ParseIntoArray(Sources, TEXT("|"));
		if (!Sources.Contains(Tag))
		{
			continue;
		}
		FGrimShopPrice Entry;
		Entry.ItemId = FName(Cells[NameCol]);
		Entry.Price = FCString::Atoi(Cells[PriceCol]);
		if (Entry.Price <= 0)
		{
			OutProblems.Add(FString::Printf(TEXT("스킬북 %s: 탑 서고에서 파는데 값(PriceSol)이 없다"), *Entry.ItemId.ToString()));
			continue;
		}
		OutCatalog.Add(Entry);
	}
	return true;
}

// ───────────────────────── 목록 ─────────────────────────

namespace GrimTowerShopLocal
{
	TArray<FGrimShopPrice> GCatalog;
	bool GCatalogLoaded = false;
}

const TArray<FGrimShopPrice>& GrimTowerShop::GetCatalog()
{
	using namespace GrimTowerShopLocal;
	if (GCatalogLoaded)
	{
		return GCatalog;
	}
	GCatalogLoaded = true;
	GCatalog.Reset();
	const UGrimShopSettings* Shop = UGrimShopSettings::Get();
	const FGrimItemDatabase& Database = UGrimItemSettings::GetDatabase();
	TArray<FGrimShopPrice> Books;
	TArray<FString> Problems;
	FString Text;
	if (UGrimItemSettings::LoadContentFile(Shop->SkillbookListCSV, Text))
	{
		FGrimShopMath::ParseSkillbookCatalog(Text, Shop->ShopSourceTag, Books, Problems);
	}
	else
	{
		Problems.Add(FString::Printf(TEXT("스킬북 목록 %s 을(를) 못 읽었다"), *Shop->SkillbookListCSV));
	}
	// 덮어쓰기 · 책이 아닌 물건(Prices)이 먼저, 그다음 책(같은 ID 는 Prices 가 이긴다)
	for (const FGrimShopPrice& Entry : Shop->Prices)
	{
		GCatalog.Add(Entry);
	}
	for (const FGrimShopPrice& Entry : Books)
	{
		if (!GCatalog.ContainsByPredicate([&Entry](const FGrimShopPrice& P) { return P.ItemId == Entry.ItemId; }))
		{
			GCatalog.Add(Entry);
		}
	}
	// 아이템 표에 없는 것은 뺀다 — 스킬북 목록의 탑 서고 책 가운데 아직 만들지 않은 것(bImplemented 아님)은 늘 있으니 한 줄로만, ini 값이 없는 물건을 가리키면 경고.
	int32 PlannedBooks = 0;
	GCatalog.RemoveAll([&Database, &Problems, &PlannedBooks, Shop](const FGrimShopPrice& Entry)
	{
		if (Database.Find(Entry.ItemId))
		{
			return false;
		}
		if (Shop->FindPrice(Entry.ItemId) != INDEX_NONE)
		{
			Problems.Add(FString::Printf(TEXT("ini Prices 의 %s 이(가) 아이템 표에 없다 — 빼고 판다"), *Entry.ItemId.ToString()));
		}
		else
		{
			++PlannedBooks;
		}
		return true;
	});
	UE_LOG(LogGrimQuest, Log, TEXT("상점 목록 %d 가지(스킬북 목록의 탑 서고 책 중 아직 아이템이 없는 %d 권은 뺐다)"), GCatalog.Num(), PlannedBooks);
	// 값 · 이름 순(싼 것 먼저)
	GCatalog.StableSort([](const FGrimShopPrice& A, const FGrimShopPrice& B) { return A.Price < B.Price; });
	for (const FString& Problem : Problems)
	{
		UE_LOG(LogGrimQuest, Warning, TEXT("상점 목록: %s"), *Problem);
	}
	return GCatalog;
}

void GrimTowerShop::ResetCatalog()
{
	GrimTowerShopLocal::GCatalogLoaded = false;
	GrimTowerShopLocal::GCatalog.Reset();
}

int32 GrimTowerShop::FindPrice(FName ItemId)
{
	const FGrimShopPrice* Row = GetCatalog().FindByPredicate([ItemId](const FGrimShopPrice& P) { return P.ItemId == ItemId; });
	return Row ? Row->Price : INDEX_NONE;
}

// ───────────────────────── 사기 · 팔기 · 수리 ─────────────────────────

FName GrimTowerShop::TryBuy(UGrimInventoryComponent* Inventory, FName ItemId)
{
	const UGrimShopSettings* Shop = UGrimShopSettings::Get();
	const int32 Price = GrimTowerShop::FindPrice(ItemId);
	const FGrimItemDatabase& Database = UGrimItemSettings::GetDatabase();
	if (!Inventory || !Inventory->GetOwner() || !Inventory->GetOwner()->HasAuthority() || Price == INDEX_NONE || !Database.Find(ItemId))
	{
		UE_LOG(LogGrimQuest, Warning, TEXT("[Server] 상점: %s 은(는) 팔지 않는다(값 · 아이템 표 · 가방)"), *ItemId.ToString());
		return GrimDialogueContexts::Refused;
	}
	if (Inventory->CountOf(Shop->CurrencyItem) < Price)
	{
		return GrimDialogueContexts::BuyNoMoney;
	}
	if (FGrimInventoryModel::GetAddableCount(Inventory->GetSlots(), Database, ItemId) < 1)
	{
		return GrimDialogueContexts::BuyBagFull;
	}
	if (Price > 0 && Inventory->RemoveItem(Shop->CurrencyItem, Price) < Price)
	{
		return GrimDialogueContexts::BuyNoMoney;
	}
	Inventory->AddItem(FGrimItemInstance(ItemId, 1));
	UE_LOG(LogGrimQuest, Display, TEXT("[Server] 상점: %s 이(가) %s 을(를) %d %s 에 샀다"), *GetNameSafe(Inventory->GetOwner()), *ItemId.ToString(), Price, *Shop->CurrencyItem.ToString());
	return GrimDialogueContexts::Buy;
}

FName GrimTowerShop::TrySell(UGrimInventoryComponent* Inventory, FGrimSalesLedger& Ledger, int32 Day, FName ItemId, int32* OutPrice)
{
	const UGrimShopSettings* Shop = UGrimShopSettings::Get();
	const FGrimItemDatabase& Database = UGrimItemSettings::GetDatabase();
	const FGrimItemDefinition* Def = Database.Find(ItemId);
	if (OutPrice)
	{
		*OutPrice = 0;
	}
	if (!Inventory || !Inventory->GetOwner() || !Inventory->GetOwner()->HasAuthority())
	{
		return GrimDialogueContexts::Refused;
	}
	if (!Def || Def->Row.SellSol <= 0 || ItemId == Shop->CurrencyItem)
	{
		return GrimDialogueContexts::SellRefused;
	}
	if (Inventory->CountOf(ItemId) < 1)
	{
		return GrimDialogueContexts::SellNone;
	}
	Ledger.Roll(Day);
	const int32 Sold = Ledger.GetSold(ItemId, Day);
	const int32 Price = FGrimShopMath::GetSellPrice(Def->Row.SellSol, Sold, Shop->SellFullPriceCount, Shop->SellDeclinePerItem, Shop->SellMinFactor);
	// 물건을 먼저 빼고 솔을 넣는다 — 마지막 하나를 팔아 칸이 비면 그 칸에 솔이 들어갈 수 있다. 솔이 다 안 들어가면 되돌린다.
	if (Inventory->RemoveItem(ItemId, 1) < 1)
	{
		return GrimDialogueContexts::SellNone;
	}
	const int32 Added = Inventory->AddItem(FGrimItemInstance(Shop->CurrencyItem, Price), false);
	if (Added < Price)
	{
		if (Added > 0)
		{
			Inventory->RemoveItem(Shop->CurrencyItem, Added);
		}
		Inventory->AddItem(FGrimItemInstance(ItemId, 1), false);
		return GrimDialogueContexts::SellBagFull;
	}
	Ledger.SoldToday.FindOrAdd(ItemId) = Sold + 1;
	if (OutPrice)
	{
		*OutPrice = Price;
	}
	UE_LOG(LogGrimQuest, Display, TEXT("[Server] 상점: %s 이(가) %s 을(를) %d %s 에 팔았다(오늘 %d번째, 제값 %d)"), *GetNameSafe(Inventory->GetOwner()), *ItemId.ToString(), Price,
		*Shop->CurrencyItem.ToString(), Sold + 1, Def->Row.SellSol);
	return GrimDialogueContexts::Sell;
}

FName GrimTowerShop::TryRepair(UGrimInventoryComponent* Inventory, int32* OutFee)
{
	const UGrimShopSettings* Shop = UGrimShopSettings::Get();
	UGrimEquipmentComponent* Equipment = Inventory ? UGrimEquipmentComponent::FindForActor(Inventory->GetOwner()) : nullptr;
	if (!Equipment || !Inventory->GetOwner()->HasAuthority())
	{
		return GrimDialogueContexts::Refused;
	}
	const int32 Units = Equipment->GetRepairUnitsNeeded();
	const int32 Fee = Units * Shop->RepairPricePerMaterial;
	if (OutFee)
	{
		*OutFee = Fee;
	}
	if (Units <= 0)
	{
		return GrimDialogueContexts::RepairNothing;
	}
	if (Inventory->CountOf(Shop->CurrencyItem) < Fee || (Fee > 0 && Inventory->RemoveItem(Shop->CurrencyItem, Fee) < Fee))
	{
		return GrimDialogueContexts::RepairNoMoney;
	}
	const int32 Repaired = Equipment->RepairAllWithoutMaterials();
	UE_LOG(LogGrimQuest, Display, TEXT("[Server] 대리 수리: %s 재료 몫 %d → %d %s"), *GetNameSafe(Inventory->GetOwner()), Repaired, Fee, *Shop->CurrencyItem.ToString());
	return GrimDialogueContexts::Repair;
}
