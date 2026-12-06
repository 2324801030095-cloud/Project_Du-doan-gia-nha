"""API nội bộ và điểm vào web demo React.

Chạy từ thư mục gốc: python -m uvicorn web.api:app --host 127.0.0.1 --port 8501
"""
from functools import cache
import json
import logging
from math import exp
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import joblib
import pandas as pd
from pydantic import BaseModel, ConfigDict, Field

from thu_vien.ames import TEN_KHU, doc_hpi, he_so_quy_doi, khoang_du_doan, tao_can_nha
from thu_vien.du_bao import ten_quy
from web.dinh_gia import CAN_MAU, MAC_DINH, TEN_BEP, TEN_DK_BAN, gia_2010, tom_tat_can
from web import tro_ly

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "web" / "frontend" / "dist"
FIGURES = ROOT / "results" / "figures"
FIGURE_NAMES = {
    "01_phan_bo_gia", "03_tuong_quan", "04_dien_tich_khu_vuc", "05_so_sanh_cv",
    "06_duong_cong_alpha", "07_chan_doan_phan_du", "09_tam_quan_trong_nhom",
    "13_du_bao_sai_so_theo_tam", "14_du_bao_chi_so", "15_truoc_sau_lam_sach",
}
logger = logging.getLogger(__name__)
app = FastAPI(title="Ames Housing Demo")

if (DIST / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")


class CanNha(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    khu: str
    dien_tich_o: Annotated[int, Field(ge=400, le=4000)]
    hai_tang: bool
    chat_luong: Annotated[int, Field(ge=1, le=10)]
    tinh_trang: Annotated[int, Field(ge=1, le=9)]
    nam_xay: Annotated[int, Field(ge=1872, le=2010)]
    nam_cai_tao: Annotated[int, Field(ge=1872, le=2010)]
    dien_tich_ham: Annotated[int, Field(ge=0, le=3000)]
    cho_gara: Annotated[int, Field(ge=0, le=4)]
    phong_tam: Annotated[int, Field(ge=0, le=4)]
    phong_tam_nho: Annotated[int, Field(ge=0, le=2)]
    dien_tich_dat: Annotated[int, Field(ge=1300, le=60000)]
    bep: Literal["Ex", "Gd", "TA", "Fa"]
    lo_suoi: Annotated[int, Field(ge=0, le=3)]
    dieu_hoa: bool
    dieu_kien_ban: Literal["Normal", "Abnorml", "Partial", "Family"]


@cache
def model():
    return joblib.load(ROOT / "models" / "mo_hinh_ames.joblib")


@cache
def model_json(name):
    return json.loads((ROOT / "models" / name).read_text(encoding="utf-8"))


@cache
def hpi():
    return doc_hpi()


@cache
def neighborhoods():
    sales = pd.read_csv(ROOT / "dataset" / "processed" / "ames_da_xu_ly.csv",
                        usecols=["Neighborhood", "SalePrice"])
    summary = sales.groupby("Neighborhood")["SalePrice"].agg(["size", "median"]).sort_values("median")
    return [{"id": code, "name": TEN_KHU.get(code, code), "count": int(row["size"]),
             "median": float(row["median"])} for code, row in summary.iterrows()]


@cache
def table(name, first_header=None):
    frame = pd.read_csv(ROOT / "results" / f"{name}.csv")
    if first_header:
        frame = frame.rename(columns={frame.columns[0]: first_header})
    return {"headers": list(frame.columns),
            "rows": frame.astype(object).where(frame.notna(), None).values.tolist()}


@cache
def test_sales():
    columns = {
        "Neighborhood": "neighborhood", "Gr Liv Area": "area",
        "Overall Qual": "quality", "Year Built": "built",
        "Giá thực (USD)": "actual", "Giá dự đoán (USD)": "predicted",
    }
    frame = pd.read_csv(ROOT / "results" / "du_doan_tap_test.csv", index_col=0)
    sales = frame[list(columns)].rename(columns=columns)
    return sales.rename_axis("id").reset_index().to_dict("records")


def artifact_error(error):
    logger.exception("Không đọc được artifact Ames", exc_info=error)
    return HTTPException(503, "Không đọc được dữ liệu của demo. Tạo lại artifact bằng python scripts/chay_toan_bo.py.")


@app.get("/")
def index():
    if not (DIST / "index.html").is_file():
        raise HTTPException(503, "Chạy npm --prefix web/frontend run build trước khi mở demo.")
    return FileResponse(DIST / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/api/config")
def config():
    try:
        package = model()
        metrics = model_json("ket_qua.json")
    except (OSError, ValueError) as error:
        raise artifact_error(error) from error
    return {
        "defaults": MAC_DINH, "presets": [{"name": name, "values": MAC_DINH | values}
                                           for name, values in CAN_MAU.items()],
        "neighborhoods": sorted(
            ({"id": code, "name": TEN_KHU.get(code, code), "count": int(count)}
             for code, count in package["khu"].items()), key=lambda row: row["name"]),
        "kitchen": TEN_BEP, "sale": TEN_DK_BAN, "model": package["ten"],
        "counts": metrics["so_can"], **form_check(metrics),
    }


FORM_ROW = "Form web: 16 trường, ngày bán 6/2010 (như API)"


def form_check(metrics):
    """Độ phủ và MAPE đo qua đúng luồng form (Bước 11d); artifact cũ thì rơi về số của tập test đầy đủ."""
    form = metrics.get("form_web")
    if not form:
        return {"coverage": metrics["khoang_80"]["do_phu_test"], "coverageCount": metrics["so_can"]["test"],
                "formMape": None}
    row = form["chi_so"][FORM_ROW]
    return {"coverage": row["Độ phủ khoảng 80% riêng cho form (%)"] / 100, "coverageCount": form["so_can"],
            "formMape": row["MAPE (%)"]}


@app.post("/api/valuation")
def valuation(house: CanNha):
    try:
        package = model()
        forecast = model_json("du_bao_gia_tuong_lai.json")
        index_series = hpi()
        area_stats = neighborhoods()
    except (OSError, ValueError) as error:
        raise artifact_error(error) from error
    if house.khu not in package["khu"]:
        raise HTTPException(422, "Hãy chọn một khu dân cư có trong bộ dữ liệu Ames.")
    values = house.model_dump()
    values["nam_cai_tao"] = max(house.nam_xay, house.nam_cai_tao)
    warning = None
    if values["nam_cai_tao"] != house.nam_cai_tao:
        warning = f"Năm cải tạo {house.nam_cai_tao} được tính bằng năm xây {house.nam_xay}."

    log_price = package["mo_hinh"].predict(tao_can_nha(package["mau"], **values))
    price = exp(float(log_price[0]))
    low, high = [float(bound[0]) for bound in khoang_du_doan(
        log_price, package.get("q_duoi_form", package["q_duoi"]), package.get("q_tren_form", package["q_tren"]))]
    factor, quarter = he_so_quy_doi(2010, 6, index_series)

    points = []
    for point in forecast["bang"]:
        center = price * point["he_so_tu_2010"]
        start = pd.Timestamp(point["quy"])
        middle = start + (start + pd.DateOffset(months=3) - start) / 2  # chỉ số quý gắn với ngày giữa quý để nội suy theo ngày
        points.append({"step": point["h"], "quarter": ten_quy(point["quy"]), "date": middle.date().isoformat(), "price": center,
                       "low": center * exp(point["q_duoi"]), "high": center * exp(point["q_tren"])})

    changes = []
    for name, key, delta, limit in [
        ("Thêm 1 bậc chất lượng", "chat_luong", 1, 10),
        ("Thêm 200 sqft diện tích ở", "dien_tich_o", 200, 4000),
        ("Thêm 1 chỗ gara", "cho_gara", 1, 4),
        ("Thêm 1 phòng tắm đầy đủ", "phong_tam", 1, 4),
        ("Xây muộn hơn 10 năm", "nam_xay", 10, 2010),
    ]:
        before = values[key]
        after = min(before + delta, limit)
        changed = values | {key: after}
        changed["nam_cai_tao"] = max(changed["nam_xay"], changed["nam_cai_tao"])
        changes.append({"name": name, "before": before, "after": after, "price": gia_2010(package, changed)})

    return {"modelPrice": price, "modelLow": low, "modelHigh": high,
            "baseQuarter": ten_quy(forecast["quy_mat_bang_mo_hinh"]), "factor": factor,
            "currentQuarter": ten_quy(quarter), "currentPrice": price * factor, "forecast": points,
            "summary": tom_tat_can(values), "warning": warning, "changes": changes,
            "neighborhood": next((row for row in area_stats if row["id"] == house.khu), None),
            "forecastModel": forecast["mo_hinh"],
            # Kiểm tra lùi của dự báo chỉ số: RMSE log theo tầm (quý 0 = đã quan sát) và độ phủ thực của dải
            "forecastRmse": [0.0] + [forecast["rmse_theo_tam"][str(h)] for h in range(1, len(forecast["bang"]))],
            "forecastCoverage": forecast["do_phu_thoi_gian_thuc"]}


@app.get("/api/research")
def research():
    try:
        metrics = model_json("ket_qua.json")
        forecast = model_json("du_bao_gia_tuong_lai.json")
        index_series = hpi()
        return {
            "models": table("so_sanh_test"), "cv": table("so_sanh_cv"),
            "pairs": table("so_sanh_cap"),
            "testSales": test_sales(),
            "forecastModel": forecast["mo_hinh"],
            "backtest": table("du_bao_kiem_dinh_lui", "Phương án"),
            "coverage": table("du_bao_do_phu", "Tầm dự báo"),
            "cleaning": table("so_sanh_lam_sach"),
            "cleaningInterval": table("so_sanh_lam_sach_ktc", "Chỉ số"),
            "neighborhoods": neighborhoods(),
            "modelCoverage": metrics["khoang_80"]["do_phu_test"],
            "hpi": {"first": ten_quy(index_series.index[0]), "last": ten_quy(index_series.index[-1]),
                    "count": len(index_series)},
        }
    except (OSError, ValueError, KeyError) as error:
        raise artifact_error(error) from error


class TinNhan(BaseModel):
    role: Literal["user", "assistant"]
    content: Annotated[str, Field(min_length=1, max_length=4000)]


class HoiTroLy(BaseModel):
    messages: Annotated[list[TinNhan], Field(min_length=1, max_length=30)]


def tool_valuation(tham_so):
    """Công cụ của trợ lý: định giá qua đúng hàm /api/valuation (cùng kiểm tra giới hạn của form)."""
    values, assumed = tro_ly.chuan_hoa_can(tham_so)
    try:
        house = CanNha.model_validate(values, strict=False)
    except ValueError as error:
        return {"loi": "Thông số ngoài phạm vi của mô hình: " + "; ".join(
            f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors())}
    r = valuation(house)
    five = r["forecast"][-1]
    return {"tom_tat": r["summary"], "thong_so_gia_dinh": assumed, "canh_bao": r["warning"],
            "gia_2010": round(r["modelPrice"]), "thap_2010": round(r["modelLow"]), "cao_2010": round(r["modelHigh"]),
            "quy_hien_tai": r["currentQuarter"], "he_so_fhfa": round(r["factor"], 3), "gia_quy_doi": round(r["currentPrice"]),
            "quy_5_nam": five["quarter"], "gia_5_nam": round(five["price"]),
            "kich_ban_5_nam": [round(five["low"]), round(five["high"])],
            "gia_trung_vi_khu": r["neighborhood"] and round(r["neighborhood"]["median"])}


def tool_model_info():
    metrics, forecast = model_json("ket_qua.json"), model_json("du_bao_gia_tuong_lai.json")
    chosen = metrics["mo_hinh_chon"]
    return {"mo_hinh": chosen, "so_can_test": metrics["so_can"]["test"], "tap_test": metrics["test"][chosen],
            "ridge_test": metrics["test"].get("Ridge"), "moc_test": metrics["test"].get("Mốc: đơn giá khu × diện tích"),
            "do_phu_khoang_80_test": 100 * metrics["khoang_80"]["do_phu_test"],
            "theo_nam_ban": metrics.get("theo_thoi_gian", {}).get(chosen),
            "qua_form_web": (metrics.get("form_web") or {}).get("chi_so", {}).get(FORM_ROW),
            "du_bao_fhfa": forecast["mo_hinh"], "do_phu_kich_ban": forecast["do_phu_thoi_gian_thuc"]}


@app.post("/api/chat")
def chat(question: HoiTroLy):
    try:
        model()
    except (OSError, ValueError) as error:
        raise artifact_error(error) from error
    tools = {"dinh_gia_nha": tool_valuation, "thong_tin_mo_hinh": tool_model_info, "gia_theo_khu": neighborhoods}
    return tro_ly.tra_loi([m.model_dump() for m in question.messages], tools)


@app.get("/api/figures/{name}")
def figure(name: str):
    file = FIGURES / f"{name}.png"
    if name not in FIGURE_NAMES or not file.is_file():
        raise HTTPException(404, "Không tìm thấy biểu đồ.")
    return FileResponse(file, media_type="image/png")
