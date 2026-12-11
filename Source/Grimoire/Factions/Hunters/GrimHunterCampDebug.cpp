// 사냥꾼 야영지 콘솔(개발 빌드, M6 갈래 Q) — docs/systems/hunters 「야영지」, 2인 확인 Scripts/Factions/net_check_hunters.ps1 이 쓴다.
//   Grim.Hunters.Camp.Dump                     — [CampDump] 야영지마다 폄 · 잡힘 · 산 사냥꾼 · 가장 가까운 사람
//   Grim.Hunters.Camp.Go <이름> [남쪽 m=0] [all] — 서버: 첫 플레이어(all 이면 모두)를 그 야영지 가운데(에서 남쪽으로)로 옮긴다
//   Grim.Hunters.Camp.Update                   — 서버: 지금 한 번 살핀다(펴기 · 접기 · 다시 나옴)
//   Grim.Hunters.Camp.Unfold <이름> / Fold <이름> — 서버: 지금 펴거나 접는다(잡힘 기록은 지움 / 그대로)
//   Grim.Hunters.Camp.Kill <이름> [플레이어 번호=0] — 서버: 그 야영지 사냥꾼 모두에게 큰 피해(그 플레이어가 친 것으로) — 대장이 부른 부하는 한 번 더
//   Grim.Hunters.Camp.Reset [이름]              — 서버: 다 잡힘 기록을 지운다(없으면 모두)
//   Grim.Hunters.Camp.Dressing [show]          — 각 화면: 꾸밈을 지금 살핀다(show = 거리와 상관없이 모두 띄움) 뒤 덤프
//   Grim.Hunters.Camp.Walk <이름> [m/s=5] [반경 m=200] [플레이어 번호=0]
//                                              — 서버: 야영지를 펼쳐 붙잡고, 레이아웃의 길(Scripts/Terrain/openbeta_layout.json Paths) 가운데 반경 안 구간을
//                                                그 플레이어가 걸어서 지나가게 옮긴다. 끝에 [CampWalk] 길마다 걸은 거리 · 가장 가까운 사냥꾼 · 들킨 사냥꾼 수(QA-HUN-016)
#include "Factions/Hunters/GrimHunter.h"
#include "Factions/Hunters/GrimHunterCampSubsystem.h"
#include "Factions/Hunters/GrimHunterSettings.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerState.h"
#include "HAL/IConsoleManager.h"
#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "TimerManager.h"

#if !UE_BUILD_SHIPPING

namespace GrimHunterCampDebugLocal
{
	template <typename FunctionType>
	void ForGameWorlds(bool bServerOnly, FunctionType Function)
	{
		if (!GEngine)
		{
			return;
		}
		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			UWorld* World = Context.World();
			if (World && World->IsGameWorld() && (!bServerOnly || World->GetNetMode() != NM_Client))
			{
				if (UGrimHunterCampSubsystem* Camps = UGrimHunterCampSubsystem::Get(World))
				{
					Function(World, *Camps);
				}
			}
		}
	}

	APawn* FindPlayerPawn(UWorld* World, int32 Index)
	{
		const AGameStateBase* GameState = World->GetGameState();
		if (!GameState || !GameState->PlayerArray.IsValidIndex(Index) || !GameState->PlayerArray[Index])
		{
			return nullptr;
		}
		return GameState->PlayerArray[Index]->GetPawn();
	}

	FName ArgName(const TArray<FString>& Args, int32 Index)
	{
		return Args.IsValidIndex(Index) ? FName(*Args[Index]) : NAME_None;
	}

	void Dump()
	{
		ForGameWorlds(false, [](UWorld* World, UGrimHunterCampSubsystem& Camps)
		{
			const TCHAR* Mode = World->GetNetMode() == NM_Client ? TEXT("Client") : TEXT("Server");
			for (const FString& Line : Camps.Describe())
			{
				UE_LOG(LogGrimHunters, Display, TEXT("%s %s"), Mode, *Line);
			}
		});
	}

	void Go(const TArray<FString>& Args)
	{
		const FName CampId = ArgName(Args, 0);
		const float South = (Args.Num() > 1 ? FCString::Atof(*Args[1]) : 0.f) * 100.f;
		const bool bAll = Args.Contains(TEXT("all"));
		ForGameWorlds(true, [&](UWorld* World, UGrimHunterCampSubsystem& Camps)
		{
			const FGrimHunterCampRuntime* Camp = Camps.FindCamp(CampId);
			const AGameStateBase* GameState = World->GetGameState();
			if (!Camp || !GameState)
			{
				UE_LOG(LogGrimHunters, Warning, TEXT("Grim.Hunters.Camp.Go: 야영지 %s 가 없다"), *CampId.ToString());
				return;
			}
			int32 Moved = 0;
			for (int32 Index = 0; Index < GameState->PlayerArray.Num() && (bAll || Index == 0); ++Index)
			{
				APawn* Player = FindPlayerPawn(World, Index);
				if (!Player)
				{
					continue;
				}
				// 남쪽 = -X, 여럿이면 동쪽으로 3 m 씩. 땅을 아직 몰라도 높이 떨어뜨린다(월드 파티션이 땅을 읽으면 선다)
				const FVector Target = Camp->Ground + FVector(-South, Index * 300.f, Camp->bGrounded ? 200.f : 3000.f);
				Player->TeleportTo(Target, FRotator::ZeroRotator);
				++Moved;
				UE_LOG(LogGrimHunters, Display, TEXT("Grim.Hunters.Camp.Go %s → %s(플레이어 %d)"), *CampId.ToString(), *Target.ToCompactString(), Index);
			}
		});
	}

	void Update()
	{
		ForGameWorlds(true, [](UWorld*, UGrimHunterCampSubsystem& Camps) { Camps.UpdateNow(); });
		Dump();
	}

	void Unfold(const TArray<FString>& Args)
	{
		const FName CampId = ArgName(Args, 0);
		ForGameWorlds(true, [&](UWorld*, UGrimHunterCampSubsystem& Camps)
		{
			UE_LOG(LogGrimHunters, Display, TEXT("Grim.Hunters.Camp.Unfold %s → %d"), *CampId.ToString(), Camps.ForceUnfold(CampId) ? 1 : 0);
		});
	}

	void Fold(const TArray<FString>& Args)
	{
		const FName CampId = ArgName(Args, 0);
		ForGameWorlds(true, [&](UWorld*, UGrimHunterCampSubsystem& Camps)
		{
			UE_LOG(LogGrimHunters, Display, TEXT("Grim.Hunters.Camp.Fold %s → %d"), *CampId.ToString(), Camps.ForceFold(CampId) ? 1 : 0);
		});
	}

	void Kill(const TArray<FString>& Args)
	{
		const FName CampId = ArgName(Args, 0);
		const int32 PlayerIndex = Args.Num() > 1 ? FCString::Atoi(*Args[1]) : 0;
		ForGameWorlds(true, [&](UWorld* World, UGrimHunterCampSubsystem& Camps)
		{
			const FGrimHunterCampRuntime* Camp = Camps.FindCamp(CampId);
			if (!Camp)
			{
				UE_LOG(LogGrimHunters, Warning, TEXT("Grim.Hunters.Camp.Kill: 야영지 %s 가 없다"), *CampId.ToString());
				return;
			}
			const FName Tag = Camp->GetTag();
			APawn* Player = FindPlayerPawn(World, PlayerIndex);
			TArray<AGrimHunter*> Targets;
			for (TActorIterator<AGrimHunter> It(World); It; ++It)
			{
				if (!It->IsDown() && It->ActorHasTag(Tag))
				{
					Targets.Add(*It);
				}
			}
			for (AGrimHunter* Hunter : Targets)
			{
				Hunter->ApplyDebugDamage(100000.f, Player);
			}
			UE_LOG(LogGrimHunters, Display, TEXT("Grim.Hunters.Camp.Kill %s — %d 명(플레이어 %d)"), *CampId.ToString(), Targets.Num(), PlayerIndex);
		});
	}

	void Reset(const TArray<FString>& Args)
	{
		const FName CampId = ArgName(Args, 0);
		ForGameWorlds(true, [&](UWorld*, UGrimHunterCampSubsystem& Camps) { Camps.ResetCleared(CampId); });
		UE_LOG(LogGrimHunters, Display, TEXT("Grim.Hunters.Camp.Reset %s"), CampId.IsNone() ? TEXT("All") : *CampId.ToString());
	}

	void Dressing(const TArray<FString>& Args)
	{
		const bool bShow = Args.Contains(TEXT("show"));
		ForGameWorlds(false, [&](UWorld*, UGrimHunterCampSubsystem& Camps) { Camps.UpdateDressing(bShow); });
		Dump();
	}

	// ── 길 걷기(QA-HUN-016) ──

	struct FWalkLeg
	{
		FString Road;
		TArray<FVector2D> Points; // 2 m 간격, 반경 안 이어진 구간
	};

	struct FWalkRun
	{
		TWeakObjectPtr<UWorld> World;
		FName CampId;
		int32 PlayerIndex = 0;
		float Speed = 500.f;
		TArray<FWalkLeg> Legs;
		int32 Leg = 0;
		float Along = 0.f; // 이 구간에서 걸은 cm
		float Walked = 0.f;
		float NearestHunter = TNumericLimits<float>::Max();
		float LegNearest = TNumericLimits<float>::Max();
		float LegWalked = 0.f;
		TSet<TWeakObjectPtr<AGrimHunter>> Noticed;
		int32 LegNoticed = 0;
		FTimerHandle Timer;
	};
	static TUniquePtr<FWalkRun> GWalk;

	bool LoadRoads(TArray<TPair<FString, TArray<FVector2D>>>& OutRoads)
	{
		FString Text;
		if (!FFileHelper::LoadFileToString(Text, *FPaths::Combine(FPaths::ProjectDir(), TEXT("Scripts/Terrain/openbeta_layout.json"))))
		{
			return false;
		}
		TSharedPtr<FJsonObject> Layout;
		const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Text);
		const TArray<TSharedPtr<FJsonValue>>* Paths = nullptr;
		if (!FJsonSerializer::Deserialize(Reader, Layout) || !Layout.IsValid() || !Layout->TryGetArrayField(TEXT("Paths"), Paths))
		{
			return false;
		}
		for (const TSharedPtr<FJsonValue>& Value : *Paths)
		{
			const TSharedPtr<FJsonObject> Road = Value->AsObject();
			const TArray<TSharedPtr<FJsonValue>>* Points = nullptr;
			if (!Road.IsValid() || !Road->TryGetArrayField(TEXT("Points"), Points))
			{
				continue;
			}
			TPair<FString, TArray<FVector2D>>& Entry = OutRoads.AddDefaulted_GetRef();
			Road->TryGetStringField(TEXT("Name"), Entry.Key);
			for (const TSharedPtr<FJsonValue>& PointValue : *Points)
			{
				const TSharedPtr<FJsonObject> Point = PointValue->AsObject();
				// 지도 m(X = u 동, Y = v 북) → 월드 cm: X = (v − 380)·100, Y = (u − 1000)·100
				Entry.Value.Add(FVector2D((Point->GetNumberField(TEXT("Y")) - 380.0) * 100.0, (Point->GetNumberField(TEXT("X")) - 1000.0) * 100.0));
			}
		}
		return OutRoads.Num() > 0;
	}

	bool GroundAt(UWorld* World, const FVector2D& At, float NearZ, FVector& Out)
	{
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimCampWalk), false);
		if (GWalk.IsValid())
		{
			if (APawn* Player = FindPlayerPawn(World, GWalk->PlayerIndex))
			{
				Params.AddIgnoredActor(Player);
			}
		}
		if (World->LineTraceSingleByObjectType(Hit, FVector(At, NearZ + 20000.f), FVector(At, NearZ - 30000.f), FCollisionObjectQueryParams(ECC_WorldStatic), Params))
		{
			Out = Hit.ImpactPoint;
			return true;
		}
		return false;
	}

	void FinishLeg(FWalkRun& Run)
	{
		if (Run.Legs.IsValidIndex(Run.Leg))
		{
			UE_LOG(LogGrimHunters, Display, TEXT("[CampWalk] %s 길 %s 걸음 %.0fm 가장가까운사냥꾼 %.1fm 들킴 %d"), *Run.CampId.ToString(), *Run.Legs[Run.Leg].Road,
				Run.LegWalked / 100.f, Run.LegNearest >= TNumericLimits<float>::Max() ? -1.f : Run.LegNearest / 100.f, Run.LegNoticed);
		}
		Run.LegNearest = TNumericLimits<float>::Max();
		Run.LegWalked = 0.f;
		Run.LegNoticed = 0;
		Run.Along = 0.f;
		++Run.Leg;
	}

	void EndWalk(const TCHAR* Why)
	{
		if (!GWalk.IsValid())
		{
			return;
		}
		FWalkRun& Run = *GWalk;
		if (UWorld* World = Run.World.Get())
		{
			World->GetTimerManager().ClearTimer(Run.Timer);
			if (UGrimHunterCampSubsystem* Camps = UGrimHunterCampSubsystem::Get(World))
			{
				Camps->SetHoldUnfolded(Run.CampId, false);
			}
		}
		UE_LOG(LogGrimHunters, Display, TEXT("[CampWalk] %s done legs=%d walked=%.0fm nearest=%.1fm detected=%d (%s)"), *Run.CampId.ToString(), Run.Legs.Num(), Run.Walked / 100.f,
			Run.NearestHunter >= TNumericLimits<float>::Max() ? -1.f : Run.NearestHunter / 100.f, Run.Noticed.Num(), Why);
		GWalk.Reset();
	}

	void StepWalk()
	{
		if (!GWalk.IsValid())
		{
			return;
		}
		FWalkRun& Run = *GWalk;
		UWorld* World = Run.World.Get();
		APawn* Player = World ? FindPlayerPawn(World, Run.PlayerIndex) : nullptr;
		if (!Player)
		{
			EndWalk(TEXT("플레이어 없음"));
			return;
		}
		const float Step = Run.Speed * 0.1f;
		while (Run.Legs.IsValidIndex(Run.Leg))
		{
			const TArray<FVector2D>& Points = Run.Legs[Run.Leg].Points;
			const int32 Index = FMath::FloorToInt32((Run.Along + Step) / 200.f);
			if (Index < Points.Num())
			{
				Run.Along += Step;
				Run.LegWalked += Step;
				Run.Walked += Step;
				const float T = FMath::Frac((Run.Along) / 200.f);
				const FVector2D At = Index + 1 < Points.Num() ? FMath::Lerp(Points[Index], Points[Index + 1], T) : Points[Index];
				FVector Ground;
				const float HalfHeight = Player->GetSimpleCollisionHalfHeight();
				// 땅이 아직 안 읽힌 곳(월드 파티션)은 지금 높이 그대로 — 다음 걸음에 땅을 찾는다
				const FVector Feet = GroundAt(World, At, Player->GetActorLocation().Z, Ground) ? Ground + FVector(0.f, 0.f, HalfHeight + 5.f) : FVector(At, Player->GetActorLocation().Z);
				const FVector Facing = Index + 1 < Points.Num() ? FVector(Points[Index + 1] - Points[Index], 0.f) : Player->GetActorForwardVector();
				Player->SetActorLocationAndRotation(Feet, FRotator(0.f, Facing.Rotation().Yaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
				break;
			}
			FinishLeg(Run);
			if (Run.Legs.IsValidIndex(Run.Leg))
			{
				// 다음 구간 처음으로(땅은 다음 걸음에)
				const FVector2D Start = Run.Legs[Run.Leg].Points[0];
				FVector Ground;
				if (GroundAt(World, Start, Player->GetActorLocation().Z, Ground))
				{
					Player->SetActorLocation(Ground + FVector(0.f, 0.f, Player->GetSimpleCollisionHalfHeight() + 5.f), false, nullptr, ETeleportType::TeleportPhysics);
				}
				return;
			}
		}
		if (!Run.Legs.IsValidIndex(Run.Leg))
		{
			EndWalk(TEXT("끝"));
			return;
		}
		// 야영지 사냥꾼이 이 사람을 봤나(경계 · 싸움 · 대상)
		const FName Tag = FName(*(UGrimHunterSettings::Get()->CampTagPrefix + Run.CampId.ToString()));
		for (TActorIterator<AGrimHunter> It(World); It; ++It)
		{
			AGrimHunter* Hunter = *It;
			if (Hunter->IsDown() || !Hunter->ActorHasTag(Tag))
			{
				continue;
			}
			const float Gap = FVector::Dist(Hunter->GetActorLocation(), Player->GetActorLocation());
			Run.NearestHunter = FMath::Min(Run.NearestHunter, Gap);
			Run.LegNearest = FMath::Min(Run.LegNearest, Gap);
			const EGrimHunterState State = Hunter->GetState();
			if ((State == EGrimHunterState::Alert || State == EGrimHunterState::Fight || Hunter->GetTarget() == Player) && !Run.Noticed.Contains(Hunter))
			{
				Run.Noticed.Add(Hunter);
				++Run.LegNoticed;
				UE_LOG(LogGrimHunters, Display, TEXT("[CampWalk] %s 들킴 — %s %s 거리 %.1fm 길 %s"), *Run.CampId.ToString(), *Hunter->GetName(), GrimHunterMath::StateName(State), Gap / 100.f,
					*Run.Legs[Run.Leg].Road);
			}
		}
	}

	void Walk(const TArray<FString>& Args)
	{
		const FName CampId = ArgName(Args, 0);
		const float Speed = (Args.Num() > 1 ? FCString::Atof(*Args[1]) : 5.f) * 100.f;
		const float Radius = (Args.Num() > 2 ? FCString::Atof(*Args[2]) : 200.f) * 100.f;
		const int32 PlayerIndex = Args.Num() > 3 ? FCString::Atoi(*Args[3]) : 0;
		EndWalk(TEXT("새 걷기"));
		TArray<TPair<FString, TArray<FVector2D>>> Roads;
		if (!LoadRoads(Roads))
		{
			UE_LOG(LogGrimHunters, Warning, TEXT("Grim.Hunters.Camp.Walk: openbeta_layout.json 의 길을 못 읽음"));
			return;
		}
		ForGameWorlds(true, [&](UWorld* World, UGrimHunterCampSubsystem& Camps)
		{
			const FGrimHunterCampRuntime* Camp = Camps.FindCamp(CampId);
			if (!Camp || GWalk.IsValid())
			{
				if (!Camp)
				{
					UE_LOG(LogGrimHunters, Warning, TEXT("Grim.Hunters.Camp.Walk: 야영지 %s 가 없다"), *CampId.ToString());
				}
				return;
			}
			const FVector2D Center(Camp->Def.Row.Center.X, Camp->Def.Row.Center.Y);
			TUniquePtr<FWalkRun> Run = MakeUnique<FWalkRun>();
			for (const TPair<FString, TArray<FVector2D>>& Road : Roads)
			{
				FWalkLeg* Current = nullptr;
				for (int32 Index = 0; Index + 1 < Road.Value.Num(); ++Index)
				{
					const FVector2D A = Road.Value[Index], B = Road.Value[Index + 1];
					const int32 Steps = FMath::Max(1, FMath::CeilToInt32(FVector2D::Distance(A, B) / 200.f));
					for (int32 S = 0; S < Steps; ++S)
					{
						const FVector2D P = FMath::Lerp(A, B, static_cast<float>(S) / Steps);
						if (FVector2D::Distance(P, Center) <= Radius)
						{
							if (!Current)
							{
								Current = &Run->Legs.AddDefaulted_GetRef();
								Current->Road = Road.Key;
							}
							Current->Points.Add(P);
						}
						else
						{
							Current = nullptr;
						}
					}
				}
			}
			Run->Legs.RemoveAll([](const FWalkLeg& Leg) { return Leg.Points.Num() < 2; });
			if (Run->Legs.Num() == 0)
			{
				UE_LOG(LogGrimHunters, Warning, TEXT("[CampWalk] %s 반경 %.0f m 안에 길이 없다"), *CampId.ToString(), Radius / 100.f);
				return;
			}
			Camps.ForceUnfold(CampId);
			Camps.SetHoldUnfolded(CampId, true);
			Run->World = World;
			Run->CampId = CampId;
			Run->PlayerIndex = PlayerIndex;
			Run->Speed = FMath::Max(Speed, 50.f);
			for (const FWalkLeg& Leg : Run->Legs)
			{
				UE_LOG(LogGrimHunters, Display, TEXT("[CampWalk] %s 구간 %s %.0fm"), *CampId.ToString(), *Leg.Road, (Leg.Points.Num() - 1) * 2.f);
			}
			GWalk = MoveTemp(Run);
			if (APawn* Player = FindPlayerPawn(World, PlayerIndex))
			{
				FVector Ground;
				if (GroundAt(World, GWalk->Legs[0].Points[0], Camp->Ground.Z, Ground))
				{
					Player->SetActorLocation(Ground + FVector(0.f, 0.f, Player->GetSimpleCollisionHalfHeight() + 5.f), false, nullptr, ETeleportType::TeleportPhysics);
				}
			}
			World->GetTimerManager().SetTimer(GWalk->Timer, FTimerDelegate::CreateStatic(&StepWalk), 0.1f, true, 1.0f);
		});
	}


}

static FAutoConsoleCommand GGrimHunterCampDump(TEXT("Grim.Hunters.Camp.Dump"), TEXT("야영지 상태([CampDump])"),
	FConsoleCommandDelegate::CreateStatic(&GrimHunterCampDebugLocal::Dump));
static FAutoConsoleCommand GGrimHunterCampGo(TEXT("Grim.Hunters.Camp.Go"), TEXT("<이름> [남쪽 m=0] [all] — 첫 플레이어(all 이면 모두)를 야영지로"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimHunterCampDebugLocal::Go));
static FAutoConsoleCommand GGrimHunterCampUpdate(TEXT("Grim.Hunters.Camp.Update"), TEXT("야영지를 지금 한 번 살핀다"),
	FConsoleCommandDelegate::CreateStatic(&GrimHunterCampDebugLocal::Update));
static FAutoConsoleCommand GGrimHunterCampUnfold(TEXT("Grim.Hunters.Camp.Unfold"), TEXT("<이름> — 지금 편다"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimHunterCampDebugLocal::Unfold));
static FAutoConsoleCommand GGrimHunterCampFold(TEXT("Grim.Hunters.Camp.Fold"), TEXT("<이름> — 지금 접는다"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimHunterCampDebugLocal::Fold));
static FAutoConsoleCommand GGrimHunterCampKill(TEXT("Grim.Hunters.Camp.Kill"), TEXT("<이름> [플레이어 번호=0] — 야영지 사냥꾼 모두에게 큰 피해"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimHunterCampDebugLocal::Kill));
static FAutoConsoleCommand GGrimHunterCampDressing(TEXT("Grim.Hunters.Camp.Dressing"), TEXT("[show] — 꾸밈을 지금 살핀다(show = 모두 띄움)"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimHunterCampDebugLocal::Dressing));
static FAutoConsoleCommand GGrimHunterCampWalk(TEXT("Grim.Hunters.Camp.Walk"), TEXT("<이름> [m/s=5] [반경 m=200] [플레이어 번호=0] — 펼쳐 둔 채 그 둘레 길을 걸어 들키나 본다"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimHunterCampDebugLocal::Walk));
static FAutoConsoleCommand GGrimHunterCampReset(TEXT("Grim.Hunters.Camp.Reset"), TEXT("[이름] — 다 잡힘 기록을 지운다"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimHunterCampDebugLocal::Reset));

#endif
