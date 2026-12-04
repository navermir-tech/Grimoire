#include "Environment/GrimNightSkyDome.h"
#include "Environment/GrimEnvironmentSettings.h"
#include "Environment/GrimNightSkyMath.h"
#include "Environment/GrimTimeOfDayMath.h"
#include "Environment/GrimWeatherSubsystem.h"
#include "World/GrimZoneSubsystem.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/UObjectIterator.h"

namespace GrimNightSkyDomeLocal
{
	int32 GAuroraOverride = -1;
	int32 GNightOverride = -1;
	int32 GDomeOn = 1;

#if !UE_BUILD_SHIPPING
	FAutoConsoleVariableRef CVarAurora(TEXT("Grim.Sky.Aurora"), GAuroraOverride,
		TEXT("오로라(내 화면만): -1 = 밤 · 구역대로, 0 = 끔, 1 = 밤이면 늘 켬"), ECVF_Cheat);
	FAutoConsoleVariableRef CVarNight(TEXT("Grim.Sky.Night"), GNightOverride,
		TEXT("몇 번째 밤의 하늘로 볼까(내 화면만, 달 모양 · 오로라): -1 = 지금 날짜"), ECVF_Cheat);

	FAutoConsoleVariableRef CVarDome(TEXT("Grim.Sky.Dome"), GDomeOn,
		TEXT("밤하늘 돔(내 화면만): 1 = 밤에 켬, 0 = 끔(비용 · 밝기를 견줄 때)"), ECVF_Cheat);

	FAutoConsoleCommandWithWorld StatusCommand(TEXT("Grim.Sky.Status"), TEXT("지금 밤하늘(몇 번째 밤 · 달 모양 · 오로라)을 로그에 찍는다"),
		FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
		{
			for (TObjectIterator<UGrimNightSkyDome> It; It; ++It)
			{
				if (It->GetWorld() == World && It->IsRegistered())
				{
					UE_LOG(LogGrimEnvironment, Display, TEXT("[Grim.Sky.Status] %s"), *It->GetStatusText());
				}
			}
		}));
#endif

	/** 이보다 옅으면 안 그린다(돔이 켜져 있는 동안 엔진이 하늘을 안 그리므로 완전히 꺼지는 순간이 안 보여야 한다) */
	constexpr float VisibleThreshold = 0.002f;

	FLinearColor ToColor(const FVector& Direction)
	{
		return FLinearColor(Direction.X, Direction.Y, Direction.Z, 0.f);
	}

	void SetMoon(UMaterialInstanceDynamic* Material, const TCHAR* Prefix, const FGrimMoonLook& Look, const FVector& Direction, float Degrees, float Phase, float Amount)
	{
		auto Name = [Prefix](const TCHAR* Suffix) { return FName(*(FString(Prefix) + Suffix)); };
		Material->SetVectorParameterValue(Name(TEXT("Direction")), ToColor(Direction));
		Material->SetVectorParameterValue(Name(TEXT("Color")), Look.Color * (Look.Luminance * Amount));
		Material->SetVectorParameterValue(Name(TEXT("HaloColor")), Look.HaloColor * (Look.Halo * FGrimNightSkyMath::GetMoonFullness(Phase) * Amount));
		Material->SetScalarParameterValue(Name(TEXT("Radius")), FMath::DegreesToRadians(Degrees * 0.5f));
		Material->SetScalarParameterValue(Name(TEXT("Phase")), Phase);
	}
}

UGrimNightSkyDome::UGrimNightSkyDome()
{
	SetMobility(EComponentMobility::Movable);
	SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SetGenerateOverlapEvents(false);
	SetCanEverAffectNavigation(false);
	SetUsingAbsoluteLocation(true);
	SetUsingAbsoluteRotation(true);
	SetUsingAbsoluteScale(true);
	SetVisibility(false);
	CastShadow = false;
	bAffectDynamicIndirectLighting = false;
	bAffectDistanceFieldLighting = false;
	bReceivesDecals = false;
}

void UGrimNightSkyDome::LoadAssets()
{
	const UGrimEnvironmentSettings* Settings = GetDefault<UGrimEnvironmentSettings>();
	UStaticMesh* Mesh = Settings->NightSkyMesh.LoadSynchronous();
	UMaterialInterface* Night = Settings->NightSkyMaterial.LoadSynchronous();
	if (!Mesh || !Night)
	{
		return;
	}
	SetStaticMesh(Mesh);
	SetWorldScale3D(FVector(Settings->NightSkyRadius / FMath::Max(Mesh->GetBounds().BoxExtent.GetMax(), 1.0)));
	NightMaterial = UMaterialInstanceDynamic::Create(Night, this);
	if (UMaterialInterface* WithAurora = Settings->NightSkyAuroraMaterial.LoadSynchronous())
	{
		AuroraMaterial = UMaterialInstanceDynamic::Create(WithAurora, this);
		// 셰이더 준비(PSO)를 미리 걸어 둔다 — 첫 오로라 밤에 끊기지 않게
		SetMaterial(0, AuroraMaterial);
	}
	SetMaterial(0, NightMaterial);
}

void UGrimNightSkyDome::UpdatePlace(const FGrimNightSkyFrame& Frame, bool bSnap)
{
	const UGrimEnvironmentSettings* Settings = GetDefault<UGrimEnvironmentSettings>();
	PollRemaining -= Frame.DeltaSeconds;
	if (bSnap || PollRemaining <= 0.f)
	{
		PollRemaining = Settings->SkyLookPollSeconds;
		const UGrimZoneSubsystem* Zones = GetWorld()->GetSubsystem<UGrimZoneSubsystem>();
		const UGrimWeatherSubsystem* Weather = GetWorld()->GetSubsystem<UGrimWeatherSubsystem>();
		PlaceZone = Zones ? Zones->FindZonesAt(Frame.ViewLocation).Region : NAME_None;
		PlaceRegion = Weather ? Weather->GetRegionAt(Frame.ViewLocation) : NAME_None;
	}

	const FGrimSkyLook& Look = Settings->FindSkyLook(PlaceZone, PlaceRegion);
	const float AuroraTarget = FGrimNightSkyMath::IsAuroraNight(NightNumber, Look.AuroraChance, Settings->AuroraNightOffset) ? Look.AuroraScale : 0.f;
	const float Rate = 1.f / FMath::Max(Settings->SkyLookBlendSeconds, KINDA_SMALL_NUMBER);
	auto Approach = [&](float& Value, float Target)
	{
		Value = bSnap ? Target : FMath::FInterpConstantTo(Value, Target, Frame.DeltaSeconds, Rate);
	};
	Approach(StarScale, Look.StarScale);
	Approach(MilkyWayScale, Look.MilkyWayScale);
	Approach(PlaceAurora, AuroraTarget);
}

void UGrimNightSkyDome::UpdateSky(const FGrimNightSkyFrame& Frame)
{
	using namespace GrimNightSkyDomeLocal;
	const UGrimEnvironmentSettings* Settings = GetDefault<UGrimEnvironmentSettings>();
	const float Amount = FMath::Clamp(Frame.NightBlend, 0.f, 1.f) * FMath::Clamp(Frame.StarVisibility, 0.f, 1.f);
	const bool bShow = NightMaterial && GDomeOn != 0 && Amount > VisibleThreshold;

	const float TimeOfDay = FGrimTimeOfDayMath::GetTimeOfDay(Frame.TotalDays);
	const float Progress = FGrimNightSkyMath::GetNightProgress(TimeOfDay, Frame.DayRatio);
	const int32 NewNight = GNightOverride >= 0 ? GNightOverride : FGrimNightSkyMath::GetNightNumber(Frame.TotalDays);
	// 하늘이 막 나타났거나 날짜를 건너뛰었으면 선 곳의 하늘로 바로 맞춘다
	const bool bSnap = !GetVisibleFlag() || NewNight != NightNumber;
	NightNumber = NewNight;
	MoonPhase = FGrimNightSkyMath::GetMoonPhase(NightNumber, Settings->MoonLook.PhaseNights, Settings->MoonLook.PhaseOffset);
	SecondMoonPhase = FGrimNightSkyMath::GetMoonPhase(NightNumber, Settings->SecondMoonLook.PhaseNights, Settings->SecondMoonLook.PhaseOffset);
	SecondMoonDirection = FGrimNightSkyMath::GetSecondMoonDirection(Frame.East, NightNumber, Progress, Settings->SecondMoonTiltDegrees,
		Settings->SecondMoonLagDegrees, Settings->SecondMoonLagSwingDegrees, Settings->SecondMoonSwingNights);
	SkyTurn = FGrimNightSkyMath::GetSkyTurn(FGrimTimeOfDayMath::GetSunAngleDegrees(TimeOfDay, Frame.DayRatio), Settings->SkyTurnOffset);

	SetVisibility(bShow);
	if (!bShow)
	{
		Aurora = 0.f;
		return;
	}

	UpdatePlace(Frame, bSnap);
	Aurora = GAuroraOverride >= 0
		? (GAuroraOverride > 0 ? 1.f : 0.f)
		: PlaceAurora * FGrimNightSkyMath::GetAuroraEnvelope(Progress, Settings->AuroraStart, Settings->AuroraEnd, Settings->AuroraFade);

	// 오로라가 없으면 오로라 계산이 아예 없는 재질을 쓴다(비용 0)
	const bool bAurora = AuroraMaterial && Aurora * Amount > VisibleThreshold;
	UMaterialInstanceDynamic* Material = bAurora ? AuroraMaterial : NightMaterial;
	if (GetMaterial(0) != Material)
	{
		SetMaterial(0, Material);
	}

	// 오로라가 켜질수록 은하수 · 별은 물러난다
	const float Back = FMath::Clamp(bAurora ? Aurora : 0.f, 0.f, 1.f);
	const float Stars = StarScale * Amount;
	Material->SetVectorParameterValue(TEXT("SkyEast"), ToColor(Frame.East));
	Material->SetVectorParameterValue(TEXT("SkyUp"), ToColor(Frame.Up));
	Material->SetScalarParameterValue(TEXT("SkyTurn"), SkyTurn);
	Material->SetVectorParameterValue(TEXT("AirColor"), FMath::Lerp(FLinearColor::White, Settings->NightAirColor, Amount));
	Material->SetScalarParameterValue(TEXT("Stars"), FMath::Lerp(Settings->StarLuminance, Settings->AuroraNightStarLuminance, Back) * Stars);
	Material->SetScalarParameterValue(TEXT("BrightStars"), FMath::Lerp(Settings->BrightStarLuminance, Settings->AuroraNightBrightStarLuminance, Back) * Stars);
	Material->SetScalarParameterValue(TEXT("MilkyWay"),
		FMath::Lerp(Settings->MilkyWayLuminance, Settings->AuroraNightMilkyWayLuminance, Back) * MilkyWayScale * Amount);
	SetMoon(Material, TEXT("Moon"), Settings->MoonLook, Frame.MoonDirection, Settings->MoonAngularDiameterDegrees, MoonPhase, Amount);
	SetMoon(Material, TEXT("SecondMoon"), Settings->SecondMoonLook, SecondMoonDirection, Settings->SecondMoonAngularDiameterDegrees, SecondMoonPhase, Amount);
	if (bAurora)
	{
		const float Luminance = Settings->AuroraLuminance * Aurora * Amount;
		Material->SetVectorParameterValue(TEXT("AuroraLow"), Settings->AuroraLowColor * Luminance);
		Material->SetVectorParameterValue(TEXT("AuroraMid"), Settings->AuroraMidColor * Luminance);
		Material->SetVectorParameterValue(TEXT("AuroraHigh"), Settings->AuroraHighColor * Luminance);
		Material->SetVectorParameterValue(TEXT("AuroraTop"), Settings->AuroraTopColor * Luminance);
		Material->SetScalarParameterValue(TEXT("AuroraSpeed"), Settings->AuroraSpeed);
	}
}

FString UGrimNightSkyDome::GetStatusText() const
{
	return FString::Printf(TEXT("night=%d moon=%.3f second=%.3f secondZ=%.2f turn=%.3f aurora=%.2f place=%s/%s stars=%.2f milky=%.2f visible=%d material=%s"),
		NightNumber, MoonPhase, SecondMoonPhase, SecondMoonDirection.Z, SkyTurn, Aurora, *PlaceZone.ToString(), *PlaceRegion.ToString(),
		StarScale, MilkyWayScale, IsVisible() ? 1 : 0, GetMaterial(0) == AuroraMaterial && AuroraMaterial ? TEXT("aurora") : TEXT("night"));
}
