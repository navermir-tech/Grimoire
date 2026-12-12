#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Engine/DeveloperSettings.h"
#include "GrimCameraSelfHide.generated.h"

class UMeshComponent;

/**
 * 카메라가 내 캐릭터에 너무 가까우면 내 화면에서만 내 몸을 숨긴다(12-11 신전 영상 판 3 — 벽을 등지면 붐이 허리까지 줄어 몸속이 보였다).
 * 정본은 Config/DefaultGame.ini 의 [/Script/Grimoire.GrimCameraSettings]. 평소 구도(붐 오른쪽 55 · 위 65 · 뒤 270)는 그대로.
 */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Camera"))
class GRIMOIRE_API UGrimCameraSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UGrimCameraSettings* Get() { return GetDefault<UGrimCameraSettings>(); }

	virtual FName GetCategoryName() const override { return TEXT("Game"); }

	/** 끄면 숨기지 않는다 */
	UPROPERTY(Config, EditAnywhere, Category = "Self Hide")
	bool bSelfHide = true;

	/** 카메라와 캡슐 겉면 사이가 이보다 가까우면 숨긴다 */
	UPROPERTY(Config, EditAnywhere, Category = "Self Hide", meta = (Units = "cm"))
	float HideBelowCm = 55.f;

	/** 숨긴 뒤 이보다 멀어져야 다시 보인다(깜빡임 막기 — HideBelowCm 보다 커야) */
	UPROPERTY(Config, EditAnywhere, Category = "Self Hide", meta = (Units = "cm"))
	float ShowAboveCm = 70.f;
};

/** 숨김 판정(순수 계산 — Grimoire.Character.CameraSelfHide) */
struct GRIMOIRE_API FGrimCameraSelfHideMath
{
	/** 점에서 세운 캡슐 겉면까지(안이면 0 이하). 캡슐 축은 Z */
	static float DistanceToCapsule(const FVector& Point, const FVector& CapsuleCenter, float HalfHeight, float Radius);

	/** 숨김 · 보임 문턱을 따로 둔 판정. 지금 숨겼으면 ShowAbove 를 넘어야 보이고, 보이면 HideBelow 아래로 와야 숨긴다 */
	static bool ShouldHide(bool bHiddenNow, float Distance, float HideBelow, float ShowAbove);
};

/**
 * 로컬 플레이어 캐릭터에 붙는다(꾸밈 — 서버 · 다른 화면엔 아무것도 안 바뀐다).
 * 숨길 때 몸 · 꾸밈 조각 · 붙은 액터(완드 · 그리모어)의 메시에 OwnerNoSee 를 켠다 — 다른 플레이어 화면은 그대로.
 * 그림자는 남긴다 — 그림자를 드리우던 메시에 bCastHiddenShadow 를 같이 켜고 되돌릴 때 끈다(OwnerNoSee 만 켜면 내 화면에서 그림자도 사라졌다, 12-11 테라스 그림 180°).
 * 이 컴포넌트가 켠 것만 되돌린다(원래 OwnerNoSee 인 것은 손대지 않음).
 */
UCLASS(ClassGroup = (Grimoire), meta = (BlueprintSpawnableComponent))
class GRIMOIRE_API UGrimCameraSelfHideComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UGrimCameraSelfHideComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	bool IsSelfHidden() const { return bHidden; }

private:
	void ApplyHidden(bool bHide);

	/** Grim.Camera.LogClip: 카메라가 들어가 있는 소품(정적 메시 경계 상자 안)을 로그로 — 영상에서 카메라가 벽 · 상자에 파묻히는 까닭 찾기(12-12 메인, E1 영상) */
	void LogCameraInside(const FVector& CameraLocation) const;

	bool bHidden = false;
	/** 다음 LogClip 검사 시각(게임 초) */
	double NextClipCheck = 0.0;

	/** 숨기며 OwnerNoSee 를 켠 메시(되돌릴 것) */
	TArray<TWeakObjectPtr<UMeshComponent>> HiddenMeshes;
	/** 숨기며 bCastHiddenShadow 를 켠 메시 — 되돌릴 때 이것만 끈다 */
	TArray<TWeakObjectPtr<UMeshComponent>> ShadowMeshes;
};
