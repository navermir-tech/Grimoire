#pragma once

#include "CoreMinimal.h"
#include "GameplayTagContainer.h"
#include "Items/GrimCookingPot.h"
#include "GrimCauldron.generated.h"

class UGrimElementalStateComponent;

/**
 * 연금 솥 (Q231 — 마법탑 연금실). 냄비(AGrimCookingPot)와 같은 규칙에 물 하나를 더한다.
 *  - 다가가 F: 가방에서 약초를 넣는다(레시피 Recipes.csv 의 Station = Cauldron). 가방으로 다 채워지는 레시피를 먼저 고른다.
 *  - **물**: 솥에 물 마법(아쿠엘 · 물 자극)을 맞히면 속성 상태 State.Wet 이 생기고, 그 세기가 CauldronFillMinWet 이상이면 물이 찬다
 *    (WaterCharges = CauldronBrewsPerFill). 물이 없으면 레시피가 맞고 불이 있어도 끓지 않는다(진행은 남는다).
 *  - **불 세기**: 솥 아래(PotHeatRadius)의 State.Burning 세기 — 냄비와 같다. 바람으로 키운 불은 빨리 달인다.
 *  - 다 달이면 재료와 물 한 번 몫이 사라지고 물약이 솥 앞에 픽업으로 놓인다 → 넣은 사람들에게 Alchemy.Completed.
 * 콜리전: 몸통이 투사체 · 물줄기를 막는다(물 마법이 솥에 닿게). 불은 아래 불씨(AGrimCampfire)를 옆에서 붙인다.
 * 세이브: World 「Cauldron.<이름>」 v1 = 냄비 형식 + int32 물 횟수.
 */
UCLASS()
class GRIMOIRE_API AGrimCauldron : public AGrimCookingPot
{
	GENERATED_BODY()

public:
	AGrimCauldron();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;

	// IGrimSaveParticipant
	virtual FName GetSaveId() const override;
	virtual void WriteSaveData(FArchive& Ar) override;
	virtual void ReadSaveData(FArchive& Ar, int32 Version) override;

	// AGrimCookingPot
	virtual FText GetStationName() const override;
	virtual FString GetBrewBlocker() const override;
	virtual FName GetIngredientsAddedEvent() const override;
	virtual FName GetCompletedEvent() const override;

	/** 물이 찼나(남은 달이기 횟수 > 0) */
	bool HasWater() const { return WaterCharges > 0; }
	int32 GetWaterCharges() const { return WaterCharges; }

	UGrimElementalStateComponent* GetElementalState() const { return ElementalState; }

	/** 서버: 물을 채운다(젖음 → 자동. 테스트 · 콘솔은 직접) */
	void FillWater();

protected:
	virtual bool CanBrew() const override { return HasWater(); }
	virtual void OnBrewCompleted() override;
	virtual void RefreshVisuals() override;

	/** 속성 상태(물 마법을 받는다). 재질 태그 없음 — 불이 붙지 않는다 */
	UPROPERTY(VisibleAnywhere, Category = "Cauldron")
	TObjectPtr<UGrimElementalStateComponent> ElementalState;

	/** 물만 찬 솥의 색 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pot|Visual")
	FLinearColor WaterColor = FLinearColor(0.2f, 0.45f, 0.85f);

	/** 남은 달이기 횟수(0 = 빈 솥) */
	UPROPERTY(ReplicatedUsing = OnRep_Contents)
	int32 WaterCharges = 0;

private:
	void HandleElementalChanged(UGrimElementalStateComponent* Component, FGameplayTag StateTag, float OldIntensity, float NewIntensity);
};
