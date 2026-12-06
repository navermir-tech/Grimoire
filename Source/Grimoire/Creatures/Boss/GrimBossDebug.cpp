// 보스 콘솔(개발 빌드, 서버에서 — Dump 는 클라이언트도) — docs/systems/ruin-guardian 「콘솔」.
//   Grim.Boss.Go [all|host|guests]   임시 방 문 앞으로(던전 안에서)
//   Grim.Boss.Wake / Tire / Kill / Reset / Respawn [here [보스]](쓰러진 뒤에도 새로 — 자동 플레이테스트. here = 호스트 앞 15 m 바깥 — 낮 예고 확인)
//   Grim.Boss.Hold <0|1>             판단을 멈춘다(상태 그대로 — 화면 견주기)
//   Grim.Boss.Damage <양> [horn]     호스트가 친 것으로 몸 · 뿔에 피해
//   Grim.Boss.Dump                   이 컴퓨터가 보는 보스 · 상자
//   Grim.Boss.Attack <번호|이름> · Cam <거리> <각> <높이> [horn] [FOV] [앞으로] · Exposure <하한> [상한]   화면 확인
//   Grim.Boss.Test                   두 사람 점검(들어가기 → 잠듦 → 깨어남 → 성남 → 약한 곳 → 쓰러뜨림 → 상자 → 다시 열기 → 되돌아감)
#include "Creatures/Boss/GrimBossAIController.h"
#include "Creatures/Boss/GrimBossChest.h"
#include "Creatures/Boss/GrimBossCreature.h"
#include "Creatures/Boss/GrimBossLair.h"
#include "Creatures/Boss/GrimBossMath.h"
#include "Creatures/Boss/GrimBossReportComponent.h"
#include "Creatures/Boss/GrimBossSettings.h"
#include "Creatures/Boss/GrimBossSubsystem.h"
#include "World/Dungeon/GrimDungeonRewardComponent.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "World/Dungeon/GrimDungeonTicket.h"
#include "World/Dungeon/GrimDungeonTypes.h"
#include "Items/GrimInventoryComponent.h"
#include "Magic/GrimSpellAbility.h"
#include "Survival/GrimSurvivalTags.h"
#include "AbilitySystemComponent.h"
#include "Components/CapsuleComponent.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "HAL/IConsoleManager.h"

#if !UE_BUILD_SHIPPING

namespace GrimBossDebugLocal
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

	APawn* GetHostPawn(UWorld* World)
	{
		for (APlayerController* Player : GetPlayers(World, { TEXT("host") }))
		{
			return Player->GetPawn();
		}
		const TArray<APlayerController*> All = GetPlayers(World, {});
		return All.IsEmpty() ? nullptr : All[0]->GetPawn();
	}

	AGrimBossAIController* GetBrain(const AGrimBossCreature* Boss)
	{
		return Boss ? Cast<AGrimBossAIController>(Boss->GetController()) : nullptr;
	}

	/** 임시 방 문 앞(방 안쪽) — 사람마다 옆으로 벌려 선다 */
	FVector ArenaEntry(const AGrimBossLair& Lair, int32 Index)
	{
		const FVector Gate = Lair.GetArenaGate();
		const FVector Inward = (Lair.GetActorLocation() - Gate).GetSafeNormal2D();
		const FVector Side = FVector(-Inward.Y, Inward.X, 0.f);
		return Gate + Inward * 550.f + Side * (150.f * Index);
	}

	void Place(APawn* Pawn, const FVector& Foot, const FVector& LookAt)
	{
		const FRotator Facing(0.f, (LookAt - Foot).GetSafeNormal2D().Rotation().Yaw, 0.f);
		Pawn->TeleportTo(Foot + FVector(0.f, 0.f, 100.f), Facing);
		if (APlayerController* Player = Cast<APlayerController>(Pawn->GetController()))
		{
			Player->ClientSetRotation(Facing);
		}
	}

	/** 두 사람 점검 — 단계마다 다 될 때까지 기다린다(60 초 넘으면 그만) */
	struct FTest
	{
		enum class EStep : uint8
		{
			Enter, WaitInside, WaitBoss, Asleep, AsleepReport, Wake, Enrage, EnrageReport, WeakSpot, Kill, KillReport, Rewards, StayInside,
			Leave, WaitClosed, Reenter, WaitRespawn, RespawnReport, ResetWake, ResetOut, ResetCheck, ResetReport, DownWake, DownCheck, Done
		};
		TWeakObjectPtr<UWorld> World;
		EStep Step = EStep::Enter;
		float StepSeconds = 0.f;
		int32 Checks = 0, Fails = 0, Same = 0, Compared = 0;
		int32 SpawnCountBefore = 0;
		TWeakObjectPtr<AGrimBossCreature> FirstBoss;
		bool bRequested = false;
		EStep AfterReport = EStep::Done;

		void Next(EStep InStep)
		{
			Step = InStep;
			StepSeconds = 0.f;
			bRequested = false;
		}

		void Check(bool bOk, const TCHAR* What, const FString& Detail = FString())
		{
			++Checks;
			Fails += bOk ? 0 : 1;
			UE_LOG(LogGrimBoss, Display, TEXT("BOSSTEST %s %s %s"), bOk ? TEXT("PASS") : TEXT("FAIL"), What, *Detail);
		}

		/** 판단을 멈추고 1.5 초 기다린 뒤 모두에게 묻고, 답이 다 오면 견준다. 끝났으면 true */
		bool Report(UWorld& W, const TArray<APlayerController*>& Players, const TCHAR* Label)
		{
			if (StepSeconds < 1.5f)
			{
				return false;
			}
			if (!bRequested)
			{
				bRequested = true;
				for (APlayerController* Player : Players)
				{
					UGrimBossReportComponent::Ensure(Player)->RequestReport();
				}
				return false;
			}
			for (APlayerController* Player : Players)
			{
				if (UGrimBossReportComponent::Ensure(Player)->LastReport.IsEmpty() && StepSeconds < 12.f)
				{
					return false;
				}
			}
			const FString Server = UGrimBossSubsystem::DescribeBoss(&W);
			bool bSame = true;
			for (APlayerController* Player : Players)
			{
				const FString& Answer = UGrimBossReportComponent::Ensure(Player)->LastReport;
				if (Answer != Server)
				{
					bSame = false;
					UE_LOG(LogGrimBoss, Warning, TEXT("BOSSTEST %s 다름 %s {%s}"), Label, *Player->GetName(), *Answer);
				}
			}
			++Compared;
			Same += bSame ? 1 : 0;
			UE_LOG(LogGrimBoss, Display, TEXT("BOSSTEST %s %s 사람 %d {%s}"), Label, bSame ? TEXT("같음") : TEXT("다름"), Players.Num(), *Server);
			return true;
		}

		bool Tick(float DeltaSeconds)
		{
			UWorld* W = World.Get();
			UGrimDungeonSubsystem* Dungeon = W ? W->GetSubsystem<UGrimDungeonSubsystem>() : nullptr;
			UGrimBossSubsystem* Bosses = W ? W->GetSubsystem<UGrimBossSubsystem>() : nullptr;
			if (!Dungeon || !Bosses)
			{
				return false;
			}
			StepSeconds += DeltaSeconds;
			if (StepSeconds > 60.f)
			{
				Check(false, TEXT("단계 시간"), FString::Printf(TEXT("단계 %d 에서 60 초 넘게 멈춤"), static_cast<int32>(Step)));
				Finish(false);
				return false;
			}
			const TArray<APlayerController*> Players = GetPlayers(W, {});
			AGrimBossCreature* Boss = Bosses->GetBoss();
			AGrimBossLair* Lair = Bosses->GetLair();
			AGrimBossChest* Chest = Bosses->GetChest();
			AGrimBossAIController* Brain = GetBrain(Boss);
			const FGrimBossRow* Row = Boss ? Boss->GetRow() : nullptr;
			APawn* Host = GetHostPawn(W);
			const FVector Forward = Row ? FRotator(0.f, Row->HomeYaw, 0.f).Vector() : FVector::ForwardVector;

			switch (Step)
			{
			case EStep::Enter:
				for (APlayerController* Player : Players)
				{
					UGrimBossReportComponent::Ensure(Player);
					Dungeon->Enter(Player, Dungeon->GetFirstDungeonId());
				}
				Next(EStep::WaitInside);
				break;
			case EStep::WaitInside:
			case EStep::WaitRespawn:
			{
				const bool bInside = !Players.ContainsByPredicate([Dungeon](const APlayerController* Player)
				{
					const AGrimDungeonTicket* Ticket = Dungeon->FindTicket(Player);
					return !(Ticket && Ticket->IsInside());
				});
				if (bInside && Boss && Lair && Brain && StepSeconds > 2.f)
				{
					Brain->SetHold(true);
					for (int32 Index = 0; Index < Players.Num(); ++Index)
					{
						Place(Players[Index]->GetPawn(), ArenaEntry(*Lair, Index), Boss->GetHome());
					}
					if (Step == EStep::WaitInside)
					{
						FirstBoss = Boss;
						Next(EStep::Asleep);
					}
					else
					{
						Check(Bosses->GetSpawnCount() == SpawnCountBefore + 1 && Boss != FirstBoss.Get(), TEXT("QA-DGN-026 다시 열면 새 보스"),
							FString::Printf(TEXT("놓은 횟수 %d → %d"), SpawnCountBefore, Bosses->GetSpawnCount()));
						Check(Boss->GetPhase() == EGrimBossPhase::Asleep && FMath::IsNearlyEqual(Boss->GetHealth(), Row->BaseHealth, 0.5f) && Chest && Chest->IsLocked(),
							TEXT("QA-DGN-026 잠듦 · 가득 찬 체력 · 잠긴 상자"), UGrimBossSubsystem::DescribeBoss(W));
						Next(EStep::RespawnReport);
					}
				}
				break;
			}
			case EStep::Asleep:
				if (StepSeconds > 1.f && Boss && Row && Host)
				{
					const float Before = Boss->GetHealth();
					Boss->DebugHit(100.f, Host, false);
					Check(Boss->GetPhase() == EGrimBossPhase::Asleep && FMath::IsNearlyEqual(Before, Row->BaseHealth, 0.5f) && FMath::IsNearlyEqual(Boss->GetHealth(), Before, 0.01f),
						TEXT("QA-DGN-028 잠든 동안 피해 없음"), FString::Printf(TEXT("체력 %.0f → %.0f"), Before, Boss->GetHealth()));
					Boss->ConsumeWakeHit(); // 시험이 친 것으로 깨지 않게
					Next(EStep::AsleepReport);
				}
				break;
			case EStep::AsleepReport:
				if (Report(*W, Players, TEXT("잠듦")))
				{
					// 호스트가 방 가운데로 → 깨어난다
					Brain->SetHold(false);
					Place(Host, Boss->GetHome() + Forward * (Row->WakeRadius - 300.f), Boss->GetHome());
					Next(EStep::Wake);
				}
				break;
			case EStep::Wake:
				if (Boss && Boss->GetPhase() != EGrimBossPhase::Asleep)
				{
					Brain->SetHold(true);
					const float Expected = Row->BaseHealth * FGrimBossMath::HealthScaleFor(Row->HealthScale, Players.Num());
					Check(true, TEXT("QA-DGN-028 방 가운데로 오면 깨어남"), FString::Printf(TEXT("%.1f 초"), StepSeconds));
					Check(Brain->GetWakePlayers() == Players.Num() && FMath::IsNearlyEqual(Boss->GetMaxHealth(), Expected, 0.5f) && FMath::IsNearlyEqual(Boss->GetHealth(), Expected, 0.5f),
						TEXT("QA-DGN-028 사람 수 체력"), FString::Printf(TEXT("사람 %d · 체력 %.0f/%.0f(기대 %.0f)"), Brain->GetWakePlayers(), Boss->GetHealth(), Boss->GetMaxHealth(), Expected));
					Boss->DebugHit(Boss->GetMaxHealth() * 0.45f, Host, false);
					Next(EStep::Enrage);
				}
				break;
			case EStep::Enrage:
				if (StepSeconds > 0.5f && StepSeconds - DeltaSeconds <= 0.5f)
				{
					Check(!Boss->IsEnraged(), TEXT("QA-DGN-029 반 위에서는 안 성남"), FString::Printf(TEXT("%.2f"), Boss->GetHealthRatio()));
					Boss->DebugHit(Boss->GetMaxHealth() * 0.1f, Host, false);
				}
				else if (StepSeconds > 1.2f)
				{
					Boss->DebugHit(Boss->GetMaxHealth() * 0.02f, Host, false);
					Check(Boss->IsEnraged() && Brain->GetEnrageCount() == 1, TEXT("QA-DGN-029 반 아래에서 한 번 성남"),
						FString::Printf(TEXT("%.2f 성난 횟수 %d"), Boss->GetHealthRatio(), Brain->GetEnrageCount()));
					Next(EStep::EnrageReport);
				}
				break;
			case EStep::EnrageReport:
				if (Report(*W, Players, TEXT("성남")))
				{
					Next(EStep::WeakSpot);
				}
				break;
			case EStep::WeakSpot:
			{
				// 몸 한 대(기준) → 지친 동안 뿔 · 몸 → 준비 동안 뿔 → 지친 동안 몸과 뿔 같은 프레임
				auto Loss = [Boss, Host](float Amount, bool bHorn) { const float Before = Boss->GetHealth(); Boss->DebugHit(Amount, Host, bHorn); return Before - Boss->GetHealth(); };
				Boss->SetPhase(EGrimBossPhase::Ready);
				const float Base = Loss(10.f, false);
				Boss->SetPhase(EGrimBossPhase::Tired);
				const float TiredHorn = Loss(10.f, true);
				const float TiredBody = Loss(10.f, false);
				Boss->SetPhase(EGrimBossPhase::Ready);
				const float ReadyHorn = Loss(10.f, true);
				Boss->SetPhase(EGrimBossPhase::Tired);
				const float BeforeBoth = Boss->GetHealth();
				Boss->DebugHit(10.f, Host, false);
				Boss->DebugHit(10.f, Host, true, false); // 같은 마법이 뿔에도
				const float Both = BeforeBoth - Boss->GetHealth();
				const float M = Row->WeakSpotMultiplier;
				const FString Detail = FString::Printf(TEXT("몸 %.1f · 지친 뿔 %.1f · 지친 몸 %.1f · 준비 뿔 %.1f · 지친 몸+뿔 %.1f"), Base, TiredHorn, TiredBody, ReadyHorn, Both);
				Check(Base > 0.f && FMath::IsNearlyEqual(TiredHorn, Base * M, 0.6f) && FMath::IsNearlyEqual(TiredBody, Base, 0.6f), TEXT("QA-DGN-029 지친 동안 뿔만 배"), Detail);
				Check(FMath::IsNearlyEqual(ReadyHorn, Base, 0.6f), TEXT("QA-DGN-029 안 지친 뿔은 그대로"), Detail);
				Check(FMath::IsNearlyEqual(Both, Base * M, 0.6f), TEXT("QA-DGN-029 한 마법이 몸 · 뿔 함께면 한 번"), Detail);
				Boss->SetPhase(EGrimBossPhase::Ready);
				Next(EStep::Kill);
				break;
			}
			case EStep::Kill:
				SpawnCountBefore = Bosses->GetSpawnCount();
				Boss->DebugKill(Host);
				Check(Boss->IsDead() && Boss->GetPhase() == EGrimBossPhase::Dead && Chest && !Chest->IsLocked(), TEXT("QA-DGN-021 쓰러뜨리면 상자가 풀림"), UGrimBossSubsystem::DescribeBoss(W));
				Next(EStep::KillReport);
				break;
			case EStep::KillReport:
				if (Report(*W, Players, TEXT("쓰러짐")))
				{
					Next(EStep::Rewards);
				}
				break;
			case EStep::Rewards:
			{
				const FGrimChestRow* ChestRow = Chest ? UGrimDungeonSubsystem::FindChest(Chest->GetChestId()) : nullptr;
				if (!ChestRow || ChestRow->FirstItems.IsEmpty() || ChestRow->Items.IsEmpty())
				{
					Check(false, TEXT("QA-DGN-021 상자 표"), Chest ? Chest->GetChestId().ToString() : TEXT("상자 없음"));
					Next(EStep::StayInside);
					break;
				}
				const FName Book = ChestRow->FirstItems[0].ItemId;
				const FName Stone = ChestRow->Items[0].ItemId;
				const FVector ChestLocation = Chest->GetActorLocation();
				const FVector Toward = (Lair->GetActorLocation() - ChestLocation).GetSafeNormal2D();
				for (int32 Index = 0; Index < Players.Num(); ++Index)
				{
					APawn* Pawn = Players[Index]->GetPawn();
					const UGrimInventoryComponent* Bag = UGrimInventoryComponent::FindForActor(Pawn);
					UGrimDungeonRewardComponent* Rewards = UGrimDungeonRewardComponent::Ensure(Pawn->GetPlayerState());
					if (!Bag || !Rewards)
					{
						Check(false, TEXT("QA-DGN-021 가방 · 기록"), Pawn->GetName());
						continue;
					}
					Place(Pawn, ChestLocation + Toward * 130.f, ChestLocation);
					const int32 Books0 = Bag->CountOf(Book), Stones0 = Bag->CountOf(Stone);
					const bool bFirst = Chest->Interact(Pawn, 0);
					const int32 Books1 = Bag->CountOf(Book), Stones1 = Bag->CountOf(Stone);
					const bool bAgain = Chest->Interact(Pawn, 0);
					const int32 Books2 = Bag->CountOf(Book), Stones2 = Bag->CountOf(Stone);
					// 다음 날
					if (int32* Day = Rewards->OpenedDays.Find(Chest->GetChestId()))
					{
						*Day -= FMath::Max(1, ChestRow->ResetDays);
					}
					const bool bNextDay = Chest->Interact(Pawn, 0);
					const int32 Books3 = Bag->CountOf(Book), Stones3 = Bag->CountOf(Stone);
					const FString Detail = FString::Printf(TEXT("%s 책 %d→%d→%d→%d 돌 %d→%d→%d→%d"), *Pawn->GetName(), Books0, Books1, Books2, Books3, Stones0, Stones1, Stones2, Stones3);
					Check(bFirst && Books1 == Books0 + 1 && Stones1 > Stones0, TEXT("QA-DGN-021 처음 열면 쿠라 책 + 각인석"), Detail);
					Check(!bAgain && Books2 == Books1 && Stones2 == Stones1, TEXT("QA-DGN-021 같은 날 다시 열면 없음"), Detail);
					Check(bNextDay && Books3 == Books2 && Stones3 > Stones2, TEXT("QA-DGN-021 다음 날은 각인석만"), Detail);
				}
				Next(EStep::StayInside);
				break;
			}
			case EStep::StayInside:
				// 이긴 뒤 안에 남아 있으면(시체가 사라진 뒤에도) 다시 안 나온다
				if (StepSeconds > 8.f)
				{
					Check(!UGrimBossSubsystem::FindBoss(W) && Bosses->GetSpawnCount() == SpawnCountBefore, TEXT("QA-DGN-026 이긴 뒤 안에 남으면 다시 안 나옴"), UGrimBossSubsystem::DescribeBoss(W));
					for (APlayerController* Player : Players)
					{
						Dungeon->Leave(Player);
					}
					Next(EStep::Leave);
				}
				break;
			case EStep::Leave:
				if (Dungeon->NumTickets() == 0)
				{
					Dungeon->Close();
					Next(EStep::WaitClosed);
				}
				break;
			case EStep::WaitClosed:
				if (StepSeconds > 2.f)
				{
					Check(!Lair && !Chest && Dungeon->IsLevelGone(), TEXT("QA-DGN-026 닫으면 보스 자리 · 상자가 치워짐"));
					Next(EStep::Reenter);
				}
				break;
			case EStep::Reenter:
				for (APlayerController* Player : Players)
				{
					Dungeon->Enter(Player, Dungeon->GetFirstDungeonId());
				}
				Next(EStep::WaitRespawn);
				break;
			case EStep::RespawnReport:
				if (Report(*W, Players, TEXT("다시 열림")))
				{
					Brain->SetHold(false);
					Place(Host, Boss->GetHome() + Forward * (Row->WakeRadius - 300.f), Boss->GetHome());
					Next(EStep::ResetWake);
				}
				break;
			case EStep::ResetWake:
			case EStep::DownWake:
				if (Boss && Boss->GetPhase() != EGrimBossPhase::Asleep && Boss->GetPhase() != EGrimBossPhase::Waking)
				{
					Boss->DebugHit(Boss->GetMaxHealth() * 0.3f, Host, false);
					if (Step == EStep::ResetWake)
					{
						// 모두 방 밖(유적 방)으로
						for (int32 Index = 0; Index < Players.Num(); ++Index)
						{
							Place(Players[Index]->GetPawn(), Lair->GetRoomGate() - FVector(250.f, 150.f * Index, 0.f), Lair->GetRoomGate());
						}
						Next(EStep::ResetOut);
					}
					else
					{
						// 모두 쓰러짐(쓰러짐 표지)
						for (APlayerController* Player : Players)
						{
							if (UAbilitySystemComponent* ASC = UGrimSpellAbility::FindTargetASC(Player->GetPawn()))
							{
								ASC->AddLooseGameplayTag(GrimSurvivalTags::Status_Downed);
							}
						}
						Next(EStep::DownCheck);
					}
				}
				break;
			case EStep::ResetOut:
				if (StepSeconds > Row->ResetSeconds + 2.f)
				{
					Next(EStep::ResetCheck);
				}
				break;
			case EStep::ResetCheck:
			case EStep::DownCheck:
			{
				if (Step == EStep::DownCheck && StepSeconds < Row->ResetSeconds + 2.f)
				{
					break;
				}
				const float Away = FVector::Dist2D(Boss->GetActorLocation(), Boss->GetHome());
				const bool bOk = Boss->GetPhase() == EGrimBossPhase::Asleep && FMath::IsNearlyEqual(Boss->GetHealth(), Row->BaseHealth, 0.5f)
					&& FMath::IsNearlyEqual(Boss->GetMaxHealth(), Row->BaseHealth, 0.5f) && !Boss->IsEnraged() && Away < 60.f;
				const FString Detail = FString::Printf(TEXT("집에서 %.0f cm %s"), Away, *UGrimBossSubsystem::DescribeBoss(W));
				if (Step == EStep::ResetCheck)
				{
					Check(bOk, TEXT("QA-DGN-022 모두 나가면 처음으로"), Detail);
					Brain->SetHold(true);
					Next(EStep::ResetReport);
				}
				else
				{
					Check(bOk, TEXT("QA-DGN-022 모두 쓰러지면 처음으로"), Detail);
					for (APlayerController* Player : Players)
					{
						if (UAbilitySystemComponent* ASC = UGrimSpellAbility::FindTargetASC(Player->GetPawn()))
						{
							ASC->RemoveLooseGameplayTag(GrimSurvivalTags::Status_Downed);
						}
					}
					Next(EStep::Done);
				}
				break;
			}
			case EStep::ResetReport:
				if (Report(*W, Players, TEXT("되돌아감")))
				{
					Brain->SetHold(false);
					Place(Host, Boss->GetHome() + Forward * (Row->WakeRadius - 300.f), Boss->GetHome());
					Next(EStep::DownWake);
				}
				break;
			default:
				Finish(true);
				return false;
			}
			return true;
		}

		void Finish(bool bDone) const
		{
			UE_LOG(LogGrimBoss, Display, TEXT("BOSSTEST_RESULT done=%d fail=%d checks=%d same=%d/%d"), bDone ? 1 : 0, Fails, Checks, Same, Compared);
		}
	};

	AGrimBossCreature* ServerBoss(UWorld* World)
	{
		const UGrimBossSubsystem* Bosses = World ? World->GetSubsystem<UGrimBossSubsystem>() : nullptr;
		AGrimBossCreature* Boss = Bosses ? Bosses->GetBoss() : nullptr;
		if (!Boss)
		{
			UE_LOG(LogGrimBoss, Warning, TEXT("보스가 없다(던전 안에서, 서버에서)"));
		}
		return Boss;
	}

	FAutoConsoleCommandWithWorldAndArgs GGoCommand(
		TEXT("Grim.Boss.Go"), TEXT("서버: 보스 방 문 앞으로(던전이 열려 있어야). [all|host|guests]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const UGrimBossSubsystem* Bosses = World->GetSubsystem<UGrimBossSubsystem>();
			const AGrimBossLair* Lair = Bosses ? Bosses->GetLair() : nullptr;
			if (!Lair)
			{
				UE_LOG(LogGrimBoss, Warning, TEXT("Grim.Boss.Go: 보스 자리가 없다 — 먼저 던전에 들어간다(Grim.Dungeon.Enter)"));
				return;
			}
			const TArray<APlayerController*> Players = GetPlayers(World, Args);
			for (int32 Index = 0; Index < Players.Num(); ++Index)
			{
				Place(Players[Index]->GetPawn(), ArenaEntry(*Lair, Index), Lair->GetActorLocation());
			}
		}));

	// 화면 확인: 임시 방 자동 노출을 바꿔 본다(이 컴퓨터만). 표의 ArenaMinExposure · ArenaMaxExposure 를 고르는 데 쓴다
	FAutoConsoleCommandWithWorldAndArgs GExposureCommand(TEXT("Grim.Boss.Exposure"), TEXT("임시 방 자동 노출 <하한 EV> [상한 EV — 없으면 하한과 같게(고정)]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const UGrimBossSubsystem* Bosses = World->GetSubsystem<UGrimBossSubsystem>();
			AGrimBossLair* Lair = Bosses ? Bosses->GetLair() : nullptr;
			if (!Lair || Args.Num() < 1)
			{
				return;
			}
			const float MinEV = FCString::Atof(*Args[0]);
			const float MaxEV = Args.Num() > 1 ? FCString::Atof(*Args[1]) : MinEV;
			Lair->SetArenaExposure(MinEV, MaxEV);
			UE_LOG(LogGrimBoss, Display, TEXT("Grim.Boss.Exposure %.2f ~ %.2f"), MinEV, MaxEV);
		}));

	FAutoConsoleCommandWithWorldAndArgs GWakeCommand(TEXT("Grim.Boss.Wake"), TEXT("서버: 보스를 깨운다"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (AGrimBossAIController* Brain = GetBrain(ServerBoss(World)))
			{
				Brain->ForceWake();
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs GTireCommand(TEXT("Grim.Boss.Tire"), TEXT("서버: 보스를 지친 상태로(약한 곳)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (AGrimBossAIController* Brain = GetBrain(ServerBoss(World)))
			{
				Brain->ForceTired();
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs GResetCommand(TEXT("Grim.Boss.Reset"), TEXT("서버: 보스를 처음으로(집 · 가득 찬 체력 · 잠듦)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (AGrimBossAIController* Brain = GetBrain(ServerBoss(World)))
			{
				Brain->ResetToSleep();
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs GRespawnCommand(TEXT("Grim.Boss.Respawn"), TEXT("서버: 보스를 지우고 잠든 보스를 새로 놓는다(쓰러진 뒤에도 — 자동 플레이테스트) [here [보스]] — here 는 호스트 앞 15 m, 호스트를 바라보게"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			UGrimBossSubsystem* Bosses = World ? World->GetSubsystem<UGrimBossSubsystem>() : nullptr;
			if (!Bosses)
			{
				return;
			}
			const APawn* Host = GetHostPawn(World);
			if (Args.Num() > 0 && Args[0] == TEXT("here") && Host)
			{
				const FVector Forward = Host->GetActorForwardVector().GetSafeNormal2D();
				FVector At = Host->GetActorLocation() + Forward * 1500.f;
				// 발밑 땅 — 위에서 아래로
				FHitResult Hit;
				if (World->LineTraceSingleByChannel(Hit, At + FVector(0.f, 0.f, 2000.f), At - FVector(0.f, 0.f, 4000.f), ECC_WorldStatic))
				{
					At = Hit.ImpactPoint;
				}
				Bosses->RespawnBoss(Args.Num() > 1 ? FName(*Args[1]) : FName(TEXT("RuinGuardian")), &At, (-Forward).Rotation().Yaw);
				return;
			}
			Bosses->RespawnBoss();
		}));

	FAutoConsoleCommandWithWorldAndArgs GHoldCommand(TEXT("Grim.Boss.Hold"), TEXT("서버: 보스 판단을 멈춘다 <0|1>"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (AGrimBossAIController* Brain = GetBrain(ServerBoss(World)))
			{
				Brain->SetHold(Args.Num() == 0 || FCString::Atoi(*Args[0]) != 0);
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs GKillCommand(TEXT("Grim.Boss.Kill"), TEXT("서버: 보스를 쓰러뜨린다(호스트가 친 것으로)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (AGrimBossCreature* Boss = ServerBoss(World))
			{
				Boss->DebugKill(GetHostPawn(World));
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs GDamageCommand(TEXT("Grim.Boss.Damage"), TEXT("서버: 호스트가 친 것으로 피해 <양> [horn]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (AGrimBossCreature* Boss = ServerBoss(World))
			{
				const float Before = Boss->GetHealth();
				Boss->DebugHit(Args.Num() > 0 ? FCString::Atof(*Args[0]) : 10.f, GetHostPawn(World), Args.Contains(TEXT("horn")));
				UE_LOG(LogGrimBoss, Display, TEXT("Grim.Boss.Damage 체력 %.1f → %.1f(상태 %d)"), Before, Boss->GetHealth(), static_cast<int32>(Boss->GetPhase()));
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs GAttackCommand(TEXT("Grim.Boss.Attack"), TEXT("서버: 깨어 있는 보스가 표의 공격 하나를 지금 <번호|이름>"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			AGrimBossCreature* Boss = ServerBoss(World);
			const FGrimBossRow* Row = Boss ? Boss->GetRow() : nullptr;
			AGrimBossAIController* Brain = GetBrain(Boss);
			if (!Row || !Brain || Args.Num() == 0)
			{
				return;
			}
			int32 Index = Row->Attacks.IndexOfByPredicate([&Args](const FGrimBossAttack& Attack) { return Attack.Name.ToString().Equals(Args[0], ESearchCase::IgnoreCase); });
			if (Index == INDEX_NONE && Args[0].IsNumeric())
			{
				Index = FCString::Atoi(*Args[0]);
			}
			Brain->ForceAttack(Index);
		}));

	// 화면 확인: 보스 둘레의 자리에서 보스를 보는 고정 카메라(Grim.Cam).
	// 거리 · 보스 앞에서 돈 각 · 높이 [바라볼 곳=150] [FOV=60] [앞으로=0]. 바라볼 곳이 horn 이면 뿔을 보고 높이도 뿔에서 잰다, 숫자면 발에서의 높이.
	// 앞으로 = 보스가 보는 쪽으로 그만큼 옮긴 자리를 본다(돌진 길 가운데)
	FAutoConsoleCommandWithWorldAndArgs GCamCommand(TEXT("Grim.Boss.Cam"), TEXT("보스를 보는 고정 카메라 <거리> <앞에서 돈 각> <높이> [바라볼 곳=150|horn] [FOV=60] [앞으로=0]. 인자 없으면 끔"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const AGrimBossCreature* Boss = UGrimBossSubsystem::FindBoss(World);
			if (!Boss || Args.Num() < 3)
			{
				GEngine->Exec(World, TEXT("Grim.Cam"));
				return;
			}
			const float Distance = FCString::Atof(*Args[0]);
			const float Around = FCString::Atof(*Args[1]);
			const float Height = FCString::Atof(*Args[2]);
			const bool bHorn = Args.Num() > 3 && Args[3].Equals(TEXT("horn"), ESearchCase::IgnoreCase);
			const float LookZ = Args.Num() > 3 && !bHorn ? FCString::Atof(*Args[3]) : 150.f;
			const float Fov = Args.Num() > 4 ? FCString::Atof(*Args[4]) : 60.f;
			const float Ahead = Args.Num() > 5 ? FCString::Atof(*Args[5]) : 0.f;
			const float Yaw = Boss->GetActorRotation().Yaw;
			const FVector Feet = Boss->GetActorLocation() - FVector(0.f, 0.f, Boss->GetCapsuleComponent()->GetScaledCapsuleHalfHeight())
				+ FRotator(0.f, Yaw, 0.f).Vector() * Ahead;
			const FVector Look = bHorn ? Boss->GetHornLocation() : Feet + FVector(0.f, 0.f, LookZ);
			const FVector Base = bHorn ? Look : Feet;
			const FVector Eye = Base + FRotator(0.f, Yaw + Around, 0.f).Vector() * Distance + FVector(0.f, 0.f, Height);
			const FRotator View = (Look - Eye).Rotation();
			GEngine->Exec(World, *FString::Printf(TEXT("Grim.Cam %.0f %.0f %.0f %.1f %.1f %.0f"), Eye.X, Eye.Y, Eye.Z, View.Pitch, View.Yaw, Fov));
		}));

	FAutoConsoleCommandWithWorldAndArgs GDumpCommand(TEXT("Grim.Boss.Dump"), TEXT("이 컴퓨터가 보는 보스 · 상자"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			FString Extra;
			if (const AGrimBossCreature* Boss = UGrimBossSubsystem::FindBoss(World))
			{
				Extra = FString::Printf(TEXT(" 자리 %s 집 %s 뿔 %s 지난 %.1f 초 공격 %d"), *Boss->GetActorLocation().ToCompactString(), *Boss->GetHome().ToCompactString(),
					*Boss->GetHornLocation().ToCompactString(), Boss->GetPhaseElapsed(), Boss->GetAttackIndex());
				if (const AGrimBossAIController* Brain = GetBrain(Boss))
				{
					Extra += FString::Printf(TEXT(" 공격 수 %d 사람 %d 빈 %.1f 초 약한 곳 +%.1f/-%.1f"), Brain->GetAttackCount(), Brain->GetWakePlayers(), Brain->GetEmptySeconds(),
						Boss->GetTotalBonus(), Boss->GetTotalRefund());
				}
			}
			if (const APlayerController* Local = GEngine->GetFirstLocalPlayerController(World); Local && Local->GetPawn())
			{
				if (const AGrimBossCreature* Seen = UGrimBossSubsystem::FindBoss(World))
				{
					Extra += FString::Printf(TEXT(" 내 폰 %s 보스까지 %.0f cm"), *Local->GetPawn()->GetActorLocation().ToCompactString(),
						FVector::Dist2D(Local->GetPawn()->GetActorLocation(), Seen->GetActorLocation()));
				}
			}
			UE_LOG(LogGrimBoss, Display, TEXT("[BossDump] %s {%s}%s"), World->GetNetMode() == NM_Client ? TEXT("Client") : TEXT("Server"), *UGrimBossSubsystem::DescribeBoss(World), *Extra);
		}));

	FAutoConsoleCommandWithWorldAndArgs GTestCommand(TEXT("Grim.Boss.Test"), TEXT("서버: 보스 두 사람 점검(BOSSTEST_RESULT)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const TSharedRef<FTest> Test = MakeShared<FTest>();
			Test->World = World;
			FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Test](float DeltaSeconds) { return Test->Tick(DeltaSeconds); }));
		}));
}

#endif
