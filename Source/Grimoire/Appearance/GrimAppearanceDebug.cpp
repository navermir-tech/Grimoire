// 외형 디버그 콘솔 명령 — 헤드리스 리슨 서버 + 클라이언트로 외형 복제를 확인할 때 쓴다(Scripts/Character/net_check_appearance.ps1).
// 지연은 Grim.At <초> <명령> 으로 준다(docs/dev/cheats). 이 프로세스의 모든 게임 월드에 적용한다.

#include "Appearance/GrimAppearanceComponent.h"
#include "Appearance/GrimAppearanceDummy.h"
#include "Appearance/GrimAppearanceSettings.h"
#include "Appearance/GrimCharacterCreatorWidget.h"
#include "Appearance/GrimPlayerAppearanceComponent.h"
#include "Animation/AnimationAsset.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "HAL/IConsoleManager.h"
#include "MagicFX/GrimGrimoireBook.h"

#if !UE_BUILD_SHIPPING

namespace GrimAppearanceDebugLocal // 유니티 빌드에서 이름이 부딪히지 않게
{
	TAutoConsoleVariable<int32> CVarForceBody(TEXT("Grim.Appearance.Body"), -1, TEXT("Grim.Appearance.Turn · Randomize 가 만드는 사람의 체형. -1 = 씨앗대로, 0 = A, 1 = B"));

	void ForceBody(FGrimAppearance& Appearance)
	{
		const int32 Body = CVarForceBody.GetValueOnGameThread();
		Appearance.BodyType = Body >= 0 ? static_cast<uint8>(FMath::Min(Body, 1)) : Appearance.BodyType;
	}

	const TCHAR* NetModeName(const UWorld* World)
	{
		switch (World->GetNetMode())
		{
		case NM_Client: return TEXT("Client");
		case NM_ListenServer: return TEXT("ListenServer");
		case NM_DedicatedServer: return TEXT("DedicatedServer");
		default: return TEXT("Standalone");
		}
	}

	void ForGameWorlds(TFunctionRef<void(UWorld*)> Fn)
	{
		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			UWorld* World = Context.World();
			if (World && World->IsGameWorld())
			{
				Fn(World);
			}
		}
	}

	/** 덤프 한 줄의 열쇠 — 서버 · 클라이언트에서 같은 사람을 같은 이름으로(액터 이름은 기기마다 다르다) */
	FString DescribeOwner(const UGrimAppearanceComponent* Component)
	{
		const AActor* Owner = Component->GetOwner();
		if (const APawn* Pawn = Cast<APawn>(Owner))
		{
			if (const APlayerState* PlayerState = Pawn->GetPlayerState())
			{
				return FString::Printf(TEXT("Player:%s"), *PlayerState->GetPlayerName());
			}
		}
		const FGrimAppearance& Appearance = Component->GetAppearance();
		if (!Appearance.Rule.IsNone())
		{
			return FString::Printf(TEXT("Npc:%s#%d"), *Appearance.Rule.ToString(), Appearance.Seed);
		}
		return FString::Printf(TEXT("Actor:%s"), *GetNameSafe(Owner));
	}

	FAutoConsoleCommand GDumpCommand(
		TEXT("Grim.Appearance.Dump"),
		TEXT("외형 컴포넌트마다 열쇠 · 해시 · 조립 결과 · 외형을 로그에 남긴다(LogGrimAppearance Display)."),
		FConsoleCommandDelegate::CreateLambda([]()
		{
			ForGameWorlds([](UWorld* World)
			{
				int32 Count = 0;
				for (TActorIterator<AActor> It(World); It; ++It)
				{
					const UGrimAppearanceComponent* Component = It->FindComponentByClass<UGrimAppearanceComponent>();
					if (!Component || !Component->GetAppearance().IsSet())
					{
						continue;
					}
					++Count;
					UE_LOG(LogGrimAppearance, Display, TEXT("[AppearanceDump] %s key=%s hash=%08x skel=%d static=%d rings=%d | %s"),
						NetModeName(World), *DescribeOwner(Component), Component->GetAppearance().GetHash(),
						Component->GetSkeletalPartCount(), Component->GetStaticPieceCount(), Component->GetRingCount(),
						*Component->GetAppearance().ToString());
				}
				UE_LOG(LogGrimAppearance, Display, TEXT("[AppearanceDump] %s total=%d"), NetModeName(World), Count);
			});
		}));

	FAutoConsoleCommand GRandomizeCommand(
		TEXT("Grim.Appearance.Randomize"),
		TEXT("서버: 모든 플레이어 외형을 무작위로(씨앗을 주면 씨앗 + 순번). 예: Grim.Appearance.Randomize 777"),
		FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
		{
			const int32 Seed = Args.Num() > 0 ? FCString::Atoi(*Args[0]) : 0;
			ForGameWorlds([Seed](UWorld* World)
			{
				if (World->GetNetMode() == NM_Client || !World->GetGameState())
				{
					return;
				}
				int32 Index = 0;
				for (APlayerState* PlayerState : World->GetGameState()->PlayerArray)
				{
					if (UGrimPlayerAppearanceComponent* Player = UGrimPlayerAppearanceComponent::Find(PlayerState))
					{
						Player->RandomizeAuthority(Seed == 0 ? 0 : Seed + Index);
						FGrimAppearance Forced = Player->GetAppearance();
						ForceBody(Forced);
						Player->SetAppearanceAuthority(Forced, false);
						UE_LOG(LogGrimAppearance, Display, TEXT("[Appearance] %s 무작위: %s"), *PlayerState->GetPlayerName(), *Player->GetAppearance().ToString());
					}
					++Index;
				}
			});
		}));

	FAutoConsoleCommand GLineupCommand(
		TEXT("Grim.Appearance.Lineup"),
		TEXT("서버: 첫 플레이어 앞에 규칙대로 사람을 줄 세운다. Grim.Appearance.Lineup <규칙> [수=5] [씨앗=1]. 규칙 없이 치면 규칙 목록"),
		FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
		{
			const FGrimAppearanceCatalog& Catalog = UGrimAppearanceSettings::GetCatalog();
			if (Args.Num() == 0)
			{
				for (const FGrimAppearanceRule& Rule : Catalog.Rules)
				{
					UE_LOG(LogGrimAppearance, Display, TEXT("[Appearance] 규칙 %s — %s"), *Rule.Id.ToString(), *Rule.Row.DisplayName);
				}
				return;
			}
			const FName RuleId(*Args[0]);
			if (!Catalog.FindRule(RuleId))
			{
				UE_LOG(LogGrimAppearance, Warning, TEXT("[Appearance] 규칙 %s 가 없다"), *Args[0]);
				return;
			}
			const int32 Count = FMath::Clamp(Args.Num() > 1 ? FCString::Atoi(*Args[1]) : 5, 1, 30);
			const int32 Seed = Args.Num() > 2 ? FCString::Atoi(*Args[2]) : 1;
			ForGameWorlds([&](UWorld* World)
			{
				if (World->GetNetMode() == NM_Client)
				{
					return;
				}
				const APlayerController* Controller = World->GetFirstPlayerController();
				const APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
				if (!Pawn && World->GetGameState() && World->GetGameState()->PlayerArray.Num() > 0)
				{
					Pawn = World->GetGameState()->PlayerArray[0]->GetPawn();
				}
				const FVector Origin = Pawn ? Pawn->GetActorLocation() : FVector::ZeroVector;
				const FVector Forward = Pawn ? Pawn->GetActorForwardVector().GetSafeNormal2D() : FVector::ForwardVector;
				const FVector Right = FVector::CrossProduct(FVector::UpVector, Forward);
				for (int32 Index = 0; Index < Count; ++Index)
				{
					FVector Location = Origin + Forward * 500.f + Right * (Index - (Count - 1) * 0.5f) * 120.f;
					FHitResult Hit;
					if (World->LineTraceSingleByChannel(Hit, Location + FVector(0.f, 0.f, 300.f), Location - FVector(0.f, 0.f, 1000.f), ECC_Visibility))
					{
						Location = Hit.ImpactPoint;
					}
					FActorSpawnParameters Params;
					Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
					AGrimAppearanceDummy* Dummy = World->SpawnActor<AGrimAppearanceDummy>(Location, (-Forward).Rotation(), Params);
					if (Dummy)
					{
						Dummy->GenerateAppearance(RuleId, Seed + Index);
						UE_LOG(LogGrimAppearance, Display, TEXT("[Appearance] 줄 세움 %s#%d: %s"), *RuleId.ToString(), Seed + Index,
							*Dummy->GetAppearanceComponent()->GetAppearance().ToString());
					}
				}
			});
		}));

	// 옷 확인(QA-APP — Scripts/Character/shoot_outfit.ps1): 같은 사람 넷을 앞 · 3/4 · 옆 · 뒤로 세우고 애님 한 순간에 멈춘다
	FAutoConsoleCommand GTurnCommand(
		TEXT("Grim.Appearance.Turn"),
		TEXT("첫 플레이어 앞에 같은 사람 넷을 앞 · 3/4 · 옆 · 뒤로 세운다(지난 것은 지운다). Grim.Appearance.Turn <규칙> [씨앗=1] [애님 경로|-] [멈출 초=0] [간격 cm=120]"),
		FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
		{
			const FName RuleId(Args.Num() > 0 ? *Args[0] : TEXT("Player_Start"));
			const int32 Seed = Args.Num() > 1 ? FCString::Atoi(*Args[1]) : 1;
			UAnimationAsset* Anim = Args.Num() > 2 && Args[2].Len() > 1 ? LoadObject<UAnimationAsset>(nullptr, *Args[2]) : nullptr;
			const float Time = Args.Num() > 3 ? FCString::Atof(*Args[3]) : 0.f;
			const float Gap = Args.Num() > 4 ? FCString::Atof(*Args[4]) : 120.f;
			ForGameWorlds([&](UWorld* World)
			{
				const APlayerController* Controller = World->GetFirstPlayerController();
				const APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
				if (!Pawn || World->GetNetMode() == NM_Client)
				{
					return;
				}
				for (TActorIterator<AGrimAppearanceDummy> It(World); It; ++It)
				{
					It->Destroy();
				}
				if (!UGrimAppearanceSettings::GetCatalog().FindRule(RuleId))
				{
					return; // 없는 규칙(None) = 치우기만
				}
				const FVector Forward = Pawn->GetActorForwardVector().GetSafeNormal2D();
				const FVector Right = FVector::CrossProduct(FVector::UpVector, Forward);
				const float Yaws[] = { 0.f, 45.f, 90.f, 180.f };
				for (int32 Index = 0; Index < UE_ARRAY_COUNT(Yaws); ++Index)
				{
					FVector Location = Pawn->GetActorLocation() + Forward * 600.f + Right * (Index - 1.5f) * Gap;
					FHitResult Hit;
					if (World->LineTraceSingleByChannel(Hit, Location + FVector(0.f, 0.f, 300.f), Location - FVector(0.f, 0.f, 1000.f), ECC_Visibility))
					{
						Location = Hit.ImpactPoint;
					}
					AGrimAppearanceDummy* Dummy = World->SpawnActor<AGrimAppearanceDummy>(Location, FRotator(0.f, (-Forward).Rotation().Yaw + Yaws[Index], 0.f));
					if (!Dummy)
					{
						continue;
					}
					Dummy->GenerateAppearance(RuleId, Seed);
					FGrimAppearance Forced = Dummy->GetAppearanceComponent()->GetAppearance();
					ForceBody(Forced);
					Dummy->GetAppearanceComponent()->SetAppearance(Forced);
					USkeletalMeshComponent* Figure = Dummy->GetAppearanceComponent()->GetLeaderMesh();
					if (Anim)
					{
						Figure->PlayAnimation(Anim, true);
					}
					Figure->SetPosition(Time, false);
					Figure->SetPlayRate(0.f);
				}
				UE_LOG(LogGrimAppearance, Display, TEXT("[Appearance] 돌려 세움 %s#%d 애님 %s %.2f초 가운데 %s"), *RuleId.ToString(), Seed, *GetNameSafe(Anim), Time,
					*(Pawn->GetActorLocation() + Forward * 600.f).ToCompactString());
			});
		}));

	// 생성 화면 카메라(Q102) — 화면 확인(shoot_qa -Set Creator)에서 칸 클릭 · 마우스 끌기 대신
	FAutoConsoleCommand GCreatorFocusCommand(
		TEXT("Grim.Appearance.CreatorFocus"),
		TEXT("열린 생성 화면의 카메라를 얼굴 · 전신으로. 예: Grim.Appearance.CreatorFocus Face / Body"),
		FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
		{
			if (UGrimCharacterCreatorWidget* Creator = UGrimCharacterCreatorWidget::GetOpen())
			{
				const bool bFace = Args.Num() > 0 && Args[0].Equals(TEXT("Face"), ESearchCase::IgnoreCase);
				Creator->SetFocus(bFace ? EGrimCreatorFocus::Face : EGrimCreatorFocus::Body);
				UE_LOG(LogGrimAppearance, Display, TEXT("[Appearance] 생성 화면 카메라 → %s"), bFace ? TEXT("얼굴") : TEXT("전신"));
			}
		}));

	FAutoConsoleCommand GCreatorOrbitCommand(
		TEXT("Grim.Appearance.CreatorOrbit"),
		TEXT("열린 생성 화면의 카메라를 정면에서 돌린다(마우스 끌기와 같다). 예: Grim.Appearance.CreatorOrbit 35 -5"),
		FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
		{
			if (UGrimCharacterCreatorWidget* Creator = UGrimCharacterCreatorWidget::GetOpen())
			{
				const float Yaw = Args.Num() > 0 ? FCString::Atof(*Args[0]) : 0.f;
				const float Pitch = Args.Num() > 1 ? FCString::Atof(*Args[1]) : UGrimAppearanceSettings::Get()->CreatorCamera.DefaultPitch;
				Creator->SetOrbit(Yaw, Pitch);
				UE_LOG(LogGrimAppearance, Display, TEXT("[Appearance] 생성 화면 카메라 돌림 %.0f° · %.0f°"), Yaw, Pitch);
			}
		}));

	FAutoConsoleCommand GReloadCommand(
		TEXT("Grim.Appearance.Reload"),
		TEXT("외형 표(CSV)를 다시 읽고 월드의 외형을 다시 조립한다."),
		FConsoleCommandDelegate::CreateLambda([]()
		{
			UGrimAppearanceSettings::ReloadCatalog();
			ForGameWorlds([](UWorld* World) { UGrimAppearanceComponent::RebuildAllInWorld(World); });
		}));

	FAutoConsoleCommand GBookOriginCommand(
		TEXT("Grim.Book.Origin"),
		TEXT("보이는 그리모리를 모두 이 출신의 책으로 바꾼다(이 화면에서만). 예: Grim.Book.Origin Hunter"),
		FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
		{
			ForGameWorlds([&Args](UWorld* World)
			{
				for (TActorIterator<AGrimGrimoireBook> It(World); It && Args.Num() > 0; ++It)
				{
					It->SetOrigin(FName(*Args[0]));
				}
			});
		}));
}

#endif
