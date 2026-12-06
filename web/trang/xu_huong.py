"""Trang Xu hướng giá 5 năm: giá căn đã định giá × chỉ số FHFA (quan sát rồi dự báo AR(4)), kèm dải kịch bản."""
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from chung import (HO_PHACH, TEAL, TEAL_NHAT, XANH_THAN, gia_2010, k_usd, loi_muc, so, tai, ten_quy, tom_tat_can,
                   usd)

A = tai()
st.title("Xu hướng giá đến 5 năm")
tt = st.session_state.get("tt")
if not tt:
    st.info("Chưa có căn nào được định giá. Hãy định giá một căn trước, rồi quay lại trang này.")
    st.page_link("trang/dinh_gia.py", label="Đến trang Định giá căn nhà", icon=":material/home:")
    st.stop()
if A.db is None:
    loi_muc("models/du_bao_gia_tuong_lai.json", A.loi["db"])
    st.stop()

gia = gia_2010(A.goi, tt)
st.markdown(f"**Căn đã định giá:** {tom_tat_can(tt)}. Giá mô hình · mặt bằng 2010: **{usd(gia)}**.")
st.page_link("trang/dinh_gia.py", label="Đổi thông tin căn nhà", icon=":material/edit:")

b = pd.DataFrame(A.db["bang"]).assign(quy=lambda d: pd.to_datetime(d["quy"]))
co_so = gia * b["he_so_tu_2010"]
tl = pd.DataFrame({"quy": b["quy"], "Quý": b["quy"].map(ten_quy), "h": b["h"], "Giá cơ sở": co_so,
                   "Thấp": co_so * np.exp(b["q_duoi"]), "Cao": co_so * np.exp(b["q_tren"])})
quy_goc = tl["Quý"].iloc[0]
nhan = [(f"{q} · quý gốc" if h == 0 else f"{q} · +{h / 4:g} năm") if h % 4 == 0 else q
        for h, q in zip(tl["h"], tl["Quý"])]
if st.session_state.get("quy_chon") not in nhan:
    st.session_state["quy_chon"] = nhan[4]
chon = st.select_slider("Chọn quý muốn xem (kéo, chạm hoặc dùng phím mũi tên)", options=nhan, key="quy_chon")
i = nhan.index(chon)
r = tl.iloc[i]
dt = 100 * (r["Giá cơ sở"] / tl["Giá cơ sở"].iloc[0] - 1)
m1, m2, m3 = st.columns(3)
m1.metric(f"Kịch bản giá · {r['Quý']}", usd(r["Giá cơ sở"]),
          f"{'+' if dt >= 0 else '−'}{so(abs(dt), 1)}% so với {quy_goc} (quý gốc)", delta_color="off",
          delta_arrow="off")
m2.metric(f"Dải thấp – cao · {r['Quý']}", k_usd(r["Thấp"], r["Cao"]))
m3.metric("Nguồn chỉ số ở quý này", "Quan sát FHFA" if r["h"] == 0 else f"Dự báo AR(4), +{r['h']} quý")

# Một chú giải duy nhất: mỗi mục có màu VÀ hình riêng (không truyền nghĩa chỉ bằng màu)
ten_duong, ten_goc, ten_dai, ten_chon = "Giá cơ sở (AR(4))", "Quan sát FHFA", "Dải thấp – cao", "Quý đang chọn"
tl["Chú giải"] = np.where(tl["h"] == 0, ten_goc, ten_duong)
tl["Giá"] = tl["Giá cơ sở"].map(usd)
tl["Dải"] = [k_usd(x, y) for x, y in zip(tl["Thấp"], tl["Cao"])]
mien = [ten_goc, ten_duong, ten_dai, ten_chon]
mau = alt.Color("Chú giải:N", title=None, legend=alt.Legend(orient="bottom", columns=2, labelLimit=150, columnPadding=14),
                scale=alt.Scale(domain=mien, range=[XANH_THAN, TEAL, TEAL_NHAT, HO_PHACH]))
hinh = alt.Shape("Chú giải:N", title=None, scale=alt.Scale(domain=mien, range=["square", "circle", "square", "diamond"]))
nen = alt.Chart(tl).encode(x=alt.X("quy:T", title=None, axis=alt.Axis(format="Q%q/%Y", tickCount=6, grid=False)))
truc_y = alt.Axis(title="USD", labelExpr="format(datum.value / 1000, ',.0f') + 'k'", gridOpacity=0.35)
tip = [alt.Tooltip("Quý:N"), alt.Tooltip("Chú giải:N", title="Số liệu"),
       alt.Tooltip("Giá:N", title="Giá cơ sở"), alt.Tooltip("Dải:N", title="Thấp – cao")]
tip_ngan = tip[:1] + tip[2:]
hang = lambda ten: {"Chú giải": f"'{ten}'"}  # noqa: E731
bieu_do = alt.layer(
    nen.mark_area(opacity=0.45).encode(y=alt.Y("Thấp:Q", axis=truc_y, scale=alt.Scale(zero=False)),
                                       y2="Cao:Q", color=mau, tooltip=tip_ngan).transform_calculate(**hang(ten_dai)),
    nen.mark_line(strokeWidth=2.5).encode(y="Giá cơ sở:Q", color=mau, tooltip=tip_ngan)
    .transform_calculate(**hang(ten_duong)),
    nen.mark_point(filled=True, opacity=1).encode(
        y="Giá cơ sở:Q", color=mau, shape=hinh, tooltip=tip,
        size=alt.condition(alt.datum.h == 0, alt.value(110), alt.value(45))),
    alt.Chart(tl.iloc[[i]]).mark_rule(strokeDash=[4, 3], strokeWidth=1.5).encode(x="quy:T", color=mau)
    .transform_calculate(**hang(ten_chon)),
    alt.Chart(tl.iloc[[i]]).mark_point(filled=True, size=170, opacity=1).encode(
        x="quy:T", y="Giá cơ sở:Q", color=mau, shape=hinh, tooltip=tip_ngan).transform_calculate(**hang(ten_chon)),
).properties(height=360).configure_view(stroke=None)

cot_bd, cot_gc = st.columns([13, 7], gap="medium")
cot_bd.altair_chart(bieu_do, width="stretch")
phu = A.db["do_phu_thoi_gian_thuc"]
so_sanh_ar = ""
if A.bang_db is not None and len(A.bang_db) > 1:
    tb = A.bang_db["TB 1–20 quý"]
    so_sanh_ar = (f" AR(4) có RMSE log trung bình 1–20 quý thấp nhất trong {len(tb)} phương án "
                  f"({so(tb.iloc[0], 2)}%, sát {tb.index[1].split(' (')[0].lower()} {so(tb.iloc[1], 2)}%).")
cot_gc.warning(
    f"**Cách đọc kịch bản.** Giá cơ sở = giá mô hình {A.TEN} (mặt bằng 2010) × hệ số chỉ số FHFA so với "
    f"{A.quy_2010}, giả định căn nhà tăng cùng nhịp trung bình vùng Ames. Sau {quy_goc}, chỉ số được dự báo "
    f"bằng AR(4).{so_sanh_ar}\n\n"
    f"Dải thấp – cao gộp sai số định giá căn nhà và sai số dự báo chỉ số. Kiểm định lùi của dải dự báo "
    f"chỉ số FHFA cho thấy dải này chỉ chứa giá trị thật khoảng **{phu['4 quý']:.0f}%** số lần sau 1 năm "
    f"và **{phu['20 quý']:.0f}%** sau 5 năm (giá nhà đi theo giai đoạn mà mô hình không báo trước). "
    "Đây là kịch bản tham khảo, không phải khoảng tin cậy hay lợi nhuận chắc chắn.", icon="⚠️")
st.page_link("trang/du_bao_chi_so.py", label="Cách chọn và kiểm định mô hình dự báo chỉ số", icon=":material/query_stats:")
