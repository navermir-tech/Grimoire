#include "Enchant/GrimEnchantTable.h"
#include "Base/GrimBaseVisuals.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "UObject/ConstructorHelpers.h"

#define LOCTEXT_NAMESPACE "GrimEnchantTable"

const FName AGrimEnchantTable::TabId(TEXT("EnchantTable"));

AGrimEnchantTable::AGrimEnchantTable()
{
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	// 돌 받침 60 × 60 × 90 + 비스듬한 책 판 + 떠 있는 각인석. 임시 모양(아트는 따로).
	GrimBaseVisuals::ShapeAsBox(Body, FVector(0.f, 0.f, 45.f), FVector(30.f, 30.f, 45.f));
	BodyColor = FLinearColor(0.42f, 0.4f, 0.46f);

	Book = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Book"));
	Book->SetupAttachment(Root);
	Book->SetStaticMesh(CubeMesh.Object);
	Book->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
	GrimBaseVisuals::ShapeAsBox(Book, FVector(0.f, 0.f, 96.f), FVector(26.f, 36.f, 4.f));
	Book->SetRelativeRotation(FRotator(0.f, 0.f, -12.f));

	Stone = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Stone"));
	Stone->SetupAttachment(Root);
	Stone->SetStaticMesh(CubeMesh.Object);
	Stone->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
	GrimBaseVisuals::ShapeAsBox(Stone, FVector(0.f, 0.f, 130.f), FVector(6.f, 6.f, 9.f));
	Stone->SetRelativeRotation(FRotator(0.f, 45.f, 0.f));
}

void AGrimEnchantTable::BeginPlay()
{
	Super::BeginPlay();
	GrimBaseVisuals::SetColor(Book, FLinearColor(0.35f, 0.16f, 0.45f));
	GrimBaseVisuals::SetColor(Stone, FLinearColor(0.55f, 0.85f, 1.f));
}

FText AGrimEnchantTable::GetInteractPrompt(const APawn* Pawn) const
{
	return LOCTEXT("Prompt", "각인대 — 장비에 인챈트를 새긴다");
}

#undef LOCTEXT_NAMESPACE
