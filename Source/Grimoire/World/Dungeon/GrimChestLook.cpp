#include "World/Dungeon/GrimChestLook.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

void FGrimChestLook::FitMesh(UStaticMeshComponent* Component, const FVector& Center, const FVector& Size)
{
	const UStaticMesh* Mesh = Component ? Component->GetStaticMesh() : nullptr;
	if (!Mesh)
	{
		return;
	}
	const FBoxSphereBounds Bounds = Mesh->GetBounds();
	const FVector Full = Bounds.BoxExtent * 2.0;
	const FVector Scale(Size.X / FMath::Max(Full.X, 1.0), Size.Y / FMath::Max(Full.Y, 1.0), Size.Z / FMath::Max(Full.Z, 1.0));
	Component->SetRelativeScale3D(Scale);
	Component->SetRelativeLocation(Center - Bounds.Origin * Scale);
}

void FGrimChestLook::RepairLid(UStaticMeshComponent* Lid, USceneComponent* LidHinge)
{
	if (!Lid || !LidHinge || Lid->GetAttachParent() == LidHinge)
	{
		return;
	}
	const USceneComponent* Archetype = Cast<USceneComponent>(Lid->GetArchetype());
	Lid->AttachToComponent(LidHinge, FAttachmentTransformRules::KeepRelativeTransform);
	if (Archetype)
	{
		Lid->SetRelativeTransform(Archetype->GetRelativeTransform());
	}
}

FGrimChestLook::FParts FGrimChestLook::Build(AActor* Owner, USceneComponent* Root) const
{
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Crate(TEXT("/Game/Grimoire/Environment/Tower2/PackNanite/SM_WoodenCrate.SM_WoodenCrate"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Iron(TEXT("/Game/Grimoire/Environment/Materials/MI_GrimEnv_Iron.MI_GrimEnv_Iron"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Brass(TEXT("/Game/Grimoire/Environment/Materials/MI_GrimEnv_Brass.MI_GrimEnv_Brass"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Gilt(TEXT("/Game/Grimoire/Environment/Materials/MI_GrimEnv_Gilt.MI_GrimEnv_Gilt"));

	const double D = BodySize.X;
	const double W = BodySize.Y;
	const double H = BodySize.Z;
	const double L = LidHeight;
	UMaterialInterface* Lock = bGuardian ? Gilt.Object : Brass.Object;

	FParts Parts;
	Parts.Box = Owner->CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Box"));
	Parts.Box->SetupAttachment(Root);
	Parts.Box->SetStaticMesh(Crate.Object);
	FitMesh(Parts.Box, FVector(0.0, 0.0, H / 2), FVector(D, W, H));

	// 경첩 = 몸통 윗면 뒤 모서리. 뚜껑과 그 위 띠 · 자물쇠는 경첩에 달려 같이 젖혀진다
	Parts.LidHinge = Owner->CreateDefaultSubobject<USceneComponent>(TEXT("LidHinge"));
	Parts.LidHinge->SetupAttachment(Root);
	Parts.LidHinge->SetRelativeLocation(FVector(-D / 2, 0.0, H));

	Parts.Lid = Owner->CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Lid"));
	Parts.Lid->SetupAttachment(Parts.LidHinge);
	Parts.Lid->SetStaticMesh(Crate.Object);
	Parts.Lid->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	// 뚜껑은 몸통보다 사방 1.5 cm 크다(덮개처럼)
	FitMesh(Parts.Lid, FVector(D / 2, 0.0, L / 2), FVector(D + 3.0, W + 3.0, L));

	struct FTrim { const TCHAR* Name; bool bOnLid; FVector At; FVector Size; UMaterialInterface* Material; };
	TArray<FTrim> Trims;
	// 쇠 띠 둘: 몸통을 앞 · 뒤로 두르고, 뚜껑에서 이어진다
	for (int32 Side = -1; Side <= 1; Side += 2)
	{
		const double Y = Side * W * 0.3;
		Trims.Add({ Side < 0 ? TEXT("BandBoxL") : TEXT("BandBoxR"), false, FVector(0.0, Y, H / 2), FVector(D + 1.6, 7.0, H + 0.4), Iron.Object });
		Trims.Add({ Side < 0 ? TEXT("BandLidL") : TEXT("BandLidR"), true, FVector(D / 2, Y, L / 2), FVector(D + 4.6, 7.0, L + 1.4), Iron.Object });
	}
	// 몸통 위 테(뚜껑과 만나는 금)와 밑 테
	Trims.Add({ TEXT("RimTop"), false, FVector(0.0, 0.0, H - 2.5), FVector(D + 1.2, W + 1.2, 5.0), Iron.Object });
	Trims.Add({ TEXT("RimBottom"), false, FVector(0.0, 0.0, 2.5), FVector(D + 1.2, W + 1.2, 5.0), Iron.Object });
	// 자물쇠: 뚜껑 앞 끝의 판 + 몸통에 걸리는 고리판
	Trims.Add({ TEXT("LockPlate"), true, FVector(D + 2.2, 0.0, -1.0), FVector(2.0, W * 0.16, L + 6.0), Lock });
	Trims.Add({ TEXT("LockHasp"), false, FVector(D / 2 + 1.4, 0.0, H - 10.0), FVector(2.0, W * 0.08, 12.0), Lock });
	if (bGuardian)
	{
		// 수호자의 상자: 금빛 모서리 넷
		for (int32 Corner = 0; Corner < 4; ++Corner)
		{
			static const TCHAR* Names[] = { TEXT("CornerFL"), TEXT("CornerFR"), TEXT("CornerBL"), TEXT("CornerBR") };
			const double X = (Corner < 2 ? 1 : -1) * (D / 2 - 2.0);
			const double Y = (Corner % 2 == 0 ? -1 : 1) * (W / 2 - 2.0);
			Trims.Add({ Names[Corner], false, FVector(X, Y, H / 2), FVector(6.0, 6.0, H + 0.6), Gilt.Object });
		}
	}

	for (const FTrim& Trim : Trims)
	{
		UStaticMeshComponent* Mesh = Owner->CreateDefaultSubobject<UStaticMeshComponent>(Trim.Name);
		Mesh->SetupAttachment(Trim.bOnLid ? Parts.LidHinge : Root);
		Mesh->SetStaticMesh(Cube.Object);
		Mesh->SetMaterial(0, Trim.Material);
		Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Mesh->SetRelativeLocation(Trim.At);
		Mesh->SetRelativeScale3D(Trim.Size / 100.0);
	}
	return Parts;
}
