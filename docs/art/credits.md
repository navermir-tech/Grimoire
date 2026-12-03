# 크레딧 — 출처 표기

게임에 실제로 들어가는 **CC BY 4.0** 에셋의 목록이다. CC BY 는 저작자 · 제목 · 라이선스 링크를 적고, 원본을 고쳤으면 고쳤다고 밝혀야 한다.

- **정본은 데이터 파일 `Content/Grimoire/Data/Credits.json`** 이다([Q137](../spec/decisions#미결-질문) 답 2026-11-18). 같은 파일을 세 곳이 쓴다.
  - 게임 안: 메인 메뉴 · Esc 메뉴의 「설정」 → 「크레딧 확인」 탭([UI — 크레딧 탭](../systems/world-zones#크레딧-확인-탭-q137)).
  - 이 페이지 아래 표와 표기 문구 — `node Scripts/Docs/credits.mjs --write` 가 만든다. 손으로 고치지 않는다(`npm run docs:check` 가 어긋나면 실패).
  - 출시본 폴더의 `CREDITS.txt` — `node Scripts/Docs/credits.mjs --txt <출시본 폴더>/CREDITS.txt`.
- **쓰기 시작할 때 한 줄 더한다.** 받아만 두고 게임에 넣지 않은 팩은 적지 않는다(`docs/dev/market-assets.md` 「받은 팩」 표에 「—」로 남는다).
- 작가 · 라이선스는 **Fab 목록 페이지에서 직접 본 것**을 적고, 언제 봤는지 남긴다(`Checked`). 후보를 고르던 때의 표([Fab 무료 에셋 후보](./fab-free-assets))는 정본이 아니다.
- Fab Standard License · 옛 UE 마켓플레이스 라이선스 에셋은 표기 의무가 없어 여기에 적지 않는다.

## 한 줄 더하는 법

1. `Content/Grimoire/Data/Credits.json` 의 `Attributions` 에 객체 하나를 더한다 — `Author` · `Asset` · `Store` · `AssetUrl` · `License` · `LicenseUrl` 과 플레이어에게 보이는 「고친 점」 `ModifiedKo` · `ModifiedEn`, 문서 표에만 쓰는 `DocUsedFor` · `DocChanges`(마크다운), 확인 기록 `Checked`.
2. `node Scripts/Docs/credits.mjs --write` 로 아래 표를 다시 쓴다.
3. 자동화 테스트 `Grimoire.UI.Credits.*` 와 `npm run docs:check` 로 확인한다.

<!-- credits:begin — 생성물: Content/Grimoire/Data/Credits.json 을 고치고 node Scripts/Docs/credits.mjs --write -->

## 쓰고 있는 CC BY 에셋

| 저작자 | 에셋 | 라이선스 | 어디에 쓰나 | 고친 점 | 확인 |
|---|---|---|---|---|---|
| tharlevfx | [Water Materials](https://www.fab.com/listings/063155ea-d9d2-4f29-b09f-33270b0bc861) (Fab) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 마탑 구간 개울 2 줄(`Creek_TowerBrook` · `Creek_Pasture`)과 합류 연못의 물 표면 — 재질 `M_River` 와 그것이 쓰는 텍스처 · 재질 함수. 바다(2026-12-01) — 재질 `M_Ocean` 과 그 재질 함수 · 텍스처, 그 복사본 `M_Grim_Ocean`(우리 폴더 — 거품 발광 · 먼 노멀 줄임) | 원본 파일은 그대로 두고, 파생 인스턴스 `MI_Dress_Water`(`Content/Grimoire/Terrain/Dress/`)에서 물 색(회색 → 숲 개울 청록) · 물결 크기와 속도와 세기 · 물가 투명도를 바꾸고, 파도(정점 이동)를 끄고, 양면으로 그린다. 값은 `Scripts/Terrain/dress_assets.py` 의 `WATER_SCALARS` · `WATER_COLORS`. 바다는 파생 인스턴스 `MI_Grim_Sea`(`Content/Grimoire/Environment/Sea/`)에서 색(얕은 청록 · 깊은 남청) · 발광 · 불투명도 · 반짝임 세기를 바꾸고 격자 평면 `SM_Grim_SeaGrid` 에 입힌다(`Scripts/Environment/sea_material.py`) | 2026-11-09 — Fab 목록에서 저작자 tharlevfx · 라이선스 「Creative Commons Attribution(CC BY 4.0)」 확인 |

## 표기 문구

게임 안 크레딧 탭 · 출시본 `CREDITS.txt` 에 그대로 들어가는 문구:

> Water Materials by tharlevfx (https://www.fab.com/listings/063155ea-d9d2-4f29-b09f-33270b0bc861), licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Colors, wave scale, speed and strength and opacity were modified; vertex waves were disabled. The sea uses M_Grim_Ocean, a copy of M_Ocean whose foam emissive fades with sun height and distance and whose far wave normals are flattened, with modified colors, emissive, opacity and specular strength.
>
> tharlevfx 의 Water Materials — CC BY 4.0. 색 · 물결 크기와 속도와 세기 · 투명도를 고치고 정점 파도를 껐다. 바다는 M_Ocean 을 복사한 M_Grim_Ocean 이다 — 거품 발광을 해 높이 · 거리로 줄이고 먼 물결 노멀을 평평하게 했으며, 색 · 발광 · 불투명도 · 반짝임 세기를 고쳤다.

## 엔진 표기

언리얼 엔진 EULA 가 크레딧에 넣으라는 문구(게임 안 탭 · `CREDITS.txt` 끝에 들어간다):

- Unreal® is a trademark or registered trademark of Epic Games, Inc. in the United States of America and elsewhere.
- Unreal® Engine, Copyright 1998 – 2026, Epic Games, Inc. All rights reserved.

<!-- credits:end -->

## 쓸 때 넣을 것(아직 게임에 없음) {#when-used}

- [동물 갈래별 애니메이션 바탕 에셋](../dev/market-assets#animal-anim) 가운데 **CC-BY** 넷 — Prowler Dragon Variant Rig(DM-913) · Butterflies(Riada) · Fawn_A1(Assets Animated) · Snake Cobra animated (Base Model)(DaVe inc.). 게임에 넣는 커밋에서 위 「한 줄 더하는 법」대로 더한다.

## 스캔 재질 · 무료 팩(Fab Standard — 표기 의무 없음, 기록만)

[아트 방향 「예외 — 표면 재질」](../spec/art-direction#리소스-만드는-길-—-자체-제작-gpt-·-tripo-·-블렌더)(2026-11-30)에 따라 빌려 쓰는 표면 재질 · 바닥 소품. 표기 의무는 없지만 어디서 왔는지 남긴다. 팩은 로컬에만 두고 레벨이 쓰는 파일만 `git add -f`([마켓 에셋](../dev/market-assets)).

| 에셋 | 출처 · 라이선스 | 어디에 | 고친 점 | 확인 |
|---|---|---|---|---|
| Quixel Megascans 「Mossy Forest Floor」(`/Game/Fab/Megascans/Surfaces/Mossy_Forest_Floor_vfylbge`, 2K 색) | Fab 무료 · Fab Standard License | 마스터 재질 `M_GrimEnv_Master` 의 이끼 색(`MossTex` — 위를 보는 면 · 탑 밑동 때 띠) | 색은 `MossColor` 로 곱해 묶는다. 원본 파일 그대로 | 2026-11-30 — `docs/dev/market-assets.md` 받은 팩 표(Fab 무료, Fab Std) |
| Quixel Megascans 「[Rough Rock](https://www.fab.com/listings/2915a771-db40-4140-a7b3-ecff8ea3d9e1)」(`/Game/Fab/Megascans/Surfaces/Rough_Rock_xbkgbjq`, 2K 색 · 노멀 · 거칠기) | Fab 무료(개인용 · 기업용 0원) · Fab Standard License | 돌 슬롯 넷(`MI_GrimEnv_Stone` · `StoneDark` · `StoneIn` · `Flagstone`)의 바위 결 · 노멀 · 거칠기(`ScanBaseTex` …, 0.5 m 에 한 장) | 색은 쓰지 않고 밝기 무늬만(평균으로 나눠 곱함 — 색은 `Tint` 그대로). 노멀 초록 뒤집음(원본 OpenGL) | 2026-11-30 — Fab 목록 · 받기 창에서 무료 · Standard License 확인(사용자 허락 뒤 받음) |
| Quixel Megascans 「[Slate Roof](https://www.fab.com/listings/8f0ee5ce-6d6c-4b41-8bcd-73d31a4a32f7)」(`…/Slate_Roof_tejwdgos`, 2K) | Fab 무료 · Fab Standard License | 슬레이트 슬롯(`MI_GrimEnv_Slate` — 지붕 · 첨탑 고깔)의 슬레이트 줄 · 노멀 · 거칠기(4 m 에 한 장) | 위와 같음(남색은 우리 `Tint`) | 2026-11-30 — 같음 |
| Quixel Megascans 「[Worn Wooden Planks](https://www.fab.com/listings/36a0fb15-fa6b-49a1-a56d-71d38d339c7f)」(`…/Worn_Wooden_Planks_wcvieg3n`, 2K) | Fab 무료 · Fab Standard License | 나무 슬롯(`MI_GrimEnv_Wood` · `WoodInk`)의 나뭇결 · 노멀 · 거칠기(2 m 에 한 장) | 위와 같음 | 2026-11-30 — 같음 |
| Quixel Megascans 「Medieval Farm Cauldron Iron 05」(`/Game/Fab/Megascans/3D/Historic_Medieval_Farm_Cauldron_Iron_05_xiwkcewmw`, 2K 중간 단계) | Fab 무료 · Fab Standard License | 3층 연금실 연금 솥(`AGrimCauldron T2_Cauldron` 의 솥 메시 — 맵에서만 덮어씀, `Scripts/Environment/tutorial_props_dress.py`) | 메시 · 재질 그대로, 배율 1.06(테가 국물 판 높이) | 2026-12-01 — 이미 받아 둔 팩(메인 체크아웃 `Content/Fab`)에서 씀 |
| StyleHex Studio 무료 팩 3(Forest Sample · Grass Flowers Foliage · Rocks and Stones) | Fab 무료 · Fab Standard License | 마탑 둘레 · 앞마당 바닥 겹(풀 · 꽃 · 작은 풀 · 길 가장자리 돌 · 자갈 — `Scripts/Tutorial/tower_yard_ground.py`) | 원본 그대로(폴리지 타입만 우리 것 `FT_TowerYard_*`) | 2026-11-30 — `docs/art/fab-free-assets.md` |

**스캔 표면 다시 받기(다른 PC · 워크트리):** 위 Fab 목록 → **Download** → `texture set` 의 `…_2k.zip` 을 받아 각각 빈 폴더에 푼 뒤, 그 폴더들의 부모를 `GRIM_SCAN_SRC` 로 주고 `GRIM_TOWER2=1 GRIM_TOWER_SKIP_MESH=1` 로 `Scripts/Environment/tower_art_import.py` 를 돌린다(BaseColor · Normal · Roughness 셋만 가져온다). 저장소에는 그 텍스처 아홉 개만 `git add -f` 로 올라가 있어 보통은 받지 않아도 된다.

