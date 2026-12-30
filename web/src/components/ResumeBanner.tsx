"use client";

import { usePathname } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import Icon from "@/components/Icon";
import { errorText } from "@/components/ui";
import { api, type Job, post } from "@/lib/api";
import { fmt, useApp } from "@/lib/i18n";

/**
 * Server qayta yoqilganda to'xtab qolgan vazifalar (AUTO_RESUME o'chiq bo'lsa yoki davom ettirish xato bersa).
 * "Davom ettirish" — o'sha joyidan, tayyor qadamlar qayta to'lanmaydi (narx oldin tasdiqlangan).
 */
export default function ResumeBanner() {
  const { t } = useApp();
  const path = usePathname();
  const [items, setItems] = useState<Job[]>([]);
  const [hidden, setHidden] = useState(false);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const { jobs } = await api<{ jobs: Job[] }>("/api/jobs");
      setItems(jobs.filter((j) => j.status === "interrupted" && j.resumable));
    } catch {
      /* backend o'chiq bo'lsa Shell o'zi aytadi */
    }
  }, []);

  useEffect(() => {
    load();
  }, [load, path]);

  async function resume(j: Job) {
    setBusy(j.id);
    setError("");
    try {
      await post(`/api/jobs/${j.id}/resume`, {});
      setItems((xs) => xs.filter((x) => x.id !== j.id));
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    } finally {
      setBusy("");
    }
  }

  if (hidden || items.length === 0) return null;
  return (
    <div className="resume-bar">
      <Icon name="clock" size={16} />
      <div className="resume-list">
        <b>{fmt(t.jobs.interruptedTitle, { n: items.length })}</b>
        <span className="muted small">{t.jobs.interruptedHint}</span>
        {items.slice(0, 5).map((j) => (
          <div key={j.id} className="resume-item">
            <span>{j.title || j.kind}</span>
            <span className="muted small">{Math.round((j.progress || 0) * 100)}%</span>
            <button className="primary sm" disabled={busy === j.id} onClick={() => resume(j)}>
              <Icon name="play" size={14} /> {t.jobs.resume}
            </button>
          </div>
        ))}
        {error && <span className="error small">{error}</span>}
      </div>
      <button className="ghost icon-btn" title={t.common.close} onClick={() => setHidden(true)}><Icon name="x" size={16} /></button>
    </div>
  );
}
