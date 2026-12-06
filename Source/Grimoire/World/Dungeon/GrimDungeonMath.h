#pragma once

#include "CoreMinimal.h"

/** 던전 계산(순수 — Grimoire.Dungeon.* 테스트). */
struct GRIMOIRE_API FGrimDungeonMath
{
	/** 입구 아래의 던전 자리 */
	static FVector GetOrigin(const FVector& Entrance, double BelowDistance) { return Entrance - FVector(0.0, 0.0, BelowDistance); }

	/** 던전을 띄우는 깊이에 있는가 — 바깥 땅에서는 절대 참이 되지 않는 절반 깊이로 가른다 */
	static bool IsInDungeonDepth(const FVector& Location, const FVector& Entrance, double BelowDistance) { return Location.Z < Entrance.Z - BelowDistance * 0.5; }

	/** 빈 던전을 내릴 때인가 */
	static bool ShouldClose(int32 NumPlayers, float EmptySeconds, float UnloadDelaySeconds) { return NumPlayers == 0 && EmptySeconds >= UnloadDelaySeconds; }

	/** 이 사람이 상자를 열 수 있는가. LastDay = 마지막으로 연 게임 날(없으면 nullptr) */
	static bool CanOpenChest(const int32* LastDay, int32 Today, int32 ResetDays) { return !LastDay || (ResetDays > 0 && Today >= *LastDay + ResetDays); }
};
