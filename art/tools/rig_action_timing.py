# 구운 세트의 동작 때 재기 — 프레임마다 앞발 뼈 끝 높이와 한 뼈(기본 horn)의 끝 높이 · 좌우 각 · 기울기를 찍는다. 리깅 기준 「유니콘」(보스 동작의 때 — 빛이 나가는 구간 · 앞굽이 닿는 때).
#   blender -b --factory-startup -P art/tools/rig_action_timing.py -- <SK_종_set.glb> [--bone horn] [--actions stomp,beam,chargeup,wake,death]
#   줄: (프레임, [앞발 뼈 끝 높이 m …], 뼈 끝 높이 m, 좌우 각 °(+ = 왼쪽), 기울기 °(+ = 위))
import math
import sys

import bpy

a = sys.argv[sys.argv.index("--") + 1:]
BONE = a[a.index("--bone") + 1] if "--bone" in a else "horn"
WANT = (a[a.index("--actions") + 1] if "--actions" in a else "stomp,beam,chargeup,wake,death").split(",")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a[0])
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
names = [b.name for b in arm.data.bones]
print("BONES", len(names), [n for n in names if "front" in n.lower() or n == BONE])
front = [n for n in names if "front" in n.lower() and ("toe" in n.lower() or "foot" in n.lower())]
print("FRONT", front)
sc = bpy.context.scene
if arm.animation_data is None:
    arm.animation_data_create()
for act in bpy.data.actions:
    nm = act.name
    if not any(k in nm for k in WANT):
        continue
    arm.animation_data.action = act
    try:
        arm.animation_data.action_slot = act.slots[0]
    except Exception:
        pass
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    rows = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        pb = arm.pose.bones
        mw = arm.matrix_world
        fz = min((mw @ pb[n].tail).z for n in front) if front else 0
        fz_each = [round((mw @ pb[n].tail).z, 2) for n in front]
        hb = pb[BONE]
        h0, h1 = mw @ hb.head, mw @ hb.tail
        d = h1 - h0
        yaw = math.degrees(math.atan2(d.x, -d.y))
        pitch = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
        rows.append((f, fz_each, round(h1.z, 2), round(yaw, 1), round(pitch, 1)))
    print("ACTION", nm, f0, f1)
    for r in rows:
        print("  ", r)
