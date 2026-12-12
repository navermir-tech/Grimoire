#pragma once

#include "CoreMinimal.h"

struct FGrimBossAttack;

/** 자동 플레이어의 순수 계산 — 자동화 테스트 Grimoire.Playtest.* (docs/dev/playtest) */
struct GRIMOIRE_API FGrimBotMath
{
	/** 겨눔 걸음 주기(초) — 12-07 표준 표(-benchmark -fps=30)의 봇이 프레임마다 한 걸음 겨누던 빠르기 */
	static constexpr double AimStepInterval = 1.0 / 30.0;

	/**
	 * 겨눔 시계: 이번 프레임에 마우스 한 걸음을 보낼까. 프레임 시간을 모아 AimStepInterval 마다 한 걸음 — 프레임 수와 무관하게
	 * 초당 30 걸음(30 fps 에서는 프레임마다, 60 fps 두 프레임에 한 번, 200 fps 여섯 ~ 일곱 프레임에 한 번).
	 * 프레임이 주기보다 길면(20 fps 영상 판 · 큰 끊김) 그 프레임에 한 걸음만 — 한 프레임에 두 걸음을 겹쳐 보내면 남은 각을 넘어간다.
	 * 12-12: 프레임마다 걸었더니 실시간 판(약 200 fps)은 조준이 7 배 빨라 수호자 기본 공격이 2.7 배로 나갔다(docs/dev/playtest#limits)
	 */
	static bool AimTick(double& Accum, float DeltaSeconds);

	/** 겨눔 한 걸음의 마우스 양 — 남은 각의 35 %, 한 걸음 최대 14(12-07 표준 표의 봇과 같은 값) */
	static float AimStepAmount(float DeltaDegrees);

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

/**
 * 여기서 싸우기(Here) 판의 싸움 상대 — 이김 판정(12-12 메인, 레인 Q C3 여섯째 판: 원 안 · 지금 사냥꾼만 세서 원 밖에 산 대장 · 추적자가 남았는데 Win).
 * 상대 = 시작부터 지금까지 한 번이라도 원 안에서 살아 있던 적(나중에 불려 온 부하 포함). 원 밖으로 나가도 빠지지 않는다.
 * 틱마다 BeginTick → 보이는 적마다 Observe → EndTick(이번 틱에 안 보인 상대 = 쓰러진 뒤 지워짐 → 쓰러짐). 한 번 쓰러지면 쓰러짐
 */
struct GRIMOIRE_API FGrimBotFoeTally
{
	void Reset() { Foes.Reset(); }
	void BeginTick();
	void Observe(uint32 Id, bool bInCircle, bool bDown);
	void EndTick();
	int32 Total() const { return Foes.Num(); }
	int32 Downed() const;
	int32 Alive() const { return Total() - Downed(); }
	/** 상대가 있었고 모두 쓰러졌나 */
	bool AllDown() const { return Total() > 0 && Downed() == Total(); }

private:
	struct FFoe
	{
		bool bDown = false;
		bool bSeen = false;
	};
	TMap<uint32, FFoe> Foes;
};
