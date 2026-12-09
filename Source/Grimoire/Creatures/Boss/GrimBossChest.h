#pragma once

#include "CoreMinimal.h"
#include "Core/GrimInteractable.h"
#include "GameFramework/Actor.h"
#include "GrimBossChest.generated.h"

class UStaticMeshComponent;
struct FGrimChestItem;

/**
 * 수호자의 보상 상자 — 보스가 쓰러지면 풀린다. 나오는 것은 Chests.csv(OldRuin_Guardian), 누가 언제 열었는지는 사람마다(UGrimDungeonRewardComponent):
 * 처음 열면 FirstItems(쿠라 책 — 사람마다 한 번), 그리고 게임 하루에 한 번 Items(각인석). 규칙은 던전 상자(AGrimChest)와 같다.
 * AGrimChest 를 물려받지 않는 까닭: 던전 덤프(DescribeState)가 상자를 이름으로 견주는데, 스폰한 액터는 서버 · 클라이언트 이름이 다르다.
 */
UCLASS(NotPlaceable)
class GRIMOIRE_API AGrimBossChest : public AActor, public IGrimInteractable
{
	GENERATED_BODY()

public:
	AGrimBossChest();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	virtual bool GetInteractionOffer(const APawn* Pawn, FGrimInteractionOffer& OutOffer) const override;
	virtual bool Interact(APawn* Pawn, int32 Token) override;

	/** 서버: 스폰 직후 */
	void InitChest(FName InChestId) { ChestId = InChestId; }
	FName GetChestId() const { return ChestId; }

	bool IsLocked() const { return bLocked; }
	bool IsOpen() const { return bOpen; }

	/** 서버: 보스가 쓰러졌다 */
	void Unlock();
	/** 서버: 뚜껑만 여닫는다 */
	void SetOpen(bool bInOpen);

protected:
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void PostInitializeComponents() override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	UPROPERTY(VisibleAnywhere, Category = "Components")
	TObjectPtr<UStaticMeshComponent> Box;

	/** 뚜껑 경첩 — 피치만 돌려 연다(FGrimChestLook) */
	UPROPERTY(VisibleAnywhere, Category = "Components")
	TObjectPtr<USceneComponent> LidHinge;

	UPROPERTY(VisibleAnywhere, Category = "Components")
	TObjectPtr<UStaticMeshComponent> Lid;

	UPROPERTY(ReplicatedUsing = OnRep_State)
	bool bLocked = true;

	UPROPERTY(ReplicatedUsing = OnRep_State)
	bool bOpen = false;

	UFUNCTION()
	void OnRep_State();

private:
	void Give(APawn* Pawn, const TArray<FGrimChestItem>& Items) const;

	FName ChestId;
	FTimerHandle CloseTimer;
};
