#include "Creatures/Work/GrimWorkPath.h"
#include "Creatures/Work/GrimWorkSettings.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimEcosystemSubsystem.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"

namespace GrimWorkPathLocal // 유니티 빌드 이름 충돌 방지
{
	FVector FootOf(const AGrimCreature& Creature)
	{
		return Creature.GetActorLocation() - FVector(0.f, 0.f, Creature.GetSimpleCollisionHalfHeight());
	}

	float StepHeightOf(const AGrimCreature& Creature)
	{
		const UCharacterMovementComponent* Move = Creature.GetCharacterMovement();
		return Move ? Move->MaxStepHeight : 45.f;
	}

	FCollisionShape ShapeOf(const AGrimCreature& Creature, float& OutHalfHeight)
	{
		const FGrimWorkPathTuning& Tuning = UGrimWorkSettings::Get()->Path;
		const float Radius = FMath::Max(Tuning.MinRadius, Creature.GetSimpleCollisionRadius() + Tuning.Clearance);
		OutHalfHeight = FMath::Max(Radius, Creature.GetSimpleCollisionHalfHeight());
		return FCollisionShape::MakeCapsule(Radius, OutHalfHeight);
	}

	/** 폰(플레이어 · 다른 일꾼)은 비켜 가므로 벽으로 보지 않는다 */
	FCollisionResponseParams SolidOnly()
	{
		FCollisionResponseParams Response(ECR_Block);
		Response.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
		return Response;
	}
}

// ───────────────────────── 길찾기(순수) ─────────────────────────

void FGrimWorkPathSearch::Begin(const FVector& StartFoot, const FVector& InGoal, float InGoalRadius, float InCellSize, float InLeash, int32 InMaxNodes)
{
	Nodes.Reset();
	Open.Reset();
	Path.Reset();
	Origin = StartFoot;
	Goal = InGoal;
	GoalRadius = FMath::Max(1.f, InGoalRadius);
	CellSize = FMath::Max(1.f, InCellSize);
	Leash = InLeash;
	MaxNodes = InMaxNodes;
	Visited = 0;
	Result = EResult::Searching;
	FNode& First = Nodes.Add(FIntPoint::ZeroValue);
	First.Foot = StartFoot;
	Open.HeapPush({ Estimate(StartFoot), FIntPoint::ZeroValue });
}

FVector FGrimWorkPathSearch::CellPoint(const FIntPoint& Cell, float Z) const
{
	return FVector(Origin.X + Cell.X * CellSize, Origin.Y + Cell.Y * CellSize, Z);
}

float FGrimWorkPathSearch::Estimate(const FVector& Foot) const
{
	return FMath::Max(0.f, static_cast<float>(FVector::Dist2D(Foot, Goal)) - GoalRadius);
}

FGrimWorkPathSearch::EResult FGrimWorkPathSearch::Step(int32 Count, FCanStep CanStep)
{
	while (Result == EResult::Searching && Count-- > 0)
	{
		FOpen Best;
		do
		{
			if (Open.IsEmpty() || Visited >= MaxNodes)
			{
				return Result = EResult::Failed;
			}
			Open.HeapPop(Best, EAllowShrinking::No);
		} while (Nodes[Best.Cell].bClosed);
		++Visited;
		FNode& Current = Nodes[Best.Cell];
		Current.bClosed = true;
		const FVector Foot = Current.Foot;
		const float Cost = Current.Cost;
		if (FVector::Dist2D(Foot, Goal) <= GoalRadius)
		{
			for (FIntPoint Cell = Best.Cell; Cell != FIntPoint::ZeroValue; Cell = Nodes[Cell].From)
			{
				Path.Insert(Nodes[Cell].Foot, 0);
			}
			return Result = EResult::Found;
		}
		for (int32 X = -1; X <= 1; ++X)
		{
			for (int32 Y = -1; Y <= 1; ++Y)
			{
				const FIntPoint Cell = Best.Cell + FIntPoint(X, Y);
				const FNode* Known = Nodes.Find(Cell);
				const float NextCost = Cost + CellSize * (X && Y ? UE_SQRT_2 : 1.f);
				if ((!X && !Y) || (Known && (Known->bClosed || Known->Cost <= NextCost)))
				{
					continue;
				}
				const FVector To = CellPoint(Cell, Foot.Z);
				FVector NextFoot = To;
				if (FVector::DistSquared2D(To, Origin) > FMath::Square(Leash) || !CanStep(Foot, To, NextFoot))
				{
					continue;
				}
				FNode& Next = Nodes.FindOrAdd(Cell);
				Next.Foot = NextFoot;
				Next.Cost = NextCost;
				Next.From = Best.Cell;
				Open.HeapPush({ NextCost + Estimate(NextFoot), Cell });
			}
		}
	}
	return Result;
}

// ───────────────────────── 걷기(서버) ─────────────────────────

bool FGrimWorkMover::CanStep(const AGrimCreature& Creature, const FVector& From, const FVector& To, FVector& OutFoot)
{
	// 캡슐을 한 턱 위에서 한 턱 아래로 내린다: 처음부터 겹치면 벽, 안 닿으면 낭떠러지, 닿은 곳이 발 높이.
	float HalfHeight = 0.f;
	const FCollisionShape Shape = GrimWorkPathLocal::ShapeOf(Creature, HalfHeight);
	const float StepHeight = GrimWorkPathLocal::StepHeightOf(Creature);
	const FVector Center(To.X, To.Y, From.Z + HalfHeight);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimWorkStep), false, &Creature);
	FHitResult Hit;
	if (!Creature.GetWorld()->SweepSingleByChannel(Hit, Center + FVector(0.f, 0.f, StepHeight), Center - FVector(0.f, 0.f, StepHeight + 5.f), FQuat::Identity,
			ECC_Pawn, Shape, Params, GrimWorkPathLocal::SolidOnly())
		|| Hit.bStartPenetrating)
	{
		return false;
	}
	OutFoot = Hit.Location - FVector(0.f, 0.f, HalfHeight);
	return true;
}

bool FGrimWorkMover::IsClear(const AGrimCreature& Creature, const FVector& FromFoot, const FVector& ToFoot, float IgnoreLast)
{
	// 낮은 턱은 걸어 오르므로 한 턱 위에서 훑는다. 목표 물건 자체는 벽으로 보지 않게 끝을 덜 본다.
	float HalfHeight = 0.f;
	const FCollisionShape Shape = GrimWorkPathLocal::ShapeOf(Creature, HalfHeight);
	const FVector Up(0.f, 0.f, HalfHeight + GrimWorkPathLocal::StepHeightOf(Creature));
	const FVector Delta = ToFoot - FromFoot;
	const float Length = Delta.Size();
	const FVector End = FromFoot + Delta.GetSafeNormal() * FMath::Max(0.f, Length - IgnoreLast);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimWorkClear), false, &Creature);
	FHitResult Hit;
	return !Creature.GetWorld()->SweepSingleByChannel(Hit, FromFoot + Up, End + Up, FQuat::Identity, ECC_Pawn, Shape, Params, GrimWorkPathLocal::SolidOnly());
}

void FGrimWorkMover::Start(AGrimCreature& Creature, const FVector& InGoal, float InGoalRadius, bool bInUsePath)
{
	Goal = InGoal;
	GoalRadius = InGoalRadius;
	bUsePath = bInUsePath;
	Points.Reset();
	PointIndex = 0;
	Search.Reset();
	StuckTime = 0.f;
	ProgressPoint = Creature.GetActorLocation();
	State = EState::Moving;
	if (bUsePath && !IsClear(Creature, GrimWorkPathLocal::FootOf(Creature), FVector(Goal.X, Goal.Y, GrimWorkPathLocal::FootOf(Creature).Z), GoalRadius))
	{
		BeginSearch(Creature);
	}
}

void FGrimWorkMover::BeginSearch(const AGrimCreature& Creature)
{
	const FGrimWorkPathTuning& Tuning = UGrimWorkSettings::Get()->Path;
	// 길 끝이 도착 반경 가장자리에 걸리지 않게 조금 안쪽까지 찾는다.
	Search.Begin(GrimWorkPathLocal::FootOf(Creature), Goal, GoalRadius * 0.9f, Tuning.CellSize, Tuning.Leash, Tuning.MaxNodes);
	++Searches;
}

void FGrimWorkMover::Stop()
{
	State = EState::Idle;
	Search.Reset();
	Points.Reset();
}

void FGrimWorkMover::NudgeToGoal(AGrimCreature& Creature)
{
	++Nudges;
	// 목표 둘레에서 발 디딜 수 있는 자리(지금 있는 쪽부터).
	const FVector Foot = GrimWorkPathLocal::FootOf(Creature);
	const float Yaw = (Foot - Goal).Rotation().Yaw;
	for (int32 Index = 0; Index < 8; ++Index)
	{
		const float Side = (Index % 2 ? -1.f : 1.f) * ((Index + 1) / 2) * 45.f;
		const FVector Point = Goal + FRotator(0.f, Yaw + Side, 0.f).Vector() * GoalRadius * 0.8f;
		FVector Ground;
		if (UGrimEcosystemSubsystem::FindGround(Creature.GetWorld(), Point, Ground) && FMath::Abs(Ground.Z - Goal.Z) < 200.f
			&& Creature.TeleportTo(Ground + FVector(0.f, 0.f, Creature.GetSimpleCollisionHalfHeight() + 2.f), Creature.GetActorRotation()))
		{
			return;
		}
	}
}

FGrimWorkMover::EState FGrimWorkMover::Tick(AGrimCreature& Creature, float DeltaSeconds)
{
	if (State != EState::Moving)
	{
		return State;
	}
	const FGrimWorkPathTuning& Tuning = UGrimWorkSettings::Get()->Path;
	const FVector Me = Creature.GetActorLocation();
	if (FVector::Dist2D(Me, Goal) <= GoalRadius)
	{
		return State = EState::Arrived;
	}

	if (Search.GetResult() == FGrimWorkPathSearch::EResult::Searching)
	{
		const FGrimWorkPathSearch::EResult Result = Search.Step(Tuning.NodesPerTick, [&Creature](const FVector& From, const FVector& To, FVector& OutFoot)
		{
			return CanStep(Creature, From, To, OutFoot);
		});
		if (Result == FGrimWorkPathSearch::EResult::Searching)
		{
			return State; // 길을 찾는 동안 서 있는다
		}
		Points = Result == FGrimWorkPathSearch::EResult::Found ? Search.GetPath() : TArray<FVector>();
		PointIndex = 0;
	}

	// 지나갈 수 있는 가장 먼 길 점으로(칸마다 꺾지 않게) — 점에 닿을 때마다 한 번 고른다.
	if (Points.IsValidIndex(PointIndex) && FVector::Dist2D(Me, Points[PointIndex]) <= Tuning.CellSize * 0.6f)
	{
		const int32 Reached = PointIndex++;
		for (int32 Ahead = FMath::Min(Reached + 12, Points.Num() - 1); Ahead > PointIndex; Ahead -= 3)
		{
			if (IsClear(Creature, GrimWorkPathLocal::FootOf(Creature), Points[Ahead], 0.f))
			{
				PointIndex = Ahead;
				break;
			}
		}
	}
	const FVector Next = Points.IsValidIndex(PointIndex) ? Points[PointIndex] : Goal;
	Creature.AddMovementInput((Next - Me).GetSafeNormal2D(), 1.f);

	if (FVector::Dist2D(Me, ProgressPoint) > Tuning.StuckDistance)
	{
		ProgressPoint = Me;
		StuckTime = 0.f;
	}
	else if ((StuckTime += DeltaSeconds) >= Tuning.StuckSeconds)
	{
		StuckTime = 0.f;
		if (bUsePath && Search.GetResult() == FGrimWorkPathSearch::EResult::Idle)
		{
			// 트인 줄 알고 곧장 가다 걸렸다 — 옮기기 전에 길부터 찾는다.
			BeginSearch(Creature);
		}
		else
		{
			NudgeToGoal(Creature);
		}
	}
	return State;
}
