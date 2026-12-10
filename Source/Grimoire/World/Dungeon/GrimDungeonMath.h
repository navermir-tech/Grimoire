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

	/** 떨어짐 피해 — 최대 HP 의 Fraction, 단 HP 1 은 남긴다(떨어져 쓰러지지 않는다) */
	static float GetFallDamage(float Health, float MaxHealth, float Fraction) { return FMath::Max(0.f, FMath::Min(MaxHealth * Fraction, Health - 1.f)); }

	/** 적 표지에 설까 — bPartyOnly(태그 Party) 표지는 사람이 PartyPlayers 이상일 때만(Q-T4) */
	static bool ShouldPlaceEnemy(bool bPartyOnly, int32 Players, int32 PartyPlayers) { return !bPartyOnly || Players >= PartyPlayers; }

	/** 잠기는 싸움 방 한 단계 */
	enum class EArena : uint8 { Idle, Arming, Locked, Cleared };
	struct FArenaInput
	{
		/** 방 안에 서 있는(쓰러지지 않은) 사람 · 던전 안에 서 있는 사람 */
		int32 PlayersInside = 0;
		int32 PlayersInDungeon = 0;
		/** 이 방에 남은 적(잠근 뒤로는 잠글 때 있던 적 + 그 뒤 들어온 적) */
		int32 EnemiesAlive = 0;
		/** 지금 단계에 머문 초 · 방이 빈 초 */
		float StepSeconds = 0.f;
		float EmptySeconds = 0.f;
		float GraceSeconds = 3.f;
		float EmptyResetSeconds = 4.f;
	};
	static EArena NextArena(EArena Now, const FArenaInput& In)
	{
		switch (Now)
		{
		case EArena::Idle:
			// 들어섰는데 적이 이미 없으면(밖에서 다 쓰러뜨림 · 적 없는 방) 바로 끝 — 원판 · 다리가 열린다
			if (In.PlayersInside == 0)
			{
				return EArena::Idle;
			}
			return In.EnemiesAlive > 0 ? EArena::Arming : EArena::Cleared;
		case EArena::Arming:
			if (In.EnemiesAlive == 0)
			{
				return EArena::Cleared;
			}
			if (In.PlayersInside == 0)
			{
				return EArena::Idle;
			}
			return In.PlayersInside >= In.PlayersInDungeon || In.StepSeconds >= In.GraceSeconds ? EArena::Locked : EArena::Arming;
		case EArena::Locked:
			if (In.EnemiesAlive == 0)
			{
				return EArena::Cleared;
			}
			return In.PlayersInside == 0 && In.EmptySeconds >= In.EmptyResetSeconds ? EArena::Idle : EArena::Locked;
		default:
			return EArena::Cleared;
		}
	}
};
