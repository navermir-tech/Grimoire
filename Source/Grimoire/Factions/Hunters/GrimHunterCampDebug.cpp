// 사냥꾼 야영지 콘솔(개발 빌드, M6 갈래 Q) — docs/systems/hunters 「야영지」, 2인 확인 Scripts/Factions/net_check_hunters.ps1 이 쓴다.
//   Grim.Hunters.Camp.Dump                     — [CampDump] 야영지마다 폄 · 잡힘 · 산 사냥꾼 · 가장 가까운 사람
//   Grim.Hunters.Camp.Go <이름> [남쪽 m=0] [all] — 서버: 첫 플레이어(all 이면 모두)를 그 야영지 가운데(에서 남쪽으로)로 옮긴다
//   Grim.Hunters.Camp.Update                   — 서버: 지금 한 번 살핀다(펴기 · 접기 · 다시 나옴)
//   Grim.Hunters.Camp.Unfold <이름> / Fold <이름> — 서버: 지금 펴거나 접는다(잡힘 기록은 지움 / 그대로)
//   Grim.Hunters.Camp.Kill <이름> [플레이어 번호=0] — 서버: 그 야영지 사냥꾼 모두에게 큰 피해(그 플레이어가 친 것으로) — 대장이 부른 부하는 한 번 더
//   Grim.Hunters.Camp.Reset [이름]              — 서버: 다 잡힘 기록을 지운다(없으면 모두)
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
static FAutoConsoleCommand GGrimHunterCampReset(TEXT("Grim.Hunters.Camp.Reset"), TEXT("[이름] — 다 잡힘 기록을 지운다"),
	FConsoleCommandWithArgsDelegate::CreateStatic(&GrimHunterCampDebugLocal::Reset));

#endif
