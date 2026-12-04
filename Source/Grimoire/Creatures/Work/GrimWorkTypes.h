#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "GameplayTagContainer.h"
#include "NativeGameplayTags.h"
#include "GrimWorkTypes.generated.h"

class UGrimSpellDefinition;

GRIMOIRE_API DECLARE_LOG_CATEGORY_EXTERN(LogGrimWork, Log, All);

namespace GrimWorkTags
{
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Creature_Work_Watering);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Creature_Work_Ranching);
}

/** 일이 실제로 하는 것 */
UENUM()
enum class EGrimWorkTask : uint8
{
	/** 마른 밭에 속성 자극(물)을 준다 — 플레이어의 물 마법과 같은 길 */
	WaterPlot,
	/** 다 자란 작물을 거둬 저장고로 */
	HarvestPlot,
	/** 게임 하루에 한 번 Product 를 저장고에 낳는다 */
	Produce
};

/** 일 하나(Content/Grimoire/Data/CreatureWork.csv — 행 이름 = 일 ID) */
USTRUCT()
struct GRIMOIRE_API FGrimWorkRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = "Work")
	FText DisplayName;

	/** 종의 일 적성(UGrimCreatureSpecies::WorkTags)에 이것이 있어야 한다. 일하는 동안 생물에 붙어 모두에게 보인다 */
	UPROPERTY(EditAnywhere, Category = "Work")
	FGameplayTag WorkTag;

	UPROPERTY(EditAnywhere, Category = "Work")
	EGrimWorkTask Task = EGrimWorkTask::WaterPlot;

	/** 도착한 뒤 걸리는 시간(일 속도로 나눈다) */
	UPROPERTY(EditAnywhere, Category = "Work")
	float Seconds = 2.f;

	/** 대상에서 이만큼 안에 서면 일한다(수평) */
	UPROPERTY(EditAnywhere, Category = "Work")
	float Reach = 200.f;

	/** WaterPlot: 주는 속성 자극 */
	UPROPERTY(EditAnywhere, Category = "Work")
	FGameplayTag Element;

	UPROPERTY(EditAnywhere, Category = "Work")
	float Intensity = 1.f;

	/** 일하는 동안 대상에 1초마다 보이는 연출 — 이 마법이 맞았을 때와 같은 것(비면 없음) */
	UPROPERTY(EditAnywhere, Category = "Work")
	TSoftObjectPtr<UGrimSpellDefinition> Effect;

	/** Produce: 낳는 것 */
	UPROPERTY(EditAnywhere, Category = "Work")
	FName Product;

	UPROPERTY(EditAnywhere, Category = "Work")
	int32 ProductCount = 1;

	/** 돌연변이의 일 속도 배율 */
	UPROPERTY(EditAnywhere, Category = "Work")
	float MutantSpeed = 1.f;
};

struct GRIMOIRE_API FGrimWorkDefinition
{
	FName Id;
	FGrimWorkRow Row;
};

/** 생물 하나에게 끈 일 하나(거점 핵이 복제 · 저장). 목록에 없으면 켜져 있다 */
USTRUCT()
struct GRIMOIRE_API FGrimWorkOff
{
	GENERATED_BODY()

	UPROPERTY()
	FName SpeciesId;

	UPROPERTY()
	int32 Seed = 0;

	UPROPERTY()
	FName WorkId;

	bool operator==(const FGrimWorkOff& Other) const { return Seed == Other.Seed && SpeciesId == Other.SpeciesId && WorkId == Other.WorkId; }
};

/** 할 일 하나(작업 보드가 훑어 모은 것) */
struct FGrimWorkOffer
{
	FName WorkId;
	FGameplayTag WorkTag;
	FVector Location = FVector::ZeroVector;
	/** 다른 일꾼이 맡았다 */
	bool bTaken = false;
};

/** 일 고르기 · 저장(순수 — 테스트가 직접 부른다) */
namespace GrimWorkMath
{
	/** 이 생물이 맡을 일의 번호: 적성이 있고 · 꺼지지 않았고 · 아무도 안 맡은 것 가운데 가장 가까운 것. 없으면 INDEX_NONE */
	GRIMOIRE_API int32 PickOffer(const FVector& From, const FGameplayTagContainer& Aptitudes, FName SpeciesId, int32 Seed, TConstArrayView<FGrimWorkOff> Off, TConstArrayView<FGrimWorkOffer> Offers);

	/** 한 번 하는 데 걸리는 시간. 일 속도가 0 이면 일하지 않는다(음수) */
	GRIMOIRE_API float GetWorkSeconds(const FGrimWorkRow& Row, float SpeedScale, bool bMutant);

	GRIMOIRE_API bool SerializeOff(FArchive& Ar, TArray<FGrimWorkOff>& Off);
}
