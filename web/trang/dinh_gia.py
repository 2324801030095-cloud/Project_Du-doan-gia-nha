"""Trang Định giá căn nhà: form 16 thông số → giá mô hình 2010, khoảng 80%, giá quy đổi FHFA."""
import numpy as np
import pandas as pd
import streamlit as st

from chung import (CAN_MAU, MAC_DINH, TEN_BEP, TEN_DK_BAN, TEN_KHU, gia_2010, he_so_quy_doi, k_usd, khoang_du_doan,
                   loi_muc, so, tai, tao_can_nha, ten_quy, tom_tat_can, usd)

A = tai()
goi = A.goi


def dien_can_mau():
    ten = st.session_state.get("can_mau")
    if ten:
        for k, v in (MAC_DINH | CAN_MAU[ten]).items():
            st.session_state[f"f_{k}"] = v
        st.session_state["vua_dien"] = ten
        st.session_state["can_mau"] = None


st.title("Định giá nhà tại Ames")
st.caption(f"Hồi quy {A.TEN} trên log(giá), học từ giao dịch nhà ở tại Ames, Iowa giai đoạn 2006–2010 · "
           "quy đổi theo chỉ số giá nhà FHFA vùng Ames.")

cot_form, cot_kq = st.columns([11, 9], gap="large")

with cot_form:
    st.pills("Điền nhanh căn mẫu (Bước 13 của notebook)", list(CAN_MAU), key="can_mau", on_change=dien_can_mau,
             format_func=lambda t: t.split(" – ")[1] + " · " + t.split(" – ")[0].lower())
    if st.session_state.get("vua_dien"):
        st.caption(f"Đã điền **{st.session_state.pop('vua_dien')}** vào form. Bấm **Định giá** để tính.")
    khu_ds = sorted(goi["khu"], key=lambda k: TEN_KHU.get(k, k))
    with st.form("dinh_gia"):
        st.markdown("**Thông tin chính**")
        khu = st.selectbox("Khu (Neighborhood)", khu_ds, key="f_khu",
                           format_func=lambda k: f"{TEN_KHU.get(k, k)} ({goi['khu'][k]} căn trong dữ liệu)")
        a, b = st.columns(2)
        dien_tich_o = a.number_input("Diện tích ở trên mặt đất (sqft)", 400, 4000, step=50, key="f_dien_tich_o",
                                     help="400–4.000 sqft: mô hình học trên nhà ≤ 4.000 sqft. 1 m² ≈ 10,76 sqft.")
        nam_xay = a.number_input("Năm xây", 1872, 2010, key="f_nam_xay")
        chat_luong = b.slider("Chất lượng tổng thể (1 = rất kém, 10 = xuất sắc)", 1, 10, key="f_chat_luong")
        cho_gara = b.number_input("Số chỗ đỗ xe trong gara (0 = không có gara)", 0, 4, key="f_cho_gara")

        with st.expander("Diện tích và kết cấu: hầm, lô đất, số tầng"):
            hai_tang = st.checkbox("Nhà 2 tầng", key="f_hai_tang")
            dien_tich_ham = st.number_input("Diện tích tầng hầm (sqft, 0 = không có)", 0, 3000, step=50,
                                            key="f_dien_tich_ham")
            dien_tich_dat = st.number_input("Diện tích lô đất (sqft)", 1300, 60000, step=100, key="f_dien_tich_dat")
        with st.expander("Tình trạng và cải tạo"):
            tinh_trang = st.slider("Tình trạng hiện tại (1 = rất kém, 9 = xuất sắc)", 1, 9, key="f_tinh_trang")
            nam_cai_tao = st.number_input("Năm cải tạo gần nhất (bằng năm xây nếu chưa cải tạo)", 1950, 2010,
                                          key="f_nam_cai_tao", help="Nếu nhỏ hơn năm xây, mô hình tính bằng năm xây.")
        with st.expander("Tiện nghi và điều kiện bán"):
            c, d = st.columns(2)
            bep = c.selectbox("Chất lượng bếp", list(TEN_BEP), key="f_bep", format_func=TEN_BEP.get)
            phong_tam = c.number_input("Phòng tắm đầy đủ", 0, 4, key="f_phong_tam")
            phong_tam_nho = c.number_input("Phòng tắm nửa (bồn rửa + toilet)", 0, 2, key="f_phong_tam_nho")
            lo_suoi = d.number_input("Số lò sưởi", 0, 3, key="f_lo_suoi")
            dieu_kien = d.selectbox("Điều kiện bán", list(TEN_DK_BAN), key="f_dieu_kien_ban",
                                    format_func=TEN_DK_BAN.get)
            dieu_hoa = d.checkbox("Có điều hòa trung tâm", key="f_dieu_hoa")
        gui = st.form_submit_button("Định giá", type="primary", width="stretch")

if gui:
    st.session_state["tt"] = dict(
        khu=khu, dien_tich_o=dien_tich_o, hai_tang=hai_tang, chat_luong=chat_luong, tinh_trang=tinh_trang,
        nam_xay=nam_xay, nam_cai_tao=max(nam_cai_tao, nam_xay), dien_tich_ham=dien_tich_ham,
        cho_gara=cho_gara, phong_tam=phong_tam, phong_tam_nho=phong_tam_nho, dien_tich_dat=dien_tich_dat,
        bep=bep, lo_suoi=lo_suoi, dieu_hoa=dieu_hoa, dieu_kien_ban=dieu_kien)
    st.session_state["canh_bao_cai_tao"] = (
        f"Năm cải tạo {nam_cai_tao} nhỏ hơn năm xây {nam_xay} nên được tính bằng {nam_xay}."
        if nam_cai_tao < nam_xay else None)

# Kết quả gắn với căn ĐÃ GỬI (session_state), nên còn nguyên khi chuyển trang hay đang sửa form
tt = st.session_state.get("tt")
with cot_kq:
    if not tt:
        st.info("Nhập thông tin căn nhà (hoặc chọn một căn mẫu) rồi bấm **Định giá**. Kết quả gồm giá mô hình "
                "theo mặt bằng 2010, khoảng dự đoán 80% và giá quy đổi theo chỉ số FHFA. Xu hướng 5 năm nằm ở "
                "trang **Xu hướng giá 5 năm**.")
    else:
        p = goi["mo_hinh"].predict(tao_can_nha(goi["mau"], **tt))
        gia = float(np.exp(p[0]))
        # Khoảng dựng từ phần dư của chính luồng form (Bước 11d); artifact cũ chưa có thì dùng khoảng Bước 10
        lo, hi = (float(v[0]) for v in khoang_du_doan(p, goi.get("q_duoi_form", goi["q_duoi"]),
                                                       goi.get("q_tren_form", goi["q_tren"])))
        with st.container(border=True):
            if A.hpi is not None:
                hs, quy = he_so_quy_doi(2010, 6, A.hpi)
                with st.container(key="gia_quy_doi"):
                    st.metric(f"Giá quy đổi theo chỉ số FHFA · {ten_quy(quy)} (quý mới nhất)", usd(gia * hs))
                st.caption(f"= giá mô hình × {so(hs, 2)}, mức tăng chỉ số giá nhà FHFA vùng Ames từ {A.quy_2010} "
                           f"đến {ten_quy(quy)}. Đây là mức tăng trung bình của vùng, không phải giá thị trường "
                           "của riêng căn này.")
            else:
                loi_muc("chỉ số FHFA", A.loi["hpi"])
            m1, m2 = st.columns(2)
            m1.metric("Giá mô hình · mặt bằng 2010", usd(gia))
            m2.metric("Khoảng dự đoán 80% · mặt bằng 2010", k_usd(lo, hi))
            fw = (A.kq or {}).get("form_web")
            if fw and "q_duoi_form" in goi:
                c = fw["chi_so"]["Form web: 16 trường, ngày bán 6/2010 (như API)"]
                st.caption(f"Kiểm tra trên {fw['so_can']} căn test chỉ nhập 16 trường như form này: khoảng 80% chứa giá "
                           f"thật của {so(c['Độ phủ khoảng 80% riêng cho form (%)'], 1)}% số căn; sai số trung bình "
                           f"(MAPE) khoảng {so(c['MAPE (%)'], 1)}%, lớn hơn mức {so(A.kq['test'][A.TEN]['MAPE (%)'], 1)}% "
                           "khi có đủ 80 cột, vì các cột không hỏi lấy theo căn điển hình.")
            elif A.kq:
                k80, n = A.kq["khoang_80"], A.kq["so_can"]["test"]
                st.caption(f"Khoảng 80% đã kiểm tra trên {n} căn test giữ riêng: {so(100 * k80['do_phu_test'], 1)}% "
                           f"({k80['so_can_trong']}/{n} căn) có giá thật nằm trong khoảng.")
        if st.session_state.get("canh_bao_cai_tao"):
            st.info(st.session_state["canh_bao_cai_tao"])
        st.markdown(f"**Căn đã định giá:** {tom_tat_can(tt)}.")
        if A.du_lieu is not None:
            cung_khu = A.du_lieu.loc[A.du_lieu["Neighborhood"] == tt["khu"], "SalePrice"]
            st.caption(f"Giá bán trung vị ở {TEN_KHU.get(tt['khu'], tt['khu'])} trong dữ liệu: "
                       f"**{usd(cung_khu.median())}** ({len(cung_khu)} giao dịch, 2006–2010).")
        st.page_link("trang/xu_huong.py", label="Xem xu hướng giá căn này đến 5 năm", icon=":material/trending_up:")

if tt:
    st.divider()
    st.subheader("Nếu thay đổi một yếu tố")
    st.caption("Giá mô hình theo mặt bằng 2010. Mỗi dòng đổi đúng một yếu tố, các đặc điểm khác giữ nguyên.")
    dong = []
    for ten_bd, khoa, cong, tran, don_vi in [("+1 bậc chất lượng", "chat_luong", 1, 10, ""),
                                             ("+200 sqft diện tích ở", "dien_tich_o", 200, 4000, " sqft"),
                                             ("+1 chỗ gara", "cho_gara", 1, 4, " chỗ"),
                                             ("+1 phòng tắm đầy đủ", "phong_tam", 1, 4, ""),
                                             ("Nhà xây muộn hơn 10 năm", "nam_xay", 10, 2010, "")]:
        cu = tt[khoa]
        moi = min(cu + cong, tran)
        doi = {khoa: moi}
        if khoa == "nam_xay":
            doi["nam_cai_tao"] = max(tt["nam_cai_tao"], moi)
        fmt = (lambda v: str(v)) if khoa.startswith("nam") else (lambda v, dv=don_vi: so(v) + dv)
        if moi == cu:
            ap_dung = f"Đã ở giới hạn {fmt(tran)}, không đổi"
        else:
            ap_dung = f"{fmt(cu)} → {fmt(moi)}" + (f" (chạm giới hạn {fmt(tran)})" if moi - cu < cong else "")
            if khoa == "nam_xay" and doi["nam_cai_tao"] != tt["nam_cai_tao"]:
                ap_dung += f"; năm cải tạo {tt['nam_cai_tao']} → {doi['nam_cai_tao']}"
        g = gia_2010(goi, tt | doi)
        dong.append({"Thay đổi": ten_bd, "Mức áp dụng thực tế": ap_dung, "Giá mô hình mới": usd(g),
                     "Chênh (USD)": ("+" if g >= gia else "−") + so(abs(g - gia)),
                     "Chênh (%)": ("+" if g >= gia else "−") + so(abs(100 * (g / gia - 1)), 1) + "%"})
    st.dataframe(pd.DataFrame(dong), hide_index=True, width="stretch")
    st.caption("Khi một trường đã chạm giới hạn nhập liệu, mô hình chỉ thử đến giới hạn đó. Các đặc điểm không hỏi "
               "(mái, móng, ngoại thất…) lấy theo căn nhà điển hình của dữ liệu.")
