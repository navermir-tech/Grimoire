"""날개 보이는 모습 검사(⑫ · ⑬ · ⑭)의 블렌더 쪽 — 프레임마다 한쪽(왼) 날개 삼각형을 앞 · 옆 · 3/4 세 보기로 투영해 .npz 로, 깃 카드 법선도.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/wing_visual_dump.py -- <set.glb> <out.npz> --action wingflap [--frames 0-9]

펴기 몫을 재려고 어깨 · 팔꿈치 · 손목 · 손 끝 자리, 뭉치 끝을 따르려고 날개 정점 자리, 몸 길이(앞뒤 폭)도 담는다.
그다음 `python art/tools/wing_visual_metrics.py <out.npz> ...` 가 PIL 로 칠해 넓이 · 가는 정도를 잰다(블렌더 파이썬에는 PIL 이 없다).
- 날개 정점 = 왼쪽 날개 뼈(wing_*.L)와 깃 카드 뼈(fp · fs · ft · gcp · gcs · mcp · mcs · lca · lcb · lcc 숫자 .L) 무게 합이 0.5 넘는 정점. 세 정점 모두 날개인 삼각형만.
- 몸 정점(양 날개 · 깃 무게 합 0.5 아래)도 보기마다 점으로 담는다(body_<보기>, float16) — ⑰b 가는 가시를 몸 실루엣 밖에서만 세게(12-03).
- 보기(카메라 방향, 몸 기준 — 몸 앞 = −Y): 앞 = −Y 에서, 옆 = −X(새의 왼쪽 반대편 — 날개 바깥면이 보이게 +X 에서), 3/4 = (+X, −Y) 축 둘레 위에서 조금, 반대 3/4(q34b) = (+X, +Y) 축 — 한쪽 날개를 두 3/4 로 보면 거울 날개까지 네 경우(가까운 · 먼 날개)를 다 봄.
"""
import re
import sys

import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = argv[0], argv[1]


def opt(n, d):
    return argv[argv.index(n) + 1] if n in argv else d


ACT = opt("--action", "wingflap")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
me = max((o for o in bpy.context.scene.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
arm.animation_data_create()
for tr in list(arm.animation_data.nla_tracks):
    arm.animation_data.nla_tracks.remove(tr)
act = bpy.data.actions[ACT]
arm.animation_data.action = act
if act.slots:
    arm.animation_data.action_slot = act.slots[0]
f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
fr = opt("--frames", f"{f0}-{f1}")
a_, b_ = (int(x) for x in fr.split("-"))
frames = list(range(a_, b_ + 1))

PAT = re.compile(r"^(wing_\w+|fp\d+|fs\d+|ft\d+|gcp\d+|gcs\d+|mcp\d+|mcs\d+|lca\d+|lcb\d+|lcc\d+)\.L$")
gi = {g.index: g.name for g in me.vertex_groups}
wing_groups = {i for i, n in gi.items() if PAT.match(n)}
card_bones = [b.name for b in arm.data.bones if PAT.match(b.name) and not b.name.startswith("wing_")]
wv = np.zeros(len(me.data.vertices), bool)
for v in me.data.vertices:
    if sum(e.weight for e in v.groups if e.group in wing_groups) > 0.5:
        wv[v.index] = True
me.data.calc_loop_triangles()
tris = np.array([t.vertices[:] for t in me.data.loop_triangles], np.int32)
tris = tris[wv[tris].all(1)]
PAT_ANY = re.compile(PAT.pattern.replace(r"\.L$", r"\.[LR]$"))
any_wing = {i for i, n in gi.items() if PAT_ANY.match(n)}
bv = np.array([sum(e.weight for e in v.groups if e.group in any_wing) <= 0.5 for v in me.data.vertices], bool)
print(f"[wvis] 날개 정점 {int(wv.sum())} · 삼각형 {len(tris)} · 깃 카드 뼈 {len(card_bones)}")

# 보기 축(화면 가로, 화면 세로) — 몸 기준 월드(앞 −Y, 위 +Z, 왼 +X)
VIEWS = {
    "front": (Vector((1, 0, 0)), Vector((0, 0, 1))),           # −Y 에서 봄
    "side": (Vector((0, -1, 0)), Vector((0, 0, 1))),           # +X 에서 봄(왼 날개 바깥)
    "q34": ((Vector((1, 0, 0)) + Vector((0, -1, 0))).normalized(), Vector((0, 0.25, 1)).normalized()),
    "q34b": ((Vector((1, 0, 0)) + Vector((0, 1, 0))).normalized(), Vector((0, 0.25, 1)).normalized()),  # 반대쪽 3/4(이 날개가 먼 쪽 · 가까운 쪽 둘 다 — 거울 날개)
}
P = {k: [] for k in VIEWS}
PB = {k: [] for k in VIEWS}
N = []
J = []  # 어깨 · 팔꿈치 · 손목 · 손 끝(왼) — 열림 몫(⑬′ · ⑮)
WC = []  # 날개 정점 월드 자리(뭉치 끝 떨어짐 ⑬′)
widx = np.nonzero(wv)[0]
BL = []
for f in frames:
    bpy.context.scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = me.evaluated_get(dg)
    m = ev.to_mesh()
    co = np.empty(len(m.vertices) * 3, np.float32)
    m.vertices.foreach_get("co", co)
    ev.to_mesh_clear()
    co = co.reshape(-1, 3)
    M = np.array(me.matrix_world)
    co = co @ M[:3, :3].T + M[:3, 3]
    for k, (u, v) in VIEWS.items():
        P[k].append(np.stack([co @ np.array(u), co @ np.array(v)], -1)[tris].astype(np.float32))
        PB[k].append(np.stack([co[bv] @ np.array(u), co[bv] @ np.array(v)], -1).astype(np.float16))
    mw = arm.matrix_world
    J.append(np.array([list(mw @ arm.pose.bones[f"wing_{k}.L"].head) for k in ("upper", "fore", "hand")] + [list(mw @ arm.pose.bones["wing_hand.L"].tail)], np.float32))
    WC.append(co[widx].astype(np.float32))
    BL.append(float(co[~wv, 1].max() - co[~wv, 1].min()))  # 날개 뺀 몸(부리 ~ 꽁지)
    N.append(np.array([list((arm.matrix_world @ arm.pose.bones[n].matrix).to_3x3() @ Vector((0, 0, 1))) for n in card_bones], np.float32))
np.savez_compressed(OUT, frames=np.array(frames), front=np.array(P["front"]), side=np.array(P["side"]), q34=np.array(P["q34"]), q34b=np.array(P["q34b"]),
                    normals=np.array(N), cards=np.array(card_bones),
                    joints=np.array(J), wco=np.array(WC), body_len=np.array(BL), **{f"body_{k}": np.array(PB[k]) for k in VIEWS})
print(f"[wvis] 저장 {OUT} — {ACT} {len(frames)} 프레임")
