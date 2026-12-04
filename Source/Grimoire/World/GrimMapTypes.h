#pragma once

#include "CoreMinimal.h"
#include "GrimMapTypes.generated.h"

GRIMOIRE_API DECLARE_LOG_CATEGORY_EXTERN(LogGrimMap, Log, All);

/** 지도 아이콘의 표시 대상 — 대상마다 모양 · 색 · 크기 · 어디에 보이나는 설정(UGrimMapSettings::IconStyles) */
UENUM(BlueprintType)
enum class EGrimMapIconKind : uint8
{
	/** 나(가운데 화살표) */
	Self,
	/** 일행(같은 서버의 다른 플레이어) */
	Party,
	/** NPC(마법탑 사람들) — Q169: 연두색 사람 모양 */
	Npc,
	/** 적(사냥꾼) — Q169: 빨간 삼각형 */
	Enemy,
	/** 선공 마법 생물(종 기질 Aggressive) — Q169: 빨간 원(시험) */
	CreatureHostile,
	/** 선공하지 않는 마법 생물 — Q169: 하늘색 원(시험) */
	CreatureCalm,
	/** 데리고 다니는(길들인) 내 생물 */
	Companion,
	/** 추적하는 퀘스트 목표 */
	Quest,
	/** 큰 지물(레이아웃 Landmarks — 가 본 곳만) */
	Landmark,
	/** 흥미지점(레이아웃 Pois — 가 본 곳만) */
	Poi,
	/** 핀(큰 지도에서 찍는다) */
	Pin
};

/** 아이콘 모양(프로그램이 그리는 작은 그림 — 에셋 없음) */
UENUM(BlueprintType)
enum class EGrimMapIconShape : uint8
{
	Circle,
	Triangle,
	Person,
	Diamond,
	Square,
	Arrow,
	Pin,
	Star,
	Ring
};

/** 표시 대상 하나의 모양(설정 — DefaultGame.ini) */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimMapIconStyle
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Map")
	EGrimMapIconKind Kind = EGrimMapIconKind::Poi;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Map")
	EGrimMapIconShape Shape = EGrimMapIconShape::Circle;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Map")
	FLinearColor Color = FLinearColor::White;

	/** 1080p 화면에서의 지름(px) — 화면 높이에 비례해 커진다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Map", meta = (ClampMin = "2"))
	float Size = 12.f;

	/** 미니맵에 보이나 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Map")
	bool bMinimap = true;

	/** 큰 지도에 보이나 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Map")
	bool bWorldMap = true;

	/** 미니맵 반지름 밖이면 테두리에 붙여 방향을 보인다(일행 · 퀘스트 목표) — 거짓이면 반지름 밖은 안 보인다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Map")
	bool bClampToRim = false;
};

/** 지도 표식 하나(레이아웃 Landmarks · Pois 에서 생성 — 가 본 곳만 보인다) */
struct GRIMOIRE_API FGrimMapMarkerDef
{
	FName Id;
	/** 레이아웃 Kind(Tower · Puzzle · Spring …) — 나중에 종류별 그림을 나눌 때 */
	FName Kind;
	EGrimMapIconKind Icon = EGrimMapIconKind::Poi;
	FText Label;
	/** 지도 좌표(m, U = 동 · V = 북) */
	FVector2D Map = FVector2D::ZeroVector;
};

/** 층 지도의 방 이름표(실내 가운데에서 m — 지도 축: X = 동 · Y = 북) */
struct GRIMOIRE_API FGrimMapRoomLabel
{
	FText Label;
	FVector2D Local = FVector2D::ZeroVector;
};

/** 실내 한 층 */
struct GRIMOIRE_API FGrimMapFloorDef
{
	FName Id;
	/** 짧은 이름(「1층」) — 미니맵 위 띠 */
	FText Label;
	/** 긴 이름(「1층 — 대홀 · 생활」) — 큰 지도 */
	FText Title;
	/** 바닥 높이 · 다음 층 바닥(m, 실내 바닥 기준) */
	float Z0 = 0.f;
	float Z1 = 0.f;
	/** 이 층에서 실내로 치는 반지름(m, 가운데에서 — 발코니 · 테라스 포함) */
	float Radius = 0.f;
	/** 층 그림 파일(지도 파일과 같은 폴더) — 북쪽이 위, 가운데에서 ±HalfExtent m */
	FString Image;
	float HalfExtent = 18.f;
	TArray<FGrimMapRoomLabel> Rooms;
};

/** 실내 구역(지금은 마법탑 본탑 하나) — 층별 평면도(Q169) */
struct GRIMOIRE_API FGrimMapInteriorDef
{
	FName Id;
	FText Label;
	/** 가운데 월드 좌표(cm, XY) */
	FVector2D CenterWorld = FVector2D::ZeroVector;
	/** 1층 바닥 월드 높이(cm) */
	float GroundZ = 0.f;
	TArray<FGrimMapFloorDef> Floors;
};

/** 한 맵의 지도 자료(Content/Grimoire/Data/Map/*.json — 생성물, Scripts/UI/make_map_data.py) */
struct GRIMOIRE_API FGrimMapData
{
	/** 맵 짧은 이름(L_OpenBeta) */
	FString MapName;
	/** 바탕 그림 파일(지도 파일과 같은 폴더) */
	FString Image;
	/** 그림이 덮는 지도 좌표(m) */
	FVector2D MapMin = FVector2D::ZeroVector;
	FVector2D MapMax = FVector2D::ZeroVector;
	/** 월드 원점의 지도 좌표(m) — 레이아웃 WorldOrigin(구역 표와 같다) */
	FVector2D WorldOrigin = FVector2D::ZeroVector;
	TArray<FGrimMapMarkerDef> Markers;
	TArray<FGrimMapInteriorDef> Interiors;

	bool IsEmpty() const { return MapMax.X <= MapMin.X || MapMax.Y <= MapMin.Y; }
	const FGrimMapMarkerDef* FindMarker(FName Id) const;
};

/** 실내 판정 결과 */
struct GRIMOIRE_API FGrimMapInteriorHit
{
	int32 Interior = INDEX_NONE;
	int32 Floor = INDEX_NONE;
	bool IsValid() const { return Interior != INDEX_NONE && Floor != INDEX_NONE; }
	bool operator==(const FGrimMapInteriorHit& Other) const { return Interior == Other.Interior && Floor == Other.Floor; }
};

/** 지도 순수 계산 — 액터 · 월드를 모른다(테스트가 직접 부른다) */
struct GRIMOIRE_API FGrimMapMath
{
	static bool ParseJson(const FString& Text, FGrimMapData& Out, FString& OutError);

	/** 월드(cm, X = 북 · Y = 동) → 지도(m, U = 동 · V = 북) */
	static FVector2D WorldToMap(const FGrimMapData& Data, const FVector& World);
	static FVector MapToWorld(const FGrimMapData& Data, const FVector2D& Map);

	/** 지도 좌표 → 바탕 그림 UV(0~1, 위 = 북) */
	static FVector2D MapToUV(const FGrimMapData& Data, const FVector2D& Map);

	/**
	 * 지도 좌표 차이(m, dU = 동 · dV = 북) → 화면 차이(px, 아래가 +Y).
	 * bRotate 면 HeadingYaw(월드 yaw 도 — 0 = 북, 90 = 동)가 화면 위로 오게 돌린다(Q167 「지도가 카메라를 따라 돈다」).
	 */
	static FVector2D MapDeltaToScreen(const FVector2D& DeltaMap, float HeadingYaw, bool bRotate, float PixelsPerMeter);

	/** MapDeltaToScreen 의 역 */
	static FVector2D ScreenToMapDelta(const FVector2D& Screen, float HeadingYaw, bool bRotate, float PixelsPerMeter);

	/** 월드 yaw(도) → 화면에서 시계 방향 각(도, 0 = 위) */
	static float YawToScreenAngle(float WorldYaw, float HeadingYaw, bool bRotate);

	/** 원 밖이면 원 테두리(RimRadius)로 당긴다 */
	static FVector2D ClampToCircle(const FVector2D& Screen, float Radius, float RimRadius, bool& bOutClamped);

	/** 발 자리(월드 cm)가 어느 실내 · 층인가(밖이면 무효) */
	static FGrimMapInteriorHit FindInterior(const FGrimMapData& Data, const FVector& FeetWorld);

	/** 실내에서 본 다른 층: 1 위 · −1 아래 · 0 같은 층(높이 차 3.5 m 안) */
	static int32 FloorDirection(double PawnZ, double TargetZ);

	/** 바닥 위 높이(m) → 층 번호(맨 아래 층 아래는 0, 맨 위 층 위는 무효) */
	static int32 FindFloorByHeight(const FGrimMapInteriorDef& Interior, float HeightAboveGround);

	/** 지도 자리에서 Radius m 안의 표식 중 Known 에 없는 것 */
	static void FindNewlyRevealed(const FGrimMapData& Data, const FVector2D& Map, float Radius, const TArray<FName>& Known, TArray<FName>& OutNew);

	/** 지도 자리에서 Radius m 안의 가장 가까운 핀 번호(없으면 INDEX_NONE) */
	static int32 FindPinNear(const TArray<FVector2D>& Pins, const FVector2D& Map, float Radius);
};
