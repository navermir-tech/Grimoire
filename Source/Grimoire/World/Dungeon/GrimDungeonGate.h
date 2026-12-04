#pragma once

#include "CoreMinimal.h"
#include "Core/GrimInteractable.h"
#include "GameFramework/Actor.h"
#include "GrimDungeonGate.generated.h"

class UWidgetComponent;

/**
 * 던전을 드나드는 돌문. 바깥 것은 UGrimDungeonSubsystem 이 Dungeons.csv 를 읽어 스폰하고(F = 들어감, 석판에 권장 서클),
 * 던전 레벨에 놓인 것은 나가는 문이다(DungeonId 가 빈 문).
 */
UCLASS()
class GRIMOIRE_API AGrimDungeonGate : public AActor, public IGrimInteractable
{
	GENERATED_BODY()

public:
	AGrimDungeonGate();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	virtual bool GetInteractionOffer(const APawn* Pawn, FGrimInteractionOffer& OutOffer) const override;
	virtual bool Interact(APawn* Pawn, int32 Token) override;

	/** 서버: 스폰 마치기 전에 */
	void SetDungeonId(FName InDungeonId) { DungeonId = InDungeonId; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UWidgetComponent> Sign;

	UPROPERTY(Replicated)
	FName DungeonId;

private:
	/** 석판과 F 안내의 글 */
	FText GetTitle() const;
};
