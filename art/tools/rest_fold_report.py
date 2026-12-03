"""쉰 접힘 조건 표 — blender_rest_fold_check.py 가 낸 JSON 을 기준 세트와 견준다(메인 12-03 조건 a ~ d, e 는 feather_check · rig_check 값을 받아 적음).
python rest_fold_report.py <out_dir> <기준 이름> <이름> [<이름> …] [--e "이름=겹침 쌍,찢김,몸 속 %" …]
조건: a 앞 윤곽 폭 ≤ 기준 × 1.10(어깨 아래 모든 줄) · 떨어져 선 날개 끝 0 / b 뒤 — 두 날개 끝이 만나거나 겹침 · 금색 화소 ≤ 기준 /
      c 다섯 보기 가는 선 0 / d 면 돌림 쉼 ↔ 단계 1 · 단계 14 ↔ 쉼 ≤ 60°, 프레임당 ≤ 25° / e 깃 뚫음 0 · 찢김 0 · 몸 속 깃 % ≤ 기준.
"""
import sys, json, os

a = sys.argv[1:]
E = {}
while "--e" in a:
    i = a.index("--e"); k, v = a[i + 1].split("="); E[k] = [float(x) for x in v.split(",")]; a = a[:i] + a[i + 2:]
D, REF, TAGS = a[0], a[1], a[2:]
J = {t: json.load(open(os.path.join(D, t + ".json"), encoding="utf-8")) for t in [REF] + TAGS}
R = J[REF]
ok = lambda b: "✅" if b else "❌"


def widths(j):
    v = j["views"]["front"]
    return {int(y): x[1] - x[0] + 1 for y, x in v["rows"].items() if int(y) >= v["shoulder_row"]}


def cond(t):
    j = J[t]; mm = j["px_mm"]
    w, wr = widths(j), widths(R)
    rat = [(w[y] / wr[y], y) for y in w if y in wr and wr[y] >= 20]
    mr, my = max(rat)
    over = sum(1 for r_, _ in rat if r_ > 1.10)
    free = j["views"]["front"].get("free_tips", [])
    a_ok = over == 0 and not free
    bk = j["views"]["back"]
    g = {int(y): v for y, v in bk["lr_gap"].items()}
    # 날개 끝 줄 = 두 날개 끝(3D)의 화면 줄 가운데 ± 10 px 안에서 가장 작은 틈. 그 줄에 두 날개가 다 안 보이면 가장 가까운 줄
    ty = (bk["tipL_px"][1] + bk["tipR_px"][1]) / 2
    near = [v for y, v in g.items() if abs(y - ty) <= 10]
    tip_gap = min(near) if near else None
    min_gap = min(g.values()) if g else None
    gold, gold_r = bk["gold_px"], R["views"]["back"]["gold_px"]
    meet = (tip_gap is not None and tip_gap <= 2) or (min_gap is not None and min_gap <= 2 and min(y for y, v in g.items() if v <= 2) >= bk["tail_root_row"] - 40)
    b_ok = bool(meet) and gold <= gold_r
    thin = {vn: v["thin"]["n"] for vn, v in j["views"].items()}
    c_ok = sum(thin.values()) == 0
    p = j.get("plane", {}); wf = j.get("wingflap_plane")
    d_ok = p and p["rest_to_stage1"] <= 60 and p["stage14_to_rest"] <= 60 and (wf is None or wf["max_step"] <= 25)
    e = E.get(t); er = E.get(REF)
    e_ok = None if not e else (e[0] == 0 and e[1] == 0 and (er is None or e[2] <= er[2]))
    return dict(a=(a_ok, f"폭 비 최대 {mr:.2f}(줄 {my} · {over} 줄 넘음) · 떨어진 끝 {len(free)}"),
                b=(b_ok, f"끝 줄 틈 {tip_gap if tip_gap is not None else '안 보임'} px · 가장 좁은 틈 {min_gap} px · 끝 사이(3D) {j['world_cm']['tip_gap']:.0f} cm · 금색 {gold}(기준 {gold_r}) px"),
                c=(c_ok, "가는 선 " + " · ".join(f"{vn} {n}" for vn, n in thin.items())),
                d=(bool(d_ok), (f"쉼→단계 1 {p['rest_to_stage1']:.0f}° · 단계 14→쉼 {p['stage14_to_rest']:.0f}°" if p else "기준서 없음") + (f" · 프레임당 최대 {wf['max_step']:.0f}°(f{wf['max_step_at']})" if wf else " · 프레임당은 wingflap 을 구워야")),
                e=(e_ok, "안 잼" if not e else f"뚫음 {e[0]:.0f} 쌍 · 찢김 {e[1]:.0f} · 몸 속 깃 {e[2]:.1f} %" + (f"(기준 {er[2]:.1f})" if er else "")))


print("| 세트 | 손목(밖 · 머리 · 등 % L) | 끝 | a 앞 윤곽 | b 뒤 | c 가는 선 | d 면 돌림 | e 깃 |")
print("|---|---|---|---|---|---|---|---|")
for t in [REF] + TAGS:
    c = cond(t); r = J[t]["rest"]
    cell = lambda k: ("—" if c[k][0] is None else ok(c[k][0])) + " " + c[k][1]
    print(f"| {t} | {r['wrist']} | {r['tip']} | " + " | ".join(cell(k) for k in "abcde") + " |")
