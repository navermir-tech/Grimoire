#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "GrimHunterCampTypes.generated.h"

/**
 * 사냥꾼 야영지(M6 갈래 Q — docs/systems/hunters#camps). Content/Grimoire/Data/HunterCamps.csv 한 줄 = 야영지 하나.
 * 크기 · 수는 사용자 답(Q438 · Q441) 그대로 표에 적는다. 서버가 가까운 사람이 있으면 펴고(사냥꾼 스폰) 모두 멀어지면 접는다.
 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimHunterCampRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camp")
	FString Note;

	/** 이 맵에서만 선다(맵 짧은 이름, 예: L_OpenBeta) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camp")
	FString Map;

	/** 표시용 이름(덤프 · 지도) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camp")
	FString DisplayName;

	/** Small · Medium · Large(Q438) — 표의 뜻, 코드는 수를 Hunters 칸에서만 읽는다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camp")
	FName Size;

	/** 가운데(월드 cm). Z 는 땅 근처 어림 — 사냥꾼은 그 자리에서 땅을 찾아 선다. 퀘스트 표지(위치 목표)도 이 자리 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camp")
	FVector Center = FVector::ZeroVector;

	/** 사냥꾼이 둘러설 반지름(cm) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camp", meta = (ClampMin = "0"))
	float Radius = 800.f;

	/** 사냥꾼이 바라보는 쪽(바깥을 본다 — 이 값만큼 더 돈다) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camp")
	float Yaw = 0.f;

	/** 사냥꾼 줄 "종류:수|종류:최소-최대" (예: Tracker:2|Butcher:1, Tracker:3-4|Butcher:2). 종류는 Hunters.csv 의 줄 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camp")
	FString Hunters;

	/** 0 이면 설정 CampUnfoldRadius · CampFoldRadius */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camp", meta = (ClampMin = "0"))
	float UnfoldRadius = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camp", meta = (ClampMin = "0"))
	float FoldRadius = 0.f;

	/** 다 잡은 뒤 다시 나올 때까지(게임 날) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camp", meta = (ClampMin = "0"))
	float RespawnDays = 1.f;

	/** 수(최소-최대)와 자리를 굴리는 씨앗 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camp")
	int32 Seed = 0;
};

/** 사냥꾼 줄 하나(종류 · 수 범위) */
struct GRIMOIRE_API FGrimHunterCampMember
{
	FName Kind;
	int32 Min = 1;
	int32 Max = 1;
};

struct GRIMOIRE_API FGrimHunterCampDef
{
	FName Id;
	FGrimHunterCampRow Row;
	TArray<FGrimHunterCampMember> Members;
};

/** 한 번 살핀 결과 */
enum class EGrimHunterCampAction : uint8
{
	None,
	/** 사냥꾼을 세운다 */
	Unfold,
	/** 살아 있는 사냥꾼을 지운다(다음에 다시 펼 때 가득) */
	Fold,
	/** 다 잡혀 비어 있던 것을 다시 나오게 한다(펴지는 것은 사람이 가까이 올 때) */
	Respawn
};

/** 지금 상태(서브시스템이 들고 있다) */
struct GRIMOIRE_API FGrimHunterCampState
{
	bool bUnfolded = false;
	/** 다 잡힌 게임 날(음수 = 안 잡힘) */
	double ClearedAtDays = -1.0;

	bool IsCleared() const { return ClearedAtDays >= 0.0; }
};

/** 야영지 순수 계산 — 액터 · 월드를 모른다(Grimoire.Hunters.Camps) */
namespace GrimHunterCampMath
{
	/** "Tracker:2|Butcher:1-2" → 줄. 못 읽은 조각은 OutProblems 에 남기고 건너뜀. 하나라도 읽었으면 true */
	GRIMOIRE_API bool ParseMembers(const FString& Text, TArray<FGrimHunterCampMember>& Out, TArray<FString>& OutProblems);

	/** 줄마다 최소 ~ 최대에서 수를 굴려 종류 목록으로(대장 먼저 — 표 차례 그대로) */
	GRIMOIRE_API TArray<FName> RollMembers(const TArray<FGrimHunterCampMember>& Members, FRandomStream& Rng);

	/** Index 번째 사냥꾼의 자리(가운데 기준 cm). 고리 위에 고르게 + 반지름의 0.6 ~ 1.0, 첫째(대장)는 가운데 가까이 */
	GRIMOIRE_API FVector2D SpotOffset(int32 Index, int32 Count, float Radius, FRandomStream& Rng);

	/**
	 * 한 번 살핀다. 차례: 다 잡혔고 시간이 됐거나 퀘스트가 원하면 다시 나옴 → 펼친 채 모두 멀면 접음 → 안 잡혔고 접혀 있고 가까우면 폄.
	 * NearestPlayer = 가장 가까운 서 있는 사람까지(cm, 없으면 아주 큰 값). bQuestWants = 이 야영지가 내는 퀘스트 목표를 기다리는 사람이 펴는 거리 안에 있다.
	 */
	GRIMOIRE_API EGrimHunterCampAction Decide(const FGrimHunterCampState& State, double NowDays, float RespawnDays, float NearestPlayer, float UnfoldRadius, float FoldRadius, bool bQuestWants);

	/** 퀘스트 이벤트 이름: <Prefix><이름>(예: HunterCamp.Cleared.EastBank · Hunter.Defeated.Officer) */
	GRIMOIRE_API FName MakeEventName(const FString& Prefix, FName Name);

	/** 표 셋(야영지 · 종류 목록)을 검사. 모르는 종류 · 빈 줄 · 접는 거리 ≤ 펴는 거리 · 맵 없음 → OutProblems */
	GRIMOIRE_API void Validate(const TArray<FGrimHunterCampDef>& Camps, const TFunctionRef<bool(FName)>& IsKnownKind, float DefaultUnfold, float DefaultFold, TArray<FString>& OutProblems);

	/** 표를 CSV 문자열에서 읽는다(테스트 · 로더 공용) */
	GRIMOIRE_API bool LoadFromCSV(const FString& CSV, TArray<FGrimHunterCampDef>& Out, TArray<FString>& OutProblems);
}
