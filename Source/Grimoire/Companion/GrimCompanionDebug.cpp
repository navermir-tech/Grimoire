// 젬냥 동행 콘솔 명령(docs/dev/cheats 「젬냥」 · 2인 점검 Scripts/Companion/net_check_gemew.ps1).
// 서버 명령은 이 프로세스의 서버 월드에서, Act 는 로컬 플레이어의 요청 RPC 로(클라이언트에서도 같은 길 — 바꾸는 것은 서버).

#include "Companion/GrimCompanionComponent.h"
#include "Companion/GrimCompanionSettings.h"
#include "Companion/GrimGemew.h"
#include "Core/GrimInteractable.h"
#include "Core/GrimElementalTypes.h"
#include "Core/GrimGameplayTags.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "HAL/IConsoleManager.h"
#include "Items/GrimInventoryComponent.h"

#if !UE_BUILD_SHIPPING

namespace GrimCompanionDebugLocal
{
	const TCHAR* RoleName(const UWorld* World)
	{
		return World->GetNetMode() == NM_Client ? TEXT("Client") : TEXT("Server");
	}

	void ForGameWorlds(TFunctionRef<void(UWorld*)> Fn)
	{
		if (!GEngine)
		{
			return;
		}
		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			if (UWorld* World = Context.World(); World && World->IsGameWorld())
			{
				Fn(World);
			}
		}
	}

	/** 서버 월드의 플레이어 동행 컴포넌트 — Who: All(기본) · Host · Client(원격 첫 사람) */
	TArray<UGrimCompanionComponent*> ServerCompanions(UWorld* World, const FString& Who)
	{
		TArray<UGrimCompanionComponent*> Out;
		if (World->GetNetMode() == NM_Client)
		{
			return Out;
		}
		for (TActorIterator<APlayerState> It(World); It; ++It)
		{
			const APlayerController* Controller = It->GetPlayerController();
			const bool bHost = Controller && Controller->IsLocalController();
			if ((Who.Equals(TEXT("Host"), ESearchCase::IgnoreCase) && !bHost) || (Who.Equals(TEXT("Client"), ESearchCase::IgnoreCase) && bHost))
			{
				continue;
			}
			if (UGrimCompanionComponent* Companion = It->FindComponentByClass<UGrimCompanionComponent>())
			{
				Out.Add(Companion);
				if (Who.Equals(TEXT("Client"), ESearchCase::IgnoreCase))
				{
					break;
				}
			}
		}
		return Out;
	}

	FString ArgOr(const TArray<FString>& Args, int32 Index, const TCHAR* Default)
	{
		return Args.IsValidIndex(Index) ? Args[Index] : FString(Default);
	}

	void Meet(const TArray<FString>& Args)
	{
		const bool bFollow = ArgOr(Args, 0, TEXT("Follow")).Equals(TEXT("Follow"), ESearchCase::IgnoreCase);
		const FString Who = ArgOr(Args, 1, TEXT("All"));
		ForGameWorlds([&](UWorld* World)
		{
			for (UGrimCompanionComponent* Companion : ServerCompanions(World, Who))
			{
				Companion->ServerMeet(bFollow);
			}
		});
	}

	void ForGemews(const FString& Who, TFunctionRef<void(AGrimGemew*)> Fn)
	{
		ForGameWorlds([&](UWorld* World)
		{
			for (UGrimCompanionComponent* Companion : ServerCompanions(World, Who))
			{
				if (AGrimGemew* Gemew = Companion->GetGemew())
				{
					Fn(Gemew);
				}
			}
		});
	}

	void Act(const TArray<FString>& Args)
	{
		if (Args.IsEmpty())
		{
			UE_LOG(LogGrimCompanion, Warning, TEXT("사용: Grim.Gemew.Act <Wait|Follow|Pet|Interact|Feed <아이템>|Name <이름>>"));
			return;
		}
		const FString Verb = Args[0];
		const FString Rest = Args.Num() > 1 ? FString::Join(TArrayView<const FString>(Args).RightChop(1), TEXT(" ")) : FString();
		ForGameWorlds([&](UWorld* World)
		{
			APlayerController* Controller = World->GetFirstPlayerController();
			UGrimCompanionComponent* Companion = Controller ? UGrimCompanionComponent::FindForActor(Controller) : nullptr;
			if (Verb.Equals(TEXT("Interact"), ESearchCase::IgnoreCase))
			{
				// F 와 같은 길: 이 기기에서 가장 가까운 대상을 고르고 가방 컴포넌트의 서버 RPC 로
				APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
				const UGrimInteractableSubsystem* Interactables = World->GetSubsystem<UGrimInteractableSubsystem>();
				UGrimInventoryComponent* Bag = Controller ? UGrimInventoryComponent::FindForActor(Controller->PlayerState) : nullptr;
				FGrimInteractionOffer Offer;
				UObject* Target = Interactables && Pawn ? Interactables->FindBest(Pawn, Offer) : nullptr;
				UE_LOG(LogGrimCompanion, Display, TEXT("[%s] Grim.Gemew.Act Interact → %s(%s)"), RoleName(World), *GetNameSafe(Target), *Offer.Prompt.ToString());
				if (Bag && Cast<AActor>(Target))
				{
					Bag->Server_Interact(Cast<AActor>(Target), Offer.Token);
				}
				return;
			}
			if (!Companion)
			{
				return;
			}
			if (Verb.Equals(TEXT("Feed"), ESearchCase::IgnoreCase))
			{
				Companion->Server_Feed(FName(*Rest));
			}
			else if (Verb.Equals(TEXT("Name"), ESearchCase::IgnoreCase))
			{
				Companion->Server_SetName(Rest);
			}
			else
			{
				Companion->Server_Command(FName(*Verb));
			}
			UE_LOG(LogGrimCompanion, Display, TEXT("[%s] Grim.Gemew.Act %s %s"), RoleName(World), *Verb, *Rest);
		});
	}

	void Dump(const TArray<FString>& Args)
	{
		ForGameWorlds([&](UWorld* World)
		{
			int32 Count = 0;
			for (TActorIterator<AGrimGemew> It(World); It; ++It)
			{
				++Count;
				UE_LOG(LogGrimCompanion, Display, TEXT("[%s] %s"), RoleName(World), World->GetNetMode() == NM_Client ? *It->DescribeLocal() : *It->DescribeServer());
				if (World->GetNetMode() != NM_Client)
				{
					UE_LOG(LogGrimCompanion, Display, TEXT("[%s]   local %s"), RoleName(World), *It->DescribeLocal());
				}
			}
			if (APlayerController* Controller = World->GetFirstPlayerController())
			{
				if (const UGrimCompanionComponent* Companion = UGrimCompanionComponent::FindForActor(Controller))
				{
					UE_LOG(LogGrimCompanion, Display, TEXT("[%s] gemew-local count=%d subtitles=%d blocked=%d last=「%s」 met=%d"), RoleName(World), Count,
						Companion->GetSubtitleCount(), Companion->GetBlockedLineCount(), *Companion->GetLastSubtitle(), Companion->GetRecord().bMet ? 1 : 0);
				}
				else
				{
					UE_LOG(LogGrimCompanion, Display, TEXT("[%s] gemew-local count=%d (동행 컴포넌트 없음)"), RoleName(World), Count);
				}
			}
		});
	}

	/** 서버: 플레이어를 어느 젬냥 곁으로 — <Host|Client> <HostGemew|ClientGemew> [거리] */
	void MovePlayer(const TArray<FString>& Args)
	{
		const FString Who = ArgOr(Args, 0, TEXT("Client"));
		const FString To = ArgOr(Args, 1, TEXT("HostGemew"));
		const float Distance = Args.IsValidIndex(2) ? FCString::Atof(*Args[2]) : 120.f;
		ForGameWorlds([&](UWorld* World)
		{
			TArray<UGrimCompanionComponent*> Movers = ServerCompanions(World, Who);
			TArray<UGrimCompanionComponent*> Targets = ServerCompanions(World, To.StartsWith(TEXT("Host"), ESearchCase::IgnoreCase) ? TEXT("Host") : TEXT("Client"));
			AGrimGemew* Gemew = Targets.IsEmpty() ? nullptr : Targets[0]->GetGemew();
			APawn* Pawn = Movers.IsEmpty() ? nullptr : Movers[0]->GetPawn();
			if (Gemew && Pawn)
			{
				const FVector Spot = Gemew->GetActorLocation() + Gemew->GetActorForwardVector() * Distance + FVector(0.f, 0.f, 70.f);
				Pawn->TeleportTo(Spot, (Gemew->GetActorLocation() - Spot).Rotation(), false, true);
				UE_LOG(LogGrimCompanion, Display, TEXT("[Server] Grim.Gemew.MovePlayer %s → %s 의 젬냥 %.0f cm"), *GetNameSafe(Pawn), *GetNameSafe(Gemew->GetOwnerPlayerState()), Distance);
			}
		});
	}

	FAutoConsoleCommand GMeet(TEXT("Grim.Gemew.Meet"), TEXT("서버: 젬냥을 만난다. [Follow(기본)|Night] [All|Host|Client]"), FConsoleCommandWithArgsDelegate::CreateStatic(&Meet));
	FAutoConsoleCommand GAct(TEXT("Grim.Gemew.Act"), TEXT("로컬 플레이어 요청: Wait · Follow · Pet · Interact(F 와 같은 길) · Feed <아이템> · Name <이름>"), FConsoleCommandWithArgsDelegate::CreateStatic(&Act));
	FAutoConsoleCommand GDump(TEXT("Grim.Gemew.Dump"), TEXT("이 프로세스의 젬냥(서버 = 상태 · 기분 · 선물 수, 클라이언트 = 복제된 값 · 애님) · 자막 수"), FConsoleCommandWithArgsDelegate::CreateStatic(&Dump));
	FAutoConsoleCommand GMovePlayer(TEXT("Grim.Gemew.MovePlayer"), TEXT("서버: <Host|Client> 플레이어를 <HostGemew|ClientGemew> 앞에 [거리cm]"), FConsoleCommandWithArgsDelegate::CreateStatic(&MovePlayer));

	FAutoConsoleCommand GGift(TEXT("Grim.Gemew.Gift"), TEXT("서버: 지금 선물 하나 [All|Host|Client]"), FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		ForGemews(ArgOr(Args, 0, TEXT("All")), [](AGrimGemew* Gemew) { Gemew->ServerForceGift(); });
	}));
	FAutoConsoleCommand GSay(TEXT("Grim.Gemew.Say"), TEXT("서버: 갈래 하나를 말한다(쉬는 시간 무시) <갈래> [All|Host|Client]"), FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		const FName Branch(*ArgOr(Args, 0, TEXT("Gift")));
		ForGemews(ArgOr(Args, 1, TEXT("All")), [Branch](AGrimGemew* Gemew) { Gemew->ServerSpeak(Branch, true); });
	}));
	FAutoConsoleCommand GMood(TEXT("Grim.Gemew.Mood"), TEXT("서버: 기분 사건 <GemewMood.csv 행> [All|Host|Client]"), FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		const FName Event(*ArgOr(Args, 0, TEXT("Pet")));
		ForGemews(ArgOr(Args, 1, TEXT("All")), [Event](AGrimGemew* Gemew) { Gemew->ServerMoodEvent(Event); });
	}));
	FAutoConsoleCommand GEmote(TEXT("Grim.Gemew.Emote"), TEXT("서버: 몸짓 <Greet|Startle|Alert|Sulk|Shake|Purr> [All|Host|Client]"), FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		const FString Name = ArgOr(Args, 0, TEXT("Greet"));
		EGrimGemewEmote Emote = EGrimGemewEmote::Greet;
		if (const UEnum* Enum = StaticEnum<EGrimGemewEmote>())
		{
			const int64 Value = Enum->GetValueByNameString(Name);
			Emote = Value == INDEX_NONE ? Emote : static_cast<EGrimGemewEmote>(Value);
		}
		ForGemews(ArgOr(Args, 1, TEXT("All")), [Emote](AGrimGemew* Gemew) { Gemew->ServerEmote(Emote); });
	}));
	FAutoConsoleCommand GWet(TEXT("Grim.Gemew.Wet"), TEXT("서버: 물 자극(아쿠엘을 맞은 것처럼) [All|Host|Client]"), FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		ForGemews(ArgOr(Args, 0, TEXT("All")), [](AGrimGemew* Gemew)
		{
			FGrimElementalStimulus Stimulus;
			Stimulus.Element = GrimTags::Element_Water;
			Gemew->ApplyElementalStimulus(Stimulus, nullptr);
		});
	}));
	FAutoConsoleCommand GTeleport(TEXT("Grim.Gemew.Teleport"), TEXT("서버: 젬냥을 주인 곁으로 [All|Host|Client]"), FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		ForGemews(ArgOr(Args, 0, TEXT("All")), [](AGrimGemew* Gemew) { Gemew->ServerTeleportToOwner(); });
	}));
	FAutoConsoleCommand GReload(TEXT("Grim.Gemew.Reload"), TEXT("젬냥 표(대사 · 선물 · 기분 사건) 다시 읽기 + 검사"), FConsoleCommandDelegate::CreateLambda([]()
	{
		UGrimCompanionSettings::ReloadTables();
		const TArray<FString> Problems = UGrimCompanionSettings::ValidateTables();
		UE_LOG(LogGrimCompanion, Display, TEXT("젬냥 표 다시 읽음 — 문제 %d"), Problems.Num());
		for (const FString& Problem : Problems)
		{
			UE_LOG(LogGrimCompanion, Warning, TEXT("  %s"), *Problem);
		}
	}));
}

#endif
