#pragma once

#include "CoreMinimal.h"
#include "GameplayEffect.h"
#include "GrimCreatureEffects.generated.h"

/**
 * 생물 소리가 플레이어에게 거는 상태(docs/spec/creature-behaviors).
 * 시간 · 배율은 SetByCaller(종 정의의 Burrow · Song). 플레이어 ASC(PlayerState, Mixed 복제)에 걸리므로 소유 클라이언트가 태그 · 걸음 배율을 받는다.
 */

/** 기절(맨드레이크 비명) — Status.Stunned(시전 · 주먹질 막음 — CastBlockingTags) + 걸음 배율 0(바닥 0.01). 시간 = SetByCaller Duration */
UCLASS()
class GRIMOIRE_API UGrimCreatureStunEffect : public UGameplayEffect
{
	GENERATED_BODY()

public:
	UGrimCreatureStunEffect();
};

/** 이끌림(세이렌 노래) — Status.Lured + 걸음 배율 SetByCaller MoveScale. 끌려가는 입력은 노래한 세이렌이 소유 클라이언트에서 더한다(효과 원인 = 세이렌) */
UCLASS()
class GRIMOIRE_API UGrimCreatureLureEffect : public UGameplayEffect
{
	GENERATED_BODY()

public:
	UGrimCreatureLureEffect();
};

namespace GrimCreatureEffects
{
	GRIMOIRE_API extern const FName DurationName;
	GRIMOIRE_API extern const FName MoveScaleName;
}
