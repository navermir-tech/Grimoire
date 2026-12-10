#include "World/Dungeon/GrimDungeonSky.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "Environment/GrimEnvironmentSettings.h"
#include "Environment/GrimSkyController.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace GrimDungeonSkyLocal
{
	const TCHAR* DefaultDomeMaterial = TEXT("/Game/Grimoire/Environment/Sky/MI_Sky_NightAurora.MI_Sky_NightAurora");

	FLinearColor ToColor(const FVector& Direction)
	{
		return FLinearColor(Direction.X, Direction.Y, Direction.Z, 0.f);
	}

	/** 이 컴퓨터에서 조종하는 사람이 던전 안에 있나 */
	bool IsLocalViewerInside(const UWorld* World)
	{
		for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
		{
			const APlayerController* Player = It->Get();
			if (Player && Player->IsLocalController() && Player->GetPawn() && UGrimDungeonSubsystem::IsInDungeon(Player->GetPawn()))
			{
				return true;
			}
		}
		return false;
	}
}

AGrimDungeonSky::AGrimDungeonSky()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = false;
	// 평소에는 숨어 있다 — 이 컴퓨터의 사람이 던전에 들어가면 켠다
	SetActorHiddenInGame(true);
	DomeMaterial = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(GrimDungeonSkyLocal::DefaultDomeMaterial));

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	Sun = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Sun"));
	Sun->SetupAttachment(Root);
	Sun->SetMobility(EComponentMobility::Movable);
	Sun->SetUsingAbsoluteRotation(true);
	Sun->SetAtmosphereSunLight(false);

	SkyLight = CreateDefaultSubobject<USkyLightComponent>(TEXT("SkyLight"));
	SkyLight->SetupAttachment(Root);
	SkyLight->SetMobility(EComponentMobility::Movable);
	SkyLight->SourceType = ESkyLightSourceType::SLS_CapturedScene;
	SkyLight->bLowerHemisphereIsBlack = true;

	Fog = CreateDefaultSubobject<UExponentialHeightFogComponent>(TEXT("Fog"));
	Fog->SetupAttachment(Root);
	Fog->SetMobility(EComponentMobility::Movable);

	Dome = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Dome"));
	Dome->SetupAttachment(Root);
	Dome->SetMobility(EComponentMobility::Movable);
	Dome->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Dome->SetGenerateOverlapEvents(false);
	Dome->SetCanEverAffectNavigation(false);
	Dome->CastShadow = false;
	Dome->bAffectDynamicIndirectLighting = false;
	Dome->bAffectDistanceFieldLighting = false;
	Dome->bReceivesDecals = false;
	Dome->SetUsingAbsoluteRotation(true);

	PostProcess = CreateDefaultSubobject<UPostProcessComponent>(TEXT("PostProcess"));
	PostProcess->SetupAttachment(Root);
	PostProcess->bUnbound = true;
	// 바깥 하늘의 노출보다 앞선다
	PostProcess->Priority = 10.f;
	PostProcess->bEnabled = false;
}

void AGrimDungeonSky::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	ApplyLook();
}

void AGrimDungeonSky::BeginPlay()
{
	Super::BeginPlay();
	ApplyLook();
	// 이미 안에 있는 사람의 컴퓨터에서 레벨이 늦게 떴으면 바로 켠다(보통은 입장할 때 표가 켠다)
	SetShown(GrimDungeonSkyLocal::IsLocalViewerInside(GetWorld()));
}

void AGrimDungeonSky::ApplyLook()
{
	Sun->SetWorldRotation(FRotator(-SunElevation, SunYaw + 180.f, 0.f));
	Sun->SetIntensity(SunIntensity);
	Sun->SetLightColor(SunColor);
	Sun->SetCastShadows(bSunShadows);
	Sun->SetVisibility(SunIntensity > 0.f);

	SkyLight->SetIntensity(SkyLightIntensity);
	SkyLight->SetLightColor(SkyLightColor);
	SkyLight->SetLowerHemisphereColor(LowerHemisphereColor);

	Fog->SetRelativeLocation(FVector(0.0, 0.0, FogHeightOffset));
	Fog->SetFogDensity(FogDensity);
	Fog->SetFogHeightFalloff(FogHeightFalloff);
	Fog->SetFogInscatteringColor(FogColor);
	Fog->SetStartDistance(FogStartDistance);

	const UGrimEnvironmentSettings* Settings = GetDefault<UGrimEnvironmentSettings>();
	UStaticMesh* Mesh = Settings->NightSkyMesh.LoadSynchronous();
	if (Mesh && Dome->GetStaticMesh() != Mesh)
	{
		Dome->SetStaticMesh(Mesh);
	}
	if (Mesh)
	{
		Dome->SetRelativeScale3D(FVector(DomeRadius / FMath::Max(Mesh->GetBounds().BoxExtent.GetMax(), 1.0)));
	}
	UMaterialInterface* Material = DomeMaterial.LoadSynchronous();
	if (Material && (!DomeMID || DomeMID->Parent != Material))
	{
		DomeMID = UMaterialInstanceDynamic::Create(Material, this);
		Dome->SetMaterial(0, DomeMID);
	}
	ApplyDomeLook();

	PostProcess->Settings.bOverride_AutoExposureBias = true;
	PostProcess->Settings.AutoExposureBias = ExposureBias;
}

void AGrimDungeonSky::ApplyDomeLook()
{
	using namespace GrimDungeonSkyLocal;
	if (!DomeMID)
	{
		return;
	}
	const UGrimEnvironmentSettings* Settings = GetDefault<UGrimEnvironmentSettings>();
	// 하늘은 해와 같은 축으로 — 해가 뜨는 쪽이 동쪽
	const FVector East = FRotator(0.f, SunYaw, 0.f).Vector();
	DomeMID->SetVectorParameterValue(TEXT("SkyEast"), ToColor(East));
	DomeMID->SetVectorParameterValue(TEXT("SkyUp"), ToColor(FVector::UpVector));
	DomeMID->SetScalarParameterValue(TEXT("SkyTurn"), 0.f);
	DomeMID->SetVectorParameterValue(TEXT("AirColor"), AirColor);
	DomeMID->SetScalarParameterValue(TEXT("Stars"), Settings->AuroraNightStarLuminance * Stars);
	DomeMID->SetScalarParameterValue(TEXT("BrightStars"), Settings->AuroraNightBrightStarLuminance * Stars);
	DomeMID->SetScalarParameterValue(TEXT("MilkyWay"), Settings->MilkyWayLuminance * Stars);
	// 달은 없다(바깥 하늘의 달과 겹쳐 보이지 않게)
	for (const TCHAR* Moon : { TEXT("Moon"), TEXT("SecondMoon") })
	{
		DomeMID->SetVectorParameterValue(FName(*(FString(Moon) + TEXT("Color"))), FLinearColor::Black);
		DomeMID->SetVectorParameterValue(FName(*(FString(Moon) + TEXT("HaloColor"))), FLinearColor::Black);
		DomeMID->SetVectorParameterValue(FName(*(FString(Moon) + TEXT("Direction"))), ToColor(FVector::DownVector));
	}
	const float Luminance = Settings->AuroraLuminance * Aurora;
	DomeMID->SetVectorParameterValue(TEXT("AuroraLow"), Settings->AuroraLowColor * Luminance);
	DomeMID->SetVectorParameterValue(TEXT("AuroraMid"), Settings->AuroraMidColor * Luminance);
	DomeMID->SetVectorParameterValue(TEXT("AuroraHigh"), Settings->AuroraHighColor * Luminance);
	DomeMID->SetVectorParameterValue(TEXT("AuroraTop"), Settings->AuroraTopColor * Luminance);
	DomeMID->SetScalarParameterValue(TEXT("AuroraSpeed"), Settings->AuroraSpeed);
}

void AGrimDungeonSky::SetShown(bool bShow)
{
	const bool bChanged = bShown != bShow;
	bShown = bShow;
	SetActorHiddenInGame(!bShow);
	PostProcess->bEnabled = bShow;
	if (bShow && bChanged)
	{
		// 숨어 있는 동안에는 하늘을 못 담았다 — 켜질 때 돔 · 주변을 다시 담는다
		SkyLight->RecaptureSky();
	}
}

void AGrimDungeonSky::SetLocalInside(UWorld* World, bool bInside)
{
	if (!World)
	{
		return;
	}
	for (TActorIterator<AGrimSkyController> It(World); It; ++It)
	{
		It->SetActorHiddenInGame(bInside);
	}
	for (TActorIterator<AGrimDungeonSky> It(World); It; ++It)
	{
		It->SetShown(bInside);
	}
}
