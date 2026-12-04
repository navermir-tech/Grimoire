#pragma once

#include "CoreMinimal.h"
#include "World/Dungeon/GrimDungeonSettings.h"

/** 던전 자리 계산(순수 — Grimoire.Dungeon.* 테스트). */
struct GRIMOIRE_API FGrimDungeonMath
{
	static FVector GetOrigin(EGrimDungeonPlace Place, const FVector& Entrance, double FarDistance, double BelowDistance);

	/** 던전을 띄우는 쪽에 있는가 — 바깥 땅에서는 절대 참이 되지 않는 거리(두 자리의 절반)로 가른다 */
	static bool IsInDungeonArea(const FVector& Location, const FVector& Entrance, double FarDistance, double BelowDistance);
};
