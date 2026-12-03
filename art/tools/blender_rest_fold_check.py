"""접힌 쉰 자세 재기(깃 날개 새 — 메인 12-03 「쉰 접힘 조건 a ~ e」의 a · b · c · d 를 그림에서 잰다. e 는 feather_check · rig_check).
blender -b -P blender_rest_fold_check.py -- <out_dir> <이름=set.glb> [<이름=set.glb> …]
        [--action idle] [--frame 0] [--size 960] [--scale 3.4] [--center 0,0,1.6] [--spec wingflap_stages.json]
        [--views "front:0:3,side:270:10,q34:55:-25,back:180:5,top:180:89.9"]

세트마다 서 있는 한 프레임을 다섯 보기로 찍는다(직교 카메라 · 틀 고정 — 세트끼리 화소가 같은 자리). 보기마다 셋:
  번호 그림(몸 파랑 · 왼 날개 빨강 · 오른 날개 초록, AA 없음) · 몸만 그림(날개 숨김) · 텍스처 그림(평면 빛 — 금색 화소 세기).
잰 것(<out_dir>/<이름>.json, 표는 rest_fold_report.py):
  a 앞 — 줄(높이)마다 윤곽 폭(어깨 줄 아래) · 몸 윤곽에서 떨어져 선 날개 조각(몸과 사이에 바탕이 낀 줄이 5 줄 넘는 덩이).
  b 뒤 — 두 날개가 보이는 줄마다 왼 · 오른 날개 사이 틈(화소, ≤ 0 = 겹침) · 날개 끝(3D)끼리 거리 · 꽁지 뿌리 높이 · 금색 화소(날개 위).
  c 보기마다 — 몸 윤곽 밖의 가는 선(폭 ≤ 3 px: 4 × 4 열림으로 지워지는 화소) 덩이 수 · 화소.
  d 면 돌림 — 어깨 · 손목 · 끝 세모 법선(몸 기준)을 기준서 단계 1 · 14 의 법선과 견줌. 세트에 wingflap 이 있으면 프레임마다 돌림도.
그림: <이름>_<보기>.png(텍스처 · 빛), <이름>_<보기>_id.png(번호 + 가는 선 자홍 · 떨어진 조각 노랑).
"""
import bpy, sys, os, math, json, numpy as np
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]


def opt(n, d):
    return a[a.index(n) + 1] if n in a else d


OUT = a[0]
SETS = [x.split("=", 1) for x in a[1:] if "=" in x and not x.startswith("--")]
ACT = opt("--action", "idle"); FR = int(opt("--frame", "0"))
SIZE = int(opt("--size", "960")); SCALE = float(opt("--scale", "3.4"))
CEN = Vector([float(x) for x in opt("--center", "0,0,1.6").split(",")])
SPEC = opt("--spec", "")
VIEWS = [(n, float(az), float(el)) for n, az, el in (v.split(":") for v in opt("--views", "front:0:3,side:270:10,q34:55:-25,back:180:5,top:180:89.9").split(","))]
os.makedirs(OUT, exist_ok=True)
TMP = os.path.join(OUT, "_tmp.png")
PX = SCALE / SIZE  # m / px


def erode(m, k):
    o = m.copy()
    for d in range(1, k):
        o[:, :-d] &= m[:, d:]; o[:, -d:] = False
    m2 = o.copy()
    for d in range(1, k):
        o[:-d, :] &= m2[d:, :]; o[-d:, :] = False
    return o


def dilate(m, k):
    o = m.copy()
    for d in range(1, k):
        o[:, d:] |= m[:, :-d]
    m2 = o.copy()
    for d in range(1, k):
        o[d:, :] |= m2[:-d, :]
    return o


def grow(m, r):
    o = m.copy()
    for _ in range(r):
        n = o.copy()
        n[1:, :] |= o[:-1, :]; n[:-1, :] |= o[1:, :]; n[:, 1:] |= o[:, :-1]; n[:, :-1] |= o[:, 1:]
        o = n
    return o


def comps(mask):
    H, W = mask.shape
    seen = np.zeros_like(mask)
    out = []
    for y0, x0 in zip(*np.nonzero(mask)):
        if seen[y0, x0]:
            continue
        st = [(y0, x0)]; seen[y0, x0] = True; pts = []
        while st:
            y, x = st.pop(); pts.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and not seen[yy, xx]:
                        seen[yy, xx] = True; st.append((yy, xx))
        out.append(np.array(pts))
    return out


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
    acts = {x.name.split("|")[-1].lower(): x for x in bpy.data.actions}

    def use(name, f):
        act = acts[name]
        arm.animation_data.action = act
        if act.slots:
            arm.animation_data.action_slot = act.slots[0]
        sc.frame_set(int(act.frame_range[0]) + f)
        bpy.context.view_layer.update()
        return act
    Bn = arm.data.bones
    GI = {g.index: g.name for g in me.vertex_groups}

    def owner(n):
        b = Bn.get(n)
        while b and b.name.split(".")[0] not in ("wing_upper", "wing_fore", "wing_hand"):
            b = b.parent
        return b.name if b else ""
    dom = [GI.get(max(v.groups, key=lambda e: e.weight).group, "") if v.groups else "" for v in me.data.vertices]
    own = [owner(n) for n in dom]
    cls = np.array([0 if not o else (1 if o.endswith(".L") else 2) for o in own])
    mw, aw = me.matrix_world, arm.matrix_world
    REST = np.array([list(mw @ v.co) for v in me.data.vertices])
    tipb = {}
    for s in ("L", "R"):
        sh = np.array(aw @ Bn[f"wing_upper.{s}"].head_local)
        idx = [i for i, o in enumerate(own) if o == f"wing_hand.{s}"]
        ti = idx[int(np.argmax(np.linalg.norm(REST[idx] - sh, axis=1)))]
        tipb[s] = (dom[ti], Bn[dom[ti]].matrix_local.inverted() @ (aw.inverted() @ Vector(REST[ti])))
        if s == "L":
            L_ = float(np.linalg.norm(REST[ti] - sh))
    pb = arm.pose.bones
    H = lambda n: aw @ pb[n].head

    def frame_geo():
        """몸 기준(밖 · 머리 쪽 · 등 쪽, m)으로 왼 날개 손목 · 팔꿈치 · 끝과 세모 법선."""
        p0, p1 = H("spine.001"), H("neck.001")
        b = Vector((0.0, p1.y - p0.y, p1.z - p0.z)).normalized()
        dv = Vector((0.0, b.z, -b.y))
        S = H("wing_upper.L")
        T = aw @ (pb[tipb["L"][0]].matrix @ tipb["L"][1])
        rel = lambda v: np.array([(v - S).x, (v - S).dot(b), (v - S).dot(dv)])
        W, E, Tt = rel(H("wing_hand.L")), rel(H("wing_fore.L")), rel(T)
        n = np.cross(Tt, W)
        return W, E, Tt, n / max(np.linalg.norm(n), 1e-9)
    res = dict(tag=tag, path=path, L=L_, px_mm=PX * 1000, size=SIZE)
    # d — 면 돌림
    use(ACT, FR)
    W, E, Tt, n0 = frame_geo()
    res["rest"] = dict(wrist=(W / L_ * 100).round(1).tolist(), elbow=(E / L_ * 100).round(1).tolist(), tip=(Tt / L_ * 100).round(1).tolist(), normal=n0.round(3).tolist())
    ang = lambda u, v: float(np.degrees(np.arccos(np.clip(np.dot(u, v), -1, 1))))
    if SPEC:
        st = json.load(open(SPEC, encoding="utf-8"))["stages"]
        sn = []
        for s_ in st:
            n = np.cross(np.array(s_["tip_body"]), np.array(s_["wrist_body"]))
            sn.append(n / max(np.linalg.norm(n), 1e-9))
        res["plane"] = dict(rest_to_stage1=ang(n0, sn[1]), stage14_to_rest=ang(sn[-2], n0), spec_rest_to_stage1=ang(sn[0], sn[1]), spec_stage14_to_rest=ang(sn[-2], sn[-1]))
    if "wingflap" in acts:
        act = acts["wingflap"]
        f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
        ns = []
        for f in range(f0, f1 + 1):
            use("wingflap", f - f0)
            ns.append(frame_geo()[3])
        steps = [ang(ns[i], ns[i + 1]) for i in range(len(ns) - 1)]
        res["wingflap_plane"] = dict(steps=[round(x, 1) for x in steps], max_step=max(steps), max_step_at=int(np.argmax(steps)),
                                     f0_to_f5=ang(ns[0], ns[min(5, len(ns) - 1)]), f41_to_end=ang(ns[min(41, len(ns) - 1)], ns[-1]))
        use(ACT, FR)
    # 3D 자리(cm, 세계)
    tips = {s: np.array(aw @ (pb[tipb[s][0]].matrix @ tipb[s][1])) * 100 for s in ("L", "R")}
    troot = np.array(H("tail.001") if "tail.001" in pb else H("tail")) * 100
    res["world_cm"] = dict(shoulder=(np.array(H("wing_upper.L")) * 100).round(1).tolist(), elbow=(np.array(H("wing_fore.L")) * 100).round(1).tolist(),
                           wrist=(np.array(H("wing_hand.L")) * 100).round(1).tolist(), tipL=tips["L"].round(1).tolist(), tipR=tips["R"].round(1).tolist(),
                           tip_gap=float(np.linalg.norm(tips["L"] - tips["R"])), tail_root=troot.round(1).tolist())
    # 메시를 몸 · 왼 날개 · 오른 날개로 나눔
    fcls = []
    for p in me.data.polygons:
        c = cls[list(p.vertices)]
        fcls.append(1 if (c == 1).sum() * 2 >= len(c) else (2 if (c == 2).sum() * 2 >= len(c) else 0))
    fcls = np.array(fcls)

    def separate(k):
        bpy.context.view_layer.objects.active = me
        for o in sc.objects:
            o.select_set(o is me)
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="DESELECT"); bpy.ops.object.mode_set(mode="OBJECT")
        for p, c in zip(me.data.polygons, fcls):
            p.select = bool(c == k)
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.separate(type="SELECTED"); bpy.ops.object.mode_set(mode="OBJECT")
        return next(o for o in sc.objects if o.type == "MESH" and o is not me and o.select_get())
    wR = separate(2)
    fcls = fcls[fcls != 2]
    wL = separate(1)
    body = me
    body.color = (0, 0, 1, 1); wL.color = (1, 0, 0, 1); wR.color = (0, 1, 0, 1)
    use(ACT, FR)
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sc.world = bpy.data.worlds.new("w")
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x = sc.render.resolution_y = SIZE
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = "ORTHO"; cam.data.ortho_scale = SCALE

    def render(show, mode, out=None):
        for o in (body, wL, wR):
            o.hide_render = o not in show
        if mode == "id":
            sh.light = "FLAT"; sh.color_type = "OBJECT"; sh.show_cavity = False; sc.world.color = (0, 0, 0); sc.display.render_aa = "OFF"
        elif mode == "flat":
            sh.light = "FLAT"; sh.color_type = "TEXTURE"; sh.show_cavity = False; sc.world.color = (0, 0, 0); sc.display.render_aa = "OFF"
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
    res["views"] = {}
    for vn, az, el in VIEWS:
        A_, E_ = math.radians(az), math.radians(el)
        d = Vector((math.sin(A_) * math.cos(E_), -math.cos(A_) * math.cos(E_), math.sin(E_)))
        cam.location = CEN + d * 6
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.update()
        R = cam.matrix_world.to_3x3()
        rx, ry = R @ Vector((1, 0, 0)), R @ Vector((0, 1, 0))

        def pix(p):
            v = Vector(p) - CEN
            return (v.dot(rx) / SCALE + 0.5) * SIZE, (0.5 - v.dot(ry) / SCALE) * SIZE
        I = render((body, wL, wR), "id")
        visB, visL, visR = I[:, :, 2] > 0.5, I[:, :, 0] > 0.5, I[:, :, 1] > 0.5
        allm = visB | visL | visR
        Bm = render((body,), "id")[:, :, 2] > 0.5
        F = render((body, wL, wR), "flat")
        render((body, wL, wR), "lit", os.path.join(OUT, f"{tag}_{vn}.png"))
        r_, g_, b_ = F[:, :, 0], F[:, :, 1], F[:, :, 2]
        mx, mn = F.max(2), F.min(2)
        sat = (mx - mn) / np.maximum(mx, 1e-6)
        gold = (r_ >= g_) & (g_ > b_) & (sat > 0.45) & (mx > 0.30) & ((g_ - b_) > 0.35 * (r_ - b_)) & (visL | visR)
        V = dict(wing_px=int((visL | visR).sum()), wing_out_px=int(((visL | visR) & ~Bm).sum()), gold_px=int(gold.sum()), all_px=int(allm.sum()))
        # c — 몸 윤곽 밖의 가는 선
        thin = allm & ~dilate(erode(allm, 4), 4) & ~grow(Bm, 2)
        tc = [c for c in comps(thin) if len(c) >= 8]
        V["thin"] = dict(n=len(tc), px=int(sum(len(c) for c in tc)), biggest=int(max((len(c) for c in tc), default=0)),
                         boxes=[[int(c[:, 1].min()), int(c[:, 0].min()), int(c[:, 1].max()), int(c[:, 0].max()), int(len(c))] for c in sorted(tc, key=len, reverse=True)[:12]])
        mark = np.zeros((SIZE, SIZE, 3), np.float32)
        mark[visB] = (0.25, 0.3, 0.55); mark[visL] = (0.85, 0.25, 0.2); mark[visR] = (0.2, 0.7, 0.3); mark[gold] = (1.0, 0.8, 0.1)
        for c in tc:
            mark[c[:, 0], c[:, 1]] = (1.0, 0.0, 1.0)
        ys = np.nonzero(allm.any(1))[0]
        rows = {int(y): [int(np.nonzero(allm[y])[0][0]), int(np.nonzero(allm[y])[0][-1])] for y in ys}
        sy = pix(H("wing_upper.L"))[1]
        V["shoulder_row"] = float(sy); V["tail_root_row"] = float(pix(Vector(troot / 100))[1]); V["rows"] = rows
        if vn == "front":
            # a — 몸에서 떨어져 선 날개 조각: 몸 윤곽 밖의 날개 덩이 가운데, 안쪽(가운데 쪽)으로 바탕이 낀 줄이 5 줄 넘는 것
            cx = pix(CEN)[0]
            free = []
            for c in comps((visL | visR) & ~Bm):
                if len(c) < 20:
                    continue
                gaps = 0
                for y in np.unique(c[:, 0]):
                    xs = c[c[:, 0] == y, 1]
                    x = int(xs.min()) if xs.mean() > cx else int(xs.max())
                    stp = -1 if xs.mean() > cx else 1
                    g = 0; x += stp
                    while 0 <= x < SIZE and not allm[y, x] and abs(x - cx) > 1:
                        g += 1; x += stp
                    if g >= 2 and abs(x - cx) > 1:
                        gaps += 1
                if gaps >= 5 and y >= sy:
                    free.append(dict(px=int(len(c)), gap_rows=int(gaps), box=[int(c[:, 1].min()), int(c[:, 0].min()), int(c[:, 1].max()), int(c[:, 0].max())]))
                    mark[c[:, 0], c[:, 1]] = (1.0, 1.0, 0.2)
            V["free_tips"] = free
        if vn == "back":
            gaps = {}
            for y in ys:
                xl, xr = np.nonzero(visL[y])[0], np.nonzero(visR[y])[0]
                if len(xl) and len(xr):
                    gaps[int(y)] = int(max(xl.min() - xr.max(), xr.min() - xl.max()))
            V["lr_gap"] = gaps
            V["tipL_px"] = [float(x) for x in pix(Vector(tips["L"] / 100))]; V["tipR_px"] = [float(x) for x in pix(Vector(tips["R"] / 100))]
        img = bpy.data.images.new("m", SIZE, SIZE)
        img.pixels.foreach_set(np.concatenate([mark[::-1], np.ones((SIZE, SIZE, 1), np.float32)], 2).ravel())
        img.filepath_raw = os.path.join(OUT, f"{tag}_{vn}_id.png"); img.file_format = "PNG"; img.save()
        bpy.data.images.remove(img)
        res["views"][vn] = V
        print(f"[rest_fold] {tag} {vn}: 날개 {V['wing_px']} px(몸 밖 {V['wing_out_px']}) · 금색 {V['gold_px']} · 가는 선 {V['thin']['n']} 덩이 {V['thin']['px']} px" + (f" · 떨어진 조각 {len(V['free_tips'])}" if vn == "front" else ""))
    json.dump(res, open(os.path.join(OUT, f"{tag}.json"), "w", encoding="utf-8"), ensure_ascii=False)
    r = res["rest"]
    print(f"[rest_fold] {tag}: 손목(밖 · 머리 · 등 % L) {r['wrist']} · 팔꿈치 {r['elbow']} · 끝 {r['tip']} · 끝 사이 {res['world_cm']['tip_gap']:.0f} cm"
          + (f" · 면 돌림 쉼→단계 1 {res['plane']['rest_to_stage1']:.0f}° · 단계 14→쉼 {res['plane']['stage14_to_rest']:.0f}°" if "plane" in res else "")
          + (f" · wingflap 프레임당 최대 {res['wingflap_plane']['max_step']:.0f}°(f{res['wingflap_plane']['max_step_at']})" if "wingflap_plane" in res else ""))


for tag, path in SETS:
    measure(tag, path)
if os.path.exists(TMP):
    os.remove(TMP)
