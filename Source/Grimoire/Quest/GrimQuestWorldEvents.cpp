#include "Quest/GrimQuestWorldEvents.h"
#include "Quest/GrimQuestComponent.h"
#include "Quest/GrimQuestSettings.h"
#include "Quest/GrimQuestTypes.h"
#include "Creatures/Boss/GrimBossCreature.h"
#include "Creatures/Boss/GrimBossSettings.h"
#include "Creatures/GrimCreature.h"
#include "Factions/Hunters/GrimHunter.h"
#include "Factions/Hunters/GrimHunterSettings.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "World/Dungeon/GrimDungeonTypes.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Controller.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"

// ───────────────────────── 표지 ─────────────────────────

AGrimQuestAnchor::AGrimQuestAnchor()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = false;
	SetCanBeDamaged(false);
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
}

AGrimQuestAnchor* AGrimQuestAnchor::SpawnLocal(UWorld* World, FName Tag, const FVector& Location)
{
	if (!World || Tag.IsNone())
	{
		return nullptr;
	}
	for (TActorIterator<AGrimQuestAnchor> It(World); It; ++It)
	{
		if (It->ActorHasTag(Tag))
		{
			return *It;
		}
	}
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;
	AGrimQuestAnchor* Anchor = World->SpawnActor<AGrimQuestAnchor>(AGrimQuestAnchor::StaticClass(), FTransform(Location), Params);
	if (Anchor)
	{
		Anchor->Tags.Add(Tag);
#if WITH_EDITOR
		Anchor->SetActorLabel(FString::Printf(TEXT("QuestAnchor_%s"), *Tag.ToString()));
#endif
	}
	return Anchor;
}

// ───────────────────────── 이벤트 ─────────────────────────

namespace GrimQuestWorldEventsLocal // 유니티 빌드 이름 충돌 방지
{
	UGrimQuestComponent* QuestOf(const AActor* Actor)
	{
		if (!Actor)
		{
			return nullptr;
		}
		if (const APawn* Pawn = Cast<APawn>(Actor))
		{
			return Pawn->GetPlayerState() ? UGrimQuestComponent::FindForActor(Pawn->GetPlayerState()) : nullptr;
		}
		return UGrimQuestComponent::FindForActor(Actor);
	}
}

bool UGrimQuestWorldEvents::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UGrimQuestWorldEvents::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	SpawnGateAnchors(InWorld);
	if (InWorld.GetNetMode() == NM_Client)
	{
		return;
	}
	HunterDownHandle = AGrimHunter::OnAnyHunterDown.AddUObject(this, &UGrimQuestWorldEvents::HandleHunterDown);
	ActorSpawnedHandle = InWorld.AddOnActorSpawnedHandler(FOnActorSpawned::FDelegate::CreateUObject(this, &UGrimQuestWorldEvents::HandleActorSpawned));
	// 맵에 이미 있는 보스(시험 맵)
	for (TActorIterator<AGrimBossCreature> It(&InWorld); It; ++It)
	{
		HandleActorSpawned(*It);
	}
	InWorld.GetTimerManager().SetTimer(PollTimer, this, &UGrimQuestWorldEvents::PollDungeonEntry, 1.f, true);
}

void UGrimQuestWorldEvents::Deinitialize()
{
	AGrimHunter::OnAnyHunterDown.Remove(HunterDownHandle);
	if (UWorld* World = GetWorld())
	{
		World->RemoveOnActorSpawnedHandler(ActorSpawnedHandle);
		World->GetTimerManager().ClearTimer(PollTimer);
	}
	Super::Deinitialize();
}

void UGrimQuestWorldEvents::SpawnGateAnchors(UWorld& World)
{
	const FString Map = UGameplayStatics::GetCurrentLevelName(&World, true);
	const FString& Prefix = UGrimQuestSettings::Get()->DungeonGateTagPrefix;
	DungeonIds.Reset();
	for (const TPair<FName, FGrimDungeonRow>& Pair : UGrimDungeonSubsystem::LoadDungeons())
	{
		DungeonIds.Add(Pair.Key);
		if (Pair.Value.Map.Equals(Map, ESearchCase::IgnoreCase))
		{
			// 이벤트 목표(들어감 · 그 던전 보스 쓰러짐)도 이 표지를 지도에 가리킨다(GrimMapSubsystem — 표지의 태그 = 이벤트 이름)
			if (AGrimQuestAnchor* Anchor = AGrimQuestAnchor::SpawnLocal(&World, MakeEvent(Prefix, Pair.Key), Pair.Value.Entrance))
			{
				const UGrimQuestSettings* Settings = UGrimQuestSettings::Get();
				Anchor->Tags.AddUnique(MakeEvent(Settings->DungeonEnteredEventPrefix, Pair.Key));
				for (const TPair<FName, FGrimBossRow>& Boss : UGrimBossSettings::Get()->GetBosses())
				{
					if (Boss.Value.Dungeons.Contains(Pair.Key))
					{
						Anchor->Tags.AddUnique(MakeEvent(Settings->BossDefeatedEventPrefix, Boss.Key));
					}
				}
			}
		}
	}
}

int32 UGrimQuestWorldEvents::NotifyPlayersNear(UWorld* World, const FVector& Location, float Radius, FName EventId, const AActor* Extra, const AActor* Extra2)
{
	using namespace GrimQuestWorldEventsLocal;
	if (!World || World->GetNetMode() == NM_Client || EventId.IsNone())
	{
		return 0;
	}
	TSet<UGrimQuestComponent*> Told;
	auto Tell = [&Told, EventId](UGrimQuestComponent* Quest)
	{
		if (Quest && !Told.Contains(Quest))
		{
			Told.Add(Quest);
			Quest->NotifyEvent(EventId);
		}
	};
	const float RadiusSq = FMath::Square(Radius);
	for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
	{
		const APlayerController* Player = It->Get();
		const APawn* Pawn = Player ? Player->GetPawn() : nullptr;
		if (Pawn && FVector::DistSquared(Pawn->GetActorLocation(), Location) <= RadiusSq)
		{
			Tell(UGrimQuestComponent::FindForController(Player));
		}
	}
	Tell(QuestOf(Extra));
	Tell(QuestOf(Extra2));
	if (Told.Num() > 0)
	{
		UE_LOG(LogGrimQuest, Display, TEXT("[Server] 퀘스트 이벤트 %s → %d 명(반경 %.0f m)"), *EventId.ToString(), Told.Num(), Radius / 100.f);
	}
	return Told.Num();
}

int32 UGrimQuestWorldEvents::NotifyPlayersInDungeon(UWorld* World, FName EventId)
{
	if (!World || World->GetNetMode() == NM_Client || EventId.IsNone())
	{
		return 0;
	}
	int32 Told = 0;
	for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
	{
		APlayerController* Player = It->Get();
		const APawn* Pawn = Player ? Player->GetPawn() : nullptr;
		if (Pawn && UGrimDungeonSubsystem::IsInDungeon(Pawn))
		{
			if (UGrimQuestComponent* Quest = UGrimQuestComponent::FindForController(Player))
			{
				Quest->NotifyEvent(EventId);
				++Told;
			}
		}
	}
	UE_LOG(LogGrimQuest, Display, TEXT("[Server] 퀘스트 이벤트 %s → 던전 안 %d 명"), *EventId.ToString(), Told);
	return Told;
}

void UGrimQuestWorldEvents::HandleHunterDown(AGrimHunter* Hunter, AActor* Killer)
{
	UWorld* World = GetWorld();
	if (!Hunter || Hunter->GetWorld() != World)
	{
		return;
	}
	const UGrimHunterSettings* Settings = UGrimHunterSettings::Get();
	NotifyPlayersNear(World, Hunter->GetActorLocation(), Settings->QuestShareRadius, MakeEvent(Settings->DefeatedEventPrefix, Hunter->GetKind()), Killer, Hunter->GetLastPlayerDamager());
}

void UGrimQuestWorldEvents::HandleActorSpawned(AActor* Actor)
{
	if (AGrimBossCreature* Boss = Cast<AGrimBossCreature>(Actor))
	{
		Boss->OnCreatureDiedNative.AddUObject(this, &UGrimQuestWorldEvents::HandleBossDied);
	}
}

void UGrimQuestWorldEvents::HandleBossDied(AGrimCreature* Creature, AActor* Killer)
{
	const AGrimBossCreature* Boss = Cast<AGrimBossCreature>(Creature);
	UWorld* World = GetWorld();
	if (!Boss || !World)
	{
		return;
	}
	const FName EventId = MakeEvent(UGrimQuestSettings::Get()->BossDefeatedEventPrefix, Boss->GetBossId());
	if (UGrimDungeonSubsystem::IsInDungeon(Boss))
	{
		NotifyPlayersInDungeon(World, EventId);
		// 던전 밖에서 친 사람이 있을 수 없지만, 마지막으로 친 사람은 늘
		NotifyPlayersNear(World, Boss->GetActorLocation(), 0.f, EventId, Killer);
	}
	else
	{
		NotifyPlayersNear(World, Boss->GetActorLocation(), UGrimQuestSettings::Get()->BossShareRadius, EventId, Killer);
	}
}

void UGrimQuestWorldEvents::PollDungeonEntry()
{
	UWorld* World = GetWorld();
	if (!World || World->GetNetMode() == NM_Client)
	{
		return;
	}
	const UGrimDungeonSubsystem* Dungeons = World->GetSubsystem<UGrimDungeonSubsystem>();
	if (!Dungeons)
	{
		return;
	}
	TSet<TWeakObjectPtr<AController>> Inside;
	for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
	{
		APlayerController* Player = It->Get();
		const APawn* Pawn = Player ? Player->GetPawn() : nullptr;
		const FGrimDungeonRow* Row = Pawn && UGrimDungeonSubsystem::IsInDungeon(Pawn) ? Dungeons->FindDungeonAt(Pawn->GetActorLocation()) : nullptr;
		if (!Row)
		{
			continue;
		}
		Inside.Add(Player);
		if (InsideLastPoll.Contains(Player))
		{
			continue;
		}
		// 행 포인터로 던전 이름을 찾는다(던전 코드를 고치지 않으려고)
		FName DungeonId;
		for (const FName& Candidate : DungeonIds)
		{
			if (Dungeons->FindDungeon(Candidate) == Row)
			{
				DungeonId = Candidate;
				break;
			}
		}
		if (!DungeonId.IsNone())
		{
			if (UGrimQuestComponent* Quest = UGrimQuestComponent::FindForController(Player))
			{
				const FName EventId = MakeEvent(UGrimQuestSettings::Get()->DungeonEnteredEventPrefix, DungeonId);
				Quest->NotifyEvent(EventId);
				UE_LOG(LogGrimQuest, Display, TEXT("[Server] 퀘스트 이벤트 %s → %s"), *EventId.ToString(), *GetNameSafe(Player));
			}
		}
	}
	InsideLastPoll = MoveTemp(Inside);
}
