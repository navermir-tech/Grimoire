#include "Creatures/Boss/GrimBossAIController.h"
#include "Creatures/Boss/GrimBossCreature.h"
#include "Creatures/Boss/GrimBossMath.h"
#include "Creatures/Boss/GrimBossWeakSpot.h"
#include "Creatures/GrimCreatureTamingComponent.h"
#include "Magic/GrimMagicEffects.h"
#include "Magic/GrimMagicTags.h"
#include "Magic/GrimSpellAbility.h"
#include "Survival/GrimSurvivalTags.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "AbilitySystemComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"

AGrimBossAIController::AGrimBossAIController()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
}

void AGrimBossAIController::OnPossess(APawn* InPawn)
{
	Super::OnPossess(InPawn);
	// 생물의 판단(배회 · 먹이 · 달아나기)은 끄고 보스 판단만 — 생물 AI 의 타이머를 모두 지운다
	GetWorldTimerManager().ClearAllTimersForObject(this);
	SetActorTickEnabled(true);
}

bool AGrimBossAIController::IsPlayerDown(const APawn* Player)
{
	const UAbilitySystemComponent* ASC = Player ? UGrimSpellAbility::FindTargetASC(const_cast<APawn*>(Player)) : nullptr;
	if (!ASC)
	{
		return true;
	}
	return ASC->HasMatchingGameplayTag(GrimSurvivalTags::Status_Downed) || ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetHealthAttribute()) <= 0.f;
}

void AGrimBossAIController::GatherPlayers(const AGrimBossCreature* Boss, float Radius, TArray<APawn*>& OutPlayers)
{
	OutPlayers.Reset();
	const UWorld* World = Boss ? Boss->GetWorld() : nullptr;
	if (!World)
	{
		return;
	}
	const FVector Home = Boss->GetHome();
	for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
	{
		APawn* PlayerPawn = It->Get() ? It->Get()->GetPawn() : nullptr;
		if (!PlayerPawn || IsPlayerDown(PlayerPawn))
		{
			continue;
		}
		const FVector Location = PlayerPawn->GetActorLocation();
		// 방 안 = 집에서 둥근 거리 안 + 높이 차이가 방 높이 안(위층 · 아래층은 아니다)
		if (FVector::Dist2D(Location, Home) <= Radius && FMath::Abs(Location.Z - Home.Z) <= 1500.f)
		{
			OutPlayers.Add(PlayerPawn);
		}
	}
}

APawn* AGrimBossAIController::PickTarget(const AGrimBossCreature* Boss, const TArray<APawn*>& Players) const
{
	// 지금 상대가 아직 방 안이면 그대로, 아니면 가장 가까운 사람
	if (APawn* Current = Target.Get(); Current && Players.Contains(Current))
	{
		return Current;
	}
	APawn* Best = nullptr;
	float BestDistance = TNumericLimits<float>::Max();
	for (APawn* Player : Players)
	{
		const float Distance = FVector::Dist2D(Player->GetActorLocation(), Boss->GetActorLocation());
		if (Distance < BestDistance)
		{
			BestDistance = Distance;
			Best = Player;
		}
	}
	return Best;
}

void AGrimBossAIController::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	AGrimBossCreature* Boss = GetPawn<AGrimBossCreature>();
	if (!Boss || !HasAuthority() || Boss->IsDead())
	{
		return;
	}
	const FGrimBossRow* Row = Boss->GetRow();
	if (!Row)
	{
		return;
	}
	if (Boss->GetTaming() && Boss->GetTaming()->IsTamed())
	{
		// 길들였다(Q421 — 오픈 베타 3서클에서는 확률 0). 보스 판단을 멈추고 생물 AI 에 맡기지도 않는다(제자리)
		if (!bLoggedTamed)
		{
			bLoggedTamed = true;
			UE_LOG(LogGrimBoss, Display, TEXT("[Server] 보스 %s 길들여짐 — 보스 판단 멈춤"), *Boss->GetBossId().ToString());
		}
		return;
	}
	TickBoss(Boss, *Row, DeltaSeconds);
}

void AGrimBossAIController::TickBoss(AGrimBossCreature* Boss, const FGrimBossRow& Row, float DeltaSeconds)
{
	TArray<APawn*> Players;
	GatherPlayers(Boss, Row.ArenaRadius, Players);
	const EGrimBossPhase Phase = Boss->GetPhase();
	const float Elapsed = Boss->GetPhaseElapsed();

	// 성남(한 번) — 판단을 멈춰 둔 동안(시험)에도 센다
	if (Phase != EGrimBossPhase::Asleep && FGrimBossMath::ShouldEnrage(Boss->IsEnraged(), Boss->GetHealthRatio(), Row.EnrageHealthRatio))
	{
		Boss->SetEnraged(true);
		++EnrageCount;
		UE_LOG(LogGrimBoss, Display, TEXT("[Server] 보스 %s 성남 — 체력 %.0f/%.0f"), *Boss->GetBossId().ToString(), Boss->GetHealth(), Boss->GetMaxHealth());
	}
	if (bHold)
	{
		return;
	}

	if (Phase == EGrimBossPhase::Asleep)
	{
		float Nearest = TNumericLimits<float>::Max();
		for (const APawn* Player : Players)
		{
			Nearest = FMath::Min(Nearest, static_cast<float>(FVector::Dist2D(Player->GetActorLocation(), Boss->GetHome())));
		}
		if (FGrimBossMath::ShouldWake(Phase, Nearest, Row.WakeRadius, Boss->ConsumeWakeHit()))
		{
			StartWake(Boss, Row);
		}
		return;
	}

	// 방이 비면(모두 나갔거나 쓰러짐) 처음으로
	EmptySeconds = Players.IsEmpty() ? EmptySeconds + DeltaSeconds : 0.f;
	if (FGrimBossMath::ShouldReset(Phase, EmptySeconds, Row.ResetSeconds))
	{
		ResetToSleep();
		return;
	}

	switch (Phase)
	{
	case EGrimBossPhase::Waking:
		if (Elapsed >= Row.WakeSeconds)
		{
			Boss->SetPhase(EGrimBossPhase::Ready);
		}
		break;
	case EGrimBossPhase::Ready:
	{
		APawn* NewTarget = PickTarget(Boss, Players);
		Target = NewTarget;
		if (!NewTarget)
		{
			break; // 방이 비었다 — 되돌아가기를 기다린다
		}
		const FVector TargetLocation = NewTarget->GetActorLocation();
		const float Distance = FVector::Dist2D(TargetLocation, Boss->GetActorLocation());
		const int32 Index = FGrimBossMath::ChooseAttack(Row.Attacks, Distance, Boss->IsEnraged(), AttackCount);
		if (Index == INDEX_NONE)
		{
			// 어느 공격도 닿지 않는다 — 다가간다
			Boss->AddMovementInput((TargetLocation - Boss->GetActorLocation()).GetSafeNormal2D());
			break;
		}
		const float Remaining = TurnTowards(Boss, TargetLocation, Row.TurnRate, DeltaSeconds);
		if (Elapsed >= Row.ReadySeconds && Remaining <= 20.f)
		{
			StartAttack(Boss, Row, Index, NewTarget);
		}
		break;
	}
	case EGrimBossPhase::Attack:
		if (const FGrimBossAttack* Attack = Boss->GetAttack())
		{
			TickAttack(Boss, Row, *Attack, DeltaSeconds);
		}
		else
		{
			FinishAttack(Boss, Row);
		}
		break;
	case EGrimBossPhase::Tired:
		if (Elapsed >= Row.TiredSeconds)
		{
			Boss->SetPhase(EGrimBossPhase::Ready);
		}
		break;
	default:
		break;
	}
}

void AGrimBossAIController::StartWake(AGrimBossCreature* Boss, const FGrimBossRow& Row)
{
	// 사람 수 = 깨어날 때 던전 안의 사람(그 뒤에 들어와도 체력은 그대로)
	int32 Count = 0;
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		const APawn* PlayerPawn = It->Get() ? It->Get()->GetPawn() : nullptr;
		if (PlayerPawn && UGrimDungeonSubsystem::IsInDungeon(PlayerPawn))
		{
			++Count;
		}
	}
	WakePlayers = FMath::Max(1, Count);
	const float Scale = FGrimBossMath::HealthScaleFor(Row.HealthScale, WakePlayers);
	Boss->SetBossMaxHealth(Row.BaseHealth * Scale);
	Boss->SetSleepImmune(false);
	AttackCount = 0;
	EmptySeconds = 0.f;
	Target = nullptr;
	Boss->SetPhase(EGrimBossPhase::Waking);
	UE_LOG(LogGrimBoss, Display, TEXT("[Server] 보스 %s 깨어남 — 사람 %d · 체력 %.0f(×%.2f)"), *Boss->GetBossId().ToString(), WakePlayers, Boss->GetMaxHealth(), Scale);
}

void AGrimBossAIController::ForceWake()
{
	AGrimBossCreature* Boss = GetPawn<AGrimBossCreature>();
	const FGrimBossRow* Row = Boss ? Boss->GetRow() : nullptr;
	if (Row && Boss->GetPhase() == EGrimBossPhase::Asleep && !Boss->IsDead())
	{
		StartWake(Boss, *Row);
	}
}

void AGrimBossAIController::ForceTired()
{
	AGrimBossCreature* Boss = GetPawn<AGrimBossCreature>();
	if (Boss && !Boss->IsDead() && Boss->GetPhase() != EGrimBossPhase::Asleep)
	{
		EndCharge(Boss);
		Boss->SetPhase(EGrimBossPhase::Tired);
	}
}

void AGrimBossAIController::ForceAttack(int32 Index)
{
	AGrimBossCreature* Boss = GetPawn<AGrimBossCreature>();
	const FGrimBossRow* Row = Boss ? Boss->GetRow() : nullptr;
	if (!Row || Boss->IsDead() || !Row->Attacks.IsValidIndex(Index) || Boss->GetPhase() == EGrimBossPhase::Asleep || Boss->GetPhase() == EGrimBossPhase::Waking)
	{
		UE_LOG(LogGrimBoss, Warning, TEXT("ForceAttack %d: 깨어 있는 보스 · 표의 공격이 아니다"), Index);
		return;
	}
	TArray<APawn*> Players;
	GatherPlayers(Boss, Row->ArenaRadius, Players);
	APawn* Chosen = PickTarget(Boss, Players);
	if (!Chosen)
	{
		UE_LOG(LogGrimBoss, Warning, TEXT("ForceAttack %d: 방 안에 사람이 없다"), Index);
		return;
	}
	EndCharge(Boss);
	StartAttack(Boss, *Row, Index, Chosen);
}

void AGrimBossAIController::ResetToSleep()
{
	AGrimBossCreature* Boss = GetPawn<AGrimBossCreature>();
	const FGrimBossRow* Row = Boss ? Boss->GetRow() : nullptr;
	if (!Row || Boss->IsDead())
	{
		return;
	}
	EndCharge(Boss);
	if (UCharacterMovementComponent* Move = Boss->GetCharacterMovement())
	{
		Move->StopMovementImmediately();
	}
	const float HalfHeight = Boss->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	Boss->TeleportTo(Boss->GetHome() + FVector(0.f, 0.f, HalfHeight + 2.f), FRotator(0.f, Boss->GetHomeYaw(), 0.f), false, true);
	Boss->SetEnraged(false);
	Boss->SetBossMaxHealth(Row->BaseHealth);
	Boss->ClearProvoker();
	Boss->SetSleepImmune(true);
	Boss->ConsumeWakeHit();
	AttackCount = 0;
	EmptySeconds = 0.f;
	Target = nullptr;
	Boss->SetPhase(EGrimBossPhase::Asleep);
	UE_LOG(LogGrimBoss, Display, TEXT("[Server] 보스 %s 처음으로 — 방이 %.0f 초 비었다"), *Boss->GetBossId().ToString(), Row->ResetSeconds);
}

float AGrimBossAIController::TurnTowards(AGrimBossCreature* Boss, const FVector& Point, float TurnRate, float DeltaSeconds) const
{
	const FVector To = (Point - Boss->GetActorLocation()).GetSafeNormal2D();
	if (To.IsNearlyZero())
	{
		return 0.f;
	}
	const FRotator Current = Boss->GetActorRotation();
	const FRotator Want(0.f, To.Rotation().Yaw, 0.f);
	const FRotator Next = FMath::RInterpConstantTo(FRotator(0.f, Current.Yaw, 0.f), Want, DeltaSeconds, TurnRate);
	Boss->SetActorRotation(Next);
	return FMath::Abs(FMath::FindDeltaAngleDegrees(Next.Yaw, Want.Yaw));
}

void AGrimBossAIController::StartAttack(AGrimBossCreature* Boss, const FGrimBossRow& Row, int32 Index, APawn* InTarget)
{
	const FGrimBossAttack& Attack = Row.Attacks[Index];
	HitThisAttack.Reset();
	bCharging = false;
	bStompDone = false;
	StuckSeconds = 0.f;
	Target = InTarget;
	FVector Point = InTarget->GetActorLocation();
	if (const ACharacter* TargetCharacter = Cast<ACharacter>(InTarget))
	{
		Point.Z -= TargetCharacter->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	}
	if (Attack.Kind == EGrimBossAttackKind::Charge)
	{
		// 달릴 길은 시작에서 정한다(예고 줄과 같은 길) — 노린 사람 쪽으로 Range 만큼
		ChargeDir = (Point - Boss->GetActorLocation()).GetSafeNormal2D();
		if (ChargeDir.IsNearlyZero())
		{
			ChargeDir = Boss->GetActorForwardVector().GetSafeNormal2D();
		}
		Point = Boss->GetActorLocation() + ChargeDir * Attack.Range;
	}
	++AttackCount;
	Boss->SetPhase(EGrimBossPhase::Attack, Index, Point);
	UE_LOG(LogGrimBoss, Display, TEXT("[Server] 보스 %s 공격 %s → %s"), *Boss->GetBossId().ToString(), *Attack.Name.ToString(), *GetNameSafe(InTarget));
}

void AGrimBossAIController::TickAttack(AGrimBossCreature* Boss, const FGrimBossRow& Row, const FGrimBossAttack& Attack, float DeltaSeconds)
{
	const float Elapsed = Boss->GetPhaseElapsed();
	TArray<APawn*> Players;
	GatherPlayers(Boss, Row.ArenaRadius + 500.f, Players);

	switch (Attack.Kind)
	{
	case EGrimBossAttackKind::Beam:
		if (FGrimBossMath::IsAttackActive(Attack, Elapsed))
		{
			const FVector Origin = Boss->GetHornLocation();
			const float Yaw = Boss->GetActorRotation().Yaw + FGrimBossMath::BeamYawAt(Attack, Elapsed);
			for (APawn* Player : Players)
			{
				if (HitThisAttack.Contains(Player))
				{
					continue;
				}
				const FVector Point = Player->GetActorLocation();
				if (!FGrimBossMath::IsInBeam(Origin, Yaw, Point, Attack.Range, Attack.Width, 40.f))
				{
					continue;
				}
				// 기둥 뒤에 숨으면 안 맞는다
				FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimBossBeam), false, Boss);
				Params.AddIgnoredActor(Player);
				if (AGrimBossWeakSpot* Spot = Boss->GetWeakSpot())
				{
					Params.AddIgnoredActor(Spot);
				}
				if (GetWorld()->LineTraceTestByChannel(Origin, Point, ECC_Visibility, Params))
				{
					continue;
				}
				HitThisAttack.Add(Player);
				HitPlayer(Boss, Player, Attack, FVector::ZeroVector);
			}
		}
		break;
	case EGrimBossAttackKind::Charge:
		if (Elapsed < Attack.WindupSeconds)
		{
			// 예고 동안 달릴 쪽을 본다
			TurnTowards(Boss, Boss->GetActorLocation() + ChargeDir * 1000.f, Row.TurnRate * 2.f, DeltaSeconds);
			break;
		}
		if (!bCharging)
		{
			bCharging = true;
			ChargeStart = Boss->GetActorLocation();
			LastChargeLocation = ChargeStart;
			Boss->SetActorRotation(FRotator(0.f, ChargeDir.Rotation().Yaw, 0.f));
			if (UCharacterMovementComponent* Move = Boss->GetCharacterMovement())
			{
				SavedMaxAcceleration = Move->MaxAcceleration;
				Move->MaxAcceleration = FMath::Max(Move->MaxAcceleration, Attack.Speed * 6.f);
				Move->MaxWalkSpeed = Attack.Speed;
				Move->Velocity = ChargeDir * Attack.Speed;
			}
		}
		{
			const FVector Location = Boss->GetActorLocation();
			const float Travelled = FVector::Dist2D(Location, ChargeStart);
			LastChargeLocation = Location;
			// 막힘은 이동 컴포넌트의 실제 속도로 본다(벽에 박으면 줄어든다). 틱 사이 거리를 이번 틱 시간에 견주면 긴 프레임(스크린숏 · 끊김)이 막힘으로 읽혔다
			const UCharacterMovementComponent* ChargeMove = Boss->GetCharacterMovement();
			const float NowSpeed = ChargeMove ? ChargeMove->Velocity.Size2D() : 0.f;
			StuckSeconds = (Elapsed > Attack.WindupSeconds + 0.2f && NowSpeed < Attack.Speed * 0.25f) ? StuckSeconds + DeltaSeconds : 0.f;
			const bool bOutOfArena = FVector::Dist2D(Location + ChargeDir * 200.f, Boss->GetHome()) > Row.ArenaRadius;
			if (Travelled >= Attack.Range || Elapsed >= Attack.WindupSeconds + Attack.ActiveSeconds || StuckSeconds > 0.15f || bOutOfArena)
			{
				const UCharacterMovementComponent* Move = Boss->GetCharacterMovement();
				UE_LOG(LogGrimBoss, Display, TEXT("[Server] 보스 %s 돌진 끝 — %s · 달린 %.0f cm · %.2f 초 · 속도 %.0f · 이동 모드 %d"), *Boss->GetBossId().ToString(),
					Travelled >= Attack.Range ? TEXT("거리") : StuckSeconds > 0.15f ? TEXT("막힘") : bOutOfArena ? TEXT("방 끝") : TEXT("시간"),
					Travelled, Elapsed - Attack.WindupSeconds, Move ? Move->Velocity.Size2D() : -1.f, Move ? static_cast<int32>(Move->MovementMode.GetValue()) : -1);
				EndCharge(Boss);
				FinishAttack(Boss, Row);
				return;
			}
			Boss->AddMovementInput(ChargeDir);
			const float Reach = Boss->GetCapsuleComponent()->GetScaledCapsuleRadius() + Attack.Width;
			const FVector Front = Location + ChargeDir * Boss->GetCapsuleComponent()->GetScaledCapsuleRadius();
			for (APawn* Player : Players)
			{
				const FVector Point = Player->GetActorLocation();
				if (HitThisAttack.Contains(Player) || FVector::Dist2D(Point, Front) > Reach || FMath::Abs(Point.Z - Location.Z) > 300.f)
				{
					continue;
				}
				HitThisAttack.Add(Player);
				// 달리는 쪽 + 옆으로 밀어낸다
				const FVector Side = (Point - Location).GetSafeNormal2D();
				HitPlayer(Boss, Player, Attack, ((ChargeDir + Side).GetSafeNormal2D() * Attack.Knockback) + FVector(0.f, 0.f, Attack.Knockback * 0.35f));
			}
		}
		return;
	case EGrimBossAttackKind::Stomp:
		if (!bStompDone && Elapsed >= Attack.WindupSeconds)
		{
			bStompDone = true;
			const FVector Center = Boss->GetAttackPoint();
			for (APawn* Player : Players)
			{
				const FVector Point = Player->GetActorLocation();
				if (FVector::Dist2D(Point, Center) <= Attack.Width + 40.f && FMath::Abs(Point.Z - Center.Z) <= 400.f)
				{
					HitThisAttack.Add(Player);
					HitPlayer(Boss, Player, Attack, ((Point - Center).GetSafeNormal2D() * Attack.Knockback) + FVector(0.f, 0.f, Attack.Knockback * 0.5f));
				}
			}
		}
		break;
	}
	if (Elapsed >= Attack.TotalSeconds)
	{
		FinishAttack(Boss, Row);
	}
}

void AGrimBossAIController::EndCharge(AGrimBossCreature* Boss)
{
	if (!bCharging || !Boss)
	{
		return;
	}
	bCharging = false;
	if (UCharacterMovementComponent* Move = Boss->GetCharacterMovement())
	{
		if (SavedMaxAcceleration > 0.f)
		{
			Move->MaxAcceleration = SavedMaxAcceleration;
		}
		if (const FGrimBossRow* Row = Boss->GetRow())
		{
			Move->MaxWalkSpeed = Row->WalkSpeed;
		}
		Move->StopMovementImmediately();
	}
}

void AGrimBossAIController::FinishAttack(AGrimBossCreature* Boss, const FGrimBossRow& Row)
{
	// 공격 뒤 지침 — 약한 곳이 드러난다(뿔이 푸르게)
	Boss->SetPhase(EGrimBossPhase::Tired);
}

void AGrimBossAIController::HitPlayer(AGrimBossCreature* Boss, APawn* Player, const FGrimBossAttack& Attack, const FVector& Push)
{
	UAbilitySystemComponent* SourceASC = Boss->GetAbilitySystemComponent();
	UAbilitySystemComponent* TargetASC = UGrimSpellAbility::FindTargetASC(Player);
	if (SourceASC && TargetASC && Attack.Damage > 0.f)
	{
		FGameplayEffectSpecHandle Spec = SourceASC->MakeOutgoingSpec(UGrimGE_SpellDamage::StaticClass(), 1.f, SourceASC->MakeEffectContext());
		if (Spec.IsValid())
		{
			Spec.Data->SetSetByCallerMagnitude(GrimMagicTags::SetByCaller_Damage, Attack.Damage);
			if (Attack.Element.IsValid())
			{
				Spec.Data->AddDynamicAssetTag(Attack.Element);
			}
			SourceASC->ApplyGameplayEffectSpecToTarget(*Spec.Data.Get(), TargetASC);
		}
	}
	if (ACharacter* PlayerCharacter = Cast<ACharacter>(Player); PlayerCharacter && !Push.IsNearlyZero())
	{
		PlayerCharacter->LaunchCharacter(Push, true, true);
	}
	UE_LOG(LogGrimBoss, Display, TEXT("[Server] 보스 %s %s → %s 피해 %.0f"), *Boss->GetBossId().ToString(), *Attack.Name.ToString(), *Player->GetName(), Attack.Damage);
}
