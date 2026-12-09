#pragma once

#include "CoreMinimal.h"
#include "Core/GrimInteractable.h"
#include "GameFramework/Actor.h"
#include "GrimDungeonGate.generated.h"

class UBoxComponent;
class UStaticMeshComponent;
class UWidgetComponent;

/**
 * 던전을 드나드는 돌문. 바깥 것은 UGrimDungeonSubsystem 이 Dungeons.csv 를 읽어 스폰하고(F = 들어감, 곁의 비석에 이름 · 권장 서클을 새김),
 * 던전 레벨에 놓인 것은 나가는 문이다(DungeonId 가 빈 문 — 비석 없음, 다가가면 「밖으로 나가기」).
 * 생김새: 탑 키트 돌 문틀(SM_TowerIn_DoorFrame200) + 뒤로 2 m 남짓 들어가는 돌 통로(안쪽 끝은 어둠) — docs/systems/dungeon.md 「상자 · 문 생김새」.
 * 원점 = 문 앞 바닥, 앞 = +X.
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
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> Frame;

	/** 문 구멍을 막는 보이지 않는 판(폰만) — 어두운 통로로 걸어 들어가지 않게 */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UBoxComponent> Blocker;

	/** 들어가는 문만: 문 곁 비석과 거기 새긴 글(이름 · 권장 서클) */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> Stele;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UWidgetComponent> Sign;

	UPROPERTY(Replicated)
	FName DungeonId;

private:
	/** F 안내의 글 */
	FText GetTitle() const;

	/** 들어가는 문이면 비석 · 글을 보이고, 나가는 문이면 숨긴다 */
	void ApplyKind();
};
