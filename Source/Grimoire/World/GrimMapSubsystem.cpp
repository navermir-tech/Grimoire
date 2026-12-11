#include "World/GrimMapSubsystem.h"

#include "World/GrimMapComponent.h"
#include "World/GrimMapMarkerComponent.h"
#include "World/GrimMapSettings.h"
#include "Core/GrimPlayerState.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureMath.h"
#include "Creatures/GrimCreatureTamingComponent.h"
#include "Factions/GrimTowerNPC.h"
#include "Quest/GrimQuestComponent.h"
#include "Quest/GrimQuestSettings.h"
#include "Quest/GrimQuestWorldEvents.h"
#include "Survival/GrimSurvivalComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"

bool UGrimMapSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

bool UGrimMapSubsystem::IsServer() const
{
	const UWorld* World = GetWorld();
	return World && World->GetNetMode() != NM_Client;
}

FString UGrimMapSubsystem::GetShortMapName() const
{
	const UWorld* World = GetWorld();
	return World ? UWorld::RemovePIEPrefix(World->GetMapName()) : FString();
}

const FGrimMapData& UGrimMapSubsystem::GetMapData() const
{
	return UGrimMapSettings::GetMapData(GetShortMapName());
}

FGrimMapInteriorHit UGrimMapSubsystem::FindInteriorAt(const FVector& FeetWorld) const
{
	return FGrimMapMath::FindInterior(GetMapData(), FeetWorld);
}

void UGrimMapSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (!IsServer())
	{
		return;
	}
	// 지도 기록은 지도가 없는 맵에서도 세이브에 남아야 하니 컴포넌트는 늘 붙인다(밝히기만 지도 맵에서)
	ActorSpawnedHandle = InWorld.AddOnActorSpawnedHandler(FOnActorSpawned::FDelegate::CreateWeakLambda(this, [this](AActor* Actor)
	{
		if (APlayerState* PlayerState = Cast<APlayerState>(Actor))
		{
			EnsureComponent(PlayerState);
		}
	}));
	if (const AGameStateBase* GameState = InWorld.GetGameState())
	{
		for (APlayerState* PlayerState : GameState->PlayerArray)
		{
			EnsureComponent(PlayerState);
		}
	}
	const UGrimMapSettings* Settings = UGrimMapSettings::Get();
	if (GetMapData().Markers.Num() > 0)
	{
		UE_LOG(LogGrimMap, Log, TEXT("[Server] 지도 맵 %s — 표식 %d, %.1f 초마다 %.0f m 안을 밝힌다"), *GetShortMapName(), GetMapData().Markers.Num(), Settings->RevealIntervalSeconds, Settings->RevealRadiusMeters);
		InWorld.GetTimerManager().SetTimer(RevealTimer, FTimerDelegate::CreateUObject(this, &UGrimMapSubsystem::RevealNow), Settings->RevealIntervalSeconds, true);
	}
	// 일행 위치는 혼자일 때도 돌려 둔다(가만히 있으면 복제하지 않는다)
	InWorld.GetTimerManager().SetTimer(PartyTimer, FTimerDelegate::CreateUObject(this, &UGrimMapSubsystem::UpdatePartyNow), Settings->PartyUpdateSeconds, true);
}

void UGrimMapSubsystem::Deinitialize()
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(RevealTimer);
		World->GetTimerManager().ClearTimer(PartyTimer);
		World->RemoveOnActorSpawnedHandler(ActorSpawnedHandle);
	}
	Super::Deinitialize();
}

UGrimMapComponent* UGrimMapSubsystem::EnsureComponent(APlayerState* PlayerState)
{
	if (!PlayerState || !IsServer() || !Cast<AGrimPlayerState>(PlayerState))
	{
		return nullptr;
	}
	if (UGrimMapComponent* Existing = UGrimMapComponent::FindForPlayerState(PlayerState))
	{
		return Existing;
	}
	UGrimMapComponent* Map = NewObject<UGrimMapComponent>(PlayerState, UGrimMapComponent::StaticClass(), UGrimMapComponent::ComponentName);
	PlayerState->AddInstanceComponent(Map);
	Map->RegisterComponent();
	return Map;
}

void UGrimMapSubsystem::RevealNow()
{
	const UWorld* World = GetWorld();
	const AGameStateBase* GameState = World ? World->GetGameState() : nullptr;
	if (!GameState || !IsServer())
	{
		return;
	}
	const FGrimMapData& Data = GetMapData();
	const float Radius = UGrimMapSettings::Get()->RevealRadiusMeters;
	for (APlayerState* PlayerState : GameState->PlayerArray)
	{
		if (UGrimMapComponent* Map = UGrimMapComponent::FindForPlayerState(PlayerState))
		{
			Map->ServerReveal(Data, Radius);
		}
	}
}

void UGrimMapSubsystem::UpdatePartyNow()
{
	const UWorld* World = GetWorld();
	const AGameStateBase* GameState = World ? World->GetGameState() : nullptr;
	if (!GameState || !IsServer())
	{
		return;
	}
	for (APlayerState* PlayerState : GameState->PlayerArray)
	{
		if (UGrimMapComponent* Map = UGrimMapComponent::FindForPlayerState(PlayerState))
		{
			Map->ServerUpdatePartyState();
		}
	}
}

// ───────────────────────── 아이콘 모으기(클라이언트 표시) ─────────────────────────

void UGrimMapSubsystem::GatherIcons(const APlayerController* Viewer, TArray<FGrimMapIcon>& Out) const
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
	const UGrimMapSettings* Settings = UGrimMapSettings::Get();
	const APlayerState* ViewerState = Viewer ? Viewer->PlayerState.Get() : nullptr;
	const APawn* ViewerPawn = Viewer ? Viewer->GetPawn() : nullptr;

	// 일행 — 폰이 이 기기에 있으면 그 자리, 없으면 서버가 보낸 낮은 빈도 자리
	if (const AGameStateBase* GameState = World->GetGameState())
	{
		int32 ColorIndex = 0;
		for (const APlayerState* PlayerState : GameState->PlayerArray)
		{
			if (!PlayerState || PlayerState->IsInactive())
			{
				continue;
			}
			const int32 MyColor = ColorIndex++;
			if (PlayerState == ViewerState)
			{
				continue;
			}
			const UGrimMapComponent* Map = UGrimMapComponent::FindForPlayerState(PlayerState);
			const APawn* Pawn = PlayerState->GetPawn();
			FGrimMapIcon Icon;
			Icon.Kind = EGrimMapIconKind::Party;
			if (Pawn && Pawn != ViewerPawn)
			{
				Icon.World = Pawn->GetActorLocation();
				Icon.Yaw = Pawn->GetActorRotation().Yaw;
			}
			else if (Map && Map->GetPartyState().bValid)
			{
				Icon.World = Map->GetPartyState().Location;
				Icon.Yaw = Map->GetPartyState().Yaw;
			}
			else
			{
				continue;
			}
			Icon.Label = FText::FromString(PlayerState->GetPlayerName());
			if (Settings->PartyColors.Num() > 0)
			{
				Icon.Color = Settings->PartyColors[MyColor % Settings->PartyColors.Num()];
			}
			const UGrimSurvivalComponent* Survival = PlayerState->FindComponentByClass<UGrimSurvivalComponent>();
			Icon.bBlink = (Survival && Survival->IsDowned()) || (Map && Map->GetPartyState().bDowned);
			Out.Add(MoveTemp(Icon));
		}
	}

	// 마법탑 NPC(게시판은 사람이 아니라 뺀다)
	for (TActorIterator<AGrimTowerNPC> It(World); It; ++It)
	{
		if (It->IsA<AGrimQuestBoard>() || It->IsHidden() || It->IsActorBeingDestroyed())
		{
			continue;
		}
		FGrimMapIcon Icon;
		Icon.Kind = EGrimMapIconKind::Npc;
		Icon.World = It->GetActorLocation();
		Icon.Yaw = It->GetActorRotation().Yaw;
		Icon.Label = It->GetDisplayName();
		Out.Add(MoveTemp(Icon));
	}

	// 마법 생물 — 선공(기질 Aggressive)이면 빨간 원, 아니면 하늘색 원(Q169 시험 → Q290 기본 끔 — bShowWildCreatures). 내 길들인 생물은 작은 점
	for (TActorIterator<AGrimCreature> It(World); It; ++It)
	{
		const AGrimCreature* Creature = *It;
		if (Creature->IsDead() || Creature->IsShadowHidden() || Creature->IsHidden() || Creature->IsActorBeingDestroyed())
		{
			continue;
		}
		EGrimMapIconKind Kind;
		const UGrimCreatureTamingComponent* Taming = Creature->FindComponentByClass<UGrimCreatureTamingComponent>();
		if (Taming && Taming->IsTamed() && ViewerState && Taming->GetOwnerPlayerState() == ViewerState)
		{
			Kind = EGrimMapIconKind::Companion;
		}
		else if (!Settings->bShowWildCreatures)
		{
			continue;
		}
		else if (Taming && Taming->IsTamed())
		{
			Kind = EGrimMapIconKind::CreatureCalm; // 남의 길들인 생물은 덤비지 않는다
		}
		else
		{
			Kind = Creature->GetTemperamentInfo().Temperament == EGrimCreatureTemperament::Aggressive ? EGrimMapIconKind::CreatureHostile : EGrimMapIconKind::CreatureCalm;
		}
		FGrimMapIcon Icon;
		Icon.Kind = Kind;
		Icon.World = Creature->GetActorLocation();
		Icon.Yaw = Creature->GetActorRotation().Yaw;
		Out.Add(MoveTemp(Icon));
	}

	// 「지도 표시」를 단 액터(사냥꾼 · 개발 표식 …)
	TArray<UGrimMapMarkerComponent*> Markers;
	UGrimMapMarkerComponent::GetRegistered(World, Markers);
	for (const UGrimMapMarkerComponent* Marker : Markers)
	{
		const AActor* Owner = Marker->GetOwner();
		if (!Marker->bVisibleOnMap || !Owner || Owner->IsHidden() || Owner->IsActorBeingDestroyed())
		{
			continue;
		}
		FGrimMapIcon Icon;
		Icon.Kind = Marker->Kind;
		Icon.World = Owner->GetActorLocation();
		Icon.Yaw = Owner->GetActorRotation().Yaw;
		Icon.Label = Marker->Label;
		Out.Add(MoveTemp(Icon));
	}

	GatherQuestTargets(Viewer, Out);
}

void UGrimMapSubsystem::GatherQuestTargets(const APlayerController* Viewer, TArray<FGrimMapIcon>& Out) const
{
	UWorld* World = GetWorld();
	const UGrimQuestComponent* Quest = UGrimQuestComponent::FindForController(Viewer);
	if (!World || !Quest)
	{
		return;
	}
	const FGrimQuestLog& Log = Quest->GetLog();
	const FGrimQuestDatabase& Database = UGrimQuestSettings::GetQuestDatabase();
	// 추적하는 퀘스트 하나(퀘스트 추적 위젯처럼 시험이 먼저, 아니면 맨 앞)
	const FGrimQuestProgress* Tracked = nullptr;
	for (const FGrimQuestProgress& Progress : Log.Active)
	{
		const FGrimQuestDef* Def = Database.Find(Progress.QuestId);
		if (!Tracked || (Def && Def->IsTrial()))
		{
			Tracked = &Progress;
		}
	}
	const FGrimQuestDef* Def = Tracked ? Database.Find(Tracked->QuestId) : nullptr;
	if (!Def || !Def->Steps.IsValidIndex(Tracked->Step))
	{
		QuestCache = FQuestTargetCache();
		return;
	}

	const double Now = World->GetTimeSeconds();
	if (QuestCache.QuestId != Tracked->QuestId || QuestCache.Step != Tracked->Step || Now - QuestCache.BuiltAt > 3.0)
	{
		QuestCache = FQuestTargetCache();
		QuestCache.QuestId = Tracked->QuestId;
		QuestCache.Step = Tracked->Step;
		QuestCache.BuiltAt = Now;
		const TArray<FGrimQuestObjectiveDef>& Objectives = Def->Steps[Tracked->Step].Objectives;
		for (int32 Index = 0; Index < Objectives.Num(); ++Index)
		{
			const FGrimQuestObjectiveDef& Objective = Objectives[Index];
			if (Objective.Target.IsNone() || (Tracked->Counts.IsValidIndex(Index) && Tracked->Counts[Index] >= Objective.Count))
			{
				continue;
			}
			switch (Objective.Type)
			{
			case EGrimQuestObjectiveType::TalkToNpc:
				for (TActorIterator<AGrimTowerNPC> It(World); It; ++It)
				{
					if (It->GetNpcId() == Objective.Target)
					{
						QuestCache.Actors.Add(*It);
						QuestCache.Labels.Add(FText::FromString(Objective.Text));
					}
				}
				break;
			case EGrimQuestObjectiveType::ReachLocation:
			case EGrimQuestObjectiveType::ElementalState:
			case EGrimQuestObjectiveType::HitTarget:
			case EGrimQuestObjectiveType::BreakTarget:
				for (TActorIterator<AActor> It(World); It; ++It)
				{
					if (It->ActorHasTag(Objective.Target))
					{
						QuestCache.Actors.Add(*It);
						QuestCache.Labels.Add(FText::FromString(Objective.Text));
					}
				}
				break;
			case EGrimQuestObjectiveType::Event:
				// 세계 이벤트(야영지 · 사냥꾼 · 던전 · 보스) — 그 이벤트 이름을 태그로 가진 퀘스트 표지(AGrimQuestAnchor)만
				for (TActorIterator<AGrimQuestAnchor> It(World); It; ++It)
				{
					if (It->ActorHasTag(Objective.Target))
					{
						QuestCache.Actors.Add(*It);
						QuestCache.Labels.Add(FText::FromString(Objective.Text));
					}
				}
				break;
			default:
				break;
			}
		}
	}
	for (int32 Index = 0; Index < QuestCache.Actors.Num(); ++Index)
	{
		if (const AActor* Actor = QuestCache.Actors[Index].Get())
		{
			FGrimMapIcon Icon;
			Icon.Kind = EGrimMapIconKind::Quest;
			Icon.World = Actor->GetActorLocation();
			Icon.Label = QuestCache.Labels[Index];
			Out.Add(MoveTemp(Icon));
		}
	}
}
