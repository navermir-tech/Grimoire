#include "Creatures/Breeding/GrimBreedingPen.h"
#include "Creatures/Breeding/GrimBreedingOrderComponent.h"
#include "Creatures/Breeding/GrimBreedingSettings.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureBox.h"
#include "Creatures/GrimCreatureSettings.h"
#include "Creatures/GrimCreatureSpecies.h"
#include "Creatures/GrimCreatureStorageComponent.h"
#include "Creatures/GrimCreatureTamingComponent.h"
#include "Creatures/GrimTamerComponent.h"
#include "Creatures/GrimTamingMath.h"
#include "Base/GrimBaseCore.h"
#include "Base/GrimBaseSubsystem.h"
#include "Base/GrimBaseVisuals.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerState.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

#define LOCTEXT_NAMESPACE "GrimBreedingPen"

const FName AGrimBreedingPen::TabId(TEXT("Breeding"));

namespace GrimBreedingPenLocal // 유니티 빌드 이름 충돌 방지
{
	const TCHAR* SexName(EGrimCreatureSex Sex)
	{
		return Sex == EGrimCreatureSex::Male ? TEXT("수") : TEXT("암");
	}
}

AGrimBreedingPen::AGrimBreedingPen()
{
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereMesh(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	// 낮은 나무 울 180 × 140 × 40, 안에 짚 바닥과 둥지 하나(임시 도형 — 다른 시설과 같은 방식).
	GrimBaseVisuals::ShapeAsBox(Body, FVector(0.f, 0.f, 20.f), FVector(90.f, 70.f, 20.f));
	Straw = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Straw"));
	Straw->SetupAttachment(Root);
	Straw->SetStaticMesh(CubeMesh.Object);
	GrimBaseVisuals::ShapeAsBox(Straw, FVector(0.f, 0.f, 42.f), FVector(82.f, 62.f, 3.f));
	Straw->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Nest = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Nest"));
	Nest->SetupAttachment(Root);
	Nest->SetStaticMesh(SphereMesh.Object);
	Nest->SetRelativeLocation(FVector(0.f, 0.f, 52.f));
	Nest->SetRelativeScale3D(FVector(0.35f, 0.35f, 0.2f));
	Nest->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Nest->SetVisibility(false);
	BodyColor = FLinearColor(0.46f, 0.32f, 0.16f);
}

void AGrimBreedingPen::BeginPlay()
{
	Super::BeginPlay();
	GrimBaseVisuals::SetColor(Straw, FLinearColor(0.78f, 0.66f, 0.32f));
	RefreshNest();
	if (HasAuthority())
	{
		LastTickTime = GetWorld()->GetTimeSeconds();
		GetWorldTimerManager().SetTimer(PenTimer, this, &AGrimBreedingPen::TickPen, UGrimBreedingSettings::Get()->Tuning.TickSeconds, true);
	}
}

void AGrimBreedingPen::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	GetWorldTimerManager().ClearTimer(PenTimer);
	if (HasAuthority() && EndPlayReason == EEndPlayReason::Destroyed && State == EGrimBreedingState::Waiting)
	{
		// 부서짐 · 철거: 기다리던 새끼는 마지막으로 보관함에 넣어 본다. 안 되면 사라진다(생물 상자와 같은 규칙).
		if (!TryDeliver())
		{
			UE_LOG(LogGrimCreatures, Warning, TEXT("[Server] 번식장 %s 가 없어져 기다리던 새끼 %s seed=%d 를 옮길 곳이 없다 — 사라짐"), *GetName(),
				*WaitingChild.Instance.SpeciesId.ToString(), WaitingChild.Instance.Seed);
		}
	}
	Super::EndPlay(EndPlayReason);
}

void AGrimBreedingPen::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AGrimBreedingPen, State);
	DOREPLIFETIME(AGrimBreedingPen, SpeciesId);
	DOREPLIFETIME(AGrimBreedingPen, MotherSeed);
	DOREPLIFETIME(AGrimBreedingPen, FatherSeed);
	DOREPLIFETIME(AGrimBreedingPen, OwnerId);
	DOREPLIFETIME(AGrimBreedingPen, ElapsedSeconds);
	DOREPLIFETIME(AGrimBreedingPen, TotalSeconds);
	DOREPLIFETIME(AGrimBreedingPen, PauseBlock);
	DOREPLIFETIME(AGrimBreedingPen, bParentMissing);
	DOREPLIFETIME(AGrimBreedingPen, WaitingChild);
	DOREPLIFETIME(AGrimBreedingPen, LastChild);
	DOREPLIFETIME(AGrimBreedingPen, ChildCount);
}

void AGrimBreedingPen::OnRep_Pen()
{
	RefreshNest();
	OnPenChanged.Broadcast(this);
}

void AGrimBreedingPen::MarkChanged()
{
	RefreshNest();
	ForceNetUpdate();
	OnPenChanged.Broadcast(this);
}

void AGrimBreedingPen::RefreshNest()
{
	if (!Nest)
	{
		return;
	}
	// 둥지: 번식 중이면 짚 색, 새끼가 기다리면 새끼의 첫 영역 색.
	Nest->SetVisibility(State != EGrimBreedingState::Empty);
	const FLinearColor Color = State == EGrimBreedingState::Waiting && WaitingChild.Instance.Colors.Num() > 0
		? WaitingChild.Instance.Colors[0].Color : FLinearColor(0.62f, 0.5f, 0.26f);
	GrimBaseVisuals::SetColor(Nest, Color);
}

// ───────────────────────── 읽기 ─────────────────────────

bool AGrimBreedingPen::IsUsing(FName InSpeciesId, int32 Seed) const
{
	return State != EGrimBreedingState::Empty && State != EGrimBreedingState::Waiting && SpeciesId == InSpeciesId && (MotherSeed == Seed || FatherSeed == Seed);
}

bool AGrimBreedingPen::IsBoxInReach(const AGrimCreatureBox& Box) const
{
	const UGrimBaseSubsystem* Bases = UGrimBaseSubsystem::Get(this);
	if (const AGrimBaseCore* Core = Bases ? Bases->FindBaseAt(GetActorLocation()) : nullptr)
	{
		return Core->IsInside(Box.GetActorLocation());
	}
	return FVector::Dist(Box.GetActorLocation(), GetActorLocation()) <= UGrimBreedingSettings::Get()->Tuning.CandidateRadius;
}

TArray<FGrimBreedingCandidate> AGrimBreedingPen::GatherCandidates(const FString& OwnerFilter) const
{
	TArray<FGrimBreedingCandidate> Result;
	UWorld* World = GetWorld();
	if (!World)
	{
		return Result;
	}
	for (AGrimCreature* Creature : TActorRange<AGrimCreature>(World))
	{
		const UGrimCreatureTamingComponent* Taming = Creature->GetTaming();
		const AGrimCreatureBox* Box = Taming ? Taming->GetHomeBox() : nullptr;
		const FGrimCreatureInstance& Instance = Creature->GetInstance();
		if (Creature->IsDead() || !Box || !Instance.IsTamed() || (!OwnerFilter.IsEmpty() && Instance.OwnerId != OwnerFilter) || !IsBoxInReach(*Box))
		{
			continue;
		}
		FGrimBreedingCandidate& Candidate = Result.AddDefaulted_GetRef();
		Candidate.Creature = Creature;
		Candidate.Instance = Instance;
		for (const AGrimBreedingPen* Other : TActorRange<AGrimBreedingPen>(World))
		{
			Candidate.bBusy |= Other->IsUsing(Instance.SpeciesId, Instance.Seed);
		}
	}
	Result.Sort([](const FGrimBreedingCandidate& A, const FGrimBreedingCandidate& B)
	{
		return A.Instance.SpeciesId != B.Instance.SpeciesId ? A.Instance.SpeciesId.LexicalLess(B.Instance.SpeciesId)
			: A.Instance.Sex != B.Instance.Sex ? A.Instance.Sex < B.Instance.Sex : A.Instance.Seed < B.Instance.Seed;
	});
	return Result;
}

AGrimCreature* AGrimBreedingPen::FindParent(FName InSpeciesId, int32 Seed) const
{
	for (const FGrimBreedingCandidate& Candidate : GatherCandidates(FString()))
	{
		if (Candidate.Instance.SpeciesId == InSpeciesId && Candidate.Instance.Seed == Seed)
		{
			return Candidate.Creature.Get();
		}
	}
	return nullptr;
}

FText AGrimBreedingPen::DescribeState() const
{
	const UGrimCreatureSpecies* Species = UGrimCreatureSettings::Get()->FindSpecies(SpeciesId);
	const FText SpeciesName = Species ? Species->DisplayName : FText::FromName(SpeciesId);
	switch (State)
	{
	case EGrimBreedingState::Breeding:
		return FText::Format(LOCTEXT("Breeding", "{0} 한 쌍 — 남은 시간 {1}"), SpeciesName, FText::FromString(GrimBreedingMath::FormatRemaining(GetRemainingSeconds())));
	case EGrimBreedingState::Paused:
		return FText::Format(LOCTEXT("Paused", "{0} 한 쌍 — 멈춤({1}). 남은 시간 {2}"), SpeciesName,
			bParentMissing ? LOCTEXT("Missing", "부모가 풀어놓은 자리에 없다") : GrimBreedingMath::BlockText(PauseBlock, UGrimBreedingSettings::Get()->Tuning.MinLoyalty),
			FText::FromString(GrimBreedingMath::FormatRemaining(GetRemainingSeconds())));
	case EGrimBreedingState::Waiting:
		return FText::Format(LOCTEXT("Waiting", "새끼 {0}가 났다 — 주인의 생물 보관함에 자리가 나면 들어간다."), SpeciesName);
	default:
		return LOCTEXT("Empty", "비었다. 풀어놓은 생물 가운데 암컷과 수컷을 한 마리씩 고른다.");
	}
}

FText AGrimBreedingPen::GetInteractPrompt(const APawn* Pawn) const
{
	return LOCTEXT("Prompt", "번식장 열기");
}

// ───────────────────────── 서버 ─────────────────────────

EGrimBreedingBlock AGrimBreedingPen::StartBreeding(const FString& RequesterId, FName InSpeciesId, int32 InMotherSeed, int32 InFatherSeed)
{
	if (!HasAuthority() || State != EGrimBreedingState::Empty)
	{
		return EGrimBreedingBlock::Missing;
	}
	const AGrimCreature* A = FindParent(InSpeciesId, InMotherSeed);
	const AGrimCreature* B = FindParent(InSpeciesId, InFatherSeed);
	if (!A || !B)
	{
		return EGrimBreedingBlock::Missing;
	}
	for (const AGrimBreedingPen* Other : TActorRange<AGrimBreedingPen>(GetWorld()))
	{
		if (Other->IsUsing(InSpeciesId, InMotherSeed) || Other->IsUsing(InSpeciesId, InFatherSeed))
		{
			return EGrimBreedingBlock::Missing;
		}
	}
	const FGrimBreedingTuning Tuning = UGrimBreedingSettings::GetTuning();
	const EGrimBreedingBlock Block = GrimBreedingMath::CheckPair(A->GetInstance(), B->GetInstance(), Tuning.MinLoyalty, RequesterId);
	if (Block != EGrimBreedingBlock::Ok)
	{
		return Block;
	}
	// 어미 = 암컷(고른 차례와 상관없이).
	const bool bAFemale = A->GetInstance().Sex == EGrimCreatureSex::Female;
	SpeciesId = InSpeciesId;
	MotherSeed = bAFemale ? InMotherSeed : InFatherSeed;
	FatherSeed = bAFemale ? InFatherSeed : InMotherSeed;
	OwnerId = A->GetInstance().OwnerId;
	const UGrimCreatureSpecies* Species = A->GetSpecies();
	TotalSeconds = GrimBreedingMath::GetBreedSeconds(Species ? Species->SizeClass : EGrimCreatureSizeClass::Small, Tuning);
	ElapsedSeconds = 0.f;
	PauseBlock = EGrimBreedingBlock::Ok;
	bParentMissing = false;
	State = EGrimBreedingState::Breeding;
	LastTickTime = GetWorld()->GetTimeSeconds();
	UE_LOG(LogGrimCreatures, Display, TEXT("[Server] 번식 시작 %s 어미 seed=%d 아비 seed=%d 주인=%s %.0f초 (%s)"), *SpeciesId.ToString(), MotherSeed, FatherSeed, *OwnerId, TotalSeconds, *GetName());
	MarkChanged();
	return EGrimBreedingBlock::Ok;
}

bool AGrimBreedingPen::CancelBreeding(const FString& RequesterId)
{
	if (!HasAuthority() || (State != EGrimBreedingState::Breeding && State != EGrimBreedingState::Paused) || (!RequesterId.IsEmpty() && RequesterId != OwnerId))
	{
		return false;
	}
	UE_LOG(LogGrimCreatures, Display, TEXT("[Server] 번식 그만둠 %s 어미 seed=%d 아비 seed=%d (%s)"), *SpeciesId.ToString(), MotherSeed, FatherSeed, *GetName());
	ClearPair();
	State = EGrimBreedingState::Empty;
	MarkChanged();
	return true;
}

void AGrimBreedingPen::ClearPair()
{
	SpeciesId = NAME_None;
	MotherSeed = 0;
	FatherSeed = 0;
	OwnerId.Reset();
	ElapsedSeconds = 0.f;
	TotalSeconds = 0.f;
	PauseBlock = EGrimBreedingBlock::Ok;
	bParentMissing = false;
}

EGrimBreedingBlock AGrimBreedingPen::CheckParents(FGrimCreatureInstance& OutMother, FGrimCreatureInstance& OutFather, bool& bOutMissing) const
{
	const AGrimCreature* Mother = FindParent(SpeciesId, MotherSeed);
	const AGrimCreature* Father = FindParent(SpeciesId, FatherSeed);
	bOutMissing = !Mother || !Father;
	if (bOutMissing)
	{
		return EGrimBreedingBlock::Missing;
	}
	OutMother = Mother->GetInstance();
	OutFather = Father->GetInstance();
	return GrimBreedingMath::CheckPair(OutMother, OutFather, UGrimBreedingSettings::Get()->Tuning.MinLoyalty, OwnerId);
}

void AGrimBreedingPen::TickPen()
{
	// 접속한 사람마다 넣기 · 그만두기 길을 붙인다(늦게 붙은 클라이언트도).
	if (const AGameStateBase* GameState = GetWorld()->GetGameState())
	{
		for (APlayerState* PlayerState : GameState->PlayerArray)
		{
			UGrimBreedingOrderComponent::Ensure(PlayerState);
		}
	}
	const double Now = GetWorld()->GetTimeSeconds();
	const float Dt = static_cast<float>(FMath::Clamp(Now - LastTickTime, 0.0, 60.0));
	LastTickTime = Now;
	if (State == EGrimBreedingState::Waiting)
	{
		DeliverCooldown -= Dt;
		if (DeliverCooldown <= 0.f)
		{
			DeliverCooldown = UGrimBreedingSettings::Get()->Tuning.DeliverRetrySeconds;
			TryDeliver();
		}
		return;
	}
	if (State == EGrimBreedingState::Breeding || State == EGrimBreedingState::Paused)
	{
		AdvanceSeconds(Dt);
	}
}

void AGrimBreedingPen::AdvanceSeconds(float Seconds)
{
	if (!HasAuthority() || (State != EGrimBreedingState::Breeding && State != EGrimBreedingState::Paused))
	{
		return;
	}
	FGrimCreatureInstance Mother;
	FGrimCreatureInstance Father;
	bool bMissing = false;
	const EGrimBreedingBlock Block = CheckParents(Mother, Father, bMissing);
	const EGrimBreedingState NewState = Block == EGrimBreedingBlock::Ok ? EGrimBreedingState::Breeding : EGrimBreedingState::Paused;
	const bool bStateChanged = NewState != State || Block != PauseBlock || bMissing != bParentMissing;
	if (bStateChanged)
	{
		UE_LOG(LogGrimCreatures, Display, TEXT("[Server] 번식장 %s: %s%s"), *GetName(), NewState == EGrimBreedingState::Breeding ? TEXT("다시 셈") : TEXT("멈춤 — "),
			NewState == EGrimBreedingState::Breeding ? TEXT("") : *GrimBreedingMath::BlockText(Block, UGrimBreedingSettings::Get()->Tuning.MinLoyalty).ToString());
	}
	State = NewState;
	PauseBlock = bMissing ? EGrimBreedingBlock::Ok : Block;
	bParentMissing = bMissing;
	if (State == EGrimBreedingState::Breeding)
	{
		ElapsedSeconds = FMath::Min(TotalSeconds, ElapsedSeconds + FMath::Max(0.f, Seconds));
		if (ElapsedSeconds >= TotalSeconds)
		{
			Hatch(Mother, Father);
			return;
		}
	}
	if (bStateChanged)
	{
		MarkChanged();
	}
	else
	{
		OnPenChanged.Broadcast(this);
	}
}

TSet<int32> AGrimBreedingPen::GatherTakenSeeds(FName InSpeciesId) const
{
	TSet<int32> Taken;
	UWorld* World = GetWorld();
	for (const AGrimCreature* Creature : TActorRange<AGrimCreature>(World))
	{
		if (Creature->GetInstance().SpeciesId == InSpeciesId)
		{
			Taken.Add(Creature->GetInstance().Seed);
		}
	}
	for (const AGrimCreatureBox* Box : TActorRange<AGrimCreatureBox>(World))
	{
		for (const FGrimCreatureBoxEntry& Entry : Box->GetEntries())
		{
			if (Entry.Record.Instance.SpeciesId == InSpeciesId)
			{
				Taken.Add(Entry.Record.Instance.Seed);
			}
		}
	}
	for (const AGrimBreedingPen* Pen : TActorRange<AGrimBreedingPen>(World))
	{
		if (Pen->WaitingChild.Instance.SpeciesId == InSpeciesId)
		{
			Taken.Add(Pen->WaitingChild.Instance.Seed);
		}
	}
	if (const AGameStateBase* GameState = World ? World->GetGameState() : nullptr)
	{
		for (APlayerState* PlayerState : GameState->PlayerArray)
		{
			if (const UGrimCreatureStorageComponent* Storage = UGrimCreatureStorageComponent::FindForActor(PlayerState))
			{
				for (const FGrimOwnedCreatureRecord& Record : Storage->GetStored())
				{
					if (Record.Instance.SpeciesId == InSpeciesId)
					{
						Taken.Add(Record.Instance.Seed);
					}
				}
				if (const UGrimTamerComponent* Tamer = Storage->GetTamer())
				{
					for (const FGrimOwnedCreatureRecord& Record : Tamer->GetRecords())
					{
						if (Record.Instance.SpeciesId == InSpeciesId)
						{
							Taken.Add(Record.Instance.Seed);
						}
					}
				}
			}
		}
	}
	Taken.Add(0);
	return Taken;
}

void AGrimBreedingPen::Hatch(const FGrimCreatureInstance& Mother, const FGrimCreatureInstance& Father)
{
	const UGrimCreatureSpecies* Species = UGrimCreatureSettings::Get()->FindSpecies(SpeciesId);
	TArray<bool> Jitter;
	if (Species)
	{
		for (const FGrimCreatureColorRegion& Region : Species->ColorRegions)
		{
			Jitter.Add(Region.bJitter);
		}
	}
	const FGrimBreedingTuning Tuning = UGrimBreedingSettings::GetTuning();
	FRandomStream Rng(FMath::Rand() ^ (Mother.Seed * 31) ^ (Father.Seed * 17) ^ (ChildCount + 1));
	FGrimCreatureInstance Child = GrimBreedingMath::MakeChild(Mother, Father, Rng, Tuning, UGrimCreatureSettings::Get()->Roll,
		Species ? Species->MutantPalette : TArray<FLinearColor>(), Jitter);
	// 함정(갈래 B): 씨앗은 개체를 가리키는 이름 — 같은 종의 다른 개체와 겹치면 옮기기 · 일꾼 · 몸 다시 만들기가 둘을 헷갈린다.
	Child.Seed = GrimBreedingMath::PickFreshSeed(Child.Seed, GatherTakenSeeds(SpeciesId), Rng);
	Child.OwnerId = OwnerId;

	WaitingChild = FGrimOwnedCreatureRecord();
	WaitingChild.Instance = Child;
	WaitingChild.HealthRatio = 1.f;
	WaitingChild.Command = EGrimTamedCommand::Follow;
	LastChild = Child;
	++ChildCount;
	UE_LOG(LogGrimCreatures, Display, TEXT("[Server] 새끼 남 %s seed=%d %s 크기 %.3f 능력치 %.3f 거대=%d 돌연변이=%d 세대 %d 어미 seed=%d 아비 seed=%d 색 %s (%s)"),
		*Child.SpeciesId.ToString(), Child.Seed, GrimBreedingPenLocal::SexName(Child.Sex), Child.SizeScale, Child.StatScale, Child.bGiant ? 1 : 0, Child.bMutant ? 1 : 0,
		Child.Generation, Child.MotherSeed, Child.FatherSeed, *GrimBreedingMath::DescribeColors(Child), *GetName());

	// 쌍은 풀린다(같은 쌍을 다시 넣으려면 다시 고른다 — 충성도를 다시 본다).
	const FString KeepOwner = OwnerId;
	ClearPair();
	OwnerId = KeepOwner;
	SpeciesId = Child.SpeciesId;
	State = EGrimBreedingState::Waiting;
	DeliverCooldown = 0.f;
	if (!TryDeliver())
	{
		UE_LOG(LogGrimCreatures, Display, TEXT("[Server] 새끼 %s seed=%d — 주인의 보관함에 자리가 없어 번식장이 기다린다"), *Child.SpeciesId.ToString(), Child.Seed);
		MarkChanged();
	}
}

bool AGrimBreedingPen::TryDeliver()
{
	if (!HasAuthority() || State != EGrimBreedingState::Waiting || !WaitingChild.Instance.IsValid())
	{
		return false;
	}
	UGrimCreatureStorageComponent* Storage = UGrimCreatureStorageComponent::FindByOwnerId(GetWorld(), WaitingChild.Instance.OwnerId);
	if (!Storage || !Storage->AcceptOverflowRecord(WaitingChild))
	{
		return false;
	}
	UE_LOG(LogGrimCreatures, Display, TEXT("[Server] 새끼 %s seed=%d → 주인의 생물 보관함 (%s)"), *WaitingChild.Instance.SpeciesId.ToString(), WaitingChild.Instance.Seed, *GetName());
	WaitingChild = FGrimOwnedCreatureRecord();
	ClearPair();
	State = EGrimBreedingState::Empty;
	MarkChanged();
	return true;
}

// ───────────────────────── 세이브 ─────────────────────────

bool AGrimBreedingPen::SerializeState(FArchive& Ar, int32 Version, EGrimBreedingState& InOutState, FName& InOutSpecies, int32& InOutMother, int32& InOutFather,
	FString& InOutOwner, float& InOutElapsed, float& InOutTotal, FGrimOwnedCreatureRecord& InOutWaiting, int32& InOutChildCount)
{
	uint8 StateByte = static_cast<uint8>(InOutState);
	Ar << StateByte;
	FString Species = InOutSpecies.ToString();
	Ar << Species;
	Ar << InOutMother;
	Ar << InOutFather;
	Ar << InOutOwner;
	Ar << InOutElapsed;
	Ar << InOutTotal;
	Ar << InOutChildCount;
	bool bHasWaiting = InOutWaiting.Instance.IsValid();
	Ar << bHasWaiting;
	if (bHasWaiting && !GrimTamingMath::SerializeOwnedRecord(Ar, InOutWaiting, GrimTamingMath::OwnedRecordVersion))
	{
		return false;
	}
	if (Ar.IsLoading())
	{
		if (Ar.IsError() || StateByte > static_cast<uint8>(EGrimBreedingState::Waiting))
		{
			Ar.SetError();
			return false;
		}
		InOutState = static_cast<EGrimBreedingState>(StateByte);
		InOutSpecies = Species.IsEmpty() || Species == TEXT("None") ? NAME_None : FName(*Species);
		InOutTotal = FMath::Max(0.f, InOutTotal);
		InOutElapsed = FMath::Clamp(InOutElapsed, 0.f, InOutTotal);
		InOutChildCount = FMath::Max(0, InOutChildCount);
		if (!bHasWaiting)
		{
			InOutWaiting = FGrimOwnedCreatureRecord();
		}
		// 기다리는 새끼가 없는데 Waiting 이면 비운다(깨진 기록).
		if (InOutState == EGrimBreedingState::Waiting && !bHasWaiting)
		{
			InOutState = EGrimBreedingState::Empty;
		}
	}
	return !Ar.IsError();
}

void AGrimBreedingPen::WriteSaveData(FArchive& Ar)
{
	SerializeState(Ar, GetSaveVersion(), State, SpeciesId, MotherSeed, FatherSeed, OwnerId, ElapsedSeconds, TotalSeconds, WaitingChild, ChildCount);
}

void AGrimBreedingPen::ReadSaveData(FArchive& Ar, int32 Version)
{
	EGrimBreedingState LoadedState = EGrimBreedingState::Empty;
	FName LoadedSpecies;
	int32 LoadedMother = 0;
	int32 LoadedFather = 0;
	FString LoadedOwner;
	float LoadedElapsed = 0.f;
	float LoadedTotal = 0.f;
	FGrimOwnedCreatureRecord LoadedWaiting;
	int32 LoadedCount = 0;
	if (!SerializeState(Ar, Version, LoadedState, LoadedSpecies, LoadedMother, LoadedFather, LoadedOwner, LoadedElapsed, LoadedTotal, LoadedWaiting, LoadedCount))
	{
		UE_LOG(LogGrimCreatures, Warning, TEXT("[Server] 번식장 %s 세이브를 읽지 못했다(v%d)"), *GetName(), Version);
		return;
	}
	State = LoadedState;
	SpeciesId = LoadedSpecies;
	MotherSeed = LoadedMother;
	FatherSeed = LoadedFather;
	OwnerId = LoadedOwner;
	ElapsedSeconds = LoadedElapsed;
	TotalSeconds = LoadedTotal;
	WaitingChild = LoadedWaiting;
	if (WaitingChild.Instance.IsValid())
	{
		LastChild = WaitingChild.Instance;
	}
	ChildCount = LoadedCount;
	LastTickTime = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
	UE_LOG(LogGrimCreatures, Display, TEXT("[Server] 번식장 %s 를 읽었다: 상태 %d %s 어미 seed=%d 아비 seed=%d 남은 %.1f초 기다리는 새끼 seed=%d"), *GetName(),
		static_cast<int32>(State), *SpeciesId.ToString(), MotherSeed, FatherSeed, GetRemainingSeconds(), WaitingChild.Instance.Seed);
	MarkChanged();
}

#undef LOCTEXT_NAMESPACE
