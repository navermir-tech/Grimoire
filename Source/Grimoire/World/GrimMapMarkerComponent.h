#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "World/GrimMapTypes.h"
#include "GrimMapMarkerComponent.generated.h"

/**
 * 「지도 표시」 — 이 컴포넌트를 단 액터는 미니맵 · 큰 지도에 아이콘이 뜬다(docs/systems/map-minimap.md).
 * 마법 생물 · 마법탑 NPC 는 지도 서브시스템이 클래스로 알아보니 달 필요가 없다. 사냥꾼(적) · 침대 · 거점 핵처럼
 * 따로 클래스를 알아보지 않는 것에 단다(블루프린트에서도). 복제하지 않는다 — 액터가 보이는 기기에서 그 기기가 그린다.
 */
UCLASS(ClassGroup = (Grimoire), meta = (BlueprintSpawnableComponent))
class GRIMOIRE_API UGrimMapMarkerComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UGrimMapMarkerComponent();

	/** 무엇으로 보이나(모양 · 색은 UGrimMapSettings::IconStyles) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Map")
	EGrimMapIconKind Kind = EGrimMapIconKind::Enemy;

	/** 큰 지도 이름표(비면 없음) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Map")
	FText Label;

	/** 지금 보일지(꺼 두면 안 보인다) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Map")
	bool bVisibleOnMap = true;

	/** 이 월드에 등록된 표시들(그리는 쪽이 읽는다) */
	static void GetRegistered(const UWorld* World, TArray<UGrimMapMarkerComponent*>& Out);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
};
