#include "Character/GrimCameraSelfHide.h"

#include "Grimoire.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/MeshComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"

namespace GrimCameraSelfHidePrivate
{
	// 전 · 후 그림(QA-CHR-026)용 — -1 = ini 대로, 0 = 끔, 1 = 켬, 2 = 늘 숨김(밝은 곳에서 그림자 확인)
	TAutoConsoleVariable<int32> CVarSelfHide(
		TEXT("Grim.Camera.SelfHide"),
		-1,
		TEXT("카메라 자기 숨김: -1 = DefaultGame.ini 의 bSelfHide 대로, 0 = 끔, 1 = 켬, 2 = 거리와 상관없이 늘 숨김(그림자 확인용)"),
		ECVF_Cheat);
}

float FGrimCameraSelfHideMath::DistanceToCapsule(const FVector& Point, const FVector& CapsuleCenter, float HalfHeight, float Radius)
{
	// 캡슐 = 축 선분(가운데 ± (반높이 - 반지름)) 둘레 반지름
	const float Segment = FMath::Max(HalfHeight - Radius, 0.f);
	const float Z = FMath::Clamp(Point.Z - CapsuleCenter.Z, -Segment, Segment);
	const FVector Nearest(CapsuleCenter.X, CapsuleCenter.Y, CapsuleCenter.Z + Z);
	return FVector::Dist(Point, Nearest) - Radius;
}

bool FGrimCameraSelfHideMath::ShouldHide(bool bHiddenNow, float Distance, float HideBelow, float ShowAbove)
{
	return bHiddenNow ? Distance <= FMath::Max(ShowAbove, HideBelow) : Distance < HideBelow;
}

UGrimCameraSelfHideComponent::UGrimCameraSelfHideComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	// 카메라가 이번 틱 자리를 잡은 뒤에 본다
	PrimaryComponentTick.TickGroup = TG_PostUpdateWork;
	SetIsReplicatedByDefault(false);
}

void UGrimCameraSelfHideComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	const UGrimCameraSettings* Settings = UGrimCameraSettings::Get();
	const ACharacter* Character = Cast<ACharacter>(GetOwner());
	const APlayerController* PC = Character ? Cast<APlayerController>(Character->GetController()) : nullptr;
	// 로컬 플레이어가 이 캐릭터의 눈으로 볼 때만(관전 · 다른 시야 대상이면 숨기지 않는다)
	const int32 Override = GrimCameraSelfHidePrivate::CVarSelfHide.GetValueOnGameThread();
	const bool bEnabled = Settings && (Override >= 0 ? Override > 0 : Settings->bSelfHide);
	const bool bOwnView = bEnabled && PC && PC->IsLocalController() && PC->PlayerCameraManager
		&& PC->GetViewTarget() == Character && Character->GetCapsuleComponent();
	if (!bOwnView)
	{
		if (bHidden)
		{
			ApplyHidden(false);
		}
		return;
	}

	const UCapsuleComponent* Capsule = Character->GetCapsuleComponent();
	const float Distance = FGrimCameraSelfHideMath::DistanceToCapsule(PC->PlayerCameraManager->GetCameraLocation(), Capsule->GetComponentLocation(),
		Capsule->GetScaledCapsuleHalfHeight(), Capsule->GetScaledCapsuleRadius());
	const bool bWant = Override == 2 || FGrimCameraSelfHideMath::ShouldHide(bHidden, Distance, Settings->HideBelowCm, Settings->ShowAboveCm);
	if (bWant != bHidden)
	{
		UE_LOG(LogGrimoire, Log, TEXT("%s: 카메라 자기 숨김 %s (캡슐 겉면 %.0f cm)"), *GetNameSafe(Character), bWant ? TEXT("켬") : TEXT("끔"), Distance);
		ApplyHidden(bWant);
	}
	else if (bHidden)
	{
		// 숨긴 동안 새로 붙은 것(꾸밈 조각 바꿈 · 완드 꺼냄)도 숨긴다
		ApplyHidden(true);
	}
}

void UGrimCameraSelfHideComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (bHidden)
	{
		ApplyHidden(false);
	}
	Super::EndPlay(EndPlayReason);
}

void UGrimCameraSelfHideComponent::ApplyHidden(bool bHide)
{
	bHidden = bHide;
	if (!bHide)
	{
		for (const TWeakObjectPtr<UMeshComponent>& Mesh : HiddenMeshes)
		{
			if (Mesh.IsValid())
			{
				Mesh->SetOwnerNoSee(false);
			}
		}
		HiddenMeshes.Reset();
		for (const TWeakObjectPtr<UMeshComponent>& Mesh : ShadowMeshes)
		{
			if (Mesh.IsValid())
			{
				Mesh->SetCastHiddenShadow(false);
			}
		}
		ShadowMeshes.Reset();
		return;
	}

	AActor* Owner = GetOwner();
	if (!Owner)
	{
		return;
	}
	TArray<AActor*> Actors{ Owner };
	Owner->GetAttachedActors(Actors, false, true);
	for (AActor* Actor : Actors)
	{
		// OwnerNoSee 는 시야 액터(이 캐릭터)가 메시의 액터이거나 그 Owner 줄에 있어야 먹는다 — 완드 · 그리모어는 Owner 가 캐릭터
		if (!Actor || (Actor != Owner && !Actor->IsOwnedBy(Owner)))
		{
			continue;
		}
		TInlineComponentArray<UMeshComponent*> Meshes(Actor);
		for (UMeshComponent* Mesh : Meshes)
		{
			if (Mesh && !Mesh->bOwnerNoSee)
			{
				Mesh->SetOwnerNoSee(true);
				HiddenMeshes.Add(Mesh);
				// 몸이 사라져도 그림자는 남긴다 — bCastHiddenShadow 는 OwnerNoSee 보다 앞선다(FPrimitiveSceneProxy::IsShadowCast)
				if (Mesh->CastShadow && !Mesh->bCastHiddenShadow)
				{
					Mesh->SetCastHiddenShadow(true);
					ShadowMeshes.Add(Mesh);
				}
			}
		}
	}
}
