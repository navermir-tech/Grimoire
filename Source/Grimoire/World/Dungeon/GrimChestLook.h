#pragma once

#include "CoreMinimal.h"

class AActor;
class UStaticMesh;
class UStaticMeshComponent;
class USceneComponent;

/**
 * 보상 상자의 생김새(던전 상자 AGrimChest · 수호자의 상자 AGrimBossChest 가 함께 쓴다) — docs/systems/dungeon.md 「상자 · 문 생김새」.
 * 몸통 = 프로젝트의 나무 상자 메시(PackNanite SM_WoodenCrate)를 상자 비율로, 뚜껑 = 같은 메시를 납작하게. 뚜껑은 뒤 모서리 경첩(LidHinge)에 달려
 * 경첩의 피치만 돌리면 열린다. 쇠 띠 · 자물쇠는 엔진 큐브 + 우리 환경 재질(MI_GrimEnv_Iron · Brass · Gilt), 충돌은 몸통만.
 * 원점 = 상자 밑면 가운데, 앞 = +X. 생성자에서만 부른다(CreateDefaultSubobject).
 */
struct GRIMOIRE_API FGrimChestLook
{
	/** 몸통 깊이(X) · 너비(Y) · 높이(Z), cm */
	FVector BodySize = FVector(60.0, 100.0, 45.0);
	/** 뚜껑 두께 cm */
	double LidHeight = 14.0;
	/** 수호자의 상자: 금빛 자물쇠 · 모서리 */
	bool bGuardian = false;

	struct FParts
	{
		UStaticMeshComponent* Box = nullptr;
		USceneComponent* LidHinge = nullptr;
		UStaticMeshComponent* Lid = nullptr;
	};

	/** 루트 밑에 몸통 · 경첩 · 뚜껑 · 띠 · 자물쇠를 만든다 */
	FParts Build(AActor* Owner, USceneComponent* Root) const;

	/** 열림 각(경첩 피치, 도) */
	static constexpr double OpenPitch = 80.0;

	/**
	 * 맵에 놓인 상자는 예전(뚜껑이 루트에 달림)에 저장된 붙임을 그대로 읽는다 — 뚜껑을 경첩에 다시 달고 자리를 클래스 기본값으로.
	 * PostInitializeComponents · OnConstruction 에서 부른다(스폰한 상자는 할 일이 없다)
	 */
	static void RepairLid(UStaticMeshComponent* Lid, USceneComponent* LidHinge);

	/** 메시 바운드(피벗이 어디든)가 Center 를 가운데로 Size 크기가 되게 놓는다 */
	static void FitMesh(UStaticMeshComponent* Component, const FVector& Center, const FVector& Size);
};
