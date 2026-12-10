#include "World/Dungeon/GrimDungeonDoor.h"
#include "Core/GrimGameplayTags.h"
#include "Interaction/GrimElementalObject.h"
#include "Interaction/GrimElementalStateComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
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
		OnRep_Open();
		ForceNetUpdate();
	}
}

void AGrimDungeonDoor::OnRep_Open()
{
	SetActorTickEnabled(true);
}

void AGrimDungeonDoor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Target = bOpen ? 1.f : 0.f;
	OpenAlpha = FMath::FInterpConstantTo(OpenAlpha, Target, DeltaSeconds, 1.f / OpenSeconds);
	// 루트 좌표계의 cm 로 — 루트 배율이 문 크기라 그만큼 나눈다
	Body->SetRelativeLocation(OpenOffset * OpenAlpha / GetActorScale3D());
	SetActorTickEnabled(OpenAlpha != Target);
}
