#include "World/Dungeon/GrimDungeonTicket.h"
#include "World/Dungeon/GrimDungeonMath.h"
#include "World/Dungeon/GrimDungeonSettings.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "Companion/GrimCompanionComponent.h"
#include "Companion/GrimGemew.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureTamingComponent.h"
#include "Creatures/GrimTamerComponent.h"
#include "Creatures/GrimTamingSubsystem.h"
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
	/** 도착 자리의 바닥에서 캡슐 가운데까지(cm) */
	constexpr double StandHeight = 100.0;
	/** 그 사람의 컴퓨터가 레벨을 못 띄우면 이만큼 뒤 그만둔다(초) */
	constexpr float LoadTimeoutSeconds = 30.f;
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
	DOREPLIFETIME_CONDITION(AGrimDungeonTicket, LevelPackage, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(AGrimDungeonTicket, InstanceName, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(AGrimDungeonTicket, Origin, COND_InitialOnly);
}

void AGrimDungeonTicket::SetPlace(const FGrimDungeonRow& Row, const FString& InInstanceName)
{
	LevelPackage = Row.Level;
	InstanceName = InInstanceName;
	Origin = FGrimDungeonMath::GetOrigin(Row.Entrance, GetDefault<UGrimDungeonSettings>()->BelowDistance);
	Exit = Row.Exit;
	ExitYaw = Row.Yaw;
}

void AGrimDungeonTicket::BeginPlay()
{
	Super::BeginPlay();
	if (HasAuthority())
	{
		// 호스트는 서버가 띄운 레벨을 그대로 쓴다
		const APlayerController* Player = Cast<APlayerController>(GetOwner());
		bLevelReady = Player && Player->IsLocalController();
		return;
	}
	if (InstanceName.IsEmpty())
	{
		return;
	}
	ClientLevel = UGrimDungeonSubsystem::LoadLevel(GetWorld(), LevelPackage, InstanceName, Origin);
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

void AGrimDungeonTicket::SetStep(EStep InStep)
{
	Step = InStep;
	StepSeconds = 0.f;
}

void AGrimDungeonTicket::Fade(bool bToBlack) const
{
	if (APlayerController* Player = Cast<APlayerController>(GetOwner()))
	{
		Player->ClientSetCameraFade(true, FColor::Black, bToBlack ? FVector2D(0.0, 1.0) : FVector2D(1.0, 0.0), GetDefault<UGrimDungeonSettings>()->FadeSeconds, false, bToBlack);
	}
}

void AGrimDungeonTicket::Leave(bool bNow)
{
	if (bLeaving || (!bNow && Step != EStep::Inside))
	{
		return;
	}
	bLeaving = true;
	if (bNow)
	{
		MoveNow();
	}
	else
	{
		Fade(true);
		SetStep(EStep::FadingOut);
	}
}

void AGrimDungeonTicket::MoveNow()
{
	using namespace GrimDungeonTicketLocal;
	ACharacter* Character = GetCharacter();
	if (!Character)
	{
		Destroy();
		return;
	}
	SetStep(EStep::Moving);
	const FVector Target = (bLeaving ? Exit : Origin) + FVector(0.0, 0.0, StandHeight);
	const FRotator Facing(0.0, bLeaving ? ExitYaw : 0.f, 0.0);
	// 겹친 사람이 있으면 엔진이 옆으로 비킨다. 그래도 막히면 그 자리에 둔다
	if (!Character->TeleportTo(Target, Facing))
	{
		Character->TeleportTo(Target, Facing, false, true);
	}
	Character->GetCharacterMovement()->StopMovementImmediately();
	Character->GetCharacterMovement()->DisableMovement();
	ClientMoved(Character->GetActorLocation(), Facing.Yaw, !bLeaving);
}

void AGrimDungeonTicket::ClientMoved_Implementation(FVector Target, float Yaw, bool bInDungeon)
{
	using namespace GrimDungeonTicketLocal;
	if (ACharacter* Character = GetCharacter())
	{
		Character->SetActorLocation(Target, false, nullptr, ETeleportType::TeleportPhysics);
		Character->GetCharacterMovement()->StopMovementImmediately();
		Character->GetCharacterMovement()->DisableMovement();
		Character->GetController()->SetControlRotation(FRotator(0.0, Yaw, 0.0));
	}
	UE_LOG(LogGrimDungeon, Display, TEXT("옮겨짐 — 보이는 레벨 조각 %d"), NumVisibleLevels(GetWorld()));
	// 실내는 밖이 낮이어도 어둡다. 높이 안개는 아래로 갈수록 짙어져 2 km 아래에서는 화면을 다 덮는다
	SetSkyHidden(bInDungeon);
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
		StepSeconds += DeltaSeconds;
		const UGrimDungeonSubsystem* Dungeon = GetWorld()->GetSubsystem<UGrimDungeonSubsystem>();
		if (Step == EStep::Loading && bLevelReady && Dungeon->IsLevelVisible())
		{
			Fade(true);
			SetStep(EStep::FadingOut);
		}
		else if (Step == EStep::Loading && StepSeconds > LoadTimeoutSeconds)
		{
			UE_LOG(LogGrimDungeon, Warning, TEXT("[Server] %s 의 던전 레벨이 %.0f 초 안에 안 떴다 — 그만둔다"), *GetNameSafe(GetOwner()), LoadTimeoutSeconds);
			Destroy();
			return;
		}
		else if (Step == EStep::FadingOut && StepSeconds >= GetDefault<UGrimDungeonSettings>()->FadeSeconds)
		{
			MoveNow();
		}
		else if (Step == EStep::Inside && GetCharacter() && !UGrimDungeonSubsystem::IsInDungeon(GetCharacter()))
		{
			// 쓰러져 밖에서 일어났다(침대 · 탑 방)
			UE_LOG(LogGrimDungeon, Display, TEXT("[Server] %s 가 던전 밖에서 일어났다"), *GetNameSafe(GetOwner()));
			BringCompanions();
			Destroy();
			return;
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
	LastMoveSeconds = StepSeconds;
	Fade(false);
	if (const ACharacter* Character = GetCharacter())
	{
		Character->GetCharacterMovement()->SetDefaultMovementMode();
		BringCompanions();
	}
}

void AGrimDungeonTicket::BringCompanions() const
{
	ACharacter* Character = GetCharacter();
	UGrimTamerComponent* Tamer = UGrimTamerComponent::FindForActor(Character);
	if (!Tamer)
	{
		return;
	}
	for (AGrimCreature* Creature : GetWorld()->GetSubsystem<UGrimTamingSubsystem>()->GetOwnedCreatures(Tamer->GetPlayerId()))
	{
		// 기다리라고 한 생물도 던전 안에 두고 나오지는 않는다(레벨이 내려가면 떨어진다)
		if (Creature->GetTaming()->GetCommand() == EGrimTamedCommand::Follow || UGrimDungeonSubsystem::IsInDungeon(Creature))
		{
			const FVector Beside = Character->GetActorLocation() - Character->GetActorForwardVector() * 150.0;
			if (!Creature->TeleportTo(Beside, Character->GetActorRotation()))
			{
				Creature->TeleportTo(Character->GetActorLocation(), Character->GetActorRotation(), false, true);
			}
		}
	}
	if (const UGrimCompanionComponent* Companion = UGrimCompanionComponent::FindForActor(Character); Companion && Companion->GetGemew())
	{
		Companion->GetGemew()->ServerTeleportToOwner();
	}
}

void AGrimDungeonTicket::ServerSettled_Implementation(float Drop, bool bOnGround)
{
	LastDrop = Drop;
	SetStep(EStep::Inside);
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
