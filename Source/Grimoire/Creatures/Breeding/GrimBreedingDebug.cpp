// 번식장 콘솔 명령(갈래 B) — 헤드리스 2인 확인(Scripts/Creatures/net_check_breeding.ps1)과 플레이 테스트에 쓴다.
// 서버 명령은 「Host」(호스트 자신) 또는 「Client」(붙은 클라이언트 하나)를 주인으로 고른다.

#include "Creatures/Breeding/GrimBreedingMath.h"
#include "Creatures/Breeding/GrimBreedingOrderComponent.h"
#include "Creatures/Breeding/GrimBreedingPen.h"
#include "Creatures/Breeding/GrimBreedingSettings.h"
#include "Creatures/Breeding/GrimBreedingTab.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureBox.h"
#include "Creatures/GrimCreatureMath.h"
#include "Creatures/GrimCreatureSettings.h"
#include "Creatures/GrimCreatureSpecies.h"
#include "Creatures/GrimCreatureStorageComponent.h"
#include "Creatures/GrimEcosystemSubsystem.h"
#include "Creatures/GrimTamerComponent.h"
#include "Base/GrimBaseCore.h"
#include "Base/GrimBaseStations.h"
#include "Base/GrimStructureComponent.h"
#include "Items/GrimInventoryComponent.h"
#include "Items/GrimInventoryWidget.h"
#include "UI/GrimUIData.h"
#include "Blueprint/WidgetTree.h"
#include "Components/TextBlock.h"
#include "Framework/Application/SlateApplication.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "HAL/IConsoleManager.h"

#if !UE_BUILD_SHIPPING

namespace GrimBreedingDebugLocal // 유니티 빌드 이름 충돌 방지
{
	const TCHAR* SideName(const UWorld* World)
	{
		return World->GetNetMode() == NM_Client ? TEXT("Client") : World->GetNetMode() == NM_Standalone ? TEXT("Standalone") : TEXT("Server");
	}


	/** 서버: 「Host」 = 로컬 플레이어, 「Client」 = 원격 플레이어 하나 */
	APlayerController* PickController(UWorld* World, const FString& Who)
	{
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

	FString PlayerIdOf(const APlayerController* PC)
	{
		const UGrimCreatureStorageComponent* Storage = PC ? UGrimCreatureStorageComponent::FindForActor(PC) : nullptr;
		const UGrimTamerComponent* Tamer = Storage ? Storage->GetTamer() : nullptr;
		return Tamer ? Tamer->GetPlayerId() : FString();
	}

	template <class T>
	T* SpawnBuilt(UWorld* World, FName Piece, const FVector& Location, float Yaw)
	{
		const FTransform Transform(FRotator(0.f, Yaw, 0.f), Location);
		T* Actor = World->SpawnActorDeferred<T>(T::StaticClass(), Transform, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		if (UGrimStructureComponent* Structure = UGrimStructureComponent::FindOn(Actor))
		{
			Structure->InitializePiece(Piece);
		}
		Actor->FinishSpawning(Transform);
		return Actor;
	}

	AGrimBreedingPen* NearestPen(UWorld* World, const FVector& From)
	{
		AGrimBreedingPen* Best = nullptr;
		for (AGrimBreedingPen* Pen : TActorRange<AGrimBreedingPen>(World))
		{
			if (!Best || FVector::DistSquared(Pen->GetActorLocation(), From) < FVector::DistSquared(Best->GetActorLocation(), From))
			{
				Best = Pen;
			}
		}
		return Best;
	}

	/**
	 * Grim.Breed.Stage [Host|Client=Host] [종=Kelpie] [충성도=60] [밭 1|0=1] — 서버: 그 플레이어 곁에 거점(핵 · 생물 상자 · 번식장 · 저장고 · 밭)을 놓고
	 * 그 플레이어의 암수 한 쌍을 풀어놓는다. 생물 보관함도 배우게 한다(새끼가 갈 곳). 씨앗은 고정이라 두 번 돌려도 같은 부모다.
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
		const UGrimCreatureSpecies* Species = UGrimCreatureSettings::Get()->FindSpecies(Args.IsValidIndex(1) ? FName(*Args[1]) : FName(TEXT("Kelpie")));
		const float Loyalty = Args.IsValidIndex(2) ? FCString::Atof(*Args[2]) : 60.f;
		const bool bPlot = !Args.IsValidIndex(3) || FCString::Atoi(*Args[3]) != 0;
		const FString OwnerId = PlayerIdOf(PC);
		if (!Pawn || !Species || OwnerId.IsEmpty())
		{
			UE_LOG(LogGrimCreatures, Warning, TEXT("Grim.Breed.Stage: 플레이어(%s) · 종 · 주인 id 가 없다"), *Who);
			return;
		}
		auto Near = [&](float X, float Y)
		{
			FVector Ground = Pawn->GetActorLocation() + Pawn->GetActorRotation().RotateVector(FVector(X, Y, 0.f));
			UGrimEcosystemSubsystem::FindGround(World, Ground, Ground);
			return Ground;
		};
		SpawnBuilt<AGrimBaseCore>(World, TEXT("BaseCore"), Near(0.f, -300.f), 0.f);
		SpawnBuilt<AGrimBreedingPen>(World, TEXT("BreedingPen"), Near(350.f, 0.f), 0.f);
		AGrimBaseCreatureBox* Box = SpawnBuilt<AGrimBaseCreatureBox>(World, TEXT("CreatureBox"), Near(-350.f, 250.f), 0.f);
		if (bPlot)
		{
			SpawnBuilt<AGrimStorageChest>(World, TEXT("StorageChest"), Near(700.f, 450.f), 90.f);
			SpawnBuilt<AGrimFarmPlot>(World, TEXT("CropPlot"), Near(800.f, -400.f), 0.f);
		}
		// 암컷 하나 · 수컷 하나를 고정 씨앗에서 고른다(호스트 · 클라이언트가 다른 씨앗 범위).
		const int32 SeedBase = Who.Equals(TEXT("Client"), ESearchCase::IgnoreCase) ? 7100 : 6100;
		bool bFemale = false;
		bool bMale = false;
		for (int32 Seed = SeedBase; Seed < SeedBase + 200 && !(bFemale && bMale); ++Seed)
		{
			FGrimOwnedCreatureRecord Record;
			Record.Instance = GrimCreatureMath::RollInstance(*Species, Seed, UGrimCreatureSettings::Get()->Roll);
			bool& bHave = Record.Instance.Sex == EGrimCreatureSex::Male ? bMale : bFemale;
			if (bHave)
			{
				continue;
			}
			bHave = true;
			Record.Instance.OwnerId = OwnerId;
			Record.Instance.Loyalty = Loyalty;
			Record.Command = EGrimTamedCommand::Roam;
			Box->AddEntry(Record, true);
			UE_LOG(LogGrimCreatures, Display, TEXT("[Server] BreedStage 부모 %s seed=%d %s 돌연변이=%d 색 %s 주인=%s"), *Record.Instance.SpeciesId.ToString(), Seed,
				Record.Instance.Sex == EGrimCreatureSex::Male ? TEXT("수") : TEXT("암"), Record.Instance.bMutant ? 1 : 0, *GrimBreedingMath::DescribeColors(Record.Instance), *OwnerId);
		}
		if (UGrimCreatureStorageComponent* Storage = UGrimCreatureStorageComponent::FindForActor(PC))
		{
			Storage->DebugSetLearned(true);
		}
		UE_LOG(LogGrimCreatures, Display, TEXT("[Server] BreedStage %s 종=%s 충성도 %.0f"), *Who, *Species->SpeciesId.ToString(), Loyalty);
	}

	/** 그 곁에서 고를 첫 암수(번식 중이 아닌 것) */
	bool PickPair(const TArray<FGrimBreedingCandidate>& Candidates, const FGrimBreedingCandidate*& Female, const FGrimBreedingCandidate*& Male)
	{
		for (const FGrimBreedingCandidate& Candidate : Candidates)
		{
			const FGrimBreedingCandidate*& Slot = Candidate.Instance.Sex == EGrimCreatureSex::Male ? Male : Female;
			if (!Slot && !Candidate.bBusy)
			{
				Slot = &Candidate;
			}
		}
		return Female && Male;
	}

	/**
	 * Grim.Breed.Start [Host|Client=Host] — 서버: 그 플레이어 곁 번식장에 그 플레이어의 첫 암수 한 쌍을 넣는다.
	 * 클라이언트에서 치면 화면 「넣기」와 같은 길(복제된 후보 → UGrimBreedingOrderComponent::ServerStart)로 서버에 부탁한다.
	 */
	void Start(const TArray<FString>& Args, UWorld* World)
	{
		if (!World)
		{
			return;
		}
		if (World->GetNetMode() == NM_Client)
		{
			const APlayerController* Local = World->GetFirstPlayerController();
			const APawn* LocalPawn = Local ? Local->GetPawn() : nullptr;
			UGrimBreedingOrderComponent* Order = Local ? UGrimBreedingOrderComponent::FindFor(Local->PlayerState) : nullptr;
			AGrimBreedingPen* LocalPen = LocalPawn ? NearestPen(World, LocalPawn->GetActorLocation()) : nullptr;
			const FGrimBreedingCandidate* LocalFemale = nullptr;
			const FGrimBreedingCandidate* LocalMale = nullptr;
			const TArray<FGrimBreedingCandidate> Mine = LocalPen && Order ? LocalPen->GatherCandidates(Order->GetPlayerId()) : TArray<FGrimBreedingCandidate>();
			const bool bPair = PickPair(Mine, LocalFemale, LocalMale);
			UE_LOG(LogGrimCreatures, Display, TEXT("[Client] BreedStart 요청: 번식장 %s · 주문 %s · 후보 %d · 한 쌍 %s"), LocalPen ? TEXT("있음") : TEXT("없음"),
				Order ? TEXT("있음") : TEXT("없음"), Mine.Num(), bPair ? TEXT("있음") : TEXT("없음"));
			if (bPair)
			{
				Order->ServerStart(LocalPen, LocalFemale->Instance.SpeciesId, LocalFemale->Instance.Seed, LocalMale->Instance.Seed);
			}
			return;
		}
		const FString Who = Args.IsValidIndex(0) ? Args[0] : TEXT("Host");
		const APlayerController* PC = PickController(World, Who);
		const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
		AGrimBreedingPen* Pen = Pawn ? NearestPen(World, Pawn->GetActorLocation()) : nullptr;
		if (!Pen)
		{
			UE_LOG(LogGrimCreatures, Warning, TEXT("Grim.Breed.Start: 번식장이 없다(%s)"), *Who);
			return;
		}
		const FString OwnerId = PlayerIdOf(PC);
		const FGrimBreedingCandidate* Female = nullptr;
		const FGrimBreedingCandidate* Male = nullptr;
		const TArray<FGrimBreedingCandidate> Candidates = Pen->GatherCandidates(OwnerId);
		const EGrimBreedingBlock Block = PickPair(Candidates, Female, Male)
			? Pen->StartBreeding(OwnerId, Female->Instance.SpeciesId, Female->Instance.Seed, Male->Instance.Seed)
			: EGrimBreedingBlock::Missing;
		UE_LOG(LogGrimCreatures, Display, TEXT("[Server] BreedStart %s: %s"), *Who, *GrimBreedingMath::BlockText(Block, UGrimBreedingSettings::Get()->Tuning.MinLoyalty).ToString());
	}

	/**
	 * Grim.Breed.Check [<종A> <씨앗A> <종B> <씨앗B>] — 이 기기: 두 마리를 넣을 수 있나(화면과 같은 판정 · 까닭).
	 * 인자가 없으면 로컬 플레이어 곁 번식장의 후보(화면 목록과 같은 것)에서 첫 암수를 고른다.
	 */
	void Check(const TArray<FString>& Args, UWorld* World)
	{
		if (!World)
		{
			return;
		}
		if (Args.Num() < 4)
		{
			const APlayerController* Local = World->GetFirstPlayerController();
			const APawn* LocalPawn = Local ? Local->GetPawn() : nullptr;
			const UGrimBreedingOrderComponent* Order = Local ? UGrimBreedingOrderComponent::FindFor(Local->PlayerState) : nullptr;
			const AGrimBreedingPen* LocalPen = LocalPawn ? NearestPen(World, LocalPawn->GetActorLocation()) : nullptr;
			const FString MyId = Order ? Order->GetPlayerId() : PlayerIdOf(Local);
			const TArray<FGrimBreedingCandidate> Mine = LocalPen ? LocalPen->GatherCandidates(MyId) : TArray<FGrimBreedingCandidate>();
			const FGrimBreedingCandidate* Female = nullptr;
			const FGrimBreedingCandidate* Male = nullptr;
			const EGrimBreedingBlock Block = PickPair(Mine, Female, Male)
				? GrimBreedingMath::CheckPair(Female->Instance, Male->Instance, UGrimBreedingSettings::Get()->Tuning.MinLoyalty, MyId)
				: EGrimBreedingBlock::Missing;
			UE_LOG(LogGrimCreatures, Display, TEXT("[%s] BreedCheck 후보 %d · 한 쌍 %d+%d 충성도 %.0f/%.0f → %s"), SideName(World), Mine.Num(), Female ? Female->Instance.Seed : 0,
				Male ? Male->Instance.Seed : 0, Female ? Female->Instance.Loyalty : 0.f, Male ? Male->Instance.Loyalty : 0.f,
				*GrimBreedingMath::BlockText(Block, UGrimBreedingSettings::Get()->Tuning.MinLoyalty).ToString());
			return;
		}
		const AGrimCreature* A = nullptr;
		const AGrimCreature* B = nullptr;
		for (const AGrimCreature* Creature : TActorRange<AGrimCreature>(World))
		{
			const FGrimCreatureInstance& I = Creature->GetInstance();
			A = (I.SpeciesId == FName(*Args[0]) && I.Seed == FCString::Atoi(*Args[1])) ? Creature : A;
			B = (I.SpeciesId == FName(*Args[2]) && I.Seed == FCString::Atoi(*Args[3])) ? Creature : B;
		}
		const EGrimBreedingBlock Block = A && B ? GrimBreedingMath::CheckPair(A->GetInstance(), B->GetInstance(), UGrimBreedingSettings::Get()->Tuning.MinLoyalty, FString())
			: EGrimBreedingBlock::Missing;
		UE_LOG(LogGrimCreatures, Display, TEXT("[%s] BreedCheck %s.%s + %s.%s → %s"), SideName(World), *Args[0], *Args[1], *Args[2], *Args[3],
			*GrimBreedingMath::BlockText(Block, UGrimBreedingSettings::Get()->Tuning.MinLoyalty).ToString());
	}

	/** Grim.Breed.Loyalty <값> [종] — 서버: 풀어놓은 길들인 생물(그 종)의 충성도를 정한다(조건 확인용) */
	void SetLoyalty(const TArray<FString>& Args, UWorld* World)
	{
		if (!World || World->GetNetMode() == NM_Client || Args.IsEmpty())
		{
			return;
		}
		for (AGrimCreature* Creature : TActorRange<AGrimCreature>(World))
		{
			FGrimCreatureInstance Instance = Creature->GetInstance();
			if (Instance.IsTamed() && (!Args.IsValidIndex(1) || Instance.SpeciesId == FName(*Args[1])))
			{
				Instance.Loyalty = FMath::Clamp(FCString::Atof(*Args[0]), 0.f, 100.f);
				Creature->SetInstanceServer(Instance);
			}
		}
	}

	/** Grim.Breed.Skip <초> — 서버: 모든 번식장의 시간을 당긴다 */
	void Skip(const TArray<FString>& Args, UWorld* World)
	{
		if (!World || World->GetNetMode() == NM_Client)
		{
			return;
		}
		const float Seconds = Args.IsValidIndex(0) ? FCString::Atof(*Args[0]) : 1200.f;
		for (AGrimBreedingPen* Pen : TActorRange<AGrimBreedingPen>(World))
		{
			Pen->AdvanceSeconds(Seconds);
			UE_LOG(LogGrimCreatures, Display, TEXT("[Server] BreedSkip %s +%.0f초 → 남은 %.1f초 상태 %d"), *Pen->GetName(), Seconds, Pen->GetRemainingSeconds(), static_cast<int32>(Pen->GetState()));
		}
	}

	/**
	 * Grim.Breed.Release [Host|Client=Host] — 서버: 그 플레이어 보관함의 마지막 새끼를 곁의 생물 상자에 넣고 풀어놓는다(돌연변이 일꾼 확인 「M5 완료」).
	 */
	void Release(const TArray<FString>& Args, UWorld* World)
	{
		if (!World || World->GetNetMode() == NM_Client)
		{
			return;
		}
		const FString Who = Args.IsValidIndex(0) ? Args[0] : TEXT("Host");
		APlayerController* PC = PickController(World, Who);
		UGrimCreatureStorageComponent* Storage = PC ? UGrimCreatureStorageComponent::FindForActor(PC) : nullptr;
		const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
		AGrimCreatureBox* Box = Pawn ? AGrimCreatureBox::FindNearestUsable(Pawn, 2000.f) : nullptr;
		// 값으로 옮겨 둔다 — 「Storage ? GetStored() : TArray()」 는 임시 사본이라 고리 밖에서 가리키면 안 된다.
		FName ChildSpecies;
		int32 ChildSeed = 0;
		for (const FGrimOwnedCreatureRecord& Record : Storage ? Storage->GetStored() : TArray<FGrimOwnedCreatureRecord>())
		{
			if (Record.Instance.Generation > 0)
			{
				ChildSpecies = Record.Instance.SpeciesId;
				ChildSeed = Record.Instance.Seed;
			}
		}
		const EGrimCreatureStorageResult Result = ChildSeed != 0 && Box
			? Storage->Transfer(Box, ChildSpecies, ChildSeed, EGrimCreaturePlace::Storage, EGrimCreaturePlace::Released, false)
			: EGrimCreatureStorageResult::NotFound;
		UE_LOG(LogGrimCreatures, Display, TEXT("[Server] BreedRelease %s: 결과 %d"), *Who, static_cast<int32>(Result));
	}

	/**
	 * Grim.Breed.Stow [Host|Client=Host] — 서버: 곁 상자에 풀어놓은 그 플레이어의 부모(0세대)를 모두 보관함으로 넣는다.
	 * 「M5 완료」 확인에서 새끼만 거점 일꾼으로 남겨 물 주는 것이 새끼인지 가린다(check_mutant_worker.ps1).
	 */
	void Stow(const TArray<FString>& Args, UWorld* World)
	{
		if (!World || World->GetNetMode() == NM_Client)
		{
			return;
		}
		const FString Who = Args.IsValidIndex(0) ? Args[0] : TEXT("Host");
		APlayerController* PC = PickController(World, Who);
		UGrimCreatureStorageComponent* Storage = PC ? UGrimCreatureStorageComponent::FindForActor(PC) : nullptr;
		const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
		AGrimCreatureBox* Box = Pawn ? AGrimCreatureBox::FindNearestUsable(Pawn, 2000.f) : nullptr;
		const FString OwnerId = PlayerIdOf(PC);
		if (!Storage || !Box)
		{
			UE_LOG(LogGrimCreatures, Warning, TEXT("Grim.Breed.Stow: 보관함 · 곁 상자가 없다(%s)"), *Who);
			return;
		}
		TArray<TPair<FName, int32>> Parents;
		for (const FGrimCreatureBoxEntry& Entry : Box ? Box->GetEntries() : TArray<FGrimCreatureBoxEntry>())
		{
			if (Entry.bReleased && Entry.Record.Instance.Generation == 0 && Entry.Record.Instance.OwnerId == OwnerId)
			{
				Parents.Emplace(Entry.Record.Instance.SpeciesId, Entry.Record.Instance.Seed);
			}
		}
		for (const TPair<FName, int32>& Parent : Parents)
		{
			const EGrimCreatureStorageResult Result = Storage->Transfer(Box, Parent.Key, Parent.Value, EGrimCreaturePlace::Released, EGrimCreaturePlace::Storage, false);
			UE_LOG(LogGrimCreatures, Display, TEXT("[Server] BreedStow %s %s seed=%d: 결과 %d"), *Who, *Parent.Key.ToString(), Parent.Value, static_cast<int32>(Result));
		}
	}

	/**
	 * Grim.Breed.Dump [Local|Remote=Local] — 이 기기가 보는 번식장 · 새끼. Local = 이 기기의 로컬 플레이어 보관함, Remote(서버) = 붙은 클라이언트의 보관함.
	 * 줄: 「breedpen …」 · 「breedchild …」(두 쪽 견주기에 씀).
	 */
	void Dump(const TArray<FString>& Args, UWorld* World)
	{
		if (!World)
		{
			return;
		}
		const FString Which = Args.IsValidIndex(0) ? Args[0] : TEXT("Local");
		const TCHAR* Side = SideName(World);
		UE_LOG(LogGrimCreatures, Display, TEXT("[%s] BreedDump %s"), Side, *Which);
		for (const AGrimBreedingPen* Pen : TActorRange<AGrimBreedingPen>(World))
		{
			const FGrimCreatureInstance& Last = Pen->GetLastChild();
			UE_LOG(LogGrimCreatures, Display, TEXT("[%s] breedpen state=%d species=%s mother=%d father=%d remain=%.0f children=%d last=%d colors=%s"), Side,
				static_cast<int32>(Pen->GetState()), *Pen->GetSpeciesId().ToString(), Pen->GetMotherSeed(), Pen->GetFatherSeed(), Pen->GetRemainingSeconds(), Pen->GetChildCount(),
				Last.Seed, *GrimBreedingMath::DescribeColors(Last));
		}
		const APlayerController* PC = Which.Equals(TEXT("Remote"), ESearchCase::IgnoreCase) ? PickController(World, TEXT("Client")) : World->GetFirstPlayerController();
		const UGrimCreatureStorageComponent* Storage = PC ? UGrimCreatureStorageComponent::FindForActor(PC) : nullptr;
		for (const FGrimOwnedCreatureRecord& Record : Storage ? Storage->GetStored() : TArray<FGrimOwnedCreatureRecord>())
		{
			const FGrimCreatureInstance& I = Record.Instance;
			if (I.Generation > 0)
			{
				UE_LOG(LogGrimCreatures, Display, TEXT("[%s] breedchild %s seed=%d sex=%d size=%.3f stat=%.3f mutant=%d gen=%d mother=%d father=%d colors=%s"), Side,
					*I.SpeciesId.ToString(), I.Seed, static_cast<int32>(I.Sex), I.SizeScale, I.StatScale, I.bMutant ? 1 : 0, I.Generation, I.MotherSeed, I.FatherSeed,
					*GrimBreedingMath::DescribeColors(I));
			}
		}
		// 세계에 나와 있는 새끼(풀어놓음 · 데리고 다님) — 몸을 만든 색이 기록과 같은지.
		for (const AGrimCreature* Creature : TActorRange<AGrimCreature>(World))
		{
			const FGrimCreatureInstance& I = Creature->GetInstance();
			if (I.Generation > 0)
			{
				UE_LOG(LogGrimCreatures, Display, TEXT("[%s] breedworld %s seed=%d mutant=%d colors=%s"), Side, *I.SpeciesId.ToString(), I.Seed, I.bMutant ? 1 : 0,
					*GrimBreedingMath::DescribeColors(I));
			}
		}
	}

	/** Grim.Breed.Pick <줄|Start|Cancel|Clear> — 로컬: 열린 「번식장」 탭에서 그 줄을 누른 셈(화면 찍기 · 사람 확인). 판정 글을 로그에 남긴다 */
	void Pick(const TArray<FString>& Args, UWorld* World)
	{
		const APlayerController* Local = World ? World->GetFirstPlayerController() : nullptr;
		const APawn* LocalPawn = Local ? Local->GetPawn() : nullptr;
		const UGrimInventoryComponent* Inventory = LocalPawn ? UGrimInventoryComponent::FindForActor(LocalPawn) : nullptr;
		UGrimInventoryWidget* Widget = Inventory ? Inventory->GetWidget() : nullptr;
		UGrimBreedingTab* Tab = Widget ? Cast<UGrimBreedingTab>(Widget->FindTab(AGrimBreedingPen::TabId)) : nullptr;
		if (!Tab || Args.IsEmpty())
		{
			UE_LOG(LogGrimCreatures, Warning, TEXT("Grim.Breed.Pick: 번식장 탭이 없다(먼저 Grim.Base.Bag Breeding)"));
			return;
		}
		const FString& What = Args[0];
		Tab->SelectIndex(What.Equals(TEXT("Start"), ESearchCase::IgnoreCase) ? 10000 : What.Equals(TEXT("Cancel"), ESearchCase::IgnoreCase) ? 10001 : FCString::Atoi(*What));
		UE_LOG(LogGrimCreatures, Display, TEXT("[%s] BreedPick %s → %s"), SideName(World), *What,
			*GrimBreedingMath::BlockText(Tab->CheckSelection(), UGrimBreedingSettings::Get()->Tuning.MinLoyalty).ToString());
	}

	FAutoConsoleCommandWithWorldAndArgs GStage(TEXT("Grim.Breed.Stage"), TEXT("서버: 그 플레이어 곁에 거점 · 번식장을 놓고 암수 한 쌍을 풀어놓는다. [Host|Client] [종=Kelpie] [충성도=60] [밭 1|0]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Stage));
	FAutoConsoleCommandWithWorldAndArgs GStart(TEXT("Grim.Breed.Start"), TEXT("서버: 곁의 번식장에 그 플레이어의 첫 암수 한 쌍을 넣는다. [Host|Client]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Start));
	FAutoConsoleCommandWithWorldAndArgs GCheck(TEXT("Grim.Breed.Check"), TEXT("두 마리를 넣을 수 있나(까닭). <종A> <씨앗A> <종B> <씨앗B>"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Check));
	FAutoConsoleCommandWithWorldAndArgs GLoyalty(TEXT("Grim.Breed.Loyalty"), TEXT("서버: 길들인 생물의 충성도를 정한다. <값> [종]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&SetLoyalty));
	FAutoConsoleCommandWithWorldAndArgs GSkip(TEXT("Grim.Breed.Skip"), TEXT("서버: 모든 번식장의 시간을 당긴다. [초=1200]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Skip));
	FAutoConsoleCommandWithWorldAndArgs GRelease(TEXT("Grim.Breed.Release"), TEXT("서버: 보관함의 마지막 새끼를 곁의 상자에 풀어놓는다. [Host|Client]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Release));
	/**
	 * Grim.Breed.Mouse <글자> — 로컬(창 모드): 소지품 화면에서 그 글자를 가진 보이는 버튼(탭 · 번식장 줄 · 넣기)의 가운데에 마우스 누름 · 뗌을 보낸다.
	 * OS 마우스 메시지가 들어오는 슬레이트 함수(OnMouseDown · OnMouseUp)를 그대로 불러 창 찾기 · 맞히기까지 실제 입력과 같은 길이다
	 * (UGrimInventoryWidget::DebugRouteDoubleClick 과 같은 방법). OS 커서는 움직이지 않는다.
	 */
	void Mouse(const TArray<FString>& Args, UWorld* World)
	{
		const APlayerController* Local = World ? World->GetFirstPlayerController() : nullptr;
		const APawn* LocalPawn = Local ? Local->GetPawn() : nullptr;
		const UGrimInventoryComponent* Inventory = LocalPawn ? UGrimInventoryComponent::FindForActor(LocalPawn) : nullptr;
		UGrimInventoryWidget* Widget = Inventory ? Inventory->GetWidget() : nullptr;
		const FString Want = FString::Join(Args, TEXT(" "));
		if (!Widget || !Widget->WidgetTree || Want.IsEmpty() || !FSlateApplication::IsInitialized())
		{
			UE_LOG(LogGrimCreatures, Warning, TEXT("Grim.Breed.Mouse: 소지품 화면 · 글자가 없다(창 모드에서)"));
			return;
		}
		UGrimIdButton* Found = nullptr;
		FString FoundText;
		Widget->WidgetTree->ForEachWidget([&](UWidget* Each)
		{
			UGrimIdButton* Button = Cast<UGrimIdButton>(Each);
			if (Found || !Button || !Button->IsVisible() || Button->GetCachedGeometry().GetLocalSize().IsNearlyZero())
			{
				return;
			}
			TArray<UWidget*> Children;
			UWidgetTree::GetChildWidgets(Button, Children);
			for (const UWidget* Child : Children)
			{
				const UTextBlock* Text = Cast<UTextBlock>(Child);
				if (Text && Text->GetText().ToString().Contains(Want))
				{
					Found = Button;
					FoundText = Text->GetText().ToString();
					return;
				}
			}
		});
		const TSharedPtr<SWidget> Slate = Found ? Found->GetCachedWidget() : nullptr;
		FSlateApplication& App = FSlateApplication::Get();
		const TSharedPtr<SWindow> Window = Slate.IsValid() ? App.FindWidgetWindow(Slate.ToSharedRef()) : nullptr;
		if (!Window.IsValid())
		{
			UE_LOG(LogGrimCreatures, Warning, TEXT("[%s] BreedMouse 「%s」: 보이는 버튼이 없다"), SideName(World), *Want);
			return;
		}
		const FVector2D Center = FVector2D(Found->GetCachedGeometry().GetAbsolutePositionAtCoordinates(FVector2f(0.5f, 0.5f)));
		App.ProcessMouseMoveEvent(FPointerEvent(FSlateApplication::CursorPointerIndex, Center, Center, TSet<FKey>(), EKeys::Invalid, 0.f, FModifierKeysState()));
		App.OnMouseDown(Window->GetNativeWindow(), EMouseButtons::Left, Center);
		App.OnMouseUp(EMouseButtons::Left, Center);
		UE_LOG(LogGrimCreatures, Display, TEXT("[%s] BreedMouse 「%s」 → 버튼 「%s」 (%.0f, %.0f) 누름 → 고른 탭 %s"), SideName(World), *Want, *FoundText, Center.X, Center.Y,
			*Widget->GetActiveTab().ToString());
	}

	FAutoConsoleCommandWithWorldAndArgs GMouse(TEXT("Grim.Breed.Mouse"), TEXT("로컬(창 모드): 소지품 화면에서 그 글자의 버튼 가운데에 슬레이트 마우스 누름 · 뗌"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Mouse));
	FAutoConsoleCommandWithWorldAndArgs GStow(TEXT("Grim.Breed.Stow"), TEXT("서버: 곁 상자에 풀어놓은 부모(0세대)를 보관함으로. [Host|Client]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Stow));
	FAutoConsoleCommandWithWorldAndArgs GPick(TEXT("Grim.Breed.Pick"), TEXT("로컬: 열린 번식장 탭에서 그 줄(0부터) · Start · Cancel 을 누른 셈"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Pick));
	FAutoConsoleCommandWithWorldAndArgs GDump(TEXT("Grim.Breed.Dump"), TEXT("이 기기가 보는 번식장 · 새끼. [Local|Remote]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Dump));
}

#endif
