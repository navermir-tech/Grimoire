#include "Creatures/Work/GrimWorkTab.h"
#include "Creatures/Work/GrimWorkBoard.h"
#include "Creatures/Work/GrimWorkOrderComponent.h"
#include "Creatures/Work/GrimWorkSettings.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureSpecies.h"
#include "Creatures/GrimCreatureTamingComponent.h"
#include "Base/GrimBaseCore.h"
#include "Base/GrimBuilderComponent.h"
#include "Items/GrimInventoryWidget.h"
#include "UI/GrimUIData.h"
#include "AbilitySystemComponent.h"
#include "Blueprint/WidgetTree.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"

#define LOCTEXT_NAMESPACE "GrimWorkTab"

FText UGrimWorkTab::GetLabel() const
{
	return LOCTEXT("WorkTab", "일꾼");
}

UGrimWorkBoard* UGrimWorkTab::GetBoard() const
{
	const UGrimBuilderComponent* Builder = GetBuilder();
	const AGrimBaseCore* Core = Builder ? Cast<AGrimBaseCore>(Builder->GetOpenStation()) : nullptr;
	return Core ? Core->FindComponentByClass<UGrimWorkBoard>() : nullptr;
}

UWidget* UGrimWorkTab::BuildContent(UWidgetTree* InTree)
{
	Tree = InTree;
	UVerticalBox* Box = Tree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	HelpText = GrimUIData::MakeText(Tree, FText::GetEmpty(), 13, FLinearColor(0.65f, 0.65f, 0.65f));
	Box->AddChildToVerticalBox(HelpText);
	List = Tree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Box->AddChildToVerticalBox(List)->SetPadding(FMargin(0.f, 6.f));
	return Box;
}

void UGrimWorkTab::Refresh()
{
	const UGrimWorkBoard* Board = GetBoard();
	Rows.Reset();
	for (AGrimCreature* Creature : Board ? Board->GetWorkers() : TArray<AGrimCreature*>())
	{
		for (const FGrimWorkDefinition& Work : UGrimWorkSettings::GetWorks())
		{
			if (!Creature->GetSpecies() || !Creature->GetSpecies()->WorkTags.HasTag(Work.Row.WorkTag))
			{
				continue;
			}
			const int32 Index = Rows.Add({ Creature, Work.Id });
			if (!Labels.IsValidIndex(Index))
			{
				UTextBlock* Label = nullptr;
				UGrimIdButton* Button = MakeButton(Tree, Index, FText::GetEmpty(), 660.f, 34.f, &Label);
				Button->OnIdClicked.BindUObject(this, &UGrimWorkTab::HandleClicked);
				UWidget* Sized = GrimUIData::MakeSizeBox(Tree, Button, 660.f, 34.f);
				List->AddChildToVerticalBox(Sized)->SetPadding(FMargin(0.f, 2.f));
				Label->SetAutoWrapText(false);
				Labels.Add(Label);
				Buttons.Add(Sized);
			}
			const UAbilitySystemComponent* ASC = Creature->GetAbilitySystemComponent();
			const bool bOn = Board->IsOn(*Creature, Work.Id);
			const FText State = !bOn ? LOCTEXT("Off", "꺼짐") : ASC && ASC->HasMatchingGameplayTag(Work.Row.WorkTag) ? LOCTEXT("Working", "일하는 중") : LOCTEXT("On", "켜짐");
			Labels[Index]->SetText(FText::Format(LOCTEXT("Row", "{0} — {1}: {2}"), FText::FromString(Creature->GetTaming()->GetDisplayName()), Work.Row.DisplayName, State));
		}
	}
	for (int32 Index = 0; Index < Buttons.Num(); ++Index)
	{
		Buttons[Index]->SetVisibility(Index < Rows.Num() ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
	}
	HelpText->SetText(Rows.IsEmpty()
		? LOCTEXT("Empty", "일할 줄 아는 생물이 없다. 생물 상자에서 풀어놓으면 여기 나온다.")
		: LOCTEXT("Help", "줄을 누르면 그 일을 켜고 끈다."));
}

void UGrimWorkTab::HandleClicked(int32 Index)
{
	const APlayerController* Player = GetOwningPlayer();
	UGrimWorkOrderComponent* Order = Player && Player->PlayerState ? Player->PlayerState->FindComponentByClass<UGrimWorkOrderComponent>() : nullptr;
	const UGrimWorkBoard* Board = GetBoard();
	AGrimCreature* Creature = Rows.IsValidIndex(Index) ? Rows[Index].Creature.Get() : nullptr;
	if (Order && Board && Creature)
	{
		Order->ServerSetWork(Creature, Rows[Index].WorkId, !Board->IsOn(*Creature, Rows[Index].WorkId));
	}
	MarkDirty();
}

#undef LOCTEXT_NAMESPACE
