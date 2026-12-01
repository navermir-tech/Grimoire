#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GrimCreatureSoundRing.generated.h"

class UStaticMeshComponent;
class UMaterialInstanceDynamic;

/**
 * 생물 소리(비명 · 노래 · 울음)가 닿는 범위를 보여 주는 소리 고리 — 점들이 가운데에서 반경까지 퍼지며 사라진다.
 * 각 기기가 자기 화면에만 띄운다(복제하지 않음 — 생물의 AI 상태 · 울음 수 복제로 같은 때 뜬다). 엔진 기본 구 + BasicShapeMaterial 색.
 */
UCLASS(NotPlaceable, Transient)
class GRIMOIRE_API AGrimCreatureSoundRing : public AActor
{
	GENERATED_BODY()

public:
	AGrimCreatureSoundRing();

	/** 이 기기에 고리 하나를 띄운다(데디케이티드 서버 · 그리지 않는 프로세스면 아무것도 안 함) */
	static AGrimCreatureSoundRing* Spawn(UWorld* World, const FVector& Center, float Radius, const FLinearColor& Color, float Seconds, int32 Dots, float Height = 30.f);

	virtual void Tick(float DeltaSeconds) override;

private:
	void Build(float InRadius, const FLinearColor& Color, float InSeconds, int32 Dots, float InHeight);

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> DotMeshes;

	float Radius = 400.f;
	float Seconds = 0.7f;
	float Height = 30.f;
	float Age = 0.f;
};
