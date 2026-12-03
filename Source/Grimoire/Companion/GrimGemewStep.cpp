#include "Companion/GrimGemew.h"
#include "Companion/GrimCompanionMath.h"
#include "Companion/GrimCompanionSettings.h"
#include "Companion/GrimGemewAnimInstance.h"
#include "Companion/GrimGemewBody.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"

// 걷기 출발 · 멈춤 · 제자리 돌기(서버) — 동작의 루트 곡선(DA_Gemew_Body RootMotion)대로 액터를 밀고 돌려 디딘 발이 땅에서 안 미끄러지게.
// 표는 art/mascot/gemew_root_motion.py 하나(블렌더 굽기 · rig_check 와 같은 숫자) — docs/art/rigging-guide 「젬냥 고양이 걸음」

namespace GrimGemewStepLocal
{
	bool IsTurn(EGrimGemewStep Step)
	{
		return Step >= EGrimGemewStep::TurnL && Step <= EGrimGemewStep::TurnR30;
	}

	bool IsStop(EGrimGemewStep Step)
	{
		return Step == EGrimGemewStep::Stop || Step == EGrimGemewStep::StopR;
	}
}

void AGrimGemew::SetStep(EGrimGemewStep NewStep, float YawScale)
{
	if (Step != NewStep)
	{
		Step = NewStep;
		ForceNetUpdate();
	}
	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		Move->bOrientRotationToMovement = NewStep != EGrimGemewStep::Start; // 출발은 TickStep 이 천천히 돌린다
	}
	StepTime = 0.f;
	StepYawScale = YawScale;
	StepStartYaw = GetActorRotation().Yaw;
}

bool AGrimGemew::TryTurn(float WantYaw)
{
	const UGrimGemewBody* Body = UGrimCompanionSettings::LoadBody();
	const UCharacterMovementComponent* Move = GetCharacterMovement();
	const float Delta = FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw, WantYaw);
	if (!Body || !Move || Fly != EGrimGemewFly::None || !Move->IsMovingOnGround() || FMath::Abs(Delta) < Body->TurnInPlaceMinYaw)
	{
		return false;
	}
	// 30° · 60° · 90° 판 중 돌 각에 가까운 쪽 — 판과 다른 만큼 디딘 발이 쓸린다
	const bool bSmall = FMath::Abs(Delta) < 45.f;
	EGrimGemewStep Turn = Delta > 0.f ? (bSmall ? EGrimGemewStep::TurnR30 : EGrimGemewStep::TurnR60) : (bSmall ? EGrimGemewStep::TurnL30 : EGrimGemewStep::TurnL60);
	if (FMath::Abs(Delta) > 75.f || !Body->FindRootMotion(Turn))
	{
		Turn = Delta > 0.f ? EGrimGemewStep::TurnR : EGrimGemewStep::TurnL;
	}
	const FGrimGemewRootMotion* Motion = Body->FindRootMotion(Turn);
	const float Full = Motion && Motion->Yaw.Num() > 0 ? FMath::Abs(Motion->Yaw.Last()) : 0.f;
	if (Full <= 0.f)
	{
		return false;
	}
	const float MaxScale = Full < 45.f ? 1.5f : Full < 75.f ? 1.25f : 1.1f;
	SetStep(Turn, FMath::Min(MaxScale, FMath::Abs(Delta) / Full)); // 한 번에 다 못 돌면(90° 넘음) 끝나고 다시
	return true;
}

bool AGrimGemew::TickStep(float DeltaSeconds)
{
	using namespace GrimGemewStepLocal;
	UCharacterMovementComponent* Move = GetCharacterMovement();
	const UGrimGemewBody* Body = UGrimCompanionSettings::LoadBody();
	if (!Move || !Body || DeltaSeconds <= 0.f)
	{
		return false;
	}
	const FGrimGemewFollowTuning& Follow = UGrimCompanionSettings::Get()->Follow;
	const float Rate = Body->GetWalkRate(Follow.WalkSpeed);
	const bool bGround = Fly == EGrimGemewFly::None && Move->IsMovingOnGround();
	const bool bWant = !DesiredInput.IsNearlyZero();
	const bool bWalkState = State == EGrimGemewState::Follow || State == EGrimGemewState::GiftGo;
	const bool bWalk = bWant && bWalkState && LastMove == EGrimGemewMove::Walk && CarriedItem.IsNone();

	const double Now = GetWorld()->GetTimeSeconds();
	const bool bSitting = Now - StillSince > Body->SitAfterSeconds || Now < PurrUntil;
	if (Step != EGrimGemewStep::None || !bGround || GetGroundSpeed() > 15.f)
	{
		StillSince = Now;
	}

	if (Step != EGrimGemewStep::None)
	{
		const FGrimGemewRootMotion* Motion = Body->FindRootMotion(Step);
		// 걷기보다 빨리 가야 하거나(트롯 · 갤럽 · 날기) 땅을 떠나면 끝까지 기다리지 않는다
		const bool bAbort = !Motion || !bGround || (bWant && !bWalk)
			|| (IsStop(Step) && (bWalk || !bWalkState)) || (Step == EGrimGemewStep::Start && !bWalk);
		if (!bAbort)
		{
			const float Before = StepTime;
			StepTime += DeltaSeconds * (IsTurn(Step) || Step == EGrimGemewStep::Rise ? 1.f : Rate);
			if (Step == EGrimGemewStep::Rise)
			{
				Move->MaxWalkSpeed = 1.f; // 제자리에서 일어선다
			}
			else if (IsTurn(Step))
			{
				const float Turned = GrimCompanionMath::SampleFrames(Motion->Yaw, Motion->Seconds, StepTime);
				RotateAboutBody(StepStartYaw + Turned * StepYawScale);
			}
			else
			{
				const float Travel = GrimCompanionMath::SampleFrames(Motion->Dist, Motion->Seconds, StepTime)
					- GrimCompanionMath::SampleFrames(Motion->Dist, Motion->Seconds, Before);
				Move->MaxWalkSpeed = FMath::Max(1.f, Travel / DeltaSeconds);
				if (Step == EGrimGemewStep::Start)
				{
					StepDirection = DesiredInput.GetSafeNormal2D();
					// 남은 방향 차는 발을 떼는 동안 나눠 돈다(한 번에 돌면 디딘 발이 쓸린다)
					const float Left = FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw, StepDirection.Rotation().Yaw);
					const float Share = FMath::Clamp((StepTime - Before) / FMath::Max(0.01f, Motion->Seconds - Before), 0.f, 1.f);
					RotateAboutBody(GetActorRotation().Yaw + Left * Share);
				}
				AddMovementInput(StepDirection, 1.f, true);
			}
			if (StepTime >= Motion->Seconds)
			{
				if (IsStop(Step))
				{
					// 걷기 속도를 되돌리는 이 프레임에 입력이 남으면 한 프레임 걷기로 튀어 발이 4 cm 쓸린다(30 fps 1 배속에서만 보임)
					ConsumeMovementInputVector();
					Move->StopMovementImmediately();
				}
				bStepWalking = Step == EGrimGemewStep::Start;
				WalkPhase = Body->WalkStartEndPhase;
				Move->MaxWalkSpeed = Follow.WalkSpeed;
				SetStep(EGrimGemewStep::None);
			}
			return true;
		}
		SetStep(EGrimGemewStep::None);
		bStepWalking = false;
		Move->MaxWalkSpeed = GrimCompanionMath::GroundGaitSpeed(LastMove, !CarriedItem.IsNone(), Follow);
	}

	if (!bGround || !bWalkState)
	{
		bStepWalking = false;
		return false;
	}
	// 걷기 위상: 그리는 기기는 애님이 튼 실제 위상, 아니면(전용 서버 · 방장 화면 밖) 시간으로 셈.
	// 화면 밖이면 애님이 멈춰 위상이 그대로라, 그것을 보면 멈출 때가 안 와 끝없이 걷는다(QA-GEM-013)
	const UGrimGemewAnimInstance* Anim = GetMesh() && GetMesh()->WasRecentlyRendered(0.2f) ? Cast<UGrimGemewAnimInstance>(GetMesh()->GetAnimInstance()) : nullptr;
	const float Played = Anim ? Anim->GetWalkPhase() : -1.f;
	const float Last = WalkPhase;
	WalkPhase = Played >= 0.f ? Played : FMath::Fractional(WalkPhase + DeltaSeconds * Rate / FMath::Max(0.1f, Body->WalkCycleSeconds));
	// 화면에 다시 들어오면 멈춰 있던 애님 위상으로 건너뛴다 — 그 건너뜀을 「멈출 위상을 지남」으로 읽으면 발이 안 맞는 자세에서 멈춘다
	const float Before = GrimCompanionMath::PhaseBefore(Last, WalkPhase, (Played >= 0.f) != bWalkPhasePlayed);
	bWalkPhasePlayed = Played >= 0.f;
	if (bWalk)
	{
		if (!bStepWalking && GetGroundSpeed() < 8.f)
		{
			if (bSitting && Body->FindRootMotion(EGrimGemewStep::Rise))
			{
				SetStep(EGrimGemewStep::Rise);
				return true;
			}
			if (!TryTurn(DesiredInput.Rotation().Yaw) && Body->FindRootMotion(EGrimGemewStep::Start))
			{
				SetStep(EGrimGemewStep::Start);
			}
			return Step != EGrimGemewStep::None;
		}
		bStepWalking = true;
		StepDirection = DesiredInput.GetSafeNormal2D();
		return false;
	}
	if (bStepWalking && !bWant)
	{
		// 멈춤은 걷기 두 위상에서만 나온다 — 다음에 오는 쪽까지 걷던 대로(길어야 반 걸음)
		const bool bLeft = GrimCompanionMath::CrossedPhase(Before, WalkPhase, 0.f);
		if (bLeft || GrimCompanionMath::CrossedPhase(Before, WalkPhase, Body->WalkStopRPhase))
		{
			bStepWalking = false;
			const EGrimGemewStep Stop = bLeft ? EGrimGemewStep::Stop : EGrimGemewStep::StopR;
			if (Body->FindRootMotion(Stop))
			{
				SetStep(Stop);
			}
		}
		AddMovementInput(StepDirection, 1.f, true);
		return true;
	}
	bStepWalking = false;
	return false;
}

void AGrimGemew::RotateAboutBody(float Yaw)
{
	const UGrimGemewBody* Body = UGrimCompanionSettings::LoadBody();
	const FVector Arm(Body ? Body->TurnPivotX : 0.f, 0.f, 0.f);
	const FRotator New(0.f, Yaw, 0.f);
	const FVector Offset = FRotator(0.f, GetActorRotation().Yaw, 0.f).RotateVector(Arm) - New.RotateVector(Arm);
	SetActorRotation(New);
	AddActorWorldOffset(Offset, true);
}

float AGrimGemew::GetCurlYaw(const AActor* Fire) const
{
	const UGrimGemewBody* Body = UGrimCompanionSettings::LoadBody();
	return (Fire->GetActorLocation() - GetActorLocation()).Rotation().Yaw + (Body ? Body->SleepCurlFaceYaw : 0.f);
}

void AGrimGemew::TickFace(float DeltaSeconds)
{
	// 서서 바라보기(쓰다듬기 · 선물 내려놓기 · 모닥불) — 이동 방향 돌기를 끄지 않고 멈췄을 때만 돌린다
	if (const APawn* Pawn = FacePawn.Get())
	{
		const FVector Face = Pawn->GetActorLocation() - GetActorLocation();
		if (Face.SizeSquared2D() > 1.f && !TryTurn(Face.Rotation().Yaw))
		{
			SetActorRotation(FMath::RInterpConstantTo(GetActorRotation(), FRotator(0.f, Face.Rotation().Yaw, 0.f), DeltaSeconds, 300.f));
		}
	}
	else if (const AActor* Fire = CampfireActor.Get(); Fire && (State == EGrimGemewState::Campfire || State == EGrimGemewState::FirstNight))
	{
		// 큰 돌기는 눕기 전에 끝났다 — 남은 몫은 눕는 동안(RestBlendSeconds) 천천히 맞춘다
		const UGrimGemewBody* Body = UGrimCompanionSettings::LoadBody();
		const float Speed = Body ? Body->TurnInPlaceMinYaw / FMath::Max(0.05f, Body->RestBlendSeconds) : 30.f;
		SetActorRotation(FMath::RInterpConstantTo(GetActorRotation(), FRotator(0.f, GetCurlYaw(Fire), 0.f), DeltaSeconds, Speed));
	}
}
