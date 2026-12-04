# 환경 · 날씨 시스템

> 스펙: [세계 · 환경](../spec/world) (R04)
>
> 상태: M1 · M2(갈래 W) 구현됨(2026-11-06 코드 대조), 밤 화면(Q101) 2026-11-18. 코드 `Source/Grimoire/Environment/`.

## 시간 `UGrimTimeOfDaySubsystem`

구현: `Source/Grimoire/Environment/GrimTimeOfDaySubsystem.h`, 복제 `Source/Grimoire/Environment/GrimTimeOfDayReplicator.h`, 순수 계산 `Source/Grimoire/Environment/GrimTimeOfDayMath.h`, 설정 `Source/Grimoire/Environment/GrimEnvironmentSettings.h`.

- `UTickableWorldSubsystem`(게임 · PIE 월드). 시각은 누적 일수 `TotalDays` — 정수부 = 날짜(`GetDayIndex`), 소수부 = 하루 비율(`GetTimeOfDay`, 0 = 자정, 0.5 = 정오).
- **복제**: 서버가 `OnWorldBeginPlay` 에서 보이지 않는 `AGrimTimeOfDayReplicator`(`AInfo`, 항상 관련)를 만들고 스냅숏 `FGrimTimeSnapshot { TotalDays, ServerSeconds, DayLengthSeconds, DayRatio }` 를 복제한다. 기반 GameState 는 고치지 않는다.
- **진행 · 외삽**: 모두가 같은 식 `TotalDays = 스냅숏.TotalDays + (GameState 서버 월드 시각 − 스냅숏.ServerSeconds) / 하루 길이` 로 계산한다(`FGrimTimeOfDayMath::ExtrapolateTotalDays`). 서버는 `ResyncIntervalSeconds`(10초)마다 · 시각을 바꿀 때 스냅숏을 새로 찍는다. 클라이언트는 새 스냅숏과 5초 이내로 어긋나면 차이를 `ClientCorrectionSeconds`(1초) 동안 지수로 메우고, 더 크면(시각 설정) 바로 맞춘다.
- 설정 `UGrimEnvironmentSettings`(`DefaultGame.ini` 의 `[/Script/Grimoire.GrimEnvironmentSettings]`): `DayLengthMinutes` 48(Q6 확정), `DayRatio` 0.625, `StartTimeOfDay` 0.3(07:12). 낮은 정오를 가운데로 둔다 → 해돋이 04:30, 해넘이 19:30.
- 이벤트(서버 · 클라이언트가 각자 자기 시각으로): `OnNightBegin` · `OnNightEnd` · `OnHourChanged(Hour)`. 시작 직후 · 시각 점프 직후에는 내지 않는다.
- 서버 전용 `SetTimeOfDay(0~1)` · `SetDayLengthMinutes`. 콘솔 `grim.Time.Set <시>` · `grim.Time.DayLength <분>`(서버 창에서).

## 하늘 `AGrimSkyController`

구현: `Source/Grimoire/Environment/GrimSkyController.h`.

- 레벨에 하나 놓는다(배치 스크립트 `Scripts/Tutorial/tower_greybox.py` · `Scripts/Terrain/build_openbeta.py` · `Scripts/Integration/place_m1_props.py` 가 `Sky` 로 놓는다). 자기 컴포넌트로 해 · 달 Directional Light(대기 태양 인덱스 0 · 1), Sky Atmosphere, Sky Light(실시간 캡처), Exponential Height Fog 를 가진다 — 레벨의 다른 해 · 하늘 · 안개는 뺀다. 복제하지 않고 각 머신이 서브시스템 시각으로 틱마다 갱신한다.
- 해 궤도 각 `GetSunAngleDegrees`: 해돋이 0° → 정오 90° → 해넘이 180° → 자정 270°(낮 · 밤이 각자 반 바퀴). 궤도는 `SunriseYawDegrees` 에서 떠서 `OrbitTiltDegrees` 만큼 기운 천정을 지난다. 달은 해의 맞은편.
- 밝기: 해 · 달은 지평선 근처 `HorizonFade` 에서 부드럽게 켜지고 꺼진다(`SunIntensity` 10 lux, `MoonIntensity` 0.4 lux). Sky Light 는 낮 1 · 밤 0.25. 해 세기 · 하늘빛은 낮 섞임 `FGrimTimeOfDayMath::GetDayBlend`(해 높이의 사인이 −`HorizonFade` → +`HorizonFade` 로 오르는 동안 스무스스텝), 달 세기 · 밤 화면은 밤 섞임 `GetNightBlend`(해가 지평선에서 2 × `HorizonFade` 아래로 내려가는 동안 스무스스텝 — 해넘이 순간에는 0)를 따른다.
- **노을 늘이기**(아트 톤 2차, 2026-12-01 — [아트 톤 2차 「1」](../art/art-tone-pass2)): 화면 전용. 낮 동안 해 높이 각을 정오에서 떨어진 정도 x(0 ~ 1)로 보고 `lerp(x, sin(x · π/2), HorizonLinger)`(기본 0.6)로 바꿔, 해가 지평선 가까이에서 40 % 속도로 움직인다(노을빛 시간 약 1.8 → 4.5분, 한낮은 조금 빨라짐). 해돋이 · 해넘이 시각, 밤 판정, `GetSunAngleDegrees`(시간 서브시스템 · 테스트)는 그대로. 해가 `SunsetElevationDegrees`(12°)보다 낮으면 높이 안개의 해 쪽 산란 색을 맵 값에서 `SunsetInscatteringColor`(1.1, 0.5, 0.18)로 섞는다(지평선에서 가장 세게, 값이 바뀔 때만 안개에 넣는다). 같은 노을 섞임으로 하늘빛 세기에 `SunsetSkyLightBoost`(코드 2.2, L_OpenBeta 맵 값 4)를 곱하고 색을 `SunsetSkyLightColor`(푸른 녹색)로 섞는다 — 실시간 캡처 하늘이 어두워져 그늘 땅이 까맣게 꺼지지 않게.
- **그림자 캐시**: 해 · 달 빛은 방향이 `SunRotationStepDegrees`(기본 0.1°, 48분 하루면 약 0.8초) 넘게 바뀔 때만 돌린다 — 방향광이 돌 때마다 가상 섀도 맵 캐시가 통째로 무효가 된다(GPU 그림자 2 ~ 2.6 ms → 0.4 ~ 0.6 ms, [성능](./performance#측정-기록)). 콘솔 `Grim.Sky.SunRotationStep <도>`(0 = 매 프레임).
- **밤 화면**은 아래 절. 에디터에서는 `PreviewTimeOfDay` 로 미리 본다(밤 화면도 같이 걸린다). 날씨 연출은 아래 「날씨 — 연출」. 볼류메트릭 구름 · 젖음 머티리얼 · 바람(풀 · 나무)은 아직 없다.

### 화면 톤 — L_OpenBeta 값 (2026-11-30, 마법탑 3판 아트 톤)

하늘 컨트롤러 코드는 그대로 두고, L_OpenBeta 에 놓인 인스턴스의 컴포넌트 값만 `Scripts/Environment/world_look.py` 가 바꾼다(처음 값은 `world_look_prev.json`, 되돌리기 `GRIM_WORLD_LOOK_REVERT=1`): 높이 안개 밀도 0.02 → 0.024 · 시작 거리 20 m · 해 쪽 산란(따뜻하게 약하게, 안개 산란 밝기는 0 그대로 — 하늘 대기가 색을 준다), 대기 원근 거리 ×2, 해 빛줄기 블룸(라이트 샤프트). 볼륨 안개는 켜지 않았다. 그리고 전역 색 보정 볼륨(무한, 우선순위 −1 — 밤 화면 `NightLook` · 탑 실내 볼륨이 위): 밝은 곳 따뜻 · 그림자 푸름 · 채도 +6 % · 대비 +4 % · 필름 토 0.6 · 비네트 0.35. 밤 노출 하한은 건드리지 않는다. 자세한 까닭 · 그림은 [마법탑 실내 「무드 조명 기준」](../art/tower-interior#무드-조명-기준). 2차(2026-12-01, `GRIM_WORLD_LOOK_PASS2` 기본 켬): 안개 밀도 0.032 · 높이 감쇠 0.16 · 시작 30 m · 안개 산란 옅은 하늘빛 · 대기 원근 ×3.5, 색 보정 볼륨에 회화풍 LUT `T_Grim_GradeLUT`(`art/tools/make_grade_lut.py` — 원색 초록 누르기 · 분할 톤 · 부드러운 S 곡선, 세기 0.85, 채도는 LUT 가 맡아 1).

### 먼 안개 — 수평선 {#far-fog}

맑은 날에는 높이 안개가 아무리 멀어도 **85 % 까지만** 가린다(Q392 「라」, 2026-12-04). 땅 쪽 안개는 그대로 두고, 해질녘에 바다와 하늘이 한 색으로 섞여 안 보이던 수평선만 보이게 한다. 탑 앞 높이에서 약 890 m 안쪽은 상한이 없을 때와 똑같다.

- 날씨가 안개를 더하면(`FogDensityAdd`) 상한을 푼다: 맑음 85 % → 흐림 89 % → 비 · 눈 · 안개 100 %. 안 풀면 안개 낀 날에 먼 언덕이 비친다. 계산은 `FGrimWeatherMath::GetFogMaxOpacity`, 적용은 `AGrimSkyController::ApplyWeather`(화면 전용, 복제 없음).
- 값은 `DefaultGame.ini` `[/Script/Grimoire.GrimEnvironmentSettings]` 의 `ClearFogMaxOpacity`(1 이면 예전과 같다) · `FogCapReleaseDensity`. 맵에는 저장하지 않는다. 하늘 컨트롤러가 있는 모든 맵에 걸린다.
- 게임 안에서 견주기: `Grim.Sky.Set ClearFogMaxOpacity 1`(예전) ↔ `0.85`. 그림과 다른 안은 [먼 안개 시안](../art/tower-redesign#fog-draft).

### 밤 화면 (Q101 · BUG-008, 2026-11-18)

목표: **달빛 아래 땅 · 나무 · 캐릭터 윤곽이 또렷하고 색은 많이 빠진 밤**(호그와트 레거시 밤 정도), 횃불 · 모닥불 · 불 마법 곁은 확실히 밝게. 낮 · 해질녘 · 등불 켠 실내는 그대로.

- **원인**: 자동 노출 범위가 엔진 기본(`r.DefaultFeature.AutoExposure.ExtendDefaultLuminanceRange=True` → EV100 −10 ~ 20)이라, 달빛(0.4 lux)만 받는 장면을 해 뜬 낮(10 lux)과 같은 밝기까지 끌어올렸다 — 밤이 낮처럼 보였다. 자동 노출을 끄면 반대로 캄캄했다.
- **고친 방법**: `AGrimSkyController` 의 무한 범위 후처리 컴포넌트 `NightLook`(`UPostProcessComponent`, `bUnbound`). 틱마다 `ApplyNightLook(밤 섞임)` 이 값을 정한다.
  - **밤 섞임** `FGrimTimeOfDayMath::GetNightBlend` 는 **해가 지평선 아래로 내려간 뒤에야** 오른다 — 해 높이 사인 0 에서 0, −2 × `HorizonFade`(−0.16, 해가 약 10° 아래 · 48분 하루에서 해넘이 뒤 약 1분)에서 1(스무스스텝). 달 세기도 같은 값을 따른다.
  - **낮 · 해넘이 순간(섞임 0)에는 가중치 0** → 엔진이 이 후처리를 건너뛴다(낮 · 노을 화면은 그대로).
  - 해가 진 뒤에는 가중치 1 로 걸고 값을 **직접** 섞는다: 노출 하한 = `TwilightExposureMinEV100` → `NightExposureMinEV100`, 채도 = 1 → 밤 값. 해넘이 노출 하한은 해넘이 장면의 평균 노출(큰길에서 EV100 약 −5.3)보다 조금 낮아 넘어가는 순간 화면이 튀지 않는다.

| 시각(큰길 200 m) | 장면 평균 EV100 · 전 | 노출 하한 · 후 |
|---|---|---|
| 한낮 0.45 | +0.8 | 걸지 않음 |
| 해 낮음 0.80 | −4.0 | 걸지 않음 |
| 해넘이 0.8125 | −5.3 | 걸지 않음 |
| 막 진 뒤 0.819 | −6.5 | 약 −4.7 |
| 어스름 0.83 | −5.2 | 약 −2.3 |
| 한밤 0.02 | −4.3 | −2 |

  (`ShowFlag.VisualizeHDR 1` 로 읽은 값. 하한이 장면보다 높을수록 그만큼 어둡게 보인다 — 한밤은 약 2.3 EV, 다섯 배쯤 어둡다.)
- 처음 시도에서 밟은 것(2026-11-18):
  - 밤 섞임을 「1 − 낮 섞임」(지평선에서 절반)으로 했더니 30° 로 올린 달이 지는 해와 같이 켜져 노을이 하얗게 떴다(시험 그림 평균 밝기 93 → 152).
  - 노출 하한을 엔진 가중치에 맡기면(−10 에서 선형) 어스름 초반에는 거의 묶이지 않아, 막 진 뒤(EV100 −6.5) 장면을 자동 노출이 한낮처럼 끌어올렸다(밝기 126, 노을 89 보다 밝음).
- **거는 값**(`UGrimEnvironmentSettings` 「Night」 = `Config/DefaultGame.ini` `[/Script/Grimoire.GrimEnvironmentSettings]`):

| 키 | 값 | 뜻 |
|---|---|---|
| `NightExposureMinEV100` | −2 | 밤 자동 노출 **하한**. 장면이 이보다 어두우면 더 끌어올리지 않는다 → 달빛 장면은 어두운 채로 남는다. 이보다 밝은 곳(등불 켠 탑 안 · 모닥불 곁)은 하한에 닿지 않아 예전처럼 자동 노출이 맞춘다. 낮추면 밤이 밝아지고 올리면 어두워진다(1 = 두 배) |
| `TwilightExposureMinEV100` | −5.5 | 해가 막 진 때의 노출 하한 — 밤 섞임을 따라 위 값으로 오른다 |
| `NightSaturation` | 0.85 | 밤 화면 전체 채도 |
| `NightShadowSaturation` | 0.4 | 어두운 영역 채도 — 달빛만 받는 땅 · 나무는 색이 빠지고, 불빛을 받은 밝은 곳은 색이 남는다 |
| `NightShadowsMax` | 0.3 | 「어두운 영역」으로 치는 밝기 상한(노출 뒤 선형 밝기, 중간 회색 0.18 · 엔진 기본 0.09) |

- **실내는 뺀다**: 카메라 위가 막혔고(날씨의 지붕 판정 `IsSheltered` 와 같은 30 m 위 트레이스) 둘레 수평 `IndoorProbeDirections`(8) 방향 중 `IndoorWallsRequired`(6) 이상이 `IndoorProbeDistance`(40 m) 안에서 막히면 실내 — 밤 섞임에 (1 − 실내 정도)를 곱한다. 판정은 `IndoorProbeIntervalSeconds`(0.25초)마다, 실내 정도는 `IndoorBlendSeconds`(1초) 동안 옮겨 간다(문을 드나들 때 튀지 않게). **감지용 상자는 지붕 · 벽으로 치지 않는다**(2026-12-03, `UGrimWeatherSubsystem::IsCoverBetween`): 전투 금지 구역 상자 안에서 쏜 선은 곧바로 그 상자에 맞아, 마법탑 테라스 전체가 실내로 세어지고 밤이 낮처럼 밝았다. 비 · 눈을 피하는 판정도 같은 함수를 쓴다. 처음엔 실내도 묶여 등불 켠 탑 홀이 밤에 어두워졌다(평균 밝기 154 → 138, 낮은 158 그대로) — 홀의 장면 노출이 밤 하한(−2)보다 조금 낮았다. 나무 아래는 지붕은 있어도 둘레가 트여 바깥으로 남는다. 트레이스는 로컬 화면에서만(전용 서버 없음) 1초에 9 × 4 번.
- **달빛 최저 높이** `MoonMinElevationDegrees`(하늘 컨트롤러, 기본 30°): 달은 해의 맞은편이지만 이보다 낮으면 같은 방위에서 이 높이로 비춘다(`FGrimTimeOfDayMath::GetMoonDirection`). 해가 막 진 뒤 · 뜨기 전에는 맞은편 달이 지평선에 붙어 빛이 땅을 스치기만 해서, 노출 하한을 묶자 해질녘이 한밤보다 훨씬 캄캄해졌다(시험 그림 평균 밝기 2.5 대 42). 달 원반도 그 높이에 보인다.
- 달빛 · 밤 하늘빛 세기(`MoonIntensity` 0.4 lux · `NightSkyLightIntensity` 0.25)와 안개는 바꾸지 않았다 — 밤 밝기는 노출 하한으로 맞춘다.
- **불빛**: 마른 풀(60 cd) · 양초(15 cd)는 값 그대로, 모닥불은 Q298 에서 50 cd · 6 m 로 낮췄다(아래 「바탕 노출 · 밤 국소 노출 · 모닥불 불빛」 — 120 cd 는 곁 땅이 하얗게 날아갔다). 예전에는 자동 노출이 밤 장면을 낮만큼 올려 불빛이 하얗게 날아갔고, 이제는 어두운 둘레 속에서 불 곁만 밝다.
- 복제 없음(클라이언트 화면 전용). 전용 서버에서는 값만 들고 아무 일도 없다.
- 값 고르기: 콘솔 `Grim.Sky.Set <속성> <값>`(개발 빌드, 이 프로세스에만) — 환경 설정의 속성이면 거기에, 아니면 하늘 컨트롤러 속성(`MoonIntensity` 등)에 넣는다. 화면은 `Scripts/Environment/shoot_night.ps1`(낮 · 해질녘 넷 · 밤 · 불씨 · 탑 앞 · 모닥불 · 탑 안 밤 · 낮을 같은 자리에서, `-Tag` 로 전후를 나눠 · `-ExtraCmds` 로 값을 바꿔 · 장면마다 평균 밝기를 출력). 노출 값은 `-ExtraCmds "ShowFlag.VisualizeHDR 1"` 로 그림에 찍힌다 — [QA — 생존](../qa/survival#밤-화면-q101).
- 테스트 `Grimoire.Environment.Sky.NightBlend`: 낮 · 해넘이 순간 0 · 밤 1 · 하루를 0.6초 간격으로 걸어 섞임이 한 번에 5 % 넘게 튀지 않음 · 낮은 달 최저 높이로 올림 · 해넘이 노출 하한 ≤ 밤 노출 하한 · 노출 하한이 엔진 기본보다 높음.

### 밤하늘 — 별 · 은하수 · 달 둘 · 오로라 {#night-sky}

밤에만 켜지는 하늘 돔 하나가 다 그린다(Q406 ~ Q417 · Q426 · Q427, 2026-12-04). 구현: `Source/Grimoire/Environment/GrimNightSkyDome.h`(`UGrimNightSkyDome`), 순수 계산 `Source/Grimoire/Environment/GrimNightSkyMath.h`. 텍스처 · 식 · 정한 까닭은 [밤하늘](../art/night-sky).

- **어디서 생기나**: `AGrimSkyController` 가 게임을 시작할 때 만든다. 맵에 저장하지 않으므로 하늘 컨트롤러가 있는 모든 맵에 나온다. 전용 서버는 안 만든다.
- **언제 보이나**: 밤 섞임 × 날씨의 `StarVisibility` 가 0 보다 클 때만. 낮과 비 오는 밤에는 숨겨서 비용이 0 이다. 돔이 보이는 동안 엔진은 하늘을 안 그리므로 재질이 대기 빛도 그린다.
- **재질 둘**: `Content/Grimoire/Environment/Sky/MI_Sky_Night` · `Content/Grimoire/Environment/Sky/MI_Sky_NightAurora`. 오로라 계산은 정적 스위치 뒤에 있어서 안 뜨는 밤에는 셰이더에 아예 없다.
- **오로라가 뜬 밤**: 오로라가 켜지는 만큼 은하수 · 별을 `AuroraNight…` 값으로 낮춘다. 뜨는 밤은 밤 번호로 정해져 모두에게 같고, 확률은 선 곳(큰 구역 → 기후 지역 → 기본)의 `SkyLooks` 줄이 정한다. 걸어서 넘어가면 `SkyLookBlendSeconds` 에 걸쳐 바뀐다.
- **달**: 큰 달은 달빛 방향 그대로다. 작은 붉은 달은 빛이 없다. 엔진이 그리던 달 원반은 껐다 — 비 오는 밤에 흰 점으로 남았다.
- **멀티**: 복제하지 않는다. 각자 게임 시각으로 계산해 같은 하늘을 본다.
- **하늘 바탕** `NightAirColor`: 달빛 받은 대기 빛을 짙은 남색으로 누른다. 하늘빛 캡처에는 원래 빛을 넣어 땅 밝기가 안 바뀐다.
- **밤 안개 빛** `NightFogGlowScale` 0.25(Q427): 맵 안개가 스스로 내는 빛은 낮밤이 같아서 밤 노출에서는 하늘을 회색으로 덮는다. 맑은 밤에만 줄인다 — 흐리거나 비 오는 밤은 `StarVisibility` 만큼만 줄거나 안 준다. 안개의 짙기와 상한은 안 건드린다.
- **밤 구름** `ClearNightCloudOpacity` 0.06(Q430): 하늘 구름 카드 12 장은 빛을 받는 재질이라 밤하늘보다 밝다. 맑은 밤에만 거의 안 보이게 하고 낮 · 흐린 밤 · 비 오는 밤은 그대로 둔다. `AGrimSkyController` 가 `Content/Grimoire/Environment/MPC_Environment` 의 `CloudOpacity` 를 바꾸고 `M_Dress_CloudCard` 가 읽는다(맵은 안 바뀐다).
- **값**: `DefaultGame.ini` `[/Script/Grimoire.GrimEnvironmentSettings]` 의 「밤하늘」 줄. 날씨마다의 `StarVisibility` 는 `[/Script/Grimoire.GrimWeatherSettings]`. 오로라 커튼의 높이 · 굽이 · 걸음 수는 재질 `M_Sky_Night` 의 파라미터다. 띠가 되감기는 모양은 텍스처 `T_Sky_Aurora`(`art/tools/make_night_sky.py` 의 `_meander`), 띠가 뻗는 방향은 `AuroraYaw`, 먼 커튼을 누르는 정도는 `AuroraFar` 다.
- **에셋 만들기**: `Scripts/Environment/make_night_sky_assets.py` 가 `art/sky/textures/` 를 가져오고 재질을 짠다. 은하수를 바꾸면 이것만 다시 돌린다.
- **보기 · 재기**: `Scripts/Environment/shoot_night_sky.ps1`(장면마다 그림, `-Fog` 안개 빛 견줌, `-Clouds` 밤 구름 견줌, `-Perf` GPU 시간) · `Scripts/Environment/net_check_sky.ps1`(2인 같은 하늘). 콘솔은 [테스트 치트](../dev/cheats)의 `Grim.Sky.*`. 테스트 `Grimoire.Environment.Sky.NightSky`.

### 바탕 노출 · 밤 국소 노출 · 모닥불 불빛 (Q298 「어두운 곳의 자동 노출」, 2026-12-02)

사용자 「어두운 곳의 자동 노출도 같이봐.」(메인 전달). 이펙트 한눈에 보드([마법 이펙트 한눈에](./magic-fx-showcase))의 어두운 방에서 본 것: 불 없는 방을 자동 노출이 끌어올려 화면이 **푸른 회색**으로 밝아지고(이펙트가 하얗게 바램), 불이 꺼지면 노출이 따라올 때까지 **몇 초 새까맣다가**, 다시 켜면 몇 초 **하얗게 날아갔다**. 밤 모닥불 곁은 땅이 모래색 투광등처럼 날아갔다.

- **어디서 정해지나(고치기 전)**: 밤 바깥만 위 `NightLook` 이 하한을 걸었다. 낮 · 실내(밤 화면을 빼는 그 판정)는 **엔진 기본** — 하한 EV100 −10(끝없이 끌어올림) · 따라오는 속도 밝아질 때 3 · 어두워질 때 1 EV/초. 탑 실내만 맵 볼륨(하한 −1.2, `Scripts/Tutorial/tower2_apply.py`). 맵은 건드리지 않았다(L_OpenBeta 저장 안 함) — 코드와 ini 로 푼다.
- **바탕 노출** `AGrimSkyController::BaseLook`(무한 범위 후처리, 우선순위 −10 — 밤 화면 · 맵 색 보정 볼륨(−1) · 탑 실내 볼륨(5)이 정한 값은 그대로 이긴다), 틱마다 `ApplyBaseLook(실내 정도)`:
  - **실내 노출 하한** `IndoorExposureMinEV100` = −4 를 **실내 정도만큼** 건다(`FGrimTimeOfDayMath::GetIndoorExposureMin` — 바깥 0 = 엔진 −10, 실내 1 = −4). 바깥에도 걸면 해넘이 장면(EV100 약 −5.3)이 어두워져 노을 화면이 바뀌어(하한 −5.5 로도 어두운 방은 여전히 푸른 회색이었다) 실내에만 걸었다. −3 은 꺼진 방이 평균 밝기 8 로 거의 캄캄, −4 는 20 으로 윤곽이 보인다.
  - **따라오는 속도** `ExposureSpeedUp` 4 · `ExposureSpeedDown` 3(EV/초, 어디서나). 3 · 6 판도 견줬다 — 6 은 불씨 섬광 같은 짧은 빛에 화면이 덜컥이기 쉬워 4 로.
- **밤 국소 노출** `NightHighlightContrast` = 0.6: 밤 화면(`NightLook`)에 `LocalExposureHighlightContrastScale` 을 밤 섞임만큼(1 → 0.6). 장면 전체 노출 · 밤 하한은 그대로라 달빛 장면의 어둡기는 바뀌지 않고, 불 곁처럼 한 곳만 아주 밝은 자리만 누른다. 1.0(끔)은 고치기 전과 같은 숫자, 0.4 는 불 곁이 납작해 0.6.
- **모닥불 불빛**: 원인은 노출이 아니라 빛 — 120 cd · 감쇠 15 m 라 1 m 앞 땅이 달빛의 약 300 배였다. 빛 값을 데이터로 뺐다: `AGrimElementalObject`(`UCLASS(Config = Game)`)의 `LightCandelaPerIntensity` · `LightAttenuationRadius` · `LightColor`(`Config`, 종류별 절 — 생성자 값이 기본, `BeginPlay` 에서 반경 · 색을 건다). `[/Script/Grimoire.GrimCampfire]` 50 cd · 600 cm · (1, 0.36, 0.08). **빛만**이다 — 생존의 열 반경 `HeatSourceRadius`(600) · 조리 판정과는 따로. 양초 · 마른 풀은 그대로.

| 거는 값(`Config/DefaultGame.ini`) | 값 | 뜻 |
|---|---|---|
| `IndoorExposureMinEV100` | −4 | 실내 노출 하한 — 불 없는 어두운 방 · 동굴을 끝없이 끌어올리지 않는다. 낮추면 꺼진 방이 밝아진다 |
| `ExposureSpeedUp` · `ExposureSpeedDown` | 4 · 3 | 노출이 따라오는 속도(EV/초) — 밝은 데로 · 어두운 데로 |
| `NightHighlightContrast` | 0.6 | 밤 국소 노출 하이라이트 대비(1 = 그대로) |
| `[/Script/Grimoire.GrimCampfire]` `LightCandelaPerIntensity` · `LightAttenuationRadius` · `LightColor` | 50 · 600 · (1, 0.36, 0.08) | 모닥불 빛 세기(불꽃 세기 1 당 cd) · 닿는 반경(cm) · 색 |

| 측정(어두운 방 — `Scripts/MagicFX/fx_showcase.py` 의 `exposure` 장면, 0.25초마다 한 장) | 전 | 후 |
|---|---|---|
| 불을 끈 뒤 최종 밝기 ±10 % 안에 들기까지 | 10.5초(3초 새까맣다가 푸른 회색으로) | 2.25초 |
| 꺼진 방 평균 밝기(0~255) | 121(켰을 때 59 보다 밝다) | 20 |
| 다시 켤 때 하얗게 날아가는 동안 | 2.0초(가장 밝을 때 253) | 1.0초 |

| 측정(L_OpenBeta, 저장 안 함 — `shoot_night.ps1`) | 전 | 후 |
|---|---|---|
| 낮 큰길 · 해넘이 · 어스름 · 밤 초원 · 불씨 · 탑 앞 · 탑 안 밤/낮 평균 밝기 | 161 · 131 · 68 · 76 · 76 · 101 · 85 · 92 | 161 · 131 · 67 · 75 · 75 · 100 · 85 · 92(±1) |
| 밤 모닥불 곁: 평균 밝기 · 날아간 화소(밝기 ≥ 250, HUD 줄 뺌) | 149 · 14.4 % | 0.6 만 140 · 3.1 % → 0.6 + 불빛 121 · 0.3 % |

![어두운 방 — 불을 끄고 켤 때 평균 밝기(전 · 후)](/fx-showcase/q298-fix/exposure.jpg)

![모닥불 곁 — 전 · 국소 노출 0.6 만 · 0.6 + 불빛 두 판](/fx-showcase/q298-fix/campfire.jpg)

![실제 장면 아홉 — 전 · 후(밤 기준 그대로)](/fx-showcase/q298-fix/night-scenes.jpg)

- 값 고르기: `Grim.Sky.Set IndoorExposureMinEV100 -3` 등(환경 설정 속성, 이 프로세스에만). 모닥불 빛은 실행 인자 `-ini:Game:[/Script/Grimoire.GrimCampfire]:LightCandelaPerIntensity=70` — `shoot_night.ps1 -ExtraArgs "…"`.
- 테스트 `Grimoire.Environment.Sky.NightBlend` 에 더함: 실내 노출 하한이 엔진 기본보다 높다 · 바깥(실내 0)은 엔진 −10 · 실내 1 은 설정값 · 반쯤은 사이 · 따라오는 속도는 양수.
- QA [QA-SUR-071 ~ 075](../qa/survival#어두운-곳의-자동-노출-q298).

## 기후 지역 `AGrimClimateRegionVolume` + 기후 표

구현: `Source/Grimoire/Environment/GrimClimateRegionVolume.h`, 행 구조체 · 등급 `Source/Grimoire/Environment/GrimClimateTypes.h`.

- **기후 표** `Content/Grimoire/Data/ClimateRegions.csv`(행 구조체 `FGrimClimateRow`, 행 이름 = 지역 id). 런타임에 CSV 를 DataTable 로 읽는다(반응 규칙표와 같은 방식, `Grimoire/Data` 는 패키징 때 함께 간다). 설정 `ClimateTableAsset` 을 주면 DataTable 에셋을 대신 쓴다. 표가 없거나 기본 지역 행이 없으면 환경 설정의 전역 곡선(M1)으로 만든 기본 지역 하나로 돈다.
- 한 행: 기온 곡선(`MinTemperature` · `MaxTemperature` · `ColdestTimeOfDay` · `WarmestTimeOfDay`, M1 과 같은 반 코사인), 시간대 등급(`DayHeat` · `DayCold` · `NightHeat` · `NightCold`), 날씨 가산(`RainCold` · `SnowCold` · `SandstormHeat` · `ClearNoonHeat`), 강수 `Precipitation`(Rain / Snow), 전용 날씨 허용(`bAllowSnow` · `bAllowSandstorm` — Q14), `InitialWeather`, `MinWeatherSeconds`, 전이표 `FromClear` … `FromSandstorm`(각 행 = 다음 날씨 가중치 `(Clear=6,Cloudy=3,…)`).
- 지금 행(스펙의 제안 지역): `Meadow`(탑 주변 초원, **기본 지역**) · `DeepForest` · `SnowPeak` · `VolcanicWaste` · `StormCoast` · `ShadowValley`. 등급은 스펙 「체온 모델」 예 그대로(초원 낮 0 · 밤 추위 1, 설산 낮 추위 2 · 밤 4, 화산 낮 더위 3 · 밤 1).
- **볼륨**: 상자(`UBoxComponent` `Bounds`, 충돌 없음 · 복제 없음 — 레벨에 놓인 그대로 모든 머신에 있다) + `RegionId` + `BlendDistance`(기본 20m). 가중치는 바깥 0, 경계에서 안쪽으로 `BlendDistance` 들어가면 1(`FGrimWeatherMath::GetBoxBlendWeight`, 회전 · 크기 반영). 겹친 볼륨 합이 1 을 넘으면 나눠 합 1, 남는 몫은 기본 지역(`NormalizeRegionWeights`). 같은 `RegionId` 볼륨 여럿은 날씨 하나를 함께 쓴다. 표에 없는 id 는 경고하고 무시한다.
- 볼륨은 `BeginPlay` 에 서브시스템에 등록한다(지역 수만큼이라 적다 — 상호작용 사물 목록과는 다르다).
- 지금 맵에 놓인 것: 탑 · 오픈 베타 맵의 `Climate_Meadow`(`Scripts/Tutorial/tower_greybox.py` · `Scripts/Terrain/build_openbeta.py`). 다른 지역 볼륨은 시험 배치 스크립트만 놓는다(아래).

## 풀 제외 볼륨 `AGrimGrassExclusionVolume`

구현: `Source/Grimoire/Environment/GrimGrassExclusionVolume.h`. 상자 안에 랜드스케이프 그래스(풀 · 꽃 포기)가 나지 않는다 — 건물 바닥 메시를 랜드스케이프 위에 깐 곳(탑 1층 방 · 현관 · 앞마당 포장)에 놓는다. 엔진 `ALandscapeProxy::AddExclusionBox` 에 상자 바운드(월드 축 정렬)를 등록하고(`PostRegisterAllComponents` · 에디터에서 옮기면 다시), 내려갈 때 지운다. 에디터 · 게임 · 런타임 풀 지도 생성(`grass.GrassMap.UseRuntimeGeneration=1`) 모두에 먹는다. 충돌 · 복제 없음. 탑 구역에는 `Scripts/Tutorial/tower_art_dress.py` 가 셋 놓는다(`TA_NoGrass_*`) — [마법탑 구역 아트 시범](../art/tower-art). 콘솔 `grass.DrawExclusionVolumes 1` 로 상자를 본다.

## 날씨 `UGrimWeatherSubsystem`

구현: `Source/Grimoire/Environment/GrimWeatherSubsystem.h`, 복제 `Source/Grimoire/Environment/GrimWeatherReplicator.h`, 순수 계산 `Source/Grimoire/Environment/GrimWeatherMath.h`, 설정 `Source/Grimoire/Environment/GrimWeatherSettings.h`, 콘솔 `Source/Grimoire/Environment/GrimWeatherDebug.cpp`.

- `UTickableWorldSubsystem`(게임 · PIE). 지역(표의 행)마다 **상태 머신** 하나: `EGrimWeatherType` = `Clear · Cloudy · Fog · Rain · Thunderstorm · Snow · Sandstorm`. Snow · Sandstorm 은 그 행이 허용할 때만 고른다(Q14). `Precipitation = Snow` 인 지역은 고른 Rain · Thunderstorm 이 Snow 가 된다.
- **전이(서버)**: 한 날씨가 `MinWeatherSeconds`(지역마다, 기본 6분) 지난 뒤부터 `TransitionCheckIntervalSeconds`(60초)마다 지금 날씨의 전이표 행에서 가중치 비례로 다음 날씨를 고른다(자기 자신 가중치 = 머묾, `FGrimWeatherMath::PickNextWeather`). 바뀌면 `BlendSeconds`(150초 = 2분 30초) 동안 스무스스텝으로 섞는다. 블렌드 도중 또 바뀌면 지금 더 큰 쪽에서 새로 시작한다.
- **복제**: 서버가 `OnWorldBeginPlay` 에 보이지 않는 `AGrimWeatherReplicator`(`AInfo`, 항상 관련)를 만들고 `RegionWeather`(`TArray<FGrimRegionWeather { RegionId, Type, Previous, TransitionStartServerSeconds, TransitionSeconds }>`)를 **바뀔 때만** 보낸다(`ForceNetUpdate`). 블렌드 진행은 서버 · 클라이언트가 같은 서버 월드 시각(`GameState`)으로 각자 계산한다 — 시간 복제와 같은 방식, GameState 는 고치지 않는다. 낙뢰 연출은 같은 액터의 `MulticastLightningStrike`(Unreliable).
- **섞임 조회**: 위치 → 지역 가중치 × 지역의 시간 블렌드 = `FGrimWeatherMix`(날씨 종류별 비율, 합 1). 날씨 종류 공통 값(`FGrimWeatherProfile` — 기온 가산 · 비 · 눈 · 모래 양 · 시야 거리 · 소프트 락온 배율 · 연출 배율)은 설정에 있고 섞임 비율로 섞는다(`GetBlendedProfileAt`).
- 이벤트: `OnRegionWeatherChanged(RegionId, New, Old)` — 서버는 전이 시작 때, 클라이언트는 복제가 왔을 때. `OnLightningStrike(Location)` — 모든 머신(멀티캐스트).

### 공개 함수

| 함수 | 쓰는 쪽 | 내용 |
|---|---|---|
| `GetAmbientTemperature(Location)` | 생존 · 농사 · 얼음 | 지역 기온 곡선 + 날씨 `TemperatureOffset`(흐림 −1.5 · 비 −3 · 뇌우 −4 · 눈 −4 · 모래폭풍 +3 · 안개 −1 ℃), 지역 경계에서 섞음 |
| `GetClimateExposure(Location)` | 생존(체온) | 지역 · 시간대 등급 + 날씨 가산, 더위와 추위를 서로 깎은 정수 등급 |
| `GetClimateExposureBreakdown(Location)` | 생존 | `Region` · `Weather` 몫(각각 반올림, 깎지 않음), `Total`(= 위), `Sheltered`(지역 몫만 깎은 것 — 실내) |
| `IsSheltered(Location, IgnoreActor)` | 생존(실내면 날씨 몫 빼기) · 날씨 자신 | 위로 `ShelterTraceDistance`(30m) 라인 트레이스, 월드 스태틱 · 다이내믹에 막히면 true. `Location` 은 대상 위(머리 위)로 준다 |
| `IsActorSheltered(Actor)` | 비 · 낙뢰 | 액터 충돌 바운드 꼭대기 + 5cm 에서 `IsSheltered`(자신 · 붙은 액터 제외) |
| `GetWeatherAt` · `GetWeatherWeightAt` · `GetRainAmountAt` · `GetRegionAt` · `GetRegionWeather` | 누구나 | 가장 큰 날씨 · 날씨 비율 · 비 양 · 가장 큰 지역 · 지역 상태 |
| `GetVisibilityDistance(Location)` · `GetSoftLockRangeScale(Location)` | AI 감지 · UI 표식 · 조준 | 시야 거리(cm, 안개 30m) · 소프트 락온 사거리 배율(안개 0.6). **값만 공개** — 조준 쪽 연결은 통합 때 |
| `SetRegionWeather(RegionId, Type, BlendSeconds)` | 서버 · 콘솔 · 나중의 세이브 | 허용되지 않는 날씨는 가까운 것으로(Snow → Rain, Sandstorm → Cloudy) |

### 등급 (docs/spec/survival 「체온 모델」)

- 지역 · 시간대: 밤(`FGrimTimeOfDayMath::IsNight`)이면 `Night*`, 아니면 `Day*` 칸.
- 날씨: 비 · 뇌우 비율 × `RainCold`, 눈 × `SnowCold`, 모래폭풍 × `SandstormHeat`, 한낮(`NoonStartHour` 11 ~ `NoonEndHour` 16시)이면 맑음 × `ClearNoonHeat`(화산 황야만 1).
- 지역 경계 · 날씨 블렌드 동안 실수로 섞은 뒤 반올림한다(0.5 는 올림). `Total` 은 지역 + 날씨를 더한 뒤 더위와 추위를 서로 깎는다(더위 3 · 추위 1 → 더위 2) — 「보통 한쪽만 0 보다 크다」.

### 게임플레이 훅 (서버)

| 날씨 | 서버가 하는 일 |
|---|---|
| 비 · 뇌우 | `RainStimulusIntervalSeconds`(10초)마다, 어느 지역이든 비 양이 `RainStimulusMinAmount`(0.5) 이상이면 **플레이어마다 반경 `RainStimulusRadius`(50m) 구 오버랩**(월드 다이내믹 · 폰 · 물리 몸체) → 속성 수신자가 있고 그 자리의 비 양이 0.5 이상이며 `IsActorSheltered` 가 아니면 `Water(0.5, Weather)` 자극. 한 번에 `MaxRainTargetsPerPass`(64)개까지(지붕 트레이스 상한). 반응 표대로 켜진 양초 · 모닥불은 꺼지며 젖고(Water_Douse), 다른 것은 젖는다(Water_Soak, 20초 — 10초마다 다시 적신다). 상호작용 사물 목록 · 전파 서브시스템은 쓰지 않는다([마법 「성능 · 네트워크 규칙」](./magic#성능-·-네트워크-규칙)) |
| 뇌우 | 뇌우 비율이 `LightningMinAmount`(0.5) 이상인 지역마다 `LightningMin/MaxIntervalSeconds`(8~25초) 무작위 간격. 그 지역(가중치 0.5 이상)에 선 플레이어 하나를 골라 반경 30m 의 야외 속성 대상에 점수(기본 1 + 플레이어보다 높은 m × 0.5 + 젖음 세기 × 2 + `Material.Conductive` 3)로 가중 추첨 → `Light(3.0, Weather)` 자극. `LightningGroundChance`(0.4) 또는 후보가 없으면 빈 땅(연출만). 범위 피해 GE 는 아직 없다 |
| 안개 | `GetVisibilityDistance` · `GetSoftLockRangeScale` 값만. 바람 마법의 안개 걷기(`AGrimFogClearing`)는 나중 |
| 눈 · 모래폭풍 | 등급 · 기온 · 연출만 |
| 마법 보정 | `GE_Weather_Rain`(불 −20% · 물 +20%) — 아직 없음(제안) |

### 연출 (`AGrimSkyController`, 클라이언트)

- 틱마다 로컬 카메라 위치의 `GetBlendedProfileAt` → 해 · 달 세기 × `SunIntensityScale`, 하늘빛 × `SkyLightScale`, 높이 안개 밀도 = 처음 밀도 + `FogDensityAdd`, 안개가 가리는 상한([먼 안개](#far-fog)), 별이 보이는 정도 `StarVisibility`([밤하늘](#night-sky)). 전용 서버는 건너뛴다.
- 강수: `RainFX` · `SnowFX` · `DustFX`(Niagara 컴포넌트)를 카메라 위 `PrecipitationHeight`(6m)에 뒤집어 두고 양이 `PrecipitationVisibleThreshold`(0.15) 이상일 때만 켠다. **임시**: 에셋은 엔진 기본 템플릿 `FountainLightweight`(셋 다), 번개 터짐은 `RadialBurst` — 정식 이펙트로 바꿀 때 설정의 경로만 고친다(지금 에셋은 쿠킹 목록에 없다 — 패키징 전에 정식 에셋으로).
- 번개 섬광: `OnLightningStrike` → 하늘빛 + `LightningFlashSkyLight`(6)를 `LightningFlashSeconds`(0.25초) 동안 줄여 가며, 그 지점에 터짐 이펙트. 천둥 소리 · 번개 줄기는 아직 없다.

### 설정 · 콘솔

- `UGrimWeatherSettings` = `DefaultGame.ini` `[/Script/Grimoire.GrimWeatherSettings]`: 표 경로 · 기본 지역 · 한낮 시간 · 전이 간격 · 블렌드 · 난수 씨앗(0 = 시계) · 비 자극 · 지붕 · 낙뢰 · 연출 값, 날씨 종류별 `ClearProfile` … `SandstormProfile`.
- 콘솔(개발 빌드, 서버 월드에서): `Grim.Weather.Set <지역|All> <날씨> [블렌드초] [지연초]`, `Grim.Weather.Dump [지연초]`(지역 날씨 + 로컬 플레이어 위치의 지역 · 날씨 · 기온 · 등급 · 비 · 시야 · 지붕), `Grim.Weather.Probe <X> <Y> <Z> [지연초]`(그 위치의 지역 · 날씨 · 기온 · 몫별 등급 · 지붕), `Grim.Weather.Strike <지역> [지연초]`(바로 낙뢰 하나).
- 2인 확인: `Scripts/Environment/net_check_weather.ps1` — 헤드리스 리슨 서버 + 클라이언트, 초원을 비로 바꿔 야외 양초가 꺼지고 젖는지, 양쪽 덤프가 같은지 본다(`Saved/NetCheckWeather/`).
- 시험 배치: `Scripts/Environment/place_climate_test.py` — 맵(기본 `L_M1_Sandbox`, 환경 변수 `GRIM_CLIMATE_TEST_MAP` 로 바꾼다)에 설산 · 화산 황야 · 폭풍 해안 볼륨과 지붕 + 양초 둘(지붕 아래 · 밖)을 놓는다(태그 `ClimateTest`, 다시 돌리면 지우고 다시 놓는다).
- 환경 에셋 가져오기: `Scripts/Environment/import_env_asset.py` — 블렌더 GLB 를 `/Game/Grimoire/Environment/<종류>/<이름>/` 로(Nanite 켬). 환경 변수 `GRIM_ENV_GLB` · `GRIM_ENV_DEST`.

## 환경이 다른 시스템에 주는 것

| 소비자 | 받는 것 |
|---|---|
| 생존 | 기온, 더위 · 추위 등급(몫별), 지붕(`IsSheltered`), 젖음(비 자극이 `State.Wet` 을 준다), 밤 여부. 풍속은 아직 없다 |
| 마법 상호작용 | 비(물) · 낙뢰(빛) 자극 — `UGrimElementalStatics::ApplyStimulusToActor`, 출처 `Weather` |
| 조준 · AI · UI | 시야 거리, 소프트 락온 배율(값만) |
| 생물 | 시간대 · 날씨별 스폰 · 행동 전환 |
| 농사 | 비(급수), 낮(빛), 기온(생장 · 동사) |
| 던전 | 인스턴스는 자체 환경(실내 = 고정) |

## 세이브

두 서브시스템이 `IGrimSaveParticipant`(`Source/Grimoire/Core/GrimSaveTypes.h`), World 범위:

- `Environment.TimeOfDay` v1 — 누적 일수 `TotalDays`. 하루 길이는 서버 옵션이라 저장하지 않는다.
- `Environment.Weather` v1 — 지역마다 id · 날씨 · 그 날씨가 된 지 몇 초(최소 지속을 잇는다). 읽으면 블렌드 없이 그 날씨로, 표에 없는 지역은 건너뛴다.

## 범위

- M1: 밤 · 낮 사이클 + 전역 기온 하나. 환경 설정의 `MinAmbientTemperature` 6℃ · `MaxAmbientTemperature` 22℃ · `ColdestTimeOfDay` 0.2 · `WarmestTimeOfDay` 0.6 은 이제 기후 표가 없을 때의 기본 지역 곡선으로만 쓴다.
- M2(갈래 W): 기후 지역 볼륨 · 기후 표 · 지역별 날씨 상태 머신 · 복제 · 등급 · 기온 · 지붕 판정 · 비 자극 · 낙뢰(자극만) · 안개 값 · 하늘 연출(임시 이펙트).
- 세이브(시간 · 지역 날씨)는 들어갔다.
- 아직 없음: 낙뢰 피해 GE · 비의 마법 보정 GE · 안개 걷기 · 바람(풍속 · 풍향) · 젖음 머티리얼(`MPC_Environment` 에 값을 더한다) · 천둥 소리 · 정식 이펙트 · 볼류메트릭 구름 · 소프트 락온 배율의 조준 쪽 연결 · 앞으로만 가는 `SkipTo`(잠 건너뛰기용).

### 테스트

`Source/Grimoire/Environment/Tests/`:

- 시간 · 기온(M1): `Grimoire.Environment.TimeOfDay.Extrapolation` · `.TimeOfDay.Night` · `.Temperature.TimeCurve`
- 밤 화면(Q101): `Grimoire.Environment.Sky.NightBlend`
- 밤하늘: `Grimoire.Environment.Sky.NightSky`(밤 번호 · 달 모양 · 오로라 밤 · 별이 도는 정도 · 밤 구름)
- 날씨 · 기후(M2): `Grimoire.Environment.Weather.Transition`(마르코프 · 전용 날씨 허용 · 강수 변환 · 빈도) · `.Weather.Blend`(시간 블렌드) · `.Weather.Lightning`(가중 추첨 · 점수) · `.Weather.FogCap`(안개 상한) · `.Climate.RegionBlend`(상자 가중치 · 정규화) · `.Climate.Exposure`(등급 · 반올림 · 서로 깎기 · 한낮) · `.Climate.Table`(CSV 를 읽어 스펙 예 · 허용되지 않는 전이 없음 · 기온 곡선)
