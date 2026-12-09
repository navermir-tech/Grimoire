#pragma once

#include "CoreMinimal.h"

class ULevel;
class UWorld;

// 레벨 단위 복제 규칙(docs/systems/performance.md 규칙 18-1).
// 쿡된 월드 파티션 셀 레벨마다 WorldSettings 가 하나씩 있고, 엔진은 레벨을 붙일 때(ULevel::SortActorList) 그것을 무조건 서버 복제 목록에 넣는다.
// 에디터는 셀을 실행 중에 만들며 복제를 끄지만(FWorldPartitionLevelHelper::CreateEmptyLevelForRuntimeCell — bReplicates · RemoteRole 둘 다),
// 쿡 패키지는 bReplicates=false 만 저장되고 RemoteRole 은 Transient 라 읽을 때 생성자 값(SimulatedProxy)으로 남는다. 넷 드라이버는 RemoteRole 만 보므로
// 셀마다 「늘 관련(bAlwaysRelevant)」 복제 액터가 된다 — 2026-12-09 패키지 4인에서 복제 객체 298 중 144.
// 서버는 영속 레벨이 아닌 레벨의 WorldSettings 를 복제하지 않는다. 클라이언트는 같은 셀 패키지를 스스로 읽으므로 받을 것이 없다.
namespace GrimNetLevelPolicy
{
	// 끄는 대상인가 — 영속 레벨이 아닌 레벨(월드 파티션 셀 · 스트리밍 서브 레벨)의 WorldSettings
	GRIMOIRE_API bool IsSubLevelWorldSettings(const UWorld* World, const ULevel* Level);

	// 그 레벨의 WorldSettings 복제를 끈다(서버 · 권한 있을 때만). 끈 것이 있으면 true
	GRIMOIRE_API bool StopSubLevelWorldSettingsReplication(UWorld* World, ULevel* Level);

	// Grim.Net.SubLevelWorldSettings (1 = 끔, 기본 · 0 = 엔진 그대로) — 전후 측정용. 맵을 읽기 전에 -dpcvars= 로 준다
	GRIMOIRE_API bool IsEnabled();

	// 레벨 붙음 알림을 몇 번 받았고 어떻게 했나 — Grim.Perf.Net 의 GrimPerfNetWS 줄이 찍는다
	struct FStats
	{
		int32 Calls = 0;        // LevelAddedToWorld 를 받은 수
		int32 Skipped = 0;      // 꺼짐 · 게임 월드 아님 · 클라이언트
		int32 NotSubLevel = 0;  // 영속 레벨이거나 WorldSettings 없음
		int32 AlreadyOff = 0;   // 이미 복제 안 함
		int32 NoAuthority = 0;
		int32 Stopped = 0;
	};
	GRIMOIRE_API const FStats& GetStats();
}
