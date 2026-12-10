"""
Close the finished season and set up the new one.

Runs on 1 January (see .github/workflows/new-season.yml), or by hand:

    python code/new_season.py            # archives last year's season
    python code/new_season.py 2026       # archives a given season

What it does:
  1. copies the season's score files to archive/<season>/
  2. resets points: monthly points/ranks to 0, month counter to 1,
     pre-season points cleared, season CQ ranking emptied
  3. leaves rosters and budgets in data/teams.json untouched

It stops without changing anything if archive/<season>/ already exists,
so running it twice can't wipe the new season.
"""

import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# Files copied to the archive (paths relative to the repo root).
ARCHIVE_FILES = [
    "data/totale.csv",
    "data/mensile.csv",
    "data/monthly_points.csv",
    "data/monthly_rank.csv",
    "data/state.json",
    "data/teams.json",
    "data/cqranking_riders.csv",
    "data/cqranking_riders_preseason.csv",
    "data/current_cqranking_riders.csv",
    "classifica_totale_big.html",
    "classifica_totale_small.html",
    "classifica_mensile.html",
    "monthly_points.md",
    "monthly_rank.md",
    "c_squadre.md",
]

CQ_COLUMNS = ["Rank", "Prev.", "Country Flag", "Rider", "Team", "Date of birth", "CQ"]


def archive(season):
    dest = ROOT / "archive" / str(season)
    if dest.exists():
        sys.exit(f"archive/{season}/ already exists: season {season} was already closed. Nothing done.")
    for rel in ARCHIVE_FILES:
        src = ROOT / rel
        if not src.exists():
            print(f"  (skipped, missing) {rel}")
            continue
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, target)
        print(f"  archived {rel}")


def reset_points(new_season):
    # Monthly points and ranks: same teams and columns, all zeros.
    for name in ("monthly_points.csv", "monthly_rank.csv"):
        path = DATA / name
        df = pd.read_csv(path)
        df.iloc[:, 1:] = 0
        df.to_csv(path, index=False)

    # Total and current-month standings: every team on 0.
    with open(DATA / "teams.json", encoding="utf-8") as f:
        teams = json.load(f)
    names = sorted(t["name"] for t in teams["teams"])
    zeros = pd.DataFrame({"Rank": range(1, len(names) + 1), "Squadra": names, "Punti": 0})
    zeros.to_csv(DATA / "totale.csv", index=False)
    zeros.to_csv(DATA / "mensile.csv", index=False)

    # Month counter back to the first column ("Gen. Feb.").
    with open(DATA / "state.json", encoding="utf-8") as f:
        state = json.load(f)
    state["month_idx"] = 1
    with open(DATA / "state.json", "w", encoding="utf-8") as f:
        json.dump(state, f, indent=4)

    # Pre-season points: per-rider CSV emptied, per-team points cleared.
    # Rosters and budgets stay as they are.
    pd.DataFrame(columns=["Rider", "CQ"]).to_csv(DATA / "cqranking_riders_preseason.csv", index=False)
    for team in teams["teams"]:
        team["preseason"] = {}
    with open(DATA / "teams.json", "w", encoding="utf-8") as f:
        json.dump(teams, f, indent=4, ensure_ascii=False)

    # Season CQ ranking: empty until the scraper finds new-season points.
    pd.DataFrame(columns=CQ_COLUMNS).to_csv(DATA / "cqranking_riders.csv", index=False)

    # "Classifica totale 2026" -> "Classifica totale 2027"
    page = ROOT / "classifica.qmd"
    text = page.read_text(encoding="utf-8")
    page.write_text(re.sub(r"(Classifica totale )\d{4}", rf"\g<1>{new_season}", text), encoding="utf-8")


if __name__ == "__main__":
    season = int(sys.argv[1]) if len(sys.argv) > 1 else date.today().year - 1
    print(f"Closing season {season}")
    archive(season)
    reset_points(season + 1)
    print(f"Season {season + 1} ready: points at zero, rosters and budgets kept.")
