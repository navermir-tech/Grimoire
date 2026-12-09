#include "Enchant/GrimEnchantMath.h"
#include "Math/RandomStream.h"
#include "Misc/Crc.h"

#define LOCTEXT_NAMESPACE "GrimEnchantMath"

namespace GrimEnchantMathLocal // 유니티 빌드 이름 충돌 방지
{
	/** 가중치로 하나 고른다(풀에서 빼지 않는다). 풀이 비면 INDEX_NONE */
	int32 PickWeighted(const TArray<TPair<FName, float>>& Pool, FRandomStream& Stream)
	{
		float Total = 0.f;
		for (const TPair<FName, float>& Entry : Pool)
		{
			Total += Entry.Value;
		}
		if (Pool.IsEmpty() || Total <= 0.f)
		{
			return INDEX_NONE;
		}
		float Roll = Stream.FRandRange(0.f, Total);
		for (int32 Index = 0; Index < Pool.Num(); ++Index)
		{
			Roll -= Pool[Index].Value;
			if (Roll < 0.f)
			{
				return Index;
			}
		}
		return Pool.Num() - 1;
	}

	TArray<TPair<FName, float>> MakePool(const FGrimEnchantDatabase& Database, EGrimEquipSlot Slot, const TArray<FGrimEnchantRef>& Existing, const TSet<FName>& Skip)
	{
		TArray<TPair<FName, float>> Pool;
		for (const FName Id : Database.Order)
		{
			const FGrimEnchantDefinition* Def = Database.Find(Id);
			if (Def && !Skip.Contains(Id) && GrimEnchantMath::IsEligible(*Def, Slot, Existing, Database))
			{
				Pool.Emplace(Id, Def->Row.RollWeight);
			}
		}
		return Pool;
	}
}

uint32 GrimEnchantMath::MakeRollSeed(int32 PlayerSeed, FName ItemId, EGrimEquipSlot Slot, int32 ExistingCount)
{
	// FName 해시는 프로세스마다 달라 글자 CRC 를 쓴다(서버 · 클라이언트가 같은 후보를 봐야 한다).
	uint32 Seed = HashCombine(static_cast<uint32>(PlayerSeed), FCrc::StrCrc32(*ItemId.ToString()));
	Seed = HashCombine(Seed, static_cast<uint32>(Slot));
	return HashCombine(Seed, static_cast<uint32>(ExistingCount));
}

int32 GrimEnchantMath::NextPlayerSeed(int32 PlayerSeed)
{
	const int32 Next = static_cast<int32>(HashCombine(static_cast<uint32>(PlayerSeed), 0x9E3779B9u));
	return Next != 0 ? Next : 1;
}

int32 GrimEnchantMath::GetRollMaxLevel(const FGrimEnchantDatabase& Database, int32 GearMaxLevel, int32 GearTier, int32 CircleMaxTier)
{
	int32 MaxLevel = FMath::Min3(GearMaxLevel, CircleMaxTier, Database.GetLevelCount());
	while (MaxLevel > 0)
	{
		const FGrimEnchantLevel* Level = Database.FindLevel(MaxLevel);
		if (Level && GearTier >= Level->Row.MinGearTier)
		{
			break;
		}
		--MaxLevel;
	}
	return FMath::Max(0, MaxLevel);
}

int32 GrimEnchantMath::GetFreeSlots(int32 EnchantSlots, const TArray<FGrimEnchantRef>& Existing)
{
	return FMath::Max(0, EnchantSlots - Existing.Num());
}

bool GrimEnchantMath::IsEligible(const FGrimEnchantDefinition& Def, EGrimEquipSlot Slot, const TArray<FGrimEnchantRef>& Existing, const FGrimEnchantDatabase& Database)
{
	if (!Def.CanRollOnTable() || !Def.CanGoOn(Slot) || Def.GetMaxLevel() <= 0)
	{
		return false;
	}
	for (const FGrimEnchantRef& Have : Existing)
	{
		if (Have.Id == Def.Id)
		{
			return false;
		}
		const FGrimEnchantDefinition* HaveDef = Database.Find(Have.Id);
		if (HaveDef && !Def.Row.ExclusiveGroup.IsNone() && HaveDef->Row.ExclusiveGroup == Def.Row.ExclusiveGroup)
		{
			return false;
		}
	}
	return true;
}

TArray<TPair<FName, TArray<FName>>> GrimEnchantMath::GetGroupExclusions(const FGrimEnchantDatabase& Database, EGrimEquipSlot Slot, const TArray<FGrimEnchantRef>& Existing)
{
	TArray<TPair<FName, TArray<FName>>> Out;
	for (const FGrimEnchantRef& Have : Existing)
	{
		const FGrimEnchantDefinition* HaveDef = Database.Find(Have.Id);
		if (!HaveDef || HaveDef->Row.ExclusiveGroup.IsNone())
		{
			continue;
		}
		TArray<FName> Blocked;
		for (const FName Id : Database.Order)
		{
			const FGrimEnchantDefinition* Def = Database.Find(Id);
			if (Def && Id != Have.Id && Def->CanRollOnTable() && Def->CanGoOn(Slot) && Def->Row.ExclusiveGroup == HaveDef->Row.ExclusiveGroup)
			{
				Blocked.Add(Id);
			}
		}
		if (!Blocked.IsEmpty())
		{
			Out.Emplace(HaveDef->Row.ExclusiveGroup, MoveTemp(Blocked));
		}
	}
	return Out;
}

bool GrimEnchantMath::HasConflict(const FGrimEnchantDatabase& Database, const TArray<FGrimEnchantRef>& Enchants)
{
	TSet<FName> Ids;
	TSet<FName> Groups;
	for (const FGrimEnchantRef& Ref : Enchants)
	{
		bool bAlready = false;
		Ids.Add(Ref.Id, &bAlready);
		if (bAlready)
		{
			return true;
		}
		const FGrimEnchantDefinition* Def = Database.Find(Ref.Id);
		if (Def && !Def->Row.ExclusiveGroup.IsNone())
		{
			Groups.Add(Def->Row.ExclusiveGroup, &bAlready);
			if (bAlready)
			{
				return true;
			}
		}
	}
	return false;
}

TArray<FGrimEnchantCandidate> GrimEnchantMath::RollCandidates(const FGrimEnchantDatabase& Database, const FGrimEnchantRollInput& Input)
{
	using namespace GrimEnchantMathLocal;
	TArray<FGrimEnchantCandidate> Out;
	const int32 Free = GetFreeSlots(Input.EnchantSlots, Input.Existing);
	if (Input.MaxLevel <= 0 || Free <= 0)
	{
		return Out;
	}
	FRandomStream Stream(static_cast<int32>(Input.Seed));
	TSet<FName> Shown;
	for (int32 Index = 0; Index < Input.CandidateCount; ++Index)
	{
		const TArray<TPair<FName, float>> Pool = MakePool(Database, Input.Slot, Input.Existing, Shown);
		const int32 Picked = PickWeighted(Pool, Stream);
		if (Picked == INDEX_NONE)
		{
			break;
		}
		const FGrimEnchantDefinition& Def = *Database.Find(Pool[Picked].Key);
		Shown.Add(Def.Id);
		// 첫째 Ⅰ · 둘째 Ⅱ · 셋째부터 허용되는 가장 높은 단계(스펙 「후보 3개」).
		const int32 Wanted = Index == 0 ? 1 : Index == 1 ? 2 : Input.MaxLevel;
		FGrimEnchantCandidate& Candidate = Out.AddDefaulted_GetRef();
		Candidate.Visible = FGrimEnchantRef(Def.Id, FMath::Clamp(Wanted, 1, FMath::Min(Input.MaxLevel, Def.GetMaxLevel())));

		// 숨은 덤: 남는 빈칸마다(보이는 것 이하 단계, 같은 이름 · 묶음 피함).
		TArray<FGrimEnchantRef> WithVisible = Input.Existing;
		WithVisible.Add(Candidate.Visible);
		for (int32 Extra = 1; Extra < Free; ++Extra)
		{
			if (Stream.FRand() >= Input.BonusChance)
			{
				continue;
			}
			const TArray<TPair<FName, float>> BonusPool = MakePool(Database, Input.Slot, WithVisible, TSet<FName>());
			const int32 BonusPick = PickWeighted(BonusPool, Stream);
			if (BonusPick == INDEX_NONE)
			{
				break;
			}
			const FGrimEnchantDefinition& BonusDef = *Database.Find(BonusPool[BonusPick].Key);
			const int32 BonusLevel = FMath::Min(Stream.RandRange(1, Candidate.Visible.Level), BonusDef.GetMaxLevel());
			const FGrimEnchantRef Bonus(BonusDef.Id, FMath::Max(1, BonusLevel));
			Candidate.Bonus.Add(Bonus);
			WithVisible.Add(Bonus);
		}
	}
	return Out;
}

FGrimEnchantTotals GrimEnchantMath::SumPlayerStats(const FGrimEnchantDatabase& Database, const TArray<TArray<FGrimEnchantRef>>& PerItem)
{
	TMap<FName, float> ById;
	for (const TArray<FGrimEnchantRef>& Item : PerItem)
	{
		for (const FGrimEnchantRef& Ref : Item)
		{
			const FGrimEnchantDefinition* Def = Database.Find(Ref.Id);
			if (Def && Def->Row.bEnabled && Def->Row.Scope == EGrimEnchantScope::Player)
			{
				ById.FindOrAdd(Ref.Id) += Def->GetValue(Ref.Level);
			}
		}
	}
	FGrimEnchantTotals Totals;
	for (const FName Id : Database.Order) // 표 순서로(더하는 순서가 늘 같게)
	{
		const float* Sum = ById.Find(Id);
		if (!Sum)
		{
			continue;
		}
		const FGrimEnchantDefinition& Def = *Database.Find(Id);
		const float Capped = Def.bHasCap ? FMath::Clamp(*Sum, -Def.StackCap, Def.StackCap) : *Sum;
		for (const FName Stat : Def.Stats)
		{
			Totals.Stats.FindOrAdd(Stat) += Capped;
		}
	}
	return Totals;
}

float GrimEnchantMath::GetOutgoingScale(float ElementPowerPercent, float SpellPowerPercent)
{
	return FMath::Max(0.f, 1.f + (ElementPowerPercent + SpellPowerPercent) / 100.f);
}

float GrimEnchantMath::GetIncomingScale(float ElementTakenPercent, float AllTakenPercent, float MaxReduction)
{
	const float Scale = FMath::Max(0.f, 1.f + ElementTakenPercent / 100.f) * FMath::Max(0.f, 1.f + AllTakenPercent / 100.f);
	return FMath::Max(Scale, 1.f - FMath::Clamp(MaxReduction, 0.f, 1.f));
}

float GrimEnchantMath::GetItemWearScale(const FGrimEnchantDatabase& Database, const TArray<FGrimEnchantRef>& Enchants)
{
	float Percent = 0.f;
	for (const FGrimEnchantRef& Ref : Enchants)
	{
		const FGrimEnchantDefinition* Def = Database.Find(Ref.Id);
		if (Def && Def->Row.bEnabled && Def->Row.Scope == EGrimEnchantScope::Item && Def->Stats.Contains(GrimEnchantStats::DurabilityWear))
		{
			Percent += Def->GetValue(Ref.Level);
		}
	}
	return FMath::Max(0.f, 1.f + Percent / 100.f);
}

FString GrimEnchantMath::FormatValue(float Value)
{
	const float Abs = FMath::Abs(Value);
	if (FMath::IsNearlyEqual(Abs, FMath::RoundToFloat(Abs), 1e-3f))
	{
		return FString::FromInt(FMath::RoundToInt(Abs));
	}
	FString Text = FString::Printf(TEXT("%.2f"), Abs);
	while (Text.EndsWith(TEXT("0")))
	{
		Text.LeftChopInline(1);
	}
	return Text;
}

FString GrimEnchantMath::FillDescription(const FString& Description, float Value)
{
	const FString Number = FormatValue(Value);
	FString Out;
	for (int32 Index = 0; Index < Description.Len(); ++Index)
	{
		const TCHAR Char = Description[Index];
		const TCHAR Prev = Index > 0 ? Description[Index - 1] : TEXT(' ');
		const TCHAR Next = Index + 1 < Description.Len() ? Description[Index + 1] : TEXT(' ');
		const bool bPrevOk = Prev == TEXT('+') || Prev == TEXT('-') || Prev == 0x2212 || Prev == TEXT(' ');
		const bool bNextOk = Next == TEXT('%') || Next == TEXT(' ') || Next == TEXT(')') || Next == TEXT(',');
		if (Char == TEXT('n') && bPrevOk && bNextOk)
		{
			Out += Number;
		}
		else
		{
			Out.AppendChar(Char);
		}
	}
	return Out;
}

FString GrimEnchantMath::ShortName(const FGrimEnchantDatabase& Database, const FGrimEnchantRef& Ref)
{
	const FGrimEnchantDefinition* Def = Database.Find(Ref.Id);
	const FString Name = Def ? Def->GetDisplayName().ToString() : Ref.Id.ToString();
	return FString::Printf(TEXT("%s %s"), *Name, *Database.GetLevelText(Ref.Level));
}

FString GrimEnchantMath::Describe(const FGrimEnchantDatabase& Database, const FGrimEnchantRef& Ref, const FString& GroupDisplayName)
{
	const FGrimEnchantDefinition* Def = Database.Find(Ref.Id);
	if (!Def)
	{
		return Ref.Id.ToString();
	}
	FString Text = FString::Printf(TEXT("%s — %s"), *ShortName(Database, Ref), *FillDescription(Def->Row.Description, Def->GetValue(Ref.Level)));
	if (!Def->Row.ExclusiveGroup.IsNone() && !GroupDisplayName.IsEmpty())
	{
		Text += FString::Printf(TEXT(" 〔%s 묶음 — 하나만〕"), *GroupDisplayName);
	}
	return Text;
}

FText GrimEnchantMath::BlockText(EGrimEnchantBlock Block)
{
	switch (Block)
	{
	case EGrimEnchantBlock::Ok: return LOCTEXT("Ok", "새길 수 있다");
	case EGrimEnchantBlock::NoItem: return LOCTEXT("NoItem", "그 칸에 장비가 없다");
	case EGrimEnchantBlock::NotEnchantable: return LOCTEXT("NotEnchantable", "이 장비에는 인챈트를 새길 수 없다");
	case EGrimEnchantBlock::Broken: return LOCTEXT("Broken", "다 닳은 장비에는 새길 수 없다 — 먼저 고친다");
	case EGrimEnchantBlock::SlotsFull: return LOCTEXT("SlotsFull", "인챈트 칸이 다 찼다");
	case EGrimEnchantBlock::NoCandidate: return LOCTEXT("NoCandidate", "붙일 수 있는 인챈트가 없다");
	case EGrimEnchantBlock::CandidateChanged: return LOCTEXT("Changed", "후보가 바뀌었다 — 화면을 다시 본다");
	case EGrimEnchantBlock::NotEnoughStone: return LOCTEXT("Stone", "각인석이 모자란다");
	case EGrimEnchantBlock::NotEnoughMaterial: return LOCTEXT("Material", "재료가 모자란다");
	case EGrimEnchantBlock::NotEnoughMana: return LOCTEXT("Mana", "마나가 모자란다");
	case EGrimEnchantBlock::TooFar: return LOCTEXT("Far", "각인대가 너무 멀다");
	default: return FText::GetEmpty();
	}
}

#undef LOCTEXT_NAMESPACE
