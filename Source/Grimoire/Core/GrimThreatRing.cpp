#include "Core/GrimThreatRing.h"
#include "Grimoire.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerState.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

AGrimThreatRing::AGrimThreatRing()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;
	SetReplicates(false);
	SetCanBeDamaged(false);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane.Plane"));
	UStaticMesh* PlaneMesh = Plane.Object;
	auto MakePlane = [this, PlaneMesh](const TCHAR* Name)
	{
		UStaticMeshComponent* Mesh = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Mesh->SetStaticMesh(PlaneMesh);
		Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Mesh->SetGenerateOverlapEvents(false);
		Mesh->CastShadow = false;
		Mesh->bReceivesDecals = false;
		Mesh->SetHiddenInGame(true);
		return Mesh;
	};
	Inner = MakePlane(TEXT("Inner"));
	SetRootComponent(Inner);
	Outer = MakePlane(TEXT("Outer"));
	Outer->SetupAttachment(Inner);
}

AGrimThreatRing* AGrimThreatRing::Show(UWorld* World, AActor* Target, float Windup, EGrimAttackGuard Guard, const AActor* Source)
{
	if (!World || !Target || World->GetNetMode() == NM_DedicatedServer)
	{
		return nullptr;
	}
	const UGrimThreatSettings* Settings = UGrimThreatSettings::Get();
	const APawn* Pawn = Cast<APawn>(Target);
	if (!Settings->bShowOnCreatures && !(Pawn && Pawn->GetPlayerState()))
	{
		return nullptr;
	}
	UMaterialInterface* Base = Cast<UMaterialInterface>(Settings->Material.TryLoad());
	if (!Base)
	{
		static bool bWarned = false;
		if (!bWarned)
		{
			UE_LOG(LogGrimoire, Warning, TEXT("예고 고리 재질 %s 이 없다 — 고리를 그리지 않는다"), *Settings->Material.ToString());
			bWarned = true;
		}
		return nullptr;
	}
	// 같은 공격자가 같은 대상에 띄운 앞 고리는 지운다(새 시전). 다른 대상(2인)의 고리는 둔다
	if (Source)
	{
		for (TActorIterator<AGrimThreatRing> It(World); It; ++It)
		{
			if (It->Source.Get() == Source && It->Target.Get() == Target)
			{
				It->Destroy();
			}
		}
	}
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AGrimThreatRing* Ring = World->SpawnActor<AGrimThreatRing>(AGrimThreatRing::StaticClass(), Target->GetActorLocation(), FRotator::ZeroRotator, Params);
	if (!Ring)
	{
		return nullptr;
	}
	Ring->Target = Target;
	Ring->Source = Source;
	Ring->Guard = Guard;
	Ring->Windup = FMath::Max(0.05f, Windup);
	Ring->InnerMaterial = UMaterialInstanceDynamic::Create(Base, Ring);
	Ring->Inner->SetMaterial(0, Ring->InnerMaterial);
	if (Settings->GetStyle(Guard).bDoubleRing)
	{
		Ring->OuterMaterial = UMaterialInstanceDynamic::Create(Base, Ring);
		Ring->Outer->SetMaterial(0, Ring->OuterMaterial);
	}
	Ring->Tick(0.f);
	UE_LOG(LogGrimoire, Display, TEXT("[%s] 예고 고리 %s %s %.2f초 ← %s"), World->GetNetMode() == NM_Client ? TEXT("Client") : TEXT("Server"),
		*GetNameSafe(Target), Guard == EGrimAttackGuard::Dodge ? TEXT("Dodge") : TEXT("Blockable"), Ring->Windup, *GetNameSafe(Source));
	return Ring;
}

void AGrimThreatRing::ClearFrom(UWorld* World, const AActor* Source, bool bOnlyPending)
{
	if (!World || !Source)
	{
		return;
	}
	for (TActorIterator<AGrimThreatRing> It(World); It; ++It)
	{
		if (It->Source.Get() == Source && (!bOnlyPending || It->Elapsed < It->Windup - 0.1f))
		{
			It->Destroy();
		}
	}
}

void AGrimThreatRing::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	AActor* Goal = Target.Get();
	const UGrimThreatSettings* Settings = UGrimThreatSettings::Get();
	Elapsed += DeltaSeconds;
	if (!Goal || Elapsed > Windup + Settings->HoldSeconds)
	{
		Destroy();
		return;
	}
	// 머리 뼈를 따라간다(달리며 숙인 머리). 뼈가 없으면 캡슐 꼭대기 기준
	FVector Head;
	const ACharacter* Body = Cast<ACharacter>(Goal);
	const USkeletalMeshComponent* BodyMesh = Body ? Body->GetMesh() : nullptr;
	if (BodyMesh && !Settings->HeadBone.IsNone() && BodyMesh->GetBoneIndex(Settings->HeadBone) != INDEX_NONE)
	{
		Head = BodyMesh->GetBoneLocation(Settings->HeadBone) + FVector(0.f, 0.f, Settings->HeadBoneLift);
	}
	else
	{
		float Radius = 0.f;
		float HalfHeight = 0.f;
		Goal->GetSimpleCollisionCylinder(Radius, HalfHeight);
		Head = Goal->GetActorLocation() + FVector(0.f, 0.f, HalfHeight + Settings->HeadLift);
	}
	// 이 화면의 카메라를 마주 보게(판의 +Z 가 카메라로). 카메라가 없으면(화면 없는 시험) 가로로 머리 위
	const APlayerController* Viewer = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	const FVector ToCamera = (Viewer && Viewer->PlayerCameraManager) ? (Viewer->PlayerCameraManager->GetCameraLocation() - Head) : FVector::ZeroVector;
	if (ToCamera.SizeSquared() > 1.f)
	{
		const FVector Normal = ToCamera.GetSafeNormal();
		SetActorLocationAndRotation(Head + Normal * FMath::Min(Settings->TowardCameraCm, ToCamera.Size() * 0.5f), FRotationMatrix::MakeFromZ(Normal).Rotator());
	}
	else
	{
		SetActorLocationAndRotation(Head, FRotator::ZeroRotator);
	}

	const FGrimThreatRingStyle& Style = Settings->GetStyle(Guard);
	const float T = FMath::Clamp(Elapsed / Windup, 0.f, 1.f);
	// 처음 0.15 동안 나타나고, 맞는 때 뒤 HoldSeconds 동안 사라진다
	const float FadeIn = FMath::Clamp(Elapsed / 0.15f, 0.f, 1.f);
	const float FadeOut = Elapsed > Windup ? 1.f - FMath::Clamp((Elapsed - Windup) / FMath::Max(0.01f, Settings->HoldSeconds), 0.f, 1.f) : 1.f;
	// 같은 받는 법의 고리가 겹치면 먼저 맞는 것만(앞 고리가 끝나면 이 고리가 남은 시간만큼 이어서 보인다)
	const float Alpha = HasSoonerSibling() ? 0.f : FadeIn * FadeOut;
	const float RingRadius = FMath::Lerp(Style.StartRadius, Style.EndRadius, T);
	const float Edge = FMath::Lerp(Style.StartEdgeCm, Style.EndEdgeCm, T);
	Apply(Inner, InnerMaterial, RingRadius, Edge, Alpha);
	if (OuterMaterial)
	{
		Apply(Outer, OuterMaterial, RingRadius + Settings->DoubleGapCm, Edge, Alpha);
	}
}

bool AGrimThreatRing::HasSoonerSibling() const
{
	const AActor* Goal = Target.Get();
	if (!Goal || !GetWorld())
	{
		return false;
	}
	for (TActorIterator<AGrimThreatRing> It(GetWorld()); It; ++It)
	{
		const AGrimThreatRing* Other = *It;
		if (Other == this || Other->IsActorBeingDestroyed() || Other->Target.Get() != Goal || Other->Guard != Guard || Other->Elapsed > Other->Windup)
		{
			continue;
		}
		// 남은 시간이 같으면 먼저 생긴 것(이름 순서가 아니라 고유 번호)
		if (Other->TimeLeft() < TimeLeft() || (FMath::IsNearlyEqual(Other->TimeLeft(), TimeLeft()) && Other->GetUniqueID() < GetUniqueID()))
		{
			return true;
		}
	}
	return false;
}

bool AGrimThreatRing::IsShown() const
{
	return Inner && !Inner->bHiddenInGame;
}

void AGrimThreatRing::Apply(UStaticMeshComponent* Mesh, UMaterialInstanceDynamic* Dynamic, float Radius, float EdgeCm, float Alpha) const
{
	if (!Mesh || !Dynamic)
	{
		return;
	}
	const UGrimThreatSettings* Settings = UGrimThreatSettings::Get();
	const FGrimThreatRingStyle& Style = Settings->GetStyle(Guard);
	const float Half = Radius + Settings->OutlineCm;
	Mesh->SetWorldScale3D(FVector(Half / 50.f, Half / 50.f, 1.f));
	Mesh->SetHiddenInGame(Alpha <= 0.f);
	// 원(Shape 0) — 채움 · 바탕 없이 가장자리와 어두운 테만
	Dynamic->SetVectorParameterValue(TEXT("Color"), bHasColorOverride ? ColorOverride : Style.Color);
	Dynamic->SetScalarParameterValue(TEXT("Glow"), Settings->Glow);
	Dynamic->SetScalarParameterValue(TEXT("Shape"), 0.f);
	Dynamic->SetScalarParameterValue(TEXT("PX"), Half);
	Dynamic->SetScalarParameterValue(TEXT("PY"), Half);
	Dynamic->SetScalarParameterValue(TEXT("HX"), Radius);
	Dynamic->SetScalarParameterValue(TEXT("HY"), Radius);
	Dynamic->SetScalarParameterValue(TEXT("Swap"), 0.f);
	Dynamic->SetScalarParameterValue(TEXT("Flip"), 1.f);
	Dynamic->SetScalarParameterValue(TEXT("Progress"), 0.f);
	Dynamic->SetScalarParameterValue(TEXT("EdgeCm"), EdgeCm);
	Dynamic->SetScalarParameterValue(TEXT("OutlineCm"), Settings->OutlineCm);
	Dynamic->SetScalarParameterValue(TEXT("FrontCm"), 0.f);
	Dynamic->SetScalarParameterValue(TEXT("AreaA"), 0.f);
	Dynamic->SetScalarParameterValue(TEXT("FillA"), 0.f);
	Dynamic->SetScalarParameterValue(TEXT("EdgeA"), Settings->EdgeOpacity * Alpha);
	Dynamic->SetScalarParameterValue(TEXT("OutlineA"), Settings->OutlineOpacity * Alpha);
}

#if !UE_BUILD_SHIPPING
namespace
{
	// 시험 · 그림: 내 머리 둘레에 고리. 인자: [Blockable|Dodge] [예고 초]
	FAutoConsoleCommandWithWorldAndArgs GGrimThreatRingCommand(
		TEXT("Grim.Threat.Ring"),
		TEXT("내 머리 둘레에 예고 고리를 띄운다. 인자: [Blockable|Dodge] [초] [R G B — 색 견주기]. 예: Grim.Threat.Ring Dodge 1.5 · Grim.Threat.Ring Blockable 1.5 1 0.25 0.02"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
			APawn* Pawn = PC ? PC->GetPawn() : nullptr;
			if (!Pawn)
			{
				return;
			}
			const EGrimAttackGuard Guard = Args.Num() > 0 && Args[0].Equals(TEXT("Dodge"), ESearchCase::IgnoreCase) ? EGrimAttackGuard::Dodge : EGrimAttackGuard::Blockable;
			const float Seconds = Args.Num() > 1 ? FCString::Atof(*Args[1]) : 1.f;
			AGrimThreatRing* Ring = AGrimThreatRing::Show(World, Pawn, Seconds, Guard, nullptr);
			// 색 견주기: 뒤에 R G B(선형)를 주면 이 고리만 그 색
			if (Ring && Args.Num() > 4)
			{
				Ring->SetColorOverride(FLinearColor(FCString::Atof(*Args[2]), FCString::Atof(*Args[3]), FCString::Atof(*Args[4]), 1.f));
			}
		}));
}
#endif
