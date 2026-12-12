#include "Core/Playtest/GrimPlaytestBotMath.h"
#include "Creatures/Boss/GrimBossMath.h"
#include "Creatures/Boss/GrimBossTypes.h"

bool FGrimBotMath::AimTick(double& Accum, float DeltaSeconds)
{
	Accum += FMath::Max(0.0, static_cast<double>(DeltaSeconds));
	if (Accum + 1e-6 < AimStepInterval)
	{
		return false;
	}
	// 한 걸음만 — 남은 시간은 다음 주기 안으로(끊김 프레임의 몫을 모아 두었다 몰아 쏘지 않는다)
	Accum = FMath::Min(Accum - AimStepInterval, AimStepInterval - 1e-6);
	Accum = FMath::Max(0.0, Accum);
	return true;
}

float FGrimBotMath::AimStepAmount(float DeltaDegrees)
{
	return FMath::Clamp(DeltaDegrees * 0.35f, -14.f, 14.f);
}

void FGrimBotMath::MoveKeys(const FVector& WorldDir, float ControlYaw, bool& bW, bool& bS, bool& bA, bool& bD)
{
	bW = bS = bA = bD = false;
	const FVector Dir = WorldDir.GetSafeNormal2D();
	if (Dir.IsNearlyZero())
	{
		return;
	}
	const FRotator Yaw(0.f, ControlYaw, 0.f);
	const float Forward = FVector::DotProduct(Dir, Yaw.Vector());
	const float Right = FVector::DotProduct(Dir, FRotationMatrix(Yaw).GetUnitAxis(EAxis::Y));
	// 여덟 방향 — 22.5° 안팎은 한 키
	const float Threshold = 0.38f;
	bW = Forward > Threshold;
	bS = Forward < -Threshold;
	bD = Right > Threshold;
	bA = Right < -Threshold;
}

bool FGrimBotMath::IsBlockedByPillar(const FVector& From, const FVector& To, const TArray<FVector>& Pillars, float PillarRadius)
{
	const FVector2D A(From.X, From.Y);
	const FVector2D B(To.X, To.Y);
	const FVector2D AB = B - A;
	const float Length2 = AB.SizeSquared();
	for (const FVector& Pillar : Pillars)
	{
		const FVector2D C(Pillar.X, Pillar.Y);
		const float T = Length2 > 1.f ? FMath::Clamp(FVector2D::DotProduct(C - A, AB) / Length2, 0.f, 1.f) : 0.f;
		// 끝점 근처(사람이 기둥에 붙어 선 자리)는 가린 것으로 친다 — 몸이 기둥 뒤에 있다
		if (T > 0.02f && FVector2D::Distance(A + AB * T, C) < PillarRadius)
		{
			return true;
		}
	}
	return false;
}

bool FGrimBotMath::WouldBeamHit(const FGrimBossAttack& Attack, float Elapsed, const FVector& HornOrigin, float BossYaw, const FVector& Start, const FVector& Goal,
	float Speed, const TArray<FVector>& Pillars, float PillarRadius, float* OutHitTime)
{
	const float End = Attack.WindupSeconds + Attack.ActiveSeconds;
	const float Distance = FVector::Dist2D(Start, Goal);
	const FVector Dir = (Goal - Start).GetSafeNormal2D();
	for (float T = FMath::Max(Elapsed, Attack.WindupSeconds); T <= End + KINDA_SMALL_NUMBER; T += 0.04f)
	{
		const float Run = FMath::Min(Distance, Speed * FMath::Max(0.f, T - Elapsed));
		const FVector Point = Start + Dir * Run;
		const float Yaw = BossYaw + FGrimBossMath::BeamYawAt(Attack, T);
		if (FGrimBossMath::IsInBeam(HornOrigin, Yaw, Point, Attack.Range, Attack.Width, 40.f) && !IsBlockedByPillar(HornOrigin, Point, Pillars, PillarRadius))
		{
			if (OutHitTime)
			{
				*OutHitTime = T;
			}
			return true;
		}
	}
	return false;
}

FVector FGrimBotMath::PlanBeamEscape(const FGrimBossAttack& Attack, float Elapsed, const FVector& HornOrigin, float BossYaw, const FVector& Player,
	float Speed, const TArray<FVector>& Pillars, float PillarRadius, bool& OutSafe)
{
	const FVector Apex(HornOrigin.X, HornOrigin.Y, Player.Z);
	const FVector ToPlayer = Player - Apex;
	const float Radius = FMath::Max(300.f, ToPlayer.Size2D());
	const float Edge = FMath::Abs(Attack.Sweep) + Attack.Width + 10.f;
	TArray<FVector> Candidates;
	Candidates.Add(Player);
	for (const float Scale : { 1.f, 0.6f, 0.35f })
	{
		for (const float Side : { -1.f, 1.f })
		{
			Candidates.Add(Apex + FRotator(0.f, BossYaw + Side * Edge, 0.f).Vector() * Radius * Scale);
		}
	}
	// 보스 옆 · 뒤(빛줄기는 앞만 쓴다)
	for (const float Angle : { 100.f, -100.f, 180.f })
	{
		Candidates.Add(Apex + FRotator(0.f, BossYaw + Angle, 0.f).Vector() * 450.f);
	}
	for (const FVector& Pillar : Pillars)
	{
		const FVector Away = (Pillar - Apex).GetSafeNormal2D();
		Candidates.Add(FVector(Pillar.X, Pillar.Y, Player.Z) + Away * (PillarRadius + 90.f));
	}
	FVector Best = Player;
	float BestArrive = TNumericLimits<float>::Max();
	float LatestHit = -1.f;
	FVector LatestPoint = Player;
	OutSafe = false;
	for (const FVector& Candidate : Candidates)
	{
		float HitTime = 0.f;
		const float Arrive = FVector::Dist2D(Player, Candidate) / FMath::Max(1.f, Speed);
		if (!WouldBeamHit(Attack, Elapsed, HornOrigin, BossYaw, Player, Candidate, Speed, Pillars, PillarRadius, &HitTime))
		{
			if (Arrive < BestArrive)
			{
				BestArrive = Arrive;
				Best = Candidate;
				OutSafe = true;
			}
		}
		else if (HitTime > LatestHit)
		{
			LatestHit = HitTime;
			LatestPoint = Candidate;
		}
	}
	return OutSafe ? Best : LatestPoint;
}

void FGrimBotFoeTally::BeginTick()
{
	for (TPair<uint32, FFoe>& Pair : Foes)
	{
		Pair.Value.bSeen = false;
	}
}

void FGrimBotFoeTally::Observe(uint32 Id, bool bInCircle, bool bDown)
{
	if (FFoe* Foe = Foes.Find(Id))
	{
		Foe->bSeen = true;
		Foe->bDown |= bDown;
		return;
	}
	// 처음 보는 적은 원 안에서 살아 있을 때만 상대가 된다(다른 섬 · 방의 적, 이미 쓰러진 적은 아님)
	if (bInCircle && !bDown)
	{
		Foes.Add(Id).bSeen = true;
	}
}

void FGrimBotFoeTally::EndTick()
{
	for (TPair<uint32, FFoe>& Pair : Foes)
	{
		Pair.Value.bDown |= !Pair.Value.bSeen;
	}
}

int32 FGrimBotFoeTally::Downed() const
{
	int32 Count = 0;
	for (const TPair<uint32, FFoe>& Pair : Foes)
	{
		Count += Pair.Value.bDown ? 1 : 0;
	}
	return Count;
}
