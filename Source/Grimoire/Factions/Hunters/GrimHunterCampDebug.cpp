// 사냥꾼 야영지 콘솔(개발 빌드, M6 갈래 Q) — docs/systems/hunters 「야영지」, 2인 확인 Scripts/Factions/net_check_hunters.ps1 이 쓴다.
//   Grim.Hunters.Camp.Dump                     — [CampDump] 야영지마다 폄 · 잡힘 · 산 사냥꾼 · 가장 가까운 사람
//   Grim.Hunters.Camp.Go <이름> [남쪽 m=0] [all] — 서버: 첫 플레이어(all 이면 모두)를 그 야영지 가운데(에서 남쪽으로)로 옮긴다
//   Grim.Hunters.Camp.Update                   — 서버: 지금 한 번 살핀다(펴기 · 접기 · 다시 나옴)
//   Grim.Hunters.Camp.Unfold <이름> / Fold <이름> — 서버: 지금 펴거나 접는다(잡힘 기록은 지움 / 그대로)
//   Grim.Hunters.Camp.Kill <이름> [플레이어 번호=0] — 서버: 그 야영지 사냥꾼 모두에게 큰 피해(그 플레이어가 친 것으로) — 대장이 부른 부하는 한 번 더
//   Grim.Hunters.Camp.Reset [이름]              — 서버: 다 잡힘 기록을 지운다(없으면 모두)
//   Grim.Hunters.Camp.Dressing [show]          — 각 화면: 꾸밈을 지금 살핀다(show = 거리와 상관없이 모두 띄움) 뒤 덤프
//   Grim.Hunters.Camp.View <이름> [피치|auto] [거리 m=0] [U V] — 서버: 첫 플레이어를 야영지에서 가장 가까운 길(레이아웃 Paths) 위에(거리 > 0 이면 야영지 쪽으로 그 m 까지, U V 면 그 지도 자리에) 세우고 야영지 땅을 바라보게(그림)
//   Grim.Hunters.Camp.Probe <U> <V> [반경 m] [간격 m] [야영지 반지름 m] [길 m] [피할 U V m] [최대°] — 서버: 야영지 자리 재기(땅 높이 · 고리 기울기 · 길 · 피할 곳까지 · 길 눈높이에서 보임, 평평한 순 15)
//   Grim.Hunters.Camp.Descent <목표 U> <목표 V> [최대°] [반경 m] [간격 m] [목표 m] — 서버: 길에서 목표까지 그 기울기 아래로 걸어갈 수 있나(가장 짧은 줄 · 갈림 자리)
//   Grim.Hunters.Camp.Try <이름> <U> <V> — 각 화면: 야영지를 이 판에서만 옮겨 본다(접고, 땅 · 꾸밈 · 표지를 새 자리로)
//   Grim.Hunters.Camp.Profile <U0> <V0> <U1> <V1> [간격 m] — 서버: 지도 두 점 사이 땅 높이(길에서 무엇이 가리나)
//   Grim.Hunters.Camp.Walk <이름> [m/s=5] [반경 m=200] [플레이어 번호=0]
//                                              — 서버: 야영지를 펼쳐 붙잡고, 레이아웃의 길(Scripts/Terrain/openbeta_layout.json Paths) 가운데 반경 안 구간을
//                                                그 플레이어가 걸어서 지나가게 옮긴다. 끝에 [CampWalk] 길마다 걸은 거리 · 가장 가까운 사냥꾼 · 들킨 사냥꾼 수(QA-HUN-016)
#include "Factions/Hunters/GrimHunter.h"
#include "Factions/Hunters/GrimHunterCampSubsystem.h"
#include "Factions/Hunters/GrimHunterSettings.h"
#include "Components/CapsuleComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "HAL/IConsoleManager.h"
#include "Landscape.h"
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

	/** 땅(랜드스케이프)만 — 나무 · 바위 · 꾸밈은 건너뛴다(걸어갈 비탈을 잴 때) */
	bool LandAt(UWorld* World, const FVector2D& At, float NearZ, FVector& Out)
	{
		FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimCampLand), false);
		for (int32 Try = 0; Try < 6; ++Try)
		{
			FHitResult Hit;
			if (!World->LineTraceSingleByObjectType(Hit, FVector(At, NearZ + 20000.f), FVector(At, NearZ - 30000.f), FCollisionObjectQueryParams(ECC_WorldStatic), Params))
			{
				return false;
			}
			if (Cast<ALandscapeProxy>(Hit.GetActor()))
			{
				Out = Hit.ImpactPoint;
				return true;
			}
			Params.AddIgnoredActor(Hit.GetActor());
		}
		return false;
	}

	/** 그 자리 랜드스케이프 바닥 법선 Z(1 = 평평, cos(비탈)). 못 찾으면 -1 */
	float LandNormalZAt(UWorld* World, const FVector2D& At, float NearZ)
	{
		FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimCampLandNormal), false);
		for (int32 Try = 0; Try < 6; ++Try)
		{
			FHitResult Hit;
			if (!World->LineTraceSingleByObjectType(Hit, FVector(At, NearZ + 20000.f), FVector(At, NearZ - 30000.f), FCollisionObjectQueryParams(ECC_WorldStatic), Params))
			{
				return -1.f;
			}
			if (Cast<ALandscapeProxy>(Hit.GetActor()))
			{
				return Hit.ImpactNormal.Z;
			}
			Params.AddIgnoredActor(Hit.GetActor());
		}
		return -1.f;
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

	// ── 길에서 보기(그림) ── 레이아웃 길 가운데 야영지에서 가장 가까운 점에 세우고 야영지를 바라보게 한다
	void View(const TArray<FString>& Args)
	{
		const FName CampId = ArgName(Args, 0);
		// 피치: 숫자면 그대로, 없거나 auto 면 야영지 땅(+1.5 m)을 겨눔. 거리: 0 = 길 위, 그 밖 = 길에서 야영지 쪽으로 다가가 야영지 가운데에서 그 m(가까이서 꾸밈 · 비탈 보기)
		const bool bAutoPitch = Args.Num() < 2 || Args[1].Equals(TEXT("auto"), ESearchCase::IgnoreCase);
		const float FixedPitch = bAutoPitch ? 0.f : FCString::Atof(*Args[1]);
		const float CloseDistance = (Args.Num() > 2 ? FCString::Atof(*Args[2]) : 0.f) * 100.f;
		TArray<TPair<FString, TArray<FVector2D>>> Roads;
		if (!LoadRoads(Roads))
		{
			UE_LOG(LogGrimHunters, Warning, TEXT("Grim.Hunters.Camp.View: openbeta_layout.json 의 길을 못 읽음"));
			return;
		}
		ForGameWorlds(true, [&](UWorld* World, UGrimHunterCampSubsystem& Camps)
		{
			const FGrimHunterCampRuntime* Camp = Camps.FindCamp(CampId);
			APawn* Player = FindPlayerPawn(World, 0);
			if (!Camp || !Player)
			{
				UE_LOG(LogGrimHunters, Warning, TEXT("Grim.Hunters.Camp.View: 야영지 %s · 플레이어가 없다"), *CampId.ToString());
				return;
			}
			const FVector2D Center(Camp->Def.Row.Center.X, Camp->Def.Row.Center.Y);
			FVector2D Best = Center;
			FString BestRoad;
			double BestGap = TNumericLimits<double>::Max();
			for (const TPair<FString, TArray<FVector2D>>& Road : Roads)
			{
				for (int32 Index = 0; Index + 1 < Road.Value.Num(); ++Index)
				{
					const FVector2D A = Road.Value[Index], B = Road.Value[Index + 1];
					const FVector2D AB = B - A;
					const double T = AB.SizeSquared() > 0.0 ? FMath::Clamp(FVector2D::DotProduct(Center - A, AB) / AB.SizeSquared(), 0.0, 1.0) : 0.0;
					const FVector2D P = A + AB * T;
					const double Gap = FVector2D::Distance(P, Center);
					if (Gap < BestGap)
					{
						BestGap = Gap;
						Best = P;
						BestRoad = Road.Key;
					}
				}
			}
			// 4 · 5 번째 인자 = 지도 (U, V): 길 대신 그 자리에 선다(들머리 길 · 개울가처럼 레이아웃 길이 아닌 곳에서 보기)
			if (Args.Num() > 4)
			{
				const double U = FCString::Atod(*Args[3]), V = FCString::Atod(*Args[4]);
				Best = FVector2D((V - 380.0) * 100.0, (U - 1000.0) * 100.0);
				BestGap = FVector2D::Distance(Best, Center);
				BestRoad = FString::Printf(TEXT("지도(%.0f,%.0f)"), U, V);
			}
			else if (CloseDistance > 0.f && BestGap > CloseDistance)
			{
				Best = Center + (Best - Center).GetSafeNormal() * CloseDistance;
			}
			FVector Ground;
			const float HalfHeight = Player->GetSimpleCollisionHalfHeight();
			// 땅이 아직 안 읽혔으면 높이 떨어뜨린다(월드 파티션이 땅을 읽으면 선다)
			const FVector Feet = GroundAt(World, Best, Camp->Ground.Z, Ground) ? Ground + FVector(0.f, 0.f, HalfHeight + 5.f) : FVector(Best, Camp->Ground.Z + 3000.f);
			const float Yaw = (Center - Best).GetSafeNormal().IsNearlyZero() ? 0.f : FMath::RadiansToDegrees(FMath::Atan2(Center.Y - Best.Y, Center.X - Best.X));
			Player->SetActorLocationAndRotation(Feet, FRotator(0.f, Yaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
			if (APlayerController* PC = Cast<APlayerController>(Player->GetController()))
			{
				// 눈 높이(발 + 1.7 m 쯤)에서 야영지 땅 + 1.5 m 를 겨눈다 — 야영지가 길보다 높거나(C2) 낮은(C3) 곳
				const float Eye = Feet.Z - HalfHeight + 170.f;
				const float Pitch = bAutoPitch ? static_cast<float>(FMath::RadiansToDegrees(FMath::Atan2(Camp->Ground.Z + 150.0 - Eye, FMath::Max(100.0, FVector2D::Distance(Center, Best))))) : FixedPitch;
				const FRotator Control(Pitch, Yaw, 0.f);
				PC->SetControlRotation(Control);
				PC->ClientSetRotation(Control);
			}
			UE_LOG(LogGrimHunters, Display, TEXT("[CampView] %s 길 %s 에서 %.1fm(선 곳 → 가운데 %.1fm) 자리 %s 바라봄 %.0f · 높이 차 %.1fm"), *CampId.ToString(), *BestRoad, BestGap / 100.0,
				FVector2D::Distance(Center, Best) / 100.0, *Feet.ToCompactString(), Yaw, (Camp->Ground.Z - (Feet.Z - HalfHeight)) / 100.0);
		});
	}


	// 지도 (U, V) ↔ 세상(cm): X = (V − 380) · 100, Y = (U − 1000) · 100
	FVector2D MapToWorld(const FVector2D& Map) { return FVector2D((Map.Y - 380.0) * 100.0, (Map.X - 1000.0) * 100.0); }
	FVector2D WorldToMap(const FVector2D& World) { return FVector2D(World.Y / 100.0 + 1000.0, World.X / 100.0 + 380.0); }

	/** 가장 가까운 길 점과 거리(cm) */
	double NearestRoadPoint(const TArray<TPair<FString, TArray<FVector2D>>>& Roads, const FVector2D& At, FVector2D& OutPoint)
	{
		double Best = TNumericLimits<double>::Max();
		OutPoint = At;
		for (const TPair<FString, TArray<FVector2D>>& Road : Roads)
		{
			for (int32 Index = 0; Index + 1 < Road.Value.Num(); ++Index)
			{
				const FVector2D P = FMath::ClosestPointOnSegment2D(At, Road.Value[Index], Road.Value[Index + 1]);
				const double Gap = FVector2D::Distance(At, P);
				if (Gap < Best)
				{
					Best = Gap;
					OutPoint = P;
				}
			}
		}
		return Best;
	}

	/** 길 위 눈높이(땅 + 1.7 m)에서 그 자리 땅 + Height 까지 막는 것이 없나(땅 · 바위 · 나무 — 사람 · 사냥꾼은 무시) */
	bool SeenFrom(UWorld* World, const FVector& Eye, const FVector& Target)
	{
		FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimCampSeen), true);
		for (TActorIterator<APawn> It(World); It; ++It)
		{
			Params.AddIgnoredActor(*It);
		}
		FHitResult Hit;
		if (!World->LineTraceSingleByChannel(Hit, Eye, Target, ECC_Visibility, Params))
		{
			return true;
		}
		return FVector::Distance(Hit.ImpactPoint, Target) < 150.f;
	}

	// ── 걸어가는 길 찾기 ── 목표 둘레 격자(간격)에서 길(레이아웃 Paths, 4 m 안) 칸부터, 이웃 칸 사이 기울기 ≤ 최대인 걸음만으로
	// 목표 둘레(목표 반경 안)까지 가장 짧게. 땅은 랜드스케이프만(나무 · 바위 건너뜀)
	struct FDescentResult
	{
		bool bReached = false;
		bool bAny = false;
		FVector2D StartMap = FVector2D::ZeroVector;
		FVector2D EndMap = FVector2D::ZeroVector;
		float StartZ = 0.f;
		float EndZ = 0.f;
		double EndGap = 0.0;
		double Walk = 0.0;
		float Steepest = 0.f;
		int32 Starts = 0;
		int32 Missing = 0;
		FString Marks;
		/** 칸 전부(길머리부터): 번호 · 지도 U,V · 월드 X,Y · 높이 · 앞 칸에서 오는 걸음 기울기 · 바닥 법선 Z — 칸 따라 걷기 각본용 */
		TArray<FString> Cells;
	};

	void RunDescent(UWorld* World, const TArray<TPair<FString, TArray<FVector2D>>>& Roads, const FVector2D& Goal, float MaxDeg, float Radius, float Step, float GoalRadius,
		FDescentResult& Out)
	{
		Out = FDescentResult();
		const int32 Half = FMath::CeilToInt32(Radius / Step);
		const int32 Side = Half * 2 + 1;
		auto CellAt = [&](int32 Index) { return Goal + FVector2D(Index / Side - Half, Index % Side - Half) * Step; };
		const float None = TNumericLimits<float>::Lowest();
		TArray<float> Height;
		Height.Init(None, Side * Side);
		for (int32 Index = 0; Index < Side * Side; ++Index)
		{
			FVector Ground;
			if (FVector2D::Distance(CellAt(Index), Goal) > Radius)
			{
				continue;
			}
			if (LandAt(World, CellAt(Index), 10000.f, Ground))
			{
				Height[Index] = Ground.Z;
			}
			else
			{
				++Out.Missing;
			}
		}
		const double MaxRise = FMath::Tan(FMath::DegreesToRadians(MaxDeg));
		TArray<double> Dist;
		Dist.Init(TNumericLimits<double>::Max(), Side * Side);
		TArray<int32> From;
		From.Init(INDEX_NONE, Side * Side);
		TArray<float> StepSlope;
		StepSlope.Init(0.f, Side * Side);
		typedef TPair<double, int32> FOpen;
		TArray<FOpen> Open;
		auto Less = [](const FOpen& A, const FOpen& B) { return A.Key < B.Key; };
		for (int32 Index = 0; Index < Side * Side; ++Index)
		{
			FVector2D RoadPoint;
			if (Height[Index] > None && NearestRoadPoint(Roads, CellAt(Index), RoadPoint) <= 400.0)
			{
				Dist[Index] = 0.0;
				Open.HeapPush(FOpen(0.0, Index), Less);
				++Out.Starts;
			}
		}
		int32 Reached = INDEX_NONE;
		int32 Closest = INDEX_NONE;
		double ClosestGap = TNumericLimits<double>::Max();
		while (Open.Num() > 0)
		{
			FOpen Top;
			Open.HeapPop(Top, Less);
			const int32 Index = Top.Value;
			if (Top.Key > Dist[Index])
			{
				continue;
			}
			const double Gap = FVector2D::Distance(CellAt(Index), Goal);
			if (Gap < ClosestGap)
			{
				ClosestGap = Gap;
				Closest = Index;
			}
			if (Gap <= GoalRadius)
			{
				Reached = Index;
				break;
			}
			for (int32 DX = -1; DX <= 1; ++DX)
			{
				for (int32 DY = -1; DY <= 1; ++DY)
				{
					const int32 NX = Index / Side + DX, NY = Index % Side + DY;
					if ((DX == 0 && DY == 0) || NX < 0 || NY < 0 || NX >= Side || NY >= Side || Height[NX * Side + NY] <= None)
					{
						continue;
					}
					const int32 Next = NX * Side + NY;
					const double Flat = Step * FMath::Sqrt(static_cast<double>(DX * DX + DY * DY));
					const double Rise = FMath::Abs(Height[Next] - Height[Index]);
					if (Rise > Flat * MaxRise)
					{
						continue;
					}
					const double Cost = Dist[Index] + FMath::Sqrt(Flat * Flat + Rise * Rise);
					if (Cost < Dist[Next])
					{
						Dist[Next] = Cost;
						From[Next] = Index;
						StepSlope[Next] = static_cast<float>(FMath::RadiansToDegrees(FMath::Atan2(Rise, Flat)));
						Open.HeapPush(FOpen(Cost, Next), Less);
					}
				}
			}
		}
		const int32 End = Reached != INDEX_NONE ? Reached : Closest;
		if (End == INDEX_NONE)
		{
			return;
		}
		Out.bAny = true;
		Out.bReached = Reached != INDEX_NONE;
		TArray<int32> Chain;
		for (int32 Index = End; Index != INDEX_NONE; Index = From[Index])
		{
			Chain.Insert(Index, 0);
		}
		for (const int32 Index : Chain)
		{
			Out.Steepest = FMath::Max(Out.Steepest, StepSlope[Index]);
		}
		Out.StartMap = WorldToMap(CellAt(Chain[0]));
		Out.StartZ = Height[Chain[0]];
		Out.EndMap = WorldToMap(CellAt(End));
		Out.EndZ = Height[End];
		Out.EndGap = FVector2D::Distance(CellAt(End), Goal);
		Out.Walk = Dist[End];
		double NextMark = 0.0;
		for (const int32 Index : Chain)
		{
			if (Dist[Index] >= NextMark || Index == End)
			{
				const FVector2D Map = WorldToMap(CellAt(Index));
				Out.Marks += FString::Printf(TEXT(" (%.0f,%.0f %.0fm)"), Map.X, Map.Y, Height[Index] / 100.f);
				NextMark = Dist[Index] + 2000.0;
			}
		}
		for (int32 Number = 0; Number < Chain.Num(); ++Number)
		{
			const int32 Index = Chain[Number];
			const FVector2D World2D = CellAt(Index);
			const FVector2D Map = WorldToMap(World2D);
			const float NormalZ = LandNormalZAt(World, World2D, Height[Index]);
			Out.Cells.Add(FString::Printf(TEXT("#%d 지도 (%.1f, %.1f) 월드 %.0f %.0f 높이 %.1fm 걸음 %.1f° 법선Z %.2f(%.0f°) 누적 %.0fm"), Number, Map.X, Map.Y, World2D.X, World2D.Y,
				Height[Index] / 100.f, StepSlope[Index], NormalZ, NormalZ >= 0.f ? FMath::RadiansToDegrees(FMath::Acos(FMath::Min(1.f, NormalZ))) : -1.f, Dist[Index] / 100.0));
		}
	}

	FString DescribeDescent(const FDescentResult& R)
	{
		if (!R.bAny)
		{
			return FString::Printf(TEXT("길 칸 %d · 못 닿음(움직일 칸 없음)"), R.Starts);
		}
		return FString::Printf(TEXT("%s — 길에서 갈라짐 (%.0f, %.0f) %.1fm → 끝 (%.0f, %.0f) %.1fm, 목표까지 %.0fm · 걷는 거리 %.0fm · 가장 가파른 걸음 %.1f°"),
			R.bReached ? TEXT("닿음") : TEXT("못 닿음"), R.StartMap.X, R.StartMap.Y, R.StartZ / 100.f, R.EndMap.X, R.EndMap.Y, R.EndZ / 100.f, R.EndGap / 100.0, R.Walk / 100.0, R.Steepest);
	}

	void Descent(const TArray<FString>& Args)
	{
		if (Args.Num() < 2)
		{
			UE_LOG(LogGrimHunters, Warning, TEXT("Grim.Hunters.Camp.Descent <목표 U> <목표 V> [최대 기울기°=35] [반경 m=180] [간격 m=3] [목표 m=12]"));
			return;
		}
		const FVector2D GoalMap(FCString::Atof(*Args[0]), FCString::Atof(*Args[1]));
		const float MaxDeg = Args.Num() > 2 ? FCString::Atof(*Args[2]) : 35.f;
		const float Radius = (Args.Num() > 3 ? FCString::Atof(*Args[3]) : 180.f) * 100.f;
		const float Step = FMath::Max(1.f, Args.Num() > 4 ? FCString::Atof(*Args[4]) : 3.f) * 100.f;
		const float GoalRadius = (Args.Num() > 5 ? FCString::Atof(*Args[5]) : 12.f) * 100.f;
		TArray<TPair<FString, TArray<FVector2D>>> Roads;
		LoadRoads(Roads);
		ForGameWorlds(true, [&](UWorld* World, UGrimHunterCampSubsystem&)
		{
			FDescentResult R;
			RunDescent(World, Roads, MapToWorld(GoalMap), MaxDeg, Radius, Step, GoalRadius, R);
			UE_LOG(LogGrimHunters, Display, TEXT("[CampDescent] 목표 지도 (%.0f, %.0f) 최대 %.0f° 반경 %.0fm 간격 %.0fm — 길 칸 %d · 땅 못 찾음 %d · %s"), GoalMap.X, GoalMap.Y, MaxDeg,
				Radius / 100.f, Step / 100.f, R.Starts, R.Missing, *DescribeDescent(R));
			if (R.bAny)
			{
				UE_LOG(LogGrimHunters, Display, TEXT("[CampDescent] 자리(20 m 마다, 지도 U,V 높이):%s"), *R.Marks);
				for (const FString& Cell : R.Cells)
				{
					UE_LOG(LogGrimHunters, Display, TEXT("[CampDescentCell] %s"), *Cell);
				}
			}
			// 길 찾기의 최대 기울기와 견줄 캐릭터 걷기 한계(CharacterMovement 의 WalkableFloorAngle)
			for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
			{
				const ACharacter* Character = It->IsValid() ? Cast<ACharacter>((*It)->GetPawn()) : nullptr;
				if (Character && Character->GetCharacterMovement())
				{
					UE_LOG(LogGrimHunters, Display, TEXT("[CampDescent] 걷기 한계 %s: WalkableFloorAngle %.2f° (법선 Z %.3f) · 턱 높이 %.0fcm"), *Character->GetName(),
						Character->GetCharacterMovement()->GetWalkableFloorAngle(), Character->GetCharacterMovement()->GetWalkableFloorZ(), Character->GetCharacterMovement()->MaxStepHeight);
				}
			}
		});
	}

	// 야영지를 이 판에서만 지도 (U, V)로 옮겨 본다(표는 그대로 — 자리 고르기 그림용). 꾸밈 · 표지가 새 자리로
	void Try(const TArray<FString>& Args)
	{
		if (Args.Num() < 3)
		{
			UE_LOG(LogGrimHunters, Warning, TEXT("Grim.Hunters.Camp.Try <이름> <U> <V>"));
			return;
		}
		const FName CampId = ArgName(Args, 0);
		const FVector2D Map(FCString::Atof(*Args[1]), FCString::Atof(*Args[2]));
		ForGameWorlds(false, [&](UWorld* World, UGrimHunterCampSubsystem& Camps)
		{
			const bool bMoved = Camps.TryMoveCamp(CampId, MapToWorld(Map));
			UE_LOG(LogGrimHunters, Display, TEXT("[CampTry] %s → 지도 (%.0f, %.0f) %s"), *CampId.ToString(), Map.X, Map.Y, bMoved ? TEXT("옮김(이 판만)") : TEXT("없음"));
		});
	}

	// ── 자리 재기(야영지 자리를 고를 때) ── 지도 (U, V) 둘레 격자마다 땅 높이 · 야영지 반지름 고리 8 점의 가장 큰 기울기 · 가장 가까운 길,
	// 피할 점(동굴 입구 등)에서의 거리, 가장 가까운 길 위 눈높이에서 그 자리 땅 + 2 m 가 보이나
	void Probe(const TArray<FString>& Args)
	{
		if (Args.Num() < 2)
		{
			UE_LOG(LogGrimHunters, Warning, TEXT("Grim.Hunters.Camp.Probe <U> <V> [반경 m=80] [간격 m=10] [야영지 반지름 m=9] [길 m=44] [피할 U] [피할 V] [피할 m=44] [최대 기울기°=90] [최저 높이 m] [걸어 닿나 볼 곳 수=0]"));
			return;
		}
		const FVector2D CenterMap(FCString::Atof(*Args[0]), FCString::Atof(*Args[1]));
		const float Radius = (Args.Num() > 2 ? FCString::Atof(*Args[2]) : 80.f) * 100.f;
		const float Step = FMath::Max(2.f, Args.Num() > 3 ? FCString::Atof(*Args[3]) : 10.f) * 100.f;
		const float CampRadius = (Args.Num() > 4 ? FCString::Atof(*Args[4]) : 9.f) * 100.f;
		const float NeedRoad = (Args.Num() > 5 ? FCString::Atof(*Args[5]) : 44.f) * 100.f;
		const bool bAvoid = Args.Num() > 7;
		const FVector2D AvoidMap = bAvoid ? FVector2D(FCString::Atof(*Args[6]), FCString::Atof(*Args[7])) : FVector2D::ZeroVector;
		const float NeedAvoid = (Args.Num() > 8 ? FCString::Atof(*Args[8]) : 44.f) * 100.f;
		const float MaxSlope = Args.Num() > 9 ? FCString::Atof(*Args[9]) : 90.f;
		// 이 높이(m) 아래 땅은 버린다 — 절벽 위 마루만 볼 때(계곡 바닥 빼기)
		const float MinHeight = Args.Num() > 10 ? FCString::Atof(*Args[10]) * 100.f : TNumericLimits<float>::Lowest();
		// 위 몇 곳마다 길에서 35° 아래로 걸어 닿나(Descent, 반경 150 m · 3 m 칸 · 목표 8 m)
		const int32 WalkCheck = Args.Num() > 11 ? FCString::Atoi(*Args[11]) : 0;
		TArray<TPair<FString, TArray<FVector2D>>> Roads;
		LoadRoads(Roads);
		ForGameWorlds(true, [&](UWorld* World, UGrimHunterCampSubsystem&)
		{
			struct FSpot { FVector2D Map; double Z; double Slope; double Road; double Avoid; FVector2D RoadPoint; };
			TArray<FSpot> Spots;
			const FVector2D Center = MapToWorld(CenterMap);
			const FVector2D Avoid = MapToWorld(AvoidMap);
			const int32 Count = FMath::CeilToInt32(Radius / Step);
			int32 Missing = 0;
			for (int32 X = -Count; X <= Count; ++X)
			{
				for (int32 Y = -Count; Y <= Count; ++Y)
				{
					const FVector2D At = Center + FVector2D(X, Y) * Step;
					if (FVector2D::Distance(At, Center) > Radius)
					{
						continue;
					}
					FVector Ground;
					if (!LandAt(World, At, 10000.f, Ground))
					{
						++Missing;
						continue;
					}
					if (Ground.Z < MinHeight)
					{
						continue;
					}
					double Slope = 0.0;
					for (int32 Ring = 0; Ring < 8; ++Ring)
					{
						const FVector2D Edge = At + FVector2D(FMath::Cos(Ring * UE_PI / 4.0), FMath::Sin(Ring * UE_PI / 4.0)) * CampRadius;
						FVector EdgeGround;
						if (LandAt(World, Edge, Ground.Z, EdgeGround))
						{
							Slope = FMath::Max(Slope, FMath::RadiansToDegrees(FMath::Atan2(FMath::Abs(EdgeGround.Z - Ground.Z), CampRadius)));
						}
					}
					FSpot Spot{ WorldToMap(At), Ground.Z, Slope, 0.0, bAvoid ? FVector2D::Distance(At, Avoid) : 1e9, At };
					Spot.Road = NearestRoadPoint(Roads, At, Spot.RoadPoint);
					Spots.Add(Spot);
				}
			}
			Spots.Sort([](const FSpot& A, const FSpot& B) { return A.Slope < B.Slope; });
			int32 Fit = 0;
			for (const FSpot& Spot : Spots)
			{
				Fit += (Spot.Road >= NeedRoad && Spot.Avoid >= NeedAvoid && Spot.Slope <= MaxSlope) ? 1 : 0;
			}
			UE_LOG(LogGrimHunters, Display, TEXT("[CampProbe] 가운데 지도 (%.0f, %.0f) 반경 %.0fm 간격 %.0fm 야영지 반지름 %.0fm — 잰 곳 %d · 땅 못 찾음 %d · 조건(길 ≥ %.0fm%s · 기울기 ≤ %.0f°) 맞는 곳 %d"),
				CenterMap.X, CenterMap.Y, Radius / 100.f, Step / 100.f, CampRadius / 100.f, Spots.Num(), Missing, NeedRoad / 100.f,
				bAvoid ? *FString::Printf(TEXT(" · (%.0f, %.0f) ≥ %.0fm"), AvoidMap.X, AvoidMap.Y, NeedAvoid / 100.f) : TEXT(""), MaxSlope, Fit);
			int32 Printed = 0;
			for (const FSpot& Spot : Spots)
			{
				if (Spot.Road < NeedRoad || Spot.Avoid < NeedAvoid || Spot.Slope > MaxSlope || Printed >= 15)
				{
					continue;
				}
				++Printed;
				FVector RoadGround;
				const bool bRoadGround = GroundAt(World, Spot.RoadPoint, Spot.Z, RoadGround);
				const bool bSeen = bRoadGround && SeenFrom(World, RoadGround + FVector(0.f, 0.f, 170.f), FVector(MapToWorld(Spot.Map), Spot.Z + 200.f));
				const FVector2D RoadMap = WorldToMap(Spot.RoadPoint);
				UE_LOG(LogGrimHunters, Display, TEXT("[CampProbe] 지도 (%.0f, %.0f) 높이 %.1fm 기울기 %.1f° 길 %.0fm%s 가운데에서 %.0fm · 길 (%.0f, %.0f) 눈높이에서 %s"), Spot.Map.X, Spot.Map.Y,
					Spot.Z / 100.0, Spot.Slope, Spot.Road / 100.0, bAvoid ? *FString::Printf(TEXT(" 피할 곳 %.0fm"), Spot.Avoid / 100.0) : TEXT(""),
					FVector2D::Distance(Spot.Map, CenterMap), RoadMap.X, RoadMap.Y, !bRoadGround ? TEXT("?(길 땅 없음)") : (bSeen ? TEXT("보임") : TEXT("가림")));
				if (Printed <= WalkCheck)
				{
					FDescentResult Walk;
					RunDescent(World, Roads, MapToWorld(Spot.Map), 35.f, 15000.f, 300.f, 800.f, Walk);
					UE_LOG(LogGrimHunters, Display, TEXT("[CampProbe]   ↳ 길에서 걸어 닿나(35°): %s"), *DescribeDescent(Walk));
				}
			}
		});
	}

	// 지도 두 점 사이 땅 높이(간격마다) — 길에서 야영지까지 무엇이 가리는지
	void Profile(const TArray<FString>& Args)
	{
		if (Args.Num() < 4)
		{
			UE_LOG(LogGrimHunters, Warning, TEXT("Grim.Hunters.Camp.Profile <U0> <V0> <U1> <V1> [간격 m=5]"));
			return;
		}
		const FVector2D A(FCString::Atof(*Args[0]), FCString::Atof(*Args[1]));
		const FVector2D B(FCString::Atof(*Args[2]), FCString::Atof(*Args[3]));
		const float Step = FMath::Max(1.f, Args.Num() > 4 ? FCString::Atof(*Args[4]) : 5.f);
		ForGameWorlds(true, [&](UWorld* World, UGrimHunterCampSubsystem&)
		{
			const int32 Count = FMath::Max(1, FMath::CeilToInt32(FVector2D::Distance(A, B) / Step));
			FString Line;
			for (int32 Index = 0; Index <= Count; ++Index)
			{
				const FVector2D Map = FMath::Lerp(A, B, static_cast<double>(Index) / Count);
				FVector Ground;
				const bool bHit = GroundAt(World, FVector2D((Map.Y - 380.0) * 100.0, (Map.X - 1000.0) * 100.0), 10000.f, Ground);
				Line += bHit ? FString::Printf(TEXT(" %.0f:%.1f"), Index * Step, Ground.Z / 100.0) : FString::Printf(TEXT(" %.0f:?"), Index * Step);
			}
			UE_LOG(LogGrimHunters, Display, TEXT("[CampProfile] (%.0f, %.0f) → (%.0f, %.0f) 거리m:높이m%s"), A.X, A.Y, B.X, B.Y, *Line);
		});
	}

	// ── 떨어짐 지켜보기 ── 봇 RESULT 의 Fell 은 「시작 자리보다 10 m 아래로 내려간 적 있음」만 남겨(GrimPlaytestBot) 어디서 떨어졌는지 모른다.
	// 지금 플레이어 자리를 기준으로 0.25 초마다 자리를 보고, 2 초마다 발자취 한 줄 · 기준 Z - 10 m 아래로 처음 내려간 순간(그 직전 자리 포함)을 찍는다
	struct FFallWatch
	{
		TWeakObjectPtr<UWorld> World;
		FTimerHandle Timer;
		FVector Origin = FVector::ZeroVector;
		FVector Last = FVector::ZeroVector;
		float Elapsed = 0.f;
		float Seconds = 0.f;
		float NextTrail = 0.f;
		float Farthest = 0.f;
		bool bFell = false;
	};
	TUniquePtr<FFallWatch> GFall;

	void StepFall()
	{
		UWorld* World = GFall ? GFall->World.Get() : nullptr;
		APawn* Pawn = World ? FindPlayerPawn(World, 0) : nullptr;
		if (!Pawn)
		{
			return;
		}
		FFallWatch& Watch = *GFall;
		Watch.Elapsed += 0.25f;
		const FVector At = Pawn->GetActorLocation();
		const FVector2D Map = WorldToMap(FVector2D(At));
		const float Away = FVector::Dist2D(At, Watch.Origin) / 100.f;
		Watch.Farthest = FMath::Max(Watch.Farthest, Away);
		if (!Watch.bFell && At.Z < Watch.Origin.Z - 1000.f)
		{
			Watch.bFell = true;
			const FVector2D LastMap = WorldToMap(FVector2D(Watch.Last));
			UE_LOG(LogGrimHunters, Warning, TEXT("[CampFall] %.2f 초 떨어짐 — 자리 %.0f %.0f %.0f(지도 %.1f, %.1f) 기준보다 %.1fm 아래 · 기준에서 %.1fm · 직전 자리 %.0f %.0f %.0f(지도 %.1f, %.1f)"),
				Watch.Elapsed, At.X, At.Y, At.Z, Map.X, Map.Y, (Watch.Origin.Z - At.Z) / 100.f, Away, Watch.Last.X, Watch.Last.Y, Watch.Last.Z, LastMap.X, LastMap.Y);
		}
		if (Watch.Elapsed >= Watch.NextTrail)
		{
			UE_LOG(LogGrimHunters, Display, TEXT("[CampFallTrail] %.1f 초 지도 (%.1f, %.1f) 높이 %.1fm · 기준에서 %.1fm"), Watch.Elapsed, Map.X, Map.Y, At.Z / 100.f, Away);
			Watch.NextTrail += 2.f;
		}
		Watch.Last = At;
		if (Watch.Elapsed >= Watch.Seconds)
		{
			UE_LOG(LogGrimHunters, Display, TEXT("[CampFall] 끝 %.0f 초 — 떨어짐 %d · 가장 먼 %.1fm"), Watch.Seconds, Watch.bFell ? 1 : 0, Watch.Farthest);
			World->GetTimerManager().ClearTimer(Watch.Timer);
			GFall.Reset();
		}
	}

	void WatchFall(const TArray<FString>& Args)
	{
		const float Seconds = Args.Num() > 0 ? FCString::Atof(*Args[0]) : 300.f;
		ForGameWorlds(true, [&](UWorld* World, UGrimHunterCampSubsystem&)
		{
			APawn* Pawn = FindPlayerPawn(World, 0);
			if (!Pawn)
			{
				return;
			}
			if (GFall && GFall->World.IsValid())
			{
				GFall->World->GetTimerManager().ClearTimer(GFall->Timer);
			}
			GFall = MakeUnique<FFallWatch>();
			GFall->World = World;
			GFall->Seconds = Seconds;
			GFall->Origin = GFall->Last = Pawn->GetActorLocation();
			const FVector2D Map = WorldToMap(FVector2D(GFall->Origin));
			UE_LOG(LogGrimHunters, Display, TEXT("[CampFall] 지켜봄 %.0f 초 — 기준 %.0f %.0f %.0f(지도 %.1f, %.1f), 기준 Z - 10 m 아래면 떨어짐(봇 Fell 과 같은 잣대)"), Seconds,
				GFall->Origin.X, GFall->Origin.Y, GFall->Origin.Z, Map.X, Map.Y);
			World->GetTimerManager().SetTimer(GFall->Timer, FTimerDelegate::CreateStatic(&StepFall), 0.25f, true);
		});
	}

	// 야영지 사냥꾼(산 것)을 지도 (U, V) 둘레 2 m 고리로 옮긴다 — 상태는 그대로. 미끄럼 비탈 밑 「돌아가다 갇힘」을 확인 판에서 다시 만들 때(12-12 C3 일곱째 판)
	void Move(const TArray<FString>& Args)
	{
		if (Args.Num() < 3)
		{
			UE_LOG(LogGrimHunters, Warning, TEXT("Grim.Hunters.Camp.Move <이름> <U> <V>"));
			return;
		}
		const FName CampId = ArgName(Args, 0);
		const FVector2D At = MapToWorld(FVector2D(FCString::Atof(*Args[1]), FCString::Atof(*Args[2])));
		ForGameWorlds(true, [&](UWorld* World, UGrimHunterCampSubsystem& Camps)
		{
			const FGrimHunterCampRuntime* Camp = Camps.FindCamp(CampId);
			if (!Camp)
			{
				UE_LOG(LogGrimHunters, Warning, TEXT("Grim.Hunters.Camp.Move: 야영지 %s 가 없다"), *CampId.ToString());
				return;
			}
			const FName Tag = Camp->GetTag();
			TArray<AGrimHunter*> Hunters;
			for (TActorIterator<AGrimHunter> It(World); It; ++It)
			{
				if (!It->IsDown() && It->ActorHasTag(Tag))
				{
					Hunters.Add(*It);
				}
			}
			int32 Moved = 0;
			for (int32 Index = 0; Index < Hunters.Num(); ++Index)
			{
				const FVector2D Spot = At + FVector2D(FRotator(0.f, 360.f * Index / FMath::Max(1, Hunters.Num()), 0.f).Vector()) * 200.f;
				FVector Ground;
				if (!LandAt(World, Spot, Camp->Ground.Z, Ground))
				{
					continue;
				}
				AGrimHunter* Hunter = Hunters[Index];
				const float HalfHeight = Hunter->GetCapsuleComponent() ? Hunter->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 98.f;
				if (Hunter->TeleportTo(Ground + FVector(0.f, 0.f, HalfHeight + 5.f), Hunter->GetActorRotation()))
				{
					++Moved;
					UE_LOG(LogGrimHunters, Display, TEXT("Grim.Hunters.Camp.Move %s → %s(%s · 집에서 %.1f m)"), *Hunter->GetName(), *Hunter->GetActorLocation().ToCompactString(),
						GrimHunterMath::StateName(Hunter->GetState()), FVector::Dist2D(Hunter->GetActorLocation(), FVector(Camp->Def.Row.Center.X, Camp->Def.Row.Center.Y, 0.f)) / 100.f);
				}
			}
			UE_LOG(LogGrimHunters, Display, TEXT("Grim.Hunters.Camp.Move %s — 지도 (%s, %s) 둘레로 %d / %d 명"), *CampId.ToString(), *Args[1], *Args[2], Moved, Hunters.Num());
		});
	}

	// ── 걸어서 닿나(Reach) ── 야영지 가운데에서 격자(간격)로 8 방향 퍼져 나간다. 칸이 걸을 수 있음 = 랜드스케이프 바닥 법선 Z ≥ 걷기 한계(플레이어 CharacterMovement,
	// 없으면 0.710), 이웃 칸으로 가는 높이 차 ≤ 걷기 한계 비탈 또는 턱 높이. 길(레이아웃 Paths 의 그 이름, 4 m 안)의 칸에 닿으면 가장 짧은 줄,
	// 못 닿으면 닿은 칸 가운데 길에 가장 가까운 칸 · 길 쪽에서 걸을 수 있게 이어진 칸과의 가장 좁은 틈(거리 · 높이 차 · 그 사이 바닥 비탈)
	void Reach(const TArray<FString>& Args)
	{
		if (Args.Num() < 1)
		{
			UE_LOG(LogGrimHunters, Warning, TEXT("Grim.Hunters.Camp.Reach <야영지> [반경 m=300] [간격 m=3] [길 이름=Path_Main|any] [시작 U] [시작 V]"));
			return;
		}
		const FName CampId = ArgName(Args, 0);
		const float Radius = (Args.Num() > 1 ? FCString::Atof(*Args[1]) : 300.f) * 100.f;
		const float Step = FMath::Max(1.f, Args.Num() > 2 ? FCString::Atof(*Args[2]) : 3.f) * 100.f;
		const FString RoadName = Args.Num() > 3 ? Args[3] : FString(TEXT("Path_Main"));
		TArray<TPair<FString, TArray<FVector2D>>> AllRoads, Roads;
		LoadRoads(AllRoads);
		for (const TPair<FString, TArray<FVector2D>>& Road : AllRoads)
		{
			if (RoadName.Equals(TEXT("any"), ESearchCase::IgnoreCase) || Road.Key == RoadName)
			{
				Roads.Add(Road);
			}
		}
		if (Roads.Num() == 0)
		{
			UE_LOG(LogGrimHunters, Warning, TEXT("[CampReach] 길 %s 이 레이아웃에 없다"), *RoadName);
			return;
		}
		ForGameWorlds(true, [&](UWorld* World, UGrimHunterCampSubsystem& Camps)
		{
			const FGrimHunterCampRuntime* Camp = Camps.FindCamp(CampId);
			if (!Camp)
			{
				UE_LOG(LogGrimHunters, Warning, TEXT("[CampReach] 야영지 %s 가 없다"), *CampId.ToString());
				return;
			}
			float WalkZ = 0.710f, StepUp = 45.f;
			if (const ACharacter* Character = Cast<ACharacter>(FindPlayerPawn(World, 0)))
			{
				if (const UCharacterMovementComponent* Move = Character->GetCharacterMovement())
				{
					WalkZ = Move->GetWalkableFloorZ();
					StepUp = Move->MaxStepHeight;
				}
			}
			const double MaxTan = FMath::Tan(FMath::Acos(static_cast<double>(WalkZ)));
			FVector2D Center(Camp->Def.Row.Center.X, Camp->Def.Row.Center.Y);
			if (Args.Num() > 5)
			{
				// 야영지 가운데 대신 지도 (U, V)에서 퍼진다 — 비탈 밑에 떨어진 사람이 걸어 나오나(12-12 C3 일곱째 판)
				Center = MapToWorld(FVector2D(FCString::Atof(*Args[4]), FCString::Atof(*Args[5])));
				UE_LOG(LogGrimHunters, Display, TEXT("[CampReach] 시작 자리 지도 (%s, %s) — 야영지 %s 가운데 대신"), *Args[4], *Args[5], *CampId.ToString());
			}
			const float NearZ = Camp->Ground.Z;
			const int32 Half = FMath::CeilToInt32(Radius / Step);
			const int32 Side = Half * 2 + 1;
			const int32 Count = Side * Side;
			auto CellAt = [&](int32 Index) { return Center + FVector2D(Index / Side - Half, Index % Side - Half) * Step; };
			const float None = TNumericLimits<float>::Lowest();
			TArray<float> Height, NormalZ;
			Height.Init(None, Count);
			NormalZ.Init(-1.f, Count);
			int32 Missing = 0, Walkable = 0;
			for (int32 Index = 0; Index < Count; ++Index)
			{
				if (FVector2D::Distance(CellAt(Index), Center) > Radius)
				{
					continue;
				}
				FVector Ground;
				if (LandAt(World, CellAt(Index), NearZ, Ground))
				{
					Height[Index] = Ground.Z;
					NormalZ[Index] = LandNormalZAt(World, CellAt(Index), Ground.Z);
					Walkable += NormalZ[Index] >= WalkZ ? 1 : 0;
				}
				else
				{
					++Missing;
				}
			}
			auto IsWalkable = [&](int32 Index) { return Height[Index] > None && NormalZ[Index] >= WalkZ; };
			auto Angle = [](float Z) { return Z >= 0.f ? FMath::RadiansToDegrees(FMath::Acos(FMath::Min(1.f, Z))) : -1.f; };
			// 이웃 걸음 — 걸을 수 있는 두 칸 사이 높이 차가 비탈 한계 · 턱 높이 안
			auto Flood = [&](const TArray<int32>& Seeds, TArray<double>& Dist, TArray<int32>& From, TFunctionRef<bool(int32)> Stop) -> int32
			{
				Dist.Init(TNumericLimits<double>::Max(), Count);
				From.Init(INDEX_NONE, Count);
				typedef TPair<double, int32> FOpen;
				TArray<FOpen> Open;
				auto Less = [](const FOpen& A, const FOpen& B) { return A.Key < B.Key; };
				for (const int32 Seed : Seeds)
				{
					Dist[Seed] = 0.0;
					Open.HeapPush(FOpen(0.0, Seed), Less);
				}
				while (Open.Num() > 0)
				{
					FOpen Top;
					Open.HeapPop(Top, Less);
					const int32 Index = Top.Value;
					if (Top.Key > Dist[Index])
					{
						continue;
					}
					if (Stop(Index))
					{
						return Index;
					}
					for (int32 DX = -1; DX <= 1; ++DX)
					{
						for (int32 DY = -1; DY <= 1; ++DY)
						{
							const int32 NX = Index / Side + DX, NY = Index % Side + DY;
							if ((DX == 0 && DY == 0) || NX < 0 || NY < 0 || NX >= Side || NY >= Side || !IsWalkable(NX * Side + NY))
							{
								continue;
							}
							const int32 Next = NX * Side + NY;
							const double Flat = Step * FMath::Sqrt(static_cast<double>(DX * DX + DY * DY));
							const double Rise = FMath::Abs(Height[Next] - Height[Index]);
							if (Rise > FMath::Max(Flat * MaxTan, static_cast<double>(StepUp)))
							{
								continue;
							}
							const double Cost = Dist[Index] + FMath::Sqrt(Flat * Flat + Rise * Rise);
							if (Cost < Dist[Next])
							{
								Dist[Next] = Cost;
								From[Next] = Index;
								Open.HeapPush(FOpen(Cost, Next), Less);
							}
						}
					}
				}
				return INDEX_NONE;
			};
			TArray<bool> OnRoad;
			OnRoad.Init(false, Count);
			TArray<int32> RoadSeeds;
			for (int32 Index = 0; Index < Count; ++Index)
			{
				FVector2D RoadPoint;
				if (IsWalkable(Index) && NearestRoadPoint(Roads, CellAt(Index), RoadPoint) <= 400.0)
				{
					OnRoad[Index] = true;
					RoadSeeds.Add(Index);
				}
			}
			// 시작 칸: 가운데에서 가장 가까운 걸을 수 있는 칸(9 m 안)
			int32 Start = INDEX_NONE;
			double StartGap = 900.0;
			for (int32 Index = 0; Index < Count; ++Index)
			{
				const double Gap = FVector2D::Distance(CellAt(Index), Center);
				if (IsWalkable(Index) && Gap <= StartGap)
				{
					StartGap = Gap;
					Start = Index;
				}
			}
			UE_LOG(LogGrimHunters, Display, TEXT("[CampReach] %s 가운데 지도 (%.1f, %.1f) · 반경 %.0fm 간격 %.0fm · 길 %s — 칸 %d 중 걸을 수 있음 %d · 땅 못 찾음 %d · 길 칸 %d · 걷기 한계 법선 Z %.3f(%.2f°) · 턱 %.0fcm"),
				*CampId.ToString(), WorldToMap(Center).X, WorldToMap(Center).Y, Radius / 100.f, Step / 100.f, *RoadName, Count, Walkable, Missing, RoadSeeds.Num(), WalkZ, Angle(WalkZ), StepUp);
			if (Start == INDEX_NONE)
			{
				UE_LOG(LogGrimHunters, Warning, TEXT("[CampReach] %s 가운데 9 m 안에 걸을 수 있는 칸이 없다"), *CampId.ToString());
				return;
			}
			TArray<double> Dist;
			TArray<int32> From;
			const int32 Hit = Flood({ Start }, Dist, From, [&](int32 Index) { return OnRoad[Index]; });
			int32 Reached = 0;
			for (int32 Index = 0; Index < Count; ++Index)
			{
				Reached += Dist[Index] < TNumericLimits<double>::Max() ? 1 : 0;
			}
			if (Hit != INDEX_NONE)
			{
				// 길 → 야영지 순(걷는 차례)
				TArray<int32> Chain;
				for (int32 Index = Hit; Index != INDEX_NONE; Index = From[Index])
				{
					Chain.Add(Index);
				}
				float WorstNormal = 1.f, WorstStep = 0.f;
				for (int32 Number = 0; Number < Chain.Num(); ++Number)
				{
					WorstNormal = FMath::Min(WorstNormal, NormalZ[Chain[Number]]);
					if (Number + 1 < Chain.Num())
					{
						const double Flat = FVector2D::Distance(CellAt(Chain[Number]), CellAt(Chain[Number + 1]));
						WorstStep = FMath::Max(WorstStep, static_cast<float>(FMath::RadiansToDegrees(FMath::Atan2(FMath::Abs(Height[Chain[Number]] - Height[Chain[Number + 1]]), Flat))));
					}
				}
				const FVector2D HitMap = WorldToMap(CellAt(Hit));
				UE_LOG(LogGrimHunters, Display, TEXT("[CampReach] %s 닿음 — 길 칸 지도 (%.1f, %.1f) 높이 %.1fm → 가운데, 걷는 거리 %.0fm · 칸 %d · 가장 가파른 바닥 %.1f° · 가장 가파른 걸음 %.1f° (퍼진 칸 %d)"),
					*CampId.ToString(), HitMap.X, HitMap.Y, Height[Hit] / 100.f, Dist[Hit] / 100.0, Chain.Num(), Angle(WorstNormal), WorstStep, Reached);
				for (int32 Number = 0; Number < Chain.Num(); ++Number)
				{
					const int32 Index = Chain[Number];
					const FVector2D Map = WorldToMap(CellAt(Index));
					UE_LOG(LogGrimHunters, Display, TEXT("[CampReachCell] %s #%d 지도 (%.1f, %.1f) 월드 %.0f %.0f 높이 %.1fm 바닥 %.1f° 남은 %.0fm"), *CampId.ToString(), Number, Map.X, Map.Y,
						CellAt(Index).X, CellAt(Index).Y, Height[Index] / 100.f, Angle(NormalZ[Index]), Dist[Index] / 100.0);
				}
				return;
			}
			// 못 닿음 — 야영지 쪽(A)에서 길에 가장 가까운 칸
			int32 Nearest = INDEX_NONE;
			double NearestGap = TNumericLimits<double>::Max();
			FVector2D NearestRoad = FVector2D::ZeroVector;
			for (int32 Index = 0; Index < Count; ++Index)
			{
				FVector2D RoadPoint = FVector2D::ZeroVector;
				const double Gap = Dist[Index] < TNumericLimits<double>::Max() ? NearestRoadPoint(Roads, CellAt(Index), RoadPoint) : TNumericLimits<double>::Max();
				if (Gap < NearestGap)
				{
					NearestGap = Gap;
					Nearest = Index;
					NearestRoad = RoadPoint;
				}
			}
			// 길 쪽(B): 길 칸에서 걸어서 이어지는 칸 — 두 무리 사이 가장 좁은 틈
			TArray<double> DistB;
			TArray<int32> FromB;
			Flood(RoadSeeds, DistB, FromB, [](int32) { return false; });
			int32 GapA = INDEX_NONE, GapB = INDEX_NONE, RoadSide = 0;
			double Narrowest = TNumericLimits<double>::Max();
			TArray<int32> BCells;
			for (int32 Index = 0; Index < Count; ++Index)
			{
				if (DistB[Index] < TNumericLimits<double>::Max())
				{
					BCells.Add(Index);
				}
			}
			RoadSide = BCells.Num();
			for (int32 A = 0; A < Count; ++A)
			{
				if (Dist[A] >= TNumericLimits<double>::Max())
				{
					continue;
				}
				// A 의 둘레(틈 후보가 될 만큼 — 지금 가장 좁은 틈 안)만 본다
				const int32 Window = FMath::Min(Half * 2, FMath::CeilToInt32(FMath::Min(Narrowest, static_cast<double>(Radius)) / Step));
				const int32 AX = A / Side, AY = A % Side;
				for (int32 BX = FMath::Max(0, AX - Window); BX <= FMath::Min(Side - 1, AX + Window); ++BX)
				{
					for (int32 BY = FMath::Max(0, AY - Window); BY <= FMath::Min(Side - 1, AY + Window); ++BY)
					{
						const int32 B = BX * Side + BY;
						if (DistB[B] < TNumericLimits<double>::Max())
						{
							const double Gap = FVector2D::Distance(CellAt(A), CellAt(B));
							if (Gap < Narrowest)
							{
								Narrowest = Gap;
								GapA = A;
								GapB = B;
							}
						}
					}
				}
			}
			const FVector2D NearMap = Nearest != INDEX_NONE ? WorldToMap(CellAt(Nearest)) : FVector2D::ZeroVector;
			const FVector2D NearRoadMap = WorldToMap(NearestRoad);
			UE_LOG(LogGrimHunters, Display, TEXT("[CampReach] %s 못 닿음 — 퍼진 칸 %d · 길 쪽에서 이어진 칸 %d. 길에 가장 가까운 칸 지도 (%.1f, %.1f) 높이 %.1fm → 길 (%.1f, %.1f) %.1fm"),
				*CampId.ToString(), Reached, RoadSide, NearMap.X, NearMap.Y, Nearest != INDEX_NONE ? Height[Nearest] / 100.f : 0.f, NearRoadMap.X, NearRoadMap.Y, NearestGap / 100.0);
			if (GapA != INDEX_NONE)
			{
				// 틈 사이를 1 m 마다 — 가장 가파른 바닥 · 높이 줄
				const FVector2D PA = CellAt(GapA), PB = CellAt(GapB);
				const int32 Samples = FMath::Max(1, FMath::CeilToInt32(Narrowest / 100.0));
				float Worst = 1.f;
				FString Line;
				for (int32 S = 0; S <= Samples; ++S)
				{
					const FVector2D P = FMath::Lerp(PA, PB, static_cast<double>(S) / Samples);
					FVector Ground;
					if (LandAt(World, P, NearZ, Ground))
					{
						const float Z = LandNormalZAt(World, P, Ground.Z);
						Worst = FMath::Min(Worst, Z);
						Line += FString::Printf(TEXT(" %d:%.1f/%.0f°"), S, Ground.Z / 100.f, Angle(Z));
					}
				}
				const double Rise = Height[GapB] - Height[GapA];
				UE_LOG(LogGrimHunters, Display, TEXT("[CampReach] %s 가장 좁은 틈 — 야영지 쪽 (%.1f, %.1f) %.1fm ↔ 길 쪽 (%.1f, %.1f) %.1fm: %.1fm · 높이 차 %.1fm(평균 %.1f°) · 사이 가장 가파른 바닥 %.1f° · m:높이/바닥%s"),
					*CampId.ToString(), WorldToMap(PA).X, WorldToMap(PA).Y, Height[GapA] / 100.f, WorldToMap(PB).X, WorldToMap(PB).Y, Height[GapB] / 100.f, Narrowest / 100.0,
					Rise / 100.0, FMath::RadiansToDegrees(FMath::Atan2(FMath::Abs(Rise), Narrowest)), Angle(Worst), *Line);
			}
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
static FAutoConsoleCommand GGrimHunterCampMove(TEXT("Grim.Hunters.Camp.Move"), TEXT("<이름> <U> <V> — 서버: 야영지 사냥꾼(산 것)을 지도 (U, V) 둘레 2 m 고리로 옮긴다(상태 그대로)"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimHunterCampDebugLocal::Move));
static FAutoConsoleCommand GGrimHunterCampDressing(TEXT("Grim.Hunters.Camp.Dressing"), TEXT("[show] — 꾸밈을 지금 살핀다(show = 모두 띄움)"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimHunterCampDebugLocal::Dressing));
static FAutoConsoleCommand GGrimHunterCampWalk(TEXT("Grim.Hunters.Camp.Walk"), TEXT("<이름> [m/s=5] [반경 m=200] [플레이어 번호=0] — 펼쳐 둔 채 그 둘레 길을 걸어 들키나 본다"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimHunterCampDebugLocal::Walk));
static FAutoConsoleCommand GGrimHunterCampView(TEXT("Grim.Hunters.Camp.View"), TEXT("<이름> [피치|auto] [거리 m=0] [U V] — 야영지에서 가장 가까운 길 위에(거리 > 0 이면 야영지 가운데에서 그 m, U V 를 주면 그 지도 자리에) 세우고 야영지를 바라보게(그림)"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimHunterCampDebugLocal::View));
static FAutoConsoleCommand GGrimHunterCampProbe(TEXT("Grim.Hunters.Camp.Probe"), TEXT("<U> <V> [반경 m=80] [간격 m=10] [야영지 반지름 m=9] [길 m=44] [피할 U] [피할 V] [피할 m=44] [최대 기울기°=90] [최저 높이 m] [걸어 닿나 볼 곳 수=0] — 야영지 자리 재기(땅 높이 · 고리 기울기 · 길 · 길 눈높이에서 보임, 평평한 순)"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimHunterCampDebugLocal::Probe));
static FAutoConsoleCommand GGrimHunterCampDescent(TEXT("Grim.Hunters.Camp.Descent"), TEXT("<목표 U> <목표 V> [최대 기울기°=35] [반경 m=180] [간격 m=3] [목표 m=12] — 길에서 목표(야영지)까지 그 기울기 아래로 걸어갈 수 있나(가장 짧은 줄)"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimHunterCampDebugLocal::Descent));
static FAutoConsoleCommand GGrimHunterCampTry(TEXT("Grim.Hunters.Camp.Try"), TEXT("<이름> <U> <V> — 야영지를 이 판에서만 지도 (U, V)로 옮겨 본다(꾸밈 · 표지, 표는 그대로 — 자리 고르기 그림)"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimHunterCampDebugLocal::Try));
static FAutoConsoleCommand GGrimHunterCampReach(TEXT("Grim.Hunters.Camp.Reach"), TEXT("<야영지> [반경 m=300] [간격 m=3] [길 이름=Path_Main|any] [시작 U] [시작 V] — 야영지 가운데에서 걸을 수 있는 칸(바닥 법선 ≥ 걷기 한계 · 이웃 높이 차 ≤ 비탈 한계/턱)만으로 길에 닿나 — 닿으면 칸 목록, 못 닿으면 가장 좁은 틈"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimHunterCampDebugLocal::Reach));
static FAutoConsoleCommand GGrimHunterCampWatchFall(TEXT("Grim.Hunters.Camp.WatchFall"), TEXT("[초=300] — 지금 플레이어 자리 기준으로 그 초 동안 떨어진 자리(기준 Z - 10 m) · 2 초 발자취를 찍는다(봇 Fell 자리 찾기)"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimHunterCampDebugLocal::WatchFall));
static FAutoConsoleCommand GGrimHunterCampProfile(TEXT("Grim.Hunters.Camp.Profile"), TEXT("<U0> <V0> <U1> <V1> [간격 m=5] — 지도 두 점 사이 땅 높이"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimHunterCampDebugLocal::Profile));
static FAutoConsoleCommand GGrimHunterCampReset(TEXT("Grim.Hunters.Camp.Reset"), TEXT("[이름] — 다 잡힘 기록을 지운다"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimHunterCampDebugLocal::Reset));

#endif
