"""Build the satellite-era global mean sea level series from NOAA's Laboratory for Satellite Altimetry.

archive/noaa-lsa-slr_sla_gbl_free_all_66.csv
    https://www.star.nesdis.noaa.gov/socd/lsa/SeaLevelRise/slr/slr_sla_gbl_free_all_66.csv
    (mean sea level anomaly, global ocean 66S-66N, annual signals removed, mm; one column per mission)
-> data/satellite-gmsl.csv         one row per ~10-day estimate, merged into one series: each mission
                                   is used from the date its successor's record starts (newest mission wins)
-> data/satellite-gmsl-annual.csv  calendar-year means (complete years only)

Standard library only. Run: python3 scripts/satellite.py
"""
import csv
import datetime
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "archive" / "noaa-lsa-slr_sla_gbl_free_all_66.csv"


def to_date(y):
    year = int(y)
    start = datetime.date(year, 1, 1)
    days = (datetime.date(year + 1, 1, 1) - start).days
    return start + datetime.timedelta(days=round((y - year) * days))


def main():
    lines = [l for l in SRC.read_text().splitlines() if l and not l.startswith("#")]
    rows = list(csv.reader(lines))
    head, data = rows[0], rows[1:]
    assert head[0] == "year" and head[1:] == ["TOPEX/Poseidon", "Jason-1", "Jason-2", "Jason-3", "Sentinel-6MF"], head
    missions = head[1:]
    first = {}
    for r in data:
        for m, v in zip(missions, r[1:]):
            if v.strip() and m not in first:
                first[m] = float(r[0])
    out = []
    for r in data:
        t = float(r[0])
        for i, m in enumerate(missions):
            v = r[1 + i].strip() if 1 + i < len(r) else ""
            nxt = missions[i + 1] if i + 1 < len(missions) else None
            if v and (nxt is None or t < first[nxt]):
                out.append([f"{t:.5f}", to_date(t).isoformat(), m, f"{float(v):.2f}"])
    out.sort(key=lambda x: float(x[0]))
    assert len(out) > 1100, len(out)
    with open(ROOT / "data" / "satellite-gmsl.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["decimal_year", "date", "mission", "gmsl_mm"])
        w.writerows(out)
    years = defaultdict(list)
    for x in out:
        years[int(float(x[0]))].append(float(x[3]))
    last = max(years)
    with open(ROOT / "data" / "satellite-gmsl-annual.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["year", "gmsl_mm", "estimates"])
        for y in sorted(years):
            if 1993 <= y < last:  # 1992 has a few December values; the last year is partial
                w.writerow([y, f"{sum(years[y]) / len(years[y]):.1f}", len(years[y])])
    print(f"{len(out)} estimates {out[0][1]} to {out[-1][1]}; annual 1993-{last - 1}")


if __name__ == "__main__":
    main()
