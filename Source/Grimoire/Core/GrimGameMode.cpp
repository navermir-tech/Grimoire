#include "Core/GrimGameMode.h"
#include "Core/GrimGameState.h"
#include "Core/GrimPlayerState.h"
#include "Core/GrimSpawnSettings.h"
#include "Character/GrimPlayerCharacter.h"
#include "Character/GrimPlayerController.h"
#include "Grimoire.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Controller.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"

AGrimGameMode::AGrimGameMode()
{
	GameStateClass = AGrimGameState::StaticClass();
	PlayerStateClass = AGrimPlayerState::StaticClass();
	DefaultPawnClass = AGrimPlayerCharacter::StaticClass();
	PlayerControllerClass = AGrimPlayerController::StaticClass();
}

void AGrimGameMode::GatherTowerRooms(TArray<APlayerStart*>& OutStarts, TArray<FGrimTowerRoomStart>& OutRooms) const
{
	const FString& Prefix = UGrimSpawnSettings::Get()->TowerRoomTagPrefix;
	for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
	{
		int32 Number = 0;
		if (FGrimSpawnMath::ParseRoomNumber(It->PlayerStartTag, Prefix, Number))
		{
			OutStarts.Add(*It);
			OutRooms.Add({ Number, It->GetActorLocation() });
		}
	}
}

AActor* AGrimGameMode::ChooseRespawnStart(AController* Player)
{
	const UGrimSpawnSettings* Settings = UGrimSpawnSettings::Get();
	if (Settings->bRandomRespawnRoom)
	{
		TArray<APlayerStart*> Starts;
		TArray<FGrimTowerRoomStart> Rooms;
		GatherTowerRooms(Starts, Rooms);
		FRandomStream Random(FMath::Rand());
		const int32 Index = FGrimSpawnMath::ChooseRespawnRoom(Rooms, Settings->RespawnRoomNumbers, Random);
		if (Index != INDEX_NONE)
		{
			UE_LOG(LogGrimoire, Display, TEXT("[Server] 부활 자리: %s → %s(탑 방 %d 무작위, 후보 방 %d) at=%s"), *GetNameSafe(Player), *GetNameSafe(Starts[Index]),
				Rooms[Index].Number, Settings->RespawnRoomNumbers.Num() > 0 ? Settings->RespawnRoomNumbers.Num() : Rooms.Num(), *Rooms[Index].Location.ToCompactString());
			return Starts[Index];
		}
	}
	return Player ? FindPlayerStart(Player) : nullptr; // 탑 방이 없는 맵(L_Tower) — 처음 깬 자리
}

AActor* AGrimGameMode::ChoosePlayerStart_Implementation(AController* Player)
{
	UWorld* World = GetWorld();
	const UGrimSpawnSettings* Settings = UGrimSpawnSettings::Get();
	TArray<APlayerStart*> Starts;
	TArray<FGrimTowerRoomStart> Rooms;
	GatherTowerRooms(Starts, Rooms);
	if (Rooms.Num() == 0)
	{
		return Super::ChoosePlayerStart_Implementation(Player); // 탑 방이 없는 맵(L_Tower) — 엔진 기본
	}

	TArray<FVector> Others;
	for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
	{
		const APlayerController* Other = It->Get();
		const APawn* Pawn = Other ? Other->GetPawn() : nullptr;
		if (Pawn && Other != Player)
		{
			Others.Add(Pawn->GetActorLocation());
		}
	}
	const int32 Index = FGrimSpawnMath::ChooseTowerRoom(Rooms, Others, Settings->OccupiedRadius);
	UE_LOG(LogGrimoire, Display, TEXT("[Server] 시작 자리: %s → %s(탑 방 %d, 후보 %d · 다른 플레이어 %d)"), *GetNameSafe(Player), *GetNameSafe(Starts[Index]),
		Rooms[Index].Number, Rooms.Num(), Others.Num());
	return Starts[Index];
}
