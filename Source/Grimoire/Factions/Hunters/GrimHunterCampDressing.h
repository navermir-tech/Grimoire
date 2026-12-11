#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "GameFramework/Actor.h"
#include "GrimHunterCampDressing.generated.h"

/** 꾸밈 한 조각의 종류 */
UENUM(BlueprintType)
enum class EGrimHunterCampDressingKind : uint8
{
	/** 스태틱 메시(천막 · 상자 · 장작 · 침낭). Height = 바운드 높이(cm, 0 = 원래 크기), bBlock = 사람을 막음 */
	Mesh,
	/** 나이아가라(연기). Value = 크기 배수(0 = 1). 불꽃은 쓰지 않는다 — 팩 NS_Fire 는 그려지지 않을 때가 있다(아래 Flame) */
	Fx,
	/** 포인트 라이트(불빛, 그림자 없음). Value = 세기(cd), Height = 닿는 반경(cm), Far = 끄는 거리(cm) */
	Light,
	/** 불꽃 — 양초 · 모닥불(GrimElementalObject)과 같은 판 한 장 + M_Grim_Flame(Asset). Height = 불꽃 높이(cm), Value = 폭(cm, 20 이상이면 모닥불 꼴).
	 *  Offset.Z = 불꽃 가운데 높이. 재질이 노출을 되돌려 낮 · 밤 같은 밝기로 보인다 */
	Flame,
};

/**
 * 야영지 꾸밈 한 조각(M6 갈래 Q — docs/systems/hunters#camps). Content/Grimoire/Data/HunterCampDressing.csv 한 줄.
 * 길에서 「저기 야영지가 있다」를 자연 단서(모닥불 빛 · 연기 · 천막)로 알게 한다 — 표지판 · 화살표는 두지 않는다(메인 12-11).
 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimHunterCampDressingRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dressing")
	FString Note;

	/** 이 크기의 야영지에만(Small · Medium · Large, HunterCamps.csv 의 Size). Any = 모두. 야영지 이름(HunterCamps.csv 의 Name)을 적으면 그 야영지에만 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dressing")
	FName Size;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dressing")
	EGrimHunterCampDressingKind Kind = EGrimHunterCampDressingKind::Mesh;

	/** 에셋 경로(메시 · 나이아가라). 빛은 비움 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dressing")
	FSoftObjectPath Asset;

	/** 야영지 가운데에서의 자리(cm, X = 야영지 Yaw 앞쪽). Z 는 그 자리 땅에서 위로 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dressing")
	FVector Offset = FVector::ZeroVector;

	/** 야영지 Yaw 에 더하는 돌림(도) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dressing")
	float Yaw = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dressing")
	float Height = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dressing")
	float Value = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dressing")
	bool bBlock = false;

	/** 빛을 끄는 거리(cm, 0 = 끄지 않음 — 꾸밈 자체는 300 m 에서 걷는다). 횃대 같은 작은 불빛은 3000(성능 규칙 23 — 모닥불 · 양초 빛은 30 m) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dressing")
	float Far = 0.f;
};

namespace GrimHunterCampDressingMath
{
	/** 표를 읽는다(줄 이름 순서) */
	GRIMOIRE_API bool LoadFromCSV(const FString& CSV, TArray<FGrimHunterCampDressingRow>& Out, TArray<FString>& OutProblems);

	/** 이 야영지(크기 · 이름)에 놓을 줄인가 */
	GRIMOIRE_API bool Applies(const FGrimHunterCampDressingRow& Row, FName CampSize, FName CampId = NAME_None);
}

/**
 * 야영지 꾸밈(M6 갈래 Q). 각 컴퓨터가 자기 화면의 사람 거리로 띄우고 걷는다 — 복제하지 않는다(사냥꾼 수와 무관한 겉모습이라).
 * 조각마다 그 자리 땅을 찾아(FindGround) 앉힌다. 메시는 바운드 밑면을 땅에.
 */
UCLASS(NotPlaceable, Transient)
class GRIMOIRE_API AGrimHunterCampDressing : public AActor
{
	GENERATED_BODY()

public:
	AGrimHunterCampDressing();

	/** 이 컴퓨터에만 띄운다. FindGround(어림 자리, 땅) — 못 찾으면 어림 자리 높이 그대로 */
	static AGrimHunterCampDressing* SpawnLocal(UWorld* World, FName CampId, FName CampSize, const FVector& Ground, float CampYaw,
		const TArray<FGrimHunterCampDressingRow>& Rows, TFunctionRef<bool(const FVector&, FVector&)> FindGround);

	/** 놓은 조각 수(메시 · 나이아가라 · 빛) */
	int32 CountPieces() const { return Pieces; }

private:
	int32 Pieces = 0;
};
