#include "UI/GrimMapDraw.h"

#include "World/GrimMapSettings.h"
#include "Engine/Texture2D.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "ImageCore.h"
#include "ImageUtils.h"
#include "Layout/Geometry.h"
#include "Misc/Paths.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"
#include "TextureResource.h"

namespace GrimMapDrawLocal
{
	struct FBrushEntry
	{
		TObjectPtr<UTexture2D> Texture = nullptr;
		FSlateBrush Brush;
	};

	// 텍스처는 AddToRoot 로 들고 있다(지도 몇 장 · 아이콘 몇 개 — 프로세스가 끝날 때까지)
	TMap<FString, TUniquePtr<FBrushEntry>> GImages;
	TMap<int32, TUniquePtr<FBrushEntry>> GShapes;

	UTexture2D* MakeTexture(int32 Width, int32 Height, const TArray<FColor>& Pixels, const TCHAR* DebugName)
	{
		if (Width <= 0 || Height <= 0 || Pixels.Num() != Width * Height)
		{
			return nullptr;
		}
		UTexture2D* Texture = UTexture2D::CreateTransient(Width, Height, PF_B8G8R8A8, MakeUniqueObjectName(GetTransientPackage(), UTexture2D::StaticClass(), FName(DebugName)));
		if (!Texture)
		{
			return nullptr;
		}
		Texture->SRGB = true;
		Texture->Filter = TF_Trilinear;
		Texture->AddressX = TA_Clamp;
		Texture->AddressY = TA_Clamp;
		Texture->NeverStream = true;
		Texture->LODGroup = TEXTUREGROUP_UI;
		FTexturePlatformData* Platform = Texture->GetPlatformData();
		{
			FTexture2DMipMap& Mip = Platform->Mips[0];
			void* Data = Mip.BulkData.Lock(LOCK_READ_WRITE);
			FMemory::Memcpy(Data, Pixels.GetData(), Pixels.Num() * sizeof(FColor));
			Mip.BulkData.Unlock();
		}
		// 밉: 2 × 2 평균(큰 지도를 멀리 볼 때 지글거리지 않게)
		TArray<FColor> Previous = Pixels;
		int32 MipW = Width, MipH = Height;
		while (MipW > 1 || MipH > 1)
		{
			const int32 NextW = FMath::Max(1, MipW / 2);
			const int32 NextH = FMath::Max(1, MipH / 2);
			TArray<FColor> Next;
			Next.SetNumUninitialized(NextW * NextH);
			for (int32 Y = 0; Y < NextH; ++Y)
			{
				for (int32 X = 0; X < NextW; ++X)
				{
					uint32 Sum[4] = { 0, 0, 0, 0 };
					for (int32 DY = 0; DY < 2; ++DY)
					{
						for (int32 DX = 0; DX < 2; ++DX)
						{
							const FColor& C = Previous[FMath::Min(Y * 2 + DY, MipH - 1) * MipW + FMath::Min(X * 2 + DX, MipW - 1)];
							Sum[0] += C.R; Sum[1] += C.G; Sum[2] += C.B; Sum[3] += C.A;
						}
					}
					Next[Y * NextW + X] = FColor(Sum[0] / 4, Sum[1] / 4, Sum[2] / 4, Sum[3] / 4);
				}
			}
			FTexture2DMipMap* Mip = new FTexture2DMipMap(NextW, NextH, 1);
			Platform->Mips.Add(Mip);
			Mip->BulkData.Lock(LOCK_READ_WRITE);
			void* Data = Mip->BulkData.Realloc(static_cast<int64>(Next.Num()) * sizeof(FColor));
			FMemory::Memcpy(Data, Next.GetData(), Next.Num() * sizeof(FColor));
			Mip->BulkData.Unlock();
			Previous = MoveTemp(Next);
			MipW = NextW;
			MipH = NextH;
		}
		Texture->UpdateResource();
		Texture->AddToRoot();
		return Texture;
	}

	FBrushEntry* MakeEntry(UTexture2D* Texture)
	{
		FBrushEntry* Entry = new FBrushEntry();
		Entry->Texture = Texture;
		Entry->Brush.SetResourceObject(Texture);
		Entry->Brush.ImageSize = Texture ? FVector2D(Texture->GetSizeX(), Texture->GetSizeY()) : FVector2D(1, 1);
		Entry->Brush.DrawAs = ESlateBrushDrawType::Image;
		Entry->Brush.Tiling = ESlateBrushTileType::NoTile;
		return Entry;
	}

	bool InPolygon(const FVector2D& P, const TArray<FVector2D>& Poly)
	{
		bool bInside = false;
		for (int32 I = 0, J = Poly.Num() - 1; I < Poly.Num(); J = I++)
		{
			if (((Poly[I].Y > P.Y) != (Poly[J].Y > P.Y)) && (P.X < (Poly[J].X - Poly[I].X) * (P.Y - Poly[I].Y) / (Poly[J].Y - Poly[I].Y) + Poly[I].X))
			{
				bInside = !bInside;
			}
		}
		return bInside;
	}

	/** 모양 그림: 흰 채움 + 검은 테두리(채움 모양을 키운 것), 4 × 4 겹 샘플로 계단을 없앤다 */
	UTexture2D* MakeShapeTexture(EGrimMapIconShape Shape)
	{
		constexpr int32 Size = 64;
		constexpr int32 SS = 4;
		constexpr float Outline = 1.22f;
		TArray<FColor> Pixels;
		Pixels.SetNumZeroed(Size * Size);
		for (int32 Y = 0; Y < Size; ++Y)
		{
			for (int32 X = 0; X < Size; ++X)
			{
				int32 Fill = 0, Rim = 0;
				for (int32 SY = 0; SY < SS; ++SY)
				{
					for (int32 SX = 0; SX < SS; ++SX)
					{
						const FVector2D P((X + (SX + 0.5f) / SS) / Size * 2.f - 1.f, (Y + (SY + 0.5f) / SS) / Size * 2.f - 1.f);
						if (GrimMapDraw::ShapeContains(Shape, P))
						{
							++Fill;
						}
						else if (GrimMapDraw::ShapeContains(Shape, P / Outline))
						{
							++Rim;
						}
					}
				}
				const float Total = SS * SS;
				const float A = (Fill + Rim) / Total;
				const float White = (Fill + Rim) > 0 ? static_cast<float>(Fill) / (Fill + Rim) : 0.f;
				const uint8 V = static_cast<uint8>(FMath::Clamp(White * 255.f, 0.f, 255.f));
				Pixels[Y * Size + X] = FColor(V, V, V, static_cast<uint8>(A * 255.f));
			}
		}
		return MakeTexture(Size, Size, Pixels, TEXT("GrimMapShape"));
	}

	/** 고리 · 원판(가운데에서 반지름 비율로 알파) */
	UTexture2D* MakeRadialTexture(int32 Size, TFunctionRef<float(float)> AlphaAt, const TCHAR* Name)
	{
		TArray<FColor> Pixels;
		Pixels.SetNumUninitialized(Size * Size);
		for (int32 Y = 0; Y < Size; ++Y)
		{
			for (int32 X = 0; X < Size; ++X)
			{
				const float R = FVector2D((X + 0.5f) / Size * 2.f - 1.f, (Y + 0.5f) / Size * 2.f - 1.f).Size();
				Pixels[Y * Size + X] = FColor(255, 255, 255, static_cast<uint8>(FMath::Clamp(AlphaAt(R), 0.f, 1.f) * 255.f));
			}
		}
		return MakeTexture(Size, Size, Pixels, Name);
	}

	const FSlateBrush* CachedSpecial(int32 Key, TFunctionRef<UTexture2D*()> Make)
	{
		if (const TUniquePtr<FBrushEntry>* Found = GShapes.Find(Key))
		{
			return (*Found)->Texture ? &(*Found)->Brush : nullptr;
		}
		UTexture2D* Texture = Make();
		FBrushEntry* Entry = MakeEntry(Texture);
		GShapes.Add(Key, TUniquePtr<FBrushEntry>(Entry));
		return Texture ? &Entry->Brush : nullptr;
	}
}

bool GrimMapDraw::ShapeContains(EGrimMapIconShape Shape, const FVector2D& P)
{
	using namespace GrimMapDrawLocal;
	switch (Shape)
	{
	case EGrimMapIconShape::Circle:
		return P.SizeSquared() <= 0.78f * 0.78f;
	case EGrimMapIconShape::Ring:
		return P.SizeSquared() <= 0.78f * 0.78f && P.SizeSquared() >= 0.45f * 0.45f;
	case EGrimMapIconShape::Square:
		return FMath::Abs(P.X) <= 0.66f && FMath::Abs(P.Y) <= 0.66f;
	case EGrimMapIconShape::Diamond:
		return FMath::Abs(P.X) + FMath::Abs(P.Y) <= 0.80f;
	case EGrimMapIconShape::Triangle:
	{
		static const TArray<FVector2D> Poly = { FVector2D(0.f, -0.80f), FVector2D(0.78f, 0.62f), FVector2D(-0.78f, 0.62f) };
		return InPolygon(P, Poly);
	}
	case EGrimMapIconShape::Arrow:
	{
		static const TArray<FVector2D> Poly = { FVector2D(0.f, -0.82f), FVector2D(0.62f, 0.70f), FVector2D(0.f, 0.36f), FVector2D(-0.62f, 0.70f) };
		return InPolygon(P, Poly);
	}
	case EGrimMapIconShape::Person:
	{
		// 머리(원) + 어깨 · 몸(반타원)
		if (FVector2D::DistSquared(P, FVector2D(0.f, -0.44f)) <= 0.26f * 0.26f)
		{
			return true;
		}
		const float BodyTop = -0.12f;
		const float BodyBottom = 0.76f;
		if (P.Y < BodyTop || P.Y > BodyBottom)
		{
			return false;
		}
		const float T = (BodyBottom - P.Y) / (BodyBottom - BodyTop); // 0 = 아래, 1 = 어깨 위
		return FMath::Square(P.X / 0.60f) + FMath::Square(T) <= 1.f;
	}
	case EGrimMapIconShape::Pin:
	{
		if (FVector2D::DistSquared(P, FVector2D(0.f, -0.32f)) <= 0.46f * 0.46f)
		{
			return true;
		}
		static const TArray<FVector2D> Poly = { FVector2D(-0.36f, -0.08f), FVector2D(0.36f, -0.08f), FVector2D(0.f, 0.84f) };
		return InPolygon(P, Poly);
	}
	case EGrimMapIconShape::Star:
	{
		static TArray<FVector2D> Poly;
		if (Poly.Num() == 0)
		{
			for (int32 K = 0; K < 10; ++K)
			{
				const float A = FMath::DegreesToRadians(K * 36.f);
				const float R = (K % 2 == 0) ? 0.82f : 0.36f;
				Poly.Add(FVector2D(FMath::Sin(A) * R, -FMath::Cos(A) * R + 0.06f));
			}
		}
		return InPolygon(P, Poly);
	}
	}
	return false;
}

const FSlateBrush* GrimMapDraw::GetImageBrush(const FString& FileName)
{
	using namespace GrimMapDrawLocal;
	if (FileName.IsEmpty())
	{
		return nullptr;
	}
	if (const TUniquePtr<FBrushEntry>* Found = GImages.Find(FileName))
	{
		return (*Found)->Texture ? &(*Found)->Brush : nullptr;
	}
	UTexture2D* Texture = nullptr;
	const FString Path = FPaths::Combine(UGrimMapSettings::GetDataDir(), FileName);
	FImage Image;
	if (FImageUtils::LoadImage(*Path, Image))
	{
		Image.ChangeFormat(ERawImageFormat::BGRA8, EGammaSpace::sRGB);
		TArray<FColor> Pixels;
		Pixels.SetNumUninitialized(Image.SizeX * Image.SizeY);
		FMemory::Memcpy(Pixels.GetData(), Image.RawData.GetData(), Pixels.Num() * sizeof(FColor));
		Texture = MakeTexture(Image.SizeX, Image.SizeY, Pixels, TEXT("GrimMapImage"));
		UE_LOG(LogGrimMap, Log, TEXT("지도 그림 %s %d x %d"), *FileName, Image.SizeX, Image.SizeY);
	}
	else
	{
		UE_LOG(LogGrimMap, Warning, TEXT("지도 그림 %s 를 읽지 못함"), *Path);
	}
	FBrushEntry* Entry = MakeEntry(Texture);
	GImages.Add(FileName, TUniquePtr<FBrushEntry>(Entry));
	return Texture ? &Entry->Brush : nullptr;
}

const FSlateBrush* GrimMapDraw::GetShapeBrush(EGrimMapIconShape Shape)
{
	return GrimMapDrawLocal::CachedSpecial(static_cast<int32>(Shape), [Shape]() { return GrimMapDrawLocal::MakeShapeTexture(Shape); });
}

const FSlateBrush* GrimMapDraw::GetRingBrush()
{
	return GrimMapDrawLocal::CachedSpecial(1000, []()
	{
		return GrimMapDrawLocal::MakeRadialTexture(512, [](float R)
		{
			const float Px = 2.f / 512.f;
			return FMath::Clamp((1.f - R) / Px, 0.f, 1.f) * FMath::Clamp((R - 0.92f) / Px, 0.f, 1.f);
		}, TEXT("GrimMapRing"));
	});
}

const FSlateBrush* GrimMapDraw::GetDiscBrush()
{
	return GrimMapDrawLocal::CachedSpecial(1001, []()
	{
		return GrimMapDrawLocal::MakeRadialTexture(128, [](float R) { return FMath::Clamp((1.f - R) / 0.3f, 0.f, 1.f); }, TEXT("GrimMapDisc"));
	});
}

const FSlateBrush* GrimMapDraw::GetSolidDiscBrush()
{
	return GrimMapDrawLocal::CachedSpecial(1002, []()
	{
		return GrimMapDrawLocal::MakeRadialTexture(512, [](float R) { return FMath::Clamp((1.f - R) / (2.f / 512.f), 0.f, 1.f); }, TEXT("GrimMapSolidDisc"));
	});
}

const FSlateBrush* GrimMapDraw::GetWhiteBrush()
{
	return FCoreStyle::Get().GetBrush(TEXT("WhiteBrush"));
}

float GrimMapDraw::UIScale(const FGeometry& Geometry)
{
	return FMath::Max(0.25f, static_cast<float>(Geometry.GetLocalSize().Y) / 1080.f);
}

void GrimMapDraw::DrawTexturedCircle(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geometry, const FSlateBrush* Brush,
	const FVector2D& Center, float Radius, TFunctionRef<FVector2D(const FVector2D&)> UVFor, const FLinearColor& Tint, int32 Segments)
{
	if (!Brush || !FSlateApplication::IsInitialized())
	{
		return;
	}
	const FSlateResourceHandle Handle = FSlateApplication::Get().GetRenderer()->GetResourceHandle(*Brush);
	const FSlateRenderTransform& Transform = Geometry.GetAccumulatedRenderTransform();
	const FColor Color = Tint.ToFColor(true);
	TArray<FSlateVertex> Verts;
	TArray<SlateIndex> Indexes;
	Verts.Reserve(Segments + 1);
	Indexes.Reserve(Segments * 3);
	Verts.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(Transform, FVector2f(Center), FVector2f(UVFor(FVector2D::ZeroVector)), Color));
	for (int32 K = 0; K < Segments; ++K)
	{
		const float A = 2.f * PI * K / Segments;
		const FVector2D Offset(FMath::Sin(A) * Radius, -FMath::Cos(A) * Radius);
		Verts.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(Transform, FVector2f(Center + Offset), FVector2f(UVFor(Offset)), Color));
	}
	for (int32 K = 0; K < Segments; ++K)
	{
		Indexes.Add(0);
		Indexes.Add(1 + K);
		Indexes.Add(1 + (K + 1) % Segments);
	}
	FSlateDrawElement::MakeCustomVerts(Out, Layer, Handle, Verts, Indexes, nullptr, 0, 0);
}

void GrimMapDraw::DrawTexturedRect(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geometry, const FSlateBrush* Brush,
	const FVector2D& TopLeft, const FVector2D& BottomRight, const FVector2D& UV0, const FVector2D& UV1, const FLinearColor& Tint)
{
	if (!Brush || !FSlateApplication::IsInitialized())
	{
		return;
	}
	const FSlateResourceHandle Handle = FSlateApplication::Get().GetRenderer()->GetResourceHandle(*Brush);
	const FSlateRenderTransform& Transform = Geometry.GetAccumulatedRenderTransform();
	const FColor Color = Tint.ToFColor(true);
	TArray<FSlateVertex> Verts;
	Verts.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(Transform, FVector2f(TopLeft), FVector2f(UV0), Color));
	Verts.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(Transform, FVector2f(BottomRight.X, TopLeft.Y), FVector2f(UV1.X, UV0.Y), Color));
	Verts.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(Transform, FVector2f(BottomRight), FVector2f(UV1), Color));
	Verts.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(Transform, FVector2f(TopLeft.X, BottomRight.Y), FVector2f(UV0.X, UV1.Y), Color));
	const TArray<SlateIndex> Indexes = { 0, 1, 2, 0, 2, 3 };
	FSlateDrawElement::MakeCustomVerts(Out, Layer, Handle, Verts, Indexes, nullptr, 0, 0);
}

void GrimMapDraw::DrawIcon(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geometry, EGrimMapIconShape Shape,
	const FVector2D& Center, float Size, const FLinearColor& Color, float AngleDeg)
{
	const FSlateBrush* Brush = GetShapeBrush(Shape);
	if (!Brush)
	{
		return;
	}
	const FPaintGeometry Paint = Geometry.ToPaintGeometry(FVector2f(Size, Size), FSlateLayoutTransform(FVector2f(Center - FVector2D(Size, Size) * 0.5f)));
	if (FMath::IsNearlyZero(AngleDeg))
	{
		FSlateDrawElement::MakeBox(Out, Layer, Paint, Brush, ESlateDrawEffect::None, Color);
	}
	else
	{
		FSlateDrawElement::MakeRotatedBox(Out, Layer, Paint, Brush, ESlateDrawEffect::None, FMath::DegreesToRadians(AngleDeg), TOptional<FVector2f>(), FSlateDrawElement::RelativeToElement, Color);
	}
}

FSlateFontInfo GrimMapDraw::MakeFont(int32 Size, bool bBold, float OutlineSize)
{
	FSlateFontInfo Font = FCoreStyle::GetDefaultFontStyle(bBold ? TEXT("Bold") : TEXT("Regular"), Size);
	Font.OutlineSettings.OutlineSize = FMath::RoundToInt32(OutlineSize);
	Font.OutlineSettings.OutlineColor = FLinearColor(0.f, 0.f, 0.f, 0.85f);
	return Font;
}

FVector2D GrimMapDraw::MeasureLabel(const FString& Text, int32 FontSize, bool bBold)
{
	if (!FSlateApplication::IsInitialized())
	{
		return FVector2D::ZeroVector;
	}
	return FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Text, MakeFont(FontSize, bBold, 0.f));
}

FVector2D GrimMapDraw::DrawLabel(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geometry, const FString& Text,
	const FVector2D& Center, int32 FontSize, const FLinearColor& Color, bool bBold, float OutlineSize)
{
	if (Text.IsEmpty() || !FSlateApplication::IsInitialized())
	{
		return FVector2D::ZeroVector;
	}
	const FSlateFontInfo Font = MakeFont(FontSize, bBold, OutlineSize);
	const FVector2D Size = FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Text, Font);
	const FPaintGeometry Paint = Geometry.ToPaintGeometry(FVector2f(Size), FSlateLayoutTransform(FVector2f(Center - Size * 0.5f)));
	FSlateDrawElement::MakeText(Out, Layer, Paint, Text, 0, Text.Len(), Font, ESlateDrawEffect::None, Color);
	return Size;
}
