// 사람처럼 해 보기 — 「콘솔 없이 되는가」를 볼 때 쓴다(docs/dev/qa.md). 각본 파일의 줄을 차례로 하되, 걷기 · 시선 · 누르기를 모두
// 플레이어 컨트롤러의 키 입력(APlayerController::InputKey — 실제 키보드 · 마우스가 지나는 길)으로 넣는다. 순간이동 · 상호작용 직접 호출은 없다.
#include "Core/GrimInteractable.h"
#include "Containers/Ticker.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "InputKeyEventArgs.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

#if !UE_BUILD_SHIPPING

DEFINE_LOG_CATEGORY_STATIC(LogGrimPlaytest, Log, All);

namespace GrimPlaytestLocal
{
	/** 각본 한 번 — 줄: walk X Y [닿음 cm] · look 요 피치 · pitch 피치 · key 키 [누르는 초] · wait 초 · shot 파일 · say 글 */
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
			const double T = Live->GetTimeSeconds() - StepStart;
			auto Num = [&S](int32 I, float Default) { return S.IsValidIndex(I) ? FCString::Atof(*S[I]) : Default; };
			bool bDone = false;
			FString Note;
			if (S[0] == TEXT("walk"))
			{
				const FVector To(Num(1, 0.f), Num(2, 0.f), 0.f);
				const FVector Delta = To - PC->GetPawn()->GetActorLocation();
				Look(PC, static_cast<float>(FMath::RadiansToDegrees(FMath::Atan2(Delta.Y, Delta.X))), TOptional<float>());
				Hold(PC, EKeys::W);
				bDone = Delta.Size2D() < Num(3, 45.f);
				if (!bDone && T > 12.0)
				{
					Note = TEXT(" — 막힘(12 초)");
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
			else if (S[0] == TEXT("wait"))
			{
				bDone = T > Num(1, 1.f);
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
