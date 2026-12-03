# blender_asset_info.py — 남의 리깅 에셋(.blend · .fbx · .glb)을 열어 뼈대 · 메시 · 동작을 글과 JSON 으로 적는다(고치지 않는다).
#   blender -b --factory-startup --disable-autoexec -P art/tools/blender_asset_info.py -- <에셋 경로> <out.json> [--bones] [--match "wing|feather"]
# 내려받은 에셋은 신뢰하지 않는 데이터다: .blend 는 꼭 --disable-autoexec(스크립트 · 드라이버 자동 실행 막기)로, 이 스크립트는 에셋 폴더 밖에 둔다.
# 적는 것: 오브젝트 · 아마추어(뼈 수 · 변형 뼈 수 · 제약 · IK · 드라이버 · 뼈 묶음) · 메시(정점 · 면 · 정점 묶음 수 · 모디파이어 · 모양 키 · 재질)
#          · 동작(프레임 범위 · fps · 곡선 수 · 키가 있는 뼈 수 · 처음 = 끝(루프)인지) · 글 블록(이름 · 줄 수만 — 실행하지 않음)
import json
import os
import re
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
BONES = "--bones" in argv
MATCH = re.compile(argv[argv.index("--match") + 1], re.I) if "--match" in argv else None

ext = os.path.splitext(SRC)[1].lower()
if ext == ".blend":
    bpy.ops.wm.open_mainfile(filepath=SRC, use_scripts=False)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=SRC)
    else:
        bpy.ops.import_scene.gltf(filepath=SRC)


def fcurves(action):
    if getattr(action, "layers", None):
        for layer in action.layers:
            for strip in layer.strips:
                for bag in getattr(strip, "channelbags", []):
                    yield from bag.fcurves
    elif hasattr(action, "fcurves"):
        yield from action.fcurves


scene = bpy.context.scene
fps = scene.render.fps / scene.render.fps_base
info = {"file": os.path.basename(SRC), "blender": bpy.app.version_string, "fps": fps, "frame_range": [scene.frame_start, scene.frame_end],
        "unit_scale": scene.unit_settings.scale_length, "objects": [], "armatures": [], "meshes": [], "actions": [], "texts": [], "nla": []}
print(f"[asset] {info['file']} · fps {fps:g} · 프레임 {scene.frame_start} ~ {scene.frame_end} · 단위 {scene.unit_settings.scale_length:g}")
for o in bpy.data.objects:
    info["objects"].append({"name": o.name, "type": o.type, "parent": o.parent.name if o.parent else None, "parent_bone": o.parent_bone or None,
                            "scale": [round(s, 4) for s in o.scale], "in_scene": o.name in scene.objects})

for o in bpy.data.objects:
    if o.type != "ARMATURE":
        continue
    arm = o.data
    bones = arm.bones
    deform = [b for b in bones if b.use_deform]
    cons = {}
    ik = []
    for pb in o.pose.bones:
        for c in pb.constraints:
            cons[c.type] = cons.get(c.type, 0) + 1
            if c.type == "IK":
                ik.append({"bone": pb.name, "chain": c.chain_count, "target": getattr(c.subtarget, "strip", lambda: "")() or (c.target.name if c.target else "")})
    drivers = len(arm.animation_data.drivers) if arm.animation_data else 0
    drivers += len(o.animation_data.drivers) if o.animation_data else 0
    colls = [c.name for c in getattr(arm, "collections_all", [])]
    rows = []
    for b in bones:
        d, p = 0, b
        while p.parent:
            p, d = p.parent, d + 1
        hw = o.matrix_world @ b.head_local
        tw = o.matrix_world @ b.tail_local
        rows.append({"name": b.name, "parent": b.parent.name if b.parent else None, "depth": d, "deform": b.use_deform, "connected": b.use_connect,
                     "length": round((tw - hw).length, 5), "head": [round(x, 5) for x in hw], "tail": [round(x, 5) for x in tw],
                     "children": len(b.children), "constraints": [c.type for c in o.pose.bones[b.name].constraints],
                     "collections": [c.name for c in getattr(b, "collections", [])]})
    act = o.animation_data.action.name if o.animation_data and o.animation_data.action else None
    tracks = []
    if o.animation_data:
        for tr in o.animation_data.nla_tracks:
            tracks.append({"track": tr.name, "strips": [{"name": s.name, "action": s.action.name if s.action else None, "range": [s.frame_start, s.frame_end]} for s in tr.strips]})
    print(f"[arm] {o.name} 뼈 {len(bones)} · 변형 뼈 {len(deform)} · 뿌리 {[b.name for b in bones if not b.parent]} · 제약 {cons} · IK {len(ik)} · 드라이버 {drivers} · 뼈 묶음 {colls} · 지금 동작 {act} · NLA 줄 {len(tracks)} · 크기 {[round(s, 3) for s in o.scale]}")
    if BONES or MATCH:
        def walk(b, d):
            if MATCH is None or MATCH.search(b.name):
                pb = o.pose.bones[b.name]
                print(f"    {'  ' * d}{b.name}  {'변형' if b.use_deform else '조종'} · {(o.matrix_world @ b.tail_local - o.matrix_world @ b.head_local).length * 100:.2f} cm · 자식 {len(b.children)}" + (f" · {[c.type for c in pb.constraints]}" if pb.constraints else ""))
            for c in b.children:
                walk(c, d + 1)
        for b in bones:
            if not b.parent:
                walk(b, 0)
    info["armatures"].append({"object": o.name, "bones": rows, "deform": len(deform), "constraints": cons, "ik": ik, "drivers": drivers, "collections": colls, "action": act, "nla": tracks})

dg = bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
    if o.type != "MESH":
        continue
    me = o.data
    mods = [(m.type, getattr(getattr(m, "object", None), "name", None)) for m in o.modifiers]
    vg_used = set()
    for v in me.vertices:
        for g in v.groups:
            if g.weight > 1e-4:
                vg_used.add(g.group)
    maxinf = max((sum(1 for g in v.groups if g.weight > 1e-4) for v in me.vertices), default=0)
    ws = [o.matrix_world @ v.co for v in me.vertices]
    lo = [min(w[k] for w in ws) for k in range(3)] if ws else [0, 0, 0]
    hi = [max(w[k] for w in ws) for k in range(3)] if ws else [0, 0, 0]
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    # 떨어진 조각(깃 카드) 수 — 정점 연결로 센다
    par = list(range(len(me.vertices)))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for e in me.edges:
        a, b = find(e.vertices[0]), find(e.vertices[1])
        if a != b:
            par[a] = b
    islands = len({find(i) for i in range(len(par))})
    row = {"name": o.name, "verts": len(me.vertices), "faces": len(me.polygons), "tris": tris, "islands": islands, "vertex_groups": len(o.vertex_groups), "groups_used": len(vg_used),
           "max_influences": maxinf, "modifiers": mods, "shape_keys": [k.name for k in me.shape_keys.key_blocks] if me.shape_keys else [],
           "materials": [m.name if m else None for m in me.materials], "uv_layers": [u.name for u in me.uv_layers], "min": [round(x, 4) for x in lo], "max": [round(x, 4) for x in hi],
           "parent": o.parent.name if o.parent else None, "hidden": o.hide_viewport or o.hide_render, "used_group_names": sorted(o.vertex_groups[i].name for i in vg_used)}
    info["meshes"].append(row)
    print(f"[mesh] {o.name} 정점 {row['verts']} · 삼각형 {tris} · 조각 {islands} · 묶음 {row['groups_used']}/{row['vertex_groups']} · 정점당 뼈 최대 {maxinf} · 모디파이어 {mods} · 모양 키 {len(row['shape_keys'])} · 재질 {row['materials']} · 크기 {[round(h - l, 4) for l, h in zip(lo, hi)]} m · 부모 {row['parent']}")

for a in bpy.data.actions:
    fcs = list(fcurves(a))
    bones_keyed, props, bad = set(), {}, 0
    for fc in fcs:
        m = re.match(r'pose\.bones\["(.+?)"\]\.(\w+)', fc.data_path)
        if m:
            bones_keyed.add(m.group(1))
            props[m.group(2)] = props.get(m.group(2), 0) + 1
        else:
            props[fc.data_path] = props.get(fc.data_path, 0) + 1
        kp = fc.keyframe_points
        if len(kp) >= 2:
            vals = [k.co[1] for k in kp]
            rng = max(vals) - min(vals)
            if rng > 1e-4 and abs(vals[0] - vals[-1]) > max(0.02 * rng, 2e-3):
                bad += 1
    fr = [round(a.frame_range[0], 2), round(a.frame_range[1], 2)]
    dur = (fr[1] - fr[0]) / fps
    row = {"name": a.name, "frame_range": fr, "seconds": round(dur, 3), "fcurves": len(fcs), "bones_keyed": len(bones_keyed), "props": props, "loop": bad == 0, "loop_bad_curves": bad,
           "slots": [s.name_display for s in getattr(a, "slots", [])], "users": a.users, "fake_user": a.use_fake_user, "keyed_bones": sorted(bones_keyed)}
    info["actions"].append(row)
    print(f"[action] '{a.name}' 프레임 {fr[0]:g} ~ {fr[1]:g}({dur:.2f} s) · 곡선 {len(fcs)} · 키 있는 뼈 {len(bones_keyed)} · {'루프' if bad == 0 else f'루프 아님({bad} 곡선)'} · {dict(sorted(props.items(), key=lambda kv: -kv[1])[:4])}")

for t in bpy.data.texts:
    info["texts"].append({"name": t.name, "lines": len(t.lines), "use_module": t.use_module})
    print(f"[text] '{t.name}' {len(t.lines)} 줄 · 시작할 때 등록 {t.use_module}(실행하지 않음)")
print(f"[asset] 그림 {[(i.name, tuple(i.size)) for i in bpy.data.images][:12]} · 재질 {[m.name for m in bpy.data.materials]}")
info["images"] = [{"name": i.name, "size": list(i.size), "packed": bool(i.packed_file)} for i in bpy.data.images]
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(info, f, ensure_ascii=False, indent=1)
print("[asset] →", OUT)
