#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "GrimDungeonSettings.generated.h"

/** 던전을 띄우는 자리 (docs/systems/dungeon 「띄우는 자리」). */
UENUM()
enum class EGrimDungeonPlace : uint8
{
	/** 「가」 바깥 땅에서 옆으로 아주 멀리 */
	Far,
	/** 「나」 입구 바로 아래 */
	Below
};

/** 던전 설정. 정본은 Config/DefaultGame.ini 의 [/Script/Grimoire.GrimDungeonSettings]. */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Dungeon"))
class GRIMOIRE_API UGrimDungeonSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	virtual FName GetCategoryName() const override { return TEXT("Grimoire"); }

	/** 던전 레벨(World Partition 이 아닌 레벨). 글자로만 가리키므로 쿡 맵 목록에 있어야 패키지에 들어간다 */
	UPROPERTY(Config, EditAnywhere, Category = "Dungeon", meta = (AllowedClasses = "/Script/Engine.World"))
	FSoftObjectPath Level = FSoftObjectPath(TEXT("/Game/Grimoire/Maps/L_DungeonTest.L_DungeonTest"));

	UPROPERTY(Config, EditAnywhere, Category = "Dungeon")
	EGrimDungeonPlace Place = EGrimDungeonPlace::Below;

	/** 입구(월드 cm). 0 이면 이름이 가장 앞선 PlayerStart */
	UPROPERTY(Config, EditAnywhere, Category = "Dungeon")
	FVector Entrance = FVector::ZeroVector;

	/** 「가」: 입구에서 X 로 이만큼(cm). 100 km = 1e7 */
	UPROPERTY(Config, EditAnywhere, Category = "Dungeon", meta = (ClampMin = "1000000"))
	double FarDistance = 10000000.0;

	/** 「나」: 입구에서 아래로 이만큼(cm). 맵의 낙하 사망 높이(KillZ)보다 얕아야 한다 */
	UPROPERTY(Config, EditAnywhere, Category = "Dungeon", meta = (ClampMin = "50000"))
	double BelowDistance = 200000.0;

	/** 모두 나간 뒤 이만큼 지나면 내린다(초) */
	UPROPERTY(Config, EditAnywhere, Category = "Dungeon", meta = (ClampMin = "0"))
	float UnloadDelaySeconds = 30.f;
};
