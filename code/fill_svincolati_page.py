"""
Build c_svincolati.md: the best free agents (riders not on any fanta
team) in the current CQ ranking, plus the best U23 riders.

U23 is decided by year of birth (UCI rule: a rider is U23 for the whole
season in which they turn 19 to 22), since the CQ ranking tables don't
say whether a team is continental or development.
"""

import json
from datetime import date

import pandas as pd

CURRENT_CSV = "data/current_cqranking_riders.csv"
SEASON_CSV = "data/cqranking_riders.csv"
TEAMS_JSON = "data/teams.json"
OUTPUT_FILE = "c_svincolati.md"

U23_SEASON = date.today().year  # season the U23 age is computed for
N_FREE = 50
N_U23 = 50


def compute_base_asta(rank):
    # Same scale as fill_current_ranking_page.py
    if rank <= 10:
        return 1_000_000
    if rank <= 20:
        return 750_000
    if rank <= 40:
        return 500_000
    if rank <= 60:
        return 250_000
    if rank <= 80:
        return 100_000
    if rank <= 100:
        return 50_000
    return 30_000


def money(v):
    return f"{v:,}".replace(",", " ")


def load():
    df = pd.read_csv(CURRENT_CSV)
    df["Rider"] = df["Rider"].astype(str).str.strip()
    df["CQ"] = pd.to_numeric(df["CQ"], errors="coerce").fillna(0).astype(int)
    df["Rank"] = pd.to_numeric(df["Rank"], errors="coerce").astype(int)

    season = pd.read_csv(SEASON_CSV)
    season["Rider"] = season["Rider"].astype(str).str.strip()
    season_pts = (
        pd.to_numeric(season["CQ"], errors="coerce").fillna(0).astype(int)
    )
    season_map = dict(zip(season["Rider"].str.upper(), season_pts))
    df["CQ season"] = df["Rider"].str.upper().map(season_map).fillna(0).astype(int)

    with open(TEAMS_JSON, encoding="utf-8") as f:
        teams = json.load(f)["teams"]
    owner = {r.upper(): t["name"] for t in teams for r in t["riders"]}
    df["Fantasquadra"] = df["Rider"].str.upper().map(owner).fillna("-")

    birth = pd.to_datetime(df["Date of birth"], format="%d/%m/%Y", errors="coerce")
    df["Age"] = U23_SEASON - birth.dt.year  # age reached during the season
    df["Base"] = df["Rank"].apply(compute_base_asta)
    return df


def table(rows, show_owner):
    headers = ["#", "", "Corridore", "Età", "Squadra", "CQ attuale",
               f"CQ {date.today().year}", "Base d'asta"]
    if show_owner:
        headers.insert(5, "Fantasquadra")
    out = ['<div class="table-responsive">',
           '<table class="table table-striped table-hover table-sm team-roster">',
           "<thead><tr>" + "".join(
               f'<th class="text-center">{h}</th>' if i != 2 else f"<th>{h}</th>"
               for i, h in enumerate(headers)) + "</tr></thead><tbody>"]
    for _, r in rows.iterrows():
        flag = (f'<img class="flag" src="{r["Country Flag"]}" width="20">'
                if pd.notna(r["Country Flag"]) else "")
        age = "" if pd.isna(r["Age"]) else int(r["Age"])
        team = r["Team"] if pd.notna(r["Team"]) else ""
        cells = [r["Rank"], flag, r["Rider"], age, team, r["CQ"],
                 r["CQ season"], money(r["Base"])]
        if show_owner:
            cells.insert(5, r["Fantasquadra"])
        out.append("<tr>" + "".join(
            f'<td class="text-center">{c}</td>' if i != 2 else f"<td>{c}</td>"
            for i, c in enumerate(cells)) + "</tr>")
    out.append("</tbody></table></div>\n")
    return "\n".join(out)


def main():
    df = load()
    free = df[df["Fantasquadra"] == "-"].head(N_FREE)
    u23 = df[df["Age"] <= 22].head(N_U23)

    born_from = U23_SEASON - 22
    parts = [
        f"### Migliori svincolati\n",
        f"I {N_FREE} corridori meglio piazzati nel CQ ranking attuale che non "
        "appartengono a nessuna fantasquadra. *#* è la posizione nel CQ ranking "
        "attuale, da cui dipende la base d'asta.\n",
        table(free, show_owner=False),
        f"### Migliori U23\n",
        f"I {N_U23} migliori corridori nati nel {born_from} o dopo "
        f"(U23 nella stagione {U23_SEASON}), svincolati e non.\n",
        table(u23, show_owner=True),
    ]
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(parts))


if __name__ == "__main__":
    main()
