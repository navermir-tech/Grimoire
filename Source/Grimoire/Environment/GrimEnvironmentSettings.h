#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "GrimEnvironmentSettings.generated.h"

class UMaterialInterface;
class UMaterialParameterCollection;
class UStaticMesh;

/** 한 곳의 밤하늘(지역마다 다른 하늘). 배율은 모두 1 = 그대로 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimSkyLook
{
	GENERATED_BODY()

	/** 큰 구역 이름(Sec_…) 또는 기후 지역 id. 구역 줄이 먼저다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Night Sky")
	FName Place;

	/** 오로라가 뜨는 밤의 비율(0 = 안 뜸, 0.333 = 세 밤에 한 번, 1 = 늘) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Night Sky", meta = (ClampMin = "0", ClampMax = "1"))
	float AuroraChance = 0.2f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Night Sky", meta = (ClampMin = "0"))
	float AuroraScale = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Night Sky", meta = (ClampMin = "0"))
	float StarScale = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Night Sky", meta = (ClampMin = "0"))
	float MilkyWayScale = 1.f;
};

/** 달 하나의 겉모습. 빛은 내지 않는다(땅을 비추는 것은 하늘 컨트롤러의 달빛) */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimMoonLook
{
	GENERATED_BODY()

	/** 모양이 한 바퀴 도는 밤 수 · 0 번째 밤의 모양(0 그믐 ~ 0.5 보름) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Night Sky", meta = (ClampMin = "1"))
	float PhaseNights = 8.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Night Sky", meta = (ClampMin = "0", ClampMax = "1"))
	float PhaseOffset = 0.f;

	/** 원반 밝기(cd/m²) · 색 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Night Sky", meta = (ClampMin = "0"))
	float Luminance = 0.2f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Night Sky")
	FLinearColor Color = FLinearColor(1.f, 0.92f, 0.74f);

	/** 달무리 밝기 · 색(보름에 가장 세다) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Night Sky", meta = (ClampMin = "0"))
	float Halo = 0.9f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Night Sky")
	FLinearColor HaloColor = FLinearColor(0.75f, 0.86f, 1.f);
};

/**
 * 환경 설정 (R04). 정본은 Config/DefaultGame.ini 의 [/Script/Grimoire.GrimEnvironmentSettings].
 * 서버 값이 기준이다 — 하루 길이 · 낮 비율은 서버가 복제해 클라이언트가 따른다.
 */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Environment"))
class GRIMOIRE_API UGrimEnvironmentSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	virtual FName GetCategoryName() const override { return TEXT("Grimoire"); }

	/** 하루(낮 + 밤) 실시간 길이(분). Q6 — 기본 48. */
	UPROPERTY(Config, EditAnywhere, Category = "Time", meta = (ClampMin = "0.1"))
	float DayLengthMinutes = 48.f;

	/** 하루 중 낮의 비율. 0.625 = 낮 30분 · 밤 18분(48분 기준). 낮은 정오(0.5)를 가운데로 둔다. */
	UPROPERTY(Config, EditAnywhere, Category = "Time", meta = (ClampMin = "0.05", ClampMax = "0.95"))
	float DayRatio = 0.625f;

	/** 서버 시작 시각(하루 비율, 0 = 자정). 0.3 = 07:12. */
	UPROPERTY(Config, EditAnywhere, Category = "Time", meta = (ClampMin = "0", ClampMax = "1"))
	float StartTimeOfDay = 0.3f;

	/** 서버가 시간 스냅숏을 다시 복제하는 간격(초). 사이에는 클라이언트가 외삽한다. */
	UPROPERTY(Config, EditAnywhere, Category = "Time", meta = (ClampMin = "1"))
	float ResyncIntervalSeconds = 10.f;

	/** 새 스냅숏과 외삽 값의 차이를 부드럽게 메우는 시간(초). */
	UPROPERTY(Config, EditAnywhere, Category = "Time", meta = (ClampMin = "0"))
	float ClientCorrectionSeconds = 1.f;

	/** 전역 기온 곡선(M1): 가장 추운 시각에 최저, 가장 더운 시각에 최고, 사이는 코사인. 섭씨. */
	UPROPERTY(Config, EditAnywhere, Category = "Temperature")
	float MinAmbientTemperature = 6.f;

	UPROPERTY(Config, EditAnywhere, Category = "Temperature")
	float MaxAmbientTemperature = 22.f;

	/** 0.2 = 04:48 */
	UPROPERTY(Config, EditAnywhere, Category = "Temperature", meta = (ClampMin = "0", ClampMax = "1"))
	float ColdestTimeOfDay = 0.2f;

	/** 0.6 = 14:24 */
	UPROPERTY(Config, EditAnywhere, Category = "Temperature", meta = (ClampMin = "0", ClampMax = "1"))
	float WarmestTimeOfDay = 0.6f;

	// ── 밤 화면(Q101 「달빛 아래 실루엣이 보이는 정도」). AGrimSkyController 가 밤 섞임(FGrimTimeOfDayMath::GetNightBlend)으로 섞어 건다 —
	//    낮 · 해넘이 순간에는 0 이라 아무것도 바꾸지 않고, 해가 지평선 아래로 내려가는 동안 부드럽게 옮겨 간다. 클라이언트 화면 전용(복제 없음).

	/** 밤 자동 노출 하한(EV100). 장면이 이보다 어두우면 더 끌어올리지 않는다 — 달빛 장면은 어두운 채로 남고,
	 *  이보다 밝은 곳(등불 켠 실내 · 모닥불 곁)은 지금처럼 자동 노출이 맞춘다. 엔진 기본은 -10(끝없이 끌어올림 → 밤이 낮처럼 보임, BUG-008).
	 *  낮추면 밤이 밝아지고 올리면 어두워진다(1 = 두 배) */
	UPROPERTY(Config, EditAnywhere, Category = "Night", meta = (ClampMin = "-10", ClampMax = "10"))
	float NightExposureMinEV100 = -2.f;

	/** 해가 막 진 때의 노출 하한(EV100) — 여기서 밤 섞임을 따라 NightExposureMinEV100 으로 오른다. 해넘이 장면의 평균 노출
	 *  (L_OpenBeta 큰길에서 약 -5.3, 2026-11-18 VisualizeHDR)보다 조금 낮게 둬서 노을에서 어스름으로 넘어갈 때 화면이 튀지 않게 한다 */
	UPROPERTY(Config, EditAnywhere, Category = "Night", meta = (ClampMin = "-10", ClampMax = "10"))
	float TwilightExposureMinEV100 = -5.5f;

	/** 밤 화면 전체 채도(1 = 그대로) */
	UPROPERTY(Config, EditAnywhere, Category = "Night", meta = (ClampMin = "0", ClampMax = "1"))
	float NightSaturation = 0.85f;

	/** 밤 어두운 영역 채도 — 달빛만 받는 땅 · 나무는 색이 빠지고, 불빛을 받아 밝은 곳은 색이 남는다 */
	UPROPERTY(Config, EditAnywhere, Category = "Night", meta = (ClampMin = "0", ClampMax = "1"))
	float NightShadowSaturation = 0.4f;

	/** 실내(카메라 위에 지붕 + 둘레 벽)에서는 밤 화면을 뺀다 — 등불 켠 탑 안은 밤에도 예전 그대로. 수평 트레이스 길이(cm) */
	UPROPERTY(Config, EditAnywhere, Category = "Night|Indoor", meta = (ClampMin = "100"))
	float IndoorProbeDistance = 4000.f;

	/** 수평 트레이스 방향 수 · 그중 막혀야 하는 수(나무 아래 같은 반쯤 트인 곳은 실외로) */
	UPROPERTY(Config, EditAnywhere, Category = "Night|Indoor", meta = (ClampMin = "1", ClampMax = "32"))
	int32 IndoorProbeDirections = 8;

	UPROPERTY(Config, EditAnywhere, Category = "Night|Indoor", meta = (ClampMin = "1", ClampMax = "32"))
	int32 IndoorWallsRequired = 6;

	/** 실내 판정 간격(초) · 바뀌었을 때 밤 화면을 빼고 넣는 시간(초) */
	UPROPERTY(Config, EditAnywhere, Category = "Night|Indoor", meta = (ClampMin = "0"))
	float IndoorProbeIntervalSeconds = 0.25f;

	UPROPERTY(Config, EditAnywhere, Category = "Night|Indoor", meta = (ClampMin = "0"))
	float IndoorBlendSeconds = 1.f;

	/** 「어두운 영역」으로 치는 밝기 상한(노출을 건 뒤의 선형 밝기, 중간 회색 = 0.18). 엔진 기본 0.09 */
	UPROPERTY(Config, EditAnywhere, Category = "Night", meta = (ClampMin = "0.01", ClampMax = "1"))
	float NightShadowsMax = 0.3f;

	/** 밤 화면의 국소 노출 하이라이트 대비(1 = 그대로). 모닥불 곁 땅처럼 밤에 한 곳만 아주 밝은 자리를 그 둘레만 눌러 하얗게 날아가지 않게 한다 —
	 *  장면 전체 노출(밤 하한)은 그대로라 달빛 장면의 어둡기는 바뀌지 않는다(Q298 「어두운 곳의 자동 노출」, 2026-12-02) */
	UPROPERTY(Config, EditAnywhere, Category = "Night", meta = (ClampMin = "0.1", ClampMax = "1"))
	float NightHighlightContrast = 0.6f;

	// ── 바탕 노출(Q298 「어두운 곳의 자동 노출」, 2026-12-02). AGrimSkyController 의 바탕 후처리(무한, 밤 화면 · 맵 볼륨보다 아래)가 늘 건다 —
	//    따라오는 속도는 어디서나, 노출 하한은 실내에서만. 밤 화면 · 탑 실내 볼륨이 정한 하한이 있으면 그것이 이긴다.

	/** 실내(카메라 위 지붕 + 둘레 벽 — 밤 화면이 빠지는 그 판정)의 자동 노출 하한(EV100). 불 없는 어두운 방 · 동굴을 엔진 기본(-10)처럼
	 *  끝없이 끌어올려 푸른 회색으로 만들지 않는다 — 이보다 어두운 실내는 어두운 채로. 바깥은 걸지 않는다(낮 · 노을은 엔진 그대로,
	 *  밤은 밤 화면 하한). 실내 정도(IndoorBlendSeconds 동안 옮겨 감)만큼 엔진 기본에서 이 값으로 섞는다. 탑 실내 볼륨(-1.2)은 이것보다 위 */
	UPROPERTY(Config, EditAnywhere, Category = "Exposure", meta = (ClampMin = "-10", ClampMax = "10"))
	float IndoorExposureMinEV100 = -3.f;

	/** 어두운 데서 밝은 데로 갈 때 노출이 따라오는 속도(EV/초). 엔진 기본 3 */
	UPROPERTY(Config, EditAnywhere, Category = "Exposure", meta = (ClampMin = "0.02", ClampMax = "20"))
	float ExposureSpeedUp = 3.f;

	/** 밝은 데서 어두운 데로 갈 때(불이 꺼질 때) 노출이 따라오는 속도(EV/초). 엔진 기본 1 — 느리면 불이 꺼진 뒤 몇 초 새까맣다 */
	UPROPERTY(Config, EditAnywhere, Category = "Exposure", meta = (ClampMin = "0.02", ClampMax = "20"))
	float ExposureSpeedDown = 1.f;

	// ── 먼 안개(Q392 「라」, 2026-12-04). 땅 쪽 안개는 그대로 두고 아주 먼 곳만 덜 가린다 — 해질녘 바다의 수평선이 안개에 묻히지 않게.
	//    AGrimSkyController 가 높이 안개의 최대 불투명도로 건다(화면 전용, 복제 없음).

	/** 맑은 날 높이 안개가 가리는 상한(1 = 끝까지 가림). 0.85 면 약 890 m 안쪽은 상한이 없을 때와 똑같다 */
	UPROPERTY(Config, EditAnywhere, Category = "Fog", meta = (ClampMin = "0", ClampMax = "1"))
	float ClearFogMaxOpacity = 1.f;

	/**
	 * 별이 보이는 밤에 안개가 스스로 내는 빛(맵 안개의 Fog Inscattering Luminance)에 곱하는 값. 1 = 낮과 같음.
	 * 낮에는 티가 안 나는 빛이지만 밤 노출에서는 하늘 전체를 회색 막으로 덮는다. 안개의 짙기는 안 바뀐다.
	 */
	UPROPERTY(Config, EditAnywhere, Category = "Fog", meta = (ClampMin = "0", ClampMax = "1"))
	float NightFogGlowScale = 1.f;

	/** 날씨가 더하는 안개(FogDensityAdd)가 이만큼이면 상한을 다 푼다 — 비 · 안개 낀 날에는 먼 곳이 비치지 않는다. 0 이면 날씨 안개가 조금만 있어도 푼다 */
	UPROPERTY(Config, EditAnywhere, Category = "Fog", meta = (ClampMin = "0"))
	float FogCapReleaseDensity = 0.04f;

	// ── 밤하늘(별 · 은하수 · 달 둘 · 오로라 — docs/art/night-sky.md, Q406 ~ Q417). AGrimSkyController 가 밤에만 하늘 돔을 켠다.
	//    날짜로 계산하므로 모든 머신이 같은 하늘이다(화면 전용, 복제 없음). 밝기 단위는 cd/m². Grim.Sky.Set 으로 바꾸면 바로 보인다.

	/** 재질들이 함께 읽는 환경 값. 지금은 CloudOpacity(하늘 구름 카드의 짙기 배율) 하나 */
	UPROPERTY(Config, EditAnywhere, Category = "Night Sky")
	TSoftObjectPtr<UMaterialParameterCollection> EnvironmentParameters;

	/** 맑은 밤 하늘 구름 카드의 짙기 배율(0 = 안 보임, 1 = 낮과 같음). 낮과 흐린 날씨에는 걸리지 않는다 */
	UPROPERTY(Config, EditAnywhere, Category = "Night Sky", meta = (ClampMin = "0", ClampMax = "1"))
	float ClearNightCloudOpacity = 1.f;

	/** 하늘 돔 재질(여느 밤) · 오로라가 떠 있을 때의 재질. 오로라 계산은 뒤의 것에만 들어 있어 안 뜨는 밤에는 비용이 없다. 비우면 돔을 안 만든다 */
	UPROPERTY(Config, EditAnywhere, Category = "Night Sky")
	TSoftObjectPtr<UMaterialInterface> NightSkyMaterial;

	UPROPERTY(Config, EditAnywhere, Category = "Night Sky")
	TSoftObjectPtr<UMaterialInterface> NightSkyAuroraMaterial;

	/** 하늘 돔 메시 · 반지름(cm). 맵보다 훨씬 커야 한다 */
	UPROPERTY(Config, EditAnywhere, Category = "Night Sky")
	TSoftObjectPtr<UStaticMesh> NightSkyMesh;

	UPROPERTY(Config, EditAnywhere, Category = "Night Sky", meta = (ClampMin = "100000"))
	float NightSkyRadius = 10000000.f;

	/** 밤하늘 바탕: 달빛 받은 대기 빛에 곱하는 색(1 = 엔진 하늘 그대로 — 희뿌연 파랑이라 별이 묻힌다). 땅을 비추는 하늘빛은 안 바뀐다 */
	UPROPERTY(Config, EditAnywhere, Category = "Night Sky")
	FLinearColor NightAirColor = FLinearColor(0.12f, 0.13f, 0.2f);

	/** 작은 별 · 큰 별(여느 밤) */
	UPROPERTY(Config, EditAnywhere, Category = "Night Sky", meta = (ClampMin = "0"))
	float StarLuminance = 0.45f;

	UPROPERTY(Config, EditAnywhere, Category = "Night Sky", meta = (ClampMin = "0"))
	float BrightStarLuminance = 0.6f;

	/** 은하수 밝기: 여느 밤 · 오로라가 다 켜진 때(사용자 「오로라가 뜰때는 오로라만 완전 화려하게」) */
	UPROPERTY(Config, EditAnywhere, Category = "Night Sky", meta = (ClampMin = "0"))
	float MilkyWayLuminance = 0.24f;

	UPROPERTY(Config, EditAnywhere, Category = "Night Sky", meta = (ClampMin = "0"))
	float AuroraNightMilkyWayLuminance = 0.006f;

	/** 오로라가 다 켜진 때 작은 별 · 큰 별 */
	UPROPERTY(Config, EditAnywhere, Category = "Night Sky", meta = (ClampMin = "0"))
	float AuroraNightStarLuminance = 0.24f;

	UPROPERTY(Config, EditAnywhere, Category = "Night Sky", meta = (ClampMin = "0"))
	float AuroraNightBrightStarLuminance = 0.4f;

	/** 해넘이 때 별 · 은하수가 돌아 있는 정도(바퀴) — 밤중에 은하수가 하늘 어디로 오나 */
	UPROPERTY(Config, EditAnywhere, Category = "Night Sky")
	float SkyTurnOffset = -0.07f;

	/** 큰 달 지름(도). 진짜 달은 0.53 — 4 배(Q408) */
	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Moon", meta = (ClampMin = "0.1", ClampMax = "20"))
	float MoonAngularDiameterDegrees = 2.1f;

	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Moon")
	FGrimMoonLook MoonLook;

	/** 작은 붉은 달(Q410) — 큰 달과 같은 곳에서 떠서 더 기운 길을 뒤따른다 */
	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Moon", meta = (ClampMin = "0", ClampMax = "20"))
	float SecondMoonAngularDiameterDegrees = 1.4f;

	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Moon")
	FGrimMoonLook SecondMoonLook;

	/** 작은 달의 길: 기울기(도) · 큰 달보다 늦는 각(도) · 밤마다 달라지는 폭(도)과 주기(밤) */
	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Moon")
	float SecondMoonTiltDegrees = 40.f;

	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Moon")
	float SecondMoonLagDegrees = 35.f;

	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Moon")
	float SecondMoonLagSwingDegrees = 12.f;

	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Moon", meta = (ClampMin = "1"))
	float SecondMoonSwingNights = 11.f;

	/** 오로라 밝기(오로라가 다 켜진 때) · 색 넷(아래 → 꼭대기) · 흐르는 빠르기 */
	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Aurora", meta = (ClampMin = "0"))
	float AuroraLuminance = 0.3f;

	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Aurora")
	FLinearColor AuroraLowColor = FLinearColor(0.04f, 1.f, 0.36f);

	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Aurora")
	FLinearColor AuroraMidColor = FLinearColor(0.03f, 0.78f, 0.8f);

	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Aurora")
	FLinearColor AuroraHighColor = FLinearColor(0.38f, 0.2f, 1.f);

	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Aurora")
	FLinearColor AuroraTopColor = FLinearColor(1.f, 0.2f, 0.62f);

	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Aurora", meta = (ClampMin = "0"))
	float AuroraSpeed = 0.01f;

	/** 어느 밤에 뜨는지를 통째로 미는 값(0 ~ 1) */
	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Aurora", meta = (ClampMin = "0", ClampMax = "1"))
	float AuroraNightOffset = 0.8f;

	/** 밤의 진행(해넘이 0 ~ 해돋이 1) 중 켜지기 시작하는 때 · 다 꺼지는 때 · 켜지고 꺼지는 데 걸리는 몫 */
	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Aurora", meta = (ClampMin = "0", ClampMax = "1"))
	float AuroraStart = 0.06f;

	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Aurora", meta = (ClampMin = "0", ClampMax = "1"))
	float AuroraEnd = 0.94f;

	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Aurora", meta = (ClampMin = "0.01", ClampMax = "0.5"))
	float AuroraFade = 0.08f;

	/** 지역마다 다른 하늘: 표에 없는 곳은 DefaultSkyLook. 걸어서 넘어가면 SkyLookBlendSeconds 동안 옮겨 간다 */
	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Places")
	FGrimSkyLook DefaultSkyLook;

	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Places")
	TArray<FGrimSkyLook> SkyLooks;

	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Places", meta = (ClampMin = "0"))
	float SkyLookBlendSeconds = 30.f;

	/** 어느 곳에 서 있는지 보는 간격(초) */
	UPROPERTY(Config, EditAnywhere, Category = "Night Sky|Places", meta = (ClampMin = "0"))
	float SkyLookPollSeconds = 1.f;

	/** 큰 구역 줄 → 기후 지역 줄 → 기본 */
	const FGrimSkyLook& FindSkyLook(FName Zone, FName ClimateRegion) const
	{
		for (const FName Place : { Zone, ClimateRegion })
		{
			const FGrimSkyLook* Found = Place.IsNone() ? nullptr : SkyLooks.FindByPredicate([Place](const FGrimSkyLook& Look) { return Look.Place == Place; });
			if (Found)
			{
				return *Found;
			}
		}
		return DefaultSkyLook;
	}
};
