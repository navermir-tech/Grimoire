---
aside: false
---

# 생물 리깅 기준 — 관절 · 뼈 · 가중치 · 동작 · 자동 검사

<script setup>
import { withBase } from 'vitepress'  // 그림 링크(href)는 base(/Grimoire/)가 저절로 붙지 않는다 — img src 는 붙는다
</script>

> 상태: **기준 초안 · 「전」 검수 — 메인 보고** · 2026-12-02. 사용자(2026-12-02): 「리깅을 제대로 해봐. 관절이라는 개념도 좀 학습을 하고... 다리가 늘어나거나 하지 않게 하고. 만약 필하면 자료 조사를 좀 해서 어떻게 해야 리깅을 잘하는지 학습도 좀 해.」
>
> 이 페이지가 리깅의 정본 기준이다. 종마다 한 일은 [마법 생물 3D](./creature-3d#rigging) · [젬냥 리깅](./mascot-3d#rig), 검사 항목은 [QA — 리깅](../qa/rigging).

## 한 줄 요약 {#summary}

- **뼈는 늘어나지 않는다.** 동작은 뼈를 **돌리기만** 한다(몸 전체를 옮기는 뿌리 뼈만 자리 이동). 늘이기는 일부러 쓰는 몇 뼈만 — 그 이름을 이 문서에 적는다.
- **관절 = 실제로 도는 자리.** 뼈 머리는 메시 관절(무릎 · 발목 · 어깨) 단면의 가운데에, 굽는 방향은 그 동물의 해부대로. 무게는 관절 양쪽 두 뼈가 나눠 갖는다.
- **발은 땅에 붙는다.** 디딘 발은 움직이지 않고(제자리 동작이면 땅 속도로만 뒤로), 몸은 땅을 파고들지 않는다 — 다리는 IK 로 풀고 키로 굽는다(늘이기 끈 IK).
- **모든 몸 × 모든 동작 × 모든 프레임을 자동으로 잰다** — [자동 검사 기준값](#auto-check). 통과 못 하면 게임에 넣지 않는다.

## 조사 — 무엇을 배웠나 {#research}

자료를 열어 확인한 것만 적었다(원문을 옮기지 않고 우리 말로 줄임).

| 주제 | 배운 것 | 출처 |
|---|---|---|
| 뼈 구조 | 뼈 = 머리(도는 자리) → 꼬리. 뼈 로컬 Y 가 뼈 방향 · 굴림(roll) 축. 굴림은 키를 넣기 전에 맞춘다 — 같은 축 둘레 FK 회전이 같은 뜻이 되게 | [Blender — 뼈 구조](https://docs.blender.org/manual/en/latest/animation/armatures/bones/structure.html) · [굴림](https://docs.blender.org/manual/en/latest/animation/armatures/bones/editing/bone_roll.html) |
| 이어진 뼈 | 「Connected」 = 자식 머리가 부모 꼬리에 붙음. 자식은 부모의 자리 · 회전 · **크기**를 물려받는다 | [Blender — 관계](https://docs.blender.org/manual/en/latest/animation/armatures/bones/properties/relations.html) |
| Rigify | 메타리그(사람 · 네발 · 고양이 · 늑대 · 말 · 상어 — **새는 없음**)를 메시에 맞춘 뒤 생성. 1 단위 = 1 m. 발 사슬(`limbs.paw`)은 이어진 4 ~ 5 뼈이고 쉰 자세에서 정강이가 허벅지 · 발과 나란하면 안 된다(굽는 방향을 못 정함). 생성 리그는 「구부러지고 늘어나는」 다리라 키를 그 리그에 넣으면 늘이기를 꺼야 한다 | [Rigify 기초](https://docs.blender.org/manual/en/4.2/addons/rigging/rigify/basics.html) · [Rigify 다리](https://docs.blender.org/manual/en/4.2/addons/rigging/rigify/rig_types/limbs.html) |
| IK | 사슬 길이 · 폴(pole) 목표가 무릎 · 팔꿈치가 향할 쪽을 정한다. 「Stretch」는 뼈의 IK Stretch 가 0 보다 클 때만 — 변형 뼈는 **0** | [Blender — IK](https://docs.blender.org/manual/en/latest/animation/constraints/tracking/ik_solver.html) · [IK 개요](https://docs.blender.org/manual/en/latest/animation/armatures/posing/bone_constraints/inverse_kinematics/introduction.html) |
| 자동 가중치(뼈 열) | 뼈에서의 거리로 무게. 복잡한 몸은 손질이 필요하다. 망가진 면 · 떨어진 조각이면 실패 — Tripo 메시는 UV 이음 정점을 먼저 붙인다 | [Blender — 스키닝](https://docs.blender.org/manual/en/latest/animation/armatures/skinning/parenting.html) · [개발자 메일](https://lists.blender.org/pipermail/bf-committers/2013-September/041737.html) |
| 무게 정리 | Limit Total(정점마다 뼈 수 한도) · Normalize All(합 1) | [Blender — 무게 편집](https://docs.blender.org/manual/en/latest/sculpt_paint/weight_paint/editing.html) |
| 부피 | 보통 스키닝(선형)은 굽힌 관절이 홀쭉해진다(180° 에서 거의 0). 쿼터니언 스키닝은 부피를 지키지만 180° 에서 튄다. 언리얼은 선형이라 블렌더의 Preserve Volume · B-Bone 모양을 믿지 않는다 | [Blender — Armature 모디파이어](https://docs.blender.org/manual/en/latest/modeling/modifiers/deform/armature.html) · [Kavan 2007](https://users.cs.utah.edu/~ladislav/kavan07skinning/kavan07skinning.html) |
| 언리얼 영향 수 | 기본 정점마다 4 또는 8 뼈(플랫폼). 무제한 영향은 프로젝트 설정 · 다시 가져오기. 권장 문턱 8, 실제 한도 12 | [Epic — 스켈레탈 렌더 경로](https://dev.epicgames.com/documentation/en-us/unreal-engine/skeletal-mesh-rendering-paths-in-unreal-engine) |
| IK 릭 | Full Body IK 에는 **Allow Stretch**(끌 것), Limb IK 는 늘이기가 없다 · 경첩 축 · 한도 | [Epic — IK 릭 솔버](https://dev.epicgames.com/documentation/en-us/unreal-engine/ik-rig-solvers-in-unreal-engine) |
| 리타깃 | 사슬 = 시작 · 끝 뼈, 리타깃 자세가 서로 같아야 한다. **다리를 늘이는 설정**: FK 사슬 「Translation Mode」의 Stretch 류(→ **None**), Stretch Chains 단계, 골반 이동 배율 · 오프셋, 소스 크기, IK 목표 배율 · 블렌드 — 다리엔 None · 늘이기 단계 없음 · FBIK Allow Stretch 끔 | [Epic — 리타깃](https://dev.epicgames.com/documentation/en-us/unreal-engine/ik-rig-animation-retargeting-in-unreal-engine) · [리타깃 단계(5.8)](https://dev.epicgames.com/documentation/en-us/unreal-engine/retargeting-operation-stack-in-unreal-engine-5-8) |
| 발 미끄러짐 | 재생 속도 · 보폭 맞춤은 ±15 ~ 20 % 안이 업계 관행 — 넘으면 동작을 따로 | [Epic — Lyra 블로그](https://www.unrealengine.com/tech-blog/adapting-lyra-animation-to-your-ue5-game) · [포즈 워핑](https://dev.epicgames.com/documentation/en-us/unreal-engine/pose-warping-in-unreal-engine) |
| 게임 리깅 실무 | 메시 변환 없음 · 기준 자세에서 묶음 · 뼈에 크기 없음 · 한 위계 · 메시가 관절에 맞음. 영향 4 권장(최대 8). 무게는 관절 양쪽 두 뼈가 나누고 자세를 바꿔 가며 칠한다 | [CRYENGINE — 캐릭터 준비](https://cryengine.com/docs/static/engines/cryengine-5/categories/23756816/pages/23307986) · [영향 수](https://www.cryengine.com/docs/static/engines/cryengine-5/categories/23756816/pages/23307988) · [Roblox — 스키닝](https://create.roblox.com/docs/art/modeling/skin-a-humanoid-model) |
| 해부 — 걷는 발 | 발바닥(곰 · 사람) · 발가락(개 · 고양이 · 새 — 뒤꿈치 듦) · 굽(말 · 사슴 — 발끝) | [Plantigrade](https://en.wikipedia.org/wiki/Plantigrade) · [Digitigrade](https://en.wikipedia.org/wiki/Digitigrade) · [Unguligrade](https://en.wikipedia.org/wiki/Unguligrade) |
| 해부 — 다리 관절 | 「거꾸로 무릎」은 뒷발목(hock), 말의 앞 「무릎」은 손목(carpus). 팔꿈치 꼭지는 뒤 · 굽히면 아래팔이 앞 · 위로, 손목 꼭지는 앞 · 굽히면 발이 뒤 · 위로, 무릎 꼭지는 앞 · 굽히면 정강이가 뒤로, 뒷발목 꼭지는 뒤 · 굽히면 발이 앞 · 위로. 말은 무릎과 뒷발목이 함께 굽는다 | [Hock](https://en.wikipedia.org/wiki/Hock_(anatomy)) · [말 앞다리](https://en.wikipedia.org/wiki/Equine_forelimb_anatomy) · [대동물 해부 — 앞다리](https://open.lib.umn.edu/largeanimalanatomy/chapter/thoracic-limb-forelimb/) · [뒷다리](https://open.lib.umn.edu/largeanimalanatomy/chapter/pelvic-limb/) · [개 · 고양이 앞다리 끝](https://open.lib.umn.edu/dogcatanatomylabguide/chapter/part-4-distal-thoracic-limb/) · [Stifle](https://en.wikipedia.org/wiki/Stifle_joint) |
| 해부 — 새 | 무릎은 깃털 속에 숨어 앞을 향하고, 보이는 「거꾸로 무릎」은 발목(경부족근골 ↔ 부척골). 다리 셋째 마디 = 부척골 | [Bird legs](https://en.wikipedia.org/wiki/Bird_legs) · [Tarsometatarsus](https://en.wikipedia.org/wiki/Tarsometatarsus) |
| 해부 — 날개 | 새: 위팔 → 노 · 자뼈 → 손허리(손목뼈 붙음) → 손가락(첫째가 작은날개). 팔꿈치와 손목은 함께 접힌다(한 번의 접기로 키) · 박쥐: 손목에서 긴 손가락 넷이 펴지고 막이 팔 · 손가락 · 몸 · 뒷다리를 잇는다 | [Bird anatomy](https://en.wikipedia.org/wiki/Bird_anatomy) · [Stowers 2017](https://doi.org/10.1098/rsif.2017.0224) · [Bat](https://en.wikipedia.org/wiki/Bat) |

## 몸 형태별 관절 지도 {#joint-map}

꼭지 = 옆에서 볼 때 관절이 뾰족하게 튀어나온 쪽(머리 쪽이 「앞」). **굽힘 = 꼭지가 더 뾰족해지는 쪽, 반대 꺾임 = 꼭지가 반대쪽으로 넘어감**(검사가 잡는다).

### 네발 {#quadruped}

| 다리 | 관절(뼈 → 뼈, Rigify 이름) | 꼭지 | 굽히면 | 반대로 넘어가도 되는 각 |
|---|---|---|---|---|
| 앞 | 어깨(`shoulder` → `front_thigh`) | 앞 | 팔꿈치가 뒤 · 위로 | 10° |
| 앞 | 팔꿈치(`front_thigh` → `front_shin`) | **뒤** | 아래팔이 앞 · 위로 | 10° |
| 앞 | 앞발목 = 손목, 「앞 무릎」(`front_shin` → `front_foot`) | 앞 | 발이 뒤 · 위로 접힘 | 25°(디딜 때 젖혀짐) |
| 뒤 | 무릎(`thigh` → `shin`) | 앞 | 정강이가 뒤로 | 10° |
| 뒤 | 뒷발목 = hock, 「거꾸로 무릎」(`shin` → `foot`) | **뒤** | 발이 앞 · 위로 | 10° |
| 둘 다 | 발가락 마디(`foot` → `toe`) | — | 디딜 때 크게 젖혀진다 | 재지 않음 |

- **걷는 발에 따라 다른 것**: 발바닥(곰 · 오초) — 뒷발목이 땅 가까이, 발 뼈(`foot`)가 땅에 눕는다. 발가락(개 · 여우 · 고양이 · 젬냥) — 뒤꿈치를 들고 발가락으로 선다, 뒷발목은 다리 높이의 약 1/4. 굽(말 · 사슴 · 켈피 · 멧돼지 · 바로메츠) — 발목뼈(대롱뼈)가 길고 곧으며 굽 하나로 선다, 발굽 위 마디(fetlock)는 디딜 때 뒤로 젖혀진다.
- 어깨뼈(`shoulder`)는 몸통 옆에 붙어 앞뒤로 미끄러진다 — 걸음에서 조금(±8°)만 돌린다.
- 같은 무릎 · 뒷발목이 함께 굽는 말 · 사슴은 키도 함께 준다(무릎 굽힘의 약 0.8 배를 뒷발목에).

### 두 발 새 · 페리톤 {#biped-bird}

| 관절 | 꼭지 | 메모 |
|---|---|---|
| 엉덩이 → 허벅지 | — | 허벅지는 몸 속에 숨어 거의 안 보인다 — 다리 뿌리는 **몸무게 중심 바로 아래** |
| 무릎(허벅지 → 정강이) | 앞 | 깃털 · 털 속. 보이지 않지만 뼈는 있어야 다리가 몸에 묻히지 않는다 |
| 발목 = 「거꾸로 무릎」(정강이 → 부척골/대롱뼈) | **뒤** | 보이는 꺾임. 굽히면 발이 앞 · 위로 |
| 발가락 · 굽 | — | 새: 앞 셋 · 뒤 하나 발가락 / 페리톤: 사슴 굽 하나 |

- **페리톤 = 다리 둘**(사슴 다리 둘 + 새 몸 · 날개). 시트가 다리 넷으로 나오면 시트를 다시 — 뼈대로 고칠 일이 아니다. 다리 뼈는 사슴 뒷다리(허벅지 · 정강이 · 대롱뼈 · 발굽 위 마디 · 굽)를 새 몸무게 중심 아래 두 개, 날개는 아래 「새 날개」.
- 걸음은 한 발씩(두 발 디딤 ↔ 한 발 디딤), 머리를 앞뒤로 까딱인다(새) — 몸이 디딘 발 위로 옮겨 간다.

### 날개 {#wings}

| 날개 | 뼈(뿌리 → 끝) | 접는 법 |
|---|---|---|
| 새(페리톤 · 할시온 · 번개매 · 천둥새) | 어깨 → 위팔 → 아래팔(노 · 자뼈) → 손허리 → 손가락 + 깃 부채 뼈(뒤 가장자리) | 팔꿈치 · 손목이 **함께** Z 로 접힌다(한 값으로 키). 깃은 손 · 아래팔에 붙어 부채처럼 겹친다 |
| 비막(볼퍼팅어 · 박쥐형) | 어깨 → 위팔 → 아래팔 → 손목 → 긴 손가락 3 ~ 4(막 가장자리) | 손가락이 모이며 막이 접힌다. 막은 뒷다리 · 꼬리까지 이어져 다리를 움직이면 막도 늘어난다(막은 늘어나는 것이 원래 — 검사에서 따로 센다) |
| 젬냥 막 날개 여섯 | `wing<번호>.<L·R>` · `.001` · `.002` + `wing<번호>_fan`(뒤 가장자리 펼침), 위에서 아래로 1 · 2 · 3, 부모 `spine.008` | 위 날개일수록 많이 눕혀 등 위로 · 뒤로 젖힘([젬냥 리깅](./mascot-3d#rig-bones)) |

- 날개 묶음은 네발 공용 뼈대에 **덧붙이는 모듈**이다 — 다리 · 척추 이름 · 위계는 그대로라 다리 동작을 나눠 쓴다([날개 달린 네발](./creature-3d#winged)).

### 꼬리 · 어인 · 껍데기 · 해파리 {#other-bodies}

| 몸 | 뼈 | 규칙 |
|---|---|---|
| 꼬리(네발 · 젬냥) | 뿌리에서 끝으로 마디 4 ~ 12, 끝으로 갈수록 짧게 | 휘는 각은 마디마다 나누고(한 마디에 몰면 꺾여 찢어진다), 뒤따름은 마디마다 늦게. 굵기를 키우는 것(젬냥 놀람 · 휨 부피)은 **일부러 늘이는 예외** — 길이 축(Y)은 1 |
| 어인(세이렌) | 위 = 사람 상체(척추 · 팔 · 목 · 머리), 아래 = 꼬리 사슬 6 ~ 8 + 꼬리지느러미 둘 | 헤엄 = 몸 물결(마디마다 같은 각 · 늦은 위상). 땅에서는 꼬리를 깔고 상체를 세운다 — 꼬리 앞 마디 둘이 땅에 닿는다 |
| 등딱지(거북) | 등딱지 = 몸통 뼈 하나(굽지 않음), 목 · 꼬리 사슬, 네 다리는 짧은 발바닥 다리 | 등딱지 메시는 몸통 뼈에 **100 %**(다리 무게가 번지면 껍데기가 물렁해진다). 목 · 다리는 껍데기 안으로 들어가므로 무게는 껍데기 가장자리에서 끊는다 |
| 껍데기(달팽이) | 껍데기 뼈 하나 + 몸(발) 사슬 4 ~ 6 + 더듬이 둘 × 2 마디 | 껍데기 100 % 한 뼈. 움직임 = 발 사슬 물결(앞으로 가는 파동). 더듬이는 늘었다 줄었다 하는 동물이라 **더듬이만 크기 예외** |
| 해파리 | 갓 뼈 하나(크기 예외 — 맥박) + 촉수마다 사슬 4 ~ 6 | 갓 오므림은 크기로(예외로 적음), 촉수는 회전 사슬 · 뒤따름. 촉수끼리 무게 섞이지 않게 |

## 뼈 · IK · 가중치 규칙 {#rules}

### 뼈 {#rules-bones}

1. **뼈 머리 = 관절이 실제로 도는 자리**: 메시 관절 단면의 가운데(팔꿈치 · 앞발목 · 뒷발목은 다리 반지름의 1 배 안 — 검사 「관절 ↔ 단면 가운데」). 메타리그를 경계 상자로 늘여 맞추는 것만으로는 틀린다(불씨여우 — 아래 「전」).
2. **굽는 방향이 보이게**: 쉰 자세에서 무릎 · 팔꿈치 · 발목을 해부 방향으로 조금(5 ~ 15°) 굽혀 둔다 — 곧은 다리는 IK 가 어느 쪽으로 굽힐지 모른다.
3. **굴림(roll)**: 다리 뼈의 굽힘 축이 몸 옆축(X)과 맞게. 우리 스크립트는 월드 옆축 둘레로 돌리므로 굴림이 달라도 뜻은 같지만, 언리얼 Limb IK · 리타깃은 뼈 축을 쓴다.
4. **크기 없는 뼈**: 뼈대 · 메시 물체 배율 1(크기는 데이터에 굽는다 — `blender_rig_cleanup.py`). 뼈에 크기 키를 넣지 않는다. **예외 목록**(일부러 늘이는 뼈): 젬냥 얼굴 `lid.` · `eye.` · `lips.` · `cheek.`(자리 옮김) · 꼬리 부피(꼬리 마디 X · Z 크기 — 블렌더는 부모의 고르지 않은 크기를 자식에 비틀어 물려 1 ~ 2 % 달라 보이지만 언리얼은 비틀지 않는다) · 앞으로 해파리 갓 · 달팽이 더듬이.
5. **뼈 이름 · 위계는 게임 · 리타깃 계약**: 네발 공용 31 + 모듈(날개 · 젬냥 덧뼈). 바꾸면 언리얼 스켈레톤을 새로 만들어야 하고 애님 · 소켓이 깨진다.

### IK {#rules-ik}

1. 다리 자세는 **IK 로 풀고 FK 회전 키로 굽는다**(게임은 애님만 재생 — 런타임 IK 없음). 스크립트(`art/tools/rig_legs.py` — 만드는 중, 예정)가 두 뼈 해석 IK(위 · 아랫다리)로 발목 자리를 맞추고, 발 뼈 · 발가락은 각을 따로 준다.
2. **늘이기 없음**: 목표가 다리 길이보다 멀면 끝까지 펴고 멈춘다(늘이지 않는다). 블렌더 IK 를 쓰면 `ik_stretch = 0`.
3. **굽는 쪽은 해부 표대로**(위 관절 지도) — 폴 대신 꼭지 방향을 직접 고른다.
4. 언리얼 리타깃: FK 사슬 Translation Mode **None**, Stretch Chains 단계 없음, Full Body IK Allow Stretch 끔, 골반 이동 배율 1.

### 가중치 {#rules-weights}

1. 정점마다 뼈 **4 개까지**(젬냥처럼 털 · 막이 많은 몸은 8 — 언리얼 기본 한도 안), 합 1, 0.01 아래 버림.
2. 관절 곁 정점은 **그 관절 양쪽 두 뼈**가 나눠 갖는다. 무게가 반반인 자리(가중치 이음)는 관절 머리에서 짧은 마디의 35 % 안.
3. **번짐 막기**: 다리끼리(왼 · 오, 앞 · 뒤) 섞이지 않게 — 배 · 가슴 털은 다리 뼈가 아니라 몸통 뼈. 허벅지 가죽은 **허벅지 뼈**가 갖는다(뿌리 뼈 ↔ 정강이로 건너뛰면 다리를 흔들 때 허벅지 가죽이 늘어난다 — 재칼로프 「전」).
4. 굳은 부위(뿔 · 껍데기 · 등딱지 · 발굽 · 부리)는 한 뼈 100 %.
5. 관절마다 **45° 굽혀 보기(ROM)** 로 늘어남을 본다 — 검사가 자동으로.

## 동작 규칙 {#rules-motion}

1. **발 미끄러짐**: 디딘 발은 땅에 붙어 있다. 제자리 걷기 · 뛰기는 디딘 발이 **땅 속도**(종 데이터 `RigBody.WalkAnimSpeed` · `RunAnimSpeed` 와 같은 값)로 곧게 뒤로 간다. 게임 재생 속도 배율은 1 ± 0.2 안에서 쓰고, 넘으면 동작을 따로 만든다.
2. **땅 파고듦**: 몸 정점은 땅 아래로 키의 1 % 넘게 들어가지 않는다(꼬리 · 날개 막 · 늘어진 털 끝은 따로). 눕기 · 죽기는 몸 옆이 땅에 **닿게**(뜨지도 묻히지도 않게) 프레임마다 뿌리 높이를 맞춘다.
3. **반대 꺾임 없음**: 모든 관절이 관절 지도의 꼭지 방향으로만 굽는다.
4. **되풀이 동작**은 첫 · 끝 프레임이 같고, 한 번 동작은 끝 자세에 멈춘다.
5. **늘이기 끔**: 공용 동작 스크립트의 기본값은 늘이기 없음(뼈 자리 · 크기 키 없음, 뿌리만 자리). 예외 뼈는 이름으로만 켠다.

## 자동 검사 기준값 {#auto-check}

도구: 블렌더 `art/tools/rig_check.py`(모든 동작 × 모든 프레임) + 시트 `art/tools/rig_check_sheet.py`(옆 · 앞 · 3/4, 문제 프레임 빨간 테) + 언리얼 `Scripts/Creatures/rig_check_ue.py`(가져온 · 리타깃한 애님의 뼈 길이).

| 항목 | 재는 법 | 실패 |
|---|---|---|
| 뼈 길이 | 부모 머리 ↔ 자식 머리 거리 ÷ 쉰 자세(뿌리 · 예외 뼈 빼고) | 1 % 넘게 다름 |
| 뼈 크기 | 뼈 행렬 크기 | 1 % 넘게 다름(예외 뼈 빼고) |
| 찢어짐 | 메시 모서리 늘음 비(지금 ÷ 쉰 자세) | 비 2.5 넘고 키의 1 % 넘게 늘어난 모서리가 하나라도(막 · 얼굴 예외 빼고) |
| 다리 늘어남 | 다리 뼈 무게가 있는 모서리 늘음 비 99.9 백분위 | 1.6 넘음 |
| 관절 자리 | ① 관절 ↔ 그 자리 단면 가운데 거리 ÷ 다리 반지름 ② 가중치 이음 ↔ 관절 ÷ 짧은 마디 ③ 관절마다 해부 방향 45° 굽혀 곁 모서리 늘음 비 99 백분위 | ① 1 넘음(팔꿈치 · 앞발목 · 뒷발목 — 어깨 · 무릎은 몸통 가죽이 섞여 참고) ② 0.35 넘음 ③ 1.5 넘음 또는 찢어짐 |
| 반대 꺾임 | 옆에서 본 굽힘 각(꼭지 앞 = +, 부모 뼈 옆축 둘레 — 몸이 굴러도 같은 뜻) | 곧게 편 자리(쉰 자세가 이미 젖혀졌으면 그 자리)를 넘어 꼭지 반대로 허용각(관절 지도) 넘게 |
| 발 미끄러짐 | 디딤(발 정점이 땅 위 키의 2 % 안) 시작 때 가장 낮은 발 정점들을 고정해 디딤 끝까지 땅 속도 밖으로 움직인 가장 큰 거리 | 2 cm 와 키의 3 % 중 큰 값 넘음 |
| 땅 파고듦 | 몸 정점(꼬리 · 막 빼고) 가장 낮은 높이 ↔ 땅(쉰 자세 가장 낮은 높이) | 키의 1 % 넘게 아래 |
| 가중치 | 빈 정점 · 합 ≠ 1 · 정점마다 뼈 수 · 다리 둘 넘게 섞인 정점 | 빈 정점 · 합 ≠ 1 이 있음, 5 뼈 넘음(젬냥 9 넘음) |

## 「전」 검수 — 2026-12-02 {#before}

게임 안 리깅 몸(검은 개 · 재칼로프), 확인 맵의 Rigify 공용 뼈대(불씨여우), 젬냥 동작 24 를 모두 쟀다(`art/rigcheck/before/*.md` · `.json`). 몸 색 노랑 → 빨강 = 모서리 1.6 → 3 배 늘어남, 빨간 테 = 기준 넘음.

| 몸 · 동작 | 뼈 길이 | 찢어짐 모서리 | 다리 늘음 p99.9 | 반대 꺾임 | 파고듦 mm | 미끄러짐 cm | 까닭 |
|---|---|---|---|---|---|---|---|
| 검은 개 걷기(Tripo) | 0 % | 69 | 3.20 | 0 | 6 | 10.9 | 뒷발가락 Tripo 무게(6.3 배 · 75 mm), 앞발 미끄러짐 |
| 검은 개 달리기 | 0 % | 45 | 2.84 | 8 | 66 | 49.0 | **공용 스크립트가 팔꿈치를 반대로**(+41°) · 무릎 · 뒷발목도 굽힘 반대 방향 키, 발 고정 없음 |
| 검은 개 가만히 | 0 % | 0 | 1.08 | 0 | 11 | 3.6 | 척추 숨쉬기가 앞다리를 끌고 감(발 고정 없음) |
| 검은 개 죽기 | 0 % | 58 | 2.05 | 12 | **153** | 56.9 | 팔꿈치 반대 · 쓰러질 때 몸이 땅에 묻힘 |
| 재칼로프 뛰기(게임 걷기) | 0 % | 269 | 6.88 | 0 | 11 | 10.4 | **허벅지 가죽 무게가 뿌리 ↔ 정강이로 건너뜀**(허벅지 뼈 몫 없음) — 뒷다리를 흔들면 엉덩이 털이 5 배 늘어남 |
| 재칼로프 죽기 | 0 % | 465 | **14.57** | 0 | 100 | 24.5 | 같은 까닭(12 배 · 140 mm) + 묻힘 |
| 불씨여우(Rigify) 달리기 | 0 % | 195 | 5.24 | 12 | 116 | 137.7 | **관절 자리가 메시와 2 ~ 3 반지름 어긋남**(경계 상자 자동 맞춤) — 앞다리가 눈에 띄게 늘어남 + 공용 스크립트 반대 꺾임 |
| 젬냥 걷기 · 나르기 | 0 % | 3 | 2.38 | 11 | 56 | 19.6 ~ 27.1 | 공용과 같은 다리 함수(팔꿈치 반대) · 발 고정 없음 |
| 젬냥 앞으로 날기 · 활공 | 0 % | 420 ~ 475 | 5.09 | 12 | 0 | — | 늘어뜨린 다리 접기가 팔꿈치 · 뒷발목 반대(+29° · +14°) |
| 젬냥 앉기 · 잠 둘 · 놀람 · 반가움 | 0 % | 198 ~ 613 | 3.3 ~ 3.8 | 0 | 6 ~ 74 | — | 접은 다리 · 목 · 꼬리 밑 털(알던 것 — 마스코트 세션 「남은 벌어짐」) |
| 젬냥 가만히 · 말하기 · 날갯짓 · 깜빡 · 입 셋 | 0 % | 0 | ≤ 1.3 | 0 | ≤ 4 | ≤ 0.5 | 통과 |

- **뼈 길이는 어디서도 늘지 않았다**(블렌더 키는 회전만 — 젬냥 꼬리 부피 · 얼굴은 예외). 사용자가 본 「다리가 늘어남」은 **뼈가 아니라 가죽(메시)** 이다: ① 관절 자리가 메시 관절과 어긋남(불씨여우), ② 무게가 관절을 건너뜀(재칼로프 허벅지), ③ 관절을 해부와 반대로 굽힌 키(공용 동작 · 젬냥 걷기 · 날기)가 다리를 펴서 뒤로 젖히며 관절 곁 가죽을 늘임.
- 발 미끄러짐 · 파고듦은 모든 스크립트 동작이 **발을 땅에 고정하지 않는 FK** 라서다.
- **언리얼**(`rig_check_ue.py`, 애님 41 — `art/rigcheck/before/ue_before.md`): 게임이 쓰는 애님(검은 개 · 재칼로프 세트, 젬냥 24)은 뼈 길이 · 크기 0 %. 불씨여우 리타깃 걷기는 골반(`spine.004` — 리타깃 뿌리)이 참조 자세보다 11.6 % 옮겨진다(리타깃 골반 이동 — 다리는 FK 라 몸이 뜨거나 가라앉는다). 게임이 안 쓰는 옛 가져오기 셋(`SK_BlackDog_walk` · `SK_Jackalope_hop` 둘)은 이름 없는 보조 뼈(`bone_24` · `bone_10`)가 42 ~ 44 % 늘어 있다(크기를 데이터에 굽기 전 판) — 지울 후보.

<a :href="withBase('/art/rigging/before-fox.jpg')" target="_blank"><img src="/art/rigging/before-fox.jpg" alt="불씨여우 전 — 달리기 앞다리 늘어남 · 죽기"></a>

<a :href="withBase('/art/rigging/before-jackalope.jpg')" target="_blank"><img src="/art/rigging/before-jackalope.jpg" alt="재칼로프 전 — 뛰기 · 죽기 엉덩이 가죽 늘어남"></a>

<a :href="withBase('/art/rigging/before-blackdog.jpg')" target="_blank"><img src="/art/rigging/before-blackdog.jpg" alt="검은 개 전 — 걷기 뒷발 · 달리기 · 죽기"></a>

젬냥 동작 24(긴 그림): <a :href="withBase('/art/rigging/before-gemew.jpg')" target="_blank">before-gemew.jpg</a>

## 다시 재기 {#reproduce}

```powershell
$B = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
# 몸 하나 × 모든 동작(--speed 는 종 데이터 WalkAnimSpeed · RunAnimSpeed 와 같은 cm/s)
& $B -b --factory-startup -P art/tools/rig_check.py -- art/creatures/black-dog/rig/SK_BlackDog_set.glb <결과 폴더> --name blackdog --speed walk=73,run=530
& $B -b --factory-startup -P art/tools/rig_check.py -- art/creatures/jackalope/rig/SK_Jackalope_set.glb <결과 폴더> --name jackalope --speed hop=85,walk=32
& $B -b --factory-startup -P art/tools/rig_check.py -- art/creatures/foxfire-fox/rig/SK_FoxfireFox_set.glb <결과 폴더> --name fox --speed run=530
& $B -b --factory-startup -P art/tools/rig_check.py -- art/mascot/gemew/rig/SK_Gemew.blend <결과 폴더> --name gemew --shots 4
python -X utf8 art/tools/rig_check_sheet.py <결과 폴더>     # sheets/<이름>__overview.jpg · <이름>__<동작>.jpg
# 언리얼(가져온 · 리타깃한 애님 뼈 길이) — 결과 Saved/RigCheck/ue_<라벨>.md
$env:GRIM_RIGCHECK_LABEL = "before"
& "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\Grimoire.uproject" -run=pythonscript -script="$PWD\Scripts\Creatures\rig_check_ue.py" -unattended -nop4 -nosplash -nullrhi
```
