#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "World/GrimMapSubsystem.h"
#include "World/GrimMapTypes.h"
#include "GrimMinimapWidget.generated.h"

/**
 * 미니맵(Q167 — docs/systems/map-minimap.md): 화면 오른쪽 아래 둥근 지도, 지름 = 화면 높이의 20 %, 가운데 내 화살표.
 * 지도가 카메라를 따라 돈다(설정에서 북쪽 고정). 테두리에 북쪽 「N」, 아래 띠에 지금 구역 · 시각.
 * 마법탑 안에서는 층별 평면도로 바뀌고 층 이름을 띄운다(Q169). 위젯 트리 없이 NativePaint 로 그린다 — 입력을 받지 않는다.
 */
UCLASS()
class GRIMOIRE_API UGrimMinimapWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	/** 줌 단계 바꾸기(−1 = 탈것에 따라 자동) */
	void SetZoomOverride(int32 ZoomIndex) { ZoomOverride = ZoomIndex; }

	/** 북쪽 고정 · 돌아감(설정 값을 이 화면에서만 덮는다, −1 = 설정대로) */
	void SetRotateOverride(int32 Rotate) { RotateOverride = Rotate; }

	/** 마지막으로 그린 상태(테스트 · 콘솔) */
	int32 GetLastIconCount() const { return LastDrawnIcons; }
	const FGrimMapInteriorHit& GetLastInterior() const { return Interior; }
	float GetLastRadiusMeters() const { return LastRadiusMeters; }
	/** 던전 안이면 그 던전 이름을 띠에, 바깥 지형 · 가 본 표식 · 핀 · 바깥 아이콘은 그리지 않는다(QA-DGN-070) */
	bool IsInDungeonView() const { return bInDungeon; }
	const FText& GetLastZoneText() const { return ZoneText; }

protected:
	virtual void NativeConstruct() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual int32 NativePaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

private:
	void Gather();

	TArray<FGrimMapIcon> Icons;
	FGrimMapInteriorHit Interior;
	FText ZoneText;
	FText TimeText;
	bool bInDungeon = false;
	float GatherTimer = 0.f;
	float BlinkClock = 0.f;
	int32 ZoomOverride = -1;
	int32 RotateOverride = -1;
	mutable int32 LastDrawnIcons = 0;
	mutable float LastRadiusMeters = 0.f;
};
