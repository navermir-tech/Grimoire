#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "GrimBreedingSettings.generated.h"

/** 번식 수치(R15 · Q8 · Q161 — docs/systems/creatures 「번식」). 순수 계산 GrimBreedingMath 가 이것만 본다. */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimBreedingTuning
{
	GENERATED_BODY()

	/** 한 번 번식에 걸리는 실제 시간(Q8 — 20분). 서버가 켜져 있는 동안만 센다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breeding", meta = (ClampMin = "1", Units = "s"))
	float BreedSeconds = 1200.f;

	/** 전설 등급 종의 시간 배율(Q161 — 3배 = 60분) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breeding", meta = (ClampMin = "0.01"))
	float LegendaryTimeScale = 3.f;

	/** 둘 다 이 충성도 이상이어야 한다(스펙 — 50) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breeding", meta = (ClampMin = "0", ClampMax = "100"))
	float MinLoyalty = 50.f;

	/** 수컷일 확률(스펙 — 반반. 종의 MaleRatio 는 야생 굴림만) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breeding", meta = (ClampMin = "0", ClampMax = "1"))
	float MaleChance = 0.5f;

	/** 크기 = 부모 평균 ± 이 값(고르게) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breeding", meta = (ClampMin = "0"))
	float SizeSpread = 0.05f;

	/** 거대 부모 한 마리마다 새끼가 거대일 확률(스펙 「거대는 낮은 확률로 물림」 — 제안) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breeding", meta = (ClampMin = "0", ClampMax = "1"))
	float GiantInheritChancePerParent = 0.1f;

	/** 능력치: 이 확률로 부모 한쪽 값을 그대로, 아니면 두 값 사이(고르게) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breeding", meta = (ClampMin = "0", ClampMax = "1"))
	float StatPickParentChance = 0.5f;

	/** 돌연변이 확률(Q8 — 3 %) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breeding", meta = (ClampMin = "0", ClampMax = "1"))
	float MutantChance = 0.03f;

	/** 돌연변이 부모 한 마리마다 더하는 확률(Q8 「부모가 돌연변이면 ↑」 — 3 %) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breeding", meta = (ClampMin = "0", ClampMax = "1"))
	float MutantChancePerMutantParent = 0.03f;

	/** 새끼의 처음 충성도(길들인 직후와 같은 50) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breeding", meta = (ClampMin = "0", ClampMax = "100"))
	float ChildLoyalty = 50.f;

	/** 번식장이 거점 밖이면 이 반경 안의 상자에서 풀어놓은 생물을 고른다(거점 안이면 그 거점 전체) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breeding", meta = (ClampMin = "0", Units = "cm"))
	float CandidateRadius = 3000.f;

	/** 서버가 번식 시간을 세는 간격 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breeding", meta = (ClampMin = "0.1", Units = "s"))
	float TickSeconds = 1.f;

	/** 새끼를 보관함에 넣지 못했을 때 다시 해 보는 간격 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breeding", meta = (ClampMin = "0.5", Units = "s"))
	float DeliverRetrySeconds = 5.f;
};

/** 번식장 설정 — Config/DefaultGame.ini [/Script/Grimoire.GrimBreedingSettings] */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Breeding"))
class GRIMOIRE_API UGrimBreedingSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UGrimBreedingSettings* Get() { return GetDefault<UGrimBreedingSettings>(); }

	/** 지금 쓰는 수치 — 콘솔 grim.Breed.MutantChance(0 ~ 1, 개발 빌드)가 0 이상이면 돌연변이 확률을 그 값으로 덮는다(QA 「M5 완료」) */
	static FGrimBreedingTuning GetTuning();

	virtual FName GetCategoryName() const override { return TEXT("Grimoire"); }

	UPROPERTY(Config, EditAnywhere, Category = "Breeding")
	FGrimBreedingTuning Tuning;
};
