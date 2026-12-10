#include "World/Dungeon/GrimDungeonArena.h"
#include "World/Dungeon/GrimDungeonDoor.h"
#include "World/Dungeon/GrimDungeonSettings.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "World/Dungeon/GrimDungeonTicket.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureTamingComponent.h"
#include "Factions/Hunters/GrimHunter.h"
#include "Magic/GrimSpellAbility.h"
#include "Survival/GrimSurvivalTags.h"
#include "AbilitySystemComponent.h"
#include "Components/BoxComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "Net/UnrealNetwork.h"
#include "EngineUtils.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"

namespace GrimDungeonArenaLocal
{
	/** 이만큼(초)마다 살핀다 */
	constexpr float ScanInterval = 0.25f;
}

AGrimDungeonArena::AGrimDungeonArena()
{
	PrimaryActorTick.bCanEverTick = true;
	// 잠김 · 남은 적 수만(HUD). 맵에 놓인 방이라 늘 보인다
	bReplicates = true;
	bAlwaysRelevant = true;
	SetNetUpdateFrequency(4.f);
	Area = CreateDefaultSubobject<UBoxComponent>(TEXT("Area"));
	SetRootComponent(Area);
	Area->InitBoxExtent(FVector(1200.f, 1200.f, 400.f));
	// 살필 때 직접 겹침을 묻는다 — 상자 자체는 아무것도 막지 않는다
	Area->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Area->SetGenerateOverlapEvents(false);
	Area->SetCanEverAffectNavigation(false);
	Area->ShapeColor = FColor(255, 90, 40);
}

void AGrimDungeonArena::BeginPlay()
{
	Super::BeginPlay();
	// 서버만 — 클라이언트는 문이 복제되는 것만 본다
	SetActorTickEnabled(HasAuthority());
}

void AGrimDungeonArena::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	ScanAccum += DeltaSeconds;
	if (ScanAccum >= GrimDungeonArenaLocal::ScanInterval)
	{
		Evaluate(ScanAccum);
		ScanAccum = 0.f;
	}
}

bool AGrimDungeonArena::IsLiveEnemy(const AActor* Actor)
{
	if (const AGrimHunter* Hunter = Cast<AGrimHunter>(Actor))
	{
		return IsValid(Hunter) && !Hunter->IsDown();
	}
	if (const AGrimCreature* Creature = Cast<AGrimCreature>(Actor))
	{
		const UGrimCreatureTamingComponent* Taming = Creature->GetTaming();
		return IsValid(Creature) && !Creature->IsDead() && !(Taming && Taming->IsTamed());
	}
	return false;
}

bool AGrimDungeonArena::IsStandingPlayer(const AActor* Actor)
{
	const APawn* Pawn = Cast<APawn>(Actor);
	if (!IsValid(Pawn) || !Pawn->GetPlayerState() || Cast<AGrimCreature>(Pawn))
	{
		return false;
	}
	const UAbilitySystemComponent* ASC = UGrimSpellAbility::FindTargetASC(const_cast<APawn*>(Pawn));
	return !(ASC && ASC->HasMatchingGameplayTag(GrimSurvivalTags::Status_Downed));
}

int32 AGrimDungeonArena::NumEnemiesAlive() const
{
	int32 Count = 0;
	for (const TWeakObjectPtr<AActor>& Enemy : Enemies)
	{
		Count += IsLiveEnemy(Enemy.Get()) ? 1 : 0;
	}
	return Count;
}

int32 AGrimDungeonArena::CountPlayersInDungeon(const UWorld* World)
{
	int32 Count = 0;
	for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
	{
		const APawn* Pawn = It->Get() ? It->Get()->GetPawn() : nullptr;
		Count += IsStandingPlayer(Pawn) && UGrimDungeonSubsystem::IsInDungeon(Pawn) ? 1 : 0;
	}
	return Count;
}

bool AGrimDungeonArena::IsInside(const FVector& Location) const
{
	const FVector Local = Area->GetComponentTransform().InverseTransformPosition(Location);
	const FVector Extent = Area->GetUnscaledBoxExtent();
	return FMath::Abs(Local.X) <= Extent.X && FMath::Abs(Local.Y) <= Extent.Y && FMath::Abs(Local.Z) <= Extent.Z;
}

void AGrimDungeonArena::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AGrimDungeonArena, bRepLocked);
	DOREPLIFETIME(AGrimDungeonArena, RepEnemiesLeft);
}

FVector AGrimDungeonArena::ClampInside(const FVector& Location, float Margin) const
{
	const FTransform& Transform = Area->GetComponentTransform();
	const FVector Extent = Area->GetUnscaledBoxExtent();
	FVector Local = Transform.InverseTransformPosition(Location);
	Local.X = FMath::Clamp(Local.X, -FMath::Max(0.f, Extent.X - Margin), FMath::Max(0.f, Extent.X - Margin));
	Local.Y = FMath::Clamp(Local.Y, -FMath::Max(0.f, Extent.Y - Margin), FMath::Max(0.f, Extent.Y - Margin));
	Local.Z = FMath::Clamp(Local.Z, -Extent.Z, Extent.Z);
	return Transform.TransformPosition(Local);
}

AGrimDungeonArena* AGrimDungeonArena::FindForEnemy(UWorld* World, const AActor* Enemy)
{
	if (!World || !Enemy || Enemy->Tags.IsEmpty())
	{
		return nullptr;
	}
	for (TActorIterator<AGrimDungeonArena> It(World); It; ++It)
	{
		if (!It->EnemyTag.IsNone() && Enemy->Tags.Contains(It->EnemyTag))
		{
			return *It;
		}
	}
	return nullptr;
}

const AGrimDungeonArena* AGrimDungeonArena::FindLockedAt(UWorld* World, const FVector& Location)
{
	if (!World)
	{
		return nullptr;
	}
	for (TActorIterator<AGrimDungeonArena> It(World); It; ++It)
	{
		if (It->IsLocked() && It->IsInside(Location))
		{
			return *It;
		}
	}
	return nullptr;
}

void AGrimDungeonArena::FindTagged(TArray<AActor*>& OutTagged) const
{
	if (EnemyTag.IsNone())
	{
		return;
	}
	for (TActorIterator<APawn> It(GetWorld()); It; ++It)
	{
		if (It->Tags.Contains(EnemyTag) && IsLiveEnemy(*It))
		{
			OutTagged.Add(*It);
		}
	}
}

void AGrimDungeonArena::CallIn(AActor* Enemy) const
{
	// 사냥꾼은 집(표지 = 발 자리)으로, 집이 방 밖이거나 없으면 방 가운데로. 높이는 발 + 캡슐 반
	FVector Feet = Enemy->GetActorLocation();
	float HalfHeight = 0.f;
	if (const ACharacter* Character = Cast<ACharacter>(Enemy))
	{
		HalfHeight = Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		Feet.Z -= HalfHeight;
	}
	if (const AGrimHunter* Hunter = Cast<AGrimHunter>(Enemy))
	{
		Feet = Hunter->GetHome();
	}
	FVector To = Feet + FVector(0.f, 0.f, HalfHeight + 2.f);
	if (!IsInside(To))
	{
		const FVector Center = Area->GetComponentLocation();
		To = FVector(Center.X, Center.Y, To.Z);
	}
	const FVector From = Enemy->GetActorLocation();
	Enemy->TeleportTo(To, Enemy->GetActorRotation());
	UE_LOG(LogGrimDungeon, Display, TEXT("[Server] 싸움 방 %s — 방 밖의 %s 를 불러들임(%s → %s)"), *GetName(), *Enemy->GetName(), *From.ToCompactString(), *Enemy->GetActorLocation().ToCompactString());
}

void AGrimDungeonArena::Scan(int32& OutPlayersInside, TArray<AActor*>& OutEnemiesInside) const
{
	OutPlayersInside = 0;
	TArray<FOverlapResult> Overlaps;
	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(ECC_Pawn);
	GetWorld()->OverlapMultiByObjectType(Overlaps, Area->GetComponentLocation(), Area->GetComponentQuat(),
		Objects, FCollisionShape::MakeBox(Area->GetScaledBoxExtent()));
	TSet<AActor*> Seen;
	for (const FOverlapResult& Overlap : Overlaps)
	{
		AActor* Actor = Overlap.GetActor();
		if (!Actor || Seen.Contains(Actor))
		{
			continue;
		}
		Seen.Add(Actor);
		if (IsStandingPlayer(Actor))
		{
			++OutPlayersInside;
		}
		else if (IsLiveEnemy(Actor))
		{
			OutEnemiesInside.Add(Actor);
		}
	}
}

void AGrimDungeonArena::Evaluate(float DeltaSeconds)
{
	if (!HasAuthority() || ArenaState == EArena::Cleared)
	{
		return;
	}
	int32 PlayersInside = 0;
	TArray<AActor*> Inside;
	Scan(PlayersInside, Inside);
	// 방에서 본 적을 센다(잠근 뒤 들어온 적 · 대장이 부른 추적자도). 쓰러진 적은 그대로 두고 세지 않는다
	for (AActor* Enemy : Inside)
	{
		Enemies.AddUnique(Enemy);
	}
	// 이 방 태그를 단 적은 어디 있든 센다
	TArray<AActor*> Tagged;
	FindTagged(Tagged);
	for (AActor* Enemy : Tagged)
	{
		Enemies.AddUnique(Enemy);
	}
	Enemies.RemoveAll([](const TWeakObjectPtr<AActor>& Enemy) { return !Enemy.IsValid(); });

	StepSeconds += DeltaSeconds;
	EmptySeconds = PlayersInside > 0 ? 0.f : EmptySeconds + DeltaSeconds;

	const UGrimDungeonSettings* Settings = GetDefault<UGrimDungeonSettings>();
	FGrimDungeonMath::FArenaInput In;
	In.PlayersInside = PlayersInside;
	In.PlayersInDungeon = CountPlayersInDungeon(GetWorld());
	In.EnemiesAlive = NumEnemiesAlive();
	In.StepSeconds = StepSeconds;
	In.EmptySeconds = EmptySeconds;
	In.GraceSeconds = Settings->ArenaLockGraceSeconds;
	In.EmptyResetSeconds = Settings->ArenaEmptyResetSeconds;
	const EArena Next = FGrimDungeonMath::NextArena(ArenaState, In);
	if (Next == EArena::Locked && ArenaState != EArena::Locked)
	{
		// 잠글 때 방 밖에 있는 적은 이 싸움에서 뺀다(문 밖에 남아 끝나지 않는 싸움이 되지 않게). 그 뒤 들어오면 다시 센다
		// 이 방 태그를 단 적은 빼지 않고 방 안으로 불러들인다
		Enemies.Reset();
		for (AActor* Enemy : Inside)
		{
			Enemies.Add(Enemy);
		}
		for (AActor* Enemy : Tagged)
		{
			if (!Inside.Contains(Enemy))
			{
				CallIn(Enemy);
				Enemies.AddUnique(Enemy);
			}
		}
	}
	else if (ArenaState == EArena::Locked)
	{
		// 잠긴 동안 상자 밖의 이 방 적(잠근 뒤 대장이 부른 부하가 벽 너머에 선 것 등)도 불러들인다 — 못 잡는 적이 방을 막지 않게
		for (AActor* Enemy : Tagged)
		{
			if (!IsInside(Enemy->GetActorLocation()))
			{
				CallIn(Enemy);
			}
		}
	}
	if (Next != ArenaState)
	{
		SetArenaState(Next);
	}
	const bool bLocked = ArenaState == EArena::Locked;
	const int32 Left = bLocked ? NumEnemiesAlive() : 0;
	if (bLocked != bRepLocked || Left != RepEnemiesLeft)
	{
		bRepLocked = bLocked;
		RepEnemiesLeft = Left;
		ForceNetUpdate();
	}
}

void AGrimDungeonArena::SetArenaState(EArena NewState)
{
	const EArena Old = ArenaState;
	ArenaState = NewState;
	StepSeconds = 0.f;
	switch (NewState)
	{
	case EArena::Locked:
		for (AGrimDungeonDoor* Door : LockDoors)
		{
			if (Door)
			{
				Door->SetOpen(false);
			}
		}
		UE_LOG(LogGrimDungeon, Display, TEXT("[Server] 싸움 방 %s 잠김 — 적 %d"), *GetName(), NumEnemiesAlive());
		break;
	case EArena::Cleared:
		for (AGrimDungeonDoor* Door : LockDoors)
		{
			if (Door)
			{
				Door->SetOpen(true);
			}
		}
		for (AGrimDungeonDoor* Door : OpenOnClear)
		{
			if (Door)
			{
				Door->SetOpen(true);
			}
		}
		UE_LOG(LogGrimDungeon, Display, TEXT("[Server] 싸움 방 %s 끝 — 문 %d · 장치 %d 열림"), *GetName(), LockDoors.Num(), OpenOnClear.Num());
		break;
	case EArena::Idle:
		if (Old == EArena::Locked)
		{
			for (AGrimDungeonDoor* Door : LockDoors)
			{
				if (Door)
				{
					Door->SetOpen(true);
				}
			}
			UE_LOG(LogGrimDungeon, Display, TEXT("[Server] 싸움 방 %s 빈 채 — 문을 다시 연다"), *GetName());
		}
		break;
	default:
		break;
	}
}
