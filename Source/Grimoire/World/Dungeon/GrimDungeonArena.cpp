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
	bReplicates = false;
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
		Enemies.Reset();
		for (AActor* Enemy : Inside)
		{
			Enemies.Add(Enemy);
		}
	}
	if (Next != ArenaState)
	{
		SetArenaState(Next);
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
