# 마법 이펙트 자체 제작

2026-11-06 사용자 요청: 「이펙트가 마음에 안 든다 — 지피티로 시안을 뽑아 그대로 만들 수 없나?」. Niagara 에디터를 손으로 만지지 않고, **GPT 시안 → 사양(파이썬) → 자동 생성 에셋 → 게임 화면 비교** 로 이펙트를 만드는 길을 조사하고 불씨 · 기본 공격 두 마법으로 끝까지 증명했다. **이 시험 이펙트(`NS_GrimEmber_*` · `NS_GrimBasic_*`)는 마법에 연결하지 않았다** — 볼트 이펙트는 그 뒤 별도 갈래가 사용자가 준 레퍼런스(바늘 빛줄기)대로 `NS_Bolt_*` 로 만들어 불씨 · 기본 공격에 연결했다([투사체 · 시전 감각 — 볼트 이펙트](./spell-feel#볼트-이펙트-—-사용자-참고-그림대로-2026-11-06)). 이 문서와 도구는 이후 물줄기 · 미풍이 쓰는 저작 도구다. 연출이 어디서 그려지는지는 [투사체 · 시전 감각](./spell-feel) · [마법](./magic).

> 상태(2026-12-03): 볼트 여덟은 이제 **속성 볼트 틀**(`NS_BoltEl_*`, 아래 「속성 볼트 틀」 — Q298 「볼트 전체」)이다. 아래 「결과 먼저」 · 「사양 파일로 만들기」는 그 전 갈래의 기록이다.

> 상태(2026-11-07 코드 대조): 이 갈래의 첫 도구(`Scripts/MagicFX/make_fx_niagara.py` · `Scripts/MagicFX/fx_niagara_builder.py` · `Scripts/MagicFX/fx_materials.py` · `Scripts/MagicFX/make_fx_textures.py` · `Scripts/MagicFX/image_to_alpha.py` · `Scripts/MagicFX/capture_spell.ps1` · `Scripts/MagicFX/compare_fx.py`)로 만든 시험 이펙트는 게임에 연결돼 있지 않다. 볼트 갈래는 같은 툴셋을 자기 스크립트(`Scripts/MagicFX/make_bolt_fx.py`)로 불렀고, 2026-11-07 그 빛 언어를 **사양 파일 → 헤드리스 조립**으로 다시 쓸 수 있게 한 것이 `Scripts/MagicFX/make_spell_fx.py` 다(아래 「사양 파일로 만들기」) — 물줄기 · 미풍 · 볼트 발사 빛줄기가 이걸로 만들어져 게임에 연결돼 있다.

## 결과 먼저

왼쪽이 GPT 시안, 오른쪽이 게임 화면(해 질 녘 초원, 0.1배 느린 화면에서 찍음 — 찍는 동안만 연출 묶음에 잠시 연결했다). 시간은 누른 때부터 잰 게임 초.

![불씨: 시안 대 게임](/art/fx/ember-compare.jpg)

![기본 공격: 시안 대 게임](/art/fx/basic-attack-compare.jpg)

| | 시안과 맞는 것 | 아직 못 맞춘 것 |
|---|---|---|
| 불씨 | 주황 별 섬광 · 불티, 흰 심 + 주황 껍질 혜성과 꼬리, 터질 때 큰 섬광 · 주황 빛 번짐, 뒤늦게 오르는 짙은 연기 | 불꽃 **모양** — 시안은 말려 올라가는 불꽃 혀(꽃잎), 게임은 둥근 덩이. 절차적 플립북 텍스처의 한계(아래 「텍스처」). 터짐 한가운데가 아직 살구색으로 밝다. 바닥 그을음 링은 C++ 데칼 그대로 |
| 기본 공격 | 얇은 마법진 고리 + 별빛, 밝은 구슬 + 보랏빛 광륜 + 가는 빛 꼬리, 별 섬광 + 퍼지는 고리 + 빛 알갱이 | 구슬 둘레를 **감는 빛 띠**(시안 2) — 궤도 리본이 없다. 시전 고리가 휘두르는 완드 끝(아래쪽)에 생겨 몸통과 떨어져 보인다(섬광 위치는 C++ 큐가 정함). 고리에 룬 점이 없다 |

물줄기 · 미풍 시안도 뽑아 두었다(아래). 게임에 연결된 이펙트는 지금 불씨 · 기본 공격 = 볼트 갈래의 `NS_Bolt_*` + 발사 빛줄기 `NS_Bolt_Launch`, 물줄기 · 미풍 = 볼트 빛 언어로 다시 만든 `NS_Stream_*` · `NS_Cone_*`(2026-11-07, 아래 「사양 파일로 만들기」 · [투사체 · 시전 감각](./spell-feel)). 아래 시안은 그 전 갈래의 것이라 지금 게임 그림과 다르다.

| 물줄기 | 미풍 |
|---|---|
| ![물줄기 시안](/art/fx/waterjet-concept.jpg) | ![미풍 시안](/art/fx/breeze-concept.jpg) |

## 무엇으로 얼만큼 만들 수 있나

| 수단 | 할 수 있는 것 | 못 하는 것 · 함정 | 판정 |
|---|---|---|---|
| **(a) Niagara 툴셋**(엔진 실험 플러그인 `NiagaraToolsets` + `ToolsetRegistry`) | 템플릿에서 시스템 생성 · 에미터 추가/삭제 · 모듈 추가 · 모든 모듈 입력(숫자 · 색 · 열거 · **HLSL 식** · 링크) · 렌더러 값(머티리얼 · SubUV · 정렬) · 사용자 변수 · 컴파일 상태 읽기. 파이썬 `unreal.ToolsetRegistry.execute_tool(툴셋, 도구, JSON)` 한 줄로 부르고, **헤드리스 커맨드렛(-nullrhi)에서 돈다** | 실험 기능(이름 · 인자가 판마다 바뀔 수 있다). 곡선(Curve) 데이터 인터페이스 값은 「Unsupported」 — 대신 HLSL 식으로 쓴다. 경량(Lightweight) 에미터 · 데이터 채널 불가. 아래 「함정」 3개 | **채택** — 이펙트의 뼈대 |
| (a′) 같은 API 를 C++ 로 직접(`UNiagaraExternalEditUtilities`) | 툴셋과 같은 기능. `NiagaraEditor` 모듈 의존을 에디터 빌드에만 걸면 된다 | 툴셋이 이미 JSON 으로 감싸 주므로 이점이 없다. 우리 모듈엔 컴파일 대기 함수 하나만 감쌌다(`Source/Grimoire/MagicFX/GrimMagicFXEditorLibrary.h` 의 `UGrimMagicFXEditorLibrary`) | 필요할 때만 |
| **(b) 머티리얼 파이썬**(`MaterialEditingLibrary`) | 노드 그래프를 통째로 만든다: 텍스처 · 파티클 색 · 패너(흘리기) · 프레넬 · **침식**(알파가 줄면 가장자리부터 깎임) · 플립북(ParticleSubUV) · 노출 되돌리기 · 인스턴스 | 쓰임 표시는 `set_material_usage` 대신 속성(`used_with_niagara_sprites`)으로 켜야 저장된다. 셰이더 결과는 게임에서만 보인다 | **채택** |
| **(c) GPT 텍스처** | 콘셉트 시트(4칸)는 아주 잘 나온다 — 방향 · 색 · 모양을 정하는 기준 | 4×4 플립북처럼 **칸이 정확히 맞아야 하는 시트**는 칸 · 크기 · 연속성이 어긋난다. 알파가 없어 검은 배경 → 밝기 = 알파로 바꿔야 한다 | 시안용 채택. 텍스처는 다음 단계(아래) |
| (c′) 절차적 텍스처(numpy) | 부드러운 빛 · 별 섬광 · 고리 · 불티 · 이어지는 노이즈 · 리본 결 · 불꽃/연기 플립북 — 칸이 정확하고 다시 만들기 쉽다 | 손그림 같은 불꽃 혀 · 물 왕관 같은 **복잡한 모양**은 못 낸다(불씨 터짐이 둥근 덩이인 까닭) | **채택**(지금 텍스처 전부) |
| (d) 블렌더 메시 | 소용돌이 · 고리 · 원뿔 · 리본 메시 + 흘리는 머티리얼 — 미풍의 휘어진 바람 줄기, 물줄기 몸통, 기본 공격의 궤도 띠에 맞다 | 이번엔 안 했다. 메시 파티클 렌더러 + UV 흘리기 머티리얼이 필요 | 다음(물줄기 · 미풍) |
| (e) C++ 펄스(`AGrimFXPulse`) | 빛(포인트 라이트) · 단순 구/원반/원뿔 번쩍임 | 모양이 단순해 그 자체로는 싸 보인다 | 빛만 남기고 모양은 1.0 으로 옅게 |

## 고른 길

```
GPT 콘셉트 시트(4칸: 시전 · 몸통 · 꼬리 · 터짐)
  → 사양: Scripts/MagicFX/make_fx_niagara.py 의 SYSTEMS (에미터마다 템플릿 · 수 · 수명 · 크기 · 색 · 속도 · 수명 곡선 HLSL)
  → 텍스처: Scripts/MagicFX/make_fx_textures.py (numpy, art/fx/textures/)
  → 머티리얼: Scripts/MagicFX/fx_materials.py
  → Niagara: Scripts/MagicFX/fx_niagara_builder.py (툴셋 호출)
  → (GPT 낱장 그림을 쓸 때) 알파 텍스처: Scripts/MagicFX/image_to_alpha.py
  → 연출 묶음 연결: Scripts/MagicFX/make_magicfx_assets.py (VS_*) — 이 갈래에서는 하지 않았다
  → 게임 캡처: Scripts/MagicFX/capture_spell.ps1 → 비교: Scripts/MagicFX/compare_fx.py
```

한 바퀴(사양 고침 → 조립 → 캡처 → 비교)가 6~8분이다. 이번 두 마법은 9바퀴 돌았다.

### 실행

```powershell
python Scripts/MagicFX/make_fx_textures.py
$UE = "C:\Program Files\Epic Games\UE_5.8"
& "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\Grimoire.uproject" -run=pythonscript -script="$PWD\Scripts\MagicFX\make_fx_niagara.py" -unattended -nop4 -nosplash -nullrhi
powershell -File Scripts\MagicFX\capture_spell.ps1 -Spell Ember -Out art\fx\ingame\ember -Start 90
python Scripts/MagicFX/compare_fx.py art/fx/raw/ember.png art/fx/ingame/ember docs/public/art/fx/ember-compare.jpg 380,160,880,660 0.15,0.3,0.6,0.9
```

- 일부만: `GRIM_FX_SYSTEMS=NS_GrimEmber_Impact`(쉼표 여럿), 공용 머티리얼 다시 만들기 `GRIM_FX_MATERIALS=1`(일부만 · 사양 파일일 때 기본은 건너뜀), 호출 추적 `GRIM_FX_TRACE=1`. 결과는 `Saved/MagicFX/make_fx_niagara.txt` — 시스템마다 「컴파일=UpToDate 설정 실패=0」 이어야 한다.
- 기본 공격은 시작 마법에 없다: `-SetupList "Grim.Go Jackalope;Grim.Creature.Time 0.8;Grim.Magic.SpawnSkillbook BasicAttack 100;Grim.Magic.ReadSkillbook;Grim.Spawn Jack 1 10"`.
- 툴셋 플러그인 두 개(`ToolsetRegistry` · `NiagaraToolsets`)는 `Grimoire.uproject` 에 에디터 전용으로 켰다. 게임 빌드에는 들어가지 않는다. 엔진 **실험** 플러그인이지만 **계속 쓴다**(Q90 확정, 2026-11-18) — 엔진 판이 바뀌어 도구 이름 · 인자가 달라지면 빌더(`fx_niagara_builder.py`)만 고친다.

### 다시 쓰는 도구

| 도구 | 하는 일 |
|---|---|
| `Scripts/MagicFX/make_fx_niagara.py` + `GRIM_FX_SPEC=<json>` | **JSON 사양 → Niagara 시스템.** 이 파일을 고치지 않고 다른 갈래가 자기 사양 파일로 만든다. 형식은 `art/fx/specs/example.json`(바늘 빛줄기 꼬리 · 잔불꽃 · 섬광 · 고리 — 2026-11-06 「설정 실패 0」 확인). 머티리얼은 경로나 별칭(`add` · `fire` · `smoke` · `ribbon` · `flare4` · `flare6` · `ring` · `spark`) |
| `Scripts/MagicFX/fx_niagara_builder.py` | 위의 바탕. 에미터 사양 키: template · name · material · loop · duration · burst · rate · lifetime · color · size · size_xy · rotation · spin · speed · cone · axis · radius · gravity · drag · alpha(HLSL) · rgb(HLSL) · grow(HLSL) · subuv · local · align · ribbon_width · renderer · raw. 파이썬에서 `SystemBuilder` 로 도구를 직접 불러도 된다 |
| `Scripts/MagicFX/fx_materials.py` | 가산 스프라이트(진한 곳 흰 심) · 반투명 불꽃 플립북(침식) · 연기 · 리본(결 흘리기) 머티리얼과 텍스처만 바꾼 인스턴스(`make_instance`). 모두 노출 되돌리기 · 쓰임 표시 포함 |
| `Scripts/MagicFX/image_to_alpha.py` | **검은 배경 그림 → 알파 텍스처.** `mask`(밝기 = 알파, 회색조) · `rgba`(배경을 뺀 색 + 알파) · `sheet`(콘셉트 시트의 칸 하나, 칸 번호 지움) · `flipbook`(낱장 여러 장을 같은 칸으로 묶음). 물체를 찾아 가운데 · 정사각형 · 여백으로 맞춘다 |
| `Scripts/MagicFX/make_fx_textures.py` | 절차 텍스처(빛 · 별 · 고리 · 불티 · 노이즈 · 리본 결 · 불꽃/연기 플립북) |
| `Scripts/MagicFX/capture_spell.ps1` · `compare_fx.py` | 느린 화면 캡처(자기가 띄운 프로세스만 끈다) · 시안 옆에 붙인 비교 그림 |
| `UGrimMagicFXEditorLibrary::CompileNiagaraSystemAndWait` | 저장 전 Niagara 컴파일 대기(에디터 전용, 파이썬에서 `unreal.GrimMagicFXEditorLibrary.compile_niagara_system_and_wait`) |

### 만든 것(시험 · 연결 안 함)

| 에셋 | 내용 |
|---|---|
| `MagicFX/Niagara/NS_GrimEmber_Cast` · `_Trail` · `_Impact` | 불씨 섬광(별 · 광륜 · 불꽃 혀 · 불티) / 몸통(흰 심 · 불꽃 껍질 · 리본 꼬리 · 불티 · 연기) / 터짐(섬광 · 광륜 · 꽃잎 · 불티 · 연기) |
| `MagicFX/Niagara/NS_GrimBasic_Cast` · `_Trail` · `_Impact` | 기본 공격 고리 · 별 · 빛살 / 심 · 광륜 · 리본 · 빛 알갱이 / 별 · 고리 · 광륜 · 빛 알갱이 |
| `MagicFX/Materials/Particles/` | `M_GrimFX_PAdd`(가산, 진한 곳 흰 심) · 인스턴스 Flare4 · Flare6 · Ring · Spark, `M_GrimFX_PFireSubUV`(반투명 불꽃 플립북, 침식, 가장자리 붉은빛), `M_GrimFX_PSmoke`, `M_GrimFX_RibbonAdd`(결 흘리기 + 노이즈, 꼬리 끝 가늘게) |
| `MagicFX/Textures/T_FX_*` | 절차적 회색조 9장(밝기 = 알파) |

캡처 때는 투사체의 엔진 기본 회색 구를 감췄다(Niagara 몸통이 있을 때). 그 변경은 이 갈래에서는 되돌렸고, 볼트 갈래가 연출 묶음 칸 `bHideProjectileMesh`(`Source/Grimoire/Core/GrimSpellFXTypes.h`)로 넣었다.

## 사양 파일로 만들기 (2026-11-07)

Q85 · Q86(사용자 「제안대로」)에서 볼트 빛 언어를 물줄기 · 미풍 · 볼트 발사 빛줄기로 넓히면서, `make_bolt_fx.py` 의 조립 방식(템플릿 이미터 + 모듈 끄기 + 단계 끝 Set Parameters HLSL 덮어쓰기)을 **JSON 사양 파일**로 꺼냈다. 값은 사양 파일이 정본이다. 결과 그림은 [QA — 이펙트](../qa/fx).

| 파일 | 하는 일 |
|---|---|
| `art/fx/specs/spell/*.json` | 사양. `bolt_launch.json`(`NS_Bolt_Launch`) · `stream.json`(`NS_Stream_Trail` · `NS_Stream_Impact`) · `breeze.json`(`NS_Cone_Trail` · `NS_Cone_Impact`). 시스템마다 사용자 변수(`user`) + 이미터 목록 |
| `Scripts/MagicFX/spell_fx_spec.py` | 사양 → 툴셋 호출. 이미터 키: `kind`(burst · still · stream) · `mi`(`MI_Bolt_*` 이름) · `aligned` · `count` · `rate` · `lifetime` · `size` · `disable` · `set`(모듈 입력: 수 · vec3 · HLSL · 링크) · `spawn` · `update`(속성 덮어쓰기 HLSL) · `renderer` · `defs`(HLSL 안 `{이름}` 치환) · `max_life`(입자 어림용). 파일 머리 주석이 형식 설명 |
| `Scripts/MagicFX/make_spell_fx.py` | 실행기. Effect Type `EFT_Grim_Spell`(`Content/Grimoire/MagicFX/EFT_Grim_Spell`)을 만들거나 맞추고, 사양의 시스템을 만들고, `/Game/Grimoire/MagicFX` 아래 **모든** Niagara 시스템에 그 Effect Type 을 붙인다. 시스템마다 입자 어림(2,000 넘으면 실패로 셈) · 컴파일 상태를 `Saved/MagicFX/make_spell_fx.txt` 에 |
| `UGrimMagicFXEditorLibrary::SetDistanceSignificance` | Effect Type 의 중요도 처리기를 「거리」로(처리기 클래스가 파이썬에 없다) |

```powershell
# 에디터를 닫고. 먼저 make_bolt_fx.py(MI_Bolt_*), 끝에 연출 묶음 연결
& "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\Grimoire.uproject" -run=pythonscript -script="$PWD\Scripts\MagicFX\make_spell_fx.py" -unattended -nop4 -nosplash -nullrhi
$env:GRIM_FX_STEPS = "visual_sets"; & "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\Grimoire.uproject" -run=pythonscript -script="$PWD\Scripts\MagicFX\make_magicfx_assets.py" -unattended -nop4 -nosplash -nullrhi
```

- 일부만: `GRIM_FX_SPEC=stream`(파일 이름, 쉼표 여럿) · `GRIM_FX_SYSTEMS=NS_Stream_Trail`. 2026-11-07 결과: 시스템 5개 모두 「컴파일=UpToDate 오류=False 설정 실패=0」, Effect Type 은 그 밖 9개(`NS_Bolt_*` · 시험 `NS_Grim*`)에도.
- Effect Type 값(`make_spell_fx.py` 의 `EFT_VALUES`): 갱신 주기 Low · 컬 반응 즉시 끄기 · 중요도 = 거리 · 80 m 밖 컬 · 전체 160개 · 시스템당 48개.
- 화면 확인: 실제 시전은 `Scripts/MagicFX/capture_bolt.ps1 -Cast`(물줄기는 `-Hold`), 연출만 옆 · 위에서 보려면 `-FxCmd "Grim.FX.Spawn …"`. 시전하면 조준 = 카메라라 `Grim.Cam` 고정 카메라 시점에서는 줄기 · 부채가 카메라 쪽으로만 나간다. 어깨 뒤 게임 시점은 `Scripts/MagicFX/capture_spell.ps1 -Hold`.

사양 쓸 때 알아 둘 것:

- **Niagara 식에 난수가 없다** → 이미터의 수명 난수(`InitializeParticle` 의 Lifetime Min~Max)를 `saturate((Particles.Lifetime - 최소) / 폭)` 로 0~1 에 펴서 각도 · 속력 · 호 위 시간에 쓴다(`defs` 의 `U`). 수명과 짝지어지니, 결이 다른 값이 필요하면 `frac(U × 소수)`.
- 위치를 덮어쓸 때는 속성 타입이 `position`(`Particles.Position` 은 Vector3f 가 아니라 NiagaraPosition). `Engine.Owner.Position + …` 이 그대로 된다.
- 속도 정렬 스프라이트의 위(텍스처 V=0) = 진행 방향. 렌더러 `PivotInUVSpace` (0.5, 1.0) 이면 아래 끝이 입자 자리 — 완드에서 앞으로 자라는 빛줄기.
- 시스템 회전은 `MakeFromZ(방향)` 이라 X 축이 수평(위 × 방향) — 부채꼴은 `Engine.Owner.SystemXAxis` 쪽으로 펼친다.
- 계속 뿜는 이미터는 수명 주기 Infinite — 끄는 것은 C++(`UGrimMagicFXStatics::StopFX`). 내는 양을 변수로 켜고 끌 때는 `SpawnRate` 입력에 HLSL(`100.0 * User.EndSplash`).

## 속성 볼트 틀 (Q298 「볼트 전체」, 2026-12-02 ~ 03)

사용자 「298 볼트 전체」(메인 전달). 볼트 여덟(기본 공격 · 파크툼(무속성) · 플라미스(불) · 땅 · 어둠 · 물 · 바람 · 빛)이 모두 같은 흰 바늘 빛줄기 + 별 섬광 + 고리에 색만 달랐던 것([마법 이펙트 한눈에](./magic-fx-showcase) 「본 것」)을 **색을 가리고 꼴 · 움직임만 봐도 갈리게**, 몸통에서도 속성색이 읽히게, 터짐이 속성마다 다르게 다시 만들었다. 메인 세션이 판마다 그림을 보고 고칠 것을 주었다(불 · 바람 4 판 → 여섯 속성 2 판 → 마지막 판). 전 · 후 그림은 [마법 이펙트 한눈에 — 볼트 다듬기 전 · 후](./magic-fx-showcase#볼트-다듬기-전-·-후-q298-답-2026-12-02-~-03), 확인은 [QA-FX-019 ~ 025](../qa/fx).

### 틀 — 부품을 골라 끼운다

| 파일 | 하는 일 |
|---|---|
| `Scripts/MagicFX/bolt_elements.py` | **정본.** 부품 함수(몸통 · 꼬리 · 터짐 · 시전 섬광 조각)와 `ELEMENTS` 표(속성마다 `trail` · `impact` · `cast`), 낮 기준값 `DAY`, 서클 사다리 `CIRCLE_LADDER`. 실행하면 사양 `art/fx/specs/spell/bolt_elements.json`(손으로 고치지 않는다)과 속성별 입자 어림 표를 쓴다 |
| `Scripts/MagicFX/make_bolt_element_materials.py` | 머티리얼 `M_BoltEl_Add`(가산) · `M_BoltEl_Smoke`(반투명 발광) · `M_BoltEl_Distort`(굴절)와 인스턴스 `MI_BoltEl_*`, 자체 텍스처 `art/fx/bolt_el/*.png`(혜성 불꽃 머리 · 덩이 · 초승달 · 마법진 고리 · 렌즈 노멀)를 들여온다. 값은 파일의 `ADD_LOOKS` · `SMOKE_LOOKS` · `DISTORT_LOOKS` |
| `Scripts/MagicFX/make_bolt_elements.ps1` | ① 사양 쓰기 → ② 머티리얼 → ③ `make_spell_fx.py`(`GRIM_FX_SPEC=bolt_elements`, `-Only Fire,Wind` 면 그 속성의 `NS_BoltEl_<속성>_Trail · Impact · Cast` 만) → ④ `make_magicfx_assets.py`(연출 묶음 — 속성 틀이 있으면 그것, 없으면 예전 공용 `NS_Bolt_*` + 덧그림) |
| `Content/Grimoire/MagicFX/Bolt/Elements/NS_BoltEl_<속성>_{Trail,Impact,Cast}` | 24 시스템. 시전 섬광 칸(`Cast`)이 없으면 연출 묶음은 공용 `NS_Bolt_Cast` |

새 속성(이그니스 막시마 같은 같은 속성의 큰 마법, 파크툼 다섯 자리)은 **`ELEMENTS` 에 한 줄**(부품 고르기) + `make_magicfx_assets.py` 의 `bolt_set` 에 `element=` 하나면 된다. 같은 이펙트를 쓰는 셋(이그니스 · 파크툼 이그니스 = 플라미스, 레스티투오 = 파크툼)은 묶음을 같이 써 그대로 따라 바뀌었고, 2 서클 이그니스는 서클 배율로 더 크게 보인다(아래).

### 원칙(판마다 배운 것)

- **반투명 짙은 테 + 가산 밝은 심.** 가산 발광만으로는 밝은 낮 배경에 하얗게 묻힌다(가산 세기를 올려도 낮에는 효과가 없다 — 3 판 측정). 몸통 · 불꽃 혀 · 바람결 · 껍질은 반투명 발광(`M_BoltEl_Smoke`, 배경을 가리고 속성색을 칠함)으로, 흰 심 · 불티만 가산.
- **노출 되돌림.** 새 머티리얼의 발광은 `EyeAdaptationInverse`(Alpha = `ExposureLock` 1)를 곱한다 — 예전 `M_Bolt_Add` 에는 없어 어두운 방에서 하얗게 바랬다(1 판에서 찾음). 값 1 = 화면에서 꽉 찬 색이라 가산 세기는 3~4.
- **가운데가 꽉 찬 덩이 텍스처**(`T_BoltEl_Blob`). 예전 `Flare` 는 심이 좁아 낮 10 m 에서 작은 점으로 보였다.
- **뒤에서 본 모습 먼저.** 속도 정렬 스프라이트는 뒤(게임 카메라)에서 보면 납작해지거나 「고깔」이 된다(불 4 판). 머리에는 카메라를 보는 덩이를 꼭 둔다(`head_blob`).
- **거리당 생성 수.** 볼트는 45~75 m/s 라 초당 240 이면 30 cm 마다 하나 — 점선이 된다(불 2 판). 초당 1,100 쯤 + 한 프레임 동안 지난 길에 흩어 낸다(`SPREAD`).
- **꼬리 1.5 m 이상**(`tail`, 렌더러 축을 위 끝 `PivotInUVSpace (0.5, 0)` 에 둬 머리 뒤로만) + **흰 심 꼬리**(`white_core`, 200 cm) — 고치기 전 볼트가 낮 어느 배경에서나 보였던 까닭은 긴 흰 가산 줄이다. 속성 꼴은 머리 · 터짐으로 가르고, 나아가는 방향과 밝기 대비는 흰 심 꼬리가 맡는다.
- **터짐 심 덩이 A**(`fill_core`): 1 서클 터짐 반지름 80 cm 를 크게 하지 않고, 가장 클 때 보이는 지름이 정한 지름(1.6 m)의 72~78 % 가 되게 카메라 쪽 덩이로 채운다(메인 판단 A).

### 낮 기준값 `DAY` · 서클 사다리

| `DAY`(1 서클, cm) | 값 | 뜻 |
|---|---|---|
| `fire_head` | 55 | 볼트 머리 폭의 기준(속성마다 0.7 ~ 1.1 배) |
| `burst_r` | 80 | 터짐 반지름(바람 바람결 고리 · 불 꽃잎도 이 값에 묶음) |
| `fire_burst` | 145 | 불 터짐 불덩이 · 연기 |
| `fire_tongue_w` · `wind_edge_w` · `wind_core_w` · `wind_ring` · `wind_lens` | 24 · 18 · 18 · 40 · 90 | 불꽃 혀 폭 · 바람 테 · 심 · 고리 · 굴절 렌즈 |

1080p · 3 인칭 카메라(팔 2.7 m · 시야 85°)에서 카메라로부터 D m 는 1 m ≈ 1047 / D 픽셀 — 10 m 앞 볼트(카메라 12.7 m)의 머리 55 cm ≈ 45 px, 터짐 지름 1.6 m ≈ 132 px.

**서클 사다리**(잠정 확정 — 메인): 서클 하나에 약 1.25 배. `UGrimMagicFXSettings::CircleVisualScale`(ini `[/Script/Grimoire.GrimMagicFXSettings]`, 기본 1 · 1.27 · 1.64 · 2 · 2.45 · 2.9 · 3.45 · 4 = 머리 55 · 70 · 90 · 110 · 135 · 160 · 190 · 220 cm ÷ 55, 터짐 반지름 80 · 100 · 125 · 150 · 180 · 210 · 245 · 280 cm). 9 · 10 서클은 지역 마법이라 볼트가 아니다.

- 길: 큐 처리기(`GrimSpellCueNotifies` 시전 · 터짐)와 투사체 꼬리(`AGrimSpellProjectile::SpawnAttachedFX`), `Grim.FX.Bolt` 가 정의의 `Circle` 로 배율을 찾아(`UGrimMagicFXSettings::GetCircleVisualScale` → `GrimMagicFXMath::CalcCircleVisualScale`) 연출 묶음 배율(`MuzzleFlashScale` · `ImpactScale`)에 곱해 Niagara 컴포넌트 배율로 넘긴다. 속성 틀은 크기 · 터짐 속도 · 「`Engine.Owner.Position` + 오프셋」 자리를 `Engine.Owner.Scale` 로 곱한다(`bolt_elements.scaled` — 몸통의 길 위 자리 · 속도는 그대로). 그래서 속성 틀 묶음의 배율은 1 이다.
- 테스트 `Grimoire.MagicFX.CircleVisualScale`. 화면은 `Grim.FX.Bolt <정의>#<서클>`(서클만 바꾼 복사본) — [치트](../dev/cheats).

### 여덟 속성(마지막 판)

| 속성(연출 묶음) | 몸통 · 꼬리 | 터짐 | 시전 섬광 | 입자 어림 몸통 / 터짐 / 시전 |
|---|---|---|---|---|
| 기본 공격(`VS_BasicAttack`) | 하늘빛 넓은 띠(230 cm) + 짙은 남색 껍질 + 흰 바늘, 밝은 머리 | 흰 섬광 · 큰 별 섬광 · 하늘빛 심 덩이 · 남색 / 흰 고리 · 불티 | 작은 별 · 불티 | 56 / 30 / 13 |
| 무속성(`VS_Arcane`) | 짙은 금빛 받침 + 금빛 머리, 길에 줄지은 마법진 고리(뒤에서 동심 마법진, `T_BoltEl_RuneRing`) | 금빛 심 덩이 · 카메라 쪽 마법진(짙은 테 + 밝은 선) · 맞은 면에 눕는 두 겹 · 오르는 빛 알갱이 | 겨눈 쪽 마법진 | 89 / 23 / 9 |
| 불(`VS_Ember`) | 혜성 불꽃 머리(`T_BoltEl_FlameHead` — 흰 · 노랑 심 → 주황 → 검붉은 테), 일렁이며 가늘어지는 불꽃 혀, 연기 꼬리 | 섬광 · 주황 불덩이 · 꽃잎 불꽃 · 오르는 불티 · 남는 연기 | 앞으로 튀는 불티 · 작은 불덩이 · 솟는 혀 | 504 / 86 / 27 |
| 물(`VS_Water`) | 짙은 파랑 테 구슬 · 부드러운 안쪽 · 흰 하이라이트 · 굴절 렌즈, 물결 꼬리 · 떨어지는 물방울 | 물보라 덩이 · 짙은 파랑 고리 · 물방울 왕관 · 눕는 물결 · 물안개 | 물방울 튐 · 작은 물결 | 266 / 69 / 15 |
| 땅(`VS_Earth`) | 구르는 흙빛 돌덩이 · 흙먼지 꼬리 · 떨어지는 돌 조각 | 흙먼지 심 덩이 · 튀어 무겁게 떨어지는 돌 · 낮게 퍼지는 흙먼지 | 흙 불티 · 먼지 | 251 / 54 / 13 |
| 바람(`VS_Wind`) | 짙은 청록 껍질 + 흰 심, 길을 감는 이중 나선(손 앞은 가늘게), 뚫고 나가는 고리, 흙먼지 · 흰 결, 앞으로 휘는 초승달, 굴절 렌즈 | 맞은 면에서 퍼지며 시전자 쪽으로 열리는 초승달 바람결 · 굴절 고리 · 먼지 | 휘어 나가는 초승달 | 738 / 68 / 13 |
| 어둠(`VS_Dark`) | 검은 알 + 보랏빛 테 · 짙은 연기 꼬리 | 안으로 빨려 드는 보랏빛 줄 · 오므라드는 고리 · 검보라 연기 덩이 · 보랏빛 테 고리 | 작게 빨려 듦 · 검은 덩이 | 208 / 52 / 11 |
| 빛(`VS_Light`) | 짙은 호박 받침 + 흰 금빛 머리 · 머리의 작은 십자 빛살 · 금빛 꼬리 · 남는 반짝임 | 방사 빛살 · 십자 섬광 · 흰 금빛 심 덩이 · 호박 고리 · 떠도는 반짝임 | 작은 십자 | 143 / 31 / 3 |

입자 어림은 「초당 × 최대 수명」(마법 하나 상한 2,000 — 성능 규칙 24). 모두 Effect Type `EFT_Grim_Spell`.

### 재는 법

- **낮 가독성** `Scripts/MagicFX/fx_daytest.py`: L_OpenBeta 를 `-game` 으로만 열어(저장 안 함) 1080p · 플레이어 뒤 카메라에서 낮 큰길 · 밤 초원, 5 · 10 · 20 m(낮 10 m 는 흙길 · 풀밭 · 하늘 셋)로 쏜다. 쏘기 직전 같은 카메라의 빈 판과의 화소 차(흐림 2 + RGB 거리 > 22, 7×7 열기)로 이펙트 덩이를 잡아 **지름(같은 넓이 원, 1080p px) · ΔL(밝기 차) · ΔRGB** 를 잰다. 날아감 = 터짐 두 장 앞, 터짐 = 터진 뒤 가장 넓은 장. 표 `daytest.md` 의 ▼ = 고치기 전보다 지름 또는 ΔL 이 작다. 찍은 장은 곧바로 960 × 540 으로 줄여 둔다(원본 그대로면 한 판 약 6 GB).
  - **잡음**: 같은 장면을 두 번 재면 날아감 지름 ±30 %, ΔL ±20, 터짐 지름 ±15 % 안팎이 흔들린다(날아감 장을 고르는 시점 · 풀잎 흔들림). 한 번 잰 값끼리의 작은 ▼ 는 잡음과 가르지 못한다 — 다음에는 세 번 재어 가운데 값을 쓴다.
- **게임 카메라 컷** `Scripts/MagicFX/fx_gamecam.py`(7 m 앞 터짐, 시전 → 날아감 → 맞음 → 남는 것), **스튜디오** `fx_showcase.py`(+ `ladder_*` 서클 견줌 장면) → `fx_showcase_compare.py`(전 · 후 단계 · GIF · 흑백 · 서클 견줌 · 8 명 연타).
- 「전」 은 연출 묶음만 Q298 앞(`22afbb3d`)으로 잠깐 돌려(`git checkout 22afbb3d -- Content/Grimoire/MagicFX/VisualSets/VS_*.uasset`) 찍고 되돌린다.

### 함정(이번에 밟은 것)

1. Niagara 벡터 VM 에는 `smoothstep` · `step` 이 없다 — `saturate((x - a) / 폭)`.
2. 계속 뿜는 템플릿(Fountain)의 `ScaleSpriteSize` 가 수명 동안 크기를 줄여 머리가 작아 보였다 — 크기를 update 에서 직접 준다.
3. 큐 처리기가 넘기던 `ImpactScale` 0.8 · 0.9 는 스프라이트 크기에 안 걸리다가, 서클 배율을 넣으며 `Engine.Owner.Scale` 을 곱하자 실제로 줄었다 — 속성 틀 묶음은 1 로.
4. 에셋을 막 다시 만든 첫 실행에서는 연타 도중 Niagara 첫 컴파일로 수백 ms 끊긴다(옛 시스템 포함) — 캐시가 데워진 두 번째 실행에서 잰다.
5. C 드라이브가 차면(측정 원본) 커맨드렛이 DDC `Insufficient Storage(507)` 뒤 중간에 멈춰 일부 속성만 조립된다 — `make_spell_fx.txt` 의 「만든 시스템」 수를 본다.
6. 언리얼은 한 번에 하나, 남은 물리 메모리 12 GB 이상(커맨드렛 하나가 약 20 GB) — `Scripts/MagicFX/run_when_free.ps1`(블렌더와 합쳐 셋까지, `Saved/STOP_CHAIN` 이 있으면 건너뜀).

### 다음에 채울 것

- 파크툼 다섯(자리만) · 새 속성 마법: `ELEMENTS` 한 줄 + `bolt_set(element=)`. 서클이 높은 마법은 배율이 저절로 걸린다.
- 남은 약한 칸(마지막 판 ▼ — 잡음보다 큰 것): 바람 낮 ΔL(굴절 · 청록이 본질 — 메인이 「알고 받음」), 기본 공격 흙길, 물 · 빛 풀밭 날아감 지름, 어둠 낮 터짐(옅은 보라 고리 + 연한 덩이).
- 낮 측정을 세 번 재어 가운데 값으로(잡음).
- 8 명 연타에서 캐시가 데워진 뒤에도 55 ms 끊김이 한 번(전 0) — 원인을 따로 본다.
- 위의 약한 칸 · 세 번 재기 · 끊김은 이펙트 퀄업 단계에서 한다([Q445](../spec/decisions#q445), 12-09 보류).

## 함정 (이번에 밟은 것)

1. **같은 세션에서 시스템을 지우고 같은 이름으로 다시 만들면 저장 때 엔진이 죽는다**(널 참조 접근). 빌더는 있는 에셋을 지우지 않고 에미터만 비워 다시 채운다.
2. **컴파일 중 저장**도 위험해 저장 전에 `UGrimMagicFXEditorLibrary::CompileNiagaraSystemAndWait` 로 기다린다(엔진 함수가 파이썬에 없어서 감쌌다).
3. 커맨드렛이 죽으면 그 `UnrealEditor-Cmd` 와 `CrashReportClientEditor` 가 남아 다음 실행을 막는다 — `Start-Process -PassThru` 로 받은 **자기 프로세스 Id 로만** 끈다. 이름으로 끄면(Stop-Process -Name …) 다른 세션의 에디터 · 측정까지 죽는다. 다른 세션이 빌드 중이면 UBT 뮤텍스 때문에 게임이 시작 단계에서 멈춘다.
4. **자동 노출**: 해 질 녘 · 어두운 곳에서 노출이 오르면 발광 색이 통째로 하얗게 밀린다(어두운 연기가 회색). 모든 이펙트 머티리얼의 발광에 `EyeAdaptationInverse` 를 곱했다 — 1.0 = 화면에서 꽉 찬 색. 불꽃 몸통은 1.5, 가산 빛은 2.5~3 이 알맞았다.
5. 가산 합성은 밝은 하늘 앞에서 흰색으로 날아간다 — 불꽃 덩이는 반투명(가장자리 짙은 붉은빛)이어야 낮에도 주황으로 읽힌다.
6. 새로 붙인 `ScaleSpriteSize` 는 곡선 모드가 기본이라 `Scale Factor` 가 숨겨져 있다 — `Scale Sprite Size Mode = Uniform` 뒤 `Uniform Scale Factor`. 열거 값은 `UEnum_Info` 로 표시 이름 → `Enum::NewEnumeratorN` 을 찾는다.
7. `Grim.Magic.Cast` 는 대상을 본 뒤 **게임 시간 0.5초** 있다 누른다 — 느린 화면은 그 직전에 켜야 순간이 맞는다.

## 다음 단계

- **불꽃 · 물 · 바람 모양 텍스처를 GPT 로**: 시트 전체가 아니라 「검은 배경 위 불꽃 혀 하나」 같은 **낱장 4~8장**을 뽑아 `image_to_alpha.py flipbook` 으로 묶는다(칸 맞춤은 코드가). 불씨 터짐의 꽃잎 모양이 이걸로 시안에 가까워질 것이다.
- ~~물줄기 · 미풍~~: 2026-11-07 볼트 빛 언어(스프라이트)로 만들었다(위 「사양 파일로 만들기」). 휘어진 리본 · 원뿔 메시나 물 왕관은 그 위에 더할 거리.
- 기본 공격 궤도 띠: 심 둘레를 도는 파티클 하나에 리본을 달거나(로컬 공간 원운동 HLSL), 고리 메시를 빙글 돌린다.
- 시전 섬광 위치를 완드 끝 **발사 순간**으로(지금은 휘두르는 도중의 완드 끝).
- 소리는 아직 엔진 기본 임시 소리다.
