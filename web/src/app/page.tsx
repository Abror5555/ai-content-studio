"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import Icon from "@/components/Icon";
import { AssetGrid, Card, ErrorBox, errorText } from "@/components/ui";
import { api, type Job, mediaUrl, post, type ProjectSummary, usd } from "@/lib/api";
import { useAssets } from "@/lib/hooks";
import { fmt, useApp } from "@/lib/i18n";
import { useStatus } from "@/lib/status";

const PROVIDER_LABELS: Record<string, string> = {
  claude: "Claude", openai: "ChatGPT / OpenAI", gemini: "Gemini", omni: "Gemini Omni", seedance: "Seedance (BytePlus)",
  youtube: "YouTube", instagram: "Instagram",
};

export default function Dashboard() {
  const { t } = useApp();
  const { status } = useStatus();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [error, setError] = useState("");
  const { assets } = useAssets();

  useEffect(() => {
    api<{ projects: ProjectSummary[] }>("/api/studio/projects")
      .then((d) => setProjects(d.projects))
      .catch((e) => setError(errorText(e, t.common.backendOffline)));
    const load = () => api<{ jobs: Job[] }>("/api/jobs").then((d) => setJobs(d.jobs)).catch(() => {});
    load();
    const id = setInterval(load, 4000);
    return () => clearInterval(id);
  }, [t.common.backendOffline]);

  const assetById = Object.fromEntries(assets.map((a) => [a.id, a]));

  return (
    <>
      <section className="hero">
        <h1>{t.dashboard.heroTitle}</h1>
        <p>{t.dashboard.heroText}</p>
        <Link className="btn primary big" href="/studio/"><Icon name="sparkles" size={17} /> {t.dashboard.newFilm}</Link>
        <div className="hero-art"><span /><span /><span /></div>
      </section>
      <ErrorBox error={error} />
      {status?.demo && (
        <div className="notice">
          <Icon name="key" size={16} /> {t.dashboard.demoBanner}{" "}
          <Link href="/settings/"><b>{t.dashboard.setupKeys}</b></Link>
        </div>
      )}
      {status && !status.ffmpeg && <div className="error"><Icon name="alert" size={16} /> {t.dashboard.ffmpegMissing}</div>}
      <div className="quick-grid">
        <Link className="quick" href="/images/"><span className="qi"><Icon name="image" /></span>{t.dashboard.qsImage}</Link>
        <Link className="quick" href="/videos/"><span className="qi"><Icon name="video" /></span>{t.dashboard.qsVideo}</Link>
        <Link className="quick" href="/montage/"><span className="qi"><Icon name="scissors" /></span>{t.dashboard.qsMontage}</Link>
      </div>
      <div className="dash-grid">
        <div>
          <Card>
            <div className="card-head">
              <h2><Icon name="film" /> {t.dashboard.projects}</h2>
              <Link href="/studio/" className="btn ghost">{t.nav.studio} <Icon name="arrowRight" size={14} /></Link>
            </div>
            {projects.length === 0 && <p className="muted">{t.studio.noProjects}</p>}
            <div className="project-list">
              {projects.slice(0, 6).map((p) => {
                const cover = p.cover_asset_id ? assetById[p.cover_asset_id] : null;
                return (
                  <Link key={p.id} className="project-item" href={`/studio/?p=${p.id}`}>
                    <span className="cover" style={cover?.kind === "image" ? { backgroundImage: `url(${mediaUrl(cover)})` } : undefined} />
                    <span className="pi-text">
                      <b>{p.title || "—"}</b>
                      <small>
                        {fmt(t.studio.scenesCount, { n: p.scenes })}
                        {p.output_asset_id ? ` · ${t.studio.ready}` : ""}
                        {p.demo ? ` · ${t.common.demo}` : ""}
                      </small>
                    </span>
                  </Link>
                );
              })}
            </div>
          </Card>
          <Card>
            <h2><Icon name="library" /> {t.dashboard.recent}</h2>
            <AssetGrid assets={assets.slice(0, 6)} />
          </Card>
        </div>
        <div>
          <Card>
            <h2><Icon name="globe" /> {t.dashboard.providers}</h2>
            <div className="stats">
              {status && Object.entries(status.providers).map(([k, v]) => (
                <div className="stat" key={k}>
                  <span>{PROVIDER_LABELS[k] ?? k}</span>
                  <span className={`pill ${v ? "ok" : ""}`}>{v ? t.common.configured : t.common.notConfigured}</span>
                </div>
              ))}
              {status && (
                <div className="stat">
                  <span>FFmpeg</span>
                  <span className={`pill ${status.ffmpeg ? "ok" : "warn"}`}>{status.ffmpeg ? t.common.configured : t.common.notConfigured}</span>
                </div>
              )}
            </div>
          </Card>
          {jobs.length > 0 && (
            <Card>
              <h2><Icon name="clock" /> {t.dashboard.jobs}</h2>
              <ul className="joblist">
                {jobs.slice(0, 8).map((j) => (
                  <li key={j.id}>
                    <span className={`dot ${j.status}`} /> <b>{j.title || j.kind}</b>{" "}
                    <span className="muted">{Math.round(j.progress * 100)}%</span>
                    {j.cost_spent_usd ? <span className="muted"> · {usd(j.cost_spent_usd)}</span> : null}
                    {j.error && <span className="error-inline"> {j.error}</span>}
                    {(j.status === "interrupted" || j.status === "error") && j.resumable && (
                      <button className="ghost sm" onClick={() => post(`/api/jobs/${j.id}/resume`, {}).then(() =>
                        api<{ jobs: Job[] }>("/api/jobs").then((d) => setJobs(d.jobs))).catch(() => {})}>
                        <Icon name="play" size={13} /> {t.jobs.resume}
                      </button>
                    )}
                  </li>
                ))}
              </ul>
            </Card>
          )}
        </div>
      </div>
    </>
  );
}
