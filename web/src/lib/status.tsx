"use client";

import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api, ApiError, type SetupStatus } from "./api";
import { useApp } from "./i18n";

interface StatusCtx {
  status: SetupStatus | null;
  offline: boolean;
  refresh: () => Promise<void>;
  setStatus: (s: SetupStatus) => void;
  wizardOpen: boolean;
  openWizard: (open: boolean) => void;
}

const Ctx = createContext<StatusCtx>({
  status: null, offline: false, refresh: async () => {}, setStatus: () => {}, wizardOpen: false, openWizard: () => {},
});

export function StatusProvider({ children }: { children: ReactNode }) {
  const { settings } = useApp();
  const [status, setStatus] = useState<SetupStatus | null>(null);
  const [offline, setOffline] = useState(false);
  const [wizardOpen, openWizard] = useState(false);

  const refresh = useCallback(async () => {
    try {
      const s = await api<SetupStatus>("/api/setup/status");
      setStatus(s);
      setOffline(false);
      if (!s.onboarded) openWizard(true);
    } catch (e) {
      setOffline(e instanceof ApiError && e.status === 0);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh, settings.backendUrl, settings.token]);

  return <Ctx.Provider value={{ status, offline, refresh, setStatus, wizardOpen, openWizard }}>{children}</Ctx.Provider>;
}

export const useStatus = () => useContext(Ctx);
