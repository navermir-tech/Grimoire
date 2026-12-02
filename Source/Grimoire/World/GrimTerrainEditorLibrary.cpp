#include "World/GrimTerrainEditorLibrary.h"

#include "World/GrimTerrainAnalysis.h"
#include "World/GrimTerrainGenerator.h"
#include "Async/ParallelFor.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "HAL/FileManager.h"
#include "ImageCore.h"
#include "ImageUtils.h"
#include "JsonObjectConverter.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

#if WITH_EDITOR
#include "ActorFactories/ActorFactory.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Builders/CubeBuilder.h"
#include "FoliageType_InstancedStaticMesh.h"
#include "GameFramework/Volume.h"
#include "EngineUtils.h"
#include "Landscape.h"
#include "LandscapeEdit.h"
#include "LandscapeEditLayer.h"
#include "LandscapeInfo.h"
#include "LandscapeLayerInfoObject.h"
#include "LandscapeProxy.h"
#include "LandscapeStreamingProxy.h"
#include "LandscapeSubsystem.h"
#include "Materials/MaterialInterface.h"
#include "MeshDescription.h"
#include "StaticMeshAttributes.h"
#include "UObject/Package.h"
#include "WorldPartition/WorldPartition.h"
#include "WorldPartition/WorldPartitionRuntimeHash.h"
#endif

namespace GrimTerrainEditorLocal
{
	/** 파이썬 한 번 실행에서 만든 지형 — GenerateTerrain 이 채운다 */
	struct FCache
	{
		bool bValid = false;
		FGrimTerrainLayout Layout;
		FGrimTerrainMaps Maps;
	};

	FCache& Cache()
	{
		static FCache Instance;
		return Instance;
	}

	bool RequireCache(const TCHAR* Caller)
	{
		if (!Cache().bValid)
		{
			UE_LOG(LogGrimTerrain, Error, TEXT("%s: GenerateTerrain 을 먼저 불러야 한다"), Caller);
			return false;
		}
		return true;
	}

	FString ResolvePath(const FString& Path)
	{
		return FPaths::IsRelative(Path) ? FPaths::ConvertRelativePathToFull(FPaths::ProjectDir(), Path) : Path;
	}

	/** 생성기 순서(지도 U 가 빠름) → 랜드스케이프 순서(월드 X = 지도 V 가 빠름) */
	template <typename T>
	TArray<T> ToLandscapeOrder(const TArray<T>& Source, int32 SizeU, int32 SizeV)
	{
		TArray<T> Result;
		Result.SetNumUninitialized(Source.Num());
		for (int32 V = 0; V < SizeV; ++V)
		{
			for (int32 U = 0; U < SizeU; ++U)
			{
				Result[U * SizeV + V] = Source[V * SizeU + U];
			}
		}
		return Result;
	}

	const TArray<uint8>* WeightsByLayerName(const FGrimTerrainMaps& Maps, FName LayerName)
	{
		if (LayerName == TEXT("Shore")) { return &Maps.Shore; }
		if (LayerName == TEXT("Path")) { return &Maps.Path; }
		if (LayerName == TEXT("Forest")) { return &Maps.Forest; }
		return nullptr;
	}

#if WITH_EDITOR
	/** 있으면 그 에셋, 없으면 새 패키지에 만든다(저장은 파이썬이 한다) */
	template <typename T>
	T* FindOrCreateAsset(const FString& PackagePath, bool& bOutCreated)
	{
		bOutCreated = false;
		const FString ObjectName = FPackageName::GetLongPackageAssetName(PackagePath);
		if (T* Existing = LoadObject<T>(nullptr, *(PackagePath + TEXT(".") + ObjectName), nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			return Existing;
		}
		UPackage* Package = CreatePackage(*PackagePath);
		T* Asset = NewObject<T>(Package, *ObjectName, RF_Public | RF_Standalone | RF_Transactional);
		FAssetRegistryModule::AssetCreated(Asset);
		Package->MarkPackageDirty();
		bOutCreated = true;
		return Asset;
	}
#endif
}

bool UGrimTerrainEditorLibrary::LoadLayoutFromJson(const FString& JsonPath, FGrimTerrainLayout& OutLayout)
{
	FString Text;
	const FString FullPath = GrimTerrainEditorLocal::ResolvePath(JsonPath);
	if (!FFileHelper::LoadFileToString(Text, *FullPath))
	{
		UE_LOG(LogGrimTerrain, Error, TEXT("레이아웃 JSON 을 읽지 못했다: %s"), *FullPath);
		return false;
	}
	OutLayout = FGrimTerrainLayout();
	if (!FJsonObjectConverter::JsonObjectStringToUStruct(Text, &OutLayout, 0, 0))
	{
		UE_LOG(LogGrimTerrain, Error, TEXT("레이아웃 JSON 형식 오류: %s"), *FullPath);
		return false;
	}
	FString Error;
	if (!FGrimTerrainGenerator::Validate(OutLayout, Error))
	{
		UE_LOG(LogGrimTerrain, Error, TEXT("레이아웃 값 오류(%s): %s"), *FullPath, *Error);
		return false;
	}
	return true;
}

UStaticMesh* UGrimTerrainEditorLibrary::BuildWaterSurfaceMesh(const FString& PackagePath, const TArray<FName>& Bodies, UMaterialInterface* Material, float GridStep, FVector& OutPivot)
{
#if WITH_EDITOR
	if (!GrimTerrainEditorLocal::RequireCache(TEXT("BuildWaterSurfaceMesh")))
	{
		return nullptr;
	}
	const FGrimTerrainLayout& L = GrimTerrainEditorLocal::Cache().Layout;
	const FGrimTerrainMaps& Maps = GrimTerrainEditorLocal::Cache().Maps;
	const double Margin = 3.5;
	const double Step = FMath::Max(GridStep, 0.25f);
	FBox2D Box(ForceInit);
	for (const FGrimNaturalCreekData& Creek : Maps.NaturalCreeks)
	{
		if (Bodies.Contains(Creek.Name))
		{
			for (int32 Index = 0; Index < Creek.Points.Num(); ++Index)
			{
				Box += Creek.Points[Index] - FVector2D(Creek.Halves[Index] + Margin);
				Box += Creek.Points[Index] + FVector2D(Creek.Halves[Index] + Margin);
			}
		}
	}
	for (const FGrimNaturalPondData& Pond : Maps.NaturalPonds)
	{
		if (Bodies.Contains(Pond.Name))
		{
			const double R = FMath::Max(Pond.Radii) + Margin;
			Box += Pond.Center - FVector2D(R);
			Box += Pond.Center + FVector2D(R);
		}
	}
	if (!Box.bIsValid)
	{
		UE_LOG(LogGrimTerrain, Error, TEXT("BuildWaterSurfaceMesh: 해당하는 자연 물이 없다"));
		return nullptr;
	}
	const int32 NX = FMath::CeilToInt32((Box.Max.X - Box.Min.X) / Step) + 1;
	const int32 NY = FMath::CeilToInt32((Box.Max.Y - Box.Min.Y) / Step) + 1;
	struct FCell { bool bHas = false; bool bWet = false; double Level = 0.0, Arc = 0.0, Signed = 0.0, Flow = 0.0; };
	TArray<FCell> Grid;
	Grid.SetNum(NX * NY);
	ParallelFor(NY, [&](int32 Y)
	{
		for (int32 X = 0; X < NX; ++X)
		{
			FCell& C = Grid[Y * NX + X];
			const double U = Box.Min.X + X * Step, V = Box.Min.Y + Y * Step;
			C.bHas = FGrimTerrainGenerator::SampleNaturalWater(Maps, Bodies, U, V, Margin, C.Level, C.Arc, C.Signed, C.Flow);
			C.bWet = C.bHas && FGrimTerrainGenerator::SampleHeight(Maps, U, V) < C.Level + 0.2;
			if (C.bWet && C.Flow > 0.0)
			{
				// 개울은 물길 옆 1 m 까지만 — 물길 밖 낮은 땅에 물 조각이 뜨지 않게
				double L2 = 0.0, A2 = 0.0, S2 = 0.0, F2 = 0.0;
				C.bWet = FGrimTerrainGenerator::SampleNaturalWater(Maps, Bodies, U, V, 1.0, L2, A2, S2, F2);
			}
		}
	});

	OutPivot = FGrimTerrainGenerator::MapToWorld(L, Box.GetCenter().X, Box.GetCenter().Y, 0.0);
	FMeshDescription Description;
	FStaticMeshAttributes Attributes(Description);
	Attributes.Register();
	TVertexAttributesRef<FVector3f> Positions = Attributes.GetVertexPositions();
	TVertexInstanceAttributesRef<FVector3f> Normals = Attributes.GetVertexInstanceNormals();
	TVertexInstanceAttributesRef<FVector3f> Tangents = Attributes.GetVertexInstanceTangents();
	TVertexInstanceAttributesRef<float> Signs = Attributes.GetVertexInstanceBinormalSigns();
	TVertexInstanceAttributesRef<FVector4f> Colors = Attributes.GetVertexInstanceColors();
	TVertexInstanceAttributesRef<FVector2f> UVs = Attributes.GetVertexInstanceUVs();
	UVs.SetNumChannels(1);
	const FPolygonGroupID Group = Description.CreatePolygonGroup();
	Attributes.GetPolygonGroupMaterialSlotNames()[Group] = TEXT("Water");
	TArray<FVertexID> VertexIds;
	VertexIds.Init(FVertexID(INDEX_NONE), NX * NY);
	auto GetVertex = [&](int32 X, int32 Y)
	{
		const int32 I = Y * NX + X;
		if (VertexIds[I] == FVertexID(INDEX_NONE))
		{
			const FVector World = FGrimTerrainGenerator::MapToWorld(L, Box.Min.X + X * Step, Box.Min.Y + Y * Step, Grid[I].Level) - OutPivot;
			VertexIds[I] = Description.CreateVertex();
			Positions[VertexIds[I]] = FVector3f(World);
		}
		return VertexIds[I];
	};
	int32 Quads = 0;
	const int32 CornerX[4] = { 0, 0, 1, 1 };
	const int32 CornerY[4] = { 0, 1, 1, 0 };
	for (int32 Y = 0; Y + 1 < NY; ++Y)
	{
		for (int32 X = 0; X + 1 < NX; ++X)
		{
			bool bAllHave = true, bAnyWet = false;
			for (int32 C = 0; C < 4; ++C)
			{
				const FCell& Cell = Grid[(Y + CornerY[C]) * NX + X + CornerX[C]];
				bAllHave &= Cell.bHas;
				bAnyWet |= Cell.bWet;
			}
			if (!bAllHave || !bAnyWet)
			{
				continue;
			}
			TArray<FVertexInstanceID, TInlineAllocator<4>> Instances;
			for (int32 C = 0; C < 4; ++C)
			{
				const FCell& Cell = Grid[(Y + CornerY[C]) * NX + X + CornerX[C]];
				const FVertexInstanceID Instance = Description.CreateVertexInstance(GetVertex(X + CornerX[C], Y + CornerY[C]));
				Normals[Instance] = FVector3f::UpVector;
				Tangents[Instance] = FVector3f::ForwardVector;
				Signs[Instance] = 1.f;
				Colors[Instance] = FVector4f(static_cast<float>(Cell.Flow), 0.f, 0.f, 1.f);
				UVs.Set(Instance, 0, FVector2f(static_cast<float>(Cell.Arc), static_cast<float>(Cell.Signed)));
				Instances.Add(Instance);
			}
			Description.CreatePolygon(Group, Instances);
			++Quads;
		}
	}
	if (Quads == 0)
	{
		UE_LOG(LogGrimTerrain, Error, TEXT("BuildWaterSurfaceMesh: 물 칸이 없다"));
		return nullptr;
	}
	const FString AssetName = FPackageName::GetLongPackageAssetName(PackagePath);
	UPackage* Package = CreatePackage(*PackagePath);
	UStaticMesh* Mesh = FindObject<UStaticMesh>(Package, *AssetName);
	if (!Mesh)
	{
		Mesh = NewObject<UStaticMesh>(Package, *AssetName, RF_Public | RF_Standalone);
		FAssetRegistryModule::AssetCreated(Mesh);
	}
	Mesh->PreEditChange(nullptr);
	Mesh->GetStaticMaterials().Reset();
	Mesh->GetStaticMaterials().Add(FStaticMaterial(Material, TEXT("Water"), TEXT("Water")));
	Mesh->SetNumSourceModels(1);
	FStaticMeshSourceModel& Source = Mesh->GetSourceModel(0);
	Source.BuildSettings.bRecomputeNormals = false;
	Source.BuildSettings.bRecomputeTangents = true;
	Source.BuildSettings.bRemoveDegenerates = true;
	Source.BuildSettings.bGenerateLightmapUVs = false;
	FMeshDescription* Stored = Mesh->CreateMeshDescription(0);
	*Stored = MoveTemp(Description);
	Mesh->CommitMeshDescription(0);
	Mesh->Build(true);
	Mesh->PostEditChange();
	Mesh->MarkPackageDirty();
	UE_LOG(LogGrimTerrain, Display, TEXT("물 표면 메시 %s: 칸 %d, %d × %d m"), *AssetName, Quads, FMath::RoundToInt32(Box.GetSize().X), FMath::RoundToInt32(Box.GetSize().Y));
	return Mesh;
#else
	return nullptr;
#endif
}

bool UGrimTerrainEditorLibrary::GenerateTerrain(const FGrimTerrainLayout& Layout, FGrimTerrainSummary& OutSummary)
{
	FString Error;
	if (!FGrimTerrainGenerator::Validate(Layout, Error))
	{
		UE_LOG(LogGrimTerrain, Error, TEXT("GenerateTerrain: %s"), *Error);
		return false;
	}
	GrimTerrainEditorLocal::FCache& Cache = GrimTerrainEditorLocal::Cache();
	const double Start = FPlatformTime::Seconds();
	Cache.Layout = Layout;
	FGrimTerrainGenerator::Generate(Layout, Cache.Maps);
	Cache.bValid = true;
	OutSummary = FGrimTerrainGenerator::MakeSummary(Layout, Cache.Maps);
	UE_LOG(LogGrimTerrain, Display, TEXT("지형 생성: %d × %d 정점, 높이 %.1f ~ %.1f m, 탑 평지 %.1f m, 물 %d곳 (%.2f초)"),
		OutSummary.SizeX, OutSummary.SizeY, OutSummary.MinHeight, OutSummary.MaxHeight, OutSummary.TowerPlateauHeight,
		OutSummary.Water.Num(), FPlatformTime::Seconds() - Start);
	return true;
}

float UGrimTerrainEditorLibrary::GetGroundHeight(float WorldX, float WorldY)
{
	if (!GrimTerrainEditorLocal::RequireCache(TEXT("GetGroundHeight")))
	{
		return 0.f;
	}
	const GrimTerrainEditorLocal::FCache& Cache = GrimTerrainEditorLocal::Cache();
	const FVector2D Map = FGrimTerrainGenerator::WorldToMap(Cache.Layout, FVector2D(WorldX, WorldY));
	return FGrimTerrainGenerator::SampleHeight(Cache.Maps, Map.X, Map.Y) * 100.f;
}

float UGrimTerrainEditorLibrary::GetSlopeDegrees(float WorldX, float WorldY)
{
	if (!GrimTerrainEditorLocal::RequireCache(TEXT("GetSlopeDegrees")))
	{
		return 0.f;
	}
	const GrimTerrainEditorLocal::FCache& Cache = GrimTerrainEditorLocal::Cache();
	const FVector2D Map = FGrimTerrainGenerator::WorldToMap(Cache.Layout, FVector2D(WorldX, WorldY));
	return FGrimTerrainGenerator::SampleSlopeDeg(Cache.Maps, Map.X, Map.Y);
}

FString UGrimTerrainEditorLibrary::RunTerrainAnalysis()
{
	if (!GrimTerrainEditorLocal::RequireCache(TEXT("RunTerrainAnalysis")))
	{
		return FString();
	}
	const GrimTerrainEditorLocal::FCache& Cache = GrimTerrainEditorLocal::Cache();
	const FGrimTerrainAnalysisResult Result = FGrimTerrainAnalysis::Run(Cache.Layout, Cache.Maps);
	FString Report = Result.ToString();
	for (int32 Index = 0; Index < FMath::Min(Result.SightFailPoints.Num(), 20); ++Index)
	{
		Report += FString::Printf(TEXT("%s(%.0f, %.0f)"), Index == 0 ? TEXT("\n시선 모자란 곳: ") : TEXT(" "), Result.SightFailPoints[Index].X, Result.SightFailPoints[Index].Y);
	}
	for (int32 Index = 0; Index < FMath::Min(Result.Sector.LandmarkFailPoints.Num(), 20); ++Index)
	{
		Report += FString::Printf(TEXT("%s(%.0f, %.0f)"), Index == 0 ? TEXT("\n구간 랜드마크 모자란 곳: ") : TEXT(" "), Result.Sector.LandmarkFailPoints[Index].X, Result.Sector.LandmarkFailPoints[Index].Y);
	}
	for (const FGrimTerrainViewCheck& Check : Cache.Layout.Analysis.ViewChecks)
	{
		const TArray<FName> Seen = FGrimTerrainAnalysis::VisibleFrom(Cache.Layout, Cache.Maps, Check.From.X, Check.From.Y, Check.EyeHeight);
		Report += FString::Printf(TEXT("\n%s 에서 보임(%d):"), *Check.Name.ToString(), Seen.Num());
		for (const FName& Name : Seen)
		{
			Report += TEXT(" ") + Name.ToString();
		}
		for (const FName& Must : Check.MustSee)
		{
			if (!Seen.Contains(Must))
			{
				Report += FString::Printf(TEXT(" [안 보임: %s]"), *Must.ToString());
			}
		}
	}
	UE_LOG(LogGrimTerrain, Display, TEXT("지형 검사:\n%s"), *Report);
	return Report;
}

TArray<FName> UGrimTerrainEditorLibrary::GetVisibleFrom(float MapU, float MapV, float EyeHeight)
{
	if (!GrimTerrainEditorLocal::RequireCache(TEXT("GetVisibleFrom")))
	{
		return TArray<FName>();
	}
	const GrimTerrainEditorLocal::FCache& Cache = GrimTerrainEditorLocal::Cache();
	return FGrimTerrainAnalysis::VisibleFrom(Cache.Layout, Cache.Maps, MapU, MapV, EyeHeight);
}

bool UGrimTerrainEditorLibrary::IsMapPointVisible(float FromU, float FromV, float EyeHeight, float ToU, float ToV, float TargetHeight)
{
	if (!GrimTerrainEditorLocal::RequireCache(TEXT("IsMapPointVisible")))
	{
		return false;
	}
	const FGrimTerrainMaps& Maps = GrimTerrainEditorLocal::Cache().Maps;
	const FVector Eye(FromU, FromV, FGrimTerrainGenerator::SampleHeight(Maps, FromU, FromV) + EyeHeight);
	const FVector Target(ToU, ToV, FGrimTerrainGenerator::SampleHeight(Maps, ToU, ToV) + TargetHeight);
	return FGrimTerrainAnalysis::IsVisible(Maps, Eye, Target);
}

bool UGrimTerrainEditorLibrary::ExportHeightmapR16(const FString& FilePath)
{
	if (!GrimTerrainEditorLocal::RequireCache(TEXT("ExportHeightmapR16")))
	{
		return false;
	}
	const FGrimTerrainMaps& Maps = GrimTerrainEditorLocal::Cache().Maps;
	// 랜드스케이프와 같은 순서(가로 = 월드 X = 북쪽 SizeY 개, 세로 = 동쪽 SizeX 개) — 에디터 랜드스케이프 가져오기에 바로 쓸 수 있게
	const TArray<float> Ordered = GrimTerrainEditorLocal::ToLandscapeOrder(Maps.Heights, Maps.SizeX, Maps.SizeY);
	TArray<uint8> Bytes;
	Bytes.SetNumUninitialized(Ordered.Num() * 2);
	for (int32 Index = 0; Index < Ordered.Num(); ++Index)
	{
		const uint16 Value = FGrimTerrainGenerator::HeightToLandscape(Ordered[Index]);
		Bytes[Index * 2] = static_cast<uint8>(Value & 0xFF);
		Bytes[Index * 2 + 1] = static_cast<uint8>(Value >> 8);
	}
	const FString FullPath = GrimTerrainEditorLocal::ResolvePath(FilePath);
	IFileManager::Get().MakeDirectory(*FPaths::GetPath(FullPath), true);
	return FFileHelper::SaveArrayToFile(Bytes, *FullPath);
}

bool UGrimTerrainEditorLibrary::ExportPreviewImage(const FString& FilePath, int32 Downsample)
{
	if (!GrimTerrainEditorLocal::RequireCache(TEXT("ExportPreviewImage")))
	{
		return false;
	}
	const FGrimTerrainMaps& Maps = GrimTerrainEditorLocal::Cache().Maps;
	const FGrimTerrainLayout& Layout = GrimTerrainEditorLocal::Cache().Layout;
	const int32 Step = FMath::Max(1, Downsample);
	const int32 Width = (Maps.SizeX - 1) / Step + 1;
	const int32 Height = (Maps.SizeY - 1) / Step + 1;
	TArray<FColor> Pixels;
	Pixels.SetNumUninitialized(Width * Height);

	const FLinearColor Low(0.20f, 0.42f, 0.14f);
	const FLinearColor Mid(0.45f, 0.52f, 0.22f);
	const FLinearColor High(0.42f, 0.34f, 0.24f);
	const FLinearColor Rock(0.50f, 0.49f, 0.47f);
	const FLinearColor Sand(0.80f, 0.72f, 0.52f);
	const FLinearColor PathColor(0.62f, 0.48f, 0.30f);
	const FLinearColor ForestColor(0.08f, 0.22f, 0.10f);
	const FVector Light = FVector(-1.0, 1.0, 1.2).GetSafeNormal(); // 북서쪽 위에서

	for (int32 PY = 0; PY < Height; ++PY)
	{
		const int32 Y = FMath::Min((Height - 1 - PY) * Step, Maps.SizeY - 1); // 그림 위 = 북쪽
		for (int32 PX = 0; PX < Width; ++PX)
		{
			const int32 X = FMath::Min(PX * Step, Maps.SizeX - 1);
			const int32 I = Maps.Index(X, Y);
			const double U = X * Maps.QuadSize;
			const double V = Y * Maps.QuadSize;
			const float H = Maps.Heights[I];
			FLinearColor Color;
			if (Maps.WaterDistance[I] < 0.f || H < Layout.SeaLevel)
			{
				const float Depth = FMath::Clamp((Layout.SeaLevel - H) / 20.f, 0.f, 1.f);
				Color = FMath::Lerp(FLinearColor(0.25f, 0.55f, 0.75f), FLinearColor(0.05f, 0.18f, 0.40f), Depth);
			}
			else
			{
				const float T = FMath::Clamp((H - 10.f) / 120.f, 0.f, 1.f);
				Color = T < 0.4f ? FMath::Lerp(Low, Mid, T / 0.4f) : FMath::Lerp(Mid, High, (T - 0.4f) / 0.6f);
				Color = FMath::Lerp(Color, ForestColor, Maps.Forest[I] / 255.f * 0.8f);
				const float Slope = FGrimTerrainGenerator::SampleSlopeDeg(Maps, U, V);
				Color = FMath::Lerp(Color, Rock, FMath::Clamp((Slope - 28.f) / 10.f, 0.f, 1.f));
				Color = FMath::Lerp(Color, Sand, Maps.Shore[I] / 255.f);
				Color = FMath::Lerp(Color, PathColor, Maps.Path[I] / 255.f);
			}
			const double D = Maps.QuadSize * Step;
			const double DX = (FGrimTerrainGenerator::SampleHeight(Maps, U + D, V) - FGrimTerrainGenerator::SampleHeight(Maps, U - D, V)) / (2.0 * D);
			const double DY = (FGrimTerrainGenerator::SampleHeight(Maps, U, V + D) - FGrimTerrainGenerator::SampleHeight(Maps, U, V - D)) / (2.0 * D);
			const FVector Normal = FVector(-DX, -DY, 1.0).GetSafeNormal();
			const float Shade = 0.45f + 0.65f * FMath::Max(0.f, static_cast<float>(Normal | Light));
			Pixels[PY * Width + PX] = (Color * Shade).ToFColor(true);
		}
	}

	// 랜드마크(흰 테두리 큰 점) · POI(묶음마다 같은 색 작은 점) — 그림 위 = 북쪽
	auto Dot = [&](const FVector2D& Map, int32 Radius, const FColor& Fill, const FColor& Rim)
	{
		const int32 CX = FMath::RoundToInt32(Map.X / Maps.QuadSize / Step);
		const int32 CY = Height - 1 - FMath::RoundToInt32(Map.Y / Maps.QuadSize / Step);
		for (int32 DY = -Radius - 1; DY <= Radius + 1; ++DY)
		{
			for (int32 DX = -Radius - 1; DX <= Radius + 1; ++DX)
			{
				const int32 PX = CX + DX;
				const int32 PY = CY + DY;
				const int32 D2 = DX * DX + DY * DY;
				if (PX >= 0 && PY >= 0 && PX < Width && PY < Height && D2 <= (Radius + 1) * (Radius + 1))
				{
					Pixels[PY * Width + PX] = D2 <= Radius * Radius ? Fill : Rim;
				}
			}
		}
	};
	for (const FGrimTerrainPoi& Poi : Layout.Pois)
	{
		const uint32 Hash = GetTypeHash(Poi.Cluster.ToString());
		const FColor Fill = FLinearColor::MakeFromHSV8(static_cast<uint8>(Hash % 255), 210, 255).ToFColor(true);
		Dot(Poi.Center, 3, Fill, FColor::Black);
	}
	for (const FGrimTerrainLandmark& Landmark : Layout.Landmarks)
	{
		Dot(Landmark.Center, 6, FColor(250, 60, 40), FColor::White);
	}

	const FString FullPath = GrimTerrainEditorLocal::ResolvePath(FilePath);
	IFileManager::Get().MakeDirectory(*FPaths::GetPath(FullPath), true);
	const FImageView View(Pixels.GetData(), Width, Height);
	return FImageUtils::SaveImageByExtension(*FullPath, View);
}

bool UGrimTerrainEditorLibrary::ExportRegionPreviewImage(const FString& FilePath, FVector2D MapMin, FVector2D MapMax, float MetersPerPixel, float ContourStep)
{
	if (!GrimTerrainEditorLocal::RequireCache(TEXT("ExportRegionPreviewImage")))
	{
		return false;
	}
	const FGrimTerrainMaps& Maps = GrimTerrainEditorLocal::Cache().Maps;
	const FGrimTerrainLayout& Layout = GrimTerrainEditorLocal::Cache().Layout;
	const double Mpp = FMath::Max(static_cast<double>(MetersPerPixel), 0.1);
	const int32 Width = FMath::Clamp(FMath::CeilToInt32((MapMax.X - MapMin.X) / Mpp), 8, 8192);
	const int32 Height = FMath::Clamp(FMath::CeilToInt32((MapMax.Y - MapMin.Y) / Mpp), 8, 8192);
	TArray<FColor> Pixels;
	Pixels.SetNumUninitialized(Width * Height);
	const FVector Light = FVector(-1.0, 1.0, 1.0).GetSafeNormal();
	const double Step = FMath::Max(static_cast<double>(ContourStep), 0.25);

	auto ToPixel = [&](const FVector2D& Map, int32& OutX, int32& OutY)
	{
		OutX = FMath::RoundToInt32((Map.X - MapMin.X) / Mpp);
		OutY = Height - 1 - FMath::RoundToInt32((Map.Y - MapMin.Y) / Mpp);
	};
	ParallelFor(Height, [&](int32 PY)
	{
		const double V = MapMin.Y + (Height - 1 - PY) * Mpp;
		for (int32 PX = 0; PX < Width; ++PX)
		{
			const double U = MapMin.X + PX * Mpp;
			const int32 I = Maps.NearestIndex(U, V);
			const float H = FGrimTerrainGenerator::SampleHeight(Maps, U, V);
			FLinearColor Color;
			if (Maps.WaterDistance[I] < 0.f || H < Layout.SeaLevel)
			{
				Color = FLinearColor(0.18f, 0.42f, 0.70f);
			}
			else
			{
				const float T = FMath::Clamp((H - 15.f) / 50.f, 0.f, 1.f);
				Color = FMath::Lerp(FLinearColor(0.30f, 0.55f, 0.20f), FLinearColor(0.75f, 0.68f, 0.40f), T);
				const float Slope = FGrimTerrainGenerator::SampleSlopeDeg(Maps, U, V);
				Color = FMath::Lerp(Color, FLinearColor(0.55f, 0.52f, 0.50f), FMath::Clamp((Slope - 25.f) / 10.f, 0.f, 1.f));
				Color = FMath::Lerp(Color, FLinearColor(0.85f, 0.78f, 0.55f), Maps.Shore[I] / 255.f);
				Color = FMath::Lerp(Color, FLinearColor(0.60f, 0.40f, 0.22f), Maps.Path[I] / 255.f);
				// 등고선: 이웃 픽셀과 다른 칸이면 어둡게
				const float HR = FGrimTerrainGenerator::SampleHeight(Maps, U + Mpp, V);
				const float HU = FGrimTerrainGenerator::SampleHeight(Maps, U, V + Mpp);
				const int32 Band = FMath::FloorToInt32(H / Step);
				if (Band != FMath::FloorToInt32(HR / Step) || Band != FMath::FloorToInt32(HU / Step))
				{
					Color = FMath::Lerp(Color, FLinearColor(0.10f, 0.12f, 0.08f), (Band % 5 == 0) ? 0.65f : 0.35f);
				}
			}
			const double D = FMath::Max(Mpp, 1.0);
			const double DX = (FGrimTerrainGenerator::SampleHeight(Maps, U + D, V) - FGrimTerrainGenerator::SampleHeight(Maps, U - D, V)) / (2.0 * D);
			const double DY = (FGrimTerrainGenerator::SampleHeight(Maps, U, V + D) - FGrimTerrainGenerator::SampleHeight(Maps, U, V - D)) / (2.0 * D);
			const FVector Normal = FVector(-DX * 2.0, -DY * 2.0, 1.0).GetSafeNormal();
			const float Shade = 0.40f + 0.70f * FMath::Max(0.f, static_cast<float>(Normal | Light));
			Pixels[PY * Width + PX] = (Color * Shade).ToFColor(true);
		}
	});

	auto Dot = [&](const FVector2D& Map, int32 Radius, const FColor& Fill, const FColor& Rim)
	{
		int32 CX = 0, CY = 0;
		ToPixel(Map, CX, CY);
		for (int32 DY = -Radius - 1; DY <= Radius + 1; ++DY)
		{
			for (int32 DX = -Radius - 1; DX <= Radius + 1; ++DX)
			{
				const int32 PX = CX + DX;
				const int32 PY = CY + DY;
				const int32 D2 = DX * DX + DY * DY;
				if (PX >= 0 && PY >= 0 && PX < Width && PY < Height && D2 <= (Radius + 1) * (Radius + 1))
				{
					Pixels[PY * Width + PX] = D2 <= Radius * Radius ? Fill : Rim;
				}
			}
		}
	};
	auto Line = [&](const FVector2D& A, const FVector2D& B, const FColor& Color)
	{
		const double Length = FVector2D::Distance(A, B);
		const int32 Steps = FMath::Max(1, FMath::CeilToInt32(Length / (Mpp * 0.5)));
		for (int32 S = 0; S <= Steps; ++S)
		{
			int32 PX = 0, PY = 0;
			ToPixel(FMath::Lerp(A, B, static_cast<double>(S) / Steps), PX, PY);
			for (int32 W = 0; W < 2; ++W)
			{
				if (PX + W >= 0 && PY >= 0 && PX + W < Width && PY < Height)
				{
					Pixels[PY * Width + PX + W] = Color;
				}
			}
		}
	};
	const TArray<FVector2D>& Sector = Layout.Analysis.Sector.Polygon;
	for (int32 Index = 0; Index < Sector.Num(); ++Index)
	{
		Line(Sector[Index], Sector[(Index + 1) % Sector.Num()], FColor(230, 30, 30));
	}
	for (const FGrimTerrainPlacedHill& Hill : Maps.PlacedHills)
	{
		Dot(Hill.Center, Hill.bSmallShape ? 0 : 1, Hill.bSmallShape ? FColor(90, 90, 90) : FColor::Black, Hill.bSmallShape ? FColor(90, 90, 90) : FColor::Black);
	}
	for (const FGrimTerrainPoi& Poi : Layout.Pois)
	{
		const uint32 Hash = GetTypeHash(Poi.Cluster.ToString());
		Dot(Poi.Center, FMath::Max(2, FMath::RoundToInt32(4.0 / Mpp)), FLinearColor::MakeFromHSV8(static_cast<uint8>(Hash % 255), 210, 255).ToFColor(true), FColor::Black);
	}
	for (const FGrimTerrainLandmark& Landmark : Layout.Landmarks)
	{
		Dot(Landmark.Center, FMath::Max(4, FMath::RoundToInt32(8.0 / Mpp)), FColor(250, 60, 40), FColor::White);
	}
	const FString FullPath = GrimTerrainEditorLocal::ResolvePath(FilePath);
	IFileManager::Get().MakeDirectory(*FPaths::GetPath(FullPath), true);
	const FImageView View(Pixels.GetData(), Width, Height);
	return FImageUtils::SaveImageByExtension(*FullPath, View);
}

bool UGrimTerrainEditorLibrary::ExportParchmentMap(const FString& FilePath, float MetersPerPixel, float ContourStep)
{
	if (!GrimTerrainEditorLocal::RequireCache(TEXT("ExportParchmentMap")))
	{
		return false;
	}
	const FGrimTerrainMaps& Maps = GrimTerrainEditorLocal::Cache().Maps;
	const FGrimTerrainLayout& Layout = GrimTerrainEditorLocal::Cache().Layout;
	const double Mpp = FMath::Max(static_cast<double>(MetersPerPixel), 0.25);
	const double SizeU = (Maps.SizeX - 1) * Maps.QuadSize;
	const double SizeV = (Maps.SizeY - 1) * Maps.QuadSize;
	const int32 Width = FMath::Clamp(FMath::CeilToInt32(SizeU / Mpp), 8, 8192);
	const int32 Height = FMath::Clamp(FMath::CeilToInt32(SizeV / Mpp), 8, 8192);
	const double Step = FMath::Max(static_cast<double>(ContourStep), 1.0);
	const FVector Light = FVector(-1.0, 1.0, 1.4).GetSafeNormal(); // 북서쪽 위에서

	// 종이 결: 낮은 주파수 얼룩 + 고운 알갱이(픽셀 해시)
	auto Hash = [](int32 X, int32 Y) -> float
	{
		uint32 H = static_cast<uint32>(X) * 73856093u ^ static_cast<uint32>(Y) * 19349663u;
		H = (H ^ (H >> 13)) * 1274126177u;
		return static_cast<float>(H & 0xFFFF) / 65535.f;
	};
	auto IsWaterAt = [&](double U, double V)
	{
		const int32 I = Maps.NearestIndex(U, V);
		return Maps.WaterDistance[I] < 0.f || FGrimTerrainGenerator::SampleHeight(Maps, U, V) < Layout.SeaLevel;
	};

	const FLinearColor Paper(0.90f, 0.84f, 0.70f);
	const FLinearColor LowLand(0.86f, 0.85f, 0.68f);
	const FLinearColor HighLand(0.82f, 0.74f, 0.60f);
	const FLinearColor ForestTint(0.66f, 0.72f, 0.55f);
	const FLinearColor ForestInk(0.36f, 0.44f, 0.30f);
	const FLinearColor WaterWash(0.66f, 0.76f, 0.76f);
	const FLinearColor WaterDeep(0.52f, 0.66f, 0.70f);
	const FLinearColor ShoreInk(0.26f, 0.38f, 0.42f);
	const FLinearColor ContourInk(0.55f, 0.42f, 0.30f);
	const FLinearColor RoadInk(0.50f, 0.30f, 0.18f);
	const FLinearColor CliffInk(0.45f, 0.36f, 0.28f);

	TArray<FColor> Pixels;
	Pixels.SetNumUninitialized(Width * Height);
	ParallelFor(Height, [&](int32 PY)
	{
		const double V = (Height - 1 - PY + 0.5) * Mpp; // 그림 위 = 북쪽
		for (int32 PX = 0; PX < Width; ++PX)
		{
			const double U = (PX + 0.5) * Mpp;
			const int32 I = Maps.NearestIndex(U, V);
			const float H = FGrimTerrainGenerator::SampleHeight(Maps, U, V);
			const float Mottle = FMath::PerlinNoise2D(FVector2D(U / 220.0, V / 220.0)) * 0.5f + FMath::PerlinNoise2D(FVector2D(U / 61.0, V / 61.0)) * 0.25f;
			const float Grain = Hash(PX, PY) - 0.5f;
			FLinearColor Color = Paper * (1.f + Mottle * 0.10f + Grain * 0.035f);

			const bool bWater = Maps.WaterDistance[I] < 0.f || H < Layout.SeaLevel;
			if (bWater)
			{
				const float Depth = FMath::Clamp((Layout.SeaLevel - H) / 12.f, 0.f, 1.f);
				Color = FMath::Lerp(Color, FMath::Lerp(WaterWash, WaterDeep, Depth), 0.85f);
				// 옛 지도식 물가 평행선(바다: 얕은 깊이 띠)
				if (H < Layout.SeaLevel)
				{
					const float D = Layout.SeaLevel - H;
					if (FMath::Abs(D - 1.2f) < 0.18f || FMath::Abs(D - 3.0f) < 0.18f)
					{
						Color = FMath::Lerp(Color, ShoreInk, 0.28f);
					}
				}
				// 물가 선: 이웃이 땅이면 진하게
				if (!IsWaterAt(U + Mpp, V) || !IsWaterAt(U - Mpp, V) || !IsWaterAt(U, V + Mpp) || !IsWaterAt(U, V - Mpp))
				{
					Color = FMath::Lerp(Color, ShoreInk, 0.75f);
				}
			}
			else
			{
				const float T = FMath::Clamp((H - 20.f) / 90.f, 0.f, 1.f);
				Color = Color * FMath::Lerp(LowLand, HighLand, T) / Paper;
				// 옅은 음영(흐린 종이 지도 — 세기를 낮게)
				const double D = FMath::Max(Mpp, 1.0);
				const double DX = (FGrimTerrainGenerator::SampleHeight(Maps, U + D, V) - FGrimTerrainGenerator::SampleHeight(Maps, U - D, V)) / (2.0 * D);
				const double DY = (FGrimTerrainGenerator::SampleHeight(Maps, U, V + D) - FGrimTerrainGenerator::SampleHeight(Maps, U, V - D)) / (2.0 * D);
				const FVector Normal = FVector(-DX * 1.5, -DY * 1.5, 1.0).GetSafeNormal();
				const float Shade = FMath::Max(0.f, static_cast<float>(Normal | Light));
				Color *= 0.80f + 0.26f * Shade;
				// 숲: 옅은 초록 물 + 점 찍기
				const float Forest = Maps.Forest[I] / 255.f;
				if (Forest > 0.05f)
				{
					Color = FMath::Lerp(Color, ForestTint, Forest * 0.45f);
					const bool bStipple = ((PX + (PY / 3) * 2) % 4 == 0) && (PY % 3 == 0) && Hash(PX + 17, PY + 3) < Forest * 0.9f;
					if (bStipple)
					{
						Color = FMath::Lerp(Color, ForestInk, 0.55f);
					}
				}
				// 가파른 곳: 갈색 빗금
				const float Slope = FGrimTerrainGenerator::SampleSlopeDeg(Maps, U, V);
				if (Slope > 30.f && ((PX + PY) % 3 == 0))
				{
					Color = FMath::Lerp(Color, CliffInk, FMath::Clamp((Slope - 30.f) / 12.f, 0.f, 0.6f));
				}
				// 등고선
				const float HR = FGrimTerrainGenerator::SampleHeight(Maps, U + Mpp, V);
				const float HU = FGrimTerrainGenerator::SampleHeight(Maps, U, V + Mpp);
				const int32 Band = FMath::FloorToInt32(H / Step);
				if (Band != FMath::FloorToInt32(HR / Step) || Band != FMath::FloorToInt32(HU / Step))
				{
					Color = FMath::Lerp(Color, ContourInk, (Band % 5 == 0) ? 0.40f : 0.20f);
				}
				// 큰길: 갈색 잉크
				const float Path = Maps.Path[I] / 255.f;
				if (Path > 0.25f)
				{
					Color = FMath::Lerp(Color, RoadInk, FMath::Clamp((Path - 0.25f) * 1.6f, 0.f, 0.85f));
				}
			}
			// 가장자리 그늘(종이 끝)
			const float EdgeX = FMath::Min(PX, Width - 1 - PX) / static_cast<float>(Width);
			const float EdgeY = FMath::Min(PY, Height - 1 - PY) / static_cast<float>(Height);
			const float Edge = FMath::Clamp(FMath::Min(EdgeX * 18.f, EdgeY * 36.f), 0.f, 1.f);
			Color *= FMath::Lerp(0.78f, 1.f, Edge);
			Color.A = 1.f;
			Pixels[PY * Width + PX] = Color.ToFColor(true);
		}
	});

	const FString FullPath = GrimTerrainEditorLocal::ResolvePath(FilePath);
	IFileManager::Get().MakeDirectory(*FPaths::GetPath(FullPath), true);
	const FImageView View(Pixels.GetData(), Width, Height);
	const bool bOk = FImageUtils::SaveImageByExtension(*FullPath, View, 92);
	UE_LOG(LogGrimTerrain, Log, TEXT("ExportParchmentMap: %s %d x %d (%.2f m/px) %s"), *FullPath, Width, Height, Mpp, bOk ? TEXT("") : TEXT("실패"));
	return bOk;
}

UObject* UGrimTerrainEditorLibrary::CreateLayerInfoAsset(const FString& PackagePath, FName LayerName, FLinearColor DebugColor)
{
#if WITH_EDITOR
	bool bCreated = false;
	ULandscapeLayerInfoObject* Info = GrimTerrainEditorLocal::FindOrCreateAsset<ULandscapeLayerInfoObject>(PackagePath, bCreated);
	if (bCreated)
	{
		Info->SetLayerName(LayerName, false);
		Info->SetBlendMethod(ELandscapeTargetLayerBlendMethod::None, false);
		Info->SetLayerUsageDebugColor(DebugColor, false, EPropertyChangeType::ValueSet);
	}
	return Info;
#else
	return nullptr;
#endif
}

UObject* UGrimTerrainEditorLibrary::CreateFoliageTypeAsset(const FString& PackagePath, UStaticMesh* Mesh, UMaterialInterface* Material, int32 CullStartCm, int32 CullEndCm, bool bBlockCollision, bool bCastShadow)
{
#if WITH_EDITOR
	bool bCreated = false;
	UFoliageType_InstancedStaticMesh* Type = GrimTerrainEditorLocal::FindOrCreateAsset<UFoliageType_InstancedStaticMesh>(PackagePath, bCreated);
	if (bCreated)
	{
		Type->Mesh = Mesh;
		Type->OverrideMaterials.Reset();
		if (Material)
		{
			Type->OverrideMaterials.Add(Material);
		}
		Type->CullDistance = FInt32Interval(CullStartCm, CullEndCm);
		Type->CastShadow = bCastShadow;
		Type->BodyInstance.SetCollisionProfileName(bBlockCollision ? TEXT("BlockAll") : TEXT("NoCollision"));
	}
	return Type;
#else
	return nullptr;
#endif
}

AActor* UGrimTerrainEditorLibrary::CreateLandscape(const UObject* WorldContextObject, UMaterialInterface* Material, const TArray<UObject*>& LayerInfos, int32 GridSizeInComponents, bool bSpatiallyLoaded)
{
#if WITH_EDITOR
	if (!GrimTerrainEditorLocal::RequireCache(TEXT("CreateLandscape")))
	{
		return nullptr;
	}
	// 랜드스케이프 편집 레이어는 GPU 로 최종 높이 지도를 합친다 — -nullrhi 면 그림 높이 지도가 0(-256 m)으로 저장된다(충돌만 맞음).
	// 헤드리스 커맨드렛은 -AllowCommandletRendering 으로 RHI 를 켜고 돌린다(docs/systems/terrain.md).
	if (!FApp::CanEverRender())
	{
		UE_LOG(LogGrimTerrain, Error, TEXT("CreateLandscape: 렌더링이 꺼져 있다(-nullrhi). -AllowCommandletRendering 으로 RHI 를 켜고 다시 돌린다"));
		return nullptr;
	}
	UWorld* World = WorldContextObject ? WorldContextObject->GetWorld() : nullptr;
	if (!World)
	{
		UE_LOG(LogGrimTerrain, Error, TEXT("CreateLandscape: 월드 없음"));
		return nullptr;
	}
	const GrimTerrainEditorLocal::FCache& Cache = GrimTerrainEditorLocal::Cache();
	const FGrimTerrainLayout& Layout = Cache.Layout;
	const FGrimTerrainMaps& Maps = Cache.Maps;
	const FGrimTerrainSummary Summary = FGrimTerrainGenerator::MakeSummary(Layout, Maps);

	// 랜드스케이프 로컬 X = 월드 X = 북쪽(지도 V), 로컬 Y = 동쪽(지도 U)
	const int32 LandscapeSizeX = Maps.SizeY;
	const int32 LandscapeSizeY = Maps.SizeX;
	const TArray<float> OrderedHeights = GrimTerrainEditorLocal::ToLandscapeOrder(Maps.Heights, Maps.SizeX, Maps.SizeY);
	TArray<uint16> Heights;
	Heights.SetNumUninitialized(OrderedHeights.Num());
	for (int32 Index = 0; Index < OrderedHeights.Num(); ++Index)
	{
		Heights[Index] = FGrimTerrainGenerator::HeightToLandscape(OrderedHeights[Index], Summary.LandscapeScale.Z);
	}

	TArray<FLandscapeImportLayerInfo> ImportLayers;
	TArray<ULandscapeLayerInfoObject*> Infos;
	for (UObject* Object : LayerInfos)
	{
		ULandscapeLayerInfoObject* Info = Cast<ULandscapeLayerInfoObject>(Object);
		const TArray<uint8>* Weights = Info ? GrimTerrainEditorLocal::WeightsByLayerName(Maps, Info->GetLayerName()) : nullptr;
		if (!Weights)
		{
			UE_LOG(LogGrimTerrain, Warning, TEXT("CreateLandscape: 모르는 레이어 정보 %s — 건너뜀"), *GetNameSafe(Object));
			continue;
		}
		FLandscapeImportLayerInfo& Import = ImportLayers.Emplace_GetRef(Info->GetLayerName());
		Import.LayerInfo = Info;
		Import.LayerData = GrimTerrainEditorLocal::ToLandscapeOrder(*Weights, Maps.SizeX, Maps.SizeY);
		Infos.Add(Info);
	}

	TMap<FGuid, TArray<uint16>> HeightDataPerLayers;
	HeightDataPerLayers.Add(FGuid(), MoveTemp(Heights));
	TMap<FGuid, TArray<FLandscapeImportLayerInfo>> MaterialLayerDataPerLayers;
	MaterialLayerDataPerLayers.Add(FGuid(), MoveTemp(ImportLayers));

	ALandscape* Landscape = World->SpawnActor<ALandscape>(Summary.LandscapeLocation, FRotator::ZeroRotator);
	if (!Landscape)
	{
		UE_LOG(LogGrimTerrain, Error, TEXT("CreateLandscape: 랜드스케이프 액터를 만들지 못했다"));
		return nullptr;
	}
	Landscape->LandscapeMaterial = Material;
	Landscape->SetActorRelativeScale3D(Summary.LandscapeScale);
	Landscape->bAreNewLandscapeActorsSpatiallyLoaded = bSpatiallyLoaded;
	Landscape->SetActorLabel(TEXT("Landscape_OpenBeta"));
	Landscape->Import(FGuid::NewGuid(), 0, 0, LandscapeSizeX - 1, LandscapeSizeY - 1, Layout.SectionsPerComponent, Layout.SectionQuads,
		HeightDataPerLayers, TEXT(""), MaterialLayerDataPerLayers, ELandscapeImportAlphamapType::Additive, TArrayView<const FLandscapeLayer>());

	ULandscapeInfo* Info = Landscape->GetLandscapeInfo();
	if (!Info)
	{
		UE_LOG(LogGrimTerrain, Error, TEXT("CreateLandscape: LandscapeInfo 없음"));
		return Landscape;
	}
	Info->UpdateLayerInfoMap(Landscape);
	for (ULandscapeLayerInfoObject* LayerInfo : Infos)
	{
		if (!Landscape->HasTargetLayer(LayerInfo->GetLayerName()))
		{
			Landscape->AddTargetLayer(LayerInfo->GetLayerName(), FLandscapeTargetLayerSettings(LayerInfo));
		}
	}

	ULandscapeSubsystem* LandscapeSubsystem = World->GetSubsystem<ULandscapeSubsystem>();
	if (LandscapeSubsystem && LandscapeSubsystem->IsGridBased() && GridSizeInComponents > 0)
	{
		LandscapeSubsystem->ChangeGridSize(Info, static_cast<uint32>(GridSizeInComponents));
	}
	int32 ProxyCount = 0;
	Info->ForEachLandscapeProxy([&ProxyCount, bSpatiallyLoaded](ALandscapeProxy* Proxy)
	{
		if (Cast<ALandscapeStreamingProxy>(Proxy))
		{
			++ProxyCount;
			if (Proxy->CanChangeIsSpatiallyLoadedFlag())
			{
				Proxy->SetIsSpatiallyLoaded(bSpatiallyLoaded);
			}
		}
		return true;
	});
	UE_LOG(LogGrimTerrain, Display, TEXT("랜드스케이프: %d × %d 정점(X 북 × Y 동), 구성 요소 %d × %d (섹션 %d칸 × %d²), 스트리밍 프록시 %d개(격자 %d 구성 요소, 공간 로드 %s)"),
		LandscapeSizeX, LandscapeSizeY, Layout.ComponentsY, Layout.ComponentsX, Layout.SectionQuads, Layout.SectionsPerComponent,
		ProxyCount, GridSizeInComponents, bSpatiallyLoaded ? TEXT("켬") : TEXT("끔"));
	return Landscape;
#else
	return nullptr;
#endif
}

TArray<FTransform> UGrimTerrainEditorLibrary::GetFoliageTransforms(FName RuleName, const FTransform& PartOffset)
{
	TArray<FTransform> Transforms;
	if (!GrimTerrainEditorLocal::RequireCache(TEXT("GetFoliageTransforms")))
	{
		return Transforms;
	}
	const GrimTerrainEditorLocal::FCache& Cache = GrimTerrainEditorLocal::Cache();
	const FGrimTerrainFoliageRule* Rule = Cache.Layout.Foliage.FindByPredicate([RuleName](const FGrimTerrainFoliageRule& Each) { return Each.Name == RuleName; });
	if (!Rule)
	{
		UE_LOG(LogGrimTerrain, Error, TEXT("GetFoliageTransforms: 레이아웃에 식생 규칙 %s 가 없다"), *RuleName.ToString());
		return Transforms;
	}
	FGrimTerrainGenerator::ScatterFoliage(Cache.Layout, Cache.Maps, *Rule, Transforms);
	for (FTransform& Each : Transforms)
	{
		Each = PartOffset * Each;
	}
	return Transforms;
}

bool UGrimTerrainEditorLibrary::GetFoliageInstances(FName RuleName, const FTransform& PartOffset, TArray<FTransform>& OutTransforms, TArray<float>& OutVariants)
{
	OutTransforms.Reset();
	OutVariants.Reset();
	if (!GrimTerrainEditorLocal::RequireCache(TEXT("GetFoliageInstances")))
	{
		return false;
	}
	const GrimTerrainEditorLocal::FCache& Cache = GrimTerrainEditorLocal::Cache();
	const FGrimTerrainFoliageRule* Rule = Cache.Layout.Foliage.FindByPredicate([RuleName](const FGrimTerrainFoliageRule& Each) { return Each.Name == RuleName; });
	if (!Rule)
	{
		UE_LOG(LogGrimTerrain, Error, TEXT("GetFoliageInstances: 레이아웃에 식생 규칙 %s 가 없다"), *RuleName.ToString());
		return false;
	}
	FGrimTerrainGenerator::ScatterFoliage(Cache.Layout, Cache.Maps, *Rule, OutTransforms, &OutVariants);
	for (FTransform& Each : OutTransforms)
	{
		Each = PartOffset * Each;
	}
	return true;
}

FString UGrimTerrainEditorLibrary::ConfigureWorldPartition(const UObject* WorldContextObject, int32 CellSizeCm, int32 LoadingRangeCm)
{
#if WITH_EDITOR
	UWorld* World = WorldContextObject ? WorldContextObject->GetWorld() : nullptr;
	UWorldPartition* Partition = World ? World->GetWorldPartition() : nullptr;
	UObject* Hash = Partition ? Partition->RuntimeHash.Get() : nullptr;
	if (!Hash)
	{
		UE_LOG(LogGrimTerrain, Warning, TEXT("ConfigureWorldPartition: World Partition 런타임 해시가 없다"));
		return FString();
	}

	// 숫자 속성 하나를 이름으로 바꾼다(정수 · 실수 모두)
	auto SetNumber = [](UStruct* Type, void* Container, const TCHAR* Name, int64 Value) -> bool
	{
		FNumericProperty* Property = FindFProperty<FNumericProperty>(Type, Name);
		if (!Property)
		{
			return false;
		}
		void* Address = Property->ContainerPtrToValuePtr<void>(Container);
		if (Property->IsFloatingPoint())
		{
			Property->SetFloatingPointPropertyValue(Address, static_cast<double>(Value));
		}
		else
		{
			Property->SetIntPropertyValue(Address, Value);
		}
		return true;
	};

	Hash->Modify();
	FString Result;
	if (FArrayProperty* Partitions = FindFProperty<FArrayProperty>(Hash->GetClass(), TEXT("RuntimePartitions")))
	{
		// RuntimeHashSet: RuntimePartitions[0].MainLayer(URuntimePartitionLHGrid).CellSize · LoadingRange
		FScriptArrayHelper Array(Partitions, Partitions->ContainerPtrToValuePtr<void>(Hash));
		FStructProperty* Inner = CastField<FStructProperty>(Partitions->Inner);
		if (Array.Num() > 0 && Inner)
		{
			FObjectProperty* MainLayerProperty = FindFProperty<FObjectProperty>(Inner->Struct, TEXT("MainLayer"));
			UObject* MainLayer = MainLayerProperty ? MainLayerProperty->GetObjectPropertyValue_InContainer(Array.GetRawPtr(0)) : nullptr;
			if (MainLayer)
			{
				MainLayer->Modify();
				const bool bCell = SetNumber(MainLayer->GetClass(), MainLayer, TEXT("CellSize"), CellSizeCm);
				const bool bRange = SetNumber(MainLayer->GetClass(), MainLayer, TEXT("LoadingRange"), LoadingRangeCm);
				Result = FString::Printf(TEXT("RuntimeHashSet %s(%s): 셀 %s, 스트리밍 거리 %s"), *Hash->GetName(), *MainLayer->GetClass()->GetName(),
					bCell ? *FString::Printf(TEXT("%d cm"), CellSizeCm) : TEXT("못 바꿈"), bRange ? *FString::Printf(TEXT("%d cm"), LoadingRangeCm) : TEXT("못 바꿈"));
			}
		}
	}
	else if (FArrayProperty* Grids = FindFProperty<FArrayProperty>(Hash->GetClass(), TEXT("Grids")))
	{
		// RuntimeSpatialHash: Grids[0].CellSize · LoadingRange
		FScriptArrayHelper Array(Grids, Grids->ContainerPtrToValuePtr<void>(Hash));
		FStructProperty* Inner = CastField<FStructProperty>(Grids->Inner);
		if (Array.Num() > 0 && Inner)
		{
			const bool bCell = SetNumber(Inner->Struct, Array.GetRawPtr(0), TEXT("CellSize"), CellSizeCm);
			const bool bRange = SetNumber(Inner->Struct, Array.GetRawPtr(0), TEXT("LoadingRange"), LoadingRangeCm);
			Result = FString::Printf(TEXT("RuntimeSpatialHash: 셀 %s, 스트리밍 거리 %s"),
				bCell ? *FString::Printf(TEXT("%d cm"), CellSizeCm) : TEXT("못 바꿈"), bRange ? *FString::Printf(TEXT("%d cm"), LoadingRangeCm) : TEXT("못 바꿈"));
		}
	}
	if (Result.IsEmpty())
	{
		UE_LOG(LogGrimTerrain, Warning, TEXT("ConfigureWorldPartition: 모르는 런타임 해시 %s"), *Hash->GetClass()->GetName());
		return FString();
	}
	World->GetOutermost()->MarkPackageDirty();
	UE_LOG(LogGrimTerrain, Display, TEXT("World Partition: %s"), *Result);
	return Result;
#else
	return FString();
#endif
}

AActor* UGrimTerrainEditorLibrary::SpawnBoxVolume(const UObject* WorldContextObject, TSubclassOf<AActor> VolumeClass, FVector Center, FVector Extent, float Yaw)
{
#if WITH_EDITOR
	UWorld* World = WorldContextObject ? WorldContextObject->GetWorld() : nullptr;
	if (!World || !VolumeClass || !VolumeClass->IsChildOf(AVolume::StaticClass()))
	{
		UE_LOG(LogGrimTerrain, Error, TEXT("SpawnBoxVolume: 월드나 볼륨 클래스가 없다(%s)"), *GetNameSafe(VolumeClass.Get()));
		return nullptr;
	}
	AVolume* Volume = World->SpawnActor<AVolume>(VolumeClass.Get(), Center, FRotator(0.f, Yaw, 0.f));
	if (!Volume)
	{
		return nullptr;
	}
	UCubeBuilder* Builder = NewObject<UCubeBuilder>();
	Builder->X = Extent.X * 2.f;
	Builder->Y = Extent.Y * 2.f;
	Builder->Z = Extent.Z * 2.f;
	UActorFactory::CreateBrushForVolumeActor(Volume, Builder);
	return Volume;
#else
	return nullptr;
#endif
}

int32 UGrimTerrainEditorLibrary::LowerLandscapeInCircle(const UObject* WorldContextObject, FVector2D Center, float Radius, float TargetZ)
{
#if WITH_EDITOR
	UWorld* World = WorldContextObject ? WorldContextObject->GetWorld() : nullptr;
	ALandscape* Landscape = nullptr;
	if (World)
	{
		for (TActorIterator<ALandscape> It(World); It; ++It)
		{
			Landscape = *It;
			break;
		}
	}
	ULandscapeInfo* Info = Landscape ? Landscape->GetLandscapeInfo() : nullptr;
	if (!Info)
	{
		UE_LOG(LogGrimTerrain, Error, TEXT("LowerLandscapeInCircle: 랜드스케이프 없음"));
		return -1;
	}
	const FTransform Xf = Landscape->GetActorTransform();
	const FVector Loc = Xf.GetLocation();
	const FVector Scale = Xf.GetScale3D();
	int32 X1 = FMath::FloorToInt((Center.X - Radius - Loc.X) / Scale.X) - 1;
	int32 Y1 = FMath::FloorToInt((Center.Y - Radius - Loc.Y) / Scale.Y) - 1;
	int32 X2 = FMath::CeilToInt((Center.X + Radius - Loc.X) / Scale.X) + 1;
	int32 Y2 = FMath::CeilToInt((Center.Y + Radius - Loc.Y) / Scale.Y) + 1;
	const float Local = (TargetZ - Loc.Z) / Scale.Z;
	const uint16 Target = static_cast<uint16>(FMath::Clamp(FMath::RoundToInt(Local * 128.f + 32768.f), 0, 65535));   // LANDSCAPE_ZSCALE = 1/128
	const FGuid LayerGuid = Landscape->HasLayersContent() && Landscape->GetEditLayerConst(0) ? Landscape->GetEditLayerConst(0)->GetGuid() : FGuid();
	int32 Changed = 0;
	{
		FScopedSetLandscapeEditingLayer Scope(Landscape, LayerGuid, [Landscape] { Landscape->RequestLayersContentUpdateForceAll(); });
		FLandscapeEditDataInterface Edit(Info);
		const int32 W = X2 - X1 + 1;
		const int32 H = Y2 - Y1 + 1;
		TArray<uint16> Data;
		Data.SetNumZeroed(W * H);
		int32 GX1 = X1, GY1 = Y1, GX2 = X2, GY2 = Y2;
		Edit.GetHeightData(GX1, GY1, GX2, GY2, Data.GetData(), W);
		for (int32 Y = Y1; Y <= Y2; ++Y)
		{
			for (int32 X = X1; X <= X2; ++X)
			{
				const float WX = Loc.X + X * Scale.X;
				const float WY = Loc.Y + Y * Scale.Y;
				if (FVector2D::Distance(FVector2D(WX, WY), Center) > Radius)
				{
					continue;
				}
				uint16& V = Data[(Y - Y1) * W + (X - X1)];
				if (V > Target)
				{
					V = Target;
					++Changed;
				}
			}
		}
		if (Changed > 0)
		{
			Edit.SetHeightData(X1, Y1, X2, Y2, Data.GetData(), W, true);
			Edit.Flush();
		}
	}
	if (Changed > 0)
	{
		Landscape->ForceUpdateLayersContent();
		Landscape->MarkPackageDirty();
	}
	UE_LOG(LogGrimTerrain, Display, TEXT("LowerLandscapeInCircle: (%.0f, %.0f) 반지름 %.0f cm → Z %.0f 아래로, 정점 %d 개(레이어 %s)"),
		Center.X, Center.Y, Radius, TargetZ, Changed, *LayerGuid.ToString());
	return Changed;
#else
	return -1;
#endif
}
