#include "Creatures/Boss/GrimBossSubsystem.h"
#include "Creatures/Boss/GrimBossChest.h"
#include "Creatures/Boss/GrimBossCreature.h"
#include "Creatures/Boss/GrimBossLair.h"
#include "Creatures/Boss/GrimBossSettings.h"
#include "World/Dungeon/GrimDungeonMath.h"
#include "World/Dungeon/GrimDungeonSettings.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "World/Dungeon/GrimDungeonTypes.h"
#include "Engine/LevelStreaming.h"
#include "Engine/World.h"
#include "EngineUtils.h"

TStatId UGrimBossSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UGrimBossSubsystem, STATGROUP_Tickables);
}

void UGrimBossSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	UWorld* World = GetWorld();
	if (!World || World->GetNetMode() == NM_Client || !World->HasBegunPlay())
	{
		return;
	}
	const UGrimDungeonSubsystem* Dungeon = World->GetSubsystem<UGrimDungeonSubsystem>();
	if (!Dungeon || !Dungeon->IsLevelVisible() || Lair.IsValid())
	{
		return;
	}
	// 이번에 연 던전 = 보이는 던전 레벨의 자리(입구 아래 BelowDistance)
	const double Below = GetDefault<UGrimDungeonSettings>()->BelowDistance;
	for (const TPair<FName, FGrimBossRow>& Pair : UGrimBossSettings::Get()->GetBosses())
	{
		for (const FName DungeonId : Pair.Value.Dungeons)
		{
			const FGrimDungeonRow* Row = Dungeon->FindDungeon(DungeonId);
			if (!Row)
			{
				continue;
			}
			const FVector Origin = FGrimDungeonMath::GetOrigin(Row->Entrance, Below);
			for (const ULevelStreaming* Streaming : World->GetStreamingLevels())
			{
				if (Streaming && Streaming->IsLevelVisible() && Streaming->LevelTransform.GetLocation().Equals(Origin, 1.0))
				{
					SpawnFor(Pair.Key, Origin);
					return;
				}
			}
		}
	}
}

bool UGrimBossSubsystem::RespawnBoss(FName BossId, const FVector* At, float Yaw)
{
	UWorld* World = GetWorld();
	AGrimBossLair* CurrentLair = Lair.Get();
	if (!World || World->GetNetMode() == NM_Client || (!CurrentLair && !At))
	{
		return false;
	}
	if (BossId.IsNone() && CurrentLair)
	{
		BossId = CurrentLair->GetBossId();
	}
	const FGrimBossRow* Row = UGrimBossSettings::Get()->FindBoss(BossId);
	if (!Row)
	{
		return false;
	}
	if (AGrimBossCreature* Old = Boss.Get())
	{
		Old->OnCreatureDiedNative.RemoveAll(this);
		Old->Destroy();
	}
	Boss = At ? AGrimBossCreature::SpawnBoss(World, BossId, *At, Yaw) : AGrimBossCreature::SpawnBoss(World, BossId, CurrentLair->GetActorLocation(), Row->HomeYaw);
	if (AGrimBossCreature* NewBoss = Boss.Get())
	{
		NewBoss->OnCreatureDiedNative.AddUObject(this, &UGrimBossSubsystem::HandleBossDied);
	}
	UE_LOG(LogGrimBoss, Display, TEXT("[Server] 보스 %s 새로 놓음(시험)"), *BossId.ToString());
	return Boss.IsValid();
}

void UGrimBossSubsystem::SpawnFor(FName BossId, const FVector& DungeonOrigin)
{
	UWorld* World = GetWorld();
	const FGrimBossRow* Row = UGrimBossSettings::Get()->FindBoss(BossId);
	if (!Row)
	{
		return;
	}
	const FVector Home = DungeonOrigin + Row->HomeOffset;
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AGrimBossLair* NewLair = World->SpawnActorDeferred<AGrimBossLair>(AGrimBossLair::StaticClass(), FTransform(Home), nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (!NewLair)
	{
		return;
	}
	NewLair->InitLair(BossId, DungeonOrigin);
	NewLair->FinishSpawning(FTransform(Home));
	Lair = NewLair;
	++SpawnCount;

	Boss = AGrimBossCreature::SpawnBoss(World, BossId, Home, Row->HomeYaw);
	if (AGrimBossCreature* NewBoss = Boss.Get())
	{
		NewBoss->OnCreatureDiedNative.AddUObject(this, &UGrimBossSubsystem::HandleBossDied);
	}
	if (!Row->ChestId.IsNone())
	{
		const FRotator Facing(0.f, Row->HomeYaw, 0.f);
		const FVector ChestLocation = Home + Facing.RotateVector(Row->ChestOffset);
		AGrimBossChest* NewChest = World->SpawnActorDeferred<AGrimBossChest>(AGrimBossChest::StaticClass(), FTransform(Facing, ChestLocation), nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		if (NewChest)
		{
			NewChest->InitChest(Row->ChestId);
			NewChest->FinishSpawning(FTransform(Facing, ChestLocation));
			Chest = NewChest;
		}
	}
	UE_LOG(LogGrimBoss, Display, TEXT("[Server] 보스 자리 %s — %d 번째(던전 원점 %s)"), *BossId.ToString(), SpawnCount, *DungeonOrigin.ToCompactString());
}

void UGrimBossSubsystem::HandleBossDied(AGrimCreature* Creature, AActor* Killer)
{
	if (AGrimBossChest* BossChest = Chest.Get())
	{
		BossChest->Unlock();
	}
}

AGrimBossCreature* UGrimBossSubsystem::FindBoss(const UWorld* World)
{
	for (TActorIterator<AGrimBossCreature> It(World); It; ++It)
	{
		if (!It->IsActorBeingDestroyed())
		{
			return *It;
		}
	}
	return nullptr;
}

AGrimBossChest* UGrimBossSubsystem::FindChest(const UWorld* World)
{
	for (TActorIterator<AGrimBossChest> It(World); It; ++It)
	{
		if (!It->IsActorBeingDestroyed())
		{
			return *It;
		}
	}
	return nullptr;
}

FString UGrimBossSubsystem::DescribeBoss(const UWorld* World)
{
	const AGrimBossCreature* Found = FindBoss(World);
	const AGrimBossChest* FoundChest = FindChest(World);
	int32 Lairs = 0;
	for (TActorIterator<AGrimBossLair> It(World); It; ++It)
	{
		++Lairs;
	}
	const FString BossText = Found
		? FString::Printf(TEXT("boss=%s phase=%d hp=%d/%d enraged=%d dead=%d"), *Found->GetBossId().ToString(), static_cast<int32>(Found->GetPhase()),
			FMath::RoundToInt(Found->GetHealth()), FMath::RoundToInt(Found->GetMaxHealth()), Found->IsEnraged() ? 1 : 0, Found->IsDead() ? 1 : 0)
		: FString(TEXT("boss=none"));
	const FString ChestText = FoundChest ? (FoundChest->IsLocked() ? TEXT("chest=locked") : TEXT("chest=unlocked")) : TEXT("chest=none");
	return FString::Printf(TEXT("%s %s lair=%d"), *BossText, *ChestText, Lairs);
}
