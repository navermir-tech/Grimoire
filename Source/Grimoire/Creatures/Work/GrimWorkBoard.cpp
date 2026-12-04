#include "Creatures/Work/GrimWorkBoard.h"
#include "Creatures/Work/GrimWorkOrderComponent.h"
#include "Creatures/Work/GrimWorkSettings.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureBox.h"
#include "Creatures/GrimCreatureSpecies.h"
#include "Creatures/GrimCreatureTamingComponent.h"
#include "Base/GrimBaseCore.h"
#include "Base/GrimBaseSettings.h"
#include "Base/GrimBaseStations.h"
#include "Base/GrimBaseSubsystem.h"
#include "Base/GrimItemContainerComponent.h"
#include "Core/GrimElementalTypes.h"
#include "Environment/GrimTimeOfDaySubsystem.h"
#include "Items/GrimItemSettings.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

UGrimWorkBoard::UGrimWorkBoard()
{
	SetIsReplicatedByDefault(true);
}

void UGrimWorkBoard::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UGrimWorkBoard, Off);
}

void UGrimWorkBoard::BeginPlay()
{
	Super::BeginPlay();
	if (GetOwner()->HasAuthority())
	{
		GetWorld()->GetTimerManager().SetTimer(PlayerTimer, this, &ThisClass::EnsurePlayerComponents, 2.f, true, 0.1f);
	}
}

void UGrimWorkBoard::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	GetWorld()->GetTimerManager().ClearTimer(PlayerTimer);
	Super::EndPlay(EndPlayReason);
}

void UGrimWorkBoard::EnsurePlayerComponents()
{
	if (const AGameStateBase* GameState = GetWorld()->GetGameState())
	{
		for (APlayerState* PlayerState : GameState->PlayerArray)
		{
			UGrimWorkOrderComponent::Ensure(PlayerState);
		}
	}
}

const AGrimBaseCore* UGrimWorkBoard::GetCore() const
{
	return Cast<AGrimBaseCore>(GetOwner());
}

UGrimWorkBoard* UGrimWorkBoard::FindFor(const AGrimCreature& Creature)
{
	const AGrimCreatureBox* Box = Creature.GetTaming() ? Creature.GetTaming()->GetHomeBox() : nullptr;
	const UGrimBaseSubsystem* Bases = Box ? UGrimBaseSubsystem::Get(&Creature) : nullptr;
	const AGrimBaseCore* Core = Bases ? Bases->FindBaseAt(Box->GetActorLocation()) : nullptr;
	return Core ? Core->FindComponentByClass<UGrimWorkBoard>() : nullptr;
}

TArray<AGrimCreature*> UGrimWorkBoard::GetWorkers() const
{
	TArray<AGrimCreature*> Result;
	for (AGrimCreature* Creature : TActorRange<AGrimCreature>(GetWorld()))
	{
		if (!Creature->IsDead() && FindFor(*Creature) == this)
		{
			Result.Add(Creature);
		}
	}
	return Result;
}

bool UGrimWorkBoard::IsOn(const AGrimCreature& Creature, FName WorkId) const
{
	return !Off.Contains(FGrimWorkOff{ Creature.GetInstance().SpeciesId, Creature.GetInstance().Seed, WorkId });
}

void UGrimWorkBoard::SetOn(const AGrimCreature& Creature, FName WorkId, bool bOn)
{
	const FGrimWorkOff Entry{ Creature.GetInstance().SpeciesId, Creature.GetInstance().Seed, WorkId };
	if (bOn)
	{
		Off.Remove(Entry);
	}
	else
	{
		Off.AddUnique(Entry);
	}
	GetOwner()->ForceNetUpdate();
}

FGrimWorkJob UGrimWorkBoard::Take(const AGrimCreature& Creature)
{
	const UGrimCreatureSpecies* Species = Creature.GetSpecies();
	const AGrimBaseCore* Core = GetCore();
	if (!Species || !Core || Species->WorkTags.IsEmpty())
	{
		return FGrimWorkJob();
	}
	TArray<AActor*> Plots;
	TArray<AActor*> Chests;
	for (AGrimStationBase* Station : TActorRange<AGrimStationBase>(GetWorld()))
	{
		if (Core->IsInside(Station->GetActorLocation()))
		{
			if (Station->IsA<AGrimFarmPlot>())
			{
				Plots.Add(Station);
			}
			else if (Station->IsA<AGrimStorageChest>())
			{
				Chests.Add(Station);
			}
		}
	}
	TArray<FGrimWorkOffer> Offers;
	TArray<AActor*> Targets;
	for (const FGrimWorkDefinition& Work : UGrimWorkSettings::GetWorks())
	{
		const bool bProduce = Work.Row.Task == EGrimWorkTask::Produce;
		for (AActor* Target : bProduce ? Chests : Plots)
		{
			if (IsNeeded(Work, *Target, Creature))
			{
				// 저장고는 여럿이 함께 쓴다. 밭은 한 마리만.
				bool bTaken = false;
				for (const TPair<TWeakObjectPtr<const AGrimCreature>, FGrimWorkJob>& Pair : Taken)
				{
					bTaken |= !bProduce && Pair.Key.IsValid() && Pair.Key != &Creature && Pair.Value.Target == Target;
				}
				Offers.Add({ Work.Id, Work.Row.WorkTag, Target->GetActorLocation(), bTaken });
				Targets.Add(Target);
			}
		}
	}
	const int32 Index = GrimWorkMath::PickOffer(Creature.GetActorLocation(), Species->WorkTags, Creature.GetInstance().SpeciesId, Creature.GetInstance().Seed, Off, Offers);
	if (Index == INDEX_NONE)
	{
		return FGrimWorkJob();
	}
	return Taken.Add(&Creature, FGrimWorkJob{ Offers[Index].WorkId, Targets[Index] });
}

void UGrimWorkBoard::Release(const AGrimCreature& Creature)
{
	Taken.Remove(&Creature);
}

bool UGrimWorkBoard::IsNeeded(const FGrimWorkDefinition& Work, const AActor& Target, const AGrimCreature& Creature) const
{
	if (Work.Row.Task == EGrimWorkTask::Produce)
	{
		const FGrimWorkOff Key{ Creature.GetInstance().SpeciesId, Creature.GetInstance().Seed, Work.Id };
		const TPair<FGrimWorkOff, int32>* Last = Produced.FindByPredicate([&Key](const TPair<FGrimWorkOff, int32>& Entry) { return Entry.Key == Key; });
		return (!Last || Last->Value != Today()) && HasRoom(*CastChecked<AGrimStorageChest>(&Target), { FGrimItemInstance(Work.Row.Product, Work.Row.ProductCount) });
	}
	const AGrimFarmPlot& Plot = *CastChecked<AGrimFarmPlot>(&Target);
	if (Plot.GetCropId().IsNone())
	{
		return false;
	}
	return Work.Row.Task == EGrimWorkTask::HarvestPlot
		? Plot.IsMature() && FindChest(Plot.GetActorLocation(), GetYield(Plot))
		: !Plot.IsMature() && Plot.GetMoisture() < UGrimWorkSettings::Get()->WaterBelowSeconds;
}

bool UGrimWorkBoard::IsStillNeeded(const AGrimCreature& Creature, const FGrimWorkJob& Job) const
{
	const FGrimWorkDefinition* Work = Job.IsValid() ? UGrimWorkSettings::FindWork(Job.WorkId) : nullptr;
	return Work && IsOn(Creature, Job.WorkId) && IsNeeded(*Work, *Job.Target, Creature);
}

AActor* UGrimWorkBoard::Finish(AGrimCreature& Creature, const FGrimWorkJob& Job)
{
	const FGrimWorkDefinition* Work = UGrimWorkSettings::FindWork(Job.WorkId);
	if (!IsStillNeeded(Creature, Job))
	{
		return nullptr;
	}
	TArray<FGrimItemInstance> Items;
	AGrimStorageChest* Chest = nullptr;
	switch (Work->Row.Task)
	{
	case EGrimWorkTask::WaterPlot:
	{
		// 플레이어의 물 마법과 같은 길 — 밭 쪽은 누가 적셨는지 모른다.
		FGrimElementalStimulus Stimulus;
		Stimulus.Element = Work->Row.Element;
		Stimulus.Intensity = Work->Row.Intensity;
		Stimulus.Source = EGrimStimulusSource::Creature;
		UGrimElementalStatics::ApplyStimulusToActor(Job.Target.Get(), Stimulus, &Creature);
		break;
	}
	case EGrimWorkTask::HarvestPlot:
	{
		AGrimFarmPlot* Plot = CastChecked<AGrimFarmPlot>(Job.Target.Get());
		Chest = FindChest(Plot->GetActorLocation(), GetYield(*Plot));
		Items = Plot->Harvest();
		break;
	}
	case EGrimWorkTask::Produce:
	{
		const FGrimWorkOff Key{ Creature.GetInstance().SpeciesId, Creature.GetInstance().Seed, Work->Id };
		Produced.RemoveAll([&Key](const TPair<FGrimWorkOff, int32>& Entry) { return Entry.Key == Key; });
		Produced.Emplace(Key, Today());
		Items.Add(FGrimItemInstance(Work->Row.Product, Work->Row.ProductCount));
		Chest = CastChecked<AGrimStorageChest>(Job.Target.Get());
		break;
	}
	}
	for (const FGrimItemInstance& Item : Items)
	{
		Chest->GetContainer()->AddItem(Item);
	}
	UE_LOG(LogGrimWork, Log, TEXT("[Server] %s 일 마침: %s → %s"), *Creature.GetName(), *Job.WorkId.ToString(), *Job.Target->GetName());
	return Chest == Job.Target ? nullptr : Chest;
}

int32 UGrimWorkBoard::Today() const
{
	const UGrimTimeOfDaySubsystem* TimeOfDay = GetWorld()->GetSubsystem<UGrimTimeOfDaySubsystem>();
	return TimeOfDay ? TimeOfDay->GetDayIndex() : 0;
}

TArray<FGrimItemInstance> UGrimWorkBoard::GetYield(const AGrimFarmPlot& Plot)
{
	TArray<FGrimItemInstance> Items;
	if (const FGrimCropDefinition* Crop = UGrimBaseSettings::GetDatabase().FindCrop(Plot.GetCropId()))
	{
		Items.Add(FGrimItemInstance(Crop->Row.HarvestItem, Crop->Row.HarvestCount));
		if (Crop->Row.SeedReturn > 0)
		{
			Items.Add(FGrimItemInstance(Crop->Row.SeedItem, Crop->Row.SeedReturn));
		}
	}
	return Items;
}

bool UGrimWorkBoard::HasRoom(const AGrimStorageChest& Chest, TConstArrayView<FGrimItemInstance> Items)
{
	TArray<FGrimItemInstance> Slots = Chest.GetContainer()->GetSlots();
	for (const FGrimItemInstance& Item : Items)
	{
		if (FGrimInventoryModel::Add(Slots, UGrimItemSettings::GetDatabase(), Item) < Item.Count)
		{
			return false;
		}
	}
	return true;
}

AGrimStorageChest* UGrimWorkBoard::FindChest(const FVector& From, TConstArrayView<FGrimItemInstance> Items) const
{
	AGrimStorageChest* Best = nullptr;
	double BestDistSq = TNumericLimits<double>::Max();
	for (AGrimStorageChest* Chest : TActorRange<AGrimStorageChest>(GetWorld()))
	{
		const double DistSq = FVector::DistSquared2D(From, Chest->GetActorLocation());
		if (DistSq < BestDistSq && GetCore()->IsInside(Chest->GetActorLocation()) && HasRoom(*Chest, Items))
		{
			Best = Chest;
			BestDistSq = DistSq;
		}
	}
	return Best;
}

// ── 세이브 (WorkBoard.<핵 이름> v1) ──

FName UGrimWorkBoard::GetSaveId() const
{
	return FName(*FString::Printf(TEXT("WorkBoard.%s"), *GetNameSafe(GetOwner())));
}

void UGrimWorkBoard::WriteSaveData(FArchive& Ar)
{
	GrimWorkMath::SerializeOff(Ar, Off);
	TArray<FGrimWorkOff> Keys;
	TArray<int32> Days;
	for (const TPair<FGrimWorkOff, int32>& Entry : Produced)
	{
		// 지난 날의 것은 남길 까닭이 없다.
		if (Entry.Value == Today())
		{
			Keys.Add(Entry.Key);
			Days.Add(Entry.Value);
		}
	}
	GrimWorkMath::SerializeOff(Ar, Keys);
	Ar << Days;
}

void UGrimWorkBoard::ReadSaveData(FArchive& Ar, int32 Version)
{
	TArray<FGrimWorkOff> SavedOff;
	TArray<FGrimWorkOff> Keys;
	TArray<int32> Days;
	if (!GrimWorkMath::SerializeOff(Ar, SavedOff) || !GrimWorkMath::SerializeOff(Ar, Keys))
	{
		return;
	}
	Ar << Days;
	if (Ar.IsError() || Days.Num() != Keys.Num())
	{
		return;
	}
	Off = MoveTemp(SavedOff);
	Produced.Reset();
	for (int32 Index = 0; Index < Keys.Num(); ++Index)
	{
		Produced.Emplace(Keys[Index], Days[Index]);
	}
}
