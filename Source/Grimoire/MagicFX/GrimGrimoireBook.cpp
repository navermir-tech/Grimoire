#include "MagicFX/GrimGrimoireBook.h"
#include "MagicFX/GrimBookSigils.h"
#include "MagicFX/GrimGrimoireLooks.h"
#include "MagicFX/GrimMagicFXMath.h"
#include "MagicFX/GrimMagicFXStatics.h"
#include "MagicFX/GrimMagicFXTags.h"
#include "Appearance/GrimAppearanceSettings.h"
#include "AbilitySystemComponent.h"
#include "AbilitySystemGlobals.h"
#include "AnimationRuntime.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	// 책 크기(cm). 한쪽 면 너비 14 · 높이 20 — 손바닥 위에 올라가는 작은 책.
	constexpr float HalfWidth = 14.f;
	constexpr float PageHeight = 20.f;
	constexpr float PagesTop = 2.1f;         // 펼친 책 메시의 책장 윗면(art/characters/props/make_grimoire.py 의 PAGES_TOP)
	constexpr float SheetThickness = 0.12f;  // 그 위에 얹는 낱장

	// 닫힌 책 기준에서 본 펼친 책의 축: 책 위쪽 +X → +Z, 펼친 면 +Z → 책배 쪽 +X
	const FQuat OpenInClosed = FRotationMatrix::MakeFromXZ(FVector::UpVector, FVector::ForwardVector).ToQuat();

	TAutoConsoleVariable<int32> CVarBookStow(TEXT("Grim.Book.Stow"), -1, TEXT("그리모리 거두기를 고정한다(촬영 · 확인용): -1 = 규칙대로, 0 = 늘 띄움, 1 = 늘 허리"), ECVF_Cheat);

	UStaticMeshComponent* MakeBox(AActor* Owner, const TCHAR* Name, USceneComponent* Parent, UStaticMesh* Cube, const FVector& Location, const FVector& SizeCm)
	{
		UStaticMeshComponent* Box = Owner->CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Box->SetupAttachment(Parent);
		Box->SetStaticMesh(Cube);
		Box->SetRelativeLocation(Location);
		Box->SetRelativeScale3D(SizeCm / 100.f); // 엔진 기본 Cube 는 100cm.
		Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Box->SetGenerateOverlapEvents(false);
		Box->SetCastShadow(false);
		Box->bReceivesDecals = false;
		return Box;
	}

	UMaterialInstanceDynamic* MakeBookMaterial(UStaticMeshComponent* Mesh, UMaterialInterface* Base, const FLinearColor& Color, const FLinearColor& Emissive, float Glow)
	{
		UMaterialInstanceDynamic* Material = Base ? Mesh->CreateDynamicMaterialInstance(0, Base) : nullptr;
		if (Material)
		{
			Material->SetVectorParameterValue(TEXT("Color"), Color);
			Material->SetVectorParameterValue(TEXT("EmissiveColor"), Emissive);
			Material->SetScalarParameterValue(TEXT("Glow"), Glow);
		}
		return Material;
	}
}

AGrimGrimoireBook::AGrimGrimoireBook()
{
	PrimaryActorTick.bCanEverTick = true;
	// 손 뼈가 이번 프레임 자세로 움직인 뒤에 따라간다.
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;

	bReplicates = true;
	// 부착 정보(AttachmentReplication)는 움직임 복제가 켜져 있어야 클라이언트로 간다(완드와 같음).
	SetReplicatingMovement(true);
	bNetUseOwnerRelevancy = true;
	SetCanBeDamaged(false);

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;

	FloatPivot = CreateDefaultSubobject<USceneComponent>(TEXT("FloatPivot"));
	FloatPivot->SetupAttachment(Root);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeFinder(TEXT("/Engine/BasicShapes/Cube.Cube"));
	UStaticMesh* Cube = CubeFinder.Succeeded() ? CubeFinder.Object : nullptr;

	// 펼친 책 메시 + 그 위 낱장 둘(빛나는 면). 책등은 X 축(Y = 0).
	OpenBook = MakeBox(this, TEXT("OpenBook"), FloatPivot, nullptr, FVector::ZeroVector, FVector(100.f));
	ClosedBook = MakeBox(this, TEXT("ClosedBook"), Root, nullptr, FVector::ZeroVector, FVector(100.f));
	Hanger = MakeBox(this, TEXT("Hanger"), Root, nullptr, FVector::ZeroVector, FVector(100.f));
	for (UStaticMeshComponent* Part : { OpenBook.Get(), ClosedBook.Get(), Hanger.Get() })
	{
		Part->SetCastShadow(true);
	}
	const FVector SheetSize(PageHeight - 1.8f, HalfWidth - 1.2f, SheetThickness);
	PagesLeft = MakeBox(this, TEXT("PagesLeft"), FloatPivot, Cube, FVector(0.f, -HalfWidth * 0.5f + 0.4f, PagesTop), SheetSize);
	PagesRight = MakeBox(this, TEXT("PagesRight"), FloatPivot, Cube, FVector(0.f, HalfWidth * 0.5f - 0.4f, PagesTop), SheetSize);

	// 넘기는 판: 책등에 붙은 축을 돌려 오른쪽 면에서 왼쪽 면으로 넘긴다.
	FlipPivot = CreateDefaultSubobject<USceneComponent>(TEXT("FlipPivot"));
	FlipPivot->SetupAttachment(FloatPivot);
	FlipPivot->SetRelativeLocation(FVector(0.f, 0.f, PagesTop + 0.15f));
	FlipPageMesh = MakeBox(this, TEXT("FlipPage"), FlipPivot, Cube, FVector(0.f, HalfWidth * 0.5f - 0.4f, 0.f), FVector(PageHeight - 1.8f, HalfWidth - 1.2f, 0.1f));

	// 속성 문양 조각(R21): 왼쪽 면 위에 한 벌, 넘기는 판 뒷면에 한 벌. 모양 · 자리는 시전 때 정한다(UGrimBookSigilSettings).
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderFinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> ConeFinder(TEXT("/Engine/BasicShapes/Cone.Cone"));
	SigilCubeMesh = Cube;
	SigilDiscMesh = CylinderFinder.Succeeded() ? CylinderFinder.Object.Get() : Cube;
	SigilTriangleMesh = ConeFinder.Succeeded() ? ConeFinder.Object.Get() : Cube;
	for (int32 Index = 0; Index < GrimBookSigilMath::MaxPieces; ++Index)
	{
		for (const bool bFlipSide : { false, true })
		{
			UStaticMeshComponent* Piece = MakeBox(this, *FString::Printf(TEXT("Sigil%s%d"), bFlipSide ? TEXT("Flip") : TEXT("Left"), Index),
				bFlipSide ? FlipPivot.Get() : FloatPivot.Get(), Cube, FVector::ZeroVector, FVector(1.f));
			Piece->SetVisibility(false);
			(bFlipSide ? SigilFlipPieces : SigilLeftPieces).Add(Piece);
		}
	}

	GlowLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("GlowLight"));
	GlowLight->SetupAttachment(FloatPivot);
	GlowLight->SetRelativeLocation(FVector(0.f, 0.f, 6.f));
	GlowLight->SetCastShadows(false);
	GlowLight->SetIntensityUnits(ELightUnits::Unitless);
	GlowLight->SetAttenuationRadius(90.f);
	GlowLight->SetIntensity(IdleLightIntensity);
	GlowLight->SetLightColor(IdleGlowColor);
}

void AGrimGrimoireBook::BeginPlay()
{
	Super::BeginPlay();

	UMaterialInterface* Base = UGrimMagicFXStatics::GetBookMaterial();
	ApplyLook();
	PagesMaterial = MakeBookMaterial(PagesLeft, Base, PageColor, IdleGlowColor, IdleGlow);
	if (PagesMaterial)
	{
		PagesRight->SetMaterial(0, PagesMaterial);
	}
	FlipPageMaterial = MakeBookMaterial(FlipPageMesh, Base, PageColor, IdleGlowColor, IdleGlow);
	for (UStaticMeshComponent* Piece : SigilLeftPieces)
	{
		SigilLeftMaterials.Add(MakeBookMaterial(Piece, Base, FLinearColor::White, FLinearColor::White, 0.f));
	}
	for (UStaticMeshComponent* Piece : SigilFlipPieces)
	{
		SigilFlipMaterials.Add(MakeBookMaterial(Piece, Base, FLinearColor::White, FLinearColor::White, 0.f));
	}

	// 시작 위상을 책마다 달리해 두 사람의 책이 똑같이 오르내리지 않게 한다.
	LocalTime = FMath::FRandRange(0.f, Float.BobPeriod);
}

void AGrimGrimoireBook::SetOrigin(FName InOrigin)
{
	Origin = InOrigin;
	ApplyLook();
}

void AGrimGrimoireBook::ApplyLook()
{
	const FGrimGrimoireLookRow* Look = GrimGrimoireLooks::Find(Origin);
	if (!Look)
	{
		UE_LOG(LogTemp, Error, TEXT("그리모리 표에 %s 가 없다"), *Origin.ToString());
		return;
	}
	OpenBook->SetStaticMesh(Look->OpenMesh.LoadSynchronous());
	ClosedBook->SetStaticMesh(Look->ClosedMesh.LoadSynchronous());
	Hanger->SetStaticMesh(Look->HangerMesh.LoadSynchronous());
	BeltBone = Look->Bone;
	BeltInMesh = FTransform(Look->Rotation, Look->Offset);
	BeltOffsetB = Look->OffsetB;
}

USkeletalMeshComponent* AGrimGrimoireBook::GetOwnerMesh() const
{
	return Cast<USkeletalMeshComponent>(Root ? Root->GetAttachParent() : nullptr);
}

FName AGrimGrimoireBook::GetFloatAttachName(const USkeletalMeshComponent* Mesh) const
{
	if (Mesh && !FloatSocketName.IsNone() && Mesh->DoesSocketExist(FloatSocketName))
	{
		return FloatSocketName;
	}
	return FloatBoneName;
}

void AGrimGrimoireBook::AttachToCharacterMesh(USkeletalMeshComponent* Mesh)
{
	if (!Mesh)
	{
		return;
	}
	// Snap: 루트를 손에 그대로 붙인다. 손바닥 위 높이 · 흔들림은 FloatPivot 이 틱에서 맡는다.
	AttachToComponent(Mesh, FAttachmentTransformRules::SnapToTargetNotIncludingScale, GetFloatAttachName(Mesh));
}

void AGrimGrimoireBook::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	LocalTime += DeltaSeconds;
	TickStow(DeltaSeconds);
	TickFlip(DeltaSeconds);
	TickPlacement();
}

// ---- 넘김 ----

void AGrimGrimoireBook::FlipPage(FLinearColor Color)
{
	QueueFlip(Color, FlipDuration);
}

void AGrimGrimoireBook::FlipPageForSpell(FLinearColor Color, FGameplayTag Element, float FlipDurationOverride)
{
	const UGrimBookSigilSettings* Sigils = UGrimBookSigilSettings::Get();
	PendingFlipSigil = GrimBookSigilMath::FindSigilIndex(Sigils->Sigils, Element.GetTagName(), Sigils->FallbackElement);
	QueueFlip(Color, FlipDurationOverride > 0.f ? FlipDurationOverride : FlipDuration);
}

void AGrimGrimoireBook::QueueFlip(const FLinearColor& Color, float Duration)
{
	NotifyCombatActivity();
	FlipColor = Color;
	if (bFlipping)
	{
		// 앞으로 넘기기만 쌓는다(촤르륵 중이면 그 뒤에).
		QueuedFlips = FMath::Clamp(FMath::Max(QueuedFlips, 0) + 1, 0, MaxQueuedFlips);
		QueuedFlipDuration = Duration;
		return;
	}
	QueuedFlips = 1;
	QueuedFlipDuration = Duration;
	StartNextFlip();
}

void AGrimGrimoireBook::FlipTo(int32 SlotIndex, FLinearColor Color)
{
	if (CurrentSlot == INDEX_NONE)
	{
		CurrentSlot = SlotIndex;
		return;
	}
	const int32 Count = GrimMagicFXMath::CalcFlipToPageCount(CurrentSlot, SlotIndex, PagesPerSpellSlot, MaxFlipToPages);
	CurrentSlot = SlotIndex;
	if (Count == 0)
	{
		return;
	}
	// 세트 바꾸기의 촤르륵 장에는 문양을 싣지 않는다(펼친 면은 마지막 시전의 문양 그대로).
	PendingFlipSigil = INDEX_NONE;
	FlipColor = Color;
	QueuedFlips = Count;
	QueuedFlipDuration = GrimMagicFXMath::CalcRapidFlipDuration(Count, FlipToDuration, 0.04f, FlipDuration);
	if (!bFlipping)
	{
		StartNextFlip();
	}
}

void AGrimGrimoireBook::BeginChannelFlip(FLinearColor Color)
{
	NotifyCombatActivity();
	FlipColor = Color;
	bChannelFlip = true;
	// 첫 장은 시전 큐(GC_Spell_Cast)가 넘긴다 — 다음 장부터 FlipRate 로.
	ChannelFlipTimer = GrimMagicFXMath::CalcChannelFlipInterval(FlipRate);
}

void AGrimGrimoireBook::EndChannelFlip()
{
	bChannelFlip = false;
}

void AGrimGrimoireBook::NotifyCombatActivity()
{
	if (const UWorld* World = GetWorld())
	{
		LastCombatTime = World->GetTimeSeconds();
	}
}

void AGrimGrimoireBook::StartNextFlip()
{
	if (QueuedFlips == 0)
	{
		return;
	}
	const int32 Direction = QueuedFlips > 0 ? 1 : -1;
	QueuedFlips -= Direction;
	CurrentFlipDirection = Direction;
	CurrentFlipDuration = QueuedFlipDuration;
	FlipElapsed = 0.f;
	SinceGlowStart = 0.f;
	bFlipping = true;
	FlipPivot->SetRelativeRotation(GrimMagicFXMath::CalcFlipPageRotation(0.f, Direction));

	// 앞으로 넘기는 장의 뒷면에 문양 — 다 넘기면 왼쪽 면에 남는다.
	CurrentFlipSigil = Direction > 0 ? PendingFlipSigil : INDEX_NONE;
	CurrentFlipColor = FlipColor;
	ApplySigil(true, CurrentFlipSigil);
}

void AGrimGrimoireBook::ApplySigil(bool bFlipSide, int32 SigilIndex)
{
	const TArray<TObjectPtr<UStaticMeshComponent>>& Pieces = bFlipSide ? SigilFlipPieces : SigilLeftPieces;
	const TArray<TObjectPtr<UMaterialInstanceDynamic>>& Materials = bFlipSide ? SigilFlipMaterials : SigilLeftMaterials;
	const UGrimBookSigilSettings* Settings = UGrimBookSigilSettings::Get();
	const FGrimBookSigil* Sigil = Settings->Sigils.IsValidIndex(SigilIndex) ? &Settings->Sigils[SigilIndex] : nullptr;

	// 왼쪽 면 가운데. 다 넘긴 판(두께 0.2)이 그 위에 눕는 높이보다 살짝 위 — 넘긴 판 뒷면의 문양과 같은 자리.
	const FTransform LeftFace(FQuat::Identity, FVector(0.f, -HalfWidth * 0.5f, PagesTop + 0.27f));
	const FTransform Landed(GrimMagicFXMath::CalcFlipPageRotation(1.f, 1), FlipPivot->GetRelativeLocation());

	for (int32 Index = 0; Index < Pieces.Num(); ++Index)
	{
		UStaticMeshComponent* Component = Pieces[Index];
		if (!Component)
		{
			continue;
		}
		if (!Sigil || !Sigil->Pieces.IsValidIndex(Index))
		{
			Component->SetVisibility(false);
			continue;
		}
		const FGrimSigilPiece& Piece = Sigil->Pieces[Index];
		UStaticMesh* Mesh = Piece.Shape == EGrimSigilShape::Disc ? SigilDiscMesh.Get() : (Piece.Shape == EGrimSigilShape::Triangle ? SigilTriangleMesh.Get() : SigilCubeMesh.Get());
		if (Component->GetStaticMesh() != Mesh)
		{
			Component->SetStaticMesh(Mesh);
			if (Materials.IsValidIndex(Index) && Materials[Index])
			{
				Component->SetMaterial(0, Materials[Index]);
			}
		}
		FTransform OnPage = GrimBookSigilMath::MakePieceTransform(Piece, Settings->PieceThickness);
		// 겹치는 조각끼리 깜빡이지 않게 조금씩 띄운다.
		OnPage.AddToTranslation(FVector(0.f, 0.f, 0.01f * Index));
		const FTransform OnLeft = OnPage * LeftFace;
		Component->SetRelativeTransform(bFlipSide ? OnLeft * Landed.Inverse() : OnLeft);
		Component->SetVisibility(true);
	}
}

void AGrimGrimoireBook::TickFlip(float DeltaSeconds)
{
	SinceGlowStart += DeltaSeconds;

	if (bChannelFlip)
	{
		const float Interval = GrimMagicFXMath::CalcChannelFlipInterval(FlipRate);
		if (Interval > 0.f)
		{
			ChannelFlipTimer -= DeltaSeconds;
			if (ChannelFlipTimer <= 0.f)
			{
				ChannelFlipTimer += Interval;
				FlipPage(FlipColor);
			}
		}
	}

	if (bFlipping)
	{
		FlipElapsed += DeltaSeconds;
		const float Progress = GrimMagicFXMath::CalcFlipProgress(FlipElapsed, CurrentFlipDuration);
		FlipPivot->SetRelativeRotation(GrimMagicFXMath::CalcFlipPageRotation(Progress, CurrentFlipDirection));
		if (FlipElapsed >= CurrentFlipDuration)
		{
			// 다 넘긴 판은 오른쪽 면으로 돌아가 다음 장이 된다(두 면이 같은 모양이라 티가 나지 않는다).
			// 판 뒷면의 문양은 같은 자리의 왼쪽 면 문양이 이어받는다.
			bFlipping = false;
			FlipPivot->SetRelativeRotation(FQuat::Identity);
			if (CurrentFlipSigil != INDEX_NONE)
			{
				LeftSigilIndex = CurrentFlipSigil;
				LeftSigilColor = CurrentFlipColor;
				ApplySigil(false, LeftSigilIndex);
			}
			CurrentFlipSigil = INDEX_NONE;
			ApplySigil(true, INDEX_NONE);
			StartNextFlip();
		}
	}

	const float Glow = GrimMagicFXMath::CalcFlipGlow(SinceGlowStart, FlipGlowDuration, FlipGlowPeak);
	ApplyGlow(Glow, FlipColor);
}

void AGrimGrimoireBook::ApplyGlow(float Glow, const FLinearColor& Color)
{
	const float Strength = FlipGlowPeak > 0.f ? FMath::Clamp(Glow / FlipGlowPeak, 0.f, 1.f) : 0.f;
	const FLinearColor Emissive = FMath::Lerp(IdleGlowColor, Color, Strength);
	if (FlipPageMaterial)
	{
		FlipPageMaterial->SetVectorParameterValue(TEXT("EmissiveColor"), Emissive);
		FlipPageMaterial->SetScalarParameterValue(TEXT("Glow"), IdleGlow + Glow);
	}
	const float Visible = 1.f - StowAlpha;
	GlowLight->SetLightColor(Emissive);
	GlowLight->SetIntensity((IdleLightIntensity + FlipLightIntensity * Strength) * Visible);

	// 문양: 그 마법 이펙트 색으로 번쩍였다가 은은하게 남는다.
	const UGrimBookSigilSettings* Sigils = UGrimBookSigilSettings::Get();
	const float SigilGlow = Sigils->IdleGlow + Glow * Sigils->FlashGlowScale;
	for (UMaterialInstanceDynamic* Material : SigilFlipMaterials)
	{
		if (Material)
		{
			Material->SetVectorParameterValue(TEXT("Color"), CurrentFlipColor);
			Material->SetVectorParameterValue(TEXT("EmissiveColor"), CurrentFlipColor);
			Material->SetScalarParameterValue(TEXT("Glow"), SigilGlow);
		}
	}
	for (UMaterialInstanceDynamic* Material : SigilLeftMaterials)
	{
		if (Material)
		{
			Material->SetVectorParameterValue(TEXT("Color"), LeftSigilColor);
			Material->SetVectorParameterValue(TEXT("EmissiveColor"), LeftSigilColor);
			Material->SetScalarParameterValue(TEXT("Glow"), SigilGlow);
		}
	}
}

// ---- 거두기 (Q25) ----

FGrimGrimoireStowQuery AGrimGrimoireBook::GatherStowQuery() const
{
	FGrimGrimoireStowQuery Query;
	Query.MountedCombatHoldSeconds = MountedCombatHoldSeconds;

	const APawn* Pawn = Cast<APawn>(GetOwner());
	if (!Pawn)
	{
		Pawn = Cast<APawn>(GetAttachParentActor());
	}
	if (!Pawn)
	{
		// 든 사람이 없다 — 펼칠 일이 없으니 거둔 모양으로.
		Query.bHasWand = false;
		return Query;
	}

	Query.bHasWand = UGrimMagicFXStatics::FindWand(Pawn) != nullptr;

	if (const UAbilitySystemComponent* ASC = UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(Pawn))
	{
		Query.bSwimming = ASC->HasMatchingGameplayTag(GrimMagicFXTags::State_Swimming);
		Query.bBuildMode = ASC->HasMatchingGameplayTag(GrimMagicFXTags::State_BuildMode);
		Query.bCarrying = ASC->HasMatchingGameplayTag(GrimMagicFXTags::State_Carrying);
		Query.bMounted = ASC->HasMatchingGameplayTag(GrimMagicFXTags::State_Mounted);
		Query.bAiming = ASC->HasMatchingGameplayTag(GrimMagicFXTags::State_Aiming);
	}
	if (const ACharacter* Character = Cast<ACharacter>(Pawn))
	{
		if (const UCharacterMovementComponent* Movement = Character->GetCharacterMovement())
		{
			Query.bSwimming |= Movement->IsSwimming();
		}
	}
	if (const UWorld* World = GetWorld())
	{
		Query.SecondsSinceCombat = static_cast<float>(World->GetTimeSeconds() - LastCombatTime);
	}
	return Query;
}

void AGrimGrimoireBook::TickStow(float DeltaSeconds)
{
	const int32 Forced = CVarBookStow.GetValueOnGameThread();
	const bool bStow = Forced >= 0 ? Forced > 0 : GrimMagicFXMath::ShouldStowGrimoire(GatherStowQuery());
	StowAlpha = GrimMagicFXMath::StepStowAlpha(StowAlpha, bStow, DeltaSeconds, StowBlendTime);
}

FTransform AGrimGrimoireBook::CalcBeltTransform(const USkeletalMeshComponent* Mesh) const
{
	const USkeletalMesh* Asset = Mesh->GetSkeletalMeshAsset();
	const int32 BoneIndex = Asset ? Asset->GetRefSkeleton().FindBoneIndex(BeltBone) : INDEX_NONE;
	if (BoneIndex == INDEX_NONE)
	{
		return BeltInMesh * Mesh->GetComponentTransform();
	}
	// 기준 자세에서 잰 자리를 뼈에 실어 지금 자세로 — 옷의 소품(AppearancePieces.csv)과 같은 방식
	const FTransform BoneRef = FAnimationRuntime::GetComponentSpaceTransformRefPose(Asset->GetRefSkeleton(), BoneIndex);
	FTransform Desired = BeltInMesh;
	const TArray<TSoftObjectPtr<USkeletalMesh>>& Bodies = UGrimAppearanceSettings::Get()->BodyMeshes;
	if (Bodies.IsValidIndex(1) && Bodies[1].Get() == Asset)
	{
		Desired.SetLocation(BeltOffsetB);
	}
	Desired.AddToTranslation(BoneRef.GetLocation());
	return Desired.GetRelativeTransform(BoneRef) * Mesh->GetSocketTransform(BeltBone);
}

void AGrimGrimoireBook::TickPlacement()
{
	const bool bClosed = IsClosed();
	if (OpenBook->bHiddenInGame != bClosed || ClosedBook->bHiddenInGame == bClosed)
	{
		FloatPivot->SetHiddenInGame(bClosed, true);
		ClosedBook->SetHiddenInGame(!bClosed);
	}

	const FVector Bob = GrimMagicFXMath::CalcBookBobOffset(LocalTime, Float);
	const FQuat Tilt = GrimMagicFXMath::CalcBookBobTilt(LocalTime, Float).Quaternion();

	USkeletalMeshComponent* Mesh = GetOwnerMesh();
	const AActor* OwnerActor = GetAttachParentActor();
	if (!Mesh || !OwnerActor)
	{
		// 아직 붙지 않았다(클라이언트에서 부착 복제 전) — 제자리에서 흔들리기만.
		FloatPivot->SetRelativeLocationAndRotation(Bob, Tilt);
		return;
	}

	const FQuat BodyYaw = FRotator(0.f, OwnerActor->GetActorRotation().Yaw, 0.f).Quaternion();

	// 손 위: GrimoireFloat 소켓이 있으면 그 자세, 없으면 hand_l 위 FloatHeight 에 몸 방향으로 수평.
	FTransform FloatTransform;
	if (!FloatSocketName.IsNone() && Mesh->DoesSocketExist(FloatSocketName))
	{
		FloatTransform = Mesh->GetSocketTransform(FloatSocketName);
		FloatTransform.SetRotation(FloatTransform.GetRotation() * Tilt);
		FloatTransform.AddToTranslation(FloatTransform.GetRotation().RotateVector(Bob));
	}
	else
	{
		const FVector Hand = Mesh->GetSocketLocation(FloatBoneName);
		const FQuat Rotation = BodyYaw * FRotator(FloatPitch, 0.f, 0.f).Quaternion() * Tilt;
		FloatTransform = FTransform(Rotation, Hand + FVector(0.f, 0.f, FloatHeight) + Bob);
	}

	// 허리춤: 걸이는 늘 거기 있고, 책은 손과 허리 사이를 오간다(절반에서 펼친 책 → 닫힌 책).
	const FTransform BeltTransform = CalcBeltTransform(Mesh);
	Hanger->SetWorldTransform(BeltTransform);

	const FVector ClosedCenter = ClosedBook->GetStaticMesh() ? ClosedBook->GetStaticMesh()->GetBounds().Origin : FVector::ZeroVector;
	const float Blend = FMath::SmoothStep(0.f, 1.f, StowAlpha);
	const FVector Location = FMath::Lerp(FloatTransform.GetLocation(), BeltTransform.TransformPosition(ClosedCenter), Blend);
	const FQuat Rotation = FQuat::Slerp(FloatTransform.GetRotation(), BeltTransform.GetRotation() * OpenInClosed, Blend);
	if (IsClosed())
	{
		const FQuat ClosedRotation = Rotation * OpenInClosed.Inverse();
		const FVector Scale = BeltTransform.GetScale3D();
		ClosedBook->SetWorldTransform(FTransform(ClosedRotation, Location - ClosedRotation.RotateVector(ClosedCenter * Scale), Scale));
	}
	else
	{
		FloatPivot->SetWorldLocationAndRotation(Location, Rotation);
		FloatPivot->SetWorldScale3D(FVector(1.f, 1.f - Blend, 1.f)); // 책등 쪽으로 접히며 간다
	}
}
