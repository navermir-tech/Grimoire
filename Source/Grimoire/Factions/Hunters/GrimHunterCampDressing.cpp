#include "Factions/Hunters/GrimHunterCampDressing.h"
#include "Factions/Hunters/GrimHunterTypes.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"

// ───────────────────────── 표 ─────────────────────────

namespace GrimHunterCampDressingMath
{
	bool LoadFromCSV(const FString& CSV, TArray<FGrimHunterCampDressingRow>& Out, TArray<FString>& OutProblems)
	{
		UDataTable* Table = NewObject<UDataTable>(GetTransientPackage(), MakeUniqueObjectName(GetTransientPackage(), UDataTable::StaticClass(), TEXT("DT_HunterCampDressing")));
		Table->RowStruct = FGrimHunterCampDressingRow::StaticStruct();
		OutProblems.Append(Table->CreateTableFromCSVString(CSV));
		const int32 Before = Out.Num();
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			if (const FGrimHunterCampDressingRow* Row = reinterpret_cast<const FGrimHunterCampDressingRow*>(Pair.Value))
			{
				Out.Add(*Row);
				if (Row->Kind != EGrimHunterCampDressingKind::Light && Row->Asset.IsNull())
				{
					OutProblems.Add(FString::Printf(TEXT("%s: 에셋 경로가 비었다"), *Pair.Key.ToString()));
				}
			}
		}
		Table->MarkAsGarbage();
		return Out.Num() > Before;
	}

	bool Applies(const FGrimHunterCampDressingRow& Row, FName CampSize, FName CampId)
	{
		static const FName Any(TEXT("Any"));
		return Row.Size.IsNone() || Row.Size == Any || Row.Size == CampSize || (!CampId.IsNone() && Row.Size == CampId);
	}
}

// ───────────────────────── 꾸밈 액터 ─────────────────────────

AGrimHunterCampDressing::AGrimHunterCampDressing()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = false;
	SetCanBeDamaged(false);
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
}

AGrimHunterCampDressing* AGrimHunterCampDressing::SpawnLocal(UWorld* World, FName CampId, FName CampSize, const FVector& Ground, float CampYaw,
	const TArray<FGrimHunterCampDressingRow>& Rows, TFunctionRef<bool(const FVector&, FVector&)> FindGround)
{
	if (!World)
	{
		return nullptr;
	}
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;
	AGrimHunterCampDressing* Dressing = World->SpawnActor<AGrimHunterCampDressing>(AGrimHunterCampDressing::StaticClass(), FTransform(FRotator(0.f, CampYaw, 0.f), Ground), Params);
	if (!Dressing)
	{
		return nullptr;
	}
	Dressing->Tags.Add(TEXT("HunterCampDressing"));
	Dressing->Tags.Add(FName(*(TEXT("HunterCampDressing_") + CampId.ToString())));
	const FRotator CampRotation(0.f, CampYaw, 0.f);
	int32 Index = 0;
	for (const FGrimHunterCampDressingRow& Row : Rows)
	{
		if (!GrimHunterCampDressingMath::Applies(Row, CampSize, CampId))
		{
			continue;
		}
		++Index;
		const FVector Flat = Ground + CampRotation.RotateVector(FVector(Row.Offset.X, Row.Offset.Y, 0.f));
		FVector Floor = Flat;
		if (!FindGround(Flat, Floor))
		{
			Floor = Flat;
		}
		const FRotator Rotation(0.f, CampYaw + Row.Yaw, 0.f);
		const FName Name = MakeUniqueObjectName(Dressing, UActorComponent::StaticClass(), FName(*FString::Printf(TEXT("Piece_%02d"), Index)));
		switch (Row.Kind)
		{
		case EGrimHunterCampDressingKind::Mesh:
		{
			UStaticMesh* Mesh = Cast<UStaticMesh>(Row.Asset.TryLoad());
			if (!Mesh)
			{
				UE_LOG(LogGrimHunters, Warning, TEXT("야영지 꾸밈 %s: 메시 %s 를 못 읽음"), *CampId.ToString(), *Row.Asset.ToString());
				continue;
			}
			const FBoxSphereBounds Bounds = Mesh->GetBounds();
			const float MeshHeight = Bounds.BoxExtent.Z * 2.f;
			const float Scale = (Row.Height > 0.f && MeshHeight > KINDA_SMALL_NUMBER) ? Row.Height / MeshHeight : 1.f;
			UStaticMeshComponent* Component = NewObject<UStaticMeshComponent>(Dressing, Name);
			Component->SetMobility(EComponentMobility::Movable);
			Component->SetStaticMesh(Mesh);
			Component->SetupAttachment(Dressing->GetRootComponent());
			if (Row.bBlock)
			{
				Component->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
				Component->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore); // 카메라가 천막에 부딪혀 당겨지지 않게
			}
			else
			{
				Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			}
			Component->RegisterComponent();
			// 바운드 밑면이 땅에(5 cm 묻어 들뜸을 가린다). 피벗이 어디든 회전 · 크기 뒤의 밑면을 맞춘다
			const FVector Pivot = Floor + FVector(0.f, 0.f, Row.Offset.Z);
			Component->SetWorldTransform(FTransform(Rotation, Pivot, FVector(Scale)));
			const float Bottom = Component->Bounds.Origin.Z - Component->Bounds.BoxExtent.Z;
			Component->AddWorldOffset(FVector(0.f, 0.f, Pivot.Z - Bottom - 5.f));
			++Dressing->Pieces;
			break;
		}
		case EGrimHunterCampDressingKind::Fx:
		{
			UNiagaraSystem* System = Cast<UNiagaraSystem>(Row.Asset.TryLoad());
			if (!System)
			{
				UE_LOG(LogGrimHunters, Warning, TEXT("야영지 꾸밈 %s: 나이아가라 %s 를 못 읽음"), *CampId.ToString(), *Row.Asset.ToString());
				continue;
			}
			UNiagaraComponent* Component = NewObject<UNiagaraComponent>(Dressing, Name);
			Component->SetAsset(System);
			Component->SetupAttachment(Dressing->GetRootComponent());
			Component->SetAutoActivate(true);
			Component->RegisterComponent();
			Component->SetWorldLocationAndRotation(Floor + FVector(0.f, 0.f, Row.Offset.Z), Rotation);
			Component->SetWorldScale3D(FVector(Row.Value > 0.f ? Row.Value : 1.f));
			Component->Activate(true);
			++Dressing->Pieces;
			break;
		}
		case EGrimHunterCampDressingKind::Light:
		{
			UPointLightComponent* Component = NewObject<UPointLightComponent>(Dressing, Name);
			Component->SetupAttachment(Dressing->GetRootComponent());
			Component->SetMobility(EComponentMobility::Movable);
			Component->SetIntensityUnits(ELightUnits::Candelas);
			Component->SetIntensity(Row.Value > 0.f ? Row.Value : 40.f);
			Component->SetAttenuationRadius(Row.Height > 0.f ? Row.Height : 800.f);
			Component->SetLightColor(FLinearColor(1.f, 0.55f, 0.22f));
			Component->SetCastShadows(false); // 그림자 없는 작은 불빛 — 무게를 늘리지 않게
			if (Row.Far > 0.f)
			{
				Component->MaxDrawDistance = Row.Far;
			}
			Component->RegisterComponent();
			Component->SetWorldLocation(Floor + FVector(0.f, 0.f, Row.Offset.Z));
			++Dressing->Pieces;
			break;
		}
		case EGrimHunterCampDressingKind::Flame:
		{
			// 양초 · 모닥불과 같은 불꽃(GrimElementalObject): 엔진 판 한 장에 M_Grim_Flame — 재질이 판을 카메라 쪽으로 세우고 크기만큼 펼친다
			static UStaticMesh* const Plane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
			UMaterialInterface* Material = Cast<UMaterialInterface>(Row.Asset.TryLoad());
			if (!Plane || !Material)
			{
				UE_LOG(LogGrimHunters, Warning, TEXT("야영지 꾸밈 %s: 불꽃 재질 %s 를 못 읽음"), *CampId.ToString(), *Row.Asset.ToString());
				continue;
			}
			UStaticMeshComponent* Component = NewObject<UStaticMeshComponent>(Dressing, Name);
			Component->SetMobility(EComponentMobility::Movable);
			Component->SetStaticMesh(Plane);
			Component->SetMaterial(0, Material);
			Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Component->SetCastShadow(false);
			Component->SetBoundsScale(4.f); // 눕힌 판의 경계로는 세운 불꽃이 화면 끝에서 사라진다(GrimElementalObject 와 같음)
			Component->SetupAttachment(Dressing->GetRootComponent());
			Component->RegisterComponent();
			const float Width = Row.Value > 0.f ? Row.Value : 30.f;
			const float Tall = Row.Height > 0.f ? Row.Height : 50.f;
			if (UMaterialInstanceDynamic* Dynamic = Component->CreateDynamicMaterialInstance(0))
			{
				// 넓은 불(폭 20 cm 이상)은 모닥불 꼴 — GrimElementalObject 의 WideFlameWidth 와 같은 기준
				Dynamic->SetScalarParameterValue(TEXT("Wide"), Width >= 20.f ? 1.f : 0.f);
			}
			Component->SetWorldLocationAndRotation(Floor + FVector(0.f, 0.f, Row.Offset.Z), Rotation);
			Component->SetWorldScale3D(FVector(Width / 100.f, Width / 100.f, Tall / 100.f));
			++Dressing->Pieces;
			break;
		}
		}
	}
	return Dressing;
}
