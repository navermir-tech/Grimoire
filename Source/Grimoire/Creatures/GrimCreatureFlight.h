#pragma once

#include "CoreMinimal.h"
#include "GrimCreatureFlight.generated.h"

class AGrimCreature;

/** 나는 종(번개매)의 단계 — 서버만 안다. 손님 화면은 복제된 이동 모드(Flying)와 속도로 같은 동작을 고른다. */
UENUM(BlueprintType)
enum class EGrimCreatureFlightPhase : uint8
{
	/** 땅 — 걷기 · 쉬기는 공통 판단(한가함)이 한다 */
	Ground,
	/** 떠오름 — 순항 높이까지 */
	Takeoff,
	/** 돌아다님 */
	Cruise,
	/** 내려앉음 — 고른 자리로 미끄러져 내려와 발이 닿으면 Ground */
	Land
};

/** 나는 종의 값(종 데이터). bEnabled 가 꺼진 종은 아무것도 달라지지 않는다. */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimCreatureFlightTuning
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight")
	bool bEnabled = false;

	/** 순항 높이(땅에서 발까지). 공중에서 죽으면 전리품 자리를 몸에서 10 m 아래까지만 찾으므로 그보다 낮게 둔다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (ClampMin = "100", Units = "cm"))
	float CruiseHeight = 750.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (ClampMin = "10", Units = "cm/s"))
	float FlySpeed = 700.f;

	/** 떠오를 때 · 내려앉을 자리에 다 왔을 때의 앞으로 가는 속도 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (ClampMin = "10", Units = "cm/s"))
	float SlowSpeed = 220.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (ClampMin = "10", Units = "cm/s"))
	float ClimbSpeed = 260.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (ClampMin = "10", Units = "cm/s"))
	float DescendSpeed = 260.f;

	/** 발이 닿기 직전 내려오는 속도 — 리깅 몸의 GlideDescendSpeed 절반보다 느리면 닿기 전에 날갯짓한다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (ClampMin = "5", Units = "cm/s"))
	float TouchdownSpeed = 45.f;

	/** 높이 차이에 곱해 위아래 속도를 정한다(1/초) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (ClampMin = "0.1"))
	float HeightRate = 1.2f;

	/** 공중에서 도는 빠르기 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (ClampMin = "10"))
	float TurnDegreesPerSecond = 80.f;

	/** 처음 자리 둘레로 이만큼 안을 돌아다닌다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (ClampMin = "100", Units = "cm"))
	float WanderRadius = 2500.f;

	/** 목표에 닿은 것으로 보는 거리(도는 반지름보다 커야 맴돌지 않는다) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (ClampMin = "50", Units = "cm"))
	float GoalRadius = 600.f;

	/** 내려앉을 자리까지 1 m 남을 때마다 이만큼(m) 높이를 남긴다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (ClampMin = "0.05"))
	float ApproachSlope = 0.45f;

	/**
	 * 내려앉을 자리를 보는 쪽 앞, 지금 높이에서 바로 내려가기 시작하는 거리(CalcLandAheadDistance)에서 고른다 — 내려앉는 시간이 높이에 비례한다
	 * (낮게 뛰어올라 짧게 활공하는 종 — 볼퍼팅어 Q391 ①). 꺼 두면 처음 자리 둘레의 먼 곳까지 날아가 미끄러져 내려온다(번개매)
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight")
	bool bLandAhead = false;

	/** 땅에 머무는 시간 · 나는 시간(최소 ~ 최대) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (Units = "s"))
	FVector2D GroundSeconds = FVector2D(10.0, 20.0);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (Units = "s"))
	FVector2D AirSeconds = FVector2D(18.0, 30.0);

	/** 떠오르기 · 내려앉기가 이보다 오래 걸리면(막힘) 순항으로 넘어가 다시 고른다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (ClampMin = "1", Units = "s"))
	float StuckSeconds = 25.f;
};

/** 단계 판단 입력 */
struct FGrimCreatureFlightInput
{
	/** 발에서 땅까지 */
	float Height = 0.f;
	/** 이 단계에 든 뒤 지난 시간 · 이 단계에 머물 시간 */
	float Elapsed = 0.f;
	float Duration = 0.f;
	/** 날아도 되나(싸움 · 잠 · 기절 · 길들임이면 거짓 — 공중이면 내려앉는다) */
	bool bMayFly = true;
	/** 도망 — 땅이면 바로 뜨고, 공중이면 안 내려앉는다 */
	bool bFlee = false;
	/** 발이 땅에 닿았나(걷기 이동 모드) */
	bool bGrounded = true;
};

/** 순수 계산 — Grimoire.Creatures.Flight.Math */
namespace GrimCreatureFlightMath
{
	GRIMOIRE_API EGrimCreatureFlightPhase NextPhase(EGrimCreatureFlightPhase Phase, const FGrimCreatureFlightInput& In, const FGrimCreatureFlightTuning& Tuning);

	/** 바라는 높이로 가는 위아래 속도(위 +). 내려앉는 중(bLanding)이면 땅에 닿을 때까지 TouchdownSpeed 로라도 내려온다 */
	GRIMOIRE_API float CalcVerticalSpeed(float Height, float WantHeight, bool bLanding, const FGrimCreatureFlightTuning& Tuning);

	/** 내려앉는 길에서 남은 거리에 맞는 높이 */
	GRIMOIRE_API float CalcApproachHeight(float Distance, const FGrimCreatureFlightTuning& Tuning);

	/** 앞쪽에 내려앉을 때(bLandAhead) 자리까지의 거리 — CalcApproachHeight 가 이 거리에서 꼭 Height 가 된다(내려앉기에 들자마자 내려가기 시작) */
	GRIMOIRE_API float CalcLandAheadDistance(float Height, const FGrimCreatureFlightTuning& Tuning);

	/** 내려앉는 길에서 앞으로 가는 속도 — 가까울수록 느리다 */
	GRIMOIRE_API float CalcApproachSpeed(float Distance, const FGrimCreatureFlightTuning& Tuning);

	/** 지금 보는 쪽에서 목표 쪽으로 MaxDegrees 만큼만 돌린 방향(수평) */
	GRIMOIRE_API FVector Steer(const FVector& Forward, const FVector& ToGoal, float MaxDegrees);

	GRIMOIRE_API const TCHAR* PhaseName(EGrimCreatureFlightPhase Phase);
}

/**
 * 나는 종의 뇌(서버 — AGrimCreatureAIController 가 하나 들고 있다). 판단 주기마다 Think(단계 · 목표 · 땅 높이), 매 프레임 Tick(방향 · 속도).
 * 이동은 MOVE_Flying 이라 이동 모드 · 자리 · 속도가 캐릭터 이동 복제로 그대로 손님에게 간다. 설계는 docs/systems/creatures 「나는 종」.
 */
struct FGrimCreatureFlightBrain
{
	bool IsAirborne() const { return Phase != EGrimCreatureFlightPhase::Ground; }
	EGrimCreatureFlightPhase GetPhase() const { return Phase; }

	/** 판단 — 단계를 바꾸고 목표 · 땅 높이를 다시 잰다 */
	void Think(AGrimCreature& Creature, const FGrimCreatureFlightTuning& Tuning, bool bMayFly, bool bFlee);

	/** 공중일 때 매 프레임: 몸을 돌리고 속도를 정한다. 땅이면 아무것도 안 한다 */
	void Tick(AGrimCreature& Creature, const FGrimCreatureFlightTuning& Tuning, float DeltaSeconds);

	/** 다음 판단에서 바로 뜨거나(땅) 내려앉는다(공중) — 콘솔 · 시험 */
	void Skip() { PhaseDuration = 0.f; }

	/** 공중에서 죽음 — 이동을 끄는 대신 떨어지게 한다 */
	void HandleDied(AGrimCreature& Creature);

private:
	void EnterPhase(AGrimCreature& Creature, const FGrimCreatureFlightTuning& Tuning, EGrimCreatureFlightPhase NewPhase);
	/** 그 자리의 땅(물이면 수면) 높이. bOutLandable = 설 수 있는 마른 땅 */
	static bool SampleGround(const AGrimCreature& Creature, const FVector& Point, float TraceUp, float& OutZ, bool& bOutLandable);
	static FVector PickPoint(const AGrimCreature& Creature, float Radius);
	/** 설 수 있는 마른 땅 가운데 먼 것(길게 미끄러져 내려온다). 없으면 뜬 자리. bLandAhead 면 먼저 보는 쪽 앞에서 찾는다 */
	FVector PickLandSpot(const AGrimCreature& Creature, const FGrimCreatureFlightTuning& Tuning) const;

	EGrimCreatureFlightPhase Phase = EGrimCreatureFlightPhase::Ground;
	/** 이 단계에 든 시각(음수 = 아직 처음 판단 전) */
	double PhaseStart = -1.0;
	float PhaseDuration = 0.f;
	FVector Goal = FVector::ZeroVector;
	FVector LandSpot = FVector::ZeroVector;
	/** 뜬 자리 — 내려앉을 데를 못 찾으면 여기로 돌아온다 */
	FVector TakeoffSpot = FVector::ZeroVector;
	double GoalUntil = 0.0;
	float GroundZ = 0.f;
	/** 앞으로 가는 속도(부드럽게 바뀜) */
	float ForwardSpeed = 0.f;
};
