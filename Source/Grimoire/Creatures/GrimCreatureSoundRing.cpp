#include "Creatures/GrimCreatureSoundRing.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/App.h"

AGrimCreatureSoundRing::AGrimCreatureSoundRing()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
	bReplicates = false;
	SetCanBeDamaged(false);
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

AGrimCreatureSoundRing* AGrimCreatureSoundRing::Spawn(UWorld* World, const FVector& Center, float InRadius, const FLinearColor& Color, float InSeconds, int32 Dots, float InHeight)
{
	if (!World || World->GetNetMode() == NM_DedicatedServer || !FApp::CanEverRender() || InRadius <= 0.f)
	{
		return nullptr;
	}
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;
	AGrimCreatureSoundRing* Ring = World->SpawnActor<AGrimCreatureSoundRing>(Center, FRotator::ZeroRotator, Params);
	if (Ring)
	{
		Ring->Build(InRadius, Color, InSeconds, Dots, InHeight);
	}
	return Ring;
}

void AGrimCreatureSoundRing::Build(float InRadius, const FLinearColor& Color, float InSeconds, int32 Dots, float InHeight)
{
	Radius = InRadius;
	Seconds = FMath::Max(0.1f, InSeconds);
	Height = InHeight;
	UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (!Sphere)
	{
		return;
	}
	// 엔진 구의 슬롯 재질은 DefaultMaterial(색 없음)로 풀릴 수 있다 — 색을 받는 BasicShapeMaterial 로
	UMaterialInterface* ShapeMaterial = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	const int32 Count = FMath::Clamp(Dots, 4, 64);
	for (int32 i = 0; i < Count; ++i)
	{
		UStaticMeshComponent* Dot = NewObject<UStaticMeshComponent>(this);
		Dot->SetupAttachment(RootComponent);
		Dot->SetStaticMesh(Sphere);
		Dot->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Dot->SetGenerateOverlapEvents(false);
		Dot->SetCastShadow(false);
		Dot->SetCanEverAffectNavigation(false);
		Dot->SetRelativeScale3D(FVector(0.12f));
		Dot->RegisterComponent();
		if (UMaterialInstanceDynamic* Material = UMaterialInstanceDynamic::Create(ShapeMaterial ? ShapeMaterial : Dot->GetMaterial(0), this))
		{
			Material->SetVectorParameterValue(TEXT("Color"), Color);
			Dot->SetMaterial(0, Material);
		}
		DotMeshes.Add(Dot);
	}
	Tick(0.f);
}

void AGrimCreatureSoundRing::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Age += DeltaSeconds;
	const float Alpha = FMath::Clamp(Age / Seconds, 0.f, 1.f);
	if (Age >= Seconds)
	{
		Destroy();
		return;
	}
	// 빨리 퍼지고 끝에서 작아진다(사라지는 대신 — 불투명 기본 재질이라).
	const float Spread = Radius * FMath::Sin(Alpha * UE_HALF_PI);
	const float DotScale = 0.16f * (1.f - Alpha * Alpha) + 0.02f;
	const int32 Count = DotMeshes.Num();
	for (int32 i = 0; i < Count; ++i)
	{
		if (UStaticMeshComponent* Dot = DotMeshes[i])
		{
			const float Angle = UE_TWO_PI * i / FMath::Max(1, Count);
			Dot->SetRelativeLocation(FVector(FMath::Cos(Angle) * Spread, FMath::Sin(Angle) * Spread, Height));
			Dot->SetRelativeScale3D(FVector(DotScale));
		}
	}
}
