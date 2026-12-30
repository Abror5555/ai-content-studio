"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import CostDialog from "@/components/CostDialog";
import Icon, { type IconName } from "@/components/Icon";
import Onboarding from "@/components/Onboarding";
import ResumeBanner from "@/components/ResumeBanner";
import { useApp } from "@/lib/i18n";
import type { UiLang } from "@/lib/settings";
import { useStatus } from "@/lib/status";

type NavKey = "dashboard" | "studio" | "images" | "videos" | "montage" | "publish" | "library" | "settings";
interface Item { href: string; key: NavKey; icon: IconName }

const GROUPS: { key: "groupCreate" | "groupEdit" | "groupShare" | "groupManage" | null; items: Item[] }[] = [
  { key: null, items: [{ href: "/", key: "dashboard", icon: "home" }] },
  { key: "groupCreate", items: [
    { href: "/studio/", key: "studio", icon: "film" },
    { href: "/images/", key: "images", icon: "image" },
    { href: "/videos/", key: "videos", icon: "video" },
  ] },
  { key: "groupEdit", items: [{ href: "/montage/", key: "montage", icon: "scissors" }] },
  { key: "groupShare", items: [{ href: "/publish/", key: "publish", icon: "send" }] },
  { key: "groupManage", items: [
    { href: "/library/", key: "library", icon: "library" },
    { href: "/settings/", key: "settings", icon: "settings" },
  ] },
];

const MOBILE: NavKey[] = ["dashboard", "studio", "montage", "publish", "settings"];

export default function Shell({ children }: { children: ReactNode }) {
  const { t, settings, update } = useApp();
  const { status, offline } = useStatus();
  const path = usePathname() || "/";
  const norm = (p: string) => (p.endsWith("/") ? p : `${p}/`);
  const isActive = (href: string) => (href === "/" ? path === "/" : norm(path).startsWith(href));
  const all = GROUPS.flatMap((g) => g.items);
  const current = all.find((i) => isActive(i.href));

  return (
    <div className="shell">
      <aside className="sidebar">
        <Link href="/" className="brand">
          <span className="logo"><Icon name="film" size={18} /></span>
          <span className="brand-text"><b>{t.appName}</b><small>{t.tagline}</small></span>
        </Link>
        <nav>
          {GROUPS.map((g, gi) => (
            <div className="nav-group" key={gi}>
              {g.key && <div className="nav-title">{t.nav[g.key]}</div>}
              {g.items.map((it) => (
                <Link key={it.href} href={it.href} className={isActive(it.href) ? "active" : ""}>
                  <Icon name={it.icon} size={18} />
                  <span>{t.nav[it.key]}</span>
                </Link>
              ))}
            </div>
          ))}
        </nav>
        <div className="sidebar-foot">
          {status && (
            <Link href="/settings/" className={`mode-badge ${status.demo ? "demo" : "live"}`}>
              <span className="pulse" /> {status.demo ? t.common.demo : t.common.live}
            </Link>
          )}
        </div>
      </aside>
      <div className="main">
        <header className="topbar">
          <div className="crumb">
            {current && <Icon name={current.icon} size={16} />}
            <span>{current ? t.nav[current.key] : t.appName}</span>
          </div>
          <div className="topbar-right">
            {status && (
              <Link href="/settings/" className={`mode-badge sm ${status.demo ? "demo" : "live"}`}>
                <span className="pulse" /> {status.demo ? t.common.demo : t.common.live}
              </Link>
            )}
            <div className="seg sm">
              {(["uz", "ru", "en"] as UiLang[]).map((l) => (
                <button key={l} className={settings.uiLang === l ? "on" : ""} onClick={() => update({ uiLang: l })}>{l.toUpperCase()}</button>
              ))}
            </div>
          </div>
        </header>
        {offline && <div className="offline-bar"><Icon name="alert" size={16} /> {t.onboarding.offline}</div>}
        {!offline && <ResumeBanner />}
        <main className="content">{children}</main>
      </div>
      <nav className="bottom-nav">
        {all.filter((i) => MOBILE.includes(i.key)).map((it) => (
          <Link key={it.href} href={it.href} className={isActive(it.href) ? "active" : ""}>
            <Icon name={it.icon} size={20} />
            <span>{t.nav[it.key]}</span>
          </Link>
        ))}
      </nav>
      <Onboarding />
      <CostDialog />
    </div>
  );
}
