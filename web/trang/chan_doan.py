"""Trang Chẩn đoán mô hình: các hình bằng chứng do notebook vẽ."""
import streamlit as st

from chung import hinh_anh

st.title("Chẩn đoán mô hình")
st.caption("Hình do notebook tạo (results/figures). Chọn từng mục để xem.")
muc = {
    "So sánh CV theo fold": ("05_so_sanh_cv.png", "RMSE log theo từng fold của kiểm định chéo 5-fold (tập train)"),
    "Tầm quan trọng theo nhóm": ("09_tam_quan_trong_nhom.png",
                                 "Hoán vị theo nhóm trên tập test: RMSE log tăng bao nhiêu khi xáo nhóm"),
    "Phần dư": ("07_chan_doan_phan_du.png", "Phần dư và dự đoán so với thực tế (tập test, log giá)"),
    "Chọn độ mạnh phạt α": ("06_duong_cong_alpha.png", "RMSE log kiểm định chéo theo α"),
}
for tab, (ten, chu_thich) in zip(st.tabs(list(muc)), muc.values()):
    with tab:
        hinh_anh(ten, chu_thich)
