#pragma once

#include "CoreMinimal.h"
#include "Base/GrimBaseTabs.h"
#include "GrimWorkTab.generated.h"

class AGrimCreature;
class UGrimWorkBoard;

/** 「일꾼」 탭 — 거점 핵을 F 로 열었을 때. 풀어놓은 생물의 일마다 한 줄, 누르면 켜고 끈다 */
UCLASS()
class GRIMOIRE_API UGrimWorkTab : public UGrimBaseTabBase
{
	GENERATED_BODY()

public:
	virtual FName GetTabId() const override { return TEXT("Work"); }
	virtual FText GetLabel() const override;
	virtual int32 GetOrder() const override { return 45; }
	virtual bool IsAvailable() const override { return GetBoard() != nullptr; }
	virtual UWidget* BuildContent(UWidgetTree* InTree) override;
	virtual void Refresh() override;

private:
	UGrimWorkBoard* GetBoard() const;
	void HandleClicked(int32 Index);

	struct FRow
	{
		TWeakObjectPtr<AGrimCreature> Creature;
		FName WorkId;
	};
	TArray<FRow> Rows;

	UPROPERTY(Transient)
	TObjectPtr<UWidgetTree> Tree;

	UPROPERTY(Transient)
	TObjectPtr<UVerticalBox> List;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> HelpText;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTextBlock>> Labels;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UWidget>> Buttons;
};
