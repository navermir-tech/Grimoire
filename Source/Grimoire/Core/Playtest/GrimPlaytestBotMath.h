#pragma once

#include "CoreMinimal.h"

struct FGrimBossAttack;

/** 자동 플레이어의 순수 계산 — 자동화 테스트 Grimoire.Playtest.* (docs/dev/playtest) */
struct GRIMOIRE_API FGrimBotMath
{
	/** 바라는 땅 위 방향(월드) → 누를 이동 키(앞 · 뒤 · 오른 · 왼). ControlYaw 는 카메라가 보는 쪽 */
	static void MoveKeys(const FVector& WorldDir, float ControlYaw, bool& bW, bool& bS, bool& bA, bool& bD);

	/** 땅 위 원기둥(가운데 · 반지름)이 From → To 선분을 가리는가(2D) */
	static bool IsBlockedByPillar(const FVector& From, const FVector& To, const TArray<FVector>& Pillars, float PillarRadius);

	/**
	 * 빛줄기에서 달아날 곳 고르기. 후보마다 지금(Elapsed)부터 Speed 로 곧게 달려 맞는 동안 빛줄기에 걸리는지 미리 돌려 본다.
	 * 걸리지 않는 후보 가운데 가장 빨리 닿는 곳, 모두 걸리면 가장 늦게 걸리는 곳. 돌려주는 값 = 달려갈 땅 위 점.
	 * OutSafe = 걸리지 않는 길이 있었나
	 */
	static FVector PlanBeamEscape(const FGrimBossAttack& Attack, float Elapsed, const FVector& HornOrigin, float BossYaw, const FVector& Player,
		float Speed, const TArray<FVector>& Pillars, float PillarRadius, bool& OutSafe);

	/** 이 자리에 그대로 서 있으면 빛줄기에 걸리는가(돌려 보기 — 위와 같은 판정) */
	static bool WouldBeamHit(const FGrimBossAttack& Attack, float Elapsed, const FVector& HornOrigin, float BossYaw, const FVector& Start, const FVector& Goal,
		float Speed, const TArray<FVector>& Pillars, float PillarRadius, float* OutHitTime = nullptr);
};
