import { ArrowDown, ArrowLeft, ArrowRight, BrainCircuit, ChartScatter, Database, Funnel, MonitorSmartphone, ShieldCheck, type LucideIcon } from "lucide-react";

// Sơ đồ quy trình học máy: 6 khối nối mũi tên.
// Màn hình rộng: hình chữ S (hàng 1: 1 → 2 → 3, xuống, hàng 2: 4 ← 5 ← 6 chạy ngược) trên lưới 5 cột (khối | mũi tên | khối | mũi tên | khối).
// Điện thoại: xếp dọc, mũi tên chỉ xuống. Thứ tự DOM luôn 1 → 6 (đọc màn hình / in đúng thứ tự).
export type Buoc = { tieu_de: string; mo_ta: string; so?: string };

const ICON: LucideIcon[] = [Database, Funnel, ChartScatter, BrainCircuit, ShieldCheck, MonitorSmartphone];
// vị trí trên lưới lg (viết đủ tên lớp để Tailwind sinh được CSS)
const O_KHOI = ["lg:col-start-1 lg:row-start-1", "lg:col-start-3 lg:row-start-1", "lg:col-start-5 lg:row-start-1",
  "lg:col-start-5 lg:row-start-3", "lg:col-start-3 lg:row-start-3", "lg:col-start-1 lg:row-start-3"];
const O_MUI_TEN: [string, LucideIcon][] = [["lg:col-start-2 lg:row-start-1", ArrowRight], ["lg:col-start-4 lg:row-start-1", ArrowRight],
  ["lg:col-start-5 lg:row-start-2", ArrowDown], ["lg:col-start-4 lg:row-start-3", ArrowLeft], ["lg:col-start-2 lg:row-start-3", ArrowLeft]];

export function SoDoQuyTrinh({ buoc }: { buoc: Buoc[] }) {
  return (
    <ol className="grid grid-cols-1 gap-2 lg:grid-cols-[1fr_2.5rem_1fr_2.5rem_1fr] lg:gap-x-2 lg:gap-y-1">
      {buoc.flatMap((b, i) => {
        const Icon = ICON[i];
        const khoi = (
          <li key={`k${i}`} className={`flex gap-4 rounded-2xl border border-navy-100 bg-navy-50 p-5 ${O_KHOI[i]}`}>
            <span className="relative flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-navy-800 text-white">
              <Icon className="h-6 w-6" aria-hidden />
              <span className="absolute -right-2 -top-2 flex h-6 w-6 items-center justify-center rounded-full bg-gold-500 text-xs font-bold text-navy-900">{i + 1}</span>
            </span>
            <div className="min-w-0">
              <p className="font-semibold text-navy-900">{b.tieu_de}</p>
              <p className="mt-1 text-pretty text-sm leading-relaxed text-slate-600">{b.mo_ta}</p>
              {b.so && <p className="mt-2 inline-block rounded-lg bg-white px-2.5 py-0.5 text-xs font-semibold text-navy-800 ring-1 ring-navy-100">{b.so}</p>}
            </div>
          </li>
        );
        if (i === buoc.length - 1) return [khoi];
        const [o, MuiTen] = O_MUI_TEN[i];
        return [khoi, (
          <li key={`m${i}`} aria-hidden className={`flex items-center justify-center text-gold-600 ${o}`}>
            <ArrowDown className="h-5 w-5 lg:hidden" />
            <MuiTen className="hidden h-6 w-6 lg:block" />
          </li>
        )];
      })}
    </ol>
  );
}
