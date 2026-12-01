#include "Factions/GrimDialogueWidget.h"
#include "Factions/GrimFactionTypes.h"
#include "Factions/GrimTowerNPC.h"
#include "Factions/GrimShopComponent.h"
#include "Factions/GrimShopSettings.h"
#include "Items/GrimInventoryComponent.h"
#include "Items/GrimItemSettings.h"
#include "Quest/GrimQuestComponent.h"
#include "UI/GrimUIData.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/ScrollBox.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"

#define LOCTEXT_NAMESPACE "GrimDialogue"

namespace GrimDialogueWidgetLocal
{
	const FLinearColor PanelColor(0.05f, 0.05f, 0.09f, 0.85f);
	const FLinearColor NameColor(1.f, 0.85f, 0.45f);
	const FLinearColor TextColor(0.95f, 0.95f, 0.95f);
	const FLinearColor FaintColor(0.7f, 0.7f, 0.75f);
	const FLinearColor ButtonColor(0.2f, 0.22f, 0.35f);
	const FLinearColor SellColor(0.22f, 0.32f, 0.22f);
	const FLinearColor DisabledColor(0.16f, 0.16f, 0.18f);
	const FLinearColor CoinColor(1.f, 0.82f, 0.35f);
	constexpr float ShopMaxHeight = 340.f;
	constexpr float PanelWidth = 760.f;
}

TSharedRef<SWidget> UGrimDialogueWidget::RebuildWidget()
{
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		BuildTree();
	}
	return Super::RebuildWidget();
}

void UGrimDialogueWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(true);
}

void UGrimDialogueWidget::BuildTree()
{
	using namespace GrimDialogueWidgetLocal;

	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("Root"));
	WidgetTree->RootWidget = Canvas;

	// 안내 한 줄(다가가면)
	PromptText = GrimUIData::MakeText(WidgetTree, FText::GetEmpty(), 16, TextColor, true);
	UCanvasPanelSlot* PromptSlot = Canvas->AddChildToCanvas(PromptText);
	PromptSlot->SetAnchors(FAnchors(0.5f, 1.f));
	PromptSlot->SetAlignment(FVector2D(0.5f, 1.f));
	PromptSlot->SetPosition(FVector2D(0.f, -230.f));
	PromptSlot->SetAutoSize(true);
	PromptText->SetVisibility(ESlateVisibility::Collapsed);

	// 대화 패널
	UBorder* Border = GrimUIData::MakeBorder(WidgetTree, PanelColor, FMargin(20.f, 14.f));
	Panel = GrimUIData::MakeSizeBox(WidgetTree, Border, PanelWidth, 0.f);
	UCanvasPanelSlot* PanelSlot = Canvas->AddChildToCanvas(Panel);
	PanelSlot->SetAnchors(FAnchors(0.5f, 1.f));
	PanelSlot->SetAlignment(FVector2D(0.5f, 1.f));
	PanelSlot->SetPosition(FVector2D(0.f, -40.f));
	PanelSlot->SetAutoSize(true);
	Panel->SetVisibility(ESlateVisibility::Collapsed);

	UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Border->SetContent(Column);
	NameText = GrimUIData::MakeText(WidgetTree, FText::GetEmpty(), 19, NameColor, true);
	Column->AddChildToVerticalBox(NameText);
	TitleText = GrimUIData::MakeText(WidgetTree, FText::GetEmpty(), 12, FaintColor);
	Column->AddChildToVerticalBox(TitleText)->SetPadding(FMargin(0.f, 0.f, 0.f, 8.f));
	LineText = GrimUIData::MakeText(WidgetTree, FText::GetEmpty(), 16, TextColor);
	LineText->SetAutoWrapText(true);
	Column->AddChildToVerticalBox(LineText)->SetPadding(FMargin(0.f, 0.f, 0.f, 8.f));
	MenuBox = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Column->AddChildToVerticalBox(MenuBox);
	// 상점 창(Q317): 목록이 길면 굴린다
	ShopBox = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	ShopScroll = WidgetTree->ConstructWidget<UScrollBox>(UScrollBox::StaticClass());
	ShopScroll->AddChild(ShopBox);
	USizeBox* ShopSize = GrimUIData::MakeSizeBox(WidgetTree, ShopScroll, PanelWidth - 40.f, 0.f);
	ShopSize->ClearHeightOverride();
	ShopSize->SetMaxDesiredHeight(ShopMaxHeight);
	Column->AddChildToVerticalBox(ShopSize);
	ShopScroll->SetVisibility(ESlateVisibility::Collapsed);
	HintText = GrimUIData::MakeText(WidgetTree, FText::GetEmpty(), 11, FaintColor);
	Column->AddChildToVerticalBox(HintText)->SetPadding(FMargin(0.f, 6.f, 0.f, 0.f));
}

void UGrimDialogueWidget::NativeDestruct()
{
	if (UGrimQuestComponent* Quest = BoundQuest.Get())
	{
		Quest->OnNpcResponse.Remove(ResponseHandle);
	}
	UnbindShopSources();
	Super::NativeDestruct();
}

void UGrimDialogueWidget::ShowPrompt(const FText& Text)
{
	if (PromptText && Phase == EPhase::Closed)
	{
		PromptText->SetText(Text);
		PromptText->SetVisibility(ESlateVisibility::HitTestInvisible);
	}
}

void UGrimDialogueWidget::HidePrompt()
{
	if (PromptText)
	{
		PromptText->SetVisibility(ESlateVisibility::Collapsed);
	}
}

UGrimQuestComponent* UGrimDialogueWidget::GetQuest() const
{
	return UGrimQuestComponent::FindForController(GetOwningPlayer());
}

void UGrimDialogueWidget::OpenConversation(AGrimTowerNPC* InNpc)
{
	UGrimQuestComponent* Quest = GetQuest();
	if (!InNpc || !Quest || !Panel)
	{
		return;
	}
	Npc = InNpc;
	if (BoundQuest.Get() != Quest)
	{
		if (UGrimQuestComponent* Old = BoundQuest.Get())
		{
			Old->OnNpcResponse.Remove(ResponseHandle);
		}
		BoundQuest = Quest;
		ResponseHandle = Quest->OnNpcResponse.AddUObject(this, &UGrimDialogueWidget::HandleNpcResponse);
	}

	NameText->SetText(InNpc->GetDisplayName());
	const FGrimNpcDef* Def = InNpc->GetNpcDef();
	TitleText->SetText(Def ? FText::FromString(Def->Title) : FText::GetEmpty());
	HidePrompt();
	Panel->SetVisibility(ESlateVisibility::Visible);

	if (APlayerController* PlayerController = GetOwningPlayer())
	{
		PlayerController->SetShowMouseCursor(true);
	}
	SetFocusToSelf();

	TArray<FString> Lines;
	InNpc->BuildLines(GrimDialogueContexts::Talk, Quest->GetLog(), Lines);
	ShowLines(Lines, EAfterLines::FinishTalk);
}

void UGrimDialogueWidget::SetFocusToSelf()
{
	if (APlayerController* PlayerController = GetOwningPlayer())
	{
		FInputModeUIOnly Mode;
		Mode.SetWidgetToFocus(TakeWidget());
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		PlayerController->SetInputMode(Mode);
	}
}

void UGrimDialogueWidget::CloseConversation()
{
	if (Phase == EPhase::Closed)
	{
		return;
	}
	Phase = EPhase::Closed;
	PendingLines.Reset();
	MenuServices.Reset();
	ShopEntries.Reset();
	bShopBusy = false;
	UnbindShopSources();
	if (MenuBox)
	{
		MenuBox->ClearChildren();
	}
	if (ShopScroll)
	{
		ShopScroll->SetVisibility(ESlateVisibility::Collapsed);
	}
	if (Panel)
	{
		Panel->SetVisibility(ESlateVisibility::Collapsed);
	}
	if (APlayerController* PlayerController = GetOwningPlayer())
	{
		PlayerController->SetInputMode(FInputModeGameOnly());
		PlayerController->SetShowMouseCursor(false);
	}
	if (AGrimTowerNPC* TowerNpc = Npc.Get())
	{
		TowerNpc->BlockReopenFor(0.4f);
	}
}

void UGrimDialogueWidget::ShowLines(const TArray<FString>& Lines, EAfterLines After)
{
	PendingLines = Lines;
	LineIndex = 0;
	AfterLines = After;
	Phase = EPhase::Lines;
	MenuBox->ClearChildren();
	ShowCurrentLine();
}

void UGrimDialogueWidget::ShowCurrentLine()
{
	LineText->SetText(PendingLines.IsValidIndex(LineIndex) ? FText::FromString(PendingLines[LineIndex]) : FText::GetEmpty());
	const bool bLast = LineIndex >= PendingLines.Num() - 1;
	HintText->SetText(bLast ? LOCTEXT("HintLast", "[F] 계속    [Esc] 닫기") : LOCTEXT("HintNext", "[F] 다음    [Esc] 닫기"));
}

void UGrimDialogueWidget::Advance()
{
	if (Phase == EPhase::Menu)
	{
		CloseConversation();
		return;
	}
	if (Phase == EPhase::Shop)
	{
		// 상점 창에서 F = 메뉴로 돌아간다
		ShowMenu();
		return;
	}
	if (Phase != EPhase::Lines)
	{
		return;
	}
	if (LineIndex < PendingLines.Num() - 1)
	{
		++LineIndex;
		ShowCurrentLine();
		return;
	}

	AGrimTowerNPC* TowerNpc = Npc.Get();
	UGrimQuestComponent* Quest = GetQuest();
	if (!TowerNpc || !Quest)
	{
		CloseConversation();
		return;
	}
	if (AfterLines == EAfterLines::Close)
	{
		CloseConversation();
		return;
	}
	if (AfterLines == EAfterLines::FinishTalk)
	{
		Quest->RequestNpc(TowerNpc, GrimDialogueContexts::Talk);
	}
	const FGrimNpcDef* Def = TowerNpc->GetNpcDef();
	if (Def && Def->Services.Num() > 0)
	{
		ShowMenu();
	}
	else
	{
		CloseConversation();
	}
}

void UGrimDialogueWidget::ShowMenu()
{
	using namespace GrimDialogueWidgetLocal;
	AGrimTowerNPC* TowerNpc = Npc.Get();
	UGrimQuestComponent* Quest = GetQuest();
	const FGrimNpcDef* Def = TowerNpc ? TowerNpc->GetNpcDef() : nullptr;
	if (!Def || !Quest)
	{
		CloseConversation();
		return;
	}
	Phase = EPhase::Menu;
	bShopBusy = false;
	UnbindShopSources();
	ShopScroll->SetVisibility(ESlateVisibility::Collapsed);
	TArray<FString> Header;
	TowerNpc->BuildLines(GrimDialogueContexts::Menu, Quest->GetLog(), Header);
	LineText->SetText(FText::FromString(Header.Num() > 0 ? Header[0] : FString()));

	MenuServices = Def->Services;
	MenuBox->ClearChildren();
	for (int32 Index = 0; Index < MenuServices.Num(); ++Index)
	{
		UGrimIdButton* Button = WidgetTree->ConstructWidget<UGrimIdButton>(UGrimIdButton::StaticClass());
		Button->Id = Index;
		Button->Bind();
		Button->OnIdClicked.BindUObject(this, &UGrimDialogueWidget::ChooseService);
		Button->SetBackgroundColor(ButtonColor);
		const FString Label = Def->ServiceLabels.IsValidIndex(Index) ? Def->ServiceLabels[Index] : MenuServices[Index].ToString();
		Button->SetContent(GrimUIData::MakeText(WidgetTree, FText::FromString(FString::Printf(TEXT("%d. %s"), Index + 1, *Label)), 15, TextColor));
		MenuBox->AddChildToVerticalBox(Button)->SetPadding(FMargin(0.f, 2.f));
	}
	HintText->SetText(LOCTEXT("HintMenu", "[1~9] 고르기    [F] · [Esc] 닫기"));
	SetFocusToSelf();
}

void UGrimDialogueWidget::ChooseService(int32 Index)
{
	if (Phase != EPhase::Menu || !MenuServices.IsValidIndex(Index))
	{
		return;
	}
	AGrimTowerNPC* TowerNpc = Npc.Get();
	UGrimQuestComponent* Quest = GetQuest();
	if (!TowerNpc || !Quest)
	{
		CloseConversation();
		return;
	}
	Phase = EPhase::Waiting;
	MenuBox->ClearChildren();
	LineText->SetText(FText::FromString(TEXT("...")));
	HintText->SetText(FText::GetEmpty());
	SetFocusToSelf();
	Quest->RequestNpc(TowerNpc, MenuServices[Index]);
}

void UGrimDialogueWidget::HandleNpcResponse(UGrimQuestComponent* Quest, AActor* ResponseNpc, FName Context)
{
	AGrimTowerNPC* TowerNpc = Npc.Get();
	if (Phase == EPhase::Closed || !TowerNpc || (ResponseNpc && ResponseNpc != TowerNpc))
	{
		return;
	}
	TArray<FString> Lines;
	TowerNpc->BuildLines(Context, Quest->GetLog(), Lines);
	// 상점 창을 연다 · 상점 창에서 사고판 답은 창 안에 한 줄로(창을 닫지 않는다)
	if (Context == GrimDialogueContexts::ShopOpen)
	{
		OpenShop(Lines.Num() > 0 ? Lines[0] : FString());
		return;
	}
	if (Phase == EPhase::Shop)
	{
		bShopBusy = false;
		LineText->SetText(FText::FromString(FString::Join(Lines, TEXT(" "))));
		RefreshShop();
		return;
	}
	// 시험이 시작되면 메뉴로 돌아가지 않고 닫는다(시험의 방으로 간다).
	ShowLines(Lines, Context == GrimDialogueContexts::TrialStarted ? EAfterLines::Close : EAfterLines::BackToMenu);
}

// ───────────────────────── 상점 창(Q317 · Q318) ─────────────────────────

void UGrimDialogueWidget::BindShopSources()
{
	APlayerController* PlayerController = GetOwningPlayer();
	UGrimInventoryComponent* Inventory = PlayerController ? UGrimInventoryComponent::FindForActor(PlayerController) : nullptr;
	UGrimShopComponent* ShopLedger = PlayerController ? UGrimShopComponent::FindForActor(PlayerController) : nullptr;
	if (Inventory && BoundInventory.Get() != Inventory)
	{
		if (UGrimInventoryComponent* Old = BoundInventory.Get())
		{
			Old->OnInventoryChanged.Remove(InventoryHandle);
		}
		BoundInventory = Inventory;
		InventoryHandle = Inventory->OnInventoryChanged.AddUObject(this, &UGrimDialogueWidget::HandleInventoryChanged);
	}
	if (ShopLedger && BoundShop.Get() != ShopLedger)
	{
		if (UGrimShopComponent* Old = BoundShop.Get())
		{
			Old->OnLedgerChanged.Remove(LedgerHandle);
		}
		BoundShop = ShopLedger;
		LedgerHandle = ShopLedger->OnLedgerChanged.AddUObject(this, &UGrimDialogueWidget::HandleLedgerChanged);
	}
}

void UGrimDialogueWidget::UnbindShopSources()
{
	if (UGrimInventoryComponent* Inventory = BoundInventory.Get())
	{
		Inventory->OnInventoryChanged.Remove(InventoryHandle);
	}
	if (UGrimShopComponent* ShopLedger = BoundShop.Get())
	{
		ShopLedger->OnLedgerChanged.Remove(LedgerHandle);
	}
	BoundInventory.Reset();
	BoundShop.Reset();
}

void UGrimDialogueWidget::HandleInventoryChanged(UGrimInventoryComponent* Inventory)
{
	HandleShopDataChanged();
}

void UGrimDialogueWidget::HandleLedgerChanged(UGrimShopComponent* ShopLedger)
{
	HandleShopDataChanged();
}

void UGrimDialogueWidget::HandleShopDataChanged()
{
	if (Phase == EPhase::Shop)
	{
		RefreshShop();
	}
}

void UGrimDialogueWidget::OpenShop(const FString& Header)
{
	Phase = EPhase::Shop;
	bShopBusy = false;
	MenuBox->ClearChildren();
	LineText->SetText(FText::FromString(Header));
	HintText->SetText(LOCTEXT("HintShop", "[클릭 · 1~9] 사기 · 팔기 하나    [F] 메뉴로    [Esc] 닫기"));
	ShopScroll->SetVisibility(ESlateVisibility::Visible);
	BindShopSources();
	RefreshShop();
	SetFocusToSelf();
}

void UGrimDialogueWidget::RefreshShop()
{
	using namespace GrimDialogueWidgetLocal;
	ShopBox->ClearChildren();
	ShopEntries.Reset();
	const FGrimItemDatabase& Database = UGrimItemSettings::GetDatabase();
	const UGrimShopSettings* Shop = UGrimShopSettings::Get();
	const UGrimInventoryComponent* Inventory = BoundInventory.Get();
	const UGrimShopComponent* ShopLedger = BoundShop.Get();
	const int32 Coins = Inventory ? Inventory->CountOf(Shop->CurrencyItem) : 0;
	auto NameOf = [&Database](FName ItemId)
	{
		const FGrimItemDefinition* Def = Database.Find(ItemId);
		return Def ? Def->Row.DisplayName : ItemId.ToString();
	};
	auto AddRow = [this](const FString& Text, const FLinearColor& Color, bool bEnabled)
	{
		const int32 Index = ShopEntries.Num() - 1;
		UGrimIdButton* Button = WidgetTree->ConstructWidget<UGrimIdButton>(UGrimIdButton::StaticClass());
		Button->Id = Index;
		Button->Bind();
		Button->OnIdClicked.BindUObject(this, &UGrimDialogueWidget::ChooseShopEntry);
		Button->SetBackgroundColor(bEnabled ? Color : DisabledColor);
		Button->SetIsEnabled(bEnabled && !bShopBusy);
		const FString Numbered = Index < 9 ? FString::Printf(TEXT("%d. %s"), Index + 1, *Text) : FString::Printf(TEXT("    %s"), *Text);
		Button->SetContent(GrimUIData::MakeText(WidgetTree, FText::FromString(Numbered), 14, TextColor));
		ShopBox->AddChildToVerticalBox(Button)->SetPadding(FMargin(0.f, 1.f));
	};
	auto AddHeader = [this](const FText& Text, const FLinearColor& Color)
	{
		ShopBox->AddChildToVerticalBox(GrimUIData::MakeText(WidgetTree, Text, 13, Color, true))->SetPadding(FMargin(0.f, 6.f, 0.f, 2.f));
	};

	AddHeader(FText::Format(LOCTEXT("Wallet", "가진 솔: {0}"), Coins), CoinColor);

	// 사기 — 서고지기 목록(스킬북 목록 TowerShop + ini Prices)
	AddHeader(LOCTEXT("BuyHeader", "사기"), NameColor);
	for (const FGrimShopPrice& Entry : GrimTowerShop::GetCatalog())
	{
		ShopEntries.Add({ false, Entry.ItemId });
		AddRow(FString::Printf(TEXT("%s — %d 솔"), *NameOf(Entry.ItemId), Entry.Price), ButtonColor, Coins >= Entry.Price);
	}

	// 팔기 — 가방에서 SellSol 이 있는 물건(같은 것은 한 줄)
	AddHeader(LOCTEXT("SellHeader", "팔기 (같은 물건을 하루에 많이 팔면 값이 내려간다)"), NameColor);
	TArray<FName> Seen;
	if (Inventory)
	{
		for (const FGrimItemInstance& BagSlot : Inventory->GetSlots())
		{
			const FGrimItemDefinition* Def = BagSlot.IsEmpty() ? nullptr : Database.Find(BagSlot.ItemId);
			if (!Def || Def->Row.SellSol <= 0 || BagSlot.ItemId == Shop->CurrencyItem || Seen.Contains(BagSlot.ItemId))
			{
				continue;
			}
			Seen.Add(BagSlot.ItemId);
			const int32 Price = ShopLedger ? ShopLedger->GetSellPriceNow(BagSlot.ItemId) : Def->Row.SellSol;
			const FString Fall = Price < Def->Row.SellSol ? FString::Printf(TEXT(" (제값 %d)"), Def->Row.SellSol) : FString();
			ShopEntries.Add({ true, BagSlot.ItemId });
			AddRow(FString::Printf(TEXT("%s ×%d — %d 솔%s"), *NameOf(BagSlot.ItemId), Inventory->CountOf(BagSlot.ItemId), Price, *Fall), SellColor, true);
		}
	}
	if (Seen.Num() == 0)
	{
		ShopBox->AddChildToVerticalBox(GrimUIData::MakeText(WidgetTree, LOCTEXT("NothingToSell", "가방에 팔 만한 것이 없다 — 채집물 · 생물 재료 · 물약을 가져오너라"), 13, FaintColor));
	}
}

void UGrimDialogueWidget::ChooseShopEntry(int32 Index)
{
	AGrimTowerNPC* TowerNpc = Npc.Get();
	UGrimQuestComponent* Quest = GetQuest();
	if (Phase != EPhase::Shop || bShopBusy || !ShopEntries.IsValidIndex(Index) || !TowerNpc || !Quest)
	{
		return;
	}
	const FShopEntry Entry = ShopEntries[Index];
	bShopBusy = true;
	LineText->SetText(FText::FromString(TEXT("...")));
	RefreshShop();
	// 서버 판정(값 · 솔 · 가방 · 하루 판 수) — 답은 HandleNpcResponse 로
	Quest->RequestNpc(TowerNpc, FName(*FString::Printf(TEXT("%s:%s"), Entry.bSell ? TEXT("Sell") : TEXT("Buy"), *Entry.ItemId.ToString())));
}


FReply UGrimDialogueWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	if (Phase == EPhase::Closed)
	{
		return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
	}
	const FKey Key = InKeyEvent.GetKey();
	if (Key == EKeys::Escape || Key == EKeys::Tab)
	{
		CloseConversation();
		return FReply::Handled();
	}
	if (Key == EKeys::F || Key == EKeys::SpaceBar || Key == EKeys::Enter)
	{
		Advance();
		return FReply::Handled();
	}
	if (Phase == EPhase::Menu || Phase == EPhase::Shop)
	{
		static const FKey NumberKeys[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine };
		for (int32 Index = 0; Index < UE_ARRAY_COUNT(NumberKeys); ++Index)
		{
			if (Key == NumberKeys[Index])
			{
				if (Phase == EPhase::Menu)
				{
					ChooseService(Index);
				}
				else
				{
					ChooseShopEntry(Index);
				}
				return FReply::Handled();
			}
		}
	}
	return FReply::Handled();
}

#undef LOCTEXT_NAMESPACE
