import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import requests
from bs4 import BeautifulSoup

UPCOMING_PATH = Path("upcoming_entries.csv")
ODDS_HISTORY_PATH = Path("odds_history.json")
JST = ZoneInfo("Asia/Tokyo")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}


def load_odds_history() -> dict:
    if not ODDS_HISTORY_PATH.exists():
        return {}
    try:
        return json.loads(ODDS_HISTORY_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_odds_history(data: dict) -> None:
    ODDS_HISTORY_PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def fetch_win_odds(race_id: str) -> dict[str, float]:
    """単勝オッズを {馬番: オッズ} で取得する（予想オッズ・発売中オッズ対応＋デバッグ出力）"""
    odds_map: dict[str, float] = {}

    # 1. netkeiba オッズAPI（JRA用・通常用の両方を確認）
    api_urls = [
        f"https://race.netkeiba.com/api/api_get_jra_odds.html?race_id={race_id}&type=1&action=init",
        f"https://race.netkeiba.com/api/api_get_odds.html?race_id={race_id}&type=1&action=init",
        f"https://race.netkeiba.com/api/api_get_odds.html?race_id={race_id}&type=1",
    ]
    for api_url in api_urls:
        try:
            r = requests.get(api_url, headers=HEADERS, timeout=15)
            preview = r.text[:160].replace("\n", " ")
            print(f"[{race_id}] API {api_url.split('/')[-1].split('?')[0]} status={r.status_code} head={preview}")
            if r.status_code != 200:
                continue
            payload = r.json()
            data = payload.get("data") if isinstance(payload, dict) else None
            odds_block = data.get("odds") if isinstance(data, dict) else None
            tansho = odds_block.get("1") if isinstance(odds_block, dict) else None
            if isinstance(tansho, dict) and tansho:
                for uma_key, val in tansho.items():
                    uma_digits = re.sub(r"\D", "", str(uma_key))
                    raw_val = val[0] if isinstance(val, list) and val else val
                    m = re.search(r"\d+(?:\.\d+)?", str(raw_val))
                    if uma_digits and m:
                        odds_map[str(int(uma_digits))] = float(m.group(0))
                if odds_map:
                    print(f"[{race_id}] APIから {len(odds_map)}頭分を取得")
                    return odds_map
        except Exception as e:
            print(f"[{race_id}] API error: {e}")

    # 2. オッズ専用ページ（odds/index.html）
    odds_url = f"https://race.netkeiba.com/odds/index.html?race_id={race_id}&type=b1"
    try:
        r = requests.get(odds_url, headers=HEADERS, timeout=15)
        r.encoding = "EUC-JP"
        soup = BeautifulSoup(r.text, "html.parser")
        print(f"[{race_id}] oddsページ status={r.status_code} tr={len(soup.select('tr'))}")
        for tr in soup.select("tr"):
            uma_td = tr.select_one("td.Umaban, td[class*='Umaban']")
            odds_td = tr.select_one("td.Odds, span[id^='odds-1_']")
            if not uma_td or not odds_td:
                continue
            uma_digits = re.sub(r"\D", "", uma_td.get_text(strip=True))
            m = re.search(r"\d+(?:\.\d+)?", odds_td.get_text(" ", strip=True))
            if uma_digits and m:
                odds_map[str(int(uma_digits))] = float(m.group(0))
        if odds_map:
            print(f"[{race_id}] oddsページから {len(odds_map)}頭分を取得")
            return odds_map
    except Exception as e:
        print(f"[{race_id}] oddsページ error: {e}")

    # 3. 出馬表ページ（shutuba.html）のフォールバック＋1行目サンプル出力
    url = f"https://race.netkeiba.com/race/shutuba.html?race_id={race_id}"
    res = requests.get(url, headers=HEADERS, timeout=15)
    res.encoding = "EUC-JP"
    soup = BeautifulSoup(res.text, "html.parser")
    rows = soup.select("tr.HorseList")
    print(f"[{race_id}] shutuba status={res.status_code} rows={len(rows)}")
    if rows:
        sample_odds = rows[0].select("td.Popular, td.Odds, span[id*='odds']")
        print(f"[{race_id}] row0 odds tags={[t.get_text(' ', strip=True) for t in sample_odds]}")
    for tr in rows:
        uma_td = tr.select_one("td[class*='Umaban']")
        odds_el = (
            tr.select_one("span[id^='odds-1_']")
            or tr.select_one("td.Odds span")
            or tr.select_one("td.Odds")
        )
        if not uma_td or not odds_el:
            continue
        uma_digits = re.sub(r"\D", "", uma_td.get_text(strip=True))
        m = re.search(r"\d+(?:\.\d+)?", odds_el.get_text(" ", strip=True))
        if uma_digits and m:
            odds_map[str(int(uma_digits))] = float(m.group(0))
    return odds_map


    # 2. オッズ専用ページ（odds/index.html）
    odds_url = f"https://race.netkeiba.com/odds/index.html?race_id={race_id}&type=b1"
    try:
        r = requests.get(odds_url, headers=HEADERS, timeout=15)
        r.encoding = "EUC-JP"
        soup = BeautifulSoup(r.text, "html.parser")
        for tr in soup.select("tr"):
            uma_td = tr.select_one("td.Umaban, td[class*='Umaban']")
            odds_td = tr.select_one("td.Odds, span[id^='odds-1_']")
            if not uma_td or not odds_td:
                continue
            uma_digits = re.sub(r"\D", "", uma_td.get_text(strip=True))
            m = re.search(r"\d+(?:\.\d+)?", odds_td.get_text(" ", strip=True))
            if uma_digits and m:
                odds_map[str(int(uma_digits))] = float(m.group(0))
        if odds_map:
            print(f"[{race_id}] oddsページから {len(odds_map)}頭分を取得")
            return odds_map
    except Exception:
        pass

    # 3. 念のため出馬表ページ（shutuba.html）のフォールバック
    url = f"https://race.netkeiba.com/race/shutuba.html?race_id={race_id}"
    res = requests.get(url, headers=HEADERS, timeout=15)
    res.encoding = "EUC-JP"
    soup = BeautifulSoup(res.text, "html.parser")
    rows = soup.select("tr.HorseList")
    print(f"[{race_id}] shutuba status={res.status_code} rows={len(rows)}")
    for tr in rows:
        uma_td = tr.select_one("td[class*='Umaban']")
        odds_el = tr.select_one("span[id^='odds-1_']") or tr.select_one("td.Odds span") or tr.select_one("td.Odds")
        if not uma_td or not odds_el:
            continue
        uma_digits = re.sub(r"\D", "", uma_td.get_text(strip=True))
        m = re.search(r"\d+(?:\.\d+)?", odds_el.get_text(" ", strip=True))
        if uma_digits and m:
            odds_map[str(int(uma_digits))] = float(m.group(0))
    return odds_map




def main() -> None:
    if not UPCOMING_PATH.exists():
        print("upcoming_entries.csv が見つかりません。")
        return

    df = pd.read_csv(UPCOMING_PATH, dtype=str).fillna("")
    if df.empty or "race_id" not in df.columns:
        print("対象レースがありません。")
        return

    now_str = datetime.now(JST).strftime("%Y-%m-%d %H:%M")
    race_ids = sorted({str(r).strip() for r in df["race_id"] if str(r).strip()})
    history = load_odds_history()
    updated = False

    for rid in race_ids:
        try:
            odds = fetch_win_odds(rid)
        except Exception as e:
            print(f"[{rid}] オッズ取得失敗: {e}")
            continue

        if not odds:
            print(f"[{rid}] オッズがまだ取得できません。")
            continue

        rec = history.setdefault(rid, {"snapshots": []})
        snaps = rec.setdefault("snapshots", [])

        # 同じ時刻（分）の重複保存を防ぐ
        if snaps and snaps[-1].get("fetched_at") == now_str:
            snaps[-1]["odds"] = odds
        else:
            snaps.append({"fetched_at": now_str, "odds": odds})

        updated = True
        print(f"[{rid}] {len(odds)}頭分のオッズを保存しました（{now_str}）")

    if updated:
        save_odds_history(history)
    else:
        print("更新対象のデータはありませんでした。")


if __name__ == "__main__":
    main()
