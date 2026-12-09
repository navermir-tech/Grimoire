#include "Enchant/GrimEnchantTypes.h"
#include "Engine/DataTable.h"
#include "UObject/Package.h"

DEFINE_LOG_CATEGORY(LogGrimEnchant);

namespace GrimEnchantStats
{
	const FName SpellPower(TEXT("SpellPower"));
	const FName DamageTaken(TEXT("DamageTaken"));
	const FName MaxHealth(TEXT("MaxHealth"));
	const FName HealthRegen(TEXT("HealthRegen"));
	const FName ColdResist(TEXT("ColdResist"));
	const FName HeatResist(TEXT("HeatResist"));
	const FName DiseaseResist(TEXT("DiseaseResist"));
	const FName MaxMana(TEXT("MaxMana"));
	const FName ManaCost(TEXT("ManaCost"));
	const FName ManaRegen(TEXT("ManaRegen"));
	const FName DurabilityWear(TEXT("DurabilityWear"));
	const FName BasicAttackPower(TEXT("BasicAttack.Power"));

	const TArray<FName>& GetElementKeys()
	{
		static const TArray<FName> Keys = {
			TEXT("Water"), TEXT("Ice"), TEXT("Fire"), TEXT("Wind"), TEXT("Earth"), TEXT("Plant"),
			TEXT("Holy"), TEXT("Light"), TEXT("Hex"), TEXT("Shadow"), TEXT("Arcane"),
		};
		return Keys;
	}

	FName PowerKey(FName Element)
	{
		return FName(*(Element.ToString() + TEXT(".Power")));
	}

	FName TakenKey(FName Element)
	{
		return FName(*(Element.ToString() + TEXT(".DamageTaken")));
	}

	bool IsSupported(FName Stat)
	{
		static const TSet<FName> Supported = []()
		{
			TSet<FName> Out = { SpellPower, DamageTaken, MaxHealth, HealthRegen, ColdResist, HeatResist, DiseaseResist, MaxMana, ManaCost, ManaRegen, DurabilityWear, BasicAttackPower };
			for (const FName Element : GetElementKeys())
			{
				Out.Add(PowerKey(Element));
				if (Element != TEXT("Arcane"))
				{
					Out.Add(TakenKey(Element));
				}
			}
			return Out;
		}();
		return Supported.Contains(Stat);
	}
}

// ───────────────────────── 인챈트 하나 ─────────────────────────

FName FGrimEnchantRef::Encode() const
{
	return FName(*FString::Printf(TEXT("%s:%d"), *Id.ToString(), Level));
}

bool FGrimEnchantRef::Parse(FName Encoded, FGrimEnchantRef& Out)
{
	if (Encoded.IsNone())
	{
		return false;
	}
	const FString Text = Encoded.ToString();
	FString Left, Right;
	if (Text.Split(TEXT(":"), &Left, &Right, ESearchCase::CaseSensitive, ESearchDir::FromEnd) && Right.IsNumeric())
	{
		Out = FGrimEnchantRef(FName(*Left), FMath::Max(1, FCString::Atoi(*Right)));
	}
	else
	{
		Out = FGrimEnchantRef(Encoded, 1);
	}
	return Out.IsValid();
}

TArray<FGrimEnchantRef> FGrimEnchantRef::ParseAll(const TArray<FName>& Encoded)
{
	TArray<FGrimEnchantRef> Out;
	for (const FName Name : Encoded)
	{
		FGrimEnchantRef Ref;
		if (Parse(Name, Ref))
		{
			Out.Add(Ref);
		}
	}
	return Out;
}

float FGrimEnchantDefinition::GetValue(int32 Level) const
{
	if (Values.IsEmpty())
	{
		return 0.f;
	}
	return Values[FMath::Clamp(Level, 1, Values.Num()) - 1];
}

FText FGrimEnchantDefinition::GetDisplayName() const
{
	return FText::FromString(Row.DisplayName.IsEmpty() ? Id.ToString() : Row.DisplayName);
}

// ───────────────────────── 표 ─────────────────────────

FString FGrimEnchantDatabase::GetLevelText(int32 Level) const
{
	const FGrimEnchantLevel* Found = FindLevel(Level);
	return Found && !Found->Row.DisplayName.IsEmpty() ? Found->Row.DisplayName : FString::FromInt(Level);
}

int32 FGrimEnchantDatabase::CountEnabled() const
{
	int32 Count = 0;
	for (const TPair<FName, FGrimEnchantDefinition>& Pair : Enchants)
	{
		Count += Pair.Value.Row.bEnabled ? 1 : 0;
	}
	return Count;
}

namespace GrimEnchantTypesLocal // 유니티 빌드 이름 충돌 방지
{
	UDataTable* MakeTable(UScriptStruct* RowStruct, const TCHAR* BaseName, const FString& CSV, TArray<FString>& OutProblems)
	{
		UDataTable* Table = NewObject<UDataTable>(GetTransientPackage(), MakeUniqueObjectName(GetTransientPackage(), UDataTable::StaticClass(), BaseName));
		Table->RowStruct = RowStruct;
		if (CSV.IsEmpty())
		{
			OutProblems.Add(FString::Printf(TEXT("%s: 표가 비었다"), BaseName));
			return Table;
		}
		for (const FString& Problem : Table->CreateTableFromCSVString(CSV))
		{
			OutProblems.Add(FString::Printf(TEXT("%s: %s"), BaseName, *Problem));
		}
		return Table;
	}

	/** 빈칸이면 false */
	bool ParseNumber(const FString& Text, float& Out)
	{
		const FString Trimmed = Text.TrimStartAndEnd();
		if (Trimmed.IsEmpty())
		{
			return false;
		}
		Out = FCString::Atof(*Trimmed);
		return true;
	}
}

bool FGrimEnchantDatabase::BuildFromCSV(const FString& EnchantsCSV, const FString& LevelsCSV, FGrimEnchantDatabase& Out, TArray<FString>& OutProblems)
{
	using namespace GrimEnchantTypesLocal;
	Out = FGrimEnchantDatabase();
	const int32 ProblemsBefore = OutProblems.Num();

	// 단계: 1 부터 빈틈없이
	const UDataTable* LevelTable = MakeTable(FGrimEnchantLevelRow::StaticStruct(), TEXT("DT_EnchantLevels"), LevelsCSV, OutProblems);
	TMap<int32, FGrimEnchantLevelRow> LevelRows;
	for (const TPair<FName, uint8*>& Pair : LevelTable->GetRowMap())
	{
		const FString Name = Pair.Key.ToString();
		if (!Name.IsNumeric())
		{
			OutProblems.Add(FString::Printf(TEXT("단계 표: 줄 이름 %s 가 숫자가 아니다"), *Name));
			continue;
		}
		LevelRows.Add(FCString::Atoi(*Name), *reinterpret_cast<const FGrimEnchantLevelRow*>(Pair.Value));
	}
	for (int32 Level = 1; LevelRows.Contains(Level); ++Level)
	{
		FGrimEnchantLevel& Added = Out.Levels.AddDefaulted_GetRef();
		Added.Level = Level;
		Added.Row = LevelRows[Level];
	}
	if (Out.Levels.Num() != LevelRows.Num())
	{
		OutProblems.Add(TEXT("단계 표: 단계가 1 부터 빈틈없이 이어지지 않는다"));
	}

	// 인챈트
	const UDataTable* EnchantTable = MakeTable(FGrimEnchantRow::StaticStruct(), TEXT("DT_Enchants"), EnchantsCSV, OutProblems);
	const UEnum* SlotEnum = StaticEnum<EGrimEquipSlot>();
	for (const TPair<FName, uint8*>& Pair : EnchantTable->GetRowMap())
	{
		FGrimEnchantDefinition Def;
		Def.Id = Pair.Key;
		Def.Row = *reinterpret_cast<const FGrimEnchantRow*>(Pair.Value);
		const FString Label = Def.Id.ToString();

		const FString* TierTexts[] = { &Def.Row.Tier1, &Def.Row.Tier2, &Def.Row.Tier3 };
		for (int32 Level = 1; Level <= Def.Row.MaxLevel; ++Level)
		{
			float Value = 0.f;
			if (Level > UE_ARRAY_COUNT(TierTexts) || !ParseNumber(*TierTexts[Level - 1], Value))
			{
				OutProblems.Add(FString::Printf(TEXT("%s: 최고 단계 %d 인데 Tier%d 값이 없다"), *Label, Def.Row.MaxLevel, Level));
				break;
			}
			Def.Values.Add(Value);
		}
		if (Def.Row.MaxLevel > Out.Levels.Num())
		{
			OutProblems.Add(FString::Printf(TEXT("%s: 최고 단계 %d 가 단계 표(%d)보다 높다"), *Label, Def.Row.MaxLevel, Out.Levels.Num()));
		}
		Def.bHasCap = ParseNumber(Def.Row.StackCap, Def.StackCap);
		Def.StackCap = FMath::Abs(Def.StackCap);

		TArray<FString> SlotNames;
		Def.Row.Slots.ParseIntoArray(SlotNames, TEXT("|"));
		for (const FString& SlotName : SlotNames)
		{
			const int64 Value = SlotEnum->GetValueByNameString(SlotName.TrimStartAndEnd());
			if (Value == INDEX_NONE || Value >= static_cast<int64>(EGrimEquipSlot::Count))
			{
				OutProblems.Add(FString::Printf(TEXT("%s: 모르는 부위 %s"), *Label, *SlotName));
				continue;
			}
			Def.SlotMask |= 1u << static_cast<uint32>(Value);
		}
		TArray<FString> StatNames;
		Def.Row.Stat.ParseIntoArray(StatNames, TEXT("|"));
		for (const FString& StatName : StatNames)
		{
			const FName Stat(*StatName.TrimStartAndEnd());
			Def.Stats.Add(Stat);
			// 끈 줄은 효과 코드가 아직 없어도 된다(오픈 베타 뒤에 켠다).
			if (Def.Row.bEnabled && !GrimEnchantStats::IsSupported(Stat))
			{
				OutProblems.Add(FString::Printf(TEXT("%s: 켠 줄인데 능력치 %s 의 효과 코드가 없다"), *Label, *StatName));
			}
		}
		if (Def.Row.bEnabled && Def.SlotMask == 0)
		{
			OutProblems.Add(FString::Printf(TEXT("%s: 붙는 부위가 없다"), *Label));
		}
		Out.Order.Add(Def.Id);
		Out.Enchants.Add(Def.Id, MoveTemp(Def));
	}
	return OutProblems.Num() == ProblemsBefore;
}
