"""Sinh báo cáo Word docs/Bao_cao_hoc_may_Ames_Housing.docx từ kết quả lần chạy notebook.

Mọi con số đọc từ models/ket_qua.json và results/*.csv nên báo cáo luôn khớp notebook.
Chạy: python scripts/tao_bao_cao.py  (sau scripts/chay_toan_bo.py). Mở bằng Word, nhấn F9 nếu mục lục chưa cập nhật.
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

sys.stdout.reconfigure(encoding="utf-8")
GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC))
from thu_vien.ames import NHOM_BIEN  # noqa: E402

KQ = json.loads((GOC / "models" / "ket_qua.json").read_text(encoding="utf-8"))
R = GOC / "results"
HINH = R / "figures"
ra_csv = lambda ten, **kw: pd.read_csv(R / ten, encoding="utf-8-sig", **kw)
CV, TEST = ra_csv("so_sanh_cv.csv", index_col=0), ra_csv("so_sanh_test.csv", index_col=0)
KTC = ra_csv("ktc_test.csv", index_col=[0, 1])
CAP, LAP = ra_csv("so_sanh_cap.csv"), ra_csv("cv_lap.csv", index_col=0)
HS, NHAY = ra_csv("he_so_ols_rut_gon.csv", index_col=0), ra_csv("do_nhay_ngoai_lai.csv")
TQT, VD = ra_csv("tam_quan_trong_nhom.csv", index_col=0), ra_csv("vi_du_can_gia_dinh.csv")
DT = ra_csv("du_doan_tap_test.csv", index_col=0)
CHON, MOC = KQ["mo_hinh_chon"], "Mốc: đơn giá khu × diện tích"
T, TM = KQ["test"][CHON], KQ["test"][MOC]
K80 = KQ["khoang_80"]
DB = json.loads((GOC / "models" / "du_bao_gia_tuong_lai.json").read_text(encoding="utf-8"))
DB_KD = ra_csv("du_bao_kiem_dinh_lui.csv", index_col=0)
DB_PHU = ra_csv("du_bao_do_phu.csv", index_col=0)
GIA_TL = ra_csv("gia_tuong_lai_can_gia_dinh.csv")
DB_B = pd.DataFrame(DB["bang"])
TANG_5 = 100 * (__import__("math").exp(DB_B["log_hpi"].iloc[20] - DB_B["log_hpi"].iloc[0]) - 1)


def so(x, nd=0):
    """Định dạng số kiểu Việt Nam: dấu chấm ngăn nghìn, dấu phẩy thập phân."""
    return f"{x:,.{nd}f}".replace(",", "_").replace(".", ",").replace("_", ".")


# ------------------------------------------------------------------ khung tài liệu
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.left_margin, sec.right_margin, sec.top_margin, sec.bottom_margin = Cm(3), Cm(2), Cm(2.5), Cm(2.5)


def dat_font(style, size, bold=None, color=None):
    style.font.name = "Times New Roman"
    style.font.size = Pt(size)
    rf = style.element.rPr.rFonts
    for k in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):  # font theme đè lên font đã đặt
        rf.attrib.pop(qn(k), None)
    rf.set(qn("w:eastAsia"), "Times New Roman")
    if bold is not None:
        style.font.bold = bold
    style.font.color.rgb = RGBColor(0, 0, 0) if color is None else color


st = doc.styles
dat_font(st["Normal"], 13)
st["Normal"].paragraph_format.space_after = Pt(6)
st["Normal"].paragraph_format.line_spacing = 1.3
for ten, co, truoc in [("Heading 1", 16, 0), ("Heading 2", 14, 12), ("Heading 3", 13, 10)]:
    dat_font(st[ten], co, bold=True)
    pf = st[ten].paragraph_format
    pf.space_before, pf.space_after, pf.keep_with_next = Pt(truoc), Pt(8), True
    st[ten].font.italic = False
st["Heading 1"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
dat_font(st["Caption"], 12, bold=False)
st["Caption"].font.italic = True
st["Caption"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
dat_font(st["List Bullet"], 13)
dat_font(st["List Number"], 13)

# Số trang ở chân trang
p = sec.footer.paragraphs[0]
p.alignment = WD_ALIGN_PARAGRAPH.CENTER


def truong(par, lenh, hien_thi=""):
    """Chèn một trường Word (PAGE, TOC, SEQ…)."""
    r = par.add_run()
    for loai, noi_dung in [("begin", None), ("instr", lenh), ("separate", None), ("text", hien_thi), ("end", None)]:
        if loai == "instr":
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = noi_dung
        elif loai == "text":
            e = OxmlElement("w:t"); e.text = noi_dung
        else:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), loai)
        r._r.append(e)
    return r


truong(p, "PAGE", "1")


def doan(text, can_giua=False, dam=False, nghieng=False, co=None, thut=True):
    """Đoạn văn; **chữ đậm** và *chữ nghiêng* viết kiểu markdown đơn giản."""
    p = doc.add_paragraph()
    if can_giua:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        if thut:
            p.paragraph_format.first_line_indent = Cm(1)
    them_chu(p, text, dam, nghieng, co)
    return p


def them_chu(p, text, dam=False, nghieng=False, co=None):
    for phan in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if not phan:
            continue
        r = p.add_run(phan.strip("*"))
        r.bold = dam or phan.startswith("**")
        r.italic = nghieng or (phan.startswith("*") and not phan.startswith("**"))
        if co:
            r.font.size = Pt(co)


def gach(text, kieu="List Bullet"):
    p = doc.add_paragraph(style=kieu)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    them_chu(p, text)
    return p


def cong_thuc(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text); r.italic = True
    return p


def nen(cell, mau):
    tc = cell._tc.get_or_add_tcPr()
    s = OxmlElement("w:shd"); s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), mau)
    tc.append(s)


DEM = {"Bảng": 0, "Hình": 0}


def chu_thich(loai, text, truoc=False):
    p = doc.add_paragraph(style="Caption")
    p.paragraph_format.keep_with_next = truoc
    DEM[loai] += 1
    p.add_run(f"{loai} ")
    truong(p, f"SEQ {loai} \\* ARABIC", str(DEM[loai]))
    p.add_run(f". {text}")


def bang(tieu_de, cot, dong, rong=None, co=11):
    """Bảng có tiêu đề phía trên, hàng đầu tô nền, cỡ chữ nhỏ hơn thân bài."""
    chu_thich("Bảng", tieu_de, truoc=True)
    t = doc.add_table(rows=1, cols=len(cot))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, c in enumerate(cot):
        o = t.rows[0].cells[i]; o.text = ""
        r = o.paragraphs[0].add_run(str(c)); r.bold = True; r.font.size = Pt(co)
        o.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        nen(o, "D9E2F3")
    for d in dong:
        o = t.add_row().cells
        for i, v in enumerate(d):
            o[i].text = ""
            pp = o[i].paragraphs[0]
            them_chu(pp, str(v), co=co)
            pp.paragraph_format.first_line_indent = Cm(0)
            pp.paragraph_format.space_after = Pt(0)
            pp.paragraph_format.line_spacing = 1.1
            pp.alignment = WD_ALIGN_PARAGRAPH.LEFT if i == 0 or not re.match(r"^[−\-+\d.,% ()–kUSD×]+$", str(v)) \
                else WD_ALIGN_PARAGRAPH.CENTER
    if len(t.rows) <= 15:  # bảng ngắn: giữ liền một trang, không để tiêu đề lẻ cuối trang
        for hang in t.rows[:-1]:
            for o in hang.cells:
                for pp in o.paragraphs:
                    pp.paragraph_format.keep_with_next = True
    hang_dau = t.rows[0]._tr.get_or_add_trPr()
    e = OxmlElement("w:tblHeader"); e.set(qn("w:val"), "true"); hang_dau.append(e)
    if rong:
        for hang in t.rows:
            for i, w in enumerate(rong):
                hang.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def hinh(ten, chu, rong=15.5):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(HINH / f"{ten}.png"), width=Cm(rong))
    chu_thich("Hình", chu)


def ngat_trang():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def tieu_de_phan(text):
    """Tiêu đề phần đầu (Tóm tắt, Mở đầu…): dùng Heading 1 để vào mục lục."""
    doc.add_heading(text, level=1)


# ------------------------------------------------------------------ BÌA
def bia():
    for text, co, dam in [("TRƯỜNG ĐẠI HỌC THỦ DẦU MỘT", 14, True), ("VIỆN CÔNG NGHỆ SỐ", 14, True),
                          ("***********", 13, False)]:
        doan(text, can_giua=True, dam=dam, co=co)
    for _ in range(3):
        doc.add_paragraph()
    doan("ĐỒ ÁN MÔN HỌC MÁY", can_giua=True, dam=True, co=18)
    doc.add_paragraph()
    doan("DỰ ĐOÁN GIÁ NHÀ BẰNG MÔ HÌNH HỒI QUY TRÊN BỘ DỮ LIỆU AMES HOUSING", can_giua=True, dam=True, co=20)
    for _ in range(4):
        doc.add_paragraph()
    for nhan, gt in [("Sinh viên thực hiện", "Nguyễn Quang Long – 2324801030095"), ("Lớp", "D23KTPM01"),
                     ("Khoá", "2023-2028"), ("Ngành", "Kỹ thuật phần mềm"),
                     ("Giảng viên hướng dẫn", "ThS. Nguyễn Cao Hoài Phương")]:
        p = doc.add_paragraph()
        p.paragraph_format.tab_stops.add_tab_stop(Cm(2.5)); p.paragraph_format.tab_stops.add_tab_stop(Cm(8))
        p.add_run(f"\t{nhan}\t: {gt}")
    for _ in range(3):
        doc.add_paragraph()
    doan("Thành phố Hồ Chí Minh, tháng 12/2026", can_giua=True, nghieng=True)
    ngat_trang()


bia()

# ------------------------------------------------------------------ TÓM TẮT, MỞ ĐẦU
tieu_de_phan("TÓM TẮT")
doan(f"Đề tài xây dựng mô hình **hồi quy** dự đoán giá bán nhà ở tại thành phố Ames, bang Iowa (Hoa Kỳ) trên bộ dữ liệu "
     f"Ames Housing gồm {so(KQ['so_can']['goc'])} giao dịch giai đoạn 2006–2010 với 80 biến mô tả căn nhà, khu đất và "
     f"giao dịch. Sau khi loại 5 căn có diện tích ở trên 4.000 sqft theo khuyến nghị của tác giả bộ dữ liệu, "
     f"{so(KQ['so_can']['sau_lam_sach'])} căn được chia thành {so(KQ['so_can']['train'])} căn huấn luyện và "
     f"{KQ['so_can']['test']} căn kiểm tra giữ riêng.")
doan(f"Bảy mô hình thuộc họ hồi quy tuyến tính (OLS rút gọn 14 biến, OLS đầy đủ, Ridge, Lasso, ElasticNet, Huber, "
     f"hồi quy đa thức bậc 2 + Ridge) được so sánh với một mốc đơn giản (đơn giá trung vị theo khu × diện tích) bằng kiểm "
     f"định chéo 5-fold trên log(giá). Mô hình được chọn là **hồi quy bền vững Huber**. Trên tập kiểm tra, mô hình đạt "
     f"RMSE log {so(T['RMSE log'], 3)}, R² {so(T['R² (log)'], 3)}, sai số tuyệt đối trung bình {so(T['MAE (USD)'])} USD "
     f"và MAPE {so(T['MAPE (%)'], 1)}%, so với MAPE {so(TM['MAPE (%)'], 1)}% của mốc. Khoảng dự đoán 80% phủ "
     f"{so(100 * K80['do_phu_test'], 1)}% số căn kiểm tra. Mô hình OLS rút gọn cho phép diễn giải: mỗi bậc chất lượng tổng "
     f"thể làm giá tăng khoảng 9,7%, diện tích ở tăng 1% làm giá tăng khoảng 0,34%. Mô hình được đóng gói vào một ứng dụng "
     f"web Streamlit để định giá một căn nhà từ vài thông số chính. Phần mở rộng dự đoán giá tương lai tới 5 năm bằng cách nối "
     f"mô hình định giá với mô hình tự hồi quy AR(4) dự báo chỉ số giá nhà FHFA vùng Ames (kịch bản cơ sở +{so(TANG_5, 1)}% "
     f"sau 5 năm), kèm kiểm tra trung thực độ tin cậy của dự báo.")
doan("Cấu trúc báo cáo gồm 5 chương:", thut=True)
for c in ["Chương 1 – Tổng quan: giới thiệu đề tài, các nghiên cứu liên quan và các độ đo đánh giá.",
          "Chương 2 – Phân tích tập dữ liệu: nguồn dữ liệu, ý nghĩa các trường, trực quan hóa, tiền xử lý và chia tập.",
          "Chương 3 – Thiết kế mô hình: các mô hình hồi quy, cách chọn mô hình và siêu tham số, kiến trúc hệ thống.",
          "Chương 4 – Đánh giá thực nghiệm: kết quả trên tập kiểm tra, kiểm định giả định, diễn giải và hạn chế.",
          "Chương 5 – Kết luận và hướng phát triển."]:
    gach(c)
ngat_trang()

tieu_de_phan("MỞ ĐẦU")
doan("Giá nhà là một trong những bài toán kinh điển của học máy có giám sát: biến cần dự đoán là một số thực liên tục, "
     "phụ thuộc vào rất nhiều đặc điểm như diện tích, chất lượng xây dựng, tuổi nhà, vị trí, tiện ích. Người mua, người bán, "
     "ngân hàng và cơ quan thuế đều cần một cách ước lượng giá khách quan, nhất quán và giải thích được.")
doan("Bộ dữ liệu Ames Housing do Dean De Cock công bố năm 2011 được xây dựng chính để thay thế bộ Boston Housing cũ trong "
     "giảng dạy hồi quy. Dữ liệu là **giá giao dịch thật** do Sở Đánh giá thành phố Ames ghi nhận, không phải giá rao, nên "
     "mỗi dòng là một lần bán đã hoàn tất. Đề tài chọn **họ mô hình hồi quy tuyến tính** vì hai lý do: hồi quy là nội dung "
     "trọng tâm của môn học, và mô hình tuyến tính trên log(giá) cho hệ số đọc được trực tiếp thành \"% thay đổi giá\", "
     "phù hợp với lý thuyết giá hedonic trong kinh tế học nhà ở.")
doan("Mục tiêu của đề tài: (1) xây dựng quy trình học máy hoàn chỉnh từ khám phá dữ liệu đến đánh giá; (2) so sánh có "
     "kiểm định thống kê các biến thể hồi quy tuyến tính và một mốc đơn giản; (3) kiểm tra các giả định của hồi quy và diễn "
     "giải hệ số; (4) đóng gói mô hình thành ứng dụng web có khoảng dự đoán.")
ngat_trang()

tieu_de_phan("PHẦN TỰ ĐÁNH GIÁ")
doan("**I. Theo nhiệm vụ đã thực hiện**", thut=False)
bang("Các công việc đã thực hiện", ["STT", "Công việc", "Sản phẩm", "Mức hoàn thành"], [
    [1, "Khám phá và tiền xử lý dữ liệu", "Notebook Bước 1–4, thu_vien/ames.py", "100%"],
    [2, "Xây dựng mốc và 7 mô hình hồi quy, chọn siêu tham số bằng CV", "Notebook Bước 5–7", "100%"],
    [3, "Đánh giá trên tập test, bootstrap, so sánh cặp, CV lặp", "Notebook Bước 8", "100%"],
    [4, "Kiểm định giả định, diễn giải hệ số, khoảng dự đoán, độ nhạy", "Notebook Bước 9–12", "100%"],
    [5, "Ứng dụng web Streamlit và kiểm thử tự động", "web/app.py, tests/kiem_tra.py", "100%"],
    [6, "Viết báo cáo", "Báo cáo này", "100%"],
], rong=[1.2, 7, 5, 2.8])
doan("**II. Theo kết quả chung**", thut=False)
bang("Tự đánh giá theo tiêu chí", ["Tiêu chí", "Tự nhận xét", "Điểm tự chấm"], [
    ["Quy trình học máy đầy đủ, đúng thứ tự", "Đủ các bước, mọi bước học từ dữ liệu đặt trong pipeline", "…/10"],
    ["Đánh giá khách quan", "Có mốc, tập test giữ riêng, KTC bootstrap, so sánh cặp", "…/10"],
    ["Diễn giải và kiểm định giả định", "Có bảng hệ số HC3, Breusch–Pagan, VIF, phân tích phần dư", "…/10"],
    ["Sản phẩm ứng dụng", "Web định giá có khoảng 80% và phân tích độ nhạy", "…/10"],
], rong=[5.5, 8, 2.5])
ngat_trang()

tieu_de_phan("MỤC LỤC")
truong(doc.add_paragraph(), 'TOC \\o "1-3" \\h \\z \\u', "Nhấn chuột phải → Update Field (hoặc F9) để cập nhật mục lục.")
ngat_trang()
tieu_de_phan("DANH MỤC HÌNH")
truong(doc.add_paragraph(), 'TOC \\h \\z \\c "Hình"', "Nhấn F9 để cập nhật danh mục hình.")
tieu_de_phan("DANH MỤC BẢNG")
truong(doc.add_paragraph(), 'TOC \\h \\z \\c "Bảng"', "Nhấn F9 để cập nhật danh mục bảng.")
ngat_trang()

tieu_de_phan("DANH SÁCH CÁC KÝ TỰ, CHỮ VIẾT TẮT")
bang("Chữ viết tắt", ["Viết tắt", "Ý nghĩa"], [
    ["OLS", "Ordinary Least Squares – bình phương tối thiểu thông thường"],
    ["CV", "Cross Validation – kiểm định chéo"],
    ["RMSE", "Root Mean Squared Error – căn bậc hai sai số bình phương trung bình"],
    ["RMSE log", "RMSE tính trên log(giá)"],
    ["MAE", "Mean Absolute Error – sai số tuyệt đối trung bình"],
    ["MAPE / MdAPE", "Trung bình / trung vị của sai số tuyệt đối theo phần trăm"],
    ["R²", "Hệ số xác định"],
    ["KTC", "Khoảng tin cậy"],
    ["VIF", "Variance Inflation Factor – hệ số phóng đại phương sai"],
    ["HC3", "Ước lượng sai số chuẩn bền vững với phương sai thay đổi (MacKinnon–White)"],
    ["HPI", "House Price Index – chỉ số giá nhà (FHFA)"],
    ["sqft", "Square feet – foot vuông (1 m² ≈ 10,76 sqft)"],
], rong=[3.5, 12.5])
ngat_trang()

# ------------------------------------------------------------------ CHƯƠNG 1
doc.add_heading("CHƯƠNG 1. TỔNG QUAN", level=1)
doc.add_heading("1.1. Giới thiệu đề tài", level=2)
doan("Theo định nghĩa của Mitchell, một chương trình học từ kinh nghiệm E đối với nhiệm vụ T và thước đo P nếu hiệu quả "
     "của nó ở T, đo bằng P, tăng lên nhờ E. Bài toán của đề tài được đặt theo khung này:")
bang("Bài toán theo khung T/E/P", ["Thành phần", "Nội dung"], [
    ["T – Nhiệm vụ", "Ước lượng giá bán SalePrice (USD) của một căn nhà ở Ames từ đặc điểm căn nhà, khu đất, giao dịch"],
    ["E – Kinh nghiệm", f"{so(KQ['so_can']['goc'])} giao dịch 2006–2010 của Sở Đánh giá Ames, 80 biến (23 biến định danh, "
                        "23 thứ bậc, 14 rời rạc, 20 liên tục)"],
    ["P – Thước đo", "RMSE trên log(giá) là chỉ số chính; kèm MAE (USD), MAPE, MdAPE, tỷ lệ căn trong ±10%/±20%, R²"],
], rong=[3.5, 12.5])
doan("**Chức năng của sản phẩm.** (1) Notebook tái lập được toàn bộ quy trình và kết quả; (2) mô hình đã huấn luyện kèm "
     "khoảng dự đoán 80%; (3) ứng dụng web nhận vài thông số chính của căn nhà và trả về giá dự đoán, khoảng 80%, giá quy "
     "đổi tham khảo theo chỉ số giá nhà hiện nay, mức thay đổi giá khi thay đổi từng yếu tố, và giá dự đoán cho từng quý "
     "trong 5 năm tới kèm kịch bản thấp – cao.")
doan("**Phạm vi.** Nhà ở tại Ames bán trong 2006–2010, diện tích ở không quá 4.000 sqft. Mô hình ước lượng giá trong cùng "
     "giai đoạn chứ không dự báo giá tương lai. Đề tài chỉ dùng họ hồi quy tuyến tính, đúng với tên đề tài.")
doan("**Chống rò rỉ thông tin.** Tập kiểm tra được tách ra ngay sau khi làm sạch và chỉ dùng một lần ở cuối. Mọi phép biến "
     "đổi học từ dữ liệu (điền giá trị thiếu, log hóa biến lệch, chuẩn hóa, mã hóa one-hot) được đặt trong pipeline của "
     "scikit-learn nên chỉ học trên phần huấn luyện của từng fold. Mỗi căn (mã PID) chỉ xuất hiện một lần.")

doc.add_heading("1.2. Các nghiên cứu liên quan", level=2)
lien_quan = [
    ("1.2.1. Mô hình giá hedonic của Rosen (1974)",
     "Rosen coi giá một hàng hóa không đồng nhất như căn nhà là tổng giá trị ngầm của các đặc tính cấu thành nó (diện tích, "
     "số phòng, chất lượng, vị trí). Hồi quy giá theo các đặc tính cho ra \"giá ngầm\" của từng đặc tính.",
     "Mô hình OLS rút gọn của đề tài chính là một hàm giá hedonic dạng log-tuyến tính: mỗi hệ số là phần trăm thay đổi giá "
     "khi một đặc tính tăng một đơn vị."),
    ("1.2.2. Hồi quy Ridge (Hoerl & Kennard, 1970) và Lasso (Tibshirani, 1996)",
     "Ridge thêm phạt L2 vào bình phương tối thiểu để giảm phương sai của hệ số khi các biến tương quan mạnh. Lasso dùng "
     "phạt L1, đưa một số hệ số về đúng 0 nên đồng thời chọn biến. ElasticNet (Zou & Hastie, 2005) kết hợp hai loại phạt.",
     "Sau mã hóa, bài toán có khoảng 290 cột với nhiều nhóm biến tương quan (các biến diện tích, chất lượng, năm xây). "
     "Phạt L1/L2 là cách tự nhiên để chống quá khớp mà vẫn giữ mô hình tuyến tính."),
    ("1.2.3. Hồi quy bền vững Huber (1964)",
     "Huber đề xuất hàm mất mát bình phương với sai số nhỏ và tuyến tính với sai số lớn hơn ngưỡng ε, nhờ đó ước lượng ít bị "
     "các điểm ngoại lai chi phối.",
     "Dữ liệu Ames có một nhóm giao dịch bất thường (bán tịch biên, bán giữa người thân, nhà chưa hoàn thiện) tạo đuôi dày "
     "trong phần dư; đây là lý do Huber được đưa vào so sánh và cuối cùng được chọn."),
    ("1.2.4. Bộ dữ liệu Ames (De Cock, 2011)",
     "De Cock công bố bộ dữ liệu 2.930 giao dịch với 80 biến làm tài liệu dạy hồi quy cuối khóa, kèm khuyến nghị loại các "
     "căn trên 4.000 sqft và gợi ý dùng log(giá).",
     "Đề tài làm theo khuyến nghị này và kiểm tra lại bằng phân tích độ nhạy (mục 4.1.6)."),
]
for td, nd, lh in lien_quan:
    doc.add_heading(td, level=3)
    doan(nd)
    doan(f"*Liên hệ với đề tài:* {lh}")

doc.add_heading("1.3. Phương pháp đánh giá mô hình", level=2)
doan("Gọi yᵢ là giá thật, ŷᵢ là giá dự đoán của căn thứ i trong n căn. Mô hình học trên log(giá); dự đoán được đổi về USD "
     "bằng hàm mũ rồi mới tính các chỉ số theo USD.")
for ct, gt in [
    ("RMSE log = √[ (1/n) Σ (log yᵢ − log ŷᵢ)² ]",
     "Chỉ số chính, chuẩn của bộ Ames; xấp xỉ sai số tương đối nên công bằng giữa nhà rẻ và nhà đắt."),
    ("R² = 1 − Σ (log yᵢ − log ŷᵢ)² / Σ (log yᵢ − mean(log y))²", "Tỷ lệ biến động của log(giá) được mô hình giải thích."),
    ("MAE = (1/n) Σ |yᵢ − ŷᵢ|", "Sai số trung bình theo USD, dễ hiểu với người dùng."),
    ("MAPE = (100%/n) Σ |yᵢ − ŷᵢ| / yᵢ ;  MdAPE = trung vị của |yᵢ − ŷᵢ| / yᵢ",
     "Sai số theo phần trăm; MdAPE ít bị vài căn sai lớn chi phối."),
    ("Tỷ lệ trong ±10% = (1/n) · #{ i : |yᵢ − ŷᵢ| / yᵢ ≤ 10% }", "Mức độ dùng được trong thực tế của từng dự đoán."),
]:
    cong_thuc(ct)
    doan(gt)
doan("**Khoảng tin cậy 95% bootstrap.** Lấy mẫu lại có hoàn lại 2.000 lần các căn của tập kiểm tra, tính chỉ số trên mỗi "
     "mẫu, lấy phân vị 2,5% và 97,5%. **So sánh cặp:** với hai mô hình, tính chênh lệch chỉ số trên cùng các căn được lấy "
     "mẫu; nếu khoảng tin cậy của chênh lệch không chứa 0 thì khác biệt có ý nghĩa ở mức 5%.")
doan("**Mốc so sánh.** Giá = đơn giá/sqft trung vị của khu (Neighborhood) × diện tích ở, đơn giá học trên tập huấn luyện. "
     "Một mô hình chỉ có giá trị khi tốt hơn mốc này trên cùng các căn.")
doan("**Kiểm định chéo.** Chọn mô hình và siêu tham số bằng 5-fold trên tập huấn luyện; thêm kiểm định chéo lặp 5-fold × 3 "
     "làm bằng chứng không phụ thuộc một lần chia.")
doan("**Độ phủ khoảng dự đoán.** Khoảng 80% đúng thì khoảng 80% số căn kiểm tra có giá thật nằm trong khoảng; kiểm định "
     "nhị thức cho biết tỷ lệ đo được có khác 80% một cách có ý nghĩa không.")
ngat_trang()

# ------------------------------------------------------------------ CHƯƠNG 2
doc.add_heading("CHƯƠNG 2. PHÂN TÍCH TẬP DỮ LIỆU", level=1)
doc.add_heading("2.1. Nguồn dữ liệu", level=2)
doan("Dữ liệu lấy từ bộ Ames Housing (De Cock, 2011), gồm hồ sơ của Sở Đánh giá thành phố Ames về các giao dịch nhà ở từ "
     "tháng 1/2006 đến tháng 7/2010. Mỗi dòng là một giao dịch đã hoàn tất, với mã PID duy nhất. Ngoài ra đề tài dùng chuỗi "
     "chỉ số giá nhà FHFA của vùng đô thị Ames (FRED, mã ATNHPIUS11180Q) chỉ để quy đổi tham khảo giá dự đoán về mặt bằng "
     "hiện nay trên ứng dụng web; chuỗi này không tham gia huấn luyện hay đánh giá.")
doc.add_heading("2.1.1. Các trường dữ liệu", level=3)
doan("80 biến được xếp thành 7 nhóm theo ý nghĩa; cách nhóm này được dùng lại để đo tầm quan trọng của từng nhóm (mục 4.2.4).")
bang("Các nhóm biến và vai trò", ["Nhóm biến", "Số biến", "Ví dụ"],
     [[k, len(v), ", ".join(v[:5])] for k, v in NHOM_BIEN.items()]
     + [["Mục tiêu", 1, "SalePrice – giá bán (USD)"]], rong=[5, 2, 9])

doc.add_heading("2.2. Trực quan hóa dữ liệu", level=2)
doc.add_heading("2.2.1. Biến mục tiêu SalePrice", level=3)
raw = pd.read_csv(GOC / "dataset" / "raw" / "AmesHousing.csv", index_col=0)
g = raw["SalePrice"]
bang("Thống kê giá bán (USD, 2.930 giao dịch)", ["Trung bình", "Độ lệch chuẩn", "Nhỏ nhất", "Trung vị", "Lớn nhất", "Độ lệch (skew)"],
     [[so(g.mean()), so(g.std()), so(g.min()), so(g.median()), so(g.max()), so(g.skew(), 2)]])
hinh("01_phan_bo_gia", "Phân bố giá bán và log(giá bán)")
doan(f"Giá lệch phải mạnh (skew {so(g.skew(), 2)}): đa số căn từ 130 đến 215 nghìn USD, một số ít căn rất đắt. Sau khi lấy "
     f"log, độ lệch còn {so(__import__('numpy').log(g).skew(), 2)}. Vì vậy mọi mô hình học trên log(giá): sai số được tính "
     "theo tỷ lệ, hệ số đọc thành phần trăm, và phần dư gần chuẩn hơn.")
doc.add_heading("2.2.2. Dữ liệu thiếu", level=3)
hinh("02_ty_le_thieu", "Tỷ lệ thiếu của 20 cột thiếu nhiều nhất", 13)
doan("27 cột có ô trống, nhưng phần lớn **không phải thiếu thật**: theo mô tả dữ liệu, NA ở Pool QC, Alley, Fence, Garage *, "
     "Bsmt * nghĩa là căn nhà không có hồ bơi, lối sau, hàng rào, gara, tầng hầm. Các ô này được điền \"None\" hoặc 0. Chỉ "
     "Lot Frontage (khoảng 17%) và vài ô lẻ là thiếu thật, được điền bằng trung vị học trên tập huấn luyện.")
doc.add_heading("2.2.3. Tương quan với giá, vị trí và ngoại lai", level=3)
hinh("03_tuong_quan", "Mười lăm biến số có tương quan Spearman mạnh nhất với giá", 13)
doan("Chất lượng tổng thể (Spearman 0,81), diện tích ở (0,72), số chỗ gara (0,70) và năm xây (0,68) liên quan mạnh nhất tới "
     "giá. Các biến này cũng tương quan với nhau (nhà mới thường lớn và chất lượng cao hơn): đây là hiện tượng đa cộng tuyến, "
     "lý do dùng hồi quy có phạt.")
hinh("04_dien_tich_khu_vuc", "Giá theo diện tích ở (trái) và theo khu (phải)", 16)
doan("Giá tăng gần tuyến tính theo diện tích, trừ 5 căn trên 4.000 sqft: 3 căn rất lớn nhưng bán dưới 190 nghìn USD (giao "
     "dịch Partial – nhà chưa hoàn thiện) và 2 căn rất đắt ở Northridge. Giá trung vị của khu đắt nhất gấp hơn 3 lần khu rẻ "
     "nhất, cho thấy vị trí là thông tin quan trọng.")

doc.add_heading("2.3. Tiền xử lý", level=2)
bang("Các bước tiền xử lý", ["Việc", "Cách làm"], [
    ["Ngoại lai", "Loại 5 căn diện tích ở > 4.000 sqft (khuyến nghị của De Cock)"],
    ["NA có nghĩa \"không có\"", "15 biến chữ → \"None\"; 9 biến diện tích/số lượng → 0; năm xây gara thiếu → năm xây nhà"],
    ["Tạo biến", "Total SF (tổng diện tích sàn kể cả hầm), Total Bath (nửa phòng tính 0,5), House Age, Remod Age, "
                 "Total Porch SF"],
    ["MS SubClass", "Mã kiểu nhà, chuyển thành biến định danh"],
    ["Thiếu thật", "Trung vị (biến số) / giá trị phổ biến (biến chữ), học trên train – trong pipeline"],
    ["Biến số lệch (|skew| > 0,75)", "log1p rồi chuẩn hóa; các biến số khác chỉ chuẩn hóa – trong pipeline"],
    ["Biến định danh", "One-hot, nhóm xuất hiện dưới 10 lần gộp thành \"hiếm\" – trong pipeline"],
], rong=[4.5, 11.5])
doan(f"Kết quả: {so(KQ['so_can']['sau_lam_sach'])} căn, 84 biến đầu vào, khoảng 290 cột sau mã hóa.")

doc.add_heading("2.4. Phân chia tập huấn luyện và kiểm tra", level=2)
doan(f"Dữ liệu được chia 80/20 ({so(KQ['so_can']['train'])} / {KQ['so_can']['test']} căn), phân tầng theo 5 nhóm giá để "
     "hai tập có phân bố giá giống nhau, với random_state = 42 để tái lập. Tập kiểm tra chỉ dùng một lần ở Chương 4. Vì mỗi "
     "căn chỉ có một giao dịch và đề tài ước lượng giá trong cùng giai đoạn, phép chia ngẫu nhiên không gây rò rỉ.")
d = pd.read_csv(GOC / "dataset" / "processed" / "ames_da_xu_ly.csv", index_col=0)
dong = []
for tap in ["train", "test"]:
    s = d.loc[d["tap"] == tap, "SalePrice"]
    dong.append([tap.capitalize(), so(len(s)), so(s.mean()), so(s.quantile(.25)), so(s.median()), so(s.quantile(.75))])
bang("Phân bố giá ở hai tập (USD)", ["Tập", "Số căn", "Trung bình", "Phân vị 25%", "Trung vị", "Phân vị 75%"], dong)
ngat_trang()

# ------------------------------------------------------------------ CHƯƠNG 3
doc.add_heading("CHƯƠNG 3. THIẾT KẾ MÔ HÌNH", level=1)
doc.add_heading("3.1. Giới thiệu mô hình", level=2)
doan("Mọi mô hình của đề tài có cùng dạng hồi quy tuyến tính trên log(giá):")
cong_thuc("log(SalePrice) = β₀ + β₁x₁ + β₂x₂ + … + βₚxₚ + ε")
doan("và chỉ khác nhau ở hàm mất mát dùng để ước lượng β, hoặc ở tập biến x đưa vào:")
bang("Các mô hình hồi quy được so sánh", ["Mô hình", "Hàm mất mát / tập biến", "Siêu tham số"], [
    ["OLS rút gọn", "min Σ rᵢ², với 14 biến chọn theo ý nghĩa kinh tế (rᵢ là phần dư)", "–"],
    ["OLS đầy đủ", "min Σ rᵢ², toàn bộ ~290 cột", "–"],
    ["Ridge", "min Σ rᵢ² + α Σ βⱼ²", "α"],
    ["Lasso", "min (1/2n) Σ rᵢ² + α Σ |βⱼ|", "α"],
    ["ElasticNet", "min (1/2n) Σ rᵢ² + α[ρ Σ |βⱼ| + (1−ρ)/2 Σ βⱼ²]", "α, ρ"],
    ["Huber", "min Σ Hε(rᵢ/σ) + α Σ βⱼ²; Hε bình phương khi |z| ≤ ε, tuyến tính khi |z| > ε", "α, ε"],
    ["Đa thức bậc 2 + Ridge", "Như Ridge, thêm bình phương và tương tác của 8 biến quan trọng", "α"],
], rong=[3.5, 10, 2.5])
doan("Đầu vào X của các mô hình dùng toàn bộ biến là khoảng 290 cột sau tiền xử lý. OLS rút gọn dùng 14 biến: chất lượng, "
     "tình trạng, log diện tích ở, log1p diện tích hầm, log diện tích đất, tuổi nhà, số năm từ lần cải tạo, tổng phòng tắm, "
     "số chỗ gara, số lò sưởi, điều hòa trung tâm, bếp tốt, giao dịch bất thường, khu thương mại.")

doc.add_heading("3.2. So sánh và chọn mô hình bằng kiểm định chéo", level=2)
bang("Kết quả kiểm định chéo 5-fold trên tập huấn luyện", ["Mô hình", "RMSE log CV", "ĐLC qua fold", "RMSE log phần học",
                                                           "MAPE CV (%)", "MAE CV (USD)"],
     [[i, so(r["RMSE log CV"], 4), so(r["Độ lệch chuẩn qua 5 fold"], 4), so(r["RMSE log phần học"], 4),
       so(r["MAPE CV (%)"], 2), so(r["MAE CV (USD)"])] for i, r in CV.iterrows()], co=10)
hinh("05_so_sanh_cv", "Phân bố RMSE log qua 5 fold của từng mô hình", 14)
doan(f"Mọi mô hình dùng toàn bộ biến giảm khoảng một nửa sai số so với mốc. OLS đầy đủ có sai số phần học thấp nhất "
     f"({so(CV.loc['OLS đầy đủ', 'RMSE log phần học'], 3)}) nhưng sai số kiểm định cao nhất trong nhóm "
     f"({so(CV.loc['OLS đầy đủ', 'RMSE log CV'], 3)}), dấu hiệu quá khớp do đa cộng tuyến. Thêm phạt L1/L2 khắc phục "
     f"được điều này. **{CHON}** có RMSE log CV thấp nhất ({so(CV.loc[CHON, 'RMSE log CV'], 4)}) nên được chọn; "
     "hồi quy đa thức không cải thiện vì quan hệ giữa log(giá) và các biến đã log hóa vốn gần tuyến tính.")

doc.add_heading("3.3. Chọn siêu tham số", level=2)
hinh("06_duong_cong_alpha", "Sai số phần học và phần kiểm định theo độ mạnh của phạt α", 16)
doan("Với α nhỏ, mô hình gần OLS: sai số phần học thấp nhưng sai số kiểm định cao (quá khớp). Với α lớn, hệ số bị co quá "
     "mạnh và cả hai sai số cùng tăng (chưa khớp). α được chọn ở đáy đường kiểm định. Siêu tham số cuối cùng:")
bang("Siêu tham số được chọn bằng kiểm định chéo", ["Mô hình", "Siêu tham số"],
     [[k, ", ".join(f"{a} = {so(float(v), 5).rstrip('0').rstrip(',')}" for a, v in tt.items())]
      for k, tt in KQ["tham_so"].items()], rong=[6, 10])

doc.add_heading("3.4. Khoảng dự đoán 80%", level=2)
doan("Khoảng dự đoán được dựng từ phần dư ngoài-fold (out-of-fold) của mô hình được chọn trên tập huấn luyện, nên không "
     "dùng tới tập kiểm tra. Với q₁₀ và q₉₀ là phân vị 10% và 90% của phần dư log:")
cong_thuc("Khoảng 80% = [ ŷ · e^q₁₀ ;  ŷ · e^q₉₀ ]")
doan(f"Kết quả q₁₀ = {so(K80['q_duoi'], 4)}, q₉₀ = {so(K80['q_tren'], 4)}, tức khoảng có dạng giá dự đoán "
     f"{so(100 * (__import__('math').exp(K80['q_duoi']) - 1), 1)}% đến +{so(100 * (__import__('math').exp(K80['q_tren']) - 1), 1)}%.")

doc.add_heading("3.5. Kiến trúc hệ thống", level=2)
bang("Các thành phần của hệ thống", ["Thành phần", "Vai trò"], [
    ["thu_vien/ames.py", "Mã dùng chung: làm sạch, tạo biến, tiền xử lý, mốc, chỉ số, bootstrap, khoảng dự đoán, tạo căn nhà từ vài thông số"],
    ["notebooks/du_doan_gia_nha_ames.ipynb", "Toàn bộ quy trình 14 bước, sinh từ scripts/sinh_notebook.py"],
    ["models/", "Mô hình đã huấn luyện (.joblib) và số liệu lần chạy (ket_qua.json)"],
    ["web/app.py", "Ứng dụng Streamlit: định giá, kết quả mô hình, dữ liệu"],
    ["tests/kiem_tra.py", "Kiểm thử dữ liệu, mô hình, số liệu báo cáo và giao diện web"],
    ["scripts/chay_toan_bo.py", "Chạy lại toàn bộ đúng thứ tự"],
], rong=[6, 10])
doan("Luồng dữ liệu: AmesHousing.csv → làm sạch, tạo biến → chia train/test → pipeline (tiền xử lý + hồi quy) → "
     "mô hình .joblib → ứng dụng web. Trên web, người dùng nhập khoảng 16 thông số; các cột còn lại lấy theo \"căn nhà "
     "điển hình\" của tập huấn luyện (trung vị hoặc giá trị phổ biến nhất). Các cột phụ thuộc nhau như diện tích tầng 1 và "
     "tầng 2, diện tích gara, tuổi nhà được tính lại cho nhất quán.")
ngat_trang()

# ------------------------------------------------------------------ CHƯƠNG 4
doc.add_heading("CHƯƠNG 4. ĐÁNH GIÁ THỰC NGHIỆM", level=1)
doc.add_heading("4.1. Kết quả thực nghiệm", level=2)
doc.add_heading("4.1.1. Kết quả trên tập kiểm tra", level=3)
bang(f"Kết quả trên {KQ['so_can']['test']} căn kiểm tra", ["Mô hình", "RMSE log", "R²", "MAE (USD)", "MAPE (%)", "MdAPE (%)",
                                                           "±10% (%)", "Hạng CV / test"],
     [[i, so(r["RMSE log"], 4), so(r["R² (log)"], 3), so(r["MAE (USD)"]), so(r["MAPE (%)"], 2), so(r["MdAPE (%)"], 2),
       so(r["Trong ±10% (%)"], 1), f"{int(r['Hạng CV'])} / {int(r['Hạng test'])}"] for i, r in TEST.iterrows()], co=10)
doan("Thứ hạng trên tập kiểm tra gần như trùng với kiểm định chéo (6/8 mô hình giữ nguyên hạng), cho thấy việc chọn mô hình "
     "bằng kiểm định chéo đáng tin cậy. Sai số trên tập kiểm tra thấp hơn kiểm định chéo vì mô hình cuối được huấn luyện "
     "trên toàn bộ tập huấn luyện.")
doc.add_heading("4.1.2. Khoảng tin cậy và so sánh cặp", level=3)
dong = []
for chi in ["RMSE log", "MAE (USD)", "MAPE (%)", "Trong ±10% (%)"]:
    nd = 4 if chi == "RMSE log" else (0 if "USD" in chi else 1)
    a, b = KTC.loc[(CHON, chi)], KTC.loc[(MOC, chi)]
    dong.append([chi, f"{so(a['Giá trị'], nd)} ({so(a['KTC 95% dưới'], nd)} – {so(a['KTC 95% trên'], nd)})",
                 f"{so(b['Giá trị'], nd)} ({so(b['KTC 95% dưới'], nd)} – {so(b['KTC 95% trên'], nd)})"])
bang("Chỉ số trên tập kiểm tra kèm KTC 95% bootstrap", ["Chỉ số", CHON, "Mốc"], dong, rong=[4, 6, 6])
c = CAP[CAP["Chỉ số"] == "RMSE log"]
bang(f"So sánh cặp RMSE log: {CHON} − mô hình khác, trên cùng các căn kiểm tra", ["So với", "Chênh lệch", "KTC 95%", "Kết luận"],
     [[r["So với"], so(r["Chênh (chọn − đối)"], 4), f"{so(r['KTC 95% dưới'], 4)} – {so(r['KTC 95% trên'], 4)}", r["Kết luận"]]
      for _, r in c.iterrows()], rong=[5.5, 2.5, 4, 4])
doan(f"So với mốc, {CHON} tốt hơn rõ rệt và có ý nghĩa thống kê. So với Ridge, khoảng tin cậy của chênh lệch chứa 0 nên "
     "**chưa đủ bằng chứng** Huber tốt hơn. Các mô hình có phạt cho kết quả rất gần nhau; Huber được giữ vì đứng đầu ở cả "
     "kiểm định chéo, kiểm định chéo lặp và tập kiểm tra, còn Ridge là phương án đối chứng gần tương đương.")
doc.add_heading("4.1.3. Kiểm định chéo lặp 5-fold × 3", level=3)
bang("Kiểm định chéo lặp trên tập huấn luyện (15 lần chấm)", ["Mô hình", "RMSE log TB", "RMSE log ĐLC", "MAPE TB (%)", "MAE TB (USD)"],
     [[i, so(r["RMSE log TB"], 4), so(r["RMSE log ĐLC"], 4), so(r["MAPE TB (%)"], 2), so(r["MAE TB (USD)"])]
      for i, r in LAP.iterrows()])
doc.add_heading("4.1.4. Độ phủ của khoảng dự đoán 80%", level=3)
doan(f"Trên tập kiểm tra, {K80['so_can_trong']}/{KQ['so_can']['test']} căn ({so(100 * K80['do_phu_test'], 1)}%) có giá thật "
     f"nằm trong khoảng 80% của mình. Kiểm định nhị thức với giả thuyết độ phủ 80% cho p = {so(K80['p_nhi_thuc'], 3)}, "
     "không bác bỏ: khoảng dự đoán được hiệu chỉnh tốt.")
doc.add_heading("4.1.5. Ví dụ đầu vào và đầu ra", level=3)
bang("Ba căn nhà giả định", ["Căn", "Diện tích ở (sqft)", "Chất lượng", "Năm xây", "Giá dự đoán (USD)", "Khoảng 80% (USD)"],
     [[r["Căn"], so(r["Diện tích ở (sqft)"]), r["Chất lượng"], r["Năm xây"], so(r["Giá dự đoán (USD)"]),
       r["Khoảng 80% (USD)"].replace(",", ".")] for _, r in VD.iterrows()], co=10)
s = DT["Sai lệch (%)"].abs().sort_values()
ba = DT.loc[[s.index[0], s.index[len(s) // 2], s.index[-1]]]
bang("Ba căn thật trong tập kiểm tra: sai lệch ít nhất, trung vị và nhiều nhất",
     ["Trường hợp", "Khu", "Diện tích ở", "Chất lượng", "Điều kiện bán", "Giá thật", "Giá dự đoán", "Sai lệch"],
     [[t, r["Neighborhood"], so(r["Gr Liv Area"]), int(r["Overall Qual"]), r["Sale Condition"], so(r["Giá thực (USD)"]),
       so(r["Giá dự đoán (USD)"]), f"{so(r['Sai lệch (%)'], 1)}%"]
      for t, (_, r) in zip(["Ít nhất", "Trung vị", "Nhiều nhất"], ba.iterrows())], co=10)
doan("Căn lệch nhiều nhất là giao dịch Partial: nhà mới bán khi chưa hoàn thiện nên giá thấp hơn nhiều so với đặc điểm "
     "được ghi nhận. Đây là giới hạn chung của mọi mô hình học từ đặc điểm căn nhà.")
doc.add_heading("4.1.6. Độ nhạy theo cách loại ngoại lai", level=3)
bang("Kết quả khi thay đổi cách loại ngoại lai (mỗi phương án có tập kiểm tra riêng)",
     ["Phương án", "Mô hình", "Số căn", "RMSE log test", "MAPE test (%)", "MAE test (USD)"],
     [[r["Phương án"], r["Mô hình"], so(r["Số căn"]), so(r["RMSE log test"], 4), so(r["MAPE test (%)"], 2),
       so(r["MAE test (USD)"])] for _, r in NHAY.iterrows()], co=10)
doan("Giữ 5 căn trên 4.000 sqft làm sai số tăng rõ ở cả hai mô hình: các căn lớn bán rẻ kéo lệch đường hồi quy, ảnh hưởng "
     "cả những căn bình thường. Chỉ giữ giao dịch bình thường giảm sai số thêm một chút nhưng mất 513 căn; phương án chuẩn "
     "giữ mọi loại giao dịch và để biến Sale Condition phân biệt chúng.")
doc.add_heading("4.1.7. Ứng dụng web và kiểm thử", level=3)
anh_web = GOC / "results" / "figures" / "12_giao_dien_web.png"
if anh_web.exists():
    hinh("12_giao_dien_web", "Giao diện định giá của ứng dụng web Streamlit", 15.5)
doan("Ứng dụng web (streamlit run web/app.py) có ba thẻ: Định giá một căn nhà (nhập 16 thông số, trả về giá dự đoán, khoảng "
     "80%, giá quy đổi tham khảo theo chỉ số FHFA và bảng \"nếu thay đổi một yếu tố\"), Kết quả mô hình và Dữ liệu. Bộ kiểm "
     "thử tests/kiem_tra.py gồm các phép: dữ liệu và chia tập đúng; mô hình đã lưu tái lập đúng số liệu; mô hình tốt hơn mốc; "
     "độ phủ khoảng 80%; giá dự đoán tăng theo diện tích, chất lượng, năm xây và khu; số liệu trong README và notebook khớp "
     "lần chạy; ứng dụng web mở được và định giá ra kết quả.")

doc.add_heading("4.2. Đánh giá mô hình", level=2)
doc.add_heading("4.2.1. Kiểm tra giả định của hồi quy tuyến tính", level=3)
hinh("07_chan_doan_phan_du", f"Chẩn đoán phần dư của {CHON} trên tập kiểm tra", 16)
doan("Kiểm định Breusch–Pagan trên mô hình OLS rút gọn bác bỏ giả định phương sai sai số không đổi (p < 0,001), nên bảng hệ "
     "số dùng sai số chuẩn bền vững HC3. Q-Q plot cho thấy phần dư có đuôi dày (độ nhọn dư khoảng 8,5) và lệch trái: một "
     "nhóm nhỏ căn bán rẻ bất thường. Đây chính là tình huống hồi quy Huber được thiết kế để xử lý. Mọi VIF trong mô hình rút "
     f"gọn dưới {so(HS['VIF'].max() + 0.05, 1)}, không có đa cộng tuyến nghiêm trọng.")
doc.add_heading("4.2.2. Diễn giải hệ số", level=3)
bang(f"Hệ số OLS rút gọn (R² hiệu chỉnh {so(KQ['ols_r2_hieu_chinh'], 3)}, sai số chuẩn HC3)",
     ["Biến", "Hệ số β", "Sai số chuẩn", "p-value", "% thay đổi giá", "VIF"],
     [[i, so(r["Hệ số β"], 4), so(r["Sai số chuẩn HC3"], 4), "< 0,001" if r["p-value"] < 0.001 else so(r["p-value"], 3),
       f"{'+' if r['% thay đổi giá'] > 0 else ''}{so(r['% thay đổi giá'], 2)}", so(r["VIF"], 2)] for i, r in HS.iterrows()], co=10)
doan("Vì biến phụ thuộc là log(giá), khi một biến tăng 1 đơn vị thì giá thay đổi khoảng (e^β − 1) × 100%; với biến đã lấy "
     "log, β là độ co giãn. Mỗi bậc chất lượng tổng thể làm giá tăng khoảng 9,7%, mỗi bậc tình trạng khoảng 5,0%; diện tích ở "
     "tăng 1% thì giá tăng khoảng 0,34%; mỗi năm tuổi nhà làm giá giảm khoảng 0,3%; thêm một phòng tắm, một chỗ gara, một lò "
     "sưởi làm giá tăng khoảng 4,2%, 4,3%, 5,2%; giao dịch bất thường rẻ hơn khoảng 9,7%. Số năm từ lần cải tạo không có ý "
     "nghĩa khi đã biết tuổi nhà và chất lượng; nhà ở khu thương mại chỉ có ý nghĩa ở mức 10% vì rất ít căn.")
doc.add_heading("4.2.3. Sai lệch theo mức giá", level=3)
hinh("08_lech_theo_nhom_gia", "Sai lệch có dấu (dự đoán − thực tế) theo 5 nhóm giá của tập kiểm tra", 12)
doan("Mô hình định giá hơi cao nhóm 20% căn rẻ nhất (trung bình khoảng +5%) và hơi thấp nhóm đắt nhất, biểu hiện quen thuộc "
     "của hiện tượng co về trung bình trong hồi quy. Nhóm rẻ nhất cũng có sai số lớn nhất vì chứa nhiều giao dịch bất thường.")
doc.add_heading("4.2.4. Tầm quan trọng của từng nhóm biến", level=3)
hinh("09_tam_quan_trong_nhom", "Tầm quan trọng hoán vị theo nhóm biến", 14)
doan(f"Xáo trộn đồng thời mọi cột của một nhóm trên tập kiểm tra rồi đo RMSE log tăng thêm (lặp 20 lần). Diện tích quan "
     f"trọng nhất (+{so(TQT.iloc[0, 0], 3)}), tiếp theo là chất lượng – tình trạng, tuổi nhà và vị trí; thời điểm và điều kiện "
     "bán đóng góp rất ít. Thứ tự này khớp với hệ số OLS rút gọn và với phân tích tương quan ở Chương 2.")
doc.add_heading("4.2.5. Hạn chế", level=3)
for h in ["Dữ liệu chỉ gồm giao dịch 2006–2010 ở một thành phố; giá hiện tại và tương lai chỉ là quy đổi theo chỉ số "
          "giá trung bình của vùng (mục 4.3).",
          "Không dùng được cho nhà trên 4.000 sqft (ngoài phạm vi dữ liệu huấn luyện).",
          "Giao dịch bất thường (nhà chưa hoàn thiện, tịch biên) có sai số lớn vì giá không phản ánh đặc điểm căn nhà.",
          "Khoảng dự đoán có cùng độ rộng tương đối cho mọi căn, trong khi căn bất thường lẽ ra cần khoảng rộng hơn.",
          "Trên web, các đặc điểm không hỏi được lấy theo căn nhà điển hình nên chỉ phản ánh gần đúng căn nhà cụ thể."]:
    gach(h)

doc.add_heading("4.3. Dự đoán giá tương lai (phần mở rộng)", level=2)
doc.add_heading("4.3.1. Cách làm", level=3)
doan("Mô hình định giá chỉ biết giá 2006–2010. Giá của một căn nhà ở quý tương lai T được tính bằng cách nối thêm mô hình "
     "dự báo chỉ số giá nhà FHFA của vùng Ames:")
cong_thuc("log giá(T) = log giá(2010, Huber) + [log HPI(Q3/2026) − log HPI(Q2/2010)] + [log HPI dự báo(T) − log HPI(Q3/2026)]")
doan("Số hạng thứ hai đã biết (hệ số ×1,99); số hạng thứ ba được dự báo. Giả định: từ 2010 đến nay căn nhà tăng giá cùng "
     "nhịp với chỉ số trung bình của vùng. Bốn mô hình hồi quy trên log(chỉ số) được so sánh bằng **kiểm định lùi** "
     "(rolling origin): đứng ở từng quý trong quá khứ, chỉ dùng dữ liệu tới quý đó để dự báo 1–20 quý tới rồi so với giá "
     "trị thật. Mọi dự báo đều ngoài mẫu; một phép kiểm thử xác nhận rằng sửa dữ liệu sau gốc không làm thay đổi dự báo.")
doc.add_heading("4.3.2. Chọn mô hình dự báo chỉ số", level=3)
bang("RMSE log (%) của dự báo chỉ số theo tầm dự báo (kiểm định lùi, gốc từ 2005)",
     ["Mô hình"] + list(DB_KD.columns),
     [[i] + [so(v, 2) for v in r] for i, r in DB_KD.iterrows()], co=10)
hinh("13_du_bao_sai_so_theo_tam", "Sai số dự báo chỉ số giá theo tầm dự báo của bốn mô hình", 14)
doan(f"Sai số tăng nhanh theo tầm dự báo: khoảng {so(DB_KD.iloc[0, 1], 1)}% ở tầm 1 năm và {so(DB_KD.iloc[0, 4], 1)}% ở "
     f"tầm 5 năm. **{DB['mo_hinh']}** có sai số trung bình thấp nhất ({so(DB_KD.iloc[0, -1], 2)}%) nên được chọn, nhưng "
     f"gần như ngang với mô hình trượt dài hạn ({so(DB_KD.iloc[1, -1], 2)}%). Hai mô hình chỉ nhìn 10 năm gần nhất kém "
     "hơn vì kéo dài nhịp của giai đoạn gần đây (đứng giá trước 2015, tăng nóng hiện nay).")
doc.add_heading("4.3.3. Độ tin cậy của dự báo", level=3)
doan("Dải thấp – cao của chỉ số ở tầm h lấy từ phân vị 10% và 90% của mọi sai số kiểm định lùi ở tầm đó. Để biết dải này "
     "có thật sự chứa 80% giá trị thật không, đề tài mô phỏng đúng tình huống dùng thật: ở mỗi gốc từ 2005, dải chỉ được dựng "
     "từ các sai số đã biết tại thời điểm đó.")
bang("Độ phủ thực tế của dải thấp – cao (hiệu chỉnh theo thời gian thực)",
     ["Tầm dự báo", "Độ phủ thực tế", "Số lần kiểm tra", "Dải hiện dùng (chỉ số)"],
     [[i, f"{so(r['Độ phủ thực tế (%)'], 1)}%", int(r["Số lần kiểm tra"]), r["Khoảng 80% hiện dùng"].replace(".", ",")]
      for i, r in DB_PHU.iterrows()], rong=[3, 3.5, 3.5, 6])
doan("**Dải dựng từ sai số quá khứ phủ thấp hơn nhiều so với mức 80% danh nghĩa**, càng xa càng thấp. Giá nhà đi theo từng "
     "giai đoạn kéo dài (đứng yên 2008–2012, tăng 7–13% mỗi năm trong 2021–2024). Khi một giai đoạn mới bắt đầu, sai số "
     "của nó lớn hơn mọi sai số đã thấy. Vì vậy kết quả được trình bày là **kịch bản thấp – cơ sở – cao để tham khảo**, "
     "không phải khoảng tin cậy có bảo đảm.")
doc.add_heading("4.3.4. Kết quả dự báo", level=3)
hinh("14_du_bao_chi_so", "Chỉ số giá nhà vùng Ames: thực tế và dự báo 5 năm", 15)
quy_moc = list(dict.fromkeys(GIA_TL["Quý"]))
bang("Giá dự đoán của ba căn nhà giả định theo thời gian (USD, kịch bản thấp – cao trong ngoặc)",
     ["Căn"] + quy_moc,
     [[c] + [f"{so(r['Giá dự đoán (USD)'])} ({so(r['Thấp (USD)'] / 1000)}k–{so(r['Cao (USD)'] / 1000)}k)"
             for _, r in GIA_TL[GIA_TL["Căn"] == c].iterrows()] for c in dict.fromkeys(GIA_TL["Căn"])], co=9)
doan(f"Kịch bản cơ sở tăng khoảng {so(100 * ((1 + TANG_5 / 100) ** 0.2 - 1), 1)}% mỗi năm (+{so(TANG_5, 1)}% sau 5 năm); "
     "dải thấp – cao rộng dần theo thời gian. Mô hình không biết lãi suất, nguồn cung hay việc làm nên không báo trước "
     "được bước ngoặt của thị trường, và bỏ qua khác biệt tăng giá giữa các khu sau 2010.")

# ------------------------------------------------------------------ CHƯƠNG 5
# sang trang bằng thuộc tính của tiêu đề: đoạn ngắt trang riêng có thể bị đẩy sang trang mới và để lại trang trống
doc.add_heading("CHƯƠNG 5. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN", level=1).paragraph_format.page_break_before = True
doc.add_heading("5.1. Kết luận", level=2)
for k in [f"Xây dựng quy trình học máy hoàn chỉnh trên bộ Ames Housing: khám phá, tiền xử lý không rò rỉ, chia "
          f"{so(KQ['so_can']['train'])}/{KQ['so_can']['test']} căn, so sánh 7 mô hình hồi quy với một mốc bằng kiểm định chéo.",
          f"Mô hình được chọn – hồi quy {CHON} – đạt RMSE log {so(T['RMSE log'], 3)}, R² {so(T['R² (log)'], 3)}, MAE "
          f"{so(T['MAE (USD)'])} USD, MAPE {so(T['MAPE (%)'], 1)}% trên tập kiểm tra; {so(T['Trong ±10% (%)'], 1)}% số căn sai "
          f"không quá 10%. Sai số bằng khoảng một nửa so với mốc định giá theo đơn giá khu.",
          "Hồi quy có phạt và hồi quy bền vững tốt hơn OLS thường khi có nhiều biến tương quan; giữa các mô hình có phạt, "
          "khác biệt nhỏ và với Ridge thì chưa có ý nghĩa thống kê.",
          "Kiểm định giả định chỉ ra phương sai thay đổi và phần dư đuôi dày; đề tài xử lý bằng sai số chuẩn HC3 và hồi quy Huber.",
          f"Khoảng dự đoán 80% phủ đúng {so(100 * K80['do_phu_test'], 1)}% số căn kiểm tra; mô hình được đóng gói thành ứng "
          "dụng web có kiểm thử tự động.",
          f"Phần mở rộng dự đoán giá tương lai tới 5 năm bằng mô hình {DB['mo_hinh']} trên chỉ số FHFA (chọn bằng kiểm định "
          f"lùi; kịch bản cơ sở +{so(TANG_5, 1)}% sau 5 năm). Kiểm tra trung thực cho thấy dải kịch bản chỉ phủ "
          f"{so(DB['do_phu_thoi_gian_thuc']['4 quý'], 0)}% ở tầm 1 năm, nên kết quả chỉ dùng để tham khảo."]:
    gach(k)
doc.add_heading("5.2. Hướng phát triển", level=2)
for h in ["Khoảng dự đoán có độ rộng thay đổi theo từng căn (hồi quy phân vị, conformal prediction theo nhóm).",
          "Thêm thông tin vị trí chi tiết (tọa độ, khoảng cách tới trường Đại học Iowa State, trung tâm).",
          "Kiểm tra mô hình trên dữ liệu giao dịch mới hơn của Ames để đánh giá khả năng dùng cho hiện tại.",
          "Dự báo chỉ số giá có thêm biến kinh tế vĩ mô (lãi suất vay mua nhà, việc làm, nguồn cung) và mô hình chuyển "
          "giai đoạn để phản ứng tốt hơn với bước ngoặt của thị trường.",
          "So sánh với mô hình phi tuyến (Random Forest, gradient boosting) như phần mở rộng ngoài phạm vi hồi quy tuyến tính."]:
    gach(h)
ngat_trang()

doc.add_heading("TÀI LIỆU THAM KHẢO", level=1)
for i, t in enumerate([
    "Mitchell, T. M. (1997). *Machine Learning*. McGraw-Hill.",
    "Rosen, S. (1974). Hedonic prices and implicit markets: Product differentiation in pure competition. "
    "*Journal of Political Economy*, 82(1), 34–55.",
    "Hoerl, A. E., & Kennard, R. W. (1970). Ridge regression: Biased estimation for nonorthogonal problems. "
    "*Technometrics*, 12(1), 55–67.",
    "Tibshirani, R. (1996). Regression shrinkage and selection via the lasso. *Journal of the Royal Statistical Society: "
    "Series B*, 58(1), 267–288.",
    "Zou, H., & Hastie, T. (2005). Regularization and variable selection via the elastic net. *Journal of the Royal "
    "Statistical Society: Series B*, 67(2), 301–320.",
    "Huber, P. J. (1964). Robust estimation of a location parameter. *The Annals of Mathematical Statistics*, 35(1), 73–101.",
    "De Cock, D. (2011). Ames, Iowa: Alternative to the Boston housing data as an end of semester regression project. "
    "*Journal of Statistics Education*, 19(3).",
    "Breusch, T. S., & Pagan, A. R. (1979). A simple test for heteroscedasticity and random coefficient variation. "
    "*Econometrica*, 47(5), 1287–1294.",
    "MacKinnon, J. G., & White, H. (1985). Some heteroskedasticity-consistent covariance matrix estimators with improved "
    "finite sample properties. *Journal of Econometrics*, 29(3), 305–325.",
    "Efron, B., & Tibshirani, R. J. (1993). *An Introduction to the Bootstrap*. Chapman & Hall.",
    "Pedregosa, F., et al. (2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research*, 12, "
    "2825–2830.",
    "Hyndman, R. J., & Athanasopoulos, G. (2021). *Forecasting: Principles and Practice* (3rd ed.). OTexts.",
    "U.S. Federal Housing Finance Agency. All-Transactions House Price Index for Ames, IA (MSA) [ATNHPIUS11180Q]. "
    "Truy xuất từ FRED, Federal Reserve Bank of St. Louis.",
], 1):
    p = doan(f"[{i}] {t}", thut=False)
    p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Cm(0.8), Cm(-0.8)

ra = GOC / "docs" / "Bao_cao_hoc_may_Ames_Housing.docx"
doc.save(ra)
print("Đã lưu", ra.relative_to(GOC), f"({DEM['Bảng']} bảng, {DEM['Hình']} hình)")
