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
    url = f"https://race.netkeiba.com/race/shutuba.html?race_id={race_id}"
    res = requests.get(url, headers=HEADERS, timeout=15)
    res.encoding = "EUC-JP"
    soup = BeautifulSoup(res.text, "html.parser")

    odds_map: dict[str, float] = {}
    rows = soup.select("tr.HorseList")
    print(f"[{race_id}] status={res.status_code} rows={len(rows)}")
    for tr in rows:
        uma_td = tr.select_one("td[class*='Umaban']")
        if not uma_td:
            continue
        uma_txt = re.sub(r"\D", "", uma_td.get_text(strip=True))
        if not uma_txt:
            continue
        odds_el = (
            tr.select_one("span[id^='odds-1_']")
            or tr.select_one("td.Odds span")
            or tr.select_one("td.Odds")
        )
        if not odds_el:
            continue
        m = re.search(r"\d+(?:\.\d+)?", odds_el.get_text(" ", strip=True))
        if m:
            odds_map[str(int(uma_txt))] = float(m.group(0))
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
