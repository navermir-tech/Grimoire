#include "Base/GrimBaseCrafted.h"
#include "Base/GrimBaseVisuals.h"
#include "Base/GrimStructureComponent.h"
#include "Components/StaticMeshComponent.h"

// ───────────────────────── 냄비 · 연금 솥 ─────────────────────────

AGrimBaseCookingPot::AGrimBaseCookingPot()
{
	Structure = CreateDefaultSubobject<UGrimStructureComponent>(TEXT("Structure"));
}

AGrimBaseCauldron::AGrimBaseCauldron()
{
	Structure = CreateDefaultSubobject<UGrimStructureComponent>(TEXT("Structure"));
}

// ───────────────────────── 꾸밈 ─────────────────────────

AGrimBaseDecor::AGrimBaseDecor()
{
	BodyColor = FLinearColor(0.8f, 0.75f, 0.65f);
}

void AGrimBaseDecor::BeginPlay()
{
	Super::BeginPlay();
	// 표의 Extent 상자 그대로(바닥에 앉게 — 가운데를 Extent.Z 만큼 올린다)
	if (const FGrimBuildPieceDefinition* Def = Structure ? Structure->GetDefinition() : nullptr)
	{
		const FVector Extent = Def->Row.Extent.ComponentMax(FVector(1.f));
		GrimBaseVisuals::ShapeAsBox(Body, FVector(0.f, 0.f, Extent.Z), Extent);
	}
}
