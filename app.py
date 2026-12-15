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
BANNER_HORSE_PATH = Path("S__5603334.jpg")
JST = ZoneInfo("Asia/Tokyo")

SITE_TITLE = "人生を豊かに"
OWNER_PASSWORD = "hiroki"
MARK_OPTIONS = ["無印", "◎", "○", "▲", "△", "★"]
BET_TYPES = ["単勝", "複勝", "馬連", "ワイド", "3連複", "3連単"]
BUY_METHODS = ["ボックス", "流し", "フォーメーション"]
MAIN_PAGES = ["予想", "お馬さん", "ジョッキー", "もし買っていたら...", "今週の川田さん"]
PRED_SUBPAGES = ["騎手", "通過順・上がり", "人気", "血統", "競馬場・芝ダート別"]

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

# ==============================================================================
# カスタムCSS（英数字 Century / 日本語 ヒラギノ明朝・PC/スマホ両対応）
# ==============================================================================
st.markdown(
    """
    <style>
    html, body, .stApp, [class*="css"], button, input, select, textarea,
    div[data-testid="stMarkdownContainer"], div[data-testid="stMetric"],
    .stTabs [data-baseweb="tab"] {
        font-family: "Century", "Century Schoolbook", "Hiragino Mincho ProN", "Hiragino Mincho Pro", "Yu Mincho", serif !important;
    }
    .stApp {
        background-color: #f4f7f5;
    }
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
    .hero-title {
        font-size: 1.85rem;
        font-weight: 800;
        letter-spacing: 0.05em;
        margin: 0;
        color: #ffffff;
    }
    .hero-sub {
        font-size: 0.9rem;
        color: #d8ebe2;
        margin-top: 6px;
    }
    .hero-horse-line {
        height: 92px;
        width: auto;
        max-width: 240px;
        object-fit: contain;
        filter: drop-shadow(0 2px 6px rgba(0, 0, 0, 0.25));
        flex-shrink: 0;
    }
    div[data-testid="stRadio"][role="radiogroup"] {
        background-color: #e6eee9;
        padding: 6px 10px;
        border-radius: 12px;
        margin-bottom: 12px;
    }
    div[data-testid="stRadio"] > div {
        flex-wrap: wrap;
        gap: 8px;
    }
    div[data-testid="stRadio"] label {
        background-color: transparent;
        padding: 6px 14px !important;
        border-radius: 8px !important;
        font-weight: 700 !important;
        color: #1e3a2f !important;
        cursor: pointer;
    }
    div[data-testid="stRadio"] label:has(input:checked) {
        background-color: #1b5e43 !important;
        color: #ffffff !important;
    }
    .section-title {
        font-size: 1.05rem;
        font-weight: 700;
        color: #0f3d2e;
        border-left: 5px solid #d4af37;
        padding-left: 10px;
        margin-top: 10px;
        margin-bottom: 10px;
    }
    .strategy-card {
        background: #ffffff;
        border: 1px solid #cbd5e1;
        border-top: 4px solid #1b5e43;
        border-radius: 10px;
        padding: 12px 14px;
        margin-bottom: 10px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.04);
        min-height: 118px;
    }
    .strategy-card.gold {
        border-top-color: #d4af37;
        background: linear-gradient(180deg, #fffdf5 0%, #ffffff 100%);
    }
    .strategy-card.dream {
        border-top-color: #2563eb;
        background: linear-gradient(180deg, #eff6ff 0%, #ffffff 100%);
    }
    .strategy-title {
        font-size: 1.02rem;
        font-weight: 800;
        color: #0f3d2e;
        margin-bottom: 4px;
    }
    .strategy-desc {
        font-size: 0.78rem;
        color: #475569;
        margin-bottom: 6px;
    }
    .strategy-targets {
        font-size: 0.88rem;
        font-weight: 700;
        color: #1e293b;
        line-height: 1.45;
    }
    .horse-profile-card {
        background: linear-gradient(135deg, #ffffff 0%, #eef5f1 100%);
        border-left: 6px solid #1b5e43;
        border-radius: 12px;
        padding: 16px 22px;
        margin-bottom: 14px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.05);
    }
    .jockey-profile-card {
        background: linear-gradient(135deg, #ffffff 0%, #fdfaf0 100%);
        border-left: 6px solid #d4af37;
        border-radius: 12px;
        padding: 16px 22px;
        margin-bottom: 14px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.05);
    }
    .waku-split {
        display: inline-flex;
        width: 38px;
        height: 22px;
        border-radius: 4px;
        overflow: hidden;
        border: 1px solid #64748b;
        vertical-align: middle;
        box-shadow: 0 1px 2px rgba(0,0,0,0.12);
    }
    .waku-left {
        width: 48%;
        height: 100%;
    }
    .waku-right {
        width: 52%;
        height: 100%;
        background: #ffffff;
        color: #111827;
        font-weight: 800;
        font-size: 0.82rem;
        display: flex;
        align-items: center;
        justify-content: center;
    }
    .entry-html-table {
        width: 100%;
        border-collapse: separate;
        border-spacing: 0;
        background: #ffffff;
        border-radius: 10px;
        overflow: hidden;
        font-size: 0.9rem;
        margin-bottom: 12px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.04);
    }
    .entry-html-table th {
        background: #e9f1ec;
        color: #0f3d2e;
        font-weight: 700;
        padding: 8px 10px;
        text-align: left;
        border-bottom: 2px solid #cbd5e1;
    }
    .entry-html-table td {
        padding: 7px 10px;
        border-bottom: 1px solid #eef2f6;
        color: #1e293b;
    }
    .entry-html-table tr.rank-1 td {
        background-color: #fffbeb;
        border-top: 2px solid #d4af37;
        border-bottom: 2px solid #d4af37;
        font-weight: 700;
    }
    .entry-html-table tr.rank-1 td:first-child {
        border-left: 4px solid #d4af37;
    }
    .entry-html-table tr.rank-1 td:last-child {
        border-right: 4px solid #d4af37;
    }
    .entry-html-table tr.rank-2 td {
        background-color: #f8fafc;
        border-top: 2px solid #94a3b8;
        border-bottom: 2px solid #94a3b8;
        font-weight: 700;
    }
    .entry-html-table tr.rank-2 td:first-child {
        border-left: 4px solid #94a3b8;
    }
    .entry-html-table tr.rank-2 td:last-child {
        border-right: 4px solid #94a3b8;
    }
    .entry-html-table tr.rank-3 td {
        background-color: #fff7ed;
        border-top: 2px solid #b87333;
        border-bottom: 2px solid #b87333;
        font-weight: 700;
    }
    .entry-html-table tr.rank-3 td:first-child {
        border-left: 4px solid #b87333;
    }
    .entry-html-table tr.rank-3 td:last-child {
        border-right: 4px solid #b87333;
    }
    .unified-head {
        background: #e9f1ec;
        color: #0f3d2e;
        font-weight: 700;
        font-size: 0.85rem;
        padding: 7px 6px;
        border-bottom: 2px solid #cbd5e1;
        border-radius: 6px 6px 0 0;
        white-space: nowrap;
    }
    .unified-row {
        padding: 4px 6px;
        border-bottom: 1px solid #e2e8f0;
        border-radius: 4px;
        min-height: 38px;
        display: flex;
        align-items: center;
    }
    .unified-cell-txt {
        font-size: 0.88rem;
        color: #1e293b;
    }

    /* 共有コメント表示チップ */
    .shared-comment-box {
        background: #f8fafc;
        border-left: 3px solid #d4af37;
        border-radius: 6px;
        padding: 4px 8px;
        margin-top: 3px;
        font-size: 0.8rem;
        color: #1e293b;
        line-height: 1.4;
    }
    .comment-author-tag {
        display: inline-block;
        background: #0f3d2e;
        color: #fef3c7;
        font-weight: 700;
        font-size: 0.72rem;
        padding: 1px 6px;
        border-radius: 4px;
        margin-right: 5px;
    }

    .bet-slot-card {
        background: #ffffff;
        border: 1px solid #dce6e0;
        border-left: 4px solid #1b5e43;
        border-radius: 10px;
        padding: 10px 14px;
        margin-bottom: 8px;
        box-shadow: 0 1px 4px rgba(0,0,0,0.04);
    }
    .bet-summary-chip {
        background: #f8fafc;
        border: 1px dashed #94a3b8;
        border-radius: 8px;
        padding: 6px 10px;
        margin-top: 6px;
        font-size: 0.83rem;
        color: #334155;
    }
    .win-ticket-card {
        background: linear-gradient(135deg, #fffdf5 0%, #fef3c7 55%, #ecfdf5 100%);
        border: 2px solid #d4af37;
        border-left: 7px solid #15803d;
        border-radius: 12px;
        padding: 12px 16px;
        margin-bottom: 10px;
        box-shadow: 0 4px 12px rgba(212, 175, 55, 0.22);
    }
    .win-badge {
        display: inline-block;
        background: #15803d;
        color: #ffffff;
        font-weight: 800;
        font-size: 0.78rem;
        padding: 2px 10px;
        border-radius: 999px;
        border: 1px solid #d4af37;
        margin-right: 8px;
    }
    .win-amount {
        font-size: 1.15rem;
        font-weight: 900;
        color: #0f3d2e;
    }
    .kawada-hero {
        background: linear-gradient(135deg, #111827 0%, #1f2937 50%, #7c2d12 100%);
        border: 2px solid #f59e0b;
        border-radius: 16px;
        padding: 18px 24px;
        margin-bottom: 16px;
        display: flex;
        align-items: center;
        gap: 22px;
        color: #ffffff;
        box-shadow: 0 6px 18px rgba(0,0,0,0.18);
    }
    .kawada-avatar {
        width: 110px;
        height: 110px;
        border-radius: 50%;
        border: 3px solid #f59e0b;
        object-fit: cover;
        background: radial-gradient(circle at 30% 30%, #fbbf24, #b45309);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 3.2rem;
        flex-shrink: 0;
        box-shadow: 0 4px 12px rgba(245, 158, 11, 0.4);
    }
    .kawada-tag {
        background: #f59e0b;
        color: #111827;
        font-weight: 800;
        font-size: 0.78rem;
        padding: 3px 10px;
        border-radius: 999px;
        display: inline-block;
        margin-bottom: 6px;
    }
    .kawada-name {
        font-size: 1.55rem;
        font-weight: 900;
        letter-spacing: 0.06em;
        color: #fef3c7;
    }
    .kawada-quote {
        font-size: 0.92rem;
        color: #fde68a;
        margin-top: 6px;
        font-style: italic;
    }
    .face-box {
        background: #ffffff;
        border-radius: 18px;
        padding: 14px;
        display: flex;
        align-items: center;
        justify-content: center;
        min-height: 360px;
        box-shadow: 0 6px 18px rgba(0,0,0,0.08);
    }
    .face-box img {
        width: 100%;
        max-height: 350px;
        object-fit: contain;
        border-radius: 12px;
    }
    .face-emoji-big {
        font-size: 11rem;
        line-height: 1.1;
        user-select: none;
    }
    .gauge-panel {
        border-radius: 18px;
        padding: 24px 28px;
        min-height: 360px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        box-shadow: 0 6px 18px rgba(0,0,0,0.1);
    }
    .gauge-body-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 24px;
        margin-top: 8px;
    }
    .gauge-info-col {
        flex: 1;
    }
    .anger-mood-badge {
        display: inline-block;
        width: fit-content;
        padding: 6px 18px;
        border-radius: 999px;
        font-weight: 900;
        font-size: 1.05rem;
        letter-spacing: 0.06em;
        margin-bottom: 10px;
    }
    .anger-title {
        font-size: 2rem;
        font-weight: 900;
        margin: 4px 0 12px 0;
        letter-spacing: 0.03em;
    }
    .anger-meter-wrap-v {
        width: 64px;
        height: 230px;
        background: rgba(15, 23, 42, 0.85);
        border-radius: 999px;
        padding: 6px;
        border: 2px solid rgba(255, 255, 255, 0.38);
        display: flex;
        flex-direction: column;
        justify-content: flex-end;
        align-items: center;
        flex-shrink: 0;
        box-shadow: inset 0 2px 8px rgba(0,0,0,0.55);
    }
    .anger-meter-fill-v {
        width: 100%;
        border-radius: 999px;
        transition: height 0.4s ease;
    }
    div[data-testid="stMetric"] {
        background-color: #ffffff;
        border: 1px solid #dce6e0;
        border-top: 3px solid #1b5e43;
        padding: 10px 12px;
        border-radius: 10px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.03);
    }
    div[data-testid="stMetric"] [data-testid="stMetricLabel"] {
        font-size: 0.78rem !important;
    }
    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        font-size: 1.12rem !important;
        white-space: nowrap !important;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        background-color: #e6eee9;
        padding: 6px;
        border-radius: 10px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 8px 16px;
        font-weight: 700;
        color: #1e3a2f;
    }
    .stTabs [aria-selected="true"] {
        background-color: #1b5e43 !important;
        color: #ffffff !important;
    }
    /* レース切替用のコンパクトサブタブ */
    .race-subtabs [data-baseweb="tab-list"] {
        gap: 4px;
        background-color: #f1f5f9;
        padding: 4px 6px;
        border-radius: 8px;
        border: 1px solid #cbd5e1;
        flex-wrap: wrap;
    }
    .race-subtabs [data-baseweb="tab"] {
        padding: 4px 10px !important;
        font-size: 0.8rem !important;
        font-weight: 700 !important;
        border-radius: 6px !important;
        min-height: 30px !important;
    }
    .race-subtabs [aria-selected="true"] {
        background-color: #0f3d2e !important;
        color: #fef3c7 !important;
    }

    div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
        font-size: 1.05rem !important;
        font-weight: 800 !important;
        min-height: 36px !important;
        padding-left: 6px !important;
        padding-right: 4px !important;
    }
    div[data-testid="stSelectbox"] span {
        font-size: 1.05rem !important;
        font-weight: 800 !important;
        line-height: 1.25 !important;
    }
    ul[data-testid="stSelectboxVirtualDropdown"] li {
        font-size: 1.1rem !important;
        font-weight: 800 !important;
        padding-top: 6px !important;
        padding-bottom: 6px !important;
    }

    @media (max-width: 768px) {
        .hero-banner {
            padding: 14px 16px;
            gap: 10px;
        }
        .hero-title {
            font-size: 1.38rem;
        }
        .hero-sub {
            font-size: 0.8rem;
        }
        .hero-horse-line {
            height: 60px;
            max-width: 145px;
        }
        .entry-html-table {
            display: block;
            overflow-x: auto;
            white-space: nowrap;
        }
        .kawada-hero {
            padding: 14px 16px;
            gap: 14px;
        }
        .kawada-avatar {
            width: 74px;
            height: 74px;
            font-size: 2.2rem;
        }
        .kawada-name {
            font-size: 1.2rem;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# 初期値＆ウィジェット描画前でのページ予約反映
if "main_page_radio" not in st.session_state:
    st.session_state["main_page_radio"] = "もし買っていたら..."
if "pred_subpage_radio" not in st.session_state:
    st.session_state["pred_subpage_radio"] = "騎手"

if "pending_main_page" in st.session_state:
    st.session_state["main_page_radio"] = st.session_state.pop("pending_main_page")
if "pending_pred_subpage" in st.session_state:
    st.session_state["pred_subpage_radio"] = st.session_state.pop("pending_pred_subpage")


def jump_to_horse(horse_name: str) -> None:
    st.session_state["selected_horse_target"] = horse_name
    st.session_state["pending_main_page"] = "お馬さん"


def jump_to_jockey(jockey_name: str) -> None:
    st.session_state["selected_jockey_target"] = jockey_name
    st.session_state["pending_main_page"] = "ジョッキー"


def get_mark_row_bg(mark: str) -> str:
    colors = {
        "◎": "#fef08a",
        "○": "#dcfce7",
        "▲": "#dbeafe",
        "△": "#f3e8ff",
        "★": "#ffe4e6",
    }
    return colors.get(mark, "#ffffff")


def render_waku_split_html(val) -> str:
    if pd.isna(val):
        return "-"
    try:
        w = int(float(val))
    except Exception:
        return str(val)
    bg_color, _, border_color = WAKU_STYLES.get(w, ("#e2e8f0", "#111827", "#64748b"))
    return (
        f'<span class="waku-split" style="border-color:{border_color};">'
        f'<span class="waku-left" style="background:{bg_color};"></span>'
        f'<span class="waku-right">{w}</span>'
        f"</span>"
    )


def apply_gold_style_to_horse_buttons(horse_labels: list[str]) -> None:
    """出走表の馬名ボタン（ラベル一致）を金色枠＋折り返し全表示にするJS"""
    labels_json = json.dumps(horse_labels, ensure_ascii=False)
    components.html(
        f"""
        <script>
        (function() {{
            const targets = new Set({labels_json});
            function styleHorseButtons() {{
                const doc = window.parent.document;
                if (!doc) return;
                const btns = doc.querySelectorAll('button');
                btns.forEach((btn) => {{
                    const txt = (btn.innerText || btn.textContent || '').trim();
                    if (!targets.has(txt)) return;
                    btn.style.setProperty('border', '2.5px solid #d4af37', 'important');
                    btn.style.setProperty('background', 'linear-gradient(135deg, #fffdf5 0%, #fef9c3 100%)', 'important');
                    btn.style.setProperty('color', btn.disabled ? '#475569' : '#0f3d2e', 'important');
                    btn.style.setProperty('font-weight', '800', 'important');
                    btn.style.setProperty('border-radius', '8px', 'important');
                    btn.style.setProperty('box-shadow', '0 1px 5px rgba(212, 175, 55, 0.35)', 'important');
                    btn.style.setProperty('height', 'auto', 'important');
                    btn.style.setProperty('min-height', '38px', 'important');
                    btn.style.setProperty('padding', '5px 8px', 'important');
                    btn.style.setProperty('white-space', 'normal', 'important');
                    btn.style.setProperty('word-break', 'keep-all', 'important');
                    btn.style.setProperty('overflow-wrap', 'break-word', 'important');
                    btn.style.setProperty('line-height', '1.25', 'important');
                    btn.style.setProperty('text-align', 'left', 'important');
                    btn.style.setProperty('justify-content', 'flex-start', 'important');
                    btn.style.setProperty('opacity', '1', 'important');
                    btn.querySelectorAll('p, div, span').forEach((el) => {{
                        el.style.setProperty('white-space', 'normal', 'important');
                        el.style.setProperty('overflow', 'visible', 'important');
                        el.style.setProperty('text-overflow', 'unset', 'important');
                        el.style.setProperty('line-height', '1.25', 'important');
                        el.style.setProperty('font-size', '0.88rem', 'important');
                    }});
                }});
            }}
            styleHorseButtons();
            setTimeout(styleHorseButtons, 150);
            setTimeout(styleHorseButtons, 500);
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
    if pd.isna(val):
        return "-"
    return f"{int(val)}着"


def find_image_base64(stem: str) -> tuple[str, str] | None:
    for ext in ["jpg", "jpeg", "png", "webp"]:
        p = Path(f"{stem}.{ext}")
        if p.exists():
            b64 = base64.b64encode(p.read_bytes()).decode("utf-8")
            return ext, b64
    return None


@st.cache_data(show_spinner=False)
def get_extracted_horse_line_b64(img_path_str: str) -> str | None:
    p = Path(img_path_str)
    if not p.exists():
        return None
    img = Image.open(p).convert("RGBA")
    arr = np.array(img, dtype=np.float32)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]

    brightness = (r + g + b) / 3.0
    alpha = np.clip((215.0 - brightness) / 135.0, 0.0, 1.0) * 255.0

    non_empty = alpha > 20
    if np.any(non_empty):
        ys, xs = np.where(non_empty)
        y0, y1 = max(0, ys.min() - 4), min(arr.shape[0], ys.max() + 5)
        x0, x1 = max(0, xs.min() - 4), min(arr.shape[1], xs.max() + 5)
        alpha = alpha[y0:y1, x0:x1]

    out = np.zeros((alpha.shape[0], alpha.shape[1], 4), dtype=np.uint8)
    out[:, :, 0] = 243
    out[:, :, 1] = 210
    out[:, :, 2] = 122
    out[:, :, 3] = alpha.astype(np.uint8)

    buf = io.BytesIO()
    Image.fromarray(out, mode="RGBA").save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def get_banner_horse_html() -> str:
    b64 = get_extracted_horse_line_b64(str(BANNER_HORSE_PATH))
    if b64:
        return f'<img src="data:image/png;base64,{b64}" class="hero-horse-line" alt="馬の輪郭線" />'
    return ""


def get_kawada_image_html() -> str:
    img = find_image_base64("kawada")
    if img:
        ext, b64 = img
        return f'<img src="data:image/{ext};base64,{b64}" class="kawada-avatar" />'
    return '<div class="kawada-avatar">🏇🔥</div>'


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
    if "race_id" in valid.columns and valid["race_id"].str.strip().ne("").any():
        valid = valid.sort_values(["開催日", "race_id"], ascending=[True, True])
    else:
        valid = valid.sort_values(["開催日"], ascending=[True])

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
    sorted_df = results_df.sort_values(sort_cols, ascending=True)
    prev_map: dict[str, str] = {}
    for _, row in sorted_df.iterrows():
        h_name = str(row.get("馬名", "")).strip()
        if not h_name:
            continue
        r_name = str(row.get("レース名", "")).strip()
        fin = row.get("着順", np.nan)
        fin_txt = f"{int(fin)}着" if pd.notna(fin) else "-"
        prev_map[h_name] = f"{r_name} ({fin_txt})" if r_name else fin_txt
    return prev_map


def parse_ymd_date(val: str) -> date | None:
    s = str(val or "").strip()
    m = re.match(r"^(\d{4})[-/](\d{1,2})[-/](\d{1,2})$", s)
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def filter_by_date_range(target_df: pd.DataFrame, start_d: date | None, end_d: date | None) -> pd.DataFrame:
    if target_df.empty or "開催日" not in target_df.columns:
        return target_df
    if start_d is None and end_d is None:
        return target_df
    parsed = target_df["開催日"].apply(parse_ymd_date)
    mask = pd.Series(True, index=target_df.index)
    if start_d is not None:
        mask = mask & parsed.apply(lambda d: d is not None and d >= start_d)
    if end_d is not None:
        mask = mask & parsed.apply(lambda d: d is not None and d <= end_d)
    return target_df[mask].copy()


def render_period_filter(source_df: pd.DataFrame, key_prefix: str) -> tuple[date | None, date | None]:
    """開催日ベースの時期フィルタUIを描画し、(開始日, 終了日) を返す"""
    valid_dates = sorted([d for d in source_df["開催日"].dropna().apply(parse_ymd_date) if d is not None]) if not source_df.empty and "開催日" in source_df.columns else []
    min_d = valid_dates[0] if valid_dates else date(2020, 1, 1)
    max_d = valid_dates[-1] if valid_dates else datetime.now(JST).date()
    if min_d > max_d:
        min_d, max_d = max_d, min_d

    preset_key = f"{key_prefix}_period_preset"
    start_key = f"{key_prefix}_start_date"
    end_key = f"{key_prefix}_end_date"

    if start_key not in st.session_state:
        st.session_state[start_key] = min_d
    if end_key not in st.session_state:
        st.session_state[end_key] = max_d

    p_col, s_col, e_col = st.columns([1.3, 1.0, 1.0])
    preset = p_col.selectbox(
        "時期プリセット",
        ["全期間", "直近3ヶ月", "直近6ヶ月", "直近1年", "今年（当年）", "カスタム"],
        key=preset_key,
    )

    if preset != "カスタム":
        ref_end = max_d
        if preset == "全期間":
            st.session_state[start_key] = min_d
            st.session_state[end_key] = max_d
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

    cur_start = st.session_state[start_key]
    cur_end = st.session_state[end_key]
    if cur_start < min_d or cur_start > max_d:
        cur_start = min_d
    if cur_end < min_d or cur_end > max_d:
        cur_end = max_d
    if cur_start > cur_end:
        cur_start = cur_end

    picked_start = s_col.date_input("開始日", value=cur_start, min_value=min_d, max_value=max_d, key=f"{start_key}_picker")
    picked_end = e_col.date_input("終了日", value=cur_end, min_value=min_d, max_value=max_d, key=f"{end_key}_picker")

    if picked_start > picked_end:
        st.warning("開始日は終了日以前の日付を指定してください。")
        return picked_end, picked_start
    return picked_start, picked_end


def load_results_df() -> pd.DataFrame:
    if not DATA_PATH.exists():
        return pd.DataFrame()
    df = pd.read_csv(DATA_PATH, dtype=str).fillna("")
    for col in ["距離", "着順", "人気", "枠番", "馬番", "上がり3F"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    if "単勝オッズ" in df.columns:
        df["単勝オッズ"] = pd.to_numeric(df["単勝オッズ"], errors="coerce")
    if "race_id" not in df.columns:
        df["race_id"] = ""
    if "性齢" not in df.columns:
        df["性齢"] = ""
    if "通過順位" in df.columns:
        df["1角順位"] = df["通過順位"].apply(extract_first_corner)
        df["4角順位"] = df["通過順位"].apply(extract_last_corner)
    else:
        df["1角順位"] = np.nan
        df["4角順位"] = np.nan

    for col in ["父", "母父"]:
        if col not in df.columns:
            df[col] = ""
    df["血統ニックス"] = np.where(
        (df["父"] != "") & (df["母父"] != ""),
        df["父"] + " × " + df["母父"],
        "未登録"
    )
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
    for col in ["父", "母父", "性齢"]:
        if col not in df.columns:
            df[col] = ""
    if "開催日" in df.columns and not df.empty:
        today_str = datetime.now(JST).strftime("%Y-%m-%d")
        dates = df["開催日"].astype(str).str.strip()
        is_dated = dates.str.match(r"^\d{4}-\d{2}-\d{2}$")
        df = df[(~is_dated) | (dates >= today_str)].copy()
    return df


def load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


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
            単勝払戻合計=("単勝払戻", "sum"),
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
    grouped["単勝回収率(%)"] = (grouped["単勝払戻合計"] / grouped["出走数"] * 100).round(1)
    grouped["平均人気"] = grouped["平均人気"].round(1)
    grouped["平均着順"] = grouped["平均着順"].round(1)
    grouped["平均激走度"] = grouped["平均激走度"].round(2)
    return grouped


def summarize_venue_surface_races(data: pd.DataFrame, min_races: int = 1) -> pd.DataFrame:
    """競馬場 × 芝・ダート別にレース単位の実戦指標（レース数・勝ち馬平均人気・10倍超率・1番人気勝率・2,3着平均オッズ）を集計"""
    valid = data[(data["競馬場"] != "") & (data["芝ダート"] != "") & data["着順"].notna()].copy()
    if valid.empty:
        return pd.DataFrame()

    # レース一意キーを作成（race_idがあれば優先し、なければ開催日+競馬場+レース名）
    rid_str = valid["race_id"].astype(str).str.strip() if "race_id" in valid.columns else pd.Series("", index=valid.index)
    fallback_key = valid["開催日"].astype(str) + "_" + valid["競馬場"].astype(str) + "_" + valid["レース名"].astype(str)
    valid["_race_key"] = np.where(rid_str != "", rid_str, fallback_key)

    winners = valid[valid["着順"] == 1].copy()
    fav1 = valid[valid["人気"] == 1].copy()
    place23 = valid[valid["着順"].isin([2, 3])].copy()

    # レース総数（ユニークレース数）
    race_cnt = valid.groupby(["競馬場", "芝ダート"])["_race_key"].nunique().rename("レース数")

    # 勝ち馬指標（勝ち馬の人気平均・単勝10倍超の割合）
    winners["_over10"] = (winners["単勝オッズ"] > 10.0).astype(float)
    win_stats = winners.groupby(["競馬場", "芝ダート"]).agg(
        勝ち馬平均人気=("人気", "mean"),
        _over10_sum=("_over10", "sum"),
        _win_rows=("着順", "count"),
    )

    # 1番人気の勝率（1番人気出走レースのうち1着になった割合）
    fav1["_fav1_win"] = (fav1["着順"] == 1).astype(float)
    fav1_stats = fav1.groupby(["競馬場", "芝ダート"]).agg(
        _fav1_wins=("_fav1_win", "sum"),
        _fav1_races=("着順", "count"),
    )

    # 2・3着馬の平均オッズ
    p23_stats = place23.groupby(["競馬場", "芝ダート"])["単勝オッズ"].mean().rename("2・3着平均オッズ")

    res = pd.concat([race_cnt, win_stats, fav1_stats, p23_stats], axis=1).reset_index()
    res = res[res["レース数"] >= min_races].copy()
    if res.empty:
        return pd.DataFrame()

    res["単勝10倍超率(%)"] = np.where(
        res["_win_rows"] > 0,
        (res["_over10_sum"] / res["_win_rows"] * 100),
        np.nan,
    )
    res["1番人気勝率(%)"] = np.where(
        res["_fav1_races"] > 0,
        (res["_fav1_wins"] / res["_fav1_races"] * 100),
        np.nan,
    )

    res["勝ち馬平均人気"] = res["勝ち馬平均人気"].round(2)
    res["単勝10倍超率(%)"] = res["単勝10倍超率(%)"].round(1)
    res["1番人気勝率(%)"] = res["1番人気勝率(%)"].round(1)
    res["2・3着平均オッズ"] = res["2・3着平均オッズ"].round(1)

    return res[["競馬場", "芝ダート", "レース数", "勝ち馬平均人気", "単勝10倍超率(%)", "1番人気勝率(%)", "2・3着平均オッズ"]]


def classify_venue_strategy(row: pd.Series, pop_threshold: float, odds23_threshold: float) -> str:
    """
    勝ち馬の人気平均（小さい＝人気平均が高い／大きい＝人気平均が低い）と
    2,3着の平均オッズ（低い／高い）の組み合わせから攻略評価を返す
    """
    w_pop = row.get("勝ち馬平均人気", np.nan)
    o23 = row.get("2・3着平均オッズ", np.nan)
    if pd.isna(w_pop) or pd.isna(o23):
        return "-"

    # 勝ち馬の人気平均が高い（上位人気が勝つ＝平均人気数値が基準以下）
    is_high_win_pop = w_pop <= pop_threshold
    is_high_23_odds = o23 > odds23_threshold

    if is_high_win_pop and not is_high_23_odds:
        return "欲張らない"
    elif is_high_win_pop and is_high_23_odds:
        return "人気馬軸で流そう"
    elif (not is_high_win_pop) and is_high_23_odds:
        return "人気馬軸で流そう"
    else:
        return "夢を見よう"


def generate_ticket_combos(
    bet_type: str,
    buy_method: str,
    box_nums: list[int],
    axis_nums: list[int],
    partner_nums: list[int],
    form_1: list[int],
    form_2: list[int],
    form_3: list[int],
) -> list[tuple[int, ...]]:
    """券種・買い方（ボックス/流し/フォーメーション）から買い目タプルのリストを生成する"""
    ordered = (bet_type == "3連単")
    req_len = 3 if bet_type in ("3連複", "3連単") else (2 if bet_type in ("馬連", "ワイド") else 1)

    if bet_type in ("単勝", "複勝"):
        uniq = sorted(set(int(x) for x in box_nums))
        return [(n,) for n in uniq]

    raw_combos: list[tuple[int, ...]] = []

    if buy_method == "ボックス":
        uniq = sorted(set(int(x) for x in box_nums))
        if ordered:
            raw_combos = list(itertools.permutations(uniq, req_len))
        else:
            raw_combos = [tuple(sorted(c)) for c in itertools.combinations(uniq, req_len)]

    elif buy_method == "流し":
        axes = sorted(set(int(x) for x in axis_nums))
        partners = [int(x) for x in partner_nums]
        seen = set()

        if req_len == 2:
            if len(axes) == 1:
                a = axes[0]
                for p in partners:
                    if p == a:
                        continue
                    tup = (a, p) if ordered else tuple(sorted((a, p)))
                    if tup not in seen:
                        seen.add(tup)
                        raw_combos.append(tup)
            elif len(axes) >= 2:
                for a1, a2 in itertools.combinations(axes, 2):
                    for p in partners:
                        if p in (a1, a2):
                            continue
                        pairs = [(a1, p), (a2, p)] if ordered else [tuple(sorted((a1, p))), tuple(sorted((a2, p)))]
                        for tup in pairs:
                            if tup not in seen:
                                seen.add(tup)
                                raw_combos.append(tup)

        elif req_len == 3:
            if len(axes) == 1:
                a = axes[0]
                valid_p = sorted(set(p for p in partners if p != a))
                for p1, p2 in itertools.combinations(valid_p, 2):
                    if ordered:
                        for tup in [(a, p1, p2), (a, p2, p1)]:
                            if tup not in seen:
                                seen.add(tup)
                                raw_combos.append(tup)
                    else:
                        tup = tuple(sorted((a, p1, p2)))
                        if tup not in seen:
                            seen.add(tup)
                            raw_combos.append(tup)
            elif len(axes) >= 2:
                for a1, a2 in itertools.combinations(axes, 2):
                    for p in partners:
                        if p in (a1, a2):
                            continue
                        if ordered:
                            for tup in [(a1, a2, p), (a2, a1, p)]:
                                if tup not in seen:
                                    seen.add(tup)
                                    raw_combos.append(tup)
                        else:
                            tup = tuple(sorted((a1, a2, p)))
                            if tup not in seen:
                                seen.add(tup)
                                raw_combos.append(tup)

    elif buy_method == "フォーメーション":
        seen = set()
        if req_len == 2:
            g1 = sorted(set(int(x) for x in form_1))
            g2 = sorted(set(int(x) for x in form_2))
            for n1 in g1:
                for n2 in g2:
                    if n1 == n2:
                        continue
                    tup = (n1, n2) if ordered else tuple(sorted((n1, n2)))
                    if tup not in seen:
                        seen.add(tup)
                        raw_combos.append(tup)
        elif req_len == 3:
            g1 = sorted(set(int(x) for x in form_1))
            g2 = sorted(set(int(x) for x in form_2))
            g3 = sorted(set(int(x) for x in form_3))
            for n1 in g1:
                for n2 in g2:
                    if n2 == n1:
                        continue
                    for n3 in g3:
                        if n3 in (n1, n2):
                            continue
                        tup = (n1, n2, n3) if ordered else tuple(sorted((n1, n2, n3)))
                        if tup not in seen:
                            seen.add(tup)
                            raw_combos.append(tup)

    return raw_combos


def extract_bet_combos(bet: dict) -> tuple[list[tuple[int, ...]], bool]:
    """保存済みbet辞書から買い目タプル一覧と順序一致が必要かを返す"""
    bet_type = bet["bet_type"]
    ordered = (bet_type == "3連単")
    if isinstance(bet.get("combos"), list) and len(bet["combos"]) > 0:
        parsed = [tuple(int(x) for x in c) for c in bet["combos"]]
        return parsed, ordered

    buy_method = bet.get("buy_method", "ボックス")
    box_nums = bet.get("nums", [])
    axis_nums = bet.get("axis_nums", [])
    partner_nums = bet.get("partner_nums", [])
    f1 = bet.get("form_1", [])
    f2 = bet.get("form_2", [])
    f3 = bet.get("form_3", [])
    combos = generate_ticket_combos(bet_type, buy_method, box_nums, axis_nums, partner_nums, f1, f2, f3)
    return combos, ordered


def format_bet_summary_text(bet: dict) -> str:
    bet_type = bet.get("bet_type", "")
    buy_method = bet.get("buy_method", "ボックス")
    if bet_type in ("単勝", "複勝"):
        nums = sorted(set(int(x) for x in bet.get("nums", [])))
        return f"{bet_type}：{'-'.join(str(x) for x in nums)}"
    if buy_method == "流し":
        ax = "-".join(str(x) for x in bet.get("axis_nums", [])) or "?"
        pt = "-".join(str(x) for x in bet.get("partner_nums", [])) or "?"
        return f"{bet_type}（流し 軸:{ax} → 相手:{pt}）"
    if buy_method == "フォーメーション":
        g1 = "-".join(str(x) for x in bet.get("form_1", [])) or "?"
        g2 = "-".join(str(x) for x in bet.get("form_2", [])) or "?"
        if bet_type in ("3連複", "3連単"):
            g3 = "-".join(str(x) for x in bet.get("form_3", [])) or "?"
            return f"{bet_type}（FO [{g1}]-[{g2}]-[{g3}]）"
        return f"{bet_type}（FO [{g1}]-[{g2}]）"
    nums = sorted(set(int(x) for x in bet.get("nums", [])))
    return f"{bet_type}（ボックス {'-'.join(str(x) for x in nums)}）"


def calc_bet_payout(bet: dict, race_payouts: dict, race_results: pd.DataFrame) -> tuple[str, int, int]:
    bet_type = bet["bet_type"]
    stake_per_point = int(bet["stake"])
    combos, ordered = extract_bet_combos(bet)

    total_stake = stake_per_point * len(combos)
    if total_stake == 0:
        return "買い目不足", 0, 0

    if not race_payouts and race_results.empty:
        return "結果待ち", total_stake, 0

    total_return = 0
    if race_payouts and bet_type in race_payouts:
        for item in race_payouts[bet_type]:
            win_raw = [int(x) for x in item["nums"]]
            win_target = tuple(win_raw) if ordered else tuple(sorted(win_raw))
            pay_100 = int(item["payout"])
            for c in combos:
                c_cmp = tuple(int(x) for x in c) if ordered else tuple(sorted(int(x) for x in c))
                if c_cmp == win_target:
                    total_return += int(pay_100 * (stake_per_point / 100))
        return "確定（実配当）", total_stake, total_return

    if not race_results.empty and bet_type == "単勝":
        winners = race_results[race_results["着順"] == 1]
        for _, wr in winners.iterrows():
            w_num = int(wr["馬番"]) if pd.notna(wr["馬番"]) else -1
            odds = float(wr["単勝オッズ"]) if pd.notna(wr["単勝オッズ"]) else 0.0
            for c in combos:
                if c[0] == w_num:
                    total_return += int(odds * stake_per_point)
        return "確定（単勝換算）", total_stake, total_return

    if not race_results.empty:
        return "確定（実配当未取得）", total_stake, 0

    return "結果待ち", total_stake, 0


def render_table_with_rank_borders(table_df: pd.DataFrame, cols_spec: list[tuple[str, str]]) -> None:
    th_html = "".join(f"<th>{hdr}</th>" for hdr, _ in cols_spec)
    rows_html = []
    for _, r in table_df.iterrows():
        rank_cls = ""
        fin_val = r.get("着順", np.nan)
        if pd.notna(fin_val):
            fv = int(float(fin_val))
            if fv == 1:
                rank_cls = "rank-1"
            elif fv == 2:
                rank_cls = "rank-2"
            elif fv == 3:
                rank_cls = "rank-3"

        tds = []
        for _, col_name in cols_spec:
            if col_name == "枠番":
                tds.append(f"<td>{render_waku_split_html(r.get('枠番', np.nan))}</td>")
            else:
                val = r.get(col_name, "")
                if pd.isna(val):
                    val = ""
                tds.append(f"<td>{val}</td>")
        rows_html.append(f'<tr class="{rank_cls}">{"".join(tds)}</tr>')

    st.markdown(
        f'<table class="entry-html-table"><thead><tr>{th_html}</tr></thead><tbody>{"".join(rows_html)}</tbody></table>',
        unsafe_allow_html=True,
    )


banner_horse_html = get_banner_horse_html()
st.markdown(
    f"""
    <div class="hero-banner">
        <div>
            <div class="hero-title">{SITE_TITLE}</div>
            <div class="hero-sub">競馬をみんなで楽しく</div>
        </div>
        {banner_horse_html}
    </div>
    """,
    unsafe_allow_html=True,
)

df = load_results_df()
upcoming_df = load_upcoming_df()
payouts_store = load_json(PAYOUTS_PATH)
bets_store = load_json(BETS_PATH)
comments_store = load_json(COMMENTS_PATH)
prev_race_map = build_prev_race_map(df)

if "bet_rows_count" not in st.session_state:
    st.session_state.bet_rows_count = 1

selected_main_page = st.radio(
    "ページ切替",
    MAIN_PAGES,
    key="main_page_radio",
    horizontal=True,
    label_visibility="collapsed",
)

# ==============================================================================
# ページ：予想
# ==============================================================================
if selected_main_page == "予想":
    if df.empty:
        st.warning("race_data.csv が空です。先に `python3 fetch_race.py` でレース結果を取り込んでください。")
    else:
        preset = {"競馬場": [], "芝ダート": [], "距離": [], "馬場状態": [], "グレード": []}
        if not upcoming_df.empty:
            up_labels = ["（手動で条件を選ぶ）"] + (
                upcoming_df["開催日"] + " " + upcoming_df["競馬場"] + " " + upcoming_df["レース名"]
            ).unique().tolist()
            chosen_up = st.selectbox("週末レースから条件を自動セット（任意）", up_labels, key="t1_preset")
            if chosen_up != "（手動で条件を選ぶ）":
                up_sub = upcoming_df[
                    (upcoming_df["開催日"] + " " + upcoming_df["競馬場"] + " " + upcoming_df["レース名"]) == chosen_up
                ].iloc[0]
                if up_sub["競馬場"]:
                    preset["競馬場"] = [up_sub["競馬場"]]
                if up_sub["芝ダート"]:
                    preset["芝ダート"] = [up_sub["芝ダート"]]
                if pd.notna(up_sub["距離"]):
                    preset["距離"] = [up_sub["距離"]]

        start_d, end_d = render_period_filter(df, "pred_period")

        c1, c2, c3, c4, c5, c6 = st.columns([1.2, 1, 1.2, 1, 1, 1])
        sel_venue = c1.multiselect("競馬場", sorted([v for v in df["競馬場"].unique() if v]), default=preset["競馬場"])
        sel_surf = c2.multiselect("芝/ダート", sorted([v for v in df["芝ダート"].unique() if v]), default=preset["芝ダート"])
        sel_dist = c3.multiselect("距離(m)", sorted([v for v in df["距離"].dropna().unique()]), default=preset["距離"])
        sel_cond = c4.multiselect("馬場状態", sorted([v for v in df["馬場状態"].unique() if v]), default=preset["馬場状態"])
        sel_grade = c5.multiselect("グレード", sorted([v for v in df["グレード"].unique() if v]), default=preset["グレード"])
        min_n = c6.number_input("最低出走/レース数", min_value=1, max_value=30, value=3, step=1)

        cond_df = filter_by_date_range(df.copy(), start_d, end_d)
        for col, vals in [
            ("競馬場", sel_venue),
            ("芝ダート", sel_surf),
            ("距離", sel_dist),
            ("馬場状態", sel_cond),
            ("グレード", sel_grade),
        ]:
            if vals:
                cond_df = cond_df[cond_df[col].isin(vals)]

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("対象レース数", f"{cond_df['レース名'].nunique()} レース")
        m2.metric("延べ出走頭数", f"{len(cond_df):,} 頭")
        top3_4c = cond_df[cond_df["着順"] <= 3]["4角順位"].mean()
        m3.metric("3着内 平均4角順位", f"{top3_4c:.1f} 番手" if pd.notna(top3_4c) else "-")
        avg_win_odds = cond_df[cond_df["着順"] == 1]["単勝オッズ"].mean()
        m4.metric("1着平均単勝オッズ", f"{avg_win_odds:.1f} 倍" if pd.notna(avg_win_odds) else "-")

        selected_sub_p = st.radio(
            "予想サブページ",
            PRED_SUBPAGES,
            key="pred_subpage_radio",
            horizontal=True,
            label_visibility="collapsed",
        )

        if selected_sub_p == "騎手":
            j_rank = summarize_group(cond_df, ["騎手名"], min_runs=int(min_n))
            if not j_rank.empty:
                sort_j = st.radio(
                    "並び順",
                    ["勝数", "複勝数", "勝率(%)", "複勝率(%)", "単勝回収率(%)", "平均激走度"],
                    horizontal=True,
                    key="sort_j",
                )
                j_rank = j_rank.sort_values([sort_j, "出走数"], ascending=[False, False]).reset_index(drop=True)
                st.markdown(f'<div class="section-title">騎手ランキング（最低出走数 {int(min_n)}戦以上）</div>', unsafe_allow_html=True)
                st.dataframe(j_rank, width="stretch", height=460, hide_index=True)
            else:
                st.info("条件に合う騎手データがありません。「最低出走/レース数」を下げると表示されます。")

        elif selected_sub_p == "通過順・上がり":
            t_left, t_right = st.columns(2)
            with t_left:
                st.markdown('<div class="section-title">4コーナー通過順位別の成績</div>', unsafe_allow_html=True)
                cn_df = cond_df.dropna(subset=["4角順位"]).copy()
                if not cn_df.empty:
                    cn_df["4角順位"] = cn_df["4角順位"].astype(int)
                    cn_rank = summarize_group(cn_df, ["4角順位"], min_runs=1).sort_values("4角順位")
                    st.dataframe(cn_rank, width="stretch", height=320, hide_index=True)
            with t_right:
                st.markdown('<div class="section-title">上がり3F順位別の成績（1位〜8位）</div>', unsafe_allow_html=True)
                ag_df = cond_df.dropna(subset=["上がり順位"]).copy()
                if not ag_df.empty:
                    ag_df["上がり順位"] = ag_df["上がり順位"].astype(int)
                    ag_rank = summarize_group(ag_df[ag_df["上がり順位"] <= 8], ["上がり順位"], min_runs=1).sort_values("上がり順位")
                    st.dataframe(ag_rank, width="stretch", height=320, hide_index=True)

            st.markdown('<div class="section-title">好走馬（1〜3着）の通過順・上がり実例</div>', unsafe_allow_html=True)
            top3_pa = cond_df[cond_df["着順"] <= 3].sort_values("開催日", ascending=False).copy()
            if not top3_pa.empty:
                top3_pa["馬名表示"] = np.where(
                    top3_pa["性齢"] != "",
                    top3_pa["馬名"] + "（" + top3_pa["性齢"] + "）",
                    top3_pa["馬名"],
                )
                render_table_with_rank_borders(
                    top3_pa,
                    [
                        ("開催日", "開催日"),
                        ("競馬場", "競馬場"),
                        ("レース名", "レース名"),
                        ("着順", "着順表示"),
                        ("人気", "人気"),
                        ("馬名（性齢）", "馬名表示"),
                        ("騎手名", "騎手名"),
                        ("通過順位", "通過順位"),
                        ("上がり3F", "上がり3F"),
                    ],
                )

        elif selected_sub_p == "人気":
            pop_df = cond_df.dropna(subset=["人気"]).copy()
            if not pop_df.empty:
                pop_df["人気"] = pop_df["人気"].astype(int)
                p_rank = summarize_group(pop_df, ["人気"], min_runs=1).sort_values("人気")
                st.markdown('<div class="section-title">人気別 成績・回収率一覧</div>', unsafe_allow_html=True)
                st.dataframe(p_rank, width="stretch", height=460, hide_index=True)
            else:
                st.info("人気データがありません。")

        elif selected_sub_p == "血統":
            ped_mode = st.radio("集計単位", ["父（種牡馬）", "母父", "血統ニックス（父 × 母父）"], horizontal=True, key="ped_mode_sel")
            ped_col = {"父（種牡馬）": "父", "母父": "母父", "血統ニックス（父 × 母父）": "血統ニックス"}[ped_mode]
            valid_ped = cond_df[(cond_df[ped_col] != "") & (cond_df[ped_col] != "未登録")]
            ped_rank = summarize_group(valid_ped, [ped_col], min_runs=int(min_n))
            if not ped_rank.empty:
                ped_rank = ped_rank.sort_values(["複勝数", "複勝率(%)", "単勝回収率(%)"], ascending=[False, False, False])
                st.markdown(f'<div class="section-title">{ped_mode} ランキング（最低出走数 {int(min_n)}戦以上）</div>', unsafe_allow_html=True)
                st.dataframe(ped_rank, width="stretch", height=460, hide_index=True)
            else:
                st.info("該当条件の血統データがまだ少ないです。「最低出走/レース数」を下げるか `python3 fill_pedigree.py` で血統を補完してください。")

        elif selected_sub_p == "競馬場・芝ダート別":
            vs_race_df = summarize_venue_surface_races(cond_df, min_races=int(min_n))
            if not vs_race_df.empty:
                # 全体平均を基準に「勝ち馬人気平均（高い/低い）」と「2,3着平均オッズ（低い/高い）」を判定
                pop_thresh = float(vs_race_df["勝ち馬平均人気"].median())
                odds23_thresh = float(vs_race_df["2・3着平均オッズ"].median())
                vs_race_df["買い方評価"] = vs_race_df.apply(
                    lambda r: classify_venue_strategy(r, pop_thresh, odds23_thresh),
                    axis=1,
                )

                def _fmt_targets(label_name: str) -> str:
                    sub = vs_race_df[vs_race_df["買い方評価"] == label_name]
                    if sub.empty:
                        return "該当なし"
                    return " ／ ".join(f"{r['競馬場']}({r['芝ダート']})" for _, r in sub.iterrows())

                st.markdown(
                    f'<div class="section-title">競馬場 × コース別 攻略タイプ評価（基準：勝ち馬平均人気 {pop_thresh:.2f}番人気 ／ 2・3着平均オッズ {odds23_thresh:.1f}倍）</div>',
                    unsafe_allow_html=True,
                )
                sc1, sc2, sc3 = st.columns(3)
                with sc1:
                    st.markdown(
                        f"""
                        <div class="strategy-card gold">
                            <div class="strategy-title">🎯 欲張らない</div>
                            <div class="strategy-desc">勝ち馬の人気平均が高く、2・3着の平均オッズも低い（上位決着・堅実）</div>
                            <div class="strategy-targets">{_fmt_targets("欲張らない")}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                with sc2:
                    st.markdown(
                        f"""
                        <div class="strategy-card">
                            <div class="strategy-title">🔗 人気馬軸で流そう</div>
                            <div class="strategy-desc">2・3着の平均オッズが高くヒモ荒れ傾向（勝ち馬人気高低問わず相手広く）</div>
                            <div class="strategy-targets">{_fmt_targets("人気馬軸で流そう")}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                with sc3:
                    st.markdown(
                        f"""
                        <div class="strategy-card dream">
                            <div class="strategy-title">🌈 夢を見よう</div>
                            <div class="strategy-desc">勝ち馬の人気平均が低く一発があるのに、2・3着は堅め（穴頭・単勝/馬単狙い）</div>
                            <div class="strategy-targets">{_fmt_targets("夢を見よう")}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                sort_vs = st.radio(
                    "ランキング並び順",
                    ["1番人気勝率(%)", "単勝10倍超率(%)", "勝ち馬平均人気", "2・3着平均オッズ", "レース数"],
                    horizontal=True,
                    key="sort_venue_surf",
                )
                asc_flag = True if sort_vs == "勝ち馬平均人気" else False

                col_turf, col_dirt = st.columns(2)
                with col_turf:
                    st.markdown(f'<div class="section-title">🌱 芝コース 競馬場別ランキング（{int(min_n)}R以上）</div>', unsafe_allow_html=True)
                    turf_df = vs_race_df[vs_race_df["芝ダート"] == "芝"].sort_values(
                        [sort_vs, "レース数"], ascending=[asc_flag, False]
                    ).reset_index(drop=True)
                    if not turf_df.empty:
                        turf_df.insert(0, "順位", [f"{i+1}位" for i in range(len(turf_df))])
                        st.dataframe(turf_df.drop(columns=["芝ダート"]), width="stretch", height=360, hide_index=True)
                    else:
                        st.info("条件に合う芝コースのデータがありません。")

                with col_dirt:
                    st.markdown(f'<div class="section-title">🟤 ダートコース 競馬場別ランキング（{int(min_n)}R以上）</div>', unsafe_allow_html=True)
                    dirt_df = vs_race_df[vs_race_df["芝ダート"] == "ダート"].sort_values(
                        [sort_vs, "レース数"], ascending=[asc_flag, False]
                    ).reset_index(drop=True)
                    if not dirt_df.empty:
                        dirt_df.insert(0, "順位", [f"{i+1}位" for i in range(len(dirt_df))])
                        st.dataframe(dirt_df.drop(columns=["芝ダート"]), width="stretch", height=360, hide_index=True)
                    else:
                        st.info("条件に合うダートコースのデータがありません。")
            else:
                st.info("条件に合う競馬場・芝ダート別データがありません。「最低出走/レース数」を下げると表示されます。")


# ==============================================================================
# ページ：お馬さん
# ==============================================================================
elif selected_main_page == "お馬さん":
    all_horses = sorted(
        set(df["馬名"].dropna().unique().tolist()) | set(upcoming_df["馬名"].dropna().unique().tolist() if not upcoming_df.empty else set())
    )
    if not all_horses:
        st.warning("馬データがまだありません。")
    else:
        target_h = st.session_state.pop("selected_horse_target", None)
        col_h1, col_h2 = st.columns([1.5, 1])
        keyword = col_h1.text_input("馬名で検索（一部入力でもOK）", "")
        matched_horses = [h for h in all_horses if keyword.strip() in h] if keyword.strip() else all_horses
        if not matched_horses:
            matched_horses = all_horses

        default_h_idx = 0
        if target_h and target_h in matched_horses:
            default_h_idx = matched_horses.index(target_h)

        selected_horse = col_h2.selectbox("馬を選択", matched_horses, index=default_h_idx)

        h_hist = df[df["馬名"] == selected_horse].sort_values("開催日", ascending=False)
        h_up = upcoming_df[upcoming_df["馬名"] == selected_horse] if not upcoming_df.empty else pd.DataFrame()

        sire_name = ""
        bms_name = ""
        sex_age_disp = ""
        if not h_hist.empty:
            sire_name = h_hist["父"].replace("", np.nan).dropna().iloc[0] if not h_hist["父"].replace("", np.nan).dropna().empty else ""
            bms_name = h_hist["母父"].replace("", np.nan).dropna().iloc[0] if not h_hist["母父"].replace("", np.nan).dropna().empty else ""
            sex_age_disp = h_hist["性齢"].replace("", np.nan).dropna().iloc[0] if not h_hist["性齢"].replace("", np.nan).dropna().empty else ""
        if not sire_name and not h_up.empty:
            sire_name = h_up["父"].iloc[0]
            bms_name = h_up["母父"].iloc[0]
        if not sex_age_disp and not h_up.empty:
            sex_age_disp = h_up["性齢"].iloc[0]

        age_tag = f"（{sex_age_disp}）" if sex_age_disp else ""
        st.markdown(
            f"""
            <div class="horse-profile-card">
                <span style="font-size:1.5rem; font-weight:800; color:#0f3d2e;">{selected_horse}{age_tag}</span>
                <div style="margin-top:6px; color:#334155; font-size:0.95rem;">
                    <b>父：</b>{sire_name or '未登録'} ／ <b>母父：</b>{bms_name or '未登録'}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if not h_hist.empty:
            hm1, hm2, hm3, hm4 = st.columns(4)
            hm1.metric("戦績", f"{len(h_hist)}戦（{int(h_hist['1着'].sum())}勝 / 3着内{int(h_hist['3着内'].sum())}回）")
            avg_pos = h_hist["着順"].mean()
            hm2.metric("平均着順", f"{avg_pos:.1f} 着" if pd.notna(avg_pos) else "-")
            best_ag = h_hist["上がり3F"].min()
            hm3.metric("最速上がり3F", f"{best_ag:.1f} 秒" if pd.notna(best_ag) else "-")
            avg_4c = h_hist["4角順位"].mean()
            hm4.metric("平均4角位置", f"{avg_4c:.1f} 番手" if pd.notna(avg_4c) else "-")

        sub_tekisei, sub_h_pa, sub_seiseki = st.tabs([
            "適正",
            "通過順・上がり",
            "成績"
        ])

        with sub_tekisei:
            if h_hist.empty:
                st.info("過去レース結果がまだ登録されていません。")
            else:
                v_df = summarize_group(h_hist, ["競馬場"])
                d_df = summarize_group(h_hist, ["芝ダート", "距離"])
                c_df = summarize_group(h_hist, ["馬場状態"])

                tb1, tb2, tb3 = st.columns(3)
                with tb1:
                    st.markdown('<div class="section-title">競馬場別</div>', unsafe_allow_html=True)
                    st.dataframe(v_df[["競馬場", "出走数", "勝数", "複勝数", "平均着順"]], width="stretch", height=260, hide_index=True)
                with tb2:
                    st.markdown('<div class="section-title">距離別</div>', unsafe_allow_html=True)
                    st.dataframe(d_df[["芝ダート", "距離", "出走数", "勝数", "複勝数", "平均着順"]], width="stretch", height=260, hide_index=True)
                with tb3:
                    st.markdown('<div class="section-title">馬場状態別</div>', unsafe_allow_html=True)
                    st.dataframe(c_df[["馬場状態", "出走数", "勝数", "複勝数", "平均着順"]], width="stretch", height=260, hide_index=True)

        with sub_h_pa:
            if h_hist.empty:
                st.info("過去レース結果がまだ登録されていません。")
            else:
                st.markdown('<div class="section-title">レース別 通過順・上がり3F一覧</div>', unsafe_allow_html=True)
                render_table_with_rank_borders(
                    h_hist,
                    [
                        ("開催日", "開催日"),
                        ("競馬場", "競馬場"),
                        ("レース名", "レース名"),
                        ("距離", "距離"),
                        ("馬場状態", "馬場状態"),
                        ("着順", "着順表示"),
                        ("通過順位", "通過順位"),
                        ("上がり3F", "上がり3F"),
                        ("上がり順位", "上がり順位"),
                    ],
                )

        with sub_seiseki:
            if not h_up.empty:
                st.markdown('<div class="section-title">出走予定レース</div>', unsafe_allow_html=True)
                render_table_with_rank_borders(
                    h_up,
                    [
                        ("開催日", "開催日"),
                        ("競馬場", "競馬場"),
                        ("レース名", "レース名"),
                        ("芝/ダ", "芝ダート"),
                        ("距離", "距離"),
                        ("枠", "枠番"),
                        ("馬番", "馬番"),
                        ("斤量", "斤量"),
                        ("騎手名", "騎手名"),
                    ],
                )
            if not h_hist.empty:
                st.markdown('<div class="section-title">過去の出走成績一覧</div>', unsafe_allow_html=True)
                render_table_with_rank_borders(
                    h_hist,
                    [
                        ("開催日", "開催日"),
                        ("競馬場", "競馬場"),
                        ("レース名", "レース名"),
                        ("芝/ダ", "芝ダート"),
                        ("距離", "距離"),
                        ("馬場状態", "馬場状態"),
                        ("着順", "着順表示"),
                        ("人気", "人気"),
                        ("単勝オッズ", "単勝オッズ"),
                        ("騎手名", "騎手名"),
                        ("斤量", "斤量"),
                        ("タイム", "タイム"),
                        ("上がり3F", "上がり3F"),
                        ("通過順位", "通過順位"),
                    ],
                )
            else:
                st.info("過去成績がまだ登録されていません。")


# ==============================================================================
# ページ：ジョッキー（全騎手単体検索・成績・騎乗レース）
# ==============================================================================
elif selected_main_page == "ジョッキー":
    past_jockeys = df["騎手名"].dropna().str.strip().tolist() if not df.empty and "騎手名" in df.columns else []
    up_jockeys = upcoming_df["騎手名"].dropna().str.strip().tolist() if not upcoming_df.empty and "騎手名" in upcoming_df.columns else []
    all_jockeys = sorted({j for j in (past_jockeys + up_jockeys) if j})

    if not all_jockeys:
        st.warning("騎手データがまだありません。")
    else:
        target_j = st.session_state.pop("selected_jockey_target", None)
        col_j1, col_j2 = st.columns([1.5, 1])
        j_keyword = col_j1.text_input("騎手名で検索（一部入力でもOK）", "")
        matched_jockeys = [j for j in all_jockeys if j_keyword.strip() in j] if j_keyword.strip() else all_jockeys
        if not matched_jockeys:
            matched_jockeys = all_jockeys

        default_j_idx = 0
        if target_j and target_j in matched_jockeys:
            default_j_idx = matched_jockeys.index(target_j)

        selected_jockey = col_j2.selectbox("騎手を選択", matched_jockeys, index=default_j_idx)

        j_all_hist = df[df["騎手名"].str.strip() == selected_jockey].copy() if not df.empty else pd.DataFrame()
        j_up = upcoming_df[upcoming_df["騎手名"].str.strip() == selected_jockey].copy() if not upcoming_df.empty else pd.DataFrame()

        if not j_all_hist.empty:
            v_total = j_all_hist.dropna(subset=["着順"])
            all_runs = len(v_total)
            all_wins = int(v_total["1着"].sum())
            all_top3 = int(v_total["3着内"].sum())
            all_win_rate = (all_wins / all_runs * 100) if all_runs else 0.0
            all_top3_rate = (all_top3 / all_runs * 100) if all_runs else 0.0
            summary_line = (
                f"通算登録騎乗：<b>{all_runs}戦</b>（<b>{all_wins}勝</b> / 3着内<b>{all_top3}回</b>）"
                f" ／ 勝率 <b>{all_win_rate:.1f}%</b> ／ 複勝率 <b>{all_top3_rate:.1f}%</b>"
                f" ／ 出走予定 <b>{len(j_up)}鞍</b>"
            )
        else:
            summary_line = f"過去成績未登録 ／ 出走予定 <b>{len(j_up)}鞍</b>"

        st.markdown(
            f"""
            <div class="jockey-profile-card">
                <span style="font-size:1.5rem; font-weight:800; color:#0f3d2e;">🏇 {selected_jockey} 騎手</span>
                <div style="margin-top:6px; color:#334155; font-size:0.95rem;">
                    {summary_line}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if not j_all_hist.empty:
            j_start_d, j_end_d = render_period_filter(j_all_hist, "single_jockey_period")
            j_hist = filter_by_date_range(j_all_hist, j_start_d, j_end_d)
        else:
            j_hist = pd.DataFrame()

        sub_j_cond, sub_j_races = st.tabs([
            "条件別成績",
            "騎乗レース一覧"
        ])

        with sub_j_cond:
            if j_hist.empty:
                st.info("指定した期間に該当する過去騎乗成績がありません。")
            else:
                valid_j = j_hist.dropna(subset=["着順"])
                tot_j = len(valid_j)
                wj = int(valid_j["1着"].sum())
                pj = int(valid_j["3着内"].sum())
                rec_j = (valid_j["単勝払戻"].sum() / tot_j * 100) if tot_j else 0.0
                avg_pop_j = valid_j["人気"].mean()
                avg_fin_j = valid_j["着順"].mean()

                jm1, jm2, jm3, jm4, jm5, jm6 = st.columns(6)
                jm1.metric("騎乗数（期間内）", f"{tot_j} 戦")
                jm2.metric("勝利 / 3着内", f"{wj}勝 / {pj}回")
                jm3.metric("勝率", f"{wj / tot_j * 100:.1f}%" if tot_j else "-")
                jm4.metric("複勝率（3着内）", f"{pj / tot_j * 100:.1f}%" if tot_j else "-")
                jm5.metric("単勝回収率", f"{rec_j:.1f}%" if tot_j else "-")
                jm6.metric("平均人気 / 着順", f"{avg_pop_j:.1f} / {avg_fin_j:.1f}" if pd.notna(avg_pop_j) and pd.notna(avg_fin_j) else "-")

                jv_df = summarize_group(j_hist, ["競馬場"]).sort_values(["勝数", "複勝率(%)"], ascending=[False, False])
                jd_df = summarize_group(j_hist, ["芝ダート", "距離"]).sort_values(["芝ダート", "距離"])

                jt1, jt2 = st.columns(2)
                with jt1:
                    st.markdown('<div class="section-title">競馬場別の成績</div>', unsafe_allow_html=True)
                    st.dataframe(jv_df, width="stretch", height=320, hide_index=True)
                with jt2:
                    st.markdown('<div class="section-title">コース・距離別の成績</div>', unsafe_allow_html=True)
                    st.dataframe(jd_df, width="stretch", height=320, hide_index=True)

        with sub_j_races:
            if not j_up.empty:
                st.markdown('<div class="section-title">出走予定レース</div>', unsafe_allow_html=True)
                render_table_with_rank_borders(
                    j_up,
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

            if not j_hist.empty:
                st.markdown('<div class="section-title">過去の騎乗レース一覧</div>', unsafe_allow_html=True)
                j_race_view = j_hist.sort_values("開催日", ascending=False).copy()
                j_race_view["馬名表示"] = np.where(
                    j_race_view["性齢"] != "",
                    j_race_view["馬名"] + "（" + j_race_view["性齢"] + "）",
                    j_race_view["馬名"],
                )
                render_table_with_rank_borders(
                    j_race_view,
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
                        ("斤量", "斤量"),
                        ("タイム", "タイム"),
                        ("上がり3F", "上がり3F"),
                        ("通過順位", "通過順位"),
                    ],
                )
            elif j_up.empty:
                st.info("この騎手の騎乗レースデータがまだ登録されていません。")


# ==============================================================================
# ページ：もし買っていたら...
# ==============================================================================
elif selected_main_page == "もし買っていたら...":
    sub_input, sub_check, sub_rank = st.tabs([
        "印・買い目入力",
        "収支・結果照合",
        "友達ランキング"
    ])

    with sub_input:
        if upcoming_df.empty:
            st.info("出馬表（upcoming_entries.csv）がありません。枠順発表後に `python3 fetch_race.py` のモード2または3で取り込んでください。")
        else:
            player_name = st.text_input("プレイヤー名（自分や友達の名前）", value="自分", key="shared_player_name")
            current_author = player_name.strip() or "自分"

            upcoming_df["レース表示名"] = (
                upcoming_df["開催日"] + " | " + upcoming_df["競馬場"] + " | " + upcoming_df["レース名"] + " (" + upcoming_df["race_id"] + ")"
            )
            race_labels = upcoming_df["レース表示名"].unique().tolist()

            st.markdown('<div class="race-subtabs">', unsafe_allow_html=True)
            race_tabs = st.tabs(race_labels)
            st.markdown('</div>', unsafe_allow_html=True)

            for tab_idx, (r_tab, sel_race_lbl) in enumerate(zip(race_tabs, race_labels)):
                with r_tab:
                    r_entries = upcoming_df[upcoming_df["レース表示名"] == sel_race_lbl].copy()
                    r_id = r_entries["race_id"].iloc[0]
                    r_meta = r_entries.iloc[0]

                    hd_c1, hd_c2 = st.columns([3, 1.3])
                    hd_c1.markdown('<div class="section-title">出馬表 ＆ 予想印・共有コメント（馬名・騎手をクリックで詳細ページへ）</div>', unsafe_allow_html=True)
                    if hd_c2.button("💬 みんなの最新コメントを取得", key=f"refresh_comments_btn_{r_id}_{tab_idx}"):
                        st.rerun()

                    past_horses_set = set(df["馬名"].dropna().str.strip().tolist()) if not df.empty and "馬名" in df.columns else set()

                    col_widths = [0.48, 0.48, 2.65, 0.85, 1.05, 0.58, 1.35, 1.1, 1.1, 2.0]
                    marks_summary = {}
                    race_comments = comments_store.get(r_id, {})
                    rendered_horse_labels = []

                    h_cols = st.columns(col_widths)
                    headers = ["枠", "馬番", "馬名（性齢）", "印", "騎手名", "斤量", "前走", "父", "母父", "みんなのコメント"]
                    for col_obj, title in zip(h_cols, headers):
                        col_obj.markdown(f'<div class="unified-head">{title}</div>', unsafe_allow_html=True)

                    for row_i, (_, r) in enumerate(r_entries.iterrows()):
                        uma_num_str = str(int(r["馬番"])) if pd.notna(r["馬番"]) else "-"
                        uma_name = str(r["馬名"]).strip()
                        sex_age = str(r.get("性齢", "")).strip()
                        uma_label = f"{uma_name}（{sex_age}）" if sex_age else uma_name
                        jockey_name = str(r.get("騎手名", "")).strip()
                        prev_txt = prev_race_map.get(uma_name, "-")

                        has_horse_hist = uma_name in past_horses_set

                        mark_key = f"unified_mark_{r_id}_{current_author}_{row_i}_{uma_name}"
                        cur_mark = st.session_state.get(mark_key, "無印")
                        row_bg = get_mark_row_bg(cur_mark)

                        r_cols = st.columns(col_widths)
                        r_cols[0].markdown(
                            f'<div class="unified-row" style="background:{row_bg};">{render_waku_split_html(r.get("枠番", np.nan))}</div>',
                            unsafe_allow_html=True,
                        )
                        r_cols[1].markdown(
                            f'<div class="unified-row unified-cell-txt" style="background:{row_bg}; font-weight:700;">{uma_num_str}</div>',
                            unsafe_allow_html=True,
                        )

                        horse_btn_label = uma_label if has_horse_hist else f"{uma_label}（未登録）"
                        rendered_horse_labels.append(horse_btn_label)
                        if r_cols[2].button(
                            horse_btn_label,
                            key=f"u_horse_jump_{r_id}_{row_i}_{uma_name}",
                            disabled=not has_horse_hist,
                            width="stretch",
                        ):
                            jump_to_horse(uma_name)
                            st.rerun()

                        chosen_mark = r_cols[3].selectbox(
                            "予想印",
                            MARK_OPTIONS,
                            key=mark_key,
                            label_visibility="collapsed",
                        )
                        if chosen_mark != "無印":
                            marks_summary[uma_name] = chosen_mark

                        if jockey_name:
                            if r_cols[4].button(
                                jockey_name,
                                key=f"u_jockey_jump_{r_id}_{row_i}_{jockey_name}",
                                width="stretch",
                            ):
                                jump_to_jockey(jockey_name)
                                st.rerun()
                        else:
                            r_cols[4].markdown(f'<div class="unified-row unified-cell-txt" style="background:{row_bg};">-</div>', unsafe_allow_html=True)

                        r_cols[5].markdown(
                            f'<div class="unified-row unified-cell-txt" style="background:{row_bg};">{r.get("斤量", "")}</div>',
                            unsafe_allow_html=True,
                        )
                        r_cols[6].markdown(
                            f'<div class="unified-row unified-cell-txt" style="background:{row_bg};">{prev_txt}</div>',
                            unsafe_allow_html=True,
                        )
                        r_cols[7].markdown(
                            f'<div class="unified-row unified-cell-txt" style="background:{row_bg};">{r.get("父", "")}</div>',
                            unsafe_allow_html=True,
                        )
                        r_cols[8].markdown(
                            f'<div class="unified-row unified-cell-txt" style="background:{row_bg};">{r.get("母父", "")}</div>',
                            unsafe_allow_html=True,
                        )

                        horse_c_dict = race_comments.get(uma_name, {})
                        my_saved_c = horse_c_dict.get(current_author, "")
                        c_input_key = f"horse_comment_{r_id}_{current_author}_{row_i}_{uma_name}"

                        def _on_comment_change(rid=r_id, hname=uma_name, auth=current_author, k=c_input_key):
                            save_horse_comment(rid, hname, auth, st.session_state.get(k, ""))

                        r_cols[9].text_input(
                            "コメント",
                            value=my_saved_c,
                            placeholder=f"{current_author}のメモ（Enterで共有）",
                            key=c_input_key,
                            on_change=_on_comment_change,
                            label_visibility="collapsed",
                        )

                        if horse_c_dict:
                            badges_html = "".join(
                                f'<div class="shared-comment-box"><span class="comment-author-tag">{auth}</span>{txt}</div>'
                                for auth, txt in horse_c_dict.items()
                                if txt.strip()
                            )
                            if badges_html:
                                r_cols[9].markdown(badges_html, unsafe_allow_html=True)

                    apply_gold_style_to_horse_buttons(rendered_horse_labels)

                    st.markdown('<div class="section-title">仮想馬券の買い目（ボックス・流し・フォーメーション対応）</div>', unsafe_allow_html=True)
                    btn_c1, btn_c2, _ = st.columns([1.2, 1.4, 3.4])
                    if btn_c1.button("＋ 買い目を追加", key=f"add_bet_row_btn_{r_id}"):
                        st.session_state.bet_rows_count += 1
                        st.rerun()
                    if st.session_state.bet_rows_count > 1 and btn_c2.button("－ 最後の行を削除", key=f"del_bet_row_btn_{r_id}"):
                        st.session_state.bet_rows_count -= 1
                        st.rerun()

                    horse_choices = [f"{int(r['馬番'])}: {r['馬名']}" for _, r in r_entries.iterrows() if pd.notna(r["馬番"])]

                    def _parse_horse_choice_nums(picked_list: list[str]) -> list[int]:
                        return sorted(set(int(x.split(":")[0]) for x in picked_list))

                    draft_bets = []
                    total_all_points = 0
                    total_all_stake = 0

                    for idx in range(st.session_state.bet_rows_count):
                        st.markdown(f'<div class="bet-slot-card"><b>買い目 #{idx + 1}</b></div>', unsafe_allow_html=True)
                        b1, b2, b3, b4 = st.columns([1.15, 1.25, 1.2, 1.1])
                        row_bet_type = b1.selectbox("券種", BET_TYPES, key=f"bet_type_{r_id}_{idx}")
                        if row_bet_type in ("単勝", "複勝"):
                            row_buy_method = "単式"
                            b2.selectbox("買い方", ["単式"], disabled=True, key=f"bet_method_single_{r_id}_{idx}")
                        else:
                            row_buy_method = b2.selectbox("買い方", BUY_METHODS, key=f"bet_method_{r_id}_{idx}")

                        row_stake = b3.number_input(
                            "1点あたり金額（円）",
                            min_value=100,
                            max_value=100000,
                            value=100,
                            step=100,
                            key=f"bet_stake_{r_id}_{idx}",
                        )

                        box_nums: list[int] = []
                        axis_nums: list[int] = []
                        partner_nums: list[int] = []
                        f1_nums: list[int] = []
                        f2_nums: list[int] = []
                        f3_nums: list[int] = []
                        picked_labels: list[str] = []

                        if row_bet_type in ("単勝", "複勝") or row_buy_method == "ボックス":
                            picked_box = st.multiselect(
                                "選択する馬番",
                                horse_choices,
                                key=f"bet_box_{r_id}_{idx}",
                            )
                            box_nums = _parse_horse_choice_nums(picked_box)
                            picked_labels = picked_box
                        elif row_buy_method == "流し":
                            lf1, lf2 = st.columns(2)
                            picked_axis = lf1.multiselect(
                                "軸馬（1〜2頭）",
                                horse_choices,
                                key=f"bet_axis_{r_id}_{idx}",
                            )
                            picked_partners = lf2.multiselect(
                                "相手馬",
                                horse_choices,
                                key=f"bet_partners_{r_id}_{idx}",
                            )
                            axis_nums = _parse_horse_choice_nums(picked_axis)
                            partner_nums = _parse_horse_choice_nums(picked_partners)
                            picked_labels = picked_axis + picked_partners
                        elif row_buy_method == "フォーメーション":
                            need_3_cols = row_bet_type in ("3連複", "3連単")
                            if need_3_cols:
                                fc1, fc2, fc3 = st.columns(3)
                                p1 = fc1.multiselect("1頭目（1着候補）", horse_choices, key=f"bet_f1_{r_id}_{idx}")
                                p2 = fc2.multiselect("2頭目（2着候補）", horse_choices, key=f"bet_f2_{r_id}_{idx}")
                                p3 = fc3.multiselect("3頭目（3着候補）", horse_choices, key=f"bet_f3_{r_id}_{idx}")
                                f1_nums = _parse_horse_choice_nums(p1)
                                f2_nums = _parse_horse_choice_nums(p2)
                                f3_nums = _parse_horse_choice_nums(p3)
                                picked_labels = p1 + p2 + p3
                            else:
                                fc1, fc2 = st.columns(2)
                                p1 = fc1.multiselect("1頭目グループ", horse_choices, key=f"bet_f1_2_{r_id}_{idx}")
                                p2 = fc2.multiselect("2頭目グループ", horse_choices, key=f"bet_f2_2_{r_id}_{idx}")
                                f1_nums = _parse_horse_choice_nums(p1)
                                f2_nums = _parse_horse_choice_nums(p2)
                                picked_labels = p1 + p2

                        combos = generate_ticket_combos(
                            row_bet_type,
                            row_buy_method,
                            box_nums,
                            axis_nums,
                            partner_nums,
                            f1_nums,
                            f2_nums,
                            f3_nums,
                        )
                        row_pts = len(combos)
                        row_cost = row_pts * int(row_stake)
                        b4.metric("点数 / 金額", f"{row_pts}点 / {row_cost:,}円")

                        all_involved_nums = sorted(set(box_nums + axis_nums + partner_nums + f1_nums + f2_nums + f3_nums))
                        summary_preview = format_bet_summary_text({
                            "bet_type": row_bet_type,
                            "buy_method": row_buy_method,
                            "nums": box_nums,
                            "axis_nums": axis_nums,
                            "partner_nums": partner_nums,
                            "form_1": f1_nums,
                            "form_2": f2_nums,
                            "form_3": f3_nums,
                        })
                        st.markdown(f'<div class="bet-summary-chip">買い目プレビュー：<b>{summary_preview}</b>（{row_pts}点）</div>', unsafe_allow_html=True)

                        total_all_points += row_pts
                        total_all_stake += row_cost
                        draft_bets.append({
                            "bet_type": row_bet_type,
                            "buy_method": row_buy_method,
                            "nums": all_involved_nums,
                            "axis_nums": axis_nums,
                            "partner_nums": partner_nums,
                            "form_1": f1_nums,
                            "form_2": f2_nums,
                            "form_3": f3_nums,
                            "combos": [list(c) for c in combos],
                            "horses": sorted(set(picked_labels)),
                            "stake": int(row_stake),
                            "points": row_pts,
                        })

                    st.info(f"合計：**{st.session_state.bet_rows_count} 買い目 ／ {total_all_points} 点 ／ 仮想投資額：{total_all_stake:,} 円**")

                    if st.button("この印と仮想馬券をまとめて登録する", type="primary", key=f"save_bets_btn_{r_id}"):
                        valid_drafts = [d for d in draft_bets if d["points"] > 0]
                        if not valid_drafts:
                            st.error("少なくとも1つの買い目で、券種・買い方に必要な馬番を選択してください。")
                        else:
                            bet_list = bets_store.get("bets", [])
                            for d in valid_drafts:
                                bet_list.append({
                                    "player": current_author,
                                    "race_id": r_id,
                                    "開催日": r_meta["開催日"],
                                    "競馬場": r_meta["競馬場"],
                                    "レース名": r_meta["レース名"],
                                    "bet_type": d["bet_type"],
                                    "buy_method": d["buy_method"],
                                    "nums": d["nums"],
                                    "axis_nums": d["axis_nums"],
                                    "partner_nums": d["partner_nums"],
                                    "form_1": d["form_1"],
                                    "form_2": d["form_2"],
                                    "form_3": d["form_3"],
                                    "combos": d["combos"],
                                    "horses": d["horses"],
                                    "stake": d["stake"],
                                    "marks": marks_summary,
                                })
                            bets_store["bets"] = bet_list
                            save_json(BETS_PATH, bets_store)
                            st.success(f"{current_author} さんの仮想馬券を {len(valid_drafts)} 件（合計 {total_all_stake:,}円）登録しました！")

    with sub_check:
        bet_list = bets_store.get("bets", [])
        if not bet_list:
            st.info("まだ仮想馬券が登録されていません。「印・買い目入力」から登録してみてください。")
        else:
            calc_rows = []
            for idx, b in enumerate(bet_list):
                rid = b["race_id"]
                rp = payouts_store.get(rid, {}).get("payouts", {})
                r_res = df[df["race_id"] == rid] if ("race_id" in df.columns and not df.empty) else pd.DataFrame()
                if r_res.empty and not df.empty and b.get("開催日") and b.get("レース名"):
                    r_res = df[(df["開催日"] == b["開催日"]) & (df["レース名"] == b["レース名"])]

                status, inv, ret = calc_bet_payout(b, rp, r_res)
                marks_txt = " ".join(f"{v}{k}" for k, v in b.get("marks", {}).items())
                calc_rows.append({
                    "No": idx + 1,
                    "プレイヤー": b["player"],
                    "開催日": b.get("開催日", ""),
                    "レース名": b.get("レース名", rid),
                    "予想印": marks_txt or "-",
                    "券種・買い方": format_bet_summary_text(b),
                    "状態": status,
                    "投資額(円)": inv,
                    "回収額(円)": ret,
                    "収支(円)": ret - inv,
                })

            res_df = pd.DataFrame(calc_rows)
            st.dataframe(res_df, width="stretch", height=360, hide_index=True)

            won_rows = [r for r in calc_rows if r["回収額(円)"] > 0]
            if won_rows:
                st.markdown('<div class="section-title">当選した馬券</div>', unsafe_allow_html=True)
                for w in won_rows:
                    profit = w["収支(円)"]
                    profit_txt = f"+{profit:,}円" if profit >= 0 else f"{profit:,}円"
                    st.markdown(
                        f"""
                        <div class="win-ticket-card">
                            <div>
                                <span class="win-badge">的中</span>
                                <b>{w["プレイヤー"]}</b> ／ {w["開催日"]} {w["レース名"]}
                            </div>
                            <div style="margin-top:6px; font-size:0.92rem; color:#1e293b;">
                                買い目：<b>{w["券種・買い方"]}</b> ／ 予想印：{w["予想印"]}
                            </div>
                            <div style="margin-top:6px;">
                                <span class="win-amount">払戻 {w["回収額(円)"]:,}円</span>
                                <span style="margin-left:10px; font-size:0.88rem; color:#334155;">
                                    （投資 {w["投資額(円)"]:,}円 / 収支 {profit_txt}）
                                </span>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

            st.markdown("---")
            default_reset_name = st.session_state.get("shared_player_name", "自分")
            rst_c1, rst_c2 = st.columns(2)
            with rst_c1:
                my_target = st.text_input("リセット対象のプレイヤー名（自分の名前）", value=default_reset_name, key="reset_my_name")
                if st.button("自分の登録データのみリセットする"):
                    target_clean = my_target.strip()
                    remaining = [b for b in bet_list if b.get("player", "").strip() != target_clean]
                    deleted_cnt = len(bet_list) - len(remaining)
                    if deleted_cnt == 0:
                        st.warning(f"「{target_clean}」さんの登録データが見つかりませんでした。")
                    else:
                        save_json(BETS_PATH, {"bets": remaining})
                        st.success(f"「{target_clean}」さんの登録データ（{deleted_cnt}件）を削除しました。")
                        st.rerun()

            with rst_c2:
                owner_pw = st.text_input("オーナー専用：全員分の全削除パスワード", type="password", key="owner_reset_pw")
                if st.button("全員の登録データをすべて削除（オーナー専用）"):
                    if owner_pw == OWNER_PASSWORD:
                        save_json(BETS_PATH, {"bets": []})
                        st.success("全員分の登録データをすべて削除しました。")
                        st.rerun()
                    else:
                        st.error("オーナーパスワードが違います。")

    with sub_rank:
        bet_list = bets_store.get("bets", [])
        if not bet_list:
            st.info("まだ対戦データがありません。")
        else:
            rank_rows = []
            for b in bet_list:
                rid = b["race_id"]
                rp = payouts_store.get(rid, {}).get("payouts", {})
                r_res = df[df["race_id"] == rid] if ("race_id" in df.columns and not df.empty) else pd.DataFrame()
                status, inv, ret = calc_bet_payout(b, rp, r_res)
                if status.startswith("確定"):
                    rank_rows.append({
                        "プレイヤー": b["player"],
                        "投資額": inv,
                        "回収額": ret,
                        "的中": 1 if ret > 0 else 0,
                        "レース数": 1,
                    })
            if not rank_rows:
                st.info("結果確定済みの仮想馬券がまだありません。レース後に `python3 fetch_race.py` モード1で結果を取り込むとランキングが集計されます。")
            else:
                rdf = pd.DataFrame(rank_rows)
                board = (
                    rdf.groupby("プレイヤー")
                    .agg(
                        参加数=("レース数", "sum"),
                        的中数=("的中", "sum"),
                        総投資額=("投資額", "sum"),
                        総回収額=("回収額", "sum"),
                    )
                    .reset_index()
                )
                board["収支(円)"] = board["総回収額"] - board["総投資額"]
                board["回収率(%)"] = (board["総回収額"] / board["総投資額"] * 100).round(1)
                board["的中率(%)"] = (board["的中数"] / board["参加数"] * 100).round(1)
                board = board.sort_values(["回収率(%)", "収支(円)"], ascending=[False, False]).reset_index(drop=True)
                board.insert(0, "順位", [f"👑 {i+1}位" if i == 0 else f"{i+1}位" for i in range(len(board))])

                st.dataframe(board, width="stretch", height=300, hide_index=True)


# ==============================================================================
# ページ：今週の川田さん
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
        "川田の怒りゲージ"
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
                f"""
                <div class="face-box" style="border:3px solid {border_col};">
                    {face_html}
                </div>
                """,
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
