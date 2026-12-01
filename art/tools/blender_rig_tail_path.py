"""꼬리 뼈를 꺾은선(마디) 위에 다시 놓고 꼬리 정점 무게를 마디대로 다시 칠한다 — 라이쥬 번개 꼬리(2026-12-02).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_rig_tail_path.py -- <SK_rigify.glb> <결과.glb> \
        --path "y0,z0;y1,z1;…" [--bones spine.003,spine.002,spine.001,spine] [--material RaijuTail] [--blend 0.03]

- 공용 네발 뼈대(늑대 메타리그 이름)의 꼬리 뼈 넷은 꼬리 정점 거리 사분위로 곧게 놓인다 — 꺾인 꼬리(blender_tail_rebuild.py)에서는 꺾임과 뼈 마디가 어긋난다.
  뼈 i 를 꺾은선의 점 i → 점 i+1 에 놓아 **마디마다 뼈 하나**(라이쥬: 엉덩이 → 위뒤 → 뒤아래 → 위뒤 → 뒤아래 = 뼈 넷 · 꺾임 셋).
  첫 뼈의 머리는 골반(부모 뼈) 끝에 붙은 그대로 두고 꼬리 끝을 점 1 로.
- 굴림: 뼈 로컬 X = 몸 옆(+X) — 공용 뼈대 규칙(굽힘 축이 모든 뼈에서 같음).
- 무게: 꼬리 재질 슬롯 면의 정점만 — 꺾은선 위 가장 가까운 자리의 마디 뼈 1, 꺾임 둘레 ±blend(m) 안에서는 이웃 마디와 선형으로 나눔,
  뿌리 쪽 첫 blend 는 골반 뼈와 나눔. 다른 정점 무게는 그대로. 뼈 이름 · 위계는 바꾸지 않는다(언리얼 · RigBody 계약).
"""
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = os.path.abspath(argv[0]), os.path.abspath(argv[1])


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


PATH = [Vector((0.0, float(p.split(",")[0]), float(p.split(",")[1]))) for p in opt("--path", "").split(";")]
BONES = opt("--bones", "spine.003,spine.002,spine.001,spine").split(",")
MAT = opt("--material", "RaijuTail")
BLEND = float(opt("--blend", "0.03"))
assert len(PATH) == len(BONES) + 1, "꺾은선 점 수 = 뼈 수 + 1"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
arm = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"][0]
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.parent == arm or (o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers))]
mw_inv = arm.matrix_world.inverted()

# 뼈 놓기
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
pts = [mw_inv @ p for p in PATH]
pts[0] = eb[BONES[0]].head.copy()                      # 골반 끝에 붙은 뿌리
for i, name in enumerate(BONES):
    b = eb[name]
    b.use_connect = False
    b.head = pts[i]
    b.tail = pts[i + 1]
    d = (b.tail - b.head).normalized()
    z = Vector((1, 0, 0)).cross(d).normalized()
    b.align_roll(z)
    if i > 0:
        b.use_connect = True
parent_name = eb[BONES[0]].parent.name if eb[BONES[0]].parent else None
bpy.ops.object.mode_set(mode="OBJECT")
wpts = [arm.matrix_world @ p for p in pts]
seglen = [(wpts[i + 1] - wpts[i]).length for i in range(len(BONES))]
cum = [0.0]
for L in seglen:
    cum.append(cum[-1] + L)

# 무게
n = 0
for ob in meshes:
    me = ob.data
    slot = next((i for i, m in enumerate(me.materials) if m and m.name.startswith(MAT)), None)
    if slot is None:
        continue
    vids = set()
    for p in me.polygons:
        if p.material_index == slot:
            vids.update(p.vertices)
    groups = {name: (ob.vertex_groups.get(name) or ob.vertex_groups.new(name=name)) for name in BONES + ([parent_name] if parent_name else [])}
    for vi in vids:
        co = ob.matrix_world @ me.vertices[vi].co
        best = None
        for i in range(len(BONES)):
            a, b = wpts[i], wpts[i + 1]
            ab = b - a
            t = max(0.0, min(1.0, (co - a).dot(ab) / max(ab.length_squared, 1e-9)))
            d = (co - (a + ab * t)).length
            if best is None or d < best[0]:
                best = (d, i, t)
        _, i, t = best
        s = cum[i] + t * seglen[i]                       # 꼬리 뿌리에서 거리
        w = {}
        # 이웃 마디와 꺾임 둘레에서 나눔
        if i > 0 and s - cum[i] < BLEND:
            f = 0.5 + 0.5 * (s - cum[i]) / BLEND
            w[BONES[i]] = f
            w[BONES[i - 1]] = 1 - f
        elif i < len(BONES) - 1 and cum[i + 1] - s < BLEND:
            f = 0.5 + 0.5 * (cum[i + 1] - s) / BLEND
            w[BONES[i]] = f
            w[BONES[i + 1]] = 1 - f
        else:
            w[BONES[i]] = 1.0
        if i == 0 and parent_name and s < BLEND * 2:     # 뿌리는 골반과
            f = s / (BLEND * 2)
            w = {k: v * f for k, v in w.items()}
            w[parent_name] = 1 - f
        for g in ob.vertex_groups:                       # 이 정점의 다른 무게는 지움
            try:
                g.remove([vi])
            except RuntimeError:
                pass
        for k, v in w.items():
            if v > 1e-4:
                groups[k].add([vi], v, "REPLACE")
        n += 1
print(f"[tail-path] 뼈 {len(BONES)} 을 꺾은선에 놓음(마디 길이 {[round(l * 100) for l in seglen]} cm) · 꼬리 정점 {n} 다시 칠함")
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", use_selection=True, export_skins=True, export_animations=True)
print(f"[tail-path] 저장 {DST}")
