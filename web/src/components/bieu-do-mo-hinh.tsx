"use client";
import { useSyncExternalStore } from "react";
import { Bar, BarChart, CartesianGrid, Cell, ErrorBar, LabelList, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

// Biểu đồ đi kèm bảng ở trang Mô hình. Màu: vàng = mô hình cuối, xanh = mô hình khác (tên luôn ghi ở trục,
// số ghi cạnh cột -> không phân biệt chỉ bằng màu). Râu = khoảng tin cậy 95% (bootstrap theo nhóm tin gần trùng).
const MAU_CUOI = "#c99a3b", MAU_KHAC = "#3d5a8a", LUOI = "#e1e8f3";
const pt = (v: number) => `${v.toFixed(1).replace(".", ",")}%`;
const hop = (r: Record<string, unknown>, k: string) => (typeof r[k] === "number" ? (r[k] as number) : NaN);

// Màn hình hẹp (điện thoại): tên ghi phía trên từng cột thay vì trục trái rộng 270px
const HEP = "(max-width: 640px)";
const theoDoiHep = (cb: () => void) => { const m = matchMedia(HEP); m.addEventListener("change", cb); return () => m.removeEventListener("change", cb); };

type Diem = { ten: string; nhan?: string; gt: number; lo: number; hi: number; rau: [number, number]; cuoi: boolean };

function Khung({ d, mien, nhan, moc0, chu }: { d: Diem[]; mien: [number, number]; nhan: string; moc0?: boolean; chu?: string }) {
  d = d.map((x) => ({ ...x, nhan: `${x.ten} · ${pt(x.gt)}` }));   // số ghi cạnh tên ở trục: không bị râu KTC đè
  const hep = useSyncExternalStore(theoDoiHep, () => matchMedia(HEP).matches, () => false);
  return (
    <div className="mt-4">
      <ResponsiveContainer width="100%" height={(hep ? 64 : 52) * d.length + 44}>
        <BarChart data={d} layout="vertical" margin={{ top: hep ? 18 : 4, right: hep ? 12 : 24, left: hep ? 0 : 8, bottom: 4 }} barCategoryGap={10}>
          <CartesianGrid horizontal={false} stroke={LUOI} />
          <XAxis type="number" domain={mien} height={hep ? 24 : 30} tickFormatter={(v) => pt(Number(v))} tick={{ fontSize: 12, fill: "#64748b" }} />
          <YAxis type="category" dataKey="nhan" hide={hep} width={270} tick={{ fontSize: 12, fill: "#334155" }} />
          {moc0 && <ReferenceLine x={0} stroke="#94a3b8" />}
          <Tooltip cursor={{ fill: "#f2f5fa" }}
            formatter={(_v, _n, p) => { const x = p.payload as Diem; return [`${pt(x.gt)} (KTC 95%: ${pt(x.lo)} … ${pt(x.hi)})`, nhan]; }} />
          <Bar dataKey="gt" radius={4} barSize={18} isAnimationActive={false}>
            {d.map((x) => <Cell key={x.ten} fill={x.cuoi ? MAU_CUOI : MAU_KHAC} />)}
            {hep && <LabelList dataKey="nhan" content={({ x, y, value }) => <text x={Number(x)} y={Number(y) - 6} fontSize={11} fill="#334155">{String(value)}</text>} />}
            <ErrorBar dataKey="rau" width={8} strokeWidth={2} stroke="#0f172a" direction="x" isAnimationActive={false} />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
      {chu ? <p className="mt-1 text-xs text-slate-500">{chu}</p> : <p className="mt-1 text-xs text-slate-500">
        <span className="mr-1 inline-block h-2.5 w-2.5 rounded-sm align-middle" style={{ background: MAU_CUOI }} />mô hình cuối
        <span className="ml-3 mr-1 inline-block h-2.5 w-2.5 rounded-sm align-middle" style={{ background: MAU_KHAC }} />mô hình khác
        <span className="ml-3">· vạch đen = khoảng tin cậy 95%</span>
      </p>}
    </div>
  );
}

// MAPE (%) của từng mô hình, kèm KTC 95% – dùng cho các bảng test / kiểm định chéo
export function BieuDoMape({ dong, cuoi }: { dong: Record<string, unknown>[]; cuoi: string }) {
  const d: Diem[] = dong.map((r): Diem => {
    const gt = hop(r, "MAPE (%)"), lo = hop(r, "MAPE thấp (95%)"), hi = hop(r, "MAPE cao (95%)");
    return { ten: String(r["Mô hình"]), gt, lo, hi, rau: [gt - lo, hi - gt] as [number, number], cuoi: String(r["Mô hình"]).includes(cuoi) };
  }).filter((x) => Number.isFinite(x.gt));
  if (!d.length) return null;
  const max = Math.max(...d.map((x) => (Number.isFinite(x.hi) ? x.hi : x.gt)));
  return <Khung d={d} mien={[0, Math.ceil(max / 10) * 10]} nhan="MAPE (thấp hơn = tốt hơn)" />;
}

// Chênh MAPE của đối chứng so với mô hình cuối (điểm %), trên cùng các căn; âm = đối chứng sai ít hơn
export function BieuDoChenh({ dong }: { dong: Record<string, unknown>[] }) {
  const d: Diem[] = dong.filter((r) => hop(r, "Chênh so với mô hình cuối (TDM)") !== 0 || hop(r, "KTC thấp") !== 0).flatMap((r) => [
    ["Toàn Thủ Dầu Một", "Chênh so với mô hình cuối (TDM)", "KTC thấp", "KTC cao"],
    ["Phú Hòa", "Chênh so với mô hình cuối (PH)", "KTC thấp (PH)", "KTC cao (PH)"],
  ].map(([vung, g, l, h]) => {
    const gt = hop(r, g), lo = hop(r, l), hi = hop(r, h);
    return { ten: vung, gt, lo, hi, rau: [gt - lo, hi - gt] as [number, number], cuoi: false };
  })).filter((x) => Number.isFinite(x.gt));
  if (!d.length) return null;
  const m = Math.ceil(Math.max(...d.flatMap((x) => [Math.abs(x.lo), Math.abs(x.hi)])));
  return <Khung d={d} mien={[-m, m]} nhan="Chênh MAPE (điểm %)" moc0
    chu="Cột = chênh MAPE của đối chứng trừ mô hình cuối (âm = đối chứng sai ít hơn); vạch đen = KTC 95%. Vạch cắt đường 0 = chưa đủ bằng chứng có khác biệt." />;
}
