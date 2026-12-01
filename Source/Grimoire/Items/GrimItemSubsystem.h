#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "GrimItemSubsystem.generated.h"

class AGrimItemPickup;
class APawn;
class APlayerState;
class UGrimInventoryComponent;

/**
 * 아이템 월드 서브시스템(서버). PlayerState 가 생기자마자 가방(UGrimInventoryComponent)을 붙인다 —
 * PlayerState 파일(Core)을 고치지 않으려고 런타임에(퀘스트 컴포넌트와 같은 방식). 세이브가 플레이어 몫을 읽기 전에 붙어 있어야
 * 가방도 되돌려진다(PlayerState 스폰 콜백에서 붙이므로 PostLogin 의 세이브 읽기보다 먼저).
 *
 * 저절로 줍기(Q151): 서버가 AutoPickupInterval 마다 플레이어 폰 × 등록된 픽업의 거리를 보고, 조건을 통과한 가장 가까운 사람 가방에 넣는다.
 * 틱 · 겹침 이벤트 없이 타이머 하나(플레이어 몇 × 픽업 수십 — 거리 비교만). 마스코트가 물어 오는 것도 CollectPickup 을 쓴다.
 * 사라짐(Q284): PickupExpireCheckInterval 마다 등록된 픽업의 사라질 게임 날을 지금 게임 날과 비교 — 지난 것을 없앤다(복제 객체가 쌓이지 않게).
 */
UCLASS()
class GRIMOIRE_API UGrimItemSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;

	/** 서버: PlayerState 에 가방이 없으면 붙인다 */
	UGrimInventoryComponent* EnsureInventory(APlayerState* PlayerState);

	/** 서버: 픽업이 BeginPlay · EndPlay 에 스스로 부른다 */
	void RegisterPickup(AGrimItemPickup* Pickup);
	void UnregisterPickup(AGrimItemPickup* Pickup);
	int32 GetRegisteredPickupCount() const { return Pickups.Num(); }

	/**
	 * 서버: 픽업을 Receiver(플레이어 폰) 가방에 넣을 수 있는 만큼 옮긴다(얻음 알림 · 퀘스트 이벤트 그대로). 넣은 개수.
	 * 거리 · 나이는 보지 않는다(부르는 쪽 — 저절로 줍기는 CanAutoCollect, 마스코트는 자기 거리). 우선권은 본다.
	 * 하나도 못 넣으면(가방 참) 그 픽업 · 그 사람에게 한 번만 「가방이 찼다」를 알리고 땅에 남긴다.
	 */
	int32 CollectPickup(AGrimItemPickup* Pickup, APawn* Receiver);

	/** 서버: 저절로 줍기 한 번(타이머 · 테스트). 옮긴 픽업 수 */
	int32 RunAutoPickup();

	/** 서버: NowDay(게임 날)에 사라질 때가 지난 픽업을 없앤다(Q284 — PickupExpireCheckInterval 타이머 · 테스트). 없앤 수 */
	int32 ExpireDuePickups(double NowDay);

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	bool IsServer() const;

	FDelegateHandle ActorSpawnedHandle;
	FTimerHandle AutoPickupTimer;
	FTimerHandle ExpireTimer;
	TArray<TWeakObjectPtr<AGrimItemPickup>> Pickups;
};
