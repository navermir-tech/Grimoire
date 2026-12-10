#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "Factions/Hunters/GrimHunter.h"
#include "World/Dungeon/GrimChest.h"
#include "World/Dungeon/GrimDungeonDoor.h"
#include "World/Dungeon/GrimDungeonFall.h"
#include "World/Dungeon/GrimDungeonGate.h"
#include "World/Dungeon/GrimDungeonMath.h"
#include "World/Dungeon/GrimDungeonRewardComponent.h"
#include "World/Dungeon/GrimDungeonSettings.h"
#include "World/Dungeon/GrimDungeonTicket.h"
#include "Core/GrimGameplayTags.h"
#include "Interaction/GrimElementalObject.h"
#include "Interaction/GrimElementalStateComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/DataTable.h"
#include "Engine/LevelStreamingDynamic.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Info.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"

namespace GrimDungeonSubsystemLocal
{
	template <typename RowType>
	TMap<FName, RowType> LoadRows(const FString& ContentPath)
	{
		TMap<FName, RowType> Rows;
		FString Text;
		const FString Path = FPaths::ProjectContentDir() / ContentPath;
		if (!FFileHelper::LoadFileToString(Text, *Path))
		{
			UE_LOG(LogGrimDungeon, Warning, TEXT("표를 열 수 없다: %s"), *Path);
			return Rows;
		}
		UDataTable* Table = NewObject<UDataTable>(GetTransientPackage());
		Table->RowStruct = RowType::StaticStruct();
		for (const FString& Problem : Table->CreateTableFromCSVString(Text))
		{
			UE_LOG(LogGrimDungeon, Warning, TEXT("표 %s: %s"), *Path, *Problem);
		}
		Table->ForeachRow<RowType>(TEXT("GrimDungeon"), [&Rows](const FName& Name, const RowType& Row) { Rows.Add(Name, Row); });
		Table->MarkAsGarbage();
		return Rows;
	}
}

TStatId UGrimDungeonSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UGrimDungeonSubsystem, STATGROUP_Tickables);
}

void UGrimDungeonSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	Dungeons = LoadDungeons();
}

TMap<FName, FGrimDungeonRow> UGrimDungeonSubsystem::LoadDungeons()
{
	return GrimDungeonSubsystemLocal::LoadRows<FGrimDungeonRow>(GetDefault<UGrimDungeonSettings>()->DungeonsCSV);
}

void UGrimDungeonSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	const FString Map = UGameplayStatics::GetCurrentLevelName(&InWorld, true);
	for (auto It = Dungeons.CreateIterator(); It; ++It)
	{
		if (!It->Value.Map.Equals(Map, ESearchCase::IgnoreCase))
		{
			It.RemoveCurrent();
		}
	}
	if (InWorld.GetNetMode() == NM_Client)
	{
		return;
	}
	for (const TPair<FName, FGrimDungeonRow>& Pair : Dungeons)
	{
		const FTransform At(FRotator(0.0, Pair.Value.Yaw, 0.0), Pair.Value.Entrance);
		AGrimDungeonGate* Gate = InWorld.SpawnActorDeferred<AGrimDungeonGate>(AGrimDungeonGate::StaticClass(), At, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		Gate->SetDungeonId(Pair.Key);
		Gate->FinishSpawning(At);
	}
	// 보상 기록은 세이브를 읽기 전에 붙어 있어야 한다
	ActorSpawnedHandle = InWorld.AddOnActorSpawnedHandler(FOnActorSpawned::FDelegate::CreateUObject(this, &ThisClass::HandleActorSpawned));
	for (TActorIterator<APlayerState> It(&InWorld); It; ++It)
	{
		HandleActorSpawned(*It);
	}
}

void UGrimDungeonSubsystem::Deinitialize()
{
	if (UWorld* World = GetWorld())
	{
		World->RemoveOnActorSpawnedHandler(ActorSpawnedHandle);
	}
	Super::Deinitialize();
}

void UGrimDungeonSubsystem::HandleActorSpawned(AActor* Actor)
{
	UGrimDungeonRewardComponent::Ensure(Cast<APlayerState>(Actor));
}

const FGrimDungeonRow* UGrimDungeonSubsystem::FindDungeonAt(const FVector& Location) const
{
	const double Below = GetDefault<UGrimDungeonSettings>()->BelowDistance;
	const FGrimDungeonRow* Best = nullptr;
	for (const TPair<FName, FGrimDungeonRow>& Pair : Dungeons)
	{
		if (FGrimDungeonMath::IsInDungeonDepth(Location, Pair.Value.Entrance, Below)
			&& (!Best || FVector::DistSquared2D(Location, Pair.Value.Entrance) < FVector::DistSquared2D(Location, Best->Entrance)))
		{
			Best = &Pair.Value;
		}
	}
	return Best;
}

bool UGrimDungeonSubsystem::IsInDungeon(const AActor* Actor)
{
	const UWorld* World = Actor ? Actor->GetWorld() : nullptr;
	const UGrimDungeonSubsystem* Dungeon = World ? World->GetSubsystem<UGrimDungeonSubsystem>() : nullptr;
	return Dungeon && Dungeon->FindDungeonAt(Actor->GetActorLocation());
}

const FGrimChestRow* UGrimDungeonSubsystem::FindChest(FName ChestId)
{
	static const TMap<FName, FGrimChestRow> Chests = GrimDungeonSubsystemLocal::LoadRows<FGrimChestRow>(GetDefault<UGrimDungeonSettings>()->ChestsCSV);
	return Chests.Find(ChestId);
}

void UGrimDungeonSubsystem::SetRespawnPoint(const AController* Controller, AGrimDungeonRespawnPoint* Point)
{
	if (Controller)
	{
		RespawnPoints.Add(Controller, Point);
	}
}

AGrimDungeonRespawnPoint* UGrimDungeonSubsystem::GetRespawnPoint(const AController* Controller) const
{
	const TWeakObjectPtr<AGrimDungeonRespawnPoint>* Found = RespawnPoints.Find(Controller);
	return Found ? Found->Get() : nullptr;
}

int32 UGrimDungeonSubsystem::CountPlayers(const UWorld* World)
{
	int32 Count = 0;
	for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
	{
		Count += It->Get() && It->Get()->PlayerState ? 1 : 0;
	}
	return Count;
}

int32 UGrimDungeonSubsystem::PlaceHunters(UWorld* World, ULevel* InLevel, int32 Players)
{
	static const FName MarkerTag(TEXT("HunterSpawn"));
	static const FName PartyTag(TEXT("Party"));
	if (!World || !InLevel || World->GetNetMode() == NM_Client)
	{
		return 0;
	}
	const int32 PartyPlayers = GetDefault<UGrimDungeonSettings>()->PartyPlayers;
	// 표지를 먼저 모은다 — 세운 사냥꾼이 같은 레벨의 액터 목록에 들어갈 수 있다
	TArray<AActor*> Found;
	for (AActor* Marker : InLevel->Actors)
	{
		if (IsValid(Marker) && Marker->Tags.Num() >= 2 && Marker->Tags[0] == MarkerTag)
		{
			Found.Add(Marker);
		}
	}
	const int32 Markers = Found.Num();
	int32 Placed = 0;
	for (AActor* Marker : Found)
	{
		if (!FGrimDungeonMath::ShouldPlaceEnemy(Marker->Tags.Contains(PartyTag), Players, PartyPlayers))
		{
			continue;
		}
		const FVector Feet = Marker->GetActorLocation();
		if (AGrimHunter* Hunter = AGrimHunter::SpawnHunter(World, Marker->Tags[1], Feet, Marker->GetActorRotation().Yaw, Feet))
		{
			// 셋째 이후 태그(Party · 싸움 방 LockRoom_* 등)를 물려준다 — 싸움 방이 자리와 상관없이 센다
			for (int32 i = 2; i < Marker->Tags.Num(); ++i)
			{
				Hunter->Tags.AddUnique(Marker->Tags[i]);
			}
			++Placed;
		}
	}
	if (Markers > 0)
	{
		UE_LOG(LogGrimDungeon, Display, TEXT("[Server] 사냥꾼 표지 %d 곳에 %d 명 세움(사람 %d · Party 는 %d 명부터)"), Markers, Placed, Players, PartyPlayers);
	}
	return Placed;
}

ULevelStreamingDynamic* UGrimDungeonSubsystem::LoadLevel(UWorld* World, const FString& LevelPackage, const FString& InInstanceName, const FVector& Origin)
{
	ULevelStreamingDynamic::FLoadLevelInstanceParams Params(World, LevelPackage, FTransform(Origin));
	Params.OptionalLevelNameOverride = &InInstanceName;
	bool bSuccess = false;
	ULevelStreamingDynamic* Result = ULevelStreamingDynamic::LoadLevelInstance(Params, bSuccess);
	UE_CLOG(!Result, LogGrimDungeon, Error, TEXT("던전 레벨 %s 를 띄우지 못함(패키지면 쿡 맵 목록을 본다)"), *LevelPackage);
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

AGrimDungeonTicket* UGrimDungeonSubsystem::GiveTicket(APlayerController* Player, const FGrimDungeonRow& Row, bool bWithLevel)
{
	AGrimDungeonTicket* Ticket = GetWorld()->SpawnActorDeferred<AGrimDungeonTicket>(AGrimDungeonTicket::StaticClass(), FTransform::Identity, Player);
	Ticket->SetPlace(Row, bWithLevel ? InstanceName : FString());
	Ticket->FinishSpawning(FTransform::Identity);
	Tickets.Add(Ticket);
	return Ticket;
}

bool UGrimDungeonSubsystem::Enter(APlayerController* Player, FName DungeonId)
{
	UWorld* World = GetWorld();
	const FGrimDungeonRow* Row = FindDungeon(DungeonId);
	if (!Player || !Row || World->GetNetMode() == NM_Client || FindTicket(Player))
	{
		return false;
	}
	if (Level && OpenDungeonId != DungeonId)
	{
		// ponytail: 한 번에 하나. 던전이 둘이 되면 Level · Tickets 를 던전마다 둔다
		UE_LOG(LogGrimDungeon, Warning, TEXT("[Server] 다른 던전 %s 가 열려 있어 %s 에 못 들어간다"), *OpenDungeonId.ToString(), *DungeonId.ToString());
		return false;
	}
	if (!Level)
	{
		// 띄울 때마다 새 이름 — 내린 레벨의 패키지가 아직 남아 있어도 부딪히지 않는다
		InstanceName = FString::Printf(TEXT("%s_Run%d"), *FPackageName::GetShortName(Row->Level), ++InstanceCount);
		Level = LoadLevel(World, Row->Level, InstanceName, FGrimDungeonMath::GetOrigin(Row->Entrance, GetDefault<UGrimDungeonSettings>()->BelowDistance));
		if (!Level)
		{
			return false;
		}
		OpenDungeonId = DungeonId;
	}
	GiveTicket(Player, *Row, true);
	return true;
}

bool UGrimDungeonSubsystem::Leave(APlayerController* Player)
{
	AGrimDungeonTicket* Ticket = FindTicket(Player);
	if (Ticket)
	{
		Ticket->Leave(false);
	}
	return Ticket != nullptr;
}

void UGrimDungeonSubsystem::Close()
{
	if (!Level || !Tickets.IsEmpty())
	{
		return;
	}
	Level->SetIsRequestingUnloadAndRemoval(true);
	Level = nullptr;
	bHuntersPlaced = false;
	// 안에서 스폰된 것(떨어진 아이템 · 적)은 바깥 레벨에 속해 같이 안 내려간다 — 두면 다음에 열 때 그 자리에 있다
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		const APawn* Pawn = Cast<APawn>(*It);
		if (It->GetLevel() == GetWorld()->PersistentLevel && It->GetIsReplicated() && !It->IsA<AInfo>() && !(Pawn && Pawn->GetPlayerState()) && IsInDungeon(*It))
		{
			It->Destroy();
		}
	}
}

void UGrimDungeonSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	UWorld* World = GetWorld();
	if (!World || World->GetNetMode() == NM_Client || !World->HasBegunPlay() || Dungeons.IsEmpty())
	{
		return;
	}
	Tickets.RemoveAll([](const AGrimDungeonTicket* Ticket) { return !IsValid(Ticket); });
	EmptySeconds = Tickets.IsEmpty() ? EmptySeconds + DeltaTime : 0.f;
	if (FGrimDungeonMath::ShouldClose(Tickets.Num(), EmptySeconds, GetDefault<UGrimDungeonSettings>()->UnloadDelaySeconds))
	{
		Close();
	}
	// 던전 레벨이 서버에 뜨면 한 번 — 쓰러진 사냥꾼은 그 던전이 열려 있는 동안 다시 서지 않는다
	if (!bHuntersPlaced && Level && Level->IsLevelVisible() && Level->GetLoadedLevel())
	{
		bHuntersPlaced = true;
		PlaceHunters(World, Level->GetLoadedLevel(), CountPlayers(World));
	}
	RescueStrays(*World);
}

void UGrimDungeonSubsystem::RescueStrays(UWorld& World)
{
	for (FConstPlayerControllerIterator It = World.GetPlayerControllerIterator(); It; ++It)
	{
		APlayerController* Player = It->Get();
		const APawn* Pawn = Player ? Player->GetPawn() : nullptr;
		const FGrimDungeonRow* Row = Pawn && !FindTicket(Player) ? FindDungeonAt(Pawn->GetActorLocation()) : nullptr;
		if (Row)
		{
			UE_LOG(LogGrimDungeon, Display, TEXT("[Server] %s 가 던전 밖인데 던전 자리(%s)에 있다 — 입구로 되돌린다"), *GetNameSafe(Player), *Pawn->GetActorLocation().ToCompactString());
			GiveTicket(Player, *Row, false)->Leave(true);
		}
	}
}

FString UGrimDungeonSubsystem::DescribeState(const UWorld* World)
{
	TArray<FString> Lines;
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		const AGrimDungeonDoor* Door = Cast<AGrimDungeonDoor>(*It);
		const AGrimChest* Chest = Cast<AGrimChest>(*It);
		const AGrimElementalObject* Lamp = Cast<AGrimElementalObject>(*It);
		if ((!Door && !Chest && !Lamp) || !IsInDungeon(*It))
		{
			continue;
		}
		if (Lamp)
		{
			// 빛까지 본다 — 상태만 오고 연출이 안 바뀌는 일이 없게
			const UPointLightComponent* Light = Lamp->FindComponentByClass<UPointLightComponent>();
			Lines.Add(FString::Printf(TEXT("%s=%.1f/%d"), *It->GetName(), Lamp->GetElementalState()->GetStateIntensity(GrimTags::State_Burning), Light && Light->IsVisible() ? 1 : 0));
		}
		else
		{
			Lines.Add(FString::Printf(TEXT("%s=%d"), *It->GetName(), (Door ? Door->IsOpen() : Chest->IsOpen()) ? 1 : 0));
		}
	}
	Lines.Sort();
	return FString::Join(Lines, TEXT(" "));
}
