# rig_pose_bounds.py -- <세트.glb> : 쉰 자세 경계와 동작 전부의 경계를 견줘, 언리얼 메시 경계를 얼마나 넓혀야 하는지 낸다(m, 블렌더 축).
# 게임은 고정 경계(쉰 자세 상자)를 써서, 동작이 상자 밖으로 나가면 바닥에 옛 그림자 조각이 남는다 — docs/art/rigging-guide.md 「경계 넓히기」.
# 마지막 줄 BoundsExt "가로,위"(cm, 5 단위 올림)를 Scripts/Creatures/import_rig_bodies.ps1 의 BoundsExt · import_local_body.ps1 -BoundsExt 에 넣는다.
#   blender -b --factory-startup -P art/tools/rig_pose_bounds.py -- art/creatures/thunder-hawk/rig/SK_ThunderHawk_set.glb
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=argv[0])
scene = bpy.context.scene
arm = next(o for o in scene.objects if o.type == "ARMATURE")
o = next(o for o in scene.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers))


def bbox(co):
    lo = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
    hi = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
    return lo, hi


rest = bbox([o.matrix_world @ v.co for v in o.data.vertices])
print(f"[pb] 쉰 경계 lo {tuple(round(x, 3) for x in rest[0])} hi {tuple(round(x, 3) for x in rest[1])}")
tot_lo, tot_hi = rest[0].copy(), rest[1].copy()
for act in sorted(bpy.data.actions, key=lambda a: a.name):
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if getattr(act, "slots", None) and len(act.slots):
        ad.action_slot = act.slots[0]
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    alo, ahi = None, None
    for fr in range(f0, f1 + 1):  # 매 프레임 — 두 프레임마다 보면 가장 멀리 나간 순간을 놓친다(천둥새 flap 7.86 → 8.29 m)
        scene.frame_set(fr)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        lo, hi = bbox([ev.matrix_world @ v.co for v in me.vertices])
        ev.to_mesh_clear()
        alo = lo if alo is None else Vector(map(min, alo, lo))
        ahi = hi if ahi is None else Vector(map(max, ahi, hi))
    over_lo = [round(max(0.0, rest[0][i] - alo[i]), 3) for i in range(3)]
    over_hi = [round(max(0.0, ahi[i] - rest[1][i]), 3) for i in range(3)]
    print(f"[pb] {act.name}: lo {tuple(round(x, 2) for x in alo)} hi {tuple(round(x, 2) for x in ahi)} · 쉰 경계 밖 −{over_lo} +{over_hi}")
    tot_lo = Vector(map(min, tot_lo, alo))
    tot_hi = Vector(map(max, tot_hi, ahi))
print(f"[pb] 전체: 밖 − {[round(rest[0][i] - tot_lo[i], 3) for i in range(3)]} + {[round(tot_hi[i] - rest[1][i], 3) for i in range(3)]}")
import math
side = max(max(rest[0][i] - tot_lo[i], tot_hi[i] - rest[1][i]) for i in (0, 1))
up = tot_hi[2] - rest[1][2]
print(f"[pb] BoundsExt \"{math.ceil(max(0.0, side) * 20) * 5},{math.ceil(max(0.0, up) * 20) * 5}\"")
