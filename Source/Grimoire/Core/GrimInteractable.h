#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "UObject/Interface.h"
#include "GrimInteractable.generated.h"

class APawn;

/** F 로 할 수 있는 일 하나(우선순위 높은 것 중 가장 가까운 것 고르기 · 안내 글). */
struct FGrimInteractionOffer
{
	/** 폰에서 대상 자리까지 거리(cm) — 같은 우선순위끼리는 작을수록 먼저 */
	float Distance = TNumericLimits<float>::Max();

	/** 클수록 먼저(거리보다 앞선다). 세계 물건(상자 · 문 · 채집물 · 소품)은 0,
	 *  따라다니는 동행(젬냥 쓰다듬기)은 설정값(UGrimCompanionSettings::PetInteractPriority, 기본 -1)이라
	 *  세계 물건이 닿는 거리 안에 있으면 양보한다(12-10: 받침 상자 앞에서 F 가 젬냥을 쓰다듬음) */
	int32 Priority = 0;

	/** 화면 안내(예: 「책장 줍기」). 키 이름은 부르는 쪽이 붙인다 */
	FText Prompt;

	/** 대상 안의 무엇(셀 관리자의 점 번호 등). 서버가 다시 검사한다 */
	int32 Token = INDEX_NONE;
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class UGrimInteractable : public UInterface
{
	GENERATED_BODY()
};

/**
 * F(상호작용 키)로 다룰 수 있는 사물 — 아이템 픽업 · 냄비 밖의 것(꾸밈 소품 · 채집 셀 관리자 · 책장).
 * 가방 위젯(UGrimInventoryWidget)이 픽업 · 냄비가 없을 때 UGrimInteractableSubsystem::FindBest 로 고르고,
 * UGrimInventoryComponent::Server_Interact 가 서버에서 Interact 를 부른다(서버가 거리를 다시 잰다).
 */
class GRIMOIRE_API IGrimInteractable
{
	GENERATED_BODY()

public:
	/** 이 폰이 지금 할 수 있는 일이 있으면 true 와 내용. 클라이언트 · 서버 모두에서 불린다(복제된 상태만 읽는다) */
	virtual bool GetInteractionOffer(const APawn* Pawn, FGrimInteractionOffer& OutOffer) const = 0;

	/** 서버: 한다. Token = 그 제안의 Token. 했으면 true */
	virtual bool Interact(APawn* Pawn, int32 Token) = 0;
};

/**
 * F 대상 목록(월드 서브시스템). 대상은 BeginPlay 에서 등록하고 EndPlay 에서 뺀다.
 * 오버랩 대신 목록을 훑는다 — 셀 관리자처럼 충돌 없이 넓은 범위를 맡는 대상도 받기 위해서다(대상 수는 수십).
 */
UCLASS()
class GRIMOIRE_API UGrimInteractableSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	void Register(UObject* Interactable);
	void Unregister(UObject* Interactable);

	/** 이 폰이 할 수 있는 일 중 우선순위가 가장 높고, 그중 가장 가까운 것. 없으면 nullptr.
	 *  고르기는 부르는 기기(클라이언트)에서 하고, 서버는 고른 대상의 Interact 가 자기 제안을 다시 검사한다 */
	UObject* FindBest(const APawn* Pawn, FGrimInteractionOffer& OutOffer) const;

	/** Candidate 가 Best 보다 먼저인가 — 우선순위가 크면 먼저, 같으면 가까운 쪽(FindBest 의 규칙, 시험용으로 드러냄) */
	static bool IsPreferred(const FGrimInteractionOffer& Candidate, const FGrimInteractionOffer& Best);

	int32 Num() const { return Interactables.Num(); }

private:
	UPROPERTY(Transient)
	TArray<TWeakObjectPtr<UObject>> Interactables;
};
