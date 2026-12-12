#include "Character/GrimCameraSelfHide.h"

#include "Grimoire.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/MeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/PostProcessVolume.h"
#include "GameFramework/Controller.h"
#include "GameFramework/SpringArmComponent.h"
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

#if !UE_BUILD_SHIPPING
	// 영상 · 판 점검용 — 0 = 끔, 1 = 0.25 초마다 카메라가 정적 메시 소품 경계 안에 있으면 그 소품 · 충돌 · 카메라 채널 응답을 로그
	TAutoConsoleVariable<int32> CVarLogClip(
		TEXT("Grim.Camera.LogClip"),
		0,
		TEXT("1 = 카메라가 들어가 있는 소품 · 붐을 당긴 것을 0.25 초마다 로그, 2 = 거기에 더해 틱마다 카메라가 든 후처리 볼륨(노출 하한 · 상한 · 보정 · 빠르기) · 높이 안개 값"),
		ECVF_Cheat);
#endif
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
#if !UE_BUILD_SHIPPING
	if (GrimCameraSelfHidePrivate::CVarLogClip.GetValueOnGameThread() > 0 && PC && PC->IsLocalController() && PC->PlayerCameraManager && GetWorld()
		&& GetWorld()->GetTimeSeconds() >= NextClipCheck)
	{
		NextClipCheck = GetWorld()->GetTimeSeconds() + (GrimCameraSelfHidePrivate::CVarLogClip.GetValueOnGameThread() >= 2 ? 0.0 : 0.25);
		LogCameraInside(PC->PlayerCameraManager->GetCameraLocation());
	}
#endif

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

void UGrimCameraSelfHideComponent::LogCameraInside(const FVector& CameraLocation) const
{
#if !UE_BUILD_SHIPPING
	// ① 카메라가 들어가 있는 소품: 모든 액터의 정적 메시 컴포넌트(야영 소품처럼 StaticMeshActor 가 아닌 것도) — 경계 상자(메시 지역 좌표 + 2 cm) 안이면.
	//    하늘 구처럼 50 m 넘는 것과 3 m 밖은 건너뛴다(사슬 67: 하늘 구만 잡혔다)
	UWorld* World = GetWorld();
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		if (*It == GetOwner())
		{
			continue;
		}
		TInlineComponentArray<UStaticMeshComponent*> Comps(*It);
		for (const UStaticMeshComponent* Comp : Comps)
		{
			const UStaticMesh* Mesh = Comp ? Comp->GetStaticMesh() : nullptr;
			if (!Mesh || !Comp->IsVisible() || Comp->Bounds.SphereRadius > 5000.f
				|| FVector::DistSquared(Comp->Bounds.Origin, CameraLocation) > FMath::Square(Comp->Bounds.SphereRadius + 300.f))
			{
				continue;
			}
			const FVector Local = Comp->GetComponentTransform().InverseTransformPosition(CameraLocation);
			if (!Mesh->GetBoundingBox().ExpandBy(2.f).IsInside(Local))
			{
				continue;
			}
			UE_LOG(LogGrimoire, Display, TEXT("[Camera] 안에 있음 %s.%s(%s) · 충돌 %s · 프로필 %s · 카메라 채널 %s · 카메라 %s"),
				*It->GetName(), *Comp->GetName(), *Mesh->GetName(),
				*UEnum::GetValueAsString(Comp->GetCollisionEnabled()), *Comp->GetCollisionProfileName().ToString(),
				*UEnum::GetValueAsString(Comp->GetCollisionResponseToChannel(ECC_Camera)), *CameraLocation.ToCompactString());
		}
	}
	// ③ (2) 후처리 · 안개(12-12 메인: 1서클 영상 회랑 → 테라스 흰 화면 — 문을 지나는 순간 무엇이 바뀌는지)
	if (GrimCameraSelfHidePrivate::CVarLogClip.GetValueOnGameThread() >= 2)
	{
		FString Volumes;
		for (TActorIterator<APostProcessVolume> It(World); It; ++It)
		{
			float Dist = 0.f;
			if (!It->bEnabled || !(It->bUnbound || It->EncompassesPoint(CameraLocation, It->BlendRadius, &Dist)))
			{
				continue;
			}
			const FPostProcessSettings& PP = It->Settings;
			Volumes += FString::Printf(TEXT(" | %s 우선 %.0f 섞임 %.2f 반경 %.0f 거리 %.0f%s 하한 %s 상한 %s 보정 %s 빠르기 %s/%s"),
				*It->GetName(), It->Priority, It->BlendWeight, It->BlendRadius, Dist, It->bUnbound ? TEXT(" 무한") : TEXT(""),
				PP.bOverride_AutoExposureMinBrightness ? *FString::SanitizeFloat(PP.AutoExposureMinBrightness) : TEXT("-"),
				PP.bOverride_AutoExposureMaxBrightness ? *FString::SanitizeFloat(PP.AutoExposureMaxBrightness) : TEXT("-"),
				PP.bOverride_AutoExposureBias ? *FString::SanitizeFloat(PP.AutoExposureBias) : TEXT("-"),
				PP.bOverride_AutoExposureSpeedUp ? *FString::SanitizeFloat(PP.AutoExposureSpeedUp) : TEXT("-"),
				PP.bOverride_AutoExposureSpeedDown ? *FString::SanitizeFloat(PP.AutoExposureSpeedDown) : TEXT("-"));
		}
		FString Fogs;
		for (TActorIterator<AExponentialHeightFog> It(World); It; ++It)
		{
			if (const UExponentialHeightFogComponent* Fog = It->GetComponent())
			{
				Fogs += FString::Printf(TEXT(" | %s 밀도 %.4f 감쇠 %.3f 부피 %d"), *It->GetName(), Fog->FogDensity, Fog->FogHeightFalloff, Fog->bEnableVolumetricFog ? 1 : 0);
			}
		}
		UE_LOG(LogGrimoire, Display, TEXT("[Camera] 후처리 %s%s · 안개%s"), *CameraLocation.ToCompactString(), Volumes.IsEmpty() ? TEXT(" | 없음") : *Volumes, Fogs.IsEmpty() ? TEXT(" | 없음") : *Fogs);
	}
	// ② 붐이 당겨짐: 카메라가 붐 길이의 60 % 안으로 들어와 있으면 붐 끝 → 원하는 자리로 카메라 채널 구를 쓸어 막은 것을 남긴다
	const ACharacter* Character = Cast<ACharacter>(GetOwner());
	const USpringArmComponent* Arm = Character ? Character->FindComponentByClass<USpringArmComponent>() : nullptr;
	const AController* Controller = Character ? Character->GetController() : nullptr;
	if (Arm && Controller && Arm->bDoCollisionTest && Arm->TargetArmLength > 1.f)
	{
		const FVector Pivot = Arm->GetComponentLocation();
		const float Now = FVector::Dist(Pivot, CameraLocation);
		if (Now < Arm->TargetArmLength * 0.6f)
		{
			const FVector Want = Pivot - Controller->GetControlRotation().Vector() * Arm->TargetArmLength;
			FCollisionQueryParams Query(SCENE_QUERY_STAT(GrimCameraClipLog), false, Character);
			FHitResult Hit;
			const bool bHit = World->SweepSingleByChannel(Hit, Pivot, Want, FQuat::Identity, ECC_Camera, FCollisionShape::MakeSphere(Arm->ProbeSize), Query);
			const UPrimitiveComponent* HitComp = Hit.GetComponent();
			const UStaticMeshComponent* HitMesh = Cast<UStaticMeshComponent>(HitComp);
			UE_LOG(LogGrimoire, Display, TEXT("[Camera] 붐 당겨짐 %.0f / %.0f cm ← %s.%s(%s) · 프로필 %s · 카메라 %s"),
				Now, Arm->TargetArmLength, bHit ? *GetNameSafe(Hit.GetActor()) : TEXT("없음"), bHit ? *GetNameSafe(HitComp) : TEXT("-"),
				HitMesh && HitMesh->GetStaticMesh() ? *HitMesh->GetStaticMesh()->GetName() : TEXT("-"),
				HitComp ? *HitComp->GetCollisionProfileName().ToString() : TEXT("-"), *CameraLocation.ToCompactString());
		}
	}
#endif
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
