# Dự đoán giá nhà bằng mô hình hồi quy trên bộ dữ liệu Ames Housing

Đề tài môn Học máy · MSSV 2324801030095

Học máy có giám sát (hồi quy) ước lượng **giá bán nhà ở tại Ames, Iowa** từ 80 đặc điểm của căn nhà, khu đất và giao dịch. Dữ liệu gồm 2.930 giao dịch trong giai đoạn 2006–2010 (De Cock, 2011). Đề tài so sánh **7 mô hình hồi quy tuyến tính** (OLS rút gọn, OLS đầy đủ, Ridge, Lasso, ElasticNet, Huber, đa thức bậc 2 + Ridge) với một mốc so sánh, kiểm định giả định, diễn giải hệ số, dựng khoảng dự đoán 80%, **dự đoán giá tương lai tới 5 năm** (nối với mô hình hồi quy dự báo chỉ số giá nhà FHFA), và có **ứng dụng web React + FastAPI** để định giá một căn nhà.

## Kết quả chính (tập test giữ riêng 585 căn)

| | Huber (mô hình được chọn) | Ridge (đối chứng) | Mốc: đơn giá khu × diện tích |
|---|---|---|---|
| RMSE log (chỉ số chính) | **0,102** (KTC 95% 0,089–0,115) | 0,104 | 0,213 |
| R² trên log(giá) | **0,936** | 0,933 | 0,721 |
| MAE | **11.791 USD** | 12.240 USD | 27.861 USD |
| MAPE | **7,2%** | 7,4% | 16,7% |
| Số căn sai trong ±10% | **78,8%** | 77,6% | 41,4% |
| RMSE log kiểm định chéo 5-fold (train) | 0,113 | 0,114 | 0,229 |

- Huber tốt hơn mốc có ý nghĩa thống kê. Trong so sánh cặp trên cùng các căn, RMSE log chênh −0,111 với KTC 95% từ −0,130 đến −0,093.
- Huber hơn Ridge theo RMSE log **chưa đủ bằng chứng** (KTC của chênh lệch chứa 0). Các mô hình có phạt cho kết quả gần như tương đương nhau.
- Khoảng dự đoán 80% phủ 479/585 căn test (81,9%).
- Mô hình diễn giải OLS 14 biến có R² hiệu chỉnh 0,885. Mỗi bậc chất lượng tổng thể cao hơn gắn với mức giá ước lượng cao hơn khoảng 9,7%, khi giữ cố định các biến khác trong mô hình (liên hệ, không phải tác động nhân quả). Diện tích ở lớn hơn 1% gắn với giá cao hơn khoảng 0,34%.

### Ba phép chấm thận trọng hơn (Bước 10.1, 11c, 11d của notebook)

| Phép chấm | RMSE log | MAPE | Độ phủ khoảng 80% |
|---|---|---|---|
| Chia ngẫu nhiên, dữ liệu đầy đủ (bảng trên) | 0,102 | 7,2% | 81,9% |
| **Theo thời gian:** học 2006–2009, chấm 341 giao dịch 2010 | 0,145 | 9,7% | 73,0% |
| ↳ chỉ 301 giao dịch bình thường năm 2010 | 0,096 | – | – |
| **Qua form web:** chỉ 16 trường, ngày bán 6/2010 (573 căn test) | 0,146 | 11,5% | 62,1% (khoảng cũ) / **82,5%** (khoảng riêng cho form) |

- Sai số năm 2010 tăng chủ yếu do giao dịch không bình thường; giao dịch bình thường vẫn ngang chia ngẫu nhiên. Phép thử này **không** kiểm chứng giá hiện tại.
- Kết quả nhập tay trên web có MAPE khoảng **11,5%**, không phải 7,2%. Form có xu hướng định giá cao hơn (trung vị +6%) vì các cột không hỏi lấy theo căn điển hình. Mô hình lưu thêm `q_duoi_form`, `q_tren_form` để web dùng khoảng 80% riêng cho form.
- Độ phủ theo nhóm: 20% căn rẻ nhất chỉ 65,8%, giao dịch không bình thường 69,4%; các nhóm còn lại 78–89% (`results/do_phu_theo_nhom.csv`).

## Dự đoán giá tương lai (Phần C)

Giá tương lai = giá mô hình (mặt bằng 2010) × mức tăng của chỉ số giá nhà FHFA vùng Ames: thực tế tới Q3/2026, sau đó dự báo bằng mô hình hồi quy. Có 4 mô hình hồi quy dự báo chỉ số được so bằng **kiểm định lùi theo thời gian**: mỗi lần dự báo chỉ dùng dữ liệu tới gốc dự báo, các gốc từ 2005 trở đi.

| Mô hình dự báo chỉ số | RMSE log 1 năm | RMSE log 5 năm | TB 1–20 quý |
|---|---|---|---|
| **Tự hồi quy AR(4) trên mức tăng** (được chọn) | 3,35% | 14,19% | 8,02% |
| Trượt dài hạn | 3,47% | 14,00% | 8,03% |
| Trượt 10 năm | 3,42% | 16,03% | 8,59% |
| Xu hướng tuyến tính 10 năm | 6,84% | 18,79% | 11,58% |

- **Kịch bản cơ sở:** giá tăng khoảng 4,2% mỗi năm (+22,6% sau 5 năm).
- **Dải thấp – cao** gộp sai số định giá từng căn và sai số dự báo chỉ số, nên rộng dần: khoảng −10%/+11% ở hiện tại, −21%/+19% sau 5 năm.
- **Kiểm tra trung thực:** loại dải này chỉ chứa giá trị thật khoảng **55%** số lần ở tầm 1 năm và **9%** ở tầm 5 năm, vì giá nhà đi theo từng giai đoạn (đứng yên 2008–2012, tăng nóng 2021–2024). Kết quả là **kịch bản tham khảo**, không phải khoảng tin cậy 80% có bảo đảm.

## Bắt đầu nhanh

Python ≥ 3.13 và Node.js ≥ 22.12. Chạy các lệnh từ thư mục gốc dự án.
```
pip install -r requirements.txt
npm --prefix web/frontend ci
npm --prefix web/frontend run build
python -m uvicorn web.api:app --host 127.0.0.1 --port 8501
```
Mở [web demo](http://localhost:8501). Activity Bar có ba mục Định giá, Mô hình và Dữ liệu. Trên điện thoại, ba mục chuyển thành thanh ngang kèm nhãn. Trang định giá mở sẵn kết quả của căn mặc định. Chọn căn mẫu hoặc sửa form rồi bấm **Định giá căn nhà** để cập nhật kết quả. Mục **Xu hướng 5 năm** dùng kết quả vừa tính.

- Khi trình chiếu trên laptop, mở **Mô hình → Giá thực tế** hoặc bấm **So với giá bán thực tế** ở khung kết quả. Bảng dùng 585 giao dịch tập kiểm tra từ `results/du_doan_tap_test.csv`, hiển thị giá bán, giá mô hình dự đoán và sai lệch theo từng căn.
- **Trợ lý AI** (mục Trợ lý, làm theo trợ lý của đề tài Phú Hòa): hỏi bằng tiếng Việt, ví dụ "Nhà 1.800 sqft ở College Creek, chất lượng 7, xây 2000 giá bao nhiêu?". Đặt biến môi trường `GROQ_API_KEY` (khóa Groq miễn phí, console.groq.com/keys) **trước khi** chạy uvicorn để bật chế độ AI: mô hình ngôn ngữ hiểu câu hỏi và gọi các hàm định giá / số liệu của đề tài như công cụ, nên mọi con số vẫn do mô hình Huber tính. Khóa chỉ nằm ở máy chủ. Không có khóa hoặc lỗi mạng thì trợ lý chạy **ngoại tuyến** (luật từ khóa + đọc thông số căn nhà trong câu). Mã: `web/tro_ly.py`, `web/frontend/src/Assistant.tsx`.
- Khi phát triển giao diện, giữ API trên cổng 8501 và chạy thêm `npm --prefix web/frontend run dev`. Vite chuyển tiếp yêu cầu API tới cùng mô hình.
- Bản Streamlit để đối chiếu chạy bằng `python -m streamlit run web/app.py --server.port 8502`.
- Tạo lại mô hình và kết quả từ notebook bằng `python scripts/chay_toan_bo.py` (~6 phút). Tạo báo cáo Word bằng `python scripts/tao_bao_cao.py`.
- Kiểm thử demo React trên Chrome bằng `python tests/kiem_tra_web.py` khi API và web đã chạy. Cần cài Playwright (`python -m pip install playwright`) và Google Chrome. Ảnh được lưu ở `test-artifacts/`.

Báo cáo Word mới tạo cần mở bằng Word và nhấn Ctrl+A rồi F9 để cập nhật mục lục và danh mục hình/bảng.
Chỉ chạy kiểm thử: `python tests/kiem_tra.py`. Lệnh này in ĐẠT / KHÔNG ĐẠT cho từng phép và thoát với mã 1 nếu có phép không đạt.

## Cấu trúc

Theo quy trình học máy của môn học: **dữ liệu → khám phá, tiền xử lý → mô hình → đánh giá → ứng dụng**.

```
dataset/
  raw/AmesHousing.csv         dữ liệu gốc (2.930 × 82), không sửa
  raw/hpi_ames_fhfa.csv       chỉ số giá nhà FHFA vùng Ames (FRED), dùng cho quy đổi và dự đoán giá tương lai (Phần C)
  processed/ames_da_xu_ly.csv dữ liệu đã làm sạch + cột tap (train/test)
notebooks/
  du_doan_gia_nha_ames.ipynb  BÀI CHÍNH = bản nộp (đã chạy, còn output): Phần A bước 1–7, Phần B 8–14, Phần C 15–18 (giá tương lai)
thu_vien/ames.py              mã dùng chung: làm sạch, tạo biến, tiền xử lý, mốc, chỉ số, bootstrap, khoảng dự đoán
thu_vien/du_bao.py            4 mô hình hồi quy dự báo chỉ số giá, kiểm định lùi, gộp hai nguồn sai số
scripts/
  sinh_notebook.py            mã sinh notebook (sửa notebook ở đây, không sửa .ipynb), ket_luan.md = ô kết luận
  chay_toan_bo.py             chạy lại toàn bộ đúng thứ tự
  tao_bao_cao.py              sinh báo cáo Word 5 chương từ models/ket_qua.json và results/
models/
  mo_hinh_ames.joblib         mô hình Huber + căn nhà điển hình + phân vị khoảng 80% (web dùng)
  mo_hinh_ridge_doi_chung.joblib
  ket_qua.json                toàn bộ số liệu CV / test / khoảng 80% của lần chạy
  du_bao_gia_tuong_lai.json   hệ số tăng giá và kịch bản thấp – cao cho hiện tại + 20 quý tới (web dùng)
results/                      bảng kết quả (.csv) và hình (figures/*.png) dùng cho báo cáo
web/api.py                    API định giá và phục vụ frontend đã build
web/frontend/                 React, TypeScript, Vite, CSS, Lucide và Recharts
web/dinh_gia.py               căn mẫu và hàm định giá dùng chung
web/app.py                    điểm vào ứng dụng Streamlit để đối chiếu: menu 7 trang theo 3 nhóm (Định giá, Mô hình, Dữ liệu)
web/chung.py                  phần dùng chung của các trang: nạp artifact, định dạng số, căn mẫu
web/trang/                    mỗi trang một file: dinh_gia, xu_huong, so_sanh_mo_hinh, chan_doan, du_bao_chi_so,
                              du_lieu, lam_sach
.streamlit/config.toml        theme của web (nền trắng kem, teal, xanh than)
tests/kiem_tra.py             kiểm thử dữ liệu, mô hình, giá tương lai (kể cả chống rò rỉ tương lai), số liệu README/notebook, web
docs/                         báo cáo Word và tài liệu ôn vấn đáp
```

## Quyết định chính và lý do

| Quyết định | Lý do |
|---|---|
| Học trên log(giá) | Giá lệch phải mạnh (skew 1,74 → −0,01). Sai số được tính theo tỷ lệ, hệ số đọc được thành "% thay đổi giá" |
| Loại 5 căn > 4.000 sqft | Khuyến nghị của tác giả bộ dữ liệu, xác định phạm vi dùng mô hình. Khi dữ liệu thô tự chia, RMSE log test là 0,130 so với 0,102, chủ yếu do 1 căn 5.642 sqft rơi vào tập test (Bước 11, 11b) |
| So sánh dữ liệu chưa làm sạch và đã làm sạch (Bước 11b) | Chỉ để đối chiếu, không dùng chọn mô hình. Cùng Huber, cùng 585 căn test: RMSE log 0,1022 so với 0,1017, KTC 95% của chênh lệch chứa 0 vì Huber bền vững với ngoại lai. Vẫn làm sạch để hiểu đúng NA "không có", diễn giải hệ số và giới hạn phạm vi |
| Chia train/test 80/20 phân tầng theo giá | Mỗi căn chỉ có một giao dịch nên không rò rỉ; tập test chỉ chấm một lần |
| Mọi bước học từ dữ liệu đặt trong `Pipeline` | Trung vị, log hóa, chuẩn hóa, one-hot chỉ học trên phần train của mỗi fold |
| Chọn mô hình bằng CV 5-fold, không theo test | Thứ hạng trên test gần như trùng CV (6/8 mô hình giữ nguyên hạng) |
| Huber | Phần dư có đuôi dày (độ nhọn dư khoảng 8,5) do giao dịch bất thường; Huber ít bị các căn này kéo lệch |
| Sai số chuẩn HC3 cho OLS | Breusch–Pagan bác bỏ giả định phương sai không đổi (p < 0,001) |

**Giới hạn:** mô hình định giá học từ giá 2006–2010. Giá hiện tại và tương lai giả định mọi căn tăng giá cùng nhịp chỉ số trung bình của vùng (×1,99 từ quý 2/2010 tới quý 3/2026), không phải định giá lại từng căn. Dự báo không biết trước các bước ngoặt của thị trường. Mô hình không dùng được cho nhà > 4.000 sqft.
