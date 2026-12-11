// 사람처럼 해 보기 — 「콘솔 없이 되는가」를 볼 때 쓴다(docs/dev/qa.md). 각본 파일의 줄을 차례로 하되, 걷기 · 시선 · 누르기를 모두
// 플레이어 컨트롤러의 키 입력(APlayerController::InputKey — 실제 키보드 · 마우스가 지나는 길)으로 넣는다. 순간이동 · 상호작용 직접 호출은 없다.
#include "Core/GrimInteractable.h"
#include "Core/Playtest/GrimPlaytestBot.h"
#include "Magic/GrimMagicAttributeSet.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "Core/GrimPlaytestGate.h"
#include "Companion/GrimCompanionComponent.h"
#include "Companion/GrimCompanionControls.h"
#include "AbilitySystemComponent.h"
#include "AbilitySystemGlobals.h"
#include "Animation/AnimMontage.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/StaticMesh.h"
#include "PhysicsEngine/BodySetup.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EnhancedInputSubsystems.h"
#include "EnhancedPlayerInput.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "HAL/IConsoleManager.h"
#include "InputAction.h"
#include "InputKeyEventArgs.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "UnrealClient.h"
#include "WorldPartition/WorldPartitionSubsystem.h"

#if !UE_BUILD_SHIPPING

DEFINE_LOG_CATEGORY_STATIC(LogGrimPlaytest, Log, All);

namespace GrimPlaytestLocal
{
	/** 0 이면 막혔을 때만, 0 보다 크면 walk 동안 그 초마다 「추적」 줄을 찍는다 */
	TAutoConsoleVariable<float> CVarTrace(TEXT("Grim.Play.Trace"), 0.f,
		TEXT("Grim.Play.Run 의 walk 동안 이동 진단 줄 간격(초). 0 = 1 초 넘게 못 움직일 때만 찍는다"));

	/** 막은 것이 메시면 — 메시 이름 · 인스턴스 자리 · 충돌 모양(단순 도형 수 · 복잡 충돌을 단순으로 쓰는지) */
	FString DescribeMesh(const FHitResult& Hit)
	{
		const UStaticMeshComponent* MeshComp = Cast<UStaticMeshComponent>(Hit.GetComponent());
		const UStaticMesh* Mesh = MeshComp ? MeshComp->GetStaticMesh() : nullptr;
		if (!Mesh)
		{
			return FString();
		}
		FString Out = FString::Printf(TEXT(" [메시 %s · 충돌 %s"), *Mesh->GetName(), *MeshComp->GetCollisionProfileName().ToString());
		if (const UBodySetup* Body = Mesh->GetBodySetup())
		{
			Out += FString::Printf(TEXT(" · 단순 도형 %d · %s"), Body->AggGeom.GetElementCount(), *UEnum::GetValueAsString(Body->CollisionTraceFlag.GetValue()));
		}
		FTransform Instance;
		if (const UInstancedStaticMeshComponent* Instanced = Cast<UInstancedStaticMeshComponent>(MeshComp); Instanced && Instanced->GetInstanceTransform(Hit.Item, Instance, true))
		{
			Out += FString::Printf(TEXT(" · 인스턴스 %d %s 배율 %.2f"), Hit.Item, *Instance.GetLocation().ToCompactString(), Instance.GetScale3D().Z);
		}
		return Out + TEXT("]");
	}

	/** 걸음이 안 될 때 원인을 가를 것들 — 이동 모드 · 속도 · 가속 · 입력 벡터 · 키 상태 · 입력 동작 값 · 몽타주 · GAS 태그 · 포커스 · 셀 */
	FString Diagnose(APlayerController* PC)
	{
		APawn* Pawn = PC->GetPawn();
		const ACharacter* Character = Cast<ACharacter>(Pawn);
		const UCharacterMovementComponent* Move = Character ? Character->GetCharacterMovement() : nullptr;
		FString Out;
		if (Move)
		{
			const FFindFloorResult& Floor = Move->CurrentFloor;
			Out += FString::Printf(TEXT("모드 %s · 속도 %.0f · 가속 %.0f · 최대 %.0f(걷기 %.0f) · 틱 %d · 바닥 %s%s(%s) · 받침 %s"),
				*Move->GetMovementName(), Move->Velocity.Size2D(), Move->GetCurrentAcceleration().Size2D(), Move->GetMaxSpeed(), Move->MaxWalkSpeed,
				Move->IsComponentTickEnabled() ? 1 : 0, Floor.bBlockingHit ? TEXT("닿음") : TEXT("없음"), Floor.bWalkableFloor ? TEXT("") : TEXT(" 못걸음"),
				*GetNameSafe(Floor.HitResult.GetActor()), *GetNameSafe(Cast<UPrimitiveComponent>(Character->GetMovementBaseObject()) ? Cast<UPrimitiveComponent>(Character->GetMovementBaseObject())->GetOwner() : nullptr));
		}
		const FVector Last = Pawn->GetLastMovementInputVector();
		Out += FString::Printf(TEXT(" | 입력 %.2f %.2f · 무시 %d · W %d"), Last.X, Last.Y, PC->IsMoveInputIgnored() ? 1 : 0, PC->IsInputKeyDown(EKeys::W) ? 1 : 0);
		// 앞 30 cm 를 이동과 같은 방식(캡슐 · 그 채널 · 그 응답)으로 쓸어 무엇에 막히는지
		if (const UCapsuleComponent* Capsule = Character ? Character->GetCapsuleComponent() : nullptr; Capsule && !Last.IsNearlyZero())
		{
			FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimPlayStallSweep), false, Pawn);
			FCollisionResponseParams Response;
			Capsule->InitSweepCollisionParams(Params, Response);
			const FVector Start = Capsule->GetComponentLocation();
			const FVector Dir = Last.GetSafeNormal2D();
			for (const float Up : { 0.f, 50.f })
			{
				FHitResult Hit;
				const FVector From = Start + FVector(0.f, 0.f, Up);
				const bool bHit = PC->GetWorld()->SweepSingleByChannel(Hit, From, From + Dir * 30.f, Capsule->GetComponentQuat(), Capsule->GetCollisionObjectType(),
					Capsule->GetCollisionShape(), Params, Response);
				Out += bHit ? FString::Printf(TEXT(" · 앞(+%.0f) %s/%s %.0fcm 법선 %.2f %.2f %.2f%s%s"), Up, *GetNameSafe(Hit.GetActor()), *GetNameSafe(Hit.GetComponent()),
					Hit.Distance, Hit.ImpactNormal.X, Hit.ImpactNormal.Y, Hit.ImpactNormal.Z, Hit.bStartPenetrating ? TEXT(" 겹침") : TEXT(""), *DescribeMesh(Hit))
					: FString::Printf(TEXT(" · 앞(+%.0f) 빔"), Up);
			}
		}
		static const FSoftObjectPath MovePath(TEXT("/Game/Input/Actions/IA_Move.IA_Move"));
		const UInputAction* MoveAction = Cast<UInputAction>(MovePath.ResolveObject());
		const UEnhancedInputLocalPlayerSubsystem* Input = PC->GetLocalPlayer() ? ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()) : nullptr;
		const UEnhancedPlayerInput* PlayerInput = Input ? Input->GetPlayerInput() : nullptr;
		if (MoveAction && PlayerInput)
		{
			const FInputActionInstance* Instance = PlayerInput->FindActionInstanceData(MoveAction);
			const FVector2D Value = PlayerInput->GetActionValue(MoveAction).Get<FVector2D>();
			Out += FString::Printf(TEXT(" · IA_Move %.2f %.2f(%s)"), Value.X, Value.Y, Instance ? *UEnum::GetValueAsString(Instance->GetTriggerEvent()) : TEXT("없음"));
		}
		const UAnimMontage* Montage = Character ? Character->GetCurrentMontage() : nullptr;
		Out += FString::Printf(TEXT(" | 몽타주 %s · 루트모션 %d"), *GetNameSafe(Montage), Character && Character->HasAnyRootMotion() ? 1 : 0);
		const UAbilitySystemComponent* ASC = UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(Pawn);
		if (!ASC && PC->PlayerState)
		{
			ASC = UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(PC->PlayerState);
		}
		if (ASC)
		{
			FGameplayTagContainer Tags;
			ASC->GetOwnedGameplayTags(Tags);
			bool bFound = false;
			const float Scale = ASC->GetGameplayAttributeValue(UGrimVitalAttributeSet::GetMoveSpeedScaleAttribute(), bFound);
			Out += FString::Printf(TEXT(" · 걸음배율 %.2f · 태그 %s"), bFound ? Scale : -1.f, *Tags.ToStringSimple());
		}
		const TSharedPtr<SWidget> Focus = FSlateApplication::IsInitialized() ? FSlateApplication::Get().GetUserFocusedWidget(0) : nullptr;
		UGameViewportClient* Viewport = GEngine ? GEngine->GameViewport : nullptr;
		Out += FString::Printf(TEXT(" | 포커스 %s · 뷰포트 입력무시 %d"), Focus ? *Focus->GetTypeAsString() : TEXT("없음"), Viewport && Viewport->IgnoreInput() ? 1 : 0);
		if (UWorldPartitionSubsystem* Partition = PC->GetWorld()->GetSubsystem<UWorldPartitionSubsystem>())
		{
			Out += FString::Printf(TEXT(" · 셀 다 받음 %d"), Partition->IsAllStreamingCompleted() ? 1 : 0);
		}
		return Out;
	}

	/** 각본 한 번 — 줄: walk X Y [닿음 cm] · look 요 피치 · lookat X Y Z(카메라에서 그 점) · pitch 피치 ·key 키 [누르는 초] · wait 초 · shot 파일 · say 글 · name 이름|later(젬냥 이름 창) · quit(게임을 스스로 닫는다 — 밖에서 끄지 않게) */
	struct FRun
	{
		TWeakObjectPtr<UWorld> World;
		TArray<TArray<FString>> Steps;
		int32 Index = 0;
		double StepStart = 0.0;
		double RunStart = 0.0;
		int32 Presses = 0;
		bool bHolding = false;
		FKey HeldKey;
		FVector LastPos = FVector::ZeroVector;
		double LastMovedAt = 0.0;
		double NextTraceAt = 0.0;
		int32 WalkIndex = INDEX_NONE;
		/** bot 줄: 자동 플레이어(Grim.Bot.Here)를 불렀나 — 끝날 때까지 다음 줄로 안 간다 */
		bool bBotStarted = false;

		static void Send(APlayerController* PC, const FKey& Key, EInputEvent Event, float Amount)
		{
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, Event, Amount, Event == IE_Axis ? 1 : -1));
		}

		void Hold(APlayerController* PC, const FKey& Key)
		{
			if (!bHolding)
			{
				Send(PC, Key, IE_Pressed, 1.f);
				HeldKey = Key;
				bHolding = true;
			}
		}

		void Release(APlayerController* PC)
		{
			if (bHolding)
			{
				Send(PC, HeldKey, IE_Released, 0.f);
				bHolding = false;
			}
		}

		/** 마우스를 움직여 그 방향을 본다. 다 봤으면 true */
		static bool Look(APlayerController* PC, TOptional<float> Yaw, TOptional<float> Pitch)
		{
			const FRotator Now = PC->GetControlRotation();
			const float DYaw = Yaw ? FMath::FindDeltaAngleDegrees(Now.Yaw, static_cast<double>(*Yaw)) : 0.f;
			const float DPitch = Pitch ? FMath::FindDeltaAngleDegrees(Now.Pitch, static_cast<double>(*Pitch)) : 0.f;
			if (FMath::Abs(DYaw) > 1.5f)
			{
				Send(PC, EKeys::MouseX, IE_Axis, FMath::Clamp(DYaw * 0.3f, -12.f, 12.f));
			}
			if (FMath::Abs(DPitch) > 1.5f)
			{
				Send(PC, EKeys::MouseY, IE_Axis, FMath::Clamp(DPitch * 0.3f, -12.f, 12.f));
			}
			return FMath::Abs(DYaw) <= 1.5f && FMath::Abs(DPitch) <= 1.5f;
		}

		void Report(APlayerController* PC, const FString& What) const
		{
			const APawn* Pawn = PC->GetPawn();
			FGrimInteractionOffer Offer;
			const UGrimInteractableSubsystem* Interactables = World->GetSubsystem<UGrimInteractableSubsystem>();
			const bool bOffer = Interactables && Interactables->FindBest(Pawn, Offer) != nullptr;
			const FVector L = Pawn->GetActorLocation();
			UE_LOG(LogGrimPlaytest, Display, TEXT("[Play +%5.1f] %s | 자리 %.0f %.0f %.0f · 시선 %.0f / %.0f · 누름 %d | %s"), World->GetTimeSeconds() - RunStart, *What,
				L.X, L.Y, L.Z, FRotator::NormalizeAxis(PC->GetControlRotation().Yaw), FRotator::NormalizeAxis(PC->GetControlRotation().Pitch), Presses,
				bOffer ? *(TEXT("[F] ") + Offer.Prompt.ToString()) : TEXT("(안내 글 없음)"));
		}

		/** 다음 줄이 있으면 true */
		bool Tick()
		{
			UWorld* Live = World.Get();
			APlayerController* PC = Live ? Live->GetFirstPlayerController() : nullptr;
			if (!PC || !PC->GetPawn())
			{
				return Live != nullptr;
			}
			if (!Steps.IsValidIndex(Index))
			{
				Report(PC, TEXT("끝"));
				return false;
			}
			const TArray<FString>& S = Steps[Index];
			// 젬냥 이름 창이 떠 있으면 사람은 걷거나 누르기 전에 창부터 닫는다(GrimPlaytestGate.h)
			UGrimCompanionComponent* Companion = PC->PlayerState ? PC->PlayerState->FindComponentByClass<UGrimCompanionComponent>() : nullptr;
			FGrimCompanionControls* Controls = Companion ? Companion->GetControls() : nullptr;
			const bool bNameOpen = Controls && Controls->IsNameWindowOpen();
			if (FGrimPlayGate::Decide(S[0], bNameOpen) == EGrimPlayGate::NameLater)
			{
				Release(PC);
				Report(PC, TEXT("젬냥 이름 창이 떠 있다 — 사람처럼 「나중에」"));
				Controls->ChooseLater(PC);
				StepStart = Live->GetTimeSeconds();
				return true;
			}
			const double T = Live->GetTimeSeconds() - StepStart;
			auto Num = [&S](int32 I, float Default) { return S.IsValidIndex(I) ? FCString::Atof(*S[I]) : Default; };
			bool bDone = false;
			FString Note;
			if (S[0] == TEXT("walk"))
			{
				const FVector To(Num(1, 0.f), Num(2, 0.f), 0.f);
				const FVector Here = PC->GetPawn()->GetActorLocation();
				const FVector Delta = To - Here;
				const double Now = Live->GetTimeSeconds();
				if (WalkIndex != Index || FVector::Dist2D(Here, LastPos) > 5.0)
				{
					WalkIndex = Index;
					LastPos = Here;
					LastMovedAt = Now;
				}
				const float WantYaw = static_cast<float>(FMath::RadiansToDegrees(FMath::Atan2(Delta.Y, Delta.X)));
				Look(PC, WantYaw, TOptional<float>());
				// 목표가 옆 · 뒤면(50° 넘게) W 를 떼고 제자리에서 돈다 — 12-11 영상 판(-benchmark 20 fps, 틱마다 25 cm): 화로에 비껴 45 cm 안에 못 들고
				// 목표 둘레를 맴돌다 3.6 m 다리 옆으로 떨어졌다. 마우스 돌기는 틱마다 제한되어 걸으면서 돌면 원을 그린다
				if (FMath::Abs(FMath::FindDeltaAngleDegrees(PC->GetControlRotation().Yaw, WantYaw)) > 50.f)
				{
					Release(PC);
				}
				else
				{
					Hold(PC, EKeys::W);
				}
				bDone = Delta.Size2D() < Num(3, 45.f);
				// 진단: Grim.Play.Trace 초마다, 또는 1 초 넘게 제자리면 1 초마다
				const float Every = CVarTrace.GetValueOnGameThread();
				const bool bStill = Now - LastMovedAt > 1.0;
				if (!bDone && (Every > 0.f || bStill) && Now >= NextTraceAt)
				{
					NextTraceAt = Now + (Every > 0.f ? Every : 1.0);
					UE_LOG(LogGrimPlaytest, Display, TEXT("[Play +%5.1f] %s %.0f %.0f %.0f | %s"), Now - RunStart, bStill ? TEXT("제자리") : TEXT("추적"),
						Here.X, Here.Y, Here.Z, *Diagnose(PC));
				}
				if (!bDone && T > 12.0)
				{
					Note = TEXT(" — 막힘(12 초) | ") + Diagnose(PC);
					bDone = true;
				}
				if (bDone)
				{
					Release(PC);
				}
			}
			else if (S[0] == TEXT("look"))
			{
				bDone = Look(PC, Num(1, 0.f), Num(2, 0.f)) || T > 4.0;
			}
			else if (S[0] == TEXT("lookat"))
			{
				// lookat X Y Z — 지금 카메라 자리에서 그 점을 본다. 12-11 영상 판 2: 각본이 미리 잰 요 · 피치는 닿음 30 cm 안 비껴 선 자리에서
				// 3.4 m 앞 촛불을 5.7° 비껴, 락온이 4.4° 의 마른 풀을 잡아 물 섬 촛불이 안 켜졌다
				const FVector Target(Num(1, 0.f), Num(2, 0.f), Num(3, 0.f));
				const FVector Eye = PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : PC->GetPawn()->GetPawnViewLocation();
				const FRotator Want = (Target - Eye).Rotation();
				bDone = Look(PC, Want.Yaw, Want.Pitch) || T > 4.0;
			}
			else if (S[0] == TEXT("pitch"))
			{
				bDone = Look(PC, TOptional<float>(), Num(1, 0.f)) || T > 4.0;
			}
			else if (S[0] == TEXT("key"))
			{
				if (!bHolding && T < 0.02)
				{
					++Presses;
				}
				Hold(PC, FKey(*S[1]));
				bDone = T > Num(2, 0.12f);
				if (bDone)
				{
					Release(PC);
				}
			}
			else if (S[0] == TEXT("shot"))
			{
				FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(FPaths::ProjectDir(), S[1]), true, false);
				bDone = true;
			}
			else if (S[0] == TEXT("name"))
			{
				// 창이 뜰 때까지 8 초 기다린다. 이름이면 글 칸에 넣고 「정하기」, later 면 「나중에」 — 창의 두 단추와 같은 길
				if (bNameOpen)
				{
					const FString Name = S.IsValidIndex(1) ? FString::Join(TArrayView<const FString>(S).RightChop(1), TEXT(" ")) : FString();
					if (Name.IsEmpty() || Name == TEXT("later"))
					{
						Controls->ChooseLater(PC);
					}
					else
					{
						Controls->SubmitNameForTest(PC, Name);
					}
					bDone = true;
				}
				else if (T > 8.0)
				{
					Note = TEXT(" — 이름 창 없음(8 초)");
					bDone = true;
				}
			}
			else if (S[0] == TEXT("quit"))
			{
				Report(PC, TEXT("quit — 게임을 닫는다"));
				FPlatformMisc::RequestExit(false, TEXT("Grim.Play.Run quit"));
				return false;
			}
			else if (S[0] == TEXT("wait"))
			{
				bDone = T > Num(1, 1.f);
			}
			else if (S[0] == TEXT("rest"))
			{
				// rest [최대 초=240] — 사람처럼 HP · 마나가 가득 찰 때까지 그 자리에서 쉰다(12-11 신전: 잠기는 방 · 수호자 앞)
				const UAbilitySystemComponent* ASC = UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(PC->PlayerState);
				bool bFull = false;
				if (ASC)
				{
					const float HP = ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetHealthAttribute());
					const float MaxHP = ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetMaxHealthAttribute());
					const float MP = ASC->GetNumericAttribute(UGrimMagicAttributeSet::GetManaAttribute());
					const float MaxMP = ASC->GetNumericAttribute(UGrimMagicAttributeSet::GetMaxManaAttribute());
					bFull = HP >= MaxHP - 0.5f && MP >= MaxMP - 0.5f;
					if (bFull || T > Num(1, 240.f))
					{
						Note = FString::Printf(TEXT(" — %.1f 초 쉼 · HP %.0f/%.0f · 마나 %.0f/%.0f"), T, HP, MaxHP, MP, MaxMP);
					}
				}
				bDone = bFull || T > Num(1, 240.f);
			}
			else if (S[0] == TEXT("cmd"))
			{
				// cmd <콘솔 명령 …> — 플레이어 컨트롤러로 친다(치트 매니저 명령 GrimSuperCheat 도 닿는다). 각본에서 길만 치트로 가고 싸움은 끈 채 할 때
				TArray<FString> Rest(S);
				Rest.RemoveAt(0);
				PC->ConsoleCommand(FString::Join(Rest, TEXT(" ")));
				bDone = true;
			}
			else if (S[0] == TEXT("bot"))
			{
				// bot <실력> <Hunters|Boss> [반경 m] [시간 끝 초] [결과 이름] — 싸움만 표준 자동 플레이어(피하기 · 거리 규칙)에 맡긴다.
				// 12-11 신전: 각본의 옆걸음은 예고를 37 ~ 44 % 만 피해 표준 Low(82 ~ 88 %)보다 훨씬 약했다
				if (!bBotStarted)
				{
					Release(PC);
					TArray<FString> Rest(S);
					Rest.RemoveAt(0);
					GEngine->Exec(Live, *(TEXT("Grim.Bot.Here ") + FString::Join(Rest, TEXT(" "))));
					bBotStarted = true;
				}
				else if (T > 0.5 && !GrimPlaytestBot::IsRunning())
				{
					bBotStarted = false;
					bDone = true;
				}
			}
			else
			{
				bDone = true;
			}
			if (bDone)
			{
				Report(PC, FString::Join(S, TEXT(" ")) + Note);
				++Index;
				StepStart = Live->GetTimeSeconds();
			}
			return true;
		}
	};

	void RunCommand(const TArray<FString>& Args, UWorld* World)
	{
		TArray<FString> Lines;
		if (Args.Num() < 1 || !World || !FFileHelper::LoadFileToStringArray(Lines, *FPaths::ConvertRelativePathToFull(FPaths::ProjectDir(), Args[0])))
		{
			UE_LOG(LogGrimPlaytest, Warning, TEXT("사용: Grim.Play.Run <각본 파일(프로젝트 폴더 기준)>"));
			return;
		}
		TSharedRef<FRun> Run = MakeShared<FRun>();
		Run->World = World;
		Run->RunStart = Run->StepStart = World->GetTimeSeconds();
		for (const FString& Line : Lines)
		{
			TArray<FString> Parts;
			Line.ParseIntoArrayWS(Parts);
			if (Parts.Num() > 0 && !Parts[0].StartsWith(TEXT("#")))
			{
				Run->Steps.Add(Parts);
			}
		}
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Run](float) { return Run->Tick(); }));
	}

	FAutoConsoleCommandWithWorldAndArgs GRunCommand(
		TEXT("Grim.Play.Run"),
		TEXT("각본 파일대로 키 · 마우스 입력만으로 해 본다(콘솔 이동 없이 되는지 보기). 줄: walk X Y [닿음] · look 요 피치 · pitch 피치 · key 키 [초] · wait 초 · shot 파일"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&RunCommand));
}

#endif
