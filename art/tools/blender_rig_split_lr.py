"""왼 · 오 같은 뼈(front_thigh.L · .R 등)에 함께 무게가 있는 정점의 그 무게를 가운데 뼈로 옮긴다 — 좁은 가슴 가죽 찢어짐(2026-12-02, 대롱여우).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_rig_split_lr.py -- <SK.glb> <결과.glb> \
        [--pairs front_thigh:spine.008,thigh:spine.004] [--min 0.05] [--midline 0.7]

- 앞다리 둘 사이 가슴 가죽이 왼 · 오 위팔에 같이 묶이면 걸을 때 두 다리가 반대로 흔들려 가죽이 4 배 넘게 늘어난다(rig_check 「찢어짐 front_thigh.R · front_thigh.L」).
  그런 정점(양쪽 다 --min 넘음)의 두 무게를 합쳐 가운데 뼈(가슴 spine.008 · 골반 spine.004)로 옮긴다. 다른 뼈 무게 · 합 1 은 그대로.
- 공용 네발 뼈대 이름 그대로 — 뼈대 · 동작은 바꾸지 않는다. blender_rig_weights.py 다음 · blender_quadruped_actions.py 앞에 쓴다.
"""
import os
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = os.path.abspath(argv[0]), os.path.abspath(argv[1])


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


PAIRS = [p.split(":") for p in opt("--pairs", "front_thigh:spine.008,thigh:spine.004").split(",")]
MINW = float(opt("--min", "0.05"))
MID = float(opt("--midline", "0"))   # > 0: 다리 기둥 가운데 |x| 의 이 배 안쪽 가운데 줄 정점 무게를 가운데 뼈로(0.7 — 대롱여우)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.vertex_groups]
total = 0
for ob in meshes:
    for base, mid in PAIRS:
        gl, gr = ob.vertex_groups.get(base + ".L"), ob.vertex_groups.get(base + ".R")
        if not gl or not gr:
            continue
        gm = ob.vertex_groups.get(mid) or ob.vertex_groups.new(name=mid)
        n = 0
        for v in ob.data.vertices:
            wl = wr = 0.0
            for g in v.groups:
                if g.group == gl.index:
                    wl = g.weight
                elif g.group == gr.index:
                    wr = g.weight
            if wl > MINW and wr > MINW:
                cur = next((g.weight for g in v.groups if g.group == gm.index), 0.0)
                gl.remove([v.index])
                gr.remove([v.index])
                gm.add([v.index], cur + wl + wr, "REPLACE")
                n += 1
        total += n
        print(f"[split-lr] {ob.name}: {base}.L · .R 함께 묶인 정점 {n} → {mid}")
        if MID > 0:
            # 가운데 줄 — 왼 · 오 다리 뼈만 묶인 정점이 가운데에서 모서리로 이어지면 같은 일이 난다(대롱여우: 한 정점씩 따로 묶임).
            # 다리 기둥 가운데 |x| 의 MID 배 안쪽은 가운데에 가까울수록 그 다리 무게를 가운데 뼈로 옮긴다.
            mw = ob.matrix_world
            core = [abs((mw @ v.co).x) for v in ob.data.vertices for g in v.groups if g.group in (gl.index, gr.index) and g.weight > 0.6]
            if not core:
                continue
            cx = sum(core) / len(core)
            xw = cx * MID
            m2 = 0
            for v in ob.data.vertices:
                ax = abs((mw @ v.co).x)
                if ax >= xw:
                    continue
                f = 1.0 - (ax / xw) ** 2
                for g in list(v.groups):
                    if g.group in (gl.index, gr.index) and g.weight > 1e-4:
                        moved = g.weight * f
                        cur = next((h.weight for h in v.groups if h.group == gm.index), 0.0)
                        grp = gl if g.group == gl.index else gr
                        grp.add([v.index], g.weight - moved, "REPLACE")
                        gm.add([v.index], cur + moved, "REPLACE")
                        m2 += 1
            print(f"[split-lr] {ob.name}: {base} 가운데 줄(|x| < {xw * 100:.1f} cm) 정점 {m2} 의 다리 무게를 {mid} 로 나눔")
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", use_selection=True, export_skins=True, export_animations=True)
print(f"[split-lr] 정점 {total} 옮김 · 저장 {DST}")
