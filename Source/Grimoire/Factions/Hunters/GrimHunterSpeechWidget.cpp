#include "Factions/Hunters/GrimHunterSpeechWidget.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/TextBlock.h"

TSharedRef<SWidget> UGrimHunterSpeechWidget::RebuildWidget()
{
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		Box = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("Bubble"));
		Box->SetBrushColor(FLinearColor(0.02f, 0.02f, 0.03f, 0.72f));
		Box->SetPadding(FMargin(10.f, 4.f));
		Text = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("Line"));
		FSlateFontInfo Font = Text->GetFont();
		Font.Size = 15;
		Text->SetFont(Font);
		Text->SetColorAndOpacity(FSlateColor(FLinearColor(0.95f, 0.9f, 0.85f)));
		Text->SetText(PendingLine);
		Box->SetContent(Text);
		WidgetTree->RootWidget = Box;
	}
	return Super::RebuildWidget();
}

void UGrimHunterSpeechWidget::SetLine(const FText& Line)
{
	PendingLine = Line;
	if (Text)
	{
		Text->SetText(Line);
	}
}
