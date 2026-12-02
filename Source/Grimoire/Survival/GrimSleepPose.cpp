#include "Survival/GrimSleepPose.h"
#include "Survival/GrimBed.h"
#include "Survival/GrimSurvivalTags.h"
#include "Character/GrimPlayerCharacter.h"
#include "AbilitySystemComponent.h"
#include "AbilitySystemGlobals.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Animation/AnimNodeBase.h"
#include "BonePose.h"

DEFINE_LOG_CATEGORY_STATIC(LogGrimSleepPose, Log, All);

namespace GrimSleepPoseLocal
{
	/** 침대의 매트리스 — 바닥 면적이 가장 큰 스태틱 메시(베개는 작다) */
	const UStaticMeshComponent* FindMattress(const AGrimBed* Bed)
	{
		const UStaticMeshComponent* Best = nullptr;
		double BestArea = -1.0;
		TInlineComponentArray<UStaticMeshComponent*> Meshes(Bed);
		for (const UStaticMeshComponent* Mesh : Meshes)
		{
			if (!Mesh || !Mesh->IsVisible())
			{
				continue;
			}
			const FVector Size = Mesh->Bounds.GetBox().GetSize();
			if (Size.X * Size.Y > BestArea)
			{
				BestArea = Size.X * Size.Y;
				Best = Mesh;
			}
		}
		return Best;
	}
}

bool FGrimSleepPoseAnimProxy::Evaluate(FPoseContext& Output)
{
	Output.ResetToRefPose();
	const FBoneContainer& Container = Output.Pose.GetBoneContainer();
	auto Find = [&Container](FName Name) -> FCompactPoseBoneIndex
	{
		const int32 MeshIndex = Name.IsNone() ? INDEX_NONE : Container.GetPoseBoneIndexForBoneName(Name);
		return MeshIndex == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Container.MakeCompactPoseIndex(FMeshPoseBoneIndex(MeshIndex));
	};
	for (const FGrimSleepPoseBone& Spec : UGrimSleepPoseSettings::Get()->Bones)
	{
		const FCompactPoseBoneIndex Bone = Find(Spec.Bone);
		if (Bone == INDEX_NONE)
		{
			continue;
		}
		const FCompactPoseBoneIndex Parent = Container.GetParentBoneIndex(Bone);
		FCSPose<FCompactPose> CS;
		CS.InitPose(Output.Pose);
		FTransform BoneCS = CS.GetComponentSpaceTransform(Bone);
		FQuat Delta = FQuat::Identity;
		const FCompactPoseBoneIndex Child = Find(Spec.Child);
		if (Child != INDEX_NONE && !Spec.Direction.IsNearlyZero())
		{
			const FVector Now = (CS.GetComponentSpaceTransform(Child).GetLocation() - BoneCS.GetLocation()).GetSafeNormal();
			Delta = FQuat::FindBetweenNormals(Now, Spec.Direction.GetSafeNormal());
		}
		Delta = FQuat(Spec.Turn) * Delta;
		BoneCS.SetRotation((Delta * BoneCS.GetRotation()).GetNormalized());
		Output.Pose[Bone] = Parent != INDEX_NONE ? BoneCS.GetRelativeTransform(CS.GetComponentSpaceTransform(Parent)) : BoneCS;
	}
	return true;
}

bool UGrimSleepPoseSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UGrimSleepPoseSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UGrimSleepPoseSubsystem, STATGROUP_Tickables);
}

bool UGrimSleepPoseSubsystem::IsSleepingTagged(const ACharacter* Character)
{
	const UAbilitySystemComponent* ASC = UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(Character);
	return ASC && ASC->HasMatchingGameplayTag(GrimSurvivalTags::Status_Sleeping);
}

AGrimBed* UGrimSleepPoseSubsystem::FindBed(const ACharacter* Character) const
{
	const float Radius = UGrimSleepPoseSettings::Get()->BedSearchRadius;
	AGrimBed* Best = nullptr;
	double BestDistSq = FMath::Square(Radius);
	for (TActorIterator<AGrimBed> It(GetWorld()); It; ++It)
	{
		const double DistSq = FVector::DistSquared(It->GetActorLocation(), Character->GetActorLocation());
		if (DistSq <= BestDistSq)
		{
			BestDistSq = DistSq;
			Best = *It;
		}
	}
	return Best;
}

void UGrimSleepPoseSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const UGrimSleepPoseSettings* Settings = UGrimSleepPoseSettings::Get();

	// 일어난 사람 · 사라진 사람
	for (int32 i = Lying.Num() - 1; i >= 0; --i)
	{
		ACharacter* Character = Lying[i].Character.Get();
		if (!Character || !Settings->bEnabled || !IsSleepingTagged(Character))
		{
			Exit(Lying[i], Character != nullptr);
			Lying.RemoveAtSwap(i);
		}
	}
	if (!Settings->bEnabled)
	{
		return;
	}
	// 새로 누운 사람
	for (TActorIterator<AGrimPlayerCharacter> It(GetWorld()); It; ++It)
	{
		if (IsSleepingTagged(*It) && !IsLying(*It))
		{
			Enter(*It);
		}
	}
	for (FLie& Lie : Lying)
	{
		Apply(Lie);
		UpdateCamera(Lie);
	}
}

void UGrimSleepPoseSubsystem::Enter(ACharacter* Character)
{
	const UGrimSleepPoseSettings* Settings = UGrimSleepPoseSettings::Get();
	USkeletalMeshComponent* Mesh = Character->GetMesh();
	UCharacterMovementComponent* Move = Character->GetCharacterMovement();
	if (!Mesh || !Move)
	{
		return;
	}
	FLie& Lie = Lying.AddDefaulted_GetRef();
	Lie.Character = Character;
	Lie.SavedMeshRelative = Mesh->GetRelativeTransform();
	Lie.StandLocation = Character->GetActorLocation();
	Lie.SavedMovementMode = Move->MovementMode == MOVE_None ? static_cast<uint8>(MOVE_Walking) : static_cast<uint8>(Move->MovementMode.GetValue());
	Lie.SavedSmoothing = static_cast<uint8>(Move->NetworkSmoothingMode);

	const FVector Up = FVector::UpVector;
	FVector Center;
	AGrimBed* Bed = FindBed(Character);
	const UStaticMeshComponent* Mattress = Bed ? GrimSleepPoseLocal::FindMattress(Bed) : nullptr;
	if (Mattress)
	{
		const FBox Box = Mattress->Bounds.GetBox();
		Center = FVector(Box.GetCenter().X, Box.GetCenter().Y, Box.Max.Z);
		Lie.HeadDir = Bed->GetActorForwardVector().GetSafeNormal2D(); // 베개 = 침대 +X
		Lie.Bed = Bed;
	}
	else
	{
		// 침대 없이 그 자리(개발 콘솔 grim.Survival.Sleep) — 발밑 바닥에 앞을 머리 쪽으로
		const float HalfHeight = Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		Center = Character->GetActorLocation() - Up * HalfHeight;
		Lie.HeadDir = Character->GetActorForwardVector().GetSafeNormal2D();
	}
	if (Lie.HeadDir.IsNearlyZero())
	{
		Lie.HeadDir = FVector::ForwardVector;
	}
	Lie.FeetLocation = Center - Lie.HeadDir * (Settings->BodyLength * 0.5f) + Up * Settings->BackLift;
	// 몸의 앞(액터 +X) = 위, 몸의 위(액터 +Z) = 머리 쪽. 메시의 상대 회전(요 −90)은 그대로 얹는다
	const FQuat LieFrame = FRotationMatrix::MakeFromXZ(Up, Lie.HeadDir).ToQuat();
	Lie.MeshRotation = LieFrame * Lie.SavedMeshRelative.GetRotation();

	TArray<AActor*> Attached;
	Character->GetAttachedActors(Attached, true, true);
	for (AActor* Actor : Attached)
	{
		if (Actor && !Actor->IsHidden())
		{
			Lie.HiddenAttached.Add(Actor);
		}
	}
	if (!Settings->Bones.IsEmpty())
	{
		// 누운 자세(임시 — 뼈 몇 개만): 원래 애님 클래스는 깰 때 돌린다
		Lie.SavedAnimClass = Mesh->GetAnimClass();
		Mesh->SetAnimInstanceClass(UGrimSleepPoseAnimInstance::StaticClass());
	}
	Move->StopMovementImmediately();
	Move->DisableMovement();
	Move->NetworkSmoothingMode = ENetworkSmoothingMode::Disabled;
	if (Character->HasAuthority() && Mattress)
	{
		// 캡슐을 매트리스 위로(이름표 · 거리 계산이 침대 위를 가리키게). 깨면 선 자리로 돌린다
		const float HalfHeight = Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		Character->SetActorLocation(Center + Up * (HalfHeight + 2.f), false, nullptr, ETeleportType::TeleportPhysics);
	}
	Apply(Lie);
	UE_LOG(LogGrimSleepPose, Display, TEXT("[%s] %s 누움 — %s, 머리 (%.2f, %.2f)"), Character->HasAuthority() ? TEXT("Server") : TEXT("Client"),
		*GetNameSafe(Character), Bed ? *Bed->GetName() : TEXT("그 자리"), Lie.HeadDir.X, Lie.HeadDir.Y);
}

void UGrimSleepPoseSubsystem::Exit(FLie& Lie, bool bCharacterAlive)
{
	ACharacter* Character = Lie.Character.Get();
	if (APlayerController* PC = Character ? Cast<APlayerController>(Character->GetController()) : nullptr; PC && Lie.bCamera)
	{
		if (PC->GetViewTarget() == SleepCamera.Get())
		{
			PC->SetViewTargetWithBlend(Character, UGrimSleepPoseSettings::Get()->CameraBlendSeconds, VTBlend_EaseInOut, 2.f);
		}
	}
	Lie.bCamera = false;
	if (!bCharacterAlive || !Character)
	{
		return;
	}
	if (USkeletalMeshComponent* Mesh = Character->GetMesh())
	{
		Mesh->SetRelativeTransform(Lie.SavedMeshRelative);
		if (Lie.SavedAnimClass)
		{
			Mesh->SetAnimInstanceClass(Lie.SavedAnimClass);
		}
	}
	for (const TWeakObjectPtr<AActor>& Actor : Lie.HiddenAttached)
	{
		if (Actor.IsValid())
		{
			Actor->SetActorHiddenInGame(false);
		}
	}
	if (UCharacterMovementComponent* Move = Character->GetCharacterMovement())
	{
		Move->NetworkSmoothingMode = static_cast<ENetworkSmoothingMode>(Lie.SavedSmoothing);
		Move->SetMovementMode(static_cast<EMovementMode>(Lie.SavedMovementMode));
	}
	if (Character->HasAuthority() && Lie.Bed.IsValid())
	{
		Character->SetActorLocation(Lie.StandLocation, false, nullptr, ETeleportType::TeleportPhysics);
	}
	UE_LOG(LogGrimSleepPose, Display, TEXT("[%s] %s 일어남 — 애님 %s"), Character->HasAuthority() ? TEXT("Server") : TEXT("Client"), *GetNameSafe(Character),
		*GetNameSafe(Character->GetMesh() && Character->GetMesh()->GetAnimInstance() ? Character->GetMesh()->GetAnimInstance()->GetClass() : nullptr));
}

void UGrimSleepPoseSubsystem::Apply(FLie& Lie)
{
	ACharacter* Character = Lie.Character.Get();
	USkeletalMeshComponent* Mesh = Character ? Character->GetMesh() : nullptr;
	if (Mesh)
	{
		// 이동 보간 · 복제 보정이 메시 상대 자리를 다시 쓸 수 있어 매 틱 덮는다(틱 객체는 액터 틱 뒤에 돈다)
		Mesh->SetWorldLocationAndRotation(Lie.FeetLocation, Lie.MeshRotation, false, nullptr, ETeleportType::TeleportPhysics);
	}
	// 마법서 쪽이 제 상태로 다시 보이게 할 수 있어 매 틱 숨긴다
	for (const TWeakObjectPtr<AActor>& Actor : Lie.HiddenAttached)
	{
		if (Actor.IsValid() && !Actor->IsHidden())
		{
			Actor->SetActorHiddenInGame(true);
		}
	}
}

void UGrimSleepPoseSubsystem::UpdateCamera(FLie& Lie)
{
	ACharacter* Character = Lie.Character.Get();
	APlayerController* PC = Character ? Cast<APlayerController>(Character->GetController()) : nullptr;
	if (!PC || !PC->IsLocalController())
	{
		return;
	}
	const UGrimSleepPoseSettings* Settings = UGrimSleepPoseSettings::Get();
	FTransform Chest;
	if (!GetChestTransform(Character, Chest))
	{
		return;
	}
	ACameraActor* Camera = SleepCamera.Get();
	if (!Camera)
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Params.ObjectFlags |= RF_Transient;
		Camera = GetWorld()->SpawnActor<ACameraActor>(ACameraActor::StaticClass(), FTransform::Identity, Params);
		if (!Camera)
		{
			return;
		}
		Camera->SetReplicates(false);
		Camera->GetCameraComponent()->bConstrainAspectRatio = false;
		SleepCamera = Camera;
	}
	const FVector Head = Chest.GetUnitAxis(EAxis::X);
	const FVector Up = FVector::UpVector;
	const FVector Side = FVector::CrossProduct(Up, Head).GetSafeNormal();
	const FVector Eye = Chest.GetLocation() + Up * Settings->CameraHeight - Head * Settings->CameraBack + Side * Settings->CameraSide;
	Camera->SetActorLocationAndRotation(Eye, (Chest.GetLocation() - Eye).Rotation());
	Camera->GetCameraComponent()->SetFieldOfView(Settings->CameraFOV);
	if (!Lie.bCamera)
	{
		Lie.bCamera = true;
		PC->SetViewTargetWithBlend(Camera, Settings->CameraBlendSeconds, VTBlend_EaseInOut, 2.f);
	}
}

void UGrimSleepPoseSubsystem::Deinitialize()
{
	if (ACameraActor* Camera = SleepCamera.Get())
	{
		Camera->Destroy();
	}
	Lying.Reset();
	Super::Deinitialize();
}

bool UGrimSleepPoseSubsystem::IsLying(const ACharacter* Character) const
{
	return Character && Lying.ContainsByPredicate([Character](const FLie& Lie) { return Lie.Character.Get() == Character; });
}

AGrimBed* UGrimSleepPoseSubsystem::GetLyingBed(const ACharacter* Character) const
{
	const FLie* Lie = Lying.FindByPredicate([Character](const FLie& L) { return L.Character.Get() == Character; });
	return Lie ? Lie->Bed.Get() : nullptr;
}

bool UGrimSleepPoseSubsystem::GetChestTransform(const ACharacter* Character, FTransform& OutChest) const
{
	const FLie* Lie = Lying.FindByPredicate([Character](const FLie& L) { return Character && L.Character.Get() == Character; });
	if (!Lie)
	{
		return false;
	}
	const UGrimSleepPoseSettings* Settings = UGrimSleepPoseSettings::Get();
	const USkeletalMeshComponent* Mesh = Character->GetMesh();
	FVector Location = Lie->FeetLocation + Lie->HeadDir * (Settings->BodyLength * 0.74f) + FVector::UpVector * Settings->BackLift;
	if (Mesh && Mesh->DoesSocketExist(Settings->ChestBone))
	{
		Location = Mesh->GetSocketLocation(Settings->ChestBone);
	}
	OutChest = FTransform(FRotationMatrix::MakeFromXZ(Lie->HeadDir, FVector::UpVector).ToQuat(), Location);
	return true;
}
