#include "World/GrimMapTypes.h"

#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY(LogGrimMap);

namespace GrimMapTypesLocal
{
	bool ReadPoint(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field, FVector2D& Out)
	{
		const TSharedPtr<FJsonObject>* Point = nullptr;
		if (!Object->TryGetObjectField(Field, Point) || !Point || !Point->IsValid())
		{
			return false;
		}
		double X = 0.0, Y = 0.0;
		if (!(*Point)->TryGetNumberField(TEXT("X"), X) || !(*Point)->TryGetNumberField(TEXT("Y"), Y))
		{
			return false;
		}
		Out = FVector2D(X, Y);
		return true;
	}

	float ReadFloat(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field, float Default)
	{
		double Value = Default;
		Object->TryGetNumberField(Field, Value);
		return static_cast<float>(Value);
	}

	FText ReadText(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field)
	{
		FString Value;
		Object->TryGetStringField(Field, Value);
		return FText::FromString(Value);
	}

	/** 원 각(도, 0 = 위, 시계 방향)의 화면 단위 벡터 */
	FVector2D ScreenDir(float AngleDeg)
	{
		const float Rad = FMath::DegreesToRadians(AngleDeg);
		return FVector2D(FMath::Sin(Rad), -FMath::Cos(Rad));
	}
}

const FGrimMapMarkerDef* FGrimMapData::FindMarker(FName Id) const
{
	return Markers.FindByPredicate([Id](const FGrimMapMarkerDef& Marker) { return Marker.Id == Id; });
}

bool FGrimMapMath::ParseJson(const FString& Text, FGrimMapData& Out, FString& OutError)
{
	using namespace GrimMapTypesLocal;
	Out = FGrimMapData();
	TSharedPtr<FJsonObject> Root;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Text);
	if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
	{
		OutError = FString::Printf(TEXT("JSON 을 읽지 못함: %s"), *Reader->GetErrorMessage());
		return false;
	}
	Root->TryGetStringField(TEXT("Map"), Out.MapName);
	Root->TryGetStringField(TEXT("Image"), Out.Image);
	if (!ReadPoint(Root, TEXT("MapMin"), Out.MapMin) || !ReadPoint(Root, TEXT("MapMax"), Out.MapMax) || !ReadPoint(Root, TEXT("WorldOrigin"), Out.WorldOrigin))
	{
		OutError = TEXT("MapMin · MapMax · WorldOrigin 중 없는 것이 있다");
		return false;
	}
	if (Out.IsEmpty())
	{
		OutError = TEXT("MapMax 가 MapMin 보다 작다");
		return false;
	}

	const TArray<TSharedPtr<FJsonValue>>* Markers = nullptr;
	if (Root->TryGetArrayField(TEXT("Markers"), Markers))
	{
		for (const TSharedPtr<FJsonValue>& Value : *Markers)
		{
			const TSharedPtr<FJsonObject> Object = Value.IsValid() ? Value->AsObject() : nullptr;
			if (!Object.IsValid())
			{
				continue;
			}
			FGrimMapMarkerDef Marker;
			FString Id, Kind, Icon;
			Object->TryGetStringField(TEXT("Id"), Id);
			Object->TryGetStringField(TEXT("Kind"), Kind);
			Object->TryGetStringField(TEXT("Icon"), Icon);
			if (Id.IsEmpty())
			{
				OutError = TEXT("Id 가 없는 표식");
				return false;
			}
			Marker.Id = FName(*Id);
			if (Out.FindMarker(Marker.Id))
			{
				OutError = FString::Printf(TEXT("표식 %s 가 겹친다"), *Id);
				return false;
			}
			Marker.Kind = FName(*Kind);
			Marker.Icon = Icon == TEXT("Landmark") ? EGrimMapIconKind::Landmark : EGrimMapIconKind::Poi;
			Marker.Label = ReadText(Object, TEXT("Label"));
			Marker.Map = FVector2D(ReadFloat(Object, TEXT("X"), 0.f), ReadFloat(Object, TEXT("Y"), 0.f));
			Out.Markers.Add(MoveTemp(Marker));
		}
	}

	const TArray<TSharedPtr<FJsonValue>>* Interiors = nullptr;
	if (Root->TryGetArrayField(TEXT("Interiors"), Interiors))
	{
		for (const TSharedPtr<FJsonValue>& Value : *Interiors)
		{
			const TSharedPtr<FJsonObject> Object = Value.IsValid() ? Value->AsObject() : nullptr;
			if (!Object.IsValid())
			{
				continue;
			}
			FGrimMapInteriorDef Interior;
			FString Id;
			Object->TryGetStringField(TEXT("Id"), Id);
			Interior.Id = FName(*Id);
			Interior.Label = ReadText(Object, TEXT("Label"));
			ReadPoint(Object, TEXT("CenterWorld"), Interior.CenterWorld);
			Interior.GroundZ = ReadFloat(Object, TEXT("GroundZ"), 0.f);
			const TArray<TSharedPtr<FJsonValue>>* Floors = nullptr;
			if (Object->TryGetArrayField(TEXT("Floors"), Floors))
			{
				for (const TSharedPtr<FJsonValue>& FloorValue : *Floors)
				{
					const TSharedPtr<FJsonObject> FloorObject = FloorValue.IsValid() ? FloorValue->AsObject() : nullptr;
					if (!FloorObject.IsValid())
					{
						continue;
					}
					FGrimMapFloorDef Floor;
					FString FloorId;
					FloorObject->TryGetStringField(TEXT("Id"), FloorId);
					Floor.Id = FName(*FloorId);
					Floor.Label = ReadText(FloorObject, TEXT("Label"));
					Floor.Title = ReadText(FloorObject, TEXT("Title"));
					Floor.Z0 = ReadFloat(FloorObject, TEXT("Z0"), 0.f);
					Floor.Z1 = ReadFloat(FloorObject, TEXT("Z1"), 0.f);
					Floor.Radius = ReadFloat(FloorObject, TEXT("Radius"), 0.f);
					Floor.HalfExtent = ReadFloat(FloorObject, TEXT("HalfExtent"), 18.f);
					FloorObject->TryGetStringField(TEXT("Image"), Floor.Image);
					const TArray<TSharedPtr<FJsonValue>>* Rooms = nullptr;
					if (FloorObject->TryGetArrayField(TEXT("Rooms"), Rooms))
					{
						for (const TSharedPtr<FJsonValue>& RoomValue : *Rooms)
						{
							const TSharedPtr<FJsonObject> RoomObject = RoomValue.IsValid() ? RoomValue->AsObject() : nullptr;
							if (RoomObject.IsValid())
							{
								FGrimMapRoomLabel Room;
								Room.Label = ReadText(RoomObject, TEXT("Label"));
								Room.Local = FVector2D(ReadFloat(RoomObject, TEXT("X"), 0.f), ReadFloat(RoomObject, TEXT("Y"), 0.f));
								Floor.Rooms.Add(MoveTemp(Room));
							}
						}
					}
					if (Floor.Z1 <= Floor.Z0 || Floor.Radius <= 0.f)
					{
						OutError = FString::Printf(TEXT("%s/%s: 층 높이 · 반지름이 잘못됐다"), *Id, *FloorId);
						return false;
					}
					Interior.Floors.Add(MoveTemp(Floor));
				}
			}
			Interior.Floors.Sort([](const FGrimMapFloorDef& A, const FGrimMapFloorDef& B) { return A.Z0 < B.Z0; });
			Out.Interiors.Add(MoveTemp(Interior));
		}
	}
	return true;
}

FVector2D FGrimMapMath::WorldToMap(const FGrimMapData& Data, const FVector& World)
{
	return FVector2D(World.Y / 100.0 + Data.WorldOrigin.X, World.X / 100.0 + Data.WorldOrigin.Y);
}

FVector FGrimMapMath::MapToWorld(const FGrimMapData& Data, const FVector2D& Map)
{
	return FVector((Map.Y - Data.WorldOrigin.Y) * 100.0, (Map.X - Data.WorldOrigin.X) * 100.0, 0.0);
}

FVector2D FGrimMapMath::MapToUV(const FGrimMapData& Data, const FVector2D& Map)
{
	const FVector2D Size = Data.MapMax - Data.MapMin;
	return FVector2D((Map.X - Data.MapMin.X) / Size.X, 1.0 - (Map.Y - Data.MapMin.Y) / Size.Y);
}

FVector2D FGrimMapMath::MapDeltaToScreen(const FVector2D& DeltaMap, float HeadingYaw, bool bRotate, float PixelsPerMeter)
{
	// 나침반 각 θ(북에서 시계) 의 점을 화면 각 θ − H 로: x = dU cosH − dV sinH, y = −(dV cosH + dU sinH)
	const float Rad = bRotate ? FMath::DegreesToRadians(HeadingYaw) : 0.f;
	const float C = FMath::Cos(Rad);
	const float S = FMath::Sin(Rad);
	return FVector2D(DeltaMap.X * C - DeltaMap.Y * S, -(DeltaMap.Y * C + DeltaMap.X * S)) * PixelsPerMeter;
}

FVector2D FGrimMapMath::ScreenToMapDelta(const FVector2D& Screen, float HeadingYaw, bool bRotate, float PixelsPerMeter)
{
	const FVector2D P = Screen / FMath::Max(PixelsPerMeter, KINDA_SMALL_NUMBER);
	const float Rad = bRotate ? FMath::DegreesToRadians(HeadingYaw) : 0.f;
	const float C = FMath::Cos(Rad);
	const float S = FMath::Sin(Rad);
	// [x; y] = [C −S; −S −C][dU; dV] → 역행렬은 자기 자신
	return FVector2D(P.X * C - P.Y * S, -(P.Y * C + P.X * S));
}

float FGrimMapMath::YawToScreenAngle(float WorldYaw, float HeadingYaw, bool bRotate)
{
	return FRotator::NormalizeAxis(bRotate ? WorldYaw - HeadingYaw : WorldYaw);
}

FVector2D FGrimMapMath::ClampToCircle(const FVector2D& Screen, float Radius, float RimRadius, bool& bOutClamped)
{
	const float Length = Screen.Size();
	bOutClamped = Length > Radius;
	if (!bOutClamped || Length <= KINDA_SMALL_NUMBER)
	{
		return Screen;
	}
	return Screen / Length * RimRadius;
}

int32 FGrimMapMath::FloorDirection(double PawnZ, double TargetZ)
{
	const double Delta = TargetZ - PawnZ;
	return FMath::Abs(Delta) <= 350.0 ? 0 : (Delta > 0.0 ? 1 : -1);
}

int32 FGrimMapMath::FindFloorByHeight(const FGrimMapInteriorDef& Interior, float HeightAboveGround)
{
	if (Interior.Floors.Num() == 0 || HeightAboveGround >= Interior.Floors.Last().Z1)
	{
		return INDEX_NONE;
	}
	for (int32 Index = Interior.Floors.Num() - 1; Index >= 0; --Index)
	{
		// 바닥에 선 발이 몇 cm 낮게 재어져도 그 층(대홀에서 지하 1층으로 튀지 않게)
		if (HeightAboveGround + 0.3f >= Interior.Floors[Index].Z0)
		{
			return Index;
		}
	}
	return 0;
}

FGrimMapInteriorHit FGrimMapMath::FindInterior(const FGrimMapData& Data, const FVector& FeetWorld)
{
	FGrimMapInteriorHit Hit;
	for (int32 Index = 0; Index < Data.Interiors.Num(); ++Index)
	{
		const FGrimMapInteriorDef& Interior = Data.Interiors[Index];
		const float Height = (FeetWorld.Z - Interior.GroundZ) / 100.f;
		// 맨 아래층 바닥보다 1 m 넘게 낮으면(탑 아래 땅 · 굴) 밖 — 지하층이 있으면 그 바닥부터
		if (Interior.Floors.Num() == 0 || Height < Interior.Floors[0].Z0 - 1.f)
		{
			continue;
		}
		const int32 Floor = FindFloorByHeight(Interior, Height);
		if (Floor == INDEX_NONE)
		{
			continue;
		}
		const float Distance = FVector2D::Distance(FVector2D(FeetWorld.X, FeetWorld.Y), Interior.CenterWorld) / 100.f;
		if (Distance <= Interior.Floors[Floor].Radius)
		{
			Hit.Interior = Index;
			Hit.Floor = Floor;
			return Hit;
		}
	}
	return Hit;
}

void FGrimMapMath::FindNewlyRevealed(const FGrimMapData& Data, const FVector2D& Map, float Radius, const TArray<FName>& Known, TArray<FName>& OutNew)
{
	const float RadiusSq = Radius * Radius;
	for (const FGrimMapMarkerDef& Marker : Data.Markers)
	{
		if (FVector2D::DistSquared(Marker.Map, Map) <= RadiusSq && !Known.Contains(Marker.Id) && !OutNew.Contains(Marker.Id))
		{
			OutNew.Add(Marker.Id);
		}
	}
}

int32 FGrimMapMath::FindPinNear(const TArray<FVector2D>& Pins, const FVector2D& Map, float Radius)
{
	int32 Best = INDEX_NONE;
	float BestSq = Radius * Radius;
	for (int32 Index = 0; Index < Pins.Num(); ++Index)
	{
		const float DistSq = FVector2D::DistSquared(Pins[Index], Map);
		if (DistSq <= BestSq)
		{
			BestSq = DistSq;
			Best = Index;
		}
	}
	return Best;
}
