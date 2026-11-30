# 그림 작업 폴더

- `raw/` 는 codex 원본(커밋하지 않음), `logs/` 도 커밋하지 않는다.
- 다듬은 결과만 `docs/public/art/` 로 옮겨 문서에 쓴다.

## 함정

- codex 가 그림은 만들고 `raw/<작업>.png` 로 옮기지 못할 때가 있다(윈도 명령 길이 제한 — 로그에 「Windows error 206」). 그러면 결과가 `MISSING` 이다. 그림은 `~/.codex/generated_images/<세션>/exec-*.png` 에 남아 있으니 그 작업 시각의 마지막 파일을 복사한다.
- **여러 작업을 동시에 돌리면 결과가 섞일 수 있다**(2026-11-05 분탑 4장: G 자리에 F 와 같은 숲 서원 그림이 들어옴 — 각 세션이 「최근 생성 그림」을 복사하다 다른 세션 것을 집은 것으로 보임). 동시에 돌렸으면 결과를 꼭 눈으로 보고, 틀린 것만 혼자 다시 돌린다.
- 여러 장은 `bash art/tools/run_batch.sh <절대경로>/<작업 폴더> 3 <작업…>` — 이미 `raw/<작업>.png` 가 있으면 건너뛴다. 다시 그릴 것은 png 를 `raw/rejected/` 로 옮기고 다시 돌린다(1번 지역 콘셉트: `art/region1/`).
- 작업 폴더는 절대 경로로 넘긴다. 셸 작업 폴더가 바뀐 상태에서 상대 경로로 부르면 스크립트를 못 찾는다.
- codex 가 `raw/` 로 옮겨도 남의 세션 그림일 수 있다(2026-11-18 생물 28장 중 3장) — `run_codex_job.sh` 가 끝에 자기 세션 폴더(`~/.codex/generated_images/<세션>/`) 그림과 비교해 다르면 그 세션의 마지막 그림으로 바꾼다. 그래도 다 뽑은 뒤 대조 시트로 한 번 본다.
- 다시 그린 그림은 `raw/rejected/<작업>-v1.png` 로 옮기고, 문서 JPG 도 `<작업>-v1.jpg` 로 이름을 바꿔 남긴다(1번 지역 키 아트 — `art/region1/publish.py` 의 `PREVIOUS`).

## 마법 생물 콘셉트

`art/creatures/` — 명단 · 프롬프트 `make_prompts.py`(정본 `CREATURES`), 페이지 `publish.py` → [마법 생물 콘셉트](../docs/art/creature-concepts.md)(`python -X utf8 art/creatures/publish.py [지역 …]`, 기본 1~3번). 전설은 동행 장면 시안 `<id>-b` 가 하나 더 있다.

## 환경 에셋 만들기 (GPT → Tripo → 블렌더 → 언리얼)

방향은 [아트 방향](../docs/spec/art-direction.md). 에셋 하나는 `art/env/<에셋>/` 에 모은다. 첫 결과는 초원 바위 A(2026-11-06).

1. **GPT 그림** — `art/env/prompts/<에셋>.txt`(물체 하나 · 연회색 단색 배경 · 고른 빛 · 그림자 없음) → `bash art/tools/run_codex_job.sh <절대경로>/art/env <에셋>`
2. **4면 시트** — 1의 그림을 참고(`-i`)로 2×2 시트(왼쪽 위 정면 · 오른쪽 위 왼쪽 · 왼쪽 아래 뒤 · 오른쪽 아래 오른쪽, 눈높이 · 거의 정투영). 따로 그린 4장은 디테일이 어긋난다. Tripo 멀티뷰는 4면까지(위 · 아래는 받지 않는다).
3. **자르기** — `python art/tools/tripo.py sheet …` 가 자르고 바로 생성까지 한다(API). 웹으로 할 때는 자르기만: `python -c "import sys; sys.path.insert(0,'art/tools'); import tripo; tripo.cut_sheet('<시트>', 'art/env/<에셋>/views')"`. 칸 경계가 아니라 줄 전체에서 물체를 찾아 잘라 이웃 물체가 끼지 않고, 네 장 크기 · 바닥선을 맞춘다.
4. **Tripo** — API: `python art/tools/tripo.py sheet <시트> art/env/<에셋>/tripo`(키는 `~/.tripo/api_key`, API 크레딧은 웹과 따로). 웹(Tripo Studio): 3D 작업 공간 → 멀티뷰 → 앞 · 왼쪽 · 오른쪽 · 뒷면에 넣고, 지오메트리 및 텍스처 = 울트라 메시 · 4K · 조명 제거 · PBR · 삼각형, 폴리곤 수는 크기에 맞게(바위 50만) → 생성(55 크레딧) → 내보내기 GLB 4K(5 크레딧) → `art/env/<에셋>/tripo/` 로 옮기고 `task.json` 에 작업 번호 · 설정을 적는다.
5. **블렌더 정리** — `"C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_cleanup.py -- <glb> art/env/<에셋> SM_<이름> <높이cm> [--sink 0.08]` → `.glb` · `.blend` · `_preview.png`
6. **언리얼** — `$env:GRIM_ENV_GLB=<정리된 glb>; $env:GRIM_ENV_DEST="<종류>/SM_<이름>"` 후 `Scripts/Environment/import_env_asset.py` 를 커맨드렛으로 → `/Game/Grimoire/Environment/<종류>/SM_<이름>/`(Nanite 켬)

- 블렌더 스크립트에 상대 경로를 주면 출력이 .blend 기준으로 바뀐다 — 스크립트가 절대 경로로 바꾼다.
- `.blend1`(블렌더 백업)은 커밋하지 않는다.
- **생물**은 2 · 3단계가 다르다: 3 × 2 모델링 시트(정면 · 왼쪽 · 뒤 / 오른쪽 · 3/4 앞 · 3/4 뒤, 중립 자세 · 몸만)를 `art/creatures/sheets3d.py` 조건으로 뽑아 검수하고, `python -X utf8 art/creatures/sheets3d.py cut <시트> <폴더>` 로 자른 뒤(네 시점 키를 맞추고 오른쪽은 왼쪽 거울) `tripo.py multiview` 로 넣는다 — [마법 생물 3D](../docs/art/creature-3d.md).

## 마법탑 모듈 키트 (블렌더 스크립트 — 반듯한 건축)

탑 구역 아트 시범(2026-11-18, [문서](../docs/art/tower-art.md)). 반듯한 벽 · 지붕 · 소품은 Tripo 대신 블렌더 스크립트로 만든다.

1. **텍스처**: `python art/tools/make_env_textures.py` → `art/env/materials/T_GrimEnv_*`(돌 · 슬레이트 · 나무 · 금속 · 천 · 잎 색/노멀/ORM, 큰 무늬, 배너 · 깔개). 색은 중립 — 색조는 언리얼 마스터 재질 인스턴스가 정한다.
2. **키트**: `"C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_tower_kit.py -- art/env/tower-kit exterior,interior,yard [--preview]` → GLB 43 + `.blend`. 조각 정의는 `art/tools/tower_kit/`(공용 `kit_common.py` — 마름돌 쌓기 · 창 구멍 · 테 · UV · 정점 색).
3. **언리얼**: `Scripts/Environment/tower_art_import.py` → `Scripts/Tutorial/tower_art_dress.py`.

- 재질 슬롯 이름(Stone · Slate · Brass …)이 언리얼 인스턴스 `MI_GrimEnv_<슬롯>` 을 고른다. 새 슬롯은 `kit_common.MATERIALS` 와 `tower_art_import.MATERIALS` 둘 다에 더한다.
- `bm.verts.new` 로 만든 조각은 번호가 갱신되지 않는다 — `Kit.add` 가 `index_update()` 한다(안 하면 면이 엉뚱한 자리로 간다).
- 축 위 점을 합친 lathe 면은 같은 꼭짓점을 두 번 든다 — `Kit.add` 가 거른다(블렌더 「Mesh is not valid」, glTF 가 메시를 버림).
- 블렌더 +Y → 언리얼 −Y(가져오기 로그 「축 검사」). 비대칭 조각은 배치 때 yaw 로 맞춘다.
- 미리보기(`--preview`)는 EEVEE — 워크벤치는 `-b` 에서 죽는다.
- **Tripo 외관**(2026-11-19): `art/env/tower-exterior-tripo/` — 입력 그림 · Tripo GLB · 검토 렌더. GLB 검토는 `blender -b --factory-startup -P art/tools/inspect_glb.py -- <glb> <폴더> [목표 높이 m]`(크기 · 기준점 · 면 수 JSON + 앞 · 옆 · 뒤 · 위 · 비스듬 렌더). 스크립트가 경로를 절대 경로로 바꾼다 — 상대 경로 그대로면 블렌더가 렌더를 드라이브 뿌리(`C:\art\…`)에 저장한다.

## 캐릭터 의상 (커스터마이징 R39)

방향 · 순서는 [기술 설계 — 커스터마이징](../docs/systems/customization.md) 「아트 파이프라인」. 조각 하나는 `art/characters/<조각>/` 에 모은다.

- 설정화: `art/characters/prompts/outfit-a-apprentice-turnaround.txt`(앞 · 뒤, 리깅용 A 포즈 — 시안 A 그림을 `-i` 참고) → `outfit-a-apprentice-pieces.txt`(조각 분해도 — 턴어라운드 그림을 `-i` 참고). `bash art/tools/run_codex_job.sh <절대경로>/art/characters <작업> <참고 그림 절대경로>`
- 고른 그림은 `docs/public/art/characters/` 로 옮긴다(2026-11-06 견습생 A 두 장).
- 옷은 Tripo 리깅을 쓰지 않는다 — 모든 조각을 **UE 마네킹 스켈레톤**에 맞추고 몸에서 가중치를 옮긴다(블렌더 스크립트는 산정 표 A3, 아직 없음).

## 마법 이펙트 (GPT 시안 → 스크립트 조립)

`art/fx/` — 시안 프롬프트 `prompts/<마법>.txt`(4칸: 시전 · 몸통 · 꼬리 · 터짐, 어두운 배경), 절차적 텍스처 `textures/`(`Scripts/MagicFX/make_fx_textures.py`), 게임 캡처 `ingame/`(커밋하지 않음). 시안 · 비교 그림은 `docs/public/art/fx/`. 절차는 [마법 이펙트 자체 제작](../docs/systems/magic-fx-authoring.md).
