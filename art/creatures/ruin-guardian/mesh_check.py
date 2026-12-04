"""네발 메시의 다리 수 · 비례를 메시에서 잰다(유적 수호자 유니콘 ↔ 켈피).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/creatures/ruin-guardian/mesh_check.py -- <메시.glb> [더 …]

- 같은 자리 정점을 묶고 키의 띠마다 이어진 덩어리를 센다(docs/art/creature-3d.md#limb-count) — 덩어리마다 자리 · 크기.
- 몸통 가운데 선에서 위 · 아래로 광선을 쏘아 등 · 배 높이를 잰다(몸 길이 방향 40 칸).
"""
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    bm = bmesh.new()
    for o in [o for o in bpy.context.scene.objects if o.type == "MESH"]:
        me = o.data.copy()
        me.transform(o.matrix_world)
        bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return bm


def islands(verts):
    """주어진 정점 안에서만 이어진 덩어리."""
    todo, out = set(verts), []
    while todo:
        stack, comp = [todo.pop()], []
        while stack:
            v = stack.pop()
            comp.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w in todo:
                    todo.remove(w)
                    stack.append(w)
        out.append(comp)
    return out


def box(vs):
    lo = [min(v.co[i] for v in vs) for i in range(3)]
    hi = [max(v.co[i] for v in vs) for i in range(3)]
    return lo, hi


for path in sys.argv[sys.argv.index("--") + 1:]:
    bm = load(path)
    vs = list(bm.verts)
    lo, hi = box(vs)
    h = hi[2] - lo[2]
    ax = 0 if hi[0] - lo[0] > hi[1] - lo[1] else 1  # 몸 길이 방향
    print(f"\n== {os.path.basename(path)} 크기 {[round(hi[i] - lo[i], 3) for i in range(3)]} 길이축 {'xy'[ax]} 면 {len(bm.faces)} 삼각형 {sum(len(f.verts) - 2 for f in bm.faces)}")
    body = islands(vs)
    print("떨어진 조각", len(body), "정점 수", sorted((len(c) for c in body), reverse=True)[:8])
    print("열린 모서리", sum(1 for e in bm.edges if len(e.link_faces) == 1), "겹친 모서리", sum(1 for e in bm.edges if len(e.link_faces) > 2))
    for a, b in ((0.0, 0.04), (0.04, 0.10), (0.10, 0.18), (0.18, 0.26), (0.26, 0.34), (0.34, 0.42), (0.42, 0.50), (0.50, 0.58)):
        comps = [c for c in islands([v for v in vs if lo[2] + a * h <= v.co.z < lo[2] + b * h]) if len(c) > 5]
        print(f"띠 {a:.2f}~{b:.2f}: 덩어리 {len(comps)}")
        for c in sorted(comps, key=lambda c: -sum(v.co[ax] for v in c) / len(c)):
            l, u = box(c)
            print("   ", "길이축 %.3f..%.3f 좌우 %.3f..%.3f 정점 %d" % (l[ax], u[ax], l[1 - ax], u[1 - ax], len(c)))
    tree = BVHTree.FromBMesh(bm)
    mid = (lo[1 - ax] + hi[1 - ax]) / 2
    print("가운데 선 — 길이축 · 등 높이 · 배 높이(키의 비율)")
    for i in range(1, 40):
        x = lo[ax] + (hi[ax] - lo[ax]) * i / 40
        p = [0, 0, 0]
        p[ax], p[1 - ax] = x, mid
        up = tree.ray_cast(Vector((p[0], p[1], hi[2] + 1)), Vector((0, 0, -1)))[0]
        dn = tree.ray_cast(Vector((p[0], p[1], lo[2] - 1)), Vector((0, 0, 1)))[0]
        if up:
            print("   %.3f  %.3f  %.3f" % (x, (up.z - lo[2]) / h, (dn.z - lo[2]) / h))
    tip = np.array([v.co[:] for v in vs if v.co.z > lo[2] + 0.93 * h])  # 뿔(있으면) — 곧은 정도와 기울기
    mean = tip.mean(0)
    axis = np.linalg.svd(tip - mean)[2][0]
    t = (tip - mean) @ axis
    bins = [tip[(t >= a) & (t < b)].mean(0) for a, b in zip(np.linspace(t.min(), t.max(), 7)[:-1], np.linspace(t.min(), t.max(), 7)[1:] + 1e-6) if ((t >= a) & (t < b)).sum() > 2]
    off = [np.linalg.norm((b - mean) - ((b - mean) @ axis) * axis) / h for b in bins]
    print("키 93 %% 위(뿔): 덩어리 %d · 기울기 %.0f° · 좌우 치우침 %.4f · 곧은 선에서 벗어남 최대 %.4f(키의 비율)" % (
        len(islands([v for v in vs if v.co.z > lo[2] + 0.93 * h])), np.degrees(np.arcsin(abs(axis[2]))), abs(mean[1 - ax] - mid) / h, max(off)))
    bm.free()
