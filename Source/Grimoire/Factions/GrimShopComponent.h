#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/GrimSaveTypes.h"
#include "Factions/GrimShopSettings.h"
#include "GrimShopComponent.generated.h"

DECLARE_MULTICAST_DELEGATE_OneParam(FGrimOnSalesLedgerChanged, class UGrimShopComponent* /*Shop*/);

/**
 * 사람마다 상점 장부(Q318 — 오늘 무엇을 몇 개 팔았나) — PlayerState 의 컴포넌트.
 *  - 서버가 들고(GrimTowerShop::TrySell 이 쓴다) 세이브에 남긴다(Player 「Shop.Sales」 v1). 게임 날짜가 바뀌면 처음으로.
 *  - 소유 클라이언트에는 상점 창을 열 때 · 팔 때 보낸다 — 퀘스트 컴포넌트(NPC 대화 길)의 클라이언트 RPC 로(이 컴포넌트는 복제하지 않는다 — 새 복제 객체 없음).
 *    창이 「지금 팔면 얼마」를 보여 주는 데 쓴다.
 */
UCLASS(ClassGroup = (Grimoire), meta = (BlueprintSpawnableComponent))
class GRIMOIRE_API UGrimShopComponent : public UActorComponent, public IGrimSaveParticipant
{
	GENERATED_BODY()

public:
	UGrimShopComponent();

	/** 액터(PlayerState · 폰 · 컨트롤러)의 장부 */
	static UGrimShopComponent* FindForActor(const AActor* Actor);

	/** 지금 게임 날짜(시간 서브시스템이 없으면 0) */
	int32 GetCurrentDay() const;

	/** 서버: 하나 판다(GrimTowerShop::TrySell) — 팔면 장부를 소유 클라이언트에 보낸다 */
	FName SellOne(FName ItemId, int32* OutPrice = nullptr);

	/** 서버: 장부를 소유 클라이언트에 보낸다(상점 창을 열 때) */
	void SendLedgerToOwner();

	/** 지금 하나 더 팔면 받을 값(서버 · 클라이언트 — 클라이언트는 받은 장부로) */
	int32 GetSellPriceNow(FName ItemId) const;

	const FGrimSalesLedger& GetLedger() const { return Ledger; }

	FGrimOnSalesLedgerChanged OnLedgerChanged;

	// IGrimSaveParticipant
	virtual EGrimSaveScope GetSaveScope() const override { return EGrimSaveScope::Player; }
	virtual FName GetSaveId() const override { return TEXT("Shop.Sales"); }
	virtual void WriteSaveData(FArchive& Ar) override;
	virtual void ReadSaveData(FArchive& Ar, int32 Version) override;

	/** 클라이언트: 서버가 보낸 장부(UGrimQuestComponent::Client_SalesLedger 가 부른다) */
	void ApplyLedgerFromServer(int32 Day, const TArray<FName>& Items, const TArray<int32>& Counts);

private:
	FGrimSalesLedger Ledger;
};
