# 날개 뼈 무게가 잘못 묻은 덩어리(페리톤 뿔 — 자동 무게가 뿔 가지를 wing_upper 에 묶어 날개를 움직이면 뿔이 따라 움직였다)를
# 다른 뼈(head)로 옮긴다 — docs/art/rigging-guide.md 「페리톤 뿔 무게」. 동작 키는 건드리지 않는다(세트 GLB 를 읽어 무게만 고치고 다시 씀).
#   날개 뼈가 가장 센 정점끼리 이어진 덩어리 가운데 「날개 길이의 --reach(기본 0.4) 밖으로 안 나가고 · 높이 --above(m, 세계 z) 위로 올라가는」 것은
#   날개가 아니다 → 덩어리에 닿은 밑동 이웃 정점의 무게(날개 뼈 빼고) 평균을 덩어리 전체에 똑같이 준다(단단한 뿔 — 이웃이 없으면 --to 뼈).
#   메시는 UV 이음매로 갈려 있어 자리로 묶어 잇는다(blender_wing_graft.py --stray-wing 과 같은 덩어리 셈).
#   blender -b --factory-startup -P art/tools/blender_stray_weights.py -- <세트.glb> <out.glb> --above 2.1
#       [--to head] [--from "^wing_"] [--reach 0.4] [--spill 0.15] [--max 4]
import re
import sys

import bmesh
import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]


def opt(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


FROM = re.compile(opt("--from", r"^wing_"))
TO = opt("--to", "head")
ABOVE = float(opt("--above", "2.1"))
REACH = float(opt("--reach", "0.4"))
MAXW = int(opt("--max", "4"))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == "ARMATURE")
body = max((o for o in sc.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)), key=lambda o: len(o.data.vertices))
gi = {g.index: g.name for g in body.vertex_groups}
if TO not in body.vertex_groups:
    raise SystemExit(f"[stray] 뼈 {TO} 의 정점 그룹 없음")
to_gi = body.vertex_groups[TO].index
# 어깨 자리(세계 x) — 날개 뿌리 뼈(이름이 가장 짧은 날개 뼈 가운데 부모가 날개 뼈가 아닌 것)
roots = [b for b in arm.data.bones if FROM.search(b.name) and not (b.parent and FROM.search(b.parent.name))]
if not roots:
    raise SystemExit(f"[stray] 날개 뼈 없음({FROM.pattern})")
sh_x = max(abs((arm.matrix_world @ b.head_local).x) for b in roots)

bm = bmesh.new()
bm.from_mesh(body.data)
dl = bm.verts.layers.deform.verify()
Wb = body.matrix_world
major = {}
for v in bm.verts:
    ws = v[dl]
    if ws and FROM.search(gi[max(ws.items(), key=lambda kv: kv[1])[0]]):
        major[v] = Wb @ v.co
pk = lambda v: tuple(round(c, 5) for c in v.co)  # noqa: E731
par = {}


def find(k):
    while par.setdefault(k, k) != k:
        par[k] = par[par[k]]
        k = par[k]
    return k


for e in bm.edges:
    if e.verts[0] in major and e.verts[1] in major:
        par[find(pk(e.verts[0]))] = find(pk(e.verts[1]))
comps = {}
for v in major:
    comps.setdefault(find(pk(v)), []).append(v)
tip_x = max(abs(c.x) for c in major.values())
reach = sh_x + REACH * (tip_x - sh_x)
# 덩어리마다: 덩어리에 닿은 바깥 이웃 정점(뿔 밑동 둘레)의 무게(날개 뼈 빼고)를 평균해 덩어리 전체에 똑같이 준다 — 뿔이 밑동과 한 몸으로
# 단단히 움직인다. 통째로 --to 뼈에만 묶으면 밑동(머리 · 목 뼈가 섞인 머리 가죽)과 어긋나 찢어진다(페리톤 — 가만히 5 → 23). 이웃이 없으면 --to 뼈.
by_pos = {}
for v in bm.verts:
    by_pos.setdefault(pk(v), []).append(v)
n_vert = n_comp = 0
stray = []
for vs in comps.values():
    if max(abs(major[v].x) for v in vs) < reach and max(major[v].z for v in vs) > ABOVE:
        stray.append(vs)
in_stray = {v for vs in stray for v in vs}
for vs in stray:
    n_comp += 1
    acc, n_nb, seen = {}, 0, set()
    for v in vs:
        for u in by_pos[pk(v)]:
            for e in u.link_edges:
                o = e.other_vert(u)
                for q in by_pos[pk(o)]:
                    if q in in_stray or q in seen:
                        continue
                    seen.add(q)
                    ws = {k: w for k, w in q[dl].items() if not FROM.search(gi[k])}
                    tot = sum(ws.values())
                    if tot > 1e-6:
                        n_nb += 1
                        for k, w in ws.items():
                            acc[k] = acc.get(k, 0.0) + w / tot
    if n_nb:
        top = sorted(acc.items(), key=lambda kv: -kv[1])[:MAXW]
        tot = sum(w for _, w in top)
        base = {k: w / tot for k, w in top}
    else:
        base = {to_gi: 1.0}
    for v in vs:
        ws = v[dl]
        ws.clear()
        for k, w in base.items():
            ws[k] = w
        n_vert += 1
    print(f"[stray] 덩어리 {n_comp}: 정점 {len(vs)} · 밑동 이웃 {n_nb} · 무게 " + " ".join(f"{gi[k]} {w:.2f}" for k, w in sorted(base.items(), key=lambda kv: -kv[1])))
# 덩어리 둘레에 번진 날개 뼈 무게(가장 센 뼈는 아니지만 0.3 쯤 남은 머리 가죽 — 뿔이 날개를 안 따라가게 되면 그 자리가 찢어진다)도 뺀다:
# 덩어리에서 시작해 날개 뼈 무게가 조금이라도 있는(가장 센 뼈는 아닌) 이웃으로 번져 가며, 덩어리 가장 낮은 곳 − --spill(m) 위 · 한계 안쪽에서만.
SPILL = float(opt("--spill", "0.15"))
n_left = 0
if stray:
    z_min = min(major[v].z for vs in stray for v in vs) - SPILL
    todo = list(in_stray)
    seen = set(in_stray)
    while todo:
        v = todo.pop()
        for u in by_pos[pk(v)]:
            for e in u.link_edges:
                o = e.other_vert(u)
                for q in by_pos[pk(o)]:
                    if q in seen:
                        continue
                    seen.add(q)
                    w = Wb @ q.co
                    ws = q[dl]
                    bad = [k for k in ws.keys() if FROM.search(gi[k]) and ws[k] > 1e-4]
                    if not bad or q in major or w.z < z_min or abs(w.x) >= reach:
                        continue
                    for k in bad:
                        del ws[k]
                    tot = sum(ws.values())
                    if tot > 1e-6:
                        for k in list(ws.keys()):
                            ws[k] = ws[k] / tot
                    else:
                        ws[to_gi] = 1.0
                    n_left += 1
                    todo.append(q)
bm.to_mesh(body.data)
bm.free()
print(f"[stray] 덩어리 둘레에 번진 날개 뼈 무게를 뺀 정점 {n_left}(덩어리 바닥 − {SPILL} m 위)")
print(f"[stray] 날개 뼈 무게가 잘못 묻은 덩어리 {n_comp} 개(정점 {n_vert})를 밑동 무게로 옮김 — 날개 덩어리 {len(comps) - n_comp} · "
      f"어깨 |x| {sh_x:.2f} · 날개 끝 |x| {tip_x:.2f} · 닿는 한계 |x| {reach:.2f} m · 높이 {ABOVE} m")
# 남은 것 세기: 덩어리 바닥 − spill 위 · 한계 안쪽에서 날개 뼈가 가장 세지 않은데 날개 뼈 무게가 0.01 넘는 정점
left = 0
if stray:
    for v in body.data.vertices:
        w = Wb @ v.co
        if w.z > z_min and abs(w.x) < reach and v.groups:
            top = max(v.groups, key=lambda g: g.weight)
            if not FROM.search(gi[top.group]) and any(FROM.search(gi[g.group]) and g.weight > 0.01 for g in v.groups):
                left += 1
print(f"[stray] 그 둘레에 날개 뼈 무게가 남은 정점 {left}")
has_col = bool(body.data.color_attributes)
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=True, export_animation_mode="ACTIONS",
                          export_vertex_color="ACTIVE" if has_col else "MATERIAL", export_influence_nb=MAXW)
print(f"[stray] 저장 {DST}")
