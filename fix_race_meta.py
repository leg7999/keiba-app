import re
import time
import unicodedata
from pathlib import Path
import pandas as pd
import requests
from bs4 import BeautifulSoup

CSV_PATH = Path("race_data.csv")
UPCOMING_PATH = Path("upcoming_entries.csv")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
}

BAD_VALUES = {"", "nan", "NaN", "None", "none", "null", "-"}


def normalize_text(s: str) -> str:
    if not s:
        return ""
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("\u3000", " ")
    return re.sub(r"\s+", " ", s).strip()


def fetch_html(url: str) -> BeautifulSoup:
    time.sleep(1.2)
    res = requests.get(url, headers=HEADERS, timeout=25)
    res.raise_for_status()
    # apparent_encoding 優先、ダメなら utf-8 / euc-jp で安全にデコード
    enc = res.apparent_encoding
    if not enc or enc.lower() in ("ascii", "iso-8859-1"):
        for cand in ("utf-8", "euc-jp", "cp932"):
            try:
                res.text.encode("latin1")
                html_str = res.content.decode(cand, errors="replace")
                return BeautifulSoup(html_str, "lxml")
            except Exception:
                continue
    res.encoding = enc or "utf-8"
    return BeautifulSoup(res.text, "lxml")


def extract_course_from_text(text: str) -> tuple[str, str]:
    """テキストから (芝ダート, 距離) を抽出する"""
    t = normalize_text(text)
    if not t:
        return "", ""

    # パターン1: 「芝 外1800m」「芝右1600m」「ダート左1400m」「ダ1200m」「障害芝3000m」など
    patterns = [
        r"(芝|ダート|ダ|障害)[^\d]{0,16}?(\d{3,4})\s*m(?:\b|[^a-zA-Z])",
        r"(?:コース|距離)\s*[:：]?\s*(芝|ダート|ダ|障害)[^\d]{0,12}?(\d{3,4})\s*m?",
    ]
    for pat in patterns:
        m = re.search(pat, t, flags=re.IGNORECASE)
        if m:
            raw_s = m.group(1)
            surf = "ダート" if raw_s == "ダ" else raw_s
            dist = m.group(2)
            if 600 <= int(dist) <= 5000:
                return surf, dist

    return "", ""


def parse_course_info(soup: BeautifulSoup) -> dict:
    """複数セレクタと全体テキストを組み合わせてコース情報を確実に抽出する"""
    selectors = [
        ".race_intro",
        ".racedata",
        ".data_intro",
        ".RaceData01",
        ".RaceData02",
        ".RaceMainColumn",
        "dl.racedata",
        "p.smalltxt",
    ]

    surf, dist = "", ""

    # 1. レース情報エリア単位で順番にチェック
    for sel in selectors:
        for el in soup.select(sel):
            txt = normalize_text(el.get_text(" ", strip=True))
            s, d = extract_course_from_text(txt)
            if not surf and s:
                surf = s
            if not dist and d:
                dist = d
            if surf and dist:
                break
        if surf and dist:
            break

    # 2. まだ取れなければページ全体のテキストから探索
    if not surf or not dist:
        full_txt = normalize_text(soup.get_text(" ", strip=True))
        s, d = extract_course_from_text(full_txt)
        if not surf and s:
            surf = s
        if not dist and d:
            dist = d

    combined_area = " ".join(
        normalize_text(el.get_text(" ", strip=True))
        for sel in selectors
        for el in soup.select(sel)
    ) or normalize_text(soup.get_text(" ", strip=True))

    turn = ""
    if re.search(r"右\s*(?:回り|外|内)?", combined_area):
        turn = "右"
    elif re.search(r"左\s*(?:回り|外|内)?", combined_area):
        turn = "左"
    elif "直線" in combined_area:
        turn = "直線"

    cond = ""
    m_cond = re.search(r"馬場(?:\s*状態)?\s*[:：]?\s*(稍重|不良|重|良)", combined_area)
    if m_cond:
        cond = m_cond.group(1)
    else:
        m_cond2 = re.search(r"\b(稍重|不良|重|良)\b", combined_area)
        if m_cond2:
            cond = m_cond2.group(1)

    return {"芝ダート": surf, "距離": dist, "回り": turn, "馬場状態": cond}


def is_missing(series: pd.Series) -> pd.Series:
    return series.fillna("").astype(str).str.strip().isin(BAD_VALUES)


def fix_csv(path: Path, is_upcoming: bool = False) -> None:
    if not path.exists():
        return

    df = pd.read_csv(path, dtype=str).fillna("")
    if "race_id" not in df.columns:
        print(f"{path.name}: race_id 列がないためスキップしました。")
        return

    for col in ["芝ダート", "距離", "回り", "馬場状態"]:
        if col not in df.columns:
            df[col] = ""

    target_rids = [
        rid for rid in df[is_missing(df["距離"])]["race_id"].str.strip().unique().tolist()
        if re.fullmatch(r"\d{12}", rid)
    ]

    print(f"=== {path.name}: 距離欠損レース = {len(target_rids)} 件 ===")
    if not target_rids:
        return

    still_missing = []
    for i, rid in enumerate(target_rids, start=1):
        urls = (
            [
                f"https://race.netkeiba.com/race/shutuba.html?race_id={rid}",
                f"https://db.netkeiba.com/race/{rid}/",
            ]
            if is_upcoming
            else [
                f"https://db.netkeiba.com/race/{rid}/",
                f"https://race.netkeiba.com/race/result.html?race_id={rid}",
            ]
        )

        meta = {"芝ダート": "", "距離": "", "回り": "", "馬場状態": ""}
        for u in urls:
            try:
                soup = fetch_html(u)
                meta = parse_course_info(soup)
                if meta["距離"]:
                    break
            except Exception as e:
                print(f"  [{i}/{len(target_rids)}] ({rid}) {u} 取得エラー: {e}")

        mask = df["race_id"].str.strip() == rid
        for col in ["芝ダート", "距離", "回り", "馬場状態"]:
            if meta[col]:
                df.loc[mask & is_missing(df[col]), col] = meta[col]

        if meta["距離"]:
            print(f"[{i}/{len(target_rids)}] OK {rid} -> {meta['芝ダート']} {meta['距離']}m ({meta['回り']} / {meta['馬場状態']})")
        else:
            print(f"[{i}/{len(target_rids)}] NG {rid} -> 距離を特定できませんでした")
            still_missing.append(rid)

        if i % 25 == 0:
            df.to_csv(path, index=False, encoding="utf-8")

    df.to_csv(path, index=False, encoding="utf-8")
    print(f"{path.name} の保存完了！")
    if still_missing:
        print(f"未解決の race_id ({len(still_missing)}件): {still_missing}")


if __name__ == "__main__":
    fix_csv(CSV_PATH, is_upcoming=False)
    fix_csv(UPCOMING_PATH, is_upcoming=True)
