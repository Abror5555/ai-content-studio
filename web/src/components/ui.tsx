"use client";

import { type ReactNode, useEffect, useState } from "react";
import { type Asset, ApiError, CANCELLED, type CostSummary, type Job, mediaUrl, type TextProvider, usd } from "@/lib/api";
import { useLanguages } from "@/lib/hooks";
import { useApp } from "@/lib/i18n";
import { useStatus } from "@/lib/status";

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: string; actions?: ReactNode }) {
  return (
    <header className="page-header">
      <div>
        <h1>{title}</h1>
        {subtitle && <p>{subtitle}</p>}
      </div>
      {actions && <div className="row-btns">{actions}</div>}
    </header>
  );
}

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <section className={`card ${className}`}>{children}</section>;
}

export function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <label className="field">
      <span className="label">{label}</span>
      {children}
      {hint && <span className="hint">{hint}</span>}
    </label>
  );
}

export function ContentLanguageSelect({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  const { t } = useApp();
  const langs = useLanguages();
  return (
    <Field label={t.common.contentLanguage} hint={t.common.contentLanguageHint}>
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        {langs.map((l) => (
          <option key={l.code} value={l.code}>
            {l.name}
          </option>
        ))}
      </select>
    </Field>
  );
}

export function errorText(e: unknown, offline: string): string {
  if (e instanceof ApiError) {
    if (e.code === CANCELLED) return "";  // foydalanuvchi narx oynasida bekor qildi
    return e.status === 0 ? offline : e.message;
  }
  return String(e);
}

export function ErrorBox({ error }: { error: string }) {
  if (!error) return null;
  return <div className="error">{error}</div>;
}

export function JobBar({ job }: { job: Job | null }) {
  const { t } = useApp();
  if (!job) return null;
  const label = { queued: t.common.queued, running: t.common.running, done: t.common.done, error: t.common.error,
                  interrupted: t.jobs.interrupted }[job.status];
  return (
    <div className={`job job-${job.status}`}>
      <div className="job-top">
        <strong>{label}</strong>
        <span>{job.message}</span>
        <span>{Math.round(job.progress * 100)}%</span>
      </div>
      <div className="bar">
        <div style={{ width: `${Math.round(job.progress * 100)}%` }} />
      </div>
      {job.error && <div className="error">{job.error}</div>}
    </div>
  );
}

/** Ish oxiridagi sarf: "Sarflandi: $0.42 (taxmin $0.45)". Demo ish uchun ko'rsatilmaydi. */
export function CostLine({ cost }: { cost?: CostSummary | null }) {
  const { t } = useApp();
  if (!cost || (!cost.spent_usd && !cost.estimated_usd && !cost.paid_calls)) return null;
  return (
    <div className="cost-line small">
      <b>{t.cost.spent}: {usd(cost.spent_usd)}</b>
      {cost.estimated_usd != null && <span className="muted"> · {t.cost.estimated}: {usd(cost.estimated_usd)}</span>}
      {cost.unknown_price_calls > 0 && <span className="muted"> · {t.cost.unknownSome}</span>}
      <span className="muted"> · {t.cost.providerNote}</span>
    </div>
  );
}

export function AssetView({ asset, actions }: { asset: Asset; actions?: ReactNode }) {
  const src = mediaUrl(asset);
  return (
    <div className="asset">
      {asset.kind === "image" && <img src={src} alt={asset.prompt} loading="lazy" />}
      {asset.kind === "video" && <video src={src} controls preload="metadata" />}
      {asset.kind === "audio" && <audio src={src} controls />}
      <div className="asset-meta">
        <span className="tag">{asset.source}</span>
        {asset.meta?.demo ? <span className="tag demo">demo</span> : null}
        <span className="prompt" title={asset.prompt}>
          {asset.prompt || asset.filename}
        </span>
      </div>
      {actions && <div className="asset-actions">{actions}</div>}
    </div>
  );
}

export function AssetGrid({ assets, actions }: { assets: Asset[]; actions?: (a: Asset) => ReactNode }) {
  const { t } = useApp();
  if (!assets.length) return <p className="muted">{t.common.empty}</p>;
  return (
    <div className="grid">
      {assets.map((a) => (
        <AssetView key={a.id} asset={a} actions={actions?.(a)} />
      ))}
    </div>
  );
}

const TEXT_LABELS: Record<string, string> = { claude: "Claude (Anthropic)", openai: "ChatGPT (OpenAI)", gemini: "Gemini (Google)" };

/** Matn modeli: ulangan birinchi provayder oldindan tanlanadi. */
export function useTextProvider(): [TextProvider, (p: TextProvider) => void] {
  const { status } = useStatus();
  const [value, setValue] = useState<TextProvider>("claude");
  const [touched, setTouched] = useState(false);
  useEffect(() => {
    if (touched || !status) return;
    const first = (["claude", "openai", "gemini"] as TextProvider[]).find((p) => status.providers[p]);
    if (first) setValue(first);
  }, [status, touched]);
  return [value, (p) => { setTouched(true); setValue(p); }];
}

export function TextModelSelect({ value, onChange }: { value: TextProvider; onChange: (p: TextProvider) => void }) {
  const { t } = useApp();
  const { status } = useStatus();
  return (
    <Field label={t.common.textModel}>
      <select value={value} onChange={(e) => onChange(e.target.value as TextProvider)}>
        {Object.entries(TEXT_LABELS).map(([id, label]) => (
          <option key={id} value={id}>{label}{status && !status.providers[id] ? ` · ${t.common.demo}` : ""}</option>
        ))}
      </select>
    </Field>
  );
}
