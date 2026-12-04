#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "GrimDungeonTypes.generated.h"

/** Content/Grimoire/Data/Dungeons.csv 한 줄 — 맵 파일을 고치지 않고 입구를 놓는다(게임 중 스폰). */
USTRUCT()
struct GRIMOIRE_API FGrimDungeonRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = "Dungeon")
	FString Note;

	UPROPERTY(EditAnywhere, Category = "Dungeon")
	FText DisplayName;

	/** 입구가 있는 맵(L_OpenBeta) */
	UPROPERTY(EditAnywhere, Category = "Dungeon")
	FString Map;

	/** 던전 레벨의 패키지 경로. World Partition 이 아닌 레벨. 글자로만 가리키므로 쿡 맵 목록에 있어야 한다 */
	UPROPERTY(EditAnywhere, Category = "Dungeon")
	FString Level;

	/** 입구 문의 바닥(월드 cm)과 문이 보는 방향 */
	UPROPERTY(EditAnywhere, Category = "Dungeon")
	FVector Entrance = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, Category = "Dungeon")
	float Yaw = 0.f;

	/** 나오는 자리의 바닥(월드 cm) */
	UPROPERTY(EditAnywhere, Category = "Dungeon")
	FVector Exit = FVector::ZeroVector;

	/** 석판과 F 안내에 적는 권장 서클. 막지 않는다(Q402) */
	UPROPERTY(EditAnywhere, Category = "Dungeon")
	int32 RecommendedCircle = 1;
};

USTRUCT()
struct GRIMOIRE_API FGrimChestItem
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = "Chest")
	FName ItemId;

	UPROPERTY(EditAnywhere, Category = "Chest")
	int32 Min = 1;

	UPROPERTY(EditAnywhere, Category = "Chest")
	int32 Max = 1;
};

/** Content/Grimoire/Data/Chests.csv 한 줄 — 상자 하나의 내용. 보상은 사람마다 따로다. */
USTRUCT()
struct GRIMOIRE_API FGrimChestRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = "Chest")
	FString Note;

	/** 열 때마다 */
	UPROPERTY(EditAnywhere, Category = "Chest")
	TArray<FGrimChestItem> Items;

	/** 그 사람이 처음 열 때만 더(첫 승리의 책 — Q424) */
	UPROPERTY(EditAnywhere, Category = "Chest")
	TArray<FGrimChestItem> FirstItems;

	/** 다시 열리기까지 게임 날수. 0 이면 한 번뿐 */
	UPROPERTY(EditAnywhere, Category = "Chest")
	int32 ResetDays = 1;
};
