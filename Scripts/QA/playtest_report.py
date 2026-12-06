# 자동 플레이테스트 표(Saved\Playtest\<이름>.csv 여러 개)를 판 × 실력으로 모아 마크다운 표로 찍는다. docs/dev/playtest 「표 만들기」.
#
#   python Scripts\QA\playtest_report.py Saved\Playtest\run_a.csv Saved\Playtest\run_b.csv
#
# 무효 판(표의 Invalid 칸이 - 가 아닌 판 — 떨어짐 · 싸움터 밖 · 전투 상태 안 켜짐 · 적이 되돌아감(시간 끝 판만) · 시작 시각)은 빼고 센다.
# 「유효 / 무효」 칸에 둘을 함께 적고, 무효 까닭별 수와 묶음에 걸린 횟수(봇이 25 m 묶음에 들어간 수, 판 평균)를 덧붙인다.
# Invalid 칸이 없는 옛 표(12-07 전)는 모두 유효로 센다 — 옛 표는 무효를 세지 않았다는 뜻이다.
#
# 칸: 판 수 · 이김 비율 · 걸린 시간(가운데값, 이긴 판) · 받은 피해(평균) · 쓴 마나(평균) · 쓰러짐 · 예고 뒤 안 맞은 비율(예고 수 대비) · 남은 적 체력(진 판 평균) · 완드가 판 안에서 부러진 수.
import csv
import statistics
import sys
from collections import OrderedDict

def invalid_reasons(row):
    """무효 까닭(없으면 "-"). Leash(적이 되돌아감)는 시간 끝 판에서만 무효 — 이김 · 쓰러짐으로 끝난 판은 싸움이 끝까지 갔다.
    12-07 의 봇은 Leash 를 결과와 상관없이 적었다(m7_1p_out) — 그 표도 여기서 같은 규칙으로 다시 가른다."""
    parts = [p for p in (row.get("Invalid") or "-").strip().split(";") if p and p != "-"]
    if row.get("Result") != "Timeout":
        parts = [p for p in parts if p != "Leash"]
    return ";".join(parts) if parts else "-"


ORDER = ["T1", "B1", "T2", "Mix4", "Mix6", "Mix8", "Officer", "OfficerPlus", "Boss", "BossFar"]
TIERS = ["Low", "Mid", "High"]


def load(paths):
    rows = []
    for path in paths:
        with open(path, encoding="utf-8") as handle:
            rows.extend(csv.DictReader(handle))
    return rows


def fmt_time(seconds):
    seconds = int(round(seconds))
    return "%d:%02d" % (seconds // 60, seconds % 60)


def main(paths):
    sys.stdout.reconfigure(encoding="utf-8")
    rows = load(paths)
    groups = OrderedDict()
    invalid = OrderedDict()
    bound = OrderedDict()
    far = OrderedDict()
    for row in rows:
        key = (row["Scenario"], row["Tier"])
        groups.setdefault(key, [])
        invalid.setdefault(key, [])
        bound.setdefault(key, []).append(float(row.get("BoundHits") or 0))
        far.setdefault(key, []).append(float(row.get("MaxFieldMeters") or 0))
        reason = invalid_reasons(row)
        if reason and reason != "-":
            invalid[key].append(reason)
        else:
            groups[key].append(row)
    keys = sorted(groups, key=lambda k: (ORDER.index(k[0]) if k[0] in ORDER else 99, TIERS.index(k[1]) if k[1] in TIERS else 9))
    print("| 판 | 실력 | 유효 / 무효 | 이김 | 시간(이긴 판 가운데값) | 받은 피해 | 쓴 마나 | 쓰러짐 | 예고 피함 | 진 판의 남은 적 체력 | 완드 부러짐 |")
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    notes = []
    for key in keys:
        group = groups[key]
        n = len(group)
        bad = invalid[key]
        if bad:
            counts = OrderedDict()
            for reason in bad:
                for part in reason.split(";"):
                    counts[part] = counts.get(part, 0) + 1
            notes.append("%s %s 무효 %d — %s" % (key[0], key[1], len(bad), ", ".join("%s %d" % item for item in counts.items())))
        if bound[key] and max(bound[key]) > 0:
            notes.append("%s %s 묶음에 걸림 판 평균 %.1f 번(최대 %d) · 시작 자리에서 가장 멀리 판 평균 %.1f m(최대 %.1f)" % (key[0], key[1], statistics.mean(bound[key]), max(bound[key]), statistics.mean(far[key]), max(far[key])))
        if n == 0:
            print("| %s | %s | 0 / %d | — | — | — | — | — | — | — | — |" % (key[0], key[1], len(bad)))
            continue
        wins = [r for r in group if r["Result"] == "Win"]
        downs = sum(1 for r in group if r["Result"] == "Down")
        timeouts = sum(1 for r in group if r["Result"] == "Timeout")
        win_time = fmt_time(statistics.median(float(r["Seconds"]) for r in wins)) if wins else "—"
        damage = statistics.mean(float(r["DamageTaken"]) for r in group)
        mana = statistics.mean(float(r["ManaSpent"]) for r in group)
        tele = sum(int(r["Telegraphs"]) for r in group)
        hits = sum(int(r["Hits"]) for r in group)
        dodge = "%d%% (%d/%d)" % (round(100.0 * (tele - hits) / tele), tele - hits, tele) if tele else "—"
        lost = [r for r in group if r["Result"] != "Win"]
        left = "%d%%" % round(100.0 * statistics.mean(float(r["EnemyHealthLeft"]) for r in lost)) if lost else "—"
        broke = sum(1 for r in group if r.get("WandLeft") not in (None, "") and float(r["WandLeft"]) <= 0)
        down_text = "%d" % downs + (" (+시간 끝 %d)" % timeouts if timeouts else "")
        print("| %s | %s | %d / %d | %d%% | %s | %.0f | %.0f | %s | %s | %s | %d |" % (
            key[0], key[1], n, len(bad), round(100.0 * len(wins) / n), win_time, damage, mana, down_text, dodge, left, broke))
    if notes:
        print()
        for note in notes:
            print("- " + note)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("사용: playtest_report.py <csv> [csv …]")
        sys.exit(1)
    main(sys.argv[1:])
