#include "Creatures/Breeding/GrimBreedingTab.h"
#include "Creatures/Breeding/GrimBreedingOrderComponent.h"
#include "Creatures/Breeding/GrimBreedingPen.h"
#include "Creatures/Breeding/GrimBreedingSettings.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureSettings.h"
#include "Creatures/GrimCreatureSpecies.h"
#include "Creatures/GrimCreatureTamingComponent.h"
#include "Base/GrimBuilderComponent.h"
#include "UI/GrimUIData.h"
#include "Blueprint/WidgetTree.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"

#define LOCTEXT_NAMESPACE "GrimBreedingTab"

FName UGrimBreedingTab::GetTabId() const
{
	return AGrimBreedingPen::TabId;
}

FText UGrimBreedingTab::GetLabel() const
{
	return LOCTEXT("Tab", "번식장");
}

AGrimBreedingPen* UGrimBreedingTab::GetPen() const
{
	const UGrimBuilderComponent* Builder = GetBuilder();
	return Builder ? Cast<AGrimBreedingPen>(Builder->GetOpenStation()) : nullptr;
}

FString UGrimBreedingTab::GetMyId() const
{
	const APlayerController* Player = GetOwningPlayer();
	const UGrimBreedingOrderComponent* Order = Player ? UGrimBreedingOrderComponent::FindFor(Player->PlayerState) : nullptr;
	return Order ? Order->GetPlayerId() : FString();
}

FString UGrimBreedingTab::DescribeCandidate(const FGrimCreatureInstance& Instance, const FString& Name, bool bBusy)
{
	FString Text = FString::Printf(TEXT("%s %s · 충성도 %d · 크기 %.2f · 능력치 %.2f"), *Name, Instance.Sex == EGrimCreatureSex::Male ? TEXT("수") : TEXT("암"),
		FMath::FloorToInt(Instance.Loyalty), Instance.SizeScale, Instance.StatScale);
	if (Instance.Generation > 0)
	{
		Text += FString::Printf(TEXT(" · %d세대"), Instance.Generation);
	}
	if (Instance.bGiant)
	{
		Text += TEXT(" · 거대");
	}
	if (Instance.bMutant)
	{
		Text += TEXT(" · 돌연변이");
	}
	if (bBusy)
	{
		Text += TEXT(" · 번식 중");
	}
	return Text;
}

EGrimBreedingBlock UGrimBreedingTab::CheckSelection() const
{
	const FRow* A = Selected.IsValidIndex(0) ? Rows.FindByPredicate([this](const FRow& Row) { return Row.SpeciesId == Selected[0].Key && Row.Seed == Selected[0].Value; }) : nullptr;
	const FRow* B = Selected.IsValidIndex(1) ? Rows.FindByPredicate([this](const FRow& Row) { return Row.SpeciesId == Selected[1].Key && Row.Seed == Selected[1].Value; }) : nullptr;
	if (!A || !B)
	{
		return EGrimBreedingBlock::Missing;
	}
	return GrimBreedingMath::CheckPair(A->Instance, B->Instance, UGrimBreedingSettings::Get()->Tuning.MinLoyalty, GetMyId());
}

UWidget* UGrimBreedingTab::BuildContent(UWidgetTree* InTree)
{
	Tree = InTree;
	UVerticalBox* Box = Tree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	StateText = GrimUIData::MakeText(Tree, FText::GetEmpty(), 15, FLinearColor(0.95f, 0.88f, 0.7f), true);
	Box->AddChildToVerticalBox(StateText);
	ChildText = GrimUIData::MakeText(Tree, FText::GetEmpty(), 13, FLinearColor(0.75f, 0.85f, 0.75f));
	Box->AddChildToVerticalBox(ChildText)->SetPadding(FMargin(0.f, 2.f));

	UHorizontalBox* Actions = Tree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	UGrimIdButton* Start = MakeButton(Tree, StartId, LOCTEXT("Start", "넣기"), 160.f, 36.f);
	Start->OnIdClicked.BindUObject(this, &UGrimBreedingTab::HandleClicked);
	StartButton = GrimUIData::MakeSizeBox(Tree, Start, 160.f, 36.f);
	Actions->AddChildToHorizontalBox(StartButton)->SetPadding(FMargin(0.f, 0.f, 8.f, 0.f));
	UGrimIdButton* Cancel = MakeButton(Tree, CancelId, LOCTEXT("Cancel", "그만두기"), 160.f, 36.f);
	Cancel->OnIdClicked.BindUObject(this, &UGrimBreedingTab::HandleClicked);
	CancelButton = GrimUIData::MakeSizeBox(Tree, Cancel, 160.f, 36.f);
	Actions->AddChildToHorizontalBox(CancelButton);
	Box->AddChildToVerticalBox(Actions)->SetPadding(FMargin(0.f, 6.f));

	CheckText = GrimUIData::MakeText(Tree, FText::GetEmpty(), 13, FLinearColor(1.f, 0.75f, 0.45f));
	Box->AddChildToVerticalBox(CheckText);
	MessageText = GrimUIData::MakeText(Tree, FText::GetEmpty(), 13, FLinearColor(0.65f, 0.65f, 0.65f));
	Box->AddChildToVerticalBox(MessageText);
	List = Tree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Box->AddChildToVerticalBox(List)->SetPadding(FMargin(0.f, 6.f));
	return Box;
}

void UGrimBreedingTab::Refresh()
{
	const AGrimBreedingPen* Pen = GetPen();
	if (!Pen)
	{
		return;
	}
	const FString MyId = GetMyId();
	StateText->SetText(Pen->DescribeState());
	const FGrimCreatureInstance& Last = Pen->GetLastChild();
	const UGrimCreatureSpecies* LastSpecies = Last.IsValid() ? UGrimCreatureSettings::Get()->FindSpecies(Last.SpeciesId) : nullptr;
	const FString LastName = LastSpecies ? LastSpecies->DisplayName.ToString() : Last.SpeciesId.ToString();
	ChildText->SetText(Last.IsValid()
		? FText::FromString(FString::Printf(TEXT("마지막 새끼: %s"), *DescribeCandidate(Last, LastName, false)))
		: FText::GetEmpty());

	Rows.Reset();
	for (const FGrimBreedingCandidate& Candidate : Pen->GatherCandidates(MyId))
	{
		const AGrimCreature* Creature = Candidate.Creature.Get();
		const UGrimCreatureTamingComponent* Taming = Creature ? Creature->GetTaming() : nullptr;
		const FString Name = Taming ? Taming->GetDisplayName() : Candidate.Instance.SpeciesId.ToString();
		const int32 Index = Rows.Add({ Candidate.Instance.SpeciesId, Candidate.Instance.Seed, Candidate.Instance, Candidate.bBusy });
		if (!Labels.IsValidIndex(Index))
		{
			UTextBlock* Label = nullptr;
			UGrimIdButton* Button = MakeButton(Tree, Index, FText::GetEmpty(), 660.f, 34.f, &Label);
			Button->OnIdClicked.BindUObject(this, &UGrimBreedingTab::HandleClicked);
			UWidget* Sized = GrimUIData::MakeSizeBox(Tree, Button, 660.f, 34.f);
			List->AddChildToVerticalBox(Sized)->SetPadding(FMargin(0.f, 2.f));
			Label->SetAutoWrapText(false);
			Labels.Add(Label);
			Buttons.Add(Sized);
		}
		const bool bPicked = Selected.ContainsByPredicate([&Candidate](const TPair<FName, int32>& Pick) { return Pick.Key == Candidate.Instance.SpeciesId && Pick.Value == Candidate.Instance.Seed; });
		Labels[Index]->SetText(FText::FromString(FString::Printf(TEXT("%s%s"), bPicked ? TEXT("▶ ") : TEXT(""), *DescribeCandidate(Candidate.Instance, Name, Candidate.bBusy))));
	}
	for (int32 Index = 0; Index < Buttons.Num(); ++Index)
	{
		Buttons[Index]->SetVisibility(Index < Rows.Num() ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
	}
	// 고른 것이 사라졌으면 뺀다.
	Selected.RemoveAll([this](const TPair<FName, int32>& Pick) { return !Rows.ContainsByPredicate([&Pick](const FRow& Row) { return Row.SpeciesId == Pick.Key && Row.Seed == Pick.Value; }); });

	const bool bEmpty = Pen->GetState() == EGrimBreedingState::Empty;
	StartButton->SetVisibility(bEmpty ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
	CancelButton->SetVisibility(Pen->GetState() == EGrimBreedingState::Breeding || Pen->GetState() == EGrimBreedingState::Paused ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
	if (!bEmpty)
	{
		CheckText->SetText(FText::GetEmpty());
	}
	else if (Rows.IsEmpty())
	{
		CheckText->SetText(LOCTEXT("NoCandidates", "풀어놓은 내 생물이 없다. 거점의 생물 상자에서 풀어놓으면 여기 나온다."));
	}
	else
	{
		CheckText->SetText(GrimBreedingMath::BlockText(CheckSelection(), UGrimBreedingSettings::Get()->Tuning.MinLoyalty));
	}
	const APlayerController* Player = GetOwningPlayer();
	const UGrimBreedingOrderComponent* Order = Player ? UGrimBreedingOrderComponent::FindFor(Player->PlayerState) : nullptr;
	// 서버 알림(「번식을 시작했다 — …」)은 그 뒤 새끼가 나면 낡은 말이라 감춘다 — 알림이 온 때의 새끼 수와 견준다.
	const FText Message = Order ? Order->GetLastMessage() : FText::GetEmpty();
	if (!Message.ToString().Equals(ShownMessage))
	{
		ShownMessage = Message.ToString();
		MessageChildCount = Pen->GetChildCount();
	}
	MessageText->SetText(Pen->GetChildCount() == MessageChildCount ? Message : FText::GetEmpty());
}

void UGrimBreedingTab::HandleClicked(int32 Id)
{
	AGrimBreedingPen* Pen = GetPen();
	const APlayerController* Player = GetOwningPlayer();
	UGrimBreedingOrderComponent* Order = Player ? UGrimBreedingOrderComponent::FindFor(Player->PlayerState) : nullptr;
	if (!Pen)
	{
		return;
	}
	if (Id == StartId)
	{
		const EGrimBreedingBlock Block = CheckSelection();
		UE_LOG(LogGrimCreatures, Display, TEXT("[Client] 번식장 넣기 누름 — %s"), *GrimBreedingMath::BlockText(Block, UGrimBreedingSettings::Get()->Tuning.MinLoyalty).ToString());
		// 화면이 막혀도 까닭은 이미 보인다. 맞으면 서버가 다시 판정한다.
		if (Block == EGrimBreedingBlock::Ok && Order)
		{
			Order->ServerStart(Pen, Selected[0].Key, Selected[0].Value, Selected[1].Value);
			Selected.Reset();
		}
	}
	else if (Id == CancelId)
	{
		if (Order)
		{
			Order->ServerCancel(Pen);
		}
	}
	else if (Rows.IsValidIndex(Id))
	{
		const TPair<FName, int32> Pick(Rows[Id].SpeciesId, Rows[Id].Seed);
		if (Selected.Contains(Pick))
		{
			Selected.Remove(Pick);
		}
		else
		{
			if (Selected.Num() >= 2)
			{
				Selected.RemoveAt(0);
			}
			Selected.Add(Pick);
		}
	}
	MarkDirty();
}

#undef LOCTEXT_NAMESPACE
