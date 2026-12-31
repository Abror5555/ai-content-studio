"use client";

export type UiLang = "uz" | "ru" | "en";

export interface AppSettings {
  backendUrl: string;
  token: string;
  uiLang: UiLang;
  contentLanguage: string;
}

const KEY = "acs.settings";

const FALLBACK_BACKEND = process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000";

/**
 * Backend manzili:
 *  - `ai-content-studio` buyrug'i ochgan sahifa backendning o'zidan keladi → o'sha manzil (window.location.origin);
 *  - `next dev` (3000-port) yoki Android ilova (Capacitor) → NEXT_PUBLIC_BACKEND_URL yoki Sozlamalardagi manzil.
 */
export function defaultBackendUrl(): string {
  if (typeof window === "undefined") return FALLBACK_BACKEND;
  const native = Boolean((window as any).Capacitor?.isNativePlatform?.());
  const { protocol, port, origin } = window.location;
  if (native || !protocol.startsWith("http") || port === "3000") return FALLBACK_BACKEND;
  return origin;
}

export const DEFAULT_SETTINGS: AppSettings = {
  backendUrl: FALLBACK_BACKEND,
  token: "",
  uiLang: "uz",
  contentLanguage: "uz",
};

export function loadSettings(): AppSettings {
  const defaults = { ...DEFAULT_SETTINGS, backendUrl: defaultBackendUrl() };
  if (typeof window === "undefined") return defaults;
  try {
    const raw = window.localStorage.getItem(KEY);
    return raw ? { ...defaults, ...JSON.parse(raw) } : defaults;
  } catch {
    return defaults;
  }
}

export function saveSettings(s: AppSettings): void {
  window.localStorage.setItem(KEY, JSON.stringify(s));
  window.dispatchEvent(new Event("acs-settings"));
}

/**
 * `ai-content-studio` token bilan ishga tushganda brauzerni `#token=...` bilan ochadi. Token birinchi API
 * so'rovidan oldin saqlanadi (modul yuklanishida) va manzildan olib tashlanadi (tarixda qolmasin).
 */
function takeTokenFromHash(): void {
  if (typeof window === "undefined") return;
  const m = window.location.hash.match(/(?:^#|&)token=([^&]+)/);
  if (!m) return;
  try {
    const current = loadSettings();
    window.localStorage.setItem(KEY, JSON.stringify({ ...current, token: decodeURIComponent(m[1]) }));
  } catch {
    /* localStorage yo'q — token qo'lda kiritiladi */
  }
  window.history.replaceState(null, "", window.location.pathname + window.location.search);
}

takeTokenFromHash();
