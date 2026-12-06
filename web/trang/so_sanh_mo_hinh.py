"""Trang So sánh mô hình: chỉ số của mô hình được chọn trên tập test, bảng 7 mô hình + mốc, Huber so với Ridge."""
import pandas as pd
import streamlit as st

from chung import loi_muc, so, tai, usd

A = tai()
TEN, kq = A.TEN, A.kq
st.title("So sánh mô hình")
if kq is None:
    loi_muc("models/ket_qua.json", A.loi["kq"])
    st.stop()

t = kq["test"][TEN]
n_test = kq["so_can"]["test"]
st.subheader(f"Mô hình được chọn: {TEN} · tập kiểm tra {n_test} căn")
c = st.columns(5)
c[0].metric("RMSE log", so(t["RMSE log"], 4))
c[1].metric("R² trên log giá", so(t["R² (log)"], 3))
c[2].metric("MAE", usd(t["MAE (USD)"]))
c[3].metric("MAPE", f"{so(t['MAPE (%)'], 1)}%")
c[4].metric("Độ phủ khoảng 80%", f"{so(100 * kq['khoang_80']['do_phu_test'], 1)}%",
            f"{kq['khoang_80']['so_can_trong']}/{n_test} căn", delta_color="off", delta_arrow="off")
st.caption("R² đo phần biến thiên của log(giá) mà mô hình giải thích, không phải tỷ lệ dự đoán đúng.")

bang = pd.DataFrame(kq["test"]).T
bang.insert(0, "RMSE log CV", pd.DataFrame(kq["cv"]).T["RMSE log CV"])
bang = bang.sort_values("RMSE log CV")
st.subheader("Bảng so sánh 7 mô hình và mốc")
st.dataframe(pd.DataFrame({
    "Mô hình": [f"{k} (được chọn)" if k == TEN else k for k in bang.index],
    "RMSE log CV (5-fold, train)": bang["RMSE log CV"].map(lambda v: so(v, 4)),
    "RMSE log test": bang["RMSE log"].map(lambda v: so(v, 4)),
    "R² log giá (test)": bang["R² (log)"].map(lambda v: so(v, 3)),
    "MAE test (USD)": bang["MAE (USD)"].map(so),
    "MAPE test": bang["MAPE (%)"].map(lambda v: so(v, 2) + "%"),
    "Căn sai số ≤ ±10% (test)": bang["Trong ±10% (%)"].map(lambda v: so(v, 1) + "%")}),
    hide_index=True, width="stretch")
st.caption(f"Sắp xếp theo RMSE log CV tăng dần, tiêu chí dùng để chọn mô hình: kiểm định chéo 5-fold trên "
           f"{so(kq['so_can']['train'])} căn train. Các cột “test” chấm một lần trên {n_test} căn giữ riêng. "
           f"Siêu tham số {TEN}: {', '.join(f'{k} = {v}' for k, v in kq['tham_so'].get(TEN, {}).items())}.")

st.subheader(f"{TEN} so với Ridge")
cap = A.so_sanh_cap[A.so_sanh_cap["So với"] == "Ridge"].set_index("Chỉ số") if A.so_sanh_cap is not None else None
if cap is not None and "RMSE log" in cap.index:
    r_ = cap.loc["RMSE log"]
    khac = [ct.split(" (")[0] for ct, dg in cap["Kết luận"].items() if ct != "RMSE log" and dg == f"{TEN} tốt hơn"]
    st.markdown(
        f"{TEN} có RMSE log test thấp hơn Ridge {so(abs(r_['Chênh (chọn − đối)']), 4)}, nhưng khoảng tin cậy 95% "
        f"của chênh lệch là [{so(r_['KTC 95% dưới'], 4)}; {so(r_['KTC 95% trên'], 4)}], chứa 0, nên chưa đủ bằng "
        f"chứng để nói {TEN} tốt hơn Ridge theo RMSE log. "
        + (f"Theo {' và '.join(khac)}, KTC 95% của chênh lệch không chứa 0 và nghiêng về {TEN}." if khac else ""))
else:
    loi_muc("results/so_sanh_cap.csv", A.loi["so_sanh_cap"])

st.subheader("Vai trò của từng mô hình")
st.markdown(
    f"- **{TEN}**: hồi quy bền vững, giảm ảnh hưởng của giao dịch bất thường; RMSE log CV thấp nhất nên được chọn.\n"
    "- **Ridge**: đối chứng của Huber, cùng tiền xử lý nhưng dùng sai số bình phương.\n"
    "- **OLS rút gọn (14 biến)**: dùng để diễn giải hệ số (sai số chuẩn HC3), không dùng để dự đoán.\n"
    "- **Mốc**: đơn giá trung vị theo khu × diện tích ở, để biết hồi quy hơn cách tính nhẩm bao nhiêu.")
st.page_link("trang/chan_doan.py", label="Xem chẩn đoán mô hình (CV theo fold, phần dư, tầm quan trọng)",
             icon=":material/troubleshoot:")
