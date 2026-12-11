"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AssetGrid, Card, ErrorBox, errorText, PageHeader } from "@/components/ui";
import { api, type Job } from "@/lib/api";
import { useAssets } from "@/lib/hooks";
import { useApp } from "@/lib/i18n";

const PROVIDER_LABELS: Record<string, string> = {
  claude: "Claude", openai: "OpenAI", gemini: "Gemini", veo: "Veo", youtube: "YouTube", instagram: "Instagram",
};

export default function Dashboard() {
  const { t } = useApp();
  const [providers, setProviders] = useState<Record<string, boolean> | null>(null);
  const [ffmpeg, setFfmpeg] = useState(true);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [error, setError] = useState("");
  const { assets } = useAssets();

  useEffect(() => {
    api<{ providers: Record<string, boolean>; ffmpeg: boolean }>("/api/providers")
      .then((d) => { setProviders(d.providers); setFfmpeg(d.ffmpeg); })
      .catch((e) => setError(errorText(e, t.common.backendOffline)));
    const load = () => api<{ jobs: Job[] }>("/api/jobs").then((d) => setJobs(d.jobs)).catch(() => {});
    load();
    const id = setInterval(load, 4000);
    return () => clearInterval(id);
  }, [t.common.backendOffline]);

  return (
    <>
      <PageHeader title={t.dashboard.title} subtitle={t.dashboard.subtitle} />
      <ErrorBox error={error} />
      <div className="row3">
        <Link className="quick" href="/images/">▣ {t.dashboard.qsImage}</Link>
        <Link className="quick" href="/planner/">✦ {t.dashboard.qsShort}</Link>
        <Link className="quick" href="/montage/">✂ {t.dashboard.qsMontage}</Link>
      </div>
      <Card>
        <h2>{t.dashboard.providers}</h2>
        <div className="chips">
          {providers &&
            Object.entries(providers).map(([k, v]) => (
              <span key={k} className={`chip ${v ? "ok" : "off"}`}>
                {PROVIDER_LABELS[k] ?? k}: {v ? t.common.configured : t.common.notConfigured}
              </span>
            ))}
          {providers && <span className={`chip ${ffmpeg ? "ok" : "off"}`}>FFmpeg: {ffmpeg ? t.common.configured : t.common.notConfigured}</span>}
        </div>
      </Card>
      {jobs.length > 0 && (
        <Card>
          <h2>{t.dashboard.jobs}</h2>
          <ul className="joblist">
            {jobs.slice(0, 8).map((j) => (
              <li key={j.id}>
                <span className={`dot ${j.status}`} /> <b>{j.kind}</b> {j.title} <span className="muted">{Math.round(j.progress * 100)}%</span>
                {j.error && <span className="error-inline"> {j.error}</span>}
              </li>
            ))}
          </ul>
        </Card>
      )}
      <Card>
        <h2>{t.dashboard.recent}</h2>
        <AssetGrid assets={assets.slice(0, 8)} />
      </Card>
    </>
  );
}
