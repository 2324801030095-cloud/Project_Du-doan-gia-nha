"""Trang Bộ dữ liệu Ames: nguồn, quy mô, phân bố giá, tương quan, giá theo khu."""
import pandas as pd
import streamlit as st

from chung import TEN_KHU, hinh_anh, loi_muc, so, tai, ten_quy

A = tai()
st.title("Bộ dữ liệu Ames Housing")
if A.kq is not None:
    n = A.kq["so_can"]
    c = st.columns(4)
    c[0].metric("Giao dịch gốc", so(n["goc"]))
    c[1].metric("Sau làm sạch", so(n["sau_lam_sach"]), f"bỏ {n['goc'] - n['sau_lam_sach']} căn > 4.000 sqft",
                delta_color="off", delta_arrow="off")
    c[2].metric("Tập train", so(n["train"]))
    c[3].metric("Tập test giữ riêng", so(n["test"]))
st.markdown("- **Nguồn:** Ames Housing (De Cock, 2011), giao dịch nhà ở tại Ames, Iowa, 2006–2010.\n"
            "- **Mục tiêu:** giá bán `SalePrice` (USD, giá tại thời điểm bán); mô hình học trên log(giá).\n"
            "- **Chỉ số vùng:** FHFA House Price Index vùng Ames (lấy qua FRED, chuỗi `ATNHPIUS11180Q`)"
            + (f", {ten_quy(A.hpi.index[0])}–{ten_quy(A.hpi.index[-1])}, {len(A.hpi)} quý." if A.hpi is not None else "."))
st.page_link("trang/lam_sach.py", label="Làm sạch thay đổi kết quả mô hình bao nhiêu?",
             icon=":material/cleaning_services:")

t1, t2, t3, t4 = st.tabs(["Phân bố giá", "Tương quan", "Diện tích và khu", "Giá trung vị theo khu"])
with t1:
    hinh_anh("01_phan_bo_gia.png", "Phân bố giá bán (USD) và log(giá), 2006–2010")
with t2:
    hinh_anh("03_tuong_quan.png", "Tương quan Spearman của các biến số với giá bán")
with t3:
    hinh_anh("04_dien_tich_khu_vuc.png", "Giá bán theo diện tích ở (sqft) và theo khu, 2006–2010")
with t4:
    if A.du_lieu is None:
        loi_muc("dataset/processed/ames_da_xu_ly.csv", A.loi["du_lieu"])
    else:
        theo_khu = A.du_lieu.groupby("Neighborhood")["SalePrice"].agg(["size", "median"]).sort_values("median")
        st.caption("USD, giao dịch 2006–2010, sau làm sạch; sắp theo giá trung vị tăng dần.")
        st.dataframe(pd.DataFrame({"Khu": [f"{TEN_KHU.get(k, k)} ({k})" for k in theo_khu.index],
                                   "Số giao dịch": theo_khu["size"].to_numpy(),
                                   "Giá trung vị (USD)": theo_khu["median"].map(so).to_numpy()}),
                     hide_index=True, width="stretch", height=420)
