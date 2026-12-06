#include "Creatures/Boss/GrimBossBarWidget.h"
#include "Creatures/Boss/GrimBossCreature.h"
#include "UI/GrimUIData.h"
#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/ProgressBar.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"

namespace GrimBossBarLocal
{
	const FLinearColor Fill(0.86f, 0.74f, 0.42f, 1.f);
	const FLinearColor EnragedFill(0.92f, 0.46f, 0.22f, 1.f);
	const FLinearColor NameColor(0.96f, 0.93f, 0.86f, 1.f);
	constexpr float Width = 640.f;
	constexpr float Height = 12.f;
	// 화면 위에서 고정 24 px — HUD 알림(90 px) · 구역 띠(12 %) 보다 위에 끝나야 글씨가 겹치지 않는다(QA-DGN-027)
	constexpr float TopOffset = 24.f;
}

TSharedRef<SWidget> UGrimBossBarWidget::RebuildWidget()
{
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		BuildTree();
	}
	return Super::RebuildWidget();
}

void UGrimBossBarWidget::BuildTree()
{
	using namespace GrimBossBarLocal;
	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("Root"));
	WidgetTree->RootWidget = Canvas;
	Canvas->SetVisibility(ESlateVisibility::HitTestInvisible);

	Column = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	UCanvasPanelSlot* ColumnSlot = Canvas->AddChildToCanvas(Column);
	ColumnSlot->SetAnchors(FAnchors(0.5f, 0.f));
	ColumnSlot->SetPosition(FVector2D(0.f, TopOffset));
	ColumnSlot->SetAlignment(FVector2D(0.5f, 0.f));
	ColumnSlot->SetAutoSize(true);

	NameText = GrimUIData::MakeText(WidgetTree, FText::GetEmpty(), 20, NameColor, true);
	FSlateFontInfo NameFont = GrimUIData::Font(20, true);
	NameFont.OutlineSettings.OutlineSize = 1;
	NameFont.OutlineSettings.OutlineColor = FLinearColor(0.f, 0.f, 0.f, 0.7f);
	NameText->SetFont(NameFont);
	NameText->SetJustification(ETextJustify::Center);
	UVerticalBoxSlot* NameSlot = Column->AddChildToVerticalBox(NameText);
	NameSlot->SetHorizontalAlignment(HAlign_Center);
	NameSlot->SetPadding(FMargin(0.f, 0.f, 0.f, 4.f));

	HealthBar = GrimUIData::MakeBar(WidgetTree, Fill);
	HealthBar->SetPercent(1.f);
	Column->AddChildToVerticalBox(GrimUIData::MakeSizeBox(WidgetTree, HealthBar, Width, Height))->SetHorizontalAlignment(HAlign_Center);

	Column->SetVisibility(ESlateVisibility::Collapsed);
}

float UGrimBossBarWidget::ComputePercent(float Health, float MaxHealth)
{
	return MaxHealth > 0.f ? FMath::Clamp(Health / MaxHealth, 0.f, 1.f) : 0.f;
}

void UGrimBossBarWidget::SetBoss(AGrimBossCreature* InBoss)
{
	if (Boss.Get() == InBoss)
	{
		return;
	}
	Boss = InBoss;
	if (NameText && InBoss)
	{
		const FGrimBossRow* Row = InBoss->GetRow();
		const FText Name = Row ? (Row->Title.IsEmpty() ? Row->DisplayName : FText::Format(NSLOCTEXT("GrimBoss", "BarName", "{0} — {1}"), Row->DisplayName, Row->Title)) : FText::GetEmpty();
		NameText->SetText(Name);
	}
}

void UGrimBossBarWidget::SetShown(bool bShown)
{
	if (bWantShown == bShown)
	{
		return;
	}
	bWantShown = bShown;
	if (Column)
	{
		Column->SetVisibility(bShown ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
	}
}

void UGrimBossBarWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	const AGrimBossCreature* BossActor = Boss.Get();
	if (!BossActor || !HealthBar)
	{
		if (Column)
		{
			Column->SetVisibility(ESlateVisibility::Collapsed);
		}
		return;
	}
	// 막대는 조금 늦게 따라간다(큰 한 방이 보이게)
	const float Target = ComputePercent(BossActor->GetHealth(), BossActor->GetMaxHealth());
	ShownPercent = Target > ShownPercent ? Target : FMath::FInterpTo(ShownPercent, Target, InDeltaTime, 8.f);
	HealthBar->SetPercent(ShownPercent);
	HealthBar->SetFillColorAndOpacity(BossActor->IsEnraged() ? GrimBossBarLocal::EnragedFill : GrimBossBarLocal::Fill);
}
