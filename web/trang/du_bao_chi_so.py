"""Trang Dự báo chỉ số FHFA: so sánh 4 phương án bằng kiểm định lùi, độ phủ thực tế của dải 80%."""
import pandas as pd
import streamlit as st

from chung import hinh_anh, loi_muc, so, tai

A = tai()
st.title("Dự báo chỉ số giá FHFA")
st.caption("Phần mở rộng, tách khỏi định giá căn nhà: sai số ở đây là sai số dự báo chỉ số giá vùng Ames.")
if A.db is not None:
    st.markdown(f"Phương án được chọn: **{A.db['mo_hinh']}**. Đánh giá bằng kiểm định lùi: tại mỗi quý gốc từ 2005 "
                "chỉ dùng dữ liệu tới quý đó để dự báo 1–20 quý, rồi so với chỉ số thật.")
else:
    loi_muc("models/du_bao_gia_tuong_lai.json", A.loi["db"])

st.subheader("Sai số theo tầm dự báo")
if A.bang_db is not None:
    st.dataframe(A.bang_db.rename_axis("Phương án dự báo").rename(columns=lambda c: f"RMSE log (%) · {c}")
                 .map(lambda v: so(v, 2)), width="stretch")
    st.caption("Sắp xếp theo RMSE log trung bình 1–20 quý (tiêu chí chọn phương án).")
else:
    loi_muc("results/du_bao_kiem_dinh_lui.csv", A.loi["bang_db"])

st.subheader("Độ phủ thực tế của dải 80%")
if A.do_phu is not None:
    st.dataframe(pd.DataFrame({
        "Tầm dự báo": A.do_phu.index,
        "Độ phủ thực tế (%)": A.do_phu["Độ phủ thực tế (%)"].map(lambda v: so(v, 0)),
        "Số lần kiểm tra": A.do_phu["Số lần kiểm tra"],
        "Dải 80% hiện dùng (chỉ số)": A.do_phu["Khoảng 80% hiện dùng"].str.replace(".", ",", regex=False)}),
        hide_index=True, width="stretch")
    st.caption("Độ phủ thấp hơn nhiều so với 80% danh nghĩa, nên dải tương lai chỉ được trình bày như kịch bản.")

st.subheader("Đồ thị")
t1, t2 = st.tabs(["Chỉ số và dự báo 5 năm", "Sai số theo tầm dự báo"])
with t1:
    hinh_anh("14_du_bao_chi_so.png", "Chỉ số FHFA vùng Ames (quan sát) và dự báo 5 năm")
with t2:
    hinh_anh("13_du_bao_sai_so_theo_tam.png", "Sai số kiểm định lùi theo tầm dự báo của 4 phương án")
