#pragma once

#include "CoreMinimal.h"
#include "GameplayEffect.h"
#include "GrimBossEffects.generated.h"

/** 잠든 보스: 피해 GE(UGrimGE_SpellDamage — 마법 · 생물 공격 · 불탐)를 막는 면역(무한). 깨면 뗀다 */
UCLASS()
class GRIMOIRE_API UGrimBossSleepEffect : public UGameplayEffect
{
	GENERATED_BODY()

public:
	UGrimBossSleepEffect();
};

/**
 * 약한 곳 배율 · 겹친 몫 돌려주기(즉시) — 체력에 SetByCaller.Damage 만큼 더한다(음수 = 피해).
 * 피해 계산(상성)을 거치지 않는다: 이미 계산된 피해의 배율이기 때문이다. 맞힌 사람의 ASC 로 걸어 마지막 일격이 그 사람 몫이 된다.
 */
UCLASS()
class GRIMOIRE_API UGrimBossHealthAdjustEffect : public UGameplayEffect
{
	GENERATED_BODY()

public:
	UGrimBossHealthAdjustEffect();
};
