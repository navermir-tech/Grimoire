#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "GrimDungeonSettings.generated.h"

/** 던전 설정. 정본은 Config/DefaultGame.ini 의 [/Script/Grimoire.GrimDungeonSettings]. */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Dungeon"))
class GRIMOIRE_API UGrimDungeonSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	virtual FName GetCategoryName() const override { return TEXT("Grimoire"); }

	/** 던전 표 · 상자 표(Content 아래 경로) */
	UPROPERTY(Config, EditAnywhere, Category = "Dungeon")
	FString DungeonsCSV = TEXT("Grimoire/Data/Dungeons.csv");

	UPROPERTY(Config, EditAnywhere, Category = "Dungeon")
	FString ChestsCSV = TEXT("Grimoire/Data/Chests.csv");

	/** 입구에서 아래로 이만큼(cm)에 띄운다. 맵의 낙하 사망 높이(KillZ)보다 얕아야 한다 */
	UPROPERTY(Config, EditAnywhere, Category = "Dungeon", meta = (ClampMin = "50000"))
	double BelowDistance = 200000.0;

	/** 모두 나간 뒤 이만큼 지나면 내린다(초) */
	UPROPERTY(Config, EditAnywhere, Category = "Dungeon", meta = (ClampMin = "0"))
	float UnloadDelaySeconds = 30.f;

	/** 옮기기 전후로 화면을 어둡게 하는 시간(초) */
	UPROPERTY(Config, EditAnywhere, Category = "Dungeon", meta = (ClampMin = "0"))
	float FadeSeconds = 0.4f;

	/** 문 · 상자에 F 가 닿는 거리(cm) */
	UPROPERTY(Config, EditAnywhere, Category = "Dungeon", meta = (ClampMin = "50"))
	float InteractDistance = 250.f;

	/** 연 상자가 다시 닫힐 때까지(초) — 보상은 사람마다라 다른 사람도 연다 */
	UPROPERTY(Config, EditAnywhere, Category = "Dungeon", meta = (ClampMin = "0.5"))
	float ChestCloseSeconds = 5.f;
};
