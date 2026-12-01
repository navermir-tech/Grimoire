# 바다 격자 평면(아트 톤 2차 4단계): 1 × 1 m 평면을 128 × 128 칸으로 — 액터 배율로 몇 km 로 늘린다.
# 팩 바다 재질(M_Ocean)은 반투명 · 꼭짓점마다 빛 · 안개를 셈한다 — 엔진 평면(꼭짓점 넷)에서는 바다 전체가 먼 안개 색(희뿌연 보라)이 됐다.
#   blender -b --factory-startup -P art/tools/blender_sea_grid.py   → art/env/sea/SM_Grim_SeaGrid.glb
import os

import bpy

OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "env", "sea", "SM_Grim_SeaGrid.glb"))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=128, y_subdivisions=128, size=1.0)
obj = bpy.context.object
obj.name = "SM_Grim_SeaGrid"
obj.data.materials.append(bpy.data.materials.new("Sea"))
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_yup=True, export_texcoords=True, export_normals=True, export_materials="EXPORT")
print("[sea]", OUT, len(obj.data.vertices))
