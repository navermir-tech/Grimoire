#include "Creatures/Boss/GrimBossMath.h"

DEFINE_LOG_CATEGORY(LogGrimBoss);

FGrimBossHitLedger::FEntry& FGrimBossHitLedger::Get(const void* Source, uint64 Frame)
{
	FEntry& Entry = Entries.FindOrAdd(Source);
	if (Entry.Frame != Frame)
	{
		Entry = FEntry();
		Entry.Frame = Frame;
	}
	if (Entries.Num() > 32)
	{
		// 지난 프레임의 것은 쓸모없다 — 오래 싸워도 쌓이지 않게
		for (auto It = Entries.CreateIterator(); It; ++It)
		{
			if (It->Value.Frame != Frame)
			{
				It.RemoveCurrent();
			}
		}
	}
	return Entries.FindChecked(Source);
}

void FGrimBossHitLedger::NoteDamage(const void* Source, float Amount, uint64 Frame)
{
	if (Amount > 0.f)
	{
		Get(Source, Frame).Pending += Amount;
	}
}

FGrimBossHitResult FGrimBossHitLedger::NoteHit(const void* Source, uint64 Frame, bool bHorn, bool bExposed, float Multiplier)
{
	FGrimBossHitResult Result;
	FEntry& Entry = Get(Source, Frame);
	const float Damage = Entry.Pending;
	Entry.Pending = 0.f;
	if (Damage <= 0.f)
	{
		return Result; // 피해 없는 자극(막힘 · 피해 0 인 마법)
	}
	const float Extra = FMath::Max(0.f, Multiplier - 1.f);
	if (!bHorn)
	{
		if (Entry.bHorn)
		{
			Result.Refund = Damage; // 뿔이 먼저 맞은 같은 마법
		}
		else
		{
			Entry.bBody = true;
			Entry.BodyDamage += Damage;
		}
		return Result;
	}
	if (Entry.bBody)
	{
		// 몸이 먼저 맞은 같은 마법 — 뿔 몫은 돌려주고, 드러났으면 몸 몫에 배율만 더한다
		Result.Refund = Damage;
		if (bExposed && !Entry.bBonusGiven)
		{
			Result.Bonus = Entry.BodyDamage * Extra;
			Entry.bBonusGiven = true;
		}
	}
	else if (bExposed)
	{
		Result.Bonus = Damage * Extra;
		Entry.bBonusGiven = true;
	}
	Entry.bHorn = true;
	return Result;
}

float FGrimBossMath::HealthScaleFor(const TArray<FGrimBossHealthPoint>& Points, int32 Players)
{
	if (Points.IsEmpty())
	{
		return 1.f;
	}
	TArray<FGrimBossHealthPoint> Sorted = Points;
	Sorted.Sort([](const FGrimBossHealthPoint& A, const FGrimBossHealthPoint& B) { return A.Players < B.Players; });
	if (Players <= Sorted[0].Players)
	{
		return Sorted[0].Scale;
	}
	for (int32 Index = 1; Index < Sorted.Num(); ++Index)
	{
		const FGrimBossHealthPoint& Low = Sorted[Index - 1];
		const FGrimBossHealthPoint& High = Sorted[Index];
		if (Players <= High.Players)
		{
			const float Alpha = High.Players > Low.Players ? static_cast<float>(Players - Low.Players) / (High.Players - Low.Players) : 1.f;
			return FMath::Lerp(Low.Scale, High.Scale, Alpha);
		}
	}
	return Sorted.Last().Scale;
}

int32 FGrimBossMath::ChooseAttack(const TArray<FGrimBossAttack>& Attacks, float Distance, bool bEnraged, int32 AttackCount)
{
	for (int32 Index = 0; Index < Attacks.Num(); ++Index)
	{
		const FGrimBossAttack& Attack = Attacks[Index];
		if ((Attack.bEnragedOnly && !bEnraged) || Distance < Attack.MinRange || Distance > Attack.MaxRange)
		{
			continue;
		}
		if (Attack.Every > 0 && AttackCount % Attack.Every != Attack.Every - 1)
		{
			continue;
		}
		return Index;
	}
	return INDEX_NONE;
}

float FGrimBossMath::BeamYawAt(const FGrimBossAttack& Attack, float Elapsed)
{
	const float Alpha = Attack.ActiveSeconds > 0.f ? FMath::Clamp((Elapsed - Attack.WindupSeconds) / Attack.ActiveSeconds, 0.f, 1.f) : 1.f;
	return Attack.Sweep * (1.f - 2.f * Alpha);
}

bool FGrimBossMath::IsInBeam(const FVector& Origin, float YawDegrees, const FVector& Point, float Range, float HalfWidthDegrees, float Pad)
{
	const FVector2D To(Point.X - Origin.X, Point.Y - Origin.Y);
	const float Distance = To.Size();
	if (Distance > Range + Pad)
	{
		return false;
	}
	if (Distance <= Pad)
	{
		return true;
	}
	const float Toward = FMath::RadiansToDegrees(FMath::Atan2(To.Y, To.X));
	const float Off = FMath::Abs(FMath::FindDeltaAngleDegrees(YawDegrees, Toward));
	return Off <= HalfWidthDegrees + FMath::RadiansToDegrees(FMath::Atan2(Pad, Distance));
}
