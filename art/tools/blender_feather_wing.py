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
NT = int(opt("--tertials", "3"))
OVERLAP = float(opt("--overlap", "1.7"))   # 카드 폭 = 이웃 간격 × 이 값(겹침)
LAYER = float(opt("--layer", "0.004"))      # 층 간격(날개 길이 비) — 위 · 아래 깃 사이 법선 거리
SHAPE = opt("--shape", "raptor")
DEBUG = opt("--debug", "")
THICK = 0.0015  # 날개 길이 비 — 카드 두께

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
for o in [o for o in bpy.data.objects if o.type == "MESH" and len(o.data.vertices) < 200]:
    bpy.data.objects.remove(o, do_unlink=True)
mesh = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
me = mesh.data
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
del_faces = set()
for s, sg in (("L", 1), ("R", -1)):
    S0, E0, W0, T0 = bhead(f"wing_upper.{s}"), bhead(f"wing_fore.{s}"), bhead(f"wing_hand.{s}"), btail(f"wing_hand.{s}")
    wmask = np.array([d.startswith("wing") and d.endswith("." + s) for d in dom])
    P = V[wmask]
    c = P.mean(0)
    n = np.linalg.svd(P - c, full_matrices=False)[2][-1]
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
    cut_v = set(idx_all[behind].tolist())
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
    # 층(법선 방향 띄움): 위에서 본 차례 — 셋째깃 > 덮깃(가운데 > 큰) > 둘째깃(안쪽이 위) > 첫째깃(안쪽이 위)
    L = LAYER * span
    groups = []
    # 첫째깃: 손목 → 끝, 뒤(10°)에서 바깥(72°)으로 부채
    for i in range(NP):
        t = (i + 0.5) / NP
        base = W0.lerp(T0, 0.05 + 0.95 * t)
        ang = 12 + 60 * t ** 1.3
        groups.append(("fp", i, f"wing_hand.{s}", base, inplane(ang), 1 * L - i * 0.08 * L, hand_len * 0.95 / NP))
    for i in range(NS):
        t = (i + 0.5) / NS
        base = E0.lerp(W0, t)
        ang = -6 + 14 * t
        groups.append(("fs", i, f"wing_fore.{s}", base, inplane(ang), 2 * L - i * 0.08 * L, fore_len / NS))
    for i in range(NT):
        t = (i + 0.5) / NT
        base = S0.lerp(E0, 0.55 + 0.45 * t)
        ang = -22 + 10 * t
        groups.append(("ft", i, f"wing_upper.{s}", base, inplane(ang), 5 * L + i * 0.08 * L, up_len * 0.45 / NT))
    band = 0.04 * span
    for kind, i, parent, base, d, lay, spacing in groups:
        ln = reach(base, d, band)
        if ln < 0.08 * span:
            ln = 0.08 * span
        cards.append((s, f"{kind}{i:02d}", parent, base, d, ln, spacing * OVERLAP, lay, n, u, v))
        if kind in ("fp", "fs"):  # 큰 덮깃 · 가운데 덮깃(짧은 카드, 위 층)
            # 덮깃 층: 안쪽이 위 — 둘째 덮깃(아래팔)이 첫째 덮깃(손)보다 위, 같은 줄 안에서도 안쪽(번호 작은 쪽)이 위
            # (같은 층에 두면 손목에서 둘째 덮깃 끝 × 첫째 덮깃이 뚫었다 — 선 날갯짓 7 쌍)
            g0 = 3.0 if kind == "fp" else 3.5
            cards.append((s, f"{'gcp' if kind == 'fp' else 'gcs'}{i:02d}", parent, base - v * 0.01 * span, d, ln * 0.42, spacing * OVERLAP * 1.05, (g0 - 0.02 * i) * L, n, u, v))
            cards.append((s, f"{'mcp' if kind == 'fp' else 'mcs'}{i:02d}", parent, base - v * 0.02 * span, d, ln * 0.24, spacing * OVERLAP * 1.1, (g0 + 1.0 - 0.02 * i) * L, n, u, v))
    print(f"[feather] {s}: 날개 길이 {span:.2f} · 날개 정점 {int(wmask.sum())} · 깃 판으로 지울 정점 {len(cut_v)} · 카드 {sum(1 for c_ in cards if c_[0] == s)}")

# 원래 날개 겉면 BVH(지우기 전 — UV 옮기기)
bm0 = bmesh.new()
bm0.from_mesh(me)
bm0.transform(MW)
bmesh.ops.triangulate(bm0, faces=bm0.faces[:])
bm0.faces.ensure_lookup_table()
bm0.verts.ensure_lookup_table()
uv0 = bm0.loops.layers.uv.active
tree = BVHTree.FromBMesh(bm0)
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


for (s, nm, parent, base, d, ln, wdt, lay, n, u, v) in cards:
    bone = f"{nm}.{s}"
    if bone not in mesh.vertex_groups:
        mesh.vertex_groups.new(name=bone)
    gi = mesh.vertex_groups[bone].index
    side_dir = n.cross(d).normalized()
    span = 1.0
    th = THICK * ((bhead(f"wing_hand.{s}") - bhead(f"wing_upper.{s}")).length + 1e-6)
    _, _, cfi, _ = tree.find_nearest(base + d * (0.5 * ln))
    card_isl = island[cfi]
    rows = []
    for k in range(SEG + 1):
        t = k / SEG
        c = base + d * (ln * t) + n * lay
        w = 0.5 * wdt * width_at(t)
        rows.append([c - side_dir * w, c + side_dir * w])
    for face_side, off in (("top", +0.5), ("bot", -0.5)):
        vs = []
        for (a, b) in rows:
            va = bm.verts.new(inv @ (a + n * th * off))
            vb = bm.verts.new(inv @ (b + n * th * off))
            for vv in (va, vb):
                vv[dl][gi] = 1.0
            vs.append((va, vb))
        for k in range(SEG):
            quad = [vs[k][0], vs[k][1], vs[k + 1][1], vs[k + 1][0]]
            if face_side == "bot":
                quad = quad[::-1]
            f = bm.faces.new(quad)
            f.material_index = 0
            f.smooth = True
            for lp in f.loops:
                lp[uvb].uv = uv_at(MW @ lp.vert.co, card_isl)
bm.to_mesh(me)
bm.free()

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
