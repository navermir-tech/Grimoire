#include "UI/GrimMinimapWidget.h"

#include "UI/GrimMapDraw.h"
#include "World/GrimMapComponent.h"
#include "World/GrimMapSettings.h"
#include "World/GrimZoneSubsystem.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "World/Dungeon/GrimDungeonTypes.h"
#include "Creatures/GrimMountComponent.h"
#include "Environment/GrimTimeOfDaySubsystem.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "Rendering/DrawElements.h"

namespace GrimMinimapLocal
{
	const FGrimMapData& EmptyData()
	{
		static const FGrimMapData Data;
		return Data;
	}

	FVector FeetOf(const APawn* Pawn)
	{
		FVector Location = Pawn->GetActorLocation();
		if (const ACharacter* Character = Cast<ACharacter>(Pawn))
		{
			if (const UCapsuleComponent* Capsule = Character->GetCapsuleComponent())
			{
				Location.Z -= Capsule->GetScaledCapsuleHalfHeight();
			}
		}
		return Location;
	}
}

void UGrimMinimapWidget::NativeConstruct()
{
	Super::NativeConstruct();
	SetVisibility(ESlateVisibility::HitTestInvisible);
	// 바탕 그림을 미리 읽어 둔다(처음 그릴 때 멈칫하지 않게)
	if (const UWorld* World = GetWorld())
	{
		if (const UGrimMapSubsystem* MapSystem = World->GetSubsystem<UGrimMapSubsystem>())
		{
			GrimMapDraw::GetImageBrush(MapSystem->GetMapData().Image);
		}
	}
	Gather();
}

void UGrimMinimapWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	BlinkClock += InDeltaTime;
	GatherTimer -= InDeltaTime;
	if (GatherTimer <= 0.f)
	{
		GatherTimer = UGrimMapSettings::Get()->GatherIntervalSeconds;
		Gather();
	}
}

void UGrimMinimapWidget::Gather()
{
	using namespace GrimMinimapLocal;
	Icons.Reset();
	APlayerController* PC = GetOwningPlayer();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	UWorld* World = GetWorld();
	const UGrimMapSubsystem* MapSystem = World ? World->GetSubsystem<UGrimMapSubsystem>() : nullptr;
	if (!Pawn || !MapSystem)
	{
		Interior = FGrimMapInteriorHit();
		bInDungeon = false;
		return;
	}
	MapSystem->GatherIcons(PC, Icons);
	Interior = MapSystem->FindInteriorAt(FeetOf(Pawn));

	// 던전(땅 아래 따로 읽힌 레벨) 안이면 바깥 골짜기가 아니라 그 던전 — 띠는 던전 이름, 바깥 것은 그리지 않는다
	const UGrimDungeonSubsystem* Dungeons = World->GetSubsystem<UGrimDungeonSubsystem>();
	const FGrimDungeonRow* Dungeon = Dungeons ? Dungeons->FindDungeonAt(Pawn->GetActorLocation()) : nullptr;
	bInDungeon = Dungeon != nullptr;
	if (bInDungeon)
	{
		Interior = FGrimMapInteriorHit();
		const double Below = Pawn->GetActorLocation().Z;
		Icons.RemoveAll([Below](const FGrimMapIcon& Icon) { return FMath::Abs(Icon.World.Z - Below) > 50000.0; });
	}

	// 아래 띠: 던전이면 「옛 마법사 유적」, 실내면 「마법탑 · 3층」, 밖이면 큰 구역 · 소구역
	ZoneText = FText::GetEmpty();
	const FGrimMapData& Data = MapSystem->GetMapData();
	if (Dungeon)
	{
		ZoneText = Dungeon->DisplayName;
	}
	else if (Interior.IsValid())
	{
		const FGrimMapInteriorDef& Def = Data.Interiors[Interior.Interior];
		ZoneText = FText::Format(NSLOCTEXT("GrimMap", "InteriorBand", "{0} · {1}"), Def.Label, Def.Floors[Interior.Floor].Label);
	}
	else if (const UGrimZoneSubsystem* Zones = World->GetSubsystem<UGrimZoneSubsystem>())
	{
		const FGrimZoneHit Hit = Zones->FindZonesAt(Pawn->GetActorLocation());
		FGrimZoneDef Region, Sector;
		const bool bRegion = !Hit.Region.IsNone() && Zones->GetZone(Hit.Region, Region);
		const bool bSector = !Hit.Sector.IsNone() && Zones->GetZone(Hit.Sector, Sector);
		if (bRegion && bSector)
		{
			ZoneText = FText::Format(NSLOCTEXT("GrimMap", "ZoneBand", "{0} · {1}"), Region.Label, Sector.Label);
		}
		else if (bRegion)
		{
			ZoneText = Region.Label;
		}
	}
	TimeText = FText::GetEmpty();
	if (const UGrimTimeOfDaySubsystem* Time = World->GetSubsystem<UGrimTimeOfDaySubsystem>())
	{
		const float Hours = Time->GetHours();
		const int32 H = FMath::FloorToInt32(Hours) % 24;
		const int32 M = FMath::FloorToInt32(FMath::Frac(Hours) * 60.f);
		TimeText = FText::FromString(FString::Printf(TEXT("%02d:%02d %s"), H, M, Time->IsNight() ? TEXT("밤") : TEXT("낮")));
	}
}

int32 UGrimMinimapWidget::NativePaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	using namespace GrimMinimapLocal;
	int32 Layer = Super::NativePaint(Args, AllottedGeometry, MyCullingRect, OutDrawElements, LayerId, InWidgetStyle, bParentEnabled);
	const UGrimMapSettings* Settings = UGrimMapSettings::Get();
	const APlayerController* PC = GetOwningPlayer();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	const UWorld* World = GetWorld();
	if (!Settings->bShowMinimap || !Pawn || !World)
	{
		return Layer;
	}
	const UGrimMapSubsystem* MapSystem = World->GetSubsystem<UGrimMapSubsystem>();
	const FGrimMapData& Data = MapSystem ? MapSystem->GetMapData() : EmptyData();
	const bool bHasMap = !Data.IsEmpty();

	// ───── 자리 · 크기 ─────
	const FVector2D View = AllottedGeometry.GetLocalSize();
	const float Scale = GrimMapDraw::UIScale(AllottedGeometry);
	const float Diameter = Settings->DiameterFraction * View.Y;
	const float R = Diameter * 0.5f;
	const float Margin = Settings->MarginFraction * View.Y;
	const float BandH = Settings->bShowBottomBand ? 26.f * Scale : 0.f;
	const FVector2D C(View.X - Margin - R, View.Y - Margin - BandH - R);
	const float Alpha = Settings->Opacity;

	const bool bRotate = RotateOverride < 0 ? Settings->bRotateWithCamera : RotateOverride != 0;
	const float Heading = PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraRotation().Yaw : PC->GetControlRotation().Yaw;
	const bool bInterior = Interior.IsValid() && Data.Interiors.IsValidIndex(Interior.Interior) && Data.Interiors[Interior.Interior].Floors.IsValidIndex(Interior.Floor);
	float RadiusMeters = Settings->InteriorRadiusMeters;
	if (!bInterior)
	{
		const TArray<float>& Radii = Settings->ZoomRadiiMeters;
		int32 Zoom = ZoomOverride >= 0 ? ZoomOverride : Settings->DefaultZoomIndex;
		if (ZoomOverride < 0 && UGrimMountComponent::FindMountOf(Pawn))
		{
			Zoom = Radii.Num() - 1; // 탈것(R02)을 타면 멀리
		}
		RadiusMeters = Radii.IsValidIndex(Zoom) ? Radii[Zoom] : (Radii.Num() > 0 ? Radii.Last() : 120.f);
	}
	LastRadiusMeters = RadiusMeters;
	const float Ppm = R / FMath::Max(RadiusMeters, 1.f);
	const FVector PawnLocation = Pawn->GetActorLocation();
	const FGrimMapData& D = Data;
	const FVector2D Me = FGrimMapMath::WorldToMap(D, PawnLocation);
	auto ToScreen = [&](const FVector2D& Map) { return C + FGrimMapMath::MapDeltaToScreen(Map - Me, Heading, bRotate, Ppm); };

	// ───── 바탕 ─────
	if (const FSlateBrush* Disc = GrimMapDraw::GetDiscBrush())
	{
		const float S = R * 2.3f;
		FSlateDrawElement::MakeBox(OutDrawElements, ++Layer, AllottedGeometry.ToPaintGeometry(FVector2f(S, S), FSlateLayoutTransform(FVector2f(C - FVector2D(S, S) * 0.5f + FVector2D(0.f, 3.f * Scale)))),
			Disc, ESlateDrawEffect::None, FLinearColor(0.f, 0.f, 0.f, 0.45f * Alpha));
	}
	if (const FSlateBrush* Paper = GrimMapDraw::GetSolidDiscBrush())
	{
		FSlateDrawElement::MakeBox(OutDrawElements, ++Layer, AllottedGeometry.ToPaintGeometry(FVector2f(R * 2.f, R * 2.f), FSlateLayoutTransform(FVector2f(C - FVector2D(R, R)))),
			Paper, ESlateDrawEffect::None, Settings->PaperColor.CopyWithNewOpacity(Alpha));
	}
	const FSlateBrush* MapBrush = bHasMap && !bInDungeon ? GrimMapDraw::GetImageBrush(D.Image) : nullptr;
	if (MapBrush)
	{
		const float Dim = bInterior ? 1.f - Settings->InteriorOutsideDim : 1.f;
		GrimMapDraw::DrawTexturedCircle(OutDrawElements, ++Layer, AllottedGeometry, MapBrush, C, R,
			[&](const FVector2D& Offset) { return FGrimMapMath::MapToUV(D, Me + FGrimMapMath::ScreenToMapDelta(Offset, Heading, bRotate, Ppm)); },
			FLinearColor(Dim, Dim, Dim, Alpha));
	}
	if (bInterior)
	{
		const FGrimMapInteriorDef& Def = D.Interiors[Interior.Interior];
		const FGrimMapFloorDef& Floor = Def.Floors[Interior.Floor];
		if (const FSlateBrush* FloorBrush = GrimMapDraw::GetImageBrush(Floor.Image))
		{
			const FVector2D CenterMap = FGrimMapMath::WorldToMap(D, FVector(Def.CenterWorld, 0.0));
			const float HE = FMath::Max(Floor.HalfExtent, 1.f);
			GrimMapDraw::DrawTexturedCircle(OutDrawElements, ++Layer, AllottedGeometry, FloorBrush, C, R,
				[&](const FVector2D& Offset)
				{
					const FVector2D Local = Me + FGrimMapMath::ScreenToMapDelta(Offset, Heading, bRotate, Ppm) - CenterMap;
					return FVector2D(0.5 + Local.X / (2.0 * HE), 0.5 - Local.Y / (2.0 * HE));
				},
				FLinearColor(1.f, 1.f, 1.f, Alpha));
		}
	}

	// ───── 아이콘 ─────
	++Layer;
	int32 Drawn = 0;
	auto DrawAt = [&](EGrimMapIconKind Kind, const FVector2D& Map, float Yaw, const FLinearColor& ColorOverride, bool bBlink, int32 FloorDir = 0) -> bool
	{
		const FGrimMapIconStyle* Style = Settings->FindIconStyle(Kind);
		if (!Style || !Style->bMinimap)
		{
			return false;
		}
		const float Size = Style->Size * Scale;
		FVector2D Screen = ToScreen(Map) - C;
		bool bClamped = false;
		const float Inner = R - Size * 0.55f;
		Screen = FGrimMapMath::ClampToCircle(Screen, Inner, Inner, bClamped);
		if (bClamped && !Style->bClampToRim)
		{
			return false;
		}
		if (bBlink && FMath::Fmod(BlinkClock, Settings->DownedBlinkSeconds) > Settings->DownedBlinkSeconds * 0.5f)
		{
			return true;
		}
		const FLinearColor Color = (ColorOverride.A >= 0.f ? ColorOverride : Style->Color).CopyWithNewOpacity(Alpha);
		const float Angle = Style->Shape == EGrimMapIconShape::Arrow ? FGrimMapMath::YawToScreenAngle(Yaw, Heading, bRotate) : 0.f;
		const float DrawSize = bClamped ? Size * 0.85f : Size;
		GrimMapDraw::DrawIcon(OutDrawElements, Layer, AllottedGeometry, Style->Shape, C + Screen, DrawSize, Color, Angle);
		if (bClamped)
		{
			// 테두리에 붙은 것: 바깥을 가리키는 작은 세모
			const FVector2D Out = Screen.GetSafeNormal();
			const float OutAngle = FMath::RadiansToDegrees(FMath::Atan2(Out.X, -Out.Y));
			GrimMapDraw::DrawIcon(OutDrawElements, Layer, AllottedGeometry, EGrimMapIconShape::Triangle, C + Out * (R + 1.f * Scale), Size * 0.6f, Color, OutAngle);
		}
		if (FloorDir != 0)
		{
			// 다른 층에 있는 퀘스트 목표(Q388): 아이콘 위에 ▲ · 아래에 ▼
			const FVector2D Up(0.0, -FloorDir * (DrawSize * 0.5f + Size * 0.42f));
			GrimMapDraw::DrawIcon(OutDrawElements, Layer, AllottedGeometry, EGrimMapIconShape::Triangle, C + Screen + Up, Size * 0.8f, Color, FloorDir > 0 ? 0.f : 180.f);
		}
		++Drawn;
		return true;
	};

	if (!bInterior && !bInDungeon)
	{
		// 가 본 표식(Q168) — 소유 클라이언트에만 있는 기록
		if (const UGrimMapComponent* MyMap = UGrimMapComponent::FindForActor(PC))
		{
			for (const FGrimMapMarkerDef& Marker : D.Markers)
			{
				if (MyMap->IsRevealed(Marker.Id))
				{
					DrawAt(Marker.Icon, Marker.Map, 0.f, FLinearColor(0.f, 0.f, 0.f, -1.f), false);
				}
			}
		}
		// 핀(내 것 + 일행 것 — 일행 것은 그 사람 색)
		if (const AGameStateBase* GameState = World->GetGameState())
		{
			int32 ColorIndex = 0;
			for (const APlayerState* PlayerState : GameState->PlayerArray)
			{
				const int32 MyColor = ColorIndex++;
				const UGrimMapComponent* Map = UGrimMapComponent::FindForPlayerState(PlayerState);
				if (!Map)
				{
					continue;
				}
				FLinearColor Color(0.f, 0.f, 0.f, -1.f);
				if (PlayerState != PC->PlayerState && Settings->PartyColors.Num() > 0)
				{
					Color = Settings->PartyColors[MyColor % Settings->PartyColors.Num()];
				}
				for (const FVector2D& Pin : Map->GetPins())
				{
					DrawAt(EGrimMapIconKind::Pin, Pin, 0.f, Color, false);
				}
			}
		}
	}
	for (const FGrimMapIcon& Icon : Icons)
	{
		// 실내에서는 다른 층의 것을 그리지 않는다 — 퀘스트 목표만 위 · 아래 화살표를 붙여 그린다(Q388)
		const int32 FloorDir = bInterior ? FGrimMapMath::FloorDirection(PawnLocation.Z, Icon.World.Z) : 0;
		if (FloorDir != 0 && Icon.Kind != EGrimMapIconKind::Quest)
		{
			continue;
		}
		DrawAt(Icon.Kind, FGrimMapMath::WorldToMap(D, Icon.World), Icon.Yaw, Icon.Color, Icon.bBlink, FloorDir);
	}
	LastDrawnIcons = Drawn;

	// 나(가운데 화살표 — 캐릭터가 보는 쪽)
	if (const FGrimMapIconStyle* Self = Settings->FindIconStyle(EGrimMapIconKind::Self))
	{
		GrimMapDraw::DrawIcon(OutDrawElements, ++Layer, AllottedGeometry, Self->Shape, C, Self->Size * Scale, Self->Color,
			FGrimMapMath::YawToScreenAngle(Pawn->GetActorRotation().Yaw, Heading, bRotate));
	}

	// ───── 테두리 · 북쪽 ─────
	if (const FSlateBrush* Ring = GrimMapDraw::GetRingBrush())
	{
		const float S = R * 2.f * 1.07f;
		FSlateDrawElement::MakeBox(OutDrawElements, ++Layer, AllottedGeometry.ToPaintGeometry(FVector2f(S, S), FSlateLayoutTransform(FVector2f(C - FVector2D(S, S) * 0.5f))),
			Ring, ESlateDrawEffect::None, Settings->FrameColor.CopyWithNewOpacity(Alpha));
	}
	{
		const FVector2D North = FGrimMapMath::MapDeltaToScreen(FVector2D(0.0, 1.0), Heading, bRotate, 1.f).GetSafeNormal();
		const FVector2D At = C + North * R * 1.02f;
		GrimMapDraw::DrawIcon(OutDrawElements, ++Layer, AllottedGeometry, EGrimMapIconShape::Circle, At, 22.f * Scale, Settings->FrameColor.CopyWithNewOpacity(Alpha));
		GrimMapDraw::DrawLabel(OutDrawElements, ++Layer, AllottedGeometry, TEXT("N"), At, FMath::RoundToInt32(10.f * Scale), Settings->NorthColor, true, 0.f);
	}

	// ───── 글자: 실내 층 · 아래 띠 ─────
	if (bInterior)
	{
		const FString FloorText = D.Interiors[Interior.Interior].Floors[Interior.Floor].Label.ToString();
		const FVector2D Size = GrimMapDraw::MeasureLabel(FloorText, FMath::RoundToInt32(13.f * Scale), true);
		const FVector2D At(C.X, C.Y - R * 0.70f);
		FSlateDrawElement::MakeBox(OutDrawElements, ++Layer, AllottedGeometry.ToPaintGeometry(FVector2f(Size + FVector2D(14.f, 4.f) * Scale), FSlateLayoutTransform(FVector2f(At - (Size + FVector2D(14.f, 4.f) * Scale) * 0.5f))),
			GrimMapDraw::GetWhiteBrush(), ESlateDrawEffect::None, FLinearColor(0.12f, 0.09f, 0.06f, 0.75f * Alpha));
		GrimMapDraw::DrawLabel(OutDrawElements, ++Layer, AllottedGeometry, FloorText, At, FMath::RoundToInt32(13.f * Scale), FLinearColor(1.f, 0.92f, 0.72f), true, 0.f);
	}
	if (Settings->bShowBottomBand)
	{
		const FString Text = ZoneText.IsEmpty() ? TimeText.ToString() : FString::Printf(TEXT("%s   %s"), *ZoneText.ToString(), *TimeText.ToString());
		if (!Text.IsEmpty())
		{
			const int32 FontSize = FMath::RoundToInt32(11.f * Scale);
			const FVector2D Size = GrimMapDraw::MeasureLabel(Text, FontSize, false) + FVector2D(18.f, 6.f) * Scale;
			const FVector2D At(C.X, C.Y + R + 8.f * Scale + BandH * 0.5f);
			FSlateDrawElement::MakeBox(OutDrawElements, ++Layer, AllottedGeometry.ToPaintGeometry(FVector2f(Size), FSlateLayoutTransform(FVector2f(At - Size * 0.5f))),
				GrimMapDraw::GetWhiteBrush(), ESlateDrawEffect::None, FLinearColor(0.05f, 0.04f, 0.03f, 0.55f * Alpha));
			GrimMapDraw::DrawLabel(OutDrawElements, ++Layer, AllottedGeometry, Text, At, FontSize, FLinearColor(0.97f, 0.93f, 0.82f), false, 1.f);
		}
	}
	return Layer;
}
