// Kiểm thử đầu-cuối ứng dụng web ĐANG CHẠY (docker compose up): trang công khai, định giá qua web, bản tĩnh /demo, trợ lý.
// Web không có đăng nhập / CSDL: kiểm cả việc các trang tài khoản cũ đã bỏ hẳn (404).
// Dùng: node tests/kiem_tra_web.mjs [http://localhost:3000]
import { readFileSync, readdirSync } from "node:fs";

const GOC = process.argv[2] ?? "http://localhost:3000";
const KQ = [];
async function kiem(ten, f) {
  try { await f(); KQ.push([ten, true, ""]); } catch (e) { KQ.push([ten, false, e.message]); }
}
// ok(điều kiện, thông báo): điều kiện sai -> ném lỗi, phép kiểm đang chạy ghi KHÔNG ĐẠT
const ok = (dk, msg) => { if (!dk) throw new Error(msg); };

async function goi(duong, { method = "GET", body } = {}) {
  return fetch(GOC + duong, {
    method, redirect: "manual",
    headers: { origin: GOC, ...(body ? { "content-type": "application/json" } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
}

await kiem("Mọi trang công khai trả 200 và có nội dung tiếng Việt; tin không tồn tại / trang đất trả 404", async () => {
  for (const p of ["/", "/nha-pho", "/can-ho", "/ban-do", "/xu-huong", "/mo-hinh", "/tro-ly", "/dinh-gia", "/dinh-gia?loai=can-ho", "/nguon-anh"]) {
    const r = await goi(p);
    ok(r.status === 200, `${p}: ${r.status}`);
    ok((await r.text()).includes("Phú Hòa"), `${p}: thiếu nội dung`);
  }
  const maTin = (await (await goi("/nha-pho")).text()).match(/href="\/nha-pho\/(\d+)"/)?.[1];
  ok(maTin, "không thấy tin nào");
  ok((await goi(`/nha-pho/${maTin}`)).status === 200, "trang chi tiết lỗi");
  ok((await goi("/nha-pho/khong-ton-tai")).status === 404, "tin không tồn tại phải 404");
  ok((await goi("/dat")).status === 404, "trang đất nền đã bỏ khỏi đề tài nhưng vẫn mở được");
});

await kiem("Đăng nhập / đăng ký / tài khoản / quản trị / yêu thích đã bỏ: trang và API trả 404, menu không còn nút đăng nhập", async () => {
  for (const p of ["/dang-nhap", "/dang-ky", "/tai-khoan", "/admin"]) ok((await goi(p)).status === 404, `${p} vẫn còn`);
  ok((await goi("/api/auth/sign-in/email", { method: "POST", body: { email: "a@b.c", password: "x" } })).status === 404, "API đăng nhập vẫn còn");
  ok((await goi("/api/yeu-thich", { method: "POST", body: { loai: "nha_pho", maTin: "1" } })).status === 404, "API yêu thích vẫn còn");
  const html = await (await goi("/")).text();
  ok(!/Đăng nhập|Đăng ký/.test(html), "trang chủ còn nút Đăng nhập / Đăng ký");
});

await kiem("Định giá qua web: trả giá của mô hình; dữ liệu sai trả 400; loại lạ trả 404", async () => {
  const body = { dt_dat: 80, so_tang: 2, cap_loi_vao: 3, hem_rong: 6 };
  const a = await (await goi("/api/dinh-gia/nha-pho", { method: "POST", body })).json();
  ok(a.gia_ty > 0 && a.khoang_80_ty?.length === 2 && !("da_luu" in a), JSON.stringify(a).slice(0, 200));
  ok((await goi("/api/dinh-gia/nha-pho", { method: "POST", body: { dt_dat: 2 } })).status === 400, "dữ liệu sai không trả 400");
  ok((await goi("/api/dinh-gia/khong-co", { method: "POST", body })).status === 404, "loại lạ không trả 404");
});

await kiem("Bản tĩnh: /demo chuyển tới /demo/index.html (200); tệp khóa AI cục bộ không được phát ra", async () => {
  const r = await goi("/demo");
  ok([307, 308].includes(r.status) && r.headers.get("location").endsWith("/demo/index.html"), `/demo: ${r.status}`);
  ok((await goi("/demo/index.html")).status === 200, "/demo/index.html lỗi");
  for (const p of ["/demo/khoa_ai.local.js", "/khoa_ai.local.js"]) ok((await goi(p)).status === 404, `${p} bị phát ra ngoài`);
});

await kiem("Trợ lý trả lời (AI nếu có khóa, nếu không thì mô hình ý định); tin nhắn sai dạng trả 400", async () => {
  const j = await (await goi("/api/chat", { method: "POST", body: { messages: [{ role: "user", content: "xin chào" }] } })).json();
  ok(typeof j.tra_loi === "string" && j.tra_loi.length > 0, JSON.stringify(j).slice(0, 200));
  ok((await goi("/api/chat", { method: "POST", body: { messages: [] } })).status === 400, "tin nhắn rỗng không trả 400");
});

// Hồi quy lỗi 29/11/2026: useEffect(() => x.scrollIntoView(...)) trả về Promise (Chrome mới) -> React gọi như hàm dọn dẹp
// -> "i is not a function", trang trợ lý sập khi gửi câu hỏi. Effect phải dùng thân { ... } (không trả giá trị).
await kiem("Mã nguồn web: không effect nào trả về giá trị (useEffect(() => biểu_thức))", async () => {
  const goc = new URL("../web/src/", import.meta.url);
  const sai = readdirSync(goc, { recursive: true }).filter((f) => /\.tsx?$/.test(f))
    .filter((f) => /useEffect\(\(\)\s*=>\s*[^{\s]/.test(readFileSync(new URL(f.replaceAll("\\", "/"), goc), "utf8")));
  ok(!sai.length, `effect trả về giá trị ở: ${sai.join(", ")}`);
});

for (const [ten, d, loi] of KQ) console.log((d ? "ĐẠT       " : "KHÔNG ĐẠT ") + ten + (d ? "" : `\n           -> ${loi}`));
console.log(`\n${KQ.filter((x) => x[1]).length}/${KQ.length} phép kiểm đạt`);
process.exit(KQ.every((x) => x[1]) ? 0 : 1);
