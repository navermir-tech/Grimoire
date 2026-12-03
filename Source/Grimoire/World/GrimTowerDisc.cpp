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

int32 FGrimTowerDiscMath::NextStop(int32 Current, int32 NumStops, float ViewPitch, float PitchDown)
{
	if (NumStops < 2 || Current < 0 || Current >= NumStops)
	{
		return INDEX_NONE;
	}
	const bool bDown = ViewPitch < PitchDown;
	if (Current == 0)
	{
		return 1;
	}
	if (Current == NumStops - 1)
	{
		return Current - 1;
	}
	return bDown ? Current - 1 : Current + 1;
}

FString FGrimTowerDiscMath::RidePrompt(const TArray<FString>& Floors, int32 Current, int32 Next)
{
	if (!Floors.IsValidIndex(Current) || !Floors.IsValidIndex(Next))
	{
		return FString();
	}
	const bool bUp = Next > Current;
	FString Text = FString::Printf(TEXT("원판 %s — %s"), bUp ? TEXT("위 층으로") : TEXT("아래 층으로"), *Floors[Next]);
	// 가운데 층에서는 다른 쪽으로 가는 법도 같이 알린다 — 글이 없으면 처음 온 사람은 앞을 본 채 눌러 위로만 간다
	const int32 Other = bUp ? Current - 1 : Current + 1;
	if (Floors.IsValidIndex(Other))
	{
		Text += FString::Printf(TEXT(" (%s %s)"), bUp ? TEXT("발밑을 내려다보면 아래 층") : TEXT("앞을 보면 위 층"), *Floors[Other]);
	}
	return Text;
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
}

void AGrimTowerDisc::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	DiscMesh->SetRelativeLocation(FVector(0.f, 0.f, Stops.Num() ? Stops[0].Height : 0.f));
	BridgeMesh->SetVisibility(false);
}

void AGrimTowerDisc::BeginPlay()
{
	Super::BeginPlay();
	// 계단참 문(원판이 없을 때 우물 쪽 난간 틈을 막는다) · 원판 둘레 울타리 — 보이지 않는 벽, 모든 기계에 같게 만든다
	for (int32 i = 0; i < Stops.Num(); ++i)
	{
		UBoxComponent* Gate = NewObject<UBoxComponent>(this, *FString::Printf(TEXT("Gate_%d"), i));
		Gate->SetupAttachment(Root);
		Gate->RegisterComponent();
		const FVector Dir = FRotator(0.f, Stops[i].BridgeYaw, 0.f).Vector();
		Gate->SetRelativeLocationAndRotation(Dir * (LandingRadius + 12.f) + FVector(0.f, 0.f, Stops[i].Height + 60.f), FRotator(0.f, Stops[i].BridgeYaw, 0.f));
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
			Visual->SetRelativeLocationAndRotation(Dir * LandingRadius + FVector(0.f, 0.f, Stops[i].Height), FRotator(0.f, Stops[i].BridgeYaw, 0.f));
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
	ApplyState();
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
			bBlock = FMath::Abs(FMath::FindDeltaAngleDegrees(Yaw, Stop->BridgeYaw)) > 40.f;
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
		const float From = DiscRadius - 20.f;
		const float Length = LandingRadius + 30.f - From;
		BridgeMesh->SetRelativeLocationAndRotation(FRotator(0.f, Stop->BridgeYaw, 0.f).Vector() * From + FVector(0.f, 0.f, Stop->Height),
			FRotator(0.f, Stop->BridgeYaw, 0.f));
		BridgeMesh->SetRelativeScale3D(FVector(Length / 100.f, 1.f, 1.f));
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
		if (!Stops[i].bBridge || FMath::Abs(Local.Z - (Stops[i].Height + 90.f)) > 150.f)
		{
			continue;
		}
		const FVector Gate = FRotator(0.f, Stops[i].BridgeYaw, 0.f).Vector() * LandingRadius;
		const float D = FVector2D(Local.X - Gate.X, Local.Y - Gate.Y).Size();
		if (D < CallRange && D < OutDist)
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
		const float Pitch = FRotator::NormalizeAxis(Pawn->GetControlRotation().Pitch);
		const int32 Next = FGrimTowerDiscMath::NextStop(Stopped, Stops.Num(), Pitch);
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

bool AGrimTowerDisc::SendTo(int32 StopIndex)
{
	const int32 Stopped = GetStoppedIndex();
	if (!HasAuthority() || Stopped == INDEX_NONE || !Stops.IsValidIndex(StopIndex) || StopIndex == Stopped)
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
	TEXT("마법탑 원판을 그 번호(0 = 대홀)로 보낸다(서버). 인자 없으면 지금 상태를 로그로"),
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
