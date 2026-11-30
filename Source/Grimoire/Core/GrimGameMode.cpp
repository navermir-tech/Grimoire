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

AActor* AGrimGameMode::ChoosePlayerStart_Implementation(AController* Player)
{
	UWorld* World = GetWorld();
	const UGrimSpawnSettings* Settings = UGrimSpawnSettings::Get();
	TArray<APlayerStart*> Starts;
	TArray<FGrimTowerRoomStart> Rooms;
	for (TActorIterator<APlayerStart> It(World); It; ++It)
	{
		int32 Number = 0;
		if (FGrimSpawnMath::ParseRoomNumber(It->PlayerStartTag, Settings->TowerRoomTagPrefix, Number))
		{
			Starts.Add(*It);
			Rooms.Add({ Number, It->GetActorLocation() });
		}
	}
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
