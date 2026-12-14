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


def inspect_race_first_horse(race_id: str = "202609050111"):
    time.sleep(1.0)
    r_res = requests.get(f"https://db.netkeiba.com/race/{race_id}/", headers=HEADERS, timeout=15)
    r_res.encoding = r_res.apparent_encoding
    r_soup = BeautifulSoup(r_res.text, "lxml")

    target_id = None
    target_name = ""
    for a in r_soup.select("a[href*='/horse/']"):
        m = re.search(r"/horse/([A-Za-z0-9]+)/", a.get("href", ""))
        if m:
            target_id = m.group(1)
            target_name = a.get_text(strip=True)
            break

    if not target_id:
        print("個別馬IDが見つかりませんでした")
        return

    ped_url = f"https://db.netkeiba.com/horse/ped/{target_id}/"
    print("確認対象:", target_name, "ID:", target_id, "URL:", ped_url)

    time.sleep(1.0)
    p_res = requests.get(ped_url, headers=HEADERS, timeout=15)
    p_res.encoding = p_res.apparent_encoding
    p_soup = BeautifulSoup(p_res.text, "lxml")

    tbl = p_soup.select_one("table.blood_table")
    print("blood_table あり？:", tbl is not None)
    if tbl:
        for i, tr in enumerate(tbl.select("tr")):
            cells = [td.get_text(" / ", strip=True) for td in tr.select("td")]
            if cells:
                print(f"  row[{i}]: {cells}")


if __name__ == "__main__":
    inspect_race_first_horse()
