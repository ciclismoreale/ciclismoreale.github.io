import os
import time
from datetime import date

from cq_scrape_common import scrape_cq_ranking

# ---------------- CONFIG ----------------
YEAR = date.today().year  # switches to the new season on 1 January
CURRENT = 0  # ranking at the beginning of the year
OUTPUT_CSV = "data/cqranking_riders.csv"
# ----------------------------------------

if __name__ == "__main__":
    t0 = time.time()
    df = scrape_cq_ranking(year=YEAR, current=CURRENT)
    # Early in January the new season has no points yet. Write the
    # header anyway so the page builders see an empty ranking (0 points).
    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8")
    print(f"Scraping complete. Saved {len(df)} riders in {time.time() - t0:.1f}s.")
