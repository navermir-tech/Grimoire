#include "Core/GrimNetLevelPolicy.h"

#include "Engine/Level.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/IConsoleManager.h"
#include "Misc/DelayedAutoRegister.h"

DEFINE_LOG_CATEGORY_STATIC(LogGrimNetLevel, Log, All);

namespace
{
	TAutoConsoleVariable<bool> CVarSubLevelWorldSettings(
		TEXT("Grim.Net.SubLevelWorldSettings"), true,
		TEXT("서버가 영속 레벨이 아닌 레벨(월드 파티션 셀)의 WorldSettings 를 복제하지 않는다. 0 = 엔진 그대로(쿡 패키지에서 셀마다 늘 관련 복제 액터 하나)"));

	void OnLevelAddedToWorld(ULevel* Level, UWorld* World)
	{
		if (!GrimNetLevelPolicy::IsEnabled() || !World || !World->IsGameWorld() || World->GetNetMode() == NM_Client)
		{
			return;
		}
		GrimNetLevelPolicy::StopSubLevelWorldSettingsReplication(World, Level);
	}

	// 엔진이 뜬 뒤 한 번 — 레벨이 월드에 붙을 때마다(셀 스트리밍 포함) 부른다. 같은 프레임의 넷 틱보다 먼저라 채널이 열리지 않는다
	FDelayedAutoRegisterHelper GRegisterLevelHook(EDelayedRegisterRunPhase::EndOfEngineInit, []()
	{
		FWorldDelegates::LevelAddedToWorld.AddStatic(&OnLevelAddedToWorld);
	});
}

bool GrimNetLevelPolicy::IsEnabled()
{
	return CVarSubLevelWorldSettings.GetValueOnGameThread();
}

bool GrimNetLevelPolicy::IsSubLevelWorldSettings(const UWorld* World, const ULevel* Level)
{
	return World && Level && Level != World->PersistentLevel && Level->GetWorldSettings(false) != nullptr
		&& Level->GetWorldSettings(false) != World->PersistentLevel->GetWorldSettings(false);
}

bool GrimNetLevelPolicy::StopSubLevelWorldSettingsReplication(UWorld* World, ULevel* Level)
{
	if (!IsSubLevelWorldSettings(World, Level))
	{
		return false;
	}
	AWorldSettings* Settings = Level->GetWorldSettings(false);
	if (!Settings->GetIsReplicated() && Settings->GetRemoteRole() == ROLE_None)
	{
		return false;
	}
	if (!Settings->HasAuthority())
	{
		return false;
	}
	// RemoteRole 이 ROLE_None 이 되면 넷 드라이버가 다음 복제 고려 때 목록에서 뺀다(UNetDriver::ServerReplicateActors_BuildConsiderList)
	Settings->SetReplicates(false);
	UE_LOG(LogGrimNetLevel, Verbose, TEXT("셀 WorldSettings 복제 끔: %s"), *GetPathNameSafe(Settings));
	return true;
}
