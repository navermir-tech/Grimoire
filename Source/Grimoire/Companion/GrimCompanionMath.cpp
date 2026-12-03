#include "Companion/GrimCompanionMath.h"
#include "Companion/GrimCompanionSettings.h"
#include "Companion/GrimCompanionTags.h"

DEFINE_LOG_CATEGORY(LogGrimCompanion);

EGrimGemewMove GrimCompanionMath::DecideFollowMove(const FGrimGemewFollowInput& In, const FGrimGemewFollowTuning& Tuning)
{
	// 너무 멀거나 오래 막혔다 — 주인 곁으로 옮긴다(부르는 쪽이 주인 카메라 밖에서 한다)
	if (In.Distance2D > Tuning.TeleportDistance || (Tuning.TeleportStuckSeconds > 0.f && In.BlockedSeconds >= Tuning.TeleportStuckSeconds))
	{
		return EGrimGemewMove::Teleport;
	}
	// 주인이 떨어지거나 활공한다 · 주인이 한참 아래(절벽 아래로 내려갔다) — 따라 활공
	// 날아 따라가는 중엔 일부러 주인보다 높이 있다 — 그 높이만큼 문턱을 내린다(제 높이로 활공에 걸리지 않게)
	const float GlideBelow = Tuning.GlideDownHeight + (In.bEscorting ? FMath::Max(Tuning.EscortHeight, Tuning.CombatEscortHeight) : 0.f);
	if (In.OwnerFallingSeconds >= Tuning.OwnerFallGlideSeconds || (In.HeightDiff < -GlideBelow && In.Distance2D > Tuning.StopDistance))
	{
		return EGrimGemewMove::Glide;
	}
	// 물 — 헤엄치지 않고 낮게 떠서 건넌다(멈춰 있어도 물 위면 떠 있다)
	if (In.bWater)
	{
		return EGrimGemewMove::HoverWater;
	}
	const float StopAt = In.bMoving ? Tuning.StopDistance : Tuning.StartDistance;
	// 주인이 걸어 오를 수 없는 높이(1 m 넘는 턱 · 사다리 · 절벽 길) 위에 있다 — 날아 오른다(가까이 서 있어도)
	if (In.HeightDiff > Tuning.MaxStepUp && In.Distance2D < Tuning.TeleportDistance)
	{
		return EGrimGemewMove::Fly;
	}
	// 날아 따라가기 — 발로는 주인(걷기 500 · 달리기 800)을 못 따라간다(젬냥 갤럽 위 한도 240). 뜨고 내리기에 머뭇거림을 둔다
	if (Tuning.bEscortEnabled && !In.bLowCeiling)
	{
		const bool bFar = In.Distance2D > Tuning.FlyDistance;
		bool bEscort;
		if (In.bCarrying)
		{
			// 물고 돌아오기: 멀면 문 채 날고, 주인 앞 가까이에서 내려 걸어 온다(땅에서 다시 뜨는 문턱은 80 cm 더 — 경계에서 뜨고 내리기 반복 막기)
			bEscort = In.Distance2D > Tuning.CarryFlyDistance + (In.bEscorting ? 0.f : 80.f);
		}
		else if (In.bEscorting)
		{
			const bool bOwnerSettled = !In.bTargetIsOwner || In.OwnerStillSeconds >= Tuning.LandAfterOwnerStillSeconds;
			bEscort = In.EscortSeconds < Tuning.MinFlySeconds || In.bCombat || !bOwnerSettled || In.Distance2D > Tuning.EscortLandDistance;
		}
		else
		{
			const bool bOwnerGoing = In.bTargetIsOwner && In.OwnerMovingSeconds >= Tuning.FlyAfterOwnerMoveSeconds && In.OwnerTravel >= Tuning.ShortMoveDistance;
			bEscort = bFar || (bOwnerGoing && In.GroundSeconds >= Tuning.MinGroundSeconds);
		}
		if (bEscort)
		{
			return EGrimGemewMove::Escort;
		}
	}
	if (In.Distance2D <= StopAt)
	{
		return EGrimGemewMove::Stay;
	}
	// 걸어서 앞으로 못 나간다(낮은 담 · 바위) — 날아 넘는다
	if (Tuning.BlockedFlySeconds > 0.f && In.BlockedSeconds >= Tuning.BlockedFlySeconds)
	{
		return EGrimGemewMove::Fly;
	}
	return PickGroundGait(In.Distance2D - StopAt, Tuning);
}

EGrimGemewMove GrimCompanionMath::PickGroundGait(float Remaining, const FGrimGemewFollowTuning& Tuning)
{
	// 남은 거리로 걸음을 고른다 — 멀면 갤럽, 다가가며 트롯, 마지막 몇 발은 한 발씩 걷기(빈 속도대 31 ~ 86 · 120 ~ 180 은 목표로 쓰지 않는다)
	if (Remaining <= Tuning.WalkRemaining)
	{
		return EGrimGemewMove::Walk;
	}
	return Remaining <= Tuning.TrotRemaining ? EGrimGemewMove::Trot : EGrimGemewMove::Run;
}

float GrimCompanionMath::SampleFrames(const TArray<float>& Frames, float Seconds, float Time)
{
	if (Frames.Num() < 2 || Seconds <= 0.f)
	{
		return 0.f;
	}
	const float At = FMath::Clamp(Time / Seconds, 0.f, 1.f) * (Frames.Num() - 1);
	const int32 Index = FMath::Min(FMath::FloorToInt32(At), Frames.Num() - 2);
	return FMath::Lerp(Frames[Index], Frames[Index + 1], At - Index);
}

bool GrimCompanionMath::CrossedPhase(float Before, float Now, float Target)
{
	const float Moved = FMath::Fractional(Now - Before + 1.f);
	const float ToTarget = FMath::Fractional(Target - Before + 1.f);
	return Moved > 0.f && Moved < 0.5f && ToTarget > 0.f && ToTarget <= Moved;
}

float GrimCompanionMath::PhaseBefore(float Before, float Now, bool bSourceChanged)
{
	const float Gap = FMath::Fractional(Now - Before + 1.f);
	return bSourceChanged && FMath::Min(Gap, 1.f - Gap) > 0.1f ? Now : Before;
}

float GrimCompanionMath::GroundGaitSpeed(EGrimGemewMove Move, bool bCarrying, const FGrimGemewFollowTuning& Tuning)
{
	if (bCarrying)
	{
		return Tuning.CarrySpeed; // 물고는 천천히(나르기 애님 하나)
	}
	switch (Move)
	{
	case EGrimGemewMove::Trot: return Tuning.TrotSpeed;
	case EGrimGemewMove::Run: return Tuning.RunSpeed;
	default: return Tuning.WalkSpeed;
	}
}

float GrimCompanionMath::CalcEscortSpeed(float OwnerSpeed, float Distance2D, const FGrimGemewFollowTuning& Tuning)
{
	const float Want = OwnerSpeed + FMath::Max(0.f, Distance2D) * Tuning.EscortCatchUpPerCm;
	return FMath::Clamp(Want, Tuning.EscortMinSpeed, FMath::Max(Tuning.EscortMinSpeed, Tuning.FlyMaxSpeed));
}

int32 GrimCompanionMath::PickGaitAnim(float Speed, int32 Current, float TrotMinSpeed, float RunMinSpeed, float Hysteresis, bool bHasTrot)
{
	// 0 걷기 · 1 트롯 · 2 갤럽 — 문턱 위로 넘을 때와 내려올 때를 Hysteresis 만큼 갈라 문턱에서 깜빡이지 않게
	const float TrotUp = bHasTrot ? TrotMinSpeed : TNumericLimits<float>::Max();
	const float TrotDown = bHasTrot ? TrotMinSpeed - Hysteresis : TNumericLimits<float>::Max();
	const float RunUp = RunMinSpeed;
	const float RunDown = RunMinSpeed - Hysteresis;
	switch (Current)
	{
	case 2:
		if (Speed >= RunDown) return 2;
		return Speed >= TrotDown ? 1 : 0;
	case 1:
		if (Speed >= RunUp) return 2;
		return Speed >= TrotDown ? 1 : 0;
	default:
		if (Speed >= RunUp) return 2;
		return Speed >= TrotUp ? 1 : 0;
	}
}

bool GrimCompanionMath::IsFlyingMove(EGrimGemewMove Move)
{
	return Move == EGrimGemewMove::Fly || Move == EGrimGemewMove::Escort || Move == EGrimGemewMove::HoverWater || Move == EGrimGemewMove::Glide;
}

FVector GrimCompanionMath::CalcFollowSpot(const FVector& OwnerFeet, float OwnerYaw, const FVector2D& Offset, bool bRightSide)
{
	const FVector Local(Offset.X, bRightSide ? Offset.Y : -Offset.Y, 0.f);
	return OwnerFeet + FRotator(0.f, OwnerYaw, 0.f).RotateVector(Local);
}

bool GrimCompanionMath::CanSpeak(EGrimGemewLineKind Kind, bool bOwnerInCombat, bool bSpeechBlocked)
{
	if (bSpeechBlocked)
	{
		return false;
	}
	return !bOwnerInCombat || Kind == EGrimGemewLineKind::Danger;
}

bool GrimCompanionMath::IsBranchReady(double LastTime, float CooldownSeconds, double Now)
{
	return LastTime < 0.0 || Now - LastTime >= CooldownSeconds;
}

FName GrimCompanionMath::PickLine(const TArray<TPair<FName, const FGrimGemewLineRow*>>& Rows, FName Branch, EGrimGemewMood Mood, int32 LastVariant, float Roll)
{
	const FName WantMood = MoodName(Mood);
	TArray<TPair<FName, const FGrimGemewLineRow*>> Matching;
	TArray<TPair<FName, const FGrimGemewLineRow*>> Neutral;
	TArray<TPair<FName, const FGrimGemewLineRow*>> Any;
	for (const TPair<FName, const FGrimGemewLineRow*>& Row : Rows)
	{
		if (!Row.Value || Row.Value->Branch != Branch)
		{
			continue;
		}
		Any.Add(Row);
		if (Row.Value->Mood.IsNone())
		{
			Neutral.Add(Row);
		}
		else if (Row.Value->Mood == WantMood)
		{
			Matching.Add(Row);
		}
	}
	TArray<TPair<FName, const FGrimGemewLineRow*>>& Pool = !Matching.IsEmpty() ? Matching : (!Neutral.IsEmpty() ? Neutral : Any);
	if (Pool.IsEmpty())
	{
		return NAME_None;
	}
	if (Pool.Num() > 1)
	{
		Pool.RemoveAll([LastVariant](const TPair<FName, const FGrimGemewLineRow*>& Row) { return Row.Value->Variant == LastVariant; });
		if (Pool.IsEmpty())
		{
			return NAME_None;
		}
	}
	const int32 Index = FMath::Clamp(FMath::FloorToInt(FMath::Clamp(Roll, 0.f, 0.99999f) * Pool.Num()), 0, Pool.Num() - 1);
	return Pool[Index].Key;
}

GrimCompanionMath::FGiftChoice GrimCompanionMath::ChooseGift(FName HarvestItem, int32 HarvestCountMin, int32 HarvestCountMax, float HarvestWeight,
	const TArray<const FGrimGemewGiftRow*>& Rows, bool bOwnerHungry, float HungryScale, float Roll, float CountRoll)
{
	struct FCandidate
	{
		FName Item;
		int32 Min = 1;
		int32 Max = 1;
		float Weight = 0.f;
		bool bHarvest = false;
	};
	TArray<FCandidate> Candidates;
	const bool bHarvest = !HarvestItem.IsNone() && HarvestWeight > 0.f;
	if (bHarvest)
	{
		Candidates.Add({ HarvestItem, FMath::Max(1, HarvestCountMin), FMath::Max(1, FMath::Max(HarvestCountMin, HarvestCountMax)), HarvestWeight, true });
	}
	for (const FGrimGemewGiftRow* Row : Rows)
	{
		if (!Row || Row->Item.IsNone() || Row->Weight <= 0.f)
		{
			continue;
		}
		float Weight = Row->Weight;
		switch (Row->Source)
		{
		case EGrimGemewGiftSource::Rare:
			break;
		case EGrimGemewGiftSource::Food:
			Weight *= bOwnerHungry ? FMath::Max(0.f, HungryScale) : 1.f;
			break;
		case EGrimGemewGiftSource::Fallback:
			if (bHarvest)
			{
				continue;
			}
			break;
		}
		if (Weight > 0.f)
		{
			Candidates.Add({ Row->Item, FMath::Max(1, Row->CountMin), FMath::Max(Row->CountMin, Row->CountMax), Weight, false });
		}
	}
	FGiftChoice Choice;
	float Total = 0.f;
	for (const FCandidate& Candidate : Candidates)
	{
		Total += Candidate.Weight;
	}
	if (Total <= 0.f)
	{
		return Choice;
	}
	float Pick = FMath::Clamp(Roll, 0.f, 0.99999f) * Total;
	for (const FCandidate& Candidate : Candidates)
	{
		Pick -= Candidate.Weight;
		if (Pick < 0.f || &Candidate == &Candidates.Last())
		{
			Choice.Item = Candidate.Item;
			Choice.bFromHarvest = Candidate.bHarvest;
			const int32 Span = Candidate.Max - Candidate.Min;
			Choice.Count = Candidate.Min + FMath::Clamp(FMath::FloorToInt(FMath::Clamp(CountRoll, 0.f, 0.99999f) * (Span + 1)), 0, Span);
			break;
		}
	}
	return Choice;
}

bool GrimCompanionMath::ApplyMoodEvent(FGrimGemewMoodState& State, FName EventId, const FGrimGemewMoodEventRow& Row, double Now, int32 GameDay)
{
	if (State.CountDay != GameDay)
	{
		State.CountDay = GameDay;
		State.TodayCount.Reset();
	}
	if (const double* Last = State.LastEventTime.Find(EventId); Last && Row.CooldownSeconds > 0.f && Now - *Last < Row.CooldownSeconds)
	{
		return false;
	}
	int32& Count = State.TodayCount.FindOrAdd(EventId);
	if (Row.DailyCap > 0 && Count >= Row.DailyCap)
	{
		return false;
	}
	++Count;
	State.LastEventTime.Add(EventId, Now);
	State.Mood = FMath::Clamp(State.Mood + Row.MoodDelta, 0.f, 100.f);
	State.Bond += FMath::Max(0.f, Row.BondDelta);
	EGrimGemewMood Emotion;
	if (Row.Strength > 0.f && ParseMood(Row.Emotion, Emotion))
	{
		State.Emotion = Emotion;
		State.EmotionStrength = FMath::Clamp(Row.Strength, 0.f, 1.f);
	}
	return true;
}

void GrimCompanionMath::TickMood(FGrimGemewMoodState& State, float DeltaSeconds, const FGrimGemewMoodTuning& Tuning)
{
	State.EmotionStrength = FMath::Max(0.f, State.EmotionStrength - Tuning.EmotionDecayPerSecond * DeltaSeconds);
	const float Step = Tuning.TickSeconds > 0.f ? Tuning.RestPerTick * DeltaSeconds / Tuning.TickSeconds : 0.f;
	if (State.Mood < Tuning.RestMood)
	{
		State.Mood = FMath::Min(Tuning.RestMood, State.Mood + Step);
	}
	else
	{
		State.Mood = FMath::Max(Tuning.RestMood, State.Mood - Step);
	}
}

EGrimGemewMood GrimCompanionMath::ResolveMood(const FGrimGemewMoodState& State, bool bSleepyTime, const FGrimGemewMoodTuning& Tuning)
{
	if (State.EmotionStrength > 0.05f)
	{
		return State.Emotion;
	}
	if (bSleepyTime)
	{
		return EGrimGemewMood::Sleepy;
	}
	if (State.Mood < Tuning.SulkyBelow)
	{
		return EGrimGemewMood::Sulky;
	}
	if (State.Mood > Tuning.JoyAbove)
	{
		return EGrimGemewMood::Joy;
	}
	return EGrimGemewMood::Calm;
}

bool GrimCompanionMath::IsSleepyHour(float Hour, float FromHour, float ToHour)
{
	Hour = FMath::Fmod(FMath::Fmod(Hour, 24.f) + 24.f, 24.f);
	return FromHour <= ToHour ? (Hour >= FromHour && Hour < ToHour) : (Hour >= FromHour || Hour < ToHour);
}

namespace GrimCompanionMathLocal
{
	const FName MoodNames[] = { TEXT("Calm"), TEXT("Joy"), TEXT("Curious"), TEXT("Surprise"), TEXT("Sleepy"), TEXT("Wary"), TEXT("Sulky"), TEXT("Affection") };
	static_assert(UE_ARRAY_COUNT(MoodNames) == static_cast<int32>(EGrimGemewMood::Count), "감정 이름 수");
}

bool GrimCompanionMath::ParseMood(FName Name, EGrimGemewMood& OutMood)
{
	for (int32 i = 0; i < UE_ARRAY_COUNT(GrimCompanionMathLocal::MoodNames); ++i)
	{
		if (GrimCompanionMathLocal::MoodNames[i] == Name)
		{
			OutMood = static_cast<EGrimGemewMood>(i);
			return true;
		}
	}
	return false;
}

FName GrimCompanionMath::MoodName(EGrimGemewMood Mood)
{
	const int32 i = static_cast<int32>(Mood);
	return i >= 0 && i < UE_ARRAY_COUNT(GrimCompanionMathLocal::MoodNames) ? GrimCompanionMathLocal::MoodNames[i] : NAME_None;
}

FGameplayTag GrimCompanionMath::MoodTag(EGrimGemewMood Mood)
{
	switch (Mood)
	{
	case EGrimGemewMood::Calm: return GrimCompanionTags::Companion_Mood_Calm;
	case EGrimGemewMood::Joy: return GrimCompanionTags::Companion_Mood_Joy;
	case EGrimGemewMood::Curious: return GrimCompanionTags::Companion_Mood_Curious;
	case EGrimGemewMood::Surprise: return GrimCompanionTags::Companion_Mood_Surprise;
	case EGrimGemewMood::Sleepy: return GrimCompanionTags::Companion_Mood_Sleepy;
	case EGrimGemewMood::Wary: return GrimCompanionTags::Companion_Mood_Wary;
	case EGrimGemewMood::Sulky: return GrimCompanionTags::Companion_Mood_Sulky;
	case EGrimGemewMood::Affection: return GrimCompanionTags::Companion_Mood_Affection;
	default: return FGameplayTag();
	}
}

GrimCompanionMath::EPetReaction GrimCompanionMath::DecidePet(bool bIsOwner, int32 PetsToday, int32 PetsPerDay)
{
	if (!bIsOwner)
	{
		return EPetReaction::Dodge;
	}
	return PetsToday < PetsPerDay ? EPetReaction::Accept : EPetReaction::TooMuch;
}

FString GrimCompanionMath::SanitizeName(const FString& Raw, int32 MaxLength)
{
	FString Clean;
	Clean.Reserve(Raw.Len());
	for (const TCHAR Ch : Raw)
	{
		if (Ch >= 32 && Ch != 127)
		{
			Clean.AppendChar(Ch);
		}
	}
	Clean.TrimStartAndEndInline();
	if (MaxLength > 0 && Clean.Len() > MaxLength)
	{
		Clean.LeftInline(MaxLength);
		Clean.TrimEndInline();
	}
	return Clean;
}

GrimCompanionMath::EMeetStep GrimCompanionMath::MeetStepFor(FName QuestId, int32 Step, FName MeetQuestId, int32 AppearStep, int32 FollowStep)
{
	if (QuestId != MeetQuestId)
	{
		return EMeetStep::None;
	}
	if (Step == FollowStep)
	{
		return EMeetStep::StartFollow;
	}
	if (Step == AppearStep)
	{
		return EMeetStep::Appear;
	}
	return EMeetStep::None;
}

const TCHAR* GrimCompanionMath::StateName(EGrimGemewState State)
{
	switch (State)
	{
	case EGrimGemewState::FirstNight: return TEXT("FirstNight");
	case EGrimGemewState::Follow: return TEXT("Follow");
	case EGrimGemewState::Wait: return TEXT("Wait");
	case EGrimGemewState::GiftGo: return TEXT("GiftGo");
	case EGrimGemewState::GiftPick: return TEXT("GiftPick");
	case EGrimGemewState::GiftReturn: return TEXT("GiftReturn");
	case EGrimGemewState::GiftDrop: return TEXT("GiftDrop");
	case EGrimGemewState::SleepBelly: return TEXT("SleepBelly");
	case EGrimGemewState::WakeUp: return TEXT("WakeUp");
	case EGrimGemewState::Campfire: return TEXT("Campfire");
	case EGrimGemewState::Dodge: return TEXT("Dodge");
	default: return TEXT("?");
	}
}

const TCHAR* GrimCompanionMath::FlyName(EGrimGemewFly Fly)
{
	switch (Fly)
	{
	case EGrimGemewFly::None: return TEXT("-");
	case EGrimGemewFly::TakeOff: return TEXT("TakeOff");
	case EGrimGemewFly::Forward: return TEXT("Forward");
	case EGrimGemewFly::Hover: return TEXT("Hover");
	case EGrimGemewFly::Glide: return TEXT("Glide");
	case EGrimGemewFly::Land: return TEXT("Land");
	default: return TEXT("?");
	}
}

const TCHAR* GrimCompanionMath::MoveName(EGrimGemewMove Move)
{
	switch (Move)
	{
	case EGrimGemewMove::Stay: return TEXT("Stay");
	case EGrimGemewMove::Walk: return TEXT("Walk");
	case EGrimGemewMove::Trot: return TEXT("Trot");
	case EGrimGemewMove::Run: return TEXT("Run");
	case EGrimGemewMove::Fly: return TEXT("Fly");
	case EGrimGemewMove::Escort: return TEXT("Escort");
	case EGrimGemewMove::HoverWater: return TEXT("HoverWater");
	case EGrimGemewMove::Glide: return TEXT("Glide");
	case EGrimGemewMove::Teleport: return TEXT("Teleport");
	default: return TEXT("?");
	}
}
