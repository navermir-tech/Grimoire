#include "Creatures/GrimRidePose.h"
#include "Animation/AnimNodeBase.h"
#include "BoneContainer.h"
#include "BonePose.h"

FQuat GrimRidePoseMath::SolveBone(const FVector& FromDirection, const FVector& Direction, const FVector& Side)
{
	const FVector From = FromDirection.GetSafeNormal();
	const FVector To = Direction.GetSafeNormal();
	if (From.IsNearlyZero() || To.IsNearlyZero())
	{
		return FQuat::Identity;
	}
	// 왼쪽 축을 뼈 방향에 수직인 면으로 눕혀 두 틀(뼈 방향 · 왼쪽)을 만들고, 앞 틀을 뒤 틀로 옮긴다.
	const FVector FromSide = FVector::VectorPlaneProject(FVector::XAxisVector, From);
	const FVector ToSide = FVector::VectorPlaneProject(Side, To);
	if (Side.IsNearlyZero() || FromSide.SizeSquared() < 1.e-4 || ToSide.SizeSquared() < 1.e-4)
	{
		return FQuat::FindBetweenNormals(From, To);
	}
	const FQuat FromFrame = FRotationMatrix::MakeFromXY(From, FromSide).ToQuat();
	const FQuat ToFrame = FRotationMatrix::MakeFromXY(To, ToSide).ToQuat();
	return (ToFrame * FromFrame.Inverse()).GetNormalized();
}

float GrimRidePoseMath::StepWeight(float Weight, bool bRiding, float DeltaSeconds, float BlendSeconds)
{
	const float Target = bRiding ? 1.f : 0.f;
	if (BlendSeconds <= UE_KINDA_SMALL_NUMBER)
	{
		return Target;
	}
	return FMath::FInterpConstantTo(FMath::Clamp(Weight, 0.f, 1.f), Target, FMath::Max(0.f, DeltaSeconds), 1.f / BlendSeconds);
}

float GrimRidePoseMath::TargetTwist(float RelativeYaw, float MaxTwistDegrees, float ActiveWeight)
{
	const float Limit = FMath::Max(0.f, MaxTwistDegrees);
	return FMath::Clamp(FRotator::NormalizeAxis(RelativeYaw), -Limit, Limit) * FMath::Clamp(ActiveWeight, 0.f, 1.f);
}

void GrimRidePose::Apply(FPoseContext& Output, TConstArrayView<FGrimRidePoseBone> Specs, FName PelvisBone, TConstArrayView<FName> TwistBones, const FGrimRidePoseFrame& Frame)
{
	if (Frame.Weight < UE_KINDA_SMALL_NUMBER || Specs.IsEmpty())
	{
		return;
	}
	const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
	auto Find = [&Bones](FName Name) -> FCompactPoseBoneIndex
	{
		FBoneReference Reference(Name);
		Reference.Initialize(Bones);
		return Reference.IsValidToEvaluate(Bones) ? Reference.GetCompactPoseIndex(Bones) : FCompactPoseBoneIndex(INDEX_NONE);
	};

	// 비틀림까지 정하는 뼈는 기준 자세(다리가 곧게 선 A 자세)에서 잰다 — 대기 동작의 흔들림이 다리에 실리지 않는다.
	FCompactPose RefLocal;
	RefLocal.SetBoneContainer(&Bones);
	RefLocal.ResetToRefPose();
	FCSPose<FCompactPose> Ref;
	Ref.InitPose(RefLocal);

	FCSPose<FCompactPose> Pose;
	Pose.InitPose(Output.Pose);

	const float Alpha = FMath::Clamp(Frame.Weight, 0.f, 1.f);
	auto Rotate = [&Pose](FCompactPoseBoneIndex Bone, const FQuat& Delta)
	{
		if (Bone == INDEX_NONE)
		{
			return;
		}
		FTransform Transform = Pose.GetComponentSpaceTransform(Bone);
		Transform.SetRotation((Delta * Transform.GetRotation()).GetNormalized());
		const FBoneTransform Result(Bone, Transform);
		Pose.SafeSetCSBoneTransforms(MakeArrayView(&Result, 1));
	};

	// 1. 골반: 탄 사람 액터가 조준 쪽으로 돌아 있어도(시전) 골반 아래는 탈것 앞을 본다 — 액터가 돈 만큼 되돌린다(컴포넌트 공간의 위 축).
	//    되돌리지 않으면 앉은 다리가 몸통을 가로질러 묻히고, 시전이 끝난 뒤에도 뒤를 보고 앉아 달린다.
	//    위치는 기준 자세 자리에 둔다 — 그래프의 발 IK 가 발 아래 땅을 잡아 골반을 끌어내린 것을 되돌린다(등이 낮은 탈것에서 몸속으로 내려앉음).
	const FQuat ToMount = FRotator(0.f, -Frame.RelativeYaw, 0.f).Quaternion();
	if (const FCompactPoseBoneIndex Pelvis = Find(PelvisBone); Pelvis != INDEX_NONE)
	{
		FTransform Transform = Pose.GetComponentSpaceTransform(Pelvis);
		Transform.SetRotation((FQuat::Slerp(FQuat::Identity, ToMount, Alpha) * Transform.GetRotation()).GetNormalized());
		if (Frame.bPinPelvis)
		{
			Transform.SetLocation(FMath::Lerp(Transform.GetLocation(), Ref.GetComponentSpaceTransform(Pelvis).GetLocation(), Alpha));
		}
		const FBoneTransform Result(Pelvis, Transform);
		Pose.SafeSetCSBoneTransforms(MakeArrayView(&Result, 1));
	}

	// 2. 윗몸: 돌아볼 각을 척추 뼈에 고르게 나눈다(부모 먼저 — 위 뼈일수록 더 돌아 있다).
	TArray<FCompactPoseBoneIndex, TInlineAllocator<8>> Twist;
	for (const FName& Name : TwistBones)
	{
		if (const FCompactPoseBoneIndex Bone = Find(Name); Bone != INDEX_NONE)
		{
			Twist.Add(Bone);
		}
	}
	if (Twist.Num() > 0 && !FMath::IsNearlyZero(Frame.TwistYaw))
	{
		const FQuat Step = FRotator(0.f, Frame.TwistYaw * Alpha / Twist.Num(), 0.f).Quaternion();
		for (const FCompactPoseBoneIndex Bone : Twist)
		{
			Rotate(Bone, Step);
		}
	}
	const FQuat ToTorso = FRotator(0.f, Twist.Num() > 0 ? Frame.TwistYaw - Frame.RelativeYaw : -Frame.RelativeYaw, 0.f).Quaternion();

	// 3. 다리 · 팔: 방향은 탈것 기준(팔은 돌아본 윗몸 기준)이라 컴포넌트 공간으로 옮겨서 쓴다.
	for (const FGrimRidePoseBone& Spec : Specs)
	{
		const FCompactPoseBoneIndex Bone = Find(Spec.Bone);
		const FCompactPoseBoneIndex Child = Find(Spec.Child);
		if (Bone == INDEX_NONE || Child == INDEX_NONE || Spec.Direction.IsNearlyZero())
		{
			continue;
		}
		const FQuat& Space = Spec.bTorso ? ToTorso : ToMount;
		const FVector Direction = Space.RotateVector(Spec.Direction);
		FTransform Transform = Pose.GetComponentSpaceTransform(Bone);
		FQuat Target;
		if (!Spec.Side.IsNearlyZero())
		{
			// 기준 자세의 틀(뼈 방향 · 왼쪽 축)을 탈것 기준의 목표 틀로 — 먼저 기준 자세를 같은 공간으로 돌려 놓고 푼다.
			const FTransform RefBone = Ref.GetComponentSpaceTransform(Bone);
			const FVector RefDirection = Ref.GetComponentSpaceTransform(Child).GetLocation() - RefBone.GetLocation();
			Target = Space * GrimRidePoseMath::SolveBone(RefDirection, Spec.Direction, Spec.Side) * RefBone.GetRotation();
		}
		else
		{
			const FVector Now = Pose.GetComponentSpaceTransform(Child).GetLocation() - Transform.GetLocation();
			Target = GrimRidePoseMath::SolveBone(Now, Direction, FVector::ZeroVector) * Transform.GetRotation();
		}
		Transform.SetRotation(FQuat::Slerp(Transform.GetRotation(), Target, Alpha).GetNormalized());
		const FBoneTransform Result(Bone, Transform);
		Pose.SafeSetCSBoneTransforms(MakeArrayView(&Result, 1));
	}

	FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(MoveTemp(Pose), Output.Pose);
}
