#include "Enchant/GrimEnchantTab.h"
#include "Enchant/GrimEnchantSettings.h"
#include "Enchant/GrimEnchantTable.h"
#include "Base/GrimBaseSettings.h"
#include "Base/GrimBuilderComponent.h"
#include "Base/GrimEquipmentComponent.h"
#include "Core/GrimPlayerState.h"
#include "Items/GrimInventoryComponent.h"
#include "Items/GrimInventoryWidget.h"
#include "Items/GrimItemSettings.h"
#include "Magic/GrimMagicAttributeSet.h"
#include "UI/GrimUIData.h"
#include "AbilitySystemComponent.h"
#include "Blueprint/WidgetTree.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "GameFramework/PlayerController.h"

#define LOCTEXT_NAMESPACE "GrimEnchantTab"

namespace GrimEnchantTabLocal // 유니티 빌드 이름 충돌 방지
{
	constexpr int32 SlotCount = static_cast<int32>(EGrimEquipSlot::Count);

	/** 가방에서 그 재료(아이템 또는 #묶음)가 몇 개인가 */
	int32 CountInput(const TArray<FGrimItemInstance>& BagSlots, const FGrimRecipeInput& Input)
	{
		if (!Input.bGroup)
		{
			return FGrimInventoryModel::CountOf(BagSlots, Input.Id);
		}
		int32 Count = 0;
		for (const FGrimItemInstance& Item : BagSlots)
		{
			const FGrimItemDefinition* Def = Item.IsEmpty() ? nullptr : UGrimItemSettings::GetDatabase().Find(Item.ItemId);
			if (Def && Def->IsInGroup(Input.Id))
			{
				Count += Item.Count;
			}
		}
		return Count;
	}

	FString InputName(const FGrimRecipeInput& Input)
	{
		if (Input.bGroup)
		{
			return FString::Printf(TEXT("%s 재료"), *Input.Id.ToString());
		}
		const FGrimItemDefinition* Def = UGrimItemSettings::GetDatabase().Find(Input.Id);
		return Def ? Def->GetDisplayName().ToString() : Input.Id.ToString();
	}
}

FName UGrimEnchantTab::GetTabId() const
{
	return AGrimEnchantTable::TabId;
}

FText UGrimEnchantTab::GetLabel() const
{
	return LOCTEXT("Tab", "각인대");
}

FText UGrimEnchantTab::SlotName(EGrimEquipSlot Slot)
{
	switch (Slot)
	{
	case EGrimEquipSlot::Wand: return LOCTEXT("SlotWand", "완드");
	case EGrimEquipSlot::Head: return LOCTEXT("SlotHead", "머리");
	case EGrimEquipSlot::Body: return LOCTEXT("SlotBody", "몸");
	case EGrimEquipSlot::Cloak: return LOCTEXT("SlotCloak", "망토");
	case EGrimEquipSlot::Hands: return LOCTEXT("SlotHands", "손");
	case EGrimEquipSlot::Feet: return LOCTEXT("SlotFeet", "발");
	case EGrimEquipSlot::Ring: return LOCTEXT("SlotRing", "반지");
	case EGrimEquipSlot::Necklace: return LOCTEXT("SlotNecklace", "목걸이");
	default: return FText::GetEmpty();
	}
}

AGrimEnchantTable* UGrimEnchantTab::GetTable() const
{
	const UGrimBuilderComponent* Builder = GetBuilder();
	return Builder ? Cast<AGrimEnchantTable>(Builder->GetOpenStation()) : nullptr;
}

UGrimEquipmentComponent* UGrimEnchantTab::GetEquipment() const
{
	return UGrimEquipmentComponent::FindForActor(GetOwningPlayer());
}

float UGrimEnchantTab::GetMana() const
{
	const APlayerController* Player = GetOwningPlayer();
	const AGrimPlayerState* PlayerState = Player ? Player->GetPlayerState<AGrimPlayerState>() : nullptr;
	const UAbilitySystemComponent* ASC = PlayerState ? PlayerState->GetAbilitySystemComponent() : nullptr;
	return ASC ? ASC->GetNumericAttribute(UGrimMagicAttributeSet::GetManaAttribute()) : 0.f;
}

FGrimEnchantSlotView UGrimEnchantTab::BuildCurrentView() const
{
	const UGrimEquipmentComponent* Equipment = GetEquipment();
	if (!Equipment)
	{
		FGrimEnchantSlotView Empty;
		Empty.Block = EGrimEnchantBlock::NoItem;
		return Empty;
	}
	return GrimEnchantService::BuildView(*Equipment, SelectedSlot, GrimEnchantService::GetCircleOf(*Equipment));
}

FString UGrimEnchantTab::DescribeCandidate(const FGrimEnchantCandidate& Candidate)
{
	const FGrimEnchantDatabase& Database = UGrimEnchantSettings::GetDatabase();
	const FGrimEnchantDefinition* Def = Database.Find(Candidate.Visible.Id);
	const FString Group = Def ? UGrimEnchantSettings::Get()->GetGroupDisplayName(Def->Row.ExclusiveGroup) : FString();
	// 숨은 덤(Candidate.Bonus)은 보이지 않는다 — 새긴 뒤 알림으로 안다(enchants 「후보 셋」).
	return GrimEnchantMath::Describe(Database, Candidate.Visible, Group);
}

FString UGrimEnchantTab::DescribeCost(const FGrimEnchantCost& Cost, const TArray<FGrimItemInstance>& BagSlots, float Mana)
{
	TArray<FString> Parts;
	for (const FGrimRecipeInput& Input : Cost.Inputs)
	{
		Parts.Add(FString::Printf(TEXT("%s %d(가방 %d)"), *GrimEnchantTabLocal::InputName(Input), Input.Count, GrimEnchantTabLocal::CountInput(BagSlots, Input)));
	}
	if (Cost.Mana > 0.f)
	{
		Parts.Add(FString::Printf(TEXT("마나 %.0f(지금 %.0f)"), Cost.Mana, Mana));
	}
	return FString::Join(Parts, TEXT(" · "));
}

UWidget* UGrimEnchantTab::BuildContent(UWidgetTree* InTree)
{
	using namespace GrimEnchantTabLocal;
	Tree = InTree;
	UVerticalBox* Box = Tree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	HeaderText = GrimUIData::MakeText(Tree, LOCTEXT("Header", "장비를 올리고 후보 하나를 고른다 — 각인석 · 속성 재료 · 마나를 낸다"), 15, FLinearColor(0.95f, 0.88f, 0.7f), true);
	Box->AddChildToVerticalBox(HeaderText);

	// 장비 칸 단추(입은 칸만 보인다)
	UHorizontalBox* SlotRow = Tree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	for (int32 Index = 0; Index < SlotCount; ++Index)
	{
		UTextBlock* Label = nullptr;
		UGrimIdButton* Button = MakeButton(Tree, Index, SlotName(static_cast<EGrimEquipSlot>(Index)), 76.f, 32.f, &Label);
		Button->OnIdClicked.BindUObject(this, &UGrimEnchantTab::HandleSlot);
		UWidget* Sized = GrimUIData::MakeSizeBox(Tree, Button, 76.f, 32.f);
		SlotRow->AddChildToHorizontalBox(Sized)->SetPadding(FMargin(0.f, 0.f, 4.f, 0.f));
		SlotLabels.Add(Label);
		SlotButtons.Add(Sized);
	}
	Box->AddChildToVerticalBox(SlotRow)->SetPadding(FMargin(0.f, 6.f));

	ItemText = GrimUIData::MakeText(Tree, FText::GetEmpty(), 13, FLinearColor(0.85f, 0.85f, 0.95f));
	Box->AddChildToVerticalBox(ItemText)->SetPadding(FMargin(0.f, 2.f));

	// 후보(설정 CandidateCount 만큼)
	UVerticalBox* List = Tree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	const int32 Count = FMath::Max(1, UGrimEnchantSettings::Get()->CandidateCount);
	for (int32 Index = 0; Index < Count; ++Index)
	{
		UTextBlock* Label = nullptr;
		UGrimIdButton* Button = MakeButton(Tree, Index, FText::GetEmpty(), 660.f, 40.f, &Label);
		Button->OnIdClicked.BindUObject(this, &UGrimEnchantTab::HandleCandidate);
		UWidget* Sized = GrimUIData::MakeSizeBox(Tree, Button, 660.f, 40.f);
		List->AddChildToVerticalBox(Sized)->SetPadding(FMargin(0.f, 2.f));
		CandidateLabels.Add(Label);
		CandidateButtons.Add(Sized);
	}
	Box->AddChildToVerticalBox(List)->SetPadding(FMargin(0.f, 4.f));

	CostText = GrimUIData::MakeText(Tree, FText::GetEmpty(), 13, FLinearColor(1.f, 0.85f, 0.55f));
	Box->AddChildToVerticalBox(CostText)->SetPadding(FMargin(0.f, 2.f));
	ExcludedText = GrimUIData::MakeText(Tree, FText::GetEmpty(), 12, FLinearColor(0.55f, 0.55f, 0.55f));
	Box->AddChildToVerticalBox(ExcludedText)->SetPadding(FMargin(0.f, 2.f));
	MessageText = GrimUIData::MakeText(Tree, FText::GetEmpty(), 13, FLinearColor(0.7f, 0.95f, 0.75f));
	Box->AddChildToVerticalBox(MessageText)->SetPadding(FMargin(0.f, 4.f));
	return Box;
}

void UGrimEnchantTab::Refresh()
{
	using namespace GrimEnchantTabLocal;
	const UGrimEquipmentComponent* Equipment = GetEquipment();
	if (!Equipment || !GetTable())
	{
		return;
	}
	// 칸 단추: 입은 칸만. 고른 칸이 비면 첫 입은 칸으로.
	bool bSelectedWorn = !Equipment->GetSlot(SelectedSlot).IsEmpty();
	for (int32 Index = 0; Index < SlotCount; ++Index)
	{
		const EGrimEquipSlot Slot = static_cast<EGrimEquipSlot>(Index);
		const bool bWorn = !Equipment->GetSlot(Slot).IsEmpty();
		if (!bSelectedWorn && bWorn)
		{
			SelectedSlot = Slot;
			bSelectedWorn = true;
		}
		SlotButtons[Index]->SetVisibility(bWorn ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
	}
	for (int32 Index = 0; Index < SlotCount; ++Index)
	{
		const EGrimEquipSlot Slot = static_cast<EGrimEquipSlot>(Index);
		SlotLabels[Index]->SetText(FText::FromString(FString::Printf(TEXT("%s%s"), Slot == SelectedSlot ? TEXT("▶") : TEXT(""), *SlotName(Slot).ToString())));
	}

	const FGrimEnchantDatabase& Database = UGrimEnchantSettings::GetDatabase();
	ShownView = BuildCurrentView();
	const UGrimInventoryComponent* Bag = GetInventory();
	const TArray<FGrimItemInstance> NoSlots;
	const TArray<FGrimItemInstance>& BagSlots = Bag ? Bag->GetSlots() : NoSlots;
	const float Mana = GetMana();

	// 올린 장비 한 줄: 이름 · 칸 n/m · 붙은 인챈트
	if (ShownView.Item.IsEmpty())
	{
		ItemText->SetText(LOCTEXT("NoGear", "입은 장비가 없다. 가방 탭에서 장비를 입으면 여기 올릴 수 있다."));
	}
	else
	{
		const FString Existing = GrimEnchantService::DescribeItemEnchants(ShownView.Item);
		ItemText->SetText(FText::FromString(FString::Printf(TEXT("%s — 인챈트 칸 %d/%d · 최고 단계 %s%s%s"), *UGrimInventoryWidget::DescribeItem(ShownView.Item),
			ShownView.EnchantSlots - ShownView.FreeSlots, ShownView.EnchantSlots, *Database.GetLevelText(FMath::Max(1, ShownView.MaxLevel)),
			Existing.IsEmpty() ? TEXT("") : TEXT("\n붙은 것: "), *Existing)));
	}

	for (int32 Index = 0; Index < CandidateButtons.Num(); ++Index)
	{
		const bool bShow = ShownView.Candidates.IsValidIndex(Index);
		CandidateButtons[Index]->SetVisibility(bShow ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
		if (bShow)
		{
			const FGrimEnchantCost Cost = GrimEnchantService::GetCost(ShownView.Candidates[Index].Visible);
			const EGrimEnchantBlock CostBlock = GrimEnchantService::CheckCost(Cost, BagSlots, Mana);
			FString Line = DescribeCandidate(ShownView.Candidates[Index]);
			if (CostBlock != EGrimEnchantBlock::Ok)
			{
				Line += FString::Printf(TEXT("  — %s"), *GrimEnchantMath::BlockText(CostBlock).ToString());
			}
			CandidateLabels[Index]->SetText(FText::FromString(Line));
		}
	}

	if (ShownView.Block != EGrimEnchantBlock::Ok)
	{
		CostText->SetText(ShownView.Item.IsEmpty() ? FText::GetEmpty() : GrimEnchantMath::BlockText(ShownView.Block));
	}
	else
	{
		// 후보마다 값이 다를 수 있다(속성 재료) — 첫 후보 값을 보이고, 나머지는 줄 끝 까닭으로 안다.
		TArray<FString> Lines;
		for (int32 Index = 0; Index < ShownView.Candidates.Num(); ++Index)
		{
			const FGrimEnchantCost Cost = GrimEnchantService::GetCost(ShownView.Candidates[Index].Visible);
			Lines.Add(FString::Printf(TEXT("%d) %s"), Index + 1, *DescribeCost(Cost, BagSlots, Mana)));
		}
		CostText->SetText(FText::FromString(FString::Printf(TEXT("값: %s"), *FString::Join(Lines, TEXT("\n     ")))));
	}

	// 묶음(Q16 · Q54) 때문에 빠진 것 — 회색 줄. 「견고 Ⅰ이(가) 있어 자가 회복은(는) 후보에 나오지 않는다(내구 묶음 — 하나만)」
	TArray<FString> Excluded;
	if (!ShownView.Item.IsEmpty())
	{
		for (const TPair<FName, TArray<FName>>& Pair : GrimEnchantMath::GetGroupExclusions(Database, ShownView.Slot, ShownView.Existing))
		{
			const FGrimEnchantRef* Holder = ShownView.Existing.FindByPredicate([&Database, &Pair](const FGrimEnchantRef& Ref)
			{
				const FGrimEnchantDefinition* Def = Database.Find(Ref.Id);
				return Def && Def->Row.ExclusiveGroup == Pair.Key;
			});
			TArray<FString> Names;
			for (int32 Index = 0; Index < Pair.Value.Num() && Index < 3; ++Index)
			{
				const FGrimEnchantDefinition* Def = Database.Find(Pair.Value[Index]);
				Names.Add(Def ? Def->GetDisplayName().ToString() : Pair.Value[Index].ToString());
			}
			FString List = FString::Join(Names, TEXT(" · "));
			if (Pair.Value.Num() > Names.Num())
			{
				List += FString::Printf(TEXT(" 외 %d"), Pair.Value.Num() - Names.Num());
			}
			Excluded.Add(FString::Printf(TEXT("%s이(가) 있어 %s은(는) 후보에 나오지 않는다(%s 묶음 — 하나만)"),
				Holder ? *GrimEnchantMath::ShortName(Database, *Holder) : TEXT("같은 묶음"), *List, *UGrimEnchantSettings::Get()->GetGroupDisplayName(Pair.Key)));
		}
	}
	ExcludedText->SetText(FText::FromString(FString::Join(Excluded, TEXT("\n"))));

	MessageText->SetText(Equipment->GetLastEnchantMessage());
}

void UGrimEnchantTab::HandleSlot(int32 Id)
{
	if (Id >= 0 && Id < GrimEnchantTabLocal::SlotCount)
	{
		SelectedSlot = static_cast<EGrimEquipSlot>(Id);
	}
	MarkDirty();
}

void UGrimEnchantTab::HandleCandidate(int32 Index)
{
	UGrimEquipmentComponent* Equipment = GetEquipment();
	AGrimEnchantTable* Table = GetTable();
	if (!Equipment || !Table)
	{
		return;
	}
	// 그린 것이 낡았을 수 있다 — 누른 때 다시 계산해 같은 후보를 보낸다(서버가 다시 판정).
	ShownView = BuildCurrentView();
	if (!ShownView.Candidates.IsValidIndex(Index))
	{
		return;
	}
	const FGrimEnchantRef& Visible = ShownView.Candidates[Index].Visible;
	UE_LOG(LogGrimEnchant, Display, TEXT("[Client] 각인대 새기기 누름 — %s 칸 후보 %d %s"), *SlotName(SelectedSlot).ToString(), Index, *Visible.Encode().ToString());
	Equipment->Server_Enchant(Table, static_cast<uint8>(SelectedSlot), static_cast<uint8>(Index), Visible.Id);
	MarkDirty();
}

#undef LOCTEXT_NAMESPACE
