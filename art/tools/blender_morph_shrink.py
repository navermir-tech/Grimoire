"""성별 부위를 줄인 **암컷 몸**을 굽는다 — Q342 재칼로프 암컷 뿔(docs/art/creature-3d.md 「암컷 뿔」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_morph_shrink.py -- <리깅.glb> <암컷.glb> --scale 0.5 --bones Head_1,Head_2,bone_6,bone_8

- 줄일 정점(마스크) = 기본색 텍스처가 그 색상(Hue) 범위 · 채도 ≥ 0.2 · 밝기 ≥ --min-val 인 자리 **그리고** 그 정점의 가장 큰 가중치 뼈가
  --bones 중 하나. 재칼로프 뿔은 따로 뼈가 없이 머리 · 귀 뼈(Head_1 · Head_2 · bone_6 · bone_8)에 섞여 묶여 있어(Tripo 자동 리깅 — 뿔 끝이
  귀 뼈를 따름) 「머리 · 귀 뼈 + 밝은 연두 텍스처」로 고르고 모서리를 따라 넓힌다. 귀 안 잎맥(어두운 연두)은 밝기로 빠진다.
- 마스크 정점을 좌우(X 부호)로 나눠 쪽마다 밑동(가장 낮은 10 % 정점의 가운데)으로 --scale 배 줄여 메시에 굽는다(0 까지는 안 줄임).
- 같은 뼈대 · 동작으로 내보낸다 — 언리얼에서 수컷 몸의 스켈레톤을 쓰게 하면(import_creature_rig.py GRIM_RIG_SHARE_SKELETON) 애님을 같이 쓴다.
  게임은 종 정의 RigBody.FemaleMesh 로 암컷에게 이 몸을 준다. 처음엔 셰이프 키(런타임 모프 타깃)로 했으나 깊이 · 속도 패스가 모프 전
  모양으로 그려 작은 뿔이 검고 큰 뿔 자국이 남았다(12-01) — 메시를 따로 둔다.
"""
import colorsys
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


SCALE = float(opt("--scale", "0.5"))
HUE = [float(x) for x in opt("--hue", "0.18,0.40").split(",")]
MIN_VAL = float(opt("--min-val", "0.45"))  # 밝기 하한 — 재칼로프 뿔(밝은 연두) · 귀 안 잎맥(어두운 연두)을 가른다
BONES = [b for b in opt("--bones", "Head_1").split(",") if b]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
scene = bpy.context.scene
arm = next(o for o in scene.objects if o.type == "ARMATURE")
mesh = next(o for o in scene.objects if o.type == "MESH" and o.vertex_groups and len(o.data.polygons) > 200)
for o in list(scene.objects):
    if o.type == "MESH" and o != mesh:
        bpy.data.objects.remove(o, do_unlink=True)

# 기본색 텍스처
img = None
for slot in mesh.material_slots:
    if slot.material and slot.material.use_nodes:
        for n in slot.material.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image and "normal" not in n.image.name.lower() and "rm" not in n.image.name.lower().split("_")[-1]:
                img = img or n.image
assert img, "기본색 텍스처를 못 찾음"
W, H = img.size
px = list(img.pixels)
uv = mesh.data.uv_layers.active.data
groups = {g.index: g.name for g in mesh.vertex_groups}
want = {i for i, n in groups.items() if any(n == b or n.endswith("::" + b) for b in BONES)}

green = [0] * len(mesh.data.vertices)
seen = [0] * len(mesh.data.vertices)
for loop in mesh.data.loops:
    u, v = uv[loop.index].uv
    x = min(W - 1, max(0, int((u % 1.0) * W)))
    y = min(H - 1, max(0, int((v % 1.0) * H)))
    k = (y * W + x) * 4
    h, s, val = colorsys.rgb_to_hsv(px[k], px[k + 1], px[k + 2])
    seen[loop.vertex_index] += 1
    if HUE[0] <= h <= HUE[1] and s >= 0.2 and val >= MIN_VAL:
        green[loop.vertex_index] += 1
mask = []
for v in mesh.data.vertices:
    top = max(v.groups, key=lambda g: g.weight, default=None)
    ok = top is not None and top.group in want and seen[v.index] and green[v.index] * 2 >= seen[v.index]
    mask.append(ok)
n = sum(mask)
assert n > 0, "마스크 정점 0"

co = [v.co.copy() for v in mesh.data.vertices]
# 텍스처 색만으로는 귀 안 밝은 잎맥도 걸려 귀가 뿔 밑동 쪽으로 끌려 구멍이 났다(12-01 둘째 판) →
# 뿔 줄기(밑동 3 cm 안) 정점에서 시작해 마스크 정점끼리 이어진 것만 남긴다. glTF 가져오기는 UV 이음에서 정점을 갈라
# 모서리가 끊기므로 같은 자리 정점도 이웃으로 본다.
nbr = [[] for _ in co]
for e in mesh.data.edges:
    a_, b_ = e.vertices
    nbr[a_].append(b_)
    nbr[b_].append(a_)
same = {}
for i, c in enumerate(co):
    same.setdefault((round(c.x, 4), round(c.y, 4), round(c.z, 4)), []).append(i)
for ids in same.values():
    for i in ids:
        nbr[i].extend(j for j in ids if j != i)
cand = [i for i, m in enumerate(mask) if m]
zs = sorted(co[i].z for i in cand)
floor_z = zs[max(0, len(zs) // 10 - 1)]
stem = {}
for side in (True, False):
    ids = [i for i in cand if (co[i].x >= 0) == side and co[i].z <= floor_z + 0.01]
    if ids:
        stem[side] = sum((co[i] for i in ids), Vector()) / len(ids)
keep = [False] * len(co)
stack = [i for i in cand if (co[i].x >= 0) in stem and (co[i] - stem[co[i].x >= 0]).length < 0.03]
for i in stack:
    keep[i] = True
while stack:
    i = stack.pop()
    for j in nbr[i]:
        if mask[j] and not keep[j]:
            keep[j] = True
            stack.append(j)
print(f"[morph] 색으로 고른 {n} → 뿔 줄기에 이어진 것만 {sum(keep)}(귀 잎맥 등 {n - sum(keep)} 뺌)")
mask = keep
n = sum(mask)
sides = {}
for i, m in enumerate(mask):
    if m:
        sides.setdefault(co[i].x >= 0, []).append(i)
pivots = {}
for side, ids in sides.items():
    zs = sorted(co[i].z for i in ids)
    cut = zs[max(0, len(zs) // 10 - 1)]
    base = [co[i] for i in ids if co[i].z <= cut]
    pivots[side] = sum(base, Vector()) / len(base)
    top = max(co[i].z for i in ids)
    print(f"[morph] {'왼' if side else '오른'}쪽 뿔 정점 {len(ids)} · 밑동 {tuple(round(c, 3) for c in pivots[side])} · 높이 {top - pivots[side].z:.3f}")

for i, m in enumerate(mask):
    if m:
        p = pivots[co[i].x >= 0]
        mesh.data.vertices[i].co = p + (co[i] - p) * SCALE
mesh.data.update()
print(f"[morph] 구움 — 정점 {n}/{len(mask)} · {SCALE} 배")

# 동작은 NLA 트랙으로 모두 내보낸다
acts = list(bpy.data.actions)
for a in acts:
    a.use_fake_user = True
if arm.animation_data:
    arm.animation_data.action = None
    for tr in list(arm.animation_data.nla_tracks):
        arm.animation_data.nla_tracks.remove(tr)
else:
    arm.animation_data_create()
for a in acts:
    tr = arm.animation_data.nla_tracks.new()
    tr.name = a.name
    tr.strips.new(a.name, 0, a)
has_col = bool(mesh.data.color_attributes)
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=True, export_animation_mode="ACTIONS",
                          export_vertex_color="ACTIVE" if has_col else "MATERIAL")
print(f"[morph] 저장 {DST} — 동작 {[a.name for a in acts]}")
