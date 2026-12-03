#include "Interaction/GrimElementalObject.h"
#include "Interaction/GrimElementalStateComponent.h"
#include "Interaction/GrimInteractionTags.h"
#include "Core/GrimGameplayTags.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "HAL/IConsoleManager.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	// 맵에 놓인 사물을 DORM_Initial 로 — 상태가 맵 그대로인 동안 서버 복제 목록에서 빠진다(docs/systems/performance.md 규칙 18).
	// 0 이면 예전 동작(DORM_DormantAll — 클라이언트에게 한 번 관련돼야 휴면 목록으로 빠져 멀리 있는 것은 늘 「활성」). 전후 측정용,
	// 맵을 읽기 전에 정해야 하므로 명령줄 -dpcvars=Grim.Net.StartupDormancy=0 으로 준다.
	TAutoConsoleVariable<bool> CVarStartupDormancy(
		TEXT("Grim.Net.StartupDormancy"), true,
		TEXT("맵에 놓인 원소 사물(반응 소품 · 양초 등)을 바뀌기 전까지 복제 목록에서 뺀다(DORM_Initial). 0 = 예전 DORM_DormantAll"));

	UStaticMesh* FindBasicShape(const TCHAR* Path)
	{
		ConstructorHelpers::FObjectFinder<UStaticMesh> Finder(Path);
		return Finder.Succeeded() ? Finder.Object : nullptr;
	}
}

AGrimElementalObject::AGrimElementalObject()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	SetNetDormancy(DORM_DormantAll);

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	BodyMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BodyMesh"));
	BodyMesh->SetupAttachment(Root);

	FlameMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("FlameMesh"));
	FlameMesh->SetupAttachment(Root);
	FlameMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	FlameMesh->SetCastShadow(false);
	FlameMesh->SetHiddenInGame(true);
	// 불꽃 = 판 한 장 + 불꽃 재질(Scripts/Interaction/make_flame_material.py) — 재질이 판을 카메라 쪽으로 세우고 컴포넌트 크기만큼 펼친다
	static UStaticMesh* const PlaneMesh = FindBasicShape(TEXT("/Engine/BasicShapes/Plane.Plane"));
	FlameMesh->SetStaticMesh(PlaneMesh);
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> FlameMaterialFinder(TEXT("/Game/Grimoire/Environment/FX/M_Grim_Flame.M_Grim_Flame"));
	FlameMesh->SetMaterial(0, FlameMaterialFinder.Object);
	FlameMesh->SetBoundsScale(4.f);	// 눕힌 판의 경계로는 세운 불꽃이 화면 끝에서 사라진다

	FlameLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("FlameLight"));
	FlameLight->SetupAttachment(Root);
	FlameLight->SetIntensityUnits(ELightUnits::Candelas);
	FlameLight->SetIntensity(0.f);
	FlameLight->SetLightColor(FLinearColor(1.f, 0.6f, 0.25f));
	FlameLight->SetVisibility(false);

	ElementalState = CreateDefaultSubobject<UGrimElementalStateComponent>(TEXT("ElementalState"));
}

void AGrimElementalObject::BeginPlay()
{
	// 컴포넌트 BeginPlay(초기 상태) 전에 묶어야 처음 상태도 연출된다.
	// 스트리밍으로 같은 액터의 BeginPlay 가 다시 불리면 이미 묶여 있다 — AddUnique(AddDynamic 은 이중 바인딩 ensure)
	ElementalState->OnStateChanged.AddUniqueDynamic(this, &AGrimElementalObject::HandleElementalStateChanged);

	// 불빛 반경 · 색은 설정값(Config — DefaultGame.ini 종류별 절, 생성자 값이 기본)으로. 세기는 상태가 바뀔 때 LightCandelaPerIntensity 로.
	FlameLight->SetAttenuationRadius(LightAttenuationRadius);
	FlameLight->SetLightColor(LightColor);

	// 맵에 놓인 것은 클라이언트도 맵에서 같은 모습으로 읽는다 — 바뀌기 전까지 보낼 것이 없다.
	// 처음 상태(InitialStates)가 있으면 아래 컴포넌트 BeginPlay 가 바꾸기 전에 FlushNetDormancy 를 불러 DORM_DormantAll 로 돌아가 복제된다.
	// 그 뒤 모든 변경도 같은 길(HandlePreStateChange · 반응 소품의 줍기 · 날림 · 세이브)로 먼저 깨운다.
	if (HasAuthority() && IsNetStartupActor() && NetDormancy == DORM_DormantAll && CVarStartupDormancy.GetValueOnGameThread())
	{
		NetDormancy = DORM_Initial;
	}

	if (GetNetMode() != NM_DedicatedServer)
	{
		BodyMaterial = BodyMesh->CreateDynamicMaterialInstance(0);
		FlameMaterial = FlameMesh->CreateDynamicMaterialInstance(0);
		if (FlameMaterial)
		{
			FlameMaterial->SetVectorParameterValue(ColorParameterName, FlameColor);
			// 넓은 불(모닥불 · 마른 풀)은 모닥불 꼴
			FlameMaterial->SetScalarParameterValue(TEXT("Wide"), FlameScaleAtOne.X >= WideFlameWidth ? 1.f : 0.f);
		}
	}

	Super::BeginPlay();
	RefreshElementalVisuals();
}

FVector AGrimElementalObject::GetTargetPoint() const
{
	const FBoxSphereBounds Bounds = BodyMesh->Bounds;
	return Bounds.Origin + FVector(0.f, 0.f, Bounds.BoxExtent.Z * TargetPointHeightRatio);
}

void AGrimElementalObject::HandleElementalStateChanged(UGrimElementalStateComponent* Component, FGameplayTag StateTag, float OldIntensity, float NewIntensity)
{
	RefreshElementalVisuals();
}

void AGrimElementalObject::RefreshElementalVisuals()
{
	if (GetNetMode() == NM_DedicatedServer)
	{
		return;
	}

	const float Burning = ElementalState->GetStateIntensity(GrimTags::State_Burning);
	const bool bBurning = Burning > 0.f;
	FlameMesh->SetHiddenInGame(!bBurning);
	FlameLight->SetVisibility(bBurning);
	FlameLight->SetIntensity(Burning * LightCandelaPerIntensity);
	if (bBurning)
	{
		FlameMesh->SetRelativeScale3D(FlameScaleAtOne * FMath::Sqrt(Burning));
	}

	if (BodyMaterial)
	{
		FLinearColor Color = BodyColor;
		if (ElementalState->HasState(GrimInteractionTags::State_Charred))
		{
			Color = CharredColor;
		}
		const float Wet = ElementalState->GetStateIntensity(GrimTags::State_Wet);
		Color = FLinearColor::LerpUsingHSV(Color, WetColor, FMath::Clamp(Wet / WetIntensityForFullColor, 0.f, 1.f));
		BodyMaterial->SetVectorParameterValue(ColorParameterName, Color);
		BodyMaterial->SetScalarParameterValue(TEXT("Glow"), FMath::Min(Burning, 1.f));	// 양초(M_Grim_Wax)만 쓴다
	}
}

// ---------------------------------------------------------------------------

AGrimCandle::AGrimCandle()
{
	static UStaticMesh* const CylinderMesh = FindBasicShape(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	BodyMesh->SetStaticMesh(CylinderMesh);
	// 기본 도형은 100cm, 가운데가 원점 → 지름 6cm · 높이 20cm 양초가 바닥에 서도록 올린다.
	BodyMesh->SetRelativeScale3D(FVector(0.06f, 0.06f, 0.2f));
	// 밀랍: 불이 켜지면 위쪽이 비쳐 밝다(빛이 바로 위라 옆면은 직접 빛을 못 받는다)
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> WaxMaterialFinder(TEXT("/Game/Grimoire/Environment/FX/M_Grim_Wax.M_Grim_Wax"));
	BodyMesh->SetMaterial(0, WaxMaterialFinder.Object);
	BodyMesh->SetRelativeLocation(FVector(0.f, 0.f, 10.f));

	FlameMesh->SetRelativeLocation(FVector(0.f, 0.f, 24.f));
	FlameScaleAtOne = FVector(0.03f, 0.03f, 0.07f);

	FlameLight->SetRelativeLocation(FVector(0.f, 0.f, 30.f));
	LightAttenuationRadius = 500.f;
	LightCandelaPerIntensity = 15.f;

	BodyColor = FLinearColor(0.95f, 0.92f, 0.8f);
	ElementalState->Material.AddTag(GrimInteractionTags::Material_Flammable);
}

AGrimCampfire::AGrimCampfire()
{
	static UStaticMesh* const CylinderMesh = FindBasicShape(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	BodyMesh->SetStaticMesh(CylinderMesh);
	// 장작 더미: 지름 80cm · 높이 15cm
	BodyMesh->SetRelativeScale3D(FVector(0.8f, 0.8f, 0.15f));
	BodyMesh->SetRelativeLocation(FVector(0.f, 0.f, 7.5f));

	FlameMesh->SetRelativeLocation(FVector(0.f, 0.f, 45.f));
	FlameScaleAtOne = FVector(0.4f, 0.4f, 0.6f);

	FlameLight->SetRelativeLocation(FVector(0.f, 0.f, 150.f));	// 불꽃 위 — 낮으면 화로 그릇 · 둘레 돌이 하얗게 탄다
	LightAttenuationRadius = 1500.f;
	LightCandelaPerIntensity = 120.f;

	BodyColor = FLinearColor(0.3f, 0.18f, 0.08f);
	ElementalState->Material.AddTag(GrimInteractionTags::Material_Flammable);
}

AGrimDryGrass::AGrimDryGrass()
{
	static UStaticMesh* const CubeMesh = FindBasicShape(TEXT("/Engine/BasicShapes/Cube.Cube"));
	BodyMesh->SetStaticMesh(CubeMesh);
	// 1m × 1m × 10cm 풀 덤불. 막지 않고 겹치기만 한다(전파 쿼리 · 마법 판정은 받는다).
	BodyMesh->SetRelativeScale3D(FVector(1.f, 1.f, 0.1f));
	BodyMesh->SetRelativeLocation(FVector(0.f, 0.f, 5.f));
	BodyMesh->SetCollisionProfileName(UCollisionProfile::BlockAllDynamic_ProfileName);
	BodyMesh->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);

	FlameMesh->SetRelativeLocation(FVector(0.f, 0.f, 30.f));
	FlameScaleAtOne = FVector(0.6f, 0.6f, 0.4f);

	FlameLight->SetRelativeLocation(FVector(0.f, 0.f, 50.f));
	LightAttenuationRadius = 800.f;
	LightCandelaPerIntensity = 60.f;

	BodyColor = FLinearColor(0.75f, 0.65f, 0.3f);
	ElementalState->Material.AddTag(GrimInteractionTags::Material_Flammable);
	ElementalState->Material.AddTag(GrimInteractionTags::Material_Consumable);
}
