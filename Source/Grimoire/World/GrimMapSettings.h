#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "World/GrimMapTypes.h"
#include "GrimMapSettings.generated.h"

/**
 * 지도 · 미니맵 설정(docs/systems/map-minimap.md) — [/Script/Grimoire.GrimMapSettings].
 * 크기 · 반지름 · 거리 · 아이콘은 모두 여기(코드에 적지 않는다). 지도 자료 · 그림은 Content/Grimoire/Data/Map(생성물).
 */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Map"))
class GRIMOIRE_API UGrimMapSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UGrimMapSettings* Get() { return GetDefault<UGrimMapSettings>(); }

	virtual FName GetCategoryName() const override { return TEXT("Game"); }

	/** 이 맵의 지도 자료(없으면 빈 자료 — 미니맵은 바탕 없이 아이콘만). 맵 이름은 PIE 접두를 뗀 짧은 이름 */
	static const FGrimMapData& GetMapData(const FString& MapName);

	/** 지도 자료를 다시 읽게 한다(콘솔 Grim.Map Reload) */
	static void ReloadData();

	/** 지도 자료 파일의 폴더(Content 기준 — 그림도 이 폴더에서 찾는다) */
	static FString GetDataDir();

	const FGrimMapIconStyle* FindIconStyle(EGrimMapIconKind Kind) const;

	// ───── 자료 ─────

	/** 맵(짧은 이름) → 지도 자료 파일(Content/Grimoire/Data/Map 기준). 생성물 — Scripts/UI/make_map_data.py */
	UPROPERTY(Config, EditAnywhere, Category = "Data")
	TMap<FString, FString> MapFiles;

	// ───── 밝히기 · 서버(Q168) ─────

	/** 표식(흥미지점 · 지물) 자리에서 이 거리(m) 안을 지나면 그 사람의 지도에 생긴다 */
	UPROPERTY(Config, EditAnywhere, Category = "Reveal", meta = (ClampMin = "1", Units = "m"))
	float RevealRadiusMeters = 80.f;

	/** 서버가 가 본 곳을 보는 간격 */
	UPROPERTY(Config, EditAnywhere, Category = "Reveal", meta = (ClampMin = "0.1", Units = "s"))
	float RevealIntervalSeconds = 0.5f;

	/** 서버가 일행 위치를 보내는 간격(멀리 있어 폰이 복제되지 않는 일행용) */
	UPROPERTY(Config, EditAnywhere, Category = "Reveal", meta = (ClampMin = "0.2", Units = "s"))
	float PartyUpdateSeconds = 1.f;

	/** 한 사람이 찍을 수 있는 핀 수 */
	UPROPERTY(Config, EditAnywhere, Category = "Reveal", meta = (ClampMin = "0", ClampMax = "64"))
	int32 MaxPins = 16;

	// ───── 미니맵(Q167) ─────

	UPROPERTY(Config, EditAnywhere, Category = "Minimap")
	bool bShowMinimap = true;

	/** 지름 — 화면 높이에 대한 비율(Q167 약 20 %) */
	UPROPERTY(Config, EditAnywhere, Category = "Minimap", meta = (ClampMin = "0.05", ClampMax = "0.5"))
	float DiameterFraction = 0.2f;

	/** 화면 오른쪽 · 아래 끝에서 띄우는 거리 — 화면 높이에 대한 비율 */
	UPROPERTY(Config, EditAnywhere, Category = "Minimap", meta = (ClampMin = "0", ClampMax = "0.3"))
	float MarginFraction = 0.035f;

	/** 바깥 반지름(m) — 줌 단계(가까이 · 보통 · 멀리) */
	UPROPERTY(Config, EditAnywhere, Category = "Minimap")
	TArray<float> ZoomRadiiMeters = { 60.f, 120.f, 240.f };

	/** 처음 줌 단계(ZoomRadiiMeters 번호) */
	UPROPERTY(Config, EditAnywhere, Category = "Minimap", meta = (ClampMin = "0"))
	int32 DefaultZoomIndex = 1;

	/** 실내(층 지도)에서의 반지름(m) */
	UPROPERTY(Config, EditAnywhere, Category = "Minimap", meta = (ClampMin = "5", Units = "m"))
	float InteriorRadiusMeters = 20.f;

	/** 참이면 지도가 카메라를 따라 돈다(위 = 보는 쪽), 거짓이면 북쪽 고정 */
	UPROPERTY(Config, EditAnywhere, Category = "Minimap")
	bool bRotateWithCamera = true;

	/** 미니맵 불투명도 */
	UPROPERTY(Config, EditAnywhere, Category = "Minimap", meta = (ClampMin = "0.1", ClampMax = "1"))
	float Opacity = 0.95f;

	/** 아래 띠(지금 구역 · 시각) */
	UPROPERTY(Config, EditAnywhere, Category = "Minimap")
	bool bShowBottomBand = true;

	/** 실내에서 바깥 지도를 이만큼 어둡게(0 = 그대로, 1 = 안 보임) */
	UPROPERTY(Config, EditAnywhere, Category = "Minimap", meta = (ClampMin = "0", ClampMax = "1"))
	float InteriorOutsideDim = 0.55f;

	/** 바탕 그림이 없을 때 · 지도 밖의 종이 색 */
	UPROPERTY(Config, EditAnywhere, Category = "Minimap")
	FLinearColor PaperColor = FLinearColor(0.86f, 0.80f, 0.66f);

	/** 테두리 색 */
	UPROPERTY(Config, EditAnywhere, Category = "Minimap")
	FLinearColor FrameColor = FLinearColor(0.20f, 0.15f, 0.10f);

	/** 테두리 북쪽 글자 색 */
	UPROPERTY(Config, EditAnywhere, Category = "Minimap")
	FLinearColor NorthColor = FLinearColor(0.85f, 0.22f, 0.15f);

	// ───── 표시 대상(Q169) ─────

	/**
	 * 마법 생물(선공 = 빨간 원, 아니면 하늘색 원)을 늘 띄우나 — Q169 시험 뒤 Q290(2026-12-01 사용자 「끄자」)으로 **끔**.
	 * 거짓이면 처음 제안대로 야생 생물을 띄우지 않는다(데리고 다니는 생물은 그대로). 탐지 마법 · 길들인 생물 감각 때만 보이게 하는 것은 그 기능이 생기면.
	 */
	UPROPERTY(Config, EditAnywhere, Category = "Icons")
	bool bShowWildCreatures = false;

	/** 표시 대상마다 모양 · 색 · 크기 · 어디에 보이나 */
	UPROPERTY(Config, EditAnywhere, Category = "Icons")
	TArray<FGrimMapIconStyle> IconStyles;

	/** 일행 색(플레이어 순서대로 돌려 쓴다) */
	UPROPERTY(Config, EditAnywhere, Category = "Icons")
	TArray<FLinearColor> PartyColors;

	/** 쓰러진 일행 깜빡임 주기 */
	UPROPERTY(Config, EditAnywhere, Category = "Icons", meta = (ClampMin = "0.1", Units = "s"))
	float DownedBlinkSeconds = 0.6f;

	/** 클라이언트가 지도 아이콘 목록을 다시 모으는 간격(그리기는 매 프레임) */
	UPROPERTY(Config, EditAnywhere, Category = "Icons", meta = (ClampMin = "0.02", Units = "s"))
	float GatherIntervalSeconds = 0.1f;

	// ───── 큰 지도 ─────

	/** 큰 지도 줌 — 화면 높이에 들어가는 지도 길이(m) 가장 가까이 · 가장 멀리 · 처음 */
	UPROPERTY(Config, EditAnywhere, Category = "WorldMap", meta = (Units = "m"))
	float WorldMapMinSpanMeters = 250.f;

	UPROPERTY(Config, EditAnywhere, Category = "WorldMap", meta = (Units = "m"))
	float WorldMapMaxSpanMeters = 4400.f;

	UPROPERTY(Config, EditAnywhere, Category = "WorldMap", meta = (Units = "m"))
	float WorldMapDefaultSpanMeters = 1400.f;

	/** 큰 지도에서 소구역 이름을 띄우기 시작하는 줌(화면 높이에 든 길이가 이보다 짧을 때) */
	UPROPERTY(Config, EditAnywhere, Category = "WorldMap", meta = (Units = "m"))
	float SectorLabelSpanMeters = 1600.f;

	/** 흥미지점 이름을 띄우는 줌 */
	UPROPERTY(Config, EditAnywhere, Category = "WorldMap", meta = (Units = "m"))
	float PoiLabelSpanMeters = 700.f;
};
