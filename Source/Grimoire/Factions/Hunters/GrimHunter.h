#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "AbilitySystemInterface.h"
#include "GameplayAbilitySpecHandle.h"
#include "GameplayTagContainer.h"
#include "Core/GrimTargetingTypes.h"
#include "Core/GrimAttackGuard.h"
#include "Factions/Hunters/GrimHunterTypes.h"
#include "GrimHunter.generated.h"

class UGrimAbilitySystemComponent;
class UGrimVitalAttributeSet;
class UGrimElementalStateComponent;
class UGrimCombatStateComponent;
class UGrimAppearanceComponent;
class UGrimSpellDefinition;
class UStaticMeshComponent;
class UWidgetComponent;
class AGrimFXPulse;
class AGrimWand;
class UGrimMapMarkerComponent;
struct FOnAttributeChangeData;
class AGrimHunter;

/** 서버: 사냥꾼이 쓰러졌다(Killer = 마지막으로 친 것, 없을 수 있음) — 야영지 · 퀘스트가 듣는다(M6 갈래 Q) */
DECLARE_MULTICAST_DELEGATE_TwoParams(FGrimOnHunterDown, AGrimHunter* /*Hunter*/, AActor* /*Killer*/);

/** 시전 복제 — 완드 빛을 모든 화면에(Serial 이 바뀌면 새 시전) */
USTRUCT()
struct FGrimHunterCastRep
{
	GENERATED_BODY()

	UPROPERTY() uint8 Serial = 0;
	UPROPERTY() bool bCasting = false;
	UPROPERTY() float Windup = 0.f;
	/** 쓰는 마법의 완드 빛 색 */
	UPROPERTY() FLinearColor Color = FLinearColor::White;
	/** 노리는 대상 — 각 화면이 그 머리 위에 예고 고리를 띄운다(Q444) */
	UPROPERTY() TObjectPtr<AActor> Target;
	/** 받는 법(막을 수 있음 · 피해야 함) */
	UPROPERTY() EGrimAttackGuard Guard = EGrimAttackGuard::Blockable;
};

/** 말풍선 복제 */
USTRUCT()
struct FGrimHunterSpeechRep
{
	GENERATED_BODY()

	UPROPERTY() uint8 Serial = 0;
	UPROPERTY() EGrimHunterLine Line = EGrimHunterLine::None;
};

/**
 * 사냥꾼(R09 · M6 갈래 H) — 들판의 적 마법사. 생물을 물려받지 않고 부품을 가져다 쓴다(docs/systems/hunters).
 *  - 판정은 서버: 0.25초마다 GrimHunterMath::Decide, 시전은 UGrimHunterCastAbility(완드 빛 → 발사).
 *  - 겉모습: 탑 NPC 와 같은 몸(UGrimAppearanceComponent) + 표의 옷 색 · 완드 빛, 허리에 사냥꾼의 꿰맨 책. 동작은 플레이어 시전 동작.
 *  - 쓰러지면 서버는 bDown 만 복제하고 각 화면이 사라짐 연출을 튼다. VanishSeconds 뒤 서버가 전리품을 떨어뜨리고 지운다.
 */
UCLASS()
class GRIMOIRE_API AGrimHunter : public ACharacter, public IAbilitySystemInterface, public IGrimTargetable
{
	GENERATED_BODY()

public:
	AGrimHunter(const FObjectInitializer& ObjectInitializer);

	/** 서버: 어느 사냥꾼이든 쓰러질 때(GoDownServer). 야영지 기록 · 퀘스트 이벤트 */
	static FGrimOnHunterDown OnAnyHunterDown;

	/** 서버: 종류 Kind 를 FootLocation 에 세운다. Home 이 0 이면 선 자리가 집 */
	static AGrimHunter* SpawnHunter(UWorld* World, FName Kind, const FVector& FootLocation, float Yaw, const FVector& Home = FVector::ZeroVector);

	/**
	 * 부하를 세울 발 자리. 대장 몸 가운데 → 바라는 자리로 캡슐을 쓸어 벽에 막히면 막힌 곳 앞까지 당기고,
	 * 그래도 MinionMinDistance 보다 가까우면 대장 곁(옆 캡슐 하나 — 그것도 막히면 대장 발 자리)으로. 대장이 잠기는 싸움 방의 적이면 그 방 상자 안으로 제한
	 */
	static FVector ResolveMinionSpot(UWorld* World, const AActor* Summoner, const FVector& WantFeet, float Radius, float HalfHeight);

	virtual UAbilitySystemComponent* GetAbilitySystemComponent() const override;

	// IGrimTargetable
	virtual FVector GetTargetPoint() const override;
	virtual EGrimTargetKind GetTargetKind() const override { return EGrimTargetKind::Enemy; }
	virtual bool CanBeTargetedBy(const AActor* Requester) const override;

	virtual void Tick(float DeltaSeconds) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	FName GetKind() const { return Kind; }
	int32 GetSerial() const { return Serial; }
	const FGrimHunterDef* GetDef() const;
	EGrimHunterState GetState() const { return State; }
	bool IsDown() const { return bDown; }
	bool IsEnraged() const { return bEnraged; }
	float GetHealth() const;
	float GetMaxHealth() const;
	AActor* GetTarget() const { return Target.Get(); }
	/** 서버: 마지막으로 친 플레이어(전리품 먼저 · 퀘스트 몫) */
	APlayerState* GetLastPlayerDamager() const { return LastPlayerDamager.Get(); }
	const FVector& GetHome() const { return Home; }
	int32 GetCastCount() const { return CastCount; }

	/** 서버: 이 대상과 바로 싸운다(부하 · 시험용) */
	void EngageServer(AActor* NewTarget);

	/** 서버: 피해(시험용 — 상대 없는 피해로 친다. Killer 가 있으면 그 사람이 마지막으로 친 이) */
	void ApplyDebugDamage(float Amount, AActor* Killer = nullptr);

	/** 서버: 지금 부하를 부른다(시험용 — 싸움 시작 때와 같은 길. 한 판에 한 번) */
	void CallMinionsForTest() { CallMinionsServer(); }

	// ── 감전 · 기절(UGrimHunterSettings::StunTags, 서버) ──
	/** 지금 움직이지 못하는 상태를 따르는 중(면역으로 무시한 것은 아님) */
	bool IsStunnedServer() const { return bStunned; }
	bool IsCastingServer() const { return bCasting; }
	/** 새 시전을 시작할 수 있나 — 시전 중 · 감전 중이 아님. Think 와 시험이 같이 쓴다 */
	bool CanStartCastServer() const { return !bCasting && !bStunned && !bDown; }
	/** 감전으로 예고를 끊은 수 · 면역으로 따르지 않은 수(로그 · 시험) */
	int32 GetStunInterruptCount() const { return StunInterruptCount; }
	int32 GetStunIgnoredCount() const { return StunIgnoredCount; }
	/** 시험: Think 를 거치지 않고 지금 시전을 시작한다(CanStartCastServer 가 거짓이면 안 함) */
	bool TryCastForTest();

	// ── 시전(UGrimHunterCastAbility 가 부른다, 서버) ──
	/** 완드 빛 시작. 돌려주는 값 = 완드 빛 시간 */
	float BeginCastServer();
	/** 발사: 대상이 아직 보이고 전투 금지가 아니면 볼트를 쏜다. 쐈으면 참 */
	bool ReleaseCastServer();
	/** 완드 빛 끝(취소 포함) */
	void EndCastServer();

	/** 이 사냥꾼의 볼트 시작 자리(완드 끝) */
	FVector GetWandTip() const;

	/** 전리품을 굴린다(서버). 표에 없는 아이템은 빼고 로그 */
	TArray<FGrimHunterLootDrop> RollLootServer(int32 Seed) const;

	/** 마지막 전리품(덤프 · 2인 확인) */
	const TArray<FGrimHunterLootDrop>& GetLastLoot() const { return LastLoot; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	void InitServer();
	void HandleStunTagChanged(const FGameplayTag Tag, int32 NewCount);
	/** 태그를 다시 보고 감전에 들거나(예고 끊음) 풀린다(면역 시작) */
	void UpdateStunServer();
	void SetupLooks();
	void AttachHipBook();
	/** 각 화면: 손(WandBone)에 보이기만 하는 완드(복제 안 함) — 완드 빛 · 볼트가 그 끝에서 나온다 */
	void AttachWand();
	void Think();
	void GatherTarget(FGrimHunterSenses& Senses);
	void ApplyDecision(const FGrimHunterDecision& Decision);
	void SetStateServer(EGrimHunterState NewState);
	void SayServer(EGrimHunterLine Line);
	void CallMinionsServer();
	/** 갇혀 집에 못 가는 사냥꾼을 집 자리(바닥)로 옮긴다 — 서버 */
	void WarpHomeServer(float NearestPlayerDistance);
	/** 가장 가까운 플레이어 폰까지(−1 = 없음) */
	float GetNearestPlayerDistance() const;
	void TickMovementServer(float DeltaSeconds);
	FVector PickPatrolPoint();
	bool IsCombatBlockedWith(const AActor* Other) const;
	bool HasLineOfSight(const AActor* Other) const;
	static bool IsActorDowned(const AActor* Actor);

	void HandleHealthChanged(const FOnAttributeChangeData& Data);
	void GoDownServer(AActor* Killer);
	void VanishServer();

	UFUNCTION()
	void OnRep_Down();

	UFUNCTION()
	void OnRep_Cast();

	UFUNCTION()
	void OnRep_Speech();

	void TickVanishLocal(float DeltaSeconds);
	void ShowSpeechLocal(EGrimHunterLine Line);

	UPROPERTY(VisibleAnywhere, Category = "Hunter")
	TObjectPtr<UGrimAbilitySystemComponent> AbilitySystem;

	UPROPERTY(VisibleAnywhere, Category = "Hunter")
	TObjectPtr<UGrimVitalAttributeSet> VitalAttributes;

	UPROPERTY(VisibleAnywhere, Category = "Hunter")
	TObjectPtr<UGrimElementalStateComponent> ElementalState;

	UPROPERTY(VisibleAnywhere, Category = "Hunter")
	TObjectPtr<UGrimCombatStateComponent> CombatState;

	UPROPERTY(VisibleAnywhere, Category = "Hunter")
	TObjectPtr<UGrimAppearanceComponent> Appearance;

	/** 허리의 꿰맨 책(Grimoires.csv 의 Hunter) */
	UPROPERTY(VisibleAnywhere, Category = "Hunter")
	TObjectPtr<UStaticMeshComponent> HipBook;

	UPROPERTY(VisibleAnywhere, Category = "Hunter")
	TObjectPtr<UStaticMeshComponent> HipHanger;

	/** 지도 빨간 세모(Q169) — 복제 안 함, 각 화면이 그린다. 쓰러지면 끈다 */
	UPROPERTY(VisibleAnywhere, Category = "Hunter")
	TObjectPtr<UGrimMapMarkerComponent> MapMarker;

	/** 말풍선 — 화면이 있는 쪽에서 처음 말할 때 만든다 */
	UPROPERTY(Transient)
	TObjectPtr<UWidgetComponent> Speech;

	/** Hunters.csv 의 줄. 처음 한 번 복제 */
	UPROPERTY(Replicated)
	FName Kind;

	/** 서버가 매긴 번호(2인 확인에서 같은 사냥꾼을 짝짓는다). 처음 한 번 복제 */
	UPROPERTY(Replicated)
	int32 Serial = 0;

	UPROPERTY(Replicated)
	EGrimHunterState State = EGrimHunterState::Patrol;

	UPROPERTY(ReplicatedUsing = OnRep_Down)
	bool bDown = false;

	UPROPERTY(Replicated)
	bool bEnraged = false;

	UPROPERTY(ReplicatedUsing = OnRep_Cast)
	FGrimHunterCastRep CastRep;

	UPROPERTY(ReplicatedUsing = OnRep_Speech)
	FGrimHunterSpeechRep SpeechRep;

	// ── 서버만 ──
	FVector Home = FVector::ZeroVector;
	TWeakObjectPtr<AActor> Target;
	TWeakObjectPtr<AActor> LastAttacker;
	TWeakObjectPtr<APlayerState> LastPlayerDamager;
	double LastAttackedTime = -1000.0;
	double LastSeenTime = -1.0;
	double StateEnterTime = 0.0;
	double NextCastTime = 0.0;
	bool bCasting = false;
	bool bMinionsCalled = false;
	/** 돌아가다 갇힘(ReturnStuckSeconds) — 집에 닿거나 옮겨질 때까지 */
	bool bStranded = false;
	FGrimHunterReturnWatch ReturnWatch;
	bool bServerInitialized = false;
	int32 SpellCursor = 0;
	int32 CastCount = 0;
	FGameplayAbilitySpecHandle CastHandle;
	FTimerHandle ThinkTimer;
	FTimerHandle VanishTimer;
	FDelegateHandle HealthChangedHandle;
	/** 감전 · 기절 — 태그가 붙거나 떨어질 때(StunTags 마다 하나) */
	TArray<TPair<FGameplayTag, FDelegateHandle>> StunTagHandles;
	bool bStunned = false;
	/** 면역 동안 붙은 것 — 떨어질 때까지 한 번만 센다 */
	bool bStunIgnored = false;
	double StunImmuneUntil = -1.0;
	int32 StunInterruptCount = 0;
	int32 StunIgnoredCount = 0;
	TArray<FGrimHunterLootDrop> LastLoot;

	/** 움직임: Think 가 정하고 Tick 이 걷는다 */
	EGrimHunterMove Move = EGrimHunterMove::Hold;
	FVector PatrolPoint = FVector::ZeroVector;
	double PatrolPauseUntil = 0.0;
	float StrafeSign = 1.f;
	double StrafeSwitchTime = 0.0;
	FVector StuckCheckLocation = FVector::ZeroVector;
	double StuckCheckTime = 0.0;
	double SidestepUntil = 0.0;
	FVector SidestepDirection = FVector::ZeroVector;

	// ── 각 화면 ──
	double VanishStartTime = -1.0;
	bool bVanishCurlStarted = false;
	bool bVanishEmbersPlayed = false;
	FVector MeshBaseLocation = FVector::ZeroVector;
	FRotator MeshBaseRotation = FRotator::ZeroRotator;
	TWeakObjectPtr<AGrimFXPulse> WandGlow;
	TWeakObjectPtr<AGrimWand> HeldWand;
	double SpeechHideTime = 0.0;
	uint8 LastCastSerial = 0;
};
