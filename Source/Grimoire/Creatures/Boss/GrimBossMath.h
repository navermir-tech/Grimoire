#pragma once

#include "CoreMinimal.h"
#include "Creatures/Boss/GrimBossTypes.h"

/** 한 번의 맞음을 어떻게 셀지 — 더 줄 피해와 돌려줄 피해 */
struct FGrimBossHitResult
{
	/** 약한 곳 배율로 더 줄 피해(≥ 0) */
	float Bonus = 0.f;
	/** 한 마법이 몸과 뿔을 함께 맞혀 두 번 들어간 몫(≥ 0) — 돌려준다 */
	float Refund = 0.f;
};

/**
 * 약한 곳 장부(서버). 마법이 맞으면 「피해 → 자극」 차례로 온다(UGrimSpellAbility::ApplySpellHit) —
 * 피해가 들어오면 적어 두고, 바로 뒤의 자극이 몸에서 왔는지 뿔에서 왔는지로 그 피해의 자리를 정한다.
 * 같은 사람 · 같은 프레임에 몸과 뿔이 함께 맞으면(부채꼴 · 줄기) 한 번으로 친다.
 */
struct GRIMOIRE_API FGrimBossHitLedger
{
	void NoteDamage(const void* Source, float Amount, uint64 Frame);
	FGrimBossHitResult NoteHit(const void* Source, uint64 Frame, bool bHorn, bool bExposed, float Multiplier);
	void Reset() { Entries.Reset(); }

private:
	struct FEntry
	{
		uint64 Frame = 0;
		float Pending = 0.f;
		bool bBody = false;
		bool bHorn = false;
		bool bBonusGiven = false;
		float BodyDamage = 0.f;
	};
	FEntry& Get(const void* Source, uint64 Frame);
	TMap<const void*, FEntry> Entries;
};

/** 보스 계산(순수 — Grimoire.Boss.* 테스트). docs/systems/ruin-guardian */
struct GRIMOIRE_API FGrimBossMath
{
	/** 사람 수 → 체력 배율. 점 사이는 곧게, 첫 점 아래 · 끝 점 위는 그 점의 값. 점이 없으면 1 */
	static float HealthScaleFor(const TArray<FGrimBossHealthPoint>& Points, int32 Players);

	/** 잠든 보스가 깨어날 때인가 — 가장 가까운 사람이 방 가운데에서 WakeRadius 안이거나 맞았다 */
	static bool ShouldWake(EGrimBossPhase Phase, float NearestToHome, float WakeRadius, bool bHit) { return Phase == EGrimBossPhase::Asleep && (bHit || NearestToHome <= WakeRadius); }

	/** 잠들어 있는 동안만 피해를 안 받는다 */
	static bool IsImmune(EGrimBossPhase Phase) { return Phase == EGrimBossPhase::Asleep; }

	/** 약한 곳이 드러났나 — 지친 동안만 */
	static bool IsExposed(EGrimBossPhase Phase) { return Phase == EGrimBossPhase::Tired; }

	/** 맞은 피해에 곱할 값: 지친 동안 뿔이면 Multiplier, 아니면 1 */
	static float DamageMultiplier(EGrimBossPhase Phase, bool bHorn, float Multiplier) { return bHorn && IsExposed(Phase) ? FMath::Max(1.f, Multiplier) : 1.f; }

	/** 체력이 처음 반 아래로 갔나(한 번만) */
	static bool ShouldEnrage(bool bAlreadyEnraged, float HealthRatio, float Threshold) { return !bAlreadyEnraged && HealthRatio > 0.f && HealthRatio < Threshold; }

	/** 깨어 있는 보스가 처음으로 돌아갈 때인가 — 방 안에 선 사람이 ResetSeconds 동안 없었다 */
	static bool ShouldReset(EGrimBossPhase Phase, float EmptySeconds, float ResetSeconds) { return Phase != EGrimBossPhase::Asleep && Phase != EGrimBossPhase::Dead && EmptySeconds >= ResetSeconds; }

	/** 다음 공격(표의 줄 번호). 거리 · 성남 · 몇 번에 한 번을 보고 줄 순서대로 첫 것. 없으면 INDEX_NONE(다가간다) */
	static int32 ChooseAttack(const TArray<FGrimBossAttack>& Attacks, float Distance, bool bEnraged, int32 AttackCount);

	/** 공격이 맞히는 때인가(시작에서 지난 초) */
	static bool IsAttackActive(const FGrimBossAttack& Attack, float Elapsed) { return Elapsed >= Attack.WindupSeconds && Elapsed < Attack.WindupSeconds + Attack.ActiveSeconds; }

	/** 빛줄기의 고개 각(도, 몸이 보는 쪽 기준 +오른쪽): 예고 동안 +Sweep, 맞는 동안 +Sweep → −Sweep, 뒤로 −Sweep */
	static float BeamYawAt(const FGrimBossAttack& Attack, float Elapsed);

	/** 이 점이 빛줄기(원점 · 방향 각 · 길이 · 반폭) 안인가 — 땅 위 2D, Pad = 맞는 몸 반지름(cm) */
	static bool IsInBeam(const FVector& Origin, float YawDegrees, const FVector& Point, float Range, float HalfWidthDegrees, float Pad);
};
