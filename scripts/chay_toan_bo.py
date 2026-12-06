"""Chạy lại toàn bộ đề tài đúng thứ tự (~6 phút):
sinh notebook -> chạy notebook -> kiểm thử.

Chạy: python scripts/chay_toan_bo.py
"""
import subprocess
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
sys.stdout.reconfigure(encoding="utf-8")
NB = GOC / "notebooks" / "du_doan_gia_nha_ames.ipynb"


def chay(*lenh):
    print(">>", " ".join(str(x) for x in lenh), flush=True)
    subprocess.run([str(x) for x in lenh], cwd=GOC, check=True)


chay(sys.executable, "scripts/sinh_notebook.py")
chay(sys.executable, "-m", "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace",
     "--ExecutePreprocessor.timeout=1800", NB)
chay(sys.executable, "tests/kiem_tra.py")
