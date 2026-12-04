#include "World/Dungeon/GrimDungeonTicket.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "Environment/GrimSkyController.h"
#include "Engine/LevelStreamingDynamic.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformMemory.h"
#include "Net/UnrealNetwork.h"

DEFINE_LOG_CATEGORY(LogGrimDungeon);

namespace GrimDungeonTicketLocal
{
	/** 이 컴퓨터에 지금 보이는 레벨 조각 수 — 바깥 땅이 내려갔다 올라오는지 */
	int32 NumVisibleLevels(const UWorld* World)
	{
		int32 Count = 0;
		for (const ULevelStreaming* Streaming : World->GetStreamingLevels())
		{
			Count += Streaming && Streaming->IsLevelVisible() ? 1 : 0;
		}
		return Count;
	}

	/** 바닥을 찾는 깊이(cm) · 도착한 뒤 떨어지는지 보는 시간(초) */
	constexpr double FloorProbeDepth = 500.0;
	constexpr float SettleSeconds = 1.f;
	/** 던전 원점에서 이 안이면 실내(cm) — 띄우는 자리는 2 km 넘게 떨어져 있다 */
	constexpr double DungeonRadius = 100000.0;
}

AGrimDungeonTicket::AGrimDungeonTicket()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	bOnlyRelevantToOwner = true;
	SetNetUpdateFrequency(20.f);
}

void AGrimDungeonTicket::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(AGrimDungeonTicket, InstanceName, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(AGrimDungeonTicket, Origin, COND_InitialOnly);
}

void AGrimDungeonTicket::SetPlace(const FString& InInstanceName, const FVector& InOrigin)
{
	InstanceName = InInstanceName;
	Origin = InOrigin;
}

void AGrimDungeonTicket::BeginPlay()
{
	Super::BeginPlay();
	if (HasAuthority())
	{
		MoveStartSeconds = GetWorld()->GetRealTimeSeconds();
		// 호스트는 서버가 띄운 레벨을 그대로 쓴다
		const APlayerController* Player = Cast<APlayerController>(GetOwner());
		bLevelReady = Player && Player->IsLocalController();
		return;
	}
	if (InstanceName.IsEmpty())
	{
		return;
	}
	ClientLevel = UGrimDungeonSubsystem::LoadLevel(GetWorld(), InstanceName, Origin);
	if (ClientLevel)
	{
		ClientLevel->OnLevelShown.AddDynamic(this, &ThisClass::HandleLevelShown);
	}
}

void AGrimDungeonTicket::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (ClientLevel)
	{
		ClientLevel->SetIsRequestingUnloadAndRemoval(true);
	}
	SetSkyHidden(false);
	Super::EndPlay(EndPlayReason);
}

void AGrimDungeonTicket::SetSkyHidden(bool bHide)
{
	if (bSkyHidden != bHide)
	{
		bSkyHidden = bHide;
		for (TActorIterator<AGrimSkyController> It(GetWorld()); It; ++It)
		{
			It->SetActorHiddenInGame(bHide);
		}
	}
}

ACharacter* AGrimDungeonTicket::GetCharacter() const
{
	const AController* Controller = Cast<AController>(GetOwner());
	return Controller ? Cast<ACharacter>(Controller->GetPawn()) : nullptr;
}

void AGrimDungeonTicket::HandleLevelShown()
{
	ServerLevelReady();
}

void AGrimDungeonTicket::ServerLevelReady_Implementation()
{
	bLevelReady = true;
}

void AGrimDungeonTicket::Leave(const FVector& Entrance)
{
	if (!bLeaving)
	{
		bLeaving = true;
		LastMoveSeconds = 0.f;
		MoveStartSeconds = GetWorld()->GetRealTimeSeconds();
		MoveTo(Entrance);
	}
}

void AGrimDungeonTicket::MoveTo(const FVector& Target)
{
	ACharacter* Character = GetCharacter();
	if (!Character)
	{
		return;
	}
	bMoving = true;
	bSettled = false;
	// 겹친 사람이 있으면 엔진이 옆으로 비킨다. 그래도 막히면 그 자리에 둔다
	if (!Character->TeleportTo(Target, Character->GetActorRotation()))
	{
		Character->TeleportTo(Target, Character->GetActorRotation(), false, true);
	}
	Character->GetCharacterMovement()->StopMovementImmediately();
	Character->GetCharacterMovement()->DisableMovement();
	ClientMoved(Character->GetActorLocation());
}

void AGrimDungeonTicket::ClientMoved_Implementation(FVector Target)
{
	using namespace GrimDungeonTicketLocal;
	if (ACharacter* Character = GetCharacter())
	{
		Character->SetActorLocation(Target, false, nullptr, ETeleportType::TeleportPhysics);
		Character->GetCharacterMovement()->StopMovementImmediately();
		Character->GetCharacterMovement()->DisableMovement();
	}
	UE_LOG(LogGrimDungeon, Display, TEXT("옮겨짐 — 보이는 레벨 조각 %d"), NumVisibleLevels(GetWorld()));
	// 실내는 밖이 낮이어도 어둡다. 높이 안개는 아래로 갈수록 짙어져 2 km 아래에서는 화면을 다 덮는다
	SetSkyHidden(FVector::Dist(Target, Origin) < DungeonRadius);
	ArrivalTarget = Target;
	ArrivalSeconds = 0.f;
	LowestZ = Target.Z;
	Arrival = EArrival::WaitingFloor;
}

void AGrimDungeonTicket::Tick(float DeltaSeconds)
{
	using namespace GrimDungeonTicketLocal;
	Super::Tick(DeltaSeconds);

	if (HasAuthority())
	{
		if (!GetOwner())
		{
			Destroy(); // 접속이 끊겼다
			return;
		}
		const UGrimDungeonSubsystem* Dungeon = GetWorld()->GetSubsystem<UGrimDungeonSubsystem>();
		if (!bMoving && !bSettled && !bLeaving && bLevelReady && Dungeon && Dungeon->IsLevelVisible())
		{
			MoveTo(Origin + FVector(0.0, 0.0, 100.0));
		}
	}

	ACharacter* Character = Arrival == EArrival::None ? nullptr : GetCharacter();
	if (!Character)
	{
		return;
	}
	ArrivalSeconds += DeltaSeconds;
	if (Arrival == EArrival::WaitingFloor)
	{
		FHitResult Hit;
		const FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimDungeonFloor), false, Character);
		if (GetWorld()->LineTraceSingleByChannel(Hit, ArrivalTarget, ArrivalTarget - FVector(0.0, 0.0, FloorProbeDepth), ECC_Pawn, Params))
		{
			Character->GetCharacterMovement()->SetDefaultMovementMode();
			UE_LOG(LogGrimDungeon, Display, TEXT("바닥 %s — %.2f 초, 보이는 레벨 조각 %d"), *GetNameSafe(Hit.GetActor()), ArrivalSeconds, NumVisibleLevels(GetWorld()));
			ServerFloorFound();
			Arrival = EArrival::Settling;
			ArrivalSeconds = 0.f;
		}
		return;
	}
	LowestZ = FMath::Min(LowestZ, Character->GetActorLocation().Z);
	if (ArrivalSeconds >= SettleSeconds)
	{
		Arrival = EArrival::None;
		ServerSettled(static_cast<float>(ArrivalTarget.Z - LowestZ), Character->GetCharacterMovement()->IsMovingOnGround());
	}
}

void AGrimDungeonTicket::ServerFloorFound_Implementation()
{
	LastMoveSeconds = static_cast<float>(GetWorld()->GetRealTimeSeconds() - MoveStartSeconds);
	if (const ACharacter* Character = GetCharacter())
	{
		Character->GetCharacterMovement()->SetDefaultMovementMode();
	}
}

void AGrimDungeonTicket::ServerSettled_Implementation(float Drop, bool bOnGround)
{
	LastDrop = Drop;
	bMoving = false;
	bSettled = true;
	const ACharacter* Character = GetCharacter();
	UE_LOG(LogGrimDungeon, Display, TEXT("[Server] %s %s — %.2f 초, 떨어짐 %.0f cm, 땅 위 %d, 자리 %s"), bLeaving ? TEXT("나옴") : TEXT("들어감"),
		*GetNameSafe(GetOwner()), LastMoveSeconds, Drop, bOnGround ? 1 : 0, Character ? *Character->GetActorLocation().ToCompactString() : TEXT("?"));
	if (bLeaving)
	{
		Destroy();
	}
}

void AGrimDungeonTicket::RequestReport()
{
	LastReport.Reset();
	ClientRequestReport();
}

void AGrimDungeonTicket::ClientRequestReport_Implementation()
{
	ServerReport(UGrimDungeonSubsystem::DescribeState(GetWorld()), static_cast<int32>(FPlatformMemory::GetStats().UsedPhysical / (1024 * 1024)));
}

void AGrimDungeonTicket::ServerReport_Implementation(const FString& State, int32 MemoryMB)
{
	LastReport = State;
	LastReportMemoryMB = MemoryMB;
}
