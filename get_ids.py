import re
import time
import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}
VENUE_CODES = {"01", "02", "03", "04", "05", "06", "07", "08", "09", "10"}


def collect_2026_graded_ids():
    # netkeibaの重賞日程一覧（JRA重賞）
    urls = [
        "https://race.netkeiba.com/top/schedule.html?year=2026",
        "https://db.netkeiba.com/race/sum/01/2026/",
    ]
    found = []
    seen = set()

    # 2026年の主要G1・重賞の開催日リスト（検索用）
    # 開催日ごとのレース一覧（db.netkeiba.com/race/list/YYYYMMDD/）は静的HTMLで確実に全レースIDが取れる
    sample_dates = [
        "20260104", "20260111", "20260118", "20260125",
        "20260201", "20260208", "20260215", "20260222",
        "20260301", "20260308", "20260315", "20260322", "20260329",
        "20260405", "20260412", "20260419", "20260426",
        "20260503", "20260510", "20260517", "20260524", "20260531",
        "20260607", "20260614", "20260621", "20260628",
        "20260705", "20260712", "20260719", "20260726",
        "20260802", "20260809", "20260816", "20260823", "20260830",
        "20260906", "20260913", "20260920", "20260927",
        "20261004", "20261011", "20261018", "20261025",
        "20261101", "20261108", "20261115", "20261122", "20261129",
        "20261206", "20261213",
    ]

    for d in sample_dates:
        url = f"https://db.netkeiba.com/race/list/{d}/"
        print(f"確認中: {d}")
        time.sleep(1.2)
        try:
            res = requests.get(url, headers=HEADERS, timeout=15)
            res.encoding = res.apparent_encoding
            soup = BeautifulSoup(res.text, "lxml")
            for a in soup.select("a[href*='/race/']"):
                text = a.get_text(strip=True)
                href = a.get("href", "")
                m = re.search(r"/race/(2026\d{8})/", href)
                if m and m.group(1)[4:6] in VENUE_CODES:
                    # レース名に (GI) (GII) (GIII) (G1) (G2) (G3) が含まれるものだけ抽出
                    if re.search(r"\((?:G[123]|GIII|GII|GI)\)", text):
                        rid = m.group(1)
                        if rid not in seen:
                            seen.add(rid)
                            found.append((d, text, rid))
                            print(f"  発見: {d} {text} -> {rid}")
        except Exception as e:
            print(f"  スキップ ({d}): {e}")

    print("\n--- メモ帳・fetch_race.py コピペ用ID一覧 ---")
    print(" ".join(x[2] for x in found))


if __name__ == "__main__":
    collect_2026_graded_ids()