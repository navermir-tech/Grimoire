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
	 * 부활(UGrimSurvivalComponent — 침대가 없을 때 FindPlayerStart)도 같은 방으로 간다.
	 */
	virtual AActor* ChoosePlayerStart_Implementation(AController* Player) override;
};
