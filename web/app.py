"""Ứng dụng web định giá nhà Ames: điểm vào, menu trang theo chủ đề.

Chạy từ thư mục gốc dự án (để Streamlit đọc theme trong .streamlit/config.toml):
    python -m streamlit run web/app.py
Mỗi trang nằm trong web/trang/, phần dùng chung trong web/chung.py.
Cần các artifact do notebook tạo: models/*.joblib|json, dataset/processed/ames_da_xu_ly.csv, results/*.csv, results/figures/*.png.
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chung import MAC_DINH, loi_muc, nap_mo_hinh, thu  # noqa: E402

st.set_page_config(page_title="Định giá nhà Ames", page_icon="🏠", layout="wide")

st.html("""<style>
[data-testid="stMainBlockContainer"] { padding-top: 2.4rem; }
h1 { font-size: 2rem !important; padding-bottom: 0.1rem !important; }
.st-key-gia_quy_doi [data-testid="stMetricValue"] { font-size: 2.6rem; color: #0B6E69; font-weight: 700; }
.st-key-gia_quy_doi [data-testid="stMetricLabel"] p { font-size: 0.95rem; font-weight: 600; }
[data-testid="stMetricValue"] { font-variant-numeric: tabular-nums; }
[data-testid="stMetricValue"] div, [data-testid="stMetricValue"] p { white-space: normal !important; overflow: visible !important; text-overflow: clip !important; }
[data-testid="stMetricLabel"] p { white-space: normal !important; overflow: visible !important; }
.st-key-can_mau [data-testid="stButtonGroup"] > div { flex-wrap: wrap; }
@media (max-width: 640px) {
  [data-testid="stMetricValue"] { font-size: 1.7rem; }
  .st-key-gia_quy_doi [data-testid="stMetricValue"] { font-size: 2.2rem; }
}
:focus-visible { outline: 2px solid #0B6E69 !important; outline-offset: 2px; }
</style>""")

goi, loi_goi = thu(nap_mo_hinh)
if goi is None:
    st.title("Định giá nhà tại Ames")
    loi_muc("models/mo_hinh_ames.joblib", loi_goi)
    st.stop()

# Giữ giá trị form và quý đang chọn khi chuyển trang: Streamlit xóa trạng thái widget của trang không hiển thị,
# gán lại chính nó biến chúng thành trạng thái phiên thường.
for k, v in MAC_DINH.items():
    st.session_state.setdefault(f"f_{k}", v)
for k in [k for k in st.session_state if k.startswith("f_") or k == "quy_chon"]:
    st.session_state[k] = st.session_state[k]

trang = st.navigation({
    "Định giá": [
        st.Page("trang/dinh_gia.py", title="Định giá căn nhà", icon=":material/home:", default=True),
        st.Page("trang/xu_huong.py", title="Xu hướng giá 5 năm", icon=":material/trending_up:"),
    ],
    "Mô hình": [
        st.Page("trang/so_sanh_mo_hinh.py", title="So sánh mô hình", icon=":material/leaderboard:"),
        st.Page("trang/chan_doan.py", title="Chẩn đoán mô hình", icon=":material/troubleshoot:"),
        st.Page("trang/du_bao_chi_so.py", title="Dự báo chỉ số FHFA", icon=":material/query_stats:"),
    ],
    "Dữ liệu": [
        st.Page("trang/du_lieu.py", title="Bộ dữ liệu Ames", icon=":material/table_chart:"),
        st.Page("trang/lam_sach.py", title="Trước và sau làm sạch", icon=":material/cleaning_services:"),
    ],
}, position="top")
trang.run()
