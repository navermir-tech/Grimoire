#pragma once

#include "CoreMinimal.h"

class AGrimCreature;
struct FGrimWorkPathTuning;

/**
 * 거점 안 길찾기(순수) — 발 자리 격자를 A* 로 훑는다. 월드를 모른다: 칸에서 칸으로 갈 수 있는지는 부르는 쪽이 알려 준다.
 * 한 번에 다 풀지 않고 Step(칸 수) 만큼씩 나눠 푼다(한 프레임에 몰리지 않게).
 */
class GRIMOIRE_API FGrimWorkPathSearch
{
public:
	enum class EResult : uint8 { Idle, Searching, Found, Failed };

	/** 발 자리 From → To(수평) 로 갈 수 있으면 true 와 그 칸의 발 높이 */
	using FCanStep = TFunctionRef<bool(const FVector& From, const FVector& To, FVector& OutFoot)>;

	/** GoalRadius 안의 칸에 닿으면 끝. Leash = 시작점에서 이보다 먼 칸은 보지 않는다 */
	void Begin(const FVector& StartFoot, const FVector& Goal, float GoalRadius, float CellSize, float Leash, int32 MaxNodes);

	/** 칸 Nodes 개만큼 더 본다 */
	EResult Step(int32 Nodes, FCanStep CanStep);

	EResult GetResult() const { return Result; }
	int32 GetVisited() const { return Visited; }
	void Reset() { Result = EResult::Idle; }

	/** Found 일 때: 시작 칸 다음부터 목표 칸까지 발 자리 */
	const TArray<FVector>& GetPath() const { return Path; }

private:
	struct FNode
	{
		FVector Foot = FVector::ZeroVector;
		float Cost = 0.f;
		FIntPoint From = FIntPoint::ZeroValue;
		bool bClosed = false;
	};
	struct FOpen
	{
		float Score = 0.f;
		FIntPoint Cell = FIntPoint::ZeroValue;
		bool operator<(const FOpen& Other) const { return Score < Other.Score; }
	};

	FVector CellPoint(const FIntPoint& Cell, float Z) const;
	float Estimate(const FVector& Foot) const;

	TMap<FIntPoint, FNode> Nodes;
	TArray<FOpen> Open;
	TArray<FVector> Path;
	FVector Origin = FVector::ZeroVector;
	FVector Goal = FVector::ZeroVector;
	float GoalRadius = 100.f;
	float CellSize = 50.f;
	float Leash = 3000.f;
	int32 MaxNodes = 4000;
	int32 Visited = 0;
	EResult Result = EResult::Idle;
};

/**
 * 일꾼 하나를 일할 자리까지 걷게 한다(서버, 매 프레임 Tick). 길이 트여 있으면 곧장, 막혀 있으면 길을 찾아 돌아간다.
 * 그래도 StuckSeconds 동안 나아가지 못하면 목표 옆으로 옮긴다(Nudges 가 그 수).
 */
class GRIMOIRE_API FGrimWorkMover
{
public:
	enum class EState : uint8 { Idle, Moving, Arrived };

	/** GoalRadius = 목표에서 이 거리(수평) 안이면 도착. bUsePath = false 면 길을 찾지 않고 곧장만(P2 견주기) */
	void Start(AGrimCreature& Creature, const FVector& Goal, float GoalRadius, bool bUsePath = true);
	EState Tick(AGrimCreature& Creature, float DeltaSeconds);
	void Stop();

	EState GetState() const { return State; }
	int32 GetNudges() const { return Nudges; }
	int32 GetSearches() const { return Searches; }

private:
	/** 캡슐이 이 구간을 막힘 없이 지나나 */
	static bool IsClear(const AGrimCreature& Creature, const FVector& FromFoot, const FVector& ToFoot, float IgnoreLast);
	static bool CanStep(const AGrimCreature& Creature, const FVector& From, const FVector& To, FVector& OutFoot);
	void BeginSearch(const AGrimCreature& Creature);
	void NudgeToGoal(AGrimCreature& Creature);

	FGrimWorkPathSearch Search;
	TArray<FVector> Points;
	FVector Goal = FVector::ZeroVector;
	float GoalRadius = 100.f;
	int32 PointIndex = 0;
	int32 Nudges = 0;
	int32 Searches = 0;
	FVector ProgressPoint = FVector::ZeroVector;
	float StuckTime = 0.f;
	bool bUsePath = true;
	EState State = EState::Idle;
};
