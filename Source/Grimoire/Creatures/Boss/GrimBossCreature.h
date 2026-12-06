#pragma once

#include "CoreMinimal.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/Boss/GrimBossMath.h"
#include "Creatures/Boss/GrimBossTypes.h"
#include "ActiveGameplayEffectHandle.h"
#include "GrimBossCreature.generated.h"

class AGrimBossWeakSpot;
class UAnimSequence;
class UGrimBossBarWidget;
class UMaterialInstanceDynamic;
class USkeletalMeshComponent;
class UStaticMeshComponent;

/**
 * 보스 생물(docs/systems/ruin-guardian). 생물의 몸 · 체력 · 죽음 · 길들이기를 그대로 쓰고, 그 위에
 * - 서버: 상태(복제) · 잠든 동안 면역 · 약한 곳 장부 · 사람 수 체력,
 * - 각 컴퓨터: 상태에 맞는 동작 · 뿔 빛(MI_Unicorn 기본 값에 곱함) · 공격 빛 · 체력 막대.
 * 판단은 AGrimBossAIController(서버)가 한다.
 */
UCLASS()
class GRIMOIRE_API AGrimBossCreature : public AGrimCreature
{
	GENERATED_BODY()

public:
	AGrimBossCreature(const FObjectInitializer& ObjectInitializer);

	/** 서버: 보스 하나를 집 자리(발 위치)에 놓는다 */
	static AGrimBossCreature* SpawnBoss(UWorld* World, FName BossId, const FVector& FootLocation, float Yaw);

	virtual void Tick(float DeltaSeconds) override;
	virtual void ApplyElementalStimulus(const FGrimElementalStimulus& Stimulus, AActor* StimulusInstigator) override;

	FName GetBossId() const { return BossId; }
	const FGrimBossRow* GetRow() const;
	EGrimBossPhase GetPhase() const { return Phase; }
	int32 GetAttackIndex() const { return AttackIndex; }
	const FGrimBossAttack* GetAttack() const;
	bool IsEnraged() const { return bEnraged; }
	FVector GetAttackPoint() const { return AttackPoint; }
	FVector GetHome() const { return Home; }
	float GetHomeYaw() const { return HomeYaw; }
	/** 지금 상태에 들어선 뒤 지난 초(서버 시계 — 두 쪽이 같은 때를 그린다) */
	float GetPhaseElapsed() const;
	/** 뿔 가운데(월드) — 뼈가 있으면 뼈, 없으면 표의 어림 자리 */
	FVector GetHornLocation() const;

	// ── 서버 ──

	void SetPhase(EGrimBossPhase NewPhase, int32 NewAttackIndex = INDEX_NONE, const FVector& Point = FVector::ZeroVector);
	void SetEnraged(bool bInEnraged);
	/** 최대 체력을 정하고 가득 채운다 */
	void SetBossMaxHealth(float MaxHealth);
	/** 잠든 동안 피해 면역 */
	void SetSleepImmune(bool bImmune);
	/** 약한 곳 공이 받은 자극 — 피해의 자리를 「뿔」로 */
	void NotifyHornHit(const FGrimElementalStimulus& Stimulus, AActor* StimulusInstigator);
	/** 잠든 동안 맞았으면 true 를 한 번 돌려준다(AI 가 깨운다) */
	bool ConsumeWakeHit();
	AGrimBossWeakSpot* GetWeakSpot() const { return WeakSpot.Get(); }

	/** 서버: 시험 · 콘솔 — By 의 ASC 로 피해(속성 없음)를 주고 몸 · 뿔에 맞은 것으로 센다(마법 맞음과 같은 차례).
	 *  bNewSpell 이면 새 마법으로 친다(같은 프레임의 앞선 맞음과 묶지 않음). false 면 바로 앞의 맞음과 같은 마법 */
	void DebugHit(float Amount, AActor* By, bool bHorn, bool bNewSpell = true);

	/** 시험 · 덤프: 지금까지 약한 곳으로 더 준 피해 · 돌려준 피해 */
	float GetTotalBonus() const { return TotalBonus; }
	float GetTotalRefund() const { return TotalRefund; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UFUNCTION()
	void OnRep_Phase();

	/** 공격 예고 동안 방 안 플레이어 머리 위에 예고 고리(각 컴퓨터) */
	void ShowThreatRingsLocal();

	UPROPERTY(Replicated)
	FName BossId;

	UPROPERTY(ReplicatedUsing = OnRep_Phase)
	EGrimBossPhase Phase = EGrimBossPhase::Asleep;

	UPROPERTY(ReplicatedUsing = OnRep_Phase)
	int8 AttackIndex = INDEX_NONE;

	UPROPERTY(Replicated)
	float PhaseStartTime = 0.f;

	UPROPERTY(Replicated)
	bool bEnraged = false;

	UPROPERTY(Replicated)
	FVector_NetQuantize AttackPoint;

	/** 공격 빛(각 컴퓨터) */
	UPROPERTY(VisibleAnywhere, Category = "Boss")
	TObjectPtr<UStaticMeshComponent> BeamMesh;

	/** 땅의 붉은 예고(엔진 기본 판 + M_GrimBoss_Telegraph — 원 · 띠 · 부채꼴) */
	UPROPERTY(VisibleAnywhere, Category = "Boss")
	TObjectPtr<UStaticMeshComponent> TelegraphMesh;

	UPROPERTY(VisibleAnywhere, Category = "Boss")
	TObjectPtr<UStaticMeshComponent> StompPillar;

private:
	void HandleBossHealthChanged(const struct FOnAttributeChangeData& Data);
	void HandleDied(AGrimCreature* Creature, AActor* Killer);
	void HandleHit(AActor* StimulusInstigator, bool bHorn);
	void ApplyHealthAdjust(UAbilitySystemComponent* SourceASC, float Delta);

	// 겉모습(각 컴퓨터)
	USkeletalMeshComponent* FindRigBody() const;
	UAnimSequence* LoadAnim(FName Name);
	void TickAnimation(USkeletalMeshComponent* Rig);
	void TickGlow(USkeletalMeshComponent* Rig, float DeltaSeconds);
	void TickAttackFX(float DeltaSeconds);
	void TickBar();
	void SetFXMaterial(UStaticMeshComponent* FXMesh, float Glow, float Opacity);
	/** 땅의 예고를 놓는다. Shape 0 원 · 1 띠 · 2 부채꼴. Center = 원 가운데 · 띠 시작 · 부채꼴 꼭짓점(땅), Yaw = 띠 · 부채꼴이 보는 쪽 */
	void PlaceTelegraph(int32 Shape, const FVector& Center, float Yaw, float HalfX, float HalfY, float HalfAngleDeg, float Progress, float Fade);

	UPROPERTY(Transient)
	TMap<FName, TObjectPtr<UAnimSequence>> Anims;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> GlowMaterials;

	UPROPERTY(Transient)
	TMap<TObjectPtr<UStaticMeshComponent>, TObjectPtr<UMaterialInstanceDynamic>> FXMaterials;

	UPROPERTY(Transient)
	TObjectPtr<UGrimBossBarWidget> Bar;

	TWeakObjectPtr<AGrimBossWeakSpot> WeakSpot;
	FActiveGameplayEffectHandle SleepHandle;
	FDelegateHandle BossHealthHandle;
	FGrimBossHitLedger Ledger;
	FVector Home = FVector::ZeroVector;
	float HomeYaw = 0.f;
	bool bWakeHit = false;
	float TotalBonus = 0.f;
	float TotalRefund = 0.f;

	// 겉모습 상태
	FName PlayingAnim;
	float PlayedPhaseStart = -1.f;
	TArray<float> GlowBaseStrength;
	TArray<FLinearColor> GlowBaseTint;
	float GlowScaleNow = 1.f;
	float TiredBlendNow = 0.f;
	float WindupBlendNow = 0.f;
	/** 예고 재질을 못 실었다 — 프레임마다 다시 찾지 않는다(경고 한 번) */
	bool bTelegraphMaterialMissing = false;
	mutable TWeakObjectPtr<USkeletalMeshComponent> RigCache;
	TWeakObjectPtr<USkeletalMeshComponent> GlowRig;
	TWeakObjectPtr<USkeletalMeshComponent> TunedRig;
};
