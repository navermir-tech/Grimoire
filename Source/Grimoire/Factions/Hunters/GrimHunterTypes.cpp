#include "Factions/Hunters/GrimHunterTypes.h"
#include "Serialization/Csv/CsvParser.h"

DEFINE_LOG_CATEGORY(LogGrimHunters);

namespace GrimHunterTags
{
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(State_Shielded, "State.Shielded", "방어막을 폈다 — 사냥꾼 투사체가 막힌다(스쿠툼 자리, M7)");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Spell_Hunter_Fire, "Spell.Hunter.Fire", "사냥꾼 불 볼트");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Spell_Hunter_Wind, "Spell.Hunter.Wind", "사냥꾼 바람 볼트");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Spell_Hunter_Dark, "Spell.Hunter.Dark", "사냥꾼(대장) 어둠 볼트");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Cooldown_Spell_Hunter, "Cooldown.Spell.Hunter", "사냥꾼 마법 — 쉬는 시간은 Hunters.csv 가 정하고 이 태그는 정의 칸을 채울 뿐");
}

const FString& FGrimHunterDef::GetLine(EGrimHunterLine Line) const
{
	static const FString Empty;
	switch (Line)
	{
	case EGrimHunterLine::Alert: return LineAlert;
	case EGrimHunterLine::Lost: return LineLost;
	case EGrimHunterLine::Enrage: return LineEnrage;
	case EGrimHunterLine::Down: return LineDown;
	default: return Empty;
	}
}

namespace GrimHunterMath
{
	bool UpdateReturnWatch(FGrimHunterReturnWatch& Watch, float HomeDistance, double Now, float StuckSeconds, float ProgressDistance)
	{
		if (StuckSeconds <= 0.f)
		{
			return false;
		}
		if (Watch.BestDistance < 0.f || HomeDistance < Watch.BestDistance - FMath::Max(0.f, ProgressDistance))
		{
			Watch.BestDistance = HomeDistance;
			Watch.Since = Now;
			return false;
		}
		return Now - Watch.Since >= StuckSeconds;
	}

	FGrimHunterDecision Decide(const FGrimHunterDef& Def, const FGrimHunterSenses& S, float AlertSeconds, float HomeArriveRadius, float LeashReengageMargin,
		float StrandedWarpClearRadius)
	{
		FGrimHunterDecision D;
		D.State = S.State;
		if (S.State == EGrimHunterState::Down || S.HealthRatio <= 0.f)
		{
			D.State = EGrimHunterState::Down;
			D.Move = EGrimHunterMove::Hold;
			return D;
		}

		// 폭주(대장): 체력이 처음 문턱 아래로 — 한 번. 싸우던 중이 아니어도(맞아서 내려간 것이니) 싸움으로.
		if (Def.EnrageHealthRatio > 0.f && !S.bEnraged && S.HealthRatio <= Def.EnrageHealthRatio)
		{
			D.bEnrage = true;
			D.Line = EGrimHunterLine::Enrage;
		}

		const bool bBeyondLeash = Def.LeashRadius > 0.f && S.HomeDistance > Def.LeashRadius;
		// 돌아가다 다시 싸우는 문턱 — 줄보다 여유만큼 안쪽(줄 끝에서 0.25초마다 싸움 ↔ 돌아감이 오가던 것, 12-06 플레이테스트)
		const bool bInsideReengage = Def.LeashRadius <= 0.f || S.HomeDistance <= FMath::Max(0.f, Def.LeashRadius - FMath::Max(0.f, LeashReengageMargin));
		auto EnterFight = [&D, &Def, &S]()
		{
			D.State = EGrimHunterState::Fight;
			D.bCallMinions = Def.WantsMinions(S.bMinionsCalled, S.HealthRatio);
		};
		auto EnterReturn = [&D]()
		{
			D.State = EGrimHunterState::Return;
			D.Move = EGrimHunterMove::GoHome;
			if (D.Line == EGrimHunterLine::None)
			{
				D.Line = EGrimHunterLine::Lost;
			}
		};

		switch (S.State)
		{
		case EGrimHunterState::Patrol:
			if (S.bHasTarget && S.bProvoked)
			{
				// 맞았으면 알아챔 없이 바로
				EnterFight();
				D.Move = EGrimHunterMove::Approach;
			}
			else if (S.bHasTarget && S.bTargetVisible)
			{
				D.State = EGrimHunterState::Alert;
				D.Move = EGrimHunterMove::Hold;
				if (D.Line == EGrimHunterLine::None)
				{
					D.Line = EGrimHunterLine::Alert;
				}
			}
			else
			{
				D.Move = EGrimHunterMove::Wander;
			}
			break;

		case EGrimHunterState::Alert:
			if (!S.bHasTarget)
			{
				D.State = EGrimHunterState::Patrol;
				D.Move = EGrimHunterMove::Wander;
			}
			else if (S.StateSeconds >= AlertSeconds || S.bProvoked)
			{
				EnterFight();
				D.Move = EGrimHunterMove::Hold;
			}
			else
			{
				D.Move = EGrimHunterMove::Hold;
			}
			break;

		case EGrimHunterState::Fight:
		{
			// 잠긴 싸움 방 안에서는 대상이 아예 없을 때만 돌아간다 — 기둥 뒤로 8 초 못 봤다고 방 안 집으로 가 싸움이 멎던 것(12-11 신전 E1 표본 Low4 · Mid3)
			const bool bLost = !S.bHasTarget
				|| (!S.bArenaLocked && !S.bTargetVisible && !S.bProvoked && (S.SecondsSinceSeen < 0.f || S.SecondsSinceSeen >= Def.LoseSightSeconds));
			// 갇힌 사냥꾼은 줄을 넘어도 돌아가지 않는다 — 돌아갈 길이 없어 싸움 ↔ 돌아감만 오간다(12-12 C3 일곱째 판)
			if (bLost || (bBeyondLeash && !S.bArenaLocked && !S.bStranded))
			{
				EnterReturn();
				break;
			}
			// 싸우는 중 체력이 MinionHealthRatio 아래로 — 그때 부하를 부른다(한 번)
			D.bCallMinions = Def.WantsMinions(S.bMinionsCalled, S.HealthRatio);
			if (S.bCasting)
			{
				D.Move = EGrimHunterMove::Hold;
			}
			else if (S.bCombatBlocked)
			{
				// 전투 금지 구역 — 쏘지 않고 그 자리에서 기다린다
				D.Move = EGrimHunterMove::Hold;
			}
			else if (S.bCastReady && S.bTargetVisible && S.TargetDistance <= Def.AttackRange)
			{
				D.bCast = true;
				D.Move = EGrimHunterMove::Hold;
			}
			else if (!S.bTargetVisible || S.TargetDistance > Def.KeepMax)
			{
				D.Move = EGrimHunterMove::Approach;
			}
			else if (S.TargetDistance < Def.KeepMin)
			{
				D.Move = EGrimHunterMove::Retreat;
			}
			else
			{
				D.Move = EGrimHunterMove::Strafe;
			}
			break;
		}

		case EGrimHunterState::Return:
			// 갇힌 사냥꾼은 맞으면 줄과 상관없이 다시 싸운다 — 곁의 플레이어에게 맞고도 서 있기만 하던 것(12-12 C3 일곱째 판)
			if (S.bHasTarget && (S.bArenaLocked || (S.bProvoked && (bInsideReengage || S.bStranded))))
			{
				EnterFight();
				D.Move = EGrimHunterMove::Approach;
			}
			else if (S.HomeDistance <= HomeArriveRadius)
			{
				D.State = EGrimHunterState::Patrol;
				D.Move = EGrimHunterMove::Wander;
			}
			else if (S.bStranded && (S.NearestPlayerDistance < 0.f || S.NearestPlayerDistance > StrandedWarpClearRadius))
			{
				// 돌아갈 길이 없다 — 보는 플레이어가 없을 때 집 자리로 옮겨 순찰
				D.bWarpHome = true;
				D.State = EGrimHunterState::Patrol;
				D.Move = EGrimHunterMove::Wander;
			}
			else
			{
				D.Move = EGrimHunterMove::GoHome;
			}
			break;

		default:
			break;
		}
		// 폭주는 싸움으로 끌어낸다(대상이 있으면)
		if (D.bEnrage && S.bHasTarget && (D.State == EGrimHunterState::Patrol || D.State == EGrimHunterState::Alert) )
		{
			EnterFight();
		}
		return D;
	}

	int32 ChooseTarget(EGrimHunterCreaturePolicy Policy, const TArray<FGrimHunterCandidate>& Candidates)
	{
		auto Nearest = [&Candidates](TFunctionRef<bool(const FGrimHunterCandidate&)> Filter)
		{
			int32 Best = INDEX_NONE;
			for (int32 Index = 0; Index < Candidates.Num(); ++Index)
			{
				if (Filter(Candidates[Index]) && (Best == INDEX_NONE || Candidates[Index].Distance < Candidates[Best].Distance))
				{
					Best = Index;
				}
			}
			return Best;
		};
		// 1. 나를 친 이
		int32 Pick = Nearest([](const FGrimHunterCandidate& C) { return C.bProvoker; });
		if (Pick != INDEX_NONE)
		{
			return Pick;
		}
		// 2. 지금 대상(잠깐 가려져도 놓지 않는다 — 놓치는 것은 Decide 가 정한다)
		Pick = Nearest([](const FGrimHunterCandidate& C) { return C.bCurrent; });
		if (Pick != INDEX_NONE)
		{
			return Pick;
		}
		// 3. 종류의 규칙
		if (Policy == EGrimHunterCreaturePolicy::NearestFirst)
		{
			Pick = Nearest([](const FGrimHunterCandidate& C) { return C.bCreature && C.bVisible; });
			if (Pick != INDEX_NONE)
			{
				return Pick;
			}
		}
		return Nearest([](const FGrimHunterCandidate& C) { return !C.bCreature && C.bVisible; });
	}

	bool CanSee(const FGrimHunterDef& Def, float Distance, float AngleDegrees, bool bLineClear, bool bIgnoreAngle)
	{
		if (!bLineClear || Distance > Def.SightRadius)
		{
			return false;
		}
		return bIgnoreAngle || Distance <= Def.HearRadius || AngleDegrees <= Def.SightAngle * 0.5f;
	}

	EGrimHunterHit ClassifyHit(bool bTargetIsHunter, bool bTargetShielded)
	{
		if (bTargetIsHunter)
		{
			return EGrimHunterHit::PassThrough;
		}
		return bTargetShielded ? EGrimHunterHit::Blocked : EGrimHunterHit::Normal;
	}

	float GetWindup(const FGrimHunterDef& Def, bool bEnraged)
	{
		return FMath::Max(0.f, Def.CastWindup * (bEnraged ? Def.EnrageWindupScale : 1.f));
	}

	float GetCooldown(const FGrimHunterDef& Def, bool bEnraged)
	{
		return FMath::Max(0.f, Def.CastCooldown * (bEnraged ? Def.EnrageCooldownScale : 1.f));
	}

	float GetDamage(const FGrimHunterDef& Def, bool bEnraged)
	{
		return FMath::Max(0.f, Def.Damage * (bEnraged ? Def.EnrageDamageScale : 1.f));
	}

	TArray<FGrimHunterLootEntry> ParseBelongings(const FString& Text, TArray<FString>* OutProblems)
	{
		TArray<FGrimHunterLootEntry> Out;
		TArray<FString> Cells;
		Text.ParseIntoArray(Cells, TEXT("|"), true);
		for (const FString& RawCell : Cells)
		{
			const FString Cell = RawCell.TrimStartAndEnd();
			TArray<FString> Parts;
			Cell.ParseIntoArray(Parts, TEXT(":"), false);
			if (Parts.Num() < 1 || Parts[0].TrimStartAndEnd().IsEmpty())
			{
				if (OutProblems) { OutProblems->Add(FString::Printf(TEXT("소지품 칸을 못 읽음: '%s'"), *Cell)); }
				continue;
			}
			FGrimHunterLootEntry Entry;
			Entry.Item = FName(*Parts[0].TrimStartAndEnd());
			if (Parts.Num() >= 2)
			{
				FString Low;
				FString High;
				if (Parts[1].Split(TEXT("-"), &Low, &High))
				{
					Entry.Min = FCString::Atoi(*Low);
					Entry.Max = FCString::Atoi(*High);
				}
				else
				{
					Entry.Min = Entry.Max = FCString::Atoi(*Parts[1]);
				}
			}
			if (Parts.Num() >= 3)
			{
				Entry.Chance = FCString::Atof(*Parts[2]);
			}
			if (Entry.Min < 1 || Entry.Max < Entry.Min || Entry.Chance < 0.f || Entry.Chance > 1.f)
			{
				if (OutProblems) { OutProblems->Add(FString::Printf(TEXT("소지품 칸의 수가 이상함: '%s'"), *Cell)); }
				Entry.Min = FMath::Max(1, Entry.Min);
				Entry.Max = FMath::Max(Entry.Min, Entry.Max);
				Entry.Chance = FMath::Clamp(Entry.Chance, 0.f, 1.f);
			}
			Out.Add(Entry);
		}
		return Out;
	}

	TArray<FGrimHunterLootDrop> RollLoot(const FGrimHunterLootRow& Row, FRandomStream& Rng, FName SolItem, TFunctionRef<bool(FName)> IsKnownItem, TArray<FName>* OutSkipped)
	{
		TArray<FGrimHunterLootDrop> Out;
		auto Add = [&Out, &IsKnownItem, OutSkipped](FName Item, int32 Count)
		{
			if (Count <= 0 || Item.IsNone())
			{
				return;
			}
			if (!IsKnownItem(Item))
			{
				if (OutSkipped) { OutSkipped->AddUnique(Item); }
				return;
			}
			for (FGrimHunterLootDrop& Existing : Out)
			{
				if (Existing.Item == Item)
				{
					Existing.Count += Count;
					return;
				}
			}
			Out.Add({ Item, Count });
		};
		// 굴리는 차례를 늘 같게 — 같은 씨앗이면 같은 결과(빠진 이름이 있어도 굴림 수는 같다)
		const float SolRoll = Rng.FRand();
		const int32 SolCount = Rng.RandRange(FMath::Min(Row.SolMin, Row.SolMax), FMath::Max(Row.SolMin, Row.SolMax));
		if (SolRoll < Row.SolChance)
		{
			Add(SolItem, SolCount);
		}
		for (const FGrimHunterLootEntry& Entry : Row.Belongings)
		{
			const float Roll = Rng.FRand();
			const int32 Count = Rng.RandRange(Entry.Min, Entry.Max);
			if (Roll < Entry.Chance)
			{
				Add(Entry.Item, Count);
			}
		}
		const float BookRoll = Rng.FRand();
		const int32 BookIndex = Row.Skillbooks.Num() > 0 ? Rng.RandRange(0, Row.Skillbooks.Num() - 1) : INDEX_NONE;
		if (BookIndex != INDEX_NONE && BookRoll < Row.SkillbookChance)
		{
			Add(Row.Skillbooks[BookIndex], 1);
		}
		return Out;
	}

	namespace Local
	{
		struct FColumns
		{
			TMap<FString, int32> Index;

			void Read(const TArray<const TCHAR*>& Header)
			{
				for (int32 Column = 0; Column < Header.Num(); ++Column)
				{
					Index.Add(FString(Header[Column]).TrimStartAndEnd(), Column);
				}
			}

			FString Get(const TArray<const TCHAR*>& Row, const TCHAR* Name) const
			{
				const int32* Column = Index.Find(Name);
				return Column && Row.IsValidIndex(*Column) ? FString(Row[*Column]).TrimStartAndEnd() : FString();
			}

			float GetFloat(const TArray<const TCHAR*>& Row, const TCHAR* Name, float Default) const
			{
				const FString Text = Get(Row, Name);
				return Text.IsEmpty() ? Default : FCString::Atof(*Text);
			}

			int32 GetInt(const TArray<const TCHAR*>& Row, const TCHAR* Name, int32 Default) const
			{
				const FString Text = Get(Row, Name);
				return Text.IsEmpty() ? Default : FCString::Atoi(*Text);
			}

			bool Has(const TCHAR* Name) const { return Index.Contains(Name); }
		};

		FName NameOrNone(const FString& Text)
		{
			return Text.IsEmpty() || Text == TEXT("-") ? NAME_None : FName(*Text);
		}
	}

	bool ParseHuntersCSV(const FString& CSV, TMap<FName, FGrimHunterDef>& Out, TArray<FString>& OutProblems)
	{
		const FCsvParser Parser(CSV);
		const FCsvParser::FRows& Rows = Parser.GetRows();
		if (Rows.Num() < 2)
		{
			OutProblems.Add(TEXT("Hunters.csv 에 줄이 없다"));
			return false;
		}
		Local::FColumns C;
		C.Read(Rows[0]);
		for (const TCHAR* Required : { TEXT("Name"), TEXT("Role"), TEXT("MaxHealth"), TEXT("Spells"), TEXT("Damage"), TEXT("Loot") })
		{
			if (!C.Has(Required))
			{
				OutProblems.Add(FString::Printf(TEXT("Hunters.csv 에 %s 칸이 없다"), Required));
			}
		}
		for (int32 RowIndex = 1; RowIndex < Rows.Num(); ++RowIndex)
		{
			const TArray<const TCHAR*>& Row = Rows[RowIndex];
			const FString Name = C.Get(Row, TEXT("Name"));
			if (Name.IsEmpty())
			{
				continue;
			}
			FGrimHunterDef Def;
			Def.Id = FName(*Name);
			Def.DisplayName = C.Get(Row, TEXT("DisplayName"));
			const FString Role = C.Get(Row, TEXT("Role"));
			if (Role == TEXT("Tracker")) { Def.Role = EGrimHunterRole::Tracker; }
			else if (Role == TEXT("Butcher")) { Def.Role = EGrimHunterRole::Butcher; }
			else if (Role == TEXT("Officer")) { Def.Role = EGrimHunterRole::Officer; }
			else { OutProblems.Add(FString::Printf(TEXT("%s: Role '%s' 을(를) 모른다"), *Name, *Role)); }

			Def.MaxHealth = C.GetFloat(Row, TEXT("MaxHealth"), Def.MaxHealth);
			Def.WalkSpeed = C.GetFloat(Row, TEXT("WalkSpeed"), Def.WalkSpeed);
			Def.RunSpeed = C.GetFloat(Row, TEXT("RunSpeed"), Def.RunSpeed);
			Def.SightRadius = C.GetFloat(Row, TEXT("SightRadius"), Def.SightRadius);
			Def.SightAngle = C.GetFloat(Row, TEXT("SightAngle"), Def.SightAngle);
			Def.HearRadius = C.GetFloat(Row, TEXT("HearRadius"), Def.HearRadius);
			Def.LoseSightSeconds = C.GetFloat(Row, TEXT("LoseSightSeconds"), Def.LoseSightSeconds);
			Def.LeashRadius = C.GetFloat(Row, TEXT("LeashRadius"), Def.LeashRadius);
			Def.PatrolRadius = C.GetFloat(Row, TEXT("PatrolRadius"), Def.PatrolRadius);
			Def.KeepMin = C.GetFloat(Row, TEXT("KeepMin"), Def.KeepMin);
			Def.KeepMax = C.GetFloat(Row, TEXT("KeepMax"), Def.KeepMax);
			Def.AttackRange = C.GetFloat(Row, TEXT("AttackRange"), Def.AttackRange);
			C.Get(Row, TEXT("Spells")).ParseIntoArray(Def.Spells, TEXT("|"), true);
			for (FString& Spell : Def.Spells)
			{
				Spell.TrimStartAndEndInline();
			}
			Def.Damage = C.GetFloat(Row, TEXT("Damage"), Def.Damage);
			Def.CastWindup = C.GetFloat(Row, TEXT("CastWindup"), Def.CastWindup);
			Def.CastCooldown = C.GetFloat(Row, TEXT("CastCooldown"), Def.CastCooldown);
			const FString Creatures = C.Get(Row, TEXT("Creatures"));
			Def.Creatures = Creatures == TEXT("NearestFirst") ? EGrimHunterCreaturePolicy::NearestFirst : EGrimHunterCreaturePolicy::Ignore;
			if (!Creatures.IsEmpty() && Creatures != TEXT("NearestFirst") && Creatures != TEXT("Ignore"))
			{
				OutProblems.Add(FString::Printf(TEXT("%s: Creatures '%s' 을(를) 모른다"), *Name, *Creatures));
			}
			Def.ShockImmuneSeconds = FMath::Max(0.f, C.GetFloat(Row, TEXT("ShockImmuneSeconds"), 0.f));
			Def.EnrageHealthRatio = C.GetFloat(Row, TEXT("EnrageHealthRatio"), 0.f);
			Def.EnrageCooldownScale = C.GetFloat(Row, TEXT("EnrageCooldownScale"), 1.f);
			Def.EnrageDamageScale = C.GetFloat(Row, TEXT("EnrageDamageScale"), 1.f);
			Def.EnrageWindupScale = C.GetFloat(Row, TEXT("EnrageWindupScale"), 1.f);
			Def.MinionKind = Local::NameOrNone(C.Get(Row, TEXT("MinionKind")));
			Def.MinionCount = C.GetInt(Row, TEXT("MinionCount"), 0);
			Def.MinionCountSolo = C.GetInt(Row, TEXT("MinionCountSolo"), -1);
			Def.MinionHealthRatio = FMath::Clamp(C.GetFloat(Row, TEXT("MinionHealthRatio"), 1.f), 0.f, 1.f);
			Def.BodyElement = Local::NameOrNone(C.Get(Row, TEXT("BodyElement")));
			Def.AppearanceRule = Local::NameOrNone(C.Get(Row, TEXT("AppearanceRule")));
			Def.ClothPrimary = Local::NameOrNone(C.Get(Row, TEXT("ClothPrimary")));
			Def.ClothSecondary = Local::NameOrNone(C.Get(Row, TEXT("ClothSecondary")));
			Def.Circle = C.GetInt(Row, TEXT("Circle"), Def.Circle);
			Def.WandElement = C.Get(Row, TEXT("WandElement"));
			const FString Glow = C.Get(Row, TEXT("GlowColor"));
			if (!Glow.IsEmpty())
			{
				Def.GlowColor = FLinearColor::FromSRGBColor(FColor::FromHex(Glow));
			}
			Def.LineAlert = C.Get(Row, TEXT("LineAlert"));
			Def.LineLost = C.Get(Row, TEXT("LineLost"));
			Def.LineEnrage = C.Get(Row, TEXT("LineEnrage"));
			Def.LineDown = C.Get(Row, TEXT("LineDown"));
			Def.Loot = Local::NameOrNone(C.Get(Row, TEXT("Loot")));

			if (Def.MaxHealth <= 0.f) { OutProblems.Add(FString::Printf(TEXT("%s: MaxHealth 가 0 이하"), *Name)); }
			if (Def.Spells.IsEmpty()) { OutProblems.Add(FString::Printf(TEXT("%s: Spells 가 비었다"), *Name)); }
			if (Def.KeepMin > Def.KeepMax) { OutProblems.Add(FString::Printf(TEXT("%s: KeepMin > KeepMax"), *Name)); }
			if (Def.CastWindup < 0.f || Def.CastCooldown < 0.f) { OutProblems.Add(FString::Printf(TEXT("%s: 시전 시간이 음수"), *Name)); }
			if (Out.Contains(Def.Id)) { OutProblems.Add(FString::Printf(TEXT("%s: 줄이 둘"), *Name)); }
			Out.Add(Def.Id, Def);
		}
		// 부하 종류가 표에 있나
		for (const TPair<FName, FGrimHunterDef>& Pair : Out)
		{
			if ((Pair.Value.MinionCount > 0 || Pair.Value.MinionCountSolo > 0) && !Out.Contains(Pair.Value.MinionKind))
			{
				OutProblems.Add(FString::Printf(TEXT("%s: 부하 %s 가 표에 없다"), *Pair.Key.ToString(), *Pair.Value.MinionKind.ToString()));
			}
		}
		return Out.Num() > 0;
	}

	bool ParseLootCSV(const FString& CSV, TMap<FName, FGrimHunterLootRow>& Out, TArray<FString>& OutProblems)
	{
		const FCsvParser Parser(CSV);
		const FCsvParser::FRows& Rows = Parser.GetRows();
		if (Rows.Num() < 2)
		{
			OutProblems.Add(TEXT("HunterLoot.csv 에 줄이 없다"));
			return false;
		}
		Local::FColumns C;
		C.Read(Rows[0]);
		for (int32 RowIndex = 1; RowIndex < Rows.Num(); ++RowIndex)
		{
			const TArray<const TCHAR*>& Row = Rows[RowIndex];
			const FString Name = C.Get(Row, TEXT("Name"));
			if (Name.IsEmpty())
			{
				continue;
			}
			FGrimHunterLootRow Loot;
			Loot.Id = FName(*Name);
			Loot.SolMin = C.GetInt(Row, TEXT("SolMin"), 0);
			Loot.SolMax = C.GetInt(Row, TEXT("SolMax"), Loot.SolMin);
			Loot.SolChance = C.GetFloat(Row, TEXT("SolChance"), 0.f);
			TArray<FString> Problems;
			Loot.Belongings = ParseBelongings(C.Get(Row, TEXT("Belongings")), &Problems);
			for (const FString& Problem : Problems)
			{
				OutProblems.Add(FString::Printf(TEXT("%s: %s"), *Name, *Problem));
			}
			TArray<FString> Books;
			C.Get(Row, TEXT("Skillbook")).ParseIntoArray(Books, TEXT("|"), true);
			for (const FString& Book : Books)
			{
				Loot.Skillbooks.Add(FName(*Book.TrimStartAndEnd()));
			}
			Loot.SkillbookChance = C.GetFloat(Row, TEXT("SkillbookChance"), 0.f);
			if (Loot.SolMin < 0 || Loot.SolMax < Loot.SolMin) { OutProblems.Add(FString::Printf(TEXT("%s: 솔 범위가 이상함"), *Name)); }
			if (Loot.SkillbookChance > 0.f && Loot.Skillbooks.IsEmpty()) { OutProblems.Add(FString::Printf(TEXT("%s: 책 확률은 있는데 책이 없다"), *Name)); }
			Out.Add(Loot.Id, Loot);
		}
		return Out.Num() > 0;
	}

	const TCHAR* StateName(EGrimHunterState State)
	{
		switch (State)
		{
		case EGrimHunterState::Patrol: return TEXT("Patrol");
		case EGrimHunterState::Alert: return TEXT("Alert");
		case EGrimHunterState::Fight: return TEXT("Fight");
		case EGrimHunterState::Return: return TEXT("Return");
		case EGrimHunterState::Down: return TEXT("Down");
		default: return TEXT("?");
		}
	}

	const TCHAR* MoveName(EGrimHunterMove Move)
	{
		switch (Move)
		{
		case EGrimHunterMove::Hold: return TEXT("Hold");
		case EGrimHunterMove::Wander: return TEXT("Wander");
		case EGrimHunterMove::Approach: return TEXT("Approach");
		case EGrimHunterMove::Retreat: return TEXT("Retreat");
		case EGrimHunterMove::Strafe: return TEXT("Strafe");
		case EGrimHunterMove::GoHome: return TEXT("GoHome");
		default: return TEXT("?");
		}
	}
}
