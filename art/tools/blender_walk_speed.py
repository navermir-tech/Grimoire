"""리깅 GLB 의 제자리 걷기에서 「발이 미끄러지지 않는 이동 속도」를 잰다 — 종 정의 RigBody.WalkAnimSpeed(Q253).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_walk_speed.py -- <리깅.glb> [발뼈 접미 _Limb_3] [동작 이름 — 여럿이면(run 등)]

발 뼈(이름 끝이 접미와 같은 것)마다 프레임별 월드 위치를 보고, 땅에 닿은 프레임(가장 낮은 높이 + 2 cm 안)에서 발이 몸 앞뒤 축으로
뒤로 미는 속도의 가운데 값을 낸다. 제자리 걷기에서 땅에 닿은 발이 뒤로 가는 속도 = 몸이 앞으로 가야 하는 속도.
"""
import statistics
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
SRC = argv[0]
SUFFIX = argv[1] if len(argv) > 1 else "_Limb_3"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
scene = bpy.context.scene
arm = next(o for o in scene.objects if o.type == "ARMATURE")
action = arm.animation_data.action if arm.animation_data else bpy.data.actions[0]
if len(argv) > 2:  # 동작 고르기(걷기 · run …) — NLA 트랙은 지워 그 동작만
    action = next(a for a in bpy.data.actions if a.name == argv[2] or a.name.endswith(argv[2]))
    arm.animation_data.action = action
    for tr in list(arm.animation_data.nla_tracks):
        arm.animation_data.nla_tracks.remove(tr)
f0, f1 = int(action.frame_range[0]), int(action.frame_range[1])
fps = scene.render.fps / scene.render.fps_base
feet = [b for b in arm.pose.bones if b.name.endswith(SUFFIX)]
# 몸 앞뒤 축: 머리 쪽(Head 뼈) − 꼬리 쪽 — Tripo 네발은 머리가 -Y
head = next((b for b in arm.data.bones if "Head" in b.name), None)
tail = next((b for b in arm.data.bones if "Tail" in b.name), None)
fwd = (head.head_local - tail.head_local) if head and tail else None
axis = 1 if fwd is None or abs(fwd.y) >= abs(fwd.x) else 0
sign = (1 if (fwd[axis] if fwd else -1) > 0 else -1)
track = {b.name: [] for b in feet}
for f in range(f0, f1 + 1):
    scene.frame_set(f)
    for b in feet:
        p = arm.matrix_world @ b.head
        track[b.name].append((f, p[axis] * sign, p.z))
speeds = []
for name, pts in track.items():
    zmin = min(z for _, _, z in pts)
    for (fa, xa, za), (fb, xb, zb) in zip(pts, pts[1:]):
        if za < zmin + 0.02 and zb < zmin + 0.02:
            v = -(xb - xa) * fps / (fb - fa)  # 앞쪽 좌표가 줄어드는 속도 = 발이 뒤로
            if v > 0:
                speeds.append(v)
    print(f"[walk] {name}: 높이 최저 {zmin:.3f} m, 닿은 칸 {sum(1 for _, _, z in pts if z < zmin + 0.02)}/{len(pts)}")
print(f"[walk] 동작 {action.name} 프레임 {f0}~{f1} @ {fps:.0f} fps = {(f1 - f0) / fps:.2f} s, 축 {'XY'[axis]}{'+' if sign > 0 else '-'}")
if speeds:
    print(f"[walk] 발 미끄러짐 없는 속도 가운데 {statistics.median(speeds) * 100:.0f} cm/s (사분 {statistics.quantiles(speeds, n=4)[0] * 100:.0f} ~ {statistics.quantiles(speeds, n=4)[2] * 100:.0f}, 표본 {len(speeds)})")
else:
    print("[walk] 땅에 닿은 칸을 못 찾음")
