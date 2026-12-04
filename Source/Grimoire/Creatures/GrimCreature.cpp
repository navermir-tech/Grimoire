#include "Creatures/GrimCreature.h"
#include "Items/GrimItemStatics.h"
#include "Items/GrimItemPickup.h"
#include "Items/GrimItemSettings.h"
#include "Save/GrimPlayerIdentity.h"
#include "Creatures/GrimCreatureAIController.h"
#include "Creatures/GrimCreatureAttackAbility.h"
#include "Creatures/GrimCreatureSettings.h"
#include "Creatures/GrimCreatureSpecies.h"
#include "Creatures/GrimCreatureTags.h"
#include "Creatures/GrimEcosystemSubsystem.h"
#include "Creatures/GrimHabitatVolume.h"
#include "Creatures/GrimCreatureTamingComponent.h"
#include "Creatures/GrimMountComponent.h"
#include "Core/GrimAbilitySystemComponent.h"
#include "Core/GrimCombatStateComponent.h"
#include "Core/GrimGameplayTags.h"
#include "Interaction/GrimElementalStateComponent.h"
#include "Magic/GrimDamageExecution.h"
#include "Magic/GrimMagicEffects.h"
#include "Magic/GrimMagicTags.h"
#include "Magic/GrimSpellAbility.h"
#include "Quest/GrimQuestComponent.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "AbilitySystemComponent.h"
#include "GameplayEffectExtension.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/AssetManager.h"
#include "Misc/App.h"
#include "Engine/OverlapResult.h"
#include "Engine/StreamableManager.h"
#include "Engine/StaticMesh.h"
#include "Engine/SkeletalMesh.h"
#include "Animation/AnimSequence.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerState.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

namespace GrimCreatureLocal // 유니티 빌드에서 다른 파일의 도우미와 부딪히지 않게
{
	const TCHAR* RoleName(const AActor* Actor)
	{
		if (!Actor || !Actor->GetWorld())
		{
			return TEXT("?");
		}
		switch (Actor->GetWorld()->GetNetMode())
		{
		case NM_Client: return TEXT("Client");
		case NM_ListenServer: return TEXT("Server");
		case NM_DedicatedServer: return TEXT("Server");
		default: return TEXT("Standalone");
		}
	}

	UStaticMesh* LoadShape(EGrimCreatureShape Shape)
	{
		const TCHAR* Path = TEXT("/Engine/BasicShapes/Cube.Cube");
		switch (Shape)
		{
		case EGrimCreatureShape::Sphere: Path = TEXT("/Engine/BasicShapes/Sphere.Sphere"); break;
		case EGrimCreatureShape::Cylinder: Path = TEXT("/Engine/BasicShapes/Cylinder.Cylinder"); break;
		case EGrimCreatureShape::Cone: Path = TEXT("/Engine/BasicShapes/Cone.Cone"); break;
		default: break;
		}
		return LoadObject<UStaticMesh>(nullptr, Path);
	}

	FString DropsToString(const TArray<FGrimCreatureLootDrop>& Drops)
	{
		FString Out;
		for (const FGrimCreatureLootDrop& Drop : Drops)
		{
			Out += FString::Printf(TEXT("%s%s x%d"), Out.IsEmpty() ? TEXT("") : TEXT(", "), *Drop.ItemId.ToString(), Drop.Count);
		}
		return Out.IsEmpty() ? TEXT("없음") : Out;
	}

	APlayerState* FindPlayerState(AActor* Actor)
	{
		if (APlayerState* PlayerState = Cast<APlayerState>(Actor))
		{
			return PlayerState;
		}
		if (const APawn* Pawn = Cast<APawn>(Actor))
		{
			return Pawn->GetPlayerState();
		}
		if (const AController* Controller = Cast<AController>(Actor))
		{
			return Controller->PlayerState;
		}
		return nullptr;
	}

	const FName ColorParameter(TEXT("Color"));
}

AGrimCreature::AGrimCreature(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	// 틱은 종 행동이 필요한 종만 켠다(공중 유영 · 노래 · 튀어나오는 겉모습 — UpdateBehaviorTick).
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	bReplicates = true;
	SetReplicatingMovement(true);

	AIControllerClass = AGrimCreatureAIController::StaticClass();
	AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;
	bUseControllerRotationYaw = false;
	bUseControllerRotationPitch = false;
	bUseControllerRotationRoll = false;

	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		Move->bOrientRotationToMovement = true;
		Move->bUseControllerDesiredRotation = false;
		Move->RotationRate = FRotator(0.f, 540.f, 0.f);
		Move->MaxWalkSpeed = 200.f;
		Move->GetNavAgentPropertiesRef().bCanSwim = true;
		// 내비 메시 없이 곧게 달리므로 낭떠러지(발판 끝)에서 멈춘다.
		Move->bCanWalkOffLedges = false;
		Move->bCanWalkOffLedgesWhenCrouching = false;
	}
	GetCapsuleComponent()->InitCapsuleSize(30.f, 30.f);
	if (USkeletalMeshComponent* SkeletalMesh = GetMesh())
	{
		// 스켈레탈 메시는 아직 없다 — 기본 도형 부위(BodyRoot)가 몸이다.
		SkeletalMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		SkeletalMesh->SetVisibility(false);
	}

	AbilitySystem = CreateDefaultSubobject<UGrimAbilitySystemComponent>(TEXT("AbilitySystem"));
	AbilitySystem->SetIsReplicated(true);
	AbilitySystem->SetReplicationMode(EGameplayEffectReplicationMode::Minimal);
	VitalAttributes = CreateDefaultSubobject<UGrimVitalAttributeSet>(TEXT("VitalAttributes"));

	ElementalState = CreateDefaultSubobject<UGrimElementalStateComponent>(TEXT("ElementalState"));

	BodyRoot = CreateDefaultSubobject<USceneComponent>(TEXT("BodyRoot"));
	BodyRoot->SetupAttachment(GetCapsuleComponent());

	// 길들이기 · 탑승(갈래 T)
	Taming = CreateDefaultSubobject<UGrimCreatureTamingComponent>(TEXT("Taming"));
	Mount = CreateDefaultSubobject<UGrimMountComponent>(TEXT("Mount"));
	CombatState = CreateDefaultSubobject<UGrimCombatStateComponent>(TEXT("CombatState"));
}

AGrimCreature* AGrimCreature::SpawnCreature(UWorld* World, UGrimCreatureSpecies* InSpecies, const FGrimCreatureInstance& InInstance, const FVector& FootLocation, float Yaw, float HealthRatio, AGrimHabitatVolume* InHabitat, int32 InHerdId)
{
	if (!World || !InSpecies || World->GetNetMode() == NM_Client)
	{
		return nullptr;
	}
	const float HalfHeight = InSpecies->CapsuleHalfHeight * FMath::Max(0.1f, InInstance.SizeScale);
	const FTransform Transform(FRotator(0.f, Yaw, 0.f), FootLocation + FVector(0.f, 0.f, HalfHeight + 2.f));
	AGrimCreature* Creature = World->SpawnActorDeferred<AGrimCreature>(AGrimCreature::StaticClass(), Transform, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
	if (!Creature)
	{
		return nullptr;
	}
	Creature->InitCreature(InSpecies, InInstance, HealthRatio, InHabitat, InHerdId);
	Creature->FinishSpawning(Transform);
	return Creature;
}

void AGrimCreature::InitCreature(UGrimCreatureSpecies* InSpecies, const FGrimCreatureInstance& InInstance, float InHealthRatio, AGrimHabitatVolume* InHabitat, int32 InHerdId)
{
	Species = InSpecies;
	Instance = InInstance;
	InitialHealthRatio = FMath::Clamp(InHealthRatio, 0.01f, 1.f);
	Habitat = InHabitat;
	HerdId = InHerdId;
	if (Species && ElementalState)
	{
		// 두 속성 생물은 두 속성의 재료 태그를 함께 가진다(R35 — 불 · 풀이면 타기도 쉽고 물도 빨아들인다).
		ElementalState->Material = UGrimCreatureSettings::Get()->GetMaterialsForElements(Species->PrimaryElement, Species->SecondaryElement);
	}
	// 모양 · 태그는 BeginPlay 에서(컴포넌트 등록 뒤).
}

// ───────────────────────── 생명 주기 ─────────────────────────

void AGrimCreature::BeginPlay()
{
	Super::BeginPlay();
	AbilitySystem->InitAbilityActorInfo(this, this);
	ApplySpeciesLocal();

	if (HasAuthority())
	{
		HomeLocation = GetActorLocation();
		ApplySpeciesServer();
		ElementalState->OnStateChangedNative.AddUObject(this, &AGrimCreature::HandleElementalStateChanged);
		if (UGrimEcosystemSubsystem* Ecosystem = GetWorld()->GetSubsystem<UGrimEcosystemSubsystem>())
		{
			Ecosystem->RegisterCreature(this);
		}
	}
}

void AGrimCreature::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearAllTimersForObject(this);
		if (UGrimEcosystemSubsystem* Ecosystem = World->GetSubsystem<UGrimEcosystemSubsystem>())
		{
			Ecosystem->UnregisterCreature(this);
		}
	}
	if (AbilitySystem && HealthChangedHandle.IsValid())
	{
		AbilitySystem->GetGameplayAttributeValueChangeDelegate(UGrimVitalAttributeSet::GetHealthAttribute()).Remove(HealthChangedHandle);
	}
	Super::EndPlay(EndPlayReason);
}

void AGrimCreature::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AGrimCreature, Species);
	DOREPLIFETIME(AGrimCreature, Instance);
	DOREPLIFETIME(AGrimCreature, AIState);
	DOREPLIFETIME(AGrimCreature, bShadowHidden);
	DOREPLIFETIME(AGrimCreature, Death);
	DOREPLIFETIME(AGrimCreature, CryCount);
}

UAbilitySystemComponent* AGrimCreature::GetAbilitySystemComponent() const
{
	return AbilitySystem;
}

// ───────────────────────── 종 · 개체 적용 ─────────────────────────

void AGrimCreature::ApplySpeciesLocal()
{
	// 복제가 BeginPlay 보다 먼저 오면 BeginPlay 가 다시 부른다.
	if (!Species || !Instance.IsValid() || !(HasActorBegunPlay() || IsActorBeginningPlay()))
	{
		return;
	}
	const float Size = FMath::Max(0.1f, Instance.SizeScale);
	GetCapsuleComponent()->SetCapsuleSize(Species->CapsuleRadius * Size, Species->CapsuleHalfHeight * Size);
	BodyRoot->SetRelativeScale3D(FVector(Size));

	if (!bLocalSpeciesApplied && AbilitySystem)
	{
		bLocalSpeciesApplied = true;
		// 속성 태그(서버 · 클라이언트 각자 — 종에서 정해지므로 복제하지 않는다). 부속성은 SubElement 표지를 함께 단다(Q35 주 · 부 구분).
		if (Species->PrimaryElement.IsValid())
		{
			AbilitySystem->AddLooseGameplayTag(Species->PrimaryElement);
		}
		if (Species->SecondaryElement.IsValid())
		{
			AbilitySystem->AddLooseGameplayTag(Species->SecondaryElement);
			const FGameplayTag Marker = UGrimDamageExecution::GetSecondaryMarkerTag(Species->SecondaryElement);
			if (Marker.IsValid())
			{
				AbilitySystem->AddLooseGameplayTag(Marker);
			}
		}
		AbilitySystem->AddLooseGameplayTags(Species->AbilityTags);
		if (Instance.bGiant)
		{
			AbilitySystem->AddLooseGameplayTag(GrimCreatureTags::Creature_Ability_GiantRoar);
		}
	}

	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		if (Species->WaterMovement == EGrimCreatureWaterMovement::RunOnSurface)
		{
			// 물 위 달리기 자리: 물 볼륨 안에서 수면으로 떠올라 달리기 속도로 헤엄친다(탑승 · 진짜 수면 이동 모드는 다음 묶음).
			const FGrimCreatureAbilityTuning& Abilities = UGrimCreatureSettings::Get()->Abilities;
			Move->Buoyancy = Abilities.WaterRunBuoyancy;
			Move->MaxSwimSpeed = Species->RunSpeed * Abilities.WaterRunSpeedScale;
		}
	}

	BuildBodyParts();
	RefreshBodyVisibility();
	RefreshPose();

	if (!bLoggedAppear)
	{
		bLoggedAppear = true;
		FString Colors;
		for (const FGrimCreatureRegionColor& Color : Instance.Colors)
		{
			Colors += FString::Printf(TEXT("%s%s%s"), Colors.IsEmpty() ? TEXT("") : TEXT(","), *Color.Color.ToFColor(true).ToHex(), Color.bMutant ? TEXT("*") : TEXT(""));
		}
		UE_LOG(LogGrimCreatures, Display, TEXT("[%s] 생물 나타남 %s seed=%d %s 크기=%.2f%s%s 색=%s"),
			GrimCreatureLocal::RoleName(this), *Instance.SpeciesId.ToString(), Instance.Seed,
			Instance.Sex == EGrimCreatureSex::Male ? TEXT("수") : TEXT("암"), Instance.SizeScale,
			Instance.bGiant ? TEXT(" 거대") : TEXT(""), Instance.bMutant ? TEXT(" 돌연변이") : TEXT(""), *Colors);
	}
}

void AGrimCreature::BuildBodyParts()
{
	if (!Species || GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	if (BuiltForSpecies == Species->GetFName() && BuiltForSeed == Instance.Seed)
	{
		return;
	}
	// 진짜 메시 몸(CustomMesh)은 비동기로 싣고 다 실린 뒤 다시 만든다 — 15만 면 메시 · 2K 텍스처를 스폰 때 동기로 실으면
	// 리슨 서버가 멈칫해 그 사이 예약된 명령 · 덤프 차례가 뒤섞였다(2026-11-30 net_check_creatures, 기본 도형 몸이면 통과)
	// 그리지 않는 프로세스(-nullrhi 점검 · 헤드리스)에서는 진짜 메시를 싣지 않는다 — 몸 부위는 충돌 없는 그림일 뿐이라
	// 무거운 메시 · 텍스처를 싣는 동안의 멈칫이 2인 점검의 시간표만 흔들었다
	const bool bCanRender = FApp::CanEverRender();
	// 리깅 몸(Q253 — 스켈레탈 메시 + 걷기)이 있으면 부위 대신 그것 하나. 그리지 않는 프로세스는 메시 부위처럼 싣지 않는다.
	// 리깅 몸은 GetRigBody() — 이 PC 에 로컬 전용 몸이 있으면 그것(보이는 것만 바뀜, docs/systems/creatures 「로컬 전용 리깅 몸」)
	const bool bRigBody = bCanRender && Species->GetRigBody().IsSet();
	TArray<FSoftObjectPath> Pending;
	if (bRigBody)
	{
		const FGrimCreatureRigBody& Rig = Species->GetRigBody();
		for (const FSoftObjectPath& Path : { Rig.Mesh.ToSoftObjectPath(), Rig.FemaleMesh.ToSoftObjectPath(), Rig.WalkAnim.ToSoftObjectPath(),
			Rig.IdleAnim.ToSoftObjectPath(), Rig.RunAnim.ToSoftObjectPath(), Rig.DeathAnim.ToSoftObjectPath(),
			Rig.FlapAnim.ToSoftObjectPath(), Rig.GlideAnim.ToSoftObjectPath(), Rig.TakeoffAnim.ToSoftObjectPath(), Rig.LandAnim.ToSoftObjectPath() })
		{
			if (Path.IsValid() && !Path.ResolveObject())
			{
				Pending.AddUnique(Path);
			}
		}
	}
	for (const FGrimCreatureBodyPart& Part : Species->BodyParts)
	{
		if (!bRigBody && bCanRender && !Part.CustomMesh.IsNull() && !Part.CustomMesh.IsValid())
		{
			Pending.AddUnique(Part.CustomMesh.ToSoftObjectPath());
		}
	}
	if (!Pending.IsEmpty())
	{
		TWeakObjectPtr<AGrimCreature> WeakThis(this);
		UAssetManager::GetStreamableManager().RequestAsyncLoad(Pending, FStreamableDelegate::CreateLambda([WeakThis]()
		{
			if (AGrimCreature* Self = WeakThis.Get())
			{
				Self->BuildBodyParts();
				Self->RefreshBodyVisibility();
				Self->RefreshPose();
			}
		}));
		return;
	}
	for (UStaticMeshComponent* PartMesh : BodyPartMeshes)
	{
		if (PartMesh)
		{
			PartMesh->DestroyComponent();
		}
	}
	BodyPartMeshes.Reset();
	BodyPartMaterials.Reset();
	BodyPartIndices.Reset();
	if (RigBodyMesh)
	{
		RigBodyMesh->DestroyComponent();
		RigBodyMesh = nullptr;
	}
	RigAnimMode = -1;

	if (bRigBody)
	{
		BuildRigBody();
	}
	for (int32 PartIndex = 0; PartIndex < Species->BodyParts.Num() && !bRigBody; ++PartIndex)
	{
		const FGrimCreatureBodyPart& Part = Species->BodyParts[PartIndex];
		// 성별 부위(뿔 · 갈기)는 그 성별에만 만든다.
		if (!GrimCreatureMath::IsPartForSex(Part.Sex, Instance.Sex))
		{
			continue;
		}
		// 진짜 메시(CustomMesh)가 있으면 기본 도형 대신 그것 — 재질은 메시 것 그대로(색 영역을 칠하지 않는다)
		const bool bCustomMesh = !Part.CustomMesh.IsNull();
		if (bCustomMesh && !bCanRender)
		{
			continue;
		}
		UStaticMesh* Shape = bCustomMesh ? Part.CustomMesh.Get() : GrimCreatureLocal::LoadShape(Part.Shape);
		if (!Shape)
		{
			continue;
		}
		UStaticMeshComponent* PartMesh = NewObject<UStaticMeshComponent>(this, *FString::Printf(TEXT("Part_%s_%d"), *Part.PartName.ToString(), PartIndex));
		PartMesh->SetupAttachment(BodyRoot);
		PartMesh->SetStaticMesh(Shape);
		PartMesh->SetRelativeLocation(Part.Location);
		PartMesh->SetRelativeRotation(Part.Rotation);
		PartMesh->SetRelativeScale3D(Part.Scale);
		PartMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		PartMesh->SetGenerateOverlapEvents(false);
		PartMesh->SetCanEverAffectNavigation(false);
		PartMesh->RegisterComponent();

		// 기본 도형의 슬롯 재질은 엔진에 따라 DefaultMaterial(색 파라미터 없음)로 풀린다 — 색을 받는 BasicShapeMaterial 로 직접 만든다(2026-11-30)
		UMaterialInterface* ShapeMaterial = bCustomMesh ? nullptr : LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
		UMaterialInstanceDynamic* Material = bCustomMesh ? nullptr : UMaterialInstanceDynamic::Create(ShapeMaterial ? ShapeMaterial : PartMesh->GetMaterial(0), this);
		if (Material)
		{
			const FLinearColor Color = Instance.Colors.IsValidIndex(Part.ColorRegion) ? Instance.Colors[Part.ColorRegion].Color : FLinearColor(0.5f, 0.5f, 0.5f);
			Material->SetVectorParameterValue(GrimCreatureLocal::ColorParameter, Color);
			PartMesh->SetMaterial(0, Material);
		}
		if (bCustomMesh)
		{
			ApplyMeshVariation(PartMesh);
		}
		BodyPartMeshes.Add(PartMesh);
		BodyPartMaterials.Add(Material);
		BodyPartIndices.Add(PartIndex);
	}
	BuiltForSpecies = Species->GetFName();
	BuiltForSeed = Instance.Seed;
	// 꼬리 물결(공중 유영 종) 기준 — 부위의 처음 자리와 몸 뒤쪽 길이
	BodyPartBaseLocations.Reset();
	TailLength = 0.f;
	for (const UStaticMeshComponent* PartMesh : BodyPartMeshes)
	{
		const FVector Base = PartMesh ? PartMesh->GetRelativeLocation() : FVector::ZeroVector;
		BodyPartBaseLocations.Add(Base);
		TailLength = FMath::Max(TailLength, -Base.X);
	}
	UpdateBehaviorTick();
}

void AGrimCreature::BuildRigBody()
{
	const FGrimCreatureRigBody& Rig = Species->GetRigBody();
	RigFlightMode = -1;
	USkeletalMesh* RigMesh = GetRigMeshForLook();
	if (!RigMesh)
	{
		UE_LOG(LogGrimCreatures, Warning, TEXT("[%s] 리깅 몸을 못 실음 %s"), *GetName(), *Rig.Mesh.ToString());
		return;
	}
	RigBodyAssets = { Rig.Mesh.Get(), Rig.FemaleMesh.Get(), Rig.WalkAnim.Get(), Rig.IdleAnim.Get(), Rig.RunAnim.Get(), Rig.DeathAnim.Get(),
		Rig.FlapAnim.Get(), Rig.GlideAnim.Get(), Rig.TakeoffAnim.Get(), Rig.LandAnim.Get() };
	RigBodyMesh = NewObject<USkeletalMeshComponent>(this, TEXT("RigBody"));
	RigBodyMesh->SetupAttachment(BodyRoot);
	RigBodyMesh->SetSkeletalMeshAsset(RigMesh);
	RigBodyMesh->SetRelativeLocation(Rig.Location);
	RigBodyMesh->SetRelativeRotation(Rig.Rotation);
	RigBodyMesh->SetRelativeScale3D(FVector(Rig.Scale));
	RigBodyMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	RigBodyMesh->SetGenerateOverlapEvents(false);
	RigBodyMesh->SetCanEverAffectNavigation(false);
	// 안 그려지면(화면 밖 · 그림자 걸음) 뼈 계산을 건너뛰고, 멀면 갱신을 듬성듬성(URO) — 활성 40 마리(Q307)
	RigBodyMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
	RigBodyMesh->bEnableUpdateRateOptimizations = true;
	// 경계는 메시의 가져온 경계(쉰 자세 — 꼭 맞음)를 쓴다. 물리 애셋 몸체로 매 프레임 재면 발 아래로 넉넉해 땅 붙이기(RefreshPose)가
	// 그만큼 몸을 띄웠다(12-01 확인 맵 — 발과 그림자 사이 틈). 매 프레임 경계 계산도 빠진다.
	RigBodyMesh->bComponentUseFixedSkelBounds = true;
	RigBodyMesh->SetAnimationMode(EAnimationMode::AnimationSingleNode);
	RigBodyMesh->RegisterComponent();
	ApplyMeshVariation(RigBodyMesh);
	TickRigAnimation();
}

namespace GrimCreatureLocal
{
	// 전후 비교(QA-CRE — docs/art/creature-3d 「개체 색 · 성별」): 0 이면 진짜 메시 몸이 종 그대로(개체 색 · 성별 부풀림 없음).
	// 바꾸면 그 프로세스의 모든 생물에 다시 넣어 같은 개체를 전후로 찍을 수 있다.
	void RefreshAllMeshVariation()
	{
			if (!GEngine)
			{
				return;
			}
			for (const FWorldContext& Context : GEngine->GetWorldContexts())
			{
				if (UWorld* World = Context.World())
				{
					for (TActorIterator<AGrimCreature> It(World); It; ++It)
					{
						It->RefreshMeshVariation();
					}
				}
			}
	}

	static TAutoConsoleVariable<int32> CVarMeshVariation(TEXT("Grim.Creature.MeshVariation"), 1,
		TEXT("진짜 메시 몸 개체 색 · 성별 부풀림 · 암컷 몸(Q254 · Q342) 1 켬 / 0 끔(전후 비교)"),
		FConsoleVariableDelegate::CreateLambda([](IConsoleVariable*) { RefreshAllMeshVariation(); }));

	// 그림 확인용: 같은 개체를 수컷 · 암컷 겉모습으로(성별 부풀림 · 암컷 몸만 — 개체 기록 · 게임 규칙은 그대로). 0 개체 그대로 · 1 수 · 2 암
	static TAutoConsoleVariable<int32> CVarMeshSexOverride(TEXT("Grim.Creature.MeshSexOverride"), 0,
		TEXT("진짜 메시 몸 성별 겉모습만 바꿔 보기(Q342 전후) 0 그대로 · 1 수컷 · 2 암컷"),
		FConsoleVariableDelegate::CreateLambda([](IConsoleVariable*) { RefreshAllMeshVariation(); }));
}

bool AGrimCreature::IsMaleLook() const
{
	const int32 SexOverride = GrimCreatureLocal::CVarMeshSexOverride.GetValueOnGameThread();
	return SexOverride == 1 || (SexOverride != 2 && Instance.Sex == EGrimCreatureSex::Male);
}

USkeletalMesh* AGrimCreature::GetRigMeshForLook() const
{
	if (!Species)
	{
		return nullptr;
	}
	const FGrimCreatureRigBody& Rig = Species->GetRigBody();
	const bool bOn = GrimCreatureLocal::CVarMeshVariation.GetValueOnGameThread() != 0;
	USkeletalMesh* Female = Rig.FemaleMesh.Get();
	return (bOn && Female && !IsMaleLook()) ? Female : Rig.Mesh.Get();
}

void AGrimCreature::RefreshMeshVariation()
{
	// 겉모습 성별이 바뀌면(콘솔) 리깅 몸 메시를 바꾸고 애님을 다시 건다
	if (RigBodyMesh)
	{
		USkeletalMesh* Want = GetRigMeshForLook();
		if (Want && RigBodyMesh->GetSkeletalMeshAsset() != Want)
		{
			RigBodyMesh->SetSkeletalMeshAsset(Want);
			RigAnimMode = -1;
			TickRigAnimation();
		}
	}
	// 진짜 메시 부위(CustomMesh)는 색 MID 가 없다(BodyPartMaterials 의 같은 자리가 nullptr) — 기본 도형 부위는 건너뛴다
	for (int32 i = 0; i < BodyPartMeshes.Num(); ++i)
	{
		if (BodyPartMeshes[i] && BodyPartMaterials.IsValidIndex(i) && !BodyPartMaterials[i])
		{
			ApplyMeshVariation(BodyPartMeshes[i]);
		}
	}
	ApplyMeshVariation(RigBodyMesh);
}

void AGrimCreature::ApplyMeshVariation(UPrimitiveComponent* BodyMesh) const
{
	if (!BodyMesh || !Species)
	{
		return;
	}
	const bool bOn = GrimCreatureLocal::CVarMeshVariation.GetValueOnGameThread() != 0;
	const bool bMale = IsMaleLook();
	if (!bOn)
	{
		BodyMesh->SetCustomPrimitiveDataVector3(0, FVector::ZeroVector);
		BodyMesh->SetCustomPrimitiveDataFloat(3, 0.f);
		BodyMesh->SetCustomPrimitiveDataFloat(4, 0.f);
		return;
	}
	// 재질 M_GrimCreature 의 커스텀 프리미티브 데이터(Scripts/Creatures/make_creature_materials.py) — 개체마다 MID 를 만들지 않아
	// 나나이트 재질 묶음이 갈라지지 않는다. 0~2 털 색조 곱 − 1 · 3 마스크 안 색상 돌림 · 4 성별 부풀림(cm)
	const FGrimCreatureMeshVariation& Variation = Species->MeshVariation;
	auto Pick = [this](int32 Region, FLinearColor& OutColor, FLinearColor& OutReference)
	{
		if (!Species->ColorRegions.IsValidIndex(Region) || !Instance.Colors.IsValidIndex(Region) || Species->ColorRegions[Region].BasePalette.IsEmpty())
		{
			return false;
		}
		OutColor = Instance.Colors[Region].Color;
		OutReference = Species->ColorRegions[Region].BasePalette[0];
		return true;
	};
	FVector TintDelta = FVector::ZeroVector;
	float HueShift = 0.f;
	FLinearColor Color;
	FLinearColor Reference;
	if (Pick(Variation.BodyTintRegion, Color, Reference))
	{
		const FLinearColor Tint = GrimCreatureMath::CalcMeshBodyTint(Color, Reference, Variation.TintStrength, Variation.TintMin, Variation.TintMax);
		TintDelta = FVector(Tint.R - 1.f, Tint.G - 1.f, Tint.B - 1.f);
	}
	if (Pick(Variation.MaskHueRegion, Color, Reference))
	{
		HueShift = GrimCreatureMath::CalcMeshHueShift(Color, Reference);
	}
	const float Puff = (bMale ? Variation.MaleSexPuff : Variation.FemaleSexPuff) * FMath::Max(0.1f, Instance.SizeScale);
	BodyMesh->SetCustomPrimitiveDataVector3(0, TintDelta);
	BodyMesh->SetCustomPrimitiveDataFloat(3, HueShift);
	BodyMesh->SetCustomPrimitiveDataFloat(4, Puff);
}

FBox AGrimCreature::GetBodyBounds() const
{
	FBox Box(ForceInit);
	for (const UStaticMeshComponent* PartMesh : BodyPartMeshes)
	{
		if (PartMesh)
		{
			Box += PartMesh->Bounds.GetBox();
		}
	}
	if (RigBodyMesh)
	{
		// 컴포넌트의 Bounds 가 아니라 쉰 자세 경계를 쓴다 — Bounds 는 뿌리 뼈 이동을 따라 움직여, 뿌리 뼈를 올리는 동작(날갯짓 · 활공) 중에
		// 상태가 바뀌면 땅 붙이기(RefreshPose)가 그만큼 몸을 묻었다(12-04 볼퍼팅어 착지 뒤 묻힘 · 번개매). 뿌리 뼈가 안 움직이면 두 값은 같다
		const USkeletalMesh* RigMesh = RigBodyMesh->GetSkeletalMeshAsset();
		Box += RigMesh ? GrimCreatureMath::CalcRestBodyBox(RigMesh->GetBounds(), RigBodyMesh->GetComponentTransform()) : RigBodyMesh->Bounds.GetBox();
	}
	return Box;
}

void AGrimCreature::TickRigAnimation()
{
	if (!RigBodyMesh || !Species)
	{
		return;
	}
	const FGrimCreatureRigBody& Rig = Species->GetRigBody();
	UAnimSequence* Walk = Rig.WalkAnim.Get();
	UAnimSequence* Idle = Rig.IdleAnim.Get();
	UAnimSequence* Run = Rig.RunAnim.Get();
	UAnimSequence* DeathClip = Rig.DeathAnim.Get();
	const float Size = Instance.IsValid() ? Instance.SizeScale : 1.f;
	const float Speed = GetVelocity().Size2D();
	const bool bStill = AIState == EGrimCreatureAIState::Sleep || AIState == EGrimCreatureAIState::Buried;
	// 나는 동작(새) — 네 칸이 다 비면 Flight 는 늘 0 이라 아래가 넣기 전과 똑같이 돈다. 「공중」 = 이동 모드 Flying(행동 코드가 정한다 — 여기서는 읽기만)
	int32 Flight = 0;
	UAnimSequence* FlightClips[5] = { nullptr, Rig.FlapAnim.Get(), Rig.GlideAnim.Get(), Rig.TakeoffAnim.Get(), Rig.LandAnim.Get() };
	const float Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
	if (!Death.bDead && Rig.HasFlightAnims())
	{
		const UCharacterMovementComponent* Move = GetCharacterMovement();
		const bool bAirborne = Move && Move->MovementMode == MOVE_Flying;
		Flight = GrimCreatureMath::CalcRigFlightMode(RigFlightMode, bAirborne, -GetVelocity().Z, Rig.GlideDescendSpeed, Now >= RigOneShotEnd,
			FlightClips[1] != nullptr, FlightClips[2] != nullptr, FlightClips[3] != nullptr, FlightClips[4] != nullptr);
		RigFlightMode = static_cast<int8>(Flight);
	}
	// 3 죽음 · 2 달리기 · 1 걷기 · 0 멈춤(Q340) · 4 날갯짓 · 5 활공 · 6 이륙 · 7 착지
	const int8 Mode = Death.bDead ? 3 : (Flight > 0 ? static_cast<int8>(3 + Flight)
		: (bStill ? 0 : static_cast<int8>(GrimCreatureMath::CalcRigGait(Speed, Rig.IdleSpeed, Rig.RunMinSpeed, Run != nullptr))));
	if (Mode != RigAnimMode)
	{
		RigAnimMode = Mode;
		if (Mode >= 4)
		{
			UAnimSequence* Clip = FlightClips[Mode - 3];
			const bool bLoop = Mode <= 5;
			RigBodyMesh->PlayAnimation(Clip, bLoop);  // 이륙 · 착지는 한 번 — 끝나는 시각으로 다음 상태를 정한다(안 그려져 포즈가 멈춰 있어도 넘어간다)
			RigBodyMesh->SetPlayRate(1.f);  // 걷기 재생 배율(멈춤 애님이 없는 종은 0)이 남아 있지 않게 — 한 번 재생의 끝 시각도 1 배속으로 센다
			if (!bLoop)
			{
				RigOneShotEnd = Now + Clip->GetPlayLength();
			}
		}
		else if (Mode == 3 && DeathClip)
		{
			RigBodyMesh->PlayAnimation(DeathClip, false);  // 끝 프레임에 멈춘다
		}
		else if (Mode == 2)
		{
			RigBodyMesh->PlayAnimation(Run, true);
		}
		else if (Mode == 1 && Walk)
		{
			RigBodyMesh->PlayAnimation(Walk, true);
		}
		else if (Idle && Mode != 3)
		{
			RigBodyMesh->PlayAnimation(Idle, true);
		}
		else if (Walk)
		{
			// 멈춤 애님이 없으면 걷기 첫 프레임에 선다(죽어 누운 몸도 걸음 중간에서 굳지 않게)
			RigBodyMesh->PlayAnimation(Walk, false);
			RigBodyMesh->SetPosition(0.f, false);
			RigBodyMesh->SetPlayRate(0.f);
		}
	}
	if (Mode == 1)
	{
		RigBodyMesh->SetPlayRate(GrimCreatureMath::CalcWalkPlayRate(Speed, Rig.WalkAnimSpeed, Size, Rig.IdleSpeed, Rig.MinPlayRate, Rig.MaxPlayRate));
	}
	else if (Mode == 2)
	{
		RigBodyMesh->SetPlayRate(GrimCreatureMath::CalcWalkPlayRate(Speed, Rig.RunAnimSpeed, Size, 0.f, Rig.MinPlayRate, Rig.MaxPlayRate));
	}
}

void AGrimCreature::RefreshBodyVisibility()
{
	if (!Species)
	{
		return;
	}
	const bool bHide = bShadowHidden && !Death.bDead;
	if (RigBodyMesh)
	{
		// 리깅 몸은 한 덩어리라 불씨 눈만 남기지 못한다(눈은 색 마스크 발광 — 숨으면 함께 사라짐)
		RigBodyMesh->SetVisibility(!bHide);
	}
	for (int32 i = 0; i < BodyPartMeshes.Num(); ++i)
	{
		UStaticMeshComponent* PartMesh = BodyPartMeshes[i];
		if (!PartMesh)
		{
			continue;
		}
		const int32 PartIndex = BodyPartIndices.IsValidIndex(i) ? BodyPartIndices[i] : INDEX_NONE;
		const bool bKeep = Species->BodyParts.IsValidIndex(PartIndex) && Species->BodyParts[PartIndex].bVisibleWhenHidden;
		PartMesh->SetVisibility(!bHide || bKeep);
	}
}

void AGrimCreature::RefreshPose()
{
	if (!BodyRoot)
	{
		return;
	}
	const float Size = Instance.IsValid() ? FMath::Max(0.1f, Instance.SizeScale) : 1.f;
	// 진짜 메시 몸(CustomMesh — docs/art/creature-3d 「게임 안 메시 교체」)은 기준점이 발이라 캡슐 가운데를 축으로 돌리거나 누르면 뜬다.
	const bool bMeshBody = RigBodyMesh || (Species && Species->BodyParts.ContainsByPredicate([](const FGrimCreatureBodyPart& Part) { return !Part.CustomMesh.IsNull(); }));
	TickRigAnimation();
	BodyRoot->SetRelativeLocation(FVector::ZeroVector);
	// 리깅 몸에 죽기 애님(Q340 — 쓰러져 눕는 동작)이 있으면 몸을 따로 눕히거나 내리지 않는다
	const bool bDeathClip = RigBodyMesh && Species && !Species->GetRigBody().DeathAnim.IsNull();
	if (Death.bDead && !bDeathClip)
	{
		// 옆으로 눕는다.
		BodyRoot->SetRelativeRotation(FRotator(0.f, 0.f, 90.f));
		BodyRoot->SetRelativeScale3D(FVector(Size));
	}
	else if (AIState == EGrimCreatureAIState::Sleep && !bMeshBody)
	{
		// 웅크린다(기본 도형 몸만 — 메시 몸을 누르면 납작해지고 발이 뜬다, 리깅 뒤 눕는 동작으로).
		BodyRoot->SetRelativeRotation(FRotator::ZeroRotator);
		BodyRoot->SetRelativeScale3D(FVector(Size, Size, Size * 0.7f));
	}
	else
	{
		BodyRoot->SetRelativeRotation(FRotator::ZeroRotator);
		BodyRoot->SetRelativeScale3D(FVector(Size));
	}
	if (bMeshBody)
	{
		// 어느 자세든 부위들의 가장 낮은 점을 캡슐 바닥(땅)에 붙인다 — 누운 몸이 떠 보이던 것(2026-11-30), 잠든 켈피 발굽이 뜨던 것(메인 검수)
		const FBox Box = GetBodyBounds();
		if (Box.IsValid)
		{
			float Ground = GetActorLocation().Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
			// 캐릭터 이동은 캡슐을 바닥에서 조금(1 ~ 2 cm) 띄워 둔다 — 발굽이 그만큼 떠 보이지 않게 그 거리만큼 내린다
			const UCharacterMovementComponent* Move = GetCharacterMovement();
			if (Move && Move->CurrentFloor.bBlockingHit)
			{
				Ground -= Move->CurrentFloor.FloorDist;
			}
			// 누운 몸: 경계 상자가 실제 옆구리보다 넓어 상자 바닥을 땅에 붙이면 뜬다 — 상자 높이의 일부만큼 더 내린다(설정 DeadMeshSinkRatio)
			const float Sink = (Death.bDead && !bDeathClip) ? (Box.Max.Z - Box.Min.Z) * UGrimCreatureSettings::Get()->DeadMeshSinkRatio : 0.f;
			BodyRoot->AddWorldOffset(FVector(0.f, 0.f, Ground - Box.Min.Z - Sink));
		}
	}
	// 묻힘(맨드레이크 — docs/spec/creature-behaviors): 몸 높이의 SinkRatio 만큼 땅속으로, 잎 다발만 보인다.
	PoseRelativeLocation = BodyRoot->GetRelativeLocation();
	BuriedSinkDepth = 0.f;
	if (Species && Species->Burrow.bEnabled)
	{
		const FBox Box = GetBodyBounds();
		const float BodyHeight = Box.IsValid ? Box.Max.Z - Box.Min.Z : GetCapsuleComponent()->GetScaledCapsuleHalfHeight() * 2.f;
		BuriedSinkDepth = BodyHeight * Species->Burrow.SinkRatio;
		if (AIState == EGrimCreatureAIState::Buried && !Death.bDead)
		{
			BodyRoot->SetRelativeLocation(PoseRelativeLocation - FVector(0.f, 0.f, BuriedSinkDepth));
		}
	}
}

void AGrimCreature::ApplySpeciesServer()
{
	if (bServerInitialized || !Species || !AbilitySystem)
	{
		return;
	}
	bServerInitialized = true;
	const UGrimCreatureSettings* Settings = UGrimCreatureSettings::Get();
	if (CombatState)
	{
		CombatState->SetTuningOverrides(Species->CombatQuietSeconds, Species->CombatClearRadius); // 0 = 공용(Q338)
	}

	const float MaxHealth = FMath::Max(1.f, Species->MaxHealth * Instance.StatScale);
	AbilitySystem->SetNumericAttributeBase(UGrimVitalAttributeSet::GetMaxHealthAttribute(), MaxHealth);
	AbilitySystem->SetNumericAttributeBase(UGrimVitalAttributeSet::GetHealthAttribute(), MaxHealth * InitialHealthRatio);
	// 접혔다 펼친 약한 개체가 「약해짐」을 다시 알리지 않게.
	bWeakenedNotified = InitialHealthRatio <= Settings->WeakenedHealthRatio;
	if (bWeakenedNotified)
	{
		AbilitySystem->AddLooseGameplayTag(GrimCreatureTags::Creature_State_Weakened);
	}
	HealthChangedHandle = AbilitySystem->GetGameplayAttributeValueChangeDelegate(UGrimVitalAttributeSet::GetHealthAttribute()).AddUObject(this, &AGrimCreature::HandleHealthChanged);

	// 공격 어빌리티 — 속성 하나에 하나(Spec 의 동적 소스 태그 = 그 속성).
	for (const FGrimCreatureAttack& Attack : Species->Attacks)
	{
		if (!Attack.Element.IsValid() || AttackHandles.Contains(Attack.Element))
		{
			continue;
		}
		FGameplayAbilitySpec Spec(UGrimCreatureAttackAbility::StaticClass(), 1, INDEX_NONE, this);
		Spec.GetDynamicSpecSourceTags().AddTag(Attack.Element);
		AttackHandles.Add(Attack.Element, AbilitySystem->GiveAbility(Spec));
	}

	SetRunning(false);
	InitBehaviorServer();

	if (Species->AbilityTags.HasTagExact(GrimCreatureTags::Creature_Ability_SeedSpread))
	{
		const float Interval = FMath::Max(0.2f, Settings->Abilities.SeedSpreadInterval);
		GetWorldTimerManager().SetTimer(SeedTimer, this, &AGrimCreature::TickSeedSpread, Interval, true, FMath::FRandRange(0.f, Interval));
	}
}

// ───────────────────────── 조회 ─────────────────────────

float AGrimCreature::GetHealth() const
{
	return AbilitySystem ? AbilitySystem->GetNumericAttribute(UGrimVitalAttributeSet::GetHealthAttribute()) : 0.f;
}

float AGrimCreature::GetMaxHealth() const
{
	return AbilitySystem ? AbilitySystem->GetNumericAttribute(UGrimVitalAttributeSet::GetMaxHealthAttribute()) : 0.f;
}

float AGrimCreature::GetHealthRatio() const
{
	const float Max = GetMaxHealth();
	return Max > 0.f ? FMath::Clamp(GetHealth() / Max, 0.f, 1.f) : 0.f;
}

FGrimCreatureTemperamentInfo AGrimCreature::GetTemperamentInfo() const
{
	FGrimCreatureTemperamentInfo Info;
	if (Species)
	{
		Info.Temperament = Species->Temperament;
		Info.Diet = Species->Diet;
		Info.FleeHealthRatio = Species->GetFleeHealthRatio(UGrimCreatureSettings::Get()->AI.FleeHealthRatio);
		Info.bAvoidsLight = Species->bAvoidsLight;
		Info.bCanAttack = !Species->Attacks.IsEmpty();
		Info.bWarns = Species->Watch.WarnRadius > 0.f;
	}
	return Info;
}

FVector AGrimCreature::GetTargetPoint() const
{
	return GetActorLocation() + FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() * 0.3f);
}

EGrimTargetKind AGrimCreature::GetTargetKind() const
{
	return Species && Species->Temperament == EGrimCreatureTemperament::Aggressive ? EGrimTargetKind::Enemy : EGrimTargetKind::Creature;
}

bool AGrimCreature::CanBeTargetedBy(const AActor* Requester) const
{
	// 길들인 생물은 플레이어가 겨누지 않는다(협동 — 내 · 친구의 동료, 갈래 T).
	const APawn* RequesterPawn = Cast<APawn>(Requester);
	if (Instance.IsTamed() && RequesterPawn && RequesterPawn->GetPlayerState())
	{
		return false;
	}
	return !Death.bDead && !bShadowHidden && !IsHidden();
}

AActor* AGrimCreature::GetProvoker() const
{
	AActor* Attacker = LastAttacker.Get();
	if (!Attacker || !GetWorld())
	{
		return nullptr;
	}
	if (const AGrimCreature* Other = Cast<AGrimCreature>(Attacker); Other && Other->IsDead())
	{
		return nullptr;
	}
	return GetWorld()->GetTimeSeconds() - LastAttackedTime <= UGrimCreatureSettings::Get()->AI.ProvokedMemorySeconds ? Attacker : nullptr;
}

float AGrimCreature::GetSurfaceDistanceTo(const AActor* Other) const
{
	if (!Other)
	{
		return TNumericLimits<float>::Max();
	}
	float OtherRadius = 0.f;
	float OtherHalfHeight = 0.f;
	Other->GetSimpleCollisionCylinder(OtherRadius, OtherHalfHeight);
	const float Center = FVector::Dist2D(GetActorLocation(), Other->GetActorLocation());
	return FMath::Max(0.f, Center - GetCapsuleComponent()->GetScaledCapsuleRadius() - OtherRadius);
}

float AGrimCreature::GetMaxAttackRange() const
{
	float Range = 0.f;
	if (Species)
	{
		for (const FGrimCreatureAttack& Attack : Species->Attacks)
		{
			Range = FMath::Max(Range, Attack.Range);
		}
	}
	return Range;
}

float AGrimCreature::GetReadyAttackRange() const
{
	if (!Species || Species->Attacks.IsEmpty() || !GetWorld())
	{
		return 0.f;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	float ReadyMax = -1.f;
	float MinRange = TNumericLimits<float>::Max();
	for (const FGrimCreatureAttack& Attack : Species->Attacks)
	{
		MinRange = FMath::Min(MinRange, Attack.Range);
		const double* Next = NextAttackTime.Find(Attack.Element);
		if (!Next || Now >= *Next)
		{
			ReadyMax = FMath::Max(ReadyMax, Attack.Range);
		}
	}
	return ReadyMax >= 0.f ? ReadyMax : MinRange;
}

FGrimFoldedCreature AGrimCreature::MakeFoldedRecord() const
{
	FGrimFoldedCreature Record;
	Record.Instance = Instance;
	Record.Location = GetActorLocation() - FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	Record.HealthRatio = GetHealthRatio();
	Record.HerdId = HerdId;
	return Record;
}

// ───────────────────────── 서버: AI 가 부르는 것 ─────────────────────────

void AGrimCreature::SetAIState(EGrimCreatureAIState NewState)
{
	if (!HasAuthority() || AIState == NewState)
	{
		return;
	}
	AIState = NewState;
	RefreshPose();
	HandleLocalStateFX(LastFXState, AIState);
}

void AGrimCreature::SetRunning(bool bRun)
{
	if (!Species)
	{
		return;
	}
	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		Move->MaxWalkSpeed = bRun ? Species->RunSpeed : Species->WalkSpeed;
		// 공중 유영(세이렌)은 Flying 모드라 같은 값을 쓴다.
		Move->MaxFlySpeed = Move->MaxWalkSpeed;
	}
}

bool AGrimCreature::TryAttack(AActor* Target)
{
	if (!HasAuthority() || Death.bDead || !Target || !Species || !AbilitySystem)
	{
		return false;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	const float Distance = GetSurfaceDistanceTo(Target);

	TArray<const FGrimCreatureAttack*, TInlineAllocator<4>> Ready;
	float TotalWeight = 0.f;
	for (const FGrimCreatureAttack& Attack : Species->Attacks)
	{
		const double* Next = NextAttackTime.Find(Attack.Element);
		if (AttackHandles.Contains(Attack.Element) && (!Next || Now >= *Next) && Distance <= Attack.Range)
		{
			Ready.Add(&Attack);
			TotalWeight += FMath::Max(0.01f, Attack.Weight);
		}
	}
	if (Ready.IsEmpty())
	{
		return false;
	}
	float Pick = FMath::FRand() * TotalWeight;
	const FGrimCreatureAttack* Chosen = Ready.Last();
	for (const FGrimCreatureAttack* Attack : Ready)
	{
		Pick -= FMath::Max(0.01f, Attack->Weight);
		if (Pick <= 0.f)
		{
			Chosen = Attack;
			break;
		}
	}

	// 덮칠 때 그림자에서 나온다.
	EndShadowStep(true);
	const FVector ToTarget = (Target->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
	if (!ToTarget.IsNearlyZero())
	{
		SetActorRotation(FRotator(0.f, ToTarget.Rotation().Yaw, 0.f));
	}

	NextAttackTime.Add(Chosen->Element, Now + Chosen->Cooldown);
	PendingAttackTarget = Target;
	const bool bActivated = AbilitySystem->TryActivateAbility(AttackHandles[Chosen->Element]);
	PendingAttackTarget = nullptr;
	if (bActivated && CombatState)
	{
		CombatState->NotifyCombatActivity(Target); // 때림 — 전투 중(Q301 · Q338)
	}
	return bActivated;
}

bool AGrimCreature::CanShadowStep() const
{
	return HasAuthority() && Species && !Death.bDead && !bShadowHidden
		&& Species->AbilityTags.HasTagExact(GrimCreatureTags::Creature_Ability_ShadowStep)
		&& GetWorld() && GetWorld()->GetTimeSeconds() >= NextShadowStepTime;
}

void AGrimCreature::StartShadowStep()
{
	if (!CanShadowStep())
	{
		return;
	}
	bShadowHidden = true;
	AbilitySystem->AddLooseGameplayTag(GrimCreatureTags::Creature_State_ShadowHidden);
	GetWorldTimerManager().SetTimer(ShadowStepTimer, FTimerDelegate::CreateUObject(this, &AGrimCreature::EndShadowStep, true), UGrimCreatureSettings::Get()->Abilities.ShadowStepSeconds, false);
	RefreshBodyVisibility();
	ForceNetUpdate();
	UE_LOG(LogGrimCreatures, Display, TEXT("[%s] 그림자 걸음 %s seed=%d"), GrimCreatureLocal::RoleName(this), *Instance.SpeciesId.ToString(), Instance.Seed);
}

void AGrimCreature::EndShadowStep(bool bStartCooldown)
{
	if (!HasAuthority() || !bShadowHidden)
	{
		return;
	}
	bShadowHidden = false;
	AbilitySystem->RemoveLooseGameplayTag(GrimCreatureTags::Creature_State_ShadowHidden);
	GetWorldTimerManager().ClearTimer(ShadowStepTimer);
	if (bStartCooldown && GetWorld())
	{
		NextShadowStepTime = GetWorld()->GetTimeSeconds() + UGrimCreatureSettings::Get()->Abilities.ShadowStepCooldown;
	}
	RefreshBodyVisibility();
	ForceNetUpdate();
	UE_LOG(LogGrimCreatures, Display, TEXT("[%s] 그림자 걸음 풀림 %s seed=%d"), GrimCreatureLocal::RoleName(this), *Instance.SpeciesId.ToString(), Instance.Seed);
}

// ───────────────────────── 속성 자극 ─────────────────────────

void AGrimCreature::ApplyElementalStimulus(const FGrimElementalStimulus& Stimulus, AActor* StimulusInstigator)
{
	if (!HasAuthority())
	{
		return;
	}
	if (ElementalState)
	{
		ElementalState->ApplyElementalStimulus(Stimulus, StimulusInstigator);
	}
	if (Death.bDead)
	{
		return;
	}
	// 빛 · 불빛에 드러난다(그림자 걸음).
	if (bShadowHidden && Stimulus.Element.IsValid() && Stimulus.Element.MatchesAny(UGrimCreatureSettings::Get()->Abilities.ShadowRevealElements))
	{
		EndShadowStep(true);
	}
	// 마법을 맞으면 쏜 이에게 반응한다(피해가 없는 마법이어도).
	if (Stimulus.Source == EGrimStimulusSource::Spell && StimulusInstigator && StimulusInstigator != this)
	{
		NoteAttacker(nullptr, StimulusInstigator);
	}
}

float AGrimCreature::GetElementalStateIntensity(const FGameplayTag& StateTag) const
{
	return ElementalState ? ElementalState->GetElementalStateIntensity(StateTag) : 0.f;
}

void AGrimCreature::HandleElementalStateChanged(UGrimElementalStateComponent* Component, FGameplayTag StateTag, float OldIntensity, float NewIntensity)
{
	if (!HasAuthority() || Death.bDead || StateTag != GrimTags::State_Burning)
	{
		return;
	}
	if (NewIntensity > 0.f && OldIntensity <= 0.f)
	{
		BurningSince = GetWorld()->GetTimeSeconds();
		GetWorldTimerManager().SetTimer(BurnTimer, this, &AGrimCreature::TickBurning, 1.f, true);
		UE_LOG(LogGrimCreatures, Display, TEXT("[Server] 불붙음 %s seed=%d — 도망"), *Instance.SpeciesId.ToString(), Instance.Seed);
	}
	else if (NewIntensity <= 0.f)
	{
		BurningSince = -1.0;
		GetWorldTimerManager().ClearTimer(BurnTimer);
	}
}

void AGrimCreature::TickBurning()
{
	const float Intensity = GetElementalStateIntensity(GrimTags::State_Burning);
	if (Death.bDead || Intensity <= 0.f)
	{
		GetWorldTimerManager().ClearTimer(BurnTimer);
		return;
	}
	const FGrimCreatureAbilityTuning& Tuning = UGrimCreatureSettings::Get()->Abilities;
	// 불을 붙인 이(마지막으로 때린 이)의 ASC 로 — 타 죽어도 사냥한 플레이어의 몫이다.
	UAbilitySystemComponent* SourceASC = LastAttacker.IsValid() ? UGrimSpellAbility::FindTargetASC(LastAttacker.Get()) : nullptr;
	ApplyDebugDamage(Tuning.BurnDamagePerSecond * Intensity, GrimTags::Element_Fire, SourceASC);

	if (!Death.bDead && BurningSince >= 0.0 && GetWorld()->GetTimeSeconds() - BurningSince >= Tuning.BurnSelfExtinguishSeconds)
	{
		// 흙에 뒹굴어 끈다 — 반응 규칙(Earth_Smother)과 같은 길.
		FGrimElementalStimulus Smother;
		Smother.Element = GrimTags::Element_Earth;
		Smother.Intensity = 1.f;
		Smother.Source = EGrimStimulusSource::Creature;
		ElementalState->ApplyElementalStimulus(Smother, this);
		UE_LOG(LogGrimCreatures, Display, TEXT("[Server] 뒹굴어 불을 끔 %s seed=%d"), *Instance.SpeciesId.ToString(), Instance.Seed);
	}
}

void AGrimCreature::TickSeedSpread()
{
	if (Death.bDead || AIState == EGrimCreatureAIState::Sleep || AIState == EGrimCreatureAIState::Fight)
	{
		return;
	}
	const FGrimCreatureAbilityTuning& Tuning = UGrimCreatureSettings::Get()->Abilities;
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
	const FVector Feet = GetActorLocation() - FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimSeedSpread), false, this);
	TArray<FOverlapResult> Overlaps;
	World->OverlapMultiByObjectType(Overlaps, Feet, FQuat::Identity, FCollisionObjectQueryParams(FCollisionObjectQueryParams::InitType::AllObjects), FCollisionShape::MakeSphere(Tuning.SeedSpreadRadius), Params);

	TSet<AActor*> Seen;
	for (const FOverlapResult& Overlap : Overlaps)
	{
		AActor* Actor = Overlap.GetActor();
		if (!Actor || Actor == this || Seen.Contains(Actor))
		{
			continue;
		}
		Seen.Add(Actor);
		const UGrimElementalStateComponent* State = Actor->FindComponentByClass<UGrimElementalStateComponent>();
		if (!State || (Tuning.SeedSpreadMaterial.IsValid() && !State->Material.HasTag(Tuning.SeedSpreadMaterial)))
		{
			continue;
		}
		// 지나간 자리 마른 풀에 풀 자극 — 「다시 난다」는 반응 규칙표 몫(행이 없으면 아무 일 없다).
		FGrimElementalStimulus Seed;
		Seed.Element = GrimCreatureTags::Element_Earth_Plant;
		Seed.Intensity = Tuning.SeedSpreadIntensity;
		Seed.Source = EGrimStimulusSource::Creature;
		if (UGrimElementalStatics::ApplyStimulusToActor(Actor, Seed, this))
		{
			++SeedSpreadCount;
			UE_LOG(LogGrimCreatures, Verbose, TEXT("[Server] 씨앗 퍼뜨리기 %s → %s"), *Instance.SpeciesId.ToString(), *Actor->GetName());
		}
	}
}

// ───────────────────────── 피해 · 죽음 ─────────────────────────

double AGrimCreature::GetLastCombatTime() const
{
	return CombatState ? CombatState->GetLastCombatTime() : -1.0;
}

void AGrimCreature::NoteAttacker(AActor* InstigatorActor, AActor* CauserActor)
{
	AActor* Attacker = nullptr;
	if (APawn* CauserPawn = Cast<APawn>(CauserActor))
	{
		Attacker = CauserPawn;
	}
	else if (const APlayerState* AttackerState = Cast<APlayerState>(InstigatorActor))
	{
		Attacker = AttackerState->GetPawn();
	}
	else if (APawn* InstigatorPawn = Cast<APawn>(InstigatorActor))
	{
		Attacker = InstigatorPawn;
	}
	if (Attacker && Attacker != this && GetWorld())
	{
		LastAttacker = Attacker;
		LastAttackedTime = GetWorld()->GetTimeSeconds();
		// 화나게 한 이가 생김(맞음 · 자극 · 길들이기) — 전투 중(Q338). 상대가 있는 피해는 전투 상태가 따로 양쪽에 알린다.
		if (CombatState)
		{
			CombatState->NotifyCombatActivity(Attacker);
		}
		if (APlayerState* AttackerState = GrimCreatureLocal::FindPlayerState(Attacker))
		{
			LastDamagerForQuest = AttackerState;
		}
	}
}

void AGrimCreature::HandleHealthChanged(const FOnAttributeChangeData& Data)
{
	if (!HasAuthority() || Death.bDead)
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
	if (Data.NewValue < Data.OldValue)
	{
		NoteAttacker(InstigatorActor, CauserActor);
		// 맞으면 그림자에서 드러난다.
		EndShadowStep(true);
		// 종 행동: 묻힌 맨드레이크는 튀어나와 비명, 노래하던 세이렌은 노래가 끊긴다.
		if (IsBuried())
		{
			WakeFromBurrow(LastAttacker.Get());
		}
		if (IsSingingServer())
		{
			CancelSong();
		}
	}

	const UGrimCreatureSettings* Settings = UGrimCreatureSettings::Get();
	const float Max = GetMaxHealth();
	const float Ratio = Max > 0.f ? Data.NewValue / Max : 0.f;
	if (Data.NewValue > 0.f && Ratio <= Settings->WeakenedHealthRatio && !bWeakenedNotified)
	{
		bWeakenedNotified = true;
		AbilitySystem->AddLooseGameplayTag(GrimCreatureTags::Creature_State_Weakened);
		UE_LOG(LogGrimCreatures, Display, TEXT("[Server] 약해짐 %s seed=%d 체력 %.1f/%.1f"), *Instance.SpeciesId.ToString(), Instance.Seed, Data.NewValue, Max);
		NotifyQuestEvent(LastDamagerForQuest.Get(), Settings->WeakenedEventPrefix);
	}
	if (Data.NewValue <= 0.f)
	{
		// 길들인 생물은 죽지 않고 쓰러진다(충성도 「기절」, 갈래 T).
		if (Taming && Taming->HandleKnockedOut())
		{
			return;
		}
		Die(InstigatorActor ? InstigatorActor : LastDamagerForQuest.Get(), CauserActor);
	}
}

// ───────────────────────── 길들이기(갈래 T) ─────────────────────────

void AGrimCreature::SetInstanceServer(const FGrimCreatureInstance& NewInstance)
{
	if (!HasAuthority())
	{
		return;
	}
	Instance = NewInstance;
	ForceNetUpdate();
}

void AGrimCreature::Provoke(AActor* By)
{
	if (HasAuthority() && !Death.bDead)
	{
		NoteAttacker(nullptr, By);
	}
}

void AGrimCreature::ClearProvoker()
{
	LastAttacker = nullptr;
	LastAttackedTime = -1000.0;
}

void AGrimCreature::SetHealthRatioServer(float Ratio)
{
	if (!HasAuthority() || !AbilitySystem || Death.bDead)
	{
		return;
	}
	const float Clamped = FMath::Clamp(Ratio, 0.01f, 1.f);
	AbilitySystem->SetNumericAttributeBase(UGrimVitalAttributeSet::GetHealthAttribute(), GetMaxHealth() * Clamped);
	if (Clamped > UGrimCreatureSettings::Get()->WeakenedHealthRatio && bWeakenedNotified)
	{
		bWeakenedNotified = false;
		AbilitySystem->RemoveLooseGameplayTag(GrimCreatureTags::Creature_State_Weakened);
	}
}

void AGrimCreature::DebugKill(AActor* Killer)
{
	if (!HasAuthority() || Death.bDead)
	{
		return;
	}
	NoteAttacker(Killer, Killer);
	Die(Killer, Cast<APawn>(Killer));
	AbilitySystem->SetNumericAttributeBase(UGrimVitalAttributeSet::GetHealthAttribute(), 0.f);
}

void AGrimCreature::ApplyDebugDamage(float Amount, const FGameplayTag& Element, UAbilitySystemComponent* SourceASC)
{
	if (!HasAuthority() || !AbilitySystem || Amount <= 0.f)
	{
		return;
	}
	UAbilitySystemComponent* Source = SourceASC ? SourceASC : AbilitySystem.Get();
	FGameplayEffectSpecHandle Spec = Source->MakeOutgoingSpec(UGrimGE_SpellDamage::StaticClass(), 1.f, Source->MakeEffectContext());
	if (!Spec.IsValid())
	{
		return;
	}
	Spec.Data->SetSetByCallerMagnitude(GrimMagicTags::SetByCaller_Damage, Amount);
	if (Element.IsValid())
	{
		Spec.Data->AddDynamicAssetTag(Element);
	}
	Source->ApplyGameplayEffectSpecToTarget(*Spec.Data.Get(), AbilitySystem);
}

void AGrimCreature::Die(AActor* Killer, AActor* KillerPawn)
{
	if (!HasAuthority() || Death.bDead)
	{
		return;
	}
	const UGrimCreatureSettings* Settings = UGrimCreatureSettings::Get();
	APlayerState* KillerPlayer = GrimCreatureLocal::FindPlayerState(Killer);
	if (!KillerPlayer)
	{
		KillerPlayer = GrimCreatureLocal::FindPlayerState(KillerPawn);
	}
	Death.bDead = true;
	Death.KillerPlayer = KillerPlayer;
	Death.KillerName = KillerPlayer ? KillerPlayer->GetPlayerName() : (Killer ? Killer->GetName() : FString(TEXT("환경")));
	if (const AGrimCreature* KillerCreature = Cast<AGrimCreature>(Killer))
	{
		Death.KillerName = KillerCreature->GetInstance().SpeciesId.ToString();
	}
	FRandomStream Rng(Instance.Seed ^ static_cast<int32>(GetWorld()->GetTimeSeconds() * 1000.0));
	Death.Drops = Species ? GrimCreatureMath::RollLoot(Species->Loot, Instance.bGiant, Settings->Roll.GiantLootMultiplier, Rng) : TArray<FGrimCreatureLootDrop>();

	EndShadowStep(false);
	SetAIState(EGrimCreatureAIState::Dead);
	AbilitySystem->AddLooseGameplayTag(GrimCreatureTags::Creature_State_Dead);
	AbilitySystem->CancelAllAbilities();
	GetWorldTimerManager().ClearTimer(SeedTimer);
	GetWorldTimerManager().ClearTimer(BurnTimer);
	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		Move->StopMovementImmediately();
		Move->DisableMovement();
	}
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);

	UE_LOG(LogGrimCreatures, Display, TEXT("[Server] 생물 죽음 %s seed=%d 죽인 이=%s 전리품=%s"),
		*Instance.SpeciesId.ToString(), Instance.Seed, *Death.KillerName, *GrimCreatureLocal::DropsToString(Death.Drops));

	OnCreatureDiedNative.Broadcast(this, Killer);
	OnCreatureDied.Broadcast(this, Killer);
	// 전리품 우선권(Q280): 마지막 일격을 한 플레이어, 길들인 생물이 잡았으면 그 주인.
	const APlayerState* LootOwner = KillerPlayer;
	if (!LootOwner)
	{
		if (const AGrimCreature* KillerCreature = Cast<AGrimCreature>(Killer ? Killer : KillerPawn))
		{
			const UGrimCreatureTamingComponent* KillerTaming = KillerCreature->GetTaming();
			LootOwner = KillerTaming && KillerTaming->IsTamed() ? KillerTaming->GetOwnerPlayerState() : nullptr;
		}
	}
	SpawnLootPickups(Death.Drops, LootOwner ? FGrimPlayerIdentity::ResolveServerSide(LootOwner) : FString());

	if (KillerPlayer)
	{
		NotifyQuestEvent(KillerPlayer, Settings->KilledEventPrefix);
	}
	if (UGrimEcosystemSubsystem* Ecosystem = GetWorld()->GetSubsystem<UGrimEcosystemSubsystem>())
	{
		Ecosystem->HandleCreatureDied(this);
	}

	bLoggedDeath = true;
	RefreshPose();
	RefreshBodyVisibility();
	ForceNetUpdate();
	SetLifeSpan(FMath::Max(0.5f, Settings->Ecosystem.CorpseSeconds));
}

void AGrimCreature::SpawnLootPickups(const TArray<FGrimCreatureLootDrop>& Drops, const FString& PriorityPlayerKey)
{
	const FVector Location = GetActorLocation();
	const float PriorityWindow = UGrimItemSettings::Get()->OwnerPriorityWindow;
	for (int32 Index = 0; Index < Drops.Num(); ++Index)
	{
		const FGrimCreatureLootDrop& Drop = Drops[Index];
		// 전리품을 몸 둘레에 조금씩 흩어 놓는다(겹쳐 하나로 보이지 않게).
		const FVector Offset = FRotator(0.f, 360.f * Index / FMath::Max(1, Drops.Num()), 0.f).Vector() * 40.f;
		if (AGrimItemPickup* Pickup = UGrimItemStatics::SpawnPickup(GetWorld(), Drop.ItemId, Drop.Count, Location + Offset))
		{
			Pickup->SetOwnerPriority(PriorityPlayerKey, PriorityWindow);
		}
		UE_LOG(LogGrimCreatures, Display, TEXT("[Server] 전리품 %s x%d (%s seed=%d)%s"), *Drop.ItemId.ToString(), Drop.Count, *Instance.SpeciesId.ToString(), Instance.Seed,
			PriorityPlayerKey.IsEmpty() ? TEXT("") : TEXT(" — 잡은 이 먼저"));
		OnLootDroppedNative.Broadcast(this, Drop.ItemId, Drop.Count, Location);
		OnLootDropped.Broadcast(this, Drop.ItemId, Drop.Count, Location);
	}
}

void AGrimCreature::NotifyQuestEvent(AActor* PlayerActor, const FString& Prefix) const
{
	if (!PlayerActor || !Species)
	{
		return;
	}
	const FName EventId = UGrimCreatureSettings::GetQuestEventName(Prefix, Species->SizeClass);
	UGrimQuestComponent::NotifyQuestEvent(PlayerActor, EventId);
	UE_LOG(LogGrimCreatures, Display, TEXT("[Server] 퀘스트 이벤트 %s → %s"), *EventId.ToString(), *PlayerActor->GetName());
}

// ───────────────────────── 복제 콜백 ─────────────────────────

void AGrimCreature::OnRep_Instance()
{
	ApplySpeciesLocal();
	if (Taming)
	{
		Taming->HandleInstanceReplicated();
	}
}

void AGrimCreature::OnRep_AIState()
{
	RefreshPose();
	HandleLocalStateFX(LastFXState, AIState);
}

void AGrimCreature::OnRep_ShadowHidden()
{
	RefreshBodyVisibility();
	UE_LOG(LogGrimCreatures, Display, TEXT("[%s] 그림자 걸음 %s %s seed=%d"), GrimCreatureLocal::RoleName(this),
		bShadowHidden ? TEXT("숨음") : TEXT("풀림"), *Instance.SpeciesId.ToString(), Instance.Seed);
}

void AGrimCreature::OnRep_Death()
{
	RefreshPose();
	RefreshBodyVisibility();
	if (Death.bDead && !bLoggedDeath)
	{
		bLoggedDeath = true;
		GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		UE_LOG(LogGrimCreatures, Display, TEXT("[%s] 생물 죽음 %s seed=%d 죽인 이=%s 전리품=%s"), GrimCreatureLocal::RoleName(this),
			*Instance.SpeciesId.ToString(), Instance.Seed, *Death.KillerName, *GrimCreatureLocal::DropsToString(Death.Drops));
	}
}
