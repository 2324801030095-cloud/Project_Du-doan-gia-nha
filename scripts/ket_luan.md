**Việc đã làm.** Dự đoán giá bán nhà ở Ames (Iowa) từ 80 đặc điểm bằng **7 mô hình hồi quy tuyến tính** cùng một mốc so sánh đơn giản, theo đúng quy trình của môn học: khám phá dữ liệu, tiền xử lý (loại 5 căn > 4.000 sqft, điền NA có nghĩa, tạo 5 biến tổng hợp, log hóa biến lệch, one-hot), chia 2.340 căn train / 585 căn test, chọn mô hình và siêu tham số bằng kiểm định chéo 5-fold, rồi chấm **một lần** trên tập test.

**Kết quả chính** (tập test 585 căn, KTC 95% bootstrap):

| | Huber (mô hình được chọn) | Mốc: đơn giá khu × diện tích |
|---|---|---|
| RMSE log | **0,102** (0,089–0,115) | 0,213 |
| R² (trên log giá) | **0,936** | 0,721 |
| MAE | **11.791 USD** (10.779–12.880) | 27.861 USD |
| MAPE | **7,2%** (6,5–7,9) | 16,7% |
| Số căn sai trong ±10% | **78,8%** | 41,4% |
| Độ phủ khoảng dự đoán 80% | **81,9%** (479/585 căn) | – |

1. **Hồi quy giảm khoảng một nửa sai số so với cách định giá theo đơn giá khu.** So sánh cặp trên cùng các căn test cho KTC của chênh lệch không chứa 0.
2. **Hồi quy có phạt và hồi quy bền vững tốt hơn OLS thường** khi dùng khoảng 290 cột có đa cộng tuyến. OLS đầy đủ khớp tập học tốt nhất nhưng kiểm định kém nhất. **Huber** (α = 100, ε = 1,6) đứng đầu ở cả CV, CV lặp 5×3 và tập test, nhưng hơn **Ridge** theo RMSE log không có ý nghĩa thống kê. Các mô hình có phạt cho kết quả gần như tương đương nhau.
3. **Giả định của hồi quy tuyến tính:** phương sai sai số thay đổi (Breusch–Pagan p < 0,001) nên hệ số OLS dùng sai số chuẩn HC3. Phần dư có đuôi dày (độ nhọn dư khoảng 8,5) do các giao dịch bất thường, đây là lý do Huber phù hợp. Không có đa cộng tuyến nghiêm trọng trong mô hình diễn giải (VIF < 3,5).
4. **Diễn giải:** diện tích, chất lượng, tuổi nhà và vị trí là bốn nhóm quan trọng nhất. Khi giữ cố định các biến khác trong mô hình, mỗi bậc chất lượng cao hơn gắn với mức giá ước lượng cao hơn khoảng 9,7%; diện tích ở lớn hơn 1% gắn với giá cao hơn khoảng 0,34%; giao dịch bất thường có giá thấp hơn khoảng 10%. Đây là liên hệ trong dữ liệu, không phải tác động nhân quả.
5. **Chấm thận trọng hơn.** Học 2006–2009 và chấm 341 giao dịch 2010: RMSE log 0,145, MAPE 9,7%, khoảng 80% phủ 73%; riêng giao dịch bình thường RMSE log 0,096. Khi chỉ nhập 16 trường như form web: MAPE 11,5% (so với 7,2% trên dữ liệu đầy đủ); khoảng 80% riêng cho form phủ 82,5% căn test.

**Dự đoán giá tương lai (Phần C).** Giá tương lai được tính bằng giá mô hình (mặt bằng 2010) nhân với mức tăng của chỉ số giá nhà FHFA vùng Ames: thực tế tới Q3/2026, sau đó dự báo tới 5 năm bằng hồi quy tự hồi quy AR(4). Mô hình AR(4) được chọn trong 4 mô hình bằng kiểm định lùi theo thời gian. Sai số dự báo chỉ số khoảng 3,4% ở tầm 1 năm và 14% ở tầm 5 năm. Kịch bản cơ sở là giá tăng khoảng 4,2% mỗi năm (+22,6% sau 5 năm). Kiểm tra trung thực cho thấy dải thấp – cao dựng từ sai số lịch sử chỉ chứa giá trị thật khoảng 55% số lần ở tầm 1 năm và 9% ở tầm 5 năm, do giá nhà đi theo từng giai đoạn mà mô hình không báo trước được. Vì vậy kết quả được trình bày là **kịch bản tham khảo**, không phải khoảng tin cậy có bảo đảm.

**Hạn chế.**
- Dữ liệu chỉ gồm giao dịch 2006–2010 ở một thành phố nhỏ. Giá hiện tại trong ứng dụng web chỉ là quy đổi tham khảo theo chỉ số giá FHFA.
- Mô hình không dùng được cho nhà > 4.000 sqft.
- Sai số lớn nhất rơi vào giao dịch không bình thường (nhà chưa hoàn thiện, bán tịch biên). Các giao dịch này không được mô hình phân biệt đầy đủ vì giá của chúng không phản ánh đặc điểm căn nhà.
- Khoảng dự đoán có cùng độ rộng tương đối cho mọi căn, nên phủ thiếu ở nhóm 20% căn rẻ nhất (65,8%) và giao dịch không bình thường (69,4%).
- Sai số khi nhập tay trên web (MAPE khoảng 11,5%) lớn hơn sai số trên dữ liệu đầy đủ, vì 64 cột không được hỏi lấy theo căn điển hình.
- Chưa kiểm chứng được giá hiện tại: cần giao dịch Ames gần đây có giá bán và đặc điểm căn nhà.

**Hướng phát triển.**
- Khoảng dự đoán có độ rộng thay đổi theo từng căn (hồi quy phân vị, conformal theo nhóm).
- Thêm biến vị trí chi tiết (tọa độ, khoảng cách tới trường đại học).
- Kiểm tra mô hình trên dữ liệu giao dịch mới hơn của Ames.
- So sánh với các mô hình phi tuyến (Random Forest, gradient boosting) như một phần mở rộng ngoài phạm vi hồi quy tuyến tính.
