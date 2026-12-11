"use client";

import { useCallback, useEffect, useState } from "react";
import { api, type Asset, ApiError } from "./api";

export function useAssets(kind?: string) {
  const [assets, setAssets] = useState<Asset[]>([]);
  const [error, setError] = useState<string>("");
  const reload = useCallback(async () => {
    try {
      const q = kind ? `?kind=${kind}` : "";
      setAssets((await api<{ assets: Asset[] }>(`/api/assets${q}`)).assets);
      setError("");
    } catch (e) {
      setError(e instanceof ApiError ? e.message : String(e));
    }
  }, [kind]);
  useEffect(() => {
    reload();
  }, [reload]);
  return { assets, error, reload };
}

export function useLanguages() {
  const [langs, setLangs] = useState<{ code: string; name: string }[]>([
    { code: "uz", name: "O'zbekcha" },
    { code: "ru", name: "Русский" },
    { code: "en", name: "English" },
  ]);
  useEffect(() => {
    api<{ languages: { code: string; name: string }[] }>("/api/languages")
      .then((d) => setLangs(d.languages))
      .catch(() => {});
  }, []);
  return langs;
}
