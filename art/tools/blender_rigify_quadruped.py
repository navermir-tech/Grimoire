"""블렌더 Rigify 네발 공용 뼈대(늑대 메타리그)를 생물 메시에 맞춰 붙인다 — Q253 ③(docs/art/creature-3d.md 「리깅 세 길 견줌」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_rigify_quadruped.py -- <메시.glb> <결과.glb> [면 25000]

1. 메시를 합치고 면을 줄인다(Q307 — 스켈레탈은 나나이트가 아니라 2 ~ 3만 면).
2. Rigify 늑대 메타리그를 넣고, 게임에 쓸 뼈만 남긴다(척추 · 목 · 머리 · 꼬리 · 다리 넷 × 어깨/허벅지 · 정강이 · 발 · 발끝 —
   얼굴 · 발가락 · 가슴 · 골반 보조 뼈는 뺀다). 맨 위에 root 를 둔다(Tripo 리깅의 Root 와 같은 자리 — 언리얼 리타깃 뿌리).
   이 뼈대가 「네발 공용」: 늑대 · 여우 · 멧돼지 · 말이 같은 이름 · 같은 위계를 쓰고 동작은 언리얼 IK 리타깃으로 나눠 쓴다.
3. 맞추기: 뼈대 전체를 메시 경계 상자에 축마다 맞춘 뒤, 다리 넷은 메시 발 자리(바닥 8 % 높이 정점 무리 — 앞뒤 · 좌우로 넷)로
   다리 사슬을 옮긴다. 손으로 고친 것이 아니라 자동이라 어깨 · 엉덩이 자리는 대략이다(어색하면 고친다 — 사용자 Q253).
4. 자동 가중치(뼈 열 — 실패하면 엔벨로프)로 묶고 내보낸다(애니메이션 없음 — 언리얼에서 리타깃).
메시는 머리가 -Y(blender_cleanup.py 결과)라 늑대 메타리그(머리 -Y)와 같은 방향이다.
"""
import sys

import addon_utils
import bmesh
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]
FACES = int(argv[2]) if len(argv) > 2 else 25000

KEEP_PREFIX = ("spine", "shoulder.", "front_thigh.", "front_shin.", "front_foot.", "front_toe.", "thigh.", "shin.", "foot.", "toe.")
LEGS = {  # 사슬 이름 → (앞?, 왼쪽?)
    ("shoulder", "front_thigh", "front_shin", "front_foot", "front_toe"): True,
    ("thigh", "shin", "foot", "toe"): False,
}

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("rigify", default_set=True)
bpy.ops.import_scene.gltf(filepath=SRC)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and len(o.data.polygons) > 200]
for o in list(bpy.context.scene.objects):
    if o not in meshes:
        bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
mesh = bpy.context.view_layer.objects.active
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
before = len(mesh.data.polygons)
if before > FACES:
    dec = mesh.modifiers.new("dec", "DECIMATE")
    dec.ratio = FACES / before
    bpy.ops.object.modifier_apply(modifier=dec.name)
# 뼈 열 가중치는 닫힌 메시에서만 풀린다 — Tripo 메시는 UV 이음마다 정점이 갈라져 있어 「열 풀이 실패」로 전부 비었다(12-01 불씨여우).
# 같은 자리 정점을 붙인다(UV 는 면 모서리마다라 그대로).
bm = bmesh.new()
bm.from_mesh(mesh.data)
nv = len(bm.verts)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
bm.to_mesh(mesh.data)
bm.free()
print(f"[rigify] 메시 {mesh.name}: 면 {before} → {len(mesh.data.polygons)}, 정점 붙임 {nv} → {len(mesh.data.vertices)}")

vs = [mesh.matrix_world @ v.co for v in mesh.data.vertices]
mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
size = mx - mn
# 발 자리: 바닥 8 % 높이 정점을 앞뒤(가운데 y 기준) · 좌우(x 부호)로 넷
low = [v for v in vs if v.z < mn.z + size.z * 0.08]
cy = (mn.y + mx.y) / 2
feet = {}
for front in (True, False):
    for left in (True, False):
        g = [v for v in low if ((v.y < cy) == front) and ((v.x > 0) == left)]
        if g:
            feet[(front, left)] = sum(g, Vector()) / len(g)
print(f"[rigify] 경계 {tuple(round(c, 3) for c in mn)} ~ {tuple(round(c, 3) for c in mx)}, 발 {[(k, tuple(round(c, 3) for c in v)) for k, v in feet.items()]}")

bpy.ops.object.armature_wolf_metarig_add()
arm = bpy.context.object
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
for b in list(eb):
    if not b.name.startswith(KEEP_PREFIX):
        eb.remove(b)
# 메타리그 경계 → 메시 경계(축마다)
pts = [b.head for b in eb] + [b.tail for b in eb]
amn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
amx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
k = Vector(((size.x * 0.8) / max(amx.x - amn.x, 1e-6), size.y / max(amx.y - amn.y, 1e-6), size.z / max(amx.z - amn.z, 1e-6)))
acx = (amn.x + amx.x) / 2
mcx = (mn.x + mx.x) / 2


def fit(p):
    return Vector((mcx + (p.x - acx) * k.x, mn.y + (p.y - amn.y) * k.y, mn.z + (p.z - amn.z) * k.z))


for b in eb:
    b.head, b.tail = fit(b.head.copy()), fit(b.tail.copy())
# 다리 사슬을 발 자리로
for chain, front in LEGS.items():
    for side, left in ((".L", True), (".R", False)):
        target = feet.get((front, left))
        toe = eb.get(chain[-1] + side)
        if target is None or toe is None:
            continue
        d = Vector((target.x - toe.head.x, target.y - toe.head.y, 0.0))
        for n in chain[1:] if chain[0] == "shoulder" else chain:  # 어깨뼈는 몸에 붙여 두고 앞다리부터
            b = eb.get(n + side)
            if b:
                b.head += d
                b.tail += d
        print(f"[rigify] {chain[-1]}{side} → 발 자리로 {tuple(round(c, 3) for c in d)}")
root = eb.new("root")
root.head = Vector((mcx, (mn.y + mx.y) / 2, mn.z))
root.tail = root.head + Vector((0, -0.1 * size.y, 0))
for b in eb:
    if b.parent is None and b != root:
        b.parent = root
for b in eb:
    b.use_deform = b.name != "root"
names = sorted(b.name for b in eb)
bpy.ops.object.mode_set(mode="OBJECT")
print(f"[rigify] 뼈 {len(names)}: {names}")

bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True)
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
empty = sum(1 for v in mesh.data.vertices if not v.groups)
if empty > len(mesh.data.vertices) * 0.05:
    print(f"[rigify] 뼈 열 가중치가 정점 {empty} 개를 비움 → 엔벨로프로")
    for g in list(mesh.vertex_groups):
        mesh.vertex_groups.remove(g)
    bpy.ops.object.parent_set(type="ARMATURE_ENVELOPE")
    empty = sum(1 for v in mesh.data.vertices if not v.groups)
print(f"[rigify] 가중치 그룹 {len(mesh.vertex_groups)} · 빈 정점 {empty}/{len(mesh.data.vertices)}")
arm.name = "Armature"
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=False)
print(f"[rigify] 저장 {DST}")
