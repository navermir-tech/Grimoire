#include "Creatures/Boss/GrimBossCreature.h"
#include "Creatures/Boss/GrimBossAIController.h"
#include "Creatures/Boss/GrimBossBarWidget.h"
#include "Creatures/Boss/GrimBossEffects.h"
#include "Creatures/Boss/GrimBossSettings.h"
#include "Creatures/Boss/GrimBossWeakSpot.h"
#include "Creatures/GrimCreatureMath.h"
#include "Creatures/GrimCreatureSettings.h"
#include "Creatures/GrimCreatureSpecies.h"
#include "Core/GrimThreatRing.h"
#include "Magic/GrimMagicTags.h"
#include "Magic/GrimSpellAbility.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "AbilitySystemComponent.h"
#include "GameplayEffectExtension.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerState.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

namespace GrimBossCreatureLocal
{
	const FName SleepAnim(TEXT("sleep"));
	const FName WakeAnim(TEXT("wake"));
	const FName TiredAnim(TEXT("tired"));
	const FName IdleAnim(TEXT("idle"));
	const FName WalkAnim(TEXT("walk"));
	const FName RunAnim(TEXT("run"));
	const FName ColorParameter(TEXT("Color"));
	const FName GlowParameter(TEXT("Glow"));
	const FName OpacityParameter(TEXT("Opacity"));

	/** 기본 도형 원기둥(지름 · 높이 100 cm, 가운데 기준)을 두 점 사이 막대로 */
	void PlaceRod(UStaticMeshComponent* Mesh, const FVector& From, const FVector& To, float Diameter)
	{
		const FVector Delta = To - From;
		const float Length = Delta.Size();
		if (Length < 1.f)
		{
			Mesh->SetHiddenInGame(true);
			return;
		}
		Mesh->SetWorldLocationAndRotation((From + To) * 0.5f, FRotationMatrix::MakeFromZ(Delta / Length).Rotator());
		Mesh->SetWorldScale3D(FVector(Diameter / 100.f, Diameter / 100.f, Length / 100.f));
		Mesh->SetHiddenInGame(false);
	}

	/** 땅에 놓인 납작한 원판(고리 · 기둥) */
	void PlaceDisc(UStaticMeshComponent* Mesh, const FVector& Center, float Diameter, float Height)
	{
		Mesh->SetWorldLocationAndRotation(Center + FVector(0.f, 0.f, Height * 0.5f), FRotator::ZeroRotator);
		Mesh->SetWorldScale3D(FVector(Diameter / 100.f, Diameter / 100.f, FMath::Max(0.01f, Height / 100.f)));
		Mesh->SetHiddenInGame(false);
	}
}

AGrimBossCreature::AGrimBossCreature(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	AIControllerClass = AGrimBossAIController::StaticClass();

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	UStaticMesh* CylinderMesh = Cylinder.Succeeded() ? Cylinder.Object.Get() : nullptr;
	auto MakeFX = [this, CylinderMesh](const TCHAR* Name)
	{
		UStaticMeshComponent* FX = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		FX->SetupAttachment(GetCapsuleComponent());
		FX->SetUsingAbsoluteLocation(true);
		FX->SetUsingAbsoluteRotation(true);
		FX->SetUsingAbsoluteScale(true);
		FX->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		FX->SetGenerateOverlapEvents(false);
		FX->SetCanEverAffectNavigation(false);
		FX->SetCastShadow(false);
		FX->SetHiddenInGame(true);
		if (CylinderMesh)
		{
			FX->SetStaticMesh(CylinderMesh);
		}
		return FX;
	};
	BeamMesh = MakeFX(TEXT("BeamMesh"));
	StompPillar = MakeFX(TEXT("StompPillar"));
	TelegraphMesh = MakeFX(TEXT("TelegraphMesh"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane.Plane"));
	if (Plane.Succeeded())
	{
		TelegraphMesh->SetStaticMesh(Plane.Object.Get());
	}
	// 반투명 예고가 다른 반투명(빛줄기 · 볼트)보다 먼저 그려져 그 밑에 깔리게
	TelegraphMesh->SetTranslucentSortPriority(-1);
}

AGrimBossCreature* AGrimBossCreature::SpawnBoss(UWorld* World, FName InBossId, const FVector& FootLocation, float Yaw)
{
	if (!World || World->GetNetMode() == NM_Client)
	{
		return nullptr;
	}
	const FGrimBossRow* Row = UGrimBossSettings::Get()->FindBoss(InBossId);
	if (!Row)
	{
		UE_LOG(LogGrimBoss, Warning, TEXT("보스 표에 %s 이 없다"), *InBossId.ToString());
		return nullptr;
	}
	UGrimCreatureSpecies* BossSpecies = UGrimCreatureSettings::Get()->FindSpecies(Row->Species);
	if (!BossSpecies)
	{
		UE_LOG(LogGrimBoss, Warning, TEXT("보스 %s 의 종 %s 이 생물 설정에 없다"), *InBossId.ToString(), *Row->Species.ToString());
		return nullptr;
	}
	FGrimCreatureInstance BossInstance = GrimCreatureMath::RollInstance(*BossSpecies, FMath::Rand() + 1, UGrimCreatureSettings::Get()->Roll);
	// 보스는 한 마리 — 크기 · 힘을 굴리지 않는다(어깨 2.8 m, Q419)
	BossInstance.SizeScale = 1.f;
	BossInstance.StatScale = 1.f;
	BossInstance.bGiant = false;
	const FTransform Transform(FRotator(0.f, Yaw, 0.f), FootLocation + FVector(0.f, 0.f, BossSpecies->CapsuleHalfHeight + 2.f));
	AGrimBossCreature* Boss = World->SpawnActorDeferred<AGrimBossCreature>(AGrimBossCreature::StaticClass(), Transform, nullptr, nullptr,
		ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
	if (!Boss)
	{
		return nullptr;
	}
	Boss->BossId = InBossId;
	Boss->Home = FootLocation;
	Boss->HomeYaw = Yaw;
	Boss->InitCreature(BossSpecies, BossInstance, 1.f, nullptr, 0);
	Boss->FinishSpawning(Transform);
	UE_LOG(LogGrimBoss, Display, TEXT("[Server] 보스 %s 놓음 (%.0f, %.0f, %.0f)"), *InBossId.ToString(), FootLocation.X, FootLocation.Y, FootLocation.Z);
	return Boss;
}

void AGrimBossCreature::BeginPlay()
{
	Super::BeginPlay();
	if (HasAuthority())
	{
		if (Home.IsZero())
		{
			Home = GetActorLocation() - FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
			HomeYaw = GetActorRotation().Yaw;
		}
		if (UAbilitySystemComponent* ASC = GetAbilitySystemComponent())
		{
			BossHealthHandle = ASC->GetGameplayAttributeValueChangeDelegate(UGrimVitalAttributeSet::GetHealthAttribute()).AddUObject(this, &AGrimBossCreature::HandleBossHealthChanged);
		}
		OnCreatureDiedNative.AddUObject(this, &AGrimBossCreature::HandleDied);
		if (const FGrimBossRow* Row = GetRow())
		{
			SetBossMaxHealth(Row->BaseHealth);
			if (UCharacterMovementComponent* Move = GetCharacterMovement())
			{
				Move->MaxWalkSpeed = Row->WalkSpeed;
			}
		}
		SetSleepImmune(true);
		SetPhase(EGrimBossPhase::Asleep);

		FActorSpawnParameters Params;
		Params.Owner = this;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (AGrimBossWeakSpot* Spot = GetWorld()->SpawnActor<AGrimBossWeakSpot>(AGrimBossWeakSpot::StaticClass(), GetHornLocation(), FRotator::ZeroRotator, Params))
		{
			Spot->InitWeakSpot(this, GetRow() ? GetRow()->HornRadius : 55.f);
			WeakSpot = Spot;
		}
	}
	if (GetNetMode() != NM_DedicatedServer)
	{
		if (const FGrimBossRow* Row = GetRow())
		{
			for (const FName Name : { GrimBossCreatureLocal::SleepAnim, GrimBossCreatureLocal::WakeAnim, GrimBossCreatureLocal::TiredAnim,
				GrimBossCreatureLocal::IdleAnim, GrimBossCreatureLocal::WalkAnim, GrimBossCreatureLocal::RunAnim })
			{
				LoadAnim(Name);
			}
			for (const FGrimBossAttack& Attack : Row->Attacks)
			{
				LoadAnim(Attack.Anim);
				LoadAnim(Attack.LoopAnim);
			}
		}
		// 리깅 몸이 있으면 틱이 켜져 있다(생물 UpdateBehaviorTick) — 보스는 막대 · 빛 때문에 늘 켠다
		SetActorTickEnabled(true);
	}
}

void AGrimBossCreature::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (AGrimBossWeakSpot* Spot = WeakSpot.Get())
	{
		Spot->Destroy();
	}
	if (Bar)
	{
		Bar->RemoveFromParent();
		Bar = nullptr;
	}
	if (UAbilitySystemComponent* ASC = GetAbilitySystemComponent(); ASC && BossHealthHandle.IsValid())
	{
		ASC->GetGameplayAttributeValueChangeDelegate(UGrimVitalAttributeSet::GetHealthAttribute()).Remove(BossHealthHandle);
	}
	Super::EndPlay(EndPlayReason);
}

void AGrimBossCreature::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AGrimBossCreature, BossId);
	DOREPLIFETIME(AGrimBossCreature, Phase);
	DOREPLIFETIME(AGrimBossCreature, AttackIndex);
	DOREPLIFETIME(AGrimBossCreature, PhaseStartTime);
	DOREPLIFETIME(AGrimBossCreature, bEnraged);
	DOREPLIFETIME(AGrimBossCreature, AttackPoint);
}

// ───────────────────────── 조회 ─────────────────────────

const FGrimBossRow* AGrimBossCreature::GetRow() const
{
	return BossId.IsNone() ? nullptr : UGrimBossSettings::Get()->FindBoss(BossId);
}

const FGrimBossAttack* AGrimBossCreature::GetAttack() const
{
	const FGrimBossRow* Row = GetRow();
	return Row && Row->Attacks.IsValidIndex(AttackIndex) ? &Row->Attacks[AttackIndex] : nullptr;
}

float AGrimBossCreature::GetPhaseElapsed() const
{
	const UWorld* World = GetWorld();
	if (!World)
	{
		return 0.f;
	}
	const AGameStateBase* GameState = World->GetGameState();
	const double Now = GameState ? GameState->GetServerWorldTimeSeconds() : World->GetTimeSeconds();
	return FMath::Max(0.f, static_cast<float>(Now - PhaseStartTime));
}

USkeletalMeshComponent* AGrimBossCreature::FindRigBody() const
{
	if (USkeletalMeshComponent* Cached = RigCache.Get(); Cached && Cached->IsRegistered())
	{
		return Cached;
	}
	TInlineComponentArray<USkeletalMeshComponent*> Meshes(this);
	for (USkeletalMeshComponent* Candidate : Meshes)
	{
		// 생물이 만드는 리깅 몸(이름 RigBody — GrimCreature.cpp BuildRigBody)
		if (Candidate && Candidate->IsRegistered() && Candidate->GetFName() == TEXT("RigBody") && Candidate->GetSkeletalMeshAsset())
		{
			RigCache = Candidate;
			return Candidate;
		}
	}
	return nullptr;
}

FVector AGrimBossCreature::GetHornLocation() const
{
	const FGrimBossRow* Row = GetRow();
	const FName Bone = UGrimBossSettings::Get()->HornBone;
	if (USkeletalMeshComponent* Rig = FindRigBody(); Rig && Rig->GetBoneIndex(Bone) != INDEX_NONE)
	{
		return Rig->GetSocketTransform(Bone, RTS_World).TransformPosition(Row ? Row->HornBoneOffset : FVector::ZeroVector);
	}
	const FVector Offset = Row ? (Phase == EGrimBossPhase::Tired ? Row->HornTiredOffset : Row->HornOffset) : FVector(200.f, 0.f, 240.f);
	return GetActorTransform().TransformPosition(Offset);
}

// ───────────────────────── 서버 ─────────────────────────

void AGrimBossCreature::SetPhase(EGrimBossPhase NewPhase, int32 NewAttackIndex, const FVector& Point)
{
	if (!HasAuthority())
	{
		return;
	}
	const UWorld* World = GetWorld();
	const AGameStateBase* GameState = World ? World->GetGameState() : nullptr;
	Phase = NewPhase;
	AttackIndex = static_cast<int8>(NewAttackIndex);
	AttackPoint = Point;
	PhaseStartTime = static_cast<float>(GameState ? GameState->GetServerWorldTimeSeconds() : (World ? World->GetTimeSeconds() : 0.0));
	if (NewPhase == EGrimBossPhase::Asleep)
	{
		SetAIState(EGrimCreatureAIState::Sleep);
	}
	else if (NewPhase != EGrimBossPhase::Dead && !IsDead())
	{
		SetAIState(EGrimCreatureAIState::Fight);
	}
	ForceNetUpdate();
	OnRep_Phase();
	UE_LOG(LogGrimBoss, Verbose, TEXT("[Server] 보스 %s 상태 %d 공격 %d"), *BossId.ToString(), static_cast<int32>(NewPhase), NewAttackIndex);
}

void AGrimBossCreature::SetEnraged(bool bInEnraged)
{
	if (HasAuthority() && bEnraged != bInEnraged)
	{
		bEnraged = bInEnraged;
		ForceNetUpdate();
	}
}

void AGrimBossCreature::SetBossMaxHealth(float MaxHealth)
{
	UAbilitySystemComponent* ASC = GetAbilitySystemComponent();
	if (!HasAuthority() || !ASC || IsDead())
	{
		return;
	}
	const float Max = FMath::Max(1.f, MaxHealth);
	ASC->SetNumericAttributeBase(UGrimVitalAttributeSet::GetMaxHealthAttribute(), Max);
	ASC->SetNumericAttributeBase(UGrimVitalAttributeSet::GetHealthAttribute(), Max);
	// 약해짐 표지(길들이기)도 함께 푼다
	SetHealthRatioServer(1.f);
	Ledger.Reset();
}

void AGrimBossCreature::SetSleepImmune(bool bImmune)
{
	UAbilitySystemComponent* ASC = GetAbilitySystemComponent();
	if (!HasAuthority() || !ASC)
	{
		return;
	}
	if (bImmune && !SleepHandle.IsValid())
	{
		SleepHandle = ASC->ApplyGameplayEffectToSelf(GetDefault<UGrimBossSleepEffect>(), 1.f, ASC->MakeEffectContext());
	}
	else if (!bImmune && SleepHandle.IsValid())
	{
		ASC->RemoveActiveGameplayEffect(SleepHandle);
		SleepHandle.Invalidate();
	}
}

bool AGrimBossCreature::ConsumeWakeHit()
{
	const bool bHit = bWakeHit;
	bWakeHit = false;
	return bHit;
}

void AGrimBossCreature::ApplyElementalStimulus(const FGrimElementalStimulus& Stimulus, AActor* StimulusInstigator)
{
	Super::ApplyElementalStimulus(Stimulus, StimulusInstigator);
	if (HasAuthority())
	{
		HandleHit(StimulusInstigator, false);
	}
}

void AGrimBossCreature::NotifyHornHit(const FGrimElementalStimulus& Stimulus, AActor* StimulusInstigator)
{
	if (!HasAuthority())
	{
		return;
	}
	// 속성 상태(젖음 · 불탐)는 몸이 받는다 — 뿔만 맞아도 같다
	Super::ApplyElementalStimulus(Stimulus, StimulusInstigator);
	HandleHit(StimulusInstigator, true);
}

void AGrimBossCreature::HandleHit(AActor* StimulusInstigator, bool bHorn)
{
	if (IsDead() || Phase == EGrimBossPhase::Dead)
	{
		return;
	}
	UAbilitySystemComponent* SourceASC = StimulusInstigator ? UGrimSpellAbility::FindTargetASC(StimulusInstigator) : nullptr;
	if (Phase == EGrimBossPhase::Asleep)
	{
		// 잠든 동안은 피해가 없다(면역) — 사람이 친 것이면 깨어난다
		if (SourceASC && SourceASC != GetAbilitySystemComponent())
		{
			bWakeHit = true;
		}
		return;
	}
	const FGrimBossRow* Row = GetRow();
	const FGrimBossHitResult Result = Ledger.NoteHit(SourceASC, GFrameCounter, bHorn, FGrimBossMath::IsExposed(Phase), Row ? Row->WeakSpotMultiplier : 1.f);
	if (Result.Refund > 0.f)
	{
		TotalRefund += Result.Refund;
		ApplyHealthAdjust(SourceASC, Result.Refund);
	}
	if (Result.Bonus > 0.f)
	{
		TotalBonus += Result.Bonus;
		UE_LOG(LogGrimBoss, Display, TEXT("[Server] 보스 %s 약한 곳 — 더 준 피해 %.1f"), *BossId.ToString(), Result.Bonus);
		ApplyHealthAdjust(SourceASC, -Result.Bonus);
	}
}

void AGrimBossCreature::DebugHit(float Amount, AActor* By, bool bHorn, bool bNewSpell)
{
	if (!HasAuthority() || IsDead())
	{
		return;
	}
	if (bNewSpell)
	{
		Ledger.Reset(); // 시험은 한 프레임에 여러 번 친다 — 장부는 「같은 사람 · 같은 프레임 = 한 마법」으로 묶으므로
	}
	ApplyDebugDamage(Amount, FGameplayTag(), By ? UGrimSpellAbility::FindTargetASC(By) : nullptr);
	HandleHit(By, bHorn);
}

void AGrimBossCreature::ApplyHealthAdjust(UAbilitySystemComponent* SourceASC, float Delta)
{
	UAbilitySystemComponent* TargetASC = GetAbilitySystemComponent();
	if (!TargetASC || IsDead() || FMath::IsNearlyZero(Delta))
	{
		return;
	}
	UAbilitySystemComponent* Source = SourceASC ? SourceASC : TargetASC;
	FGameplayEffectSpecHandle Spec = Source->MakeOutgoingSpec(UGrimBossHealthAdjustEffect::StaticClass(), 1.f, Source->MakeEffectContext());
	if (!Spec.IsValid())
	{
		return;
	}
	Spec.Data->SetSetByCallerMagnitude(GrimMagicTags::SetByCaller_Damage, Delta);
	Source->ApplyGameplayEffectSpecToTarget(*Spec.Data.Get(), TargetASC);
}

void AGrimBossCreature::HandleBossHealthChanged(const FOnAttributeChangeData& Data)
{
	if (!HasAuthority())
	{
		return;
	}
	if (Data.GEModData && Data.NewValue < Data.OldValue)
	{
		const FGameplayEffectSpec& Spec = Data.GEModData->EffectSpec;
		if (!Cast<UGrimBossHealthAdjustEffect>(Spec.Def.Get()))
		{
			Ledger.NoteDamage(Spec.GetEffectContext().GetInstigatorAbilitySystemComponent(), Data.OldValue - Data.NewValue, GFrameCounter);
		}
	}
}

void AGrimBossCreature::HandleDied(AGrimCreature* Creature, AActor* Killer)
{
	SetPhase(EGrimBossPhase::Dead);
	if (AGrimBossWeakSpot* Spot = WeakSpot.Get())
	{
		Spot->Destroy();
	}
	UE_LOG(LogGrimBoss, Display, TEXT("[Server] 보스 %s 쓰러짐 — 쓰러뜨린 이 %s · 약한 곳으로 더 준 피해 %.1f"), *BossId.ToString(), *GetNameSafe(Killer), TotalBonus);
}

// ───────────────────────── 겉모습(각 컴퓨터) ─────────────────────────

void AGrimBossCreature::OnRep_Phase()
{
	// 같은 동작이어도 새 상태면 처음부터(지침 → 준비 → 같은 공격)
	PlayingAnim = NAME_None;
	ShowThreatRingsLocal();
}

void AGrimBossCreature::ShowThreatRingsLocal()
{
	UWorld* World = GetWorld();
	if (!World || GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	const FGrimBossAttack* Attack = (Phase == EGrimBossPhase::Attack && !IsDead()) ? GetAttack() : nullptr;
	if (!Attack)
	{
		AGrimThreatRing::ClearFrom(World, this, true);
		return;
	}
	// 방 안의 플레이어 머리 위마다(Q444 — 수호자의 큰 공격은 「피해야 함」). 집 자리는 서버만 알아 몸에서 방 지름 안으로 센다
	const FGrimBossRow* Row = GetRow();
	const float Reach = Row ? Row->ArenaRadius * 2.f : 4000.f;
	const float Left = Attack->WindupSeconds - GetPhaseElapsed();
	const AGameStateBase* GameState = World->GetGameState();
	if (!GameState || Left <= 0.05f)
	{
		return;
	}
	for (const APlayerState* State : GameState->PlayerArray)
	{
		APawn* Pawn = State ? State->GetPawn() : nullptr;
		if (Pawn && FVector::DistSquared2D(Pawn->GetActorLocation(), GetActorLocation()) <= FMath::Square(Reach))
		{
			AGrimThreatRing::Show(World, Pawn, Left, Attack->Guard, this);
		}
	}
}

UAnimSequence* AGrimBossCreature::LoadAnim(FName Name)
{
	if (Name.IsNone())
	{
		return nullptr;
	}
	if (const TObjectPtr<UAnimSequence>* Found = Anims.Find(Name))
	{
		return Found->Get();
	}
	const FGrimBossRow* Row = GetRow();
	UAnimSequence* Anim = nullptr;
	if (Row && !Row->AnimPrefix.IsEmpty())
	{
		const FString Package = Row->AnimPrefix + Name.ToString();
		const FString ObjectPath = Package + TEXT(".") + FPackageName::GetShortName(Package);
		Anim = LoadObject<UAnimSequence>(nullptr, *ObjectPath);
		if (!Anim)
		{
			UE_LOG(LogGrimBoss, Warning, TEXT("보스 동작을 못 실음 %s"), *ObjectPath);
		}
	}
	Anims.Add(Name, Anim);
	return Anim;
}

void AGrimBossCreature::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	// 생물 틱은 죽으면 꺼진다 — 그 전에 막대 · 공격 빛을 치운다
	USkeletalMeshComponent* Rig = FindRigBody();
	if (Rig)
	{
		if (HasAuthority() && TunedRig.Get() != Rig)
		{
			// 서버는 화면에 안 그려져도 뿔 뼈가 움직여야 약한 곳 공이 따라간다
			TunedRig = Rig;
			Rig->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
			Rig->bEnableUpdateRateOptimizations = false;
		}
		TickAnimation(Rig);
		TickGlow(Rig, DeltaSeconds);
	}
	TickAttackFX(DeltaSeconds);
	TickBar();
	if (IsDead())
	{
		SetActorTickEnabled(false);
	}
	else if (!IsActorTickEnabled())
	{
		SetActorTickEnabled(true);
	}
}

void AGrimBossCreature::TickAnimation(USkeletalMeshComponent* Rig)
{
	using namespace GrimBossCreatureLocal;
	if (IsDead() || Phase == EGrimBossPhase::Dead)
	{
		return; // 생물이 죽음 동작을 튼다
	}
	const FGrimBossAttack* Attack = GetAttack();
	const float Elapsed = GetPhaseElapsed();
	FName Want;
	bool bLoop = true;
	float PlayRate = 1.f;
	switch (Phase)
	{
	case EGrimBossPhase::Asleep:
		Want = SleepAnim;
		break;
	case EGrimBossPhase::Waking:
		Want = WakeAnim;
		bLoop = false;
		break;
	case EGrimBossPhase::Tired:
		Want = TiredAnim;
		break;
	case EGrimBossPhase::Attack:
		if (Attack && !Attack->LoopAnim.IsNone() && Elapsed >= Attack->WindupSeconds)
		{
			Want = Attack->LoopAnim;
		}
		else if (Attack)
		{
			Want = Attack->Anim;
			bLoop = false;
		}
		break;
	default:
	{
		const float Speed = GetVelocity().Size2D();
		const FGrimBossRow* Row = GetRow();
		const float Walk = Row ? FMath::Max(1.f, Row->WalkSpeed) : 147.f;
		if (Speed < 20.f)
		{
			Want = IdleAnim;
		}
		else if (Speed < Walk * 2.f)
		{
			Want = WalkAnim;
			PlayRate = FMath::Clamp(Speed / Walk, 0.5f, 2.f);
		}
		else
		{
			Want = RunAnim;
		}
		break;
	}
	}
	UAnimSequence* Anim = LoadAnim(Want);
	if (!Anim)
	{
		return;
	}
	const UAnimSingleNodeInstance* Single = Rig->GetSingleNodeInstance();
	const bool bPlaying = Single && Single->GetAnimationAsset() == Anim;
	if (!bPlaying || PlayingAnim != Want || PlayedPhaseStart != PhaseStartTime)
	{
		// 생물 기본 동작(모드가 바뀔 때만 튼다)이 덮었거나 상태가 새로 시작했다
		Rig->PlayAnimation(Anim, bLoop);
		if (!bLoop)
		{
			// 한 번 동작은 상태의 시각에 맞춰(두 쪽이 같은 자세)
			const float Offset = (Phase == EGrimBossPhase::Attack || Phase == EGrimBossPhase::Waking) ? Elapsed : 0.f;
			Rig->SetPosition(FMath::Min(Offset, Anim->GetPlayLength()), false);
		}
		PlayingAnim = Want;
		PlayedPhaseStart = PhaseStartTime;
	}
	Rig->SetPlayRate(PlayRate);
}

void AGrimBossCreature::TickGlow(USkeletalMeshComponent* Rig, float DeltaSeconds)
{
	const UGrimBossSettings* Settings = UGrimBossSettings::Get();
	if (GlowRig.Get() != Rig)
	{
		// 뿔 빛 재질(GlowStrength 가 있는 칸)마다 다이내믹 머티리얼 — 기본 값을 적어 두고 그 값에 곱한다(MI_Unicorn 은 그대로, Q435)
		GlowRig = Rig;
		GlowMaterials.Reset();
		GlowBaseStrength.Reset();
		GlowBaseTint.Reset();
		for (int32 Index = 0; Index < Rig->GetNumMaterials(); ++Index)
		{
			UMaterialInterface* Material = Rig->GetMaterial(Index);
			float Strength = 0.f;
			if (!Material || !Material->GetScalarParameterValue(FHashedMaterialParameterInfo(Settings->GlowStrengthParameter), Strength))
			{
				continue;
			}
			FLinearColor Tint = FLinearColor::White;
			Material->GetVectorParameterValue(FHashedMaterialParameterInfo(Settings->GlowTintParameter), Tint);
			if (UMaterialInstanceDynamic* Dynamic = Rig->CreateDynamicMaterialInstance(Index, Material))
			{
				GlowMaterials.Add(Dynamic);
				GlowBaseStrength.Add(Strength);
				GlowBaseTint.Add(Tint);
			}
		}
		if (GlowMaterials.IsEmpty())
		{
			UE_LOG(LogGrimBoss, Warning, TEXT("보스 %s: 리깅 몸 재질에 %s 이 없다 — 뿔 빛을 못 바꾼다"), *BossId.ToString(), *Settings->GlowStrengthParameter.ToString());
		}
	}
	const FGrimBossRow* Row = GetRow();
	if (!Row || GlowMaterials.IsEmpty())
	{
		return;
	}
	float Target = 1.f;
	float TiredTarget = 0.f;
	float WindupTarget = 0.f;
	const FGrimBossAttack* Attack = GetAttack();
	switch (Phase)
	{
	case EGrimBossPhase::Asleep:
		Target = Row->SleepGlowScale;
		break;
	case EGrimBossPhase::Attack:
		// 예고: 맞기 전까지 뿔이 차오르고, 예고 동안은 붉게(땅의 예고와 같은 색)
		Target = (Attack && GetPhaseElapsed() < Attack->WindupSeconds + Attack->ActiveSeconds) ? Row->WindupGlowScale : 1.f;
		WindupTarget = (Attack && GetPhaseElapsed() < Attack->WindupSeconds) ? 1.f : 0.f;
		break;
	case EGrimBossPhase::Tired:
		Target = Row->TiredGlowScale;
		TiredTarget = 1.f;
		break;
	default:
		break;
	}
	if (bEnraged && Phase != EGrimBossPhase::Asleep && Phase != EGrimBossPhase::Dead)
	{
		Target *= Row->EnragedGlowScale;
	}
	GlowScaleNow = FMath::FInterpTo(GlowScaleNow, Target, DeltaSeconds, 6.f);
	TiredBlendNow = FMath::FInterpTo(TiredBlendNow, TiredTarget, DeltaSeconds, 8.f);
	WindupBlendNow = FMath::FInterpTo(WindupBlendNow, WindupTarget, DeltaSeconds, 12.f);
	for (int32 Index = 0; Index < GlowMaterials.Num(); ++Index)
	{
		if (UMaterialInstanceDynamic* Dynamic = GlowMaterials[Index])
		{
			const FLinearColor Tint = FMath::Lerp(FLinearColor::LerpUsingHSV(GlowBaseTint[Index], Row->TiredTint, TiredBlendNow), Settings->TelegraphColor,
				WindupBlendNow * Settings->HornWindupTintBlend);
			Dynamic->SetScalarParameterValue(Settings->GlowStrengthParameter, GlowBaseStrength[Index] * GlowScaleNow);
			Dynamic->SetVectorParameterValue(Settings->GlowTintParameter, Tint);
		}
	}
}

void AGrimBossCreature::SetFXMaterial(UStaticMeshComponent* FXMesh, float Glow, float Opacity)
{
	if (!FXMesh)
	{
		return;
	}
	TObjectPtr<UMaterialInstanceDynamic>* Found = FXMaterials.Find(FXMesh);
	UMaterialInstanceDynamic* Dynamic = Found ? Found->Get() : nullptr;
	if (!Dynamic)
	{
		UMaterialInterface* Base = Cast<UMaterialInterface>(UGrimBossSettings::Get()->AttackFXMaterial.TryLoad());
		if (!Base)
		{
			return;
		}
		Dynamic = UMaterialInstanceDynamic::Create(Base, this);
		FXMesh->SetMaterial(0, Dynamic);
		FXMaterials.Add(FXMesh, Dynamic);
	}
	const FGrimBossRow* Row = GetRow();
	Dynamic->SetVectorParameterValue(GrimBossCreatureLocal::ColorParameter, Row ? Row->AttackColor : FLinearColor::White);
	Dynamic->SetScalarParameterValue(GrimBossCreatureLocal::GlowParameter, Glow);
	Dynamic->SetScalarParameterValue(GrimBossCreatureLocal::OpacityParameter, Opacity);
}

void AGrimBossCreature::PlaceTelegraph(int32 Shape, const FVector& Center, float Yaw, float HalfX, float HalfY, float HalfAngleDeg, float Progress, float Fade)
{
	const UGrimBossSettings* Settings = UGrimBossSettings::Get();
	if (!TelegraphMesh || bTelegraphMaterialMissing)
	{
		return;
	}
	TObjectPtr<UMaterialInstanceDynamic>* Found = FXMaterials.Find(TelegraphMesh);
	UMaterialInstanceDynamic* Dynamic = Found ? Found->Get() : nullptr;
	if (!Dynamic)
	{
		UMaterialInterface* Base = Cast<UMaterialInterface>(Settings->TelegraphMaterial.TryLoad());
		if (!Base)
		{
			// 재질은 Scripts/World/make_boss_telegraph.ps1 이 만든다 — 없으면 붉은 판 없이(몸짓 · 뿔 빛 · 맞는 빛만)
			UE_LOG(LogGrimBoss, Warning, TEXT("보스 예고 재질 %s 이 없다 — 붉은 바닥 예고를 그리지 않는다"), *Settings->TelegraphMaterial.ToString());
			bTelegraphMaterialMissing = true;
			TelegraphMesh->SetHiddenInGame(true);
			return;
		}
		Dynamic = UMaterialInstanceDynamic::Create(Base, this);
		TelegraphMesh->SetMaterial(0, Dynamic);
		FXMaterials.Add(TelegraphMesh, Dynamic);
	}
	const float Outline = Settings->TelegraphOutlineCm;
	// 판(100 cm)의 반 크기 — 띠는 시작점에서 앞으로 HalfX*2, 원 · 부채꼴은 가운데가 꼭짓점
	const float PX = HalfX + Outline;
	const float PY = (Shape == 1 ? HalfY : HalfX) + Outline;
	const FRotator Rotation(0.f, Yaw, 0.f);
	const FVector PlaneCenter = Shape == 1 ? Center + Rotation.Vector() * HalfX : Center;
	TelegraphMesh->SetWorldLocationAndRotation(PlaneCenter + FVector(0.f, 0.f, Settings->TelegraphLift), Rotation);
	TelegraphMesh->SetWorldScale3D(FVector(PX / 50.f, PY / 50.f, 1.f));
	TelegraphMesh->SetHiddenInGame(false);

	const float Alpha = FMath::Clamp(Fade, 0.f, 1.f);
	Dynamic->SetVectorParameterValue(TEXT("Color"), Settings->TelegraphColor);
	Dynamic->SetScalarParameterValue(TEXT("Glow"), Settings->TelegraphGlow);
	Dynamic->SetScalarParameterValue(TEXT("Shape"), static_cast<float>(Shape));
	Dynamic->SetScalarParameterValue(TEXT("PX"), PX);
	Dynamic->SetScalarParameterValue(TEXT("PY"), PY);
	Dynamic->SetScalarParameterValue(TEXT("HX"), HalfX);
	Dynamic->SetScalarParameterValue(TEXT("HY"), Shape == 1 ? HalfY : HalfX);
	Dynamic->SetScalarParameterValue(TEXT("Half"), FMath::DegreesToRadians(HalfAngleDeg));
	Dynamic->SetScalarParameterValue(TEXT("Swap"), Settings->bTelegraphSwapUV ? 1.f : 0.f);
	Dynamic->SetScalarParameterValue(TEXT("Flip"), Settings->bTelegraphFlipU ? -1.f : 1.f);
	Dynamic->SetScalarParameterValue(TEXT("Progress"), FMath::Clamp(Progress, 0.f, 1.f));
	Dynamic->SetScalarParameterValue(TEXT("EdgeCm"), Settings->TelegraphEdgeCm);
	Dynamic->SetScalarParameterValue(TEXT("OutlineCm"), Outline);
	Dynamic->SetScalarParameterValue(TEXT("FrontCm"), Settings->TelegraphFrontCm);
	Dynamic->SetScalarParameterValue(TEXT("AreaA"), Settings->TelegraphAreaOpacity * Alpha);
	Dynamic->SetScalarParameterValue(TEXT("FillA"), Settings->TelegraphFillOpacity * Alpha);
	Dynamic->SetScalarParameterValue(TEXT("EdgeA"), Settings->TelegraphEdgeOpacity * Alpha);
	Dynamic->SetScalarParameterValue(TEXT("OutlineA"), Settings->TelegraphOutlineOpacity * Alpha);
}

void AGrimBossCreature::TickAttackFX(float DeltaSeconds)
{
	using namespace GrimBossCreatureLocal;
	const FGrimBossAttack* Attack = (Phase == EGrimBossPhase::Attack && !IsDead()) ? GetAttack() : nullptr;
	const float Elapsed = GetPhaseElapsed();
	bool bBeam = false;
	bool bTelegraph = false;
	bool bPillar = false;
	if (Attack)
	{
		const float Windup = FMath::Max(0.01f, Attack->WindupSeconds);
		const float Progress = FMath::Clamp(Elapsed / Windup, 0.f, 1.f);
		const FVector Feet = GetActorLocation() - FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
		// 맞는 판정은 사람 몸 가운데까지라 그 여유(40 cm — 서버 판정과 같은 값)만큼 넓게 그린다
		const float PlayerSlack = 40.f;
		switch (Attack->Kind)
		{
		case EGrimBossAttackKind::Beam:
		{
			const bool bActive = FGrimBossMath::IsAttackActive(*Attack, Elapsed);
			if (Elapsed < Windup + Attack->ActiveSeconds)
			{
				// 땅: 빛줄기가 쓸 부채꼴 전체(뿔 아래 꼭짓점). 예고 동안 꼭짓점에서 끝까지 차오르고, 쓰는 동안은 옅게 남는다
				// 꼭짓점은 뿔의 어림 자리(표의 HornOffset)를 땅에 — 고개를 쳐드는 동작에 따라 흔들리지 않게
				const FVector Horn = GetHornLocation();
				const FGrimBossRow* Row = GetRow();
				const FVector Apex = Feet + GetActorForwardVector().GetSafeNormal2D() * (Row ? Row->HornOffset.X : 200.f);
				const float Half = FMath::Abs(Attack->Sweep) + Attack->Width;
				PlaceTelegraph(2, Apex, GetActorRotation().Yaw, Attack->Range + PlayerSlack, Attack->Range + PlayerSlack, Half, bActive ? 1.f : Progress, bActive ? 0.55f : 1.f);
				bTelegraph = true;
				if (bActive)
				{
					// 맞는 동안: 뿔에서 굵은 빛줄기(공격 빛 — 금빛)
					const float Yaw = GetActorRotation().Yaw + FGrimBossMath::BeamYawAt(*Attack, Elapsed);
					const FVector End = FVector(Horn.X, Horn.Y, Feet.Z + 30.f) + FRotator(0.f, Yaw, 0.f).Vector() * Attack->Range;
					const float MidWidth = FMath::Clamp(2.f * FMath::Tan(FMath::DegreesToRadians(Attack->Width)) * Attack->Range * 0.5f, 25.f, 50.f);
					PlaceRod(BeamMesh, Horn, End, MidWidth);
					SetFXMaterial(BeamMesh, 2.5f, 0.6f);
					bBeam = true;
				}
			}
			break;
		}
		case EGrimBossAttackKind::Charge:
			if (Elapsed < Windup)
			{
				// 땅: 달릴 띠(폭 = 서버가 맞히는 너비). 보스 앞에서 끝까지 차오른다. 방 끝에서 멈추는 것까지 줄인다
				const FVector From(Feet.X, Feet.Y, Feet.Z);
				const FVector Dir = (FVector(AttackPoint) - From).GetSafeNormal2D();
				if (!Dir.IsNearlyZero())
				{
					float Length = Attack->Range;
					if (const FGrimBossRow* Row = GetRow())
					{
						// 서버는 「몸 앞 2 m 가 방 끝을 넘으면」 멈춘다 — 그 거리까지
						const FVector Rel = From - Home;
						const float B = FVector::DotProduct(FVector(Rel.X, Rel.Y, 0.f), Dir);
						const float C = Rel.SizeSquared2D() - FMath::Square(Row->ArenaRadius);
						const float Disc = B * B - C;
						if (Disc > 0.f)
						{
							Length = FMath::Clamp(-B + FMath::Sqrt(Disc) - 200.f, 200.f, Attack->Range);
						}
					}
					const float Radius = GetCapsuleComponent()->GetScaledCapsuleRadius();
					// 서버: 몸 앞(반지름)에서 반지름 + Width 안의 사람 가운데 — 띠의 반폭은 그 + 몸 여유
					const float HalfWidth = Radius + Attack->Width + PlayerSlack * 0.5f;
					PlaceTelegraph(1, From, Dir.Rotation().Yaw, (Length + 2.f * Radius + Attack->Width) * 0.5f, HalfWidth, 0.f, Progress, 1.f);
					bTelegraph = true;
				}
			}
			break;
		case EGrimBossAttackKind::Stomp:
		{
			const FVector Center = AttackPoint;
			const float Radius = Attack->Width + PlayerSlack;
			if (Elapsed < Windup)
			{
				// 땅: 맞는 원 전체(처음부터 크기 그대로) + 가운데에서 가장자리로 차오르는 채움
				PlaceTelegraph(0, Center, 0.f, Radius, Radius, 0.f, Progress, 1.f);
				bTelegraph = true;
			}
			else if (Elapsed < Windup + 0.5f)
			{
				// 맞는 때: 원이 가득 찬 채 0.35초에 사라지고, 빛기둥이 솟으며 가늘어진다(공격 빛 — 금빛)
				const float T = (Elapsed - Windup) / 0.5f;
				if (T < 0.7f)
				{
					PlaceTelegraph(0, Center, 0.f, Radius, Radius, 0.f, 1.f, 1.f - T / 0.7f);
					bTelegraph = true;
				}
				const float Rise = FMath::Clamp(T / 0.25f, 0.f, 1.f);
				const float Diameter = Attack->Width * 2.f * FMath::Lerp(0.9f, 0.25f, FMath::Clamp(T, 0.f, 1.f));
				PlaceDisc(StompPillar, Center, Diameter, 900.f * Rise);
				SetFXMaterial(StompPillar, 2.f, 0.28f * (1.f - T));
				bPillar = true;
			}
			break;
		}
		}
	}
	if (!bBeam)
	{
		BeamMesh->SetHiddenInGame(true);
	}
	if (!bTelegraph)
	{
		TelegraphMesh->SetHiddenInGame(true);
	}
	if (!bPillar)
	{
		StompPillar->SetHiddenInGame(true);
	}
}

void AGrimBossCreature::TickBar()
{
	UWorld* World = GetWorld();
	APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	if (!PC || !PC->IsLocalController())
	{
		return;
	}
	const APawn* LocalPawn = PC->GetPawn();
	const bool bShow = LocalPawn && !IsDead() && Phase != EGrimBossPhase::Asleep && Phase != EGrimBossPhase::Dead
		&& FVector::Dist(LocalPawn->GetActorLocation(), GetActorLocation()) <= UGrimBossSettings::Get()->BarRadius;
	if (bShow && !Bar)
	{
		Bar = CreateWidget<UGrimBossBarWidget>(PC, UGrimBossBarWidget::StaticClass());
		if (Bar)
		{
			Bar->AddToViewport(5);
		}
	}
	if (Bar)
	{
		Bar->SetBoss(this);
		Bar->SetShown(bShow);
	}
}
