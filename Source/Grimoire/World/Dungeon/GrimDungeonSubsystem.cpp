#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "World/Dungeon/GrimDungeonMath.h"
#include "World/Dungeon/GrimDungeonProp.h"
#include "World/Dungeon/GrimDungeonTicket.h"
#include "Core/GrimGameplayTags.h"
#include "Interaction/GrimElementalObject.h"
#include "Interaction/GrimElementalStateComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/LevelStreamingDynamic.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "Misc/PackageName.h"

TStatId UGrimDungeonSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UGrimDungeonSubsystem, STATGROUP_Tickables);
}

FVector UGrimDungeonSubsystem::GetEntrance(const UWorld* World)
{
	if (const FVector Set = GetDefault<UGrimDungeonSettings>()->Entrance; !Set.IsZero())
	{
		return Set;
	}
	const APlayerStart* Best = nullptr;
	for (TActorIterator<APlayerStart> It(World); It; ++It)
	{
		if (!Best || It->GetName() < Best->GetName())
		{
			Best = *It;
		}
	}
	return Best ? Best->GetActorLocation() : FVector::ZeroVector;
}

ULevelStreamingDynamic* UGrimDungeonSubsystem::LoadLevel(UWorld* World, const FString& InInstanceName, const FVector& InOrigin)
{
	ULevelStreamingDynamic::FLoadLevelInstanceParams Params(World, GetDefault<UGrimDungeonSettings>()->Level.GetLongPackageName(), FTransform(InOrigin));
	Params.OptionalLevelNameOverride = &InInstanceName;
	bool bSuccess = false;
	ULevelStreamingDynamic* Result = ULevelStreamingDynamic::LoadLevelInstance(Params, bSuccess);
	UE_CLOG(!Result, LogGrimDungeon, Error, TEXT("던전 레벨 %s 를 띄우지 못함(패키지면 쿡 맵 목록을 본다)"), *Params.LongPackageName);
	return Result;
}

bool UGrimDungeonSubsystem::IsLevelVisible() const
{
	return Level && Level->IsLevelVisible();
}

AGrimDungeonTicket* UGrimDungeonSubsystem::FindTicket(const APlayerController* Player) const
{
	for (AGrimDungeonTicket* Ticket : Tickets)
	{
		if (IsValid(Ticket) && Ticket->GetOwner() == Player)
		{
			return Ticket;
		}
	}
	return nullptr;
}

void UGrimDungeonSubsystem::Enter(APlayerController* Player, EGrimDungeonPlace Place)
{
	UWorld* World = GetWorld();
	if (!Player || World->GetNetMode() == NM_Client || FindTicket(Player))
	{
		return;
	}
	if (!Level)
	{
		const UGrimDungeonSettings* Settings = GetDefault<UGrimDungeonSettings>();
		Origin = FGrimDungeonMath::GetOrigin(Place, GetEntrance(World), Settings->FarDistance, Settings->BelowDistance);
		// 띄울 때마다 새 이름 — 내린 레벨의 패키지가 아직 남아 있어도 부딪히지 않는다
		InstanceName = FString::Printf(TEXT("%s_Run%d"), *FPackageName::GetShortName(Settings->Level.GetLongPackageName()), ++InstanceCount);
		Level = LoadLevel(World, InstanceName, Origin);
		if (!Level)
		{
			return;
		}
	}
	AGrimDungeonTicket* Ticket = World->SpawnActorDeferred<AGrimDungeonTicket>(AGrimDungeonTicket::StaticClass(), FTransform::Identity, Player);
	Ticket->SetPlace(InstanceName, Origin);
	Ticket->FinishSpawning(FTransform::Identity);
	Tickets.Add(Ticket);
}

void UGrimDungeonSubsystem::Leave(APlayerController* Player)
{
	if (AGrimDungeonTicket* Ticket = FindTicket(Player))
	{
		Ticket->Leave(GetEntrance(GetWorld()));
	}
}

void UGrimDungeonSubsystem::Close()
{
	if (Level && Tickets.IsEmpty())
	{
		Level->SetIsRequestingUnloadAndRemoval(true);
		Level = nullptr;
		SpawnedCandle = nullptr;
	}
}

void UGrimDungeonSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	UWorld* World = GetWorld();
	if (!World || World->GetNetMode() == NM_Client || !World->HasBegunPlay())
	{
		return;
	}
	Tickets.RemoveAll([](const AGrimDungeonTicket* Ticket) { return !IsValid(Ticket); });

	if (IsLevelVisible() && !SpawnedCandle)
	{
		FActorSpawnParameters Params;
		Params.OverrideLevel = Level->GetLoadedLevel();
		SpawnedCandle = World->SpawnActor<AGrimCandle>(Origin + FVector(-300.0, 300.0, 0.0), FRotator::ZeroRotator, Params);
	}

	EmptySeconds = Tickets.IsEmpty() ? EmptySeconds + DeltaTime : 0.f;
	if (EmptySeconds >= GetDefault<UGrimDungeonSettings>()->UnloadDelaySeconds)
	{
		Close();
	}
	RescueStrays(*World);
}

void UGrimDungeonSubsystem::RescueStrays(UWorld& World)
{
	const UGrimDungeonSettings* Settings = GetDefault<UGrimDungeonSettings>();
	const FVector Entrance = GetEntrance(&World);
	for (FConstPlayerControllerIterator It = World.GetPlayerControllerIterator(); It; ++It)
	{
		APlayerController* Player = It->Get();
		const APawn* Pawn = Player ? Player->GetPawn() : nullptr;
		if (!Pawn || FindTicket(Player) || !FGrimDungeonMath::IsInDungeonArea(Pawn->GetActorLocation(), Entrance, Settings->FarDistance, Settings->BelowDistance))
		{
			continue;
		}
		UE_LOG(LogGrimDungeon, Display, TEXT("[Server] %s 가 던전 밖인데 던전 자리(%s)에 있다 — 입구로 되돌린다"), *GetNameSafe(Player), *Pawn->GetActorLocation().ToCompactString());
		AGrimDungeonTicket* Ticket = World.SpawnActorDeferred<AGrimDungeonTicket>(AGrimDungeonTicket::StaticClass(), FTransform::Identity, Player);
		Ticket->FinishSpawning(FTransform::Identity);
		Tickets.Add(Ticket);
		Ticket->Leave(Entrance);
	}
}

FString UGrimDungeonSubsystem::DescribeState(const UWorld* World)
{
	const UGrimDungeonSettings* Settings = GetDefault<UGrimDungeonSettings>();
	const FVector Entrance = GetEntrance(World);
	const auto IsHere = [&](const AActor* Actor) { return FGrimDungeonMath::IsInDungeonArea(Actor->GetActorLocation(), Entrance, Settings->FarDistance, Settings->BelowDistance); };
	TArray<FString> Lines;
	for (TActorIterator<AGrimDungeonProp> It(World); It; ++It)
	{
		if (IsHere(*It))
		{
			Lines.Add(FString::Printf(TEXT("%s=%d"), *It->GetName(), It->IsOpen() ? 1 : 0));
		}
	}
	for (TActorIterator<AGrimElementalObject> It(World); It; ++It)
	{
		if (IsHere(*It))
		{
			// 스폰된 액터는 컴퓨터마다 이름이 달라 자리로 적는다. 빛까지 본다 — 상태만 오고 연출이 안 바뀌는 일이 없게
			const UPointLightComponent* Light = It->FindComponentByClass<UPointLightComponent>();
			const FVector At = It->GetActorLocation();
			Lines.Add(FString::Printf(TEXT("Candle(%d,%d)=%.1f/%d"), FMath::RoundToInt32(At.X), FMath::RoundToInt32(At.Y),
				It->GetElementalState()->GetStateIntensity(GrimTags::State_Burning), Light && Light->IsVisible() ? 1 : 0));
		}
	}
	Lines.Sort();
	return FString::Join(Lines, TEXT(" "));
}
