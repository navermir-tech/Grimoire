#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/GrimSaveTypes.h"
#include "GrimDungeonRewardComponent.generated.h"

class APlayerState;

/**
 * 사람마다 상자를 마지막으로 연 게임 날(서버에만 있다) — UGrimDungeonSubsystem 이 PlayerState 에 붙인다.
 * 줄이 있으면 첫 보상(첫 승리의 책)은 이미 받은 것이다. 세이브: Player 「Dungeon.Rewards」 v1.
 */
UCLASS(ClassGroup = (Grimoire))
class GRIMOIRE_API UGrimDungeonRewardComponent : public UActorComponent, public IGrimSaveParticipant
{
	GENERATED_BODY()

public:
	/** 서버: 있으면 그것, 없으면 새로 붙인다 */
	static UGrimDungeonRewardComponent* Ensure(APlayerState* PlayerState);

	virtual EGrimSaveScope GetSaveScope() const override { return EGrimSaveScope::Player; }
	virtual FName GetSaveId() const override { return TEXT("Dungeon.Rewards"); }
	virtual void WriteSaveData(FArchive& Ar) override;
	virtual void ReadSaveData(FArchive& Ar, int32 Version) override;

	/** 상자(Chests.csv 행) → 마지막으로 연 게임 날 */
	TMap<FName, int32> OpenedDays;
};
