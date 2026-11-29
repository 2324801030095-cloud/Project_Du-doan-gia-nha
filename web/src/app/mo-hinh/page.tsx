// Trang mô hình: bảng đánh giá đọc từ /danh-gia (= models/danh_gia_mo_hinh.json do notebook ghi).
// MAPE / MAE tính trên GIÁ RAO sau khi đổi dự đoán log về tỷ đồng; tập test giữ riêng khỏi huấn luyện và chọn mô hình.
import type { Metadata } from "next";
import { Bang } from "@/components/bang";
import { BieuDoChenh, BieuDoMape } from "@/components/bieu-do-mo-hinh";
import { SoDoQuyTrinh, type Buoc } from "@/components/so-do-quy-trinh";
import { goiApi, type TongQuan } from "@/lib/api";

export const metadata: Metadata = { title: "Mô hình" };

type Dong = Record<string, unknown> & { "Mô hình": string };
type DanhGia = { nha_pho: Record<string, Dong[] | string | unknown>; can_ho?: Record<string, unknown> };

const COT = ["Mô hình", "MAPE (%)", "MAPE thấp (95%)", "MAPE cao (95%)", "MdAPE (%)", "Trong ±20% (%)", "R²", "Số căn"];
const gon = (ds: unknown) => ((ds as Dong[]) ?? []).map((d) => Object.fromEntries(COT.filter((c) => c in d).map((c) => [c, d[c]])));


export default async function Page() {
  const [dg, tq] = await Promise.all([goiApi<DanhGia>("/danh-gia"), goiApi<TongQuan>("/tong-quan")]);
  const n = dg.nha_pho;
  const s = tq.so_lieu;
  const cuoi = String(n.ten_mo_hinh);   // tên mô hình cuối -> tô màu nổi bật trên biểu đồ
  // 6 bước của quy trình; số trên nhãn nhỏ đọc từ kết quả notebook (qua API), không gõ tay
  const buoc: Buoc[] = [
    { tieu_de: "Thu thập", mo_ta: "Tin rao thật từ Chợ Tốt Nhà (API công khai), alonhadat, guland; ẩn danh người đăng; lưu ảnh chụp mỗi kỳ.", so: `${s.N_RAW} tin thô` },
    { tieu_de: "Tiền xử lý", mo_ta: "Hợp nhất nguồn, trích 21 từ khóa từ mô tả, xử lý thiếu, loại trùng, loại ngoại lai theo 15 căn lân cận, gom tin đăng lại.", so: `${s.N_ALL} căn sau làm sạch` },
    { tieu_de: "Khám phá", mo_ta: "Phân phối giá, tương quan, phân cụm K-means theo vị trí và đơn giá.", so: `${s.PH_ALL_N} căn ở Phú Hòa` },
    { tieu_de: "Mô hình (Phần A)", mo_ta: "6 mô hình của môn học: hồi quy tuyến tính, cây quyết định, KNN, SVM, mạng nơ-ron MLP, Random Forest; chọn bằng kiểm định chéo theo nhóm.", so: `Chọn: ${cuoi}` },
    { tieu_de: "Đánh giá (Phần B)", mo_ta: "Kiểm định chéo lặp 3 lần, khoảng tin cậy bootstrap, tập test giữ riêng, so với đối chứng LightGBM + giá khu vực.", so: `MAPE test Phú Hòa ${s.TEST_MAPE}%` },
    { tieu_de: "Ứng dụng", mo_ta: "Khoảng giá 80% đã kiểm chứng độ phủ, chẩn đoán rẻ / hợp lý / cao từng tin, giải thích yếu tố, web này.", so: "Web + API + trợ lý" },
  ];
  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-3xl font-bold">Mô hình và cách đánh giá</h1>
        <p className="mt-2 max-w-3xl text-slate-600">
          Mô hình nhà phố: <b>{String(n.ten_mo_hinh)}</b>, tốt nhất trong 6 mô hình của môn học. Mọi con số dưới đây đọc trực tiếp từ kết quả
          notebook (dữ liệu đến {s.NGAY}), không viết tay.
        </p>
      </header>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[["MAPE tập test Phú Hòa", `${s.TEST_MAPE}%`, `KTC 95%: ${s.TEST_LO}–${s.TEST_HI}% · ${s.TEST_N} căn`],
          ["MAPE kiểm định chéo Phú Hòa", `${s.T_MAPE}%`, `KTC 95%: ${s.T_LO}–${s.T_HI}%`],
          ["Baseline (đơn giá phường)", `${s.B_MAPE}%`, "Mốc tối thiểu phải vượt"],
          ["Dữ liệu sau làm sạch", `${s.N_ALL} căn`, `${s.N_RAW} tin thô · ${s.PH_ALL_N} căn Phú Hòa`]].map(([k, v, p]) => (
          <div key={k} className="the p-5"><p className="nhan">{k}</p><p className="text-2xl font-bold text-navy-900">{v}</p><p className="text-xs text-slate-500">{p}</p></div>
        ))}
      </div>
      <section className="the p-6">
        <h2 className="mb-1 text-xl font-semibold">Quy trình học máy</h2>
        <p className="mb-5 text-sm text-slate-500">Đi theo mũi tên: từ tin rao thô tới con số định giá trên web.</p>
        <SoDoQuyTrinh buoc={buoc} />
      </section>
      <section className="the p-6">
        <h2 className="mb-1 text-xl font-semibold">Tập test giữ riêng – Phú Hòa (kết quả chính)</h2>
        <p className="mb-3 text-sm text-slate-500">Chấm một lần duy nhất trên các căn chưa dùng ở bước nào. Tập test nhỏ nên khoảng tin cậy rộng.</p>
        <Bang dong={gon(n.test_phu_hoa)} />
        <BieuDoMape dong={gon(n.test_phu_hoa)} cuoi={cuoi} />
      </section>
      <section className="the p-6">
        <h2 className="mb-1 text-xl font-semibold">Tập test – toàn Thủ Dầu Một</h2>
        <p className="mb-3 text-sm text-slate-500">Cùng cách chấm, trên mọi căn test ở Thủ Dầu Một (nhiều căn hơn nên khoảng tin cậy hẹp hơn).</p>
        <Bang dong={gon(n.test_tdm)} />
        <BieuDoMape dong={gon(n.test_tdm)} cuoi={cuoi} />
      </section>
      <section className="the p-6">
        <h2 className="mb-1 text-xl font-semibold">Kiểm định chéo lặp – Phú Hòa</h2>
        <p className="mb-3 text-sm text-slate-500">Sai số ngoài-fold trên tập train (kiểm định chéo theo nhóm, lặp 3 lần), dùng để chọn mô hình trước khi chấm test.</p>
        <Bang dong={gon(n.kiem_dinh_cheo_phu_hoa)} />
        <BieuDoMape dong={gon(n.kiem_dinh_cheo_phu_hoa)} cuoi={cuoi} />
      </section>
      <section className="the p-6">
        <h2 className="mb-1 text-xl font-semibold">Mô hình cuối so với đối chứng ngoài bài giảng</h2>
        <p className="mb-3 text-sm text-slate-500">Chênh lệch sai số % trên cùng từng căn; khoảng tin cậy chứa 0 nghĩa là chưa có bằng chứng đối chứng tốt hơn.</p>
        <Bang dong={(n.chon_mo_hinh as Dong[]) ?? []} />
        <BieuDoChenh dong={(n.chon_mo_hinh as Dong[]) ?? []} />
      </section>
      {dg.can_ho && (
        <section className="the p-6">
          <h2 className="mb-3 text-xl font-semibold">Mở rộng – căn hộ, tập test ({String(dg.can_ho.ten_mo_hinh)})</h2>
          <Bang dong={gon(dg.can_ho.test)} />
          <BieuDoMape dong={gon(dg.can_ho.test)} cuoi={String(dg.can_ho.ten_mo_hinh)} />
        </section>
      )}
      <section className="the p-6 text-sm text-slate-600">
        <h2 className="mb-2 text-xl font-semibold text-navy-900">Hạn chế cần biết</h2>
        <ul className="list-disc space-y-1 pl-5">
          <li>Mô hình ước lượng <b>giá rao</b>, không phải giá giao dịch công chứng.</li>
          <li>Phần lớn tin chỉ có vị trí tới tuyến đường hoặc phường; không có số nhà.</li>
          <li>Không có thông tin chất lượng xây dựng thật, chỉ đọc gián tiếp qua mô tả tin.</li>
          <li>Ô định giá dùng mô hình đầy đủ trên máy chủ; con số có thể khác vài % so với bản tĩnh chạy offline (dùng Ridge rút gọn).</li>
        </ul>
      </section>
    </div>
  );
}
