"""Trợ lý hỏi đáp cho web demo Ames (theo cách làm của đề tài Phú Hòa).

- Chế độ AI: mô hình ngôn ngữ trên Groq (chuẩn OpenAI) hiểu câu hỏi và GỌI CÔNG CỤ là các hàm định giá / số liệu
  của đề tài, nên mọi con số đều do mô hình hồi quy tính. Khóa GROQ_API_KEY chỉ đọc ở máy chủ, không gửi xuống trình duyệt.
- Không có khóa, mất mạng hay lỗi API: trả lời ngoại tuyến bằng luật từ khóa + bộ đọc thông số căn nhà trong câu.
"""
import json
import logging
import os
import re
import unicodedata

import httpx

from thu_vien.ames import TEN_KHU
from web.dinh_gia import MAC_DINH, so

logger = logging.getLogger(__name__)
GROQ = "https://api.groq.com/openai/v1/chat/completions"
MO_HINH = ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]  # mô hình đầu hết hạn mức (429) thì dùng mô hình sau

HE_THONG = """Bạn là trợ lý của đề tài "Dự đoán giá nhà bằng mô hình hồi quy trên bộ dữ liệu Ames Housing" (môn Học máy). Trả lời tiếng Việt, ngắn gọn.
- Mọi con số phải lấy từ công cụ, không tự bịa. Giá mô hình là mặt bằng giá 2010 (dữ liệu 2006–2010, Ames, Iowa, USD).
- Giá hiện tại chỉ là QUY ĐỔI THEO CHỈ SỐ FHFA của cả vùng, không phải giá thị trường của riêng căn đó; giá 5 năm tới là KỊCH BẢN tham khảo (dải kịch bản chỉ chứa giá trị thật khoảng 9% số lần ở tầm 5 năm khi kiểm tra lùi).
- Khi định giá, gọi công cụ ngay với thông số đã có (thông số thiếu lấy theo căn điển hình); nêu giá mô hình, khoảng 80%, giá quy đổi hiện tại, và nói rõ những thông số nào đã giả định.
- Diện tích tính bằng sqft (1 m² ≈ 10,764 sqft); mô hình chỉ dùng cho nhà 400–4.000 sqft.
- Hệ số hồi quy là liên hệ khi giữ các biến khác cố định, không phải tác động nhân quả.
- Có thể gợi ý trang: #dinh-gia, #xu-huong, #mo-hinh, #chan-doan, #chi-so-fhfa, #du-lieu, #lam-sach.
- Dùng markdown đơn giản (in đậm, gạch đầu dòng). Không trả lời chủ đề ngoài đề tài / giá nhà Ames."""

_SO = {"type": "integer"}
CONG_CU = [
    {"type": "function", "function": {
        "name": "dinh_gia_nha",
        "description": "Định giá một căn nhà ở Ames bằng mô hình Huber của đề tài. Thông số không nêu lấy theo căn điển hình.",
        "parameters": {"type": "object", "properties": {
            "khu": {"type": "string", "description": "Mã khu Ames (NAmes, OldTown, NridgHt, CollgCr...) hoặc tên đầy đủ"},
            "dien_tich_o": _SO | {"description": "Diện tích ở trên mặt đất, sqft (400–4000)"},
            "hai_tang": {"type": "boolean"},
            "chat_luong": _SO | {"description": "Chất lượng tổng thể 1–10"},
            "tinh_trang": _SO | {"description": "Tình trạng tổng thể 1–9"},
            "nam_xay": _SO, "nam_cai_tao": _SO,
            "dien_tich_ham": _SO | {"description": "Diện tích tầng hầm, sqft"},
            "cho_gara": _SO, "phong_tam": _SO | {"description": "Phòng tắm đầy đủ"}, "phong_tam_nho": _SO,
            "dien_tich_dat": _SO | {"description": "Diện tích lô đất, sqft"},
            "bep": {"type": "string", "enum": ["Ex", "Gd", "TA", "Fa"]}, "lo_suoi": _SO, "dieu_hoa": {"type": "boolean"},
            "dieu_kien_ban": {"type": "string", "enum": ["Normal", "Abnorml", "Partial", "Family"]}}}}},
    {"type": "function", "function": {
        "name": "thong_tin_mo_hinh",
        "description": "Sai số của mô hình (tập test, theo năm bán, qua form web), độ phủ khoảng 80%, mô hình dự báo FHFA.",
        "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {
        "name": "gia_theo_khu",
        "description": "Giá bán trung vị và số giao dịch của từng khu dân cư Ames (2006–2010), xếp từ rẻ đến đắt.",
        "parameters": {"type": "object", "properties": {}}}},
]


def _bo_dau(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn").replace("đ", "d")


def ma_khu(chu):
    """Mã khu từ mã hoặc tên khu (không phân biệt hoa thường, dấu); None nếu không thấy."""
    t = _bo_dau(chu)
    for ma, ten in sorted(TEN_KHU.items(), key=lambda kv: -len(kv[1])):
        if _bo_dau(ten) in t or re.search(rf"\b{re.escape(ma.lower())}\b", t):
            return ma
    return None


def chuan_hoa_can(tham_so):
    """Gộp thông số với mặc định, đổi tên khu thành mã, số thực thành số nguyên. Kiểm tra giới hạn để ở CanNha."""
    v = dict(tham_so)
    if isinstance(v.get("khu"), str) and v["khu"] not in TEN_KHU:
        v["khu"] = ma_khu(v["khu"]) or v["khu"]
    for k, mac_dinh in MAC_DINH.items():
        if isinstance(mac_dinh, int) and not isinstance(mac_dinh, bool) and isinstance(v.get(k), float):
            v[k] = round(v[k])
    if "nam_xay" in v and "nam_cai_tao" not in v:
        v["nam_cai_tao"] = v["nam_xay"]
    return MAC_DINH | {k: x for k, x in v.items() if k in MAC_DINH}, sorted(set(MAC_DINH) - set(v))


# ---------- Ngoại tuyến ----------
def doc_can_trong_cau(cau):
    """Đọc thông số căn nhà viết tự do: '1800 sqft', '150 m2', 'chất lượng 8', 'xây 2005', 'gara 2', tên khu."""
    t = _bo_dau(cau)
    v = {}
    if m := re.search(r"(\d[\d.,]*)\s*(sqft|sq ?ft|ft2|feet|foot)", t):
        v["dien_tich_o"] = int(re.sub(r"[.,]", "", m.group(1)))
    elif m := re.search(r"(\d[\d.,]*)\s*(m2|m²|met vuong)", t):
        v["dien_tich_o"] = round(float(m.group(1).replace(",", ".")) * 10.764)
    for khoa, mau in [("chat_luong", r"chat luong\D{0,4}(\d{1,2})"), ("nam_xay", r"(?:xay|built)\D{0,8}((?:18|19|20)\d\d)"),
                      ("cho_gara", r"gara\D{0,4}(\d)"), ("phong_tam", r"(\d)\s*(?:phong )?tam")]:
        if m := re.search(mau, t):
            v[khoa] = int(m.group(1))
    if re.search(r"2 tang|hai tang|2 storey|two.?stor", t):
        v["hai_tang"] = True
    if khu := ma_khu(cau):
        v["khu"] = khu
    return v


TU_KHOA = [  # (ý định, các cụm từ đã bỏ dấu) — xét theo thứ tự
    ("lam_sach", ["lam sach", "ngoai lai", "o thieu", "du lieu tho", "chua lam sach"]),
    ("tuong_lai", ["tuong lai", "5 nam", "fhfa", "hien nay", "hien tai", "bay gio", "du bao", "xu huong", "2026", "2031"]),
    ("khoang", ["khoang 80", "80%", "do phu", "khoang du doan"]),
    ("mo_hinh", ["sai so", "mape", "rmse", "chinh xac", "mo hinh", "huber", "ridge", "r2", "r²"]),
    ("khu", ["khu nao", "dat nhat", "re nhat", "khu vuc", "khu dan cu"]),
    ("dinh_gia", ["dinh gia", "gia bao nhieu", "bao nhieu tien", "gia nha", "uoc tinh"]),
    ("chao", ["xin chao", "chao ban", "hello", "cam on"]),
]
GOI_Y = ("Bạn có thể hỏi: **định giá** một căn (ví dụ *nhà 1.800 sqft ở College Creek, chất lượng 7, xây 2000*), "
         "**sai số của mô hình**, **khoảng 80%**, **giá hiện tại và 5 năm tới**, **khu nào đắt nhất**, "
         "hoặc **làm sạch dữ liệu** thay đổi kết quả thế nào.")


TEN_THONG_SO = dict(khu="khu", dien_tich_o="diện tích ở", hai_tang="số tầng", chat_luong="chất lượng",
                    tinh_trang="tình trạng", nam_xay="năm xây", nam_cai_tao="năm cải tạo", dien_tich_ham="hầm",
                    cho_gara="gara", phong_tam="phòng tắm", phong_tam_nho="phòng tắm nửa", dien_tich_dat="lô đất",
                    bep="bếp", lo_suoi="lò sưởi", dieu_hoa="điều hòa", dieu_kien_ban="điều kiện bán")


def tra_loi_ngoai_tuyen(cau, cong_cu):
    t = _bo_dau(cau) + " "
    can = doc_can_trong_cau(cau)
    y_dinh = "dinh_gia" if "dien_tich_o" in can else next((y for y, cum in TU_KHOA if any(c in t for c in cum)), None)
    if y_dinh == "dinh_gia":
        if "dien_tich_o" not in can:
            return "Cho mình biết ít nhất **diện tích ở** (sqft hoặc m²) và **khu**, hoặc nhập đủ thông số ở trang **[Định giá](#dinh-gia)**."
        k = cong_cu["dinh_gia_nha"](can)
        if "loi" in k:
            return f"Không định giá được: {k['loi']}"
        gia_dinh = ", ".join(TEN_THONG_SO[x] for x in k["thong_so_gia_dinh"]) or "không có"
        return (f"**{k['tom_tat']}**\n"
                f"- Giá mô hình (mặt bằng 2010): **{so(k['gia_2010'])} USD**, khoảng 80%: {so(k['thap_2010'])}–{so(k['cao_2010'])} USD\n"
                f"- Giá quy đổi theo chỉ số FHFA ({k['quy_hien_tai']}): **{so(k['gia_quy_doi'])} USD** (mức tăng chung của vùng, không phải giá thị trường riêng căn này)\n"
                f"- Kịch bản 5 năm ({k['quy_5_nam']}): khoảng {so(k['gia_5_nam'])} USD\n"
                f"- Thông số lấy theo căn điển hình: {gia_dinh}. Xem chi tiết ở **[Định giá](#dinh-gia)**.")
    if y_dinh in ("mo_hinh", "khoang"):
        m = cong_cu["thong_tin_mo_hinh"]()
        t_ = m["tap_test"]
        dong = [f"Mô hình được chọn: **{m['mo_hinh']}** (hồi quy bền vững trên log giá).",
                f"- Tập test {m['so_can_test']} căn: RMSE log {so(t_['RMSE log'], 3)}, MAPE **{so(t_['MAPE (%)'], 1)}%**, R² {so(t_['R² (log)'], 3)}",
                f"- Khoảng 80% chứa giá thật của {so(m['do_phu_khoang_80_test'], 1)}% căn test"]
        if f := m.get("qua_form_web"):
            dong.append(f"- Khi chỉ nhập 16 trường như form web: MAPE **{so(f['MAPE (%)'], 1)}%**, khoảng 80% riêng cho form phủ {so(f['Độ phủ khoảng 80% riêng cho form (%)'], 1)}%")
        if g := m.get("theo_nam_ban"):
            dong.append(f"- Học 2006–2009, chấm giao dịch 2010: RMSE log {so(g['RMSE log'], 3)}, MAPE {so(g['MAPE (%)'], 1)}%")
        return "\n".join(dong + ["Chi tiết ở **[So sánh mô hình](#mo-hinh)**."])
    if y_dinh == "tuong_lai":
        m = cong_cu["thong_tin_mo_hinh"]()
        return (f"Giá mô hình theo **mặt bằng 2010** được quy đổi theo chỉ số giá nhà **FHFA** vùng Ames; sau quý mới nhất, "
                f"chỉ số được dự báo bằng **{m['du_bao_fhfa']}**. Kết quả là **kịch bản tham khảo**: dải kịch bản chỉ chứa "
                f"giá trị thật khoảng {so(m['do_phu_kich_ban']['4 quý'])}% số lần ở tầm 1 năm và {so(m['do_phu_kich_ban']['20 quý'])}% "
                "ở tầm 5 năm. Định giá một căn rồi xem **[Xu hướng 5 năm](#xu-huong)**.")
    if y_dinh == "khu":
        ds = cong_cu["gia_theo_khu"]()
        re_, dat = ds[:3], ds[-3:][::-1]
        f = lambda xs: "\n".join(f"- {x['name']}: {so(x['median'])} USD ({x['count']} giao dịch)" for x in xs)  # noqa: E731
        return f"Giá bán trung vị 2006–2010, **đắt nhất**:\n{f(dat)}\n**Rẻ nhất**:\n{f(re_)}"
    if y_dinh == "lam_sach":
        return ("Làm sạch loại **5 căn > 4.000 sqft** và điền NA có nghĩa \"không có\" (số ô thiếu từ 15.749 còn 491). "
                "Trên cùng 585 căn test, sai số của Huber gần như không đổi (RMSE log 0,1022 → 0,1017, KTC chứa 0) vì Huber là "
                "hồi quy bền vững. Xem biểu đồ ở **[Làm sạch](#lam-sach)**.")
    if y_dinh == "chao":
        return "Chào bạn! Mình là trợ lý của đề tài định giá nhà Ames. " + GOI_Y
    return "Mình chưa chắc bạn muốn hỏi gì. " + GOI_Y


# ---------- Chế độ AI ----------
def _goi_groq(khoa, tin_nhan):
    for model in MO_HINH:
        r = httpx.post(GROQ, headers={"authorization": f"Bearer {khoa}"}, timeout=40, json={
            "model": model, "messages": tin_nhan, "tools": CONG_CU, "tool_choice": "auto",
            "temperature": 0.3, "max_tokens": 1200})
        if r.status_code == 429:
            continue
        r.raise_for_status()
        return r.json()["choices"][0]["message"], model
    raise RuntimeError("Groq: các mô hình đang hết hạn mức")


def tra_loi(lich_su, cong_cu):
    """lich_su: [{'role': 'user'|'assistant', 'content': str}]; cong_cu: tên -> hàm. Trả dict cho /api/chat."""
    khoa = os.getenv("GROQ_API_KEY")
    if khoa:
        da_dung = []
        try:
            tn = [{"role": "system", "content": HE_THONG}, *lich_su[-12:]]
            for _ in range(5):  # tối đa 5 vòng mô hình ngôn ngữ <-> công cụ
                msg, model = _goi_groq(khoa, tn)
                tn.append({"role": "assistant", "content": msg.get("content") or "",
                           **({"tool_calls": msg["tool_calls"]} if msg.get("tool_calls") else {})})
                if not msg.get("tool_calls"):
                    return {"answer": msg.get("content") or "", "mode": "ai", "model": model, "tools": da_dung}
                for tc in msg["tool_calls"]:
                    ten = tc["function"]["name"]
                    da_dung.append(ten)
                    try:
                        tham_so = json.loads(tc["function"]["arguments"] or "{}")
                        kq = cong_cu[ten](tham_so) if ten == "dinh_gia_nha" else cong_cu[ten]()
                    except Exception as e:  # noqa: BLE001 — báo lỗi công cụ cho mô hình ngôn ngữ tự xử lý
                        kq = {"loi": str(e)}
                    tn.append({"role": "tool", "tool_call_id": tc["id"], "content": json.dumps(kq, ensure_ascii=False)[:6000]})
        except Exception:  # noqa: BLE001 — lỗi mạng / API: quay về ngoại tuyến
            logger.exception("Trợ lý AI lỗi, chuyển sang ngoại tuyến")
    return {"answer": tra_loi_ngoai_tuyen(lich_su[-1]["content"], cong_cu), "mode": "offline"}
