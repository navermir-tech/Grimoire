#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "GrimSpawnSettings.generated.h"

/**
 * 처음 나는 자리(Q230 · Q234) — 정본은 Config/DefaultGame.ini 의 [/Script/Grimoire.GrimSpawnSettings].
 * 맵에 PlayerStartTag 가 <TowerRoomTagPrefix><번호>(TowerRoom1 ~ TowerRoom8)인 PlayerStart 가 있으면
 * AGrimGameMode::ChoosePlayerStart 가 그중 「다른 플레이어 폰이 OccupiedRadius 안에 가장 적은」 것을 고른다(같으면 번호가 작은 것 —
 * 1 = 4층 「내 방」). 없으면(L_Tower 의 이름 없는 PlayerStart 하나) 엔진 기본 고르기.
 * 침대 없이 죽으면(Q242) AGrimGameMode::ChooseRespawnStart 가 탑 방(RespawnRoomNumbers — 비면 모두) 가운데 무작위로 고른다.
 */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Spawn"))
class GRIMOIRE_API UGrimSpawnSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UGrimSpawnSettings* Get() { return GetDefault<UGrimSpawnSettings>(); }

	virtual FName GetCategoryName() const override { return TEXT("Game"); }

	/** 탑 방 PlayerStart 태그의 앞부분. 뒤에 1 부터 번호(대소문자 무시) */
	UPROPERTY(Config, EditAnywhere, Category = "Tower Rooms")
	FString TowerRoomTagPrefix = TEXT("TowerRoom");

	/** 이 거리 안에 다른 플레이어 폰이 있으면 그 방은 「차 있다」 */
	UPROPERTY(Config, EditAnywhere, Category = "Tower Rooms", meta = (ClampMin = "0", Units = "cm"))
	float OccupiedRadius = 400.f;

	/** 침대 없이 죽으면 탑 방 가운데 무작위로 부활한다(Q242). 끄면 처음 깬 방(엔진 StartSpot — FindPlayerStart) */
	UPROPERTY(Config, EditAnywhere, Category = "Respawn")
	bool bRandomRespawnRoom = true;

	/** 부활 후보 방 번호(태그 TowerRoom<번호>). 비면 맵의 탑 방 모두 — 지금 TowerRoom1 ~ 8 은 모두 4층 견습 방 */
	UPROPERTY(Config, EditAnywhere, Category = "Respawn")
	TArray<int32> RespawnRoomNumbers;
};

/** 탑 방 시작 자리 후보(순수 계산용) */
struct GRIMOIRE_API FGrimTowerRoomStart
{
	int32 Number = 0;
	FVector Location = FVector::ZeroVector;
};

/** 시작 자리 고르기 — 액터를 모른다(자동화 테스트 Grimoire.Core.Spawn.*) */
struct GRIMOIRE_API FGrimSpawnMath
{
	/** "TowerRoom3" → 3. 앞부분이 다르거나 뒤가 1 이상의 숫자가 아니면 false */
	static bool ParseRoomNumber(FName Tag, const FString& Prefix, int32& OutNumber);

	/** OccupiedRadius 안의 다른 폰이 가장 적은 방, 같으면 번호가 작은 방. Rooms 의 인덱스(비면 INDEX_NONE) */
	static int32 ChooseTowerRoom(const TArray<FGrimTowerRoomStart>& Rooms, const TArray<FVector>& OtherPawnLocations, float OccupiedRadius);

	/** 부활 방(Q242): AllowedNumbers(비면 모두)에 든 방 가운데 고르게 무작위. Rooms 의 인덱스(후보가 없으면 INDEX_NONE) */
	static int32 ChooseRespawnRoom(const TArray<FGrimTowerRoomStart>& Rooms, const TArray<int32>& AllowedNumbers, FRandomStream& Random);
};
