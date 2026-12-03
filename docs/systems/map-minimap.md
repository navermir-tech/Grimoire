# 지도 · 미니맵 구현

> 상태: 구현(2026-11-30, 브랜치 `claude/minimap-1a96c5`). 기획은 [지도 · 미니맵](../spec/map) — 사용자 답 [Q167 · Q168 · Q169](../spec/decisions#미결-질문)(2026-11-30), 구현 뒤 [Q290 ~ Q294](../spec/decisions#미결-질문)(2026-12-01 — 생물 표시 끔 · 그림은 오픈 베타까지 지금 것 · 탑만 층 지도).
> 확인 항목은 [QA — 지도 · 미니맵](../qa/map). 구역 이름 · 가 본 구역은 [구역 이름 표시](./world-zones)가 먼저 만들었고, 지도가 그것을 읽는다.

## 한눈에

| 무엇 | 어떻게 |
|---|---|
| 미니맵(Q167) | 화면 오른쪽 아래 둥근 지도 — 지름 화면 높이의 20 %, 가운데 내 화살표, **카메라를 따라 돈다**(설정에서 북쪽 고정), 테두리 북쪽 「N」, 아래 띠에 지금 구역 · 시각. 반지름 120 m, 줌 60 / 120 / 240 m(탈것을 타면 240) |
| 큰 지도 | **M**(패드 보기 단추). 휠 확대 · 끌기 · 클릭 = 핀 찍기 · 지우기 · 오른쪽 클릭 = 내 자리. 가 본 구역 이름 · 경계, 가 본 흥미지점 · 지물, 일행 · 핀 · 퀘스트 목표, 범례 |
| 지도 밝히기(Q168) | 땅 · 큰길 · 물은 처음부터 흐린 종이 지도. 흥미지점 · 지물 아이콘은 그 자리 **80 m 안**을 지나야 생긴다(서버가 정한다, 사람별 세이브). 구역 이름은 그 구역에 들어서야(구역 시스템의 「본 구역」) |
| 표시(Q169) | NPC **연두색 사람**, 적(사냥꾼) **빨간 삼각형**, 선공 마법 생물 **빨간 원**, 아닌 마법 생물 **하늘색 원**(Q169 시험 → **Q290 끔** — `bShowWildCreatures=False`, 탐지 마법 · 길들인 생물 감각 때만 보이게는 나중), 일행 색 화살표 + 이름(반지름 밖이면 테두리), 퀘스트 목표 금빛 마름모(테두리), 내 생물 흰 점, 핀 |
| 실내(Q169 · Q293) | 층 지도는 **마법탑만**. 마법탑 본탑 안에서는 **층별 평면도**로 바뀌고 층 이름(「3층」)을 띄운다. 큰 지도는 층 지도부터 열고 Tab · PageUp/PageDown 으로 바꾼다. 작은 집 · 굴은 다각형 「실내」 표시만(아직 그런 건물이 없어 코드 없음) |

## 지도 그림 — 구운 종이 지도(씬 캡처 안 씀)

| 방법 | 성능 | 「흐린 종이 지도」 결 | 고른 것 |
|---|---|---|---|
| 씬 캡처(위에서 실시간으로 찍기) | 장면을 한 번 더 그린다 — 오픈 베타 땅에서 GPU 몇 ms([성능 예산](./performance)) | 실제 장면이라 종이 결이 안 난다. 밤에는 까맣다 | 안 씀 |
| 미리 구운 그림 한 장 + 아이콘 | 그림 1장(1016 × 2032, 밉 포함 약 11 MB) · 그리기 몇 개 | 스크립트가 종이 결로 굽는다 | **씀** |

- **바탕 그림**: `Scripts/UI/bake_world_map.py`(헤드리스 에디터, `-nullrhi`)가 레이아웃을 지형 생성기로 돌려(랜드스케이프와 같은 높이 · 물 · 길 · 숲 자료) `UGrimTerrainEditorLibrary::ExportParchmentMap` 로 굽는다 → `Content/Grimoire/Data/Map/OpenBeta_Terrain.jpg`(2 m/px, 북쪽이 위). 결: 양피지 바탕 + 낮은 얼룩 · 고운 알갱이, 옅은 음영(북서 빛), 10 m 등고선(50 m 마다 진하게), 물은 옅은 청록 물감 + 진한 물가 선 + 바다 얕은 곳 평행선, 큰길은 갈색 잉크, 숲은 옅은 초록 + 점 찍기, 가파른 곳은 갈색 빗금, 가장자리 그늘. 글자 · 아이콘은 넣지 않는다(게임이 가 본 곳만 얹는다).
- **Q291(2026-12-01)**: 오픈 베타는 이 구운 그림으로 간다(결만 다듬기 — `ExportParchmentMap` 의 `ContourStep` · 숲 점). 레벨이 어느 정도 완성되면 **손그림 양피지 지도**로 다시 그린다(아트 세션 — 산 · 나무 그림 기호). 그때도 같은 자리(`OpenBeta_Terrain.jpg`, 같은 `MapMin` · `MapMax`)에 그림만 바꾸면 게임 코드는 그대로다.
- **지도 자료 · 탑 층 그림**: `python Scripts/UI/make_map_data.py`(언리얼 없음, Pillow) → `OpenBeta.json` + `Tower_<층>.png`. `--check` 는 JSON 이 정본과 같은지만 본다.
- 게임은 `Content/Grimoire/Data/Map` 의 그림 파일을 **런타임에 읽어** 밉 있는 임시 텍스처로 만든다(`GrimMapDraw::GetImageBrush`). `.uasset` 이 아니라 그림 파일이라 탑이 바뀌어도 스크립트만 다시 돌리면 된다. `Content/Grimoire/Data` 는 출시본에 들어간다(`DirectoriesToAlwaysStageAsUFS`).
- 그리기는 위젯 블루프린트 · 머티리얼 없이 Slate 로 바로 한다 — 둥근 미니맵은 원을 72 조각 부채꼴(`MakeCustomVerts`)로 만들고 꼭짓점마다 지도 UV 를 계산해 돌린다. 아이콘 모양은 프로그램이 64 px 그림(흰 채움 + 검은 테두리, 4 × 4 겹 샘플)을 만들어 색으로 물들인다.

### 정본과 생성물

| 무엇 | 정본(고치는 곳) | 생성물 | 만드는 것 |
|---|---|---|---|
| 땅 크기 · 원점 · 큰 지물 · 흥미지점 | `Scripts/Terrain/openbeta_layout.json`(`Landmarks` · `Pois`) | `OpenBeta.json` 의 `Markers` | `make_map_data.py` |
| 마법탑 층 · 방 · 계단 · 창 · 우물 | `Scripts/Tutorial/tower3_plan.py` | `OpenBeta.json` 의 `Interiors` · `Tower_<층>.png` | `make_map_data.py` |
| 땅 모양 · 물 · 큰길 · 숲 | 레이아웃(지형 생성기) | `OpenBeta_Terrain.jpg` | `bake_world_map.py` |
| 구역 이름 · 경계 | 레이아웃 `Sections` | `WorldZones.json` | `Scripts/Terrain/export_zones.py`([구역](./world-zones)) |

- 어긋남 검사: 자동화 테스트 `Grimoire.World.Map.DataMatchesLayout` — 표식이 레이아웃 `Landmarks` + `Pois` 와 하나씩 맞는지, 그림 파일이 있는지, 원점이 구역 표와 같은지, 탑 층이 틈 없이 이어지는지.
- **새 마법탑(2026-12-03)**: 층 지도는 `tower3_plan.py` 에서 나온다 — 지하 1층(−6 m) · 대홀 · 회랑(9 m) · 거실(18 m) … 꼭대기 유리 등실(74 m), 모두 15 층. 층 이름은 탑 평면의 이름 그대로(괄호 설명 · 「 · 」 뒤는 뗀다)라 안내 글과 같다. 평면이 바뀌면 `python Scripts/UI/make_map_data.py` 한 번 → 그림 · 높이 · 방 이름표가 따라오고, 없어진 층 그림은 지운다.
- **기숙사(23 m)는 바깥 틀만** 그린다([Q385](../spec/decisions#미결-질문) — 안쪽 구조를 고르기 전). `tower3_plan.py` 의 `S19_PLAN` 기본값이 정해지면 같은 명령을 다시 돌려 방 · 칸막이 · 창까지 나온다(`make_map_data.py` 의 `outline_only`).
- `GroundZ` = 대홀 바닥(레이아웃 `TowerHill.Height` + 3 m = 4,800 cm).

### `OpenBeta.json` 모양

```json
{ "Map": "L_OpenBeta", "Image": "OpenBeta_Terrain.jpg",
  "MapMin": { "X": 0, "Y": 0 }, "MapMax": { "X": 2032, "Y": 4064 }, "WorldOrigin": { "X": 1000, "Y": 380 },
  "Markers": [ { "Id": "Poi_Yard_Brazier", "Kind": "Puzzle", "Icon": "Poi", "Label": "꺼진 화로 제단", "X": 1060, "Y": 470 } ],
  "Interiors": [ { "Id": "Tower", "Label": "마법탑", "CenterWorld": { "X": 0, "Y": 0 }, "GroundZ": 4800,
    "Floors": [ { "Id": "B1", "Label": "지하 1층", "Title": "지하 1층", "Z0": -6, "Z1": 0, "Radius": 18.5,
                  "Image": "Tower_B1.png", "HalfExtent": 27.5, "Rooms": [ { "Label": "주방 · 식당", "X": 1.3, "Y": 14.4 } ] } ] } ] }
```

- 좌표: 지도(m) U = 동 · V = 북(구역 표와 같다). 월드(cm) X = 북 · Y = 동. 층 그림은 실내 가운데에서 ±`HalfExtent` m, 위 = 북. 탑 평면의 (x, y) 는 월드 (X, Y) 그대로(탑은 원점 · 돌리지 않음 — `tower3_apply.py` 의 `W()`). 그래서 정문(평면 0°)이 지도 위쪽(북)이다.
- 층의 `Radius` 는 그 층에서 「실내」로 치는 반지름 — 대홀 · 회랑은 기단(25 m), 거실은 기단 지붕 테라스까지(25 m), 꼭대기는 바깥 회랑까지(13.3 m), 나머지 층은 몸 바깥벽까지.

## 실내 판정

```
발 자리(캡슐 아래 끝) ─▶ FGrimMapMath::FindInterior
    실내마다: 바닥 위 높이 = (발 Z − GroundZ) / 100
      맨 아래층 바닥(지하 1층 −6 m) − 1 m 보다 낮으면 밖(탑 아래 땅) · 맨 위 층 천장보다 높으면 밖(지붕 위)
      층 = Z0 ≤ 높이 + 0.3 m 인 가장 높은 층
      가운데에서 거리 ≤ 그 층 Radius 면 그 층
```

- 볼륨 액터를 맵에 놓지 않는다(`L_OpenBeta` 를 고치지 않으려고) — 평면 자료에서 나온 원기둥 층들로 판정한다. **Q293(2026-12-01)**: 층 지도는 마법탑만. 작은 집 · 굴 · 거점 건물은 같은 `Interiors` 에 **다각형**(월드 XY 꼭짓점)과 높이 범위만 두고 층 그림 없이 「실내」만 띄운다 — 첫 건물이 생길 때 할 일: `FGrimMapInteriorDef` 에 `Polygon` 을 더하고 `FindInterior` 에 다각형 안 판정, 층이 없는 실내는 미니맵이 바깥 지도를 흐리게 깔고 위쪽에 「실내」, 아래 띠에 건물 이름. 던전은 따로(가 본 방만).
- 미니맵: 실내면 반지름 20 m, 바깥 지도를 55 % 어둡게 깔고 그 위에 층 그림, 다른 층(높이 차 3.5 m 넘음)의 아이콘은 그리지 않는다. 퀘스트 목표만 예외로, 아이콘 위(▲ 위층) 또는 아래(▼ 아래층)에 화살표를 붙여 그린다(Q388, `FGrimMapMath::FloorDirection`). 위쪽에 「대홀」, 아래 띠에 「마법탑 · 대홀」.

## 표시 대상 · 아이콘(Q169)

| 대상 | 어디서 모으나(각 기기 — 그 기기에 복제된 것만) | 기본 모양(설정) | 미니맵 | 큰 지도 |
|---|---|---|---|---|
| 나 | 로컬 폰 | 흰 화살표 20 px | 가운데 | ○ |
| 일행 | `GameState.PlayerArray` — 폰이 이 기기에 있으면 그 자리, 없으면 서버가 1 초마다 보낸 자리 | 색 화살표 15 px + 이름(큰 지도) | 반지름 밖이면 테두리 + 바깥 세모 | ○ |
| NPC | `AGrimTowerNPC`(게시판 `AGrimQuestBoard` 는 뺌) | **연두 사람** 15 px | 반지름 안 | ○ |
| 적(사냥꾼) | `UGrimMapMarkerComponent`(Kind = Enemy)를 단 액터 — 사냥꾼이 생기면 단다 | **빨간 삼각형** 14 px | 반지름 안 | ✕ |
| 선공 마법 생물 | `AGrimCreature` — 종 기질 `Aggressive` | **빨간 원** 11 px | 반지름 안(시험) | ✕ |
| 선공 안 하는 마법 생물 | `AGrimCreature` — 겁 많음 · 온순, 남의 길들인 생물 | **하늘색 원** 11 px | 반지름 안(시험) | ✕ |
| 내 길들인 생물 | `UGrimCreatureTamingComponent` 주인 = 나 | 흰 점 8 px | 반지름 안 | ✕ |
| 퀘스트 목표 | 추적하는 퀘스트(시험이 먼저, 아니면 맨 앞)의 지금 단계 목표 — `TalkToNpc` 는 그 NPC, `ReachLocation` · `ElementalState` · `HitTarget` · `BreakTarget` 은 태그 액터 | 금빛 마름모 15 px | 테두리까지 | ○ + 목표 글 |
| 큰 지물 · 흥미지점 | 지도 자료 `Markers` 중 **가 본 것** | 갈색 별 16 · 갈색 마름모 10 px | 반지름 안 | ○(이름은 지물 늘, 흥미지점은 가까이) |
| 핀 | 모든 플레이어의 `UGrimMapComponent::Pins`(일행 것은 그 사람 색) | 분홍 핀 15 px | 테두리까지 | ○ |

- 생물은 **숨은 것(그림자 걸음) · 죽은 것 · 숨김**은 그리지 않는다. 쓰러진 일행은 0.6 초로 깜빡인다.
- 클라이언트 표시일 뿐이다 — 아이콘을 모으는 것은 그 기기에 복제된 액터(관련성 안)를 읽기만 한다. 서버 상태를 바꾸지 않고 RPC 도 없다.
- **마법 생물 표시(Q290 — 끔)**: `DefaultGame.ini` 의 `bShowWildCreatures=False` 가 기본이다(C++ 기본값도 거짓). 처음 제안대로 야생 생물은 늘 띄우지 않고 범례에서도 빠진다. 내 길들인 생물(흰 점)은 그대로. 비교해 보려면 개발 콘솔 `Grim.Map Creatures 1`. 나중에 **탐지 마법 · 길들인 생물 감각**이 생기면 그 효과가 걸린 동안만 같은 빨간 원 · 하늘색 원으로 띄운다(설정 대신 그 효과가 켠다).
- **사냥꾼(Q294 — 제안대로)**: 오픈 베타는 미니맵 반지름 안이면 띄운다(벽 너머도). 사냥꾼이 들어오면 잠행과 함께 「보이는 것만」 · 40 m 를 다시 본다.
- **핀(Q292 — 제안대로)**: 모두에게 그 사람 색으로 보인다. 「일행 핀 보기」 끄기는 설정 화면이 생기면.

## 서버 · 복제 · 세이브

```
UGrimMapSubsystem(월드, 서버) ── PlayerState 가 생기면 UGrimMapComponent("GrimMap")를 붙인다(구역 컴포넌트처럼, Core 를 고치지 않음)
   ├ 0.5 초마다 RevealNow: 폰 자리 → 지도 → 80 m 안 표식 중 새것 → Revealed 에 더함
   └ 1 초마다 UpdatePartyNow: 폰 자리 · yaw · 쓰러짐 → PartyState(1 m · 15° 넘게 바뀔 때만)
클라이언트 큰 지도 클릭 ─ Server_TogglePin(지도 자리, 지우기 반경) ─▶ 서버가 가까운 핀을 지우거나 더함(상한 16, 넘치면 오래된 것부터)
```

| 값 | 복제 | 세이브 |
|---|---|---|
| `Revealed`(가 본 표식 이름) | 소유 클라이언트에게만 | ○ |
| `Pins`(지도 좌표 m) | 모두에게(일행에게 공유 — 스펙 「핀만 일행에게」) | ○ |
| `PartyState`(자리 · yaw · 쓰러짐) | 소유자 빼고 모두에게 — 폰이 복제되지 않는 먼 일행용 | ✕ |

- 세이브 `World.Map`(플레이어, v1): 가 본 표식 이름 · 핀. 읽으면 지금 것과 **합친다**(지우지 않음).
- 핀 RPC 는 값을 믿지 않는다 — 이상한 좌표는 버리고 지우기 반경은 200 m 로 자른다.
- 구역 이름은 구역 컴포넌트의 본 구역(`World.Zones`)을 그대로 쓴다 — 따로 기록하지 않는다.
- 분탑 이동진을 켜면 그 지역 지물을 한꺼번에 찍는 것(Q168)은 `ServerRevealMarkers` 로 할 수 있게 두었다 — 이동진이 생기면 부른다.

## 화면

| 위젯 | 층(Z) | 무엇 |
|---|---|---|
| `UGrimMinimapWidget` | 1(HUD 바로 위) | 입력을 받지 않는다(HitTestInvisible). HUD 를 숨기면(`Grim.UI.HUD 0`) 같이 숨고, 큰 지도를 열면 숨는다 |
| `UGrimWorldMapWidget` | 12(그리모어 10 위, 메뉴 아래) | 연 동안 커서 · 시점 고정, 키는 위젯이 먼저(Esc · Tab · PageUp/Down · +/−), 못 받은 키는 게임으로(M 으로 닫힌다). 그리모어와 같이 열지 않는다 |

- 여닫기: `UGrimUISubsystem`(IA_ToggleMap — `Scripts/UI/make_ui_input.py` 가 M · `Gamepad_Special_Left` 로 만든다). 콘솔 `Grim.UI.Map [0/1]`.
- 크기는 화면 높이 1080 기준 px × (화면 높이 / 1080).
- 아이콘 목록은 0.1 초마다 다시 모으고(`GatherIntervalSeconds`), 그리기는 매 프레임(내 자리 · 카메라 방향은 매 프레임 값).

## 설정 `[/Script/Grimoire.GrimMapSettings]`

| 키 | 기본 | 뜻 |
|---|---|---|
| `MapFiles` | `L_OpenBeta → OpenBeta.json` | 맵마다 지도 자료. 없는 맵(마법탑 시험 맵 · 샌드박스)은 바탕 없이 아이콘만 |
| `RevealRadiusMeters` · `RevealIntervalSeconds` | 80 · 0.5 | Q168 |
| `PartyUpdateSeconds` · `MaxPins` | 1 · 16 | |
| `DiameterFraction` · `MarginFraction` | 0.2 · 0.035 | Q167 |
| `ZoomRadiiMeters` · `DefaultZoomIndex` · `InteriorRadiusMeters` | 60 / 120 / 240 · 1 · 20 | |
| `bRotateWithCamera` · `Opacity` · `bShowBottomBand` · `InteriorOutsideDim` | 참 · 0.95 · 참 · 0.55 | |
| `PaperColor` · `FrameColor` · `NorthColor` | | |
| `bShowWildCreatures` | 거짓 | Q169 시험 → **Q290 끔**(2026-12-01). 참이면 야생 마법 생물(빨간 · 하늘색 원)을 늘 띄운다 — 비교용 |
| `IconStyles` | 위 표 | 대상마다 `Shape`(Circle · Triangle · Person · Diamond · Square · Arrow · Pin · Star · Ring) · `Color` · `Size` · `bMinimap` · `bWorldMap` · `bClampToRim` |
| `PartyColors` | 8 색 | 플레이어 순서대로 |
| `WorldMapMinSpanMeters` · `WorldMapMaxSpanMeters` · `WorldMapDefaultSpanMeters` | 250 · 4400 · 1400 | 큰 지도 줌(화면 높이에 든 길이) |
| `SectorLabelSpanMeters` · `PoiLabelSpanMeters` | 1600 · 700 | 이보다 가까이 보면 소구역 · 흥미지점 이름 |

## 콘솔(개발 빌드)

| 명령 | 하는 일 |
|---|---|
| `Grim.Map Where` | 지도 좌표 · 실내 · 층 · 가 본 곳 수 · 핀 · 모은 아이콘 수(종류별) |
| `Grim.Map Reveal [m]` · `RevealAll` · `Reset` | (서버) 둘레 · 전부 밝히기, 가 본 곳 · 핀 잊기 |
| `Grim.Map Pin <U> <V>` | (서버) 핀 찍기 · 지우기 |
| `Grim.Map Show 0/1` | 미니맵 끄기 · 켜기(이 프로세스 — 성능 비교용) |
| `Grim.Map Creatures 0/1` | 마법 생물 표시 끄기 · 켜기(이 프로세스) |
| `Grim.Map Zoom <단계\|-1>` · `North 1/0/-1` | 미니맵 줌 · 북쪽 고정(−1 = 설정대로) |
| `Grim.Map Floor <실내> <층>` · `Span <m>` | 큰 지도를 열고 층 지도(−1 = 바깥) · 보는 범위 |
| `Grim.Map Spawn <Kind> <앞 m> [오른쪽 m] [이름]` | 로컬 화면 시험 표식(사냥꾼이 아직 없어 적 아이콘을 볼 때) |
| `Grim.Map Reload` | 지도 자료 다시 읽기 |
| `Grim.UI.Map [0/1]` | 큰 지도 열기 · 닫기 |

## 코드

| 파일 | 내용 |
|---|---|
| `Source/Grimoire/World/GrimMapTypes.h` | 아이콘 종류 · 모양 · 모양 설정, 지도 자료(`FGrimMapData` · 표식 · 실내 · 층), `FGrimMapMath`(읽기 · 좌표 · 돌림 · 실내 · 밝히기 · 핀) |
| `Source/Grimoire/World/GrimMapSettings.h` | 설정 · 맵별 자료 읽기 |
| `Source/Grimoire/World/GrimMapComponent.h` | 플레이어 지도 기록(가 본 곳 · 핀 · 일행 자리) · RPC · 세이브 |
| `Source/Grimoire/World/GrimMapSubsystem.h` | 컴포넌트 붙이기 · 밝히기 · 일행 타이머 · 아이콘 모으기 · 퀘스트 목표 |
| `Source/Grimoire/World/GrimMapMarkerComponent.h` | 「지도 표시」 — 사냥꾼 · 침대 · 거점 핵 등이 단다 |
| `Source/Grimoire/World/GrimMapDebug.cpp` | 콘솔 |
| `Source/Grimoire/UI/GrimMapDraw.h` | 그림 파일 → 밉 텍스처, 아이콘 모양 그림, 둥근 그림 · 사각 그림 · 아이콘 · 글자 그리기 |
| `Source/Grimoire/UI/GrimMinimapWidget.h` · `GrimWorldMapWidget.h` | 미니맵 · 큰 지도 |
| `Source/Grimoire/World/GrimTerrainEditorLibrary.h` | `ExportParchmentMap`(에디터 — 바탕 그림 굽기) |
| `Scripts/UI/make_map_data.py` · `bake_world_map.py` | 지도 자료 · 탑 층 그림 · 바탕 그림 |
| `Source/Grimoire/World/Tests/GrimMapTests.cpp` | `Grimoire.World.Map.*` 7 · `Grimoire.UI.Map.Shapes` |

## 남은 것

- 분탑 이동진 활성화 → 그 지역 지물 한꺼번에(Q168) — 이동진이 생기면 `ServerRevealMarkers`.
- 이동진 앞에서 연 큰 지도 = 도착지 고르기(Q37 · Q38).
- 던전 지도(가 본 방만) · 작은 집 · 굴 다각형 「실내」 표시(Q293) — 던전 · 건물이 생기면.
- 탐지 마법 · 길들인 생물 감각이 걸린 동안 마법 생물 표시(Q290) — 그 마법 · 감각이 생기면.
- 손그림 양피지 바탕(Q291) — 레벨이 어느 정도 완성되면 아트 세션.
- 설정 화면에 「일행 핀 보기」 끄기(Q292).
- 사냥꾼 액터에 `UGrimMapMarkerComponent`(Kind = Enemy) 달기 — 사냥꾼 세션.
- 설정 화면(켜기 · 크기 · 투명도 · 북쪽 고정)에 칸 — 지금은 ini · 콘솔.
- 아래 띠의 해 · 달 그림(지금은 「낮 · 밤」 글자).
