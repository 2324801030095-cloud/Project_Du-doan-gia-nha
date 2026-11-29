// Nội dung TÀI LIỆU KỸ THUẬT (chi tiết cho người nhận / người bảo trì đề tài). Được tao_ban_giao.js gọi khi chạy:
//   node tao_ban_giao.js <file .docx ra> so_lieu_ban_giao.json ky_thuat
// Nhận ngữ cảnh c = các hàm dựng Word (H1, P, TB...) + số liệu đã tính sẵn của tao_ban_giao.js.
// Mọi con số đọc từ so_lieu_ban_giao.json và models/*.json của CÙNG lần chạy – không gõ tay.
const fs = require("fs");
const path = require("path");

module.exports = function noiDungKyThuat(c) {
  const { add, H1, H2, P, B, N, CODE, LUU_Y, TB, HOI, Paragraph, TextRun, AlignmentType, PageBreak, TableOfContents,
    D, DG, SL, MH, DL, NB, CL, s, s0, ten, BL, DC, tPH, bPH, tT, bT, cvPH, cvBPH, ngay, hang, COT_KQ, TI_KQ,
    cPHm, cPHa, cTm, cTa, yNghia, ktcCap } = c;
  const GOC = path.resolve(__dirname, "..", "..");
  const doc = (f) => JSON.parse(fs.readFileSync(path.join(GOC, f), "utf8"));
  const THUE = doc("models/gia_thue_web.json"), XH = doc("models/xu_huong_gia.json"), WEB = doc("models/du_lieu_web.json");
  const CH = D.can_ho, chT = CH.test.find((r) => r["Mô hình"] === CH.ten_mo_hinh), chB = CH.test.find((r) => r["Mô hình"].startsWith("Baseline"));
  const KT = D.kiem_thu, kt = (k) => (KT[k] ? `${KT[k].trang_thai} – ${KT[k].chi_tiet || ""}` : "–");

  // ================= Bìa + mục lục =================
  add(new Paragraph({ spacing: { before: 2200, after: 240 }, alignment: AlignmentType.CENTER, children: [new TextRun({ text: "TÀI LIỆU KỸ THUẬT", bold: true, size: 44, color: "1F3A5F" })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 240 }, children: [new TextRun({ text: "Mô hình học máy ước tính giá rao bán nhà ở phường Phú Hòa – Thủ Dầu Một", size: 28, color: "1F3A5F" })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 600 }, children: [new TextRun({ text: "Cấu trúc · cài đặt · dữ liệu · thuật toán · đánh giá · hệ thống · kiểm thử · bảo trì", size: 22, italics: true, color: "1F3A5F" })] }),
    ...[["Môn học", "Học máy"], ["Sinh viên", "Nguyễn Quang Long – MSSV 2324801030095 – Lớp D23KTPM01"], ["Ngày lập", D.moi_truong.ngay_lap],
        ["Lần chạy", `dữ liệu đến ${ngay}; commit ${D.moi_truong.commit}; Python ${D.moi_truong.python}, Node ${D.moi_truong.node}`],
        ["Đọc kèm", "docs/Tai_lieu_ban_giao_*.docx (bản tóm tắt để bàn giao / trình bày)"]]
      .map(([k, v]) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 100 }, children: [new TextRun({ text: k + ": ", bold: true }), new TextRun(v)] })),
    new Paragraph({ spacing: { before: 700 }, alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Sinh tự động bằng scripts/tai_lieu (cùng bộ số liệu với tài liệu bàn giao). Sửa nội dung ở scripts/tai_lieu/noi_dung_ky_thuat.js, không sửa file Word.", italics: true, size: 18 })] }),
    new Paragraph({ children: [new PageBreak()] }));
  add(new Paragraph({ children: [new TextRun({ text: "Mục lục", bold: true, size: 32, color: "1F3A5F" })], spacing: { after: 200 } }),
    new TableOfContents("Mục lục", { hyperlink: true, headingStyleRange: "1-2" }), new Paragraph({ children: [new PageBreak()] }));

  // ================= 1. Tổng quan =================
  add(H1("1. Tổng quan"),
    H2("1.1 Bài toán theo định nghĩa học máy (T – E – P)"),
    ...TB(["Thành phần", "Trong đề tài"], [
      ["Nhiệm vụ T", "Ước tính **giá rao bán** (tỷ đồng) của một căn nhà ở (nhà + đất) ở phường Phú Hòa, TP. Thủ Dầu Một, từ thông số của căn. Bài toán **hồi quy**."],
      ["Kinh nghiệm E", `${s0(DL.tong)} tin rao bán nhà ở thật đã làm sạch (Bình Dương cũ: ${s0(DL.tdm)} ở Thủ Dầu Một, ${s0(DL.ph)} ở Phú Hòa), thu thập từ Chợ Tốt Nhà, alonhadat, guland qua ${s0(D.so_anh_chup)} ảnh chụp có ghi ngày.`],
      ["Độ đo P", "MAPE (sai số % trung bình) và MAE (tỷ đồng) trên **tập test giữ riêng**, tính sau khi đổi dự đoán log về tỷ đồng; kèm khoảng tin cậy 95% (bootstrap theo nhóm tin gần trùng) và so sánh cặp với mốc."],
    ], [0.2, 0.8]),
    H2("1.2 Kết quả chính"),
    ...TB(["Tập test giữ riêng", "Số căn", `${ten}: MAPE / MAE`, "Mốc đơn giá phường: MAPE / MAE"], [
      ["Phú Hòa", s0(tPH["Số căn"]), `${s(tPH["MAPE (%)"])}% / ${s(tPH["MAE (tỷ)"], 2)} tỷ`, `${s(bPH["MAPE (%)"])}% / ${s(bPH["MAE (tỷ)"], 2)} tỷ`],
      ["Toàn Thủ Dầu Một", s0(tT["Số căn"]), `${s(tT["MAPE (%)"])}% / ${s(tT["MAE (tỷ)"], 2)} tỷ`, `${s(bT["MAPE (%)"])}% / ${s(bT["MAE (tỷ)"], 2)} tỷ`],
    ], [0.24, 0.12, 0.32, 0.32]),
    P(`So sánh cặp trên cùng các căn test (chênh mô hình − mốc, KTC 95%): Thủ Dầu Một MAPE ${ktcCap(cTm, 1)} → ${yNghia(cTm)}; MAE ${ktcCap(cTa, 2)} → ${yNghia(cTa)}. Phú Hòa MAPE ${ktcCap(cPHm, 1)} → ${yNghia(cPHm)}; MAE ${ktcCap(cPHa, 2)} → ${yNghia(cPHa)}.`),
    P(`Kiểm định chéo lặp ${DG.so_lan_lap} lần trên tập train (${s0(cvPH["Số căn"])} căn Phú Hòa): ${ten} ${s(cvPH["MAPE (%)"])}% (KTC ${s(cvPH["MAPE thấp (95%)"])}–${s(cvPH["MAPE cao (95%)"])}%), mốc ${s(cvBPH["MAPE (%)"])}%. Độ phủ khoảng 80% đo trên test: ${NB.phu_ph}; ${NB.phu_tdm}.`),
    H2("1.3 Thành phần bàn giao"),
    ...B([
      "**Notebook nộp** `notebooks/2324801030095.ipynb`: gộp 5 notebook (giữ output). Bài chính là Phần 1 (`du_doan_gia_nha.ipynb`).",
      "**Mô hình** `models/mo_hinh_gia_nha.joblib` + bộ công bố `models/cong_bo/<mã>/` và bộ bàn giao `models/ban_giao/` (clone mới chạy được ngay).",
      "**Ứng dụng web** (Next.js, `web/`) + **API mô hình** (FastAPI, `api/`), chạy bằng `docker compose up`; bản tĩnh chạy offline ở `/demo`.",
      "**Kiểm thử tự động** (`tests/`), **pipeline** chạy lại toàn bộ (`scripts/chay_toan_bo.py`), **tài liệu** sinh tự động (`scripts/tai_lieu/`).",
    ]));

  // ================= 2. Cấu trúc =================
  add(H1("2. Cấu trúc thư mục"),
    ...TB(["Thư mục / tệp", "Nội dung"], [
      ["api/", "Dịch vụ mô hình FastAPI: main.py (endpoint), dinh_gia.py (nạp / công bố bộ mô hình), Dockerfile"],
      ["dataset/raw/", "Tin rao thô mới nhất của từng nguồn (*_raw.csv, *.jsonl) – **ĐẦU VÀO GỐC**"],
      ["dataset/history/", "Ảnh chụp có ghi ngày của mỗi lần thu thập (*_<ngày>.csv) + nhật ký thu thập"],
      ["dataset/processed/", "Dữ liệu đã làm sạch (*_da_xu_ly.csv), tin bị loại (*_bi_loai.csv), nha_phu_hoa_input.csv"],
      ["dataset/labeled/", "Gán nhãn tay: câu hỏi cho trợ lý, cặp tin gần trùng"],
      ["docs/", "Tài liệu bàn giao + tài liệu kỹ thuật (sinh tự động)"],
      ["models/", "Mô hình (*.joblib), số liệu cho web / API (*.json), cong_bo/ (bộ đã công bố), ban_giao/ (bộ bàn giao)"],
      ["notebooks/", "2324801030095.ipynb (bản nộp, gộp 5 notebook) + 5 notebook thành phần"],
      ["results/", "Kết quả dạng bảng: nha_phu_hoa_output.csv, output_can_ho.csv, ty_suat_cho_thue.csv"],
      ["scripts/", "chay_toan_bo.py (pipeline), cap_nhat_dinh_ky.py + lich_tu_dong.bat (thu thập định kỳ), sinh_notebook/ (nguồn sinh notebook), tai_lieu/ (sinh tài liệu Word)"],
      ["tests/", "5 bộ kiểm thử tự động + nap_trang_demo.js"],
      ["thu_vien/", "Mã Python dùng chung: mo_hinh_gia.py (mô hình, đánh giá), thu_thap.py (thu thập, ẩn danh)"],
      ["web/", "Ứng dụng Next.js: src/app (trang + route handler), src/components, src/lib; demo/ = nguồn bản tĩnh; public/ = ảnh + bản tĩnh"],
      ["docker-compose.yml, requirements.txt", "Chạy api + web; thư viện Python (phiên bản đã kiểm chứng)"],
    ], [0.27, 0.73], 18),
    LUU_Y("**Quy tắc bảo trì:** notebook được SINH từ `scripts/sinh_notebook/*.py` – sửa ở file .py rồi chạy lại pipeline, không sửa .ipynb bằng tay. Dữ liệu gốc (`dataset/raw`, `dataset/history`) không sửa; dữ liệu biến đổi ghi ra `dataset/processed`."),
    H2("2.1 Khi cần gì thì mở file nào"),
    ...TB(["Cần", "Mở"], [
      ["Xem bài làm, kết quả, biểu đồ", "notebooks/2324801030095.ipynb (hoặc du_doan_gia_nha.ipynb chỉ bài chính)"],
      ["Xem đầu vào / đầu ra từng căn", "dataset/processed/nha_phu_hoa_input.csv ↔ results/nha_phu_hoa_output.csv (nối qua ma_tin)"],
      ["Sửa cách làm sạch / mô hình", "scripts/sinh_notebook/chinh.py, thu_vien/mo_hinh_gia.py → chạy lại pipeline"],
      ["Sửa giao diện web", "web/src/app/*/page.tsx, web/src/components/"],
      ["Sửa cách API định giá", "api/main.py, api/dinh_gia.py"],
      ["Thu thập dữ liệu mới", "thu_vien/thu_thap.py, scripts/cap_nhat_dinh_ky.py"],
    ], [0.35, 0.65]));

  // ================= 3. Cài đặt và chạy =================
  add(H1("3. Cài đặt và chạy"),
    H2("3.1 Môi trường"),
    ...B([`Python ${D.moi_truong.python} (thư viện ghim phiên bản trong requirements.txt: numpy, pandas, scikit-learn, lightgbm, matplotlib, seaborn, jupyter, fastapi...).`,
      `Node.js ${D.moi_truong.node} (kiểm thử trợ lý, sinh tài liệu Word, web) và pnpm (web).`, "Docker Desktop (chạy web + API)."]),
    ...CODE(["python -m venv .venv && .venv\\Scripts\\activate", "pip install -r requirements.txt"]),
    H2("3.2 Chạy lại đề tài"),
    ...CODE([
      "python scripts/chay_toan_bo.py              # toàn bộ: 5 notebook -> web data -> gộp notebook -> README -> kiểm thử -> công bố",
      "python scripts/chay_toan_bo.py --nha-pho    # chỉ bài chính (chỉ cần dữ liệu nhà ở, không cần Node)",
      "python scripts/chay_toan_bo.py --tu <bước>  # chạy tiếp từ một bước (kiểm thử bị bỏ qua được chạy lại trước khi công bố)",
      "python scripts/chay_toan_bo.py --xu-huong   # chỉ notebook xu hướng -> trang -> README -> kiểm thử -> công bố",
    ]),
    H2("3.3 Chạy web"),
    ...CODE(["copy .env.example .env          # tùy chọn: GROQ_API_KEY để bật trợ lý AI", "docker compose up -d --build    # api (cổng 8000) + web (cổng 3000)"]),
    P("Mở http://localhost:3000 (web), http://localhost:3000/demo (bản tĩnh), http://localhost:8000/docs (tài liệu API). Web công khai, không có đăng nhập hay cơ sở dữ liệu."),
    H2("3.4 Sinh tài liệu"),
    ...CODE(["cd scripts/tai_lieu && npm install", "python so_lieu_ban_giao.py ../..        # gom số liệu + chạy lại mọi kiểm thử",
      "node tao_ban_giao.js ../../docs/Tai_lieu_ban_giao_<ngày>.docx so_lieu_ban_giao.json",
      "node tao_ban_giao.js ../../docs/Tai_lieu_ky_thuat_<ngày>.docx so_lieu_ban_giao.json ky_thuat"]),
    H2("3.5 Lỗi thường gặp"),
    ...TB(["Hiện tượng", "Cách xử lý"], [
      ["API trả 503 / web báo lỗi tải dữ liệu", "Chưa có bộ mô hình hợp lệ: chạy pipeline (bước cong_bo) hoặc dùng bộ bàn giao models/ban_giao (có sẵn trong git). Xem http://localhost:8000/health."],
      ["Notebook chạy ra số khác bản nộp", "dataset/history có thêm ảnh chụp mới (notebook gộp MỌI kỳ). Bản nộp chốt dữ liệu đến " + ngay + "."],
      ["Mở CSV bằng Excel bị lỗi chữ tiếng Việt", "Mọi CSV của đề tài ghi utf-8-sig (Excel đọc được); trong Python đọc bằng pandas mặc định."],
      ["Trợ lý chỉ trả lời ngắn", "Không có GROQ_API_KEY: trợ lý dùng mô hình ý định ngoại tuyến (vẫn đúng số của mô hình)."],
    ], [0.35, 0.65]));

  // ================= 4. Công nghệ =================
  add(H1("4. Công nghệ"),
    ...TB(["Phần", "Công nghệ", "Vai trò"], [
      ["Học máy", "Python, pandas, NumPy, scikit-learn, LightGBM (đối chứng), Jupyter", "Làm sạch, đặc trưng, huấn luyện, đánh giá"],
      ["Thu thập", "requests (API công khai Chợ Tốt, trang alonhadat), script trình duyệt cho guland", "Tải tin rao, ẩn danh người đăng"],
      ["API", "FastAPI + uvicorn", "Nạp mô hình .joblib, định giá, dữ liệu cho web"],
      ["Web", "Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS 4, Recharts, Leaflet", "Giao diện; route handler chuyển yêu cầu tới API; trợ lý AI (Groq) phía máy chủ"],
      ["Bản tĩnh", "HTML + JavaScript một tệp (web/public/demo/index.html)", "Chạy offline; mô hình rút gọn Ridge bằng JavaScript"],
      ["Triển khai", "Docker Compose (api + web)", "Chạy toàn hệ thống trên một máy"],
      ["Tài liệu", "docx (Node)", "Sinh file Word từ số liệu của lần chạy"],
    ], [0.15, 0.45, 0.4]));

  // ================= 5. Dữ liệu =================
  const nguon = DL.theo_nguon || {};
  add(H1("5. Dữ liệu"),
    H2("5.1 Nguồn và thu thập"),
    ...TB(["Nguồn", "Cách lấy", "Số căn sau làm sạch"], [
      ["Chợ Tốt Nhà", "API công khai gateway.chotot.com – `python thu_vien/thu_thap.py chotot` (toàn Bình Dương cũ, có tọa độ)", s0(nguon.chotot)],
      ["alonhadat", "Trang danh sách TP. Thủ Dầu Một – `python thu_vien/thu_thap.py alonhadat`", s0(nguon.alonhadat)],
      ["guland", "Chặn trình duyệt tự động: thu tay bằng scripts/guland_thu_thap.js trong trình duyệt", s0(nguon.guland)],
    ], [0.15, 0.65, 0.2]),
    P(`**Thu thập định kỳ:** scripts/lich_tu_dong.bat đăng ký tác vụ 07:00 hằng ngày (Task Scheduler) chạy scripts/cap_nhat_dinh_ky.py: tải tin mới → ghi dataset/raw → lưu ảnh chụp có ghi ngày vào dataset/history → chạy lại pipeline. Hiện có ${s0(D.so_anh_chup)} ảnh chụp. Mỗi ảnh chụp là một kỳ: tin đã gỡ vẫn là một giá rao thật tại thời điểm thu, nên notebook gộp MỌI kỳ (tin có ở nhiều kỳ giữ bản mới nhất).`),
    P("**Riêng tư:** số điện thoại, tên người đăng bị che trước khi lưu (thu_vien/thu_thap.py: che_sdt, an_danh_tin, an_danh_toan_bo)."),
    H2("5.2 Cấu trúc tệp dữ liệu"),
    P("Theo cùng quy ước với dữ liệu các bài thực hành của môn: mỗi dòng là một đối tượng (một tin rao / một căn), mỗi cột là một thuộc tính, dòng đầu là tên cột không dấu, có cột định danh (`id` / `ma_tin`) và cột mục tiêu."),
    ...TB(["Tệp", "Vai trò"], [
      ["dataset/raw/*_raw.csv", "Tin thô mới nhất của từng nguồn – còn lỗi (thiếu, đơn vị lẫn lộn, tin trùng, giá ảo) để tiền xử lý"],
      ["dataset/history/<nguồn>_<ngày>.csv", "Ảnh chụp từng kỳ (cùng cấu trúc với raw)"],
      ["dataset/processed/nha_da_xu_ly.csv", `**Dữ liệu học thật sự**: ${s0(DL.tong)} căn sau làm sạch, đặc trưng + mục tiêu gia_ty + giá ước lượng ngoài-fold`],
      ["dataset/processed/tin_bi_loai.csv", "Tin bị loại kèm lý do (kiểm tra được từng quyết định làm sạch)"],
      ["dataset/processed/nha_phu_hoa_input.csv", `Bảng trích ${s0(DL.ph)} căn Phú Hòa với 16 cột dễ đọc – đặt cạnh results/nha_phu_hoa_output.csv khi trình bày`],
      ["results/nha_phu_hoa_output.csv", "Giá rao, giá ước lượng, khoảng 80%, chênh lệch %, chẩn đoán từng căn Phú Hòa"],
    ], [0.38, 0.62]),
    H2("5.3 Quy mô và phân bố (dữ liệu đến " + ngay + ")"),
    ...TB(["Chỉ số", "Giá trị"], [
      ["Tin thô (bán)", SL.N_RAW], ["Sau làm sạch", `${s0(DL.tong)} căn (${s0(DL.so_nhom)} nhóm tin gần trùng)`],
      ["Thủ Dầu Một / Phú Hòa", `${s0(DL.tdm)} / ${s0(DL.ph)}`],
      ["Train / test Phú Hòa", `${s0(DL.ph_theo_tap.train)} / ${s0(DL.ph_theo_tap.test)}`], ["Train / test Thủ Dầu Một", `${s0(DL.tdm_theo_tap.train)} / ${s0(DL.tdm_theo_tap.test)}`],
      ["Giá rao Phú Hòa (tỷ): min / trung vị / max", `${s(DL.gia_ph.min, 2)} / ${s(DL.gia_ph["50%"], 2)} / ${s(DL.gia_ph.max, 1)}`],
      ["Diện tích Phú Hòa (m²): min / trung vị / max", `${s0(DL.dt_ph.min)} / ${s(DL.dt_ph["50%"], 1)} / ${s0(DL.dt_ph.max)}`],
    ], [0.5, 0.5]));

  // ================= 6. Xử lý dữ liệu =================
  add(H1("6. Logic xử lý dữ liệu (notebook du_doan_gia_nha, Phần A Bước 2–4)"),
    ...N([
      "**Hợp nhất nguồn và các kỳ:** đưa ba nguồn về cùng cột, chuẩn hóa tên phường / quận / đường (bỏ dấu), gộp mọi ảnh chụp; tin xuất hiện ở nhiều kỳ giữ bản mới nhất.",
      "**Đặc trưng từ chữ:** trích 21 từ khóa trong tiêu đề + mô tả (hẻm xe hơi, mặt tiền, sổ riêng, nội thất, bán gấp...) bằng biểu thức chính quy (`trich_dac_trung_chu`).",
      "**Sửa diện tích ghi nhầm:** người đăng hay ghi chiều dài vào ô diện tích → thay bằng ngang × dài khi lệch rõ.",
      `**Lọc phạm vi:** chỉ nhà ở (nhà + đất). Tin "bán đất" được GIỮ nếu mô tả căn nhà ở được; loại công trình không phải nhà để ở, đất để xây mới, nhà ở xã hội, căn hộ đăng nhầm mục. Kết quả: ${NB.loc}.`,
      `**Gom tin gần trùng:** cùng một căn đăng nhiều lần (khác nguồn / khác kỳ) → một nhóm (\`nhom_gan_trung\`). ${NB.nhom}. Nhóm dùng để chia train/test và bootstrap, tránh rò rỉ.`,
      "**Ngoại lai theo khu vực:** so đơn giá mỗi căn với 15 căn lân cận (`lech_don_gia_khu_vuc`); lệch > 3 lần bị loại (giá mồi, đơn vị sai).",
      "**Thiếu giá trị:** điền trung vị của TẬP TRAIN (SimpleImputer trong pipeline của mô hình, không dùng tập test).",
      "**Mục tiêu:** y = log(giá rao, tỷ đồng) – sai số được tối ưu theo tỷ lệ % thay vì theo tỷ đồng tuyệt đối.",
    ]),
    P("Lý do loại tin (số tin):"),
    ...TB(["Lý do", "Số tin"], Object.entries(D.bi_loai).map(([k, v]) => [k, s0(v)]), [0.8, 0.2]),
    P("Thử độ nhạy của ngưỡng lọc đơn giá (MAPE kiểm định chéo Phú Hòa):"),
    ...TB(["Ngưỡng", "Số căn", "MAPE toàn bộ (%)", "MAPE Phú Hòa (%)", "KTC 95%"], D.nguong.map((r) => r), [0.3, 0.13, 0.19, 0.19, 0.19]));

  // ================= 7. Thuật toán =================
  add(H1("7. Thuật toán"),
    H2("7.1 Phần A – 6 mô hình của môn học"),
    P(`Chọn bằng kiểm định chéo 5-fold CHIA THEO NHÓM, chỉ trên tập train (tập test không dùng ở Phần A). Siêu tham số: độ sâu cây ${NB.do_sau}, KNN k = ${NB.k} (đường cong quá khớp), SVR ${NB.svr}, MLP ${NB.mlp}, Random Forest ${NB.rf}.`),
    ...TB(["Mô hình", "MAE log – phần học", "MAE log – kiểm định", "≈ sai số %"], D.phan_a.map(([m, a, b, c2]) => [m, a === "NaN" ? "–" : s(Number(a), 3), s(Number(b), 3), `${s(Number(c2))}%`]), [0.46, 0.18, 0.18, 0.18]),
    P(`**Mô hình cuối:** ${ten} – \`MoHinhGia\` (thu_vien/mo_hinh_gia.py) = SimpleImputer(median) + RandomForestRegressor(${MH.n_estimators} cây, max_features ${MH.max_features}), học trên ${MH.dac_trung.length} đặc trưng:`),
    P(MH.dac_trung.map((x) => "`" + x + "`").join(", ")),
    P(`File triển khai models/mo_hinh_gia_nha.joblib học lại trên toàn bộ ${s0(MH.so_can_hoc)} căn sau khi đánh giá (số liệu test là của mô hình cùng cấu hình chỉ học tập train).`),
    H2("7.2 Mốc và đối chứng"),
    ...B([`**Mốc (baseline):** giá = đơn giá trung vị của phường × diện tích (\`BaselineDonGiaPhuong\`) – cách người không dùng máy học vẫn tính được. Mô hình chỉ có giá trị khi thắng mốc.`,
      `**Đối chứng ngoài bài giảng (Phần B):** ${DC} – giá khu vực từ căn lân cận (\`GiaLangGieng\`) + LightGBM. So với mô hình cuối trên cùng từng căn; KTC chứa 0 thì giữ mô hình của môn học.`]),
    ...TB(["Mô hình", "MAPE TB (PH, TDM)", "Chênh TDM (KTC)", "Chênh PH (KTC)"], DG.chon_mo_hinh.map((r) => [r["Mô hình"], s(r["MAPE TB (PH, TDM)"]),
      `${s(r["Chênh so với mô hình cuối (TDM)"], 2)} (${s(r["KTC thấp"], 2)} … ${s(r["KTC cao"], 2)})`, `${s(r["Chênh so với mô hình cuối (PH)"], 2)} (${s(r["KTC thấp (PH)"], 2)} … ${s(r["KTC cao (PH)"], 2)})`]), [0.34, 0.18, 0.24, 0.24]),
    H2("7.3 Khoảng giá 80% và chẩn đoán"),
    P("Khoảng 80% = giá dự đoán × exp(phân vị 10% và 90% của sai số log NGOÀI-FOLD), tính riêng theo mức giá và vùng (Phú Hòa / còn lại) khi đủ mẫu (`hieu_chinh_khoang`, `nhom_khoang`). Chẩn đoán từng tin: giá rao dưới khoảng → \"Rẻ hơn thị trường\", trên khoảng → \"Cao hơn thị trường\", còn lại \"Hợp lý\". Khoảng 80% là MỤC TIÊU, không phải bảo đảm: độ phủ đo trên test kèm kiểm định nhị thức."),
    ...TB(["Tập", "Độ phủ đo được"], [["Test Phú Hòa", NB.phu_ph], ["Test Thủ Dầu Một", NB.phu_tdm], ["Toàn bộ Phú Hòa (ngoài-fold)", NB.phu_all]], [0.35, 0.65]));

  // ================= 8. Đánh giá =================
  add(H1("8. Huấn luyện và đánh giá"),
    H2("8.1 Quy trình"),
    ...N([
      `Chia train / test THEO NHÓM tin gần trùng, phân tầng theo Phú Hòa (StratifiedGroupKFold): test = 1/5 số căn Thủ Dầu Một. ${NB.ro_ri.replace(/\.+$/, "")}.`,
      "Phần A: chọn mô hình + siêu tham số bằng kiểm định chéo theo nhóm trên train.",
      `Phần B: kiểm định chéo lặp ${DG.so_lan_lap} lần, khoảng tin cậy bootstrap theo nhóm, so với đối chứng, kiểm tra rò rỉ / độ nhạy.`,
      "Chấm tập test MỘT lần duy nhất (Bước 9) cho mô hình cuối, mốc, đối chứng, cách làm phiên bản 1; so sánh cặp với mốc.",
      "Học lại trên toàn bộ dữ liệu → lưu mô hình, khoảng 80%, dữ liệu cho web/API.",
    ]),
    H2("8.2 Kết quả trên tập test"),
    P("Phú Hòa:"), ...TB(COT_KQ, DG.test_phu_hoa.map(hang), TI_KQ, 16),
    P("Toàn Thủ Dầu Một:"), ...TB(COT_KQ, DG.test_tdm.map(hang), TI_KQ, 16),
    H2("8.3 Kiểm định chéo lặp (tập train)"),
    ...TB(COT_KQ, DG.kiem_dinh_cheo_phu_hoa.map(hang), TI_KQ, 16),
    H2("8.4 Các phép kiểm chứng"),
    ...TB(COT_KQ, DG.kiem_chung_phu_hoa.map(hang), TI_KQ, 15),
    P("Chênh MAPE so với cách đánh giá chính (KTC 95%; chỉ kết luận khi KTC không chứa 0):"),
    ...TB(["Phép thử", "Chênh (điểm %)", "KTC thấp", "KTC cao"], NB.chenh, [0.4, 0.2, 0.2, 0.2]),
    LUU_Y(`Tập test Phú Hòa chỉ ${s0(tPH["Số căn"])} căn nên khoảng tin cậy rộng; MAPE test (${s(tPH["MAPE (%)"])}%) dao động quanh MAPE kiểm định chéo (${s(cvPH["MAPE (%)"])}%). Hai con số đo trên tập căn khác nhau, không đặt cạnh nhau để so.`));

  // ================= 9. Phần mở rộng =================
  add(H1("9. Phần mở rộng (không thuộc bài chính)"),
    ...TB(["Notebook", "Nội dung", "Kết quả"], [
      ["du_doan_gia_can_ho", `Định giá căn hộ chung cư (${SL.CH_N} căn, ${SL.CH_DA} dự án); mô hình cuối ${CH.ten_mo_hinh}`, chT && chB ? `Test: MAPE ${s(chT["MAPE (%)"])}% (mốc đơn giá dự án ${s(chB["MAPE (%)"])}%), ${s0(chT["Số căn"])} căn` : "–"],
      ["du_doan_gia_thue", `Giá thuê từ ${s0(THUE.so_tin.nha)} tin cho thuê nhà + ${s0(THUE.so_tin.can_ho)} căn hộ → tỷ suất cho thuê từng căn đang bán`, `Tỷ suất trung vị: căn hộ ${s(THUE.ty_suat_tv.can_ho, 2)}%/năm, nhà TDM ${s(THUE.ty_suat_tv.nha_tdm, 2)}%/năm`],
      ["du_doan_xu_huong_gia", "Tín hiệu đổi giá cùng một căn giữa các kỳ, áp lực bán, bối cảnh thị trường đã công bố → kịch bản có điều kiện", `Biên 6 tháng ${s(XH.du_bao_so.h6.lo)}% … ${s(XH.du_bao_so.h6.hi)}%; 12 tháng ${s(XH.du_bao_so.h12.lo)}% … ${s(XH.du_bao_so.h12.hi)}% (chưa đủ 8 kỳ để kiểm định lùi Holt)`],
      ["tro_ly_y_dinh", `Phân loại ý định câu hỏi (TF-IDF ký tự + từ, Logistic Regression), ${(WEB.TL_MODEL?.lop || []).length} lớp`, "Dùng cho trợ lý ngoại tuyến và bản tĩnh; xem notebook để có độ chính xác"],
    ], [0.22, 0.45, 0.33]));

  // ================= 10. Hệ thống =================
  add(H1("10. Hệ thống: API, web, công bố mô hình"),
    H2("10.1 API mô hình (api/main.py)"),
    ...TB(["Endpoint", "Chức năng"], [
      ["GET /health", "Trạng thái, mã bộ đang phục vụ, nguồn bộ, lỗi nạp gần nhất"],
      ["GET /tong-quan, /danh-gia", "Số liệu tổng quan, bảng đánh giá mô hình (đọc từ models/*.json)"],
      ["GET /nha-pho, /nha-pho/{ma}, /nha-pho-theo-ma", "Danh sách / chi tiết tin nhà phố Phú Hòa kèm giá ước lượng, khoảng 80%, chẩn đoán, giải thích"],
      ["GET /can-ho, /ban-do, /xu-huong, /danh-muc", "Căn hộ, điểm bản đồ, xu hướng, danh mục phường / đường / dự án"],
      ["POST /dinh-gia/nha-pho, /dinh-gia/can-ho", "Định giá từ thông số nhập (Random Forest / mô hình căn hộ) + khoảng 80% + giải thích yếu tố"],
      ["POST /tro-ly/y-dinh", "Mô hình ý định của trợ lý"],
    ], [0.38, 0.62]),
    H2("10.2 Web (web/, Next.js)"),
    P("Trang: trang chủ, Định giá (nhà phố / căn hộ), Nhà phố (+ chi tiết từng tin: giải thích yếu tố, bản đồ, giá thuê), Căn hộ, Bản đồ, Xu hướng, Mô hình (bảng + biểu đồ đánh giá, sơ đồ quy trình), Trợ lý, Nguồn ảnh, bản tĩnh /demo. Web không tự tính giá: route handler `/api/dinh-gia/[loai]` chuyển yêu cầu tới API. Trợ lý `/api/chat`: Groq (nếu có GROQ_API_KEY) gọi công cụ là API mô hình; không có khóa thì dùng mô hình ý định; giới hạn 20 câu hỏi / phút mỗi IP. Không có đăng nhập / cơ sở dữ liệu."),
    H2("10.3 Bản tĩnh (/demo)"),
    P("web/demo/build_site.py lấy web/demo/template.html + dữ liệu → ghi web/public/demo/index.html (web phục vụ ở /demo, hoặc mở tệp trực tiếp, chạy offline) và models/du_lieu_web.json (API đọc). Ô nhập của bản tĩnh dùng Ridge rút gọn bằng JavaScript (khác Random Forest vài %); giá của các tin đang rao là của mô hình đầy đủ. Khóa AI cục bộ web/demo/khoa_ai.local.js nằm ngoài public/ (không bị phát ra) và ngoài git."),
    H2("10.4 Công bố bộ mô hình"),
    ...N([
      "Pipeline sinh bộ ỨNG VIÊN (mô hình, du_lieu_web.json, danh_gia_mo_hinh.json, CSV đã xử lý...), chạy mọi kiểm thử trên đó.",
      "Chỉ khi kiểm thử đạt, bước `cong_bo` chép bộ vào models/cong_bo/<mã>/, nạp thử như API, rồi ghi models/phien_ban.json (mã băm SHA-256 từng tệp) bằng thao tác nguyên tử – đây là điểm cam kết.",
      "API tự nạp bộ mới khi phien_ban.json đổi; bộ mới lỗi thì GIỮ bộ đang phục vụ. Giữ bộ vừa công bố + bộ trước đó để phục hồi.",
      "Bản kê hỏng lúc khởi động → bộ đã công bố gần nhất, rồi bộ bàn giao models/ban_giao/ (trong git); không còn bộ hợp lệ thì trả 503.",
    ]));

  // ================= 11. Kiểm thử =================
  add(H1("11. Kiểm thử"),
    ...TB(["Bộ", "Kiểm cái gì", "Kết quả lần chạy này"], [
      ["tests/kiem_tra_mo_hinh.py", "Hàm trong thu_vien/mo_hinh_gia.py, chia tập không rò rỉ, số liệu notebook khớp tệp kết quả, mô hình lưu dự đoán đúng", kt("kiem_tra_mo_hinh.py")],
      ["tests/kiem_tra_api.py", "Endpoint của API, dữ liệu sai trả 400/422, không còn phần đất", kt("kiem_tra_api.py")],
      ["tests/kiem_tra_cong_bo.py", "Công bố / phục hồi bộ mô hình (trên bản sao tạm)", kt("kiem_tra_cong_bo.py")],
      ["tests/kiem_tra_tro_ly.js", "Trợ lý bản tĩnh: ý định, trích thông số, số khớp mô hình, nhớ ngữ cảnh, chế độ AI giả lập, khóa không lộ", kt("kiem_tra_tro_ly.js")],
      ["tests/kiem_tra_web.mjs", "Web đang chạy: trang, định giá qua web, /demo, trợ lý, trang tài khoản cũ trả 404, effect React không trả giá trị", kt("kiem_tra_web.mjs")],
    ], [0.3, 0.42, 0.28], 18),
    P("Mỗi phép kiểm in ĐẠT / KHÔNG ĐẠT / BỎ QUA; mã thoát khác 0 khi có phép không đạt → pipeline không công bố. GitHub Actions chạy kiểm thử mô hình + API và typecheck / lint / build web mỗi lần đẩy code."));

  // ================= 12. Hạn chế =================
  add(H1("12. Hạn chế và rủi ro"),
    ...B([
      "Mô hình ước lượng **giá rao**, không phải giá giao dịch công chứng.",
      `Tập test Phú Hòa nhỏ (${s0(tPH["Số căn"])} căn): khoảng tin cậy rộng, thứ hạng mô hình – mốc có thể đổi giữa các lần chia.`,
      "Vị trí phần lớn chỉ tới tuyến đường / phường; không có số nhà. Không có thông tin chất lượng xây dựng thật (chỉ đọc gián tiếp qua mô tả).",
      "Khoảng 80% là mục tiêu dựng từ sai số ngoài-fold, không có bảo đảm lý thuyết; độ phủ đo được ghi ở mục 7.3.",
      "Xu hướng giá là kịch bản có điều kiện; chưa đủ lịch sử để huấn luyện / kiểm định lùi mô hình chuỗi thời gian.",
      "guland phải thu tay; trang nguồn đổi giao diện / API có thể làm script thu thập hỏng (cap_nhat_dinh_ky.py cảnh báo khi số tin giảm > 30%).",
    ]));

  // ================= 13. Checklist =================
  add(H1("13. Checklist cho người nhận"),
    ...N([
      "`pip install -r requirements.txt` rồi mở notebooks/2324801030095.ipynb – có output sẵn; Restart & Run All chạy được (vài phút).",
      "`python tests/kiem_tra_mo_hinh.py` và `python tests/kiem_tra_api.py` đạt.",
      "`docker compose up -d --build` → http://localhost:3000 mở được, định giá ra số, trang Mô hình hiện bảng + biểu đồ.",
      "http://localhost:8000/health trả `ok: true` và mã bộ trùng models/phien_ban.json (hoặc models/ban_giao).",
      "`node tests/kiem_tra_web.mjs` đạt khi web đang chạy.",
      "Không có file .env, khoa_ai.local.js trong bản nộp / trong git.",
    ]));

  // ================= 14. Câu hỏi bảo vệ =================
  add(H1("14. Câu hỏi bảo vệ thường gặp"),
    HOI("Vì sao học trên log(giá)?", "Sai 500 triệu ở căn 2 tỷ nghiêm trọng hơn ở căn 20 tỷ; học trên log khiến mô hình tối ưu sai số theo tỷ lệ %, và quan hệ giá – diện tích gần tuyến tính trên thang log–log."),
    HOI("Baseline là gì, vì sao cần?", `Đơn giá trung vị phường × diện tích – cách không cần máy học. Trên ${s0(cTm["Số căn"])} căn test Thủ Dầu Một: MAPE ${s(cTm["Mô hình cuối"])}% so với ${s(cTm["Baseline"])}% (${yNghia(cTm)}). Ở Phú Hòa: ${s(cPHm["Mô hình cuối"])}% so với ${s(cPHm["Baseline"])}% (${yNghia(cPHm)}) – phường khá đồng đều nên đơn giá phường đã là mốc mạnh.`),
    HOI("Vì sao chia train/test theo nhóm?", `Cùng một căn thường đăng nhiều lần; nếu một tin ở train và tin kia ở test, mô hình "thấy đáp án". Đo thực tế: chia ngẫu nhiên lệch ${NB.chenh[0][1]} điểm % (KTC ${NB.chenh[0][2]} … ${NB.chenh[0][3]}) so với chia theo nhóm.`),
    HOI("Vì sao học toàn vùng mà đánh giá riêng Phú Hòa?", `Phú Hòa chỉ có ${s0(DL.ph)} căn. Học toàn vùng (${s0(DL.tong)} căn) giúp mô hình nắm quy luật chung; chỉ học Phú Hòa sai nhiều hơn ${NB.chenh[1][1]} điểm % (KTC ${NB.chenh[1][2]} … ${NB.chenh[1][3]}).`),
    HOI("Vì sao không dùng LightGBM?", `Random Forest là tốt nhất trong 6 mô hình của môn học, chọn bằng kiểm định chéo. Đối chứng ${DC} không thắng rõ (KTC của chênh lệch chứa 0, mục 7.2) nên giữ mô hình của môn học.`),
    HOI("Quá khớp xử lý thế nào?", "Chọn độ sâu cây, k của KNN, siêu tham số SVR / MLP / Random Forest bằng sai số KIỂM ĐỊNH chéo (không bằng sai số phần học); kiểm định chéo theo nhóm; không đổi sang mô hình phức tạp hơn khi nó không thắng rõ."),
    HOI("Khoảng 80% có bảo đảm không?", `Không. Mượn ý tưởng conformal (phân vị sai số trên dữ liệu mô hình chưa thấy) nhưng không có bảo đảm lý thuyết; đo trên test Phú Hòa: ${NB.phu_ph}.`),
    HOI("Đầu vào chính của đề tài là gì?", `Tin rao thô trong dataset/raw + dataset/history; sau làm sạch còn ${s0(DL.tong)} căn (dataset/processed/nha_da_xu_ly.csv) để học. nha_phu_hoa_input.csv / nha_phu_hoa_output.csv là cặp bảng minh họa cho ${s0(DL.ph)} căn Phú Hòa.`),
    HOI("Trợ lý có phải chatbot AI tạo sinh?", "Hai chế độ: mặc định là mô hình phân loại ý định (TF-IDF + Logistic Regression – phần học máy của đề tài); có GROQ_API_KEY thì mô hình ngôn ngữ lớn hiểu câu hỏi và gọi API mô hình của đề tài để lấy con số – con số luôn là của mô hình học máy."));

  // ================= 15. Đối chiếu môn học =================
  add(H1("15. Đối chiếu với nội dung môn Học máy"),
    ...TB(["Nội dung môn học", "Dùng ở đâu trong đề tài", "Mức độ"], [
      ["Bài giảng 1: bài toán học T–E–P", "Đầu notebook chính, notebook trợ lý; mục 1.1 tài liệu này", "Đầy đủ"],
      ["Bài giảng 2: học khái niệm, không gian giả thuyết", "Không dùng trực tiếp (hồi quy có nhiễu, không hợp Candidate-Elimination)", "Chỉ nêu khi trình bày"],
      ["Bài giảng 3: cây quyết định, quá khớp, cắt tỉa", "Phần A Bước 7: cây hồi quy, đường cong quá khớp, chọn độ sâu bằng kiểm định, luật if-then", "Đầy đủ"],
      ["Bài giảng 4: mạng nơ-ron, lan truyền ngược", "Phần A Bước 7 (và các notebook mở rộng): MLP 1–2 lớp ẩn", "Đầy đủ"],
      ["Bài giảng 5: giải thuật di truyền", "Không dùng (chọn tham số bằng kiểm định chéo là đủ)", "Có lý do"],
      ["Bài giảng 6: SVM", "Phần A Bước 7: SVR kernel RBF; trợ lý: SVM tuyến tính phân lớp", "Đầy đủ"],
      ["TH4: tiền xử lý (thiếu, trùng, ngoại lai, biến đổi)", "Phần A Bước 2–4 mọi notebook (mục 6)", "Đầy đủ"],
      ["TH6, TH9, TH11: văn bản, TF-IDF, Naive Bayes, Logistic Regression", "Đặc trưng từ mô tả; notebook trợ lý", "Đầy đủ"],
      ["TH10: quy trình xây mô hình, LR / DT / RF / KNN / SVM, K-fold, độ đo", "Phần A Bước 6–7 (mục 7.1)", "Đầy đủ"],
      ["TH12–TH15: K-means, Elbow, Silhouette, PCA, DBSCAN", "Phần A Bước 5: K-means theo vị trí + đơn giá, chọn k bằng Silhouette", "Một phần"],
      ["Ngoài môn học", "Phần B: đối chứng LightGBM + giá khu vực, chia theo nhóm, bootstrap, khoảng giá kiểu conformal, so sánh cặp", "Tách riêng"],
    ], [0.34, 0.5, 0.16], 17),
    P("Tách bạch Phần A / Phần B: tập test không dùng ở Phần A (chọn mô hình chỉ bằng kiểm định chéo), chỉ dùng một lần ở Bước 9. Hai bước nâng cao phải chạy trước khi chia dữ liệu – lọc ngoại lai theo 15 căn lân cận và gom tin gần trùng – được đóng gói thành hàm trong thu_vien/mo_hinh_gia.py; Phần A chỉ gọi hàm."));

  // ================= Phụ lục =================
  add(H1("Phụ lục. Danh sách file dữ liệu và kết quả"),
    ...TB(["File", "Dòng", "Cột", "KB"], D.tep.map(([f, r, c2, kb]) => [f, r == null ? "–" : s0(r), c2 == null ? "–" : s0(c2), s0(kb)]), [0.62, 0.13, 0.1, 0.15], 16));
};
