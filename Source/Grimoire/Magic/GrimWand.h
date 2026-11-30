#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameplayTagContainer.h"
#include "GrimWand.generated.h"

class UStaticMeshComponent;

/**
 * 완드 (R01). 완드가 없으면 마법을 쓸 수 없다(Q4 제안).
 * 서버가 스폰해 폰의 손 소켓에 붙이고, 부착 · 소유는 복제된다.
 * 완드 종류는 이 클래스의 블루프린트 자식으로 만든다 — 보정값은 클래스 기본값이 데이터다.
 */
UCLASS(Blueprintable)
class GRIMOIRE_API AGrimWand : public AActor
{
	GENERATED_BODY()

public:
	AGrimWand();

	/** 투사체 · 광선이 나가는 곳(월드). */
	UFUNCTION(BlueprintPure, Category = "Grimoire|Wand")
	FTransform GetMuzzleTransform() const;

	/** 속성 위력 배율. 표에 없으면 1. */
	UFUNCTION(BlueprintPure, Category = "Grimoire|Wand")
	float GetElementPower(FGameplayTag Element) const;

	float GetManaEfficiency() const { return ManaEfficiency; }
	float GetCastSpeed() const { return CastSpeed; }

protected:
	/** 루트. 손 소켓에 그대로(Snap) 붙으므로 변환이 없다 — 회전 · 스케일은 아래 컴포넌트에 둔다. */
	UPROPERTY(VisibleAnywhere, Category = "Wand")
	TObjectPtr<USceneComponent> Root;

	/** 손 안에서 쥐는 자세. +X 가 완드 끝 방향. 완드 종류 · 캐릭터 뼈대가 바뀌면 블루프린트 자식에서 이 컴포넌트의 변환을 고친다. */
	UPROPERTY(VisibleAnywhere, Category = "Wand")
	TObjectPtr<USceneComponent> Grip;

	UPROPERTY(VisibleAnywhere, Category = "Wand")
	TObjectPtr<UStaticMeshComponent> Mesh;

	/** 투사체가 나가는 지점. 스케일된 메시가 아니라 Grip 아래에 둔다. */
	UPROPERTY(VisibleAnywhere, Category = "Wand")
	TObjectPtr<USceneComponent> Muzzle;

	/** 속성 친화: 속성별 위력 배율. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Wand", meta = (Categories = "Element"))
	TMap<FGameplayTag, float> ElementPower;

	/** 마나 절약 비율 (0~1). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Wand", meta = (ClampMin = "0", ClampMax = "1"))
	float ManaEfficiency = 0.f;

	/** 시전 속도 배율. 시전 시간이 있는 마법의 시전 시간을 나눈다 — 즉발 · 쿨다운엔 걸리지 않는다(Q166). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Wand", meta = (ClampMin = "0.1"))
	float CastSpeed = 1.f;
};
