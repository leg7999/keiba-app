import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin
import pandas as pd
import requests
from bs4 import BeautifulSoup

CSV_PATH = Path("race_data.csv")
UPCOMING_PATH = Path("upcoming_entries.csv")
CACHE_PATH = Path("pedigree_cache.json")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}


def load_cache() -> dict:
    if CACHE_PATH.exists():
        try:
            return json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def save_cache(cache: dict) -> None:
    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")


def fetch_html(url: str) -> BeautifulSoup:
    time.sleep(1.1)
    res = requests.get(url, headers=HEADERS, timeout=20)
    res.raise_for_status()
    if res.apparent_encoding:
        res.encoding = res.apparent_encoding
    return BeautifulSoup(res.text, "lxml")


def extract_horse_name_from_cell(cell_text: str) -> str:
    # 例: "スワーヴリチャード / 2014 栗毛 / ..." -> "スワーヴリチャード"
    parts = [p.strip() for p in cell_text.split("/")]
    return parts[0] if parts else ""


def parse_pedigree_from_soup(soup: BeautifulSoup) -> tuple[str, str]:
    blood_table = soup.select_one("table.blood_table")
    if not blood_table:
        return "", ""
    rows = blood_table.select("tr")
    sire = ""
    bms = ""
    if len(rows) > 0:
        tds0 = rows[0].select("td")
        if tds0:
            sire = extract_horse_name_from_cell(tds0[0].get_text(" / ", strip=True))
    if len(rows) > 16:
        tds16 = rows[16].select("td")
        if tds16:
            bms = extract_horse_name_from_cell(tds16[0].get_text(" / ", strip=True))
    return sire, bms


def apply_cache_to_csvs(cache: dict) -> int:
    updated = 0
    for p in [CSV_PATH, UPCOMING_PATH]:
        if not p.exists():
            continue
        df = pd.read_csv(p, dtype=str).fillna("")
        if "馬名" not in df.columns:
            continue
        if "父" not in df.columns:
            df["父"] = ""
        if "母父" not in df.columns:
            df["母父"] = ""

        for idx, r in df.iterrows():
            name = r["馬名"].strip()
            info = cache.get(name)
            if info and (info.get("sire") or info.get("bms")):
                if not r["父"].strip() and info.get("sire"):
                    df.at[idx, "父"] = info["sire"]
                    updated += 1
                if not r["母父"].strip() and info.get("bms"):
                    df.at[idx, "母父"] = info["bms"]
        df.to_csv(p, index=False, encoding="utf-8")
    return updated


def main():
    if not CSV_PATH.exists():
        print("race_data.csv が見つかりません。")
        return

    df = pd.read_csv(CSV_PATH, dtype=str).fillna("")
    cache = load_cache()

    # すでにキャッシュに入っている分でCSVをまず埋める
    already_updated = apply_cache_to_csvs(cache)
    if already_updated:
        print(f"既存キャッシュから {already_updated} 箇所を反映しました。")

    missing_names = set(
        df[(df["父"].str.strip() == "") & (df["母父"].str.strip() == "")]["馬名"].str.strip()
    )
    missing_names.discard("")

    if not missing_names:
        print("すべての馬の父・母父が登録済みです！")
        return

    race_ids = []
    if "race_id" in df.columns:
        sub = df[df["馬名"].isin(missing_names)]["race_id"].str.strip()
        race_ids = [rid for rid in sub.unique().tolist() if re.fullmatch(r"\d{12}", rid)]

    if not race_ids:
        print("race_id がCSVに見つかりませんでした。")
        return

    print(f"未登録馬を含むレース：{len(race_ids)} レース（ここから馬ページURLを直接取得します）")
    limit_str = input("今回何レース分チェックしますか？（全部なら Enter / 試しに20レースなら 20）: ").strip()
    target_rids = race_ids[:int(limit_str)] if limit_str.isdigit() else race_ids

    horse_ped_urls: dict[str, str] = {}
    for i, rid in enumerate(target_rids, start=1):
        try:
            soup = fetch_html(f"https://db.netkeiba.com/race/{rid}/")
            for a in soup.select("a[href*='/horse/']"):
                m = re.search(r"/horse/([A-Za-z0-9]+)/", a.get("href", ""))
                if not m:
                    continue
                h_name = a.get_text(strip=True)
                h_id = m.group(1)
                if h_name in missing_names and h_name not in cache and h_name not in horse_ped_urls:
                    horse_ped_urls[h_name] = f"https://db.netkeiba.com/horse/ped/{h_id}/"
            print(f"[レース {i}/{len(target_rids)}] rid={rid} -> 累計 {len(horse_ped_urls)} 頭の血統URLを収集")
        except Exception as e:
            print(f"[レース {i}/{len(target_rids)}] スキップ ({rid}): {e}")

    print(f"\n{len(horse_ped_urls)} 頭の血統ページから父・母父を取得します...")
    for idx, (h_name, ped_url) in enumerate(horse_ped_urls.items(), start=1):
        try:
            p_soup = fetch_html(ped_url)
            sire, bms = parse_pedigree_from_soup(p_soup)
            cache[h_name] = {"sire": sire, "bms": bms}
            print(f"[{idx}/{len(horse_ped_urls)}] {h_name} -> 父: {sire or '不明'} / 母父: {bms or '不明'}")
        except Exception as e:
            print(f"[{idx}/{len(horse_ped_urls)}] スキップ ({h_name}): {e}")

        if idx % 20 == 0:
            save_cache(cache)
            apply_cache_to_csvs(cache)

    save_cache(cache)
    updated = apply_cache_to_csvs(cache)
    print(f"完了！CSVの {updated} 箇所に父・母父を反映しました。")


if __name__ == "__main__":
    main()
