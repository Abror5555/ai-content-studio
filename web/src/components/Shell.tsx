"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { useApp } from "@/lib/i18n";
import type { UiLang } from "@/lib/settings";

const ITEMS = [
  { href: "/", key: "dashboard", icon: "◎" },
  { href: "/images/", key: "images", icon: "▣" },
  { href: "/videos/", key: "videos", icon: "▶" },
  { href: "/planner/", key: "planner", icon: "✦" },
  { href: "/montage/", key: "montage", icon: "✂" },
  { href: "/publish/", key: "publish", icon: "⇪" },
  { href: "/library/", key: "library", icon: "▤" },
  { href: "/settings/", key: "settings", icon: "⚙" },
] as const;

export default function Shell({ children }: { children: ReactNode }) {
  const { t, settings, update } = useApp();
  const path = usePathname() || "/";
  const norm = (p: string) => (p.endsWith("/") ? p : `${p}/`);
  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="logo">AI</span>
          <span>{t.appName}</span>
        </div>
        <nav>
          {ITEMS.map((it) => (
            <Link key={it.href} href={it.href} className={norm(path) === it.href || (it.href === "/" && path === "/") ? "active" : ""}>
              <span className="icon">{it.icon}</span>
              <span>{t.nav[it.key]}</span>
            </Link>
          ))}
        </nav>
        <div className="lang-switch">
          {(["uz", "ru", "en"] as UiLang[]).map((l) => (
            <button key={l} className={settings.uiLang === l ? "on" : ""} onClick={() => update({ uiLang: l })}>
              {l.toUpperCase()}
            </button>
          ))}
        </div>
      </aside>
      <main className="content">{children}</main>
      <nav className="bottom-nav">
        {ITEMS.filter((i) => i.key !== "library" && i.key !== "videos").map((it) => (
          <Link key={it.href} href={it.href} className={norm(path) === it.href ? "active" : ""}>
            <span className="icon">{it.icon}</span>
            <span>{t.nav[it.key]}</span>
          </Link>
        ))}
      </nav>
    </div>
  );
}
