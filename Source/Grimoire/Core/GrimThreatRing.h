#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "GameFramework/Actor.h"
#include "Core/GrimAttackGuard.h"
#include "GrimThreatRing.generated.h"

class UMaterialInstanceDynamic;
class UStaticMeshComponent;

/** 받는 법 하나의 겉모습 */
USTRUCT(BlueprintType)
struct FGrimThreatRingStyle
{
	GENERATED_BODY()

	UPROPERTY(Config, EditAnywhere, Category = "Threat")
	FLinearColor Color = FLinearColor(1.f, 0.55f, 0.08f, 1.f);

	/** 처음(예고 시작) · 끝(맞는 때)의 고리 반지름 — 머리 둘레로 좁혀 들어오다 끝에 닿으면 맞는다 */
	UPROPERTY(Config, EditAnywhere, Category = "Threat", meta = (Units = "cm"))
	float StartRadius = 55.f;

	UPROPERTY(Config, EditAnywhere, Category = "Threat", meta = (Units = "cm"))
	float EndRadius = 24.f;

	/** 고리 굵기 — 처음 · 끝(끝으로 갈수록 가늘어져 「지금」을 알린다) */
	UPROPERTY(Config, EditAnywhere, Category = "Threat", meta = (Units = "cm"))
	float StartEdgeCm = 8.f;

	UPROPERTY(Config, EditAnywhere, Category = "Threat", meta = (Units = "cm"))
	float EndEdgeCm = 3.5f;

	/** 바깥에 한 겹 더(색을 못 가리는 사람도 모양으로 가른다) */
	UPROPERTY(Config, EditAnywhere, Category = "Threat")
	bool bDoubleRing = false;
};

/** 예고 고리 값 — 정본은 Config/DefaultGame.ini 의 [/Script/Grimoire.GrimThreatSettings] */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Threat Ring"))
class GRIMOIRE_API UGrimThreatSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UGrimThreatSettings* Get() { return GetDefault<UGrimThreatSettings>(); }
	const FGrimThreatRingStyle& GetStyle(EGrimAttackGuard Guard) const { return Guard == EGrimAttackGuard::Dodge ? Dodge : Blockable; }

	/** 그리는 재질(유적 수호자 예고와 같은 것 — 원 모양, 채움 없이 가장자리만) */
	UPROPERTY(Config, EditAnywhere, Category = "Threat")
	FSoftObjectPath Material = FSoftObjectPath(TEXT("/Game/Grimoire/Creatures/Boss/M_GrimBoss_Telegraph.M_GrimBoss_Telegraph"));

	UPROPERTY(Config, EditAnywhere, Category = "Threat")
	FGrimThreatRingStyle Blockable;

	UPROPERTY(Config, EditAnywhere, Category = "Threat")
	FGrimThreatRingStyle Dodge;

	/** 밝기 — 재질이 노출을 되돌려 1 ≈ 화면 흰 점(낮 · 어두운 방 같은 밝기) */
	UPROPERTY(Config, EditAnywhere, Category = "Threat")
	float Glow = 1.6f;

	UPROPERTY(Config, EditAnywhere, Category = "Threat")
	float EdgeOpacity = 0.9f;

	/** 고리 바깥의 어두운 테(밝은 하늘 · 효과 앞에서도 보이게) */
	UPROPERTY(Config, EditAnywhere, Category = "Threat")
	float OutlineOpacity = 0.5f;

	UPROPERTY(Config, EditAnywhere, Category = "Threat", meta = (Units = "cm"))
	float OutlineCm = 3.f;

	/** 두 겹일 때 바깥 고리가 안 고리보다 큰 만큼 */
	UPROPERTY(Config, EditAnywhere, Category = "Threat", meta = (Units = "cm"))
	float DoubleGapCm = 12.f;

	/** 고리 가운데 높이(몸 캡슐 꼭대기에서 — 음수면 아래. 머리 가운데쯤) */
	UPROPERTY(Config, EditAnywhere, Category = "Threat", meta = (Units = "cm"))
	float HeadLift = -12.f;

	/** 고리는 이 화면의 카메라를 마주 본다(가로 고리는 3인칭 카메라에서 머리 위 허공에 큰 타원으로 떴다 — 12-07 그림).
	 *  몸에 가려지지 않게 카메라 쪽으로 이만큼 당긴다 */
	UPROPERTY(Config, EditAnywhere, Category = "Threat", meta = (Units = "cm"))
	float TowardCameraCm = 35.f;

	/** 맞는 때가 지나고 남아 있는 시간(번쩍 · 사라짐) */
	UPROPERTY(Config, EditAnywhere, Category = "Threat", meta = (Units = "s"))
	float HoldSeconds = 0.15f;

	/** 플레이어가 아닌 대상(생물)에게도 그린다 */
	UPROPERTY(Config, EditAnywhere, Category = "Threat")
	bool bShowOnCreatures = false;
};

/**
 * 공격을 받을 대상의 머리 둘레 고리(각 화면 — 복제하지 않는다. 공격하는 쪽의 복제 상태로 각 컴퓨터가 띄운다). 그 화면의 카메라를 마주 본다.
 * 예고 시간 동안 좁혀 들어오고 가늘어지다, 끝에 닿는 때가 맞는 때다. 색과 겹 수가 받는 법을 가른다.
 */
UCLASS(NotPlaceable)
class GRIMOIRE_API AGrimThreatRing : public AActor
{
	GENERATED_BODY()

public:
	AGrimThreatRing();

	/** Target 의 머리 둘레에 고리를 띄운다. 같은 Source 가 같은 Target 에 띄운 앞 고리는 지운다. 그릴 수 없으면 nullptr */
	static AGrimThreatRing* Show(UWorld* World, AActor* Target, float Windup, EGrimAttackGuard Guard, const AActor* Source);

	/** Source 가 띄운 고리를 지운다(공격자가 쓰러짐 · 시전이 끊김). bOnlyPending 이면 아직 맞는 때에 닿지 않은 것만 */
	static void ClearFrom(UWorld* World, const AActor* Source, bool bOnlyPending = false);

	virtual void Tick(float DeltaSeconds) override;

	EGrimAttackGuard GetGuard() const { return Guard; }
	AActor* GetTarget() const { return Target.Get(); }

private:
	void Apply(UStaticMeshComponent* Mesh, UMaterialInstanceDynamic* Dynamic, float Radius, float EdgeCm, float Alpha) const;

	UPROPERTY(VisibleAnywhere, Category = "Threat")
	TObjectPtr<UStaticMeshComponent> Inner;

	UPROPERTY(VisibleAnywhere, Category = "Threat")
	TObjectPtr<UStaticMeshComponent> Outer;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> InnerMaterial;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> OuterMaterial;

	TWeakObjectPtr<AActor> Target;
	TWeakObjectPtr<const AActor> Source;
	EGrimAttackGuard Guard = EGrimAttackGuard::Blockable;
	float Windup = 0.8f;
	float Elapsed = 0.f;
};
