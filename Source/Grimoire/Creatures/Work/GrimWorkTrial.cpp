// P2 일꾼 길 시험(docs/systems/openbeta-plan 「P2」) — 거점 셋(빈 터 · 울타리 · 집 두 채 사이)을 게임 중에 놓고, 일꾼이 상자 ↔ 밭을 오가게 해 잰다.
// 시험 맵(L_M1_Sandbox)에서만 쓴다. 아무것도 저장하지 않는다. 스크립트 Scripts/Creatures/check_work_path.ps1.

#include "Creatures/Work/GrimWorkPath.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureBox.h"
#include "Creatures/GrimCreatureMath.h"
#include "Creatures/GrimCreatureSettings.h"
#include "Creatures/GrimCreatureSpecies.h"
#include "Creatures/GrimEcosystemSubsystem.h"
#include "Base/GrimBaseCore.h"
#include "Base/GrimBaseStations.h"
#include "Base/GrimBuildPiece.h"
#include "Base/GrimStructureComponent.h"
#include "AIController.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "TimerManager.h"

#if !UE_BUILD_SHIPPING

namespace GrimWorkTrialLocal // 유니티 빌드 이름 충돌 방지
{
	constexpr float LegLimitSeconds = 30.f;
	constexpr float Reach = 190.f;

	struct FSide
	{
		const TCHAR* Name = TEXT("");
		FVector Box = FVector::ZeroVector;
		FVector Plot = FVector::ZeroVector;
		TWeakObjectPtr<AGrimCreature> Creature;
		FGrimWorkMover Mover;
		/** 0 = 상자 → 밭, 1 = 밭 → 상자 */
		int32 Leg = 0;
		int32 Done[2] = { 0, 0 };
		int32 Arrived[2] = { 0, 0 };
		int32 Nudged[2] = { 0, 0 };
		float Seconds[2] = { 0.f, 0.f };
		float Longest = 0.f;
		float LegTime = 0.f;
		int32 NudgesBefore = 0;
		bool bRunning = false;
	};

	struct FTrial
	{
		TWeakObjectPtr<UWorld> World;
		TArray<FSide> Sides;
		int32 Rounds = 20;
		bool bPath = true;
		FName Species;
		double MoverSeconds = 0.0;
		double MoverWorst = 0.0;
		/** 1 ms 를 넘은 프레임 */
		int32 SlowFrames = 0;
		double FrameSeconds = 0.0;
		int32 Frames = 0;
		FDelegateHandle TickHandle;
	};
	TSharedPtr<FTrial> GTrial;

	template <class T>
	T* SpawnBuilt(UWorld* World, FName Piece, const FVector& Location, float Yaw)
	{
		const FTransform Transform(FRotator(0.f, Yaw, 0.f), Location);
		T* Actor = World->SpawnActorDeferred<T>(T::StaticClass(), Transform, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		if (UGrimStructureComponent* Structure = UGrimStructureComponent::FindOn(Actor))
		{
			Structure->InitializePiece(Piece);
		}
		Actor->FinishSpawning(Transform);
		return Actor;
	}

	void Build(UWorld* World, const FGrimBuildGrid& Grid, FName Piece, EGrimBuildCategory Category, int32 X, int32 Y, int32 Dir = 0)
	{
		FGrimBuildSlot Slot;
		Slot.Category = Category;
		Slot.X = X;
		Slot.Y = Y;
		Slot.Dir = Dir;
		const FTransform Transform = Grid.GetSlotTransform(Slot);
		AGrimBuildPiece* Actor = World->SpawnActorDeferred<AGrimBuildPiece>(AGrimBuildPiece::StaticClass(), Transform, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		Actor->InitializePiece(Piece, Slot);
		Actor->FinishSpawning(Transform);
	}

	/** 칸 (X0,Y0)~(X1,Y1) 둘레를 벽으로. 열린 칸(-Y 쪽 벽 하나)은 비운다 — OpenX 가 범위 밖이면 모두 막는다 */
	void Walls(UWorld* World, const FGrimBuildGrid& Grid, int32 X0, int32 Y0, int32 X1, int32 Y1, int32 OpenX, FName OpenPiece = NAME_None)
	{
		for (int32 X = X0; X <= X1; ++X)
		{
			Build(World, Grid, TEXT("WoodWall"), EGrimBuildCategory::Wall, X, Y1, 1);
			if (X != OpenX)
			{
				Build(World, Grid, TEXT("WoodWall"), EGrimBuildCategory::Wall, X, Y0 - 1, 1);
			}
			else if (!OpenPiece.IsNone())
			{
				Build(World, Grid, OpenPiece, EGrimBuildCategory::Door, X, Y0 - 1, 1);
			}
		}
		for (int32 Y = Y0; Y <= Y1; ++Y)
		{
			Build(World, Grid, TEXT("WoodWall"), EGrimBuildCategory::Wall, X0 - 1, Y, 0);
			Build(World, Grid, TEXT("WoodWall"), EGrimBuildCategory::Wall, X1, Y, 0);
		}
	}

	void House(UWorld* World, const FGrimBuildGrid& Grid, int32 X0, int32 Y0)
	{
		for (int32 X = X0; X <= X0 + 1; ++X)
		{
			for (int32 Y = Y0; Y <= Y0 + 1; ++Y)
			{
				Build(World, Grid, TEXT("WoodFoundation"), EGrimBuildCategory::Foundation, X, Y);
				Build(World, Grid, TEXT("WoodRoof"), EGrimBuildCategory::Roof, X, Y);
			}
		}
		Walls(World, Grid, X0, Y0, X0 + 1, Y0 + 1, X0, TEXT("WoodDoor"));
	}

	void BeginLeg(FTrial& Trial, FSide& Side)
	{
		AGrimCreature* Creature = Side.Creature.Get();
		Side.NudgesBefore = Side.Mover.GetNudges();
		Side.LegTime = 0.f;
		Side.Mover.Start(*Creature, Side.Leg == 0 ? Side.Plot : Side.Box, Reach, Trial.bPath);
	}

	void Report(FTrial& Trial)
	{
		int32 Done[2] = { 0, 0 }, Arrived[2] = { 0, 0 }, Nudged[2] = { 0, 0 };
		for (const FSide& Side : Trial.Sides)
		{
			for (int32 Leg = 0; Leg < 2; ++Leg)
			{
				Done[Leg] += Side.Done[Leg];
				Arrived[Leg] += Side.Arrived[Leg];
				Nudged[Leg] += Side.Nudged[Leg];
			}
			UE_LOG(LogGrimCreatures, Display, TEXT("[WorkTrial] %s 가기 %d/%d 평균 %.1f초 옮김 %d · 돌아오기 %d/%d 평균 %.1f초 옮김 %d · 가장 오래 %.1f초 · 길찾기 %d번"), Side.Name,
				Side.Arrived[0], Side.Done[0], Side.Seconds[0] / FMath::Max(1, Side.Done[0]), Side.Nudged[0],
				Side.Arrived[1], Side.Done[1], Side.Seconds[1] / FMath::Max(1, Side.Done[1]), Side.Nudged[1], Side.Longest, Side.Mover.GetSearches());
		}
		const bool bPass = Arrived[0] >= 57 && Nudged[0] < 12 && Arrived[1] >= 57 && Nudged[1] < 12;
		UE_LOG(LogGrimCreatures, Display, TEXT("[WorkTrial] 끝 종=%s 방법=%s 가기 %d/%d 옮김 %d · 돌아오기 %d/%d 옮김 %d · 일꾼 %d마리 프레임당 평균 %.4f ms 최악 %.3f ms · 1 ms 넘은 프레임 %d(프레임 평균 %.2f ms, %d 프레임) → %s"),
			*Trial.Species.ToString(), Trial.bPath ? TEXT("길찾기") : TEXT("곧장"), Arrived[0], Done[0], Nudged[0], Arrived[1], Done[1], Nudged[1], Trial.Sides.Num(),
			Trial.MoverSeconds * 1000.0 / FMath::Max(1, Trial.Frames), Trial.MoverWorst * 1000.0, Trial.SlowFrames, Trial.FrameSeconds * 1000.0 / FMath::Max(1, Trial.Frames), Trial.Frames,
			bPass ? TEXT("PASS") : TEXT("FAIL"));
	}

	void Tick(UWorld* TickWorld, ELevelTick, float DeltaSeconds)
	{
		if (!GTrial || GTrial->World != TickWorld)
		{
			return;
		}
		FTrial& Trial = *GTrial;
		bool bAllDone = true;
		const double Before = FPlatformTime::Seconds();
		for (FSide& Side : Trial.Sides)
		{
			AGrimCreature* Creature = Side.Creature.Get();
			if (!Creature || Side.Done[1] >= Trial.Rounds)
			{
				continue;
			}
			bAllDone = false;
			if (!Side.bRunning)
			{
				Side.bRunning = true;
				BeginLeg(Trial, Side);
			}
			Side.LegTime += DeltaSeconds;
			const bool bArrived = Side.Mover.Tick(*Creature, DeltaSeconds) == FGrimWorkMover::EState::Arrived;
			if (!bArrived && Side.LegTime < LegLimitSeconds)
			{
				continue;
			}
			const int32 Leg = Side.Leg;
			++Side.Done[Leg];
			Side.Arrived[Leg] += bArrived ? 1 : 0;
			Side.Nudged[Leg] += Side.Mover.GetNudges() - Side.NudgesBefore;
			Side.Seconds[Leg] += Side.LegTime;
			Side.Longest = FMath::Max(Side.Longest, Side.LegTime);
			if (!bArrived)
			{
				UE_LOG(LogGrimCreatures, Display, TEXT("[WorkTrial] %s %s %d번째 못 옴 — 멈춘 곳 %s"), Side.Name, Leg == 0 ? TEXT("가기") : TEXT("돌아오기"), Side.Done[Leg],
					*Creature->GetActorLocation().ToCompactString());
				Creature->SetActorLocation((Leg == 0 ? Side.Plot : Side.Box) + FVector(0.f, -150.f, Creature->GetSimpleCollisionHalfHeight() + 40.f), false, nullptr, ETeleportType::TeleportPhysics);
			}
			Side.Leg = 1 - Leg;
			BeginLeg(Trial, Side);
		}
		const double Spent = FPlatformTime::Seconds() - Before;
		Trial.MoverSeconds += Spent;
		Trial.MoverWorst = FMath::Max(Trial.MoverWorst, Spent);
		Trial.SlowFrames += Spent > 0.001 ? 1 : 0;
		Trial.FrameSeconds += DeltaSeconds;
		++Trial.Frames;
		if (bAllDone)
		{
			Report(Trial);
			FWorldDelegates::OnWorldPreActorTick.Remove(Trial.TickHandle);
			GTrial.Reset();
		}
	}

	/** Grim.Work.PathTrial [종=Kelpie] [길찾기 1|0] [왕복 수=20] — 서버: 거점 셋을 놓고 시험을 시작한다 */
	void PathTrialCommand(const TArray<FString>& Args, UWorld* World)
	{
		if (!World || !World->IsGameWorld() || World->GetNetMode() == NM_Client || GTrial)
		{
			return;
		}
		const FName SpeciesId = Args.IsValidIndex(0) ? FName(*Args[0]) : FName(TEXT("Kelpie"));
		UGrimCreatureSpecies* Species = UGrimCreatureSettings::Get()->FindSpecies(SpeciesId);
		if (!Species)
		{
			UE_LOG(LogGrimCreatures, Warning, TEXT("Grim.Work.PathTrial: 종 없음 %s"), *SpeciesId.ToString());
			return;
		}
		GTrial = MakeShared<FTrial>();
		FTrial& Trial = *GTrial;
		Trial.World = World;
		Trial.Species = SpeciesId;
		Trial.bPath = !Args.IsValidIndex(1) || FCString::Atoi(*Args[1]) != 0;
		Trial.Rounds = Args.IsValidIndex(2) ? FMath::Max(1, FCString::Atoi(*Args[2])) : 20;

		// 상자와 밭은 12 m 떨어져 있고(로컬 X), 시험 거점끼리는 서로 닿지 않는다.
		const TCHAR* Names[] = { TEXT("빈 터"), TEXT("울타리"), TEXT("집 두 채 사이") };
		const FVector Centers[] = { FVector(-3000.f, -3200.f, 0.f), FVector(3000.f, -3200.f, 0.f), FVector(0.f, 3300.f, 0.f) };
		for (int32 Index = 0; Index < 3; ++Index)
		{
			FVector Ground = Centers[Index];
			UGrimEcosystemSubsystem::FindGround(World, Centers[Index], Ground);
			FSide& Side = Trial.Sides.AddDefaulted_GetRef();
			Side.Name = Names[Index];
			// 핵은 길에서 비켜 놓는다(격자 원점 = 핵).
			AGrimBaseCore* Core = SpawnBuilt<AGrimBaseCore>(World, TEXT("BaseCore"), Ground + FVector(0.f, -900.f, 0.f), 0.f);
			FGrimBuildGrid Grid = Core->GetGrid();
			Grid.Origin = Ground;
			Side.Box = Ground + FVector(-600.f, Index == 2 ? 300.f : 0.f, 0.f);
			Side.Plot = Ground + FVector(600.f, Index == 2 ? -300.f : 0.f, 0.f);
			if (Index == 1)
			{
				// 밭 둘레 3 × 3 칸을 벽으로 두르고 옆(-Y)의 한 칸만 연다 — 상자 쪽은 막힌 벽이다.
				Walls(World, Grid, 1, -1, 3, 1, 2);
			}
			else if (Index == 2)
			{
				// 6 m 집 두 채, 사이 골목 3 m. 상자와 밭은 골목 양 끝에서 엇갈려 있다.
				House(World, Grid, -1, 1);
				House(World, Grid, -1, -2);
			}
			SpawnBuilt<AGrimStorageChest>(World, TEXT("StorageChest"), Side.Box, 90.f);
			SpawnBuilt<AGrimFarmPlot>(World, TEXT("CropPlot"), Side.Plot, 0.f);

			FGrimCreatureInstance Instance = GrimCreatureMath::RollInstance(*Species, 4242 + Index, UGrimCreatureSettings::Get()->Roll);
			AGrimCreature* Creature = AGrimCreature::SpawnCreature(World, Species, Instance, Side.Box + FVector(-200.f, 0.f, 0.f), 0.f);
			if (!Creature)
			{
				continue;
			}
			// 생각은 끄고 걷기만 잰다.
			if (AController* Brain = Creature->GetController())
			{
				Brain->UnPossess();
				Brain->Destroy();
			}
			World->SpawnActor<AAIController>()->Possess(Creature);
			Creature->SetRunning(false);
			Side.Creature = Creature;
		}
		Trial.TickHandle = FWorldDelegates::OnWorldPreActorTick.AddStatic(&Tick);
		UE_LOG(LogGrimCreatures, Display, TEXT("[WorkTrial] 시작 종=%s 방법=%s 왕복 %d번 × 거점 %d"), *SpeciesId.ToString(), Trial.bPath ? TEXT("길찾기") : TEXT("곧장"), Trial.Rounds, Trial.Sides.Num());
	}
}

namespace GrimWorkTrialLocal
{
	/** Grim.Work.Stage [종 …=Kelpie] — 서버: 이 플레이어 곁에 거점(핵 · 생물 상자 · 저장고 · 빈 밭)을 놓고 길들인 생물을 풀어놓는다 */
	void StageCommand(const TArray<FString>& Args, UWorld* World)
	{
		const APlayerController* Player = World ? World->GetFirstPlayerController() : nullptr;
		const APawn* Pawn = Player && World->GetNetMode() != NM_Client ? Player->GetPawn() : nullptr;
		if (!Pawn)
		{
			return;
		}
		auto Near = [&](float X, float Y)
		{
			FVector Ground = Pawn->GetActorLocation() + FVector(X, Y, 0.f);
			UGrimEcosystemSubsystem::FindGround(World, Ground, Ground);
			return Ground;
		};
		SpawnBuilt<AGrimBaseCore>(World, TEXT("BaseCore"), Near(0.f, -250.f), 0.f);
		SpawnBuilt<AGrimStorageChest>(World, TEXT("StorageChest"), Near(700.f, 400.f), 90.f);
		SpawnBuilt<AGrimFarmPlot>(World, TEXT("CropPlot"), Near(700.f, -300.f), 0.f);
		AGrimCreatureBox* Box = World->SpawnActor<AGrimCreatureBox>(Near(-500.f, 300.f), FRotator::ZeroRotator);
		for (const FString& Id : Args.IsEmpty() ? TArray<FString>{ TEXT("Kelpie") } : Args)
		{
			if (const UGrimCreatureSpecies* Species = UGrimCreatureSettings::Get()->FindSpecies(FName(*Id)))
			{
				FGrimOwnedCreatureRecord Record;
				Record.Instance = GrimCreatureMath::RollInstance(*Species, 5101, UGrimCreatureSettings::Get()->Roll);
				Record.Instance.OwnerId = TEXT("WorkStage");
				Record.Instance.Loyalty = 70.f;
				Box->AddEntry(Record, true);
			}
		}
	}
}

static FAutoConsoleCommandWithWorldAndArgs GGrimWorkStageCommand(TEXT("Grim.Work.Stage"),
	TEXT("서버: 이 플레이어 곁에 작은 거점을 놓고 길들인 생물을 풀어놓는다. [종 …=Kelpie]"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&GrimWorkTrialLocal::StageCommand));

static FAutoConsoleCommandWithWorldAndArgs GGrimWorkPathTrialCommand(TEXT("Grim.Work.PathTrial"),
	TEXT("서버: 시험 거점 셋을 놓고 일꾼이 상자 ↔ 밭을 오가게 해 잰다(P2). [종=Kelpie] [길찾기 1|0] [왕복 수=20]"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&GrimWorkTrialLocal::PathTrialCommand));

#endif
