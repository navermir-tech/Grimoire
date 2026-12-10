#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameplayTagContainer.h"
#include "GrimDungeonDoor.generated.h"

class AGrimElementalObject;
class UGrimElementalStateComponent;
class UNiagaraSystem;
class UPointLightComponent;
class USoundBase;
class UStaticMeshComponent;

/** 문이 열릴 때 내는 알림(OpenFx · OpenSound · 빛)을 언제 낼지 */
UENUM(BlueprintType)
enum class EGrimDoorCueMoment : uint8
{
	/** 열리기 시작할 때 */
	OnStart,
	/** 다 열렸을 때 */
	OnFullyOpen
};

/**
 * 조건이 차면 열리는 문 — Lamps 가 모두 켜지면 열리고, 그 뒤로는 꺼져도 열린 채다.
 * 다른 조건(적을 모두 물리침 등)은 서버에서 SetOpen 을 부른다. 열림은 서버가 정하고 복제한다.
 */
UCLASS()
class GRIMOIRE_API AGrimDungeonDoor : public AActor
{
	GENERATED_BODY()

public:
	AGrimDungeonDoor();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void Tick(float DeltaSeconds) override;

	/** 서버 */
	void SetOpen(bool bInOpen);
	bool IsOpen() const { return bOpen; }
	/** 0 = 닫힘 ~ 1 = 열림(움직이는 중이면 그 사이) */
	float GetOpenAlpha() const { return OpenAlpha; }

	/** 처음부터 열려 있다 — 잠기는 싸움 방의 드나드는 문(AGrimDungeonArena 가 닫았다 연다) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dungeon")
	bool bStartOpen = false;

	// 열림 알림 — 「풀었다」 순간. 모두 비어 있으면 아무것도 내지 않는다(기본).
	// 열림 복제(OnRep_Open)를 받은 쪽마다 내므로 모든 클라이언트에 보인다. 데디케이티드 서버는 안 낸다.
	// 닫힐 때와 처음 열린 문(bStartOpen), 이미 열린 뒤 늦게 받은 열림은 내지 않는다.

	/** 열릴 때 터뜨리는 나이아가라(비면 없음) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dungeon|Open Cue")
	TObjectPtr<UNiagaraSystem> OpenFx;

	/** 열릴 때 내는 소리(비면 없음) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dungeon|Open Cue")
	TObjectPtr<USoundBase> OpenSound;

	/** 효과 · 소리 · 빛의 자리(cm, 문 방향 기준 — 문 배율은 안 탄다) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dungeon|Open Cue")
	FVector OpenCueOffset = FVector::ZeroVector;

	/** 나이아가라 크기 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dungeon|Open Cue")
	FVector OpenFxScale = FVector::OneVector;

	/** 짧은 빛 번쩍임의 세기(칸델라). 0 이면 없음 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dungeon|Open Cue", meta = (ClampMin = "0"))
	float OpenLightIntensity = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dungeon|Open Cue")
	FLinearColor OpenLightColor = FLinearColor(1.f, 0.85f, 0.55f);

	/** 빛이 닿는 거리(cm) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dungeon|Open Cue", meta = (ClampMin = "0"))
	float OpenLightRadius = 800.f;

	/** 빛이 꺼질 때까지(초, 고르게 줄어든다) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dungeon|Open Cue", meta = (ClampMin = "0.05"))
	float OpenLightSeconds = 0.6f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dungeon|Open Cue")
	EGrimDoorCueMoment OpenCueWhen = EGrimDoorCueMoment::OnStart;

	/** 이 문이 낸 열림 알림 수(시험 · 점검용) */
	int32 GetOpenCueCount() const { return OpenCueCount; }
	/** 빛 번쩍임을 처음 낼 때 만든다 — 그 전엔 없음 */
	UPointLightComponent* GetOpenLight() const { return OpenLight; }

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> Body;

	/** 열리면 이만큼 움직인다(cm, 문의 방향 기준) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dungeon")
	FVector OpenOffset = FVector(0.f, 0.f, 260.f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dungeon", meta = (ClampMin = "0.05"))
	float OpenSeconds = 1.5f;

	/** 모두 켜야 열리는 등잔(같은 레벨의 것) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dungeon")
	TArray<TObjectPtr<AGrimElementalObject>> Lamps;

	UPROPERTY(ReplicatedUsing = OnRep_Open)
	bool bOpen = false;

	/** 마지막으로 열린 서버 시각(초, 없으면 음수) — 늦게 받은 열림에 알림을 내지 않으려고 */
	UPROPERTY(Replicated)
	double OpenedAt = -1.0;

	UFUNCTION()
	void OnRep_Open();

private:
	void HandleLampChanged(UGrimElementalStateComponent* Component, FGameplayTag StateTag, float OldIntensity, float NewIntensity);
	double GetServerNow() const;
	void PlayOpenCue();

	/** 0 = 닫힘, 1 = 열림 */
	float OpenAlpha = 0.f;
	/** 이번 열림에 아직 알림을 내야 한다(다 열렸을 때 내는 문) */
	bool bCueArmed = false;
	int32 OpenCueCount = 0;
	float OpenLightLeft = 0.f;

	UPROPERTY(Transient)
	TObjectPtr<UPointLightComponent> OpenLight;
};
