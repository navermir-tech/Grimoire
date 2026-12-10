// 성능 측정 콘솔 명령(개발 빌드) — docs/systems/performance.md 「측정」, Scripts/Perf/measure.ps1 이 -ExecCmds 로 부른다.
//   Grim.Perf.Goto <X> <Y> <Yaw> [Pitch] [지연초] [발 높이 Z]  로컬 폰을 그 XY 땅(또는 Z) 위로 옮기고 그 방향을 보게 한다(뷰는 폰 카메라 — 실제 플레이 화면)
//   Grim.Perf.Sample <이름> <초> [지연초]          그동안의 프레임 · 게임 · 렌더 · RHI · GPU 시간, 드로 콜, 메모리를 한 줄(GrimPerf|)로 로그
//   Grim.Perf.Net <이름> <초> [지연초]             그동안의 연결별 주고받은 바이트 · 패킷(초당), 복제 객체 수를 한 줄(GrimPerfNet|)로 로그
//   Grim.Perf.Crowd <스켈레탈 메시 경로> <애님 경로> <수> [지연초] [나나이트 0/1] [URO 0/1] [시작 m] [강제 LOD -1] [게임 몸 0/1]  로컬 폰 앞에 걷는 스켈레탈 액터 무리(앞 무리는 지움) —
//     URO 1 = 게임 생물과 같이 갱신 비율 최적화 · 그려질 때만 뼈(AGrimCreature::BuildRigBody), 강제 LOD 0 ~ = 그 LOD 로만(깃 날개 LOD 별 값 — rigging-guide 「번개매 언리얼」) —
//     생물 몸 면 수 견줌(Q307 — docs/art/creature-3d.md 「Q307 견줌」, Scripts/Perf/measure_rig.ps1). 수 0 = 지우기만
// 줄 형식은 「키=값」 을 | 로 이은 것 — 요약 스크립트(Scripts/Perf/summarize.ps1)가 그대로 표로 옮긴다.
#include "Core/GrimNetLevelPolicy.h"
#include "Creatures/GrimCreature.h"
#include "World/GrimDevLabel.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/NetConnection.h"
#include "Engine/NetDriver.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMemory.h"
#include "Landscape.h"
#include "Misc/App.h"
#include "Engine/NetworkObjectList.h"
#include "Engine/Level.h"
#include "GameFramework/WorldSettings.h"
#include "RenderTimer.h"
#include "RHIStats.h"
#include "DynamicRHI.h"
#include "Animation/AnimSequence.h"
#include "Animation/SkeletalMeshActor.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"

#if !UE_BUILD_SHIPPING

DEFINE_LOG_CATEGORY_STATIC(LogGrimPerf, Log, All);

namespace GrimPerfLocal
{
	float ParseFloatArg(const TArray<FString>& Args, int32 Index, float Default)
	{
		return Args.IsValidIndex(Index) ? FCString::Atof(*Args[Index]) : Default;
	}

	UWorld* FindGameWorld()
	{
		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			UWorld* World = Context.World();
			if (World && World->IsGameWorld())
			{
				return World;
			}
		}
		return nullptr;
	}

	void RunLater(float Delay, TFunction<void()> Fn)
	{
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Fn](float)
		{
			Fn();
			return false;
		}), FMath::Max(0.f, Delay));
	}

	double Average(const TArray<float>& Values)
	{
		double Sum = 0.0;
		for (float Value : Values)
		{
			Sum += Value;
		}
		return Values.Num() > 0 ? Sum / Values.Num() : 0.0;
	}

	float Percentile(TArray<float> Values, float Fraction)
	{
		if (Values.IsEmpty())
		{
			return 0.f;
		}
		Values.Sort();
		return Values[FMath::Clamp(FMath::FloorToInt32(Fraction * (Values.Num() - 1)), 0, Values.Num() - 1)];
	}

	/** 월드 틱(액터 틱까지) 시간 — 헤드리스(-nullrhi) 서버에서도 잡히는 게임 스레드 값 */
	double GWorldTickStart = 0.0;
	float GLastWorldTickMs = 0.f;
	FDelegateHandle GTickStartHandle;
	FDelegateHandle GTickEndHandle;

	void EnsureWorldTickHooks()
	{
		if (GTickStartHandle.IsValid())
		{
			return;
		}
		GTickStartHandle = FWorldDelegates::OnWorldTickStart.AddLambda([](UWorld* World, ELevelTick, float)
		{
			if (World && World->IsGameWorld())
			{
				GWorldTickStart = FPlatformTime::Seconds();
			}
		});
		GTickEndHandle = FWorldDelegates::OnWorldPostActorTick.AddLambda([](UWorld* World, ELevelTick, float)
		{
			if (World && World->IsGameWorld() && GWorldTickStart > 0.0)
			{
				GLastWorldTickMs = static_cast<float>((FPlatformTime::Seconds() - GWorldTickStart) * 1000.0);
			}
		});
	}

	struct FFrameCapture
	{
		FString Name;
		double EndTime = 0.0;
		TArray<float> Frame, Game, Render, Rhi, Gpu, WorldTick;
		int64 Draws = 0;
		int64 Prims = 0;
	};

	void FinishFrameCapture(const FFrameCapture& Capture)
	{
		UWorld* World = FindGameWorld();
		int32 Actors = 0;
		int32 Creatures = 0;
		int32 Labels = 0;
		if (World)
		{
			for (TActorIterator<AActor> It(World); It; ++It)
			{
				++Actors;
				Creatures += It->IsA<AGrimCreature>() ? 1 : 0;
				Labels += (It->IsA<AGrimDevLabel>() && !It->IsHidden()) ? 1 : 0;
			}
		}
		const int32 N = FMath::Max(1, Capture.Frame.Num());
		const float Avg = static_cast<float>(Average(Capture.Frame));
		int32 Hitches = 0;
		for (float Ms : Capture.Frame)
		{
			Hitches += Ms > 33.4f ? 1 : 0;
		}
		const FPlatformMemoryStats Memory = FPlatformMemory::GetStats();
		const FString NetMode = !World ? TEXT("None") : World->GetNetMode() == NM_ListenServer ? TEXT("ListenServer") : World->GetNetMode() == NM_Client ? TEXT("Client") : World->GetNetMode() == NM_DedicatedServer ? TEXT("Dedicated") : TEXT("Standalone");
		UE_LOG(LogGrimPerf, Display,
			TEXT("GrimPerf|name=%s|mode=%s|frames=%d|fps=%.1f|frame_ms=%.2f|p95_ms=%.2f|max_ms=%.2f|hitches=%d|game_ms=%.2f|render_ms=%.2f|rhi_ms=%.2f|gpu_ms=%.2f|world_ms=%.2f|draws=%lld|prims=%lld|mem_mb=%.0f|actors=%d|creatures=%d|labels=%d"),
			*Capture.Name, *NetMode, Capture.Frame.Num(), Avg > 0.f ? 1000.f / Avg : 0.f, Avg, Percentile(Capture.Frame, 0.95f), Percentile(Capture.Frame, 1.f), Hitches,
			Average(Capture.Game), Average(Capture.Render), Average(Capture.Rhi), Average(Capture.Gpu), Average(Capture.WorldTick),
			Capture.Draws / N, Capture.Prims / N, Memory.UsedPhysical / (1024.0 * 1024.0), Actors, Creatures, Labels);
	}

	void SampleCommand(const TArray<FString>& Args)
	{
		if (Args.Num() < 2)
		{
			UE_LOG(LogGrimPerf, Warning, TEXT("사용: Grim.Perf.Sample <이름> <초> [지연초]"));
			return;
		}
		const FString Name = Args[0];
		const float Seconds = FMath::Max(0.5f, FCString::Atof(*Args[1]));
		EnsureWorldTickHooks();
		RunLater(ParseFloatArg(Args, 2, 0.f), [Name, Seconds]()
		{
			TSharedRef<FFrameCapture> Capture = MakeShared<FFrameCapture>();
			Capture->Name = Name;
			Capture->EndTime = FPlatformTime::Seconds() + Seconds;
			FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Capture](float)
			{
				Capture->Frame.Add(static_cast<float>(FApp::GetDeltaTime() * 1000.0));
				Capture->Game.Add(FPlatformTime::ToMilliseconds(GGameThreadTime));
				Capture->Render.Add(FPlatformTime::ToMilliseconds(GRenderThreadTime));
				Capture->Rhi.Add(FPlatformTime::ToMilliseconds(GRHIThreadTime));
				Capture->Gpu.Add(FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles(0)));
				Capture->WorldTick.Add(GLastWorldTickMs);
				Capture->Draws += GNumDrawCallsRHI[0];
				Capture->Prims += GNumPrimitivesDrawnRHI[0];
				if (FPlatformTime::Seconds() < Capture->EndTime)
				{
					return true;
				}
				FinishFrameCapture(*Capture);
				return false;
			}));
		});
	}

	struct FNetCapture
	{
		FString Name;
		double EndTime = 0.0;
		int32 Frames = 0;
		int64 InBytes = 0, OutBytes = 0, InPackets = 0, OutPackets = 0;
		int32 Connections = 0;
		int32 MaxObjects = 0;
		int32 MaxActive = 0;
		// 연결 하나가 연 액터 채널(= 그 사람 근처에서 휴면이 아닌 복제 액터) 최대 — 예산 「근처 300개」 가 보는 값
		int32 MaxChannels = 0;
	};

	// 서버 복제 목록을 클래스별로 센다(전체 · 활성) — 무엇이 300 예산을 채우는지 보려고. 많은 순 12 줄.
	void LogNetObjectClasses(const FString& Name)
	{
		const UWorld* World = FindGameWorld();
		const UNetDriver* Driver = World ? World->GetNetDriver() : nullptr;
		if (!Driver || World->GetNetMode() == NM_Client)
		{
			return;
		}
		TMap<FString, FIntPoint> ByClass;
		for (const TSharedPtr<FNetworkObjectInfo>& Info : Driver->GetNetworkObjectList().GetAllObjects())
		{
			if (const AActor* Actor = Info.IsValid() ? Info->Actor : nullptr)
			{
				++ByClass.FindOrAdd(Actor->GetClass()->GetName()).X;
			}
		}
		for (const TSharedPtr<FNetworkObjectInfo>& Info : Driver->GetNetworkObjectList().GetActiveObjects())
		{
			if (const AActor* Actor = Info.IsValid() ? Info->Actor : nullptr)
			{
				++ByClass.FindOrAdd(Actor->GetClass()->GetName()).Y;
			}
		}
		ByClass.ValueSort([](const FIntPoint& A, const FIntPoint& B) { return A.X > B.X; });
		int32 Shown = 0;
		for (const TPair<FString, FIntPoint>& Pair : ByClass)
		{
			if (Shown++ >= 12)
			{
				break;
			}
			UE_LOG(LogGrimPerf, Display, TEXT("GrimPerfNetClass|name=%s|class=%s|all=%d|active=%d"), *Name, *Pair.Key, Pair.Value.X, Pair.Value.Y);
		}

		// WorldSettings 가 어디서 오나(2026-12-09 — 쿡 패키지에서 144): 월드의 레벨 수, 레벨마다 WorldSettings 가 복제 상태인지, 복제 목록 · 연결 채널에 몇이 있나
		int32 Levels = 0, SubLevelSettings = 0, SubLevelReplicated = 0, SubLevelReplicatesFlag = 0, InList = 0, InListPersistent = 0;
		for (const ULevel* Level : World->GetLevels())
		{
			++Levels;
			const AWorldSettings* Settings = Level ? Level->GetWorldSettings(false) : nullptr;
			if (Settings && Level != World->PersistentLevel)
			{
				++SubLevelSettings;
				SubLevelReplicated += Settings->GetRemoteRole() != ROLE_None ? 1 : 0;
				SubLevelReplicatesFlag += Settings->GetIsReplicated() ? 1 : 0;
			}
		}
		for (const TSharedPtr<FNetworkObjectInfo>& Info : Driver->GetNetworkObjectList().GetAllObjects())
		{
			if (const AActor* Actor = Info.IsValid() ? Info->Actor : nullptr; Actor && Actor->IsA<AWorldSettings>())
			{
				++InList;
				InListPersistent += Actor->GetLevel() == World->PersistentLevel ? 1 : 0;
			}
		}
		int32 MaxChannels = 0, MaxSettingsChannels = 0;
		TMap<FString, int32> ChannelsByClass; // 채널이 가장 많은 연결 하나의 클래스별 채널 수
		for (const UNetConnection* Connection : Driver->ClientConnections)
		{
			if (!Connection || Connection->ActorChannelsNum() < MaxChannels)
			{
				continue;
			}
			MaxChannels = Connection->ActorChannelsNum();
			ChannelsByClass.Reset();
			int32 SettingsChannels = 0;
			for (auto It = Connection->ActorChannelConstIterator(); It; ++It)
			{
				if (const AActor* Actor = It.Key().Get())
				{
					++ChannelsByClass.FindOrAdd(Actor->GetClass()->GetName());
					SettingsChannels += Actor->IsA<AWorldSettings>() ? 1 : 0;
				}
			}
			MaxSettingsChannels = SettingsChannels;
		}
		const GrimNetLevelPolicy::FStats& Hook = GrimNetLevelPolicy::GetStats();
		UE_LOG(LogGrimPerf, Display, TEXT("GrimPerfNetWS|name=%s|levels=%d|sublevel_ws=%d|sublevel_ws_replicated=%d|sublevel_ws_breplicates=%d|ws_in_list=%d|ws_in_list_persistent=%d|ws_channels=%d|channels=%d|hook_calls=%d|hook_skipped=%d|hook_not_sublevel=%d|hook_already_off=%d|hook_no_authority=%d|hook_stopped=%d"),
			*Name, Levels, SubLevelSettings, SubLevelReplicated, SubLevelReplicatesFlag, InList, InListPersistent, MaxSettingsChannels, MaxChannels,
			Hook.Calls, Hook.Skipped, Hook.NotSubLevel, Hook.AlreadyOff, Hook.NoAuthority, Hook.Stopped);
		ChannelsByClass.ValueSort([](int32 A, int32 B) { return A > B; });
		Shown = 0;
		for (const TPair<FString, int32>& Pair : ChannelsByClass)
		{
			if (Shown++ >= 12)
			{
				break;
			}
			UE_LOG(LogGrimPerf, Display, TEXT("GrimPerfNetChan|name=%s|class=%s|channels=%d"), *Name, *Pair.Key, Pair.Value);
		}
	}

	void SampleNet(FNetCapture& Capture)
	{
		UWorld* World = FindGameWorld();
		UNetDriver* Driver = World ? World->GetNetDriver() : nullptr;
		if (!Driver)
		{
			return;
		}
		TArray<UNetConnection*> Connections(Driver->ClientConnections);
		if (Driver->ServerConnection)
		{
			Connections.Add(Driver->ServerConnection);
		}
		++Capture.Frames;
		Capture.Connections = FMath::Max(Capture.Connections, Connections.Num());
		for (const UNetConnection* Connection : Connections)
		{
			Capture.InBytes += Connection->InBytesPerSecond;
			Capture.OutBytes += Connection->OutBytesPerSecond;
			Capture.InPackets += Connection->InPacketsPerSecond;
			Capture.OutPackets += Connection->OutPacketsPerSecond;
			Capture.MaxChannels = FMath::Max(Capture.MaxChannels, Connection->ActorChannelsNum());
		}
		Capture.MaxObjects = FMath::Max(Capture.MaxObjects, Driver->GetNetworkObjectList().GetAllObjects().Num());
		Capture.MaxActive = FMath::Max(Capture.MaxActive, Driver->GetNetworkObjectList().GetActiveObjects().Num());
	}

	void NetCommand(const TArray<FString>& Args)
	{
		if (Args.Num() < 2)
		{
			UE_LOG(LogGrimPerf, Warning, TEXT("사용: Grim.Perf.Net <이름> <초> [지연초]"));
			return;
		}
		const FString Name = Args[0];
		const float Seconds = FMath::Max(1.f, FCString::Atof(*Args[1]));
		RunLater(ParseFloatArg(Args, 2, 0.f), [Name, Seconds]()
		{
			TSharedRef<FNetCapture> Capture = MakeShared<FNetCapture>();
			Capture->Name = Name;
			Capture->EndTime = FPlatformTime::Seconds() + Seconds;
			FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Capture](float)
			{
				SampleNet(*Capture);
				if (FPlatformTime::Seconds() < Capture->EndTime)
				{
					return true;
				}
				const UWorld* World = FindGameWorld();
				const TCHAR* Role = World && World->GetNetMode() == NM_Client ? TEXT("Client") : TEXT("Server");
				const int32 Samples = FMath::Max(1, Capture->Frames);
				// 연결 수로 나눠 「한 사람당」 값을 낸다
				const int32 PerConnection = FMath::Max(1, Capture->Connections);
				UE_LOG(LogGrimPerf, Display,
					TEXT("GrimPerfNet|name=%s|role=%s|connections=%d|in_kBps=%.2f|out_kBps=%.2f|in_pps=%.1f|out_pps=%.1f|net_objects=%d|net_active=%d|net_channels=%d"),
					*Capture->Name, Role, Capture->Connections,
					Capture->InBytes / double(Samples) / PerConnection / 1024.0, Capture->OutBytes / double(Samples) / PerConnection / 1024.0,
					Capture->InPackets / double(Samples) / PerConnection, Capture->OutPackets / double(Samples) / PerConnection,
					Capture->MaxObjects, Capture->MaxActive, Capture->MaxChannels);
				LogNetObjectClasses(Capture->Name);
				return false;
			}));
		});
	}

	void GotoCommand(const TArray<FString>& Args)
	{
		if (Args.Num() < 3)
		{
			UE_LOG(LogGrimPerf, Warning, TEXT("사용: Grim.Perf.Goto <X> <Y> <Yaw> [Pitch] [지연초] [발 높이 Z]"));
			return;
		}
		const FVector2D XY(FCString::Atof(*Args[0]), FCString::Atof(*Args[1]));
		const FRotator Rotation(ParseFloatArg(Args, 3, -5.f), FCString::Atof(*Args[2]), 0.f);
		// 여섯째 인자 = 발 높이(월드 cm) — 탑 위층처럼 랜드스케이프가 아닌 바닥에 세울 때(docs/art/tower-interior.md)
		const bool bFixedZ = Args.Num() >= 6;
		const double FixedZ = bFixedZ ? FCString::Atod(*Args[5]) : 0.0;
		RunLater(ParseFloatArg(Args, 4, 0.f), [XY, Rotation, bFixedZ, FixedZ]()
		{
			UWorld* World = FindGameWorld();
			APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
			APawn* Pawn = PC ? PC->GetPawn() : nullptr;
			if (!Pawn)
			{
				UE_LOG(LogGrimPerf, Warning, TEXT("[Goto] 로컬 폰 없음"));
				return;
			}
			// 랜드스케이프 높이 — 나무 · 그레이박스에 맞으면 빼고 다시 쏜다
			double GroundZ = bFixedZ ? FixedZ : Pawn->GetActorLocation().Z;
			FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimPerfGoto), true, Pawn);
			for (int32 Attempt = 0; Attempt < (bFixedZ ? 0 : 16); ++Attempt)
			{
				FHitResult Hit;
				if (!World->LineTraceSingleByChannel(Hit, FVector(XY.X, XY.Y, 100000.0), FVector(XY.X, XY.Y, -100000.0), ECC_Visibility, Params))
				{
					break;
				}
				if (Cast<ALandscapeProxy>(Hit.GetActor()))
				{
					GroundZ = Hit.ImpactPoint.Z;
					break;
				}
				Params.AddIgnoredActor(Hit.GetActor());
			}
			Pawn->TeleportTo(FVector(XY.X, XY.Y, GroundZ + 120.0), FRotator(0.f, Rotation.Yaw, 0.f));
			PC->SetControlRotation(Rotation);
			PC->SetViewTarget(Pawn);
			UE_LOG(LogGrimPerf, Display, TEXT("[Goto] (%.0f, %.0f, %.0f) yaw %.0f"), XY.X, XY.Y, GroundZ, Rotation.Yaw);
		});
	}

	TArray<TWeakObjectPtr<AActor>> CrowdActors;

	void CrowdCommand(const TArray<FString>& Args)
	{
		if (Args.Num() < 3)
		{
			UE_LOG(LogGrimPerf, Warning, TEXT("사용: Grim.Perf.Crowd <스켈레탈 메시 경로> <애님 경로> <수> [지연초] [나나이트 0/1] [URO 0/1] [시작 m] [강제 LOD -1] [게임 몸 0/1]"));
			return;
		}
		const FString MeshPath = Args[0];
		const FString AnimPath = Args[1];
		const int32 Count = FMath::Clamp(FCString::Atoi(*Args[2]), 0, 200);
		const bool bAllowNanite = Args.Num() < 5 || FCString::Atoi(*Args[4]) != 0;
		const bool bUro = Args.Num() >= 6 && FCString::Atoi(*Args[5]) != 0;
		const float StartCm = ParseFloatArg(Args, 6, 6.f) * 100.f;
		const int32 ForcedLod = Args.Num() >= 8 ? FCString::Atoi(*Args[7]) : -1;
		// 게임 몸(1): 생물 RigBody 와 같게 충돌 끔 · 고정 경계(GrimCreature.cpp). 끄면(0) ASkeletalMeshActor 기본 — 물리 애셋 몸체가 매 프레임
		// 애님을 따라가 그 값이 마리당 값에 섞인다(번개매 물리 애셋 142 KB, 12-03)
		const bool bGameBody = Args.Num() >= 9 && FCString::Atoi(*Args[8]) != 0;
		RunLater(ParseFloatArg(Args, 3, 0.f), [MeshPath, AnimPath, Count, bAllowNanite, bUro, StartCm, ForcedLod, bGameBody]()
		{
			for (const TWeakObjectPtr<AActor>& Old : CrowdActors)
			{
				if (Old.IsValid())
				{
					Old->Destroy();
				}
			}
			CrowdActors.Reset();
			UWorld* World = FindGameWorld();
			APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
			APawn* Pawn = PC ? PC->GetPawn() : nullptr;
			USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, *MeshPath);
			UAnimSequence* Anim = LoadObject<UAnimSequence>(nullptr, *AnimPath);
			if (!Pawn || !Mesh || Count == 0)
			{
				UE_LOG(LogGrimPerf, Display, TEXT("[Crowd] 지움%s"), Count > 0 ? TEXT(" — 폰 · 메시 없음") : TEXT(""));
				return;
			}
			// 폰 앞 6 m 부터 6 줄 × n 열, 2.5 m 간격 — 30 마리면 앞뒤 6 ~ 18.5 m · 좌우 ±6 m(화면 안)
			const FVector Forward = FRotator(0.f, Pawn->GetActorRotation().Yaw, 0.f).Vector();
			const FVector Right = FVector::CrossProduct(FVector::UpVector, Forward);
			const FVector Base = Pawn->GetActorLocation() - FVector(0.f, 0.f, 120.f);
			int32 Nanite = 0;
			for (int32 i = 0; i < Count; ++i)
			{
				const int32 Row = i / 6;
				const int32 Col = i % 6;
				const FVector Location = Base + Forward * (StartCm + Row * 250.f) + Right * ((Col - 2.5f) * 250.f);
				ASkeletalMeshActor* Actor = World->SpawnActor<ASkeletalMeshActor>(Location, FRotator(0.f, Pawn->GetActorRotation().Yaw + 90.f + i * 37.f, 0.f));
				if (!Actor)
				{
					continue;
				}
				USkeletalMeshComponent* Component = Actor->GetSkeletalMeshComponent();
				// 나나이트 끔은 메시를 넣기 전에 — 등록된 뒤 바꾸면 렌더 상태가 그대로라 나나이트로 그려졌다(12-01 첫 시험)
				Component->bDisallowNanite = !bAllowNanite;
				Component->SetSkeletalMeshAsset(Mesh);
				Component->MarkRenderStateDirty();
				if (bUro)
				{
					Component->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
					Component->bEnableUpdateRateOptimizations = true;
				}
				if (bGameBody)
				{
					Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
					Component->SetGenerateOverlapEvents(false);
					Component->bComponentUseFixedSkelBounds = true;
				}
				if (ForcedLod >= 0)
				{
					Component->SetForcedLOD(ForcedLod + 1);  // 0 = 자동
				}
				Component->SetAnimationMode(EAnimationMode::AnimationSingleNode);
				if (Anim)
				{
					Component->PlayAnimation(Anim, true);
					Component->SetPosition(FMath::Frac(i * 0.37f) * Anim->GetPlayLength(), false);  // 걸음을 엇갈리게
				}
				Nanite += (bAllowNanite && Component->HasValidNaniteData()) ? 1 : 0;
				CrowdActors.Add(Actor);
			}
			UE_LOG(LogGrimPerf, Display, TEXT("[Crowd] %s × %d (나나이트 데이터 %d · 허용 %d · URO %d · 시작 %.0f m · LOD %d · 게임 몸 %d) 애님 %s"), *Mesh->GetName(), CrowdActors.Num(), Nanite, bAllowNanite ? 1 : 0, bUro ? 1 : 0, StartCm / 100.f, ForcedLod, bGameBody ? 1 : 0, Anim ? *Anim->GetName() : TEXT("-"));
		});
	}

	FAutoConsoleCommand GCrowdCommand(
		TEXT("Grim.Perf.Crowd"),
		TEXT("<스켈레탈 메시 경로> <애님 경로> <수> [지연초] [나나이트 0/1] [URO 0/1] [시작 m] [강제 LOD -1] [게임 몸 0/1] — 폰 앞에 걷는 스켈레탈 액터 무리(면 수 견줌 Q307)"),
		FConsoleCommandWithArgsDelegate::CreateStatic(&CrowdCommand));

	FAutoConsoleCommand GSampleCommand(
		TEXT("Grim.Perf.Sample"),
		TEXT("<이름> <초> [지연초] — 그동안의 프레임 · 스레드 · GPU 시간과 드로 콜을 GrimPerf| 한 줄로 로그"),
		FConsoleCommandWithArgsDelegate::CreateStatic(&SampleCommand));

	FAutoConsoleCommand GNetCommand(
		TEXT("Grim.Perf.Net"),
		TEXT("<이름> <초> [지연초] — 그동안의 연결당 주고받은 kB/s · 패킷/s · 복제 객체 수를 GrimPerfNet| 한 줄로 로그"),
		FConsoleCommandWithArgsDelegate::CreateStatic(&NetCommand));

	FAutoConsoleCommand GGotoCommand(
		TEXT("Grim.Perf.Goto"),
		TEXT("<X> <Y> <Yaw> [Pitch] [지연초] — 로컬 폰을 그 XY 땅 위로 옮기고 그 방향을 보게 한다(측정 자리)"),
		FConsoleCommandWithArgsDelegate::CreateStatic(&GotoCommand));
}

#endif
