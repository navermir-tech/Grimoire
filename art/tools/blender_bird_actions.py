"""두 발 새 공용 동작(+ 날개 세트) — 가만히 · 걷기 · 날갯짓 · 활공 · 날개 접기(docs/art/rigging-guide.md 「두 발 새 · 페리톤」 · 「날개」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_bird_actions.py -- <리깅.glb> <결과.glb>
        [--actions idle,walk,flap,glide,wingflap,death|hop] [--walk-speed 60] [--flap-hz 2] [--up-fold 0.35] [--flight-legs tuck|trail] [--wing-plane flat|auto] [--flight-pitch 0] [--hop-speed 25] [--ground feet --tail-lift 38] [--fold aim|turn --fold-angles 70,125,115 --fold-drop 0 --fan-keep 0.06] [--fold-in 0 --fold-in-arm 0] [--death-open 0] [--fps 24]
        깃 날개(blender_feather_wing.py 결과)는 --fold turn --fold-angles 80,150,160 --fold-drop 110 --fan-keep 0.02 · 동작 foldseq(편 → 다 접힘 판정 그림용) — 「날개 접기 — 실제 새」

뼈대는 art/tools/blender_rig_bird.py(프로필 "bird" — art/tools/rig_legs.py). 기준은 네발 공용 동작과 같다: 뼈는 돌리기만(뿌리만 자리 이동),
다리는 늘이지 않는 IK 로 발 고정(무릎 꼭지 앞 · 발목 꼭지 뒤), 디딘 발은 땅 속도로 곧게 뒤로.
- 날개 접기: 팔꿈치 · 손목이 **함께** 접힌다(새 날개는 한 연결로 접힘 — Stowers 2017). fold 0 = 편 날개(맞춘 자세), 1 = 몸 옆에 Z 로 접음.
- 걷기: 한 발씩(두 발 디딤 ↔ 한 발 디딤), 머리를 앞으로 내밀었다 멈추는 까딱(목 뼈 돌림 — 늘이지 않음), 날개 접음.
- 날갯짓: 내리칠 때 펴고 올릴 때 접어 들어 올림(손목 먼저 접힘), 다리는 몸 밑으로 접어 붙임, 몸이 박자마다 조금 오르내림.
- 활공: 날개를 펴 조금 위로(이면각), 아주 느린 흔들림.
- 선 날갯짓(wingflap, 5 판): 두 발을 땅에 둔 채 날개를 펴 친다 — 날지 않는 새도 균형 · 위협 · 몸 털기로 날갯짓을 한다(사용자 12-02
  「날개가 있는 애들은 무조건 날개짓 모션이 필요함」, 타조 선회 균형 Schaller 2010 · 맹금 맨틀링). 날개 있는 모든 새 · 페리톤에 굽는다.
- 날갯짓 박자(5 판 — docs/art/rigging-guide.md 「새 자세 · 날갯짓 기준」): --flap-hz(초당 날갯짓 — 큰왜가리 2.1 · 말똥가리 2.6 실측,
  물총새 10 ~ 12 는 24 fps 에 담기지 않아 6 으로 줄임), 내리침 45 % · 올림 55 %(비둘기 0.45 — Spedding 1984), 올릴 때 손목 접기 --up-fold
  (둥근 날개 「접는 올림」 — Crandell & Tobalske 2015), 날 때 다리 --flight-legs trail(맹금 · 왜가리 · 섭금 — 뒤로 뻗어 끔) | tuck(작은 새).
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_legs  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


ACTIONS = opt("--actions", "idle,walk,flap,glide").split(",")
FPS = int(opt("--fps", "24"))
# 서 있을 때 날개 접기 정도(1 = 몸 옆에 다 접음). 편 날개로 만든 메시(Tripo)는 다 접으면 깃 판이 크게 늘어난다 — 페리톤 0.x(docs 「두 발 새」)
REST_FOLD = float(opt("--rest-fold", "1.0"))
TUCK = float(opt("--tuck", "1.0"))
FLAP_HZ = float(opt("--flap-hz", "2"))  # 초당 날갯짓 — 날갯짓 동작은 두 번 치는 고리(프레임 = 2 × FPS ÷ 박자)
UP_FOLD = float(opt("--up-fold", "0.35"))  # 올림 가운데 접기(0 ~ 1) — 둥근 날개 「접는 올림」은 손목을 크게 굽힌다(60 ~ 110°, 추정 — 0.6 안팎)
FLIGHT_LEGS = opt("--flight-legs", "tuck")  # trail = 뒤로 뻗어 끔(맹금 · 왜가리), tuck = 몸 밑에 접음(작은 새)
FLAP_UP = float(opt("--flap-up", "40"))
OPEN_LIFT = float(opt("--open-lift", "40"))  # 깃 날개 펴기 · 접기 중 손목 올림(도) — 편 끝(선 날갯짓 시작 자세)의 위팔 높이
WF_UP_FOLD = float(opt("--wf-up-fold", "0.18"))
VROLL = float(opt("--video-roll", "20"))  # 손 면이 끝 방향을 품게 하는 축 돌림 한도(도)
VEDGE = float(opt("--video-edge", "0.05"))  # 처음 · 끝 열쇠 A · C 와 마디마다 섞는 몫
VEND = float(opt("--video-end", "0.15"))  # 처음 · 끝에서 열쇠 겉면 법선으로 끌어가는 시각 몫
VTWIST = float(opt("--video-twist", "-35"))  # 도 — 뒤집힘 전 + · 뒤 − (뒤집힘 창에서 0 을 지남)
VFLIP = [float(x) for x in opt("--video-flip", "12.3,12.9").split(",")]  # 날개 윗면이 밖 → 안으로 뒤집히는 영상 시각 창(s)
VFOLDP = [float(x) for x in opt("--video-fold-plane", "").split(",") if x]  # 접힌 동안 쉰 면을 지키는 영상 시각 [끝 시작, 끝] (예 10.8,11.8)
_HS = [float(x) for x in opt("--hand-stagger", "0").split(",")]
HAND_STAG, HAND_STAG_PEAK = _HS[0], (_HS[1] if len(_HS) > 1 else 0.5)
HAND_STAG_SPLIT = _HS[2] if len(_HS) > 2 else 0.0  # 아래팔이 나눠 가질 몫(0.5 = 팔꿈치 · 손목에 반씩 — 손만 돌리면 손목 곁 덮깃이 아래팔 깃과 23 쌍 뚫음)  # 각(도) · 비틀기 몫 어디서 가장 큰지(옆에서 날로 서는 곳 — 끝 쪽)  # 10 차 손질 1: 뒤집히는 동안만 손을 긴 축 둘레로 어긋나게(도, 가운데에서 최대 · 양 끝 0) — 팔 쪽 · 손 쪽 면이 같이 날로 서지 않게
_HR = [float(x) for x in opt("--hand-ramp", "0").split(",")]
HAND_RAMP, HAND_RAMP_PEAK = _HR[0], (_HR[1] if len(_HR) > 1 else 0.5)  # 손 깃 카드를 손 긴 축 둘레로 손목 0 → 손 끝 A° 고르게 비틂(뒤집히는 동안만) — 뼈째 돌리면 손목 덮깃이 뚫음
BLIND = float(opt("--blind", "0"))  # 10 차 비틀기 판: 깃 카드마다 제 깃대(뼈 긴 축 Y) 둘레로 — 팔꿈치 0 → 날개 끝 BLIND°(블라인드), 열림 몫에 비례
BLIND_DOWN = float(opt("--blind-down", "0.3"))  # 치기 내려치는 가운데에서 남기는 몫(올려 칠 때 크게, 내려칠 때 작게)
SIMPLE = [float(x) for x in opt("--simple-interp", "").split(",") if x]  # 10 차: 단순 관절 보간 — 어깨 몫 끝 · 팔꿈치 몫 시작(예 0.55,0.30)
VIDEO_PATH = opt("--video-path", "")  # 8 차: 영상에서 찍은 손목 · 끝 길(json) — 사이 프레임이 그 길을 따라감(--wing-track 과 같이)
WING_TRACK = "--wing-track" in argv  # 7 차: 펴기 · 접기 사이 프레임을 열쇠 짓는 방식으로 프레임마다(_wing_track)
DEATH_FLEX = [float(x) for x in opt("--death-flex", "50,70,40").split(",")]  # 죽기 누운 다리 접기(무릎 · 발목 · 발가락 도) — 크게 접으면 정강이 살이 늘어 찢어짐(번개매 f25 척추 × 발목 9.6 배)
DEATH_REL = [float(x) for x in opt("--death-release", "0.25,0.6").split(",")]  # 구르기 몫 어디서 발을 땅에서 놓는지 — 늦게 놓으면 몸이 80° 구르는 동안 디딘 다리 살이 늘어 찢어짐
DEATH_CROUCH = float(opt("--death-crouch", "0.45"))  # 주저앉는 깊이(엉덩이 높이 몫) — 디딘 채 앉으면 무릎이 쉰 85° → 150° 로 굽어 허벅지 가죽이 늘어남
DEATH_TAIL = float(opt("--death-tail", "-30"))  # 죽기에서 구를 때 꽁지 들기(도)
REST_OUT = float(opt("--rest-out", "0"))  # 접힌 날개 몸 밖 기울임(도, 내림 몫만큼)
WF_TWIST = float(opt("--wf-twist", "0"))  # 10 차 손질 2: 든 V(C 열쇠 · 치기)를 위팔 긴 축 둘레로 돌림(도) — 법선을 앞뒤 축 쪽으로(3/4 에서 두 날개 모두 면)
WF_TWIST_FADE = float(opt("--wf-twist-fade", "1"))  # 치기 아래 끝에서 비틀기를 얼마나 풀지(1 = 다 풂, 0 = 그대로)
WF_SWING = float(opt("--wf-swing", "0"))  # 선 날갯짓 편 V(C 열쇠 · 치기)를 몸 위축 둘레로 돌려 면이 앞 · 옆 사이를 봄(6 차 — 앞에서 옆날 막기)
OPEN_F = float(opt("--open-frac", "0.25"))  # 깃 날개 선 날갯짓에서 펴기 · 접기 몫(앞 · 뒤 각각) — 0.25 × 36 f = 9 f(0.38 s, 영상 어림 0.3 ~ 0.4 s)
KEY_RAISE = float(opt("--key-raise", "-70"))
K5R = float(opt("--key5-raise", "0.4"))
ARCH = [float(x) for x in opt("--arch", "0,100,140,0.6").split(",")]  # 아치 열쇠: C 면 안 접기(위팔 · 아래팔 · 손 도, 부채 닫힘 몫)  # 열쇠 K5 의 raise 몫
K4P = [float(x) for x in opt("--key4", "0.45,0.6,0.6,1.0,30").split(",")]  # 열쇠 K4(아치): 면 안 접기 · 내림 · 손목 듦 · raise 몫 · 올림 도  # 열쇠 B2: 손목을 머리 높이로(날개 면 안 위팔 돌림 도) — 손은 접힌 채
KB = [float(x) for x in opt("--kb", "-35,0,15").split(",")]  # 열쇠 BH(손목 듦): 면 안 위팔 돌림 · 손 매달림 · 몸 밖 기울임(도)
KB2 = [float(x) for x in opt("--kb2", "-70,0,30").split(",")]  # 열쇠 B2H(손목 머리 높이)
KO = [float(x) for x in opt("--ko", "0.45,1.0,-70,0,45").split(",")]  # 열쇠 AO(아치 — 손이 열리기 시작, 면은 아직 옆): 면 안 접기 · 내림 · 위팔 돌림 · 매달림 · 기울임
KBW = [float(x) for x in opt("--kbw", "0.8,0.05,-0.35,0,1,0").split(",")]  # 열쇠 BW: 접힌 날개를 통째 돌려 손목을 어깨 기준 밖 · 앞 · 위 방향으로 + 손 매달림(도)
KB2W = [float(x) for x in opt("--kb2w", "0.55,0.1,0.6,0,1,0").split(",")]  # 열쇠 B2W: 손목 머리 높이 · 몸 밖
KEY_K_UP = float(opt("--key-k-up", "55"))  # 열쇠 K4 · K5: 손이 펴지는 동안 위팔 높이  # 선 날갯짓 올림의 손목 굽힘(면 안 접기 몫) — 치는 동안 날개는 거의 편 채
# 접을 때 위팔을 더 내리는 각(도) — 날개를 V 로 들어 뽑은 메시(번개매 t3 +20 ~ 30°)는 70° 뒤로 젖히고 15° 내리는 예전 접기로는
# 다 접어도 날개가 어깨 옆으로 수평에 뻗어 「반쯤 편 채 서 있는」 모습이었다(메인 — 새 자세가 이상하다)
FOLD_DROP = float(opt("--fold-drop", "0"))  # 날갯짓 위아래 각(도) — 날개를 접은 메시(늪새)는 크게 치면 손 깃이 찢어진다
FOLD_STAGGER = "--no-stagger" not in argv  # 깃 날개: 부채 · 면 안 접기를 먼저, 옆구리 내림은 나중
FOLD_ANG = [float(x) for x in opt("--fold-angles", "70,125,115").split(",")]  # turn 접기: 위팔 뒤 · 아래팔 앞 · 손 뒤(도, 날개 면 안). 깃 날개는 손이 아래팔과 거의 반대(실제 새 — 손이 아래팔 위로 포개짐)
# 앉아 쉬는 새(할시온 — 메시가 앉은 자세라 꽁지가 발보다 아래로 늘어짐): --ground feet 면 모든 동작에서 몸을 내려 발이 땅(메시 가장 낮은 점)에 서게 하고,
# 꽁지를 --tail-lift 도 들어 꽁지 끝이 땅 위에 있게 한다. 걷기 대신 hop(두 발 깡충)
GROUND_FEET = opt("--ground", "") == "feet"
TAIL_LIFT = float(opt("--tail-lift", "0"))
LEAN = float(opt("--lean", "0"))
TAIL_BEND = float(opt("--tail-bend", "0"))  # 꽁지 가운데(밑동 다음 마디와 꽁지 부채)를 더 듦 — 밑동에서만 많이 들면 엉덩이가 찢어진다  # 발 기준 땅: 몸을 앞으로 숙이는 각(도) — 꽁지를 밑동에서만 들면 엉덩이가 찢어져(할시온 30° 찢어짐 4) 몸 숙임과 나눈다  # 날 때 다리 접기 배수 — 다리가 깃 속에 짧게 숨은 새(할시온)는 90° 접으면 배 깃이 늘어난다
# 겨눔 접기에서 아래팔 · 손을 몸 쪽으로 더 붙이는 정도(0 ~ 1) — 깃 부채가 넓은 메시(할시온 · 페리톤)는 다 접어도 첫째깃 끝이 옆으로 나와
# 정면 폭 비가 한도 1.6 을 넘었다(1.63 · 1.93). 손 방향의 바깥 몫을 안쪽으로 돌린다
FOLD_IN = float(opt("--fold-in", "0"))
FOLD_IN_ARM = float(opt("--fold-in-arm", "0"))
# 접은 손(첫째깃 부채)을 아래로 더 숙여 둘째깃 뒤 · 아래로 넣는 몫 — 늪새는 첫째깃 판의 어두운 아랫면이 접힌 날개 밑으로 드러나 「어두운 주머니」였다(메인 12-02)
HAND_TUCK = float(opt("--hand-tuck", "0"))
FOLD_ROLL = float(opt("--fold-roll", "0"))  # 접은 날개 위팔 축 굴림(도, × 접기 몫)  # 위팔도 몸 쪽으로(0 ~ 1) — 붙일수록 어깨 깃이 늘어난다(페리톤 1.0 에서 찢어짐 5 → 11)
DEATH_OPEN = float(opt("--death-open", "0"))  # 죽기 끝에 날개를 쉼 접기에서 푸는 몫 — 기본 0(겨눔 접기 중간 자세는 어깨 깃이 늘어나 페리톤 26 → 6 · 번개매 35 → 27 · 천둥새 18 → 8). 할시온만 0.3(18 → 9)
FOLD_MODE = opt("--fold", "aim")  # 5 판 2 차 기본 aim — 쉼 = 겨눔 접기 1.0(날개 굽이가 가슴 옆 어깨 높이 · 첫째깃 끝이 꽁지 위, 메인 12-02). turn 은 4 판까지 구운 세트 재현용  # turn = 월드 축 각도(기본 — 페리톤 반 접기에서 찢어짐 0) · aim = 마디마다 접은 방향 겨눔(날개를 든 메시도 몸 옆으로 다 접히나 편 날개 메시는 깃 판이 크게 늘어남)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
scene = bpy.context.scene
scene.render.fps, scene.render.fps_base = FPS, 1
arm = next(o for o in scene.objects if o.type == "ARMATURE")
meshes = [o for o in scene.objects if o.type == "MESH" and len(o.data.polygons) > 200]
for o in list(scene.objects):
    if o.type == "MESH" and o not in meshes:
        bpy.data.objects.remove(o, do_unlink=True)
mesh = max(meshes, key=lambda o: len(o.data.vertices))
for a in list(bpy.data.actions):
    bpy.data.actions.remove(a)
arm.animation_data_create()
arm.animation_data.action = None
prof = rig_legs.profile(arm)
if prof["kind"] != "bird":
    raise SystemExit(f"두 발 새 뼈대가 아님({prof['kind']}) — art/tools/blender_rig_bird.py 로 만든 뼈대를 쓴다")
LG = rig_legs.Legs(arm, prof)
if "--thigh-follow" in argv:  # 허벅지가 IK 돌림을 따르는 몫(rig_legs 새 기본 0.35 · 1 = 예전 — 허벅지 다 돎, 부척골 쉰 각도)
    for _L in LG.legs.values():
        _L["thigh_follow"] = float(opt("--thigh-follow", "0.35"))
pb = arm.pose.bones
ROOT = pb[prof["root"]]
ALL = [b.name for b in pb]
REST = rig_legs.mesh_points(mesh)
H = float(np.ptp(REST[:, 2]))
HIP = float(np.mean([L["hip0"].z for L in LG.legs.values()]) - REST[:, 2].min())
FOOTV, FOOT_LOW0 = rig_legs.foot_vertices(mesh, LG)
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
SIDES = (("L", 1), ("R", -1))
# 발 기준 땅 = 발 정점(부척골 · 발가락 무게 > 0.5)의 가장 낮은 점 — 발 볼 관절 높이로 내리면 그 아래 발가락 정점이 12 mm 팠다
DROP = (min(FOOT_LOW0.values()) - float(REST[:, 2].min())) if GROUND_FEET else 0.0
if GROUND_FEET:
    HIP -= DROP
print(f"[bird_actions] 키 {H:.2f} m · 엉덩이 {HIP:.2f} m · 날개 {list(prof['wings'])}" + (f" · 발 기준 땅(몸 {DROP * 100:.1f} cm 내림 · 꽁지 {TAIL_LIFT:.0f}° 듦)" if GROUND_FEET else ""))


def root_up(dz):
    R0 = (arm.matrix_world @ arm.data.bones[prof["root"]].matrix_local).to_3x3().normalized()
    ROOT.location = ROOT.location + R0.inverted() @ Vector((0, 0, dz))


# 날개 쉰 자세(편 날개) 마디 방향 · 길이 — 접기는 이 방향에서 「접은 방향」으로 겨눈다(메시가 날개를 든 각도와 상관없이)
WREST = {}
for _s, _sg in (("L", 1), ("R", -1)):
    if _s in prof["wings"]:
        _u, _f, _h = prof["wings"][_s]
        _P = [arm.matrix_world @ arm.data.bones[n].head_local for n in (_u, _f, _h)] + [arm.matrix_world @ arm.data.bones[_h].tail_local]  # 손 끝만 꼬리
        WREST[_s] = [(_P[i + 1] - _P[i]) for i in range(3)]


# 날개 면(5 판): 생물 3D 시트는 날개 앞 가장자리를 30° 들어(정면 · 뒤에서 깃 면이 보이게) 그린다 — 깃 면이 수평이 아니어도 접기 · 날갯짓이
# 그 면 기준이 되게, --wing-plane auto 면 쉰 자세 날개 정점(wing* 무게가 가장 큰)의 주성분 면 법선을 「위」(Z), 그 면 안의 앞뒤를 「Y」로 쓴다.
# 기본 flat = 월드 Z · Y(예전 — 4 판까지 구운 세트와 같은 결과).
WAX = {}
if opt("--wing-plane", "flat") == "auto":
    _gi = {g.index: g.name for g in mesh.vertex_groups}
    _M = np.array(mesh.matrix_world)
    for _s in ("L", "R"):
        _pts = [(_M[:3, :3] @ np.array(v.co) + _M[:3, 3]) for v in mesh.data.vertices
                if v.groups and (lambda n: n.startswith("wing") and n.endswith("." + _s))(_gi.get(max(v.groups, key=lambda e: e.weight).group, ""))]
        if len(_pts) > 10:
            _P = np.array(_pts)
            _n = np.linalg.svd(_P - _P.mean(0), full_matrices=False)[2][-1]
            _n = Vector(_n if _n[2] >= 0 else -_n).normalized()
            _q = Vector((0, 0, 1)).rotation_difference(_n)
            WAX[_s] = (_n, (_q @ Vector((0, 1, 0))).normalized())
            print(f"[bird_actions] 날개 {_s} 면 법선 {tuple(round(x, 2) for x in _n)} — 수평에서 {math.degrees(math.acos(min(1.0, _n.z))):.0f}°")


# 깃 부채(blender_feather_wing.py 깃 카드 — 깃마다 밑동 뼈, 로컬 Z = 날개 면 법선): 접기 몫만큼 깃을 제 밑동에서 날개 면 안으로만 돌려
# 부채를 닫는다(실제 새 — 깃은 휘지 않고 이웃 밑으로 미끄러져 겹침, 손목 각에 1 차 — Matloff 2020). 접힌 방향:
# 첫째깃 · 첫째 덮깃 = 손 축(손 끝 쪽), 둘째깃 · 둘째 덮깃 = 아래팔 축 반대(팔꿈치 쪽 — 접히면 뒤), 셋째깃 = 위팔 축(접히면 뒤)
FEATHER = {"L": [], "R": []}
# --lc-fan 몫(0 ~ 1): 작은덮깃(lca · lcb · lcc)도 부채 접기에 넣는다. 빼 두면(0 — 예전) 작은덮깃 판이 제 마디에 굳어, 날개를 등 위에 얹어 접을 때
# (쉰 접힘 12 차 — 면이 눕는다) 아래팔의 작은덮깃이 옆 · 뒤로 서서 몸 옆에 지느러미가 됐다(메인 12-03 「알통 · 지느러미」). 나는 동작(flap · glide)은
# --flight-fold 를 주면 예전대로(작은덮깃 안 접음) — 키가 안 바뀐다
LC_FAN = float(opt("--lc-fan", "0"))
# --lc-tuck "위팔,아래팔,손"(도): 접힐 때 작은덮깃을 제 마디 줄을 경첩 삼아 날개 아랫면 쪽으로 눕힌다(접기 몫만큼). 면 안에서 돌리는 --lc-fan 은
# 비늘 꼴 카드가 손가락처럼 벌어졌다 — 작은덮깃 판은 앞전에 붙은 넓은 띠(시위 35 cm)라, 날개를 등에 얹으면 아래팔 띠가 옆 · 뒤로 서서 지느러미가 된다.
# 눕히면 등에 얹은 날개 밑(몸 깃 속)으로 들어간다 — 실제 새도 접힌 날개 굽이는 어깨깃 · 가슴깃에 덮인다
LC_TUCK = ([float(x) for x in opt("--lc-tuck", "0,0,0").split(",")] + [0.0, 0.0, 0.0])[:3]
FEATHER_LC = {"L": [], "R": []}
_LC_ON = [1.0]
_FPAR = {"fp": ("hand", 1), "gcp": ("hand", 1), "mcp": ("hand", 1), "fs": ("fore", -1), "gcs": ("fore", -1), "mcs": ("fore", -1), "ft": ("upper", 1)}
FAN_KEEP = float(opt("--fan-keep", "0.06"))  # 다 접혀도 남기는 부채 몫(깃 끝이 한 줄로 겹치지 않게 조금 벌림)
for _b in arm.data.bones:
    _pre = _b.name.split(".")[0].rstrip("0123456789")
    if _pre in _FPAR and _b.name[-2:] in (".L", ".R"):
        _s = _b.name[-1]
        _M = arm.matrix_world.to_3x3() @ _b.matrix_local.to_3x3()
        _d, _n = (_M @ Vector((0, 1, 0))).normalized(), (_M @ Vector((0, 0, 1))).normalized()
        _seg, _sgn = _FPAR[_pre]
        _pb = arm.data.bones[f"wing_{_seg}.{_s}"]
        _t = (arm.matrix_world @ _pb.tail_local - arm.matrix_world @ _pb.head_local) * _sgn
        _t = (_t - _n * _t.dot(_n)).normalized()
        _beta = math.atan2(_n.dot(_d.cross(_t)), _d.dot(_t))
        _idx = int(_b.name.split(".")[0][len(_pre):] or 0)
        FEATHER[_s].append((_b.name, _beta, _pre, _idx))
    elif (LC_FAN > 0 or any(LC_TUCK)) and _pre in ("lca", "lcb", "lcc") and _b.name[-2:] in (".L", ".R") and _b.parent and _b.parent.name.startswith("wing_"):
        # 작은덮깃(세 줄 — 위팔 · 아래팔 · 손에 나뉘어 붙음): 제 마디의 큰덮깃 · 가운데덮깃과 같은 쪽으로 닫는다(아래팔 = 팔꿈치 쪽)
        _s = _b.name[-1]
        _M = arm.matrix_world.to_3x3() @ _b.matrix_local.to_3x3()
        _d, _n = (_M @ Vector((0, 1, 0))).normalized(), (_M @ Vector((0, 0, 1))).normalized()
        _seg = _b.parent.name.split(".")[0][5:]
        _pb = _b.parent
        _t = (arm.matrix_world @ _pb.tail_local - arm.matrix_world @ _pb.head_local) * (-1 if _seg == "fore" else 1)
        _t = (_t - _n * _t.dot(_n)).normalized()
        # 눕히는 경첩 = 제 마디 줄(깃 밑동을 지나는 평행선). 깃 끝이 날개 아랫면 쪽(−법선)으로 가는 방향을 +로
        _ax = _M.inverted() @ (arm.matrix_world @ _pb.tail_local - arm.matrix_world @ _pb.head_local).normalized()
        _sg = -1.0 if (_M @ _ax).cross(_d).dot(_n) > 0 else 1.0
        FEATHER_LC[_s].append((_b.name, math.atan2(_n.dot(_d.cross(_t)), _d.dot(_t)), _seg, _ax.normalized(), _sg))
if FEATHER["L"]:
    print(f"[bird_actions] 깃 부채 뼈 L {len(FEATHER['L'])} · R {len(FEATHER['R'])}")
    if FEATHER_LC["L"]:
        print(f"[bird_actions] 작은덮깃 부채 뼈 L {len(FEATHER_LC['L'])} · R {len(FEATHER_LC['R'])} · 몫 {LC_FAN} · 닫는 각(L, 도) "
              + " ".join(f"{n.split('.')[0]}:{math.degrees(b_):+.0f}" for n, b_, *_ in FEATHER_LC["L"]) + f" · 눕힘 {LC_TUCK}")
        print("[bird_actions] 둘째깃 · 덮깃 닫는 각(L, 도) " + " ".join(f"{n.split('.')[0]}:{math.degrees(b_):+.0f}" for n, b_, p_, _ in FEATHER["L"] if p_ in ("fs", "mcs", "ft", "fp")))
    # 접는 축 = 깃 카드 면 법선(생성기가 지우기 전 날개 전체로 잰 면). 남은 앞 띠 정점만으로 잰 면은 몇 도 어긋나,
    # 손을 아래팔 위로 165° 포갤 때 손 면이 기울어 첫째깃이 둘째깃 · 셋째깃을 뚫었다(41 ~ 91 쌍)
    for _s in ("L", "R"):
        _b = arm.data.bones[FEATHER[_s][0][0]]
        _n = (arm.matrix_world.to_3x3() @ _b.matrix_local.to_3x3() @ Vector((0, 0, 1))).normalized()
        if _n.z < 0:
            _n = -_n
        _q = Vector((0, 0, 1)).rotation_difference(_n)
        WAX[_s] = (_n, (_q @ Vector((0, 1, 0))).normalized())
        print(f"[bird_actions] 날개 {_s} 접는 축 = 깃 면 법선 {tuple(round(x, 2) for x in _n)}")


def feathers(s, fold):
    """깃 부채 닫기: 깃마다 로컬 Z(날개 면 법선) 둘레로 β × 접기 몫 × (1 − 남김). 바깥 깃일수록 남김을 조금 더(끝이 부채 꼴로 조금 벌어짐)."""
    for nm, beta, pre, idx in FEATHER[s]:
        keep = FAN_KEEP * (1 + 0.15 * idx)
        pb[nm].rotation_mode = "QUATERNION"
        pb[nm].rotation_quaternion = Quaternion((0, 0, 1), beta * fold * (1 - keep))
    _lc_pose(s, fold * _LC_ON[0], fold * _LC_ON[0], fold * _LC_ON[0])


def _lc_pose(s, fu, ff, fh):
    """작은덮깃: 면 안 부채 닫기(--lc-fan) 뒤에 제 마디 줄 둘레로 눕히기(--lc-tuck) — 마디마다 접힌 몫(위팔 · 아래팔 · 손)."""
    for nm, beta, seg, ax, sg in FEATHER_LC[s]:
        f = fh if seg == "hand" else (ff if seg == "fore" else fu)
        tk = LC_TUCK[("upper", "fore", "hand").index(seg)]
        pb[nm].rotation_mode = "QUATERNION"
        pb[nm].rotation_quaternion = Quaternion(ax, math.radians(sg * tk * f)) @ Quaternion((0, 0, 1), beta * f * (1 - FAN_KEEP) * LC_FAN)


def wz(s):
    return WAX[s][0] if s in WAX else Z


def wy(s):
    return WAX[s][1] if s in WAX else Y


def _fold_dirs(sg):
    """접은 날개 마디 방향(몸 기준 — 앞 · 옆 · 위): 위팔 뒤 · 아래로 몸 옆, 아래팔 앞으로(위팔 위에 겹침), 손 뒤로(첫째깃이 등 · 꼬리 쪽)."""
    fwd, side, up = LG.body_axes()
    out = side * sg
    d1 = (-fwd * 0.80 + out * (0.15 - 0.15 * FOLD_IN_ARM) - up * 0.55).normalized()
    d2 = (fwd * 0.95 + out * (0.10 - 0.15 * FOLD_IN) + up * 0.15).normalized()
    d3 = (-fwd * 1.00 + out * (0.06 - 0.30 * FOLD_IN) - up * (0.20 + HAND_TUCK)).normalized()
    return d1, d2, d3


TIP_SIDE = float(opt("--tip-side", "0.07"))  # 끝을 겨누는 자리: 꽁지 가운데에서 옆으로(m) — 지붕처럼 얹은 접힘(내림 30)은 0.07 이면 두 날개가 엉덩이 위에서 X 로 깊게 엇갈린다
TIP_AIM = float(opt("--tip-aim", "0"))  # 다 접힘에서 첫째깃 끝을 꽁지 위로 모으는 손 돌림 한도(도, 0 = 끔)


# --rest-joints "손목;팔꿈치;끝"(cm — 어깨 관절에서 몸 기준 밖 · 머리 쪽 · 등 쪽): 다 접힌 쉰 자세를 관절 자리로 놓는다(깃 날개 · 나는 동작은 빼고).
# 내림 · 굴림 · 끝 겨눔 값으로는 「손목은 어깨 곁 등 높이 · 팔꿈치는 옆구리 · 끝은 꽁지 뿌리」를 한꺼번에 못 맞췄다(쉰 접힘 12 차 — 손목을 맞추면
# 날개 면이 등에 누워 아래팔 깃이 옆으로 섰다). 팔 세모(어깨 · 팔꿈치 · 손목)는 면 안 접기 그대로 통째로 돌려 놓고, 손은 손목에서 끝 과녁으로 꺾는다.
# --rest-rolls "위팔,아래팔,손"(도): 그 뒤 마디마다 제 뼈 줄 둘레로 굴려 깃 면을 몸에 눕힌다(관절 자리는 그대로 — 아래 마디는 되돌린다).
REST_JOINTS = [[float(x) for x in p.split(",")] for p in opt("--rest-joints", "").split(";") if p.strip()]
REST_ROLLS = ([float(x) for x in opt("--rest-rolls", "0,0,0").split(",")] + [0.0, 0.0, 0.0])[:3]
REST_INPLANE = "--rest-inplane" in argv  # 손을 끝 과녁으로 면 밖으로 꺾지 않는다(면 안 각만 맞춤) — 깃 카드가 서로 안 뚫는 쪽 끝을 볼 때
_RJ = {}


def _rest_joints_pose(s, sg, az):
    up_b, fore, hand = prof["wings"][s]
    mw = arm.matrix_world
    sang = lambda u_, v_, ax_: math.degrees(math.atan2(ax_.dot(u_.cross(v_)), u_.dot(v_)))

    def shape(e, w):
        for n in (up_b, fore, hand):
            pb[n].rotation_quaternion = Quaternion()
        LG.turn(fore, az, -sg * e)
        LG.turn(hand, az, sg * w)
        feathers(s, 1.0)
        LG.update()
        return mw @ pb[up_b].head, mw @ pb[fore].head, mw @ pb[hand].head, _wing_tip(s)
    S = mw @ pb[up_b].head
    b, dv = _wfs_axes()
    tw = lambda v: S + (X * (sg * v[0]) + b * v[1] + dv * v[2]) * 0.01
    Wt, Et, Tt = (tw(v) for v in REST_JOINTS[:3])
    n2 = ((Et - S).cross(Wt - Et)).normalized()  # 팔 세모(어깨 · 팔꿈치 · 손목) 법선 — 지금 세모의 같은 식 법선(n1)을 여기에 맞춘다
    first = s not in _RJ
    if s not in _RJ:
        lo, hi = 0.0, 179.0
        for _ in range(18):  # 팔꿈치: 어깨 ↔ 손목 거리
            e = (lo + hi) / 2
            S_, E_, W_, T_ = shape(e, 0.0)
            lo, hi = (e, hi) if (W_ - S_).length > (Wt - S).length else (lo, e)
        ht = Tt - Wt
        ht = ht - n2 * ht.dot(n2)
        want = sang(S - Wt, ht, n2)  # 손목에서 어깨 쪽 → 끝 쪽(면 안)
        best = None
        for ws in ([x * 5.0 for x in range(0, 64)], None):  # 거칠게 훑고 그 둘레를 잘게
            for w in (ws if ws else [best[1] + x * 0.25 for x in range(-20, 21)]):
                S_, E_, W_, T_ = shape(e, w)
                d = abs((sang(S_ - W_, T_ - W_, (E_ - S_).cross(W_ - E_).normalized()) - want + 180) % 360 - 180)
                if best is None or d < best[0]:
                    best = (d, w)
        _RJ[s] = (e, best[1])
        print(f"[bird_actions] rest-joints {s}: 팔꿈치 접기 {e:.1f}° · 손 접기 {best[1]:.1f}°(면 안 각 차 {best[0]:.1f}°) · 손목 거리 {(Wt - S).length * 100:.1f} cm")
    e, w = _RJ[s]
    S_, E_, W_, T_ = shape(e, w)
    w1 = (W_ - S_).normalized()
    n1 = (E_ - S_).cross(W_ - E_).normalized()
    w2 = (Wt - S).normalized()
    m2 = (n2 - w2 * n2.dot(w2)).normalized()
    q = (Matrix((w2, m2, w2.cross(m2))).transposed() @ Matrix((w1, n1, w1.cross(n1)))).to_quaternion()
    ax, ang = q.to_axis_angle()
    if abs(ang) > 1e-6:
        LG.turn(up_b, ax, math.degrees(ang))
    LG.update()
    W_ = mw @ pb[hand].head
    a_, b_ = _wing_tip(s) - W_, Tt - W_
    if a_.cross(b_).length > 1e-9 and not REST_INPLANE:
        LG.turn(hand, a_.cross(b_).normalized(), math.degrees(a_.angle(b_)))  # 손을 끝 과녁으로(면 밖 꺾임 포함 — 가장 짧은 돌림)
    ru, rf, rh = REST_ROLLS
    LG.update()
    S_, E_, W_ = mw @ pb[up_b].head, mw @ pb[fore].head, mw @ pb[hand].head
    if abs(ru) > 1e-6:
        LG.turn(up_b, (E_ - S_).normalized(), sg * ru)
        LG.turn(fore, (E_ - S_).normalized(), -sg * ru)
    if abs(rf) > 1e-6:
        LG.turn(fore, (W_ - E_).normalized(), sg * rf)
        LG.turn(hand, (W_ - E_).normalized(), -sg * rf)
    if abs(rh) > 1e-6:
        LG.update()
        LG.turn(hand, (_wing_tip(s) - W_).normalized(), sg * rh)
    if s == "L" and first:
        LG.update()
        rh_ = lambda v: f"{(v - S).x * 100:+.0f} {(v - S).dot(b) * 100:+.0f} {(v - S).dot(dv) * 100:+.0f}"
        print(f"[bird_actions] rest-joints L(밖 · 머리 · 등 cm): 손목 {rh_(mw @ pb[hand].head)} · 팔꿈치 {rh_(mw @ pb[fore].head)} · 끝 {rh_(_wing_tip(s))}")


def _tip_aim(s, sg, up_b, hand, w):
    """다 접힌 깃 날개: 첫째깃 끝 가운데를 꽁지 위(꽁지 60 % 자리, 가운데에서 7 cm · 등 쪽 6 cm)로 겨눠 손을 돌림(한도 TIP_AIM °).
    v9 는 끝이 발 바깥에서 땅까지 수직으로 드리우고 위에서 보면 꽁지 뒤로 벌어졌다(메인 v10 검토 5)."""
    LG.update()
    tips = []
    for nm, beta, pre, idx in FEATHER[s]:
        if pre != "fp":
            continue
        M = arm.matrix_world @ pb[nm].matrix
        tips.append(M.translation + (M.to_3x3() @ Vector((0, 1, 0))).normalized() * 4.0 * pb[nm].length)
    if not tips or not prof["tail"]:
        return
    tip = sum(tips, Vector()) / len(tips)
    t0 = LG.world_head(prof["tail"][0])
    t1 = arm.matrix_world @ pb[prof["tail"][-1]].tail
    fwd, side, up_ = LG.body_axes()
    target = t0.lerp(t1, 0.6) + side * sg * TIP_SIDE - fwd * 0.06
    wr = LG.world_head(up_b)  # 접힌 날개를 통째로(어깨에서) — 손만 면 밖으로 돌리면 손 덮깃 × 둘째깃이 뚫었다(141 쌍)
    a_, b_ = (tip - wr), (target - wr)
    if a_.length < 1e-6 or b_.length < 1e-6:
        return
    # 몸 긴 축(뿌리 위) 둘레로만 — 끝을 몸 뒤 가운데로 돌림. 일반 축(가장 짧은 돌림)은 날개를 들어 몸 뒤로 수평 널빤지가 됐다(v10 옆 네모)
    ax = up_.normalized()
    ap, bp = a_ - ax * a_.dot(ax), b_ - ax * b_.dot(ax)
    if ap.length < 1e-6 or bp.length < 1e-6:
        return
    ang = math.degrees(math.atan2(ax.dot(ap.cross(bp)), ap.dot(bp)))
    LG.turn(up_b, ax, max(-TIP_AIM, min(TIP_AIM, ang)) * w)


HINGE_DEG = float(opt("--hinge-deg", "50"))  # 펴기 첫 단계: 접힌 날개를 어깨 ↔ 첫째깃 끝 축 둘레로 돌려 손목만 들어 올림(끝은 꽁지 곁에 남음)
TIPCHK = {}  # 동작 → [검사한 프레임, 끝이 손목보다 몸 축에서 먼 프레임]
CUR_ACT = [""]


def _fp_tip(s):
    tips = []
    for nm, beta, pre, idx in FEATHER[s]:
        if pre != "fp":
            continue
        M = arm.matrix_world @ pb[nm].matrix
        tips.append(M.translation + (M.to_3x3() @ Vector((0, 1, 0))).normalized() * 4.0 * pb[nm].length)
    return sum(tips, Vector()) / len(tips) if tips else None


_FPFAR = {}


def _wing_tip(s):
    """날개 끝 = 손목에서 가장 먼 첫째깃 끝(영상에서 찍은 날개 끝과 같은 뜻) — _fp_tip(첫째깃 끝 평균)은 손목에서 0.5 m 남짓이라
    영상 길을 따라가면 끝이 손목 곁에 머물러 어깨 → 끝 각이 손목 방향에 끌려갔다(10 차)."""
    W = arm.matrix_world @ pb[prof["wings"][s][2]].head
    if not _FPFAR:
        # 첫째깃 카드마다 쉰 자세에서 손목에서 가장 먼 정점을 뼈 자리 공간으로 적어 둠(깃 뼈는 8 cm, 카드는 1 m 남짓)
        mi = mesh.matrix_world
        ai = arm.matrix_world.inverted()
        gi = {g.name: g.index for g in mesh.vertex_groups}
        for sd in ("L", "R"):
            Wr = arm.data.bones[prof["wings"][sd][2]].head_local
            for nm, beta, pre, idx in FEATHER.get(sd, []):
                if pre != "fp" or nm not in gi:
                    continue
                g = gi[nm]
                far, dmax = None, -1.0
                for v in mesh.data.vertices:
                    for e in v.groups:
                        if e.group == g and e.weight > 0.5:
                            c = ai @ (mi @ v.co)
                            d = (c - Wr).length
                            if d > dmax:
                                far, dmax = c, d
                if far is not None:
                    _FPFAR[nm] = arm.data.bones[nm].matrix_local.inverted() @ far
    best = None
    for nm, beta, pre, idx in FEATHER[s]:
        if pre != "fp":
            continue
        if nm in _FPFAR:
            t = arm.matrix_world @ (pb[nm].matrix @ _FPFAR[nm])
        else:
            M = arm.matrix_world @ pb[nm].matrix
            t = M.translation + (M.to_3x3() @ Vector((0, 1, 0))).normalized() * 4.0 * pb[nm].length
        if best is None or (t - W).length > (best - W).length:
            best = t
    return best


def _hinge(s, sg, up_b, hand, h):
    """흰머리수리 이륙 영상(VcwEVn8SJCk 3 ~ 9 s): 펴기 첫 단계에 손목이 위 · 밖으로 먼저 뜨고, 접힌 날개는 손목에 망토처럼 걸려 끝이 꽁지 곁에 남는다.
    → 어깨 ↔ 첫째깃 끝 축 둘레로 위팔을 돌림(끝은 제자리, 손목이 오름). 몸 긴 축 둘레로 먼저 돌리면(내림 풀기) 끝이 문처럼 옆으로 열렸다(f2 · f34 — 메인)."""
    LG.update()
    # 축 = 어깨 ↔ 접힌 날개의 가장 낮은 깃 끝(둘째 · 셋째 · 첫째깃 중) — 어깨 ↔ 첫째깃 끝 축으로 돌리면 그 축 반대쪽(긴 둘째 · 셋째깃)이
    # 내려가 땅을 30 cm 팠다(선 날갯짓 · 접기 차례 f2 ~ f4 — 바늘이 발 아래로). 가장 낮은 점을 축에 두면 나머지가 모두 오른다
    low = None
    for nm, beta, pre, idx in FEATHER[s]:
        if pre not in ("fp", "fs", "ft"):
            continue
        M = arm.matrix_world @ pb[nm].matrix
        p_ = M.translation + (M.to_3x3() @ Vector((0, 1, 0))).normalized() * 4.0 * pb[nm].length
        if low is None or p_.z < low.z:
            low = p_
    tip = low if low is not None else _fp_tip(s)
    if tip is None:
        return
    sh = LG.world_head(up_b)
    ax = (tip - sh)
    if ax.length < 1e-6:
        return
    ax.normalize()
    wr = LG.world_head(hand) - sh
    sgn = 1.0 if ax.cross(wr).z > 0 else -1.0  # 손목이 위로 가는 쪽
    LG.turn(up_b, ax, sgn * HINGE_DEG * h)


def _tip_check(s, hand):
    """접힘 몫이 큰 프레임(> 0.7): 첫째깃 끝 가운데가 손목보다 몸 긴 축(spine.001 ↔ chest)에서 멀면 센다(끝이 몸에서 먼저 떨어짐 — 메인 검사)."""
    LG.update()
    tip = _fp_tip(s)
    if tip is None or "chest" not in pb or "spine.001" not in pb:
        return
    a_, b_ = LG.world_head("spine.001"), LG.world_head("chest")
    ax = (b_ - a_).normalized()

    def dist(p_):
        q = p_ - a_
        return (q - ax * q.dot(ax)).length
    c = TIPCHK.setdefault(CUR_ACT[0], [0, 0, 0.0])
    c[0] += 1
    over = dist(tip) - dist(LG.world_head(hand))
    if over > 0.02:
        c[1] += 1
        c[2] = max(c[2], over)


def wings(fold=0.0, up=0.0, sweep=0.0, lag=0.0, mode=None, plane=None, drop=None, hinge=0.0, raise_=0.0, swing=0.0, cfold=None, hang=0.0, pitch=0.0, elb=0.0, twist=0.0):
    """fold 0 ~ 1: 팔꿈치 · 손목 함께 접기(편 쉰 자세 방향 → 접은 방향을 마디마다 겨눔 — 날개를 든 메시도 몸 옆으로 접힌다)
    · up: 위팔을 위로(도, + 위) · sweep: 뒤로 젖힘(도) · lag: 손이 늦게 따라옴(도 — 올릴 때 손목이 먼저 접혀 내려가 있음)."""
    # 몸이 먼저 기운 동작(날기 — flight_body 가 뿌리를 40° 숙임)에서는 쉰 자세 월드 축이 날개 면 법선이 아니게 되어 아래팔이 면 밖으로 돌았다
    # (깃 날개 — 둘째깃 × 셋째깃 뚫음 39 쌍) → 축을 지금 몸 돌림만큼 돌려 쓴다
    LG.update()
    QB = LG._body_q()
    for s, sg in SIDES:
        if s not in prof["wings"]:
            continue
        up_b, fore, hand = prof["wings"][s]
        fp_, fd_ = 0.0, 0.0
        QW = QB
        _par = arm.data.bones[up_b].parent
        if FEATHER[s] and _par is not None:
            # 깃 날개: 축을 날개 부모 뼈(가슴) 돌림으로 — 가만히의 등 숨쉬기(0.8°)만으로도 손을 165° 포갤 때 면이 1 cm 넘게 기울어 덮깃 × 둘째깃이 뚫었다(4 쌍)
            _R = (arm.matrix_world @ pb[_par.name].matrix).to_3x3().normalized()
            _R0 = (arm.matrix_world @ _par.matrix_local).to_3x3().normalized()
            QW = (_R @ _R0.inverted()).to_quaternion()
        az, ay = (QW @ wz(s)).normalized(), (QW @ wy(s)).normalized()
        rj = bool(REST_JOINTS and FEATHER[s] and _LC_ON[0] > 0 and fold >= 0.999 and plane is None and drop is None and (mode or FOLD_MODE) == "turn"
                  and not (raise_ or hang or elb))
        if rj:
            _rest_joints_pose(s, sg, az)
            fp_ = fd_ = 1.0
        elif (fold > 1e-4 or (plane or 0) > 1e-4 or (drop or 0) > 1e-4) and (mode or FOLD_MODE) == "turn":
            # 날개 면 안 Z 접힘(위팔 · 아래팔 · 손을 모두 날개 면 법선 둘레로) 뒤에 위팔을 앞뒤 축 둘레로 내려 접힌 날개를 통째로 옆구리에 붙임 —
            # 내림을 먼저 하면 아래팔 · 손이 기울어진 면 밖으로 돌아 깃 층이 엇갈려 뚫었다(깃 날개 시범 — 둘째깃 × 셋째깃 75 ~ 99 쌍)
            # 깃 날개 차례(메인 검토 6 — 62 · 79 % 에서 첫째깃이 손가락처럼 벌어지고 발목까지 바늘로 내려왔다): 실제 맹금은 손목을 먼저 굽혀
            # 부채를 닫고(Matloff — 깃은 손목 각에 1 차), 다 모인 날개를 그다음 옆구리로 내린다 → 면 안 접기 · 부채는 앞당기고 내림은 늦춤
            fp_, fd_ = fold, fold
            if FEATHER[s] and FOLD_STAGGER:
                fp_ = min(1.0, fold * 1.35)
                fd_ = fold ** 1.8
            if plane is not None:  # 펴기 · 접기 차례(open_pose)가 마디 몫을 따로 줌
                fp_ = plane
            if drop is not None:
                fd_ = drop
            LG.turn(up_b, az, sg * (FOLD_ANG[0] * fp_ - raise_))
            LG.turn(fore, az, -sg * (FOLD_ANG[1] * fp_ - elb))
            LG.turn(hand, az, sg * (FOLD_ANG[2] * fp_ + raise_ + hang - elb))
            # elb: 팔꿈치만 면 안에서 엶(손은 그만큼 되돌림) — 이 메시는 어깨 관절이 몸 깊이 있어 위팔이 1 m 넘게 길다. 손목을 들려고 위팔을
            # 돌리면 팔꿈치가 손목 위로 가시처럼 솟았다(4 차 시험) — 실제 새는 팔꿈치가 손목 아래 · 뒤에 남고 아래팔이 손목을 올린다
            # hang: 손을 면 안에서 더 돌려 접힌 손(첫째깃)이 손목에 매달려 아래로 — 영상(앞 88Z 1 ~ 3 s · 옆 GCb 9.5 ~ 10.8 s)은 손목만 오르고
            # 접힌 끝은 꽁지 곁 아래에 남는다. raise_ 만큼만 되돌리면 손이 처음 방향(뒤 수평)을 지켜 높은 손목에서 등 뒤로 수평이 됐다(메인 3 차)
            # raise_: 접힌 날개에서 손목을 머리 쪽으로 — 위팔을 날개 면 안에서 앞 · 위로 돌리고 손은 그만큼 되돌려 접힌 채 아래로 늘어지게
            # (흰머리수리 이륙 4.5 ~ 6.5 s). 면 밖 올림(up — 앞뒤 축)으로 들면 접힌 날개가 옆으로 문처럼 열렸다
            LG.turn(up_b, ay, sg * (15.0 + FOLD_DROP) * fd_)  # 위팔을 몸 옆으로 내림 — 들린 V 날개 메시는 쉰 든 각만큼 더(5 판 2 차)
        elif fold > 1e-4:
            chain = (up_b, fore, hand)
            for i, (n, r, d) in enumerate(zip(chain, WREST[s], _fold_dirs(sg))):
                a = r.normalized()
                w = (a * (1 - fold) + d * fold)
                if w.length < 1e-6:
                    w = d
                LG.update()
                end = LG.world_head(chain[i + 1]) if i < 2 else arm.matrix_world @ pb[n].tail  # 마디 끝 = 다음 관절(glTF 꼬리는 어림)
                LG.aim(n, LG.world_head(n) + w.normalized() * r.length, end=end)
        if REST_OUT and FEATHER[s] and fd_ > 1e-4 and not rj:
            # 접힌 날개를 어깨 앞뒤 축 둘레로 몸 밖으로(맹금 팔 비율 — 위팔이 짧아져 접힌 날개가 몸 깃 속으로 12 ~ 14 % 묻혔다)
            LG.turn(up_b, ay, sg * REST_OUT * fd_)
        if FOLD_ROLL and (fd_ if FEATHER[s] else fold) > 1e-4 and not rj:
            # 접은 날개를 위팔 축 둘레로 굴려 세로 깃 부채를 몸 옆에 눕힘(페리톤 — 접힌 날개 깃이 등 위로 가시처럼 섰다, 메인 12-02)
            LG.update()
            ax = (LG.world_head(fore) - LG.world_head(up_b)).normalized()
            LG.turn(up_b, ax, sg * FOLD_ROLL * (fd_ if FEATHER[s] else fold))  # 깃 날개: 내림 몫만큼(옆구리에 붙을 때 지붕처럼 눕힘)
        if FEATHER[s]:
            # 부채는 관절 각에 묶음(Matloff — 손목 각에 1 차): 면 안 접기 몫과 같게. v9 는 부채만 1.6 배 먼저 닫아 팔을 편 채 깃이 모인
            # 「먼지떨이」 자세가 나왔다(선 날갯짓 · 접힘 62 % — 메인 v10 검토 1). 실제 새는 팔을 펴면 부채가 저절로 펴진다
            feathers(s, fp_)  # 부채 = 면 안 접기 몫(관절 각)
            if TIP_AIM and fd_ > 0.5 and not rj:
                _tip_aim(s, sg, up_b, hand, (fd_ - 0.5) / 0.5)
            if hinge > 1e-4:
                _hinge(s, sg, up_b, hand, hinge)
            if abs(swing) > 1e-4:
                # 접힌(또는 반쯤 접힌) 날개를 어깨에서 몸 위 축 둘레로 통째 돌려 날개 면이 앞을 보게 — 영상 6.5 ~ 7.5 s(면이 앞을 봄).
                # 통째 돌림이라 깃 층이 그대로(뚫음 없음) — 그 다음의 면 안 펴기가 손을 옆 · 아래로 보내 어깨 위 아치가 된다
                _fw, _sd, _upv = LG.body_axes()
                LG.turn(up_b, _upv, sg * swing)
        if sweep:
            LG.turn(up_b, az, sg * sweep)
        if up:
            LG.turn(up_b, ay, -sg * up)
        if pitch:  # 위팔을 몸 옆축 둘레로(+ = 팔꿈치가 위 · 앞으로) — 4 차 열쇠 찾기용
            _fw2, _sd2, _up2 = LG.body_axes()
            LG.turn(up_b, _sd2, pitch)
        if twist:  # 든 날개를 위팔 긴 축(어깨 → 팔꿈치) 둘레로 통째 돌림 — 면이 앞을 보게(10 차 손질 2: 3/4 에서 먼 날개가 가시로 섬)
            LG.update()
            _ax = (LG.world_head(fore) - LG.world_head(up_b)).normalized()
            LG.turn(up_b, _ax, sg * twist)
        if lag and not FEATHER[s]:  # 깃 날개는 손을 면 밖으로 늦추지 않음 — 손목을 건너 덮은 덮깃끼리 뚫었다(날갯짓 · 선 날갯짓 6 ~ 8 쌍)
            LG.turn(hand, ay, sg * lag)
        if cfold is not None and FEATHER[s]:
            # 아치(영상 7.5 s): 높이 든 편 날개(C)의 면 안에서 Z 로 접음 — 위팔 · 아래팔 · 손을 지금 깃 면 법선(깃 뼈 로컬 Z) 둘레로만.
            # 셋이 한 면에 있어 깃 층이 그대로(뚫음 없음): 아래팔을 위 · 안으로 접어 손목이 머리 위, 손을 아래 · 밖으로 접어 어깨 위 아치
            LG.update()
            _M = (arm.matrix_world @ pb[FEATHER[s][0][0]].matrix).to_3x3()
            _nc = (_M @ Vector((0, 0, 1))).normalized()
            LG.turn(up_b, _nc, sg * cfold[0])
            LG.turn(fore, _nc, -sg * cfold[1])
            LG.turn(hand, _nc, sg * cfold[2])
            feathers(s, cfold[3])
        if FEATHER[s] and max(fp_, fd_) > 0.7:
            _tip_check(s, hand)


def toe0(L):
    return L["toe0"] - Vector((0, 0, DROP))


def base_pose(ground=True):
    """발 기준 땅: 몸을 DROP 만큼 내리고 꽁지를 든다(동작 처음에). 날기(ground=False)는 내리지 않는다 — 쉰 자세 기준으로 떠 있다."""
    if DROP and ground:
        root_up(-DROP)
    if LEAN:
        LG.turn(prof["root"], X, LEAN)
    if TAIL_LIFT and prof["tail"]:
        LG.turn(prof["tail"][0], X, TAIL_LIFT)  # 꽁지 밑동에서 한 번에 — 꽁지 부채(tail_fan)는 밑동 자식이라 나눠 돌리면 반만 들렸다
    if TAIL_BEND and prof["tail"]:
        for n in [b.name for b in arm.data.bones[prof["tail"][0]].children]:  # 밑동 자식(다음 마디 · 꽁지 부채)을 같이 — 따로 돌리면 부채와 갈라진다
            LG.turn(n, X, TAIL_BEND)


def legs_planted(lift=0.0):
    for leg, L in LG.legs.items():
        LG.plant(leg, toe0(L) + Vector((0, 0, lift)))


def legs_tucked(a=1.0):
    for leg in LG.legs:
        LG.flex(leg, "up", -35.0 * a)    # 허벅지 앞으로(몸 밑)
        LG.flex(leg, "mid", 40.0 * a)    # 무릎 굽힘(정강이 뒤로)
        LG.flex(leg, "ank", 90.0 * a)    # 발목 굽힘(부척골 앞 · 위로 — 몸에 붙임)
        LG.flex(leg, "toe", 40.0 * a)


def legs_trailed(a=1.0):
    """날 때 다리를 뒤로 뻗어 끈다(맹금 · 왜가리 · 섭금 — Shepard & Meyers SICB, Townsend 1909): 허벅지 뒤로, 무릎 · 발목 펴서
    부척골이 꽁지 밑으로, 발가락은 오므림."""
    for leg in LG.legs:
        LG.flex(leg, "up", 40.0 * a)     # 허벅지 뒤로
        LG.flex(leg, "mid", 10.0 * a)
        LG.flex(leg, "ank", -25.0 * a)   # 발목 펴기(부척골을 뒤로 잇기)
        LG.flex(leg, "toe", 45.0 * a)


def flight_legs(a=1.0):
    (legs_trailed if FLIGHT_LEGS == "trail" else legs_tucked)(a)


def neck(pitch=0.0, yaw=0.0):
    for n in prof["head"]:
        if pitch:
            LG.turn(n, X, pitch / len(prof["head"]))
        if yaw:
            LG.turn(n, Z, yaw / len(prof["head"]))


TAIL_KIDS = [b.name for b in arm.data.bones[prof["tail"][0]].children] if prof["tail"] else []


def tail(pitch=0.0, yaw=0.0):
    """꽁지: 밑동에 절반, 밑동 자식(다음 마디 · 꽁지 부채)에 절반 — 다음 마디만 돌리면 같은 밑동에 붙은 꽁지 부채와 갈라져 찢어졌다
    (번개매 · 천둥새 tail_fan 찢어짐, 4 판 새 메시)."""
    if not prof["tail"]:
        return
    for axis, deg in ((X, pitch), (Z, yaw)):
        if deg:
            LG.turn(prof["tail"][0], axis, deg / 2)
            for n in TAIL_KIDS:
                LG.turn(n, axis, deg / 2)


def idle(t):
    base_pose()
    s = math.sin(2 * math.pi * t)
    for n in prof["spine"]:
        LG.turn(n, X, 0.8 * s / len(prof["spine"]))
    neck(pitch=-2.0 * s, yaw=25.0 * math.sin(2 * math.pi * t) * math.sin(math.pi * t))
    tail(pitch=-3.0 * max(0.0, math.sin(4 * math.pi * t)))
    wings(fold=REST_FOLD, up=1.0 * s)
    root_up(0.003 * H * s)
    legs_planted()


PLAN = {}


def walk(t):
    base_pose()
    g = PLAN["walk2"]
    root_up(-0.012 * HIP * (1 + math.cos(4 * math.pi * t)) / 2 - (g["drop"] - 0.006) * HIP)
    # 머리 까딱: 디딤마다 앞으로 내밀었다(0 ~ 0.3) 제자리에 멈춤 — 목 뼈를 숙여 내밀기(돌림만)
    b = (2 * t) % 1.0
    push = math.sin(math.pi * min(1.0, b / 0.35)) if b < 0.35 else 0.0
    neck(pitch=8.0 * push)
    tail(yaw=4.0 * math.sin(2 * math.pi * t))
    wings(fold=REST_FOLD)
    for leg, (target, fp, tp, sw, z) in rig_legs.gait_targets(LG, g, t, HIP, H).items():
        target = target - Vector((0, 0, DROP))
        if sw:
            rig_legs.plant_clear(LG, leg, target, fp, tp, z, mesh, FOOTV[leg], FOOT_LOW0[leg])
        else:
            LG.plant(leg, target, foot_pitch=fp, toe_pitch=tp)


HOP = {}


def hop(t):
    """두 발 깡충(앉아 쉬는 새의 땅 이동): 디딤 0 ~ 0.45(웅크렸다 밂) · 공중 0.45 ~ 0.9(몸 포물선 · 발 앞으로 · 조금 접음) · 내려앉음.
    디딘 발은 땅 속도로 곧게 뒤로(제자리 이동) — 한 깡충 = 땅 속도 × 주기."""
    base_pose()
    g = HOP
    st = g["stance"]
    c0, c1 = 0.45, 0.9
    if t < c0:
        s_ = t / c0
        dy = -st / 2 + st * s_  # 디딘 발 +Y(뒤)로
        lift = 0.0
        crouch = math.sin(math.pi * s_)
    elif t < c1:
        s_ = (t - c0) / (c1 - c0)
        dy = st / 2 - st * rig_legs.smoothstep(s_)
        lift = g["lift"] * math.sin(math.pi * s_)
        crouch = 0.0
    else:
        dy, lift, crouch = -st / 2, 0.0, 0.0
    air = math.sin(math.pi * (t - c0) / (c1 - c0)) if c0 <= t < c1 else 0.0
    root_up(-0.10 * HIP * crouch + g["height"] * air)
    neck(pitch=-5.0 * crouch + 3.0 * air)
    tail(pitch=6.0 * air)
    wings(fold=REST_FOLD * (1 - 0.3 * air), up=6.0 * air)
    for leg, L in LG.legs.items():
        LG.plant(leg, toe0(L) + Vector((0, dy, lift)))


FLIGHT_PITCH = float(opt("--flight-pitch", "0"))  # 날 때 몸을 앞으로 숙이는 각(도) — 선 몸 축(맹금 50 ~ 70°)에서 날 때 0 ~ 15° 로(5 판, 새 메시부터)


def flight_body():
    if FLIGHT_PITCH:
        LG.turn(prof["root"], X, FLIGHT_PITCH)


def flap(t):
    base_pose(ground=False)
    flight_body()
    beats = 2
    ph = (t * beats) % 1.0
    a, fold = beat(ph)
    wings(fold=fold, up=FLAP_UP * a, lag=-12.0 * a * FLAP_UP / 40.0, mode="turn")  # 날 때 올림 접기는 각도 접기(겨눔 접기는 쉼 몫 — 올림에 쓰면 손 깃이 찢어짐)
    root_up(0.30 * H + 0.03 * H * math.sin(2 * math.pi * (t * beats - 0.15)))  # 내리칠 때 몸이 오름(몸 길이의 3 ~ 8 % — 추정)
    neck(pitch=-6.0)
    tail(pitch=4.0 * a)
    flight_legs(TUCK)


def beat(ph):
    """날갯짓 한 번(ph 0 ~ 1): 내리침 45 % · 올림 55 %. 돌려주는 값: 위팔 높이(1 위 → -1 아래 → 1 위) · 접기(올림 가운데 UP_FOLD)."""
    down = ph < 0.45
    a = math.cos(math.pi * ph / 0.45) if down else -math.cos(math.pi * (ph - 0.45) / 0.55)
    fold = 0.0 if down else UP_FOLD * math.sin(math.pi * (ph - 0.45) / 0.55)
    return a, fold


def open_pose(s_):
    """깃 날개 펴기 차례(s 0 = 다 접힘 → 1 = 편 날개, 접기는 거꾸로) — 실제 맹금(흰머리수리 내려앉아 접기 영상 · 조사 노트):
    ① 날개 면이 옆구리에서 먼저 들림(내림 몫이 s 0 → 0.45 에 0), 손목이 어깨 높이로 오름(올림 몫) — 손은 아직 접혀 뒤 · 아래로 끌림
    ② 그다음 팔꿈치 · 손목이 펴지며 부채가 열림(면 안 접기 몫 s 0.25 → 1).
    예전(v10)은 접기 몫 하나로 다 돌려 위팔이 옆으로 다 뻗은 채 손이 늘어진 「팔 벌리고 손 늘어뜨린」 프레임이 나왔다(사용자 · 메인 12-02).
    돌려주는 값: (면 안 접기, 내림, 올림 도)."""
    s_ = min(1.0, max(0.0, s_))
    ss = rig_legs.smoothstep
    # 영상(흰머리수리 이륙 VcwEVn8SJCk): ① s 0 → 0.4 손목만 듦(끝은 꽁지 곁 — 어깨 ↔ 끝 축 둘레 돌림 hinge), ② s 0.3 → 1 손이 위로 펴지며
    # 면이 옆구리에서 풀리고(내림) 위팔이 올라 높은 V. 끝이 옆으로 먼저 나가지 않는다
    hinge = ss(min(1.0, s_ / 0.4)) * (1.0 - ss(min(1.0, max(0.0, (s_ - 0.4) / 0.6))))
    drop = 1.0 - ss(min(1.0, max(0.0, (s_ - 0.3) / 0.7)))
    plane = 1.0 - ss(min(1.0, max(0.0, (s_ - 0.35) / 0.65)))
    lift = OPEN_LIFT * ss(min(1.0, max(0.0, (s_ - 0.3) / 0.7)))
    return plane * REST_FOLD, drop * REST_FOLD, lift, hinge


_WKEY = {}


def _wing_bones():
    out = []
    for s_ in ("L", "R"):
        if s_ in prof["wings"]:
            out += list(prof["wings"][s_])
        out += [nm for nm, *_ in FEATHER.get(s_, [])]
        out += [nm for nm, *_ in FEATHER_LC.get(s_, [])]
    return out


def _wrist_to(sd, sg, wt, hang2=0.0):
    """접힌 날개(면 안 Z 접힘 그대로)를 어깨 둘레로 통째 돌려 ① 어깨 → 손목 방향을 몸 기준 과녁(밖 · 앞 · 위)에, ② 날개 면이 그 방향과
    「곧게 아래」를 함께 품게(걸린 날개 — 영상 앞 88Z 괄호 · 옆 GCb 판 · 3/4 Vcw 망토) 맞춘 다음, ③ 손을 그 면 안에서 hang2 도 돌려
    접힌 손이 손목에 매달려 아래로. 통째 돌림 · 면 안 돌림뿐이라 깃 층이 안 바뀐다. wt[3] = 면 법선 고르기(+1: 깃 윗면이 뒤 · 밖, −1: 앞)."""
    from mathutils import Matrix
    up_b, fore, hand = prof["wings"][sd]
    mw = arm.matrix_world
    fwd, side, upv = LG.body_axes()
    out = side * sg
    S = mw @ pb[up_b].head
    W = mw @ pb[hand].head
    M = (mw @ pb[FEATHER[sd][0][0]].matrix).to_3x3()
    n1 = (M @ Vector((0, 0, 1))).normalized()
    a1 = (W - S).normalized()
    a2 = (out * wt[0] + fwd * wt[1] + upv * wt[2]).normalized()
    tb = math.radians(wt[4]) if len(wt) > 4 else 0.0  # 매달림 방향을 아래에서 뒤(꽁지 쪽)로 기울임(옆 GCb — 끝이 꽁지 쪽 아래로 끌림)
    n2 = a2.cross(-upv * math.cos(tb) - fwd * math.sin(tb))
    n2 = n2.normalized() if n2.length > 1e-3 else n1.copy()
    pick = wt[3] if len(wt) > 3 else 1.0
    if (n2.dot(-fwd + out * 0.3)) * pick < 0:
        n2 = -n2
    b1 = n1.cross(a1).normalized()
    n1o = a1.cross(b1).normalized()
    b2 = n2.cross(a2).normalized()
    n2o = a2.cross(b2).normalized()
    F1 = Matrix((a1, b1, n1o)).transposed()
    F2 = Matrix((a2, b2, n2o)).transposed()
    q = (F2 @ F1.transposed()).to_quaternion()
    ax, ang = q.to_axis_angle()
    if abs(ang) > 1e-5:
        LG.turn(up_b, ax, math.degrees(ang))
    if abs(hang2) > 1e-4:
        LG.update()
        _M = (mw @ pb[FEATHER[sd][0][0]].matrix).to_3x3()
        LG.turn(hand, (_M @ Vector((0, 0, 1))).normalized(), sg * hang2)


def _wing_ik(sd, sg, wt, et, ht, WB=None, base=None):
    """열쇠 바로 짓기(6 차 — 메인: Vcw 3/4 + GCb 옆 기준) ①: 면 안 팔꿈치 엶(elb)을 어깨 ↔ 손목 거리가 과녁 wt(어깨 기준 밖 · 앞 · 위 m)의
    길이가 되게 찾는다(왼쪽으로 재고 두 쪽에 같은 값)."""
    up_b, fore, hand = prof["wings"][sd]
    mw = arm.matrix_world
    want = Vector(wt).length
    best = None
    for e_ in range(0, 151, 5):
        LG.reset(WB)
        wings(**dict(base, elb=e_))
        LG.update()
        d_ = abs((mw @ pb[hand].head - mw @ pb[up_b].head).length - want)
        if best is None or d_ < best[0]:
            best = (d_, e_)
    return best[1]


def _wing_ik_place(sd, sg, wt, et, ht):
    """② 접힌(또는 반쯤 편) 날개를 통째로 돌려 어깨 → 손목을 과녁 방향에, 팔꿈치를 et 쪽 면에 두고 ③ 손을 그 면 안에서 돌려 손목 → 첫째깃 끝이
    ht 에 가장 가깝게. 면 안 돌림 · 통째 돌림뿐이라 깃 층이 안 바뀐다."""
    from mathutils import Matrix
    up_b, fore, hand = prof["wings"][sd]
    mw = arm.matrix_world
    fwd, side, upv = LG.body_axes()
    out = side * sg
    S = mw @ pb[up_b].head
    W = mw @ pb[hand].head
    E = mw @ pb[fore].head
    a1 = (W - S).normalized()
    b1 = ((E - S) - a1 * (E - S).dot(a1)).normalized()
    c1 = a1.cross(b1)
    a2 = (out * wt[0] + fwd * wt[1] + upv * wt[2]).normalized()
    e2 = out * et[0] + fwd * et[1] + upv * et[2]
    b2 = (e2 - a2 * e2.dot(a2)).normalized()
    c2 = a2.cross(b2)
    q = (Matrix((a2, b2, c2)).transposed() @ Matrix((a1, b1, c1))).to_quaternion()
    ax, ang = q.to_axis_angle()
    if abs(ang) > 1e-5:
        LG.turn(up_b, ax, math.degrees(ang))
    LG.update()
    W = mw @ pb[hand].head
    tip = _fp_tip(sd)
    nrm = ((mw @ pb[FEATHER[sd][0][0]].matrix).to_3x3() @ Vector((0, 0, 1))).normalized()
    h2 = out * ht[0] + fwd * ht[1] + upv * ht[2]
    h2 = (h2 - nrm * h2.dot(nrm)).normalized()
    h1 = tip - W
    h1 = (h1 - nrm * h1.dot(nrm)).normalized()
    LG.turn(hand, nrm, math.degrees(math.atan2(h1.cross(h2).dot(nrm), h1.dot(h2))))


def _wing_normal(sd):
    """날개 겉면 법선(월드): 위팔 뼈의 쉰 자세 대비 돌림을 쉰 편 날개 면 법선(wz)에 — 면 안 접기는 이 법선 둘레라 접고 펴도 이어진다.
    팔 세모(어깨 · 팔꿈치 · 손목) 법선은 팔이 곧게 펴질 때 뒤집혀 쓰지 않음(7 차)."""
    up_b = prof["wings"][sd][0]
    b = arm.data.bones[up_b]
    m3 = arm.matrix_world.to_3x3()
    d = pb[up_b].matrix.to_3x3() @ b.matrix_local.to_3x3().inverted()
    return (m3 @ d @ m3.inverted() @ wz(sd)).normalized()


def _key_geo_rec(fp_k):
    """열쇠 모양을 몸 기준(쪽마다 밖 · 앞 · 위)으로 적음: 어깨 → 손목(m), 어깨 → 팔꿈치 방향, 손목 → 첫째깃 끝 방향, 면 안 접기 몫 — 7 차 프레임마다 짓기."""
    LG.update()
    mw = arm.matrix_world
    fwd, side, upv = LG.body_axes()
    rec = {}
    for sd, sg in SIDES:
        if sd not in prof["wings"] or not FEATHER.get(sd):
            continue
        up_b, fore, hand = prof["wings"][sd]
        out = side * sg
        S, E, W = mw @ pb[up_b].head, mw @ pb[fore].head, mw @ pb[hand].head
        T = _wing_tip(sd) if VIDEO_PATH else _fp_tip(sd)
        bc = lambda v: Vector((v.dot(out), v.dot(fwd), v.dot(upv)))
        rec[sd] = (bc(W - S), bc(_wing_normal(sd)), bc((T - W).normalized()), float(fp_k))
    return rec


def _ik_build(Wr, Ed, Hd, fp, WB):
    """한 프레임 짓기: 면 안 접기 몫 fp(부채 · 내림 함께), 팔꿈치 엶으로 어깨 ↔ 손목 거리를 |Wr| 에, 통째 돌림으로 손목 · 팔꿈치 쪽, 면 안 손 돌림.
    Wr · Ed · Hd 는 쪽마다 (밖, 앞, 위) — 왼쪽 값을 두 쪽에 거울로."""
    base = dict(fold=fp, plane=fp, drop=fp)
    up_b, fore, hand = prof["wings"]["L"]
    mw = arm.matrix_world
    want = Wr.length

    def dist(e_):
        LG.reset(WB)
        wings(**dict(base, elb=e_))
        LG.update()
        return abs((mw @ pb[hand].head - mw @ pb[up_b].head).length - want)
    # 팔꿈치 엶은 음수도(B2 = 위팔 면 안 듦 + 팔꿈치 −90 — 0 ~ 150 만 찾으면 B2 곁 프레임에서 날개가 가슴 앞에 늘어졌다)
    best = min(range(-150, 151, 5), key=dist)
    best = min([best + d for d in range(-4, 5) if -150 <= best + d <= 150], key=dist)
    LG.reset(WB)
    wings(**dict(base, elb=best))
    LG.update()
    for sd, sg in SIDES:
        if sd in prof["wings"] and FEATHER.get(sd):
            _wing_place_n(sd, sg, Wr, Ed, Hd)
    LG.update()


def _wing_place_n(sd, sg, Wr, Nt, Hd, hand=True):
    """통째 돌림으로 어깨 → 손목을 Wr 방향에, 날개 겉면 법선을 Nt 에(손목 방향에 수직인 몫) — 그다음 면 안 손 돌림으로 손 → Hd."""
    from mathutils import Matrix
    up_b, fore, hand_b = prof["wings"][sd]
    mw = arm.matrix_world
    fwd, side, upv = LG.body_axes()
    out = side * sg
    wc = lambda v: out * v[0] + fwd * v[1] + upv * v[2]
    S, W = mw @ pb[up_b].head, mw @ pb[hand_b].head
    a1 = (W - S).normalized()
    n1 = _wing_normal(sd)
    if VIDEO_PATH:
        # 손(첫째깃 카드) 면을 과녁 면에 — 열쇠 사이(A → T4)에서 손 면이 위팔 면과 기울어 끝이 과녁 면 밖에 남았다(10 차 f2)
        _fp = next((nm for nm, b_, pre, i_ in FEATHER[sd] if pre == "fp"), None)
        if _fp:
            n1 = ((mw @ pb[_fp].matrix).to_3x3() @ Vector((0, 0, 1))).normalized()
            if n1.dot(_wing_normal(sd)) < 0:
                n1 = -n1
    n1 = (n1 - a1 * n1.dot(a1)).normalized()
    a2 = wc(Wr).normalized()
    n2 = wc(Nt)
    n2 = (n2 - a2 * n2.dot(a2)).normalized()
    q = (Matrix((a2, n2, a2.cross(n2))).transposed() @ Matrix((a1, n1, a1.cross(n1)))).to_quaternion()
    ax, ang = q.to_axis_angle()
    if abs(ang) > 1e-5:
        LG.turn(up_b, ax, math.degrees(ang))
    LG.update()
    if not hand:
        return
    if VIDEO_PATH:
        # 손 면(첫째깃 카드)이 어깨 ↔ 손목 선을 지나지 않아 과녁 끝 방향이 손 면 밖에 6° 남았다(10 차 f2) — 날개를 어깨 ↔ 손목 축 둘레로
        # 가장 작게 돌려 손 면이 과녁 끝 방향을 품게(n(φ) · h = 0)
        _fp = next((nm for nm, b_, pre, i_ in FEATHER[sd] if pre == "fp"), None)
        if _fp:
            h_ = wc(Hd).normalized()
            nf = ((mw @ pb[_fp].matrix).to_3x3() @ Vector((0, 0, 1))).normalized()
            npar = a2 * nf.dot(a2)
            nper = nf - npar
            A_, B_, C_ = nper.dot(h_), a2.cross(nper).dot(h_), npar.dot(h_)
            R_ = math.hypot(A_, B_)
            if R_ > 1e-6 and abs(C_) <= R_:
                base = math.atan2(B_, A_)
                d_ = math.acos(max(-1.0, min(1.0, -C_ / R_)))
                phi = min((base + d_, base - d_), key=lambda x: abs((x + math.pi) % (2 * math.pi) - math.pi))
                phi = (phi + math.pi) % (2 * math.pi) - math.pi
                phi = max(-math.radians(VROLL), min(math.radians(VROLL), phi))  # 크게 돌리면 옆 보기에서 날개가 얇아짐(검사 ⑨)
                LG.turn(up_b, a2, math.degrees(phi))
                LG.update()
    W = mw @ pb[hand_b].head
    # 손은 제 면(첫째깃 카드 법선) 둘레로 — 위팔 돌림에서 얻은 면은 열쇠의 손 매달림 · 돌림이 섞인 프레임에서 손 면과 어긋나
    # 끝이 밖으로 0.4 휘었다(10 차 f2 「수평 널빤지」)
    _fp = next((nm for nm, b_, pre, i_ in FEATHER[sd] if pre == "fp"), None)
    nrm = ((mw @ pb[_fp].matrix).to_3x3() @ Vector((0, 0, 1))).normalized() if _fp else _wing_normal(sd)
    h2 = wc(Hd)
    h2 = (h2 - nrm * h2.dot(nrm)).normalized()
    h1 = (_wing_tip(sd) if VIDEO_PATH else _fp_tip(sd)) - W
    h1 = (h1 - nrm * h1.dot(nrm)).normalized()
    LG.turn(hand_b, nrm, math.degrees(math.atan2(h1.cross(h2).dot(nrm), h1.dot(h2))))


def _nlerp(a, b, w):
    v = a * (1 - w) + b * w
    return v.normalized() if v.length > 1e-6 else b.copy()


VPATH = {}


def _vpath_load():
    """8 차(메인 — 영상의 길을 따라가기): 영상에서 찍은 어깨 · 손목 · 날개 끝(track_points.json)을 몸 기준 (밖, 앞, 위)로 —
    손목 방향 · 끝 방향의 시각별 표, 열쇠가 걸린 시각(안 마디 섞기). 처음 · 끝은 열쇠 A · C 의 방향 그대로."""
    if VPATH or not VIDEO_PATH:
        return VPATH
    import json
    J = json.load(open(VIDEO_PATH, encoding="utf-8"))
    k = J["scale_m_per_px"]
    K = _wing_keys()
    G = K["_geo"]
    ts, W, T, keys = [], [], [], []
    kf, sh0 = J.get("front_m_per_px", 0.0082), J.get("front_shoulder_m", 0.387)
    TP = []
    for f in J["frames"]:
        S_, W_, T_ = f["S"], f["W"], f["T"]
        wo = f["fW"] * kf - sh0 if "fW" in f else f["w_out"]
        to = f["fT"] * kf - sh0 if "fT" in f else f["t_out"]
        w = Vector((wo, (W_[0] - S_[0]) * k, -(W_[1] - S_[1]) * k))
        tp = Vector((to, (T_[0] - S_[0]) * k, -(T_[1] - S_[1]) * k))  # 어깨 기준 끝 자리
        ts.append(f["t"])
        W.append(w)
        TP.append(tp)
        T.append((tp - w).normalized())
        if f.get("key"):
            keys.append((f["t"], f["key"]))
    for j_, kk in ((0, keys[0][1]), (-1, keys[-1][1])):  # 처음 · 끝은 열쇠 A · C 의 손목 방향 · 손 방향(끝 길이는 영상)
        L_ = (TP[j_] - W[j_]).length
        W[j_] = G[kk]["L"][0].copy()
        T[j_] = G[kk]["L"][2].copy()
        TP[j_] = W[j_] + T[j_] * L_
    # 손목 높이(위 몫)는 펴는 동안 줄지 않게(검사 ⑦) — 높이 각을 누적 최대로
    el = [math.asin(max(-1.0, min(1.0, w.normalized().z))) for w in W]
    for i in range(1, len(el)):
        if el[i] < el[i - 1]:
            h = Vector((W[i].x, W[i].y, 0.0))
            L = W[i].length
            W[i] = (h.normalized() * math.cos(el[i - 1]) + Vector((0, 0, math.sin(el[i - 1])))) * L
            el[i] = el[i - 1]
    zmax = W[0].z
    for i in range(1, len(W)):  # 손목 높이(어깨 기준 위)도 누적 최대(검사 ⑦): 닿는 길이 [0.35, 1.08] 로 자른 뒤 모자라면 들림 각을 올림
        if 0 < i < len(W) - 1:
            L_ = min(max(W[i].length, 0.35), 1.05)
            d_ = W[i].normalized()
            if L_ * d_.z < zmax:
                z_ = min(0.995, zmax / L_)
                h_ = Vector((d_.x, d_.y, 0.0))
                h_ = h_.normalized() * math.sqrt(max(0.0, 1 - z_ * z_)) if h_.length > 1e-6 else Vector((0, 0, 0))
                d_ = Vector((h_.x, h_.y, z_))
            W[i] = d_ * L_
        zmax = max(zmax, W[i].z)
    VPATH.update(ts=ts, W=W, T=T, TP=TP, keys=keys, k=k, frames=J["frames"])
    return VPATH


def _lin(P, ts, t):
    t = min(max(t, ts[0]), ts[-1])
    i = 0
    while i < len(ts) - 2 and t > ts[i + 1]:
        i += 1
    w = (t - ts[i]) / max(ts[i + 1] - ts[i], 1e-9)
    return P[i] * (1 - w) + P[i + 1] * w


def _cr(P, ts, t):
    """시각 ts 의 점 P 를 잇는 Catmull-Rom(고르지 않은 간격은 구간 몫으로 어림)."""
    t = min(max(t, ts[0]), ts[-1])
    i = 0
    while i < len(ts) - 2 and t > ts[i + 1]:
        i += 1
    w = (t - ts[i]) / max(ts[i + 1] - ts[i], 1e-9)
    p0, p1, p2, p3 = (P[min(max(j, 0), len(P) - 1)] for j in (i - 1, i, i + 1, i + 2))
    return 0.5 * ((2 * p1) + (-p0 + p2) * w + (2 * p0 - 5 * p1 + 4 * p2 - p3) * w * w + (-p0 + 3 * p1 - 3 * p2 + p3) * w * w * w)


def _vpath_pose(s_):
    """s(0 접힘 → 1 높이 든 V) = 영상 시각 몫. 안 마디는 열쇠를 시각으로 섞고, 날개 통째는 손목 길 방향 · 끝 길 방향 · 겉면 법선(팔꿈치가 손목 선의
    뒤 · 아래 — n = −(a × e), e = (−앞 −위) 의 a 에 수직 몫)으로 맞춤. 이 법선 규칙은 열쇠 A(윗면 밖) · C(윗면 안) 둘 다와 맞아 뒤집힘 없이 이어진다."""
    V = _vpath_load()
    K = _wing_keys()
    ts = V["ts"]
    t = ts[0] + s_ * (ts[-1] - ts[0])
    kt = V["keys"]
    i = 0
    while i < len(kt) - 2 and t > kt[i + 1][0]:
        i += 1
    w = min(1.0, max(0.0, (t - kt[i][0]) / max(kt[i + 1][0] - kt[i][0], 1e-9)))
    w = rig_legs.smoothstep(w) * 0.5 + w * 0.5
    k0, k1 = K[kt[i][1]], K[kt[i + 1][1]]
    for n, q0 in k0.items():
        pb[n].rotation_mode = "QUATERNION"
        pb[n].rotation_quaternion = q0.slerp(k1[n], w)
    LG.update()
    Wp = _lin(V["W"], ts, t)  # 손목은 곧은 선 이음(Catmull-Rom 은 13 ~ 14 s 사이에서 1 cm 처져 검사 ⑦ 이 걸렸다)
    Tp = _cr(V["TP"], ts, t)
    a = Wp.normalized()
    hd = (Tp - Wp).normalized()
    # 날개 면 = 영상의 어깨 · 손목 · 끝 세모(9 차 — 메인: 규칙이 아니라 영상이 정하게). 부호는 팔꿈치가 끝과 같은 쪽(Z 접힘 — 어깨 → 팔꿈치 뒤,
    # 팔꿈치 → 손목 앞, 손목 → 끝 뒤)이 되게 프레임마다 두 번 지어 고름. 세모가 납작하면(끝이 손목 선 위) 앞 프레임 부호를 이음
    # 면 법선 부호: 영상 세모 법선을 촘촘한 시각 격자로 이어 따라가며(앞 칸과 반대면 뒤집음) 처음 부호는 열쇠 A 의 겉면 법선과 맞춤 —
    # 프레임마다 팔꿈치 쪽으로 고르면 f2 · f3 사이에서 부호가 튀어 날개가 뒤집혔다(10 차)
    if "sgrid" not in V:
        G_ = K["_geo"]
        tg = np.linspace(ts[0], ts[-1], 400)
        prev, sg_list = None, []
        for tt in tg:
            n_ = _lin(V["W"], ts, tt).cross(_cr(V["TP"], ts, tt))
            n_ = n_.normalized() if n_.length > 1e-6 else (prev if prev is not None else Vector((1, 0, 0)))
            sg_ = 1.0
            if prev is not None and n_.dot(prev) < 0:
                n_ = -n_
            if prev is None and n_.dot(G_[kt[0][1]]["L"][1]) < 0:
                n_ = -n_
            sg_list.append(n_.copy())
            prev = n_
        V["sgrid"] = (tg, sg_list)
    tg, ngl = V["sgrid"]
    j_ = int(np.clip(np.searchsorted(tg, t), 1, len(tg) - 1))
    w_ = (t - tg[j_ - 1]) / max(tg[j_] - tg[j_ - 1], 1e-9)
    nn = (ngl[j_ - 1] * (1 - w_) + ngl[j_] * w_)
    # 처음 · 끝 시각 몫 VEND 안에서는 열쇠 A · C 의 겉면 법선으로 끌어감 — 길의 세모 법선과 열쇠 법선이 달라 끝 섞기 구간에서
    # 손목 · 끝이 영상 길에서 8 % 벗어났다(10 차 f7 · f8)
    G_ = K["_geo"]
    u0 = (t - ts[0]) / (ts[-1] - ts[0])
    for uu, kk in ((1.0 - u0, kt[0][1]), (u0, kt[-1][1])):
        r_ = rig_legs.smoothstep((uu - (1.0 - VEND)) / VEND)
        if r_ > 0:
            kn = G_[kk]["L"][1]  # 부호는 뒤집지 않음(격자 부호가 열쇠 A 에 맞춰져 있음 — 고르면 수직 곁에서 한 프레임 튀었다, 접기 f21)
            nn = nn.normalized().lerp(kn.normalized(), r_)
            if nn.length < 1e-6:
                nn = kn.copy()
    if VFOLDP:
        # 접힌 동안(영상 손이 열리기 전)은 쉰 자세 면(열쇠 A 겉면 법선 — 옆구리 면) 그대로, 손이 열리는 사이에 세모 면으로(메인 9 차:
        # 접힌 구간은 세 점이 거의 한 줄이라 면이 정해지지 않아 프레임마다 뒤집혔다)
        rA = 1.0 - rig_legs.smoothstep((t - VFOLDP[0]) / max(VFOLDP[1] - VFOLDP[0], 1e-6))
        if rA > 0:
            nA = K["_geo"][kt[0][1]]["L"][1].normalized()
            nn = nn.normalized().lerp(nA, rA)
            if nn.length < 1e-6:
                nn = nA.copy()
    nn = (nn - a * nn.dot(a)).normalized()
    for sd, sg in SIDES:
        if sd in prof["wings"] and FEATHER.get(sd):
            _set_reach(sd, sg, min(max(Wp.length, 0.35), 1.05))
            _wing_place_n(sd, sg, a, nn, hd, hand=True)
            _cap_tip_angle(sd, sg, V)
    LG.update()
    best = (0.0, 1.0)
    V["_sprev"], V["_nprev"] = best[1], nn
    V["_sprev"], V["_nprev"] = best[1], nn


def _tip_angle(sd):
    fwd, side, upv = LG.body_axes()
    mw = arm.matrix_world
    v = _wing_tip(sd) - mw @ pb[prof["wings"][sd][0]].head
    return math.degrees(math.atan2(v.dot(upv), -v.dot(fwd)))


def _cap_tip_angle(sd, sg, V):
    """옆 보기 어깨 → 끝 각을 높이 든 V(열쇠 C)의 각 아래로(검사 ⑩ — 손이 몸에 견줘 짧아 손목이 높이 들리면 끝이 수직을 넘었다가
    V 로 되돌아왔다). 넘으면 손을 제 면(첫째깃 카드 법선) 안에서 뒤로 돌림."""
    if "_capC" not in V:
        return
    lim = V["_capC"]
    if _tip_angle(sd) <= lim:
        return
    hand = prof["wings"][sd][2]
    mw = arm.matrix_world
    _fp = next((nm for nm, b_, pre, i_ in FEATHER[sd] if pre == "fp"), None)
    q0 = pb[hand].rotation_quaternion.copy()
    best = None
    for d in range(-120, 121, 4):
        pb[hand].rotation_quaternion = q0.copy()
        LG.update()
        n_ = ((mw @ pb[_fp].matrix).to_3x3() @ Vector((0, 0, 1))).normalized()
        LG.turn(hand, n_, d)
        LG.update()
        e = _tip_angle(sd) - lim
        c = abs(d) + (1e4 if e > 0.5 else 0.0)
        if best is None or c < best[0]:
            best = (c, d)
    pb[hand].rotation_quaternion = q0.copy()
    LG.update()
    n_ = ((mw @ pb[_fp].matrix).to_3x3() @ Vector((0, 0, 1))).normalized()
    LG.turn(hand, n_, best[1])
    LG.update()


def _cap_tip_to(sd, hi):
    """옆 보기 어깨 → 끝 각을 hi 아래로(손을 제 면 안에서 가장 작게 돌림)."""
    if _tip_angle(sd) <= hi:
        return
    hand = prof["wings"][sd][2]
    mw = arm.matrix_world
    _fp = next((nm for nm, b_, pre, i_ in FEATHER[sd] if pre == "fp"), None)
    if not _fp:
        return
    q0 = pb[hand].rotation_quaternion.copy()
    best = None
    for d in [x * 0.5 for x in range(-50, 51)]:  # ±25° 안에서만(크게 돌리면 끝이 몸 가운데를 넘었다 — 접기 f21)
        pb[hand].rotation_quaternion = q0.copy()
        LG.update()
        n_ = ((mw @ pb[_fp].matrix).to_3x3() @ Vector((0, 0, 1))).normalized()
        LG.turn(hand, n_, d)
        LG.update()
        c = abs(d) + (0.0 if _tip_angle(sd) <= hi else 1e4)
        if best is None or c < best[0]:
            best = (c, d)
    pb[hand].rotation_quaternion = q0.copy()
    LG.update()
    n_ = ((mw @ pb[_fp].matrix).to_3x3() @ Vector((0, 0, 1))).normalized()
    LG.turn(hand, n_, best[1])
    LG.update()


def _floor_tip_angle(sd, lo):
    """옆 보기 어깨 → 끝 각을 lo 위로(손을 제 면 안에서 돌림 — 가장 작게)."""
    if _tip_angle(sd) >= lo:
        return
    hand = prof["wings"][sd][2]
    mw = arm.matrix_world
    _fp = next((nm for nm, b_, pre, i_ in FEATHER[sd] if pre == "fp"), None)
    if not _fp:
        return
    q0 = pb[hand].rotation_quaternion.copy()
    best = None
    for d in [x * 0.5 for x in range(-120, 121)]:
        pb[hand].rotation_quaternion = q0.copy()
        LG.update()
        n_ = ((mw @ pb[_fp].matrix).to_3x3() @ Vector((0, 0, 1))).normalized()
        LG.turn(hand, n_, d)
        LG.update()
        ok = _tip_angle(sd) >= lo
        c = abs(d) + (0.0 if ok else 1e4)
        if best is None or c < best[0]:
            best = (c, d)
    pb[hand].rotation_quaternion = q0.copy()
    LG.update()
    n_ = ((mw @ pb[_fp].matrix).to_3x3() @ Vector((0, 0, 1))).normalized()
    LG.turn(hand, n_, best[1])
    LG.update()


def _set_reach(sd, sg, L):
    """어깨 ↔ 손목 거리를 L 로: 아래팔을 날개 면 안에서 돌리고 손은 그만큼 되돌림(손 방향 유지) — 열쇠 섞기의 팔꿈치 각은 영상의
    손목 거리와 달라 끝이 너무 일찍 올랐다(10 차 f3 · f4)."""
    up_b, fore, hand = prof["wings"][sd]
    mw = arm.matrix_world
    q0f, q0h = pb[fore].rotation_quaternion.copy(), pb[hand].rotation_quaternion.copy()

    def trial(x):
        pb[fore].rotation_quaternion, pb[hand].rotation_quaternion = q0f.copy(), q0h.copy()
        LG.update()
        n_ = _wing_normal(sd)
        LG.turn(fore, n_, sg * x)
        LG.turn(hand, n_, -sg * x)
        LG.update()
        return abs((mw @ pb[hand].head - mw @ pb[up_b].head).length - L)
    xs = list(range(-100, 101, 10))
    x0 = min(xs, key=trial)
    x1 = min([x0 + d for d in range(-9, 10, 1)], key=trial)
    x2 = min([x1 + d * 0.125 for d in range(-8, 9)], key=trial)  # 1° 칸이면 손목 높이가 프레임 사이 0.5 cm 넘게 흔들렸다(검사 ⑦)
    trial(x2)


def _wing_track(s_):
    """7 차(메인 — 사이 프레임을 열쇠 짓는 방식 그대로): 열쇠 사이를 뼈 돌림 섞기가 아니라, 손목 과녁(열쇠 손목 자리를 잇는 Catmull-Rom 곡선) ·
    팔꿈치 쪽 · 손 쪽(방향 nlerp) · 면 안 접기 몫(직선)을 이어 프레임마다 _ik_build 로 짓는다 — 모든 프레임이 「매달린 날개」 조건을 지킨다.
    처음 · 끝 5 % 는 진짜 열쇠 A · C 와 마디마다 섞어 가만히 · 치기와 이음."""
    K = _wing_keys()
    order, cum = K["_order"], K["_cum"]
    s_ = min(1.0, max(0.0, s_))
    if VIDEO_PATH:
        V = _vpath_load()
        if "_capC" not in V:
            WB = _wing_bones()
            LG.reset(WB)
            for n_, q_ in K[order[-1]].items():
                pb[n_].rotation_mode = "QUATERNION"
                pb[n_].rotation_quaternion = q_.copy()
            LG.update()
            V["_capC"] = _tip_angle("L") + 1.0
            LG.reset(WB)
        if "sarc" not in V:
            WB = _wing_bones()
            pts = []
            NS_ = 72
            for k_ in range(NS_ + 1):
                LG.reset(WB)
                _vpath_pose(k_ / NS_)
                pts.append([t for t in (_fp_tip("L"), _fp_tip("R")) if t is not None])
            st = [sum((a - b).length for a, b in zip(pts[k_], pts[k_ + 1])) / max(1, len(pts[k_])) for k_ in range(NS_)]
            acc = np.concatenate([[0.0], np.cumsum(st)])
            # 시간 = 영상 시각과 첫째깃 끝 호 길이의 반반(영상 박자를 지키되 한 프레임 몰림을 막음)
            V["sarc"] = 0.5 * acc / max(acc[-1], 1e-9) + 0.5 * np.linspace(0.0, 1.0, NS_ + 1)
            LG.reset(WB)
            base_pose()
        if "afloor" not in V:
            V["afloor"] = True  # 아래 격자를 짓는 동안 다시 들어오지 않게
            WB = _wing_bones()
            ss_, aa_ = np.linspace(0.0, 1.0, 145), []
            for q_ in ss_:
                LG.reset(WB)
                _vpath_core(K, order, float(q_))
                aa_.append(_tip_angle("L"))
            # 어깨 → 끝 각은 펴는 동안 줄지 않게(검사 ⑩): 앞쪽의 튄 값을 뒤쪽 가장 작은 값까지 눌러 내림(뒤에서부터 누적 최소) —
            # 누적 최대로 뒤쪽을 끌어올리면 9.3 s 의 튄 값이 10.6 s 까지 끝을 들어 영상 길에서 10 % 벗어났다(11 차)
            V["afloor"] = (ss_, np.minimum.accumulate(np.array(aa_)[::-1])[::-1])
            LG.reset(WB)
            base_pose()
        s_ = float(np.interp(s_, V["sarc"], np.linspace(0.0, 1.0, len(V["sarc"]))))
        _vpath_core(K, order, s_)
        if isinstance(V["afloor"], tuple):
            fl_ = float(np.interp(s_, *V["afloor"]))
            for sd, sg in SIDES:
                if sd in prof["wings"] and FEATHER.get(sd):
                    _cap_tip_to(sd, fl_ + 0.5)
        return
    i = 0
    while i < len(cum) - 2 and s_ > cum[i + 1]:
        i += 1
    w = (s_ - cum[i]) / max(cum[i + 1] - cum[i], 1e-6)
    CUR_S[0] = (s_, order[i], order[i + 1])
    if K.get("_warc"):
        wa = K["_warc"][i]
        w = float(np.interp(w, wa, np.linspace(0.0, 1.0, len(wa))))
    _track_seg(K, i, w)
    edge = None
    if s_ < 0.05:
        edge, a_ = K[order[0]], 1.0 - rig_legs.smoothstep(s_ / 0.05)
    elif s_ > 0.95:
        edge, a_ = K[order[-1]], rig_legs.smoothstep((s_ - 0.95) / 0.05)
    if edge is not None:
        for n, q0 in edge.items():
            pb[n].rotation_mode = "QUATERNION"
            pb[n].rotation_quaternion = pb[n].rotation_quaternion.slerp(q0, a_)


def _vpath_core(K, order, s_):
    """영상 길 한 프레임 + 처음 · 끝 열쇠 섞기."""
    if True:
        _vpath_pose(s_)
        # 처음 · 끝 8 % 는 열쇠 A(가만히) · C(치기 시작)와 마디마다 섞어 이음(영상 길의 끝 방향만 같고 겉면 법선 · 비틀림은 열쇠와 다름)
        edge = None
        if s_ < VEDGE:
            edge, a_ = K[order[0]], 1.0 - rig_legs.smoothstep(s_ / VEDGE)
        elif s_ > 1.0 - VEDGE:
            edge, a_ = K[order[-1]], rig_legs.smoothstep((s_ - 1.0 + VEDGE) / VEDGE)
        if edge is not None:
            for n, q0 in edge.items():
                pb[n].rotation_mode = "QUATERNION"
                pb[n].rotation_quaternion = pb[n].rotation_quaternion.slerp(q0, a_)
            LG.update()
        return


def _track_seg(K, i, w):
    """열쇠 i → i + 1 구간의 몫 w 자리 한 프레임(위 _wing_track 설명)."""
    order, G = K["_order"], K["_geo"]
    g = [G[order[min(max(j, 0), len(order) - 1)]]["L"] for j in (i - 1, i, i + 1, i + 2)]
    P0, P1, P2, P3 = (x[0] for x in g)
    w2, w3 = w * w, w * w * w
    Wr = 0.5 * ((2 * P1) + (-P0 + P2) * w + (2 * P0 - 5 * P1 + 4 * P2 - P3) * w2 + (-P0 + 3 * P1 - 3 * P2 + P3) * w3)
    # 날개 겉면 법선: 손목 방향(날개 긴 축) 둘레로 돌려 이음 — 윗면이 밖(B2)에서 안(아치 · C)으로 뒤집히는 구간은 두 법선이 거의 반대라
    # 곧게 섞으면 0 근처를 지나 한 프레임에 뒤집혔다(접기 f12 50 cm). 긴 축 둘레로, 가운데 법선이 몸 뒤쪽을 보는 쪽으로 돈다(아치는 윗면이 뒤)
    a_ = Wr.normalized()
    n0 = g[1][1] - a_ * g[1][1].dot(a_)
    n1 = g[2][1] - a_ * g[2][1].dot(a_)
    if n0.length < 1e-6 or n1.length < 1e-6:
        Ed = _nlerp(g[1][1], g[2][1], w)
    else:
        n0, n1 = n0.normalized(), n1.normalized()
        th = math.atan2(n0.cross(n1).dot(a_), n0.dot(n1))
        if abs(th) > math.radians(120):
            alt = th - math.copysign(2 * math.pi, th)
            mid = lambda t_: Quaternion(a_, t_ / 2) @ n0
            if mid(alt).y < mid(th).y:  # 몸 좌표 (밖, 앞, 위) — 앞 성분이 작은(뒤를 보는) 쪽
                th = alt
        Ed = Quaternion(a_, th * w) @ n0
    Hd = _nlerp(g[1][2], g[2][2], w)
    # 날개 안 마디(아래팔 · 손 · 깃)는 열쇠 사이를 섞고(면 안 돌림이라 섞어도 깃 층이 그대로), 날개 통째 방향(위팔)만 이어 준 과녁으로 —
    # 팔꿈치 엶을 손목 거리로 찾으면 같은 거리에 두 갈래(팔꿈치가 이쪽 · 저쪽)라 f1 에서 날개가 머리 뒤로 섰다(7 차)
    k0, k1 = K[order[i]], K[order[i + 1]]
    for n, q0 in k0.items():
        pb[n].rotation_mode = "QUATERNION"
        pb[n].rotation_quaternion = q0.slerp(k1[n], w)
    LG.update()
    for sd, sg in SIDES:
        if sd in prof["wings"] and FEATHER.get(sd):
            _wing_place_n(sd, sg, Wr, Ed, Hd, hand=False)
    LG.update()


def _key_geom(k):
    LG.update()
    mw = arm.matrix_world
    fwd, side, upv = LG.body_axes()
    for sd, sg in SIDES:
        if sd != "L" or sd not in prof["wings"]:
            continue
        up_b, fore, hand = prof["wings"][sd]
        S = mw @ pb[up_b].head
        f = lambda P: tuple(round(x, 2) for x in ((P - S).dot(side * sg), (P - S).dot(fwd), (P - S).dot(upv)))
        print(f"[bird_actions] 열쇠 {k} 모양(어깨 기준 밖 · 앞 · 위 m): 팔꿈치 {f(mw @ pb[fore].head)} 손목 {f(mw @ pb[hand].head)} 끝 {f(_fp_tip(sd))}")


def _key_search(name, tgt, base):
    """열쇠 자세 찾기(4 차 — 영상 프레임에서 읽은 자리): 왼 날개 팔꿈치 · 손목 · 첫째깃 끝이 어깨 기준 과녁(밖 · 앞 · 위 m)에 가깝게
    raise_(면 안 손목 듦) · up(몸 밖 기울임) · hang(손 매달림)을 격자로 찾는다. base = 나머지 wings() 인자."""
    WB = _wing_bones()
    mw = arm.matrix_world
    best = None
    import itertools
    fps = [base["plane"]] if "plane" in base else [1.0, 0.85, 0.7]
    fps = [base.get("plane", 1.0)]
    # 5 차(맹금 팔 비율 뒤): 위팔 들기 pitch 대신 몸 위축 둘레 통째 돌림(swing — 걸린 접힌 날개 면이 앞 · 옆 사이를 봄, 영상 세 각도)
    for f_, e_, r_, u_, p_, h_ in itertools.product(fps, range(0, 61, 30), range(-100, 1, 20), range(-90, 31, 15), range(-60, 61, 20), range(-100, 21, 20)):
                LG.reset(WB)
                kw_ = dict(base)
                kw_.update(fold=max(f_, kw_.get("drop", 1.0)), plane=f_, drop=kw_.get("drop", 1.0), elb=e_)
                wings(raise_=r_, up=u_, hang=h_, swing=p_, **kw_)
                LG.update()
                fwd, side, upv = LG.body_axes()
                up_b, fore, hand = prof["wings"]["L"]
                S = mw @ pb[up_b].head
                rel = lambda P: Vector(((P - S).dot(side), (P - S).dot(fwd), (P - S).dot(upv)))
                pts = (rel(mw @ pb[fore].head), rel(mw @ pb[hand].head), rel(_fp_tip("L")))
                c = sum(w * (p - Vector(t)).length_squared for w, p, t in zip((1.0, 1.0, 1.0), pts, tgt))
                c += 4.0 * max(0.0, pts[0].z - pts[1].z + 0.05) ** 2  # 팔꿈치는 손목보다 아래(가시 막기)
                if best is None or c < best[0]:
                    best = (c, r_, u_, h_, pts, p_, kw_)
    c, r_, u_, h_, pts, p_, kw_ = best
    print(f"[bird_actions] 열쇠 찾기 {name}: 팔꿈치 엶 {kw_['elb']} · raise {r_} · up {u_} · swing {p_} · hang {h_} — 남은 차 {math.sqrt(c / 2.5) * 100:.0f} cm · "
          f"팔꿈치 {tuple(round(x, 2) for x in pts[0])} 손목 {tuple(round(x, 2) for x in pts[1])} 끝 {tuple(round(x, 2) for x in pts[2])}")
    return dict(raise_=r_, up=u_, hang=h_, swing=p_, **kw_)


def _key_report(k):
    """열쇠 자세 숫자: 손목 사이 ÷ 어깨 너비(⑤), 첫째깃 끝 − 손목 높이(④, cm), 손(손목 → 끝) 아래 방향 각(도, 90 = 곧게 아래)."""
    LG.update()
    mw = arm.matrix_world
    fwd, side, up_ = LG.body_axes()
    wr = {sd: mw @ pb[prof["wings"][sd][2]].head for sd in ("L", "R")}
    sh = {sd: mw @ pb[prof["wings"][sd][0]].head for sd in ("L", "R")}
    ratio = (wr["L"] - wr["R"]).dot(side) / max(1e-6, (sh["L"] - sh["R"]).dot(side))
    out = []
    for sd in ("L", "R"):
        tip = _fp_tip(sd)
        if tip is None:
            continue
        v = tip - wr[sd]
        out.append((v.dot(up_) * 100, math.degrees(math.asin(max(-1, min(1, -v.normalized().dot(up_)))))))
    wz_ = (wr["L"].z + wr["R"].z) / 2 - (sh["L"].z + sh["R"].z) / 2
    th6 = [abs(_wing_normal(sd).dot(side)) for sd in ("L", "R")]
    thf = [math.degrees(math.acos(min(1.0, abs(_wing_normal(sd).dot(fwd))))) for sd in ("L", "R")]
    nb_ = [(lambda n_, sg_: (round(n_.dot(side) * sg_, 2), round(n_.dot(fwd), 2), round(n_.dot(up_), 2)))(_wing_normal(sd), sg_) for sd, sg_ in (("L", 1.0), ("R", -1.0))]
    print(f"[bird_actions] 열쇠 {k}: ⑥ 면 |cos(법선, 옆축)| {[round(x, 2) for x in th6]} · 법선 ↔ 앞뒤 축 {[round(x) for x in thf]}° · 법선(밖 · 앞 · 위) {nb_}")
    print(f"[bird_actions] 열쇠 {k}: ⑤ 손목 사이 ÷ 어깨 {ratio:.2f} · ④ 끝 − 손목 높이 {[round(a, 1) for a, _ in out]} cm · 손 아래 각 {[round(b, 0) for _, b in out]}° · 손목이 어깨보다 {wz_ * 100:.0f} cm 위")


def _wing_keys():
    """펴기 · 접기 열쇠 자세 셋(날개 뼈 로컬 돌림 — 부모 돌림과 무관): A 다 접힘 · B 손목만 든 접힘(끝은 꽁지 곁) · C 높이 든 편 날개.
    흰머리수리 이륙 영상(VcwEVn8SJCk 2 ~ 14 s)의 차례 — 두 단계 사이를 마디마다 섞음(slerp). 몫 여럿을 돌림 차례로 쌓으면 중간에 끝이 문처럼
    옆으로 열리거나(f2 · f34) 허리 높이에서 벌어졌다(f4 · f33 — 메인)."""
    if _WKEY:
        return _WKEY
    WB = _wing_bones()
    LG.reset()
    base_pose()

    TIPS = {}

    def cap(**kw):
        LG.reset(WB)
        wt = kw.pop("wt", None)
        hg = kw.pop("hang2", 0.0)
        ik = kw.pop("ik", None)
        kn = kw.pop("kn", None)
        if kn is not None:  # 7 차: 손목 과녁 · 겉면 법선 · 손 쪽 · 면 안 접기 몫으로 바로 지음
            _ik_build(Vector(kn[0]), Vector(kn[1]), Vector(kn[2]), kn[3], WB)
            TIPS[len(TIPS)] = [t for t in (_fp_tip("L"), _fp_tip("R")) if t is not None]
            return {n: pb[n].rotation_quaternion.copy() for n in WB}
        if ik is not None:
            eo = _wing_ik("L", 1, ik[0], ik[1], ik[2], WB=WB, base=kw)
            LG.reset(WB)
            wings(**dict(kw, elb=eo))
            LG.update()
            for sd, sg in SIDES:
                if sd in prof["wings"] and FEATHER.get(sd):
                    _wing_ik_place(sd, sg, ik[0], ik[1], ik[2])
            LG.update()
            TIPS[len(TIPS)] = [t for t in (_fp_tip("L"), _fp_tip("R")) if t is not None]
            return {n: pb[n].rotation_quaternion.copy() for n in WB}
        wings(**kw)
        LG.update()
        if wt is not None:
            for sd, sg in SIDES:
                if sd in prof["wings"] and FEATHER.get(sd):
                    _wrist_to(sd, sg, wt, hg)
            LG.update()
        TIPS[len(TIPS)] = [t for t in (_fp_tip("L"), _fp_tip("R")) if t is not None]
        return {n: pb[n].rotation_quaternion.copy() for n in WB}
    # 흰머리수리 이륙 영상(VcwEVn8SJCk)을 0.5 ~ 1 s 마다 멈춰 뽑은 차례(리깅 가이드 「선 날갯짓 다시」 표):
    # A 다 접힘(3 s) → B 손목이 어깨 곁 · 밖으로(3.5 s) → B2 손목이 어깨 위 · 머리 높이, 손은 접혀 아래(4.5 ~ 6.5 s) →
    # K4 손이 옆 · 위로 돌기 시작, 날개가 어깨 위 아치(7.5 s) → K5 반쯤 편 날개, 첫째깃이 밖 · 조금 위(8.5 ~ 9.5 s) → C 높이 든 V(12.5 s)
    keys = [("A", dict(fold=REST_FOLD)),
            ("B", dict(fold=REST_FOLD, hinge=1.0, raise_=0.5 * KEY_RAISE)),
            ("B2", dict(fold=REST_FOLD, hinge=1.0, raise_=KEY_RAISE)),
            ("K4", dict(fold=max(K4P[0], K4P[1]), plane=K4P[0], drop=K4P[1], hinge=K4P[2], raise_=K4P[3] * KEY_RAISE, up=K4P[4], swing=K4P[5] if len(K4P) > 5 else 0.0)),
            ("ARCH", dict(fold=0.0, up=OPEN_LIFT, cfold=ARCH)),
            ("K5", dict(fold=0.3, plane=0.3, drop=0.15, hinge=0.2, raise_=K5R * KEY_RAISE, up=KEY_K_UP)),
            ("C", dict(fold=0.0, up=OPEN_LIFT, swing=WF_SWING, twist=WF_TWIST)),
            # 4 차(메인 — 영상 세 각도 견줌): 손목은 날개 면(옆구리 면) 안에서 오르고(raise_) 날개를 어깨 앞뒤 축 둘레로 몸 밖으로 기울이며(up),
            # 접힌 손은 매달려 아래로(hang). 면을 앞으로 세우는 것은 마지막 C 구간만 — 옆에서 세로 막대가 없게(물수리 GCb 옆 9.5 ~ 15 s)
            ("BH", dict(fold=REST_FOLD, raise_=KB[0], hang=KB[1], up=KB[2])),
            ("B2H", dict(fold=REST_FOLD, raise_=KB2[0], hang=KB2[1], up=KB2[2])),
            ("BW", dict(fold=REST_FOLD, elb=KBW[5], wt=KBW[:3] + [KBW[4]], hang2=KBW[3])),
            ("B2W", dict(fold=REST_FOLD, elb=KB2W[5], wt=KB2W[:3] + [KB2W[4]], hang2=KB2W[3])),
            ("AO", dict(fold=max(KO[0], KO[1]), plane=KO[0], drop=KO[1], raise_=KO[2], hang=KO[3], up=KO[4]))]
    for spec in [x for x in opt("--kx", "").split(";") if x]:
        # 이름:plane,drop,hinge,raise,up,pitch,hang — 열쇠를 값으로 바로(4 차 견줌 시험)
        nm, rest = spec.split(":")
        vals = [float(v) for v in rest.split(",")]
        pl, dr, hi, ra, upx, pi, ha = vals[:7]
        sw = vals[7] if len(vals) > 7 else 0.0  # 몸 위축 둘레 통째 돌림(편 V 의 면을 앞 · 옆 사이로)
        el = vals[8] if len(vals) > 8 else 0.0  # 면 안 팔꿈치 엶(raise 와 같이 주면 아래팔 · 손이 월드 방향을 지킴 — 위팔만 면 안에서 듦)
        keys.append((nm, dict(fold=max(pl, dr), plane=pl, drop=dr, hinge=hi, raise_=ra, up=upx, pitch=pi, hang=ha, swing=sw, elb=el)))
    for spec in [x for x in opt("--kn", "").split(";") if x]:
        # 이름:손목 밖,앞,위/겉면 법선/손 쪽/면 안 접기 몫 — 날개 겉면 방향으로 짓는 열쇠(7 차)
        nm, rest = spec.split(":")
        parts = [tuple(float(v) for v in q.split(",")) for q in rest.split("/")]
        fp_ = parts[3][0] if len(parts) > 3 else 1.0
        keys.append((nm, dict(fold=fp_, plane=fp_, kn=(parts[0], parts[1], parts[2], fp_))))
    for spec in [x for x in opt("--ki", "").split(";") if x]:
        # 이름:손목 밖,앞,위/팔꿈치 쪽 밖,앞,위/손 쪽 밖,앞,위[/면 안 접기 몫] — 바로 짓는 열쇠(6 차)
        nm, rest = spec.split(":")
        parts = [tuple(float(v) for v in q.split(",")) for q in rest.split("/")]
        pl = parts[3][0] if len(parts) > 3 else REST_FOLD
        keys.append((nm, dict(fold=max(pl, REST_FOLD if pl >= 1 else 1.0), plane=pl, drop=1.0, ik=parts[:3])))
    for spec in [x for x in opt("--kw", "").split(";") if x]:
        # 이름:밖,앞,위,매달림,면고르기,팔꿈치엶 — 걸린 날개 열쇠 시험(5 차)
        nm, rest = spec.split(":")
        vals = [float(v) for v in rest.split(",")]
        o_, f_, u_, h_, pk_, e_ = vals[:6]
        keys.append((nm, dict(fold=REST_FOLD, elb=e_, wt=[o_, f_, u_, pk_] + vals[6:7], hang2=h_)))
    for spec in [x for x in opt("--key-search", "").split(";") if x]:
        # 이름:팔꿈치 x,y,z/손목 x,y,z/끝 x,y,z[/plane,drop]
        nm, rest = spec.split(":")
        parts = rest.split("/")
        tgt = [tuple(float(v) for v in q.split(",")) for q in parts[:3]]
        base = dict(fold=REST_FOLD)
        if len(parts) > 3:
            pl, dr = (float(v) for v in parts[3].split(","))
            base = dict(fold=max(pl, dr), plane=pl, drop=dr)
        keys.append((nm, _key_search(nm, tgt, base)))
    _use = opt("--wing-keys", "A,B,B2,ARCH,C").split(",")
    keys = [kv for nm in _use for kv in keys if kv[0] == nm]  # --wing-keys 차례대로
    _WKEY["_order"] = [k for k, _ in keys]
    GEO = {}
    for k, kw in keys:
        fp_k = kw.get("plane", kw.get("fold", 1.0))
        _WKEY[k] = cap(**dict(kw))
        _key_report(k)
        _key_geom(k)
        GEO[k] = _key_geo_rec(fp_k)
        _g = GEO[k].get("L")
        if _g:
            print(f"[bird_actions] 열쇠 {k} 길(왼, 밖 · 앞 · 위): 손목 {tuple(round(x, 2) for x in _g[0])} · 겉면 법선 {tuple(round(x, 2) for x in _g[1])} · 손 {tuple(round(x, 2) for x in _g[2])} · 접기 {_g[3]:.2f}")
    _WKEY["_geo"] = GEO
    # 구간 시간 = 첫째깃 끝이 움직이는 길이 비(호 길이) — 같은 몫으로 나누면 B2 → 아치에서 끝이 한 프레임에 1.4 m 튀었다(3 차 검사 ①)
    L_ = [0.0]
    for i in range(len(keys) - 1):
        a_, b_ = TIPS[i], TIPS[i + 1]
        d_ = sum((x - y).length for x, y in zip(a_, b_)) / max(1, len(a_))
        L_.append(L_[-1] + max(d_, 0.05))
    _WKEY["_cum"] = [x / L_[-1] for x in L_]
    if WING_TRACK:
        # 구간 시간 = 실제 지은 길(구간마다 12 점) 위 첫째깃 끝 호 길이 — 열쇠 끝점 사이 곧은 거리로 나누면 면이 도는 B2 → 아치가
        # 너무 짧게 잡혀 한 프레임에 61 cm 튀었다(7 차)
        L_ = [0.0]
        _WKEY["_warc"] = []
        NS_ = 24
        for i in range(len(keys) - 1):
            pts = []
            for k_ in range(NS_ + 1):
                LG.reset(WB)
                _track_seg(_WKEY, i, k_ / NS_)
                LG.update()
                pts.append([t for t in (_fp_tip("L"), _fp_tip("R")) if t is not None])
            steps = [sum((a - b).length for a, b in zip(pts[k_], pts[k_ + 1])) / max(1, len(pts[k_])) for k_ in range(NS_)]
            acc = np.concatenate([[0.0], np.cumsum(steps)])
            _WKEY["_warc"].append(acc / max(acc[-1], 1e-9))  # 구간 안 시간도 호 길이로(면이 긴 축 둘레로 돌 때 끝이 빨라져 한 프레임 22 cm)
            d_ = float(acc[-1])
            L_.append(L_[-1] + max(d_, 0.05))
        _WKEY["_cum"] = [x / L_[-1] for x in L_]
    print(f"[bird_actions] 열쇠 자세 {_WKEY['_order']} · 구간 시간 몫 {[round(x, 2) for x in _WKEY['_cum']]}")
    LG.reset()
    return _WKEY


def _simple_interp(s_):
    """10 차(메인 — 고친 뼈대에서 가장 단순한 길): 열쇠 A(다 접힘) → C(높이 든 V)를 마디마다 한 방향으로 slerp. 어깨(위팔)가 앞서 들리고
    (영상의 손목 길 — 손목이 먼저), 팔꿈치 · 손목(아래팔 · 손)은 같은 몫으로 묶어 뒤따라 열리고, 부채 · 깃은 팔꿈치 몫에 묶음(끝은 마지막에
    오름). 날개 면을 세 점으로 정하지 않으니 접힌 동안 면은 쉰 자세 그대로.
    박자 6 개(--simple-interp ps0,ps1,pe0,pe1,pt0,pt1)면 위팔 돌림을 흔들기(뼈 방향 — 펴 내림 · 들어 올림)와 비틀기(뼈 긴 축 둘레 — 날개 면
    뒤집힘)로 나눠 비틀기만 따로 [pt0, pt1] 에 펼침(메인 10 차 ⑭′ — 148° 뒤집힘을 펴는 구간 전체에 나눔)."""
    K = _wing_keys()
    a_, c_ = K[K["_order"][0]], K[K["_order"][-1]]
    s_ = min(1.0, max(0.0, s_))

    def win(a, b):
        return rig_legs.smoothstep(min(1.0, max(0.0, (s_ - a) / max(b - a, 1e-6))))
    if len(SIMPLE) >= 4:  # 어깨 몫 [시작, 끝] · 팔꿈치 몫 [시작, 끝] (· 위팔 비틀기 몫 [시작, 끝])
        ps, pe = win(SIMPLE[0], SIMPLE[1]), win(SIMPLE[2], SIMPLE[3])
    else:
        ps = rig_legs.smoothstep(min(1.0, s_ / SIMPLE[0]))
        pe = rig_legs.smoothstep(min(1.0, max(0.0, (s_ - SIMPLE[1]) / (1.0 - SIMPLE[1]))))
    pt = win(SIMPLE[4], SIMPLE[5]) if len(SIMPLE) >= 6 else None
    ups = {prof["wings"][sd][0] for sd in ("L", "R") if sd in prof["wings"]}
    for n, q0 in a_.items():
        pb[n].rotation_mode = "QUATERNION"
        if n in ups and pt is not None:
            rel = q0.inverted() @ c_[n]
            tw = Quaternion((rel.w, 0.0, rel.y, 0.0))
            tw = tw.normalized() if tw.magnitude > 1e-6 else Quaternion()
            sw = rel @ tw.inverted()
            pb[n].rotation_quaternion = q0 @ Quaternion().slerp(sw, ps) @ Quaternion().slerp(tw, pt)
        else:
            pb[n].rotation_quaternion = q0.slerp(c_[n], ps if n in ups else pe)
    if HAND_STAG and pt is not None:  # 손 쪽 면만 뒤집힘 동안 어긋남(sin — 비틀기 몫 0 · 1 에서 0), 오른쪽은 거울(뼈 긴 축 Y 둘레 각을 반대로)
        for sd, sg in (("L", 1.0), ("R", -1.0)):
            if sd in prof["wings"]:
                f_, h_ = prof["wings"][sd][1], prof["wings"][sd][2]
                ang = math.radians(sg * HAND_STAG * math.sin(math.pi * pt ** (math.log(0.5) / math.log(HAND_STAG_PEAK))))
                if HAND_STAG_SPLIT > 0:
                    pb[f_].rotation_quaternion = pb[f_].rotation_quaternion @ Quaternion((0, 1, 0), ang * HAND_STAG_SPLIT)
                pb[h_].rotation_quaternion = pb[h_].rotation_quaternion @ Quaternion((0, 1, 0), ang * (1.0 - HAND_STAG_SPLIT))
    LG.update()
    if HAND_RAMP and pt is not None:
        _hand_ramp(HAND_RAMP * math.sin(math.pi * pt ** (math.log(0.5) / math.log(HAND_RAMP_PEAK))))
    if BLIND:
        _blinds(pe)
    CUR_S[0] = (s_, "A", "C")
    SIMPLE_OPEN[0] = pe


_BLU = {}


def _blinds(k):
    """10 차 비틀기 판(메인): 깃 카드 하나하나를 제 깃대 둘레로 돌림 — 실제 첫째깃은 올려 칠 때 블라인드처럼 열려 날개 전체가 한 면이 아니다.
    뼈 · 카드 묶음을 통째로 비틀면(손 뼈 · 손 카드 고른 비틀기) 겹친 층이 뚫었다. 각 = BLIND × k × u, u = 쉰 자세에서 카드 뿌리가 팔꿈치 → 날개 끝
    사이 어디인지(팔꿈치 쪽 0 — 셋째깃 · 안쪽 둘째깃은 거의 0, 손목에서 계단 없이 이어 늚). 덮깃은 같은 자리라 덮는 깃과 같은 각."""
    if not _BLU:
        for sd in ("L", "R"):
            if sd not in prof["wings"] or not FEATHER.get(sd):
                continue
            up_b, fore, hand = prof["wings"][sd]
            E = arm.data.bones[fore].head_local
            T = arm.data.bones[hand].tail_local
            ax = (T - E)
            L_ = ax.length
            ax = ax.normalized()
            _BLU[sd] = [(nm, min(1.0, max(0.0, (arm.data.bones[nm].head_local - E).dot(ax) / L_))) for nm, beta, pre, idx in FEATHER[sd]]
    for sd, sg in (("L", 1.0), ("R", -1.0)):
        for nm, u in _BLU.get(sd, []):
            if u <= 0:
                continue
            q = pb[nm].rotation_quaternion if pb[nm].rotation_mode == "QUATERNION" else pb[nm].rotation_euler.to_quaternion()
            pb[nm].rotation_mode = "QUATERNION"
            pb[nm].rotation_quaternion = q @ Quaternion((0, 1, 0), math.radians(sg * BLIND * k * u))


def _hand_ramp(deg):
    """10 차 손질 1: 손 쪽 깃 카드(손 뼈 자식)만 손 긴 축 둘레로 비틂 — 손목 곁 0 에서 손 끝 deg 까지 카드 뿌리 자리에 비례(실제 날개도 올려 칠 때
    손 쪽이 비틀림). 팔 쪽 면과 손 쪽 면이 어긋나 어느 보기에서도 날개 전체가 한꺼번에 날로 서지 않음. 손 뼈째 돌리면(--hand-stagger)
    손목 곁 덮깃이 아래팔 깃과 20 ~ 46 쌍 뚫었다."""
    for sd, sg in (("L", 1.0), ("R", -1.0)):
        if sd not in prof["wings"] or not FEATHER.get(sd):
            continue
        h_ = prof["wings"][sd][2]
        Hm = pb[h_].matrix
        ax = Hm.to_3x3().col[1].normalized()
        wr = Hm.translation
        hl = max(pb[h_].length, 1e-6)
        for c in pb[h_].children:
            w = min(1.0, max(0.0, (c.head - wr).dot(ax) / hl))
            if w <= 0:
                continue
            R = Matrix.Rotation(math.radians(sg * deg * w), 3, ax)
            M3 = c.matrix.to_3x3().normalized()
            c.rotation_mode = "QUATERNION"
            c.rotation_quaternion = c.rotation_quaternion @ (M3.inverted() @ R @ M3).to_quaternion()
    LG.update()


SIMPLE_OPEN = [0.0]  # 지금 프레임의 팔꿈치 · 손목 열림 몫(⑬′ · ⑮ 가림)


def _simple_search():
    """단순 보간 박자 찾기(--simple-search [open-first]): 펴기 10 장(선 날갯짓 f0 ~ f9 와 같은 몫)을 블렌더 안에서 바로 지어 왼 날개 정점을
    세 보기 칸(3 cm)에 찍어 메인 10 차 고친 검사를 어림 — ⑫′ 보기마다 넓이 골 1 개까지 · 이웃 프레임 넓이 변화 그 보기 최대의 35 % 안,
    ⑬′ 손이 접힌 동안(열림 30 % 아래) 평균 폭이 쉰 자세보다 2 % 넘게 좁거나 뭉치 끝이 몸 길이 15 % 넘게 떨어진 프레임, ⑭′ 카드 법선 40°,
    ⑭″ 뒤집힘이 다섯 프레임 넘게 나뉨(카드 평균 10° 넘게 돈 프레임 수), ⑮ 넓이 골은 열림 50 % 뒤. open-first = 팔꿈치 · 손목 열림이 어깨
    들기보다 앞서는 박자만(앞 영상 「낮게 옆으로 넓게 → 든다」 · 옆 영상 「뒤로 길게 → 올린다」). 실패가 같으면 법선 최대 돌림이 작은 쪽."""
    import itertools
    import re as _re
    WB = _wing_bones()
    PAT = _re.compile(r"^(wing_\w+|fp\d+|fs\d+|ft\d+|gcp\d+|gcs\d+|mcp\d+|mcs\d+|lca\d+|lcb\d+|lcc\d+)\.L$")
    gi = {g.index: g.name for g in mesh.vertex_groups}
    wg = {i for i, n in gi.items() if PAT.match(n)}
    idx = np.array([v.index for v in mesh.data.vertices if sum(e.weight for e in v.groups if e.group in wg) > 0.5])
    cards = [n for n in (pb_.name for pb_ in pb) if PAT.match(n) and not n.startswith("wing_")]
    fwd, side, upv = LG.body_axes()
    VW = {"front": (side, upv), "side": (-fwd, upv), "q34": ((side - fwd).normalized(), (upv + 0.25 * fwd).normalized()),
          "q34b": ((side + fwd).normalized(), (upv + 0.25 * fwd).normalized())}
    mode = argv[argv.index("--simple-search") + 1] if argv.index("--simple-search") + 1 < len(argv) else ""
    LG.reset(WB)
    _simple_interp(0.0)
    co0 = rig_legs.mesh_points(mesh, idx)
    allp = rig_legs.mesh_points(mesh)
    blen = float((allp @ np.array(fwd)).max() - (allp @ np.array(fwd)).min())
    sh = np.array(arm.matrix_world @ pb[prof["wings"]["L"][0]].head)
    ktip = int(np.argmax(((co0 - sh) ** 2).sum(1)))

    def frame_metrics():
        co = rig_legs.mesh_points(mesh, idx)
        out = {}
        for k, (u, v) in VW.items():
            p2 = np.stack([co @ np.array(u), co @ np.array(v)], 1)
            cells = np.unique(np.floor(p2 / 0.03).astype(np.int64), axis=0)
            area = len(cells) * 9e-4
            c = cells.astype(np.float64) * 0.03
            c -= c.mean(0)
            w_, v_ = np.linalg.eigh(np.cov(c.T)) if len(c) > 2 else (None, np.eye(2))
            t_ = c @ v_[:, -1]
            out[k] = (area, area / (t_.max() - t_.min() + 0.03))
        nrm = np.array([list(((arm.matrix_world @ pb[n].matrix).to_3x3() @ Vector((0, 0, 1))).normalized()) for n in cards])
        return out, nrm, float(np.linalg.norm(co[ktip] - co0[ktip]))

    def valleys(seq, tol):
        ext, d, last = [], 0, seq[0]  # 넓이 곡선의 골 수(최대의 tol 넘는 오르내림만)
        for x in seq[1:]:
            if d >= 0 and x < last - tol:
                if d > 0:
                    ext.append("max")
                d, last = -1, x
            elif d <= 0 and x > last + tol:
                if d < 0:
                    ext.append("min")
                d, last = 1, x
            elif (d >= 0 and x > last) or (d <= 0 and x < last):
                last = x
        return ext.count("min")

    nf = int(math.ceil(35.0 * OPEN_F)) + 1
    sv = [min(1.0, (f / 35.0) / OPEN_F) for f in range(nf)]
    sfine = [i / 24.0 for i in range(10)]  # 접기 차례(25 f)의 다 접힘 쪽 — 뭉치 끝(⑬′)

    def score(params):
        SIMPLE[:] = list(params)
        rows, nl, op, tip = [], [], [], []
        for s0 in sv:
            LG.reset(WB)
            _simple_interp(s0)
            LG.update()
            m_, n_, d_ = frame_metrics()
            rows.append(m_)
            nl.append(n_)
            op.append(SIMPLE_OPEN[0])
            tip.append(d_)
        for s0 in sfine:
            LG.reset(WB)
            _simple_interp(s0)
            LG.update()
            if SIMPLE_OPEN[0] < 0.3:
                op.append(SIMPLE_OPEN[0])
                tip.append(float(np.linalg.norm(rig_legs.mesh_points(mesh, idx[[ktip]])[0] - co0[ktip])))
        bad = 0
        for k in VW:
            ar = [r[k][0] for r in rows]
            wd = [r[k][1] for r in rows]
            bad += sum(1 for w in wd if w < 0.5 * wd[0])  # ⑯ 막대 — 평균 폭이 다 접힘의 절반 아래
            mx = max(ar)
            bad += max(0, valleys(ar, 0.03 * mx) - 1)
            bad += sum(1 for a0, a1 in zip(ar, ar[1:]) if abs(a1 - a0) > 0.35 * mx)
            bad += sum(1 for i in range(1, len(ar)) if op[i] < 0.3 and wd[i] < wd[0] * 0.98)  # (op · tip 뒤쪽은 접기 쪽 고운 표본)
            imin = int(np.argmin(ar[1:-1])) + 1
            if ar[imin] < min(ar[0], ar[-1]) * 0.97 and op[imin] < 0.5:
                bad += 1
        bad += sum(1 for i in range(1, len(tip)) if op[i] < 0.3 and tip[i] > 0.15 * blen)
        turns = [np.degrees(np.arccos(np.clip((a0 * a1).sum(1), -1, 1))) for a0, a1 in zip(nl, nl[1:])]
        bad += sum(1 for t_ in turns if (t_ > 40).any())
        mt_ = sorted((t_.mean() for t_ in turns), reverse=True)  # 뒤집힘(카드 평균 돌림 합)의 80 % 를 덮는 프레임 다섯 이상
        bad += int(next((k + 1 for k in range(len(mt_)) if sum(mt_[:k + 1]) >= 0.8 * sum(mt_)), 0) < 5)
        return bad, max(float(t_.max()) for t_ in turns), rows
    best = None
    global HAND_STAG
    if mode == "open-first":  # 10 차 손질: 어깨 출발을 늦춤(접기 쪽 뭉치 끝), 손 어긋남도 함께 찾음
        grid = itertools.product((0.05, 0.1, 0.15, 0.2), (0.6, 0.7, 0.85), (0.0,), (0.4, 0.45, 0.6), (0.0, 0.1), (0.9, 1.0), (-25.0, -20.0, 0.0, 20.0, 25.0))
    else:
        grid = ((*g, HAND_STAG) for g in itertools.product((0.0, 0.1, 0.2, 0.35), (0.55, 0.7, 0.85, 1.0), (0.0, 0.1, 0.25), (0.45, 0.6, 0.8, 1.0), (0.0, 0.1), (0.8, 1.0)))
    for g in grid:
        if g[1] <= g[0] + 0.2 or g[3] <= g[2] + 0.2 or g[5] <= g[4] + 0.4:
            continue
        if mode == "open-first" and not (g[2] <= g[0] and g[3] + 0.15 <= g[1]):
            continue
        HAND_STAG = g[6]
        b_, mt, rows = score(g[:6])
        if best is None or (b_, mt) < (best[0], best[1]):
            best = (b_, mt, g, rows)
            print(f"[bird_actions] 단순 보간 찾기({mode or '모두'}): 실패 {b_} · 카드 최대 돌림 {mt:.0f}° · 박자 {g[:6]} · 손 어긋남 {g[6]:.0f}°")
    HAND_STAG = best[2][6]
    SIMPLE[:] = list(best[2][:6])
    for k in VW:
        print(f"[bird_actions] 단순 보간 {best[2]} {k} 넓이 " + " ".join(f"{r[k][0]:.2f}" for r in best[3]) + " · 평균 폭 " + " ".join(f"{r[k][1]:.3f}" for r in best[3]))
    LG.reset(WB)
    base_pose()


def _wing_blend(s_):
    """s 0 = 다 접힘 → 1 = 높이 든 편 날개(접기는 거꾸로): 열쇠 자세 사이를 고르게(구간마다 같은 몫) 마디마다 섞음 —
    두 열쇠만 곧장 섞으니 B → C 사이가 「등 뒤로 수평 널빤지」를 지나고 두 프레임에 몰려 튀어 열렸다(2 차 — 메인)."""
    if SIMPLE or "--simple-search" in argv:
        if "--simple-search" in argv and not _WKEY.get("_searched"):
            _wing_keys()
            _WKEY["_searched"] = True
            if not SIMPLE:
                SIMPLE.extend([0.0, 0.75, 0.0, 0.75])
            _simple_search()
        _simple_interp(s_)
        return
    if WING_TRACK:
        _wing_track(s_)
        return
    K = _wing_keys()
    order = K["_order"]
    s_ = min(1.0, max(0.0, s_))
    cum = K["_cum"]
    i = 0
    while i < len(cum) - 2 and s_ > cum[i + 1]:
        i += 1
    w = (s_ - cum[i]) / max(cum[i + 1] - cum[i], 1e-6)
    CUR_S[0] = (s_, order[i], order[i + 1])
    k0, k1 = K[order[i]], K[order[i + 1]]
    for n, q0 in k0.items():
        pb[n].rotation_mode = "QUATERNION"
        pb[n].rotation_quaternion = q0.slerp(k1[n], w)
    if s_ < 0.35:  # 접힘 몫이 큰 쪽(메인 검사 — 끝이 손목보다 몸에서 먼저 떨어지면 안 됨)
        for sd in ("L", "R"):
            if FEATHER.get(sd):
                _tip_check(sd, prof["wings"][sd][2])


def wkeys(t):
    """열쇠 자세만 한 프레임씩(판정 그림용)."""
    base_pose()
    legs_planted()
    K = _wing_keys()
    order = K["_order"]
    k = K[order[min(len(order) - 1, int(round(t * (len(order) - 1))))]]
    for n, q in k.items():
        pb[n].rotation_mode = "QUATERNION"
        pb[n].rotation_quaternion = q.copy()


# ── 선 날갯짓 11 차(12-03): 기준서 단계 표를 그대로 따름(--wf-spec stages.json — docs/art/rigging-guide.md 「선 날갯짓 — 기준서」) ──
# 과녁 = 단계마다 손목 · 끝 자리(몸 기준, L 의 %). 각은 따라 나온다. 깃 날개는 면 안에서만 접히므로(면 밖으로 꺾으면 깃이 뚫음)
#   ① 팔꿈치 · 손목 접기 각(e · w)을 「어깨 ↔ 끝 길이 · 손목이 그 줄에서 떨어진 자리」가 과녁 세모와 가장 가깝게 고르고(표에서 찾기, 블렌더 계산 없음)
#   ② 접힌 날개를 어깨에서 통째 돌려 끝 방향과 날개 면(법선)을 과녁에 놓는다. 끝 방향은 정확히, 손목은 가장 가깝게.
# 면 법선 = 어깨 · 손목 · 끝 세모의 법선(손목이 앞 가장자리 쪽) — 손목이 줄 위에 있는 편 단계는 「끝 줄 + 몸 축」 면(등 쪽이 윗면)과 섞는다.
# 단계 0 · 15(쉼)은 리그의 쉰 접기를 그대로 잰 값. 단계 사이는 끝 넘지 않는 3 차 보간(끝 방향 · 길이 · 세모 · 면 돌림 각 따로).
WF_SPEC = opt("--wf-spec", "")
WF_LEN = int(opt("--wf-len", "48"))  # 프레임(24 fps 에 2.0 s — 기준서 길이)
WF_FR = [float(x) for x in opt("--wf-frames", "").split(",") if x]  # 단계 16 의 프레임(안 주면 초 × fps)
WF_ROLL = {int(k): float(v) for k, v in (x.split(":") for x in opt("--wf-roll", "").split(",") if x)}  # 단계: 면을 끝 줄 둘레로 더 돌림(도)
WF_WT = [float(x) for x in opt("--wf-weights", "3,1,0.002").split(",")]  # 끝 길이 · 손목 자리 · 관절 각 무게
WF_NECK = float(opt("--wf-neck", "0.7"))  # 숙인 각 가운데 목이 되세우는 몫(머리는 앞을 본 채)
WF_TAIL = float(opt("--wf-tail", "-6"))  # 가장 숙였을 때 꽁지를 몸 축 아래로(도)
WF_TAIL_FAN = float(opt("--wf-tail-fan", "0"))  # 가장 숙였을 때 꽁지 부채 뼈(tail_fan.L/R)를 밖으로 벌리는 각(도) — 기준서 「꽁지는 부채로 펴진다(폭 1.5 ~ 2 배)」.
# 기본 0: blender_rig_bird.py 가 놓은 그대로(TH_fw14 까지)는 tail_fan.L · R 이 한 자리에 겹쳐 위를 보고 무게도 좌우로 안 나뉘어 돌려도 폭이 그대로다(1.33 m → 1.33 m).
# 부채 뼈를 꽁지 뿌리로 옮기고 무게를 쪽마다 가른 메시(blender_tail_fan_fix.py — 번개매 TH_fw15)에서 준다: 20° 에 1.33 → 2.02 m(1.52 배).
# 올림 손 돌림(12 차): 단계: 몫(0 ~ 1) — 그 단계에서 위팔 · 아래팔 · 손의 깃 면을 저마다 「제 뼈 줄과 앞뒤 축을 품은 면」(뒷전이 꽁지 쪽 — 옆에서 넓고
# 앞에서 좁다)으로 굴린다(_wfs_sweep). 면 안 접기만으로는 올림 중간(단계 5 · 6 · 10)의 날개가 앞에서 둥근 주걱 · 옆에서 날이었다(11 차 — 실제와 반대, 검사 13).
# 어깨 · 팔꿈치 · 손목 · 끝 자리는 안 바뀐다. 안 주면 11 차 그대로. 단계 사이는 끝 넘지 않는 3 차 보간 × --wf-sweep-gain(1 넘으면 단계 사이 프레임도 다 굴림).
WF_SWEEP = {int(k): float(v) for k, v in (x.split(":") for x in opt("--wf-sweep", "").split(",") if x)}
WF_SWEEP_GAIN = float(opt("--wf-sweep-gain", "1"))
WF_SWEEP_FAN = float(opt("--wf-sweep-fan", "0"))  # 굴린 몫만큼 둘째깃 부채를 편다(0 ~ 1) — 접힌 부채는 팔꿈치에서 위팔 깃과 겹쳐, 면이 갈라지면 서로 뚫는다
WF_SWEEP_ARM = float(opt("--wf-sweep-arm", "1"))  # 위팔 깃(셋째깃 · 위팔 덮깃)을 굴리는 몫 — 0 이면 아래팔 · 손만
WF_HEAVE = float(opt("--wf-heave", "0.012"))  # 내리칠 때 몸이 오르는 높이(키 비)
WF_HIP_BACK = float(opt("--wf-hip-back", "0.02"))  # 숙일 때 엉덩이를 뒤로(키 비 — 무게중심을 발 위에)
_WFS = {}


def _pchip(xs, ys, x):
    """끝 넘지 않는 3 차 보간(Fritsch–Carlson, 양 끝 기울기 0 — 쉼에서 멈춰 시작 · 끝). ys (n,) 또는 (n, k) → x 에서의 값."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    one = ys.ndim == 1
    if one:
        ys = ys[:, None]
    h = np.diff(xs)
    d = np.diff(ys, axis=0) / h[:, None]
    m = np.zeros_like(ys)
    for i in range(1, len(xs) - 1):
        ok = d[i - 1] * d[i] > 0
        w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
        with np.errstate(divide="ignore", invalid="ignore"):
            m[i] = np.where(ok, (w1 + w2) / (w1 / d[i - 1] + w2 / d[i]), 0.0)
    i = int(np.clip(np.searchsorted(xs, x, side="right") - 1, 0, len(xs) - 2))
    t = min(1.0, max(0.0, (x - xs[i]) / h[i]))
    v = ((2 * t ** 3 - 3 * t ** 2 + 1) * ys[i] + (t ** 3 - 2 * t ** 2 + t) * h[i] * m[i]
         + (-2 * t ** 3 + 3 * t ** 2) * ys[i + 1] + (t ** 3 - t ** 2) * h[i] * m[i + 1])
    return float(v[0]) if one else v


def _rotv(v, ax, th):
    """v(…, 3)를 축 ax 둘레로 th(rad, 퍼짐) — 로드리게스."""
    th = np.asarray(th, float)[..., None]
    return v * np.cos(th) + np.cross(ax, v) * np.sin(th) + ax * (v * ax).sum(-1, keepdims=True) * (1 - np.cos(th))


def _unit(v):
    return v / max(float(np.linalg.norm(v)), 1e-9)


def _wfs_tip(s):
    nm, loc = _WFS["tipb"][s]
    return arm.matrix_world @ (pb[nm].matrix @ loc)


def _wfs_axes():
    """몸 축(지금 자세): 머리축 = spine.001 → neck.001(옆 성분 뺌), 등축 = 그 수직(등 쪽) — wing_path_report 와 같은 뜻."""
    p0, p1 = LG.world_head(prof["spine"][0]), LG.world_head(prof["head"][0])
    b = Vector((0.0, p1.y - p0.y, p1.z - p0.z)).normalized()
    return b, Vector((0.0, b.z, -b.y))


def _wfs_fk(e, w):
    """왼 날개 면 안 접기(아래팔 −e · 손 +w 도, 부채 = 손목 몫) → 손목 · 끝(어깨 기준, 쉰 자세 세계 축, m). e · w 는 퍼지는 배열."""
    G = _WFS
    e, w = np.asarray(e, float), np.asarray(w, float)
    th = G["beta"] * np.clip(w / FOLD_ANG[2], 0, 1) * (1 - G["keep"])
    T1 = G["P0"] + _rotv(G["T0"] - G["P0"], G["nf"], th)
    T2 = G["W0"] + _rotv(T1 - G["W0"], G["az"], np.radians(w))
    T3 = G["E0"] + _rotv(T2 - G["E0"], G["az"], -np.radians(e + 0 * w))
    W3 = G["E0"] + _rotv(G["W0"] - G["E0"], G["az"], -np.radians(e + 0 * w))
    return W3 - G["S0"], T3 - G["S0"]


def _wfs_shape(Wv, Tv):
    """손목 · 끝 벡터 → 어깨 ↔ 끝 길이 d · 손목의 그 줄 위 자리 a · 줄에서 앞 가장자리 쪽으로 떨어진 거리 h."""
    az = _WFS["az"]
    d = np.linalg.norm(Tv, axis=-1)
    c = Tv / np.maximum(d, 1e-9)[..., None]
    a = (Wv * c).sum(-1)
    h = ((Wv - a[..., None] * c) * -np.cross(az, c)).sum(-1)
    return d, a, h


def _wfs_solve(tg, prev=None):
    """과녁 세모(d · a · h, L 단위) · 관절 각(도) → 접기 각 e · w(도). 1° 표에서 찾고 0.05° 로 다듬는다."""
    G = _WFS
    d, a, h, el, wr = tg

    def cost(D, A, Hh, EL, WR, Eg, Wg):
        c = WF_WT[0] * (D - d) ** 2 + WF_WT[1] * ((A - a) ** 2 + (Hh - h) ** 2) + WF_WT[2] * (np.radians(EL - el) ** 2 + np.radians(WR - wr) ** 2)
        if prev is not None:
            c = c + 1e-7 * ((Eg - prev[0]) ** 2 + (Wg - prev[1]) ** 2)
        return c
    C = cost(G["D"], G["A"], G["H"], G["EL"], G["WR"], G["Eg"], G["Wg"])
    i, j = np.unravel_index(int(np.argmin(C)), C.shape)
    es = np.clip(G["Eg"][i, 0] + np.arange(-1, 1.001, 0.05), 0, G["EM"])[:, None]
    ws = np.clip(G["Wg"][0, j] + np.arange(-1, 1.001, 0.05), 0, G["WM"])[None, :]
    C2 = cost(*_wfs_tab(es, ws), es, ws)
    i2, j2 = np.unravel_index(int(np.argmin(C2)), C2.shape)
    return float(es[i2, 0]), float(ws[0, j2])


def _wfs_tab(e, w):
    L_ = _WFS["L"]
    Wv, Tv = _wfs_fk(e, w)
    d, a, h = _wfs_shape(Wv, Tv)
    S0, E0 = _WFS["S0"], _WFS["E0"]

    def ang(u, v):
        return np.degrees(np.arccos(np.clip((u * v).sum(-1) / np.maximum(np.linalg.norm(u, axis=-1) * np.linalg.norm(v, axis=-1), 1e-9), -1, 1)))
    return d / L_, a / L_, h / L_, ang(S0 - E0, Wv + S0 - E0), ang(E0 - S0 - Wv, Tv - Wv)


def _feathers2(s, fh, ff):
    """깃 부채를 관절마다: 첫째깃 · 첫째 덮깃 = 손목 접힌 몫, 둘째깃 · 셋째깃 · 그 덮깃 = 팔꿈치 접힌 몫."""
    for nm, beta, pre, idx in FEATHER[s]:
        keep = FAN_KEEP * (1 + 0.15 * idx)
        pb[nm].rotation_mode = "QUATERNION"
        pb[nm].rotation_quaternion = Quaternion((0, 0, 1), beta * (fh if _FPAR[pre][0] == "hand" else ff) * (1 - keep))
    _lc_pose(s, ff, ff, fh)


def _bone_normal(sd, i):
    """날개 마디 i(0 위팔 · 1 아래팔 · 2 손)의 겉면 법선(월드) — 쉰 편 날개 면 법선(wz)에 그 뼈의 쉰 자세 대비 돌림."""
    nm = prof["wings"][sd][i]
    m3 = arm.matrix_world.to_3x3()
    d = pb[nm].matrix.to_3x3() @ arm.data.bones[nm].matrix_local.to_3x3().inverted()
    return (m3 @ d @ m3.inverted() @ wz(sd)).normalized()


def _wfs_sweep(s, sg, q):
    """올림 손 돌림(--wf-sweep): 위팔 · 아래팔 · 손을 저마다 제 뼈 줄 둘레로 굴려 깃 면을 「그 뼈 줄과 앞뒤 축을 품은 면」으로(몫 q) — 뒷전이 꽁지 쪽.
    어깨 · 팔꿈치 · 손목 · 끝 자리는 그대로다(굴림은 제 줄 둘레, 아래팔 굴림에 딸려 간 끝은 손목에서 가장 짧게 되돌린다).
    손은 접혀 아래팔과 겹칠 때(반대 방향) 아래팔 면과 같은 쪽 법선을 고른다 — 반대쪽을 고르면 손 깃 다발이 180° 뒤집혀 둘째깃을 뚫는다(시험 311 쌍).
    → (위팔 · 아래팔 · 손 굴림 각, 손 무게)."""
    up_b, fore, hand = prof["wings"][s]
    mw = arm.matrix_world
    back = Vector((0.0, 1.0, 0.0))  # 꽁지 쪽(세계 수평 — 앞 카메라가 보는 축)
    sgn = lambda a_, b_, ax_: math.degrees(math.atan2(ax_.dot(a_.cross(b_)), a_.dot(b_)))
    ss = lambda x_: rig_legs.smoothstep(min(1.0, max(0.0, x_)))

    def roll_to(i, axis):
        n_ = _bone_normal(s, i)
        n_ = n_ - axis * n_.dot(axis)
        t_ = axis.cross(back) * sg  # 편 왼 날개(줄 = +X): X × Y = +Z(윗면이 위, 뒷전이 뒤)
        if n_.length < 1e-6 or t_.length < 1e-3:
            return 0.0, 0.0
        return sgn(n_.normalized(), t_.normalized(), axis), ss((t_.length - 0.25) / 0.25)  # 줄이 앞뒤를 향하면 면이 안 정해진다 — 안 굴림
    LG.update()
    S, E, W, T = mw @ pb[up_b].head, mw @ pb[fore].head, mw @ pb[hand].head, _wfs_tip(s)
    uv, fv, hv = (E - S).normalized(), (W - E).normalized(), (T - W).normalized()
    ru, wu = roll_to(0, uv)
    a0 = ru * q * wu * WF_SWEEP_ARM
    if abs(a0) > 1e-3:
        LG.turn(up_b, uv, a0)
        LG.turn(fore, uv, -a0)  # 아래팔은 되돌림 — 위팔 깃(셋째깃 · 덮깃)만 굴린다
    LG.update()
    rf, wf = roll_to(1, fv)
    a1 = rf * q * wf
    if abs(a1) > 1e-3:
        LG.turn(fore, fv, a1)
        LG.update()
        a_, b_ = _wfs_tip(s) - W, T - W
        ax_ = a_.cross(b_)
        if ax_.length > 1e-9:
            LG.turn(hand, ax_.normalized(), math.degrees(a_.angle(b_)))  # 끝을 제자리로(손목에서 가장 짧은 돌림)
    LG.update()
    nf = _bone_normal(s, 1)
    p_ = nf - hv * nf.dot(hv)
    nh = _bone_normal(s, 2)
    nh = (nh - hv * nh.dot(hv)).normalized()
    th = hv.cross(back) * sg
    rh = wh = 0.0
    if th.length > 1e-3 and p_.length > 1e-6:
        d_ = th.normalized().dot(p_.normalized())
        wh = ss((th.length - 0.25) / 0.25) * ss((abs(d_) - 0.2) / 0.3)  # 아래팔 면과 수직에 가까우면(어느 쪽인지 안 정해짐) 안 굴림
        rh = sgn(nh, th.normalized() * (1.0 if d_ >= 0 else -1.0), hv)
        if abs(rh * q * wh) > 1e-3:
            LG.turn(hand, hv, rh * q * wh)
    return ru, rf, rh, wh


def _wfs_init():
    import json
    G = _WFS
    J = json.load(open(WF_SPEC, encoding="utf-8"))
    st = J["stages"]
    K = len(st)
    mw = arm.matrix_world
    LG.reset()
    LG.update()
    up_b, fore, hand = prof["wings"]["L"]
    hb = lambda n: np.array(mw @ arm.data.bones[n].head_local)
    S0, E0, W0 = hb(up_b), hb(fore), hb(hand)
    # 날개 끝 = 쉼(편 메시)에서 어깨에서 가장 먼 손 쪽 정점(blender_wing_path.py 와 같은 정점) — 그 정점을 쥔 깃 뼈로 따라간다
    gi = {g.index: g.name for g in mesh.vertex_groups}
    Bn = arm.data.bones

    def owner(n):
        b = Bn.get(n)
        while b and b.name.split(".")[0] not in ("wing_upper", "wing_fore", "wing_hand"):
            b = b.parent
        return b.name if b else ""
    dom = [gi.get(max(v.groups, key=lambda g_: g_.weight).group, "") if v.groups else "" for v in mesh.data.vertices]
    G["tipb"] = {}
    for s in ("L", "R"):
        sh = hb(prof["wings"][s][0])
        idx = [i for i, n in enumerate(dom) if owner(n) == prof["wings"][s][2]]
        ti = idx[int(np.argmax(np.linalg.norm(REST[idx] - sh, axis=1)))]
        G["tipb"][s] = (dom[ti], Bn[dom[ti]].matrix_local.inverted() @ (mw.inverted() @ Vector(REST[ti])))
        if s == "L":
            T0, tipn = np.array(REST[ti]), dom[ti]
    fe = next((x for x in FEATHER["L"] if x[0] == tipn), None)
    G.update(S0=S0, E0=E0, W0=W0, T0=T0, az=np.array(wz("L")), L=float(np.linalg.norm(T0 - S0)),
             P0=hb(tipn), nf=np.array((mw.to_3x3() @ Bn[tipn].matrix_local.to_3x3() @ Vector((0, 0, 1))).normalized()) if fe else np.array(wz("L")),
             beta=fe[1] if fe else 0.0, keep=FAN_KEEP * (1 + 0.15 * fe[3]) if fe else 0.0, EM=FOLD_ANG[1] * REST_FOLD, WM=FOLD_ANG[2] * REST_FOLD)
    L_ = G["L"]
    G["Eg"], G["Wg"] = np.meshgrid(np.arange(0, G["EM"] + 0.5), np.arange(0, G["WM"] + 0.5), indexing="ij")
    G["D"], G["A"], G["H"], G["EL"], G["WR"] = _wfs_tab(G["Eg"], G["Wg"])
    # 쉰 접기(리그 그대로)를 몸 기준으로 잰다 — 단계 0 · 15
    base_pose()
    wings(fold=REST_FOLD)
    LG.update()
    b, dv = _wfs_axes()
    rh = lambda v: np.array([v.x, -v.dot(b), v.dot(dv)])  # 몸 기준 오른손 축(옆 · 꽁지 쪽 · 등 쪽)
    S = mw @ pb[up_b].head
    Wr, Tr, nr = rh(mw @ pb[hand].head - S) / L_, rh(_wfs_tip("L") - S) / L_, rh(_wing_normal("L"))
    dm, am, hm = np.linalg.norm(Tr), float(Wr @ _unit(Tr)), float(np.linalg.norm(Wr - (Wr @ _unit(Tr)) * _unit(Tr)))
    print(f"[bird_actions] wf-spec: L {L_:.3f} m · 쉰 접기 손목(옆 · 머리축 · 등축 %) {100 * Wr[0]:+.0f} {-100 * Wr[1]:+.0f} {100 * Wr[2]:+.0f} · 끝 {100 * Tr[0]:+.0f} {-100 * Tr[1]:+.0f} {100 * Tr[2]:+.0f}"
          f" · 풀이 표와의 차(끝 길이 · 손목 줄 위 · 줄 밖 % L) {100 * (dm - G['D'][-1, -1]):+.1f} {100 * (am - G['A'][-1, -1]):+.1f} {100 * (hm - abs(G['H'][-1, -1])):+.1f}")
    LG.reset()
    Wb = np.array([[s_["wrist_body"][0], -s_["wrist_body"][1], s_["wrist_body"][2]] for s_ in st])
    Tb = np.array([[s_["tip_body"][0], -s_["tip_body"][1], s_["tip_body"][2]] for s_ in st])
    Wb[0] = Wb[-1] = Wr
    Tb[0] = Tb[-1] = Tr
    dors, caud = np.array([0.0, 0.0, 1.0]), np.array([0.0, 1.0, 0.0])
    sh_, phi, wgts = [], [], []
    for k in range(K):
        c = _unit(Tb[k])
        a = float(Wb[k] @ c)
        l = Wb[k] - a * c
        h = float(np.linalg.norm(l))
        if k in (0, K - 1):
            n, wgt = _unit(nr - (nr @ c) * c), 1.0
        else:
            n = _unit(np.cross(c, -l))
            pri = np.cross(c, caud)
            wgt = rig_legs.smoothstep(min(1.0, max(0.0, (h - 0.04) / 0.10))) if np.linalg.norm(pri) > 0.3 else 1.0
            if wgt < 1.0:
                n = _unit(_unit(pri) * (1 - wgt) + n * wgt)
            if k in WF_ROLL:
                n = _rotv(n, c, math.radians(WF_ROLL[k]))
        u = _unit(dors - (dors @ c) * c)
        phi.append(math.degrees(math.atan2(float(n @ np.cross(c, u)), float(n @ u))))
        wgts.append(wgt)
        # 쉼(0 · 15)의 세모는 풀이 표의 다 접힌 칸 그대로 — 잰 값과 1 % 달라 풀이가 쉰 접기(e · w 최대)에서 2° 벗어났다
        sh_.append((float(G["D"][-1, -1]), float(G["A"][-1, -1]), float(G["H"][-1, -1])) if k in (0, K - 1) else (float(np.linalg.norm(Tb[k])), a, h))
    el = [float(s_["elbow"]) for s_ in st]
    wr = [float(s_["wrist"]) for s_ in st]
    el[0] = el[-1] = float(G["EL"][-1, -1])
    wr[0] = wr[-1] = float(G["WR"][-1, -1])
    fr = WF_FR if len(WF_FR) == K else [s_["t"] * WF_LEN / st[-1]["t"] for s_ in st]
    lean = [60.0 - s_["axis_lean"] for s_ in st]
    mx = max(max(lean), 1e-6)
    hv = {3: 0.0, 4: 1.0, 5: 0.5, 6: 0.0, 7: -0.3, 8: 0.3, 9: 1.0, 10: 0.5, 11: -0.2}
    G.update(fr=fr, Tb=Tb, Wb=Wb, sh=np.array(sh_), phi=np.array(phi), ang=np.stack([el, wr], 1), lean=np.array(lean), leanmax=mx,
             heave=np.array([hv.get(k, 0.0) for k in range(K)]), names=[s_["stage"] for s_ in st],
             swq=np.array([WF_SWEEP.get(k, 0.0) for k in range(K)]))

    def target(f):
        c = _unit(_pchip(fr, Tb, f))
        d, a, h = _pchip(fr, G["sh"], f)
        ph = math.radians(_pchip(fr, G["phi"], f))
        u = _unit(dors - (dors @ c) * c)
        n = math.cos(ph) * u + math.sin(ph) * np.cross(c, u)
        e_, w_ = _pchip(fr, G["ang"], f)
        return c, n, (d, a, h, e_, w_)
    G["target"] = target
    # 프레임마다 차례로 풀기(앞 프레임 곁에서 — 튀지 않게). 처음 = 쉰 접기(e · w 최대)
    sol, prev = [], (G["EM"], G["WM"])
    for f in range(WF_LEN + 1):
        prev = _wfs_solve(target(float(f))[2], prev)
        sol.append(prev)
    G["sol"] = sol
    print(f"[bird_actions] wf-spec: 끝 프레임 풀이 e {sol[-1][0]:.1f}° w {sol[-1][1]:.1f}°(쉰 접기 {G['EM']:.0f} · {G['WM']:.0f}) · 프레임별 e/w " + " ".join(f"{f}:{e_:.0f}/{w_:.0f}" for f, (e_, w_) in enumerate(sol)))
    print("[bird_actions] wf-spec 단계 | f | e° w° | 면 섞기 · 면 각 | 끝 길이 차 · 손목 차(% L, 풀이 값) | 팔꿈치 · 손목 안쪽 각(기준서)")
    for k in range(K):
        c, n, tg = target(fr[k])
        e_, w_ = _wfs_solve(tg, sol[int(round(fr[k]))])
        d2, a2, h2, el2, wr2 = (float(x) for x in _wfs_tab(np.array(e_), np.array(w_)))
        lead = -np.cross(n, c)
        wv = a2 * c + h2 * lead
        print(f"[bird_actions] wf-spec {G['names'][k][:22]:<22} | {fr[k]:5.1f} | {e_:5.1f} {w_:5.1f} | {wgts[k]:.2f} · {phi[k]:+5.0f}° | {100 * (d2 - tg[0]):+5.1f} · {100 * np.linalg.norm(wv - Wb[k]):4.1f} | {el2:.0f}({el[k]:.0f}) · {wr2:.0f}({wr[k]:.0f})")
    return G


def _wfs_pose(t):
    """기준서 선 날갯짓 한 프레임(t 0 ~ 1). 몸(숙임 · 목 · 꽁지 · 오르내림 · 두 발 고정) 먼저, 그 위에 날개."""
    G = _WFS if _WFS else _wfs_init()
    f = t * WF_LEN
    fr = G["fr"]
    lean = _pchip(fr, G["lean"], f)
    base_pose()
    if lean > 1e-4:
        hips = [prof_leg["chain"][0] for prof_leg in LG.legs.values()]
        LG.update()
        h0 = sum((LG.world_head(n) for n in hips), Vector()) / len(hips)
        LG.turn(prof["root"], X, lean)  # + = 앞으로 숙임(엉덩이 관절 둘레가 되게 뿌리를 되옮긴다)
        LG.update()
        h1 = sum((LG.world_head(n) for n in hips), Vector()) / len(hips)
        R0 = (arm.matrix_world @ arm.data.bones[prof["root"]].matrix_local).to_3x3().normalized()
        k_ = lean / G["leanmax"]
        ROOT.location = ROOT.location + R0.inverted() @ (h0 - h1 + Vector((0, WF_HIP_BACK * H * k_, WF_HEAVE * H * _pchip(fr, G["heave"], f))))
        neck(pitch=-lean * WF_NECK)
        tail(pitch=WF_TAIL * k_)
        if WF_TAIL_FAN:
            LG.update()
            mw_ = arm.matrix_world
            for n in TAIL_KIDS:
                if "fan" not in n:
                    continue
                d_ = ((mw_ @ pb[prof["tail"][0]].tail) - (mw_ @ pb[prof["tail"][0]].head)).normalized()  # 꽁지 방향
                a_ = X.cross(d_).normalized()  # 꽁지 면에 수직
                side_ = 1.0 if n.endswith(".L") else -1.0  # 왼쪽 = +X
                sg_ = 1.0 if a_.cross(d_).x * side_ > 0 else -1.0  # 꽁지 끝 쪽이 제 쪽 밖으로 가는 방향
                LG.turn(n, a_, sg_ * WF_TAIL_FAN * k_)
    if f < 1e-6 or f > WF_LEN - 1e-6:
        wings(fold=REST_FOLD)
        legs_planted()
        return
    c, n, tg = G["target"](f)
    i = int(f)
    e, w = G["sol"][i] if abs(f - i) < 1e-6 else _wfs_solve(tg, G["sol"][i])
    LG.update()
    b, dv = _wfs_axes()
    mw = arm.matrix_world
    for s, sg in SIDES:
        up_b, fore, hand = prof["wings"][s]
        _par = arm.data.bones[up_b].parent
        _R = (mw @ pb[_par.name].matrix).to_3x3().normalized()
        _R0 = (mw @ _par.matrix_local).to_3x3().normalized()
        az = ((_R @ _R0.inverted()).to_quaternion() @ wz(s)).normalized()
        LG.turn(fore, az, -sg * e)
        LG.turn(hand, az, sg * w)
        qs = min(float(G["swq"].max()), max(0.0, WF_SWEEP_GAIN * float(_pchip(fr, G["swq"], f)))) if WF_SWEEP else 0.0  # 가장 큰 단계 몫을 넘지 않게
        _feathers2(s, min(1.0, w / G["WM"]), min(1.0, e / G["EM"]) * (1.0 - WF_SWEEP_FAN * qs))
        LG.update()
        S = mw @ pb[up_b].head
        c1 = (_wfs_tip(s) - S).normalized()
        n1 = _wing_normal(s)
        n1 = (n1 - c1 * n1.dot(c1)).normalized()
        wv = lambda v: X * (sg * v[0]) - b * v[1] + dv * v[2]
        c2 = wv(c).normalized()
        n2 = wv(n)
        n2 = (n2 - c2 * n2.dot(c2)).normalized()
        q = (Matrix((c2, n2, c2.cross(n2))).transposed() @ Matrix((c1, n1, c1.cross(n1)))).to_quaternion()
        ax, ang = q.to_axis_angle()
        if abs(ang) > 1e-6:
            LG.turn(up_b, ax, math.degrees(ang))
        if WF_SWEEP:
            sw_ = _wfs_sweep(s, sg, qs)
            if s == "L":
                print(f"[bird_actions] wf-sweep f{f:.1f} 몫 {qs:.2f} · 굴림 위팔 {sw_[0]:+.0f}° · 아래팔 {sw_[1]:+.0f}° · 손 {sw_[2]:+.0f}°(무게 {sw_[3]:.2f})")
    legs_planted()


def wingflap(t):
    """선 날갯짓(땅에서 — 균형 · 위협 · 몸 털기): 두 발 고정, 날개를 쉰 접기에서 펴며 두 번 크게 치고 다시 접는다.
    --wf-spec 을 주면(11 차) 기준서 단계 표를 따른다 — 몸을 앞으로 숙이고 머리를 낮춘다(_wfs_pose). 아래는 그 전(10 차까지)의 길:
    몸은 조금 뒤로 젖혀 세우고(날개 칠 자리), 꽁지를 펼쳐 내린다. 한 번 도는 동안 처음 · 끝 20 % 는 접힘 ↔ 폄."""
    if WF_SPEC and FEATHER["L"]:
        return _wfs_pose(t)
    base_pose()
    OF = OPEN_F if FEATHER["L"] else 0.2
    open_ = rig_legs.smoothstep(min(1.0, t / OF)) * rig_legs.smoothstep(min(1.0, (1 - t) / OF))
    ph = (min(max((t - OF) / (1 - 2 * OF), 0.0), 1.0) * 2) % 1.0
    a, fold = beat(ph) if OF <= t <= 1 - OF else (1.0, 0.0)
    if FEATHER["L"]:
        # 깃 날개: 펴기 · 접기는 open_pose 차례(손목 먼저 들고 팔을 나중에 폄), 치는 동안은 거의 편 채 — 올림에서 손목만 조금(WF_UP_FOLD)
        o = min(1.0, t / OF) if t < 0.5 else min(1.0, (1 - t) / OF)
        o = rig_legs.smoothstep(o) * 0.5 + o * 0.5  # 처음 · 끝만 조금 부드럽게, 가운데는 고르게
        if not (OF <= t <= 1 - OF):
            if VIDEO_PATH:  # 가슴을 먼저 세우고 날개를 그 위에 지음(뒤에 세우면 날개가 가슴과 함께 6° 돌아 손목이 영상 길에서 4 % 벗어났다)
                _flap_body(open_)
                _wing_blend(o)
                return
            _wing_blend(o)
            _flap_body(open_)
            return
        pl, dr, lift, hg = open_pose(o)
        if OF <= t <= 1 - OF:
            hg = 0.0
            pl = WF_UP_FOLD * (fold / max(UP_FOLD, 1e-6))
            dr, lift = 0.0, OPEN_LIFT
            up_ = OPEN_LIFT + FLAP_UP * 0.8 * (a - 1.0) * 0.8  # 위 끝 = 편 끝 자세(이음 없음), 아래 끝 = 40 − 51°
        else:
            up_ = lift
        # 위팔 비틀기는 든 끝(a = 1)에서만 다 — 내려친 아래 끝(a = −1)에서 비틀면 거의 수평인 날개 면이 위 · 아래를 봐 옆에서 날로 섰다(10 차 손질 2)
        tw_ = WF_TWIST * (1.0 - WF_TWIST_FADE * (0.5 - 0.5 * a)) if OF <= t <= 1 - OF else WF_TWIST
        wings(fold=max(pl, dr), plane=pl, drop=dr, up=up_ if OF <= t <= 1 - OF else lift, hinge=hg, swing=WF_SWING, twist=tw_)
        if BLIND and OF <= t <= 1 - OF:  # 치기: 든 끝 · 올림은 다, 내려치는 가운데는 BLIND_DOWN 만(편 끝과 이어짐)
            _blinds(1.0 - (1.0 - BLIND_DOWN) * (math.sin(math.pi * ph / 0.45) if ph < 0.45 else 0.0))
    else:
        wings(fold=REST_FOLD * (1 - open_) + fold * open_, up=FLAP_UP * 0.8 * a * open_ + 10.0 * open_, lag=-10.0 * a * open_)
    _flap_body(open_, a)


def _flap_body(open_, a=1.0):
    for n in prof["spine"]:
        LG.turn(n, X, -6.0 * open_ / len(prof["spine"]))  # 가슴을 조금 들어 세움
    neck(pitch=4.0 * open_)
    tail(pitch=-5.0 * open_)
    root_up(0.01 * H * open_ * max(0.0, a))
    legs_planted()


def glide(t):
    base_pose(ground=False)
    flight_body()
    s = math.sin(2 * math.pi * t)
    wings(fold=0.0, up=8.0 + 2.0 * s, sweep=-4.0)
    root_up(0.30 * H + 0.01 * H * s)
    LG.turn(prof["root"], Y, 5.0 * s)
    neck(pitch=-4.0)
    flight_legs(TUCK)


def death(t):
    """죽기(5 판 2 차, 한 번): 다리를 접어 주저앉고(0 ~ 0.4) 옆(왼쪽)으로 쓰러져 누움(0.3 ~ 0.8), 날개는 쉼 접기에서 바닥 쪽 날개를 조금 펼침,
    목이 늘어짐. 프레임마다 몸 가장 낮은 정점을 땅에 맞춘다(뜨지도 묻히지도 않게).
    다듬기(5 판 3 차): 몸을 굴린 뒤에 발을 디뎌야 한다 — 예전엔 디딘 다음 몸을 굴려 디딘 발이 몸과 함께 돌아 22.6 cm 미끄러졌다(페리톤).
    발은 구르기 0.25 ~ 0.6 사이에 디딘 자세 → 접은 다리로 마디마다 섞어 놓는다(한 프레임에 바뀌면 다리가 튐)."""
    base_pose()
    c = rig_legs.smoothstep(min(1.0, t / 0.4))
    r = rig_legs.smoothstep(min(1.0, max(0.0, (t - 0.3) / 0.5)))
    root_up(-DEATH_CROUCH * HIP * c)  # 주저앉음
    LG.turn(prof["root"], Y, 80.0 * r)  # 몸 왼쪽(+X)으로 굴러 누움
    neck(pitch=25.0 * r)
    wings(fold=REST_FOLD * (1 - DEATH_OPEN * r), up=-10.0 * r * (DEATH_OPEN > 0))
    tail(pitch=-5.0 * r + DEATH_TAIL * r)  # 구를 때 꽁지를 들어 땅을 덜 팜(꽁지가 가장 낮아 몸 · 디딤을 25 cm 들었고 뒷왼발이 닿는 폭 밖으로 끌려 6 cm 미끄러짐 — 7 차)
    LG.update()
    k = rig_legs.smoothstep(min(1.0, max(0.0, (r - DEATH_REL[0]) / (DEATH_REL[1] - DEATH_REL[0]))))  # 발 놓기 0 → 1
    legb = [n for L in LG.legs.values() for n in L["chain"]]
    g = float(REST[:, 2].min()) - DROP
    if k >= 1.0:
        for leg in LG.legs:
            LG.flex(leg, "mid", DEATH_FLEX[0])
            LG.flex(leg, "ank", DEATH_FLEX[1])
            LG.flex(leg, "toe", DEATH_FLEX[2])
        LG.update()
        root_up(g - float(rig_legs.mesh_points(mesh)[:, 2].min()))
        return
    # 디딘 동안: 발 자리(앞뒤 · 옆)는 그대로, 몸이 구르며 발톱 · 날개가 땅을 파면 몸과 디딤 높이를 함께 올린다(발이 들릴 뿐 끌리지 않음)
    lift = 0.0
    for _ in range(3):
        LG.reset(legb)
        legs_planted(lift)
        LG.update()
        if k > 0.0:
            planted = {n: pb[n].rotation_quaternion.copy() for n in legb}
            LG.reset(legb)
            for leg in LG.legs:
                LG.flex(leg, "mid", DEATH_FLEX[0])
                LG.flex(leg, "ank", DEATH_FLEX[1])
                LG.flex(leg, "toe", DEATH_FLEX[2])
            for n in legb:
                pb[n].rotation_quaternion = planted[n].slerp(pb[n].rotation_quaternion, k)
            LG.update()
        dz = g - float(rig_legs.mesh_points(mesh)[:, 2].min())
        if dz <= 1e-4:
            break
        root_up(dz)
        lift += dz
        LG.update()


def foldseq(t):
    """편 날개(메시 자세) → 다 접힘(쉼 접기) 한 번 — 접히는 차례를 보이는 시범 동작(깃 날개 판정 그림용)."""
    base_pose()
    legs_planted()
    if FEATHER["L"]:
        _wing_blend(1.0 - t)  # 편 → 접힘: 펴기 차례를 거꾸로(열쇠 자세 섞기)
    else:
        wings(fold=REST_FOLD * rig_legs.smoothstep(t))
    LG.update()


CUR_S = [None]  # 지금 프레임의 펴기 몫 · 열쇠 구간(_wing_blend 가 적음 — 검사 ④ 「손이 열리기 전」 가림)
MOT = {}  # 동작 → 검사 셋(메인 3 차): 프레임 간 날개 끝 이동 · 꽁지 끝보다 뒤 · 앞에서 옆날


def _motion_metrics(name, f, frames):
    """펴기 · 접기 검사(깃 날개, wingflap · foldseq): ① 이웃 프레임 사이 첫째깃 끝 가운데 이동(cm — 한 프레임 몰림)
    ② 옆에서 깃 끝이 꽁지 끝보다 몸 뒤쪽으로 나간 길이(cm) ③ 앞(−Y 카메라)에서 날개 면이 옆날(면 법선 ⟂ 카메라, 10° 안)인 프레임."""
    if not FEATHER.get("L") or name not in ("wingflap", "foldseq", "idle"):
        return
    LG.update()
    m = MOT.setdefault(name, {"prev": {}, "step": [], "past": 0.0, "edge": [], "pastf": {}, "hang": [], "wide": []})
    fwd, side, up_ = LG.body_axes()
    back = -fwd
    t1 = arm.matrix_world @ pb[prof["tail"][-1]].tail if prof["tail"] else None
    mw = arm.matrix_world
    # ⑤ 좌우 손목 사이 ≥ 어깨 너비(메인 3 차 검토 — 앞 f4 · f5 손목이 가운데로 모여 머리 위 탑 · 후드)
    wr = {sd: mw @ pb[prof["wings"][sd][2]].head for sd in ("L", "R")}
    sh = {sd: mw @ pb[prof["wings"][sd][0]].head for sd in ("L", "R")}
    m["wide"].append(((wr["L"] - wr["R"]).dot(side) / max(1e-6, (sh["L"] - sh["R"]).dot(side)), f))
    # ④ 손이 열리기 전(열쇠 A → B → B2 구간) 첫째깃 끝 높이 ≤ 손목 높이 — 접힌 날개는 손목에 매달려 아래로
    cs = CUR_S[0]
    if cs is not None and VIDEO_PATH and VPATH:
        # ⑦ 손목 높이(어깨 기준) 프레임별 · ⑧ 영상 길과의 차(몸 길이 %) · ⑨ 옆 보기 날개 넓이(깃 뼈 선을 2 cm 칸에 그려 센 칸 수)
        LG.update()
        up_b, fore, hand = prof["wings"]["L"]
        Sw, Ww = mw @ pb[up_b].head, mw @ pb[hand].head
        bc = lambda v: Vector((v.dot(side), v.dot(fwd), v.dot(up_)))
        wr_rel = bc(Ww - Sw)
        tp_rel = bc(_wing_tip("L") - Ww)
        t = VPATH["_t"]
        vw = _lin(VPATH["W"], VPATH["ts"], t)
        vt = _cr(VPATH["T"], VPATH["ts"], t)
        BL = 2.19
        dw = (wr_rel.normalized() * vw.length - vw).length / BL * 100  # 방향 차를 영상 손목 거리에서 잰 길이(몸 길이 %)
        dt = (tp_rel.normalized() - vt).length * tp_rel.length / BL * 100
        cells = set()
        for nm, beta, pre, idx in FEATHER["L"]:
            M = mw @ pb[nm].matrix
            p0 = M.translation
            d_ = (M.to_3x3() @ Vector((0, 1, 0))).normalized() * 4.0 * pb[nm].length
            for q in range(9):
                p = p0 + d_ * (q / 8)
                cells.add((round(p.dot(fwd) / 0.02), round(p.dot(up_) / 0.02)))
        tipS = bc(_wing_tip("L") - Sw)
        vwS = _lin(VPATH["W"], VPATH["ts"], t)
        vtS = _cr(VPATH["TP"], VPATH["ts"], t)
        BL = 2.19
        # ⑧(옆 보기): 앞 · 위 성분만 — 손목은 방향을 영상 손목 거리로, 끝은 어깨 기준 자리를 영상 끝 거리로 맞춰 잼
        # 영상 모양을 모델 길이로: 손목 = 영상 손목 방향 × 모델 어깨 ↔ 손목, 끝 = 그 손목 + 영상 손목 → 끝 방향 × 모델 손목 ↔ 끝
        # (물수리는 몸에 견줘 손이 훨씬 길어 자리를 그대로 견주면 끝이 1 m 넘게 다름 — 10 차)
        Lw, Lt = wr_rel.length, tp_rel.length
        vw_m = vwS.normalized() * Lw
        vt_m = vw_m + (vtS - vwS).normalized() * Lt
        dw = math.hypot(*((wr_rel - vw_m)[1:])) / BL * 100
        dt = math.hypot(*((tipS - vt_m)[1:])) / BL * 100
        tipR = mw @ pb[prof["wings"]["R"][2]].head
        tR = _wing_tip("R")
        shw = (mw @ pb[prof["wings"]["L"][0]].head - mw @ pb[prof["wings"]["R"][0]].head).dot(side)
        tw_ = (_wing_tip("L") - tR).dot(side) / max(shw, 1e-6)
        ang = math.degrees(math.atan2(tipS.z, -tipS.y))  # 옆 보기 어깨 → 끝: 뒤 수평 0, 위 +, 아래 −
        m.setdefault("vp", []).append((f, cs[0], wr_rel.z, dw, dt, len(cells) * 4e-4, ang, tipS.z, tw_, t, Lw, Lt))
    if cs is not None and _WKEY.get("_order") and cs[2] in _WKEY["_order"][:3]:
        # ⑥ A → B2 구간 옆 보기 얇아짐: 깃 면 법선과 몸 옆축의 |cos| — 작으면 옆에서 날개가 날로 보임(7 차)
        for sd in ("L", "R"):
            if FEATHER.get(sd):
                m.setdefault("thin", []).append((abs(_wing_normal(sd).dot(side)), f))
    if cs is not None and _WKEY.get("_order") and cs[2] in _WKEY["_order"][:3]:
        for sd in ("L", "R"):
            tip = _fp_tip(sd)
            if tip is not None:
                m["hang"].append(((tip - wr[sd]).dot(up_) * 100, f))
    for sd in ("L", "R"):
        tip = _fp_tip(sd)
        if tip is None:
            continue
        if sd in m["prev"]:
            m["step"].append(((tip - m["prev"][sd]).length * 100, f))
        m["prev"][sd] = tip.copy()
        if t1 is not None:
            for nm, beta, pre, idx in FEATHER[sd]:
                if pre in ("fp", "fs", "ft"):
                    M = arm.matrix_world @ pb[nm].matrix
                    pt = M.translation + (M.to_3x3() @ Vector((0, 1, 0))).normalized() * 4.0 * pb[nm].length
                    pv = (pt - t1).dot(back) * 100
                    m["past"] = max(m["past"], pv)
                    m["pastf"][f] = max(m["pastf"].get(f, -1e9), pv)
        M = (arm.matrix_world @ pb[FEATHER[sd][0][0]].matrix).to_3x3()
        nrm = (M @ Vector((0, 0, 1))).normalized()
        if abs(nrm.dot(Vector((0, 1, 0)))) < math.sin(math.radians(10)):
            m["edge"].append(f)


def make(name, frames, fn, loop=True):
    CUR_ACT[0] = name
    arm.animation_data.action = None
    poses = []
    for f in range(frames + 1):
        LG.reset()
        CUR_S[0] = None
        fn((f % frames) / frames if loop else f / frames)
        LG.update()
        _motion_metrics(name, f, frames)
        poses.append(({n: pb[n].rotation_quaternion.copy() for n in ALL}, ROOT.location.copy()))
    act = bpy.data.actions.new(name)
    arm.animation_data.action = act
    for f, (qs, loc) in enumerate(poses):
        for n in ALL:
            pb[n].rotation_quaternion = qs[n]
            pb[n].keyframe_insert("rotation_quaternion", frame=f)
        ROOT.location = loc
        ROOT.keyframe_insert("location", frame=f)
    act.use_fake_user = True
    arm.animation_data.action = None
    print(f"[bird_actions] {name}: {frames} 프레임 = {frames / FPS:.2f} s")
    if name in MOT:
        m = MOT[name]
        st = sorted(m["step"], reverse=True)
        mean = sum(x for x, _ in st) / max(1, len(st))
        print(f"[bird_actions] {name}: 검사 ① 프레임 간 첫째깃 끝 이동 최대 {st[0][0]:.1f} cm(f{st[0][1]}) · 평균 {mean:.1f} cm · 최대 ÷ 평균 {st[0][0] / max(mean, 1e-6):.1f}"
              f" · 위 다섯 {[f'{x:.0f}@f{g}' for x, g in st[:5]]}")
        print(f"[bird_actions] {name}: 검사 ② 깃 끝이 꽁지 끝보다 뒤 최대 {m['past']:.1f} cm · ③ 앞에서 옆날 프레임 {sorted(set(m['edge']))}")
        pf = m["pastf"]
        print(f"[bird_actions] {name}: 검사 ② 프레임별(cm) " + " ".join(f"f{g}:{pf[g]:.0f}" for g in sorted(pf)))
        hg = [x for x in m["hang"] if x[0] > 0]
        print(f"[bird_actions] {name}: 검사 ④ 손 열기 전 끝이 손목보다 높음 {len(hg)} / {len(m['hang'])} — "
              + (f"가장 큰 {max(hg)[0]:.1f} cm · 프레임 {sorted(set(g for _, g in hg))}" if hg else "0"))
        vp = m.get("vp", [])
        if vp:
            opening = name == "wingflap"
            seq = [x for x in vp if (x[0] <= frames * OPEN_F + 1e-6)] if opening else vp
            drops = [b_[0] for a_, b_ in zip(seq, seq[1:]) if ((b_[2] < a_[2] - 0.005) if opening else (b_[2] > a_[2] + 0.005))]
            print(f"[bird_actions] {name}: 검사 ⑦ 펴는 동안 손목 높이가 준 프레임(접기는 오른 프레임) {drops} · 손목 높이(cm) " + " ".join(f"f{x[0]}:{x[2] * 100:.1f}" for x in seq))
            print(f"[bird_actions] {name}: 검사 ⑧ 옆 보기 영상 길과의 차(몸 길이 %) — " + " ".join(f"f{x[0]}:손목 {x[3]:.1f}·끝 {x[4]:.1f}" for x in seq))
            ar_ = [(x[0], x[5]) for x in seq]
            rev = name != "wingflap"
            sq = list(reversed(seq)) if rev else seq  # 접기는 거꾸로 보면 펴기
            angs = [(x[0], x[6]) for x in sq]
            back = [g2 for (g1, a1), (g2, a2) in zip(angs, angs[1:]) if a2 < a1 - 1.0]
            print(f"[bird_actions] {name}: 검사 ⑩ 옆 보기 어깨 → 끝 각(뒤 수평 0, 위 +) " + " ".join(f"f{g}:{a:.0f}" for g, a in angs) + f" · 되돌아간 프레임 {back}")
            t0_ = 10.8
            hz = [(x[0], x[7]) for x in sq if x[9] >= t0_]
            mx, drop = -9.0, []
            for g, z_ in hz:
                if z_ < mx - 0.03 * 2.19:
                    drop.append(g)
                mx = max(mx, z_)
            print(f"[bird_actions] {name}: 검사 ⑪ 펴기 시작(영상 10.8 s) 뒤 끝 높이가 3 % 넘게 준 프레임 {drop}")
            # 처음 · 끝 섞기와, 끝이 어깨보다 20 cm 넘게 아래(접힌 날개 끝이 꽁지 뒤에서 엇갈린 채 — 쉰 자세 그대로)인 프레임은 뺌.
            # 이 검사는 끝이 머리 위 · 몸 앞에서 모이는 「탑」을 잡는 것(메인 8 차 f6)
            mid_ = [x for x in sq if 0.08 < x[1] < 0.92 and x[7] > -0.20]
            print(f"[bird_actions] {name}: 검사 ⑤끝 앞 보기 좌우 끝 사이 ÷ 어깨 너비 1 아래 프레임(처음 · 끝 섞기 뺌) {[x[0] for x in mid_ if x[8] < 1.0]} · 가장 작은 {min((x[8] for x in mid_), default=9):.2f}")
            if os.environ.get("VP_DBG"):
                print(f"[bird_actions] {name}: 길이(손목 · 손목→끝 m) " + " ".join(f"f{x[0]}:{x[10]:.2f}/{x[11]:.2f}" for x in seq))
            big = [x[0] for x in seq if max(x[3], x[4]) > 6.0]
            print(f"[bird_actions] {name}: 검사 ⑧ 6 % 넘는 프레임 {big}")
            print(f"[bird_actions] {name}: 영상 시각 " + " ".join(f"f{x[0]}:{x[9]:.2f}" for x in seq))
            sud = [g2 for (g1, a1), (g2, a2) in zip(ar_, ar_[1:]) if a2 < a1 * 0.75]
            print(f"[bird_actions] {name}: 검사 ⑨ 옆 보기 날개 넓이(m²) " + " ".join(f"f{g}:{a:.2f}" for g, a in ar_) + f" · 앞 프레임보다 25 % 넘게 준 프레임 {sud}")
        th = sorted(m.get("thin", []))
        if th:
            print(f"[bird_actions] {name}: 검사 ⑥ A → B2 옆 보기 면 |cos(법선, 옆축)| 가장 작은 {th[0][0]:.2f}(f{th[0][1]}) · 0.5 아래 프레임 {sorted(set(g for x, g in th if x < 0.5))}")
        wd = sorted(m["wide"])
        nar = sorted(set(g for x, g in wd if x < 1.0))
        print(f"[bird_actions] {name}: 검사 ⑤ 손목 사이 ÷ 어깨 너비 가장 작은 {wd[0][0]:.2f}(f{wd[0][1]}) · 1 아래 프레임 {nar}")
    if name in TIPCHK:
        c = TIPCHK[name]
        print(f"[bird_actions] {name}: 접힘 > 0.7 프레임 {c[0]} 중 첫째깃 끝이 손목보다 몸 축에서 먼 프레임 {c[1]}(가장 큰 차 {c[2] * 100:.1f} cm)")
    return act


# --flight-fold "내림,끝 옆": flap · glide 를 구울 때만 쓰는 --fold-drop · --tip-side 값. 쉰 접힘을 고쳐도(12 차 — 내림 110 → 30) 나는 동작의 키가 안 바뀌게
# (올림에서 반쯤 접을 때 내림 몫이 쓰인다 — 나는 동작은 따로 검토한 뒤 고친다). 안 주면 쉰 접힘과 같은 값.
_FLT_FOLD = [float(x) for x in opt("--flight-fold", "").split(",") if x]
_REST_FOLD_VALS = (FOLD_DROP, TIP_SIDE)


def _use_flight_fold(on):
    global FOLD_DROP, TIP_SIDE
    FOLD_DROP, TIP_SIDE = ((_FLT_FOLD[0], _FLT_FOLD[1] if len(_FLT_FOLD) > 1 else TIP_SIDE) if on and _FLT_FOLD else _REST_FOLD_VALS)
    _LC_ON[0] = 0.0 if on and _FLT_FOLD else 1.0


made = []
for a in ACTIONS:
    if a == "walk":
        g = rig_legs.plan_gait(LG, "walk2", float(opt("--walk-speed", str(60.0 * H))) / 100.0, FPS, HIP)
        PLAN["walk2"] = g
        made.append(make("walk", g["frames"], walk))
        print(f"[bird_actions] walk: 땅 속도 {g['v'] * 100:.0f} cm/s · 디딤 {g['stance'] * 100:.1f} cm(닿는 폭 {g['width'] * 100:.1f}) — 종 데이터 이 속도에서 1 배")
    elif a == "wkeys":
        made.append(make("wkeys", len(_wing_keys()["_order"]) - 1, wkeys, loop=False))
    elif a == "hop":
        v = float(opt("--hop-speed", "25")) / 100.0
        frames = int(opt("--hop-frames", "12"))
        HOP.update(stance=v * (0.45 * frames / FPS), lift=0.07 * H, height=0.09 * H, frames=frames, v=v)  # 키 기준 — 엉덩이 기준(0.11 m)은 발이 6 mm 만 떠 검사가 공중도 디딤으로 셌다
        made.append(make("hop", frames, hop))
        print(f"[bird_actions] hop: 땅 속도 {v * 100:.0f} cm/s · 한 깡충 {v * frames / FPS * 100:.1f} cm · 주기 {frames / FPS:.2f} s — rig_check --speed hop={v * 100:.0f}")
    elif a == "idle":
        made.append(make("idle", 48, idle))
    elif a == "flap":
        _use_flight_fold(True)
        made.append(make("flap", max(8, int(round(2 * FPS / FLAP_HZ))), flap))
        _use_flight_fold(False)
    elif a == "wingflap":
        made.append(make("wingflap", WF_LEN if WF_SPEC and FEATHER["L"] else 36, wingflap))
    elif a == "death":
        made.append(make("death", 36, death, loop=False))
    elif a == "glide":
        _use_flight_fold(True)
        made.append(make("glide", 48, glide))
        _use_flight_fold(False)
    elif a == "foldseq":
        made.append(make("foldseq", 24, foldseq, loop=False))
    else:
        raise SystemExit(f"모르는 동작 {a}")
for tr in list(arm.animation_data.nla_tracks):
    arm.animation_data.nla_tracks.remove(tr)
for act in made:
    tr = arm.animation_data.nla_tracks.new()
    tr.name = act.name
    tr.strips.new(act.name, 0, act)
LG.reset()
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=True, export_animation_mode="ACTIONS")
print(f"[bird_actions] 저장 {DST} — 동작 {[a.name for a in made]}")
