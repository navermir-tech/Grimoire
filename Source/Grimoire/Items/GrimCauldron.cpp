#include "Items/GrimCauldron.h"
#include "Items/GrimItemSettings.h"
#include "Core/GrimGameplayTags.h"
#include "Interaction/GrimElementalStateComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"

#define LOCTEXT_NAMESPACE "GrimCauldron"

AGrimCauldron::AGrimCauldron()
{
	StationId = TEXT("Cauldron");
	OutputOffset = FVector(90.f, 0.f, 0.f);
	PotColor = FLinearColor(0.22f, 0.15f, 0.09f);
	BrothColor = FLinearColor(0.35f, 0.55f, 0.3f);
	BoilingColor = FLinearColor(0.5f, 0.25f, 0.6f);

	// 원점 = 솥 바닥. 지름 70cm · 높이 45cm(냄비보다 크다).
	PotMesh->SetRelativeLocation(FVector(0.f, 0.f, 22.5f));
	PotMesh->SetRelativeScale3D(FVector(0.7f, 0.7f, 0.45f));
	BrothMesh->SetRelativeLocation(FVector(0.f, 0.f, 45.5f));
	BrothMesh->SetRelativeScale3D(FVector(0.62f, 0.62f, 0.02f));

	// 냄비와 달리 몸통이 막는다 — 물 마법(투사체 · 물줄기)이 솥에 닿아 젖게. 카메라는 지나간다.
	PotMesh->SetCollisionProfileName(UCollisionProfile::BlockAllDynamic_ProfileName);
	PotMesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);

	ElementalState = CreateDefaultSubobject<UGrimElementalStateComponent>(TEXT("ElementalState"));
}

void AGrimCauldron::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AGrimCauldron, WaterCharges);
}

void AGrimCauldron::BeginPlay()
{
	Super::BeginPlay();
	ElementalState->OnStateChangedNative.AddUObject(this, &ThisClass::HandleElementalChanged);
}

// ───── 세이브 ─────

FName AGrimCauldron::GetSaveId() const
{
	return FName(*FString::Printf(TEXT("Cauldron.%s"), *GetName()));
}

void AGrimCauldron::WriteSaveData(FArchive& Ar)
{
	Super::WriteSaveData(Ar);
	int32 SavedWater = WaterCharges;
	Ar << SavedWater;
}

void AGrimCauldron::ReadSaveData(FArchive& Ar, int32 Version)
{
	Super::ReadSaveData(Ar, Version);
	int32 LoadedWater = 0;
	Ar << LoadedWater;
	if (Ar.IsError() || !HasAuthority())
	{
		return;
	}
	WaterCharges = FMath::Clamp(LoadedWater, 0, UGrimItemSettings::Get()->CauldronBrewsPerFill);
	RefreshVisuals();
}

// ───── 이름 · 이벤트 · 안내 ─────

FText AGrimCauldron::GetStationName() const
{
	return LOCTEXT("CauldronName", "연금 솥");
}

FString AGrimCauldron::GetBrewBlocker() const
{
	return HasWater() ? FString() : LOCTEXT("NeedWater", "물이 없다 — 아쿠엘(물 마법)로 솥을 채우자").ToString();
}

FName AGrimCauldron::GetIngredientsAddedEvent() const
{
	return GrimItemEvents::AlchemyIngredientsAdded;
}

FName AGrimCauldron::GetCompletedEvent() const
{
	return GrimItemEvents::AlchemyCompleted;
}

// ───── 물 ─────

void AGrimCauldron::FillWater()
{
	if (!HasAuthority())
	{
		return;
	}
	const int32 Full = UGrimItemSettings::Get()->CauldronBrewsPerFill;
	if (WaterCharges >= Full)
	{
		return;
	}
	WaterCharges = Full;
	UE_LOG(LogGrimItems, Display, TEXT("[Server] 연금 솥 %s 에 물이 찼다(달이기 %d번)"), *GetName(), WaterCharges);
	RefreshVisuals();
	UpdateTimer();
	ForceNetUpdate();
}

void AGrimCauldron::HandleElementalChanged(UGrimElementalStateComponent* Component, FGameplayTag StateTag, float OldIntensity, float NewIntensity)
{
	if (HasAuthority() && StateTag == GrimTags::State_Wet && NewIntensity >= UGrimItemSettings::Get()->CauldronFillMinWet)
	{
		FillWater();
	}
}

void AGrimCauldron::OnBrewCompleted()
{
	WaterCharges = FMath::Max(0, WaterCharges - 1);
	if (WaterCharges == 0)
	{
		// 물을 다 썼다 — 젖음도 지워 다음 물 마법이 다시 「채움」으로 잡히게(젖음 최대 세기에서 멈춰 있지 않게).
		ElementalState->ResetStates(TMap<FGameplayTag, float>());
	}
	UE_LOG(LogGrimItems, Display, TEXT("[Server] 연금 솥 %s: 물 %d번 남음"), *GetName(), WaterCharges);
}

// ───── 연출 ─────

void AGrimCauldron::RefreshVisuals()
{
	const bool bHasContents = Contents.Num() > 0;
	BrothMesh->SetVisibility(bHasContents || HasWater());
	if (BrothMaterial)
	{
		const FLinearColor Color = !bHasContents ? WaterColor : (bHeated && HasWater() ? BoilingColor : BrothColor);
		BrothMaterial->SetVectorParameterValue(TEXT("Color"), Color);
	}
}

#undef LOCTEXT_NAMESPACE
