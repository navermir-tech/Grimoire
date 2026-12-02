#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "ActiveGameplayEffectHandle.h"
#include "GameplayTagContainer.h"
#include "Environment/GrimWeatherSubsystem.h"
#include "Survival/GrimSurvivalModel.h"
#include "Core/GrimSaveTypes.h"
#include "GrimSurvivalComponent.generated.h"

class AGrimBed;
class AGrimPlayerState;
class APawn;
class APlayerController;
class UAbilitySystemComponent;
class UCanvas;
struct FOnAttributeChangeData;

/** 잠 요청의 결과. 거부 이유는 소유 클라이언트에게 알린다(UI 문구는 UI 몫). */
UENUM(BlueprintType)
enum class EGrimSleepResult : uint8
{
	Started,
	AlreadySleeping,
	HostileNearby,
	TooFar,
	Downed,
	NotAllowed,
	Woke,
	/** 전투 중(Q339 ① — 공용 전투 상태 State.InCombat). 까닭(가장 가까운 위협 · 거리)을 함께 보낸다 */
	InCombat,
};

/** 질병 종류 — 배탈(날것) · 감기(오래 추움) · 열병(오래 더움 — Q115). */
UENUM(BlueprintType)
enum class EGrimDisease : uint8
{
	Stomach,
	Cold,
	Fever,
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FGrimOnSleepResult, EGrimSleepResult, Result);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FGrimOnNightSkipFade, float, FadeSeconds);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FGrimOnSurvivalEvent);

/**
 * 생존 관리 (R03) — 초기 어트리뷰트, 주기 효과(배고픔 · HP · 체온 등급 · 피곤함 · 질병), 상태 태그 · 패널티 GE,
 * 잠 · 쓰러짐 · 부활. AGrimPlayerState 의 기본 하위 객체(그래서 소유 클라이언트가 서버 RPC 를 부를 수 있다).
 * 계산은 FGrimSurvivalModel, 수치는 UGrimSurvivalSettings.
 */
UCLASS(ClassGroup = (Grimoire), meta = (BlueprintSpawnableComponent))
class GRIMOIRE_API UGrimSurvivalComponent : public UActorComponent, public IGrimSaveParticipant
{
	GENERATED_BODY()

public:
	UGrimSurvivalComponent();

	// 세이브 (IGrimSaveParticipant — Player 「Survival.Vitals」 v3): HP · 최대 HP · 배고픔 · 체온 · 피곤함 · 질병 저항(기본값),
	// 질병 남은 시간(배탈 · 감기 · 열병), 체온 질병 시계(추위 · 더위), 부활 지점, 피곤함 음료 하루 기록(v3 — Q164).
	// 잠 · 쓰러짐은 저장하지 않는다(다시 들어오면 깨어 있다). v1(젖은 채 추운 누적 하나 · 열병 없음) · v2(음료 기록 없음)도 읽는다.
	virtual EGrimSaveScope GetSaveScope() const override { return EGrimSaveScope::Player; }
	virtual FName GetSaveId() const override { return TEXT("Survival.Vitals"); }
	virtual int32 GetSaveVersion() const override { return 3; }
	virtual void WriteSaveData(FArchive& Ar) override;
	virtual void ReadSaveData(FArchive& Ar, int32 Version) override;

	virtual void OnRegister() override;
	virtual void OnUnregister() override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	// ── 읽기 (서버 · 클라이언트) ──

	/** 자기 폰 위치의 주변 기온(섭씨). */
	UFUNCTION(BlueprintPure, Category = "Grimoire|Survival")
	float GetAmbientTemperature() const;

	/** 마지막 틱의 더위 · 추위 등급(날씨 몫 + 개인 몫). 소유 클라이언트에 복제 — HUD 의 「추위 +3」. */
	UFUNCTION(BlueprintPure, Category = "Grimoire|Survival")
	FGrimClimateExposure GetClimateExposure() const { return ClimateExposure; }

	/** 지금 저항으로 본 모자람(HUD 의 「내 저항 +2」 옆). */
	UFUNCTION(BlueprintPure, Category = "Grimoire|Survival")
	FGrimClimateExposure GetClimateDeficit() const;

	UFUNCTION(BlueprintPure, Category = "Grimoire|Survival")
	bool IsSleeping() const;

	UFUNCTION(BlueprintPure, Category = "Grimoire|Survival")
	bool IsDowned() const;

	/** 쓰러짐이 끝나 사망하기까지 남은 초(쓰러져 있지 않으면 0). */
	UFUNCTION(BlueprintPure, Category = "Grimoire|Survival")
	float GetDownedSecondsRemaining() const;

	/** 서버: 마지막으로 잔 침대 옆. 없으면 false(PlayerStart 로 부활). 세이브는 다음 묶음. */
	bool GetRespawnPoint(FTransform& OutTransform) const;

	// ── 서버 전용 ──

	/** 눕는다. Bed 가 없으면 그 자리(개발 콘솔). */
	EGrimSleepResult StartSleeping(AGrimBed* Bed);
	void StopSleeping();

	/** UGrimSleepSubsystem 이 밤을 건너뛸 때: 피곤함 0, 건너뛴 시간 × 배고픔, 깨운다. */
	void ApplyNightSkip(float SkippedDays, float DayLengthSeconds);

	/** 밤 건너뛰기 페이드 시작을 소유 클라이언트에 알린다. */
	void NotifyNightSkipFade(float FadeSeconds);

	/** 날것 · 익힌 음식을 먹었다(음식 시스템이 부른다). 날것이면 배탈 확률. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Grimoire|Survival")
	void NotifyFoodEaten(bool bRaw);

	/** 질병을 건다(이미 있으면 그대로 — 감기 · 열병의 낫는 시간도 그대로). 확률 굴림은 부르는 쪽. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Grimoire|Survival")
	void ApplyDisease(EGrimDisease Disease);

	/** 질병을 모두 낫게 한다 — UGrimCureDiseaseEffect 를 건다(해독 물약 · 신성 치료와 같은 길, Q190). */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Grimoire|Survival")
	void CureAllDiseases();

	/**
	 * 감기 · 열병의 남은 낫는 시간을 Seconds 만큼 줄인다(들꽃차 — SicknessRemedies, Q190). 0 이 되면 낫는다.
	 * 감기 · 열병을 앓고 있었으면 true.
	 */
	bool ReduceSicknessRecovery(float Seconds);

	/** 감기 · 열병의 남은 낫는 시간(서버 — 앓지 않으면 0). 정상 체온일 때만 줄어든다. */
	float GetSicknessRecoveryLeft(EGrimDisease Disease) const;

	/** 서버 틱(SurvivalTick · 테스트): 정상 체온이면 감기 · 열병 낫는 시간을 줄이고 다 되면 그 GE 를 지운다(Q190). */
	void TickSicknessRecovery(UAbilitySystemComponent* ASC, float DeltaSeconds, const FGrimClimateExposure& Deficit);

	/**
	 * 출혈(Q295) — 상처 하나를 낸다(서버). 쓰러졌거나 슈퍼치트면 안 낸다. 상처가 Bleeding.MaxWounds 만큼이면 가장 먼저 멎을 상처를 지우고 새로 낸다.
	 * 상처를 냈으면 true. 확률 굴림은 부르는 쪽(생물 공격 — TryBleedFromAttack).
	 */
	bool AddBleedWound();

	/** 출혈을 모두 멎게 한다 — UGrimStopBleedingEffect(붕대 · 쿠라와 같은 길). 멎은 상처 수(서버). */
	int32 StopBleeding();

	/** 지금 상처 수(UGrimBleedingEffect 개수 — 서버 · 소유 클라이언트. 다른 클라이언트는 태그 Status.Bleeding 만 본다) */
	int32 GetBleedWounds() const;

	/** 생물 공격이 들어간 뒤(서버): 종 · 공격이 BleedSources 에 있으면 확률로 대상 플레이어에게 상처를 낸다. 냈으면 true */
	static bool TryBleedFromAttack(AActor* Target, FName SpeciesId, FName AttackName);

	/** 액터(플레이어 상태 · 폰 · 컨트롤러)에서 생존 컴포넌트를 찾는다 */
	static UGrimSurvivalComponent* FindForActor(const AActor* Actor);

	/** 시험용 저항 버프(장비 M4 전). 둘 다 0 이면 뗀다. */
	void SetTestClimateResist(float Heat, float Cold);

	/** 쓰러진 사람을 일으킨다(나중엔 빛 마법 치료 — 지금은 콘솔). */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Grimoire|Survival")
	void Revive();

	/** HP 를 0 으로(시험용) — 쓰러짐으로 이어진다. */
	void ForceDown();

	/** 피곤함을 값으로(시험용). */
	void SetFatigue(float Value);

	/**
	 * 피곤함을 푸는 음료를 마신다(Q53 · Q164 — 인벤토리 먹기가 부른다). 오늘(게임 날짜) 제한 안이면 피곤함을 FatigueRestore 만큼 풀고
	 * 한 잔을 적은 뒤 true — OutCountToday = 오늘 몇 잔째. 제한에 걸리면 아무것도 바꾸지 않고 false(아이템은 부르는 쪽이 남긴다).
	 */
	bool TryDrinkFatigueDrink(const FGrimFatigueDrink& Drink, int32& OutCountToday);

	/** 오늘 이 음료를 몇 잔 마셨나(서버 — 날짜가 바뀌었으면 0). */
	int32 GetFatigueDrinkCountToday(FName ItemId) const;

	/** 지금 게임 날짜(시간 서브시스템이 없으면 0). 자정에 바뀐다. */
	int32 GetCurrentDayIndex() const;

	// ── RPC ──

	/** 소유 클라이언트 → 서버: 침대에 눕기. Bed 가 없으면 반경 안 가장 가까운 침대, 그것도 없으면(개발 빌드) 그 자리. */
	UFUNCTION(Server, Reliable)
	void ServerRequestSleep(AGrimBed* Bed);

	UFUNCTION(Server, Reliable)
	void ServerRequestWake();

	/** 콘솔 명령을 서버에서(개발 빌드만 동작). */
	UFUNCTION(Server, Reliable)
	void ServerDebugCommand(const FString& Command, float A, float B);

	// ── 이벤트 ──

	/** 소유 클라이언트(와 서버): 잠 요청 결과. */
	UPROPERTY(BlueprintAssignable, Category = "Grimoire|Survival")
	FGrimOnSleepResult OnSleepResult;

	/** 소유 클라이언트: 밤 건너뛰기 페이드 시작 — 화면을 어둡게 하는 것은 UI 몫. */
	UPROPERTY(BlueprintAssignable, Category = "Grimoire|Survival")
	FGrimOnNightSkipFade OnNightSkipFade;

	/** 서버: 쓰러짐 · 사망(가방 떨굼은 인벤토리 M4 뒤) · 부활. */
	UPROPERTY(BlueprintAssignable, Category = "Grimoire|Survival")
	FGrimOnSurvivalEvent OnDowned;

	UPROPERTY(BlueprintAssignable, Category = "Grimoire|Survival")
	FGrimOnSurvivalEvent OnDied;

	UPROPERTY(BlueprintAssignable, Category = "Grimoire|Survival")
	FGrimOnSurvivalEvent OnRespawned;

protected:
	UFUNCTION(Client, Reliable)
	void ClientSleepResult(EGrimSleepResult Result, const FString& Detail);

	UFUNCTION(Client, Reliable)
	void ClientNightSkipFade(float FadeSeconds);

private:
	void HandleAbilityActorInfoReady(AGrimPlayerState* PlayerState, APawn* Pawn);
	void InitializeAttributes(UAbilitySystemComponent* ASC);
	void SurvivalTick();

	FGrimClimateExposure GatherClimateExposure(const APawn* Pawn, bool bCheat) const;
	bool HasHeatSourceNearby(const APawn* Pawn) const;
	bool HasHostileNearby(const APawn* Pawn) const;
	AGrimBed* FindNearestBed(const APawn* Pawn) const;

	void UpdateStatusTags(UAbilitySystemComponent* ASC, const FGrimSurvivalStatus& Status);
	void UpdatePenaltyEffect(UAbilitySystemComponent* ASC, const FGrimSurvivalModifiers& Modifiers);
	/** 마지막 상태 + 지금 잠 · 쓰러짐으로 패널티를 다시 맞춘다(틱을 기다리지 않고). */
	void RefreshPenalty();
	void RollDisease(EGrimDisease Disease, float BaseChance);

	void HandleHealthChanged(const FOnAttributeChangeData& Data);
	void HandleMoveSpeedScaleChanged(const FOnAttributeChangeData& Data);
	/** 폰의 MaxWalkSpeed 에 MoveSpeedScale 을 반영한다(서버 · 소유 클라이언트). 비율로 바꿔 다른 감속과 겹친다. */
	void ApplyMoveSpeedScale();

	void EnterDowned();
	void HandleDownedExpired();
	void DieAndRespawn();

	void SetLooseTag(UAbilitySystemComponent* ASC, const FGameplayTag& Tag, bool bOn);
	void NotifySleepSubsystem();
	void SendSleepResult(EGrimSleepResult Result);

	void DrawDebug(UCanvas* Canvas, APlayerController* PlayerController);

	UAbilitySystemComponent* GetASC() const;
	APawn* GetAvatarPawn() const;

	/** 마지막 틱의 등급(날씨 + 개인). 소유자에게만 복제. */
	UPROPERTY(Replicated)
	FGrimClimateExposure ClimateExposure;

	/** 쓰러짐이 끝나는 서버 월드 시각(0 = 쓰러져 있지 않음). */
	UPROPERTY(Replicated)
	float DownedEndServerTime = 0.f;

	FTimerHandle SurvivalTickTimer;
	FTimerHandle DownedTimer;
	FDelegateHandle ActorInfoReadyHandle;
	FDelegateHandle DebugDrawHandle;
	FDelegateHandle HealthChangedHandle;
	FDelegateHandle MoveSpeedChangedHandle;

	bool bAttributesInitialized = false;
	double LastTickWorldSeconds = 0.0;

	/** 체온 질병 시계(R29 · Q115): 추위 · 더위 모자람 3 이상이 이어진 시간 — 다 차면 감기 · 열병. */
	float ColdExposureSeconds = 0.f;
	float HeatExposureSeconds = 0.f;

	/** 감기 · 열병 남은 낫는 시간(Q190) — 걸 때 ExposureRecoverySeconds, 정상 체온일 때만 준다. 세이브의 「남은 초」 칸. */
	float ColdRecoveryLeft = 0.f;
	float FeverRecoveryLeft = 0.f;


	FGrimSurvivalStatus LastStatus;
	FActiveGameplayEffectHandle PenaltyHandle;
	FGrimSurvivalModifiers AppliedModifiers;
	FActiveGameplayEffectHandle TestResistHandle;

	/** 지금 누운 침대(그 자리에서 자면 비어 있다). */
	TWeakObjectPtr<AGrimBed> CurrentBed;

	bool bHasRespawnPoint = false;
	FTransform RespawnTransform;

	/** 피곤함 음료 하루 기록(Q164, 서버 · 세이브 v3) */
	FGrimDailyUseLog DrinkLog;

	/** MaxWalkSpeed 에 이미 곱해 둔 배율과 그 폰. */
	TWeakObjectPtr<APawn> SpeedScaledPawn;
	float AppliedMoveSpeedScale = 1.f;
};
