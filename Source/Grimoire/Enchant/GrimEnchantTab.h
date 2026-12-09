#pragma once

#include "CoreMinimal.h"
#include "Base/GrimBaseTabs.h"
#include "Base/GrimBaseTypes.h"
#include "Enchant/GrimEnchantService.h"
#include "GrimEnchantTab.generated.h"

class AGrimEnchantTable;
class UGrimEquipmentComponent;
class UTextBlock;
class UVerticalBox;

/**
 * 「각인대」 탭 — 각인대를 F 로 열었을 때(docs/systems/enchant). 위: 올릴 장비(입은 장비 칸마다 단추), 가운데: 후보 셋(효과 · 묶음),
 * 아래: 값(각인석 · 재료 · 마나와 가방에 있는 수), 묶음 때문에 빠진 것(회색 한 줄), 서버 알림.
 * 후보는 복제된 장비 · 씨앗으로 서버와 같은 식으로 계산한다. 「새기기」 → Server_Enchant(서버가 다시 판정).
 */
UCLASS()
class GRIMOIRE_API UGrimEnchantTab : public UGrimBaseTabBase
{
	GENERATED_BODY()

public:
	virtual FName GetTabId() const override;
	virtual FText GetLabel() const override;
	virtual int32 GetOrder() const override { return 47; }
	virtual bool IsAvailable() const override { return GetTable() != nullptr; }
	virtual UWidget* BuildContent(UWidgetTree* InTree) override;
	virtual void Refresh() override;

	/** 콘솔 · 테스트: 장비 칸 고르기 · 후보 새기기(화면 단추와 같은 길) */
	void SelectSlot(EGrimEquipSlot Slot) { SelectedSlot = Slot; MarkDirty(); }
	void ClickCandidate(int32 Index) { HandleCandidate(Index); }

	/** 지금 화면이 보는 것(콘솔 Grim.Enchant.Check) */
	FGrimEnchantSlotView BuildCurrentView() const;

	/** 후보 한 줄 — 「불 증폭 Ⅰ — 불 마법 피해 +8 % 〔증폭 묶음 — 하나만〕」 */
	static FString DescribeCandidate(const FGrimEnchantCandidate& Candidate);

	/** 값 한 줄 — 「각인석 1(가방 3) · 마나풀 1(가방 0) · 마나 30(지금 80)」 */
	static FString DescribeCost(const FGrimEnchantCost& Cost, const TArray<FGrimItemInstance>& BagSlots, float Mana);

	/** 칸 이름(완드 · 머리 …) */
	static FText SlotName(EGrimEquipSlot Slot);

private:
	AGrimEnchantTable* GetTable() const;
	UGrimEquipmentComponent* GetEquipment() const;
	float GetMana() const;
	void HandleSlot(int32 Id);
	void HandleCandidate(int32 Index);

	EGrimEquipSlot SelectedSlot = EGrimEquipSlot::Wand;

	/** 화면에 그린 후보(클릭 때 같은 것을 보낸다) */
	FGrimEnchantSlotView ShownView;

	UPROPERTY(Transient)
	TObjectPtr<UWidgetTree> Tree;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> HeaderText;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> ItemText;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> CostText;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> ExcludedText;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> MessageText;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTextBlock>> SlotLabels;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UWidget>> SlotButtons;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTextBlock>> CandidateLabels;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UWidget>> CandidateButtons;
};
