// 나는 종(번개매 — Q382)의 최소 행동: 떠오름 → 돌아다님 → 내려앉음 → 땅에서 쉼 · 걷기 → 다시 뜸. 설계 docs/systems/creatures 「나는 종」.

#include "Creatures/GrimCreatureFlight.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureTypes.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PhysicsVolume.h"

// ───────────────────────── 순수 계산 ─────────────────────────

EGrimCreatureFlightPhase GrimCreatureFlightMath::NextPhase(EGrimCreatureFlightPhase Phase, const FGrimCreatureFlightInput& In, const FGrimCreatureFlightTuning& Tuning)
{
	if (Phase == EGrimCreatureFlightPhase::Ground)
	{
		return In.bMayFly && (In.bFlee || In.Elapsed >= In.Duration) ? EGrimCreatureFlightPhase::Takeoff : Phase;
	}
	if (In.bGrounded)
	{
		// 내려앉았거나, 날다가 밀려 떨어졌다
		return EGrimCreatureFlightPhase::Ground;
	}
	const bool bStuck = In.Elapsed >= Tuning.StuckSeconds;
	switch (Phase)
	{
	case EGrimCreatureFlightPhase::Takeoff:
		if (!In.bMayFly)
		{
			return EGrimCreatureFlightPhase::Land;
		}
		return In.Height >= Tuning.CruiseHeight * 0.9f || bStuck ? EGrimCreatureFlightPhase::Cruise : Phase;
	case EGrimCreatureFlightPhase::Cruise:
		return !In.bMayFly || (!In.bFlee && In.Elapsed >= In.Duration) ? EGrimCreatureFlightPhase::Land : Phase;
	default: // Land
		return (In.bFlee && In.bMayFly) || bStuck ? EGrimCreatureFlightPhase::Cruise : Phase;
	}
}

float GrimCreatureFlightMath::CalcVerticalSpeed(float Height, float WantHeight, bool bLanding, const FGrimCreatureFlightTuning& Tuning)
{
	const float Speed = FMath::Clamp((WantHeight - Height) * Tuning.HeightRate, -Tuning.DescendSpeed, Tuning.ClimbSpeed);
	return bLanding && WantHeight <= 0.f ? FMath::Min(Speed, -Tuning.TouchdownSpeed) : Speed;
}

float GrimCreatureFlightMath::CalcApproachHeight(float Distance, const FGrimCreatureFlightTuning& Tuning)
{
	// 다 왔으면(SlowSpeed 로 반 초 거리) 0 — 곧게 내려앉는다
	return FMath::Clamp((Distance - Tuning.SlowSpeed * 0.5f) * Tuning.ApproachSlope, 0.f, Tuning.CruiseHeight);
}

float GrimCreatureFlightMath::CalcLandAheadDistance(float Height, const FGrimCreatureFlightTuning& Tuning)
{
	return FMath::Clamp(Height, 0.f, Tuning.CruiseHeight) / FMath::Max(0.05f, Tuning.ApproachSlope) + Tuning.SlowSpeed * 0.5f;
}

float GrimCreatureFlightMath::CalcApproachSpeed(float Distance, const FGrimCreatureFlightTuning& Tuning)
{
	return Distance <= Tuning.SlowSpeed * 0.25f ? 0.f : FMath::Clamp(Distance * 0.7f, FMath::Min(Tuning.SlowSpeed, Tuning.FlySpeed), Tuning.FlySpeed);
}

FVector GrimCreatureFlightMath::Steer(const FVector& Forward, const FVector& ToGoal, float MaxDegrees)
{
	const FVector From = Forward.GetSafeNormal2D();
	const FVector To = ToGoal.GetSafeNormal2D();
	if (From.IsNearlyZero() || To.IsNearlyZero())
	{
		return To.IsNearlyZero() ? From : To;
	}
	const float Delta = FMath::FindDeltaAngleDegrees(From.Rotation().Yaw, To.Rotation().Yaw);
	return From.RotateAngleAxis(FMath::Clamp(Delta, -MaxDegrees, MaxDegrees), FVector::UpVector);
}

const TCHAR* GrimCreatureFlightMath::PhaseName(EGrimCreatureFlightPhase Phase)
{
	switch (Phase)
	{
	case EGrimCreatureFlightPhase::Takeoff: return TEXT("Takeoff");
	case EGrimCreatureFlightPhase::Cruise: return TEXT("Cruise");
	case EGrimCreatureFlightPhase::Land: return TEXT("Land");
	default: return TEXT("Ground");
	}
}

// ───────────────────────── 서버 ─────────────────────────

bool FGrimCreatureFlightBrain::SampleGround(const AGrimCreature& Creature, const FVector& Point, float TraceUp, float& OutZ, bool& bOutLandable)
{
	UWorld* World = Creature.GetWorld();
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimCreatureFlight), false, &Creature);
	const float TraceDown = 20000.f; // 밸런스 값이 아니다 — 낭떠러지 위에서도 땅을 찾는 트레이스 길이
	if (!World || !World->LineTraceSingleByObjectType(Hit, Point + FVector(0.f, 0.f, TraceUp), Point - FVector(0.f, 0.f, TraceDown), FCollisionObjectQueryParams(ECC_WorldStatic), Params))
	{
		return false;
	}
	OutZ = Hit.ImpactPoint.Z;
	const UCharacterMovementComponent* Move = Creature.GetCharacterMovement();
	bOutLandable = Move && Hit.ImpactNormal.Z >= Move->GetWalkableFloorZ();
	for (TActorIterator<APhysicsVolume> It(World); It; ++It)
	{
		if (It->bWaterVolume && It->EncompassesPoint(Hit.ImpactPoint + FVector(0.f, 0.f, 5.f)))
		{
			OutZ = FMath::Max(OutZ, static_cast<float>(It->GetComponentsBoundingBox().Max.Z));
			bOutLandable = false;
		}
	}
	return true;
}

FVector FGrimCreatureFlightBrain::PickPoint(const AGrimCreature& Creature, float Radius)
{
	const FVector2D Offset = FMath::RandPointInCircle(Radius);
	return Creature.GetHomeLocation() + FVector(Offset.X, Offset.Y, 0.f);
}

FVector FGrimCreatureFlightBrain::PickLandSpot(const AGrimCreature& Creature, const FGrimCreatureFlightTuning& Tuning) const
{
	const FVector Me = Creature.GetActorLocation();
	if (Tuning.bLandAhead)
	{
		// 보는 쪽 앞 → 좌우로 조금씩 틀어 가며 설 수 있는 첫 자리. 다 막혔으면(물 · 벼랑) 아래의 먼 자리 찾기로
		const float Distance = GrimCreatureFlightMath::CalcLandAheadDistance(static_cast<float>(Me.Z) - Creature.GetCapsuleComponent()->GetScaledCapsuleHalfHeight() - GroundZ, Tuning);
		const FVector Forward = Creature.GetActorForwardVector().GetSafeNormal2D();
		for (const float Yaw : { 0.f, 35.f, -35.f, 70.f, -70.f })
		{
			const FVector Point = Me + Forward.RotateAngleAxis(Yaw, FVector::UpVector) * Distance;
			float Z = 0.f;
			bool bLandable = false;
			if (SampleGround(Creature, Point, Tuning.CruiseHeight, Z, bLandable) && bLandable)
			{
				return FVector(Point.X, Point.Y, Z);
			}
		}
	}
	FVector Best = TakeoffSpot;
	double BestDistance = -1.0;
	for (int32 Try = 0; Try < 6; ++Try)
	{
		FVector Point = PickPoint(Creature, Tuning.WanderRadius * 0.6f);
		Point.Z = Me.Z;
		float Z = 0.f;
		bool bLandable = false;
		if (SampleGround(Creature, Point, Tuning.CruiseHeight, Z, bLandable) && bLandable && FVector::Dist2D(Me, Point) > BestDistance)
		{
			Best = FVector(Point.X, Point.Y, Z);
			BestDistance = FVector::Dist2D(Me, Point);
		}
	}
	return Best;
}

void FGrimCreatureFlightBrain::EnterPhase(AGrimCreature& Creature, const FGrimCreatureFlightTuning& Tuning, EGrimCreatureFlightPhase NewPhase)
{
	const EGrimCreatureFlightPhase Old = Phase;
	Phase = NewPhase;
	PhaseStart = Creature.GetWorld()->GetTimeSeconds();
	const FVector2D Range = NewPhase == EGrimCreatureFlightPhase::Cruise ? Tuning.AirSeconds : Tuning.GroundSeconds;
	PhaseDuration = FMath::FRandRange(static_cast<float>(Range.X), static_cast<float>(FMath::Max(Range.X, Range.Y)));
	GoalUntil = 0.0;
	if (Old == EGrimCreatureFlightPhase::Ground)
	{
		TakeoffSpot = Creature.GetActorLocation() - FVector(0.f, 0.f, Creature.GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
		ForwardSpeed = static_cast<float>(Creature.GetVelocity().Size2D());
	}
	if (NewPhase == EGrimCreatureFlightPhase::Land)
	{
		LandSpot = PickLandSpot(Creature, Tuning);
	}
	if (NewPhase == EGrimCreatureFlightPhase::Ground)
	{
		Creature.SetRunning(false);
	}
	else
	{
		Creature.GetCharacterMovement()->SetMovementMode(MOVE_Flying);
	}
	UE_LOG(LogGrimCreatures, Display, TEXT("[Server] 비행 %s seed=%d %s → %s"), *Creature.GetInstance().SpeciesId.ToString(), Creature.GetInstance().Seed,
		GrimCreatureFlightMath::PhaseName(Old), GrimCreatureFlightMath::PhaseName(NewPhase));
}

void FGrimCreatureFlightBrain::Think(AGrimCreature& Creature, const FGrimCreatureFlightTuning& Tuning, bool bMayFly, bool bFlee)
{
	UWorld* World = Creature.GetWorld();
	UCharacterMovementComponent* Move = Creature.GetCharacterMovement();
	if (!World || !Move)
	{
		return;
	}
	const double Now = World->GetTimeSeconds();
	const FVector Me = Creature.GetActorLocation();
	const float HalfHeight = Creature.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	if (PhaseStart < 0.0)
	{
		// 처음에는 곧 뜬다 — 불러낸 사람이 오래 기다리지 않게
		PhaseStart = Now;
		PhaseDuration = static_cast<float>(Tuning.GroundSeconds.X) * 0.25f;
	}
	GroundZ = Me.Z - HalfHeight;
	if (IsAirborne())
	{
		float Z = 0.f;
		bool bLandable = false;
		if (SampleGround(Creature, Me, 0.f, Z, bLandable))
		{
			GroundZ = Z;
		}
		// 앞쪽(1 초 뒤 자리)의 땅이 더 높으면 그만큼 미리 오른다 — 비탈 · 바위
		if (Phase != EGrimCreatureFlightPhase::Land
			&& SampleGround(Creature, Me + Creature.GetVelocity() * FVector(1.f, 1.f, 0.f), Tuning.CruiseHeight, Z, bLandable))
		{
			GroundZ = FMath::Max(GroundZ, Z);
		}
	}
	FGrimCreatureFlightInput In;
	In.Height = Me.Z - HalfHeight - GroundZ;
	In.Elapsed = static_cast<float>(Now - PhaseStart);
	In.Duration = PhaseDuration;
	In.bMayFly = bMayFly;
	In.bFlee = bFlee;
	In.bGrounded = Move->IsMovingOnGround();
	const EGrimCreatureFlightPhase Next = GrimCreatureFlightMath::NextPhase(Phase, In, Tuning);
	if (Next != Phase)
	{
		EnterPhase(Creature, Tuning, Next);
	}
	if (Phase == EGrimCreatureFlightPhase::Takeoff || Phase == EGrimCreatureFlightPhase::Cruise)
	{
		if (Move->MovementMode != MOVE_Flying)
		{
			Move->SetMovementMode(MOVE_Flying); // 넉백(Falling) · 물에 스침(Swimming) 뒤 다시 난다
		}
		if (Now >= GoalUntil || FVector::Dist2D(Me, Goal) <= Tuning.GoalRadius)
		{
			Goal = PickPoint(Creature, Tuning.WanderRadius);
			GoalUntil = Now + Tuning.StuckSeconds;
		}
	}
}

void FGrimCreatureFlightBrain::Tick(AGrimCreature& Creature, const FGrimCreatureFlightTuning& Tuning, float DeltaSeconds)
{
	UCharacterMovementComponent* Move = Creature.GetCharacterMovement();
	if (!IsAirborne() || !Move || Move->MovementMode != MOVE_Flying)
	{
		return; // 땅 · 발이 닿는 마지막 순간(Falling)
	}
	const FVector Me = Creature.GetActorLocation();
	const float Height = Me.Z - Creature.GetCapsuleComponent()->GetScaledCapsuleHalfHeight() - GroundZ;
	const bool bLanding = Phase == EGrimCreatureFlightPhase::Land;
	const FVector Target = bLanding ? LandSpot : Goal;
	const float Distance = static_cast<float>(FVector::Dist2D(Me, Target));
	float WantHeight = Tuning.CruiseHeight;
	float Speed = Tuning.FlySpeed;
	if (Phase == EGrimCreatureFlightPhase::Takeoff)
	{
		Speed = FMath::Lerp(Tuning.SlowSpeed, Tuning.FlySpeed, FMath::Clamp(Height / Tuning.CruiseHeight, 0.f, 1.f));
	}
	else if (bLanding)
	{
		WantHeight = GrimCreatureFlightMath::CalcApproachHeight(Distance, Tuning);
		Speed = GrimCreatureFlightMath::CalcApproachSpeed(Distance, Tuning);
		// 엉뚱한 쪽을 보고 있으면 느리게 — 도는 반지름이 줄어 자리 둘레를 맴돌지 않는다
		Speed *= FMath::Max(0.25f, static_cast<float>(FVector::DotProduct(Creature.GetActorForwardVector().GetSafeNormal2D(), (Target - Me).GetSafeNormal2D())));
		FFindFloorResult Floor;
		Move->FindFloor(Me, Floor, false);
		if (Floor.IsWalkableFloor() && Floor.GetDistanceToFloor() <= 5.f)
		{
			// 발이 닿았다(비탈이면 캡슐 옆이 먼저 닿는다) — 엔진이 바닥을 잡아 걷기로 바꾼다
			Move->StopMovementImmediately();
			Move->SetMovementMode(MOVE_Falling);
			return;
		}
	}
	// 새는 보는 쪽으로만 나아간다(옆으로 미끄러지지 않게) — 몸을 돌리고 그쪽으로 속도를 준다. 이동 입력은 쓰지 않는다
	FVector Forward = Creature.GetActorForwardVector().GetSafeNormal2D();
	if (Speed > 0.f)
	{
		Forward = GrimCreatureFlightMath::Steer(Forward, Target - Me, Tuning.TurnDegreesPerSecond * DeltaSeconds);
		Creature.SetActorRotation(FRotator(0.f, Forward.Rotation().Yaw, 0.f));
	}
	ForwardSpeed = FMath::FInterpConstantTo(ForwardSpeed, Speed, DeltaSeconds, Tuning.FlySpeed * 0.8f);
	FVector Velocity = Forward * ForwardSpeed;
	Velocity.Z = GrimCreatureFlightMath::CalcVerticalSpeed(Height, WantHeight, bLanding, Tuning);
	Move->MaxFlySpeed = static_cast<float>(Velocity.Size()) + 1.f;
	Move->Velocity = Velocity;
}

void FGrimCreatureFlightBrain::HandleDied(AGrimCreature& Creature)
{
	if (IsAirborne())
	{
		Phase = EGrimCreatureFlightPhase::Ground;
		if (UCharacterMovementComponent* Move = Creature.GetCharacterMovement())
		{
			Move->SetMovementMode(MOVE_Falling);
		}
	}
}
