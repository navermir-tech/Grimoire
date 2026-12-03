#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "Companion/GrimGemewTail.h"
#include "GrimGemewAnimInstance.generated.h"

class UAnimSequence;
class AGrimGemew;
class UGrimGemewBody;

/** 젬냥 동작 34(docs/art/mascot-3d #rig-actions — 에셋 AS_Gemew_<이름>) */
enum class EGrimGemewClip : uint8
{
	Idle, Walk, Run, Sit, SleepCurl, SleepBelly, FetchPick, FetchCarry, FetchDrop, Alert, Talk, MouthOpen, MouthO, MouthSmile,
	Sulk, WingFlap, Blink, Greet, Startle, Hover, FlyForward, Glide, TakeOff, Land,
	/** 트롯(Q360 — 걷기와 갤럽 사이, 리깅 795fe021) */
	Trot,
	/** 걷기 출발 · 멈춤 · 제자리 돌기(EGrimGemewStep 차례) */
	WalkStart, WalkStop, WalkStopR, TurnL, TurnR, TurnL60, TurnR60, TurnL30, TurnR30,
	/** 일어서기(EGrimGemewStep::Rise 와도 같은 차례) · 앉기 — 뒷발을 한 발씩 옮긴다 */
	SitUp, SitDown,
	Count
};

/** 얼굴 덧칠 층이 덮는 뼈 묶음 */
enum class EGrimGemewMask : uint8
{
	/** 턱 · 입꼬리 · 볼 — 말하기 · 입 모양 */
	Mouth,
	/** 눈꺼풀 · 눈 — 깜빡임 · 졸림 */
	Lids,
	/** 귀 · 눈꺼풀 · 눈 — 경계 · 삐침 · 호기심 */
	EarsLids,
	/** 얼굴 모두(입 · 눈 · 귀 · 수염) */
	Face,
	/** 날개 여섯(뿌리 · 마디 · 펼침) */
	Wings,
	Count
};

/** 게임 스레드 → 애님 스레드로 넘기는 한 프레임 입력 */
struct FGrimGemewAnimInput
{
	EGrimGemewClip Body = EGrimGemewClip::Idle;
	bool bBodyLoop = true;
	float BodyRate = 1.f;
	/** 몸 동작이 바뀌는 번호(같은 동작을 처음부터 다시 — 한 번 몸짓) */
	uint32 BodySerial = 0;
	float BlendSeconds = 0.2f;

	/** 표정(감정) 덧칠 — 동작 · 고정 시각 · 덮는 뼈 · 세기 */
	EGrimGemewClip Expr = EGrimGemewClip::Count;
	float ExprTime = 0.f;
	EGrimGemewMask ExprMask = EGrimGemewMask::Face;
	float ExprWeight = 0.f;
	/** 두 번째 표정(눈꺼풀) — 애정 · 졸림 */
	float LidCloseWeight = 0.f;

	/** 말하기(턱 · 입) 세기 */
	float TalkWeight = 0.f;
	/** 날개 펴기 세기 · 날갯짓 한 번 번호 */
	float WingSpread = 0.f;
	uint32 WingFlapSerial = 0;
	/** 출발이 끝날 때 걷기에 들어가는 위상 */
	float WalkStartEndPhase = 0.f;
	/** 깜빡임 켬(잠 · 눈 감은 표정이면 끔) */
	bool bBlink = true;

	/** 고개 돌리기(컴포넌트 공간 — 도) */
	float LookYaw = 0.f;
	float LookPitch = 0.f;
	float LookWeight = 0.f;
	/** 런타임 꼬리 — 이번 프레임 몸 움직임 */
	FGrimGemewTailInput Tail;
	/** 메시 앞 · 위 방향(컴포넌트 공간) */
	FVector ForwardCS = FVector::YAxisVector;
	FVector UpCS = FVector::ZAxisVector;
};

/** 애님 스레드 프록시 — 그래프 없이 C++ 로 고르고 섞는다 */
struct GRIMOIRE_API FGrimGemewAnimProxy : public FAnimInstanceProxy
{
	FGrimGemewAnimProxy() = default;
	explicit FGrimGemewAnimProxy(UAnimInstance* InAnimInstance) : FAnimInstanceProxy(InAnimInstance) {}

	virtual void Initialize(UAnimInstance* InAnimInstance) override;
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual void Update(float DeltaSeconds) override;
	virtual void PostUpdate(UAnimInstance* InAnimInstance) const override;
	virtual bool Evaluate(FPoseContext& Output) override;

	/** 동작 에셋(인스턴스가 UPROPERTY 로 붙잡는다) */
	UAnimSequence* Clips[static_cast<int32>(EGrimGemewClip::Count)] = {};
	/** 스켈레톤 뼈 번호마다 묶음 표시(비트) */
	TArray<uint8> SkeletonMaskBits;
	FName NeckBone = TEXT("spine_010");
	FName HeadBone = TEXT("spine_011");
	int32 NeckSkeletonIndex = INDEX_NONE;
	int32 HeadSkeletonIndex = INDEX_NONE;
	FGrimGemewTailTuning TailTuning;
	/** 꼬리 뼈의 스켈레톤 번호(밑동 → 끝) */
	TArray<int32> TailSkeletonIndices;

private:
	void BuildMasks(const USkeleton* InSkeleton);
	void SampleClip(EGrimGemewClip Clip, float Time, bool bLoop, FPoseContext& Into) const;
	void BlendMasked(FPoseContext& Base, const FPoseContext& Layer, EGrimGemewMask Mask, float Weight) const;
	void ApplyLook(FPoseContext& Output) const;
	void ApplyTail(FPoseContext& Output) const;
	float ClipLength(EGrimGemewClip Clip) const;

	FGrimGemewAnimInput In;
	EGrimGemewClip Body = EGrimGemewClip::Idle;
	EGrimGemewClip PrevBody = EGrimGemewClip::Count;
	bool bBodyLoop = true;
	bool bPrevLoop = true;
	uint32 BodySerial = 0;
	float BodyTime = 0.f;
	float PrevTime = 0.f;
	float PrevRate = 1.f;
	float BlendAlpha = 1.f;
	float BlendSeconds = 0.2f;
	float TalkTime = 0.f;
	float TalkWeight = 0.f;
	float ExprWeight = 0.f;
	float LidCloseWeight = 0.f;
	float WingSpread = 0.f;
	uint32 WingFlapSerial = 0;
	float WingFlapTime = -1.f;
	float BlinkTime = -1.f;
	float NextBlinkIn = 3.f;
	float LookYaw = 0.f;
	float LookPitch = 0.f;
	float LookWeight = 0.f;
	FGrimGemewTailState Tail;
	bool bInitialized = false;
};

/**
 * 젬냥 애님 인스턴스(C++ — 애님 BP 에셋 없음, docs/systems/companion 「애님」). #rig-plan 의 ABP_Gemew 자리:
 *  몸 상태 기계(복제된 상태 · 날기 단계 · 몸짓 · 속도 → 동작 하나, 0.2 초 교차 섞기) + 얼굴 덧칠 층(말하기 · 감정 표정 · 깜빡임 — 얼굴 뼈만)
 *  + 날개 섞기(펴기 · 날갯짓 한 번 — 날개 뼈만) + 고개 돌리기(알릴 때 그쪽을 봄 — 목 · 머리).
 * 게임 스레드는 AGrimGemew 의 복제된 값만 읽는다.
 */
UCLASS(Transient, NotBlueprintable)
class GRIMOIRE_API UGrimGemewAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	virtual void NativeInitializeAnimation() override;
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

	/** 게임 스레드에서 만든 이번 프레임 입력(프록시가 PreUpdate 에서 가져간다) */
	const FGrimGemewAnimInput& GetInput() const { return Input; }

	/** 동작 이름(덤프) */
	static const TCHAR* ClipName(EGrimGemewClip Clip);

	/** 지금 몸 동작(덤프 · 캡처 확인) */
	EGrimGemewClip GetBodyClip() const { return Input.Body; }

	const TArray<TObjectPtr<UAnimSequence>>& GetLoadedClips() const { return LoadedClips; }

	/** 지금 튼 걷기 위상(0 ~ 1, 걷기가 아니면 -1) — 서버가 멈춤을 낼 때를 고른다 */
	float GetWalkPhase() const { return WalkPhase; }
	void SetWalkPhase(float InPhase) { WalkPhase = InPhase; }

	/** 런타임 꼬리가 더한 휨(x 좌우 + 오른쪽 · y 위아래 + 위) · 몸 기울기(z) — 로그 */
	FVector3f GetTailTip() const { return TailTip; }
	void SetTailTip(const FVector3f& InTip) { TailTip = InTip; }

	/** 몸 DataAsset 의 동작 경로(동작 자리 차례 — 빠진 자리는 빈 경로) */
	static TArray<FSoftObjectPath> GetClipPaths(const UGrimGemewBody* InBody);

	/** 동작 자리 수(30) */
	static int32 GetClipCount();

	const UGrimGemewBody* GetBody() const { return BodyAsset; }

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override;

private:
	void LoadClips();

	UPROPERTY(Transient)
	TArray<TObjectPtr<UAnimSequence>> LoadedClips;

	UPROPERTY(Transient)
	TObjectPtr<const UGrimGemewBody> BodyAsset;

	FGrimGemewAnimInput Input;
	uint8 LastEmoteSerial = 0;
	double EmoteStart = -100.0;
	EGrimGemewClip EmoteClip = EGrimGemewClip::Count;
	float EmoteLength = 0.f;
	uint32 BodySerial = 0;
	uint32 WingFlapSerial = 0;
	double IdleSince = 0.0;
	/** 내려앉기 동작을 튼 때 — 서버의 내려앉기(LandSeconds)가 먼저 끝나도 서 있으면 끝까지 */
	double LandStart = -100.0;
	/** 앉기 · 일어서기 동작을 튼 때 */
	double SitMoveStart = -100.0;
	bool bWasMoving = false;
	float WalkPhase = -1.f;
	FVector3f TailTip = FVector3f::ZeroVector;
	float LastYaw = 0.f;
	bool bHasLastYaw = false;
	EGrimGemewClip LastBody = EGrimGemewClip::Idle;
	/** 걸음 애님 0 걷기 · 1 트롯 · 2 갤럽(문턱 머뭇거림 — GrimCompanionMath::PickGaitAnim) */
	int32 GaitAnim = 0;
	bool bClipsLoaded = false;
	bool bMasksBuilt = false;
	double LastSpeakStart = -1.0;
};
