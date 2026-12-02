#include "Items/GrimInventoryWidget.h"
#include "Survival/GrimSurvivalSettings.h"
#include "Items/GrimInventoryTab.h"
#include "Core/GrimInteractable.h"
#include "Base/GrimEquipmentComponent.h"
#include "Items/GrimCookingPot.h"
#include "Items/GrimItemPickup.h"
#include "Items/GrimItemSettings.h"
#include "UI/GrimUIData.h"
#include "UI/GrimUISubsystem.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/UniformGridPanel.h"
#include "Components/UniformGridSlot.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Engine/LocalPlayer.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformTime.h"

#define LOCTEXT_NAMESPACE "GrimInventory"

const FName UGrimInventoryWidget::BagTabId(TEXT("Bag"));
const FName UGrimInventoryWidget::EquipmentTabId(TEXT("Equipment"));

namespace GrimInventoryWidgetLocal // 유니티 빌드에서 이름이 부딪히지 않게
{
	const FLinearColor TitleColor(1.f, 0.85f, 0.45f);
	const FLinearColor BodyColor(0.92f, 0.92f, 0.92f);
	const FLinearColor DimColor(0.6f, 0.6f, 0.6f);
	const FLinearColor PanelColor(0.f, 0.f, 0.f, 0.6f);
	const FLinearColor PromptPanelColor(0.f, 0.f, 0.f, 0.45f);
	const FLinearColor SlotColor(0.18f, 0.16f, 0.14f, 0.95f);
	const FLinearColor SelectedColor(0.65f, 0.5f, 0.2f, 1.f);
	const FLinearColor ActionColor(0.25f, 0.22f, 0.18f, 1.f);
	constexpr int32 Columns = 6;
	constexpr float SlotWidth = 118.f;
	constexpr float SlotHeight = 52.f;

	enum EAction : int32 { ActionUse = 0, ActionDropOne = 1, ActionDropAll = 2, ActionMove = 3 };

	const FLinearColor TabColor(0.2f, 0.18f, 0.15f, 1.f);
	const FLinearColor TabActiveColor(0.65f, 0.5f, 0.2f, 1.f);

	/** 코드로 등록한 탭 클래스(RegisterTabClass) */
	TArray<TSubclassOf<UGrimInventoryTab>>& RegisteredTabClasses()
	{
		static TArray<TSubclassOf<UGrimInventoryTab>> Classes;
		return Classes;
	}

	FString InputName(const FGrimItemDatabase& Database, const FGrimRecipeInput& Input)
	{
		if (Input.bGroup)
		{
			return UGrimItemSettings::GetGroupDisplayName(Input.Id);
		}
		const FGrimItemDefinition* Def = Database.Find(Input.Id);
		return Def ? Def->GetDisplayName().ToString() : Input.Id.ToString();
	}

	FText KindName(EGrimItemKind Kind)
	{
		switch (Kind)
		{
		case EGrimItemKind::Food: return LOCTEXT("KindFood", "음식");
		case EGrimItemKind::Skillbook: return LOCTEXT("KindSkillbook", "스킬북");
		case EGrimItemKind::Tool: return LOCTEXT("KindTool", "도구");
		case EGrimItemKind::Equipment: return LOCTEXT("KindEquipment", "장비");
		case EGrimItemKind::Seed: return LOCTEXT("KindSeed", "씨앗");
		case EGrimItemKind::Potion: return LOCTEXT("KindPotion", "물약");
		default: return LOCTEXT("KindMaterial", "재료");
		}
	}
}

void UGrimInventoryWidget::SetInventory(UGrimInventoryComponent* InInventory)
{
	if (UGrimInventoryComponent* Old = Inventory.Get())
	{
		Old->OnInventoryChanged.Remove(ChangedHandle);
		Old->OnNotice.Remove(NoticeHandle);
	}
	Inventory = InInventory;
	if (InInventory)
	{
		ChangedHandle = InInventory->OnInventoryChanged.AddUObject(this, &UGrimInventoryWidget::HandleInventoryChanged);
		NoticeHandle = InInventory->OnNotice.AddUObject(this, &UGrimInventoryWidget::HandleNotice);
	}
	bBagDirty = true;
}

void UGrimInventoryWidget::NativeDestruct()
{
	if (UGrimInventoryComponent* Old = Inventory.Get())
	{
		Old->OnInventoryChanged.Remove(ChangedHandle);
		Old->OnNotice.Remove(NoticeHandle);
	}
	Super::NativeDestruct();
}

TSharedRef<SWidget> UGrimInventoryWidget::RebuildWidget()
{
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		BuildTree();
	}
	return Super::RebuildWidget();
}

void UGrimInventoryWidget::BuildTree()
{
	using namespace GrimInventoryWidgetLocal;

	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("Root"));
	WidgetTree->RootWidget = Canvas;
	// 뿌리는 숨기지 않는다(숨기면 틱이 멈춰 키를 못 본다).
	Canvas->SetVisibility(ESlateVisibility::SelfHitTestInvisible);

	// ── 아래 가운데: 알림 + 안내 ──
	UVerticalBox* Bottom = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Bottom->SetVisibility(ESlateVisibility::HitTestInvisible);
	UCanvasPanelSlot* BottomSlot = Canvas->AddChildToCanvas(Bottom);
	BottomSlot->SetAnchors(FAnchors(0.5f, 1.f));
	BottomSlot->SetAlignment(FVector2D(0.5f, 1.f));
	BottomSlot->SetPosition(FVector2D(0.f, -170.f));
	BottomSlot->SetAutoSize(true);

	NoticeText = GrimUIData::MakeText(WidgetTree, FText::GetEmpty(), 16, TitleColor, true);
	NoticeText->SetJustification(ETextJustify::Center);
	NoticeText->SetVisibility(ESlateVisibility::Collapsed);
	UVerticalBoxSlot* NoticeSlot = Bottom->AddChildToVerticalBox(NoticeText);
	NoticeSlot->SetHorizontalAlignment(HAlign_Center);
	NoticeSlot->SetPadding(FMargin(0.f, 0.f, 0.f, 6.f));

	UBorder* PromptPanel = GrimUIData::MakeBorder(WidgetTree, PromptPanelColor, FMargin(14.f, 6.f));
	PromptText = GrimUIData::MakeText(WidgetTree, FText::GetEmpty(), 15, BodyColor);
	PromptText->SetJustification(ETextJustify::Center);
	PromptPanel->SetContent(PromptText);
	PromptRoot = PromptPanel;
	PromptRoot->SetVisibility(ESlateVisibility::Collapsed);
	Bottom->AddChildToVerticalBox(PromptPanel)->SetHorizontalAlignment(HAlign_Center);

	// ── 가운데: 가방 ──
	UBorder* BagPanel = GrimUIData::MakeBorder(WidgetTree, PanelColor, FMargin(16.f, 12.f));
	BagRoot = BagPanel;
	BagRoot->SetVisibility(ESlateVisibility::Collapsed);
	UCanvasPanelSlot* BagSlot = Canvas->AddChildToCanvas(BagPanel);
	BagSlot->SetAnchors(FAnchors(0.5f, 0.5f));
	BagSlot->SetAlignment(FVector2D(0.5f, 0.5f));
	BagSlot->SetAutoSize(true);

	UVerticalBox* BagBox = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	BagPanel->SetContent(BagBox);

	const FKey& BagKey = UGrimItemSettings::Get()->BagKey;
	BagBox->AddChildToVerticalBox(GrimUIData::MakeText(WidgetTree,
		FText::Format(LOCTEXT("BagTitle", "소지품  ({0} 닫기)"), BagKey.GetDisplayName()), 18, TitleColor, true))->SetPadding(FMargin(0.f, 0.f, 0.f, 6.f));

	// 탭 단추 줄(M4) — 0 = 가방, 나머지는 등록된 탭.
	TabBar = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	BagBox->AddChildToVerticalBox(TabBar)->SetPadding(FMargin(0.f, 0.f, 0.f, 8.f));

	UVerticalBox* BagPage = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	BagContent = BagPage;
	BagBox->AddChildToVerticalBox(BagPage);
	UVerticalBox* TabHost = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	BagBox->AddChildToVerticalBox(TabHost);

	SlotGrid = WidgetTree->ConstructWidget<UUniformGridPanel>(UUniformGridPanel::StaticClass());
	SlotGrid->SetSlotPadding(FMargin(3.f));
	BagPage->AddChildToVerticalBox(SlotGrid);

	DetailText = GrimUIData::MakeText(WidgetTree, FText::GetEmpty(), 13, BodyColor);
	DetailText->SetAutoWrapText(true);
	USizeBox* DetailBox = GrimUIData::MakeSizeBox(WidgetTree, DetailText, Columns * (SlotWidth + 6.f), 96.f);
	BagPage->AddChildToVerticalBox(DetailBox)->SetPadding(FMargin(0.f, 10.f, 0.f, 6.f));

	UHorizontalBox* Actions = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	BagPage->AddChildToVerticalBox(Actions);
	const FText ActionLabels[] = {
		LOCTEXT("ActionUse", "사용 (먹기 · 읽기 · 입기)"),
		LOCTEXT("ActionDropOne", "하나 버리기"),
		LOCTEXT("ActionDropAll", "모두 버리기"),
		LOCTEXT("ActionMove", "옮기기"),
	};
	for (int32 Index = 0; Index < UE_ARRAY_COUNT(ActionLabels); ++Index)
	{
		UGrimIdButton* Button = WidgetTree->ConstructWidget<UGrimItemButton>(UGrimItemButton::StaticClass());
		Button->Id = Index;
		Button->Bind();
		Button->OnIdClicked.BindUObject(this, &UGrimInventoryWidget::HandleActionClicked);
		Button->SetBackgroundColor(ActionColor);
		UTextBlock* Label = GrimUIData::MakeText(WidgetTree, ActionLabels[Index], 13, BodyColor);
		Label->SetJustification(ETextJustify::Center);
		Button->SetContent(Label);
		if (Index == ActionMove)
		{
			MoveButtonText = Label;
		}
		Actions->AddChildToHorizontalBox(GrimUIData::MakeSizeBox(WidgetTree, Button, 160.f, 38.f))->SetPadding(FMargin(0.f, 0.f, 8.f, 0.f));
	}

	CreateTabs(TabHost);
}

// ───── 탭 (M4) ─────

void UGrimInventoryWidget::RegisterTabClass(TSubclassOf<UGrimInventoryTab> TabClass)
{
	if (TabClass && !TabClass->HasAnyClassFlags(CLASS_Abstract))
	{
		GrimInventoryWidgetLocal::RegisteredTabClasses().AddUnique(TabClass);
	}
}

void UGrimInventoryWidget::CreateTabs(UVerticalBox* Host)
{
	using namespace GrimInventoryWidgetLocal;
	// 탭 클래스: ini(데이터) + 코드 등록. 같은 클래스는 한 번만.
	TArray<UClass*> Classes;
	for (const FSoftClassPath& Path : UGrimItemSettings::Get()->InventoryTabClasses)
	{
		UClass* Class = Path.TryLoadClass<UGrimInventoryTab>();
		if (Class && !Class->HasAnyClassFlags(CLASS_Abstract))
		{
			Classes.AddUnique(Class);
		}
		else if (!Path.IsNull())
		{
			UE_LOG(LogGrimItems, Warning, TEXT("인벤토리 탭 클래스를 찾지 못함: %s"), *Path.ToString());
		}
	}
	for (const TSubclassOf<UGrimInventoryTab>& Class : RegisteredTabClasses())
	{
		Classes.AddUnique(Class.Get());
	}
	for (UClass* Class : Classes)
	{
		UGrimInventoryTab* Tab = NewObject<UGrimInventoryTab>(this, Class);
		Tab->InitializeTab(this);
		Tabs.Add(Tab);
	}
	Tabs.StableSort([](const UGrimInventoryTab& A, const UGrimInventoryTab& B) { return A.GetOrder() < B.GetOrder(); });

	auto AddTabButton = [this](int32 Index, const FText& Label)
	{
		UGrimIdButton* Button = WidgetTree->ConstructWidget<UGrimItemButton>(UGrimItemButton::StaticClass());
		Button->Id = Index;
		Button->Bind();
		Button->OnIdClicked.BindUObject(this, &UGrimInventoryWidget::HandleTabClicked);
		Button->SetBackgroundColor(Index == 0 ? TabActiveColor : TabColor);
		UTextBlock* Text = GrimUIData::MakeText(WidgetTree, Label, 14, BodyColor, true);
		Text->SetJustification(ETextJustify::Center);
		Button->SetContent(Text);
		TabBar->AddChildToHorizontalBox(GrimUIData::MakeSizeBox(WidgetTree, Button, 110.f, 34.f))->SetPadding(FMargin(0.f, 0.f, 6.f, 0.f));
		TabButtons.Add(Button);
	};
	AddTabButton(0, LOCTEXT("TabBag", "가방"));
	for (int32 Index = 0; Index < Tabs.Num(); ++Index)
	{
		AddTabButton(Index + 1, Tabs[Index]->GetLabel());
		UWidget* Content = Tabs[Index]->BuildContent(WidgetTree);
		if (Content)
		{
			Host->AddChildToVerticalBox(Content);
			Content->SetVisibility(ESlateVisibility::Collapsed);
		}
		TabContents.Add(Content);
	}
	RefreshTabs(false);
}

UGrimInventoryTab* UGrimInventoryWidget::FindTab(FName TabId) const
{
	for (UGrimInventoryTab* Tab : Tabs)
	{
		if (Tab && Tab->GetTabId() == TabId)
		{
			return Tab;
		}
	}
	return nullptr;
}

void UGrimInventoryWidget::OpenTab(FName TabId)
{
	SetBagOpen(true);
	SelectTab(TabId);
}

void UGrimInventoryWidget::SelectTab(FName TabId)
{
	if (TabId == BagTabId)
	{
		TabId = NAME_None;
	}
	UGrimInventoryTab* NewTab = TabId.IsNone() ? nullptr : FindTab(TabId);
	if (!TabId.IsNone() && (!NewTab || !NewTab->IsAvailable()))
	{
		TabId = NAME_None;
		NewTab = nullptr;
	}
	if (UGrimInventoryTab* OldTab = ActiveTab.IsNone() ? nullptr : FindTab(ActiveTab); OldTab && OldTab != NewTab)
	{
		OldTab->OnHidden();
	}
	ActiveTab = TabId;
	if (BagContent)
	{
		BagContent->SetVisibility(ActiveTab.IsNone() ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
	}
	for (int32 Index = 0; Index < Tabs.Num(); ++Index)
	{
		if (TabContents.IsValidIndex(Index) && TabContents[Index])
		{
			TabContents[Index]->SetVisibility(Tabs[Index] == NewTab ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
		}
	}
	if (NewTab)
	{
		NewTab->OnShown();
		NewTab->MarkDirty();
	}
	bBagDirty = true;
	RefreshTabs(true);
}

void UGrimInventoryWidget::HandleTabClicked(int32 Index)
{
	SelectTab(Index <= 0 || !Tabs.IsValidIndex(Index - 1) ? NAME_None : Tabs[Index - 1]->GetTabId());
}

void UGrimInventoryWidget::RefreshTabs(bool bForceContent)
{
	using namespace GrimInventoryWidgetLocal;
	if (TabButtons.IsValidIndex(0))
	{
		TabButtons[0]->SetBackgroundColor(ActiveTab.IsNone() ? TabActiveColor : TabColor);
	}
	for (int32 Index = 0; Index < Tabs.Num(); ++Index)
	{
		UGrimInventoryTab* Tab = Tabs[Index];
		const bool bAvailable = Tab->IsAvailable();
		if (TabButtons.IsValidIndex(Index + 1))
		{
			if (UWidget* Parent = TabButtons[Index + 1]->GetParent())
			{
				Parent->SetVisibility(bAvailable ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
			}
			TabButtons[Index + 1]->SetBackgroundColor(Tab->GetTabId() == ActiveTab ? TabActiveColor : TabColor);
		}
		if (!bAvailable && Tab->GetTabId() == ActiveTab)
		{
			SelectTab(NAME_None);
			return;
		}
	}
	if (UGrimInventoryTab* Active = ActiveTab.IsNone() ? nullptr : FindTab(ActiveTab))
	{
		if (bForceContent || Active->ConsumeDirty())
		{
			Active->Refresh();
		}
	}
}

// ───── 틱: 키 · 안내 ─────

void UGrimInventoryWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	HandleKeys();

	if (NoticeRemaining > 0.f)
	{
		NoticeRemaining -= InDeltaTime;
		if (NoticeRemaining <= 0.f && NoticeText)
		{
			NoticeText->SetVisibility(ESlateVisibility::Collapsed);
		}
	}
	PromptAccumulator += InDeltaTime;
	if (PromptAccumulator >= 0.1f)
	{
		PromptAccumulator = 0.f;
		RefreshPrompt();
	}
	if (bBagOpen && bBagDirty)
	{
		RefreshBag();
	}
	if (bBagOpen)
	{
		TabAccumulator += InDeltaTime;
		if (TabAccumulator >= 0.2f)
		{
			TabAccumulator = 0.f;
			RefreshTabs(true);
		}
	}
}

void UGrimInventoryWidget::HandleKeys()
{
	APlayerController* PC = GetOwningPlayer();
	if (!PC)
	{
		return;
	}
	const UGrimItemSettings* Settings = UGrimItemSettings::Get();
	if (PC->WasInputKeyJustPressed(Settings->BagKey))
	{
		SetBagOpen(!bBagOpen);
	}
	else if (!bBagOpen && PC->WasInputKeyJustPressed(Settings->InteractKey))
	{
		Interact();
	}
}

void UGrimInventoryWidget::Interact()
{
	UGrimInventoryComponent* InventoryComponent = Inventory.Get();
	if (!InventoryComponent)
	{
		return;
	}
	if (AGrimItemPickup* Pickup = TargetPickup.Get())
	{
		InventoryComponent->Server_PickUp(Pickup);
	}
	else if (AGrimCookingPot* Pot = TargetPot.Get())
	{
		InventoryComponent->Server_InteractPot(Pot);
	}
	else if (AActor* Interactable = TargetInteractable.Get())
	{
		InventoryComponent->Server_Interact(Interactable, TargetInteractToken);
	}
}

void UGrimInventoryWidget::RefreshPrompt()
{
	const APlayerController* PC = GetOwningPlayer();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	// 주울 것이 먼저(냄비 앞에 놓인 스튜를 집게), 그다음 냄비.
	AGrimItemPickup* Pickup = Pawn ? AGrimItemPickup::FindNearestReachable(Pawn) : nullptr;
	AGrimCookingPot* Pot = (Pawn && !Pickup) ? AGrimCookingPot::FindNearestReachable(Pawn) : nullptr;
	TargetPickup = Pickup;
	TargetPot = Pot;

	// 그다음 꾸밈 소품 · 채집 셀(IGrimInteractable)
	FGrimInteractionOffer Offer;
	UObject* Interactable = nullptr;
	if (Pawn && !Pickup && !Pot)
	{
		if (const UGrimInteractableSubsystem* Interactables = Pawn->GetWorld()->GetSubsystem<UGrimInteractableSubsystem>())
		{
			Interactable = Interactables->FindBest(Pawn, Offer);
		}
	}
	TargetInteractable = Cast<AActor>(Interactable);
	TargetInteractToken = Interactable ? Offer.Token : INDEX_NONE;

	FString Text;
	if (Pickup)
	{
		Text = DescribePickup(Pickup);
	}
	else if (Pot)
	{
		Text = DescribePot(Pot);
	}
	else if (Interactable)
	{
		Text = FString::Printf(TEXT("[%s] %s"), *UGrimItemSettings::Get()->InteractKey.GetDisplayName().ToString(), *Offer.Prompt.ToString());
	}
	if (PromptRoot)
	{
		PromptRoot->SetVisibility(Text.IsEmpty() || bBagOpen ? ESlateVisibility::Collapsed : ESlateVisibility::HitTestInvisible);
	}
	if (PromptText && !Text.IsEmpty())
	{
		PromptText->SetText(FText::FromString(Text));
	}
}

FString UGrimInventoryWidget::DescribeItem(const FGrimItemInstance& Item)
{
	const FGrimItemDefinition* Def = UGrimItemSettings::GetDatabase().Find(Item.ItemId);
	const FString Name = Def ? Def->GetDisplayName().ToString() : Item.ItemId.ToString();
	return Item.Count > 1 ? FString::Printf(TEXT("%s ×%d"), *Name, Item.Count) : Name;
}

FString UGrimInventoryWidget::DescribePickup(const AGrimItemPickup* Pickup)
{
	if (!Pickup)
	{
		return FString();
	}
	const FString KeyName = UGrimItemSettings::Get()->InteractKey.GetDisplayName().ToString();
	FString Text = FString::Printf(TEXT("[%s] 줍기 — %s"), *KeyName, *DescribeItem(Pickup->GetItem()));
	const float CookSeconds = Pickup->GetCookSeconds();
	if (CookSeconds > 0.f && (Pickup->IsHeated() || Pickup->GetCookProgress() > 0.f))
	{
		const int32 Percent = FMath::Clamp(FMath::RoundToInt(100.f * Pickup->GetCookProgress() / CookSeconds), 0, 100);
		Text += Pickup->IsHeated() ? FString::Printf(TEXT("\n익는 중 %d%%"), Percent) : FString::Printf(TEXT("\n반쯤 익음 %d%% — 불 곁에 두거나 불 마법으로"), Percent);
	}
	return Text;
}

FString UGrimInventoryWidget::DescribePot(const AGrimCookingPot* Pot)
{
	using namespace GrimInventoryWidgetLocal;
	if (!Pot)
	{
		return FString();
	}
	const FGrimItemDatabase& Database = UGrimItemSettings::GetDatabase();
	const FString KeyName = UGrimItemSettings::Get()->InteractKey.GetDisplayName().ToString();
	const FGrimRecipeProgress Progress = Pot->DescribeBestRecipe();

	FString Text = FString::Printf(TEXT("[%s] %s에 재료 넣기"), *KeyName, *Pot->GetStationName().ToString());
	if (Progress.Recipe)
	{
		TArray<FString> Parts;
		for (int32 Index = 0; Index < Progress.Recipe->Inputs.Num(); ++Index)
		{
			const FGrimRecipeInput& Input = Progress.Recipe->Inputs[Index];
			Parts.Add(FString::Printf(TEXT("%s %d/%d"), *InputName(Database, Input), Progress.Filled.IsValidIndex(Index) ? Progress.Filled[Index] : 0, Input.Count));
		}
		const FString RecipeName = Progress.Recipe->Row.DisplayName.IsEmpty() ? Progress.Recipe->Id.ToString() : Progress.Recipe->Row.DisplayName;
		Text += FString::Printf(TEXT("\n%s: %s"), *RecipeName, *FString::Join(Parts, TEXT(" · ")));
	}

	const FGrimRecipeDefinition* Matching = Pot->GetMatchingRecipe();
	const FString Blocker = Pot->GetBrewBlocker();
	if (Pot->GetContents().Num() == 0)
	{
		if (!Blocker.IsEmpty())
		{
			Text += TEXT("\n") + Blocker;
		}
		return Text;
	}
	if (Matching)
	{
		const int32 Percent = FMath::Clamp(FMath::RoundToInt(100.f * Pot->GetProgress() / FMath::Max(0.01f, Matching->Row.CookSeconds)), 0, 100);
		if (!Blocker.IsEmpty())
		{
			Text += TEXT("\n") + Blocker;
		}
		else
		{
			Text += Pot->IsHeated() ? FString::Printf(TEXT("\n끓는 중 %d%%"), Percent) : TEXT("\n불이 필요하다 — 아래에 불을 붙이자");
		}
	}
	else if (Progress.bHasExtra)
	{
		Text += FString::Printf(TEXT("\n맞지 않는 재료가 들어 있다 — [%s] 로 꺼낸다"), *KeyName);
	}
	else
	{
		Text += TEXT("\n재료가 모자라다");
	}
	return Text;
}

// ───── 가방 ─────

void UGrimInventoryWidget::SetBagOpen(bool bOpen)
{
	APlayerController* PC = GetOwningPlayer();
	if (!PC || bOpen == bBagOpen)
	{
		return;
	}
	bBagOpen = bOpen;
	bMoveArmed = false;
	bBagDirty = true;
	SlotDoubleClick.Reset();
	if (BagRoot)
	{
		BagRoot->SetVisibility(bOpen ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
	}

	if (bOpen)
	{
		if (UGrimInventoryComponent* Owned = Inventory.Get())
		{
			Owned->Server_NotifyBagOpened();
		}
		if (UGrimUISubsystem* UI = PC->GetLocalPlayer() ? PC->GetLocalPlayer()->GetSubsystem<UGrimUISubsystem>() : nullptr)
		{
			UI->SetGrimoireOpen(false);
		}
		FInputModeGameAndUI Mode;
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		Mode.SetHideCursorDuringCapture(false);
		PC->SetInputMode(Mode);
		PC->SetShowMouseCursor(true);
		PC->SetIgnoreLookInput(true);
		RefreshBag();
	}
	else
	{
		PC->SetInputMode(FInputModeGameOnly());
		PC->SetShowMouseCursor(false);
		PC->SetIgnoreLookInput(false);
		// 다음에 열면 가방부터.
		SelectTab(NAME_None);
	}
}

void UGrimInventoryWidget::RefreshBag()
{
	using namespace GrimInventoryWidgetLocal;
	bBagDirty = false;
	const UGrimInventoryComponent* InventoryComponent = Inventory.Get();
	if (!InventoryComponent || !SlotGrid)
	{
		return;
	}
	const TArray<FGrimItemInstance>& Slots = InventoryComponent->GetSlots();
	while (SlotButtons.Num() < Slots.Num())
	{
		const int32 Index = SlotButtons.Num();
		UGrimIdButton* Button = WidgetTree->ConstructWidget<UGrimItemButton>(UGrimItemButton::StaticClass());
		Button->Id = Index;
		Button->Bind();
		Button->OnIdClicked.BindUObject(this, &UGrimInventoryWidget::HandleSlotClicked);
		UTextBlock* Label = GrimUIData::MakeText(WidgetTree, FText::GetEmpty(), 12, BodyColor);
		Label->SetJustification(ETextJustify::Center);
		Label->SetAutoWrapText(true);
		Button->SetContent(Label);
		UUniformGridSlot* GridSlot = SlotGrid->AddChildToUniformGrid(GrimUIData::MakeSizeBox(WidgetTree, Button, SlotWidth, SlotHeight), Index / Columns, Index % Columns);
		GridSlot->SetHorizontalAlignment(HAlign_Fill);
		SlotButtons.Add(Button);
		SlotTexts.Add(Label);
	}

	const FGrimItemDatabase& Database = UGrimItemSettings::GetDatabase();
	for (int32 Index = 0; Index < SlotButtons.Num(); ++Index)
	{
		const bool bUsed = Slots.IsValidIndex(Index);
		const FGrimItemInstance Item = bUsed ? Slots[Index] : FGrimItemInstance();
		SlotButtons[Index]->SetBackgroundColor(Index == SelectedSlot ? SelectedColor : SlotColor);
		SlotTexts[Index]->SetText(Item.IsEmpty() ? FText::GetEmpty() : FText::FromString(DescribeItem(Item)));
	}

	// 고른 칸 설명
	FString Detail;
	if (Slots.IsValidIndex(SelectedSlot) && !Slots[SelectedSlot].IsEmpty())
	{
		const FGrimItemInstance& Item = Slots[SelectedSlot];
		if (const FGrimItemDefinition* Def = Database.Find(Item.ItemId))
		{
			Detail = FString::Printf(TEXT("%s  (%s)\n%s"), *DescribeItem(Item), *KindName(Def->Row.Kind).ToString(), *Def->Row.Description);
			if (Def->IsFood())
			{
				Detail += FString::Printf(TEXT("\n배고픔 +%.0f"), Def->Row.HungerRestore);
				if (Def->Row.bRaw)
				{
					Detail += TEXT(" · 날것 — 배탈이 날 수 있다");
				}
				if (Def->Row.BuffSeconds > 0.f)
				{
					Detail += FString::Printf(TEXT(" · 버프 %.0f초"), Def->Row.BuffSeconds);
				}
				if (const FGrimFatigueDrink* Drink = GetDefault<UGrimSurvivalSettings>()->FindFatigueDrink(Def->Id))
				{
					Detail += FString::Printf(TEXT(" · 피곤함 -%.0f"), Drink->FatigueRestore);
					if (Drink->DailyLimit > 0)
					{
						Detail += FString::Printf(TEXT(" · 하루 %d잔까지"), Drink->DailyLimit);
					}
				}
				if (const FGrimSicknessRemedy* Remedy = GetDefault<UGrimSurvivalSettings>()->FindSicknessRemedy(Def->Id))
				{
					Detail += FString::Printf(TEXT(" · 감기 · 열병 %.0f초 빨리 나음"), Remedy->RecoverySeconds);
				}
			}
			if (Def->IsPotion())
			{
				TArray<FString> Effects;
				if (Def->Row.HealthRestore > 0.f)
				{
					Effects.Add(FString::Printf(TEXT("HP +%.0f"), Def->Row.HealthRestore));
				}
				if (Def->Row.bCuresDisease)
				{
					Effects.Add(TEXT("질병을 낫게 한다"));
				}
				if (Def->Row.BuffSeconds > 0.f)
				{
					Effects.Add(FString::Printf(TEXT("버프 %.0f초"), Def->Row.BuffSeconds));
				}
				// 붕대(Q295): 출혈을 멎게 한다 — 마시지 않고 감는다
				const FName StopGroup = GetDefault<UGrimSurvivalSettings>()->Bleeding.StopItemGroup;
				if (!StopGroup.IsNone() && Def->IsInGroup(StopGroup))
				{
					Effects.Add(TEXT("출혈을 모두 멎게 한다(마나 · 서클 없이 — 쿠라는 신성 3서클)"));
					Detail += TEXT("\n") + FString::Join(Effects, TEXT(" · ")) + TEXT(" — 사용하면 감는다(피가 날 때만)");
				}
				else
				{
					Detail += TEXT("\n") + FString::Join(Effects, TEXT(" · ")) + TEXT(" — 사용하면 마신다");
				}
			}
			if (Def->IsCookable())
			{
				Detail += TEXT("\n불 곁에 두거나 불 마법으로 익힌다");
			}
			if (Def->Row.Kind == EGrimItemKind::Equipment)
			{
				const float Max = UGrimEquipmentComponent::GetMaxDurability(Item);
				if (Max > 0.f)
				{
					Detail += FString::Printf(TEXT("\n내구도 %.0f/%.0f — 사용하면 입는다"), UGrimEquipmentComponent::GetDurability(Item), Max);
				}
			}
		}
	}
	else
	{
		Detail = LOCTEXT("PickSlot", "칸을 골라 쓰거나 버린다. 음식 · 물약 · 책 · 장비는 더블클릭하면 바로 쓴다. 옮기기: 칸을 고르고 [옮기기] 뒤 놓을 칸을 누른다.").ToString();
	}
	if (bMoveArmed)
	{
		Detail += TEXT("\n→ 놓을 칸을 누른다");
	}
	DetailText->SetText(FText::FromString(Detail));
	if (MoveButtonText)
	{
		MoveButtonText->SetText(bMoveArmed ? LOCTEXT("ActionMoveArmed", "옮기는 중…") : LOCTEXT("ActionMove", "옮기기"));
	}
}

void UGrimInventoryWidget::HandleSlotClicked(int32 SlotIndex)
{
	NotifySlotClicked(SlotIndex, FPlatformTime::Seconds());
}

void UGrimInventoryWidget::NotifySlotClicked(int32 SlotIndex, double NowSeconds)
{
	UGrimInventoryComponent* InventoryComponent = Inventory.Get();
	if (bMoveArmed)
	{
		// 옮기는 중의 누름은 놓을 칸 고르기다 — 옮긴 칸을 곧바로 또 눌러도 아이템을 쓰지 않게 더블클릭으로 세지 않는다.
		SlotDoubleClick.Reset();
		if (InventoryComponent && SelectedSlot != INDEX_NONE && SelectedSlot != SlotIndex)
		{
			InventoryComponent->Server_MoveItem(SelectedSlot, SlotIndex);
			bMoveArmed = false;
		}
	}
	else if (SlotDoubleClick.RegisterClick(SlotIndex, NowSeconds, UGrimItemSettings::Get()->SlotDoubleClickSeconds))
	{
		UseSlotIfUsable(SlotIndex);
	}
	SelectedSlot = SlotIndex;
	bBagDirty = true;
}

void UGrimInventoryWidget::UseSlotIfUsable(int32 SlotIndex)
{
	UGrimInventoryComponent* InventoryComponent = Inventory.Get();
	if (!InventoryComponent || !InventoryComponent->GetSlots().IsValidIndex(SlotIndex) || InventoryComponent->GetSlots()[SlotIndex].IsEmpty())
	{
		return;
	}
	const FGrimItemDefinition* Def = UGrimItemSettings::GetDatabase().Find(InventoryComponent->GetSlots()[SlotIndex].ItemId);
	if (Def && Def->IsUsable())
	{
		InventoryComponent->Server_UseItem(SlotIndex); // 사용 단추와 같은 길 — 쓸 수 있는지는 서버가 정한다
	}
}

#if !UE_BUILD_SHIPPING
bool UGrimInventoryWidget::DebugRouteDoubleClick(int32 SlotIndex)
{
	if (!bBagOpen || !SlotButtons.IsValidIndex(SlotIndex) || !FSlateApplication::IsInitialized())
	{
		return false;
	}
	const TSharedPtr<SWidget> SlotWidget = SlotButtons[SlotIndex]->GetCachedWidget();
	FSlateApplication& Slate = FSlateApplication::Get();
	const TSharedPtr<SWindow> Window = SlotWidget.IsValid() ? Slate.FindWidgetWindow(SlotWidget.ToSharedRef()) : nullptr;
	const FGeometry& SlotGeometry = SlotButtons[SlotIndex]->GetCachedGeometry();
	if (!Window.IsValid() || SlotGeometry.GetLocalSize().IsNearlyZero())
	{
		return false; // 아직 그려지지 않았다
	}
	// OS 마우스 메시지가 들어오는 함수를 그대로 부른다 — 창을 찾고 칸을 맞히는 것까지 실제 입력과 같은 길이다.
	const FVector2D Center = FVector2D(SlotGeometry.GetAbsolutePositionAtCoordinates(FVector2f(0.5f, 0.5f)));
	const TSharedPtr<FGenericWindow> Native = Window->GetNativeWindow();
	Slate.ProcessMouseMoveEvent(FPointerEvent(FSlateApplication::CursorPointerIndex, Center, Center, TSet<FKey>(), EKeys::Invalid, 0.f, FModifierKeysState()));
	Slate.OnMouseDown(Native, EMouseButtons::Left, Center);
	Slate.OnMouseUp(EMouseButtons::Left, Center);
	Slate.OnMouseDoubleClick(Native, EMouseButtons::Left, Center);
	Slate.OnMouseUp(EMouseButtons::Left, Center);
	return true;
}
#endif

void UGrimInventoryWidget::HandleActionClicked(int32 Action)
{
	using namespace GrimInventoryWidgetLocal;
	UGrimInventoryComponent* InventoryComponent = Inventory.Get();
	if (!InventoryComponent || !InventoryComponent->GetSlots().IsValidIndex(SelectedSlot) || InventoryComponent->GetSlots()[SelectedSlot].IsEmpty())
	{
		return;
	}
	SlotDoubleClick.Reset();
	switch (Action)
	{
	case ActionUse: InventoryComponent->Server_UseItem(SelectedSlot); break;
	case ActionDropOne: InventoryComponent->Server_DropItem(SelectedSlot, 1); break;
	case ActionDropAll: InventoryComponent->Server_DropItem(SelectedSlot, InventoryComponent->GetSlots()[SelectedSlot].Count); break;
	case ActionMove: bMoveArmed = !bMoveArmed; break;
	default: break;
	}
	bBagDirty = true;
}

void UGrimInventoryWidget::HandleInventoryChanged(UGrimInventoryComponent* InInventory)
{
	bBagDirty = true;
	if (UGrimInventoryTab* Active = ActiveTab.IsNone() ? nullptr : FindTab(ActiveTab))
	{
		Active->MarkDirty();
	}
}

// ───── 알림 ─────

FText UGrimInventoryWidget::DescribeNotice(EGrimItemNotice Notice, FName ItemId, int32 Count)
{
	const FText Name = UGrimItemSettings::GetDatabase().Find(ItemId) ? UGrimItemSettings::GetDatabase().Find(ItemId)->GetDisplayName() : FText::FromName(ItemId);
	switch (Notice)
	{
	case EGrimItemNotice::Obtained: return FText::Format(LOCTEXT("Obtained", "{0} ×{1} 을(를) 얻었다"), Name, Count);
	case EGrimItemNotice::BagFull: return FText::Format(LOCTEXT("BagFull", "가방이 가득 찼다 — {0} ×{1} 을(를) 못 넣었다"), Name, Count);
	case EGrimItemNotice::Eaten: return FText::Format(LOCTEXT("Eaten", "{0} 을(를) 먹었다"), Name);
	case EGrimItemNotice::GotSick: return FText::Format(LOCTEXT("GotSick", "{0} 을(를) 먹었다 — 배탈이 났다!"), Name);
	case EGrimItemNotice::Learned: return FText::Format(LOCTEXT("Learned", "{0} 을(를) 읽었다"), Name);
	case EGrimItemNotice::CannotUse: return FText::Format(LOCTEXT("CannotUse", "{0} 은(는) 지금 쓸 수 없다"), Name);
	case EGrimItemNotice::Dropped: return FText::Format(LOCTEXT("Dropped", "{0} ×{1} 을(를) 버렸다"), Name, Count);
	case EGrimItemNotice::IngredientsAdded: return FText::Format(LOCTEXT("IngredientsAdded", "재료 {0}개를 넣었다"), Count);
	case EGrimItemNotice::NothingToAdd: return LOCTEXT("NothingToAdd", "넣을 재료가 없다");
	case EGrimItemNotice::TookBack: return FText::Format(LOCTEXT("TookBack", "넣은 재료 {0}개를 꺼냈다"), Count);
	case EGrimItemNotice::Equipped: return FText::Format(LOCTEXT("Equipped", "{0} 을(를) 입었다"), Name);
	case EGrimItemNotice::CircleTooLow: return FText::Format(LOCTEXT("CircleTooLow", "{0} — {1}서클이 되어야 읽을 수 있다"), Name, Count);
	case EGrimItemNotice::Drank:
	{
		// 피곤함 음료(Q164)면 오늘 잔 수까지, 아니면 물약(Q231) — 같은 「마셨다」 알림
		const FGrimFatigueDrink* Drink = GetDefault<UGrimSurvivalSettings>()->FindFatigueDrink(ItemId);
		if (!Drink)
		{
			return FText::Format(LOCTEXT("Drank", "{0} 을(를) 마셨다"), Name);
		}
		return Drink->DailyLimit > 0
			? FText::Format(LOCTEXT("DrankFatigue", "{0} 을(를) 마셨다 — 피곤함이 {1} 풀렸다(오늘 {2}/{3}잔)"), Name, FText::AsNumber(FMath::RoundToInt(Drink->FatigueRestore)), Count, Drink->DailyLimit)
			: FText::Format(LOCTEXT("DrankNoLimit", "{0} 을(를) 마셨다 — 피곤함이 풀렸다"), Name);
	}
	case EGrimItemNotice::Bandaged:
		// 붕대(Q295): HP 는 채우지 않는다 — 피만 멎게
		return FText::Format(LOCTEXT("Bandaged", "{0} 을(를) 감았다 — 피가 멎었다(상처 {1})"), Name, Count);
	case EGrimItemNotice::NotBleeding:
		return FText::Format(LOCTEXT("NotBleeding", "피가 나지 않는다 — {0} 은(는) 출혈을 멎게 할 때 쓴다"), Name);
	case EGrimItemNotice::Remedied:
		return FText::Format(LOCTEXT("Remedied", "{0} 을(를) 마셨다 — 감기 · 열병이 {1}초 빨리 낫는다(정상 체온에서 낫는다)"), Name, Count);
	case EGrimItemNotice::DailyLimitReached:
		return FText::Format(LOCTEXT("DailyLimitReached", "{0} 은(는) 오늘 {1}잔을 다 마셨다 — 더 마셔도 듣지 않는다. 날이 바뀌면 다시 마실 수 있다(피곤함은 잠으로)"), Name, Count);
	case EGrimItemNotice::Sealed: return FText::Format(LOCTEXT("Sealed", "{0} — {1}서클 책이라 「봉인된 책」으로 그리모어에 기록했다. 그 서클에 오르면 저절로 읽는다"), Name, Count);
	default: return FText::GetEmpty();
	}
}

void UGrimInventoryWidget::HandleNotice(UGrimInventoryComponent* InInventory, EGrimItemNotice Notice, FName ItemId, int32 Count)
{
	if (!NoticeText)
	{
		return;
	}
	NoticeText->SetText(DescribeNotice(Notice, ItemId, Count));
	NoticeText->SetVisibility(ESlateVisibility::HitTestInvisible);
	NoticeRemaining = UGrimItemSettings::Get()->NoticeSeconds;
}

#undef LOCTEXT_NAMESPACE
