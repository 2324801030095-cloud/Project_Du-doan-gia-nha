"""Trang Trước và sau làm sạch: cùng mô hình, chỉ đổi dữ liệu học (Bước 11b notebook). Chỉ để đối chiếu."""
import pandas as pd
import streamlit as st

from chung import hinh_anh, loi_muc, so, tai

A = tai()
st.title("Dữ liệu trước và sau làm sạch")
st.warning("Chỉ để đối chiếu kết quả của mô hình dùng trong bài, **không** dùng để chọn mô hình.", icon="ℹ️")
st.markdown(f"Cùng mô hình **{A.TEN}** và siêu tham số đã chọn, chỉ đổi dữ liệu học (Bước 11b của notebook). "
            "“Chưa làm sạch”: giữ 5 căn > 4.000 sqft, không điền NA có nghĩa “không có”, không tạo 5 biến tổng hợp.")
hinh_anh("15_truoc_sau_lam_sach.png", "(1) 5 căn > 4.000 sqft bị loại. (2) Số ô thiếu trước và sau làm sạch. "
         "(3) RMSE log của mô hình theo từng phương án.")
ls = A.ls
if ls is None:
    loi_muc("results/so_sanh_lam_sach.csv", A.loi["ls"])
    st.stop()

for cach, nhom in ls.groupby("Cách chấm", sort=False):
    st.subheader(cach)
    cot_dem = "Số căn train" if nhom["Số căn train"].notna().all() else "Số căn test"
    st.dataframe(pd.DataFrame({
        "Phương án": nhom.index, cot_dem: nhom[cot_dem].map(so).to_numpy(),
        "RMSE log": nhom["RMSE log"].map(lambda v: so(v, 4)).to_numpy(),
        "R² log giá": nhom["R² (log)"].map(lambda v: so(v, 3)).to_numpy(),
        "MAE (USD)": nhom["MAE (USD)"].map(so).to_numpy(),
        "MAPE": nhom["MAPE (%)"].map(lambda v: so(v, 2) + "%").to_numpy(),
        "Căn sai số ≤ ±10%": nhom["Trong ±10% (%)"].map(lambda v: so(v, 1) + "%").to_numpy()}),
        hide_index=True, width="stretch")
    if cach.startswith("Cùng") and A.ls_ktc is not None:
        r_ = A.ls_ktc.loc["RMSE log"]
        chua_0 = r_["KTC 95% dưới"] <= 0 <= r_["KTC 95% trên"]
        st.markdown(f"RMSE log chưa làm sạch trừ đã làm sạch là {so(r_['Chênh (chưa − đã làm sạch)'], 4)}, "
                    f"KTC 95% [{so(r_['KTC 95% dưới'], 4)}; {so(r_['KTC 95% trên'], 4)}]"
                    + (f", chứa 0: trên cùng các căn test, làm sạch gần như không đổi sai số của {A.TEN} "
                       "(hồi quy bền vững)." if chua_0 else "."))
    elif not cach.startswith("Cùng"):
        st.caption("Mỗi bộ dữ liệu tự chia nên tập test khác nhau. Sai số của dữ liệu thô lớn hơn chủ yếu vì căn "
                   "> 4.000 sqft rơi vào tập test, ngoài phạm vi dùng mô hình.")

st.subheader("Vì sao vẫn làm sạch")
st.markdown("- Loại căn > 4.000 sqft xác định rõ phạm vi dùng mô hình, đúng khuyến nghị của tác giả bộ dữ liệu.\n"
            "- NA được hiểu đúng nghĩa “không có”; biến tổng hợp làm hệ số OLS rút gọn dễ diễn giải.\n"
            "- Trang định giá tạo căn nhà theo đúng cấu trúc dữ liệu đã làm sạch.")
