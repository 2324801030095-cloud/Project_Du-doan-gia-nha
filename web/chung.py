"""Phần dùng chung cho các trang web: nạp artifact, định dạng số, hằng số giao diện."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import joblib
import pandas as pd
import streamlit as st

GOC = Path(__file__).resolve().parents[1]
if str(GOC) not in sys.path:
    sys.path.insert(0, str(GOC))
from thu_vien.ames import TEN_KHU, doc_hpi, he_so_quy_doi, khoang_du_doan, tao_can_nha  # noqa: E402,F401
from thu_vien.du_bao import ten_quy  # noqa: E402,F401

TEAL, TEAL_NHAT, HO_PHACH, XANH_THAN = "#0B6E69", "#9FD3CC", "#C98A16", "#1C2B3A"
HINH = GOC / "results" / "figures"
LENH_TAO_LAI = "`python scripts/chay_toan_bo.py` (chạy lại notebook để tạo artifact)"

from web.dinh_gia import (CAN_MAU, MAC_DINH, TEN_BEP, TEN_DK_BAN, gia_2010, so, tom_tat_can)  # noqa: E402,F401


usd = lambda x: f"{so(x)} USD"  # noqa: E731
k_usd = lambda lo, hi: f"{so(lo / 1000)}k – {so(hi / 1000)}k USD"  # noqa: E731


def thu(ham, *a, **kw):
    """Gọi hàm nạp artifact; trả (kết quả, None) hoặc (None, thông báo lỗi) để phần còn lại vẫn chạy."""
    try:
        return ham(*a, **kw), None
    except Exception as e:  # noqa: BLE001 — artifact thiếu hoặc hỏng chỉ làm tắt mục liên quan
        return None, f"{type(e).__name__}: {e}"


@st.cache_resource(show_spinner="Đang nạp mô hình…")
def nap_mo_hinh():
    return joblib.load(GOC / "models" / "mo_hinh_ames.joblib")


@st.cache_data
def nap_json(ten):
    return json.loads((GOC / "models" / ten).read_text(encoding="utf-8"))


@st.cache_data
def nap_csv(duong_dan, **kw):
    return pd.read_csv(GOC / duong_dan, **kw)


@st.cache_data
def nap_hpi():
    return doc_hpi()


def tai():
    """Mọi artifact web cần; mục nào hỏng thì giá trị là None và lỗi nằm ở loi[tên]."""
    A, loi = SimpleNamespace(), {}
    for ten, ham, args, kw in [
            ("goi", nap_mo_hinh, (), {}), ("kq", nap_json, ("ket_qua.json",), {}),
            ("db", nap_json, ("du_bao_gia_tuong_lai.json",), {}),
            ("du_lieu", nap_csv, ("dataset/processed/ames_da_xu_ly.csv",), {"index_col": 0}),
            ("hpi", nap_hpi, (), {}),
            ("bang_db", nap_csv, ("results/du_bao_kiem_dinh_lui.csv",), {"index_col": 0}),
            ("so_sanh_cap", nap_csv, ("results/so_sanh_cap.csv",), {}),
            ("do_phu", nap_csv, ("results/du_bao_do_phu.csv",), {"index_col": 0}),
            ("ls", nap_csv, ("results/so_sanh_lam_sach.csv",), {"index_col": 0}),
            ("ls_ktc", nap_csv, ("results/so_sanh_lam_sach_ktc.csv",), {"index_col": 0})]:
        v, e = thu(ham, *args, **kw)
        setattr(A, ten, v)
        loi[ten] = e
    A.loi = loi
    A.TEN = A.goi["ten"] if A.goi else "Huber"
    A.quy_2010 = ten_quy(A.db["quy_mat_bang_mo_hinh"]) if A.db else "Q2/2010"
    return A


def hinh_anh(ten, chu_thich):
    p = HINH / ten
    if p.exists():
        st.image(str(p), caption=chu_thich)
    else:
        st.caption(f"Thiếu hình `results/figures/{ten}`. Tạo lại bằng {LENH_TAO_LAI}.")


def loi_muc(ten, loi):
    st.error(f"Không đọc được {ten} ({loi}). Tạo lại bằng {LENH_TAO_LAI}.")
