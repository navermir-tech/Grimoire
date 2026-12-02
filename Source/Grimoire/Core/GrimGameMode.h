#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GrimGameMode.generated.h"

/**
 * 그리모리 게임 모드(서버 전용). 싱글도 "혼자 있는 리슨 서버"로 같은 경로를 탄다.
 * 기본 폰 · 컨트롤러 클래스는 Character 시스템이 정한다.
 */
UCLASS()
class GRIMOIRE_API AGrimGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AGrimGameMode();

	/**
	 * 처음 나는 자리(Q230): 맵에 탑 방 PlayerStart(태그 TowerRoom1 ~ — UGrimSpawnSettings)가 있으면 다른 플레이어가 가장 적은 방
	 * (같으면 번호가 작은 방, 1 = 4층 「내 방」). 없으면 엔진 기본. 고른 자리는 컨트롤러의 StartSpot 으로 남아
	 * 부활(UGrimSurvivalComponent — 침대가 없을 때)은 ChooseRespawnStart 가 먼저 고른다.
	 */
	virtual AActor* ChoosePlayerStart_Implementation(AController* Player) override;

	/**
	 * 침대 없이 죽었을 때 부활 자리(Q242, 서버): 탑 방 PlayerStart(UGrimSpawnSettings::RespawnRoomNumbers — 비면 모두) 가운데
	 * 처음 깬 방과 같은 무리(RespawnGroupSize — 기숙사 1 ~ 4 · 5 ~ 8) 안에서 무작위.
	 * 탑 방이 없는 맵이거나 bRandomRespawnRoom 이 꺼져 있으면 FindPlayerStart(처음 깬 자리 — 엔진 StartSpot).
	 */
	AActor* ChooseRespawnStart(AController* Player);

	/** 이 플레이어가 처음 깬 탑 방 번호(모르면 0) — 부활 무리(기숙사)를 고를 때 */
	int32 GetFirstRoomNumber(const AController* Player) const;

private:
	/** 플레이어 열쇠(FGrimPlayerIdentity — 세이브와 같은 열쇠, 없으면 PlayerId) → 처음 깬 탑 방 번호. 이 세션 동안만(세이브하지 않는다) */
	TMap<FString, int32> FirstRoomByPlayer;

	static FString PlayerKey(const AController* Player);

	/** 맵의 탑 방 PlayerStart(태그 TowerRoom<번호>)와 그 고르기용 자료 — 같은 순서 */
	void GatherTowerRooms(TArray<class APlayerStart*>& OutStarts, TArray<struct FGrimTowerRoomStart>& OutRooms) const;
};
