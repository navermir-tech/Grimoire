#pragma once

#include "CoreMinimal.h"
#include "Creatures/GrimCreatureAIController.h"
#include "GrimBossAIController.generated.h"

class AGrimBossCreature;
struct FGrimBossAttack;
struct FGrimBossRow;

/**
 * 보스 AI(서버) — 생물 AI 를 물려받되 생물의 판단(ThinkTimer)은 끄고 보스의 판단만 한다(docs/systems/ruin-guardian 「상태」).
 * 잠듦 → 깨어남 → 준비 → 공격(예고 → 맞음) → 지침(약한 곳) → 준비 …, 체력 반 아래에서 한 번 성남, 방이 비면 처음으로.
 * 컨트롤러 틱은 생물의 액터 틱이 꺼져 있어도(화면 없는 서버) 돈다.
 */
UCLASS()
class GRIMOIRE_API AGrimBossAIController : public AGrimCreatureAIController
{
	GENERATED_BODY()

public:
	AGrimBossAIController();

	virtual void Tick(float DeltaSeconds) override;

	// ── 콘솔 · 시험(서버) ──

	/** 잠든 보스를 지금 깨운다 */
	void ForceWake();
	/** 지금 지친 상태로(약한 곳 시험) */
	void ForceTired();
	/** 깨어 있으면 표의 공격 하나를 지금(가장 가까운 사람에게 — 화면 확인) */
	void ForceAttack(int32 Index);
	/** 처음으로(집 · 가득 찬 체력 · 잠듦) */
	void ResetToSleep();
	/** 판단을 멈춘다(상태는 그대로 — 견주기) */
	void SetHold(bool bInHold) { bHold = bInHold; }
	bool IsHolding() const { return bHold; }

	int32 GetAttackCount() const { return AttackCount; }
	float GetEmptySeconds() const { return EmptySeconds; }
	/** 깨어날 때 센 사람 수 */
	int32 GetWakePlayers() const { return WakePlayers; }
	/** 성난 횟수(한 번이어야 한다) */
	int32 GetEnrageCount() const { return EnrageCount; }

	/** 방 안에서 싸울 수 있는 사람(살아 있고 쓰러지지 않음) */
	static void GatherPlayers(const AGrimBossCreature* Boss, float Radius, TArray<APawn*>& OutPlayers);
	/** 사람이 쓰러졌는가(쓰러짐 표지 · 체력 0) */
	static bool IsPlayerDown(const APawn* Player);

protected:
	virtual void OnPossess(APawn* InPawn) override;

private:
	void TickBoss(AGrimBossCreature* Boss, const FGrimBossRow& Row, float DeltaSeconds);
	void StartWake(AGrimBossCreature* Boss, const FGrimBossRow& Row);
	void StartAttack(AGrimBossCreature* Boss, const FGrimBossRow& Row, int32 Index, APawn* InTarget);
	void TickAttack(AGrimBossCreature* Boss, const FGrimBossRow& Row, const FGrimBossAttack& Attack, float DeltaSeconds);
	void FinishAttack(AGrimBossCreature* Boss, const FGrimBossRow& Row);
	void EndCharge(AGrimBossCreature* Boss);
	void HitPlayer(AGrimBossCreature* Boss, APawn* Player, const FGrimBossAttack& Attack, const FVector& Push);
	/** 서서 돈다 — 남은 각(도) */
	float TurnTowards(AGrimBossCreature* Boss, const FVector& Point, float TurnRate, float DeltaSeconds) const;
	APawn* PickTarget(const AGrimBossCreature* Boss, const TArray<APawn*>& Players) const;

	TWeakObjectPtr<APawn> Target;
	TSet<TWeakObjectPtr<APawn>> HitThisAttack;
	FVector ChargeStart = FVector::ZeroVector;
	FVector ChargeDir = FVector::ForwardVector;
	FVector LastChargeLocation = FVector::ZeroVector;
	float StuckSeconds = 0.f;
	bool bCharging = false;
	bool bStompDone = false;
	float SavedMaxAcceleration = 0.f;
	int32 AttackCount = 0;
	float EmptySeconds = 0.f;
	int32 WakePlayers = 0;
	int32 EnrageCount = 0;
	bool bHold = false;
	bool bLoggedTamed = false;
};
