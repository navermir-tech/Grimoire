#include "World/Ruins/GrimRuinChest.h"
#include "Items/GrimItemSettings.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "World/Dungeon/GrimDungeonTypes.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Landscape.h"
#include "TimerManager.h"
#include "UObject/Package.h"

DEFINE_LOG_CATEGORY(LogGrimRuins);

// ───────────────────────── 상자 ─────────────────────────

AGrimRuinChest* AGrimRuinChest::SpawnRuinChest(UWorld* World, FName InChestId, const FVector& Location, float Yaw)
{
	if (!World || World->GetNetMode() == NM_Client || InChestId.IsNone())
	{
		return nullptr;
	}
	const FTransform Transform(FRotator(0.f, Yaw, 0.f), Location);
	AGrimRuinChest* Chest = World->SpawnActorDeferred<AGrimRuinChest>(AGrimRuinChest::StaticClass(), Transform, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (!Chest)
	{
		return nullptr;
	}
	Chest->ChestId = InChestId;
	Chest->Tags.AddUnique(TEXT("RuinChest"));
	Chest->FinishSpawning(Transform);
#if WITH_EDITOR
	Chest->SetActorLabel(FString::Printf(TEXT("RuinChest_%s"), *InChestId.ToString()));
#endif
	return Chest;
}

// ───────────────────────── 서브시스템 ─────────────────────────

UGrimRuinChestSubsystem* UGrimRuinChestSubsystem::Get(const UWorld* World)
{
	return World ? World->GetSubsystem<UGrimRuinChestSubsystem>() : nullptr;
}

bool UGrimRuinChestSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

bool UGrimRuinChestSubsystem::LoadRows(const FString& CSV, TArray<TPair<FName, FGrimRuinChestRow>>& Out, TArray<FString>& OutProblems)
{
	UDataTable* Table = NewObject<UDataTable>(GetTransientPackage(), MakeUniqueObjectName(GetTransientPackage(), UDataTable::StaticClass(), TEXT("DT_RuinChests")));
	Table->RowStruct = FGrimRuinChestRow::StaticStruct();
	OutProblems.Append(Table->CreateTableFromCSVString(CSV));
	const int32 Before = Out.Num();
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		if (const FGrimRuinChestRow* Row = reinterpret_cast<const FGrimRuinChestRow*>(Pair.Value))
		{
			if (Row->ChestId.IsNone() || Row->Map.IsEmpty())
			{
				OutProblems.Add(FString::Printf(TEXT("%s: ChestId · Map 이 비었다"), *Pair.Key.ToString()));
				continue;
			}
			Out.Emplace(Pair.Key, *Row);
		}
	}
	Table->MarkAsGarbage();
	return Out.Num() > Before;
}

void UGrimRuinChestSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (InWorld.GetNetMode() == NM_Client)
	{
		return;
	}
	const UGrimRuinChestSettings* Settings = UGrimRuinChestSettings::Get();
	FString CSV;
	if (!UGrimItemSettings::LoadContentFile(Settings->RuinChestsCSV, CSV))
	{
		return;
	}
	TArray<TPair<FName, FGrimRuinChestRow>> Rows;
	TArray<FString> Problems;
	LoadRows(CSV, Rows, Problems);
	const FString Map = UGameplayStatics::GetCurrentLevelName(&InWorld, true);
	for (const TPair<FName, FGrimRuinChestRow>& Pair : Rows)
	{
		if (!UGrimDungeonSubsystem::FindChest(Pair.Value.ChestId))
		{
			Problems.Add(FString::Printf(TEXT("%s: 상자 표(Chests.csv)에 %s 가 없다"), *Pair.Key.ToString(), *Pair.Value.ChestId.ToString()));
		}
		if (Pair.Value.Map.Equals(Map, ESearchCase::IgnoreCase))
		{
			FGrimRuinChestRuntime& Entry = Chests.AddDefaulted_GetRef();
			Entry.Name = Pair.Key;
			Entry.Row = Pair.Value;
		}
	}
	for (const FString& Problem : Problems)
	{
		UE_LOG(LogGrimRuins, Warning, TEXT("폐허 상자 표 %s: %s"), *Settings->RuinChestsCSV, *Problem);
	}
	if (Chests.Num() > 0)
	{
		UE_LOG(LogGrimRuins, Display, TEXT("[Server] 폐허 상자 %d 곳(%s)"), Chests.Num(), *Map);
		InWorld.GetTimerManager().SetTimer(UpdateTimer, this, &UGrimRuinChestSubsystem::UpdateNow, FMath::Max(0.1f, Settings->UpdateInterval), true);
	}
}

void UGrimRuinChestSubsystem::Deinitialize()
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(UpdateTimer);
	}
	Chests.Reset();
	Super::Deinitialize();
}

void UGrimRuinChestSubsystem::UpdateNow()
{
	UWorld* World = GetWorld();
	if (!World || World->GetNetMode() == NM_Client)
	{
		return;
	}
	const float Radius = UGrimRuinChestSettings::Get()->PlaceRadius;
	bool bAllPlaced = true;
	for (FGrimRuinChestRuntime& Entry : Chests)
	{
		if (Entry.bPlaced && Entry.Chest.IsValid())
		{
			continue;
		}
		Entry.bPlaced = false;
		bAllPlaced = false;
		for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
		{
			const APawn* Pawn = It->Get() ? It->Get()->GetPawn() : nullptr;
			// 던전(땅 아래 2 km)에 있는 사람은 멀다
			if (Pawn && FVector::Dist2D(Pawn->GetActorLocation(), Entry.Row.Location) <= Radius && FMath::Abs(Pawn->GetActorLocation().Z - Entry.Row.Location.Z) < 50000.f)
			{
				Place(Entry);
				break;
			}
		}
	}
	if (bAllPlaced)
	{
		World->GetTimerManager().ClearTimer(UpdateTimer);
	}
}

int32 UGrimRuinChestSubsystem::PlaceAll()
{
	int32 Placed = 0;
	for (FGrimRuinChestRuntime& Entry : Chests)
	{
		if ((Entry.bPlaced && Entry.Chest.IsValid()) || Place(Entry))
		{
			++Placed;
		}
	}
	return Placed;
}

bool UGrimRuinChestSubsystem::FindChestFloor(const FVector& Around, FVector& OutFloor) const
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return false;
	}
	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(ECC_WorldStatic);
	// 1) 땅(랜드스케이프) — 막는 것을 빼며 여섯 번까지
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimRuinChestGround), false);
	FVector Land;
	bool bLand = false;
	for (int32 Try = 0; Try < 6 && !bLand; ++Try)
	{
		FHitResult Hit;
		if (!World->LineTraceSingleByObjectType(Hit, Around + FVector(0.f, 0.f, 20000.f), Around - FVector(0.f, 0.f, 30000.f), Objects, Params))
		{
			break;
		}
		if (Cast<ALandscapeProxy>(Hit.GetActor()))
		{
			Land = Hit.ImpactPoint;
			bLand = true;
		}
		else
		{
			Params.AddIgnoredActor(Hit.GetActor());
		}
	}
	if (!bLand)
	{
		return false;
	}
	// 2) 땅 바로 위의 돌바닥 · 받침(무너진 집 바닥) — 벽 꼭대기에 올리지 않게 낮은 것만
	const float Search = UGrimRuinChestSettings::Get()->FloorSearchHeight;
	FHitResult Floor;
	FCollisionQueryParams FloorParams(SCENE_QUERY_STAT(GrimRuinChestFloor), false);
	if (World->LineTraceSingleByObjectType(Floor, Land + FVector(0.f, 0.f, Search), Land - FVector(0.f, 0.f, 10.f), Objects, FloorParams)
		&& !Floor.bStartPenetrating && Floor.ImpactNormal.Z > 0.7f)
	{
		OutFloor = Floor.ImpactPoint;
		return true;
	}
	OutFloor = Land;
	return true;
}

bool UGrimRuinChestSubsystem::Place(FGrimRuinChestRuntime& Entry)
{
	FVector Floor;
	if (!FindChestFloor(Entry.Row.Location, Floor))
	{
		return false;
	}
	Entry.Chest = AGrimRuinChest::SpawnRuinChest(GetWorld(), Entry.Row.ChestId, Floor, Entry.Row.Yaw);
	Entry.bPlaced = Entry.Chest.IsValid();
	UE_LOG(LogGrimRuins, Display, TEXT("[Server] 폐허 상자 %s(%s · %s) 놓음 %s → %d"), *Entry.Name.ToString(), *Entry.Row.Poi, *Entry.Row.ChestId.ToString(),
		*Floor.ToCompactString(), Entry.bPlaced ? 1 : 0);
	return Entry.bPlaced;
}

TArray<FString> UGrimRuinChestSubsystem::Describe() const
{
	TArray<FString> Lines;
	for (const FGrimRuinChestRuntime& Entry : Chests)
	{
		const AGrimRuinChest* Chest = Entry.Chest.Get();
		Lines.Add(FString::Printf(TEXT("[RuinChestDump] %s poi=%s chest=%s placed=%d open=%d at=%s"), *Entry.Name.ToString(), *Entry.Row.Poi, *Entry.Row.ChestId.ToString(),
			Chest ? 1 : 0, Chest && Chest->IsOpen() ? 1 : 0, Chest ? *Chest->GetActorLocation().ToCompactString() : *Entry.Row.Location.ToCompactString()));
	}
	return Lines;
}

// ───────────────────────── 콘솔(개발 빌드) ─────────────────────────
//   Grim.Ruins.Chests.Dump               — [RuinChestDump] 줄마다 놓음 · 열림 · 자리
//   Grim.Ruins.Chests.Place              — 서버: 사람이 없어도 지금 놓는다(땅이 읽힌 곳만)
//   Grim.Ruins.Chests.Go <이름> [거리 m=3] [방위°=180(남)] [피치=-15] — 서버: 첫 플레이어를 그 상자 옆(방위 0 북 · 90 동)에 세워 상자를 보게
#if !UE_BUILD_SHIPPING
#include "Engine/Engine.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerState.h"
#include "HAL/IConsoleManager.h"

namespace GrimRuinChestDebugLocal
{
	template <typename FunctionType>
	void ForGameWorlds(FunctionType Function)
	{
		if (!GEngine)
		{
			return;
		}
		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			UWorld* World = Context.World();
			UGrimRuinChestSubsystem* Ruins = World && World->IsGameWorld() && World->GetNetMode() != NM_Client ? UGrimRuinChestSubsystem::Get(World) : nullptr;
			if (Ruins)
			{
				Function(World, *Ruins);
			}
		}
	}

	void Dump()
	{
		ForGameWorlds([](UWorld*, UGrimRuinChestSubsystem& Ruins)
		{
			for (const FString& Line : Ruins.Describe())
			{
				UE_LOG(LogGrimRuins, Display, TEXT("%s"), *Line);
			}
		});
	}

	void Place()
	{
		ForGameWorlds([](UWorld*, UGrimRuinChestSubsystem& Ruins)
		{
			UE_LOG(LogGrimRuins, Display, TEXT("Grim.Ruins.Chests.Place → %d / %d"), Ruins.PlaceAll(), Ruins.GetChests().Num());
		});
		Dump();
	}

	void Go(const TArray<FString>& Args)
	{
		const FName Name = Args.Num() > 0 ? FName(*Args[0]) : NAME_None;
		const float Distance = (Args.Num() > 1 ? FCString::Atof(*Args[1]) : 3.f) * 100.f;
		// 설 방위(상자에서 본 쪽, 0 = 북 +X · 90 = 동 +Y · 180 = 남) — 임시물에 덜 가리는 옆에서 찍게(12-12 메인)
		const float Bearing = Args.Num() > 2 ? FCString::Atof(*Args[2]) : 180.f;
		const float Pitch = Args.Num() > 3 ? FCString::Atof(*Args[3]) : -15.f;
		ForGameWorlds([&](UWorld* World, UGrimRuinChestSubsystem& Ruins)
		{
			const FGrimRuinChestRuntime* Entry = Ruins.GetChests().FindByPredicate([Name](const FGrimRuinChestRuntime& E) { return E.Name == Name || E.Row.ChestId == Name; });
			const AGameStateBase* GameState = World->GetGameState();
			APawn* Player = GameState && GameState->PlayerArray.Num() > 0 && GameState->PlayerArray[0] ? GameState->PlayerArray[0]->GetPawn() : nullptr;
			if (!Entry || !Player)
			{
				UE_LOG(LogGrimRuins, Warning, TEXT("Grim.Ruins.Chests.Go: 상자 %s 또는 플레이어가 없다"), *Name.ToString());
				return;
			}
			const AGrimRuinChest* Chest = Entry->Chest.Get();
			const FVector At = Chest ? Chest->GetActorLocation() : Entry->Row.Location;
			const FVector Side = FRotator(0.f, Bearing, 0.f).Vector() * Distance;
			// 상자 옆에 서서 상자를 본다. 상자가 아직 없으면(땅이 안 읽힘) 표의 Z 는 땅이 아니다 — PassWatchpost 는 표 60 m · 땅 118.6 m 라
			// 표 Z + 30 m 에 세우면 땅 속에서 세상 밑으로 떨어졌다(12-12 v2). 땅을 쏘아 보고, 못 찾으면 하늘 높이(+400 m)에서 떨어뜨린다
			FVector Spot = At + Side + FVector(0.f, 0.f, 150.f);
			if (!Chest)
			{
				FHitResult Hit;
				const FVector Column = At + Side;
				Spot = World->LineTraceSingleByChannel(Hit, Column + FVector(0.f, 0.f, 50000.f), Column - FVector(0.f, 0.f, 50000.f), ECC_Visibility)
					? Hit.ImpactPoint + FVector(0.f, 0.f, 150.f)
					: Column + FVector(0.f, 0.f, 40000.f);
			}
			const FRotator Facing(0.f, Bearing + 180.f, 0.f);
			Player->TeleportTo(Spot, Facing);
			if (APlayerController* Controller = Cast<APlayerController>(Player->GetController()))
			{
				Controller->SetControlRotation(FRotator(Pitch, Facing.Yaw, 0.f));
			}
			UE_LOG(LogGrimRuins, Display, TEXT("Grim.Ruins.Chests.Go %s → %s (상자 %s · 선 자리 %s)"), *Name.ToString(), *At.ToCompactString(),
				Chest ? TEXT("있음") : TEXT("아직 없음"), *Spot.ToCompactString());
		});
	}
}

static FAutoConsoleCommand GGrimRuinChestsDump(TEXT("Grim.Ruins.Chests.Dump"), TEXT("폐허 상자 상태([RuinChestDump])"),
	FConsoleCommandDelegate::CreateStatic(&GrimRuinChestDebugLocal::Dump));
static FAutoConsoleCommand GGrimRuinChestsPlace(TEXT("Grim.Ruins.Chests.Place"), TEXT("폐허 상자를 지금 놓는다"),
	FConsoleCommandDelegate::CreateStatic(&GrimRuinChestDebugLocal::Place));
static FAutoConsoleCommand GGrimRuinChestsGo(TEXT("Grim.Ruins.Chests.Go"), TEXT("<이름|ChestId> [거리 m=3] [방위°=180] [피치=-15] — 첫 플레이어를 상자 옆으로"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimRuinChestDebugLocal::Go));
#endif
