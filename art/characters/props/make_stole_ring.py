# 스톨의 서클 고리(놋쇠) — 지름 3.6 cm. AppearancePieces.csv 의 Repeat=Circle 이 서클 수만큼 단다.
#   blender -b --factory-startup -P art/characters/props/make_stole_ring.py
import os

import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_torus_add(major_segments=20, minor_segments=8, major_radius=0.0155, minor_radius=0.0028, rotation=(1.5708, 0, 0))
o = bpy.context.object
o.name = "SM_GrimStoleRing"
bpy.ops.object.transform_apply(rotation=True)
bpy.ops.object.shade_smooth()
m = bpy.data.materials.new("MI_GrimBrass")
o.data.materials.append(m)
bpy.ops.export_scene.fbx(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), "SM_GrimStoleRing.fbx"), use_selection=True, axis_forward="Y", axis_up="Z", mesh_smooth_type="FACE")
