#pragma once

#include "CoreMinimal.h"

/** 마법 수치 계산 — 어빌리티 · 피해 계산 · 테스트가 같은 식을 쓴다. 수치 자체는 데이터에 있다. */
namespace GrimMagicMath
{
	/** 완드 마나 효율(0 = 그대로, 0.2 = 20% 절약)을 반영한 비용. 음수가 되지 않는다. */
	inline float CalcManaCost(float BaseCost, float ManaEfficiency)
	{
		return FMath::Max(0.f, BaseCost * (1.f - FMath::Clamp(ManaEfficiency, 0.f, 1.f)));
	}

	/**
	 * 쿨다운(재사용 대기) = 기본 쿨다운 × 숙련도 배율. 쿨다운을 줄이는 것은 숙련도뿐이다(Q166) —
	 * 시전 속도(완드 · 인챈트 · 성장 트리 · 추위)는 쿨다운에 걸리지 않는다.
	 */
	inline float CalcCooldown(float BaseCooldown, float ProficiencyMultiplier)
	{
		return FMath::Max(0.f, BaseCooldown) * FMath::Max(0.f, ProficiencyMultiplier);
	}

	/**
	 * 시전 시간 = 기본 시전 시간 ÷ 시전 속도(1 = 그대로, 2 = 두 배 빠름 — Q166). 기본 시전 시간이 MinCastTime 보다 짧으면
	 * 즉발로 보고 그대로 둔다(시전 속도가 즉발 마법을 바꾸지 않는다). 음수는 0.
	 */
	inline float CalcCastTime(float BaseCastTime, float CastSpeed, float MinCastTime)
	{
		const float Base = FMath::Max(0.f, BaseCastTime);
		if (Base <= 0.f || Base < MinCastTime)
		{
			return Base;
		}
		return Base / FMath::Max(CastSpeed, KINDA_SMALL_NUMBER);
	}

	inline bool CanAfford(float CurrentMana, float Cost)
	{
		return CurrentMana + KINDA_SMALL_NUMBER >= Cost;
	}

	/** 최종 피해 = 기본 피해 × 완드 속성 위력 × 상성. */
	inline float CalcDamage(float BaseDamage, float WandPower, float Affinity)
	{
		return FMath::Max(0.f, BaseDamage * WandPower * Affinity);
	}
}
