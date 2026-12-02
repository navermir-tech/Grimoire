#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "Subsystems/WorldSubsystem.h"
#include "GrimSleepPose.generated.h"

class ACameraActor;
class UAnimInstance;
class ACharacter;
class AGrimBed;

/**
 * 누운 자세의 뼈 하나(컴포넌트 공간 — 마네킹 기준 +X 왼쪽 · +Y 앞 · +Z 위, 서 있는 몸 기준).
 * Direction 이 있으면 그 뼈에서 Child 로 가는 방향을 그쪽으로 돌린다(축 · 뼈 방향을 몰라도 됨). Turn 은 그 뒤에 더하는 돌림.
 */
USTRUCT()
struct GRIMOIRE_API FGrimSleepPoseBone
{
	GENERATED_BODY()

	UPROPERTY(Config, EditAnywhere, Category = "Pose")
	FName Bone;

	/** 방향을 재는 자식 뼈(비면 Direction 을 안 쓴다) */
	UPROPERTY(Config, EditAnywhere, Category = "Pose")
	FName Child;

	UPROPERTY(Config, EditAnywhere, Category = "Pose")
	FVector Direction = FVector::ZeroVector;

	UPROPERTY(Config, EditAnywhere, Category = "Pose")
	FRotator Turn = FRotator::ZeroRotator;
};

/**
 * 잠 자세 · 잠 카메라 설정(Q354 — docs/systems/survival 「잠 자세 · 잠 카메라」). 정본은 Config/DefaultGame.ini 의 [/Script/Grimoire.GrimSleepPoseSettings].
 * 눕는 동작 애셋이 없어 기준 자세에 뼈 몇 개만 돌린 간단한 누운 자세(UGrimSleepPoseAnimInstance — 팔을 몸 옆에 · 한 손은 가슴께 ·
 * 무릎 조금 굽힘 · 고개 조금 옆)로 침대 길이로 눕힌다(임시). 눕는 동작이 생기면 그것으로 바꾼다.
 */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Sleep Pose"))
class GRIMOIRE_API UGrimSleepPoseSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UGrimSleepPoseSettings* Get() { return GetDefault<UGrimSleepPoseSettings>(); }

	virtual FName GetCategoryName() const override { return TEXT("Game"); }

	/** 끄면 예전처럼 선 채 잔다 */
	UPROPERTY(Config, EditAnywhere, Category = "Pose")
	bool bEnabled = true;

	/** 잘 때 누울 침대를 찾는 거리(cm) — 침대가 없으면(개발 콘솔) 그 자리 바닥에 눕는다 */
	UPROPERTY(Config, EditAnywhere, Category = "Pose", meta = (ClampMin = "0"))
	float BedSearchRadius = 300.f;

	/** 발에서 머리까지(cm) — 몸 가운데를 매트리스 가운데에 맞춘다 */
	UPROPERTY(Config, EditAnywhere, Category = "Pose", meta = (ClampMin = "0"))
	float BodyLength = 176.f;

	/** 매트리스 위로 띄우는 높이(cm — 등 두께) */
	UPROPERTY(Config, EditAnywhere, Category = "Pose")
	float BackLift = 11.f;

	/** 가슴 뼈(젬냥 곁잠 자리 · 잠 카메라가 보는 곳) */
	UPROPERTY(Config, EditAnywhere, Category = "Pose")
	FName ChestBone = TEXT("spine_05");

	/** 누운 자세 — 기준 자세(A 자세)에서 이 뼈들을 차례로 돌린다(부모 먼저). 비면 서 있는 대기 동작을 그대로 눕힌다 */
	UPROPERTY(Config, EditAnywhere, Category = "Pose")
	TArray<FGrimSleepPoseBone> Bones;

	/** 잠 카메라 — 가슴에서 위(cm) */
	UPROPERTY(Config, EditAnywhere, Category = "Camera")
	float CameraHeight = 150.f;

	/** 잠 카메라 — 가슴에서 발 쪽(cm). 비스듬히 내려다본다 */
	UPROPERTY(Config, EditAnywhere, Category = "Camera")
	float CameraBack = 120.f;

	/** 잠 카메라 — 가슴에서 옆(cm) */
	UPROPERTY(Config, EditAnywhere, Category = "Camera")
	float CameraSide = 70.f;

	UPROPERTY(Config, EditAnywhere, Category = "Camera", meta = (ClampMin = "20", ClampMax = "120"))
	float CameraFOV = 70.f;

	/** 카메라 넘어가기 · 돌아오기(초) */
	UPROPERTY(Config, EditAnywhere, Category = "Camera", meta = (ClampMin = "0", Units = "s"))
	float CameraBlendSeconds = 0.8f;
};

/**
 * 잠 자세 · 잠 카메라(Q354). 복제되는 Status.Sleeping 태그만 보고 모든 기기에서 같은 자세를 만든다 — 생존 컴포넌트는 모른다.
 *  - 모든 기기: 누운 사람의 몸(메시)을 침대 길이로 눕힌다(얼굴 위, 머리 = 베개 쪽). 움직임을 멈추고, 몸에 붙은 액터(마법서 · 완드)를 숨긴다.
 *  - 서버: 캡슐을 매트리스 위로 옮기고, 깨면 누웠던 자리 옆(눕기 전 선 자리)으로 돌린다.
 *  - 그 사람의 기기: 위에서 비스듬히 가슴을 내려다보는 잠 카메라(3인칭만 — 1인칭 시점은 아직 없다).
 * 젬냥 곁잠은 GetChestTransform 으로 가슴 자리를 묻는다.
 */
/** 누운 자세 애님 프록시 — 기준 자세 + 설정의 뼈 돌림(그래프 없음, 누워 있는 동안만) */
struct FGrimSleepPoseAnimProxy : public FAnimInstanceProxy
{
	using FAnimInstanceProxy::FAnimInstanceProxy;
	virtual bool Evaluate(FPoseContext& Output) override;
};

/** 누워 있는 동안 플레이어 메시에 잠깐 끼우는 애님 인스턴스(깨면 원래 애님 클래스로 돌린다) */
UCLASS(Transient, NotBlueprintable)
class GRIMOIRE_API UGrimSleepPoseAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FGrimSleepPoseAnimProxy(this); }
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override { delete InProxy; }
};

UCLASS()
class GRIMOIRE_API UGrimSleepPoseSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual void Deinitialize() override;

	/** 이 사람이 지금 누운 자세인가 */
	bool IsLying(const ACharacter* Character) const;

	/** 누운 사람의 가슴 자리 — 위치 = 가슴 뼈, X = 머리 쪽, Z = 위. 눕지 않았으면 false */
	bool GetChestTransform(const ACharacter* Character, FTransform& OutChest) const;

	/** 이 사람이 누운 침대(침대 없이 그 자리면 nullptr) */
	AGrimBed* GetLyingBed(const ACharacter* Character) const;

	int32 NumLying() const { return Lying.Num(); }

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	struct FLie
	{
		TWeakObjectPtr<ACharacter> Character;
		TWeakObjectPtr<AGrimBed> Bed;
		FVector HeadDir = FVector::ForwardVector;
		FVector FeetLocation = FVector::ZeroVector;
		FQuat MeshRotation = FQuat::Identity;
		FTransform SavedMeshRelative;
		FVector StandLocation = FVector::ZeroVector;
		uint8 SavedMovementMode = 0;
		uint8 SavedSmoothing = 0;
		bool bCamera = false;
		/** 누운 동안 끼운 애님 인스턴스 전의 클래스 */
		TSubclassOf<UAnimInstance> SavedAnimClass;
		/** 누운 동안 숨긴 붙은 액터(손의 마법서 · 완드 — 선 자세의 손이 들려 있어 떠 보인다) */
		TArray<TWeakObjectPtr<AActor>> HiddenAttached;
	};

	void Enter(ACharacter* Character);
	void Exit(FLie& Lie, bool bCharacterAlive);
	void Apply(FLie& Lie);
	void UpdateCamera(FLie& Lie);
	static bool IsSleepingTagged(const ACharacter* Character);
	AGrimBed* FindBed(const ACharacter* Character) const;

	TArray<FLie> Lying;

	/** 이 기기의 잠 카메라(복제하지 않는 지역 액터) */
	TWeakObjectPtr<ACameraActor> SleepCamera;
};
