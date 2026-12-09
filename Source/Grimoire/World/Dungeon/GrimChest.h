#pragma once

#include "CoreMinimal.h"
#include "Core/GrimInteractable.h"
#include "GameFramework/Actor.h"
#include "GrimChest.generated.h"

class UStaticMeshComponent;
struct FGrimChestItem;

/**
 * F 로 여는 보상 상자 — 던전 밖(폐허)에서도 쓴다. 무엇이 나오는지는 Chests.csv, 누가 언제 열었는지는 사람마다(UGrimDungeonRewardComponent).
 * 가방이 차서 못 넣은 것은 상자 앞에 떨어진다.
 */
UCLASS()
class GRIMOIRE_API AGrimChest : public AActor, public IGrimInteractable
{
	GENERATED_BODY()

public:
	AGrimChest();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	virtual bool GetInteractionOffer(const APawn* Pawn, FGrimInteractionOffer& OutOffer) const override;
	virtual bool Interact(APawn* Pawn, int32 Token) override;

	bool IsOpen() const { return bOpen; }

	/** 서버: 뚜껑만 여닫는다 */
	void SetOpen(bool bInOpen);

protected:
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void PostInitializeComponents() override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> Box;

	/** 뚜껑 경첩(몸통 윗면 뒤 모서리) — 피치만 돌려 연다. 뚜껑 · 자물쇠가 달려 있다(FGrimChestLook) */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USceneComponent> LidHinge;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> Lid;

	/** Chests.csv 행. 상자마다 자기 행을 쓴다 — 같은 행이면 하나를 열 때 같이 열린 것이 된다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dungeon")
	FName ChestId;

	UPROPERTY(ReplicatedUsing = OnRep_Open)
	bool bOpen = false;

	UFUNCTION()
	void OnRep_Open();

private:
	void Give(APawn* Pawn, const TArray<FGrimChestItem>& Items) const;

	FTimerHandle CloseTimer;
};
