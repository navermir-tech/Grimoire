#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "GrimWorkSettings.generated.h"

struct FGrimWorkDefinition;

/** 일꾼이 일할 자리까지 가는 길(P2 길 시험에서 정한 값 — docs/systems/creature-work) */
USTRUCT()
struct GRIMOIRE_API FGrimWorkPathTuning
{
	GENERATED_BODY()

	/** 길 격자 한 칸 */
	UPROPERTY(EditAnywhere, Category = "Path", meta = (ClampMin = "20", Units = "cm"))
	float CellSize = 50.f;

	/** 몸 둘레에 더 두는 틈 */
	UPROPERTY(EditAnywhere, Category = "Path", meta = (ClampMin = "0", Units = "cm"))
	float Clearance = 8.f;

	/** 작은 생물도 이보다 얇게는 보지 않는다(칸 사이의 얇은 벽을 놓치지 않게) */
	UPROPERTY(EditAnywhere, Category = "Path", meta = (ClampMin = "10", Units = "cm"))
	float MinRadius = 30.f;

	/** 한 프레임에 한 마리가 보는 칸 수 */
	UPROPERTY(EditAnywhere, Category = "Path", meta = (ClampMin = "1"))
	int32 NodesPerTick = 40;

	/** 이만큼 보고도 못 찾으면 곧장 간다 */
	UPROPERTY(EditAnywhere, Category = "Path", meta = (ClampMin = "10"))
	int32 MaxNodes = 6000;

	/** 시작점에서 이보다 멀리 돌아가지 않는다 */
	UPROPERTY(EditAnywhere, Category = "Path", meta = (ClampMin = "100", Units = "cm"))
	float Leash = 4000.f;

	/** 이 시간 동안 StuckDistance 도 못 움직이면 목표 옆으로 옮긴다 */
	UPROPERTY(EditAnywhere, Category = "Path", meta = (ClampMin = "0.5", Units = "s"))
	float StuckSeconds = 5.f;

	UPROPERTY(EditAnywhere, Category = "Path", meta = (ClampMin = "1", Units = "cm"))
	float StuckDistance = 60.f;
};

/** 일꾼 수치 — 정본은 Config/DefaultGame.ini 의 [/Script/Grimoire.GrimWorkSettings] */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Creature Work"))
class GRIMOIRE_API UGrimWorkSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UGrimWorkSettings* Get() { return GetDefault<UGrimWorkSettings>(); }

	virtual FName GetCategoryName() const override { return TEXT("Game"); }

	/** 일 표(Content 기준)를 한 번 읽어 둔다 */
	static const TArray<FGrimWorkDefinition>& GetWorks();
	static const FGrimWorkDefinition* FindWork(FName WorkId);

	UPROPERTY(Config, EditAnywhere, Category = "Tables")
	FString WorkCSV = TEXT("Grimoire/Data/CreatureWork.csv");

	/** 작업 보드가 거점을 훑는 간격 */
	UPROPERTY(Config, EditAnywhere, Category = "Board", meta = (ClampMin = "0.2", Units = "s"))
	float ScanSeconds = 2.f;

	/** 밭의 물기가 이만큼 아래로 남으면 물 줄 때다 */
	UPROPERTY(Config, EditAnywhere, Category = "Board", meta = (ClampMin = "0", Units = "s"))
	float WaterBelowSeconds = 60.f;

	/** 일을 마친 뒤 다음 일까지 쉬는 시간 */
	UPROPERTY(Config, EditAnywhere, Category = "Board", meta = (ClampMin = "0", Units = "s"))
	float RestSeconds = 2.f;

	/** 저장고에 이만큼 가까이 가면 짐을 다 나른 것 */
	UPROPERTY(Config, EditAnywhere, Category = "Board", meta = (ClampMin = "50", Units = "cm"))
	float ChestReach = 190.f;

	UPROPERTY(Config, EditAnywhere, Category = "Path")
	FGrimWorkPathTuning Path;
};
