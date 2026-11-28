"""
Ứng dụng Bảng điều khiển Bộ lọc Cổ phiếu Thông minh (Smart Stock Screener).
Hệ thống Hỗ trợ Quyết định Đầu tư & Tư vấn Môi giới Dựa trên Vi cấu trúc Thị trường.
Đồ án cá nhân: FinTech với VPBankS NEO API & SSI FastConnect API v3.
Sinh viên thực hiện: Nguyễn Hà Yến Vy - K244141706.
Khoa Tài chính - Ngân hàng, Trường Đại học Kinh tế - Luật (UEL).
"""
import sys
import time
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
    .main-header {
        font-size: 26px;
        font-weight: 700;
        color: #1E3A8A;
        margin-bottom: 2px;
    }
    .sub-header {
        font-size: 13px;
        color: #64748B;
        margin-bottom: 15px;
    }
    .status-box {
        background-color: #F8FAFC;
        border-radius: 8px;
        padding: 12px;
        border: 1px solid #E2E8F0;
        font-size: 13px;
    }
    .strategy-card {
        background-color: #FFFFFF;
        border-radius: 8px;
        padding: 15px;
        border-left: 5px solid #2563EB;
        box-shadow: 0 1px 3px rgba(0,0,0,0.08);
        margin-bottom: 15px;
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
    if "VN30" in universe_choice:
        universe_key = "VN30"
    elif "HOSE" in universe_choice and "100%" not in universe_choice:
        universe_key = "HOSE"
    elif "HNX" in universe_choice:
        universe_key = "HNX"
    elif "UPCOM" in universe_choice:
        universe_key = "UPCOM"
    else:
        universe_key = "ALL"

    filter_exchange = None
    if universe_key == "ALL":
        filter_exchange = st.multiselect(
            "Lọc theo Sàn niêm yết:",
            options=["HOSE", "HNX", "UPCOM"],
            default=["HOSE", "HNX", "UPCOM"]
        )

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
    st.subheader("⏱️ Cập nhật Tự động (Live Stream)")
    auto_refresh = st.toggle("Bật tự động làm mới", value=False, help="Tự động cập nhật biểu đồ và bảng lọc theo chu kỳ")
    refresh_sec = 15
    if auto_refresh:
        refresh_sec = st.slider("Chu kỳ cập nhật (giây):", min_value=5, max_value=60, value=15, step=5)
        st.caption(f"⚡ Đang tự động quét lại sau mỗi {refresh_sec}s")

    if st.button("🔄 Làm mới dữ liệu ngay", use_container_width=True):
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

latest_timestamp = max((s.timestamp for s in snapshots if s.timestamp is not None), default=None)
if latest_timestamp is not None:
    latest_vn = latest_timestamp.astimezone(VN_TZ).strftime("%d/%m/%Y %H:%M:%S (UTC+7)")
    st.caption(f"Dữ liệu snapshot gần nhất: {latest_vn}")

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
if filter_exchange:
    df_filtered = df_filtered[df_filtered["Sàn"].isin(filter_exchange)]

# --- METRIC CARDS & ĐỒNG HỒ ÁP LỰC VI CẤU TRÚC TOÀN THỊ TRƯỜNG ---
st.markdown("### 📊 Tổng quan Áp lực Vi cấu trúc & Sức mạnh Dòng tiền")

col_gauge, col_m1, col_m2, col_m3 = st.columns([1.5, 1, 1, 1])

# Tính toán Market OBI
market_obi = ((all_total_bid_vol - all_total_ask_vol) / (all_total_bid_vol + all_total_ask_vol) * 100) if (all_total_bid_vol + all_total_ask_vol) > 0 else 0

with col_gauge:
    regime_txt = "🟢 Bò kiểm soát: Cầu gom áp đảo" if market_obi > 15 else ("🔴 Gấu kiểm soát: Cung bán đè nặng" if market_obi < -15 else "⚪ Cân bằng Cung - Cầu vi cấu trúc")
    fig_gauge = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=market_obi,
        delta={'reference': 0, 'valueformat': "+.1f%", 'increasing': {'color': '#16A34A'}, 'decreasing': {'color': '#DC2626'}},
        number={'suffix': "%", 'valueformat': "+.1f", 'font': {'size': 26, 'color': '#1E293B'}},
        title={'text': f"<b>Áp lực Vi cấu trúc Rổ Thị trường (Market OBI)</b><br><span style='font-size:11px;color:#64748B;'>{regime_txt}</span>", 'font': {'size': 13}},
        gauge={
            'axis': {'range': [-100, 100], 'tickwidth': 1, 'tickcolor': "#94A3B8"},
            'bar': {'color': "#16A34A" if market_obi > 0 else "#DC2626", 'thickness': 0.35},
            'bgcolor': "white",
            'borderwidth': 1,
            'bordercolor': "#E2E8F0",
            'steps': [
                {'range': [-100, -20], 'color': '#FEE2E2'},
                {'range': [-20, 20], 'color': '#F1F5F9'},
                {'range': [20, 100], 'color': '#DCFCE7'}
            ],
            'threshold': {'line': {'color': "#2563EB", 'width': 4}, 'thickness': 0.85, 'value': market_obi}
        }
    ))
    fig_gauge.update_layout(height=195, margin=dict(l=20, r=20, t=35, b=15), paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig_gauge, use_container_width=True)

with col_m1:
    strong_count = (df_all["Chiến lược"] == "🚀 Mua Bứt Phá").sum()
    st.metric("🚀 Tín hiệu Mua Bứt Phá", f"{strong_count} mã", delta="Hội tụ Cầu & Dòng tiền")
    advances = (df_all["Thay đổi (%)"] > 0).sum()
    declines = (df_all["Thay đổi (%)"] < 0).sum()
    st.metric("⚖️ Độ rộng Thị trường", f"{advances} Tăng / {declines} Giảm", delta=f"{advances - declines} mã")

with col_m2:
    accum_count = (df_all["Chiến lược"] == "🛡️ Tích Lũy Gom").sum()
    st.metric("🛡️ Tín hiệu Tích Lũy Gom", f"{accum_count} mã", delta="Dòng tiền âm thầm gom")
    foreign_net_values = df_all["Khối ngoại ròng"].dropna()
    total_foreign_net = foreign_net_values.sum() if not foreign_net_values.empty else None
    st.metric("🌐 Khối Ngoại Mua/Bán Ròng", format_currency(total_foreign_net) if total_foreign_net is not None else "N/A", delta="Tác động dòng vốn")

with col_m3:
    alert_count = (df_all["Chiến lược"] == "⚠️ Cảnh Báo Bán").sum()
    st.metric("⚠️ Cảnh báo Đè Bán", f"{alert_count} mã", delta="Cung bán đè sổ lệnh")
    st.metric("🎯 Mã đạt Tiêu chí Lọc", f"{len(df_filtered)} / {len(df_all)} mã", delta=f"{len(df_filtered)/len(df_all):.0%}")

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
    st.dataframe(styled_df, use_container_width=True, height=480)
    st.caption("💡 Mẹo: Bấm vào tiêu đề cột để sắp xếp theo Điểm Tổng Hợp, Sàn, OBI Sổ lệnh hoặc Khối ngoại.")

    st.markdown("---")

    # -------------------------------------------------------------
    # PHẦN 2: TRỰC QUAN HÓA VI CẤU TRÚC TOÀN THỊ TRƯỜNG (DYNAMIC CHARTS)
    # -------------------------------------------------------------
    st.markdown("### 📈 Phần 2: Trực Quan Hóa Vi Cấu Trúc Toàn Thị Trường (Dynamic Interactive Analytics)")
    col_chart1, col_chart2 = st.columns(2)
    
    with col_chart1:
        st.markdown("#### 🎯 Bản đồ Tương quan Đa biến Động (Dynamic Scatter Matrix)")
        sc_col1, sc_col2, sc_col3 = st.columns([1, 1, 1])
        with sc_col1:
            scatter_x_name = st.selectbox("Trục X:", ["OBI Sổ lệnh", "Điểm Tổng Hợp", "Tổng GTGD", "Khối ngoại ròng"], index=0, key="dyn_scat_x")
        with sc_col2:
            scatter_y_name = st.selectbox("Trục Y:", ["Thay đổi (%)", "Điểm Tổng Hợp", "OBI Sổ lệnh"], index=0, key="dyn_scat_y")
        with sc_col3:
            scatter_sz_name = st.selectbox("Kích thước hạt:", ["Điểm Tổng Hợp", "Tổng GTGD", "Tổng KL khớp"], index=0, key="dyn_scat_sz")

        x_col = "OBI Sổ lệnh" if "OBI" in scatter_x_name else ("Điểm Tổng Hợp" if "Điểm" in scatter_x_name else ("Tổng GTGD" if "GTGD" in scatter_x_name else "Khối ngoại ròng"))
        y_col = "Thay đổi (%)" if "Thay đổi" in scatter_y_name else ("Điểm Tổng Hợp" if "Điểm" in scatter_y_name else "OBI Sổ lệnh")
        sz_col = "Điểm Tổng Hợp" if "Điểm" in scatter_sz_name else ("Tổng GTGD" if "GTGD" in scatter_sz_name else "Tổng KL khớp")

        df_scatter = df_all.copy()
        df_scatter["_size"] = df_scatter[sz_col].apply(lambda v: max(float(v), 1.0) if pd.notna(v) and float(v) > 0 else 1.0)

        fig_scatter = px.scatter(
            df_scatter,
            x=x_col,
            y=y_col,
            size="_size",
            color="Chiến lược",
            hover_name="Mã CP",
            custom_data=["Mã CP", "Sàn", "Giá (VNĐ)", "Thay đổi (%)", "Chiến lược", "Điểm Tổng Hợp", "OBI Sổ lệnh", "Khối ngoại ròng", "Tổng GTGD"],
            color_discrete_map={
                "🚀 Mua Bứt Phá": "#16A34A",
                "🛡️ Tích Lũy Gom": "#0284C7",
                "⚪ Quan Sát": "#64748B",
                "⚠️ Cảnh Báo Bán": "#DC2626"
            },
            title=f"Mối tương quan động giữa <b>{scatter_x_name}</b> và <b>{scatter_y_name}</b>"
        )
        
        fig_scatter.update_traces(
            hovertemplate=(
                "<b>Mã CP: %{customdata[0]}</b> (Sàn %{customdata[1]})<br>"
                "• Giá khớp: <b>%{customdata[2]:,.0f} VNĐ</b> (%{customdata[3]:+.2f}%)<br>"
                "• Chiến lược: <b>%{customdata[4]}</b> | Điểm: <b>%{customdata[5]:.1f}/100</b><br>"
                "• OBI Sổ lệnh: <b>%{customdata[6]:+.1%}</b><br>"
                "• Khối ngoại ròng: <b>%{customdata[7]:,.0f} VNĐ</b><br>"
                "• Tổng GTGD: <b>%{customdata[8]:,.0f} VNĐ</b><extra></extra>"
            )
        )

        if x_col == "OBI Sổ lệnh":
            fig_scatter.add_vline(x=0, line_dash="dash", line_color="#94A3B8")
        if y_col == "Thay đổi (%)":
            fig_scatter.add_hline(y=0, line_dash="dash", line_color="#94A3B8")

        if x_col == "OBI Sổ lệnh" and y_col == "Thay đổi (%)":
            max_y = df_scatter[y_col].max() if pd.notna(df_scatter[y_col].max()) else 5
            min_y = df_scatter[y_col].min() if pd.notna(df_scatter[y_col].min()) else -5
            fig_scatter.add_annotation(x=0.7, y=max_y*0.8, text="🚀 VÙNG BỨT PHÁ<br>(Cầu gom & Giá tăng)", showarrow=False, font=dict(size=10, color="#166534"), bgcolor="#DCFCE7", bordercolor="#86EFAC")
            fig_scatter.add_annotation(x=-0.7, y=min_y*0.8, text="⚠️ VÙNG BÁN THÁO<br>(Cung đè & Giá giảm)", showarrow=False, font=dict(size=10, color="#991B1B"), bgcolor="#FEE2E2", bordercolor="#FCA5A5")

        fig_scatter.update_layout(
            height=460,
            margin=dict(l=20, r=20, t=50, b=20),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig_scatter, use_container_width=True, config={'displayModeBar': True, 'scrollZoom': True})
        st.caption("💡 <b>Tương tác động:</b> Có thể thay đổi trục X, Y, cỡ hạt theo thời gian thực; rê chuột để xem chi tiết vi cấu trúc từng mã.")

    with col_chart2:
        st.markdown("#### 🌊 Bảng Xếp Hạng Thanh Khoản & Dòng Tiền Động (Dynamic Bar)")
        bar_c1, bar_c2, bar_c3 = st.columns([1, 1.2, 0.8])
        with bar_c1:
            top_n = st.slider("Số lượng mã Top:", min_value=5, max_value=30, value=15, step=5, key="dyn_top_n")
        with bar_c2:
            metric_label = st.selectbox("Chỉ tiêu xếp hạng:", [
                "Tổng GTGD (Thanh khoản tiền thật)",
                "Tổng KL khớp (Khối lượng cổ phiếu)",
                "Khối ngoại ròng (Dòng vốn ngoại)",
                "Điểm Tổng Hợp (Sức mạnh đa nhân tố)"
            ], index=0, key="dyn_bar_metric")
        with bar_c3:
            sort_order = st.selectbox("Thứ tự:", ["Cao nhất (Top)", "Thấp nhất (Bottom)"], index=0, key="dyn_bar_order")

        metric_col = "Tổng GTGD" if "GTGD" in metric_label else ("Tổng KL khớp" if "KL khớp" in metric_label else ("Khối ngoại ròng" if "Khối ngoại" in metric_label else "Điểm Tổng Hợp"))
        ascending = (sort_order == "Thấp nhất (Bottom)")
        df_bar = df_all.sort_values(by=metric_col, ascending=ascending).dropna(subset=[metric_col]).head(top_n)

        def format_bar_val(v):
            if pd.isna(v) or v is None:
                return ""
            if abs(v) >= 1e9:
                return f"{v/1e9:.1f}B"
            elif abs(v) >= 1e6:
                return f"{v/1e6:.1f}M"
            return f"{v:,.0f}"

        df_bar["_display_val"] = df_bar[metric_col].apply(format_bar_val)

        fig_bar = px.bar(
            df_bar,
            x="Mã CP",
            y=metric_col,
            color="Điểm Tổng Hợp",
            color_continuous_scale="Viridis",
            text="_display_val",
            custom_data=["Mã CP", "Sàn", "Giá (VNĐ)", "Thay đổi (%)", "Điểm Tổng Hợp", "Chiến lược", metric_col],
            title=f"Top {top_n} cổ phiếu theo <b>{metric_label}</b> ({sort_order})"
        )
        fig_bar.update_traces(
            textposition='outside',
            hovertemplate=(
                "<b>Mã CP: %{customdata[0]}</b> (Sàn %{customdata[1]})<br>"
                "• Giá: <b>%{customdata[2]:,.0f} VNĐ</b> (%{customdata[3]:+.2f}%)<br>"
                "• Điểm đa nhân tố: <b>%{customdata[4]:.1f}/100</b><br>"
                "• Chiến lược: <b>%{customdata[5]}</b><br>"
                f"• {metric_col}: <b>%{{y:,.0f}}</b><extra></extra>"
            )
        )
        fig_bar.update_layout(
            height=460,
            margin=dict(l=20, r=20, t=50, b=20),
            coloraxis_colorbar=dict(title="Điểm", len=0.75, thickness=12)
        )
        st.plotly_chart(fig_bar, use_container_width=True, config={'displayModeBar': True})
        st.caption("💡 <b>Tương tác động:</b> Điều chỉnh thanh trượt số lượng mã Top, thay đổi chỉ tiêu xếp hạng và hướng sắp xếp linh hoạt.")

    st.markdown("---")

    # -------------------------------------------------------------
    # PHẦN 3: SOI KÈO SỔ LỆNH CHI TIẾT & KHUNG QUẢN TRỊ RỦI RO
    # -------------------------------------------------------------
    st.markdown("### 🔬 Phần 3: Soi Kèo Sổ Lệnh Chi Tiết & Khung Quản Trị Rủi Ro")
    col_sel, col_empty = st.columns([1, 2])
    with col_sel:
        symbol_list = df_all["Mã CP"].tolist()
        selected_symbol = st.selectbox("Chọn mã cổ phiếu phân tích sâu:", symbol_list)
    
    if selected_symbol and selected_symbol in snapshot_dict:
        selected_snap = snapshot_dict[selected_symbol]
        selected_row = df_all[df_all["Mã CP"] == selected_symbol].iloc[0]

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

            # Radar Chart Động 4 Trụ Cột Đa Chiều với Benchmark So Sánh
            st.markdown("##### 🕸️ Radar 4 Trụ Cột Định Lượng Động (So Sánh Đối Chuẩn)")
            
            radar_options = ["Mặt bằng chung Thị trường (Benchmark)"] + [s for s in symbol_list if s != selected_symbol]
            radar_comp_target = st.selectbox("Đối chuẩn so sánh đa chiều:", radar_options, key="dyn_radar_comp")

            categories = ['Động lượng Giá', 'Thanh khoản Phiên', 'Dòng tiền Khối ngoại', 'Cung - Cầu Sổ lệnh (OBI)']
            scores_selected = [
                float(selected_row["Động lượng"] or 0),
                float(selected_row["Thanh khoản"] or 0),
                float(selected_row["Khối ngoại"] or 0),
                float(selected_row["Cung - Cầu (OBI)"] or 0)
            ]

            fig_radar = go.Figure()

            # Trace 1: Mã được chọn
            fig_radar.add_trace(go.Scatterpolar(
                r=scores_selected + [scores_selected[0]],
                theta=categories + [categories[0]],
                fill='toself',
                fillcolor='rgba(37, 99, 235, 0.35)',
                name=f"🎯 {selected_symbol}",
                line=dict(color='#2563EB', width=2.5),
                mode='lines+markers',
                marker=dict(size=7, color='#1D4ED8')
            ))

            # Trace 2: Đối chuẩn so sánh (Benchmark toàn thị trường hoặc Cổ phiếu thứ 2)
            if radar_comp_target == "Mặt bằng chung Thị trường (Benchmark)":
                scores_benchmark = [
                    float(df_all["Động lượng"].median()),
                    float(df_all["Thanh khoản"].median()),
                    float(df_all["Khối ngoại"].median()),
                    float(df_all["Cung - Cầu (OBI)"].median())
                ]
                comp_name = "⚖️ Trung vị Thị trường"
                comp_line_color = "#F59E0B"
                comp_fill_color = "rgba(245, 158, 11, 0.15)"
            else:
                comp_row = df_all[df_all["Mã CP"] == radar_comp_target].iloc[0]
                scores_benchmark = [
                    float(comp_row["Động lượng"] or 0),
                    float(comp_row["Thanh khoản"] or 0),
                    float(comp_row["Khối ngoại"] or 0),
                    float(comp_row["Cung - Cầu (OBI)"] or 0)
                ]
                comp_name = f"⚔️ {radar_comp_target}"
                comp_line_color = "#10B981"
                comp_fill_color = "rgba(16, 185, 129, 0.15)"

            fig_radar.add_trace(go.Scatterpolar(
                r=scores_benchmark + [scores_benchmark[0]],
                theta=categories + [categories[0]],
                fill='toself',
                fillcolor=comp_fill_color,
                name=comp_name,
                line=dict(color=comp_line_color, width=2, dash='dash'),
                mode='lines+markers',
                marker=dict(size=5, color=comp_line_color)
            ))

            fig_radar.update_layout(
                polar=dict(
                    radialaxis=dict(visible=True, range=[0, 100], tickfont=dict(size=9), gridcolor="#E2E8F0"),
                    angularaxis=dict(tickfont=dict(size=11, color="#1E293B"))
                ),
                legend=dict(orientation="h", yanchor="bottom", y=-0.25, xanchor="center", x=0.5),
                height=320,
                margin=dict(l=30, r=30, t=15, b=35),
                paper_bgcolor="rgba(0,0,0,0)"
            )
            st.plotly_chart(fig_radar, use_container_width=True, config={'displayModeBar': False})

    st.markdown("---")

    # -------------------------------------------------------------
    # PHẦN 4: BẢN TIN PHÂN TÍCH HỌC THUẬT (BROKER FLASH NOTE)
    # -------------------------------------------------------------
    st.markdown("### 📢 Phần 4: Bản Tin Phân Tích Học Thuật (Broker Flash Note)")
    st.caption("Tạo bản tin mô tả dữ liệu và kết quả xếp hạng; không phải tư vấn đầu tư hoặc nội dung gửi lệnh.")
    
    col_b_sel, col_b_btn = st.columns([2, 1])
    with col_b_sel:
        broker_symbol = st.selectbox("Chọn mã cổ phiếu cần tạo bản tin phân tích:", df_all["Mã CP"].tolist(), key="broker_symbol_select")
    
    b_snap = snapshot_dict[broker_symbol]
    b_row = df_all[df_all["Mã CP"] == broker_symbol].iloc[0]
    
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
(Nguồn: Hệ thống FinTech Smart Screener UEL | VPBankS & SSI FastConnect Data)"""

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
    - **Cổng bổ sung SSI FastConnect API v3:** Tự động điều phối khi môi trường máy trạm không đáp ứng whitelist, bảo đảm **100% dữ liệu thị trường thực tế** (HOSE, HNX, UPCOM, VN30).

    #### Các trụ cột định lượng vi cấu trúc:
    1. **Độ lệch Cung - Cầu Sổ lệnh (Order Book Imbalance - OBI):**
       $$OBI = \\frac{\\sum_{i=1}^3 \\text{BidVol}_i - \\sum_{i=1}^3 \\text{AskVol}_i}{\\sum_{i=1}^3 \\text{BidVol}_i + \\sum_{i=1}^3 \\text{AskVol}_i} \\in [-1.0, 1.0]$$
    
    2. **Thanh khoản & Giá trị Giao dịch:** Xếp hạng theo phân vị của `totalTradingValue` nhằm lọc các mã có thanh khoản thật và dòng tiền hoạt động mạnh.
    
    3. **Dòng tiền Nước ngoài (Foreign Flow Impact):**
       $$\\text{Foreign Impact} = \\frac{\\text{Foreign Net Value}}{\\text{Total Traded Value}}$$

    4. **Động lượng phiên (Price Momentum):** Kết hợp tỷ lệ thay đổi giá trong phiên (`percentPriceChange`) và vị thế giá đóng cửa trong biên độ `lowPrice–highPrice`.
    
    5. **Điểm tổng hợp Đa nhân tố (Composite Multi-Factor Score):**
       $$\\text{Score} = 0.30 \\cdot S_{\\text{Momentum}} + 0.25 \\cdot S_{\\text{Liquidity}} + 0.25 \\cdot S_{\\text{Foreign}} + 0.20 \\cdot S_{\\text{OBI}}$$

    #### Cơ sở và giới hạn ngưỡng:
    - OBI `> +0.20` và `< -0.20` là quy tắc mô tả áp lực mua/bán tương đối Top 3; không phải xác suất dự báo giá.
    - Quy tắc Mua Bứt Phá (`score >= 70`, `OBI > 0.15`) và Tích Lũy Gom (`score >= 55`, `OBI > 0`) là ngưỡng nghiệp vụ minh họa, chưa được ước lượng trên dữ liệu ngoài mẫu.
    - Quy tắc Cảnh Báo Bán (`OBI < -0.20` hoặc `score < 40`) là cảnh báo giám sát, không phải khuyến nghị đặt lệnh.
    - Sản phẩm hiện không dùng học máy hay dự báo giá. Nó xếp hạng snapshot trong universe và không có backtest/đo lường lợi nhuận ngoài mẫu.
    - Trọng số 30/25/25/20 là cấu hình ban đầu, chưa được tối ưu bằng hồi quy, kinh tế lượng hoặc học máy.    
    ---
    
    ### ⚠️ Khuyến cáo Rủi ro & Miễn trừ Trách nhiệm Học thuật
    - **Mục đích đồ án:** Đây là sản phẩm nghiên cứu ứng dụng công nghệ tài chính phục vụ học phần *Gói phần mềm ứng dụng cho tài chính 1* tại Trường Đại học Kinh tế - Luật (UEL).
    - **Không phải khuyến nghị đầu tư:** Mọi dữ liệu, phân tích, xếp hạng và tín hiệu chỉ mang tính chất tham khảo học thuật, không cấu thành lời chào mua/bán hay tư vấn đầu tư tiền thật.
    - **Không phát sinh giao dịch tiền thật:** Hệ thống không cung cấp nút hoặc endpoint đặt, sửa, hủy lệnh; mọi mức vùng giá, target hoặc stop-loss chỉ là khung mô phỏng phân tích.
    """)

if auto_refresh:
    time.sleep(refresh_sec)
    st.rerun()
