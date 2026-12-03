# 마켓 · Fab 에셋 팩

> 2026-11-07 결정: 받은 팩은 **로컬에만** 두고, 레벨에서 **실제로 쓰는 에셋만** 저장소(LFS)에 올린다. 팩을 통째로 올리면 수 GB 라 GitHub LFS 무료 한도를 넘는다.
> 후보 목록 · 라이선스는 [Fab 무료 에셋 후보](../art/fab-free-assets).

## 규칙

- 팩은 들어온 폴더 그대로 둔다(`Content/<팩 이름>/`, Megascans 는 `Content/Fab/Megascans/`). `Content/Grimoire/` 로 옮기지 않는다.
- `.gitignore` 가 `Content/` 아래를 기본으로 뺀다. 저장소에 들어가는 폴더는 `Content/Grimoire/`, 엔진 샘플(`Characters` · `Input` · `NiagaraExamples`), 우리 맵의 `__ExternalActors__/Grimoire/` · `__ExternalObjects__/Grimoire/` 뿐이다.
- 그래서 새 팩을 받아도 `git status` 에 뜨지 않는다. 받은 팩은 아래 「받은 팩」 표에 한 줄 더한다.
- **CC BY 팩을 게임에 넣으면 같은 커밋에서 [크레딧](../art/credits)에 한 줄 더한다**(저작자 · 에셋 · 라이선스 링크 · 쓰는 곳 · 고친 점). 작가와 라이선스는 Fab 목록 페이지에서 직접 확인한다. 받아만 둔 CC BY 팩(`Medieval_Room_Kit` 등)은 쓰기로 정하기 전에는 레벨에 놓지 않는다([Q126](../spec/decisions#미결-질문)).

## 쓰는 에셋만 올리기

레벨(우리 맵)에 팩 에셋을 놓으면 그 에셋과 의존하는 것(머티리얼 · 텍스처)이 저장소에 없어서, 다른 PC · 워크트리에서는 빈 메시가 된다. 커밋 전에:

1. 에디터에서 놓은 에셋을 우클릭 → **참조 뷰어(Reference Viewer)** 로 의존 에셋을 확인한다.
2. 그 파일들만 강제로 더한다: `git add -f Content/<팩>/<경로>.uasset`(`.gitignore` 를 넘는다). 한 번 추적되면 그다음부터는 보통 파일처럼 바뀐 것이 보인다.
3. 커밋 전에 `git status` 로 팩 전체가 섞이지 않았는지 본다.

### 스크립트로 (2026-11-08)

```powershell
powershell -File Scripts\Terrain\add_pack_assets.ps1 -DryRun   # 목록 · 팩별 크기만 → Saved\PackDeps\summary.txt · used_pack_files.txt
powershell -File Scripts\Terrain\add_pack_assets.ps1           # 그 파일만 git add -f(커밋은 따로)
```

- `Scripts/Terrain/collect_pack_deps.py`(헤드리스 에디터, `-nullrhi`)가 **`Content/Grimoire` 의 모든 에셋 + 우리 맵의 외부 액터 · 외부 오브젝트**에서 에셋 레지스트리 패키지 의존(단단한 것 + 부드러운 것)을 끝까지 따라가, 팩 폴더(저장소가 기본으로 빼는 `Content/<팩>/`) 안의 파일만 적는다. 머티리얼 인스턴스 → 부모 머티리얼 → 머티리얼 함수 · 텍스처 · MPC 까지 따라간다.
- 레벨에서 팩 에셋을 빼면 다음 실행 목록에서도 빠진다 — 이미 올린 파일은 `git rm --cached` 로 따로 내린다(스크립트는 더하기만 한다).
- 합계가 **수백 MB 를 넘으면 커밋 전에** 메인 세션 · 사용자에게 먼저 알린다. 스캔 에셋(4K · 8K 텍스처 여러 장)은 하나에 50~120 MB 다 — 작은 변형(`2_Low` 등)을 고르고 개수를 줄인다.
- 정션 너머 파일도 `git add -f` 된다(git 이 정션을 따라간다). 커밋하면 LFS 로 올라간다.

## 워크트리 · 다른 PC

- 팩은 `C:\Dev\Grimoire` 에만 있다. 새 워크트리에는 없다. 팩을 보는 작업(레벨 아트 · 배치)은 워크트리 없이 메인 체크아웃에서 하거나, 워크트리에 정션을 건다:
  `New-Item -ItemType Junction -Path <워크트리>\Content\<팩> -Target C:\Dev\Grimoire\Content\<팩>`
- 다른 PC 에서는 아래 표대로 다시 받는다.

## 다시 받는 법

- **UE 5.8 지원 팩**: 에디터 메뉴 **창 → Fab** → 내 라이브러리 → **프로젝트에 추가**.
- **5.4 까지만 지원하는 팩**(Project Nature 등): 런처는 5.8 프로젝트를 고르게 해 주지 않는다. 받기 전용 빈 프로젝트 `문서\Unreal Projects\FabImport54\FabImport54.uproject`(내용: `"EngineAssociation": "5.4"` 만 있는 .uproject + 빈 `Content`)를 두고 런처 **라이브러리 → Fab 라이브러리 → 프로젝트에 추가 → FabImport54** 로 받은 뒤, `Content\<팩>` 폴더를 `C:\Dev\Grimoire\Content\` 로 복사한다. 엔진 5.4 는 설치하지 않아도 된다. 5.8 에디터가 열 때 맞춰 읽는다.
- 런처는 `문서\Unreal Projects` 안의 프로젝트만 찾는다 — Grimoire(`C:\Dev`)는 목록에 나오지 않는다.

## 받은 팩 (이 PC, 2026-11-07)

「쓰임」 = 저장소의 맵 · 에셋이 참조하는 곳(그 파일만 `add_pack_assets.ps1` 로 올렸다). 「—」는 아직 안 씀.

| 폴더 | 크기 | 무엇 · 출처 | 쓰임(2026-11-08) |
|---|---|---|---|
| `PN_FoliageCollection` | 1.5 GB | [temperate Vegetation: Foliage Collection](https://www.fab.com/listings/6a5ae8db-d80f-4b23-b276-87da390cfe56) — 풀 · 바닥 식생 · 들꽃 · 지형 재질. 5.4 팩(FabImport54 로 받음). 둘러보기 맵 `Maps/ContentShowroom` | — (시험만. 지형 텍스처 4K 세트가 무겁고 StyleHex 로 모자라지 않았다) |
| `Medieval_House_Props_V2` | 2.0 GB | 중세 집 소품(실내) | — |
| `Iceland_Environment` | 1.2 GB | 바위 · 이끼 환경. 예시 맵 `Example_Map` | — (산 · 바위 조각이 온난 지대에 안 맞고 재질이 없거나 무겁다 — 원경 산 후보) |
| `BlackCherryBrokenTrunks01` | 1.0 GB | [Black Cherry Broken Trunks 01](https://www.fab.com/listings/2ee3d260-9ed0-434c-aff2-168ff07e7c90) — 쓰러진 나무 · 둥치 | **L_OpenBeta** 쓰러진 나무 7(`2_Low` 01 · 02) — [레벨 아트 1차](./level-design#_8-레벨-아트-1차-—-fab-팩-시험-적용-2026-11-08) |
| `B3D` | 0.8 GB | 모델 팩(`Models` · `_Shared_Assets`) | — |
| `MWLandscapeAutoMaterial` | 0.7 GB | 지형 자동 재질 | — (지형 텍스처 4K 한 쌍 70~80 MB · 사진 재질 — 대신 StyleHex 지형 텍스처) |
| `Stump_Scanned` | 0.6 GB | [Stump Scanned](https://www.fab.com/listings/5f433961-8d90-49ab-a991-e4c7a78acccf) — 그루터기 | — (시험 뒤 뺌: 메시 머티리얼 부모가 다른 스캔 4K 텍스처를 물고 있어 한 종류에 134 MB) — [레벨 아트 1차](./level-design#_8-레벨-아트-1차-—-fab-팩-시험-적용-2026-11-08) |
| `Gothic_Environment` | 0.3 GB | 고딕 환경 키트 | — |
| `Medieval_Room_Kit` | 0.3 GB | 중세 방 모듈 키트(실내) | — |
| `Megaplant_Library` | 0.2 GB | Megaplants — `Tree_English_Oak`. 플러그인 `ProceduralVegetationEditor` 필요(`Grimoire.uproject` 에 켬) | — (`r.Nanite.Foliage` 가 꺼져 있으면 줄기만 보인다 — [Q125](../spec/decisions#미결-질문)) |
| `StyleHex_Studio` | 0.2 GB | StyleHex 무료 팩 셋 — Stylized Forest Sample · Grass Flowers Foliage · Rocks and Stones | **L_OpenBeta** 지형 재질 텍스처 · 풀 · 꽃 · 나무 · 덤불 · 바위(맵 전체 — 레벨 디자인 2차부터) · 돌담 돌 · 잎 재질 부모 — [레벨 아트 1차](./level-design#_8-레벨-아트-1차-—-fab-팩-시험-적용-2026-11-08) · [레벨 디자인 2차](./level-design#_9-레벨-디자인-2차-—-능선-·-자연-분포-·-구간-구도-2026-11-08). 올린 파일 137 개 161.6 MB(레벨 디자인 3차) |
| `Fab` | 0.1 GB | Quixel Megascans 개별 에셋(`Megascans/3D` — 중세 서고 책 · 의자 · 샹들리에 · 두루마리, 농가 통 · 바구니 · 솥 · 맷돌, 교회 폐허 벽 · 아치, 깔개 등) | 마스터 재질 `M_GrimEnv_Master`: 이끼 `Surfaces/Mossy_Forest_Floor_vfylbge`(색 1장), 스캔 표면 `Surfaces/Rough_Rock_xbkgbjq` · `Slate_Roof_tejwdgos` · `Worn_Wooden_Planks_wcvieg3n`(2K 색 · 노멀 · 거칠기 9장 — 2026-11-30, Fab 웹에서 2K zip 으로 받아 가져옴: [크레딧](../art/credits)) |
| `WaterMaterials` | 0.1 GB | [Water Materials](https://www.fab.com/listings/063155ea-d9d2-4f29-b09f-33270b0bc861)(tharlevfx) — **CC BY 4.0**, [크레딧](../art/credits)에 적었다 | **L_OpenBeta** 개울 · 합류 연못 물 표면(`M_River` 인스턴스 `MI_Dress_Water`, 2026-11-09 — [Q126](../spec/decisions#미결-질문)). 올린 파일 16 개 11.7 MB(재질 · 재질 함수 · 물결 텍스처). 바다(2026-12-01): `M_Ocean` 과 그 재질 함수 · 텍스처 22 개 15.6 MB 를 더 올렸다(`MI_Grim_Sea` — [아트 톤 2차](../art/art-tone-pass2)). 워크트리에는 팩이 일부만 있어 메인 체크아웃에서 `Content/WaterMaterials` 를 복사해 쓴다 |
| `EnchantedPotionRoom` | 41 MB | [EnchantedPotionRoom_Free](https://www.fab.com/listings/6bee477a-f8a8-42d5-b987-c6937305ab58) — 물약 방(실내) | **초원 꾸밈** 모닥불 돌 고리 `SM_CampfireStone` · 종이 `SM_Paper_01`(재질 2 포함 4 파일 0.1 MB) — [초원 꾸밈 구현](../systems/meadow-dressing) |
| `Animal-Cat-FreeBundle` | 64 MB | [Animal - Cat \| Free Bundle](https://www.fab.com/listings/bb864687-9852-4c54-a160-4cb28ce3e2ea)(CocainClub) — 고양이 메시 · 동작 10. 런처로 FabImport54 에 받아 복사(2026-12-03) | 젬냥 걷기 · 달리기와 견주기만. 걷기가 두 박자(같은 쪽 두 발 함께)라 **걸음 바탕으로는 쓰지 않음**(QA-GEM-011) — **파생 파일도 커밋 안 함**([Q377](../spec/decisions#q377) ①) |
| `GoodSkyV3` | 18 MB | 하늘 | — (해 · 달 · 하늘 돔을 스스로 돌려 `GrimSkyController` 와 부딪힌다) |
| `HandPaintedClouds` | 5 MB | 손그림 구름 | **L_OpenBeta** 구름 카드 12(텍스처 3장만, 머티리얼은 우리 것) — [레벨 아트 1차](./level-design#_8-레벨-아트-1차-—-fab-팩-시험-적용-2026-11-08) |
| `__ExternalActors__/Scene_Saloon` | — | 위 팩 가운데 하나의 예시 맵(`Scene_Saloon`) 배치 데이터 | — |

이름만 있는 행은 Fab 「내 라이브러리」에서 정확한 목록 이름을 확인해 링크를 채운다.

## 동물 갈래별 애니메이션 바탕 에셋 {#animal-anim}

사용자가 갈래마다 지정한 Fab 에셋(2026-12-03, [결정 기록](../spec/decisions#결정-기록)). 새 동물의 동작은 같은 갈래의 에셋을 바탕으로 만든다. 모두 사용자 Fab 라이브러리에 있고, 아래 칸은 메인이 2026-12-03 에 Fab 페이지에서 읽은 것이다.

| 갈래 | 에셋(판매자) | 형식 | 라이선스 | AI 사용 허용 | AI 로 생성 |
|---|---|---|---|---|---|
| 새 전부 | [Eurasian Robin ( Free download )](https://www.fab.com/listings/41a8352b-d3cf-49bc-9364-8e8862ac1998)(Nestaeric) | Blender · FBX · GLB | Standard | 아니요 | — |
| 늑대 · 개과 | [German Shepherd 3D Dog Model](https://www.fab.com/listings/5ffcabde-3356-4d75-b98e-580825f15e47)(RetroStyle Games) | Unity · Unreal · FBX | Standard | 아니요 | 아니요 |
| 늑대 · 개과 | [Realistic Labrador - Rigged & Animated](https://www.fab.com/listings/8da333bc-5ebc-47c6-a6ab-aa711a8f36d3)(FeralMotion) | Unity · Blender · FBX(애니메이션 19) | Standard | 아니요 | 예 |
| 와이번류 | [Prowler Dragon Variant Rig](https://www.fab.com/listings/ffa5098e-a41f-45d0-873b-de7230b28d78)(DM-913) | Blender · GLB | **CC-BY** | 예 | 아니요 |
| 게 | [Blue Crab Rig](https://www.fab.com/listings/1052db15-4f9a-4015-b5db-7af049ef688e)(Kirene) | Blender · FBX · GLB | Standard | 아니요 | 아니요 |
| 페어리 · 나비 날개 | [Butterflies](https://www.fab.com/listings/d3d80956-31a2-4395-959f-c592002c83c7)(Riada) | FBX · GLB | **CC-BY** | 예 | 아니요 |
| 랩터류 공룡 | [PBR Velociraptor (Animated)](https://www.fab.com/listings/5d5fa3d3-4459-4677-be46-c686f733908c)(Ferocious Industries) | FBX · GLB | Standard | 예 | 아니요 |
| 큰 초식 공룡 | [PBR Stegasaurus (Animated)](https://www.fab.com/listings/b8168028-5a5a-4775-823f-f65db06a5f9f)(Ferocious Industries) | FBX · GLB | Standard | 예 | 아니요 |
| 원숭이류 | [Monkey_B2](https://www.fab.com/listings/789189cd-1a61-47c1-bb54-71443a8cbf4a)(Animated3D) | Blender · FBX | Standard | 예 | 아니요 |
| 사슴류 | [Fawn_A1](https://www.fab.com/listings/ef3f1277-fdb7-43b7-ad33-fd07257c2868)(Assets Animated) | FBX · GLB | **CC-BY** | 예 | 아니요 |
| 뱀류 | [Snake Cobra animated (Base Model)](https://www.fab.com/listings/fa501201-17e7-49c2-a36a-a3b55834cfc7)(DaVe inc.) | Blender · GLB | **CC-BY** | 예 | 아니요 |
| 고양이류 · 젬냥 | [Animal - Cat \| Free Bundle](https://www.fab.com/listings/bb864687-9852-4c54-a160-4cb28ce3e2ea)(CocainClub) | Unreal 에셋 패키지 5.6 ~ 5.7(애니메이션 10 + 로코모션) | Standard | 아니요 | 예 |

- **하는 일은 옮기기만**: 뼈 · 키를 스크립트 · 리타깃으로 우리 메시에 옮긴다. 원본 · 파생 모두 Tripo · GPT 이미지 등 생성형 도구에 넣지 않는다 — 「AI 사용 허용」이 「예」인 것도 같은 규칙이다(메인 결정).
- **로컬 전용**: 원본은 저장소 밖에 두고, 파생 파일(GLB · FBX · uasset)도 커밋하지 않는다. 커밋하는 것은 스크립트 · 문서뿐이다([Q377](../spec/decisions#q377) ①). 저장소가 공개라 올리면 누구나 내려받으므로 더 중요하다. 이미 올라가 있는 팩 에셋(Megascans 등)에도 적용할지는 **미정**이다.
- **CC-BY 넷**(Prowler Dragon · Butterflies · Fawn_A1 · Snake Cobra)은 쓰면 크레딧에 저작자 표시가 필요하다 — [크레딧 「쓸 때 넣을 것」](../art/credits#when-used).
- **통과 기준은 플레이 검증**이다. 퀄업은 나중에 한다.
- **표에 갈래가 없는 종**(켈피 · 바로메츠 양 · 구릉 멧돼지 · 맨드레이크 · 위스프 나방)은 지금 붙이지 않고 그대로 둔다. 나중에 그 종을 작업할 때 비슷한 갈래 에셋이 있으면 먼저 검토하고, 없으면 그대로 둔다([Q381](../spec/decisions#q381)).
- 젬냥은 고양이 에셋으로 **고칠 애니메이션이 있는지 검토**했다(12-03): **고칠 것 없음** — 팩 걷기는 같은 쪽 두 발이 함께 나가는 낙타 걸음이고 꼬리가 위아래로만 움직인다([QA-GEM-011](../qa/rigging)).
- 팩 살피기: `Scripts/Creatures/dump_pack_anims.py` — 뼈 · 동작 길이 · 블렌드스페이스 · 애님 BP 를 `Saved/PackAnims/` 에 뽑고 견줌용 FBX 를 내보낸다(로컬 전용). 새 팩은 `GRIM_PACK` 만 바꾼다.

### 받은 것 · 다루는 법 · 쓰임 {#animal-anim-used}

| 갈래 | 받은 날 · 파일 | 두는 곳(저장소 밖) | 쓰임 |
|---|---|---|---|
| 새 전부 — Eurasian Robin | 2026-12-03 · `eurasian_robin_free_blender.zip`(27 MB) · `eurasian_robin_free.zip`(FBX + 텍스처, 32 MB) · `eurasian_robin_free.glb`(35 MB). 목록 페이지에서 Standard License · Allows usage with AI: No 확인 | `C:\Dev\Grimoire-local\fab\eurasian-robin\` — `src\`(받은 그대로) · `x\`(푼 것) · `derived\<종>\`(우리 스크립트가 만든 파생 GLB) | 번개매부터 **날개 통째 이식**(날개 뼈 · 깃 메시 · 뼈별 키) — [살펴보기 · 고른 길](../art/rigging-guide#robin-base) |

- 내려받은 파일은 신뢰하지 않는 데이터로 다룬다: `.blend` 는 `blender --factory-startup --disable-autoexec` 로만 열고(스크립트 · 드라이버 자동 실행 차단), 우리 스크립트는 다른 폴더(`art/tools/`)에 두고 경로를 인자로 넘긴다. Python 은 `-I`.
- 원본 모습의 렌더는 문서 사이트에 올리지 않는다(공유 노트 폴더에만). 문서에는 출처 링크 · 숫자 · 뼈 이름만 적는다.
- 언리얼에 넣는 파생 에셋(판매자 메시 · 뼈 · 키가 든 `uasset`)은 메인 체크아웃의 `Content\FabDerived\<종>\` 에만 둔다 — `.gitignore` 가 가려 커밋되지 않고, 워크트리는 정션으로 본다(다른 팩처럼 정션을 거쳐 지우거나 git 명령이 닿게 하지 않는다). 게임은 이 폴더가 있으면 그 종의 몸을 통째로 바꿔 그리고, 없으면 종 데이터의 몸을 그린다 — [로컬 전용 리깅 몸](../systems/creatures#local-rig-body). 이 몸이 찍힌 그림 · 영상도 공유 노트 폴더에만 둔다.
- 그 갈래를 시작할 때 Fab 「내 라이브러리」에서 **위 표의 그 에셋만** 받는다. 계정 동작(구매 · 약관 동의 · 설정)은 하지 않는다.
- 어느 생물이 어느 갈래에 붙는지 · 지금 상태는 [생물 → 갈래 표](../art/rigging-guide#family-table).
