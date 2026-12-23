from datetime import datetime
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin
from zoneinfo import ZoneInfo
import pandas as pd
import requests
from bs4 import BeautifulSoup

CSV_PATH = Path("race_data.csv")
UPCOMING_PATH = Path("upcoming_entries.csv")
PAYOUTS_PATH = Path("payouts.json")
PEDIGREE_CACHE_PATH = Path("pedigree_cache.json")
JST = ZoneInfo("Asia/Tokyo")

COLUMNS = [
    "race_id", "開催日", "競馬場", "レース名", "グレード", "芝ダート", "距離", "回り", "馬場状態",
    "着順", "枠番", "馬番", "馬名", "性齢", "斤量", "騎手名", "タイム", "上がり3F",
    "通過順位", "単勝オッズ", "人気", "調教師", "父", "母父"
]

UPCOMING_COLUMNS = [
    "race_id", "開催日", "競馬場", "レース名", "グレード", "芝ダート", "距離", "回り",
    "枠番", "馬番", "馬名", "性齢", "斤量", "騎手名", "調教師", "父", "母父"
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
    "Referer": "https://race.netkeiba.com/",
}

VENUE_MAP = {
    "01": "札幌", "02": "函館", "03": "福島", "04": "新潟", "05": "東京",
    "06": "中山", "07": "中京", "08": "京都", "09": "阪神", "10": "小倉"
}


def filter_active_upcoming_df(up_df: pd.DataFrame) -> pd.DataFrame:
    """開催日が今日（JST）より前のレースを除外する"""
    if up_df.empty or "開催日" not in up_df.columns:
        return up_df
    today_str = datetime.now(JST).strftime("%Y-%m-%d")
    dates = up_df["開催日"].astype(str).str.strip()
    is_dated = dates.str.match(r"^\d{4}-\d{2}-\d{2}$")
    keep_mask = (~is_dated) | (dates >= today_str)
    return up_df[keep_mask].copy()


def extract_race_id(url_or_id: str) -> str:
    s = url_or_id.strip()
    m = re.search(r"(\d{12})", s)
    if not m:
        raise ValueError("12桁のレースID（例: 202609050111）またはURLを入力してください。")
    return m.group(1)


def fetch_html(url: str, params: dict | None = None) -> BeautifulSoup:
    time.sleep(1.3)
    res = requests.get(url, params=params, headers=HEADERS, timeout=20)
    res.raise_for_status()
    if res.apparent_encoding:
        res.encoding = res.apparent_encoding
    return BeautifulSoup(res.text, "lxml")


def load_pedigree_json() -> dict[str, dict[str, str]]:
    if not PEDIGREE_CACHE_PATH.exists():
        return {}
    try:
        data = json.loads(PEDIGREE_CACHE_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_pedigree_json(cache: dict[str, tuple[str, str]]) -> None:
    store = load_pedigree_json()
    for name, pair in cache.items():
        if not name:
            continue
        sire, bms = pair if isinstance(pair, (list, tuple)) and len(pair) == 2 else ("", "")
        prev = store.get(name, {}) if isinstance(store.get(name), dict) else {}
        merged_sire = (str(sire).strip() or str(prev.get("父", "")).strip())
        merged_bms = (str(bms).strip() or str(prev.get("母父", "")).strip())
        if merged_sire or merged_bms:
            store[name] = {"父": merged_sire, "母父": merged_bms}
    PEDIGREE_CACHE_PATH.write_text(
        json.dumps(store, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def load_pedigree_cache() -> dict[str, tuple[str, str]]:
    cache: dict[str, tuple[str, str]] = {}

    # 1. pedigree_cache.json から読み込み
    for name, rec in load_pedigree_json().items():
        if not name or not isinstance(rec, dict):
            continue
        sire = str(rec.get("父", "")).strip()
        bms = str(rec.get("母父", "")).strip()
        if sire or bms:
            cache[name] = (sire, bms)

    # 2. CSV から補完マージ
    for path in [CSV_PATH, UPCOMING_PATH]:
        if not path.exists():
            continue
        df = pd.read_csv(path, dtype=str).fillna("")
        if not {"馬名", "父", "母父"}.issubset(df.columns):
            continue
        for _, r in df.iterrows():
            name = r["馬名"].strip()
            sire = r["父"].strip()
            bms = r["母父"].strip()
            if not name:
                continue
            prev_sire, prev_bms = cache.get(name, ("", ""))
            merged_sire = sire or prev_sire
            merged_bms = bms or prev_bms
            if merged_sire or merged_bms:
                cache[name] = (merged_sire, merged_bms)

    return cache


def backfill_pedigree_to_csv(cache: dict[str, tuple[str, str]]) -> None:
    if not cache:
        return
    for path in [CSV_PATH, UPCOMING_PATH]:
        if not path.exists():
            continue
        df = pd.read_csv(path, dtype=str).fillna("")
        if not {"馬名", "父", "母父"}.issubset(df.columns) or df.empty:
            continue
        changed = False
        for idx, r in df.iterrows():
            name = r["馬名"].strip()
            if name not in cache:
                continue
            c_sire, c_bms = cache[name]
            if not r["父"].strip() and c_sire:
                df.at[idx, "父"] = c_sire
                changed = True
            if not r["母父"].strip() and c_bms:
                df.at[idx, "母父"] = c_bms
                changed = True
        if changed:
            df.to_csv(path, index=False, encoding="utf-8")


def _clean_pedigree_name(text: str) -> str:
    cleaned = re.sub(r"[（(].*?[）)]", "", text or "").strip()
    parts = cleaned.split()
    return parts[0] if parts else ""


def fetch_pedigree(horse_url: str) -> tuple[str, str]:
    m = re.search(r"(\d+)", horse_url or "")
    horse_id = m.group(1) if m else ""

    urls_to_try = [horse_url]
    if horse_id:
        urls_to_try.extend([
            f"https://db.netkeiba.com/horse/{horse_id}/",
            f"https://db.sp.netkeiba.com/horse/{horse_id}/",
        ])

    soup = None
    for u in dict.fromkeys(x for x in urls_to_try if x):
        try:
            soup = fetch_html(u)
            if soup and soup.select_one("table.blood_table"):
                break
            print(f"  血統テーブル未検出 ({u})")
        except Exception as e:
            print(f"  血統取得失敗 ({u}): {e}")
            soup = None

    if not soup:
        return "", ""

    blood_table = soup.select_one("table.blood_table")
    if not blood_table:
        return "", ""

    rows = blood_table.select("tr")
    sire = ""
    bms = ""

    if rows:
        first_td = rows[0].select_one("td")
        if first_td:
            sire = _clean_pedigree_name(first_td.get_text(" ", strip=True))

    candidate_indices = [16, 15, 17, 14, 18]
    for idx in candidate_indices:
        if idx < len(rows):
            tds = rows[idx].select("td")
            for td in tds:
                txt = _clean_pedigree_name(td.get_text(" ", strip=True))
                rowspan = td.get("rowspan")
                if rowspan and str(rowspan).isdigit() and int(rowspan) >= 4 and txt and txt != sire:
                    bms = txt
                    break
            if bms:
                break

    if not bms and len(rows) > 16:
        tds = rows[16].select("td")
        if len(tds) >= 2:
            bms = _clean_pedigree_name(tds[1].get_text(" ", strip=True))

    return sire, bms


def parse_race_meta(soup: BeautifulSoup, race_id: str) -> dict:
    meta = {
        "race_id": race_id,
        "開催日": "",
        "競馬場": VENUE_MAP.get(race_id[4:6], ""),
        "レース名": "",
        "グレード": "",
        "芝ダート": "",
        "距離": "",
        "回り": "",
        "馬場状態": "",
    }

    title_el = (
        soup.select_one(".race_name h1")
        or soup.select_one("div.mainrace_data h1")
        or soup.select_one(".RaceName")
        or soup.select_one("h1")
    )
    if title_el:
        raw_title = title_el.get_text(" ", strip=True)
        meta["レース名"] = raw_title
        for g in ["G1", "G2", "G3", "GI", "GII", "GIII", "(L)", "OP"]:
            if g in raw_title:
                meta["グレード"] = g
                break

    info_text = ""
    for sel in [".race_intro", ".racedata", ".data_intro", ".RaceData01", ".RaceData02", "p.smalltxt"]:
        el = soup.select_one(sel)
        if el:
            info_text += " " + el.get_text(" ", strip=True)

    m_course = re.search(r"(芝|ダート|障害)\s*(?:右|左|直線)?\s*(\d{3,4})m", info_text)
    if m_course:
        meta["芝ダート"] = m_course.group(1)
        meta["距離"] = m_course.group(2)

    if "右" in info_text:
        meta["回り"] = "右"
    elif "左" in info_text:
        meta["回り"] = "左"
    elif "直線" in info_text:
        meta["回り"] = "直線"

    m_cond = re.search(r"馬場\s*[:：]\s*(良|稍重|重|不良)", info_text)
    if not m_cond:
        m_cond = re.search(r"(良|稍重|重|不良)", info_text)
    if m_cond:
        meta["馬場状態"] = m_cond.group(1)

    m_date = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日", info_text)
    if m_date:
        y, m, d = m_date.groups()
        meta["開催日"] = f"{int(y):04d}-{int(m):02d}-{int(d):02d}"
    else:
        m_date2 = re.search(r"(\d{4})/(\d{1,2})/(\d{1,2})", info_text)
        if m_date2:
            y, m, d = m_date2.groups()
            meta["開催日"] = f"{int(y):04d}-{int(m):02d}-{int(d):02d}"

    return meta


def parse_payouts(soup: BeautifulSoup) -> dict:
    """レース結果ページから全券種の払戻金を抽出する"""
    payouts = {}
    for tbl in soup.select("table.pay_table_01"):
        for tr in tbl.select("tr"):
            th = tr.select_one("th")
            tds = tr.select("td")
            if not th or len(tds) < 2:
                continue
            bet_type = th.get_text(strip=True)
            combos = [x.strip() for x in tds[0].stripped_strings if x.strip()]
            pays_raw = [x.strip() for x in tds[1].stripped_strings if x.strip()]
            items = []
            for c, p in zip(combos, pays_raw):
                p_num = int(re.sub(r"\D", "", p) or "0")
                nums = [int(n) for n in re.findall(r"\d+", c)]
                if nums and p_num > 0:
                    items.append({"nums": nums, "payout": p_num, "raw": c})
            if items:
                payouts[bet_type] = items
    return payouts


def save_payouts(race_id: str, meta: dict, payouts: dict) -> None:
    if not payouts:
        return
    store = {}
    if PAYOUTS_PATH.exists():
        try:
            store = json.loads(PAYOUTS_PATH.read_text(encoding="utf-8"))
        except Exception:
            store = {}
    store[race_id] = {
        "race_id": race_id,
        "開催日": meta.get("開催日", ""),
        "競馬場": meta.get("競馬場", ""),
        "レース名": meta.get("レース名", ""),
        "payouts": payouts,
    }
    PAYOUTS_PATH.write_text(json.dumps(store, ensure_ascii=False, indent=2), encoding="utf-8")


def parse_results(
    soup: BeautifulSoup,
    meta: dict,
    base_url: str,
    pedigree_cache: dict,
    fetch_pedigree_flag: bool = True,
) -> list[dict]:
    table = (
        soup.select_one("table.race_table_01")
        or soup.select_one("table.race_table_old")
        or soup.select_one("table.nk_tb_common")
    )
    if not table:
        for tbl in soup.select("table"):
            ths = [th.get_text(strip=True) for th in tbl.select("tr th")]
            if "着順" in ths and "馬名" in ths:
                table = tbl
                break

    if not table:
        raise RuntimeError("レース結果テーブルが見つかりませんでした。")

    headers = [th.get_text(strip=True) for th in table.select("tr th")]
    rows = []

    for tr in table.select("tr")[1:]:
        td_els = tr.select("td")
        tds = [td.get_text(" ", strip=True) for td in td_els]
        if len(tds) < 10:
            continue

        def get_by_header(*names):
            for name in names:
                if name in headers:
                    idx = headers.index(name)
                    if idx < len(tds):
                        return tds[idx]
            return ""

        horse_name = get_by_header("馬名")
        if not horse_name:
            continue

        sire, bms = pedigree_cache.get(horse_name, ("", ""))
        if fetch_pedigree_flag and (not sire or not bms) and "馬名" in headers:
            horse_idx = headers.index("馬名")
            link = td_els[horse_idx].select_one("a[href*='/horse/']")
            if link and link.get("href"):
                horse_url = urljoin(base_url, link["href"])
                print(f"  血統取得中: {horse_name}")
                new_sire, new_bms = fetch_pedigree(horse_url)
                sire = new_sire or sire
                bms = new_bms or bms
                pedigree_cache[horse_name] = (sire, bms)

        row = {
            **meta,
            "着順": get_by_header("着順"),
            "枠番": get_by_header("枠番", "枠"),
            "馬番": get_by_header("馬番", "馬"),
            "馬名": horse_name,
            "性齢": get_by_header("性齢"),
            "斤量": get_by_header("斤量"),
            "騎手名": get_by_header("騎手"),
            "タイム": get_by_header("タイム"),
            "上がり3F": get_by_header("上り", "上がり3F"),
            "通過順位": get_by_header("通過"),
            "単勝オッズ": get_by_header("単勝"),
            "人気": get_by_header("人気"),
            "調教師": get_by_header("調教師"),
            "父": sire,
            "母父": bms,
        }
        rows.append(row)

    return rows


def append_to_csv(new_rows: list[dict]) -> int:
    if not new_rows:
        return 0

    new_df = pd.DataFrame(new_rows)
    for col in COLUMNS:
        if col not in new_df.columns:
            new_df[col] = ""
    new_df = new_df[COLUMNS]

    if CSV_PATH.exists():
        old_df = pd.read_csv(CSV_PATH, dtype=str)
        for col in COLUMNS:
            if col not in old_df.columns:
                old_df[col] = ""
        combined = pd.concat([old_df, new_df], ignore_index=True)
        combined = combined.drop_duplicates(subset=["開催日", "レース名", "馬番"], keep="last")
        added_count = max(len(combined) - len(old_df), 0)
    else:
        combined = new_df
        added_count = len(new_df)

    combined.to_csv(CSV_PATH, index=False, encoding="utf-8")
    return added_count


def fetch_and_save(
    url_or_id: str,
    fetch_pedigree_flag: bool = True,
    pedigree_cache: dict | None = None,
) -> int:
    race_id = extract_race_id(url_or_id)
    if pedigree_cache is None:
        pedigree_cache = load_pedigree_cache()

    urls_to_try = [
        f"https://db.netkeiba.com/race/{race_id}/",
        f"https://race.netkeiba.com/race/result.html?race_id={race_id}",
    ]

    soup = None
    used_url = ""
    last_err = None
    for url in urls_to_try:
        try:
            print(f"結果取得中: {url}")
            soup = fetch_html(url)
            used_url = url
            break
        except Exception as e:
            print(f"取得失敗 ({url}): {e}")
            last_err = e

    if soup is None:
        raise RuntimeError(f"すべてのURLから結果取得に失敗しました: {last_err}")

    meta = parse_race_meta(soup, race_id)
    payouts = parse_payouts(soup)
    save_payouts(race_id, meta, payouts)
    rows = parse_results(
        soup, meta, used_url, pedigree_cache, fetch_pedigree_flag=fetch_pedigree_flag
    )
    added = append_to_csv(rows)
    save_pedigree_json(pedigree_cache)
    backfill_pedigree_to_csv(pedigree_cache)
    print(
        f"完了: {meta.get('レース名') or race_id}（{len(rows)}頭 / 払戻{len(payouts)}券種 / {added}件新規）"
    )
    return added


def extract_kinryo_from_row(
    tr,
    row_text_items: list[str],
    waku: str,
    umaban: str,
    horse_name: str = "",
    past_kinryo_map: dict[str, str] | None = None,
) -> str:
    """出馬表の1行から斤量を抽出する（td[5] 優先＋フォールバック）"""
    excluded = {int(x) for x in (waku, umaban) if x.isdigit()}

    def _parse_kinryo_text(raw: str, allow_int_if_not_excluded: bool = False) -> str:
        s = str(raw or "").strip()
        if not s or s == "-":
            return ""
        m = re.search(r"\d{2}(?:\.\d)?", s)
        if not m:
            return ""
        token = m.group(0)
        val = float(token)
        if not (45.0 <= val <= 65.0):
            return ""
        if "." not in token and (not allow_int_if_not_excluded or int(val) in excluded):
            return ""
        return f"{val:.1f}"

    kinryo_el = tr.select_one("td.Kinryo, td[class*='Kinryo']")
    if kinryo_el:
        parsed = _parse_kinryo_text(kinryo_el.get_text(" ", strip=True), allow_int_if_not_excluded=True)
        if parsed:
            return parsed

    td_els = tr.select("td")
    if len(td_els) >= 6:
        parsed = _parse_kinryo_text(td_els[5].get_text(" ", strip=True), allow_int_if_not_excluded=True)
        if parsed:
            return parsed

    for txt in row_text_items:
        s = txt.strip()
        if re.fullmatch(r"\d{2}\.\d", s):
            parsed = _parse_kinryo_text(s, allow_int_if_not_excluded=False)
            if parsed:
                return parsed

    if past_kinryo_map and horse_name in past_kinryo_map:
        return past_kinryo_map[horse_name]

    return ""


def fetch_upcoming_entries(url_or_id: str, fetch_pedigree_flag: bool = False) -> int:
    race_id = extract_race_id(url_or_id)
    url = f"https://race.netkeiba.com/race/shutuba.html?race_id={race_id}"
    print(f"出馬表取得中: {url}")
    pedigree_cache = load_pedigree_cache()
    soup = fetch_html(url)
    meta = parse_race_meta(soup, race_id)

    table = soup.select_one("table.Shutuba_Table") or soup.select_one("table.race_table_01")
    if not table:
        raise RuntimeError("出馬表テーブルが見つかりませんでした。枠順発表後か確認してください。")

    entries = []
    for tr in table.select("tr.HorseList"):
        td_els = tr.select("td")
        if len(td_els) < 6:
            continue

        waku_el = tr.select_one("td[class*='Waku']") or td_els[0]
        umaban_el = tr.select_one("td[class*='Umaban']") or td_els[1]
        waku = re.sub(r"\D", "", waku_el.get_text(strip=True))
        umaban = re.sub(r"\D", "", umaban_el.get_text(strip=True))

        horse_link = tr.select_one("a[href*='/horse/']")
        horse_name = horse_link.get_text(strip=True) if horse_link else ""
        if not horse_name:
            continue

        row_text_items = [td.get_text(" ", strip=True) for td in td_els]
        sex_age = ""
        for txt in row_text_items:
            m_sa = re.search(r"(牡|牝|セ)\d+", txt)
            if m_sa:
                sex_age = m_sa.group(0)
                break

        jockey_link = tr.select_one("a[href*='/jockey/']")
        jockey_name = jockey_link.get_text(strip=True) if jockey_link else ""

        trainer_link = tr.select_one("a[href*='/trainer/']")
        trainer_name = trainer_link.get_text(strip=True) if trainer_link else ""

        kinryo = extract_kinryo_from_row(tr, row_text_items, waku, umaban)

        sire, bms = pedigree_cache.get(horse_name, ("", ""))
        if fetch_pedigree_flag and (not sire or not bms) and horse_link and horse_link.get("href"):
            horse_url = urljoin(url, horse_link["href"])
            print(f"  血統取得中: {horse_name}")
            new_sire, new_bms = fetch_pedigree(horse_url)
            sire = new_sire or sire
            bms = new_bms or bms
            pedigree_cache[horse_name] = (sire, bms)

        entries.append({
            "race_id": race_id,
            "開催日": meta.get("開催日", ""),
            "競馬場": meta.get("競馬場", ""),
            "レース名": meta.get("レース名", ""),
            "グレード": meta.get("グレード", ""),
            "芝ダート": meta.get("芝ダート", ""),
            "距離": meta.get("距離", ""),
            "回り": meta.get("回り", ""),
            "枠番": waku,
            "馬番": umaban,
            "馬名": horse_name,
            "性齢": sex_age,
            "斤量": kinryo,
            "騎手名": jockey_name,
            "調教師": trainer_name,
            "父": sire,
            "母父": bms,
        })

    if not entries:
        raise RuntimeError("出走馬データを抽出できませんでした。")

    new_df = pd.DataFrame(entries)[UPCOMING_COLUMNS]
    if UPCOMING_PATH.exists():
        old_df = pd.read_csv(UPCOMING_PATH, dtype=str)
        combined = pd.concat([old_df, new_df], ignore_index=True)
        combined = combined.drop_duplicates(subset=["race_id", "馬番"], keep="last")
    else:
        combined = new_df

    combined = filter_active_upcoming_df(combined)
    combined.to_csv(UPCOMING_PATH, index=False, encoding="utf-8")
    save_pedigree_json(pedigree_cache)
    backfill_pedigree_to_csv(pedigree_cache)
    print(f"完了: {meta.get('レース名') or race_id} の出馬表 {len(entries)}頭を保存しました。")
    return len(entries)


def fetch_kawada_upcoming(fetch_pedigree_flag: bool = False) -> None:
    """川田将雅騎手（jockey_id=01088）の今週の騎乗予定レース出馬表を一括取得"""
    jockey_url = "https://race.netkeiba.com/jockey/schedule.html?id=01088"
    print(f"川田将雅騎手の騎乗予定を確認中: {jockey_url}")
    soup = fetch_html(jockey_url)
    race_ids = []
    seen = set()
    for a in soup.select("a[href*='race_id=']"):
        m = re.search(r"race_id=(\d{12})", a.get("href", ""))
        if m and m.group(1) not in seen:
            seen.add(m.group(1))
            race_ids.append(m.group(1))

    if not race_ids:
        print("現在公開されている騎乗予定レースが見つかりませんでした（木曜夕方〜金曜の枠順発表後に再実行してください）。")
        return

    print(f"川田騎手の騎乗予定レースを {len(race_ids)} 件検出しました。出馬表を取り込みます...")
    for rid in race_ids:
        try:
            fetch_upcoming_entries(rid, fetch_pedigree_flag=fetch_pedigree_flag)
        except Exception as e:
            print(f"スキップ（{rid}）: {e}")
def fill_missing_pedigrees_online(max_horses: int = 20) -> None:
    """CSV内で父/母父が空欄の馬を抽出し、netkeibaから再取得してキャッシュとCSVへ蓄積する"""
    cache = load_pedigree_cache()
    backfill_pedigree_to_csv(cache)

    # race_data.csv / upcoming_entries.csv から血統欠損のある (race_id, 馬名) を収集
    missing_by_race: dict[str, set[str]] = {}
    for path in [CSV_PATH, UPCOMING_PATH]:
        if not path.exists():
            continue
        df = pd.read_csv(path, dtype=str).fillna("")
        if not {"race_id", "馬名", "父", "母父"}.issubset(df.columns):
            continue
        for _, r in df.iterrows():
            rid = r["race_id"].strip()
            name = r["馬名"].strip()
            sire = r["父"].strip()
            bms = r["母父"].strip()
            c_sire, c_bms = cache.get(name, ("", ""))
            eff_sire = sire or c_sire
            eff_bms = bms or c_bms
            if rid and name and (not eff_sire or not eff_bms):
                missing_by_race.setdefault(rid, set()).add(name)

    if not missing_by_race:
        print("欠損している血統データはありません。")
        save_pedigree_json(cache)
        return

    fetched_count = 0
    for rid, target_names in missing_by_race.items():
        if fetched_count >= max_horses:
            break
        urls = [
            f"https://db.netkeiba.com/race/{rid}/",
            f"https://race.netkeiba.com/race/result.html?race_id={rid}",
            f"https://race.netkeiba.com/race/shutuba.html?race_id={rid}",
        ]
        horse_links: dict[str, str] = {}
        for u in urls:
            try:
                soup = fetch_html(u)
                for a in soup.select("a[href*='/horse/']"):
                    nm = a.get_text(strip=True)
                    href = a.get("href", "")
                    if nm in target_names and href and nm not in horse_links:
                        horse_links[nm] = urljoin(u, href)
                if horse_links:
                    break
            except Exception as e:
                print(f"  レースページ取得スキップ ({u}): {e}")

        for name in sorted(target_names):
            if fetched_count >= max_horses:
                break
            h_url = horse_links.get(name)
            if not h_url:
                continue
            print(f"  血統再取得中 ({fetched_count + 1}/{max_horses}): {name}")
            prev_s, prev_b = cache.get(name, ("", ""))
            new_s, new_b = fetch_pedigree(h_url)
            sire = new_s or prev_s
            bms = new_b or prev_b
            if sire or bms:
                cache[name] = (sire, bms)
            fetched_count += 1

    save_pedigree_json(cache)
    backfill_pedigree_to_csv(cache)
    print(f"血統再取得・反映完了（今回試行: {fetched_count}頭）")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args:
        cli_mode = args[0].strip()
        flags = {a for a in args[1:] if a.startswith("--")}
        targets = [a for a in args[1:] if not a.startswith("--")]

        if cli_mode == "backfill":
            fill_missing_pedigrees_online(max_horses=20)
            cache = load_pedigree_cache()
            backfill_pedigree_to_csv(cache)
            save_pedigree_json(cache)
            print("血統キャッシュの反映が完了しました。")
        elif cli_mode in ("kawada", "3"):
            fetch_kawada_upcoming(fetch_pedigree_flag=("--pedigree" in flags))
        elif cli_mode in ("entries", "2"):
            ped_flag = "--pedigree" in flags
            for t in targets:
                fetch_upcoming_entries(t, fetch_pedigree_flag=ped_flag)
        elif cli_mode in ("results", "1"):
            ped_flag = "--no-pedigree" not in flags
            for t in targets:
                fetch_and_save(t, fetch_pedigree_flag=ped_flag)
        else:
            print(f"不明なモードです: {cli_mode}")
            sys.exit(1)
        sys.exit(0)

    mode = input(
        "モードを選んでください（1: 終了レースの結果＆払戻取得 / 2: 枠順確定レースの出馬表取得 / 3: 今週の川田騎手の騎乗予定を一括取得）: "
    ).strip()

    if mode == "3":
        ped_ans = input("未登録馬の父・母父も取得しますか？（y/N）: ").strip().lower()
        fetch_kawada_upcoming(fetch_pedigree_flag=(ped_ans == "y"))
    elif mode == "2":
        raw_targets = input(
            "レースURL または 12桁のレースIDを入力してください（複数ある場合はスペースかカンマ区切り）: "
        ).strip()
        targets = [t for t in re.split(r"[\s,]+", raw_targets) if t]
        ped_ans = input("未登録馬の父・母父も取得しますか？通信が増えます（y/N）: ").strip().lower()
        for t in targets:
            try:
                fetch_upcoming_entries(t, fetch_pedigree_flag=(ped_ans == "y"))
            except Exception as e:
                print(f"スキップ（{t}）: {e}")
    else:
        raw_targets = input(
            "レースURL または 12桁のレースIDを入力してください（複数ある場合はスペースかカンマ区切り）: "
        ).strip()
        targets = [t for t in re.split(r"[\s,]+", raw_targets) if t]
        ped_ans = input("父・母父も馬ページから取得しますか？（Y/n）: ").strip().lower()
        ped_flag = (ped_ans != "n")
        for t in targets:
            try:
                fetch_and_save(t, fetch_pedigree_flag=ped_flag)
            except Exception as e:
                print(f"スキップ（{t}）: {e}")
