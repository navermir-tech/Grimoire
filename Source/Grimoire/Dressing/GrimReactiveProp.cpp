#include "Dressing/GrimReactiveProp.h"
#include "Dressing/GrimDressingSettings.h"
#include "Dressing/GrimDressingTypes.h"
#include "Dressing/GrimHarvestCell.h"
#include "Dressing/GrimJournalComponent.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureMath.h"
#include "Creatures/GrimCreatureSettings.h"
#include "Environment/GrimTimeOfDaySubsystem.h"
#include "Interaction/GrimElementalStateComponent.h"
#include "Items/GrimItemPickup.h"
#include "Items/GrimItemSettings.h"
#include "Items/GrimItemStatics.h"
#include "Save/GrimPlayerIdentity.h"
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/LocalPlayer.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInterface.h"
#include "Net/UnrealNetwork.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "TimerManager.h"

#define LOCTEXT_NAMESPACE "GrimReactiveProp"

namespace GrimReactivePropLocal
{
	/** CreaturesOnReward(「종:최소-최대|…」 — 자리마다 값)대로 소품 자리 둘레에 생물을 낸다 — 서버만 */
	void SpawnCreaturesOnReward(AActor* Prop, const FString& Spec, FRandomStream& Stream)
	{
		UWorld* World = Prop ? Prop->GetWorld() : nullptr;
		if (!World || !Prop->HasAuthority() || Spec.IsEmpty())
		{
			return;
		}
		const UGrimCreatureSettings* Settings = UGrimCreatureSettings::Get();
		const UGrimDressingSettings* Dressing = GetDefault<UGrimDressingSettings>();
		// 가장 가까운 플레이어 쪽으로 낸다 — 둔덕 · 풀 너머에 나오면 화면에 안 잡혔다(탑 문턱 8차)
		const FVector Origin = Prop->GetActorLocation();
		const APawn* Nearest = nullptr;
		double NearestDistSq = FMath::Square(static_cast<double>(Dressing->CreatureSpawnTowardPlayerRadius));
		for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
		{
			const APawn* Pawn = It->IsValid() ? (*It)->GetPawn() : nullptr;
			const double DistSq = Pawn ? FVector::DistSquared2D(Pawn->GetActorLocation(), Origin) : TNumericLimits<double>::Max();
			if (Pawn && DistSq < NearestDistSq)
			{
				Nearest = Pawn;
				NearestDistSq = DistSq;
			}
		}
		for (const FGrimRewardEntry& Entry : FGrimDressingData::ParseRewards(Spec))
		{
			UGrimCreatureSpecies* Species = Settings->FindSpecies(Entry.Item);
			if (!Species)
			{
				UE_LOG(LogGrimDressing, Warning, TEXT("[Server] %s: CreaturesOnReward 의 종 %s 이(가) 없다"), *Prop->GetName(), *Entry.Item.ToString());
				continue;
			}
			const int32 Count = Stream.RandRange(Entry.Min, Entry.Max);
			for (int32 Index = 0; Index < Count; ++Index)
			{
				// 플레이어가 있으면 그 쪽 ±35°, 없으면 아무 쪽. 얼굴은 플레이어(없으면 나온 쪽)
				const FVector ToPlayer = Nearest ? FVector(Nearest->GetActorLocation() - Origin).GetSafeNormal2D() : FVector::ZeroVector;
				const float Angle = ToPlayer.IsNearlyZero()
					? Stream.FRandRange(0.f, 2.f * PI)
					: FMath::Atan2(ToPlayer.Y, ToPlayer.X) + FMath::DegreesToRadians(Stream.FRandRange(-35.f, 35.f));
				const FVector Foot = Origin + FVector(FMath::Cos(Angle), FMath::Sin(Angle), 0.f) * Dressing->CreatureSpawnDistance;
				const float FaceYaw = Nearest ? FVector(Nearest->GetActorLocation() - Foot).Rotation().Yaw : FMath::RadiansToDegrees(Angle);
				const FGrimCreatureInstance Instance = GrimCreatureMath::RollInstance(*Species, Stream.RandRange(1, MAX_int32 - 1), Settings->Roll);
				AGrimCreature* Creature = AGrimCreature::SpawnCreature(World, Species, Instance, Foot, FaceYaw);
				if (Creature && Dressing->CreatureSpawnPauseSeconds > 0.f)
				{
					Creature->StunCreature(Dressing->CreatureSpawnPauseSeconds);   // 「멈칫」 — 기절과 같은 멈춤(연출 없음), 끝나면 제 성질대로
				}
				UE_LOG(LogGrimDressing, Log, TEXT("[Server] %s: 생물 %s 나옴(%s)"), *Prop->GetName(), *Entry.Item.ToString(), *GetNameSafe(Creature));
			}
		}
	}

	/** 점검(2인 net_check_gather.ps1)용: 0~1 이면 「하나 고르기」 굴림을 이 값으로 고정한다(금 간 항아리 셋 중 하나). -1 = 꺼짐 */
	TAutoConsoleVariable<float> CVarForceRewardRoll(TEXT("Grim.Dressing.ForceRewardRoll"), -1.f,
		TEXT("개발 · 점검: 0~1 이면 꾸밈 소품의 보상 고르기 굴림을 이 값으로(0 = 표의 첫 보상). -1 = 꺼짐"), ECVF_Cheat);

	/** 그 폰의 PlayerId — 클라이언트는 자기 것(로그인 옵션과 같은 값), 서버는 ResolveServerSide */
	FString KeyForPawn(const APawn* Pawn)
	{
		if (!Pawn)
		{
			return FString();
		}
		if (const APlayerController* PC = Cast<APlayerController>(Pawn->GetController()); PC && PC->IsLocalController())
		{
			return FGrimPlayerIdentity::GetLocalPlayerId(PC->GetLocalPlayer());
		}
		if (Pawn->HasAuthority())
		{
			return FGrimPlayerIdentity::ResolveServerSide(Pawn->GetPlayerState());
		}
		return FString();
	}
}

AGrimReactiveProp::AGrimReactiveProp()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	// 책장이 바람에 날려 옮겨 가면 자리도 복제한다(휴면 — 옮길 때만 깨운다)
	SetReplicatingMovement(true);

	HitBox = CreateDefaultSubobject<UBoxComponent>(TEXT("HitBox"));
	HitBox->SetupAttachment(Root);
	// 마법(투사체는 WorldDynamic 을 막는다) · 비(WorldDynamic 오버랩) · 불 번짐이 이 상자로 닿는다. 폰은 겹치기만(행 bBlocksPawn 이면 막는다)
	HitBox->SetCollisionProfileName(UCollisionProfile::BlockAllDynamic_ProfileName);
	HitBox->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	HitBox->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	HitBox->SetCanEverAffectNavigation(false);
	HitBox->SetGenerateOverlapEvents(false);

	// 폰만 막는다(마법 투사체 · 비 · 시야는 지나간다 — 반응은 HitBox). 행 BlockExtent 가 0 이면 충돌을 끈다.
	PawnBlocker = CreateDefaultSubobject<UBoxComponent>(TEXT("PawnBlocker"));
	PawnBlocker->SetupAttachment(Root);
	PawnBlocker->SetCollisionObjectType(ECC_WorldStatic);
	PawnBlocker->SetCollisionResponseToAllChannels(ECR_Ignore);
	PawnBlocker->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	PawnBlocker->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	PawnBlocker->SetCanEverAffectNavigation(false);
	PawnBlocker->SetGenerateOverlapEvents(false);
	PawnBlocker->InitBoxExtent(FVector(1.f));

	BodyMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BodyMesh->SetCastShadow(false);
	BodyMesh->SetCanEverAffectNavigation(false);

	AccentMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("AccentMesh"));
	AccentMesh->SetupAttachment(Root);
	AccentMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	AccentMesh->SetCastShadow(false);
	AccentMesh->SetCanEverAffectNavigation(false);

	LoopFX = CreateDefaultSubobject<UNiagaraComponent>(TEXT("LoopFX"));
	LoopFX->SetupAttachment(Root);
	LoopFX->SetAutoActivate(false);

	FlameLight->SetCastShadows(false);
	ElementalState->Material.Reset();
}

void AGrimReactiveProp::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(AGrimReactiveProp, PropId, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(AGrimReactiveProp, JournalOverride, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(AGrimReactiveProp, bOverrideInitialState, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(AGrimReactiveProp, InitialStateOverride, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(AGrimReactiveProp, InitialIntensityOverride, COND_InitialOnly);
	DOREPLIFETIME(AGrimReactiveProp, CollectedBy);
}

const FGrimReactivePropRow* AGrimReactiveProp::GetRow() const
{
	return FGrimDressingData::FindProp(PropId);
}

FName AGrimReactiveProp::GetJournalId() const
{
	if (!JournalOverride.IsNone())
	{
		return JournalOverride;
	}
	const FGrimReactivePropRow* Row = GetRow();
	return Row ? Row->JournalId : NAME_None;
}

TArray<FString> AGrimReactiveProp::GetPropIdOptions() const
{
	TArray<FString> Options;
	if (const UDataTable* Table = FGrimDressingData::GetPropTable())
	{
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			Options.Add(Pair.Key.ToString());
		}
	}
	return Options;
}

void AGrimReactiveProp::SetPropId(FName NewPropId)
{
	PropId = NewPropId;
	ApplyDefinition();
	if (HasActorBegunPlay())
	{
		RefreshPropVisuals();
	}
}

void AGrimReactiveProp::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	ApplyDefinition();
	RefreshPropVisuals();
}

void AGrimReactiveProp::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	// 놓인 액터는 게임에서 OnConstruction 이 다시 돌지 않는다 — 표 값(재질 · 처음 상태)을 컴포넌트 BeginPlay 전에 입힌다
	ApplyDefinition();
}

void AGrimReactiveProp::ApplyDefinition()
{
	const FGrimReactivePropRow* Row = GetRow();
	if (!Row)
	{
		if (!PropId.IsNone())
		{
			UE_LOG(LogGrimDressing, Warning, TEXT("%s: ReactiveProps 표에 %s 가 없다"), *GetName(), *PropId.ToString());
		}
		return;
	}

	bTargetable = Row->bTargetable;

	ElementalState->Material.Reset();
	for (const FGameplayTag& Tag : Row->Materials)
	{
		if (Tag.IsValid())
		{
			ElementalState->Material.AddTag(Tag);
		}
	}
	// 처음 상태: 이 액터의 덮어쓰기 → 표. 상태 컴포넌트 BeginPlay 가 이것을 입히고 되돌림(ResetToInitial)도 이것으로 간다
	ElementalState->InitialStates.Reset();
	FGameplayTag Initial;
	float InitialIntensity = 0.f;
	if (GetInitialState(Initial, InitialIntensity))
	{
		ElementalState->InitialStates.Add(Initial, InitialIntensity);
	}

	HitBox->SetBoxExtent(Row->HitExtent, false);
	HitBox->SetRelativeLocation(Row->HitOffset);
	const bool bHasBlocker = Row->BlockExtent.GetMin() > 0.f;
	PawnBlocker->SetBoxExtent(bHasBlocker ? Row->BlockExtent : FVector(1.f), false);
	PawnBlocker->SetRelativeLocation(Row->BlockOffset);
	UpdateBlocking();

	FlameMesh->SetRelativeLocation(Row->FlameOffset);
	FlameScaleAtOne = Row->FlameScale;
	FlameLight->SetRelativeLocation(Row->FlameOffset + FVector(0.f, 0.f, 15.f));
	FlameLight->SetAttenuationRadius(Row->LightRadius);
	FlameLight->SetCastShadows(false);
	FlameLight->MaxDrawDistance = Row->LightMaxDrawDistance;
	LightCandelaPerIntensity = Row->LightCandela;

	BodyBaseTransform = FTransform(Row->MeshRotation, Row->MeshOffset, Row->MeshScale);
	BodyMesh->SetCachedMaxDrawDistance(Row->CullDistance);
	BodyMesh->LDMaxDrawDistance = Row->CullDistance;

	UStaticMesh* Accent = Row->AccentMesh.LoadSynchronous();
	AccentMesh->SetStaticMesh(Accent);
	AccentMesh->EmptyOverrideMaterials();
	if (UMaterialInterface* AccentMat = Row->AccentMaterial.LoadSynchronous())
	{
		AccentMesh->SetMaterial(0, AccentMat);
	}
	AccentMesh->SetRelativeLocation(Row->AccentOffset);
	AccentMesh->SetRelativeScale3D(Row->AccentScale);
	AccentMesh->LDMaxDrawDistance = Row->CullDistance;
	AccentMesh->SetCachedMaxDrawDistance(Row->CullDistance);

	LoopFX->SetAsset(Row->LoopFX.LoadSynchronous());
	LoopFX->SetRelativeLocation(Row->LoopFXOffset);
}

void AGrimReactiveProp::BeginPlay()
{
	// 컴포넌트 BeginPlay(처음 상태) 전에 묶어야 처음 상태로도 모습이 맞는다
	ElementalState->OnStateChangedNative.AddUObject(this, &AGrimReactiveProp::HandlePropStateChanged);
	RewardStream.Initialize(static_cast<int32>(GetTypeHash(GetFName())));

	Super::BeginPlay();

	const FGrimReactivePropRow* Row = GetRow();
	UWorld* World = GetWorld();
	if (Row && World)
	{
		if (UGrimTimeOfDaySubsystem* Time = World->GetSubsystem<UGrimTimeOfDaySubsystem>())
		{
			if (HasAuthority() && Row->ResetRule == EGrimPropReset::Dawn)
			{
				Time->OnNightEnd.AddDynamic(this, &AGrimReactiveProp::HandleDawn);
				bBoundDawn = true;
			}
			if (HasAuthority() && Row->ResetRule == EGrimPropReset::Respawn)
			{
				Time->OnHourChanged.AddDynamic(this, &AGrimReactiveProp::HandleHourChanged);
				bBoundHour = true;
			}
			if (GetNetMode() != NM_DedicatedServer && !Row->LoopFX.IsNull()
				&& (Row->LoopFXWhen == EGrimPropFXWhen::Day || Row->LoopFXWhen == EGrimPropFXWhen::Night))
			{
				Time->OnNightBegin.AddDynamic(this, &AGrimReactiveProp::HandleNightChanged);
				Time->OnNightEnd.AddDynamic(this, &AGrimReactiveProp::HandleNightChanged);
				bBoundDayNight = true;
			}
		}
		if (!GetJournalId().IsNone())
		{
			if (UGrimInteractableSubsystem* Interactables = World->GetSubsystem<UGrimInteractableSubsystem>())
			{
				Interactables->Register(this);
			}
		}
	}
	// 공통 액터가 몸 재질을 색 파라미터용 동적 인스턴스로 바꿨다 — 팩 메시는 원래 재질로 되돌린다(RefreshPropVisuals 가 표의 재질을 다시 입힌다)
	if (Row)
	{
		BodyMesh->EmptyOverrideMaterials();
	}
	RefreshPropVisuals();
	ScheduleReset();
}

void AGrimReactiveProp::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(ResetTimer);
		if (UGrimTimeOfDaySubsystem* Time = World->GetSubsystem<UGrimTimeOfDaySubsystem>())
		{
			if (bBoundDawn)
			{
				Time->OnNightEnd.RemoveDynamic(this, &AGrimReactiveProp::HandleDawn);
			}
			if (bBoundHour)
			{
				Time->OnHourChanged.RemoveDynamic(this, &AGrimReactiveProp::HandleHourChanged);
			}
			if (bBoundDayNight)
			{
				Time->OnNightBegin.RemoveDynamic(this, &AGrimReactiveProp::HandleNightChanged);
				Time->OnNightEnd.RemoveDynamic(this, &AGrimReactiveProp::HandleNightChanged);
			}
		}
		if (UGrimInteractableSubsystem* Interactables = World->GetSubsystem<UGrimInteractableSubsystem>())
		{
			Interactables->Unregister(this);
		}
	}
	ElementalState->OnStateChangedNative.RemoveAll(this);
	Super::EndPlay(EndPlayReason);
}

FVector AGrimReactiveProp::GetTargetPoint() const
{
	return HitBox->GetComponentLocation();
}

bool AGrimReactiveProp::CanBeTargetedBy(const AActor* Requester) const
{
	// 쓸모가 끝나 몸이 숨은 것(다 탄 덩굴 · 걷힌 막)은 락온이 잡지 않는다 — 주문이 빈자리에 헛맞지 않게
	return Super::CanBeTargetedBy(Requester) && !IsCollectedByLocalPlayer() && !IsBodyCleared();
}

bool AGrimReactiveProp::IsBodyCleared() const
{
	const FGrimReactivePropRow* Row = GetRow();
	return Row && Row->bAltHidesBody && Row->AltState.IsValid() && ElementalState && ElementalState->HasState(Row->AltState);
}

// ───── 상태 → 모습 · 보상 ─────

void AGrimReactiveProp::HandlePropStateChanged(UGrimElementalStateComponent* Component, FGameplayTag StateTag, float OldIntensity, float NewIntensity)
{
	const FGrimReactivePropRow* Row = GetRow();
	if (!Row)
	{
		return;
	}
	const bool bAppeared = OldIntensity <= 0.f && NewIntensity > 0.f;
	// 늦게 들어온 클라이언트가 이미 바뀐 상태를 받을 때는 한 번짜리 연출을 틀지 않는다
	const bool bLive = HasActorBegunPlay() && GetGameTimeSinceCreation() > 0.5f;

	// 세이브에서 되돌린 상태는 새로 생긴 일이 아니다 — 보상 · 옮겨 가기를 다시 하지 않는다(떨어진 픽업 · 자리는 따로 세이브된다)
	if (HasAuthority() && bAppeared && !Component->IsApplyingSave())
	{
		if (Row->RewardState.IsValid() && StateTag == Row->RewardState)
		{
			SpawnReward();
			GrimReactivePropLocal::SpawnCreaturesOnReward(this, CreaturesOnReward, RewardStream);
		}
		if (Row->DriftState.IsValid() && StateTag == Row->DriftState)
		{
			DriftWithWind();
		}
	}
	if (GetNetMode() != NM_DedicatedServer && bAppeared && bLive)
	{
		if (Row->BurstState.IsValid() && StateTag == Row->BurstState)
		{
			if (UNiagaraSystem* Burst = Row->BurstFX.LoadSynchronous())
			{
				UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, Burst, GetActorTransform().TransformPosition(Row->LoopFXOffset), GetActorRotation());
			}
		}
		if (Row->KickState.IsValid() && StateTag == Row->KickState)
		{
			StartKick();
		}
	}
	if (HasAuthority())
	{
		ScheduleReset();
	}
	UpdateBlocking();
	RefreshPropVisuals();
}

void AGrimReactiveProp::UpdateBlocking()
{
	const FGrimReactivePropRow* Row = GetRow();
	if (!Row)
	{
		return;
	}
	// 몸이 숨는 바뀐 모습(바람에 걷힌 솜 막 · 다 탄 마른 풀)이면 지나갈 수 있다
	const bool bCleared = IsBodyCleared();
	HitBox->SetCollisionResponseToChannel(ECC_Pawn, Row->bBlocksPawn && !bCleared ? ECR_Block : ECR_Overlap);
	const bool bHasBlocker = Row->BlockExtent.GetMin() > 0.f;
	PawnBlocker->SetCollisionEnabled(bHasBlocker && !bCleared ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
}

void AGrimReactiveProp::RefreshPropVisuals()
{
	if (GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	const FGrimReactivePropRow* Row = GetRow();
	if (!Row)
	{
		return;
	}

	bShowingAlt = Row->AltState.IsValid() && ElementalState->HasState(Row->AltState);
	const bool bCollected = IsCollectedByLocalPlayer();

	// 몸
	UStaticMesh* WantMesh = (bShowingAlt && !Row->AltMesh.IsNull()) ? Row->AltMesh.LoadSynchronous() : Row->Mesh.LoadSynchronous();
	UMaterialInterface* WantMaterial = (bShowingAlt && !Row->AltMaterial.IsNull()) ? Row->AltMaterial.LoadSynchronous() : Row->MeshMaterial.LoadSynchronous();
	if (BodyMesh->GetStaticMesh() != WantMesh)
	{
		BodyMesh->SetStaticMesh(WantMesh);
		BodyMesh->EmptyOverrideMaterials();
	}
	if (WantMaterial && BodyMesh->GetMaterial(0) != WantMaterial)
	{
		BodyMesh->SetMaterial(0, WantMaterial);
	}
	else if (!WantMaterial && BodyMesh->OverrideMaterials.Num() > 0 && WantMesh)
	{
		BodyMesh->EmptyOverrideMaterials();
	}
	const FVector Scale = (bShowingAlt && !Row->AltScale.IsNearlyZero()) ? Row->AltScale : Row->MeshScale;
	const FRotator Rotation = (bShowingAlt && Row->bAltUsesRotation) ? Row->AltRotation : Row->MeshRotation;
	BodyBaseTransform = FTransform(Rotation, Row->MeshOffset, Scale);
	if (KickElapsed < 0.f)
	{
		BodyMesh->SetRelativeTransform(BodyBaseTransform);
	}
	BodyMesh->SetHiddenInGame(!WantMesh || bCollected || (bShowingAlt && Row->bAltHidesBody));
	BodyMesh->SetVisibility(WantMesh != nullptr);

	// 덧붙은 메시
	bool bAccent = AccentMesh->GetStaticMesh() != nullptr && !bCollected;
	if (Row->AccentShow == EGrimPropAccentShow::Default)
	{
		bAccent &= !bShowingAlt;
	}
	else if (Row->AccentShow == EGrimPropAccentShow::Alt)
	{
		bAccent &= bShowingAlt;
	}
	AccentMesh->SetHiddenInGame(!bAccent);

	// 고리 이펙트
	bool bFX = LoopFX->GetAsset() != nullptr && !bCollected;
	switch (Row->LoopFXWhen)
	{
	case EGrimPropFXWhen::Day: bFX &= !IsNightNow(); break;
	case EGrimPropFXWhen::Night: bFX &= IsNightNow(); break;
	case EGrimPropFXWhen::Alt: bFX &= bShowingAlt; break;
	default: break;
	}
	if (Row->LoopFXHideState.IsValid() && ElementalState->HasState(Row->LoopFXHideState))
	{
		bFX = false;
	}
	if (HasActorBegunPlay())
	{
		if (bFX && !LoopFX->IsActive())
		{
			LoopFX->Activate(true);
		}
		else if (!bFX && LoopFX->IsActive())
		{
			LoopFX->Deactivate();
		}
	}
	SetActorEnableCollision(!bCollected || HasAuthority());
}

void AGrimReactiveProp::HandleNightChanged()
{
	RefreshPropVisuals();
}

bool AGrimReactiveProp::IsNightNow() const
{
	const UWorld* World = GetWorld();
	const UGrimTimeOfDaySubsystem* Time = World ? World->GetSubsystem<UGrimTimeOfDaySubsystem>() : nullptr;
	return Time && Time->IsNight();
}

FString AGrimReactiveProp::ResolveInstigatorKey(const AActor* Instigator)
{
	// 폰이면 그 사람, 투사체 · 번진 불이면 그 Instigator(폰). 플레이어가 아니면(비 · 낙뢰 · 번진 불의 소품) 빈 키 = 우선권 없음
	const APawn* Pawn = Cast<APawn>(Instigator);
	if (!Pawn && Instigator)
	{
		Pawn = Instigator->GetInstigator();
	}
	const APlayerState* PlayerState = Pawn ? Pawn->GetPlayerState() : nullptr;
	return PlayerState ? FGrimPlayerIdentity::ResolveServerSide(PlayerState) : FString();
}

void AGrimReactiveProp::SpawnReward()
{
	const FGrimReactivePropRow* Row = GetRow();
	if (!Row || (Row->Rewards.IsEmpty() && Row->BonusRewards.IsEmpty() && ExtraRewards.IsEmpty()))
	{
		return;
	}
	// 공격 채집(Q151): 땅에 떨어지고 가까이 가면 저절로 줍는다. 친 사람이 잠깐 먼저(Q280)
	const FString OwnerKey = ResolveInstigatorKey(ElementalState->GetLastStimulusInstigator());
	const float PriorityWindow = UGrimItemSettings::Get()->OwnerPriorityWindow;
	const FVector Base = GetActorTransform().TransformPosition(Row->RewardOffset);
	auto Drop = [&](FName Item, int32 Count)
	{
		FVector Location = Base;
		if (Row->RewardScatter > 0.f)
		{
			const float Angle = RewardStream.FRandRange(0.f, 2.f * PI);
			const float Radius = Row->RewardScatter * FMath::Sqrt(RewardStream.FRand());
			Location += FVector(FMath::Cos(Angle) * Radius, FMath::Sin(Angle) * Radius, 0.f);
		}
		if (AGrimItemPickup* Pickup = UGrimItemStatics::SpawnPickup(this, Item, Count, Location))
		{
			Pickup->SetOwnerPriority(OwnerKey, PriorityWindow);
			++RewardsSpawned;
			UE_LOG(LogGrimDressing, Log, TEXT("[Server] %s(%s): 보상 %s ×%d%s"), *GetName(), *PropId.ToString(), *Item.ToString(), Count,
				OwnerKey.IsEmpty() ? TEXT("") : *FString::Printf(TEXT(" · %s 먼저"), *OwnerKey));
		}
	};

	if (!Row->Rewards.IsEmpty())
	{
		const TArray<FGrimRewardEntry> Entries = FGrimDressingData::ParseRewards(Row->Rewards);
		const float Forced = GrimReactivePropLocal::CVarForceRewardRoll.GetValueOnGameThread();
		const float Roll = Forced >= 0.f ? FMath::Min(Forced, 0.999f) : RewardStream.FRand();
		const FGrimRewardEntry Picked = FGrimDressingData::PickReward(Entries, Row->NothingWeight, Roll);
		if (Picked.Item.IsNone())
		{
			UE_LOG(LogGrimDressing, Log, TEXT("[Server] %s(%s): 빈손"), *GetName(), *PropId.ToString());
		}
		else
		{
			Drop(Picked.Item, RewardStream.RandRange(Picked.Min, Picked.Max));
		}
	}
	// 고르지 않고 모두(사과나무: 사과 2~3 개 · 나뭇가지 1~2 개 — 하나씩 흩어 놓는다)
	for (const FGrimRewardEntry& Entry : FGrimDressingData::ParseRewards(Row->BonusRewards))
	{
		const int32 Count = RewardStream.RandRange(Entry.Min, Entry.Max);
		for (int32 i = 0; i < Count; ++i)
		{
			Drop(Entry.Item, 1);
		}
	}
	// 이 자리만 더 놓는 것(배치 스크립트가 적음)
	for (const FGrimRewardEntry& Entry : FGrimDressingData::ParseRewards(ExtraRewards))
	{
		Drop(Entry.Item, RewardStream.RandRange(Entry.Min, Entry.Max));
	}
}

void AGrimReactiveProp::DriftWithWind()
{
	const FGrimReactivePropRow* Row = GetRow();
	UWorld* World = GetWorld();
	if (!Row || !World)
	{
		return;
	}
	// 바람을 쏜 쪽을 모른다 — 가장 가까운 플레이어에게서 멀어지는 쪽(대개 시전자), 없으면 아무 쪽
	FVector Dir = FVector::ZeroVector;
	float Best = 3000.f * 3000.f;
	for (TActorIterator<APawn> It(World); It; ++It)
	{
		if (It->IsPlayerControlled())
		{
			const FVector Delta = GetActorLocation() - It->GetActorLocation();
			if (Delta.SizeSquared2D() < Best)
			{
				Best = Delta.SizeSquared2D();
				Dir = Delta.GetSafeNormal2D();
			}
		}
	}
	if (Dir.IsNearlyZero())
	{
		Dir = FRotator(0.f, RewardStream.FRandRange(0.f, 360.f), 0.f).Vector();
	}
	Dir = Dir.RotateAngleAxis(RewardStream.FRandRange(-25.f, 25.f), FVector::UpVector);
	const float Distance = RewardStream.FRandRange(Row->DriftDistance.X, FMath::Max(Row->DriftDistance.X, Row->DriftDistance.Y));
	FVector Target = GetActorLocation() + Dir * Distance;

	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimPropDrift), false, this);
	const float Depth = GetDefault<UGrimDressingSettings>()->DriftGroundTraceDepth;
	if (World->LineTraceSingleByChannel(Hit, Target + FVector(0.f, 0.f, Depth * 0.5f), Target - FVector(0.f, 0.f, Depth), ECC_Visibility, Params))
	{
		Target = Hit.ImpactPoint;
	}
	FlushNetDormancy();
	SetActorLocationAndRotation(Target, FRotator(0.f, RewardStream.FRandRange(0.f, 360.f), 0.f));
	bDrifted = true;
	UE_LOG(LogGrimDressing, Log, TEXT("[Server] %s(%s): 바람에 %.0f cm 날려 감"), *GetName(), *PropId.ToString(), Distance);
}

void AGrimReactiveProp::StartKick()
{
	KickElapsed = 0.f;
	SetActorTickEnabled(true);
}

void AGrimReactiveProp::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const FGrimReactivePropRow* Row = GetRow();
	if (!Row || KickElapsed < 0.f)
	{
		SetActorTickEnabled(false);
		return;
	}
	KickElapsed += DeltaSeconds;
	const float T = FMath::Clamp(KickElapsed / Row->KickSeconds, 0.f, 1.f);
	// 튀어 올랐다(포물선) 출렁이며 제자리로
	const float Up = Row->KickHeight * 4.f * T * (1.f - T);
	const float Wobble = FMath::Sin(T * PI * 6.f) * (1.f - T) * 8.f;
	FTransform Kicked = BodyBaseTransform;
	Kicked.AddToTranslation(FVector(Wobble, 0.f, Up));
	Kicked.ConcatenateRotation(FRotator(0.f, T * 540.f, 0.f).Quaternion());
	BodyMesh->SetRelativeTransform(Kicked);
	if (T >= 1.f)
	{
		KickElapsed = -1.f;
		BodyMesh->SetRelativeTransform(BodyBaseTransform);
		SetActorTickEnabled(false);
	}
}

// ───── 되돌리기 ─────

bool AGrimReactiveProp::GetInitialState(FGameplayTag& OutState, float& OutIntensity) const
{
	OutState = FGameplayTag();
	OutIntensity = 0.f;
	if (bOverrideInitialState)
	{
		OutState = InitialStateOverride;
		OutIntensity = InitialIntensityOverride;
	}
	else if (const FGrimReactivePropRow* Row = GetRow())
	{
		OutState = Row->InitialState;
		OutIntensity = Row->InitialIntensity;
	}
	return OutState.IsValid() && OutIntensity > 0.f;
}

void AGrimReactiveProp::SetInitialStateOverride(FGameplayTag NewState, float NewIntensity)
{
	bOverrideInitialState = true;
	InitialStateOverride = NewState;
	InitialIntensityOverride = NewIntensity;
	ApplyDefinition();
}

void AGrimReactiveProp::ClearInitialStateOverride()
{
	bOverrideInitialState = false;
	ApplyDefinition();
}

bool AGrimReactiveProp::IsAtInitialState() const
{
	FGameplayTag Initial;
	float InitialIntensity = 0.f;
	const bool bWantInitial = GetInitialState(Initial, InitialIntensity);
	int32 Live = 0;
	for (const FGrimElementalState& Item : ElementalState->GetStates().Items)
	{
		if (Item.Intensity <= 0.f)
		{
			continue;
		}
		++Live;
		if (!bWantInitial || Item.StateTag != Initial)
		{
			return false;
		}
	}
	return bWantInitial ? Live == 1 : Live == 0;
}

void AGrimReactiveProp::ResetToInitial()
{
	if (!HasAuthority())
	{
		return;
	}
	GetWorldTimerManager().ClearTimer(ResetTimer);
	ElementalState->ResetStates(ElementalState->InitialStates);
	UE_LOG(LogGrimDressing, Verbose, TEXT("[Server] %s(%s): 처음 상태로"), *GetName(), *PropId.ToString());
}

void AGrimReactiveProp::HandleDawn()
{
	const FGrimReactivePropRow* Row = GetRow();
	if (HasAuthority() && Row && Row->ResetRule == EGrimPropReset::Dawn && !IsAtInitialState())
	{
		ResetToInitial();
	}
}

void AGrimReactiveProp::HandleHourChanged(int32 Hour)
{
	RespawnIfDue(AGrimHarvestCell::GetGameDayNow(GetWorld()));
}

bool AGrimReactiveProp::RespawnIfDue(double NowDay)
{
	const FGrimReactivePropRow* Row = GetRow();
	if (!HasAuthority() || !Row || Row->ResetRule != EGrimPropReset::Respawn || RespawnDay < 0.0 || NowDay < RespawnDay)
	{
		return false;
	}
	UE_LOG(LogGrimDressing, Log, TEXT("[Server] %s(%s): 게임 %.2f 일 — 다시 났다"), *GetName(), *PropId.ToString(), NowDay);
	RespawnDay = -1.0;
	ResetToInitial();
	return true;
}

void AGrimReactiveProp::ScheduleReset()
{
	const FGrimReactivePropRow* Row = GetRow();
	UWorld* World = GetWorld();
	if (Row && World && HasAuthority() && Row->ResetRule == EGrimPropReset::Respawn)
	{
		// 자원 재생(Q153): 처음과 달라진 순간 게임 N 일 뒤를 적는다(이미 적혔으면 그대로 — 세이브에서 읽은 날 포함)
		if (IsAtInitialState())
		{
			RespawnDay = -1.0;
		}
		else if (RespawnDay < 0.0)
		{
			RespawnDay = AGrimHarvestCell::GetGameDayNow(World) + GetDefault<UGrimDressingSettings>()->ResourceRespawnGameDays;
		}
		return;
	}
	if (!Row || !World || !HasAuthority() || Row->ResetRule != EGrimPropReset::Seconds || Row->ResetSeconds <= 0.f)
	{
		return;
	}
	FTimerManager& Timers = World->GetTimerManager();
	if (IsAtInitialState())
	{
		Timers.ClearTimer(ResetTimer);
	}
	else if (!Timers.IsTimerActive(ResetTimer))
	{
		Timers.SetTimer(ResetTimer, this, &AGrimReactiveProp::ResetToInitial, Row->ResetSeconds, false);
	}
}

// ───── 줍기(수집품) ─────

bool AGrimReactiveProp::IsCollectedByLocalPlayer() const
{
	if (CollectedBy.Num() == 0)
	{
		return false;
	}
	const UWorld* World = GetWorld();
	if (!World || World->GetNetMode() == NM_DedicatedServer)
	{
		return false;
	}
	for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
	{
		const APlayerController* PC = It->Get();
		if (PC && PC->IsLocalController() && CollectedBy.Contains(FGrimPlayerIdentity::GetLocalPlayerId(PC->GetLocalPlayer())))
		{
			return true;
		}
	}
	return false;
}

bool AGrimReactiveProp::GetInteractionOffer(const APawn* Pawn, FGrimInteractionOffer& OutOffer) const
{
	const FGrimReactivePropRow* Row = GetRow();
	if (!Row || GetJournalId().IsNone() || !Pawn)
	{
		return false;
	}
	const float Distance = FVector::Dist(Pawn->GetActorLocation(), GetActorLocation());
	if (Distance > GetDefault<UGrimDressingSettings>()->CollectRadius)
	{
		return false;
	}
	const FString Key = GrimReactivePropLocal::KeyForPawn(Pawn);
	if (Key.IsEmpty() || CollectedBy.Contains(Key))
	{
		return false;
	}
	OutOffer.Distance = Distance;
	OutOffer.Prompt = FText::Format(LOCTEXT("Collect", "줍기 — {0}"), FText::FromString(Row->DisplayName.IsEmpty() ? PropId.ToString() : Row->DisplayName));
	OutOffer.Token = 0;
	return true;
}

bool AGrimReactiveProp::Interact(APawn* Pawn, int32 Token)
{
	const FGrimReactivePropRow* Row = GetRow();
	if (!HasAuthority() || !Row || GetJournalId().IsNone() || !Pawn)
	{
		return false;
	}
	const UGrimDressingSettings* Settings = GetDefault<UGrimDressingSettings>();
	if (FVector::Dist(Pawn->GetActorLocation(), GetActorLocation()) > Settings->CollectRadius + Settings->ServerReachSlack)
	{
		UE_LOG(LogGrimDressing, Warning, TEXT("[Server] %s: %s 이(가) 너무 멀다"), *GetName(), *GetNameSafe(Pawn));
		return false;
	}
	const FString Key = FGrimPlayerIdentity::ResolveServerSide(Pawn->GetPlayerState());
	if (Key.IsEmpty() || CollectedBy.Contains(Key))
	{
		return false;
	}
	FlushNetDormancy();
	CollectedBy.Add(Key);
	if (UGrimJournalComponent* Journal = UGrimJournalComponent::Find(Pawn))
	{
		Journal->AddEntry(GetJournalId());
	}
	UE_LOG(LogGrimDressing, Log, TEXT("[Server] %s(%s): %s 가 주움(%d명)"), *GetName(), *PropId.ToString(), *Key, CollectedBy.Num());
	RefreshPropVisuals();
	return true;
}

void AGrimReactiveProp::OnRep_PropId()
{
	ApplyDefinition();
	RefreshPropVisuals();
}

void AGrimReactiveProp::OnRep_CollectedBy()
{
	RefreshPropVisuals();
}

// ───── 세이브 ─────

FName AGrimReactiveProp::GetSaveId() const
{
	return FName(*FString::Printf(TEXT("Dressing.Prop.%s"), *GetName()));
}

void AGrimReactiveProp::WriteSaveData(FArchive& Ar)
{
	FTransform Where = GetActorTransform();
	double SavedRespawnDay = RespawnDay;
	Ar << CollectedBy;
	Ar << bDrifted;
	Ar << Where;
	Ar << SavedRespawnDay;
}

void AGrimReactiveProp::ReadSaveData(FArchive& Ar, int32 Version)
{
	TArray<FString> Collected;
	bool bWasDrifted = false;
	FTransform Where;
	double LoadedRespawnDay = -1.0;
	Ar << Collected;
	Ar << bWasDrifted;
	Ar << Where;
	if (Version >= 2)
	{
		Ar << LoadedRespawnDay;
	}
	FlushNetDormancy();
	// 재생 일은 절대 게임 일(시간 서브시스템이 누적 일수를 세이브) — 상태 컴포넌트가 먼저 읽혀 새로 적었어도 저장한 날로 되돌린다
	if (LoadedRespawnDay >= 0.0)
	{
		RespawnDay = LoadedRespawnDay;
	}
	CollectedBy = MoveTemp(Collected);
	bDrifted = bWasDrifted;
	if (bDrifted)
	{
		SetActorTransform(Where);
	}
	RefreshPropVisuals();
}

#undef LOCTEXT_NAMESPACE
