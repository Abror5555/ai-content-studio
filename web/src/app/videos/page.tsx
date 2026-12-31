"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import Icon from "@/components/Icon";
import {
  AssetView, Card, ContentLanguageSelect, CostLine, ErrorBox, errorText, Field, JobBar, PageHeader, TextModelSelect, useTextProvider,
} from "@/components/ui";
import { api, type Asset, type Job, paidPost, type VideoProviderId, type VideoProviderInfo, waitForJob } from "@/lib/api";
import { fmt, useApp } from "@/lib/i18n";

export default function VideosPage() {
  const { t, settings } = useApp();
  const [providers, setProviders] = useState<VideoProviderInfo[]>([]);
  const [provider, setProvider] = useState<VideoProviderId>("seedance_flash");
  const [prompt, setPrompt] = useState("");
  const [aspect, setAspect] = useState("9:16");
  const [duration, setDuration] = useState(8);
  const [resolution, setResolution] = useState("720p");
  const [negative, setNegative] = useState("");
  const [enhance, setEnhance] = useState(true);
  const [textProvider, setTextProvider] = useTextProvider();
  const [lang, setLang] = useState(settings.contentLanguage);
  const [job, setJob] = useState<Job | null>(null);
  const [error, setError] = useState("");
  const [result, setResult] = useState<Asset | null>(null);
  const [demo, setDemo] = useState(false);

  useEffect(() => setLang(settings.contentLanguage), [settings.contentLanguage]);
  useEffect(() => {
    api<{ providers: VideoProviderInfo[] }>("/api/video-providers")
      .then((d) => setProviders(d.providers))
      .catch((e) => setError(errorText(e, t.common.backendOffline)));
  }, [t.common.backendOffline]);

  const info = providers.find((p) => p.id === provider);
  useEffect(() => {
    if (!info) return;
    setDuration((d) => Math.min(info.max, Math.max(info.min, d)));
    if (!info.aspects.includes(aspect)) setAspect(info.aspects[0]);
    if (info.resolutions && !info.resolutions.includes(resolution)) setResolution(info.resolutions[0]);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [info]);

  const busy = job?.status === "queued" || job?.status === "running";
  const durations = info ? Array.from({ length: info.max - info.min + 1 }, (_, i) => info.min + i) : [8];

  async function run() {
    setError("");
    setResult(null);
    try {
      const r = await paidPost<{ job: Job }>("/api/videos/generate", {
        prompt, provider, aspect_ratio: aspect, duration_seconds: duration, resolution, negative_prompt: negative,
        enhance, content_language: lang, text_provider: textProvider,
      });
      setJob(r.job);
      const done = await waitForJob(r.job.id, setJob, 4000);
      if (done.status === "error") setError(done.error || t.common.error);
      if (done.status === "done") {
        setResult(done.result.asset);
        setDemo(Boolean(done.result.demo));
      }
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    }
  }

  return (
    <>
      <PageHeader title={t.videos.title} subtitle={t.videos.subtitle} />
      <div className="notice"><Icon name="alert" size={16} /> {t.videos.costNote}</div>
      <Card>
        <Field label={t.videos.videoModel}>
          <div className="model-pick">
            {providers.map((p) => (
              <button key={p.id} className={provider === p.id ? "on" : ""} onClick={() => setProvider(p.id)}>
                {p.label}
                <small>{p.configured ? p.note : t.common.demo}</small>
              </button>
            ))}
          </div>
        </Field>
        {info && !info.configured && <p className="muted small">{fmt(t.videos.demoNote, { name: info.key === "gemini" ? "Gemini (Google AI Studio)" : "BytePlus ModelArk" })}</p>}
        <Field label={t.common.idea}>
          <textarea rows={4} value={prompt} placeholder={t.videos.placeholder} onChange={(e) => setPrompt(e.target.value)} />
        </Field>
        <div className="row4">
          <Field label={t.common.aspect}>
            <select value={aspect} onChange={(e) => setAspect(e.target.value)}>
              {(info?.aspects ?? ["9:16", "16:9"]).map((a) => <option key={a} value={a}>{a}</option>)}
            </select>
          </Field>
          <Field label={`${t.videos.duration} (${t.common.seconds})`}>
            <select value={duration} onChange={(e) => setDuration(Number(e.target.value))}>
              {durations.map((d) => <option key={d} value={d}>{d}</option>)}
            </select>
          </Field>
          {info?.resolutions && (
            <Field label={t.common.resolution}>
              <select value={resolution} onChange={(e) => setResolution(e.target.value)}>
                {info.resolutions.map((r) => <option key={r} value={r}>{r}</option>)}
              </select>
            </Field>
          )}
          <ContentLanguageSelect value={lang} onChange={setLang} />
        </div>
        <Field label={t.videos.negative}>
          <input value={negative} onChange={(e) => setNegative(e.target.value)} placeholder="text, watermark, blur" />
        </Field>
        <label className="check">
          <input type="checkbox" checked={enhance} onChange={(e) => setEnhance(e.target.checked)} /> {t.common.enhance}
        </label>
        {enhance && <TextModelSelect value={textProvider} onChange={setTextProvider} />}
        <button className="primary big" disabled={busy || prompt.trim().length < 2} onClick={run}>
          <Icon name="video" size={17} /> {busy ? t.common.generating : t.common.generate}
        </button>
        <ErrorBox error={error} />
        <JobBar job={job} />
        {job?.status === "done" && <CostLine cost={job.result?.cost} />}
      </Card>
      {result && (
        <>
          {demo && <div className="notice">{t.common.demoResult}</div>}
          <div className="grid">
            <AssetView asset={result} actions={<Link className="btn" href={`/montage/?add=${result.id}`}>{t.common.useInMontage}</Link>} />
          </div>
        </>
      )}
    </>
  );
}
