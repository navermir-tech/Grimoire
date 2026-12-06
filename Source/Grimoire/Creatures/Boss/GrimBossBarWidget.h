#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "GrimBossBarWidget.generated.h"

class AGrimBossCreature;
class UProgressBar;
class UTextBlock;
class UVerticalBox;

/**
 * 보스 체력 막대(C++ 위젯 트리) — 화면 위쪽 가운데에 이름 · 칭호 + 넓은 막대. 깨어난 보스 가까이(설정 BarRadius)에서만 보인다.
 * 성나면 막대 색이 짙어진다. 보스가 각 컴퓨터에서 만들고 매 프레임 SetShown 으로 보이고 숨긴다(입력을 받지 않는다).
 */
UCLASS()
class GRIMOIRE_API UGrimBossBarWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	void SetBoss(AGrimBossCreature* InBoss);
	void SetShown(bool bShown);

	/** 막대에 쓸 비율(0~1) — 테스트도 쓴다 */
	static float ComputePercent(float Health, float MaxHealth);

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

private:
	void BuildTree();

	UPROPERTY(Transient)
	TObjectPtr<UVerticalBox> Column;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> NameText;

	UPROPERTY(Transient)
	TObjectPtr<UProgressBar> HealthBar;

	TWeakObjectPtr<AGrimBossCreature> Boss;
	bool bWantShown = false;
	float ShownPercent = 1.f;
};
