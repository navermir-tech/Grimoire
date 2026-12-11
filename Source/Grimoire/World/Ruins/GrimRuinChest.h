#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "Engine/DeveloperSettings.h"
#include "Subsystems/WorldSubsystem.h"
#include "World/Dungeon/GrimChest.h"
#include "GrimRuinChest.generated.h"

GRIMOIRE_API DECLARE_LOG_CATEGORY_EXTERN(LogGrimRuins, Log, All);

/**
 * 폐허의 돌 상자(M6 갈래 Q — docs/systems/dungeon#ruin-chests). Content/Grimoire/Data/RuinChests.csv 한 줄 = 폐허 하나의 상자.
 * 무엇이 나오는지는 Chests.csv(ChestId 행 — 던전 상자와 같은 표 · 같은 「사람마다 하루 한 번 · 처음 한 번」), 자리는 이 표.
 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimRuinChestRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ruin")
	FString Note;

	/** 이 맵에서만(맵 짧은 이름) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ruin")
	FString Map;

	/** 흥미지점 이름(Scripts/Terrain/openbeta_layout.json 의 Pois) — 확인용 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ruin")
	FString Poi;

	/** Chests.csv 행 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ruin")
	FName ChestId;

	/** 상자 자리(월드 cm). Z 는 어림 — 서버가 땅(돌바닥이 있으면 그 위)을 찾아 놓는다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ruin")
	FVector Location = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ruin")
	float Yaw = 0.f;
};

UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Ruin Chests"))
class GRIMOIRE_API UGrimRuinChestSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UGrimRuinChestSettings* Get() { return GetDefault<UGrimRuinChestSettings>(); }

	virtual FName GetCategoryName() const override { return TEXT("Game"); }

	UPROPERTY(Config, EditAnywhere, Category = "Ruin")
	FString RuinChestsCSV = TEXT("Grimoire/Data/RuinChests.csv");

	/** 사람이 이 안(평면 거리)에 오면 상자를 놓는다 — 땅(월드 파티션)이 읽힌 뒤. 한 번 놓으면 그대로 */
	UPROPERTY(Config, EditAnywhere, Category = "Ruin", meta = (Units = "cm"))
	float PlaceRadius = 15000.f;

	UPROPERTY(Config, EditAnywhere, Category = "Ruin", meta = (ClampMin = "0.1", Units = "s"))
	float UpdateInterval = 1.f;

	/** 땅(랜드스케이프) 위 이 높이 안의 돌바닥 · 받침이 있으면 그 위에 놓는다 */
	UPROPERTY(Config, EditAnywhere, Category = "Ruin", meta = (Units = "cm"))
	float FloorSearchHeight = 150.f;
};

/** 표로 띄운 폐허 상자 — AGrimChest 그대로, 서버가 스폰 직전에 표의 행을 적는다 */
UCLASS(NotPlaceable)
class GRIMOIRE_API AGrimRuinChest : public AGrimChest
{
	GENERATED_BODY()

public:
	/** 서버: 상자 하나(행 · 자리 · 방향) */
	static AGrimRuinChest* SpawnRuinChest(UWorld* World, FName InChestId, const FVector& Location, float Yaw);

	FName GetChestId() const { return ChestId; }
};

/** 폐허 상자 하나의 실행 상태(서버) */
struct FGrimRuinChestRuntime
{
	FName Name;
	FGrimRuinChestRow Row;
	TWeakObjectPtr<AGrimRuinChest> Chest;
	bool bPlaced = false;
};

/**
 * 서버 월드 서브시스템: 이 맵의 RuinChests.csv 줄마다, 사람이 PlaceRadius 안에 오면 땅을 찾아 상자를 놓는다.
 * 상자는 세이브에 남지 않는다(다시 켜면 다시 놓음) — 누가 열었는지는 사람마다(UGrimDungeonRewardComponent, ChestId 로).
 */
UCLASS()
class GRIMOIRE_API UGrimRuinChestSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	static UGrimRuinChestSubsystem* Get(const UWorld* World);

	/** 표 읽기(테스트 · 로더 공용). 문제는 OutProblems */
	static bool LoadRows(const FString& CSV, TArray<TPair<FName, FGrimRuinChestRow>>& Out, TArray<FString>& OutProblems);

	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;

	/** 서버: 한 번 살핀다(타이머 · 콘솔) */
	void UpdateNow();

	/** 서버: 사람이 없어도 지금 놓는다(땅을 찾은 것만). 놓은 수 */
	int32 PlaceAll();

	const TArray<FGrimRuinChestRuntime>& GetChests() const { return Chests; }
	TArray<FString> Describe() const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	bool Place(FGrimRuinChestRuntime& Entry);
	bool FindChestFloor(const FVector& Around, FVector& OutFloor) const;

	TArray<FGrimRuinChestRuntime> Chests;
	FTimerHandle UpdateTimer;
};
