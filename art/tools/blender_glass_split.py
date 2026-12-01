"""생물 몸의 한 부위를 「유리 겉껍질 + 안쪽 심」으로 나눈다 — 반투명 부위(2026-12-02, 루 카르콜 달팽이 껍데기).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_glass_split.py -- <몸.glb> <유리.glb> \
        [--min-sat 0.28] [--zmin 0.25] [--box "x0,x1,y0,y1,z0,z1"] [--smooth 3] [--core-depth 0.04] [--glass-offset 0.012] [--falloff 8]

- 고르기: 면마다 UV 자리의 기본색 텍스처 채도 평균 ≥ min-sat 이고 면 가운데 높이 ≥ 키 × zmin — 달팽이 껍데기(청록 · 주황 소용돌이)만,
  몸(채도 낮은 회녹)은 빠진다. --box(경계 상자 비율)로 자리도 묶는다 — 달팽이 목의 푸른 점박이 살갗이 채도로 섞였다 → "0,1,0.33,1,0,1". 이웃 면 다수결을 smooth 번 해 가장자리를 깨끗이.
- 유리 겉껍질(<유리.glb>): 고른 면을 복사해 법선 바깥으로 glass-offset(m) — UV 그대로라 언리얼 유리 MI 가 몸 텍스처를 옅게 쓴다. 반투명은 나나이트가 못 그려 따로 메시.
- 안쪽 심(몸 GLB 에 남음): 고른 면을 법선 안으로 core-depth(m) 밀어 유리와 심 사이에 깊이를 만든다. 둘 다 부위 둘레(경계)에서 falloff 고리만큼은 0 → 몸과 틈 없이 붙는다.
  콘셉트 「유리 같은 껍데기 안으로 소용돌이가 비친다」 — 심의 소용돌이 텍스처 · 발광이 유리 너머로 보인다.
- 몸 GLB 는 덮어쓰고 .blend 도 저장한다.
"""
import os
import sys

import bmesh
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = os.path.abspath(argv[0]), os.path.abspath(argv[1])


def opt(name, default, cast=float):
    return cast(argv[argv.index(name) + 1]) if name in argv else default


MINSAT = opt("--min-sat", 0.28)
ZMIN = opt("--zmin", 0.25)
SMOOTH = opt("--smooth", 3, int)
CORE = opt("--core-depth", 0.04)
OFF = opt("--glass-offset", 0.012)
FALL = opt("--falloff", 8, int)
BOX = [float(c) for c in opt("--box", "0,1,0,1,0,1", str).split(",")]   # 경계 상자 비율 x0,x1,y0,y1,z0,z1

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
ob = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
mat = ob.data.materials[0]
img = next(n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and "basecolor" in n.image.name.lower()) \
    if any(n.type == "TEX_IMAGE" and n.image and "basecolor" in n.image.name.lower() for n in mat.node_tree.nodes) \
    else next(n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image)
w, h = img.size
px = np.empty(w * h * 4, np.float32)
img.pixels.foreach_get(px)
px = px.reshape(h, w, 4)[..., :3]
mx, mn = px.max(-1), px.min(-1)
sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)

bm = bmesh.new()
bm.from_mesh(ob.data)
bm.faces.ensure_lookup_table()
uvl = bm.loops.layers.uv.active
lo = [min(v.co[a] for v in bm.verts) for a in range(3)]
hi = [max(v.co[a] for v in bm.verts) for a in range(3)]
z0, z1 = lo[2], hi[2]


def in_box(c):
    return all(BOX[2 * a] <= (c[a] - lo[a]) / max(hi[a] - lo[a], 1e-6) <= BOX[2 * a + 1] for a in range(3))


sel = set()
for f in bm.faces:
    ss = []
    for lp in f.loops:
        u, v = lp[uvl].uv
        ss.append(sat[min(h - 1, max(0, int(v * h))), min(w - 1, max(0, int(u % 1.0 * w)))])
    c = f.calc_center_median()
    if np.mean(ss) >= MINSAT and c.z >= z0 + (z1 - z0) * ZMIN and in_box(c):
        sel.add(f.index)
# 이음매로 갈린 이웃도 이어지게 — 같은 자리 정점 묶음으로 면 이웃을 찾는다
key = lambda co: (round(co.x * 2000), round(co.y * 2000), round(co.z * 2000))
vk = {v.index: key(v.co) for v in bm.verts}
faces_of = {}
for f in bm.faces:
    for v in f.verts:
        faces_of.setdefault(vk[v.index], []).append(f.index)
nbr = {f.index: set(i for v in f.verts for i in faces_of[vk[v.index]]) - {f.index} for f in bm.faces}
for _ in range(SMOOTH):
    new = set()
    for f in bm.faces:
        k = sum(1 for n in nbr[f.index] if n in sel)
        inside = f.index in sel
        if (inside and k >= len(nbr[f.index]) * 0.35) or (not inside and k >= len(nbr[f.index]) * 0.5):
            new.add(f.index)
    sel = new
# 가장 큰 덩어리만(떨어진 점 무늬 제외)
seen, best = set(), set()
for s in sel:
    if s in seen:
        continue
    comp, stack = set(), [s]
    while stack:
        c = stack.pop()
        if c in comp:
            continue
        comp.add(c)
        stack += [n for n in nbr[c] if n in sel and n not in comp]
    seen |= comp
    if len(comp) > len(best):
        best = comp
sel = best
# 경계에서의 고리 거리(정점 묶음 단위) → 0 ~ 1 무게
selkeys = set(vk[v.index] for i in sel for v in bm.faces[i].verts)
border = set()
for i in sel:
    for v in bm.faces[i].verts:
        if any(n not in sel for n in faces_of[vk[v.index]]):
            border.add(vk[v.index])
keynbr = {}
for e in bm.edges:
    a, b = vk[e.verts[0].index], vk[e.verts[1].index]
    if a in selkeys and b in selkeys:
        keynbr.setdefault(a, set()).add(b)
        keynbr.setdefault(b, set()).add(a)
dist = {k: 0 for k in border}
front = list(border)
while front:
    nxt = []
    for k in front:
        for n in keynbr.get(k, ()):
            if n not in dist:
                dist[n] = dist[k] + 1
                nxt.append(n)
    front = nxt
wt = {k: min(1.0, dist.get(k, FALL) / FALL) for k in selkeys}
wt = {k: x * x * (3 - 2 * x) for k, x in wt.items()}
# 묶음마다 평균 법선
nsum = {}
for i in sel:
    f = bm.faces[i]
    for v in f.verts:
        nsum[vk[v.index]] = nsum.get(vk[v.index], f.normal * 0) + f.normal
nrm = {k: n.normalized() for k, n in nsum.items()}

# 유리 겉껍질 — 고른 면을 복사해 바깥으로
gb = bmesh.new()
guv = gb.loops.layers.uv.new("UVMap")
vmap = {}
for i in sel:
    f = bm.faces[i]
    vs = []
    for v in f.verts:
        if v.index not in vmap:
            k = vk[v.index]
            vmap[v.index] = gb.verts.new(v.co + nrm[k] * OFF * wt[k])
        vs.append(vmap[v.index])
    nf = gb.faces.new(vs)
    for lp, olp in zip(nf.loops, f.loops):
        lp[guv].uv = olp[uvl].uv
gme = bpy.data.meshes.new("Glass")
gb.to_mesh(gme)
gb.free()
gl = bpy.data.objects.new(os.path.splitext(os.path.basename(DST))[0], gme)
bpy.context.scene.collection.objects.link(gl)
gl.matrix_world = ob.matrix_world.copy()
gl.data.materials.append(bpy.data.materials.new("Glass"))
for p in gl.data.polygons:
    p.use_smooth = True

# 안쪽 심 — 같은 면을 안으로
moved = set()
for i in sel:
    for v in bm.faces[i].verts:
        if v.index not in moved:
            k = vk[v.index]
            v.co -= nrm[k] * CORE * wt[k]
            moved.add(v.index)
bm.to_mesh(ob.data)
bm.free()

bpy.ops.object.select_all(action="DESELECT")
gl.select_set(True)
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", use_selection=True, export_texcoords=True, export_normals=True, export_materials="NONE")
bpy.data.objects.remove(gl)
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=SRC, export_format="GLB", use_selection=True, export_texcoords=True, export_normals=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.splitext(SRC)[0] + ".blend")
print(f"[glass] 고른 면 {len(sel)} / {len(ob.data.polygons)} · 경계 묶음 {len(border)} · 유리 → {DST}")
