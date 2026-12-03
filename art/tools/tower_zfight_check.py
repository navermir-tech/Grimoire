# -*- coding: utf-8 -*-
"""키트 GLB 에서 같은 평면에 겹친 면(언리얼에서 지글거리는 자리)을 찾는다.

blender -b --factory-startup -P art/tools/tower_zfight_check.py -- art/env/tower3-kit SM_Tower3

모두 원점에 놓는 메시만 한 장면에 합친다(원판 · 문 · 마법진처럼 따로 놓는 것은 뺌). 면 가운데 바로 앞에서 안쪽으로 쏘아
1.5 mm 안에 같은 쪽을 보는 면이 둘 이상이면 겹친 것이다. 다른 덩어리 속에 묻혀 안 보이는 면은 세지 않는다.
"""
import glob
import math
import os
import sys
from collections import defaultdict

import bpy
from mathutils.bvhtree import BVHTree

ARGS = sys.argv[sys.argv.index("--") + 1:]
SKIP = ("Collision", "Disc", "LandingGate", "LightPillar", "MagicCircle", "Rings")
EPS, MIN_AREA = 0.0015, 0.01
DUMP = os.environ.get("GRIM_ZF_DUMP", "")        # 이 글자가 든 짝은 자리 하나하나를 찍는다(예: Base:Stone)

verts, tris, owner = [], [], []
for f in sorted(glob.glob(os.path.join(ARGS[0], ARGS[1] + "*.glb"))):
    name = os.path.basename(f)[:-4]
    if any(s in name for s in SKIP):
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f)
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        o.data.calc_loop_triangles()
        base = len(verts)
        verts += [tuple(o.matrix_world @ v.co) for v in o.data.vertices]
        mats = [m.name for m in o.data.materials] or ["-"]
        for t in o.data.loop_triangles:
            tris.append(tuple(base + i for i in t.vertices))
            owner.append(f"{name}:{mats[min(t.material_index, len(mats) - 1)]}")

tree = BVHTree.FromPolygons(verts, tris, all_triangles=True)
from mathutils import Vector  # noqa: E402

found = defaultdict(lambda: [0, 0.0, None])
tested = 0
for i, t in enumerate(tris):
    a, b, c = (Vector(verts[k]) for k in t)
    n = (b - a).cross(c - a)
    area = n.length / 2
    if area < MIN_AREA:
        continue
    n.normalize()
    tested += 1
    p = (a + b + c) / 3
    other = None
    q = p + n * EPS
    while True:                                        # 앞 1.5 mm ~ 뒤 1.5 mm 사이 면들
        hit = tree.ray_cast(q, -n, (q - (p - n * EPS)).dot(n))
        if hit[0] is None:
            break
        if hit[2] != i and hit[1].dot(n) > 0.999:
            other = hit[2]
            break
        q = hit[0] - n * 1e-5
        if (q - (p - n * EPS)).dot(n) <= 0:
            break
    if other is None:
        continue
    out = tree.ray_cast(p + n * 0.004, n, 60.0)        # 밖으로 쏴서 뒷면을 먼저 만나면 덩어리 속
    if out[0] is not None and out[1].dot(n) > 0:
        continue
    key = tuple(sorted((owner[i], owner[other])))
    if DUMP and DUMP in key[0] + " x " + key[1]:
        print(f"DUMP {key[0]} x {key[1]} {area:.2f} n=({n.x:.1f},{n.y:.1f},{n.z:.1f}) r={math.hypot(p.x, p.y):.2f} b={-math.degrees(math.atan2(p.y, p.x)):.1f} z={p.z:.2f}")
    r = found[key]
    r[0] += 1
    r[1] += area
    if r[2] is None or area > r[3]:
        r[2:] = [tuple(round(v, 2) for v in p), area]
for k, r in sorted(found.items(), key=lambda kv: -kv[1][1]):
    print(f"ZFIGHT {r[1]:8.2f} m2  면 {r[0]:5d}  {k[0]} x {k[1]}  예 {r[2]}")
print(f"ZFIGHT 합계 검사 면 {tested} · 겹친 짝 {len(found)} · 넓이 {sum(r[1] for r in found.values()):.2f} m2")
