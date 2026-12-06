"""Giá trị đầu vào và hàm định giá dùng chung giữa các giao diện."""
import numpy as np

from thu_vien.ames import TEN_KHU, tao_can_nha

# Giá trị mặc định của form = mặc định của tao_can_nha (căn điển hình North Ames)
MAC_DINH = dict(khu="NAmes", dien_tich_o=1500, hai_tang=False, chat_luong=6, tinh_trang=5, nam_xay=1975,
                nam_cai_tao=1975, dien_tich_ham=1000, cho_gara=2, phong_tam=2, phong_tam_nho=0,
                dien_tich_dat=9500, bep="TA", lo_suoi=0, dieu_hoa=True, dieu_kien_ban="Normal")
# Ba căn giả định ở Bước 13 của notebook (trường không ghi lấy mặc định; năm cải tạo = năm xây nếu không ghi)
CAN_MAU = {
    "Nhà nhỏ, cũ – Old Town": dict(khu="OldTown", dien_tich_o=1000, chat_luong=5, tinh_trang=6, nam_xay=1930,
                                   nam_cai_tao=1990, dien_tich_ham=700, cho_gara=1, phong_tam=1, dien_tich_dat=7000),
    "Nhà trung bình – North Ames": dict(khu="NAmes", dien_tich_o=1400, chat_luong=6, nam_xay=1965, nam_cai_tao=1965,
                                        dien_tich_ham=1100, cho_gara=2, phong_tam=1, phong_tam_nho=1),
    "Nhà lớn, mới – Northridge Heights": dict(khu="NridgHt", dien_tich_o=2400, hai_tang=True, chat_luong=9,
                                              nam_xay=2007, nam_cai_tao=2007, dien_tich_ham=1500, cho_gara=3,
                                              phong_tam=3, phong_tam_nho=1, dien_tich_dat=12000, bep="Ex", lo_suoi=1),
}
TEN_BEP = {"Ex": "Xuất sắc", "Gd": "Tốt", "TA": "Trung bình", "Fa": "Kém"}
TEN_DK_BAN = {"Normal": "Bình thường", "Abnorml": "Bất thường (tịch biên, bán gấp)",
              "Partial": "Nhà mới chưa hoàn thiện", "Family": "Bán giữa người thân"}


def so(x, le=0):
    """Số kiểu Việt Nam: 347.991 và 7,2."""
    return f"{x:,.{le}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def gia_2010(goi, tt):
    return float(np.exp(goi["mo_hinh"].predict(tao_can_nha(goi["mau"], **tt))[0]))


def tom_tat_can(tt):
    """Một dòng mô tả căn đã gửi, để phân biệt với dữ liệu đang sửa trong form."""
    hai = "2 tầng" if tt["hai_tang"] else "1 tầng"
    ham = f"hầm {so(tt['dien_tich_ham'])} sqft" if tt["dien_tich_ham"] else "không hầm"
    gara = f"gara {tt['cho_gara']} chỗ" if tt["cho_gara"] else "không gara"
    cai_tao = f", cải tạo {tt['nam_cai_tao']}" if tt["nam_cai_tao"] > tt["nam_xay"] else ""
    return (f"{TEN_KHU.get(tt['khu'], tt['khu'])} · {so(tt['dien_tich_o'])} sqft · {hai} · "
            f"chất lượng {tt['chat_luong']}/10 · tình trạng {tt['tinh_trang']}/9 · xây {tt['nam_xay']}{cai_tao} · "
            f"{ham} · lô {so(tt['dien_tich_dat'])} sqft · {gara} · {tt['phong_tam']} tắm đầy đủ + "
            f"{tt['phong_tam_nho']} tắm nửa · bếp {TEN_BEP[tt['bep']].lower()} · {tt['lo_suoi']} lò sưởi · "
            f"{'có' if tt['dieu_hoa'] else 'không'} điều hòa · bán {TEN_DK_BAN[tt['dieu_kien_ban']].lower()}")
