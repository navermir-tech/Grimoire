# 참나무 표본 미리 보기(블렌더 EEVEE): art/trees/SM_GrimOak_<이름>.glb 를 텍스처와 함께 하늘 앞에 놓고 찍는다 → art/trees/preview_<이름>.png
#   blender -b --factory-startup -P art/tools/blender_oak_preview.py -- A B
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
TREES = os.path.abspath(os.path.join(HERE, "..", "trees"))
TEX = os.path.join(TREES, "textures")


def material(name, tex, alpha=False, normal=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    img = nt.nodes.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(os.path.join(TEX, tex))
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = ""          # 활성 색 속성(glTF 가져오기는 이름을 바꾼다)
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(vc.outputs["Color"], sep.inputs["Color"])
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0 if alpha else 0.0
    nt.links.new(img.outputs["Color"], mul.inputs[6])        # 색 A(이름으로 고르면 실수 A 에 붙는다)
    nt.links.new(sep.outputs["Red"], mul.inputs[7])
    sunmix = nt.nodes.new("ShaderNodeMix")              # 해 받는 쪽(B) 황금 연두 ↔ 그늘 녹갈색 — 게임 재질과 같게
    sunmix.data_type = "RGBA"
    sunmix.inputs[6].default_value = (0.55, 0.6, 0.42, 1)
    sunmix.inputs[7].default_value = (1.15, 1.05, 0.68, 1)
    nt.links.new(sep.outputs["Blue"], sunmix.inputs["Factor"])
    mul2 = nt.nodes.new("ShaderNodeMix")
    mul2.data_type = "RGBA"
    mul2.blend_type = "MULTIPLY"
    mul2.inputs["Factor"].default_value = 1.0 if alpha else 0.0
    nt.links.new(mul.outputs[2], mul2.inputs[6])
    nt.links.new(sunmix.outputs[2], mul2.inputs[7])
    nt.links.new(mul2.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.8
    if alpha:
        nt.links.new(img.outputs["Alpha"], bsdf.inputs["Alpha"])
        m.blend_method = "CLIP" if hasattr(m, "blend_method") else None
        bsdf.inputs["Subsurface Weight"].default_value = 0.0
    if normal:
        nimg = nt.nodes.new("ShaderNodeTexImage")
        nimg.image = bpy.data.images.load(os.path.join(TEX, normal))
        nimg.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(nimg.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return m



if __name__ == "__main__":        # blender_oak_board.py 가 material() 을 가져다 쓴다
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["A"]
    for nm in argv:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        stem = f"SM_Grim{nm}" if nm.startswith("Apple") else f"SM_GrimOak_{nm}"
        bpy.ops.import_scene.gltf(filepath=os.path.join(TREES, f"{stem}.glb"))
        obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
        fruit = os.path.join(TREES, f"{stem}_Fruit.glb")
        if os.path.exists(fruit):                                  # 사과 — 정점 색 R(붉은 정도)로 연두 ↔ 빨강
            bpy.ops.import_scene.gltf(filepath=fruit)
            fo = [o for o in bpy.context.scene.objects if o.type == "MESH" and o != obj][0]
            am = bpy.data.materials.new("AppleP")
            am.use_nodes = True
            nt = am.node_tree
            vc = nt.nodes.new("ShaderNodeVertexColor")
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(vc.outputs["Color"], sep.inputs["Color"])
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].color = (0.42, 0.5, 0.1, 1)
            ramp.color_ramp.elements[1].color = (0.45, 0.04, 0.03, 1)
            nt.links.new(sep.outputs["Red"], ramp.inputs["Fac"])
            nt.links.new(ramp.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
            nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.42
            fo.data.materials.clear()
            fo.data.materials.append(am)
        bark = material("BarkP", "T_GrimOak_Bark.png", normal="T_GrimOak_Bark_N.png")
        leaf = material("LeafP", "T_GrimOak_Leaves.png", alpha=True)
        for i, slot in enumerate(obj.material_slots):
            slot.material = bark if "Bark" in (slot.name or "") or i == 0 else leaf
        sc = bpy.context.scene
        sc.render.engine = "BLENDER_EEVEE"
        sc.render.resolution_x, sc.render.resolution_y = 800, 560
        sc.render.film_transparent = False
        w = bpy.data.worlds.new("W")
        w.use_nodes = True
        w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.68, 0.85, 1)
        w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
        sc.world = w
        sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
        sun.data.energy = 3.5
        sun.rotation_euler = (math.radians(50), 0, math.radians(35))
        sc.collection.objects.link(sun)
        bpy.ops.mesh.primitive_plane_add(size=60)
        ground = bpy.context.object
        gm = bpy.data.materials.new("G")
        gm.use_nodes = True
        gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.25, 0.32, 0.12, 1)
        ground.data.materials.append(gm)
        cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
        cam.data.lens = 35
        sc.collection.objects.link(cam)
        cam.location = (0, -16, 3.0) if nm.startswith("Apple") else (0, -30, 5.5)
        cam.rotation_euler = (math.radians(89), 0, 0)
        cam.data.lens = 30
        sc.camera = cam
        sc.render.filepath = os.path.join(TREES, f"preview_{nm}.png")
        bpy.ops.render.render(write_still=True)
        print("[preview]", sc.render.filepath)
