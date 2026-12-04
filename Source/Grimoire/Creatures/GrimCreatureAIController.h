#pragma once

#include "CoreMinimal.h"
#include "AIController.h"
#include "Creatures/GrimCreatureTypes.h"
#include "Creatures/GrimCreatureMath.h"
#include "Creatures/GrimCreatureFlight.h"
#include "Creatures/Work/GrimWorkBrain.h"
#include "GrimCreatureAIController.generated.h"

class AGrimCreature;

/**
 * 생물 AI(서버). ThinkInterval 마다 감각을 모아(FGrimCreatureSenses) 순수 판단 GrimCreatureMath::Decide 로 상태를 고르고,
 * 매 프레임 목표 지점으로 AddMovementInput(내비 메시 없이 곧게 — 지형 통합 때 MoveTo 로 바꿀 자리).
 * StateTree · BT 를 쓰지 않은 까닭은 docs/systems/creatures 「AI」.
 */
UCLASS()
class GRIMOIRE_API AGrimCreatureAIController : public AAIController
{
	GENERATED_BODY()

public:
	AGrimCreatureAIController();

	virtual void Tick(float DeltaSeconds) override;

	/** 마지막 판단에 쓴 감각(덤프) */
	const FGrimCreatureSenses& GetLastSenses() const { return LastSenses; }

	/** 서버: 지금 바로 판단(콘솔 · 시험) */
	void ThinkNow() { Think(); }

	/** 나는 종의 단계(덤프 · 시험) */
	EGrimCreatureFlightPhase GetFlightPhase() const { return Flight.GetPhase(); }

	/** 서버: 땅이면 바로 뜨고, 날고 있으면 내려앉는다(콘솔 · 시험) */
	void SkipFlightPhase() { Flight.Skip(); }

protected:
	virtual void OnPossess(APawn* InPawn) override;
	virtual void OnUnPossess() override;

private:
	void Think();
	/** 길들인 생물(갈래 T): GrimTamingMath::DecideTamed — 탔음 · 기절 · 불 · 맞음 · 기다리기 · 따라오기 */
	void ThinkTamed(AGrimCreature* Creature);
	void GatherSenses(AGrimCreature* Creature, FGrimCreatureSenses& OutSenses);
	void MoveTowards(const FVector& Goal, float Acceptance);
	void StopMoving();
	bool IsDark() const;
	/** 이 점에서 불빛 반경(LightAvoidRadius) 안의 가장 가까운 켜진 것(State.Burning) — 등잔 · 모닥불 · 타는 것(Q203) */
	AActor* FindLitLightNear(const FVector& Point, const AActor* IgnoreA, const AActor* IgnoreB) const;
	/** 종 행동 상태(Stunned · Buried · Emerging · Sing · Wary)를 처리했으면 true */
	bool ThinkBehavior(AGrimCreature* Creature, EGrimCreatureAIState& InOutState);
	/** 길들인 방범(세이렌): 지키는 곳(거점 영역 · 없으면 집 둘레) 안의 침입자 · 주인을 때린 상대를 알리고 · 노래로 붙잡고 · 싸운다. 처리했으면 true */
	bool ThinkGuard(AGrimCreature* Creature);

	/** 나는 종(번개매): 떠오름 · 돌아다님 · 내려앉음. 공중이라 공통 판단을 건너뛰면 true */
	bool ThinkFlight(AGrimCreature* Creature, bool bMayFly, bool bFlee);
	void HandlePawnDied(AGrimCreature* Creature, AActor* Killer);

	FTimerHandle ThinkTimer;
	FGrimCreatureFlightBrain Flight;
	/** 거점 일(M5 W) — 배회할 차례일 때만 */
	FGrimWorkBrain Work;
	FGrimCreatureSenses LastSenses;

	EGrimCreatureAIState CalmState = EGrimCreatureAIState::Idle;
	double CalmUntil = 0.0;

	FVector MoveGoal = FVector::ZeroVector;
	float MoveAcceptance = 50.f;
	bool bHasMoveGoal = false;

	// 감각을 모을 때 찾은 것들
	TWeakObjectPtr<AActor> NearestPlayer;
	float NearestPlayerDistance = TNumericLimits<float>::Max();
	TWeakObjectPtr<AActor> NearestPredator;
	TWeakObjectPtr<AActor> BestPrey;
	TWeakObjectPtr<AActor> NearestLight;
	bool bLightSeen = false;

	// 종 행동
	/** 싸울 상대 · 먹이가 들어가 있는 불빛(빛 피하는 종) */
	TWeakObjectPtr<AActor> FightTargetLight;
	TWeakObjectPtr<AActor> PreyLight;
	/** 전투가 끝났다고 본 때(다시 묻힘 Q301 — 음수 = 아직 전투 중) */
	double CalmSince = -1.0;
	double NextWarnCryTime = 0.0;
	double NextGuardAlertTime = 0.0;
	/** 기다리기 방범의 중심(명령을 받은 자리) */
	FVector GuardAnchor = FVector::ZeroVector;
	bool bGuardAnchorSet = false;
};
