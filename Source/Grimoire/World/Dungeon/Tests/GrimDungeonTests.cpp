#include "Misc/AutomationTest.h"
#include "World/Dungeon/GrimChest.h"
#include "World/Dungeon/GrimChestLook.h"
#include "World/Dungeon/GrimDungeonGate.h"
#include "World/Dungeon/GrimDungeonMath.h"
#include "Creatures/Boss/GrimBossChest.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"
#include "World/Dungeon/GrimDungeonRewardComponent.h"
#include "World/Dungeon/GrimDungeonSettings.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "Items/GrimItemStatics.h"
#include "Misc/PackageName.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDungeonPlaceTest, "Grimoire.Dungeon.Place",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FGrimDungeonPlaceTest::RunTest(const FString& Parameters)
{
	// 던전 안의 것만 세이브에서 빠진다 — 바깥 땅(바다 밑 · 하늘)은 절대 던전이 아니다
	const double Below = GetDefault<UGrimDungeonSettings>()->BelowDistance;
	const FVector Entrance(-50000.0, 30000.0, 8000.0);
	TestTrue(TEXT("던전 안"), FGrimDungeonMath::IsInDungeonDepth(FGrimDungeonMath::GetOrigin(Entrance, Below), Entrance, Below));
	for (const double Z : { -30000.0, 0.0, 100000.0 })
	{
		TestFalse(TEXT("바깥 땅"), FGrimDungeonMath::IsInDungeonDepth(FVector(400000.0, -400000.0, Z), Entrance, Below));
	}
	TestFalse(TEXT("비자마자 내리지 않는다"), FGrimDungeonMath::ShouldClose(0, 29.f, 30.f));
	TestTrue(TEXT("30 초 비면 내린다"), FGrimDungeonMath::ShouldClose(0, 30.f, 30.f));
	TestFalse(TEXT("그 사이 들어오면 안 내린다"), FGrimDungeonMath::ShouldClose(1, 40.f, 30.f));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDungeonRewardTest, "Grimoire.Dungeon.Rewards",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FGrimDungeonRewardTest::RunTest(const FString& Parameters)
{
	UGrimDungeonRewardComponent* Rewards = NewObject<UGrimDungeonRewardComponent>();
	TestTrue(TEXT("처음은 열린다"), FGrimDungeonMath::CanOpenChest(Rewards->OpenedDays.Find(TEXT("Ruin")), 5, 1));
	Rewards->OpenedDays.Add(TEXT("Ruin"), 5);

	TArray<uint8> Bytes;
	FMemoryWriter Writer(Bytes);
	Rewards->WriteSaveData(Writer);
	UGrimDungeonRewardComponent* Loaded = NewObject<UGrimDungeonRewardComponent>();
	FMemoryReader Reader(Bytes);
	Loaded->ReadSaveData(Reader, 1);

	// 줄이 남아 있으면 첫 승리의 책은 다시 안 나온다(AGrimChest::Interact)
	const int32* LastDay = Loaded->OpenedDays.Find(TEXT("Ruin"));
	TestTrue(TEXT("연 날이 저장된다"), LastDay && *LastDay == 5);
	TestFalse(TEXT("같은 날은 안 열린다"), FGrimDungeonMath::CanOpenChest(LastDay, 5, 1));
	TestTrue(TEXT("하루 뒤 열린다"), FGrimDungeonMath::CanOpenChest(LastDay, 6, 1));
	TestFalse(TEXT("0 일 = 한 번뿐"), FGrimDungeonMath::CanOpenChest(LastDay, 100, 0));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDungeonTablesTest, "Grimoire.Dungeon.Tables",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FGrimDungeonTablesTest::RunTest(const FString& Parameters)
{
	for (const TPair<FName, FGrimDungeonRow>& Pair : UGrimDungeonSubsystem::LoadDungeons())
	{
		TestTrue(Pair.Key.ToString() + TEXT(": 레벨이 있다"), FPackageName::DoesPackageExist(Pair.Value.Level));
		TestTrue(Pair.Key.ToString() + TEXT(": 나오는 자리가 문 앞이다"), FVector::Dist2D(Pair.Value.Entrance, Pair.Value.Exit) < GetDefault<UGrimDungeonSettings>()->InteractDistance);
	}
	const FGrimChestRow* Chest = UGrimDungeonSubsystem::FindChest(TEXT("OldRuin_Entry"));
	if (TestNotNull(TEXT("상자 표"), Chest))
	{
		TestTrue(TEXT("내용이 있다"), Chest->Items.Num() > 0 && UGrimItemStatics::IsKnownItem(Chest->Items[0].ItemId));
	}
	return true;
}

// 상자 · 문 생김새(12-09): 그레이박스 큐브 대신 프로젝트 메시. 뚜껑은 뒤 모서리 경첩으로 젖혀지고, 나가는 문은 비석이 없다
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDungeonLooksTest, "Grimoire.Dungeon.Looks",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FGrimDungeonLooksTest::RunTest(const FString& Parameters)
{
	UWorld* World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimDungeonLooksWorld"));
	FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
	Context.SetCurrentWorld(World);
	World->InitializeActorsForPlay(FURL());
	World->BeginPlay();
	World->GetWorldSettings()->NotifyBeginPlay();
	auto Part = [](AActor* Actor, const TCHAR* Name) { return Cast<USceneComponent>(Actor->GetDefaultSubobjectByName(Name)); };
	auto MeshName = [](USceneComponent* Component)
	{
		const UStaticMeshComponent* Mesh = Cast<UStaticMeshComponent>(Component);
		return Mesh && Mesh->GetStaticMesh() ? Mesh->GetStaticMesh()->GetName() : FString();
	};

	auto CheckChest = [&](AActor* Chest, const TCHAR* Label, TFunctionRef<void(bool)> SetOpen)
	{
		USceneComponent* Box = Part(Chest, TEXT("Box"));
		USceneComponent* Hinge = Part(Chest, TEXT("LidHinge"));
		USceneComponent* Lid = Part(Chest, TEXT("Lid"));
		if (!TestTrue(FString::Printf(TEXT("%s: 몸통 · 경첩 · 뚜껑"), Label), Box && Hinge && Lid))
		{
			return;
		}
		TestEqual(FString::Printf(TEXT("%s: 몸통은 나무 상자 메시"), Label), MeshName(Box), FString(TEXT("SM_WoodenCrate")));
		TestTrue(FString::Printf(TEXT("%s: 뚜껑은 경첩에 달렸다"), Label), Lid->GetAttachParent() == Hinge);
		TestTrue(FString::Printf(TEXT("%s: 자물쇠도 경첩에"), Label), Part(Chest, TEXT("LockPlate")) && Part(Chest, TEXT("LockPlate"))->GetAttachParent() == Hinge);
		const FBox BodyBox = Box->Bounds.GetBox();
		const FBox LidClosed = Lid->Bounds.GetBox();
		TestTrue(FString::Printf(TEXT("%s: 닫힌 뚜껑은 몸통 위에 얹혔다"), Label), FMath::IsNearlyEqual(LidClosed.Min.Z, BodyBox.Max.Z, 1.0) && BodyBox.Min.Z >= Chest->GetActorLocation().Z - 1.0);
		SetOpen(true);
		Lid->UpdateBounds();
		const FBox LidOpen = Lid->Bounds.GetBox();
		TestTrue(FString::Printf(TEXT("%s: 열면 뚜껑이 뒤로 서고 앞이 트인다"), Label), LidOpen.Max.Z > LidClosed.Max.Z + 20.0 && LidOpen.Max.X < LidClosed.Max.X - 20.0);
		TestTrue(FString::Printf(TEXT("%s: 경첩 피치 %.0f"), Label, FGrimChestLook::OpenPitch), FMath::IsNearlyEqual(Hinge->GetRelativeRotation().Pitch, FGrimChestLook::OpenPitch, 0.1));
		SetOpen(false);
		TestTrue(FString::Printf(TEXT("%s: 닫으면 제자리"), Label), FMath::IsNearlyZero(Hinge->GetRelativeRotation().Pitch, 0.1));
	};
	AGrimChest* Chest = World->SpawnActor<AGrimChest>(FVector(0.0, 0.0, 0.0), FRotator::ZeroRotator);
	CheckChest(Chest, TEXT("던전 상자"), [Chest](bool bOpen) { Chest->SetOpen(bOpen); });
	AGrimBossChest* Boss = World->SpawnActor<AGrimBossChest>(FVector(500.0, 0.0, 0.0), FRotator::ZeroRotator);
	CheckChest(Boss, TEXT("수호자의 상자"), [Boss](bool bOpen) { Boss->SetOpen(bOpen); });
	TestTrue(TEXT("수호자의 상자는 금빛 모서리"), Part(Boss, TEXT("CornerFL")) != nullptr);

	// 예전 맵에 저장된 상자: 뚜껑이 루트에 달린 채 읽혀도 경첩에 다시 달린다(서고 상자가 그랬다 — 12-09 그림)
	{
		UStaticMeshComponent* Lid = Cast<UStaticMeshComponent>(Part(Chest, TEXT("Lid")));
		USceneComponent* Hinge = Part(Chest, TEXT("LidHinge"));
		const FTransform Want = Lid->GetRelativeTransform();
		Lid->AttachToComponent(Chest->GetRootComponent(), FAttachmentTransformRules::KeepRelativeTransform);
		Lid->SetRelativeLocation(FVector(0.0, 0.0, 55.0));
		FGrimChestLook::RepairLid(Lid, Hinge);
		TestTrue(TEXT("옛 붙임: 뚜껑이 경첩으로 돌아간다"), Lid->GetAttachParent() == Hinge && Lid->GetRelativeTransform().Equals(Want, 0.01));
	}
	TestTrue(TEXT("수호자의 상자가 더 크다"), Part(Boss, TEXT("Box"))->Bounds.BoxExtent.Y > Part(Chest, TEXT("Box"))->Bounds.BoxExtent.Y);

	// 나가는 문(맵에 놓인 것) — 돌 문틀, 비석 없음, 문 구멍은 폰만 막는다
	AGrimDungeonGate* Exit = World->SpawnActor<AGrimDungeonGate>(FVector(0.0, 1000.0, 0.0), FRotator::ZeroRotator);
	USceneComponent* Frame = Part(Exit, TEXT("Frame"));
	TestEqual(TEXT("문틀은 탑 키트 돌 문틀"), MeshName(Frame), FString(TEXT("SM_TowerIn_DoorFrame200")));
	TestTrue(TEXT("문틀 밑면이 바닥"), Frame && FMath::IsNearlyEqual(Frame->Bounds.GetBox().Min.Z, Exit->GetActorLocation().Z, 2.0));
	TestTrue(TEXT("문틀 너비가 Y"), Frame && Frame->Bounds.BoxExtent.Y > Frame->Bounds.BoxExtent.X * 2.0);
	TestFalse(TEXT("나가는 문: 비석 안 보임"), Part(Exit, TEXT("Stele"))->IsVisible());
	TestFalse(TEXT("나가는 문: 글 안 보임"), Part(Exit, TEXT("Sign"))->IsVisible());
	const UBoxComponent* Blocker = Cast<UBoxComponent>(Part(Exit, TEXT("Blocker")));
	TestTrue(TEXT("문 구멍은 폰을 막는다"), Blocker && Blocker->GetCollisionResponseToChannel(ECC_Pawn) == ECR_Block && Blocker->GetCollisionResponseToChannel(ECC_Visibility) == ECR_Ignore);
	TestTrue(TEXT("통로 안쪽 끝은 문틀 뒤"), Part(Exit, TEXT("TunnelEnd")) && Part(Exit, TEXT("TunnelEnd"))->Bounds.Origin.X < Frame->Bounds.GetBox().Min.X);

	// 들어가는 문(Dungeons.csv 로 스폰) — 비석이 보인다
	const FTransform At(FRotator::ZeroRotator, FVector(1000.0, 1000.0, 0.0));
	AGrimDungeonGate* Entrance = World->SpawnActorDeferred<AGrimDungeonGate>(AGrimDungeonGate::StaticClass(), At);
	Entrance->SetDungeonId(TEXT("OldRuin"));
	Entrance->FinishSpawning(At);
	TestTrue(TEXT("들어가는 문: 비석"), Part(Entrance, TEXT("Stele"))->IsVisible());
	TestTrue(TEXT("들어가는 문: 새긴 글"), Part(Entrance, TEXT("Sign"))->IsVisible());

	World->EndPlay(EEndPlayReason::Quit);
	GEngine->DestroyWorldContext(World);
	World->DestroyWorld(false);
	return true;
}

#endif
