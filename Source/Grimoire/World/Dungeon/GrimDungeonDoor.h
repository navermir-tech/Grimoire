#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameplayTagContainer.h"
#include "GrimDungeonDoor.generated.h"

class AGrimElementalObject;
class UGrimElementalStateComponent;
class UStaticMeshComponent;

/**
 * 조건이 차면 열리는 문 — Lamps 가 모두 켜지면 열리고, 그 뒤로는 꺼져도 열린 채다.
 * 다른 조건(적을 모두 물리침 등)은 서버에서 SetOpen 을 부른다. 열림은 서버가 정하고 복제한다.
 */
UCLASS()
class GRIMOIRE_API AGrimDungeonDoor : public AActor
{
	GENERATED_BODY()

public:
	AGrimDungeonDoor();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void Tick(float DeltaSeconds) override;

	/** 서버 */
	void SetOpen(bool bInOpen);
	bool IsOpen() const { return bOpen; }
	/** 0 = 닫힘 ~ 1 = 열림(움직이는 중이면 그 사이) */
	float GetOpenAlpha() const { return OpenAlpha; }

	/** 처음부터 열려 있다 — 잠기는 싸움 방의 드나드는 문(AGrimDungeonArena 가 닫았다 연다) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dungeon")
	bool bStartOpen = false;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> Body;

	/** 열리면 이만큼 움직인다(cm, 문의 방향 기준) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dungeon")
	FVector OpenOffset = FVector(0.f, 0.f, 260.f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dungeon", meta = (ClampMin = "0.05"))
	float OpenSeconds = 1.5f;

	/** 모두 켜야 열리는 등잔(같은 레벨의 것) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dungeon")
	TArray<TObjectPtr<AGrimElementalObject>> Lamps;

	UPROPERTY(ReplicatedUsing = OnRep_Open)
	bool bOpen = false;

	UFUNCTION()
	void OnRep_Open();

private:
	void HandleLampChanged(UGrimElementalStateComponent* Component, FGameplayTag StateTag, float OldIntensity, float NewIntensity);

	/** 0 = 닫힘, 1 = 열림 */
	float OpenAlpha = 0.f;
};
