#pragma once

#include "CoreMinimal.h"
#include "Components/StaticMeshComponent.h"
#include "GrimNightSkyDome.generated.h"

class UMaterialInstanceDynamic;

/** 하늘 돔이 한 프레임에 받는 것(하늘 컨트롤러가 채운다) */
struct FGrimNightSkyFrame
{
	double TotalDays = 0.0;
	float DayRatio = 0.625f;
	/** 해가 뜨는 쪽 · 해 궤도의 꼭대기 쪽(단위 벡터) — 별도 같은 축으로 돈다 */
	FVector East = FVector::YAxisVector;
	FVector Up = FVector::ZAxisVector;
	/** 큰 달이 있는 쪽(달빛이 오는 쪽) */
	FVector MoonDirection = FVector::ZAxisVector;
	/** 0 낮 ~ 1 밤 */
	float NightBlend = 0.f;
	/** 날씨: 별이 보이는 정도 */
	float StarVisibility = 1.f;
	FVector ViewLocation = FVector::ZeroVector;
	float DeltaSeconds = 0.f;
};

/**
 * 밤하늘 돔(별 · 은하수 · 달 둘 · 오로라 — docs/systems/environment 「밤하늘」). 밤에 하늘이 갠 동안만 보인다.
 * AGrimSkyController 가 게임을 시작할 때 만든다(맵에 저장하지 않는다). 값은 UGrimEnvironmentSettings 「Night Sky」, 계산은 FGrimNightSkyMath.
 */
UCLASS(NotBlueprintable)
class GRIMOIRE_API UGrimNightSkyDome : public UStaticMeshComponent
{
	GENERATED_BODY()

public:
	UGrimNightSkyDome();

	/** 설정의 메시 · 재질을 읽어 온다(등록 전에 한 번) */
	void LoadAssets();

	void UpdateSky(const FGrimNightSkyFrame& Frame);

	/** 지금 하늘 한 줄(Grim.Sky.Status · 2 인 점검) */
	FString GetStatusText() const;

private:
	/** 선 곳의 하늘(배율 · 오로라)로 천천히 옮겨 간다. bSnap = 바로 */
	void UpdatePlace(const FGrimNightSkyFrame& Frame, bool bSnap);

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> NightMaterial;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> AuroraMaterial;

	float StarScale = 1.f;
	float MilkyWayScale = 1.f;
	/** 이곳의 오로라 세기(안 뜨는 밤 0) · 밤의 때까지 곱한 지금 세기 */
	float PlaceAurora = 0.f;
	float Aurora = 0.f;
	float PollRemaining = 0.f;
	FName PlaceZone;
	FName PlaceRegion;

	int32 NightNumber = 0;
	float MoonPhase = 0.f;
	float SecondMoonPhase = 0.f;
	FVector SecondMoonDirection = FVector::ZeroVector;
	float SkyTurn = 0.f;
};
