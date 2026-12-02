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

	// 부활 방(Q242): 후보 방 가운데 고르게 무작위 — 같은 씨앗이면 같은 방, 여러 번이면 모든 방이 나온다
	{
		FRandomStream Random(1234);
		TSet<int32> Seen;
		for (int32 Try = 0; Try < 400; ++Try)
		{
			const int32 Index = FGrimSpawnMath::ChooseRespawnRoom(Rooms, {}, Random);
			if (Index != INDEX_NONE)
			{
				Seen.Add(Rooms[Index].Number);
			}
		}
		TestEqual(TEXT("부활: 400번이면 여덟 방이 다 나온다(첫 방에 몰리지 않는다)"), Seen.Num(), 8);
		Seen.Reset();
		for (int32 Try = 0; Try < 200; ++Try)
		{
			Seen.Add(Rooms[FGrimSpawnMath::ChooseRespawnRoom(Rooms, { 3, 5 }, Random)].Number);
		}
		TestTrue(TEXT("부활: 후보 번호(3 · 5)만"), Seen.Num() == 2 && Seen.Contains(3) && Seen.Contains(5));
		TestEqual(TEXT("부활: 후보 번호가 맵에 없으면 INDEX_NONE"), FGrimSpawnMath::ChooseRespawnRoom(Rooms, { 42 }, Random), static_cast<int32>(INDEX_NONE));
		TestEqual(TEXT("부활: 방이 없으면 INDEX_NONE"), FGrimSpawnMath::ChooseRespawnRoom({}, {}, Random), static_cast<int32>(INDEX_NONE));
		FRandomStream A(77);
		FRandomStream B(77);
		TestEqual(TEXT("부활: 같은 씨앗이면 같은 방"), FGrimSpawnMath::ChooseRespawnRoom(Rooms, {}, A), FGrimSpawnMath::ChooseRespawnRoom(Rooms, {}, B));

		// 처음 깬 기숙사 안에서(마법탑 리디자인 — 1 ~ 4 · 5 ~ 8)
		TestEqual(TEXT("무리: 1 → 0"), FGrimSpawnMath::RoomGroup(1, 4), 0);
		TestEqual(TEXT("무리: 4 → 0"), FGrimSpawnMath::RoomGroup(4, 4), 0);
		TestEqual(TEXT("무리: 5 → 1"), FGrimSpawnMath::RoomGroup(5, 4), 1);
		TestEqual(TEXT("무리: 번호 모름"), FGrimSpawnMath::RoomGroup(0, 4), static_cast<int32>(INDEX_NONE));
		TestEqual(TEXT("무리: 묶지 않음"), FGrimSpawnMath::RoomGroup(3, 0), static_cast<int32>(INDEX_NONE));
		TSet<int32> SeenA, SeenB, SeenAll;
		for (int32 Try = 0; Try < 200; ++Try)
		{
			SeenA.Add(Rooms[FGrimSpawnMath::ChooseRespawnRoomInGroup(Rooms, {}, 2, 4, Random)].Number);
			SeenB.Add(Rooms[FGrimSpawnMath::ChooseRespawnRoomInGroup(Rooms, {}, 7, 4, Random)].Number);
			SeenAll.Add(Rooms[FGrimSpawnMath::ChooseRespawnRoomInGroup(Rooms, {}, 0, 4, Random)].Number);
		}
		TestTrue(TEXT("기숙사 1(2 번에서 깸) → 1 ~ 4 만, 넷 다"), SeenA.Num() == 4 && SeenA.Contains(1) && SeenA.Contains(4) && !SeenA.Contains(5));
		TestTrue(TEXT("기숙사 2(7 번에서 깸) → 5 ~ 8 만, 넷 다"), SeenB.Num() == 4 && SeenB.Contains(5) && SeenB.Contains(8) && !SeenB.Contains(4));
		TestEqual(TEXT("처음 깬 방을 모르면 여덟 다"), SeenAll.Num(), 8);
		TestEqual(TEXT("무리에 후보가 없으면(후보 3 · 5, 7 번에서 깸) 후보 가운데"), Rooms[FGrimSpawnMath::ChooseRespawnRoomInGroup(Rooms, { 3 }, 7, 4, Random)].Number, 3);
	}

	// 설정 기본값
	const UGrimSpawnSettings* Settings = UGrimSpawnSettings::Get();
	TestTrue(TEXT("ini: 침대 없이 죽으면 무작위 방(Q242)"), Settings->bRandomRespawnRoom);
	TestEqual(TEXT("태그 앞부분(마법탑 리디자인 기숙사 침대)"), Settings->TowerRoomTagPrefix, FString(TEXT("TowerDorm")));
	TestEqual(TEXT("부활 무리 = 기숙사 침대 넷"), Settings->RespawnGroupSize, 4);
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
		const FString& Prefix = UGrimSpawnSettings::Get()->TowerRoomTagPrefix;      // 설정의 접두(지금 TowerDorm)
		Room2->PlayerStartTag = FName(Prefix + TEXT("2"));
		Room1->PlayerStartTag = FName(Prefix + TEXT("1"));
		TestTrue(TEXT("탑 방이 있으면 TowerRoom1"), GameMode->ChoosePlayerStart(nullptr) == Room1);

		// 3) 부활(Q242): 탑 방 둘 가운데 무작위 — 이름 없는 PlayerStart 는 고르지 않고, 여러 번이면 두 방이 다 나온다
		TSet<AActor*> Seen;
		for (int32 Try = 0; Try < 64; ++Try)
		{
			Seen.Add(GameMode->ChooseRespawnStart(nullptr));
		}
		TestTrue(TEXT("부활: 탑 방 둘 다 나오고 이름 없는 것은 안 나온다"), Seen.Num() == 2 && Seen.Contains(Room1) && Seen.Contains(Room2));
	}

	World->EndPlay(EEndPlayReason::Quit);
	GEngine->DestroyWorldContext(World);
	World->DestroyWorld(false);
	return true;
}

#endif
