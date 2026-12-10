// 던전 콘솔(개발 빌드, 서버에서) — docs/systems/dungeon 「콘솔」.
//   Grim.Dungeon.Go [all|host|guests]      입구 문 앞으로. 이어서 그 컴퓨터에서 Grim.Meadow Interact = F
//   Grim.Dungeon.Enter [all|host|guests]   문을 안 거치고 들어간다
//   Grim.Dungeon.Leave [all|host|guests]   입구로 나온다
//   Grim.Dungeon.Dump                      이 컴퓨터가 보는 던전 상태 · 메모리(클라이언트도 됨)
//   Grim.Dungeon.Test <번>                 들어가기 → 문 · 상자 · 등잔 바꾸기 → 견주기 → 나오기 → 내리기를 되풀이
#include "World/Dungeon/GrimChest.h"
#include "World/Dungeon/GrimDungeonDoor.h"
#include "World/Dungeon/GrimDungeonSky.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "World/Dungeon/GrimDungeonTicket.h"
#include "Core/GrimGameplayTags.h"
#include "Core/GrimElementalTypes.h"
#include "Environment/GrimTimeOfDaySubsystem.h"
#include "Interaction/GrimElementalObject.h"
#include "Interaction/GrimElementalReactionLibrary.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMemory.h"

#if !UE_BUILD_SHIPPING

namespace GrimDungeonDebugLocal
{
	TArray<APlayerController*> GetPlayers(UWorld* World, const TArray<FString>& Args)
	{
		TArray<APlayerController*> Out;
		for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
		{
			APlayerController* Player = It->Get();
			if (Player && Player->GetPawn() && !(Args.Contains(TEXT("host")) && !Player->IsLocalController()) && !(Args.Contains(TEXT("guests")) && Player->IsLocalController()))
			{
				Out.Add(Player);
			}
		}
		return Out;
	}

	int32 MemoryMB()
	{
		return static_cast<int32>(FPlatformMemory::GetStats().UsedPhysical / (1024 * 1024));
	}

	/** 되풀이 시험 — 단계마다 다 될 때까지 기다린다(90 초 넘으면 그만) */
	struct FTest
	{
		enum class EStep : uint8 { Enter, WaitInside, Change, WaitReport, Compare, WaitOut, WaitGone, Cleanup, WaitClean };
		TWeakObjectPtr<UWorld> World;
		int32 Rounds = 0, Round = 0, Same = 0, Compared = 0, FirstMB = 0, LastMB = 0;
		float MaxEnter = 0.f, MaxLeave = 0.f, MaxDrop = 0.f, StepSeconds = 0.f;
		EStep Step = EStep::Enter;
		TMap<TWeakObjectPtr<AGrimDungeonTicket>, int32> Leaving;

		void Next(EStep InStep) { Step = InStep; StepSeconds = 0.f; }

		bool Tick(float DeltaSeconds)
		{
			UWorld* W = World.Get();
			UGrimDungeonSubsystem* Dungeon = W ? W->GetSubsystem<UGrimDungeonSubsystem>() : nullptr;
			if (!Dungeon)
			{
				return false;
			}
			StepSeconds += DeltaSeconds;
			if (StepSeconds > 90.f)
			{
				UE_LOG(LogGrimDungeon, Error, TEXT("DUNGEONTEST 단계 %d 에서 90 초 넘게 멈춤"), static_cast<int32>(Step));
				Finish(false);
				return false;
			}
			const TArray<APlayerController*> Players = GetPlayers(W, {});
			switch (Step)
			{
			case EStep::Enter:
				FirstMB = FirstMB ? FirstMB : MemoryMB();
				// 짝수 번은 호스트만 먼저 들어가 바꿔 둔다 — 나중에 온 사람도 같은 것을 보는지
				for (APlayerController* Player : Players)
				{
					if (Round % 2 == 1 || Player->IsLocalController())
					{
						Dungeon->Enter(Player, Dungeon->GetFirstDungeonId());
					}
				}
				Next(EStep::WaitInside);
				break;
			case EStep::WaitInside:
				if (AllInside(*Dungeon, Players, Round % 2 == 0))
				{
					Change(*W, Round);
					for (APlayerController* Player : Players)
					{
						Dungeon->Enter(Player, Dungeon->GetFirstDungeonId());
					}
					Next(EStep::Change);
				}
				break;
			case EStep::Change:
				if (StepSeconds > 3.f && AllInside(*Dungeon, Players, false))
				{
					for (APlayerController* Player : Players)
					{
						AGrimDungeonTicket* Ticket = Dungeon->FindTicket(Player);
						MaxEnter = FMath::Max(MaxEnter, Ticket->LastMoveSeconds);
						MaxDrop = FMath::Max(MaxDrop, Ticket->LastDrop);
						Ticket->RequestReport();
					}
					Next(EStep::WaitReport);
				}
				break;
			case EStep::WaitReport:
				if (!Players.ContainsByPredicate([Dungeon](APlayerController* Player) { return Dungeon->FindTicket(Player)->LastReport.IsEmpty(); }))
				{
					Compare(*W, *Dungeon, Players);
					for (APlayerController* Player : Players)
					{
						Leaving.Add(Dungeon->FindTicket(Player));
						Dungeon->Leave(Player);
					}
					Next(EStep::WaitOut);
				}
				break;
			case EStep::WaitOut:
				for (const TPair<TWeakObjectPtr<AGrimDungeonTicket>, int32>& Pair : Leaving)
				{
					if (const AGrimDungeonTicket* Ticket = Pair.Key.Get())
					{
						MaxLeave = FMath::Max(MaxLeave, Ticket->LastMoveSeconds);
					}
				}
				if (Dungeon->NumTickets() == 0)
				{
					Leaving.Reset();
					Dungeon->Close();
					Next(EStep::WaitGone);
				}
				break;
			case EStep::WaitGone:
				if (StepSeconds > 2.f)
				{
					GEngine->ForceGarbageCollection(true);
					Next(EStep::WaitClean);
				}
				break;
			default:
				if (StepSeconds > 2.f)
				{
					LastMB = MemoryMB();
					UE_LOG(LogGrimDungeon, Display, TEXT("DUNGEONTEST 번 %d 끝 — 메모리 %d MB(처음 %d)"), Round + 1, LastMB, FirstMB);
					if (++Round >= Rounds)
					{
						Finish(true);
						return false;
					}
					Next(EStep::Enter);
				}
				break;
			}
			return true;
		}

		static bool AllInside(const UGrimDungeonSubsystem& Dungeon, const TArray<APlayerController*>& Players, bool bHostOnly)
		{
			return !Players.ContainsByPredicate([&Dungeon, bHostOnly](const APlayerController* Player)
			{
				const AGrimDungeonTicket* Ticket = Dungeon.FindTicket(Player);
				return (!bHostOnly || Player->IsLocalController()) && !(Ticket && Ticket->IsInside());
			});
		}

		static void Change(UWorld& W, int32 Round)
		{
			// 번마다 다른 조합 — 하나하나의 열림 · 켜짐이 번호의 비트다
			TArray<AActor*> Things;
			for (TActorIterator<AActor> It(&W); It; ++It)
			{
				if ((It->IsA<AGrimDungeonDoor>() || It->IsA<AGrimChest>() || It->IsA<AGrimElementalObject>()) && UGrimDungeonSubsystem::IsInDungeon(*It))
				{
					Things.Add(*It);
				}
			}
			Things.Sort([](const AActor& A, const AActor& B) { return A.GetName() < B.GetName(); });
			FGrimElementalStimulus Fire;
			Fire.Element = GrimTags::Element_Fire;
			Fire.Intensity = 1.f;
			Fire.Source = EGrimStimulusSource::Environment;
			for (int32 Index = 0; Index < Things.Num(); ++Index)
			{
				const bool bOn = (((Round + 1) >> (Index % 3)) & 1) != 0;
				if (AGrimDungeonDoor* Door = Cast<AGrimDungeonDoor>(Things[Index]))
				{
					Door->SetOpen(bOn);
				}
				else if (AGrimChest* Chest = Cast<AGrimChest>(Things[Index]))
				{
					Chest->SetOpen(bOn);
				}
				else if (bOn)
				{
					UGrimElementalStatics::ApplyStimulusToActor(Things[Index], Fire, nullptr);
				}
			}
		}

		void Compare(UWorld& W, const UGrimDungeonSubsystem& Dungeon, const TArray<APlayerController*>& Players)
		{
			const FString Server = UGrimDungeonSubsystem::DescribeState(&W);
			bool bSame = true;
			for (const APlayerController* Player : Players)
			{
				const AGrimDungeonTicket* Ticket = Dungeon.FindTicket(Player);
				if (Ticket->LastReport != Server)
				{
					bSame = false;
					UE_LOG(LogGrimDungeon, Warning, TEXT("DUNGEONTEST 번 %d 다름 %s — {%s}"), Round + 1, *Player->GetName(), *Ticket->LastReport);
				}
				UE_LOG(LogGrimDungeon, Display, TEXT("DUNGEONTEST 번 %d %s 메모리 %d MB"), Round + 1, *Player->GetName(), Ticket->LastReportMemoryMB);
			}
			++Compared;
			Same += bSame ? 1 : 0;
			UE_LOG(LogGrimDungeon, Display, TEXT("DUNGEONTEST 번 %d %s 사람 %d {%s}"), Round + 1, bSame ? TEXT("같음") : TEXT("다름"), Players.Num(), *Server);
		}

		void Finish(bool bDone) const
		{
			UE_LOG(LogGrimDungeon, Display, TEXT("DUNGEONTEST_RESULT done=%d same=%d/%d enterMax=%.2f leaveMax=%.2f dropMax=%.0f memFirst=%d memLast=%d"),
				bDone ? 1 : 0, Same, Rounds, MaxEnter, MaxLeave, MaxDrop, FirstMB, LastMB);
		}
	};

	FAutoConsoleCommandWithWorldAndArgs GEnterCommand(
		TEXT("Grim.Dungeon.Enter"), TEXT("서버: 던전을 띄우고 들어간다. [all|host|guests]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (APlayerController* Player : GetPlayers(World, Args))
			{
				UGrimDungeonSubsystem* Dungeon = World->GetSubsystem<UGrimDungeonSubsystem>();
				Dungeon->Enter(Player, Dungeon->GetFirstDungeonId());
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs GLeaveCommand(
		TEXT("Grim.Dungeon.Leave"), TEXT("서버: 던전에서 입구로 나온다. [all|host|guests]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (APlayerController* Player : GetPlayers(World, Args))
			{
				World->GetSubsystem<UGrimDungeonSubsystem>()->Leave(Player);
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs GGoCommand(
		TEXT("Grim.Dungeon.Go"), TEXT("서버: 입구 문 앞으로 옮긴다. [all|host|guests]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const UGrimDungeonSubsystem* Dungeon = World->GetSubsystem<UGrimDungeonSubsystem>();
			const FGrimDungeonRow* Row = Dungeon->FindDungeon(Dungeon->GetFirstDungeonId());
			for (APlayerController* Player : GetPlayers(World, Args))
			{
				if (Row)
				{
					const FRotator Facing(0.0, Row->Yaw + 180.0, 0.0);
					Player->GetPawn()->TeleportTo(Row->Exit + FVector(0.0, 0.0, 100.0), Facing);
					Player->ClientSetRotation(Facing);
				}
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs GDumpCommand(
		TEXT("Grim.Dungeon.Dump"), TEXT("이 컴퓨터가 보는 던전 상태 · 폰 자리 · 메모리"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APlayerController* Player = GEngine->GetFirstLocalPlayerController(World);
			const APawn* Pawn = Player ? Player->GetPawn() : nullptr;
			const UGrimDungeonSubsystem* Dungeon = World->GetSubsystem<UGrimDungeonSubsystem>();
			const FGrimDungeonRow* Row = Dungeon->FindDungeon(Dungeon->GetFirstDungeonId());
			const FVector Entrance = Row ? Row->Exit : FVector::ZeroVector;
			UE_LOG(LogGrimDungeon, Display, TEXT("[Dump] 맵 %s 폰 %s 나오는 자리 %s(떨어진 거리 %.0f cm) KillZ %.0f 시각 %.4f 메모리 %d MB {%s}"), *World->GetMapName(),
				Pawn ? *Pawn->GetActorLocation().ToCompactString() : TEXT("없음"), *Entrance.ToCompactString(),
				Pawn ? FVector::Dist(Pawn->GetActorLocation(), Entrance) : -1.0, World->GetWorldSettings()->KillZ,
				World->GetSubsystem<UGrimTimeOfDaySubsystem>()->GetTimeOfDay(), MemoryMB(), *UGrimDungeonSubsystem::DescribeState(World));
		}));

	FAutoConsoleCommandWithWorldAndArgs GTestCommand(
		TEXT("Grim.Dungeon.Test"), TEXT("서버: 들어가기 → 상태 견주기 → 나오기 → 내리기를 되풀이. <번>"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const TSharedRef<FTest> Test = MakeShared<FTest>();
			Test->World = World;
			Test->Rounds = Args.Num() > 0 ? FMath::Max(1, FCString::Atoi(*Args[0])) : 10;
			FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Test](float DeltaSeconds) { return Test->Tick(DeltaSeconds); }));
		}));

	/** 미리 보기로 세운 던전 하늘(이 컴퓨터만) */
	TWeakObjectPtr<AGrimDungeonSky> GPreviewSky;

	FAutoConsoleCommandWithWorldAndArgs GSkyPreviewCommand(
		TEXT("Grim.Dungeon.SkyPreview"), TEXT("내 화면만: 1 = 던전 하늘(AGrimDungeonSky 기본값)을 내 발밑에 세워 켜고 바깥 하늘을 끈다, 0 = 걷는다. [1|0] [해높이] [해요]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (GPreviewSky.IsValid())
			{
				GPreviewSky->Destroy();
				GPreviewSky.Reset();
			}
			const bool bOn = Args.IsEmpty() || Args[0] != TEXT("0");
			const APlayerController* Player = World->GetFirstPlayerController();
			if (!bOn || !Player || !Player->GetPawn())
			{
				// 끄면 표가 정해 둔 대로 — 던전 안이면 바깥 하늘은 숨긴 채(안개가 방을 덮지 않게)
				AGrimDungeonSky::SetLocalInside(World, Player && Player->GetPawn() && UGrimDungeonSubsystem::IsInDungeon(Player->GetPawn()));
				return;
			}
			const FTransform At(Player->GetPawn()->GetActorLocation() - FVector(0.0, 0.0, 100.0));
			AGrimDungeonSky* Sky = World->SpawnActorDeferred<AGrimDungeonSky>(AGrimDungeonSky::StaticClass(), At);
			if (Args.Num() > 1)
			{
				Sky->SunElevation = FCString::Atof(*Args[1]);
			}
			if (Args.Num() > 2)
			{
				Sky->SunYaw = FCString::Atof(*Args[2]);
			}
			Sky->FinishSpawning(At);
			GPreviewSky = Sky;
			AGrimDungeonSky::SetLocalInside(World, true);
			UE_LOG(LogGrimDungeon, Display, TEXT("[Grim.Dungeon.SkyPreview] 던전 하늘 %s — 해 높이 %.0f · 요 %.0f"), *At.GetLocation().ToCompactString(), Sky->SunElevation, Sky->SunYaw);
		}));
}

#endif
