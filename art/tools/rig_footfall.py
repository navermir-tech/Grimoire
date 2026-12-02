"""넣은 동작에서 발마다 디딤 · 듦 시간을 재 걸음 그림(Hildebrand) 숫자와 옆모습 프레임 줄을 만든다 — docs/art/rigging-guide.md 「네발 걸음」.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/rig_footfall.py -- <리깅.glb|.blend> <결과 폴더>
        [--name 이름] [--actions walk,run] [--strip 8] [--res 360]

결과: <결과 폴더>/<이름>.json — 동작마다 발(LH · LF · RH · RF, 몸 왼쪽 = +X, 앞 = -Y)의 디딤 시작 · 끝(주기 비율), 디딤 비율(β),
      같은 쪽 위상(앞발 디딤이 같은 쪽 뒷발 디딤 뒤 주기의 몇) · 대각 위상, 같은 쪽 함께 듦(둘 다 공중인 시간 ÷ 짧은 듦 시간),
      옆 지지(같은 쪽 두 발이 함께 공중이고 다른 쪽 두 발로만 선 시간 비율 — 측대보 꼴, 걷기 · 트롯 검사 항목),
      <결과 폴더>/strip/<이름>_<동작>_<k>.png — 왼쪽 옆(+X 에서)으로 한 주기 k 장(왼 앞 빨강 · 왼 뒤 주황 · 오른 앞 파랑 · 오른 뒤 하늘).
그림 · 판정은 `python art/tools/rig_footfall_sheet.py <결과 폴더>`.

발 = 다리 사슬 끝 뼈 꼬리(발끝). 이름이 아니라 쉰 자세 자리로 왼 · 오 · 앞 · 뒤를 정한다(Tripo 「Left」 이름을 믿지 않는다).
디딤 = 발끝이 그 동작에서 가장 낮은 높이 위 (들기 폭 12 % · 키 0.4 % 중 큰 값) 안이고 앞(-Y)으로 움직이지 않을 때 — 제자리 걸음에서
디딘 발은 땅 속도로 뒤(+Y)로 간다.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = argv[0], argv[1]


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


NAME = opt("--name", os.path.splitext(os.path.basename(SRC))[0])
ONLY = [a for a in opt("--actions", "").split(",") if a]
STRIP = int(opt("--strip", "8"))
RES = int(opt("--res", "360"))
LOCO = ("walk", "run", "hop", "trot", "gallop", "carry", "bound", "amble", "lope")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_legs  # noqa: E402

if SRC.endswith(".glb"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC)
else:
    bpy.ops.wm.open_mainfile(filepath=SRC)
scene = bpy.context.scene
FPS = scene.render.fps / scene.render.fps_base
arm = next(o for o in scene.objects if o.type == "ARMATURE")
meshes = [o for o in scene.objects if o.type == "MESH" and o.find_armature() == arm]
mesh = max(meshes, key=lambda o: len(o.data.vertices))
for o in scene.objects:
    if o.type == "MESH" and o not in meshes:
        o.hide_render = True
pb = arm.pose.bones
prof = rig_legs.profile(arm)
legs = prof["legs"]
if len(legs) not in (2, 4):
    raise SystemExit(f"[footfall] 다리 {len(legs)} — 네발 · 두 발만 잰다({prof['kind']})")
BIPED = len(legs) == 2  # 두 발 새(5 판 2 차): 왼 · 오 두 줄, 위상 차 · 두 발 디딤 비율

arm.animation_data_create()
for tr in list(arm.animation_data.nla_tracks):
    arm.animation_data.nla_tracks.remove(tr)
arm.animation_data.action = None
for b in pb:
    b.rotation_mode = "QUATERNION"
    b.rotation_quaternion = (1, 0, 0, 0)
    b.location = (0, 0, 0)
    b.scale = (1, 1, 1)
bpy.context.view_layer.update()


def tip(leg):
    return arm.matrix_world @ pb[legs[leg]["chain"][-1]].tail


rest = {k: tip(k) for k in legs}
my = np.mean([p.y for p in rest.values()])
label = {}
for k, p in rest.items():
    label[k] = ("L" if p.x > 0 else "R") + ("" if BIPED else ("F" if p.y < my else "H"))
if sorted(label.values()) != (["L", "R"] if BIPED else ["LF", "LH", "RF", "RH"]):
    raise SystemExit(f"[footfall] 발 자리로 가르지 못함 {label}")
co = np.array([mesh.matrix_world @ v.co for v in mesh.data.vertices])
H = float(co[:, 2].max() - co[:, 2].min())
LEN = float(co[:, 1].max() - co[:, 1].min())
CEN = Vector(((co[:, 0].max() + co[:, 0].min()) / 2, (co[:, 1].max() + co[:, 1].min()) / 2, (co[:, 2].max() + co[:, 2].min()) / 2))
GROUND = float(co[:, 2].min())
HIP = float(np.mean([(arm.matrix_world @ pb[L["chain"][0]].head).z for L in legs.values() if not L["front"]]) - GROUND)


def fcurves(action):
    if hasattr(action, "layers") and action.layers:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    yield from bag.fcurves
    else:
        yield from action.fcurves


def set_action(act):
    arm.animation_data.action = act
    if hasattr(arm.animation_data, "action_slot") and act.slots:
        arm.animation_data.action_slot = act.slots[0]


acts = sorted(bpy.data.actions, key=lambda a: a.name)
acts = [a for a in acts if any(k in a.name.lower() for k in LOCO) and "takeoff" not in a.name.lower()]
if ONLY:
    acts = [a for a in acts if any(a.name == o or a.name.endswith(o) for o in ONLY)]


def runs(mask):
    """원형 불 배열에서 True 구간들(시작, 길이)."""
    n = len(mask)
    if mask.all():
        return [(0, n)]
    if not mask.any():
        return []
    s = int(np.argmin(mask))  # False 하나에서 시작
    out, k = [], 0
    while k < n:
        i = (s + k) % n
        if mask[i]:
            j = k
            while j < n and mask[(s + j) % n]:
                j += 1
            out.append((i, j - k))
            k = j
        else:
            k += 1
    return out


def co_air(a, b):
    return float(np.mean(~a & ~b))


results = {}
for act in acts:
    set_action(act)
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    N = f1 - f0  # 마지막 프레임 = 처음(고리)
    if N < 4:
        continue
    P = {lab: [] for lab in label.values()}
    for f in range(f0, f1):
        scene.frame_set(f)
        for k, lab in label.items():
            P[lab].append(tuple(tip(k)))
    res = dict(frames=N, seconds=N / FPS, feet={})
    on = {}
    for lab, pts in P.items():
        a = np.array(pts)
        z = a[:, 2]
        dy = np.roll(a[:, 1], -1) - a[:, 1]  # 다음 프레임까지(고리) — 가운데 차분은 착지 프레임을 앞 프레임의 휘두름과 섞어 디딤을 한 프레임 적게 셌다
        thr = z.min() + max(0.12 * (z.max() - z.min()), 0.004 * H)
        m = (z <= thr) & (dy >= -0.002 * H)
        # 한두 프레임 깜빡임 메우기
        for _ in range(2):
            m = m | (np.roll(m, 1) & np.roll(m, -1))
        on[lab] = m
        rr = runs(m)
        main = max(rr, key=lambda r: r[1]) if rr else (0, 0)
        res["feet"][lab] = dict(duty=float(m.mean()), touchdown=main[0] / N, stance_frames=int(main[1]), contacts=len(rr),
                                lift=float((z.max() - z.min()) / H), y_range=float((a[:, 1].max() - a[:, 1].min()) / LEN))
    td = {lab: res["feet"][lab]["touchdown"] for lab in on}
    lag = lambda a, b: (td[b] - td[a]) % 1.0
    if BIPED:
        res["lr_lag"] = lag("L", "R")  # 걷기는 0.5(한 발씩 번갈아), 깡충은 0(두 발 함께)
        n_on = on["L"].astype(int) + on["R"].astype(int)
        res["support"] = {k: float(np.mean(n_on == k)) for k in range(3)}
        res["mask"] = {lab: [int(x) for x in m] for lab, m in on.items()}
        results[act.name] = res
        print(f"[footfall] {NAME} {act.name}: {N} f · β L {res['feet']['L']['duty']:.2f} R {res['feet']['R']['duty']:.2f} · 왼 → 오 위상 {res['lr_lag']:.2f} · 두 발 디딤 {res['support'][2]:.2f} · 공중 {res['support'][0]:.2f}")
        continue
    res["lateral_lag"] = {"L": lag("LH", "LF"), "R": lag("RH", "RF")}  # Hildebrand 「위상」: 앞발 디딤이 같은 쪽 뒷발 디딤 뒤 주기의 몇
    res["diag_lag"] = {"LH-RF": lag("LH", "RF"), "RH-LF": lag("RH", "LF")}
    res["hind_lag"] = lag("LH", "RH")
    res["front_lag"] = lag("LF", "RF")
    sw = {lab: 1 - float(m.mean()) for lab, m in on.items()}
    res["same_air"] = {s: co_air(on[s + "H"], on[s + "F"]) / max(1e-6, min(sw[s + "H"], sw[s + "F"])) for s in "LR"}
    res["diag_air"] = {"LH-RF": co_air(on["LH"], on["RF"]) / max(1e-6, min(sw["LH"], sw["RF"])),
                       "RH-LF": co_air(on["RH"], on["LF"]) / max(1e-6, min(sw["RH"], sw["LF"]))}
    # 옆 지지(같은 쪽 두 발만 공중 · 다른 쪽 두 발만 디딤) — 측대보(pace)의 지지 꼴. 실제 걷기(β ≥ 0.7, 위상 0.25)는 0, 트롯도 0
    res["lateral_support"] = float(np.mean(~on["LH"] & ~on["LF"] & on["RH"] & on["RF"]) + np.mean(~on["RH"] & ~on["RF"] & on["LH"] & on["LF"]))
    res["diagonal_support"] = float(np.mean(~on["LH"] & ~on["RF"] & on["RH"] & on["LF"]) + np.mean(~on["RH"] & ~on["LF"] & on["LH"] & on["RF"]))
    # 땅 속도(디딘 발이 뒤로 가는 빠르기 가운데값)와 자연 주기(λ = 2.3 · 엉덩이 높이 · Fr^0.3 — Alexander & Jayes 1983) 견줌
    vs = []
    for lab, pts in P.items():
        a = np.array(pts)
        m = on[lab]
        dyy = (np.roll(a[:, 1], -1) - a[:, 1]) * FPS
        vs += list(dyy[m & np.roll(m, -1)])
    v = float(np.median(vs)) if vs else 0.0
    res["ground_speed"] = v
    res["hip"] = HIP
    if v > 1e-3:
        fr = v * v / (9.81 * HIP)
        lam = 2.3 * HIP * fr ** 0.3
        res["froude"], res["natural_period"] = fr, lam / v
        res["cadence_ratio"] = (N / FPS) / (lam / v)  # 1 = 자연, < 1 = 발을 더 빨리 놀림
    n_on = sum(m.astype(int) for m in on.values())
    res["support"] = {k: float(np.mean(n_on == k)) for k in range(5)}  # 디딘 발 수 0 ~ 4 의 시간 비율(세 발 디딤 = 3)
    res["mask"] = {lab: [int(x) for x in m] for lab, m in on.items()}
    results[act.name] = res
    print(f"[footfall] {NAME} {act.name}: {N} f · β " + " ".join(f"{l} {res['feet'][l]['duty']:.2f}" for l in ("LH", "LF", "RH", "RF"))
          + f" · 같은 쪽 위상 L {res['lateral_lag']['L']:.2f} R {res['lateral_lag']['R']:.2f} · 대각 {res['diag_lag']['LH-RF']:.2f}"
          + f" · 같은 쪽 함께 듦 L {res['same_air']['L']:.2f} R {res['same_air']['R']:.2f} · 대각 함께 듦 {res['diag_air']['LH-RF']:.2f}"
          + f" · 옆 지지 {res['lateral_support']:.2f} · 대각 지지 {res['diagonal_support']:.2f}"
          + f" · 땅 속도 {res['ground_speed'] * 100:.0f} cm/s · 주기 ÷ 자연 {res.get('cadence_ratio', 0):.2f}")

os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, f"{NAME}.json"), "w", encoding="utf-8") as fh:
    json.dump(dict(name=NAME, kind=prof["kind"], height=H, length=LEN, fps=FPS, actions=results), fh, ensure_ascii=False, indent=1)

# ── 옆모습 프레임 줄 — 다리마다 색 ───────────────────────────────
if STRIP:
    COL = {"LF": (0.92, 0.12, 0.08, 1), "LH": (1.0, 0.62, 0.0, 1), "RF": (0.1, 0.3, 0.95, 1), "RH": (0.1, 0.8, 0.9, 1), "L": (0.92, 0.12, 0.08, 1), "R": (0.1, 0.3, 0.95, 1)}
    gi = {g.index: g.name for g in mesh.vertex_groups}
    leg_of = {}
    for k, lab in label.items():
        for n in legs[k]["chain"]:
            leg_of[n] = lab
    attr = mesh.data.color_attributes.new("legcol", "FLOAT_COLOR", "POINT")
    for v in mesh.data.vertices:
        s = {}
        for e in v.groups:
            lab = leg_of.get(gi.get(e.group))
            if lab:
                s[lab] = s.get(lab, 0) + e.weight
        best = max(s, key=s.get) if s else None
        attr.data[v.index].color = COL[best] if best and s[best] > 0.35 else (0.62, 0.62, 0.6, 1)
    mesh.data.color_attributes.active_color = attr
    for o in meshes:
        if o is not mesh:
            o.hide_render = True
    scene.render.engine = "BLENDER_WORKBENCH"
    sh = scene.display.shading
    sh.light = "STUDIO"
    sh.color_type = "VERTEX"
    sh.show_shadows = False
    scene.render.resolution_x, scene.render.resolution_y = int(RES * 1.4), RES
    scene.render.film_transparent = False
    if scene.world is None:
        scene.world = bpy.data.worlds.new("w")
    scene.world.color = (1, 1, 1)
    bpy.ops.mesh.primitive_plane_add(size=LEN * 6, location=(0, CEN.y, GROUND - 0.001))
    plane = bpy.context.object
    pm = bpy.data.materials.new("ground")
    pm.diffuse_color = (0.85, 0.85, 0.82, 1)
    plane.data.materials.append(pm)
    cam_d = bpy.data.cameras.new("cam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = max(LEN, H * 1.4) * 1.25
    cam = bpy.data.objects.new("cam", cam_d)
    scene.collection.objects.link(cam)
    cam.location = (CEN.x + 10 * max(LEN, H), CEN.y, CEN.z)
    cam.rotation_euler = (math.radians(90), 0, math.radians(90))  # +X 에서 -X 를 봄 — 몸 왼쪽(+X)이 앞에, 머리(-Y)는 그림 왼쪽
    scene.camera = cam
    sd = os.path.join(OUT, "strip")
    os.makedirs(sd, exist_ok=True)
    for act in acts:
        if act.name not in results:
            continue
        set_action(act)
        f0 = int(act.frame_range[0])
        N = results[act.name]["frames"]
        for k in range(STRIP):
            f = f0 + int(round(k * N / STRIP))
            scene.frame_set(f)
            scene.render.filepath = os.path.join(sd, f"{NAME}_{act.name}_{k}.png")
            bpy.ops.render.render(write_still=True)
    print(f"[footfall] 프레임 줄 {sd}")
print(f"[footfall] 저장 {os.path.join(OUT, NAME + '.json')}")
