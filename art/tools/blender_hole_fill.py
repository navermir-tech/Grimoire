"""자른 자리에 열린 채 남은 구멍(경계 고리)을 면으로 막고, 막은 면 · 막음(cap) 면 UV 를 가장 가까운 진짜 면 UV 가운데로(2026-12-02, 새 3판).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_hole_fill.py -- <메시.glb> [--out <결과.glb>] [--max-perim 0.6] [--all] [--uv-only] [--dry]

- 까닭: 날개 ↔ 옆구리 · 사타구니를 자른(`blender_cut_bridges.py`) 뒤 몸 쪽 고리가 닫히지 않은 곳이 있다 — 할시온 주황 배에 깃 크기 틈이 나
  속(날개 안쪽 파랑)이 어두운 세로 줄로 보였다(메인 12-02 언리얼 낮 정면). Tripo 원본은 열린 모서리가 거의 없다(할시온 배 · 가슴 띠 2 개).
- 같은 자리 정점(1e-5 m)을 합쳐(glTF 가 UV 이음매에서 가른 것) 진짜 경계만 남기고, 닫힌 경계 고리 가운데 둘레가 --max-perim m(키 비 아님) 이하인 것을
  `holes_fill` 로 막아 삼각형으로. 자른 자리는 막 부채끼리 만나 고리가 갈래지므로(경계 정점에 경계 모서리 셋 이상) `--all` 이면 둘레와 상관없이
  모든 경계 모서리를 `holes_fill` 에 넘긴다(그 안에서 닫힌 고리를 찾아 막는다). 막은 면과 UV 넓이 0 인 막 면은 3D 가운데에서 가장 가까운 진짜 면의 UV 가운데를 받는다(배는 배 색).
- 고리 하나 = 한 쪽 겉면의 구멍이라 막아도 다른 부위(날개 ↔ 몸)를 새로 잇지 않는다 — 다만 고리가 틈 양쪽을 한 바퀴 돌면 그 틈을 잇는다. 그래서 막은 뒤
  리깅 검사(`bird_mesh_check.py` 붙은 모서리)를 다시 본다. 정점 자리는 그대로(합친 정점만 빠짐).
- `--uv-only`: 정점 합치기 · 구멍 막기 없이 **막 면 UV 만** 가장 가까운 진짜 면 UV 로 — 정점 수 · 자리 · 면이 그대로라 리깅 세트를 굽는 중인 메시에도 쓴다
  (페리톤 · 늪새 배의 평평한 한 색 조각 — 메인 12-02).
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
MAXP = float(argv[argv.index("--max-perim") + 1]) if "--max-perim" in argv else 0.6
DRY = "--dry" in argv
ALL = "--all" in argv
UVONLY = "--uv-only" in argv

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
o = next(o for o in bpy.context.scene.objects if o.type == "MESH")
mw = o.matrix_world.copy()
o.data.transform(mw)
o.matrix_world = Matrix.Identity(4)
bm = bmesh.new()
bm.from_mesh(o.data)
uvl = bm.loops.layers.uv.active
if not UVONLY:
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bnd = [] if UVONLY else [e for e in bm.edges if e.is_boundary]

# 경계 고리 모으기
seen, loops = set(), []
for e0 in bnd:
    if e0 in seen:
        continue
    stack, comp = [e0], []
    seen.add(e0)
    while stack:
        e = stack.pop()
        comp.append(e)
        for v in e.verts:
            for e2 in v.link_edges:
                if e2.is_boundary and e2 not in seen:
                    seen.add(e2)
                    stack.append(e2)
    closed = all(sum(1 for e2 in v.link_edges if e2.is_boundary) == 2 for e in comp for v in e.verts)
    loops.append((comp, closed, sum(e.calc_length() for e in comp)))
fill = [] if UVONLY else loops if ALL else [l for l in loops if l[1] and l[2] <= MAXP]
print(f"[holes] 경계 모서리 {len(bnd)} · 고리 {len(loops)}(닫힘 {sum(1 for l in loops if l[1])}) · 막을 고리 {len(fill)} · 둘레 합 {sum(l[2] for l in fill):.3f} m"
      f" · 가장 긴 둘레 {max((l[2] for l in fill), default=0) * 1000:.0f} mm")
if DRY:
    raise SystemExit(0)
old = set(bm.faces)
for comp, _, _ in fill:
    bmesh.ops.holes_fill(bm, edges=comp, sides=0)
new = [f for f in bm.faces if f not in old]
if new:
    res = bmesh.ops.triangulate(bm, faces=new)
    new = res["faces"]
bm.normal_update()


def is_cap(f):
    u0 = f.loops[0][uvl].uv
    return all((lp[uvl].uv - u0).length < 1e-7 for lp in f.loops[1:])


newset = set(new)
bad = newset | {f for f in bm.faces if f not in newset and is_cap(f)}
real = [f for f in bm.faces if f not in bad]
kd = KDTree(len(real))
for i, f in enumerate(real):
    kd.insert(f.calc_center_median(), i)
kd.balance()
for f in bad:
    _, i, _ = kd.find(f.calc_center_median())
    src = real[i]
    cu = sum((lp[uvl].uv for lp in src.loops), src.loops[0][uvl].uv * 0) / len(src.loops)
    for lp in f.loops:
        lp[uvl].uv = cu
    if f in newset:   # 막은 면은 이웃 면과 같은 쪽을 보게
        if f.normal.dot(src.normal) < 0:
            f.normal_flip()
left = sum(1 for e in bm.edges if e.is_boundary)
bm.to_mesh(o.data)
o.data.update()
mat = o.active_material
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_texcoords=True, export_normals=True, export_materials="EXPORT")
bpy.ops.wm.save_as_mainfile(filepath=os.path.splitext(OUT)[0] + ".blend")
print(f"[holes] 막은 면 {len(new)} · 막 면 UV 옮김 {len(bad) - len(newset)} · 남은 경계 모서리 {left} → {OUT}")
