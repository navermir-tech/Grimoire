#pragma once

#include "CoreMinimal.h"
#include "Creatures/Work/GrimWorkBoard.h"
#include "Creatures/Work/GrimWorkPath.h"

/**
 * 일꾼 머리(서버) — 생물 AI 컨트롤러가 하나씩 들고 있다. 거점에 풀어놓은 생물이 배회할 차례일 때만 Think 를 부르고,
 * 싸움 · 도망 · 기절 · 탐 · 따라오기로 바뀌면 컨트롤러가 Stop 을 부른다(일이 늘 나중).
 */
struct GRIMOIRE_API FGrimWorkBrain
{
	/** 일하는 중이면 true — 그동안 배회하지 않는다 */
	bool Think(AGrimCreature& Creature);
	void Tick(AGrimCreature& Creature, float DeltaSeconds);
	void Stop(AGrimCreature& Creature);

	bool IsWorking() const { return Phase != EPhase::None; }

private:
	enum class EPhase : uint8 { None, Going, Doing, Carrying };

	void SetTag(AGrimCreature& Creature, const FGameplayTag& NewTag);
	void FaceTarget(AGrimCreature& Creature, const AActor* Target, float DeltaSeconds) const;

	FGrimWorkMover Mover;
	FGrimWorkJob Job;
	TWeakObjectPtr<UGrimWorkBoard> Board;
	TWeakObjectPtr<AActor> Chest;
	FGameplayTag Tag;
	float Remaining = 0.f;
	double NextAsk = 0.0;
	EPhase Phase = EPhase::None;
};
