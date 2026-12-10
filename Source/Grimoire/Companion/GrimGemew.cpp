#include "Companion/GrimGemew.h"
#include "Companion/GrimCompanionComponent.h"
#include "Companion/GrimCompanionSettings.h"
#include "Companion/GrimCompanionTags.h"
#include "Companion/GrimGemewAnimInstance.h"
#include "Companion/GrimGemewBody.h"
#include "AbilitySystemComponent.h"
#include "AIController.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/WidgetComponent.h"
#include "Core/GrimGameplayTags.h"
#include "Engine/DataTable.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "Items/GrimInventoryComponent.h"
#include "Items/GrimItemSettings.h"
#include "Items/GrimItemTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/App.h"
#include "Net/UnrealNetwork.h"
#include "Sound/SoundBase.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Text/STextBlock.h"

namespace GrimGemewLocal
{
	const TCHAR* RoleName(const AActor* Actor)
	{
		return Actor && Actor->HasAuthority() ? TEXT("Server") : TEXT("Client");
	}

	const TCHAR* EmoteName(EGrimGemewEmote Emote)
	{
		switch (Emote)
		{
		case EGrimGemewEmote::Greet: return TEXT("Greet");
		case EGrimGemewEmote::Startle: return TEXT("Startle");
		case EGrimGemewEmote::Alert: return TEXT("Alert");
		case EGrimGemewEmote::Sulk: return TEXT("Sulk");
		case EGrimGemewEmote::Shake: return TEXT("Shake");
		case EGrimGemewEmote::Purr: return TEXT("Purr");
		default: return TEXT("-");
		}
	}

	/** 몸짓 → 말 없는 소리 종류(자리표시 — 설정 NonVerbalSounds) */
	FName EmoteSound(EGrimGemewEmote Emote)
	{
		switch (Emote)
		{
		case EGrimGemewEmote::Purr: return TEXT("Purr");
		case EGrimGemewEmote::Sulk: return TEXT("Hmph");
		case EGrimGemewEmote::Startle: return TEXT("Hiss");
		case EGrimGemewEmote::Greet: return TEXT("Chirp");
		case EGrimGemewEmote::Shake: return TEXT("Shake");
		default: return NAME_None;
		}
	}
}

AGrimGemew::AGrimGemew(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	bReplicates = true;
	SetReplicatingMovement(true);
	SetNetUpdateFrequency(30.f);

	AIControllerClass = AAIController::StaticClass();
	AutoPossessAI = EAutoPossessAI::Spawned;
	bUseControllerRotationYaw = false;
	bUseControllerRotationPitch = false;
	bUseControllerRotationRoll = false;

	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		Move->bOrientRotationToMovement = true;
		Move->bUseControllerDesiredRotation = false;
		Move->RotationRate = FRotator(0.f, 600.f, 0.f);
		Move->MaxWalkSpeed = 28.f; // 설정 Follow 가 덮는다(속도 사다리)
		Move->MaxFlySpeed = 650.f;
		Move->BrakingDecelerationFlying = 1200.f;
		Move->bCanWalkOffLedges = true; // 고양이는 작은 턱은 뛰어내린다 — 높으면 떨어지는 동안 활공으로 바꾼다
		Move->GetNavAgentPropertiesRef().bCanFly = true;
		Move->GetNavAgentPropertiesRef().bCanSwim = false;
		Move->bRunPhysicsWithNoController = true;
	}

	UCapsuleComponent* Capsule = GetCapsuleComponent();
	Capsule->InitCapsuleSize(22.f, 24.f);
	// 플레이어 · 생물을 밀거나 막지 않는다(발치를 맴돌아도 길을 막지 않게). 카메라도 막지 않는다.
	Capsule->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	Capsule->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Capsule->SetCanEverAffectNavigation(false);

	if (USkeletalMeshComponent* Body = GetMesh())
	{
		Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Body->SetGenerateOverlapEvents(false);
		Body->SetCanEverAffectNavigation(false);
		Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
		Body->bEnableUpdateRateOptimizations = true;
	}

	AbilitySystem = CreateDefaultSubobject<UAbilitySystemComponent>(TEXT("AbilitySystem"));
	AbilitySystem->SetIsReplicated(true);
	AbilitySystem->SetReplicationMode(EGameplayEffectReplicationMode::Minimal);

	CarryMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CarryMesh"));
	CarryMesh->SetupAttachment(GetMesh());
	CarryMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	CarryMesh->SetGenerateOverlapEvents(false);
	CarryMesh->SetCanEverAffectNavigation(false);
	CarryMesh->SetVisibility(false);
	CarryMesh->SetCastShadow(true);

	NameTag = CreateDefaultSubobject<UWidgetComponent>(TEXT("NameTag"));
	NameTag->SetupAttachment(GetCapsuleComponent());
	NameTag->SetWidgetSpace(EWidgetSpace::Screen);
	NameTag->SetDrawAtDesiredSize(true);
	NameTag->SetPivot(FVector2D(0.5f, 1.f));
	NameTag->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	NameTag->SetGenerateOverlapEvents(false);
	NameTag->SetVisibility(false);
}

AGrimGemew* AGrimGemew::SpawnFor(UGrimCompanionComponent* InCompanion, const FVector& FootLocation, float Yaw, EGrimGemewState StartState)
{
	UWorld* World = InCompanion ? InCompanion->GetWorld() : nullptr;
	if (!World || World->GetNetMode() == NM_Client)
	{
		return nullptr;
	}
	const float HalfHeight = UGrimCompanionSettings::Get()->CapsuleHalfHeight;
	const FTransform Transform(FRotator(0.f, Yaw, 0.f), FootLocation + FVector(0.f, 0.f, HalfHeight + 2.f));
	AGrimGemew* Gemew = World->SpawnActorDeferred<AGrimGemew>(AGrimGemew::StaticClass(), Transform, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
	if (!Gemew)
	{
		return nullptr;
	}
	Gemew->InitServer(InCompanion, StartState);
	Gemew->FinishSpawning(Transform);
	return Gemew;
}

void AGrimGemew::InitServer(UGrimCompanionComponent* InCompanion, EGrimGemewState StartState)
{
	Companion = InCompanion;
	OwnerPlayerState = InCompanion->GetPlayerState();
	const FGrimGemewRecord& Record = InCompanion->GetRecord();
	PetName = Record.Name;
	Seed = Record.Seed;
	MoodState.Mood = Record.Mood;
	MoodState.Bond = Record.Bond;
	State = StartState;
}

// ───────────────────────── 생명 주기 ─────────────────────────

void AGrimGemew::BeginPlay()
{
	Super::BeginPlay();
	AbilitySystem->InitAbilityActorInfo(this, this);
	ApplyBodyLocal();
	if (UGrimInteractableSubsystem* Interactables = GetWorld()->GetSubsystem<UGrimInteractableSubsystem>())
	{
		Interactables->Register(this);
	}
	if (HasAuthority())
	{
		const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
		const double Now = GetWorld()->GetTimeSeconds();
		StateSince = Now;
		OwnerIdleSince = Now;
		WaitSince = Now;
		// 첫 선물은 조금 빨리(만나고 몇 분 안에 「얘 뭐 물어 왔어」를 보게)
		NextGiftTime = Now + FMath::FRandRange(Settings->Gift.IntervalMin * 0.4f, Settings->Gift.IntervalMin * 0.7f);
		SetAbilityTag(State);
		SetMoodTag(GrimCompanionMath::ResolveMood(MoodState, false, Settings->Mood));
		GetWorldTimerManager().SetTimer(ThinkTimer, this, &AGrimGemew::Think, Settings->ThinkSeconds, true, FMath::FRandRange(0.f, Settings->ThinkSeconds));
		GetWorldTimerManager().SetTimer(ScanTimer, this, &AGrimGemew::Scan, Settings->Callout.ScanSeconds, true, FMath::FRandRange(0.5f, 1.5f));
		GetWorldTimerManager().SetTimer(MoodTimer, this, &AGrimGemew::TickMoodServer, Settings->Mood.TickSeconds, true, Settings->Mood.TickSeconds);
		SetActorTickEnabled(true);
		UE_LOG(LogGrimCompanion, Display, TEXT("[Server] 젬냥 나타남 — 주인 %s · 상태 %s · 이름 「%s」 · 기분 %.0f · 유대 %.1f"),
			*GetNameSafe(OwnerPlayerState), GrimCompanionMath::StateName(State), *GetDisplayName(), MoodState.Mood, MoodState.Bond);
	}
}

void AGrimGemew::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearAllTimersForObject(this);
		if (UGrimInteractableSubsystem* Interactables = World->GetSubsystem<UGrimInteractableSubsystem>())
		{
			Interactables->Unregister(this);
		}
	}
	Super::EndPlay(EndPlayReason);
}

void AGrimGemew::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AGrimGemew, OwnerPlayerState);
	DOREPLIFETIME(AGrimGemew, State);
	DOREPLIFETIME(AGrimGemew, Fly);
	DOREPLIFETIME(AGrimGemew, Step);
	DOREPLIFETIME(AGrimGemew, Mood);
	DOREPLIFETIME(AGrimGemew, Emote);
	DOREPLIFETIME(AGrimGemew, EmoteSerial);
	DOREPLIFETIME(AGrimGemew, CarriedItem);
	DOREPLIFETIME(AGrimGemew, PetName);
	DOREPLIFETIME(AGrimGemew, LookTarget);
	DOREPLIFETIME(AGrimGemew, LookUntil);
	DOREPLIFETIME(AGrimGemew, SpeakStart);
	DOREPLIFETIME(AGrimGemew, SpeakSeconds);
	DOREPLIFETIME(AGrimGemew, Seed);
}

// ───────────────────────── 겉모습(각 기기) ─────────────────────────

void AGrimGemew::ApplyBodyLocal()
{
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	GetCapsuleComponent()->SetCapsuleSize(Settings->CapsuleRadius, Settings->CapsuleHalfHeight);
	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		Move->MaxWalkSpeed = Settings->Follow.WalkSpeed;
		Move->MaxFlySpeed = Settings->Follow.FlySpeed;
		Move->MaxStepHeight = FMath::Min(Settings->Follow.MaxStepUp * 0.45f, Settings->CapsuleHalfHeight * 2.f);
	}
	USkeletalMeshComponent* Body = GetMesh();
	// 그리지 않는 프로세스(-nullrhi 점검 · 전용 서버)는 메시 · 애님을 싣지 않는다 — 생물 리깅 몸과 같은 규칙
	if (!Body || !FApp::CanEverRender() || GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	const UGrimGemewBody* BodyAsset = UGrimCompanionSettings::LoadBody();
	USkeletalMesh* MeshAsset = BodyAsset ? BodyAsset->Mesh.LoadSynchronous() : nullptr;
	if (!MeshAsset)
	{
		UE_LOG(LogGrimCompanion, Warning, TEXT("젬냥 메시를 못 실음 %s"), BodyAsset ? *BodyAsset->Mesh.ToString() : TEXT("(몸 DataAsset 없음)"));
		return;
	}
	Body->SetSkeletalMeshAsset(MeshAsset);
	Body->SetRelativeLocation(FVector(0.f, 0.f, -Settings->CapsuleHalfHeight) + BodyAsset->MeshOffset);
	Body->SetRelativeRotation(BodyAsset->MeshRotation);
	// 손님 화면은 움직임을 부드럽게 잇느라 메시를 이 기준 자리로 되돌린다 — 안 알리면 옆으로 90° 돌고 캡슐 절반만큼 떠서 걷는다(QA-GEM-010)
	CacheInitialMeshOffset(Body->GetRelativeLocation(), Body->GetRelativeRotation());
	Body->SetRelativeScale3D(FVector(BodyAsset->MeshScale));
	// 동작 안에 뿌리 높이(떠 있기 45 · 날기 60 cm)가 있어 쉰 자세 경계로는 날 때 잘린다 — 고정 경계를 넉넉히
	Body->bComponentUseFixedSkelBounds = true;
	Body->SetBoundsScale(1.8f);
	Body->SetAnimationMode(EAnimationMode::AnimationBlueprint);
	Body->SetAnimInstanceClass(UGrimGemewAnimInstance::StaticClass());
	CarryMesh->AttachToComponent(Body, FAttachmentTransformRules::SnapToTargetNotIncludingScale, BodyAsset->MouthSocket);
	RefreshCarryMesh();
	RefreshNameTag();
	RefreshCrystal();
}

void AGrimGemew::RefreshCarryMesh()
{
	const FGrimItemDefinition* Def = CarriedItem.IsNone() ? nullptr : UGrimItemSettings::GetDatabase().Find(CarriedItem);
	if (!Def || !GetMesh() || !GetMesh()->GetSkeletalMeshAsset())
	{
		CarryMesh->SetVisibility(false);
		return;
	}
	// 아이템 픽업과 같은 기본 도형 + 표의 색(아트 전 임시) — 크기는 입에 물 만큼
	const TCHAR* Path = TEXT("/Engine/BasicShapes/Cube.Cube");
	switch (Def->Row.Shape)
	{
	case EGrimPickupShape::Sphere: Path = TEXT("/Engine/BasicShapes/Sphere.Sphere"); break;
	case EGrimPickupShape::Cylinder: Path = TEXT("/Engine/BasicShapes/Cylinder.Cylinder"); break;
	case EGrimPickupShape::Cone: Path = TEXT("/Engine/BasicShapes/Cone.Cone"); break;
	default: break;
	}
	if (UStaticMesh* Shape = LoadObject<UStaticMesh>(nullptr, Path))
	{
		CarryMesh->SetStaticMesh(Shape);
		if (UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")))
		{
			UMaterialInstanceDynamic* Material = UMaterialInstanceDynamic::Create(Base, this);
			Material->SetVectorParameterValue(TEXT("Color"), Def->Row.Color);
			CarryMesh->SetMaterial(0, Material);
		}
	}
	const float Size = UGrimCompanionSettings::Get()->Gift.CarrySize;
	CarryMesh->SetWorldScale3D(FVector(Size / 100.f));
	CarryMesh->SetVisibility(true);
}

void AGrimGemew::RefreshNameTag()
{
	if (!NameTag || !FApp::CanEverRender() || GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	const bool bShow = !PetName.IsEmpty();
	NameTag->SetRelativeLocation(FVector(0.f, 0.f, UGrimCompanionSettings::Get()->NameTagHeight - UGrimCompanionSettings::Get()->CapsuleHalfHeight));
	if (bShow)
	{
		FSlateFontInfo Font = FCoreStyle::GetDefaultFontStyle(TEXT("Bold"), 13);
		Font.OutlineSettings.OutlineSize = 1;
		Font.OutlineSettings.OutlineColor = FLinearColor(0.f, 0.f, 0.f, 0.85f);
		NameTag->SetSlateWidget(
			SNew(STextBlock)
			.Text(FText::FromString(PetName))
			.Font(Font)
			.ColorAndOpacity(FLinearColor(1.f, 0.92f, 0.96f)));
	}
	NameTag->SetVisibility(bShow);
}

void AGrimGemew::RefreshCrystal()
{
	USkeletalMeshComponent* Body = GetMesh();
	if (!Body || !Body->GetSkeletalMeshAsset())
	{
		return;
	}
	// 결정 빛 = 기분 색(얼굴 시트). 재질에 CrystalColorParameter 가 있는 슬롯만 칠한다 — 없으면 아무 일 없음(Q355: 재질 파라미터 요청)
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	const FLinearColor Color = Settings->GetCrystalGlow(Mood); // 얼굴 시트 색 → 발광용(채도 · 세기만 감정별로)
	for (int32 Slot = 0; Slot < Body->GetNumMaterials(); ++Slot)
	{
		UMaterialInterface* Material = Body->GetMaterial(Slot);
		FLinearColor Existing;
		if (!Material || !Material->GetVectorParameterValue(FHashedMaterialParameterInfo(Settings->CrystalColorParameter), Existing))
		{
			continue;
		}
		UMaterialInstanceDynamic* Dynamic = Cast<UMaterialInstanceDynamic>(Material);
		if (!Dynamic)
		{
			Dynamic = Body->CreateDynamicMaterialInstance(Slot, Material);
		}
		if (Dynamic)
		{
			Dynamic->SetVectorParameterValue(Settings->CrystalColorParameter, Color);
		}
	}
}

void AGrimGemew::PlayNonVerbal(FName Kind)
{
	if (Kind.IsNone())
	{
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now - LastNonVerbalTime < 0.4)
	{
		return;
	}
	LastNonVerbalTime = Now;
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	const FSoftObjectPath* Path = Settings->NonVerbalSounds.Find(Kind);
	// 그리지 않는 프로세스(-nullrhi 2인 점검)는 소리를 싣지 않고 로그만 — 「남에게는 말 없는 소리만」 확인
	USoundBase* Sound = Path && FApp::CanEverRender() ? Cast<USoundBase>(Path->TryLoad()) : nullptr;
	if (Sound)
	{
		UGameplayStatics::PlaySoundAtLocation(this, Sound, GetActorLocation());
	}
	UE_LOG(LogGrimCompanion, Log, TEXT("[%s] 젬냥(%s) 말 없는 소리 %s%s"), GrimGemewLocal::RoleName(this), *GetNameSafe(OwnerPlayerState), *Kind.ToString(), Sound ? TEXT("") : TEXT("(자리표시 — 소리 없음, Q330)"));
}

void AGrimGemew::OnRep_Look()
{
}

void AGrimGemew::OnRep_Carried()
{
	RefreshCarryMesh();
}

void AGrimGemew::OnRep_PetName()
{
	RefreshNameTag();
}

void AGrimGemew::OnRep_Mood()
{
	RefreshCrystal();
}

void AGrimGemew::OnRep_Speak()
{
	// 대사 · 자막은 주인 기기에서만(UGrimCompanionComponent::Client_Line). 남에게는 말 없는 소리만.
	const APlayerController* OwnerController = OwnerPlayerState ? OwnerPlayerState->GetPlayerController() : nullptr;
	const bool bMine = OwnerController && OwnerController->IsLocalController();
	if (!bMine && IsSpeaking())
	{
		// Q330: 남에게는 가끔 냥냥 소리만 — 같은 젬냥은 OthersTalkSoundSeconds 에 한 번
		const UWorld* World = GetWorld();
		const double Now = World ? World->GetTimeSeconds() : 0.0;
		if (LastOthersTalkTime < 0.0 || Now - LastOthersTalkTime >= UGrimCompanionSettings::Get()->OthersTalkSoundSeconds)
		{
			LastOthersTalkTime = Now;
			PlayNonVerbal(TEXT("Talk"));
		}
		else
		{
			UE_LOG(LogGrimCompanion, Log, TEXT("[%s] 젬냥(%s) 말 없는 소리 Talk 거름(%.0f 초 안)"), GrimGemewLocal::RoleName(this), *GetNameSafe(OwnerPlayerState), UGrimCompanionSettings::Get()->OthersTalkSoundSeconds);
		}
	}
}

void AGrimGemew::OnRep_Emote()
{
	PlayNonVerbal(GrimGemewLocal::EmoteSound(Emote));
}

// ───────────────────────── 조회 ─────────────────────────

double AGrimGemew::GetServerNow() const
{
	const UWorld* World = GetWorld();
	const AGameStateBase* GameState = World ? World->GetGameState() : nullptr;
	return GameState ? GameState->GetServerWorldTimeSeconds() : (World ? World->GetTimeSeconds() : 0.0);
}

bool AGrimGemew::GetLookTarget(FVector& OutTarget) const
{
	if (LookUntil > GetServerNow())
	{
		OutTarget = LookTarget;
		return true;
	}
	return false;
}

bool AGrimGemew::IsSpeaking() const
{
	return SpeakStart >= 0.f && GetServerNow() - SpeakStart < SpeakSeconds;
}

FString AGrimGemew::GetDisplayName() const
{
	return PetName.IsEmpty() ? FString(TEXT("젬냥")) : PetName;
}

float AGrimGemew::GetGroundSpeed() const
{
	return GetVelocity().Size2D();
}

FString AGrimGemew::DescribeServer() const
{
	const APawn* OwnerPawn = OwnerPlayerState ? OwnerPlayerState->GetPawn() : nullptr;
	const float Distance = OwnerPawn ? FVector::Dist2D(GetActorLocation(), OwnerPawn->GetActorLocation()) : -1.f;
	return FString::Printf(TEXT("gemew owner=%s pawn=%s state=%s fly=%s move=%s mood=%s(%.0f) bond=%.1f carry=%s name=%s dist=%.0f gifts=%d callouts=%d mode=%d"),
		*GetNameSafe(OwnerPlayerState), *GetNameSafe(OwnerPawn), GrimCompanionMath::StateName(State), GrimCompanionMath::FlyName(Fly), GrimCompanionMath::MoveName(LastMove),
		*GrimCompanionMath::MoodName(Mood).ToString(), MoodState.Mood, MoodState.Bond, CarriedItem.IsNone() ? TEXT("-") : *CarriedItem.ToString(),
		PetName.IsEmpty() ? TEXT("-") : *PetName, Distance, GiftCount, CalloutCount, GetCharacterMovement() ? static_cast<int32>(GetCharacterMovement()->MovementMode.GetValue()) : -1);
}

FString AGrimGemew::DescribeLocal() const
{
	const APlayerController* OwnerController = OwnerPlayerState ? OwnerPlayerState->GetPlayerController() : nullptr;
	const bool bMine = OwnerController && OwnerController->IsLocalController();
	const UGrimGemewAnimInstance* Anim = GetMesh() ? Cast<UGrimGemewAnimInstance>(GetMesh()->GetAnimInstance()) : nullptr;
	// 걸음: 복제된 속도로 애님과 같은 문턱(그리지 않는 기기는 애님이 없어 몸 DataAsset 기본값으로 — 2인 점검이 남의 기기 걸음을 본다)
	const UGrimGemewBody* Body = Anim && Anim->GetBody() ? Anim->GetBody() : GetDefault<UGrimGemewBody>();
	const float Speed = GetVelocity().Size2D();
	const int32 Gait = Speed <= 15.f ? -1 : GrimCompanionMath::PickGaitAnim(Speed, 0, Body->TrotAnimMinSpeed, Body->RunAnimMinSpeed, 0.f, true);
	return FString::Printf(TEXT("gemew owner=%s mine=%d state=%s fly=%s spd=%.0f gait=%s mood=%s carry=%s name=%s tag=%d anim=%s emote=%s"),
		*GetNameSafe(OwnerPlayerState), bMine ? 1 : 0, GrimCompanionMath::StateName(State), GrimCompanionMath::FlyName(Fly),
		Speed, Gait < 0 ? TEXT("-") : (Gait == 2 ? TEXT("Run") : (Gait == 1 ? TEXT("Trot") : TEXT("Walk"))),
		*GrimCompanionMath::MoodName(Mood).ToString(), CarriedItem.IsNone() ? TEXT("-") : *CarriedItem.ToString(), PetName.IsEmpty() ? TEXT("-") : *PetName,
		AbilitySystem && AbilitySystem->HasMatchingGameplayTag(GrimCompanionMath::MoodTag(Mood)) ? 1 : 0,
		Anim ? UGrimGemewAnimInstance::ClipName(Anim->GetBodyClip()) : TEXT("-"), GrimGemewLocal::EmoteName(Emote));
}

// ───────────────────────── 속성 자극 · F ─────────────────────────

void AGrimGemew::ApplyElementalStimulus(const FGrimElementalStimulus& Stimulus, AActor* StimulusInstigator)
{
	if (!HasAuthority() || !Stimulus.Element.MatchesTag(GrimTags::Element_Water))
	{
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	const bool bWasWet = WetUntil > Now;
	WetUntil = Now + 20.0;
	if (!bWasWet)
	{
		ServerMoodEvent(TEXT("Wet"));
		ServerEmote(EGrimGemewEmote::Shake);
		ServerSpeak(TEXT("Wet"));
	}
}

float AGrimGemew::GetElementalStateIntensity(const FGameplayTag& StateTag) const
{
	return StateTag == GrimTags::State_Wet && WetUntil > GetWorld()->GetTimeSeconds() ? 1.f : 0.f;
}

bool AGrimGemew::GetInteractionOffer(const APawn* Pawn, FGrimInteractionOffer& OutOffer) const
{
	if (!Pawn || State == EGrimGemewState::SleepBelly || State == EGrimGemewState::WakeUp || Fly != EGrimGemewFly::None)
	{
		return false;
	}
	const float Distance = FVector::Dist(Pawn->GetActorLocation(), GetActorLocation());
	if (Distance > UGrimCompanionSettings::Get()->PetRadius)
	{
		return false;
	}
	OutOffer.Distance = Distance;
	OutOffer.Priority = UGrimCompanionSettings::Get()->PetInteractPriority;   // 상자 · 문이 닿으면 양보
	// 주인: 짧게 = 쓰다듬기, 길게 = 동행 메뉴(Q356 — 주인 기기의 FGrimCompanionControls 가 F 를 맡는다)
	const bool bOwner = Pawn->GetPlayerState() == OwnerPlayerState;
	OutOffer.Prompt = FText::FromString(bOwner ? FString::Printf(TEXT("%s 쓰다듬기 (길게: 동행 메뉴)"), *GetDisplayName()) : FString::Printf(TEXT("%s 쓰다듬기"), *GetDisplayName()));
	OutOffer.Token = 0;
	return true;
}

bool AGrimGemew::Interact(APawn* Pawn, int32 Token)
{
	if (!HasAuthority() || !Pawn || FVector::Dist(Pawn->GetActorLocation(), GetActorLocation()) > UGrimCompanionSettings::Get()->PetRadius + 80.f)
	{
		return false;
	}
	if (Pawn->GetPlayerState() == OwnerPlayerState)
	{
		// 주인의 F 는 주인 기기가 누른 시간을 보고 따로 청한다(짧게 = Server_Command Pet, 길게 = 메뉴) — 여기서 쓰다듬으면 길게 눌러도 쓰다듬어진다
		UE_LOG(LogGrimCompanion, Display, TEXT("[Server] 젬냥(%s) 주인의 F — 건너뜀(주인 기기 조작이 맡음)"), *GetNameSafe(OwnerPlayerState));
		return true;
	}
	ServerPet(Pawn);
	return true;
}

// ───────────────────────── 서버: 요청 ─────────────────────────

void AGrimGemew::ServerPet(APawn* ByPawn)
{
	if (!HasAuthority() || !ByPawn)
	{
		return;
	}
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	const double Now = GetWorld()->GetTimeSeconds();
	const bool bOwner = ByPawn->GetPlayerState() == OwnerPlayerState;
	const int32 Day = GetGameDay();
	if (PetsDay != Day)
	{
		PetsDay = Day;
		PetsToday = 0;
	}
	const bool bAsleep = State == EGrimGemewState::Wait || State == EGrimGemewState::FirstNight || State == EGrimGemewState::Campfire;
	switch (GrimCompanionMath::DecidePet(bOwner, PetsToday, Settings->PetsPerDay))
	{
	case GrimCompanionMath::EPetReaction::Accept:
		++PetsToday;
		ServerMoodEvent(TEXT("Pet"));
		ServerEmote(EGrimGemewEmote::Purr);
		ServerSpeak(TEXT("Pet"));
		if (!bAsleep)
		{
			FacePawn = ByPawn;
			PetHoldUntil = Now + Settings->PetSeconds;
			StopMoving();
		}
		break;
	case GrimCompanionMath::EPetReaction::TooMuch:
		ServerMoodEvent(TEXT("PetTooMuch"));
		ServerEmote(EGrimGemewEmote::Sulk);
		ServerSpeak(TEXT("PetTooMuch"));
		break;
	case GrimCompanionMath::EPetReaction::Dodge:
		ServerMoodEvent(TEXT("DodgeStranger"));
		if (bAsleep || State == EGrimGemewState::Dodge)
		{
			ServerEmote(EGrimGemewEmote::Sulk); // 자는 중엔 꼬리만 탁
			break;
		}
		StateBeforeDodge = State;
		SetState(EGrimGemewState::Dodge, Settings->PetSeconds);
		ServerEmote(EGrimGemewEmote::Startle);
		{
			// 낯선 손에서 폴짝 비켜난다(주인 쪽으로)
			const APawn* OwnerPawn = OwnerPlayerState ? OwnerPlayerState->GetPawn() : nullptr;
			FVector Away = (GetActorLocation() - ByPawn->GetActorLocation()).GetSafeNormal2D();
			if (OwnerPawn)
			{
				Away = (Away + (OwnerPawn->GetActorLocation() - GetActorLocation()).GetSafeNormal2D()).GetSafeNormal2D();
			}
			LaunchCharacter(Away * 380.f + FVector(0.f, 0.f, 320.f), true, true);
		}
		break;
	}
	UE_LOG(LogGrimCompanion, Display, TEXT("[Server] 젬냥(%s) 쓰다듬기 — %s 이(가) %s(오늘 %d)"), *GetNameSafe(OwnerPlayerState),
		*GetNameSafe(ByPawn->GetPlayerState()), bOwner ? (PetsToday <= Settings->PetsPerDay ? TEXT("주인 — 좋아함") : TEXT("주인 — 너무 자주")) : TEXT("남 — 피함"), PetsToday);
}

bool AGrimGemew::ServerFeed(FName ItemId)
{
	if (!HasAuthority() || ItemId.IsNone())
	{
		return false;
	}
	const FGrimItemDefinition* Def = UGrimItemSettings::GetDatabase().Find(ItemId);
	UGrimInventoryComponent* Bag = OwnerPlayerState ? UGrimInventoryComponent::FindForActor(OwnerPlayerState) : nullptr;
	if (!Def || Def->Row.Kind != EGrimItemKind::Food || !Bag || Bag->CountOf(ItemId) <= 0)
	{
		UE_LOG(LogGrimCompanion, Display, TEXT("[Server] 젬냥(%s) 먹이 거절 — %s(음식이 아니거나 가방에 없음)"), *GetNameSafe(OwnerPlayerState), *ItemId.ToString());
		return false;
	}
	Bag->RemoveItem(ItemId, 1);
	const bool bFavorite = UGrimCompanionSettings::Get()->FavoriteFoods.Contains(ItemId);
	ServerMoodEvent(bFavorite ? TEXT("FedFavorite") : TEXT("Fed"));
	ServerEmote(EGrimGemewEmote::Purr);
	ServerSpeak(TEXT("Feed"));
	UE_LOG(LogGrimCompanion, Display, TEXT("[Server] 젬냥(%s) 먹이 %s%s"), *GetNameSafe(OwnerPlayerState), *ItemId.ToString(), bFavorite ? TEXT("(좋아하는 것)") : TEXT(""));
	return true;
}

void AGrimGemew::ServerSetName(const FString& NewName)
{
	if (!HasAuthority())
	{
		return;
	}
	PetName = GrimCompanionMath::SanitizeName(NewName, UGrimCompanionSettings::Get()->MaxNameLength);
	RefreshNameTag();
	if (UGrimCompanionComponent* OwnerComp = Companion.Get())
	{
		OwnerComp->GetRecordMutable().Name = PetName;
	}
	if (!PetName.IsEmpty())
	{
		ServerMoodEvent(TEXT("Named"));
		ServerSpeak(TEXT("Named"), true);
	}
	UE_LOG(LogGrimCompanion, Display, TEXT("[Server] 젬냥(%s) 이름 「%s」"), *GetNameSafe(OwnerPlayerState), *GetDisplayName());
}

void AGrimGemew::ServerCommandWait()
{
	if (!HasAuthority() || State == EGrimGemewState::FirstNight || State == EGrimGemewState::SleepBelly || State == EGrimGemewState::Wait)
	{
		return;
	}
	CarriedItem = NAME_None; // 선물 가는 길이었으면 그만둔다
	RefreshCarryMesh();
	StopMoving();
	SetFly(EGrimGemewFly::None);
	GetCharacterMovement()->SetMovementMode(MOVE_Falling);
	SetState(EGrimGemewState::Wait);
	WaitSince = GetWorld()->GetTimeSeconds();
	bAloneNoticed = false;
	ServerSpeak(TEXT("Wait"));
}

void AGrimGemew::ServerCommandFollow()
{
	if (!HasAuthority())
	{
		return;
	}
	if (State == EGrimGemewState::Wait || State == EGrimGemewState::Campfire)
	{
		SetState(EGrimGemewState::Follow);
		ServerSpeak(TEXT("Follow"));
	}
}

void AGrimGemew::ServerStartFollowing(bool bWithGreeting)
{
	if (!HasAuthority())
	{
		return;
	}
	SetState(EGrimGemewState::Follow);
	if (bWithGreeting)
	{
		ServerEmote(EGrimGemewEmote::Greet);
		ServerMoodEvent(TEXT("Greet"));
		ServerSpeak(TEXT("Meet"), true);
	}
}

void AGrimGemew::ServerEmote(EGrimGemewEmote NewEmote)
{
	if (!HasAuthority())
	{
		return;
	}
	Emote = NewEmote;
	++EmoteSerial;
	PurrUntil = Emote == EGrimGemewEmote::Purr ? GetWorld()->GetTimeSeconds() + UGrimCompanionSettings::Get()->PetSeconds : 0.0;
	// 반가움 · 놀람엔 잠깐 떠 있다(#rig-fly ④) — 땅에서 따라오던 중일 때만
	if ((NewEmote == EGrimGemewEmote::Greet || NewEmote == EGrimGemewEmote::Startle) && Fly == EGrimGemewFly::None
		&& (State == EGrimGemewState::Follow || State == EGrimGemewState::FirstNight) && GetCharacterMovement()->IsMovingOnGround())
	{
		SetFly(EGrimGemewFly::Hover);
		EmoteHoverUntil = GetWorld()->GetTimeSeconds() + UGrimCompanionSettings::Get()->Follow.EmoteHoverSeconds;
	}
	if (GetNetMode() != NM_DedicatedServer)
	{
		OnRep_Emote();
	}
}

bool AGrimGemew::ServerMoodEvent(FName EventId)
{
	const UDataTable* Table = UGrimCompanionSettings::GetMoodTable();
	const FGrimGemewMoodEventRow* Row = Table ? Table->FindRow<FGrimGemewMoodEventRow>(EventId, TEXT("젬냥 기분"), false) : nullptr;
	if (!HasAuthority() || !Row)
	{
		UE_CLOG(HasAuthority() && !Row, LogGrimCompanion, Warning, TEXT("젬냥 기분 사건 표에 없는 %s"), *EventId.ToString());
		return false;
	}
	if (!GrimCompanionMath::ApplyMoodEvent(MoodState, EventId, *Row, GetWorld()->GetTimeSeconds(), GetGameDay()))
	{
		return false;
	}
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	const float Hour = GetGameHour();
	const bool bSleepyTime = GrimCompanionMath::IsSleepyHour(Hour, Settings->Mood.SleepyFromHour, Settings->Mood.SleepyToHour);
	SetMoodTag(GrimCompanionMath::ResolveMood(MoodState, bSleepyTime && State != EGrimGemewState::Follow, Settings->Mood));
	if (UGrimCompanionComponent* OwnerComp = Companion.Get())
	{
		OwnerComp->GetRecordMutable().Mood = MoodState.Mood;
		OwnerComp->GetRecordMutable().Bond = MoodState.Bond;
	}
	UE_LOG(LogGrimCompanion, Log, TEXT("[Server] 젬냥(%s) 기분 사건 %s → 기분 %.0f · 유대 %.1f · %s"), *GetNameSafe(OwnerPlayerState),
		*EventId.ToString(), MoodState.Mood, MoodState.Bond, *GrimCompanionMath::MoodName(Mood).ToString());
	return true;
}

void AGrimGemew::SetMoodStateServer(float InMood, float InBond)
{
	MoodState.Mood = FMath::Clamp(InMood, 0.f, 100.f);
	MoodState.Bond = FMath::Max(0.f, InBond);
	SetMoodTag(GrimCompanionMath::ResolveMood(MoodState, false, UGrimCompanionSettings::Get()->Mood));
}

bool AGrimGemew::ServerSpeak(FName Branch, bool bIgnoreCooldown)
{
	const UDataTable* Table = UGrimCompanionSettings::GetLinesTable();
	UGrimCompanionComponent* OwnerComp = Companion.Get();
	if (!HasAuthority() || !Table || !OwnerComp)
	{
		return false;
	}
	TArray<TPair<FName, const FGrimGemewLineRow*>> Rows;
	const FGrimGemewLineRow* First = nullptr;
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FGrimGemewLineRow* Row = reinterpret_cast<const FGrimGemewLineRow*>(Pair.Value);
		if (Row->Branch == Branch)
		{
			Rows.Emplace(Pair.Key, Row);
			First = First ? First : Row;
		}
	}
	if (!First)
	{
		return false;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	APawn* OwnerPawn = OwnerPlayerState ? OwnerPlayerState->GetPawn() : nullptr;
	if (!GrimCompanionMath::CanSpeak(First->Kind, OwnerPawn && IsOwnerInCombat(OwnerPawn), false))
	{
		return false;
	}
	const double* Last = BranchLastTime.Find(Branch);
	if (!bIgnoreCooldown && !GrimCompanionMath::IsBranchReady(Last ? *Last : -1.0, First->CooldownSeconds, Now))
	{
		return false;
	}
	const int32* LastVariant = BranchLastVariant.Find(Branch);
	const FName RowName = GrimCompanionMath::PickLine(Rows, Branch, Mood, LastVariant ? *LastVariant : INDEX_NONE, FMath::FRand());
	const FGrimGemewLineRow* Row = Table->FindRow<FGrimGemewLineRow>(RowName, TEXT("젬냥 대사"), false);
	if (!Row)
	{
		return false;
	}
	BranchLastTime.Add(Branch, Now);
	BranchLastVariant.Add(Branch, Row->Variant);
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	SpeakStart = static_cast<float>(GetServerNow());
	SpeakSeconds = FMath::Min(3.5f, 0.6f + Row->Text.Len() * Settings->SubtitleSecondsPerChar);
	OwnerComp->SendLine(RowName);
	if (GetNetMode() != NM_DedicatedServer)
	{
		OnRep_Speak();
	}
	UE_LOG(LogGrimCompanion, Display, TEXT("[Server] 젬냥(%s) 말 %s/%s 「%s」"), *GetNameSafe(OwnerPlayerState), *Branch.ToString(), *RowName.ToString(), *Row->Text);
	return true;
}

// ───────────────────────── 서버: 상태 · 태그 ─────────────────────────

void AGrimGemew::SetState(EGrimGemewState NewState, float Seconds)
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (State != NewState)
	{
		UE_LOG(LogGrimCompanion, Log, TEXT("[Server] 젬냥(%s) 상태 %s → %s"), *GetNameSafe(OwnerPlayerState), GrimCompanionMath::StateName(State), GrimCompanionMath::StateName(NewState));
		State = NewState;
		StateSince = Now;
		SetAbilityTag(NewState);
	}
	StateUntil = Seconds > 0.f ? Now + Seconds : 0.0;
}

void AGrimGemew::SetFly(EGrimGemewFly NewFly)
{
	if (Fly == NewFly)
	{
		return;
	}
	UE_LOG(LogGrimCompanion, Verbose, TEXT("[Server] 젬냥(%s) 날기 %s → %s"), *GetNameSafe(OwnerPlayerState), GrimCompanionMath::FlyName(Fly), GrimCompanionMath::FlyName(NewFly));
	Fly = NewFly;
	AbilitySystem->SetLooseGameplayTagCount(GrimCompanionTags::Companion_Ability_Fly, Fly != EGrimGemewFly::None ? 1 : 0, EGameplayTagReplicationState::TagOnly);
}

void AGrimGemew::SetAbilityTag(EGrimGemewState ForState)
{
	using namespace GrimCompanionTags;
	const FGameplayTag All[] = { Companion_Ability_Follow, Companion_Ability_Wait, Companion_Ability_Gift, Companion_Ability_Pet, Companion_Ability_SleepTogether, Companion_Ability_Campfire };
	FGameplayTag Want;
	FGameplayTag Second;
	switch (ForState)
	{
	case EGrimGemewState::Follow: Want = Companion_Ability_Follow; break;
	case EGrimGemewState::Wait: Want = Companion_Ability_Wait; break;
	case EGrimGemewState::GiftGo:
	case EGrimGemewState::GiftPick:
	case EGrimGemewState::GiftReturn:
	case EGrimGemewState::GiftDrop: Want = Companion_Ability_Gift; Second = Companion_Ability_Follow; break;
	case EGrimGemewState::SleepBelly:
	case EGrimGemewState::WakeUp: Want = Companion_Ability_SleepTogether; break;
	case EGrimGemewState::Campfire:
	case EGrimGemewState::FirstNight: Want = Companion_Ability_Campfire; break;
	case EGrimGemewState::Dodge: Want = Companion_Ability_Pet; break;
	default: break;
	}
	for (const FGameplayTag& Tag : All)
	{
		AbilitySystem->SetLooseGameplayTagCount(Tag, (Tag == Want || Tag == Second) ? 1 : 0, EGameplayTagReplicationState::TagOnly);
	}
}

void AGrimGemew::ServerForceMood(EGrimGemewMood InMood, float Seconds)
{
	if (!HasAuthority())
	{
		return;
	}
	ForcedMood = InMood;
	ForcedMoodUntil = GetWorld()->GetTimeSeconds() + FMath::Max(0.f, Seconds);
	SetMoodTag(InMood);
	UE_LOG(LogGrimCompanion, Display, TEXT("[Server] 젬냥(%s) 기분 붙잡음 %s %.0f 초 — 결정 빛 %s"), *GetNameSafe(OwnerPlayerState), *GrimCompanionMath::MoodName(InMood).ToString(), Seconds,
		*UGrimCompanionSettings::Get()->GetCrystalGlow(InMood).ToString());
}

void AGrimGemew::SetMoodTag(EGrimGemewMood NewMood)
{
	for (EGrimGemewMood Each : TEnumRange<EGrimGemewMood>())
	{
		AbilitySystem->SetLooseGameplayTagCount(GrimCompanionMath::MoodTag(Each), Each == NewMood ? 1 : 0, EGameplayTagReplicationState::TagOnly);
	}
	if (Mood != NewMood)
	{
		Mood = NewMood;
		RefreshCrystal();
	}
}

void AGrimGemew::SetLook(const FVector& Target, float Seconds)
{
	LookTarget = Target;
	LookUntil = static_cast<float>(GetServerNow() + Seconds);
}
