#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "GrimHunterSpeechWidget.generated.h"

class UBorder;
class UTextBlock;

/** 사냥꾼 말풍선 — 소리 없이 머리 위에 한 줄(docs/systems/openbeta-plan 「대신 쓸 것」). 위젯 트리는 C++ 로 짠다. */
UCLASS()
class GRIMOIRE_API UGrimHunterSpeechWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	void SetLine(const FText& Line);

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;

	UPROPERTY(Transient)
	TObjectPtr<UBorder> Box;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> Text;

	FText PendingLine;
};
