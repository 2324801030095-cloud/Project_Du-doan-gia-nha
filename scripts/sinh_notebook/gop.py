"""Gộp 6 notebook ĐÃ CHẠY thành một bản đầy đủ: notebooks/2324801030095.ipynb (bản nộp, đặt tên theo MSSV) (giữ nguyên output, không chạy lại).

Thứ tự = thứ tự chạy trong scripts/chay_toan_bo.py (notebook sau đọc kết quả notebook trước). Mỗi notebook thành một
"Phần" có tiêu đề; mã giữ nguyên nên bản gộp cũng chạy được từ đầu tới cuối (Restart & Run All) trong thư mục notebooks/.
Bản gộp chỉ để đọc / trình bày: sửa nội dung ở scripts/sinh_notebook/*.py, rồi chạy lại pipeline (bước gop_notebook).
Chạy từ thư mục gốc đề tài:  python scripts/sinh_notebook/gop.py [notebooks/2324801030095.ipynb]"""
import json
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
PHAN = [("du_doan_gia_nha", "BÀI CHÍNH – Định giá nhà phố Phú Hòa"),
        ("du_doan_gia_can_ho", "Mở rộng – Định giá căn hộ chung cư"),
        ("du_doan_gia_thue", "Mở rộng – Giá thuê và tỷ suất cho thuê"),
        ("du_doan_xu_huong_gia", "Mở rộng – Xu hướng giá"),
        ("tro_ly_y_dinh", "Mở rộng – Mô hình ý định của trợ lý"),
        ("nang_cao_so_sanh_mo_hinh_hien_dai", "Nâng cao – So sánh mô hình môn học với mô hình hiện đại")]


def gop(dich):
    nbs = [json.loads((GOC / "notebooks" / f"{ten}.ipynb").read_text(encoding="utf-8")) for ten, _ in PHAN]
    muc_luc = "\n".join(f"{i}. **Phần {i}: {tieu_de}** (từ `{ten}.ipynb`)" for i, (ten, tieu_de) in enumerate(PHAN, 1))
    o = [{"cell_type": "markdown", "id": "gop-dau", "metadata": {}, "source":
          "# BẢN ĐẦY ĐỦ – Dự đoán giá nhà Phú Hòa (MSSV 2324801030095)\n\n"
          f"Gộp {len(PHAN)} notebook của đề tài theo thứ tự chạy, giữ nguyên kết quả. Mỗi phần tự nạp dữ liệu nên đọc riêng từng phần được.\n\n"
          + muc_luc + "\n\nBản gộp sinh tự động bằng `scripts/sinh_notebook/gop.py`; phần 1 (`du_doan_gia_nha.ipynb`) là bài chính theo môn học."}]
    for i, ((ten, tieu_de), nb) in enumerate(zip(PHAN, nbs), 1):
        o.append({"cell_type": "markdown", "id": f"gop-phan-{i}", "metadata": {}, "source": f"---\n# PHẦN {i}: {tieu_de.upper()}\n*(notebook `{ten}.ipynb`)*"})
        for c in nb["cells"]:
            o.append({**c, "id": f"p{i}-{c.get('id', len(o))}"})      # id ô phải duy nhất trong bản gộp
    ra = {"cells": o, "metadata": nbs[0]["metadata"], "nbformat": 4, "nbformat_minor": 5}
    Path(dich).write_text(json.dumps(ra, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    # tự kiểm: đủ mọi ô của các notebook, id không trùng
    assert len(o) == 1 + sum(len(nb["cells"]) + 1 for nb in nbs) and len({c["id"] for c in o}) == len(o)
    print(f"Đã gộp {len(PHAN)} notebook ({len(o)} ô) -> {dich}")


if __name__ == "__main__":
    gop(sys.argv[1] if len(sys.argv) > 1 else GOC / "notebooks" / "2324801030095.ipynb")
