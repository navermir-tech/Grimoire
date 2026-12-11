#include "Factions/Hunters/GrimHunterCampTypes.h"
#include "UObject/Package.h"

namespace GrimHunterCampMath
{
	bool ParseMembers(const FString& Text, TArray<FGrimHunterCampMember>& Out, TArray<FString>& OutProblems)
	{
		TArray<FString> Parts;
		Text.ParseIntoArray(Parts, TEXT("|"), true);
		const int32 Before = Out.Num();
		for (FString Part : Parts)
		{
			Part.TrimStartAndEndInline();
			FString KindText, CountText;
			if (!Part.Split(TEXT(":"), &KindText, &CountText))
			{
				KindText = Part;
				CountText = TEXT("1");
			}
			KindText.TrimStartAndEndInline();
			CountText.TrimStartAndEndInline();
			FString MinText = CountText, MaxText = CountText;
			CountText.Split(TEXT("-"), &MinText, &MaxText);
			if (KindText.IsEmpty() || !MinText.IsNumeric() || !MaxText.IsNumeric())
			{
				OutProblems.Add(FString::Printf(TEXT("사냥꾼 줄 조각 '%s' 를 못 읽음(종류:수 또는 종류:최소-최대)"), *Part));
				continue;
			}
			FGrimHunterCampMember Member;
			Member.Kind = FName(*KindText);
			Member.Min = FMath::Max(0, FCString::Atoi(*MinText));
			Member.Max = FMath::Max(Member.Min, FCString::Atoi(*MaxText));
			if (Member.Max <= 0)
			{
				OutProblems.Add(FString::Printf(TEXT("사냥꾼 줄 조각 '%s' 의 수가 0"), *Part));
				continue;
			}
			Out.Add(Member);
		}
		return Out.Num() > Before;
	}

	TArray<FName> RollMembers(const TArray<FGrimHunterCampMember>& Members, FRandomStream& Rng)
	{
		TArray<FName> Result;
		for (const FGrimHunterCampMember& Member : Members)
		{
			const int32 Count = Member.Min >= Member.Max ? Member.Min : Rng.RandRange(Member.Min, Member.Max);
			for (int32 i = 0; i < Count; ++i)
			{
				Result.Add(Member.Kind);
			}
		}
		return Result;
	}

	FVector2D SpotOffset(int32 Index, int32 Count, float Radius, FRandomStream& Rng)
	{
		if (Count <= 1)
		{
			return FVector2D::ZeroVector;
		}
		// 첫째(표의 첫 줄 — 대형이면 대장)는 가운데 가까이, 나머지는 고리 위에 고르게
		if (Index == 0)
		{
			const float Angle = Rng.FRandRange(0.f, 2.f * PI);
			return FVector2D(FMath::Cos(Angle), FMath::Sin(Angle)) * Radius * 0.25f;
		}
		const int32 Ring = Count - 1;
		const float Angle = 2.f * PI * static_cast<float>(Index - 1) / static_cast<float>(Ring) + Rng.FRandRange(-0.25f, 0.25f);
		const float Distance = Radius * Rng.FRandRange(0.6f, 1.f);
		return FVector2D(FMath::Cos(Angle), FMath::Sin(Angle)) * Distance;
	}

	EGrimHunterCampAction Decide(const FGrimHunterCampState& State, double NowDays, float RespawnDays, float NearestPlayer, float UnfoldRadius, float FoldRadius, bool bQuestWants)
	{
		if (State.IsCleared())
		{
			const bool bDue = NowDays >= State.ClearedAtDays + FMath::Max(0.f, RespawnDays);
			return (bDue || bQuestWants) ? EGrimHunterCampAction::Respawn : EGrimHunterCampAction::None;
		}
		if (State.bUnfolded)
		{
			return NearestPlayer > FoldRadius ? EGrimHunterCampAction::Fold : EGrimHunterCampAction::None;
		}
		return NearestPlayer <= UnfoldRadius ? EGrimHunterCampAction::Unfold : EGrimHunterCampAction::None;
	}

	FName MakeEventName(const FString& Prefix, FName Name)
	{
		return FName(*(Prefix + Name.ToString()));
	}

	void Validate(const TArray<FGrimHunterCampDef>& Camps, const TFunctionRef<bool(FName)>& IsKnownKind, float DefaultUnfold, float DefaultFold, TArray<FString>& OutProblems)
	{
		for (const FGrimHunterCampDef& Camp : Camps)
		{
			const FString Name = Camp.Id.ToString();
			if (Camp.Row.Map.IsEmpty())
			{
				OutProblems.Add(FString::Printf(TEXT("%s: 맵이 비었다"), *Name));
			}
			if (Camp.Members.Num() == 0)
			{
				OutProblems.Add(FString::Printf(TEXT("%s: 사냥꾼 줄이 없다"), *Name));
			}
			for (const FGrimHunterCampMember& Member : Camp.Members)
			{
				if (!IsKnownKind(Member.Kind))
				{
					OutProblems.Add(FString::Printf(TEXT("%s: 종류 %s 가 Hunters.csv 에 없다"), *Name, *Member.Kind.ToString()));
				}
			}
			const float Unfold = Camp.Row.UnfoldRadius > 0.f ? Camp.Row.UnfoldRadius : DefaultUnfold;
			const float Fold = Camp.Row.FoldRadius > 0.f ? Camp.Row.FoldRadius : DefaultFold;
			if (Fold <= Unfold)
			{
				OutProblems.Add(FString::Printf(TEXT("%s: 접는 거리 %.0f 가 펴는 거리 %.0f 보다 커야 한다(경계에서 깜박임)"), *Name, Fold, Unfold));
			}
			if (Camp.Row.Radius * 2.f >= Unfold)
			{
				OutProblems.Add(FString::Printf(TEXT("%s: 반지름 %.0f 가 펴는 거리 %.0f 에 견줘 너무 크다"), *Name, Camp.Row.Radius, Unfold));
			}
		}
	}

	bool LoadFromCSV(const FString& CSV, TArray<FGrimHunterCampDef>& Out, TArray<FString>& OutProblems)
	{
		UDataTable* Table = NewObject<UDataTable>(GetTransientPackage(), MakeUniqueObjectName(GetTransientPackage(), UDataTable::StaticClass(), TEXT("DT_HunterCamps")));
		Table->RowStruct = FGrimHunterCampRow::StaticStruct();
		OutProblems.Append(Table->CreateTableFromCSVString(CSV));
		const int32 Before = Out.Num();
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FGrimHunterCampRow* Row = reinterpret_cast<const FGrimHunterCampRow*>(Pair.Value);
			if (!Row)
			{
				continue;
			}
			FGrimHunterCampDef& Def = Out.AddDefaulted_GetRef();
			Def.Id = Pair.Key;
			Def.Row = *Row;
			TArray<FString> MemberProblems;
			ParseMembers(Row->Hunters, Def.Members, MemberProblems);
			for (const FString& Problem : MemberProblems)
			{
				OutProblems.Add(FString::Printf(TEXT("%s: %s"), *Pair.Key.ToString(), *Problem));
			}
		}
		Table->MarkAsGarbage();
		return Out.Num() > Before;
	}
}
