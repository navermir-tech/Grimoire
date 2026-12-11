#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Subsystems/WorldSubsystem.h"
#include "GrimQuestWorldEvents.generated.h"

class AGrimCreature;
class AGrimHunter;
class UGrimQuestComponent;

/**
 * 퀘스트 위치 표지 — 표(야영지 · 던전 입구)로 정해진 자리에 각 컴퓨터가 따로 세우는 보이지 않는 액터(복제 안 함).
 * 태그 하나를 달아 퀘스트 위치 목표(ReachLocation, 서버)와 지도의 퀘스트 아이콘(각 화면)이 찾는다. 맵 파일을 고치지 않는다.
 */
UCLASS(NotPlaceable, Transient)
class GRIMOIRE_API AGrimQuestAnchor : public AActor
{
	GENERATED_BODY()

public:
	AGrimQuestAnchor();

	/** 이 컴퓨터에 표지 하나(태그 Tag). 같은 태그가 이미 있으면 그것을 돌려준다 */
	static AGrimQuestAnchor* SpawnLocal(UWorld* World, FName Tag, const FVector& Location);

	/** 땅을 찾았나(서버가 야영지를 펼 때 Z 를 땅에 맞춘다) */
	bool bGrounded = false;
};

/**
 * 퀘스트 세계 이벤트(M6 갈래 Q — docs/systems/tutorial#world-events). 다른 시스템 코드를 고치지 않고 듣는다:
 *  - 사냥꾼이 쓰러짐(AGrimHunter::OnAnyHunterDown) → Hunter.Defeated.<줄> 을 곁(QuestShareRadius)의 사람 모두와 마지막으로 친 사람에게.
 *  - 보스가 죽음(생물 「죽음」 델리게이트) → Boss.Defeated.<보스> 를 그 던전 안의 사람 모두(던전 밖이면 곁의 사람)에게.
 *  - 사람이 던전 안에 들어섬(서버가 1초마다 봄) → Dungeon.Entered.<던전> 을 그 사람에게(들어설 때마다 한 번).
 *  - 던전 입구마다 퀘스트 표지(태그 DungeonGate_<던전>, 각 컴퓨터).
 * 「참가자가 잡아도 함께 있는 사람의 목표가 오른다」 — 보상은 퀘스트가 끝날 때 한 번(이미 끝낸 퀘스트는 다시 시작되지 않는다).
 */
UCLASS()
class GRIMOIRE_API UGrimQuestWorldEvents : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;

	/**
	 * 서버: Location 에서 Radius 안에 폰이 있는 사람 모두 + Extra(폰 · 컨트롤러 · PlayerState — 멀리서 쏜 사람)에게 이벤트. 한 사람에 한 번. 알린 수
	 * 쓰러진 사람도 센다(함께 싸웠다).
	 */
	static int32 NotifyPlayersNear(UWorld* World, const FVector& Location, float Radius, FName EventId, const AActor* Extra = nullptr, const AActor* Extra2 = nullptr);

	/** 서버: 던전 안에 있는 사람 모두에게. 알린 수 */
	static int32 NotifyPlayersInDungeon(UWorld* World, FName EventId);

	/** 이벤트 이름 머리 + 이름 */
	static FName MakeEvent(const FString& Prefix, FName Name) { return FName(*(Prefix + Name.ToString())); }

	/** 서버: 지금 던전 들어섬을 살핀다(타이머 · 테스트) */
	void PollDungeonEntry();

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	void HandleHunterDown(AGrimHunter* Hunter, AActor* Killer);
	void HandleActorSpawned(AActor* Actor);
	void HandleBossDied(AGrimCreature* Creature, AActor* Killer);
	void SpawnGateAnchors(UWorld& World);

	FDelegateHandle HunterDownHandle;
	FDelegateHandle ActorSpawnedHandle;
	FTimerHandle PollTimer;
	/** 지난번에 던전 안이던 사람(컨트롤러) */
	TSet<TWeakObjectPtr<AController>> InsideLastPoll;
	/** 던전 표의 이름(처음 한 번 읽음) */
	TArray<FName> DungeonIds;
};
