"""Mã dùng chung cho đề tài: dự đoán giá nhà Ames Housing bằng mô hình hồi quy.

Notebook, ứng dụng web (web/app.py) và kiểm thử (tests/) cùng gọi các hàm ở đây,
nên cách làm sạch dữ liệu, tạo biến và tính chỉ số luôn thống nhất.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, PolynomialFeatures, StandardScaler

GOC = Path(__file__).resolve().parents[1]
DU_LIEU = GOC / "dataset" / "raw" / "AmesHousing.csv"
HPI = GOC / "dataset" / "raw" / "hpi_ames_fhfa.csv"
RS = 42

# NA ở các biến này nghĩa là "không có" (theo mô tả dữ liệu của De Cock), không phải thiếu
COT_KHONG_CO = ["Pool QC", "Misc Feature", "Alley", "Fence", "Fireplace Qu", "Mas Vnr Type",
                "Garage Type", "Garage Finish", "Garage Qual", "Garage Cond",
                "Bsmt Qual", "Bsmt Cond", "Bsmt Exposure", "BsmtFin Type 1", "BsmtFin Type 2"]
COT_BANG_0 = ["Mas Vnr Area", "BsmtFin SF 1", "BsmtFin SF 2", "Bsmt Unf SF", "Total Bsmt SF",
              "Bsmt Full Bath", "Bsmt Half Bath", "Garage Cars", "Garage Area"]
COT_HIEN_NAT = ["Open Porch SF", "Enclosed Porch", "3Ssn Porch", "Screen Porch", "Wood Deck SF"]

# Các biến số quan trọng dùng cho số hạng bậc 2 và tương tác (hồi quy đa thức)
COT_DA_THUC = ["Overall Qual", "Gr Liv Area", "Total SF", "House Age", "Total Bath",
               "Garage Cars", "Lot Area", "Overall Cond"]

# Nhóm biến theo ý nghĩa, dùng cho tầm quan trọng hoán vị theo nhóm
NHOM_BIEN = {
    "Diện tích": ["Gr Liv Area", "1st Flr SF", "2nd Flr SF", "Low Qual Fin SF", "Total Bsmt SF",
                  "BsmtFin SF 1", "BsmtFin SF 2", "Bsmt Unf SF", "Total SF", "TotRms AbvGrd",
                  "Bedroom AbvGr", "Kitchen AbvGr"],
    "Chất lượng, tình trạng": ["Overall Qual", "Overall Cond", "Exter Qual", "Exter Cond", "Kitchen Qual",
                               "Bsmt Qual", "Bsmt Cond", "Heating QC", "Fireplace Qu", "Garage Qual",
                               "Garage Cond", "Functional", "Pool QC"],
    "Tuổi nhà, cải tạo": ["Year Built", "Year Remod/Add", "House Age", "Remod Age", "Garage Yr Blt"],
    "Vị trí, khu đất": ["Neighborhood", "MS Zoning", "Condition 1", "Condition 2", "Lot Area",
                        "Lot Frontage", "Lot Shape", "Land Contour", "Lot Config", "Land Slope",
                        "Street", "Alley", "Utilities"],
    "Tiện ích (bếp, tắm, gara, lò sưởi…)": ["Full Bath", "Half Bath", "Bsmt Full Bath", "Bsmt Half Bath",
                                            "Total Bath", "Garage Cars", "Garage Area", "Garage Type",
                                            "Garage Finish", "Fireplaces", "Central Air", "Heating",
                                            "Electrical", "Pool Area", "Misc Feature", "Misc Val", "Fence",
                                            "Paved Drive", "Total Porch SF"] + COT_HIEN_NAT,
    "Kiểu nhà, kết cấu": ["MS SubClass", "Bldg Type", "House Style", "Roof Style", "Roof Matl",
                          "Exterior 1st", "Exterior 2nd", "Mas Vnr Type", "Mas Vnr Area", "Foundation",
                          "Bsmt Exposure", "BsmtFin Type 1", "BsmtFin Type 2"],
    "Giao dịch (thời điểm, điều kiện bán)": ["Mo Sold", "Yr Sold", "Sale Type", "Sale Condition"],
}


TEN_KHU = {
    "Blmngtn": "Bloomington Heights", "Blueste": "Bluestem", "BrDale": "Briardale", "BrkSide": "Brookside",
    "ClearCr": "Clear Creek", "CollgCr": "College Creek", "Crawfor": "Crawford", "Edwards": "Edwards",
    "Gilbert": "Gilbert", "Greens": "Greens", "GrnHill": "Green Hills", "IDOTRR": "Iowa DOT and Rail Road",
    "Landmrk": "Landmark", "MeadowV": "Meadow Village", "Mitchel": "Mitchell", "NAmes": "North Ames",
    "NoRidge": "Northridge", "NPkVill": "Northpark Villa", "NridgHt": "Northridge Heights",
    "NWAmes": "Northwest Ames", "OldTown": "Old Town", "SWISU": "South & West of Iowa State University",
    "Sawyer": "Sawyer", "SawyerW": "Sawyer West", "Somerst": "Somerset", "StoneBr": "Stone Brook",
    "Timber": "Timberland", "Veenker": "Veenker",
}


def doc_du_lieu(duong_dan=DU_LIEU):
    """Đọc bộ Ames Housing gốc (2.930 giao dịch, 82 cột)."""
    return pd.read_csv(duong_dan, index_col=0)


def them_bien(df):
    """Điền NA có nghĩa và tạo biến tổng hợp. Chỉ dùng thông tin của chính từng căn nên không rò rỉ."""
    df = df.copy()
    df["MS SubClass"] = df["MS SubClass"].astype(str)
    df[COT_KHONG_CO] = df[COT_KHONG_CO].fillna("None")
    df[COT_BANG_0] = df[COT_BANG_0].fillna(0)
    df["Garage Yr Blt"] = df["Garage Yr Blt"].fillna(df["Year Built"])
    df["Total SF"] = df["Total Bsmt SF"] + df["1st Flr SF"] + df["2nd Flr SF"]
    df["Total Bath"] = (df["Full Bath"] + 0.5 * df["Half Bath"]
                        + df["Bsmt Full Bath"] + 0.5 * df["Bsmt Half Bath"])
    df["House Age"] = (df["Yr Sold"] - df["Year Built"]).clip(lower=0)
    df["Remod Age"] = (df["Yr Sold"] - df["Year Remod/Add"]).clip(lower=0)
    df["Total Porch SF"] = df[COT_HIEN_NAT].sum(axis=1)
    return df


def lam_sach(df, nguong_dien_tich=4000, chi_ban_binh_thuong=False):
    """Loại ngoại lai theo khuyến nghị của De Cock (2011): nhà có diện tích ở > 4.000 sqft."""
    if nguong_dien_tich is not None:
        df = df[df["Gr Liv Area"] <= nguong_dien_tich]
    if chi_ban_binh_thuong:
        df = df[df["Sale Condition"] == "Normal"]
    return them_bien(df.drop(columns=["Order", "PID"]))


def chia_train_test(df, test_size=0.2, seed=RS):
    """Tách 20% làm tập test, phân tầng theo 5 nhóm giá để hai tập có phân phối giá giống nhau."""
    y = np.log(df["SalePrice"])
    X = df.drop(columns=["SalePrice"])
    return train_test_split(X, y, test_size=test_size, random_state=seed,
                            stratify=pd.qcut(y, 5, labels=False))


def tao_tien_xu_ly(X_train, da_thuc=False):
    """Tiền xử lý: biến số lệch -> log1p, chuẩn hóa; biến phân loại -> one-hot (nhóm hiếm gộp lại).

    Độ lệch được đo trên tập train truyền vào, không nhìn tập test.
    """
    cot_so = X_train.select_dtypes(include="number").columns.tolist()
    cot_chu = [c for c in X_train.columns if c not in cot_so]
    lech = X_train[cot_so].skew().abs()
    cot_lech = [c for c in lech[lech > 0.75].index if X_train[c].min() >= 0]
    cot_so_khac = [c for c in cot_so if c not in cot_lech]

    so_log = Pipeline([("dien", SimpleImputer(strategy="median")),
                       ("log1p", FunctionTransformer(np.log1p, feature_names_out="one-to-one")),
                       ("chuan_hoa", StandardScaler())])
    so = Pipeline([("dien", SimpleImputer(strategy="median")), ("chuan_hoa", StandardScaler())])
    chu = Pipeline([("dien", SimpleImputer(strategy="most_frequent")),
                    ("onehot", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=10,
                                             sparse_output=False))])
    phan = [("so_log", so_log, cot_lech), ("so", so, cot_so_khac), ("chu", chu, cot_chu)]
    if da_thuc:
        bac2 = Pipeline([("dien", SimpleImputer(strategy="median")), ("chuan_hoa", StandardScaler()),
                         ("bac2", PolynomialFeatures(2, include_bias=False)),
                         ("chuan_hoa_2", StandardScaler())])
        phan.append(("bac2", bac2, COT_DA_THUC))
    return ColumnTransformer(phan, verbose_feature_names_out=False)


class BaselineGiaKhuVuc(BaseEstimator, RegressorMixin):
    """Mốc so sánh đơn giản: giá = đơn giá/sqft trung vị của khu (Neighborhood) × diện tích ở.

    Học trên log(giá); khu có ít hơn `toi_thieu` căn dùng đơn giá trung vị toàn bộ tập train.
    """

    def __init__(self, toi_thieu=5):
        self.toi_thieu = toi_thieu

    def fit(self, X, y):
        don_gia = np.exp(np.asarray(y)) / X["Gr Liv Area"].to_numpy()
        bang = pd.DataFrame({"khu": X["Neighborhood"].to_numpy(), "dg": don_gia})
        g = bang.groupby("khu")["dg"].agg(["median", "size"])
        self.don_gia_khu_ = g.loc[g["size"] >= self.toi_thieu, "median"].to_dict()
        self.don_gia_chung_ = float(np.median(don_gia))
        return self

    def predict(self, X):
        dg = X["Neighborhood"].map(self.don_gia_khu_).fillna(self.don_gia_chung_).to_numpy()
        return np.log(dg * X["Gr Liv Area"].to_numpy())


def chi_so(y_log, p_log):
    """Bộ chỉ số trên một tập: RMSE trên log(giá) (chỉ số chính) và các chỉ số đổi ra USD."""
    y_log, p_log = np.asarray(y_log), np.asarray(p_log)
    y, p = np.exp(y_log), np.exp(p_log)
    ape = np.abs(p - y) / y
    return {
        "RMSE log": float(np.sqrt(np.mean((y_log - p_log) ** 2))),
        "R² (log)": float(1 - np.sum((y_log - p_log) ** 2) / np.sum((y_log - y_log.mean()) ** 2)),
        "MAE (USD)": float(np.mean(np.abs(p - y))),
        "RMSE (USD)": float(np.sqrt(np.mean((p - y) ** 2))),
        "MAPE (%)": float(100 * ape.mean()),
        "MdAPE (%)": float(100 * np.median(ape)),
        "Trong ±10% (%)": float(100 * np.mean(ape <= 0.10)),
        "Trong ±20% (%)": float(100 * np.mean(ape <= 0.20)),
    }


def ktc_bootstrap(y_log, p_log, B=2000, seed=RS, p_moc=None):
    """KTC 95% bootstrap (lấy mẫu lại các căn) cho từng chỉ số.

    Có p_moc: trả KTC cho chênh lệch (mô hình − mốc) tính trên CÙNG các căn được lấy mẫu (so sánh cặp).
    """
    y_log, p_log = np.asarray(y_log), np.asarray(p_log)
    rng = np.random.default_rng(seed)
    mau = []
    for _ in range(B):
        i = rng.integers(0, len(y_log), len(y_log))
        a = chi_so(y_log[i], p_log[i])
        if p_moc is not None:
            b = chi_so(y_log[i], np.asarray(p_moc)[i])
            a = {k: a[k] - b[k] for k in a}
        mau.append(a)
    mau = pd.DataFrame(mau)
    return pd.DataFrame({"KTC 95% dưới": mau.quantile(0.025), "KTC 95% trên": mau.quantile(0.975)})


def khoang_du_doan(p_log, q_duoi, q_tren):
    """Khoảng dự đoán (USD) từ phân vị phần dư ngoài-fold trên log(giá)."""
    p_log = np.asarray(p_log)
    return np.exp(p_log + q_duoi), np.exp(p_log + q_tren)


def hoan_vi_theo_nhom(mo_hinh, X, y_log, so_lan=20, seed=RS):
    """Tầm quan trọng hoán vị theo nhóm biến: xáo trộn đồng thời mọi cột của một nhóm,
    đo RMSE log tăng thêm bao nhiêu so với khi giữ nguyên."""
    rng = np.random.default_rng(seed)
    goc = chi_so(y_log, mo_hinh.predict(X))["RMSE log"]
    kq = {}
    for nhom, cot in NHOM_BIEN.items():
        cot = [c for c in cot if c in X.columns]
        tang = []
        for _ in range(so_lan):
            Xh = X.copy()
            Xh[cot] = X[cot].to_numpy()[rng.permutation(len(X))]
            tang.append(chi_so(y_log, mo_hinh.predict(Xh))["RMSE log"] - goc)
        kq[nhom] = (np.mean(tang), np.std(tang), len(cot))
    return pd.DataFrame(kq, index=["RMSE log tăng thêm", "Độ lệch chuẩn", "Số biến"]).T.sort_values(
        "RMSE log tăng thêm", ascending=False)


def can_nha_mau(X_train):
    """Căn nhà "điển hình" của tập train: trung vị với biến số, giá trị phổ biến nhất với biến chữ."""
    mau = {}
    for c in X_train.columns:
        s = X_train[c]
        mau[c] = float(s.median()) if pd.api.types.is_numeric_dtype(s) else s.mode().iloc[0]
    return mau


def tao_can_nha(mau, khu="NAmes", dien_tich_o=1500, hai_tang=False, chat_luong=6, tinh_trang=5,
                nam_xay=1975, nam_cai_tao=None, dien_tich_ham=1000, cho_gara=2, phong_tam=2,
                phong_tam_nho=0, dien_tich_dat=9500, bep="TA", lo_suoi=0, dieu_hoa=True,
                nam_ban=2010, thang_ban=6, dieu_kien_ban="Normal"):
    """Tạo một dòng dữ liệu đầy đủ 80 cột từ vài thông số người dùng nhập.

    Các cột không hỏi lấy theo căn nhà điển hình `mau`; các cột phụ thuộc nhau
    (tầng 1/tầng 2, phần hầm đã hoàn thiện, diện tích gara, năm gara) được tính cho nhất quán.
    """
    d = dict(mau)
    tang2 = round(dien_tich_o * 0.45) if hai_tang else 0
    ham_hoan_thien = min(mau["BsmtFin SF 1"], dien_tich_ham)
    nam_cai_tao = max(nam_cai_tao or nam_xay, nam_xay)
    d.update({
        "Neighborhood": khu, "Gr Liv Area": dien_tich_o, "1st Flr SF": dien_tich_o - tang2,
        "2nd Flr SF": tang2, "Low Qual Fin SF": 0, "House Style": "2Story" if hai_tang else "1Story",
        "MS SubClass": "60" if hai_tang else "20",
        "Overall Qual": chat_luong, "Overall Cond": tinh_trang,
        "Year Built": nam_xay, "Year Remod/Add": nam_cai_tao, "Garage Yr Blt": nam_xay,
        "Total Bsmt SF": dien_tich_ham, "BsmtFin SF 1": ham_hoan_thien, "BsmtFin SF 2": 0,
        "Bsmt Unf SF": dien_tich_ham - ham_hoan_thien,
        "Bsmt Qual": "TA" if dien_tich_ham > 0 else "None", "Bsmt Cond": "TA" if dien_tich_ham > 0 else "None",
        "Garage Cars": cho_gara, "Garage Area": 260 * cho_gara,
        "Garage Type": "Attchd" if cho_gara > 0 else "None",
        "Full Bath": phong_tam, "Half Bath": phong_tam_nho, "Lot Area": dien_tich_dat,
        "Kitchen Qual": bep, "Fireplaces": lo_suoi, "Fireplace Qu": "Gd" if lo_suoi > 0 else "None",
        "Central Air": "Y" if dieu_hoa else "N",
        "Yr Sold": nam_ban, "Mo Sold": thang_ban, "Sale Condition": dieu_kien_ban,
    })
    if cho_gara == 0:
        d.update({"Garage Finish": "None", "Garage Qual": "None", "Garage Cond": "None"})
    # Các biến tổng hợp tính lại từ giá trị vừa nhập, đúng công thức của them_bien
    d["Total SF"] = d["Total Bsmt SF"] + d["1st Flr SF"] + d["2nd Flr SF"]
    d["Total Bath"] = d["Full Bath"] + 0.5 * d["Half Bath"] + d["Bsmt Full Bath"] + 0.5 * d["Bsmt Half Bath"]
    d["House Age"] = max(nam_ban - nam_xay, 0)
    d["Remod Age"] = max(nam_ban - nam_cai_tao, 0)
    d["Total Porch SF"] = sum(d[c] for c in COT_HIEN_NAT)
    return pd.DataFrame([d])


# Giới hạn và lựa chọn của form web (khớp web/api.py và web/trang/dinh_gia.py)
GIOI_HAN_FORM = {"dien_tich_o": (400, 4000), "dien_tich_ham": (0, 3000), "cho_gara": (0, 4), "phong_tam": (0, 4),
                 "phong_tam_nho": (0, 2), "dien_tich_dat": (1300, 60000), "lo_suoi": (0, 3)}
BEP_FORM = ("Ex", "Gd", "TA", "Fa")
DK_BAN_FORM = ("Normal", "Abnorml", "Partial", "Family")


def nhap_duoc_tren_form(X, khu_hop_le):
    """Căn nào nhập được trên form: bếp, điều kiện bán và khu phải có trong danh sách chọn."""
    return (X["Kitchen Qual"].isin(BEP_FORM) & X["Sale Condition"].isin(DK_BAN_FORM)
            & X["Neighborhood"].isin(list(khu_hop_le)))


def dau_vao_form(r):
    """16 trường form web lấy từ một giao dịch thật; số ngoài giới hạn form được cắt về giới hạn như người dùng nhập."""
    cat = lambda khoa, v: int(np.clip(v, *GIOI_HAN_FORM[khoa]))  # noqa: E731
    return dict(khu=r["Neighborhood"], dien_tich_o=cat("dien_tich_o", r["Gr Liv Area"]),
                hai_tang=bool(r["2nd Flr SF"] > 0), chat_luong=int(r["Overall Qual"]),
                tinh_trang=int(r["Overall Cond"]), nam_xay=int(r["Year Built"]),
                nam_cai_tao=int(max(r["Year Remod/Add"], r["Year Built"])),
                dien_tich_ham=cat("dien_tich_ham", r["Total Bsmt SF"]), cho_gara=cat("cho_gara", r["Garage Cars"]),
                phong_tam=cat("phong_tam", r["Full Bath"]), phong_tam_nho=cat("phong_tam_nho", r["Half Bath"]),
                dien_tich_dat=cat("dien_tich_dat", r["Lot Area"]), bep=r["Kitchen Qual"],
                lo_suoi=cat("lo_suoi", r["Fireplaces"]), dieu_hoa=r["Central Air"] == "Y",
                dieu_kien_ban=r["Sale Condition"])


def du_doan_qua_form(mo_hinh, mau, X, ngay_ban_that=False):
    """Dự đoán log(giá) theo đúng luồng web: chỉ 16 trường form, phần còn lại lấy từ căn mẫu.

    Mặc định ngày bán cố định 6/2010 như API; ngay_ban_that=True dùng năm/tháng bán thật của giao dịch.
    """
    dong = [tao_can_nha(mau, **dau_vao_form(r),
                        **({"nam_ban": int(r["Yr Sold"]), "thang_ban": int(r["Mo Sold"])} if ngay_ban_that else {}))
            for _, r in X.iterrows()]
    return mo_hinh.predict(pd.concat(dong, ignore_index=True))


def doc_hpi(duong_dan=HPI):
    """Chỉ số giá nhà FHFA của vùng đô thị Ames theo quý (1995Q1 = 100)."""
    h = pd.read_csv(duong_dan, comment="#", parse_dates=["DATE"])
    return h.set_index("DATE")["HPI"]


def he_so_quy_doi(nam_ban, thang_ban, hpi=None):
    """Hệ số nhân để quy giá bán ở (năm, tháng) về mặt bằng quý mới nhất của chỉ số FHFA."""
    hpi = doc_hpi() if hpi is None else hpi
    quy = pd.Timestamp(year=int(nam_ban), month=3 * ((int(thang_ban) - 1) // 3) + 1, day=1)
    return float(hpi.iloc[-1] / hpi.loc[quy]), hpi.index[-1]
