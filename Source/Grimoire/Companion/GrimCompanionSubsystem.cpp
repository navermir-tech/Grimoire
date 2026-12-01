#include "Companion/GrimCompanionSubsystem.h"
#include "Companion/GrimCompanionComponent.h"
#include "Companion/GrimCompanionSettings.h"
#include "Companion/GrimGemewBody.h"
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
		// 몸 DataAsset 을 실은 뒤 그것이 가리키는 메시 · 동작을
		const FSoftObjectPath BodyPath = UGrimCompanionSettings::Get()->Body.ToSoftObjectPath();
		TWeakObjectPtr<UGrimCompanionSubsystem> WeakThis(this);
		PreloadHandle = UAssetManager::GetStreamableManager().RequestAsyncLoad(BodyPath, FStreamableDelegate::CreateLambda([WeakThis, BodyPath]()
		{
			const UGrimGemewBody* BodyAsset = Cast<UGrimGemewBody>(BodyPath.ResolveObject());
			if (WeakThis.IsValid() && BodyAsset)
			{
				WeakThis->BodyPreloadHandle = UAssetManager::GetStreamableManager().RequestAsyncLoad(BodyAsset->GetAssetPaths(), FStreamableDelegate());
			}
		}));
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
