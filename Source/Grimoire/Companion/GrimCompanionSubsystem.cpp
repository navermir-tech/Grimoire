#include "Companion/GrimCompanionSubsystem.h"
#include "Companion/GrimCompanionComponent.h"
#include "Companion/GrimCompanionSettings.h"
#include "Companion/GrimGemewAnimInstance.h"
#include "Engine/AssetManager.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerState.h"
#include "Misc/App.h"

bool UGrimCompanionSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UGrimCompanionSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	// 그리는 기기: 메시 · 동작을 미리 싣는다
	if (FApp::CanEverRender() && InWorld.GetNetMode() != NM_DedicatedServer)
	{
		TArray<FSoftObjectPath> Paths = UGrimGemewAnimInstance::GetClipPaths();
		Paths.Add(UGrimCompanionSettings::Get()->Mesh.ToSoftObjectPath());
		PreloadHandle = UAssetManager::GetStreamableManager().RequestAsyncLoad(Paths, FStreamableDelegate());
	}
	if (InWorld.GetNetMode() == NM_Client)
	{
		return;
	}
	for (const FString& Problem : UGrimCompanionSettings::ValidateTables())
	{
		UE_LOG(LogGrimCompanion, Warning, TEXT("젬냥 표: %s"), *Problem);
	}
	ActorSpawnedHandle = InWorld.AddOnActorSpawnedHandler(FOnActorSpawned::FDelegate::CreateWeakLambda(this, [this](AActor* Actor)
	{
		if (APlayerState* PlayerState = Cast<APlayerState>(Actor))
		{
			EnsureComponent(PlayerState);
		}
	}));
	for (TActorIterator<APlayerState> It(&InWorld); It; ++It)
	{
		EnsureComponent(*It);
	}
}

void UGrimCompanionSubsystem::Deinitialize()
{
	if (UWorld* World = GetWorld(); World && ActorSpawnedHandle.IsValid())
	{
		World->RemoveOnActorSpawnedHandler(ActorSpawnedHandle);
	}
	PreloadHandle.Reset();
	Super::Deinitialize();
}

UGrimCompanionComponent* UGrimCompanionSubsystem::EnsureComponent(APlayerState* PlayerState)
{
	if (!PlayerState || PlayerState->IsABot() || !PlayerState->HasAuthority())
	{
		return nullptr;
	}
	if (UGrimCompanionComponent* Existing = PlayerState->FindComponentByClass<UGrimCompanionComponent>())
	{
		return Existing;
	}
	UGrimCompanionComponent* Companion = NewObject<UGrimCompanionComponent>(PlayerState, UGrimCompanionComponent::StaticClass(), UGrimCompanionComponent::ComponentName);
	PlayerState->AddInstanceComponent(Companion);
	Companion->RegisterComponent();
	return Companion;
}
