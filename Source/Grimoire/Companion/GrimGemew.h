#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "AbilitySystemInterface.h"
#include "Core/GrimElementalTypes.h"
#include "Core/GrimInteractable.h"
#include "Companion/GrimCompanionTypes.h"
#include "Companion/GrimCompanionMath.h"
#include "GrimGemew.generated.h"

class UAbilitySystemComponent;
class UStaticMeshComponent;
class UWidgetComponent;
class APlayerState;
class AGrimItemPickup;
class AGrimBed;
class UGrimCompanionComponent;

/**
 * 젬냥 — 계약 전 동행(docs/spec/companion · docs/systems/companion). 플레이어마다 한 마리, 서버 권위.
 * - 생물 폰(AGrimCreature)과 따로 된 캐릭터다: 세계 생물 상한 · 생태계 · 조준 · 파크툼 · 사냥감 목록에 들지 않는다(Q262 「따로 한 자리」).
 * - 서버 상태 기계(EGrimGemewState) + 순수 판단 함수(GrimCompanionMath) — 생물 AI 와 같은 방식. 수치는 UGrimCompanionSettings · CSV.
 * - 주인만 돕는다: 선물은 주인 발치 · 주인만 잠깐 줍기, 알리기 대사 · 자막은 주인 연결로만(UGrimCompanionComponent 의 Client RPC).
 *   남에게는 몸짓 · 결정 빛 · 말 없는 소리만(복제된 상태 · 번호를 보고 각 기기가 낸다).
 * - 기분은 연출만(Q264) — 돕기 규칙(선물 · 알리기의 빈도)은 기분을 보지 않는다.
 * - 애님: UGrimGemewAnimInstance(C++ — 몸 상태 섞기 + 얼굴 덧칠 + 날개 섞기 + 고개 돌리기)가 복제된 값만 읽는다.
 */
UCLASS(NotBlueprintable)
class GRIMOIRE_API AGrimGemew : public ACharacter, public IAbilitySystemInterface, public IGrimElementalReceiver, public IGrimInteractable
{
	GENERATED_BODY()

public:
	AGrimGemew(const FObjectInitializer& ObjectInitializer);

	/** 서버: 주인 곁(또는 첫 밤 모닥불)에 하나 놓는다 */
	static AGrimGemew* SpawnFor(UGrimCompanionComponent* Companion, const FVector& FootLocation, float Yaw, EGrimGemewState StartState);

	// IAbilitySystemInterface
	virtual UAbilitySystemComponent* GetAbilitySystemComponent() const override { return AbilitySystem; }

	// IGrimElementalReceiver — 물 자극만 받는다(젖음 → 투덜, 새 규칙 없음). 다른 속성은 무시(동행은 다치지 않는다)
	virtual void ApplyElementalStimulus(const FGrimElementalStimulus& Stimulus, AActor* StimulusInstigator) override;
	virtual float GetElementalStateIntensity(const FGameplayTag& StateTag) const override;

	// IGrimInteractable — F = 쓰다듬기(주인 — 좋아함, 남 — 피함)
	virtual bool GetInteractionOffer(const APawn* Pawn, FGrimInteractionOffer& OutOffer) const override;
	virtual bool Interact(APawn* Pawn, int32 Token) override;

	virtual void Tick(float DeltaSeconds) override;

	// ── 조회(모든 기기 — 복제된 값) ──

	APlayerState* GetOwnerPlayerState() const { return OwnerPlayerState; }
	EGrimGemewState GetState() const { return State; }
	EGrimGemewFly GetFly() const { return Fly; }
	EGrimGemewMood GetMood() const { return Mood; }
	EGrimGemewEmote GetEmote() const { return Emote; }
	uint8 GetEmoteSerial() const { return EmoteSerial; }
	FName GetCarriedItem() const { return CarriedItem; }
	const FString& GetPetName() const { return PetName; }
	/** 바라볼 곳(LookUntil 이 지금 서버 시각보다 뒤일 때만) */
	bool GetLookTarget(FVector& OutTarget) const;
	/** 말하는 중(입 움직임) — 말 시작 서버 시각 · 길이 */
	bool IsSpeaking() const;
	/** 지금 서버 월드 시각(GameState 기준 — 서버 · 클라이언트 같은 눈금) */
	double GetServerNow() const;
	/** 보일 이름(지어 준 이름, 없으면 「젬냥」) */
	FString GetDisplayName() const;

	// ── 서버 ──

	/** 서버: 주인 요청(UGrimCompanionComponent RPC 가 부른다) */
	void ServerCommandWait();
	void ServerCommandFollow();
	void ServerPet(APawn* ByPawn);
	bool ServerFeed(FName ItemId);
	void ServerSetName(const FString& NewName);

	/** 서버: 튜토리얼 22단계 — 깨어 따라오기 시작 */
	void ServerStartFollowing(bool bWithGreeting);

	/** 서버: 지금 바로 선물 하나(콘솔 · 시험) */
	void ServerForceGift();

	/** 서버: 갈래 하나를 말한다(쉬는 시간 · 싸움 · 기분 규칙대로). 말했으면 true */
	bool ServerSpeak(FName Branch, bool bIgnoreCooldown = false);

	/** 서버: 기분 사건(GemewMood.csv 행 이름) */
	bool ServerMoodEvent(FName EventId);

	/** 서버(점검 · 촬영): 기분을 Seconds 동안 이것으로 붙잡는다(기분 여덟 색 보드 — Grim.Gemew.ForceMood) */
	void ServerForceMood(EGrimGemewMood InMood, float Seconds);

	/** 서버: 한 번 몸짓(모두에게) */
	void ServerEmote(EGrimGemewEmote NewEmote);

	/** 서버: 주인 곁으로 옮긴다(콘솔 · 막힘) */
	void ServerTeleportToOwner();

	/** 서버 덤프 한 줄(Grim.Gemew.Dump) */
	FString DescribeServer() const;
	/** 이 기기 덤프 한 줄(복제된 값) */
	FString DescribeLocal() const;

	/** 서버: 기분 · 유대 상태(컴포넌트 세이브) */
	const FGrimGemewMoodState& GetMoodState() const { return MoodState; }
	void SetMoodStateServer(float InMood, float InBond);

	/** 서버: 지금 준 선물 수 · 알린 수(점검) */
	int32 GetGiftCount() const { return GiftCount; }
	int32 GetCalloutCount() const { return CalloutCount; }
	EGrimGemewMove GetLastMove() const { return LastMove; }

	EGrimGemewStep GetStep() const { return Step; }

	/** 애님이 쓰는 지금 이동 속도(수평) */
	float GetGroundSpeed() const;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UFUNCTION()
	void OnRep_Look();
	UFUNCTION()
	void OnRep_Carried();
	UFUNCTION()
	void OnRep_PetName();
	UFUNCTION()
	void OnRep_Mood();
	UFUNCTION()
	void OnRep_Speak();
	UFUNCTION()
	void OnRep_Emote();

	UPROPERTY(VisibleAnywhere, Category = "Components")
	TObjectPtr<UAbilitySystemComponent> AbilitySystem;

	/** 입 소켓에 문 선물(각 기기 — CarriedItem 을 보고) */
	UPROPERTY(VisibleAnywhere, Category = "Components")
	TObjectPtr<UStaticMeshComponent> CarryMesh;

	/** 머리 위 이름표(화면 공간 — 지어 준 이름이 있을 때) */
	UPROPERTY(VisibleAnywhere, Category = "Components")
	TObjectPtr<UWidgetComponent> NameTag;

private:
	friend class UGrimCompanionComponent;

	// ── 복제 ──

	UPROPERTY(Replicated)
	TObjectPtr<APlayerState> OwnerPlayerState;

	UPROPERTY(Replicated)
	EGrimGemewState State = EGrimGemewState::Follow;

	UPROPERTY(Replicated)
	EGrimGemewFly Fly = EGrimGemewFly::None;

	UPROPERTY(Replicated)
	EGrimGemewStep Step = EGrimGemewStep::None;

	UPROPERTY(ReplicatedUsing = OnRep_Mood)
	EGrimGemewMood Mood = EGrimGemewMood::Calm;

	UPROPERTY(ReplicatedUsing = OnRep_Emote)
	EGrimGemewEmote Emote = EGrimGemewEmote::None;

	UPROPERTY(ReplicatedUsing = OnRep_Emote)
	uint8 EmoteSerial = 0;

	UPROPERTY(ReplicatedUsing = OnRep_Carried)
	FName CarriedItem;

	UPROPERTY(ReplicatedUsing = OnRep_PetName)
	FString PetName;

	UPROPERTY(ReplicatedUsing = OnRep_Look)
	FVector_NetQuantize LookTarget;

	UPROPERTY(ReplicatedUsing = OnRep_Look)
	float LookUntil = -1.f;

	/** 말 시작(서버 시각) · 길이 — 모두에게 입 움직임 · 말 없는 소리 */
	UPROPERTY(ReplicatedUsing = OnRep_Speak)
	float SpeakStart = -1.f;

	UPROPERTY(Replicated)
	float SpeakSeconds = 0.f;

	/** 개체 차이 씨앗(결정 색 조합) */
	UPROPERTY(Replicated)
	int32 Seed = 0;

	// ── 서버 상태 ──

	TWeakObjectPtr<UGrimCompanionComponent> Companion;
	FGrimGemewMoodState MoodState;
	FTimerHandle ThinkTimer;
	FTimerHandle ScanTimer;
	FTimerHandle MoodTimer;

	double StateSince = 0.0;
	double StateUntil = 0.0;
	EGrimGemewMove LastMove = EGrimGemewMove::Stay;
	bool bRightSide = true;
	FVector MoveTarget = FVector::ZeroVector;
	/** 이번 틱에 움직일 방향 · 세기(서버 Tick 이 AddMovementInput) */
	FVector DesiredInput = FVector::ZeroVector;
	float DesiredSpeed = 0.f;
	float BlockedSeconds = 0.f;
	double OwnerFallSince = -1.0;
	double FlyPhaseUntil = 0.0;
	/** 막혀서 날 때 오를 높이(발 Z) */
	float FlyClimbZ = 0.f;
	double EmoteHoverUntil = 0.0;
	double PetHoldUntil = 0.0;
	// 날아 따라가기(주인이 움직이는 동안 — 뜨고 내리기 머뭇거림)
	float OwnerSpeedSmoothed = 0.f;
	double OwnerMovingSince = -1.0;
	double OwnerStillSince = 0.0;
	FVector OwnerMoveStart = FVector::ZeroVector;
	/** 날아 따라가기를 시작한 · 땅에 내린 때 */
	double EscortSince = -1.0;
	double GroundSince = 0.0;
	/** 마지막 천장 검사(무거우니 판단 때만) */
	bool bLowCeiling = false;
	TWeakObjectPtr<APawn> FacePawn;
	// 걷기 출발 · 멈춤 · 제자리 돌기(GrimGemewStep.cpp)
	float StepTime = 0.f;
	float StepYawScale = 1.f;
	float StepStartYaw = 0.f;
	float WalkPhase = 0.f;
	/** 지난 프레임의 걷기 위상이 애님에서 왔나(아니면 시간으로 셈) */
	bool bWalkPhasePlayed = false;
	bool bStepWalking = false;
	FVector StepDirection = FVector::ZeroVector;

	// 선물
	double NextGiftTime = 0.0;
	FVector GiftSpot = FVector::ZeroVector;
	FName PendingGiftItem;
	int32 PendingGiftCount = 0;
	bool bGiftFromHarvest = false;
	bool bGiftDropped = false;
	bool bGiftPicked = false;
	TWeakObjectPtr<AGrimItemPickup> LastGiftPickup;
	double LastGiftExpire = 0.0;
	int32 GiftCount = 0;

	// 알리기
	TMap<FName, double> BranchLastTime;
	TMap<FName, int32> BranchLastVariant;
	TMap<TWeakObjectPtr<AActor>, double> CalledActors;
	TMap<FString, double> CalledPoints;
	bool bWeatherDanger = false;
	int32 CalloutCount = 0;

	// 쉼 · 곁잠 · 모닥불
	TWeakObjectPtr<AGrimBed> SleepBed;
	double OwnerSleepSince = -1.0;
	EGrimGemewMood ForcedMood = EGrimGemewMood::Calm;
	double ForcedMoodUntil = -1.0;
	bool bOwnerWasSleeping = false;
	double OwnerIdleSince = 0.0;
	/** 서버: 제자리에 선 때 — SitAfterSeconds 넘게 서 있었으면 앉아 있다고 본다 */
	double StillSince = 0.0;
	/** 서버: 쓰다듬기로 앉아 있는 동안 */
	double PurrUntil = 0.0;
	FVector OwnerLastLocation = FVector::ZeroVector;
	TWeakObjectPtr<AActor> CampfireActor;
	double WaitSince = 0.0;
	bool bAloneNoticed = false;

	// 기분
	bool bWasOwnerInCombat = false;
	double CombatSince = 0.0;
	double WetUntil = -1.0;
	int32 PetsToday = 0;
	int32 PetsDay = -1;
	EGrimGemewState StateBeforeDodge = EGrimGemewState::Follow;

	// 각 기기
	double LastNonVerbalTime = -10.0;
	/** 남의 기기 말 없는 Talk 소리(Q330 「가끔」) */
	double LastOthersTalkTime = -1.0;

	void InitServer(UGrimCompanionComponent* InCompanion, EGrimGemewState StartState);
	void ApplyBodyLocal();
	void RefreshCarryMesh();
	void RefreshNameTag();
	void RefreshCrystal();
	void PlayNonVerbal(FName Kind);

	void SetState(EGrimGemewState NewState, float Seconds = 0.f);
	void SetFly(EGrimGemewFly NewFly);
	void SetStep(EGrimGemewStep NewStep, float YawScale = 1.f);
	/** 제자리 돌기를 시작(모자란 각이면 false) */
	bool TryTurn(float WantYaw);
	/** 불 곁에 웅크릴 때 몸이 볼 방향(얼굴이 몸 뒤로 말리므로 그만큼 돌려) */
	float GetCurlYaw(const AActor* Fire) const;
	/** 몸 가운데(네 다리 사이)를 그대로 두고 돈다 — 액터 원점은 엉덩이 뒤라 그냥 돌리면 앞발이 쓸린다 */
	void RotateAboutBody(float Yaw);
	/** 이번 틱 이동을 이 층이 맡았으면 true */
	bool TickStep(float DeltaSeconds);
	void TickFace(float DeltaSeconds);
	void SetMoodTag(EGrimGemewMood NewMood);
	void SetAbilityTag(EGrimGemewState ForState);
	void SetLook(const FVector& Target, float Seconds);

	void Think();
	void ThinkFollow(APawn* OwnerPawn, double Now);
	void ThinkGift(APawn* OwnerPawn, double Now);
	void ThinkRest(APawn* OwnerPawn, double Now);
	void ThinkWait(APawn* OwnerPawn, double Now);
	/** 목표 자리로 움직이기(걷기 · 뛰기 · 날기 판단 포함) — 도착했으면 true */
	bool MoveToward(const FVector& TargetFeet, float StopDistance, APawn* OwnerPawn, double Now, bool bTargetIsOwner);
	void ApplyMove(EGrimGemewMove Move, const FVector& TargetFeet, double Now);
	void StopMoving();
	bool StartGift(APawn* OwnerPawn, double Now);
	void DropGift(APawn* OwnerPawn);
	void ScheduleNextGift(double Now);
	void Scan();
	void TickMoodServer();
	void TeleportNear(const FVector& Feet, float Yaw);

	FVector GetFeet() const;
	static FVector GetPawnFeet(const APawn* Pawn);
	bool IsOwnerSleeping(APawn* OwnerPawn) const;
	bool IsOwnerInCombat(APawn* OwnerPawn) const;
	bool IsWaterBelow(const FVector& Location, float& OutSurfaceZ) const;
	AGrimBed* FindOwnerBed(APawn* OwnerPawn) const;
	AActor* FindLitCampfire(const FVector& Near, float Radius) const;
	int32 GetGameDay() const;
	float GetGameHour() const;
	FString GetOwnerKey() const;
};
