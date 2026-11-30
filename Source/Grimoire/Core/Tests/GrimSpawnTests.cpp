#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Core/GrimGameMode.h"
#include "Core/GrimSpawnSettings.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/PlayerStart.h"
#include "GameFramework/WorldSettings.h"

// 처음 나는 자리(Q230 · Q234) — 4층 탑 방 PlayerStart(TowerRoom1 ~ 8) 고르기.
namespace GrimSpawnTestsLocal // 유니티 빌드에서 다른 테스트 파일의 도우미와 부딪히지 않게
{
	constexpr EAutomationTestFlags PureFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
	constexpr EAutomationTestFlags WorldFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	TArray<FGrimTowerRoomStart> MakeRooms()
	{
		// 표 순서와 번호를 일부러 어긋나게(맵의 액터 순서는 정해져 있지 않다)
		TArray<FGrimTowerRoomStart> Rooms;
		for (const int32 Number : { 3, 1, 2, 4, 5, 6, 7, 8 })
		{
			Rooms.Add({ Number, FVector(Number * 1000.f, 0.f, 1500.f) });
		}
		return Rooms;
	}

	int32 ChosenNumber(const TArray<FGrimTowerRoomStart>& Rooms, const TArray<FVector>& Others, float Radius)
	{
		const int32 Index = FGrimSpawnMath::ChooseTowerRoom(Rooms, Others, Radius);
		return Rooms.IsValidIndex(Index) ? Rooms[Index].Number : INDEX_NONE;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimSpawnTowerRoomTest, "Grimoire.Core.Spawn.TowerRoom", GrimSpawnTestsLocal::PureFlags)
bool FGrimSpawnTowerRoomTest::RunTest(const FString& Parameters)
{
	// 태그 읽기
	const FString Prefix = TEXT("TowerRoom");
	int32 Number = 0;
	TestTrue(TEXT("TowerRoom1 → 1"), FGrimSpawnMath::ParseRoomNumber(TEXT("TowerRoom1"), Prefix, Number) && Number == 1);
	TestTrue(TEXT("towerroom12 → 12(대소문자 무시)"), FGrimSpawnMath::ParseRoomNumber(TEXT("towerroom12"), Prefix, Number) && Number == 12);
	TestFalse(TEXT("번호 없음"), FGrimSpawnMath::ParseRoomNumber(TEXT("TowerRoom"), Prefix, Number));
	TestFalse(TEXT("0 은 방이 아니다"), FGrimSpawnMath::ParseRoomNumber(TEXT("TowerRoom0"), Prefix, Number));
	TestFalse(TEXT("숫자가 아님"), FGrimSpawnMath::ParseRoomNumber(TEXT("TowerRoomA"), Prefix, Number));
	TestFalse(TEXT("음수"), FGrimSpawnMath::ParseRoomNumber(TEXT("TowerRoom-1"), Prefix, Number));
	TestFalse(TEXT("다른 태그"), FGrimSpawnMath::ParseRoomNumber(TEXT("Hall3"), Prefix, Number));
	TestFalse(TEXT("태그 없음(L_Tower 의 PlayerStart)"), FGrimSpawnMath::ParseRoomNumber(NAME_None, Prefix, Number));

	// 고르기: 빈 방 중 번호가 작은 방, 차 있는 방은 뒤로
	using GrimSpawnTestsLocal::ChosenNumber;
	const TArray<FGrimTowerRoomStart> Rooms = GrimSpawnTestsLocal::MakeRooms();
	const float Radius = 400.f;
	const auto At = [&Rooms](int32 RoomNumber, float Offset = 0.f)
	{
		return Rooms.FindByPredicate([RoomNumber](const FGrimTowerRoomStart& Room) { return Room.Number == RoomNumber; })->Location + FVector(Offset, 0.f, 0.f);
	};
	TestEqual(TEXT("혼자 = 1번(내 방)"), ChosenNumber(Rooms, {}, Radius), 1);
	TestEqual(TEXT("1번에 누가 있으면 2번"), ChosenNumber(Rooms, { At(1, 100.f) }, Radius), 2);
	TestEqual(TEXT("1 · 2번이 차면 3번"), ChosenNumber(Rooms, { At(1), At(2) }, Radius), 3);
	TestEqual(TEXT("반경 밖(홀로 내려간 사람)은 세지 않는다"), ChosenNumber(Rooms, { At(1, 450.f) + FVector(0.f, 0.f, -1500.f) }, Radius), 1);
	TArray<FVector> Crowd = { At(1), At(1, 50.f) };
	for (int32 Room = 2; Room <= 8; ++Room)
	{
		Crowd.Add(At(Room));
	}
	TestEqual(TEXT("모든 방이 찼으면 가장 덜 붐비는 방 중 번호가 작은 것"), ChosenNumber(Rooms, Crowd, Radius), 2);
	TestEqual(TEXT("방이 없으면 INDEX_NONE"), FGrimSpawnMath::ChooseTowerRoom({}, {}, Radius), static_cast<int32>(INDEX_NONE));

	// 설정 기본값
	const UGrimSpawnSettings* Settings = UGrimSpawnSettings::Get();
	TestEqual(TEXT("태그 앞부분"), Settings->TowerRoomTagPrefix, FString(TEXT("TowerRoom")));
	TestTrue(TEXT("차 있다고 보는 반경 > 0"), Settings->OccupiedRadius > 0.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimSpawnGameModeTest, "Grimoire.Core.Spawn.GameMode", GrimSpawnTestsLocal::WorldFlags)
bool FGrimSpawnGameModeTest::RunTest(const FString& Parameters)
{
	UWorld* World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimSpawnTestWorld"));
	FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
	Context.SetCurrentWorld(World);
	World->InitializeActorsForPlay(FURL());
	World->BeginPlay();
	World->GetWorldSettings()->NotifyBeginPlay();

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AGrimGameMode* GameMode = World->SpawnActor<AGrimGameMode>(Params);
	TestNotNull(TEXT("게임 모드"), GameMode);

	// 1) 탑 방이 없는 맵(L_Tower) — 이름 없는 PlayerStart 하나 → 엔진 기본이 그것을 고른다
	APlayerStart* Plain = World->SpawnActor<APlayerStart>(FVector(0.f, 0.f, 200.f), FRotator::ZeroRotator, Params);
	if (GameMode && Plain)
	{
		TestTrue(TEXT("탑 방이 없으면 엔진 기본(그 PlayerStart)"), GameMode->ChoosePlayerStart(nullptr) == Plain);
	}

	// 2) 탑 방이 있으면 이름 없는 것은 무시하고 1번(내 방)
	APlayerStart* Room2 = World->SpawnActor<APlayerStart>(FVector(5000.f, 0.f, 1500.f), FRotator::ZeroRotator, Params);
	APlayerStart* Room1 = World->SpawnActor<APlayerStart>(FVector(6000.f, 0.f, 1500.f), FRotator::ZeroRotator, Params);
	if (GameMode && Room1 && Room2)
	{
		Room2->PlayerStartTag = TEXT("TowerRoom2");
		Room1->PlayerStartTag = TEXT("TowerRoom1");
		TestTrue(TEXT("탑 방이 있으면 TowerRoom1"), GameMode->ChoosePlayerStart(nullptr) == Room1);
	}

	World->EndPlay(EEndPlayReason::Quit);
	GEngine->DestroyWorldContext(World);
	World->DestroyWorld(false);
	return true;
}

#endif
