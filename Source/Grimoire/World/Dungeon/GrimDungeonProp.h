#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GrimDungeonProp.generated.h"

class UStaticMeshComponent;

/** 던전 시험(P1)의 문 · 상자 뚜껑 — 열리면 OpenOffset 만큼 움직인다. 열림은 서버가 정하고 복제한다. */
UCLASS()
class GRIMOIRE_API AGrimDungeonProp : public AActor
{
	GENERATED_BODY()

public:
	AGrimDungeonProp();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** 서버 */
	void SetOpen(bool bInOpen);
	bool IsOpen() const { return bOpen; }

protected:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> Body;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dungeon")
	FVector OpenOffset = FVector(0.f, 0.f, 260.f);

	UPROPERTY(ReplicatedUsing = OnRep_Open)
	bool bOpen = false;

	UFUNCTION()
	void OnRep_Open();
};
