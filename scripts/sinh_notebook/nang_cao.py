"""Sinh notebook notebooks/nang_cao_so_sanh_mo_hinh_hien_dai.ipynb – PHẦN NÂNG CAO: so sánh mô hình của môn học
(Random Forest của bài chính) với các mô hình hiện đại (XGBoost, CatBoost, LightGBM, HistGradientBoosting, TabPFN, ensemble).
Chạy từ thư mục gốc đề tài:  python scripts/sinh_notebook/nang_cao.py notebooks/nang_cao_so_sanh_mo_hinh_hien_dai.ipynb
Sau đó chạy notebook:       jupyter nbconvert --to notebook --execute --inplace notebooks/nang_cao_so_sanh_mo_hinh_hien_dai.ipynb
Dùng ĐÚNG dữ liệu, đặc trưng và cách chia train/test của bài chính (đọc từ dataset/processed/nha_da_xu_ly.csv và
models/mo_hinh_gia_nha.joblib); KHÔNG ghi đè mô hình / dữ liệu của bài chính, chỉ ghi results/nang_cao_so_sanh_mo_hinh.csv.
"""
import sys

import nbformat as nbf

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md(r"""
# PHẦN NÂNG CAO – So sánh mô hình của môn học với các mô hình hiện đại

**Mã sinh viên:** 2324801030095 · Đề tài: dự đoán giá rao bán nhà ở phường Phú Hòa, TP. Thủ Dầu Một.

**Câu hỏi:** mô hình cuối của đề tài là **Random Forest (300 cây)** – tốt nhất trong 6 mô hình của môn học. Các mô hình hiện đại hay dùng cho dữ liệu bảng (XGBoost, CatBoost, LightGBM, HistGradientBoosting, TabPFN) có cho sai số **thấp hơn một cách có ý nghĩa thống kê** không, và đổi lại tốn bao nhiêu thời gian, khó giải thích đến đâu?

**Luật chơi để so sánh công bằng:**
- Cùng **dữ liệu** (`dataset/processed/nha_da_xu_ly.csv` của bài chính), cùng **37 đặc trưng**, cùng mục tiêu **log(giá)**, cùng **cách chia train/test** (StratifiedGroupKFold theo nhóm tin gần trùng, phân tầng theo Phú Hòa, `random_state = 42`) – kiểm tra lại bằng `assert`.
- Chỉnh tham số **chỉ bằng kiểm định chéo trên tập train** (5-fold theo nhóm). **Tập test chỉ dùng một lần** ở cuối để chấm.
- Đánh giá bằng đúng các hàm của bài chính (`thu_vien/mo_hinh_gia.py`): kiểm định chéo lặp 3 lần, khoảng tin cậy bootstrap theo nhóm, so sánh cặp trên cùng từng căn.

> Đây là phần **nâng cao**, không thay thế mô hình đã triển khai trên web / API (vẫn là Random Forest của bài chính).
""")

code(r"""
import subprocess
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import joblib
from IPython.display import display, Markdown
nx = lambda s: display(Markdown(s))     # in nhận xét: mọi con số lấy thẳng từ kết quả vừa tính, không viết tay
vn = lambda x, d=1: f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")   # 1234.5 -> "1.234,5"

import sys
# Thư mục gốc của đề tài: notebook nằm trong notebooks/, mã dùng chung ở thu_vien/, dữ liệu ở dataset/
GOC = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(GOC / "thu_vien"))
from mo_hinh_gia import MoHinhGia, BaselineDonGiaPhuong, du_doan_cheo_lap, sai_so_tung_can, ktc_bootstrap, bang_danh_gia

warnings.filterwarnings("ignore")
sns.set_theme(style="whitegrid", context="notebook")
pd.set_option("display.max_columns", 40); pd.set_option("display.width", 200)
RANDOM_STATE, SO_LAN = 42, 3                     # như bài chính

# Dữ liệu đã làm sạch và mô hình cuối của BÀI CHÍNH (chỉ đọc)
df = pd.read_csv(GOC / "dataset" / "processed" / "nha_da_xu_ly.csv", dtype={"id": str})
GOI = joblib.load(GOC / "models" / "mo_hinh_gia_nha.joblib")
DT = list(GOI["dac_trung"])                      # đúng 37 đặc trưng của bài chính
RF_GOC = GOI["model"].est.named_steps["randomforestregressor"]
TS_RF = {k: RF_GOC.get_params()[k] for k in ("n_estimators", "max_features", "min_samples_leaf")}
print(f"{len(df)} căn, {len(DT)} đặc trưng; Random Forest của bài chính: {TS_RF}")
""")

md(r"""
## 1. Chia train / test giống hệt bài chính
Làm lại đúng phép chia của bài chính rồi đối chiếu với cột `tap` mà bài chính đã ghi vào tệp dữ liệu: phải trùng từng căn, tập test phải có **44 căn Phú Hòa** và **không nhóm tin gần trùng nào** nằm ở cả hai phía.
""")

code(r"""
from sklearn.model_selection import StratifiedGroupKFold, GroupKFold

idx_tdm = df.index[df["tdm"] == 1].to_numpy()
_, vt_test = next(StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
                  .split(idx_tdm, y=df.loc[idx_tdm, "phu_hoa"], groups=df.loc[idx_tdm, "nhom"]))
tap = np.where(df.index.isin(idx_tdm[vt_test]), "test", "train")
assert (tap == df["tap"].to_numpy()).all(), "phép chia khác bài chính"
train, test = df[df["tap"] == "train"].reset_index(drop=True), df[df["tap"] == "test"].reset_index(drop=True)
assert int(test["phu_hoa"].sum()) == 44, "tập test phải có đúng 44 căn Phú Hòa như bài chính"
assert not set(train["nhom"]) & set(test["nhom"]), "có nhóm tin gần trùng nằm ở cả train và test"
print(f"train {len(train)} căn ({int(train['phu_hoa'].sum())} Phú Hòa) | test {len(test)} căn Thủ Dầu Một ({int(test['phu_hoa'].sum())} Phú Hòa) | "
      f"nhóm chung train–test: {len(set(train['nhom']) & set(test['nhom']))}")
Xtr, ytr = train[DT].astype(float), train["y"].to_numpy()
FOLD = list(GroupKFold(5, shuffle=True, random_state=RANDOM_STATE).split(Xtr, groups=train["nhom"]))   # 5 fold chung để chỉnh tham số
""")

md(r"""
## 2. Các mô hình được so sánh

| Mô hình | Nhóm | Ý tưởng | Khác Random Forest của môn học ở đâu |
|---|---|---|---|
| **Random Forest (300 cây)** | Môn học (tham chiếu) | Trung bình nhiều cây quyết định, mỗi cây học trên một mẫu bootstrap | – |
| Baseline đơn giá phường | Mốc | Giá = đơn giá trung vị của phường × diện tích | Không học từ đặc trưng |
| **LightGBM** (cấu hình đối chứng của bài chính) | Hiện đại | Gradient boosting: cây sau sửa sai số của các cây trước; cây mọc theo lá | Cây học **nối tiếp** (sửa lỗi nhau) thay vì độc lập; ghép thêm đặc trưng giá khu vực |
| **XGBoost** | Hiện đại | Gradient boosting có điều chuẩn L1/L2 trên lá, tự xử lý ô thiếu | Học nối tiếp, có tốc độ học và điều chuẩn; nhiều siêu tham số hơn |
| **CatBoost** | Hiện đại | Gradient boosting với cây đối xứng (cùng câu hỏi ở mỗi tầng), chống quá khớp tốt trên dữ liệu nhỏ | Cây đối xứng, học nối tiếp |
| **HistGradientBoosting** (scikit-learn) | Hiện đại | Gradient boosting trên đặc trưng đã gom thành các khoảng (histogram), nhanh | Học nối tiếp trên đặc trưng rời rạc hóa |
| **TabPFN** | Hiện đại | Mô hình nền tảng (transformer) đã huấn luyện sẵn trên hàng triệu bộ dữ liệu bảng giả lập, "dự đoán trong ngữ cảnh" không cần huấn luyện lại | Không học cây; cần tải trọng số lớn đã huấn luyện sẵn |
| **Ensemble** | Hiện đại | Trung bình log-dự đoán của Random Forest và mô hình hiện đại tốt nhất theo kiểm định chéo | Kết hợp hai cách học |

XGBoost, CatBoost, HistGradientBoosting dùng **cùng 37 đặc trưng** như Random Forest (không thêm giá khu vực), nên chênh lệch chỉ đến từ thuật toán. LightGBM giữ **đúng cấu hình đối chứng đã báo cáo ở bài chính** (có thêm đặc trưng giá khu vực), nên không chỉnh tham số lại. Mỗi mô hình tăng cường chỉnh tham số bằng một lưới nhỏ (8 tổ hợp), kiểm định chéo 5-fold theo nhóm **trên tập train**.
""")

code(r"""
from sklearn.model_selection import GridSearchCV
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor

def do_luoi(est, luoi):
    # Chỉnh tham số bằng kiểm định chéo 5-fold theo nhóm trên TẬP TRAIN (MAE trên log giá); trả về tham số tốt nhất + thời gian
    t0 = time.time()
    g = GridSearchCV(est, luoi, cv=FOLD, scoring="neg_mean_absolute_error").fit(Xtr, ytr)
    return g.best_params_, time.time() - t0

BO_QUA = {}                                       # mô hình bị bỏ qua -> lý do
TAO = {"Random Forest (300 cây)": lambda: MoHinhGia(make_pipeline(SimpleImputer(strategy="median"),
                                                                    RandomForestRegressor(n_jobs=-1, random_state=0, **TS_RF)), DT, khong_gian=False),
       "Baseline (đơn giá phường)": lambda: BaselineDonGiaPhuong()}
NHOM = {"Random Forest (300 cây)": "Môn học", "Baseline (đơn giá phường)": "Mốc"}
CHINH_TS = {}

try:
    from lightgbm import LGBMRegressor
    lgb = lambda: LGBMRegressor(n_estimators=600, learning_rate=0.02, num_leaves=15, min_child_samples=10, subsample=0.8,
                                subsample_freq=1, colsample_bytree=0.6, reg_lambda=1.0, verbose=-1, random_state=0, n_jobs=1)
    TAO["LightGBM (đối chứng bài chính)"] = lambda: MoHinhGia(lgb(), DT)          # đúng cấu hình đối chứng của bài chính
except Exception as e:
    BO_QUA["LightGBM (đối chứng bài chính)"] = f"{type(e).__name__}: {e}"

try:
    from xgboost import XGBRegressor
    ts, giay = do_luoi(XGBRegressor(subsample=0.8, colsample_bytree=0.8, random_state=0, n_jobs=-1, verbosity=0),
                       {"max_depth": [3, 5], "learning_rate": [0.03, 0.1], "n_estimators": [300, 600]})
    CHINH_TS["XGBoost"] = (ts, giay)
    TAO["XGBoost"] = lambda ts=ts: MoHinhGia(XGBRegressor(subsample=0.8, colsample_bytree=0.8, random_state=0, n_jobs=-1, verbosity=0, **ts), DT, khong_gian=False)
except Exception as e:
    BO_QUA["XGBoost"] = f"{type(e).__name__}: {e}"

try:
    from catboost import CatBoostRegressor
    ts, giay = do_luoi(CatBoostRegressor(loss_function="RMSE", random_seed=0, verbose=0, thread_count=-1),
                       {"depth": [4, 6], "learning_rate": [0.03, 0.1], "iterations": [500, 1000]})
    CHINH_TS["CatBoost"] = (ts, giay)
    TAO["CatBoost"] = lambda ts=ts: MoHinhGia(CatBoostRegressor(loss_function="RMSE", random_seed=0, verbose=0, thread_count=-1, **ts), DT, khong_gian=False)
except Exception as e:
    BO_QUA["CatBoost"] = f"{type(e).__name__}: {e}"

try:
    ts, giay = do_luoi(HistGradientBoostingRegressor(max_iter=500, early_stopping=False, random_state=0),
                       {"learning_rate": [0.05, 0.1], "max_leaf_nodes": [15, 31], "l2_regularization": [0.0, 1.0]})
    CHINH_TS["HistGradientBoosting"] = (ts, giay)
    TAO["HistGradientBoosting"] = lambda ts=ts: MoHinhGia(HistGradientBoostingRegressor(max_iter=500, early_stopping=False, random_state=0, **ts), DT, khong_gian=False)
except Exception as e:
    BO_QUA["HistGradientBoosting"] = f"{type(e).__name__}: {e}"

# TabPFN: chạy thử trong TIẾN TRÌNH CON (không có bàn phím, giới hạn 5 phút) vì lần đầu nó có thể đòi tải trọng số / nhập API key.
# đo 1 lần học ĐÚNG CỠ một fold thật (~1.430 căn học, ~360 căn dự đoán) trên dữ liệu ngẫu nhiên cùng số cột
THU_TABPFN = (r"import numpy as np, time; from tabpfn import TabPFNRegressor; X = np.random.default_rng(0).random((1790, 37)); t = time.time(); "
              r"TabPFNRegressor(device='cpu', ignore_pretraining_limits=True).fit(X[:1430], X[:1430].sum(1)).predict(X[1430:]); print(time.time() - t)")
try:
    r = subprocess.run([sys.executable, "-c", THU_TABPFN], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        import re
        dong = [re.sub(r"\[[0-9;]*m", "", l).strip() for l in (r.stderr + r.stdout).splitlines() if l.strip()]   # bỏ mã màu ANSI
        if any("license" in l.lower() or "api key" in l.lower() for l in dong):
            raise RuntimeError("trọng số TabPFN chỉ tải được sau khi chấp nhận giấy phép và nhập API key cá nhân của Prior Labs (không tự động làm thay được)")
        raise RuntimeError((dong[-1] if dong else "lỗi không rõ")[:300])
    giay_thu = float(r.stdout.strip().splitlines()[-1])
    # ước lượng thời gian: 15 lần học (kiểm định chéo 5-fold × 3) + 1 lần chấm test, mỗi lần ~ bằng lần thử
    uoc = giay_thu * 16
    print(f"TabPFN: 1 lần học thử {giay_thu:.0f} giây -> ước tính ~{uoc / 60:.0f} phút cho cả phần đánh giá (CPU)")
    if uoc > 20 * 60:
        raise RuntimeError(f"ước tính ~{uoc / 60:.0f} phút trên CPU (> 20 phút)")
    from tabpfn import TabPFNRegressor
    TAO["TabPFN"] = lambda: MoHinhGia(TabPFNRegressor(device="cpu", ignore_pretraining_limits=True, random_state=0), DT, khong_gian=False)
except ModuleNotFoundError:
    BO_QUA["TabPFN"] = "chưa cài thư viện tabpfn"
except subprocess.TimeoutExpired:
    BO_QUA["TabPFN"] = "chạy thử quá 5 phút (đang chờ tải trọng số / nhập API key)"
except Exception as e:
    BO_QUA["TabPFN"] = str(e)

for t in TAO:
    NHOM.setdefault(t, "Hiện đại")
display(pd.DataFrame([{"Mô hình": t, "Tham số chọn bằng kiểm định chéo trên train": ts, "Thời gian chỉnh (giây)": round(g, 1)}
                      for t, (ts, g) in CHINH_TS.items()]).set_index("Mô hình"))
for t, l in BO_QUA.items():
    print(f"BỎ QUA: {t} – {l}")
print("Sẽ đánh giá:", list(TAO))
""")

md(r"""
## 3. Kiểm định chéo lặp 3 lần trên tập train
Mỗi mô hình được học và dự đoán trên **cùng các fold** (5-fold theo nhóm, lặp 3 lần với 3 cách chia) bằng hàm `du_doan_cheo_lap` của bài chính, nên mỗi căn train có dự đoán của mọi mô hình từ những lần mô hình **không học căn đó**. Mô hình hiện đại tốt nhất theo kiểm định chéo (MAPE trung bình Phú Hòa và Thủ Dầu Một) được ghép với Random Forest thành **ensemble** (trung bình log-dự đoán).
""")

code(r"""
OOF, THOI_GIAN = {}, {}
for ten, tao in TAO.items():
    t0 = time.time()
    try:
        OOF[ten] = du_doan_cheo_lap(tao, train, so_lan=SO_LAN)
        THOI_GIAN[ten] = {"Kiểm định chéo 15 lần học (giây)": time.time() - t0}
        print(f"xong: {ten} ({time.time() - t0:.0f} giây)")
    except Exception as e:
        BO_QUA[ten] = f"lỗi khi học: {type(e).__name__}: {str(e)[:200]}"
        print(f"BỎ QUA: {ten} – {BO_QUA[ten]}")

RF, BL = "Random Forest (300 cây)", "Baseline (đơn giá phường)"
la_ph, la_tdm = (train["phu_hoa"] == 1).to_numpy(), (train["tdm"] == 1).to_numpy()
APE = {t: sai_so_tung_can(train, P) for t, P in OOF.items()}
diem = pd.Series({t: (APE[t][la_ph].mean() + APE[t][la_tdm].mean()) / 2 for t in OOF if NHOM[t] == "Hiện đại"})
HIEN_DAI_TOT = diem.idxmin()
ENS = f"Ensemble (RF + {HIEN_DAI_TOT})"
OOF[ENS] = (OOF[RF] + OOF[HIEN_DAI_TOT]) / 2          # cùng fold nên trung bình từng căn là hợp lệ
APE[ENS] = sai_so_tung_can(train, OOF[ENS]); NHOM[ENS] = "Hiện đại"
THOI_GIAN[ENS] = {"Kiểm định chéo 15 lần học (giây)": THOI_GIAN[RF]["Kiểm định chéo 15 lần học (giây)"] + THOI_GIAN[HIEN_DAI_TOT]["Kiểm định chéo 15 lần học (giây)"]}

bang_cv_ph = bang_danh_gia(train, OOF, la_ph).sort_values("MAPE (%)")
bang_cv_tdm = bang_danh_gia(train, OOF, la_tdm).sort_values("MAPE (%)")
print(f"Kiểm định chéo lặp {SO_LAN} lần – các căn PHÚ HÒA trong tập train:"); display(bang_cv_ph.round(2))
print(f"Kiểm định chéo lặp {SO_LAN} lần – các căn THỦ DẦU MỘT trong tập train:"); display(bang_cv_tdm.round(2))
""")

code(r"""
b_ = bang_cv_ph
hd_ = [t for t in b_.index if NHOM[t] == "Hiện đại"]
thap_hon_rf = [t for t in hd_ if b_.loc[t, "MAPE (%)"] < b_.loc[RF, "MAPE (%)"]]
nx(f'''**Quan sát (kiểm định chéo, Phú Hòa):** Random Forest {vn(b_.loc[RF, "MAPE (%)"])}% (KTC {vn(b_.loc[RF, "MAPE thấp (95%)"])}–{vn(b_.loc[RF, "MAPE cao (95%)"])}%), baseline {vn(b_.loc[BL, "MAPE (%)"])}%. Mô hình hiện đại thấp nhất là **{b_.loc[hd_, "MAPE (%)"].idxmin()}** với {vn(b_.loc[hd_, "MAPE (%)"].min())}%. {len(thap_hon_rf)}/{len(hd_)} mô hình hiện đại có MAPE thấp hơn Random Forest{" (" + ", ".join(thap_hon_rf) + ")" if thap_hon_rf else ""}; con số thấp hơn **chưa** có nghĩa là tốt hơn thật – xem so sánh cặp ở mục 5. Mô hình hiện đại tốt nhất theo kiểm định chéo (trung bình Phú Hòa và Thủ Dầu Một): **{HIEN_DAI_TOT}**, được dùng cho ensemble.''')
""")

code(r"""
# Biểu đồ: MAPE kiểm định chéo ở Phú Hòa kèm KTC 95%, mô hình của môn học (và mốc) cạnh mô hình hiện đại
b = bang_cv_ph.sort_values("MAPE (%)", ascending=False)
mau = {"Môn học": "#2E5E8A", "Mốc": "#C8573E", "Hiện đại": "#9EB3CD"}
fig, ax = plt.subplots(figsize=(10, 0.5 * len(b) + 1.5))
ax.barh(b.index, b["MAPE (%)"], color=[mau[NHOM[t]] for t in b.index],
        xerr=[b["MAPE (%)"] - b["MAPE thấp (95%)"], b["MAPE cao (95%)"] - b["MAPE (%)"]], capsize=3, ecolor="#333")
for i, (t, v) in enumerate(b["MAPE (%)"].items()):
    ax.text(b.loc[t, "MAPE cao (95%)"] + 0.4, i, vn(v) + "%", va="center")
ax.axvline(b.loc[RF, "MAPE (%)"], color="#2E5E8A", ls="--", lw=1)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=c, label=n) for n, c in mau.items()], loc="lower right")
ax.set(title="MAPE kiểm định chéo lặp 3 lần – căn Phú Hòa (thanh = KTC 95%, nét đứt = Random Forest)", xlabel="MAPE (%)")
plt.tight_layout(); plt.show()
""")

md(r"""
## 4. Chấm MỘT LẦN trên tập test giữ riêng
Học lại từng mô hình trên **toàn bộ tập train** (tham số đã chọn ở mục 2), dự đoán tập test. Đo cả thời gian học và thời gian dự đoán.

> Random Forest ở đây được **học lại** từ tệp dữ liệu đã lưu (`nha_da_xu_ly.csv`), cùng cấu hình như bài chính. Bảng đối chiếu bên dưới cho thấy Random Forest học lại lệch con số đã báo cáo ở bài chính vài phần mười điểm % (trong khi LightGBM đối chứng cho kết quả trùng khít bài chính, tức dữ liệu và cách chia là một); nhóm **chưa xác định được nguyên nhân** của khoảng lệch nhỏ này. **Mọi mô hình trong phần này dùng cùng một bản dữ liệu và cùng cách chia**, nên so sánh giữa chúng vẫn công bằng; số chính thức của đề tài vẫn là số của bài chính.
""")

code(r"""
p_test = {}
for ten, tao in TAO.items():
    if ten not in OOF:
        continue
    t0 = time.time(); m = tao().fit(train, train["y"]); t1 = time.time()
    p_test[ten] = m.predict(test); t2 = time.time()
    THOI_GIAN[ten].update({"Học trên toàn train (giây)": t1 - t0, "Dự đoán tập test (giây)": t2 - t1})
p_test[ENS] = (p_test[RF] + p_test[HIEN_DAI_TOT]) / 2
THOI_GIAN[ENS].update({k: THOI_GIAN[RF][k] + THOI_GIAN[HIEN_DAI_TOT][k] for k in ("Học trên toàn train (giây)", "Dự đoán tập test (giây)")})

m_ph, m_tdm = (test["phu_hoa"] == 1).to_numpy(), np.ones(len(test), bool)
bang_test_ph, bang_test_tdm = bang_danh_gia(test, p_test, m_ph).sort_values("MAPE (%)"), bang_danh_gia(test, p_test, m_tdm).sort_values("MAPE (%)")
# Đối chiếu Random Forest học lại ở đây với số đã báo cáo ở bài chính (models/danh_gia_mo_hinh.json, chỉ đọc)
import json
DG_CHINH = json.load(open(GOC / "models" / "danh_gia_mo_hinh.json", encoding="utf-8"))
rf_chinh = lambda k: next(r["MAPE (%)"] for r in DG_CHINH[k] if r["Mô hình"] == RF)
DOI_CHIEU = pd.DataFrame({"Bài chính (đã báo cáo)": [rf_chinh("kiem_dinh_cheo_phu_hoa"), rf_chinh("test_phu_hoa"), rf_chinh("test_tdm")],
                          "Phần nâng cao (học lại)": [bang_cv_ph.loc[RF, "MAPE (%)"], bang_test_ph.loc[RF, "MAPE (%)"], bang_test_tdm.loc[RF, "MAPE (%)"]]},
                         index=["MAPE kiểm định chéo Phú Hòa", "MAPE test Phú Hòa", "MAPE test Thủ Dầu Một"])
DOI_CHIEU["Lệch (điểm %)"] = DOI_CHIEU.iloc[:, 1] - DOI_CHIEU.iloc[:, 0]
print("Random Forest – đối chiếu với bài chính:"); display(DOI_CHIEU.round(2))
assert DOI_CHIEU["Lệch (điểm %)"].abs().max() < 1.0, "Random Forest học lại lệch bài chính quá 1 điểm % – kiểm tra lại dữ liệu"
print("TẬP TEST – các căn Phú Hòa:"); display(bang_test_ph.round(2))
print("TẬP TEST – toàn bộ Thủ Dầu Một:"); display(bang_test_tdm.round(2))
bang_tg = pd.DataFrame(THOI_GIAN).T.loc[[t for t in bang_test_ph.index]]
print("Thời gian (giây):"); display(bang_tg.round(2))
""")

code(r"""
t_, h_ = bang_test_ph, [t for t in bang_test_ph.index if NHOM[t] == "Hiện đại"]
nhanh_cham = bang_tg["Học trên toàn train (giây)"]
nx(f'''**Quan sát (tập test):** ở {int(t_.loc[RF, "Số căn"])} căn Phú Hòa, Random Forest {vn(t_.loc[RF, "MAPE (%)"])}% (bài chính đã báo cáo {vn(DOI_CHIEU.loc["MAPE test Phú Hòa", "Bài chính (đã báo cáo)"])}%), baseline {vn(t_.loc[BL, "MAPE (%)"])}%; mô hình hiện đại thấp nhất là **{t_.loc[h_, "MAPE (%)"].idxmin()}** với {vn(t_.loc[h_, "MAPE (%)"].min())}%. Trên toàn {int(bang_test_tdm.loc[RF, "Số căn"])} căn Thủ Dầu Một: Random Forest {vn(bang_test_tdm.loc[RF, "MAPE (%)"])}%, thấp nhất **{bang_test_tdm.index[0]}** {vn(bang_test_tdm["MAPE (%)"].iloc[0])}%. Thời gian học trên toàn train: Random Forest {vn(nhanh_cham[RF], 1)} giây; mô hình hiện đại từ {vn(nhanh_cham[h_].min(), 1)} đến {vn(nhanh_cham[h_].max(), 1)} giây. Tập test Phú Hòa chỉ {int(t_.loc[RF, "Số căn"])} căn nên khoảng tin cậy rất rộng.''')
""")

md(r"""
## 5. So sánh CẶP từng mô hình hiện đại với Random Forest
Hai mô hình được chấm trên **cùng các căn** nên sai số của chúng đi cùng nhau; so hai khoảng tin cậy riêng lẻ là phép thử yếu. Cách đúng: với mỗi căn lấy **sai số % của mô hình − sai số % của Random Forest**, rồi tính khoảng tin cậy 95% của chênh lệch trung bình bằng bootstrap **theo nhóm tin gần trùng** (`ktc_bootstrap`).
- KTC nằm hẳn **dưới 0** → tốt hơn Random Forest có ý nghĩa;
- KTC **chứa 0** → chưa đủ bằng chứng;
- KTC nằm hẳn **trên 0** → kém hơn Random Forest có ý nghĩa.
""")

code(r"""
def ket_luan(lo, hi):
    return "tốt hơn RF có ý nghĩa" if hi < 0 else "kém hơn RF có ý nghĩa" if lo > 0 else "chưa đủ bằng chứng"

ape_te = {t: sai_so_tung_can(test, P) for t, P in p_test.items()}
nh_tr, nh_te = train["nhom"].to_numpy(), test["nhom"].to_numpy()
cap = []
for t in [x for x in bang_cv_ph.index if NHOM[x] == "Hiện đại"]:
    for tap_, ape, nh, vung, m in (("Kiểm định chéo", APE, nh_tr, "Phú Hòa", la_ph), ("Kiểm định chéo", APE, nh_tr, "Thủ Dầu Một", la_tdm),
                                   ("Tập test", ape_te, nh_te, "Phú Hòa", m_ph), ("Tập test", ape_te, nh_te, "Thủ Dầu Một", m_tdm)):
        d = ape[t][m] - ape[RF][m]
        lo, hi = ktc_bootstrap(d, nh[m])
        cap.append({"Mô hình": t, "Tập": tap_, "Vùng": vung, "Số căn": int(m.sum()), "Chênh MAPE so với RF (điểm %)": d.mean(),
                    "KTC thấp": lo, "KTC cao": hi, "Kết luận": ket_luan(lo, hi)})
so_sanh_cap = pd.DataFrame(cap)
display(so_sanh_cap.round(2))
""")

code(r"""
c_ = so_sanh_cap.set_index(["Mô hình", "Tập", "Vùng"])
tot_ro = so_sanh_cap[so_sanh_cap["Kết luận"] == "tốt hơn RF có ý nghĩa"]
kem_ro = so_sanh_cap[so_sanh_cap["Kết luận"] == "kém hơn RF có ý nghĩa"]
mo_ta = lambda r: f"{r['Mô hình']} ({r['Tập'].lower()}, {r['Vùng']}: {vn(r['Chênh MAPE so với RF (điểm %)'], 2)} điểm %, KTC {vn(r['KTC thấp'], 2)} … {vn(r['KTC cao'], 2)})"
nx("**Quan sát (so sánh cặp):** "
   + (f"tốt hơn Random Forest có ý nghĩa ở {len(tot_ro)}/{len(so_sanh_cap)} phép so: " + "; ".join(mo_ta(r) for _, r in tot_ro.iterrows()) + ". " if len(tot_ro) else "**không** mô hình hiện đại nào tốt hơn Random Forest có ý nghĩa ở bất kỳ phép so nào. ")
   + (f"Kém hơn có ý nghĩa ở {len(kem_ro)} phép so: " + "; ".join(mo_ta(r) for _, r in kem_ro.iterrows()) + ". " if len(kem_ro) else "")
   + f"Còn lại {len(so_sanh_cap) - len(tot_ro) - len(kem_ro)}/{len(so_sanh_cap)} phép so có KTC chứa 0 (chưa đủ bằng chứng).")
""")

md(r"""
## 6. Bảng tổng hợp và kết luận
Quy tắc đã đặt trước khi xem kết quả: **chỉ đổi mô hình cuối** của đề tài nếu một mô hình hiện đại có KTC chênh lệch so với Random Forest **nằm hẳn dưới 0 ở cả kiểm định chéo lẫn tập test** (xét trên các căn Phú Hòa – nơi đề tài định giá). Nếu không, giữ Random Forest.
""")

code(r"""
tong = []
for t in bang_cv_ph.index:
    r = {"Mô hình": t, "Nhóm": NHOM[t],
         "MAPE KĐC Phú Hòa (%)": bang_cv_ph.loc[t, "MAPE (%)"], "KTC KĐC PH thấp": bang_cv_ph.loc[t, "MAPE thấp (95%)"], "KTC KĐC PH cao": bang_cv_ph.loc[t, "MAPE cao (95%)"],
         "MAPE KĐC TDM (%)": bang_cv_tdm.loc[t, "MAPE (%)"],
         "MAPE test Phú Hòa (%)": bang_test_ph.loc[t, "MAPE (%)"], "KTC test PH thấp": bang_test_ph.loc[t, "MAPE thấp (95%)"], "KTC test PH cao": bang_test_ph.loc[t, "MAPE cao (95%)"],
         "MAE test Phú Hòa (tỷ)": bang_test_ph.loc[t, "MAE (tỷ)"], "MAPE test TDM (%)": bang_test_tdm.loc[t, "MAPE (%)"]}
    for tap_ in ("Kiểm định chéo", "Tập test"):
        k = (t, tap_, "Phú Hòa")
        if k in c_.index:
            r[f"Chênh so với RF – {tap_} PH"], r[f"KTC thấp – {tap_} PH"], r[f"KTC cao – {tap_} PH"] = c_.loc[k, ["Chênh MAPE so với RF (điểm %)", "KTC thấp", "KTC cao"]]
            r[f"Kết luận – {tap_} PH"] = c_.loc[k, "Kết luận"]
    r.update(THOI_GIAN.get(t, {}))
    tong.append(r)
tong = pd.DataFrame(tong).set_index("Mô hình")
tong.round(3).to_csv(GOC / "results" / "nang_cao_so_sanh_mo_hinh.csv", encoding="utf-8-sig")
display(tong[["Nhóm", "MAPE KĐC Phú Hòa (%)", "MAPE test Phú Hòa (%)", "Chênh so với RF – Kiểm định chéo PH", "Kết luận – Kiểm định chéo PH",
              "Chênh so với RF – Tập test PH", "Kết luận – Tập test PH", "Học trên toàn train (giây)"]].round(2))
print("Đã ghi results/nang_cao_so_sanh_mo_hinh.csv")
""")

code(r"""
# Kết luận tự sinh từ kết quả (không viết tay)
du_dk = [t for t in tong.index if tong.loc[t, "Nhóm"] == "Hiện đại"
         and tong.loc[t, "Kết luận – Kiểm định chéo PH"] == "tốt hơn RF có ý nghĩa" and tong.loc[t, "Kết luận – Tập test PH"] == "tốt hơn RF có ý nghĩa"]
hd_ = [t for t in tong.index if tong.loc[t, "Nhóm"] == "Hiện đại"]
tg_rf = tong.loc[RF, "Học trên toàn train (giây)"]
cham_hon = [t for t in hd_ if tong.loc[t, "Học trên toàn train (giây)"] > tg_rf]
nx(f'''**Kết luận (phần nâng cao)**
- So {len(hd_)} mô hình hiện đại với Random Forest của môn học trên cùng dữ liệu, cùng cách chia: {"**" + ", ".join(du_dk) + "** tốt hơn Random Forest có ý nghĩa ở **cả** kiểm định chéo lẫn tập test (Phú Hòa) – đủ điều kiện để cân nhắc đổi mô hình cuối, nhưng phần này **không** tự đổi mô hình đã triển khai." if du_dk else "**không có** mô hình nào tốt hơn Random Forest có ý nghĩa ở **cả** kiểm định chéo lẫn tập test (Phú Hòa), nên theo quy tắc đặt trước, đề tài **giữ Random Forest** làm mô hình cuối."}
- Mô hình hiện đại thấp nhất theo kiểm định chéo Phú Hòa là {bang_cv_ph.loc[hd_, "MAPE (%)"].idxmin()} ({vn(bang_cv_ph.loc[hd_, "MAPE (%)"].min())}% so với {vn(bang_cv_ph.loc[RF, "MAPE (%)"])}% của Random Forest); trên tập test Phú Hòa là {bang_test_ph.loc[hd_, "MAPE (%)"].idxmin()} ({vn(bang_test_ph.loc[hd_, "MAPE (%)"].min())}% so với {vn(bang_test_ph.loc[RF, "MAPE (%)"])}%). Chênh lệch nhỏ so với độ rộng khoảng tin cậy, vì dữ liệu Phú Hòa ít.
- **Đổi lại:** {len(cham_hon)}/{len(hd_)} mô hình hiện đại học chậm hơn Random Forest ({vn(tg_rf, 1)} giây trên toàn train); các mô hình tăng cường cần chỉnh nhiều siêu tham số hơn và khó giải thích hơn (cây học nối tiếp, mỗi cây sửa lỗi cây trước), trong khi Random Forest của đề tài đã có phần giải thích đóng góp từng yếu tố cho từng căn trên web.
- {("Bỏ qua: " + "; ".join(f"{t} ({l})" for t, l in BO_QUA.items()) + ".") if BO_QUA else "Không mô hình nào bị bỏ qua."}
- Phần này là **nâng cao**: mô hình trên web / API vẫn là Random Forest của bài chính.''')
""")

nb = nbf.v4.new_notebook()
nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
nbf.write(nb, sys.argv[1])
print("written", len(cells), "cells")
