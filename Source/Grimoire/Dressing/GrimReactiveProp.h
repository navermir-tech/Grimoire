#pragma once

#include "CoreMinimal.h"
#include "Interaction/GrimElementalObject.h"
#include "Core/GrimInteractable.h"
#include "Core/GrimSaveTypes.h"
#include "GrimReactiveProp.generated.h"

class UBoxComponent;
class UNiagaraComponent;
struct FGrimReactivePropRow;

/**
 * 반응 소품 공통 액터 (docs/systems/meadow-dressing.md) — 초원 꾸밈 · 작은 흥미지점 하나.
 * 소품마다 클래스를 만들지 않는다: PropId 로 ReactiveProps.csv 한 행을 골라 생김새 · 보상 · 되돌리기를 정하고,
 * 불 · 물 · 바람 · 충격 반응은 속성 상태 단일 시스템(UGrimElementalStateComponent + ElementalReactions.csv)이 한다.
 *
 * - 서버 권위: 상태 · 보상 · 옮겨 가기 · 수집 기록은 서버만 바꾼다. 상태는 FastArray 로, 수집 기록 · 위치는 액터 복제로 간다.
 * - 평소 휴면(DORM_DormantAll), 틱 없음 — 튀어 오르는 연출(KickState) 동안만 틱을 켠다.
 * - 수집품(JournalId)은 F 로 사람마다 한 번 줍는다(IGrimInteractable) — 주운 사람에게만 사라진다.
 * - 공격 채집(Q151): 보상은 땅에 떨어지고(RewardScatter 로 흩어) 가까이 가면 저절로 줍는다 — 그 상태를 만든 자극의 시전자에게 잠깐 우선권.
 * - 다시 나기(Q153): ResetRule=Respawn 이면 처음과 달라진 뒤 게임 ResourceRespawnGameDays 일(시 바뀔 때마다 본다).
 * - 세이브: 상태는 상태 컴포넌트가(지속 상태만), 수집 기록 · 날려 간 자리 · 재생 일은 이 액터가(World 「Dressing.Prop.<이름>」 v2).
 */
UCLASS()
class GRIMOIRE_API AGrimReactiveProp : public AGrimElementalObject, public IGrimInteractable, public IGrimSaveParticipant
{
	GENERATED_BODY()

public:
	AGrimReactiveProp();

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void PostInitializeComponents() override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual FVector GetTargetPoint() const override;
	virtual bool CanBeTargetedBy(const AActor* Requester) const override;

	// IGrimInteractable
	virtual bool GetInteractionOffer(const APawn* Pawn, FGrimInteractionOffer& OutOffer) const override;
	virtual bool Interact(APawn* Pawn, int32 Token) override;

	// IGrimSaveParticipant
	virtual EGrimSaveScope GetSaveScope() const override { return EGrimSaveScope::World; }
	virtual FName GetSaveId() const override;
	virtual int32 GetSaveVersion() const override { return 2; }
	/** v2: TArray<FString> 주운 사람, bool 날려 감, FTransform 자리, double 재생 일(Respawn — 절대 게임 일, 음수 = 없음). v1 은 재생 일이 없다 */
	virtual void WriteSaveData(FArchive& Ar) override;
	virtual void ReadSaveData(FArchive& Ar, int32 Version) override;

	/** 서버 스폰 전에(SpawnActorDeferred) 또는 에디터에서 고른다 */
	void SetPropId(FName NewPropId);
	FName GetPropId() const { return PropId; }

	void SetJournalOverride(FName NewJournalId) { JournalOverride = NewJournalId; }
	/** 이 소품이 주는 도감 줄(덮어쓰기 → 표). 없으면 수집품이 아니다 */
	FName GetJournalId() const;

	const FGrimReactivePropRow* GetRow() const;

	/** 처음 상태(이 액터의 덮어쓰기 → 표의 InitialState)와 같은가 */
	bool IsAtInitialState() const;

	/** 이 액터의 처음 상태: 덮어쓰기(bOverrideInitialState)가 켜져 있으면 그것, 아니면 표. 상태가 없는 처음이면 false */
	bool GetInitialState(FGameplayTag& OutState, float& OutIntensity) const;

	/** 서버 스폰 전에(SpawnActorDeferred) 또는 에디터에서 — 이 자리만 처음 상태를 표 대신 이것으로. 빈 태그 = 아무 상태 없이 시작 */
	void SetInitialStateOverride(FGameplayTag NewState, float NewIntensity = 1.f);
	void ClearInitialStateOverride();
	bool HasInitialStateOverride() const { return bOverrideInitialState; }

	/** 서버: 처음 상태로 되돌린다(아침 · 시간 · 콘솔). 수집 기록 · 자리는 그대로 */
	void ResetToInitial();

	/** 서버: 해 뜸(UGrimTimeOfDaySubsystem::OnNightEnd)에 불린다. 테스트도 직접 부른다 */
	UFUNCTION()
	void HandleDawn();

	/** 이 플레이어(서버 PlayerId)가 이미 주웠나 */
	bool HasCollected(const FString& PlayerKey) const { return CollectedBy.Contains(PlayerKey); }
	const TArray<FString>& GetCollectedBy() const { return CollectedBy; }

	/** 이 화면의 로컬 플레이어가 주웠나(그 사람에게만 사라진다) */
	bool IsCollectedByLocalPlayer() const;

	/** 지금 보이는 모습이 바뀐 모습(AltState)인가 — 테스트 · 덤프 */
	bool IsShowingAlt() const { return bShowingAlt; }

	/** 보상을 몇 번 놓았나(서버, 테스트) */
	int32 GetRewardsSpawned() const { return RewardsSpawned; }

	/** 서버: 보상 굴림에 쓸 난수 시드 고정(테스트) */
	void SetRewardSeed(int32 Seed) { RewardStream.Initialize(Seed); }

	/** 서버: 다시 나는 게임 누적 일(ResetRule=Respawn — Q153). 음수 = 처음 상태라 기다릴 것 없음 */
	double GetRespawnDay() const { return RespawnDay; }

	/** 서버: NowDay 가 재생 일을 넘었으면 처음 상태로(시 바뀜 · 테스트). 되돌렸으면 true */
	bool RespawnIfDue(double NowDay);

	/** 서버: 시가 바뀌면(UGrimTimeOfDaySubsystem::OnHourChanged) — Respawn 행만 묶는다 */
	UFUNCTION()
	void HandleHourChanged(int32 Hour);

	/** 자극의 시전자 → 줍기 우선권 키(PlayerId). 폰 · 투사체(Instigator) · 그 밖은 빈 키 */
	static FString ResolveInstigatorKey(const AActor* Instigator);

protected:
	/** ReactiveProps.csv 행 이름 */
	UPROPERTY(EditAnywhere, ReplicatedUsing = OnRep_PropId, Category = "Dressing", meta = (GetOptions = "GetPropIdOptions"))
	FName PropId;

	/** 도감 줄(Journal.csv) — 비우면 표 행의 JournalId. 책장마다 다른 쪽을 주려고 배치 스크립트가 적는다 */
	UPROPERTY(EditAnywhere, Replicated, Category = "Dressing")
	FName JournalOverride;

	/**
	 * 이 자리만: 보상 상태(표의 RewardState)가 되는 순간 서버가 둘레에 낼 생물 「종:최소-최대|…」(예: Jackalope:1).
	 * 나온 생물은 제 성질대로(겁 많은 재칼로프는 곁의 사람을 보고 달아남). 비우면 없음 — 탑 문턱 굴 어귀 마른 풀(12-10). 배치 스크립트: creatures_on_reward
	 */
	UPROPERTY(EditAnywhere, Category = "Dressing")
	FString CreaturesOnReward;

	/** 이 자리만: 표의 보상에 더해 모두 놓는 것 「아이템:최소-최대|…」(BonusRewards 문법) — 탑 문턱 약초 밭 꽃의 마나초 씨앗(12-10). 배치 스크립트: extra_rewards */
	UPROPERTY(EditAnywhere, Category = "Dressing")
	FString ExtraRewards;

	/**
	 * 이 자리만 처음 상태를 표(InitialState · InitialIntensity) 대신 아래 둘로 — 예: 표에서는 꺼진 돌 등잔(D04)을 유적 회랑에서는 켜진 채(State.Burning 1).
	 * 되돌림(아침 · 초 · 다시 나기) · IsAtInitialState · 세이브 뒤 모습이 모두 이것을 따른다. 배치 스크립트(Python): override_initial_state · initial_state_override · initial_intensity_override
	 */
	UPROPERTY(EditAnywhere, Replicated, Category = "Dressing", meta = (InlineEditConditionToggle))
	bool bOverrideInitialState = false;

	/** 비우면 아무 상태 없이 시작(표에서 시든 꽃을 이 자리만 멀쩡하게) */
	UPROPERTY(EditAnywhere, Replicated, Category = "Dressing", meta = (EditCondition = "bOverrideInitialState", Categories = "State"))
	FGameplayTag InitialStateOverride;

	UPROPERTY(EditAnywhere, Replicated, Category = "Dressing", meta = (EditCondition = "bOverrideInitialState", ClampMin = "0"))
	float InitialIntensityOverride = 1.f;

	UPROPERTY(VisibleAnywhere, Category = "Components")
	TObjectPtr<UBoxComponent> HitBox;

	/** 폰만 막는 작은 상자(행 BlockExtent — 사과나무 줄기). 마법 · 비는 HitBox 로 닿고 이 상자는 지나간다. 0 이면 충돌 꺼짐 */
	UPROPERTY(VisibleAnywhere, Category = "Components")
	TObjectPtr<UBoxComponent> PawnBlocker;

public:
	UBoxComponent* GetPawnBlocker() const { return PawnBlocker; }

protected:
	UPROPERTY(VisibleAnywhere, Category = "Components")
	TObjectPtr<UStaticMeshComponent> AccentMesh;

	UPROPERTY(VisibleAnywhere, Category = "Components")
	TObjectPtr<UNiagaraComponent> LoopFX;

	/** 주운 사람(서버 PlayerId) — 그 사람 화면에서만 사라진다 */
	UPROPERTY(ReplicatedUsing = OnRep_CollectedBy)
	TArray<FString> CollectedBy;

	UFUNCTION()
	void OnRep_PropId();

	UFUNCTION()
	void OnRep_CollectedBy();

	UFUNCTION()
	TArray<FString> GetPropIdOptions() const;

private:
	/** 표 행을 액터에 입힌다(메시 · 재질 · 상자 · 불 · 상태 컴포넌트의 재질 · 처음 상태). 에디터 · 게임 모두 */
	void ApplyDefinition();
	void RefreshPropVisuals();
	/** 폰을 막을까 — 바뀐 모습이 몸을 숨기면(bAltHidesBody: 걷힌 막 · 다 탄 풀) 막지 않는다. 서버 · 클라이언트 모두 */
	void UpdateBlocking();
	/** 몸이 숨는 바뀐 모습인가(걷힌 막 · 다 탄 마른 풀 — bAltHidesBody 이고 AltState) — 막지 않고 락온 후보도 아니다 */
	bool IsBodyCleared() const;
	void HandlePropStateChanged(UGrimElementalStateComponent* Component, FGameplayTag StateTag, float OldIntensity, float NewIntensity);
	void SpawnReward();
	void DriftWithWind();
	void StartKick();
	void ScheduleReset();

	UFUNCTION()
	void HandleNightChanged();

	bool IsNightNow() const;

	FTransform BodyBaseTransform;
	FRandomStream RewardStream;
	FTimerHandle ResetTimer;
	float KickElapsed = -1.f;
	int32 RewardsSpawned = 0;
	bool bShowingAlt = false;
	bool bDrifted = false;
	bool bBoundDawn = false;
	bool bBoundDayNight = false;
	bool bBoundHour = false;
	/** 서버 전용(세이브됨): 다시 나는 게임 누적 일 */
	double RespawnDay = -1.0;
};
