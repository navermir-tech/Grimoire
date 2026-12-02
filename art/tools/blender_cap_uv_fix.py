"""자른 자리 막음(cap) 면의 UV 를 가장 가까운 진짜 면의 UV 가운데로 바꾼다 — 모양(정점 · 면)은 그대로, UV 만(2026-12-02, 새 3판).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_cap_uv_fix.py -- <메시.glb> [--out <결과.glb>] [--dry]

- 까닭: `blender_cut_bridges.py --cap-uv single` 은 막 하나에 둘레 정점의 첫 UV 하나를 준다. 그 정점이 UV 이음매에 있으면 다른 섬(날개 · 꽁지)의
  색을 집어, 사타구니 · 옆구리를 가른 막이 배 위에 어두운 줄로 보인다(할시온 주황 배에 파란 줄 — 메인 12-02, 언리얼 낮 정면).
- 막 면 = 모든 루프 UV 가 같은 면(UV 넓이 0). 막 면마다 3D 가운데에서 가장 가까운 막 아닌 면을 찾아 그 면의 UV 가운데(섬 안)를 모든 루프에 준다
  — 막이 바로 옆 겉면 색(배는 배 색)을 띤다.
- 정점 자리 · 면 · 법선은 건드리지 않는다 — 리깅 검사를 지난 메시에 그대로 쓴다. 결과는 --out(없으면 덮어씀) + .blend.
"""
import os
import sys

import bmesh
import bpy
from mathutils import Matrix
from mathutils.kdtree import KDTree

argv = sys.argv[sys.argv.index("--") + 1:]
SRC = os.path.abspath(argv[0])
OUT = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else SRC
DRY = "--dry" in argv

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
o = next(o for o in bpy.context.scene.objects if o.type == "MESH")
mw = o.matrix_world.copy()
o.data.transform(mw)
o.matrix_world = Matrix.Identity(4)
bm = bmesh.new()
bm.from_mesh(o.data)
uvl = bm.loops.layers.uv.active
if uvl is None:
    raise SystemExit("[capuv] UV 없음")


def is_cap(f):
    u0 = f.loops[0][uvl].uv
    return all((lp[uvl].uv - u0).length < 1e-7 for lp in f.loops[1:])


caps = [f for f in bm.faces if is_cap(f)]
real = [f for f in bm.faces if not is_cap(f)]
kd = KDTree(len(real))
for i, f in enumerate(real):
    kd.insert(f.calc_center_median(), i)
kd.balance()
moved = 0
for f in caps:
    _, i, _ = kd.find(f.calc_center_median())
    src = real[i]
    cu = sum((lp[uvl].uv for lp in src.loops), src.loops[0][uvl].uv * 0) / len(src.loops)
    if (f.loops[0][uvl].uv - cu).length > 1e-4:
        moved += 1
    if not DRY:
        for lp in f.loops:
            lp[uvl].uv = cu
print(f"[capuv] {os.path.basename(SRC)} 막 면 {len(caps)} / {len(bm.faces)} · UV 바꾼 면 {moved}{' (dry)' if DRY else ''}")
if not DRY:
    bm.to_mesh(o.data)
    o.data.update()
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_texcoords=True, export_normals=True, export_materials="EXPORT")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.splitext(OUT)[0] + ".blend")
    print(f"[capuv] 저장 {OUT}")
