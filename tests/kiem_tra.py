"""Kiểm thử đề tài: dữ liệu, mô hình đã lưu, số liệu báo cáo và ứng dụng web.

Chạy: python tests/kiem_tra.py   (sau khi đã chạy notebook). In ĐẠT / KHÔNG ĐẠT từng phép, mã thoát 1 nếu có lỗi.
"""
import json
import re
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC))
sys.stdout.reconfigure(encoding="utf-8")
from thu_vien.ames import (BaselineGiaKhuVuc, chi_so, chia_train_test, doc_du_lieu, he_so_quy_doi,  # noqa: E402
                           du_doan_qua_form, khoang_du_doan, lam_sach, nhap_duoc_tren_form, tao_can_nha)

LOI = []


def kiem(ten, dieu_kien, chi_tiet=""):
    print(("ĐẠT       " if dieu_kien else "KHÔNG ĐẠT ") + ten + (f"  ({chi_tiet})" if chi_tiet else ""))
    if not dieu_kien:
        LOI.append(ten)


raw = doc_du_lieu()
df = lam_sach(raw)
X, X_test, y, y_test = chia_train_test(df)
goi = joblib.load(GOC / "models" / "mo_hinh_ames.joblib")
kq = json.loads((GOC / "models" / "ket_qua.json").read_text(encoding="utf-8"))
mh = goi["mo_hinh"]

# 1. Dữ liệu và tiền xử lý
kiem("Dữ liệu gốc đủ 2.930 giao dịch", len(raw) == 2930, f"{len(raw)}")
kiem("Loại đúng 5 căn > 4.000 sqft", len(df) == 2925 and df["Gr Liv Area"].max() <= 4000)
kiem("Không còn NA ở biến có nghĩa 'không có'", df[["Pool QC", "Garage Type", "Bsmt Qual"]].notna().all().all())
kiem("Train/test 2.340 / 585, không trùng căn", len(X) == 2340 and len(X_test) == 585
     and X.index.intersection(X_test.index).empty)
kiem("Biến tổng hợp đúng công thức", np.allclose(df["Total SF"], df["Total Bsmt SF"] + df["1st Flr SF"] + df["2nd Flr SF"]))

# 2. Mô hình đã lưu tái lập đúng số liệu đã ghi
p = mh.predict(X_test)
c = chi_so(y_test, p)
ghi = kq["test"][goi["ten"]]
kiem("Mô hình đã lưu tái lập RMSE log test", abs(c["RMSE log"] - ghi["RMSE log"]) < 1e-6,
     f"{c['RMSE log']:.4f} vs {ghi['RMSE log']:.4f}")
kiem("Mô hình được chọn có RMSE log CV thấp nhất (trừ mốc, OLS rút gọn)",
     goi["ten"] == min((k for k in kq["cv"] if not k.startswith("Mốc") and "rút gọn" not in k),
                       key=lambda k: kq["cv"][k]["RMSE log CV"]))
moc = BaselineGiaKhuVuc().fit(X, y)
kiem("Mô hình tốt hơn mốc trên test", c["RMSE log"] < chi_so(y_test, moc.predict(X_test))["RMSE log"])
lo, hi = khoang_du_doan(p, goi["q_duoi"], goi["q_tren"])
phu = np.mean((np.exp(y_test) >= lo) & (np.exp(y_test) <= hi))
kiem("Độ phủ khoảng 80% trên test trong 75–85%", 0.75 <= phu <= 0.85, f"{100 * phu:.1f}%")
kiem("Độ phủ khớp số đã ghi", abs(phu - kq["khoang_80"]["do_phu_test"]) < 1e-9)

# 3. Hàm tạo căn nhà cho web: cấu trúc đúng, giá hợp lý và đơn điệu theo yếu tố chính
mau = goi["mau"]
can = tao_can_nha(mau)
kiem("tao_can_nha trả đúng các cột của tập train", list(can.columns) == goi["cot"])
gia = lambda **kw: float(np.exp(mh.predict(tao_can_nha(mau, **kw))[0]))
g0 = gia()
kiem("Căn điển hình có giá trong 100k–300k USD", 100_000 < g0 < 300_000, f"{g0:,.0f}")
kiem("Diện tích lớn hơn -> giá cao hơn", gia(dien_tich_o=2000) > g0)
kiem("Chất lượng cao hơn -> giá cao hơn", gia(chat_luong=8) > g0)
kiem("Nhà mới hơn -> giá cao hơn", gia(nam_xay=2005) > g0)
kiem("Khu đắt (NridgHt) > khu rẻ (MeadowV)", gia(khu="NridgHt") > gia(khu="MeadowV"))
hs, _ = he_so_quy_doi(2010, 6)
kiem("Hệ số quy đổi HPI dương và hợp lý", 1 < hs < 3, f"{hs:.3f}")

# 4. Dự đoán giá tương lai (Phần C)
from thu_vien.du_bao import MO_HINH, kiem_dinh_lui  # noqa: E402
from thu_vien.ames import doc_hpi  # noqa: E402

db = json.loads((GOC / "models" / "du_bao_gia_tuong_lai.json").read_text(encoding="utf-8"))
b = pd.DataFrame(db["bang"])
kiem("Bảng giá tương lai đủ hiện tại + 20 quý", list(b["h"]) == list(range(21)))
kiem("Quý hiện tại dùng đúng hệ số quy đổi FHFA", abs(b["he_so_tu_2010"].iloc[0] - hs) < 1e-9)
rong = b["q_tren"] - b["q_duoi"]
kiem("Kịch bản thấp – cao rộng dần theo thời gian", rong.iloc[20] > rong.iloc[8] > rong.iloc[0],
     f"{rong.iloc[0]:.3f} -> {rong.iloc[8]:.3f} -> {rong.iloc[20]:.3f}")
kiem("Thấp < dự đoán < cao ở mọi quý", bool(((b["q_duoi"] < 0) & (b["q_tren"] > 0)).all()))
l = np.log(doc_hpi())
l2 = l.copy(); l2.iloc[-8:] += 0.5                            # sửa 8 quý cuối
e1, e2 = kiem_dinh_lui(l), kiem_dinh_lui(l2)
du1 = l.to_numpy()[l.index.get_indexer(e1["goc"]) + e1["h"]] - e1["sai_so"]
du2 = l2.to_numpy()[l2.index.get_indexer(e2["goc"]) + e2["h"]] - e2["sai_so"]
truoc = (e1["goc"] < l.index[-8]).to_numpy()
kiem("Kiểm định lùi không nhìn tương lai (sửa dữ liệu sau gốc không đổi dự báo)",
     np.allclose(du1[truoc], du2[truoc]), f"{truoc.sum()} dự báo")
kiem("Mô hình dự báo đã lưu là một trong 4 mô hình", db["mo_hinh"] in MO_HINH)
ls = pd.read_csv(GOC / "results" / "so_sanh_lam_sach.csv", index_col=0)
cung = ls[ls["Cách chấm"].str.startswith("Cùng")]
kiem("So sánh làm sạch: dòng 'làm sạch đầy đủ' khớp RMSE log test của mô hình",
     abs(cung.loc["Làm sạch đầy đủ (dữ liệu của bài)", "RMSE log"] - ghi["RMSE log"]) < 1e-6 and len(cung) == 4)

# Chấm thận trọng: theo năm bán (Bước 11c) và qua đúng luồng form web (Bước 11d)
tg = pd.read_csv(GOC / "results" / "cham_theo_thoi_gian.csv", index_col=0)
kiem("Chấm theo thời gian: mô hình chọn tốt hơn mốc trên giao dịch 2010",
     tg.loc[goi["ten"], "RMSE log"] < tg.filter(like="Mốc", axis=0)["RMSE log"].iloc[0], f"{tg.loc[goi['ten'], 'RMSE log']:.4f}")
nhap = nhap_duoc_tren_form(X_test, X["Neighborhood"].unique()).to_numpy()
p_form = du_doan_qua_form(mh, goi["mau"], X_test[nhap])
lo, hi = khoang_du_doan(p_form, goi["q_duoi_form"], goi["q_tren_form"])
gia_n = np.exp(y_test[nhap].to_numpy())
phu_form = 100 * np.mean((gia_n >= lo) & (gia_n <= hi))
fw = kq["form_web"]["chi_so"]["Form web: 16 trường, ngày bán 6/2010 (như API)"]
kiem("Luồng form web tái lập MAPE và độ phủ đã ghi",
     abs(chi_so(y_test[nhap], p_form)["MAPE (%)"] - fw["MAPE (%)"]) < 1e-4
     and abs(phu_form - fw["Độ phủ khoảng 80% riêng cho form (%)"]) < 1e-4, f"MAPE {fw['MAPE (%)']:.2f}%, phủ {phu_form:.1f}%")
kiem("Khoảng 80% riêng cho form phủ 75–90% căn test", 75 <= phu_form <= 90)

# 5. Số liệu trong README và notebook khớp lần chạy
readme = (GOC / "README.md").read_text(encoding="utf-8")
so = f"{ghi['RMSE log']:.3f}".replace(".", ",")
kiem("README ghi đúng RMSE log test", so in readme, so)
so = f"{ghi['MAPE (%)']:.1f}".replace(".", ",")
kiem("README ghi đúng MAPE test", f"{so}%" in readme, so)
nb = json.loads((GOC / "notebooks" / "du_doan_gia_nha_ames.ipynb").read_text(encoding="utf-8"))
loi_nb = [o for c in nb["cells"] if c["cell_type"] == "code" for o in c.get("outputs", []) if o["output_type"] == "error"]
chua_chay = [c for c in nb["cells"] if c["cell_type"] == "code" and c.get("execution_count") is None]
kiem("Notebook đã chạy hết, không ô lỗi", not loi_nb and not chua_chay, f"{len(loi_nb)} lỗi, {len(chua_chay)} ô chưa chạy")
kiem("Notebook in đúng mô hình được chọn",
     any(re.search(rf"Mô hình được chọn.*{goi['ten']}", "".join(o.get("text", ""))) for c in nb["cells"]
         if c["cell_type"] == "code" for o in c.get("outputs", [])))

# 6. Ứng dụng web chạy được và định giá ra kết quả
try:
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(GOC / "web" / "app.py"), default_timeout=120).run()
    kiem("Web mở không lỗi", not at.exception, str(at.exception))
    nut_dinh_gia = lambda: next(b for b in at.button if b.label == "Định giá")
    nut_dinh_gia().click().run()
    gia_web = lambda nhan: next(m.value for m in at.metric if m.label.startswith(nhan))
    kiem("Web định giá ra giá dự đoán", not at.exception
         and gia_web("Giá mô hình · mặt bằng 2010") == f"{g0:,.0f} USD".replace(",", "."), gia_web("Giá mô hình"))
    at.switch_page("trang/xu_huong.py").run()                              # căn đã gửi đi theo sang trang xu hướng
    at.select_slider[0].set_value(at.select_slider[0].options[-1]).run()   # kéo tới +5 năm: trang chạy lại
    kiem("Web: kéo chọn quý tương lai, kết quả vẫn còn và đổi theo quý",
         not at.exception and any(m.label.startswith("Kịch bản giá · Q") and "2031" in m.label for m in at.metric))
    loi_trang = []
    for tr in ["so_sanh_mo_hinh", "chan_doan", "du_bao_chi_so", "du_lieu", "lam_sach", "dinh_gia"]:
        at.switch_page(f"trang/{tr}.py").run()
        if at.exception:
            loi_trang.append(tr)
    kiem("Web: mọi trang chủ đề mở không lỗi, quay lại trang định giá vẫn còn kết quả",
         not loi_trang and any(m.label.startswith("Giá mô hình") for m in at.metric), ", ".join(loi_trang))
    ten_mau = "Nhà lớn, mới – Northridge Heights"                         # căn giả định Bước 13 của notebook
    at.button_group[0].set_value(ten_mau).run()
    nut_dinh_gia().click().run()
    mong_doi = pd.read_csv(GOC / "results" / "vi_du_can_gia_dinh.csv").set_index("Căn").loc[ten_mau, "Giá dự đoán (USD)"]
    kiem("Web: căn mẫu Bước 13 cho đúng giá notebook", gia_web("Giá mô hình") == f"{mong_doi:,.0f} USD".replace(",", "."),
         gia_web("Giá mô hình"))
    at.number_input(key="f_nam_cai_tao").set_value(1960)
    at.number_input(key="f_nam_xay").set_value(1975)
    nut_dinh_gia().click().run()
    kiem("Web: năm cải tạo < năm xây được chỉnh và báo", at.session_state["tt"]["nam_cai_tao"] == 1975
         and any("nhỏ hơn năm xây" in i.value for i in at.info))
except ImportError:
    print("BỎ QUA    Web (chưa cài streamlit)")

# 7. Trợ lý (chế độ ngoại tuyến, không cần khóa): định giá đúng bằng hàm /api/valuation, chặn ngoài phạm vi
try:
    import os
    from fastapi.testclient import TestClient
    from web.api import app
    from web.dinh_gia import MAC_DINH, so
    os.environ.pop("GROQ_API_KEY", None)
    api = TestClient(app)
    hoi = lambda q: api.post("/api/chat", json={"messages": [{"role": "user", "content": q}]})  # noqa: E731
    tl = hoi("Nhà 1.800 sqft ở College Creek, chất lượng 7, xây 2000 giá bao nhiêu?").json()
    gia_api = api.post("/api/valuation", json=MAC_DINH | dict(khu="CollgCr", dien_tich_o=1800, chat_luong=7,
                                                              nam_xay=2000, nam_cai_tao=2000)).json()["modelPrice"]
    kiem("Trợ lý: định giá trong câu khớp /api/valuation", f"{so(gia_api)} USD" in tl["answer"], so(gia_api))
    kiem("Trợ lý: từ chối nhà ngoài phạm vi 400–4.000 sqft", "ngoài phạm vi" in hoi("nhà 9000 sqft").json()["answer"])
    kiem("Trợ lý: số sai số lấy từ kết quả đã lưu",
         so(kq["test"][goi["ten"]]["MAPE (%)"], 1) + "%" in hoi("Mô hình sai số bao nhiêu?").json()["answer"])
    kiem("Trợ lý: chặn yêu cầu rỗng", hoi("").status_code == 422)
except ImportError:
    print("BỎ QUA    Trợ lý (chưa cài fastapi)")

print(f"\n{'Tất cả đạt' if not LOI else f'{len(LOI)} phép KHÔNG ĐẠT'}")
sys.exit(1 if LOI else 0)
