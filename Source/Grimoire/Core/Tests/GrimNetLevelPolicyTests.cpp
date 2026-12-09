#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// 셀 레벨 WorldSettings 복제 끄기(docs/systems/performance.md 규칙 18-1). 영속 레벨 것은 그대로, 다른 레벨 것만 끈다
#include "Core/GrimNetLevelPolicy.h"
#include "Engine/Engine.h"
#include "Engine/Level.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"

namespace GrimNetLevelPolicyTestsLocal // 유니티 빌드에서 다른 테스트 파일과 이름이 부딪히지 않게
{
	constexpr EAutomationTestFlags WorldFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimNetSubLevelWorldSettingsTest, "Grimoire.Net.SubLevelWorldSettings", GrimNetLevelPolicyTestsLocal::WorldFlags)
bool FGrimNetSubLevelWorldSettingsTest::RunTest(const FString& Parameters)
{
	// 게임 월드 = 영속 레벨, 따로 만든 월드의 영속 레벨 = 셀 레벨 대역(쿡된 셀도 자기 월드 · 레벨 · WorldSettings 를 가진다)
	UWorld* World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimNetLevelPolicyTestWorld"));
	UWorld* CellWorld = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimNetLevelPolicyTestCell"));
	if (!TestNotNull(TEXT("월드"), World) || !TestNotNull(TEXT("셀 월드"), CellWorld))
	{
		return false;
	}
	AWorldSettings* MainSettings = World->PersistentLevel->GetWorldSettings(false);
	AWorldSettings* CellSettings = CellWorld->PersistentLevel->GetWorldSettings(false);
	if (!TestNotNull(TEXT("셀 WorldSettings"), CellSettings))
	{
		return false;
	}
	// 쿡된 셀을 읽은 상태: 저장된 bReplicates=false, RemoteRole 은 Transient 라 생성자 값 SimulatedProxy 그대로(넷 드라이버는 RemoteRole 만 본다)
	if (FBoolProperty* ReplicatesProp = FindFProperty<FBoolProperty>(AActor::StaticClass(), TEXT("bReplicates")))
	{
		ReplicatesProp->SetPropertyValue_InContainer(CellSettings, false);
	}
	TestFalse(TEXT("쿡된 셀 흉내: bReplicates 꺼짐"), CellSettings->GetIsReplicated());
	TestNotEqual(TEXT("쿡된 셀 흉내: RemoteRole 은 그대로 SimulatedProxy — 이것이 복제 목록에 남는 까닭"), CellSettings->GetRemoteRole(), ROLE_None);

	TestFalse(TEXT("영속 레벨은 대상이 아니다"), GrimNetLevelPolicy::IsSubLevelWorldSettings(World, World->PersistentLevel));
	TestFalse(TEXT("영속 레벨 WorldSettings 는 그대로"), GrimNetLevelPolicy::StopSubLevelWorldSettingsReplication(World, World->PersistentLevel));
	TestTrue(TEXT("영속 레벨 WorldSettings 는 여전히 복제"), MainSettings && MainSettings->GetIsReplicated());

	TestTrue(TEXT("다른 레벨은 대상"), GrimNetLevelPolicy::IsSubLevelWorldSettings(World, CellWorld->PersistentLevel));
	TestTrue(TEXT("셀 WorldSettings 복제를 끈다"), GrimNetLevelPolicy::StopSubLevelWorldSettingsReplication(World, CellWorld->PersistentLevel));
	TestFalse(TEXT("셀 WorldSettings 는 복제 안 함"), CellSettings->GetIsReplicated());
	TestEqual(TEXT("셀 WorldSettings RemoteRole 은 None(넷 드라이버가 목록에서 뺀다)"), CellSettings->GetRemoteRole(), ROLE_None);
	TestFalse(TEXT("두 번째는 할 일 없음"), GrimNetLevelPolicy::StopSubLevelWorldSettingsReplication(World, CellWorld->PersistentLevel));
	TestTrue(TEXT("기본은 켬"), GrimNetLevelPolicy::IsEnabled());

	CellWorld->DestroyWorld(false);
	World->DestroyWorld(false);
	return true;
}

#endif
