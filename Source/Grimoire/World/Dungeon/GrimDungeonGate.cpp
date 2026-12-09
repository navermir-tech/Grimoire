#include "World/Dungeon/GrimDungeonGate.h"
#include "World/Dungeon/GrimDungeonSettings.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "World/Dungeon/GrimDungeonTypes.h"
#include "Creatures/GrimMountComponent.h"
#include "Survival/GrimSurvivalComponent.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/WidgetComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "Net/UnrealNetwork.h"
#include "Styling/CoreStyle.h"
#include "UObject/ConstructorHelpers.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "GrimDungeon"

AGrimDungeonGate::AGrimDungeonGate()
{
	bReplicates = true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> DoorFrame(TEXT("/Game/Grimoire/Environment/Tower/SM_TowerIn_DoorFrame200/StaticMeshes/SM_TowerIn_DoorFrame200.SM_TowerIn_DoorFrame200"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Stone(TEXT("/Game/Grimoire/Environment/Materials/MI_GrimEnv_Stone.MI_GrimEnv_Stone"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> StoneDark(TEXT("/Game/Grimoire/Environment/Materials/MI_GrimEnv_StoneDark.MI_GrimEnv_StoneDark"));
	// 통로 끝은 빛을 안 받는 검정 — 어두운 방의 자동 노출이 끌어올려도 갈색이 되지 않는다
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Dark(TEXT("/Engine/EngineDebugMaterials/BlackUnlitMaterial.BlackUnlitMaterial"));

	// 탑 키트 돌 문틀(구멍 200 × 300 cm, 메시 X = 너비 · Y = 두께, 피벗 = 밑 가운데). 너비가 Y 로 가게 90° 돌려 문 앞에서 40 cm 뒤에 세운다.
	// 피벗이 달라도 바운드로 밑면을 바닥에 앉힌다
	constexpr double FrameX = -40.0;
	Frame = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Frame"));
	Frame->SetupAttachment(RootComponent);
	Frame->SetStaticMesh(DoorFrame.Object);
	const FRotator FrameRotation(0.0, 90.0, 0.0);
	double FrameBack = FrameX - 24.0;
	if (DoorFrame.Object)
	{
		const FBoxSphereBounds Bounds = DoorFrame.Object->GetBounds();
		const FVector Center = FrameRotation.RotateVector(Bounds.Origin);
		Frame->SetRelativeLocation(FVector(FrameX, 0.0, Bounds.BoxExtent.Z) - Center);
		FrameBack = FrameX - Bounds.BoxExtent.Y;
	}
	Frame->SetRelativeRotation(FrameRotation);

	// 문틀 뒤로 들어가는 돌 통로(벽 둘 · 천장 · 바닥) — 안쪽 끝은 검은 판이라 깊어 보인다. 유적에서는 벽에 묻힌다
	constexpr double TunnelLength = 220.0;
	constexpr double HalfWidth = 100.0;
	constexpr double Height = 300.0;
	constexpr double Wall = 30.0;
	const double TunnelX = FrameBack + 4.0 - TunnelLength / 2;
	struct FPart { const TCHAR* Name; FVector At; FVector Size; UMaterialInterface* Material; };
	for (const FPart& Part : {
		FPart{ TEXT("TunnelL"), FVector(TunnelX, -(HalfWidth + Wall / 2), Height / 2), FVector(TunnelLength, Wall, Height), StoneDark.Object },
		FPart{ TEXT("TunnelR"), FVector(TunnelX, HalfWidth + Wall / 2, Height / 2), FVector(TunnelLength, Wall, Height), StoneDark.Object },
		FPart{ TEXT("TunnelTop"), FVector(TunnelX, 0.0, Height + Wall / 2), FVector(TunnelLength, (HalfWidth + Wall) * 2, Wall), StoneDark.Object },
		FPart{ TEXT("TunnelFloor"), FVector(TunnelX, 0.0, 1.0), FVector(TunnelLength, HalfWidth * 2, 2.0), StoneDark.Object },
		FPart{ TEXT("TunnelEnd"), FVector(TunnelX - TunnelLength / 2 + 4.0, 0.0, Height / 2), FVector(8.0, HalfWidth * 2, Height), Dark.Object } })
	{
		UStaticMeshComponent* Mesh = CreateDefaultSubobject<UStaticMeshComponent>(Part.Name);
		Mesh->SetupAttachment(RootComponent);
		Mesh->SetStaticMesh(Cube.Object);
		Mesh->SetMaterial(0, Part.Material);
		Mesh->SetRelativeLocation(Part.At);
		Mesh->SetRelativeScale3D(Part.Size / 100.0);
	}

	Blocker = CreateDefaultSubobject<UBoxComponent>(TEXT("Blocker"));
	Blocker->SetupAttachment(RootComponent);
	Blocker->SetRelativeLocation(FVector(FrameX, 0.0, Height / 2));
	Blocker->SetBoxExtent(FVector(10.0, HalfWidth, Height / 2));
	Blocker->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Blocker->SetCollisionObjectType(ECC_WorldStatic);
	Blocker->SetCollisionResponseToAllChannels(ECR_Ignore);
	Blocker->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);

	// 들어가는 문 곁 비석(70 × 18 × 120 cm). 글은 앞면에 붙여 새긴 것처럼 — 공중에 뜬 글을 쓰지 않는다
	const FVector StelePos(10.0, 205.0, 60.0);
	const FVector SteleSize(18.0, 70.0, 120.0);
	Stele = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Stele"));
	Stele->SetupAttachment(RootComponent);
	Stele->SetStaticMesh(Cube.Object);
	Stele->SetMaterial(0, Stone.Object);
	Stele->SetRelativeLocation(StelePos);
	Stele->SetRelativeScale3D(SteleSize / 100.0);

	Sign = CreateDefaultSubobject<UWidgetComponent>(TEXT("Sign"));
	Sign->SetupAttachment(RootComponent);
	Sign->SetRelativeLocation(FVector(StelePos.X + SteleSize.X / 2 + 0.6, StelePos.Y, StelePos.Z + 25.0));
	Sign->SetRelativeScale3D(FVector(0.3));
	Sign->SetWidgetSpace(EWidgetSpace::World);
	Sign->SetDrawAtDesiredSize(true);
	Sign->SetBlendMode(EWidgetBlendMode::Transparent);
	Sign->SetBackgroundColor(FLinearColor::Transparent);
	Sign->SetWindowFocusable(false);
	Sign->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Sign->SetCastShadow(false);
	Sign->SetManuallyRedraw(true);
	Sign->LDMaxDrawDistance = 3000.f;
	Sign->SetCachedMaxDrawDistance(3000.f);
}

void AGrimDungeonGate::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	ApplyKind();
}

void AGrimDungeonGate::ApplyKind()
{
	// 나가는 문(DungeonId 없음)은 비석 · 글이 없다 — 다가가면 「밖으로 나가기」
	const bool bEntrance = !DungeonId.IsNone();
	Stele->SetVisibility(bEntrance);
	Stele->SetCollisionEnabled(bEntrance ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	Sign->SetVisibility(bEntrance);
}

void AGrimDungeonGate::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(AGrimDungeonGate, DungeonId, COND_InitialOnly);
}

void AGrimDungeonGate::BeginPlay()
{
	Super::BeginPlay();
	GetWorld()->GetSubsystem<UGrimInteractableSubsystem>()->Register(this);
	ApplyKind();
	const FGrimDungeonRow* Row = DungeonId.IsNone() ? nullptr : GetWorld()->GetSubsystem<UGrimDungeonSubsystem>()->FindDungeon(DungeonId);
	if (Row && GetNetMode() != NM_DedicatedServer)
	{
		// 비석에 새긴 글: 이름 / 권장 서클. 돌보다 어두운 바랜 금빛(글 위젯은 빛을 안 받아 노출만큼 밝아진다)
		const FLinearColor Carved(0.36f, 0.29f, 0.18f, 0.95f);
		Sign->SetSlateWidget(SNew(SBox).VAlign(VAlign_Center)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
			[
				SNew(STextBlock).Text(Row->DisplayName).Font(FCoreStyle::GetDefaultFontStyle("Bold", 22)).ColorAndOpacity(Carved)
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0.f, 6.f, 0.f, 0.f)
			[
				SNew(STextBlock).Text(FText::Format(LOCTEXT("Circle", "권장 {0}서클"), Row->RecommendedCircle)).Font(FCoreStyle::GetDefaultFontStyle("Regular", 18)).ColorAndOpacity(Carved)
			]
		]);
		Sign->RequestRenderUpdate();
	}
}

void AGrimDungeonGate::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UGrimInteractableSubsystem* Interactables = GetWorld()->GetSubsystem<UGrimInteractableSubsystem>())
	{
		Interactables->Unregister(this);
	}
	Super::EndPlay(EndPlayReason);
}

FText AGrimDungeonGate::GetTitle() const
{
	if (DungeonId.IsNone())
	{
		return LOCTEXT("Out", "밖으로");
	}
	const FGrimDungeonRow* Row = GetWorld()->GetSubsystem<UGrimDungeonSubsystem>()->FindDungeon(DungeonId);
	return Row ? FText::Format(LOCTEXT("Title", "{0} — 권장 {1}서클"), Row->DisplayName, Row->RecommendedCircle) : FText::FromName(DungeonId);
}

bool AGrimDungeonGate::GetInteractionOffer(const APawn* Pawn, FGrimInteractionOffer& OutOffer) const
{
	const UGrimSurvivalComponent* Survival = UGrimSurvivalComponent::FindForActor(Pawn);
	OutOffer.Distance = FVector::Dist(Pawn->GetActorLocation(), GetActorLocation() + FVector(0.0, 0.0, 90.0));
	OutOffer.Prompt = DungeonId.IsNone() ? LOCTEXT("Leave", "밖으로 나가기") : FText::Format(LOCTEXT("Enter", "들어가기: {0}"), GetTitle());
	// 탄 채로는 못 들어간다 — F 가 내리기다
	return OutOffer.Distance <= GetDefault<UGrimDungeonSettings>()->InteractDistance && !UGrimMountComponent::FindMountOf(Pawn) && !(Survival && Survival->IsDowned());
}

bool AGrimDungeonGate::Interact(APawn* Pawn, int32 Token)
{
	FGrimInteractionOffer Offer;
	APlayerController* Player = Pawn ? Cast<APlayerController>(Pawn->GetController()) : nullptr;
	if (!HasAuthority() || !Player || !GetInteractionOffer(Pawn, Offer))
	{
		return false;
	}
	UGrimDungeonSubsystem* Dungeon = GetWorld()->GetSubsystem<UGrimDungeonSubsystem>();
	return DungeonId.IsNone() ? Dungeon->Leave(Player) : Dungeon->Enter(Player, DungeonId);
}

#undef LOCTEXT_NAMESPACE
