import base64
from datetime import date, datetime
import io
import itertools
import json
import re
from pathlib import Path
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
from PIL import Image
import streamlit as st
import streamlit.components.v1 as components

DATA_PATH = Path("race_data.csv")
UPCOMING_PATH = Path("upcoming_entries.csv")
PAYOUTS_PATH = Path("payouts.json")
BETS_PATH = Path("virtual_bets.json")
COMMENTS_PATH = Path("horse_comments.json")
PEDIGREE_CACHE_PATH = Path("pedigree_cache.json")
ODDS_HISTORY_PATH = Path("odds_history.json")
BANNER_HORSE_PATH = Path("S__5603334.jpg")
JST = ZoneInfo("Asia/Tokyo")

SITE_TITLE = "人生を豊かに"
OWNER_PASSWORD = "hiroki"
MARK_OPTIONS = ["無印", "◎", "○", "▲", "△", "★"]
BET_TYPES = ["単勝", "複勝", "馬連", "ワイド", "3連複", "3連単"]
BUY_METHODS = ["ボックス", "流し", "フォーメーション"]
MAIN_PAGES = ["予想", "お馬さん", "ジョッキー", "もし買っていたら...", "今週の川田さん"]
PRED_SUBPAGES = ["騎手", "通過順・上がり", "人気", "血統", "競馬場・芝ダート別"]
GRADE_OPTIONS = ["G1", "G2", "G3"]

WAKU_STYLES = {
    1: ("#ffffff", "#111827", "#9ca3af"),
    2: ("#1f2937", "#ffffff", "#1f2937"),
    3: ("#ef4444", "#ffffff", "#dc2626"),
    4: ("#2563eb", "#ffffff", "#1d4ed8"),
    5: ("#facc15", "#111827", "#eab308"),
    6: ("#16a34a", "#ffffff", "#15803d"),
    7: ("#f97316", "#ffffff", "#ea580c"),
    8: ("#ec4899", "#ffffff", "#db2777"),
}

st.set_page_config(page_title=SITE_TITLE, layout="wide")

st.markdown(
    """
    <style>
    html, body, .stApp, [class*="css"], button, input, select, textarea,
    div[data-testid="stMarkdownContainer"], div[data-testid="stMetric"],
    .stTabs [data-baseweb="tab"] {
        font-family: "Century", "Century Schoolbook", "Hiragino Mincho ProN", "Hiragino Mincho Pro", "Yu Mincho", serif !important;
    }
    .stApp { background-color: #f4f7f5; }
    .hero-banner {
        background: linear-gradient(135deg, #0f3d2e 0%, #1b5e43 60%, #247a57 100%);
        color: #ffffff;
        padding: 20px 28px;
        border-radius: 14px;
        border-bottom: 4px solid #d4af37;
        margin-bottom: 14px;
        box-shadow: 0 4px 14px rgba(15, 61, 46, 0.18);
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 16px;
    }
    .hero-title { font-size: 1.85rem; font-weight: 800; letter-spacing: 0.05em; margin: 0; color: #ffffff; }
    .hero-sub { font-size: 0.9rem; color: #d8ebe2; margin-top: 6px; }
    .hero-horse-line { height: 92px; width: auto; max-width: 240px; object-fit: contain; flex-shrink: 0; }
    .race-info-banner {
        background: linear-gradient(135deg, #0f3d2e 0%, #1b5e43 100%);
        color: #ffffff;
        border-left: 6px solid #d4af37;
        border-radius: 12px;
        padding: 14px 20px;
        margin-bottom: 12px;
        box-shadow: 0 3px 10px rgba(15, 61, 46, 0.14);
    }
    .race-info-title { font-size: 1.25rem; font-weight: 800; color: #fef3c7; }
    .race-info-meta { font-size: 0.92rem; color: #ecfdf5; margin-top: 4px; }
    div[data-testid="stRadio"][role="radiogroup"] { background-color: #e6eee9; padding: 6px 10px; border-radius: 12px; margin-bottom: 12px; }
    div[data-testid="stRadio"] > div { flex-wrap: wrap; gap: 8px; }
    div[data-testid="stRadio"] label { background-color: transparent; padding: 6px 14px !important; border-radius: 8px !important; font-weight: 700 !important; color: #1e3a2f !important; cursor: pointer; }
    div[data-testid="stRadio"] label:has(input:checked) { background-color: #1b5e43 !important; color: #ffffff !important; }
    .section-title { font-size: 1.05rem; font-weight: 700; color: #0f3d2e; border-left: 5px solid #d4af37; padding-left: 10px; margin-top: 10px; margin-bottom: 10px; }
    .strategy-card { background: #ffffff; border: 1px solid #cbd5e1; border-top: 4px solid #1b5e43; border-radius: 10px; padding: 12px 14px; margin-bottom: 10px; min-height: 118px; }
    .strategy-card.gold { border-top-color: #d4af37; background: linear-gradient(180deg, #fffdf5 0%, #ffffff 100%); }
    .strategy-card.dream { border-top-color: #2563eb; background: linear-gradient(180deg, #eff6ff 0%, #ffffff 100%); }
    .strategy-title { font-size: 1.02rem; font-weight: 800; color: #0f3d2e; margin-bottom: 4px; }
    .strategy-desc { font-size: 0.82rem; font-weight: 700; color: #475569; margin-bottom: 8px; }
    .strategy-targets { font-size: 0.88rem; font-weight: 700; color: #1e293b; line-height: 1.45; }
    .horse-profile-card { background: linear-gradient(135deg, #ffffff 0%, #eef5f1 100%); border-left: 6px solid #1b5e43; border-radius: 12px; padding: 16px 22px; margin-bottom: 14px; }
    .jockey-profile-card { background: linear-gradient(135deg, #ffffff 0%, #fdfaf0 100%); border-left: 6px solid #d4af37; border-radius: 12px; padding: 16px 22px; margin-bottom: 14px; }
    .waku-split { display: inline-flex; width: 38px; height: 22px; border-radius: 4px; overflow: hidden; border: 1px solid #64748b; vertical-align: middle; }
    .waku-left { width: 48%; height: 100%; }
    .waku-right { width: 52%; height: 100%; background: #ffffff; color: #111827; font-weight: 800; font-size: 0.82rem; display: flex; align-items: center; justify-content: center; }
    .entry-html-table { width: 100%; border-collapse: separate; border-spacing: 0; background: #ffffff; border-radius: 10px; overflow: hidden; font-size: 0.9rem; margin-bottom: 12px; }
    .entry-html-table th { background: #e9f1ec; color: #0f3d2e; font-weight: 700; padding: 8px 10px; text-align: left; border-bottom: 2px solid #cbd5e1; }
    .entry-html-table td { padding: 7px 10px; border-bottom: 1px solid #eef2f6; color: #1e293b; }
    .entry-html-table tr.rank-1 td { background-color: #fffbeb; border-top: 2px solid #d4af37; border-bottom: 2px solid #d4af37; font-weight: 700; }
    .entry-html-table tr.rank-2 td { background-color: #f8fafc; border-top: 2px solid #94a3b8; border-bottom: 2px solid #94a3b8; font-weight: 700; }
    .entry-html-table tr.rank-3 td { background-color: #fff7ed; border-top: 2px solid #b87333; border-bottom: 2px solid #b87333; font-weight: 700; }
    .unified-head { background: #e9f1ec; color: #0f3d2e; font-weight: 700; font-size: 0.83rem; padding: 7px 6px; border-bottom: 2px solid #cbd5e1; border-radius: 6px 6px 0 0; white-space: nowrap; }
    .unified-row { padding: 4px 6px; border-bottom: 1px solid #e2e8f0; border-radius: 4px; min-height: 38px; display: flex; align-items: center; }
    .unified-cell-txt { font-size: 0.86rem; color: #1e293b; }
    .kawada-hero { background: linear-gradient(135deg, #111827 0%, #1f2937 50%, #7c2d12 100%); border: 2px solid #f59e0b; border-radius: 16px; padding: 18px 24px; margin-bottom: 16px; display: flex; align-items: center; gap: 22px; color: #ffffff; box-shadow: 0 6px 18px rgba(0,0,0,0.18); }
    .kawada-avatar { width: 110px; height: 110px; border-radius: 50%; border: 3px solid #f59e0b; object-fit: cover; background: radial-gradient(circle at 30% 30%, #fbbf24, #b45309); display: flex; align-items: center; justify-content: center; font-size: 3.2rem; flex-shrink: 0; }
    .kawada-tag { background: #f59e0b; color: #111827; font-weight: 800; font-size: 0.78rem; padding: 3px 10px; border-radius: 999px; display: inline-block; margin-bottom: 6px; }
    .kawada-name { font-size: 1.55rem; font-weight: 900; letter-spacing: 0.06em; color: #fef3c7; }
    .kawada-quote { font-size: 0.92rem; color: #fde68a; margin-top: 6px; font-style: italic; }
    .face-box { background: #ffffff; border-radius: 18px; padding: 14px; display: flex; align-items: center; justify-content: center; min-height: 360px; box-shadow: 0 6px 18px rgba(0,0,0,0.08); }
    .face-box img { width: 100%; max-height: 350px; object-fit: contain; border-radius: 12px; }
    .face-emoji-big { font-size: 11rem; line-height: 1.1; user-select: none; }
    .gauge-panel { border-radius: 18px; padding: 24px 28px; min-height: 360px; display: flex; flex-direction: column; justify-content: space-between; box-shadow: 0 6px 18px rgba(0,0,0,0.1); }
    .gauge-body-row { display: flex; align-items: center; justify-content: space-between; gap: 24px; margin-top: 8px; }
    .gauge-info-col { flex: 1; }
    .anger-mood-badge { display: inline-block; width: fit-content; padding: 6px 18px; border-radius: 999px; font-weight: 900; font-size: 1.05rem; letter-spacing: 0.06em; margin-bottom: 10px; }
    .anger-title { font-size: 2rem; font-weight: 900; margin: 4px 0 12px 0; letter-spacing: 0.03em; }
    .anger-meter-wrap-v { width: 64px; height: 230px; background: rgba(15, 23, 42, 0.85); border-radius: 999px; padding: 6px; border: 2px solid rgba(255, 255, 255, 0.38); display: flex; flex-direction: column; justify-content: flex-end; align-items: center; flex-shrink: 0; }
    .anger-meter-fill-v { width: 100%; border-radius: 999px; transition: height 0.4s ease; }
    div[data-testid="stMetric"] { background-color: #ffffff; border: 1px solid #dce6e0; border-top: 3px solid #1b5e43; padding: 10px 12px; border-radius: 10px; }
    .stTabs [data-baseweb="tab-list"] { gap: 6px; background-color: #e6eee9; padding: 6px; border-radius: 10px; }
    .stTabs [data-baseweb="tab"] { border-radius: 8px; padding: 8px 16px; font-weight: 700; color: #1e3a2f; }
    .stTabs [aria-selected="true"] { background-color: #1b5e43 !important; color: #ffffff !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

if "main_page_radio" not in st.session_state:
    st.session_state["main_page_radio"] = "もし買っていたら..."
if "pred_subpage_radio" not in st.session_state:
    st.session_state["pred_subpage_radio"] = "騎手"
if "pending_main_page" in st.session_state:
    st.session_state["main_page_radio"] = st.session_state.pop("pending_main_page")
if "pending_pred_subpage" in st.session_state:
    st.session_state["pred_subpage_radio"] = st.session_state.pop("pending_pred_subpage")
if "pending_up_race_label" in st.session_state:
    st.session_state["up_race_selector"] = st.session_state.pop("pending_up_race_label")


def jump_to_horse(horse_name: str, return_race_label: str | None = None) -> None:
    st.session_state["selected_horse_target"] = horse_name
    st.session_state["return_main_page"] = st.session_state.get("main_page_radio", "もし買っていたら...")
    if return_race_label:
        st.session_state["return_race_label"] = return_race_label
    st.session_state["pending_main_page"] = "お馬さん"


def jump_to_jockey(jockey_name: str, return_race_label: str | None = None) -> None:
    st.session_state["selected_jockey_target"] = jockey_name
    st.session_state["return_main_page"] = st.session_state.get("main_page_radio", "もし買っていたら...")
    if return_race_label:
        st.session_state["return_race_label"] = return_race_label
    st.session_state["pending_main_page"] = "ジョッキー"


def go_back_from_detail() -> None:
    dest = st.session_state.pop("return_main_page", "もし買っていたら...")
    race_lbl = st.session_state.pop("return_race_label", None)
    if race_lbl:
        st.session_state["pending_up_race_label"] = race_lbl
    st.session_state["pending_main_page"] = dest


def normalize_grade(val: str) -> str:
    s = str(val or "").upper()
    if "G1" in s or "GI" in s:
        return "G1"
    if "G2" in s or "GII" in s:
        return "G2"
    if "G3" in s or "GIII" in s:
        return "G3"
    return ""


def normalize_kinryo_series(series: pd.Series) -> pd.Series:
    def _clean(v):
        s = str(v or "").strip()
        if not s or s == "-":
            return ""
        m = re.search(r"\d{2}(?:\.\d)?", s)
        if not m:
            return ""
        num = float(m.group(0))
        return f"{num:.1f}" if 45.0 <= num <= 65.0 else ""
    return series.apply(_clean)


def get_mark_row_bg(mark: str) -> str:
    return {"◎": "#fef08a", "○": "#dcfce7", "▲": "#dbeafe", "△": "#f3e8ff", "★": "#ffe4e6"}.get(mark, "#ffffff")


def render_waku_split_html(val) -> str:
    if pd.isna(val):
        return "-"
    try:
        w = int(float(val))
    except Exception:
        return str(val)
    bg_color, _, border_color = WAKU_STYLES.get(w, ("#e2e8f0", "#111827", "#64748b"))
    return f'<span class="waku-split" style="border-color:{border_color};"><span class="waku-left" style="background:{bg_color};"></span><span class="waku-right">{w}</span></span>'


def apply_gold_style_to_horse_buttons(horse_labels: list[str]) -> None:
    labels_json = json.dumps(horse_labels, ensure_ascii=False)
    components.html(
        f"""
        <script>
        (function() {{
            const targets = new Set({labels_json});
            function styleHorseButtons() {{
                const doc = window.parent.document;
                if (!doc) return;
                doc.querySelectorAll('button').forEach((btn) => {{
                    const txt = (btn.innerText || btn.textContent || '').trim();
                    if (!targets.has(txt)) return;
                    btn.style.setProperty('border', '2.5px solid #d4af37', 'important');
                    btn.style.setProperty('background', 'linear-gradient(135deg, #fffdf5 0%, #fef9c3 100%)', 'important');
                    btn.style.setProperty('font-weight', '800', 'important');
                    btn.style.setProperty('border-radius', '8px', 'important');
                    btn.style.setProperty('white-space', 'normal', 'important');
                }});
            }}
            styleHorseButtons();
            setTimeout(styleHorseButtons, 200);
        }})();
        </script>
        """,
        height=0,
    )


def extract_first_corner(passing_str: str):
    if not isinstance(passing_str, str) or not passing_str.strip():
        return np.nan
    nums = [int(x) for x in re.findall(r"\d+", passing_str)]
    return float(nums[0]) if nums else np.nan


def extract_last_corner(passing_str: str):
    if not isinstance(passing_str, str) or not passing_str.strip():
        return np.nan
    nums = [int(x) for x in re.findall(r"\d+", passing_str)]
    return float(nums[-1]) if nums else np.nan


def format_finish_text(val) -> str:
    return "-" if pd.isna(val) else f"{int(val)}着"


def find_image_base64(stem: str) -> tuple[str, str] | None:
    for ext in ["jpg", "jpeg", "png", "webp"]:
        p = Path(f"{stem}.{ext}")
        if p.exists():
            return ext, base64.b64encode(p.read_bytes()).decode("utf-8")
    return None


@st.cache_data(show_spinner=False)
def get_extracted_horse_line_b64(img_path_str: str) -> str | None:
    p = Path(img_path_str)
    if not p.exists():
        return None
    img = Image.open(p).convert("RGBA")
    arr = np.array(img, dtype=np.float32)
    brightness = (arr[:, :, 0] + arr[:, :, 1] + arr[:, :, 2]) / 3.0
    alpha = np.clip((215.0 - brightness) / 135.0, 0.0, 1.0) * 255.0
    out = np.zeros((alpha.shape[0], alpha.shape[1], 4), dtype=np.uint8)
    out[:, :, 0], out[:, :, 1], out[:, :, 2] = 243, 210, 122
    out[:, :, 3] = alpha.astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(out, mode="RGBA").save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def get_banner_horse_html() -> str:
    b64 = get_extracted_horse_line_b64(str(BANNER_HORSE_PATH))
    return f'<img src="data:image/png;base64,{b64}" class="hero-horse-line" alt="馬の輪郭線" />' if b64 else ""


def get_kawada_image_html() -> str:
    img = find_image_base64("kawada")
    return f'<img src="data:image/{img[0]};base64,{img[1]}" class="kawada-avatar" />' if img else '<div class="kawada-avatar">🏇🔥</div>'


def get_face_display_html(streak: int) -> str:
    if streak >= 5:
        stems = ["kawada_angry", "kawada"]
        fallback = "😡"
    elif streak >= 3:
        stems = ["kawada_neutral", "kawada"]
        fallback = "😐"
    else:
        stems = ["kawada_smile", "kawada"]
        fallback = "😄"

    for s in stems:
        img = find_image_base64(s)
        if img:
            ext, b64 = img
            return f'<img src="data:image/{ext};base64,{b64}" />'
    return f'<div class="face-emoji-big">{fallback}</div>'


def calc_jockey_winless_streak(j_df: pd.DataFrame) -> int:
    valid = j_df.dropna(subset=["着順"]).copy()
    if valid.empty:
        return 0
    sort_cols = ["開催日", "race_id"] if ("race_id" in valid.columns and valid["race_id"].str.strip().ne("").any()) else ["開催日"]
    valid = valid.sort_values(sort_cols, ascending=True)
    streak = 0
    for _, row in valid.iloc[::-1].iterrows():
        if int(row["着順"]) == 1:
            break
        streak += 1
    return streak


def build_prev_race_map(results_df: pd.DataFrame) -> dict[str, str]:
    if results_df.empty or "馬名" not in results_df.columns:
        return {}
    sort_cols = ["開催日", "race_id"] if "race_id" in results_df.columns else ["開催日"]
    prev_map: dict[str, str] = {}
    for _, row in results_df.sort_values(sort_cols, ascending=True).iterrows():
        h_name = str(row.get("馬名", "")).strip()
        if not h_name:
            continue
        r_name = str(row.get("レース名", "")).strip()
        fin = row.get("着順", np.nan)
        fin_txt = f"{int(fin)}着" if pd.notna(fin) else "-"
        prev_map[h_name] = f"{r_name} ({fin_txt})" if r_name else fin_txt
    return prev_map


def parse_ymd_date(val: str) -> date | None:
    m = re.match(r"^(\d{4})[-/](\d{1,2})[-/](\d{1,2})$", str(val or "").strip())
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def filter_by_date_range(target_df: pd.DataFrame, start_d: date | None, end_d: date | None) -> pd.DataFrame:
    if target_df.empty or "開催日" not in target_df.columns or (start_d is None and end_d is None):
        return target_df
    parsed = target_df["開催日"].apply(parse_ymd_date)
    mask = pd.Series(True, index=target_df.index)
    if start_d is not None:
        mask &= parsed.apply(lambda d: d is not None and d >= start_d)
    if end_d is not None:
        mask &= parsed.apply(lambda d: d is not None and d <= end_d)
    return target_df[mask].copy()


def render_period_filter(source_df: pd.DataFrame, key_prefix: str) -> tuple[date | None, date | None]:
    valid_dates = sorted([d for d in source_df["開催日"].dropna().apply(parse_ymd_date) if d is not None]) if not source_df.empty and "開催日" in source_df.columns else []
    min_d = valid_dates[0] if valid_dates else date(2020, 1, 1)
    max_d = valid_dates[-1] if valid_dates else datetime.now(JST).date()
    if min_d > max_d:
        min_d, max_d = max_d, min_d
    start_key, end_key = f"{key_prefix}_start_date", f"{key_prefix}_end_date"
    st.session_state.setdefault(start_key, min_d)
    st.session_state.setdefault(end_key, max_d)
    p_col, s_col, e_col = st.columns([1.3, 1.0, 1.0])
    preset = p_col.selectbox("時期プリセット", ["全期間", "直近3ヶ月", "直近6ヶ月", "直近1年", "今年（当年）", "カスタム"], key=f"{key_prefix}_period_preset")
    if preset != "カスタム":
        ref_end = max_d
        if preset == "全期間":
            st.session_state[start_key], st.session_state[end_key] = min_d, max_d
        elif preset == "直近3ヶ月":
            st.session_state[start_key] = max(min_d, date(ref_end.year - (1 if ref_end.month <= 3 else 0), ((ref_end.month - 4) % 12) + 1, min(ref_end.day, 28)))
            st.session_state[end_key] = ref_end
        elif preset == "直近6ヶ月":
            st.session_state[start_key] = max(min_d, date(ref_end.year - (1 if ref_end.month <= 6 else 0), ((ref_end.month - 7) % 12) + 1, min(ref_end.day, 28)))
            st.session_state[end_key] = ref_end
        elif preset == "直近1年":
            st.session_state[start_key] = max(min_d, date(ref_end.year - 1, ref_end.month, min(ref_end.day, 28)))
            st.session_state[end_key] = ref_end
        elif preset == "今年（当年）":
            st.session_state[start_key] = max(min_d, date(ref_end.year, 1, 1))
            st.session_state[end_key] = ref_end
    cur_start = min(max(st.session_state[start_key], min_d), max_d)
    cur_end = min(max(st.session_state[end_key], min_d), max_d)
    if cur_start > cur_end:
        cur_start = cur_end
    picked_start = s_col.date_input("開始日", value=cur_start, min_value=min_d, max_value=max_d, key=f"{start_key}_picker")
    picked_end = e_col.date_input("終了日", value=cur_end, min_value=min_d, max_value=max_d, key=f"{end_key}_picker")
    return (picked_end, picked_start) if picked_start > picked_end else (picked_start, picked_end)


def load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def get_race_odds_snapshots(odds_store: dict, race_id: str) -> list[dict]:
    rec = odds_store.get(str(race_id), {})
    if isinstance(rec, dict):
        snaps = rec.get("snapshots", [])
        if isinstance(snaps, list):
            return snaps
    return []


def load_results_df() -> pd.DataFrame:
    if not DATA_PATH.exists():
        return pd.DataFrame()
    df = pd.read_csv(DATA_PATH, dtype=str).fillna("")
    for col in ["距離", "着順", "人気", "枠番", "馬番", "上がり3F", "単勝オッズ"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in ["race_id", "性齢", "父", "母父", "発走時刻", "グレード"]:
        if col not in df.columns:
            df[col] = ""
    df["グレード区分"] = df.apply(lambda r: normalize_grade(r.get("グレード", "") or r.get("レース名", "")), axis=1)
    df["斤量"] = normalize_kinryo_series(df["斤量"]) if "斤量" in df.columns else ""
    if "通過順位" in df.columns:
        df["1角順位"] = df["通過順位"].apply(extract_first_corner)
        df["4角順位"] = df["通過順位"].apply(extract_last_corner)
    else:
        df["1角順位"] = np.nan
        df["4角順位"] = np.nan
    df["血統ニックス"] = np.where((df["父"] != "") & (df["母父"] != ""), df["父"] + " × " + df["母父"], "未登録")
    df["1着"] = (df["着順"] == 1).astype(int)
    df["3着内"] = (df["着順"] <= 3).astype(int)
    df["激走度"] = df["人気"] - df["着順"]
    df["単勝払戻"] = np.where(df["着順"] == 1, df["単勝オッズ"].fillna(0.0), 0.0)
    df["着順表示"] = df["着順"].apply(format_finish_text)
    if {"開催日", "レース名", "上がり3F"}.issubset(df.columns):
        df["上がり順位"] = df.groupby(["開催日", "レース名"])["上がり3F"].rank(method="min", ascending=True)
    else:
        df["上がり順位"] = np.nan
    return df


def load_upcoming_df() -> pd.DataFrame:
    if not UPCOMING_PATH.exists():
        return pd.DataFrame()
    df = pd.read_csv(UPCOMING_PATH, dtype=str).fillna("")
    for col in ["距離", "枠番", "馬番"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in ["父", "母父", "性齢", "発走時刻", "グレード"]:
        if col not in df.columns:
            df[col] = ""
    df["グレード区分"] = df.apply(lambda r: normalize_grade(r.get("グレード", "") or r.get("レース名", "")), axis=1)
    df["斤量"] = normalize_kinryo_series(df["斤量"]) if "斤量" in df.columns else ""
    ped_cache = load_json(PEDIGREE_CACHE_PATH)
    if ped_cache and "馬名" in df.columns:
        for col in ["父", "母父", "性齢"]:
            missing = df[col].astype(str).str.strip() == ""
            df.loc[missing, col] = df.loc[missing, "馬名"].map(
                lambda h: (ped_cache.get(str(h).strip(), {}) or {}).get(col, "")
            )
    if "開催日" in df.columns and not df.empty:
        today_str = datetime.now(JST).strftime("%Y-%m-%d")
        dates = df["開催日"].astype(str).str.strip()
        is_dated = dates.str.match(r"^\d{4}-\d{2}-\d{2}$")
        df = df[(~is_dated) | (dates >= today_str)].copy()
    return df


def save_horse_comment(race_id: str, horse_name: str, author: str, comment_txt: str) -> None:
    store = load_json(COMMENTS_PATH)
    race_dict = store.setdefault(race_id, {})
    horse_dict = race_dict.setdefault(horse_name, {})
    clean_author = author.strip() or "自分"
    clean_txt = comment_txt.strip()
    if clean_txt:
        horse_dict[clean_author] = clean_txt
    else:
        horse_dict.pop(clean_author, None)
    save_json(COMMENTS_PATH, store)


def summarize_group(data: pd.DataFrame, group_cols: list[str], min_runs: int = 1) -> pd.DataFrame:
    valid = data.dropna(subset=["着順"])
    if valid.empty:
        return pd.DataFrame()
    grouped = (
        valid.groupby(group_cols, dropna=False)
        .agg(
            出走数=("着順", "count"),
            勝数=("1着", "sum"),
            複勝数=("3着内", "sum"),
            _pay_sum=("単勝払戻", "sum"),
            平均人気=("人気", "mean"),
            平均着順=("着順", "mean"),
            平均激走度=("激走度", "mean"),
        )
        .reset_index()
    )
    grouped = grouped[grouped["出走数"] >= min_runs].copy()
    if grouped.empty:
        return grouped
    grouped["勝率(%)"] = (grouped["勝数"] / grouped["出走数"] * 100).round(1)
    grouped["複勝率(%)"] = (grouped["複勝数"] / grouped["出走数"] * 100).round(1)
    grouped["単勝回収率(%)"] = (grouped["_pay_sum"] / grouped["出走数"] * 100).round(1)
    grouped["平均人気"] = grouped["平均人気"].round(1)
    grouped["平均着順"] = grouped["平均着順"].round(1)
    grouped["平均激走度"] = grouped["平均激走度"].round(2)
    return grouped.drop(columns=["_pay_sum"])


def get_sanrenpuku_odds_map(payouts_store: dict) -> dict[str, float]:
    out: dict[str, float] = {}
    for rid, rec in payouts_store.items():
        p_dict = rec.get("payouts", {}) if isinstance(rec, dict) else {}
        items = p_dict.get("3連複") or p_dict.get("三連複") or []
        vals = [float(it.get("payout", 0)) / 100.0 for it in items if float(it.get("payout", 0)) > 0]
        if vals:
            out[str(rid)] = float(np.median(vals))
    return out


def compute_race_level_metrics(data: pd.DataFrame, payouts_store: dict) -> pd.DataFrame:
    valid = data[(data["競馬場"] != "") & (data["芝ダート"] != "") & data["着順"].notna()].copy()
    if valid.empty:
        return pd.DataFrame()
    rid_str = valid["race_id"].astype(str).str.strip()
    fallback = valid["開催日"].astype(str) + "_" + valid["競馬場"].astype(str) + "_" + valid["レース名"].astype(str)
    valid["_rkey"] = np.where(rid_str != "", rid_str, fallback)
    sanren_map = get_sanrenpuku_odds_map(payouts_store)

    records = []
    for rkey, g in valid.groupby("_rkey"):
        meta = g.iloc[0]
        top3 = g[g["着順"] <= 3]
        winners = g[g["着順"] == 1]
        win_odds = float(winners["単勝オッズ"].dropna().iloc[0]) if not winners["単勝オッズ"].dropna().empty else np.nan
        top3_odds = top3["単勝オッズ"].dropna()
        all_top3_le6 = (len(top3_odds) >= 3) and bool((top3_odds <= 6.0).all())
        all_top3_ge10 = (len(top3_odds) >= 3) and bool((top3_odds >= 10.0).all())
        has_le3_in_top3 = bool((top3["単勝オッズ"].dropna() <= 3.0).any())
        sanren_odds = sanren_map.get(str(meta.get("race_id", "")).strip(), np.nan)
        sanren_over70 = bool(pd.notna(sanren_odds) and sanren_odds > 70.0)

        if all_top3_ge10:
            label = "夢を見よう"
        elif has_le3_in_top3 and sanren_over70:
            label = "人気馬で流そう"
        elif all_top3_le6:
            label = "欲張らない"
        else:
            label = "その他"

        records.append({
            "_rkey": rkey,
            "競馬場": meta["競馬場"],
            "芝ダート": meta["芝ダート"],
            "距離": meta["距離"],
            "勝ち馬オッズ": win_odds,
            "単勝10倍超": 1.0 if (pd.notna(win_odds) and win_odds > 10.0) else 0.0,
            "3倍以下3着内": 1.0 if has_le3_in_top3 else 0.0,
            "三連複オッズ": sanren_odds,
            "評価": label,
        })
    return pd.DataFrame(records)


def summarize_venue_surface_races(data: pd.DataFrame, payouts_store: dict, min_races: int = 1) -> pd.DataFrame:
    race_df = compute_race_level_metrics(data, payouts_store)
    if race_df.empty:
        return pd.DataFrame()
    grouped = (
        race_df.groupby(["競馬場", "芝ダート"])
        .agg(
            レース数=("_rkey", "count"),
            勝ち馬平均オッズ=("勝ち馬オッズ", "mean"),
            単勝10倍超率=("単勝10倍超", "mean"),
            オッズ3倍以下3着内率=("3倍以下3着内", "mean"),
            三連複オッズ=("三連複オッズ", "median"),
            欲張らない件数=("評価", lambda s: int((s == "欲張らない").sum())),
            人気馬で流そう件数=("評価", lambda s: int((s == "人気馬で流そう").sum())),
            夢を見よう件数=("評価", lambda s: int((s == "夢を見よう").sum())),
        )
        .reset_index()
    )
    grouped = grouped[grouped["レース数"] >= min_races].copy()
    if grouped.empty:
        return pd.DataFrame()
    grouped["勝ち馬平均オッズ"] = grouped["勝ち馬平均オッズ"].round(1)
    grouped["単勝10倍超率(%)"] = (grouped["単勝10倍超率"] * 100).round(1)
    grouped["3倍以下3着内率(%)"] = (grouped["オッズ3倍以下3着内率"] * 100).round(1)
    grouped["3連複オッズ"] = grouped["三連複オッズ"].round(1)

    def _eval_label(r):
        scores = {"欲張らない": r["欲張らない件数"], "人気馬で流そう": r["人気馬で流そう件数"], "夢を見よう": r["夢を見よう件数"]}
        best = max(scores, key=scores.get)
        return best if scores[best] > 0 else "混合"

    grouped["評価"] = grouped.apply(_eval_label, axis=1)
    return grouped[[
        "競馬場", "芝ダート", "評価", "レース数",
        "勝ち馬平均オッズ", "単勝10倍超率(%)", "3倍以下3着内率(%)", "3連複オッズ",
    ]]


def generate_ticket_combos(bet_type: str, buy_method: str, box_nums: list[int], axis_nums: list[int], partner_nums: list[int], form_1: list[int], form_2: list[int], form_3: list[int]) -> list[tuple[int, ...]]:
    ordered = (bet_type == "3連単")
    req_len = 3 if bet_type in ("3連複", "3連単") else (2 if bet_type in ("馬連", "ワイド") else 1)
    if bet_type in ("単勝", "複勝"):
        return [(n,) for n in sorted(set(int(x) for x in box_nums))]
    raw_combos: list[tuple[int, ...]] = []
    if buy_method == "ボックス":
        uniq = sorted(set(int(x) for x in box_nums))
        raw_combos = list(itertools.permutations(uniq, req_len)) if ordered else [tuple(sorted(c)) for c in itertools.combinations(uniq, req_len)]
    elif buy_method == "流し":
        axes = sorted(set(int(x) for x in axis_nums))
        partners = [int(x) for x in partner_nums]
        seen = set()
        if req_len == 2:
            pairs_src = [(axes[0], p) for p in partners if p != axes[0]] if len(axes) == 1 else [(a1, p) for a1, a2 in itertools.combinations(axes, 2) for p in partners if p not in (a1, a2)]
            for a, p in pairs_src:
                tup = (a, p) if ordered else tuple(sorted((a, p)))
                if tup not in seen:
                    seen.add(tup)
                    raw_combos.append(tup)
        elif req_len == 3:
            if len(axes) == 1:
                a = axes[0]
                for p1, p2 in itertools.combinations(sorted(set(p for p in partners if p != a)), 2):
                    cands = [(a, p1, p2), (a, p2, p1)] if ordered else [tuple(sorted((a, p1, p2)))]
                    for tup in cands:
                        if tup not in seen:
                            seen.add(tup)
                            raw_combos.append(tup)
            elif len(axes) >= 2:
                for a1, a2 in itertools.combinations(axes, 2):
                    for p in partners:
                        if p in (a1, a2):
                            continue
                        cands = [(a1, a2, p), (a2, a1, p)] if ordered else [tuple(sorted((a1, a2, p)))]
                        for tup in cands:
                            if tup not in seen:
                                seen.add(tup)
                                raw_combos.append(tup)
    elif buy_method == "フォーメーション":
        seen = set()
        g1, g2, g3 = sorted(set(int(x) for x in form_1)), sorted(set(int(x) for x in form_2)), sorted(set(int(x) for x in form_3))
        if req_len == 2:
            for n1 in g1:
                for n2 in g2:
                    if n1 != n2:
                        tup = (n1, n2) if ordered else tuple(sorted((n1, n2)))
                        if tup not in seen:
                            seen.add(tup)
                            raw_combos.append(tup)
        else:
            for n1 in g1:
                for n2 in g2:
                    if n2 == n1:
                        continue
                    for n3 in g3:
                        if n3 not in (n1, n2):
                            tup = (n1, n2, n3) if ordered else tuple(sorted((n1, n2, n3)))
                            if tup not in seen:
                                seen.add(tup)
                                raw_combos.append(tup)
    return raw_combos


def extract_bet_combos(bet: dict) -> tuple[list[tuple[int, ...]], bool]:
    bet_type = bet["bet_type"]
    ordered = (bet_type == "3連単")
    if isinstance(bet.get("combos"), list) and bet["combos"]:
        return [tuple(int(x) for x in c) for c in bet["combos"]], ordered
    return generate_ticket_combos(
        bet_type, bet.get("buy_method", "ボックス"), bet.get("nums", []),
        bet.get("axis_nums", []), bet.get("partner_nums", []),
        bet.get("form_1", []), bet.get("form_2", []), bet.get("form_3", []),
    ), ordered


def format_bet_summary_text(bet: dict) -> str:
    bet_type = bet.get("bet_type", "")
    buy_method = bet.get("buy_method", "ボックス")
    if bet_type in ("単勝", "複勝"):
        return f"{bet_type}：{'-'.join(str(x) for x in sorted(set(int(x) for x in bet.get('nums', []))))}"
    if buy_method == "流し":
        return f"{bet_type}（流し 軸:{'-'.join(map(str, bet.get('axis_nums', [])))} → 相手:{'-'.join(map(str, bet.get('partner_nums', [])))}）"
    if buy_method == "フォーメーション":
        g1, g2 = "-".join(map(str, bet.get("form_1", []))), "-".join(map(str, bet.get("form_2", [])))
        if bet_type in ("3連複", "3連単"):
            return f"{bet_type}（FO [{g1}]-[{g2}]-[{'-'.join(map(str, bet.get('form_3', [])))}]）"
        return f"{bet_type}（FO [{g1}]-[{g2}]）"
    return f"{bet_type}（ボックス {'-'.join(map(str, sorted(set(int(x) for x in bet.get('nums', [])))))}）"


def calc_bet_payout(bet: dict, race_payouts: dict, race_results: pd.DataFrame) -> tuple[str, int, int | None]:
    bet_type = bet["bet_type"]
    stake_per_point = int(bet["stake"])
    combos, ordered = extract_bet_combos(bet)
    total_stake = stake_per_point * len(combos)
    if total_stake == 0:
        return "買い目不足", 0, None
    if not race_payouts and race_results.empty:
        return "未確定", total_stake, None
    if race_payouts and bet_type in race_payouts:
        total_return = 0
        for item in race_payouts[bet_type]:
            win_target = tuple(int(x) for x in item["nums"]) if ordered else tuple(sorted(int(x) for x in item["nums"]))
            pay_100 = int(item["payout"])
            for c in combos:
                c_cmp = tuple(int(x) for x in c) if ordered else tuple(sorted(int(x) for x in c))
                if c_cmp == win_target:
                    total_return += int(pay_100 * (stake_per_point / 100))
        return "確定（実配当）", total_stake, total_return
    if not race_results.empty and bet_type == "単勝":
        winners = race_results[race_results["着順"] == 1]
        total_return = 0
        for _, wr in winners.iterrows():
            w_num = int(wr["馬番"]) if pd.notna(wr["馬番"]) else -1
            odds = float(wr["単勝オッズ"]) if pd.notna(wr["単勝オッズ"]) else 0.0
            for c in combos:
                if c[0] == w_num:
                    total_return += int(odds * stake_per_point)
        return "確定（単勝換算）", total_stake, total_return
    return "未確定", total_stake, None


def render_table_with_rank_borders(table_df: pd.DataFrame, cols_spec: list[tuple[str, str]]) -> None:
    th_html = "".join(f"<th>{hdr}</th>" for hdr, _ in cols_spec)
    rows_html = []
    for _, r in table_df.iterrows():
        rank_cls = ""
        fin_val = r.get("着順", np.nan)
        if pd.notna(fin_val):
            rank_cls = {1: "rank-1", 2: "rank-2", 3: "rank-3"}.get(int(float(fin_val)), "")
        tds = [
            f"<td>{render_waku_split_html(r.get('枠番', np.nan))}</td>" if col_name == "枠番"
            else f"<td>{'' if pd.isna(r.get(col_name, '')) else r.get(col_name, '')}</td>"
            for _, col_name in cols_spec
        ]
        rows_html.append(f'<tr class="{rank_cls}">{"".join(tds)}</tr>')
    st.markdown(f'<table class="entry-html-table"><thead><tr>{th_html}</tr></thead><tbody>{"".join(rows_html)}</tbody></table>', unsafe_allow_html=True)


st.markdown(
    f'<div class="hero-banner"><div><div class="hero-title">{SITE_TITLE}</div><div class="hero-sub">競馬をみんなで楽しく</div></div>{get_banner_horse_html()}</div>',
    unsafe_allow_html=True,
)

df = load_results_df()
upcoming_df = load_upcoming_df()
payouts_store = load_json(PAYOUTS_PATH)
bets_store = load_json(BETS_PATH)
comments_store = load_json(COMMENTS_PATH)
odds_history_store = load_json(ODDS_HISTORY_PATH)
prev_race_map = build_prev_race_map(df)
st.session_state.setdefault("bet_rows_count", 1)

selected_main_page = st.radio("ページ切替", MAIN_PAGES, key="main_page_radio", horizontal=True, label_visibility="collapsed")

# ==============================================================================
# ページ：予想
# ==============================================================================
if selected_main_page == "予想":
    if df.empty:
        st.warning("race_data.csv が空です。")
    else:
        preset = {"競馬場": [], "芝ダート": [], "距離": [], "馬場状態": [], "グレード": []}
        if not upcoming_df.empty:
            up_labels = ["（手動で条件を選ぶ）"] + (upcoming_df["開催日"] + " " + upcoming_df["競馬場"] + " " + upcoming_df["レース名"]).unique().tolist()
            chosen_up = st.selectbox("週末レースから条件を自動セット（任意）", up_labels, key="t1_preset")
            if chosen_up != "（手動で条件を選ぶ）":
                up_sub = upcoming_df[(upcoming_df["開催日"] + " " + upcoming_df["競馬場"] + " " + upcoming_df["レース名"]) == chosen_up].iloc[0]
                if up_sub["競馬場"]:
                    preset["競馬場"] = [up_sub["競馬場"]]
                if up_sub["芝ダート"]:
                    preset["芝ダート"] = [up_sub["芝ダート"]]
                if pd.notna(up_sub["距離"]):
                    preset["距離"] = [up_sub["距離"]]
                if up_sub.get("グレード区分") in GRADE_OPTIONS:
                    preset["グレード"] = [up_sub["グレード区分"]]

        start_d, end_d = render_period_filter(df, "pred_period")
        c1, c2, c3, c4, c5, c6 = st.columns([1.2, 1, 1.2, 1, 1, 1])
        sel_venue = c1.multiselect("競馬場", sorted([v for v in df["競馬場"].unique() if v]), default=preset["競馬場"])
        sel_surf = c2.multiselect("芝/ダート", sorted([v for v in df["芝ダート"].unique() if v]), default=preset["芝ダート"])
        sel_dist = c3.multiselect("距離(m)", sorted([v for v in df["距離"].dropna().unique()]), default=preset["距離"])
        sel_cond = c4.multiselect("馬場状態", sorted([v for v in df["馬場状態"].unique() if v]), default=preset["馬場状態"])
        sel_grade = c5.multiselect("グレード", GRADE_OPTIONS, default=preset["グレード"])
        min_n = c6.number_input("最低出走/レース数", min_value=1, max_value=30, value=3, step=1)

        cond_df = filter_by_date_range(df.copy(), start_d, end_d)
        for col, vals in [("競馬場", sel_venue), ("芝ダート", sel_surf), ("距離", sel_dist), ("馬場状態", sel_cond), ("グレード区分", sel_grade)]:
            if vals:
                cond_df = cond_df[cond_df[col].isin(vals)]

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("対象レース数", f"{cond_df['レース名'].nunique()} レース")
        m2.metric("延べ出走頭数", f"{len(cond_df):,} 頭")
        top3_4c = cond_df[cond_df["着順"] <= 3]["4角順位"].mean()
        m3.metric("3着内 平均4角順位", f"{top3_4c:.1f} 番手" if pd.notna(top3_4c) else "-")
        avg_win_odds = cond_df[cond_df["着順"] == 1]["単勝オッズ"].mean()
        m4.metric("1着平均単勝オッズ", f"{avg_win_odds:.1f} 倍" if pd.notna(avg_win_odds) else "-")

        selected_sub_p = st.radio("予想サブページ", PRED_SUBPAGES, key="pred_subpage_radio", horizontal=True, label_visibility="collapsed")

        if selected_sub_p == "騎手":
            j_rank = summarize_group(cond_df, ["騎手名"], min_runs=int(min_n))
            if not j_rank.empty:
                sort_j = st.radio("並び順", ["勝数", "複勝数", "勝率(%)", "複勝率(%)", "単勝回収率(%)", "平均激走度"], horizontal=True, key="sort_j")
                j_rank = j_rank.sort_values([sort_j, "出走数"], ascending=[False, False]).reset_index(drop=True)
                st.dataframe(j_rank, width="stretch", height=460, hide_index=True)
        elif selected_sub_p == "通過順・上がり":
            t_left, t_right = st.columns(2)
            with t_left:
                cn_df = cond_df.dropna(subset=["4角順位"]).copy()
                if not cn_df.empty:
                    cn_df["4角順位"] = cn_df["4角順位"].astype(int)
                    st.dataframe(summarize_group(cn_df, ["4角順位"], min_runs=1).sort_values("4角順位"), width="stretch", height=320, hide_index=True)
            with t_right:
                ag_df = cond_df.dropna(subset=["上がり順位"]).copy()
                if not ag_df.empty:
                    ag_df["上がり順位"] = ag_df["上がり順位"].astype(int)
                    st.dataframe(summarize_group(ag_df[ag_df["上がり順位"] <= 8], ["上がり順位"], min_runs=1).sort_values("上がり順位"), width="stretch", height=320, hide_index=True)
        elif selected_sub_p == "人気":
            pop_df = cond_df.dropna(subset=["人気"]).copy()
            if not pop_df.empty:
                pop_df["人気"] = pop_df["人気"].astype(int)
                st.dataframe(summarize_group(pop_df, ["人気"], min_runs=1).sort_values("人気"), width="stretch", height=460, hide_index=True)
        elif selected_sub_p == "血統":
            ped_mode = st.radio("集計単位", ["父（種牡馬）", "母父", "血統ニックス（父 × 母父）"], horizontal=True, key="ped_mode_sel")
            ped_col = {"父（種牡馬）": "父", "母父": "母父", "血統ニックス（父 × 母父）": "血統ニックス"}[ped_mode]
            valid_ped = cond_df[(cond_df[ped_col] != "") & (cond_df[ped_col] != "未登録")]
            ped_rank = summarize_group(valid_ped, [ped_col], min_runs=int(min_n))
            if not ped_rank.empty:
                st.dataframe(ped_rank.sort_values(["複勝数", "複勝率(%)", "単勝回収率(%)"], ascending=[False, False, False]), width="stretch", height=460, hide_index=True)
        elif selected_sub_p == "競馬場・芝ダート別":
            vs_race_df = summarize_venue_surface_races(cond_df, payouts_store, min_races=int(min_n))
            if not vs_race_df.empty:
                def _fmt_targets(label_name: str) -> str:
                    sub = vs_race_df[vs_race_df["評価"] == label_name]
                    return " ／ ".join(f"{r['競馬場']}({r['芝ダート']})" for _, r in sub.iterrows()) if not sub.empty else "該当なし"

                sc1, sc2, sc3 = st.columns(3)
                sc1.markdown(f'<div class="strategy-card gold"><div class="strategy-title">欲張らない</div><div class="strategy-desc">1〜3着のオッズが全部6倍以下</div><div class="strategy-targets">{_fmt_targets("欲張らない")}</div></div>', unsafe_allow_html=True)
                sc2.markdown(f'<div class="strategy-card"><div class="strategy-title">人気馬で流そう</div><div class="strategy-desc">3倍以下が3着以内 ＆ 3連複70倍超</div><div class="strategy-targets">{_fmt_targets("人気馬で流そう")}</div></div>', unsafe_allow_html=True)
                sc3.markdown(f'<div class="strategy-card dream"><div class="strategy-title">夢を見よう</div><div class="strategy-desc">3着以内が全部オッズ10倍以上</div><div class="strategy-targets">{_fmt_targets("夢を見よう")}</div></div>', unsafe_allow_html=True)

                sort_vs = st.radio("ランキング並び順", ["レース数", "勝ち馬平均オッズ", "単勝10倍超率(%)", "3倍以下3着内率(%)", "3連複オッズ"], horizontal=True, key="sort_venue_surf")
                col_turf, col_dirt = st.columns(2)
                for col_box, surf_name in [(col_turf, "芝"), (col_dirt, "ダート")]:
                    with col_box:
                        st.markdown(f'<div class="section-title">{surf_name}コース 競馬場別評価</div>', unsafe_allow_html=True)
                        sub_df = vs_race_df[vs_race_df["芝ダート"] == surf_name].sort_values([sort_vs, "レース数"], ascending=[False, False]).reset_index(drop=True)
                        if not sub_df.empty:
                            sub_df.insert(0, "順位", [f"{i+1}位" for i in range(len(sub_df))])
                            st.dataframe(sub_df.drop(columns=["芝ダート"]), width="stretch", height=360, hide_index=True)

# ==============================================================================
# ページ：お馬さん / ジョッキー
# ==============================================================================
elif selected_main_page == "お馬さん":
    if st.session_state.get("return_main_page"):
        if st.button("← 出馬表に戻る", key="back_from_horse_btn"):
            go_back_from_detail()
            st.rerun()
    all_horses = sorted(set(df["馬名"].dropna().unique().tolist()) | set(upcoming_df["馬名"].dropna().unique().tolist() if not upcoming_df.empty else set()))
    if all_horses:
        target_h = st.session_state.pop("selected_horse_target", None)
        col_h1, col_h2 = st.columns([1.5, 1])
        keyword = col_h1.text_input("馬名で検索", "")
        matched_horses = [h for h in all_horses if keyword.strip() in h] if keyword.strip() else all_horses
        selected_horse = col_h2.selectbox("馬を選択", matched_horses, index=matched_horses.index(target_h) if target_h in matched_horses else 0)
        h_hist = df[df["馬名"] == selected_horse].sort_values("開催日", ascending=False)
        h_up = upcoming_df[upcoming_df["馬名"] == selected_horse] if not upcoming_df.empty else pd.DataFrame()
        sire_name = h_hist["父"].replace("", np.nan).dropna().iloc[0] if (not h_hist.empty and not h_hist["父"].replace("", np.nan).dropna().empty) else (h_up["父"].iloc[0] if not h_up.empty else "")
        bms_name = h_hist["母父"].replace("", np.nan).dropna().iloc[0] if (not h_hist.empty and not h_hist["母父"].replace("", np.nan).dropna().empty) else (h_up["母父"].iloc[0] if not h_up.empty else "")
        sex_age_disp = h_hist["性齢"].replace("", np.nan).dropna().iloc[0] if (not h_hist.empty and not h_hist["性齢"].replace("", np.nan).dropna().empty) else (h_up["性齢"].iloc[0] if not h_up.empty else "")
        st.markdown(f'<div class="horse-profile-card"><span style="font-size:1.5rem;font-weight:800;color:#0f3d2e;">{selected_horse}{f"（{sex_age_disp}）" if sex_age_disp else ""}</span><div style="margin-top:6px;"><b>父：</b>{sire_name or "未登録"} ／ <b>母父：</b>{bms_name or "未登録"}</div></div>', unsafe_allow_html=True)
        if not h_up.empty:
            render_table_with_rank_borders(h_up, [("開催日", "開催日"), ("競馬場", "競馬場"), ("レース名", "レース名"), ("芝/ダ", "芝ダート"), ("距離", "距離"), ("枠", "枠番"), ("馬番", "馬番"), ("斤量", "斤量"), ("騎手名", "騎手名")])
        if not h_hist.empty:
            render_table_with_rank_borders(h_hist, [("開催日", "開催日"), ("競馬場", "競馬場"), ("レース名", "レース名"), ("着順", "着順表示"), ("人気", "人気"), ("単勝オッズ", "単勝オッズ"), ("騎手名", "騎手名"), ("斤量", "斤量"), ("上がり3F", "上がり3F")])

elif selected_main_page == "ジョッキー":
    if st.session_state.get("return_main_page"):
        if st.button("← 出馬表に戻る", key="back_from_jockey_btn"):
            go_back_from_detail()
            st.rerun()
    all_jockeys = sorted({j for j in ((df["騎手名"].tolist() if not df.empty else []) + (upcoming_df["騎手名"].tolist() if not upcoming_df.empty else [])) if str(j).strip()})
    if all_jockeys:
        target_j = st.session_state.pop("selected_jockey_target", None)
        col_j1, col_j2 = st.columns([1.5, 1])
        j_kw = col_j1.text_input("騎手名で検索", "")
        matched_j = [j for j in all_jockeys if j_kw.strip() in j] if j_kw.strip() else all_jockeys
        selected_jockey = col_j2.selectbox("騎手を選択", matched_j, index=matched_j.index(target_j) if target_j in matched_j else 0)
        j_hist = df[df["騎手名"].str.strip() == selected_jockey].copy() if not df.empty else pd.DataFrame()
        st.markdown(f'<div class="jockey-profile-card"><span style="font-size:1.5rem;font-weight:800;color:#0f3d2e;">{selected_jockey} 騎手</span></div>', unsafe_allow_html=True)
        if not j_hist.empty:
            st.dataframe(summarize_group(j_hist, ["競馬場"]), width="stretch", hide_index=True)

# ==============================================================================
# ページ：もし買っていたら...
# ==============================================================================
elif selected_main_page == "もし買っていたら...":
    sub_input, sub_check, sub_rank = st.tabs(["印・買い目入力", "収支・結果照合", "友達ランキング"])

    with sub_input:
        if upcoming_df.empty:
            st.info("出馬表（upcoming_entries.csv）がありません。")
        else:
            p_col, g_col, r_col = st.columns([1.1, 1.2, 2.2])
            player_name = p_col.text_input("プレイヤー名", value="自分", key="shared_player_name")
            current_author = player_name.strip() or "自分"
            grade_filter_up = g_col.multiselect("グレードで絞り込み", GRADE_OPTIONS, default=[], key="up_grade_filter")

            up_view = upcoming_df.copy()
            if grade_filter_up:
                up_view = up_view[up_view["グレード区分"].isin(grade_filter_up)]

            if up_view.empty:
                st.warning("選択したグレードに該当するレースがありません。")
            else:
                up_view["レース表示名"] = up_view["開催日"] + " | " + up_view["競馬場"] + " | " + up_view["レース名"] + " (" + up_view["race_id"] + ")"
                race_labels = up_view["レース表示名"].unique().tolist()
                sel_race_lbl = r_col.selectbox("レースを選択", race_labels, key="up_race_selector")

                r_entries = up_view[up_view["レース表示名"] == sel_race_lbl].copy()
                r_id = str(r_entries["race_id"].iloc[0])
                r_meta = r_entries.iloc[0]
                start_time = str(r_meta.get("発走時刻", "")).strip() or "時刻未定"
                grade_txt = r_meta.get("グレード区分") or r_meta.get("グレード") or ""

                st.markdown(
                    f"""
                    <div class="race-info-banner">
                        <div class="race-info-title">{r_meta['レース名']} {f'[{grade_txt}]' if grade_txt else ''}</div>
                        <div class="race-info-meta">
                            開催日：<b>{r_meta['開催日']}</b> ／ 発走：<b>{start_time}</b> ／
                            場所：<b>{r_meta['競馬場']}</b> ／ コース：<b>{r_meta['芝ダート']} {r_meta['距離']}m</b>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                snapshots = get_race_odds_snapshots(odds_history_store, r_id)
                latest_odds_map: dict[str, str] = {}
                prev_odds_map: dict[str, str] = {}
                latest_fetched_at = "未取得"
                if snapshots:
                    latest_snap = snapshots[-1]
                    latest_fetched_at = str(latest_snap.get("fetched_at", "取得済"))
                    latest_odds_map = {str(k): str(v) for k, v in (latest_snap.get("odds") or {}).items()}
                    if len(snapshots) >= 2:
                        prev_odds_map = {str(k): str(v) for k, v in (snapshots[-2].get("odds") or {}).items()}

                with st.expander(f"10分ごとオッズ履歴（最終取得：{latest_fetched_at} / {len(snapshots)}回分）", expanded=False):
                    if snapshots:
                        hist_rows = []
                        for s in snapshots[-12:]:
                            row_d = {"取得時刻": s.get("fetched_at", "")}
                            for k, v in (s.get("odds") or {}).items():
                                row_d[f"{k}番"] = v
                            hist_rows.append(row_d)
                        st.dataframe(pd.DataFrame(hist_rows), width="stretch", hide_index=True)
                    else:
                        st.info("odds_history.json にこのレースの10分ごとオッズ履歴がまだありません。")

                past_cond = df.copy()
                sanren_map = get_sanrenpuku_odds_map(payouts_store)
                if not past_cond.empty:
                    if r_meta["競馬場"]:
                        past_cond = past_cond[past_cond["競馬場"] == r_meta["競馬場"]]
                    if r_meta["芝ダート"]:
                        past_cond = past_cond[past_cond["芝ダート"] == r_meta["芝ダート"]]
                    if pd.notna(r_meta["距離"]):
                        past_cond = past_cond[past_cond["距離"] == r_meta["距離"]]

                p1, p2, p3, p4 = st.columns(4)
                if past_cond.empty:
                    p1.metric("1着オッズ10倍超率", "-")
                    p2.metric("3連複70倍超率", "-")
                    p3.metric("最高枠勝率", "-")
                    p4.metric("1人気勝率", "-")
                else:
                    winners = past_cond[past_cond["着順"] == 1]
                    over10_rate = (winners["単勝オッズ"] > 10.0).mean() * 100 if not winners.empty else np.nan
                    rids_cond = [str(x) for x in past_cond["race_id"].unique() if str(x).strip()]
                    s_vals = [sanren_map[k] for k in rids_cond if k in sanren_map]
                    over70_rate = (np.mean([v > 70.0 for v in s_vals]) * 100) if s_vals else np.nan
                    w_win = past_cond.dropna(subset=["枠番"]).groupby("枠番")["1着"].mean() * 100
                    pop_win = past_cond.dropna(subset=["人気"]).groupby("人気")["1着"].mean() * 100
                    p1.metric("1着オッズ10倍超率", f"{over10_rate:.1f}%" if pd.notna(over10_rate) else "-")
                    p2.metric("3連複70倍超率", f"{over70_rate:.1f}%" if pd.notna(over70_rate) else "-")
                    p3.metric("最高枠勝率", f"{int(w_win.idxmax())}枠 ({w_win.max():.1f}%)" if not w_win.empty else "-")
                    p4.metric("1人気勝率", f"{pop_win.get(1, np.nan):.1f}%" if 1 in pop_win.index else "-")

                    st_c1, st_c2 = st.columns(2)
                    with st_c1:
                        st.dataframe(pd.DataFrame({"枠番": w_win.index.astype(int), "勝率(%)": w_win.round(1).values}), width="stretch", hide_index=True, height=200)
                    with st_c2:
                        st.dataframe(pd.DataFrame({"人気": pop_win.index.astype(int), "勝率(%)": pop_win.round(1).values}).head(8), width="stretch", hide_index=True, height=200)

                past_horses_set = set(df["馬名"].dropna().str.strip().tolist()) if not df.empty and "馬名" in df.columns else set()
                col_widths = [0.48, 0.48, 2.35, 0.85, 1.0, 0.62, 0.88, 1.25, 0.95, 0.95, 1.8]
                h_cols = st.columns(col_widths)
                for col_obj, title in zip(h_cols, ["枠", "馬番", "馬名（性齢）", "印", "騎手名", "斤量", "最新オッズ", "前走", "父", "母父", "メモ"]):
                    col_obj.markdown(f'<div class="unified-head">{title}</div>', unsafe_allow_html=True)

                marks_summary = {}
                race_comments = comments_store.get(r_id, {})
                rendered_horse_labels = []

                for row_i, (_, r) in enumerate(r_entries.iterrows()):
                    uma_num_str = str(int(r["馬番"])) if pd.notna(r["馬番"]) else "-"
                    uma_name = str(r["馬名"]).strip()
                    sex_age = str(r.get("性齢", "")).strip()
                    uma_label = f"{uma_name}（{sex_age}）" if sex_age else uma_name
                    jockey_name = str(r.get("騎手名", "")).strip()
                    mark_key = f"unified_mark_{r_id}_{current_author}_{row_i}_{uma_name}"
                    row_bg = get_mark_row_bg(st.session_state.get(mark_key, "無印"))

                    cur_odds = latest_odds_map.get(uma_num_str, "-")
                    prev_odds = prev_odds_map.get(uma_num_str)
                    diff_txt = ""
                    try:
                        if prev_odds is not None and cur_odds != "-":
                            diff = float(cur_odds) - float(prev_odds)
                            if abs(diff) >= 0.1:
                                diff_txt = f" ({diff:+.1f})"
                    except ValueError:
                        pass

                    r_cols = st.columns(col_widths)
                    r_cols[0].markdown(f'<div class="unified-row" style="background:{row_bg};">{render_waku_split_html(r.get("枠番", np.nan))}</div>', unsafe_allow_html=True)
                    r_cols[1].markdown(f'<div class="unified-row unified-cell-txt" style="background:{row_bg};font-weight:700;">{uma_num_str}</div>', unsafe_allow_html=True)

                    has_horse_hist = uma_name in past_horses_set
                    horse_btn_label = uma_label if has_horse_hist else f"{uma_label}（未登録）"
                    rendered_horse_labels.append(horse_btn_label)
                    if r_cols[2].button(horse_btn_label, key=f"u_horse_jump_{r_id}_{row_i}_{uma_name}", disabled=not has_horse_hist, width="stretch"):
                        jump_to_horse(uma_name, return_race_label=sel_race_lbl)
                        st.rerun()

                    chosen_mark = r_cols[3].selectbox("印", MARK_OPTIONS, key=mark_key, label_visibility="collapsed")
                    if chosen_mark != "無印":
                        marks_summary[uma_name] = chosen_mark

                    if jockey_name:
                        if r_cols[4].button(jockey_name, key=f"u_jockey_jump_{r_id}_{row_i}_{jockey_name}", width="stretch"):
                            jump_to_jockey(jockey_name, return_race_label=sel_race_lbl)
                            st.rerun()
                    else:
                        r_cols[4].markdown(f'<div class="unified-row unified-cell-txt" style="background:{row_bg};">-</div>', unsafe_allow_html=True)

                    r_cols[5].markdown(f'<div class="unified-row unified-cell-txt" style="background:{row_bg};">{r.get("斤量", "")}</div>', unsafe_allow_html=True)
                    r_cols[6].markdown(f'<div class="unified-row unified-cell-txt" style="background:{row_bg};font-weight:700;">{cur_odds}{diff_txt}</div>', unsafe_allow_html=True)
                    r_cols[7].markdown(f'<div class="unified-row unified-cell-txt" style="background:{row_bg};">{prev_race_map.get(uma_name, "-")}</div>', unsafe_allow_html=True)
                    r_cols[8].markdown(f'<div class="unified-row unified-cell-txt" style="background:{row_bg};">{r.get("父", "")}</div>', unsafe_allow_html=True)
                    r_cols[9].markdown(f'<div class="unified-row unified-cell-txt" style="background:{row_bg};">{r.get("母父", "")}</div>', unsafe_allow_html=True)

                    c_key = f"horse_comment_{r_id}_{current_author}_{row_i}_{uma_name}"
                    saved_c = race_comments.get(uma_name, {}).get(current_author, "")
                    def _on_c(rid=r_id, hn=uma_name, au=current_author, k=c_key):
                        save_horse_comment(rid, hn, au, st.session_state.get(k, ""))
                    r_cols[10].text_input("メモ", value=saved_c, key=c_key, on_change=_on_c, label_visibility="collapsed")

                apply_gold_style_to_horse_buttons(rendered_horse_labels)

                horse_choices = [f"{int(r['馬番'])}: {r['馬名']}" for _, r in r_entries.iterrows() if pd.notna(r["馬番"])]
                draft_bets = []
                for idx in range(st.session_state.bet_rows_count):
                    b1, b2, b3, b4 = st.columns([1.15, 1.25, 1.2, 1.1])
                    row_bet_type = b1.selectbox("券種", BET_TYPES, key=f"bet_type_{r_id}_{idx}")
                    row_buy_method = "単式" if row_bet_type in ("単勝", "複勝") else b2.selectbox("買い方", BUY_METHODS, key=f"bet_method_{r_id}_{idx}")
                    row_stake = b3.number_input("1点金額(円)", min_value=100, max_value=100000, value=100, step=100, key=f"bet_stake_{r_id}_{idx}")
                    picked_box = st.multiselect("馬番選択", horse_choices, key=f"bet_box_{r_id}_{idx}")
                    box_nums = sorted(set(int(x.split(":")[0]) for x in picked_box))
                    combos = generate_ticket_combos(row_bet_type, row_buy_method, box_nums, [], [], [], [], [])
                    row_cost = len(combos) * int(row_stake)
                    b4.metric("点数 / 金額", f"{len(combos)}点 / {row_cost:,}円")
                    draft_bets.append({"bet_type": row_bet_type, "buy_method": row_buy_method, "nums": box_nums, "combos": [list(c) for c in combos], "stake": int(row_stake), "points": len(combos)})
                if st.button("この印と仮想馬券を登録する", type="primary", key=f"save_bets_btn_{r_id}"):
                    valid_drafts = [d for d in draft_bets if d["points"] > 0]
                    if valid_drafts:
                        bet_list = bets_store.get("bets", [])
                        for d in valid_drafts:
                            bet_list.append({"player": current_author, "race_id": r_id, "開催日": r_meta["開催日"], "競馬場": r_meta["競馬場"], "レース名": r_meta["レース名"], **d, "marks": marks_summary})
                        bets_store["bets"] = bet_list
                        save_json(BETS_PATH, bets_store)
                        st.success(f"{current_author} さんの仮想馬券を登録しました！")

    with sub_check:
        bet_list = bets_store.get("bets", [])
        if not bet_list:
            st.info("まだ仮想馬券が登録されていません。")
        else:
            calc_rows = []
            settled_stake = 0
            settled_return = 0
            for idx, b in enumerate(bet_list):
                rid = b["race_id"]
                rp = payouts_store.get(rid, {}).get("payouts", {})
                r_res = df[df["race_id"] == rid] if ("race_id" in df.columns and not df.empty) else pd.DataFrame()
                status, inv, ret = calc_bet_payout(b, rp, r_res)
                if ret is None:
                    ret_disp, profit_disp = "未確定", "未確定"
                else:
                    settled_stake += inv
                    settled_return += ret
                    ret_disp, profit_disp = f"{ret:,}円", f"{ret - inv:+,}円"
                calc_rows.append({
                    "No": idx + 1, "プレイヤー": b["player"], "開催日": b.get("開催日", ""),
                    "レース名": b.get("レース名", rid), "券種・買い方": format_bet_summary_text(b),
                    "状態": status, "投資額": f"{inv:,}円", "回収金額": ret_disp, "収支": profit_disp,
                })
            st.dataframe(pd.DataFrame(calc_rows), width="stretch", height=360, hide_index=True)
            s1, s2, s3 = st.columns(3)
            s1.metric("確定分 投資合計", f"{settled_stake:,}円")
            s2.metric("確定分 回収合計", f"{settled_return:,}円")
            s3.metric("確定分 回収率", f"{settled_return / settled_stake * 100:.1f}%" if settled_stake else "-")
            
            st.markdown("---")
            default_reset_name = st.session_state.get("shared_player_name", "自分")
            rst_c1, rst_c2 = st.columns(2)
            with rst_c1:
                my_target = st.text_input(
                    "リセット対象のプレイヤー名（自分の名前）",
                    value=default_reset_name,
                    key="reset_my_name",
                )
                if st.button("自分の登録データのみリセットする"):
                    target_clean = my_target.strip()
                    remaining = [
                        b for b in bet_list
                        if b.get("player", "").strip() != target_clean
                    ]
                    deleted_cnt = len(bet_list) - len(remaining)
                    if deleted_cnt == 0:
                        st.warning(f"「{target_clean}」さんの登録データが見つかりませんでした。")
                    else:
                        save_json(BETS_PATH, {"bets": remaining})
                        st.success(f"「{target_clean}」さんの登録データ（{deleted_cnt}件）を削除しました。")
                        st.rerun()

            with rst_c2:
                owner_pw = st.text_input(
                    "オーナー専用：全員分の全削除パスワード",
                    type="password",
                    key="owner_reset_pw",
                )
                if st.button("全員の登録データをすべて削除（オーナー専用）"):
                    if owner_pw == OWNER_PASSWORD:
                        save_json(BETS_PATH, {"bets": []})
                        st.success("全員分の登録データをすべて削除しました。")
                        st.rerun()
                    else:
                        st.error("オーナーパスワードが違います。")


    with sub_rank:
        bet_list = bets_store.get("bets", [])
        rank_rows = []
        for b in bet_list:
            rid = b["race_id"]
            rp = payouts_store.get(rid, {}).get("payouts", {})
            r_res = df[df["race_id"] == rid] if ("race_id" in df.columns and not df.empty) else pd.DataFrame()
            status, inv, ret = calc_bet_payout(b, rp, r_res)
            if ret is not None:
                rank_rows.append({"プレイヤー": b["player"], "投資額": inv, "回収額": ret, "的中": 1 if ret > 0 else 0, "レース数": 1})
        if not rank_rows:
            st.info("結果確定済みの仮想馬券がまだありません。")
        else:
            board = pd.DataFrame(rank_rows).groupby("プレイヤー").agg(参加数=("レース数", "sum"), 的中数=("的中", "sum"), 総投資額=("投資額", "sum"), 総回収額=("回収額", "sum")).reset_index()
            board["収支(円)"] = board["総回収額"] - board["総投資額"]
            board["回収率(%)"] = (board["総回収額"] / board["総投資額"] * 100).round(1)
            st.dataframe(board.sort_values(["回収率(%)", "収支(円)"], ascending=[False, False]).reset_index(drop=True), width="stretch", hide_index=True)

# ==============================================================================
# ページ：今週の川田さん（名称未設定.txt から復元）
# ==============================================================================
elif selected_main_page == "今週の川田さん":
    avatar_html = get_kawada_image_html()
    st.markdown(
        f"""
        <div class="kawada-hero">
            {avatar_html}
            <div>
                <div class="kawada-tag">JOCKEY KING</div>
                <div class="kawada-name">川田 将雅（Yuga Kawada） のデータルーム</div>
                <div class="kawada-quote">「馬の力を信じ、ただ真っ直ぐ勝利へ導くのみ」 — 今週も川田から目が離せない</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    kawada_df = df[df["騎手名"].str.contains("川田", na=False)] if not df.empty else pd.DataFrame()

    sub_up_k, sub_cond_k, sub_anger_k = st.tabs([
        "今週の騎乗予定",
        "川田将雅 条件別成績",
        "川田の怒りゲージ",
    ])

    with sub_up_k:
        st.caption("枠順発表後に `python3 fetch_race.py` のモード3を実行すると、今週の川田騎手の騎乗予定が一括で入ります。")
        if upcoming_df.empty:
            st.info("出馬表データ（upcoming_entries.csv）がまだありません。")
        else:
            kawada_up = upcoming_df[upcoming_df["騎手名"].str.contains("川田", na=False)]
            if kawada_up.empty:
                st.info("現在登録されている出馬表の中に川田騎手の騎乗予定がありません。")
            else:
                render_table_with_rank_borders(
                    kawada_up,
                    [
                        ("開催日", "開催日"),
                        ("競馬場", "競馬場"),
                        ("レース名", "レース名"),
                        ("グレード", "グレード"),
                        ("芝/ダ", "芝ダート"),
                        ("距離", "距離"),
                        ("枠", "枠番"),
                        ("馬番", "馬番"),
                        ("馬名", "馬名"),
                        ("性齢", "性齢"),
                        ("斤量", "斤量"),
                        ("調教師", "調教師"),
                        ("父", "父"),
                        ("母父", "母父"),
                    ],
                )

    with sub_cond_k:
        if kawada_df.empty:
            st.info("保存されている過去データに川田騎手の騎乗記録がまだありません。")
        else:
            k_start_d, k_end_d = render_period_filter(kawada_df, "kawada_period")
            kawada_period_df = filter_by_date_range(kawada_df, k_start_d, k_end_d)

            if kawada_period_df.empty:
                st.info("指定した時期に該当する川田騎手の騎乗データがありません。")
            else:
                valid_k = kawada_period_df.dropna(subset=["着順"])
                tot_k = len(valid_k)
                wk = valid_k["1着"].sum()
                pk = valid_k["3着内"].sum()
                reck = valid_k["単勝払戻"].sum() / tot_k * 100 if tot_k else 0.0

                km1, km2, km3, km4 = st.columns(4)
                km1.metric("騎乗数（対象期間内）", f"{tot_k} 戦")
                km2.metric("勝率", f"{wk / tot_k * 100:.1f}%" if tot_k else "-")
                km3.metric("複勝率（3着内）", f"{pk / tot_k * 100:.1f}%" if tot_k else "-")
                km4.metric("単勝回収率", f"{reck:.1f}%" if tot_k else "-")

                kv_df = summarize_group(kawada_period_df, ["競馬場"]).sort_values("勝率(%)", ascending=False)
                kd_df = summarize_group(kawada_period_df, ["芝ダート", "距離"]).sort_values(["芝ダート", "距離"])

                kt1, kt2 = st.columns(2)
                with kt1:
                    st.markdown('<div class="section-title">競馬場別の成績</div>', unsafe_allow_html=True)
                    st.dataframe(kv_df, width="stretch", height=300, hide_index=True)
                with kt2:
                    st.markdown('<div class="section-title">コース・距離別の成績</div>', unsafe_allow_html=True)
                    st.dataframe(kd_df, width="stretch", height=300, hide_index=True)

                st.markdown('<div class="section-title">川田将雅 成績一覧</div>', unsafe_allow_html=True)
                k_simple = kawada_period_df.sort_values("開催日", ascending=False).copy()
                k_simple["馬名表示"] = np.where(
                    k_simple["性齢"] != "",
                    k_simple["馬名"] + "（" + k_simple["性齢"] + "）",
                    k_simple["馬名"],
                )
                render_table_with_rank_borders(
                    k_simple,
                    [
                        ("開催日", "開催日"),
                        ("競馬場", "競馬場"),
                        ("レース名", "レース名"),
                        ("芝/ダ", "芝ダート"),
                        ("距離", "距離"),
                        ("馬場", "馬場状態"),
                        ("着順", "着順表示"),
                        ("人気", "人気"),
                        ("単勝オッズ", "単勝オッズ"),
                        ("馬名（性齢）", "馬名表示"),
                        ("上がり3F", "上がり3F"),
                    ],
                )

    with sub_anger_k:
        streak = calc_jockey_winless_streak(kawada_df) if not kawada_df.empty else 0
        pct = min(streak, 5) * 20
        face_html = get_face_display_html(streak)

        if streak >= 5:
            panel_bg = "linear-gradient(135deg, #450a0a 0%, #991b1b 100%)"
            border_col = "#ef4444"
            text_col = "#ffffff"
            badge_bg = "#fef08a"
            badge_fg = "#991b1b"
            mood_label = "怒り"
            headline = "怒りの川田"
            fill_grad = "linear-gradient(0deg, #f97316, #ef4444, #ff0000)"
        elif streak >= 3:
            panel_bg = "linear-gradient(135deg, #1e293b 0%, #334155 100%)"
            border_col = "#cbd5e1"
            text_col = "#f8fafc"
            badge_bg = "#e2e8f0"
            badge_fg = "#0f172a"
            mood_label = "真顔"
            headline = "顔から笑顔が消えた"
            fill_grad = "linear-gradient(0deg, #eab308, #f97316)"
        else:
            panel_bg = "linear-gradient(135deg, #064e3b 0%, #047857 100%)"
            border_col = "#34d399"
            text_col = "#ffffff"
            badge_bg = "#fef3c7"
            badge_fg = "#065f46"
            mood_label = "ニコニコ"
            headline = "調子がいいぞ！"
            fill_grad = "linear-gradient(0deg, #34d399, #a3e635)"

        left_face, right_gauge = st.columns([1, 1.4])
        with left_face:
            st.markdown(
                f'<div class="face-box" style="border:3px solid {border_col};">{face_html}</div>',
                unsafe_allow_html=True,
            )
        with right_gauge:
            st.markdown(
                f"""
                <div class="gauge-panel" style="background:{panel_bg}; border:3px solid {border_col}; color:{text_col};">
                    <div class="anger-mood-badge" style="background:{badge_bg}; color:{badge_fg};">{mood_label}</div>
                    <div class="gauge-body-row">
                        <div class="gauge-info-col">
                            <div class="anger-title">{headline}</div>
                        </div>
                        <div class="anger-meter-wrap-v">
                            <div class="anger-meter-fill-v" style="height:{pct}%; background:{fill_grad};"></div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
