"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Activity, Bell, Bookmark, FileSearch, FolderSearch, LayoutDashboard, ListFilter, MessagesSquare, Settings, Telescope, Wallet } from "lucide-react";
import { sections } from "@/lib/sections";

const icons = [LayoutDashboard, Activity, Telescope, ListFilter, MessagesSquare, FileSearch, Wallet, Bookmark, Bell, Settings];
export function Nav() {
  const path = usePathname();
  return <nav aria-label="Workspace">{[["", "Overview"], ...sections].map(([slug, label], index) => {
    const Icon = icons[index] ?? FolderSearch;
    const href = "/" + slug;
    return <Link key={href} href={href} aria-current={path === href || (slug && path.startsWith(href + "/")) ? "page" : undefined}><Icon size={17} />{label}</Link>;
  })}</nav>;
}
