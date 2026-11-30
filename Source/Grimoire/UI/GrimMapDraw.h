#pragma once

#include "CoreMinimal.h"
#include "Styling/SlateBrush.h"
#include "Fonts/SlateFontInfo.h"
#include "World/GrimMapTypes.h"

class FSlateWindowElementList;
class UTexture2D;
struct FGeometry;

/**
 * 미니맵 · 큰 지도가 같이 쓰는 그리기 도우미(docs/systems/map-minimap.md) — 위젯 블루프린트 · 머티리얼 에셋 없이 Slate 로 바로 그린다.
 *  - 지도 · 층 그림: Content/Grimoire/Data/Map 의 그림 파일을 런타임에 읽어 밉 있는 임시 텍스처로(한 번 읽어 둔다).
 *  - 아이콘 모양: 프로그램이 64 px 그림(흰 채움 + 검은 테두리, 계단 없음)을 만들어 색으로 물들인다.
 */
namespace GrimMapDraw
{
	/** 지도 폴더의 그림 파일 → 브러시(없거나 못 읽으면 nullptr). 한 번 읽은 것은 들고 있다 */
	GRIMOIRE_API const FSlateBrush* GetImageBrush(const FString& FileName);

	/** 아이콘 모양 브러시 */
	GRIMOIRE_API const FSlateBrush* GetShapeBrush(EGrimMapIconShape Shape);

	/** 테두리 고리(바깥 반지름 = 그림 끝, 띠 두께 = 반지름의 8 %) */
	GRIMOIRE_API const FSlateBrush* GetRingBrush();

	/** 부드러운 원판(그림자 · 바탕) */
	GRIMOIRE_API const FSlateBrush* GetDiscBrush();

	/** 끝이 또렷한 원판(종이 바탕) */
	GRIMOIRE_API const FSlateBrush* GetSolidDiscBrush();

	/** 흰 사각형 */
	GRIMOIRE_API const FSlateBrush* GetWhiteBrush();

	/** 화면 높이 1080 에 대한 비율 */
	GRIMOIRE_API float UIScale(const FGeometry& Geometry);

	/**
	 * 원(가운데 Center, 반지름 Radius px)을 그림으로 채운다 — 가장자리 점마다 UVFor(화면 차이 px) 로 그림 자리를 묻는다.
	 * 돌아가는 미니맵 · 원 밖은 그리지 않는 층 지도에 쓴다.
	 */
	GRIMOIRE_API void DrawTexturedCircle(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geometry, const FSlateBrush* Brush,
		const FVector2D& Center, float Radius, TFunctionRef<FVector2D(const FVector2D&)> UVFor, const FLinearColor& Tint, int32 Segments = 72);

	/** 축에 맞는 사각형 그림(UV 범위 지정) — 큰 지도 */
	GRIMOIRE_API void DrawTexturedRect(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geometry, const FSlateBrush* Brush,
		const FVector2D& TopLeft, const FVector2D& BottomRight, const FVector2D& UV0, const FVector2D& UV1, const FLinearColor& Tint);

	/** 아이콘 하나(가운데 · 지름 px · 시계 방향 각 도) */
	GRIMOIRE_API void DrawIcon(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geometry, EGrimMapIconShape Shape,
		const FVector2D& Center, float Size, const FLinearColor& Color, float AngleDeg = 0.f);

	/** 글자(가운데 맞춤, 검은 테두리) — 그린 크기를 돌려준다 */
	GRIMOIRE_API FVector2D DrawLabel(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geometry, const FString& Text,
		const FVector2D& Center, int32 FontSize, const FLinearColor& Color, bool bBold = false, float OutlineSize = 1.f);

	/** 글자 크기 재기 */
	GRIMOIRE_API FVector2D MeasureLabel(const FString& Text, int32 FontSize, bool bBold = false);

	GRIMOIRE_API FSlateFontInfo MakeFont(int32 Size, bool bBold, float OutlineSize);

	/** 순수 계산(테스트): 모양 안쪽 판정 — p 는 [-1, 1], 위가 −Y */
	GRIMOIRE_API bool ShapeContains(EGrimMapIconShape Shape, const FVector2D& P);
}
