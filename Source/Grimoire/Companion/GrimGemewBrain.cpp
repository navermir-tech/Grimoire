// 젬냥 서버 판단 — 따라오기 · 날기 · 기다려 · 선물 · 알리기 · 곁잠 · 모닥불 · 기분 주기(docs/systems/companion 「상태」)
#include "Companion/GrimGemew.h"
#include "Companion/GrimCompanionComponent.h"
#include "Companion/GrimCompanionSettings.h"
#include "Companion/GrimGemewBody.h"
#include "AbilitySystemComponent.h"
#include "AbilitySystemGlobals.h"
#include "Components/CapsuleComponent.h"
#include "Core/GrimCombatStateComponent.h"
#include "Core/GrimGameplayTags.h"
#include "Core/GrimTargetingTypes.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureSpecies.h"
#include "Dressing/GrimDressingTypes.h"
#include "Dressing/GrimHarvestCell.h"
#include "Dressing/GrimJournalComponent.h"
#include "Dressing/GrimReactiveProp.h"
#include "Engine/DataTable.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Environment/GrimTimeOfDaySubsystem.h"
#include "Environment/GrimWeatherSubsystem.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PhysicsVolume.h"
#include "GameFramework/PlayerState.h"
#include "Interaction/GrimElementalObject.h"
#include "Interaction/GrimElementalStateComponent.h"
#include "Items/GrimItemPickup.h"
#include "Items/GrimItemStatics.h"
#include "Save/GrimPlayerIdentity.h"
#include "Survival/GrimBed.h"
#include "Survival/GrimSleepPose.h"
#include "Survival/GrimSurvivalSettings.h"
#include "Survival/GrimSurvivalTags.h"
#include "Survival/GrimVitalAttributeSet.h"

// ───────────────────────── 조회 도우미 ─────────────────────────

FVector AGrimGemew::GetFeet() const
{
	return GetActorLocation() - FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
}

FVector AGrimGemew::GetPawnFeet(const APawn* Pawn)
{
	if (const ACharacter* Character = Cast<ACharacter>(Pawn))
	{
		return Character->GetActorLocation() - FVector(0.f, 0.f, Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	}
	return Pawn ? Pawn->GetActorLocation() : FVector::ZeroVector;
}

FString AGrimGemew::GetOwnerKey() const
{
	return OwnerPlayerState ? FGrimPlayerIdentity::ResolveServerSide(OwnerPlayerState) : FString();
}

bool AGrimGemew::IsOwnerSleeping(APawn* OwnerPawn) const
{
	const UAbilitySystemComponent* ASC = UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(OwnerPlayerState);
	return ASC && ASC->HasMatchingGameplayTag(GrimSurvivalTags::Status_Sleeping);
}

bool AGrimGemew::IsOwnerInCombat(APawn* OwnerPawn) const
{
	const UGrimCombatStateComponent* Combat = UGrimCombatStateComponent::FindFor(OwnerPawn);
	return Combat && Combat->IsInCombat();
}

int32 AGrimGemew::GetGameDay() const
{
	const UGrimTimeOfDaySubsystem* Time = GetWorld() ? GetWorld()->GetSubsystem<UGrimTimeOfDaySubsystem>() : nullptr;
	return Time ? Time->GetDayIndex() : 0;
}

float AGrimGemew::GetGameHour() const
{
	const UGrimTimeOfDaySubsystem* Time = GetWorld() ? GetWorld()->GetSubsystem<UGrimTimeOfDaySubsystem>() : nullptr;
	return Time ? Time->GetHours() : 12.f;
}

bool AGrimGemew::IsWaterBelow(const FVector& Location, float& OutSurfaceZ) const
{
	// 물 = 물 볼륨(PhysicsVolume bWaterVolume — 켈피 · 탈것과 같은 규칙). 발 아래 조금까지 본다(떠 있을 때도 물 위인지)
	const float Probe = UGrimCompanionSettings::Get()->Follow.HoverClearance + 90.f;
	for (TActorIterator<APhysicsVolume> It(GetWorld()); It; ++It)
	{
		APhysicsVolume* Volume = *It;
		if (!Volume || !Volume->bWaterVolume)
		{
			continue;
		}
		if (Volume->EncompassesPoint(Location) || Volume->EncompassesPoint(Location - FVector(0.f, 0.f, Probe)))
		{
			const float SurfaceZ = Volume->GetComponentsBoundingBox().Max.Z;
			// 땅이 수면보다 위면 물이 아니다 — 바다 볼륨은 맵 전체 아래까지 넓어 해변 땅 밑에도 있다
			FHitResult Hit;
			FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimGemewWater), false, this);
			if (GetWorld()->LineTraceSingleByChannel(Hit, Location, Location - FVector(0.f, 0.f, Probe + 60.f), ECC_WorldStatic, Params) && Hit.ImpactPoint.Z > SurfaceZ + 5.f)
			{
				continue;
			}
			OutSurfaceZ = SurfaceZ;
			return true;
		}
	}
	return false;
}

AGrimBed* AGrimGemew::FindOwnerBed(APawn* OwnerPawn) const
{
	if (!OwnerPawn)
	{
		return nullptr;
	}
	const float Radius = UGrimCompanionSettings::Get()->Rest.BedSearchRadius;
	AGrimBed* Best = nullptr;
	float BestDistSq = Radius * Radius;
	for (TActorIterator<AGrimBed> It(GetWorld()); It; ++It)
	{
		const float DistSq = FVector::DistSquared(It->GetActorLocation(), OwnerPawn->GetActorLocation());
		if (DistSq < BestDistSq)
		{
			BestDistSq = DistSq;
			Best = *It;
		}
	}
	return Best;
}

AActor* AGrimGemew::FindLitCampfire(const FVector& Near, float Radius) const
{
	AActor* Best = nullptr;
	float BestDistSq = Radius * Radius;
	for (TActorIterator<AGrimCampfire> It(GetWorld()); It; ++It)
	{
		const UGrimElementalStateComponent* Fire = It->GetElementalState();
		const float DistSq = FVector::DistSquared(It->GetActorLocation(), Near);
		if (Fire && Fire->GetStateIntensity(GrimTags::State_Burning) > 0.f && DistSq < BestDistSq)
		{
			BestDistSq = DistSq;
			Best = *It;
		}
	}
	return Best;
}

// ───────────────────────── 틱(서버 — 이동 입력) ─────────────────────────

void AGrimGemew::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!HasAuthority())
	{
		return;
	}
	UCharacterMovementComponent* Move = GetCharacterMovement();
	const bool bStep = TickStep(DeltaSeconds);
	// 뛰어오르기: 웅크려 박차는 동안은 제자리(몸이 먼저 떠오르지 않게)
	const UGrimGemewBody* Body = UGrimCompanionSettings::LoadBody();
	const double TakeOffAt = FlyPhaseUntil - UGrimCompanionSettings::Get()->Follow.TakeOffSeconds;
	const bool bPush = Body && Fly == EGrimGemewFly::TakeOff && GetWorld()->GetTimeSeconds() - TakeOffAt < Body->TakeOffPushSeconds;
	if (!bStep && !bPush && !DesiredInput.IsNearlyZero())
	{
		AddMovementInput(DesiredInput.GetClampedToMaxSize(1.f), 1.f, true);
		if (Move && Body && DesiredInput.SizeSquared2D() > 0.0001)
		{
			// 남은 각이 클수록 빨리, 다가갈수록 천천히 돈다 — 생각할 때마다 휙 돌고 멈추는 것(나는 동안 0 ↔ 340 °/s)이 안 보이게
			const float Left = FMath::Abs(FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw, DesiredInput.Rotation().Yaw));
			Move->RotationRate.Yaw = FMath::Clamp(Left * Body->TurnSharpness, 30.f, Body->MaxTurnRate);
		}
	}
	// 막힘: 걸어가려는데 거의 못 나간다(낮은 담 · 바위) → 날기 판단 · 오래면 옮기기
	const float Wanted = bStep || bPush ? 0.f : DesiredInput.Size2D();
	if (Wanted > 0.1f && Move)
	{
		const float Expected = Move->IsFlying() ? Move->MaxFlySpeed : Move->MaxWalkSpeed;
		const float Actual = GetVelocity().Size2D();
		BlockedSeconds = Actual < Expected * 0.25f * Wanted ? BlockedSeconds + DeltaSeconds : FMath::Max(0.f, BlockedSeconds - DeltaSeconds * 2.f);
	}
	else
	{
		BlockedSeconds = FMath::Max(0.f, BlockedSeconds - DeltaSeconds);
	}
	if (!bStep && DesiredInput.IsNearlyZero())
	{
		TickFace(DeltaSeconds);
	}
}

// ───────────────────────── 판단 ─────────────────────────

void AGrimGemew::Think()
{
	if (!HasAuthority())
	{
		return;
	}
	APawn* OwnerPawn = OwnerPlayerState ? OwnerPlayerState->GetPawn() : nullptr;
	const double Now = GetWorld()->GetTimeSeconds();
	if (!OwnerPawn)
	{
		StopMoving();
		return;
	}
	// 주인이 가만히 있나(모닥불 곁 웅크리기)
	if (FVector::DistSquared2D(OwnerPawn->GetActorLocation(), OwnerLastLocation) > FMath::Square(30.f))
	{
		OwnerLastLocation = OwnerPawn->GetActorLocation();
		OwnerIdleSince = Now;
	}
	// 싸움 사건(기분 — 연출만)
	const bool bCombat = IsOwnerInCombat(OwnerPawn);
	if (bCombat && !bWasOwnerInCombat)
	{
		CombatSince = Now;
	}
	else if (!bCombat && bWasOwnerInCombat)
	{
		ServerMoodEvent(TEXT("WonTogether"));
	}
	bWasOwnerInCombat = bCombat;
	// 선물을 주인이 받았나(사라질 때가 되기 전에 픽업이 없어졌다)
	if (LastGiftExpire > 0.0)
	{
		if (!LastGiftPickup.IsValid() && Now < LastGiftExpire - 0.25)
		{
			ServerMoodEvent(TEXT("GiftGiven"));
			LastGiftExpire = 0.0;
		}
		else if (Now >= LastGiftExpire)
		{
			LastGiftExpire = 0.0;
		}
	}
	if (FacePawn.IsValid() && Now >= PetHoldUntil && State != EGrimGemewState::GiftDrop)
	{
		FacePawn.Reset();
	}

	ThinkRest(OwnerPawn, Now);

	switch (State)
	{
	case EGrimGemewState::FirstNight:
		StopMoving();
		break;
	case EGrimGemewState::Wait:
		ThinkWait(OwnerPawn, Now);
		break;
	case EGrimGemewState::SleepBelly:
		DesiredInput = FVector::ZeroVector;
		break;
	case EGrimGemewState::WakeUp:
		DesiredInput = FVector::ZeroVector;
		if (Now >= StateUntil)
		{
			SetState(EGrimGemewState::Follow);
		}
		break;
	case EGrimGemewState::Dodge:
		DesiredInput = FVector::ZeroVector;
		if (Now >= StateUntil)
		{
			SetState(StateBeforeDodge == EGrimGemewState::Dodge ? EGrimGemewState::Follow : StateBeforeDodge);
		}
		break;
	case EGrimGemewState::Campfire:
	{
		const AActor* Fire = CampfireActor.Get();
		const UGrimElementalStateComponent* Flame = Fire ? Cast<AGrimCampfire>(Fire)->GetElementalState() : nullptr;
		const bool bLit = Flame && Flame->GetStateIntensity(GrimTags::State_Burning) > 0.f;
		const float Away = Fire ? FVector::Dist2D(Fire->GetActorLocation(), OwnerPawn->GetActorLocation()) : 1e9f;
		if (!bLit || Away > UGrimCompanionSettings::Get()->Rest.CampfireRadius * 1.3f || Now - OwnerIdleSince < 0.5)
		{
			SetState(EGrimGemewState::Follow);
		}
		else
		{
			StopMoving();
		}
		break;
	}
	case EGrimGemewState::GiftGo:
	case EGrimGemewState::GiftPick:
	case EGrimGemewState::GiftReturn:
	case EGrimGemewState::GiftDrop:
		ThinkGift(OwnerPawn, Now);
		break;
	default:
		ThinkFollow(OwnerPawn, Now);
		break;
	}
}

void AGrimGemew::ThinkFollow(APawn* OwnerPawn, double Now)
{
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	// 반가움 · 놀람의 잠깐 떠 있기 → 내려앉기
	if (EmoteHoverUntil > 0.0)
	{
		DesiredInput = FVector::ZeroVector;
		if (Now < EmoteHoverUntil)
		{
			return;
		}
		EmoteHoverUntil = 0.0;
		SetFly(EGrimGemewFly::Land);
		FlyPhaseUntil = Now + Settings->Follow.LandSeconds;
		return;
	}
	if (Now < PetHoldUntil)
	{
		StopMoving();
		return;
	}
	const FVector OwnerFeet = GetPawnFeet(OwnerPawn);
	const bool bCombat = IsOwnerInCombat(OwnerPawn);

	// 모닥불 곁 — 주인이 불 곁에 가만히 있으면 웅크린다(연출만)
	if (!bCombat && Now - OwnerIdleSince > Settings->Rest.CampfireIdleSeconds && Fly == EGrimGemewFly::None)
	{
		if (AActor* Fire = FindLitCampfire(OwnerFeet, Settings->Rest.CampfireRadius))
		{
			CampfireActor = Fire;
			const FVector FireFeet = Fire->GetActorLocation();
			const FVector Side = (OwnerFeet - FireFeet).GetSafeNormal2D().RotateAngleAxis(bRightSide ? 55.f : -55.f, FVector::UpVector);
			const FVector Spot = FireFeet + Side * Settings->Rest.CampfireDistance;
			if (MoveToward(FVector(Spot.X, Spot.Y, OwnerFeet.Z), 45.f, OwnerPawn, Now, false))
			{
				StopMoving();
				// 멈춤 동작을 끝내고, 얼굴이 불 쪽에 오게 돈 다음에 눕는다(누운 채 돌지 않게)
				if (Step != EGrimGemewStep::None || GetGroundSpeed() > 8.f || TryTurn(GetCurlYaw(Fire)))
				{
					return;
				}
				SetState(EGrimGemewState::Campfire);
				ServerMoodEvent(TEXT("Campfire"));
				ServerSpeak(TEXT("Campfire"));
			}
			return;
		}
	}

	// 선물(규칙대로 — 기분과 상관없이, Q264)
	if (!bCombat && Now >= NextGiftTime && Fly == EGrimGemewFly::None && StartGift(OwnerPawn, Now))
	{
		return;
	}

	// 따라 설 자리(주인 뒤 옆) — 멈춰 있다 움직이기 시작할 때만 옆을 정한다
	if (LastMove == EGrimGemewMove::Stay)
	{
		const FVector ToMe = GetActorLocation() - OwnerPawn->GetActorLocation();
		bRightSide = FVector::CrossProduct(OwnerPawn->GetActorForwardVector(), ToMe).Z >= 0.f;
	}
	const FVector Spot = GrimCompanionMath::CalcFollowSpot(OwnerFeet, OwnerPawn->GetActorRotation().Yaw, Settings->Follow.FollowOffset, bRightSide);
	MoveToward(Spot, Settings->Follow.StopDistance, OwnerPawn, Now, true);
}

bool AGrimGemew::MoveToward(const FVector& TargetFeet, float StopDistance, APawn* OwnerPawn, double Now, bool bTargetIsOwner)
{
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	FGrimGemewFollowTuning Tuning = Settings->Follow;
	Tuning.StopDistance = StopDistance;
	Tuning.StartDistance = bTargetIsOwner ? FMath::Max(Settings->Follow.StartDistance, StopDistance + 60.f) : StopDistance;
	if (!bTargetIsOwner)
	{
		Tuning.TeleportDistance = TNumericLimits<float>::Max(); // 선물 자리로는 옮기지 않는다
	}

	const FVector Feet = GetFeet();
	FGrimGemewFollowInput In;
	In.Distance2D = FVector::Dist2D(Feet, TargetFeet);
	In.HeightDiff = TargetFeet.Z - Feet.Z;
	In.BlockedSeconds = BlockedSeconds;
	In.bMoving = LastMove != EGrimGemewMove::Stay;

	// 날아 따라가기 입력: 주인 움직임(평활 속도 · 움직인 · 멈춘 시간 · 옮긴 거리), 날던 · 땅에 있던 시간, 천장, 싸움, 물고 있나
	const FGrimGemewFollowTuning& Follow = Settings->Follow;
	const float OwnerSpeedNow = OwnerPawn ? OwnerPawn->GetVelocity().Size2D() : 0.f;
	OwnerSpeedSmoothed = FMath::Lerp(OwnerSpeedSmoothed, OwnerSpeedNow, 0.5f);
	if (OwnerSpeedSmoothed >= Follow.OwnerMoveSpeed)
	{
		if (OwnerMovingSince < 0.0)
		{
			OwnerMovingSince = Now;
			OwnerMoveStart = OwnerPawn->GetActorLocation();
		}
		OwnerStillSince = -1.0;
	}
	else
	{
		OwnerMovingSince = -1.0;
		if (OwnerSpeedSmoothed <= Follow.OwnerStillSpeed)
		{
			OwnerStillSince = OwnerStillSince < 0.0 ? Now : OwnerStillSince;
		}
		else
		{
			OwnerStillSince = -1.0;
		}
	}
	In.bTargetIsOwner = bTargetIsOwner;
	In.OwnerMovingSeconds = OwnerMovingSince >= 0.0 ? static_cast<float>(Now - OwnerMovingSince) : 0.f;
	In.OwnerTravel = OwnerMovingSince >= 0.0 && OwnerPawn ? FVector::Dist2D(OwnerPawn->GetActorLocation(), OwnerMoveStart) : 0.f;
	In.OwnerStillSeconds = OwnerStillSince >= 0.0 ? static_cast<float>(Now - OwnerStillSince) : 0.f;
	In.bEscorting = LastMove == EGrimGemewMove::Escort;
	In.EscortSeconds = In.bEscorting && EscortSince >= 0.0 ? static_cast<float>(Now - EscortSince) : 0.f;
	In.GroundSeconds = static_cast<float>(Now - GroundSince);
	In.bCombat = IsOwnerInCombat(OwnerPawn);
	In.bCarrying = !CarriedItem.IsNone();
	if (Follow.bEscortEnabled && Follow.CeilingCheck > 0.f)
	{
		FCollisionQueryParams Params(SCENE_QUERY_STAT(GemewCeiling), false, this);
		Params.AddIgnoredActor(OwnerPawn);
		const FVector Head = GetActorLocation();
		bLowCeiling = GetWorld()->LineTraceTestByChannel(Head, Head + FVector(0.f, 0.f, Follow.CeilingCheck), ECC_Visibility, Params);
	}
	In.bLowCeiling = bLowCeiling;

	// 떨어지는 중(주인 · 젬냥 자신이 턱에서 미끄러짐) → 활공
	float FallSeconds = 0.f;
	const ACharacter* OwnerCharacter = Cast<ACharacter>(OwnerPawn);
	const UCharacterMovementComponent* OwnerMove = OwnerCharacter ? OwnerCharacter->GetCharacterMovement() : nullptr;
	if (bTargetIsOwner && OwnerMove && OwnerMove->IsFalling())
	{
		OwnerFallSince = OwnerFallSince < 0.0 ? Now : OwnerFallSince;
		FallSeconds = static_cast<float>(Now - OwnerFallSince);
	}
	else
	{
		OwnerFallSince = -1.0;
	}
	const UCharacterMovementComponent* Move = GetCharacterMovement();
	if (Move && Move->IsFalling() && Fly == EGrimGemewFly::None && GetVelocity().Z < -350.f)
	{
		FallSeconds = FMath::Max(FallSeconds, Tuning.OwnerFallGlideSeconds); // 높은 데서 미끄러졌다 — 바로 활공
	}
	In.OwnerFallingSeconds = FallSeconds;

	float SurfaceZ = 0.f;
	In.bWater = IsWaterBelow(GetActorLocation(), SurfaceZ) || (bTargetIsOwner && OwnerMove && OwnerMove->IsSwimming());

	EGrimGemewMove Decision = GrimCompanionMath::DecideFollowMove(In, Tuning);
	if ((Decision == EGrimGemewMove::Escort) != In.bEscorting)
	{
		if (Decision == EGrimGemewMove::Escort)
		{
			EscortSince = Now;
		}
		else
		{
			GroundSince = Now;
		}
		UE_LOG(LogGrimCompanion, Display, TEXT("[Server] 젬냥(%s) 날아 따라가기 %s — 주인 %.0f cm/s · 움직임 %.1f 초 · %.0f cm · 멈춤 %.1f 초 · 거리 %.0f cm%s%s%s"),
			*GetNameSafe(OwnerPlayerState), Decision == EGrimGemewMove::Escort ? TEXT("뜸") : *FString::Printf(TEXT("끝(%s)"), GrimCompanionMath::MoveName(Decision)),
			OwnerSpeedSmoothed, In.OwnerMovingSeconds, In.OwnerTravel, In.OwnerStillSeconds, In.Distance2D,
			In.bLowCeiling ? TEXT(" · 천장 낮음") : TEXT(""), In.bCombat ? TEXT(" · 싸움") : TEXT(""), In.bCarrying ? TEXT(" · 물고") : TEXT(""));
	}
	if (Decision != LastMove && Decision != EGrimGemewMove::Escort && !In.bEscorting)
	{
		UE_LOG(LogGrimCompanion, Verbose, TEXT("[Server] 젬냥(%s) 걸음 %s → %s(거리 %.0f)"), *GetNameSafe(OwnerPlayerState), GrimCompanionMath::MoveName(LastMove), GrimCompanionMath::MoveName(Decision), In.Distance2D);
	}
	ApplyMove(Decision, TargetFeet, Now);
	LastMove = Decision;
	return Decision == EGrimGemewMove::Stay;
}

void AGrimGemew::ApplyMove(EGrimGemewMove Move, const FVector& TargetFeet, double Now)
{
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	const FGrimGemewFollowTuning& Tuning = Settings->Follow;
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	const FVector Feet = GetFeet();
	const FVector Flat = FVector(TargetFeet.X - Feet.X, TargetFeet.Y - Feet.Y, 0.f);
	const float Dist2D = Flat.Size();

	auto BeginLanding = [&]()
	{
		if (Fly != EGrimGemewFly::None && Fly != EGrimGemewFly::Land)
		{
			SetFly(EGrimGemewFly::Land);
			FlyPhaseUntil = Now + Tuning.LandSeconds;
			Movement->SetMovementMode(MOVE_Falling);
		}
		if (Fly == EGrimGemewFly::Land && Now >= FlyPhaseUntil && Movement->IsMovingOnGround())
		{
			SetFly(EGrimGemewFly::None);
		}
	};

	switch (Move)
	{
	case EGrimGemewMove::Stay:
		DesiredInput = FVector::ZeroVector;
		BeginLanding();
		break;

	case EGrimGemewMove::Walk:
	case EGrimGemewMove::Trot:
	case EGrimGemewMove::Run:
		BeginLanding();
		if (Fly == EGrimGemewFly::TakeOff)
		{
			SetFly(EGrimGemewFly::Land);
			FlyPhaseUntil = Now + Tuning.LandSeconds;
			Movement->SetMovementMode(MOVE_Falling);
		}
		// 속도 사다리 — 애님 땅 속도와 같은 값(발 안 밀림). 내려앉는 중엔 걷지 않는다(착지 애님이 끝나고 걸음으로)
		Movement->MaxWalkSpeed = GrimCompanionMath::GroundGaitSpeed(Move, !CarriedItem.IsNone(), Tuning);
		DesiredInput = Fly == EGrimGemewFly::Land ? FVector::ZeroVector : Flat.GetSafeNormal();
		break;

	case EGrimGemewMove::Escort:
	{
		// 날아 따라가기 — 주인 어깨 옆 뒤 높이에서, 주인 속도에 맞춰(따라잡기). 주인이 멈추면 맴돌며 낮춘다
		if (Fly == EGrimGemewFly::None || Fly == EGrimGemewFly::Land)
		{
			SetFly(EGrimGemewFly::TakeOff);
			FlyPhaseUntil = Now + Tuning.TakeOffSeconds;
			Movement->SetMovementMode(MOVE_Flying);
		}
		if (Fly == EGrimGemewFly::TakeOff && Now >= FlyPhaseUntil)
		{
			SetFly(EGrimGemewFly::Forward);
		}
		else if (Fly != EGrimGemewFly::TakeOff)
		{
			// 거의 제자리면 맴돌기(Hover), 아니면 앞으로 날기
			SetFly(Dist2D < Tuning.StopDistance * 0.6f && OwnerSpeedSmoothed < Tuning.OwnerMoveSpeed ? EGrimGemewFly::Hover : EGrimGemewFly::Forward);
		}
		if (!Movement->IsFlying())
		{
			Movement->SetMovementMode(MOVE_Flying);
		}
		const bool bCombatNow = OwnerPlayerState && IsOwnerInCombat(OwnerPlayerState->GetPawn());
		const float StillSeconds = OwnerStillSince >= 0.0 ? static_cast<float>(Now - OwnerStillSince) : 0.f;
		float Height = bCombatNow ? Tuning.CombatEscortHeight : Tuning.EscortHeight;
		if (!bCombatNow && StillSeconds >= Tuning.DescendAfterOwnerStillSeconds)
		{
			Height = Tuning.HoverClearance; // 곧 내려앉는다 — 미리 낮춘다
		}
		const float WantZ = TargetFeet.Z + Height;
		const float Vertical = FMath::Clamp((WantZ - Feet.Z) / 120.f, -1.f, 1.f);
		// 목표 앞 25 cm 안이면 앞으로는 멈춘다. 속도는 주인 속도 + 남은 거리 따라잡기
		const float Ahead = FMath::Max(0.f, Dist2D - 25.f);
		Movement->MaxFlySpeed = GrimCompanionMath::CalcEscortSpeed(OwnerSpeedSmoothed, Ahead, Tuning);
		const float Forward = Dist2D < 25.f ? 0.f : (Fly == EGrimGemewFly::TakeOff ? 0.25f : 1.f);
		// 뛰어오르기도 목표 높이까지만(빠른 날기 속도에 0.9 를 그대로 주면 3 m 넘게 솟는다)
		const float Up = Fly == EGrimGemewFly::TakeOff ? FMath::Clamp(Vertical, 0.2f, 0.9f) : Vertical;
		DesiredInput = Flat.GetSafeNormal() * Forward + FVector(0.f, 0.f, Up);
		break;
	}

	case EGrimGemewMove::Fly:
	case EGrimGemewMove::HoverWater:
	case EGrimGemewMove::Glide:
	{
		const bool bGlide = Move == EGrimGemewMove::Glide;
		if (Fly == EGrimGemewFly::None || Fly == EGrimGemewFly::Land)
		{
			// 활공은 떨어지면서 날개를 펴니 뛰어오르기가 없다
			SetFly(bGlide ? EGrimGemewFly::Glide : EGrimGemewFly::TakeOff);
			FlyPhaseUntil = Now + (bGlide ? 0.0 : Tuning.TakeOffSeconds);
			Movement->SetMovementMode(MOVE_Flying);
			FlyClimbZ = Feet.Z;
		}
		if (Fly == EGrimGemewFly::TakeOff && Now >= FlyPhaseUntil)
		{
			SetFly(bGlide ? EGrimGemewFly::Glide : (Move == EGrimGemewMove::HoverWater ? EGrimGemewFly::Hover : EGrimGemewFly::Forward));
		}
		else if (Fly != EGrimGemewFly::TakeOff)
		{
			const EGrimGemewFly Want = bGlide ? EGrimGemewFly::Glide
				: (Move == EGrimGemewMove::HoverWater && Dist2D < Tuning.StartDistance ? EGrimGemewFly::Hover : EGrimGemewFly::Forward);
			SetFly(Want);
		}
		if (!Movement->IsFlying())
		{
			Movement->SetMovementMode(MOVE_Flying);
		}
		Movement->MaxFlySpeed = bGlide ? Tuning.GlideSpeed : Tuning.FlySpeed;

		// 높이: 목표 발 높이 + 띄움. 물 위는 수면 + 띄움. 막혀서 난 것이면 걸린 자리보다 2.5 m 위까지 오른다
		float SurfaceZ = 0.f;
		float WantZ = TargetFeet.Z + Tuning.HoverClearance;
		if (Move == EGrimGemewMove::HoverWater && IsWaterBelow(GetActorLocation(), SurfaceZ))
		{
			WantZ = FMath::Max(WantZ, SurfaceZ + Tuning.HoverClearance);
		}
		if (BlockedSeconds >= Tuning.BlockedFlySeconds)
		{
			FlyClimbZ = FMath::Max(FlyClimbZ, Feet.Z + 250.f);
		}
		if (Move == EGrimGemewMove::Fly && FlyClimbZ > WantZ && Dist2D > Tuning.StopDistance)
		{
			WantZ = FlyClimbZ;
		}
		float Vertical = FMath::Clamp((WantZ - Feet.Z) / 120.f, -1.f, 1.f);
		if (bGlide)
		{
			Vertical = FMath::Clamp(Vertical, -0.55f, 0.05f); // 활공은 천천히 내려가기만
		}
		// 오르는 중엔 앞으로 덜 — 턱 모서리에 부딪지 않게
		const float Forward = Dist2D < 25.f ? 0.f : (Fly == EGrimGemewFly::TakeOff ? 0.25f : FMath::Clamp(1.f - FMath::Max(0.f, Vertical) * 0.6f, 0.3f, 1.f));
		DesiredInput = Flat.GetSafeNormal() * Forward + FVector(0.f, 0.f, Fly == EGrimGemewFly::TakeOff ? 0.9f : Vertical);
		BlockedSeconds = Move == EGrimGemewMove::Fly ? BlockedSeconds : 0.f;
		break;
	}

	case EGrimGemewMove::Teleport:
		ServerTeleportToOwner();
		break;
	}
}

void AGrimGemew::StopMoving()
{
	DesiredInput = FVector::ZeroVector;
	if (Fly != EGrimGemewFly::None && EmoteHoverUntil <= 0.0)
	{
		const double Now = GetWorld()->GetTimeSeconds();
		UCharacterMovementComponent* Movement = GetCharacterMovement();
		if (Fly != EGrimGemewFly::Land)
		{
			SetFly(EGrimGemewFly::Land);
			FlyPhaseUntil = Now + UGrimCompanionSettings::Get()->Follow.LandSeconds;
			Movement->SetMovementMode(MOVE_Falling);
		}
		else if (Now >= FlyPhaseUntil && Movement->IsMovingOnGround())
		{
			SetFly(EGrimGemewFly::None);
		}
	}
	LastMove = EGrimGemewMove::Stay;
}

void AGrimGemew::ServerTeleportToOwner()
{
	const APawn* OwnerPawn = OwnerPlayerState ? OwnerPlayerState->GetPawn() : nullptr;
	if (!HasAuthority() || !OwnerPawn)
	{
		return;
	}
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	// 주인 뒤(카메라 밖 쪽)에 놓는다
	const FVector Spot = GrimCompanionMath::CalcFollowSpot(GetPawnFeet(OwnerPawn), OwnerPawn->GetActorRotation().Yaw, Settings->Follow.FollowOffset * FVector2D(1.4f, 0.6f), bRightSide);
	TeleportNear(Spot, OwnerPawn->GetActorRotation().Yaw);
	UE_LOG(LogGrimCompanion, Display, TEXT("[Server] 젬냥(%s) 주인 곁으로 옮김"), *GetNameSafe(OwnerPlayerState));
}

void AGrimGemew::TeleportNear(const FVector& Feet, float Yaw)
{
	const float HalfHeight = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Drop = UGrimItemStatics::FindDropLocation(GetWorld(), Feet + FVector(0.f, 0.f, 50.f), HalfHeight, this);
	TeleportTo(Drop + FVector(0.f, 0.f, 2.f), FRotator(0.f, Yaw, 0.f), false, true);
	SetFly(EGrimGemewFly::None);
	GetCharacterMovement()->SetMovementMode(MOVE_Falling);
	BlockedSeconds = 0.f;
	DesiredInput = FVector::ZeroVector;
	LastMove = EGrimGemewMove::Stay;
}

// ───────────────────────── 기다려 ─────────────────────────

void AGrimGemew::ThinkWait(APawn* OwnerPawn, double Now)
{
	StopMoving();
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	const float Distance = FVector::Dist2D(GetActorLocation(), OwnerPawn->GetActorLocation());
	// 오래 혼자 둠 → 서운함(연출만). 돌아오면 등 돌린 채 한마디
	if (!bAloneNoticed && Now - WaitSince > Settings->Mood.AloneSeconds && Distance > Settings->Follow.RunDistance)
	{
		bAloneNoticed = true;
		ServerMoodEvent(TEXT("Alone"));
	}
	if (bAloneNoticed && Distance < Settings->Follow.StartDistance)
	{
		bAloneNoticed = false;
		WaitSince = Now;
		ServerEmote(EGrimGemewEmote::Sulk);
		ServerSpeak(TEXT("Return"), true);
	}
}

// ───────────────────────── 곁잠 · 깸 · 아침 ─────────────────────────

void AGrimGemew::ThinkRest(APawn* OwnerPawn, double Now)
{
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	const bool bSleeping = IsOwnerSleeping(OwnerPawn);
	if (bSleeping && !bOwnerWasSleeping)
	{
		OwnerSleepSince = Now;
	}
	const bool bJustWoke = !bSleeping && bOwnerWasSleeping;
	bOwnerWasSleeping = bSleeping;

	// 주인이 침대 · 침낭에 누웠다 → 조금 뒤 배 위로(첫 밤 · 기다려 중이면 그대로 — 따라오는 젬냥만)
	const bool bCanClimb = State == EGrimGemewState::Follow || State == EGrimGemewState::Campfire;
	if (bSleeping && bCanClimb && Now - OwnerSleepSince >= Settings->Rest.ClimbDelay)
	{
		if (AGrimBed* Bed = FindOwnerBed(OwnerPawn))
		{
			SleepBed = Bed;
			// 주인이 누운 자세(Q354 — 잠 자세 서브시스템)면 가슴 뼈 위, 머리를 주인 머리 쪽으로. 아니면(자세 꺼짐) 매트리스 위 가운데
			FVector Spot;
			FRotator Facing;
			FTransform Chest;
			bool bChest = false;
			const UGrimSleepPoseSubsystem* Pose = GetWorld()->GetSubsystem<UGrimSleepPoseSubsystem>();
			if (Pose && Pose->GetChestTransform(Cast<ACharacter>(OwnerPawn), Chest))
			{
				Spot = Chest.GetLocation() + Chest.GetRotation().RotateVector(Settings->Rest.ChestOffset);
				Facing = FRotator(0.f, Chest.Rotator().Yaw, 0.f);
				bChest = true;
			}
			else
			{
				FBox Box = Bed->GetComponentsBoundingBox(false);
				const FVector Center = Box.GetCenter();
				Spot = FVector(Center.X, Center.Y, Box.Max.Z) + Bed->GetActorRotation().RotateVector(Settings->Rest.BellyOffset);
				Facing = FRotator(0.f, Bed->GetActorRotation().Yaw + 90.f, 0.f);
			}
			StopMoving();
			SetFly(EGrimGemewFly::None);
			GetCharacterMovement()->DisableMovement();
			SetActorLocationAndRotation(Spot + FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight()), Facing, false, nullptr, ETeleportType::TeleportPhysics);
			CarriedItem = NAME_None;
			SetState(EGrimGemewState::SleepBelly);
			ServerMoodEvent(TEXT("SleepTogether"));
			ServerSpeak(TEXT("SleepTogether"));
			UE_LOG(LogGrimCompanion, Display, TEXT("[Server] 젬냥(%s) 곁잠 — %s 위%s"), *GetNameSafe(OwnerPlayerState), *Bed->GetName(), bChest ? TEXT(" · 주인 가슴") : TEXT(""));
		}
	}
	if (State == EGrimGemewState::SleepBelly && !bSleeping)
	{
		// 깸 → 기지개 켜며 내려온다(침대 옆)
		const AGrimBed* Bed = SleepBed.Get();
		const FVector Side = Bed ? Bed->GetRespawnTransform().GetLocation() : OwnerPawn->GetActorLocation() + OwnerPawn->GetActorRightVector() * 120.f;
		GetCharacterMovement()->SetMovementMode(MOVE_Falling);
		TeleportNear(FVector(Side.X, Side.Y, GetPawnFeet(OwnerPawn).Z), GetActorRotation().Yaw);
		SetState(EGrimGemewState::WakeUp, Settings->Rest.WakeSeconds);
		ServerMoodEvent(TEXT("Greet"));
		ServerSpeak(TEXT("Wake"));
		return;
	}
	// 깼는데 배 위가 아니었다(첫 밤 · 따라오는 중) — 아침 인사
	if (bJustWoke && State == EGrimGemewState::Follow)
	{
		ServerEmote(EGrimGemewEmote::Greet);
		ServerMoodEvent(TEXT("Greet"));
		ServerSpeak(TEXT("Morning"));
	}
}

// ───────────────────────── 선물 ─────────────────────────

void AGrimGemew::ScheduleNextGift(double Now)
{
	const FGrimGemewGiftTuning& Gift = UGrimCompanionSettings::Get()->Gift;
	NextGiftTime = Now + FMath::FRandRange(Gift.IntervalMin, FMath::Max(Gift.IntervalMin, Gift.IntervalMax));
}

void AGrimGemew::ServerForceGift()
{
	if (!HasAuthority())
	{
		return;
	}
	if (State != EGrimGemewState::Follow)
	{
		SetState(EGrimGemewState::Follow);
	}
	NextGiftTime = 0.0;
	Think();
}

bool AGrimGemew::StartGift(APawn* OwnerPawn, double Now)
{
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	const FGrimGemewGiftTuning& Tuning = Settings->Gift;
	const FString OwnerKey = GetOwnerKey();
	const FVector OwnerFeet = GetPawnFeet(OwnerPawn);
	ScheduleNextGift(Now);

	// 둘레 채집점(주인이 아직 거두지 않은 것) — 채집점은 비우지 않는다(따로 굴림)
	struct FPoint
	{
		FVector Location;
		FName Kind;
	};
	TArray<FPoint> Points;
	for (TActorIterator<AGrimHarvestCell> It(GetWorld()); It; ++It)
	{
		const TArray<FGrimHarvestPoint>& CellPoints = It->GetPoints();
		for (int32 i = 0; i < CellPoints.Num(); ++i)
		{
			const FVector Location = CellPoints[i].Transform.GetLocation();
			if (FVector::DistSquared(Location, OwnerFeet) <= FMath::Square(Tuning.SearchRadius) && !It->IsHarvestedFor(i, OwnerKey))
			{
				Points.Add({ Location, CellPoints[i].Kind });
			}
		}
	}
	FName HarvestItem;
	int32 HarvestMin = 1;
	int32 HarvestMax = 1;
	FName HarvestKind;
	if (!Points.IsEmpty())
	{
		const FPoint& Chosen = Points[FMath::RandRange(0, Points.Num() - 1)];
		GiftSpot = Chosen.Location;
		HarvestKind = Chosen.Kind;
		if (const FGrimHarvestNodeRow* Row = FGrimDressingData::FindHarvestNode(Chosen.Kind))
		{
			HarvestItem = Row->Item;
			HarvestMin = Row->CountMin;
			HarvestMax = Row->CountMax;
		}
	}
	else
	{
		// 채집점이 없다 — 덤불 속 어딘가(6 ~ 10 m)에서 물어 온다
		const FVector Dir = FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f).Vector();
		GiftSpot = OwnerFeet + Dir * FMath::FRandRange(600.f, 1000.f);
	}

	TArray<const FGrimGemewGiftRow*> Rows;
	if (const UDataTable* Table = UGrimCompanionSettings::GetGiftsTable())
	{
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			Rows.Add(reinterpret_cast<const FGrimGemewGiftRow*>(Pair.Value));
		}
	}
	bool bHungry = false;
	if (const UAbilitySystemComponent* OwnerASC = UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(OwnerPlayerState))
	{
		const float MaxHunger = GetDefault<UGrimSurvivalSettings>()->Tuning.MaxHunger;
		bHungry = MaxHunger > 0.f && OwnerASC->GetNumericAttribute(UGrimVitalAttributeSet::GetHungerAttribute()) / MaxHunger < Tuning.HungryRatio;
	}
	const GrimCompanionMath::FGiftChoice Choice = GrimCompanionMath::ChooseGift(HarvestItem, HarvestMin, HarvestMax, Tuning.HarvestGiftWeight,
		Rows, bHungry, Tuning.HungryFoodScale, FMath::FRand(), FMath::FRand());
	if (Choice.Item.IsNone() || !UGrimItemStatics::IsKnownItem(Choice.Item))
	{
		return false;
	}
	PendingGiftItem = Choice.Item;
	PendingGiftCount = FMath::Max(1, Choice.Count);
	bGiftFromHarvest = Choice.bFromHarvest;
	bGiftPicked = false;
	bGiftDropped = false;
	SetState(EGrimGemewState::GiftGo, Tuning.GiveUpSeconds);
	UE_LOG(LogGrimCompanion, Display, TEXT("[Server] 젬냥(%s) 선물 찾으러 감 — %s ×%d(%s%s%s) %.0f m%s"), *GetNameSafe(OwnerPlayerState),
		*PendingGiftItem.ToString(), PendingGiftCount, Choice.bFromHarvest ? TEXT("채집점 ") : TEXT("선물 표"), Choice.bFromHarvest ? *HarvestKind.ToString() : TEXT(""),
		HarvestKind.IsNone() || Choice.bFromHarvest ? TEXT("") : TEXT(" — 채집점 곁에서"), FVector::Dist2D(GiftSpot, GetFeet()) / 100.f, bHungry ? TEXT(" · 주인 배고픔") : TEXT(""));
	return true;
}

void AGrimGemew::ThinkGift(APawn* OwnerPawn, double Now)
{
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	const FGrimGemewGiftTuning& Tuning = Settings->Gift;
	switch (State)
	{
	case EGrimGemewState::GiftGo:
	{
		if (IsOwnerInCombat(OwnerPawn))
		{
			SetState(EGrimGemewState::Follow); // 싸움이 나면 주인 곁으로(다음 선물은 그대로 굴린 때)
			return;
		}
		const bool bArrived = MoveToward(GiftSpot, 70.f, OwnerPawn, Now, false);
		if (bArrived || Now >= StateUntil)
		{
			StopMoving();
			SetState(EGrimGemewState::GiftPick, Tuning.PickSeconds);
		}
		break;
	}
	case EGrimGemewState::GiftPick:
		StopMoving();
		if (!bGiftPicked && Now >= StateSince + Tuning.PickSeconds * 0.55f)
		{
			bGiftPicked = true;
			CarriedItem = PendingGiftItem;
			RefreshCarryMesh();
		}
		if (Now >= StateUntil)
		{
			SetState(EGrimGemewState::GiftReturn, Tuning.GiveUpSeconds);
		}
		break;
	case EGrimGemewState::GiftReturn:
	{
		const FVector Front = GetPawnFeet(OwnerPawn) + OwnerPawn->GetActorForwardVector() * 80.f;
		const bool bArrived = MoveToward(Front, 60.f, OwnerPawn, Now, true);
		if (Now >= StateUntil && !bArrived)
		{
			ServerTeleportToOwner();
		}
		if (bArrived || Now >= StateUntil)
		{
			StopMoving();
			FacePawn = OwnerPawn;
			SetState(EGrimGemewState::GiftDrop, Tuning.DropSeconds);
		}
		break;
	}
	case EGrimGemewState::GiftDrop:
		StopMoving();
		if (!bGiftDropped && Now >= StateSince + Tuning.DropSeconds * 0.6f)
		{
			bGiftDropped = true;
			DropGift(OwnerPawn);
		}
		if (Now >= StateUntil)
		{
			FacePawn.Reset();
			SetState(EGrimGemewState::Follow);
		}
		break;
	default:
		break;
	}
}

void AGrimGemew::DropGift(APawn* OwnerPawn)
{
	const FGrimGemewGiftTuning& Tuning = UGrimCompanionSettings::Get()->Gift;
	const FVector OwnerFeet = GetPawnFeet(OwnerPawn);
	const FVector Toward = (GetActorLocation() - OwnerPawn->GetActorLocation()).GetSafeNormal2D();
	const FVector Wanted = OwnerFeet + Toward * 55.f + FVector(0.f, 0.f, 20.f);
	const FVector Location = UGrimItemStatics::FindDropLocation(GetWorld(), Wanted, 10.f, this);
	AGrimItemPickup* Pickup = UGrimItemStatics::SpawnPickup(this, PendingGiftItem, PendingGiftCount, Location);
	CarriedItem = NAME_None;
	RefreshCarryMesh();
	if (!Pickup)
	{
		return;
	}
	// 주인만 잠깐 줍는다 — 그 뒤 사라진다. 가방이 가득이면 저절로 줍기가 못 넣어 발치에 남는다(가방 참 알림 한 번)
	Pickup->SetOwnerPriority(GetOwnerKey(), Tuning.OwnerOnlySeconds);
	Pickup->SetLifeSpan(Tuning.OwnerOnlySeconds + 0.5f);
	LastGiftPickup = Pickup;
	LastGiftExpire = GetWorld()->GetTimeSeconds() + Tuning.OwnerOnlySeconds;
	++GiftCount;
	ServerSpeak(TEXT("Gift"));
	UE_LOG(LogGrimCompanion, Display, TEXT("[Server] 젬냥(%s) 선물 내려놓음 %s ×%d — 주인 %s 만 %.0f 초"), *GetNameSafe(OwnerPlayerState), *PendingGiftItem.ToString(), PendingGiftCount, *GetNameSafe(OwnerPawn), Tuning.OwnerOnlySeconds);
}

// ───────────────────────── 알리기 ─────────────────────────

void AGrimGemew::Scan()
{
	APawn* OwnerPawn = OwnerPlayerState ? OwnerPlayerState->GetPawn() : nullptr;
	if (!HasAuthority() || !OwnerPawn || State == EGrimGemewState::FirstNight)
	{
		return;
	}
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	const FGrimGemewCalloutTuning& Tuning = Settings->Callout;
	const double Now = GetWorld()->GetTimeSeconds();
	const FVector OwnerLocation = OwnerPawn->GetActorLocation();
	const bool bCombat = IsOwnerInCombat(OwnerPawn);
	UGrimCompanionComponent* OwnerComp = Companion.Get();

	auto RecentlyCalled = [&](AActor* Actor)
	{
		const double* Last = CalledActors.Find(Actor);
		return Last && Now - *Last < Tuning.SameTargetSeconds;
	};
	auto Callout = [&](FName Branch, FName MoodEvent, const FVector& Where, EGrimGemewEmote Emote)
	{
		// 몸짓 · 시선 · 결정 빛은 늘(모두에게) — 말은 규칙대로(싸움 · 쉬는 시간 · 대화 중 — 주인 기기가 막음)
		SetLook(Where, Tuning.LookSeconds);
		ServerEmote(Emote);
		ServerMoodEvent(MoodEvent);
		const bool bSpoke = ServerSpeak(Branch);
		++CalloutCount;
		UE_LOG(LogGrimCompanion, Display, TEXT("[Server] 젬냥(%s) 알리기 %s → (%.0f, %.0f) %.0f m%s"), *GetNameSafe(OwnerPlayerState), *Branch.ToString(),
			Where.X, Where.Y, FVector::Dist(Where, OwnerLocation) / 100.f, bSpoke ? TEXT("") : TEXT(" — 말은 안 함(쉬는 시간 · 싸움)"));
	};

	// ① 위험 — 적대 생물(늘 한다: 싸움 중에도). 처음 보는 종은 함께 기록
	AGrimCreature* Danger = nullptr;
	float DangerDistSq = FMath::Square(Tuning.DangerRadius);
	AGrimCreature* NewSpecies = nullptr;
	float NewSpeciesDistSq = FMath::Square(Tuning.DiscoveryRadius);
	for (TActorIterator<AGrimCreature> It(GetWorld()); It; ++It)
	{
		AGrimCreature* Creature = *It;
		if (Creature->IsDead() || Creature->IsShadowHidden() || Creature->IsHidden())
		{
			continue;
		}
		const float DistSq = FVector::DistSquared(Creature->GetActorLocation(), OwnerLocation);
		const IGrimTargetable* Targetable = UGrimTargetingStatics::FindTargetable(Creature);
		const bool bHostile = Targetable && Targetable->GetTargetKind() == EGrimTargetKind::Enemy && Targetable->CanBeTargetedBy(OwnerPawn);
		if (bHostile && DistSq < DangerDistSq && !RecentlyCalled(Creature))
		{
			Danger = Creature;
			DangerDistSq = DistSq;
		}
		const FName SpeciesId = Creature->GetInstance().SpeciesId;
		if (OwnerComp && !SpeciesId.IsNone() && DistSq < NewSpeciesDistSq && !OwnerComp->GetRecord().SeenSpecies.Contains(SpeciesId))
		{
			NewSpecies = Creature;
			NewSpeciesDistSq = DistSq;
		}
	}
	if (Danger)
	{
		CalledActors.Add(Danger, Now);
		if (OwnerComp)
		{
			OwnerComp->GetRecordMutable().SeenSpecies.AddUnique(Danger->GetInstance().SpeciesId);
		}
		Callout(TEXT("DangerCreature"), TEXT("Danger"), Danger->GetActorLocation(), EGrimGemewEmote::Alert);
		return;
	}

	// ② 위험 — 날씨(뇌우 · 눈 · 모래폭풍이 섞이기 시작하면 「온다」)
	if (const UGrimWeatherSubsystem* Weather = GetWorld()->GetSubsystem<UGrimWeatherSubsystem>())
	{
		const float Weight = FMath::Max3(Weather->GetWeatherWeightAt(OwnerLocation, EGrimWeatherType::Thunderstorm),
			Weather->GetWeatherWeightAt(OwnerLocation, EGrimWeatherType::Snow), Weather->GetWeatherWeightAt(OwnerLocation, EGrimWeatherType::Sandstorm));
		const bool bDanger = Weight >= Tuning.WeatherWeight;
		if (bDanger && !bWeatherDanger)
		{
			bWeatherDanger = true;
			Callout(TEXT("DangerWeather"), TEXT("Danger"), OwnerLocation + OwnerPawn->GetActorForwardVector() * 1500.f + FVector(0.f, 0.f, 900.f), EGrimGemewEmote::Alert);
			return;
		}
		bWeatherDanger = bDanger;
	}

	// 발견 알리기는 싸움 중 · 따라오지 않을 때 안 한다
	if (bCombat || State != EGrimGemewState::Follow || Fly != EGrimGemewFly::None)
	{
		return;
	}

	// ③ 처음 보는 생물(연초록)
	if (NewSpecies && OwnerComp)
	{
		OwnerComp->GetRecordMutable().SeenSpecies.AddUnique(NewSpecies->GetInstance().SpeciesId);
		CalledActors.Add(NewSpecies, Now);
		Callout(TEXT("FoundCreature"), TEXT("Discovery"), NewSpecies->GetActorLocation(), EGrimGemewEmote::Alert);
		return;
	}

	const FString OwnerKey = GetOwnerKey();
	// ④ 숨은 것 — 주인이 아직 찾지 않은 작은 흥미지점(도감 줄이 있는 반응 소품)
	{
		AGrimReactiveProp* Best = nullptr;
		float BestDistSq = FMath::Square(Tuning.DiscoveryRadius);
		const UGrimJournalComponent* Journal = UGrimJournalComponent::Find(OwnerPlayerState);
		for (TActorIterator<AGrimReactiveProp> It(GetWorld()); It; ++It)
		{
			const FName JournalId = It->GetJournalId();
			if (JournalId.IsNone() || It->HasCollected(OwnerKey) || (Journal && Journal->HasEntry(JournalId)) || RecentlyCalled(*It))
			{
				continue;
			}
			const float DistSq = FVector::DistSquared(It->GetActorLocation(), OwnerLocation);
			if (DistSq < BestDistSq)
			{
				Best = *It;
				BestDistSq = DistSq;
			}
		}
		if (Best && GrimCompanionMath::IsBranchReady(BranchLastTime.Contains(TEXT("FoundHidden")) ? BranchLastTime[TEXT("FoundHidden")] : -1.0, 120.f, Now))
		{
			CalledActors.Add(Best, Now);
			Callout(TEXT("FoundHidden"), TEXT("Discovery"), Best->GetActorLocation(), EGrimGemewEmote::Alert);
			return;
		}
	}

	// ⑤ 채집물 — 가까운 채집점(주인이 아직 안 거둔 것)
	{
		FVector BestLocation = FVector::ZeroVector;
		FString BestKey;
		float BestDistSq = FMath::Square(Tuning.DiscoveryRadius);
		for (TActorIterator<AGrimHarvestCell> It(GetWorld()); It; ++It)
		{
			const TArray<FGrimHarvestPoint>& Points = It->GetPoints();
			for (int32 i = 0; i < Points.Num(); ++i)
			{
				const FVector Location = Points[i].Transform.GetLocation();
				const float DistSq = FVector::DistSquared(Location, OwnerLocation);
				if (DistSq >= BestDistSq || It->IsHarvestedFor(i, OwnerKey))
				{
					continue;
				}
				const FString Key = FString::Printf(TEXT("%s#%d"), *It->GetName(), i);
				const double* Last = CalledPoints.Find(Key);
				if (Last && Now - *Last < Tuning.SameTargetSeconds)
				{
					continue;
				}
				BestLocation = Location;
				BestKey = Key;
				BestDistSq = DistSq;
			}
		}
		const double* LastHarvest = BranchLastTime.Find(TEXT("FoundHarvest"));
		if (!BestKey.IsEmpty() && GrimCompanionMath::IsBranchReady(LastHarvest ? *LastHarvest : -1.0, 90.f, Now))
		{
			CalledPoints.Add(BestKey, Now);
			Callout(TEXT("FoundHarvest"), TEXT("Discovery"), BestLocation, EGrimGemewEmote::Alert);
		}
	}
}

// ───────────────────────── 기분 주기(5 초 — 충성도와 같은 방식) ─────────────────────────

void AGrimGemew::TickMoodServer()
{
	APawn* OwnerPawn = OwnerPlayerState ? OwnerPlayerState->GetPawn() : nullptr;
	if (!HasAuthority())
	{
		return;
	}
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	const double Now = GetWorld()->GetTimeSeconds();
	GrimCompanionMath::TickMood(MoodState, Settings->Mood.TickSeconds, Settings->Mood);

	// 주기 사건: 모닥불 곁 · 오래 싸움 · 비 맞음(지붕 밖)
	if (State == EGrimGemewState::Campfire || State == EGrimGemewState::FirstNight)
	{
		ServerMoodEvent(TEXT("Campfire"));
	}
	if (bWasOwnerInCombat && Now - CombatSince > 30.0)
	{
		ServerMoodEvent(TEXT("LongCombat"));
	}
	if (const UGrimWeatherSubsystem* Weather = GetWorld()->GetSubsystem<UGrimWeatherSubsystem>())
	{
		if (State != EGrimGemewState::SleepBelly && Weather->GetRainAmountAt(GetActorLocation()) > 0.3f && !Weather->IsActorSheltered(this))
		{
			const bool bWasWet = WetUntil > Now;
			WetUntil = Now + 20.0;
			if (!bWasWet)
			{
				ServerMoodEvent(TEXT("Wet"));
				ServerEmote(EGrimGemewEmote::Shake);
				ServerSpeak(TEXT("Wet"));
			}
		}
	}
	// 함께 지낸 날(유대)
	if (UGrimCompanionComponent* OwnerComp = Companion.Get())
	{
		FGrimGemewRecord& Record = OwnerComp->GetRecordMutable();
		const int32 Day = GetGameDay();
		if (Record.LastCountedDay != Day && State != EGrimGemewState::FirstNight)
		{
			if (Record.LastCountedDay >= 0)
			{
				++Record.DaysTogether;
				ServerMoodEvent(TEXT("DayTogether"));
			}
			Record.LastCountedDay = Day;
		}
		Record.Mood = MoodState.Mood;
		Record.Bond = MoodState.Bond;
	}
	const bool bIdle = State == EGrimGemewState::Wait || State == EGrimGemewState::Campfire || State == EGrimGemewState::FirstNight
		|| State == EGrimGemewState::SleepBelly || (State == EGrimGemewState::Follow && LastMove == EGrimGemewMove::Stay);
	const bool bSleepyTime = bIdle && GrimCompanionMath::IsSleepyHour(GetGameHour(), Settings->Mood.SleepyFromHour, Settings->Mood.SleepyToHour);
	SetMoodTag(GetWorld()->GetTimeSeconds() < ForcedMoodUntil ? ForcedMood : GrimCompanionMath::ResolveMood(MoodState, bSleepyTime, Settings->Mood));
	(void)OwnerPawn;
}
