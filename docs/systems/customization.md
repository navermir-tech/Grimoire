# 커스터마이징 — 기술 설계

> 스펙: [캐릭터 커스터마이징](../spec/customization) (R39). 코드: `Source/Grimoire/Appearance/`. 데이터: `Content/Grimoire/Data/Appearance/*.csv`.
>
> 상태: v2 · 2026-12-04 — 데이터 모델 · 조립 · NPC 생성 · 저장 · 복제 · 최소 생성 화면 · 치트 구현(아래 산정 표 C1~C7). **견습생 A 옷 한 벌 · 체형 둘의 몸 · 머리 하나 · 머리 모양 셋이 실제 메시로 들어갔다**(오픈 베타 최소 범위 — Q399). 수염 · 모자 · 어깨 망토는 아직 자리 표시 도형(`/Engine/BasicShapes/*`)이고, 교관 · 사서 · 시험관 로브는 견습생 로브를 빌려 입는다.

## 기술 선택

### 후보 비교 (UE 5.8)

| 방식 | 하는 일 | 우리 파이프라인(GPT → Tripo → 블렌더)과 | 성능 | 텍스트로 다룰 수 있나* | 판단 |
|---|---|---|---|---|---|
| **모듈식 스켈레탈 조각 + Leader Pose** | 같은 스켈레톤에 스킨된 조각 메시들이 리더 메시의 뼈를 그대로 따른다 | ✅ 조각 하나 = 블렌더에서 마네킹 스켈레톤에 가중치를 옮긴 메시 하나. Tripo 결과를 그대로 받는다 | 조각마다 드로우 콜 · 스키닝은 하지만 애님 평가는 한 번 | ✅ 조각 목록 · 색이 CSV | **채택** |
| Copy Pose From Mesh | 다른 스켈레톤의 포즈를 복사 | 스켈레톤이 다를 때만 필요 | Leader Pose 보다 비쌈(조각마다 포즈 복사) | ✅ | 필요 없음 — 모든 조각을 한 스켈레톤에 맞춘다 |
| Skeletal Mesh Merge (런타임 합치기) | 조각들을 한 메시로 굽는다 | ✅ 위와 같은 조각을 그대로 쓴다 | ✅ 드로우 콜 · 컴포넌트 최소. 합치는 순간 비용 · 메모리(인스턴스마다 메시) | ✅ | **나중에 군중 NPC 용으로 추가**(조립 코드 뒤에 숨긴다) |
| Mutable (Customizable Object) | 그래프로 메시 · 텍스처를 합쳐 하나로 구움 | △ 강력하지만 조각 · 규칙이 에디터 그래프(바이너리 .uasset)에 산다 — 블루프린트처럼 사람이 에디터에서만 고친다 | ✅ 런타임 결과가 한 메시 · 합친 텍스처 | ✗ | 보류 — 조각이 수백 개가 되거나 텍스처 합치기가 꼭 필요할 때 다시 본다 |
| 모프 타깃 | 정점 이동으로 얼굴 · 몸 모양 변화 | ✅ 블렌더 셰이프 키를 스크립트로 만든다 | 활성 모프만큼 GPU 비용(작음) | ✅ 슬라이더 표 | **얼굴 슬라이더에 채택** |
| MetaHuman | 사실적인 얼굴 · 몸 · 그룸 | ✗ 사실적 비율 · 자체 스켈레톤 체계 — 페인터리 스타일라이즈드 · Tripo 옷과 맞추기 어렵다 | ✗ 얼굴 리그 · 그룸 · LOD 가 무겁다(8인 멀티 + NPC) | ✗ | 미채택 |

\* 이 프로젝트는 `.uasset` 을 텍스트로 고치지 않는다(CLAUDE.md). 데이터가 CSV · ini 에 있으면 코드 세션이 직접 더하고 고칠 수 있다.

### 결정

1. **공용 스켈레톤 = UE 마네킹(`SK_Mannequin`)**. 지금 애님(`ABP_GrimPlayer` · 마네킹 애님)을 그대로 쓰고, 체형 A/B 는 마네킹 Manny/Quinn 비율에서 시작한다.
2. **옷 · 몸 · 머리 · 얼굴 = 같은 스켈레톤의 스켈레탈 조각, 리더 = 캐릭터 메시.** 조각 컴포넌트는 `SetLeaderPoseComponent` + `bUseBoundsFromLeaderPoseComponent`.
3. **단단한 소품(모자 · 고리 · 주머니 · 책 · 버클) = 뼈에 붙는 스태틱 메시.** 스키닝이 없어 싸고, Tripo 결과를 그대로 쓴다(Nanite 는 끔 — 작은 소품).
4. **얼굴 = 체형별 머리 메시 하나 + 모프 타깃.** 얼굴 프리셋은 메시가 아니라 슬라이더 값 묶음이다. 머리 메시는 블렌더에서 한 번 다듬고(Tripo 머리 → 리토폴로지), 슬라이더마다 셰이프 키를 스크립트로 만든다.
5. **색 = 재질 파라미터.** 모든 조각 재질이 같은 이름의 벡터 파라미터(`Primary` · `Secondary` · `Leather` · `Metal` · `Lining` · `Skin` · `Hair` · `Eye` · `Under`(바지 · 속옷 층, 고정 색) — 코드 `EGrimAppearanceChannel`)를 읽는다. 마스터 재질 `Content/Grimoire/Characters/Shared/M_GrimCharacter_Master` 하나에서 인스턴스를 만든다(`Scripts/Character/make_character_material.py` 가 만든다). 조각마다 칸 마스크 텍스처(R · G · B)가 「어디를 어느 칸 색으로 칠하나」를, 스칼라 `ChannelR` · `ChannelG` · `ChannelB` 가 그 칸 번호를 정한다. 칠한 색 = 칸 색 × (텍스처 ÷ 그 칸의 평균 텍스처 색) — 천 결과 주름이 남는다. 마스크 밖(가죽 · 놋쇠 · 실밥)은 텍스처 색 그대로다. 자리 표시 소품은 `Color`(설정 `PlaceholderColorParameter`)로 칠한다. 서클 고리는 스톨 오른쪽 띠에 놋쇠 고리 `SM_GrimStoleRing` 을 서클 수만큼 붙인다(첫 고리는 스톨에 빚어진 고리와 겹친다). 로브 · 안감 색은 재질이 45 % 바래게(`ClothFade`), 밝은 천은 조금 어둡게 칠한다 — 팔레트 값은 그대로다. 눈썹은 머리색을 따르지 않는다(짙은 갈색).
6. **맨몸은 옷이 가린 부위를 그리지 않는다.** 몸 메시 `SKM_Body_A` 는 재질 칸이 넷(`_Torso` · `_Arms` · `_Legs` · `_Feet`)이고, 조각 표의 `HidesBody` 에 적힌 칸을 조립 때 숨긴다 — 달릴 때 살이 옷을 뚫지 않고 그리는 면도 준다.
7. **플레이어가 비울 수 없는 칸**(설정 `RequiredSlots` = 얼굴 · 머리 · 로브 · 스톨 · 벨트 · 바지). Tripo 가 옷 한 벌을 통째로 빚어 스톨 · 벨트 밑의 로브는 뚫려 있다. 벗기면 구멍이 보이므로 서버 검사(`Sanitize`)와 생성 화면이 함께 막는다.
8. **군중 NPC(10명 넘게 한 화면)** 는 같은 조각을 Skeletal Mesh Merge 로 굽는 길을 나중에 붙인다 — 조립 컴포넌트의 출력만 바뀐다.

### 성능 예산 (제안 — 측정 뒤 고친다)

| | 스켈레탈 조각 | 스태틱 소품 | 비고 |
|---|---|---|---|
| 플레이어(최대 8) | ≤ 8 | ≤ 10 | 서클 고리 10개 포함 |
| 이름 있는 NPC | ≤ 7 | ≤ 8 | |
| 군중 NPC | 1(합친 메시) | ≤ 3 | Merge 길이 생기면 |

- 작은 소품(고리 · 단추)은 25m 밖에서 숨긴다(설정 `SmallPieceCullDistance`).
- 전용 서버(`NM_DedicatedServer`)는 조각을 만들지 않는다 — 외형 값만 갖고 복제한다.
- 조각 메시 · 재질은 소프트 참조로 두고 필요한 것만 읽는다.

**견습생 한 명 어림(2026-12-04, 게임 안 `Grim.Appearance.Dump` 와 임포트 로그 — 프레임 시간은 아직 재지 않았다)**

| | 값 | 예산 |
|---|---|---|
| 스켈레탈 조각 | 8(머리 · 머리 모양 · 로브 · 스톨 · 벨트 · 바지 · 장화 · 장갑) | ≤ 8 — 꽉 찼다. 모자 · 망토 · 수염을 더하면 넘는다 |
| 스태틱 소품 | 1(1서클 고리) | ≤ 10 |
| 그리는 삼각형(LOD 0) | 약 8만 — 머리 22,714 · 머리 모양 약 14,000 · 옷 여섯 43,627 | 정한 값 없음 |
| 그리기 호출 | 약 9(조각마다 재질 하나, 몸은 옷에 다 가려 안 그린다) | 정한 값 없음 |

조각마다 LOD 넷이 있다(삼각형 몫 100 · 35 · 18 · 14 %). 조각의 가장자리는 줄이지 않는다 — 조각마다 따로 줄이면 멀리서 바지와 장화 사이, 허리띠 둘레로 뒤가 비친다. 가장자리가 삼각형을 먼저 쓰므로 마지막 단을 9 % 로 줄이면 로브가 구겨진다. 몸(`SKM_Body_A` 27,309)은 안 그려도 조각들이 따라 하는 뼈대라 애니메이션은 돈다.

### 아트 점수 — 견습생 A (2026-12-04)

![설정화와 게임 안(앞 · 뒤) — 색은 플레이어가 고르는 값이라 다르다](/art/characters/outfit-a-compare.jpg)

[아트 톤 점수표](../spec/art-direction#아트-톤-점수표-—-모든-아트-작업의-검수-관문-2026-11-30) 기준이다. 사람 하나를 빈 확인 맵에서 봤으므로 배경 기준 셋은 매기지 않았다.

| 기준 | 점수 | 본 것 |
|---|---|---|
| 고품질 모델링 | △ | 옷 주름 · 매듭 단추 · 주머니 · 장화 끈은 설정화만큼 있다. 머리카락은 가닥 결이 보이지만 가장자리와 끝은 아직 두툼한 덩어리다 |
| 형태 과장 | ✓ | 짧은 로브 · 두꺼운 벨트와 주머니 · 접은 장화의 실루엣이 설정화와 같다 |
| 회화적 색감 | ✓ | 바랜 남색 로브와 죽인 안감 색이 설정화와 비슷하다. 스톨은 설정화보다 조금 노랗다(스펙의 양피지 색 `#E6D5AE`) |
| 사실적 PBR | ✓ | 천 · 가죽 · 놋쇠(버클 · 고리)가 서로 다르게 빛난다. 천 결은 가까이서 설정화보다 무르다 |
| 영화 같은 조명 · 디테일한 환경 · 대기 원근 | — | 확인 맵이라 해당 없음 |
| 판타지 미감 | ✓ | 놋쇠 서클 고리 · 해진 스톨 · 벨트에 찬 책 |

✗ 는 없고 ✓ 는 넷, △ 하나다. 배경 기준 셋을 빼고 매긴 다섯 칸이라 통과선(✓ 다섯)에는 하나 모자란다. 남은 하나는 머리카락 끝을 가는 가닥으로 나누는 일이다.

**남은 흠**: 물결 머리와 짧은 머리의 끝이 아직 두툼한 덩어리로 보인다. 물결 머리는 다발 사이 골을 어둡게 해 깊이를 줬지만 윤곽은 그대로다. 가는 가닥을 메시로 얹어 봤더니 고드름처럼 보여 뺐다 — 머리 모델을 새로 뽑아야 풀린다.

가장 밝은 피부가 햇빛에서 하얗게 날아가던 것은 재질에서 고쳤다(밝기 0.45 위의 피부색만 짙게 하고 낮춘다). 중간 · 어두운 피부는 그대로다.

## 데이터 모델

### 외형 구조체 `FGrimAppearance` (복제 · 저장되는 것 전부)

| 필드 | 형식 | 뜻 |
|---|---|---|
| `BodyType` | uint8 | 0 = 체형 A, 1 = 체형 B |
| `Height` | uint8 | 128 = 기준 키, 0~255 → 설정 `HeightRange`(±6%) |
| `Parts` | FName × 칸 수 | 칸(`EGrimAppearanceSlot`)마다 조각 ID. None = 비움 |
| `Morphs` | uint8 × 슬라이더 수 | 128 = 0. 표 `AppearanceMorphs.csv` 순서 |
| `SkinColor` · `EyeColor` · `HairColor` · `ClothPrimary` · `ClothSecondary` | uint8 | 팔레트 칸 번호 |
| `Element` | uint8 | 안감 · 완드 보석 속성(0 없음 · 1 물 · 2 불 · 3 바람 · 4 땅 · 5 빛 · 6 어둠) |
| `Circle` | uint8 | 스톨 고리 수(0~10). 플레이어는 서버가 서클 어트리뷰트에서 채운다 |
| `Rule` · `Seed` | FName · int32 | NPC 생성 규칙과 씨앗(플레이어 = 없음 · 0). 디버그 · 다시 굴리기용 |

- **복제(`NetSerialize`)**: 조각 = 카탈로그 정렬 번호 uint16(0 = 비움), 나머지 uint8, 규칙 = 번호, 씨앗 int32. 대략 40바이트. 카탈로그는 서버 · 클라이언트가 같은 CSV 에서 같은 순서(ID 정렬)로 만든다.
- **저장(`Serialize`)**: 조각 · 슬라이더 · 규칙은 **이름**으로, 버전 바이트를 앞에 둔다. 읽은 뒤 `Sanitize` 로 없어진 이름 · 범위 밖 값을 고친다.
- `GetHash()` = 저장 형식 바이트의 CRC — 서버 · 클라이언트가 같은 외형을 보는지 비교할 때(넷 확인 스크립트).

### 카탈로그 — CSV 표 (`Content/Grimoire/Data/Appearance/`)

| 파일 | 행 = | 주요 칸 |
|---|---|---|
| `AppearanceParts.csv` | 조각 하나 | `Slot` · `DisplayName` · `BodyTypes`(A\|B) · `MeshA` · `MeshB`(스켈레탈, 비우면 소품만) · `Creator`(플레이어가 고를 수 있나) · `HidesHair` · `HidesBody`(가리는 몸 칸 `Torso\|Arms\|Legs\|Feet`) · `Morphs`(얼굴 조각의 기본 슬라이더 값 `Id=값\|…`) |
| `AppearancePieces.csv` | 조각에 붙는 스태틱 소품 하나 | `Part` · `Mesh` · `Bone` · `Offset`(마네킹 기준 자세의 그 뼈 위치에서, 메시 공간 cm) · `Rotation` · `Scale` · `Channel`(색 칸) · `Repeat`(`Circle` = 서클 수만큼) · `Step`(반복 간격) · `Face`(얼굴 슬라이더 자리 표시를 받나) · `Small`(멀리서 숨기는 작은 소품) · `BodyTypes`(비우면 두 체형) |
| `AppearancePalettes.csv` | 색 하나 | `Palette`(Skin · Eye · Hair · Cloth · Element · Fixed) · `Hex` · `Creator` |
| `AppearanceMorphs.csv` | 얼굴 슬라이더 하나 | `DisplayName` · `MorphTarget`(머리 메시의 모프 이름) · `PlaceholderScale`(자리 표시 머리에 주는 크기 변화) |
| `NpcAppearanceRules.csv` | 역할 규칙 하나 | `Player`(플레이어 규칙인가), 칸마다 후보 `조각:가중치\|…`, `BodyA` · `BodyB` 가중치, 팔레트 후보, `CircleMin/Max`, `Elements`, `GreyHair`(새치 확률) · `GreyHairColor`, `MorphJitter` · `HeightJitter`. 지금 규칙: `Player_Start` · `Tower_Apprentice` · `Tower_Instructor` · `Tower_Librarian` · `Tower_Examiner` |
| `NpcAppearance.csv` | 이름 있는 NPC 하나 | `Rule` · `Seed`(0 = NPC 이름 해시) · `Circle` · `Element`(0 = 규칙대로). 지금은 `Master`(마렌) = `Npc_Maren`, `Librarian`(베다) = `Npc_Veda`. 표에 없는 탑 NPC 는 설정 `DefaultTowerNpcRule`(`Tower_Apprentice`) |

- 표는 런타임에 읽는다(다른 시스템 CSV 와 같은 방식). 콘솔 `Grim.Appearance.Reload` 로 다시 읽고 월드의 외형을 다시 조립한다. 경로는 `[/Script/Grimoire.GrimAppearanceSettings]` 의 `PartsCSV` · `PiecesCSV` · `PalettesCSV` · `MorphsCSV` · `RulesCSV` · `NpcsCSV`.
- 에디터 DataAsset 길: 클래스 `UGrimAppearanceCatalogAsset`(DataTable 여섯 개를 가리킨다, `Source/Grimoire/Appearance/GrimAppearanceTypes.h`)은 있다 — 에셋을 만들어 설정 `CatalogAsset` 에 넣으면 CSV 대신 그것을 쓴다. 지금은 비어 있어 CSV 를 쓴다.
- 플레이어 시작 · 무작위는 규칙 `Player_Start`(설정 `PlayerRule`)을 쓴다(플레이어용 조각만 후보).

### 클래스

모두 `Source/Grimoire/Appearance/` 에 있다.

| 클래스 | 붙는 곳 | 하는 일 |
|---|---|---|
| `UGrimAppearanceSettings` (`GrimAppearanceSettings.h`) | `DefaultGame.ini` `[/Script/Grimoire.GrimAppearanceSettings]` | 표 경로, 체형별 몸 메시, 몸 재질 칸 → 색 칸, 키 범위, 자리 표시 재질, NPC 기본 애님, 소품 숨김 거리, 새 캐릭터에 생성 화면 열기 |
| `FGrimAppearanceCatalog` · `FGrimAppearance` (`GrimAppearanceTypes.h`) | 전역(한 번 읽음) | 표 → 정렬된 조각 · 팔레트 · 슬라이더 · 규칙, ID ↔ 번호 |
| `FGrimAppearanceMath` | 순수 함수 | `Sanitize` · `GenerateFromRule`(씨앗 → 외형, 결정적) · 팔레트 색 찾기 |
| `UGrimAppearanceComponent` (`GrimAppearanceComponent.h`) | 플레이어 폰(`AGrimPlayerCharacter`) · 마법탑 NPC(`AGrimTowerNPC`) · 더미 | 복제되는 외형 하나 → 몸 메시 · 조각 컴포넌트 · 소품 · 색 · 모프 · 고리 조립. 생성 화면 미리보기(로컬만) |
| `UGrimPlayerAppearanceComponent` (`GrimPlayerAppearanceComponent.h`) | `AGrimPlayerState`(하위 객체 `Appearance`) | 플레이어 외형의 정본. 세이브 「Player.Appearance」, 서버 RPC(생성 화면 결과 · 무작위), 서클이 바뀌면 고리 수 갱신, 폰이 바뀌면 새 폰에 넣기 |
| `AGrimAppearanceDummy` (`GrimAppearanceDummy.h`) | 치트 줄 세우기 · 나중의 군중 NPC 바탕 | 마네킹 메시 + 기본 애님 + 외형 컴포넌트 |
| `UGrimCharacterCreatorWidget` (`GrimCharacterCreatorWidget.h`) | 화면 | C++ 로 짠 최소 생성 화면(칸마다 ◀ ▶ · 슬라이더 · 무작위 · 확인 · 취소). 정면 카메라(Q102): 열면 이 기기만의 `ACameraActor` 로 시점을 옮기고(`SetViewTargetWithBlend`), 칸을 만지면 얼굴 · 전신(`EGrimCreatorFocus`, `FGrimCreatorCameraMath::FocusForSlot`), 빈 곳 끌기로 돌림(`NativeOnMouseMove`), 닫으면 폰으로 돌아간다. 얼굴은 메시의 `head` 뼈를 따라간다. 수치 `CreatorCamera`(아래) |

### 흐름

```
플레이어 접속(서버)
  PlayerState 시작 ─ 무작위 견습생 한 벌(Player_Start, 씨앗 무작위)
  세이브 읽기 ─ 「Player.Appearance」 있으면 덮고 bCustomized = true
  폰 지정(OnPawnSet) · 서클 변화 ─ 폰의 UGrimAppearanceComponent::SetAppearance (서버)
                                      │ 복제(OnRep)
                          모든 화면: RebuildVisuals

생성 화면(클라이언트) ─ 고르는 동안 PreviewAppearance(로컬)
  확인 → Server_SubmitAppearance → Sanitize(플레이어 규칙) → 정본 갱신 → 폰 → 복제
  취소 → 복제된 값으로 되돌림

NPC(맵에 놓인 마법탑 NPC) 시작(서버)
  NpcAppearance.csv[NpcId] → 규칙 · 씨앗(없으면 NpcId 해시) → GenerateFromRule → SetAppearance → 복제
```

- 마법탑 NPC(`AGrimTowerNPC`)는 몸이 조립되면 그레이박스 도형(원통 · 구 · 원뿔)을 숨긴다. 퀘스트 게시판은 외형을 쓰지 않는다.
- 조각 위치는 **마네킹 기준 자세에서의 뼈 위치 + 메시 공간 오프셋**으로 적는다 → 실행 중에 뼈 기준 상대 변환으로 바꿔 붙인다. 뼈 축 방향을 몰라도 CSV 를 쓸 수 있다.

## 아트 파이프라인 — 옷 조각 하나가 지나는 길

1. GPT: 설정화(앞 · 뒤 A 포즈) + 조각 분해도 → `art/characters/` (첫 결과: 견습생 A, 아래 그림)
2. GPT: 조각마다 Tripo 입력 4면 시트(조각만, 마네킹 없이)
3. Tripo Studio 멀티뷰 → GLB
4. 블렌더 `art/tools/blender_fit_to_mannequin.py` — 설정은 조각 폴더의 `fit.json`(관절 자리 · 조각 나누기 규칙 · 색 칸 마스크 규칙)
   - 기준 몸은 마네킹 FBX(`Scripts/Character/export_mannequin.py` 가 저장소 밖 `C:/Dev/Grimoire-local/mannequin` 에 내보낸다 — 에픽 메시라 커밋하지 않는다)
   - 모델의 관절 자리로 작은 뼈대를 세워 「어느 살이 어느 뼈 몫인가」를 얻고, 뼈마다 마네킹 관절로 옮긴다(팔다리 길이 · 벌린 각이 맞춰진다)
   - 마네킹 몸에서 가중치를 부위(몸통 · 팔 · 다리)마다 따로 옮긴다 → 가만히 · 달리기 · 휘두르기 자세 렌더로 뚫림을 본다
   - 옷에 구워진 물건(견습생 벨트의 메모 책)은 `fit.json` 의 `flatten` 이 옷 표면까지 납작하게 펴고 천 색으로 칠한다. 고리와 끊은 자리의 구멍은 메운다
   - 머리카락 가닥은 `strands`(`art/tools/character_strands.py`)가 그린다 — 덩어리가 굽은 방향을 메시에서 재고, 그 방향으로 번진 잡음을 색 · 거칠기 · 노멀에 싣는다. `valley` 를 주면 다발 사이 골을 어둡게 한다
   - 버클 · 놋쇠 고리는 `metal` 색 조건에 걸린 점에 놋쇠 색과 금속 값을 넣는다
   - 면을 자리 + 텍스처 색으로 조각(로브 · 스톨 · 벨트 …)으로 나눈다. 가중치를 정한 **뒤에** 나누므로 이음매가 벌어지지 않는다
5. 언리얼 `Scripts/Character/import_outfit_part.py`: 스켈레톤 = `SK_Mannequin`, 재질 = `M_GrimCharacter_Master` 인스턴스, LOD 넷(`$env:GRIM_CHAR_LODS=1` 이면 이것만 다시 만든다) → `Content/Grimoire/Characters/Parts/<칸>/SKM_<조각>`. 기준 자세가 마네킹과 같은지 · 재질이 붙었는지 로그에 `OK` / `FAIL`
6. `AppearanceParts.csv` 의 `MeshA` · `MeshB` 칸에 경로를 적으면 끝(코드 그대로)
7. 게임 안 확인: `Scripts/Character/shoot_outfit.ps1` — 같은 사람 넷을 앞 · 3/4 · 옆 · 뒤로 세워 자세마다 찍는다. 언리얼 실행은 모두 `Scripts/Character/run_unreal.ps1`(차례 · 잠금 · 메모리)을 거친다

한 벌을 통째로(사람이 입은 채로) Tripo 에 넣고 나중에 나누는 까닭: 조각을 따로 만들면 크기 · 주름 · 겹침이 서로 안 맞는다. 조각 폴더는 `art/characters/outfit-a` · `body-a` · `head-a` · `hair-short` · `hair-tied` · `hair-wavy`.

![견습생 A — 앞 · 뒤](/art/characters/outfit-a-apprentice-turnaround.png)

![견습생 A — 조각 분해도(로브 · 스톨 · 고리 1·4·7 · 벨트 · 장화 · 장갑)](/art/characters/outfit-a-apprentice-pieces.png)

- 두 그림의 로브가 조금 다르다(분해도 쪽이 소매가 넓고 덧댄 천이 많다). **Tripo 입력은 턴어라운드 쪽을 기준**으로 하고, 덧댄 천은 텍스처 디테일로만.

## 산정 — 작업 항목 · 크기 · 순서

크기: **S** ≤ 반나절 · **M** 1~2일 · **L** 3~5일 (한 사람 + 코드 세션 기준). ✅ = 이 브랜치에서 끝남.

### 코드 · UI · 데이터

| # | 항목 | 크기 | 상태 |
|---|---|---|---|
| C1 | 외형 구조체 · 저장 · 복제 직렬화 · 카탈로그(CSV) · Sanitize | M | ✅ |
| C2 | NPC 규칙 생성(씨앗 결정적) · 이름 있는 NPC 표 | M | ✅ |
| C3 | 조립 컴포넌트(Leader Pose 조각 · 소품 · 색 · 모프 · 고리 · 키) | M | ✅ |
| C4 | 플레이어 정본 컴포넌트(세이브 · RPC · 서클 연동 · 폰 교체) | S | ✅ |
| C5 | 마법탑 NPC · 줄 세우기 더미에 외형 | S | ✅ |
| C6 | 최소 생성 화면(◀ ▶ · 슬라이더 · 무작위 · 확인 · 취소) | M | ✅ |
| C7 | 치트 · 콘솔 · 2인 넷 확인 스크립트 · 자동화 테스트 | S | ✅ |
| C8 | 생성 화면 다듬기: 카메라 클로즈업 · 회전(✅ 2026-11-08, Q102) · 탭 · 패드 조작(패드 회전 포함) · 팔레트 칸 그림 · 벽에 붙은 카메라 피하기 | L | 일부 |
| C9 | 새 캐릭터면 첫 접속에 생성 화면(코드는 있고 설정 `bOpenCreatorForNewCharacter=False` 로 꺼 둠) · 마법탑 「거울」 상호작용(미구현) | S | |
| C10 | 장비 외형 연결(장착 장비 → 외형 칸, 외형 칸 · 도감) — M4 장비와 함께 | M | |
| C11 | 군중 NPC 용 Skeletal Mesh Merge 길 · 거리별 조각 줄이기 | M | |
| C12 | 무리 NPC 얼굴 겹침 피하기 · 지역 규칙(E~H) · 사냥꾼 규칙 | S | |

### 아트 (시안 A 첫 슬라이스)

| # | 항목 | 수 | 크기 | 비고 |
|---|---|---|---|---|
| A1 | 마스터 재질 `M_GrimCharacter_Master`(색 칸 파라미터) | 1 | M | ✅ 12-04 — 파이썬 스크립트가 만든다(에디터 손일 없음) |
| A2 | 기본 몸 체형 A · B (마네킹 비율, 손 · 발 · 목 이음매) | 2 | L | ✅ 12-04(`SKM_Body_A` · `SKM_Body_B`) — [체형 B](#body-b) 는 A 를 변형했다 |
| A3 | 블렌더 「마네킹에 맞추기 · 가중치 옮기기」 스크립트 | 1 | M | ✅ 12-04 |
| A4 | 언리얼 가져오기 스크립트(옷 조각) | 1 | S | ✅ 12-04 |
| A5 | 머리 메시(체형별) + 얼굴 셰이프 키 6 | 2 | L | 머리 메시 하나 ✅ 12-04 · 셰이프 키는 아직이라 생성 화면 얼굴은 하나만 연다 |
| A6 | 머리 모양 | 8 | M×8 | 셋 ✅ 12-04(짧은 · 묶은 · 곱슬 단발 — 덩어리 머리) + 민머리. 나머지 넷은 생성 화면에서 닫아 둠 |
| A7 | 수염 | 3 | S×3 | |
| A8 | 견습생 A: 로브 · 스톨 · 벨트(소품 4) · 바지 · 장화 · 장갑 | 6 조각 × 체형 2 | L | ✅ 12-04 |
| A9 | 교관 겉옷 · 사서 로브 · 베레모 · 책 벨트 · 낮은 신 | 5 | L | |
| A10 | 시험관 로브 · 원통 모자 · 어깨 망토 · 의식 지팡이(소품) | 4 | L | |
| A11 | 서클 고리(놋쇠) · 버클 · 책 · 주머니 소품 | 6 | S | Tripo 소품 |
| A12 | 팔레트 · 얼굴 프리셋 값 다듬기(화면 보며) | — | S | |

### 설정화 (2026-12-04)

3D 로 만들기 전에 확인받는 그림이다. 옷의 정본은 [시안 A](../art/costumes-tutorial) 다.

| 그림 | 상태 |
|---|---|
| 서고지기 베다 | 통과, 게임에 들어갔다([아래](#veda)) |
| 1번 지역 그리모리 | 통과, 게임에 들어갔다([아래](#grimoire)) |
| 마렌 | 통과, 게임에 들어갔다([아래](#maren)) |
| 사냥꾼의 그리모리 | **가 안(꿰맨 책) 확정**([Q428](../spec/decisions#q428)), 게임에 들어갔다([아래](#grimoire)). 매고 다닐 사냥꾼은 아직 옷이 없다 |

![마렌(30대 여성) — 왼쪽이 시안 A 의 교관](/art/characters/npc-maren-compare.jpg)

![사냥꾼의 그리모리 모델링 시트 — 앞 · 옆 · 뒤 · 빈 걸이 · 펼친 모습](/art/characters/grimoire-hunter-sheet.png)

사냥꾼 책의 나 안(가둔 책) · 다 안(사냥 장부)은 **채택 안 됨** — 그림은 [Q428](../spec/decisions#q428) 에 남아 있다.

### 견습생 옷과 시안 A — 지금 옷을 쓴다 {#outfit-a-vs-concept}

![왼쪽부터 시안 A 의 견습생 · 11-06 설정화 · 지금 게임](/art/characters/outfit-a-vs-concept.jpg)

지금 견습생 옷은 11-06 설정화를 따라 만들었고, 그 설정화가 시안 A 와 다르다. 사용자가 **지금 옷을 그대로 쓰기로 했다**(Q429, 12-04 — Tripo 크레딧을 아낀다). 표는 다른 점의 기록이고, 번호가 그림의 번호다.

| # | 시안 A 의 견습생 | 지금 게임(11-06 설정화) |
|---|---|---|
| 1 | 스톨이 목에서 벨트 위까지 내려오는 **한 장**이고 끝에 무늬가 있다 | 양 어깨에서 허리 아래까지 늘어지는 **두 가닥**이고 끝이 해졌다 |
| 2 | 목에 두른 **두건** | 세운 깃(매듭 단추) |
| 3 | 어깨에 짧은 망토가 겹치고, 소매가 넓어 안감이 크게 보인다 | 어깨에 겹친 천이 없고, 소매가 좁아 안감은 끝단만 보인다 |
| 4 | 로브 앞이 갈라져 뒤로 길게 늘어진다 | 허벅지까지 오는 짧은 로브 |
| 5 | 종아리에서 조이는 **부푼 바지** · 양말 · 짧은 장화 | 긴 바지(무릎에 덧댄 천) · 목을 접은 긴 장화 |
| 6 | 벨트 두 줄 · 멜빵 끈 · 뒤에 말아 멘 담요 | 벨트 한 줄 · 주머니 둘 |

### 체형 B {#body-b}

![왼쪽이 체형 A, 오른쪽이 같은 사람의 체형 B — 위에서부터 가만히 · 달리기 · 시전](/art/characters/body-b-game.jpg)

어깨 · 허리 · 팔다리가 좁은 몸이다. **새 모델 없이 체형 A 의 조각 11개를 변형했다**(`art/tools/blender_body_b.py`, 값은 `art/characters/body-b/fit.json`).

1. 체형 A 자세에서 폭과 굵기를 줄인다. 줄이는 양이 자리와 가중치로만 정해져서, 겹친 옷이 함께 움직이고 안팎이 뒤집히지 않는다.
2. 뼈마다 Manny 자리에서 Quinn 자리로 옮긴다. 체형 B 의 기준 자세는 Quinn 과 같다.

- 재질과 그림은 체형 A 의 것을 같이 쓴다. 늘어난 것은 메시뿐이다.
- 얼굴 · 머리 모양 · 옷의 생김새는 A 와 같다. 체형 B 만의 얼굴은 없다.
- 몸에 붙는 소품은 허리가 좁은 만큼 자리가 다르다. 스톨 고리는 `AppearancePieces.csv` 의 체형 B 행, 그리모리는 `Grimoires.csv` 의 `OffsetB` 가 맡는다.
- **A 의 조각을 고치면 이 스크립트를 다시 돌리고** `GRIM_CHAR_FIGURES=body-b` 로 다시 가져온다.

### 서고지기 베다 {#veda}

![왼쪽이 시안 A, 나머지는 게임 — 가만히 · 뒤 · 시전 · 가까이](/art/characters/npc-veda-game.jpg)

- 조각 둘: `Face_Veda`(얼굴 · 머리 · 안경 · 베레모) · `Robe_Veda`(옷 한 벌 · 손 · 장화). 색 칸이 없어 늘 같은 색이다.
- 표: 규칙 `Npc_Veda`(체형 A · 키 고정)를 `NpcAppearance.csv` 의 `Librarian` 이 가리킨다. 허리의 그리모리는 `AppearancePieces.csv` 의 두 줄(걸이 · 닫힌 책)이다.
- 긴 치마와 넓은 소매는 `fit.json` 의 `skirt` · `hang` 이 맡는다. 치마는 골반이 붙들고 두 다리가 조금씩 민다. 소매 끝은 팔을 따라 돌지 않고 아래로 늘어진다. 천 물리는 없다. **달리면 장화가 치마를 뚫는다** — 서 있는 사람이라 그대로 둔다.
- 허리의 책은 시안처럼 걸쇠 달린 앞표지가 앞을 본다.
- 「시전」에서 왼손이 입을 가리는 것은 확인용 애니메이션 `MM_Attack_01` 이 주먹 막기 자세라서다. 소매 탓이 아니고, 베다가 싸울 일도 없다.
- 성능 어림: 스켈레탈 2 · 스태틱 2, 삼각형 약 4만 5천(LOD 0), 그리기 호출 4.

| 아트 기준 | 점수 | 본 것 |
|---|---|---|
| 고품질 모델링 | ✓ | 겹 망토 · 벨트 · 주름이 시안만큼 있다 |
| 형태 과장 | △ | 큰 베레모와 넓은 치마는 시안과 같다. 소매는 시안보다 좁고 짧게 늘어지고, 허리의 책도 시안보다 작다 |
| 회화적 색감 | ✓ | 바랜 남보라 로브 · 양피지 스톨 · 푸른 안감 |
| 사실적 PBR | △ | 천 · 가죽은 다르게 빛나지만 놋쇠 고리와 버클이 천처럼 무르다 |
| 판타지 미감 | ✓ | 서클 고리 넷 · 허리의 그리모리 · 붉은 봉랍 |

### 마렌 {#maren}

![왼쪽이 시안 A, 나머지는 게임 — 가만히 · 망토 쪽 · 뒤 · 시전 · 가까이](/art/characters/npc-maren-game.jpg)

- 조각 셋: `Face_Maren`(얼굴 · 묶은 머리) · `Robe_Maren`(옷 한 벌 · 손 · 장화) · `Cloak_Maren`(오른어깨 망토). 규칙 `Npc_Maren` 을 `NpcAppearance.csv` 의 `Master` 가 가리킨다. 허리의 그리모리는 마법탑의 책이다.
- **망토는 Tripo 를 쓰지 않았다.** `art/tools/blender_cape.py` 가 맞춰 둔 로브의 겉면을 따라 천 한 장을 두르고, 가중치를 바로 밑 로브에서 옮기고, 안감과 단 무늬 그림까지 만든다. 설정은 `art/characters/cape-maren/fit.json`. 로브를 먼저 맞춘 뒤에 돌린다.
- 망토는 시안처럼 오른어깨와 팔을 덮는다. 팔을 내린 「가만히」 자세에서 두른 뒤 기준 자세로 되돌려 만든다. 팔을 따라가는 몫은 어깨가 크고 단으로 갈수록 0 이라, 팔을 들어도 천이 손목을 따라 비틀리지 않는다.
- **얼굴은 다시 칠했다.** `art/tools/blender_face_paint.py` 가 얼굴을 정면에서 찍고(`shot`), 그 위에 GPT 로 그린 얼굴을 도로 입힌다(`bake`). 메시는 그대로다. 설정은 `art/characters/face-maren`. `npc-maren` 의 얼굴 조각에는 `repainted` 표시가 있어 다시 가져와도 옛 얼굴로 돌아가지 않는다.
- 남은 흠: 달리는 자세를 뒤에서 보면 망토에 가는 그림자 줄이 보인다. 지금 탑의 NPC 는 걷거나 달리지 않아 게임에서는 나오지 않는다. 움직이게 되면 천 물리와 함께 고친다.
- 천 물리는 없다. 달리면 다리를 따라 옷자락이 넓게 벌어진다.
- 성능 어림: 스켈레탈 3 · 스태틱 2, 삼각형 약 5만 1천(LOD 0), 그리기 호출 5.

| 아트 기준 | 점수 | 본 것 |
|---|---|---|
| 고품질 모델링 | ✓ | 두건 주름 · 겹 어깨 케이프 · 벨트 · 주머니 · 감은 손목이 시안만큼 있다 |
| 형태 과장 | ✓ | 긴 스톨과 한쪽 망토의 실루엣은 시안과 같다. 소매는 시안보다 좁다 |
| 회화적 색감 | ✓ | 바랜 남보라에 주황 안감 |
| 사실적 PBR | △ | 천 · 가죽은 다르게 빛나지만 로브의 버클과 서클 고리가 천처럼 무르다 |
| 판타지 미감 | ✓ | 서클 고리 셋 · 허리의 그리모리 |

### 그리모리 {#grimoire}

![왼쪽부터 거둬서 허리에 맨 책 · 띄운 책과 허리에 남은 걸이 · 펼친 면](/art/characters/grimoire-game.jpg)

출신이 같으면 책도 같다. 한 모델을 셋으로 잘라 쓴다(`art/characters/props/make_grimoire.py`).

| 메시 | 어디에 | 누가 |
|---|---|---|
| `SM_GrimGrimoireTower_Closed`(4,008 삼각형) | 허리의 걸이 아래 | NPC 는 늘, 플레이어는 책을 거뒀을 때 |
| `SM_GrimGrimoireTower_Hanger`(711) | 허리띠 | 모두, 늘 |
| `SM_GrimGrimoireTower_Open`(5,198) | 왼손 위 | 플레이어가 띄웠을 때 |

플레이어의 메시와 허리 자리는 `Content/Grimoire/Data/Appearance/Grimoires.csv` 의 한 줄이다. 움직임은 [왼손 그리모어](./spell-feel#왼손-그리모어-r21). 견습생은 오른쪽에 주머니가 있어 왼쪽 앞에 맨다. 벨트에 구운 낡은 고리 하나가 그 옆에 남아 있다.

![사냥꾼의 꿰맨 책 — 허리에 맸을 때 · 띄웠을 때 · 펼친 면](/art/characters/grimoire-hunter-game.jpg)

사냥꾼의 책은 `Hunter` 행이고 메시는 `SM_GrimGrimoireHunter_*`(닫힘 5,004 · 걸이 826 · 펼침 6,713)다. 모델마다 다른 치수는 `art/characters/grimoire-hunter/book.json` 에 있다. 고리는 책 쪽에 붙어 있어, 책을 띄우면 허리에는 가죽 고리만 남는다. 펼친 면의 종이 낱장은 탑의 책과 같은 것을 쓴다. 매고 다닐 사냥꾼 캐릭터가 아직 없어 콘솔 `Grim.Book.Origin Hunter` 로 본다.

### 순서

1. **지금(이 브랜치)**: C1~C7 — 자리 표시로 끝까지 돈다(생성 화면 → 서버 → 복제 → 저장, NPC 규칙 생성).
2. **다음**: A1 → A3 · A4 → A2(체형 A 먼저) → A8(견습생 A, 체형 A) — 자리 표시를 실제 조각으로 바꾸는 첫 줄. 여기서 성능 예산을 잰다.
3. A5 · A6(머리 · 얼굴) → C8(생성 화면 다듬기) · C9.
4. A9 · A10(교관 · 사서 · 시험관) → 튜토리얼 NPC 네 명이 시안 A 그대로.
5. C10(장비 M4 와 함께) · C11 · C12, 지역 의상은 그 지역 때.

## 콘솔 · 치트 · 테스트

- 치트(개발 빌드, `UGrimCheatManager` — `Source/Grimoire/Core/Cheats/GrimCheatManager.h`): `GrimCreator` · `GrimAppearanceRandom [씨앗]` — [테스트 치트](../dev/cheats#캐릭터-외형).
- 콘솔(`Source/Grimoire/Appearance/GrimAppearanceDebug.cpp`): `Grim.Appearance.Dump` · `Grim.Appearance.Randomize [씨앗]`(서버, 모든 플레이어) · `Grim.Appearance.Lineup <규칙> [수] [씨앗]`(서버) · `Grim.Appearance.Turn <규칙> [씨앗] [애님] [초] [간격]`(같은 사람 넷을 앞 · 3/4 · 옆 · 뒤로 — 옷 확인) · `Grim.Appearance.Body <0|1>`(Turn · Randomize 가 만드는 사람의 체형, −1 = 씨앗대로) · `Grim.Book.Origin <출신>`(보이는 그리모리를 그 출신의 책으로) · `Grim.Appearance.Reload` · `Grim.Appearance.CreatorFocus <Face|Body>` · `Grim.Appearance.CreatorOrbit <도> [내려다보는 도]`(열린 생성 화면 카메라 — 화면 확인용).
- 생성 화면 카메라 설정 `[/Script/Grimoire.GrimAppearanceSettings] CreatorCamera`: `FieldOfView` 50 · 얼굴 `FaceDistance` 120 cm(머리 뼈 `HeadBone` = head + `FaceHeightOffset` 14 — 마네킹 head 뼈는 두개골 아래, 뼈가 없으면 `FaceFallbackHeight` 75) · `FaceLateralOffset` 20 · 전신 `BodyDistance` 430 · `BodyLateralOffset` 70 · `DefaultPitch` −5° · 끌기 `DragYawPerPixel` 0.4 · `DragPitchPerPixel` 0.2(−35°~25°) · `InterpSpeed` 8 · `ViewBlendSeconds` 0.35.
- 화면 확인: `powershell -File Scripts\QA\shoot_qa.ps1 -Set Creator` — 정면 전신 · 얼굴 · 45° 돌림 · 다시 전신 네 장(`docs/public/qa/qa-creator*.jpg`).
- 자동화(`Source/Grimoire/Appearance/Tests/`): `Grimoire.Appearance.Catalog` · `.Serialization` · `.NetSerialize` · `.NpcDeterminism` · `.Sanitize` · `.Assemble` · `.CreatorCamera`(칸 → 얼굴 · 전신, 정면 자리 · 거리 · 돌림 · 화면 오른쪽, ini).
- 2인 헤드리스: `powershell -File Scripts\Character\net_check_appearance.ps1` — 서버가 외형을 바꾸고 더미를 세운 뒤 양쪽 `Grim.Appearance.Dump` 의 해시를 비교해 `PASS` / `FAIL`.
