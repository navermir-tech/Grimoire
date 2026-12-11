#include "Misc/AutomationTest.h"
#include "World/Dungeon/GrimChest.h"
#include "World/Dungeon/GrimChestLook.h"
#include "World/Dungeon/GrimDungeonGate.h"
#include "World/Dungeon/GrimDungeonMath.h"
#include "World/Dungeon/GrimDungeonSky.h"
#include "World/Dungeon/GrimDungeonArena.h"
#include "World/Dungeon/GrimDungeonDoor.h"
#include "World/Dungeon/GrimDungeonFall.h"
#include "World/Dungeon/GrimDungeonFlash.h"
#include "GameFramework/PlayerController.h"
#include "Factions/Hunters/GrimHunter.h"
#include "Factions/Hunters/GrimHunterSettings.h"
#include "AIController.h"
#include "EngineUtils.h"
#include "Engine/TargetPoint.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerState.h"
#include "Environment/GrimSkyController.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PostProcessComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Creatures/Boss/GrimBossChest.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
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

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDungeonSkyTest, "Grimoire.Dungeon.Sky",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FGrimDungeonSkyTest::RunTest(const FString& Parameters)
{
	// 던전 하늘은 이 컴퓨터의 사람이 던전 안에 있을 때만 켜지고, 그동안 바깥 하늘은 꺼진다
	UWorld* World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimDungeonSkyWorld"));
	FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
	Context.SetCurrentWorld(World);
	World->InitializeActorsForPlay(FURL());
	World->BeginPlay();
	World->GetWorldSettings()->NotifyBeginPlay();

	AGrimSkyController* Outside = World->SpawnActor<AGrimSkyController>();
	const FTransform At(FRotator::ZeroRotator, FVector(0.0, 0.0, -200000.0));
	AGrimDungeonSky* Sky = World->SpawnActorDeferred<AGrimDungeonSky>(AGrimDungeonSky::StaticClass(), At);
	Sky->SunElevation = 20.f;
	Sky->SunYaw = 90.f;
	Sky->FogHeightOffset = -500.f;
	Sky->DomeRadius = 50000.f;
	Sky->FinishSpawning(At);

	TestFalse(TEXT("복제하지 않는다(컴퓨터마다 따로)"), Sky->GetIsReplicated());
	TestTrue(TEXT("처음에는 숨어 있다"), Sky->IsHidden() && !Sky->IsShown());
	TestFalse(TEXT("처음에는 노출을 안 건드린다"), Sky->GetPostProcess()->bEnabled);
	TestFalse(TEXT("바깥 하늘은 보인다"), Outside && Outside->IsHidden());

	// 해: 빛은 해가 있는 쪽(요 90 · 높이 20)에서 온다
	const FVector LightDir = Sky->GetSun()->GetForwardVector();
	const FVector SunDir = FRotator(20.f, 90.f, 0.f).Vector();
	TestTrue(TEXT("해 빛 방향"), LightDir.Equals(-SunDir, 0.01));
	TestEqual(TEXT("안개 높이 기준"), Sky->GetFog()->GetComponentLocation().Z, -200500.0, 1.0);
	UStaticMeshComponent* Dome = Sky->GetDome();
	TestTrue(TEXT("돔 메시"), Dome->GetStaticMesh() != nullptr);
	if (Dome->GetStaticMesh())
	{
		TestEqual(TEXT("돔 반지름"), Dome->Bounds.BoxExtent.GetMax(), 50000.0, 500.0);
	}
	const UMaterialInstanceDynamic* DomeMID = Cast<UMaterialInstanceDynamic>(Dome->GetMaterial(0));
	TestTrue(TEXT("돔 재질은 오로라 하늘"), DomeMID && DomeMID->Parent && DomeMID->Parent->GetName() == TEXT("MI_Sky_NightAurora"));
	TestFalse(TEXT("돔은 그림자 없음 · 충돌 없음"), Dome->CastShadow || Dome->IsCollisionEnabled());

	AGrimDungeonSky::SetLocalInside(World, true);
	TestTrue(TEXT("들어가면 켜진다"), !Sky->IsHidden() && Sky->IsShown() && Sky->GetPostProcess()->bEnabled);
	TestTrue(TEXT("들어가면 바깥 하늘은 꺼진다"), !Outside || Outside->IsHidden());

	AGrimDungeonSky::SetLocalInside(World, false);
	TestTrue(TEXT("나오면 숨는다"), Sky->IsHidden() && !Sky->GetPostProcess()->bEnabled);
	TestFalse(TEXT("나오면 바깥 하늘이 돌아온다"), Outside && Outside->IsHidden());

	World->EndPlay(EEndPlayReason::Quit);
	GEngine->DestroyWorldContext(World);
	World->DestroyWorld(false);
	return true;
}

namespace GrimDungeonTestLocal
{
	/** 시험용 게임 월드 */
	struct FScopedWorld
	{
		UWorld* World = nullptr;
		explicit FScopedWorld(const TCHAR* Name)
		{
			World = UWorld::CreateWorld(EWorldType::Game, false, Name);
			FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
			Context.SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->BeginPlay();
			World->GetWorldSettings()->NotifyBeginPlay();
		}
		~FScopedWorld()
		{
			World->EndPlay(EEndPlayReason::Quit);
			GEngine->DestroyWorldContext(World);
			World->DestroyWorld(false);
		}
		/** 사람(플레이어 상태가 붙은 캐릭터) — Controller 를 주면 그가 조종한다 */
		ACharacter* SpawnPlayer(const FVector& Location, bool bWithController = false)
		{
			ACharacter* Pawn = World->SpawnActor<ACharacter>(ACharacter::StaticClass(), FTransform(Location));
			if (bWithController)
			{
				AAIController* Controller = World->SpawnActor<AAIController>();
				Controller->Possess(Pawn);
			}
			Pawn->SetPlayerState(World->SpawnActor<APlayerState>());
			return Pawn;
		}
		int32 NumHunters() const
		{
			int32 Count = 0;
			for (TActorIterator<AGrimHunter> It(World); It; ++It)
			{
				Count += IsValid(*It) ? 1 : 0;
			}
			return Count;
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDungeonHuntersTest, "Grimoire.Dungeon.Hunters",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FGrimDungeonHuntersTest::RunTest(const FString& Parameters)
{
	// 사냥꾼 표지(HunterSpawn · 종류 · 선택 Party)마다 하나 — Party 는 사람이 PartyPlayers 이상일 때만(Q-T4)
	const int32 Party = GetDefault<UGrimDungeonSettings>()->PartyPlayers;
	TestTrue(TEXT("보통 표지는 혼자여도"), FGrimDungeonMath::ShouldPlaceEnemy(false, 1, Party));
	TestFalse(TEXT("Party 표지는 혼자면 빠짐"), FGrimDungeonMath::ShouldPlaceEnemy(true, Party - 1, Party));
	TestTrue(TEXT("Party 표지는 여럿이면"), FGrimDungeonMath::ShouldPlaceEnemy(true, Party, Party));

	GrimDungeonTestLocal::FScopedWorld Scoped(TEXT("GrimDungeonHuntersWorld"));
	UWorld* World = Scoped.World;
	auto Marker = [World](const FVector& At, float Yaw, std::initializer_list<const TCHAR*> Tags)
	{
		ATargetPoint* Point = World->SpawnActor<ATargetPoint>(ATargetPoint::StaticClass(), FTransform(FRotator(0.f, Yaw, 0.f), At));
		for (const TCHAR* Tag : Tags)
		{
			Point->Tags.Add(Tag);
		}
		return Point;
	};
	// 영(0) 자리는 SpawnHunter 가 「집 없음」으로 본다 — 던전은 원점에 없으므로 표지도 원점 밖에
	const FVector TrackerAt(100.0, 300.0, 0.0);
	Marker(TrackerAt, 90.f, { TEXT("HunterSpawn"), TEXT("Tracker"), TEXT("LockRoom_E1") });
	Marker(FVector(600.0, 0.0, 0.0), 0.f, { TEXT("HunterSpawn"), TEXT("Officer"), TEXT("Party") });
	Marker(FVector(1200.0, 0.0, 0.0), 0.f, { TEXT("HunterSpawn"), TEXT("NoSuchHunter") });
	Marker(FVector(1800.0, 0.0, 0.0), 0.f, { TEXT("Other"), TEXT("Tracker") });

	TestEqual(TEXT("혼자: 추적자 하나만"), UGrimDungeonSubsystem::PlaceHunters(World, World->PersistentLevel, 1), 1);
	TestEqual(TEXT("혼자: 월드에 하나"), Scoped.NumHunters(), 1);
	for (TActorIterator<AGrimHunter> It(World); It; ++It)
	{
		TestEqual(TEXT("종류는 둘째 태그"), It->GetKind(), FName(TEXT("Tracker")));
		TestTrue(TEXT("집 = 표지 자리"), It->GetHome().Equals(TrackerAt, 1.0));
		TestEqual(TEXT("방향 = 표지 요"), It->GetActorRotation().Yaw, 90.0, 1.0);
		TestTrue(TEXT("셋째 이후 태그를 물려받는다(싸움 방)"), It->Tags.Contains(TEXT("LockRoom_E1")));
		It->Destroy();
	}
	TestEqual(TEXT("둘: 추적자 + 대장"), UGrimDungeonSubsystem::PlaceHunters(World, World->PersistentLevel, Party), 2);
	bool bOfficer = false;
	for (TActorIterator<AGrimHunter> It(World); It; ++It)
	{
		bOfficer |= It->GetKind() == TEXT("Officer");
	}
	TestTrue(TEXT("둘: 대장이 섰다"), bOfficer);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDungeonArenaTest, "Grimoire.Dungeon.Arena",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FGrimDungeonArenaTest::RunTest(const FString& Parameters)
{
	using EArena = FGrimDungeonMath::EArena;
	FGrimDungeonMath::FArenaInput In;
	In.GraceSeconds = 3.f;
	In.EmptyResetSeconds = 4.f;
	// 순수 단계
	TestTrue(TEXT("아무도 없으면 그대로"), FGrimDungeonMath::NextArena(EArena::Idle, In) == EArena::Idle);
	In.PlayersInside = 1; In.PlayersInDungeon = 2; In.EnemiesAlive = 2;
	TestTrue(TEXT("들어서면 잠글 채비"), FGrimDungeonMath::NextArena(EArena::Idle, In) == EArena::Arming);
	TestTrue(TEXT("한 사람이 밖이면 기다린다"), FGrimDungeonMath::NextArena(EArena::Arming, In) == EArena::Arming);
	In.StepSeconds = 3.f;
	TestTrue(TEXT("기다림이 지나면 잠근다(밖의 사람은 밖에)"), FGrimDungeonMath::NextArena(EArena::Arming, In) == EArena::Locked);
	In.StepSeconds = 0.f; In.PlayersInside = 2;
	TestTrue(TEXT("모두 들어오면 바로 잠근다"), FGrimDungeonMath::NextArena(EArena::Arming, In) == EArena::Locked);
	In.PlayersInside = 0; In.EmptySeconds = 3.f;
	TestTrue(TEXT("잠긴 방이 잠깐 비면 그대로"), FGrimDungeonMath::NextArena(EArena::Locked, In) == EArena::Locked);
	In.EmptySeconds = 4.f;
	TestTrue(TEXT("잠긴 방이 비면 처음으로(문 열림)"), FGrimDungeonMath::NextArena(EArena::Locked, In) == EArena::Idle);
	In.PlayersInside = 1; In.EnemiesAlive = 0;
	TestTrue(TEXT("적이 다 쓰러지면 끝"), FGrimDungeonMath::NextArena(EArena::Locked, In) == EArena::Cleared);
	TestTrue(TEXT("적 없는 방에 들어서면 바로 끝"), FGrimDungeonMath::NextArena(EArena::Idle, In) == EArena::Cleared);

	// 액터: 문 · 원판과 함께
	GrimDungeonTestLocal::FScopedWorld Scoped(TEXT("GrimDungeonArenaWorld"));
	UWorld* World = Scoped.World;
	auto SpawnDoor = [World](const FVector& At, bool bStartOpen)
	{
		AGrimDungeonDoor* Door = World->SpawnActorDeferred<AGrimDungeonDoor>(AGrimDungeonDoor::StaticClass(), FTransform(At));
		Door->bStartOpen = bStartOpen;
		Door->FinishSpawning(FTransform(At));
		return Door;
	};
	AGrimDungeonDoor* Entry = SpawnDoor(FVector(-2000.0, 0.0, 0.0), true);
	AGrimDungeonDoor* Disc = SpawnDoor(FVector(0.0, 2000.0, 0.0), false);
	TestTrue(TEXT("드나드는 문은 열린 채 시작"), Entry->IsOpen() && FMath::IsNearlyEqual(Entry->GetOpenAlpha(), 1.f));
	TestFalse(TEXT("원판은 닫힌 채"), Disc->IsOpen());

	AGrimDungeonArena* Arena = World->SpawnActorDeferred<AGrimDungeonArena>(AGrimDungeonArena::StaticClass(), FTransform::Identity);
	Arena->LockDoors.Add(Entry);
	Arena->OpenOnClear.Add(Disc);
	Arena->FinishSpawning(FTransform::Identity);
	AGrimHunter* Hunter = AGrimHunter::SpawnHunter(World, TEXT("Tracker"), FVector(400.0, 0.0, 0.0), 0.f);
	if (!TestNotNull(TEXT("방 안의 추적자"), Hunter))
	{
		return false;
	}
	Arena->Evaluate(0.25f);
	TestTrue(TEXT("사람이 없으면 그대로"), Arena->GetArenaState() == EArena::Idle);
	ACharacter* Player = Scoped.SpawnPlayer(FVector(-300.0, 0.0, 100.0));
	TestTrue(TEXT("서 있는 사람"), AGrimDungeonArena::IsStandingPlayer(Player));
	TestTrue(TEXT("살아 있는 적"), AGrimDungeonArena::IsLiveEnemy(Hunter));
	Arena->Evaluate(0.25f);
	TestTrue(TEXT("들어서면 채비"), Arena->GetArenaState() == EArena::Arming);
	// 던전 안에 센 사람이 없는 시험 월드라 곧바로 잠근다
	Arena->Evaluate(0.25f);
	TestTrue(TEXT("잠김"), Arena->GetArenaState() == EArena::Locked);
	TestFalse(TEXT("잠기면 문이 닫힌다"), Entry->IsOpen());
	TestEqual(TEXT("싸우는 적 하나"), Arena->NumEnemiesAlive(), 1);

	Hunter->ApplyDebugDamage(100000.f);
	TestFalse(TEXT("쓰러진 적은 세지 않는다"), AGrimDungeonArena::IsLiveEnemy(Hunter));
	Arena->Evaluate(0.25f);
	TestTrue(TEXT("다 쓰러뜨리면 끝"), Arena->GetArenaState() == EArena::Cleared);
	TestTrue(TEXT("끝나면 문이 열린다"), Entry->IsOpen());
	TestTrue(TEXT("끝나면 원판도"), Disc->IsOpen());

	// 둘째 방: 잠긴 채 모두 나가면(쓰러짐 · 밖) 문을 다시 연다
	AGrimDungeonDoor* Entry2 = SpawnDoor(FVector(8000.0, -2000.0, 0.0), true);
	AGrimDungeonArena* Arena2 = World->SpawnActorDeferred<AGrimDungeonArena>(AGrimDungeonArena::StaticClass(), FTransform(FVector(8000.0, 0.0, 0.0)));
	Arena2->LockDoors.Add(Entry2);
	Arena2->FinishSpawning(FTransform(FVector(8000.0, 0.0, 0.0)));
	AGrimHunter* Hunter2 = AGrimHunter::SpawnHunter(World, TEXT("Tracker"), FVector(8400.0, 0.0, 0.0), 0.f);
	Player->SetActorLocation(FVector(7700.0, 0.0, 100.0));
	Arena2->Evaluate(0.25f);
	Arena2->Evaluate(0.25f);
	TestTrue(TEXT("둘째 방 잠김"), Arena2->GetArenaState() == EArena::Locked);
	Player->SetActorLocation(FVector(20000.0, 0.0, 100.0));
	for (int32 i = 0; i < 20; ++i)
	{
		Arena2->Evaluate(0.25f);
	}
	TestTrue(TEXT("빈 채 4 초 — 처음으로"), Arena2->GetArenaState() == EArena::Idle);
	TestTrue(TEXT("빈 방은 문을 다시 연다"), Entry2->IsOpen());
	TestTrue(TEXT("적은 남는다"), Hunter2 && AGrimDungeonArena::IsLiveEnemy(Hunter2));

	// 셋째 방: EnemyTag — 순찰하다 문 밖에 나간 이 방의 적도 센다. 잠글 때 집(방 안 표지)으로 불러들인다
	const FVector Room3(16000.0, 0.0, 0.0);
	AGrimDungeonDoor* Entry3 = SpawnDoor(Room3 + FVector(-2000.0, 0.0, 0.0), true);
	AGrimDungeonArena* Arena3 = World->SpawnActorDeferred<AGrimDungeonArena>(AGrimDungeonArena::StaticClass(), FTransform(Room3));
	Arena3->LockDoors.Add(Entry3);
	Arena3->EnemyTag = TEXT("LockRoom_T");
	Arena3->FinishSpawning(FTransform(Room3));
	const FVector Home3 = Room3 + FVector(500.0, 300.0, 0.0);
	AGrimHunter* Out3 = AGrimHunter::SpawnHunter(World, TEXT("Tracker"), Room3 + FVector(4000.0, 0.0, 0.0), 0.f, Home3);
	if (!TestNotNull(TEXT("셋째 방 추적자"), Out3))
	{
		return false;
	}
	Out3->Tags.Add(TEXT("LockRoom_T"));
	AGrimHunter* Stranger = AGrimHunter::SpawnHunter(World, TEXT("Tracker"), Room3 + FVector(5000.0, 0.0, 0.0), 0.f);
	TestFalse(TEXT("방 밖 · 태그 있는 적"), Arena3->IsInside(Out3->GetActorLocation()));
	Player->SetActorLocation(Room3 + FVector(-300.0, 0.0, 100.0));
	Arena3->Evaluate(0.25f);
	TestTrue(TEXT("방 밖에 있어도 이 방의 적이 있으니 바로 열리지 않는다"), Arena3->GetArenaState() == EArena::Arming);
	Arena3->Evaluate(0.25f);
	TestTrue(TEXT("셋째 방 잠김"), Arena3->GetArenaState() == EArena::Locked);
	TestEqual(TEXT("태그 단 적 하나만(태그 없는 방 밖 적은 아니다)"), Arena3->NumEnemiesAlive(), 1);
	TestTrue(TEXT("잠글 때 방 안으로 불러들인다"), Arena3->IsInside(Out3->GetActorLocation()));
	TestTrue(TEXT("집(표지) 자리로"), FVector::Dist2D(Out3->GetActorLocation(), Home3) < 150.0);
	TestFalse(TEXT("태그 없는 적은 그대로 밖"), Stranger && Arena3->IsInside(Stranger->GetActorLocation()));
	Out3->ApplyDebugDamage(100000.f);
	Arena3->Evaluate(0.25f);
	TestTrue(TEXT("불러들인 적을 쓰러뜨리면 끝"), Arena3->GetArenaState() == EArena::Cleared);
	TestTrue(TEXT("셋째 방 문 열림"), Entry3->IsOpen());

	// 넷째 방(QA-DGN-059): 대장이 부른 부하 — 벽 너머 자리는 방 안 · 대장 곁으로, 방 태그를 물려받아 방이 세고, HUD 수(복제 값)가 준다
	const FVector Room4(24000.0, 0.0, 0.0);
	AGrimDungeonArena* Arena4 = World->SpawnActorDeferred<AGrimDungeonArena>(AGrimDungeonArena::StaticClass(), FTransform(Room4));
	Arena4->EnemyTag = TEXT("LockRoom_W");
	Arena4->FinishSpawning(FTransform(Room4));
	// 동쪽 벽(방 가운데에서 +700, 두께 40, 길이 30 m, 높이 5 m)
	UStaticMesh* CubeMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	AStaticMeshActor* Wall = World->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), FTransform(Room4 + FVector(700.0, 0.0, 150.0)));
	if (!TestNotNull(TEXT("벽 메시"), CubeMesh) || !TestNotNull(TEXT("벽"), Wall))
	{
		return false;
	}
	// 게임 월드에서 등록된 고정(Static) 메시는 메시를 바꿀 수 없다 — 움직일 수 있게 하고 바꾼다
	Wall->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
	Wall->GetStaticMeshComponent()->SetStaticMesh(CubeMesh);
	Wall->GetStaticMeshComponent()->SetCollisionProfileName(TEXT("BlockAll"));
	Wall->SetActorScale3D(FVector(0.4, 30.0, 5.0));
	// 대장은 벽 앞 150 cm 에서 서쪽(사람 쪽)을 본다 → 「뒤」 250 cm 는 벽 너머
	AGrimHunter* Officer = AGrimHunter::SpawnHunter(World, TEXT("Officer"), Room4 + FVector(550.0, 0.0, 0.0), 180.f);
	if (!TestNotNull(TEXT("넷째 방 대장"), Officer))
	{
		return false;
	}
	Officer->Tags.Add(TEXT("Ruin_E"));
	Officer->Tags.Add(TEXT("LockRoom_W"));
	const FVector Behind = Room4 + FVector(800.0, 0.0, 0.0);
	const FVector Spot = AGrimHunter::ResolveMinionSpot(World, Officer, Behind, 34.f, 88.f);
	TestTrue(TEXT("벽 너머 자리는 벽 앞으로 당긴다"), Spot.X < Room4.X + 680.0);
	TestTrue(TEXT("당긴 자리는 방 안"), Arena4->IsInside(Spot + FVector(0.0, 0.0, 90.0)));
	TestTrue(TEXT("너무 가까우면 대장 곁(옆)"), FVector::Dist2D(Spot, Officer->GetActorLocation()) < 200.0);
	const FVector FarOut = Arena4->ClampInside(Room4 + FVector(0.0, 5000.0, 0.0), 50.f);
	TestTrue(TEXT("방 상자 밖 자리는 상자 안으로"), Arena4->IsInside(FarOut) && FarOut.Y <= Room4.Y + 1150.0 + 1.0);
	TestTrue(TEXT("태그로 방을 찾는다"), AGrimDungeonArena::FindForEnemy(World, Officer) == Arena4);

	Player->SetActorLocation(Room4 + FVector(-300.0, 0.0, 100.0));
	Arena4->Evaluate(0.25f);
	Arena4->Evaluate(0.25f);
	TestTrue(TEXT("넷째 방 잠김"), Arena4->GetArenaState() == EArena::Locked);
	TestEqual(TEXT("잠글 때 대장 하나"), Arena4->NumEnemiesAlive(), 1);
	TestTrue(TEXT("잠긴 방을 찾는다(HUD)"), AGrimDungeonArena::FindLockedAt(World, Player->GetActorLocation()) == Arena4);
	TestEqual(TEXT("HUD 수 1"), Arena4->GetEnemiesLeft(), 1);
	Officer->EngageServer(Player);
	Officer->CallMinionsForTest();
	TArray<AGrimHunter*> Minions;
	for (TActorIterator<AGrimHunter> It(World); It; ++It)
	{
		if (*It != Officer && It->GetKind() == TEXT("Tracker") && It->Tags.Contains(TEXT("LockRoom_W")))
		{
			Minions.Add(*It);
		}
	}
	// 시험 월드는 게임 상태가 없어 「혼자」 — 대장은 MinionCountSolo 만큼 부른다(Q456)
	const FGrimHunterDef* OfficerDef = UGrimHunterSettings::GetCatalog().FindHunter(TEXT("Officer"));
	const int32 Expect = OfficerDef ? OfficerDef->MinionCountFor(1, GetDefault<UGrimDungeonSettings>()->PartyPlayers) : 2;
	TestEqual(TEXT("혼자: 부하 하나"), Expect, 1);
	TestEqual(TEXT("부른 부하가 방 태그를 물려받는다"), Minions.Num(), Expect);
	for (const AGrimHunter* Minion : Minions)
	{
		TestFalse(TEXT("부하는 방 태그 말고는 안 물려받는다"), Minion->Tags.Contains(TEXT("Ruin_E")));
		TestTrue(TEXT("부하는 벽 이쪽(방 안)"), Minion->GetActorLocation().X < Room4.X + 680.0 && Arena4->IsInside(Minion->GetActorLocation()));
	}
	Arena4->Evaluate(0.25f);
	TestEqual(TEXT("방이 부하도 센다"), Arena4->NumEnemiesAlive(), 1 + Expect);
	TestEqual(TEXT("HUD 수 = 대장 + 부하"), Arena4->GetEnemiesLeft(), 1 + Expect);
	// 잠근 뒤 벽 너머로 간(밀려난) 이 방 적은 불러들인다
	if (Minions.Num() > 0)
	{
		Minions[0]->SetActorLocation(Room4 + FVector(4000.0, 0.0, 98.0), false, nullptr, ETeleportType::TeleportPhysics);
		Arena4->Evaluate(0.25f);
		TestTrue(TEXT("잠긴 동안 밖의 이 방 적을 불러들인다"), Arena4->IsInside(Minions[0]->GetActorLocation()));
		Minions[0]->ApplyDebugDamage(100000.f);
	}
	Arena4->Evaluate(0.25f);
	TestEqual(TEXT("하나 쓰러지면 HUD 수가 준다"), Arena4->GetEnemiesLeft(), Expect);
	for (AGrimHunter* Minion : Minions)
	{
		Minion->ApplyDebugDamage(100000.f);
	}
	Officer->ApplyDebugDamage(100000.f);
	Arena4->Evaluate(0.25f);
	TestTrue(TEXT("넷째 방 끝"), Arena4->GetArenaState() == EArena::Cleared);
	TestEqual(TEXT("끝나면 HUD 수 0"), Arena4->GetEnemiesLeft(), 0);
	TestFalse(TEXT("끝나면 잠김 아님"), Arena4->IsLocked());
	TestNull(TEXT("끝난 방은 HUD 에 안 나온다"), AGrimDungeonArena::FindLockedAt(World, Player->GetActorLocation()));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDungeonFallTest, "Grimoire.Dungeon.Fall",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FGrimDungeonFallTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("피해 = 최대 HP 의 비율"), FGrimDungeonMath::GetFallDamage(100.f, 100.f, 0.1f), 10.f, 0.01f);
	TestEqual(TEXT("HP 1 은 남긴다"), FGrimDungeonMath::GetFallDamage(5.f, 100.f, 0.1f), 4.f, 0.01f);
	TestEqual(TEXT("HP 1 이면 피해 없음"), FGrimDungeonMath::GetFallDamage(1.f, 100.f, 0.1f), 0.f, 0.01f);

	GrimDungeonTestLocal::FScopedWorld Scoped(TEXT("GrimDungeonFallWorld"));
	UWorld* World = Scoped.World;
	World->GetSubsystem<UGrimDungeonSubsystem>();
	AGrimDungeonRespawnPoint* Near = World->SpawnActor<AGrimDungeonRespawnPoint>(AGrimDungeonRespawnPoint::StaticClass(), FTransform(FRotator(0.f, 90.f, 0.f), FVector(5000.0, 0.0, 150.0)));
	AGrimDungeonRespawnPoint* Far = World->SpawnActor<AGrimDungeonRespawnPoint>(AGrimDungeonRespawnPoint::StaticClass(), FTransform(FRotator(0.f, 180.f, 0.f), FVector(-5000.0, 0.0, 150.0)));

	ACharacter* Faller = Scoped.SpawnPlayer(FVector(5200.0, 300.0, -3000.0), true);
	TestTrue(TEXT("밟은 섬이 없으면 가장 가까운 입구로"), AGrimDungeonFallVolume::Recover(Faller));
	TestTrue(TEXT("가까운 입구 바닥 위"), Faller->GetActorLocation().Equals(Near->GetReturnTransform().GetLocation(), 50.0));

	if (UGrimDungeonSubsystem* Dungeon = World->GetSubsystem<UGrimDungeonSubsystem>())
	{
		Dungeon->SetRespawnPoint(Faller->GetController(), Far);
		Faller->SetActorLocation(FVector(5200.0, 300.0, -3000.0));
		TestTrue(TEXT("밟은 섬이 있으면 그리로"), AGrimDungeonFallVolume::Recover(Faller));
		TestTrue(TEXT("마지막 섬 입구"), Faller->GetActorLocation().Equals(Far->GetReturnTransform().GetLocation(), 50.0));
	}
	else
	{
		AddWarning(TEXT("시험 월드에 던전 서브시스템이 없다 — 마지막 섬 기억은 2 인 점검에서"));
	}

	// 사람이 아닌 것(주인 없는 폰)은 옮기지 않는다
	ACharacter* Stray = World->SpawnActor<ACharacter>(ACharacter::StaticClass(), FTransform(FVector(0.0, 0.0, -3000.0)));
	TestFalse(TEXT("사람 아닌 폰은 그대로 떨어진다"), AGrimDungeonFallVolume::Recover(Stray));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDungeonFallFloorTest, "Grimoire.Dungeon.FallFloor",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FGrimDungeonFallFloorTest::RunTest(const FString& Parameters)
{
	// 12-11 신전 영상 판: 섬 입구 표지가 바닥 높이에 놓여 떨어진 사람이 바닥 50 cm 속에 끼었다(QA-DGN-046 · 065).
	// 표지를 바닥 · 바닥 + 150(상자 가운데) · 바닥 + 300 어디에 두어도 되돌린 사람은 바닥 위에 선다
	GrimDungeonTestLocal::FScopedWorld Scoped(TEXT("GrimDungeonFallFloorWorld"));
	UWorld* World = Scoped.World;
	World->GetSubsystem<UGrimDungeonSubsystem>();
	AStaticMeshActor* Floor = World->SpawnActor<AStaticMeshActor>(FVector(0.0, 0.0, -50.0), FRotator::ZeroRotator);
	Floor->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
	Floor->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
	Floor->SetActorScale3D(FVector(300.0, 60.0, 1.0)); // 윗면 z 0, x ±15000
	Floor->GetStaticMeshComponent()->SetCollisionProfileName(TEXT("BlockAll"));

	const double Heights[] = { 0.0, 150.0, 300.0 };
	for (int32 i = 0; i < UE_ARRAY_COUNT(Heights); ++i)
	{
		const double X = -6000.0 + 6000.0 * i;
		AGrimDungeonRespawnPoint* Point = World->SpawnActor<AGrimDungeonRespawnPoint>(AGrimDungeonRespawnPoint::StaticClass(), FTransform(FVector(X, 0.0, Heights[i])));
		const FString What = FString::Printf(TEXT("표지 바닥 + %.0f"), Heights[i]);
		TestEqual(What + TEXT(": 돌아올 자리의 발은 바닥(z 0)"), Point->GetReturnTransform().GetLocation().Z - 100.0, 0.0, 1.0);
		// 사람마다 새로(앞 사람이 다른 표지 상자에 들어가 「마지막 섬」이 되지 않게)
		ACharacter* Faller = Scoped.SpawnPlayer(FVector(X + 200.0, 0.0, -3000.0), true);
		TestTrue(What + TEXT(": 되돌림"), AGrimDungeonFallVolume::Recover(Faller));
		const double Bottom = Faller->GetActorLocation().Z - Faller->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		TestTrue(What + FString::Printf(TEXT(": 캡슐 밑(%.1f)이 바닥 위 0 ~ 60 cm"), Bottom), Bottom >= -1.0 && Bottom <= 60.0);
		TestTrue(What + TEXT(": 표지 곁(2D 50 cm 안)"), FVector::Dist2D(Faller->GetActorLocation(), Point->GetActorLocation()) < 50.0);
	}

	// 바닥이 없으면 예전대로 상자 바닥 가운데(표지 − 150) + 100
	AGrimDungeonRespawnPoint* Air = World->SpawnActor<AGrimDungeonRespawnPoint>(AGrimDungeonRespawnPoint::StaticClass(), FTransform(FVector(40000.0, 0.0, 5000.0)));
	TestEqual(TEXT("바닥이 없으면 상자 바닥 + 100"), Air->GetReturnTransform().GetLocation().Z, 5000.0 - 150.0 + 100.0, 1.0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDungeonFallGateTest, "Grimoire.Dungeon.FallGate",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FGrimDungeonFallGateTest::RunTest(const FString& Parameters)
{
	// 12-11 신전 영상 판 2: 물 빠지기 전 웅덩이에 떨어져 수문이 닫힌 채 갇혔다(QA-DGN-066).
	// 웅덩이 떨어짐 상자는 수문이 닫힌 동안만 잡고, 열리면(물 빠짐) 내려가는 길이라 안 잡는다. 문을 안 이은 상자(구름 바다)는 늘 잡는다
	GrimDungeonTestLocal::FScopedWorld Scoped(TEXT("GrimDungeonFallGateWorld"));
	UWorld* World = Scoped.World;
	World->GetSubsystem<UGrimDungeonSubsystem>();
	AGrimDungeonRespawnPoint* Point = World->SpawnActor<AGrimDungeonRespawnPoint>(AGrimDungeonRespawnPoint::StaticClass(), FTransform(FVector(0.0, 0.0, 150.0)));
	AGrimDungeonDoor* Sluice = World->SpawnActor<AGrimDungeonDoor>(AGrimDungeonDoor::StaticClass(), FTransform(FVector(3000.0, 0.0, 0.0)));
	AGrimDungeonFallVolume* Sea = World->SpawnActor<AGrimDungeonFallVolume>(AGrimDungeonFallVolume::StaticClass(), FTransform(FVector(0.0, 0.0, -20000.0)));
	AGrimDungeonFallVolume* Pool = World->SpawnActor<AGrimDungeonFallVolume>(AGrimDungeonFallVolume::StaticClass(), FTransform(FVector(5000.0, 0.0, -1000.0)));
	if (!TestNotNull(TEXT("문 · 상자"), Sluice) || !TestNotNull(TEXT("웅덩이 상자"), Pool) || !Point || !Sea)
	{
		return false;
	}
	Pool->GetArea()->SetBoxExtent(FVector(500.0, 500.0, 200.0), false);
	Pool->ActiveWhileClosed = Sluice;
	TestTrue(TEXT("구름 바다는 늘 잡는다"), Sea->IsActive());
	TestTrue(TEXT("수문이 닫힌 동안 웅덩이는 잡는다"), Pool->IsActive());

	ACharacter* Faller = Scoped.SpawnPlayer(FVector(5000.0, 0.0, -1000.0), true);
	FHitResult None;
	UBoxComponent* Area = Pool->GetArea();
	if (Area->OnComponentBeginOverlap.IsBound())
	{
		Area->OnComponentBeginOverlap.Broadcast(Area, Faller, Faller->GetCapsuleComponent(), 0, false, None);
		TestTrue(TEXT("닫힌 동안 빠지면 섬 입구로"), FVector::Dist2D(Faller->GetActorLocation(), Point->GetActorLocation()) < 50.0);
	}
	else
	{
		AddInfo(TEXT("시험 월드에서 겹침이 안 이어짐 — IsActive 만 본다(맵 판 QA-DGN-066)"));
	}

	Sluice->SetOpen(true);
	TestFalse(TEXT("수문이 열리면(물 빠짐) 웅덩이는 안 잡는다"), Pool->IsActive());
	TestTrue(TEXT("구름 바다는 그대로 잡는다"), Sea->IsActive());
	Faller->SetActorLocation(FVector(5000.0, 0.0, -1000.0));
	if (Area->OnComponentBeginOverlap.IsBound())
	{
		Area->OnComponentBeginOverlap.Broadcast(Area, Faller, Faller->GetCapsuleComponent(), 0, false, None);
		TestTrue(TEXT("열린 뒤 내려가면 그 자리 그대로"), FVector::Dist2D(Faller->GetActorLocation(), FVector(5000.0, 0.0, 0.0)) < 1.0);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDungeonFlashTest, "Grimoire.Dungeon.Flash",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FGrimDungeonFlashTest::RunTest(const FString& Parameters)
{
	// 별문: 사람(플레이어 컨트롤러가 조종)만 번지고, 같은 사람은 Cooldown 동안 다시 안 번진다
	GrimDungeonTestLocal::FScopedWorld Scoped(TEXT("GrimDungeonFlashWorld"));
	UWorld* World = Scoped.World;
	AGrimDungeonFlash* Flash = World->SpawnActor<AGrimDungeonFlash>(AGrimDungeonFlash::StaticClass(), FTransform::Identity);
	ACharacter* Pawn = World->SpawnActor<ACharacter>(ACharacter::StaticClass(), FTransform(FVector(0.0, 0.0, 100.0)));
	TestFalse(TEXT("조종하는 사람이 없으면 안 번진다"), Flash->FlashFor(Pawn));
	APlayerController* Player = World->SpawnActor<APlayerController>();
	Player->Possess(Pawn);
	TestTrue(TEXT("사람이 지나가면 번진다"), Flash->FlashFor(Pawn));
	TestFalse(TEXT("곧바로 다시는 안 번진다"), Flash->FlashFor(Pawn));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDungeonDoorCueTest, "Grimoire.Dungeon.DoorCue",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FGrimDungeonDoorCueTest::RunTest(const FString& Parameters)
{
	// 문 열림 알림: 비어 있으면 아무것도 안 낸다(지금 맵 그대로), 채우면 열릴 때 한 번 — 시작 때 또는 다 열렸을 때
	GrimDungeonTestLocal::FScopedWorld Scoped(TEXT("GrimDungeonDoorCueWorld"));
	UWorld* World = Scoped.World;
	auto SpawnDoor = [World](const FVector& At, float LightIntensity, EGrimDoorCueMoment When, bool bStartOpen)
	{
		AGrimDungeonDoor* Door = World->SpawnActorDeferred<AGrimDungeonDoor>(AGrimDungeonDoor::StaticClass(), FTransform(At));
		Door->OpenLightIntensity = LightIntensity;
		Door->OpenCueWhen = When;
		Door->bStartOpen = bStartOpen;
		Door->FinishSpawning(FTransform(At));
		return Door;
	};
	auto Run = [](AGrimDungeonDoor* Door, float Seconds)
	{
		for (float T = 0.f; T < Seconds; T += 0.1f)
		{
			Door->Tick(0.1f);
		}
	};

	AGrimDungeonDoor* Plain = SpawnDoor(FVector(0.0, 0.0, 0.0), 0.f, EGrimDoorCueMoment::OnStart, false);
	Plain->SetOpen(true);
	Run(Plain, 2.f);
	TestEqual(TEXT("빈 칸이면 알림 없음"), Plain->GetOpenCueCount(), 0);
	TestNull(TEXT("빈 칸이면 빛도 안 만든다"), Plain->GetOpenLight());

	AGrimDungeonDoor* Start = SpawnDoor(FVector(1000.0, 0.0, 0.0), 30.f, EGrimDoorCueMoment::OnStart, false);
	Start->SetOpen(true);
	TestEqual(TEXT("열리기 시작하면 바로 알림"), Start->GetOpenCueCount(), 1);
	UPointLightComponent* Light = Start->GetOpenLight();
	if (TestNotNull(TEXT("빛 번쩍임"), Light))
	{
		TestTrue(TEXT("빛이 켜진다"), Light->IsVisible() && FMath::IsNearlyEqual(Light->Intensity, 30.f));
		Run(Start, 0.3f);
		TestTrue(TEXT("빛이 줄어든다"), Light->Intensity < 30.f && Light->Intensity > 0.f);
		Run(Start, 1.f);
		TestFalse(TEXT("빛이 꺼진다"), Light->IsVisible());
	}
	Run(Start, 2.f);
	TestEqual(TEXT("다 열려도 다시 안 낸다"), Start->GetOpenCueCount(), 1);
	Start->SetOpen(false);
	Run(Start, 2.f);
	TestEqual(TEXT("닫힐 때는 안 낸다"), Start->GetOpenCueCount(), 1);
	Start->SetOpen(true);
	TestEqual(TEXT("다시 열면 또 낸다(싸움 방)"), Start->GetOpenCueCount(), 2);

	AGrimDungeonDoor* Full = SpawnDoor(FVector(2000.0, 0.0, 0.0), 30.f, EGrimDoorCueMoment::OnFullyOpen, false);
	Full->SetOpen(true);
	TestEqual(TEXT("다 열렸을 때 내는 문은 시작에 조용"), Full->GetOpenCueCount(), 0);
	Run(Full, 0.5f);
	TestEqual(TEXT("움직이는 동안 조용"), Full->GetOpenCueCount(), 0);
	Run(Full, 1.5f);
	TestEqual(TEXT("다 열리면 한 번"), Full->GetOpenCueCount(), 1);

	AGrimDungeonDoor* Early = SpawnDoor(FVector(3000.0, 0.0, 0.0), 30.f, EGrimDoorCueMoment::OnStart, true);
	Run(Early, 2.f);
	TestEqual(TEXT("처음 열린 문은 조용"), Early->GetOpenCueCount(), 0);
	return true;
}

#endif
