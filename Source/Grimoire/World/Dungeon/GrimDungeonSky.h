#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GrimDungeonSky.generated.h"

class UDirectionalLightComponent;
class USkyLightComponent;
class UExponentialHeightFogComponent;
class UPostProcessComponent;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;

/**
 * 던전 안에서만 켜지는 하늘(docs/systems/dungeon 「던전 하늘」). 던전 맵에 하나 놓는다.
 * 던전은 바깥 땅 아래 같은 월드라, 방향광 · 스카이라이트 · 높이 안개는 월드에 하나씩만 먹는다.
 * 그래서 이 컴퓨터의 사람이 던전 안에 있을 때만 이것을 켜고 바깥 하늘(AGrimSkyController)을 끈다 — 사람마다 따로.
 * 복제하지 않는다(레벨에 놓인 것이 컴퓨터마다 따로 있다). 값은 맵에서 고르는 데이터다.
 */
UCLASS()
class GRIMOIRE_API AGrimDungeonSky : public AActor
{
	GENERATED_BODY()

public:
	AGrimDungeonSky();

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;

	/** 이 컴퓨터의 화면을 던전 안(bInside) · 바깥으로 맞춘다 — 바깥 하늘과 던전 하늘을 맞바꾼다 */
	static void SetLocalInside(UWorld* World, bool bInside);

	/** 켜기 · 끄기(이 컴퓨터만) */
	void SetShown(bool bShow);
	bool IsShown() const { return bShown; }

	UDirectionalLightComponent* GetSun() const { return Sun; }
	USkyLightComponent* GetSkyLight() const { return SkyLight; }
	UExponentialHeightFogComponent* GetFog() const { return Fog; }
	UStaticMeshComponent* GetDome() const { return Dome; }
	UPostProcessComponent* GetPostProcess() const { return PostProcess; }

	// ── 해(방향광) ──

	/** 해 높이(도) — 낮을수록 저녁 */
	UPROPERTY(EditAnywhere, Category = "Dungeon Sky|Sun", meta = (ClampMin = "-10", ClampMax = "90"))
	float SunElevation = 14.f;

	/** 해가 오는 쪽(도, 월드 요) — 빛이 그쪽에서 이쪽으로 온다 */
	UPROPERTY(EditAnywhere, Category = "Dungeon Sky|Sun")
	float SunYaw = 200.f;

	/** 세기(lux) — 0 이면 해 없음 */
	UPROPERTY(EditAnywhere, Category = "Dungeon Sky|Sun", meta = (ClampMin = "0"))
	float SunIntensity = 4.f;

	UPROPERTY(EditAnywhere, Category = "Dungeon Sky|Sun")
	FLinearColor SunColor = FLinearColor(1.f, 0.72f, 0.42f);

	UPROPERTY(EditAnywhere, Category = "Dungeon Sky|Sun")
	bool bSunShadows = true;

	// ── 스카이라이트 ──

	/** 그늘을 채우는 하늘빛 세기 */
	UPROPERTY(EditAnywhere, Category = "Dungeon Sky|Sky Light", meta = (ClampMin = "0"))
	float SkyLightIntensity = 1.f;

	UPROPERTY(EditAnywhere, Category = "Dungeon Sky|Sky Light")
	FLinearColor SkyLightColor = FLinearColor(0.62f, 0.7f, 1.f);

	/** 아래 반구(구름 바다 쪽)의 빛 색 — 검정이면 아래에서 오는 빛 없음 */
	UPROPERTY(EditAnywhere, Category = "Dungeon Sky|Sky Light")
	FLinearColor LowerHemisphereColor = FLinearColor(0.08f, 0.07f, 0.1f);

	// ── 높이 안개(멀수록 옅어지는 섬) ──

	UPROPERTY(EditAnywhere, Category = "Dungeon Sky|Fog", meta = (ClampMin = "0", ClampMax = "0.5"))
	float FogDensity = 0.02f;

	/** 높이에 따라 옅어지는 정도 — 높을수록 아래(구름 바다)에 몰린다 */
	UPROPERTY(EditAnywhere, Category = "Dungeon Sky|Fog", meta = (ClampMin = "0.001", ClampMax = "2"))
	float FogHeightFalloff = 0.2f;

	/** 안개 높이 기준 — 액터 자리에서 위로(cm). 음수면 아래 */
	UPROPERTY(EditAnywhere, Category = "Dungeon Sky|Fog")
	float FogHeightOffset = -800.f;

	UPROPERTY(EditAnywhere, Category = "Dungeon Sky|Fog")
	FLinearColor FogColor = FLinearColor(0.32f, 0.3f, 0.45f);

	/** 이만큼(cm) 앞까지는 안개 없음 */
	UPROPERTY(EditAnywhere, Category = "Dungeon Sky|Fog", meta = (ClampMin = "0"))
	float FogStartDistance = 1500.f;

	// ── 하늘 돔(언릿 — 빛 계산 없음) ──

	/** 돔 반지름(cm). 바깥 땅(2 km 위)의 밑면 · 물건이 보이지 않게 그보다 작게 둔다 */
	UPROPERTY(EditAnywhere, Category = "Dungeon Sky|Dome", meta = (ClampMin = "1000", ClampMax = "150000"))
	float DomeRadius = 60000.f;

	/** 돔 재질 — 기본은 밤하늘의 오로라 재질 */
	UPROPERTY(EditAnywhere, Category = "Dungeon Sky|Dome")
	TSoftObjectPtr<UMaterialInterface> DomeMaterial;

	/** 오로라 세기(0 = 없음) */
	UPROPERTY(EditAnywhere, Category = "Dungeon Sky|Dome", meta = (ClampMin = "0", ClampMax = "4"))
	float Aurora = 1.f;

	/** 별 · 은하수 세기 */
	UPROPERTY(EditAnywhere, Category = "Dungeon Sky|Dome", meta = (ClampMin = "0", ClampMax = "4"))
	float Stars = 1.f;

	/** 하늘 공기 빛깔(재질의 AirColor — 바깥 밤하늘은 설정의 NightAirColor) */
	UPROPERTY(EditAnywhere, Category = "Dungeon Sky|Dome")
	FLinearColor AirColor = FLinearColor(0.12f, 0.13f, 0.2f);

	// ── 노출 ──

	/** 노출 보정(EV) — 밝은 하늘 아래 너무 어둡거나 밝으면 */
	UPROPERTY(EditAnywhere, Category = "Dungeon Sky|Exposure", meta = (ClampMin = "-4", ClampMax = "4"))
	float ExposureBias = 0.f;

private:
	/** 속성을 컴포넌트에 */
	void ApplyLook();
	/** 돔 재질 값(별 · 오로라 · 달) */
	void ApplyDomeLook();

	UPROPERTY(VisibleAnywhere, Category = "Dungeon Sky")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, Category = "Dungeon Sky")
	TObjectPtr<UDirectionalLightComponent> Sun;

	UPROPERTY(VisibleAnywhere, Category = "Dungeon Sky")
	TObjectPtr<USkyLightComponent> SkyLight;

	UPROPERTY(VisibleAnywhere, Category = "Dungeon Sky")
	TObjectPtr<UExponentialHeightFogComponent> Fog;

	UPROPERTY(VisibleAnywhere, Category = "Dungeon Sky")
	TObjectPtr<UStaticMeshComponent> Dome;

	UPROPERTY(VisibleAnywhere, Category = "Dungeon Sky")
	TObjectPtr<UPostProcessComponent> PostProcess;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> DomeMID;

	bool bShown = false;
};
