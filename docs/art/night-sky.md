# 밤하늘 — 별 · 은하수 · 달 · 오로라

> 상태: **계획**(2026-12-04) — 조사 · 콘셉트 그림 · 텍스처 초안까지. 게임에는 아직 아무것도 넣지 않았다.
> 관련: [아트 방향](../spec/art-direction) · [환경 「밤 화면」](../systems/environment) · [성능 예산](../systems/performance) · [QA](../qa/survival)

사용자: 「하늘을 밤에 오로라, 은하수, 별이랑 달 같은걸 아름답게 띄우고 싶어. 방법있어?」 → 「밤하늘 시안 조사 및 사전 준비 작업만 해둬. 이미지 같은거 필요한거 있으면 만들어두고.」

**답: 된다.** 밤에만 켜지는 큰 하늘 돔 하나에 별 · 은하수 · 달 · 오로라를 모두 그린다. 돈 드는 에셋 없이 우리 텍스처로 되고, 필요한 텍스처 여섯 장은 만들어 두었다.

## 정할 것 {#choose}

| # | 정할 것 | 추천 | 까닭 |
|---|---|---|---|
| 1 [Q406](../spec/decisions#q406) | 분위기 | **나** | 별 · 은하수가 한눈에 들어오면서 땅과 탑 불빛이 안 묻힌다 |
| 2 [Q407](../spec/decisions#q407) | 오로라가 뜨는 때 | **라** | 설산에는 그곳만의 하늘이 생기고, 초원에서는 어쩌다 만나는 밤이 된다 |
| 3 [Q408](../spec/decisions#q408) | 달 크기 | **나**(4 배) | 진짜 크기는 게임 화면에서 점으로 보인다 |
| 4 [Q409](../spec/decisions#q409) | 달 모양 | **나**(여덟 밤에 한 바퀴) | 며칠 밤이 지났는지 하늘로 보인다 |
| 5 [Q410](../spec/decisions#q410) | 달 수 | **가**(하나) | 달빛이 한 방향이라 그림자와 어긋나지 않는다 |

**오픈 베타 땅에는 설산이 없다**([세계](../spec/world)). 2 번의 「라」를 골라도 오픈 베타에서는 「가끔 오는 밤」만 보이고, 「나」를 고르면 오로라가 아예 안 보인다.

### 1. 분위기

![분위기 — 가 사실적인 밤 · 나 그 사이 · 다 과장된 밤](/art/sky/1-mood.jpg)

콘셉트 그림이다. 이 텍스처로 실제로 어떻게 그려지는지는 아래 「텍스처로 그려 본 하늘」에 있다.

::: details 한 장씩 크게 보기
![가 — 사실적인 밤](/art/sky/mood-a.jpg)

![나 — 그 사이](/art/sky/mood-b.jpg)

![다 — 과장된 밤](/art/sky/mood-c.jpg)
:::

### 2. 오로라가 뜨는 때

![오로라 — 가 밤마다 어디서나 · 나 설산에서만 · 다 가끔 · 라 설산은 늘, 다른 곳은 가끔](/art/sky/2-aurora.jpg)

### 3. 달 크기

![달 크기 — 진짜 크기 · 4 배 · 10 배 · 20 배](/art/sky/3-moon-size.jpg)

### 4. 달 모양

![달 모양 — 늘 보름달 · 여덟 밤에 한 바퀴](/art/sky/4-moon-phase.jpg)

그믐에도 땅은 지금 밤만큼 밝게 둔다(추천). 달빛을 달 모양에 맞춰 줄이면 [밤 화면](../systems/environment) 기준(Q101)이 여덟 밤에 한 번 깨진다.

### 5. 달 수

![달 수 — 하나 · 둘](/art/sky/5-moon-count.jpg)

## 아트 방향 점수

[아트 방향](../spec/art-direction) 여덟 기준. ✓ 맞음 · △ 모자람 · ✗ 없음 · — 하늘과 상관없음. 콘셉트 그림끼리 견준 것이라, 게임에 넣은 뒤 같은 구도로 다시 매긴다.

| 기준 | 가 사실 | 나 사이 | 다 과장 |
|---|---|---|---|
| 고품질 모델링 | — | — | — |
| 형태 과장 | ✗ 달이 점 | ✓ | ✓ |
| 회화적 색감 | △ 색이 거의 없다 | ✓ 남색 바탕에 금빛 · 보라 | ✓ |
| 사실적 PBR | ✓ | ✓ | △ 달이 조명처럼 떠 보인다 |
| 영화 같은 조명 | △ | ✓ 탑 불빛이 주인공 | △ 달과 오로라가 탑 불빛을 이긴다 |
| 디테일한 환경 | △ 하늘이 비어 보인다 | ✓ | ✓ |
| 대기 원근 | ✓ | ✓ 산 위로 옅어진다 | △ 은하수가 지평선까지 또렷하다 |
| 판타지 미감 | ✗ | ✓ | ✓ |

## 방법 견줌

비용은 모두 **재지 않은 어림**이다(1080p, 하늘이 화면 절반).

| 무엇 | 방식 | 좋은 점 | 나쁜 점 | 어림 |
|---|---|---|---|---|
| 별 · 은하수 | **돔 재질**(추천) | 반사 · 하늘빛에도 들어간다. 안개에 자연히 묻힌다 | 돔이 보이는 동안 엔진이 하늘을 안 그려 낮 하늘빛까지 재질이 그려야 한다 | 0.1 ms 안팎 |
| 별 · 은하수 | 반투명 돔을 덧그림 | 지금 하늘을 안 건드린다 | 안개 뒤에 그려져 지평선에서 안 묻히고, 물 · 땅 반사에 안 들어간다 | 0.1 ms 안팎 |
| 별 · 은하수 | 엔진 Celestial Vault | 진짜 별 자리 · 달 모양까지 다 된다 | 베타이고 자기 시간으로 돌아 우리 시간 · 날씨와 겹친다 | 안 잼 |
| 달 | **돔 재질 안의 원반**(추천) | 크기 · 모양 · 달무리를 마음대로. 물체가 하나도 안 는다 | 노을과 만나는 때를 맞춰야 한다 | 거의 없음 |
| 달 | 따로 놓은 판 | 만들기 쉽다 | 안개 · 반사 순서를 따로 맞춰야 한다 | 거의 없음 |
| 오로라 | **돔 재질 안의 얇은 겹 쌓기**(추천) | 커튼이 솟고 겹쳐 보인다. 얼음 · 물에 비친다 | 걸음 수만큼 비싸다(20 걸음) — 안 뜨는 밤은 꺼서 0 | 0.2 ~ 0.5 ms |
| 오로라 | 돔 재질 안의 띠 무늬 | 가장 싸다 | 납작하다 | 0.05 ms |
| 오로라 | 반투명 커튼 메시 | 모양을 손으로 잡는다 | 움직이면 종이처럼 보인다([만들어 본 사람의 글](https://tonisagrista.com/blog/2024/rendering-aurorae-nebulae/)) | 겹치는 만큼 |
| 오로라 | 볼륨 안개 · 구름 | 속으로 들어갈 수 있다 | 하늘 예산 1.0 ms 를 혼자 넘기 쉽다 | 1 ms 넘음 |

## 텍스처로 그려 본 하늘 {#preview}

만들어 둔 텍스처만으로, 게임 재질에 넣을 식과 안개 계산을 그대로 써서 그린 그림이다(땅 없음, 언리얼 아님). 위부터 가 · 나 · 다.

![가](/art/sky/tex-mood-a.jpg)

![나](/art/sky/tex-mood-b.jpg)

![다](/art/sky/tex-mood-c.jpg)

## 텍스처 초안 {#textures}

![텍스처 한눈에](/art/sky/tex-sheet.jpg)

원본은 `art/sky/textures/`(LFS). 모두 우리 스크립트로 계산해 만들었다. 남의 사진 · 그림은 쓰지 않았다.

| 파일 | 크기 · 형식 | 담긴 것 | 이음매 |
|---|---|---|---|
| `T_Sky_StarTile` | 2048² RGB | R 작은 별 · G 별 색(푸름 ~ 금빛) · B 반짝이는 때 | 사방 타일 |
| `T_Sky_MilkyWay` | 4096×2048 RGBA | RGB 은하수 · A 큰 별 1,100 개. 하늘 한 바퀴 | 좌우 · 두 극 |
| `T_Sky_Moon_D` | 1024² RGBA | 달 색 · 둥근 마스크 | — |
| `T_Sky_Moon_N` | 1024² RGB | 달 굴곡(빛 방향만 돌리면 차고 기운다) | — |
| `T_Sky_Aurora` | 1024² RGB | 위에서 본 커튼 자리 · 밝은 얼룩 · 세로 빛살 | 사방 타일 |
| `T_Sky_AuroraFlow` | 512² RGB | 커튼이 흔들리는 방향 · 느린 물결 | 사방 타일 |

```powershell
python -X utf8 art/tools/make_night_sky.py
```

```powershell
python -X utf8 art/tools/night_sky_preview.py check
```

- 앞의 것은 텍스처를 다시 만든다(1 ~ 2 분, 늘 같은 그림). `stars` · `milkyway` · `moon` · `aurora` 를 붙이면 그것만.
- 뒤의 것은 크기 · 이음매 검사다. `moods` · `sheet` · `choose` 로 이 문서의 그림을 다시 만든다. `choose` 는 `art/sky/raw/` 의 콘셉트 원본이 있어야 하는데 저장소에는 안 올린다(`.gitignore`).
- 콘셉트 그림은 GPT(Codex 이미지)로 만들었다. 프롬프트와 입력 그림 목록은 `art/sky/prompts/`. 입력은 우리 그림(탑 외관 콘셉트)뿐이다.
- 분위기마다의 시작 밝기는 `night_sky_preview.py` 의 `MOODS`(cd/m²).

## 엔진과 함께 쓸 때의 순서와 함정

엔진 5.8 소스를 읽고 적었다. 그리는 순서는 **땅 · 물체 → 하늘 돔 → Sky Atmosphere → 높이 안개 → 볼류메트릭 구름 → 물 → 반투명**이다.

- **돔이 보이면 엔진은 하늘을 안 그린다**(`SkyAtmosphereRendering.cpp`). 돔 재질이 하늘빛(`SkyAtmosphereViewLuminance`)과 해 원반을 직접 그려야 한다. 그래서 돔은 **밤에만 보이게** 하고, 켜지는 순간 하늘색이 안 튀는지 본다.
- **하늘빛(Sky Light) 실시간 캡처는 하늘 돔이 있으면 돔만 찍는다.** 덕분에 오로라 색이 땅과 물에 비치지만, 밤 땅 밝기도 같이 변한다 → 밤 밝기를 다시 잰다. 캡처는 여러 프레임에 나눠 하므로 빠른 변화는 늦게 따라온다.
- **하늘 돔은 안개를 받고 대기 원근은 안 받는다.** 별은 지평선에서 자연히 묻힌다.
- **하늘을 빨리 돌리면 별에 꼬리가 생긴다**(돔은 움직임 정보를 안 남긴다). 우리 하루는 48 분이라 느리지만 확인한다.
- **구름**은 돔 위에 덮이므로 별을 저절로 가린다. 우리는 아직 볼류메트릭 구름을 안 쓴다.

### 밤 노출과 밝기

밤 화면은 노출 하한 EV −2 로 묶여 있다. 이때 **장면 밝기 0.125 cd/m² 가 흰색**이 된다(노출 보정 +1 로 본 계산 — 게임에서 확인할 것). 별은 0.1 ~ 1, 은하수는 0.04 ~ 0.2, 오로라 · 하늘 바탕은 그 아래로 잡는다. 한밤 땅은 하한보다 2.3 단계 어두워서 하늘이 조금 밝아져도 땅이 같이 어두워지지는 않는다.

### 안개와 날씨

지금 안개 값으로 계산한, 하늘빛이 남는 몫(%). 카메라가 안개 높이에 있을 때다.

| 날씨 | 지평선 위 3° | 5° | 10° | 20° | 30° | 60° | 머리 위 |
|---|---|---|---|---|---|---|---|
| 맑음 | 7 | 20 | 45 | 67 | 76 | 85 | 87 |
| 흐림 | 3 | 12 | 35 | 59 | 69 | 81 | 83 |
| 비 | 0 | 3 | 17 | 40 | 54 | 70 | 73 |
| 뇌우 | 0 | 1 | 10 | 31 | 45 | 63 | 67 |
| 눈 | 0 | 0 | 6 | 24 | 38 | 57 | 62 |
| 안개 | 0 | 0 | 1 | 10 | 21 | 40 | 45 |

- **비 오는 밤에도 머리 위 별이 73 % 남는다.** 안개만으로는 안 가려지니 날씨마다 「별이 보이는 정도」 값이 따로 있어야 한다.
- 먼 안개 「라」(맑은 날 상한 85 %)가 들어가 있어, 맑은 날은 지평선에서도 별빛이 15 % 남는다. 4° 아래에서만 차이가 나고, 바다 수평선 별이 조금 더 보인다.

## 게임에 넣는 계획 {#plan}

> 상태: **계획** — 코드 · 에셋 · 설정 없음. 이름은 만들 때 바뀔 수 있다.

`Source/` 와 `Config/` 의 환경 부분을 고치는 다른 세션이 없을 때 시작한다.

1. **에셋**: 텍스처 여섯 장을 `Content/Grimoire/Environment/Sky/` 로 가져오고, 하늘 재질 `M_Sky_Night`(Unlit · Opaque · IsSky)와 돔 메시를 스크립트로 만든다. 텍스처 메모리 약 20 MB.
2. **하늘 컨트롤러** `GrimSkyController`: 돔 컴포넌트 하나를 더해 밤 섞임(`GetNightBlend`)이 0 보다 클 때만 보인다. 낮과 실내는 비용 0, 낮 · 노을 하늘은 지금 그대로.
3. **설정**(`DefaultGame.ini` 환경 절): `NightSkyStarIntensity` · `NightSkyMilkyWayIntensity` · `MoonAngularDiameterDegrees`(2.1) · `MoonPhaseDays`(8) · `AuroraIntensity` · `AuroraNightChance`.
4. **날씨**: `FGrimWeatherProfile` 에 `StarVisibility` — 맑음 1 · 흐림 0.25 · 비 · 눈 · 안개 · 뇌우 · 모래폭풍 0. 오로라와 달도 같이 가린다.
5. **하늘 회전**: `TotalDays` 의 소수부로 은하수를 밀어 하루에 한 바퀴. 달은 지금 달빛 방향(`GetMoonDirection`)에 그린다.
6. **달 모양**: `TotalDays` ÷ 8 의 나머지. 달빛 세기는 안 바꾼다.
7. **오로라**: 날짜 번호로 계산한 난수로 「오늘 뜨는 밤인가」를 정하고, 설산 기후 지역 안이면 늘 켠다.
8. **멀티**: 게임 시각은 이미 모두에게 같으니 각자 계산하면 같은 하늘이 된다. 새로 복제할 값이 없다.

| 확인 | 방법 | 합격 |
|---|---|---|
| 계산 | 자동화 테스트 `Grimoire.Environment.Sky.NightSky`(예정) — 달 모양 · 오로라 밤 · 회전이 같은 시각에 같은 값, 자정에 안 튐 | 통과 |
| 값 고르기 | 콘솔 `Grim.Sky.Set <속성> <값>` | 게임 안에서 바로 바뀜 |
| 그림 | `shoot_night.ps1` 같은 자리 전 · 후 | 낮 · 노을은 ±4, 밤 땅 밝기도 지금 기준 안 |
| 성능 | `Scripts/Perf/measure.ps1 -Only Render` 낮 · 밤 · 오로라 밤 | 하늘 · 안개 · 물 합계 1.0 ms 안 |
| 2인 | 두 화면의 같은 시각 | 달 모양 · 오로라가 같다 |

예산을 넘으면 오로라 걸음 수를 20 → 12 로 줄이고, 그래도 넘으면 띠 무늬로 바꾼다.

## 받아 쓸 수 있는 자료(후보) {#sources}

**하나도 받지 않았다.** 우리 텍스처로 충분하다고 보지만, 실제 하늘 사진이 낫다면 첫 줄이 가장 좋다.

| 이름 | 무엇 | 값 · 라이선스 | 크레딧 |
|---|---|---|---|
| [NASA Deep Star Maps 2020](https://svs.gsfc.nasa.gov/4851/) | 은하수 · 별 파노라마(4K ~ 64K) | 무료. NASA 자료는 대체로 저작권 없음([지침](https://www.nasa.gov/nasa-brand-center/images-and-media/)), 로고 금지 | 「NASA/Goddard Space Flight Center Scientific Visualization Studio」 + ESA/Gaia/DPAC |
| [NASA CGI Moon Kit](https://svs.gsfc.nasa.gov/4720/) | 달 색 · 높이 | 위와 같음 | 「NASA's Scientific Visualization Studio」 |
| [ESO 은하수 파노라마](https://eso.org/public/images/eso0932a) | 은하수 사진 6000×3000 | 무료, [CC BY 4.0](https://www.eso.org/public/copyright/) | **필수** 「ESO/S. Brunier」 |
| [Volumetric Aurora](https://www.fab.com/listings/57cba704-cfa8-4014-b6c2-b582822ce3fc) | Fab 오로라 | 무료. 라이선스 · 지원 버전 미확인 | 미확인 |
| [Aurora Borealis](https://www.fab.com/listings/b1f24da1-5cf1-48ea-9f6c-311592b71c6c) | Fab 오로라 | 46,079원 | 미확인 |
| [Stylized Dynamic Sky](https://www.fab.com/listings/75c76ecf-a0ef-43dc-b9d0-184fc1c53550) | Fab 하늘 전체 | 32,910원. 우리 하늘 컨트롤러와 겹친다 | 미확인 |
| [Ultra Dynamic Sky](https://www.fab.com/listings/84fda27a-c79f-49c9-8458-82401fb37cfb) | Fab 하늘 전체 | 65,833원. 위와 같음 | 미확인 |

## 아직 확인 못 한 것

- 게임 안에서 본 적이 없다. 그림은 콘셉트와 계산 그림뿐이다.
- GPU 비용은 모두 어림이다.
- 노출 보정 +1(흰색 0.125 cd/m²)은 엔진 기본값으로 본 것이다.
- 돔이 켜지고 꺼지는 순간 하늘색이 이어지는지, 하늘빛 캡처가 밤 땅 밝기를 얼마나 바꾸는지.
- 볼륨 오로라 논문(Lawlor · Genetti 2011)은 접속이 안 돼 원문을 못 읽었다. 위 블로그에 실린 설명으로 적었다.

## 출처

- 엔진 5.8 소스: `Material.h`(IsSky) · `SkyAtmosphereRendering.cpp` · `ReflectionEnvironmentRealTimeCapture.cpp` · `DeferredShadingRenderer.cpp` · `PostProcessEyeAdaptation.cpp` · `HeightFogCommon.ush`
- Epic 문서: [Sky Atmosphere](https://dev.epicgames.com/documentation/en-us/unreal-engine/sky-atmosphere-component-in-unreal-engine) · [Sky Lights](https://dev.epicgames.com/documentation/en-us/unreal-engine/sky-lights-in-unreal-engine) · [Celestial Vault](https://dev.epicgames.com/documentation/en-us/unreal-engine/celestial-vault-plugin-for-unreal-engine) · [Volumetric Cloud](https://dev.epicgames.com/documentation/en-us/unreal-engine/volumetric-cloud-component-in-unreal-engine)
- 오로라: [Toni Sagristà 블로그](https://tonisagrista.com/blog/2024/rendering-aurorae-nebulae/)
