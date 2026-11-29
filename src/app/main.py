"""
Ứng dụng Bảng điều khiển Bộ lọc Cổ phiếu Thông minh (Smart Stock Screener).
Hệ thống Hỗ trợ Quyết định Đầu tư & Tư vấn Môi giới Dựa trên Vi cấu trúc Thị trường.
Đồ án cá nhân: FinTech với VPBankS NEO API & SSI FastConnect API v3.
Sinh viên thực hiện: Nguyễn Hà Yến Vy - K244141706.
Khoa Tài chính - Ngân hàng, Trường Đại học Kinh tế - Luật (UEL).
"""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Tự động nạp thư mục gốc dự án vào sys.path để chạy mọi môi trường không bị lỗi ModuleNotFoundError: No module named 'src'
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.analytics.ranking import MultiFactorRankingEngine
from src.app.universe import resolve_universe_choice
from src.neo_api.client import NeoApiClient, NeoApiError
from src.neo_api.config import settings

# Múi giờ Việt Nam (UTC+7)
VN_TZ = timezone(timedelta(hours=7))

# Thiết lập cấu hình trang
st.set_page_config(
    page_title="NEO Screener | FinTech UEL",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS cho giao diện chuyên nghiệp
st.markdown("""
<style>
    :root {
        --ink: #0F172A;
        --muted: #64748B;
        --line: #E2E8F0;
        --panel: #FFFFFF;
        --canvas: #F4F7FB;
        --blue: #2563EB;
    }

    .stApp {
        background: var(--canvas);
        color: var(--ink);
    }

    [data-testid="stSidebar"] {
        width: 300px;
        background: #FFFFFF;
        border-right: 1px solid var(--line);
    }

    [data-testid="stSidebar"] > div:first-child {
        padding-top: 1.25rem;
    }

    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
        color: var(--ink);
        letter-spacing: 0;
    }

    .main-header {
        font-size: 24px;
        line-height: 1.2;
        font-weight: 750;
        color: var(--ink);
        margin: 4px 0 6px;
        letter-spacing: 0;
    }

    .sub-header {
        max-width: 920px;
        font-size: 13px;
        line-height: 1.65;
        color: var(--muted);
        margin-bottom: 12px;
    }

    .status-box {
        min-height: 82px;
        background: var(--panel);
        border: 1px solid var(--line);
        border-left: 3px solid var(--blue);
        border-radius: 6px;
        padding: 10px 12px;
        font-size: 13px;
        line-height: 1.55;
    }

    [data-testid="stMetric"] {
        min-height: 82px;
        background: var(--panel);
        border: 1px solid var(--line);
        border-left: 3px solid var(--blue);
        border-radius: 6px;
        padding: 10px 12px;
    }

    [data-testid="stMetricLabel"] { color: var(--muted); font-size: 13px; }
    [data-testid="stMetricValue"] { color: var(--ink); font-size: 16px; font-weight: 700; }
    [data-testid="stMetricDelta"] { color: var(--muted); font-size: 12px; white-space: normal; }

    [data-testid="stVerticalBlock"] { gap: 0.65rem; }

    [data-testid="stAppViewContainer"] > .main {
        background: var(--canvas);
    }

    [data-testid="stHeader"] {
        background: transparent;
        height: 0;
    }

    [data-testid="stToolbar"],
    [data-testid="stFooter"] {
        visibility: hidden;
    }

    [data-testid="stMainBlockContainer"] {
        max-width: 1500px;
        padding-top: 1.25rem;
        padding-left: 2rem;
        padding-right: 2rem;
    }

    [data-testid="stDataFrame"] {
        border: 1px solid var(--line);
        border-radius: 6px;
        overflow: hidden;
        background: var(--panel);
    }

    [data-testid="stTable"] {
        border: 1px solid var(--line);
        border-radius: 6px;
        overflow: hidden;
    }

    [data-testid="stTextArea"] textarea {
        background: #FFFFFF;
        border: 1px solid var(--line);
        border-radius: 6px;
        color: var(--ink);
        font-size: 13px;
    }

    [data-testid="stSelectbox"] > div > div,
    [data-testid="stMultiselect"] > div > div,
    [data-testid="stTextInput"] > div > div {
        border-radius: 6px;
    }

    .stTabs [data-baseweb="tab-list"] { gap: 6px; border-bottom: 1px solid var(--line); }
    .stTabs [data-baseweb="tab"] { height: 42px; padding: 0 14px; border-radius: 6px 6px 0 0; }
    .stTabs [aria-selected="true"] { color: var(--blue); border-bottom: 2px solid var(--blue); }

    .stButton > button {
        min-height: 38px;
        border: 1px solid var(--line);
        border-radius: 6px;
        background: #FFFFFF;
        color: var(--ink);
        font-weight: 600;
    }

    .stButton > button:hover {
        border-color: var(--blue);
        color: var(--blue);
        background: #F8FAFF;
    }

    @media (max-width: 900px) {
        [data-testid="stSidebar"] {
            width: 260px;
        }

        [data-testid="stMainBlockContainer"] {
            padding-left: 1rem;
            padding-right: 1rem;
        }

        [data-testid="column"] {
            width: 100% !important;
            flex: 1 1 100% !important;
            min-width: 100% !important;
        }

        .main-header {
            font-size: 21px;
        }

        [data-testid="stMetric"] {
            min-height: 76px;
        }
    }

    .strategy-card {
        background: var(--panel);
        border: 1px solid var(--line);
        border-left: 3px solid var(--blue);
        border-radius: 6px;
        padding: 14px;
        box-shadow: none;
        margin-bottom: 12px;
    }
    .badge-buy {
        background-color: #DCFCE7;
        color: #166534;
        padding: 3px 8px;
        border-radius: 4px;
        font-weight: 600;
    }
    .badge-hold {
        background-color: #FEF3C7;
        color: #92400E;
        padding: 3px 8px;
        border-radius: 4px;
        font-weight: 600;
    }
    .badge-alert {
        background-color: #FEE2E2;
        color: #991B1B;
        padding: 3px 8px;
        border-radius: 4px;
        font-weight: 600;
    }
    .market-breadth {
        min-height: 82px;
        white-space: nowrap;
        overflow: visible;
        font-size: clamp(13px, 1vw, 16px);
        color: #0F172A;
        border-left: 3px solid #2563EB;
        padding: 10px 12px;
        background: #FFFFFF;
        border: 1px solid var(--line);
        border-radius: 6px;
        box-sizing: border-box;
    }

    .summary-card {
        position: relative;
        min-height: 82px;
        margin-bottom: 10px;
        padding: 10px 12px;
        border: 1px solid var(--line);
        border-left: 3px solid var(--accent, var(--blue));
        border-radius: 10px;
        background:
            radial-gradient(circle at 92% 18%, color-mix(in srgb, var(--accent, var(--blue)) 8%, transparent), transparent 34px),
            #FFFFFF;
        box-shadow: 0 5px 14px rgba(15, 23, 42, 0.045);
        transition: transform 180ms ease, box-shadow 180ms ease, border-color 180ms ease;
        animation: chart-emerge 560ms cubic-bezier(.2,.8,.2,1) both;
    }

    .summary-card:hover {
        transform: translateY(-3px);
        border-color: color-mix(in srgb, var(--accent, var(--blue)) 38%, var(--line));
        box-shadow: 0 12px 24px rgba(15, 23, 42, 0.10);
    }

    .summary-card::after {
        content: attr(data-tooltip);
        position: absolute;
        z-index: 20;
        left: 50%;
        bottom: calc(100% + 8px);
        width: max-content;
        max-width: 220px;
        transform: translate(-50%, 5px);
        padding: 7px 9px;
        border: 1px solid rgba(37, 99, 235, 0.25);
        border-radius: 7px;
        background: #0F172A;
        color: #FFFFFF;
        font-size: 11px;
        line-height: 1.45;
        text-align: center;
        box-shadow: 0 8px 18px rgba(15, 23, 42, 0.18);
        opacity: 0;
        visibility: hidden;
        pointer-events: none;
        transition: opacity 160ms ease, transform 160ms ease, visibility 160ms ease;
    }

    .summary-card:hover::after {
        opacity: 1;
        visibility: visible;
        transform: translate(-50%, 0);
    }

    .summary-card-title {
        margin-bottom: 5px;
        color: #64748B;
        font-size: 12px;
        font-weight: 700;
    }

    .summary-card-value {
        color: #0F172A;
        font-size: 20px;
        line-height: 1.12;
        font-weight: 800;
        letter-spacing: -0.2px;
    }

    .summary-card-delta {
        margin-top: 7px;
        color: #64748B;
        font-size: 12px;
        font-weight: 600;
    }

    [data-testid="stMarkdownContainer"] h3 {
        margin: 4px 0 8px;
        padding: 12px 14px;
        border: 1px solid var(--line);
        border-left: 4px solid var(--blue);
        border-radius: 10px;
        background:
            radial-gradient(circle at 96% 20%, rgba(37, 99, 235, 0.07), transparent 45px),
            #FFFFFF;
        box-shadow: 0 5px 14px rgba(15, 23, 42, 0.045);
        color: #0F172A;
        line-height: 1.25;
    }

    [data-testid="stMarkdownContainer"] h4,
    [data-testid="stMarkdownContainer"] h5 {
        color: #0F172A;
        font-weight: 800;
    }

    [data-testid="stDataFrame"],
    [data-testid="stTable"] {
        border: 1px solid var(--line);
        border-left: 4px solid var(--blue);
        border-radius: 10px;
        background: #FFFFFF;
        box-shadow: 0 7px 18px rgba(15, 23, 42, 0.055);
        overflow: hidden;
        transition: transform 180ms ease, box-shadow 180ms ease;
    }

    [data-testid="stDataFrame"]:hover,
    [data-testid="stTable"]:hover {
        transform: translateY(-3px);
        box-shadow: 0 12px 24px rgba(15, 23, 42, 0.10);
    }

    [data-testid="stTable"] th {
        background: #F8FAFC !important;
        color: #334155 !important;
        font-weight: 800;
    }

    [data-testid="stTable"] td {
        color: #334155;
    }

    [data-testid="stSelectbox"] {
        border: 1px solid var(--line);
        border-left: 4px solid var(--blue);
        border-radius: 10px;
        background: #FFFFFF;
        padding: 8px 10px 10px;
        box-shadow: 0 5px 14px rgba(15, 23, 42, 0.045);
        transition: transform 180ms ease, box-shadow 180ms ease;
    }

    [data-testid="stSelectbox"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 20px rgba(15, 23, 42, 0.08);
    }

    .strategy-card {
        border: 1px solid var(--line);
        border-left: 4px solid var(--blue);
        border-radius: 10px;
        background:
            radial-gradient(circle at 95% 12%, rgba(37, 99, 235, 0.07), transparent 48px),
            #FFFFFF;
        box-shadow: 0 7px 18px rgba(15, 23, 42, 0.055);
        transition: transform 180ms ease, box-shadow 180ms ease;
    }

    .strategy-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 12px 24px rgba(15, 23, 42, 0.10);
    }

    [data-testid="stTextArea"] {
        border: 1px solid var(--line);
        border-left: 4px solid #2563EB;
        border-radius: 10px;
        background: #FFFFFF;
        padding: 10px;
        box-shadow: 0 7px 18px rgba(15, 23, 42, 0.055);
    }

    [data-testid="stProgress"] {
        border-radius: 8px;
        border: 1px solid var(--line);
        background: #FFFFFF;
        padding: 7px;
    }

    [data-testid="stAlert"] {
        border: 1px solid var(--line);
        border-left: 4px solid #2563EB;
        border-radius: 10px;
        background: #FFFFFF;
        box-shadow: 0 5px 14px rgba(15, 23, 42, 0.045);
    }

    .academic-card {
        margin: 8px 0 12px;
        padding: 18px 20px;
        border: 1px solid var(--line);
        border-left: 4px solid var(--blue);
        border-radius: 10px;
        background:
            radial-gradient(circle at 96% 8%, rgba(37, 99, 235, 0.06), transparent 60px),
            #FFFFFF;
        box-shadow: 0 7px 18px rgba(15, 23, 42, 0.055);
        transition: transform 180ms ease, box-shadow 180ms ease;
    }

    .academic-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 12px 24px rgba(15, 23, 42, 0.10);
    }

    [data-testid="stPlotlyChart"] {
        position: relative;
        isolation: isolate;
        overflow: visible;
        border: 1px solid rgba(226, 232, 240, 0.95);
        border-radius: 12px;
        background:
            radial-gradient(circle at 50% 20%, rgba(37, 99, 235, 0.10), transparent 42%),
            linear-gradient(145deg, #FFFFFF 0%, #F8FAFF 100%);
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.07);
        transition:
            transform 220ms cubic-bezier(.2,.8,.2,1),
            box-shadow 220ms ease,
            border-color 220ms ease;
        animation: chart-emerge 650ms cubic-bezier(.2,.8,.2,1) both;
    }

    [data-testid="stPlotlyChart"]::before {
        content: "";
        position: absolute;
        z-index: -1;
        inset: -1px;
        border-radius: 12px;
        opacity: 0;
        background: conic-gradient(
            from 0deg,
            transparent 0deg,
            rgba(37, 99, 235, 0.32) 55deg,
            transparent 120deg,
            transparent 360deg
        );
        transition: opacity 220ms ease;
        animation: chart-orbit 5s linear infinite;
    }

    [data-testid="stPlotlyChart"]:hover {
        transform: translateY(-5px) scale(1.006);
        border-color: rgba(37, 99, 235, 0.38);
        box-shadow:
            0 18px 38px rgba(37, 99, 235, 0.14),
            0 8px 18px rgba(15, 23, 42, 0.08);
    }

    [data-testid="stPlotlyChart"]:hover::before {
        opacity: 1;
    }

    [data-testid="stPlotlyChart"] .modebar {
        right: 10px !important;
        top: 8px !important;
        border-radius: 8px;
        background: rgba(255, 255, 255, 0.92) !important;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.12);
        opacity: 0;
        transform: translateY(-4px);
        transition: opacity 180ms ease, transform 180ms ease;
    }

    [data-testid="stPlotlyChart"]:hover .modebar {
        opacity: 1;
        transform: translateY(0);
    }

    .gauge-chart-host {
        height: 0;
        margin: 0;
        padding: 0;
    }

    .gauge-chart-host + [data-testid="stElementContainer"] [data-testid="stPlotlyChart"] {
        border: 0;
        border-radius: 0;
        background: transparent;
        box-shadow: none;
        animation: none;
        overflow: visible;
    }

    .gauge-chart-host + [data-testid="stElementContainer"] [data-testid="stPlotlyChart"]:hover {
        transform: none;
        box-shadow: none;
        border: 0;
    }

    .gauge-chart-host + [data-testid="stElementContainer"] [data-testid="stPlotlyChart"]::before {
        display: none;
    }

    @keyframes chart-emerge {
        from {
            opacity: 0;
            transform: translateY(14px) scale(0.985);
            filter: blur(3px);
        }
        to {
            opacity: 1;
            transform: translateY(0) scale(1);
            filter: blur(0);
        }
    }

    @keyframes chart-orbit {
        to {
            transform: rotate(360deg);
        }
    }

    @media (prefers-reduced-motion: reduce) {
        [data-testid="stPlotlyChart"],
        [data-testid="stPlotlyChart"]::before {
            animation: none !important;
            transition: none !important;
        }
    }
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def get_neo_client():
    client = NeoApiClient()
    try:
        client.authenticate()
    except Exception:
        pass
    return client


def format_currency(val):
    if pd.isna(val) or val is None:
        return "N/A"
    abs_val = abs(val)
    if abs_val >= 1e9:
        return f"{val/1e9:+.2f} tỷ"
    elif abs_val >= 1e6:
        return f"{val/1e6:+.1f} tr"
    return f"{val:+,.0f}"


# --- KHỞI TẠO CLIENT & TẢI DỮ LIỆU ---
client = get_neo_client()

# --- SIDEBAR: Cấu hình & Bộ lọc ---
with st.sidebar:
    st.title("NEO API Screener")
    st.caption("Sinh viên: Nguyễn Hà Yến Vy (K244141706)")
    st.markdown("---")
    
    st.subheader("⚙️ Nguồn dữ liệu & Bảo mật")
    universe_options = [
        "ALL (100% Toàn bộ Thị trường: HOSE, HNX, UPCOM)",
        "VN30 (30 Cổ phiếu Lớn nhất HOSE)",
        "HOSE (Sở GDCK TP.HCM)",
        "HNX (Sở GDCK Hà Nội)",
        "UPCOM (Thị trường Đăng ký Giao dịch)",
    ]
    universe_choice = st.selectbox(
        "Phạm vi dữ liệu thị trường:",
        universe_options,
        index=0 if settings.DEFAULT_UNIVERSE == "ALL" else 1,
    )
    universe_key = resolve_universe_choice(universe_choice)

    st.markdown("---")
    st.subheader("🎯 Chiến lược Phân bổ & Bộ lọc")
    filter_strategy = st.multiselect(
        "Chiến lược hành động:",
        options=["🚀 Mua Bứt Phá", "🛡️ Tích Lũy Gom", "⚪ Quan Sát", "⚠️ Cảnh Báo Bán"],
        default=["🚀 Mua Bứt Phá", "🛡️ Tích Lũy Gom"]
    )
    
    min_score = st.slider("Điểm tổng hợp tối thiểu:", min_value=0, max_value=100, value=50, step=5)
    filter_normal_status = st.checkbox("Chỉ mã giao dịch bình thường (NORMAL)", value=True)
    filter_obi_positive = st.checkbox("Chỉ lấy mã Cầu mua áp đảo (OBI > 0)", value=False)
    filter_foreign_buy = st.checkbox("Chỉ lấy mã Khối ngoại mua ròng", value=False)
    
    st.markdown("---")
    if st.button("🔄 Làm mới dữ liệu", use_container_width=True):
        st.cache_data.clear()
        st.rerun()


# --- HEADER: Trạng thái & Tiêu đề ---
now_vn = datetime.now(VN_TZ).strftime("%d/%m/%Y %H:%M:%S (UTC+7)")

try:
    with st.spinner("Đang tải dữ liệu thực tế từ thị trường chứng khoán Việt Nam..."):
        snapshots = client.get_market_universe(universe=universe_key)
    conn_status = client.get_connection_status()
except NeoApiError as exc:
    st.error(f"Không thể kết nối hoặc lấy dữ liệu thị trường: {exc}")
    st.stop()

col_title, col_status = st.columns([2.7, 1.3])
with col_title:
    st.markdown('<div class="main-header">BỘ LỌC CỔ PHIẾU THÔNG MINH ĐA NHÂN TỐ</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="sub-header">'
        f'<b>Mục tiêu:</b> Lọc và xếp hạng cổ phiếu theo OBI sổ lệnh, thanh khoản, dòng tiền khối ngoại và động lượng trong phiên. '
        f'<b>Người dùng:</b> Nhà đầu tư cá nhân chủ động, chuyên viên môi giới và giảng viên/người học FinTech. '
        f'<b>Dữ liệu:</b> Thực tế, Zero Mock | Cập nhật truy vấn: <b>{now_vn}</b>'
        f'</div>',
        unsafe_allow_html=True,
    )

with col_status:
    provider_name = conn_status["active_provider"]
    is_neo = "VPBankS" in provider_name
    badge_icon = "🟢" if is_neo else "🔵"
    st.markdown(f"""
    <div class="status-box">
        <b>{badge_icon} Nguồn cấp:</b> {provider_name}<br>
        <b>🛡️ Whitelist:</b> {'Đạt' if conn_status['is_ip_matched'] else 'Không đạt hoặc không hiển thị'}<br>
        <b>🔐 Khóa SSI FastConnect:</b> {'Đã xác thực v3' if settings.SSI_API_KEY else 'Cổng iBoard'}
    </div>
    """, unsafe_allow_html=True)


# --- TÍNH TOÁN XẾP HẠNG ĐA NHÂN TỐ & CHIẾN LƯỢC HÀNH ĐỘNG THỰC CHIẾN ---
ranking_engine = MultiFactorRankingEngine()
ranked_results = ranking_engine.rank_universe(snapshots)

snapshot_dict = {s.symbol: s for s in snapshots}
data_rows = []
all_total_bid_vol = 0
all_total_ask_vol = 0

for r in ranked_results:
    snap = snapshot_dict[r.symbol]
    order_book = snap.order_book
    bid_volume = sum(level.volume for level in order_book.bids) if order_book else 0
    ask_volume = sum(level.volume for level in order_book.asks) if order_book else 0
    all_total_bid_vol += bid_volume
    all_total_ask_vol += ask_volume
    
    obi_value = (bid_volume - ask_volume) / (bid_volume + ask_volume) if (bid_volume + ask_volume) > 0 else float("nan")
    foreign_net = snap.foreign_trade.net_value if snap.foreign_trade else None
    score = r.composite_score if r.composite_score is not None else float("nan")
    
    # 🎯 PHÂN LOẠI CHIẾN LƯỢC HÀNH ĐỘNG THỰC CHIẾN (Actionable Playbook)
    if pd.notna(score) and score >= 70 and pd.notna(obi_value) and obi_value > 0.15:
        strategy = "🚀 Mua Bứt Phá"
        alloc = "Chỉ tham khảo mô phỏng"
    elif pd.notna(score) and score >= 55 and pd.notna(obi_value) and obi_value > 0.0:
        strategy = "🛡️ Tích Lũy Gom"
        alloc = "Chỉ tham khảo mô phỏng"
    elif pd.notna(obi_value) and obi_value < -0.20 or (pd.notna(score) and score < 40):
        strategy = "⚠️ Cảnh Báo Bán"
        alloc = "Không đề xuất giao dịch"
    else:
        strategy = "⚪ Quan Sát"
        alloc = "Không đề xuất giao dịch"

    data_rows.append({
        "Mã CP": r.symbol,
        "Sàn": snap.market_code or "HOSE",
        "Trạng thái": snap.trading_status or "NORMAL",
        "Giá (VNĐ)": snap.last_price,
        "Thay đổi (%)": snap.pct_change if snap.pct_change is not None else float("nan"),
        "Tổng KL khớp": snap.total_volume,
        "Tổng GTGD": snap.total_value,
        "OBI Sổ lệnh": obi_value,
        "Khối ngoại ròng": foreign_net if foreign_net is not None else float("nan"),
        "Điểm Tổng Hợp": score,
        "Phân Hạng": r.ranking_tier,
        "Chiến lược": strategy,
        "Trạng thái phân tích": alloc,
        "Động lượng": r.momentum_score,
        "Thanh khoản": r.liquidity_score,
        "Khối ngoại": r.foreign_score,
        "Cung - Cầu (OBI)": r.order_book_imbalance_score,
        "Tín hiệu phân tích": r.signal_summary
    })

df_all = pd.DataFrame(data_rows)

if df_all.empty:
    st.warning("Không có dữ liệu cổ phiếu hợp lệ để phân tích trong lần cập nhật này.")
    st.info("Ứng dụng không áp dụng điểm xếp hạng giả lập. Hãy kiểm tra kết nối API, bộ lọc universe hoặc cấu hình biến môi trường, sau đó bấm 'Làm mới dữ liệu'.")
    st.stop()

market_coverage = df_all.groupby("Sàn").size().to_dict() if "Sàn" in df_all else {}
coverage_text = " | ".join(
    f"{market}: {market_coverage.get(market, 0):,} mã"
    for market in ("HOSE", "HNX", "UPCOM")
)
st.caption(f"Universe live: {len(df_all):,} mã duy nhất | {coverage_text}")

latest_timestamp = max((s.timestamp for s in snapshots if s.timestamp is not None), default=None)
if latest_timestamp is not None:
    latest_vn = latest_timestamp.astimezone(VN_TZ).strftime("%d/%m/%Y %H:%M:%S (UTC+7)")
    st.caption(f"Thời điểm dữ liệu gần nhất: {latest_vn}")

# Áp dụng bộ lọc
df_filtered = df_all.copy()
if "Điểm Tổng Hợp" in df_filtered.columns:
    df_filtered = df_filtered[df_filtered["Điểm Tổng Hợp"] >= min_score]
if filter_strategy:
    df_filtered = df_filtered[df_filtered["Chiến lược"].isin(filter_strategy)]
if filter_normal_status:
    df_filtered = df_filtered[df_filtered["Trạng thái"] == "NORMAL"]
if filter_obi_positive:
    df_filtered = df_filtered[df_filtered["OBI Sổ lệnh"] > 0]
if filter_foreign_buy:
    df_filtered = df_filtered[df_filtered["Khối ngoại ròng"] > 0]

# --- METRIC CARDS & ĐỒNG HỒ ÁP LỰC VI CẤU TRÚC TOÀN THỊ TRƯỜNG ---
st.markdown("### 📊 Tổng quan Áp lực Vi cấu trúc & Sức mạnh Dòng tiền")

col_gauge, col_m1, col_m2, col_m3 = st.columns([1.5, 1, 1, 1])

# Tính toán Market OBI
market_obi = ((all_total_bid_vol - all_total_ask_vol) / (all_total_bid_vol + all_total_ask_vol) * 100) if (all_total_bid_vol + all_total_ask_vol) > 0 else 0
if market_obi > 20:
    market_obi_status = "Cầu mua áp đảo"
    market_obi_color = "#16A34A"
elif market_obi < -20:
    market_obi_status = "Cung bán áp đảo"
    market_obi_color = "#DC2626"
else:
    market_obi_status = "Cung - cầu cân bằng"
    market_obi_color = "#2563EB"

with col_gauge:
    st.markdown('<div class="gauge-chart-host"></div>', unsafe_allow_html=True)
    fig_gauge = go.Figure(go.Indicator(
        mode="gauge+number",
        value=market_obi,
        number={
            "suffix": "%",
            "valueformat": "+.1f",
            "font": {"size": 48, "color": market_obi_color, "family": "Arial"},
        },
        gauge={
            "shape": "angular",
            "axis": {
                "range": [-100, 100],
                "tickmode": "array",
                "tickvals": [-100, -50, 0, 50, 100],
                "ticktext": ["−100", "−50", "0", "+50", "+100"],
                "tickcolor": "#94A3B8",
                "tickfont": {"size": 11, "color": "#64748B"},
                "tickwidth": 0,
            },
            "bar": {
                "color": market_obi_color,
                "thickness": 0.11,
            },
            "bgcolor": "#FFFFFF",
            "borderwidth": 0,
            "steps": [
                {"range": [-100, -60], "color": "#FEE2E2"},
                {"range": [-60, -20], "color": "#FECDD3"},
                {"range": [-20, 20], "color": "#EEF2F7"},
                {"range": [20, 60], "color": "#DCFCE7"},
                {"range": [60, 100], "color": "#BBF7D0"},
            ],
            "threshold": {
                "line": {"color": market_obi_color, "width": 3},
                "thickness": 0.11,
                "value": market_obi,
            },
        }
    ))
    fig_gauge.add_annotation(
        text=f"<b>{market_obi_status}</b>",
        x=0.5,
        y=0.02,
        xref="paper",
        yref="paper",
        showarrow=False,
        font={"size": 13, "color": market_obi_color, "family": "Arial"},
        bgcolor="rgba(255,255,255,0.96)",
        bordercolor=market_obi_color,
        borderwidth=1,
        borderpad=7,
    )
    fig_gauge.add_trace(go.Scatter(
        x=[-100, -50, 0, 50, 100],
        y=[0, 0, 0, 0, 0],
        mode="markers",
        marker={"size": 38, "color": "rgba(0,0,0,0)", "line": {"width": 0}},
        hovertemplate=(
            "<b>Market OBI</b><br>"
            "Áp lực cung-cầu: <b>%{customdata:+.1f}%</b>"
            "<br>Trạng thái: " + market_obi_status +
            "<extra></extra>"
        ),
        customdata=[market_obi] * 5,
        showlegend=False,
    ))
    fig_gauge.update_layout(
        height=210,
        margin=dict(l=24, r=24, t=20, b=8),
        hovermode="closest",
        hoverlabel={
            "bgcolor": "#0F172A",
            "bordercolor": "#2563EB",
            "font": {"color": "#FFFFFF", "size": 13},
        },
        paper_bgcolor="rgba(255,255,255,0)",
        plot_bgcolor="rgba(255,255,255,0)",
        transition={"duration": 420, "easing": "cubic-in-out"},
        xaxis={"visible": False, "range": [-100, 100]},
        yaxis={"visible": False, "range": [-1, 1]},
    )
    st.plotly_chart(fig_gauge, use_container_width=True)

with col_m1:
    strong_count = (df_all["Chiến lược"] == "🚀 Mua Bứt Phá").sum()
    st.markdown(
        f'<div class="summary-card" style="--accent:#16A34A" data-tooltip="Cổ phiếu hội tụ áp lực cầu mua và dòng tiền mạnh">'
        f'<div class="summary-card-title">🚀 Tín hiệu Mua Bứt Phá</div>'
        f'<div class="summary-card-value">{strong_count} mã</div>'
        f'<div class="summary-card-delta" style="color:#166534">↑ Hội tụ Cầu &amp; Dòng tiền</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
    advances = (df_all["Thay đổi (%)"] > 0).sum()
    declines = (df_all["Thay đổi (%)"] < 0).sum()
    st.markdown(
        f'<div class="summary-card" style="--accent:#2563EB" data-tooltip="Số mã tăng trừ số mã giảm trong rổ đang phân tích">'
        f'<div class="summary-card-title">⚖️ Độ rộng Thị trường</div>'
        f'<div class="summary-card-value">{advances} Tăng / {declines} Giảm</div>'
        f'<div class="summary-card-delta" style="color:#2563EB">{advances - declines:+d} mã</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

with col_m2:
    accum_count = (df_all["Chiến lược"] == "🛡️ Tích Lũy Gom").sum()
    st.markdown(
        f'<div class="summary-card" style="--accent:#0284C7" data-tooltip="Cổ phiếu có tín hiệu tích lũy và cầu mua duy trì">'
        f'<div class="summary-card-title">🛡️ Tín hiệu Tích Lũy Gom</div>'
        f'<div class="summary-card-value">{accum_count} mã</div>'
        f'<div class="summary-card-delta" style="color:#0284C7">→ Dòng tiền âm thầm gom</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
    foreign_net_values = df_all["Khối ngoại ròng"].dropna()
    total_foreign_net = foreign_net_values.sum() if not foreign_net_values.empty else None
    foreign_net_text = format_currency(total_foreign_net) if total_foreign_net is not None else "N/A"
    st.markdown(
        f'<div class="summary-card" style="--accent:#7C3AED" data-tooltip="Tổng giá trị mua ròng trừ bán ròng của khối ngoại">'
        f'<div class="summary-card-title">🌐 Khối Ngoại Mua/Bán Ròng</div>'
        f'<div class="summary-card-value">{foreign_net_text}</div>'
        f'<div class="summary-card-delta" style="color:#7C3AED">↔ Tác động dòng vốn</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

with col_m3:
    alert_count = (df_all["Chiến lược"] == "⚠️ Cảnh Báo Bán").sum()
    st.markdown(
        f'<div class="summary-card" style="--accent:#DC2626" data-tooltip="Cổ phiếu có cung bán đè hoặc điểm đa nhân tố thấp">'
        f'<div class="summary-card-title">⚠️ Cảnh báo Đè Bán</div>'
        f'<div class="summary-card-value">{alert_count} mã</div>'
        f'<div class="summary-card-delta" style="color:#DC2626">↓ Cung bán đè sổ lệnh</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
    filtered_ratio = len(df_filtered) / len(df_all) if len(df_all) else 0
    st.markdown(
        f'<div class="summary-card" style="--accent:#EA580C" data-tooltip="Tỷ lệ mã còn lại sau khi áp dụng bộ lọc">'
        f'<div class="summary-card-title">🎯 Mã đạt Tiêu chí Lọc</div>'
        f'<div class="summary-card-value">{len(df_filtered)} / {len(df_all)} mã</div>'
        f'<div class="summary-card-delta" style="color:#EA580C">{filtered_ratio:.0%} rổ dữ liệu</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

st.markdown("---")

# --- TAB GIAO DIỆN DUY NHẤT (ALL-IN-ONE UNIFIED DASHBOARD) ---
tab_unified = st.tabs([
    "📊 BẢNG ĐIỀU KHIỂN ĐỊNH LƯỢNG TOÀN THỊ TRƯỜNG & HỖ TRỢ RA QUYẾT ĐỊNH"
])[0]

with tab_unified:
    # -------------------------------------------------------------
    # PHẦN 1: BẢNG LỌC CỔ PHIẾU ĐỊNH LƯỢNG & CHIẾN LƯỢC THỰC CHIẾN
    # -------------------------------------------------------------
    st.markdown("### 📋 Phần 1: Bảng Lọc Cổ Phiếu Định Lượng & Chiến Lược Thực Chiến")
    st.caption(f"Đang hiển thị {len(df_filtered)} / {len(df_all)} mã thỏa mãn tiêu chí lọc từ dữ liệu thị trường thực tế.")
    
    def highlight_strategy(val):
        if "Mua Bứt Phá" in str(val):
            return "background-color: #DCFCE7; color: #166534; font-weight: bold;"
        elif "Tích Lũy Gom" in str(val):
            return "background-color: #E0F2FE; color: #0369A1; font-weight: bold;"
        elif "Cảnh Báo Bán" in str(val):
            return "background-color: #FEE2E2; color: #991B1B; font-weight: bold;"
        return ""

    format_dict = {
        "Giá (VNĐ)": "{:,.0f}",
        "Thay đổi (%)": lambda x: f"{x:+.2f}%" if pd.notna(x) else "N/A",
        "Tổng KL khớp": "{:,.0f}",
        "Tổng GTGD": lambda x: f"{x/1e9:,.2f} tỷ" if pd.notna(x) and abs(x) >= 1e9 else f"{x/1e6:,.1f} tr" if pd.notna(x) else "N/A",
        "OBI Sổ lệnh": lambda x: f"{x:+.1%}" if pd.notna(x) else "N/A",
        "Khối ngoại ròng": lambda x: format_currency(x),
        "Điểm Tổng Hợp": lambda x: f"{x:.1f}" if pd.notna(x) else "N/A",
        "Động lượng": lambda x: f"{x:.1f}" if pd.notna(x) else "N/A",
        "Thanh khoản": lambda x: f"{x:.1f}" if pd.notna(x) else "N/A",
        "Khối ngoại": lambda x: f"{x:.1f}" if pd.notna(x) else "N/A",
        "Cung - Cầu (OBI)": lambda x: f"{x:.1f}" if pd.notna(x) else "N/A"
    }

    display_cols = [
        "Mã CP", "Sàn", "Giá (VNĐ)", "Thay đổi (%)", "Chiến lược", "Trạng thái phân tích",
        "Điểm Tổng Hợp", "OBI Sổ lệnh", "Khối ngoại ròng", "Tổng GTGD", "Tín hiệu phân tích"
    ]
    styled_df = df_filtered[display_cols].style.map(highlight_strategy, subset=["Chiến lược"]).format(format_dict)
    st.dataframe(styled_df, use_container_width=True, height=480, hide_index=True)
    st.caption("💡 Mẹo: Bấm vào tiêu đề cột để sắp xếp theo Điểm Tổng Hợp, Sàn, OBI Sổ lệnh hoặc Khối ngoại.")

    if df_filtered.empty:
        st.warning("Không có mã nào thỏa bộ lọc tại Phần 1. Hãy điều chỉnh tiêu chí; Phần 2, 3 và 4 chỉ phân tích kết quả được lọc.")
        st.stop()

    st.markdown("---")

    # -------------------------------------------------------------
    # PHẦN 2: TRỰC QUAN HÓA VI CẤU TRÚC RỔ CỔ PHIẾU ĐƯỢC LỌC
    # -------------------------------------------------------------
    st.markdown("### 📈 Phần 2: Trực Quan Hóa Vi Cấu Trúc Rổ Cổ Phiếu Được Lọc")
    st.caption(f"Biểu đồ chỉ sử dụng {len(df_filtered):,} mã thỏa các tiêu chí lọc tại Phần 1.")
    col_chart1, col_chart2 = st.columns(2)
    
    with col_chart1:
        st.markdown("#### 🎯 Bản đồ Nhiệt Tương quan: Độ lệch Sổ lệnh (OBI) vs Biến động Giá (%)")
        fig_scatter = px.scatter(
            df_filtered,
            x="OBI Sổ lệnh",
            y="Thay đổi (%)",
            size="Điểm Tổng Hợp",
            color="Chiến lược",
            hover_name="Mã CP",
            hover_data={
                "Giá (VNĐ)": ":,.0f",
                "Tổng GTGD": ":,.0f",
                "Sàn": True,
            },
            labels={
                "OBI Sổ lệnh": "Chênh lệch mua - bán (3 mức giá tốt nhất)",
                "Thay đổi (%)": "Biến động giá (%)",
            },
            color_discrete_map={
                "🚀 Mua Bứt Phá": "#16A34A",
                "🛡️ Tích Lũy Gom": "#0284C7",
                "⚪ Quan Sát": "#64748B",
                "⚠️ Cảnh Báo Bán": "#DC2626"
            }
        )
        fig_scatter.add_vline(x=0, line_dash="dash", line_color="gray")
        fig_scatter.add_hline(y=0, line_dash="dash", line_color="gray")
        fig_scatter.update_layout(
            height=430,
            hovermode="closest",
            hoverlabel={
                "bgcolor": "#0F172A",
                "bordercolor": "#2563EB",
                "font": {"color": "#FFFFFF", "size": 13},
            },
            transition={"duration": 420, "easing": "cubic-in-out"},
        )
        st.plotly_chart(fig_scatter, use_container_width=True)
        st.caption(
            "Mỗi chấm là một cổ phiếu. Cung - cầu được tính từ 3 mức giá mua tốt nhất "
            "và 3 mức giá bán tốt nhất: bên phải là lực mua lớn hơn, bên trái là lực bán lớn hơn; "
            "trục dọc thể hiện giá tăng hoặc giảm. Chỉ gồm các mã đã lọc ở Phần 1."
        )

    with col_chart2:
        st.markdown("#### 🌊 Phân bổ Thanh khoản Phiên Thực tế Top 15 Cổ phiếu")
        fig_bar = px.bar(
            df_filtered.sort_values(by="Tổng GTGD", ascending=False).head(15),
            x="Mã CP",
            y="Tổng GTGD",
            color="Điểm Tổng Hợp",
            color_continuous_scale="Viridis",
            hover_data={
                "Tổng GTGD": ":,.0f",
                "Điểm Tổng Hợp": ":.1f",
            },
        )
        fig_bar.update_layout(
            height=430,
            hovermode="x",
            hoverlabel={
                "bgcolor": "#0F172A",
                "bordercolor": "#2563EB",
                "font": {"color": "#FFFFFF", "size": 13},
            },
            transition={"duration": 420, "easing": "cubic-in-out"},
        )
        st.plotly_chart(fig_bar, use_container_width=True)
        st.caption("Màu sắc thể hiện Điểm Tổng Hợp đa nhân tố; độ cao cột thể hiện quy mô thanh khoản thực tế của rổ cổ phiếu đã lọc.")

    st.markdown("---")

    # -------------------------------------------------------------
    # PHẦN 3: SOI KÈO SỔ LỆNH CHI TIẾT & KHUNG QUẢN TRỊ RỦI RO
    # -------------------------------------------------------------
    st.markdown("### 🔬 Phần 3: Soi Kèo Sổ Lệnh Chi Tiết & Khung Quản Trị Rủi Ro")
    symbol_list = sorted(df_filtered["Mã CP"].dropna().astype(str).unique().tolist())
    st.caption(f"Danh mục phân tích: {len(symbol_list):,} mã thực tế từ {conn_status['active_provider']}")

    if "deep_analysis_symbol" not in st.session_state or st.session_state.deep_analysis_symbol not in symbol_list:
        st.session_state.deep_analysis_symbol = symbol_list[0]

    selected_symbol = st.selectbox(
        "Chọn mã cổ phiếu phân tích sâu:",
        symbol_list,
        key="deep_analysis_symbol",
    )
    
    if selected_symbol and selected_symbol in snapshot_dict:
        selected_snap = snapshot_dict[selected_symbol]
        selected_row = df_filtered[df_filtered["Mã CP"] == selected_symbol].iloc[0]

        col_info, col_risk = st.columns([1.1, 0.9])

        with col_info:
            st.markdown(f"#### 📌 Bóc tách Vi cấu trúc: **{selected_symbol}** (Sàn {selected_snap.market_code or 'HOSE'})")
            pct_display = f"{selected_snap.pct_change:+.2f}%" if selected_snap.pct_change is not None else "N/A"
            st.markdown(f"**Giá khớp lệnh:** `{selected_snap.last_price:,.0f} VNĐ` ({pct_display}) | **Chiến lược:** **{selected_row['Chiến lược']}**")
            st.markdown(f"**Điểm Đa nhân tố:** **{selected_row['Điểm Tổng Hợp']} / 100** | **Trạng thái:** `{selected_row['Trạng thái phân tích']}`")
            st.markdown(f"**Thuyết minh:** {selected_row['Tín hiệu phân tích']}")

            st.markdown("##### 📖 Sổ lệnh Độ sâu 3 Bước giá (Top 3 Bids & Asks)")
            ob = selected_snap.order_book
            bid_levels = ob.bids if ob else []
            ask_levels = ob.asks if ob else []

            col_bids, col_asks = st.columns(2)
            with col_bids:
                st.markdown("**BÊN MUA (BIDS)**")
                bid_df = pd.DataFrame([{"Giá": f"{b.price:,.0f}" if b.price is not None else (b.raw_price or "N/A"), "KL": f"{b.volume:,}"} for b in bid_levels])
                st.table(bid_df)
            with col_asks:
                st.markdown("**BÊN BÁN (ASKS)**")
                ask_df = pd.DataFrame([{"Giá": f"{a.price:,.0f}" if a.price is not None else (a.raw_price or "N/A"), "KL": f"{a.volume:,}"} for a in ask_levels])
                st.table(ask_df)

            tot_bid = sum(b.volume for b in bid_levels)
            tot_ask = sum(a.volume for a in ask_levels)
            if tot_bid + tot_ask > 0:
                bid_ratio = tot_bid / (tot_bid + tot_ask)
                st.progress(bid_ratio, text=f"Lực Cầu Mua Top 3: {bid_ratio:.1%} | Lực Cung Bán Top 3: {1-bid_ratio:.1%}")

        with col_risk:
            st.markdown("#### 🛡️ Khung Tham Chiếu Rủi Ro (Chỉ phân tích học thuật)")
            
            p_last = selected_snap.last_price
            p_high = selected_snap.high_price or p_last
            p_low = selected_snap.low_price or p_last
            day_range = max(p_high - p_low, p_last * 0.015)
            
            # Tính toán các ngưỡng kỹ thuật
            buy_zone = f"{p_last * 0.995:,.0f} - {p_last:,.0f}"
            target_price = p_last + (day_range * 1.5)
            stop_loss = max(p_low, p_last - day_range)
            reward_risk = (target_price - p_last) / max(p_last - stop_loss, 1)
            
            st.markdown(f"""
            <div class="strategy-card">
                <b>🎯 Khung mô phỏng tham khảo — không phải lệnh giao dịch:</b><br>
                • <b>Vùng giá phân tích:</b> <code>{buy_zone} VNĐ</code><br>
                • <b>Giá tham chiếu mục tiêu mô phỏng:</b> <code style="color: #166534;">{target_price:,.0f} VNĐ (+{(target_price/p_last - 1)*100:.1f}%)</code><br>
                • <b>Ngưỡng dừng lỗ mô phỏng:</b> <code style="color: #991B1B;">{stop_loss:,.0f} VNĐ (-{(1 - stop_loss/p_last)*100:.1f}%)</code><br>
                • <b>Tỷ lệ Lợi nhuận / Rủi ro (R:R):</b> <b>{reward_risk:.2f} : 1</b><br>
                • <b>Trạng thái phân tích:</b> <b>{selected_row['Trạng thái phân tích']}</b><br>
                • <b>Cam kết:</b> Hệ thống không gửi lệnh mua/bán/sửa/hủy tiền thật
            </div>
            """, unsafe_allow_html=True)

            # Radar Chart
            st.markdown("##### 🕸️ Radar Trụ Cột Vi Cấu Trúc")
            categories = ['Động lượng Giá', 'Khối ngoại', 'Sổ lệnh (OBI)']
            scores = [
                selected_row["Động lượng"],
                selected_row["Khối ngoại"],
                selected_row["Cung - Cầu (OBI)"]
            ]
            fig_radar = go.Figure()
            fig_radar.add_trace(go.Scatterpolar(
                r=scores + [scores[0]],
                theta=categories + [categories[0]],
                fill='toself',
                name=selected_symbol,
                line_color='#2563EB',
                hovertemplate="<b>%{theta}</b><br>Điểm: %{r:.1f}/100<extra></extra>"
            ))
            fig_radar.update_layout(
                polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
                showlegend=False,
                height=270,
                margin=dict(l=20, r=20, t=10, b=10),
                hovermode="closest",
                hoverlabel={
                    "bgcolor": "#0F172A",
                    "bordercolor": "#2563EB",
                    "font": {"color": "#FFFFFF", "size": 13},
                },
                transition={"duration": 420, "easing": "cubic-in-out"},
            )
            st.plotly_chart(fig_radar, use_container_width=True)

    st.markdown("---")

    # -------------------------------------------------------------
    # PHẦN 4: BẢN TIN PHÂN TÍCH HỌC THUẬT (BROKER FLASH NOTE)
    # -------------------------------------------------------------
    st.markdown("### 📢 Phần 4: Bản Tin Phân Tích Học Thuật (Broker Flash Note)")
    st.caption("Tạo bản tin mô tả dữ liệu và kết quả xếp hạng; không phải tư vấn đầu tư hoặc nội dung gửi lệnh.")
    
    col_b_sel, col_b_btn = st.columns([2, 1])
    with col_b_sel:
        broker_symbol = st.session_state.deep_analysis_symbol
        st.caption(f"Mã đang phân tích đồng bộ: **{broker_symbol}**")
    
    b_snap = snapshot_dict[broker_symbol]
    b_row = df_filtered[df_filtered["Mã CP"] == broker_symbol].iloc[0]
    
    b_p_last = b_snap.last_price
    b_p_high = b_snap.high_price or b_p_last
    b_p_low = b_snap.low_price or b_p_last
    b_range = max(b_p_high - b_p_low, b_p_last * 0.015)
    b_target = b_p_last + (b_range * 1.5)
    b_stop = max(b_p_low, b_p_last - b_range)
    
    obi_txt = f"{b_row['OBI Sổ lệnh']:+.1%}" if pd.notna(b_row['OBI Sổ lệnh']) else "Cân bằng"
    foreign_txt = format_currency(b_row['Khối ngoại ròng'])
    
    flash_note_content = f"""📢 [BẢN TIN PHÂN TÍCH HỌC THUẬT - KHÔNG PHẢI KHUYẾN NGHỊ ĐẦU TƯ]
Mã cổ phiếu: {broker_symbol} | Sàn: {b_snap.market_code or 'HOSE'}
Thời gian cập nhật: {now_vn}
Giá khớp hiện tại: {b_p_last:,.0f} VNĐ ({b_snap.pct_change:+.2f}%)
--------------------------------------------------
🔍 PHÂN TÍCH VI CẤU TRÚC DÒNG TIỀN:
1. Độ lệch Sổ lệnh (OBI Top 3): {obi_txt} ({'Lực gom mua áp đảo' if b_row['OBI Sổ lệnh'] > 0 else 'Cung bán đè'})
2. Dòng tiền Khối ngoại: {foreign_txt} ({'Gom mua ròng tích cực' if b_row['Khối ngoại ròng'] > 0 else 'Bán ròng / Đứng ngoài'})
3. Điểm Xếp hạng Đa nhân tố: {b_row['Điểm Tổng Hợp']:.1f}/100 (Nhóm {b_row['Phân Hạng']})
--------------------------------------------------
🎯 CHIẾN LƯỢC HÀNH ĐỘNG: {b_row['Chiến lược']}
• Trạng thái phân tích: {b_row['Trạng thái phân tích']}
• Vùng giá tham khảo mô phỏng: {b_p_last*0.995:,.0f} - {b_p_last:,.0f} VNĐ
• Mục tiêu ngắn hạn (Target): {b_target:,.0f} VNĐ (+{(b_target/b_p_last - 1)*100:.1f}%)
• Ngưỡng chặn lỗ kỷ luật (Stop-Loss): {b_stop:,.0f} VNĐ (-{(1 - b_stop/b_p_last)*100:.1f}%)
--------------------------------------------------
💡 Thuyết minh: {b_row['Tín hiệu phân tích']}
Tính chất: Công cụ phân tích học thuật; không gửi lệnh mua/bán/sửa/hủy tiền thật.
(Nguồn dữ liệu: VPBankS NeoAPI / SSI FastConnect API)"""

    st.text_area("📄 Nội dung bản tin phân tích học thuật:", flash_note_content, height=310)
    st.info("Nội dung chỉ dùng cho mục đích học tập, kiểm thử sản phẩm và thảo luận phân tích. Không coi là khuyến nghị đầu tư hoặc hướng dẫn đặt lệnh.")

    st.markdown("---")

    # -------------------------------------------------------------
    # PHẦN 5: PHƯƠNG PHÁP LUẬN ĐỊNH LƯỢNG & MIỄN TRỪ TRÁCH NHIỆM
    # -------------------------------------------------------------
    st.markdown("""
    ### 📚 Phần 5: Phương Pháp Luận Định Lượng & Miễn Trừ Trách Nhiệm Học Thuật

    Hệ thống được thiết kế theo mô hình **Sản phẩm FinTech Hỗ trợ Quyết định Đầu tư**:
    - **Không dừng lại ở việc hiển thị bảng giá đơn thuần**, hệ thống chuyển hóa dữ liệu sổ lệnh thô thành **Chiến lược Hành động Cụ thể** và **Khung Quản trị Vị thế/Rủi ro** cho từng nhà đầu tư.
    - **Cổng chính VPBankS NeoAPI:** Tuân thủ JWT Bearer; địa chỉ whitelist được giữ trong biến môi trường.
    - **Cổng bổ sung SSI FastConnect API v3:** Tự động điều phối khi môi trường máy trạm không đáp ứng whitelist.

    #### Các trụ cột định lượng vi cấu trúc:
    1. **Độ lệch Cung - Cầu Sổ lệnh (Order Book Imbalance - OBI):** Nghiên cứu về mất cân bằng dòng lệnh và tác động giá (Cont et al., 2014) là cơ sở lý thuyết để xem xét cung-cầu vi cấu trúc. OBI mô tả chênh lệch khối lượng mua và bán tại thời điểm lấy dữ liệu:
       $$OBI = \\frac{\\sum_{i=1}^3 \\text{BidVol}_i - \\sum_{i=1}^3 \\text{AskVol}_i}{\\sum_{i=1}^3 \\text{BidVol}_i + \\sum_{i=1}^3 \\text{AskVol}_i} \\in [-1.0, 1.0]$$
    
    2. **Thanh khoản & Giá trị Giao dịch:** Trường `totalTradingValue` thể hiện giá trị giao dịch của mã cổ phiếu. Các mã được xếp hạng tương đối theo giá trị giao dịch trong phạm vi danh mục đã chọn (ví dụ: ALL hoặc VN30).
    
    3. **Dòng tiền Nước ngoài (Foreign Flow Impact):** Chỉ số này thể hiện giá trị mua ròng của khối ngoại so với tổng giá trị giao dịch:
       $$\\text{Foreign Impact} = \\frac{\\text{Foreign Net Value}}{\\text{Total Traded Value}}$$

    4. **Động lượng phiên (Price Momentum):** Nghiên cứu động lượng lợi suất cổ phiếu trong các giai đoạn nắm giữ từ 3 đến 12 tháng (Jegadeesh & Titman, 1993). Ứng dụng này chấm điểm ngắn hạn bằng phần trăm thay đổi giá và vị trí giá trong biên độ cao-thấp của phiên tại thời điểm truy vấn.
    
    5. **Điểm tổng hợp Đa nhân tố (Composite Multi-Factor Score):** Điểm được tính theo công thức dưới đây, với trọng số cấu hình ban đầu là 30% cho động lượng, 25% cho thanh khoản, 25% cho khối ngoại và 20% cho OBI:
       $$\\text{Score} = 0.30 \\cdot S_{\\text{Momentum}} + 0.25 \\cdot S_{\\text{Liquidity}} + 0.25 \\cdot S_{\\text{Foreign}} + 0.20 \\cdot S_{\\text{OBI}}$$

    #### Cơ sở và giới hạn ngưỡng:
    - OBI `> +0.20` và `< -0.20` là quy tắc mô tả áp lực mua/bán tương đối Top 3 tại thời điểm lấy dữ liệu; không phải xác suất dự báo giá.
    - Quy tắc Mua Bứt Phá (`score >= 70`, `OBI > 0.15`) và Tích Lũy Gom (`score >= 55`, `OBI > 0`) là ngưỡng nghiệp vụ minh họa, chưa được ước lượng trên dữ liệu ngoài mẫu.
    - Quy tắc Cảnh Báo Bán (`OBI < -0.20` hoặc `score < 40`) là cảnh báo giám sát, không phải khuyến nghị đặt lệnh.
    - Sản phẩm hiện không dùng học máy hay dự báo giá. Các quy tắc xếp hạng chưa được chạy thử trên dữ liệu những phiên trước để đánh giá kết quả; ứng dụng hiện phân tích số liệu nhận được tại thời điểm truy vấn trong danh mục đã chọn.
    - Trong điểm tổng hợp, Động lượng đóng góp 30%, Thanh khoản 25%, Dòng tiền khối ngoại 25% và OBI 20%.

    #### Tài liệu tham khảo (APA 7):
    Cont, R., Kukanov, A., & Stoikov, S. (2014). The price impact of order book events. *Journal of Financial Econometrics, 12*(1), 47–88. https://doi.org/10.1093/jjfinec/nbt003

    Jegadeesh, N., & Titman, S. (1993). Returns to buying winners and selling losers: Implications for stock market efficiency. *The Journal of Finance, 48*(1), 65–91. https://doi.org/10.1111/j.1540-6261.1993.tb04702.x

    ---
    
    ### ⚠️ Khuyến cáo Rủi ro & Miễn trừ Trách nhiệm Học thuật
    - **Mục đích đồ án:** Đây là sản phẩm nghiên cứu ứng dụng công nghệ tài chính phục vụ học phần *Gói phần mềm ứng dụng cho tài chính 1* tại Trường Đại học Kinh tế - Luật (UEL).
    - **Không phải khuyến nghị đầu tư:** Mọi dữ liệu, phân tích, xếp hạng và tín hiệu chỉ mang tính chất tham khảo học thuật, không cấu thành lời chào mua/bán hay tư vấn đầu tư tiền thật.
    - **Không phát sinh giao dịch tiền thật:** Hệ thống không cung cấp nút hoặc endpoint đặt, sửa, hủy lệnh; mọi mức vùng giá, target hoặc stop-loss chỉ là khung mô phỏng phân tích.
    """)
