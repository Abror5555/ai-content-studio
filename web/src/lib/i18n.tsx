"use client";

import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import en from "@/i18n/en";
import ru from "@/i18n/ru";
import uz, { type Messages } from "@/i18n/uz";
import { type AppSettings, DEFAULT_SETTINGS, loadSettings, saveSettings, type UiLang } from "./settings";

const DICTS: Record<UiLang, Messages> = { uz, ru, en };

interface Ctx {
  t: Messages;
  settings: AppSettings;
  update: (patch: Partial<AppSettings>) => void;
}

const I18nContext = createContext<Ctx>({ t: uz, settings: DEFAULT_SETTINGS, update: () => {} });

export function AppProvider({ children }: { children: ReactNode }) {
  const [settings, setSettings] = useState<AppSettings>(DEFAULT_SETTINGS);

  useEffect(() => {
    setSettings(loadSettings());
    const onChange = () => setSettings(loadSettings());
    window.addEventListener("acs-settings", onChange);
    return () => window.removeEventListener("acs-settings", onChange);
  }, []);

  useEffect(() => {
    document.documentElement.lang = settings.uiLang;
  }, [settings.uiLang]);

  const update = useCallback((patch: Partial<AppSettings>) => {
    const next = { ...loadSettings(), ...patch };
    saveSettings(next);
    setSettings(next);
  }, []);

  return <I18nContext.Provider value={{ t: DICTS[settings.uiLang] ?? uz, settings, update }}>{children}</I18nContext.Provider>;
}

export const useApp = () => useContext(I18nContext);

export function fmt(template: string, vars: Record<string, string | number>): string {
  return template.replace(/\{(\w+)\}/g, (_, k) => String(vars[k] ?? ""));
}
