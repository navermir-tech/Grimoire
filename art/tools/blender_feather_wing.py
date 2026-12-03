"""깃 날개 생성기 — 한 장으로 붙은 Tripo 날개 판을 접히게 설계한 깃 카드로 바꾼다(docs/art/rigging-guide.md 「날개 접기 — 실제 새」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_feather_wing.py -- <리깅.glb> <결과.glb>
        [--primaries 10] [--secondaries 10] [--tertials 3] [--overlap 1.7] [--layer 0.004] [--shape raptor|round] [--debug <그림.png>]

사용자 지적(12-02 「날개를 구겨서 접는게 아니고… 진짜 생물들의 날개 접는걸 학습좀 해봐」)과 조사(공유 노트 wingfold-summary.md):
실제 날개는 접힐 때 깃이 휘지 않고 이웃 깃 밑으로 미끄러져 겹침이 커진다(위에서 본 쌓임 = 안쪽이 위: 셋째깃 > 덮깃 > 둘째깃 > 첫째깃,
가장 바깥 첫째깃이 맨 아래). 깃 밑동 탄성 조직이 손목 각에 거의 1 차로 부채 전체를 펴고 모은다(Matloff 2020). 한 장 판은 겹칠 수 없어
면적이 남는 만큼 구겨진다 → 판의 뒤쪽(깃 부분)을 지우고 깃 카드로 바꾼다.

1. 날개 정점(wing_* 무게가 가장 큰)을 쪽마다 모아 날개 면(주성분 — 법선은 위)과 면 안 축(어깨 → 날개 끝 u, 뒤쪽 v)을 잡는다.
2. 원래 날개 겉면 BVH(UV 옮기기용)를 만든 뒤, 뼈 선보다 뒤(v > 앞 띠 폭)에 있는 날개 정점의 면을 지운다 — 뼈 위 · 앞 띠(팔 살 · 작은 덮깃)는 몸에 남긴다.
   지운 자리 열린 고리는 날개 길이 방향으로 두 사슬로 나눠 같은 자리끼리만 삼각으로 잇는다(지퍼 — 통째 n 각형은 접을 때 긴 부채로 늘었다).
   어깨 관절보다 몸 쪽 정점의 날개 무게는 날개 길이 6 % 폭으로 줄여 가슴으로 옮긴다(접을 때 옆구리 살갗이 끌려 찢어졌다).
3. 깃 카드: 첫째깃(손 — 손목 → 끝, 뒤에서 바깥으로 부채), 둘째깃(아래팔 — 팔꿈치 → 손목, 뒤로), 셋째깃(위팔 끝 — 뒤 · 안으로),
   큰 덮깃(첫째깃 · 둘째깃 밑동 위 — 길이 0.42 배) · 가운데 덮깃(0.24 배). 길이는 원래 날개 정점 구름이 그 방향으로 뻗은 끝까지.
   카드 = 밑동이 좁고 끝이 둥근(맹금) 또는 더 둥근(round) 판, 두께 몇 mm 의 두 면(위 · 아래), 날개 면에 놓되 층마다 법선으로 띄움(안쪽 깃이 위).
4. UV: 카드 정점마다 원래 날개 겉면의 가장 가까운 점 UV(무게중심 보간) — 같은 텍스처 · 재질 그대로.
5. 뼈: 카드마다 밑동 뼈 하나(가중치 1), 부모 = 손(첫째깃 · 첫째 덮깃) · 아래팔(둘째깃 · 둘째 덮깃) · 위팔(셋째깃). 뼈 롤은 날개 면 법선(로컬 Z) —
   접기는 깃 뼈를 로컬 Z 둘레로만 돌려(부채 닫기) 층이 그대로라 깃끼리 뚫지 않는다(동작 스크립트 blender_bird_actions.py 「깃 부채」).
"""
import math
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]


def opt(n, d):
    return argv[argv.index(n) + 1] if n in argv else d


NP = int(opt("--primaries", "10"))
NS = int(opt("--secondaries", "10"))
NT = int(opt("--tertials", "4"))
FP_FAN = float(opt("--fp-fan", "72"))
HAND_ROOT = float(opt("--hand-root", "0.5"))  # 첫째깃 밑동이 놓이는 손 뼈 몫(손목 0 → 손 뼈 끝 1)  # 첫째깃 부채 폭(도, 가장 안쪽 12° 에서)
FP_ASPECT = float(opt("--fp-aspect", "0"))  # 첫째깃 카드 폭 ÷ 길이 아래 한도(0 = 간격 × 겹침 그대로)
ARM_FRAC = [float(x) for x in opt("--arm-frac", "").split(",") if x]  # 종별 팔 마디 자리: 팔꿈치 · 손목 · 손 끝을 어깨 → 날개 끝 꺾은선 길이 몫으로(맹금 0.22,0.48,0.66 — 비우면 맞춤 그대로)
FT0 = float(opt("--tertial-start", "0.2"))  # 셋째깃이 시작하는 위팔 자리(어깨 0 → 팔꿈치 1). 0.55 는 편 날개 겨드랑이에 틈(v9)
OVERLAP = float(opt("--overlap", "1.7"))   # 카드 폭 = 이웃 간격 × 이 값(겹침)
LAYER = float(opt("--layer", "0.004"))      # 층 간격(날개 길이 비) — 위 · 아래 깃 사이 법선 거리
SHAPE = opt("--shape", "raptor")
DEBUG = opt("--debug", "")
THICK = float(opt("--thick", "0.0008"))  # 날개 길이 비 — 카드 두께(가장자리 벽까지 닫은 판 — 0.0015 는 근접에서 종이처럼 얇았다)
BAKE = "--no-bake" not in argv  # 깃 카드 전용 텍스처를 원래 날개 겉면에서 구움(재질 슬롯 Feathers) — 끄면 원래 아틀라스 UV 를 그대로 집음
TEX = int(opt("--tex", "2048"))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
for o in [o for o in bpy.data.objects if o.type == "MESH" and len(o.data.vertices) < 200]:
    bpy.data.objects.remove(o, do_unlink=True)
mesh = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
me = mesh.data
BODY, WREF = opt("--body", ""), opt("--wingref", "")
CLEAN = bool(BODY and WREF)
WREF_OBJ = {}
if CLEAN:
    # 깨끗한 몸 입력(생물 3D blender_wing_detach.py — 날개를 통째로 떼고 어깨를 닫은 몸 + 편 날개 겉면 WingRef_L/R_top/_bot, 같은 좌표):
    # 리깅된 옛 몸(날개 붙은 것)에서 무게만 옮기고, 판 지우기 · 지퍼 막기가 필요 없다. 날개 면 · 깃 길이 · 텍스처는 wingref 에서.
    M0 = mesh
    _before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=BODY)
    _new = [o for o in bpy.data.objects if o not in _before]
    B_ = max((o for o in _new if o.type == "MESH"), key=lambda o: len(o.data.vertices))
    for o in _new:
        if o is not B_:
            bpy.data.objects.remove(o, do_unlink=True)
    _mw = B_.matrix_world.copy()
    B_.parent = None
    B_.matrix_world = _mw
    for g in M0.vertex_groups:
        if g.name not in B_.vertex_groups:
            B_.vertex_groups.new(name=g.name)
    _dt = B_.modifiers.new("dt", "DATA_TRANSFER")
    _dt.object = M0
    _dt.use_vert_data = True
    _dt.data_types_verts = {"VGROUP_WEIGHTS"}
    _dt.vert_mapping = "POLYINTERP_NEAREST"
    _dt.layers_vgroup_select_src = "ALL"
    _dt.layers_vgroup_select_dst = "NAME"
    _dt.use_object_transform = True
    bpy.context.view_layer.objects.active = B_
    for o in bpy.context.view_layer.objects:
        o.select_set(o is B_)
    bpy.ops.object.modifier_apply(modifier=_dt.name)
    # 옛 몸의 날개 무게(팔 · 깃 판)는 깨끗한 몸에 오면 어깨 고리 둘레만 — 그대로 두고 아래 「어깨 안쪽 무게」가 몸 쪽을 덜어 냄
    _mw = B_.matrix_world.copy()
    B_.parent = arm
    B_.matrix_world = _mw
    _am = B_.modifiers.new("Armature", "ARMATURE")
    _am.object = arm
    _before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=WREF)
    for o in [o for o in bpy.data.objects if o not in _before]:
        if o.type == "MESH" and o.name.startswith("WingRef_"):
            WREF_OBJ[o.name] = o
        else:
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.objects.remove(M0, do_unlink=True)
    mesh, me = B_, B_.data
    print(f"[feather] 깨끗한 몸 {len(me.vertices)} 정점(무게 옮김) · wingref {sorted(WREF_OBJ)}")
    # 어깨 관절을 몸 겉면 바로 안으로: 옛 맞춤은 날개 붙은 메시(옆구리 판까지)로 어깨를 잡아, 날개를 뗀 몸에서는 관절이 겉면 밖
    # 10 ~ 15 cm 에 떠 접힌 날개가 옆구리에서 떨어져 섰다(v9 시범 앞 보기). 바깥에서 몸 쪽으로 쏘아 맞은 겉면에서 날개 길이 4 % 안으로
    from mathutils.bvhtree import BVHTree as _BT
    _bmb = bmesh.new()
    _bmb.from_mesh(me)
    _bmb.transform(B_.matrix_world)
    _bt = _BT.FromBMesh(_bmb)
    _bmb.free()
    bpy.context.view_layer.objects.active = arm
    for o in bpy.context.view_layer.objects:
        o.select_set(o is arm)
    bpy.ops.object.mode_set(mode="EDIT")
    _ainv = arm.matrix_world.inverted()
    for _s in ("L", "R"):
        _eb = arm.data.edit_bones[f"wing_upper.{_s}"]
        _S0 = arm.matrix_world @ _eb.head
        _T0 = arm.matrix_world @ arm.data.edit_bones[f"wing_hand.{_s}"].tail
        _hit, _nrm, _, _dist = _bt.find_nearest(_S0)  # 어깨 높이에서는 옆으로 쏘면 몸을 비껴감(가슴이 앞에 있음) — 가장 가까운 겉면
        if _hit is not None and (_S0 - _hit).dot(_nrm) > 0.0:
            _new = _hit - _nrm * 0.04 * (_T0 - _S0).length
            _eb.head = _ainv @ _new
            print(f"[feather] {_s}: 어깨 관절 {tuple(round(c, 3) for c in _S0)} → {tuple(round(c, 3) for c in _new)}(겉면까지 {_dist * 100:.1f} cm)")
    if ARM_FRAC:
        # 팔 마디 비율(4 차 — 메인 (나)): 맞춤은 팔꿈치 · 손목을 날개 뿌리 ↔ 끝의 35 · 60 % 에 두고 어깨를 몸 안 22 cm 로 넣어 위팔 1.03 m ·
        # 아래팔 0.51 m(1.7 배 거꾸로)가 됐다 — 손목을 들 때마다 팔꿈치가 솟았다. 실제 맹금(흰머리수리 위팔 : 자뼈 : 손 ≈ 1 : 1.15 : 0.8,
        # 편 날개에서 손목이 어깨 ↔ 날개 끝의 절반 안팎)대로 어깨 → 날개 끝(wingref 에서 가장 먼 점) 꺾은선 위 길이 몫에 팔꿈치 · 손목 · 손 끝을 다시 둔다
        for _s in ("L", "R"):
            _up, _fo, _ha = (arm.data.edit_bones[f"{k}.{_s}"] for k in ("wing_upper", "wing_fore", "wing_hand"))
            _S = arm.matrix_world @ _up.head
            _P = [o.matrix_world @ vv.co for k_, o in WREF_OBJ.items() if k_.startswith(f"WingRef_{_s}_") for vv in o.data.vertices]
            _tip = max(_P, key=lambda q: (q - _S).length) if _P else arm.matrix_world @ _ha.tail
            _poly = [_S, arm.matrix_world @ _fo.head, arm.matrix_world @ _ha.head, _tip]
            _seg = [(_poly[i + 1] - _poly[i]).length for i in range(3)]
            _tot = sum(_seg)

            def _at(f_):
                d_ = f_ * _tot
                for i in range(3):
                    if d_ <= _seg[i] or i == 2:
                        return _poly[i].lerp(_poly[i + 1], min(1.0, d_ / max(_seg[i], 1e-9)))
                    d_ -= _seg[i]
            _E, _W, _H = (_ainv @ _at(f_) for f_ in ARM_FRAC)
            _old = {n_: (arm.data.edit_bones[n_].head.copy(), arm.data.edit_bones[n_].tail.copy()) for n_ in (f"wing_sec.{_s}", f"wing_prim.{_s}") if n_ in arm.data.edit_bones}
            _oE, _oW = _fo.head.copy(), _ha.head.copy()
            _up.tail = _E
            _fo.head, _fo.tail = _E, _W
            _ha.head, _ha.tail = _W, _H
            for n_, (h_, t_) in _old.items():
                eb_ = arm.data.edit_bones[n_]
                nh_ = _E if n_.startswith("wing_sec") else _W
                eb_.head, eb_.tail = nh_, nh_ + (t_ - h_)
            print(f"[feather] {_s}: 팔 마디 몫 {ARM_FRAC} — 위팔 {(_E - _ainv @ _S).length:.2f} · 아래팔 {(_W - _E).length:.2f} · 손 {(_H - _W).length:.2f} m"
                  f"(예전 위팔 {(_oE - _ainv @ _S).length:.2f} · 아래팔 {(_oW - _oE).length:.2f}), 어깨 → 날개 끝 {_tot:.2f} m")
    bpy.ops.object.mode_set(mode="OBJECT")
if BAKE and CLEAN:
    # 굽기 원본 = wingref 넷을 합친 사본(윗면 카드는 위에서 _top 이, 아랫면은 아래에서 _bot 이 먼저 맞음)
    _cp = []
    for o in WREF_OBJ.values():
        c_ = o.copy()
        c_.data = o.data.copy()
        bpy.context.scene.collection.objects.link(c_)
        _cp.append(c_)
    bpy.context.view_layer.objects.active = _cp[0]
    for o in bpy.context.view_layer.objects:
        o.select_set(o in _cp)
    bpy.ops.object.join()
    HI = _cp[0]
    HI.name = "FeatherBakeSource"
elif BAKE:
    HI = mesh.copy()
    HI.data = me.copy()
    HI.name = "FeatherBakeSource"
    for m_ in list(HI.modifiers):
        HI.modifiers.remove(m_)
    HI.parent = None
    HI.matrix_world = mesh.matrix_world.copy()
    bpy.context.scene.collection.objects.link(HI)
MW = mesh.matrix_world
AW = arm.matrix_world
V = np.array([MW @ v.co for v in me.vertices])
gname = {g.index: g.name for g in mesh.vertex_groups}
dom = []
for v in me.vertices:
    if v.groups:
        e = max(v.groups, key=lambda e: e.weight)
        dom.append(gname[e.group])
    else:
        dom.append("")
dom = np.array(dom, dtype=object)
uvl = me.uv_layers.active.data


def bhead(n):
    return Vector(AW @ arm.data.bones[n].head_local)


def btail(n):
    return Vector(AW @ arm.data.bones[n].tail_local)


cards = []  # (side, name, parent, base(Vector), dir(Vector), length, width, layer_offset, normal)
FS_MEAN = {}
LEAD = {}  # 쪽 → (u 칸, 앞 가장자리 v) — 팔 관 쐐기
ARM = {}  # 쪽 → (사슬 점들, n, u, v, span) — 팔 관 · 작은 덮깃
del_faces = set()
for s, sg in (("L", 1), ("R", -1)):
    S0, E0, W0, T0 = bhead(f"wing_upper.{s}"), bhead(f"wing_fore.{s}"), bhead(f"wing_hand.{s}"), btail(f"wing_hand.{s}")
    wmask = np.array([d.startswith("wing") and d.endswith("." + s) for d in dom])
    if CLEAN:
        wmask = np.zeros(len(dom), dtype=bool)  # 몸에는 지울 날개 판이 없다
        P = np.array([o.matrix_world @ vv.co for k_, o in WREF_OBJ.items() if k_.startswith(f"WingRef_{s}_") for vv in o.data.vertices])
    else:
        P = V[wmask]
    c = P.mean(0)
    n = np.linalg.svd(P - c, full_matrices=False)[2][-1]
    n = Vector(n if n[2] >= 0 else -n).normalized()
    if opt("--plane-fit", "front" if CLEAN else "all") == "front":
        # 앞쪽(뼈 선 앞 + 날개 길이 10 % 뒤까지)만으로 면을 다시 잼 — 처진 뒤 깃 끝이 면을 끌어 앞 가장자리가 면 아래 25 cm(위 보기 앞 띠)
        u0 = (T0 - S0)
        u0 = (u0 - n * u0.dot(n)).normalized()
        v0 = n.cross(u0).normalized()
        if v0.y < 0:
            v0 = -v0
        Q0 = P - np.array(S0)
        pu0, pv0 = Q0 @ np.array(u0), Q0 @ np.array(v0)
        bvs = np.interp(pu0, [(p_ - S0).dot(u0) for p_ in (S0, E0, W0, T0)], [(p_ - S0).dot(v0) for p_ in (S0, E0, W0, T0)])
        Pf = P[pv0 < bvs + 0.10 * (T0 - S0).length]
        if len(Pf) > 50:
            n = np.linalg.svd(Pf - Pf.mean(0), full_matrices=False)[2][-1]
            n = Vector(n if n[2] >= 0 else -n).normalized()
    u = (T0 - S0)
    u = (u - n * u.dot(n)).normalized()
    v = n.cross(u).normalized()
    if v.y < 0:  # v 는 뒤(+Y — 꽁지 쪽)
        v = -v
    span = (T0 - S0).length
    # 날개 정점의 면 안 좌표(어깨 기준)
    Q = P - np.array(S0)
    pu, pv = Q @ np.array(u), Q @ np.array(v)

    def bone_v(pu_):  # 그 u 에서 뼈 선의 v
        pts = [S0, E0, W0, T0]
        us = [(p - S0).dot(u) for p in pts]
        vs = [(p - S0).dot(v) for p in pts]
        return np.interp(pu_, us, vs)

    # 뼈 선보다 앞 띠 폭(날개 길이 3 %) 넘게 뒤에 있는 날개 정점 = 깃 판 → 지움
    behind = pv > bone_v(pu) + 0.03 * span
    idx_all = np.where(wmask)[0]
    cut_v = set() if CLEAN else set(idx_all[behind].tolist())
    for p in me.polygons:
        if all(i in cut_v for i in p.vertices):
            del_faces.add(p.index)

    def reach(base, d, band):
        """원래 날개 정점 구름이 base 에서 d 방향(면 안)으로 뻗은 끝까지 거리."""
        b = np.array(base) - np.array(S0)
        bu, bv = b @ np.array(u), b @ np.array(v)
        du, dv = d.dot(u), d.dot(v)
        rel_u, rel_v = pu - bu, pv - bv
        along = rel_u * du + rel_v * dv
        perp = np.abs(-rel_u * dv + rel_v * du)
        m = (perp < band) & (along > 0)
        return float(along[m].max()) if m.any() else 0.0

    def inplane(ang_from_v):  # v(뒤)에서 u(바깥)로 ang 도 돌린 면 안 방향
        a = math.radians(ang_from_v)
        return (v * math.cos(a) + u * math.sin(a)).normalized()

    hand_len, fore_len, up_len = (T0 - W0).length, (W0 - E0).length, (E0 - S0).length
    print(f"[feather] {s}: 뼈 길이 위팔 {up_len:.2f} · 아래팔 {fore_len:.2f} · 손(손목 → 손 뼈 끝) {hand_len:.2f} m · 어깨 → 손 뼈 끝 {span:.2f}")
    # 층(법선 방향 띄움): 위에서 본 차례 — 셋째깃 > 덮깃(가운데 > 큰) > 둘째깃(안쪽이 위) > 첫째깃(안쪽이 위)
    L = LAYER * span
    groups = []
    # 첫째깃: 손목 → 끝, 뒤(10°)에서 바깥(72°)으로 부채
    for i in range(NP):
        t = (i + 0.5) / NP
        base = W0.lerp(T0, 0.05 + (HAND_ROOT - 0.05) * t)  # 첫째깃 밑동은 손 안쪽 절반(손허리 · 손가락) — 손 뼈가 깃 끝까지라 끝까지 늘어놓으면 바깥 깃이 0.3 m 로 짧아 손 앞 끝이 비었다(v10)
        ang = 12 + FP_FAN * t ** 1.3  # 바깥 첫째깃이 앞 · 바깥으로 — 원래 날개 손 앞 끝이 비었다(v10 겹침)
        groups.append(("fp", i, f"wing_hand.{s}", base, inplane(ang), 1 * L - i * 0.08 * L, hand_len * (HAND_ROOT - 0.05) / NP * 1.6))
    for i in range(NS):
        t = (i + 0.5) / NS
        base = E0.lerp(W0, t)
        ang = -18 + 26 * t  # 팔꿈치 쪽 둘째깃은 뒤 · 안으로(원래 날개 안쪽 뒤 가장자리 불룩)
        groups.append(("fs", i, f"wing_fore.{s}", base, inplane(ang), 2 * L - i * 0.08 * L, fore_len / NS))
    for i in range(NT):
        t = (i + 0.5) / NT
        base = S0.lerp(E0, FT0 + (1.0 - FT0) * t)
        ang = -22 + 10 * t
        groups.append(("ft", i, f"wing_upper.{s}", base, inplane(ang), 5 * L + i * 0.08 * L, up_len * (1.0 - FT0) / NT))
    band = 0.04 * span
    for kind, i, parent, base, d, lay, spacing in groups:
        # 밑동을 날개 면(어깨를 지나는 면)에 눌러 놓음 — 팔 뼈 선은 면에서 몇 mm ~ cm 떠 있어 그대로 두면 층 간격(7 mm)을 먹어
        # 이웃 줄 카드가 거의 같은 높이가 됐다(가장자리 벽을 닫자 덮깃 × 덮깃 · 첫째깃이 38 ~ 90 쌍 뚫음)
        base = base - n * (base - S0).dot(n)
        ln = reach(base, d, band)
        if ln < 0.08 * span:
            ln = 0.08 * span
        if "--debug-cards" in argv and kind in ("fp", "fs") and i in (0, 3, 6, 9):
            print(f"[feather] {s} {kind}{i}: 방향(뒤→바깥) {math.degrees(math.atan2(d.dot(u), d.dot(v))):.0f}° · 길이 {ln:.2f} m")
        if kind == "ft":  # 셋째깃은 둘째깃 길이의 0.9 배 — 정점 구름 끝까지 재면 몸 키 1/3 의 큰 주걱 셋이 됐다(메인 검토 1)
            ln = min(ln, 0.9 * FS_MEAN.get(s, ln))
        if kind == "fp" and FP_ASPECT > 0:  # 첫째깃 폭 ≥ 길이 × 몫(맹금 팔 비율로 손목이 안으로 오면 첫째깃이 길어져 끝이 바늘 빗이 됐다)
            spacing = max(spacing, FP_ASPECT * ln / OVERLAP)
        cards.append((s, f"{kind}{i:02d}", parent, base, d, ln, spacing * OVERLAP, lay, n, u, v))
        if kind == "fs":
            FS_MEAN[s] = (FS_MEAN.get(s, 0.0) * i + ln) / (i + 1)
        if kind in ("fp", "fs"):  # 큰 덮깃 · 가운데 덮깃(짧은 카드, 위 층)
            # 덮깃 층: 안쪽이 위 — 둘째 덮깃(아래팔)이 첫째 덮깃(손)보다 위, 같은 줄 안에서도 안쪽(번호 작은 쪽)이 위
            # (같은 층에 두면 손목에서 둘째 덮깃 끝 × 첫째 덮깃이 뚫었다 — 선 날갯짓 7 쌍)
            g0 = 3.0 if kind == "fp" else 3.5
            cards.append((s, f"{'gcp' if kind == 'fp' else 'gcs'}{i:02d}", parent, base - v * 0.01 * span, d, ln * 0.42, spacing * OVERLAP * 1.05, (g0 - 0.02 * i) * L, n, u, v))
            cards.append((s, f"{'mcp' if kind == 'fp' else 'mcs'}{i:02d}", parent, base - v * 0.02 * span, d, ln * 0.24, spacing * OVERLAP * 1.1, (g0 + 1.0 - 0.02 * i) * L, n, u, v))
    # 앞 가장자리(날개 막 · 작은 덮깃 자리): wingref 정점의 u 칸마다 가장 앞(v 최소, 3 백분위) — 뼈 선보다 앞 띠를 덮깃 줄 셋으로 비늘처럼 덮음.
    # v9 는 뼈 선 뒤만 카드가 있어 원래 날개 앞 20 ~ 25 cm 띠가 비었다(위 보기 겹침 0.67 — 메인 v10 검토 2). 손 쪽은 손 60 % 까지(작은날개 · 손 덮깃 자리)
    ub = np.linspace(pu.min(), pu.max(), 41)
    lead = np.full(40, np.nan)
    for k_ in range(40):
        m_ = (pu >= ub[k_]) & (pu < ub[k_ + 1])
        if m_.sum() > 8:
            lead[k_] = np.percentile(pv[m_], 3)
    ok_ = ~np.isnan(lead)
    uc_ = 0.5 * (ub[:-1] + ub[1:])
    lead = np.interp(uc_, uc_[ok_], lead[ok_])
    lead = np.convolve(np.pad(lead, 2, mode="edge"), np.ones(5) / 5, mode="valid")

    def lead_v(pu_):
        return float(np.interp(pu_, uc_, lead))
    LEAD[s] = (uc_.copy(), lead.copy())
    if CLEAN or "--lesser" in argv:
        NR = 3
        chain = [(S0, E0, f"wing_upper.{s}", 0.12, 1.0, 4), (E0, W0, f"wing_fore.{s}", 0.0, 1.0, 6), (W0, T0, f"wing_hand.{s}", 0.0, 0.6, 3)]
        for row in range(NR):
            k_ = 0
            for A_, B_, par, t0, t1, cnt in chain:
                for j_ in range(cnt):
                    t_ = t0 + (t1 - t0) * (j_ + 0.5) / cnt
                    on = A_.lerp(B_, t_)
                    pu_ = (on - S0).dot(u)
                    bv_, lv_ = bone_v(pu_), lead_v(pu_)
                    depth = max(0.02 * span, bv_ - lv_ + 0.02 * span)  # 앞 가장자리 → 뼈 선 뒤 2 %
                    base = S0 + u * pu_ + v * (lv_ + depth * row / NR - (0.025 if row == 0 else 0.0) * span)  # 앞 줄은 앞 가장자리 밖으로 조금(둥근 끝 — 앞 띠 빨강 0.79 → )
                    sp_ = (B_ - A_).length * (t1 - t0) / cnt
                    ln_ = depth / NR * 2.0  # 다음 줄을 반 넘게 덮음
                    cards.append((s, f"lc{'abc'[row]}{k_:02d}", par, base, inplane(4.0), ln_, sp_ * 1.7, 0.0, n, u, v))
                    k_ += 1
    ARM[s] = ([S0 - u * 0.04 * span, E0, W0, W0.lerp(T0, 0.4)], n, u, v, span, S0)
    print(f"[feather] {s}: 날개 길이 {span:.2f} · 날개 정점 {len(P)} · 깃 판으로 지울 정점 {len(cut_v)} · 카드 {sum(1 for c_ in cards if c_[0] == s)}")

# 층 다시 매김(시범 3 판): 겹치는 카드는 모두 카드 두께보다 높이가 떨어져야 한다 — 같은 줄 이웃을 0.08 층(0.6 mm)만 띄우면
# 두께 2.7 mm 카드가 서로의 두 면 사이에 들어가 있었다(가장자리 벽을 닫자 38 ~ 182 쌍 뚫음). 다 접히면 거의 모든 카드가 포개지므로
# 쪽마다 한 줄 차례로 쌓는다(아래 → 위): 손 무리(첫째깃 → 큰 덮깃 → 가운데 덮깃) < 아래팔 무리(둘째깃 → 큰 덮깃 → 가운데 덮깃) < 셋째깃,
# 무리 안에서는 바깥 깃이 아래(안쪽이 위). 실제 접힌 날개 — 첫째깃 · 손 덮깃이 둘째깃 · 아래팔 덮깃 밑, 셋째깃이 맨 위.
_ORDER = ["fp", "gcp", "mcp", "fs", "gcs", "mcs", "ft", "lcc", "lcb", "lca"]  # 앞 가장자리 덮깃이 맨 위(앞 줄 lca 가 위)
for _s in ("L", "R"):
    _th = THICK * (bhead(f"wing_hand.{_s}") - bhead(f"wing_upper.{_s}")).length
    _step = _th * 1.3
    _idx = [k for k, c_ in enumerate(cards) if c_[0] == _s]

    def _key(k):
        nm_ = cards[k][1]
        kind_ = nm_.rstrip("0123456789")
        i_ = int(nm_[len(kind_):])
        return (_ORDER.index(kind_), -i_)  # 번호 0 이 몸 쪽(첫째깃 = 손목, 둘째깃 = 팔꿈치, 셋째깃 = 위팔 0.55) — 몸 쪽이 위
    for r_, k in enumerate(sorted(_idx, key=_key)):
        c_ = list(cards[k])
        c_[7] = (r_ + 1) * _step
        cards[k] = tuple(c_)
    print(f"[feather] {_s}: 층 {len(_idx)} 단 × {_step * 1000:.1f} mm = {len(_idx) * _step * 100:.1f} cm(카드 두께 {_th * 1000:.1f} mm)")

# 원래 날개 겉면 BVH(지우기 전 — UV 옮기기)
bm0 = bmesh.new()
bm0.from_mesh(me)
bm0.transform(MW)
bmesh.ops.triangulate(bm0, faces=bm0.faces[:])
bm0.normal_update()
bm0.faces.ensure_lookup_table()
bm0.verts.ensure_lookup_table()
uv0 = bm0.loops.layers.uv.active
tree = BVHTree.FromBMesh(bm0)
SIDE_N = {}
for c_ in cards:
    SIDE_N.setdefault(c_[0], c_[8])
_wside = {}
for _i, _d in enumerate(dom):
    if _d.startswith("wing") and _d[-2:] in (".L", ".R"):
        _wside[_i] = _d[-1]
WFACE = [(lambda ss: ss.pop() if len(ss) == 1 and None not in ss else None)({_wside.get(v.index) for v in f.verts}) for f in bm0.faces]
# UV 섬: Tripo 텍스처는 조각난 아틀라스라 카드 정점마다 가장 가까운 UV 를 따로 집으면 섬 사이를 건너뛰어 엉뚱한 조각이 섞였다(첫 판 — 금빛 · 검은 얼룩).
# 섬 = UV 가 이어진 면 무리. 카드는 가운데 점이 닿은 섬 안에서만 가장 가까운 점을 찾는다(섬 밖으로는 가장자리로 붙음)
_parent = list(range(len(bm0.faces)))


def _find(i):
    while _parent[i] != i:
        _parent[i] = _parent[_parent[i]]
        i = _parent[i]
    return i


_edge_uv = {}
for f in bm0.faces:
    for lp in f.loops:
        key = (lp.vert.index, lp.link_loop_next.vert.index)
        uvk = (round(lp[uv0].uv.x, 5), round(lp[uv0].uv.y, 5), round(lp.link_loop_next[uv0].uv.x, 5), round(lp.link_loop_next[uv0].uv.y, 5))
        other = _edge_uv.get((key[1], key[0]))
        if other and other[1] == (uvk[2], uvk[3], uvk[0], uvk[1]):
            _parent[_find(f.index)] = _find(other[0])
        _edge_uv[key] = (f.index, uvk)
island = [_find(i) for i in range(len(bm0.faces))]
_isl_tree = {}


def isl_tree(isl):
    if isl not in _isl_tree:
        fs = [f for f in bm0.faces if island[f.index] == isl]
        verts = sorted({v.index for f in fs for v in f.verts})
        vi = {v: k for k, v in enumerate(verts)}
        _isl_tree[isl] = (BVHTree.FromPolygons([bm0.verts[v].co for v in verts], [[vi[v.index] for v in f.verts] for f in fs]), fs)
    return _isl_tree[isl]


def uv_at(p, isl=None):
    if isl is None:
        loc, _, fi, _ = tree.find_nearest(p)
    else:
        t_, fs = isl_tree(isl)
        loc, _, k, _ = t_.find_nearest(p)
        fi = fs[k].index
    f = bm0.faces[fi]
    a, b, c = (l.vert.co for l in f.loops)
    ua, ub, uc = (l[uv0].uv.copy() for l in f.loops)
    v0, v1, v2 = b - a, c - a, loc - a
    d00, d01, d11, d20, d21 = v0.dot(v0), v0.dot(v1), v1.dot(v1), v2.dot(v0), v2.dot(v1)
    den = d00 * d11 - d01 * d01
    if abs(den) < 1e-14:
        return ua
    l1 = (d11 * d20 - d01 * d21) / den
    l2 = (d00 * d21 - d01 * d20) / den
    l0 = 1 - l1 - l2
    return ua * l0 + ub * l1 + uc * l2


# 깃 카드 UV — 날개 면 법선을 따라 원래 겉면에 쏘아 맞은 점의 UV(윗면 카드 = 위를 보는 날개 면만, 아랫면 = 아래를 보는 면만).
# 가장 가까운 점으로 집으면 층 띄움(셋째깃 3.5 cm) 때문에 아랫면 · 이웃 깃을 집어 금빛 번개 줄이 얼룩으로 끊겼다(시범 — 편 날개 위 · 아래).
_face_tree = {}


def face_tree(s_, up):
    key = (s_, up)
    if key not in _face_tree:
        n_ = SIDE_N[s_]
        fs = [f for f in bm0.faces if WFACE[f.index] == s_ and (f.normal.dot(n_) > 0.0) == up]
        verts = sorted({v.index for f in fs for v in f.verts})
        vi = {v: k for k, v in enumerate(verts)}
        _face_tree[key] = (BVHTree.FromPolygons([bm0.verts[v].co for v in verts], [[vi[v.index] for v in f.verts] for f in fs]), fs)
    return _face_tree[key]


def bary_uv(f, loc):
    a, b, c = (l.vert.co for l in f.loops)
    ua, ub, uc = (l[uv0].uv.copy() for l in f.loops)
    v0, v1, v2 = b - a, c - a, loc - a
    d00, d01, d11, d20, d21 = v0.dot(v0), v0.dot(v1), v1.dot(v1), v2.dot(v0), v2.dot(v1)
    den = d00 * d11 - d01 * d01
    if abs(den) < 1e-14:
        return ua
    l1 = (d11 * d20 - d01 * d21) / den
    l2 = (d00 * d21 - d01 * d20) / den
    return ua * (1 - l1 - l2) + ub * l1 + uc * l2


def uv_proj(p, s_, up, reach):
    t_, fs = face_tree(s_, up)
    n_ = SIDE_N[s_] * (1 if up else -1)
    loc, _, k, _ = t_.ray_cast(p + n_ * reach, -n_, 2 * reach)
    if loc is None:
        loc, _, k, _ = t_.find_nearest(p)
    return bary_uv(fs[k], loc)


# 깃 판 지우기
bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
_cut_vs = {v for i in del_faces for v in bm.faces[i].verts}
bmesh.ops.delete(bm, geom=[bm.faces[i] for i in sorted(del_faces)], context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
# 깃 판을 지운 자리의 열린 가장자리를 막는다 — 안 막으면 접힌 날개 어깨 곁에서 몸 속이 검게 보였다(시범 — 옆모습 어깨 구멍).
# 지퍼로 막음: 구멍 하나를 통째 n 각형으로 채우면(holes_fill) 어깨 ↔ 손 끝을 잇는 긴 삼각 부채가 생겨 접을 때 몸 옆에 회색 부채로 늘었다(2 판).
# 고리를 날개 길이 방향(u) 양 끝에서 두 사슬로 나눠, 같은 u 끼리 이웃한 정점만 삼각으로 잇는다 → 무게가 비슷한 정점끼리라 안 늘어남.
_side_u = {}
for s_, sg_ in (("L", 1), ("R", -1)):
    S0_, T0_ = bhead(f"wing_upper.{s_}"), btail(f"wing_hand.{s_}")
    _side_u[s_] = (S0_, (T0_ - S0_).normalized())
_bedges = [e for e in bm.edges if e.is_boundary and e.verts[0] in _cut_vs and e.verts[1] in _cut_vs]
_adj = {}
for e in _bedges:
    a_, b_ = e.verts
    _adj.setdefault(a_, []).append(b_)
    _adj.setdefault(b_, []).append(a_)
_seen = set()
_n0 = len(bm.faces)
_uvl = bm.loops.layers.uv.active
_newf = []
for v0_ in list(_adj):
    if v0_ in _seen or len(_adj[v0_]) != 2:
        continue
    loop = [v0_]
    _seen.add(v0_)
    prev, cur = None, v0_
    while True:
        nxt = [w for w in _adj[cur] if w is not prev and len(_adj[w]) == 2]
        if not nxt or nxt[0] is v0_ or nxt[0] in _seen:
            break
        prev, cur = cur, nxt[0]
        loop.append(cur)
        _seen.add(cur)
    if len(loop) < 3:
        continue
    wpos = [MW @ q.co for q in loop]
    s_ = "L" if sum(p_.x for p_ in wpos) > 0 else "R"
    S0_, du_ = _side_u[s_]
    pu_ = [(p_ - S0_).dot(du_) for p_ in wpos]
    i0 = min(range(len(loop)), key=lambda k: pu_[k])
    i1 = max(range(len(loop)), key=lambda k: pu_[k])
    nL = len(loop)
    ca = [loop[(i0 + k) % nL] for k in range(((i1 - i0) % nL) + 1)]
    cb = [loop[(i0 - k) % nL] for k in range(((i0 - i1) % nL) + 1)]
    ua = [(MW @ q.co - S0_).dot(du_) for q in ca]
    ub = [(MW @ q.co - S0_).dot(du_) for q in cb]
    i, j = 0, 0
    while i < len(ca) - 1 or j < len(cb) - 1:
        if j >= len(cb) - 1 or (i < len(ca) - 1 and ua[i + 1] <= ub[j + 1]):
            tri = [ca[i], ca[i + 1], cb[j]]
            i += 1
        else:
            tri = [ca[i], cb[j + 1], cb[j]]
            j += 1
        if len({id(t_) for t_ in tri}) < 3:
            continue
        try:
            _newf.append(bm.faces.new(tri))
        except ValueError:
            pass
bmesh.ops.recalc_face_normals(bm, faces=_newf)
_fill_n = len(_newf)
for f_ in _newf:
    for lp in f_.loops:
        lp[_uvl].uv = uv_at(MW @ lp.vert.co)
bm.to_mesh(me)
bm.free()
# 어깨 안쪽(몸 쪽) 정점의 날개 무게를 몸으로 — 어깨 관절보다 몸 가운데 쪽 · 아래 옆구리 정점이 위팔 무게 0.7 ~ 0.85 라
# 날개를 몸 옆으로 내리면 옆구리 살갗이 70 cm 끌려 찢어졌다(옛 세트도 30 cm — 접는 각이 커져 드러남)
_fade = 0
for s_, sg_ in (("L", 1), ("R", -1)):
    S0_ = bhead(f"wing_upper.{s_}")
    du_ = (bhead(f"wing_fore.{s_}") - S0_).normalized()
    up_par = arm.data.bones[f"wing_upper.{s_}"].parent.name
    if up_par not in mesh.vertex_groups:
        mesh.vertex_groups.new(name=up_par)
    gp = mesh.vertex_groups[up_par]
    wgs = {mesh.vertex_groups[f"wing_{k}.{s_}"].index: k for k in ("upper", "fore", "hand") if f"wing_{k}.{s_}" in mesh.vertex_groups}
    band = 0.06 * (btail(f"wing_hand.{s_}") - S0_).length
    for vx in me.vertices:
        wv = [(e.group, e.weight) for e in vx.groups if e.group in wgs and e.weight > 0]
        if not wv:
            continue
        t_ = (MW @ vx.co - S0_).dot(du_)
        k_ = min(1.0, max(0.0, 1.0 + t_ / band))
        if CLEAN:
            # 깨끗한 몸: 날개는 몸에 없으니 어깨 관절 둘레(날개 길이 8 %)만 위팔을 따르고 그 밖은 가슴으로 —
            # 옛 몸에서 옮긴 옆구리 무게(위팔 0.8)가 관절을 몸 안으로 옮기자 「바깥」이 되어 남아 옆구리가 50 cm 끌려 찢어졌다(v9 250)
            k_ = min(k_, max(0.0, 1.0 - (MW @ vx.co - S0_).length / (0.08 * band / 0.06)))
        if k_ >= 1.0:
            continue
        moved = 0.0
        for g_, w_ in wv:
            mesh.vertex_groups[g_].add([vx.index], w_ * k_, "REPLACE")
            moved += w_ * (1 - k_)
        gp.add([vx.index], moved, "ADD")
        _fade += 1
print(f"[feather] 깃 판 면 지움 {len(del_faces)} · 열린 가장자리 지퍼로 막음 면 {_fill_n} · 어깨 안쪽 날개 무게를 몸으로 {_fade} 정점")

# 카드 만들기 — 몸 메시에 붙임(같은 재질 · UV)
inv = MW.inverted()
bm = bmesh.new()
bm.from_mesh(me)
uvb = bm.loops.layers.uv.active
dl = bm.verts.layers.deform.verify()
gidx = {}
SEG = 10


def width_at(t):
    """깃 반폭 비: 밑동(깃대 뿌리) 0.35 → 30 % 에서 1 → 끝은 둥글게 0(초타원 — 맹금은 끝이 조금 뾰족, round 는 더 둥긂).
    부채가 바깥으로 벌어지므로 끝으로 갈수록 (1 + 0.7 t) 배 넓혀 깃 사이 틈을 메운다(첫 판 — 끝이 네모 · 틈)."""
    grow = 1.0 + 0.7 * t
    if t < 0.3:
        return (0.35 + 0.65 * t / 0.3) * grow
    k = (t - 0.3) / 0.7
    e = 2.2 if SHAPE == "round" else 1.6
    return max(0.0, 1.0 - k ** e) ** (1.0 / e) * grow


FSLOT = 0
if BAKE:
    FMAT = me.materials[0].copy()
    FMAT.name = "Feathers"
    me.materials.append(FMAT)
    FSLOT = len(me.materials) - 1
CN = []  # (bmvert, 바랄 법선) — 굽기 뒤에 사용자 법선으로(가로 굴곡)
CAMBER = math.radians(float(opt("--camber", "24")))
_rg = mesh.vertex_groups.get("rachis_mark") or mesh.vertex_groups.new(name="rachis_mark")
_TILT = (-1.0, 0.0, 1.0)
for (s, nm, parent, base, d, ln, wdt, lay, n, u, v) in cards:
    bone = f"{nm}.{s}"
    if bone not in mesh.vertex_groups:
        mesh.vertex_groups.new(name=bone)
    gi = mesh.vertex_groups[bone].index
    side_dir = n.cross(d).normalized()
    span_w = (btail(f"wing_hand.{s}") - bhead(f"wing_upper.{s}")).length
    th = THICK * ((bhead(f"wing_hand.{s}") - bhead(f"wing_upper.{s}")).length + 1e-6)
    rows = []
    for k in range(SEG + 1):
        t = k / SEG
        c = base + d * (ln * t) + n * lay
        w = 0.5 * wdt * width_at(t)
        rows.append([c - side_dir * w, c, c + side_dir * w])
    both = {}
    cfaces = []
    for face_side, off in (("top", +0.5), ("bot", -0.5)):
        vs = []
        sgn_n = 1.0 if face_side == "top" else -1.0
        for row in rows:
            rv = []
            for ci, pnt in enumerate(row):
                vv = bm.verts.new(inv @ (pnt + n * th * off))
                vv[dl][gi] = 1.0
                if face_side == "top" and ci == 1:
                    vv[dl][_rg.index] = 1.0
                # 가로 굴곡: 가장자리 법선을 바깥으로 CAMBER 만큼 — 판은 평평(층 간격을 안 먹음), 음영만 둥글게
                tl = _TILT[ci]
                nn = (n * sgn_n * math.cos(CAMBER * abs(tl)) + side_dir * tl * math.sin(CAMBER)).normalized()
                CN.append((vv, nn))
                rv.append(vv)
            vs.append(rv)
        both[face_side] = vs
        for k in range(SEG):
            for c0 in (0, 1):
                quad = [vs[k][c0], vs[k][c0 + 1], vs[k + 1][c0 + 1], vs[k + 1][c0]]
                if face_side == "bot":
                    quad = quad[::-1]
                try:
                    f = bm.faces.new(quad)
                except ValueError:
                    continue
                cfaces.append(f)
                f.material_index = FSLOT
                f.smooth = True
                for lp in f.loops:
                    if BAKE:  # 카드 제 판 좌표(m) — 뒤에 섬 꾸리기로 아틀라스에 놓음. 아랫면은 거울로 따로 섬
                        q = inv.inverted() @ lp.vert.co - base
                        x_, y_ = q.dot(side_dir), q.dot(d)
                        lp[uvb].uv = (x_ if face_side == "top" else -x_ + 4.0, y_)
                    else:
                        lp[uvb].uv = uv_proj(MW @ lp.vert.co, s, face_side == "top", 0.15 * span_w)
    # 가장자리 벽: 위 · 아래 판 테두리를 이어 닫음(옆에서 판 사이가 비쳐 종이처럼 보이지 않게). UV 는 윗면 테두리 그대로(테두리 색)
    T_, B_ = both["top"], both["bot"]
    ring_t = [T_[k][0] for k in range(SEG + 1)] + [T_[k][2] for k in range(SEG, -1, -1)]
    ring_b = [B_[k][0] for k in range(SEG + 1)] + [B_[k][2] for k in range(SEG, -1, -1)]
    for i_ in range(len(ring_t) if "--no-walls" not in argv else 0):
        j_ = (i_ + 1) % len(ring_t)
        if ring_t[i_] is ring_t[j_]:
            continue
        try:
            f = bm.faces.new([ring_t[i_], ring_b[i_], ring_b[j_], ring_t[j_]])
        except ValueError:
            continue
        cfaces.append(f)
        f.material_index = FSLOT
        f.smooth = True
        for lp in f.loops:
            vt = lp.vert if lp.vert in (ring_t[i_], ring_t[j_]) else (ring_t[i_] if lp.vert is ring_b[i_] else ring_t[j_])
            if BAKE:
                q = inv.inverted() @ vt.co - base
                lp[uvb].uv = (q.dot(side_dir), q.dot(d))
            else:
                lp[uvb].uv = uv_proj(MW @ vt.co, s, True, 0.15 * span_w)
    bmesh.ops.recalc_face_normals(bm, faces=cfaces)  # 닫힌 카드 — 바깥 법선(언리얼 한 면 재질에서 벽이 안 사라지게)

# 팔 관(깨끗한 몸 입력): 어깨(몸 안 4 %) → 팔꿈치 → 손목 → 손 40 %. 깃 밑동이 그 속에 묻히게 단면 높이 = 그 자리 카드 층 꼭대기,
# 폭 = 앞 가장자리 쐐기 + 날개 길이 3 % → 손 끝. 마디마다 단단한 조각(관절에서 겹침). 텍스처는 카드와 같은 아틀라스(wingref 에서 구움)
ARM_FACES = 0
for s, (pts, n, u, v, span, S0) in (ARM.items() if CLEAN else []):
    gU, gF, gH = (mesh.vertex_groups[f"wing_{k}.{s}"].index for k in ("upper", "fore", "hand"))
    seglen = [(pts[i + 1] - pts[i]).length for i in range(3)]
    total = sum(seglen)
    nring = max(12, int(total / (0.03 * span)))
    cards_s = [c_ for c_ in cards if c_[0] == s]
    # 마디마다 단단한 조각(위팔 · 아래팔 · 손) — 관절에서 날개 길이 3 % 씩 겹침. 쐐기 관을 무게로 섞으니 팔꿈치 150° 에서 앞 쐐기가 30 cm 늘어 찢어짐 45(v10)
    cum = [0.0, seglen[0], seglen[0] + seglen[1], total]
    ov = 0.03 * span
    gseg = (gU, gF, gH)

    def ring_at(dist, gidx):
        k, acc = 0, 0.0
        while k < 2 and acc + seglen[k] < dist:
            acc += seglen[k]
            k += 1
        tt = (dist - acc) / max(seglen[k], 1e-6)
        pnt = pts[k].lerp(pts[k + 1], min(1.0, max(0.0, tt)))
        pnt = pnt - n * (pnt - S0).dot(n)
        near = [c_[7] for c_ in cards_s if (c_[3] - pnt).length < 0.06 * span and not c_[1].startswith("lc")]  # 앞 가장자리 덮깃은 관 위(v10)
        top = (max(near) if near else 0.0) + 0.004 * span
        taper = 1.0 - 0.55 * (dist / total)
        # 쐐기: 앞 가장자리(wingref)부터 뼈 선 뒤까지 — 편 날개 앞 띠와 밑동(어깨 둘레)을 메움(v10 검토 2 · 3)
        uu_, ll_ = LEAD[s]
        pu_ = (pnt - S0).dot(u)
        pv_ = (pnt - S0).dot(v)
        lv_ = float(np.interp(pu_, uu_, ll_))
        front = max(0.0, pv_ - lv_)
        root = max(0.0, 1.0 - dist / (0.18 * span))  # 어깨 둘레 18 % 는 굵게(위팔 살)
        hw = 0.5 * front + 0.03 * span * taper + 0.04 * span * root
        hh = 0.5 * top + 0.008 * span * taper + 0.02 * span * root
        cen = pnt + n * (0.5 * top - 0.004 * span) - v * (0.5 * front - 0.01 * span * root)
        tip_ = min(1.0, max(0.0, (dist - cum[2]) / max(seglen[2], 1e-6)))  # 손 조각은 끝으로 갈수록 가늘게 — 두꺼운 채 납작한 뚜껑으로 끝나 접힌 날개 끝이 네모 덩이(v10 옆)
        hw *= 1.0 - 0.75 * tip_
        hh = hh * (1.0 - 0.75 * tip_)
        ring = []
        for j in range(10):
            ang = 2 * math.pi * j / 10
            vv = bm.verts.new(inv @ (cen + v * (hw * math.cos(ang)) + n * (hh * math.sin(ang))))
            vv[dl][gidx] = 1.0
            ring.append((vv, ang))
        return ring

    tf = []
    for k_ in range(3):
        d0, d1 = max(0.0, cum[k_] - (ov if k_ else 0.0)), min(total, cum[k_ + 1] + (ov if k_ < 2 else 0.0))
        nr = max(3, int((d1 - d0) / (0.03 * span)))
        rings = [(ring_at(d0 + (d1 - d0) * r / nr, gseg[k_]), d0 + (d1 - d0) * r / nr) for r in range(nr + 1)]
        for r in range(nr):
            A_, dA = rings[r]
            B2, dB = rings[r + 1]
            for j in range(len(A_)):
                j2 = (j + 1) % len(A_)
                try:
                    f = bm.faces.new([A_[j][0], A_[j2][0], B2[j2][0], B2[j][0]])
                except ValueError:
                    continue
                f.material_index = FSLOT
                f.smooth = True
                a1 = A_[j2][1] if j2 else 2 * math.pi
                for lp, (ang, dd) in zip(f.loops, ((A_[j][1], dA), (a1, dA), (a1, dB), (A_[j][1], dB))):
                    lp[uvb].uv = (ang * 0.03 * span + 8.0 + 2.0 * k_, dd)
                tf.append(f)
        for end_ring, dd in ((rings[0][0], d0), (rings[-1][0], d1)):
            try:
                cap = bm.faces.new([v_ for v_, _ in end_ring])
                cap.material_index = FSLOT
                tf.append(cap)
                for lp in cap.loops:
                    lp[uvb].uv = (8.0 + 2.0 * k_, dd)
            except ValueError:
                pass
    bmesh.ops.recalc_face_normals(bm, faces=tf)
    ARM_FACES += len(tf)
if ARM_FACES:
    print(f"[feather] 팔 관 면 {ARM_FACES}")
bm.verts.index_update()
CN_IDX = {vv.index: nn for vv, nn in CN}
bm.to_mesh(me)
bm.free()
if BAKE:
    exec(open(__file__.replace("blender_feather_wing.py", "blender_feather_bake.py"), encoding="utf-8").read())
# 사용자 법선(굽기 뒤 — 노멀 맵은 평평한 카드 기준으로 구워 결 · 굴곡이 겹쳐 나옴). 몸 정점은 지금 법선 그대로
_cn0 = [tuple(c_.vector) for c_ in me.corner_normals]  # 몸은 지금 모서리 법선 그대로(glTF 이음 법선 유지)
_ln = [tuple(CN_IDX[lp.vertex_index]) if lp.vertex_index in CN_IDX else _cn0[k] for k, lp in enumerate(me.loops)]
me.normals_split_custom_set(_ln)
if "rachis_mark" in mesh.vertex_groups:
    mesh.vertex_groups.remove(mesh.vertex_groups["rachis_mark"])
for o_ in list(WREF_OBJ.values()):  # wingref 는 입력(굽기 · 깃 길이)일 뿐 — 내보내지 않음
    bpy.data.objects.remove(o_, do_unlink=True)

# 뼈: 카드마다 밑동 뼈(롤 = 날개 면 법선)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
ainv = AW.inverted()
for (s, nm, parent, base, d, ln, wdt, lay, n, u, v) in cards:
    b = eb.new(f"{nm}.{s}")
    b.head = ainv @ (base + n * lay)
    b.tail = ainv @ (base + n * lay + d * max(0.25 * ln, 0.02))
    b.align_roll(ainv.to_3x3() @ n)
    b.parent = eb[parent]
    b.use_connect = False
    b.use_deform = True
bpy.ops.object.mode_set(mode="OBJECT")
print(f"[feather] 깃 뼈 {len(cards)} · 뼈 모두 {len(arm.data.bones)}")

if DEBUG:
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.color_type = "TEXTURE"
    sc.render.resolution_x, sc.render.resolution_y = 900, 700
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    Vn = np.array([MW @ vv.co for vv in me.vertices])
    cen = Vector(Vn.mean(0))
    H = float(np.ptp(Vn[:, 2]))
    for nm_, dd in (("top", Vector((0.0, 0.01, 1))), ("back", Vector((0, 1, 0.25))), ("q34", Vector((0.8, 0.6, 0.6)))):
        cam.location = cen + dd.normalized() * 2.4 * H
        cam.rotation_euler = (cen - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = DEBUG.replace(".png", f"_{nm_}.png")
        bpy.ops.render.render(write_still=True)
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=False, export_skins=True)
print("[feather] 저장", DST)
