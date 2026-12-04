#include "Creatures/GrimCreatureAIController.h"
#include "Core/GrimCombatStateComponent.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureBox.h"
#include "Creatures/GrimCreatureSettings.h"
#include "Creatures/GrimCreatureStorageSettings.h"
#include "Creatures/GrimCreatureSpecies.h"
#include "Creatures/GrimCreatureTags.h"
#include "Creatures/GrimEcosystemSubsystem.h"
#include "Creatures/GrimCreatureTamingComponent.h"
#include "Creatures/GrimMountComponent.h"
#include "Creatures/GrimTamingMath.h"
#include "Creatures/GrimCreatureMath.h"
#include "Creatures/GrimTamerComponent.h"
#include "Creatures/GrimTamingSettings.h"
#include "Core/GrimElementalTypes.h"
#include "Core/GrimGameplayTags.h"
#include "Interaction/GrimElementalStateComponent.h"
#include "Base/GrimBaseCore.h"
#include "Base/GrimBaseSubsystem.h"
#include "AbilitySystemComponent.h"
#include "AbilitySystemGlobals.h"
#include "EngineUtils.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/ScopeExit.h"
#include "TimerManager.h"

namespace GrimCreatureAILocal // 유니티 빌드 이름 충돌 방지
{
	FVector RandomOffset2D(float Radius)
	{
		const FVector2D Point = FMath::RandPointInCircle(Radius);
		return FVector(Point.X, Point.Y, 0.f);
	}
}

AGrimCreatureAIController::AGrimCreatureAIController()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
}

void AGrimCreatureAIController::OnPossess(APawn* InPawn)
{
	Super::OnPossess(InPawn);
	if (AGrimCreature* Creature = Cast<AGrimCreature>(InPawn))
	{
		Creature->OnCreatureDiedNative.AddUObject(this, &AGrimCreatureAIController::HandlePawnDied);
	}
	if (UWorld* World = GetWorld())
	{
		const float Interval = FMath::Max(0.05f, UGrimCreatureSettings::Get()->AI.ThinkInterval);
		// 생물마다 판단 시점을 흩는다(한 프레임에 몰리지 않게).
		World->GetTimerManager().SetTimer(ThinkTimer, this, &AGrimCreatureAIController::Think, Interval, true, FMath::FRandRange(0.f, Interval));
	}
}

void AGrimCreatureAIController::OnUnPossess()
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(ThinkTimer);
	}
	StopMoving();
	if (AGrimCreature* Creature = GetPawn<AGrimCreature>())
	{
		Work.Stop(*Creature);
		Creature->OnCreatureDiedNative.RemoveAll(this);
	}
	Super::OnUnPossess();
}

void AGrimCreatureAIController::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APawn* MyPawn = GetPawn();
	if (Flight.IsAirborne())
	{
		AGrimCreature* Creature = Cast<AGrimCreature>(MyPawn);
		if (Creature && Creature->GetSpecies() && !Creature->IsDead())
		{
			Flight.Tick(*Creature, Creature->GetSpecies()->Flight, DeltaSeconds);
		}
		return;
	}
	if (Work.IsWorking() && MyPawn)
	{
		Work.Tick(*CastChecked<AGrimCreature>(MyPawn), DeltaSeconds);
		return;
	}
	if (!bHasMoveGoal || !MyPawn)
	{
		return;
	}
	const FVector ToGoal = (MoveGoal - MyPawn->GetActorLocation()) * FVector(1.f, 1.f, 0.f);
	if (ToGoal.SizeSquared() <= FMath::Square(MoveAcceptance))
	{
		bHasMoveGoal = false;
		return;
	}
	MyPawn->AddMovementInput(ToGoal.GetSafeNormal(), 1.f);
}

void AGrimCreatureAIController::MoveTowards(const FVector& Goal, float Acceptance)
{
	MoveGoal = Goal;
	MoveAcceptance = Acceptance;
	bHasMoveGoal = true;
}

void AGrimCreatureAIController::StopMoving()
{
	bHasMoveGoal = false;
}

bool AGrimCreatureAIController::IsDark() const
{
	const UGrimEcosystemSubsystem* Ecosystem = GetWorld() ? GetWorld()->GetSubsystem<UGrimEcosystemSubsystem>() : nullptr;
	bool bNight = false;
	float Hours = 12.f;
	if (Ecosystem)
	{
		Ecosystem->GetTimeOfDay(bNight, Hours);
	}
	return bNight && !bLightSeen;
}

void AGrimCreatureAIController::GatherSenses(AGrimCreature* Creature, FGrimCreatureSenses& OutSenses)
{
	UWorld* World = GetWorld();
	const UGrimCreatureSpecies* Species = Creature->GetSpecies();
	const FGrimCreatureAITuning& AI = UGrimCreatureSettings::Get()->AI;
	const UGrimEcosystemSubsystem* Ecosystem = World->GetSubsystem<UGrimEcosystemSubsystem>();
	const FVector Me = Creature->GetActorLocation();
	const float Perception = Species->PerceptionRadius * (Creature->GetAIState() == EGrimCreatureAIState::Sleep ? AI.SleepPerceptionScale : 1.f);

	// 플레이어(서버는 모든 플레이어 컨트롤러를 안다)
	NearestPlayer = nullptr;
	NearestPlayerDistance = TNumericLimits<float>::Max();
	for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
	{
		const APlayerController* PC = It->Get();
		APawn* PlayerPawn = PC ? PC->GetPawn() : nullptr;
		if (!PlayerPawn)
		{
			continue;
		}
		const float Distance = FVector::Dist(Me, PlayerPawn->GetActorLocation());
		if (Distance < NearestPlayerDistance)
		{
			NearestPlayerDistance = Distance;
			NearestPlayer = PlayerPawn;
		}
	}

	// 포식자 · 먹이(먹이 관계 표)
	NearestPredator = nullptr;
	BestPrey = nullptr;
	float PredatorDistance = TNumericLimits<float>::Max();
	float PreyDistance = TNumericLimits<float>::Max();
	int32 PreyPriority = TNumericLimits<int32>::Lowest();
	if (Ecosystem)
	{
		const FName MyId = Creature->GetInstance().SpeciesId;
		for (const TWeakObjectPtr<AGrimCreature>& Weak : Ecosystem->GetCreatures())
		{
			AGrimCreature* Other = Weak.Get();
			if (!Other || Other == Creature || Other->IsDead())
			{
				continue;
			}
			const FName OtherId = Other->GetInstance().SpeciesId;
			const float Distance = FVector::Dist(Me, Other->GetActorLocation());
			// 숨은 포식자는 알아채지 못한다(그림자 걸음).
			if (Distance <= Perception && !Other->IsShadowHidden() && Ecosystem->IsPreyOf(OtherId, MyId) && Distance < PredatorDistance)
			{
				PredatorDistance = Distance;
				NearestPredator = Other;
			}
			if (Distance <= AI.HuntRadius && Ecosystem->IsPreyOf(MyId, OtherId))
			{
				const int32 Priority = Ecosystem->GetHuntPriority(MyId, OtherId);
				if (Priority > PreyPriority || (Priority == PreyPriority && Distance < PreyDistance))
				{
					PreyPriority = Priority;
					PreyDistance = Distance;
					BestPrey = Other;
				}
			}
		}
	}

	// 불빛(타는 사물 · 생물) — 빛을 피하거나 그림자 걸음을 쓰는 종만 본다
	NearestLight = nullptr;
	bLightSeen = false;
	if (Species->bAvoidsLight || Species->AbilityTags.HasTagExact(GrimCreatureTags::Creature_Ability_ShadowStep))
	{
		FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimCreatureLight), false, Creature);
		TArray<FOverlapResult> Overlaps;
		World->OverlapMultiByObjectType(Overlaps, Me, FQuat::Identity, FCollisionObjectQueryParams(FCollisionObjectQueryParams::InitType::AllObjects), FCollisionShape::MakeSphere(AI.LightAvoidRadius), Params);
		float LightDistance = TNumericLimits<float>::Max();
		for (const FOverlapResult& Overlap : Overlaps)
		{
			AActor* Actor = Overlap.GetActor();
			if (!Actor || Actor == Creature || UGrimElementalStatics::GetStateIntensity(Actor, GrimTags::State_Burning) <= 0.f)
			{
				continue;
			}
			const float Distance = FVector::Dist(Me, Actor->GetActorLocation());
			if (Distance < LightDistance)
			{
				LightDistance = Distance;
				NearestLight = Actor;
				bLightSeen = true;
			}
		}
	}

	AActor* Provoker = Creature->GetProvoker();
	if (Provoker && FVector::Dist(Me, Provoker->GetActorLocation()) > AI.ChaseGiveUpDistance)
	{
		Provoker = nullptr;
	}

	OutSenses.HealthRatio = Creature->GetHealthRatio();
	OutSenses.bBurning = Creature->GetElementalState() && Creature->GetElementalState()->HasState(GrimTags::State_Burning);
	OutSenses.bActiveTime = Ecosystem ? Ecosystem->IsActiveNow(Species->Activity) : true;
	OutSenses.bThreatNear = NearestPlayerDistance <= Perception || NearestPredator.IsValid();
	OutSenses.bHostileInAggroRange = NearestPlayerDistance <= Species->AggroRadius;
	OutSenses.bProvoked = Provoker != nullptr;
	OutSenses.bPreyNear = BestPrey.IsValid();
	OutSenses.bLightNear = bLightSeen;

	// 종 행동(docs/spec/creature-behaviors)
	OutSenses.bBuried = Creature->IsBuried();
	OutSenses.bStunned = Creature->IsStunnedServer();
	OutSenses.bSinging = Creature->IsSingingServer();
	OutSenses.bWarnNear = Species->Watch.WarnRadius > 0.f && NearestPlayerDistance <= Species->Watch.WarnRadius;
	FightTargetLight = nullptr;
	PreyLight = nullptr;
	if (Species->bAvoidsLight)
	{
		// 불빛 안의 상대에게는 들어가지 않는다(Q203 — 켜진 등잔 · 모닥불). 덤빌 거리 · 맞음일 때만 찾는다.
		AActor* FightTarget = Provoker ? Provoker : (OutSenses.bHostileInAggroRange ? NearestPlayer.Get() : nullptr);
		if (FightTarget)
		{
			FightTargetLight = FindLitLightNear(FightTarget->GetActorLocation(), Creature, FightTarget);
		}
		if (BestPrey.IsValid())
		{
			PreyLight = FindLitLightNear(BestPrey->GetActorLocation(), Creature, BestPrey.Get());
		}
	}
	OutSenses.bFightTargetInLight = FightTargetLight.IsValid();
	OutSenses.bPreyInLight = PreyLight.IsValid();
}

AActor* AGrimCreatureAIController::FindLitLightNear(const FVector& Point, const AActor* IgnoreA, const AActor* IgnoreB) const
{
	UWorld* World = GetWorld();
	const float Radius = UGrimCreatureSettings::Get()->AI.LightAvoidRadius;
	if (!World || Radius <= 0.f)
	{
		return nullptr;
	}
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimCreatureLightAtTarget), false);
	TArray<FOverlapResult> Overlaps;
	World->OverlapMultiByObjectType(Overlaps, Point, FQuat::Identity, FCollisionObjectQueryParams(FCollisionObjectQueryParams::InitType::AllObjects), FCollisionShape::MakeSphere(Radius), Params);
	AActor* Best = nullptr;
	float BestDistance = TNumericLimits<float>::Max();
	for (const FOverlapResult& Overlap : Overlaps)
	{
		AActor* Actor = Overlap.GetActor();
		if (!Actor || Actor == IgnoreA || Actor == IgnoreB || UGrimElementalStatics::GetStateIntensity(Actor, GrimTags::State_Burning) <= 0.f)
		{
			continue;
		}
		const float Distance = FVector::Dist2D(Point, Actor->GetActorLocation());
		if (Distance <= Radius && Distance < BestDistance)
		{
			BestDistance = Distance;
			Best = Actor;
		}
	}
	return Best;
}

bool AGrimCreatureAIController::ThinkBehavior(AGrimCreature* Creature, EGrimCreatureAIState& InOutState)
{
	UWorld* World = GetWorld();
	const UGrimCreatureSpecies* Species = Creature->GetSpecies();
	const FGrimCreatureAITuning& AI = UGrimCreatureSettings::Get()->AI;
	const FVector Me = Creature->GetActorLocation();
	const double Now = World->GetTimeSeconds();
	switch (InOutState)
	{
	case EGrimCreatureAIState::Stunned:
	case EGrimCreatureAIState::Buried:
	case EGrimCreatureAIState::Sing:
	case EGrimCreatureAIState::Emerging:
		StopMoving();
		CalmUntil = 0.0;
		return true;
	case EGrimCreatureAIState::Wary:
	{
		Creature->SetRunning(false);
		CalmUntil = 0.0;
		// (가) 빛 피하는 종: 불빛 안의 상대 — 빛 가장자리(반경 + 여유)에서 서성인다(Q203).
		AActor* Light = FightTargetLight.IsValid() ? FightTargetLight.Get() : PreyLight.Get();
		if (Light)
		{
			AActor* Target = FightTargetLight.IsValid() ? (Creature->GetProvoker() ? Creature->GetProvoker() : NearestPlayer.Get()) : BestPrey.Get();
			const FVector Edge = GrimCreatureMath::CalcLightEdgePoint(Light->GetActorLocation(), Target ? Target->GetActorLocation() : Me, Me,
				AI.LightAvoidRadius, UGrimCreatureSettings::Get()->Behavior.LightEdgeMargin);
			MoveTowards(Edge, 80.f);
			return true;
		}
		// (나) 경계 종(세이렌): 가까이 온 플레이어에게 울음으로 경고하고 물러선다.
		if (Species->Watch.WarnRadius > 0.f && NearestPlayer.IsValid())
		{
			if (Now >= NextWarnCryTime)
			{
				NextWarnCryTime = Now + Species->Watch.WarnCryInterval;
				Creature->Cry();
			}
			const FVector Away = (Me - NearestPlayer->GetActorLocation()).GetSafeNormal2D();
			if (NearestPlayerDistance < Species->Watch.WarnRadius * 0.7f && !Away.IsNearlyZero())
			{
				MoveTowards(Me + Away * AI.MoveStepDistance * 0.5f, 60.f);
			}
			else
			{
				StopMoving();
			}
			return true;
		}
		StopMoving();
		return true;
	}
	default:
		return false;
	}
}

bool AGrimCreatureAIController::ThinkGuard(AGrimCreature* Creature)
{
	const UGrimCreatureSpecies* Species = Creature->GetSpecies();
	const UGrimCreatureTamingComponent* Taming = Creature->GetTaming();
	UWorld* World = GetWorld();
	const UGrimEcosystemSubsystem* Ecosystem = World ? World->GetSubsystem<UGrimEcosystemSubsystem>() : nullptr;
	if (!Species || !Taming || !Ecosystem || Species->Watch.GuardRadius <= 0.f)
	{
		return false;
	}
	const EGrimTamedCommand Command = Taming->GetCommand();
	if (Command != EGrimTamedCommand::Wait)
	{
		bGuardAnchorSet = false;
	}
	if (Command != EGrimTamedCommand::Wait && Command != EGrimTamedCommand::Roam)
	{
		return false;
	}
	const FVector Me = Creature->GetActorLocation();
	const AGrimCreatureBox* Box = Taming->GetHomeBox();
	// 기다리기: 명령을 받은 자리를 기억해 그 둘레를 지킨다(싸우다 끌려가지 않게).
	if (Command == EGrimTamedCommand::Wait && !bGuardAnchorSet)
	{
		GuardAnchor = Me;
		bGuardAnchorSet = true;
	}
	const FVector Anchor = Box ? Box->GetActorLocation() : (Command == EGrimTamedCommand::Roam ? Creature->GetHomeLocation() : GuardAnchor);
	// 지키는 곳(Q304): 집이 거점 안이면 그 거점 영역(BaseRadius), 아니면 집 둘레 GuardRadius.
	const UGrimBaseSubsystem* Bases = World->GetSubsystem<UGrimBaseSubsystem>();
	const AGrimBaseCore* BaseCore = Bases ? Bases->FindBaseAt(Anchor) : nullptr;
	auto InZone = [&](const FVector& Location)
	{
		return BaseCore ? BaseCore->IsInside(Location) : FVector::Dist2D(Anchor, Location) <= Species->Watch.GuardRadius;
	};
	AActor* Intruder = nullptr;
	float IntruderDistance = TNumericLimits<float>::Max();
	FString IntruderName;
	bool bOwnerHurt = false;
	// (b) 주인이 지키는 곳 안에서 맞았으면 때린 상대를 먼저.
	const UGrimTamerComponent* OwnerTamer = UGrimTamerComponent::FindForActor(Taming->GetOwnerPawn());
	FVector HurtWhere = FVector::ZeroVector;
	if (AActor* Attacker = OwnerTamer ? OwnerTamer->GetRecentAttacker(Species->Watch.OwnerHurtMemorySeconds, HurtWhere) : nullptr;
		Attacker && Attacker != Creature && InZone(HurtWhere))
	{
		Intruder = Attacker;
		IntruderDistance = FVector::Dist(Me, Attacker->GetActorLocation());
		bOwnerHurt = true;
	}
	// (a) 지키는 곳 안의 적대 마법 생물(야생 공격적 종 · 화난 생물) · 침입자(Faction.Intruder — 나중의 약탈자 NPC), 가장 가까운 것.
	if (!Intruder)
	{
		for (const TWeakObjectPtr<AGrimCreature>& Weak : Ecosystem->GetCreatures())
		{
			AGrimCreature* Other = Weak.Get();
			if (!Other || Other == Creature || Other->IsDead() || Other->GetInstance().IsTamed() || !Other->GetSpecies() || Other->IsShadowHidden())
			{
				continue;
			}
			const UGrimCreatureTamingComponent* OtherTaming = Other->GetTaming();
			const bool bHostile = Other->GetSpecies()->Temperament == EGrimCreatureTemperament::Aggressive || (OtherTaming && OtherTaming->IsEnraged());
			if (!bHostile || !InZone(Other->GetActorLocation()))
			{
				continue;
			}
			const float Distance = FVector::Dist(Me, Other->GetActorLocation());
			if (Distance < IntruderDistance)
			{
				IntruderDistance = Distance;
				Intruder = Other;
			}
		}
		for (TActorIterator<APawn> It(World); It; ++It)
		{
			APawn* Other = *It;
			if (!Other || Other->IsA<AGrimCreature>() || Other->GetPlayerState() || !IsValid(Other))
			{
				continue;
			}
			const UAbilitySystemComponent* PawnASC = UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(Other);
			const bool bTagged = Other->Tags.Contains(GrimCreatureTags::Faction_Intruder.GetTag().GetTagName())
				|| (PawnASC && PawnASC->HasMatchingGameplayTag(GrimCreatureTags::Faction_Intruder));
			if (!bTagged || !InZone(Other->GetActorLocation()))
			{
				continue;
			}
			const float Distance = FVector::Dist(Me, Other->GetActorLocation());
			if (Distance < IntruderDistance)
			{
				IntruderDistance = Distance;
				Intruder = Other;
			}
		}
	}
	if (!Intruder)
	{
		return false;
	}
	const AGrimCreature* IntruderCreature = Cast<AGrimCreature>(Intruder);
	IntruderName = IntruderCreature && IntruderCreature->GetSpecies() ? IntruderCreature->GetSpecies()->DisplayName.ToString() : Intruder->GetName();
	const double Now = World->GetTimeSeconds();
	// 1. 울음으로 알린다 — 주인에게 한 줄(접속해 있으면, 가까이 없어도).
	if (Now >= NextGuardAlertTime)
	{
		NextGuardAlertTime = Now + Species->Watch.GuardAlertCooldown;
		Creature->Cry();
		if (UGrimTamerComponent* Tamer = UGrimTamerComponent::FindForActor(Taming->GetOwnerPawn()))
		{
			const FString Name = Creature->GetInstance().Nickname.IsEmpty() ? Species->DisplayName.ToString() : Creature->GetInstance().Nickname;
			Tamer->SendNotice(bOwnerHurt
				? FString::Printf(TEXT("%s 이(가) 주인을 때린 %s 에게 달려든다"), *Name, *IntruderName)
				: FString::Printf(TEXT("%s 이(가) 침입자(%s)를 알린다"), *Name, *IntruderName));
		}
		UE_LOG(LogGrimCreatures, Display, TEXT("[Server] 방범 %s seed=%d %s %s 거리 %.0fcm 영역=%s"), *Creature->GetInstance().SpeciesId.ToString(),
			Creature->GetInstance().Seed, bOwnerHurt ? TEXT("주인을 때린") : TEXT("침입자"), *IntruderName, IntruderDistance, BaseCore ? TEXT("거점") : TEXT("집 둘레"));
	}
	// 2. 노래로 붙잡는다.
	if (Creature->IsSingingServer())
	{
		StopMoving();
		Creature->SetAIState(EGrimCreatureAIState::Sing);
		return true;
	}
	if (Creature->IsSongReady() && IntruderDistance <= Species->Song.Radius * 0.9f && Creature->StartSong(true))
	{
		StopMoving();
		return true;
	}
	// 3. 싸운다.
	Creature->SetRunning(true);
	if (Creature->GetSurfaceDistanceTo(Intruder) <= Creature->GetReadyAttackRange() * 0.9f)
	{
		StopMoving();
		Creature->TryAttack(Intruder);
	}
	else
	{
		MoveTowards(Intruder->GetActorLocation(), 10.f);
	}
	Creature->SetAIState(EGrimCreatureAIState::Fight);
	return true;
}

bool AGrimCreatureAIController::ThinkFlight(AGrimCreature* Creature, bool bMayFly, bool bFlee)
{
	const FGrimCreatureFlightTuning& Tuning = Creature->GetSpecies()->Flight;
	if (!Tuning.bEnabled)
	{
		return false;
	}
	Flight.Think(*Creature, Tuning, bMayFly, bFlee);
	if (!Flight.IsAirborne())
	{
		return false;
	}
	StopMoving();
	CalmUntil = 0.0;
	return true;
}

void AGrimCreatureAIController::HandlePawnDied(AGrimCreature* Creature, AActor* Killer)
{
	if (Creature)
	{
		Flight.HandleDied(*Creature);
	}
}

void AGrimCreatureAIController::Think()
{
	AGrimCreature* Creature = GetPawn<AGrimCreature>();
	UWorld* World = GetWorld();
	if (!Creature || !World || !Creature->GetSpecies() || !Creature->HasAuthority())
	{
		return;
	}
	if (Creature->IsDead())
	{
		StopMoving();
		World->GetTimerManager().ClearTimer(ThinkTimer);
		return;
	}

	const FGrimCreatureAITuning& AI = UGrimCreatureSettings::Get()->AI;
	const FGrimCreatureAbilityTuning& Abilities = UGrimCreatureSettings::Get()->Abilities;
	GatherSenses(Creature, LastSenses);
	// 길들인 생물은 주인 곁 판단(갈래 T)
	if (Creature->GetInstance().IsTamed())
	{
		ThinkTamed(Creature);
		return;
	}
	LastSenses.bEnraged = Creature->GetTaming() && Creature->GetTaming()->IsEnraged();
	const FGrimCreatureTemperamentInfo Info = Creature->GetTemperamentInfo();
	const FVector Me = Creature->GetActorLocation();
	const double Now = World->GetTimeSeconds();
	// 튀어나오는 중(맨드레이크)은 끝날 때까지 그대로.
	if (Creature->IsEmergingServer())
	{
		StopMoving();
		return;
	}
	EGrimCreatureAIState State = GrimCreatureMath::Decide(LastSenses, Info);

	// 나는 종: 한가하거나 도망칠 때만 난다. 싸움 · 잠 · 기절이면 내려앉은 뒤 공통 판단이 맡는다.
	const bool bFlee = State == EGrimCreatureAIState::Flee;
	const bool bCalm = State == EGrimCreatureAIState::Idle || State == EGrimCreatureAIState::Wander || State == EGrimCreatureAIState::Graze;
	if (ThinkFlight(Creature, bCalm || bFlee, bFlee))
	{
		Creature->SetAIState(State == EGrimCreatureAIState::Stunned || bFlee ? State : EGrimCreatureAIState::Wander);
		return;
	}

	// 다시 묻힘(Q301 · Q312 · Q338): 전투가 끝났다고 본 뒤(공용 전투 상태 — 맞거나 때린 지 조용한 시간 + 둘레에 위협 없음) ReburyCalmSeconds 가 지나면.
	const FGrimCreatureBurrowTuning& Burrow = Creature->GetSpecies()->Burrow;
	const UGrimCombatStateComponent* Combat = Creature->GetCombatState();
	if (Burrow.bEnabled && !Creature->IsBuried() && Combat)
	{
		if (Combat->IsCombatOverAt(Now))
		{
			if (CalmSince < 0.0)
			{
				CalmSince = Now;
				UE_LOG(LogGrimCreatures, Display, TEXT("[Server] 전투 끝 %s seed=%d — %.0f초 뒤 다시 묻힘"), *Creature->GetInstance().SpeciesId.ToString(), Creature->GetInstance().Seed, Burrow.ReburyCalmSeconds);
			}
			else if (GrimCreatureMath::ShouldRebury(true, Creature->GetInstance().IsTamed(), static_cast<float>(Now - CalmSince), Burrow.ReburyCalmSeconds))
			{
				CalmSince = -1.0;
				StopMoving();
				Creature->Rebury();
				return;
			}
		}
		else
		{
			CalmSince = -1.0;
		}
	}

	// 홀림 노래(세이렌): 싸울 상대가 가까우면 먼저 노래한다.
	if (State == EGrimCreatureAIState::Fight)
	{
		const AActor* SongTarget = Creature->GetProvoker() ? Creature->GetProvoker() : NearestPlayer.Get();
		const float TargetDistance = SongTarget ? static_cast<float>(FVector::Dist(Me, SongTarget->GetActorLocation())) : -1.f;
		if (GrimCreatureMath::ShouldStartSong(Creature->GetSpecies()->Song.bEnabled, Creature->IsSongReady(), State, TargetDistance, Creature->GetSpecies()->Song.TriggerRange)
			&& Creature->StartSong(false))
		{
			StopMoving();
			return;
		}
	}
	if (ThinkBehavior(Creature, State))
	{
		Creature->SetAIState(State);
		return;
	}

	switch (State)
	{
	case EGrimCreatureAIState::Flee:
	{
		Creature->SetRunning(true);
		// 무엇에서 도망치나: 불빛 → 때린 이 → 포식자 → 플레이어. 불붙었는데 위협이 없으면 아무 데로나.
		const AActor* Threat = nullptr;
		if (Info.bAvoidsLight && NearestLight.IsValid())
		{
			Threat = NearestLight.Get();
		}
		else if (AActor* Provoker = Creature->GetProvoker())
		{
			Threat = Provoker;
		}
		else if (NearestPredator.IsValid())
		{
			Threat = NearestPredator.Get();
		}
		else if (NearestPlayer.IsValid())
		{
			Threat = NearestPlayer.Get();
		}

		if (Threat && FVector::Dist(Me, Threat->GetActorLocation()) >= AI.FleeSafeDistance && !LastSenses.bBurning)
		{
			// 충분히 멀어졌다 — 멈춰서 지켜본다.
			StopMoving();
			State = EGrimCreatureAIState::Idle;
			break;
		}
		FVector Away = Threat ? (Me - Threat->GetActorLocation()).GetSafeNormal2D() : Creature->GetActorForwardVector().GetSafeNormal2D();
		if (Away.IsNearlyZero())
		{
			Away = GrimCreatureAILocal::RandomOffset2D(1.f).GetSafeNormal();
		}
		// 곧게만 달리지 않게 조금 흔든다.
		Away = Away.RotateAngleAxis(FMath::FRandRange(-30.f, 30.f), FVector::UpVector);
		MoveTowards(Me + Away * AI.MoveStepDistance, 50.f);
		CalmUntil = 0.0;
		break;
	}
	case EGrimCreatureAIState::Fight:
	case EGrimCreatureAIState::Hunt:
	{
		AActor* Target = nullptr;
		if (State == EGrimCreatureAIState::Hunt)
		{
			Target = BestPrey.Get();
		}
		else
		{
			Target = Creature->GetProvoker();
			if (!Target)
			{
				Target = NearestPlayer.Get();
			}
		}
		if (!Target)
		{
			StopMoving();
			State = EGrimCreatureAIState::Idle;
			break;
		}
		Creature->SetRunning(true);
		const float SurfaceDistance = Creature->GetSurfaceDistanceTo(Target);
		// 준비된 공격의 사거리까지 다가간다(원거리 기술이 쿨다운이면 물러서지 않고 붙는다).
		if (SurfaceDistance <= Creature->GetReadyAttackRange() * 0.9f)
		{
			StopMoving();
			Creature->TryAttack(Target);
		}
		else
		{
			MoveTowards(Target->GetActorLocation(), 10.f);
			// 그림자 걸음: 어두운 곳에서 멀리 있는 표적에게 숨어 다가간다.
			if (Creature->CanShadowStep() && IsDark() && SurfaceDistance > Abilities.ShadowStepMinTargetDistance)
			{
				Creature->StartShadowStep();
			}
		}
		CalmUntil = 0.0;
		break;
	}
	case EGrimCreatureAIState::Sleep:
		StopMoving();
		Creature->SetRunning(false);
		CalmUntil = 0.0;
		break;
	default:
	{
		// 한가함: 가만히 · 배회 · 풀 뜯기를 번갈아.
		Creature->SetRunning(false);
		const bool bCalmState = CalmState == EGrimCreatureAIState::Idle || CalmState == EGrimCreatureAIState::Wander || CalmState == EGrimCreatureAIState::Graze;
		if (Now >= CalmUntil || !bCalmState)
		{
			CalmState = GrimCreatureMath::PickCalmActivity(FMath::FRand(), Info.Diet, AI.CalmWeights);
			CalmUntil = Now + FMath::FRandRange(AI.CalmActivitySeconds.X, FMath::Max(AI.CalmActivitySeconds.X, AI.CalmActivitySeconds.Y));
			const FVector WanderGoal = Creature->GetHomeLocation() + GrimCreatureAILocal::RandomOffset2D(AI.WanderRadius);
			if (CalmState == EGrimCreatureAIState::Wander && Info.bAvoidsLight && FindLitLightNear(WanderGoal, Creature, nullptr))
			{
				// 켜진 불빛 안으로는 배회하지 않는다(Q203).
				CalmState = EGrimCreatureAIState::Idle;
			}
			if (CalmState == EGrimCreatureAIState::Wander)
			{
				MoveTowards(WanderGoal, 60.f);
			}
			else
			{
				StopMoving();
			}
		}
		else if (CalmState == EGrimCreatureAIState::Wander && !bHasMoveGoal)
		{
			// 다 왔다 — 남은 시간은 가만히.
			CalmState = EGrimCreatureAIState::Idle;
		}
		State = CalmState;
		break;
	}
	}

	Creature->SetAIState(State);
}

void AGrimCreatureAIController::ThinkTamed(AGrimCreature* Creature)
{
	// 일은 늘 나중이다: 이번 판단이 일을 이어 가지 않으면(싸움 · 도망 · 기절 · 노래 · 방범 · 탐) 내려놓는다.
	bool bWorking = false;
	ON_SCOPE_EXIT
	{
		if (!bWorking)
		{
			Work.Stop(*Creature);
		}
	};
	// 날다가 길들여졌으면 먼저 내려앉는다(길들인 뒤 나는 것은 아직 없다).
	if (ThinkFlight(Creature, false, false))
	{
		Creature->SetAIState(EGrimCreatureAIState::Follow);
		return;
	}
	// 종 행동: 기절 · 노래 중이면 제자리, 방범(세이렌)이면 침입자부터.
	if (Creature->IsStunnedServer() || Creature->IsSingingServer())
	{
		StopMoving();
		Creature->SetAIState(Creature->IsStunnedServer() ? EGrimCreatureAIState::Stunned : EGrimCreatureAIState::Sing);
		return;
	}
	const bool bRiddenOrOut = (Creature->GetMount() && Creature->GetMount()->IsRidden()) || (Creature->GetTaming() && Creature->GetTaming()->IsKnockedOut());
	if (!bRiddenOrOut && !LastSenses.bBurning && ThinkGuard(Creature))
	{
		return;
	}
	UWorld* World = GetWorld();
	const UGrimCreatureTamingComponent* Taming = Creature->GetTaming();
	const UGrimMountComponent* Mount = Creature->GetMount();
	const FGrimCreatureAITuning& AI = UGrimCreatureSettings::Get()->AI;
	const FGrimTamedBehaviorTuning& Behavior = UGrimTamingSettings::Get()->Behavior;
	APawn* OwnerPawn = Taming ? Taming->GetOwnerPawn() : nullptr;
	const FVector Me = Creature->GetActorLocation();

	// 플레이어(주인 · 친구)에게 맞은 것은 화내지 않는다 — 다른 생물에게 맞았을 때만 맞선다.
	AActor* Provoker = Creature->GetProvoker();
	if (const APawn* ProvokerPawn = Cast<APawn>(Provoker); ProvokerPawn && ProvokerPawn->GetPlayerState())
	{
		Provoker = nullptr;
	}
	if (Provoker && FVector::Dist(Me, Provoker->GetActorLocation()) > AI.ChaseGiveUpDistance)
	{
		Provoker = nullptr;
	}

	const FGrimCreatureTemperamentInfo Info = Creature->GetTemperamentInfo();
	FGrimTamedSenses Senses;
	Senses.bRidden = Mount && Mount->IsRidden();
	Senses.bKnockedOut = Taming && Taming->IsKnockedOut();
	Senses.bBurning = LastSenses.bBurning;
	Senses.bProvoked = Provoker != nullptr;
	Senses.bCanAttack = Info.bCanAttack;
	Senses.bTimid = Info.Temperament == EGrimCreatureTemperament::Timid;
	Senses.HealthRatio = LastSenses.HealthRatio;
	Senses.FleeHealthRatio = Info.FleeHealthRatio;
	Senses.Command = Taming ? Taming->GetCommand() : EGrimTamedCommand::Follow;
	Senses.OwnerDistance = OwnerPawn ? static_cast<float>(FVector::Dist2D(Me, OwnerPawn->GetActorLocation())) : -1.f;
	Senses.FollowDistance = Behavior.FollowDistance;
	const EGrimCreatureAIState State = GrimTamingMath::DecideTamed(Senses);

	switch (State)
	{
	case EGrimCreatureAIState::Ridden:
		// 탄 사람 입력으로 움직인다(UGrimMountComponent) — AI 는 손대지 않는다.
		StopMoving();
		break;
	case EGrimCreatureAIState::Flee:
	{
		Creature->SetRunning(true);
		FVector Away = Provoker ? (Me - Provoker->GetActorLocation()).GetSafeNormal2D() : Creature->GetActorForwardVector().GetSafeNormal2D();
		if (OwnerPawn && Provoker)
		{
			// 주인 쪽으로 물러난다.
			Away = (OwnerPawn->GetActorLocation() - Me).GetSafeNormal2D();
		}
		MoveTowards(Me + Away * AI.MoveStepDistance, 50.f);
		break;
	}
	case EGrimCreatureAIState::Fight:
		Creature->SetRunning(true);
		if (Provoker && Creature->GetSurfaceDistanceTo(Provoker) <= Creature->GetReadyAttackRange() * 0.9f)
		{
			StopMoving();
			Creature->TryAttack(Provoker);
		}
		else if (Provoker)
		{
			MoveTowards(Provoker->GetActorLocation(), 10.f);
		}
		break;
	case EGrimCreatureAIState::Follow:
		if (OwnerPawn)
		{
			if (Senses.OwnerDistance > Behavior.FollowTeleportDistance)
			{
				// 너무 멀다(지형에 걸림) — 주인 곁으로 옮겨 온다.
				const FVector Behind = OwnerPawn->GetActorLocation() - OwnerPawn->GetActorForwardVector().GetSafeNormal2D() * Behavior.SummonDistance;
				FVector Ground = Behind;
				if (UGrimEcosystemSubsystem::FindGround(World, Behind, Ground))
				{
					Creature->TeleportTo(Ground + FVector(0.f, 0.f, Creature->GetSimpleCollisionHalfHeight() + 2.f), Creature->GetActorRotation());
				}
			}
			Creature->SetRunning(Senses.OwnerDistance > Behavior.FollowRunDistance);
			MoveTowards(OwnerPawn->GetActorLocation(), Behavior.FollowDistance * 0.6f);
		}
		break;
	case EGrimCreatureAIState::Wander:
	{
		// 거점에 풀어놓음(R38): 집(내놓은 곳) 둘레를 천천히 배회한다. 상자에서 너무 멀어지면 집으로 되돌린다.
		const UGrimCreatureStorageSettings* StorageSettings = UGrimCreatureStorageSettings::Get();
		Creature->SetRunning(false);
		bWorking = Work.Think(*Creature);
		if (bWorking)
		{
			StopMoving();
			break;
		}
		const FVector Home = Creature->GetHomeLocation();
		const AGrimCreatureBox* Box = Taming ? Taming->GetHomeBox() : nullptr;
		const FVector Anchor = Box ? Box->GetActorLocation() : Home;
		if (FVector::Dist2D(Me, Anchor) > StorageSettings->BoxRoamRadius * StorageSettings->RoamLeashScale)
		{
			FVector Ground = Home;
			if (UGrimEcosystemSubsystem::FindGround(World, Home, Ground))
			{
				Creature->TeleportTo(Ground + FVector(0.f, 0.f, Creature->GetSimpleCollisionHalfHeight() + 2.f), Creature->GetActorRotation());
			}
			StopMoving();
		}
		const double Now = World->GetTimeSeconds();
		if (Now >= CalmUntil)
		{
			CalmUntil = Now + FMath::FRandRange(AI.CalmActivitySeconds.X, FMath::Max(AI.CalmActivitySeconds.X, AI.CalmActivitySeconds.Y));
			if (FMath::FRand() < 0.6f)
			{
				MoveTowards(Home + GrimCreatureAILocal::RandomOffset2D(StorageSettings->RoamWanderRadius), 60.f);
			}
			else
			{
				StopMoving();
			}
		}
		break;
	}
	default:
		// Stay · Idle · Sleep(기절) — 제자리
		Creature->SetRunning(false);
		StopMoving();
		break;
	}
	Creature->SetAIState(State);
}
