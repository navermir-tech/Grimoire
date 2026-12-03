# -*- coding: utf-8 -*-
"""볼퍼팅어 6 판(12-03 — 메인 B · C · D): 왼 사타구니 살 채우기 + 새로 만든 다리 면을 바깥 털 빛으로 다시 그리기.

    blender -b --factory-startup -P art/tools/blender_patagium_fur.py -- <body_capfix.glb> <out.glb> --ref <막 손대기 전 원본.glb> [--nogroin] [--rough-min 0.48] [--cut 0.012] [--zkeep 0.083] [--feather 0.008]

입력은 blender_patagium.py legs → glb_cap_fix.py 를 지난 몸(옆에 같은 이름 .json — legs 가 적은 다리 축 · UV 섬 자리 "_legs").
① 살 채우기: 4 판 close 가 왼쪽만 허벅지 안쪽 살을 잃어 폭 5 cm 홈이 났다(원본 · 오른쪽은 차 있음). 몸을 좌우로 비춘 사본을 사타구니 상자로 잘라 불리언으로 합친다.
② 빛: 원본 다리 겉면을 축 둘레로 펴 보면 바깥 털(밤색) 띠가 90 도뿐이고 그 옆이 크림 줄 · 옛 막(올리브)이다. 5 판은 가장 가까운 원본 점을 옮겨 크림 · 올리브가 안쪽에 묻었다.
   이제 새 면의 텍셀은 (축 높이 t, 각 φ)에서 φ 를 띠 가운데 ±45 도 안으로 접어(주기 180 도 세모 물결 — 이음 없음) 그 자리 원본 털을 옮긴다.
   남긴 원본 면(배 크림 · 몸 털)과 맞닿은 8 mm(--feather)는 원본 빛으로 번지게 섞는다. 늘어난 면(방향 비 > 2.5)과 다리 뿌리 둘레는 작은 새 UV 조각으로 다시 펼친다.
③ 잼(출력 [fur]): 다리마다 새 면 ↔ 같은 높이 원본 바깥 털 고리 Lab ΔE, 크림 · 막 빛에 더 가까운 면 수, 새 면 UV 방향 비. 같은 값이 <out>.json "_fur" 에 남는다.
--cut: 살을 바꾸는 평면(왼 뒷다리 축에서 바깥으로 m) · --zkeep: 이 높이 아래 정점은 이음 펴기에서 뺀다(정강이 굵기 = 5 판 그대로).
블렌더 좌표(머리 -Y · 위 +Z · 왼쪽 +X).
"""
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])


def opt(name, default=None, cast=str):
    return cast(argv[argv.index(name) + 1]) if name in argv else default


REF = opt("--ref")
ROUGH_MIN = opt("--rough-min", 0.48, float)
BAND = {"hind": (math.radians(30), math.radians(45)), "front": (math.radians(-60), math.radians(45))}   # 바깥 털 띠 가운데 · 반폭(12-03 원본을 펴서 잼)
BOX = {"hind": ((0.030, -0.030, 0.060), (0.160, 0.090, 0.165)), "front": ((0.030, -0.225, 0.055), (0.145, -0.110, 0.135))}   # 다리 뿌리 둘레(왼쪽 기준)
ZKEEP = opt("--zkeep", 0.083, float)
CUT = opt("--cut", 0.012, float)        # 자르는 평면: 다리 축에서 바깥쪽으로(음수 = 안쪽)
GV = ((0.030, -0.012, 0.084), (0.150, 0.082, 0.185))    # 살 채우기 상자(왼쪽)


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    return next(o for o in bpy.context.scene.objects if o.type == "MESH")


def images():
    r = {}
    for im in bpy.data.images:
        n = im.name.lower()
        if "membrane" in n:
            continue
        if "basecolor" in n:
            r["bc"] = im
        elif "normal" in n:
            r["n"] = im
        elif n.endswith("_rm") or "_rm." in n:
            r["rm"] = im
    return r


def pixels(im):
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(im.size[1], im.size[0], 4)


def bilinear(A, u, v):
    h, w = A.shape[:2]
    x = u * w - 0.5; y = v * h - 0.5
    x0 = int(math.floor(x)); y0 = int(math.floor(y)); fx = x - x0; fy = y - y0
    x0 = min(max(x0, 0), w - 2); y0 = min(max(y0, 0), h - 2)
    return A[y0, x0] * (1 - fx) * (1 - fy) + A[y0, x0 + 1] * fx * (1 - fy) + A[y0 + 1, x0] * (1 - fx) * fy + A[y0 + 1, x0 + 1] * fx * fy


def lab(c):
    c = np.asarray(c, float)[..., :3].clip(0, 1)
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    X = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / np.array([0.95047, 1.0, 1.08883])
    f = np.where(X > 0.008856, np.cbrt(X), 7.787 * X + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def is_green(c):
    r, g, b = c[:3]
    mx, mn = max(r, g, b), min(r, g, b)
    if mx < 0.45 or (mx - mn) / max(mx, 1e-6) < 0.25:
        return False
    h = (((g - b) / (mx - mn)) % 6 if mx == r else (b - r) / (mx - mn) + 2 if mx == g else (r - g) / (mx - mn) + 4) / 6
    return 0.12 < h < 0.30


def raster(shape, P3):
    xs = [p[0] for p in P3]; ys = [p[1] for p in P3]
    x0, x1 = max(0, int(math.floor(min(xs)))), min(shape[1] - 1, int(math.ceil(max(xs))))
    y0, y1 = max(0, int(math.floor(min(ys)))), min(shape[0] - 1, int(math.ceil(max(ys))))
    if x1 < x0 or y1 < y0:
        return None
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
    (ax, ay), (bx, by), (cx, cy) = P3
    det = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(det) < 1e-12:
        return None
    l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / det
    l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / det
    l3 = 1 - l1 - l2
    return x0, y0, (l1 >= -1e-4) & (l2 >= -1e-4) & (l3 >= -1e-4), l1, l2, l3


def frame(P, U, N):
    e1, e2 = P[1] - P[0], P[2] - P[0]
    du1, dv1, du2, dv2 = U[1][0] - U[0][0], U[1][1] - U[0][1], U[2][0] - U[0][0], U[2][1] - U[0][1]
    det = du1 * dv2 - du2 * dv1
    if abs(det) < 1e-14:
        return None
    T = (e1 * dv2 - e2 * dv1) / det
    B = (e2 * du1 - e1 * du2) / det
    T = T - N * N.dot(T)
    if T.length < 1e-12:
        return None
    T.normalize()
    return T, N.cross(T) * (1.0 if N.cross(T).dot(B) >= 0 else -1.0), N


# ------------------------------------------------------------------ 원본(바깥 털 빛 · 노멀 출처)
ro = load(REF)
RI = {k: pixels(im).copy() for k, im in images().items()}
rb = bmesh.new(); rb.from_mesh(ro.data); rb.transform(ro.matrix_world); rb.faces.ensure_lookup_table()
ruv = rb.loops.layers.uv.active
RB = BVHTree.FromBMesh(rb)
RTRI = [([v.co.copy() for v in f.verts], [(l[ruv].uv.x, l[ruv].uv.y) for l in f.loops], f.normal.copy()) if len(f.verts) == 3 else None for f in rb.faces]
RFRM = {}


def ref_uv(loc, fi):
    P, U, N = RTRI[fi]
    q = barycentric_transform(loc, *P, *[Vector((u[0], u[1], 0)) for u in U])
    return q.x, q.y


def ref_ok(loc, fi):
    """이 원본 자리가 털인가: (uv) 또는 None(옛 막 빛 · 반들거림)."""
    if RTRI[fi] is None:
        return None
    u, v = ref_uv(loc, fi)
    if is_green(bilinear(RI["bc"], u, v)) or bilinear(RI["rm"], u, v)[1] < ROUGH_MIN:
        return None
    return u, v


def aniso(f, uvl):
    """면 UV 늘어남: 3D → UV 자코비안 특이값 비(삼각형 가운데 가장 큰 값)."""
    r = 1.0; L_ = list(f.loops)
    for j in range(1, len(L_) - 1):
        a, b_, c_ = L_[0], L_[j], L_[j + 1]
        e1, e2 = b_.vert.co - a.vert.co, c_.vert.co - a.vert.co
        if e1.cross(e2).length < 2e-9:
            continue
        x = e1.normalized(); y = e1.cross(e2).normalized().cross(x)
        M = np.array([[e1.dot(x), e2.dot(x)], [e1.dot(y), e2.dot(y)]])
        u1, u2 = b_[uvl].uv - a[uvl].uv, c_[uvl].uv - a[uvl].uv
        sv = np.linalg.svd(np.array([[u1.x, u2.x], [u1.y, u2.y]]) @ np.linalg.inv(M), compute_uv=False)
        r = max(r, sv[0] / max(sv[1], 1e-9))
    return r


# ------------------------------------------------------------------ 몸
o = load(SRC)
marks = json.load(open(os.path.splitext(SRC)[0] + ".json"))
LEG = {}
for name, L in marks["_legs"].items():
    s = 1 if name.endswith("L") else -1
    c0, d = Vector(L["c0"]), Vector(L["d"]).normalized()
    out = Vector((s, 0, 0)); out = (out - d * out.dot(d)).normalized()
    LEG[name] = dict(kind=name.split(".")[0], s=s, c0=c0, d=d, out=out, fwd=d.cross(out) * s, Lax=L["Lax"], rect=L["rect"])

bm = bmesh.new(); bm.from_mesh(o.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
tag = bm.faces.layers.int.new("grn")
bm.to_mesh(o.data)


def state(b, t):
    print(f"[fur] {t}: 면 {len(b.faces)} · 열린 {sum(e.is_boundary for e in b.edges)} · 비다양체 {sum(len(e.link_faces) > 2 for e in b.edges)} · 부피 {b.calc_volume() * 1e6:.1f} cm³")


state(bm, "입력")
if "--nogroin" not in argv:
    # 오른 사타구니의 닫기 자국 주름(원본 겉면이 아닌 면만) 펴기 — 왼쪽은 이걸 비춘다. 원본 정점 · 다리 섬은 그대로
    lo, hi = BOX["hind"]
    bm.normal_update()
    REC = [L["rect"] for L in LEG.values()]
    uq = bm.loops.layers.uv.active

    def free_(f):
        c = f.calc_center_median()
        if not (lo[0] < -c.x < hi[0] and lo[1] < c.y < hi[1] and 0.085 < c.z < hi[2]):
            return False
        u = sum((l[uq].uv for l in f.loops), Vector((0, 0))) / len(f.loops)
        if any(r[0] <= u.x <= r[0] + r[2] and r[1] <= u.y <= r[1] + r[3] for r in REC):
            return False
        loc, nn, fi, dist = RB.find_nearest(c)
        return dist > 0.0012 or nn.dot(f.normal) < 0.2 or ref_ok(loc, fi) is None
    ff = {f for f in bm.faces if free_(f)}
    vs = [v for v in {v for f in ff for v in f.verts} if all(f in ff for f in v.link_faces)]
    p0 = {v: v.co.copy() for v in vs}
    for _ in range(12):
        nw = {v: v.co.lerp(sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges), 0.5) for v in vs}
        for v, q in nw.items():
            v.co = q
    mv_ = [(v.co - p0[v]).length * 1000 for v in vs]
    print(f"[fur] 오른 사타구니 닫기 자국 정점 {len(vs)} 펴기 — 옮김 가운데 {np.median(mv_):.1f} · 최대 {max(mv_):.1f} mm")
    bm.to_mesh(o.data)
    m = bm.copy()
    for v in m.verts:
        v.co.x = -v.co.x
    bmesh.ops.reverse_faces(m, faces=m.faces)
    mt = m.faces.layers.int["grn"]
    for f in m.faces:
        f[mt] = 1
    pm = o.data.copy(); m.to_mesh(pm); m.free()
    if "custom_normal" in pm.attributes:
        pm.attributes.remove(pm.attributes["custom_normal"])
    plug = bpy.data.objects.new("plug", pm); plug.matrix_world = o.matrix_world

    def cutter(name, grow):
        """살 채우기 덩이: 상자 중 다리 축 평면(앞뒤로 누운) 안쪽 절반. grow 만큼 사방으로 부풀림."""
        L = LEG["hind.L"]
        bx = bmesh.new(); bmesh.ops.create_cube(bx, size=1.0)
        for v in bx.verts:
            v.co = Vector([(GV[0][i] - grow) + (v.co[i] + 0.5) * (GV[1][i] - GV[0][i] + 2 * grow) for i in range(3)])
        r = bmesh.ops.bisect_plane(bx, geom=list(bx.verts) + list(bx.edges) + list(bx.faces), plane_co=L["c0"] + L["out"] * (CUT + grow), plane_no=L["out"], clear_outer=True)
        bmesh.ops.holes_fill(bx, edges=[e for e in bx.edges if e.is_boundary], sides=0)
        bmesh.ops.recalc_face_normals(bx, faces=bx.faces)
        xm = bpy.data.meshes.new(name); bx.to_mesh(xm); bx.free()
        return bpy.data.objects.new(name, xm)
    box, box2 = cutter("box", 0.0), cutter("box2", 0.0008)
    for x in (plug, box, box2):
        bpy.context.scene.collection.objects.link(x)

    def boolean(x, y, op):
        md = x.modifiers.new("b", "BOOLEAN"); md.operation = op; md.object = y; md.solver = "EXACT"
        dg = bpy.context.evaluated_depsgraph_get()
        nm = bpy.data.meshes.new_from_object(x.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        x.modifiers.clear(); x.data = nm
    boolean(plug, box2, "INTERSECT")        # 오른쪽 살의 거울(사방 0.8 mm 크게 — 남긴 몸에 물려 합쳐지게)
    boolean(o, box, "DIFFERENCE")           # 왼쪽 안쪽 절반을 들어내고
    boolean(o, plug, "UNION")
    for x in (plug, box, box2):
        bpy.data.objects.remove(x)
    bm = bmesh.new(); bm.from_mesh(o.data)
    tag = bm.faces.layers.int["grn"]
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    state(bm, "불리언 바로 뒤")
    uq = bm.loops.layers.uv.active; ncap = 0
    for f in bm.faces:          # 자르는 상자에서 온 면(UV 없음 = 모두 (0, 0))이 마개 틈에 남는다 — 새 면으로 센다
        if not f[tag] and all(l[uq].uv.length < 1e-9 for l in f.loops):
            f[tag] = 1; ncap += 1
    print(f"[fur] 자른 단면에서 남은 UV 없는 면 {ncap} → 새 면")
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    # 실 같은 면: 짧은 변을 하나씩 접되 이웃 고리가 깨끗한(접어도 다양체) 변만
    ncol = 0
    for _ in range(6):
        es = sorted({e for f in bm.faces if f[tag] for v in f.verts for e in v.link_edges if e.calc_length() < 8e-4}, key=lambda e: e.calc_length())
        done = 0
        for e in es:
            if not e.is_valid or e.calc_length() >= 8e-4 or len(e.link_faces) != 2:
                continue
            a, b = e.verts
            na, nb = {x.other_vert(a) for x in a.link_edges}, {x.other_vert(b) for x in b.link_edges}
            opp = {v for f in e.link_faces for v in f.verts} - {a, b}
            if any(len(f.verts) != 3 for f in e.link_faces) or (na & nb) != opp:
                continue
            bmesh.ops.pointmerge(bm, verts=[a, b], merge_co=(a.co + b.co) / 2); done += 1
        ncol += done
        if not done:
            break
    # 납작한 실 면(높이 0.15 mm 아래 — 내보내기가 버려 구멍이 난다): 가운데 정점을 긴 변 위로 붙인다
    nsl = 0
    for _ in range(8):
        hit = False
        for f in list({g for f in bm.faces if f[tag] for v in f.verts for g in v.link_faces}):
            if not f.is_valid or len(f.verts) != 3:
                continue
            e = max(f.edges, key=lambda e: e.calc_length())
            if 2 * f.calc_area() / max(e.calc_length(), 1e-9) > 1.5e-4 or len(e.link_faces) != 2:
                continue
            v = next(x for x in f.verts if x not in e.verts)
            a, b = e.verts
            q = min(0.98, max(0.02, (v.co - a.co).dot(b.co - a.co) / max(e.calc_length() ** 2, 1e-12)))
            if any(x.other_vert(v) in {w for g in e.link_faces if g is not f for w in g.verts} - {a, b} for x in v.link_edges):
                continue                                    # 붙이면 겹친 변이 생기는 자리
            ne, w = bmesh.utils.edge_split(e, a, q)
            bmesh.ops.pointmerge(bm, verts=[v, w], merge_co=v.co)
            bmesh.ops.triangulate(bm, faces=[g for g in v.link_faces if len(g.verts) > 3] if v.is_valid else [g for g in w.link_faces if len(g.verts) > 3])
            nsl += 1; hit = True
        if not hit:
            break
    print(f"[fur] 실 면 정리 {nsl} · 남은 높이 0.05 mm 아래 면 {sum(2 * f.calc_area() / max(max(e.calc_length() for e in f.edges), 1e-9) < 5e-5 for f in bm.faces)}")
    def refill():
        # 변이 둘뿐인 정점(접힌 네모와 세모가 등을 맞댄 지느러미 — 내보내면 열린 변이 된다)은 녹인다
        near = {v for f in bm.faces if f[tag] for v in f.verts}
        near |= {e.other_vert(v) for v in near for e in v.link_edges}
        fin = [v for v in near if len(v.link_edges) == 2 and not v.is_boundary]
        if fin:
            bmesh.ops.dissolve_verts(bm, verts=fin)
            print(f"[fur] 지느러미 정점 {len(fin)} 녹임")
        qd = [f for f in bm.faces if len(f.verts) > 3 and any(v in near for v in f.verts if v.is_valid)]
        if qd:
            bmesh.ops.triangulate(bm, faces=qd, quad_method="BEAUTY", ngon_method="BEAUTY")
        # 그래도 남은 실 면(높이 0.06 mm 아래) · 비다양체 변: 둘레 면을 걷어 내고 구멍을 다시 막는다
        for _ in range(12):
            bad_ = {v for e in bm.edges if len(e.link_faces) != 2 for v in e.verts}
            for f in bm.faces:
                if min(2 * f.calc_area() / max(max(e.calc_length() for e in f.edges), 1e-9), min(e.calc_length() for e in f.edges)) < 1e-4:
                    if any(g[tag] for v in f.verts for g in v.link_faces):
                        bad_ |= set(f.verts)
            if not bad_:
                break
            fs = {f for v in bad_ for f in v.link_faces}
            for _g in range(6):            # 구멍 둘레가 단순 고리가 되게 키움
                tv_ = {v for f in fs for v in f.verts}
                more = set()
                for v in tv_:
                    k_ = sum(1 for e in v.link_edges if len(e.link_faces) == 2 and (e.link_faces[0] in fs) != (e.link_faces[1] in fs))
                    if k_ > 2:
                        more |= set(v.link_faces)
                if not more - fs:
                    break
                fs |= more
            uv0 = {v: next(l[bm.loops.layers.uv.active].uv.copy() for l in v.link_loops) for f in fs for v in f.verts}
            bmesh.ops.delete(bm, geom=list(fs), context="FACES")
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
            be = [e for e in bm.edges if e.is_boundary]
            r = bmesh.ops.triangle_fill(bm, edges=be, use_beauty=True) if False else bmesh.ops.holes_fill(bm, edges=be, sides=0)
            nt = bmesh.ops.triangulate(bm, faces=r["faces"], quad_method="BEAUTY", ngon_method="BEAUTY")["faces"]
            for f in nt:
                f[tag] = 1; f.smooth = True; f.material_index = 0
                for l in f.loops:
                    l[bm.loops.layers.uv.active].uv = uv0.get(l.vert, Vector((0.5, 0.5)))
            print(f"[fur] 나쁜 면 둘레 {len(fs)} 걷고 {len(nt)} 로 다시 막음 · 열린 {sum(e.is_boundary for e in bm.edges)}")
    refill()
    # 자른 자리(좌우 겉면이 1 mm 안팎 다른 턱)를 좁은 띠로 편다
    sv_ = {v for v in bm.verts if len({f[tag] > 0 for f in v.link_faces}) == 2}
    rings = [sv_]
    for _ in range(3):
        rings.append({e.other_vert(v) for v in rings[-1] for e in v.link_edges} | rings[-1])
    wt_ = {v: w for r_, w in zip(reversed(rings), (0.12, 0.3, 0.5, 0.6)) for v in r_ if v.co.z > ZKEEP}      # 정강이(5 판 굵기)는 안 건드림
    q0 = {v: v.co.copy() for v in wt_}
    for _ in range(6):
        nw = {v: v.co.lerp(sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges), w) for v, w in wt_.items()}
        for v, q in nw.items():
            d_ = q - q0[v]
            v.co = q0[v] + (d_ if d_.length < 0.0015 else d_ * (0.0015 / d_.length))      # 1.5 mm 안에서만 — 겉선은 그대로
    print(f"[fur] 자른 자리 정점 {len(wt_)} 펴기(최대 1.5 mm)")
    bmesh.ops.remove_doubles(bm, verts=list({v for f in bm.faces if f[tag] for v in f.verts}), dist=2e-6)
    refill()            # 펴다가 다시 생긴 실 면 · 겹친 정점(내보내면 열린 변이 된다)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    print(f"[fur] 짧은 변 접음 {ncol} · 남은 0.05 mm 아래 변 {sum(e.calc_length() < 5e-5 for e in bm.edges)}")
    # 정리하며 정점이 붙은 남은 쪽 면 중 UV 가 찢긴 것(늘어남 > 3)도 다시 펼칠 면으로
    uq = bm.loops.layers.uv.active; torn = 0
    fr_ = {f for f in bm.faces if f[tag]}
    for _ in range(2):
        fr_ |= {g for f in fr_ for v in f.verts for g in v.link_faces}
    for f in fr_:
        if not f[tag] and aniso(f, uq) > 3.0:
            f[tag] = 2; torn += 1
    print(f"[fur] 이음 둘레 UV 찢긴 면 {torn} 도 다시 펼침")
    tf = [f for f in bm.faces if f[tag]]
    tv = np.array([v.co[:] for v in {v for f in tf for v in f.verts}])
    print(f"[fur] 살 채우기: 새 면 {len(tf)}({sum(f.calc_area() for f in tf) * 1e4:.1f} cm²) · 정점 {len(tv)} · x {tv[:, 0].min():+.3f} ~ {tv[:, 0].max():+.3f} y {tv[:, 1].min():+.3f} ~ {tv[:, 1].max():+.3f} z {tv[:, 2].min():.3f} ~ {tv[:, 2].max():.3f}")
    state(bm, "합친 뒤")
else:
    tag = bm.faces.layers.int["grn"]
uvl = bm.loops.layers.uv.active
bm.normal_update()


# ------------------------------------------------------------------ 어느 면을 다시 그리나
def rect_of(f):
    u = sum(l[uvl].uv.x for l in f.loops) / len(f.loops); v = sum(l[uvl].uv.y for l in f.loops) / len(f.loops)
    for n, L in LEG.items():
        r = L["rect"]
        if r[0] - 1e-4 <= u <= r[0] + r[2] + 1e-4 and r[1] - 1e-4 <= v <= r[1] + r[3] + 1e-4:
            return n
    return None


SETS = {n: set() for n in LEG}                       # 다리 섬(UV 그대로, 텍셀만 다시)
FLAP = {n: set() for n in LEG}                       # 다리 뿌리 둘레 — 새 UV 섬
for f in bm.faces:
    c = f.calc_center_median()
    if f[tag]:
        FLAP["hind.L"].add(f); continue
    n = rect_of(f)
    if n and c.x * LEG[n]["s"] > 0:
        SETS[n].add(f); continue
    for n, L in LEG.items():
        lo, hi = BOX[L["kind"]]
        q = (c.x * L["s"], c.y, c.z)
        if not all(lo[i] < q[i] < hi[i] for i in range(3)):
            continue
        loc, nn, fi, dist = RB.find_nearest(c)
        if dist > 0.0012 or nn.dot(f.normal) < 0.2 or ref_ok(loc, fi) is None:
            FLAP[n].add(f)
        break


for n in LEG:       # D: 늘어난 다리 섬 면(방향 비 > 2.5)은 새 조각으로 옮겨 펼친다
    far = {f for f in SETS[n] if aniso(f, uvl) > 2.5}
    SETS[n] -= far; FLAP[n] |= far
    if far:
        print(f"[fur] {n}: 늘어난 다리 섬 면 {len(far)} → 새 조각")
for n in LEG:       # 톱니 줄이기: 이웃 셋 중 둘 넘게 같은 쪽
    for _ in range(8):
        add = set()
        for f in {g for f in FLAP[n] for e in f.edges for g in e.link_faces}:
            if f in FLAP[n] or any(f in SETS[k] for k in LEG):
                continue
            nb = [g for e in f.edges for g in e.link_faces if g is not f]
            if sum(g in FLAP[n] or g in SETS[n] for g in nb) >= 2:
                add.add(f)
        FLAP[n] |= add
    # 새 털 면에 둘러싸인 작은 원본 조각(넓이 3 cm² 아래)도 같이
    S_ = set().union(*SETS.values(), *FLAP.values()); seen = set()
    for f0 in {g for f in FLAP[n] for e in f.edges for g in e.link_faces if g not in S_}:
        if f0 in seen or not f0.is_valid:
            continue
        st, comp, ar = [f0], {f0}, 0.0
        while st and ar < 3e-4:
            f = st.pop(); ar += f.calc_area()
            for e in f.edges:
                for g in e.link_faces:
                    if g not in comp and g not in S_:
                        comp.add(g); st.append(g)
        seen |= comp
        if not st and ar < 3e-4:
            FLAP[n] |= comp
            print(f"[fur] {n}: 둘러싸인 원본 조각 {len(comp)} 면({ar * 1e4:.2f} cm²) 같이 다시")
    print(f"[fur] {n}: 다리 섬 면 {len(SETS[n])} · 뿌리 둘레 다시 펼칠 면 {len(FLAP[n])}({sum(f.calc_area() for f in FLAP[n]) * 1e4:.1f} cm²)")

# ------------------------------------------------------------------ 뿌리 둘레 새 UV 섬
bm.faces.index_update()
gi = {n: sorted(f.index for f in FLAP[n]) for n in LEG}
si = {n: sorted(f.index for f in SETS[n]) for n in LEG}
bm.to_mesh(o.data); bm.free()
bpy.context.view_layer.objects.active = o; o.select_set(True)
UV = {}
for n in LEG:
    if not gi[n]:
        continue
    bpy.ops.object.mode_set(mode="EDIT")
    b = bmesh.from_edit_mesh(o.data); b.faces.ensure_lookup_table()
    for f in b.faces:
        f.select = False
    for e in b.edges:
        e.select = False; e.seam = False
    for v in b.verts:
        v.select = False
    for i in gi[n]:
        b.faces[i].select_set(True)
    bmesh.update_edit_mesh(o.data)
    # 빛이 3D 자리로 정해져 이음매가 안 보이므로, 늘어남 없는 납작한 조각으로(조각 배율 · 자리는 아래에서 직접)
    bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=0.0)
    b = bmesh.from_edit_mesh(o.data); b.faces.ensure_lookup_table(); ul = b.loops.layers.uv.active
    UV[n] = {(i, j): (l[ul].uv.x, l[ul].uv.y) for i in gi[n] for j, l in enumerate(b.faces[i].loops)}
    for e in b.edges:
        e.seam = False
    bpy.ops.object.mode_set(mode="OBJECT")
bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); bm.normal_update()
uvl = bm.loops.layers.uv.active; tag = bm.faces.layers.int["grn"]
IM = images(); ARR = {k: pixels(im) for k, im in IM.items()}
TH, TW = ARR["bc"].shape[:2]
MN = 512
flapall = {i for n in LEG for i in gi[n]}
occ = np.zeros((MN, MN), bool)
dens = []
for f in bm.faces:
    if f.index in flapall:
        continue
    us = [(l[uvl].uv.x * MN, l[uvl].uv.y * MN) for l in f.loops]
    for j in range(1, len(us) - 1):
        r = raster(occ.shape, [us[0], us[j], us[j + 1]])
        if r:
            occ[r[1]:r[1] + r[2].shape[0], r[0]:r[0] + r[2].shape[1]] |= r[2]
        a2 = abs((us[j][0] - us[0][0]) * (us[j + 1][1] - us[0][1]) - (us[j + 1][0] - us[0][0]) * (us[j][1] - us[0][1])) / 2 / MN / MN
    a3 = f.calc_area()
    if a3 > 1e-8 and len(us) == 3:
        dens.append(math.sqrt(max(a2, 0) / a3))
RD = float(np.median(dens))
for L in LEG.values():       # 다리 섬 자리는 통째로(번짐 둘레 포함)
    x, y, w, h = L["rect"]
    occ[int(y * MN) - 4:int((y + h) * MN) + 5, int(x * MN) - 4:int((x + w) * MN) + 5] = True
for _ in range(2):
    q = occ.copy(); q[1:] |= occ[:-1]; q[:-1] |= occ[1:]; q[:, 1:] |= occ[:, :-1]; q[:, :-1] |= occ[:, 1:]; occ = q


def uv_islands(n):
    """펼친 면을 UV 가 이어진 조각으로 묶고, 조각마다 3D 크기에 맞춘 배율을 잰다."""
    idx = set(gi[n]); par = {i: i for i in idx}

    def fnd(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i
    for i in idx:
        f = bm.faces[i]; L_ = list(f.loops)
        for j, l in enumerate(L_):
            for m_ in l.edge.link_loops:
                k_ = m_.face.index
                if k_ == i or k_ not in idx:
                    continue
                M_ = list(m_.face.loops); q = M_.index(m_)
                a = UV[n][(i, j)], UV[n][(i, (j + 1) % len(L_))]; b_ = UV[n][(k_, (q + 1) % len(M_))], UV[n][(k_, q)]
                if max(abs(a[x][y] - b_[x][y]) for x in (0, 1) for y in (0, 1)) < 1e-5:
                    par[fnd(i)] = fnd(k_)
    g = {}
    for i in idx:
        g.setdefault(fnd(i), []).append(i)
    out = []
    for fs in g.values():
        P = [UV[n][(i, j)] for i in fs for j in range(len(bm.faces[i].loops))]
        a3 = sum(bm.faces[i].calc_area() for i in fs); au = 0.0
        for i in fs:
            p = [UV[n][(i, j)] for j in range(len(bm.faces[i].loops))]
            au += sum(abs((p[j][0] - p[0][0]) * (p[j + 1][1] - p[0][1]) - (p[j + 1][0] - p[0][0]) * (p[j][1] - p[0][1])) / 2 for j in range(1, len(p) - 1))
        out.append((n, fs, np.min(P, 0), np.ptp(P, 0), math.sqrt(a3 / max(au, 1e-14))))
    return out


ISL = [x for n in UV for x in uv_islands(n)]
MP = 1024                                   # 조각이 잘아 자리 찾기는 1024 칸(2 텍셀)
occ = np.kron(occ, np.ones((2, 2), bool))
PAD, sf = 2, 1.0
for _ in range(20):
    oc = occ.copy(); spots = []; good = True
    for x in sorted(ISL, key=lambda x: -max(x[3]) * x[4]):
        k = RD * sf * x[4]
        wc, hc = int(math.ceil(x[3][0] * k * MP)) + 2 * PAD, int(math.ceil(x[3][1] * k * MP)) + 2 * PAD
        I = np.zeros((MP + 1, MP + 1), np.int32); I[1:, 1:] = np.cumsum(np.cumsum(oc, 0, dtype=np.int32), 1, dtype=np.int32)
        if wc >= MP or hc >= MP:
            good = False; break
        free = np.argwhere(I[hc:, wc:] - I[:-hc, wc:] - I[hc:, :-wc] + I[:-hc, :-wc] == 0)
        if not len(free):
            good = False; break
        y, xx = free[0]
        oc[y:y + hc, xx:xx + wc] = True
        spots.append((x, (xx + PAD) / MP, (y + PAD) / MP, k))
    if good:
        break
    sf *= 0.9
assert good, "아틀라스 빈 곳에 뿌리 섬을 못 놓음"
for (n, fs, b0, bs, _k), ox, oy, k in spots:
    for i in fs:
        for j, l in enumerate(bm.faces[i].loops):
            u = UV[n][(i, j)]; l[uvl].uv = (ox + (u[0] - b0[0]) * k, oy + (u[1] - b0[1]) * k)
place = list(UV)
print(f"[fur] 뿌리 둘레 조각 {len(ISL)} · 텍셀 밀도 원본 가운데 × {sf:.2f}")


# ------------------------------------------------------------------ 텍셀: (t, φ) 를 바깥 털 띠 안으로 접어 원본에서
def tri_wave(x, A):           # 주기 4A, |값| ≤ A, 기울기 ±1
    p = (x + A) % (4 * A)
    return (p - A, 1.0) if p < 2 * A else (3 * A - p, -1.0)


def sample(L, P):
    w = P - L["c0"]; t = w.dot(L["d"]); r = w - L["d"] * t; rl = r.length
    phi = math.atan2(r.dot(L["fwd"]), r.dot(L["out"]))
    pc, A = BAND[L["kind"]]
    psi = (phi - (pc + math.pi) + math.pi) % (2 * math.pi) - math.pi      # 띠 반대쪽에서 잰 각(끊김은 띠 가운데 = 반지름이 커질 일 없는 바깥)
    ph2 = math.pi + psi * max(1.0, rl / 0.026)                          # 먼 살(사타구니)은 팔 길이만큼 각을 늘려 털결 굵기를 맞춘다
    v, k = tri_wave(ph2, A)
    tt = min(max(t, -0.004), L["Lax"] + 0.025)
    c = L["c0"] + L["d"] * tt
    for shrink in (1.0, 0.8, 0.6, 0.4, 0.2, 0.0):
        a = pc + v * shrink * 0.72          # 띠 가장자리(크림 줄)를 안 밟게 ±32 도 안에서
        dr = L["out"] * math.cos(a) + L["fwd"] * math.sin(a)
        h = RB.ray_cast(c, dr, 0.09)
        if h[0] is None or h[1].dot(dr) < 0.1:
            continue
        uv = ref_ok(h[0], h[2])
        if uv is None:
            continue
        rh = r / rl if rl > 1e-9 else L["out"]
        return uv, h[2], rh, L["d"].cross(rh), dr, L["d"].cross(dr) * k
    return None


an = np.array([(aniso(bm.faces[i], uvl), bm.faces[i].calc_area()) for n in LEG for i in si[n] + gi[n]])
big = an[an[:, 1] > 1e-6]
for a_, i_ in sorted(((aniso(bm.faces[i], uvl), i) for n in LEG for i in si[n] + gi[n] if bm.faces[i].calc_area() > 1e-6), reverse=True)[:6]:
    f_ = bm.faces[i_]
    print(f"[fur]   늘어난 면 {a_:.1f} · 넓이 {f_.calc_area() * 1e6:.2f} mm² · 가장 짧은 높이 {2 * f_.calc_area() / max(e.calc_length() for e in f_.edges) * 1000:.3f} mm · {tuple(round(x, 3) for x in f_.calc_center_median())}")
print(f"[fur] 새 면 UV 방향 비(1 mm² 넘는 면 {len(big)}): 가운데 {np.median(big[:, 0]):.2f} · 99 % {np.percentile(big[:, 0], 99):.2f} · 최대 {big[:, 0].max():.2f}")
FEATH = opt("--feather", 0.008, float)
ALLN = {i for n in LEG for i in si[n] + gi[n]}
from mathutils.kdtree import KDTree
EP, EC = [], []
for e in bm.edges:
    lf = e.link_faces
    if len(lf) == 2 and (lf[0].index in ALLN) != (lf[1].index in ALLN):
        g = lf[0] if lf[1].index in ALLN else lf[1]          # 남긴 원본 면
        uc = sum((l[uvl].uv for l in g.loops), Vector((0, 0))) / len(g.loops)
        for l in g.loops:
            if l.edge is e:
                a, b = l, l.link_loop_next
                for q in np.linspace(0.05, 0.95, max(2, int(e.calc_length() / 0.002))):
                    P = a.vert.co.lerp(b.vert.co, q); u = a[uvl].uv.lerp(b[uvl].uv, q); u = u.lerp(uc, 0.15)
                    EP.append(P); EC.append([bilinear(ARR[k], u.x, u.y) for k in ("bc", "rm")])
KD = KDTree(len(EP))
for i, P in enumerate(EP):
    KD.insert(P, i)
KD.balance()
EC = np.array(EC)
print(f"[fur] 남긴 원본 면과 맞닿은 경계 점 {len(EP)} — 폭 {FEATH * 1000:.0f} mm 로 번짐")
FW = {}


def feather(P, c, r):
    """경계에서 FEATH 안: 남긴 원본 빛 → 새 털 빛(0 → 1)."""
    hits = KD.find_n(P, 6)
    d0 = hits[0][2]
    if d0 >= FEATH:
        return c, r, 1.0
    w = np.array([math.exp(-((h[2] - d0) / 0.003) ** 2) for h in hits]); w /= w.sum()
    m = np.tensordot(w, EC[[h[1] for h in hits]], 1)
    t = d0 / FEATH; t = t * t * (3 - 2 * t)
    return m[0] * (1 - t) + c * t, m[1] * (1 - t) + r * t, t


CL = np.zeros((TH, TW), bool)              # 어느 면이든 쓰는 텍셀 — 섬 둘레 번짐이 이웃 섬을 덮지 않게
for f in bm.faces:
    us = [(l[uvl].uv.x * TW, l[uvl].uv.y * TH) for l in f.loops]
    for j in range(1, len(us) - 1):
        r = raster(CL.shape, [us[0], us[j], us[j + 1]])
        if r:
            CL[r[1]:r[1] + r[2].shape[0], r[0]:r[0] + r[2].shape[1]] |= r[2]
JOBS = [(n, si[n], "섬") for n in LEG] + [(n, gi[n], "뿌리") for n in place]
SR = {k: v.copy() for k, v in RI.items()}
for n, idx, what in JOBS:
    L = LEG[n]
    us = np.array([l[uvl].uv[:] for i in idx for l in bm.faces[i].loops])
    X0, Y0 = max(0, int(us[:, 0].min() * TW) - 10), max(0, int(us[:, 1].min() * TH) - 10)
    X1, Y1 = min(TW, int(us[:, 0].max() * TW) + 11), min(TH, int(us[:, 1].max() * TH) + 11)
    h, w = Y1 - Y0, X1 - X0
    PM = np.zeros((h, w, 3)); NF = np.full((h, w), -1, int); fr = {}
    for i in idx:
        lp = list(bm.faces[i].loops)
        for j in range(1, len(lp) - 1):
            tr = (lp[0], lp[j], lp[j + 1])
            if i not in fr or fr[i] is None:
                fr[i] = frame([l.vert.co for l in tr], [l[uvl].uv for l in tr], bm.faces[i].normal.copy())
            r = raster((h, w), [(l[uvl].uv.x * TW - X0, l[uvl].uv.y * TH - Y0) for l in tr])
            if r is None:
                continue
            x0, y0, ins, a, b_, c_ = r
            V = [np.array(l.vert.co) for l in tr]
            sub = (slice(y0, y0 + ins.shape[0]), slice(x0, x0 + ins.shape[1]))
            PM[sub][ins] = (a[..., None] * V[0] + b_[..., None] * V[1] + c_[..., None] * V[2])[ins]; NF[sub][ins] = i
    out = {k: np.zeros((h, w, 4), np.float32) for k in ARR}; ok = np.zeros((h, w), bool)
    for y, x in np.argwhere(NF >= 0):
        F = fr.get(NF[y, x])
        g = sample(L, Vector(PM[y, x]))
        if g is None:
            continue
        uv, fi, rh, qh, rs, qs = g
        for k in ARR:
            out[k][y, x] = bilinear(SR[k], *uv)
        out["bc"][y, x], out["rm"][y, x], _t = feather(Vector(PM[y, x]), out["bc"][y, x].copy(), out["rm"][y, x].copy())
        if fi not in RFRM:
            RFRM[fi] = frame(*RTRI[fi])
        S = RFRM[fi]
        if F is not None and S is not None:
            mv = lambda a: L["d"] * a.dot(L["d"]) + rh * a.dot(rs) + qh * a.dot(qs)      # 원본 자리 → 새 자리(축 둘레 돌림 · 접힘)
            Ts, Bs, Ns = mv(S[0]), mv(S[1]), mv(S[2])
            Tt, Bt, Nt = F
            hs = 1.0 if Ns.cross(Ts).dot(Bs) >= 0 else -1.0
            ht = 1.0 if Nt.cross(Tt).dot(Bt) >= 0 else -1.0
            T2 = Ts - Nt * Nt.dot(Ts)
            ph = math.atan2(T2.dot(Nt.cross(Tt)), T2.dot(Tt))
            nx, ny, nz = (out["n"][y, x, :3] * 2 - 1)
            out["n"][y, x, :3] = ((nx * math.cos(ph) - ny * hs * math.sin(ph)) * 0.5 + 0.5, (nx * math.sin(ph) + ny * hs * math.cos(ph)) * ht * 0.5 + 0.5, nz * 0.5 + 0.5)
        ok[y, x] = True
    miss = int(((NF >= 0) & ~ok).sum())
    cover = ok.copy()
    for _ in range(9):           # 섬 둘레로 번짐
        ac = {k: np.zeros_like(out[k]) for k in ARR}; ct = np.zeros((h, w))
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sv = np.roll(cover, (dy, dx), (0, 1)); ct += sv
            for k in ARR:
                ac[k] += np.roll(out[k], (dy, dx), (0, 1)) * sv[..., None]
        nw = ~cover & (ct > 0)
        for k in ARR:
            out[k][nw] = ac[k][nw] / ct[nw][:, None]
        cover |= nw
    if what == "섬":            # 다리 섬 자리 안만(이웃 원본 섬을 덮지 않게)
        rx = L["rect"]; gy, gx = np.mgrid[Y0:Y1, X0:X1]
        cover &= (gx >= rx[0] * TW - 9) & (gx <= (rx[0] + rx[2]) * TW + 9) & (gy >= rx[1] * TH - 9) & (gy <= (rx[1] + rx[3]) * TH + 9)
    cover &= (NF >= 0) | ~CL[Y0:Y1, X0:X1]
    for k in ARR:
        ARR[k][Y0:Y1, X0:X1][cover] = out[k][cover]
    print(f"[fur] {n} {what}: {w}×{h} 텍셀 · 면 위 {int((NF >= 0).sum())} · 못 찾음 {miss}")

# ------------------------------------------------------------------ 잼: 새 면 ↔ 같은 높이 원본 바깥 털 고리 Lab 빛 차
belly = [f for f in rb.faces if f.normal.z < -0.7 and abs(f.calc_center_median().x) < 0.04 and len(f.verts) == 3]
CREAM = np.median([lab(bilinear(RI["bc"], *np.mean([l[ruv].uv[:] for l in f.loops], 0))) for f in belly], 0)
olive = []
for f in rb.faces:
    c = bilinear(RI["bc"], *np.mean([l[ruv].uv[:] for l in f.loops], 0))
    if is_green(c):
        olive.append(lab(c))
OLIVE = np.median(olive, 0); MEMB = lab(np.array([0.70, 0.74, 0.40]))
print(f"[fur] 나쁜 빛 기준 Lab — 배 크림 {np.round(CREAM, 0)} · 옛 막 {np.round(OLIVE, 0)} · 새 막 {np.round(MEMB, 0)}")
REP = {}
SEP = 12.0          # 원본 바깥 털 고리가 크림 · 막 기준과 이만큼도 안 떨어진 높이에서는 "어느 쪽에 더 가까운가" 가 판정이 못 된다
for n in LEG:
    L = LEG[n]; pc, A = BAND[L["kind"]]
    ring = {}

    def ring_at(t):
        b = int(round(min(max(t, 0.0), L["Lax"] + 0.02) / 0.004))
        if b not in ring:
            cs = []
            for tt in (b * 0.004 - 0.002, b * 0.004, b * 0.004 + 0.002):
                for a in np.linspace(-A, A, 19):
                    dr = L["out"] * math.cos(pc + a) + L["fwd"] * math.sin(pc + a)
                    h = RB.ray_cast(L["c0"] + L["d"] * tt, dr, 0.09)
                    if h[0] is not None and (uv := ref_ok(h[0], h[2])):
                        cs.append(lab(bilinear(RI["bc"], *uv)))
            ring[b] = np.mean(cs, 0)
        return ring[b]
    dE, bad, wt, edge_, ebad, pale = [], [], [], 0, 0, []
    for i in si[n] + gi[n]:
        f = bm.faces[i]; lp = list(f.loops); cs = []
        for wb in ((1 / 3,) * 3, (0.6, 0.2, 0.2), (0.2, 0.6, 0.2), (0.2, 0.2, 0.6)):
            for j in range(1, len(lp) - 1):
                u = sum((l[uvl].uv * q for l, q in zip((lp[0], lp[j], lp[j + 1]), wb)), Vector((0, 0)))
                cs.append(lab(bilinear(ARR["bc"], u.x, u.y)))
        m = np.mean(cs, 0); g = ring_at((f.calc_center_median() - L["c0"]).dot(L["d"]))
        e = np.linalg.norm(m - g)
        if KD.find(f.calc_center_median())[2] < FEATH:          # 남긴 원본 털 · 배와 잇는 번짐 띠 — 따로 센다
            edge_ += 1; ebad += min(np.linalg.norm(m - q) for q in (CREAM, OLIVE, MEMB)) < e
            continue
        dE.append(e); wt.append(f.calc_area())
        if min(np.linalg.norm(m - q) for q in (CREAM, OLIVE, MEMB)) < e and min(np.linalg.norm(g - q) for q in (CREAM, OLIVE, MEMB)) < SEP:
            pale.append(round(float(min(np.linalg.norm(g - q) for q in (CREAM, OLIVE, MEMB))), 1))
        elif min(np.linalg.norm(m - q) for q in (CREAM, OLIVE, MEMB)) < e:
            bad.append(tuple(round(x, 3) for x in f.calc_center_median()) + (round(float(e), 1), round(float(min(np.linalg.norm(m - q) for q in (CREAM, OLIVE, MEMB))), 1), round(float(min(np.linalg.norm(g - q) for q in (CREAM, OLIVE, MEMB))), 1)))
    dE = np.array(dE)
    REP[n] = dict(faces=len(dE), mean=float(dE.mean()), area_mean=float(np.average(dE, weights=wt)), p95=float(np.percentile(dE, 95)), max=float(dE.max()), bad=len(bad), pale=len(pale), pale_ring=[min(pale), max(pale)] if pale else None)
    print(f"[fur] {n}: 새 면 {len(dE)} · 같은 높이 바깥 털 고리와 ΔE 평균 {dE.mean():.1f}(넓이 평균 {REP[n]['area_mean']:.1f}) · 95 % {REP[n]['p95']:.1f} · 최대 {dE.max():.1f} · 크림 · 막 빛에 더 가까운 면 {len(bad)} {bad[:4]} | 원본 바깥 털 고리부터 크림과 ΔE {SEP:.0f} 안인 높이의 면 {len(pale)}{f"(고리 ↔ 크림 {min(pale)} ~ {max(pale)})" if pale else ""} | 번짐 띠 면 {edge_}(그중 크림 쪽 {ebad})")

# ------------------------------------------------------------------ 내보내기
td = os.path.splitext(OUT)[0] + "_tex"; os.makedirs(td, exist_ok=True)
for k, im in IM.items():
    im.pixels.foreach_set(ARR[k].ravel()); im.update()
    fp = os.path.join(td, im.name.split(".")[0] + (".png" if k == "n" else ".jpg"))
    im.file_format = "PNG" if k == "n" else "JPEG"; im.save(filepath=fp, quality=95)
    if im.packed_file:
        im.unpack(method="REMOVE")
    im.filepath = fp; im.reload()
touch = {v for f in bm.faces if f[tag] or f.index in flapall for v in f.verts}
reset = np.array([l.vert in touch for f in bm.faces for l in f.loops])
bm.to_mesh(o.data)
me = o.data
print("[fur] 법선 속성", [(a.name, a.data_type, a.domain) for a in me.attributes if "normal" in a.name])
cn = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", cn); cn = cn.reshape(-1, 3)
vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi)
pi_, ar, nr = [], [], []
VN = np.zeros((len(me.vertices), 3))
for f in me.polygons:       # 넓이 무게 정점 법선 — 새로 그린 살 둘레만(잘린 면에 옛 법선이 남으면 얼룩진다)
    for v in f.vertices:
        VN[v] += np.array(f.normal) * f.area
VN /= np.maximum(np.linalg.norm(VN, axis=1, keepdims=True), 1e-12)
cn[reset] = VN[vi[reset]]
me.normals_split_custom_set([tuple(x) for x in cn])
state(bm, "결과")
bm.free()
o.data.attributes.remove(o.data.attributes["grn"])
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_texcoords=True, export_normals=True)
marks["_fur"] = REP
json.dump(marks, open(os.path.splitext(OUT)[0] + ".json", "w"), indent=1)
print(f"[fur] → {OUT}")
