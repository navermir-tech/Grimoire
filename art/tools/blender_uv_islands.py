"""조각(메시 오브젝트)마다 UV 섬 수 · 텍셀 밀도(px/cm)를 잰다 — 깃 날개 생성기가 날개 참고(wingref)의 UV 를 옮겨 쓸 때 무늬가 뭉개지는지 볼 숫자(2026-12-02).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_uv_islands.py -- <메시.glb> [--min-faces 0]

- UV 섬 = UV 가 같은(1e-5) 모서리로 이어진 면 묶음. 섬마다 면 수를 세어 큰 섬 몇 개 · 10 면 아래 잘게 조각난 섬 수를 적는다.
- 텍셀 밀도 = √(Σ UV 넓이 × 텍스처 W × H ÷ Σ 3D 넓이) — 기본색 텍스처 크기로, px/m 를 px/cm 로.
"""
import math
import sys

import bmesh
import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=argv[0])
img = next((i for i in bpy.data.images if "base" in i.name.lower() or i.name.lower().endswith("_bc")), None)
TW, TH = img.size if img else (2048, 2048)
for o in sorted((x for x in bpy.context.scene.objects if x.type == "MESH"), key=lambda x: x.name):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.transform(o.matrix_world)
    uvl = bm.loops.layers.uv.active
    bm.faces.ensure_lookup_table()

    def key(l):
        return (round(l[uvl].uv.x, 5), round(l[uvl].uv.y, 5))
    seen, isl = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        st, c = [f], 0
        seen.add(f.index)
        while st:
            x = st.pop(); c += 1
            for l in x.loops:
                e = l.edge
                for g in e.link_faces:
                    if g.index in seen:
                        continue
                    # 같은 모서리에서 두 면의 UV 가 맞으면 이어진 섬
                    lg = next((m for m in g.loops if m.edge == e), None)
                    if lg is None:
                        continue
                    a = {key(l), key(l.link_loop_next)}
                    b = {key(lg), key(lg.link_loop_next)}
                    if a == b:
                        seen.add(g.index); st.append(g)
        isl.append(c)
    isl.sort(reverse=True)
    uv_area = sum(abs((f.loops[1][uvl].uv - f.loops[0][uvl].uv).cross(f.loops[2][uvl].uv - f.loops[0][uvl].uv)) / 2 for f in bm.faces if len(f.loops) == 3)
    a3 = sum(f.calc_area() for f in bm.faces)
    dens = math.sqrt(uv_area * TW * TH / max(a3, 1e-12)) / 100.0
    print(f"[uvisl] {o.name}: 면 {len(bm.faces)} · UV 섬 {len(isl)}(10 면 아래 {sum(1 for c in isl if c < 10)}) · 큰 섬 {isl[:6]} · 텍셀 밀도 {dens:.1f} px/cm(텍스처 {TW}×{TH}) · 3D 넓이 {a3:.3f} m²")
    bm.free()
