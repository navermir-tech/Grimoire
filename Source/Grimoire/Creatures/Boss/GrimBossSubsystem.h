#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "GrimBossSubsystem.generated.h"

class AGrimBossChest;
class AGrimBossCreature;
class AGrimBossLair;
class AGrimCreature;

/**
 * 보스 놓기(서버) — 던전 레벨이 보이고 이번에 연 던전에 보스 자리(AGrimBossLair)가 없으면, Bosses.csv 에서 그 던전의 보스를 놓는다:
 * 자리(임시 방) · 보스(잠듦) · 잠긴 상자. 던전이 닫히면 던전 서브시스템이 셋 다 치운다(안에서 스폰된 복제 액터) → 다음에 열면 다시 놓는다(Q425).
 * 이긴 뒤 사람이 안에 남아 있으면 자리가 그대로라 다시 나오지 않는다. docs/systems/ruin-guardian.
 */
UCLASS()
class GRIMOIRE_API UGrimBossSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

	AGrimBossCreature* GetBoss() const { return Boss.Get(); }
	AGrimBossLair* GetLair() const { return Lair.Get(); }
	AGrimBossChest* GetChest() const { return Chest.Get(); }
	/** 이 프로세스에서 보스를 놓은 횟수(던전을 연 횟수) */
	int32 GetSpawnCount() const { return SpawnCount; }

	/** 이 컴퓨터가 보는 보스 · 상자를 한 줄로(두 컴퓨터를 견준다) */
	static FString DescribeBoss(const UWorld* World);

	/** 각 컴퓨터: 이 월드의 보스(하나) */
	static AGrimBossCreature* FindBoss(const UWorld* World);
	static AGrimBossChest* FindChest(const UWorld* World);

	/**
	 * 서버 · 시험용(Grim.Boss.Respawn — 자동 플레이테스트 · 예고 화면 확인): 지금 보스를 지우고 잠든 보스를 새로 놓는다. 방 · 상자는 그대로.
	 * At 이 없으면 방 자리, 있으면 그 자리(바깥 낮 — 보스의 집이 그 자리가 된다). BossId 가 없으면 방의 보스
	 */
	bool RespawnBoss(FName BossId = NAME_None, const FVector* At = nullptr, float Yaw = 0.f);

private:
	void SpawnFor(FName BossId, const FVector& DungeonOrigin);
	void HandleBossDied(AGrimCreature* Creature, AActor* Killer);

	TWeakObjectPtr<AGrimBossLair> Lair;
	TWeakObjectPtr<AGrimBossCreature> Boss;
	TWeakObjectPtr<AGrimBossChest> Chest;
	int32 SpawnCount = 0;
};
