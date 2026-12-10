#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "World/Dungeon/GrimDungeonTypes.h"
#include "GrimDungeonSubsystem.generated.h"

class AGrimDungeonTicket;
class AGrimDungeonRespawnPoint;
class ULevelStreamingDynamic;

/**
 * 던전을 바깥 월드 안(입구 아래)에 띄우고 사람을 옮긴다 (docs/systems/dungeon). 띄우고 옮기는 일은 서버에서만.
 * 입구 문은 Dungeons.csv 를 읽어 스폰한다. 서버 전체가 한 파티다 — 한 번에 던전 하나, 모두 같은 것을 본다.
 * 표 없이 던전 자리에 서 있는 폰은 입구로 되돌린다 — 안에서 저장하고 다시 켰거나 접속이 끊겼다 돌아온 경우.
 */
UCLASS()
class GRIMOIRE_API UGrimDungeonSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

	/** 이 맵의 던전 */
	const FGrimDungeonRow* FindDungeon(FName DungeonId) const { return Dungeons.Find(DungeonId); }
	/** 콘솔 · 점검용 */
	FName GetFirstDungeonId() const { return Dungeons.IsEmpty() ? NAME_None : Dungeons.CreateConstIterator()->Key; }
	/** 이 자리가 어느 던전 안인가(바깥이면 nullptr) */
	const FGrimDungeonRow* FindDungeonAt(const FVector& Location) const;
	/** 던전 안에 있는 액터인가 — 세이브에 남기지 않는다. 레벨에 놓인 것도, 안에서 스폰된 것도 */
	static bool IsInDungeon(const AActor* Actor);

	static TMap<FName, FGrimDungeonRow> LoadDungeons();
	static const FGrimChestRow* FindChest(FName ChestId);

	// ── 서버 ──

	/** 들여보내기 시작했으면 true */
	bool Enter(APlayerController* Player, FName DungeonId);
	bool Leave(APlayerController* Player);
	/** 아무도 없으면 바로 내린다 */
	void Close();

	bool IsLevelVisible() const;
	bool IsLevelGone() const { return Level == nullptr; }
	AGrimDungeonTicket* FindTicket(const APlayerController* Player) const;
	int32 NumTickets() const { return Tickets.Num(); }

	/** 던전 안의 문 · 상자 · 등잔 상태를 한 줄로(이 컴퓨터가 보는 그대로 — 양쪽을 견준다) */
	static FString DescribeState(const UWorld* World);

	/**
	 * 서버: 레벨의 사냥꾼 표지(태그 HunterSpawn · 종류(Hunters.csv 줄) · 선택 Party)마다 사냥꾼을 세운다. 집 = 표지 자리, 방향 = 표지 요.
	 * Party 표지는 사람이 PartyPlayers 이상일 때만. 세운 수를 돌려준다
	 */
	static int32 PlaceHunters(UWorld* World, ULevel* InLevel, int32 Players);
	/** 서버: 이 사람이 마지막으로 밟은 섬 입구(떨어짐 되돌리기) */
	void SetRespawnPoint(const AController* Controller, AGrimDungeonRespawnPoint* Point);
	AGrimDungeonRespawnPoint* GetRespawnPoint(const AController* Controller) const;

	/** 서버에 들어온 사람 수(파티 = 서버 전체) */
	static int32 CountPlayers(const UWorld* World);

	/** 레벨을 띄운다. 서버와 클라이언트가 같은 InstanceName · 같은 자리를 써야 안의 액터가 이어진다 */
	static ULevelStreamingDynamic* LoadLevel(UWorld* World, const FString& LevelPackage, const FString& InstanceName, const FVector& Origin);

private:
	AGrimDungeonTicket* GiveTicket(APlayerController* Player, const FGrimDungeonRow& Row, bool bWithLevel);
	void RescueStrays(UWorld& World);
	void HandleActorSpawned(AActor* Actor);

	TMap<FName, FGrimDungeonRow> Dungeons;

	UPROPERTY(Transient)
	TObjectPtr<ULevelStreamingDynamic> Level;
	UPROPERTY(Transient)
	TArray<TObjectPtr<AGrimDungeonTicket>> Tickets;

	FDelegateHandle ActorSpawnedHandle;
	/** 이번에 연 던전에 사냥꾼을 세웠나(내리면 다시) */
	bool bHuntersPlaced = false;
	TMap<TWeakObjectPtr<const AController>, TWeakObjectPtr<AGrimDungeonRespawnPoint>> RespawnPoints;
	FName OpenDungeonId;
	FString InstanceName;
	int32 InstanceCount = 0;
	float EmptySeconds = 0.f;
};
