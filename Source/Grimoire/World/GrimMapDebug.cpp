// 지도 · 미니맵 개발 콘솔(개발 빌드) — docs/systems/map-minimap.md 「콘솔」.
// 기록(가 본 곳 · 핀)을 바꾸는 명령은 서버(권한) 월드에서만 돈다. 화면만 바꾸는 명령(줌 · 북쪽 · 층 · 생물 표시)은 로컬.

#include "World/GrimMapComponent.h"
#include "World/GrimMapMarkerComponent.h"
#include "World/GrimMapSettings.h"
#include "World/GrimMapSubsystem.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "World/Dungeon/GrimDungeonTypes.h"
#include "UI/GrimMinimapWidget.h"
#include "UI/GrimUISubsystem.h"
#include "UI/GrimWorldMapWidget.h"
#include "Components/SceneComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "HAL/IConsoleManager.h"

#if !UE_BUILD_SHIPPING

namespace GrimMapDebugLocal
{
	void ForEachGameWorld(TFunctionRef<void(UWorld*)> Fn)
	{
		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			if (UWorld* World = Context.World(); World && World->IsGameWorld())
			{
				Fn(World);
			}
		}
	}

	APlayerController* FindLocalController(UWorld* World)
	{
		for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
		{
			if (APlayerController* PlayerController = It->Get(); PlayerController && PlayerController->IsLocalController())
			{
				return PlayerController;
			}
		}
		return nullptr;
	}

	bool ParseKind(const FString& Text, EGrimMapIconKind& Out)
	{
		const UEnum* Enum = StaticEnum<EGrimMapIconKind>();
		const int64 Value = Enum->GetValueByNameString(Text, EGetByNameFlags::None);
		if (Value == INDEX_NONE)
		{
			return false;
		}
		Out = static_cast<EGrimMapIconKind>(Value);
		return true;
	}

	void ForEachServerMap(UWorld* World, TFunctionRef<void(UGrimMapComponent&, APlayerState&)> Fn)
	{
		if (World->GetNetMode() == NM_Client)
		{
			return;
		}
		if (const AGameStateBase* GameState = World->GetGameState())
		{
			for (APlayerState* PlayerState : GameState->PlayerArray)
			{
				if (UGrimMapComponent* Map = UGrimMapComponent::FindForPlayerState(PlayerState))
				{
					Fn(*Map, *PlayerState);
				}
			}
		}
	}

	void Run(const TArray<FString>& Args)
	{
		if (Args.Num() == 0)
		{
			UE_LOG(LogGrimMap, Display, TEXT("Grim.Map: Where | Reveal [반지름 m] | RevealAll | Reset | Pin <U> <V> | Reload | Show 0/1 | Creatures 0/1 | Zoom <단계|-1> | North 0/1/-1 | Floor <실내> <층> | Span <m> | Spawn <Kind> <앞 m> [오른쪽 m] [이름]"));
			return;
		}
		const FString Sub = Args[0];
		UGrimMapSettings* MutableSettings = GetMutableDefault<UGrimMapSettings>();

		if (Sub.Equals(TEXT("Reload"), ESearchCase::IgnoreCase))
		{
			UGrimMapSettings::ReloadData();
			UE_LOG(LogGrimMap, Display, TEXT("지도 자료를 다시 읽는다"));
			return;
		}
		if (Sub.Equals(TEXT("Show"), ESearchCase::IgnoreCase))
		{
			MutableSettings->bShowMinimap = Args.Num() < 2 || FCString::Atoi(*Args[1]) != 0;
			UE_LOG(LogGrimMap, Display, TEXT("미니맵 %s"), MutableSettings->bShowMinimap ? TEXT("켬") : TEXT("끔"));
			return;
		}
		if (Sub.Equals(TEXT("Creatures"), ESearchCase::IgnoreCase))
		{
			MutableSettings->bShowWildCreatures = Args.Num() < 2 || FCString::Atoi(*Args[1]) != 0;
			UE_LOG(LogGrimMap, Display, TEXT("마법 생물 표시 %s(Q290 — 기본 끔, 비교용)"), MutableSettings->bShowWildCreatures ? TEXT("켬") : TEXT("끔"));
			return;
		}
		if (Sub.Equals(TEXT("Zoom"), ESearchCase::IgnoreCase) || Sub.Equals(TEXT("North"), ESearchCase::IgnoreCase))
		{
			const int32 Value = Args.Num() > 1 ? FCString::Atoi(*Args[1]) : -1;
			const bool bZoom = Sub.Equals(TEXT("Zoom"), ESearchCase::IgnoreCase);
			UGrimUISubsystem::ForEach([Value, bZoom](UGrimUISubsystem& UI)
			{
				if (UGrimMinimapWidget* Minimap = UI.GetMinimap())
				{
					if (bZoom)
					{
						Minimap->SetZoomOverride(Value);
					}
					else
					{
						// North 1 = 북쪽 고정 → 돌아감 끔
						Minimap->SetRotateOverride(Value < 0 ? -1 : (Value != 0 ? 0 : 1));
					}
				}
			});
			return;
		}
		if (Sub.Equals(TEXT("Floor"), ESearchCase::IgnoreCase) || Sub.Equals(TEXT("Span"), ESearchCase::IgnoreCase))
		{
			const bool bFloor = Sub.Equals(TEXT("Floor"), ESearchCase::IgnoreCase);
			const int32 A = Args.Num() > 1 ? FCString::Atoi(*Args[1]) : INDEX_NONE;
			const int32 B = Args.Num() > 2 ? FCString::Atoi(*Args[2]) : 0;
			const float Span = Args.Num() > 1 ? FCString::Atof(*Args[1]) : 1400.f;
			UGrimUISubsystem::ForEach([&](UGrimUISubsystem& UI)
			{
				UI.SetWorldMapOpen(true);
				if (UGrimWorldMapWidget* Map = UI.GetWorldMap())
				{
					if (bFloor)
					{
						Map->ShowFloor(A, B);
					}
					else
					{
						Map->SetSpan(Span);
					}
				}
			});
			return;
		}

		ForEachGameWorld([&](UWorld* World)
		{
			UGrimMapSubsystem* MapSystem = World->GetSubsystem<UGrimMapSubsystem>();
			if (!MapSystem)
			{
				return;
			}
			const FGrimMapData& Data = MapSystem->GetMapData();
			if (Sub.Equals(TEXT("Where"), ESearchCase::IgnoreCase))
			{
				APlayerController* PC = FindLocalController(World);
				const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
				if (!Pawn)
				{
					return;
				}
				const FVector Location = Pawn->GetActorLocation();
				const FVector2D Map = FGrimMapMath::WorldToMap(Data, Location);
				const FGrimMapInteriorHit Hit = MapSystem->FindInteriorAt(Location - FVector(0.f, 0.f, 90.f));
				const UGrimMapComponent* MapComponent = UGrimMapComponent::FindForActor(PC);
				TArray<FGrimMapIcon> Icons;
				MapSystem->GatherIcons(PC, Icons);
				int32 Counts[16] = {};
				for (const FGrimMapIcon& Icon : Icons)
				{
					++Counts[FMath::Clamp(static_cast<int32>(Icon.Kind), 0, 15)];
				}
				int32 AllPins = 0;
				if (const AGameStateBase* GameState = World->GetGameState())
				{
					for (const APlayerState* PlayerState : GameState->PlayerArray)
					{
						if (const UGrimMapComponent* Other = UGrimMapComponent::FindForPlayerState(PlayerState))
						{
							AllPins += Other->GetPins().Num();
						}
					}
				}
				FString Interior = TEXT("밖");
				FString Band;
				UGrimUISubsystem::ForEach([&Band, &Interior](UGrimUISubsystem& UI)
				{
					if (const UGrimMinimapWidget* Minimap = UI.GetMinimap())
					{
						Band = Minimap->GetLastZoneText().ToString();
						Interior = Minimap->IsInDungeonView() ? TEXT("던전") : Interior;
					}
				});
				if (Hit.IsValid())
				{
					const FGrimMapInteriorDef& Def = Data.Interiors[Hit.Interior];
					Interior = FString::Printf(TEXT("%s %s(바닥 위 %.1f m)"), *Def.Label.ToString(), *Def.Floors[Hit.Floor].Label.ToString(), (Location.Z - 90.f - Def.GroundZ) / 100.f);
				}
				// 미니맵은 그려질 때만 살핀다(NativeTick) — 헤드리스(-nullrhi)에선 띠가 비므로 같은 판정(FindDungeonAt)을 따로 적는다(QA-DGN-070)
				const UGrimDungeonSubsystem* Dungeons = World->GetSubsystem<UGrimDungeonSubsystem>();
				const FGrimDungeonRow* DungeonHere = Dungeons ? Dungeons->FindDungeonAt(Location) : nullptr;
				const FString DungeonName = DungeonHere ? DungeonHere->DisplayName.ToString() : FString();
				UE_LOG(LogGrimMap, Display, TEXT("[%s] 지도 %s · 자리 U %.1f V %.1f · Z %.0f cm · %s · 가 본 곳 %d/%d · 핀 %d(모두 %d) · 아이콘 일행 %d NPC %d 적 %d 선공 %d 비선공 %d 내 생물 %d 목표 %d · 띠 「%s」 · 던전 판정 「%s」"),
					World->GetNetMode() == NM_Client ? TEXT("Client") : TEXT("Server"), *MapSystem->GetShortMapName(), Map.X, Map.Y, Location.Z, *Interior,
					MapComponent ? MapComponent->GetRevealed().Num() : -1, Data.Markers.Num(), MapComponent ? MapComponent->GetPins().Num() : -1, AllPins,
					Counts[(int32)EGrimMapIconKind::Party], Counts[(int32)EGrimMapIconKind::Npc], Counts[(int32)EGrimMapIconKind::Enemy],
					Counts[(int32)EGrimMapIconKind::CreatureHostile], Counts[(int32)EGrimMapIconKind::CreatureCalm], Counts[(int32)EGrimMapIconKind::Companion], Counts[(int32)EGrimMapIconKind::Quest], *Band, *DungeonName);
				return;
			}
			if (Sub.Equals(TEXT("Spawn"), ESearchCase::IgnoreCase))
			{
				// 로컬 화면 시험용 표식(사냥꾼이 아직 없어 적 아이콘을 볼 때) — 복제하지 않는다
				APlayerController* PC = FindLocalController(World);
				const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
				EGrimMapIconKind Kind = EGrimMapIconKind::Enemy;
				if (!Pawn || Args.Num() < 3 || !ParseKind(Args[1], Kind))
				{
					UE_LOG(LogGrimMap, Display, TEXT("Grim.Map Spawn <Enemy|Npc|CreatureHostile|…> <앞 m> [오른쪽 m] [이름]"));
					return;
				}
				const FRotator Facing(0.f, Pawn->GetActorRotation().Yaw, 0.f);
				const float Forward = FCString::Atof(*Args[2]) * 100.f;
				const float Right = Args.Num() > 3 ? FCString::Atof(*Args[3]) * 100.f : 0.f;
				const FVector Location = Pawn->GetActorLocation() + Facing.RotateVector(FVector(Forward, Right, 0.f));
				FActorSpawnParameters Params;
				Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
				AActor* Actor = World->SpawnActor<AActor>(AActor::StaticClass(), FTransform(Facing, Location), Params);
				if (!Actor)
				{
					return;
				}
				USceneComponent* Root = NewObject<USceneComponent>(Actor, TEXT("Root"));
				Actor->SetRootComponent(Root);
				Root->RegisterComponent();
				Actor->SetActorLocation(Location);
				UGrimMapMarkerComponent* Marker = NewObject<UGrimMapMarkerComponent>(Actor, TEXT("MapMarker"));
				Marker->Kind = Kind;
				Marker->Label = FText::FromString(Args.Num() > 4 ? Args[4] : FString());
				Marker->RegisterComponent();
				Actor->AddInstanceComponent(Marker);
				UE_LOG(LogGrimMap, Display, TEXT("시험 표식 %s 을 %s 에"), *StaticEnum<EGrimMapIconKind>()->GetNameStringByValue((int64)Kind), *Location.ToCompactString());
				return;
			}
			if (Sub.Equals(TEXT("Pin"), ESearchCase::IgnoreCase))
			{
				// 내(로컬 플레이어) 핀 — 서버면 바로, 클라이언트면 RPC(큰 지도 클릭과 같은 길)
				APlayerController* PC = FindLocalController(World);
				UGrimMapComponent* Map = UGrimMapComponent::FindForActor(PC);
				if (Map && Args.Num() >= 3)
				{
					Map->RequestTogglePin(FVector2D(FCString::Atof(*Args[1]), FCString::Atof(*Args[2])), 1.f);
					UE_LOG(LogGrimMap, Display, TEXT("[%s] 핀 찍기 · 지우기 요청 %s %s"), World->GetNetMode() == NM_Client ? TEXT("Client") : TEXT("Server"), *Args[1], *Args[2]);
				}
				return;
			}
			ForEachServerMap(World, [&](UGrimMapComponent& Map, APlayerState& PlayerState)
			{
				if (Sub.Equals(TEXT("RevealAll"), ESearchCase::IgnoreCase))
				{
					TArray<FName> All;
					for (const FGrimMapMarkerDef& Marker : Data.Markers)
					{
						All.Add(Marker.Id);
					}
					UE_LOG(LogGrimMap, Display, TEXT("[Server] %s: 표식 %d 를 밝힘"), *PlayerState.GetPlayerName(), Map.ServerRevealMarkers(All));
				}
				else if (Sub.Equals(TEXT("Reveal"), ESearchCase::IgnoreCase))
				{
					const float Radius = Args.Num() > 1 ? FCString::Atof(*Args[1]) : UGrimMapSettings::Get()->RevealRadiusMeters;
					UE_LOG(LogGrimMap, Display, TEXT("[Server] %s: %.0f m 안 표식 %d 를 밝힘"), *PlayerState.GetPlayerName(), Radius, Map.ServerReveal(Data, Radius));
				}
				else if (Sub.Equals(TEXT("Reset"), ESearchCase::IgnoreCase))
				{
					Map.ServerResetMap();
					UE_LOG(LogGrimMap, Display, TEXT("[Server] %s: 가 본 곳 · 핀을 잊음"), *PlayerState.GetPlayerName());
				}
			});
		});
	}
}

static FAutoConsoleCommand GGrimMapCommand(
	TEXT("Grim.Map"),
	TEXT("지도 · 미니맵 개발 명령. Where | Reveal [m] | RevealAll | Reset | Pin <U> <V> | Reload | Show 0/1 | Creatures 0/1 | Zoom <단계> | North 0/1 | Floor <실내> <층> | Span <m> | Spawn <Kind> <앞 m> [오른쪽 m] [이름]"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimMapDebugLocal::Run));

#endif
