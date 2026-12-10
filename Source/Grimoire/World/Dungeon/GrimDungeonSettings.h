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

	/** 사냥꾼 표지의 셋째 태그가 Party 면 사람이 이 수 이상일 때만 선다 — 혼자면 그 적은 빠진다(Q-T4) */
	UPROPERTY(Config, EditAnywhere, Category = "Dungeon|Fights", meta = (ClampMin = "1"))
	int32 PartyPlayers = 2;

	/** 잠기는 싸움 방: 첫 사람이 들어선 뒤 이만큼(초) 기다렸다 잠근다 — 던전 안 사람이 모두 들어오면 바로 */
	UPROPERTY(Config, EditAnywhere, Category = "Dungeon|Fights", meta = (ClampMin = "0"))
	float ArenaLockGraceSeconds = 3.f;

	/** 잠긴 방 안에 서 있는 사람이 이만큼(초) 없으면 문을 다시 연다(모두 쓰러지거나 나감) */
	UPROPERTY(Config, EditAnywhere, Category = "Dungeon|Fights", meta = (ClampMin = "0"))
	float ArenaEmptyResetSeconds = 4.f;

	/** 떨어지면 최대 HP 의 이만큼을 잃는다(0 ~ 1) */
	UPROPERTY(Config, EditAnywhere, Category = "Dungeon|Fall", meta = (ClampMin = "0", ClampMax = "1"))
	float FallDamageFraction = 0.1f;
};
