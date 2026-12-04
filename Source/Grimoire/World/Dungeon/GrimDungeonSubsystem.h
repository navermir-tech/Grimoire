#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "World/Dungeon/GrimDungeonSettings.h"
#include "GrimDungeonSubsystem.generated.h"

class AGrimCandle;
class AGrimDungeonTicket;
class ULevelStreamingDynamic;

/**
 * 던전 하나를 바깥 월드 안에 띄우고 사람을 옮긴다 (docs/systems/dungeon). 서버에서만 일한다.
 * 던전 안에 있어야 할 까닭(표)이 없는데 던전 자리에 서 있는 폰은 입구로 되돌린다 — 안에서 저장하고 다시 켠 경우.
 */
UCLASS()
class GRIMOIRE_API UGrimDungeonSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

	void Enter(APlayerController* Player, EGrimDungeonPlace Place);
	void Leave(APlayerController* Player);
	/** 아무도 없으면 바로 내린다 */
	void Close();

	bool IsLevelVisible() const;
	bool IsLevelGone() const { return Level == nullptr; }
	AGrimDungeonTicket* FindTicket(const APlayerController* Player) const;
	int32 NumTickets() const { return Tickets.Num(); }
	/** 입구 — 설정 Entrance, 없으면 이름이 가장 앞선 PlayerStart. D 갈래가 던전 표의 자리로 바꾼다 */
	static FVector GetEntrance(const UWorld* World);

	/** 서버가 스폰한 양초 — 레벨에 놓인 양초와 견준다 */
	AGrimCandle* GetSpawnedCandle() const { return SpawnedCandle; }

	/** 던전 자리에 있는 문 · 상자 · 양초의 상태를 한 줄로(이 컴퓨터가 보는 그대로 — 양쪽을 견준다) */
	static FString DescribeState(const UWorld* World);

	/** 레벨을 띄운다. 서버와 클라이언트가 같은 InstanceName · 같은 자리를 써야 안의 액터가 이어진다 */
	static ULevelStreamingDynamic* LoadLevel(UWorld* World, const FString& InstanceName, const FVector& Origin);

private:
	void RescueStrays(UWorld& World);

	UPROPERTY(Transient)
	TObjectPtr<ULevelStreamingDynamic> Level;
	UPROPERTY(Transient)
	TArray<TObjectPtr<AGrimDungeonTicket>> Tickets;
	UPROPERTY(Transient)
	TObjectPtr<AGrimCandle> SpawnedCandle;

	FString InstanceName;
	FVector Origin = FVector::ZeroVector;
	int32 InstanceCount = 0;
	float EmptySeconds = 0.f;
};
