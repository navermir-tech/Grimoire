#pragma once

#include "CoreMinimal.h"
#include "GrimAttackGuard.generated.h"

/**
 * 공격의 「받는 법」(Q444 — docs/systems/hunters 「예고」). 지금은 방어막이 없어 표시만 다르다.
 * 나중에 방어막 · 방어막 강화(쳐내기 · 반사)가 이 값을 보고 막을 수 있는지 정한다.
 */
UENUM(BlueprintType)
enum class EGrimAttackGuard : uint8
{
	/** 방어막으로 막을 수 있다(사냥꾼 볼트) — 호박색 고리 */
	Blockable,
	/** 막을 수 없다, 피해야 한다(유적 수호자의 큰 공격) — 붉은 두 겹 고리 · 붉은 바닥 */
	Dodge,
};
