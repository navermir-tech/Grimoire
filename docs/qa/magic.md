# QA — 마법 · 완드 · 속성 상호작용

[QA 절차](../dev/qa) · 스펙 [마법](../spec/magic), 설계 [마법 · 상호작용](../systems/magic) · [투사체 · 시전 감각](../systems/spell-feel). 마지막 실행 **2026-12-07**(QA-MAG-072 ~ 078 — 브랜치 `claude/spell-lane-7a04d8`, 077 2인 포함), 그 전 **2026-12-02**(QA-MAG-070 — 브랜치 `claude/survival-tuning-3c9861`, 071 2인 포함), 그 전 **2026-12-01**(QA-MAG-066 — 브랜치 `claude/perf-pass-170094`), 그 전 **2026-11-30**(QA-MAG-064 · 065 — 브랜치 `claude/survival-tuning-3c9861`), 그 전 **2026-11-08**(브랜치 `claude/answers-q116-032c8c` — Q102 · Q116~Q120 항목만, 나머지 행은 적힌 날짜 그대로)(서클 Q122 — 브랜치 `claude/zen-goldwasser-c0e153`), 그 밖은 2026-11-06(main `a6da3f7` 기준).

다시 돌리기: `powershell -File Scripts\QA\run_all.ps1 -Only automation,net_check,delivery,controls,growth,weather`.

## 전달 방식 · 비용 · 상성

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-MAG-001 | R01 | 시작 마법 셋(불씨 Bolt · 물줄기 Stream · 미풍 Cone)과 전달 방식 | ① `Grimoire.Magic.StartingSpells` · `.Delivery.StartingSpells` | 통과 | ✅ 11-06 | 자동화 153/153 |
| QA-MAG-002 | R17 | 볼트 유도(약하게 휨 Q16) · 시차 보정 · 물줄기 호 · 원뿔 판정 · 거리별 세기 | ① `Grimoire.Magic.Delivery.Homing` · `.Parallax` · `.StreamArc` · `.Cone` · `.Falloff` | 통과 | ✅ 11-06 | 같음 |
| QA-MAG-003 | Q19 | 마나 · 쿨다운: Stream 만 초당, 나머지는 시전 한 번 | ① `Grimoire.Magic.Cost` · `.Effects` | 통과 | ✅ 11-06 | 같음 |
| QA-MAG-064 | Q166 | 「시전 속도」는 시전 시간에만: 쿨다운 = 기본 × 숙련도(S 0.8)뿐 — 추위(저체온 0.75) · 성장 트리(×1.03²) · 지침(×1.3)이 시전 시간이 있는 마법(1.5초)의 시전 시간만 바꾸고 쿨다운 · 즉발(0.1초)은 그대로 | ① `Grimoire.Magic.CastSpeed.Split` · `.Cost` · `.Proficiency.Multipliers` · `Grimoire.Magic.Tired.Miss` | 통과 | ✅ 11-30 | 자동화 213/213 |
| QA-MAG-065 | Q166 | 데이터 점검: 만든 마법(`DA_Spell_*`)의 서클 · 시전 시간 · 쿨다운 — 1~3서클은 모두 즉발(시전 시간은 높은 서클에) | ① `Grimoire.Magic.CastSpeed.Data`(목록은 테스트 정보 줄) | 통과 · 목록 | ✅ 11-30 | 12개 모두 즉발(시전 대기 0 ~ 0.15초 — 기본 공격 0 · 아쿠엘 0.05 · 불씨 · 벤투스 0.1 · 파크툼 · 레스티투오 0.12 · 이그니스 0.15), 시전 시간이 있는 것 0개 |
| QA-MAG-066 | R17 · R13 | 2인: 원격 클라이언트가 제자리에서 홱 돌아(150 ~ 160°) 바로 쏴도 서버가 조준을 거부하지 않는다 — 시전 직전 시선을 먼저 보냄(`Server_SyncAimView`) · 방향 검사가 1초 안의 보낸 시선도 봄. 기준(800 cm · 60° · 사거리 + 300)은 그대로 | ④ `powershell -File Scripts\Creatures\net_check_taming.ps1 -ExtraArgs "-dpcvars=Grim.Taming.CastAimSeconds=0"`(돌자마자 쏘기) — 같은 바이너리로 `,Grim.Magic.SyncAimView=0`(예전 동작)과 번갈아 | 수정: `서버 조준 바꿈 0` · `NETCHECK_RESULT fail=0`. 예전 동작: 켈피 뒤로 돌아 쏜 파크툼 아쿠아가 `각=15x° … 보낸시선 yaw=없음` 으로 거부됨 | ✅ 12-01 — 예전 동작 2회: 거부 각 154° · 157°(fail=6), 수정 2회: 거부 0 · PASS(다른 세션 언리얼 2 ~ 4 가 돌던 때). 첫 수정(컨트롤 회전만 맞춤)은 먼저 보낸 이동 갱신이 늦게 와 되돌려 거부 126° 가 남았다 → 보낸 시선을 함께 봄 | 스크래치 `repro\` · `repro-v1\` |
| QA-MAG-067 | Q192 | 물 · 바람 · 빛 볼트 묶음: `DefaultBoltVisualSets` 가 물 → `VS_Water`(덧그림 `NS_Bolt_Droplet`) · 바람 → `VS_Wind`(`NS_Bolt_Haze`) · 빛 → `VS_Light`(`NS_Bolt_Needle`)을 고르고, 볼트 꼬리 · 색 구 감춤 · 불과 다른 색 · Effect Type, 파크툼 아쿠아 · 벤투스 정의의 큐도 그 묶음, 볼트가 아닌 물줄기 · 미풍은 그대로 | ① `Grimoire.MagicFX.VisualSet.Resolve` · `Grimoire.MagicFX.Assets` | 통과 | ✅ 11-30 | 자동화 231/231 |
| QA-MAG-068 | Q192 | 화면: L_Tower 훈련 방에서 아주 느린 시간으로 물 · 바람 · 빛 볼트가 날아가는 장면 — 색이 속성색이고 꼬리에 덧그림(물방울 · 줄무늬 · 바늘)이 붙는다, 단색 구가 아니다 | ③ `Scripts\MagicFX\capture_bolt.ps1 -Spell Pactum_Aqua` · `-Spell Pactum_Ventus` · `-Spell "Pactum@Element.Light"`(빛 마법이 아직 없어 정의를 복사해 속성만 바꿈) | 세 볼트가 구별된다 | ✅ 11-30 — 물(푸른 빛줄기 + 물방울 구슬) · 바람(연둣빛 + 옅은 줄) · 빛(금빛 + 흰 바늘). 밝은 벽 앞이라 덧그림이 옅고, 바람 줄무늬와 빛 바늘은 모양이 비슷해 색으로 갈린다 — 플레이로 다듬을 것 | `qa-mag-bolt-q192.jpg` |
| QA-MAG-069 | Q288 | 낮은 서클의 완드 다루기 갈래: 시전 속도 노드(빠른 손 · 영창 다루기)는 모두 5서클 이상이고 설명에 「시전 시간이 있는 마법」, 뿌리 「완드 다루기」 = 완드가 덜 닳는다 −5 %, 「마력 다듬기」(2서클) = 마나 소모 ×0.98. 찍으면 완드 덜 닳기 합 −15 → 시전마다 ×0.85, 4서클에서 빠른 손 막힘 · 5서클에서 시전 속도 ×1.03² | ① `Grimoire.Progression.WandNodes` · `Grimoire.Progression.TreeBudget`(86 노드 · 100 비용 — 30 ~ 40 %) · `Grimoire.Magic.CastSpeed.Split` | 통과 | ✅ 12-01 | 자동화 240/240 — TreeBudget 「포인트 32 / 비용 100 = 32.0%, 노드 32 / 86 = 37.2%」 |
| QA-MAG-070 | Q296 | 쿠라(Ally): HP 50 → 65 · 질병(감기 · 배탈) 모두 나음 · 출혈 0, 서클 위력 ×1.5 → +22.5, 쓰러진 대상은 HP 그대로 · 질병은 나음, 시전자 없으면 대상 없음. 데이터: `Skillbook_Cure` → `Cure`, 서고지기 목록 300 솔, 에셋 `DA_Spell_Cure` 3서클 · Ally · HP 15 · 두 GE · `Element.Light.Holy` · 연출 묶음 있음 · 15m | ① `Grimoire.Magic.Cure` | 통과 | ✅ 12-02 | 자동화 262/262 · 에셋 `DA_Spell_Cure` 커맨드렛 「Success — 0 error」 |
| QA-MAG-071 | Q296 · R13 | 2인: 호스트가 다른 플레이어를 겨눠 쿠라(콘솔 `Grim.Magic.Cast Cure OtherPlayer`) — 서버가 대상(클라이언트)을 찾아 HP +15 · 출혈 · 감기 나음, 클라이언트 화면에도 사라짐 — [QA-SUR-065](./survival) 와 같은 실행 | ④ `Scripts\Survival\net_check_bleeding.ps1` | 끝 줄 `BLEEDCHECK_RESULT fail=0` | ✅ 12-02 | `BLEEDCHECK_RESULT fail=0`(9/9 — 쿠라 「HP 47 → 62」, 붕대 「상처 2 멎음」 한 번, 둘 다 붕대 1) |
| QA-MAG-004 | R07 · R22 | 상성 표 — 4원소 순환, 빛 ↔ 어둠 극성, 무속성 ×1.0 | ① `Grimoire.Magic.Affinity` | 통과 | ✅ 11-06 | 같음 |
| QA-MAG-005 | R35 | 두 속성 대상의 상성 | ① `Grimoire.Creatures.DualAffinity` | 통과 | ✅ 11-06 | 같음 |
| QA-MAG-006 | R13 | 시전자 즉시 반응(가짜 볼트) · 지연 보정 · TargetData 검증 | ① `Grimoire.Magic.Delivery.Network` + ④ `net_check_delivery.ps1` 클라이언트 `가짜 볼트 발사` | 클라이언트가 누른 순간 가짜 볼트, 서버 판정 뒤 양쪽 상태 같음 | ✅ 11-06 | `delivery.txt` |
| QA-MAG-007 | — | 투사체 틱 의존 순환 경고 없이 돈다 | ④ `delivery` · `controls` 로그 | `LogTick: Warning … would form a cycle` 없음 | ❌ [BUG-002](./bugs) | 서버 215줄 · 클라이언트 423줄 |

## 속성 상호작용 (R16)

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-MAG-010 | R16 | 「양초 예시」 규칙: 불 → 켜짐, 먼 바람 → 커짐, 가까운 바람 → 꺼짐, 물 → 꺼짐 + 젖음 | ① `Grimoire.Interaction.CandleExample` | 통과 | ✅ 11-06 | 자동화 |
| QA-MAG-011 | R16 | 반응 규칙표(10행 이상) · 상태 컴포넌트(복제 · 휴면) · 전파 · 마른 풀이 타고 꺼짐 | ① `Grimoire.Interaction.ReactionTable` · `.Component` · `.Propagation` · `.DryGrassBurnsOut` | 통과 | ✅ 11-06 | 자동화 |
| QA-MAG-012 | R16 · R13 | 2인: 서버 자극 → 양초 켜짐 · 커짐 · 꺼짐 + 젖음, 접속 전 켠 모닥불도 클라이언트에 보임(휴면 깨우기) | ④ `net_check.ps1` | 45 · 55 · 70초 덤프가 서버 · 클라이언트에서 같은 줄 | ✅ 11-06 | `net_check.txt` — 양초 셋 `Burning=1` → `2` → `Wet=1`, 모닥불 `Burning=1` 양쪽 같음 |
| QA-MAG-013 | R16 · R13 | 2인: 원격 클라이언트가 실제 시전으로 켜고 · 키우고 · 끄고 · 물줄기로 끈다 | ④ `net_check_delivery.ps1` | [QA-CHR-013](./character#조준-r17-·-r24) | ✅ 11-06 | `delivery.txt` |
| QA-MAG-014 | R04 · R16 | 비가 야외 양초를 끄고 적신다(2인) | ④ `net_check_weather.ps1` | 비 뒤 양초 꺼짐 · 젖음 양쪽 | ✅ 11-06 — 비 뒤 양초 셋 `Wet=2.00` 서버 · 클라이언트 같음 | `weather.txt` |
| QA-MAG-015 | R26 | 기본 공격은 사물에 「충격」만 — 양초가 켜지지 않는다 | ④ `net_check_controls.ps1` 57~61초 | 4연타 뒤 양초 상태 그대로(`Burning=1` 유지) | ✅ 11-06 | `controls.txt` |

## 기본 공격 · 성장

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-MAG-020 | R26 · Q120 | 기본 공격: 무속성 · 비용 0 · 쿨 0 · 숙련도 안 쌓임, 연타 리듬, 4연타째 강타. 연타 창 = **마지막 발부터 1초**, 사이의 슬롯 마법 · 방패는 끊지도 세지도 않음, 창 밖 행동은 되살리지 않음 | ① `Grimoire.Magic.BasicAttack.Definition` · `.Rhythm` · `.Combo` + ④ `controls` | 통과 + `기본 공격 1/4 … 4/4 강타` 서버 · 클라이언트 같음 | ✅ 11-08(브랜치 `claude/answers-q116-032c8c`) — `.Combo` 에 0.9초 간격 4발 = 강타(옛 규칙이면 끊김) · 정확히 1초 이어짐 · 1.01초 끊김 · 슬롯 마법 · 방패 사이 3번째 · 끊긴 뒤 행동은 못 살림, `controls` 양쪽 `기본 공격 1/4 … 4/4 강타` | 자동화 · `controls.txt` |
| QA-MAG-062 | Q120 | 실제 입력으로 「기본 공격 2발 → 슬롯 마법 → 기본 공격」이 3번째가 되는가(2인) | ④ `net_check_controls.ps1` 에 시간표 더하기 | 서버 · 클라이언트 `기본 공격 3/4` | ⏸ 시간표를 아직 더하지 않음 — 순수 규칙은 `.Combo`, 슬롯 마법이 부르는 자리는 `UGrimSpellAbility::ActivateAbility` · `EndAbility` | — |
| QA-MAG-021 | Q26 | 숙련도 D~S 등급 · 배수 · 반복 감쇠 · 표 편집 | ① `Grimoire.Magic.Proficiency.*`(7) | 통과 | ✅ 11-06 | 자동화 |
| QA-MAG-022 | R05 · R27 · Q122 | 스킬북: 서클이 낮으면 **봉인된 책**(`Sealed`, 책 사라짐), 승급하면 저절로 `Learned`, 이미 아는 책은 숙련도 +80(C 구간 200 × 0.4), S 면 `AlreadyMastered` | ② `Scripts\Integration\check_growth.ps1` | 그 차례대로 | ✅ 11-07 (Q122 뒤 다시) | `growth.txt` — `스킬북 GrimSkillbook_0 집기(DA_Spell_Fireball) → Sealed` · 덤프 `봉인=1` → 승급 뒤 `봉인 풀림(2서클): DA_Spell_Fireball → Learned`, `이미 앎, 숙련도 +80.0` → `ProficiencyGained`, `AlreadyMastered` |
| QA-MAG-023 | R06 · Q122 | 서클 승급 1 → 2(자격: 숙련도 C 이상 2 · 그중 1서클 마법), 최대 마나 100 → 108(레벨 몫 — 서클은 마나를 바꾸지 않음) | ② 같은 스크립트 + ① `Grimoire.Magic.Proficiency.CircleUp` | `서클 1 → 2`, `마나=108/108` | ✅ 11-07 (Q122 뒤 다시) | `growth.txt` — 승급 전 `C이상 0/2 지금서클마법 0/1 충족=0 슬롯세트=1`, `서클 1 → 2`, 뒤 `서클=2 마나=108/108 … 슬롯세트=2 봉인=0` |
| QA-MAG-024 | R27 | 숙련도 · 슬롯 바꿈이 원격 클라이언트에 복제 | ④ `net_check_controls.ps1` 입력 덤프 · `check_save.ps1` 숙련도 덤프 | 서버가 본 클라이언트 슬롯 = 클라이언트 | ✅ 11-06 (슬롯) | `controls.txt` |

## 완드 · 마법 실패 알림 (Q71 · Q64)

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-MAG-040 | Q71 | 기본 완드 = 실제 장비(내구도 200 · 나무 수리) · 처음 입고 시작 · 닳으면 부러짐(칸에 남음) · 빈 칸 = `Status.WandMissing` · 옛 세이브(v1) 빈 칸에 기본 완드 | ① `Grimoire.Magic.CastFailure.BasicWand` | 통과 | ✅ 11-07 | 자동화 171/171 |
| QA-MAG-041 | Q71 · R13 | 2인: 두 플레이어 모두 기본 완드를 쥐고 시작(서버 · 소유 클라이언트) | ④ `Scripts\Magic\net_check_castfail.ps1` | `시작 장비 1개를 입혔다` ×2, `BaseDump … wandMissing=0 … gear=[0:Wand_Basic(200/200 r0)` | ✅ 11-07 | `Saved/castfail_result2.txt` — `[Server] GrimPlayerState_0 · _1 시작 장비 1개를 입혔다`, 서버 덤프 4 · 클라이언트 덤프 2 `wandMissing=0 … gear=[0:Wand_Basic(200/200 r0)]` |
| QA-MAG-042 | Q71 · Q4 | 2인: 완드를 벗으면 손에서 숨고 마법은 막히며 기본 공격 입력은 주먹질, 다시 입으면 보임 | ④ 같은 스크립트 | `손의 완드 숨김(주먹질)` ×2 · `주먹질` · `입음: Wand_Basic` · `손의 완드 보임` ×2 | ✅ 11-07 | `손의 완드 숨김(주먹질)` ×2 · `[Host]`/`[Server] 주먹질` · `입음: Wand_Basic` ×2 · `손의 완드 보임` ×2, 마지막 덤프 `gear=[0:Wand_Basic(188/200 r0)]` |
| QA-MAG-043 | Q64 · R13 | 2인: 쿨타임 · 마나 부족 · 완드 없음 — **서버가 판정**하고 그 플레이어의 소유 클라이언트만 알림(클라이언트 몫은 클라이언트 로그, 호스트 몫은 서버 로그) | ④ 같은 스크립트 | 서버 `마법 실패 GrimPlayerState_n Cooldown` · `NotEnoughMana` · `NoWand` 각 ×2, 클라이언트 `[Client] 마법 실패 알림 …` 셋 | ✅ 11-07 | 서버 `마법 실패 GrimPlayerState_1 Cooldown 값=1` · `… NotEnoughMana 값=10` · `… NoWand 값=0`(두 플레이어 몫), 클라이언트 `[Client] 마법 실패 알림 NotEnoughMana: 마나가 모자라다 (필요 10)` 등 셋, 서버 로그의 알림은 호스트 몫 셋뿐, `NETCHECK_RESULT fail=0` |
| QA-MAG-044 | Q64 | 2인: 실패 연출 큐 `GameplayCue.Magic.Fizzle` 이 모두에게(다른 플레이어 것도 보임) | ④ 같은 스크립트 | `[Client] 마법 실패 연출` · `[Server] 마법 실패 연출` 각 5번 이상(자기 것 + 상대 것) | ✅ 11-07 | 클라이언트 · 서버 각 6줄(자기 3 + 상대 3) `마법 실패 연출 GrimPlayerCharacter_0|1 …` — 헤드리스는 `이펙트=0`(nullrhi), ③ 에서 `이펙트=1` |
| QA-MAG-045 | Q64 · Q122 | 2인: 서클이 모자란 스킬북(이그니스 2서클)을 가방에서 읽으면 까닭 알림 — Q122 부터는 「봉인된 책」 알림 | ④ 같은 스크립트 | `가방 알림 Sealed Skillbook_Fireball 필요 서클 2` (호스트 · 클라이언트) | ✅ 11-07 (Q122 뒤 다시) | `[Server] 가방 알림 Sealed Skillbook_Fireball 필요 서클 2` · `[Client] 같은 줄`, 스크립트 전체 `NETCHECK_RESULT fail=0` |
| QA-MAG-046 | Q64 | 까닭 고르기 순서(완드 → 서클 → 쿨타임 → 마나) · 기본 공격의 완드 없음은 알리지 않음(주먹질) · 같은 까닭 0.75초에 한 번 | ① `Grimoire.Magic.CastFailure.Classify` · `.BasicWand` | 통과 | ✅ 11-07 | 자동화 171/171 |
| QA-MAG-063 | Q116 | 탈진(`MagicBlockingTags`)은 완드 · 서클보다 먼저 「Exhausted」, 기본 공격이면 알리지 않음(주먹질), 잠까지 겹치면 알리지 않음 · ini 에 기절 차단 태그 없음 | ① `Grimoire.Magic.CastFailure.Classify` · `Grimoire.Magic.Proficiency.Spellbook` + ④ `net_check_survival.ps1` | 통과 + 서버 `마법 실패 … Exhausted` · `주먹질` | ✅ 11-08 | 자동화 · `survival.txt` |
| QA-MAG-047 | Q64 | 화면: HUD 위쪽 실패 알림 한 줄(색 · 글) · 피식 파티클 | ③ `Scripts\QA\shoot_qa.ps1 -Set Fizzle`(느린 시간 1/10 에서 누르고 1초 뒤) | 붉은빛 한 줄, 완드 끝 · 손에서 작은 터짐 | ✅ 11-07 — 「마나가 모자라다 (필요 10)」 · 「완드가 없다 — 주먹만 나간다 …」 위쪽 한 줄, 완드 끝(완드 없으면 빈손 앞)에 작은 터짐 · 완드 없을 때 손의 완드 숨김. 임시 템플릿이라 터짐이 회색보다 하얗다(이펙트 갈래 몫) — [그림](#그림-완드-·-실패-알림) | `qa-castfail-mana.jpg` · `qa-castfail-nowand.jpg`, 로그 `이펙트=1 몽타주=0` |
| QA-MAG-048 | Q64 | 마법 실패 **몸짓**(호그와트 레거시처럼 완드 털기) | ③ 사람 눈 | 몽타주가 재생된다 | ⏸ 11-07 — 애니메이션 에셋이 없어 `FizzleMontage` 가 비어 있다(자리만 — 넣으면 `몽타주=1` 로그). 지금은 파티클만 | — |

## 서클 보상 · 승급 자격 (Q122)

스펙 [성장 — 세 축의 역할](../spec/progression#세-축의-역할-q122), 설계 [마법 — 서클](../systems/magic#서클). 표 `Content/Grimoire/Data/Circles.csv`(수치는 제안).

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-MAG-050 | Q122 | 서클 표 읽기: 10서클 · 빈틈 없음 · 등급 이름이 등급표에 있음 · 해금이 서클이 오를수록 줄지 않음, 잘못된 표(빈틈 · 없는 등급)를 알림 | ① `Grimoire.Magic.Circle.Table` | 통과 | ✅ 11-07 | 자동화 179/179(최종 바이너리로 다시 돌림) |
| QA-MAG-051 | Q122 | ① 수치 보정 — 격 차이 위력 +3%/서클 · 상한 +15%, 마나 −3%/서클 · 상한 −15%, 높은 서클 마법은 0, 숙련도 S × 상한 ≈ 0.64 | ① `Grimoire.Magic.Circle.GapBonus` | 통과 | ✅ 11-07 | 같음 |
| QA-MAG-052 | Q122 | ② 해금 조회 — 슬롯 세트 · 동시 유지 · 각인 단계 · 장비 등급(`CanWearTier` — 2등급은 2서클, 3등급은 4서클) · 출입 ID(누적) | ① `Grimoire.Magic.Circle.Unlocks` | 통과 | ✅ 11-07 | 같음 |
| QA-MAG-053 | Q122 | 승급 자격 — 등급별 마법 수(누적: A 는 B 이상에도 든다) · 지금 서클 마법 하나 이상 · 표 끝 · 실패 Param(등급 · 필요 · 지금) · 승급 · 장비 까닭은 피식 연출 없음 | ① `Grimoire.Magic.Circle.Promotion` · `Grimoire.Magic.Proficiency.CircleUp` | 통과 | ✅ 11-07 | 같음 |
| QA-MAG-054 | Q122 | 마법서: 1서클은 슬롯 세트 1 — 잠긴 칸에 못 놓고 세트도 못 바꿈, 2 · 3서클 책은 봉인(같은 책 또는 `CircleTooLow`), 자격 없으면 승급 실패, 숙련도를 채우면 승급 → 2서클 책 저절로 배움 · 3서클 책은 그대로 · 넘친 마법이 새 세트에, 격 차이 위력 · 마나 배율, 세이브 v2 왕복 | ① `Grimoire.Magic.Circle.Spellbook` | 통과 | ✅ 11-07 | 같음 |
| QA-MAG-055 | Q122 · R13 | 2인: 봉인된 책 — 서버가 기록하고 소유 클라이언트 가방 알림 · 봉인 목록 복제 | ④ `Scripts\Magic\net_check_circle.ps1` | 서버 `봉인된 책 기록: DA_Spell_Fireball (2서클)` ×2, `[Client] 가방 알림 Sealed …`, 클라이언트 덤프 `봉인=1` | ✅ 11-07 | `[Server] GrimPlayerState_0 · _1 봉인된 책 기록: DA_Spell_Fireball (2서클)`, `[Client] 가방 알림 Sealed Skillbook_Fireball 필요 서클 2`, `[Client] Proficiency GrimPlayerState_1 서클=1 … 봉인=1` |
| QA-MAG-056 | Q122 · Q64 · R13 | 2인: 자격 없는 승급을 **서버가 거절**하고 까닭을 그 플레이어의 소유 클라이언트에만 알림(글만) | ④ 같은 스크립트 | 서버 `승급 실패: 서클 1, 다음 2, C이상 0/2` ×2 · `마법 실패 … PromotionGrade` ×2, 클라이언트 `[Client] 마법 실패 알림 PromotionGrade: 승급 자격이 모자라다 — 숙련도 C 이상인 마법 0/2개` | ✅ 11-07 | 서버 `GrimPlayerState_0 · _1 승급 실패: 서클 1, 다음 2, C이상 0/2 지금서클마법 0/1` · `마법 실패 GrimPlayerState_n PromotionGrade 값=10200`, 호스트 `[Server] 마법 실패 알림 PromotionGrade: …0/2개`, 클라이언트 같은 글 `[Client]` |
| QA-MAG-057 | Q122 · R13 | 2인: 숙련도를 채우면 승급 → 봉인 풀려 이그니스 배움, 열린 슬롯 세트 1 → 2(클라이언트도 복제된 서클로 같은 값) | ④ 같은 스크립트 | 서버 `서클 1 → 2` ×2 · `봉인 풀림(2서클): DA_Spell_Fireball → Learned` ×2, 양쪽 덤프 `서클=2 … 슬롯세트=2 봉인=0` | ✅ 11-07 | 서버 `GrimPlayerState_0 · _1 서클 1 → 2` · `봉인 풀림(2서클): DA_Spell_Fireball → Learned` 두 줄, `[Client] Proficiency GrimPlayerState_1 서클=2 마나=108/108 다음=3 B이상 2/2 지금서클마법 0/1 충족=0 슬롯세트=2 봉인=0` |
| QA-MAG-058 | Q122 · R13 | 2인: 격 차이 보정은 **서버가** 피해 Spec · 마나 비용에 붙인다(2서클이 1서클 불씨 = 위력 ×1.03 · 마나 ×0.97) | ④ 같은 스크립트 | 서버 `서클 격 차이 위력 … 피해 10.30 (격 차이 ×1.03 …)` · `격 차이 마나 … 7.28 (×0.97 …)` 두 사람 몫, 클라이언트 로그엔 없음 | ✅ 11-07 | 서버 `[Server] 서클 격 차이 위력 GrimPlayerState_0: DA_Spell_Ember 피해 10.30 (격 차이 ×1.03, 서클 2 · 마법 1서클)` · `… 마나 GrimPlayerState_0: DA_Spell_Ember 7.28 (격 차이 ×0.97 …)`(10 × 숙련도 S 0.75 × 0.97), `_1` 도 같음, `NETCHECK_RESULT fail=0` |
| QA-MAG-059 | Q122 | 화면: 그리모어 「서클」 탭 — 지금 · 다음 서클 보상(① 수치 보정 ② 해금), 승급 자격(조건마다 지금/필요 · 시험 과제), 봉인된 책 목록, 「마법」 탭의 잠긴 슬롯 세트 흐림, 승급 뒤 값이 바뀜 | ③ `Scripts\QA\shoot_qa.ps1 -Set Circle` | 글이 읽히고 넘치지 않음, 1서클은 세트 1 만 진하게 | ✅ 11-07 — 「서클」 탭: 「지금 — 1서클 · 견습」 ① 수치 보정(나보다 낮은 서클 마법일수록 +3% · −3%/서클, 최대 ±15%, 「1서클에선 같은 서클이라 아직 붙지 않는다」, 각인 Ⅰ) ② 해금(슬롯 세트 1 · 동시 유지 1 · 장비 1등급 · 계약 1서클 종 · 데리고 다님 3 · 생물 보관함 10칸(쿠스토디아를 배우면 18칸) · 탑 서고), 「다음 — 2서클」, 「2서클 승급 — 자격이 모자라다 · 숙련도 C 이상 0/2 · 그중 1서클 0/1 · 시험 과제」, 「봉인된 책 — 1권 · 이그니스 2서클 · 불」. 「마법」 탭은 세트 1 만 진하고 2~4 흐림. 승급 뒤 머리 「2서클 · 수습 마법사」, 「지금 1서클 마법은 위력 +3% · 마나 −3%」, 봉인 0권, HUD 「세트 1/2」 · 4번 칸에 이그니스 — [그림](#그림-서클-q122) | `qa-grimoire-circle.jpg` · `qa-grimoire-slotsets.jpg` · `qa-grimoire-circle2.jpg` |
| QA-MAG-061 | Q122 · 성능 | 복제를 바꿨다(소유자 전용 `SealedSpells`) — 네트워크 예산([QA-PRF-006 ~ 008](./perf)) 그대로인가 | `Scripts\Perf\measure.ps1 -Label circle-q122 -Only Net`([언제 재나](../systems/performance#언제-재나-·-최적화-세션)) | 서버 → 클라 ≤ 15 kB/s · 클라 → 서버 ≤ 5 · 서버 틱 ≤ 4 ms · 복제 객체 ≤ 300 | ✅ 11-07 — 서버 보냄 1.99 ~ 4.08 · 클라 보냄 3.07 ~ 3.15 kB/s, 서버 월드 틱 1.12 ~ 1.32 ms, 복제 객체 91 ~ 107(활성 68 ~ 84) | `Saved/Perf/circle-q122/summary.md` |
| QA-MAG-060 | Q122 | 미연결 자리 — 각인 최고 단계 · 동시 유지 · 출입 ID · 4서클 이상 시험 과제 | — | 표 · 조회 함수만(시스템이 생기면 연결) | ⏸ 11-07 — 각인대 · 유지 마법 · 출입 · 지역 과제 시스템이 아직 없다. 장비 등급은 연결됐지만 지금 장비가 모두 1등급이라 화면에서 막히는 장면이 없다(① 로만 확인) | — |

### 그림 (서클 Q122)

![QA-MAG-059 — 1서클: 그리모어 「서클」 탭(보상 · 승급 자격 · 봉인된 책)](/qa/qa-grimoire-circle.jpg)
![QA-MAG-059 — 1서클: 「마법」 탭의 잠긴 슬롯 세트 2~4](/qa/qa-grimoire-slotsets.jpg)
![QA-MAG-059 — 승급 뒤 2서클: 1서클 마법 보정 +3% · −3%, 봉인 풀림, HUD 세트 1/2](/qa/qa-grimoire-circle2.jpg)

### 그림 (완드 · 실패 알림)

![QA-MAG-047 — 마나 부족: 위쪽 알림 + 완드 끝 터짐](/qa/qa-castfail-mana.jpg)
![QA-MAG-047 — 완드 없음: 위쪽 알림 + 빈손 앞 터짐(손의 완드 숨김)](/qa/qa-castfail-nowand.jpg)

## 연출 · 그리모어 (R21)

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-MAG-030 | R21 | 책 액터 · 떠 있기 · 시전마다 한 장 · 고른 쪽까지 넘김 · 거두기, 속성 문양 찾기 | ① `Grimoire.MagicFX.Book.*`(5) · `.Sigil.*`(2) · `.CastMotion.*`(2) | 통과 | ✅ 11-06 | 자동화 |
| QA-MAG-031 | R21 | 시전할 때마다 **상대 화면에서도** 내 책장이 넘어간다(M1.5 완료 기준 ⑤) | ③ 2인 화면 | 상대 화면에서 책장이 넘어감 | ⏸ 두 창을 동시에 찍는 시나리오가 아직 없다 — 넘김은 Cast 큐(복제)로 돌고 큐 복제는 ④ 로 확인됨 | — |
| QA-MAG-032 | — | 볼트 이펙트(섬광 · 몸통 · 터짐) 모양 | ③ `Scripts\MagicFX\capture_bolt.ps1` | [QA-FX-004](./fx) | ✅ 11-06 | `qa-fx-ember-bolt.jpg` |
| QA-MAG-033 | R21 | 시전 순간 완드 휘두름 · 책 빛남 | ③ `shoot_qa.ps1 -Set Pose` | [QA-CHR-024](./character#그림) | ✅ 11-06 | `qa-pose-cast.jpg` |

![QA-MAG-068 — 물 · 바람 · 빛 볼트(Q192), 왼쪽부터 날아가는 순서](/qa/qa-mag-bolt-q192.jpg)

## 라피스 · 풀멘 · 마쿨라 (M6 갈래 C)

설계 [라피스 · 풀멘 · 마쿨라](../systems/magic#lane-c-spells) · 책 [스킬북](../spec/skillbooks). 브랜치 `claude/spell-lane-7a04d8`.

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-MAG-072 | R16 | 저주: 걸린 대상은 받는 피해 ×1.15(10 초, 다시 걸면 시간만 처음부터), 마쿨라 한 방 12 < 이그니스 30 ÷ 2 | ① `Grimoire.Magic.Curse` | 90 → 78.5 → 67 · 새 대상 12 → 13.8 | ✅ 12-06 — 통과 | 자동화 |
| QA-MAG-073 | R16 | 감전: 풀멘이 젖은 대상을 맞히면 ×1.5 · 감전 0.5 초(시전 막힘 · 걸음 0), 500 cm 안의 젖은 대상 둘까지 ×0.5 로 튐, 마른 · 먼 대상은 그대로 | ① `Grimoire.Magic.WetShock` | 맞은 52 · 가까운 젖은 76 · 마른 100 · 먼 100, 감전 · 기절 태그 | ✅ 12-06 — 통과 | 자동화 |
| QA-MAG-074 | — | 라피스 포물선: 방향 계산, 벽(X=800)에 막히면 벽 앞에서 사라지고 벽이 없으면 더 멀리 | ① `Grimoire.Magic.Delivery.Lob` | 최대 X 600 ~ 800 · 사라짐, 벽 없으면 > 1000 | ✅ 12-07 — 통과(Magic · MagicFX · Factions · Shop · Interaction · Survival.Bleeding 66/66). 12-06 첫 실행은 시험 틀의 잘못으로 실패했다(한 엔진 프레임 안에서 여러 번 틱 → 투사체가 한 걸음 뒤 멈춤, 가장 멀리 X=30) — 틱마다 `++GFrameCounter` | 자동화 |
| QA-MAG-075 | R16 | 라피스 자극(땅 1.0): 깨지는 것은 깨지고(`State.Broken`) 불은 꺼지며 보통 물체는 그대로 | ① `Grimoire.Magic.Lapis.Stimulus` | 반응 표 그대로 | ✅ 12-06 — 통과 | 자동화 |
| QA-MAG-076 | — | 세 책 · 에셋 값(마쿨라 < 이그니스 ÷ 2, 보임 묶음 있음, 쿨다운 다름), 서고 책 넷(라피스 60), 책 **12 권 모두 얻는 길이 있음**(유적 상자 둘은 갈래 Q 까지 경고) | ① `Grimoire.Magic.SkillbookSpells` · `Grimoire.Factions.LibraryBooks` · `Grimoire.Magic.SkillbookSources` · `Grimoire.Shop.*` | 통과, `Missing` 0 | ✅ 12-06 — 다섯 모두 통과. 책 12 권: 길 있음 10 · 폐허 상자 대기 2(파크툼 이그니스 · 테라 — 경고) · 길 없음 0 | 자동화 |
| QA-MAG-077 | R13 · R16 | 2인: 클라이언트가 세 책을 읽고 유니콘(1500 HP)에 마쿨라 → 라피스 → (물 자극 뒤) 풀멘 — 서버 · 클라이언트 덤프의 HP · 저주 · 젖음이 같음 | ④ `Scripts\Integration\net_check_delivery.ps1` | 양쪽 `MagicTarget Unicorn hp=` 같은 값, 마쿨라 뒤 `cursed=1`, 풀멘 뒤 HP 가 저주 · 젖음 배율만큼 줄어듦 | ✅ 12-07 — 세 책 읽음 · 서클 3. 서버 = 클라이언트: 마쿨라 뒤 hp=1483.3 cursed=1, 라피스 뒤 1466.2 cursed=1(서버 「피해 14.84」 × 저주 1.15 = 17.1), 물 자극 뒤 풀멘 1418.2 wet=1.00 cursed=0(10 초 지나 풀림), 서버 「감전(젖음) 피해 ×1.50 마비 0.50초」. 앞선 두 번은 클라이언트 시계가 1.3 ~ 3.5 초 앞서 책을 덜 읽고 적시기 전에 쐈다 — 시간표를 5 초 여유로 고침 | `Saved/NetCheck/delivery` |
| QA-MAG-078 | R21 | 이펙트 색 · 톤: 라피스(흙) · 풀멘(흰 심 · 금빛 번개) · 마쿨라(보라 볼트 · 보랏빛 표지)가 속성색을 따르고 **빨강을 쓰지 않음**(적 공격 경고와 헷갈리지 않게), 낮 · 밤에 있던 마법 옆에서 | ③ 화면 | 속성이 한눈에 갈리고 경고색과 겹치지 않음 | ✅ 12-07 — 빨강 없음, 넷이 갈린다([보드](/qa/magic-lane-c-colors.jpg) — 위 밝은 방 · 아래 어두운 방). 라피스: 흙빛 쐐기 돌 + 흰 꼬리, 포물선은 4 m 에서 얕다. 풀멘: 흰 심 곧은 번개 · 크림 별꽃 터짐, 어두운 방을 따뜻한 노랑으로 채움(이그니스의 주황 · 빨강과 갈림), 1 초 뒤 완드 끝 깨끗(Sweep → Flick 고친 뒤). 마쿨라: 짙은 보라 볼트 · 보랏빛 가시 고리. **약한 칸 둘**(사용자 판단): ① 저주 표지가 어두운 방에서는 또렷하지만 보라보다 흰빛에 가깝고, 밝은 방에서는 가는 줄만 겨우 보인다([확대](/qa/magic-lane-c-curse.jpg)) ② 풀멘의 꺾인 가지가 이 거리에서 안 보여 번개보다 창처럼 읽힌다 | [보드](/qa/magic-lane-c-colors.jpg) · [표지 확대](/qa/magic-lane-c-curse.jpg), `fx_showcase.py --only cast_ember,cast_lapis,cast_fulmen,cast_macula_creature` |
