#include "World/GrimMapComponent.h"

#include "World/GrimMapSettings.h"
#include "Survival/GrimSurvivalComponent.h"
#include "Engine/World.h"
#include "GameFramework/Controller.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerState.h"
#include "Net/UnrealNetwork.h"

const FName UGrimMapComponent::ComponentName(TEXT("GrimMap"));

UGrimMapComponent::UGrimMapComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
}

void UGrimMapComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(UGrimMapComponent, Revealed, COND_OwnerOnly);
	DOREPLIFETIME(UGrimMapComponent, Pins);
	DOREPLIFETIME_CONDITION(UGrimMapComponent, PartyState, COND_SkipOwner);
}

UGrimMapComponent* UGrimMapComponent::FindForPlayerState(const APlayerState* PlayerState)
{
	return PlayerState ? PlayerState->FindComponentByClass<UGrimMapComponent>() : nullptr;
}

UGrimMapComponent* UGrimMapComponent::FindForActor(const AActor* Actor)
{
	if (const APlayerState* PlayerState = Cast<APlayerState>(Actor))
	{
		return FindForPlayerState(PlayerState);
	}
	if (const AController* Controller = Cast<AController>(Actor))
	{
		return FindForPlayerState(Controller->PlayerState);
	}
	if (const APawn* Pawn = Cast<APawn>(Actor))
	{
		return FindForPlayerState(Pawn->GetPlayerState());
	}
	return nullptr;
}

// ───────────────────────── 서버 ─────────────────────────

int32 UGrimMapComponent::ServerReveal(const FGrimMapData& Data, float Radius)
{
	const APlayerState* PlayerState = Cast<APlayerState>(GetOwner());
	const APawn* Pawn = PlayerState ? PlayerState->GetPawn() : nullptr;
	if (!Pawn || Data.Markers.Num() == 0)
	{
		return 0;
	}
	TArray<FName> New;
	FGrimMapMath::FindNewlyRevealed(Data, FGrimMapMath::WorldToMap(Data, Pawn->GetActorLocation()), Radius, Revealed, New);
	if (New.Num() > 0)
	{
		for (const FName& Id : New)
		{
			const FGrimMapMarkerDef* Marker = Data.FindMarker(Id);
			UE_LOG(LogGrimMap, Log, TEXT("[Server] %s 의 지도에 「%s」(%s)"), *GetNameSafe(PlayerState), Marker ? *Marker->Label.ToString() : TEXT("?"), *Id.ToString());
		}
		Revealed.Append(New);
		MarkChanged();
	}
	return New.Num();
}

int32 UGrimMapComponent::ServerRevealMarkers(const TArray<FName>& Markers)
{
	int32 Added = 0;
	for (const FName& Id : Markers)
	{
		if (!Id.IsNone() && !Revealed.Contains(Id))
		{
			Revealed.Add(Id);
			++Added;
		}
	}
	if (Added > 0)
	{
		MarkChanged();
	}
	return Added;
}

void UGrimMapComponent::ServerResetMap()
{
	Revealed.Reset();
	Pins.Reset();
	MarkChanged();
}

void UGrimMapComponent::ServerUpdatePartyState()
{
	const APlayerState* PlayerState = Cast<APlayerState>(GetOwner());
	const APawn* Pawn = PlayerState ? PlayerState->GetPawn() : nullptr;
	FGrimMapPartyState NewState;
	if (Pawn)
	{
		NewState.bValid = true;
		NewState.Location = Pawn->GetActorLocation();
		NewState.Yaw = FMath::RoundToFloat(Pawn->GetActorRotation().Yaw);
		const UGrimSurvivalComponent* Survival = PlayerState->FindComponentByClass<UGrimSurvivalComponent>();
		NewState.bDowned = Survival && Survival->IsDowned();
	}
	// 1 m 넘게 움직였거나 상태가 바뀔 때만 — 가만히 있으면 복제하지 않는다
	if (NewState.bValid != PartyState.bValid || NewState.bDowned != PartyState.bDowned
		|| FVector::DistSquared(NewState.Location, PartyState.Location) > 100.f * 100.f || FMath::Abs(FRotator::NormalizeAxis(NewState.Yaw - PartyState.Yaw)) > 15.f)
	{
		PartyState = NewState;
	}
}

void UGrimMapComponent::ServerTogglePin(const FVector2D& Map, float RemoveRadius)
{
	const int32 Near = FGrimMapMath::FindPinNear(Pins, Map, RemoveRadius);
	if (Near != INDEX_NONE)
	{
		Pins.RemoveAt(Near);
	}
	else
	{
		const int32 MaxPins = UGrimMapSettings::Get()->MaxPins;
		if (MaxPins <= 0)
		{
			return;
		}
		// 넘치면 가장 오래된 핀부터
		while (Pins.Num() >= MaxPins)
		{
			Pins.RemoveAt(0);
		}
		Pins.Add(Map);
	}
	MarkChanged();
}

void UGrimMapComponent::MarkChanged()
{
	// 서버(리슨 호스트 화면)는 복제 콜백이 없으니 직접 알린다
	OnMapStateChanged.Broadcast(this);
	if (AActor* Owner = GetOwner())
	{
		Owner->ForceNetUpdate();
	}
}

void UGrimMapComponent::OnRep_MapState()
{
	OnMapStateChanged.Broadcast(this);
}

// ───────────────────────── 클라이언트 ─────────────────────────

void UGrimMapComponent::RequestTogglePin(const FVector2D& Map, float RemoveRadius)
{
	if (GetOwnerRole() == ROLE_Authority)
	{
		ServerTogglePin(Map, RemoveRadius);
	}
	else
	{
		Server_TogglePin(Map, RemoveRadius);
	}
}

void UGrimMapComponent::Server_TogglePin_Implementation(FVector2D Map, float RemoveRadius)
{
	// 받은 값은 믿지 않는다 — 지우기 반경 상한, 이상한 좌표는 버림
	if (!FMath::IsFinite(Map.X) || !FMath::IsFinite(Map.Y) || FMath::Abs(Map.X) > 1.0e6 || FMath::Abs(Map.Y) > 1.0e6)
	{
		return;
	}
	ServerTogglePin(Map, FMath::Clamp(RemoveRadius, 0.f, 200.f));
}

// ───────────────────────── 세이브 ─────────────────────────

void UGrimMapComponent::WriteSaveData(FArchive& Ar)
{
	TArray<FString> Names;
	for (const FName& Name : Revealed)
	{
		Names.Add(Name.ToString());
	}
	TArray<FVector2D> SavedPins = Pins;
	Ar << Names;
	Ar << SavedPins;
}

void UGrimMapComponent::ReadSaveData(FArchive& Ar, int32 Version)
{
	TArray<FString> Names;
	TArray<FVector2D> SavedPins;
	Ar << Names;
	Ar << SavedPins;
	if (Ar.IsError())
	{
		return;
	}
	// 읽으면 합친다(지우지 않음) — 세이브를 읽기 전에 밝힌 곳도 남게
	for (const FString& Name : Names)
	{
		Revealed.AddUnique(FName(*Name));
	}
	for (const FVector2D& Pin : SavedPins)
	{
		if (FGrimMapMath::FindPinNear(Pins, Pin, 0.5f) == INDEX_NONE)
		{
			Pins.Add(Pin);
		}
	}
	MarkChanged();
}
