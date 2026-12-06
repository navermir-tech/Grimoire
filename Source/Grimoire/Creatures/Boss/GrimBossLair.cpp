#include "Creatures/Boss/GrimBossLair.h"
#include "Creatures/Boss/GrimBossSettings.h"
#include "Creatures/Boss/GrimBossTypes.h"
#include "World/Dungeon/GrimDungeonSettings.h"
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Net/UnrealNetwork.h"

#define LOCTEXT_NAMESPACE "GrimBoss"

namespace GrimBossLairLocal
{
	const TCHAR* StoneMaterial = TEXT("/Game/Grimoire/Terrain/MI_Terrain_DarkStone.MI_Terrain_DarkStone");
	const TCHAR* CubeMesh = TEXT("/Engine/BasicShapes/Cube.Cube");
	const TCHAR* CylinderMesh = TEXT("/Engine/BasicShapes/Cylinder.Cylinder");
	/** 문 앞 몇 cm 안이면 F */
	constexpr float GateReach = 220.f;
	/** 건너간 사람이 서는 자리 — 문에서 방 안쪽으로 */
	constexpr float GateLanding = 550.f;
}

AGrimBossLair::AGrimBossLair()
{
	bReplicates = true;
	bAlwaysRelevant = true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

void AGrimBossLair::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AGrimBossLair, BossId);
	DOREPLIFETIME(AGrimBossLair, DungeonOrigin);
}

void AGrimBossLair::InitLair(FName InBossId, const FVector& InDungeonOrigin)
{
	BossId = InBossId;
	DungeonOrigin = InDungeonOrigin;
}

const FGrimBossRow* AGrimBossLair::GetRow() const
{
	return BossId.IsNone() ? nullptr : UGrimBossSettings::Get()->FindBoss(BossId);
}

FVector AGrimBossLair::GetRoomGate() const
{
	const FGrimBossRow* Row = GetRow();
	return FVector(DungeonOrigin) + (Row ? Row->GateOffset : FVector::ZeroVector);
}

FVector AGrimBossLair::GetArenaGate() const
{
	// 보스가 보는 쪽 방 끝(벽 앞) — 잠든 보스가 들어오는 사람을 마주 본다
	const FGrimBossRow* Row = GetRow();
	if (!Row)
	{
		return GetActorLocation();
	}
	const FVector Forward = FRotator(0.f, Row->HomeYaw, 0.f).Vector();
	return GetActorLocation() + Forward * (Row->ArenaRadius - 200.f);
}

void AGrimBossLair::BeginPlay()
{
	Super::BeginPlay();
	GetWorld()->GetSubsystem<UGrimInteractableSubsystem>()->Register(this);
	Build();
}

void AGrimBossLair::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UGrimInteractableSubsystem* Interactables = GetWorld()->GetSubsystem<UGrimInteractableSubsystem>())
	{
		Interactables->Unregister(this);
	}
	Super::EndPlay(EndPlayReason);
}

void AGrimBossLair::OnRep_Lair()
{
	Build();
}

UStaticMeshComponent* AGrimBossLair::AddPiece(UStaticMesh* Mesh, UMaterialInterface* Material, const FVector& Location, const FRotator& Rotation, const FVector& Scale, bool bCollide)
{
	UStaticMeshComponent* Piece = NewObject<UStaticMeshComponent>(this);
	Piece->SetupAttachment(GetRootComponent());
	Piece->SetStaticMesh(Mesh);
	if (Material)
	{
		Piece->SetMaterial(0, Material);
	}
	Piece->SetWorldLocationAndRotation(Location, Rotation);
	Piece->SetWorldScale3D(Scale);
	Piece->SetMobility(EComponentMobility::Movable);
	Piece->SetCollisionEnabled(bCollide ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	if (bCollide)
	{
		Piece->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
	}
	Piece->SetCanEverAffectNavigation(false);
	Piece->RegisterComponent();
	Pieces.Add(Piece);
	return Piece;
}

void AGrimBossLair::Build()
{
	using namespace GrimBossLairLocal;
	const FGrimBossRow* Row = GetRow();
	if (bBuilt || !Row || !Row->bTempArena || !GetWorld())
	{
		return;
	}
	bBuilt = true;
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, CubeMesh);
	UStaticMesh* Cylinder = LoadObject<UStaticMesh>(nullptr, CylinderMesh);
	UMaterialInterface* Stone = LoadObject<UMaterialInterface>(nullptr, StoneMaterial);
	if (!Cube || !Cylinder)
	{
		return;
	}
	const FVector Center = GetActorLocation(); // 방 가운데 바닥
	const float Radius = Row->ArenaRadius;
	const float Height = Row->ArenaHeight;
	const float Thick = 60.f;

	// 바닥 · 천장(둥근 판)
	AddPiece(Cylinder, Stone, Center - FVector(0.f, 0.f, Thick * 0.5f), FRotator::ZeroRotator, FVector((Radius + 200.f) / 50.f, (Radius + 200.f) / 50.f, Thick / 100.f), true);
	AddPiece(Cylinder, Stone, Center + FVector(0.f, 0.f, Height + Thick * 0.5f), FRotator::ZeroRotator, FVector((Radius + 200.f) / 50.f, (Radius + 200.f) / 50.f, Thick / 100.f), true);

	// 벽: 둘레를 판 조각으로(24 조각)
	const int32 Segments = 24;
	const float SegmentLength = 2.f * PI * (Radius + Thick) / Segments + 20.f;
	for (int32 Index = 0; Index < Segments; ++Index)
	{
		const float Yaw = 360.f * Index / Segments;
		const FVector Out = FRotator(0.f, Yaw, 0.f).Vector();
		AddPiece(Cube, Stone, Center + Out * (Radius + Thick) + FVector(0.f, 0.f, Height * 0.5f), FRotator(0.f, Yaw, 0.f),
			FVector(Thick / 100.f, SegmentLength / 100.f, Height / 100.f), true);
	}

	// 기둥(빛줄기를 가린다) — 문 쪽(보스가 보는 쪽)은 비워 둔다
	const int32 Pillars = FMath::Max(0, Row->PillarCount);
	for (int32 Index = 0; Index < Pillars; ++Index)
	{
		const float Yaw = Row->HomeYaw + 360.f * (Index + 0.5f) / Pillars;
		const FVector Out = FRotator(0.f, Yaw, 0.f).Vector();
		AddPiece(Cylinder, Stone, Center + Out * Row->PillarRing + FVector(0.f, 0.f, Height * 0.5f), FRotator::ZeroRotator,
			FVector(Row->PillarRadius / 50.f, Row->PillarRadius / 50.f, Height / 100.f), true);
	}

	// 빛의 문 둘(얇은 세운 원판 — 더하기 빛)
	if (UMaterialInterface* GlowBase = Cast<UMaterialInterface>(UGrimBossSettings::Get()->AttackFXMaterial.TryLoad()))
	{
		for (const FVector& Gate : { GetRoomGate(), GetArenaGate() })
		{
			UMaterialInstanceDynamic* Glow = UMaterialInstanceDynamic::Create(GlowBase, this);
			Glow->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.6f, 0.75f, 1.f));
			Glow->SetScalarParameterValue(TEXT("Glow"), 2.5f);
			Glow->SetScalarParameterValue(TEXT("Opacity"), 0.45f);
			UStaticMeshComponent* Door = AddPiece(Cylinder, nullptr, Gate + FVector(0.f, 0.f, 130.f), FRotator(90.f, 0.f, 0.f), FVector(1.6f, 1.6f, 0.04f), false);
			Door->SetMaterial(0, Glow);
			Door->SetCastShadow(false);
			// 돌 문틀(기둥 둘 + 윗돌) — 원판만 있으면 방 안에서 「떠 있는 흰 공」으로 읽혔다(12-06 예고 그림)
			for (const float Side : { -1.f, 1.f })
			{
				AddPiece(Cube, Stone, Gate + FVector(0.f, Side * 100.f, 140.f), FRotator::ZeroRotator, FVector(0.3f, 0.3f, 2.8f), true);
			}
			AddPiece(Cube, Stone, Gate + FVector(0.f, 0.f, 295.f), FRotator::ZeroRotator, FVector(0.4f, 2.4f, 0.3f), true);
		}
	}

	// 등(그림자 없음 — 방이 어두우면 뿔 빛만 보인다. QA-DGN-027)
	const int32 Lights = FMath::Max(0, Row->ArenaLightCount);
	for (int32 Index = 0; Index < Lights; ++Index)
	{
		const float Yaw = Row->HomeYaw + 45.f + 360.f * Index / FMath::Max(1, Lights);
		UPointLightComponent* Light = NewObject<UPointLightComponent>(this);
		Light->SetupAttachment(GetRootComponent());
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetWorldLocation(Center + FRotator(0.f, Yaw, 0.f).Vector() * (Radius * 0.7f) + FVector(0.f, 0.f, Height * 0.6f));
		Light->SetIntensityUnits(ELightUnits::Candelas);
		Light->SetIntensity(Row->ArenaLightIntensity);
		Light->SetAttenuationRadius(Radius * 1.6f);
		Light->SetLightColor(FLinearColor(1.f, 0.82f, 0.62f));
		Light->SetCastShadows(false);
		Light->RegisterComponent();
		Pieces.Add(Light);
	}
	// 후처리 상자 — 방은 유적 첫 방의 상자 밖이라 자동 노출이 어둠을 낮처럼 끌어올린다(뿔 빛이 안 보임)
	UBoxComponent* LookBox = NewObject<UBoxComponent>(this);
	LookBox->SetupAttachment(GetRootComponent());
	// 후처리가 「카메라가 상자 안인가」를 상자의 충돌 몸으로 잰다 — 충돌을 끄면 늘 밖으로 읽혀 노출이 안 먹었다. 묻기만 · 모든 채널 무시
	LookBox->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	LookBox->SetCollisionResponseToAllChannels(ECR_Ignore);
	LookBox->SetGenerateOverlapEvents(false);
	LookBox->SetWorldLocation(Center + FVector(0.f, 0.f, Height * 0.5f));
	LookBox->SetBoxExtent(FVector(Radius + 200.f, Radius + 200.f, Height * 0.5f + 100.f));
	LookBox->RegisterComponent();
	Pieces.Add(LookBox);
	UPostProcessComponent* Look = NewObject<UPostProcessComponent>(this);
	Look->SetupAttachment(LookBox);
	Look->bUnbound = false;
	Look->Priority = 10.f;
	Look->RegisterComponent();
	Pieces.Add(Look);

	SetArenaExposure(Row->ArenaMinExposure, Row->ArenaMaxExposure);

	UE_LOG(LogGrimBoss, Display, TEXT("[%s] 보스 %s 임시 방 — 반지름 %.0f · 기둥 %d · 등 %d"), GetNetMode() == NM_Client ? TEXT("Client") : TEXT("Server"),
		*BossId.ToString(), Radius, Pillars, Lights);
}

void AGrimBossLair::SetArenaExposure(float MinEV, float MaxEV)
{
	for (UActorComponent* Piece : Pieces)
	{
		if (UPostProcessComponent* Look = Cast<UPostProcessComponent>(Piece))
		{
			// −50 아래(표의 −99)는 「묶지 않음」 — 엔진 자동 노출(월드 · 프로젝트 설정)에 맡긴다(Q437 라 「자동 노출로」, 2026-12-06)
			const bool bMin = MinEV > -50.f;
			Look->Settings.bOverride_AutoExposureMinBrightness = bMin;
			Look->Settings.AutoExposureMinBrightness = MinEV;
			// 상한이 하한보다 낮으면(표의 기본 -99) 상한은 그대로 둔다
			Look->Settings.bOverride_AutoExposureMaxBrightness = MaxEV > -50.f && (!bMin || MaxEV >= MinEV);
			Look->Settings.AutoExposureMaxBrightness = FMath::Max(MinEV, MaxEV);
		}
	}
}

bool AGrimBossLair::GetInteractionOffer(const APawn* Pawn, FGrimInteractionOffer& OutOffer) const
{
	using namespace GrimBossLairLocal;
	const FGrimBossRow* Row = GetRow();
	if (!Pawn || !Row || !Row->bTempArena)
	{
		return false;
	}
	const float ToRoom = FVector::Dist(Pawn->GetActorLocation(), GetRoomGate() + FVector(0.f, 0.f, 100.f));
	const float ToArena = FVector::Dist(Pawn->GetActorLocation(), GetArenaGate() + FVector(0.f, 0.f, 100.f));
	// 닫힌 문 너머로는 안 된다(문 · 벽이 보이기를 막는다)
	const FVector Gate = (ToRoom <= ToArena ? GetRoomGate() : GetArenaGate()) + FVector(0.f, 0.f, 100.f);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimBossGate), false, Pawn);
	Params.AddIgnoredActor(this);
	if (GetWorld()->LineTraceTestByChannel(Pawn->GetActorLocation(), Gate, ECC_Visibility, Params))
	{
		return false;
	}
	if (ToRoom <= ToArena)
	{
		OutOffer.Distance = ToRoom;
		OutOffer.Token = 0;
		OutOffer.Prompt = LOCTEXT("GateIn", "빛의 문 — 수호자의 방으로");
	}
	else
	{
		OutOffer.Distance = ToArena;
		OutOffer.Token = 1;
		OutOffer.Prompt = LOCTEXT("GateOut", "빛의 문 — 유적 방으로");
	}
	return OutOffer.Distance <= GateReach;
}

bool AGrimBossLair::Interact(APawn* Pawn, int32 Token)
{
	using namespace GrimBossLairLocal;
	FGrimInteractionOffer Offer;
	if (!HasAuthority() || !GetInteractionOffer(Pawn, Offer))
	{
		return false;
	}
	const FGrimBossRow* Row = GetRow();
	// 건너편 문 앞(방 안쪽으로 조금)에 선다
	FVector Landing;
	float Yaw;
	if (Offer.Token == 0)
	{
		const FVector Inward = (GetActorLocation() - GetArenaGate()).GetSafeNormal2D();
		Landing = GetArenaGate() + Inward * GateLanding;
		Yaw = Inward.Rotation().Yaw;
	}
	else
	{
		Landing = GetRoomGate() + FVector(-GateLanding, 0.f, 0.f);
		Yaw = 180.f;
	}
	Pawn->TeleportTo(Landing + FVector(0.f, 0.f, 100.f), FRotator(0.f, Yaw, 0.f));
	if (AController* Controller = Pawn->GetController())
	{
		Controller->ClientSetRotation(FRotator(0.f, Yaw, 0.f));
	}
	UE_LOG(LogGrimBoss, Display, TEXT("[Server] 빛의 문 %s — %s"), Offer.Token == 0 ? TEXT("수호자의 방으로") : TEXT("유적 방으로"), *GetNameSafe(Pawn));
	return Row != nullptr;
}

#undef LOCTEXT_NAMESPACE
