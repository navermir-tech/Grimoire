#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "World/GrimMapSubsystem.h"
#include "World/GrimMapTypes.h"
#include "GrimWorldMapWidget.generated.h"

/**
 * 큰 지도(M — docs/systems/map-minimap.md): 미니맵과 같은 종이 지도를 화면 가득. 휠 = 확대, 끌기 = 옮기기, 왼쪽 클릭 = 핀 찍기 · 지우기.
 * 가 본 구역의 이름 · 가 본 흥미지점 · 지물(Q168), 일행 · 핀 · 추적하는 퀘스트 목표. 마법탑 안에서 열면 층 지도부터(Tab = 바깥 지도 ↔ 층 지도, PageUp/PageDown = 층).
 * 위젯 트리 없이 NativePaint 로 그린다. 여닫기는 UGrimUISubsystem(IA_ToggleMap · Esc).
 */
UCLASS()
class GRIMOIRE_API UGrimWorldMapWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	/** 열 때: 내 자리를 가운데로, 실내면 그 층부터 */
	void ResetView();

	/** 층 지도 보기(Interior = INDEX_NONE 이면 바깥 지도) — 콘솔 · 테스트 */
	void ShowFloor(int32 InteriorIndex, int32 FloorIndex);

	/** 보는 범위(화면 높이에 든 지도 길이 m) */
	void SetSpan(float SpanMeters);
	void SetCenter(const FVector2D& MapCenter) { CenterMap = MapCenter; }

	bool IsShowingInterior() const { return ViewInterior != INDEX_NONE; }

protected:
	virtual void NativeConstruct() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual int32 NativePaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;
	virtual FReply NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;
	virtual FReply NativeOnMouseButtonUp(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;
	virtual FReply NativeOnMouseMove(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;
	virtual FReply NativeOnMouseWheel(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;
	virtual bool NativeSupportsKeyboardFocus() const override { return true; }

private:
	const FGrimMapData& GetData() const;
	/** 화면 px ↔ 지도 m(바깥 지도) 또는 층 가운데에서 m(층 지도 — 같은 축) */
	FVector2D ScreenToMap(const FVector2D& Screen, const FVector2D& ViewSize) const;
	FVector2D MapToScreen(const FVector2D& Map, const FVector2D& ViewSize) const;
	float PixelsPerMeter(const FVector2D& ViewSize) const;
	void ZoomAt(const FVector2D& Screen, const FVector2D& ViewSize, float Factor);
	void StepFloor(int32 Delta);
	void ToggleInterior();
	void Close();

	/** 층 단추 자리(그릴 때 채운다 — 누름 판정) */
	mutable TArray<TPair<FSlateRect, int32>> FloorButtons;
	mutable FVector2D LastViewSize = FVector2D(1920.f, 1080.f);

	TArray<FGrimMapIcon> Icons;
	FGrimMapInteriorHit MyInterior;
	FVector2D CenterMap = FVector2D::ZeroVector;
	float SpanMeters = 1400.f;
	float SavedWorldSpan = 1400.f;
	FVector2D SavedWorldCenter = FVector2D::ZeroVector;
	int32 ViewInterior = INDEX_NONE;
	int32 ViewFloor = INDEX_NONE;
	float GatherTimer = 0.f;
	float BlinkClock = 0.f;
	bool bMouseDown = false;
	bool bDragged = false;
	FVector2D PressScreen = FVector2D::ZeroVector;
	FVector2D PressCenter = FVector2D::ZeroVector;
};
