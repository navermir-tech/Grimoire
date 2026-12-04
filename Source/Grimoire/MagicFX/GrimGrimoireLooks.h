#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "GrimGrimoireLooks.generated.h"

class UStaticMesh;

/**
 * Grimoires.csv — 출신마다 같은 그리모리(docs/spec/customization 「그리모리」) 하나. 행 이름 = 출신.
 * 닫힌 책과 걸이는 원점(걸이 고리)이 같아 같은 자리에 놓인다. 책이 왼손 위에 떠 있으면 허리에는 걸이만 남는다.
 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimGrimoireLookRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grimoire")
	FString DisplayName;

	/** 왼손 위에 떠 있는 펼친 책(+X 책 위쪽 · +Y 오른쪽 면 · +Z 펼친 면) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grimoire")
	TSoftObjectPtr<UStaticMesh> OpenMesh;

	/** 허리에 맨 닫힌 책(표지 +Y · 책등 −X · 위 +Z) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grimoire")
	TSoftObjectPtr<UStaticMesh> ClosedMesh;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grimoire")
	TSoftObjectPtr<UStaticMesh> HangerMesh;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grimoire")
	FName Bone = TEXT("pelvis");

	/** 마네킹 기준 자세에서 그 뼈로부터의 걸이 고리 자리(메시 공간 cm — Z 위, Y 앞, −X 가 자기 오른쪽). 견습생은 오른쪽에 주머니가 있어 왼쪽이다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grimoire")
	FVector Offset = FVector::ZeroVector;

	/** 체형 B 의 걸이 고리 자리 — 허리가 좁다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grimoire")
	FVector OffsetB = FVector::ZeroVector;

	/** 메시 공간 회전 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grimoire")
	FRotator Rotation = FRotator::ZeroRotator;
};

/** 그리모리 생김새 표(UGrimMagicFXSettings::GrimoiresCSV)를 한 번 읽어 둔다. */
namespace GrimGrimoireLooks
{
	GRIMOIRE_API const TMap<FName, FGrimGrimoireLookRow>& GetAll();

	/** 없으면 nullptr(오류 로그는 표를 읽을 때) */
	GRIMOIRE_API const FGrimGrimoireLookRow* Find(FName Origin);

	/** 표를 새로 읽는다. 문제는 OutProblems 에 */
	GRIMOIRE_API TMap<FName, FGrimGrimoireLookRow> Parse(const FString& CSV, TArray<FString>& OutProblems);
}
