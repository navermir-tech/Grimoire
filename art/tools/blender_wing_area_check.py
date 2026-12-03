"""검사 13(선 날갯짓 올림 — 메인 12-03 새 정의)을 그림에서 잰다. 11 차 검토의 「옆 ÷ 앞 ≥ 1.5」는 메인이 잘못 준 값이라 버린다.
blender -b -P blender_wing_area_check.py -- <out_dir> <이름=set.glb> [<이름=set.glb> …]
        [--action wingflap] [--frames 16,17,18,24,25,26] [--size 960] [--scale 7.0] [--center 0,0,2.0]
        [--views "front:0:3,side:270:10"] [--pairs "이름=f16:0,f17:12,…"] [--no-shots]

프레임마다(직교 카메라 · 틀 고정 · AA 없는 번호 그림으로 화소를 센다):
  13a  한 날개(왼)만 남기고 찍은 넓이(가림 없음) ÷ 그 프레임에 그 날개가 가장 넓게 비치는 방향의 넓이 — 앞 · 옆 카메라 저마다 ≥ 0.45.
       가장 넓은 방향 = 날개 면 넓이 벡터의 주축(Σ A n nᵀ 의 가장 큰 고유 벡터)에서 찍은 넓이와 앞 · 옆 넓이 가운데 큰 값.
  13b  앞 넓이 ÷ 옆 넓이 0.6 ~ 1.6(같은 한 날개 넓이).
  13c  앞 카메라(몸 · 두 날개 다 보임)에서 보이는 팔 관(살 — wing_upper · wing_fore · wing_hand 뼈가 큰 무게인 면) 화소 ÷ 날개 화소 ≤ 10 %.
  뚫는 깃 카드 쌍 0 은 feather_check.py --per-frame 값을 --pairs 로 받아 표에 적는다(안 주면 「안 잼」).
낸 것: <out_dir>/<이름>.json · <이름>_f<프레임>_<보기>.png(텍스처 · 빛) · <out_dir>/table.md(세트 × 프레임 표, 세트마다 한 줄 요약).
"""
import bpy, sys, os, math, json, numpy as np
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]


def opt(n, d):
    return a[a.index(n) + 1] if n in a else d


OUT = a[0]
SETS = []
for x in a[1:]:
    if x.startswith("--"):
        break
    if "=" in x:
        SETS.append(x.split("=", 1))
ACT = opt("--action", "wingflap")
FRAMES = [int(x) for x in opt("--frames", "16,17,18,24,25,26").split(",")]
SIZE = int(opt("--size", "960")); SCALE = float(opt("--scale", "7.0"))
CEN = Vector([float(x) for x in opt("--center", "0,0,2.0").split(",")])
VIEWS = [(n, float(az), float(el)) for n, az, el in (v.split(":") for v in opt("--views", "front:0:3,side:270:10").split(","))]
SHOTS = "--no-shots" not in a
PAIRS = {}
if "--pairs" in a:
    i = a.index("--pairs") + 1
    while i < len(a) and not a[i].startswith("--"):
        k, v = a[i].split("=", 1)
        PAIRS[k] = {int(p.split(":")[0].lstrip("f")): int(p.split(":")[1]) for p in v.split(",") if p}
        i += 1
os.makedirs(OUT, exist_ok=True)
TMP = os.path.join(OUT, "_tmp.png")
A_MIN, B_LO, B_HI, C_MAX = 0.45, 0.6, 1.6, 10.0


def measure(tag, path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    sc = bpy.context.scene
    arm = next(o for o in sc.objects if o.type == "ARMATURE")
    me = max((o for o in sc.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
    for o in list(sc.objects):
        if o.type == "MESH" and o is not me:
            o.hide_render = True
    arm.animation_data_create()
    act = next(x for x in bpy.data.actions if x.name.split("|")[-1].lower() == ACT)
    arm.animation_data.action = act
    if act.slots:
        arm.animation_data.action_slot = act.slots[0]
    f0 = int(act.frame_range[0])
    Bn = arm.data.bones
    GI = {g.index: g.name for g in me.vertex_groups}
    ARM = ("wing_upper", "wing_fore", "wing_hand")

    def owner(n):
        b = Bn.get(n)
        while b and b.name.split(".")[0] not in ARM:
            b = b.parent
        return b.name if b else ""
    dom = [GI.get(max(v.groups, key=lambda e: e.weight).group, "") if v.groups else "" for v in me.data.vertices]
    # 0 몸 · 1 왼 깃 · 2 왼 팔 관 · 3 오른 깃 · 4 오른 팔 관
    vc = []
    for n in dom:
        o = owner(n)
        if not o:
            vc.append(0)
        else:
            flesh = n.split(".")[0] in ARM
            vc.append((2 if flesh else 1) if o.endswith(".L") else (4 if flesh else 3))
    vc = np.array(vc)
    fc = []
    for p in me.data.polygons:
        c = vc[list(p.vertices)]
        w = c[c > 0]
        if len(w) * 2 < len(c):
            fc.append(0)
        else:
            vals, cnt = np.unique(w, return_counts=True)
            fc.append(int(vals[np.argmax(cnt)]))
    fc = np.array(fc)

    def separate(k):
        nonlocal fc
        if not (fc == k).any():
            return None
        bpy.context.view_layer.objects.active = me
        for o in sc.objects:
            o.select_set(o is me)
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="DESELECT"); bpy.ops.object.mode_set(mode="OBJECT")
        for p, c in zip(me.data.polygons, fc):
            p.select = bool(c == k)
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.separate(type="SELECTED"); bpy.ops.object.mode_set(mode="OBJECT")
        fc = fc[fc != k]
        return next(o for o in sc.objects if o.type == "MESH" and o is not me and o.select_get())
    parts = {k: separate(k) for k in (4, 3, 2, 1)}
    parts[0] = me
    COL = {0: (0, 0, 1, 1), 1: (1, 0, 0, 1), 2: (1, 1, 0, 1), 3: (0, 1, 0, 1), 4: (0, 1, 1, 1)}
    for k, o in parts.items():
        if o:
            o.color = COL[k]
    objs = [o for o in parts.values() if o]
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sc.world = bpy.data.worlds.new("w")
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x = sc.render.resolution_y = SIZE
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = "ORTHO"; cam.data.ortho_scale = SCALE

    def render(show, mode, out=None):
        for o in objs:
            o.hide_render = o not in show
        if mode == "id":
            sh.light = "FLAT"; sh.color_type = "OBJECT"; sh.show_cavity = False; sc.world.color = (0, 0, 0); sc.display.render_aa = "OFF"
        else:
            sh.light = "STUDIO"; sh.color_type = "TEXTURE"; sh.show_cavity = True; sc.world.color = (0.75, 0.8, 0.86); sc.display.render_aa = "8"
        sc.render.filepath = out or TMP
        bpy.ops.render.render(write_still=True)
        if out:
            return None
        im = bpy.data.images.load(TMP, check_existing=False)
        A = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(A)
        A = A.reshape(im.size[1], im.size[0], 4)[::-1, :, :3].copy()
        bpy.data.images.remove(im)
        return A

    def aim(d, cen):
        cam.location = Vector(cen) + Vector(d).normalized() * 9
        cam.rotation_euler = (-Vector(d)).to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.update()

    def vdir(az, el):
        A_, E_ = math.radians(az), math.radians(el)
        return Vector((math.sin(A_) * math.cos(E_), -math.cos(A_) * math.cos(E_), math.sin(E_)))
    wingL = [parts[k] for k in (1, 2) if parts[k]]

    def wing_axis():
        """왼 날개 면 넓이 벡터의 주축과 무게 중심(세계)."""
        dg = bpy.context.evaluated_depsgraph_get()
        M = np.zeros((3, 3)); cs = np.zeros(3); at = 0.0
        for o in wingL:
            oe = o.evaluated_get(dg); m = oe.to_mesh()
            n = len(m.polygons)
            nr = np.empty(n * 3, np.float32); ar = np.empty(n, np.float32); ce = np.empty(n * 3, np.float32)
            m.polygons.foreach_get("normal", nr); m.polygons.foreach_get("area", ar); m.polygons.foreach_get("center", ce)
            oe.to_mesh_clear()
            R = np.array(o.matrix_world.to_3x3()); T = np.array(o.matrix_world.translation)
            nr = nr.reshape(-1, 3) @ R.T; ce = ce.reshape(-1, 3) @ R.T + T
            M += (nr * ar[:, None]).T @ nr; cs += (ce * ar[:, None]).sum(0); at += float(ar.sum())
        w, v = np.linalg.eigh(M)
        return v[:, -1], cs / max(at, 1e-9)
    res = dict(tag=tag, path=path, px_mm=SCALE / SIZE * 1000, frames={})
    edge = lambda m: bool(m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any())
    for f in FRAMES:
        sc.frame_set(f0 + f)
        bpy.context.view_layer.update()
        r = {}
        solo = {}
        for vn, az, el in VIEWS:
            d = vdir(az, el)
            aim(d, CEN)
            I = render(wingL, "id")
            m = I.max(2) > 0.5
            solo[vn] = int(m.sum()); r[vn + "_cut"] = edge(m)
            I = render(objs, "id")
            R_, G_, B_ = I[:, :, 0] > 0.5, I[:, :, 1] > 0.5, I[:, :, 2] > 0.5
            armpx = int((R_ & G_ & ~B_).sum() + (G_ & B_ & ~R_).sum())
            featpx = int((R_ & ~G_ & ~B_).sum() + (G_ & ~R_ & ~B_).sum())
            r[vn + "_arm_px"] = armpx; r[vn + "_wing_px"] = armpx + featpx
            if SHOTS:
                render(objs, "id", os.path.join(OUT, f"{tag}_f{f:02d}_{vn}_id.png"))  # 몸 파랑 · 왼 깃 빨강 · 왼 팔 관 노랑 · 오른 깃 초록 · 오른 팔 관 청록
                render(objs, "lit", os.path.join(OUT, f"{tag}_f{f:02d}_{vn}.png"))
        ax, cen = wing_axis()
        aim(Vector(ax), cen)
        m = render(wingL, "id").max(2) > 0.5
        r["axis"] = [round(float(x), 3) for x in ax]; r["axis_px"] = int(m.sum()); r["axis_cut"] = edge(m)
        fr, sd = solo.get("front", 0), solo.get("side", 0)
        mx = max(r["axis_px"], fr, sd, 1)
        r.update(front_px=fr, side_px=sd, max_px=mx, a_front=fr / mx, a_side=sd / mx, b=fr / max(sd, 1),
                 c=100.0 * r.get("front_arm_px", 0) / max(r.get("front_wing_px", 0), 1), pairs=PAIRS.get(tag, {}).get(f))
        r["ok"] = dict(a=r["a_front"] >= A_MIN and r["a_side"] >= A_MIN, b=B_LO <= r["b"] <= B_HI, c=r["c"] <= C_MAX,
                       pairs=None if r["pairs"] is None else r["pairs"] == 0)
        res["frames"][f] = r
        cut = " · 틀 밖으로 잘림!" if (r.get("front_cut") or r.get("side_cut") or r["axis_cut"]) else ""
        print(f"[c13] {tag} f{f}: 13a 앞 {r['a_front']:.2f} · 옆 {r['a_side']:.2f} / 13b 앞÷옆 {r['b']:.2f} / 13c 팔 관 {r['c']:.1f} % / 넓이 px 앞 {fr} · 옆 {sd} · 가장 넓게 {mx}{cut}")
    json.dump(res, open(os.path.join(OUT, tag + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return res


ALL = [measure(t, p) for t, p in SETS]
ok = lambda b: "—" if b is None else ("✅" if b else "❌")
L = ["| 세트 | 프레임 | 13a 앞 | 13a 옆 | 13b 앞 ÷ 옆 | 13c 팔 관 % | 뚫는 쌍 | 넷 다 |", "|---|---|---|---|---|---|---|---|"]
S = ["| 세트 | 13a(가장 낮은 앞 · 옆) | 13b(범위) | 13c(가장 큰) | 뚫는 쌍(가장 많은) | 여섯 프레임 다 통과 |", "|---|---|---|---|---|---|"]
for res in ALL:
    fr = res["frames"]
    for f, r in fr.items():
        o = r["ok"]; allok = o["a"] and o["b"] and o["c"] and (o["pairs"] is True)
        L.append(f"| {res['tag']} | f{f} | {ok(r['a_front'] >= A_MIN)} {r['a_front']:.2f} | {ok(r['a_side'] >= A_MIN)} {r['a_side']:.2f} | {ok(o['b'])} {r['b']:.2f} | {ok(o['c'])} {r['c']:.1f} | "
                 + ("안 잼" if r["pairs"] is None else f"{ok(o['pairs'])} {r['pairs']}") + f" | {ok(allok if o['pairs'] is not None else None)} |")
    v = list(fr.values())
    pr = [r["pairs"] for r in v if r["pairs"] is not None]
    a_ok = all(r["ok"]["a"] for r in v); b_ok = all(r["ok"]["b"] for r in v); c_ok = all(r["ok"]["c"] for r in v)
    p_ok = None if len(pr) < len(v) else max(pr) == 0
    S.append(f"| {res['tag']} | {ok(a_ok)} 앞 {min(r['a_front'] for r in v):.2f} · 옆 {min(r['a_side'] for r in v):.2f} | {ok(b_ok)} {min(r['b'] for r in v):.2f} ~ {max(r['b'] for r in v):.2f} | "
             f"{ok(c_ok)} {max(r['c'] for r in v):.1f} % | " + ("안 잼" if not pr else f"{ok(p_ok)} {max(pr)}") + f" | {ok(None if p_ok is None else (a_ok and b_ok and c_ok and p_ok))} |")
open(os.path.join(OUT, "table.md"), "w", encoding="utf-8").write("\n".join(S) + "\n\n" + "\n".join(L) + "\n")
print("\n".join(S))
