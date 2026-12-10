#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GrimDungeonFlash.generated.h"

class UBoxComponent;

/**
 * 별문 연출(docs/systems/dungeon 「별문」). 상자를 지나는 사람의 화면만 하얗게 번졌다가 걷힌다 — 다른 세계로 넘어가는 느낌.
 * 걸어서 지나가는 것은 그대로(옮기지 않는다). 서버가 그 사람의 컴퓨터에 화면 페이드를 보낸다. 같은 사람은 Cooldown 동안 다시 안 번진다.
 */
UCLASS()
class GRIMOIRE_API AGrimDungeonFlash : public AActor
{
	GENERATED_BODY()

public:
	AGrimDungeonFlash();

	/** 하얗게 번지는 시간 · 걷히는 시간(초) */
	UPROPERTY(EditAnywhere, Category = "Flash", meta = (ClampMin = "0.05"))
	float InSeconds = 0.25f;

	UPROPERTY(EditAnywhere, Category = "Flash", meta = (ClampMin = "0.05"))
	float OutSeconds = 0.9f;

	UPROPERTY(EditAnywhere, Category = "Flash")
	FLinearColor Color = FLinearColor(1.f, 0.97f, 0.9f);

	/** 같은 사람이 다시 번지기까지(초) */
	UPROPERTY(EditAnywhere, Category = "Flash", meta = (ClampMin = "0"))
	float Cooldown = 3.f;

	/** 서버: 이 사람의 화면을 번지게 한다. 번졌으면 true(테스트도) */
	bool FlashFor(APawn* Pawn);

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, Category = "Flash")
	TObjectPtr<UBoxComponent> Area;

private:
	UFUNCTION()
	void HandleOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);

	TMap<TWeakObjectPtr<APlayerController>, double> LastFlash;
};
