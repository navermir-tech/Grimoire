# QA — 이펙트 · 화면

[QA 절차](../dev/qa) · 설계 [투사체 · 시전 감각 — 볼트 이펙트](../systems/spell-feel) · [마법 이펙트 자체 제작](../systems/magic-fx-authoring). 마지막 실행 **2026-12-03**(브랜치 `claude/fx-showcase-ac0b08` — Q298 볼트 전체, 019~025). 그 전 2026-12-02(같은 가지 — Q298 마법 이펙트 한눈에, 015~018). 그 전 2026-11-18(브랜치 `claude/align-decisions-1c6ee9` — Q110 · Q113 · Q87, 012~014). 그 전 2026-11-07(`claude/fx-rework-1a2d5c` — Q85 · Q86).

다시 돌리기: `powershell -File Scripts\MagicFX\capture_bolt.ps1 -Spell Ember`(옆 카메라 · 느린 시간, `Saved\BoltCapture\Ember_side\shot_###.png`) · `Scripts\QA\shoot_qa.ps1`. 실제 시전은 `-Cast`(물줄기 `-Hold 10`), 연출만 옆 · 위에서 `-FxCmd "Grim.FX.Spawn …"`, 어깨 뒤 게임 시점은 `Scripts\MagicFX\capture_spell.ps1`(L_OpenBeta, 재칼로프 표적).

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-FX-001 | Q20 · Q85 | 연출 에셋(VisualSet · Niagara · 큐)이 다 있고 이어져 있다, 볼트 묶음에 발사 빛줄기 | ① `Grimoire.MagicFX.Assets` | 통과 | ✅ 11-07 | 자동화 169/169 |
| QA-FX-002 | — | 물줄기 그림이 판정과 같은 호를 따른다 | ① `Grimoire.MagicFX.Stream.Shape` | 통과 | ✅ 11-06 | 같음 |
| QA-FX-003 | R21 | 책 · 문양 · 시전 동작(자세 고르기) | ① `Grimoire.MagicFX.Book.*` · `.Sigil.*` · `.CastMotion.*` | 통과 | ✅ 11-06 | 같음 |
| QA-FX-004 | Q85~Q87 | 불씨 볼트: 흰 심 → 속성색 몸통 · 불티 · 터짐 고리가 참고 그림과 닮았다 | ③ `capture_bolt.ps1 -Spell Ember`(연출만 `Grim.FX.Bolt`, slomo 0.02) | 비행 중 빛줄기 · 불티, 표적에 터짐 고리 | ✅ 11-06 — 흰 심 → 주황 빛줄기 · 완드 앞 불티, 표적 구에 불꽃 고리 · 방사 빛살. 「참고 그림과 얼마나 닮았나」는 사람 판단(⏸ — [Q87](../spec/decisions#미결-질문)) | `qa-fx-ember-bolt.jpg` · `qa-fx-ember-impact.jpg`(60장 중 4 · 16번) |
| QA-FX-005 | Q85 | 가까운 표적(4 m)에 실제 시전하면 완드 끝부터 표적까지 빛줄기가 한 번 그어지고 표적에서 터진다(판정은 그대로) | ③ `capture_bolt.ps1 -Spell Ember -Cast -Tag _near`(L_Tower 옆 카메라, 1/50) · ① `Grimoire.Magic.Delivery.LaunchStreak` | 0.05초 비행 동안 빛줄기가 완드 → 표적으로 자라고, 적중 터짐 | ✅ 11-07 — 바늘 빛줄기가 완드에서 표적 앞까지 자라고(흰 심 → 주황, 불티), 표적에 고리 터짐. 로그 `[Bolt] DA_Spell_Ember 맞음 GrimTrialTarget_1` — **11-18 동작이 바뀜(Q110)**: 혼자 · 호스트의 실제 시전은 이제 발사 빛줄기를 긋지 않는다(볼트가 완드 끝에서 날아간다). 빛줄기는 원격 지연 당김에만 — QA-FX-014 | `qa-fx-bolt-near.jpg`(60장 중 21 · 25번) |
| QA-FX-006 | — | 마법 Niagara 시스템에 Effect Type `EFT_Grim_Spell` — [성능 규칙 24](../systems/performance#렌더-·-연출) | ① `Grimoire.MagicFX.Assets`(연출 묶음 4개의 섬광 · 몸통 · 터짐 · 발사 빛줄기) · `Saved/MagicFX/make_spell_fx.txt` | 모두 `EFT_Grim_Spell`, 거리 컬 · 개수 상한 · 거리 중요도 | ✅ 11-07 — 만든 5개 + 그 밖 `/Game/Grimoire/MagicFX` 9개. 날씨 · 환경(`_Weather` · `_Ambient`)은 아직 — [BUG-006](./bugs) 진행 중 | 자동화 · `make_spell_fx.txt` |
| QA-FX-007 | R04 | 날씨 연출(비) | ③ 장면 `qa-rain` | 빗줄기 | ❌ [BUG-009](./bugs) | `qa-rain.jpg` |
| QA-FX-008 | Q86 | 물줄기: 이어진 바늘 빛줄기 + 물방울 불티가 판정 호를 따라가고, 막힌 곳에 물보라 · 고리, 표적에 터짐 | ③ `capture_bolt.ps1 -Spell WaterJet -Cast -Hold 10 -Slomo 0.25`(실제 시전) · `-FxCmd "Grim.FX.Spawn DA_Spell_WaterJet Trail …"`(옆) · `capture_spell.ps1 -Spell WaterJet -Hold 8`(어깨 뒤) | 흰 심 → 파랑 빛줄기 포물선, 물방울, 끝 물보라 | ✅ 11-07 — 옆에서 이어진 빛줄기가 표적 위로 포물선을 그리고 물방울 불티 · 끝 물보라, 실제 시전은 표적에 물보라 고리 · 판정 `[Stream] … → GrimTrialTarget_1`. `Grim.Cam` 고정 카메라에서는 조준 = 카메라라 줄기가 카메라 시선으로 나간다(그림 오른쪽 아래 — 캡처 방식 탓, 실제 플레이는 맞음) | `qa-fx-stream.jpg` |
| QA-FX-009 | Q86 | 미풍: 깃털 빛줄기 여러 가닥이 원뿔 사거리 · 반각만큼 부채꼴로, 맞은 곳에 바람 갈래 · 고리 | ③ `capture_bolt.ps1 -Spell Breeze -FxCmd "Grim.FX.Spawn DA_Spell_Breeze Trail 30 -1000 120 0 0 0 ConeRange=1000 ConeHalfAngle=30" -SideCam "350 -1000 400 -89 0 100"`(위) · `-Cast`(실제 시전) | 부채꼴(±30°)로 퍼지는 연두 깃털 빛줄기 | ✅ 11-07 — 위에서 9가닥 깃털 + 바늘 가닥이 부채꼴로 퍼졌다 사라지고, 실제 시전은 표적에 고리 · 바람 갈래 | `qa-fx-breeze.jpg` |
| QA-FX-010 | Q85 | 먼 표적(20 m): 발사 빛줄기가 첫 7.5 m 를 긋고 볼트 꼬리가 이어 날아가 표적에서 터진다 | ③ `capture_spell.ps1 -Spell Ember -SetupList "Grim.Go Jackalope;Grim.Creature.Time 0.8;Grim.Spawn Jack 1 20" -Slomo 0.05`(어깨 뒤) | 빛줄기 → 비행 → 터짐이 끊기지 않음 | ✅ 11-07 — 완드 앞 빛줄기 · 불티, 날아가는 볼트, 언덕 위 재칼로프에서 터짐 — **11-18 동작이 바뀜(Q110)**: 「첫 7.5 m 를 긋는」 빛줄기는 없어졌다(원격 당김에만 — QA-FX-014) | `qa-fx-bolt-far.jpg` |
| QA-FX-011 | 규칙 24 | 새 이펙트의 입자 수가 마법 하나 2,000 안 | `make_spell_fx.py` 의 입자 어림(한 장 1 · 터짐 개수 · 계속 = 초당 × 최대 수명) | 모두 ≤ 2,000 | ✅ 11-07 — 물줄기 몸통 355 · 터짐 29, 미풍 52 · 22, 발사 빛줄기 19 · 11-18 덧그림 연기 가닥 502 · 돌가루 354 | `Saved/MagicFX/make_spell_fx.txt` |
| QA-FX-012 | Q87 · Q113 | 무속성 · 땅 · 어둠 볼트(정의에 연출 묶음이 없는 파크툼 · 테라 · 움브라)가 불(주황 `VS_Ember`)로 보이지 않는다 — 각자 색의 바늘 빛줄기 · 터짐, 땅은 돌가루 불티 · 어둠은 연기 가닥이 덧그려진다 | ③ `capture_bolt.ps1 -Spell Pactum` · `-Spell Pactum_Terra` · `-Spell Pactum_Umbra`(각 `-Shots 12 -Exposure -1.5 -BoltFrom "30 -1000 150 0 0 190"`, 연출만 — 투사체와 같은 묶음 고르기) | 무속성 = 옅은 금빛, 땅 = 흙빛 + 떨어지는 알갱이, 어둠 = 보라 + 가닥, 셋 다 같은 색 터짐 | ✅ 11-18(브랜치 `claude/align-decisions-1c6ee9`) — 금빛 · 흙빛 · 보라 빛줄기와 터짐, 흙은 길 위 짧은 알갱이 줄, 어둠은 보라 가닥. 처음엔 덧그림이 거의 안 보였다(4 m 비행 0.05초 × 초당 70 = 3개) → 초당 450 으로 올림 | `qa-fx-element-bolts.jpg` |
| QA-FX-013 | Q113 | 연출 묶음 기본값을 부모 태그로 거슬러 찾는다 — 그림자 → 어둠, 풀 → 땅, 빛(묶음 없음) · 모름 → 무속성(불 아님), 볼트는 볼트 묶음 먼저 · 물줄기는 물 묶음. 파크툼 정의 셋의 큐 묶음 | ① `Grimoire.MagicFX.VisualSet.Resolve` · `Grimoire.MagicFX.Assets`(새 묶음 · 덧그림 · Effect Type · 불과 다른 색) | 통과 | ✅ 11-18 | 자동화 195/195 |
| QA-FX-014 | Q110 | 발사 빛줄기는 원격 지연으로 앞당긴 볼트에만, 완드 끝부터 볼트 자리(틈)까지 — 혼자 · 호스트(당김 0)는 긋지 않는다 | ① `Grimoire.Magic.Delivery.LaunchStreak`(당김 0 → 0, 당김 0.15 → 틈 · 맞을 곳까지, `SplitLag` 와 이어서) · ③ `capture_bolt.ps1 -Spell Ember -Shots 10 -Interval 0.25 -Tag _lane0 -BoltFrom "30 -1100 150 0 0 0 0"` 과 `… -Tag _lane15 … 0.15`(같은 길, 당김만 다름) | 당김 0: 볼트 꼬리만 날아감 / 당김 0.15: 앞 끝 번쩍임이 달린 가는 빛줄기가 틈을 그음 | ✅ 11-18 — 위(당김 0)는 꼬리만, 아래(0.15)는 앞 끝 번쩍임 빛줄기가 완드 쪽에서 앞으로 자람. 길에 캐릭터가 서 있으면 거기서 멈춘다(맞을 곳까지 — 처음 찍은 `-200` 출발 장면) | `qa-fx-launch-advance.jpg` |
| QA-FX-015 | Q298 | 마법 이펙트 한눈에: 구현된 마법 이펙트를 모두 같은 구도로 찍는다 — 연출 묶음 10 개(볼트 8 · 줄기 · 원뿔) + 둘레(발사 빛줄기 · 시전 순간 · 데칼 · 강타 · 실패 · 양초 · 모닥불 상태), 밝은 방 · 어두운 방 | ③ `python Scripts/MagicFX/fx_showcase.py buildmap` → `capture --light bright` · `capture --light dark`(맵 `L_FXShowcase`, 장면 20) → `make` | 장면마다 장이 찍히고(0 장 장면 없음), 로그에 2서클 배움 `→ Learned` · 실제 시전 `발동=1` · 실패 `마법 실패 알림 Cooldown`, 문서 목록의 모든 줄에 그림이나 「없음 — 까닭」 | ✅ 12-02(브랜치 `claude/fx-showcase-ac0b08`) — 두 방 20 장면 모두 찍힘(장면당 7 ~ 36 장, HighResShot 이 0 ~ 2 장 거름), 배움 3 · 시전 발동 · 실패 큐 확인. 요약 보드 30 칸 = 완성 16 · 임시 3 · 같은 이펙트 3 · 없음 3 · 자리만 5(+ 표 밖 5 줄은 기존 그림 링크). 첫 판은 ① 서클 올리기가 자격 없이 거절(`CircleUp 1` 로) ② 파크툼 계열 연출만 볼트가 표적에 먼저 닿아 터짐 없음(터질 거리 1.9 m) ③ 데칼 장면이 터지기 전 정상 속도로 돌아감 — 고쳐 다시 찍음 | [마법 이펙트 한눈에](../systems/magic-fx-showcase) · `board-all-bright.jpg` · `board-all-dark.jpg` |
| QA-FX-016 | Q298 | 바람 · 빛 · 물 볼트를 같은 카메라 · 같은 순간으로 견준다(밝은 방 · 어두운 방, 스틸 · GIF) | ③ 위 촬영의 `pactum_ventus` · `light`(`Grim.FX.Bolt DA_Spell_Pactum@Element.Light`) · `pactum_aqua` → `q298-wind-light.jpg` · `.gif` | 세 볼트가 같은 자리 · 같은 게임 시각 | ✅ 12-02 — 밝은 방: 바람 = 민트 몸통 + 비스듬한 긴 줄, 빛 = 금빛 몸통 + 짧은 바늘 · 불티(색 · 결이 조금 다름), 물 = 파랑 + 작은 구슬(옅음). 어두운 방: 자동 노출로 셋 다 흰빛으로 바래 바람 ↔ 빛이 거의 같다 | `q298-wind-light.jpg` · `q298-wind-light.gif` |
| QA-FX-017 | — | 볼트 여덟(무속성 둘 · 불 · 땅 · 어둠 · 물 · 바람 · 빛)을 한 장에 — 속성 색이 읽히나 | ③ `make` 의 `board-bolt-elements.jpg`(볼트 머리가 길의 3분의 2쯤인 장) | 속성마다 다른 색 | ⚠️ 12-02 — 찍기는 됨. 밝은 방에서도 몸통이 흰빛에 가까워 물 · 불 · 어둠 · 바람만 색이 조금 갈리고 무속성 · 땅 · 빛은 옅은 금빛으로 비슷하다. 어두운 방은 더 바랜다 — 고칠 점으로 문서 「본 것」에 적음(이펙트는 안 고침) | `board-bolt-elements.jpg` |
| QA-FX-018 | — | 보드 · GIF 크기: 칸 글자가 휴대 기기에서 읽힌다(칸 이름 26px 이상 · 칸 폭 420px 이상), GIF 하나 3 MB 아래 | `make` 출력 · 파일 크기 | GIF ≤ 3 MB | ✅ 12-02 — GIF 19 개 1.0 ~ 2.2 MB(400px 칸 둘 나란히), 보드 jpg 0.07 ~ 0.7 MB, 합계 41 MB. 메인 세션이 초안(밝은 방)의 구도 · 글자 크기를 보고 통과. 합친 뒤 검토로 어두운 방 요약의 「젖음」 칸(노출이 따라오기 전 검은 장 → 뒤 장 + 띠 글자) · 「적중 데칼」 칸(「이 표적에서는 안 보임」)을 고침 | `docs/public/fx-showcase/` |
| QA-FX-019 | Q298 | 볼트 여덟이 색을 가려도(흑백) 꼴로 갈린다 — 처음 목표 | ③ `fx_showcase.py capture --light bright|dark --only <여덟>`(FXSHOW_TAG=before|after) → `fx_showcase_compare.py --only gray` | 흑백에서 여덟이 서로 다른 꼴 | ✅ 12-03 — 전: 여덟 모두 같은 흰 바늘. 후: 머리 꼴로 갈림(기본 꽃잎 덩이 · 무속성 십자 고리 · 불 불꽃 혜성 · 땅 쐐기 돌 · 어둠 검은 알 + 연기 · 물 고리 낀 구슬 · 바람 줄 다발 · 빛 십자 별). 흰 심 꼬리를 모두에 얹어 몸통 줄은 비슷 | `q298-fix/elements-gray.jpg` |
| QA-FX-020 | Q298 | 낮에 읽힌다: 1080p 게임 카메라, 낮 10 m 흙길 · 풀밭 · 하늘에서 날아감 · 터짐의 지름 · ΔL 이 고치기 전보다 작지 않다(메인 기준) | ③ `python Scripts/MagicFX/fx_daytest.py capture`(FXSHOW_TAG=before|after) → `measure` | ▼ 칸 없음 | ⚠️ 12-03 — ▼ 26 / 48 칸. 같은 불 장면을 두 번 재니 날아감 지름 ±30 % · ΔL ±20 · 터짐 지름 ±15 % 가 흔들려 대부분은 잡음과 못 가른다. 잡음보다 큰 것: 바람 ΔL(39 → 19 등 — 굴절 · 청록, 메인 「알고 받음」), 기본 흙길(69 · 43 → 66 · 23), 물 · 빛 풀밭 날아감 지름(107 → 82, 115 → 74). 다음에는 세 번 재어 가운데 값 | `q298-fix/daytest.md` · `daytest.jpg` |
| QA-FX-021 | Q298 | 1 서클 터짐이 정한 지름(1.6 m)의 70 % 이상으로 보인다(메인 판단 A — 크기 대신 밀도 · 대비) | ③ 위 측정의 낮 10 m 터짐 지름(10 m 에서 1.6 m ≈ 132 px, 70 % ≈ 92 px) | 여덟 모두 ≥ 92 px | ✅ 12-03 — 108 ~ 294 px | 같음 |
| QA-FX-022 | Q298 | 뒤(게임 카메라)에서 본 볼트가 고깔 · 다발이 아니고 덩이 머리 + 꼬리, 꼬리 1.5 m 이상 | ③ `python Scripts/MagicFX/fx_gamecam.py capture` → `make`(L_OpenBeta `-game`, 저장 안 함) | 여덟 모두 | ✅ 12-03 — 낮 큰길 · 밤 초원 모두 덩이 머리(불 불꽃 덩이 · 물 구슬 · 어둠 검은 알 · 빛 십자 …), 꼬리는 사양에서 160 ~ 235 cm + 흰 심 200 cm. 메인 세션 통과. 어둠 터짐은 낮에 옅다(옅은 보라 고리 + 연한 덩이) | `q298-fix/gamecam*.jpg` |
| QA-FX-023 | Q298 | 서클 사다리: 같은 속성 1 · 3 · 5 서클이 눈에 보이게 커진다, 배율 표 계산 | ① `Grimoire.MagicFX.CircleVisualScale` · ③ `fx_showcase.py capture --only ladder_*`(`Grim.FX.Bolt <정의>#<서클>`) → `--only ladder` | 통과 · 1 < 3 < 5 | ✅ 12-03 — 자동화 통과, 불 · 물 · 빛 모두 머리 · 터짐이 차례로 커짐(메인 「눈에 보인다」) | `q298-fix/ladder.jpg` |
| QA-FX-024 | — | 연출 에셋: 속성 틀 묶음은 덧그림이 없고 몸통 · 터짐이 `NS_BoltEl_*`, 아직이면 예전 덧그림, 모든 Niagara 가 `EFT_Grim_Spell` | ① `Grimoire.MagicFX.Assets`(Q298 에 맞춰 고침) · `Grimoire.MagicFX.*` | 통과 | ✅ 12-03 — `Grimoire.MagicFX` 13 / 13 | 자동화 |
| QA-FX-025 | Q298 · 성능 24 | 8 명 연타(여덟 속성을 0.3 초마다 6 초): GPU 가 늘지 않는다, 볼트 하나 입자 ≤ 2,000 | ③ `fx_showcase.py capture --only volley`(쏘기 전 3 초 · 쏘는 동안 4 초 `Grim.Perf.Sample`) — 캐시가 데워진 실행 · `bolt_elements.py` 입자 어림 | GPU 차 잡음 안 · 입자 ≤ 2,000 | ⚠️ 12-03 — GPU 3.62 → 3.60 · 3.37 → 3.32 ms(전 +0.26 · +0.10), 게임 스레드 +0.8(전 +1.4 · +0.5), 입자 최대 바람 738. 끊김이 한 번 55 · 57 ms(전 0) — 원인 따로. 조립 직후 첫 실행은 Niagara 첫 컴파일로 수백 ms | `q298-fix/volley.jpg` |
| QA-FX-026 | main 12-03 | 양초 · 모닥불 · 화로 불꽃이 고깔이 아니라 불로 보인다(낮 · 저녁 · 밤 · 실내), 새 탑 양초 다섯이 받침돌 위에 선다 | ③ `L_OpenBeta` 게임: `Grim.Perf.Goto 9350 5650 135 -18`(화로) · `1750 1150 -5 -10 0 5700`(회랑) · `-1188 -832 -29 -10 0 4200`(시험의 방) → `Grim.Interaction.Stimulus Element.Fire 1 0` | 불꽃이 흔들리고 낮에는 주황 · 노랑, 밤에는 밝은 노랑(심지는 흰색 가까움), 양초가 공중에 뜨지 않음 | ✅ 12-03 — 자동화 271/271. 시험의 방은 방 조명이 아직 없어 어둡다(새 실내 등은 뒤로 미룸) | [그림](/art/tower-redesign/t3-fix-2-flame.jpg) |

## 그림

![QA-FX-016 — Q298 바람 · 빛 · 물 볼트(위 밝은 방 · 아래 어두운 방)](/fx-showcase/q298-wind-light.jpg)

![QA-FX-017 — 볼트 속성 견줌](/fx-showcase/board-bolt-elements.jpg)

![QA-FX-005 — 가까운 볼트(4 m, 실제 시전, 옆 1/50): 위 = 빛줄기가 자람, 아래 = 표적 터짐](/qa/qa-fx-bolt-near.jpg)

![QA-FX-010 — 먼 볼트(20 m, 어깨 뒤 1/20): 발사 빛줄기 → 비행 → 터짐](/qa/qa-fx-bolt-far.jpg)

![QA-FX-012 — 무속성 · 땅 · 어둠 파크툼 볼트(옆 1/50, 노출 −1.5): 줄마다 비행 · 비행 · 터짐](/qa/qa-fx-element-bolts.jpg)

![QA-FX-014 — 같은 길 · 같은 순간: 위 = 당김 0(혼자 · 호스트, 꼬리만), 아래 = 당김 0.15초(원격, 발사 빛줄기)](/qa/qa-fx-launch-advance.jpg)

![QA-FX-008 — 물줄기: 위 = 옆에서 본 연출, 아래 왼쪽 = 어깨 뒤 실제 시전(초원), 아래 오른쪽 = 고정 카메라 실제 시전(표적 물보라)](/qa/qa-fx-stream.jpg)

![QA-FX-009 — 미풍: 왼쪽 = 위에서 본 부채꼴 깃털, 오른쪽 = 실제 시전(표적 고리)](/qa/qa-fx-breeze.jpg)

![QA-FX-004 — 불씨 볼트 비행(옆 카메라 · 느린 시간 1/50)](/qa/qa-fx-ember-bolt.jpg)

![QA-FX-004 — 불씨 볼트 터짐](/qa/qa-fx-ember-impact.jpg)
