#pragma once

#include "CoreMinimal.h"
#include "Base/GrimBaseStations.h"
#include "GrimEnchantTable.generated.h"

/**
 * 각인대(갈래 E — docs/systems/enchant) — 거점 시설. F = 「각인대」 탭: 입은 장비 하나를 올리고 후보 셋 중 하나를 고르면
 * 각인석 · 속성 재료 · 마나를 내고 인챈트가 붙는다. 판정은 서버(UGrimEquipmentComponent::Server_Enchant → GrimEnchantService).
 * 자체 상태가 없다(후보는 플레이어 씨앗 · 장비로 정해진다) — 세이브는 시설 공통(EnchantTable.<이름> + 구조).
 */
UCLASS()
class GRIMOIRE_API AGrimEnchantTable : public AGrimStationBase
{
	GENERATED_BODY()

public:
	AGrimEnchantTable();

	static const FName TabId;

	virtual FText GetInteractPrompt(const APawn* Pawn) const override;
	virtual FName GetStationTabId() const override { return TabId; }

protected:
	virtual void BeginPlay() override;
	virtual const TCHAR* GetSavePrefix() const override { return TEXT("EnchantTable"); }

	/** 받침 위에 펼친 책(색만 다른 상자) */
	UPROPERTY(VisibleAnywhere, Category = "Components")
	TObjectPtr<UStaticMeshComponent> Book;

	/** 책 위에 뜬 각인석(작은 상자) */
	UPROPERTY(VisibleAnywhere, Category = "Components")
	TObjectPtr<UStaticMeshComponent> Stone;
};
