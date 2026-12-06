"""Dự báo chỉ số giá nhà FHFA vùng Ames và quy giá dự đoán của mô hình (mặt bằng 2010) về các quý tương lai.

Mọi mô hình dự báo đều là hồi quy trên log(chỉ số); chọn mô hình và dựng khoảng dự báo bằng kiểm định lùi
(rolling origin): đứng ở từng quý quá khứ, chỉ dùng dữ liệu tới quý đó, dự báo h quý tới rồi so với giá trị thật.
"""
import numpy as np
import pandas as pd

H_TOI_DA = 20  # dự báo tối đa 20 quý = 5 năm


def _hoi_quy(X, y):
    return np.linalg.lstsq(X, y, rcond=None)[0]


def truot_dai_han(l, h):
    """Bước ngẫu nhiên có trượt: giá trị cuối + h × mức tăng trung bình mỗi quý trên toàn bộ lịch sử."""
    return l[-1] + np.arange(1, h + 1) * np.diff(l).mean()


def truot_10_nam(l, h):
    """Như trên nhưng mức tăng trung bình chỉ tính trên 40 quý gần nhất."""
    return l[-1] + np.arange(1, h + 1) * np.diff(l[-41:]).mean()


def xu_huong_10_nam(l, h):
    """Hồi quy tuyến tính log(chỉ số) = a + b·t trên 40 quý gần nhất, kéo dài đường thẳng."""
    t = np.arange(40)
    a, b = _hoi_quy(np.column_stack([np.ones(40), t]), l[-40:])
    return a + b * (40 + np.arange(h))


def tu_hoi_quy_4(l, h, p=4):
    """Tự hồi quy AR(4) trên mức tăng theo quý: g_t = c + Σ φ_k g_(t−k); dự báo đệ quy rồi cộng dồn.
    4 độ trễ để bắt được mùa vụ (chuỗi FHFA chưa khử mùa vụ)."""
    g = np.diff(l)
    X = np.column_stack([np.ones(len(g) - p)] + [g[p - k:len(g) - k] for k in range(1, p + 1)])
    he_so = _hoi_quy(X, g[p:])
    lich_su, du = list(g[-p:]), []
    for _ in range(h):
        gt = he_so[0] + sum(he_so[k] * lich_su[-k] for k in range(1, p + 1))
        du.append(gt)
        lich_su.append(gt)
    return l[-1] + np.cumsum(du)


MO_HINH = {
    "Trượt dài hạn (tăng TB toàn lịch sử)": truot_dai_han,
    "Trượt 10 năm (tăng TB 40 quý gần nhất)": truot_10_nam,
    "Xu hướng tuyến tính 10 năm": xu_huong_10_nam,
    "Tự hồi quy AR(4) trên mức tăng": tu_hoi_quy_4,
}


def kiem_dinh_lui(log_hpi, H=H_TOI_DA, tu_quy="1996-01-01"):
    """Sai số (thật − dự báo, trên log) của mọi mô hình, mọi gốc dự báo từ `tu_quy`, mọi tầm 1..H quý.

    Gốc t chỉ dùng log_hpi[: t+1]; cần ít nhất 41 quý lịch sử cho các mô hình 10 năm.
    """
    l, ngay = log_hpi.to_numpy(), log_hpi.index
    dong = []
    for t in range(max(44, ngay.searchsorted(pd.Timestamp(tu_quy))), len(l) - 1):
        hh = min(H, len(l) - 1 - t)
        for ten, f in MO_HINH.items():
            du = f(l[: t + 1], hh)
            for h in range(1, hh + 1):
                dong.append((ten, ngay[t], h, l[t + h] - du[h - 1]))
    return pd.DataFrame(dong, columns=["mo_hinh", "goc", "h", "sai_so"])


def khoang_ket_hop(du_can, sai_so_chi_so, q=(0.10, 0.90)):
    """Phân vị của tổng hai nguồn sai số trên log: sai số định giá từng căn + sai số dự báo chỉ số ở tầm h.

    Lấy mọi cặp (tích chập thực nghiệm), không giả định phân phối chuẩn; coi hai nguồn độc lập.
    """
    tong = np.add.outer(np.asarray(du_can), np.asarray(sai_so_chi_so)).ravel()
    return tuple(float(v) for v in np.quantile(tong, q))


def quy_ke_tiep(ngay, h):
    """Ngày đầu quý cách `ngay` h quý."""
    return pd.Timestamp(ngay) + pd.DateOffset(months=3 * h)


def ten_quy(ngay):
    ngay = pd.Timestamp(ngay)
    return f"Q{ngay.quarter}/{ngay.year}"
