"""리깅 자동 검사 — 모든 몸 × 모든 동작 × 모든 프레임(docs/art/rigging-guide.md 「자동 검사 기준값」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/rig_check.py -- <리깅.glb|.blend> <결과 폴더> [--name 이름] [--actions a,b] [--step 1] [--speed walk=73,run=530] [--move-axis y|x] [--shots 6]

결과: <결과 폴더>/<이름>.json(숫자 전부) · <이름>.md(표) · shots/<이름>_<동작>_f<n>_<side|front|q34>.png(접촉 시트 재료 —
`python art/tools/rig_check_sheet.py <결과 폴더>` 가 시트로 잇고 문제 프레임에 빨간 테를 두른다).

잰 것(동작마다 모든 프레임 — --step 1):
0. 이음 벌어짐: 쉰 자세에서 같은 자리인 정점(UV 이음 · 재질 경계에서 갈라진 정점)이 0.5 mm 넘게 떨어지면 실패 — 무게가 서로 다르면
   움직일 때 이음이 열려 뒤가 비친다(2026-12-02 언리얼 털에 흰 줄 — 모서리 검사로는 못 잡았다).
1. 뼈 길이 · 크기: 부모 머리 ↔ 자식 머리 거리(마디 길이)와 뼈 크기가 쉰 자세에서 1 % 넘게 달라지면 실패.
   일부러 늘이는 뼈는 프로필의 STRETCH_OK(이름 앞부분)에만 — 젬냥 얼굴 눈꺼풀 · 입 · 꼬리 부피.
   몸에서 떨어져 떠 있는 단단한 부위의 뼈(자리 키로 움직임)는 `--rigid-parts <이름 앞부분,…>` 로 길이 검사에서만 뺀다.
2. 메시 모서리: 늘음 비(지금 ÷ 쉰 자세) — 「찢어짐」 = 비 2.5 넘고 키의 1 % 넘게 늘어난 모서리, 「늘어남」 = 다리 · 몸 모서리 99.9 백분위 비.
3. 관절 자리: 관절(자식 뼈 머리)이 메시 관절 단면 가운데에서 얼마나 벗어났나(다리 굵기 반지름 대비) ·
   부모 ↔ 자식 무게가 반반인 자리(가중치 이음)가 관절에서 뼈 방향으로 얼마나 떨어졌나(짧은 마디 길이 대비). 쉰 자세 한 번.
4. 반대 꺾임: 다리 관절마다 옆에서 본 굽힘 각(앞쪽으로 꼭지 = +). 해부상 꼭지 방향(프로필 JOINTS)의 반대로, 곧게 편 자리
   (쉰 자세가 이미 그쪽으로 젖혀져 있으면 그 자리)를 허용각 넘게 넘어가면 실패.
5. 발: 발(다리 끝 두 뼈) 정점 가장 낮은 점이 땅(쉰 자세 가장 낮은 높이) 위 키의 2 % 안이면 「닿음」.
   닿은 동안 앞뒤 · 옆으로 움직인 거리 − (제자리 이동 동작이면 땅 속도 × 시간) = 미끄러짐(발 한 번 디딤마다 cm).
   땅 속도는 --speed 로 주거나(cm/s — RigBody.WalkAnimSpeed 와 같은 값), 없으면 닿은 발들의 가운데 속도.
   땅 파고듦 = 몸 정점(꼬리 · 날개 막 빼고) 가장 낮은 점이 땅 아래 키의 1 % 넘게.
8. 발 벌림(--stance-max 줄 때만): 땅 동작 선 프레임에서 발 옆 거리 ÷ 몸통 반폭 — 볼퍼팅어 1.3(벌린 다리 쉼 메시).
7. 날개 벌림(새 가만히): 첫 프레임 앞에서 본 전체 폭 ÷ 날개 뺀 몸 폭이 1.6 넘으면 실패(반쯤 벌린 날개 = 십자 실루엣).
6. 같은 쪽 함께 듦(네발 걷기 · 트롯): 같은 쪽 앞 · 뒤 두 발이 함께 공중이고 다른 쪽 두 발로만 선 시간(옆 지지 — 측대보 꼴)이 주기의 5 % 넘으면 실패.
   실제 네발 걷기는 「뒷발 디딤 ≈ 같은 쪽 앞발 듦」(디딤 비율 0.75 · 같은 쪽 위상 0.25)이라 0 — docs/art/rigging-guide.md 「네발 걸음」.
9. 나는 날갯짓 · 활공(--flight-checks 줄 때만 — 안 주면 출력이 그대로): 새 flap · glide 를 실제 맹금 기준 F1 ~ F12 · G1 ~ G4 로(art/tools/flap_checks.py).
   --flight-L 날개 길이 m · --flight-actions flap,glide. <이름>.md 끝에 표, <이름>_flight.json · <이름>_flight.npz(같은 점 — flap_checks.py 로 다시 읽음).
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = argv[0], argv[1]


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


NAME = opt("--name", os.path.splitext(os.path.basename(SRC))[0])
ONLY = [a for a in opt("--actions", "").split(",") if a]
STEP = int(opt("--step", "1"))
SPEED = {kv.split("=")[0]: float(kv.split("=")[1]) for kv in opt("--speed", "").split(",") if "=" in kv}
AX = 0 if opt("--move-axis", "y") == "x" else 1  # 디딘 발이 땅 속도로 가는 축 — 게처럼 옆으로 걷는 몸은 x(blender_crab_actions.py: 오른쪽 -X 로 걸어 발은 +X 로)
SHOTS = int(opt("--shots", "6"))
# 8. 발 벌림(볼퍼팅어 — 메인 12-03 「땅 동작에서 발 옆 거리 ≤ 어깨 · 엉덩이 반폭의 1.3 배」): --stance-max K 를 주면 땅 동작(--stance-actions)의
#    선 프레임마다 발 정점 가운데의 옆 거리(그 쌍 위 관절 가운데에서) ÷ 몸통 반폭(rig_legs.torso_halfwidth)이 K 넘으면 「발 벌림」. 기본 0 = 끔
STANCE_MAX = float(opt("--stance-max", "0"))
STANCE_ACTS = opt("--stance-actions", "idle,walk,walkslow,run,death,membrane_idle").split(",")
STANCE_DEATH = float(opt("--stance-death", "0.4"))  # 죽기는 이 몫까지(주저앉기 — 그 뒤 옆으로 구름)
os.makedirs(os.path.join(OUT, "shots"), exist_ok=True)

# ── 기준값(docs/art/rigging-guide.md#auto-check) ──────────────────────
BONE_TOL = 0.01          # 뼈 마디 길이 · 크기 ±1 %
TEAR_RATIO, TEAR_H = 3.0, 0.02      # 찢어짐(눈에 보이는 벌어짐): 비 3 넘고 키의 2 % 넘게 늘어남 — 젬냥 「벌어짐 3 배 · 15 mm」(키 0.78 m)를 키 비율로
                                    # (초안 2.5 배 · 1 % 는 측정 전 값 — 털 조각 가닥까지 잡아 보이지 않는 곳을 세었다)
STRETCH_P999 = 2.0       # 다리 모서리 99.9 백분위 늘음 비 — 두 배 넘게 늘어난 다리 가죽이 1/1000 넘으면 실패
                         # (초안 1.6 은 측정 전 값. 고친 검은 개 걷기 1.5 · 갤럽 1.9 가 그림에서 늘어남이 보이지 않았다 — 선형 스키닝의 굽힘 바깥)
PIVOT_OFF = 1.0          # 관절이 단면 가운데에서 다리 반지름만큼 넘게 벗어나면(= 뼈가 다리 밖) — 팔꿈치 · 앞발목 · 뒷발목만.
                         # 어깨 · 무릎은 몸통 가죽 안에 묻혀 단면이 몸통을 섞으므로 참고만 한다. 자리가 틀린 관절은 ROM 시험(굽혀 보기)이 잡는다.
SEAM_OFF = 0.35          # 가중치 이음이 관절에서 짧은 마디 길이의 35 % 넘게 떨어지면
CONTACT_H = 0.02         # 땅 위 키의 2 % 안 = 닿음
SLIDE_CM = 2.0           # 디딤 한 번 미끄러짐 한도(cm) — 키의 3 % 와 견줘 큰 쪽
SLIDE_H = 0.03
SINK_H = 0.01            # 땅 파고듦 한도(키의 1 %)
LOCO = ("walk", "run", "hop", "trot", "gallop", "carry", "hopfast")  # 제자리 이동 동작(이름에 들어 있으면)
LAT_GAITS = ("walk", "trot", "carry")  # 같은 쪽 함께 듦을 재는 걸음(갤럽 · 뜀은 모으고 펴는 걸음이라 뺌)
LAT_MAX = 0.05           # 옆 지지(같은 쪽 두 발만 공중) 한도 — 주기 비율. 실제 걷기(β 0.75 · 위상 0.25)와 트롯은 0
# 종별 한도(이름에 든 낱말 → 쪽마다 한도): 고양이 걷기 실측(기준서 cat-gait-spec 1-1 — 5no0 왼쪽만 10 % · 오른쪽만 6 %)은 같은 쪽 위상 0.15 ~ 0.18 이라
# 한쪽 두 발만 디딘 구간이 생긴다(함께 내딛지는 않음 — 측대보 아님). 메인 12-02 결정: 젬냥은 실측을 따라 쪽마다 10 % 까지. 다른 네발은 LAT_MAX(합) 그대로
LAT_MAX_SIDE_BY = {"gemew": 0.10}
# 종별로 옮겨도 되는 뼈(이름에 든 낱말 → 뼈 이름 앞머리): 고양이 견갑골은 쇄골이 없어 가슴 옆을 미끄러진다 — 젬냥 걷기는 어깨뼈(shoulder.L · R)를
# 몸 앞뒤로 옮겨 곧은 앞다리 보폭을 낸다(메인 12-02 2 차 「어깨뼈 미끄러짐」). 그 뼈로 가는 마디만 「뼈 길이」에서 뺀다
SLIDE_OK_BY = {"gemew": "shoulder."}

# ── 프로필: 뼈 이름 → 다리 사슬 · 관절 해부 — art/tools/rig_legs.py(공용 동작 스크립트와 같은 표) ──────────
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_legs  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True) if SRC.endswith(".glb") else None
if SRC.endswith(".glb"):
    bpy.ops.import_scene.gltf(filepath=SRC)
else:
    bpy.ops.wm.open_mainfile(filepath=SRC)
scene = bpy.context.scene
FPS = scene.render.fps / scene.render.fps_base
arm = next(o for o in scene.objects if o.type == "ARMATURE")
meshes = [o for o in scene.objects if o.type == "MESH" and len(o.data.polygons) > 200 and o.find_armature() == arm]
for o in list(scene.objects):
    if o.type == "MESH" and o not in meshes:
        o.hide_render = True
mesh = max(meshes, key=lambda o: len(o.data.vertices))
pb = arm.pose.bones
names = [b.name for b in arm.data.bones]
GEMEW = "wing1.L" in names
_prof = rig_legs.profile(arm)
PROFILE = _prof["kind"]
LEGS = {k: v["chain"] for k, v in _prof["legs"].items()}
JOINTS = rig_legs.joints(_prof)
ROOT = _prof["root"]
# 일부러 늘이는 뼈(이름 앞부분) — 젬냥 얼굴(눈꺼풀 · 눈 · 입꼬리 · 볼은 자리 옮김) · 꼬리 부피(굵기만, 길이 축 Y 는 1)
STRETCH_OK = ("lid.", "eye.", "lips.", "cheek.") if GEMEW else ()
# 몸에서 떨어져 떠 있는 단단한 부위(예: 흙닭의 뜬 돌 `stone_`)는 제 뼈가 자리 키로 움직인다 — `--rigid-parts stone_` 로 준 이름 앞부분의 뼈는
# 「뼈 길이」(부모 ↔ 자식 머리 거리)에서만 뺀다. 가중치가 1 인 단단한 조각이라 찢어짐 · 파고듦 검사는 그대로 받는다. 기본은 빈 값(아무 것도 안 뺌).
RIGID_OK = tuple(p for p in opt("--rigid-parts", "").split(",") if p)
# 꼬리 부피는 마디마다 X · Z 만 키운다(Y = 길이 1). 블렌더는 부모의 고르지 않은 크기를 자식에 비틀어(shear) 물려 꼬리 끝 · 지느러미 길이가
# 1 ~ 2 % 달라져 보이지만, 언리얼(FTransform)은 크기를 자식 제 축으로만 곱해 비틀림이 없다 — 꼬리 사슬과 그 자식은 예외로 둔다.
_TAIL = {"spine.003", "spine.002", "spine.001", "spine"}


def scale_ok(n):
    # 해파리 우산 맥박 · 볼퍼팅어 막 옆구리 뼈(길이 크기로 막을 걷음 — blender_membrane_bones.py)
    return (GEMEW and (n in _TAIL or n.startswith(("tail_tip", "tail_fin")))) or n in _prof.get("scale_ok", []) or n.startswith("patagium_")
NOT_GROUND = ("wing", "tail", "ear", "whisker") if GEMEW else ("tripo::Tail",)
TAIL_SET = set(_prof["tail"])  # 꼬리는 땅에 끌리거나 눕는다 — 파고듦에서 뺀다

# ── 쉰 자세 ────────────────────────────────────────────────
arm.animation_data_create()
for tr in list(arm.animation_data.nla_tracks):
    arm.animation_data.nla_tracks.remove(tr)
arm.animation_data.action = None
for b in pb:
    b.rotation_mode = "QUATERNION"
    b.rotation_quaternion = (1, 0, 0, 0)
    b.location = (0, 0, 0)
    b.scale = (1, 1, 1)


def mesh_co():
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = mesh.evaluated_get(dg)
    m = ev.to_mesh()
    co = np.empty(len(m.vertices) * 3, np.float32)
    m.vertices.foreach_get("co", co)
    ev.to_mesh_clear()
    co = co.reshape(-1, 3).astype(np.float64)
    M = np.array(mesh.matrix_world)
    return co @ M[:3, :3].T + M[:3, 3]


REST = mesh_co()
NV = len(REST)
HW = rig_legs.torso_halfwidth(mesh, rig_legs.Legs(arm, _prof)) if STANCE_MAX > 0 else {}
H = float(REST[:, 2].max() - REST[:, 2].min())
GROUND = float(REST[:, 2].min())
me = mesh.data
# 같은 자리 정점(UV 이음 · 재질 경계에서 갈라진 정점) 무리 — 움직일 때 서로 떨어지면 이음이 벌어져 뒤가 비친다
_mat = np.zeros(NV, np.int64)  # 같은 재질끼리만(젬냥 날개 막 · 몸처럼 재질이 다른 겉면이 맞닿은 자리는 이음이 아니다)
for _p in me.polygons:
    _mat[list(_p.vertices)] = _p.material_index
_key = np.concatenate([np.round(REST / 1e-5).astype(np.int64), _mat[:, None]], 1)
_, _inv, _cnt = np.unique(_key, axis=0, return_inverse=True, return_counts=True)
_inv = _inv.ravel()
SEAMV = np.where(_cnt[_inv] > 1)[0]
SEAMG = _inv[SEAMV]
SEAM_TOL = 0.0005  # 0.5 mm
ed = np.empty(len(me.edges) * 2, np.int64)
me.edges.foreach_get("vertices", ed)
ed = ed.reshape(-1, 2)
L0 = np.linalg.norm(REST[ed[:, 0]] - REST[ed[:, 1]], axis=1)
ok = L0 > 1e-5
ed, L0 = ed[ok], L0[ok]
# 무게 표(정점 × 뼈)
gidx = {g.index: g.name for g in mesh.vertex_groups}
W = {}
top = np.empty(NV, object)
topw = np.zeros(NV)
for v in me.vertices:
    best, bw = "-", 0.0
    for g in v.groups:
        nm = gidx.get(g.group)
        if nm is None or g.weight <= 0:
            continue
        W.setdefault(nm, np.zeros(NV))[v.index] = g.weight
        if g.weight > bw:
            best, bw = nm, g.weight
    top[v.index] = best
    topw[v.index] = bw
nonzero = np.zeros(NV, np.int32)
for w in W.values():
    nonzero += w > 1e-3
wsum = sum(W.values()) if W else np.zeros(NV)


def bone_w(prefixes):
    s = np.zeros(NV)
    for nm, w in W.items():
        if nm.startswith(prefixes):
            s += w
    return s


face_w = bone_w(STRETCH_OK) if STRETCH_OK else np.zeros(NV)
face_e = (face_w[ed[:, 0]] + face_w[ed[:, 1]]) > 0.2
membrane_w = bone_w(("wing", "ear_membrane", "tail_fin")) if GEMEW else np.zeros(NV)
memb_e = (membrane_w[ed[:, 0]] + membrane_w[ed[:, 1]]) > 1.0  # 막(날개 · 귀 · 지느러미)은 늘어나는 것이 원래 — 따로 센다
WING_V = bone_w(("wing",)) > 0.5 if PROFILE == "bird" else np.zeros(NV, bool)  # 새 날개 정점(가만히 날개 벌림 검사)
WING_SPREAD_MAX = 1.6  # 가만히 첫 프레임 앞 폭 ÷ 몸 폭 한도 — 겨눔 접기 1.0 번개매 t3 를 재서 정함(아래 기준 문서)
leg_bones = tuple(b for chain in LEGS.values() for b in chain) + tuple(b for c in _prof.get("chains", []) for b in c)  # 다리 없는 몸은 사슬(꼬리 · 촉수)
leg_w = bone_w(leg_bones)
leg_e = (leg_w[ed[:, 0]] + leg_w[ed[:, 1]]) > 0.6
# 종별 아래면 한도(이름에 든 낱말 → (아래면 노멀 z 문턱, 아래면 한도)): 젬냥은 늘어진 배 털 · 꼬리 아래면이 크게 도는 허벅지 · 든 꼬리에 끌려
# 굽힘 자체로 늘어난다(무게 · 도움 뼈로 안 풀림 — 리깅 가이드 #gemew-cat 무게 손질 2 차). 메인 12-03: 「보이는 모습」(EEVEE 실제 텍스처 —
# 게임 카메라 · 옆 눈높이 · 아래 45°)으로 받은 자리만 따로 — 쉰 자세 겉면이 아래를 보는(노멀 z < 문턱) 몸 정점의 모서리
UNDER_BY = {"gemew": -0.35}
_ub = next((v for k, v in UNDER_BY.items() if k in NAME.lower()), None)
# 종별 · 동작별 받은 늘음(메인 12-03 「늘 ❌ 가 뜨는 검사는 새로 나빠진 것을 가린다」): 보이는 모습 검사로 받은 동작의 (다리 p99.9 — 아래면 뺀, 아래면 p99.9)
# 받은 값 × ACCEPT_MARGIN 이 그 동작의 한도. 표에 없는 동작은 둘 다 STRETCH_P999. 동작을 받을 때마다 여기에 더한다(근거 그림 · 까닭은 리깅 가이드 #gemew-cat)
ACCEPT_MARGIN = 1.05
ACCEPT_BY = {"gemew": {"Gemew_Walk": (2.019, 2.506), "Gemew_Trot": (2.422, 3.169), "Gemew_Run": (2.651, 4.322),
                       "Gemew_FlyForward": (2.72, 3.81), "Gemew_Glide": (2.79, 3.96),
                       # 뛰어오르기(메인 12-03 받음): 근거 그림 공유 노트 gemew-s4/visible-moves.jpg f12 — 게임 카메라 · 어깨 높이 · 아래 45° 에서 배 털 결만 늘고 띠 · 꺾임 없음
                       "Gemew_TakeOff": (2.72, 3.81),
                       # 제자리 돌기(메인 12-03 받음 — 디딘 발 세상에 붙인 판): gemew-s4/visible-root.jpg 돌기 왼 f7 · f21, 털 결만 늘고 띠 · 꺾임 없음
                       "Gemew_TurnL": (1.85, 2.70), "Gemew_TurnR": (1.84, 2.77),
                       # 출발 · 멈춤 · 멈춤 R(v17 짧게 + 위상 진입, 메인 12-03 — 그림 보고 아니면 되돌림): visible-root.jpg 출발 f2 · f27, 멈춤 · 멈춤 R f20 — 털 결만 늘고 띠 · 꺾임 없음
                       "Gemew_WalkStart": (1.93, 2.62), "Gemew_WalkStop": (2.05, 2.85), "Gemew_WalkStopR": (1.88, 2.90)}}
_acc = next((v for k, v in ACCEPT_BY.items() if k in NAME.lower()), {})
# 종별 루트 곡선 표(메인 12-03 ②): 제자리로 구운 이음 동작(출발 · 멈춤 · 제자리 돌기)은 게임이 액터를 밀고 돌린다. 표가 있는 동작은
# 그 곡선을 루트에 걸어 발 자리를 세상 좌표로 옮기고 디딘 발 미끄러짐을 땅 속도 0 으로 잰다(한계는 걷기와 같은 값). 표는 굽기 · 언리얼 곡선과 같은 파일
ROOT_MOTION_BY = {"gemew": os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mascot", "gemew_root_motion.py")}
# 옆 지지 검사에서 걸음 세기 s 가 이 값 아래인 프레임은 뺀다(메인 12-03 ②): 출발 · 멈춤에서 s 가 0 ↔ 1 로 바뀌는 동안은 발 차례가 모이고
# 펴지는 몫이라 걸음 꼴(측대보)이 아니다. s ≥ 0.9 구간은 걷기와 같은 한계.
# 그 창도 끝에서부터 온 주기(LAT_CYCLE_F) 단위로만 잰다(메인 12-03 ③): 한 주기보다 짧거나 남는 조각은 한쪽 두 발만 디딘 구간을
# 한 번 더 · 덜 세어 비율이 흔들린다(1.1 주기 창 → 0.103). 창이 한 주기보다 짧으면 재지 않고 「이어지는 걷기에서 잰다」
S_LAT_MIN = 0.9
LAT_CYCLE_F = {"gemew": 26}  # 종별 걷기 한 주기 프레임
_rm = None
_rmp = next((v for k, v in ROOT_MOTION_BY.items() if k in NAME.lower()), None)
if _rmp and os.path.exists(_rmp):
    import importlib.util
    _rms = importlib.util.spec_from_file_location("root_motion", _rmp)
    _rm = importlib.util.module_from_spec(_rms)
    _rms.loader.exec_module(_rm)


def to_world(name, t, c, piv):
    """몸 기준 발 정점 c(N × 3)를 액터가 t 까지 간 거리 · 돈 각만큼 옮긴 세상 좌표로(앞 = -Y, yaw + = 위에서 시계 반대, piv 둘레)."""
    a = math.radians(_rm.yaw(name, t))
    d = _rm.dist(name, t)
    x, y = c[:, 0] - piv[0], c[:, 1] - piv[1]
    out = c.copy()
    out[:, 0] = piv[0] + x * math.cos(a) - y * math.sin(a)
    out[:, 1] = piv[1] + x * math.sin(a) + y * math.cos(a) - d
    return out


def stretch_limits(action):
    a = _acc.get(action)
    return (a[0] * ACCEPT_MARGIN, a[1] * ACCEPT_MARGIN) if a else (STRETCH_P999, STRETCH_P999)


under_e = np.zeros(len(ed), bool)
if _ub is not None:
    _vn = np.array([v.normal.z for v in me.vertices])
    _uv = _vn < _ub
    under_e = _uv[ed[:, 0]] & _uv[ed[:, 1]]
ground_v = np.array([not (str(top[i]).startswith(NOT_GROUND) or str(top[i]) in TAIL_SET) for i in range(NV)])
ground_v &= membrane_w < 0.5
FOOT = {}
for leg, chain in LEGS.items():
    fw = bone_w(tuple(chain[-2:]))
    FOOT[leg] = np.where(fw > 0.5)[0]

# 가중치 품질(쉰 자세)
weights = dict(vertices=NV, empty=int((wsum < 1e-3).sum()), unnormalized=int((np.abs(wsum - 1) > 0.01).sum()),
               max_influences=int(nonzero.max()), over4=int((nonzero > 4).sum()), over8=int((nonzero > 8).sum()))
# 다리끼리 무게 번짐: 한 정점이 다른 다리 두 개 넘게에서 0.05 넘게 받음
legmix = np.zeros(NV, np.int32)
for leg, chain in LEGS.items():
    legmix += bone_w(tuple(chain)) > 0.05
weights["leg_bleed"] = int((legmix >= 2).sum())


def head_pose(b):
    return arm.matrix_world @ pb[b].head


def bone_mat(b):
    return arm.matrix_world @ pb[b].matrix


# ── 관절 자리(쉰 자세) ─────────────────────────────────────────
pivots = []
for par, ch, label, apex, tol in JOINTS:
    if par not in pb or ch not in pb:
        continue
    j = np.array(head_pose(ch))
    p0 = np.array(head_pose(par))
    # 자식 다음 관절(없으면 자식 뼈 꼬리)
    chain = next(c for c in LEGS.values() if ch in c)
    k = chain.index(ch)
    c1 = np.array(head_pose(chain[k + 1])) if k + 1 < len(chain) else np.array(arm.matrix_world @ pb[ch].tail)
    seg_a, seg_b = np.linalg.norm(j - p0), np.linalg.norm(c1 - j)
    axis = (c1 - p0) / max(np.linalg.norm(c1 - p0), 1e-9)
    wp, wc = W.get(par, np.zeros(NV)), W.get(ch, np.zeros(NV))
    # 단면: 관절 평면 ± 짧은 마디 15 % 안의 그 두 뼈 정점
    near = np.abs((REST - j) @ axis) < 0.15 * min(seg_a, seg_b)
    sel = near & ((wp + wc) > 0.5)
    if sel.sum() < 8:
        pivots.append(dict(joint=label, n=int(sel.sum()), note="단면 정점 부족"))
        continue
    c = REST[sel].mean(0)
    perp = (c - j) - ((c - j) @ axis) * axis
    radius = float(np.median(np.linalg.norm((REST[sel] - c) - np.outer((REST[sel] - c) @ axis, axis), axis=1)))
    seam = (wp > 0.25) & (wc > 0.25) & ((wp + wc) > 0.6)
    seam_off = float(((REST[seam].mean(0) - j) @ axis)) if seam.sum() >= 4 else float("nan")
    pivots.append(dict(joint=label, radius_mm=radius * 1000, pivot_off_mm=float(np.linalg.norm(perp)) * 1000,
                       pivot_off=float(np.linalg.norm(perp)) / max(radius, 1e-6),
                       seam_off_mm=seam_off * 1000, seam_off=abs(seam_off) / max(min(seg_a, seg_b), 1e-6) if seam_off == seam_off else float("nan"),
                       bad=bool((np.linalg.norm(perp) / max(radius, 1e-6) > PIVOT_OFF and not label.startswith(("어깨", "무릎"))) or (seam_off == seam_off and abs(seam_off) / max(min(seg_a, seg_b), 1e-6) > SEAM_OFF))))

# 관절 굽힘 축(쉰 자세의 월드 옆축 X 를 부모 뼈 로컬로 — 몸이 굴러도 같은 뜻)
HINGE = {}
for par, ch, *_ in JOINTS:
    if par in pb:
        HINGE[par] = (bone_mat(par).to_3x3().inverted() @ Vector((1, 0, 0))).normalized()


def bend(par, ch):
    """옆에서 본 굽힘 각(도): 부모 → 자식 방향이 꺾인 각, 꼭지가 앞(머리 -Y 쪽)이면 +."""
    chain = next(c for c in LEGS.values() if ch in c)
    k = chain.index(ch)
    a, b = head_pose(par), head_pose(ch)
    c = head_pose(chain[k + 1]) if k + 1 < len(chain) else arm.matrix_world @ pb[ch].tail
    d1, d2 = (b - a).normalized(), (c - b).normalized()
    hinge = (bone_mat(par).to_3x3() @ HINGE[par]).normalized()
    s = d1.cross(d2).dot(hinge)
    return math.degrees(math.atan2(s, d1.dot(d2)))


REST_BEND = {lab: bend(p, c) for p, c, lab, *_ in JOINTS if p in pb and c in pb}

# 움직임 범위 시험(ROM): 관절마다 해부 방향으로 ROM_DEG 굽혀 그 다리 모서리가 얼마나 늘어나나 — 관절 자리 · 가중치 이음이 틀리면 여기서 늘어난다
ROM_DEG = 45.0
ROM_P99 = 1.5            # 굽힌 관절 곁 모서리 99 백분위 늘음 비 한도
rom = {}
for par, ch, lab, apex, tol in JOINTS:
    if lab not in REST_BEND:
        continue
    b = pb[ch]
    h = (bone_mat(par).to_3x3() @ HINGE[par]).normalized()
    Mq = bone_mat(ch).to_quaternion()
    from mathutils import Quaternion as _Q
    qw = _Q(h, math.radians(ROM_DEG * apex))
    b.rotation_quaternion = Mq.inverted() @ qw @ Mq
    co = mesh_co()
    b.rotation_quaternion = (1, 0, 0, 0)
    wj = W.get(par, np.zeros(NV)) + W.get(ch, np.zeros(NV))
    e = (wj[ed[:, 0]] > 0.1) | (wj[ed[:, 1]] > 0.1)
    L = np.linalg.norm(co[ed[:, 0]] - co[ed[:, 1]], axis=1)
    rr, grow = L / L0, L - L0
    rom[lab] = dict(p99=float(np.percentile(rr[e], 99)) if e.any() else 0.0, max_mm=float(grow[e].max() * 1000) if e.any() else 0.0,
                    tear=int(((rr > TEAR_RATIO) & (grow > TEAR_H * H) & e).sum()))
    rom[lab]["bad"] = bool(rom[lab]["p99"] > ROM_P99 or rom[lab]["tear"])
mesh_co()
# 마디 길이(부모 머리 ↔ 자식 머리) — 뿌리 · 이름 없는 보조 뼈 포함 모든 변형 뼈
SEGS = [(b.parent.name, b.name) for b in arm.data.bones if b.parent and b.parent.name != ROOT and not b.name.startswith((STRETCH_OK + RIGID_OK) or ("\0",))
        and not (scale_ok(b.name) or scale_ok(b.parent.name))]
SEG0 = {s: (head_pose(s[1]) - head_pose(s[0])).length for s in SEGS}
SEGS = [s for s in SEGS if SEG0[s] > 1e-4]


def fcurves(action):
    if hasattr(action, "layers") and action.layers:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    yield from bag.fcurves
    else:
        yield from action.fcurves


actions = sorted(bpy.data.actions, key=lambda a: a.name)
if GEMEW:
    actions = [a for a in actions if a.name.startswith("Gemew_")]
if ONLY:
    actions = [a for a in actions if any(a.name == o or a.name.endswith(o) for o in ONLY)]


def is_loco(name):
    n = name.lower().replace("gemew_", "")
    return any(k in n for k in LOCO) and "takeoff" not in n


def speed_for(name):
    n = name.lower().replace("gemew_", "")
    if n in SPEED:
        return SPEED[n] / 100.0
    for k in sorted(SPEED, key=len, reverse=True):  # 긴 이름부터(hopfast 가 hop 에 걸리지 않게)
        if k in n:
            return SPEED[k] / 100.0
    return None


results = []
frame_bad = {}  # 동작 → {프레임: [까닭]}
for act in actions:
    arm.animation_data.action = act
    keyed_loc = sorted({fc.data_path.split('"')[1] for fc in fcurves(act) if fc.data_path.endswith(".location") and '"' in fc.data_path
                        and max(abs(k.co.y) for k in fc.keyframe_points) > 1e-4} - {ROOT})
    keyed_scale = sorted({fc.data_path.split('"')[1] for fc in fcurves(act) if fc.data_path.endswith(".scale") and '"' in fc.data_path
                          and max(abs(k.co.y - 1) for k in fc.keyframe_points) > 1e-3})
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    frames = sorted(set(range(f0, f1 + 1, STEP)) | {f1})
    r = dict(action=act.name, frames=len(frames), seconds=(f1 - f0) / FPS, keyed_loc=keyed_loc, keyed_scale=keyed_scale,
             seg_max=0.0, seg_where="", scale_max=0.0, scale_where="", tear=0, tear_where="", p999=0.0, leg_p999=0.0, memb_p999=0.0,
             reverse=[], bend_range={}, sink_mm=0.0, sink_frame=None, float_mm=None, slide_cm=0.0, slide_where="", ground_speed=None, seam_mm=0.0)
    bad = {}
    foot_track = {leg: [] for leg in LEGS}
    minz_frames = []
    bend_seen = {lab: [999.0, -999.0] for lab in REST_BEND}
    r["wing_spread"] = None
    _st = STANCE_MAX > 0 and (act.name in STANCE_ACTS or any(act.name.endswith("|" + n) for n in STANCE_ACTS))
    r["stance_max"] = 0.0 if _st else None
    for f in frames:
        scene.frame_set(f)
        co = mesh_co()
        # 7. 새 가만히 날개 벌림(5 판 2 차 — 메인 「십자 실루엣」): 첫 프레임 앞에서 본 전체 폭 ÷ 날개 뺀 몸 폭.
        #    접은 날개는 몸 옆에 붙어 1.3 안팎, 반쯤 벌린 날개(예전 접기 0.5 ~ 1.0)는 2 넘게
        if f == frames[0] and PROFILE == "bird" and "idle" in act.name.lower() and WING_V.any():
            body_w = float(np.ptp(co[~WING_V, 0])) if (~WING_V).any() else 1.0
            r["wing_spread"] = float(np.ptp(co[:, 0]) / max(body_w, 1e-6))
            if r["wing_spread"] > WING_SPREAD_MAX:
                bad.setdefault(f, set()).add("날개 벌림")
        # 1. 뼈 마디 길이 · 크기
        for s in SEGS:
            if any(k in NAME.lower() and s[1].startswith(p) for k, p in SLIDE_OK_BY.items()):
                continue  # 종별로 옮겨도 되는 뼈(젬냥 어깨뼈 미끄러짐)
            d = abs((head_pose(s[1]) - head_pose(s[0])).length / SEG0[s] - 1)
            if d > r["seg_max"]:
                r["seg_max"], r["seg_where"] = d, f"f{f} {s[0]} → {s[1]}"
            if d > BONE_TOL:
                bad.setdefault(f, set()).add("뼈 길이")
        for b in pb:
            if scale_ok(b.name):
                continue
            sc = b.matrix.to_scale()
            d = max(abs(c - 1) for c in sc)
            if d > r["scale_max"]:
                r["scale_max"], r["scale_where"] = d, f"f{f} {b.name}"
            if d > BONE_TOL:
                bad.setdefault(f, set()).add("뼈 크기")
        # 1b. 이음 벌어짐: 같은 자리 무리마다 무리 가운데에서 가장 먼 정점 거리
        if len(SEAMV):
            pts = co[SEAMV]
            cen = np.zeros((SEAMG.max() + 1, 3))
            np.add.at(cen, SEAMG, pts)
            cnt = np.bincount(SEAMG, minlength=len(cen))[:, None]
            cen = cen / np.maximum(cnt, 1)
            gap = float(np.linalg.norm(pts - cen[SEAMG], axis=1).max()) * 2
            if gap > r["seam_mm"] / 1000:
                r["seam_mm"] = gap * 1000
            if gap > SEAM_TOL:
                bad.setdefault(f, set()).add("이음 벌어짐")
        # 2. 모서리
        L = np.linalg.norm(co[ed[:, 0]] - co[ed[:, 1]], axis=1)
        rr = L / L0
        grow = L - L0
        body = ~face_e & ~memb_e
        tear = (rr > TEAR_RATIO) & (grow > TEAR_H * H) & body
        if tear.sum() > r["tear"]:
            i = int(np.argmax(np.where(tear, grow, 0)))
            r["tear"], r["tear_where"] = int(tear.sum()), f"f{f} {top[ed[i, 0]]} · {top[ed[i, 1]]} ({rr[i]:.1f} 배 · {grow[i] * 1000:.0f} mm)"
        if tear.sum():
            bad.setdefault(f, set()).add("찢어짐")
        r["p999"] = max(r["p999"], float(np.percentile(rr[body], 99.9)))
        if leg_e.any():
            lp = float(np.percentile(rr[leg_e & body & ~under_e], 99.9))
            leg_lim, under_lim = stretch_limits(act.name)
            if lp > leg_lim:
                bad.setdefault(f, set()).add("다리 늘어남")
            r["leg_p999"] = max(r["leg_p999"], lp)
            if under_e.any():  # 종별 아래면(젬냥 배 밑 · 꼬리 아래면) — 다리 무게가 섞인 것만이 아니라 아래면 몸 모서리 모두
                up_ = float(np.percentile(rr[under_e & body], 99.9))
                if up_ > under_lim:
                    bad.setdefault(f, set()).add("아래면 늘어남")
                r["under_p999"] = max(r.get("under_p999", 0.0), up_)
            r["leg_lim"], r["under_lim"] = leg_lim, under_lim
        if memb_e.any():
            r["memb_p999"] = max(r["memb_p999"], float(np.percentile(rr[memb_e], 99.9)))
        # 4. 반대 꺾임
        for par, ch, lab, apex, tol in JOINTS:
            if lab not in REST_BEND:
                continue
            a = bend(par, ch)
            bend_seen[lab][0] = min(bend_seen[lab][0], a)
            bend_seen[lab][1] = max(bend_seen[lab][1], a)
            if a * apex < min(0.0, REST_BEND[lab] * apex) - tol:  # 곧게 편 자리(쉰 자세가 이미 젖혀졌으면 그 자리)를 넘어 허용각보다 더
                r["reverse"].append(f"f{f} {lab} {a:+.0f}°")
                bad.setdefault(f, set()).add("반대 꺾임")
        # 5. 땅 · 발
        zmin = float(np.percentile(co[ground_v, 2], 0.02))
        minz_frames.append(zmin)
        sink = GROUND - zmin
        if sink > r["sink_mm"] / 1000:
            r["sink_mm"], r["sink_frame"] = sink * 1000, f
        if sink > SINK_H * H:
            bad.setdefault(f, set()).add("땅 파고듦")
        # 몸이 30° 넘게 기울면(쓰러짐 · 구름) 발은 몸과 함께 땅을 구른다 — 디딤으로 재지 않는다
        upv = (bone_mat(ROOT).to_3x3() @ arm.data.bones[ROOT].matrix_local.to_3x3().inverted() @ Vector((0, 0, 1))).normalized()
        upright = upv.z > math.cos(math.radians(30))
        if _st and upright and ("death" not in act.name.lower() or f <= f0 + STANCE_DEATH * (f1 - f0)):  # 죽기는 쓰러지기 전(앞 몫)만
            for leg, idx in FOOT.items():
                pair = [k for k in LEGS if k[0] == leg[0]]  # 앞(F) · 뒤(B) 쌍
                cx = float(np.mean([head_pose(LEGS[k][_prof["legs"][k]["up"]]).x for k in pair]))
                rs = abs(float(co[idx, 0].mean()) - cx) / HW["front" if _prof["legs"][leg]["front"] else "hind"]
                if rs > r["stance_max"]:
                    r["stance_max"], r["stance_where"] = rs, f"f{f} {leg}"
                if rs > STANCE_MAX:
                    bad.setdefault(f, set()).add("발 벌림")
        for leg, idx in FOOT.items():
            if len(idx):
                foot_track[leg].append((f, co[idx].copy() if upright else co[idx].copy() + np.array([0, 0, 10.0])))
    rspec = _rm.spec(act.name) if _rm else None
    if rspec:  # 액터 움직임을 걸어 세상 좌표로(위 ROOT_MOTION_BY)
        pv = rspec.get("pivot")
        piv = (0.0, float(np.mean([(arm.matrix_world @ arm.data.bones[b].head_local).y for b in pv]))) if pv else (0.0, 0.0)
        for leg in foot_track:
            foot_track[leg] = [(f, to_world(act.name, (f - f0) / max(1, f1 - f0), c, piv)) for f, c in foot_track[leg]]
        r["root_motion"] = dict(dist_cm=round(_rm.dist(act.name, 1.0) * 100, 2), yaw_deg=round(_rm.yaw(act.name, 1.0), 2), pivot_y=round(piv[1], 4))
    # 미끄러짐: 디딤이 시작될 때 가장 낮은 발 정점들을 골라(고정) 디딤이 끝날 때까지 그 정점들이 땅 속도 밖으로 움직인 가장 큰 거리
    loco = is_loco(act.name)
    on = lambda fc: float(fc[:, 2].min()) - GROUND < CONTACT_H * H
    vs = []
    for leg, tr in foot_track.items():
        for (fa, ca), (fb, cb) in zip(tr, tr[1:]):
            if on(ca) and on(cb):
                low = np.argsort(ca[:, 2])[:max(3, len(ca) // 50)]
                vs.append(float((cb[low, AX].mean() - ca[low, AX].mean()) / ((fb - fa) / FPS)))
    v = speed_for(act.name)
    if v is None:
        v = float(np.median(vs)) if (loco and vs) else 0.0
    if rspec:
        v = 0.0  # 세상 좌표 — 디딘 발은 서 있어야 한다
    r["ground_speed"] = v * 100
    lim = max(SLIDE_CM, SLIDE_H * H * 100)
    for leg, tr in foot_track.items():
        k = 0
        while k < len(tr):
            if not on(tr[k][1]):
                k += 1
                continue
            fa, ca = tr[k]
            low = np.argsort(ca[:, 2])[:max(3, len(ca) // 50)]
            p0 = ca[low, :2].mean(0)
            worst, kk = 0.0, k
            while kk < len(tr) and on(tr[kk][1]):
                fb, cb = tr[kk]
                if cb[low, 2].min() - GROUND < CONTACT_H * H:  # 고른 정점이 아직 땅에 닿아 있을 때만(발을 굴려 떼는 동안은 미끄러짐이 아님)
                    d = cb[low, :2].mean(0) - p0 - (np.array([v * (fb - fa) / FPS, 0.0]) if AX == 0 else np.array([0.0, v * (fb - fa) / FPS]))
                    worst = max(worst, float(np.linalg.norm(d)))
                kk += 1
            fe = tr[kk - 1][0]
            if worst * 100 > r["slide_cm"]:
                r["slide_cm"], r["slide_where"] = worst * 100, f"{leg} f{fa}–{fe}"
            if worst * 100 > lim:
                for ff in range(fa, fe + 1):
                    bad.setdefault(ff, set()).add("발 미끄러짐")
            k = kk
    if loco:
        r["float_mm"] = float(min(minz_frames) - GROUND) * 1000
    r["bend_range"] = {k: [round(a, 1), round(b, 1)] for k, (a, b) in bend_seen.items()}
    # 6. 같은 쪽 앞 · 뒷다리가 함께 듦(5 판 — 사용자 12-02 「같은 쪽 앞발 + 뒷다리를 함께 움직이지 않아」): 네발 걷기 · 트롯에서
    #    같은 쪽 두 발이 함께 공중이고 다른 쪽 두 발로만 선(옆 지지 — 측대보 꼴) 시간이 주기의 LAT_MAX 넘으면 실패.
    #    디딤 = 발 정점 가장 낮은 점이 땅 위 키의 2 % 안이고 앞(-Y)으로 가지 않음(제자리 걸음에서 디딘 발은 뒤로) — art/tools/rig_footfall.py 와 같은 뜻.
    r["lateral_support"] = None
    nm_ = act.name.lower()
    if loco and AX == 1 and sorted(foot_track) == ["BL", "BR", "FL", "FR"] and any(k in nm_ for k in LAT_GAITS):
        cont = {}
        for leg, tr in foot_track.items():
            tr_ = tr[:-1] if len(tr) > 2 and tr[-1][0] == f1 else tr  # 고리: 마지막 = 처음
            z = np.array([float(c[:, 2].min()) for _, c in tr_]) - GROUND
            y = np.array([float(c[np.argsort(c[:, 2])[:max(3, len(c) // 50)], AX].mean()) for _, c in tr_])  # 가장 낮은 발 정점들의 앞뒤 자리
            cont[leg] = (z < CONTACT_H * H) & ((np.roll(y, -1) - y) >= -0.002 * H)
        lat_r = ~cont["BL"] & ~cont["FL"] & cont["BR"] & cont["FR"]  # 오른쪽 두 발만 디딤
        lat_l = ~cont["BR"] & ~cont["FR"] & cont["BL"] & cont["FL"]
        lat = lat_r | lat_l
        r["lateral_support"] = float(lat.mean())
        r["lateral_side"] = [round(float(lat_l.mean()), 3), round(float(lat_r.mean()), 3)]
        if rspec and rspec.get("s"):  # 걸음 세기 s < S_LAT_MIN 프레임은 뺀다(위 S_LAT_MIN)
            trb = foot_track["BL"]
            trb = trb[:-1] if len(trb) > 2 and trb[-1][0] == f1 else trb
            m_ = np.array([rspec["s"]((f - f0) / max(1, f1 - f0)) >= S_LAT_MIN for f, _ in trb])
            cyc = next((v for k, v in LAT_CYCLE_F.items() if k in NAME.lower()), 0)
            if cyc:  # 끝에서부터 온 주기만
                idx = np.where(m_)[0]
                n_ = (len(idx) // cyc) * cyc
                m_ = np.zeros_like(m_)
                if n_:
                    m_[idx[-n_:]] = True
                r["lateral_window"] = int(len(idx))
            lat_r, lat_l = lat_r & m_, lat_l & m_
            lat = lat_r | lat_l
            r["lateral_support"] = float(lat[m_].mean()) if m_.any() else 0.0
            r["lateral_side"] = [round(float(lat_l[m_].mean()), 3), round(float(lat_r[m_].mean()), 3)] if m_.any() else [0.0, 0.0]
            r["lateral_frames"] = int(m_.sum())
            if not m_.any():  # 창 < 1 주기 — 재지 않음
                r["lateral_support"], r["lateral_side"] = None, None
        side_lim = next((v for k, v in LAT_MAX_SIDE_BY.items() if k in NAME.lower()), None)
        if r["lateral_support"] is None:
            over = False
        else:
            over = max(r["lateral_side"]) > side_lim if side_lim is not None else r["lateral_support"] > LAT_MAX
        if over:
            for ff in [foot_track["BL"][i][0] for i in np.where(lat)[0]]:
                bad.setdefault(ff, set()).add("같은 쪽 함께 듦")
    for k_ in ("seg_max", "scale_max", "p999", "leg_p999", "memb_p999", "sink_mm", "slide_cm", "ground_speed", "seam_mm"):
        r[k_] = float(r[k_])
    r["slide_limit_cm"] = lim
    r["reverse"] = r["reverse"][:12]
    r["bad_frames"] = sorted(bad)
    r["fail"] = sorted({x for s in bad.values() for x in s})
    frame_bad[act.name] = {f: sorted(s) for f, s in bad.items()}
    results.append(r)
    print(f"[rig_check] {NAME} {act.name}: 뼈 {r['seg_max'] * 100:.2f} % · 크기 {r['scale_max'] * 100:.2f} % · 이음 {r['seam_mm']:.1f} mm · 찢어짐 {r['tear']} · 다리 p99.9 {r['leg_p999']:.2f} · "
          f"반대 꺾임 {len(r['reverse'])} · 파고듦 {r['sink_mm']:.0f} mm · 미끄러짐 {r['slide_cm']:.1f} cm"
          + (f" · 아래면 p99.9 {r['under_p999']:.2f}" if r.get("under_p999") is not None else "")
          + (f" (한도 다리 {r['leg_lim']:.2f} · 아래면 {r['under_lim']:.2f})" if r.get("leg_lim") not in (None, STRETCH_P999) else "")
          + (f" · 옆 지지 {r['lateral_support']:.2f}" if r["lateral_support"] is not None else "")
          + (f" · 날개 벌림 {r['wing_spread']:.2f}" if r.get("wing_spread") is not None else "")
          + (f" · 발 벌림 {r['stance_max']:.2f}({r.get('stance_where', '')})" if r.get("stance_max") is not None else "") + f" → {', '.join(r['fail']) or '통과'}")
    if r.get("root_motion"):
        rm_ = r["root_motion"]
        print(f"[rig_check] {NAME} {act.name}: 액터 움직임 걸고 세상 좌표로 잼 — 앞 {rm_['dist_cm']:.1f} cm · 돌기 {rm_['yaw_deg']:.0f}° · 미끄러짐 한도 {lim:.1f} cm"
              + ((f" · 옆 지지는 s ≥ {S_LAT_MIN} 창 {r.get('lateral_window', r['lateral_frames'])} 프레임 중 끝에서 온 주기 {r['lateral_frames']} 프레임만"
                  if r["lateral_frames"] else f" · 옆 지지 안 잼 — s ≥ {S_LAT_MIN} 창 {r.get('lateral_window', 0)} 프레임 < 1 주기, 이어지는 걷기에서 잰다")
                 if r.get("lateral_frames") is not None else ""))

summary = dict(name=NAME, source=SRC, profile=PROFILE, height_m=H, ground_z=GROUND, weights=weights, pivots=pivots, rom=rom,
               rest_bend={k: round(v, 1) for k, v in REST_BEND.items()},
               limits=dict(bone=BONE_TOL, tear_ratio=TEAR_RATIO, tear_h=TEAR_H, leg_p999=STRETCH_P999, pivot=PIVOT_OFF, seam=SEAM_OFF,
                           contact_h=CONTACT_H, slide_cm=SLIDE_CM, slide_h=SLIDE_H, sink_h=SINK_H),
               actions=results)
with open(os.path.join(OUT, f"{NAME}.json"), "w", encoding="utf-8") as fp:
    json.dump(summary, fp, ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))

# ── 표 ─────────────────────────────────────────────────
md = [f"### {NAME} ({PROFILE} · 키 {H:.2f} m · 정점 {NV})", "",
      f"가중치: 빈 정점 {weights['empty']} · 합 ≠ 1 {weights['unnormalized']} · 최대 영향 {weights['max_influences']} · 5 뼈 넘음 {weights['over4']} · 다리 둘 넘게 섞임 {weights['leg_bleed']}", "",
      f"| 관절 | 다리 반지름 mm | 관절 ↔ 단면 가운데 mm (반지름 비) | 가중치 이음 ↔ 관절 mm (마디 비) | 쉰 자세 굽힘° | {ROM_DEG:.0f}° 굽힘 늘음 p99 · 최대 mm · 찢어짐 | 판정 |", "|---|---|---|---|---|---|---|"]
for p in pivots:
    if "radius_mm" not in p:
        ro = rom.get(p["joint"], dict(p99=0, max_mm=0, tear=0, bad=False))
        md.append(f"| {p['joint']} | — | — | — | — | {ro['p99']:.2f} · {ro['max_mm']:.0f} · {ro['tear']} | {p['note']} |")
        continue
    ro = rom.get(p["joint"], dict(p99=0, max_mm=0, tear=0, bad=False))
    md.append(f"| {p['joint']} | {p['radius_mm']:.0f} | {p['pivot_off_mm']:.0f} ({p['pivot_off']:.2f}) | {p['seam_off_mm']:.0f} ({p['seam_off']:.2f}) | "
              f"{REST_BEND.get(p['joint'], 0):+.0f} | {ro['p99']:.2f} · {ro['max_mm']:.0f} · {ro['tear']} | {'❌' if (p['bad'] or ro['bad']) else '✅'} |")
md += ["", "| 동작 | 프레임 | 뼈 길이 % | 뼈 크기 % | 이음 벌어짐 mm | 찢어짐 | 다리 늘음 p99.9 | 반대 꺾임 | 파고듦 mm | 미끄러짐 cm (한도) | 판정 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
for r in results:
    md.append(f"| {r['action']} | {r['frames']} | {r['seg_max'] * 100:.2f} | {r['scale_max'] * 100:.2f} | {r['seam_mm']:.1f} | {r['tear']} | {r['leg_p999']:.2f} | {len(r['reverse'])} | "
              f"{r['sink_mm']:.0f} | {r['slide_cm']:.1f} ({r['slide_limit_cm']:.1f}) | {'❌ ' + ' · '.join(r['fail']) if r['fail'] else '✅'} |")
md += ["", "자리:", ""]
for r in results:
    bits = [x for x in (r["seg_where"] and r["seg_max"] > BONE_TOL and f"뼈 {r['seg_where']}", r["scale_where"] and r["scale_max"] > BONE_TOL and f"크기 {r['scale_where']}",
                        r["tear"] and f"찢어짐 {r['tear_where']}", r["reverse"] and "반대 꺾임 " + ", ".join(r["reverse"][:4]),
                        r["slide_cm"] > r["slide_limit_cm"] and f"미끄러짐 {r['slide_where']}",
                        r["keyed_loc"] and f"위치 키 {r['keyed_loc'][:6]}", r["keyed_scale"] and f"크기 키 {r['keyed_scale'][:6]}") if x]
    if bits:
        md.append(f"- {r['action']}: " + " / ".join(bits))
# ── 9. 나는 날갯짓 · 활공(--flight-checks 줄 때만): 검사 F1 ~ F12 · G1 ~ G4 — art/tools/flap_checks.py(블렌더 없이 도는 판정) ──────────
#    점은 blender_wing_path.py 와 같은 16 개(같은 끝 · 뒤 가장자리 정점 고르기)에 몸 아랫선(spine.001 · tail.001 정점 중 가장 배 쪽) ·
#    발 끝(toe* 뼈 꼬리)을 덧붙여 <이름>_flight.npz 로 남긴다 — `python art/tools/flap_checks.py 이름=<이름>_flight.npz --L …` 가 같은 표를 낸다.
#    --flight-L 날개 길이(m, 0 = 동작 안 최대) · --flight-actions flap,glide(이름 차례 = 날갯짓, 활공)
if "--flight-checks" in argv:
    import flap_checks  # noqa: E402
    FL_L = float(opt("--flight-L", "0"))
    FL_ACTS = [x for x in opt("--flight-actions", "flap,glide").split(",") if x]
    _fme = max((o for o in scene.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))  # blender_wing_path.py 와 같은 메시
    _fgi = {g.index: g.name for g in _fme.vertex_groups}

    def _fl_side_bone(n):
        b = arm.data.bones.get(n)
        while b and b.name.split(".")[0] not in ("wing_upper", "wing_fore", "wing_hand"):
            b = b.parent
        return b.name if b else ""

    arm.animation_data.action = None
    for b in pb:
        b.rotation_quaternion, b.location, b.scale = (1, 0, 0, 0), (0, 0, 0), (1, 1, 1)
    bpy.context.view_layer.update()
    _dg = bpy.context.evaluated_depsgraph_get()
    _oe = _fme.evaluated_get(_dg)
    _m = _oe.to_mesh()
    _FR = np.empty(len(_m.vertices) * 3)
    _m.vertices.foreach_get("co", _FR)
    _FR = _FR.reshape(-1, 3) @ np.array(_oe.matrix_world)[:3, :3].T + np.array(_oe.matrix_world)[:3, 3]
    _oe.to_mesh_clear()
    _fown = np.array([_fl_side_bone(_fgi.get(max(v.groups, key=lambda e: e.weight).group, "")) if v.groups else "" for v in _fme.data.vertices])
    _fpick = {}
    if all(f"wing_upper.{s}" in pb and f"wing_hand.{s}" in pb for s in ("L", "R")):
        for s in ("L", "R"):
            sh = np.array(arm.matrix_world @ arm.data.bones[f"wing_upper.{s}"].head_local)
            wr = np.array(arm.matrix_world @ arm.data.bones[f"wing_hand.{s}"].head_local)
            h = np.nonzero(_fown == f"wing_hand.{s}")[0]
            fo = np.nonzero(_fown == f"wing_fore.{s}")[0]
            u = (wr - sh) / np.linalg.norm(wr - sh)
            dd = _FR[fo] - sh
            _fpick[s] = (h[np.argmax(np.linalg.norm(_FR[h] - sh, axis=1))], fo[np.argmax(np.linalg.norm(dd - np.outer(dd @ u, u), axis=1))])
    _ftop = np.array([_fgi.get(max(v.groups, key=lambda e: e.weight).group, "") if v.groups else "" for v in _fme.data.vertices])
    _ftorso = np.nonzero(np.isin(_ftop, ["spine.001", "tail.001"]))[0]  # 몸 아랫선 = 골반 ~ 꽁지 밑동
    _ffeet = [n for n in pb.keys() if n.startswith("toe")]
    _fz = {}
    for act in bpy.data.actions:
        base = next((n for n in FL_ACTS if act.name.split("|")[-1].lower() == n), None)
        if not base or not _fpick:
            continue
        arm.animation_data.action = act
        if getattr(act, "slots", None):
            arm.animation_data.action_slot = act.slots[0]
        f0, f1 = (int(round(x)) for x in act.frame_range)
        rows, belly, feet = [], [], []
        for f in range(f0, f1 + 1):
            scene.frame_set(f)
            bpy.context.view_layer.update()
            _oe = _fme.evaluated_get(bpy.context.evaluated_depsgraph_get())
            _m = _oe.to_mesh()
            P = np.empty(len(_m.vertices) * 3)
            _m.vertices.foreach_get("co", P)
            P = P.reshape(-1, 3) @ np.array(_oe.matrix_world)[:3, :3].T + np.array(_oe.matrix_world)[:3, 3]
            _oe.to_mesh_clear()
            M = arm.matrix_world

            def _hd(n):
                return list(M @ pb[n].head)
            row = []
            for s in ("L", "R"):
                row += [_hd(f"wing_upper.{s}"), _hd(f"wing_fore.{s}"), _hd(f"wing_hand.{s}"), list(P[_fpick[s][0]]), list(P[_fpick[s][1]])]
            row += [_hd("spine.001"), _hd("neck.001"), _hd("head"), [0, 0, float(P[:, 2].min())]]
            row += [_hd(n) if n in pb else [0, 0, 0] for n in ("toe.L", "toe.R")]
            rows.append(row)
            bx = np.array(row[11]) - np.array(row[10])
            bx[0] = 0
            bx /= max(np.linalg.norm(bx), 1e-9)
            dors = np.array([0, bx[2], -bx[1]])
            if len(_ftorso):
                belly.append(P[_ftorso[np.argmin(P[_ftorso] @ dors)]])
            feet.append([list(M @ pb[n].tail) for n in _ffeet])
        _fz[base] = np.array(rows)
        if len(_ftorso) and _ffeet:
            _fz[f"{base}__belly"], _fz[f"{base}__feet"] = np.array(belly), np.array(feet)
    _fz["fps"] = np.array(FPS)
    np.savez(os.path.join(OUT, f"{NAME}_flight.npz"), **_fz)
    _fres = flap_checks.evaluate(_fz, FL_L, "L", FL_ACTS[0] if FL_ACTS else "flap", FL_ACTS[1] if len(FL_ACTS) > 1 else "glide")
    md += [""] + flap_checks.markdown(NAME, _fres)
    with open(os.path.join(OUT, f"{NAME}_flight.json"), "w", encoding="utf-8") as fp:
        json.dump(dict(name=NAME, L=FL_L, info=_fres["info"], checks=flap_checks.rows_json(_fres)), fp, ensure_ascii=False, indent=1)
with open(os.path.join(OUT, f"{NAME}.md"), "w", encoding="utf-8") as fp:
    fp.write("\n".join(md) + "\n")
print("\n".join(md))

# ── 접촉 시트 재료: 동작마다 고른 프레임을 옆 · 앞 · 3/4 로(문제 프레임 먼저) ──────────
if SHOTS > 0:
    eng = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_WORKBENCH"
    sh = scene.display.shading
    sh.light, sh.color_type = "STUDIO", "VERTEX"
    sh.show_cavity = False
    scene.render.resolution_x, scene.render.resolution_y = 360, 300
    scene.render.film_transparent = False
    scene.world = scene.world or bpy.data.worlds.new("w")
    # 늘음 색: 정점 색 「rigcheck」 — 회색 몸 · 늘음 비 1.6 ~ 3 을 노랑 → 빨강
    attr = me.color_attributes.get("rigcheck") or me.color_attributes.new("rigcheck", "FLOAT_COLOR", "POINT")
    me.color_attributes.active_color = attr
    me.color_attributes.render_color_index = list(me.color_attributes).index(attr)
    cam = bpy.data.objects.new("rc_cam", bpy.data.cameras.new("rc_cam"))
    scene.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    scene.camera = cam
    c0 = (REST.min(0) + REST.max(0)) / 2
    span = float(max(np.ptp(REST[:, 1]), np.ptp(REST[:, 2]), np.ptp(REST[:, 0]))) * 1.35
    views = {"side": (Vector((1, 0, 0)),), "front": (Vector((0, -1, 0)),), "q34": (Vector((0.7, -0.7, 0.25)).normalized(),)}

    def color(co):
        L = np.linalg.norm(co[ed[:, 0]] - co[ed[:, 1]], axis=1)
        rr = L / L0
        vr = np.ones(NV)
        np.maximum.at(vr, ed[:, 0], rr)
        np.maximum.at(vr, ed[:, 1], rr)
        t = np.clip((vr - STRETCH_P999) / (3.0 - STRETCH_P999), 0, 1)
        col = np.zeros((NV, 4))
        col[:, 0] = 0.62 + 0.38 * np.clip(t * 2, 0, 1)
        col[:, 1] = 0.62 * (1 - t) + 0.25 * (1 - np.clip(t * 2, 0, 1))
        col[:, 2] = 0.66 * (1 - np.clip(t * 3, 0, 1))
        col[:, 3] = 1
        attr.data.foreach_set("color", col.ravel().astype(np.float32))

    shot_list = []
    for r in results:
        act = bpy.data.actions[r["action"]]
        arm.animation_data.action = act
        f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
        badf = r["bad_frames"]
        pick = []
        if badf:  # 문제 프레임: 가장 많이 겹친 자리부터 반
            pick = [badf[int(i)] for i in np.linspace(0, len(badf) - 1, min(len(badf), max(1, SHOTS // 2)))]
        even = [int(round(x)) for x in np.linspace(f0, f1, SHOTS)]
        for f in even:
            if len(pick) >= SHOTS:
                break
            if all(abs(f - p) > 1 for p in pick):
                pick.append(f)
        pick = sorted(set(pick))[:SHOTS]
        for f in pick:
            scene.frame_set(f)
            co = mesh_co()
            color(co)
            ctr = Vector(((co.min(0) + co.max(0)) / 2).tolist())
            for vn, (d,) in views.items():
                cam.data.ortho_scale = span
                cam.location = ctr + d * 6
                cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
                p = os.path.join(OUT, "shots", f"{NAME}__{act.name.replace(':', '_')}__f{f:03d}__{vn}.png")
                scene.render.filepath = p
                bpy.ops.render.render(write_still=True)
            shot_list.append(dict(action=act.name, frame=f, bad=frame_bad[act.name].get(f, [])))
    with open(os.path.join(OUT, f"{NAME}_shots.json"), "w", encoding="utf-8") as fp:
        json.dump(dict(name=NAME, shots=shot_list), fp, ensure_ascii=False, indent=1)
    print(f"[rig_check] 그림 {len(shot_list)} 프레임 × 3")
