#include "Enchant/GrimEnchantService.h"
#include "Enchant/GrimEnchantSettings.h"
#include "Base/GrimBaseSettings.h"
#include "Base/GrimEquipmentComponent.h"
#include "Core/GrimPlayerState.h"
#include "Items/GrimInventoryComponent.h"
#include "Items/GrimItemSettings.h"
#include "Magic/GrimCircleTypes.h"
#include "Magic/GrimMagicAttributeSet.h"
#include "Magic/GrimMagicEffects.h"
#include "Magic/GrimMagicTags.h"
#include "Magic/GrimProficiencySettings.h"
#include "Magic/GrimSpellAbility.h"
#include "AbilitySystemComponent.h"
#include "GameFramework/Pawn.h"

#define LOCTEXT_NAMESPACE "GrimEnchantService"

namespace GrimEnchantServiceLocal // 유니티 빌드 이름 충돌 방지
{
	UAbilitySystemComponent* GetASC(const UGrimEquipmentComponent& Equipment)
	{
		const AGrimPlayerState* PlayerState = Cast<AGrimPlayerState>(Equipment.GetOwner());
		return PlayerState ? PlayerState->GetAbilitySystemComponent() : nullptr;
	}
}

int32 GrimEnchantService::GetCircleOf(const UGrimEquipmentComponent& Equipment)
{
	return FMath::Max(1, UGrimSpellAbility::GetCasterCircle(GrimEnchantServiceLocal::GetASC(Equipment)));
}

FGrimEnchantSlotView GrimEnchantService::BuildView(const UGrimEquipmentComponent& Equipment, EGrimEquipSlot Slot, int32 Circle, int32 PlayerSeedOverride)
{
	const FGrimEnchantDatabase& Database = UGrimEnchantSettings::GetDatabase();
	const UGrimEnchantSettings* Settings = UGrimEnchantSettings::Get();
	FGrimEnchantSlotView View;
	View.Slot = Slot;
	View.Circle = FMath::Max(1, Circle);
	View.Item = Equipment.GetSlot(Slot);
	if (View.Item.IsEmpty())
	{
		View.Block = EGrimEnchantBlock::NoItem;
		return View;
	}
	View.Gear = UGrimBaseSettings::GetDatabase().FindEquipment(View.Item.ItemId);
	View.Existing = FGrimEnchantRef::ParseAll(View.Item.Enchantments);
	if (!View.Gear || View.Gear->Row.EnchantSlots <= 0)
	{
		View.Block = EGrimEnchantBlock::NotEnchantable;
		return View;
	}
	View.EnchantSlots = View.Gear->Row.EnchantSlots;
	View.FreeSlots = GrimEnchantMath::GetFreeSlots(View.EnchantSlots, View.Existing);
	const int32 CircleTier = FGrimCircleMath::GetMaxEnchantTier(UGrimProgressionSettings::GetCircleTable(), View.Circle, 1);
	View.MaxLevel = GrimEnchantMath::GetRollMaxLevel(Database, View.Gear->Row.MaxEnchantLevel, View.Gear->Row.Tier, CircleTier);
	if (UGrimEquipmentComponent::GetDurability(View.Item) <= 0.f)
	{
		View.Block = EGrimEnchantBlock::Broken;
		return View;
	}
	if (View.FreeSlots <= 0)
	{
		View.Block = EGrimEnchantBlock::SlotsFull;
		return View;
	}
	FGrimEnchantRollInput Input;
	Input.Slot = Slot;
	Input.Existing = View.Existing;
	Input.EnchantSlots = View.EnchantSlots;
	Input.MaxLevel = View.MaxLevel;
	Input.Seed = GrimEnchantMath::MakeRollSeed(PlayerSeedOverride != 0 ? PlayerSeedOverride : Equipment.GetEnchantSeed(), View.Item.ItemId, Slot, View.Existing.Num());
	Input.CandidateCount = Settings->CandidateCount;
	Input.BonusChance = Settings->BonusEnchantChance;
	View.Seed = Input.Seed;
	View.Candidates = GrimEnchantMath::RollCandidates(Database, Input);
	if (View.Candidates.IsEmpty())
	{
		View.Block = EGrimEnchantBlock::NoCandidate;
	}
	return View;
}

FGrimEnchantCost GrimEnchantService::GetCost(const FGrimEnchantRef& Ref)
{
	const FGrimEnchantDatabase& Database = UGrimEnchantSettings::GetDatabase();
	const UGrimEnchantSettings* Settings = UGrimEnchantSettings::Get();
	FGrimEnchantCost Cost;
	const FGrimEnchantLevel* Level = Database.FindLevel(Ref.Level);
	const FGrimEnchantDefinition* Def = Database.Find(Ref.Id);
	if (!Level || !Def)
	{
		return Cost;
	}
	Cost.Mana = Level->Row.ManaCost;
	Cost.StoneItem = Settings->StoneItem;
	Cost.StoneCount = Level->Row.OreCost;
	TArray<FString> Parts;
	if (Level->Row.OreCost > 0 && !Settings->StoneItem.IsNone())
	{
		Parts.Add(FString::Printf(TEXT("%s:%d"), *Settings->StoneItem.ToString(), Level->Row.OreCost));
	}
	const FString Material = Settings->GetMaterialFor(Def->Row.Element);
	if (Level->Row.MaterialCount > 0 && !Material.IsEmpty())
	{
		Parts.Add(FString::Printf(TEXT("%s:%d"), *Material, Level->Row.MaterialCount));
	}
	TArray<FString> Problems;
	FGrimItemDatabase::ParseInputs(FString::Join(Parts, TEXT("|")), Cost.Inputs, Problems);
	for (const FString& Problem : Problems)
	{
		UE_LOG(LogGrimEnchant, Warning, TEXT("각인 재료를 읽지 못했다(%s): %s"), *Ref.Id.ToString(), *Problem);
	}
	return Cost;
}

EGrimEnchantBlock GrimEnchantService::CheckCost(const FGrimEnchantCost& Cost, const TArray<FGrimItemInstance>& BagSlots, float Mana)
{
	if (Cost.StoneCount > 0 && FGrimInventoryModel::CountOf(BagSlots, Cost.StoneItem) < Cost.StoneCount)
	{
		return EGrimEnchantBlock::NotEnoughStone;
	}
	if (!FGrimSlotTransferMath::HasInputs(BagSlots, UGrimItemSettings::GetDatabase(), Cost.Inputs))
	{
		return EGrimEnchantBlock::NotEnoughMaterial;
	}
	if (!(Mana + KINDA_SMALL_NUMBER >= Cost.Mana))
	{
		return EGrimEnchantBlock::NotEnoughMana;
	}
	return EGrimEnchantBlock::Ok;
}

bool GrimEnchantService::IsNearTable(const AActor* PlayerState, const AActor* Table)
{
	const APlayerState* State = Cast<APlayerState>(PlayerState);
	const APawn* Pawn = State ? State->GetPawn() : nullptr;
	return Pawn && Table
		&& FVector::Dist(Pawn->GetActorLocation(), Table->GetActorLocation()) <= UGrimBaseSettings::Get()->StationOpenRadius + UGrimEnchantSettings::Get()->ReachExtra;
}

EGrimEnchantBlock GrimEnchantService::Enchant(UGrimEquipmentComponent& Equipment, const AActor* Table, EGrimEquipSlot Slot, int32 CandidateIndex, FName ExpectedId,
	bool bCheckReach, FGrimEnchantCandidate& OutApplied)
{
	OutApplied = FGrimEnchantCandidate();
	AActor* Owner = Equipment.GetOwner();
	if (!Owner || !Owner->HasAuthority())
	{
		return EGrimEnchantBlock::NoItem;
	}
	if (bCheckReach && !IsNearTable(Owner, Table))
	{
		return EGrimEnchantBlock::TooFar;
	}
	const FGrimEnchantSlotView View = BuildView(Equipment, Slot, GetCircleOf(Equipment));
	if (View.Block != EGrimEnchantBlock::Ok)
	{
		return View.Block;
	}
	if (!View.Candidates.IsValidIndex(CandidateIndex) || (!ExpectedId.IsNone() && View.Candidates[CandidateIndex].Visible.Id != ExpectedId))
	{
		return EGrimEnchantBlock::CandidateChanged;
	}
	const FGrimEnchantCandidate& Candidate = View.Candidates[CandidateIndex];
	UGrimInventoryComponent* Bag = UGrimInventoryComponent::FindForActor(Owner);
	UAbilitySystemComponent* ASC = GrimEnchantServiceLocal::GetASC(Equipment);
	if (!Bag || !ASC)
	{
		return EGrimEnchantBlock::NoItem;
	}
	const FGrimEnchantCost Cost = GetCost(Candidate.Visible);
	const float Mana = ASC->GetNumericAttribute(UGrimMagicAttributeSet::GetManaAttribute());
	const EGrimEnchantBlock CostBlock = CheckCost(Cost, Bag->GetSlots(), Mana);
	if (CostBlock != EGrimEnchantBlock::Ok)
	{
		return CostBlock;
	}

	// 값 내기: 가방 재료(작업대 제작과 같은 방식 — 사본에서 빼 보고 칸마다 뺀 만큼), 마나는 비용 GE.
	const TArray<FGrimItemInstance> Before = Bag->GetSlots();
	TArray<FGrimItemInstance> After = Before;
	if (!FGrimSlotTransferMath::ConsumeInputs(After, UGrimItemSettings::GetDatabase(), Cost.Inputs))
	{
		return EGrimEnchantBlock::NotEnoughMaterial;
	}
	for (int32 Index = 0; Index < Before.Num(); ++Index)
	{
		const int32 Removed = Before[Index].Count - (After.IsValidIndex(Index) && After[Index].ItemId == Before[Index].ItemId ? After[Index].Count : 0);
		if (!Before[Index].IsEmpty() && Removed > 0)
		{
			Bag->RemoveFromSlot(Index, Removed);
		}
	}
	if (Cost.Mana > 0.f)
	{
		const FGameplayEffectSpecHandle Spec = ASC->MakeOutgoingSpec(UGrimGE_SpellCost::StaticClass(), 1.f, ASC->MakeEffectContext());
		if (Spec.IsValid())
		{
			Spec.Data->SetSetByCallerMagnitude(GrimMagicTags::SetByCaller_ManaCost, -Cost.Mana);
			ASC->ApplyGameplayEffectSpecToSelf(*Spec.Data.Get());
		}
	}

	// 새기기: 보이는 것 + 숨은 덤, 그리고 씨앗을 바꾼다(다음 후보는 새로 — Q23).
	FGrimItemInstance Item = View.Item;
	Item.Enchantments.Add(Candidate.Visible.Encode());
	for (const FGrimEnchantRef& Bonus : Candidate.Bonus)
	{
		Item.Enchantments.Add(Bonus.Encode());
	}
	Equipment.AdvanceEnchantSeed();
	Equipment.SetSlotItem(Slot, Item);
	OutApplied = Candidate;
	UE_LOG(LogGrimEnchant, Log, TEXT("[Server] 각인 %s: %s 칸 %s ← %s(덤 %d) — 각인석 %d · 마나 %.0f"), *GetNameSafe(Owner), *View.Item.ItemId.ToString(),
		*StaticEnum<EGrimEquipSlot>()->GetNameStringByValue(static_cast<int64>(Slot)), *Candidate.Visible.Encode().ToString(), Candidate.Bonus.Num(), Cost.StoneCount, Cost.Mana);
	return EGrimEnchantBlock::Ok;
}

FText GrimEnchantService::ResultText(EGrimEnchantBlock Block, const FGrimEnchantCandidate& Applied)
{
	if (Block != EGrimEnchantBlock::Ok)
	{
		return GrimEnchantMath::BlockText(Block);
	}
	const FGrimEnchantDatabase& Database = UGrimEnchantSettings::GetDatabase();
	FString Text = FString::Printf(TEXT("「%s」을(를) 새겼다"), *GrimEnchantMath::ShortName(Database, Applied.Visible));
	for (const FGrimEnchantRef& Bonus : Applied.Bonus)
	{
		Text += FString::Printf(TEXT(" — 덤으로 「%s」도 붙었다"), *GrimEnchantMath::ShortName(Database, Bonus));
	}
	return FText::FromString(Text);
}

FString GrimEnchantService::DescribeItemEnchants(const FGrimItemInstance& Item)
{
	const FGrimEnchantDatabase& Database = UGrimEnchantSettings::GetDatabase();
	TArray<FString> Names;
	for (const FGrimEnchantRef& Ref : FGrimEnchantRef::ParseAll(Item.Enchantments))
	{
		Names.Add(GrimEnchantMath::ShortName(Database, Ref));
	}
	return FString::Join(Names, TEXT(" · "));
}

#undef LOCTEXT_NAMESPACE
