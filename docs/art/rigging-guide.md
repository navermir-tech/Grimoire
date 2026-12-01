---
aside: false
---

# 생물 리깅 기준 — 관절 · 뼈 · 가중치 · 동작 · 자동 검사

<script setup>
import { withBase } from 'vitepress'  // 그림 링크(href)는 base(/Grimoire/)가 저절로 붙지 않는다 — img src 는 붙는다
</script>

<style>
.sheet-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(360px, 1fr)); gap: 12px; margin: 12px 0 24px; }
.sheet-grid figure { margin: 0; border: 1px solid var(--vp-c-divider); border-radius: 8px; overflow: hidden; background: var(--vp-c-bg-soft); }
.sheet-grid img { display: block; width: 100%; height: auto; }
.sheet-grid figcaption { padding: 6px 10px; font-size: 13px; }
</style>

> 상태: **기준 · 검사 도구 · 공용 스크립트 · 고침 · 언리얼 전 · 후 — 메인 보고** · 2026-12-02. 사용자(2026-12-02): 「리깅을 제대로 해봐. 관절이라는 개념도 좀 학습을 하고... 다리가 늘어나거나 하지 않게 하고. 만약 필하면 자료 조사를 좀 해서 어떻게 해야 리깅을 잘하는지 학습도 좀 해.」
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
| 털 가죽 늘음(2 판 조사) | 굽힌 관절 둘레가 늘어나는 것은 선형 스키닝 · 무게 경사 탓. 고치는 길(비용 순): ① 무게 다듬기(런타임 비용 0) ② 구운 보조 · 비틀림 뼈(뼈 몇 개 · 애님 BP 없음) ③ 교정 모프(커브로 구동 — 나나이트 스켈레탈과 안 맞고 애님 BP 필요) ④ 듀얼 쿼터니언(베타) · 포즈 드라이버(실험) · ML 디포머(무거움). **우리 메시에서는 ① 만으로 가장 나았다** — [가죽 늘음 2 판](#skin-stretch) | [Epic — 스켈레탈 렌더 경로](https://dev.epicgames.com/documentation/en-us/unreal-engine/skeletal-mesh-rendering-paths-in-unreal-engine) · [Kavan 2007](https://users.cs.utah.edu/~ladislav/kavan07skinning/kavan07skinning.html) |
| 언리얼 glTF 영향 수 | 언리얼 5.8 glTF 가져오기(Interchange)는 정점마다 `JOINTS_0` · `WEIGHTS_0` 만 읽는다 — **4 뼈**. 블렌더에서 8 뼈로 내보내면 블렌더 검사만 좋아지고 게임에서는 잘린다 | 엔진 소스 `Plugins/Interchange/.../GLTFCore/Private/GLTF/GLTFMesh.cpp` `GetJointInfluences` |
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

1. 다리 자세는 **IK 로 풀고 FK 회전 키로 굽는다**(게임은 애님만 재생 — 런타임 IK 없음). 스크립트(`art/tools/rig_legs.py`)가 두 뼈 해석 IK(위 · 아랫다리)로 발목 자리를 맞추고, 발 뼈 · 발가락은 각을 따로 준다.
2. **늘이기 없음**: 목표가 다리 길이보다 멀면 끝까지 펴고 멈춘다(늘이지 않는다). 블렌더 IK 를 쓰면 `ik_stretch = 0`.
3. **굽는 쪽은 해부 표대로**(위 관절 지도) — 폴 대신 꼭지 방향을 직접 고른다.
4. 언리얼 리타깃: FK 사슬 Translation Mode **None**, Stretch Chains 단계 없음, Full Body IK Allow Stretch 끔, 골반 이동 배율 1.

### 가중치 {#rules-weights}

1. 정점마다 뼈 **4 개까지**(젬냥처럼 털 · 막이 많은 몸은 8 — 언리얼 기본 한도 안. **glTF 로 가져오는 몸은 4** — 언리얼 glTF 는 `JOINTS_0` 만 읽는다), 합 1, 0.01 아래 버림.
2. 관절 곁 정점은 **그 관절 양쪽 두 뼈**가 나눠 갖는다. 무게가 반반인 자리(가중치 이음)는 관절 머리에서 짧은 마디의 35 % 안.
3. **번짐 막기**: 다리끼리(왼 · 오, 앞 · 뒤) 섞이지 않게 — 배 · 가슴 털은 다리 뼈가 아니라 몸통 뼈. 허벅지 가죽은 **허벅지 뼈**가 갖는다(뿌리 뼈 ↔ 정강이로 건너뛰면 다리를 흔들 때 허벅지 가죽이 늘어난다 — 재칼로프 「전」).
4. 굳은 부위(뿔 · 껍데기 · 등딱지 · 발굽 · 부리)는 한 뼈 100 %.
5. 관절마다 **45° 굽혀 보기(ROM)** 로 늘어남을 본다 — 검사가 자동으로.
6. **무게 경사는 미터로 넓게**: 관절 둘레의 무게가 바뀌는 폭은 메시 모서리 수가 아니라 거리로 잰다 — Tripo 메시는 1 ~ 2 mm 모서리가 섞여 있어, 이웃 평균으로 편 경사가 몇 mm 에 몰리면 그 작은 모서리가 3 ~ 10 배 늘어난다. 동작을 굽고 나서 `blender_rig_relax.py`(쉰 자세 거리 가우스 평균)로 편다 — [가죽 늘음 2 판](#skin-stretch). 이때 사타구니 · 가슴 밑 가운데 줄은 왼 · 오 다리 무게가 조금 섞인다(검사 「다리 둘 넘게 섞임」 40 ~ 400 정점) — 두 다리가 반대로 흔들리는 그 자리를 반씩 따르게 하는 것이라 3번의 예외로 둔다.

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
| 이음 벌어짐 | 쉰 자세에서 같은 자리 · 같은 재질인 정점(UV 이음에서 갈라진 정점) 무리가 움직일 때 벌어진 거리 | 0.5 mm 넘음 — 무게가 서로 다르면 이음이 열려 뒤가 비친다(언리얼에서 털에 흰 줄) |
| 찢어짐(눈에 보이는 벌어짐) | 메시 모서리 늘음 비(지금 ÷ 쉰 자세) | 비 **3** 넘고 키의 **2 %** 넘게 늘어난 모서리가 하나라도(막 · 얼굴 예외 빼고) |
| 다리 늘어남 | 다리 뼈 무게가 있는 모서리 늘음 비 99.9 백분위 | **2.0** 넘음(다리 가죽이 두 배 넘게 늘어난 곳이 1/1000 넘음) |
| 관절 자리 | ① 관절 ↔ 그 자리 단면 가운데 거리 ÷ 다리 반지름 ② 가중치 이음 ↔ 관절 ÷ 짧은 마디 ③ 관절마다 해부 방향 45° 굽혀 곁 모서리 늘음 비 99 백분위 | ① 1 넘음(팔꿈치 · 앞발목 · 뒷발목 — 어깨 · 무릎은 몸통 가죽이 섞여 참고) ② 0.35 넘음 ③ 1.5 넘음 또는 찢어짐 |
| 반대 꺾임 | 옆에서 본 굽힘 각(꼭지 앞 = +, 부모 뼈 옆축 둘레 — 몸이 굴러도 같은 뜻) | 곧게 편 자리(쉰 자세가 이미 젖혀졌으면 그 자리)를 넘어 꼭지 반대로 허용각(관절 지도) 넘게 |
| 발 미끄러짐 | 디딤(발 정점이 땅 위 키의 2 % 안) 시작 때 가장 낮은 발 정점들을 고정해, 그 정점들이 땅에 닿아 있는 동안 땅 속도 밖으로 움직인 가장 큰 거리. 몸이 30° 넘게 기울면(쓰러짐 · 구름) 재지 않는다 | 2 cm 와 키의 3 % 중 큰 값 넘음 |
| 땅 파고듦 | 몸 정점(꼬리 · 막 빼고) 가장 낮은 높이 ↔ 땅(쉰 자세 가장 낮은 높이) | 키의 1 % 넘게 아래 |
| 가중치 | 빈 정점 · 합 ≠ 1 · 정점마다 뼈 수 · 다리 둘 넘게 섞인 정점 | 빈 정점 · 합 ≠ 1 이 있음, 5 뼈 넘음(젬냥 9 넘음) |

**기준을 고친 것(측정 뒤)**: 초안의 찢어짐 「2.5 배 · 키 1 %」 · 다리 늘음 「1.6」은 재기 전에 정한 값이었다. 고친 검은 개가 그림에서 늘어남이 보이지 않는데도 털 조각 가닥(1 cm 모서리 2.5 배)을 세어 실패로 나왔다. 그래서 ① 찢어짐 = 젬냥 마스코트 세션이 이미 쓰던 「벌어짐 3 배 · 15 mm」(키 0.78 m)를 키 비율로(3 배 · 키 2 %), ② 다리 늘음 = 2.0(선형 스키닝은 크게 굽힌 관절 바깥이 늘어난다 — 고친 검은 개 갤럽 1.8 · 죽기 1.95 가 그림에서 늘어남이 안 보임)으로 고쳤다. 뼈 길이 1 % · 반대 꺾임 · 미끄러짐 · 파고듦은 그대로.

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

## 고친 것 {#fixes}

| 까닭(「전」) | 고침 | 어디 |
|---|---|---|
| 공용 동작이 팔꿈치 · 무릎 · 뒷발목을 해부와 반대로 굽힘 | 관절마다 꼭지 방향 표(관절 지도)를 두고, 다리는 **두 뼈 해석 IK** 로 풀어 무릎 · 팔꿈치가 해부 쪽을 향하게. 닿지 않으면 발 뼈를 엉덩이 쪽으로 세우고(뒤꿈치 듦) 그래도 멀면 편 채 멈춤 — **늘이지 않음** | `art/tools/rig_legs.py` |
| 발 고정 없는 FK — 미끄러짐 · 파고듦 | 걷기 · 달리기 · 뛰기는 디딘 발 볼이 땅 속도로 곧게 뒤로(IK), 가만히는 네 발 고정, 죽기는 발 디딘 채 주저앉아 왼발 선 둘레로 구르고 프레임마다 몸을 땅에 맞춤. 보폭은 **다리가 닿는 범위 안**(늘이지 않는 다리가 디딤 처음 · 끝에 닿게)으로 줄이고 다리마다 디딤 가운데를 옮김 | `art/tools/blender_quadruped_actions.py` · `rig_legs.plan_gait` |
| 휘두르는 발이 땅을 끎(발바닥 털) | 휘두르는 발 메시의 가장 낮은 점이 들어 올린 높이의 0.7 배는 뜨게 목표를 올림 | `rig_legs.plant_clear` |
| 어깨뼈가 가만히 있어 위팔을 뒤로 보낼 때 어깨 관절이 반대로 꺾임(재칼로프) | 어깨뼈가 위팔을 반쯤 따라 돈다 | `rig_legs.Legs.plant` |
| 엉덩이 보조 뼈(Tripo `bone_36` 등)가 가만히 있어 허벅지 사이 털이 늘어남 | 옆 보조 뼈는 같은 쪽 허벅지 돌림의 반, 가운데(꼬리 밑)는 두 허벅지 평균의 1/4 을 따름(실무의 「보조 · 비틀림 뼈」) | `blender_quadruped_actions.follow_hips` |
| 재칼로프 허벅지 가죽이 뿌리 ↔ 정강이로 건너뜀 | 다리 부위를 **닫힌 대리 메시 뼈 열**로 다시 칠함(뼈 열용 복사 뼈대 — 꼬리를 다음 관절 머리로, 땅에 있는 뿌리 뼈는 변형 끔) | `art/tools/blender_rig_weights.py --mode heat` |
| 검은 개 옆구리에 허벅지 무게 0.23(갤럽에서 3 배) · 발바닥에 정강이 무게(디딘 발바닥이 미끄러짐) | 있던 Tripo 무게를 다듬기: 위팔 · 허벅지 무게는 그 뼈에서 뼈 길이 0.6 ~ 1.3 배 안만, 다리끼리 섞임 끊기, 땅에 닿는 발바닥 · 발가락은 발 뼈끼리만, 다리 부위 매끄럽게(20 번), 정점마다 4 뼈 | `blender_rig_weights.py --mode smooth` |
| 불씨여우 관절이 메시와 다리 반지름 2 ~ 3 배 어긋남 | 메타리그를 경계 상자로 늘이지 않고 **발에서 다리 기둥 중심선을 위로 따라가** 단면 가운데에 관절, 높이는 발 종류별 해부 비율(늑대 메타리그 = 발가락 걷기, 발바닥 · 굽), 쉰 자세에서 해부 방향으로 조금 굽힘, 굴림 = 로컬 X 가 몸 옆 | `art/tools/blender_rigify_quadruped.py --foot digi\|plant\|ungu --debug` |
| 젬냥 걷기 · 뛰기 · 나르기 팔꿈치 반대, 서 있는 동작에서 발이 끌림, 날기 다리 접기 반대 | 걷기 · 뛰기 = 공용 걸음(주기 24 · 12 프레임 그대로), 서 있는 동작 13 = 네 발 고정, 날기 접기 = 아래팔 앞 · 아래 / 뒷발 아래로, 뛰어오르기 · 내려앉기 = 디딘 발 ↔ 늘어뜨림 섞기 | `art/mascot/blender_gemew_actions.py` |
| 고친 판을 언리얼에서 보니 털에 흰 줄(이음이 열림 — 검은 개 41 mm) | 가중치 매끄럽게 하기를 **같은 자리 정점을 한 점으로 붙인 위상**에서(무리 이웃 = 구성원 이웃 합, 값은 무리 모두 같게) · 검사에 「이음 벌어짐」 | `blender_rig_weights.py` · `rig_check.py` |
| 만드는 동안 쓰던 함정 | ① 보조 뼈 찾기가 Rigify 골반(`spine.004`)을 보조 뼈로 잡아 허벅지를 따라 돌렸다(여우 척추가 7 cm 들림) — 이름 표에 골반을 넣음 ② 보폭 프레임 수를 반올림하면 닿는 폭을 넘어 속도를 줄여야 했다 — 내림 ③ 뼈 열이 7 mm 복셀 대리 메시에서 전부 비었다(검은 개 · 여우) — 복셀 · 면 수를 바꿔 다시(1.6 · 2.5 · 0.7 배) ④ Rigify 맞춤 `--debug` 의 점검용 관 · 공 메시가 GLB 에 남아 언리얼에 정적 메시 31 개와 이름이 다른 스켈레탈 메시(`SM_FoxfireFox`)가 생겼다 — 내보내기 전에 지움 ⑤ 여우 굽힘을 `spine.006` 부터로(허벅지가 `spine.005` 자식) · 몸 가운데 줄 규칙을 매끄럽게 할 때마다 다시 — 둘 다 나아지지 않거나 나빠져 되돌림 | — |

### 「후」 — 블렌더 검사(모든 동작 × 모든 프레임) {#after}

`art/rigcheck/after/*.md` · `.json`, 시트 `docs/public/art/rigging/after-*.jpg`.

| 몸 · 동작 | 뼈 길이 | 이음 벌어짐 | 찢어짐 | 다리 늘음 p99.9 | 반대 꺾임 | 파고듦 mm | 미끄러짐 cm | 판정 | 전 → 후 |
|---|---|---|---|---|---|---|---|---|---|
| 검은 개 트롯(새 — 게임 걷기 300 cm/s) | 0 % | 0 | 0 | 2.53 | 0 | 0 | 0.1 | ❌ 남음 | (전: Tripo 걷기 — 찢어짐 69 · 다리 늘음 3.20 · 미끄러짐 10.9 · 게임 300 cm/s 를 73 cm/s 애님 3 배 상한으로) |
| 검은 개 걷기(천천히 73 cm/s — 게임 안 씀) | 0 % | 0 | 0 | 1.93 | 0 | 0 | 0.1 | ✅ | — |
| 검은 개 달리기(갤럽 800 cm/s) | 0 % | 0 | 0 | 2.55 | 0 | 0 | 0.0 | ❌ 남음 | 찢어짐 45 → 0 · 반대 꺾임 8 → 0 · 파고듦 66 → 0 · 미끄러짐 49 → 0.0 · 다리 늘음 2.84 → 2.55 |
| 검은 개 가만히 | 0 % | 0 | 0 | 1.21 | 0 | 0 | 0.2 | ✅ | 미끄러짐 3.6 → 0.2 |
| 검은 개 죽기 | 0 % | 0 | 4 | 2.85 | 0 | 0 | 0.6 | ❌ 남음 | 찢어짐 58 → 4 · 파고듦 153 → 0 · 반대 꺾임 12 → 0 |
| 재칼로프 뛰기(게임 걷기 220 cm/s) | 0 % | 0 | 3 | 2.81 | 0 | 0 | 0.1 | ❌ 남음 | 찢어짐 269 → 3 · 다리 늘음 6.88 → 2.81 · 미끄러짐 10.4 → 0.1 |
| 재칼로프 빠른 뛰기(새 — 게임 달리기 650 cm/s) | 0 % | 0 | 16 | 3.37 | 0 | 0 | 0.0 | ❌ 남음 | (전: 달리기 애님 없이 뛰기 85 cm/s 를 3 배 상한으로) |
| 재칼로프 걷기(천천히) · 가만히 | 0 % | 0 | 1 · 0 | 2.43 · 1.11 | 0 | 0 | 0.1 · 0.0 | ❌ · ✅ | — |
| 재칼로프 죽기 | 0 % | 0 | 4 | 2.45 | 0 | 0 | 0.9 | ❌ 남음 | 찢어짐 465 → 4 · 다리 늘음 14.57 → 2.45 · 파고듦 100 → 0 |
| 재칼로프 암컷 몸(뿔 절반) | 0 % | 0 | 2 ~ 26 | 2.43 ~ 3.37 | 0 | 0 | ≤ 0.9 | 가만히 ✅ · 나머지 ❌ | 수컷과 같은 뼈대 · 동작 |
| 불씨여우 걷기 · 트롯 · 달리기(새) | 0 % | 0 | 1 · 7 · 8 | 2.97 · 3.63 · 4.13 | 0 | 0 | 0.1 | ❌ 남음 | (전: 개 걷기 리타깃 — 골반 11.6 %, 달리기 찢어짐 195 · 다리 늘음 5.24 · 파고듦 116 · 미끄러짐 138) 앞다리 늘어남이 그림에서 사라짐 |
| 불씨여우 가만히 · 죽기 | 0 % | 0 | 0 · 2 | 1.14 · 3.37 | 0 | 0 | ≤ 0.4 | ✅ · ❌ | 죽기 찢어짐 184 → 2 · 파고듦 103 → 0 · 반대 꺾임 12 → 0 |
| 젬냥 24 | 0 %(예외 뼈 빼고) | 0 | | | **0** | | 모두 한도 안 | **✅ 14** / ❌ 10 | 전 ✅ 6 |

- **모든 몸 × 모든 동작에서 0 또는 기준 안**: 뼈 길이 · 크기(예외 뼈 빼고) · **이음 벌어짐** · **반대 꺾임** · **발 미끄러짐** · 땅 파고듦(젬냥 잠 둘 · 물어 오기 빼고).
- **통과**: 검은 개 가만히 · 천천히 걷기, 재칼로프 · 여우 가만히, 젬냥 14(가만히 · 알리기 · 말하기 · 삐침 · 날갯짓 · 깜빡 · 입 셋 · 떠 있기 · 뛰어오르기 · 내려앉기 · 그 밖).
- **재생 배율 1**: 게임은 생물을 종 데이터 걷기 · 달리기 속도 그대로 움직인다(`AGrimCreature` MaxWalkSpeed). 그 속도에 맞춘 트롯 · 갤럽 · 빠른 뛰기를 더해 애님 땅 속도 = 이동 속도(배율 1.0 — 메인 기준 ±15 ~ 20 %). 빠를수록 디딤 비율을 줄여(갤럽 0.2 · 빠른 뛰기 0.1 — 실제 네발처럼) 늘이지 않는 다리가 닿는 보폭으로 빠르기를 낸다. 대신 다리를 크게 휘둘러 털 가죽 늘음이 2.5 ~ 3.4 로 올랐다.
- **남은 것**(가죽 늘음 p99.9 2.3 ~ 3.9 · 찢어짐 1 ~ 6 모서리 — 「다리가 늘어나 보이는」 큰 늘어남은 사라졌다, 그림 참고). 이음을 닫기 전(흰 줄 판)에는 검은 개 넷이 모두 통과로 나왔다 — 이음이 열려 가죽이 덜 늘어난 것처럼 재졌던 것이라, 지금 값이 정직한 값이다.
  - 검은 개 달리기 · 죽기: 갤럽 · 쓰러짐에서 허벅지 · 어깨 둘레 털(Tripo 털 조각)이 크게 굽힌 관절 바깥으로 늘어남.
  - 재칼로프: 엉덩이 · 꼬리 밑 늘어진 털 끝(뒷발목 높이 아래로 늘어진 털이 꼬리 밑 보조 뼈와 발허리에 나뉨). 털 끝을 몸에만 붙이면 오히려 15 개로 늘었다.
  - 불씨여우: 엉덩이(허벅지 ↔ 허리 `spine.005` ↔ 꼬리 밑) 가죽 — 꼬리 밑 몸 가운데 줄에서 좌우 허벅지 무게가 맞닿아 엇갈려 흔들 때 늘어남. 가운데 줄 규칙을 반복마다 다시 쓰면 오히려 나빠졌다.
  - 젬냥 10: 앉기 · 잠 둘 · 앞으로 날기 · 활공 · 반가움 · 놀람 · 물어 오기 셋(찢어짐 11 ~ 87 — 전 119 ~ 613) · 걷기 · 뛰기 · 나르기 다리 늘음 2.4 ~ 2.7. 접은 다리 · 목 · 꼬리 밑 털과 막 날개 곁 — 마스코트 세션이 알던 「남은 벌어짐」과 같은 자리. 잠 둘은 몸통을 땅에 맞춰(접은 다리 털이 땅에 묻힘 53 · 74 mm) 파고듦 기준에 걸린다 — [Q360](../spec/decisions#미결-질문).
  - 다음 판 방향: 크게 굽히는 관절(엉덩이 · 어깨)에 「보조 뼈가 반쯤 따라 도는」 실무 방식을 공용 뼈대 모듈로(지금은 Tripo 엉덩이 보조 뼈만), 털 조각 끝은 가중치를 가까운 몸 뼈 쪽으로 넓게 섞기.

**종마다 가장 나빴던 프레임 — 같은 각도 전 · 후**(왼쪽 둘 = 전 · 오른쪽 둘 = 후, 아래 숫자 전 → 후, `art/tools/rig_before_after.py`):

<a :href="withBase('/art/rigging/ba-fox.jpg')" target="_blank"><img src="/art/rigging/ba-fox.jpg" alt="불씨여우 전 · 후 — 가장 나빴던 프레임"></a>

<a :href="withBase('/art/rigging/ba-jackalope.jpg')" target="_blank"><img src="/art/rigging/ba-jackalope.jpg" alt="재칼로프 전 · 후 — 가장 나빴던 프레임"></a>

<a :href="withBase('/art/rigging/ba-blackdog.jpg')" target="_blank"><img src="/art/rigging/ba-blackdog.jpg" alt="검은 개 전 · 후 — 가장 나빴던 프레임"></a>

젬냥 동작 24 전 · 후(긴 그림): <a :href="withBase('/art/rigging/ba-gemew.jpg')" target="_blank">ba-gemew.jpg</a>

**관절 점**(옆 · 앞 — 노란 큰 공 = 다리 관절, `art/tools/rig_joint_view.py`):

<a :href="withBase('/art/rigging/joints-board.jpg')" target="_blank"><img src="/art/rigging/joints-board.jpg" alt="검은 개 · 재칼로프 · 불씨여우 · 젬냥 관절 점"></a>

동작마다 접촉 시트:

<a :href="withBase('/art/rigging/after-fox.jpg')" target="_blank"><img src="/art/rigging/after-fox.jpg" alt="불씨여우 후 — 새 걷기 · 달리기 · 가만히 · 죽기"></a>

<a :href="withBase('/art/rigging/after-jackalope.jpg')" target="_blank"><img src="/art/rigging/after-jackalope.jpg" alt="재칼로프 후 — 걷기 · 뛰기 · 가만히 · 죽기"></a>

<a :href="withBase('/art/rigging/after-blackdog.jpg')" target="_blank"><img src="/art/rigging/after-blackdog.jpg" alt="검은 개 후 — 걷기 · 달리기 · 가만히 · 죽기"></a>

젬냥 동작 24(긴 그림): <a :href="withBase('/art/rigging/after-gemew.jpg')" target="_blank">after-gemew.jpg</a>

### 언리얼 전 · 후 — 리깅 확인 맵(낮 · 밤) {#ue}

다시 가져온 뒤(`Scripts/Creatures/import_rig_bodies.ps1` — 여우는 `-Clean`) 리깅 확인 맵 `L_RigCheck` · `L_RigCheck_Night`(`build_rig_check_map.py` — 다른 세션의 `L_CreatureCheck` 는 안 건드림)에서 같은 자리 · 같은 카메라로 동작 한 주기를 10 장씩 찍어 왼쪽 = 전 · 오른쪽 = 후로 이었다(`shoot_rig_gif.ps1` · `make_rig_gif.py`).

- **언리얼 뼈 길이**(`rig_check_ue.py`, `art/rigcheck/after/ue_after.md`): 애님 46 중 43 ✅ — 게임 애님 모두 뼈 길이 · 크기 0 %. ❌ 3 은 게임이 안 쓰는 옛 가져오기(보조 뼈 42 ~ 44 % — [Q361](../spec/decisions#미결-질문)). 리타깃 여우 걷기(골반 11.6 %)는 새 여우 공용 걷기로 바뀌며 폴더와 함께 지워졌다.
- **종 데이터**: 검은 개 걷기 = 트롯(`SK_BlackDog_settrot` 300 cm/s) · 달리기 = 갤럽 800 cm/s, 재칼로프 걷기 = 뛰기 220 · 달리기 = 빠른 뛰기(`SK_Jackalope_sethopfast`) 650 cm/s · 달리기 시작 400 · 암컷 몸 그대로 — 모두 게임 이동 속도와 같아 재생 배율 1. 재질 슬롯은 모두 `MI_<종>_Set` · `_SetF` · 젬냥 셋(회색 몸 없음).
- **처음 판의 흰 줄**: 고친 몸을 처음 가져왔을 때 검은 개 · 재칼로프 털에 가는 흰 줄이 보였다 — UV 이음이 열린 것([고친 것](#fixes) 마지막 줄). 아래는 이음을 닫은 판.

<div class="sheet-grid">
<figure v-for="g in ['BlackDogWalk', 'BlackDogRun', 'JackalopeHop', 'JackalopeRun', 'FoxWalk', 'FoxRun', 'GemewWalk', 'GemewRun', 'GemewGlide']" :key="g">
<a :href="withBase('/art/rigging/ue-' + g + '.gif')" target="_blank"><img :src="withBase('/art/rigging/ue-' + g + '.gif')" :alt="g + ' 전 · 후(낮)'" loading="lazy"></a>
<figcaption>{{ g }} — 낮 · <a :href="withBase('/art/rigging/ue-' + g + '-night.gif')" target="_blank">밤</a></figcaption>
</figure>
</div>

- 볼 것: 검은 개 걷기 — 전은 Tripo 걷기, 후는 게임 걷기 속도(300 cm/s)의 트롯. 재칼로프 달리기 — 전에는 달리기 애님이 없었다(뛰기를 3 배로). 여우 걷기 — 전(개 걷기 리타깃)은 앞다리가 길게 늘어나 땅을 짚었고, 후는 관절이 다리 안에서 꺾인다. 검은 개 달리기 — 전은 팔꿈치가 뒤로 젖혀지고 발이 땅에 묻혔다. 재칼로프 뛰기 — 전은 엉덩이 · 허벅지 가죽이 늘어났다. 젬냥 걷기 — 전은 앞다리 팔꿈치가 반대로 꺾였다.

### 땅 속도 — 종 데이터(RigBody)와 같아야 한다 {#speeds}

| 몸 | 동작 | 땅 속도 cm/s | 주기 s | 게임 이동 속도 → 재생 배율 |
|---|---|---|---|---|
| 검은 개 | 트롯(게임 걷기) · 갤럽(게임 달리기) · 천천히 걷기 | **300** · **800** · 73 | 0.29 · 0.25 · 0.50 | 걷기 300 · 달리기 800 → **1.0** (`make_creature_species.py` `RIG_BODY`) |
| 재칼로프 | 뛰기(게임 걷기) · 빠른 뛰기(게임 달리기) · 천천히 걷기 | **220** · **629** · 32 | 0.25 · 0.25 · 0.67 | 걷기 220 → **1.0** · 달리기 이동 650 ÷ 애님 629 → **1.03**(4 판 공용 다리 모듈로 다시 구움 — 기둥 앞다리 보폭 범위가 줄어 650 → 629, `RigBody.RunAnimSpeed` 629), 달리기 시작 400 |
| 불씨여우 | 걷기 · 트롯 · 달리기 | 37 · 130 · 235 | 0.54 · 0.29 · 0.25 | 게임 종 데이터 없음(확인 맵만) — 넣을 때 그 속도로 다시 굽는다 |
| 젬냥 | 걷기 · 뛰기 · 나르기 | 18 · 104 · 18 | 1.0 · 0.5 · 1.0 | 동행 코드(Q332 · 젬냥 동행 세션)가 이동 속도를 이 값에 맞추거나 이 값으로 다시 굽는다 |
| 페리톤 | 걷기(두 발) | 156 | 0.54 | 종 데이터(DA)가 아직 없다 — 생기면 그 걷기 속도로 다시 굽는다(`blender_bird_actions.py --walk-speed`), 지금 156 |

- 새 종: `blender_quadruped_actions.py --walk-speed · --trot-speed · --run-speed · --hop-speed · --hopfast-speed` 에 **종 데이터 걷기 · 달리기 속도**를 넣는다. 다리가 닿는 범위로 그 속도를 못 내면 로그의 「땅 속도」가 낮게 나온다 — 그때는 종 데이터 속도를 그 값으로 맞추거나 걸음을 바꾼다.

## 가죽 늘음 2 판 — 털 끝 · 엉덩이 · 사타구니(2026-12-02) {#skin-stretch}

메인 검수: 1 판 뒤에도 검은 개 2/5 · 재칼로프 1/5 · 불씨여우 1/5 — 달리기 · 빠른 뛰기 · 죽기에서 털 가죽이 2 ~ 4 배 늘었다(여우 달리기 다리 늘음 4.13 = **+313 %**). 기준은 **+100 % 안 · 찢어짐 0**.

**어디가 늘어나나**(가장 늘어난 모서리 25 개를 자리 · 무게로 찍어 봄 — 여우 달리기 f5): 사타구니 · 엉덩이 밑 가운데 줄 곁(x ≈ 2 cm), **1 ~ 2 mm 짧은 모서리**, 양 끝 무게가 허벅지 · 정강이 · 골반으로 0.1 ~ 0.2 씩 다름. 늘음 = 「이웃 무게 차 × 두 뼈가 그 자리를 옮기는 거리 차」라 짧은 모서리에 걸친 좁은 경사가 10 배까지 늘었다. 검은 개 달리기는 위 세 뼈 무게가 같은데 **넷째 뼈**가 서로 달라(4 뼈로 자를 때 순서가 바뀌는 자리) 3 배.

**해 본 것**(여우 달리기 다리 늘음 · 찢어짐, 처음 4.13 · 8):

| 길 | 결과 | 쓰나 |
|---|---|---|
| 이웃 평균 무게 완화(늘어나는 자리만, 붙인 위상) | 3.30 · 3 에서 멈춤 | ✗ |
| **구운 관절 보조 뼈**(엉덩이 · 어깨에 `*_helper` 넷 더하고 다리 돌림의 반을 따라 키로 굽기, 섞인 무게 몫을 옮김) | 반 돌림은 맞았는데(골반 ↔ 허벅지 36° 일 때 18° · 18°) **5.76 · 31**(옮김 0.25 도 5.05), 아래 거리 완화와 같이 써도 2.14 · 4 — 없이 1.97 · 1 보다 나쁨 | ✗ — 메인 허락까지 받았으나 시험으로 접음. 뼈대 · 뼈 수 그대로 |
| 사타구니 가운데 다리 무게를 골반으로 옮김 | 굳은 경계 — 6.36 · 106 | ✗ |
| **쉰 자세 거리 가우스 무게 완화**(키 × 6 → 4 → 3 → 2.5 %) | **1.97 · 1** | ✓ |
| 찢어짐 둘레만 넓은 커널 | 2.15 · 0 뒤 흔들려 2.97 | ✗(`--tear-kernel` 기본 끔) |
| 정점마다 8 뼈 | 블렌더에서 1.90 · 2 — 그러나 언리얼 glTF 는 4 뼈만 읽음 | ✗ |
| 4 뼈 이어 자르기(다섯째 무게를 뺌) | 통과 수가 그냥 자르기와 같거나 적음 | ✗(`--cut soft`) |
| 교정 모프 | 시험 안 함 — 나나이트 스켈레탈과 안 맞고 애님 BP 가 필요해 마지막 수단(쓰려면 메인에 먼저) | — |

**고침**: `art/tools/blender_rig_relax.py` — 동작을 다 굽고 난 세트에서, 동작 모든 프레임의 모서리 늘음 비가 1.8 을 넘는 자리(+ 둘레 3 고리)만 무게를 **쉰 자세 거리 반지름(키 × --kernel) 안 가우스 평균**으로 편다(같은 자리 정점은 한 점 — 이음이 안 열리게, 땅 닿는 발바닥은 발 뼈끼리, 4 뼈 · 합 1). 판마다 다시 재서 「기준 넘은 만큼 + 찢어짐 수」가 가장 작은 판을 남긴다. 뼈대 · 뼈 이름 · 위계 · 동작 키는 그대로 — 언리얼에서는 메시 무게만 바뀐다.

| 몸 · 동작 | 다리 늘음 전 → 후 (가죽 늘음 %) | 찢어짐 전 → 후 | 판정 후 |
|---|---|---|---|
| 불씨여우 달리기 · 트롯 · 걷기 · 죽기 | 4.13 · 3.63 · 2.97 · 3.37 → 1.85 · 1.97 · 1.72 · 1.65 (+313 → **+85 %**) | 8 · 7 · 1 · 2 → 0 · **1** · 0 · 0 | **4/5**(트롯 찢어짐 1 — `spine.005` · `thigh.R` 모서리 3.0 배 · 42 mm) |
| 재칼로프(암수) 빠른 뛰기 · 뛰기 · 걷기 · 죽기 | 3.37 · 2.81 · 2.43 · 2.45 → 2.04 · 1.81 · 1.70 · 1.83 (+237 → **+104 %**) | 16 · 3 · 1 · 4 → 0 · 0 · 0 · 0 | **4/5**(빠른 뛰기 +104 %) |
| 검은 개 갤럽 · 트롯 · 걷기 · 죽기 | 2.55 · 2.53 · 1.93 · 2.85 → 2.15 · 1.94 · 1.72 · 2.14 (+185 → **+115 %**) | 0 · 0 · 0 · 4 → 0 | **3/5**(갤럽 +115 % · 죽기 +114 %) |

모든 몸 × 동작: 뼈 길이 0 % · 이음 0 mm · 반대 꺾임 0 · 파고듦 0 · 미끄러짐 그대로(≤ 0.9 cm). 가중치 정점마다 4 뼈.

**남은 것**(기준 +100 % 를 못 넘은 곳 — 숫자 그대로): 검은 개 갤럽 +115 % · 죽기 +114 %, 재칼로프 빠른 뛰기 +104 %, 여우 트롯 찢어짐 1(3.0 배). 남은 늘음은 무게로는 더 줄지 않았다(판을 더 돌리면 흔들림) — 줄이려면 동작 쪽(갤럽 · 빠른 뛰기에서 허벅지를 덜 뒤로 — 같은 땅 속도면 걸음 수를 늘림)이나 교정 모프다.

**동작 손질(3 판 — 메인 판단: 교정 모프 대신 동작으로)**: 해 본 것(블렌더, 무게는 2 판 그대로, 게임 속도 300 · 800 / 220 · 650 그대로):

| 손질(`blender_quadruped_actions.py` 인자) | 검은 개 갤럽 | 재칼로프 빠른 뛰기 | 여우 트롯 | 검은 개 죽기 |
|---|---|---|---|---|
| 그대로 | 2.15 | 2.04 | 1.97 · 찢어짐 1 | 2.14 |
| 뒷다리 디딤 앞으로 `--hind-fwd <걸음>=0.15` (허벅지를 뒤로 덜 뻗음) | 2.23 · 찢어짐 2 | 2.10 · 1 | 2.04 · 0 | — |
| 디딤 앞으로 0.3 | 2.34 · 4 | — | — | — |
| 디딤 뒤로 −0.15 | 2.13 | 2.04 | 2.11 · 1 | — |
| 등 굽힘 줄임 `--gather 0.6` · `0.3` | 2.22 · 2.24 | — | — | — |
| **죽기 접힘 줄임 `--death-fold 0.8`**(주저앉는 깊이 · 누운 뒤 다리 접힘 각 × 0.8) | — | — | — | **1.98 ✅** · 0.65 는 1.84 |

빠른 걸음은 이미 주기 6 프레임(0.25 s) · 디딤 약 1 프레임이라 같은 땅 속도에서 보폭을 더 줄일 수 없고(디딤이 한 프레임보다 짧아짐), 디딤 자리를 앞 · 뒤로 옮기면 허벅지 앞쪽이나 엉덩이 위가 대신 늘었다 — **허벅지를 뒤로 덜 뻗는 손질은 늘음을 줄이지 못했다**. 죽기만 `--death-fold 0.8` 로 바꿨다(검은 개 죽기 +114 → **+98 %**, 주저앉아 옆으로 눕는 모양 그대로 — 보드는 QA-RIG-029). 검은 개 **4/5**. 여우 트롯은 `--hind-fwd trot=0.15` 로 **찢어짐 1 → 0**(늘음 1.97 → 2.04 — 눈에 보이는 벌어짐이 4 % 넘는 늘음보다 나빠 바꿈). 이제 **모든 몸 찢어짐 0**, 남은 것은 늘음 +104 ~ +115 % 셋(검은 개 갤럽 · 재칼로프 빠른 뛰기 · 여우 트롯).

**알고 둔 남은 것(2026-12-02 닫음 — QA-RIG-031)**: 기준(+100 %)을 조금 넘는 셋 — 검은 개 갤럽 **+115 %**, 재칼로프 빠른 뛰기 **+104 %**, 불씨여우 트롯 **+104 %**(모두 찢어짐 0). 무게(2 판) · 동작(3 판)으로 더 줄지 않았고, 언리얼 리깅 확인 맵에서 **게임 거리**(3 인칭 붐 270 cm + 생물까지 3 m · FOV 90)와 근접으로 한 주기를 찍어 보니 어느 쪽에서도 늘어남 · 벌어짐이 보이지 않아 교정 모프 없이 둔다. 새 메시 · 새 동작으로 이 숫자가 오르면 다시 연다.

<a :href="withBase('/art/rigging/known-blackdog-run.jpg')" target="_blank"><img src="/art/rigging/known-blackdog-run.jpg" alt="검은 개 갤럽 — 게임 거리 · 근접"></a>

<a :href="withBase('/art/rigging/known-jackalope-run.jpg')" target="_blank"><img src="/art/rigging/known-jackalope-run.jpg" alt="재칼로프 빠른 뛰기 — 게임 거리 · 근접"></a>

<a :href="withBase('/art/rigging/known-fox-trot.jpg')" target="_blank"><img src="/art/rigging/known-fox-trot.jpg" alt="불씨여우 트롯 — 게임 거리 · 근접"></a>

**라이쥬 달리기(2026-12-02 닫음 — QA-RIG-039)**: 다리 늘음 p99.9 **2.16**(기준 2.0, 찢어짐 0). 4 판 공용 다리 모듈로 다시 구우면 2.23, 앞다리 디딤 옮김(`--front-fwd`)도 효과가 없었다. 확인 맵 `RaijuRun` 자리를 게임 거리(위 줄)와 근접(아래 줄)으로 한 주기 찍었다. 게임 거리에선 몸이 작아 다리 모양이 안 보이고, 근접에서도 앞다리를 뻗은 프레임에 늘어남 · 벌어짐이 보이지 않는다. 그래서 「알고 둔 남은 것」으로 둔다.

<a :href="withBase('/art/rigging/known-raiju-run.jpg')" target="_blank"><img src="/art/rigging/known-raiju-run.jpg" alt="라이쥬 달리기 — 게임 거리(위) · 근접(아래)"></a>

같은 각도 전(1 판 뒤) · 후 — 동작마다 가장 나빴던 프레임, 옆 · 3/4, 빨강 = 늘어남:

<a :href="withBase('/art/rigging/ba2-fox.jpg')" target="_blank"><img src="/art/rigging/ba2-fox.jpg" alt="불씨여우 가죽 늘음 2 판 전 · 후"></a>

<a :href="withBase('/art/rigging/ba2-jackalope.jpg')" target="_blank"><img src="/art/rigging/ba2-jackalope.jpg" alt="재칼로프 가죽 늘음 2 판 전 · 후"></a>

<a :href="withBase('/art/rigging/ba2-blackdog.jpg')" target="_blank"><img src="/art/rigging/ba2-blackdog.jpg" alt="검은 개 가죽 늘음 2 판 전 · 후"></a>

**언리얼(다시 가져온 뒤 — 같은 경로 · 이름, 무게만 바뀜)**: 스켈레톤 애셋은 바뀌지 않았고(뼈 수 그대로 — 검은 개 · 재칼로프 Tripo 뼈대, 여우 Rigify 31), `rig_check_ue.py` 새 애님 뼈 길이 모두 0 %(실패 3 은 안 쓰는 옛 애셋 — Q361), 종 데이터 RigBody 그대로(검은 개 걷기 = 트롯 300 · 달리기 = 갤럽 800 · 시작 450, 재칼로프 뛰기 220 · 빠른 뛰기 650 · 시작 400). 리깅 확인 맵 같은 자리 전(1 판 뒤) · 후 — 털에 흰 줄 없음:

| 자리 | 낮 | 밤 |
|---|---|---|
| 검은 개 트롯 · 갤럽 | <a :href="withBase('/art/rigging/ue2-BlackDogWalk.gif')" target="_blank">트롯</a> · <a :href="withBase('/art/rigging/ue2-BlackDogRun.gif')" target="_blank">갤럽</a> | <a :href="withBase('/art/rigging/ue2-BlackDogWalk-night.gif')" target="_blank">트롯</a> · <a :href="withBase('/art/rigging/ue2-BlackDogRun-night.gif')" target="_blank">갤럽</a> |
| 재칼로프 뛰기 · 빠른 뛰기 | <a :href="withBase('/art/rigging/ue2-JackalopeHop.gif')" target="_blank">뛰기</a> · <a :href="withBase('/art/rigging/ue2-JackalopeRun.gif')" target="_blank">빠른 뛰기</a> | <a :href="withBase('/art/rigging/ue2-JackalopeHop-night.gif')" target="_blank">뛰기</a> · <a :href="withBase('/art/rigging/ue2-JackalopeRun-night.gif')" target="_blank">빠른 뛰기</a> |
| 불씨여우 걷기 · 달리기 | <a :href="withBase('/art/rigging/ue2-FoxWalk.gif')" target="_blank">걷기</a> · <a :href="withBase('/art/rigging/ue2-FoxRun.gif')" target="_blank">달리기</a> | <a :href="withBase('/art/rigging/ue2-FoxWalk-night.gif')" target="_blank">걷기</a> · <a :href="withBase('/art/rigging/ue2-FoxRun-night.gif')" target="_blank">달리기</a> |

<img :src="withBase('/art/rigging/ue2-JackalopeRun.gif')" alt="재칼로프 빠른 뛰기 — 언리얼 전 · 후(2 판)">

```powershell
# 실제로 구운 차례(같은 결과를 내려면 이 인자 그대로 — 판마다 결과가 조금씩 다르다)
& $B -b --factory-startup -P art/tools/blender_rig_relax.py -- <1판 SK_FoxfireFox_set.glb> <tmp> --kernel 0.06,0.04,0.03,0.025,0.02,0.03,0.02 --rounds 8
& $B -b --factory-startup -P art/tools/blender_quadruped_actions.py -- <tmp> <결과> --actions walk,trot,run,idle,death --keep-old 0 --hind-fwd trot=0.15   # 3 판 트롯
& $B -b --factory-startup -P art/tools/blender_rig_relax.py -- <1판 SK_Jackalope_set.glb> <tmp> --tear-kernel 0.06 --rounds 6
& $B -b --factory-startup -P art/tools/blender_rig_relax.py -- <tmp> <결과> --kernel 0.08,0.05,0.035,0.025 --ratio 1.6 --rounds 6
& $B -b --factory-startup -P art/tools/blender_rig_relax.py -- <1판 SK_BlackDog_set.glb> <tmp> --tear-kernel 0.06 --rounds 6
& $B -b --factory-startup -P art/tools/blender_quadruped_actions.py -- <tmp> <결과> --actions walk,trot,run,idle,death --walk-speed 73 --trot-speed 300 --run-speed 800 --keep-old 0 --death-fold 0.8   # 3 판 죽기
# 재칼로프 암컷은 그 뒤 blender_morph_shrink.py 로 다시(아래 「다시 재기」)
```

## 발바닥 보행 · 기둥 다리(2026-12-02, 4 판) {#plantigrade}

생물 3D 가 공용 차례로 돌린 큰 발바닥 셋이 기준 밖(히시 그루터기거북 0/4 · 아팡크 0/4 · 오초 1/4 — 가만히에서도 땅 파고듦 18 ~ 70 mm, 다리 늘음 2.2 ~ 3.5). 찾은 원인과 고침(공용 — 모두 `art/tools/rig_legs.py` · `blender_quadruped_actions.py` · `blender_rig_weights.py` · `blender_rig_relax.py` · `blender_rigify_quadruped.py`):

| 원인 | 고침 |
|---|---|
| **쉰 발자리에 디뎌도 쉰 자세가 안 나옴** — IK 가 무릎 · 팔꿈치를 앞뒤 평면에 억지로 넣고(벌어진 다리), 어깨뼈 따름이 쉰 기준을 위팔 머리로 재어 서 있기만 해도 발바닥이 20 mm 내려감 | 꼭지 = 그 다리 쉰 평면(앞뒤 평면에서 8° 넘게 벗어난 다리만), 어깨뼈 쉰 기준 = 어깨뼈 머리 → 쉰 자리 디딤이 쉰 자세 0.0 mm |
| **기둥 다리**(쉰 자세가 곧고 0.97 넘음 · 뒤꿈치가 엉덩이 높이 0.12 아래)는 숨쉬기 · 고개 돌림만으로 「닿지 않음」 → 뒤꿈치 듦 → 발 · 발가락 사이 정점이 땅 146 mm | 기둥 다리만: 다리 길이 3 % 안 모자람은 발을 몇 mm 옮김 · 닿음 한도를 쉰 길이까지 · 발 비틀림 되돌림 · 걸음 보폭 범위를 바로 잼 · 걸을 때 몸을 조금 낮춤. 숨쉬기는 쉰 자세 **아래로만** |
| 땅에 가까운 몸(배 · 등딱지)이 걸음 내려앉음에 땅을 팜 | 다리를 디디기 전에 몸 정점이 땅 밑이면 뿌리를 올림(`keep_clear`, `--keep-clear 0` 으로 끔) |
| 발바닥 고정이 정강이 무게가 큰 발바닥(오초 0.73)을 놓침 · 딱 자른 고정이 손목을 4 배 늘림 | 발바닥 보행은 발 선 둘레 · 뒤꿈치 아래 정점을 발 뼈로(뒤꿈치 위로는 매끄럽게) |
| 짧은 꼬리(곰 · 거북)를 엉덩이 털 치마 · 뒷다리 뒤까지 꼬리로 잡아 꼬리 끝이 땅 0.09 m | `--foot plant` 는 꼬리 정점을 가운데 줄 · 골반 높이 0.3 위만(`--tail-min-z`) |

**검은 개 · 재칼로프 · 여우로 다시 잼**(같은 무게 · 같은 속도로 동작만 다시 구움): 검은 개 4/5 그대로(갤럽 늘음 2.15 → 2.08), **재칼로프 4/5 → 5/5**(빠른 뛰기 2.04 → 1.85), 여우 4/5 그대로 — 나빠진 것 없음. 처음 고침들은 모든 다리에 걸려 검은 개 갤럽 디딘 발이 4.7 cm 미끄러졌다 → 기둥 다리 조건으로 좁혀 0.0. (실제 세 종 파일은 아직 다시 굽지 않았다 — 다시 굽고 가져오면 위 숫자.)

**뒤 고침(같은 날 2 차)**: ① 발바닥 보행은 동작에 `--foot plant` 를 준다(맞춤과 같은 이름) — 휘두르는 발을 0.3 배만 접고, 보폭 범위를 닿는 0.9 로 바로 재고, 걸을 때 몸을 다리가 0.86 까지 굽게 낮춘다(거북 걷기 손목 4 배 늘음 → 1.6, 앞발 뒤꿈치 41° 들림 → 없음). 뒤꿈치 높이로 저절로 가르면 재칼로프 앞발도 걸려 빠른 뛰기 땅 속도가 650 → 519 로 줄어 플래그로 바꿨다. ② Rigify 맞춤(공용 — 여우 맞춤은 1 mm 안 그대로): 발 = 땅 닿는 정점 덩어리 중 사분면마다 가장 큰 것(가운데 줄 덩어리 = 누운 꼬리 · 턱 · 털 치마 빼고 — 예전 사분면 평균은 아팡크 발 볼을 0.3 ~ 0.5 m 안쪽으로 잡아 발 뼈가 발 밖을 지났다), 기둥 맨 아래보다 낮은 관절은 맨 아래 조각 자리(예전엔 꼭대기 자리), 기둥 따라가기는 조각마다 옆으로 조각 높이까지만(털 치마에 끌려 팔꿈치가 1.3 m 뒤로 가던 것). ③ 발바닥 보행 고정 발바닥은 발 볼 앞 = 발가락 뼈, 뒤 = 발 뼈로 자리대로 나눔.

**멈춘 자리(메인 판단 — 아팡크 · 오초 털 치마 · 턱은 생물 3D 가 메시에서 떼는 중, 새 메시로 다시 맞춘다)**: 거북 **2/4**(가만히 · 걷기 ✅ — 걷기 늘음 1.63, 달리기 늘음 1.94 · 찢어짐 1 · 파고듦 26 mm, 죽기 늘음 2.27 · 찢어짐 5), 아팡크 1/4(가만히 ✅, 걷기 · 달리기 늘음 1.69 · 2.00 인데 파고듦 120 · 128 mm), 오초 1/4(가만히 ✅, 새 맞춤 + smooth 무게로 걷기 · 달리기 파고듦 34 mm(한도 안)이나 늘음 2.65 · 3.08 · 찢어짐 15 ~ 21). 거북은 리깅 메시 면을 줄이지 않는다(22,779 면 — 25,000 아래) — 거북의 몸 ↔ 아랫다리 모서리는 가운데 35 · 가장 긴 116 mm 로 보통 관절 모서리다.

**큰 발바닥 셋(생물 3D 무게 위에 위 고침, 땅 속도 거북 30 · 60, 아팡크 200 · 600, 오초 150 · 600)**: 가만히 셋 모두 ✅(파고듦 34 · 70 · 18 → 4 · 0 · 18 mm), 아팡크 걷기 늘음 1.99. **남은 것**: 걷기 · 달리기 · 죽기의 다리 늘음 2.2 ~ 3.1 · 찢어짐 5 ~ 14(손목 · 앞발가락 · 털 치마), 걷기 · 달리기 파고듦 15 ~ 166 mm(앞발이 디딤 처음 · 끝). **메시 쪽**: 아팡크는 턱 · 앞발이 한 겉면(턱 ↔ 앞발 모서리 58 개, 최대 448 mm), 셋 모두 몸 털 치마가 다리에 붙은 긴 모서리(150 ~ 450 mm) — 무게로는 퍼뜨리기만 된다.

**다시 굽기 · 다시 가져오기(4 판 공용 다리 모듈 — QA-RIG-036)**: 검은 개 · 재칼로프(암수) · 여우를 같은 무게 · 같은 속도 · 같은 인자로 동작만 다시 구워 같은 경로로 다시 가져왔다(뼈 · 무게 그대로) — 검은 개 4/5(갤럽 늘음 2.15 → 2.08), **재칼로프 5/5**(빠른 뛰기 2.04 → 1.98), 여우 4/5(트롯 2.05). 재칼로프 빠른 뛰기 땅 속도가 629 cm/s 가 되어 `DA_Creature_Jackalope` 의 `RigBody.RunAnimSpeed` 만 650 → 629(게임 이동 속도 650 그대로, 재생 배율 1.03). 확인 맵 전(2 판) · 후: <a :href="withBase('/art/rigging/ue4-JackalopeRun.gif')" target="_blank">낮</a> · <a :href="withBase('/art/rigging/ue4-JackalopeRun-night.gif')" target="_blank">밤</a>

<img :src="withBase('/art/rigging/ue4-JackalopeRun.gif')" alt="재칼로프 빠른 뛰기 — 2 판 · 4 판">

## 새 종에 쓰는 법(공용 스크립트) {#new-species}

2 · 3번 지역 새 종(creature-3d 세션)은 아래 차례 그대로 — 기준이 스크립트 기본값에 들어 있다(늘이기 끔 · 발 고정 IK · 해부 굽힘 · 다리가 닿는 보폭 · 관절 자리 맞춤 · 가중치 손질).

```powershell
$B = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
# ① Rigify 공용 뼈대(같은 네발 — 여우 · 늑대 · 멧돼지 · 사슴 · 곰): 발 종류 digi(발가락) · plant(발바닥 — 곰) · ungu(굽 — 사슴 · 멧돼지 · 말)
& $B -b --factory-startup -P art/tools/blender_rigify_quadruped.py -- <SM_종.glb> <tmp_rig.glb> 25000 --foot digi --debug <뼈자리.png>
#    → 뼈자리_side/front.png 로 관절이 다리 안 · 꺾임 자리에 있는지 눈으로 본다
& $B -b --factory-startup -P art/tools/blender_rig_weights.py -- <tmp_rig.glb> <SK_종_rigify.glb> --mode heat --region all
#   Tripo 자동 리깅 몸이면 ①대신: blender_rig_cleanup.py(크기 · 마스크) → blender_rig_weights.py 를 --mode smooth · --mode heat 둘 다 만들어 아래 ③ 으로 견줘 나은 쪽
# ② 공용 동작(늘이기 없음 · 발 고정) — 땅 속도는 종 데이터와 같은 값(cm/s), 결과 로그의 「땅 속도」를 RigBody 에 적는다
& $B -b --factory-startup -P art/tools/blender_quadruped_actions.py -- <SK_종_rigify.glb> <tmp_set.glb> --actions walk,run,idle,death --walk-speed <cm/s> --run-speed <cm/s> --keep-old 0
# ②' 가죽 늘음 완화 — 동작에서 늘어나는 자리만 무게 경사를 거리로 편다(뼈대 · 키 그대로, 4 뼈)
& $B -b --factory-startup -P art/tools/blender_rig_relax.py -- <tmp_set.glb> <SK_종_set.glb> --rounds 6
# ③ 검사(통과해야 언리얼로)
& $B -b --factory-startup -P art/tools/rig_check.py -- <SK_종_set.glb> <결과 폴더> --name <종> --speed walk=<cm/s>,run=<cm/s>
python -X utf8 art/tools/rig_check_sheet.py <결과 폴더>
```

- 뛰는 작은 네발(재칼로프 · 산산이)은 `--actions walk,hop,idle,death`, 날개 · 두 발 새 · 어인 · 껍데기는 이 문서 [관절 지도](#joint-map) 대로 뼈 모듈을 더하고 같은 검사를 돌린다(그 걸음 스크립트는 아직 없음 — 계획).
- 걸음새를 바꿀 때는 `rig_legs.GAITS`(디딤 비율 · 위상 · 보폭 · 발 들기)만 고친다 — 걷기 · 뛰기 · 젬냥이 같이 쓴다.
- 발바닥 보행 몸(곰 · 거북 · 아팡크): 맞춤 `--foot plant` 와 같이 동작에도 `--foot plant`(4 판 — [발바닥 보행](#plantigrade)).
- 동작 손질 인자(3 판): `--death-fold 0.8`(죽기 접힘 — 검은 개), `--hind-fwd <걸음>=0.15`(그 걸음 뒷다리 디딤을 앞으로 — 여우 트롯 찢어짐을 없앰), `--gather`(빠른 걸음 등 굽힘 배율). 기본은 모두 예전 값 — 검사에서 늘음 · 찢어짐이 남는 종만 쓴다.
- **생물 3D 가 더한 도구(2026-12-02, 네발 일곱 — [결과](./creature-3d#r16-rig-quad))**: `art/tools/blender_rig_tail_path.py`(꺾인 꼬리 — 꼬리 뼈 넷을 꺾은선 마디 위에 놓고 꼬리 슬롯 정점을 마디대로 다시 칠함, 무게 다음 · 동작 앞), `art/tools/blender_rig_split_lr.py --midline 0.7`(좁은 가슴 — 가운데 줄 정점의 왼 · 오 위팔 무게를 가슴 뼈로, 찢어짐 「front_thigh.R · front_thigh.L」), `Scripts/Creatures/rig_extra_slots.py`(둘째 재질 슬롯 — 가져오기 다음). 공용 스크립트는 고치지 않았다. 발바닥 큰 몸(거북 · 아팡크 · 오초)은 공용 맞춤 · 동작으로 기준을 못 넘었다(가만히 땅 파고듦 18 ~ 70 mm).
- 언리얼: `Scripts/Creatures/import_rig_bodies.ps1` 의 몸 표에 한 줄(성별 정점 마스크가 없으면 `Puff = "0"`), 확인 맵 `build_rig_check_map.py` STATIONS 에 자리(옛 맵이 있으면 두 번 돌린다), `shoot_rig_gif.ps1 -View game` 이 게임 거리 카메라.

## 두 발 새 공용 뼈대 · 날개 세트 · 페리톤 {#bird-rig}

Rigify 에는 새 메타리그가 없다([조사](#research)). 종별 길(Q341)이 「새 공용」으로 잡아 둔 할시온 물총새 · 번개매 · 천둥새 · 키키모라 늪새 · 흙닭 · 페리톤을 위해 우리 뼈대를 만들었다 — [관절 지도 「두 발 새 · 페리톤」](#biped-bird) · [「날개」](#wings) 그대로.

| 부위 | 뼈(뿌리 → 끝) — **이름 · 위계는 두 발 새 공용 계약** | 관절 · 꺾임 |
|---|---|---|
| 몸 | `root` → `spine.001`(골반 · 꼬리 밑동) → `spine.002` → `chest` → `neck.001` · `.002` · `.003` → `head` | 척추 · 목은 옆축 · 위축 둘레로 돌림만 |
| 꼬리 | `spine.001` → `tail.001` → `tail.002`, `tail_fan.L · R`(꽁지깃 펼침) | |
| 다리(새) | `spine.001` → `thigh`(허벅지 — 몸 속에 숨음) → `shin`(정강이 = 경부족근골) → `tarsus`(부척골) → `toe`(앞 발가락) · `toe_back`(뒤 발가락) | **무릎 꼭지 앞**(숨음) · **발목 = 「거꾸로 무릎」 꼭지 뒤** — `rig_legs.profile` 「bird」, 검사 관절 표 같음 |
| 다리(페리톤 `--legs hoof`) | 같은 이름: `thigh` → `shin` → `tarsus`(대롱뼈) → `toe`(발굽 위 마디 → 굽) | 무릎 앞 · 뒷발목 뒤 — **다리 둘**(사슴 뒷다리 둘, 넷 아님) |
| 날개 | `chest` → `wing_upper`(위팔) → `wing_fore`(아래팔 = 노 · 자뼈) → `wing_hand`(손허리 · 손가락), `wing_sec`(둘째깃 판 — 아래팔) · `wing_prim`(첫째깃 판 — 손) | 접기 = 팔꿈치 · 손목이 **한 값으로 함께**(Z 접기) |

- **맞추기**(`art/tools/blender_rig_bird.py <메시.glb> <결과.glb> --legs bird|hoof --debug <그림.png>`): 발 둘에서 다리 기둥 중심선을 배까지 따라가 발목 · 발 볼을 단면 가운데에, 몸 속의 무릎 · 엉덩이는 기둥 끝 기울기 연장 + 해부 비율로, 굽는 쪽이 보이게 조금 굽힘. 몸 · 목 · 머리 · 꼬리는 위 · 아래 윤곽과 머리 덩어리에서, 날개는 몸통 폭 밖 정점에서 어깨(몸에 가장 가까운 띠) → 끝 선의 35 · 60 % 앞 가장자리에 팔꿈치 · 손목. **날개는 편 자세 메시(시트 · Tripo 입력)에서 맞춘다** — 접은 날개 메시면 관절을 손으로 고친다. 굴림: 다리 · 척추 로컬 X = 몸 옆, 날개 로컬 Z = 위.
- **동작**(`art/tools/blender_bird_actions.py`): 가만히(두 발 고정 · 고개 돌림 · 꼬리 까딱 · 날개 접음) · 걷기(한 발씩 `rig_legs.GAITS["walk2"]`, 머리를 앞으로 내밀었다 멈추는 까딱 — 목 돌림만) · 날갯짓(내리칠 때 펴고 올릴 때 반쯤 접어 끌어올림, 다리는 몸 밑으로 접음) · 활공(편 날개 이면각 · 느린 흔들림). 뛰는 걸음 `run2` 는 걸음 표에 있다.
- **가중치**: `blender_rig_weights.py --mode heat --region all`(다리 · 이음 규칙 같음).
- **다리 · 날개 수 세기**: 맞춤이 메시에서 땅에 닿는 발 덩어리 · 몸통 폭 밖 날개 덩어리를 세어 로그에 「다리 2 · 날개 2」를 적고, 2 가 아니면 경고한다 — 페리톤 시트가 다리 넷으로 나왔던 일처럼 **시트 · Tripo 메시를 먼저 고칠 일**이다(뼈대로 고치지 않는다). 시험 도형 둘 모두 다리 2 · 날개 2. **왼 · 오를 따로 센다** — 짝이 안 맞으면(한쪽 5 · 다른 쪽 4) 경고한다(카르키노스를 눈으로 8 로 셌는데 실제는 한쪽 5 인 9 였다 — 생물 3D 가 8 로 고침).
- **진짜 페리톤 메시(2026-12-02, main `art/creatures/peryton/SM_Peryton.glb`)는 다리가 넷**이다 — 맞춤이 땅에 닿는 덩어리 5(꽁지깃 끝 1 포함) → 발 4(앞 둘 y −0.71 · 뒤 둘 y −0.22) · 날개 2 를 세고 경고했다. 두 발 뼈대를 맞추지 않고 생물 3D 세션에 다리 둘 시트 · Tripo 를 다시 맡겼다(뼈로 고칠 일이 아님). 보드:

<a :href="withBase('/art/rigging/peryton-count.jpg')" target="_blank"><img src="/art/rigging/peryton-count.jpg" alt="진짜 페리톤 메시 — 미리보기와 옆 · 앞 · 위에서 센 다리 4 · 날개 2"></a>
- **진짜 페리톤 맞춤(2026-12-02, main 2caa2ac5 다리 둘 메시 — QA-RIG-028)**: 센 수 발 2(왼 1 · 오 1) · 날개 2. 뼈 30 · 굽 변형. 뼈 열 다시 칠하기(`--mode heat`)는 이 메시(깃 조각이 많음)에서 복셀 크기를 바꿔도 모두 비어, **맞춤 도구의 뼈 열 무게 → `--mode smooth` → `blender_rig_relax.py`** 로 했다. **편 날개 Tripo 메시는 몸 옆에 다 접으면(접기 1.0) 깃 판이 7 배 늘고 찢어짐 185** — 「마디마다 접은 방향을 겨누는」 접기(`--fold aim` — 위팔 뒤 · 아래로 몸 옆, 아래팔 앞으로, 손 뒤로 · 날개를 든 메시도 몸 옆으로 접힘)로 모양은 맞았지만 늘음은 그대로였다. 그래서 서 있을 때 접기를 `--rest-fold 0.25`(날개를 든 채 조금 뒤로 접음)로 두고 접기 방식은 예전 각도 접기(`--fold turn`, 기본 — 반 접기에서 날갯짓 찢어짐 0, aim 은 11)를 쓴다. 다 접은 날개가 필요하면 접은 날개 메시가 따로 있어야 한다. 결과(3 판): 가만히 · 활공 · 날갯짓 ✅ · 걷기 다리 늘음 2.03 → 3/4. **4 판 — 두 발 새 걷기 고침(QA-RIG-032)**: 걷기에서 가장 늘어난 다리 모서리는 무릎 위 배 가죽(정강이 무게 0.5 · 허벅지 0.2)이었다 — ① 두 발 새는 허벅지가 몸 속에 숨어 맞춤 무게가 배까지 정강이로 칠해짐 → `blender_rig_weights.py --joint-cap 0.3`(아랫마디 무게는 윗관절에서 윗마디 길이 0.3 배까지, 넘는 몫은 윗마디로 — 기본 끔, 새에만), ② 공용 IK 가 허벅지를 다 돌림 → `rig_legs` 새 프로필 `thigh_follow 0.35`(허벅지는 IK 돌림의 35 % 만, 정강이 · 부척골이 발목 꼭지 뒤 두 뼈 IK 로 걷는다 — 실제 새처럼 허벅지는 거의 가만), 부척골이 쉰 각도에서 25° 넘게 기울면 허벅지가 더 따르게, 뒤 발가락은 쉰 방향. 걷기 2.03 → **1.65**, 페리톤 **4/4** · 찢어짐 0(보드 ba4-peryton). 시험 도형 새는 걷기 늘음 2.98 → 1.60 · 찢어짐 24 → 0 이 됐지만 가는 원기둥 발목이 발 볼 둘레로 돌며 땅을 13 mm 판다(키 1 % = 7 mm) — 진짜 새 메시에서 다시 잰다. 시험 도형은 같은 방식으로 다시 재면 무게(뼈 열)가 조금 달라 숫자가 흔들린다(위 표는 처음 잰 값). 파일 `art/creatures/peryton/rig/SK_Peryton_rig.glb` · `SK_Peryton_set.glb`.

<a :href="withBase('/art/rigging/peryton-fit.jpg')" target="_blank"><img src="/art/rigging/peryton-fit.jpg" alt="페리톤 두 발 새 뼈대 — 옆 · 앞 · 위, 다리 2 · 날개 2"></a>

<a :href="withBase('/art/rigging/ba4-peryton.jpg')" target="_blank"><img src="/art/rigging/ba4-peryton.jpg" alt="페리톤 4 판 전 · 후 — 걷기 무릎 위 배 가죽"></a>

**언리얼(QA-RIG-030)**: `/Game/Grimoire/Creatures/Peryton/Rig/SK_Peryton_set`(+ `MI_Peryton_Set`) — 정적 메시 `SM_Peryton` · `MI_Peryton` 은 그대로, **종 데이터(RigBody)에는 아직 걸지 않음**(걷기 다리 늘음이 기준 위 — 기준 안에 들면 메인에 묻는다). 성별 정점 마스크가 없어 가져오기 부풀림 끔(`import_rig_bodies.ps1` `Puff = "0"`). 리깅 확인 맵 자리 넷(날기 둘은 뿌리가 떠 카메라를 올림):
<a :href="withBase('/art/rigging/ue-PerytonIdle.gif')" target="_blank">가만히</a> · <a :href="withBase('/art/rigging/ue-PerytonWalk.gif')" target="_blank">걷기</a> · <a :href="withBase('/art/rigging/ue-PerytonFlap.gif')" target="_blank">날갯짓</a> · <a :href="withBase('/art/rigging/ue-PerytonGlide.gif')" target="_blank">활공</a>(밤: <a :href="withBase('/art/rigging/ue-PerytonIdle-night.gif')" target="_blank">가만히</a> · <a :href="withBase('/art/rigging/ue-PerytonWalk-night.gif')" target="_blank">걷기</a> · <a :href="withBase('/art/rigging/ue-PerytonFlap-night.gif')" target="_blank">날갯짓</a> · <a :href="withBase('/art/rigging/ue-PerytonGlide-night.gif')" target="_blank">활공</a>)

<img :src="withBase('/art/rigging/ue-PerytonFlap.gif')" alt="페리톤 날갯짓 — 언리얼 리깅 확인 맵">


- **새 넷 맞춤 고침(2026-12-02, 4 판 — QA-RIG-037)**: 생물 3D 가 공용 차례로 돌린 새 넷이 걸림(늪새 · 할시온 맞춤 실패, 번개매 2/4, 천둥새 1/4). 고침(공용 `blender_rig_bird.py` · `blender_rig_weights.py`): ① 발 = 쪽마다 따로 묶은 땅 닿는 덩어리 중 큰 것들 가운데 **가장 앞**(쪽 평균은 땅에 끌리는 꽁지깃을 발로 넣었다 — 천둥새 다리 6 · 뒤발가락이 꼬리 끝, 두 발이 맞닿은 늪새는 한 덩어리가 되어 한쪽 발이 가운데로) ② 발가락 끝 · 뒤발가락은 그 발 덩어리 안에서만 ③ 접은 날개(늪새)는 손목 띠가 비어 NaN → 어깨 ↔ 끝 선 위 자리 ④ 기둥 맨 아래보다 낮은 발 볼(짧은 다리 할시온) → 맨 아래 조각 자리 ⑤ **앉은 새**(할시온 — 꽁지가 발보다 아래로 늘어짐)는 발이 땅에 없어 `--hints art/creatures/<종>/rig/fit_hints.json` 의 `feet` 로 발 자리를 준다(다리 관절 비율 · 발가락은 발 높이 기준) ⑥ 다리 · 날개 세기는 쪽마다 굵은 격자(발가락 하나하나를 발로 세지 않게), 고른 발보다 키 0.3 배 넘게 뒤 덩어리(꽁지)는 뺌 — 다섯 메시 모두 다리 2 · 날개 2 ⑦ 무게: 발목 아래는 다리 기둥 규칙을 쓰지 않고, 거둔 위팔 · 허벅지 무게는 몸 또는 그 다리 아랫마디 가까운 쪽으로(늪새 발 정점 124 개가 골반 무게를 받아 걸을 때 발끝 13 배). 결과: 늪새 맞춤 실패 → **2/4**(가만히 · 활공), 할시온 맞춤 실패 → 0/4(맞춤 · 무게는 됨, 짧은 다리 늘음 2.3 ~ 4.0), 번개매 2/4(가만히 · 활공, 날갯짓 찢어짐 1), 천둥새 1/4(가만히). **남은 것**: 늪새는 두 발가락이 메시로 붙어(왼 ↔ 오 발 모서리 11 개, 땅 높이) 걸을 때 13 배 — 메시 쪽, 번개매 · 천둥새는 두 허벅지 사이 배 가죽이 양쪽 다리 무게(왼 ↔ 오 모서리 28 · 25 개)라 걸을 때 4 ~ 5 배, 천둥새 걷기 파고듦 381 mm, 할시온 짧은 다리 늘음.
- **새 넷 이어서 — 배 가죽 · 뒤발가락 · 날 때 다리 접기(2026-12-02, 4 판 — QA-RIG-038)**: ① **배 가운데 줄**(`blender_rig_weights.py --midline-low k`, 새는 1.0): 발목 ~ 엉덩이 높이에서 몸 가운데(|x| < 엉덩이 반폭 × k)는 다리 아랫마디 무게를 몸으로 부드럽게 — 두 정강이가 배 가죽을 양쪽으로 당기던 자리. ② **뒤발가락 = 발 높이 띠(키 0.08 배)에서 메시 모서리로 발 볼과 이어진 가장 뒤 정점**(`blender_rig_bird.py`): 발 덩어리 안에서만 찾으면 큰 새(천둥새)는 뒤발가락이 따로 덩어리라 그 끝이 부척골 무게로 남아 디딤 끝에 부척골과 함께 땅을 **381 mm** 팠다. 거리로만 넓히는 것보다 이음으로 — 꽁지는 몸통을 거쳐서만 발과 이어진다. ③ **덧 발가락 높이 천장**(무게): 뒤발가락 뼈가 길어지자 뼈 열 맞춤 무게가 그 위로 늘어진 꽁지 깃 치마를 뒤발가락에 칠했다(번개매 1130 정점, 땅에서 0.43 m — 날 때 다리를 접으면 `toe_back · tail` 찢어짐 15). 발 볼 높이 + 발목까지 × 0.3 ~ 0.5 에서 줄여 그 위는 0, 넘는 몫은 그 정점의 다리 밖 무게(꼬리 · 몸) 비율대로, 없으면 가장 가까운 뼈(그 다리 부척골 · 척추 · 꼬리). 띠를 발 볼 ~ 0.25 로 낮추면 진짜 발가락이 잘려 찢어짐 98 · 110 — 되돌림. ④ **날 때 다리 접기 배수** `blender_bird_actions.py --tuck`(기본 1): 다리가 깃 속에 짧게 숨은 할시온은 0.3 — 90° 접으면 배 깃이 2.8 배. 결과(블렌더 검사): **천둥새** 걷기 파고듦 381 → 30 mm(한도 80) · 미끄러짐 10.4 cm(한도 24), 날갯짓 · 활공 · 걷기 늘음 2.02 ~ 2.08(한도 2.0) — 1/4 지만 셋이 한도 바로 위, **번개매** 걷기 파고듦 76 → 10 mm · 미끄러짐 12.7 → 1.6 cm(BR 미끄러짐 사라짐), 날갯짓 · 활공 늘음 2.01 · 걷기 2.92(오른 정강이 ↔ spine.001 배 가죽 찢어짐 2) — 1/4, **할시온** 0/4 → **2/4**(날갯짓 1.74 · 활공 1.41), **늪새** 2/4 그대로(발가락 메시 붙음 — 생물 3D). **남은 것**: 할시온 걷기 · 가만히 파고듦 8 ~ 14 mm 는 메시가 **앉은 자세**(키 0.45 m 에 발이 0.195 m 높이, 꽁지가 발 아래로 땅까지)라 땅 = 꽁지 끝 — 땅을 걷는 새로 쓰려면 선 자세 메시가 있어야 한다(생물 3D · 메인 판단). 번개매 날갯짓 `wing_prim.R` 찢어짐 1(66 mm)은 모든 판에 같다 — 날개 깃 메시.

- **새 15 종 다리 · 날개 셈(2026-12-02, 읽기 전용 — QA-RIG-026)**: main `art/creatures/*/SM_*.glb` 를 앞 · 옆 · 위 · 밑 직교 렌더로 눈으로 셈(자동 셈은 붙은 발 · 접은 날개를 놓쳐 참고만). 눈 셈은 14 종 맞음 · **페리톤 다리 4** 였으나, 카르키노스는 눈 셈이 놓쳤다(실제 9). 두 메시 모두 생물 3D 가 고침(main 2caa2ac5).

| 종 | 다리 | 날개 | 기대 | 판정 |
|---|---|---|---|---|
| 맥 · 사슴 · 대롱여우 · 그루터기거북 · 아팡크 · 오초 · 라이쥬 | 4 | 0 | 4 | 맞음(라이쥬 꼬리는 날개꼴 — 날개 아님) |
| 키키모라 늪새(날개 접음) · 할시온 · 번개매 · 천둥새 | 2 | 2 | 2 · 2 | 맞음 |
| 페리톤 | **4** | 2 | 2 · 2 | **다름** — 생물 3D 가 고치는 중 |
| 카르키노스 | 걷는 다리 8 + 집게 2(내 눈 셈) — **실제 9(한쪽 5)** | 0 | 8 + 2 | 다름 — 눈 셈이 놓침, 생물 3D 가 찾아 8 로 고침(main 2caa2ac5) |
| 세이렌 · 달팽이 | 0 | 0 | 0 | 맞음 |

<a :href="withBase('/art/rigging/limb-count-1.jpg')" target="_blank"><img src="/art/rigging/limb-count-1.jpg" alt="새 종 다리 · 날개 셈 1 — 맥 · 사슴 · 대롱여우 · 거북 · 아팡크 · 오초 · 라이쥬 · 늪새(앞 · 옆 · 위 · 밑)"></a>

<a :href="withBase('/art/rigging/limb-count-2.jpg')" target="_blank"><img src="/art/rigging/limb-count-2.jpg" alt="새 종 다리 · 날개 셈 2 — 할시온 · 번개매 · 천둥새 · 페리톤 · 카르키노스 · 세이렌 · 달팽이(앞 · 옆 · 위 · 밑)"></a>
- **날개 세트는 공용**: 이름 `wing_upper` · `wing_fore` · `wing_hand` · `wing_sec` · `wing_prim`(.L/.R)과 접기 · 날갯짓 함수(`blender_bird_actions.wings` — 팔꿈치 · 손목 한 값 접기)를 천둥새 · 번개매 · 할시온 · 페리톤이 같이 쓴다. 날개 달린 네발(볼퍼팅어 비막)은 같은 이름을 네발 공용 뼈대의 가슴(`spine.008`)에 붙이는 모듈로 쓴다(계획 — 볼퍼팅어 리깅 때).

**시험**(진짜 새 · 페리톤 Tripo 메시가 아직 없어 도형 메시 `art/tools/blender_bird_testmesh.py --kind bird|peryton` 로 — `art/rigcheck/bird/`):

| 몸 · 동작 | 이음 | 찢어짐 | 다리 늘음 | 반대 꺾임 | 파고듦 | 미끄러짐 cm | 판정 |
|---|---|---|---|---|---|---|---|
| 페리톤 가만히 · 날갯짓 · 활공 | 0 | 0 | 1.02 ~ 1.54 | 0 | 0 | 0.0 | ✅ |
| 페리톤 걷기(110 cm/s) | 0 | 3 | 1.50 | 0 | 0 | 0.3 | ❌(찢어짐 3) |
| 새 가만히 | 0 | 0 | 1.44 | 0 | 0 | 0.0 | ✅ |
| 새 걷기 · 날갯짓 · 활공 | 0 | 26 · 6 · 3 | 2.05 ~ 2.51 | 0 | 0 | ≤ 0.3 | ❌ — 도형 메시의 가는 원기둥 다리 · 날개가 몸에 붙는 자리 · 복셀 구멍. 진짜 메시에서 다시 잰다 |

<a :href="withBase('/art/rigging/bird-joints.jpg')" target="_blank"><img src="/art/rigging/bird-joints.jpg" alt="두 발 새 · 페리톤 시험 도형 — 뼈 자리 옆 · 앞 · 위"></a>

<a :href="withBase('/art/rigging/bird-check-peryton.jpg')" target="_blank"><img src="/art/rigging/bird-check-peryton.jpg" alt="페리톤 시험 — 날갯짓 · 활공 · 가만히 · 걷기 가장 나쁜 프레임"></a>

새(시험 도형) 검사 시트: <a :href="withBase('/art/rigging/bird-check-bird.jpg')" target="_blank">bird-check-bird.jpg</a>

```powershell
$B = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
& $B -b --factory-startup -P art/tools/blender_rig_bird.py -- <SM_종.glb> <tmp_rig.glb> 25000 --legs bird --debug <뼈자리.png>   # 페리톤은 --legs hoof
& $B -b --factory-startup -P art/tools/blender_rig_weights.py -- <tmp_rig.glb> <SK_종_rig.glb> --mode heat --region all
& $B -b --factory-startup -P art/tools/blender_bird_actions.py -- <SK_종_rig.glb> <tmp_set.glb> --actions idle,walk,flap,glide --walk-speed <cm/s>   # 편 날개 Tripo 메시면 --rest-fold 0.25
& $B -b --factory-startup -P art/tools/blender_rig_relax.py -- <tmp_set.glb> <SK_종_set.glb> --rounds 6
#   뼈 열(--mode heat)이 비면(깃 조각 많은 메시 — 진짜 페리톤) 맞춤 도구 무게를 --mode smooth --region all --smooth 20 으로
#   두 발 새 무게에는 --joint-cap 0.3 을 더한다(숨은 허벅지 — 정강이 무게가 배까지 번지지 않게). 걷기 IK 는 rig_legs 새 프로필(thigh_follow 0.35)이 저절로
& $B -b --factory-startup -P art/tools/rig_check.py -- <SK_종_set.glb> <결과 폴더> --name <종> --speed walk=<cm/s>
```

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
# 고친 몸 다시 만들기(블렌더) — 검은 개 · 재칼로프 · 불씨여우
& $B -b --factory-startup -P art/tools/blender_rig_weights.py -- art/creatures/black-dog/rig/SK_BlackDog_walk.glb <tmp>/bd_w.glb --mode smooth --smooth 20
& $B -b --factory-startup -P art/tools/blender_quadruped_actions.py -- <tmp>/bd_w.glb art/creatures/black-dog/rig/SK_BlackDog_set.glb --actions walk,run,idle,death --walk-speed 73 --run-speed 530 --keep-old 0
& $B -b --factory-startup -P art/tools/blender_rig_weights.py -- art/creatures/jackalope/rig/SK_Jackalope_walk.glb <tmp>/jk_w.glb --mode heat --smooth 20
& $B -b --factory-startup -P art/tools/blender_quadruped_actions.py -- <tmp>/jk_w.glb art/creatures/jackalope/rig/SK_Jackalope_set.glb --actions walk,hop,idle,death --walk-speed 32 --hop-speed 85 --keep-old 0
# 가죽 늘음 2 판: 위 세트 셋을 blender_rig_relax.py 로 한 번 더(인자는 「가죽 늘음 2 판」 표 밑) — 재칼로프 암컷은 그 뒤에
& $B -b --factory-startup -P art/tools/blender_morph_shrink.py -- art/creatures/jackalope/rig/SK_Jackalope_set.glb art/creatures/jackalope/rig/SK_Jackalope_setF.glb --scale 0.5 --bones Head_1,Head_2,bone_6,bone_8
& $B -b --factory-startup -P art/tools/blender_rigify_quadruped.py -- art/creatures/foxfire-fox/SM_FoxfireFox.glb <tmp>/fox_rig.glb 25000 --debug <tmp>/fox_dbg.png
& $B -b --factory-startup -P art/tools/blender_rig_weights.py -- <tmp>/fox_rig.glb art/creatures/foxfire-fox/rig/SK_FoxfireFox_rigify.glb --mode heat --region all --smooth 20
& $B -b --factory-startup -P art/tools/blender_quadruped_actions.py -- art/creatures/foxfire-fox/rig/SK_FoxfireFox_rigify.glb art/creatures/foxfire-fox/rig/SK_FoxfireFox_set.glb --actions walk,run,idle,death --keep-old 0
# 젬냥: 리깅(중간물) → 동작 24
& $B -b art\mascot\gemew\SM_Gemew_S.blend -P art\mascot\blender_gemew_rig.py -- x <tmp>
& $B -b <tmp>\SK_Gemew_rig.blend -P art\mascot\blender_gemew_actions.py -- art\mascot\gemew\rig
# 언리얼: 다시 가져오기(몸마다 두 번 · 젬냥 import · setup) → 종 데이터 → 리깅 확인 맵(낮 · 밤) → 전 · 후 프레임 → GIF
powershell -File Scripts\Creatures\import_rig_bodies.ps1
#   종 데이터: Scripts\Creatures\make_creature_species.py(같은 커맨드렛) — RIG_BODY 의 걷기 애님 · 땅 속도
#   맵: $env:GRIM_CHECK_NIGHT = ""(낮) · "1"(밤) 로 Scripts\Creatures\build_rig_check_map.py(같은 커맨드렛)
powershell -File Scripts\Creatures\shoot_rig_gif.ps1 -Tag after         # -Night 로 밤 판. 「전」은 다시 가져오기 전에 -Tag before
python -X utf8 Scripts/Creatures/make_rig_gif.py                       # --night 로 밤 판 → docs/public/art/rigging/ue-<자리>[-night].gif
```
