// 던전 시험 콘솔(개발 빌드, 서버에서) — docs/systems/dungeon 「콘솔」.
//   Grim.Dungeon.Enter [all|host|guests] [far|below]   던전을 띄우고 들어간다
//   Grim.Dungeon.Leave [all|host|guests]               입구로 나온다
//   Grim.Dungeon.Dump                                  이 컴퓨터가 보는 던전 상태 · 메모리(클라이언트도 됨)
//   Grim.Dungeon.Test <번> [far|below]                 들어가기 → 문 · 상자 · 양초 바꾸기 → 견주기 → 나오기 → 내리기를 되풀이
#include "World/Dungeon/GrimDungeonProp.h"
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
	EGrimDungeonPlace ParsePlace(const TArray<FString>& Args)
	{
		return Args.Contains(TEXT("far")) ? EGrimDungeonPlace::Far
			: Args.Contains(TEXT("below")) ? EGrimDungeonPlace::Below
			: GetDefault<UGrimDungeonSettings>()->Place;
	}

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
		EGrimDungeonPlace Place = EGrimDungeonPlace::Below;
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
						Dungeon->Enter(Player, Place);
					}
				}
				Next(EStep::WaitInside);
				break;
			case EStep::WaitInside:
				if (AllInside(*Dungeon, Players, Round % 2 == 0))
				{
					Change(*W, *Dungeon);
					for (APlayerController* Player : Players)
					{
						Dungeon->Enter(Player, Place);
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

		void Change(UWorld& W, const UGrimDungeonSubsystem& Dungeon) const
		{
			// 번마다 다른 조합 — 셋의 열림 · 켜짐이 번호의 비트다
			int32 Bit = 0;
			TArray<AGrimDungeonProp*> Props;
			for (TActorIterator<AGrimDungeonProp> It(&W); It; ++It)
			{
				Props.Add(*It);
			}
			Props.Sort([](const AGrimDungeonProp& A, const AGrimDungeonProp& B) { return A.GetName() < B.GetName(); });
			for (AGrimDungeonProp* Prop : Props)
			{
				Prop->SetOpen((((Round + 1) >> Bit++) & 1) != 0);
			}
			FGrimElementalStimulus Fire;
			Fire.Element = GrimTags::Element_Fire;
			Fire.Intensity = 1.f;
			Fire.Source = EGrimStimulusSource::Environment;
			for (TActorIterator<AGrimCandle> It(&W); It; ++It)
			{
				const bool bSpawned = *It == Dungeon.GetSpawnedCandle();
				if (FVector::Dist(It->GetActorLocation(), Dungeon.GetSpawnedCandle()->GetActorLocation()) < 3000.0 && (((Round + (bSpawned ? 1 : 0)) % 3) != 2))
				{
					UGrimElementalStatics::ApplyStimulusToActor(*It, Fire, nullptr);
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
		TEXT("Grim.Dungeon.Enter"), TEXT("서버: 던전을 띄우고 들어간다. [all|host|guests] [far|below]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (APlayerController* Player : GetPlayers(World, Args))
			{
				World->GetSubsystem<UGrimDungeonSubsystem>()->Enter(Player, ParsePlace(Args));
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

	FAutoConsoleCommandWithWorldAndArgs GEntranceCommand(
		TEXT("Grim.Dungeon.Entrance"), TEXT("서버: 지금 서 있는 자리를 입구로(이번 실행만)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APlayerController* Player = GEngine->GetFirstLocalPlayerController(World);
			if (Player && Player->GetPawn())
			{
				GetMutableDefault<UGrimDungeonSettings>()->Entrance = Player->GetPawn()->GetActorLocation();
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs GDumpCommand(
		TEXT("Grim.Dungeon.Dump"), TEXT("이 컴퓨터가 보는 던전 상태 · 폰 자리 · 메모리"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APlayerController* Player = GEngine->GetFirstLocalPlayerController(World);
			const APawn* Pawn = Player ? Player->GetPawn() : nullptr;
			const FVector Entrance = UGrimDungeonSubsystem::GetEntrance(World);
			UE_LOG(LogGrimDungeon, Display, TEXT("[Dump] 맵 %s 폰 %s 입구 %s(떨어진 거리 %.0f cm) KillZ %.0f 시각 %.4f 메모리 %d MB {%s}"), *World->GetMapName(),
				Pawn ? *Pawn->GetActorLocation().ToCompactString() : TEXT("없음"), *Entrance.ToCompactString(),
				Pawn ? FVector::Dist(Pawn->GetActorLocation(), Entrance) : -1.0, World->GetWorldSettings()->KillZ,
				World->GetSubsystem<UGrimTimeOfDaySubsystem>()->GetTimeOfDay(), MemoryMB(), *UGrimDungeonSubsystem::DescribeState(World));
		}));

	FAutoConsoleCommandWithWorldAndArgs GTestCommand(
		TEXT("Grim.Dungeon.Test"), TEXT("서버: 들어가기 → 상태 견주기 → 나오기 → 내리기를 되풀이. <번> [far|below]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const TSharedRef<FTest> Test = MakeShared<FTest>();
			Test->World = World;
			Test->Place = ParsePlace(Args);
			Test->Rounds = Args.Num() > 0 ? FMath::Max(1, FCString::Atoi(*Args[0])) : 10;
			FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Test](float DeltaSeconds) { return Test->Tick(DeltaSeconds); }));
		}));
}

#endif
