"use client";

export type UiLang = "uz" | "ru" | "en";

export interface AppSettings {
  backendUrl: string;
  token: string;
  uiLang: UiLang;
  contentLanguage: string;
}

const KEY = "acs.settings";

export const DEFAULT_SETTINGS: AppSettings = {
  backendUrl: process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000",
  token: "",
  uiLang: "uz",
  contentLanguage: "uz",
};

export function loadSettings(): AppSettings {
  if (typeof window === "undefined") return DEFAULT_SETTINGS;
  try {
    const raw = window.localStorage.getItem(KEY);
    return raw ? { ...DEFAULT_SETTINGS, ...JSON.parse(raw) } : DEFAULT_SETTINGS;
  } catch {
    return DEFAULT_SETTINGS;
  }
}

export function saveSettings(s: AppSettings): void {
  window.localStorage.setItem(KEY, JSON.stringify(s));
  window.dispatchEvent(new Event("acs-settings"));
}
