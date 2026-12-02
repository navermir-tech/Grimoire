#include "Companion/GrimCompanionControls.h"
#include "Companion/GrimCompanionComponent.h"
#include "Companion/GrimCompanionSettings.h"
#include "Companion/GrimGemew.h"
#include "Core/GrimInteractable.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "InputCoreTypes.h"
#include "Items/GrimCookingPot.h"
#include "Items/GrimInventoryComponent.h"
#include "Items/GrimItemPickup.h"
#include "Items/GrimItemSettings.h"
#include "Misc/App.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SEditableTextBox.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SCanvas.h"
#include "Widgets/Text/STextBlock.h"

namespace GrimCompanionControlsLocal
{
	const FLinearColor CellColor(0.03f, 0.03f, 0.07f, 0.72f);
	const FLinearColor CellHighlight(0.55f, 0.85f, 0.95f, 0.9f);

	/** 로그 머리 — 리슨 서버 호스트 · 혼자는 Server, 원격 클라이언트는 Client */
	const TCHAR* Role(const UObject* Context)
	{
		const UWorld* World = Context ? Context->GetWorld() : nullptr;
		return World && World->GetNetMode() == NM_Client ? TEXT("Client") : TEXT("Server");
	}

	FSlateFontInfo Font(int32 Size)
	{
		FSlateFontInfo Info = FCoreStyle::GetDefaultFontStyle(TEXT("Regular"), Size);
		Info.OutlineSettings.OutlineSize = 1;
		Info.OutlineSettings.OutlineColor = FLinearColor(0.f, 0.f, 0.f, 0.8f);
		return Info;
	}

	/** 칸 자리(가운데 기준, 위부터 시계 방향) */
	FVector2D CellOffset(EGrimGemewMenuChoice Choice, float Radius)
	{
		switch (Choice)
		{
		case EGrimGemewMenuChoice::Pet: return FVector2D(0.f, -Radius);
		case EGrimGemewMenuChoice::WaitOrFollow: return FVector2D(Radius, 0.f);
		case EGrimGemewMenuChoice::Feed: return FVector2D(0.f, Radius);
		case EGrimGemewMenuChoice::Name: return FVector2D(-Radius, 0.f);
		default: return FVector2D::ZeroVector;
		}
	}
}

FGrimCompanionControls::FGrimCompanionControls(UGrimCompanionComponent* InOwner)
	: Owner(InOwner)
{
}

FGrimCompanionControls::~FGrimCompanionControls()
{
	if (GEngine && GEngine->GameViewport)
	{
		if (MenuWidget.IsValid() && MenuWidget.Get() != &SNullWidget::NullWidget.Get())
		{
			GEngine->GameViewport->RemoveViewportWidgetContent(MenuWidget.ToSharedRef());
		}
		if (NameWidget.IsValid() && NameWidget.Get() != &SNullWidget::NullWidget.Get())
		{
			GEngine->GameViewport->RemoveViewportWidgetContent(NameWidget.ToSharedRef());
		}
	}
}

const TCHAR* FGrimCompanionControls::ChoiceName(EGrimGemewMenuChoice Choice)
{
	switch (Choice)
	{
	case EGrimGemewMenuChoice::Pet: return TEXT("Pet");
	case EGrimGemewMenuChoice::WaitOrFollow: return TEXT("WaitOrFollow");
	case EGrimGemewMenuChoice::Feed: return TEXT("Feed");
	case EGrimGemewMenuChoice::Name: return TEXT("Name");
	default: return TEXT("None");
	}
}

FString FGrimCompanionControls::ChoiceLabel(EGrimGemewMenuChoice Choice) const
{
	const UGrimCompanionComponent* Comp = Owner.Get();
	const AGrimGemew* Gemew = Comp ? Comp->GetGemew() : nullptr;
	switch (Choice)
	{
	case EGrimGemewMenuChoice::Pet: return TEXT("1 쓰다듬기");
	case EGrimGemewMenuChoice::WaitOrFollow: return Gemew && Gemew->GetState() == EGrimGemewState::Wait ? TEXT("2 따라와") : TEXT("2 기다려");
	case EGrimGemewMenuChoice::Feed: return TEXT("3 먹이");
	case EGrimGemewMenuChoice::Name: return TEXT("4 이름");
	default: return FString();
	}
}

bool FGrimCompanionControls::IsInteractDown(APlayerController* PC) const
{
	const bool bSim = SimDownUntil >= 0.0 && PC->GetWorld()->GetRealTimeSeconds() < SimDownUntil;
	return bSim || PC->IsInputKeyDown(UGrimItemSettings::Get()->InteractKey);
}

bool FGrimCompanionControls::IsGemewTheTarget(APlayerController* PC) const
{
	const UGrimCompanionComponent* Comp = Owner.Get();
	AGrimGemew* Gemew = Comp ? Comp->GetGemew() : nullptr;
	const APawn* Pawn = PC->GetPawn();
	if (!Gemew || !Pawn)
	{
		return false;
	}
	// 가방 위젯과 같은 차례 — 주울 것 · 냄비가 먼저, 그다음 F 대상 중 가장 가까운 것
	if (AGrimItemPickup::FindNearestReachable(Pawn) || AGrimCookingPot::FindNearestReachable(Pawn))
	{
		return false;
	}
	const UGrimInteractableSubsystem* Interactables = PC->GetWorld()->GetSubsystem<UGrimInteractableSubsystem>();
	FGrimInteractionOffer Offer;
	return Interactables && Interactables->FindBest(Pawn, Offer) == Gemew;
}

void FGrimCompanionControls::SimulateHold(float Seconds, EGrimGemewMenuChoice Pick)
{
	if (const UGrimCompanionComponent* Comp = Owner.Get(); Comp && Comp->GetWorld())
	{
		SimDownUntil = Comp->GetWorld()->GetRealTimeSeconds() + FMath::Max(0.05f, Seconds);
		SimPick = Pick;
	}
}

void FGrimCompanionControls::Tick(APlayerController* PC, float DeltaSeconds)
{
	UGrimCompanionComponent* Comp = Owner.Get();
	if (!Comp || !PC || IsNameWindowOpen())
	{
		bWasDown = false;
		return;
	}
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	const double Now = PC->GetWorld()->GetRealTimeSeconds();
	const bool bDown = IsInteractDown(PC);
	const bool bPressed = bDown && !bWasDown;
	const bool bReleased = !bDown && bWasDown;
	bWasDown = bDown;

	// 가방 · 다른 창이 커서를 띄웠으면 F 는 그쪽 몫
	if (bPressed && !PC->ShouldShowMouseCursor() && IsGemewTheTarget(PC))
	{
		bArmed = true;
		PressTime = Now;
	}
	if (!bArmed)
	{
		return;
	}
	if (bDown && !IsMenuOpen() && Now - PressTime >= Settings->MenuHoldSeconds)
	{
		OpenMenu(PC);
	}
	if (IsMenuOpen())
	{
		float DX = 0.f;
		float DY = 0.f;
		PC->GetInputMouseDelta(DX, DY);
		MouseSum += FVector2D(DX, DY);
		const float Limit = Settings->MenuDeadZone * 3.f;
		if (MouseSum.Size() > Limit)
		{
			MouseSum = MouseSum.GetSafeNormal() * Limit;
		}
		EGrimGemewMenuChoice Pick = EGrimGemewMenuChoice::None;
		if (MouseSum.Size() >= Settings->MenuDeadZone)
		{
			// 마우스 Y 는 위가 +
			Pick = FMath::Abs(MouseSum.X) > FMath::Abs(MouseSum.Y)
				? (MouseSum.X > 0.f ? EGrimGemewMenuChoice::WaitOrFollow : EGrimGemewMenuChoice::Name)
				: (MouseSum.Y > 0.f ? EGrimGemewMenuChoice::Pet : EGrimGemewMenuChoice::Feed);
		}
		const FKey NumberKeys[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four };
		for (int32 i = 0; i < UE_ARRAY_COUNT(NumberKeys); ++i)
		{
			if (PC->WasInputKeyJustPressed(NumberKeys[i]))
			{
				const EGrimGemewMenuChoice Choice = static_cast<EGrimGemewMenuChoice>(i);
				CloseMenu(PC);
				bArmed = false;
				Execute(PC, Choice);
				return;
			}
		}
		if (SimPick != EGrimGemewMenuChoice::None)
		{
			Pick = SimPick;
		}
		if (Pick != Highlighted)
		{
			Highlighted = Pick;
			RefreshMenu();
		}
		if (bReleased)
		{
			const EGrimGemewMenuChoice Choice = Highlighted;
			CloseMenu(PC);
			bArmed = false;
			if (Choice == EGrimGemewMenuChoice::None)
			{
				UE_LOG(LogGrimCompanion, Display, TEXT("[%s] 젬냥 메뉴 닫음(고르지 않음)"), GrimCompanionControlsLocal::Role(Owner.Get()));
			}
			else
			{
				Execute(PC, Choice);
			}
		}
		return;
	}
	if (bReleased)
	{
		// 짧게 = 쓰다듬기(가방 위젯의 F 는 주인 젬냥을 서버에서 건너뛴다 — AGrimGemew::Interact)
		bArmed = false;
		UE_LOG(LogGrimCompanion, Display, TEXT("[%s] 젬냥 F 짧게(%.2f 초) → 쓰다듬기"), GrimCompanionControlsLocal::Role(Owner.Get()), Now - PressTime);
		Execute(PC, EGrimGemewMenuChoice::Pet);
	}
}

void FGrimCompanionControls::Execute(APlayerController* PC, EGrimGemewMenuChoice Choice)
{
	UGrimCompanionComponent* Comp = Owner.Get();
	if (!Comp)
	{
		return;
	}
	const AGrimGemew* Gemew = Comp->GetGemew();
	UE_LOG(LogGrimCompanion, Display, TEXT("[%s] 젬냥 조작 %s"), GrimCompanionControlsLocal::Role(Owner.Get()), ChoiceName(Choice));
	switch (Choice)
	{
	case EGrimGemewMenuChoice::Pet:
		Comp->Server_Command(TEXT("Pet"));
		break;
	case EGrimGemewMenuChoice::WaitOrFollow:
		Comp->Server_Command(Gemew && Gemew->GetState() == EGrimGemewState::Wait ? FName(TEXT("Follow")) : FName(TEXT("Wait")));
		break;
	case EGrimGemewMenuChoice::Feed:
		if (const FName Food = PickFood(); !Food.IsNone())
		{
			Comp->Server_Feed(Food);
		}
		else
		{
			Comp->ShowHint(TEXT("가방에 줄 먹이가 없다."));
		}
		break;
	case EGrimGemewMenuChoice::Name:
		OpenNameWindow(PC);
		break;
	default:
		break;
	}
}

FName FGrimCompanionControls::PickFood() const
{
	const UGrimCompanionComponent* Comp = Owner.Get();
	const UGrimInventoryComponent* Bag = Comp ? UGrimInventoryComponent::FindForActor(Comp->GetOwner()) : nullptr;
	if (!Bag)
	{
		return NAME_None;
	}
	// 좋아하는 것 먼저(설정 차례), 없으면 가방 앞쪽의 음식
	for (const FName& Favorite : UGrimCompanionSettings::Get()->FavoriteFoods)
	{
		if (Bag->CountOf(Favorite) > 0)
		{
			return Favorite;
		}
	}
	for (const FGrimItemInstance& Slot : Bag->GetSlots())
	{
		if (Slot.Count <= 0 || Slot.ItemId.IsNone())
		{
			continue;
		}
		if (const FGrimItemDefinition* Def = UGrimItemSettings::GetDatabase().Find(Slot.ItemId); Def && Def->Row.Kind == EGrimItemKind::Food)
		{
			return Slot.ItemId;
		}
	}
	return NAME_None;
}

// ───────────────────────── 원형 메뉴 ─────────────────────────

void FGrimCompanionControls::OpenMenu(APlayerController* PC)
{
	MouseSum = FVector2D::ZeroVector;
	Highlighted = EGrimGemewMenuChoice::None;
	PC->SetIgnoreLookInput(true);
	UE_LOG(LogGrimCompanion, Display, TEXT("[%s] 젬냥 F 길게 → 동행 메뉴"), GrimCompanionControlsLocal::Role(Owner.Get()));
	ULocalPlayer* LocalPlayer = PC->GetLocalPlayer();
	if (!LocalPlayer || !FApp::CanEverRender() || !GEngine || !GEngine->GameViewport)
	{
		MenuWidget = SNullWidget::NullWidget; // 그리지 않는 기기(점검)도 같은 길
		return;
	}
	using namespace GrimCompanionControlsLocal;
	const float Radius = UGrimCompanionSettings::Get()->MenuRadius;
	const FVector2D CellSize(150.f, 46.f);
	const FVector2D Half(Radius + CellSize.X, Radius + CellSize.Y);
	TSharedRef<SCanvas> Canvas = SNew(SCanvas);
	MenuCells.Reset();
	MenuTexts.Reset();
	for (int32 i = 0; i < static_cast<int32>(EGrimGemewMenuChoice::Num); ++i)
	{
		const EGrimGemewMenuChoice Choice = static_cast<EGrimGemewMenuChoice>(i);
		TSharedPtr<SBorder> Cell;
		TSharedPtr<STextBlock> Text;
		Canvas->AddSlot()
			.Position(Half + CellOffset(Choice, Radius))
			.Size(CellSize)
			.HAlign(HAlign_Center)
			.VAlign(VAlign_Center)
			[
				SAssignNew(Cell, SBorder)
				.BorderImage(FCoreStyle::Get().GetBrush(TEXT("WhiteBrush")))
				.BorderBackgroundColor(CellColor)
				.HAlign(HAlign_Center)
				.VAlign(VAlign_Center)
				[
					SAssignNew(Text, STextBlock)
					.Font(Font(17))
					.ColorAndOpacity(FLinearColor(1.f, 0.95f, 0.98f))
					.Text(FText::FromString(ChoiceLabel(Choice)))
				]
			];
		MenuCells.Add(Cell);
		MenuTexts.Add(Text);
	}
	Canvas->AddSlot()
		.Position(Half)
		.Size(FVector2D(220.f, 60.f))
		.HAlign(HAlign_Center)
		.VAlign(VAlign_Center)
		[
			SNew(STextBlock)
			.Font(Font(13))
			.Justification(ETextJustify::Center)
			.ColorAndOpacity(FLinearColor(0.9f, 0.9f, 0.95f, 0.85f))
			.Text(FText::FromString(TEXT("마우스로 고르고 F 를 떼기\n(1 ~ 4)")))
		];
	MenuWidget = SNew(SBox)
		.HAlign(HAlign_Center)
		.VAlign(VAlign_Center)
		[
			SNew(SBox)
			.WidthOverride(Half.X * 2.f)
			.HeightOverride(Half.Y * 2.f)
			[
				Canvas
			]
		];
	GEngine->GameViewport->AddViewportWidgetForPlayer(LocalPlayer, MenuWidget.ToSharedRef(), 18);
	MenuWidget->SetVisibility(EVisibility::HitTestInvisible);
}

void FGrimCompanionControls::RefreshMenu()
{
	for (int32 i = 0; i < MenuCells.Num(); ++i)
	{
		const bool bOn = static_cast<EGrimGemewMenuChoice>(i) == Highlighted;
		if (MenuCells[i].IsValid())
		{
			MenuCells[i]->SetBorderBackgroundColor(bOn ? GrimCompanionControlsLocal::CellHighlight : GrimCompanionControlsLocal::CellColor);
		}
		if (MenuTexts[i].IsValid())
		{
			MenuTexts[i]->SetColorAndOpacity(bOn ? FLinearColor(0.02f, 0.02f, 0.06f) : FLinearColor(1.f, 0.95f, 0.98f));
		}
	}
	UE_LOG(LogGrimCompanion, Verbose, TEXT("[%s] 젬냥 메뉴 칸 %s"), GrimCompanionControlsLocal::Role(Owner.Get()), ChoiceName(Highlighted));
}

void FGrimCompanionControls::CloseMenu(APlayerController* PC)
{
	if (MenuWidget.IsValid() && MenuWidget.Get() != &SNullWidget::NullWidget.Get() && PC->GetLocalPlayer() && GEngine && GEngine->GameViewport)
	{
		GEngine->GameViewport->RemoveViewportWidgetForPlayer(PC->GetLocalPlayer(), MenuWidget.ToSharedRef());
	}
	MenuWidget.Reset();
	MenuCells.Reset();
	MenuTexts.Reset();
	SimPick = EGrimGemewMenuChoice::None;
	SimDownUntil = -1.0;
	PC->SetIgnoreLookInput(false);
}

// ───────────────────────── 이름 창 ─────────────────────────

void FGrimCompanionControls::SetUIInput(APlayerController* PC, bool bUI, TSharedPtr<SWidget> Focus)
{
	if (bUI)
	{
		FInputModeUIOnly Mode;
		if (Focus.IsValid())
		{
			Mode.SetWidgetToFocus(Focus);
		}
		PC->SetInputMode(Mode);
		PC->SetShowMouseCursor(true);
	}
	else
	{
		PC->SetInputMode(FInputModeGameOnly());
		PC->SetShowMouseCursor(false);
	}
}

void FGrimCompanionControls::OpenNameWindow(APlayerController* PC)
{
	UGrimCompanionComponent* Comp = Owner.Get();
	if (!Comp || !PC || IsNameWindowOpen())
	{
		return;
	}
	if (IsMenuOpen())
	{
		CloseMenu(PC);
	}
	bArmed = false;
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	UE_LOG(LogGrimCompanion, Display, TEXT("[%s] 젬냥 이름 창 열림"), GrimCompanionControlsLocal::Role(Owner.Get()));
	ULocalPlayer* LocalPlayer = PC->GetLocalPlayer();
	if (!LocalPlayer || !FApp::CanEverRender() || !GEngine || !GEngine->GameViewport)
	{
		NameWidget = SNullWidget::NullWidget; // 그리지 않는 기기(점검)는 SubmitNameForTest 로 정한다
		return;
	}
	using namespace GrimCompanionControlsLocal;
	TWeakPtr<FGrimCompanionControls> WeakThis = AsShared();
	TWeakObjectPtr<APlayerController> WeakPC = PC;
	auto Submit = [WeakThis, WeakPC](bool bKeep)
	{
		TSharedPtr<FGrimCompanionControls> This = WeakThis.Pin();
		APlayerController* Controller = WeakPC.Get();
		if (!This.IsValid() || !Controller)
		{
			return;
		}
		const FString Name = This->NameBox.IsValid() ? This->NameBox->GetText().ToString().TrimStartAndEnd() : FString();
		if (bKeep && !Name.IsEmpty())
		{
			This->SubmitNameForTest(Controller, Name);
		}
		else
		{
			This->ChooseLater(Controller);
		}
	};
	const FString Current = Comp->GetGemew() ? Comp->GetGemew()->GetPetName() : FString();
	NameWidget = SNew(SBox)
		.HAlign(HAlign_Center)
		.VAlign(VAlign_Center)
		[
			SNew(SBorder)
			.BorderImage(FCoreStyle::Get().GetBrush(TEXT("WhiteBrush")))
			.BorderBackgroundColor(FLinearColor(0.03f, 0.03f, 0.07f, 0.88f))
			.Padding(FMargin(26.f, 20.f))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
				[
					SNew(STextBlock).Font(Font(19)).ColorAndOpacity(FLinearColor(1.f, 0.94f, 0.97f))
					.Text(FText::FromString(TEXT("젬냥에게 이름을 지어 줄까?")))
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 14.f)
				[
					SNew(SBox).WidthOverride(320.f)
					[
						SAssignNew(NameBox, SEditableTextBox)
						.Font(FCoreStyle::GetDefaultFontStyle(TEXT("Regular"), 17))
						.Text(FText::FromString(Current))
						.HintText(FText::FromString(FString::Printf(TEXT("이름 (%d 글자까지)"), Settings->MaxNameLength)))
						.OnTextCommitted_Lambda([Submit](const FText&, ETextCommit::Type Commit)
						{
							if (Commit == ETextCommit::OnEnter)
							{
								Submit(true);
							}
						})
					]
				]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().Padding(6.f, 0.f)
					[
						SNew(SButton).OnClicked_Lambda([Submit]() { Submit(true); return FReply::Handled(); })
						[
							SNew(STextBlock).Font(FCoreStyle::GetDefaultFontStyle(TEXT("Regular"), 15)).Text(FText::FromString(TEXT("정하기")))
						]
					]
					+ SHorizontalBox::Slot().AutoWidth().Padding(6.f, 0.f)
					[
						SNew(SButton).OnClicked_Lambda([Submit]() { Submit(false); return FReply::Handled(); })
						[
							SNew(STextBlock).Font(FCoreStyle::GetDefaultFontStyle(TEXT("Regular"), 15)).Text(FText::FromString(TEXT("나중에")))
						]
					]
				]
			]
		];
	GEngine->GameViewport->AddViewportWidgetForPlayer(LocalPlayer, NameWidget.ToSharedRef(), 25);
	SetUIInput(PC, true, NameBox);
}

void FGrimCompanionControls::CloseNameWindow(APlayerController* PC)
{
	if (!NameWidget.IsValid())
	{
		return;
	}
	if (NameWidget.Get() != &SNullWidget::NullWidget.Get() && PC && PC->GetLocalPlayer() && GEngine && GEngine->GameViewport)
	{
		GEngine->GameViewport->RemoveViewportWidgetForPlayer(PC->GetLocalPlayer(), NameWidget.ToSharedRef());
		SetUIInput(PC, false, nullptr);
	}
	NameWidget.Reset();
	NameBox.Reset();
}

void FGrimCompanionControls::ChooseLater(APlayerController* PC)
{
	CloseNameWindow(PC);
	if (UGrimCompanionComponent* Comp = Owner.Get())
	{
		Comp->ShowHint(TEXT("이름은 젬냥 곁에서 F 를 길게 눌러 언제든 지을 수 있다."));
	}
	UE_LOG(LogGrimCompanion, Display, TEXT("[%s] 젬냥 이름 창 — 나중에"), GrimCompanionControlsLocal::Role(Owner.Get()));
}

void FGrimCompanionControls::SubmitNameForTest(APlayerController* PC, const FString& Name)
{
	UGrimCompanionComponent* Comp = Owner.Get();
	if (Comp && !Name.TrimStartAndEnd().IsEmpty())
	{
		UE_LOG(LogGrimCompanion, Display, TEXT("[%s] 젬냥 이름 창 — 「%s」 정함"), GrimCompanionControlsLocal::Role(Owner.Get()), *Name);
		Comp->Server_SetName(Name);
	}
	CloseNameWindow(PC);
}
