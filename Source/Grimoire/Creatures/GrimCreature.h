#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "AbilitySystemInterface.h"
#include "GameplayAbilitySpecHandle.h"
#include "Core/GrimElementalTypes.h"
#include "Core/GrimTargetingTypes.h"
#include "Creatures/GrimCreatureTypes.h"
#include "Creatures/GrimCreatureMath.h"
#include "GrimCreature.generated.h"

class UGrimAbilitySystemComponent;
class UGrimVitalAttributeSet;
class UGrimElementalStateComponent;
class UGrimCreatureSpecies;
class AGrimHabitatVolume;
class UStaticMeshComponent;
class USkeletalMeshComponent;
class UPrimitiveComponent;
class UMaterialInstanceDynamic;
class UGrimCreatureTamingComponent;
class UGrimMountComponent;
class UGrimCombatStateComponent;
struct FOnAttributeChangeData;

DECLARE_MULTICAST_DELEGATE_TwoParams(FGrimCreatureDiedNative, AGrimCreature* /*Creature*/, AActor* /*Killer*/);
DECLARE_MULTICAST_DELEGATE_FourParams(FGrimCreatureLootNative, AGrimCreature* /*Creature*/, FName /*ItemId*/, int32 /*Count*/, FVector /*Location*/);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FGrimCreatureDiedSignature, AGrimCreature*, Creature, AActor*, Killer);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_FourParams(FGrimCreatureLootSignature, AGrimCreature*, Creature, FName, ItemId, int32, Count, FVector, Location);

/**
 * 마법 생물 폰(R02 · R14 · R23 · R35). 서버 권위 — 개체 굴림 · 피해 · 죽음 · 전리품 · AI 판단은 서버만.
 * - 자체 ASC(Minimal 복제) + UGrimVitalAttributeSet(체력) + 루즈 태그 Element.<주> · Element.<부> · SubElement.<부>(Q35 주 · 부 구분).
 * - 속성 상태: UGrimElementalStateComponent 재사용(재질 = 두 속성 몫, 설정 ElementMaterials). 자극은 이 액터가 받아 넘긴다.
 * - 조준: 종류 Creature(공격적 종이면 Enemy). 죽음 · 그림자 걸음 중엔 조준 안 됨.
 * - 모양: 엔진 기본 도형 부위(종 정의 BodyParts)를 각 기기가 개체 기록으로 만든다. 색 = 부위마다 다이내믹 머티리얼 Color.
 * - 길들이기 · 충성도는 UGrimCreatureTamingComponent, 탑승은 UGrimMountComponent(갈래 T). 길들인 생물은 체력 0 이면 죽지 않고 쓰러진다.
 */
UCLASS()
class GRIMOIRE_API AGrimCreature : public ACharacter, public IAbilitySystemInterface, public IGrimTargetable, public IGrimElementalReceiver
{
	GENERATED_BODY()

public:
	AGrimCreature(const FObjectInitializer& ObjectInitializer);

	/** 서버: 종 · 개체로 생물 하나를 놓는다(바닥 높이는 부르는 쪽이 맞춘다 — Location = 발 위치) */
	static AGrimCreature* SpawnCreature(UWorld* World, UGrimCreatureSpecies* Species, const FGrimCreatureInstance& Instance, const FVector& FootLocation, float Yaw, float HealthRatio = 1.f, AGrimHabitatVolume* Habitat = nullptr, int32 HerdId = 0);

	/** 서버: 스폰 직후 · BeginPlay 전(SpawnActorDeferred 사이)에 부른다 */
	void InitCreature(UGrimCreatureSpecies* InSpecies, const FGrimCreatureInstance& InInstance, float InHealthRatio, AGrimHabitatVolume* InHabitat, int32 InHerdId);

	// IAbilitySystemInterface
	virtual UAbilitySystemComponent* GetAbilitySystemComponent() const override;

	// IGrimTargetable
	virtual FVector GetTargetPoint() const override;
	virtual EGrimTargetKind GetTargetKind() const override;
	virtual bool CanBeTargetedBy(const AActor* Requester) const override;

	// IGrimElementalReceiver — 상태 컴포넌트로 넘기고, 빛 자극이면 그림자 걸음을 풀고, 마법이면 쏜 이에게 화난다
	virtual void ApplyElementalStimulus(const FGrimElementalStimulus& Stimulus, AActor* StimulusInstigator) override;
	virtual float GetElementalStateIntensity(const FGameplayTag& StateTag) const override;

	UGrimCreatureSpecies* GetSpecies() const { return Species; }
	const FGrimCreatureInstance& GetInstance() const { return Instance; }
	const FGrimCreatureDeath& GetDeath() const { return Death; }
	EGrimCreatureAIState GetAIState() const { return AIState; }
	UGrimElementalStateComponent* GetElementalState() const { return ElementalState; }
	AGrimHabitatVolume* GetHabitat() const { return Habitat.Get(); }
	int32 GetHerdId() const { return HerdId; }
	FVector GetHomeLocation() const { return HomeLocation; }

	UFUNCTION(BlueprintPure, Category = "Grimoire|Creature")
	bool IsDead() const { return Death.bDead; }

	UFUNCTION(BlueprintPure, Category = "Grimoire|Creature")
	bool IsShadowHidden() const { return bShadowHidden; }

	UFUNCTION(BlueprintPure, Category = "Grimoire|Creature")
	float GetHealth() const;

	UFUNCTION(BlueprintPure, Category = "Grimoire|Creature")
	float GetMaxHealth() const;

	UFUNCTION(BlueprintPure, Category = "Grimoire|Creature")
	float GetHealthRatio() const;

	/** 종 기질(AI 판단 입력) */
	FGrimCreatureTemperamentInfo GetTemperamentInfo() const;

	// ── 서버: AI 가 부른다 ──

	void SetAIState(EGrimCreatureAIState NewState);
	void SetRunning(bool bRun);

	/** 지금 쓸 수 있는 공격 중 하나로 대상을 친다(거리 · 쿨다운 확인). 쳤으면 true */
	bool TryAttack(AActor* Target);

	/** 사거리(가장 긴 공격) */
	float GetMaxAttackRange() const;

	/** 지금 다가갈 거리: 준비된 공격 중 가장 긴 사거리, 준비된 것이 없으면 가장 짧은 사거리(붙어서 기다린다) */
	float GetReadyAttackRange() const;

	/** 대상 캡슐 겉면까지 거리 */
	float GetSurfaceDistanceTo(const AActor* Other) const;

	/** 어빌리티가 친다 — 이번 공격의 대상 */
	AActor* GetPendingAttackTarget() const { return PendingAttackTarget.Get(); }

	/** 최근 때린 상대(기억 시간 안이면) */
	AActor* GetProvoker() const;

	void StartShadowStep();
	void EndShadowStep(bool bStartCooldown);
	bool CanShadowStep() const;

	/** 서버: 디버그 · 시험 — Source ASC(없으면 자기 ASC)로 마법 피해 GE 를 준다 */
	void ApplyDebugDamage(float Amount, const FGameplayTag& Element, UAbilitySystemComponent* SourceASC);

	/** 서버: 즉시 죽인다(디버그) */
	void DebugKill(AActor* Killer);

	/** 서버: 접기 전 기록(위치 · 체력 비율 포함) */
	FGrimFoldedCreature MakeFoldedRecord() const;

	/** 죽음 · 전리품(서버). 갈래 I 의 줍기 아이템은 OnLootDropped 를 듣거나 아래 SpawnLootPickups 자리에서 부른다 */
	FGrimCreatureDiedNative OnCreatureDiedNative;
	FGrimCreatureLootNative OnLootDroppedNative;

	UPROPERTY(BlueprintAssignable, Category = "Grimoire|Creature")
	FGrimCreatureDiedSignature OnCreatureDied;

	UPROPERTY(BlueprintAssignable, Category = "Grimoire|Creature")
	FGrimCreatureLootSignature OnLootDropped;

	/** 서버 통계(덤프): 씨앗 퍼뜨리기로 자극을 준 횟수 */
	int32 GetSeedSpreadCount() const { return SeedSpreadCount; }

	/** 접힌 기록 · 서식 구역 없이 콘솔로 놓았는가 */
	bool IsLoose() const { return !Habitat.IsValid(); }

	// ── 길들이기 · 탑승(갈래 T) ──

	UGrimCreatureTamingComponent* GetTaming() const { return Taming; }
	/** 공용 전투 상태(Q338) — 서버 */
	UGrimCombatStateComponent* GetCombatState() const { return CombatState; }
	UGrimMountComponent* GetMount() const { return Mount; }

	/** 서버: 개체 기록을 바꾼다(주인 · 충성도 · 이름) — 복제되고 각 기기가 태그를 맞춘다 */
	void SetInstanceServer(const FGrimCreatureInstance& NewInstance);

	/** 서버: 이 상대에게 화나게(맞은 것처럼) · 화를 푼다 */
	void Provoke(AActor* By);
	void ClearProvoker();

	/** 서버: 배회의 중심(놓아주기 · 길들인 뒤) */
	void SetHomeLocation(const FVector& Location) { HomeLocation = Location; }

	/** 서버: 체력을 비율로 정한다(약해짐 표지도 맞춘다) */
	void SetHealthRatioServer(float Ratio);

	/** 서버: 서식 구역에서 떼어 낸다(길들임 — 개체군에서 빠졌다) */
	void DetachFromHabitat() { Habitat = nullptr; }

	// ── 종 행동(docs/spec/creature-behaviors — 구현 GrimCreatureBehavior.cpp) ──

	virtual void Tick(float DeltaSeconds) override;

	bool IsBuried() const { return AIState == EGrimCreatureAIState::Buried; }

	/** 서버: 튀어나오는 중인가(시간) */
	bool IsEmergingServer() const;

	/** 서버: 묻힌 생물(맨드레이크)을 깨운다 — 튀어나오며 비명, 깨운 이에게서 달아난다. 묻혀 있지 않으면 아무 일 없음 */
	void WakeFromBurrow(AActor* By);

	/** 서버: 다시 묻힌다(야생 · 묻힘 종만) */
	void Rebury();

	/** 서버: 마지막으로 맞거나 때린 시각(월드 초, 싸운 적 없으면 < 0) — 공용 전투 상태(Q338)의 값 */
	double GetLastCombatTime() const;

	/** 서버: 기절 · 붙잡힘(비명 · 노래). 길게 걸린 쪽이 남는다 */
	void StunCreature(float Seconds);
	bool IsStunnedServer() const;

	/** 서버: 노래하는 중 · 노래 쿨다운이 끝났나 */
	bool IsSingingServer() const;
	bool IsSongReady() const;

	/** 서버: 홀림 노래 시작 — bGuard = 방범(둘레 적대 생물을 붙잡음), 아니면 둘레 플레이어 혼란(Q302). 노래 종 · 쿨다운이 아니면 false */
	bool StartSong(bool bGuard);

	/** 서버: 울음(소리 · 고리만 — 경고 · 알림) */
	void Cry();

	/** 시험 · 덤프: 마지막 비명 · 노래가 건 플레이어 · 생물 수, 울음 수 */
	int32 GetLastSoundHits() const { return LastSoundHits; }
	int32 GetCryCount() const { return CryCount; }

	/** 물 밖 공중 유영 종(세이렌)인가 */
	bool IsHoverSpecies() const;

	/** 진짜 메시 몸에 개체 색 · 성별 부풀림을 다시 넣는다(Q254 — 콘솔 Grim.Creature.MeshVariation 을 바꾸면 모든 생물에) */
	void RefreshMeshVariation();

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UFUNCTION()
	void OnRep_Instance();

	UFUNCTION()
	void OnRep_AIState();

	UFUNCTION()
	void OnRep_ShadowHidden();

	UFUNCTION()
	void OnRep_Death();

	UFUNCTION()
	void OnRep_CryCount();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UGrimAbilitySystemComponent> AbilitySystem;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UGrimVitalAttributeSet> VitalAttributes;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UGrimElementalStateComponent> ElementalState;

	/** 기본 도형 부위의 부모(크기 · 눕기 · 웅크리기를 여기서) */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USceneComponent> BodyRoot;

	/** 길들이기 · 충성도(갈래 T) */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UGrimCreatureTamingComponent> Taming;

	UPROPERTY(VisibleAnywhere, Category = "Creature")
	TObjectPtr<UGrimCombatStateComponent> CombatState;

	/** 탈것(갈래 T — 탈것 종에서만 일한다) */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UGrimMountComponent> Mount;

private:
	/** 서버 · 클라이언트: 종 · 개체로 모양 · 색 · 캡슐 · 태그를 맞춘다(여러 번 불러도 같다) */
	void ApplySpeciesLocal();
	void BuildBodyParts();
	void RefreshBodyVisibility();
	void RefreshPose();
	/** 리깅 몸(Q253) 만들기 — 메시 · 애님이 실린 뒤 */
	void BuildRigBody();
	/** 겉모습 성별(Grim.Creature.MeshSexOverride 반영)의 리깅 메시 — 암컷 몸이 있으면 그것(Q342) */
	USkeletalMesh* GetRigMeshForLook() const;
	bool IsMaleLook() const;
	/** 진짜 메시 몸에 개체 색 · 성별 부풀림(Q254 — 커스텀 프리미티브 데이터) */
	void ApplyMeshVariation(UPrimitiveComponent* BodyMesh) const;
	/** 몸(기본 도형 · 메시 부위 · 리깅 몸) 경계 — 땅 붙이기 · 묻힘 깊이 */
	FBox GetBodyBounds() const;
	/** 리깅 몸 걷기 · 멈춤 · 재생 속도(각 기기 틱) */
	void TickRigAnimation();

	/** 서버: 능력치 · 공격 어빌리티 · 이동 */
	void ApplySpeciesServer();

	void HandleHealthChanged(const FOnAttributeChangeData& Data);
	void HandleElementalStateChanged(UGrimElementalStateComponent* Component, FGameplayTag StateTag, float OldIntensity, float NewIntensity);
	void Die(AActor* Killer, AActor* KillerPawn);
	/** PriorityPlayerKey: 마지막 일격 · (길들인 생물이 잡았으면) 그 주인 — OwnerPriorityWindow 동안 먼저 줍는다(Q280). 빈 키 = 우선권 없음 */
	void SpawnLootPickups(const TArray<FGrimCreatureLootDrop>& Drops, const FString& PriorityPlayerKey = FString());
	void NotifyQuestEvent(AActor* PlayerActor, const FString& Prefix) const;
	void NoteAttacker(AActor* InstigatorActor, AActor* CauserActor);

	void TickBurning();
	void TickSeedSpread();

	// 종 행동(GrimCreatureBehavior.cpp)
	void InitBehaviorServer();
	void InitBehaviorLocal();
	void ScreamNow();
	void FinishEmerge();
	void FinishSong();
	void CancelSong();
	int32 ApplySoundToPlayers(TSubclassOf<class UGameplayEffect> EffectClass, float Radius, float Seconds, float WetScale, float MoveScale, bool bWithSeed = false);
	int32 StunCreaturesAround(float Radius, float Seconds, bool bOnlyHostile);
	void TickHoverServer(float DeltaSeconds);
	void TickBehaviorVisual(float DeltaSeconds);
	void HandleLocalStateFX(EGrimCreatureAIState OldState, EGrimCreatureAIState NewState);
	void PlaySoundFX(int32 Kind, bool bWithSound = true) const;
	void UpdateBehaviorTick();

	UPROPERTY(ReplicatedUsing = OnRep_Instance)
	TObjectPtr<UGrimCreatureSpecies> Species;

	UPROPERTY(ReplicatedUsing = OnRep_Instance)
	FGrimCreatureInstance Instance;

	UPROPERTY(ReplicatedUsing = OnRep_AIState)
	EGrimCreatureAIState AIState = EGrimCreatureAIState::Idle;

	UPROPERTY(ReplicatedUsing = OnRep_ShadowHidden)
	bool bShadowHidden = false;

	/** 울음 수(복제 — 바뀌면 각 기기가 울음 소리 · 고리를 낸다) */
	UPROPERTY(ReplicatedUsing = OnRep_CryCount)
	uint8 CryCount = 0;

	UPROPERTY(ReplicatedUsing = OnRep_Death)
	FGrimCreatureDeath Death;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> BodyPartMeshes;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> BodyPartMaterials;

	/** 리깅 몸(Q253 — Species->RigBody). 있으면 BodyPartMeshes 는 비어 있다 */
	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> RigBodyMesh;

	/** 리깅 몸의 메시 · 동작을 붙들어 둔다 — 종 데이터는 부드러운 참조라, 안 붙들면 지금 안 트는 동작이 가비지 수집에 치워져 다시 못 튼다(죽어도 날갯짓하던 새) */
	UPROPERTY(Transient)
	TArray<TObjectPtr<UObject>> RigBodyAssets;
	/** 지금 애님(-1 없음 · 0 멈춤 · 1 걷기 · 2 달리기 · 3 죽음 · 4 날갯짓 · 5 활공 · 6 이륙 · 7 착지) */
	int8 RigAnimMode = -1;
	/** 나는 동작 상태(GrimCreatureMath::CalcRigFlightMode — -1 처음) · 이륙 · 착지 한 번 재생이 끝나는 시각(월드 초) */
	int8 RigFlightMode = -1;
	float RigOneShotEnd = 0.f;

	/** BodyPartMeshes 와 같은 순서의 종 부위 번호 */
	TArray<int32> BodyPartIndices;
	FName BuiltForSpecies;
	int32 BuiltForSeed = INDEX_NONE;
	bool bLocalSpeciesApplied = false;
	bool bLoggedAppear = false;
	bool bLoggedDeath = false;

	// 서버 상태
	TWeakObjectPtr<AGrimHabitatVolume> Habitat;
	int32 HerdId = 0;
	float InitialHealthRatio = 1.f;
	FVector HomeLocation = FVector::ZeroVector;
	bool bServerInitialized = false;
	bool bWeakenedNotified = false;
	TMap<FGameplayTag, FGameplayAbilitySpecHandle> AttackHandles;
	TMap<FGameplayTag, double> NextAttackTime;
	TWeakObjectPtr<AActor> PendingAttackTarget;
	TWeakObjectPtr<AActor> LastAttacker;
	TWeakObjectPtr<AActor> LastDamagerForQuest;
	double LastAttackedTime = -1000.0;
	double NextShadowStepTime = 0.0;
	double BurningSince = -1.0;
	int32 SeedSpreadCount = 0;
	FTimerHandle ShadowStepTimer;
	FTimerHandle BurnTimer;
	FTimerHandle SeedTimer;
	FDelegateHandle HealthChangedHandle;

	// 종 행동 — 서버
	double EmergeEndTime = -1.0;
	double StunnedUntil = -1.0;
	double SongEndTime = -1.0;
	double SongCooldownUntil = 0.0;
	bool bSongGuard = false;
	int32 LastSoundHits = 0;
	FTimerHandle EmergeTimer;
	FTimerHandle SongTimer;

	// 종 행동 — 겉모습(각 기기)
	EGrimCreatureAIState LastFXState = EGrimCreatureAIState::Idle;
	FVector PoseRelativeLocation = FVector::ZeroVector;
	float BuriedSinkDepth = 0.f;
	double EmergeVisualStart = -1.0;
	double NextSongRingTime = 0.0;
	TArray<FVector> BodyPartBaseLocations;
	float TailLength = 0.f;
	uint8 LastSeenCryCount = 0;
};
