#include "Companion/GrimGemewAnimInstance.h"
#include "Companion/GrimGemew.h"
#include "Companion/GrimCompanionSettings.h"
#include "Companion/GrimCompanionMath.h"
#include "Companion/GrimGemewBody.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/AnimNodeBase.h"
#include "BonePose.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"

namespace GrimGemewAnimLocal
{
	TAutoConsoleVariable<int32> CVarTail(TEXT("Grim.Gemew.Tail"), 1, TEXT("젬냥 런타임 꼬리 · 날며 기울기(이 기기): 1 켬 · 0 끔(견줌용)"));
	TAutoConsoleVariable<int32> CVarClip(TEXT("Grim.Gemew.Clip"), -1, TEXT("젬냥 몸 동작을 붙잡음(이 기기 · 촬영용) — EGrimGemewClip 차례(잠 웅크림 4 · 식빵 5), -1 = 평소대로"), ECVF_Cheat);

	const TCHAR* const ClipNames[] = {
		TEXT("Idle"), TEXT("Walk"), TEXT("Run"), TEXT("Sit"), TEXT("SleepCurl"), TEXT("SleepBelly"), TEXT("FetchPick"), TEXT("FetchCarry"),
		TEXT("FetchDrop"), TEXT("Alert"), TEXT("Talk"), TEXT("MouthOpen"), TEXT("MouthO"), TEXT("MouthSmile"), TEXT("Sulk"), TEXT("WingFlap"),
		TEXT("Blink"), TEXT("Greet"), TEXT("Startle"), TEXT("Hover"), TEXT("FlyForward"), TEXT("Glide"), TEXT("TakeOff"), TEXT("Land"),
		TEXT("Trot"), TEXT("WalkStart"), TEXT("WalkStop"), TEXT("WalkStopR"), TEXT("TurnL"), TEXT("TurnR"),
		TEXT("TurnL60"), TEXT("TurnR60"), TEXT("TurnL30"), TEXT("TurnR30"), TEXT("SitUp"), TEXT("SitDown")
	};
	static_assert(UE_ARRAY_COUNT(ClipNames) == static_cast<int32>(EGrimGemewClip::Count), "동작 이름 수");

	constexpr uint8 MaskBit(EGrimGemewMask Mask) { return static_cast<uint8>(1u << static_cast<uint8>(Mask)); }

	// 고정 표정 시각(초) — 한 번 동작의 「그 동작다운 순간」(확인 맵 FREEZE 와 같은 결)
	constexpr float AlertEarsTime = 0.9f;
	constexpr float AlertWaryTime = 1.2f;
	constexpr float AlertWingTime = 1.4f;
	constexpr float StartleFaceTime = 0.5f;
	constexpr float SulkFaceTime = 1.9f;

	float Approach(float Current, float Target, float RatePerSecond, float DeltaSeconds)
	{
		const float Step = RatePerSecond * DeltaSeconds;
		return Current < Target ? FMath::Min(Target, Current + Step) : FMath::Max(Target, Current - Step);
	}

	bool IsGaitClip(EGrimGemewClip Clip)
	{
		return Clip == EGrimGemewClip::Walk || Clip == EGrimGemewClip::Trot || Clip == EGrimGemewClip::Run || Clip == EGrimGemewClip::FetchCarry;
	}

	bool IsSleepClip(EGrimGemewClip Clip)
	{
		return Clip == EGrimGemewClip::SleepCurl || Clip == EGrimGemewClip::SleepBelly;
	}

	bool IsRestClip(EGrimGemewClip Clip)
	{
		return IsSleepClip(Clip) || Clip == EGrimGemewClip::Sit;
	}

	bool IsStepClip(EGrimGemewClip Clip)
	{
		return Clip >= EGrimGemewClip::WalkStart && Clip <= EGrimGemewClip::SitDown;
	}

	EGrimGemewClip EmoteToClip(EGrimGemewEmote Emote)
	{
		switch (Emote)
		{
		case EGrimGemewEmote::Greet: return EGrimGemewClip::Greet;
		case EGrimGemewEmote::Startle: return EGrimGemewClip::Startle;
		case EGrimGemewEmote::Alert: return EGrimGemewClip::Alert;
		case EGrimGemewEmote::Sulk: return EGrimGemewClip::Sulk;
		case EGrimGemewEmote::Shake: return EGrimGemewClip::WingFlap;
		case EGrimGemewEmote::Purr: return EGrimGemewClip::Sit;
		default: return EGrimGemewClip::Count;
		}
	}
}

const TCHAR* UGrimGemewAnimInstance::ClipName(EGrimGemewClip Clip)
{
	const int32 Index = static_cast<int32>(Clip);
	return Index >= 0 && Index < UE_ARRAY_COUNT(GrimGemewAnimLocal::ClipNames) ? GrimGemewAnimLocal::ClipNames[Index] : TEXT("-");
}

TArray<FSoftObjectPath> UGrimGemewAnimInstance::GetClipPaths(const UGrimGemewBody* InBody)
{
	// 동작 자리 차례대로(빠진 자리는 빈 경로) — 경로 · 이름은 몸 DataAsset 이 안다
	TArray<FSoftObjectPath> Paths;
	for (const TCHAR* Name : GrimGemewAnimLocal::ClipNames)
	{
		const TSoftObjectPtr<UAnimSequence>* Found = InBody ? InBody->Anims.Find(FName(Name)) : nullptr;
		Paths.Add(Found ? Found->ToSoftObjectPath() : FSoftObjectPath());
	}
	return Paths;
}

int32 UGrimGemewAnimInstance::GetClipCount()
{
	return static_cast<int32>(EGrimGemewClip::Count);
}

void UGrimGemewAnimInstance::LoadClips()
{
	if (bClipsLoaded)
	{
		return;
	}
	bClipsLoaded = true;
	LoadedClips.Reset();
	BodyAsset = UGrimCompanionSettings::LoadBody();
	int32 Missing = 0;
	for (const FSoftObjectPath& Path : GetClipPaths(BodyAsset))
	{
		UAnimSequence* Clip = Path.IsValid() ? Cast<UAnimSequence>(Path.TryLoad()) : nullptr;
		Missing += Clip ? 0 : 1;
		LoadedClips.Add(Clip);
	}
	UE_CLOG(Missing > 0, LogGrimCompanion, Warning, TEXT("젬냥 애님 %d 개를 못 실음(%s)"), Missing, *GetNameSafe(BodyAsset));
}

FAnimInstanceProxy* UGrimGemewAnimInstance::CreateAnimInstanceProxy()
{
	return new FGrimGemewAnimProxy(this);
}

void UGrimGemewAnimInstance::DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy)
{
	delete InProxy;
}

void UGrimGemewAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();
	LoadClips();
}

void UGrimGemewAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);
	const AGrimGemew* Gemew = Cast<AGrimGemew>(TryGetPawnOwner());
	const USkeletalMeshComponent* Mesh = GetSkelMeshComponent();
	const UWorld* World = GetWorld();
	if (!Gemew || !Mesh || !World)
	{
		return;
	}
	using namespace GrimGemewAnimLocal;
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	const double Now = World->GetTimeSeconds();

	// 한 번 몸짓 — 번호가 바뀌면 이 기기에서 처음부터
	if (Gemew->GetEmoteSerial() != LastEmoteSerial)
	{
		LastEmoteSerial = Gemew->GetEmoteSerial();
		EmoteClip = EmoteToClip(Gemew->GetEmote());
		EmoteStart = Now;
		const int32 Index = static_cast<int32>(EmoteClip);
		const UAnimSequence* Clip = LoadedClips.IsValidIndex(Index) ? LoadedClips[Index].Get() : nullptr;
		EmoteLength = Gemew->GetEmote() == EGrimGemewEmote::Purr ? UGrimCompanionSettings::Get()->PetSeconds : (Clip ? Clip->GetPlayLength() : 1.f);
		if (Gemew->GetEmote() == EGrimGemewEmote::Shake || Gemew->GetEmote() == EGrimGemewEmote::Greet)
		{
			++WingFlapSerial;
		}
		++BodySerial;
	}
	const bool bEmote = EmoteClip != EGrimGemewClip::Count && Now - EmoteStart < EmoteLength;
	const EGrimGemewEmote Emote = bEmote ? Gemew->GetEmote() : EGrimGemewEmote::None;

	// ── 몸 ──
	FGrimGemewAnimInput Next;
	Next.BodySerial = BodySerial;
	const float Speed = Gemew->GetGroundSpeed();
	const bool bMoving = Speed > 15.f;
	if (bMoving != bWasMoving || IdleSince <= 0.0 || Gemew->GetFly() != EGrimGemewFly::None)
	{
		bWasMoving = bMoving;
		IdleSince = Now;
	}
	switch (Gemew->GetFly())
	{
	case EGrimGemewFly::TakeOff: Next.Body = EGrimGemewClip::TakeOff; Next.bBodyLoop = false; break;
	case EGrimGemewFly::Forward:
		// 날갯짓 박자를 속도에 맞춘다(빠르게 미끄러지며 느린 날갯짓이 되지 않게 — 날아 따라가기는 950 까지)
		Next.Body = EGrimGemewClip::FlyForward;
		Next.BodyRate = BodyAsset && BodyAsset->FlyAnimSpeed > 0.f
			? FMath::Clamp(Gemew->GetVelocity().Size() / BodyAsset->FlyAnimSpeed, BodyAsset->MinFlyRate, BodyAsset->MaxFlyRate) : 1.f;
		break;
	case EGrimGemewFly::Hover: Next.Body = EGrimGemewClip::Hover; break;
	case EGrimGemewFly::Glide: Next.Body = EGrimGemewClip::Glide; break;
	case EGrimGemewFly::Land:
		LandStart = LastBody == EGrimGemewClip::Land ? LandStart : Now;
		Next.Body = EGrimGemewClip::Land;
		Next.bBodyLoop = false;
		break;
	default:
		if (Gemew->GetStep() != EGrimGemewStep::None)
		{
			// 출발 · 멈춤 · 제자리 돌기 — 서버가 같은 곡선으로 액터를 민다
			const int32 StepIndex = static_cast<int32>(Gemew->GetStep()) - static_cast<int32>(EGrimGemewStep::Start);
			Next.Body = static_cast<EGrimGemewClip>(static_cast<int32>(EGrimGemewClip::WalkStart) + StepIndex);
			Next.bBodyLoop = false;
			Next.BodyRate = Next.Body >= EGrimGemewClip::TurnL || !BodyAsset ? 1.f : BodyAsset->GetWalkRate(Settings->Follow.WalkSpeed);
			IdleSince = Now;
			break;
		}
		switch (Gemew->GetState())
		{
		case EGrimGemewState::FirstNight:
		case EGrimGemewState::Wait:
		case EGrimGemewState::Campfire:
			Next.Body = EGrimGemewClip::SleepCurl;
			break;
		case EGrimGemewState::SleepBelly:
			Next.Body = EGrimGemewClip::SleepBelly;
			break;
		case EGrimGemewState::WakeUp:
			Next.Body = EGrimGemewClip::Land;
			Next.bBodyLoop = false;
			break;
		case EGrimGemewState::GiftPick:
			Next.Body = EGrimGemewClip::FetchPick;
			Next.bBodyLoop = false;
			break;
		case EGrimGemewState::GiftDrop:
			Next.Body = EGrimGemewClip::FetchDrop;
			Next.bBodyLoop = false;
			break;
		case EGrimGemewState::Dodge:
			Next.Body = EGrimGemewClip::Startle;
			Next.bBodyLoop = false;
			break;
		default:
			if (bEmote && Emote != EGrimGemewEmote::Shake && Emote != EGrimGemewEmote::Purr && !bMoving)
			{
				Next.Body = EmoteClip;
				Next.bBodyLoop = false;
			}
			else if (bMoving)
			{
				// 속도 사다리(Q360): 애님 땅 속도 = 이동 속도 → 재생 배율 1 근처(발 안 밀림). 배율은 사다리 허용 범위로만 자른다
				const UGrimGemewBody& B = BodyAsset ? *BodyAsset : *GetDefault<UGrimGemewBody>();
				const bool bCarry = !Gemew->GetCarriedItem().IsNone();
				const int32 TrotIndex = static_cast<int32>(EGrimGemewClip::Trot);
				const bool bHasTrot = LoadedClips.IsValidIndex(TrotIndex) && LoadedClips[TrotIndex] != nullptr;
				GaitAnim = GrimCompanionMath::PickGaitAnim(Speed, GaitAnim, B.TrotAnimMinSpeed, B.RunAnimMinSpeed, B.GaitHysteresis, bHasTrot);
				if (bCarry)
				{
					Next.Body = EGrimGemewClip::FetchCarry;
					Next.BodyRate = FMath::Clamp(Speed / B.CarryAnimSpeed, B.MinGaitRate, B.MaxGaitRate);
				}
				else
				{
					const float AnimSpeed = GaitAnim == 2 ? B.RunAnimSpeed : (GaitAnim == 1 ? B.TrotAnimSpeed : B.WalkAnimSpeed);
					Next.Body = GaitAnim == 2 ? EGrimGemewClip::Run : (GaitAnim == 1 ? EGrimGemewClip::Trot : EGrimGemewClip::Walk);
					Next.BodyRate = FMath::Clamp(Speed / AnimSpeed, B.MinGaitRate, B.MaxGaitRate);
				}
			}
			else if (Emote == EGrimGemewEmote::Purr || Now - IdleSince > (BodyAsset ? BodyAsset->SitAfterSeconds : 10.f))
			{
				// 쓰다듬기 · 오래 서 있으면 앉는다
				Next.Body = EGrimGemewClip::Sit;
			}
			else
			{
				const int32 LandIndex = static_cast<int32>(EGrimGemewClip::Land);
				const UAnimSequence* Land = LoadedClips.IsValidIndex(LandIndex) ? LoadedClips[LandIndex].Get() : nullptr;
				const bool bLanding = LastBody == EGrimGemewClip::Land && Land && Now - LandStart < Land->GetPlayLength() - 0.05;
				Next.Body = bLanding ? EGrimGemewClip::Land : EGrimGemewClip::Idle;
				Next.bBodyLoop = !bLanding;
			}
			break;
		}
		break;
	}
	// 앉기 ↔ 서기: 뒷발을 한 발씩 옮기는 동작을 끼운다(자세를 섞기만 하면 발이 9 cm 쓸렸다). 서버가 일어서기(Rise)를 걸면 그대로 탄다
	{
		const auto LengthOf = [this](EGrimGemewClip Clip)
		{
			const int32 Index = static_cast<int32>(Clip);
			const UAnimSequence* Sequence = LoadedClips.IsValidIndex(Index) ? LoadedClips[Index].Get() : nullptr;
			return Sequence ? Sequence->GetPlayLength() : 0.f;
		};
		const bool bStand = Next.Body == EGrimGemewClip::Idle || Next.Body == EGrimGemewClip::SitUp;
		const bool bUp = bStand && (LastBody == EGrimGemewClip::Sit || (LastBody == EGrimGemewClip::SitUp && Now - SitMoveStart < LengthOf(EGrimGemewClip::SitUp) - 0.03f));
		const bool bDown = Next.Body == EGrimGemewClip::Sit
			&& (LastBody == EGrimGemewClip::Idle || (LastBody == EGrimGemewClip::SitDown && Now - SitMoveStart < LengthOf(EGrimGemewClip::SitDown) - 0.03f));
		const EGrimGemewClip MoveClip = bUp ? EGrimGemewClip::SitUp : EGrimGemewClip::SitDown;
		if ((bUp || bDown) && LengthOf(MoveClip) > 0.f)
		{
			SitMoveStart = LastBody == MoveClip ? SitMoveStart : Now;
			Next.Body = MoveClip;
			Next.bBodyLoop = false;
			Next.BodyRate = 1.f;
		}
		else if (Next.Body == EGrimGemewClip::SitUp)
		{
			Next.Body = EGrimGemewClip::Idle; // 앉아 있지 않던 기기(막 들어온 사람)
			Next.bBodyLoop = true;
		}
	}
#if !UE_BUILD_SHIPPING
	if (const int32 Forced = CVarClip.GetValueOnGameThread(); Forced >= 0 && Forced < static_cast<int32>(EGrimGemewClip::Count))
	{
		Next.Body = static_cast<EGrimGemewClip>(Forced);
		Next.bBodyLoop = true;
		Next.BodyRate = 1.f;
	}
#endif
	const bool bAsleep = IsSleepClip(Next.Body);
	Next.WalkStartEndPhase = BodyAsset ? BodyAsset->WalkStartEndPhase : 0.f;
	if (Next.Body == EGrimGemewClip::SitUp || Next.Body == EGrimGemewClip::SitDown)
	{
		Next.BlendSeconds = 0.1f; // 이음 자세가 같다
	}
	else if (IsRestClip(LastBody) && IsStepClip(Next.Body))
	{
		Next.BlendSeconds = BodyAsset ? BodyAsset->RiseBlendSeconds : Next.BlendSeconds;
	}
	else if (IsRestClip(Next.Body) || IsRestClip(LastBody))
	{
		Next.BlendSeconds = BodyAsset ? BodyAsset->RestBlendSeconds : Next.BlendSeconds; // 눕고 일어나기는 천천히
	}
	else if (IsStepClip(Next.Body) || IsStepClip(LastBody))
	{
		Next.BlendSeconds = 0.1f; // 이음 자세가 같다
	}
	LastBody = Next.Body;

	// ── 런타임 꼬리: 몸이 실제로 도는 빠르기 · 몸 기준 속도 ──
	{
		const float Yaw = Gemew->GetActorRotation().Yaw;
		const FVector Local = Gemew->GetActorRotation().UnrotateVector(Gemew->GetVelocity());
		Next.Tail.TurnRate = bHasLastYaw && DeltaSeconds > UE_KINDA_SMALL_NUMBER ? FMath::FindDeltaAngleDegrees(LastYaw, Yaw) / DeltaSeconds : 0.f;
		Next.Tail.Velocity = FVector2f(static_cast<float>(Local.X), static_cast<float>(Local.Y));
		Next.Tail.bFlying = Gemew->GetFly() == EGrimGemewFly::Forward || Gemew->GetFly() == EGrimGemewFly::Hover || Gemew->GetFly() == EGrimGemewFly::Glide;
		const float* ClipWeight = BodyAsset ? BodyAsset->TailDynamics.ClipWeights.Find(FName(ClipName(Next.Body))) : nullptr;
		const bool bTail = CVarTail.GetValueOnGameThread() != 0;
		Next.Tail.bFlying &= bTail;
		Next.Tail.Weight = ClipWeight && bTail ? *ClipWeight : 0.f;
		LastYaw = Yaw;
		bHasLastYaw = true;
		const FTransform& MeshTransform = Mesh->GetComponentTransform();
		Next.ForwardCS = MeshTransform.InverseTransformVectorNoScale(Gemew->GetActorForwardVector()).GetSafeNormal();
		Next.UpCS = MeshTransform.InverseTransformVectorNoScale(FVector::UpVector).GetSafeNormal();
	}

	// ── 얼굴 덧칠(감정 — 얼굴 시트) ──
	if (!bAsleep && !(bEmote && Next.Body == EmoteClip))
	{
		switch (Emote == EGrimGemewEmote::Purr ? EGrimGemewMood::Affection : Gemew->GetMood())
		{
		case EGrimGemewMood::Joy:
			Next.Expr = EGrimGemewClip::MouthSmile; Next.ExprMask = EGrimGemewMask::Mouth; Next.ExprWeight = 0.8f;
			break;
		case EGrimGemewMood::Affection:
			Next.Expr = EGrimGemewClip::MouthSmile; Next.ExprMask = EGrimGemewMask::Mouth; Next.ExprWeight = 0.7f;
			Next.LidCloseWeight = Emote == EGrimGemewEmote::Purr ? 0.85f : 0.4f;
			break;
		case EGrimGemewMood::Curious:
			Next.Expr = EGrimGemewClip::Alert; Next.ExprTime = AlertEarsTime; Next.ExprMask = EGrimGemewMask::EarsLids; Next.ExprWeight = 0.7f;
			Next.WingSpread = 0.25f;
			break;
		case EGrimGemewMood::Surprise:
			Next.Expr = EGrimGemewClip::Startle; Next.ExprTime = StartleFaceTime; Next.ExprMask = EGrimGemewMask::EarsLids; Next.ExprWeight = 0.9f;
			Next.WingSpread = 0.7f;
			break;
		case EGrimGemewMood::Wary:
			Next.Expr = EGrimGemewClip::Alert; Next.ExprTime = AlertWaryTime; Next.ExprMask = EGrimGemewMask::EarsLids; Next.ExprWeight = 0.9f;
			Next.WingSpread = 0.5f;
			break;
		case EGrimGemewMood::Sleepy:
			Next.LidCloseWeight = 0.6f;
			break;
		case EGrimGemewMood::Sulky:
			Next.Expr = EGrimGemewClip::Sulk; Next.ExprTime = SulkFaceTime; Next.ExprMask = EGrimGemewMask::EarsLids; Next.ExprWeight = 0.8f;
			break;
		default:
			break;
		}
	}
	if (Gemew->GetFly() != EGrimGemewFly::None)
	{
		Next.WingSpread = 0.f; // 나는 동작이 날개를 쓴다
	}
	Next.bBlink = !bAsleep && Next.LidCloseWeight < 0.5f;
	Next.TalkWeight = Gemew->IsSpeaking() && !bAsleep ? 1.f : 0.f;
	Next.WingFlapSerial = WingFlapSerial;

	// ── 고개 돌리기(알리기 — 그쪽을 봄) ──
	FVector Target;
	if (!bAsleep && Gemew->GetLookTarget(Target))
	{
		const FTransform& MeshTransform = Mesh->GetComponentTransform();
		const FVector Head = Mesh->GetBoneLocation(BodyAsset ? BodyAsset->HeadBone : FName(TEXT("spine_011")));
		const FVector DirCS = MeshTransform.InverseTransformVectorNoScale(Target - Head).GetSafeNormal();
		const FVector FwdCS = Next.ForwardCS;
		const FVector UpCS = Next.UpCS;
		const FVector Flat = FVector::VectorPlaneProject(DirCS, UpCS).GetSafeNormal();
		const float Yaw = FMath::RadiansToDegrees(FMath::Atan2(FVector::DotProduct(FVector::CrossProduct(FwdCS, Flat), UpCS), FVector::DotProduct(FwdCS, Flat)));
		const float Pitch = FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(FVector::DotProduct(DirCS, UpCS), -1.f, 1.f)));
		Next.LookYaw = FMath::Clamp(Yaw, -75.f, 75.f);
		Next.LookPitch = FMath::Clamp(Pitch, -25.f, 35.f);
		Next.LookWeight = 1.f;
	}
	Input = Next;
}

// ───────────────────────── 프록시(애님 스레드) ─────────────────────────

void FGrimGemewAnimProxy::Initialize(UAnimInstance* InAnimInstance)
{
	FAnimInstanceProxy::Initialize(InAnimInstance);
	bInitialized = false;
}

void FGrimGemewAnimProxy::BuildMasks(const USkeleton* InSkeleton)
{
	using namespace GrimGemewAnimLocal;
	SkeletonMaskBits.Reset();
	NeckSkeletonIndex = INDEX_NONE;
	HeadSkeletonIndex = INDEX_NONE;
	TailSkeletonIndices.Reset();
	if (!InSkeleton)
	{
		return;
	}
	const FReferenceSkeleton& Ref = InSkeleton->GetReferenceSkeleton();
	SkeletonMaskBits.SetNumZeroed(Ref.GetNum());
	for (const FName Bone : TailTuning.Bones)
	{
		TailSkeletonIndices.Add(Ref.FindBoneIndex(Bone));
	}
	for (int32 i = 0; i < Ref.GetNum(); ++i)
	{
		const FString Name = Ref.GetBoneName(i).ToString();
		uint8 Bits = 0;
		const bool bMouth = Name == TEXT("jaw") || Name.StartsWith(TEXT("lips.")) || Name.StartsWith(TEXT("cheek."));
		const bool bLids = Name.StartsWith(TEXT("lid.")) || Name.StartsWith(TEXT("eye."));
		const bool bEars = Name.StartsWith(TEXT("ear"));
		const bool bWhisker = Name.StartsWith(TEXT("whisker")) || Name.StartsWith(TEXT("brow_whisker"));
		Bits |= bMouth ? MaskBit(EGrimGemewMask::Mouth) : 0;
		Bits |= bLids ? MaskBit(EGrimGemewMask::Lids) : 0;
		Bits |= (bLids || bEars) ? MaskBit(EGrimGemewMask::EarsLids) : 0;
		Bits |= (bMouth || bLids || bEars || bWhisker) ? MaskBit(EGrimGemewMask::Face) : 0;
		Bits |= Name.StartsWith(TEXT("wing")) ? MaskBit(EGrimGemewMask::Wings) : 0;
		SkeletonMaskBits[i] = Bits;
		if (Ref.GetBoneName(i) == NeckBone)
		{
			NeckSkeletonIndex = i;
		}
		else if (Ref.GetBoneName(i) == HeadBone)
		{
			HeadSkeletonIndex = i;
		}
	}
}

void FGrimGemewAnimProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
	const UGrimGemewAnimInstance* Instance = Cast<UGrimGemewAnimInstance>(InAnimInstance);
	if (!Instance)
	{
		return;
	}
	if (!bInitialized)
	{
		bInitialized = true;
		const TArray<TObjectPtr<UAnimSequence>>& Loaded = Instance->GetLoadedClips();
		for (int32 i = 0; i < static_cast<int32>(EGrimGemewClip::Count); ++i)
		{
			Clips[i] = Loaded.IsValidIndex(i) ? Loaded[i].Get() : nullptr;
		}
		if (const UGrimGemewBody* BodyAsset = Instance->GetBody())
		{
			NeckBone = BodyAsset->NeckBone;
			HeadBone = BodyAsset->HeadBone;
			TailTuning = BodyAsset->TailDynamics;
		}
		BuildMasks(InAnimInstance->CurrentSkeleton);
	}
	In = Instance->GetInput();
}

float FGrimGemewAnimProxy::ClipLength(EGrimGemewClip Clip) const
{
	const int32 Index = static_cast<int32>(Clip);
	return Index >= 0 && Index < static_cast<int32>(EGrimGemewClip::Count) && Clips[Index] ? Clips[Index]->GetPlayLength() : 1.f;
}

void FGrimGemewAnimProxy::Update(float DeltaSeconds)
{
	FAnimInstanceProxy::Update(DeltaSeconds);
	using namespace GrimGemewAnimLocal;
	// 몸: 동작이 바뀌면(또는 같은 한 번 동작을 다시) 지금 것을 앞 동작으로 돌리고 교차 섞기
	if (In.Body != Body || In.BodySerial != BodySerial)
	{
		const bool bRestart = In.Body != Body || !In.bBodyLoop;
		// 걸음끼리(걷기 · 트롯 · 갤럽 · 나르기) 바뀔 때는 같은 주기 위상에서 이어 받는다 — 발이 튀지 않게
		const bool bFromStart = Body == EGrimGemewClip::WalkStart && In.Body == EGrimGemewClip::Walk;
		const bool bGaitSwap = IsGaitClip(Body) && IsGaitClip(In.Body) && In.Body != Body;
		const float Phase = bGaitSwap ? FMath::Fractional(BodyTime / FMath::Max(0.01f, ClipLength(Body))) : 0.f;
		if (In.Body != Body)
		{
			PrevBody = Body;
			PrevTime = BodyTime;
			PrevRate = In.BodyRate;
			bPrevLoop = bBodyLoop;
			BlendAlpha = 0.f;
			BlendSeconds = FMath::Max(0.05f, In.BlendSeconds);
		}
		Body = In.Body;
		BodySerial = In.BodySerial;
		if (bRestart)
		{
			BodyTime = bGaitSwap ? Phase * ClipLength(Body) : (bFromStart ? In.WalkStartEndPhase * ClipLength(Body) : 0.f);
		}
	}
	bBodyLoop = In.bBodyLoop;
	BodyTime += DeltaSeconds * In.BodyRate;
	PrevTime += DeltaSeconds * PrevRate;
	BlendAlpha = FMath::Min(1.f, BlendAlpha + DeltaSeconds / BlendSeconds);

	TalkWeight = Approach(TalkWeight, In.TalkWeight, 8.f, DeltaSeconds);
	TalkTime = TalkWeight > 0.f ? TalkTime + DeltaSeconds : 0.f;
	ExprWeight = Approach(ExprWeight, In.ExprWeight, 3.f, DeltaSeconds);
	LidCloseWeight = Approach(LidCloseWeight, In.LidCloseWeight, 2.f, DeltaSeconds);
	WingSpread = Approach(WingSpread, In.WingSpread, 2.5f, DeltaSeconds);
	LookWeight = Approach(LookWeight, In.LookWeight, 4.f, DeltaSeconds);
	if (In.LookWeight > 0.f)
	{
		LookYaw = FMath::FInterpTo(LookYaw, In.LookYaw, DeltaSeconds, 8.f);
		LookPitch = FMath::FInterpTo(LookPitch, In.LookPitch, DeltaSeconds, 8.f);
	}

	Tail.Tick(In.Tail, TailTuning, DeltaSeconds);

	// 날갯짓 한 번
	if (In.WingFlapSerial != WingFlapSerial)
	{
		WingFlapSerial = In.WingFlapSerial;
		WingFlapTime = 0.f;
	}
	if (WingFlapTime >= 0.f)
	{
		WingFlapTime += DeltaSeconds;
		if (WingFlapTime > ClipLength(EGrimGemewClip::WingFlap))
		{
			WingFlapTime = -1.f;
		}
	}

	// 깜빡임 — 2.5 ~ 6 초마다
	if (BlinkTime >= 0.f)
	{
		BlinkTime += DeltaSeconds;
		if (BlinkTime > ClipLength(EGrimGemewClip::Blink))
		{
			BlinkTime = -1.f;
			NextBlinkIn = FMath::FRandRange(2.5f, 6.f);
		}
	}
	else if (In.bBlink)
	{
		NextBlinkIn -= DeltaSeconds;
		if (NextBlinkIn <= 0.f)
		{
			BlinkTime = 0.f;
		}
	}
}

void FGrimGemewAnimProxy::PostUpdate(UAnimInstance* InAnimInstance) const
{
	FAnimInstanceProxy::PostUpdate(InAnimInstance);
	if (UGrimGemewAnimInstance* Instance = Cast<UGrimGemewAnimInstance>(InAnimInstance))
	{
		Instance->SetWalkPhase(Body == EGrimGemewClip::Walk ? FMath::Fractional(BodyTime / FMath::Max(0.01f, ClipLength(Body))) : -1.f);
		const FVector2f Tip = Tail.GetTip();
		Instance->SetTailTip(FVector3f(Tip.X, Tip.Y, Tail.Bank));
	}
}

void FGrimGemewAnimProxy::SampleClip(EGrimGemewClip Clip, float Time, bool bLoop, FPoseContext& Into) const
{
	const int32 Index = static_cast<int32>(Clip);
	UAnimSequence* Sequence = Index >= 0 && Index < static_cast<int32>(EGrimGemewClip::Count) ? Clips[Index] : nullptr;
	if (!Sequence)
	{
		Into.ResetToRefPose();
		return;
	}
	const float Length = FMath::Max(0.001f, Sequence->GetPlayLength());
	const float T = bLoop ? FMath::Fmod(FMath::Max(0.f, Time), Length) : FMath::Clamp(Time, 0.f, Length);
	FAnimationPoseData PoseData(Into);
	Sequence->GetAnimationPose(PoseData, FAnimExtractContext(static_cast<double>(T), false, FDeltaTimeRecord(), bLoop));
}

void FGrimGemewAnimProxy::BlendMasked(FPoseContext& Base, const FPoseContext& Layer, EGrimGemewMask Mask, float Weight) const
{
	const FBoneContainer& Bones = Base.Pose.GetBoneContainer();
	const uint8 Bit = GrimGemewAnimLocal::MaskBit(Mask);
	const float Alpha = FMath::Clamp(Weight, 0.f, 1.f);
	for (const FCompactPoseBoneIndex BoneIndex : Base.Pose.ForEachBoneIndex())
	{
		const int32 SkeletonIndex = Bones.GetSkeletonIndex(BoneIndex);
		if (!SkeletonMaskBits.IsValidIndex(SkeletonIndex) || !(SkeletonMaskBits[SkeletonIndex] & Bit))
		{
			continue;
		}
		const FTransform A = Base.Pose[BoneIndex];
		Base.Pose[BoneIndex].Blend(A, Layer.Pose[BoneIndex], Alpha);
		Base.Pose[BoneIndex].NormalizeRotation();
	}
}

void FGrimGemewAnimProxy::ApplyLook(FPoseContext& Output) const
{
	const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
	if (HeadSkeletonIndex == INDEX_NONE)
	{
		return;
	}
	const FCompactPoseBoneIndex Head = Bones.GetCompactPoseIndexFromSkeletonIndex(HeadSkeletonIndex);
	if (Head == INDEX_NONE)
	{
		return;
	}
	const FCompactPoseBoneIndex HeadParent = Bones.GetParentBoneIndex(Head);
	FCompactPoseBoneIndex Neck = NeckSkeletonIndex != INDEX_NONE ? Bones.GetCompactPoseIndexFromSkeletonIndex(NeckSkeletonIndex) : FCompactPoseBoneIndex(INDEX_NONE);
	if (Neck != INDEX_NONE && HeadParent != Neck)
	{
		Neck = FCompactPoseBoneIndex(INDEX_NONE); // 위계가 다르면 머리만
	}
	if (HeadParent == INDEX_NONE)
	{
		return;
	}
	FCSPose<FCompactPose> CS;
	CS.InitPose(Output.Pose);

	const FVector Up = In.UpCS.GetSafeNormal();
	const FVector Fwd = FVector::VectorPlaneProject(In.ForwardCS, Up).GetSafeNormal();
	const FVector PitchAxis = FVector::CrossProduct(Fwd, Up).GetSafeNormal();
	if (Up.IsNearlyZero() || Fwd.IsNearlyZero() || PitchAxis.IsNearlyZero())
	{
		return;
	}
	const FQuat Total = FQuat(Up, FMath::DegreesToRadians(LookYaw * LookWeight)) * FQuat(PitchAxis, FMath::DegreesToRadians(LookPitch * LookWeight)); // 축 = 앞 × 위 — + 면 고개를 든다
	const FQuat NeckPart = Neck != INDEX_NONE ? FQuat::Slerp(FQuat::Identity, Total, 0.4f) : FQuat::Identity;
	const FQuat HeadPart = Total * NeckPart.Inverse();

	FTransform H = CS.GetComponentSpaceTransform(Head);
	if (Neck != INDEX_NONE)
	{
		const FCompactPoseBoneIndex NeckParent = Bones.GetParentBoneIndex(Neck);
		if (NeckParent == INDEX_NONE)
		{
			return;
		}
		const FTransform P = CS.GetComponentSpaceTransform(NeckParent);
		FTransform N = CS.GetComponentSpaceTransform(Neck);
		const FVector Pivot = N.GetLocation();
		N.SetRotation((NeckPart * N.GetRotation()).GetNormalized());
		H.SetLocation(Pivot + NeckPart.RotateVector(H.GetLocation() - Pivot));
		H.SetRotation((NeckPart * H.GetRotation()).GetNormalized());
		H.SetRotation((HeadPart * H.GetRotation()).GetNormalized());
		Output.Pose[Neck] = N.GetRelativeTransform(P);
		Output.Pose[Head] = H.GetRelativeTransform(N);
	}
	else
	{
		const FTransform P = CS.GetComponentSpaceTransform(HeadParent);
		H.SetRotation((HeadPart * H.GetRotation()).GetNormalized());
		Output.Pose[Head] = H.GetRelativeTransform(P);
	}
}

void FGrimGemewAnimProxy::ApplyTail(FPoseContext& Output) const
{
	const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
	const FVector Up = In.UpCS;
	const FVector Right = FVector::CrossProduct(Up, In.ForwardCS).GetSafeNormal();
	const int32 NumNodes = Tail.Nodes.Num();
	const int32 NumBones = TailSkeletonIndices.Num();
	if (Right.IsNearlyZero() || NumNodes == 0 || NumBones == 0)
	{
		return;
	}
	if (Tail.Weight > 0.001f)
	{
		// 마디의 휨을 그 마디에 든 뼈들이 나눠 돈다. 축(몸의 위 · 오른쪽)은 구운 꼬리 모양 기준이라 앞 뼈가 돌면 함께 돈다
		FCSPose<FCompactPose> CS;
		CS.InitPose(Output.Pose);
		const float FinBack = (1.f - TailTuning.FinFollow) * Tail.GetTip().X;
		for (int32 i = 0; i < NumBones; ++i)
		{
			const FCompactPoseBoneIndex Bone = TailSkeletonIndices[i] != INDEX_NONE ? Bones.GetCompactPoseIndexFromSkeletonIndex(TailSkeletonIndices[i]) : FCompactPoseBoneIndex(INDEX_NONE);
			const FCompactPoseBoneIndex Parent = Bone != INDEX_NONE ? Bones.GetParentBoneIndex(Bone) : FCompactPoseBoneIndex(INDEX_NONE);
			if (Parent == INDEX_NONE)
			{
				continue;
			}
			const int32 Node = i * NumNodes / NumBones;
			const int32 First = FMath::DivideAndRoundUp(Node * NumBones, NumNodes);
			const int32 Last = FMath::DivideAndRoundUp((Node + 1) * NumBones, NumNodes);
			const FVector2f Angle = Tail.Nodes[Node].Angle * (Tail.Weight / FMath::Max(1, Last - First));
			const float Yaw = Angle.X - (i == NumBones - 1 ? FinBack : 0.f);
			const FQuat Turn = FQuat(Up, FMath::DegreesToRadians(-Yaw)) * FQuat(Right, FMath::DegreesToRadians(Angle.Y)); // 꼬리는 뒤로 뻗어 좌우 부호가 반대
			const FQuat ParentCS = CS.GetComponentSpaceTransform(Parent).GetRotation();
			FTransform& Pose = Output.Pose[Bone];
			Pose.SetRotation((ParentCS.Inverse() * Turn * ParentCS * Pose.GetRotation()).GetNormalized());
		}
	}
	if (FMath::Abs(Tail.Bank) > 0.1f)
	{
		const FQuat Roll(In.ForwardCS, FMath::DegreesToRadians(-Tail.Bank));
		const FVector Pivot = Up * TailTuning.BankPivotZ;
		FTransform& Root = Output.Pose[FCompactPoseBoneIndex(0)];
		Root.SetLocation(Pivot + Roll.RotateVector(Root.GetLocation() - Pivot));
		Root.SetRotation((Roll * Root.GetRotation()).GetNormalized());
	}
}

bool FGrimGemewAnimProxy::Evaluate(FPoseContext& Output)
{
	using namespace GrimGemewAnimLocal;
	SampleClip(Body, BodyTime, bBodyLoop, Output);
	if (BlendAlpha < 1.f && PrevBody != EGrimGemewClip::Count)
	{
		FPoseContext Prev(Output);
		SampleClip(PrevBody, PrevTime, bPrevLoop, Prev);
		for (const FCompactPoseBoneIndex BoneIndex : Output.Pose.ForEachBoneIndex())
		{
			const FTransform A = Prev.Pose[BoneIndex];
			Output.Pose[BoneIndex].Blend(A, Output.Pose[BoneIndex], BlendAlpha);
			Output.Pose[BoneIndex].NormalizeRotation();
		}
	}
	if (ExprWeight > 0.01f && In.Expr != EGrimGemewClip::Count)
	{
		FPoseContext Layer(Output);
		SampleClip(In.Expr, In.ExprTime, false, Layer);
		BlendMasked(Output, Layer, In.ExprMask, ExprWeight);
	}
	if (WingSpread > 0.01f)
	{
		FPoseContext Layer(Output);
		SampleClip(EGrimGemewClip::Alert, AlertWingTime, false, Layer);
		BlendMasked(Output, Layer, EGrimGemewMask::Wings, WingSpread);
	}
	if (WingFlapTime >= 0.f)
	{
		FPoseContext Layer(Output);
		SampleClip(EGrimGemewClip::WingFlap, WingFlapTime, false, Layer);
		const float Length = ClipLength(EGrimGemewClip::WingFlap);
		const float Fade = FMath::Clamp(FMath::Min(WingFlapTime, Length - WingFlapTime) / 0.15f, 0.f, 1.f);
		BlendMasked(Output, Layer, EGrimGemewMask::Wings, Fade);
	}
	if (LidCloseWeight > 0.01f || BlinkTime >= 0.f)
	{
		FPoseContext Layer(Output);
		const float BlinkLength = ClipLength(EGrimGemewClip::Blink);
		const bool bBlinking = BlinkTime >= 0.f;
		SampleClip(EGrimGemewClip::Blink, bBlinking ? BlinkTime : BlinkLength * 0.5f, false, Layer);
		BlendMasked(Output, Layer, EGrimGemewMask::Lids, bBlinking ? 1.f : LidCloseWeight);
	}
	if (TalkWeight > 0.01f)
	{
		FPoseContext Layer(Output);
		SampleClip(EGrimGemewClip::Talk, TalkTime, true, Layer);
		BlendMasked(Output, Layer, EGrimGemewMask::Mouth, TalkWeight);
	}
	ApplyTail(Output);
	if (LookWeight > 0.01f)
	{
		ApplyLook(Output);
	}
	return true;
}
