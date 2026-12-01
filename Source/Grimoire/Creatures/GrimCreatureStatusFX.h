#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "GrimCreatureStatusFX.generated.h"

class APawn;
class UAbilitySystemComponent;
class UAudioComponent;
class USceneComponent;
class USoundMix;
class UStaticMeshComponent;

/** 혼란 효과 하나에서 읽은 비틀거림 값(Q302) */
struct FGrimConfusionInfo
{
	int32 Seed = 0;
	/** 효과가 걸린 뒤 초(서버 시작 시각 기준) */
	float Elapsed = 0.f;
	float Stagger = 0.f;
	float Period = 1.f;
	/** 이번 순간의 흔들림 입력(크기 0.35~1 × Stagger 전) */
	FVector2D Input = FVector2D::ZeroVector;
};

/**
 * 생물 소리 상태의 각 기기 겉모습 · 소리 · 입력(docs/systems/creatures 「혼란」).
 * - 모든 기기: 혼란(Status.Confused — Mixed 복제라 태그는 모두가 받는다)에 걸린 플레이어 몸을 숙이고 흔들며(임시 머리 감싸기) 머리 위로 점이 돈다.
 * - 걸린 본인(로컬 조종): 웅웅거림 + 모든 소리 먹먹하게(저역 통과 SoundMix), 그리고 비틀거림 입력 — 씨드 · 시작 시각이 효과 스펙에 있어
 *   서버 · 클라이언트가 같은 흔들림을 계산한다. 입력은 소유 기기가 더하므로 이동 예측 그대로(서버 보정 없음).
 * 복제를 늘리지 않는다(태그 · 효과 스펙만 쓴다). 데디케이티드 서버에는 만들지 않는다.
 */
UCLASS()
class GRIMOIRE_API UGrimCreatureStatusFXSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

	/** 이 ASC 에 걸린 혼란 효과(가장 늦게 끝나는 것)의 씨드 · 경과 · 흔들림. 없으면 false. ServerNow = 서버 월드 초 */
	static bool GetConfusion(const UAbilitySystemComponent* ASC, double ServerNow, FGrimConfusionInfo& Out);

	/** 시험 · 덤프: 로컬 플레이어에게 마지막으로 더한 흔들림 입력(세기 곱한 것) · 지금 먹먹함이 켜졌나 */
	FVector2D GetLastStaggerInput() const { return LastStaggerInput; }
	bool IsMuffled() const { return bMixPushed; }

private:
	struct FConfusedFX
	{
		TWeakObjectPtr<APawn> Pawn;
		TWeakObjectPtr<USceneComponent> Body;
		FRotator BodyBaseRotation = FRotator::ZeroRotator;
		TArray<TWeakObjectPtr<UStaticMeshComponent>> Dots;
		double StartTime = 0.0;
		int32 VisualSeed = 0;
	};

	void StartFX(APawn* Pawn, FConfusedFX& FX);
	void StopFX(FConfusedFX& FX);
	void TickFX(FConfusedFX& FX, double Now);
	void SetLocalMuffle(bool bOn);
	USoundMix* GetMuffleMix();

	TArray<FConfusedFX> Active;

	UPROPERTY(Transient)
	TObjectPtr<USoundMix> MuffleMix;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Hum;

	bool bMixPushed = false;
	int32 LastLoggedSeed = -1;
	FVector2D LastStaggerInput = FVector2D::ZeroVector;
};
