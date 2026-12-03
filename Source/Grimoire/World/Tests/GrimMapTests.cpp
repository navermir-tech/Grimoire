// 지도 · 미니맵(Q167 ~ Q169) 테스트 — docs/systems/map-minimap.md, docs/qa/map.md
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"
#include "UI/GrimMapDraw.h"
#include "World/GrimMapComponent.h"
#include "World/GrimMapSettings.h"
#include "World/GrimMapTypes.h"
#include "World/GrimZoneSettings.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace GrimMapTestLocal
{
	constexpr EAutomationTestFlags Flags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;

	/** 시험 자료: 1000 × 2000 m 땅, 원점 (500, 100), 표식 셋, 실내(가운데 월드 (0, 0), 바닥 4500 cm) 3층 */
	const TCHAR* SmallJson = TEXT(R"({
		"Map": "L_Test", "Image": "Test.jpg",
		"MapMin": { "X": 0, "Y": 0 }, "MapMax": { "X": 1000, "Y": 2000 }, "WorldOrigin": { "X": 500, "Y": 100 },
		"Markers": [
			{ "Id": "Lm_Tower", "Kind": "Tower", "Icon": "Landmark", "Label": "탑", "X": 500, "Y": 100 },
			{ "Id": "Poi_Near", "Kind": "Spring", "Icon": "Poi", "Label": "샘", "X": 560, "Y": 100 },
			{ "Id": "Poi_Far", "Kind": "Shrine", "Icon": "Poi", "Label": "사당", "X": 500, "Y": 300 }
		],
		"Interiors": [ { "Id": "Tower", "Label": "탑", "CenterWorld": { "X": 0, "Y": 0 }, "GroundZ": 4500, "Floors": [
			{ "Id": "F2", "Label": "2층", "Title": "2층", "Z0": 7, "Z1": 11.5, "Radius": 16.5, "Image": "F2.png", "HalfExtent": 18 },
			{ "Id": "F1", "Label": "1층", "Title": "1층", "Z0": 0, "Z1": 7, "Radius": 16.5, "Image": "F1.png", "HalfExtent": 18,
			  "Rooms": [ { "Label": "주방", "X": 5, "Y": 10 } ] },
			{ "Id": "UP", "Label": "옥상", "Title": "옥상", "Z0": 11.5, "Z1": 16, "Radius": 14.6, "Image": "UP.png", "HalfExtent": 18 }
		] } ]
	})");

	bool LoadSmall(FAutomationTestBase& Test, FGrimMapData& Out)
	{
		FString Error;
		const bool bOk = FGrimMapMath::ParseJson(SmallJson, Out, Error);
		Test.TestTrue(FString::Printf(TEXT("시험 자료를 읽는다(%s)"), *Error), bOk);
		return bOk;
	}

	bool Near(const FVector2D& A, const FVector2D& B, double Tolerance = 0.01)
	{
		return A.Equals(B, Tolerance);
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimMapParseTest, "Grimoire.World.Map.Parse", GrimMapTestLocal::Flags)
bool FGrimMapParseTest::RunTest(const FString& Parameters)
{
	FGrimMapData Data;
	if (!GrimMapTestLocal::LoadSmall(*this, Data))
	{
		return false;
	}
	TestEqual(TEXT("표식 셋"), Data.Markers.Num(), 3);
	TestTrue(TEXT("지물은 Landmark 아이콘"), Data.FindMarker(TEXT("Lm_Tower")) && Data.FindMarker(TEXT("Lm_Tower"))->Icon == EGrimMapIconKind::Landmark);
	TestTrue(TEXT("흥미지점은 Poi 아이콘"), Data.FindMarker(TEXT("Poi_Far")) && Data.FindMarker(TEXT("Poi_Far"))->Icon == EGrimMapIconKind::Poi);
	TestEqual(TEXT("실내 하나"), Data.Interiors.Num(), 1);
	TestEqual(TEXT("층은 높이 순으로 정렬"), Data.Interiors[0].Floors[0].Id, FName(TEXT("F1")));
	TestEqual(TEXT("방 이름표"), Data.Interiors[0].Floors[0].Rooms.Num(), 1);

	FGrimMapData Bad;
	FString Error;
	TestFalse(TEXT("겹치는 표식 Id 는 거부"), FGrimMapMath::ParseJson(TEXT(R"({ "MapMin": {"X":0,"Y":0}, "MapMax": {"X":10,"Y":10}, "WorldOrigin": {"X":0,"Y":0},
		"Markers": [ { "Id": "A", "X": 1, "Y": 1 }, { "Id": "A", "X": 2, "Y": 2 } ] })"), Bad, Error));
	TestFalse(TEXT("크기 없는 지도는 거부"), FGrimMapMath::ParseJson(TEXT(R"({ "MapMin": {"X":0,"Y":0}, "MapMax": {"X":0,"Y":10}, "WorldOrigin": {"X":0,"Y":0} })"), Bad, Error));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimMapMathTest, "Grimoire.World.Map.Math", GrimMapTestLocal::Flags)
bool FGrimMapMathTest::RunTest(const FString& Parameters)
{
	using namespace GrimMapTestLocal;
	FGrimMapData Data;
	if (!LoadSmall(*this, Data))
	{
		return false;
	}
	// 월드(cm, X = 북 · Y = 동) ↔ 지도(m, U = 동 · V = 북) — 구역 표와 같은 약속
	TestTrue(TEXT("월드 원점 = 지도 원점"), Near(FGrimMapMath::WorldToMap(Data, FVector::ZeroVector), FVector2D(500, 100)));
	TestTrue(TEXT("월드 +X(북) 100 m = 지도 V +100"), Near(FGrimMapMath::WorldToMap(Data, FVector(10000, 0, 0)), FVector2D(500, 200)));
	TestTrue(TEXT("월드 +Y(동) 100 m = 지도 U +100"), Near(FGrimMapMath::WorldToMap(Data, FVector(0, 10000, 0)), FVector2D(600, 100)));
	TestTrue(TEXT("지도 → 월드 되돌림"), FGrimMapMath::MapToWorld(Data, FVector2D(600, 300)).Equals(FVector(20000, 10000, 0), 0.1));
	TestTrue(TEXT("UV: 북서 끝 = (0, 0)"), Near(FGrimMapMath::MapToUV(Data, FVector2D(0, 2000)), FVector2D(0, 0)));
	TestTrue(TEXT("UV: 남동 끝 = (1, 1)"), Near(FGrimMapMath::MapToUV(Data, FVector2D(1000, 0)), FVector2D(1, 1)));

	// 북쪽 고정: 북 = 화면 위, 동 = 화면 오른쪽
	TestTrue(TEXT("북쪽 고정 — 북 10 m 는 위"), Near(FGrimMapMath::MapDeltaToScreen(FVector2D(0, 10), 45.f, false, 2.f), FVector2D(0, -20)));
	TestTrue(TEXT("북쪽 고정 — 동 10 m 는 오른쪽"), Near(FGrimMapMath::MapDeltaToScreen(FVector2D(10, 0), 45.f, false, 2.f), FVector2D(20, 0)));
	// 돌아감(Q167): 보는 쪽이 위
	TestTrue(TEXT("동쪽(yaw 90)을 보면 동이 위"), Near(FGrimMapMath::MapDeltaToScreen(FVector2D(10, 0), 90.f, true, 1.f), FVector2D(0, -10)));
	TestTrue(TEXT("동쪽을 보면 북이 왼쪽"), Near(FGrimMapMath::MapDeltaToScreen(FVector2D(0, 10), 90.f, true, 1.f), FVector2D(-10, 0)));
	TestTrue(TEXT("남쪽(yaw 180)을 보면 남이 위"), Near(FGrimMapMath::MapDeltaToScreen(FVector2D(0, -10), 180.f, true, 1.f), FVector2D(0, -10)));
	for (float Heading : { 0.f, 33.f, 90.f, 211.f, -70.f })
	{
		const FVector2D Delta(13.f, -7.f);
		const FVector2D Screen = FGrimMapMath::MapDeltaToScreen(Delta, Heading, true, 3.f);
		TestTrue(FString::Printf(TEXT("되돌림(heading %.0f)"), Heading), Near(FGrimMapMath::ScreenToMapDelta(Screen, Heading, true, 3.f), Delta));
		TestEqual(FString::Printf(TEXT("거리 보존(heading %.0f)"), Heading), static_cast<float>(Screen.Size()), static_cast<float>(Delta.Size() * 3.f), 0.01f);
	}
	// 화살표 각: 북쪽 고정이면 yaw 그대로, 돌아가면 보는 쪽 기준
	TestEqual(TEXT("북쪽 고정 — yaw 90 은 시계 90"), FGrimMapMath::YawToScreenAngle(90.f, 30.f, false), 90.f, 0.01f);
	TestEqual(TEXT("돌아감 — 보는 쪽 = 위"), FGrimMapMath::YawToScreenAngle(30.f, 30.f, true), 0.f, 0.01f);
	TestEqual(TEXT("돌아감 — 오른쪽 90"), FGrimMapMath::YawToScreenAngle(120.f, 30.f, true), 90.f, 0.01f);

	// 원 테두리 붙이기
	bool bClamped = false;
	TestTrue(TEXT("원 안은 그대로"), Near(FGrimMapMath::ClampToCircle(FVector2D(3, 4), 10.f, 9.f, bClamped), FVector2D(3, 4)) && !bClamped);
	TestTrue(TEXT("원 밖은 테두리로"), Near(FGrimMapMath::ClampToCircle(FVector2D(30, 40), 10.f, 9.f, bClamped), FVector2D(5.4, 7.2)) && bClamped);

	// 다른 층 목표의 위 · 아래
	TestEqual(TEXT("같은 층"), FGrimMapMath::FloorDirection(4890.0, 4800.0), 0);
	TestEqual(TEXT("기숙사에서 본 대홀 = 아래"), FGrimMapMath::FloorDirection(7190.0, 4892.0), -1);
	TestEqual(TEXT("대홀에서 본 회랑 = 위"), FGrimMapMath::FloorDirection(4890.0, 5780.0), 1);

	// 핀
	const TArray<FVector2D> Pins = { FVector2D(0, 0), FVector2D(10, 0), FVector2D(10.5, 0) };
	TestEqual(TEXT("가장 가까운 핀"), FGrimMapMath::FindPinNear(Pins, FVector2D(10.4, 0), 3.f), 2);
	TestEqual(TEXT("반경 밖이면 없음"), FGrimMapMath::FindPinNear(Pins, FVector2D(50, 0), 3.f), static_cast<int32>(INDEX_NONE));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimMapRevealTest, "Grimoire.World.Map.Reveal", GrimMapTestLocal::Flags)
bool FGrimMapRevealTest::RunTest(const FString& Parameters)
{
	FGrimMapData Data;
	if (!GrimMapTestLocal::LoadSmall(*this, Data))
	{
		return false;
	}
	// Q168: 그 자리 80 m 안을 지나면
	TArray<FName> New;
	FGrimMapMath::FindNewlyRevealed(Data, FVector2D(500, 100), 80.f, {}, New);
	TestEqual(TEXT("탑 · 60 m 샘이 생기고 200 m 사당은 아니다"), New.Num(), 2);
	TestTrue(TEXT("샘"), New.Contains(FName(TEXT("Poi_Near"))));
	TestFalse(TEXT("사당 아님"), New.Contains(FName(TEXT("Poi_Far"))));
	TArray<FName> Again;
	FGrimMapMath::FindNewlyRevealed(Data, FVector2D(500, 100), 80.f, New, Again);
	TestEqual(TEXT("이미 가 본 곳은 다시 안 센다"), Again.Num(), 0);
	TArray<FName> Edge;
	FGrimMapMath::FindNewlyRevealed(Data, FVector2D(500, 221), 80.f, New, Edge);
	TestEqual(TEXT("사당 79 m 앞이면 생긴다"), Edge.Num(), 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimMapInteriorTest, "Grimoire.World.Map.Interior", GrimMapTestLocal::Flags)
bool FGrimMapInteriorTest::RunTest(const FString& Parameters)
{
	FGrimMapData Data;
	if (!GrimMapTestLocal::LoadSmall(*this, Data))
	{
		return false;
	}
	const FGrimMapInteriorDef& Tower = Data.Interiors[0];
	TestEqual(TEXT("바닥 위 0.5 m = 1층"), FGrimMapMath::FindFloorByHeight(Tower, 0.5f), 0);
	TestEqual(TEXT("바닥 위 8 m = 2층"), FGrimMapMath::FindFloorByHeight(Tower, 8.f), 1);
	TestEqual(TEXT("바닥보다 조금 낮아도 1층(경사 · 계단 끝)"), FGrimMapMath::FindFloorByHeight(Tower, -0.4f), 0);
	TestEqual(TEXT("맨 위 층 위는 밖"), FGrimMapMath::FindFloorByHeight(Tower, 30.f), static_cast<int32>(INDEX_NONE));

	const FGrimMapInteriorHit F1 = FGrimMapMath::FindInterior(Data, FVector(300.f, 200.f, 4510.f));
	TestTrue(TEXT("탑 가운데 1층"), F1.IsValid() && F1.Floor == 0);
	const FGrimMapInteriorHit F2 = FGrimMapMath::FindInterior(Data, FVector(-1000.f, 500.f, 4500.f + 800.f));
	TestTrue(TEXT("2층"), F2.IsValid() && F2.Floor == 1);
	TestFalse(TEXT("반지름 밖(앞마당)은 실내 아님"), FGrimMapMath::FindInterior(Data, FVector(2500.f, 0.f, 4500.f)).IsValid());
	TestTrue(TEXT("옥상(반지름 14.6 m) 안"), FGrimMapMath::FindInterior(Data, FVector(1400.f, 0.f, 4500.f + 1200.f)).IsValid());
	TestFalse(TEXT("옥상 반지름 밖은 실내 아님"), FGrimMapMath::FindInterior(Data, FVector(1550.f, 0.f, 4500.f + 1200.f)).IsValid());
	TestFalse(TEXT("탑 아래 땅(2 m 낮음)은 실내 아님"), FGrimMapMath::FindInterior(Data, FVector(0.f, 0.f, 4300.f)).IsValid());

	// 지하층이 있는 탑(새 마법탑 — 바닥 −6 m): 지하에서도 바깥 지도가 아니라 그 층
	FGrimMapData WithBasement = Data;
	FGrimMapFloorDef Basement;
	Basement.Id = TEXT("B1");
	Basement.Z0 = -6.f;
	Basement.Z1 = 0.f;
	Basement.Radius = 18.f;
	WithBasement.Interiors[0].Floors.Insert(Basement, 0);
	const FGrimMapInteriorHit B1 = FGrimMapMath::FindInterior(WithBasement, FVector(1400.f, 0.f, 4500.f - 590.f));
	TestTrue(TEXT("지하 1층"), B1.IsValid() && B1.Floor == 0);
	const FGrimMapInteriorHit Hall = FGrimMapMath::FindInterior(WithBasement, FVector(300.f, 0.f, 4495.f));
	TestTrue(TEXT("대홀 바닥에서 발이 5 cm 낮아도 1층"), Hall.IsValid() && Hall.Floor == 1);
	TestFalse(TEXT("지하층보다 더 아래는 밖"), FGrimMapMath::FindInterior(WithBasement, FVector(0.f, 0.f, 4500.f - 800.f)).IsValid());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimMapSaveTest, "Grimoire.World.Map.Save", GrimMapTestLocal::Flags)
bool FGrimMapSaveTest::RunTest(const FString& Parameters)
{
	UGrimMapComponent* Source = NewObject<UGrimMapComponent>();
	Source->ServerRevealMarkers({ TEXT("Poi_A"), TEXT("Lm_B") });
	Source->ServerTogglePin(FVector2D(100, 200), 1.f);
	Source->ServerTogglePin(FVector2D(300, 400), 1.f);
	TArray<uint8> Bytes;
	FMemoryWriter Writer(Bytes);
	Source->WriteSaveData(Writer);

	UGrimMapComponent* Target = NewObject<UGrimMapComponent>();
	Target->ServerRevealMarkers({ TEXT("Poi_C") });
	FMemoryReader Reader(Bytes);
	Target->ReadSaveData(Reader, 1);
	TestEqual(TEXT("가 본 곳은 합친다"), Target->GetRevealed().Num(), 3);
	TestEqual(TEXT("핀 둘"), Target->GetPins().Num(), 2);

	Target->ServerTogglePin(FVector2D(100.5, 200), 2.f);
	TestEqual(TEXT("가까운 핀을 누르면 지운다"), Target->GetPins().Num(), 1);
	const int32 MaxPins = UGrimMapSettings::Get()->MaxPins;
	for (int32 Index = 0; Index < MaxPins + 3; ++Index)
	{
		Target->ServerTogglePin(FVector2D(1000 + Index * 50, 0), 1.f);
	}
	TestEqual(TEXT("핀은 상한까지(오래된 것부터 버림)"), Target->GetPins().Num(), MaxPins);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimMapIconStyleTest, "Grimoire.World.Map.IconStyles", GrimMapTestLocal::Flags)
bool FGrimMapIconStyleTest::RunTest(const FString& Parameters)
{
	const UGrimMapSettings* Settings = UGrimMapSettings::Get();
	// Q169 사용자 답(2026-11-30): NPC 연두색 사람 · 적(사냥꾼) 빨간 삼각형 · 선공 생물 빨간 원 · 아닌 생물 하늘색 원
	auto Check = [&](EGrimMapIconKind Kind, EGrimMapIconShape Shape, const TCHAR* What, TFunctionRef<bool(const FLinearColor&)> ColorOk)
	{
		const FGrimMapIconStyle* Style = Settings->FindIconStyle(Kind);
		if (!TestNotNull(FString::Printf(TEXT("%s 모양이 설정에 있다"), What), Style))
		{
			return;
		}
		TestEqual(FString::Printf(TEXT("%s 모양"), What), static_cast<int32>(Style->Shape), static_cast<int32>(Shape));
		TestTrue(FString::Printf(TEXT("%s 색(%s)"), What, *Style->Color.ToString()), ColorOk(Style->Color));
		TestTrue(FString::Printf(TEXT("%s 미니맵에 보인다"), What), Style->bMinimap);
	};
	Check(EGrimMapIconKind::Npc, EGrimMapIconShape::Person, TEXT("NPC"), [](const FLinearColor& C) { return C.G > 0.6f && C.R > 0.3f && C.R < C.G && C.B < 0.5f; });
	Check(EGrimMapIconKind::Enemy, EGrimMapIconShape::Triangle, TEXT("적"), [](const FLinearColor& C) { return C.R > 0.7f && C.G < 0.35f && C.B < 0.35f; });
	Check(EGrimMapIconKind::CreatureHostile, EGrimMapIconShape::Circle, TEXT("선공 마법 생물"), [](const FLinearColor& C) { return C.R > 0.7f && C.G < 0.35f && C.B < 0.35f; });
	Check(EGrimMapIconKind::CreatureCalm, EGrimMapIconShape::Circle, TEXT("선공 안 하는 마법 생물"), [](const FLinearColor& C) { return C.B > 0.8f && C.G > 0.6f && C.R < 0.6f; });
	for (EGrimMapIconKind Kind : { EGrimMapIconKind::Self, EGrimMapIconKind::Party, EGrimMapIconKind::Quest, EGrimMapIconKind::Landmark, EGrimMapIconKind::Poi, EGrimMapIconKind::Pin, EGrimMapIconKind::Companion })
	{
		TestNotNull(FString::Printf(TEXT("%s 모양이 설정에 있다"), *StaticEnum<EGrimMapIconKind>()->GetNameStringByValue((int64)Kind)), Settings->FindIconStyle(Kind));
	}
	TestEqual(TEXT("미니맵 지름 = 화면 높이의 20 %(Q167)"), Settings->DiameterFraction, 0.2f, 0.001f);
	TestEqual(TEXT("가 본 곳 반경 80 m(Q168)"), Settings->RevealRadiusMeters, 80.f, 0.01f);
	TestTrue(TEXT("기본은 카메라를 따라 돈다(Q167)"), Settings->bRotateWithCamera);
	TestFalse(TEXT("야생 마법 생물은 늘 띄우지 않는다(Q290 — 탐지 마법 · 길들인 생물 감각 때만)"), Settings->bShowWildCreatures);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimMapShapesTest, "Grimoire.UI.Map.Shapes", GrimMapTestLocal::Flags)
bool FGrimMapShapesTest::RunTest(const FString& Parameters)
{
	for (EGrimMapIconShape Shape : { EGrimMapIconShape::Circle, EGrimMapIconShape::Triangle, EGrimMapIconShape::Person, EGrimMapIconShape::Diamond,
		EGrimMapIconShape::Square, EGrimMapIconShape::Arrow, EGrimMapIconShape::Pin, EGrimMapIconShape::Star })
	{
		const FString Name = StaticEnum<EGrimMapIconShape>()->GetNameStringByValue((int64)Shape);
		TestFalse(FString::Printf(TEXT("%s: 귀퉁이는 밖(테두리 자리가 남는다)"), *Name), GrimMapDraw::ShapeContains(Shape, FVector2D(0.95, 0.95)));
		TestFalse(FString::Printf(TEXT("%s: 맨 위 끝은 밖"), *Name), GrimMapDraw::ShapeContains(Shape, FVector2D(0.0, -0.99)));
	}
	TestTrue(TEXT("원 가운데"), GrimMapDraw::ShapeContains(EGrimMapIconShape::Circle, FVector2D::ZeroVector));
	TestTrue(TEXT("삼각형은 위가 뾰족 — 위 가운데 안"), GrimMapDraw::ShapeContains(EGrimMapIconShape::Triangle, FVector2D(0.0, -0.6)));
	TestFalse(TEXT("삼각형 위 옆은 밖"), GrimMapDraw::ShapeContains(EGrimMapIconShape::Triangle, FVector2D(0.5, -0.6)));
	TestTrue(TEXT("사람: 머리"), GrimMapDraw::ShapeContains(EGrimMapIconShape::Person, FVector2D(0.0, -0.44)));
	TestFalse(TEXT("사람: 목 옆은 비었다(머리와 어깨가 나뉜다)"), GrimMapDraw::ShapeContains(EGrimMapIconShape::Person, FVector2D(0.3, -0.2)));
	TestTrue(TEXT("사람: 어깨 아래 몸"), GrimMapDraw::ShapeContains(EGrimMapIconShape::Person, FVector2D(0.4, 0.6)));
	TestTrue(TEXT("화살표 끝(위)"), GrimMapDraw::ShapeContains(EGrimMapIconShape::Arrow, FVector2D(0.0, -0.7)));
	TestFalse(TEXT("화살표 꼬리 홈"), GrimMapDraw::ShapeContains(EGrimMapIconShape::Arrow, FVector2D(0.0, 0.6)));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimMapDataTest, "Grimoire.World.Map.DataMatchesLayout", GrimMapTestLocal::Flags)
bool FGrimMapDataTest::RunTest(const FString& Parameters)
{
	// 생성물(Content/Grimoire/Data/Map) 이 레이아웃 · 탑 평면과 맞나 — 어긋나면 Scripts/UI/make_map_data.py 를 다시 돌린다
	UGrimMapSettings::ReloadData();
	const FGrimMapData& Data = UGrimMapSettings::GetMapData(TEXT("L_OpenBeta"));
	if (!TestFalse(TEXT("L_OpenBeta 지도 자료가 있다(설정 MapFiles)"), Data.IsEmpty()))
	{
		return false;
	}
	TestTrue(TEXT("바탕 그림 파일이 있다"), FPaths::FileExists(FPaths::Combine(UGrimMapSettings::GetDataDir(), Data.Image)));
	TestTrue(TEXT("원점이 구역 표와 같다"), Data.WorldOrigin.Equals(UGrimZoneSettings::GetDatabase().WorldOrigin, 0.01));

	FString LayoutText;
	if (FFileHelper::LoadFileToString(LayoutText, *FPaths::Combine(FPaths::ProjectDir(), TEXT("Scripts/Terrain/openbeta_layout.json"))))
	{
		TSharedPtr<FJsonObject> Layout;
		const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(LayoutText);
		if (FJsonSerializer::Deserialize(Reader, Layout) && Layout.IsValid())
		{
			int32 Expected = 0;
			for (const TCHAR* Field : { TEXT("Landmarks"), TEXT("Pois") })
			{
				const TArray<TSharedPtr<FJsonValue>>* Array = nullptr;
				if (Layout->TryGetArrayField(Field, Array))
				{
					Expected += Array->Num();
					for (const TSharedPtr<FJsonValue>& Value : *Array)
					{
						FString Name;
						Value->AsObject()->TryGetStringField(TEXT("Name"), Name);
						TestNotNull(FString::Printf(TEXT("표식 %s 가 지도 자료에 있다"), *Name), Data.FindMarker(FName(*Name)));
					}
				}
			}
			TestEqual(TEXT("표식 수 = 레이아웃 Landmarks + Pois"), Data.Markers.Num(), Expected);
		}
	}
	if (TestEqual(TEXT("실내 하나(마법탑)"), Data.Interiors.Num(), 1))
	{
		const FGrimMapInteriorDef& Tower = Data.Interiors[0];
		TestTrue(TEXT("탑 층이 여럿"), Tower.Floors.Num() >= 3);
		for (int32 Index = 0; Index < Tower.Floors.Num(); ++Index)
		{
			const FGrimMapFloorDef& Floor = Tower.Floors[Index];
			TestTrue(FString::Printf(TEXT("%s 그림 파일"), *Floor.Id.ToString()), FPaths::FileExists(FPaths::Combine(UGrimMapSettings::GetDataDir(), Floor.Image)));
			if (Index > 0)
			{
				TestEqual(FString::Printf(TEXT("%s 바닥 = 아래층 천장(틈 없음)"), *Floor.Id.ToString()), Floor.Z0, Tower.Floors[Index - 1].Z1, 0.01f);
			}
		}
	}
	return true;
}

#endif
