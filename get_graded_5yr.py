import re
import time
from datetime import date, timedelta
from pathlib import Path
import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}
VENUE_CODES = {"01", "02", "03", "04", "05", "06", "07", "08", "09", "10"}
OUT_TXT = Path("graded_ids_5yr.txt")


def generate_kaisai_candidate_dates(years: list[int]) -> list[str]:
    """土日＋JRAが開催されやすい祝日・年末を生成する"""
    dates = set()
    for y in years:
        d = date(y, 1, 1)
        end = date(y, 12, 31)
        while d <= end:
            if d.weekday() in (5, 6):
                dates.add(d.strftime("%Y%m%d"))
            d += timedelta(days=1)

        extra_md = [
            (1, 5), (1, 6), (1, 8), (1, 12), (1, 13),
            (2, 11), (2, 12), (2, 23), (2, 24),
            (3, 20), (3, 21),
            (4, 29),
            (5, 3), (5, 4), (5, 5), (5, 6),
            (7, 15), (7, 20), (7, 21),
            (8, 11), (8, 12),
            (9, 15), (9, 16), (9, 21), (9, 22), (9, 23),
            (10, 12), (10, 13), (10, 14),
            (11, 3), (11, 4), (11, 23), (11, 24),
            (12, 28),
        ]
        for m, day in extra_md:
            try:
                dates.add(date(y, m, day).strftime("%Y%m%d"))
            except ValueError:
                pass

    return sorted(dates)


def collect_graded_ids(years: list[int]):
    target_dates = generate_kaisai_candidate_dates(years)
    found = []
    seen = set()

    print(f"{years[0]}年〜{years[-1]}年のJRA全重賞（G1/G2/G3）IDを検索します（チェック日数: {len(target_dates)}日）...")

    for d in target_dates:
        url = f"https://db.netkeiba.com/race/list/{d}/"
        time.sleep(0.8)
        try:
            res = requests.get(url, headers=HEADERS, timeout=15)
            if res.status_code != 200:
                continue
            res.encoding = res.apparent_encoding
            soup = BeautifulSoup(res.text, "lxml")

            for a in soup.select("a[href*='/race/']"):
                text = a.get_text(strip=True)
                href = a.get("href", "")
                m = re.search(r"/race/(\d{12})/", href)
                if m and m.group(1)[:4] in {str(y) for y in years} and m.group(1)[4:6] in VENUE_CODES:
                    if re.search(r"\((?:G[123]|GIII|GII|GI)\)", text):
                        rid = m.group(1)
                        if rid not in seen:
                            seen.add(rid)
                            found.append((d, text, rid))
                            print(f"  発見: {d} | {text} -> {rid}")
        except Exception as e:
            print(f"  スキップ ({d}): {e}")

    id_line = " ".join(x[2] for x in found)
    OUT_TXT.write_text(id_line + "\n", encoding="utf-8")

    print(f"\n完了！合計 {len(found)} 件の重賞IDを取得しました。")
    print(f"ID一覧は {OUT_TXT} にも保存しました。")


if __name__ == "__main__":
    collect_graded_ids([2022, 2023, 2024, 2025, 2026])