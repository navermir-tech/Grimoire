#pragma once

#include "CoreMinimal.h"
#include "Core/GrimInteractable.h"
#include "GameFramework/Actor.h"
#include "GrimBossLair.generated.h"

class UMaterialInterface;
class UStaticMesh;
class UStaticMeshComponent;
struct FGrimBossRow;

/**
 * 보스의 자리(던전이 열릴 때 한 번 — 이것이 있으면 다시 놓지 않는다). 복제되고, 표의 bTempArena 이면
 * 각 컴퓨터가 둥근 임시 방(바닥 · 벽 · 천장 · 기둥 · 등)과 유적 방 ↔ 임시 방을 잇는 빛의 문 둘을 만든다(R 의 방이 오기 전까지).
 * 빛의 문은 F 로 건넌다(서버가 옮긴다).
 */
UCLASS(NotPlaceable)
class GRIMOIRE_API AGrimBossLair : public AActor, public IGrimInteractable
{
	GENERATED_BODY()

public:
	AGrimBossLair();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	virtual bool GetInteractionOffer(const APawn* Pawn, FGrimInteractionOffer& OutOffer) const override;
	virtual bool Interact(APawn* Pawn, int32 Token) override;

	/** 서버: 스폰 직후(BeginPlay 전) */
	void InitLair(FName InBossId, const FVector& InDungeonOrigin);

	FName GetBossId() const { return BossId; }
	const FGrimBossRow* GetRow() const;

	/** 방 쪽 문 · 임시 방 쪽 문(서 있을 자리) */
	FVector GetRoomGate() const;
	FVector GetArenaGate() const;

	/** 임시 방 후처리 상자의 자동 노출 하한 · 상한(EV100, 상한 < 하한이면 상한은 손대지 않음). Build 와 Grim.Boss.Exposure */
	void SetArenaExposure(float MinEV, float MaxEV);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	UFUNCTION()
	void OnRep_Lair();

	UPROPERTY(ReplicatedUsing = OnRep_Lair)
	FName BossId;

	UPROPERTY(ReplicatedUsing = OnRep_Lair)
	FVector_NetQuantize DungeonOrigin;

private:
	void Build();
	UStaticMeshComponent* AddPiece(UStaticMesh* Mesh, UMaterialInterface* Material, const FVector& Location, const FRotator& Rotation, const FVector& Scale, bool bCollide);

	UPROPERTY(Transient)
	TArray<TObjectPtr<UActorComponent>> Pieces;

	bool bBuilt = false;
};
