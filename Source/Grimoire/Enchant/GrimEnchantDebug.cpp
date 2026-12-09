// 각인대 콘솔 명령(갈래 E) — 헤드리스 2인 확인(Scripts/Enchant/net_check_enchant.ps1) · 화면 찍기 · 플레이 테스트에 쓴다.
// 서버 명령은 「Host」(호스트 자신) 또는 「Client」(붙은 클라이언트 하나)를 고른다. 클라이언트에서 치면 화면 단추와 같은 길(RPC)로 간다.

#include "Enchant/GrimEnchantAttributeSet.h"
#include "Enchant/GrimEnchantMath.h"
#include "Enchant/GrimEnchantService.h"
#include "Enchant/GrimEnchantSettings.h"
#include "Enchant/GrimEnchantTab.h"
#include "Enchant/GrimEnchantTable.h"
#include "Base/GrimEquipmentComponent.h"
#include "Base/GrimStructureComponent.h"
#include "Core/GrimPlayerState.h"
#include "Creatures/GrimEcosystemSubsystem.h"
#include "Items/GrimInventoryComponent.h"
#include "Items/GrimInventoryWidget.h"
#include "Items/GrimItemSettings.h"
#include "Items/GrimItemStatics.h"
#include "Magic/GrimMagicAttributeSet.h"
#include "AbilitySystemComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"

#if !UE_BUILD_SHIPPING

namespace GrimEnchantDebugLocal // 유니티 빌드 이름 충돌 방지
{
	const TCHAR* SideName(const UWorld* World)
	{
		return World->GetNetMode() == NM_Client ? TEXT("Client") : World->GetNetMode() == NM_Standalone ? TEXT("Standalone") : TEXT("Server");
	}

	/** 서버: 「Host」 = 로컬 플레이어, 「Client」 = 원격 플레이어 하나. 클라이언트 · 혼자: 로컬 */
	APlayerController* PickController(UWorld* World, const FString& Who)
	{
		if (World->GetNetMode() == NM_Client)
		{
			return World->GetFirstPlayerController();
		}
		for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
		{
			APlayerController* PC = It->Get();
			if (PC && PC->IsLocalController() == !Who.Equals(TEXT("Client"), ESearchCase::IgnoreCase))
			{
				return PC;
			}
		}
		return nullptr;
	}

	bool IsWho(const FString& Arg)
	{
		return Arg.Equals(TEXT("Host"), ESearchCase::IgnoreCase) || Arg.Equals(TEXT("Client"), ESearchCase::IgnoreCase);
	}

	UAbilitySystemComponent* GetASC(const APlayerController* PC)
	{
		const AGrimPlayerState* PlayerState = PC ? PC->GetPlayerState<AGrimPlayerState>() : nullptr;
		return PlayerState ? PlayerState->GetAbilitySystemComponent() : nullptr;
	}

	AGrimEnchantTable* NearestTable(UWorld* World, const APawn* Pawn)
	{
		AGrimEnchantTable* Best = nullptr;
		for (AGrimEnchantTable* Table : TActorRange<AGrimEnchantTable>(World))
		{
			if (!Best || !Pawn || FVector::DistSquared(Table->GetActorLocation(), Pawn->GetActorLocation()) < FVector::DistSquared(Best->GetActorLocation(), Pawn->GetActorLocation()))
			{
				Best = Table;
			}
		}
		return Best;
	}

	EGrimEquipSlot ParseSlot(const FString& Text)
	{
		const int64 Value = StaticEnum<EGrimEquipSlot>()->GetValueByNameString(Text);
		return Value >= 0 && Value < static_cast<int64>(EGrimEquipSlot::Count) ? static_cast<EGrimEquipSlot>(Value) : EGrimEquipSlot::Wand;
	}

	FString DescribeView(const FGrimEnchantSlotView& View)
	{
		TArray<FString> Parts;
		for (const FGrimEnchantCandidate& Candidate : View.Candidates)
		{
			FString Part = Candidate.Visible.Encode().ToString();
			for (const FGrimEnchantRef& Bonus : Candidate.Bonus)
			{
				Part += TEXT("+") + Bonus.Encode().ToString();
			}
			Parts.Add(Part);
		}
		return FString::Join(Parts, TEXT(","));
	}

	/** 그 아이템(또는 #묶음의 첫 아이템)을 Count 개 */
	void GiveMaterial(AActor* PlayerActor, const FString& Material, int32 Count)
	{
		if (Material.IsEmpty())
		{
			return;
		}
		FName ItemId(*Material);
		if (Material.StartsWith(TEXT("#")))
		{
			const FName Group(*Material.RightChop(1));
			ItemId = NAME_None;
			for (const TPair<FName, FGrimItemDefinition>& Pair : UGrimItemSettings::GetDatabase().Items)
			{
				if (Pair.Value.IsInGroup(Group) && (ItemId.IsNone() || Pair.Key.LexicalLess(ItemId)))
				{
					ItemId = Pair.Key;
				}
			}
		}
		if (!ItemId.IsNone())
		{
			UGrimItemStatics::GiveItem(PlayerActor, ItemId, Count);
		}
	}

	/**
	 * Grim.Enchant.Stage [Host|Client=Host] [각인석=5] — 서버: 그 플레이어 앞에 각인대를 놓고, 각인석 · 속성 재료(기본 + 속성마다 3)를 주고 마나를 채운다.
	 */
	void Stage(const TArray<FString>& Args, UWorld* World)
	{
		if (!World || World->GetNetMode() == NM_Client)
		{
			return;
		}
		const FString Who = Args.IsValidIndex(0) ? Args[0] : TEXT("Host");
		APlayerController* PC = PickController(World, Who);
		const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
		if (!Pawn)
		{
			UE_LOG(LogGrimEnchant, Warning, TEXT("Grim.Enchant.Stage: 플레이어(%s)의 폰이 없다"), *Who);
			return;
		}
		const int32 Stones = Args.IsValidIndex(1) ? FMath::Max(0, FCString::Atoi(*Args[1])) : 5;
		FVector Ground = Pawn->GetActorLocation() + Pawn->GetActorRotation().RotateVector(FVector(180.f, 0.f, 0.f));
		UGrimEcosystemSubsystem::FindGround(World, Ground, Ground);
		const FTransform Transform(FRotator(0.f, Pawn->GetActorRotation().Yaw + 180.f, 0.f), Ground);
		AGrimEnchantTable* Table = World->SpawnActorDeferred<AGrimEnchantTable>(AGrimEnchantTable::StaticClass(), Transform, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		if (UGrimStructureComponent* Structure = UGrimStructureComponent::FindOn(Table))
		{
			Structure->InitializePiece(TEXT("EnchantTable"));
		}
		Table->FinishSpawning(Transform);

		const UGrimEnchantSettings* Settings = UGrimEnchantSettings::Get();
		AActor* PlayerActor = PC->PlayerState;
		if (Stones > 0 && !Settings->StoneItem.IsNone())
		{
			UGrimItemStatics::GiveItem(PlayerActor, Settings->StoneItem, Stones);
		}
		GiveMaterial(PlayerActor, Settings->DefaultMaterial, 3);
		for (const FGrimEnchantMaterial& Entry : Settings->ElementMaterials)
		{
			GiveMaterial(PlayerActor, Entry.Item, 3);
		}
		if (UAbilitySystemComponent* ASC = GetASC(PC))
		{
			ASC->SetNumericAttributeBase(UGrimMagicAttributeSet::GetManaAttribute(), ASC->GetNumericAttribute(UGrimMagicAttributeSet::GetMaxManaAttribute()));
		}
		UE_LOG(LogGrimEnchant, Display, TEXT("[Server] EnchantStage %s: 각인대 %s · 각인석 %d"), *Who, *Table->GetName(), Stones);
	}

	/** Grim.Enchant.Seed [Host|Client=Host] <씨앗> — 서버: 그 플레이어 씨앗을 그 값으로(다시 읽기가 씨앗을 되돌리는지 보는 2인 확인용) */
	void Seed(const TArray<FString>& Args, UWorld* World)
	{
		if (!World || World->GetNetMode() == NM_Client)
		{
			return;
		}
		int32 Arg = 0;
		const FString Who = Args.IsValidIndex(0) && IsWho(Args[0]) ? Args[Arg++] : TEXT("Host");
		const int32 Value = Args.IsValidIndex(Arg) ? FCString::Atoi(*Args[Arg]) : 1;
		UGrimEquipmentComponent* Equipment = UGrimEquipmentComponent::FindForActor(PickController(World, Who));
		if (!Equipment)
		{
			UE_LOG(LogGrimEnchant, Warning, TEXT("Grim.Enchant.Seed: 장비가 없다"));
			return;
		}
		Equipment->SetEnchantSeed(Value);
		UE_LOG(LogGrimEnchant, Display, TEXT("[Server] EnchantSeed %s: 씨앗 %d"), *Who, Equipment->GetEnchantSeed());
	}

	/**
	 * Grim.Enchant.Want [Host|Client=Host] <인챈트 ID> [칸=Wand] — 서버: 그 인챈트가 후보에 나오는 씨앗을 찾아 그 플레이어 씨앗으로 둔다(확인 · 화면 찍기용).
	 * 씨앗은 소유 클라이언트로 복제되므로 클라이언트 화면도 같은 후보를 본다.
	 */
	void Want(const TArray<FString>& Args, UWorld* World)
	{
		if (!World || World->GetNetMode() == NM_Client)
		{
			return;
		}
		int32 Arg = 0;
		const FString Who = Args.IsValidIndex(0) && IsWho(Args[0]) ? Args[Arg++] : TEXT("Host");
		const FName WantId = Args.IsValidIndex(Arg) ? FName(*Args[Arg]) : FName(TEXT("Amplify.Fire"));
		const EGrimEquipSlot Slot = Args.IsValidIndex(Arg + 1) ? ParseSlot(Args[Arg + 1]) : EGrimEquipSlot::Wand;
		APlayerController* PC = PickController(World, Who);
		UGrimEquipmentComponent* Equipment = UGrimEquipmentComponent::FindForActor(PC);
		if (!Equipment)
		{
			return;
		}
		const int32 Circle = GrimEnchantService::GetCircleOf(*Equipment);
		for (int32 Seed = 1; Seed < 20000; ++Seed)
		{
			const FGrimEnchantSlotView View = GrimEnchantService::BuildView(*Equipment, Slot, Circle, Seed);
			if (View.Candidates.ContainsByPredicate([WantId](const FGrimEnchantCandidate& Candidate) { return Candidate.Visible.Id == WantId; }))
			{
				Equipment->SetEnchantSeed(Seed);
				UE_LOG(LogGrimEnchant, Display, TEXT("[Server] EnchantWant %s %s: 씨앗 %d → %s"), *Who, *WantId.ToString(), Seed, *DescribeView(View));
				return;
			}
		}
		UE_LOG(LogGrimEnchant, Warning, TEXT("[Server] EnchantWant %s %s: 찾지 못했다"), *Who, *WantId.ToString());
	}

	/** Grim.Enchant.Check [Host|Client=Host] [칸=Wand] — 이 기기가 보는 후보 · 까닭 · 값(화면과 같은 계산) */
	void Check(const TArray<FString>& Args, UWorld* World)
	{
		if (!World)
		{
			return;
		}
		int32 Arg = 0;
		const FString Who = Args.IsValidIndex(0) && IsWho(Args[0]) ? Args[Arg++] : TEXT("Host");
		const EGrimEquipSlot Slot = Args.IsValidIndex(Arg) ? ParseSlot(Args[Arg]) : EGrimEquipSlot::Wand;
		const APlayerController* PC = PickController(World, Who);
		const UGrimEquipmentComponent* Equipment = UGrimEquipmentComponent::FindForActor(PC);
		const UGrimInventoryComponent* Bag = PC ? UGrimInventoryComponent::FindForActor(PC->PlayerState) : nullptr;
		const UAbilitySystemComponent* ASC = GetASC(PC);
		if (!Equipment || !Bag)
		{
			UE_LOG(LogGrimEnchant, Warning, TEXT("Grim.Enchant.Check: 장비 · 가방이 없다"));
			return;
		}
		const FGrimEnchantSlotView View = GrimEnchantService::BuildView(*Equipment, Slot, GrimEnchantService::GetCircleOf(*Equipment));
		const float Mana = ASC ? ASC->GetNumericAttribute(UGrimMagicAttributeSet::GetManaAttribute()) : 0.f;
		UE_LOG(LogGrimEnchant, Display, TEXT("[%s] enchantcheck slot=%s item=%s seed=%d block=%s candidates=%s"), SideName(World), *StaticEnum<EGrimEquipSlot>()->GetNameStringByValue(static_cast<int64>(Slot)),
			*View.Item.ItemId.ToString(), Equipment->GetEnchantSeed(), *GrimEnchantMath::BlockText(View.Block).ToString(), *DescribeView(View));
		for (int32 Index = 0; Index < View.Candidates.Num(); ++Index)
		{
			const FGrimEnchantCost Cost = GrimEnchantService::GetCost(View.Candidates[Index].Visible);
			UE_LOG(LogGrimEnchant, Display, TEXT("[%s]   %d) %s · 값 %s → %s"), SideName(World), Index, *UGrimEnchantTab::DescribeCandidate(View.Candidates[Index]),
				*UGrimEnchantTab::DescribeCost(Cost, Bag->GetSlots(), Mana), *GrimEnchantMath::BlockText(GrimEnchantService::CheckCost(Cost, Bag->GetSlots(), Mana)).ToString());
		}
	}

	/**
	 * Grim.Enchant.Apply [Host|Client=Host] <후보 번호 | 인챈트 ID> [칸=Wand] — 클라이언트: 화면 단추와 같은 RPC(Server_Enchant).
	 * 서버(Host|Client): 그 플레이어로 바로 판정 · 새긴다(곁 확인 포함).
	 */
	void Apply(const TArray<FString>& Args, UWorld* World)
	{
		if (!World)
		{
			return;
		}
		int32 Arg = 0;
		const FString Who = Args.IsValidIndex(0) && IsWho(Args[0]) ? Args[Arg++] : TEXT("Host");
		const FString Pick = Args.IsValidIndex(Arg) ? Args[Arg] : TEXT("0");
		const EGrimEquipSlot Slot = Args.IsValidIndex(Arg + 1) ? ParseSlot(Args[Arg + 1]) : EGrimEquipSlot::Wand;
		APlayerController* PC = PickController(World, Who);
		UGrimEquipmentComponent* Equipment = UGrimEquipmentComponent::FindForActor(PC);
		AGrimEnchantTable* Table = NearestTable(World, PC ? PC->GetPawn() : nullptr);
		if (!Equipment || !Table)
		{
			UE_LOG(LogGrimEnchant, Warning, TEXT("Grim.Enchant.Apply: 장비 · 각인대가 없다"));
			return;
		}
		const FGrimEnchantSlotView View = GrimEnchantService::BuildView(*Equipment, Slot, GrimEnchantService::GetCircleOf(*Equipment));
		int32 Index = Pick.IsNumeric() ? FCString::Atoi(*Pick) : View.Candidates.IndexOfByPredicate([&Pick](const FGrimEnchantCandidate& Candidate) { return Candidate.Visible.Id == FName(*Pick); });
		const FName Expected = View.Candidates.IsValidIndex(Index) ? View.Candidates[Index].Visible.Id : NAME_None;
		Index = FMath::Max(0, Index);
		if (World->GetNetMode() == NM_Client)
		{
			UE_LOG(LogGrimEnchant, Display, TEXT("[Client] EnchantApply 요청: 후보 %d %s"), Index, *Expected.ToString());
			Equipment->Server_Enchant(Table, static_cast<uint8>(Slot), static_cast<uint8>(Index), Expected);
			return;
		}
		FGrimEnchantCandidate Applied;
		const EGrimEnchantBlock Block = GrimEnchantService::Enchant(*Equipment, Table, Slot, Index, Expected, true, Applied);
		Equipment->Client_EnchantResult(GrimEnchantService::ResultText(Block, Applied), Block == EGrimEnchantBlock::Ok);
		UE_LOG(LogGrimEnchant, Display, TEXT("[Server] EnchantApply %s 후보 %d: %s"), *Who, Index, *GrimEnchantService::ResultText(Block, Applied).ToString());
	}

	/**
	 * Grim.Enchant.Dump [Local|Remote=Local] — 이 기기가 보는 그 플레이어의 장비 인챈트 · 씨앗 · 가방 각인석 · 마나.
	 * Local = 로컬 플레이어, Remote(서버) = 붙은 클라이언트. 줄 「enchantgear …」 · 「enchantbag …」 를 두 쪽이 견준다. 서버면 능력치 줄 「enchantstat …」 도.
	 */
	void Dump(const TArray<FString>& Args, UWorld* World)
	{
		if (!World)
		{
			return;
		}
		const FString Which = Args.IsValidIndex(0) ? Args[0] : TEXT("Local");
		const TCHAR* Side = SideName(World);
		const APlayerController* PC = Which.Equals(TEXT("Remote"), ESearchCase::IgnoreCase) ? PickController(World, TEXT("Client")) : World->GetFirstPlayerController();
		const UGrimEquipmentComponent* Equipment = UGrimEquipmentComponent::FindForActor(PC);
		const UGrimInventoryComponent* Bag = PC ? UGrimInventoryComponent::FindForActor(PC->PlayerState) : nullptr;
		if (!Equipment || !Bag)
		{
			UE_LOG(LogGrimEnchant, Warning, TEXT("[%s] EnchantDump %s: 장비 · 가방이 없다"), Side, *Which);
			return;
		}
		UE_LOG(LogGrimEnchant, Display, TEXT("[%s] EnchantDump %s"), Side, *Which);
		for (int32 Index = 0; Index < static_cast<int32>(EGrimEquipSlot::Count); ++Index)
		{
			const FGrimItemInstance& Item = Equipment->GetSlot(static_cast<EGrimEquipSlot>(Index));
			if (!Item.IsEmpty())
			{
				TArray<FString> Names;
				for (const FName& Name : Item.Enchantments)
				{
					Names.Add(Name.ToString());
				}
				UE_LOG(LogGrimEnchant, Display, TEXT("[%s] enchantgear slot=%s item=%s enchants=%s"), Side, *StaticEnum<EGrimEquipSlot>()->GetNameStringByValue(Index),
					*Item.ItemId.ToString(), Names.IsEmpty() ? TEXT("-") : *FString::Join(Names, TEXT("|")));
			}
		}
		UE_LOG(LogGrimEnchant, Display, TEXT("[%s] enchantbag seed=%d stone=%d"), Side, Equipment->GetEnchantSeed(),
			FGrimInventoryModel::CountOf(Bag->GetSlots(), UGrimEnchantSettings::Get()->StoneItem));
		const UAbilitySystemComponent* ASC = GetASC(PC);
		if (ASC && World->GetNetMode() != NM_Client)
		{
			TArray<FString> Stats;
			for (const TPair<FName, FGameplayAttribute>& Pair : UGrimEnchantAttributeSet::GetAllStats())
			{
				const float Value = ASC->HasAttributeSetForAttribute(Pair.Value) ? ASC->GetNumericAttribute(Pair.Value) : 0.f;
				if (!FMath::IsNearlyZero(Value))
				{
					Stats.Add(FString::Printf(TEXT("%s=%s"), *Pair.Key.ToString(), *GrimEnchantMath::FormatValue(Value)));
				}
			}
			const float FirePower = ASC->HasAttributeSetForAttribute(UGrimEnchantAttributeSet::GetPowerAttributeFor(TEXT("Fire")))
				? ASC->GetNumericAttribute(UGrimEnchantAttributeSet::GetPowerAttributeFor(TEXT("Fire"))) : 0.f;
			const float SpellPower = ASC->HasAttributeSetForAttribute(UGrimEnchantAttributeSet::FindStatAttribute(GrimEnchantStats::SpellPower))
				? ASC->GetNumericAttribute(UGrimEnchantAttributeSet::FindStatAttribute(GrimEnchantStats::SpellPower)) : 0.f;
			UE_LOG(LogGrimEnchant, Display, TEXT("[%s] enchantstat %s fireScale=%.3f"), Side, Stats.IsEmpty() ? TEXT("-") : *FString::Join(Stats, TEXT(" ")),
				GrimEnchantMath::GetOutgoingScale(FirePower, SpellPower));
		}
	}

	/** Grim.Enchant.Pick <칸|후보 번호> — 로컬: 열린 「각인대」 탭에서 칸 고르기(Wand · Head …) 또는 후보 번호(0부터) 누르기 */
	void PickTab(const TArray<FString>& Args, UWorld* World)
	{
		const APlayerController* Local = World ? World->GetFirstPlayerController() : nullptr;
		const UGrimInventoryComponent* Inventory = Local ? UGrimInventoryComponent::FindForActor(Local->PlayerState) : nullptr;
		UGrimInventoryWidget* Widget = Inventory ? Inventory->GetWidget() : nullptr;
		UGrimEnchantTab* Tab = Widget ? Cast<UGrimEnchantTab>(Widget->FindTab(AGrimEnchantTable::TabId)) : nullptr;
		if (!Tab || Args.IsEmpty())
		{
			UE_LOG(LogGrimEnchant, Warning, TEXT("Grim.Enchant.Pick: 각인대 탭이 없다(먼저 Grim.Base.Bag EnchantTable)"));
			return;
		}
		if (Args[0].IsNumeric())
		{
			Tab->ClickCandidate(FCString::Atoi(*Args[0]));
		}
		else
		{
			Tab->SelectSlot(ParseSlot(Args[0]));
		}
		UE_LOG(LogGrimEnchant, Display, TEXT("[%s] EnchantPick %s"), SideName(World), *Args[0]);
	}

	FAutoConsoleCommandWithWorldAndArgs GStage(TEXT("Grim.Enchant.Stage"), TEXT("서버: 그 플레이어 앞에 각인대를 놓고 각인석 · 재료 · 마나를 준다. [Host|Client] [각인석=5]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Stage));
	FAutoConsoleCommandWithWorldAndArgs GSeed(TEXT("Grim.Enchant.Seed"), TEXT("서버: 그 플레이어 인챈트 씨앗을 그 값으로. [Host|Client] <씨앗>"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Seed));
	FAutoConsoleCommandWithWorldAndArgs GWant(TEXT("Grim.Enchant.Want"), TEXT("서버: 그 인챈트가 후보에 나오는 씨앗을 찾아 둔다. [Host|Client] <인챈트 ID> [칸=Wand]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Want));
	FAutoConsoleCommandWithWorldAndArgs GCheck(TEXT("Grim.Enchant.Check"), TEXT("이 기기가 보는 후보 · 까닭 · 값. [Host|Client] [칸=Wand]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Check));
	FAutoConsoleCommandWithWorldAndArgs GApply(TEXT("Grim.Enchant.Apply"), TEXT("후보를 새긴다(클라이언트는 RPC). [Host|Client] <번호|인챈트 ID> [칸=Wand]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Apply));
	FAutoConsoleCommandWithWorldAndArgs GDump(TEXT("Grim.Enchant.Dump"), TEXT("이 기기가 보는 장비 인챈트 · 씨앗 · 각인석(서버는 능력치도). [Local|Remote]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Dump));
	FAutoConsoleCommandWithWorldAndArgs GPick(TEXT("Grim.Enchant.Pick"), TEXT("로컬: 열린 각인대 탭에서 칸(Wand …) 고르기 · 후보 번호 누르기"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&PickTab));
}

#endif
