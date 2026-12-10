#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "World/Dungeon/GrimDungeonMath.h"
#include "GrimDungeonArena.generated.h"

class AGrimDungeonDoor;
class UBoxComponent;

/**
 * 잠기는 싸움 방(docs/systems/dungeon 「잠기는 싸움 방」). 던전 맵에 놓고 상자(Area)를 방에 맞춘다.
 * 사람이 들어서고 방에 적이 있으면 잠시 뒤(던전 안 사람이 모두 들어오면 바로) LockDoors 를 닫는다.
 * 방의 적(잠글 때 안에 있던 적 + 그 뒤 들어온 적 — 대장이 부른 추적자 포함)이 모두 쓰러지면 LockDoors 와 OpenOnClear 를 연다(그대로 열림).
 * 잠긴 방 안에 서 있는 사람이 없으면(모두 쓰러짐 · 나감) 문을 다시 열고 처음으로 — 밖에 남은 사람이 갇히지 않는다.
 * EnemyTag 를 주면 그 태그를 단 적은 자리와 상관없이 이 방의 적이다(순찰하다 문 밖에 나가 있어도). 잠글 때 방 밖에 있으면 방 안으로 불러들인다.
 * 서버에서만 돈다(문이 복제된다). 잠김 · 남은 적 수만 복제한다(HUD 「잠김 — 남은 적 N」, QA-DGN-059).
 * 잠긴 동안 EnemyTag 를 단 적이 상자 밖에 있으면(잠근 뒤 부른 부하가 벽 너머 등) 그때도 불러들인다.
 */
UCLASS()
class GRIMOIRE_API AGrimDungeonArena : public AActor
{
	GENERATED_BODY()

public:
	AGrimDungeonArena();

	virtual void Tick(float DeltaSeconds) override;

	using EArena = FGrimDungeonMath::EArena;
	EArena GetArenaState() const { return ArenaState; }
	/** 지금 세는 적(잠그기 전에는 방에서 본 적) 중 서 있는 수 */
	int32 NumEnemiesAlive() const;

	/** 서버: 한 번 살핀다(틱이 0.25 초마다 부른다 — 테스트도) */
	void Evaluate(float DeltaSeconds);

	/** 쓰러지지 않은 적인가(사냥꾼 · 길들지 않은 생물) */
	static bool IsLiveEnemy(const AActor* Actor);
	/** 서 있는 사람(플레이어 폰, 쓰러짐 아님)인가 */
	static bool IsStandingPlayer(const AActor* Actor);

	/** 잠그면 닫고 끝나면 여는 드나드는 문 — 문은 bStartOpen 으로 둔다 */
	UPROPERTY(EditAnywhere, Category = "Arena")
	TArray<TObjectPtr<AGrimDungeonDoor>> LockDoors;

	/** 다 쓰러뜨리면 여는 것(원판 · 다리 · 다음 문) — 그대로 열림 */
	UPROPERTY(EditAnywhere, Category = "Arena")
	TArray<TObjectPtr<AGrimDungeonDoor>> OpenOnClear;

	/**
	 * 이 방의 적 태그(예: LockRoom_E1). 비우면 상자 안에서 본 적만 센다(예전대로).
	 * 주면 이 태그를 단 살아 있는 적을 자리와 상관없이 센다 — 사냥꾼은 표지의 셋째 이후 태그를 물려받는다.
	 * 잠글 때 상자 밖에 있는 그 적은 집(표지) 자리로, 집이 방 밖이면 방 가운데로 옮긴다(문이 닫혀 걸어 들어올 수 없다).
	 */
	UPROPERTY(EditAnywhere, Category = "Arena")
	FName EnemyTag;

	/** 상자 안인가 */
	bool IsInside(const FVector& Location) const;
	/** 상자 안(가장자리에서 Margin 안쪽)으로 끌어들인 자리(높이는 그대로 — 상자 높이 밖이면 상자 안으로) */
	FVector ClampInside(const FVector& Location, float Margin) const;

	/** 이 적이 속한 잠기는 싸움 방(적의 태그 중 하나가 방의 EnemyTag) — 없으면 null */
	static AGrimDungeonArena* FindForEnemy(UWorld* World, const AActor* Enemy);

	/** 잠겼나(클라이언트도 — 복제) */
	bool IsLocked() const { return bRepLocked; }
	/** 잠긴 동안 남은 적(클라이언트도 — 복제) */
	int32 GetEnemiesLeft() const { return RepEnemiesLeft; }
	/** 이 자리가 들어 있는 잠긴 방(HUD — 「잠김 — 남은 적 N」). 없으면 null */
	static const AGrimDungeonArena* FindLockedAt(UWorld* World, const FVector& Location);

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, Category = "Arena")
	TObjectPtr<UBoxComponent> Area;

private:
	void SetArenaState(EArena NewState);
	/** 상자 안의 서 있는 사람 · 적 */
	void Scan(int32& OutPlayersInside, TArray<AActor*>& OutEnemiesInside) const;
	static int32 CountPlayersInDungeon(const UWorld* World);
	/** EnemyTag 를 단 살아 있는 적 */
	void FindTagged(TArray<AActor*>& OutTagged) const;
	/** 방 밖의 적을 방 안으로 옮긴다 */
	void CallIn(AActor* Enemy) const;

	EArena ArenaState = EArena::Idle;
	float StepSeconds = 0.f;
	float EmptySeconds = 0.f;
	float ScanAccum = 0.f;

	/** 잠그기 전: 방에서 본 적. 잠근 뒤: 싸우는 적 */
	TArray<TWeakObjectPtr<AActor>> Enemies;

	/** HUD 용 — 잠김 · 남은 적(서버가 살필 때 고친다) */
	UPROPERTY(Replicated)
	bool bRepLocked = false;
	UPROPERTY(Replicated)
	int32 RepEnemiesLeft = 0;
};
