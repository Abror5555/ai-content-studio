"use client";

import type { ReactNode } from "react";
import { type Asset, ApiError, type Job, mediaUrl } from "@/lib/api";
import { useLanguages } from "@/lib/hooks";
import { useApp } from "@/lib/i18n";

export function PageHeader({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <header className="page-header">
      <h1>{title}</h1>
      {subtitle && <p>{subtitle}</p>}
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
  if (e instanceof ApiError) return e.status === 0 ? offline : e.message;
  return String(e);
}

export function ErrorBox({ error }: { error: string }) {
  if (!error) return null;
  return <div className="error">{error}</div>;
}

export function JobBar({ job }: { job: Job | null }) {
  const { t } = useApp();
  if (!job) return null;
  const label = { queued: t.common.queued, running: t.common.running, done: t.common.done, error: t.common.error }[job.status];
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

export function AssetView({ asset, actions }: { asset: Asset; actions?: ReactNode }) {
  const src = mediaUrl(asset);
  return (
    <div className="asset">
      {asset.kind === "image" && <img src={src} alt={asset.prompt} loading="lazy" />}
      {asset.kind === "video" && <video src={src} controls preload="metadata" />}
      {asset.kind === "audio" && <audio src={src} controls />}
      <div className="asset-meta">
        <span className="tag">{asset.source}</span>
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
