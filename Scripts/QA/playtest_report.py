# 자동 플레이테스트 표(Saved\Playtest\<이름>.csv 여러 개)를 판 × 실력으로 모아 마크다운 표로 찍는다. docs/dev/playtest 「표 만들기」.
#
#   python Scripts\QA\playtest_report.py Saved\Playtest\run_a.csv Saved\Playtest\run_b.csv
#
# 칸: 판 수 · 이김 비율 · 걸린 시간(가운데값, 이긴 판) · 받은 피해(평균) · 쓴 마나(평균) · 쓰러짐 · 예고 뒤 안 맞은 비율(예고 수 대비) · 남은 적 체력(진 판 평균) · 완드가 판 안에서 부러진 수.
import csv
import statistics
import sys
from collections import OrderedDict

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
    for row in rows:
        groups.setdefault((row["Scenario"], row["Tier"]), []).append(row)
    keys = sorted(groups, key=lambda k: (ORDER.index(k[0]) if k[0] in ORDER else 99, TIERS.index(k[1]) if k[1] in TIERS else 9))
    print("| 판 | 실력 | 판 수 | 이김 | 시간(이긴 판 가운데값) | 받은 피해 | 쓴 마나 | 쓰러짐 | 예고 피함 | 진 판의 남은 적 체력 | 완드 부러짐 |")
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for key in keys:
        group = groups[key]
        n = len(group)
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
        print("| %s | %s | %d | %d%% | %s | %.0f | %.0f | %s | %s | %s | %d |" % (
            key[0], key[1], n, round(100.0 * len(wins) / n), win_time, damage, mana, down_text, dodge, left, broke))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("사용: playtest_report.py <csv> [csv …]")
        sys.exit(1)
    main(sys.argv[1:])
