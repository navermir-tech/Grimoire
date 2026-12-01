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

/**
 * 혼란(세이렌 노래 — Q302) — Status.Confused + 걸음 배율 SetByCaller MoveScale.
 * 비틀거림 씨드 = **효과 레벨**(서버가 정함). SetByCaller 는 TMap 이라 클라이언트로 복제되지 않아 레벨(복제되는 float, 2^20 안은 정확)에 싣는다.
 * 레벨은 이 효과의 다른 값에 쓰지 않는다(걸음 배율 · 시간은 SetByCaller — 서버에서 계산되어 속성 · 길이로 복제). 시작 = 효과의 서버 시작 시각.
 * 소유 기기가 둘로 같은 흔들림 입력을 만들어 더한다(UGrimCreatureStatusFXSubsystem — 이동 예측 그대로).
 */
UCLASS()
class GRIMOIRE_API UGrimCreatureConfuseEffect : public UGameplayEffect
{
	GENERATED_BODY()

public:
	UGrimCreatureConfuseEffect();
};

namespace GrimCreatureEffects
{
	GRIMOIRE_API extern const FName DurationName;
	GRIMOIRE_API extern const FName MoveScaleName;
	/** 혼란 비틀거림 씨드의 범위(효과 레벨에 싣는다 — float 로 정확한 정수) */
	constexpr int32 MaxSeed = (1 << 20) - 1;
}
