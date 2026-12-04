#include "World/Dungeon/GrimDungeonProp.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

AGrimDungeonProp::AGrimDungeonProp()
{
	bReplicates = true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(RootComponent);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	Body->SetStaticMesh(Cube.Object);
}

void AGrimDungeonProp::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AGrimDungeonProp, bOpen);
}

void AGrimDungeonProp::SetOpen(bool bInOpen)
{
	if (HasAuthority() && bOpen != bInOpen)
	{
		bOpen = bInOpen;
		OnRep_Open();
		ForceNetUpdate();
	}
}

void AGrimDungeonProp::OnRep_Open()
{
	// 루트 좌표계의 cm 로 — 루트 배율이 문 크기라 그만큼 나눈다
	const FVector Scale = GetActorScale3D();
	Body->SetRelativeLocation(bOpen ? OpenOffset / Scale : FVector::ZeroVector);
}
