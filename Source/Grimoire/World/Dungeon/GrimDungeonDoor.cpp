#include "World/Dungeon/GrimDungeonDoor.h"
#include "Core/GrimGameplayTags.h"
#include "Interaction/GrimElementalObject.h"
#include "Interaction/GrimElementalStateComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/GameStateBase.h"
#include "Kismet/GameplayStatics.h"
#include "NiagaraFunctionLibrary.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

AGrimDungeonDoor::AGrimDungeonDoor()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	bReplicates = true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(RootComponent);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	Body->SetStaticMesh(Cube.Object);
}

void AGrimDungeonDoor::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AGrimDungeonDoor, bOpen);
	DOREPLIFETIME(AGrimDungeonDoor, OpenedAt);
}

void AGrimDungeonDoor::BeginPlay()
{
	Super::BeginPlay();
	if (bStartOpen)
	{
		// 처음 열린 문은 열린 자리에서 시작한다. 클라이언트는 받은 bOpen 쪽으로 틱이 맞춘다(늦게 들어와 이미 닫혀 있으면 닫힌다)
		OpenAlpha = 1.f;
		Body->SetRelativeLocation(OpenOffset / GetActorScale3D());
		if (HasAuthority())
		{
			bOpen = true;
		}
		SetActorTickEnabled(true);
	}
	if (HasAuthority())
	{
		for (AGrimElementalObject* Lamp : Lamps)
		{
			if (Lamp)
			{
				Lamp->GetElementalState()->OnStateChangedNative.AddUObject(this, &ThisClass::HandleLampChanged);
			}
		}
	}
}

void AGrimDungeonDoor::HandleLampChanged(UGrimElementalStateComponent*, FGameplayTag, float, float)
{
	if (!Lamps.ContainsByPredicate([](const AGrimElementalObject* Lamp) { return Lamp && Lamp->GetElementalState()->GetStateIntensity(GrimTags::State_Burning) <= 0.f; }))
	{
		SetOpen(true);
	}
}

void AGrimDungeonDoor::SetOpen(bool bInOpen)
{
	if (HasAuthority() && bOpen != bInOpen)
	{
		bOpen = bInOpen;
		if (bOpen)
		{
			OpenedAt = GetServerNow();
		}
		OnRep_Open();
		ForceNetUpdate();
	}
}

double AGrimDungeonDoor::GetServerNow() const
{
	const UWorld* World = GetWorld();
	if (!World)
	{
		return 0.0;
	}
	const AGameStateBase* GameState = World->GetGameState();
	return GameState ? GameState->GetServerWorldTimeSeconds() : World->GetTimeSeconds();
}

void AGrimDungeonDoor::OnRep_Open()
{
	// 방금 열렸을 때만 알린다 — 늦게 들어와 이미 열린 문을 받거나 처음 열린 문(bStartOpen)은 조용히
	const bool bFresh = OpenedAt >= 0.0 && GetServerNow() - OpenedAt <= OpenSeconds + 2.0;
	bCueArmed = bOpen && OpenAlpha < 1.f && bFresh;
	if (bCueArmed && OpenCueWhen == EGrimDoorCueMoment::OnStart)
	{
		bCueArmed = false;
		PlayOpenCue();
	}
	SetActorTickEnabled(true);
}

void AGrimDungeonDoor::PlayOpenCue()
{
	const bool bLight = OpenLightIntensity > 0.f;
	if (GetNetMode() == NM_DedicatedServer || (!OpenFx && !OpenSound && !bLight))
	{
		return;
	}
	++OpenCueCount;
	const FVector At = GetActorLocation() + GetActorQuat().RotateVector(OpenCueOffset);
	if (OpenFx)
	{
		UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, OpenFx, At, GetActorRotation(), OpenFxScale);
	}
	if (OpenSound)
	{
		UGameplayStatics::PlaySoundAtLocation(this, OpenSound, At);
	}
	if (bLight)
	{
		if (!OpenLight)
		{
			OpenLight = NewObject<UPointLightComponent>(this, TEXT("OpenLight"));
			OpenLight->SetupAttachment(RootComponent);
			OpenLight->SetMobility(EComponentMobility::Movable);
			OpenLight->SetIntensityUnits(ELightUnits::Candelas);
			OpenLight->SetCastShadows(false);
			OpenLight->RegisterComponent();
		}
		OpenLight->SetWorldLocation(At);
		OpenLight->SetLightColor(OpenLightColor);
		OpenLight->SetAttenuationRadius(OpenLightRadius);
		OpenLight->SetIntensity(OpenLightIntensity);
		OpenLight->SetVisibility(true);
		OpenLightLeft = OpenLightSeconds;
		SetActorTickEnabled(true);
	}
}

void AGrimDungeonDoor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Target = bOpen ? 1.f : 0.f;
	OpenAlpha = FMath::FInterpConstantTo(OpenAlpha, Target, DeltaSeconds, 1.f / OpenSeconds);
	// 루트 좌표계의 cm 로 — 루트 배율이 문 크기라 그만큼 나눈다
	Body->SetRelativeLocation(OpenOffset * OpenAlpha / GetActorScale3D());
	if (bCueArmed && (!bOpen || OpenAlpha >= 1.f))
	{
		bCueArmed = false;
		if (bOpen)
		{
			PlayOpenCue();
		}
	}
	if (OpenLight && OpenLightLeft > 0.f)
	{
		OpenLightLeft = FMath::Max(0.f, OpenLightLeft - DeltaSeconds);
		OpenLight->SetIntensity(OpenLightIntensity * OpenLightLeft / OpenLightSeconds);
		if (OpenLightLeft <= 0.f)
		{
			OpenLight->SetVisibility(false);
		}
	}
	SetActorTickEnabled(OpenAlpha != Target || OpenLightLeft > 0.f);
}
