"""Sinh notebook chính notebooks/du_doan_gia_nha_ames.ipynb (sửa nội dung ở đây, không sửa .ipynb).

Chạy: python scripts/sinh_notebook.py  rồi  python scripts/chay_toan_bo.py
"""
import sys
from pathlib import Path

import nbformat as nbf

sys.stdout.reconfigure(encoding="utf-8")  # console Windows mặc định không in được tiếng Việt

GOC = Path(__file__).resolve().parents[1]
O = []


def md(s):
    O.append(nbf.v4.new_markdown_cell(s.strip("\n")))


def code(s):
    O.append(nbf.v4.new_code_cell(s.strip("\n")))


md(r"""
# ĐỀ TÀI: DỰ ĐOÁN GIÁ NHÀ BẰNG MÔ HÌNH HỒI QUY TRÊN BỘ DỮ LIỆU AMES HOUSING

**Bài toán (khung T/E/P của Mitchell):**

| | |
|---|---|
| **T – Nhiệm vụ** | Ước lượng giá bán `SalePrice` (USD) của một căn nhà ở thành phố Ames, bang Iowa (Mỹ) từ các đặc điểm của căn nhà, khu đất và giao dịch |
| **E – Kinh nghiệm** | 2.930 giao dịch nhà ở bán từ 2006 đến 2010 do Sở Đánh giá Ames ghi nhận (De Cock, 2011), 80 biến mô tả |
| **P – Thước đo** | RMSE trên log(giá) (chỉ số chính, chuẩn của bộ Ames), kèm MAE (USD), MAPE, MdAPE, tỷ lệ căn sai trong ±10% / ±20%, R² |

**Vì sao là "mô hình hồi quy":** biến cần dự đoán là một số thực liên tục nên đây là bài toán **học có giám sát – hồi quy**. Đề tài dùng **họ hồi quy tuyến tính**: mọi mô hình có dạng

$$\log(\text{SalePrice}) = \beta_0 + \beta_1 x_1 + \dots + \beta_p x_p + \varepsilon$$

và chỉ khác nhau ở cách ước lượng hệ số β (bình phương tối thiểu, có phạt L1/L2, chống ngoại lai) hoặc ở tập biến đưa vào (thêm số hạng bậc 2). Hồi quy tuyến tính vừa dự đoán tốt trên bộ này, vừa **diễn giải được**: mỗi hệ số cho biết một đặc điểm làm giá thay đổi bao nhiêu phần trăm.

**Quy trình** (theo bài giảng): khám phá dữ liệu → tiền xử lý → chia train/test → mô hình → đánh giá → ứng dụng.

| Phần | Nội dung |
|---|---|
| Phần A (cơ bản) | Bước 1–7: dữ liệu, khám phá, tiền xử lý, chia tập, mốc so sánh, 7 mô hình hồi quy, chọn siêu tham số, chọn mô hình bằng kiểm định chéo |
| Phần B (đánh giá sâu) | Bước 8–14: chấm trên tập test có khoảng tin cậy, so sánh cặp, kiểm định giả định và diễn giải hệ số, khoảng dự đoán 80%, tầm quan trọng của nhóm biến, độ nhạy, ví dụ đầu vào/đầu ra, lưu mô hình cho ứng dụng web |
| Phần C (mở rộng) | Bước 15–18: dự đoán giá nhà tương lai (tới 5 năm) bằng cách nối mô hình định giá với mô hình hồi quy dự báo chỉ số giá nhà FHFA, kiểm định lùi theo thời gian |
""")

code(r"""
import sys, json, warnings
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import scipy.stats as st
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.diagnostic import het_breuschpagan
from sklearn.base import clone
from sklearn.pipeline import Pipeline
from sklearn.model_selection import KFold, GridSearchCV, cross_val_predict, validation_curve
from sklearn.linear_model import LinearRegression, Ridge, RidgeCV, Lasso, LassoCV, ElasticNetCV, HuberRegressor
import joblib

sys.path.insert(0, str(Path.cwd().parent))          # notebook chạy trong thư mục notebooks/
from thu_vien.ames import *                          # mã dùng chung: làm sạch, tạo biến, chỉ số, mốc

warnings.filterwarnings("ignore")
pd.set_option("display.max_columns", 30)
plt.rcParams.update({"figure.dpi": 100, "axes.grid": True, "grid.alpha": 0.3})
HINH = GOC / "results" / "figures"; HINH.mkdir(parents=True, exist_ok=True)
KQ = GOC / "results"; MH = GOC / "models"; MH.mkdir(exist_ok=True)
(GOC / "dataset" / "processed").mkdir(exist_ok=True)
luu_hinh = lambda ten: plt.savefig(HINH / f"{ten}.png", dpi=120, bbox_inches="tight")
print("Thư mục đề tài:", GOC.name)
""")

# ---------------------------------------------------------------- PHẦN A
md("# PHẦN A – CƠ BẢN (theo bài giảng)")
md(r"""
## Bước 1: Đọc dữ liệu

Bộ **Ames Housing** do Dean De Cock (Truman State University) công bố năm 2011, lấy từ hồ sơ của Sở Đánh giá thành phố Ames. Mỗi dòng là **một giao dịch bán nhà ở** (2006–2010); không có tin trùng, không cần thu thập. Hai cột `Order` và `PID` chỉ là mã định danh, không dùng làm biến.
""")
code(r"""
raw = doc_du_lieu()
print(f"{raw.shape[0]:,} giao dịch × {raw.shape[1]} cột")
so = raw.drop(columns=["Order", "PID", "SalePrice"]).select_dtypes("number").columns
print(f"Biến số: {len(so)} | Biến phân loại: {raw.shape[1] - 3 - len(so)} | Mục tiêu: SalePrice (USD)")
raw.head()
""")
md("Các biến được xếp theo **nhóm ý nghĩa** (dùng lại ở Bước 12 để đo tầm quan trọng của từng nhóm):")
code(r"""
pd.DataFrame([{"Nhóm biến": k, "Số biến": len(v), "Ví dụ": ", ".join(v[:5])} for k, v in NHOM_BIEN.items()])
""")

md(r"""
## Bước 2: Khám phá dữ liệu

### 2.1 Biến mục tiêu `SalePrice`
""")
code(r"""
gia = raw["SalePrice"]
display(gia.describe().to_frame("SalePrice (USD)").T.round(0))
print(f"Độ lệch (skewness): giá gốc {gia.skew():.2f} | log(giá) {np.log(gia).skew():.2f}")

fig, ax = plt.subplots(1, 2, figsize=(13, 4))
ax[0].hist(gia / 1000, bins=60, color="#4C72B0"); ax[0].set_title("Phân bố giá bán")
ax[0].set_xlabel("Giá (nghìn USD)"); ax[0].set_ylabel("Số căn")
ax[1].hist(np.log(gia), bins=60, color="#55A868"); ax[1].set_title("Phân bố log(giá)")
ax[1].set_xlabel("log(SalePrice)")
plt.tight_layout(); luu_hinh("01_phan_bo_gia"); plt.show()
""")
md(r"""
Giá lệch phải mạnh (đuôi dài về phía nhà đắt). Lấy **log(giá)** đưa phân bố về gần đối xứng. Vì vậy mọi mô hình học trên log(giá), sau đó đổi kết quả về USD bằng hàm mũ. Cách này có ba lợi ích:
1. Sai số được tính theo **tỷ lệ phần trăm**: sai 10.000 USD với căn 100.000 USD nặng như sai 30.000 USD với căn 300.000 USD.
2. Hệ số được đọc thành **"% thay đổi giá"**.
3. Phần dư gần với phân phối chuẩn và phương sai đều hơn, sát giả định của hồi quy tuyến tính.
""")

md("### 2.2 Giá trị thiếu")
code(r"""
thieu = raw.isna().mean().mul(100).sort_values(ascending=False)
thieu = thieu[thieu > 0]
print(f"{len(thieu)} cột có giá trị thiếu")
fig, ax = plt.subplots(figsize=(10, 5))
thieu.head(20).sort_values().plot.barh(ax=ax, color="#C44E52")
ax.set_xlabel("% số căn bị thiếu"); ax.set_title("20 cột thiếu nhiều nhất")
plt.tight_layout(); luu_hinh("02_ty_le_thieu"); plt.show()
""")
md(r"""
Phần lớn giá trị "thiếu" **không phải thiếu thật**. Theo mô tả dữ liệu, NA ở `Pool QC`, `Alley`, `Fence`, `Garage *`, `Bsmt *`… nghĩa là căn nhà **không có** hồ bơi, lối sau, hàng rào, gara, tầng hầm. Các ô này được điền giá trị "None" (biến chữ) hoặc 0 (biến diện tích, số lượng). Chỉ có `Lot Frontage` (chiều dài mặt tiền lô đất, thiếu khoảng 17%) và vài ô lẻ là thiếu thật. Các ô này được điền bằng **trung vị tính trên tập train**, đặt bên trong pipeline để tránh rò rỉ thông tin từ tập test.
""")

md("### 2.3 Biến nào liên quan nhất tới giá?")
code(r"""
so_lieu = raw.drop(columns=["Order", "PID"]).select_dtypes("number")
tq = so_lieu.corr(method="spearman")["SalePrice"].drop("SalePrice").sort_values(key=abs, ascending=False)
fig, ax = plt.subplots(figsize=(9, 5))
tq.head(15).sort_values().plot.barh(ax=ax, color="#4C72B0")
ax.set_title("15 biến số tương quan Spearman mạnh nhất với giá"); ax.set_xlabel("Hệ số Spearman")
plt.tight_layout(); luu_hinh("03_tuong_quan"); plt.show()
tq.head(10).round(3).to_frame("Spearman với SalePrice")
""")
md("""
Chất lượng tổng thể (`Overall Qual`), diện tích ở (`Gr Liv Area`), gara, năm xây và diện tích tầng hầm có quan hệ mạnh nhất với giá. Các biến này cũng tương quan với nhau (nhà mới thường to hơn và chất lượng cao hơn). Đây là hiện tượng **đa cộng tuyến**, lý do để dùng hồi quy có phạt (Ridge, Lasso) ở Bước 6.
""")

md("### 2.4 Diện tích ở, vị trí và các điểm ngoại lai")
code(r"""
fig, ax = plt.subplots(1, 2, figsize=(15, 5), gridspec_kw={"width_ratios": [1, 1.6]})
lon = raw["Gr Liv Area"] > 4000
ax[0].scatter(raw.loc[~lon, "Gr Liv Area"], raw.loc[~lon, "SalePrice"] / 1000, s=6, alpha=0.4)
ax[0].scatter(raw.loc[lon, "Gr Liv Area"], raw.loc[lon, "SalePrice"] / 1000, s=40, c="red",
              label=f"{lon.sum()} căn > 4.000 sqft")
ax[0].set_xlabel("Diện tích ở Gr Liv Area (sqft)"); ax[0].set_ylabel("Giá (nghìn USD)")
ax[0].set_title("Giá theo diện tích ở"); ax[0].legend()
thu_tu = raw.groupby("Neighborhood")["SalePrice"].median().sort_values().index
ax[1].boxplot([raw.loc[raw["Neighborhood"] == k, "SalePrice"] / 1000 for k in thu_tu], showfliers=False)
ax[1].set_xticks(range(1, len(thu_tu) + 1), thu_tu, rotation=90)
ax[1].set_ylabel("Giá (nghìn USD)"); ax[1].set_title("Giá theo khu (Neighborhood), xếp theo trung vị")
plt.tight_layout(); luu_hinh("04_dien_tich_khu_vuc"); plt.show()
raw.loc[lon, ["Gr Liv Area", "SalePrice", "Sale Condition", "Neighborhood"]]
""")
md(r"""
- Giá tăng gần tuyến tính theo diện tích. Riêng **5 căn > 4.000 sqft** lệch khỏi xu hướng: 3 căn rất lớn nhưng bán rẻ (giao dịch `Partial`, nhà chưa hoàn thiện), 2 căn là nhà rất đắt và hợp lý. Chính tác giả bộ dữ liệu (De Cock, 2011) **khuyên loại các căn > 4.000 sqft** trước khi mô hình hóa. Đề tài làm theo khuyến nghị đó và kiểm tra lại quyết định này ở Bước 11 (độ nhạy) và Bước 11b (so sánh với dữ liệu chưa làm sạch).
- Giá trung vị của khu đắt nhất (StoneBr, NridgHt) gấp hơn 3 lần khu rẻ nhất (MeadowV). **Vị trí** là thông tin quan trọng và cũng là cơ sở của mốc so sánh ở Bước 5.
""")

md(r"""
## Bước 3: Tiền xử lý

| Việc | Cách làm | Ở đâu |
|---|---|---|
| Ngoại lai | Loại 5 căn có diện tích ở > 4.000 sqft (khuyến nghị của De Cock) | `lam_sach` |
| NA có nghĩa "không có" | 15 biến chữ → "None"; 9 biến diện tích/số lượng → 0; năm xây gara thiếu → năm xây nhà | `them_bien` |
| Tạo biến | `Total SF` (tổng diện tích sàn kể cả hầm), `Total Bath` (phòng tắm, nửa phòng tính 0,5), `House Age` (tuổi nhà lúc bán), `Remod Age` (số năm từ lần cải tạo), `Total Porch SF` (tổng diện tích hiên) | `them_bien` |
| `MS SubClass` | Là mã kiểu nhà (20, 60…) chứ không phải số đo → chuyển thành biến chữ | `them_bien` |
| Thiếu thật (`Lot Frontage`, `Electrical`) | Trung vị / giá trị phổ biến **học trên train** | pipeline |
| Biến số lệch (\|skew\| > 0,75) | log1p rồi chuẩn hóa; các biến số khác chỉ chuẩn hóa | pipeline |
| Biến chữ | One-hot; nhóm xuất hiện < 10 lần gộp thành "hiếm" | pipeline |

Mọi bước **học từ dữ liệu** (trung vị, độ lệch, trung bình/độ lệch chuẩn, danh sách nhóm) đều đặt trong `Pipeline`. Nhờ vậy khi kiểm định chéo, các tham số này chỉ được học trên phần train của từng fold.
""")
code(r"""
df = lam_sach(raw)
print(f"Sau làm sạch: {len(df):,} căn (loại {len(raw) - len(df)}), {df.shape[1] - 1} biến đầu vào")
df[["Total SF", "Total Bath", "House Age", "Remod Age", "Total Porch SF", "SalePrice"]].describe().round(1)
""")

md(r"""
## Bước 4: Chia tập huấn luyện (train) và tập kiểm tra (test)

Giữ riêng **20% làm tập test**, chỉ dùng **một lần** ở Bước 8 để chấm mô hình cuối. Mọi việc chọn mô hình và siêu tham số đều làm bằng kiểm định chéo 5-fold trên 80% còn lại. Phép chia **phân tầng theo 5 nhóm giá** để train và test có phân bố giá giống nhau. Mỗi căn (mã `PID`) chỉ xuất hiện một lần, nên cùng một căn không thể vừa ở train vừa ở test. Dữ liệu trải đều 2006–2009, riêng 2010 chỉ tới tháng 7. Đề tài ước lượng giá **trong cùng giai đoạn** chứ không dự báo tương lai, nên chia ngẫu nhiên là phù hợp.
""")
code(r"""
X, X_test, y, y_test = chia_train_test(df)
print(f"Train: {len(X):,} căn | Test: {len(X_test):,} căn")
so_sanh = pd.DataFrame({"Train": np.exp(y).describe(), "Test": np.exp(y_test).describe()}).T
display(so_sanh[["mean", "25%", "50%", "75%", "min", "max"]].round(0))
print("Tỷ lệ năm bán (train / test, %):")
display(pd.DataFrame({"Train": X["Yr Sold"].value_counts(normalize=True), "Test": X_test["Yr Sold"].value_counts(normalize=True)}).mul(100).round(1).T)

# Lưu dữ liệu đã xử lý kèm cột tập (train/test) để tái lập
ra = df.copy(); ra["tap"] = np.where(ra.index.isin(X_test.index), "test", "train")
ra.to_csv(GOC / "dataset" / "processed" / "ames_da_xu_ly.csv", encoding="utf-8-sig")
cv = KFold(5, shuffle=True, random_state=RS)
folds = list(cv.split(X))
""")

md(r"""
## Bước 5: Mốc so sánh (baseline)

Muốn biết mô hình có thật sự học được gì, cần một **mốc đơn giản** để so. Mốc ở đây là cách định giá phổ biến của môi giới:

$$\widehat{\text{giá}} = \text{đơn giá/sqft trung vị của khu (Neighborhood)} \times \text{diện tích ở}$$

Đơn giá từng khu chỉ tính trên tập train; khu có dưới 5 căn dùng đơn giá trung vị chung. Một mô hình hồi quy chỉ đáng dùng khi tốt hơn mốc này **trên cùng các căn**.
""")
code(r"""
moc = BaselineGiaKhuVuc()
oof = {"Mốc: đơn giá khu × diện tích": cross_val_predict(moc, X, y, cv=cv)}
moc.fit(X, y)
print("Đơn giá trung vị (USD/sqft) – 5 khu đắt nhất:")
pd.Series(moc.don_gia_khu_).sort_values(ascending=False).head().round(1)
""")

md(r"""
## Bước 6: Các mô hình hồi quy

| # | Mô hình | Ý tưởng | Siêu tham số chọn bằng CV |
|---|---|---|---|
| 1 | **OLS rút gọn** (statsmodels) | Hồi quy tuyến tính cổ điển với 14 biến chọn theo ý nghĩa kinh tế; có p-value, dùng để **diễn giải** | – |
| 2 | **OLS đầy đủ** | Bình phương tối thiểu với toàn bộ ~290 cột sau mã hóa | – |
| 3 | **Ridge** | OLS + phạt L2 $\alpha\sum\beta_j^2$: co hệ số, chống đa cộng tuyến | α |
| 4 | **Lasso** | OLS + phạt L1 $\alpha\sum\lvert\beta_j\rvert$: đưa hệ số kém quan trọng về đúng 0 (tự chọn biến) | α |
| 5 | **ElasticNet** | Kết hợp phạt L1 và L2 | α, tỷ lệ L1 |
| 6 | **Huber** | Hồi quy bền vững: sai số nhỏ phạt bình phương, sai số lớn (> ε) chỉ phạt tuyến tính → ít bị căn bất thường kéo lệch | α, ε |
| 7 | **Đa thức bậc 2 + Ridge** | Thêm bình phương và tương tác của 8 biến quan trọng; vẫn tuyến tính theo β | α |

Tất cả được so sánh trên **cùng 5 fold** của tập train. Chỉ số chính là RMSE trên log(giá).

### 6.1 OLS rút gọn – mô hình để diễn giải
""")
code(r"""
def thiet_ke_ols(d):
    Z = pd.DataFrame(index=d.index)
    Z["Overall Qual"] = d["Overall Qual"]
    Z["Overall Cond"] = d["Overall Cond"]
    Z["log(Gr Liv Area)"] = np.log(d["Gr Liv Area"])
    Z["log1p(Total Bsmt SF)"] = np.log1p(d["Total Bsmt SF"])
    Z["log(Lot Area)"] = np.log(d["Lot Area"])
    Z["House Age"] = d["House Age"]
    Z["Remod Age"] = d["Remod Age"]
    Z["Total Bath"] = d["Total Bath"]
    Z["Garage Cars"] = d["Garage Cars"]
    Z["Fireplaces"] = d["Fireplaces"]
    Z["Central Air (Y)"] = (d["Central Air"] == "Y").astype(int)
    Z["Kitchen Qual (Ex/Gd)"] = d["Kitchen Qual"].isin(["Ex", "Gd"]).astype(int)
    Z["Sale Cond. Abnorml"] = (d["Sale Condition"] == "Abnorml").astype(int)
    Z["MS Zoning C (thương mại)"] = d["MS Zoning"].str.startswith("C").astype(int)
    return sm.add_constant(Z.astype(float))

Z, Z_test = thiet_ke_ols(X), thiet_ke_ols(X_test)
ols = sm.OLS(y, Z).fit(cov_type="HC3")     # sai số chuẩn bền vững HC3 (lý do: Bước 9)
o = np.zeros(len(y))
for tr, va in folds:
    o[va] = sm.OLS(y.iloc[tr], Z.iloc[tr]).fit().predict(Z.iloc[va])
oof["OLS rút gọn (14 biến)"] = o
print(f"R² = {ols.rsquared:.3f} | R² hiệu chỉnh = {ols.rsquared_adj:.3f} | số quan sát = {int(ols.nobs)}")
""")

md(r"""
### 6.2 Các mô hình dùng toàn bộ biến

`RidgeCV`, `LassoCV`, `ElasticNetCV` tự chọn α bằng kiểm định chéo trong phần train của mỗi fold. Huber dùng `GridSearchCV` với 5 fold trên toàn tập train, sau đó dự đoán ngoài-fold với siêu tham số tìm được. Cách này hơi lạc quan cho riêng Huber. Vì vậy tập test giữ riêng ở Bước 8 mới là phép chấm quyết định.
""")
code(r"""
cau_hinh = {
    "OLS đầy đủ": (LinearRegression(), False, None),
    "Ridge": (RidgeCV(alphas=np.logspace(-2, 3, 60)), False, None),
    "Lasso": (LassoCV(alphas=np.logspace(-5, -1, 40), max_iter=50000, cv=5, random_state=RS), False, None),
    "ElasticNet": (ElasticNetCV(l1_ratio=[0.1, 0.3, 0.5, 0.7, 0.9], alphas=np.logspace(-5, -1, 30),
                                max_iter=50000, cv=5, random_state=RS), False, None),
    "Huber": (HuberRegressor(max_iter=5000), False,
              {"model__alpha": [3, 10, 30, 100], "model__epsilon": [1.35, 1.6, 2.0]}),
    "Đa thức bậc 2 + Ridge": (RidgeCV(alphas=np.logspace(-1, 3, 60)), True, None),
}
mo_hinh, tham_so = {}, {}
for ten, (uoc_luong, da_thuc, luoi) in cau_hinh.items():
    pipe = Pipeline([("prep", tao_tien_xu_ly(X, da_thuc)), ("model", uoc_luong)])
    if luoi:
        gs = GridSearchCV(pipe, luoi, cv=cv, scoring="neg_root_mean_squared_error", n_jobs=-1).fit(X, y)
        pipe = gs.best_estimator_
        tham_so[ten] = {k.replace("model__", ""): v for k, v in gs.best_params_.items()}
    oof[ten] = cross_val_predict(pipe, X, y, cv=cv, n_jobs=-1)
    mo_hinh[ten] = pipe.fit(X, y)
    print(f"{ten:24s} RMSE log ngoài-fold = {chi_so(y, oof[ten])['RMSE log']:.4f}")

for ten in ["Ridge", "Lasso", "ElasticNet", "Đa thức bậc 2 + Ridge"]:
    m = mo_hinh[ten].named_steps["model"]
    tham_so[ten] = {"alpha": round(float(m.alpha_), 5)} | ({"l1_ratio": m.l1_ratio_} if ten == "ElasticNet" else {})
print("Siêu tham số chọn được:", tham_so)
""")

md(r"""
## Bước 7: So sánh bằng kiểm định chéo và chọn mô hình

Mỗi mô hình được chấm trên 5 fold (sai số trên **phần kiểm định** của từng fold). Bảng ghi cả sai số trên **phần học** (fit lại trên toàn tập train) để xem mô hình có quá khớp không: phần học thấp hơn nhiều so với phần kiểm định là dấu hiệu quá khớp.
""")
code(r"""
du_doan_hoc = {"Mốc: đơn giá khu × diện tích": moc.predict(X), "OLS rút gọn (14 biến)": ols.predict(Z).values}
du_doan_hoc |= {k: m.predict(X) for k, m in mo_hinh.items()}
dong = []
for ten, p in oof.items():
    f = [chi_so(y.iloc[va], p[va])["RMSE log"] for _, va in folds]
    c = chi_so(y, p)
    dong.append({"Mô hình": ten, "RMSE log CV": np.mean(f), "Độ lệch chuẩn qua 5 fold": np.std(f),
                 "RMSE log phần học": chi_so(y, du_doan_hoc[ten])["RMSE log"],
                 "MAPE CV (%)": c["MAPE (%)"], "MAE CV (USD)": c["MAE (USD)"], "Trong ±10% (%)": c["Trong ±10% (%)"]})
bang_cv = pd.DataFrame(dong).set_index("Mô hình").sort_values("RMSE log CV")
bang_cv.to_csv(KQ / "so_sanh_cv.csv", encoding="utf-8-sig")
CHON = bang_cv.drop(index=["Mốc: đơn giá khu × diện tích", "OLS rút gọn (14 biến)"]).index[0]
print("Mô hình được chọn (RMSE log CV thấp nhất):", CHON)
bang_cv.style.format({"RMSE log CV": "{:.4f}", "Độ lệch chuẩn qua 5 fold": "{:.4f}", "RMSE log phần học": "{:.4f}",
                      "MAPE CV (%)": "{:.2f}", "MAE CV (USD)": "{:,.0f}", "Trong ±10% (%)": "{:.1f}"})
""")
code(r"""
thu_tu = list(bang_cv.index)
f_rmse = {t: [chi_so(y.iloc[va], oof[t][va])["RMSE log"] for _, va in folds] for t in thu_tu}
fig, ax = plt.subplots(figsize=(10, 4.5))
ax.boxplot([f_rmse[t] for t in thu_tu], vert=False)
ax.set_yticks(range(1, len(thu_tu) + 1), thu_tu); ax.invert_yaxis()
ax.set_xlabel("RMSE log trên từng fold"); ax.set_title("Sai số kiểm định chéo 5-fold (tập train)")
plt.tight_layout(); luu_hinh("05_so_sanh_cv"); plt.show()
""")

md(r"""
**Nhận xét.**
- Mọi mô hình hồi quy dùng toàn bộ biến đều tốt hơn mốc rất xa: RMSE log CV khoảng 0,113–0,120, so với 0,229 của mốc. Nói cách khác, sai số giảm khoảng một nửa.
- **OLS đầy đủ** có sai số phần học thấp nhất (0,098) nhưng sai số kiểm định cao nhất trong nhóm dùng toàn bộ biến (0,120). Đây là dấu hiệu **quá khớp** do khoảng 290 cột có đa cộng tuyến. Thêm phạt (Ridge, Lasso, ElasticNet) đưa sai số kiểm định về khoảng 0,114–0,115. Lasso đạt cùng độ chính xác mà chỉ giữ khoảng 135 hệ số khác 0.
- **Huber** có RMSE log CV thấp nhất (0,1130) nên được chọn. Lý do: phần dư có đuôi dày (một nhóm nhỏ giao dịch bán rẻ bất thường), Huber chỉ phạt tuyến tính các sai số lớn nên ít bị các căn này kéo lệch hệ số.
- **Đa thức bậc 2** không cải thiện. Quan hệ giữa log(giá) và các biến (đã lấy log) vốn đã gần tuyến tính.
- **OLS rút gọn 14 biến** kém hơn khoảng 23% về RMSE log nhưng dễ diễn giải. Mô hình này được dùng ở Bước 9 để đọc hệ số.
""")

md(r"""
### 7.1 Chọn siêu tham số: đường cong sai số theo độ mạnh của phạt

Với Ridge, Lasso và Huber, vẽ RMSE log trên phần học và phần kiểm định (5-fold) theo α:
- **α nhỏ:** mô hình gần OLS, khớp sát dữ liệu học, sai số kiểm định cao hơn (quá khớp).
- **α lớn:** hệ số bị co quá mạnh, cả hai sai số cùng tăng (chưa khớp).

α tốt nhất nằm ở đáy đường kiểm định.
""")
code(r"""
duong = {
    "Ridge": (Ridge(), np.logspace(-2, 3.5, 15)),
    "Lasso": (Lasso(max_iter=50000), np.logspace(-5, -1, 13)),
    "Huber": (HuberRegressor(max_iter=5000, epsilon=tham_so["Huber"]["epsilon"]), np.logspace(-1, 3, 9)),
}
fig, ax = plt.subplots(1, 3, figsize=(16, 4))
alpha_tot = {}
for a, (ten, (m, luoi)) in zip(ax, duong.items()):
    hoc, kd = validation_curve(Pipeline([("prep", tao_tien_xu_ly(X)), ("model", m)]), X, y,
                               param_name="model__alpha", param_range=luoi, cv=cv,
                               scoring="neg_root_mean_squared_error", n_jobs=-1)
    a.semilogx(luoi, -hoc.mean(1), "o-", label="Phần học"); a.semilogx(luoi, -kd.mean(1), "o-", label="Phần kiểm định")
    alpha_tot[ten] = float(luoi[np.argmax(kd.mean(1))])
    a.axvline(alpha_tot[ten], color="gray", ls="--"); a.set_title(f"{ten}: α tốt nhất ≈ {alpha_tot[ten]:.3g}")
    a.set_xlabel("α (độ mạnh của phạt)"); a.set_ylabel("RMSE log"); a.legend()
plt.tight_layout(); luu_hinh("06_duong_cong_alpha"); plt.show()
""")

# ---------------------------------------------------------------- PHẦN B
md("# PHẦN B – ĐÁNH GIÁ SÂU VÀ ỨNG DỤNG MÔ HÌNH CUỐI")
md(r"""
## Bước 8: Chấm một lần trên tập test giữ riêng

Tập test (585 căn) chưa được dùng ở bước nào trước đây. Bảng dưới chấm **mọi mô hình** để đối chiếu thứ hạng với kiểm định chéo. Mô hình đã được chọn từ Bước 7 và **không chọn lại** theo kết quả test.
""")
code(r"""
du_doan_test = {"Mốc: đơn giá khu × diện tích": moc.predict(X_test), "OLS rút gọn (14 biến)": ols.predict(Z_test).values}
du_doan_test |= {k: m.predict(X_test) for k, m in mo_hinh.items()}
bang_test = pd.DataFrame({k: chi_so(y_test, p) for k, p in du_doan_test.items()}).T
bang_test["Số hệ số ≠ 0"] = pd.Series({"OLS rút gọn (14 biến)": 14} | {
    k: int((m.named_steps["model"].coef_ != 0).sum()) for k, m in mo_hinh.items()})
bang_test["Hạng CV"] = bang_cv["RMSE log CV"].rank().astype(int)
bang_test["Hạng test"] = bang_test["RMSE log"].rank().astype(int)
bang_test = bang_test.loc[bang_cv.index]
bang_test.index.name = "Mô hình"
bang_test.to_csv(KQ / "so_sanh_test.csv", encoding="utf-8-sig")
bang_test.style.format({"RMSE log": "{:.4f}", "R² (log)": "{:.4f}", "MAE (USD)": "{:,.0f}", "RMSE (USD)": "{:,.0f}",
                        "MAPE (%)": "{:.2f}", "MdAPE (%)": "{:.2f}", "Trong ±10% (%)": "{:.1f}",
                        "Trong ±20% (%)": "{:.1f}", "Số hệ số ≠ 0": "{:.0f}"})
""")

md(r"""
**Nhận xét.** Thứ hạng trên tập test gần như trùng với thứ hạng kiểm định chéo: 6/8 mô hình giữ nguyên hạng, chỉ OLS đầy đủ và đa thức bậc 2 đổi chỗ cho nhau. Như vậy việc chọn mô hình bằng kiểm định chéo là đáng tin. RMSE log trên test (0,102) thấp hơn CV (0,113) vì mô hình cuối được fit trên toàn bộ tập train, và 585 căn test tình cờ ít ca khó hơn. Điều cần so là **thứ hạng**, không phải giá trị tuyệt đối.
""")

md(r"""
### 8.1 Độ tin cậy của con số: khoảng tin cậy 95% bootstrap

585 căn test chỉ là một mẫu. Lấy mẫu lại có hoàn lại 2.000 lần để có **KTC 95%** cho từng chỉ số của mô hình được chọn và của mốc.
""")
code(r"""
MOC = "Mốc: đơn giá khu × diện tích"
p_chon, p_moc = du_doan_test[CHON], du_doan_test[MOC]
ktc = []
for ten, p in [(CHON, p_chon), (MOC, p_moc)]:
    k = ktc_bootstrap(y_test, p)
    k.insert(0, "Giá trị", pd.Series(chi_so(y_test, p)))
    k.insert(0, "Mô hình", ten); ktc.append(k)
ktc = pd.concat(ktc).rename_axis("Chỉ số").reset_index().set_index(["Mô hình", "Chỉ số"])
ktc.to_csv(KQ / "ktc_test.csv", encoding="utf-8-sig")
ktc.round(4)
""")

md(r"""
### 8.2 So sánh cặp trên cùng các căn test

Hai mô hình được chấm trên **cùng một căn**. Bootstrap chênh lệch (mô hình − mốc) trên cùng các căn được lấy mẫu sẽ chặt hơn so sánh hai KTC riêng lẻ. Nếu KTC của chênh lệch **không chứa 0** thì khác biệt có ý nghĩa ở mức 5%.

So sánh với mốc, và với các mô hình hồi quy còn lại:
""")
code(r"""
cap = []
for doi in [MOC] + [t for t in bang_cv.index if t not in (CHON, MOC)]:
    k = ktc_bootstrap(y_test, p_chon, p_moc=du_doan_test[doi])
    d = {a: chi_so(y_test, p_chon)[a] - chi_so(y_test, du_doan_test[doi])[a] for a in ["RMSE log", "MAPE (%)", "MAE (USD)"]}
    for a in d:
        lo, hi = k.loc[a]
        cap.append({"So với": doi, "Chỉ số": a, "Chênh (chọn − đối)": d[a], "KTC 95% dưới": lo, "KTC 95% trên": hi,
                    "Kết luận": f"{CHON} tốt hơn" if hi < 0 else (f"{CHON} kém hơn" if lo > 0 else "chưa đủ bằng chứng")})
cap = pd.DataFrame(cap)
cap.to_csv(KQ / "so_sanh_cap.csv", index=False, encoding="utf-8-sig")
cap[cap["Chỉ số"] == "RMSE log"].round(4)
""")

md(r"""
**Nhận xét.**
- So với **mốc**, Huber giảm RMSE log 0,111 (KTC 95% −0,130 đến −0,093) và MAPE khoảng 9,5 điểm %. KTC không chứa 0, nên **mô hình hồi quy tốt hơn mốc một cách có ý nghĩa**.
- So với **Ridge**, chênh lệch rất nhỏ (−0,002) và KTC chứa 0, nên **chưa đủ bằng chứng** Huber tốt hơn Ridge. So với Lasso, ElasticNet, OLS và đa thức, Huber tốt hơn có ý nghĩa nhưng mức chênh chỉ khoảng 0,003–0,005 RMSE log.
- Kết luận thực tế: các mô hình hồi quy tuyến tính có phạt cho kết quả rất gần nhau. Huber được giữ vì đứng đầu ở cả CV, test và CV lặp. Ridge là phương án đối chứng gần như tương đương.
""")

md(r"""
### 8.3 Kiểm định chéo lặp (5-fold × 3 lần)

Thêm một bằng chứng không phụ thuộc vào một lần chia: lặp kiểm định chéo 5-fold ba lần với ba cách xáo trộn khác nhau trên tập train (15 lần chấm). Siêu tham số giữ như đã chọn.
""")
code(r"""
lap = {}
ung_vien = {MOC: BaselineGiaKhuVuc(), "Ridge": mo_hinh["Ridge"], "Lasso": mo_hinh["Lasso"], CHON: mo_hinh[CHON]}
for ten, m in ung_vien.items():
    f = []
    for r in range(3):
        kf = KFold(5, shuffle=True, random_state=100 + r)
        p = cross_val_predict(clone(m), X, y, cv=kf, n_jobs=-1)
        f += [chi_so(y.iloc[va], p[va]) for _, va in kf.split(X)]
    f = pd.DataFrame(f)
    lap[ten] = {"RMSE log TB": f["RMSE log"].mean(), "RMSE log ĐLC": f["RMSE log"].std(),
                "MAPE TB (%)": f["MAPE (%)"].mean(), "MAE TB (USD)": f["MAE (USD)"].mean()}
cv_lap = pd.DataFrame(lap).T.sort_values("RMSE log TB")
cv_lap.to_csv(KQ / "cv_lap.csv", encoding="utf-8-sig")
cv_lap.round(4)
""")

md("Trên 15 lần chấm, thứ tự vẫn là Huber < Ridge < Lasso, còn mốc kém gấp đôi. Kết quả không phụ thuộc vào một lần chia dữ liệu.")

md(r"""
## Bước 9: Kiểm tra giả định và diễn giải hệ số

### 9.1 Bảng hệ số OLS rút gọn

Vì biến phụ thuộc là log(giá), khi một biến tăng 1 đơn vị (các biến khác giữ nguyên) thì giá thay đổi khoảng $(e^{\beta}-1)\times 100\%$. Với biến đã lấy log như `log(Gr Liv Area)`, β là **độ co giãn**: diện tích tăng 1% thì giá tăng khoảng β%.
""")
code(r"""
he_so = pd.DataFrame({"Hệ số β": ols.params, "Sai số chuẩn HC3": ols.bse, "p-value": ols.pvalues,
                      "% thay đổi giá": (np.exp(ols.params) - 1) * 100}).drop("const")
he_so["VIF"] = [variance_inflation_factor(Z.values, i) for i in range(1, Z.shape[1])]
he_so.round(4).to_csv(KQ / "he_so_ols_rut_gon.csv", encoding="utf-8-sig")
bp = het_breuschpagan(sm.OLS(y, Z).fit().resid, Z)
print(f"Breusch–Pagan: LM = {bp[0]:.1f}, p-value = {bp[1]:.2e}  -> "
      f"{'bác bỏ' if bp[1] < 0.05 else 'không bác bỏ'} giả định phương sai sai số không đổi")
print(f"VIF lớn nhất = {he_so['VIF'].max():.2f}")
he_so.style.format({"Hệ số β": "{:.4f}", "Sai số chuẩn HC3": "{:.4f}", "p-value": "{:.4f}",
                    "% thay đổi giá": "{:+.2f}", "VIF": "{:.2f}"})
""")
md(r"""
- **Breusch–Pagan** kiểm tra giả định phương sai sai số không đổi. Khi giả định này bị bác bỏ, sai số chuẩn OLS thông thường không còn đúng, nên bảng dùng **sai số chuẩn bền vững HC3** (White) để tính p-value.
- **VIF** (hệ số phóng đại phương sai) dưới 5 nghĩa là không có đa cộng tuyến nghiêm trọng giữa 14 biến của mô hình rút gọn. Mô hình đầy đủ ~290 cột thì có đa cộng tuyến, đó là chỗ Ridge/Lasso phát huy tác dụng.
""")

md(r"""
**Đọc hệ số.** Mỗi hệ số là **mức chênh của giá ước lượng khi giữ cố định các biến khác trong mô hình**, không phải tác động nhân quả (12/14 biến có ý nghĩa ở mức 1% với sai số chuẩn HC3):
- Diện tích ở lớn hơn 1% gắn với giá ước lượng cao hơn khoảng **0,34%**; diện tích lô đất lớn hơn 1% gắn với giá cao hơn khoảng **0,12%**.
- Mỗi bậc **chất lượng tổng thể** cao hơn (thang 1–10) gắn với giá ước lượng cao hơn khoảng **9,7%**; mỗi bậc **tình trạng** cao hơn gắn với giá cao hơn khoảng **5,0%**.
- Nhà cũ hơn một năm gắn với giá thấp hơn khoảng **0,3%**. Số năm từ lần cải tạo (`Remod Age`) **không có ý nghĩa** (p = 0,27) khi đã biết tuổi nhà và chất lượng.
- Thêm một phòng tắm / một chỗ gara / một lò sưởi gắn với giá cao hơn khoảng **4,2% / 4,3% / 5,2%**. Có điều hòa trung tâm: cao hơn khoảng **6,4%**. Bếp tốt/xuất sắc: cao hơn khoảng **3,7%**.
- Giao dịch **bất thường** (`Abnorml`: bán tịch biên, bán gấp) có giá thấp hơn khoảng **9,7%** so với căn có cùng các đặc điểm khác.
- Nhà ở **khu thương mại** (MS Zoning C) rẻ hơn khoảng 12%, nhưng chỉ có ý nghĩa ở mức 10% (p = 0,06) vì loại nhà này rất ít.

Các con số này khớp với trực giác thị trường. Đây là ưu điểm của hồi quy tuyến tính so với các mô hình hộp đen.
""")

md("### 9.2 Chẩn đoán phần dư của mô hình được chọn (tập test)")
code(r"""
du = y_test.values - p_chon
fig, ax = plt.subplots(1, 3, figsize=(17, 4.5))
ax[0].scatter(p_chon, du, s=6, alpha=0.5); ax[0].axhline(0, color="r", ls="--")
ax[0].set_xlabel("log(giá) dự đoán"); ax[0].set_ylabel("Phần dư (log)"); ax[0].set_title("Phần dư theo dự đoán")
st.probplot(du, dist="norm", plot=ax[1]); ax[1].set_title("Q-Q plot phần dư")
ax[2].scatter(np.exp(y_test) / 1000, np.exp(p_chon) / 1000, s=6, alpha=0.5)
gh = [np.exp(y_test).min() / 1000, np.exp(y_test).max() / 1000]; ax[2].plot(gh, gh, "r--")
ax[2].set_xlabel("Giá thực tế (nghìn USD)"); ax[2].set_ylabel("Giá dự đoán (nghìn USD)"); ax[2].set_title(f"{CHON}: dự đoán vs thực tế")
plt.tight_layout(); luu_hinh("07_chan_doan_phan_du"); plt.show()
print(f"Trung bình phần dư {du.mean():+.4f} | skew {st.skew(du):.2f} | độ nhọn dư {st.kurtosis(du):.2f} (chuẩn = 0)")
""")
md("### 9.3 Mô hình có lệch theo mức giá không? (sai lệch có dấu theo 5 nhóm giá thực tế)")
code(r"""
t = pd.DataFrame({"thuc": np.exp(y_test.values), "du": np.exp(p_chon)})
t["lech_pt"] = 100 * (t["du"] - t["thuc"]) / t["thuc"]
t["nhom"] = pd.qcut(t["thuc"], 5, labels=["Rẻ nhất 20%", "20–40%", "40–60%", "60–80%", "Đắt nhất 20%"])
lech = t.groupby("nhom", observed=True)["lech_pt"].agg(["mean", "median", lambda s: s.abs().mean(), "size"])
lech.columns = ["Lệch TB (%)", "Lệch trung vị (%)", "MAPE (%)", "Số căn"]
fig, ax = plt.subplots(figsize=(8, 3.8))
ax.bar(lech.index.astype(str), lech["Lệch TB (%)"], color=np.where(lech["Lệch TB (%)"] > 0, "#C44E52", "#4C72B0"))
ax.axhline(0, color="k", lw=0.8); ax.set_ylabel("Dự đoán − thực tế (%)"); ax.set_title("Sai lệch có dấu theo nhóm giá (tập test)")
plt.tight_layout(); luu_hinh("08_lech_theo_nhom_gia"); plt.show()
lech.round(2)
""")
md("""
Dương nghĩa là mô hình **định giá cao hơn** giá bán thật, âm là thấp hơn. Mọi mô hình hồi quy đều có xu hướng **co về trung bình**: định giá hơi cao các căn rẻ nhất và hơi thấp các căn đắt nhất. Mức lệch ở mỗi nhóm cần nhỏ so với MAPE của nhóm đó.
""")

md(r"""
## Bước 10: Khoảng dự đoán 80%

Một con số đơn lẻ không cho biết mô hình chắc chắn đến đâu. Khoảng dự đoán được dựng từ **phần dư ngoài-fold** của mô hình được chọn trên tập train (không nhìn tập test):

$$[\hat y\, e^{q_{10}},\ \hat y\, e^{q_{90}}]$$

với $q_{10}, q_{90}$ là phân vị 10% và 90% của phần dư log. Nếu khoảng đúng, khoảng **80%** số căn test phải nằm trong khoảng của mình. Kiểm định nhị thức cho biết độ phủ đo được có khác 80% một cách có ý nghĩa hay không.
""")
code(r"""
du_oof = y.values - oof[CHON]
q_duoi, q_tren = np.quantile(du_oof, [0.10, 0.90])
duoi, tren = khoang_du_doan(p_chon, q_duoi, q_tren)
gia_test = np.exp(y_test.values)
trong = (gia_test >= duoi) & (gia_test <= tren)
nt = st.binomtest(int(trong.sum()), len(trong), 0.8)
print(f"Phân vị phần dư: q10 = {q_duoi:+.4f}, q90 = {q_tren:+.4f} -> khoảng = dự đoán × [{np.exp(q_duoi):.3f}; {np.exp(q_tren):.3f}]")
print(f"Độ phủ trên test: {trong.sum()}/{len(trong)} căn = {100 * trong.mean():.1f}% "
      f"(KTC 95% {100 * nt.proportion_ci().low:.1f}–{100 * nt.proportion_ci().high:.1f}%, kiểm định nhị thức p = {nt.pvalue:.3f})")
print(f"Độ rộng trung vị của khoảng: {np.median(tren - duoi):,.0f} USD")
""")

md(r"""
**Nhận xét.** Độ phủ đo được rất sát mức 80% danh nghĩa (kiểm định nhị thức không bác bỏ). Khoảng có dạng **giá dự đoán −10,5% đến +11,5%**, nghĩa là với căn nhà khoảng 160.000 USD, khoảng 80% rộng khoảng 35.000 USD. Khoảng này có cùng độ rộng tương đối cho mọi căn. Thực tế các căn bất thường khó đoán hơn, nên khoảng của chúng lẽ ra phải rộng hơn. Đây là một hạn chế.
""")

md(r"""
### 10.1 Độ phủ theo nhóm

Độ phủ chung 81,9% có thể che giấu nhóm bị phủ thiếu. Tách độ phủ trên tập test theo nhóm giá thật, loại giao dịch và khu ít mẫu (dưới 50 căn trong train):
""")
code(r"""
khu_train = X["Neighborhood"].value_counts()
nhom = {
    "Nhóm giá thật": pd.qcut(gia_test, 5, labels=["Q1 (rẻ nhất)", "Q2", "Q3", "Q4", "Q5 (đắt nhất)"]),
    "Loại giao dịch": np.where(X_test["Sale Condition"] == "Normal", "Bình thường", "Không bình thường"),
    "Khu": np.where(X_test["Neighborhood"].map(khu_train) < 50, "Khu < 50 căn train", "Khu ≥ 50 căn train"),
}
do_phu_nhom = pd.concat({ten: pd.Series(trong).groupby(np.asarray(g)).agg(["size", "mean"]) for ten, g in nhom.items()})
do_phu_nhom.columns = ["Số căn", "Độ phủ (%)"]
do_phu_nhom["Độ phủ (%)"] = (100 * do_phu_nhom["Độ phủ (%)"]).round(1)
do_phu_nhom.index.names = ["Cách chia", "Nhóm"]
do_phu_nhom.to_csv(KQ / "do_phu_theo_nhom.csv", encoding="utf-8-sig")
do_phu_nhom
""")
md(r"""
**Nhận xét.** Khoảng có cùng độ rộng tương đối nên **phủ thiếu ở nhóm khó**: nhóm 20% căn rẻ nhất chỉ được phủ 65,8% và giao dịch không bình thường 69,4%. Ngược lại các nhóm giữa và trên được phủ 84–89%, hơi rộng hơn cần thiết. Khu ít mẫu phủ 78,0%, gần mức danh nghĩa. Vì vậy với căn rẻ hoặc giao dịch bất thường, khoảng 80% trên web nên được hiểu là lạc quan. Hướng sửa là khoảng có độ rộng theo nhóm (hồi quy phân vị hoặc conformal theo nhóm).
""")

md(r"""
## Bước 11: Kiểm tra độ nhạy theo cách loại ngoại lai

Quyết định loại 5 căn > 4.000 sqft (Bước 2.4) có làm kết quả đẹp giả tạo không? Chạy lại toàn bộ (làm sạch → chia → fit mô hình được chọn với cùng siêu tham số) theo ba phương án:
1. **Chuẩn:** loại > 4.000 sqft.
2. **Không loại** gì.
3. **Loại > 4.000 sqft và chỉ giữ giao dịch bình thường** (`Sale Condition = Normal`, bỏ bán tịch biên, bán giữa người thân, nhà chưa hoàn thiện).

Mỗi phương án có tập test riêng, nên con số cho biết mức sai số **trên loại dữ liệu đó**, không so trực tiếp từng căn được.
""")
code(r"""
nhay = []
for ten_pa, kw in [("1. Chuẩn: loại > 4.000 sqft", {}), ("2. Không loại", {"nguong_dien_tich": None}),
                   ("3. Loại > 4.000 sqft + chỉ bán bình thường", {"chi_ban_binh_thuong": True})]:
    d = lam_sach(raw, **kw)
    a, b, c, e = chia_train_test(d)
    for ten_mh in [CHON, "Ridge"]:
        m = clone(mo_hinh[ten_mh]); m.set_params(prep=tao_tien_xu_ly(a)); m.fit(a, c)
        k = chi_so(e, m.predict(b))
        nhay.append({"Phương án": ten_pa, "Mô hình": ten_mh, "Số căn": len(d), "RMSE log test": k["RMSE log"],
                     "MAPE test (%)": k["MAPE (%)"], "MAE test (USD)": k["MAE (USD)"]})
nhay = pd.DataFrame(nhay)
nhay.to_csv(KQ / "do_nhay_ngoai_lai.csv", index=False, encoding="utf-8-sig")
nhay.round(4)
""")

md(r"""
**Nhận xét.**
- **Giữ 5 căn > 4.000 sqft** làm RMSE log test tăng từ 0,102 lên 0,130. Các căn lớn bán rẻ (nhà chưa hoàn thiện) kéo lệch đường hồi quy, ảnh hưởng tới cả những căn bình thường. Như vậy loại chúng là đúng khuyến nghị của tác giả bộ dữ liệu, không phải "làm đẹp" số liệu. Ngoài phạm vi ≤ 4.000 sqft, mô hình **không** nên được dùng.
- **Chỉ giữ giao dịch bình thường** giảm sai số thêm một chút (RMSE log 0,097, MAPE 6,7%). Lợi ích nhỏ và phải đánh đổi bằng việc mất 513 căn, vì vậy phương án chuẩn giữ mọi loại giao dịch. Mô hình vẫn có biến `Sale Condition` để phân biệt các loại giao dịch.
- Ở cả ba phương án, Huber và Ridge gần như ngang nhau.
""")

md(r"""
## Bước 11b: So sánh dữ liệu chưa làm sạch và đã làm sạch (chỉ để đối chiếu)

Phần này **không dùng để chọn mô hình**. Mô hình (Huber) và siêu tham số đã chọn ở Bước 6 được **giữ nguyên**. Câu hỏi duy nhất là: các bước làm sạch ở Bước 2 thay đổi kết quả của chính mô hình này bao nhiêu?

"Chưa làm sạch" nghĩa là dữ liệu gốc chỉ bỏ hai cột mã (`Order`, `PID`):
- không loại 5 căn > 4.000 sqft;
- không điền NA có nghĩa "không có" (NA được bộ điền khuyết trong pipeline xử lý như giá trị thiếu thông thường: trung vị hoặc giá trị phổ biến nhất);
- không tạo 5 biến tổng hợp; `MS SubClass` vẫn là số.

Cách chấm công bằng: **cùng 585 căn test** của Bước 3, chỉ thay đổi dữ liệu học. Ở các phương án giữ ngoại lai, 5 căn > 4.000 sqft được thêm vào tập train, tập test không đổi. Bảng thứ hai cho thấy kết quả khi mỗi bộ dữ liệu **tự chia train/test**, như cách so sánh thường gặp.
""")
code(r"""
lon_idx = raw.index[lon]
tho = raw.drop(columns=["Order", "PID"])                     # chưa làm sạch
chi_na = them_bien(tho)                                      # điền NA có nghĩa + biến tổng hợp, giữ ngoại lai
y_goc = np.log(raw["SalePrice"])

def chay_cung_test(du_lieu, idx_train):
    # Cùng mô hình, cùng siêu tham số; tiền xử lý học lại trên đúng tập train đưa vào
    a = du_lieu.loc[idx_train].drop(columns="SalePrice")
    b = du_lieu.loc[X_test.index].drop(columns="SalePrice")
    m = clone(mo_hinh[CHON]); m.set_params(prep=tao_tien_xu_ly(a)); m.fit(a, y_goc.loc[idx_train])
    return m.predict(b)

phuong_an = {
    "Chưa làm sạch": chay_cung_test(tho, X.index.union(lon_idx)),
    "Chỉ điền NA + biến tổng hợp (giữ ngoại lai)": chay_cung_test(chi_na, X.index.union(lon_idx)),
    "Chỉ loại 5 căn > 4.000 sqft": chay_cung_test(tho, X.index),
    "Làm sạch đầy đủ (dữ liệu của bài)": du_doan_test[CHON],
}
cot = ["RMSE log", "R² (log)", "MAE (USD)", "MAPE (%)", "Trong ±10% (%)"]
so_sanh_ls = pd.DataFrame({k: chi_so(y_test, p) for k, p in phuong_an.items()}).T[cot]
so_sanh_ls.insert(0, "Số căn train", [len(X) + len(lon_idx), len(X) + len(lon_idx), len(X), len(X)])
ktc_ls = ktc_bootstrap(y_test, phuong_an["Chưa làm sạch"], p_moc=du_doan_test[CHON]).loc[["RMSE log", "MAE (USD)", "MAPE (%)"]]
ktc_ls.insert(0, "Chênh (chưa − đã làm sạch)",
              [so_sanh_ls.loc["Chưa làm sạch", c] - so_sanh_ls.loc["Làm sạch đầy đủ (dữ liệu của bài)", c] for c in ktc_ls.index])
print(f"Cùng {len(X_test)} căn test, mô hình {CHON} với siêu tham số cố định:")
display(so_sanh_ls.round(4))
print("Chênh lệch cặp (chưa làm sạch − làm sạch đầy đủ), KTC 95% bootstrap:")
ktc_ls.round(4)
""")
code(r"""
# Mỗi bộ dữ liệu tự chia train/test (tập test khác nhau, không so được từng căn)
a, b, c, e = chia_train_test(tho)
m = clone(mo_hinh[CHON]); m.set_params(prep=tao_tien_xu_ly(a)); m.fit(a, c)
p_tho = m.predict(b)
lon_test = b.index.isin(lon_idx)
tu_chia = pd.DataFrame({
    "Chưa làm sạch (2.930 căn, tự chia)": chi_so(e, p_tho),
    "Chưa làm sạch, chấm bỏ căn > 4.000 sqft": chi_so(e[~lon_test], p_tho[~lon_test]),
    "Làm sạch đầy đủ (2.925 căn, chia của bài)": chi_so(y_test, du_doan_test[CHON])}).T[cot]
tu_chia.insert(0, "Số căn test", [len(e), int((~lon_test).sum()), len(y_test)])
print(f"Căn > 4.000 sqft rơi vào tập test khi tự chia dữ liệu thô: {int(lon_test.sum())}")
display(pd.DataFrame({"Diện tích ở (sqft)": b.loc[lon_test, "Gr Liv Area"], "Giá thật (USD)": np.exp(e[lon_test]).round(0),
                      "Giá dự đoán (USD)": np.exp(p_tho[lon_test]).round(0), "Sale Condition": b.loc[lon_test, "Sale Condition"]}))

ls_csv = pd.concat([so_sanh_ls.assign(**{"Cách chấm": f"Cùng {len(X_test)} căn test"}),
                    tu_chia.assign(**{"Cách chấm": "Mỗi bộ dữ liệu tự chia"})]).rename_axis("Phương án")
ls_csv.to_csv(KQ / "so_sanh_lam_sach.csv", encoding="utf-8-sig")
ktc_ls.to_csv(KQ / "so_sanh_lam_sach_ktc.csv", encoding="utf-8-sig")
tu_chia.round(4)
""")
code(r"""
# Hình đối chiếu: (1) dữ liệu trước làm sạch và 5 căn bị loại, (2) ô thiếu trước/sau, (3) sai số của Huber theo phương án
fig, ax = plt.subplot_mosaic([[0, 1], [2, 2]], figsize=(15, 10.5), height_ratios=[1, 0.9])
giu = ~raw.index.isin(lon_idx)
ax[0].scatter(raw.loc[giu, "Gr Liv Area"], raw.loc[giu, "SalePrice"] / 1000, s=7, alpha=0.35, color="#0B6E69",
              label=f"Giữ lại ({giu.sum():,} căn)".replace(",", "."))
ax[0].scatter(raw.loc[lon_idx, "Gr Liv Area"], raw.loc[lon_idx, "SalePrice"] / 1000, s=70, marker="X", color="#C0392B",
              label=f"Loại: > 4.000 sqft ({len(lon_idx)} căn)")
ax[0].axvline(4000, color="#C0392B", ls="--", lw=1)
ax[0].set(title="(1) Trước làm sạch: diện tích ở và giá bán", xlabel="Diện tích ở (sqft)", ylabel="Giá bán (nghìn USD)")
ax[0].legend(loc="upper left", fontsize=9)

thieu_truoc = tho.isna().sum().sort_values(ascending=False).head(10)[::-1]
thieu_sau = df.isna().sum().reindex(thieu_truoc.index)
vt = np.arange(len(thieu_truoc))
ax[1].barh(vt + 0.2, thieu_truoc, height=0.4, color="#C98A16", label=f"Trước: {tho.isna().sum().sum():,} ô thiếu".replace(",", "."))
ax[1].barh(vt - 0.2, thieu_sau, height=0.4, color="#0B6E69", label=f"Sau: {df.isna().sum().sum():,} ô thiếu".replace(",", "."))
for i in vt[thieu_sau.to_numpy() == 0]:
    ax[1].text(15, i - 0.2, "0", va="center", fontsize=8, color="#0B6E69")
ax[1].set_yticks(vt, thieu_truoc.index, fontsize=9)
ax[1].set(title="(2) Ô thiếu theo cột (10 cột nhiều nhất)", xlabel="Số ô thiếu")
ax[1].legend(loc="lower right", fontsize=9)

r = ls_csv.reset_index()
nhan = [f"{pa}  [{cach}]" for pa, cach in zip(r["Phương án"], r["Cách chấm"])][::-1]
mau_cot = ["#0B6E69" if "Làm sạch đầy đủ" in pa else "#C98A16" if pa.startswith("Chưa") else "#9FB8B4" for pa in r["Phương án"]][::-1]
ax[2].barh(nhan, r["RMSE log"][::-1], color=mau_cot)
for i, v in enumerate(r["RMSE log"][::-1]):
    ax[2].text(v + 0.001, i, f"{v:.4f}".replace(".", ","), va="center", fontsize=9)
ax[2].tick_params(axis="y", labelsize=9)
ax[2].set_xlim(0, r["RMSE log"].max() * 1.18)
ax[2].set(title=f"(3) RMSE log của {CHON} (thấp hơn là tốt hơn)", xlabel="RMSE log trên tập test")
plt.tight_layout(); luu_hinh("15_truoc_sau_lam_sach"); plt.show()
""")
md(r"""
**Nhận xét.**
- **Hình (1)–(2):** làm sạch chỉ bỏ 5 căn ngoài phạm vi (3 căn rất lớn nhưng bán rẻ) và đưa số ô thiếu từ 15.749 về 491 (chỉ còn `Lot Frontage`, được điền trung vị trong pipeline), vì phần lớn NA nghĩa là "không có" (không có hồ bơi, hẻm, hàng rào…).
- **Trên cùng 585 căn test, làm sạch hầu như không đổi sai số của Huber.** RMSE log chưa làm sạch là 0,1022 so với 0,1017 sau làm sạch đầy đủ; KTC 95% của chênh lệch (từ −0,0018 đến +0,0031) chứa 0, tương tự với MAE và MAPE. Lý do chính: Huber là hồi quy bền vững, giảm trọng số của các căn có phần dư lớn, nên 5 căn > 4.000 sqft trong tập học không kéo lệch mô hình nhiều. Bộ điền khuyết trong pipeline cũng xử lý được NA mà không làm hỏng mô hình.
- **Khi mỗi bộ dữ liệu tự chia, khoảng cách lớn hơn nhiều** (RMSE log 0,1306 so với 0,1017). Phần lớn chênh lệch đến từ **1 căn > 4.000 sqft rơi vào tập test**: căn 5.642 sqft bán 160.000 USD nhưng được dự đoán khoảng 906.000 USD. Bỏ căn này khi chấm, RMSE log còn 0,1093. Như vậy con số 0,130 ở Bước 11 chủ yếu phản ánh việc chấm trên một căn ngoài phạm vi, không phải mô hình học kém đi.
- **Vì sao vẫn làm sạch:** (1) loại căn > 4.000 sqft xác định rõ phạm vi dùng mô hình, đúng khuyến nghị của tác giả bộ dữ liệu; (2) NA được hiểu đúng nghĩa "không có" và các biến tổng hợp làm hệ số của OLS rút gọn (Bước 9) dễ diễn giải; (3) ứng dụng web tạo căn nhà theo đúng cấu trúc dữ liệu đã làm sạch. Kết quả này **không** thay đổi lựa chọn mô hình ở Bước 6.
""")

md(r"""
## Bước 11c: Chấm theo thời gian (học 2006–2009, chấm 2010)

Tập test ở Bước 8 được chia **ngẫu nhiên**, nên giao dịch của cả 5 năm đều có trong train. Phép đó phù hợp để so sánh mô hình, nhưng chưa cho biết mô hình dự đoán **giao dịch xảy ra sau** tốt đến đâu. Ở đây học trên mọi giao dịch 2006–2009 và chấm trên 341 giao dịch năm 2010 (tháng 1–7):
- Huber **dò lại siêu tham số** bằng CV chỉ trên dữ liệu 2006–2009 (cùng lưới ở Bước 6), Ridge tự chọn α trên cùng dữ liệu, mốc tính lại đơn giá theo khu.
- Khoảng 80% dựng lại từ phần dư ngoài-fold của dữ liệu 2006–2009.
""")
code(r"""
X_du, y_du = pd.concat([X, X_test]), pd.concat([y, y_test])
hoc = (X_du["Yr Sold"] <= 2009).to_numpy()
Xa, Xb, ya, yb = X_du[hoc], X_du[~hoc], y_du[hoc], y_du[~hoc]
cv_tg = KFold(5, shuffle=True, random_state=RS)

def lam_lai(ten):
    m = clone(mo_hinh[ten]); m.set_params(prep=tao_tien_xu_ly(Xa)); return m

luoi = cau_hinh[CHON][2] if CHON in cau_hinh else None
h_tg = (GridSearchCV(lam_lai(CHON), luoi, cv=cv_tg, scoring="neg_root_mean_squared_error", n_jobs=-1).fit(Xa, ya)
        .best_estimator_ if luoi else lam_lai(CHON).fit(Xa, ya))
du_doan_tg = {CHON: h_tg.predict(Xb), "Ridge": lam_lai("Ridge").fit(Xa, ya).predict(Xb),
              MOC: BaselineGiaKhuVuc().fit(Xa, ya).predict(Xb)}
qd_tg, qt_tg = np.quantile(ya - cross_val_predict(h_tg, Xa, ya, cv=cv_tg, n_jobs=-1), [0.10, 0.90])
gia_2010 = np.exp(yb.to_numpy())
cot = ["RMSE log", "R² (log)", "MAE (USD)", "MAPE (%)", "Trong ±10% (%)"]
tg = pd.DataFrame({k: chi_so(yb, p) for k, p in du_doan_tg.items()}).T[cot]
tg["Độ phủ khoảng 80% (%)"] = [100 * np.mean((gia_2010 >= np.exp(p + qd_tg)) & (gia_2010 <= np.exp(p + qt_tg)))
                               for p in du_doan_tg.values()]
tg.loc[f"{CHON} – chia ngẫu nhiên (Bước 8, tham chiếu)"] = [chi_so(y_test, p_chon)[c] for c in cot] + [100 * trong.mean()]
print(f"Học {len(Xa)} giao dịch 2006–2009, chấm {len(Xb)} giao dịch 2010 | siêu tham số {CHON}: "
      f"{ {k.replace('model__', ''): v for k, v in h_tg.get_params().items() if k in ('model__alpha', 'model__epsilon')} }")
display(tg.round(4))
binh_thuong = (Xb["Sale Condition"] == "Normal").to_numpy()
print(f"{CHON} trên 2010 theo loại giao dịch: bình thường {binh_thuong.sum()} căn RMSE log = "
      f"{chi_so(yb[binh_thuong], du_doan_tg[CHON][binh_thuong])['RMSE log']:.4f} | không bình thường {(~binh_thuong).sum()} căn "
      f"RMSE log = {chi_so(yb[~binh_thuong], du_doan_tg[CHON][~binh_thuong])['RMSE log']:.4f}")
nam_2010 = (X_test["Yr Sold"] == 2010).to_numpy()
print(f"Tham chiếu chia ngẫu nhiên: căn 2010 trong test ({nam_2010.sum()} căn) RMSE log = "
      f"{chi_so(y_test[nam_2010], p_chon[nam_2010])['RMSE log']:.4f}, các năm khác = {chi_so(y_test[~nam_2010], p_chon[~nam_2010])['RMSE log']:.4f}")
ktc_tg = pd.concat({f"{CHON} − Ridge": ktc_bootstrap(yb, du_doan_tg[CHON], p_moc=du_doan_tg["Ridge"]),
                    f"{CHON} − mốc": ktc_bootstrap(yb, du_doan_tg[CHON], p_moc=du_doan_tg[MOC])}).loc[
    (slice(None), ["RMSE log", "MAE (USD)", "MAPE (%)"]), :]
tg.to_csv(KQ / "cham_theo_thoi_gian.csv", encoding="utf-8-sig")
ktc_tg.to_csv(KQ / "cham_theo_thoi_gian_ktc.csv", encoding="utf-8-sig")
print("Chênh lệch cặp trên 341 căn 2010, KTC 95% bootstrap:")
ktc_tg.round(4)
""")
md(r"""
**Nhận xét.**
- Trên giao dịch 2010, sai số của Huber tăng từ RMSE log 0,102 (chia ngẫu nhiên) lên **0,145**, MAPE từ 7,2% lên **9,7%**, và khoảng 80% chỉ phủ **73,0%**. Đây là con số thận trọng hơn cho câu hỏi "định giá giao dịch đến sau".
- Phần lớn mức tăng đến từ **giao dịch không bình thường**: 40 căn này có RMSE log 0,332, còn 301 giao dịch bình thường có RMSE log **0,096**, ngang chia ngẫu nhiên. Ngay trong phép chia ngẫu nhiên, các căn 2010 cũng khó hơn (RMSE log 0,120 so với 0,099). Vì vậy thời gian không làm mô hình kém đi nhiều với giao dịch bình thường; điểm yếu là nhóm giao dịch đặc biệt.
- Thứ tự giữ nguyên: Huber và Ridge ngang nhau theo RMSE log (KTC 95% của chênh lệch chứa 0), Huber có MAE thấp hơn một chút (KTC không chứa 0). Cả hai tốt hơn mốc rất rõ.
- Phép thử này chỉ kéo dài 1 năm trong cùng giai đoạn 2006–2010; nó **không** kiểm chứng giá ở thời điểm hiện tại. Muốn vậy cần giao dịch Ames gần đây có giá bán và đặc điểm căn nhà.
""")

md(r"""
## Bước 11d: Sai số khi chỉ nhập 16 trường của form web

Bước 8 chấm mô hình trên **dữ liệu đầy đủ 80 cột**. Ứng dụng web chỉ cho nhập 16 trường; các cột còn lại lấy theo căn nhà điển hình của tập train (`tao_can_nha`), ngày bán cố định 6/2010. Để biết sai số thật của luồng web:
- lấy các giao dịch test nhập được trên form (bếp, điều kiện bán, khu có trong danh sách chọn), chỉ giữ 16 trường, cắt số về giới hạn của form;
- dự đoán qua đúng `tao_can_nha` + mô hình đã lưu như API (`du_doan_qua_form`), rồi so với giá thật.

Khoảng 80% của Bước 10 dựng từ phần dư của dữ liệu đầy đủ nên có thể quá hẹp cho luồng form. Vì vậy dựng thêm **khoảng 80% riêng cho form** từ phần dư ngoài-fold của luồng form trên tập train (5 fold: mô hình và căn mẫu học trên 4 fold, dự đoán fold còn lại qua form). Tập test không được dùng để dựng khoảng.
""")
code(r"""
mau = can_nha_mau(X)
nhap = nhap_duoc_tren_form(X_test, khu_train.index).to_numpy()
Xn, yn = X_test[nhap], y_test[nhap]
gia_n = np.exp(yn.to_numpy())
p_day_du = mo_hinh[CHON].predict(Xn)
p_form = du_doan_qua_form(mo_hinh[CHON], mau, Xn)
p_form_ngay = du_doan_qua_form(mo_hinh[CHON], mau, Xn, ngay_ban_that=True)

du_form = []
for a, b in KFold(5, shuffle=True, random_state=RS).split(X):
    Xa_f, Xb_f = X.iloc[a], X.iloc[b]
    m = clone(mo_hinh[CHON]); m.set_params(prep=tao_tien_xu_ly(Xa_f)); m.fit(Xa_f, y.iloc[a])
    ok = nhap_duoc_tren_form(Xb_f, khu_train.index).to_numpy()
    du_form.append(y.iloc[b].to_numpy()[ok] - du_doan_qua_form(m, can_nha_mau(Xa_f), Xb_f[ok]))
q_duoi_form, q_tren_form = np.quantile(np.concatenate(du_form), [0.10, 0.90])

phu = lambda p, a, b: 100 * np.mean((gia_n >= np.exp(p + a)) & (gia_n <= np.exp(p + b)))
form_web = pd.DataFrame({
    "Dữ liệu đầy đủ 80 cột (như Bước 8)": chi_so(yn, p_day_du),
    "Form web: 16 trường, ngày bán 6/2010 (như API)": chi_so(yn, p_form),
    "Form web + ngày bán thật": chi_so(yn, p_form_ngay)}).T[cot]
form_web["Độ phủ khoảng 80% của Bước 10 (%)"] = [phu(p, q_duoi, q_tren) for p in (p_day_du, p_form, p_form_ngay)]
form_web["Độ phủ khoảng 80% riêng cho form (%)"] = [np.nan, phu(p_form, q_duoi_form, q_tren_form),
                                                    phu(p_form_ngay, q_duoi_form, q_tren_form)]
print(f"Nhập được trên form: {nhap.sum()}/{len(X_test)} căn test "
      f"(bỏ {len(X_test) - nhap.sum()} căn có bếp 'Po' hoặc điều kiện bán AdjLand/Alloca không có trên form)")
print(f"Khoảng 80% riêng cho form: dự đoán × [{np.exp(q_duoi_form):.3f}; {np.exp(q_tren_form):.3f}] "
      f"(Bước 10: × [{np.exp(q_duoi):.3f}; {np.exp(q_tren):.3f}])")
print(f"Form lệch so với giá thật: trung bình {100 * (np.exp(np.mean(p_form - yn)) - 1):+.1f}%, "
      f"trung vị {100 * (np.exp(np.median(p_form - yn)) - 1):+.1f}%")
display(form_web.round(4))
ktc_form = ktc_bootstrap(yn, p_form, p_moc=p_day_du).loc[["RMSE log", "MAE (USD)", "MAPE (%)"]]
form_web.to_csv(KQ / "sai_so_form_web.csv", encoding="utf-8-sig")
print("Chênh lệch cặp (form web − dữ liệu đầy đủ), KTC 95% bootstrap:")
ktc_form.round(4)
""")
md(r"""
**Nhận xét.**
- Khi chỉ nhập 16 trường như trên web, sai số tăng rõ rệt: RMSE log từ 0,099 lên **0,146**, MAPE từ 7,0% lên **11,5%**, MAE từ khoảng 11.600 lên **18.600 USD**; chỉ 57,6% số căn sai trong ±10%. KTC 95% của chênh lệch không chứa 0. Vì vậy **MAPE 7,2% của Bước 8 không áp dụng cho kết quả nhập tay trên web**; con số đúng cho web là khoảng 11,5%.
- Form có xu hướng **định giá cao hơn** giá thật (trung vị khoảng +6%): các cột không hỏi (hoàn thiện hầm, gara, ngoại thất…) lấy theo căn điển hình, thường tốt hơn thực tế của căn rẻ hoặc cũ.
- Khoảng 80% của Bước 10 chỉ phủ **62,1%** giá thật khi đi qua form, quá hẹp. **Khoảng riêng cho form** (lệch về phía dưới vì form hay định giá cao) phủ **82,5%** trên tập test, đúng mức danh nghĩa. Khoảng này được lưu vào mô hình (`q_duoi_form`, `q_tren_form`) để web dùng.
- Dùng ngày bán thật thay cho 6/2010 không cải thiện, nên sai số đến từ các trường không hỏi, không phải từ ngày bán.
""")

md(r"""
## Bước 12: Nhóm biến nào quan trọng nhất?

Hệ số của mô hình ~290 cột khó đọc vì một khái niệm (ví dụ "diện tích") nằm rải trên nhiều cột tương quan nhau. Vì vậy đề tài đo **tầm quan trọng hoán vị theo nhóm**: xáo trộn đồng thời mọi cột của một nhóm trên tập test (phá vỡ quan hệ của nhóm đó với giá), rồi đo RMSE log tăng thêm bao nhiêu. Mỗi nhóm lặp 20 lần.
""")
code(r"""
tqt = hoan_vi_theo_nhom(mo_hinh[CHON], X_test, y_test)
tqt.to_csv(KQ / "tam_quan_trong_nhom.csv", encoding="utf-8-sig")
fig, ax = plt.subplots(figsize=(9, 4))
ax.barh(tqt.index[::-1], tqt["RMSE log tăng thêm"][::-1], xerr=tqt["Độ lệch chuẩn"][::-1], color="#55A868")
ax.set_xlabel("RMSE log tăng thêm khi xáo trộn nhóm"); ax.set_title(f"Tầm quan trọng hoán vị theo nhóm biến – {CHON}")
plt.tight_layout(); luu_hinh("09_tam_quan_trong_nhom"); plt.show()
tqt.round(4)
""")
code(r"""
# 15 hệ số lớn nhất của mô hình được chọn (biến đã chuẩn hóa / one-hot): cho thấy chiều tác động
ten_cot = mo_hinh[CHON].named_steps["prep"].get_feature_names_out()
hs = pd.Series(mo_hinh[CHON].named_steps["model"].coef_, index=ten_cot)
top = hs.sort_values(key=np.abs, ascending=False).head(15).sort_values()
fig, ax = plt.subplots(figsize=(8, 5))
ax.barh(top.index, top.values, color=np.where(top.values > 0, "#55A868", "#C44E52"))
ax.set_title(f"{CHON}: 15 hệ số lớn nhất (trên log giá)"); plt.tight_layout(); luu_hinh("10_he_so_lon_nhat"); plt.show()
""")

md(r"""
**Nhận xét.** Xáo trộn nhóm **diện tích** làm sai số tăng nhiều nhất (+0,151 RMSE log, tức gấp hơn 2 lần sai số gốc). Tiếp theo là **chất lượng, tình trạng** (+0,074), **tuổi nhà** (+0,053) và **vị trí** (+0,033). Thời điểm và điều kiện bán hầu như không đóng góp (+0,004): giá nhà Ames trong 2006–2010 khá ổn định, ít chịu ảnh hưởng của khủng hoảng 2008. Thứ tự này khớp với hệ số OLS rút gọn ở Bước 9 và với tương quan ở Bước 2.
""")

md(r"""
## Bước 13: Ví dụ đầu vào → đầu ra

**(a) Ba căn nhà giả định.** Người dùng chỉ nhập vài thông số chính; các cột còn lại lấy theo **căn nhà điển hình** của tập train (trung vị / giá trị phổ biến nhất), qua hàm `tao_can_nha`. Ứng dụng web dùng đúng hàm này.
""")
code(r"""
mau = can_nha_mau(X)
gia_dinh = {
    "Nhà nhỏ, cũ – Old Town": dict(khu="OldTown", dien_tich_o=1000, chat_luong=5, tinh_trang=6, nam_xay=1930,
                                   nam_cai_tao=1990, dien_tich_ham=700, cho_gara=1, phong_tam=1, dien_tich_dat=7000),
    "Nhà trung bình – North Ames": dict(khu="NAmes", dien_tich_o=1400, chat_luong=6, nam_xay=1965,
                                        dien_tich_ham=1100, cho_gara=2, phong_tam=1, phong_tam_nho=1),
    "Nhà lớn, mới – Northridge Heights": dict(khu="NridgHt", dien_tich_o=2400, hai_tang=True, chat_luong=9,
                                              nam_xay=2007, dien_tich_ham=1500, cho_gara=3, phong_tam=3,
                                              phong_tam_nho=1, dien_tich_dat=12000, bep="Ex", lo_suoi=1),
}
vd = []
for ten, tt in gia_dinh.items():
    p = mo_hinh[CHON].predict(tao_can_nha(mau, **tt))
    lo, hi = khoang_du_doan(p, q_duoi, q_tren)
    vd.append({"Căn": ten, "Diện tích ở (sqft)": tt["dien_tich_o"], "Chất lượng": tt["chat_luong"],
               "Năm xây": tt["nam_xay"], "Giá dự đoán (USD)": np.exp(p[0]), "Khoảng 80% (USD)": f"{lo[0]:,.0f} – {hi[0]:,.0f}"})
vd = pd.DataFrame(vd); vd.to_csv(KQ / "vi_du_can_gia_dinh.csv", index=False, encoding="utf-8-sig")
vd.style.format({"Giá dự đoán (USD)": "{:,.0f}"})
""")
md("**(b) Ba căn thật trong tập test:** sai lệch ít nhất, trung vị và nhiều nhất.")
code(r"""
kq_test = X_test[["Neighborhood", "Gr Liv Area", "Overall Qual", "Year Built", "Sale Condition"]].copy()
kq_test["Giá thực (USD)"] = gia_test
kq_test["Giá dự đoán (USD)"] = np.exp(p_chon)
kq_test["Khoảng 80% dưới"], kq_test["Khoảng 80% trên"] = duoi, tren
kq_test["Sai lệch (%)"] = 100 * (kq_test["Giá dự đoán (USD)"] - gia_test) / gia_test
kq_test["Trong khoảng 80%"] = trong
kq_test.round(2).to_csv(KQ / "du_doan_tap_test.csv", encoding="utf-8-sig")
s = kq_test["Sai lệch (%)"].abs().sort_values()
ba_can = kq_test.loc[[s.index[0], s.index[len(s) // 2], s.index[-1]]]
ba_can.insert(0, "Trường hợp", ["Lệch ít nhất", "Lệch trung vị", "Lệch nhiều nhất"])
ba_can.style.format({"Giá thực (USD)": "{:,.0f}", "Giá dự đoán (USD)": "{:,.0f}", "Khoảng 80% dưới": "{:,.0f}",
                     "Khoảng 80% trên": "{:,.0f}", "Sai lệch (%)": "{:+.1f}"})
""")
md("""
Căn lệch nhiều nhất thường là giao dịch **không bình thường** (`Abnorml` = bán tịch biên / bán gấp, `Partial` = nhà mới chưa hoàn thiện, `Family` = bán giữa người thân). Giá của các giao dịch này không phản ánh giá trị thị trường của căn nhà. Đây là giới hạn của mọi mô hình học từ đặc điểm căn nhà.
""")

md(r"""
## Bước 14: Quy đổi giá về hiện tại (tham khảo) và lưu mô hình

Mô hình học từ giá bán **2006–2010**. Để người dùng hình dung giá hiện nay, ứng dụng web nhân giá dự đoán với hệ số tăng của **chỉ số giá nhà FHFA vùng Ames** (FRED, chuỗi ATNHPIUS11180Q) từ quý bán tới quý mới nhất. Đây chỉ là **quy đổi tham khảo**: chỉ số đo mức tăng trung bình của cả vùng, không phải của từng căn, và **không** được dùng để huấn luyện hay chấm mô hình.
""")
code(r"""
hpi = doc_hpi()
hs_qd, quy_moi = he_so_quy_doi(2010, 6, hpi)
fig, ax = plt.subplots(figsize=(10, 3.5))
ax.plot(hpi.index, hpi.values); ax.axvspan(pd.Timestamp("2006-01-01"), pd.Timestamp("2010-12-31"), color="orange", alpha=0.2,
                                           label="Thời kỳ dữ liệu Ames (2006–2010)")
ax.set_title("Chỉ số giá nhà FHFA – vùng Ames, Iowa (1995Q1 = 100)"); ax.legend()
plt.tight_layout(); luu_hinh("11_chi_so_gia_hpi"); plt.show()
print(f"Hệ số quy đổi giá quý 2/2010 -> quý {quy_moi.quarter}/{quy_moi.year}: × {hs_qd:.3f}")
""")
code(r"""
goi = {"mo_hinh": mo_hinh[CHON], "ten": CHON, "tham_so": tham_so.get(CHON, {}), "mau": mau,
       "q_duoi": float(q_duoi), "q_tren": float(q_tren),
       "q_duoi_form": float(q_duoi_form), "q_tren_form": float(q_tren_form),  # khoảng 80% cho luồng form web (Bước 11d)
       "khu": X["Neighborhood"].value_counts().to_dict(), "cot": list(X.columns)}
joblib.dump(goi, MH / "mo_hinh_ames.joblib")
joblib.dump({"mo_hinh": mo_hinh["Ridge"], "ten": "Ridge"}, MH / "mo_hinh_ridge_doi_chung.joblib")

ket_qua = {
    "mo_hinh_chon": CHON, "tham_so": tham_so,
    "so_can": {"goc": len(raw), "sau_lam_sach": len(df), "train": len(X), "test": len(X_test)},
    "cv": bang_cv.round(6).to_dict(orient="index"),
    "test": bang_test.drop(columns=["Hạng CV", "Hạng test"]).round(6).to_dict(orient="index"),
    "khoang_80": {"q_duoi": float(q_duoi), "q_tren": float(q_tren), "do_phu_test": float(trong.mean()),
                  "so_can_trong": int(trong.sum()), "p_nhi_thuc": float(nt.pvalue)},
    "cap_voi_moc": cap[cap["So với"] == MOC].round(6).to_dict(orient="records"),
    "ols_r2_hieu_chinh": float(ols.rsquared_adj),
    "theo_thoi_gian": tg.round(6).to_dict(orient="index"),
    "form_web": {"so_can": int(nhap.sum()), "q_duoi_form": float(q_duoi_form), "q_tren_form": float(q_tren_form),
                 "chi_so": form_web.round(6).to_dict(orient="index")},
}
# JSON chuẩn: NaN (ô không áp dụng) ghi thành null để trình đọc JS cũng đọc được
ket_qua = json.loads(json.dumps(ket_qua), parse_constant=lambda _: None)
(MH / "ket_qua.json").write_text(json.dumps(ket_qua, ensure_ascii=False, indent=1), encoding="utf-8")
print("Đã lưu:", *[p.name for p in sorted(MH.iterdir())], sep="\n  ")
""")

# ---------------------------------------------------------------- PHẦN C
md("# PHẦN C – DỰ ĐOÁN GIÁ NHÀ TƯƠNG LAI")
md(r"""
## Bước 15: Cách dự đoán giá tương lai

Mô hình ở Phần A–B chỉ biết giá **2006–2010**. Để dự đoán giá một căn nhà ở một quý tương lai $T$, đề tài nối hai mô hình hồi quy:

$$\log \widehat{\text{giá}}_T = \underbrace{\log \widehat{\text{giá}}_{2010}}_{\text{Huber, Phần A–B}} + \underbrace{\log \text{HPI}_{Q3/2026} - \log \text{HPI}_{Q2/2010}}_{\text{đã biết}} + \underbrace{\log \widehat{\text{HPI}}_T - \log \text{HPI}_{Q3/2026}}_{\text{dự báo chỉ số}}$$

- **Giả định:** từ 2010 đến nay, giá căn nhà tăng cùng nhịp với **chỉ số giá nhà trung bình** của vùng Ames (FHFA); tỷ lệ giá giữa các loại nhà không đổi.
- **Hai nguồn sai số:** sai số định giá từng căn (phần dư ngoài-fold ở Bước 10) và sai số dự báo chỉ số. Sai số chỉ số càng lớn khi dự báo càng xa.
- **Phạm vi:** dự báo tối đa **20 quý (5 năm)** sau quý dữ liệu mới nhất.

## Bước 16: Bốn mô hình hồi quy dự báo chỉ số giá

Đều là hồi quy trên log(chỉ số):

| Mô hình | Cách dự báo |
|---|---|
| Trượt dài hạn | Giá trị cuối + h × mức tăng trung bình mỗi quý trên toàn bộ lịch sử |
| Trượt 10 năm | Như trên, mức tăng trung bình chỉ tính trên 40 quý gần nhất |
| Xu hướng tuyến tính 10 năm | Hồi quy log(chỉ số) theo thời gian trên 40 quý gần nhất rồi kéo dài đường thẳng |
| Tự hồi quy AR(4) | Hồi quy mức tăng quý này theo 4 quý trước (bắt được mùa vụ, vì chuỗi FHFA chưa khử mùa vụ), dự báo đệ quy |

**Kiểm định lùi (rolling origin):** đứng ở từng quý trong quá khứ, **chỉ dùng dữ liệu tới quý đó** để dự báo 1–20 quý tới, rồi so với giá trị thật. Mọi dự báo đều là ngoài mẫu, giống cách tập test được giữ riêng. Mô hình được chọn theo RMSE log trung bình trên 20 tầm dự báo, với các gốc từ 2005 trở đi (giai đoạn có cả khủng hoảng 2008 và đợt tăng nóng 2021).
""")
code(r"""
from thu_vien.du_bao import MO_HINH, H_TOI_DA, kiem_dinh_lui, khoang_ket_hop, quy_ke_tiep, ten_quy

log_hpi = np.log(hpi)
sai = kiem_dinh_lui(log_hpi, tu_quy="1990-01-01")
sai["muc_tieu"] = [g + pd.DateOffset(months=3 * h) for g, h in zip(sai["goc"], sai["h"])]
danh_gia = sai[sai["goc"] >= "2005-01-01"]
rmse_h = danh_gia.groupby(["mo_hinh", "h"])["sai_so"].apply(lambda s: np.sqrt((s ** 2).mean())).unstack()
bang_db = (100 * rmse_h[[1, 4, 8, 12, 20]]).round(2)
bang_db.columns = [f"{h} quý" for h in [1, 4, 8, 12, 20]]
bang_db["TB 1–20 quý"] = (100 * rmse_h.mean(axis=1)).round(2)
bang_db = bang_db.sort_values("TB 1–20 quý")
CHON_DB = bang_db.index[0]
bang_db.to_csv(KQ / "du_bao_kiem_dinh_lui.csv", encoding="utf-8-sig")
print(f"Số gốc dự báo từ 2005: {danh_gia['goc'].nunique()} | mô hình được chọn: {CHON_DB}")
print("RMSE log (%) theo tầm dự báo:")
bang_db
""")
code(r"""
fig, ax = plt.subplots(figsize=(9, 4))
for ten in bang_db.index:
    ax.plot(rmse_h.columns, 100 * rmse_h.loc[ten], "o-", ms=3, lw=2.5 if ten == CHON_DB else 1.2, label=ten)
ax.set_xlabel("Tầm dự báo (quý)"); ax.set_ylabel("RMSE log (%)"); ax.legend(fontsize=8)
ax.set_title("Sai số dự báo chỉ số giá theo tầm dự báo (kiểm định lùi, gốc từ 2005)")
plt.tight_layout(); luu_hinh("13_du_bao_sai_so_theo_tam"); plt.show()
""")
md(r"""
**Nhận xét.**
- Sai số tăng nhanh theo tầm dự báo. Ở tầm 1 năm, chỉ số lệch khoảng 3,4%. Ở tầm 5 năm, mức lệch đã lên khoảng 14%.
- **AR(4)** và **trượt dài hạn** gần như ngang nhau (RMSE trung bình 8,02% so với 8,03%) và cho dự báo gần trùng nhau. AR(4) được chọn theo quy tắc sai số thấp nhất. Có thể coi hai mô hình là tương đương.
- Hai mô hình chỉ nhìn **10 năm gần nhất** kém hơn. Lý do là chúng "học" theo giai đoạn gần đây rồi kéo dài ra: trước 2015 thì đó là giai đoạn đứng giá, còn hiện nay là giai đoạn tăng nóng. Đường thẳng 10 năm còn kém hơn nữa vì nó không bám vào giá trị mới nhất.
""")

md(r"""
## Bước 17: Khoảng dự báo và độ tin cậy của nó

Khoảng 80% của chỉ số ở tầm $h$ lấy từ phân vị 10% và 90% của **mọi sai số kiểm định lùi** của mô hình được chọn ở tầm đó (gốc từ 1990, gồm cả các giai đoạn khủng hoảng và tăng nóng).

**Kiểm tra trung thực:** khoảng này có thật sự phủ 80% không? Cách kiểm tra là mô phỏng đúng tình huống dùng thật. Ở mỗi gốc từ 2005, khoảng chỉ được dựng từ những sai số **đã biết tại thời điểm đó**, rồi xem giá trị thật có rơi vào khoảng không (hiệu chỉnh theo thời gian thực).
""")
code(r"""
sai_chon = sai[sai["mo_hinh"] == CHON_DB]
q_chi_so = sai_chon.groupby("h")["sai_so"].quantile([0.10, 0.90]).unstack()
phu = {}
for h in [1, 4, 8, 12, 20]:
    d = sai_chon[sai_chon["h"] == h]
    trung = []
    for _, r in d[d["goc"] >= "2005-01-01"].iterrows():
        da_biet = d.loc[d["muc_tieu"] <= r["goc"], "sai_so"]
        if len(da_biet) >= 8:
            lo, hi = da_biet.quantile([0.10, 0.90])
            trung.append(lo <= r["sai_so"] <= hi)
    phu[f"{h} quý"] = {"Độ phủ thực tế (%)": 100 * np.mean(trung), "Số lần kiểm tra": len(trung),
                       "Khoảng 80% hiện dùng": f"{100 * (np.exp(q_chi_so.loc[h, 0.1]) - 1):+.1f}% đến {100 * (np.exp(q_chi_so.loc[h, 0.9]) - 1):+.1f}%"}
phu = pd.DataFrame(phu).T
phu.to_csv(KQ / "du_bao_do_phu.csv", encoding="utf-8-sig")
phu
""")
md(r"""
**Kết quả trung thực: khoảng dựng từ sai số quá khứ phủ thấp hơn nhiều so với mức 80% danh nghĩa**, nhất là ở tầm xa. Độ phủ chỉ khoảng 55% ở tầm 1 năm, 24% ở tầm 3 năm và 9% ở tầm 5 năm. Lý do: giá nhà đi theo **từng giai đoạn kéo dài** (2008–2012 đứng yên, 2021–2024 tăng 7–13% mỗi năm). Khi một giai đoạn mới bắt đầu, sai số của nó lớn hơn mọi sai số đã thấy trước đó. Ngoài ra, ở tầm 5 năm chỉ có vài giai đoạn độc lập trong lịch sử để học.

Vì vậy, kết quả ở Bước 18 và trên ứng dụng web được trình bày là **"kịch bản thấp – cơ sở – cao"** dựa trên sai số lịch sử, **không** phải khoảng tin cậy 80% có bảo đảm. Dự báo càng xa càng chỉ nên dùng để tham khảo xu hướng.
""")

md("## Bước 18: Dự báo chỉ số và giá tương lai của các căn nhà")
code(r"""
l = log_hpi.to_numpy(); quy_goc = log_hpi.index[-1]
du_db = MO_HINH[CHON_DB](l, H_TOI_DA)
quy_2010 = pd.Timestamp("2010-04-01")                      # mô hình định giá ở mặt bằng Q2/2010
bang_tl = []
for h in range(0, H_TOI_DA + 1):
    log_t = l[-1] if h == 0 else du_db[h - 1]
    e = np.array([0.0]) if h == 0 else sai_chon.loc[sai_chon["h"] == h, "sai_so"].to_numpy()
    lo, hi = khoang_ket_hop(du_oof, e)                     # sai số từng căn + sai số chỉ số ở tầm h
    bang_tl.append({"h": h, "quy": quy_ke_tiep(quy_goc, h), "log_hpi": float(log_t),
                    "he_so_tu_2010": float(np.exp(log_t - log_hpi.loc[quy_2010])),
                    "chi_so_duoi": float(log_t + (0 if h == 0 else np.quantile(e, 0.1))),
                    "chi_so_tren": float(log_t + (0 if h == 0 else np.quantile(e, 0.9))),
                    "q_duoi": lo, "q_tren": hi})
bang_tl = pd.DataFrame(bang_tl)

fig, ax = plt.subplots(figsize=(10, 4))
qua = hpi[hpi.index >= "2005-01-01"]
ax.plot(qua.index, qua.values, color="k", label="Chỉ số thật (FHFA)")
ax.plot(bang_tl["quy"], np.exp(bang_tl["log_hpi"]), color="#C44E52", label=f"Dự báo – {CHON_DB}")
ax.fill_between(bang_tl["quy"], np.exp(bang_tl["chi_so_duoi"]), np.exp(bang_tl["chi_so_tren"]), color="#C44E52",
                alpha=0.2, label="Kịch bản thấp – cao (phân vị 10–90% sai số lịch sử)")
ax.set_title("Chỉ số giá nhà vùng Ames: thực tế và dự báo 5 năm"); ax.legend(fontsize=8)
plt.tight_layout(); luu_hinh("14_du_bao_chi_so"); plt.show()
moc_tl = bang_tl[bang_tl["h"].isin([0, 4, 8, 12, 20])]
pd.DataFrame({"Quý": moc_tl["quy"].map(ten_quy), "Tăng so với hiện tại (%)": 100 * np.exp(moc_tl["log_hpi"] - l[-1]) - 100,
              "Thấp (%)": 100 * np.exp(moc_tl["chi_so_duoi"] - l[-1]) - 100,
              "Cao (%)": 100 * np.exp(moc_tl["chi_so_tren"] - l[-1]) - 100}).round(1).set_index("Quý")
""")
md("Giá tương lai của **ba căn nhà giả định** ở Bước 13 (USD), với kịch bản thấp – cao gộp cả sai số định giá từng căn và sai số dự báo chỉ số:")
code(r"""
dong = []
for ten, tt in gia_dinh.items():
    p = float(mo_hinh[CHON].predict(tao_can_nha(mau, **tt))[0])
    for _, r in moc_tl.iterrows():
        g = np.exp(p) * r["he_so_tu_2010"]
        dong.append({"Căn": ten, "Quý": ten_quy(r["quy"]), "Giá dự đoán (USD)": round(g, -2),
                     "Thấp (USD)": round(g * np.exp(r["q_duoi"]), -2), "Cao (USD)": round(g * np.exp(r["q_tren"]), -2)})
gia_tl = pd.DataFrame(dong)
gia_tl.to_csv(KQ / "gia_tuong_lai_can_gia_dinh.csv", index=False, encoding="utf-8-sig")
gia_tl.pivot(index="Quý", columns="Căn", values="Giá dự đoán (USD)").loc[gia_tl["Quý"].unique()].style.format("{:,.0f}")
""")
code(r"""
du_bao_luu = {"mo_hinh": CHON_DB, "quy_goc": str(quy_goc.date()), "quy_mat_bang_mo_hinh": str(quy_2010.date()),
              "rmse_theo_tam": {int(h): float(v) for h, v in rmse_h.loc[CHON_DB].items()},
              "do_phu_thoi_gian_thuc": {k: float(v) for k, v in phu["Độ phủ thực tế (%)"].items()},
              "bang": [{**r, "quy": str(r["quy"].date())} for r in bang_tl.to_dict(orient="records")]}
(MH / "du_bao_gia_tuong_lai.json").write_text(json.dumps(du_bao_luu, ensure_ascii=False, indent=1), encoding="utf-8")
print("Đã lưu models/du_bao_gia_tuong_lai.json:", len(bang_tl), "quý (hiện tại + 20 quý tới)")
""")
md(r"""
**Cách đọc và giới hạn.**
- Giá "hiện tại" (quý mới nhất của chỉ số) chỉ có sai số định giá từng căn. Từ quý sau trở đi cộng thêm sai số dự báo chỉ số, nên khoảng thấp – cao **rộng dần**: khoảng −10% đến +11% ở hiện tại, −12% đến +11% sau 1 năm, −21% đến +19% sau 5 năm.
- Dự báo cơ sở chỉ là **kéo dài nhịp tăng trung bình** của chỉ số (khoảng 4,2% mỗi năm, tức +22,6% sau 5 năm). Mô hình không biết lãi suất, nguồn cung, việc làm ở Ames…, nên không thể báo trước bước ngoặt (như 2008 hay 2021).
- Giả định "mọi căn tăng giá cùng nhịp chỉ số" bỏ qua việc từng loại nhà, từng khu có thể tăng khác nhau sau 2010. Đây là sai số **không đo được** bằng dữ liệu hiện có.
""")

md("## Kết luận")
code(r"""
# Tóm tắt số liệu chính (dùng cho phần kết luận và báo cáo)
c, m = chi_so(y_test, p_chon), chi_so(y_test, p_moc)
print(f"Mô hình được chọn: {CHON} {tham_so.get(CHON, '')}")
print(f"Test: RMSE log {c['RMSE log']:.4f} | R² {c['R² (log)']:.3f} | MAE {c['MAE (USD)']:,.0f} USD | "
      f"MAPE {c['MAPE (%)']:.2f}% | trong ±10%: {c['Trong ±10% (%)']:.1f}%")
print(f"Mốc:  RMSE log {m['RMSE log']:.4f} | R² {m['R² (log)']:.3f} | MAE {m['MAE (USD)']:,.0f} USD | MAPE {m['MAPE (%)']:.2f}%")
print(f"Khoảng 80%: phủ {100 * trong.mean():.1f}% số căn test")
""")
md("@@KET_LUAN@@")


def main():
    nb = nbf.v4.new_notebook()
    nb.cells = O
    nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    ket_luan = GOC / "scripts" / "ket_luan.md"
    for c in nb.cells:
        if c.source == "@@KET_LUAN@@":
            c.source = ket_luan.read_text(encoding="utf-8").strip() if ket_luan.exists() else "*(Kết luận: điền sau khi chạy.)*"
    ra = GOC / "notebooks" / "du_doan_gia_nha_ames.ipynb"
    nbf.write(nb, ra)
    print("Đã sinh", ra.relative_to(GOC), f"({len(nb.cells)} ô)")


if __name__ == "__main__":
    main()
