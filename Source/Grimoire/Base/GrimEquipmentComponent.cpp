#include "Base/GrimEquipmentComponent.h"
#include "Base/GrimBaseEffects.h"
#include "Enchant/GrimEnchantEffects.h"
#include "Enchant/GrimEnchantMath.h"
#include "Enchant/GrimEnchantService.h"
#include "Enchant/GrimEnchantSettings.h"
#include "Base/GrimBaseSettings.h"
#include "Base/GrimBaseTags.h"
#include "Core/GrimPlayerState.h"
#include "Core/Cheats/GrimCheatTags.h"
#include "Items/GrimInventoryComponent.h"
#include "Items/GrimItemSettings.h"
#include "Items/GrimItemStatics.h"
#include "Magic/GrimSpellAbility.h"
#include "Magic/GrimCastFailure.h"
#include "Magic/GrimProficiencySettings.h"
#include "Progression/GrimSkillTreeComponent.h"
#include "Survival/GrimSurvivalTickEffect.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "AbilitySystemComponent.h"
#include "GameplayEffectExtension.h"
#include "GameFramework/Pawn.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

const FName UGrimEquipmentComponent::ComponentName(TEXT("GrimEquipment"));

namespace GrimEquipmentLocal // 유니티 빌드에서 이름이 부딪히지 않게
{
	const FGrimItemInstance EmptyEquipmentSlot;

	bool IsArmorSlot(EGrimEquipSlot Slot)
	{
		return Slot >= EGrimEquipSlot::Head && Slot <= EGrimEquipSlot::Feet;
	}

	bool IsAccessorySlot(EGrimEquipSlot Slot)
	{
		return Slot == EGrimEquipSlot::Ring || Slot == EGrimEquipSlot::Necklace;
	}
}

UGrimEquipmentComponent::UGrimEquipmentComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
	Slots.SetNum(static_cast<int32>(EGrimEquipSlot::Count));
}

UGrimEquipmentComponent* UGrimEquipmentComponent::FindForActor(const AActor* Actor)
{
	const APlayerState* PlayerState = Cast<APlayerState>(Actor);
	if (!PlayerState)
	{
		if (const APawn* Pawn = Cast<APawn>(Actor))
		{
			PlayerState = Pawn->GetPlayerState();
		}
		else if (const AController* Controller = Cast<AController>(Actor))
		{
			PlayerState = Controller->PlayerState;
		}
	}
	return PlayerState ? PlayerState->FindComponentByClass<UGrimEquipmentComponent>() : nullptr;
}

void UGrimEquipmentComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(UGrimEquipmentComponent, Slots, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(UGrimEquipmentComponent, EnchantSeed, COND_OwnerOnly);
}

void UGrimEquipmentComponent::OnRep_Slots()
{
	Slots.SetNum(static_cast<int32>(EGrimEquipSlot::Count));
	OnEquipmentChanged.Broadcast(this);
}

const FGrimItemInstance& UGrimEquipmentComponent::GetSlot(EGrimEquipSlot Slot) const
{
	const int32 Index = static_cast<int32>(Slot);
	return Slots.IsValidIndex(Index) ? Slots[Index] : GrimEquipmentLocal::EmptyEquipmentSlot;
}

float UGrimEquipmentComponent::GetMaxDurability(const FGrimItemInstance& Item)
{
	const FGrimEquipmentDefinition* Def = UGrimBaseSettings::GetDatabase().FindEquipment(Item.ItemId);
	if (!Def)
	{
		return -1.f;
	}
	const UGrimBaseSettings* Settings = UGrimBaseSettings::Get();
	return FGrimDurabilityMath::GetEquipmentMax(Def->Row.MaxDurability, Item.RepairCount, Settings->EquipmentMaxLossPerRepair, Settings->EquipmentMinMaxFraction);
}

float UGrimEquipmentComponent::GetDurability(const FGrimItemInstance& Item)
{
	const float Max = GetMaxDurability(Item);
	if (Max < 0.f)
	{
		return -1.f;
	}
	// 음수 = 새것(가득) — 만들 때 · 콘솔로 받을 때 따로 정하지 않아도 된다.
	return Item.Durability < 0.f ? Max : FMath::Min(Item.Durability, Max);
}

bool UGrimEquipmentComponent::IsWandBroken() const
{
	const FGrimItemInstance& Wand = GetSlot(EGrimEquipSlot::Wand);
	return !Wand.IsEmpty() && GetDurability(Wand) <= 0.f;
}

bool UGrimEquipmentComponent::IsWandMissing() const
{
	return GetSlot(EGrimEquipSlot::Wand).IsEmpty();
}

int32 UGrimEquipmentComponent::GiveStartingEquipment()
{
	int32 Given = 0;
	for (const FName& ItemId : UGrimBaseSettings::Get()->StartingEquipment)
	{
		const FGrimEquipmentDefinition* Def = UGrimBaseSettings::GetDatabase().FindEquipment(ItemId);
		const int32 Index = Def ? static_cast<int32>(Def->Row.Slot) : INDEX_NONE;
		if (!Slots.IsValidIndex(Index))
		{
			UE_LOG(LogGrimBase, Warning, TEXT("[Server] 시작 장비 %s 가 장비 표에 없다"), *ItemId.ToString());
			continue;
		}
		if (Slots[Index].IsEmpty())
		{
			Slots[Index] = FGrimItemInstance(ItemId, 1);
			++Given;
		}
	}
	if (Given > 0)
	{
		UE_LOG(LogGrimBase, Log, TEXT("[Server] %s 시작 장비 %d개를 입혔다"), *GetNameSafe(GetOwner()), Given);
	}
	return Given;
}

UAbilitySystemComponent* UGrimEquipmentComponent::GetASC() const
{
	const AGrimPlayerState* PlayerState = Cast<AGrimPlayerState>(GetOwner());
	return PlayerState ? PlayerState->GetAbilitySystemComponent() : nullptr;
}

void UGrimEquipmentComponent::BeginPlay()
{
	Super::BeginPlay();
	Slots.SetNum(static_cast<int32>(EGrimEquipSlot::Count));
	if (!GetOwner() || !GetOwner()->HasAuthority())
	{
		return;
	}
	// 처음 들어온 플레이어의 시작 장비(Q71 기본 완드). 세이브가 있으면 곧 ReadSaveData 가 칸을 통째로 바꾼다.
	GiveStartingEquipment();
	if (EnchantSeed == 0)
	{
		SetEnchantSeed(FMath::Rand());
	}
	BindASC();
	if (!CommittedHandle.IsValid())
	{
		GetWorld()->GetTimerManager().SetTimer(BindTimer, FTimerDelegate::CreateWeakLambda(this, [this]()
		{
			BindASC();
			if (CommittedHandle.IsValid())
			{
				GetWorld()->GetTimerManager().ClearTimer(BindTimer);
			}
		}), 0.5f, true);
	}
	GetWorld()->GetTimerManager().SetTimer(AccessoryTimer, this, &ThisClass::TickAccessories, UGrimBaseSettings::Get()->AccessoryWearIntervalSeconds, true);
}

void UGrimEquipmentComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(AccessoryTimer);
		World->GetTimerManager().ClearTimer(BindTimer);
	}
	if (UAbilitySystemComponent* ASC = GetASC())
	{
		ASC->AbilityCommittedCallbacks.Remove(CommittedHandle);
		ASC->GetGameplayAttributeValueChangeDelegate(UGrimVitalAttributeSet::GetHealthAttribute()).Remove(HealthHandle);
	}
	Super::EndPlay(EndPlayReason);
}

void UGrimEquipmentComponent::BindASC()
{
	UAbilitySystemComponent* ASC = GetASC();
	if (!ASC || CommittedHandle.IsValid())
	{
		return;
	}
	CommittedHandle = ASC->AbilityCommittedCallbacks.AddUObject(this, &ThisClass::HandleAbilityCommitted);
	HealthHandle = ASC->GetGameplayAttributeValueChangeDelegate(UGrimVitalAttributeSet::GetHealthAttribute()).AddUObject(this, &ThisClass::HandleHealthChanged);
	RefreshEffects();
}

namespace GrimEquipmentLocal
{
	/** 성장 트리 효과 키(SkillTreeNodes.csv 의 Effects) */
	const FName WandDurabilityEffectKey(TEXT("Wand.Durability"));
}

void UGrimEquipmentComponent::HandleAbilityCommitted(UGameplayAbility* Ability)
{
	// 완드는 시전할 때 닳는다(기본 공격 포함 — 마법 어빌리티면).
	if (!GetOwner()->HasAuthority() || !Cast<UGrimSpellAbility>(Ability))
	{
		return;
	}
	const FGrimItemInstance& Wand = GetSlot(EGrimEquipSlot::Wand);
	if (const FGrimEquipmentDefinition* Def = UGrimBaseSettings::GetDatabase().FindEquipment(Wand.ItemId))
	{
		// 성장 트리 「완드 다루기」 · 「완드 손질」(Wand.Durability −5 · −10 %)이 덜 닳게 한다(Q288)
		const UGrimSkillTreeComponent* SkillTree = UGrimSkillTreeComponent::FindFor(GetOwner());
		const float DurabilityPercent = SkillTree ? SkillTree->GetEffectValue(GrimEquipmentLocal::WandDurabilityEffectKey) : 0.f;
		Wear(EGrimEquipSlot::Wand, FGrimDurabilityMath::GetWandWear(Def->Row.WearPerUse, DurabilityPercent));
	}
}

void UGrimEquipmentComponent::HandleHealthChanged(const FOnAttributeChangeData& Data)
{
	if (!GetOwner()->HasAuthority() || Data.NewValue >= Data.OldValue)
	{
		return;
	}
	// 배고픔 · 체온 같은 생존 틱으로 줄어든 것은 「맞은」 것이 아니다.
	if (Data.GEModData)
	{
		const UGameplayEffect* Def = Data.GEModData->EffectSpec.Def;
		if (Def && (Def->IsA<UGrimSurvivalTickEffect>() || Def->IsA<UGrimSurvivalExtraTickEffect>() || Def->IsA<UGrimSurvivalPenaltyEffect>()))
		{
			return;
		}
	}
	const float Damage = Data.OldValue - Data.NewValue;
	const UGrimBaseSettings* Settings = UGrimBaseSettings::Get();
	for (int32 Index = static_cast<int32>(EGrimEquipSlot::Head); Index <= static_cast<int32>(EGrimEquipSlot::Feet); ++Index)
	{
		if (const FGrimEquipmentDefinition* Def = UGrimBaseSettings::GetDatabase().FindEquipment(Slots[Index].ItemId))
		{
			Wear(static_cast<EGrimEquipSlot>(Index), FGrimDurabilityMath::GetArmorWear(Damage, Def->Row.WearPerUse, Settings->ArmorWearDamageUnit));
		}
	}
}

void UGrimEquipmentComponent::TickAccessories()
{
	for (const EGrimEquipSlot Slot : { EGrimEquipSlot::Ring, EGrimEquipSlot::Necklace })
	{
		if (const FGrimEquipmentDefinition* Def = UGrimBaseSettings::GetDatabase().FindEquipment(GetSlot(Slot).ItemId))
		{
			Wear(Slot, Def->Row.WearPerUse);
		}
	}
}

void UGrimEquipmentComponent::Wear(EGrimEquipSlot Slot, float Amount)
{
	const int32 Index = static_cast<int32>(Slot);
	if (!GetOwner()->HasAuthority() || !Slots.IsValidIndex(Index) || Slots[Index].IsEmpty() || Amount <= 0.f)
	{
		return;
	}
	if (const UAbilitySystemComponent* ASC = GetASC(); ASC && ASC->HasMatchingGameplayTag(GrimCheatTags::Cheat_Super))
	{
		return;
	}
	const float Current = GetDurability(Slots[Index]);
	if (Current <= 0.f)
	{
		return;
	}
	// 견고(Item 범위 인챈트 — 그 장비만): 닳는 양 −20 / 36 / 50 %.
	Amount *= GrimEnchantMath::GetItemWearScale(UGrimEnchantSettings::GetDatabase(), FGrimEnchantRef::ParseAll(Slots[Index].Enchantments));
	const float Next = FMath::Max(0.f, Current - Amount);
	Slots[Index].Durability = Next;
	if (Next <= 0.f)
	{
		BreakSlot(Slot);
	}
	CommitChange();
}

void UGrimEquipmentComponent::BreakSlot(EGrimEquipSlot Slot)
{
	const int32 Index = static_cast<int32>(Slot);
	const FGrimItemInstance Broken = Slots[Index];
	if (Slot == EGrimEquipSlot::Wand)
	{
		// Q22: 사라지지 않고 「부러진 완드」로 남는다 — 수리로 되살린다.
		UE_LOG(LogGrimBase, Log, TEXT("[Server] %s 의 완드 %s 가 부러졌다"), *GetNameSafe(GetOwner()), *Broken.ItemId.ToString());
		return;
	}
	UE_LOG(LogGrimBase, Log, TEXT("[Server] %s 의 장비 %s 가 부서졌다"), *GetNameSafe(GetOwner()), *Broken.ItemId.ToString());
	Slots[Index].Clear();
	const FGrimEquipmentDefinition* Def = UGrimBaseSettings::GetDatabase().FindEquipment(Broken.ItemId);
	const int32 Salvage = UGrimBaseSettings::Get()->BrokenEquipmentSalvage;
	if (Def && !Def->Row.RepairItem.IsNone() && Salvage > 0)
	{
		UGrimInventoryComponent* Bag = UGrimInventoryComponent::FindForActor(GetOwner());
		const int32 Added = Bag ? Bag->AddItem(FGrimItemInstance(Def->Row.RepairItem, Salvage), true) : 0;
		const APlayerState* PlayerState = Cast<APlayerState>(GetOwner());
		if (Added < Salvage && PlayerState && PlayerState->GetPawn())
		{
			UGrimItemStatics::SpawnPickup(GetOwner(), Def->Row.RepairItem, Salvage - Added, PlayerState->GetPawn()->GetActorLocation());
		}
	}
}

void UGrimEquipmentComponent::CommitChange()
{
	RefreshEffects();
	OnEquipmentChanged.Broadcast(this);
}

void UGrimEquipmentComponent::RefreshEffects()
{
	UAbilitySystemComponent* ASC = GetASC();
	if (!ASC || !GetOwner()->HasAuthority())
	{
		return;
	}
	float Cold = 0.f;
	float Heat = 0.f;
	float RegenBonus = 0.f;
	TArray<TArray<FGrimEnchantRef>> Enchants;
	for (const FGrimItemInstance& Item : Slots)
	{
		const FGrimEquipmentDefinition* Def = UGrimBaseSettings::GetDatabase().FindEquipment(Item.ItemId);
		if (Def && GetDurability(Item) > 0.f)
		{
			Cold += Def->Row.ColdResist;
			Heat += Def->Row.HeatResist;
			RegenBonus += Def->Row.HealthRegenBonus;
			// 닳아 부러진 장비의 인챈트는 일하지 않는다.
			Enchants.Add(FGrimEnchantRef::ParseAll(Item.Enchantments));
		}
	}
	// 인챈트 합 → 장비 GE 하나(+ 마나 샘). 값이 표 · 상한대로 다시 계산된다.
	GrimEnchantEffects::Refresh(ASC, GrimEnchantMath::SumPlayerStats(UGrimEnchantSettings::GetDatabase(), Enchants), EnchantHandle, ManaSpringHandle);
	if (ResistHandle.IsValid())
	{
		ASC->RemoveActiveGameplayEffect(ResistHandle);
		ResistHandle.Invalidate();
	}
	if (!FMath::IsNearlyZero(Cold) || !FMath::IsNearlyZero(Heat) || !FMath::IsNearlyZero(RegenBonus))
	{
		const FGameplayEffectSpecHandle Spec = ASC->MakeOutgoingSpec(UGrimEquipmentResistEffect::StaticClass(), 1.f, ASC->MakeEffectContext());
		if (Spec.IsValid())
		{
			Spec.Data->SetSetByCallerMagnitude(UGrimEquipmentResistEffect::ColdResistMagnitudeName, Cold);
			Spec.Data->SetSetByCallerMagnitude(UGrimEquipmentResistEffect::HeatResistMagnitudeName, Heat);
			Spec.Data->SetSetByCallerMagnitude(UGrimEquipmentResistEffect::HealthRegenBonusMagnitudeName, RegenBonus);
			ResistHandle = ASC->ApplyGameplayEffectSpecToSelf(*Spec.Data.Get());
		}
	}
	// 부러진 완드(Q22) · 빈 완드 칸(Q71) — 복제 루스 태그(클라이언트의 시전 예측도 막힌다).
	ASC->SetLooseGameplayTagCount(GrimBaseTags::Status_WandBroken, IsWandBroken() ? 1 : 0, EGameplayTagReplicationState::TagOnly);
	ASC->SetLooseGameplayTagCount(GrimBaseTags::Status_WandMissing, IsWandMissing() ? 1 : 0, EGameplayTagReplicationState::TagOnly);
}

bool UGrimEquipmentComponent::EquipFromBag(int32 BagSlot)
{
	UGrimInventoryComponent* Bag = UGrimInventoryComponent::FindForActor(GetOwner());
	if (!GetOwner()->HasAuthority() || !Bag || !Bag->GetSlots().IsValidIndex(BagSlot))
	{
		return false;
	}
	const FGrimEquipmentDefinition* Def = UGrimBaseSettings::GetDatabase().FindEquipment(Bag->GetSlots()[BagSlot].ItemId);
	if (!Def)
	{
		return false;
	}
	// 장비 착용 등급(Q122 서클 해금): 재료 등급이 서클 표의 EquipTier 보다 높으면 입지 못한다 — 까닭은 Q64 실패 알림(글만).
	{
		const AGrimPlayerState* PlayerState = Cast<AGrimPlayerState>(GetOwner());
		UAbilitySystemComponent* ASC = PlayerState ? PlayerState->GetAbilitySystemComponent() : nullptr;
		const int32 Circle = FMath::Max(1, UGrimSpellAbility::GetCasterCircle(ASC));
		int32 RequiredCircle = 0;
		if (!FGrimCircleMath::CanWearTier(UGrimProgressionSettings::GetCircleTable(), Circle, Def->Row.Tier, RequiredCircle))
		{
			UE_LOG(LogGrimBase, Display, TEXT("[Server] %s 입기 거절: %s 등급 %d — 서클 %d(필요 %d)"), *GetNameSafe(GetOwner()), *Def->ItemId.ToString(), Def->Row.Tier, Circle, RequiredCircle);
			GrimCastFailure::Report(ASC, EGrimCastFailReason::EquipTierTooLow, RequiredCircle);
			return false;
		}
	}
	const int32 Index = static_cast<int32>(Def->Row.Slot);
	const FGrimItemInstance Taken = Bag->RemoveFromSlot(BagSlot, 1);
	if (Taken.IsEmpty())
	{
		return false;
	}
	const FGrimItemInstance Previous = Slots[Index];
	Slots[Index] = Taken;
	Slots[Index].Count = 1;
	if (!Previous.IsEmpty() && Bag->AddItem(Previous, false) < 1)
	{
		const APlayerState* PlayerState = Cast<APlayerState>(GetOwner());
		if (PlayerState && PlayerState->GetPawn())
		{
			UGrimItemStatics::SpawnPickup(GetOwner(), Previous.ItemId, 1, PlayerState->GetPawn()->GetActorLocation());
			UE_LOG(LogGrimBase, Warning, TEXT("[Server] 가방이 차서 벗은 %s 를 바닥에 놓았다"), *Previous.ItemId.ToString());
		}
	}
	UE_LOG(LogGrimBase, Log, TEXT("[Server] %s 입음: %s(%s)"), *GetNameSafe(GetOwner()), *Taken.ItemId.ToString(), *StaticEnum<EGrimEquipSlot>()->GetNameStringByIndex(Index));
	CommitChange();
	return true;
}

bool UGrimEquipmentComponent::Unequip(EGrimEquipSlot Slot)
{
	const int32 Index = static_cast<int32>(Slot);
	UGrimInventoryComponent* Bag = UGrimInventoryComponent::FindForActor(GetOwner());
	if (!GetOwner()->HasAuthority() || !Bag || !Slots.IsValidIndex(Index) || Slots[Index].IsEmpty())
	{
		return false;
	}
	if (Bag->AddItem(Slots[Index], false) < 1)
	{
		Bag->SendNotice(EGrimItemNotice::BagFull, Slots[Index].ItemId, 1);
		return false;
	}
	Slots[Index].Clear();
	CommitChange();
	return true;
}

void UGrimEquipmentComponent::Server_Unequip_Implementation(uint8 Slot)
{
	if (Slot < static_cast<uint8>(EGrimEquipSlot::Count))
	{
		Unequip(static_cast<EGrimEquipSlot>(Slot));
	}
}

// ───── 각인대 ─────

void UGrimEquipmentComponent::AdvanceEnchantSeed()
{
	SetEnchantSeed(GrimEnchantMath::NextPlayerSeed(EnchantSeed));
}

void UGrimEquipmentComponent::SetEnchantSeed(int32 Seed)
{
	// 0 은 「아직 안 정함」 — 굴린 값이 0 이어도 1 로 둔다.
	EnchantSeed = Seed == 0 ? 1 : Seed;
	OnEquipmentChanged.Broadcast(this);
}

void UGrimEquipmentComponent::Server_Enchant_Implementation(AActor* Table, uint8 Slot, uint8 CandidateIndex, FName ExpectedId)
{
	if (Slot >= static_cast<uint8>(EGrimEquipSlot::Count))
	{
		return;
	}
	FGrimEnchantCandidate Applied;
	const EGrimEnchantBlock Block = GrimEnchantService::Enchant(*this, Table, static_cast<EGrimEquipSlot>(Slot), CandidateIndex, ExpectedId, true, Applied);
	Client_EnchantResult(GrimEnchantService::ResultText(Block, Applied), Block == EGrimEnchantBlock::Ok);
}

void UGrimEquipmentComponent::Client_EnchantResult_Implementation(const FText& Message, bool bSuccess)
{
	LastEnchantMessage = Message;
	++EnchantResultCount;
	const APlayerState* PlayerState = Cast<APlayerState>(GetOwner());
	const bool bServer = PlayerState && PlayerState->HasAuthority();
	UE_LOG(LogGrimEnchant, Display, TEXT("[%s] 각인대: %s (%s)"), bServer ? TEXT("Server") : TEXT("Client"), *Message.ToString(), bSuccess ? TEXT("됨") : TEXT("막힘"));
	OnEquipmentChanged.Broadcast(this);
}

void UGrimEquipmentComponent::SetSlotItem(EGrimEquipSlot Slot, const FGrimItemInstance& Item)
{
	const int32 Index = static_cast<int32>(Slot);
	if (Slots.IsValidIndex(Index))
	{
		Slots[Index] = Item;
		CommitChange();
	}
}

int32 UGrimEquipmentComponent::RepairAll(UGrimInventoryComponent* Bag)
{
	if (!GetOwner()->HasAuthority() || !Bag)
	{
		return 0;
	}
	return RepairWith([Bag](FName RepairItem, int32 Needed)
	{
		const int32 Use = FMath::Min(Needed, Bag->CountOf(RepairItem));
		if (Use > 0)
		{
			Bag->RemoveItem(RepairItem, Use);
		}
		return Use;
	});
}

int32 UGrimEquipmentComponent::RepairAllWithoutMaterials()
{
	if (!GetOwner()->HasAuthority())
	{
		return 0;
	}
	return RepairWith([](FName RepairItem, int32 Needed) { return Needed; });
}

int32 UGrimEquipmentComponent::GetRepairUnitsNeeded() const
{
	const UGrimBaseSettings* Settings = UGrimBaseSettings::Get();
	int32 Units = 0;
	for (const FGrimItemInstance& Item : Slots)
	{
		const FGrimEquipmentDefinition* Def = UGrimBaseSettings::GetDatabase().FindEquipment(Item.ItemId);
		if (Def && !Def->Row.RepairItem.IsNone())
		{
			Units += FGrimDurabilityMath::GetMaterialsNeeded(GetDurability(Item), GetMaxDurability(Item), Settings->RepairFractionPerMaterial);
		}
	}
	return Units;
}

int32 UGrimEquipmentComponent::RepairWith(TFunctionRef<int32(FName RepairItem, int32 Needed)> Provide)
{
	const UGrimBaseSettings* Settings = UGrimBaseSettings::Get();
	int32 Used = 0;
	for (FGrimItemInstance& Item : Slots)
	{
		const FGrimEquipmentDefinition* Def = UGrimBaseSettings::GetDatabase().FindEquipment(Item.ItemId);
		if (!Def || Def->Row.RepairItem.IsNone())
		{
			continue;
		}
		const float Current = GetDurability(Item);
		const int32 Needed = FGrimDurabilityMath::GetMaterialsNeeded(Current, GetMaxDurability(Item), Settings->RepairFractionPerMaterial);
		const int32 Use = Needed > 0 ? FMath::Min(Needed, Provide(Def->Row.RepairItem, Needed)) : 0;
		if (Use <= 0)
		{
			continue;
		}
		// 고칠 때마다 최대치가 준다(인슈라오디드처럼 결국 새로 만들게).
		++Item.RepairCount;
		const float NewMax = GetMaxDurability(Item);
		Item.Durability = FGrimDurabilityMath::Repair(FMath::Min(Current, NewMax), NewMax, Use, Settings->RepairFractionPerMaterial);
		Used += Use;
		UE_LOG(LogGrimBase, Log, TEXT("[Server] 장비 수리 %s: 재료 %s ×%d → %.0f/%.0f(수리 %d번)"), *Item.ItemId.ToString(), *Def->Row.RepairItem.ToString(), Use, Item.Durability, NewMax, Item.RepairCount);
	}
	if (Used > 0)
	{
		CommitChange();
	}
	return Used;
}

// ───── 세이브 (Base.Equipment v3 — v1 · v2 형식 + 끝에 각인 씨앗) ─────

void UGrimEquipmentComponent::WriteSaveData(FArchive& Ar)
{
	int32 Count = Slots.Num();
	Ar << Count;
	for (FGrimItemInstance& Item : Slots)
	{
		Item.Serialize(Ar);
	}
	// 인챈트는 FGrimItemInstance::Enchantments 로 칸마다 이미 들어간다. 씨앗만 더한다(같은 장비를 다시 올려도 후보가 그대로).
	int32 Seed = EnchantSeed;
	Ar << Seed;
}

void UGrimEquipmentComponent::ReadSaveData(FArchive& Ar, int32 Version)
{
	int32 Count = 0;
	Ar << Count;
	Count = FMath::Clamp(Count, 0, 64);
	TArray<FGrimItemInstance> Loaded;
	Loaded.SetNum(static_cast<int32>(EGrimEquipSlot::Count));
	for (int32 Index = 0; Index < Count && !Ar.IsError(); ++Index)
	{
		FGrimItemInstance Item;
		Item.Serialize(Ar);
		const FGrimEquipmentDefinition* Def = UGrimBaseSettings::GetDatabase().FindEquipment(Item.ItemId);
		// 표에서 칸이 바뀌었으면 그 칸으로, 없어진 장비는 버린다.
		if (Def && Loaded.IsValidIndex(static_cast<int32>(Def->Row.Slot)))
		{
			Loaded[static_cast<int32>(Def->Row.Slot)] = Item;
		}
	}
	int32 Seed = 0;
	if (Version >= 3 && !Ar.IsError())
	{
		Ar << Seed;
	}
	if (!Ar.IsError())
	{
		Slots = Loaded;
		if (Seed != 0)
		{
			EnchantSeed = Seed;
		}
		// v1 세이브는 완드 칸이 비어도 보이지 않는 기본 완드로 시전했다(Q71 전) — 주먹만 남지 않게 시작 장비를 넣는다.
		if (Version < 2)
		{
			GiveStartingEquipment();
		}
		CommitChange();
	}
}
