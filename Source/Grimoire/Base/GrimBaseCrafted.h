#pragma once

#include "CoreMinimal.h"
#include "Base/GrimBaseStations.h"
#include "Items/GrimCauldron.h"
#include "Items/GrimCookingPot.h"
#include "GrimBaseCrafted.generated.h"

class UGrimStructureComponent;

/**
 * 지은 냄비(Q337 「거점 기능 도구 — 아궁이 등」) — 튜토리얼 냄비(AGrimCookingPot)에 내구도(구조)를 붙였다.
 * 모닥불 곁(PotHeatRadius 1.5 m 안)에 놓으면 그 불로 끓는다. 세이브: 냄비(CookingPot.<이름> — 내용물 · 진행) + 구조, 스폰 액터로 다시 스폰.
 */
UCLASS()
class GRIMOIRE_API AGrimBaseCookingPot : public AGrimCookingPot
{
	GENERATED_BODY()

public:
	AGrimBaseCookingPot();

protected:
	UPROPERTY(VisibleAnywhere, Category = "Components")
	TObjectPtr<UGrimStructureComponent> Structure;
};

/** 지은 연금 솥(Q337) — 튜토리얼 솥(AGrimCauldron — 물 · 불)에 내구도를 붙였다. 세이브: 솥(Cauldron.<이름>) + 구조. */
UCLASS()
class GRIMOIRE_API AGrimBaseCauldron : public AGrimCauldron
{
	GENERATED_BODY()

public:
	AGrimBaseCauldron();

protected:
	UPROPERTY(VisibleAnywhere, Category = "Components")
	TObjectPtr<UGrimStructureComponent> Structure;
};

/**
 * 하우징 꾸밈(Q337 — 뿔 촛대 · 켈피 갈기 깔개 · 비늘 풍경 …): 놓아 두기만 하는 시설. 모양은 표(BuildPieces.csv)의 Extent 상자 · Color(회색 상자 단계 — 메시는 뒤).
 * F 로 열 탭이 없다. 세이브: 구조(Structure.<이름>)만 — 스폰 액터로 다시 스폰.
 */
UCLASS()
class GRIMOIRE_API AGrimBaseDecor : public AGrimStationBase
{
	GENERATED_BODY()

public:
	AGrimBaseDecor();

	virtual bool CanInteract(const APawn* Pawn) const override { return false; }
	virtual void InteractLocal(UGrimBuilderComponent* Builder) override {}

protected:
	virtual void BeginPlay() override;
	virtual const TCHAR* GetSavePrefix() const override { return TEXT("Decor"); }
};
