#include "World/GrimTowerDisc.h"

#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/Pawn.h"
#include "HAL/IConsoleManager.h"
#include "Net/UnrealNetwork.h"
#include "World/GrimMapSubsystem.h"

// ───── 순수 계산 ─────

double FGrimTowerDiscMath::TravelTime(float FromHeight, float ToHeight, float Speed)
{
	return Speed > KINDA_SMALL_NUMBER ? FMath::Abs(ToHeight - FromHeight) / Speed : 0.0;
}

float FGrimTowerDiscMath::HeightAt(float FromHeight, float ToHeight, double Elapsed, float Speed)
{
	const double Total = TravelTime(FromHeight, ToHeight, Speed);
	if (Total <= 0.0 || Elapsed >= Total)
	{
		return ToHeight;
	}
	if (Elapsed <= 0.0)
	{
		return FromHeight;
	}
	// 고른 속도(뼈대 — 출발 · 멈춤 이징은 꾸밈 단계에서)
	const double T = Elapsed / Total;
	return FMath::Lerp(FromHeight, ToHeight, static_cast<float>(T));
}

int32 FGrimTowerDiscMath::NextStop(int32 Current, int32 NumStops, int32 Direction)
{
	const int32 Next = Current + (Direction > 0 ? 1 : -1);
	return Direction != 0 && Current >= 0 && Current < NumStops && Next >= 0 && Next < NumStops ? Next : INDEX_NONE;
}

int32 FGrimTowerDiscMath::ButtonAt(const FVector2D& Local, float ButtonRadius, float Reach)
{
	const double Up = FVector2D::Distance(Local, FVector2D(0.0, ButtonRadius));
	const double Down = FVector2D::Distance(Local, FVector2D(0.0, -ButtonRadius));
	if (FMath::Min(Up, Down) > Reach)
	{
		return 0;
	}
	return Up < Down ? 1 : -1;
}

FString FGrimTowerDiscMath::RidePrompt(const TArray<FString>& Floors, int32 Current, int32 Next)
{
	if (!Floors.IsValidIndex(Current) || !Floors.IsValidIndex(Next))
	{
		return FString();
	}
	return FString::Printf(TEXT("원판 %s — %s"), Next > Current ? TEXT("위로") : TEXT("아래로"), *Floors[Next]);
}

bool FGrimTowerDiscMath::IsCoverClosed(float DiscHeight, float CoverHeight)
{
	return DiscHeight < CoverHeight - 300.f || DiscHeight > CoverHeight + 40.f;
}

// ───── 액터 ─────

AGrimTowerDisc::AGrimTowerDisc()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	bReplicates = true;
	bAlwaysRelevant = true;
	SetNetUpdateFrequency(10.f);

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Root->SetMobility(EComponentMobility::Static);

	DiscMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("DiscMesh"));
	DiscMesh->SetupAttachment(Root);
	DiscMesh->SetMobility(EComponentMobility::Movable);
	DiscMesh->SetCollisionProfileName(TEXT("BlockAll"));
	DiscMesh->SetCanEverAffectNavigation(false);

	BridgeMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BridgeMesh"));
	BridgeMesh->SetupAttachment(Root);
	BridgeMesh->SetMobility(EComponentMobility::Movable);
	BridgeMesh->SetCollisionProfileName(TEXT("BlockAll"));
	BridgeMesh->SetCanEverAffectNavigation(false);
	BridgeMesh->SetCastShadow(false);

	CoverMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CoverMesh"));
	CoverMesh->SetupAttachment(Root);
	CoverMesh->SetMobility(EComponentMobility::Movable);
	CoverMesh->SetCollisionProfileName(TEXT("BlockAll"));
	CoverMesh->SetCanEverAffectNavigation(false);

	UpButtonMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("UpButtonMesh"));
	DownButtonMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("DownButtonMesh"));
	for (UStaticMeshComponent* Button : { UpButtonMesh.Get(), DownButtonMesh.Get() })
	{
		Button->SetupAttachment(DiscMesh);
		Button->SetMobility(EComponentMobility::Movable);
		Button->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Button->SetCanEverAffectNavigation(false);
	}
}

void AGrimTowerDisc::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	DiscMesh->SetRelativeLocation(FVector(0.f, 0.f, Stops.IsValidIndex(StartStop) ? Stops[StartStop].Height : 0.f));
	BridgeMesh->SetVisibility(false);
	CoverMesh->SetRelativeLocation(FVector(0.f, 0.f, Stops.IsValidIndex(CoverStop) ? Stops[CoverStop].Height : 0.f));
	CoverMesh->SetVisibility(false);
	// 위 버튼 = +Y, 아래 버튼 = −Y(빛 다리는 북 · 남쪽에 걸리므로 길을 막지 않는다). 메시의 앞(−X)이 원판 가운데를 본다
	UpButtonMesh->SetRelativeLocationAndRotation(FVector(0.f, ButtonRadius, 0.f), FRotator(0.f, 90.f, 0.f));
	DownButtonMesh->SetRelativeLocationAndRotation(FVector(0.f, -ButtonRadius, 0.f), FRotator(0.f, -90.f, 0.f));
}

void AGrimTowerDisc::BeginPlay()
{
	Super::BeginPlay();
	if (HasAuthority() && Stops.IsValidIndex(StartStop))
	{
		Move.From = Move.To = StartStop;
	}
	// 계단참 문(원판이 없을 때 우물 쪽 난간 틈을 막는다) · 원판 둘레 울타리 — 보이지 않는 벽, 모든 기계에 같게 만든다
	for (int32 i = 0; i < Stops.Num(); ++i)
	{
		UBoxComponent* Gate = NewObject<UBoxComponent>(this, *FString::Printf(TEXT("Gate_%d"), i));
		Gate->SetupAttachment(Root);
		Gate->RegisterComponent();
		const FVector Dir = FRotator(0.f, Stops[i].BridgeYaw, 0.f).Vector();
		Gate->SetRelativeLocationAndRotation(Dir * (LandingRadiusOf(Stops[i]) + 12.f) + FVector(0.f, 0.f, Stops[i].Height + 60.f), FRotator(0.f, Stops[i].BridgeYaw, 0.f));
		Gate->SetBoxExtent(FVector(10.f, 75.f, 60.f));
		Gate->SetCollisionProfileName(TEXT("InvisibleWall"));
		Gate->SetCollisionEnabled(Stops[i].bBridge ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
		Gates.Add(Gate);
		UStaticMeshComponent* Visual = nullptr;
		if (GateMesh && Stops[i].bBridge)
		{
			Visual = NewObject<UStaticMeshComponent>(this, *FString::Printf(TEXT("GateVisual_%d"), i));
			Visual->SetupAttachment(Root);
			Visual->SetMobility(EComponentMobility::Movable);
			Visual->SetStaticMesh(GateMesh);
			Visual->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Visual->SetCanEverAffectNavigation(false);
			Visual->RegisterComponent();
			Visual->SetRelativeLocationAndRotation(Dir * LandingRadiusOf(Stops[i]) + FVector(0.f, 0.f, Stops[i].Height), FRotator(0.f, Stops[i].BridgeYaw, 0.f));
		}
		GateVisuals.Add(Visual);
	}
	for (int32 k = 0; k < FenceCount; ++k)
	{
		UBoxComponent* Box = NewObject<UBoxComponent>(this, *FString::Printf(TEXT("Fence_%d"), k));
		Box->SetupAttachment(DiscMesh);
		Box->RegisterComponent();
		const float Yaw = 360.f / FenceCount * k;
		Box->SetRelativeLocationAndRotation(FRotator(0.f, Yaw, 0.f).Vector() * (DiscRadius - 8.f) + FVector(0.f, 0.f, 60.f), FRotator(0.f, Yaw, 0.f));
		Box->SetBoxExtent(FVector(8.f, DiscRadius * PI / FenceCount + 10.f, 60.f));
		Box->SetCollisionProfileName(TEXT("InvisibleWall"));
		Fence.Add(Box);
	}
	for (int32 k = 0; k < 2; ++k)
	{
		UBoxComponent* Guard = NewObject<UBoxComponent>(this, *FString::Printf(TEXT("BridgeGuard_%d"), k));
		Guard->SetupAttachment(Root);
		Guard->RegisterComponent();
		Guard->SetCollisionProfileName(TEXT("InvisibleWall"));
		Guard->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		BridgeGuards.Add(Guard);
		UStaticMeshComponent* Rail = NewObject<UStaticMeshComponent>(this, *FString::Printf(TEXT("BridgeRail_%d"), k));
		Rail->SetupAttachment(Root);
		Rail->SetMobility(EComponentMobility::Movable);
		Rail->SetStaticMesh(BridgeMesh->GetStaticMesh());
		Rail->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Rail->SetCanEverAffectNavigation(false);
		Rail->SetCastShadow(false);
		Rail->SetVisibility(false);
		Rail->RegisterComponent();
		BridgeRails.Add(Rail);
	}
	AppliedStop = INDEX_NONE - 1;
	if (UGrimInteractableSubsystem* Interactables = GetWorld()->GetSubsystem<UGrimInteractableSubsystem>())
	{
		Interactables->Register(this);
	}
	ApplyState();
}

void AGrimTowerDisc::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		if (UGrimInteractableSubsystem* Interactables = World->GetSubsystem<UGrimInteractableSubsystem>())
		{
			Interactables->Unregister(this);
		}
	}
	Super::EndPlay(EndPlayReason);
}

void AGrimTowerDisc::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AGrimTowerDisc, Move);
}

void AGrimTowerDisc::OnRep_Move()
{
	ApplyState();
}

double AGrimTowerDisc::Now() const
{
	const UWorld* World = GetWorld();
	const AGameStateBase* GameState = World ? World->GetGameState() : nullptr;
	return GameState ? GameState->GetServerWorldTimeSeconds() : (World ? World->GetTimeSeconds() : 0.0);
}

float AGrimTowerDisc::GetCurrentHeight() const
{
	if (!Stops.IsValidIndex(Move.From) || !Stops.IsValidIndex(Move.To))
	{
		return Stops.Num() ? Stops[0].Height : 0.f;
	}
	return FGrimTowerDiscMath::HeightAt(Stops[Move.From].Height, Stops[Move.To].Height, Now() - Move.StartTime, Speed);
}

int32 AGrimTowerDisc::GetStoppedIndex() const
{
	if (!Stops.IsValidIndex(Move.To))
	{
		return Stops.Num() ? 0 : INDEX_NONE;
	}
	if (Move.From == Move.To)
	{
		return Move.To;
	}
	const double Total = FGrimTowerDiscMath::TravelTime(Stops[Move.From].Height, Stops[Move.To].Height, Speed);
	return Now() - Move.StartTime >= Total ? Move.To : INDEX_NONE;
}

void AGrimTowerDisc::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	DiscMesh->SetRelativeLocation(FVector(0.f, 0.f, GetCurrentHeight()));
	ApplyCover();
	ApplyState();
}

void AGrimTowerDisc::ApplyCover()
{
	const bool bClosed = Stops.IsValidIndex(CoverStop) && FGrimTowerDiscMath::IsCoverClosed(GetCurrentHeight(), Stops[CoverStop].Height);
	if (CoverMesh->IsVisible() != bClosed || (CoverMesh->GetCollisionEnabled() != ECollisionEnabled::NoCollision) != bClosed)
	{
		CoverMesh->SetVisibility(bClosed);
		CoverMesh->SetCollisionEnabled(bClosed ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	}
}

void AGrimTowerDisc::ApplyState()
{
	const int32 Stopped = GetStoppedIndex();
	if (Stopped == AppliedStop)
	{
		return;
	}
	AppliedStop = Stopped;
	const FGrimTowerDiscStop* Stop = Stops.IsValidIndex(Stopped) ? &Stops[Stopped] : nullptr;
	const float From = DiscRadius - 20.f;
	const float BridgeLength = Stop ? LandingRadiusOf(*Stop) + 30.f - From : 0.f;
	const bool bLong = Stop && Stop->bBridge && BridgeLength > LongBridge;
	for (int32 i = 0; i < Gates.Num(); ++i)
	{
		const bool bOpen = Stopped == i;
		Gates[i]->SetCollisionEnabled(Stops[i].bBridge && !bOpen ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
		if (GateVisuals.IsValidIndex(i) && GateVisuals[i])
		{
			GateVisuals[i]->SetVisibility(Stops[i].bBridge && !bOpen);
		}
	}
	for (int32 k = 0; k < Fence.Num(); ++k)
	{
		bool bBlock = Stop == nullptr;          // 움직이는 동안은 모두 막는다
		if (Stop && Stop->bBridge)
		{
			const float Yaw = 360.f / FenceCount * k;
			bBlock = FMath::Abs(FMath::FindDeltaAngleDegrees(Yaw, Stop->BridgeYaw)) > (bLong ? 15.5f : 40.f);     // 긴 다리는 다리 폭만 튼다(옆으로 떨어지지 않게)
		}
		Fence[k]->SetCollisionEnabled(bBlock ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	}
	const bool bBridge = Stop && Stop->bBridge;
#if !UE_BUILD_SHIPPING
	// 점검(net_check_tower3.ps1)용: 상태가 바뀔 때만 — 서버 · 클라이언트 모두. 문 = 계단참마다 O 열림 · X 닫힘(막음) · - 다리 없는 곳, 보임 = 놋쇠 문 메시
	FString GateText, VisualText;
	for (int32 i = 0; i < Gates.Num(); ++i)
	{
		GateText += !Stops[i].bBridge ? TEXT("-") : (Gates[i]->GetCollisionEnabled() == ECollisionEnabled::NoCollision ? TEXT("O") : TEXT("X"));
		VisualText += GateVisuals.IsValidIndex(i) && GateVisuals[i] ? (GateVisuals[i]->IsVisible() ? TEXT("X") : TEXT("O")) : TEXT("-");
	}
	UE_LOG(LogTemp, Display, TEXT("GrimTowerDisc[%s] 서는 곳 %d · 문 %s · 문 메시 %s · 빛 다리 %s"), HasAuthority() ? TEXT("Server") : TEXT("Client"),
		Stopped, *GateText, *VisualText, bBridge ? TEXT("켬") : TEXT("끔"));
#endif
	BridgeMesh->SetVisibility(bBridge);
	BridgeMesh->SetCollisionEnabled(bBridge ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	if (bBridge)
	{
		BridgeMesh->SetRelativeLocationAndRotation(FRotator(0.f, Stop->BridgeYaw, 0.f).Vector() * From + FVector(0.f, 0.f, Stop->Height),
			FRotator(0.f, Stop->BridgeYaw, 0.f));
		BridgeMesh->SetRelativeScale3D(FVector(BridgeLength / 100.f, bLong ? LongBridgeWidth / 120.f : 1.f, 1.f));
	}
	for (int32 k = 0; k < BridgeGuards.Num(); ++k)
	{
		BridgeGuards[k]->SetCollisionEnabled(bLong ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
		BridgeRails[k]->SetVisibility(bLong);
		if (bLong)
		{
			const FRotator Yaw(0.f, Stop->BridgeYaw, 0.f);
			const FVector Side = Yaw.RotateVector(FVector(0.f, (k == 0 ? 1.f : -1.f) * LongBridgeWidth * 0.5f, 0.f)) + FVector(0.f, 0.f, Stop->Height);
			BridgeGuards[k]->SetRelativeLocationAndRotation(Yaw.Vector() * (From + BridgeLength * 0.5f) + Side + FVector(0.f, 0.f, 60.f), Yaw);
			BridgeGuards[k]->SetBoxExtent(FVector(BridgeLength * 0.5f, 6.f, 60.f));
			BridgeRails[k]->SetRelativeLocationAndRotation(Yaw.Vector() * From + Side + FVector(0.f, 0.f, 95.f), Yaw);
			BridgeRails[k]->SetRelativeScale3D(FVector((BridgeLength - 30.f) / 100.f, 0.05f, 0.6f));
		}
	}
}

bool AGrimTowerDisc::IsRiding(const APawn* Pawn) const
{
	if (!Pawn)
	{
		return false;
	}
	const FVector Local = GetActorTransform().InverseTransformPosition(Pawn->GetActorLocation());
	return FVector2D(Local.X, Local.Y).Size() < DiscRadius && FMath::Abs(Local.Z - (GetCurrentHeight() + 90.f)) < 120.f;
}

int32 AGrimTowerDisc::NearLanding(const APawn* Pawn, float& OutDist) const
{
	if (!Pawn)
	{
		return INDEX_NONE;
	}
	const FVector Local = GetActorTransform().InverseTransformPosition(Pawn->GetActorLocation());
	int32 Best = INDEX_NONE;
	OutDist = TNumericLimits<float>::Max();
	for (int32 i = 0; i < Stops.Num(); ++i)
	{
		if (FMath::Abs(Local.Z - (Stops[i].Height + 90.f)) > 150.f)
		{
			continue;
		}
		const FVector Gate = FRotator(0.f, Stops[i].BridgeYaw, 0.f).Vector() * LandingRadiusOf(Stops[i]);
		// 다리 없는 곳(대홀 · 지하 1층)은 원판이 앉는 자리 둘레 어디서나
		const float D = Stops[i].bBridge ? FVector2D(Local.X - Gate.X, Local.Y - Gate.Y).Size() : FMath::Max(0.f, FVector2D(Local.X, Local.Y).Size() - DiscRadius);
		if (D < (Stops[i].bBridge ? CallRange : FloorCallRange) && D < OutDist)
		{
			OutDist = D;
			Best = i;
		}
	}
	return Best;
}

bool AGrimTowerDisc::GetInteractionOffer(const APawn* Pawn, FGrimInteractionOffer& OutOffer) const
{
	const int32 Stopped = GetStoppedIndex();
	if (!Pawn || Stops.Num() < 2 || Stopped == INDEX_NONE)
	{
		return false;
	}
	if (IsRiding(Pawn))
	{
		const FVector Local = GetActorTransform().InverseTransformPosition(Pawn->GetActorLocation());
		const int32 Next = FGrimTowerDiscMath::NextStop(Stopped, Stops.Num(), FGrimTowerDiscMath::ButtonAt(FVector2D(Local.X, Local.Y), ButtonRadius, ButtonReach));
		if (Next == INDEX_NONE)
		{
			return false;
		}
		// 층 이름은 지도의 층 이름 그대로(미니맵 · 큰 지도와 같은 말) — 지도가 없는 맵이면 높이
		const UGrimMapSubsystem* Map = GetWorld()->GetSubsystem<UGrimMapSubsystem>();
		TArray<FString> Floors;
		for (const FGrimTowerDiscStop& Stop : Stops)
		{
			const FGrimMapInteriorHit Hit = Map ? Map->FindInteriorAt(GetActorLocation() + FVector(0.f, 0.f, Stop.Height + 50.f)) : FGrimMapInteriorHit();
			Floors.Add(Hit.IsValid() ? Map->GetMapData().Interiors[Hit.Interior].Floors[Hit.Floor].Label.ToString() : FString::Printf(TEXT("%.0f m"), Stop.Height / 100.f));
		}
		OutOffer.Token = Next;
		OutOffer.Distance = 50.f;
		OutOffer.Prompt = FText::FromString(FGrimTowerDiscMath::RidePrompt(Floors, Stopped, Next));
		return true;
	}
	float Dist = 0.f;
	const int32 Landing = NearLanding(Pawn, Dist);
	if (Landing != INDEX_NONE && Landing != Stopped)
	{
		OutOffer.Token = Landing;
		OutOffer.Distance = Dist;
		OutOffer.Prompt = FText::FromString(TEXT("원판 부르기"));
		return true;
	}
	return false;
}

bool AGrimTowerDisc::Interact(APawn* Pawn, int32 Token)
{
	FGrimInteractionOffer Offer;
	if (!HasAuthority() || !GetInteractionOffer(Pawn, Offer) || Offer.Token != Token)
	{
		return false;
	}
	return SendTo(Token);
}

bool AGrimTowerDisc::IsLongBridgeOccupied(int32 StopIndex) const
{
	const FGrimTowerDiscStop& Stop = Stops[StopIndex];
	const float Outer = LandingRadiusOf(Stop);
	if (!Stop.bBridge || Outer - DiscRadius < LongBridge)
	{
		return false;
	}
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		if (const APawn* Pawn = It->IsValid() ? (*It)->GetPawn() : nullptr)
		{
			const FVector Local = FRotator(0.f, Stop.BridgeYaw, 0.f).UnrotateVector(GetActorTransform().InverseTransformPosition(Pawn->GetActorLocation()));
			if (Local.X > DiscRadius && Local.X < Outer && FMath::Abs(Local.Y) < LongBridgeWidth && FMath::Abs(Local.Z - (Stop.Height + 90.f)) < 150.f)
			{
				return true;
			}
		}
	}
	return false;
}

bool AGrimTowerDisc::SendTo(int32 StopIndex)
{
	const int32 Stopped = GetStoppedIndex();
	if (!HasAuthority() || Stopped == INDEX_NONE || !Stops.IsValidIndex(StopIndex) || StopIndex == Stopped || IsLongBridgeOccupied(Stopped))
	{
		return false;
	}
	Move.From = Stopped;
	Move.To = StopIndex;
	Move.StartTime = Now();
	ForceNetUpdate();
	ApplyState();
	return true;
}

#if !UE_BUILD_SHIPPING
static FAutoConsoleCommandWithWorldAndArgs GGrimTowerDiscCommand(
	TEXT("Grim.Tower.Disc"),
	TEXT("마법탑 원판을 그 번호(0 = 지하 1층 · 1 = 대홀 · 2 = 회랑)로 보낸다(서버). 인자 없으면 지금 상태를 로그로"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		if (!World)
		{
			return;
		}
		for (TActorIterator<AGrimTowerDisc> It(World); It; ++It)
		{
			AGrimTowerDisc* Disc = *It;
			if (Args.Num() > 0)
			{
				const int32 Index = FCString::Atoi(*Args[0]);
				const bool bOk = Disc->SendTo(Index);
				UE_LOG(LogTemp, Display, TEXT("Grim.Tower.Disc %d → %s"), Index, bOk ? TEXT("출발") : TEXT("못 감(움직이는 중 · 같은 곳 · 클라이언트)"));
			}
			UE_LOG(LogTemp, Display, TEXT("GrimTowerDisc: 서 있는 곳 %d, 높이 %.0f cm, 서는 곳 %d"), Disc->GetStoppedIndex(), Disc->GetCurrentHeight(), Disc->GetStops().Num());
			return;
		}
		UE_LOG(LogTemp, Warning, TEXT("Grim.Tower.Disc: 원판 없음"));
	}));
#endif
