#include "UI/GrimWorldMapWidget.h"

#include "UI/GrimMapDraw.h"
#include "UI/GrimUISubsystem.h"
#include "World/GrimMapComponent.h"
#include "World/GrimMapSettings.h"
#include "World/GrimZoneDiscoveryComponent.h"
#include "World/GrimZoneSubsystem.h"
#include "Components/CapsuleComponent.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "InputCoreTypes.h"
#include "Rendering/DrawElements.h"

namespace GrimWorldMapLocal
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

	struct FLegendRow
	{
		EGrimMapIconKind Kind;
		const TCHAR* Text;
	};
}

const FGrimMapData& UGrimWorldMapWidget::GetData() const
{
	const UWorld* World = GetWorld();
	const UGrimMapSubsystem* MapSystem = World ? World->GetSubsystem<UGrimMapSubsystem>() : nullptr;
	return MapSystem ? MapSystem->GetMapData() : GrimWorldMapLocal::EmptyData();
}

void UGrimWorldMapWidget::NativeConstruct()
{
	Super::NativeConstruct();
	SetVisibility(ESlateVisibility::Visible);
	SetIsFocusable(true);
}

void UGrimWorldMapWidget::ResetView()
{
	const UGrimMapSettings* Settings = UGrimMapSettings::Get();
	const FGrimMapData& Data = GetData();
	const APlayerController* PC = GetOwningPlayer();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	SpanMeters = Settings->WorldMapDefaultSpanMeters;
	CenterMap = Data.IsEmpty() ? FVector2D::ZeroVector : (Data.MapMin + Data.MapMax) * 0.5;
	ViewInterior = INDEX_NONE;
	ViewFloor = INDEX_NONE;
	if (Pawn)
	{
		CenterMap = FGrimMapMath::WorldToMap(Data, Pawn->GetActorLocation());
		const FGrimMapInteriorHit Hit = FGrimMapMath::FindInterior(Data, GrimWorldMapLocal::FeetOf(Pawn));
		if (Hit.IsValid())
		{
			ShowFloor(Hit.Interior, Hit.Floor);
		}
	}
	SavedWorldCenter = ViewInterior == INDEX_NONE ? CenterMap : (Pawn ? FGrimMapMath::WorldToMap(Data, Pawn->GetActorLocation()) : CenterMap);
	SavedWorldSpan = Settings->WorldMapDefaultSpanMeters;
	GatherTimer = 0.f;
}

void UGrimWorldMapWidget::ShowFloor(int32 InteriorIndex, int32 FloorIndex)
{
	const FGrimMapData& Data = GetData();
	if (!Data.Interiors.IsValidIndex(InteriorIndex) || !Data.Interiors[InteriorIndex].Floors.IsValidIndex(FloorIndex))
	{
		if (ViewInterior != INDEX_NONE)
		{
			ViewInterior = INDEX_NONE;
			ViewFloor = INDEX_NONE;
			CenterMap = SavedWorldCenter;
			SpanMeters = SavedWorldSpan;
		}
		return;
	}
	if (ViewInterior == INDEX_NONE)
	{
		SavedWorldCenter = CenterMap;
		SavedWorldSpan = SpanMeters;
	}
	const FGrimMapFloorDef& Floor = Data.Interiors[InteriorIndex].Floors[FloorIndex];
	if (ViewInterior != InteriorIndex)
	{
		CenterMap = FVector2D::ZeroVector;
		SpanMeters = Floor.HalfExtent * 2.3f;
	}
	ViewInterior = InteriorIndex;
	ViewFloor = FloorIndex;
}

void UGrimWorldMapWidget::SetSpan(float InSpan)
{
	const UGrimMapSettings* Settings = UGrimMapSettings::Get();
	SpanMeters = ViewInterior != INDEX_NONE ? FMath::Clamp(InSpan, 10.f, 120.f) : FMath::Clamp(InSpan, Settings->WorldMapMinSpanMeters, Settings->WorldMapMaxSpanMeters);
}

float UGrimWorldMapWidget::PixelsPerMeter(const FVector2D& ViewSize) const
{
	return ViewSize.Y / FMath::Max(SpanMeters, 1.f);
}

FVector2D UGrimWorldMapWidget::ScreenToMap(const FVector2D& Screen, const FVector2D& ViewSize) const
{
	const float Ppm = PixelsPerMeter(ViewSize);
	return CenterMap + FVector2D((Screen.X - ViewSize.X * 0.5) / Ppm, -(Screen.Y - ViewSize.Y * 0.5) / Ppm);
}

FVector2D UGrimWorldMapWidget::MapToScreen(const FVector2D& Map, const FVector2D& ViewSize) const
{
	const float Ppm = PixelsPerMeter(ViewSize);
	return ViewSize * 0.5 + FVector2D((Map.X - CenterMap.X) * Ppm, -(Map.Y - CenterMap.Y) * Ppm);
}

void UGrimWorldMapWidget::ZoomAt(const FVector2D& Screen, const FVector2D& ViewSize, float Factor)
{
	const FVector2D Before = ScreenToMap(Screen, ViewSize);
	SetSpan(SpanMeters * Factor);
	const FVector2D After = ScreenToMap(Screen, ViewSize);
	CenterMap += Before - After; // 커서 아래 자리를 그대로
}

void UGrimWorldMapWidget::StepFloor(int32 Delta)
{
	const FGrimMapData& Data = GetData();
	if (ViewInterior == INDEX_NONE || !Data.Interiors.IsValidIndex(ViewInterior))
	{
		return;
	}
	ShowFloor(ViewInterior, FMath::Clamp(ViewFloor + Delta, 0, Data.Interiors[ViewInterior].Floors.Num() - 1));
}

void UGrimWorldMapWidget::ToggleInterior()
{
	const FGrimMapData& Data = GetData();
	if (ViewInterior != INDEX_NONE)
	{
		ShowFloor(INDEX_NONE, INDEX_NONE);
		return;
	}
	if (Data.Interiors.Num() == 0)
	{
		return;
	}
	// 지금 있는 실내 → 그 층, 아니면 첫 실내의 1층
	if (MyInterior.IsValid())
	{
		ShowFloor(MyInterior.Interior, MyInterior.Floor);
	}
	else
	{
		ShowFloor(0, 0);
	}
}

void UGrimWorldMapWidget::Close()
{
	if (const APlayerController* PC = GetOwningPlayer())
	{
		if (UGrimUISubsystem* UI = PC->GetLocalPlayer() ? PC->GetLocalPlayer()->GetSubsystem<UGrimUISubsystem>() : nullptr)
		{
			UI->SetWorldMapOpen(false);
		}
	}
}

void UGrimWorldMapWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	BlinkClock += InDeltaTime;
	GatherTimer -= InDeltaTime;
	if (GatherTimer > 0.f)
	{
		return;
	}
	GatherTimer = UGrimMapSettings::Get()->GatherIntervalSeconds;
	Icons.Reset();
	const APlayerController* PC = GetOwningPlayer();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	const UWorld* World = GetWorld();
	if (const UGrimMapSubsystem* MapSystem = World ? World->GetSubsystem<UGrimMapSubsystem>() : nullptr)
	{
		MapSystem->GatherIcons(PC, Icons);
		MyInterior = Pawn ? MapSystem->FindInteriorAt(GrimWorldMapLocal::FeetOf(Pawn)) : FGrimMapInteriorHit();
	}
}

// ───────────────────────── 입력 ─────────────────────────

FReply UGrimWorldMapWidget::NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	if (InMouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		bMouseDown = true;
		bDragged = false;
		PressScreen = InGeometry.AbsoluteToLocal(InMouseEvent.GetScreenSpacePosition());
		PressCenter = CenterMap;
		return FReply::Handled().CaptureMouse(TakeWidget());
	}
	if (InMouseEvent.GetEffectingButton() == EKeys::RightMouseButton)
	{
		// 오른쪽 클릭: 내 자리로
		const FGrimMapData& Data = GetData();
		const APlayerController* PC = GetOwningPlayer();
		if (const APawn* Pawn = PC ? PC->GetPawn() : nullptr)
		{
			if (ViewInterior == INDEX_NONE)
			{
				CenterMap = FGrimMapMath::WorldToMap(Data, Pawn->GetActorLocation());
			}
			else
			{
				CenterMap = FVector2D::ZeroVector;
			}
		}
		return FReply::Handled();
	}
	return FReply::Unhandled();
}

FReply UGrimWorldMapWidget::NativeOnMouseMove(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	if (bMouseDown)
	{
		const FVector2D Now = InGeometry.AbsoluteToLocal(InMouseEvent.GetScreenSpacePosition());
		const FVector2D Delta = Now - PressScreen;
		if (Delta.Size() > 4.f)
		{
			bDragged = true;
		}
		if (bDragged)
		{
			const float Ppm = PixelsPerMeter(InGeometry.GetLocalSize());
			CenterMap = PressCenter + FVector2D(-Delta.X / Ppm, Delta.Y / Ppm);
		}
		return FReply::Handled();
	}
	return FReply::Unhandled();
}

FReply UGrimWorldMapWidget::NativeOnMouseButtonUp(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	if (InMouseEvent.GetEffectingButton() != EKeys::LeftMouseButton || !bMouseDown)
	{
		return FReply::Unhandled();
	}
	bMouseDown = false;
	FReply Reply = FReply::Handled().ReleaseMouseCapture();
	if (bDragged)
	{
		return Reply;
	}
	const FVector2D Local = InGeometry.AbsoluteToLocal(InMouseEvent.GetScreenSpacePosition());
	for (const TPair<FSlateRect, int32>& Button : FloorButtons)
	{
		if (Button.Key.ContainsPoint(FVector2f(Local)))
		{
			if (Button.Value == INDEX_NONE)
			{
				ToggleInterior();
			}
			else
			{
				ShowFloor(ViewInterior == INDEX_NONE ? 0 : ViewInterior, Button.Value);
			}
			return Reply;
		}
	}
	// 바깥 지도에서 클릭 = 핀 찍기 · 지우기(가까운 핀 18 px 안이면 지운다)
	if (ViewInterior == INDEX_NONE)
	{
		const FVector2D Size = InGeometry.GetLocalSize();
		if (UGrimMapComponent* Map = UGrimMapComponent::FindForActor(GetOwningPlayer()))
		{
			Map->RequestTogglePin(ScreenToMap(Local, Size), 18.f / PixelsPerMeter(Size));
		}
	}
	return Reply;
}

FReply UGrimWorldMapWidget::NativeOnMouseWheel(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	ZoomAt(InGeometry.AbsoluteToLocal(InMouseEvent.GetScreenSpacePosition()), InGeometry.GetLocalSize(), InMouseEvent.GetWheelDelta() > 0.f ? 0.8f : 1.25f);
	return FReply::Handled();
}

FReply UGrimWorldMapWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	const FKey Key = InKeyEvent.GetKey();
	if (Key == EKeys::Escape || Key == EKeys::Gamepad_FaceButton_Right)
	{
		Close();
		return FReply::Handled();
	}
	if (Key == EKeys::Tab || Key == EKeys::Gamepad_FaceButton_Top)
	{
		ToggleInterior();
		return FReply::Handled();
	}
	if (Key == EKeys::PageUp || Key == EKeys::Gamepad_RightShoulder)
	{
		StepFloor(1);
		return FReply::Handled();
	}
	if (Key == EKeys::PageDown || Key == EKeys::Gamepad_LeftShoulder)
	{
		StepFloor(-1);
		return FReply::Handled();
	}
	if (Key == EKeys::Gamepad_RightTrigger || Key == EKeys::Add || Key == EKeys::Equals)
	{
		ZoomAt(InGeometry.GetLocalSize() * 0.5, InGeometry.GetLocalSize(), 0.8f);
		return FReply::Handled();
	}
	if (Key == EKeys::Gamepad_LeftTrigger || Key == EKeys::Subtract || Key == EKeys::Hyphen)
	{
		ZoomAt(InGeometry.GetLocalSize() * 0.5, InGeometry.GetLocalSize(), 1.25f);
		return FReply::Handled();
	}
	return FReply::Unhandled(); // M 은 게임 입력(IA_ToggleMap)으로 넘어가 닫는다
}

// ───────────────────────── 그리기 ─────────────────────────

int32 UGrimWorldMapWidget::NativePaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	using namespace GrimWorldMapLocal;
	int32 Layer = Super::NativePaint(Args, AllottedGeometry, MyCullingRect, OutDrawElements, LayerId, InWidgetStyle, bParentEnabled);
	const UGrimMapSettings* Settings = UGrimMapSettings::Get();
	const FVector2D View = AllottedGeometry.GetLocalSize();
	LastViewSize = View;
	FloorButtons.Reset();
	const float Scale = GrimMapDraw::UIScale(AllottedGeometry);
	const FGrimMapData& Data = GetData();
	const APlayerController* PC = GetOwningPlayer();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	const UWorld* World = GetWorld();
	const float Ppm = PixelsPerMeter(View);
	const FSlateBrush* White = GrimMapDraw::GetWhiteBrush();
	const bool bInteriorView = ViewInterior != INDEX_NONE && Data.Interiors.IsValidIndex(ViewInterior) && Data.Interiors[ViewInterior].Floors.IsValidIndex(ViewFloor);
	const FGrimMapInteriorDef* InteriorDef = bInteriorView ? &Data.Interiors[ViewInterior] : nullptr;
	const FVector2D InteriorCenterMap = InteriorDef ? FGrimMapMath::WorldToMap(Data, FVector(InteriorDef->CenterWorld, 0.0)) : FVector2D::ZeroVector;
	// 층 지도에서는 화면 좌표의 기준이 실내 가운데 — 바깥 지도 좌표를 실내 가운데 기준으로 옮긴다
	auto WorldMapToScreen = [&](const FVector2D& Map) { return MapToScreen(bInteriorView ? Map - InteriorCenterMap : Map, View); };

	auto Box = [&](const FVector2D& TopLeft, const FVector2D& Size, const FLinearColor& Color)
	{
		FSlateDrawElement::MakeBox(OutDrawElements, ++Layer, AllottedGeometry.ToPaintGeometry(FVector2f(Size), FSlateLayoutTransform(FVector2f(TopLeft))), White, ESlateDrawEffect::None, Color);
	};

	// ───── 바탕 · 지도 그림 ─────
	Box(FVector2D::ZeroVector, View, FLinearColor(0.09f, 0.07f, 0.05f, 1.f));
	if (!Data.IsEmpty())
	{
		if (const FSlateBrush* MapBrush = GrimMapDraw::GetImageBrush(Data.Image))
		{
			const float Dim = bInteriorView ? 0.35f : 1.f;
			GrimMapDraw::DrawTexturedRect(OutDrawElements, ++Layer, AllottedGeometry, MapBrush,
				WorldMapToScreen(FVector2D(Data.MapMin.X, Data.MapMax.Y)), WorldMapToScreen(FVector2D(Data.MapMax.X, Data.MapMin.Y)),
				FVector2D(0.0, 0.0), FVector2D(1.0, 1.0), FLinearColor(Dim, Dim, Dim, 1.f));
		}
	}
	if (bInteriorView)
	{
		const FGrimMapFloorDef& Floor = InteriorDef->Floors[ViewFloor];
		if (const FSlateBrush* FloorBrush = GrimMapDraw::GetImageBrush(Floor.Image))
		{
			GrimMapDraw::DrawTexturedRect(OutDrawElements, ++Layer, AllottedGeometry, FloorBrush,
				MapToScreen(FVector2D(-Floor.HalfExtent, Floor.HalfExtent), View), MapToScreen(FVector2D(Floor.HalfExtent, -Floor.HalfExtent), View),
				FVector2D(0.0, 0.0), FVector2D(1.0, 1.0), FLinearColor::White);
		}
		for (const FGrimMapRoomLabel& Room : Floor.Rooms)
		{
			GrimMapDraw::DrawLabel(OutDrawElements, ++Layer, AllottedGeometry, Room.Label.ToString(), MapToScreen(Room.Local, View),
				FMath::RoundToInt32(FMath::Clamp(Ppm * 0.8f, 14.f * Scale, 18.f * Scale)), FLinearColor(0.035f, 0.02f, 0.01f), true, 0.f);
		}
	}

	// ───── 구역 이름 · 경계(가 본 구역만 — Q168) ─────
	const UGrimZoneDiscoveryComponent* Zones = UGrimZoneDiscoveryComponent::FindForActor(PC);
	const UGrimZoneSubsystem* ZoneSystem = World ? World->GetSubsystem<UGrimZoneSubsystem>() : nullptr;
	if (!bInteriorView && Zones && ZoneSystem)
	{
		for (const FName& ZoneName : Zones->GetDiscovered())
		{
			FGrimZoneDef Zone;
			if (!ZoneSystem->GetZone(ZoneName, Zone))
			{
				continue;
			}
			const bool bRegion = Zone.Tier == EGrimZoneTier::Region;
			if (bRegion && Zone.Polygon.Num() > 2)
			{
				TArray<FVector2f> Points;
				for (const FVector2D& P : Zone.Polygon)
				{
					Points.Add(FVector2f(WorldMapToScreen(P)));
				}
				const FVector2f First = Points[0]; // Add(Points[0]) 은 늘어나며 자기 원소를 가리켜 멈춘다
				Points.Add(First);
				FSlateDrawElement::MakeLines(OutDrawElements, ++Layer, AllottedGeometry.ToPaintGeometry(), Points, ESlateDrawEffect::None, FLinearColor(0.35f, 0.22f, 0.12f, 0.55f), true, 1.5f * Scale);
			}
			if (bRegion || SpanMeters <= Settings->SectorLabelSpanMeters)
			{
				GrimMapDraw::DrawLabel(OutDrawElements, ++Layer, AllottedGeometry, Zone.Label.ToString(), WorldMapToScreen(Zone.Center),
					FMath::RoundToInt32((bRegion ? 19.f : 13.f) * Scale), bRegion ? FLinearColor(0.28f, 0.16f, 0.08f) : FLinearColor(0.30f, 0.22f, 0.14f), bRegion, 0.f);
			}
		}
	}

	// ───── 아이콘 ─────
	auto DrawAt = [&](EGrimMapIconKind Kind, const FVector2D& Screen, float Yaw, const FLinearColor& ColorOverride, bool bBlink, const FString& Label)
	{
		const FGrimMapIconStyle* Style = Settings->FindIconStyle(Kind);
		if (!Style || !Style->bWorldMap)
		{
			return;
		}
		if (Screen.X < -40.f || Screen.Y < -40.f || Screen.X > View.X + 40.f || Screen.Y > View.Y + 40.f)
		{
			return;
		}
		if (bBlink && FMath::Fmod(BlinkClock, Settings->DownedBlinkSeconds) > Settings->DownedBlinkSeconds * 0.5f)
		{
			return;
		}
		const float Size = Style->Size * Scale * 1.25f;
		const FLinearColor Color = ColorOverride.A >= 0.f ? ColorOverride : Style->Color;
		GrimMapDraw::DrawIcon(OutDrawElements, Layer, AllottedGeometry, Style->Shape, Screen, Size, Color, Style->Shape == EGrimMapIconShape::Arrow ? Yaw : 0.f);
		if (!Label.IsEmpty())
		{
			GrimMapDraw::DrawLabel(OutDrawElements, Layer + 1, AllottedGeometry, Label, Screen + FVector2D(0.f, Size * 0.5f + 9.f * Scale),
				FMath::RoundToInt32(11.f * Scale), FLinearColor(0.97f, 0.93f, 0.82f), false, 1.f);
		}
	};
	++Layer;
	int32 RevealedCount = 0;
	if (const UGrimMapComponent* MyMap = UGrimMapComponent::FindForActor(PC))
	{
		for (const FGrimMapMarkerDef& Marker : Data.Markers)
		{
			if (!MyMap->IsRevealed(Marker.Id))
			{
				continue;
			}
			++RevealedCount;
			if (!bInteriorView)
			{
				const bool bLabel = Marker.Icon == EGrimMapIconKind::Landmark || SpanMeters <= Settings->PoiLabelSpanMeters;
				DrawAt(Marker.Icon, WorldMapToScreen(Marker.Map), 0.f, FLinearColor(0.f, 0.f, 0.f, -1.f), false, bLabel ? Marker.Label.ToString() : FString());
			}
		}
	}
	if (!bInteriorView && World)
	{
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
				if (PC && PlayerState != PC->PlayerState && Settings->PartyColors.Num() > 0)
				{
					Color = Settings->PartyColors[MyColor % Settings->PartyColors.Num()];
				}
				for (const FVector2D& Pin : Map->GetPins())
				{
					DrawAt(EGrimMapIconKind::Pin, WorldMapToScreen(Pin), 0.f, Color, false, FString());
				}
			}
		}
	}
	Layer += 2;
	const float FloorZ0 = bInteriorView ? InteriorDef->GroundZ + InteriorDef->Floors[ViewFloor].Z0 * 100.f : 0.f;
	const float FloorZ1 = bInteriorView ? InteriorDef->GroundZ + InteriorDef->Floors[ViewFloor].Z1 * 100.f : 0.f;
	for (const FGrimMapIcon& Icon : Icons)
	{
		// 층 지도에서는 그 층 높이에 있는 것만
		if (bInteriorView && (Icon.World.Z < FloorZ0 - 50.f || Icon.World.Z > FloorZ1 + 20.f))
		{
			continue;
		}
		const bool bLabel = Icon.Kind == EGrimMapIconKind::Party || Icon.Kind == EGrimMapIconKind::Npc; // 퀘스트 목표는 보통 NPC 자리라 이름이 겹친다
		DrawAt(Icon.Kind, WorldMapToScreen(FGrimMapMath::WorldToMap(Data, Icon.World)), Icon.Yaw, Icon.Color, Icon.bBlink, bLabel ? Icon.Label.ToString() : FString());
	}
	Layer += 2;
	if (Pawn)
	{
		const bool bOnThisFloor = !bInteriorView || (MyInterior.Interior == ViewInterior && MyInterior.Floor == ViewFloor);
		if (bOnThisFloor)
		{
			if (const FGrimMapIconStyle* Self = Settings->FindIconStyle(EGrimMapIconKind::Self))
			{
				GrimMapDraw::DrawIcon(OutDrawElements, ++Layer, AllottedGeometry, Self->Shape, WorldMapToScreen(FGrimMapMath::WorldToMap(Data, Pawn->GetActorLocation())),
					Self->Size * Scale * 1.4f, Self->Color, Pawn->GetActorRotation().Yaw);
			}
		}
	}

	// ───── 제목 ─────
	++Layer;
	{
		FString Title = TEXT("지도");
		if (bInteriorView)
		{
			Title = FString::Printf(TEXT("%s — %s"), *InteriorDef->Label.ToString(), *InteriorDef->Floors[ViewFloor].Title.ToString());
		}
		Box(FVector2D(0.f, 0.f), FVector2D(View.X, 56.f * Scale), FLinearColor(0.05f, 0.04f, 0.03f, 0.7f));
		GrimMapDraw::DrawLabel(OutDrawElements, ++Layer, AllottedGeometry, Title, FVector2D(View.X * 0.5f, 28.f * Scale), FMath::RoundToInt32(20.f * Scale), FLinearColor(1.f, 0.9f, 0.7f), true, 0.f);
		if (Data.Markers.Num() > 0)
		{
			const FString Count = FString::Printf(TEXT("가 본 곳 %d / %d"), RevealedCount, Data.Markers.Num());
			GrimMapDraw::DrawLabel(OutDrawElements, ++Layer, AllottedGeometry, Count, FVector2D(View.X - 110.f * Scale, 28.f * Scale), FMath::RoundToInt32(13.f * Scale), FLinearColor(0.9f, 0.85f, 0.72f), false, 0.f);
		}
	}

	// ───── 층 단추(실내가 있으면 — 바깥 지도 · 층) ─────
	if (Data.Interiors.Num() > 0)
	{
		const FGrimMapInteriorDef& Def = bInteriorView ? *InteriorDef : Data.Interiors[0];
		const float W = 200.f * Scale;
		const float H = 30.f * Scale;
		float Y = View.Y * 0.18f;
		auto Button = [&](const FString& Text, int32 Value, bool bActive, bool bHere)
		{
			const FVector2D TopLeft(24.f * Scale, Y);
			Box(TopLeft, FVector2D(W, H - 3.f * Scale), bActive ? FLinearColor(0.55f, 0.38f, 0.16f, 0.92f) : FLinearColor(0.10f, 0.08f, 0.06f, 0.80f));
			const FString Shown = bHere ? FString::Printf(TEXT("%s  ● 여기"), *Text) : Text;
			GrimMapDraw::DrawLabel(OutDrawElements, ++Layer, AllottedGeometry, Shown, TopLeft + FVector2D(W * 0.5f, (H - 3.f * Scale) * 0.5f), FMath::RoundToInt32(12.f * Scale),
				bActive ? FLinearColor(1.f, 0.95f, 0.82f) : FLinearColor(0.85f, 0.80f, 0.70f), bActive, 0.f);
			FloorButtons.Add(TPair<FSlateRect, int32>(FSlateRect(TopLeft.X, TopLeft.Y, TopLeft.X + W, TopLeft.Y + H), Value));
			Y += H;
		};
		Button(bInteriorView ? TEXT("바깥 지도 (Tab)") : FString::Printf(TEXT("%s 층 지도 (Tab)"), *Def.Label.ToString()), INDEX_NONE, !bInteriorView, false);
		if (bInteriorView)
		{
			Y += 8.f * Scale;
			for (int32 Index = Def.Floors.Num() - 1; Index >= 0; --Index)
			{
				const bool bHere = MyInterior.Interior == ViewInterior && MyInterior.Floor == Index;
				Button(Def.Floors[Index].Title.ToString(), Index, Index == ViewFloor, bHere);
			}
		}
	}

	// ───── 범례 · 조작 ─────
	{
		static const FLegendRow Rows[] = {
			{ EGrimMapIconKind::Self, TEXT("나") }, { EGrimMapIconKind::Party, TEXT("일행") }, { EGrimMapIconKind::Npc, TEXT("NPC") },
			{ EGrimMapIconKind::Enemy, TEXT("적(사냥꾼)") }, { EGrimMapIconKind::CreatureHostile, TEXT("선공 마법 생물") }, { EGrimMapIconKind::CreatureCalm, TEXT("마법 생물") },
			{ EGrimMapIconKind::Quest, TEXT("퀘스트 목표") }, { EGrimMapIconKind::Landmark, TEXT("큰 지물") }, { EGrimMapIconKind::Poi, TEXT("흥미지점") }, { EGrimMapIconKind::Pin, TEXT("핀") },
		};
		const float RowH = 22.f * Scale;
		int32 Count = 0;
		for (const FLegendRow& Row : Rows)
		{
			const bool bCreature = Row.Kind == EGrimMapIconKind::CreatureHostile || Row.Kind == EGrimMapIconKind::CreatureCalm;
			Count += Settings->FindIconStyle(Row.Kind) && (!bCreature || Settings->bShowWildCreatures) ? 1 : 0;
		}
		const FVector2D PanelSize(190.f * Scale, RowH * Count + 16.f * Scale);
		const FVector2D PanelTL(24.f * Scale, View.Y - PanelSize.Y - 24.f * Scale);
		Box(PanelTL, PanelSize, FLinearColor(0.05f, 0.04f, 0.03f, 0.72f));
		float Y = PanelTL.Y + 8.f * Scale + RowH * 0.5f;
		for (const FLegendRow& Row : Rows)
		{
			const FGrimMapIconStyle* Style = Settings->FindIconStyle(Row.Kind);
			const bool bCreature = Row.Kind == EGrimMapIconKind::CreatureHostile || Row.Kind == EGrimMapIconKind::CreatureCalm;
			if (!Style || (bCreature && !Settings->bShowWildCreatures))
			{
				continue;
			}
			GrimMapDraw::DrawIcon(OutDrawElements, ++Layer, AllottedGeometry, Style->Shape, FVector2D(PanelTL.X + 20.f * Scale, Y), FMath::Min(Style->Size * Scale * 1.25f, 18.f * Scale), Style->Color);
			const FVector2D TextSize = GrimMapDraw::MeasureLabel(Row.Text, FMath::RoundToInt32(12.f * Scale));
			GrimMapDraw::DrawLabel(OutDrawElements, ++Layer, AllottedGeometry, Row.Text, FVector2D(PanelTL.X + 40.f * Scale + TextSize.X * 0.5f, Y), FMath::RoundToInt32(12.f * Scale), FLinearColor(0.92f, 0.88f, 0.78f), false, 0.f);
			Y += RowH;
		}
		const FString Hints = bInteriorView
			? TEXT("휠  확대 · 끌기  옮기기 · PageUp/PageDown  층 · Tab  바깥 지도 · M/Esc  닫기")
			: TEXT("휠  확대 · 끌기  옮기기 · 클릭  핀 찍기/지우기 · 오른쪽 클릭  내 자리 · Tab  층 지도 · M/Esc  닫기");
		const FVector2D HintSize = GrimMapDraw::MeasureLabel(Hints, FMath::RoundToInt32(12.f * Scale)) + FVector2D(24.f, 10.f) * Scale;
		Box(FVector2D(View.X * 0.5f - HintSize.X * 0.5f, View.Y - HintSize.Y - 18.f * Scale), HintSize, FLinearColor(0.05f, 0.04f, 0.03f, 0.72f));
		GrimMapDraw::DrawLabel(OutDrawElements, ++Layer, AllottedGeometry, Hints, FVector2D(View.X * 0.5f, View.Y - HintSize.Y * 0.5f - 18.f * Scale), FMath::RoundToInt32(12.f * Scale), FLinearColor(0.92f, 0.88f, 0.78f), false, 0.f);
	}
	return Layer;
}
