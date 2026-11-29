import { NextResponse } from "next/server";
import { goiApi, LoiApi } from "@/lib/api";

const LOAI = new Set(["nha-pho", "can-ho"]);

// Chuyển yêu cầu định giá tới API mô hình (máy chủ Python) và trả kết quả về trình duyệt.
export async function POST(req: Request, ctx: RouteContext<"/api/dinh-gia/[loai]">) {
  const { loai } = await ctx.params;
  if (!LOAI.has(loai)) return NextResponse.json({ loi: "Loại không hợp lệ" }, { status: 404 });
  let dauVao: Record<string, unknown>;
  try {
    dauVao = await req.json();
  } catch {
    return NextResponse.json({ loi: "Dữ liệu gửi lên không phải JSON" }, { status: 400 });
  }
  try {
    const kq = await goiApi<{ gia_ty: number }>(`/dinh-gia/${loai}`, { method: "POST", body: JSON.stringify(dauVao) });
    return NextResponse.json(kq);
  } catch (e) {
    const status = e instanceof LoiApi ? (e.status === 422 ? 400 : 502) : 502;
    return NextResponse.json({ loi: e instanceof Error ? e.message : "Lỗi định giá" }, { status });
  }
}
