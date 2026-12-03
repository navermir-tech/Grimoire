#include "Companion/GrimCompanionComponent.h"
#include "Companion/GrimGemew.h"
#include "Companion/GrimCompanionControls.h"
#include "Companion/GrimCompanionMath.h"
#include "Companion/GrimCompanionSettings.h"
#include "Companion/GrimGemewBody.h"
#include "AbilitySystemComponent.h"
#include "AbilitySystemGlobals.h"
#include "Engine/DataTable.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Factions/GrimTowerNPC.h"
#include "GameFramework/Controller.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Net/UnrealNetwork.h"
#include "Quest/GrimQuestComponent.h"
#include "Sound/SoundBase.h"
#include "Styling/CoreStyle.h"
#include "Survival/GrimSurvivalTags.h"
#include "TimerManager.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Text/STextBlock.h"

const FName UGrimCompanionComponent::ComponentName(TEXT("GrimCompanion"));

namespace GrimCompanionComponentLocal
{
	const TCHAR* RoleName(const UActorComponent* Component)
	{
		const AActor* Owner = Component ? Component->GetOwner() : nullptr;
		return Owner && Owner->HasAuthority() ? TEXT("Server") : TEXT("Client");
	}
}

UGrimCompanionComponent::UGrimCompanionComponent()
{
	// 주인 기기에서만 F 길게 · 이름 창을 본다(Q356) — 데디케이티드 서버는 BeginPlay 에서 끈다
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = true;
	SetIsReplicatedByDefault(true);
}

UGrimCompanionComponent* UGrimCompanionComponent::FindForActor(const AActor* Actor)
{
	const APlayerState* PlayerState = Cast<APlayerState>(Actor);
	if (!PlayerState)
	{
		if (const APawn* Pawn = Cast<APawn>(Actor))
		{
			PlayerState = Pawn->GetPlayerState();
		}
		else if (const AController* Controller = Cast<AController>(Actor))
		{
			PlayerState = Controller->PlayerState;
		}
	}
	return PlayerState ? PlayerState->FindComponentByClass<UGrimCompanionComponent>() : nullptr;
}

APlayerState* UGrimCompanionComponent::GetPlayerState() const
{
	return Cast<APlayerState>(GetOwner());
}

APawn* UGrimCompanionComponent::GetPawn() const
{
	const APlayerState* PlayerState = GetPlayerState();
	return PlayerState ? PlayerState->GetPawn() : nullptr;
}

void UGrimCompanionComponent::BeginPlay()
{
	Super::BeginPlay();
	if (GetOwner()->HasAuthority())
	{
		GetWorld()->GetTimerManager().SetTimer(PollTimer, this, &UGrimCompanionComponent::ServerPoll, 1.f, true, 0.5f);
	}
	if (GetNetMode() == NM_DedicatedServer)
	{
		SetComponentTickEnabled(false);
	}
}

APlayerController* UGrimCompanionComponent::GetLocalController() const
{
	const APlayerState* PlayerState = GetPlayerState();
	APlayerController* Controller = PlayerState ? PlayerState->GetPlayerController() : nullptr;
	return Controller && Controller->IsLocalController() ? Controller : nullptr;
}

void UGrimCompanionComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	APlayerController* Controller = GetLocalController();
	if (!Controller)
	{
		return;
	}
	if (!Controls.IsValid())
	{
		Controls = MakeShared<FGrimCompanionControls>(this);
	}
	Controls->Tick(Controller, DeltaTime);
}

void UGrimCompanionComponent::ShowHint(const FString& Text)
{
	UE_LOG(LogGrimCompanion, Display, TEXT("[%s] 젬냥 안내 「%s」"), GrimCompanionComponentLocal::RoleName(this), *Text);
	ShowSubtitle(TEXT("안내"), Text, 4.f);
}

void UGrimCompanionComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearAllTimersForObject(this);
	}
	// 주인이 나가면 같이 사라진다(캐릭터에 묶임 — 다음 접속에 세이브에서 다시)
	if (GetOwner() && GetOwner()->HasAuthority() && Gemew)
	{
		Gemew->Destroy();
		Gemew = nullptr;
	}
	if (Controls.IsValid())
	{
		Controls->CloseNameWindow(GetLocalController());
		Controls.Reset();
	}
	HideSubtitle();
	if (SubtitleWidget.IsValid() && GEngine && GEngine->GameViewport)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(SubtitleWidget.ToSharedRef());
	}
	SubtitleWidget.Reset();
	SubtitleText.Reset();
	Super::EndPlay(EndPlayReason);
}

void UGrimCompanionComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(UGrimCompanionComponent, Gemew, COND_OwnerOnly);
}

void UGrimCompanionComponent::OnRep_Gemew()
{
}

// ───────────────────────── 세이브 ─────────────────────────

void UGrimCompanionComponent::PullRecordFromGemew()
{
	if (Gemew)
	{
		Record.Name = Gemew->GetPetName();
		Record.Mood = Gemew->GetMoodState().Mood;
		Record.Bond = Gemew->GetMoodState().Bond;
	}
}

void UGrimCompanionComponent::WriteSaveData(FArchive& Ar)
{
	PullRecordFromGemew();
	Ar << Record.bMet << Record.bFollowing << Record.Name << Record.Mood << Record.Bond << Record.DaysTogether << Record.LastCountedDay << Record.SeenSpecies << Record.Seed;
}

void UGrimCompanionComponent::ReadSaveData(FArchive& Ar, int32 Version)
{
	Ar << Record.bMet << Record.bFollowing << Record.Name << Record.Mood << Record.Bond << Record.DaysTogether << Record.LastCountedDay << Record.SeenSpecies << Record.Seed;
	bRecordLoaded = true;
	if (Gemew)
	{
		Gemew->ServerSetName(Record.Name);
		Gemew->SetMoodStateServer(Record.Mood, Record.Bond);
	}
	UE_LOG(LogGrimCompanion, Log, TEXT("[Server] 젬냥 세이브 읽음 — %s 만남 %d · 따라옴 %d · 이름 「%s」 · 유대 %.1f · 함께 %d 일"),
		*GetNameSafe(GetOwner()), Record.bMet ? 1 : 0, Record.bFollowing ? 1 : 0, *Record.Name, Record.Bond, Record.DaysTogether);
}

// ───────────────────────── 서버 ─────────────────────────

void UGrimCompanionComponent::TryBindQuest()
{
	if (bQuestBound)
	{
		return;
	}
	if (UGrimQuestComponent* Quest = UGrimQuestComponent::FindForPlayerState(GetPlayerState()))
	{
		bQuestBound = true;
		Quest->OnNotice.AddUObject(this, &UGrimCompanionComponent::HandleQuestNotice);
	}
}

bool UGrimCompanionComponent::IsTutorialInProgress() const
{
	const UGrimQuestComponent* Quest = UGrimQuestComponent::FindForPlayerState(GetPlayerState());
	return Quest && Quest->GetLog().IsActive(UGrimCompanionSettings::Get()->MeetQuestId);
}

void UGrimCompanionComponent::HandleQuestNotice(UGrimQuestComponent* Quest, EGrimQuestNotice Notice, FName QuestId, int32 Step)
{
	if (!GetOwner()->HasAuthority() || Notice != EGrimQuestNotice::StepStarted)
	{
		return;
	}
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	switch (GrimCompanionMath::MeetStepFor(QuestId, Step, Settings->MeetQuestId, Settings->AppearStep, Settings->FollowStep))
	{
	case GrimCompanionMath::EMeetStep::Appear:
		UE_LOG(LogGrimCompanion, Display, TEXT("[Server] 젬냥 — 튜토리얼 %d 단계(첫 밤 모닥불) %s"), Step, Record.bMet ? TEXT("이미 만남") : TEXT("나타남"));
		if (!Record.bMet)
		{
			ServerMeet(false);
		}
		break;
	case GrimCompanionMath::EMeetStep::StartFollow:
		UE_LOG(LogGrimCompanion, Display, TEXT("[Server] 젬냥 — 튜토리얼 %d 단계(아침) 따라오기 시작"), Step);
		ServerMeet(true);
		break;
	default:
		break;
	}
}

void UGrimCompanionComponent::ServerPoll()
{
	TryBindQuest();
	PullRecordFromGemew();
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	if (Record.bMet)
	{
		ServerEnsureGemew();
		return;
	}
	// 튜토리얼을 이미 끝냈거나 튜토리얼이 없는 맵 — 다음 잠에서 깬 아침에 만난다(Q352 제안)
	const UAbilitySystemComponent* ASC = UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(GetPlayerState());
	const bool bSleeping = ASC && ASC->HasMatchingGameplayTag(GrimSurvivalTags::Status_Sleeping);
	if (Settings->bMeetOnWakeIfNoTutorial && bOwnerWasSleeping && !bSleeping && !IsTutorialInProgress())
	{
		UE_LOG(LogGrimCompanion, Display, TEXT("[Server] 젬냥 — 튜토리얼 밖에서 처음 깬 아침에 만남(%s)"), *GetNameSafe(GetOwner()));
		ServerMeet(true);
	}
	bOwnerWasSleeping = bSleeping;
}

FVector UGrimCompanionComponent::FindFirstNightSpot(float& OutYaw) const
{
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	const APawn* Pawn = GetPawn();
	const FVector PawnLocation = Pawn ? Pawn->GetActorLocation() : FVector::ZeroVector;
	const UGrimGemewBody* Body = UGrimCompanionSettings::LoadBody();
	const float FaceYaw = Body ? Body->SleepCurlFaceYaw : 0.f; // 웅크린 얼굴이 몸 뒤로 말리는 만큼 몸을 돌려 놓는다
	AActor* Fire = nullptr;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(Settings->CampfireTag))
		{
			Fire = *It;
			break;
		}
	}
	if (!Fire)
	{
		const FVector Forward = Pawn ? Pawn->GetActorForwardVector() : FVector::ForwardVector;
		OutYaw = FRotator::NormalizeAxis((-Forward).Rotation().Yaw + FaceYaw);
		return PawnLocation + Forward * 300.f;
	}
	// 모닥불 건너편(주인 쪽에서 비스듬히) — 불을 보고 웅크린다
	const FVector FireLocation = Fire->GetActorLocation();
	const FVector FromFire = (PawnLocation - FireLocation).GetSafeNormal2D().RotateAngleAxis(150.f, FVector::UpVector);
	const FVector Spot = FireLocation + (FromFire.IsNearlyZero() ? FVector::ForwardVector : FromFire) * Settings->Rest.CampfireDistance;
	OutYaw = FRotator::NormalizeAxis((FireLocation - Spot).Rotation().Yaw + FaceYaw);
	return Spot;
}

void UGrimCompanionComponent::ServerMeet(bool bFollowNow)
{
	if (!GetOwner()->HasAuthority())
	{
		return;
	}
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	if (!Record.bMet)
	{
		Record.bMet = true;
		Record.bFollowing = false;
		Record.Seed = FMath::Rand();
		Record.Mood = Settings->Mood.InitialMood;
		Record.Bond = 0.f;
		UE_LOG(LogGrimCompanion, Display, TEXT("[Server] 젬냥 만남 — %s(%s)"), *GetNameSafe(GetOwner()), bFollowNow ? TEXT("바로 따라옴") : TEXT("첫 밤 모닥불"));
	}
	const bool bStartFollowing = bFollowNow && !Record.bFollowing;
	if (bStartFollowing && !Gemew)
	{
		Record.bFollowing = true; // 첫 밤을 건너뛴다 — 모닥불이 아니라 주인 곁에 나타난다
	}
	ServerEnsureGemew();
	if (bStartFollowing)
	{
		Record.bFollowing = true;
		if (Gemew)
		{
			Gemew->ServerStartFollowing(true);
		}
		if (Record.Name.IsEmpty())
		{
			SendNamePrompt();
		}
	}
}

void UGrimCompanionComponent::ServerEnsureGemew()
{
	APawn* Pawn = GetPawn();
	if (!GetOwner()->HasAuthority() || Gemew || !Record.bMet || !Pawn)
	{
		return;
	}
	float Yaw = Pawn->GetActorRotation().Yaw;
	FVector Feet;
	EGrimGemewState Start = EGrimGemewState::Follow;
	if (!Record.bFollowing)
	{
		Feet = FindFirstNightSpot(Yaw);
		Start = EGrimGemewState::FirstNight;
	}
	else
	{
		const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
		const FVector PawnFeet = Pawn->GetActorLocation() - FVector(0.f, 0.f, Pawn->GetSimpleCollisionHalfHeight());
		Feet = GrimCompanionMath::CalcFollowSpot(PawnFeet, Yaw, Settings->Follow.FollowOffset, true);
	}
	Gemew = AGrimGemew::SpawnFor(this, Feet, Yaw, Start);
	if (Gemew && Start == EGrimGemewState::FirstNight)
	{
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			if (It->ActorHasTag(UGrimCompanionSettings::Get()->CampfireTag))
			{
				Gemew->CampfireActor = *It;
				break;
			}
		}
	}
}

void UGrimCompanionComponent::SendLine(FName RowName)
{
	const APlayerState* PlayerState = GetPlayerState();
	const APlayerController* Controller = PlayerState ? PlayerState->GetPlayerController() : nullptr;
	if (Controller && Controller->IsLocalController())
	{
		ShowLineLocal(RowName); // 리슨 서버 호스트 = 주인 기기
	}
	else if (Controller)
	{
		Client_Line(RowName);
	}
}

void UGrimCompanionComponent::SendNamePrompt()
{
	const APlayerState* PlayerState = GetPlayerState();
	const APlayerController* Controller = PlayerState ? PlayerState->GetPlayerController() : nullptr;
	if (Controller && Controller->IsLocalController())
	{
		Client_NamePrompt_Implementation();
	}
	else if (Controller)
	{
		Client_NamePrompt();
	}
}

void UGrimCompanionComponent::Server_Command_Implementation(FName Command)
{
	if (!Gemew)
	{
		return;
	}
	if (Command == TEXT("Wait"))
	{
		Gemew->ServerCommandWait();
	}
	else if (Command == TEXT("Follow"))
	{
		Gemew->ServerCommandFollow();
	}
	else if (Command == TEXT("Pet"))
	{
		APawn* Pawn = GetPawn();
		if (Pawn && FVector::Dist(Pawn->GetActorLocation(), Gemew->GetActorLocation()) <= UGrimCompanionSettings::Get()->PetRadius + 80.f)
		{
			Gemew->ServerPet(Pawn);
		}
	}
}

void UGrimCompanionComponent::Server_Feed_Implementation(FName ItemId)
{
	if (Gemew)
	{
		Gemew->ServerFeed(ItemId);
	}
}

void UGrimCompanionComponent::Server_SetName_Implementation(const FString& NewName)
{
	Record.Name = GrimCompanionMath::SanitizeName(NewName, UGrimCompanionSettings::Get()->MaxNameLength);
	if (Gemew)
	{
		Gemew->ServerSetName(Record.Name);
	}
}

// ───────────────────────── 주인 기기: 대사 · 자막 ─────────────────────────

void UGrimCompanionComponent::Client_Line_Implementation(FName RowName)
{
	ShowLineLocal(RowName);
}

void UGrimCompanionComponent::Client_NamePrompt_Implementation()
{
	// 첫 아침의 이름 창(Q356) — 글 입력 · 「정하기」 · 「나중에」. 정하면 Server_SetName
	APlayerController* Controller = GetLocalController();
	if (!Controller)
	{
		return;
	}
	if (!Controls.IsValid())
	{
		Controls = MakeShared<FGrimCompanionControls>(this);
	}
	Controls->OpenNameWindow(Controller);
}

bool UGrimCompanionComponent::IsSpeechBlockedLocal() const
{
	const APlayerState* PlayerState = GetPlayerState();
	const APlayerController* Controller = PlayerState ? PlayerState->GetPlayerController() : nullptr;
	if (Controller && Controller->bCinematicMode)
	{
		return true; // 컷신(시네마틱 모드)
	}
	for (TActorIterator<AGrimTowerNPC> It(GetWorld()); It; ++It)
	{
		if (It->IsConversationOpen())
		{
			return true; // NPC 대화 창
		}
	}
	return false;
}

void UGrimCompanionComponent::ShowLineLocal(FName RowName)
{
	const UDataTable* Table = UGrimCompanionSettings::GetLinesTable();
	const FGrimGemewLineRow* Row = Table ? Table->FindRow<FGrimGemewLineRow>(RowName, TEXT("젬냥 대사"), false) : nullptr;
	if (!Row)
	{
		return;
	}
	if (IsSpeechBlockedLocal())
	{
		++BlockedLineCount;
		UE_LOG(LogGrimCompanion, Display, TEXT("[%s] 젬냥 말 막힘(대화 · 컷신) %s"), GrimCompanionComponentLocal::RoleName(this), *RowName.ToString());
		return;
	}
	// 목소리(Q330 미결 — 녹음 · 합성 방식 정하지 않음): 행에 사운드가 있을 때만
	if (!Row->Voice.IsEmpty() && FApp::CanEverRender())
	{
		if (USoundBase* Voice = Cast<USoundBase>(FSoftObjectPath(Row->Voice).TryLoad()))
		{
			UGameplayStatics::PlaySound2D(this, Voice);
		}
	}
	LastSubtitle = Row->Text;
	++SubtitleCount;
	const UGrimCompanionSettings* Settings = UGrimCompanionSettings::Get();
	const float Seconds = Settings->SubtitleBaseSeconds + Row->Text.Len() * Settings->SubtitleSecondsPerChar;
	ShowSubtitle(Gemew ? Gemew->GetDisplayName() : FString(TEXT("젬냥")), Row->Text, Seconds);
	UE_LOG(LogGrimCompanion, Display, TEXT("[%s] 젬냥 자막(주인 기기) %s 「%s」"), GrimCompanionComponentLocal::RoleName(this), *RowName.ToString(), *Row->Text);
}

void UGrimCompanionComponent::ShowSubtitle(const FString& Speaker, const FString& Text, float Seconds)
{
	const APlayerState* PlayerState = GetPlayerState();
	APlayerController* Controller = PlayerState ? PlayerState->GetPlayerController() : nullptr;
	ULocalPlayer* LocalPlayer = Controller ? Controller->GetLocalPlayer() : nullptr;
	if (!LocalPlayer || !FApp::CanEverRender() || !GEngine || !GEngine->GameViewport)
	{
		return;
	}
	if (!SubtitleWidget.IsValid())
	{
		FSlateFontInfo Font = FCoreStyle::GetDefaultFontStyle(TEXT("Regular"), 17);
		Font.OutlineSettings.OutlineSize = 1;
		Font.OutlineSettings.OutlineColor = FLinearColor(0.f, 0.f, 0.f, 0.8f);
		SubtitleWidget = SNew(SBox)
			.HAlign(HAlign_Center)
			.VAlign(VAlign_Bottom)
			.Padding(FMargin(0.f, 0.f, 0.f, 190.f))
			[
				SNew(SBorder)
				.BorderImage(FCoreStyle::Get().GetBrush(TEXT("WhiteBrush")))
				.BorderBackgroundColor(FLinearColor(0.02f, 0.02f, 0.05f, 0.55f))
				.Padding(FMargin(16.f, 7.f))
				[
					SAssignNew(SubtitleText, STextBlock)
					.Font(Font)
					.ColorAndOpacity(FLinearColor(1.f, 0.94f, 0.97f))
					.Justification(ETextJustify::Center)
				]
			];
		GEngine->GameViewport->AddViewportWidgetForPlayer(LocalPlayer, SubtitleWidget.ToSharedRef(), 15);
	}
	SubtitleText->SetText(FText::FromString(FString::Printf(TEXT("%s: %s"), *Speaker, *Text)));
	SubtitleWidget->SetVisibility(EVisibility::HitTestInvisible);
	GetWorld()->GetTimerManager().SetTimer(SubtitleTimer, this, &UGrimCompanionComponent::HideSubtitle, FMath::Max(0.5f, Seconds), false);
}

void UGrimCompanionComponent::HideSubtitle()
{
	if (SubtitleWidget.IsValid())
	{
		SubtitleWidget->SetVisibility(EVisibility::Collapsed);
	}
}
