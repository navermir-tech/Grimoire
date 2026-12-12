#include "Factions/Hunters/GrimHunter.h"
#include "Core/GrimThreatRing.h"
#include "Factions/Hunters/GrimHunterCastAbility.h"
#include "Factions/Hunters/GrimHunterProjectile.h"
#include "Factions/Hunters/GrimHunterSettings.h"
#include "Factions/Hunters/GrimHunterSpeechWidget.h"
#include "World/Dungeon/GrimDungeonArena.h"
#include "World/Dungeon/GrimDungeonSettings.h"
#include "World/GrimMapMarkerComponent.h"
#include "Appearance/GrimAppearanceComponent.h"
#include "Appearance/GrimAppearanceSettings.h"
#include "Appearance/GrimAppearanceTypes.h"
#include "Core/GrimAbilitySystemComponent.h"
#include "Core/GrimCombatStateComponent.h"
#include "Core/GrimSpellFXTypes.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureTags.h"
#include "Creatures/GrimEcosystemSubsystem.h"
#include "Interaction/GrimElementalStateComponent.h"
#include "Items/GrimItemPickup.h"
#include "Items/GrimItemSettings.h"
#include "Items/GrimItemStatics.h"
#include "Magic/GrimMagicEffects.h"
#include "Magic/GrimMagicSettings.h"
#include "Magic/GrimMagicTags.h"
#include "Magic/GrimSpellAbility.h"
#include "Magic/GrimSpellDefinition.h"
#include "Magic/GrimWand.h"
#include "MagicFX/GrimFXPulse.h"
#include "MagicFX/GrimGrimoireLooks.h"
#include "Save/GrimPlayerIdentity.h"
#include "Survival/GrimSurvivalTags.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "AbilitySystemComponent.h"
#include "AIController.h"
#include "AnimationRuntime.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/WidgetComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerState.h"
#include "GameplayEffectExtension.h"
#include "HAL/IConsoleManager.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

namespace GrimHunterLocal
{
	APlayerState* FindPlayerState(AActor* Actor)
	{
		if (APlayerState* PlayerState = Cast<APlayerState>(Actor))
		{
			return PlayerState;
		}
		const APawn* Pawn = Cast<APawn>(Actor);
		return Pawn ? Pawn->GetPlayerState() : nullptr;
	}

	FString DropsToString(const TArray<FGrimHunterLootDrop>& Drops)
	{
		TArray<FString> Parts;
		for (const FGrimHunterLootDrop& Drop : Drops)
		{
			Parts.Add(FString::Printf(TEXT("%s x%d"), *Drop.Item.ToString(), Drop.Count));
		}
		return Parts.IsEmpty() ? FString(TEXT("없음")) : FString::Join(Parts, TEXT(", "));
	}

	float Ease(float T)
	{
		T = FMath::Clamp(T, 0.f, 1.f);
		return T * T * (3.f - 2.f * T);
	}

#if !UE_BUILD_SHIPPING
	/** 시험(피하기 확인 — QA-HUN-002): 사냥꾼이 쏜 직후 대상 플레이어를 이만큼 옆으로 옮긴다. 0 = 끔 */
	TAutoConsoleVariable<float> CVarAutoDodge(TEXT("grim.Hunters.AutoDodge"), 0.f,
		TEXT("시험: 사냥꾼이 쏜 0.1초 뒤 대상 플레이어를 이만큼(cm) 옆으로 옮긴다(피하기 확인, 왼쪽 · 오른쪽 번갈아). 0 = 끔"));

	/** 시험 피하기 방향 — 한쪽으로만 옮기면 몇 번 뒤 벽에 막혀(쓸기) 못 피한다 */
	bool bDodgeLeft = false;
#endif
}

FGrimOnHunterDown AGrimHunter::OnAnyHunterDown;

AGrimHunter::AGrimHunter(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	SetReplicatingMovement(true);
	SetNetUpdateFrequency(10.f);

	AIControllerClass = AAIController::StaticClass();
	AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;
	bUseControllerRotationYaw = false;

	GetCapsuleComponent()->InitCapsuleSize(42.f, 96.f);
	if (UCharacterMovementComponent* MoveComponent = GetCharacterMovement())
	{
		MoveComponent->bOrientRotationToMovement = true;
		MoveComponent->RotationRate = FRotator(0.f, 540.f, 0.f);
		MoveComponent->MaxWalkSpeed = 200.f;
		MoveComponent->bCanWalkOffLedges = false;
	}

	// 몸: 플레이어와 같은 마네킹 + 시전 동작 애님(ABP_GrimPlayer). 옷은 외형 컴포넌트가 입힌다.
	static ConstructorHelpers::FObjectFinder<USkeletalMesh> BodyMesh(TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
	static ConstructorHelpers::FClassFinder<UAnimInstance> SpellAnim(TEXT("/Game/Grimoire/MagicFX/Anim/ABP_GrimPlayer"));
	if (BodyMesh.Succeeded())
	{
		GetMesh()->SetSkeletalMeshAsset(BodyMesh.Object);
	}
	if (SpellAnim.Succeeded())
	{
		GetMesh()->SetAnimInstanceClass(SpellAnim.Class);
	}
	GetMesh()->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -96.f), FRotator(0.f, -90.f, 0.f));
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;

	AbilitySystem = CreateDefaultSubobject<UGrimAbilitySystemComponent>(TEXT("AbilitySystem"));
	AbilitySystem->SetIsReplicated(true);
	AbilitySystem->SetReplicationMode(EGameplayEffectReplicationMode::Minimal);
	VitalAttributes = CreateDefaultSubobject<UGrimVitalAttributeSet>(TEXT("VitalAttributes"));
	ElementalState = CreateDefaultSubobject<UGrimElementalStateComponent>(TEXT("ElementalState"));
	CombatState = CreateDefaultSubobject<UGrimCombatStateComponent>(TEXT("CombatState"));
	Appearance = CreateDefaultSubobject<UGrimAppearanceComponent>(TEXT("Appearance"));

	HipHanger = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("HipHanger"));
	HipHanger->SetupAttachment(GetMesh());
	HipHanger->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	HipBook = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("HipBook"));
	HipBook->SetupAttachment(GetMesh());
	HipBook->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	MapMarker = CreateDefaultSubobject<UGrimMapMarkerComponent>(TEXT("MapMarker"));
	MapMarker->Kind = EGrimMapIconKind::Enemy;
}

AGrimHunter* AGrimHunter::SpawnHunter(UWorld* World, FName InKind, const FVector& FootLocation, float Yaw, const FVector& InHome)
{
	if (!World || World->GetNetMode() == NM_Client)
	{
		return nullptr;
	}
	if (!UGrimHunterSettings::GetCatalog().FindHunter(InKind))
	{
		UE_LOG(LogGrimHunters, Warning, TEXT("사냥꾼 종류 %s 가 Hunters.csv 에 없다"), *InKind.ToString());
		return nullptr;
	}
	const FTransform Transform(FRotator(0.f, Yaw, 0.f), FootLocation + FVector(0.f, 0.f, 98.f));
	AGrimHunter* Hunter = World->SpawnActorDeferred<AGrimHunter>(AGrimHunter::StaticClass(), Transform, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
	if (!Hunter)
	{
		return nullptr;
	}
	static int32 NextSerial = 0;
	Hunter->Serial = ++NextSerial;
	Hunter->Kind = InKind;
	Hunter->Home = InHome.IsZero() ? Transform.GetLocation() : InHome;
	Hunter->FinishSpawning(Transform);
	return Hunter;
}

UAbilitySystemComponent* AGrimHunter::GetAbilitySystemComponent() const
{
	return AbilitySystem;
}

const FGrimHunterDef* AGrimHunter::GetDef() const
{
	return UGrimHunterSettings::GetCatalog().FindHunter(Kind);
}

FVector AGrimHunter::GetTargetPoint() const
{
	return GetActorLocation() + FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() * 0.3f);
}

bool AGrimHunter::CanBeTargetedBy(const AActor* Requester) const
{
	return !bDown && !IsHidden() && !Cast<AGrimHunter>(Requester);
}

float AGrimHunter::GetHealth() const
{
	return AbilitySystem ? AbilitySystem->GetNumericAttribute(UGrimVitalAttributeSet::GetHealthAttribute()) : 0.f;
}

float AGrimHunter::GetMaxHealth() const
{
	return AbilitySystem ? AbilitySystem->GetNumericAttribute(UGrimVitalAttributeSet::GetMaxHealthAttribute()) : 0.f;
}

void AGrimHunter::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(AGrimHunter, Kind, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(AGrimHunter, Serial, COND_InitialOnly);
	DOREPLIFETIME(AGrimHunter, State);
	DOREPLIFETIME(AGrimHunter, bDown);
	DOREPLIFETIME(AGrimHunter, bEnraged);
	DOREPLIFETIME(AGrimHunter, CastRep);
	DOREPLIFETIME(AGrimHunter, SpeechRep);
}

// ───────────────────────── 시작 ─────────────────────────

void AGrimHunter::BeginPlay()
{
	MeshBaseLocation = GetMesh()->GetRelativeLocation();
	MeshBaseRotation = GetMesh()->GetRelativeRotation();
	if (HasAuthority())
	{
		InitServer();
	}
	Super::BeginPlay();
	SetupLooks();
}

void AGrimHunter::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(ThinkTimer);
		World->GetTimerManager().ClearTimer(VanishTimer);
	}
	if (AbilitySystem && HealthChangedHandle.IsValid())
	{
		AbilitySystem->GetGameplayAttributeValueChangeDelegate(UGrimVitalAttributeSet::GetHealthAttribute()).Remove(HealthChangedHandle);
	}
	if (AbilitySystem)
	{
		for (const TPair<FGameplayTag, FDelegateHandle>& Pair : StunTagHandles)
		{
			AbilitySystem->RegisterGameplayTagEvent(Pair.Key, EGameplayTagEventType::NewOrRemoved).Remove(Pair.Value);
		}
	}
	StunTagHandles.Reset();
	if (AGrimFXPulse* Glow = WandGlow.Get())
	{
		Glow->Destroy();
	}
	if (AGrimWand* Wand = HeldWand.Get())
	{
		Wand->Destroy();
	}
	Super::EndPlay(EndPlayReason);
}

void AGrimHunter::InitServer()
{
	if (bServerInitialized || !AbilitySystem)
	{
		return;
	}
	const FGrimHunterDef* Def = GetDef();
	if (!Def)
	{
		UE_LOG(LogGrimHunters, Warning, TEXT("%s: 종류 %s 가 표에 없다 — 생각하지 않는다"), *GetName(), *Kind.ToString());
		return;
	}
	bServerInitialized = true;
	if (Home.IsZero())
	{
		Home = GetActorLocation();
	}
	AbilitySystem->InitAbilityActorInfo(this, this);
	AbilitySystem->SetNumericAttributeBase(UGrimVitalAttributeSet::GetMaxHealthAttribute(), Def->MaxHealth);
	AbilitySystem->SetNumericAttributeBase(UGrimVitalAttributeSet::GetHealthAttribute(), Def->MaxHealth);
	HealthChangedHandle = AbilitySystem->GetGameplayAttributeValueChangeDelegate(UGrimVitalAttributeSet::GetHealthAttribute()).AddUObject(this, &AGrimHunter::HandleHealthChanged);
	// 침입자 — 방범 일을 하는 생물(세이렌)이 거점 · 집 둘레에서 사냥꾼을 노린다(docs/systems/creatures 「방범」)
	AbilitySystem->AddLooseGameplayTag(GrimCreatureTags::Faction_Intruder);
	Tags.AddUnique(GrimCreatureTags::Faction_Intruder.GetTag().GetTagName());
	if (!Def->BodyElement.IsNone())
	{
		// 몸의 속성 — 피해 계산이 상성(어둠은 빛 · 신성에 약함)을 본다
		const FGameplayTag Element = FGameplayTag::RequestGameplayTag(Def->BodyElement, false);
		if (Element.IsValid())
		{
			AbilitySystem->AddLooseGameplayTag(Element);
		}
		else
		{
			UE_LOG(LogGrimHunters, Warning, TEXT("%s: BodyElement %s 태그가 없다"), *Kind.ToString(), *Def->BodyElement.ToString());
		}
	}
	CastHandle = AbilitySystem->GiveAbility(FGameplayAbilitySpec(UGrimHunterCastAbility::StaticClass(), 1, INDEX_NONE, this));
	// 감전(풀멘이 젖은 대상에) · 맨드레이크 기절 — 붙으면 예고를 끊고 새 시전을 안 한다(태그 목록은 ini)
	for (const FName& Name : UGrimHunterSettings::Get()->StunTags)
	{
		const FGameplayTag Tag = FGameplayTag::RequestGameplayTag(Name, false);
		if (!Tag.IsValid())
		{
			UE_LOG(LogGrimHunters, Warning, TEXT("StunTags: 태그 %s 가 없다"), *Name.ToString());
			continue;
		}
		StunTagHandles.Emplace(Tag, AbilitySystem->RegisterGameplayTagEvent(Tag, EGameplayTagEventType::NewOrRemoved).AddUObject(this, &AGrimHunter::HandleStunTagChanged));
	}

	// 겉모습: 탑 NPC 와 같은 몸, 표의 옷 색 · 안감 속성 · 고리 수
	const FGrimAppearanceCatalog& Catalog = UGrimAppearanceSettings::GetCatalog();
	const FName Rule = Def->AppearanceRule.IsNone() ? FName(TEXT("Tower_Apprentice")) : Def->AppearanceRule;
	FGrimAppearance Look = FGrimAppearanceMath::GenerateFromRule(Catalog, Rule, FMath::Rand());
	const int32 Primary = Catalog.FindColorIndex(GrimAppearancePalettes::Cloth, Def->ClothPrimary);
	const int32 Secondary = Catalog.FindColorIndex(GrimAppearancePalettes::Cloth, Def->ClothSecondary);
	if (Primary != INDEX_NONE)
	{
		Look.ClothPrimary = static_cast<uint8>(Primary);
	}
	if (Secondary != INDEX_NONE)
	{
		Look.ClothSecondary = static_cast<uint8>(Secondary);
	}
	if (const uint8 Element = FGrimAppearanceMath::ElementFromName(Def->WandElement))
	{
		Look.Element = Element;
	}
	Look.Circle = static_cast<uint8>(FMath::Clamp(Def->Circle, 0, FGrimAppearance::MaxCircle));
	Appearance->SetAppearance(Look);

	if (UCharacterMovementComponent* MoveComponent = GetCharacterMovement())
	{
		MoveComponent->MaxWalkSpeed = Def->WalkSpeed;
	}
	StateEnterTime = GetWorld()->GetTimeSeconds();
	PatrolPoint = Home;
	const float Interval = UGrimHunterSettings::Get()->ThinkInterval;
	GetWorldTimerManager().SetTimer(ThinkTimer, this, &AGrimHunter::Think, Interval, true, FMath::FRandRange(0.f, Interval));
	UE_LOG(LogGrimHunters, Display, TEXT("[Server] 사냥꾼 섬 %s(%s) 체력 %.0f 집 %s"), *Kind.ToString(), *GetName(), Def->MaxHealth, *Home.ToCompactString());
}

void AGrimHunter::SetupLooks()
{
	AttachHipBook();
	AttachWand();
}

void AGrimHunter::AttachWand()
{
	// 12-06 화면 확인: 완드가 없어 빛이 손 앞 허공(손 + WandTipOffset)에 떴다 — 플레이어와 같은 완드를 손에 쥐어 준다.
	// 보이기만 하는 것이라 각 화면이 따로 만들고 복제하지 않는다(서버 판정은 완드 끝 · 없으면 손 + WandTipOffset).
	USkeletalMeshComponent* Body = GetMesh();
	const FName Socket = UGrimHunterSettings::Get()->WandBone;
	if (GetNetMode() == NM_DedicatedServer || HeldWand.IsValid() || !Body || !Body->DoesSocketExist(Socket))
	{
		return;
	}
	UClass* WandClass = UGrimMagicSettings::Get()->StartingWandClass.LoadSynchronous();
	if (!WandClass)
	{
		WandClass = AGrimWand::StaticClass();
	}
	AGrimWand* Wand = GetWorld()->SpawnActorDeferred<AGrimWand>(WandClass, GetActorTransform(), this, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (!Wand)
	{
		return;
	}
	Wand->SetReplicates(false);
	Wand->FinishSpawning(GetActorTransform());
	Wand->AttachToComponent(Body, FAttachmentTransformRules::SnapToTargetNotIncludingScale, Socket);
	HeldWand = Wand;
}

void AGrimHunter::AttachHipBook()
{
	const FGrimGrimoireLookRow* Look = GrimGrimoireLooks::Find(TEXT("Hunter"));
	USkeletalMeshComponent* Body = GetMesh();
	const USkeletalMesh* Asset = Body ? Body->GetSkeletalMeshAsset() : nullptr;
	if (!Look || !Asset || GetNetMode() == NM_DedicatedServer)
	{
		HipBook->SetHiddenInGame(true);
		HipHanger->SetHiddenInGame(true);
		return;
	}
	HipBook->SetStaticMesh(Look->ClosedMesh.LoadSynchronous());
	HipHanger->SetStaticMesh(Look->HangerMesh.LoadSynchronous());
	// 기준 자세에서 잰 자리를 뼈에 싣는다 — 플레이어의 그리모리(AGrimGrimoireBook::CalcBeltTransform)와 같은 방식
	const int32 BoneIndex = Asset->GetRefSkeleton().FindBoneIndex(Look->Bone);
	FTransform Relative(Look->Rotation, Look->Offset);
	FName Socket = NAME_None;
	if (BoneIndex != INDEX_NONE)
	{
		const FTransform BoneRef = FAnimationRuntime::GetComponentSpaceTransformRefPose(Asset->GetRefSkeleton(), BoneIndex);
		FTransform Desired(Look->Rotation, Look->Offset + BoneRef.GetLocation());
		Relative = Desired.GetRelativeTransform(BoneRef);
		Socket = Look->Bone;
	}
	for (UStaticMeshComponent* Part : { HipBook.Get(), HipHanger.Get() })
	{
		Part->AttachToComponent(Body, FAttachmentTransformRules::KeepRelativeTransform, Socket);
		Part->SetRelativeTransform(Relative);
	}
}

// ───────────────────────── 생각(서버) ─────────────────────────

bool AGrimHunter::IsActorDowned(const AActor* Actor)
{
	if (!IsValid(Actor))
	{
		return true;
	}
	if (const AGrimCreature* Creature = Cast<AGrimCreature>(Actor))
	{
		return Creature->IsDead();
	}
	if (const AGrimHunter* Hunter = Cast<AGrimHunter>(Actor))
	{
		return Hunter->IsDown();
	}
	const UAbilitySystemComponent* ASC = UGrimSpellAbility::FindTargetASC(const_cast<AActor*>(Actor));
	return ASC && ASC->HasMatchingGameplayTag(GrimSurvivalTags::Status_Downed);
}

bool AGrimHunter::IsCombatBlockedWith(const AActor* Other) const
{
	return UGrimSpellAbility::IsCombatBlocked(AbilitySystem, Other ? UGrimSpellAbility::FindTargetASC(const_cast<AActor*>(Other)) : nullptr);
}

bool AGrimHunter::HasLineOfSight(const AActor* Other) const
{
	if (!Other)
	{
		return false;
	}
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimHunterSight), false, this);
	Params.AddIgnoredActor(Other);
	const FVector Eye = GetActorLocation() + FVector(0.f, 0.f, UGrimHunterSettings::Get()->EyeHeight);
	return !GetWorld()->LineTraceTestByChannel(Eye, UGrimSpellAbility::GetTargetPointOf(Other), ECC_Visibility, Params);
}

void AGrimHunter::GatherTarget(FGrimHunterSenses& Senses)
{
	const FGrimHunterDef* Def = GetDef();
	UWorld* World = GetWorld();
	const UGrimHunterSettings* Settings = UGrimHunterSettings::Get();
	const double Now = World->GetTimeSeconds();
	const bool bFighting = State == EGrimHunterState::Fight || State == EGrimHunterState::Alert;
	AActor* Provoker = LastAttacker.Get();
	if (Provoker && (Now - LastAttackedTime > Settings->ProvokedMemorySeconds || IsActorDowned(Provoker)))
	{
		Provoker = nullptr;
	}

	TArray<AActor*> Actors;
	TArray<FGrimHunterCandidate> Candidates;
	const FVector Location = GetActorLocation();
	const FVector Forward = GetActorForwardVector();
	auto Consider = [&](AActor* Actor, bool bCreature)
	{
		if (!Actor || Actor == this || IsActorDowned(Actor))
		{
			return;
		}
		const bool bIsProvoker = Actor == Provoker;
		const bool bIsCurrent = Actor == Target.Get();
		const float Distance = FVector::Dist(Location, Actor->GetActorLocation());
		if (Distance > Def->SightRadius && !bIsProvoker && !bIsCurrent)
		{
			return;
		}
		if (bCreature && Def->Creatures == EGrimHunterCreaturePolicy::Ignore && !bIsProvoker && !bIsCurrent)
		{
			return;
		}
		const FVector To = (Actor->GetActorLocation() - Location).GetSafeNormal2D();
		const float Angle = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(Forward.GetSafeNormal2D(), To), -1.f, 1.f)));
		FGrimHunterCandidate Candidate;
		Candidate.bCreature = bCreature;
		Candidate.Distance = Distance;
		Candidate.bProvoker = bIsProvoker;
		Candidate.bCurrent = bIsCurrent && bFighting;
		Candidate.bVisible = GrimHunterMath::CanSee(*Def, Distance, Angle, Distance <= Def->SightRadius && HasLineOfSight(Actor), bFighting);
		Candidates.Add(Candidate);
		Actors.Add(Actor);
	};
	if (const AGameStateBase* GameState = World->GetGameState())
	{
		for (APlayerState* Member : GameState->PlayerArray)
		{
			Consider(Member ? Member->GetPawn() : nullptr, false);
		}
	}
	if (const UGrimEcosystemSubsystem* Ecosystem = World->GetSubsystem<UGrimEcosystemSubsystem>())
	{
		for (const TWeakObjectPtr<AGrimCreature>& Creature : Ecosystem->GetCreatures())
		{
			Consider(Creature.Get(), true);
		}
	}

	const int32 Pick = GrimHunterMath::ChooseTarget(Def->Creatures, Candidates);
	AActor* NewTarget = Pick != INDEX_NONE ? Actors[Pick] : nullptr;
	if (NewTarget != Target.Get())
	{
		Target = NewTarget;
		LastSeenTime = -1.0;
	}
	Senses.bHasTarget = NewTarget != nullptr;
	if (NewTarget)
	{
		const FGrimHunterCandidate& Chosen = Candidates[Pick];
		Senses.bTargetVisible = Chosen.bVisible;
		Senses.TargetDistance = Chosen.Distance;
		if (Chosen.bVisible)
		{
			LastSeenTime = Now;
		}
		Senses.SecondsSinceSeen = LastSeenTime >= 0.0 ? static_cast<float>(Now - LastSeenTime) : -1.f;
		Senses.bProvoked = Chosen.bProvoker;
		Senses.bCombatBlocked = IsCombatBlockedWith(NewTarget);
	}
}

void AGrimHunter::Think()
{
	const FGrimHunterDef* Def = GetDef();
	if (!Def || bDown || !HasAuthority())
	{
		return;
	}
	const UGrimHunterSettings* Settings = UGrimHunterSettings::Get();
	const double Now = GetWorld()->GetTimeSeconds();
	FGrimHunterSenses Senses;
	Senses.State = State;
	Senses.StateSeconds = static_cast<float>(Now - StateEnterTime);
	GatherTarget(Senses);
	Senses.HomeDistance = FVector::Dist2D(GetActorLocation(), Home);
	const float Max = GetMaxHealth();
	Senses.HealthRatio = Max > 0.f ? GetHealth() / Max : 0.f;
	Senses.bEnraged = bEnraged;
	Senses.bMinionsCalled = bMinionsCalled;
	if (const AGrimDungeonArena* Arena = AGrimDungeonArena::FindForEnemy(GetWorld(), this))
	{
		Senses.bArenaLocked = Arena->IsLocked();
	}
	Senses.bCasting = bCasting;
	Senses.bCastReady = !bCasting && Now >= NextCastTime;
	// 돌아가다 갇힘: 집에 가까워지지 못하는 채 ReturnStuckSeconds — 미끄럼 비탈 밑 등(12-12 C3 일곱째 판)
	if (State == EGrimHunterState::Return && !bStranded
		&& GrimHunterMath::UpdateReturnWatch(ReturnWatch, Senses.HomeDistance, Now, Settings->ReturnStuckSeconds, Settings->ReturnProgressDistance))
	{
		bStranded = true;
		UE_LOG(LogGrimHunters, Display, TEXT("[Server] 사냥꾼 %s 돌아가다 갇힘 — %.0f 초 동안 집에 %.0f m 도 못 가까워짐 · 집에서 %.1f m · 자리 %s"),
			*GetName(), Settings->ReturnStuckSeconds, Settings->ReturnProgressDistance / 100.f, Senses.HomeDistance / 100.f, *GetActorLocation().ToCompactString());
	}
	Senses.bStranded = bStranded;
	Senses.NearestPlayerDistance = GetNearestPlayerDistance();
	ApplyDecision(GrimHunterMath::Decide(*Def, Senses, Settings->AlertSeconds, Settings->HomeArriveRadius, Settings->LeashReengageMargin, Settings->StrandedWarpClearRadius));
}

float AGrimHunter::GetNearestPlayerDistance() const
{
	float Best = -1.f;
	if (const AGameStateBase* GameState = GetWorld()->GetGameState())
	{
		for (const APlayerState* Member : GameState->PlayerArray)
		{
			if (const APawn* Pawn = Member ? Member->GetPawn() : nullptr)
			{
				const float Distance = FVector::Dist(GetActorLocation(), Pawn->GetActorLocation());
				Best = Best < 0.f ? Distance : FMath::Min(Best, Distance);
			}
		}
	}
	return Best;
}

void AGrimHunter::WarpHomeServer(float NearestPlayerDistance)
{
	UCapsuleComponent* Capsule = GetCapsuleComponent();
	const FVector From = GetActorLocation();
	// 집 자리 바닥 위 캡슐 반 높이 — 막혔으면 TeleportTo 가 곁으로 비켜 세운다
	const FVector Spot = UGrimItemStatics::FindDropLocation(GetWorld(), Home + FVector(0.f, 0.f, 100.f), Capsule ? Capsule->GetScaledCapsuleHalfHeight() : 98.f, this);
	if (!TeleportTo(Spot, FRotator(0.f, GetActorRotation().Yaw, 0.f)))
	{
		SetActorLocation(Spot, false, nullptr, ETeleportType::TeleportPhysics);
	}
	if (UCharacterMovementComponent* MoveComponent = GetCharacterMovement())
	{
		MoveComponent->StopMovementImmediately();
	}
	PatrolPoint = PickPatrolPoint();
	StuckCheckLocation = GetActorLocation();
	StuckCheckTime = GetWorld()->GetTimeSeconds();
	UE_LOG(LogGrimHunters, Display, TEXT("[Server] 사냥꾼 %s 집으로 옮김 — 갇힌 자리 %s → %s · 가장 가까운 플레이어 %s"),
		*GetName(), *From.ToCompactString(), *GetActorLocation().ToCompactString(),
		NearestPlayerDistance < 0.f ? TEXT("없음") : *FString::Printf(TEXT("%.1f m"), NearestPlayerDistance / 100.f));
}

void AGrimHunter::SetStateServer(EGrimHunterState NewState)
{
	if (State == NewState)
	{
		return;
	}
	UE_LOG(LogGrimHunters, Display, TEXT("[Server] 사냥꾼 %s %s → %s 대상 %s"), *GetName(), GrimHunterMath::StateName(State), GrimHunterMath::StateName(NewState), *GetNameSafe(Target.Get()));
	State = NewState;
	StateEnterTime = GetWorld()->GetTimeSeconds();
	// 돌아감마다 새로 잰다. 순찰(집에 닿음 · 옮겨짐)이면 갇힘도 푼다
	ReturnWatch.Reset();
	if (NewState == EGrimHunterState::Patrol)
	{
		bStranded = false;
	}
	if (UCharacterMovementComponent* MoveComponent = GetCharacterMovement())
	{
		// 싸울 때는 대상을 보며 옆걸음 · 뒷걸음 — 몸을 걷는 쪽으로 돌리지 않는다
		MoveComponent->bOrientRotationToMovement = NewState != EGrimHunterState::Fight && NewState != EGrimHunterState::Alert;
	}
	if (NewState == EGrimHunterState::Fight && Target.IsValid() && CombatState)
	{
		CombatState->NotifyCombatActivity(Target.Get());
	}
	ForceNetUpdate();
}

void AGrimHunter::ApplyDecision(const FGrimHunterDecision& Decision)
{
	const FGrimHunterDef* Def = GetDef();
	if (Decision.bEnrage && !bEnraged)
	{
		bEnraged = true;
		UE_LOG(LogGrimHunters, Display, TEXT("[Server] 사냥꾼 %s 폭주(체력 %.0f/%.0f)"), *GetName(), GetHealth(), GetMaxHealth());
	}
	if (Decision.bWarpHome)
	{
		WarpHomeServer(GetNearestPlayerDistance());
	}
	SetStateServer(Decision.State);
	if (Decision.Line != EGrimHunterLine::None)
	{
		SayServer(Decision.Line);
	}
	if (Decision.bCallMinions)
	{
		CallMinionsServer();
	}
	if (Move != Decision.Move)
	{
		Move = Decision.Move;
		if (UCharacterMovementComponent* MoveComponent = GetCharacterMovement())
		{
			const UGrimHunterSettings* Settings = UGrimHunterSettings::Get();
			switch (Move)
			{
			case EGrimHunterMove::Approach:
			case EGrimHunterMove::GoHome:
				MoveComponent->MaxWalkSpeed = Def->RunSpeed;
				break;
			case EGrimHunterMove::Retreat:
			case EGrimHunterMove::Strafe:
				MoveComponent->MaxWalkSpeed = Def->WalkSpeed * Settings->StrafeSpeedScale;
				break;
			default:
				MoveComponent->MaxWalkSpeed = Def->WalkSpeed;
				break;
			}
		}
	}
	if (Decision.bCast && CanStartCastServer() && Def && !Def->Spells.IsEmpty() && AbilitySystem)
	{
		AbilitySystem->TryActivateAbility(CastHandle);
	}
}

void AGrimHunter::SayServer(EGrimHunterLine Line)
{
	const FGrimHunterDef* Def = GetDef();
	if (!Def || Def->GetLine(Line).IsEmpty())
	{
		return;
	}
	++SpeechRep.Serial;
	SpeechRep.Line = Line;
	UE_LOG(LogGrimHunters, Display, TEXT("[Server] 사냥꾼 %s 말풍선 「%s」"), *GetName(), *Def->GetLine(Line));
	if (GetNetMode() != NM_DedicatedServer)
	{
		ShowSpeechLocal(Line);
	}
	ForceNetUpdate();
}

void AGrimHunter::CallMinionsServer()
{
	const FGrimHunterDef* Def = GetDef();
	if (!Def || bMinionsCalled)
	{
		return;
	}
	bMinionsCalled = true;
	const float Radius = UGrimHunterSettings::Get()->MinionSpawnRadius;
	const FVector Feet = GetActorLocation() - FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	const UCapsuleComponent* Capsule = GetCapsuleComponent();
	const FString& TagPrefix = UGrimHunterSettings::Get()->MinionInheritTagPrefix;
	// 혼자면 줄인다(Q456) — 12-10 신전 노치트 판 10 · 11: 3서클 혼자 대장 + 추적자 둘에게 15 · 26 초에 쓰러졌다(QA-DGN-060)
	const AGameStateBase* GameState = GetWorld()->GetGameState();
	const int32 Players = GameState ? GameState->PlayerArray.Num() : 1;
	const int32 Count = Def->MinionCountFor(Players, GetDefault<UGrimDungeonSettings>()->PartyPlayers);
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const float Yaw = GetActorRotation().Yaw + 180.f + (Index - (Count - 1) * 0.5f) * 70.f;
		// 바라는 자리(대장 뒤)에서 벽 · 잠긴 방 상자를 따져 고친다 — 벽 너머에 서면 잠긴 방이 안 열렸다(12-10 신전 E1, QA-DGN-059)
		const FVector Want = Feet + FRotator(0.f, Yaw, 0.f).Vector() * Radius;
		const FVector Resolved = ResolveMinionSpot(GetWorld(), this, Want, Capsule->GetScaledCapsuleRadius(), Capsule->GetScaledCapsuleHalfHeight());
		const FVector Spot = UGrimItemStatics::FindDropLocation(GetWorld(), Resolved + FVector(0.f, 0.f, 100.f), 0.f, this);
		if (AGrimHunter* Minion = SpawnHunter(GetWorld(), Def->MinionKind, Spot, GetActorRotation().Yaw, Home))
		{
			// 잠기는 싸움 방 태그를 물려받는다 — 방이 부하도 세고, 밖에 있으면 불러들인다
			if (!TagPrefix.IsEmpty())
			{
				for (const FName& Tag : Tags)
				{
					if (Tag.ToString().StartsWith(TagPrefix))
					{
						Minion->Tags.AddUnique(Tag);
					}
				}
			}
			Minion->EngageServer(Target.Get());
			UE_LOG(LogGrimHunters, Display, TEXT("[Server] 사냥꾼 %s 부하 부름 %s(%s) 자리 %s%s"), *GetName(), *Minion->GetName(), *Def->MinionKind.ToString(),
				*Spot.ToCompactString(), Resolved.Equals(Want, 1.0) ? TEXT("") : TEXT(" (벽 · 방에 맞춰 고침)"));
		}
	}
}

FVector AGrimHunter::ResolveMinionSpot(UWorld* World, const AActor* Summoner, const FVector& WantFeet, float Radius, float HalfHeight)
{
	if (!World || !Summoner)
	{
		return WantFeet;
	}
	const UGrimHunterSettings* Settings = UGrimHunterSettings::Get();
	float SummonerHalf = HalfHeight;
	if (const ACharacter* Character = Cast<ACharacter>(Summoner))
	{
		SummonerHalf = Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	}
	const FVector Center = Summoner->GetActorLocation();
	const FVector SummonerFeet = Center - FVector(0.f, 0.f, SummonerHalf);
	FVector Want = WantFeet;
	if (const AGrimDungeonArena* Arena = AGrimDungeonArena::FindForEnemy(World, Summoner))
	{
		Want = Arena->ClampInside(Want, Radius + 10.f);
	}
	// 바닥을 긁지 않게 캡슐을 조금 줄여 몸 높이로 쓴다
	const float Lift = 15.f;
	const FCollisionShape Shape = FCollisionShape::MakeCapsule(Radius, FMath::Max(Radius, HalfHeight - Lift));
	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(ECC_WorldStatic);
	Objects.AddObjectTypesToQuery(ECC_WorldDynamic);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimMinionSpot), false, Summoner);
	const FVector Start = SummonerFeet + FVector(0.f, 0.f, HalfHeight + Lift);
	// 대장 몸 가운데 → ToFeet 로 쓸어 갈 수 있는 데까지. 막히지 않았으면 true
	auto Sweep = [&](const FVector& ToFeet, FVector& OutFeet)
	{
		const FVector End(ToFeet.X, ToFeet.Y, Start.Z);
		FHitResult Hit;
		if (!World->SweepSingleByObjectType(Hit, Start, End, FQuat::Identity, Objects, Shape, Params))
		{
			OutFeet = FVector(ToFeet.X, ToFeet.Y, SummonerFeet.Z);
			return true;
		}
		const FVector Dir = (End - Start).GetSafeNormal();
		const FVector Stop = Start + Dir * FMath::Max(0.f, Hit.Distance - 5.f);
		OutFeet = FVector(Stop.X, Stop.Y, SummonerFeet.Z);
		return false;
	};
	FVector Feet;
	if (Sweep(Want, Feet) || FVector::Dist2D(Feet, SummonerFeet) >= Settings->MinionMinDistance)
	{
		return Feet;
	}
	// 벽에 바짝 붙은 대장 — 옆 캡슐 하나(오른쪽, 안 되면 왼쪽), 그것도 막히면 대장 발 자리(스폰이 비켜 세운다)
	const FVector Side = FRotator(0.f, Summoner->GetActorRotation().Yaw + 90.f, 0.f).Vector() * (Radius * 2.f + 10.f);
	for (const float Sign : { 1.f, -1.f })
	{
		if (Sweep(SummonerFeet + Side * Sign, Feet))
		{
			return Feet;
		}
	}
	return SummonerFeet;
}

void AGrimHunter::EngageServer(AActor* NewTarget)
{
	if (!HasAuthority() || !NewTarget || bDown)
	{
		return;
	}
	Target = NewTarget;
	LastAttacker = NewTarget;
	LastAttackedTime = GetWorld()->GetTimeSeconds();
}

// ───────────────────────── 움직임(서버) ─────────────────────────

FVector AGrimHunter::PickPatrolPoint()
{
	const FGrimHunterDef* Def = GetDef();
	const float Radius = Def ? Def->PatrolRadius : 0.f;
	const FVector2D Offset = FMath::RandPointInCircle(Radius);
	return Home + FVector(Offset.X, Offset.Y, 0.f);
}

void AGrimHunter::TickMovementServer(float DeltaSeconds)
{
	const FGrimHunterDef* Def = GetDef();
	if (!Def || bDown)
	{
		return;
	}
	const UGrimHunterSettings* Settings = UGrimHunterSettings::Get();
	const double Now = GetWorld()->GetTimeSeconds();
	const FVector Location = GetActorLocation();
	AActor* Goal = Target.Get();

	// 싸울 때는 대상을 본다
	if (Goal && (State == EGrimHunterState::Fight || State == EGrimHunterState::Alert))
	{
		const FRotator Want = (Goal->GetActorLocation() - Location).GetSafeNormal2D().Rotation();
		SetActorRotation(FMath::RInterpConstantTo(GetActorRotation(), FRotator(0.f, Want.Yaw, 0.f), DeltaSeconds, 360.f));
	}

	FVector Direction = FVector::ZeroVector;
	switch (Move)
	{
	case EGrimHunterMove::Wander:
		if (Now < PatrolPauseUntil)
		{
			break;
		}
		if (FVector::Dist2D(Location, PatrolPoint) < 80.f)
		{
			PatrolPauseUntil = Now + FMath::FRandRange(Settings->PatrolPauseSeconds.X, Settings->PatrolPauseSeconds.Y);
			PatrolPoint = PickPatrolPoint();
			break;
		}
		Direction = (PatrolPoint - Location).GetSafeNormal2D();
		break;
	case EGrimHunterMove::Approach:
		Direction = Goal ? (Goal->GetActorLocation() - Location).GetSafeNormal2D() : FVector::ZeroVector;
		break;
	case EGrimHunterMove::Retreat:
		Direction = Goal ? (Location - Goal->GetActorLocation()).GetSafeNormal2D() : FVector::ZeroVector;
		break;
	case EGrimHunterMove::Strafe:
		if (Now >= StrafeSwitchTime)
		{
			StrafeSign = FMath::RandBool() ? 1.f : -1.f;
			StrafeSwitchTime = Now + FMath::FRandRange(Settings->StrafeSwitchSeconds.X, Settings->StrafeSwitchSeconds.Y);
		}
		Direction = Goal ? FVector::CrossProduct(FVector::UpVector, (Goal->GetActorLocation() - Location).GetSafeNormal2D()) * StrafeSign : FVector::ZeroVector;
		break;
	case EGrimHunterMove::GoHome:
		Direction = (Home - Location).GetSafeNormal2D();
		break;
	default:
		break;
	}

	if (Direction.IsNearlyZero())
	{
		StuckCheckLocation = Location;
		StuckCheckTime = Now;
		return;
	}
	// 막힘: 걸으려 했는데 거의 안 움직였으면 잠깐 옆으로 비키고 한 번 뛴다(내비 메시 없이 곧게 걷는다)
	if (Now < SidestepUntil)
	{
		Direction = SidestepDirection;
	}
	else if (Now - StuckCheckTime >= Settings->StuckSeconds)
	{
		if (FVector::Dist2D(Location, StuckCheckLocation) < 30.f)
		{
			SidestepDirection = FVector::CrossProduct(FVector::UpVector, Direction) * (FMath::RandBool() ? 1.f : -1.f);
			SidestepUntil = Now + 0.7;
			Jump();
			if (Move == EGrimHunterMove::Strafe)
			{
				StrafeSign = -StrafeSign;
			}
		}
		StuckCheckLocation = Location;
		StuckCheckTime = Now;
	}
	AddMovementInput(Direction, 1.f);
}

void AGrimHunter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (HasAuthority() && !bCasting)
	{
		TickMovementServer(DeltaSeconds);
	}
	else if (HasAuthority() && bCasting)
	{
		// 시전 중엔 멈춰 서서 대상을 본다
		if (const AActor* Goal = Target.Get())
		{
			const FRotator Want = (Goal->GetActorLocation() - GetActorLocation()).GetSafeNormal2D().Rotation();
			SetActorRotation(FMath::RInterpConstantTo(GetActorRotation(), FRotator(0.f, Want.Yaw, 0.f), DeltaSeconds, 540.f));
		}
	}
	if (GetNetMode() != NM_DedicatedServer)
	{
		if (VanishStartTime >= 0.0)
		{
			TickVanishLocal(DeltaSeconds);
		}
		if (SpeechHideTime > 0.0 && GetWorld()->GetTimeSeconds() >= SpeechHideTime)
		{
			SpeechHideTime = 0.0;
			if (Speech)
			{
				Speech->SetVisibility(false);
			}
		}
	}
}

// ───────────────────────── 감전 · 기절(서버) ─────────────────────────

void AGrimHunter::HandleStunTagChanged(const FGameplayTag Tag, int32 NewCount)
{
	UpdateStunServer();
}

void AGrimHunter::UpdateStunServer()
{
	const FGrimHunterDef* Def = GetDef();
	UWorld* World = GetWorld();
	if (!AbilitySystem || !World || !HasAuthority())
	{
		return;
	}
	bool bTagged = false;
	for (const TPair<FGameplayTag, FDelegateHandle>& Pair : StunTagHandles)
	{
		bTagged = bTagged || AbilitySystem->HasMatchingGameplayTag(Pair.Key);
	}
	const double Now = World->GetTimeSeconds();
	if (bTagged && !bStunned)
	{
		if (Now < StunImmuneUntil)
		{
			if (!bStunIgnored)
			{
				bStunIgnored = true;
				++StunIgnoredCount;
				UE_LOG(LogGrimHunters, Display, TEXT("[Server] 사냥꾼 %s 감전 — 면역으로 막힘(남은 %.1f초, 막힘 %d · 끊김 %d)"), *GetName(), StunImmuneUntil - Now, StunIgnoredCount, StunInterruptCount);
			}
			return;
		}
		bStunned = true;
		if (bCasting)
		{
			++StunInterruptCount;
			UE_LOG(LogGrimHunters, Display, TEXT("[Server] 사냥꾼 %s 감전 — 예고 끊김(끊김 %d · 막힘 %d)"), *GetName(), StunInterruptCount, StunIgnoredCount);
			// 끊긴 시전은 EndAbility → EndCastServer 로 완드 빛을 끈다. 재사용 대기(NextCastTime)는 시작할 때 이미 잡혀 그대로 돈다
			AbilitySystem->CancelAbilityHandle(CastHandle);
		}
		else
		{
			UE_LOG(LogGrimHunters, Display, TEXT("[Server] 사냥꾼 %s 감전 — 시전 멈춤"), *GetName());
		}
	}
	else if (!bTagged)
	{
		if (bStunned)
		{
			bStunned = false;
			const float Immune = Def ? Def->ShockImmuneSeconds : 0.f;
			StunImmuneUntil = Now + Immune;
			UE_LOG(LogGrimHunters, Display, TEXT("[Server] 사냥꾼 %s 감전 풀림 — 면역 %.1f초"), *GetName(), Immune);
		}
		bStunIgnored = false;
	}
}

bool AGrimHunter::TryCastForTest()
{
	return CanStartCastServer() && AbilitySystem && AbilitySystem->TryActivateAbility(CastHandle);
}

// ───────────────────────── 시전(서버) ─────────────────────────

float AGrimHunter::BeginCastServer()
{
	const FGrimHunterDef* Def = GetDef();
	if (!Def || bDown)
	{
		return 0.f;
	}
	bCasting = true;
	const float Windup = GrimHunterMath::GetWindup(*Def, bEnraged);
	NextCastTime = GetWorld()->GetTimeSeconds() + Windup + GrimHunterMath::GetCooldown(*Def, bEnraged);
	const FString& Spell = Def->Spells[SpellCursor % Def->Spells.Num()];
	const UGrimSpellDefinition* Definition = UGrimHunterSettings::Get()->ResolveSpell(Spell);
	++CastRep.Serial;
	CastRep.bCasting = true;
	CastRep.Windup = Windup;
	CastRep.Color = Definition ? Definition->Color : Def->GlowColor;
	CastRep.Target = Target.Get();
	CastRep.Guard = UGrimHunterSettings::Get()->BoltGuard;
	if (GetCharacterMovement())
	{
		GetCharacterMovement()->StopMovementImmediately();
	}
	if (GetNetMode() != NM_DedicatedServer)
	{
		OnRep_Cast();
	}
	ForceNetUpdate();
	UE_LOG(LogGrimHunters, Display, TEXT("[Server] 사냥꾼 %s 완드 빛 %.2f초(%s) → %s"), *GetName(), Windup, *Spell, *GetNameSafe(Target.Get()));
	return Windup;
}

bool AGrimHunter::ReleaseCastServer()
{
	const FGrimHunterDef* Def = GetDef();
	AActor* Goal = Target.Get();
	if (!Def || bDown || Def->Spells.IsEmpty())
	{
		return false;
	}
	const FString& Spell = Def->Spells[SpellCursor % Def->Spells.Num()];
	++SpellCursor;
	if (!Goal || IsActorDowned(Goal) || !HasLineOfSight(Goal) || IsCombatBlockedWith(Goal))
	{
		UE_LOG(LogGrimHunters, Display, TEXT("[Server] 사냥꾼 %s 시전 거둠(대상 %s — 안 보임 · 전투 금지 · 쓰러짐)"), *GetName(), *GetNameSafe(Goal));
		return false;
	}
	const UGrimSpellDefinition* Definition = UGrimHunterSettings::Get()->ResolveSpell(Spell);
	if (!Definition)
	{
		return false;
	}

	const FVector Start = GetWandTip();
	const FVector Aim = UGrimSpellAbility::GetTargetPointOf(Goal);
	const FVector Direction = (Aim - Start).GetSafeNormal(UE_SMALL_NUMBER, GetActorForwardVector());

	// 피해는 표에서(폭주 반영). 마법 정의는 속도 · 크기 · 속성 · 자극 · 연출
	FGameplayEffectContextHandle Context = AbilitySystem->MakeEffectContext();
	Context.AddSourceObject(Definition);
	const TSubclassOf<UGameplayEffect> EffectClass = Definition->ImpactEffect ? Definition->ImpactEffect : TSubclassOf<UGameplayEffect>(UGrimGE_SpellDamage::StaticClass());
	FGameplayEffectSpecHandle Spec = AbilitySystem->MakeOutgoingSpec(EffectClass, 1.f, Context);
	if (Spec.IsValid())
	{
		Spec.Data->SetSetByCallerMagnitude(GrimMagicTags::SetByCaller_Damage, GrimHunterMath::GetDamage(*Def, bEnraged));
		if (Definition->Element.IsValid())
		{
			Spec.Data->AddDynamicAssetTag(Definition->Element);
		}
		if (Definition->SpellTag.IsValid())
		{
			Spec.Data->AddDynamicAssetTag(Definition->SpellTag);
		}
	}

	const FTransform SpawnTransform(Direction.Rotation(), Start);
	AGrimHunterProjectile* Projectile = GetWorld()->SpawnActorDeferred<AGrimHunterProjectile>(AGrimHunterProjectile::StaticClass(), SpawnTransform, this, this, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (!Projectile)
	{
		return false;
	}
	Projectile->InitSpell(Definition, AbilitySystem, Spec, nullptr);
	Projectile->FinishSpawning(SpawnTransform);
	UGrimSpellAbility::ExecuteSpellCue(AbilitySystem, GrimCueTags::Spell_Cast, Definition, this, Start, Direction);
	++CastCount;
#if !UE_BUILD_SHIPPING
	if (const float Dodge = GrimHunterLocal::CVarAutoDodge.GetValueOnGameThread(); Dodge > 0.f && Cast<APawn>(Goal) && Cast<APawn>(Goal)->GetPlayerState())
	{
		// 쏜 뒤에 옆으로 걸어 피한 것처럼(유도가 없으니 빗나가야 한다)
		TWeakObjectPtr<AActor> WeakGoal(Goal);
		GrimHunterLocal::bDodgeLeft = !GrimHunterLocal::bDodgeLeft;
		const FVector Side = FVector::CrossProduct(FVector::UpVector, Direction.GetSafeNormal2D()) * (GrimHunterLocal::bDodgeLeft ? -Dodge : Dodge);
		FTimerHandle DodgeTimer;
		GetWorldTimerManager().SetTimer(DodgeTimer, FTimerDelegate::CreateWeakLambda(this, [WeakGoal, Side]()
		{
			if (AActor* Live = WeakGoal.Get())
			{
				Live->SetActorLocation(Live->GetActorLocation() + Side, true);
				UE_LOG(LogGrimHunters, Display, TEXT("[Server] 시험 피하기: %s 를 옆으로 %.0f cm"), *Live->GetName(), Side.Size());
			}
		}), 0.1f, false);
	}
#endif
	UE_LOG(LogGrimHunters, Display, TEXT("[Server] 사냥꾼 %s 발사 %s → %s (%.0f m, 피해 %.1f)"), *GetName(), *Definition->GetName(), *GetNameSafe(Goal),
		FVector::Dist(Start, Aim) / 100.f, GrimHunterMath::GetDamage(*Def, bEnraged));
	return true;
}

void AGrimHunter::EndCastServer()
{
	if (!bCasting)
	{
		return;
	}
	bCasting = false;
	CastRep.bCasting = false;
	if (GetNetMode() != NM_DedicatedServer)
	{
		OnRep_Cast();
	}
	ForceNetUpdate();
}

FVector AGrimHunter::GetWandTip() const
{
	const UGrimHunterSettings* Settings = UGrimHunterSettings::Get();
	const USkeletalMeshComponent* Body = GetMesh();
	if (const AGrimWand* Wand = HeldWand.Get())
	{
		return Wand->GetMuzzleTransform().GetLocation();
	}
	FVector Hand = GetActorLocation() + GetActorForwardVector() * 30.f + FVector(0.f, 0.f, 40.f);
	if (Body && Body->GetSkeletalMeshAsset() && Body->GetBoneIndex(Settings->WandBone) != INDEX_NONE)
	{
		Hand = Body->GetSocketLocation(Settings->WandBone);
	}
	return Hand + GetActorRotation().RotateVector(Settings->WandTipOffset);
}

// ───────────────────────── 피해 · 쓰러짐 ─────────────────────────

void AGrimHunter::HandleHealthChanged(const FOnAttributeChangeData& Data)
{
	if (!HasAuthority() || bDown)
	{
		return;
	}
	AActor* InstigatorActor = nullptr;
	AActor* CauserActor = nullptr;
	if (Data.GEModData)
	{
		const FGameplayEffectContextHandle& Context = Data.GEModData->EffectSpec.GetEffectContext();
		InstigatorActor = Context.GetOriginalInstigator();
		CauserActor = Context.GetEffectCauser();
	}
	AActor* Body = UGrimCombatStateComponent::ResolveBody(CauserActor ? CauserActor : InstigatorActor);
	if (Data.NewValue < Data.OldValue && Body && Body != this && !Cast<AGrimHunter>(Body))
	{
		LastAttacker = Body;
		LastAttackedTime = GetWorld()->GetTimeSeconds();
		if (APlayerState* Damager = GrimHunterLocal::FindPlayerState(Body))
		{
			LastPlayerDamager = Damager;
		}
	}
	UE_LOG(LogGrimHunters, Display, TEXT("[Server] 사냥꾼 %s 체력 %.1f → %.1f (%s)"), *GetName(), Data.OldValue, Data.NewValue, *GetNameSafe(Body));
	if (Data.NewValue <= 0.f)
	{
		GoDownServer(Body);
	}
}

void AGrimHunter::ApplyDebugDamage(float Amount, AActor* Killer)
{
	if (!HasAuthority() || !AbilitySystem || bDown)
	{
		return;
	}
	if (Killer)
	{
		LastAttacker = Killer;
		LastAttackedTime = GetWorld()->GetTimeSeconds();
		if (APlayerState* Damager = GrimHunterLocal::FindPlayerState(Killer))
		{
			LastPlayerDamager = Damager;
		}
	}
	const float NewHealth = FMath::Max(0.f, GetHealth() - Amount);
	AbilitySystem->SetNumericAttributeBase(UGrimVitalAttributeSet::GetHealthAttribute(), NewHealth);
}

void AGrimHunter::GoDownServer(AActor* Killer)
{
	if (!HasAuthority() || bDown)
	{
		return;
	}
	bDown = true;
	SetStateServer(EGrimHunterState::Down);
	GetWorldTimerManager().ClearTimer(ThinkTimer);
	if (AbilitySystem)
	{
		AbilitySystem->CancelAllAbilities();
	}
	EndCastServer();
	if (UCharacterMovementComponent* MoveComponent = GetCharacterMovement())
	{
		MoveComponent->StopMovementImmediately();
		MoveComponent->DisableMovement();
	}
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	const FString PriorityName = LastPlayerDamager.IsValid() ? LastPlayerDamager->GetPlayerName() : FString(TEXT("없음"));
	UE_LOG(LogGrimHunters, Display, TEXT("[Server] 사냥꾼 쓰러짐 %s(%s) 친 이 %s · 전리품 먼저 %s"), *Kind.ToString(), *GetName(), *GetNameSafe(Killer), *PriorityName);
	SayServer(EGrimHunterLine::Down);
	if (GetNetMode() != NM_DedicatedServer)
	{
		OnRep_Down();
	}
	OnAnyHunterDown.Broadcast(this, Killer);
	ForceNetUpdate();
	GetWorldTimerManager().SetTimer(VanishTimer, this, &AGrimHunter::VanishServer, UGrimHunterSettings::Get()->VanishSeconds, false);
}

TArray<FGrimHunterLootDrop> AGrimHunter::RollLootServer(int32 Seed) const
{
	const FGrimHunterDef* Def = GetDef();
	const FGrimHunterLootRow* Row = Def ? UGrimHunterSettings::GetCatalog().FindLoot(Def->Loot) : nullptr;
	if (!Row)
	{
		return {};
	}
	FRandomStream Rng(Seed);
	TArray<FName> Skipped;
	TArray<FGrimHunterLootDrop> Drops = GrimHunterMath::RollLoot(*Row, Rng, UGrimHunterSettings::Get()->SolItem,
		[](FName Item) { return UGrimItemStatics::IsKnownItem(Item); }, &Skipped);
	for (const FName& Item : Skipped)
	{
		// 아직 없는 아이템(예: 마쿨라 책 — C 갈래가 만든다)은 떨어뜨리지 않는다. 오류가 아니다.
		UE_LOG(LogGrimHunters, Log, TEXT("[Server] 사냥꾼 전리품 %s: 아이템 표에 아직 없어 뺌"), *Item.ToString());
	}
	return Drops;
}

void AGrimHunter::VanishServer()
{
	if (!HasAuthority())
	{
		return;
	}
	LastLoot = RollLootServer(FMath::Rand());
	const FString PriorityKey = LastPlayerDamager.IsValid() ? FGrimPlayerIdentity::ResolveServerSide(LastPlayerDamager.Get()) : FString();
	const float PriorityWindow = UGrimItemSettings::Get()->OwnerPriorityWindow;
	const FVector Location = GetActorLocation();
	for (int32 Index = 0; Index < LastLoot.Num(); ++Index)
	{
		const FGrimHunterLootDrop& Drop = LastLoot[Index];
		const FVector Offset = FRotator(0.f, 360.f * Index / FMath::Max(1, LastLoot.Num()), 0.f).Vector() * 40.f;
		if (AGrimItemPickup* Pickup = UGrimItemStatics::SpawnPickup(GetWorld(), Drop.Item, Drop.Count, Location + Offset))
		{
			Pickup->SetOwnerPriority(PriorityKey, PriorityWindow);
		}
	}
	UE_LOG(LogGrimHunters, Display, TEXT("[Server] 사냥꾼 사라짐 %s(%s) 전리품=%s%s"), *Kind.ToString(), *GetName(), *GrimHunterLocal::DropsToString(LastLoot),
		PriorityKey.IsEmpty() ? TEXT("") : TEXT(" — 친 이 먼저"));
	SetLifeSpan(FMath::Max(0.1f, UGrimHunterSettings::Get()->DestroyDelay));
}

// ───────────────────────── 각 화면 ─────────────────────────

void AGrimHunter::OnRep_Cast()
{
	if (GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	if (AGrimFXPulse* Old = WandGlow.Get())
	{
		Old->Destroy();
		WandGlow = nullptr;
	}
	if (!CastRep.bCasting || bDown)
	{
		// 쏘기 전에 끊긴 시전이면 예고 고리도 거둔다(쏜 뒤면 고리는 맞는 때까지 그대로)
		AGrimThreatRing::ClearFrom(GetWorld(), this, true);
		return;
	}
	// 노리는 대상 머리 둘레 예고 고리(Q444 — 사냥꾼 볼트는 「막을 수 있음」)
	AGrimThreatRing::Show(GetWorld(), CastRep.Target, CastRep.Windup, CastRep.Guard, this);
	const UGrimHunterSettings* Settings = UGrimHunterSettings::Get();
	FGrimFXPulseSpec Spec;
	Spec.Shape = EGrimFXPulseShape::Sphere;
	Spec.StartSize = FVector(Settings->WandGlowStartSize);
	Spec.EndSize = FVector(Settings->WandGlowEndSize);
	Spec.Lifetime = FMath::Max(0.05f, CastRep.Windup);
	Spec.Glow = 10.f;
	Spec.LightIntensity = Settings->WandGlowLight;
	Spec.LightRadius = 250.f;
	if (AGrimFXPulse* Glow = AGrimFXPulse::Spawn(GetWorld(), Spec, GetWandTip(), GetActorForwardVector(), CastRep.Color))
	{
		const USkeletalMeshComponent* Body = GetMesh();
		if (AGrimWand* Wand = HeldWand.Get())
		{
			Glow->AttachToActor(Wand, FAttachmentTransformRules::KeepWorldTransform);
		}
		else if (Body && Body->GetBoneIndex(Settings->WandBone) != INDEX_NONE)
		{
			Glow->AttachToComponent(GetMesh(), FAttachmentTransformRules::KeepWorldTransform, Settings->WandBone);
		}
		WandGlow = Glow;
	}
	UE_LOG(LogGrimHunters, Display, TEXT("[%s] 사냥꾼 #%d 완드 빛 %.2f초"), GetNetMode() == NM_Client ? TEXT("Client") : TEXT("Server"), Serial, CastRep.Windup);
}

void AGrimHunter::OnRep_Speech()
{
	if (GetNetMode() != NM_DedicatedServer)
	{
		ShowSpeechLocal(SpeechRep.Line);
	}
}

void AGrimHunter::ShowSpeechLocal(EGrimHunterLine Line)
{
	const FGrimHunterDef* Def = GetDef();
	if (!Def || Def->GetLine(Line).IsEmpty())
	{
		return;
	}
	const UGrimHunterSettings* Settings = UGrimHunterSettings::Get();
	if (!Speech)
	{
		// 화면이 있는 게임에서만(전용 서버 · 테스트 월드에는 게임 인스턴스나 화면이 없다)
		if (GetNetMode() == NM_DedicatedServer || !GetWorld()->GetGameInstance() || !GetWorld()->GetGameViewport())
		{
			return;
		}
		Speech = NewObject<UWidgetComponent>(this, TEXT("Speech"));
		Speech->SetupAttachment(GetCapsuleComponent());
		Speech->SetWidgetSpace(EWidgetSpace::Screen);
		Speech->SetDrawAtDesiredSize(true);
		Speech->SetWidgetClass(UGrimHunterSpeechWidget::StaticClass());
		Speech->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Speech->RegisterComponent();
	}
	Speech->SetRelativeLocation(FVector(0.f, 0.f, Settings->SpeechHeight));
	Speech->SetVisibility(true);
	if (UGrimHunterSpeechWidget* Widget = Cast<UGrimHunterSpeechWidget>(Speech->GetUserWidgetObject()))
	{
		Widget->SetLine(FText::FromString(Def->GetLine(Line)));
	}
	SpeechHideTime = GetWorld()->GetTimeSeconds() + Settings->SpeechSeconds;
}

void AGrimHunter::OnRep_Down()
{
	if (!bDown || GetNetMode() == NM_DedicatedServer || VanishStartTime >= 0.0)
	{
		return;
	}
	VanishStartTime = GetWorld()->GetTimeSeconds();
	bVanishCurlStarted = false;
	bVanishEmbersPlayed = false;
	if (AGrimFXPulse* Glow = WandGlow.Get())
	{
		Glow->Destroy();
	}
	AGrimThreatRing::ClearFrom(GetWorld(), this, true);
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (MapMarker)
	{
		MapMarker->bVisibleOnMap = false;
	}
	UE_LOG(LogGrimHunters, Display, TEXT("[%s] 사냥꾼 #%d 쓰러짐 — 사라지는 연출 시작"), GetNetMode() == NM_Client ? TEXT("Client") : TEXT("Server"), Serial);
}

void AGrimHunter::TickVanishLocal(float DeltaSeconds)
{
	const UGrimHunterSettings* Settings = UGrimHunterSettings::Get();
	const float Total = FMath::Max(0.1f, Settings->VanishSeconds);
	const float T = static_cast<float>(GetWorld()->GetTimeSeconds() - VanishStartTime);
	const float KneelEnd = Total * Settings->KneelEnd;
	const float CurlEnd = Total * FMath::Max(Settings->KneelEnd, Settings->CurlEnd);
	USkeletalMeshComponent* Body = GetMesh();

	// ① 무릎: 몸이 가라앉고 위아래로 조금 눌린다
	const float Kneel = GrimHunterLocal::Ease(KneelEnd > 0.f ? T / KneelEnd : 1.f);
	FVector Scale(1.f, 1.f, 1.f - 0.2f * Kneel);
	FVector Location = MeshBaseLocation - FVector(0.f, 0.f, Settings->KneelDrop * Kneel);
	FRotator Rotation = MeshBaseRotation;

	// ② 한 점으로 말려듦: 돌며 0 으로 줄고, 어두운 껍질 빛이 안으로 접힌다
	if (T >= KneelEnd)
	{
		const float Curl = GrimHunterLocal::Ease(CurlEnd > KneelEnd ? (T - KneelEnd) / (CurlEnd - KneelEnd) : 1.f);
		Scale *= FMath::Square(1.f - Curl);
		Rotation.Yaw += Settings->CurlSpinDegrees * Curl * Curl;
		Location.Z += Settings->KneelDrop * 0.6f * Curl; // 말려드는 점은 가슴 높이
		if (!bVanishCurlStarted)
		{
			bVanishCurlStarted = true;
			FGrimFXPulseSpec Shell;
			Shell.Shape = EGrimFXPulseShape::Sphere;
			Shell.StartSize = FVector(220.f);
			Shell.EndSize = FVector(6.f);
			Shell.Lifetime = FMath::Max(0.05f, CurlEnd - KneelEnd);
			Shell.Glow = 8.f;
			Shell.RimMix = 1.f;
			Shell.LightIntensity = 3000.f;
			Shell.LightRadius = 400.f;
			AGrimFXPulse::Spawn(GetWorld(), Shell, GetActorLocation(), FVector::UpVector, Settings->VanishColor);
		}
	}
	Body->SetRelativeLocationAndRotation(Location, Rotation);
	Body->SetRelativeScale3D(Scale.ComponentMax(FVector(0.001f)));

	// ③ 사라진 자리에 어두운 불티 · 보라 섬광
	if (T >= CurlEnd && !bVanishEmbersPlayed)
	{
		bVanishEmbersPlayed = true;
		Body->SetVisibility(false, true);
		// 말풍선도 몸과 함께 거둔다 — 전에는 SpeechSeconds(3초)를 다 채워 사라진 뒤 1.5초까지 허공에 남았다(H 가 남김)
		SpeechHideTime = 0.0;
		if (Speech)
		{
			Speech->SetVisibility(false);
		}
		UE_LOG(LogGrimHunters, Display, TEXT("[%s] 사냥꾼 #%d 사라짐 %.2f초(몸 숨김 · 불티)"), GetNetMode() == NM_Client ? TEXT("Client") : TEXT("Server"), Serial, T);
		if (UNiagaraSystem* Embers = Settings->VanishEmbers.LoadSynchronous())
		{
			UNiagaraFunctionLibrary::SpawnSystemAtLocation(GetWorld(), Embers, GetActorLocation(), FRotator::ZeroRotator, FVector(1.5f));
		}
		FGrimFXPulseSpec Flash;
		Flash.Shape = EGrimFXPulseShape::Sphere;
		Flash.StartSize = FVector(10.f);
		Flash.EndSize = FVector(90.f);
		Flash.Lifetime = 0.25f;
		Flash.Glow = 12.f;
		Flash.LightIntensity = 6000.f;
		Flash.LightRadius = 500.f;
		AGrimFXPulse::Spawn(GetWorld(), Flash, GetActorLocation(), FVector::UpVector, Settings->VanishColor);
	}
}
