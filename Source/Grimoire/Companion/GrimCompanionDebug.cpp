// 젬냥 동행 콘솔 명령(docs/dev/cheats 「젬냥」 · 2인 점검 Scripts/Companion/net_check_gemew.ps1).
// 서버 명령은 이 프로세스의 서버 월드에서, Act 는 로컬 플레이어의 요청 RPC 로(클라이언트에서도 같은 길 — 바꾸는 것은 서버).

#include "Companion/GrimCompanionComponent.h"
#include "Companion/GrimCompanionControls.h"
#include "Companion/GrimCompanionMath.h"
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
#include "Containers/Ticker.h"
#include "Dressing/GrimHarvestCell.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/PhysicsVolume.h"
#include "Interaction/GrimElementalObject.h"
#include "Survival/GrimBed.h"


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

	/** 이 기기의 주인 조작(F 길게 메뉴 · 이름 창) — 첫 로컬 플레이어 */
	void ForLocalControls(TFunctionRef<void(UWorld*, APlayerController*, UGrimCompanionComponent*, FGrimCompanionControls*)> Fn)
	{
		ForGameWorlds([&](UWorld* World)
		{
			APlayerController* Controller = World->GetFirstPlayerController();
			UGrimCompanionComponent* Companion = Controller ? UGrimCompanionComponent::FindForActor(Controller) : nullptr;
			FGrimCompanionControls* Controls = Companion ? Companion->GetControls() : nullptr;
			if (Controls)
			{
				Fn(World, Controller, Companion, Controls);
			}
			else
			{
				UE_LOG(LogGrimCompanion, Warning, TEXT("[%s] 젬냥 조작 없음(주인 기기 · 동행 컴포넌트가 아직 없다)"), RoleName(World));
			}
		});
	}

	/** F 를 누른 것처럼(실제 키와 같은 길 — 대상 고르기 · 짧게 / 길게) — <초> [Pet|WaitOrFollow|Feed|Name] */
	void Hold(const TArray<FString>& Args)
	{
		const float Seconds = Args.IsValidIndex(0) ? FCString::Atof(*Args[0]) : 0.15f;
		EGrimGemewMenuChoice Pick = EGrimGemewMenuChoice::None;
		const FString PickName = ArgOr(Args, 1, TEXT(""));
		for (int32 i = 0; i < static_cast<int32>(EGrimGemewMenuChoice::Num); ++i)
		{
			if (PickName.Equals(FGrimCompanionControls::ChoiceName(static_cast<EGrimGemewMenuChoice>(i)), ESearchCase::IgnoreCase))
			{
				Pick = static_cast<EGrimGemewMenuChoice>(i);
			}
		}
		ForLocalControls([&](UWorld* World, APlayerController*, UGrimCompanionComponent*, FGrimCompanionControls* Controls)
		{
			UE_LOG(LogGrimCompanion, Display, TEXT("[%s] Grim.Gemew.Hold %.2f 초 %s"), RoleName(World), Seconds, FGrimCompanionControls::ChoiceName(Pick));
			Controls->SimulateHold(Seconds, Pick);
		});
	}

	/** 이름 창: 인자 없으면 열기, Later = 나중에, 그 밖 = 그 이름으로 정하기 */
	void NameWindow(const TArray<FString>& Args)
	{
		const FString Name = FString::Join(Args, TEXT(" "));
		ForLocalControls([&](UWorld* World, APlayerController* Controller, UGrimCompanionComponent* Companion, FGrimCompanionControls* Controls)
		{
			if (Name.IsEmpty())
			{
				Controls->OpenNameWindow(Controller);
			}
			else if (Name.Equals(TEXT("Later"), ESearchCase::IgnoreCase))
			{
				Controls->ChooseLater(Controller);
			}
			else
			{
				Controls->SubmitNameForTest(Controller, Name);
			}
			UE_LOG(LogGrimCompanion, Display, TEXT("[%s] Grim.Gemew.NameWindow %s → open=%d"), RoleName(World), *Name, Controls->IsNameWindowOpen() ? 1 : 0);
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

	// ── 촬영 · 시험 도우미 ──

	/** 이 기기의 내 젬냥(없으면 아무 젬냥) */
	AGrimGemew* FindLocalGemew(UWorld* World)
	{
		APlayerController* Controller = World->GetFirstPlayerController();
		AGrimGemew* Any = nullptr;
		for (TActorIterator<AGrimGemew> It(World); It; ++It)
		{
			if (Controller && It->GetOwnerPlayerState() == Controller->PlayerState)
			{
				return *It;
			}
			Any = Any ? Any : *It;
		}
		return Any;
	}

	struct FCamTrack
	{
		TWeakObjectPtr<UWorld> World;
		FVector Offset = FVector::ZeroVector;
		float Yaw = 0.f;
		float Pitch = 0.f;
		float Fov = 50.f;
		FVector Smoothed = FVector::ZeroVector;
		bool bFirst = true;
		FTSTicker::FDelegateHandle Handle;
	};
	FCamTrack GTrack;

	void ApplyCam(UWorld* World, const FVector& Location, float Pitch, float Yaw, float Fov)
	{
		GEngine->Exec(World, *FString::Printf(TEXT("Grim.Cam %.0f %.0f %.0f %.1f %.1f %.0f"), Location.X, Location.Y, Location.Z, Pitch, Yaw, Fov));
	}

	/**
	 * Grim.Gemew.Cam <Front|Side|Back|Top|Off> [거리=260] [높이=55] [FOV=40] [Track 0|1]
	 * 내 젬냥 기준 고정 카메라(젬냥이 보는 쪽 기준). Track 1 이면 매 프레임 젬냥을 따라가며 같은 방향에서 본다(GIF).
	 */
	void Cam(const TArray<FString>& Args)
	{
		const FString Kind = ArgOr(Args, 0, TEXT("Front"));
		const float Distance = Args.IsValidIndex(1) ? FCString::Atof(*Args[1]) : 260.f;
		const float Height = Args.IsValidIndex(2) ? FCString::Atof(*Args[2]) : 55.f;
		const float Fov = Args.IsValidIndex(3) ? FCString::Atof(*Args[3]) : 40.f;
		const bool bTrack = Args.IsValidIndex(4) && FCString::Atoi(*Args[4]) != 0;
		if (GTrack.Handle.IsValid())
		{
			FTSTicker::GetCoreTicker().RemoveTicker(GTrack.Handle);
			GTrack.Handle.Reset();
		}
		ForGameWorlds([&](UWorld* World)
		{
			if (Kind.Equals(TEXT("Off"), ESearchCase::IgnoreCase))
			{
				GEngine->Exec(World, TEXT("Grim.Cam"));
				return;
			}
			AGrimGemew* Gemew = FindLocalGemew(World);
			if (!Gemew)
			{
				return;
			}
			const float Facing = Gemew->GetActorRotation().Yaw;
			const float Around = Kind.Equals(TEXT("Side"), ESearchCase::IgnoreCase) ? 90.f : Kind.Equals(TEXT("Back"), ESearchCase::IgnoreCase) ? 180.f
				: Kind.Equals(TEXT("Q34"), ESearchCase::IgnoreCase) ? 40.f : 0.f;
			const bool bTop = Kind.Equals(TEXT("Top"), ESearchCase::IgnoreCase);
			const FVector Dir = FRotator(0.f, Facing + Around, 0.f).Vector();
			const FVector Offset = bTop ? FVector(Dir.X * Distance * 0.35f, Dir.Y * Distance * 0.35f, Distance) : Dir * Distance + FVector(0.f, 0.f, Height);
			const FVector Look = -Offset;
			const float Pitch = Look.Rotation().Pitch;
			const float Yaw = Look.Rotation().Yaw;
			const FVector Target = Gemew->GetActorLocation() + FVector(0.f, 0.f, 10.f);
			ApplyCam(World, Target + Offset, Pitch, Yaw, Fov);
			if (bTrack)
			{
				GTrack.World = World;
				GTrack.Offset = Offset;
				GTrack.Yaw = Yaw;
				GTrack.Pitch = Pitch;
				GTrack.Fov = Fov;
				GTrack.bFirst = true;
				GTrack.Handle = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([](float DeltaSeconds)
				{
					UWorld* TrackWorld = GTrack.World.Get();
					AGrimGemew* Tracked = TrackWorld ? FindLocalGemew(TrackWorld) : nullptr;
					if (!Tracked)
					{
						return false;
					}
					const FVector Want = Tracked->GetActorLocation() + FVector(0.f, 0.f, 10.f);
					GTrack.Smoothed = GTrack.bFirst ? Want : FMath::VInterpTo(GTrack.Smoothed, Want, DeltaSeconds, 6.f);
					GTrack.bFirst = false;
					ApplyCam(TrackWorld, GTrack.Smoothed + GTrack.Offset, GTrack.Pitch, GTrack.Yaw, GTrack.Fov);
					return true;
				}));
			}
		});
	}

	/** Grim.Gemew.GoTo <Water|Campfire|Harvest|Bed> [거리=250] — 서버: 첫 플레이어를 가장 가까운 그것 곁에(시험 · 촬영) */
	void GoTo(const TArray<FString>& Args)
	{
		const FString Kind = ArgOr(Args, 0, TEXT("Water"));
		const float Distance = Args.IsValidIndex(1) ? FCString::Atof(*Args[1]) : 250.f;
		ForGameWorlds([&](UWorld* World)
		{
			if (World->GetNetMode() == NM_Client)
			{
				return;
			}
			APlayerController* Controller = World->GetFirstPlayerController();
			APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
			if (!Pawn)
			{
				return;
			}
			const FVector From = Pawn->GetActorLocation();
			FVector Best = FVector::ZeroVector;
			float BestDistSq = TNumericLimits<float>::Max();
			float Radius = 0.f;
			auto Consider = [&](const FVector& Location, float InRadius)
			{
				const float DistSq = FVector::DistSquared2D(Location, From);
				if (DistSq < BestDistSq)
				{
					BestDistSq = DistSq;
					Best = Location;
					Radius = InRadius;
				}
			};
			if (Kind.Equals(TEXT("Water"), ESearchCase::IgnoreCase))
			{
				for (TActorIterator<APhysicsVolume> It(World); It; ++It)
				{
					const FBox Box = It->GetComponentsBoundingBox();
					const FVector Extent = Box.GetExtent();
					if (It->bWaterVolume && Extent.X < 5000.f && Extent.Y < 5000.f) // 연못(바다 · 큰 호수 빼고)
					{
						Consider(FVector(Box.GetCenter().X, Box.GetCenter().Y, Box.Max.Z), FMath::Min(Extent.X, Extent.Y));
					}
				}
			}
			else if (Kind.Equals(TEXT("Campfire"), ESearchCase::IgnoreCase))
			{
				for (TActorIterator<AGrimCampfire> It(World); It; ++It)
				{
					Consider(It->GetActorLocation(), 0.f);
				}
			}
			else if (Kind.Equals(TEXT("Harvest"), ESearchCase::IgnoreCase))
			{
				for (TActorIterator<AGrimHarvestCell> It(World); It; ++It)
				{
					for (const FGrimHarvestPoint& Point : It->GetPoints())
					{
						Consider(Point.Transform.GetLocation(), 0.f);
					}
				}
			}
			else if (Kind.Equals(TEXT("Bed"), ESearchCase::IgnoreCase))
			{
				for (TActorIterator<AGrimBed> It(World); It; ++It)
				{
					Consider(It->GetActorLocation(), 0.f);
				}
			}
			if (BestDistSq == TNumericLimits<float>::Max())
			{
				UE_LOG(LogGrimCompanion, Warning, TEXT("[Server] Grim.Gemew.GoTo %s: 없음"), *Kind);
				return;
			}
			const FVector Dir = (From - Best).GetSafeNormal2D().IsNearlyZero() ? FVector::ForwardVector : (From - Best).GetSafeNormal2D();
			// 물은 연못 안쪽(헤엄 — 젬냥이 물 위에 떠 있는 것을 보려고), 나머지는 그것 곁
			FVector Spot = Kind.Equals(TEXT("Water"), ESearchCase::IgnoreCase) ? Best + Dir * (Radius * 0.35f) : Best + Dir * (Radius + Distance);
			// 땅 높이 — 대상 높이 근처에서만 찾는다(탑 안 침대 위 지붕에 닿지 않게)
			FHitResult Hit;
			if (World->LineTraceSingleByChannel(Hit, Spot + FVector(0.f, 0.f, 300.f), Spot - FVector(0.f, 0.f, 1500.f), ECC_WorldStatic))
			{
				Spot.Z = Hit.ImpactPoint.Z;
			}
			Pawn->TeleportTo(Spot + FVector(0.f, 0.f, 100.f), FRotator(0.f, (-Dir).Rotation().Yaw, 0.f), false, true);
			Controller->SetControlRotation(FRotator(-10.f, (-Dir).Rotation().Yaw, 0.f));
			if (UGrimCompanionComponent* Companion = UGrimCompanionComponent::FindForActor(Controller))
			{
				if (AGrimGemew* Gemew = Companion->GetGemew())
				{
					Gemew->ServerTeleportToOwner();
				}
			}
			UE_LOG(LogGrimCompanion, Display, TEXT("[Server] Grim.Gemew.GoTo %s → %s(대상 %s, 반지름 %.0f)"), *Kind, *Spot.ToCompactString(), *Best.ToCompactString(), Radius);
		});
	}

	/** Grim.Gemew.Ledge <높이cm=200> [앞cm=300] — 서버: 첫 플레이어 앞에 블록(4 × 4 m)을 놓고 그 위에 올린다(턱 · 절벽 날기 · 활공 시험) */
	void Ledge(const TArray<FString>& Args)
	{
		const float Height = Args.IsValidIndex(0) ? FCString::Atof(*Args[0]) : 200.f;
		const float Ahead = Args.IsValidIndex(1) ? FCString::Atof(*Args[1]) : 300.f;
		ForGameWorlds([&](UWorld* World)
		{
			APlayerController* Controller = World->GetNetMode() == NM_Client ? nullptr : World->GetFirstPlayerController();
			APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
			UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
			if (!Pawn || !Cube)
			{
				return;
			}
			const FVector Feet = Pawn->GetActorLocation() - FVector(0.f, 0.f, Pawn->GetSimpleCollisionHalfHeight());
			const FVector Forward = Pawn->GetActorForwardVector().GetSafeNormal2D();
			const FVector Center = Feet + Forward * (Ahead + 200.f) + FVector(0.f, 0.f, Height * 0.5f);
			FActorSpawnParameters Params;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			AStaticMeshActor* Block = World->SpawnActor<AStaticMeshActor>(Center, Forward.Rotation(), Params);
			if (!Block)
			{
				return;
			}
			Block->SetReplicates(true);
			Block->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
			Block->GetStaticMeshComponent()->SetStaticMesh(Cube);
			Block->SetActorScale3D(FVector(4.f, 4.f, Height / 100.f));
			Block->Tags.Add(TEXT("GemewLedge"));
			Pawn->TeleportTo(Center + FVector(0.f, 0.f, Height * 0.5f + 100.f), Pawn->GetActorRotation(), false, true);
			UE_LOG(LogGrimCompanion, Display, TEXT("[Server] Grim.Gemew.Ledge %.0f cm 블록 위로 — %s"), Height, *Center.ToCompactString());
		});
	}

	/** Grim.Gemew.Fire [앞cm=320] — 서버: 첫 플레이어 앞 땅에 불붙은 모닥불(초원에서 모닥불 장면을 찍으려고) */
	void Fire(const TArray<FString>& Args)
	{
		const float Ahead = Args.IsValidIndex(0) ? FCString::Atof(*Args[0]) : 320.f;
		ForGameWorlds([&](UWorld* World)
		{
			APlayerController* Controller = World->GetNetMode() == NM_Client ? nullptr : World->GetFirstPlayerController();
			APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
			if (!Pawn)
			{
				return;
			}
			FVector Spot = Pawn->GetActorLocation() + Pawn->GetActorForwardVector().GetSafeNormal2D() * Ahead;
			FHitResult Hit;
			if (World->LineTraceSingleByChannel(Hit, Spot + FVector(0.f, 0.f, 300.f), Spot - FVector(0.f, 0.f, 1500.f), ECC_WorldStatic))
			{
				Spot = Hit.ImpactPoint;
			}
			FActorSpawnParameters Params;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			AGrimCampfire* Campfire = World->SpawnActor<AGrimCampfire>(Spot, FRotator::ZeroRotator, Params);
			if (Campfire)
			{
				FGrimElementalStimulus Flame;
				Flame.Element = GrimTags::Element_Fire;
				Flame.Intensity = 1.f;
				UGrimElementalStatics::ApplyStimulusToActor(Campfire, Flame, nullptr);
				UE_LOG(LogGrimCompanion, Display, TEXT("[Server] Grim.Gemew.Fire 모닥불 %s"), *Spot.ToCompactString());
			}
		});
	}

	FAutoConsoleCommand GFire(TEXT("Grim.Gemew.Fire"), TEXT("서버: 첫 플레이어 앞에 불붙은 모닥불 [앞cm=320]"), FConsoleCommandWithArgsDelegate::CreateStatic(&Fire));
	FAutoConsoleCommand GCinematic(TEXT("Grim.Gemew.Cinematic"), TEXT("로컬: 시네마틱 모드(컷신 자리) 켜고 끔 <1|0> — 그동안 젬냥이 이 기기에서 말하지 않는다"), FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		const bool bOn = !Args.IsValidIndex(0) || FCString::Atoi(*Args[0]) != 0;
		ForGameWorlds([bOn](UWorld* World)
		{
			if (APlayerController* Controller = World->GetFirstPlayerController())
			{
				Controller->SetCinematicMode(bOn, false, false, true, true);
				UE_LOG(LogGrimCompanion, Display, TEXT("[%s] Grim.Gemew.Cinematic %d"), RoleName(World), bOn ? 1 : 0);
			}
		});
	}));

	FAutoConsoleCommand GHide(TEXT("Grim.Gemew.Hide"), TEXT("이 기기에서 젬냥을 숨김 <1|0> — 같은 카메라에서 젬냥만 빼고 비용을 견줄 때(판단 · 복제는 그대로)"), FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		const bool bHide = !Args.IsValidIndex(0) || FCString::Atoi(*Args[0]) != 0;
		ForGameWorlds([bHide](UWorld* World)
		{
			for (TActorIterator<AGrimGemew> It(World); It; ++It)
			{
				It->SetActorHiddenInGame(bHide);
			}
		});
	}));

	FAutoConsoleCommand GCam(TEXT("Grim.Gemew.Cam"), TEXT("내 젬냥 기준 카메라 <Front|Side|Back|Q34|Top|Off> [거리] [높이] [FOV] [Track 0|1]"), FConsoleCommandWithArgsDelegate::CreateStatic(&Cam));
	FAutoConsoleCommand GGoTo(TEXT("Grim.Gemew.GoTo"), TEXT("서버: 첫 플레이어를 가장 가까운 <Water|Campfire|Harvest|Bed> 곁에 [거리]"), FConsoleCommandWithArgsDelegate::CreateStatic(&GoTo));
	FAutoConsoleCommand GLedge(TEXT("Grim.Gemew.Ledge"), TEXT("서버: 첫 플레이어 앞에 블록을 놓고 그 위로 <높이cm=200> [앞cm=300]"), FConsoleCommandWithArgsDelegate::CreateStatic(&Ledge));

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
	FAutoConsoleCommand GHold(TEXT("Grim.Gemew.Hold"), TEXT("이 기기: F 를 누른 것처럼 <초> [Pet|WaitOrFollow|Feed|Name] — 짧게 = 쓰다듬기, 길게 = 동행 메뉴에서 그 칸"), FConsoleCommandWithArgsDelegate::CreateStatic(&Hold));
	FAutoConsoleCommand GNameWindow(TEXT("Grim.Gemew.NameWindow"), TEXT("이 기기: 젬냥 이름 창 — 인자 없음 = 열기, Later = 나중에, 이름 = 정하기"), FConsoleCommandWithArgsDelegate::CreateStatic(&NameWindow));
	FAutoConsoleCommand GForceMood(TEXT("Grim.Gemew.ForceMood"), TEXT("서버: 기분을 붙잡는다 <Calm|Joy|Curious|Surprise|Sleepy|Wary|Sulky|Affection> [초=30] [All|Host|Client] — 결정 빛 색 보드"), FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		EGrimGemewMood Mood = EGrimGemewMood::Calm;
		if (!GrimCompanionMath::ParseMood(FName(*ArgOr(Args, 0, TEXT("Calm"))), Mood))
		{
			UE_LOG(LogGrimCompanion, Warning, TEXT("모르는 기분 %s"), *ArgOr(Args, 0, TEXT("")));
			return;
		}
		const float Seconds = Args.IsValidIndex(1) ? FCString::Atof(*Args[1]) : 30.f;
		ForGemews(ArgOr(Args, 2, TEXT("All")), [Mood, Seconds](AGrimGemew* Gemew) { Gemew->ServerForceMood(Mood, Seconds); });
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
