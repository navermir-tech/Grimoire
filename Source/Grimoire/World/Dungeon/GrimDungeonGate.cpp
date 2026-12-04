#include "World/Dungeon/GrimDungeonGate.h"
#include "World/Dungeon/GrimDungeonSettings.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "World/Dungeon/GrimDungeonTypes.h"
#include "Creatures/GrimMountComponent.h"
#include "Survival/GrimSurvivalComponent.h"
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
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "GrimDungeon"

AGrimDungeonGate::AGrimDungeonGate()
{
	bReplicates = true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Stone(TEXT("/Game/Grimoire/Terrain/MI_Terrain_DarkStone.MI_Terrain_DarkStone"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Dark(TEXT("/Game/Grimoire/Terrain/MI_Terrain_Dark.MI_Terrain_Dark"));
	// 기둥 둘 · 상인방 · 검은 안쪽. 원점 = 문 앞 바닥, 앞은 +X (cm)
	struct FPart { const TCHAR* Name; FVector At; FVector Size; UMaterialInterface* Material; };
	for (const FPart& Part : {
		FPart{ TEXT("PillarL"), FVector(-60, -140, 130), FVector(60, 60, 320), Stone.Object },
		FPart{ TEXT("PillarR"), FVector(-60, 140, 130), FVector(60, 60, 320), Stone.Object },
		FPart{ TEXT("Lintel"), FVector(-60, 0, 325), FVector(80, 380, 90), Stone.Object },
		FPart{ TEXT("Opening"), FVector(-75, 0, 125), FVector(20, 240, 320), Dark.Object } })
	{
		UStaticMeshComponent* Mesh = CreateDefaultSubobject<UStaticMeshComponent>(Part.Name);
		Mesh->SetupAttachment(RootComponent);
		Mesh->SetStaticMesh(Cube.Object);
		Mesh->SetMaterial(0, Part.Material);
		Mesh->SetRelativeLocation(Part.At);
		Mesh->SetRelativeScale3D(Part.Size / 100.0);
	}

	Sign = CreateDefaultSubobject<UWidgetComponent>(TEXT("Sign"));
	Sign->SetupAttachment(RootComponent);
	Sign->SetRelativeLocation(FVector(-18, 0, 325));
	Sign->SetWidgetSpace(EWidgetSpace::World);
	Sign->SetDrawAtDesiredSize(true);
	Sign->SetBlendMode(EWidgetBlendMode::Transparent);
	Sign->SetBackgroundColor(FLinearColor::Transparent);
	Sign->SetWindowFocusable(false);
	Sign->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Sign->SetCastShadow(false);
	Sign->SetManuallyRedraw(true);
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
	if (GetNetMode() != NM_DedicatedServer)
	{
		Sign->SetSlateWidget(SNew(SBox).VAlign(VAlign_Center)
		[
			SNew(STextBlock).Text(GetTitle()).Font(FCoreStyle::GetDefaultFontStyle("Bold", 20)).ColorAndOpacity(FLinearColor(0.75f, 0.7f, 0.55f))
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
