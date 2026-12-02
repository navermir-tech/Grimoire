#include "Core/GrimGameMode.h"
#include "Core/GrimGameState.h"
#include "Core/GrimPlayerState.h"
#include "Core/GrimSpawnSettings.h"
#include "Save/GrimPlayerIdentity.h"
#include "Character/GrimPlayerCharacter.h"
#include "Character/GrimPlayerController.h"
#include "Grimoire.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Controller.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "GameFramework/PlayerState.h"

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
		const int32 First = GetFirstRoomNumber(Player);
		const int32 Index = FGrimSpawnMath::ChooseRespawnRoomInGroup(Rooms, Settings->RespawnRoomNumbers, First, Settings->RespawnGroupSize, Random);
		if (Index != INDEX_NONE)
		{
			UE_LOG(LogGrimoire, Display, TEXT("[Server] 부활 자리: %s → %s(탑 방 %d 무작위 — 처음 깬 방 %d · 무리 %d, 후보 방 %d) at=%s"), *GetNameSafe(Player), *GetNameSafe(Starts[Index]),
				Rooms[Index].Number, First, FGrimSpawnMath::RoomGroup(First, Settings->RespawnGroupSize),
				Settings->RespawnRoomNumbers.Num() > 0 ? Settings->RespawnRoomNumbers.Num() : Rooms.Num(), *Rooms[Index].Location.ToCompactString());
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
	const FString Key = PlayerKey(Player);
	if (!Key.IsEmpty() && !FirstRoomByPlayer.Contains(Key))
	{
		FirstRoomByPlayer.Add(Key, Rooms[Index].Number);      // 처음 깬 방 — 부활 무리(기숙사)
	}
	UE_LOG(LogGrimoire, Display, TEXT("[Server] 시작 자리: %s → %s(탑 방 %d, 후보 %d · 다른 플레이어 %d)"), *GetNameSafe(Player), *GetNameSafe(Starts[Index]),
		Rooms[Index].Number, Rooms.Num(), Others.Num());
	return Starts[Index];
}

FString AGrimGameMode::PlayerKey(const AController* Player)
{
	const APlayerState* State = Player ? Player->PlayerState.Get() : nullptr;
	if (!State)
	{
		return FString();
	}
	const FString Id = FGrimPlayerIdentity::ResolveServerSide(State);       // 세이브와 같은 플레이어 열쇠(로컬 · 로그인 옵션 · 고유 ID · 이름)
	return Id.IsEmpty() ? FString::Printf(TEXT("Player%d"), State->GetPlayerId()) : Id;
}

int32 AGrimGameMode::GetFirstRoomNumber(const AController* Player) const
{
	const int32* Found = FirstRoomByPlayer.Find(PlayerKey(Player));
	return Found ? *Found : 0;
}
