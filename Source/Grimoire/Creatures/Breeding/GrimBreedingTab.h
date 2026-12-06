#pragma once

#include "CoreMinimal.h"
#include "Base/GrimBaseTabs.h"
#include "Creatures/Breeding/GrimBreedingMath.h"
#include "GrimBreedingTab.generated.h"

class AGrimBreedingPen;
class UTextBlock;
class UVerticalBox;

/**
 * 「번식장」 탭 — 번식장을 F 로 열었을 때. 풀어놓은 내 생물마다 한 줄, 두 마리를 눌러 고르면 넣을 수 있는지(까닭)를 바로 보여 준다.
 * 「넣기」 → 서버가 다시 판정한다(UGrimBreedingOrderComponent). 번식 중이면 남은 시간 · 「그만두기」.
 */
UCLASS()
class GRIMOIRE_API UGrimBreedingTab : public UGrimBaseTabBase
{
	GENERATED_BODY()

public:
	virtual FName GetTabId() const override;
	virtual FText GetLabel() const override;
	virtual int32 GetOrder() const override { return 46; }
	virtual bool IsAvailable() const override { return GetPen() != nullptr; }
	virtual UWidget* BuildContent(UWidgetTree* InTree) override;
	virtual void Refresh() override;

	/** 한 줄 글(테스트 · 덤프) — 「켈피 암 · 충성도 62 · 크기 1.02 · 돌연변이」 */
	static FString DescribeCandidate(const FGrimCreatureInstance& Instance, const FString& Name, bool bBusy);

	/** 지금 고른 두 마리로 판정(화면 · 콘솔 Grim.Breed.Pick) */
	EGrimBreedingBlock CheckSelection() const;

	/** 콘솔 · 테스트: 후보 순서대로 고르기 */
	void SelectIndex(int32 Index) { HandleClicked(Index); }

private:
	AGrimBreedingPen* GetPen() const;
	FString GetMyId() const;
	void HandleClicked(int32 Id);

	static constexpr int32 StartId = 10000;
	static constexpr int32 CancelId = 10001;

	struct FRow
	{
		FName SpeciesId;
		int32 Seed = 0;
		FGrimCreatureInstance Instance;
		bool bBusy = false;
	};
	TArray<FRow> Rows;
	/** 고른 두 마리(종 + 씨앗) */
	TArray<TPair<FName, int32>> Selected;

	/** 마지막으로 본 서버 알림과, 그때의 번식장 새끼 수(새끼가 나면 알림을 감춘다) */
	FString ShownMessage;
	int32 MessageChildCount = 0;

	UPROPERTY(Transient)
	TObjectPtr<UWidgetTree> Tree;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> StateText;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> ChildText;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> CheckText;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> MessageText;

	UPROPERTY(Transient)
	TObjectPtr<UVerticalBox> List;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTextBlock>> Labels;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UWidget>> Buttons;

	UPROPERTY(Transient)
	TObjectPtr<UWidget> StartButton;

	UPROPERTY(Transient)
	TObjectPtr<UWidget> CancelButton;
};
