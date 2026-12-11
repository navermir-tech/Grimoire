#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameplayEffect.h"
#include "GrimDungeonFall.generated.h"

class UBoxComponent;
class UArrowComponent;
class AGrimDungeonDoor;

/**
 * 섬 입구 표지(docs/systems/dungeon 「떨어짐 되돌리기」). 상자에 들어선 사람의 「마지막 섬」이 된다.
 * 떨어지면 여기로(화살 방향을 보고) 돌아온다. 서버만 센다.
 */
UCLASS()
class GRIMOIRE_API AGrimDungeonRespawnPoint : public AActor
{
	GENERATED_BODY()

public:
	AGrimDungeonRespawnPoint();

	/** 돌아올 자리 · 방향 */
	FTransform GetReturnTransform() const;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, Category = "Respawn")
	TObjectPtr<UBoxComponent> Trigger;

	UPROPERTY(VisibleAnywhere, Category = "Respawn")
	TObjectPtr<UArrowComponent> Facing;

private:
	UFUNCTION()
	void HandleOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);
};

/**
 * 구름 바다(섬 아래 넓은 상자). 닿은 사람을 마지막으로 밟은 섬 입구로 옮기고 최대 HP 의 FallDamageFraction 을 깎는다(쓰러지지는 않게).
 * 길들인 생물은 주인 곁으로. 그 밖의 것(적)은 그대로 떨어진다(월드의 낙하 사망 높이). 서버만.
 */
UCLASS()
class GRIMOIRE_API AGrimDungeonFallVolume : public AActor
{
	GENERATED_BODY()

public:
	AGrimDungeonFallVolume();

	/** 서버: 이 폰을 되돌린다. 옮겼으면 true(테스트도 부른다) */
	static bool Recover(APawn* Pawn);

	/** 지금 잡는가 — ActiveWhileClosed 가 비었거나 그 문이 닫혀 있으면 */
	bool IsActive() const;

	/**
	 * 이 문이 닫힌 동안만 잡는다(비면 늘). 물 빠지기 전의 웅덩이(신전 물 섬): 수문이 닫힌 동안 빠지면 섬 입구로 되돌리고,
	 * 물이 빠져 수문이 열리면 걸어 내려가는 퍼즐 길이 된다(docs/systems/dungeon 「떨어짐 되돌리기」)
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fall")
	TObjectPtr<AGrimDungeonDoor> ActiveWhileClosed;

	UBoxComponent* GetArea() const { return Area; }

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, Category = "Fall")
	TObjectPtr<UBoxComponent> Area;

private:
	UFUNCTION()
	void HandleOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);
};

/** 떨어짐 피해 — HP 베이스에 SetByCaller(Dungeon.Fall)를 더한다(즉시) */
UCLASS()
class GRIMOIRE_API UGrimDungeonFallEffect : public UGameplayEffect
{
	GENERATED_BODY()

public:
	UGrimDungeonFallEffect();

	static const FName HealthMagnitudeName;
};
