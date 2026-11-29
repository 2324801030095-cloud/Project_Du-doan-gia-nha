// Thanh menu trên cùng (không có đăng nhập: web là bản minh họa công khai của đề tài).
import { House } from "lucide-react";
import Link from "next/link";
import { NavLinks } from "./nav-links";

/** Các mục menu chính (dùng chung cho menu máy tính và điện thoại). */
export const MUC_MENU = [
  { href: "/dinh-gia", ten: "Định giá" },
  { href: "/nha-pho", ten: "Nhà phố" },
  { href: "/can-ho", ten: "Căn hộ" },
  { href: "/ban-do", ten: "Bản đồ" },
  { href: "/xu-huong", ten: "Xu hướng" },
  { href: "/mo-hinh", ten: "Mô hình" },
  { href: "/tro-ly", ten: "Trợ lý" },
];

export function Header() {
  return (
    <header className="sticky top-0 z-[1000] border-b border-navy-100 bg-white">
      <div className="mx-auto flex h-16 max-w-7xl items-center gap-6 px-4 sm:px-6">
        <Link href="/" className="flex shrink-0 items-center gap-2 font-bold text-navy-900">
          <span className="grid size-9 place-items-center rounded-xl bg-navy-800 text-gold-400"><House size={18} /></span>
          <span className="hidden sm:inline">Giá nhà Phú Hòa</span>
        </Link>
        <NavLinks muc={MUC_MENU} />
      </div>
    </header>
  );
}
