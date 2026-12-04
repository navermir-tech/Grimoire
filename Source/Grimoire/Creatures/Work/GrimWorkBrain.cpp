#include "Creatures/Work/GrimWorkBrain.h"
#include "Creatures/Work/GrimWorkSettings.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureTamingComponent.h"
#include "Creatures/GrimTamingMath.h"
#include "Creatures/GrimTamingSettings.h"
#include "Core/GrimSpellFXTypes.h"
#include "Magic/GrimSpellAbility.h"
#include "Magic/GrimSpellDefinition.h"
#include "AbilitySystemComponent.h"
#include "Engine/World.h"

namespace GrimWorkBrainLocal // 유니티 빌드 이름 충돌 방지
{
	float GetSeconds(const AGrimCreature& Creature, const FGrimWorkRow& Row)
	{
		const UGrimTamingSettings* Settings = UGrimTamingSettings::Get();
		const float Speed = GrimTamingMath::GetWorkSpeedScale(Creature.GetTaming()->GetStage(), Settings->Loyalty, Settings->FindPersonality(Creature.GetInstance().Personality));
		return GrimWorkMath::GetWorkSeconds(Row, Speed, Creature.GetInstance().bMutant);
	}
}

bool FGrimWorkBrain::Think(AGrimCreature& Creature)
{
	if (IsWorking())
	{
		if (Phase != EPhase::Carrying && (!Board.IsValid() || !Board->IsStillNeeded(Creature, Job)))
		{
			Stop(Creature);
		}
		return IsWorking();
	}
	const double Now = Creature.GetWorld()->GetTimeSeconds();
	if (Now < NextAsk)
	{
		return false;
	}
	const UGrimWorkSettings* Settings = UGrimWorkSettings::Get();
	NextAsk = Now + Settings->ScanSeconds;
	Board = UGrimWorkBoard::FindFor(Creature);
	Job = Board.IsValid() ? Board->Take(Creature) : FGrimWorkJob();
	const FGrimWorkDefinition* Work = Job.IsValid() ? UGrimWorkSettings::FindWork(Job.WorkId) : nullptr;
	if (!Work)
	{
		return false;
	}
	if (GrimWorkBrainLocal::GetSeconds(Creature, Work->Row) < 0.f)
	{
		// 반항하는 생물은 일하지 않는다(일 속도 0).
		Board->Release(Creature);
		return false;
	}
	Phase = EPhase::Going;
	SetTag(Creature, Work->Row.WorkTag);
	Mover.Start(Creature, Job.Target->GetActorLocation(), Work->Row.Reach + Creature.GetSimpleCollisionRadius());
	return true;
}

void FGrimWorkBrain::Tick(AGrimCreature& Creature, float DeltaSeconds)
{
	const FGrimWorkDefinition* Work = UGrimWorkSettings::FindWork(Job.WorkId);
	const AActor* Goal = Phase == EPhase::Carrying ? Chest.Get() : Job.Target.Get();
	if (!Work || !Goal || !Board.IsValid() || Creature.IsDead() || !Creature.GetTaming()->IsAtBase())
	{
		Stop(Creature);
		return;
	}
	if (Phase == EPhase::Doing)
	{
		FaceTarget(Creature, Goal, DeltaSeconds);
		const int32 SplashBefore = FMath::CeilToInt(Remaining * 4.f);
		Remaining -= DeltaSeconds;
		if (FMath::CeilToInt(Remaining * 4.f) != SplashBefore && !Work->Row.Effect.IsNull())
		{
			UGrimSpellAbility::ExecuteSpellCue(Creature.GetAbilitySystemComponent(), GrimCueTags::Spell_Impact, Work->Row.Effect.LoadSynchronous(), &Creature, Goal->GetActorLocation() + FVector(0.f, 0.f, 40.f), FVector::UpVector);
		}
		if (Remaining > 0.f)
		{
			return;
		}
		Chest = Board->Finish(Creature, Job);
		if (!Chest.IsValid())
		{
			Stop(Creature);
			return;
		}
		Phase = EPhase::Carrying;
		Mover.Start(Creature, Chest->GetActorLocation(), UGrimWorkSettings::Get()->ChestReach + Creature.GetSimpleCollisionRadius());
		return;
	}
	if (Mover.Tick(Creature, DeltaSeconds) == FGrimWorkMover::EState::Arrived)
	{
		if (Phase == EPhase::Carrying)
		{
			Stop(Creature);
			return;
		}
		Phase = EPhase::Doing;
		Remaining = FMath::Max(0.f, GrimWorkBrainLocal::GetSeconds(Creature, Work->Row));
	}
}

void FGrimWorkBrain::Stop(AGrimCreature& Creature)
{
	if (!IsWorking())
	{
		return;
	}
	Phase = EPhase::None;
	Mover.Stop();
	SetTag(Creature, FGameplayTag());
	if (Board.IsValid())
	{
		Board->Release(Creature);
	}
	NextAsk = Creature.GetWorld()->GetTimeSeconds() + UGrimWorkSettings::Get()->RestSeconds;
}

void FGrimWorkBrain::SetTag(AGrimCreature& Creature, const FGameplayTag& NewTag)
{
	UAbilitySystemComponent* ASC = Creature.GetAbilitySystemComponent();
	if (ASC && Tag.IsValid())
	{
		ASC->SetLooseGameplayTagCount(Tag, 0, EGameplayTagReplicationState::TagOnly);
	}
	Tag = NewTag;
	if (ASC && Tag.IsValid())
	{
		ASC->SetLooseGameplayTagCount(Tag, 1, EGameplayTagReplicationState::TagOnly);
	}
}

void FGrimWorkBrain::FaceTarget(AGrimCreature& Creature, const AActor* Target, float DeltaSeconds) const
{
	const FRotator Wanted(0.f, (Target->GetActorLocation() - Creature.GetActorLocation()).Rotation().Yaw, 0.f);
	Creature.SetActorRotation(FMath::RInterpConstantTo(Creature.GetActorRotation(), Wanted, DeltaSeconds, 180.f));
}
