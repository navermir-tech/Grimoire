#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "GrimShopSettings.generated.h"

/** 상점 물건 하나의 값(솔) */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimShopPrice
{
	GENERATED_BODY()

	/** 아이템 표(Items.csv)의 ID */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shop")
	FName ItemId;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shop", meta = (ClampMin = "0"))
	int32 Price = 0;
};

/**
 * 마법탑 상점 — 정본은 Config/DefaultGame.ini 의 [/Script/Grimoire.GrimShopSettings].
 *  - 사기(Q317 · Q335): 서고지기(서비스 Shop — TowerNpcs.csv)가 파는 목록 = 스킬북 목록(Skillbooks.csv)에서 출처에 ShopSourceTag(TowerShop)가 든 책
 *    (값 PriceSol) + 책이 아닌 물건은 Prices(예: 기본 완드). 둘 다에 있으면 Prices 가 이긴다.
 *  - 팔기(Q318): 가방의 물건을 아이템 표 SellSol 값에 판다. 같은 물건을 하루(게임 날짜)에 많이 팔면 값이 내려간다(되팔기 돌리기 막기).
 * 화폐는 아이템 솔리두스(Q38, 아이템 표 Solidus).
 */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Shop"))
class GRIMOIRE_API UGrimShopSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UGrimShopSettings* Get() { return GetDefault<UGrimShopSettings>(); }

	virtual FName GetCategoryName() const override { return TEXT("Game"); }

	/** 값을 치르는 아이템(화폐) */
	UPROPERTY(Config, EditAnywhere, Category = "Shop")
	FName CurrencyItem = TEXT("Solidus");

	/** 책이 아닌 물건 · 스킬북 목록 값을 덮어쓸 물건 */
	UPROPERTY(Config, EditAnywhere, Category = "Shop")
	TArray<FGrimShopPrice> Prices;

	/** 스킬북 목록(Content 기준) — 출처 · 값(PriceSol)을 읽는다 */
	UPROPERTY(Config, EditAnywhere, Category = "Shop")
	FString SkillbookListCSV = TEXT("Grimoire/Data/Skillbooks.csv");

	/** 스킬북 목록 Sources 에 이 낱말이 든 책을 탑 서고(서고지기)가 판다 */
	UPROPERTY(Config, EditAnywhere, Category = "Shop")
	FString ShopSourceTag = TEXT("TowerShop");

	/** 마법탑 대리 수리(Q121): 수리 재료 1개 몫(최대 내구도 RepairFractionPerMaterial)마다 이만큼 솔. 재료는 받지 않는다 */
	UPROPERTY(Config, EditAnywhere, Category = "Shop", meta = (ClampMin = "0"))
	int32 RepairPricePerMaterial = 5;

	// ───── 팔기(Q318) ─────

	/** 같은 물건을 하루에 이만큼까지는 제값(SellSol)에 산다 */
	UPROPERTY(Config, EditAnywhere, Category = "Sell", meta = (ClampMin = "0"))
	int32 SellFullPriceCount = 10;

	/** 그 뒤 하나 팔 때마다 값이 이만큼(제값의 비율) 내려간다 */
	UPROPERTY(Config, EditAnywhere, Category = "Sell", meta = (ClampMin = "0", ClampMax = "1"))
	float SellDeclinePerItem = 0.1f;

	/** 가장 낮은 값(제값의 비율) — 값은 반올림, SellSol 이 있으면 적어도 1 솔 */
	UPROPERTY(Config, EditAnywhere, Category = "Sell", meta = (ClampMin = "0", ClampMax = "1"))
	float SellMinFactor = 0.25f;

	/** 덮어쓴 값(없으면 INDEX_NONE) — 상점 목록은 GrimTowerShop::FindPrice */
	int32 FindPrice(FName ItemId) const
	{
		const FGrimShopPrice* Row = Prices.FindByPredicate([ItemId](const FGrimShopPrice& P) { return P.ItemId == ItemId; });
		return Row ? Row->Price : INDEX_NONE;
	}
};

/** 하루 판 수(사람마다 — 서버가 들고 세이브에 남는다). Day = 게임 날짜(UGrimTimeOfDaySubsystem::GetDayIndex) */
struct GRIMOIRE_API FGrimSalesLedger
{
	int32 Day = -1;
	TMap<FName, int32> SoldToday;

	/** 날짜가 바뀌었으면 비운다 */
	void Roll(int32 InDay);
	int32 GetSold(FName ItemId, int32 InDay) const;
};

/** 상점 순수 계산(자동화 테스트 Grimoire.Shop.*) */
struct GRIMOIRE_API FGrimShopMath
{
	/** 오늘 이미 SoldBefore 개를 판 뒤 하나 더 팔 때 값. SellSol 0 이면 0 */
	static int32 GetSellPrice(int32 SellSol, int32 SoldBefore, int32 FullPriceCount, float DeclinePerItem, float MinFactor);

	/** 스킬북 목록 CSV(머리 줄 Name … Sources … PriceSol)에서 출처에 Tag 가 든 행 → (ID, 값). 머리 줄이 틀리면 false */
	static bool ParseSkillbookCatalog(const FString& CSV, const FString& Tag, TArray<FGrimShopPrice>& OutCatalog, TArray<FString>& OutProblems);
};

class UGrimInventoryComponent;

namespace GrimTowerShop
{
	/** 서고지기가 파는 목록(아이템 표에 있는 것만, 스킬북 목록 + Prices). 처음 한 번 읽어 둔다 */
	GRIMOIRE_API const TArray<FGrimShopPrice>& GetCatalog();
	GRIMOIRE_API void ResetCatalog();

	/** 상점 값(없으면 INDEX_NONE — 팔지 않는다) */
	GRIMOIRE_API int32 FindPrice(FName ItemId);

	/**
	 * 서버: 가방의 솔로 아이템 하나를 산다. 대사 맥락을 돌려준다 — Buy(샀다) · Buy.NoMoney · Buy.BagFull · Refused(팔지 않음).
	 * NPC 서비스 「Buy:<아이템 ID>」(UGrimQuestComponent::ExecuteService)가 부른다.
	 */
	GRIMOIRE_API FName TryBuy(UGrimInventoryComponent* Inventory, FName ItemId);

	/**
	 * 서버(Q318): 가방의 아이템 하나를 판다 — 값은 SellSol(하루 판 수로 내려감), 솔을 가방에 넣는다.
	 * 맥락 Sell(팔았다) · Sell.Refused(안 사는 물건) · Sell.None(가방에 없음) · Sell.BagFull(솔 넣을 자리가 없음). OutPrice = 받은 솔.
	 */
	GRIMOIRE_API FName TrySell(UGrimInventoryComponent* Inventory, FGrimSalesLedger& Ledger, int32 Day, FName ItemId, int32* OutPrice = nullptr);

	/**
	 * 서버: 대리 수리(Q121 — 레스티투오를 배우지 않은 사람). 입은 장비의 닳은 만큼(재료 몫 × RepairPricePerMaterial 솔)을 받고 고친다
	 * — 수리 횟수 · 최대치 −10% 는 작업대 수리와 같다. 대사 맥락 Repair · Repair.NoMoney · Repair.Nothing. OutFee = 받은(받을) 솔.
	 */
	GRIMOIRE_API FName TryRepair(UGrimInventoryComponent* Inventory, int32* OutFee = nullptr);
}
