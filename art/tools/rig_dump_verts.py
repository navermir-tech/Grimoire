# 메시 옆모습 재기 ① — GLB 의 모든 메시 정점(쉰 자세 · 월드 좌표)을 npy 로 떨군다. 리깅 기준 「유니콘」(관절 · 목 자리를 메시에서 재서 줄 때).
#   blender -b --factory-startup -P art/tools/rig_dump_verts.py -- <메시.glb> <정점.npy>   →   python art/tools/rig_plot_side.py <정점.npy> <그림.png>
import sys

import bpy
import numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a[0])
pts = []
for ob in bpy.context.scene.objects:
    if ob.type == "MESH":
        mw = ob.matrix_world
        pts += [tuple(mw @ v.co) for v in ob.data.vertices]
np.save(a[1], np.array(pts, np.float32))
print("DUMP", len(pts))
