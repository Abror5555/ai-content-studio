"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AssetView, Card, ContentLanguageSelect, ErrorBox, errorText, Field, JobBar, PageHeader } from "@/components/ui";
import { type Asset, type Job, post, waitForJob } from "@/lib/api";
import { useApp } from "@/lib/i18n";

export default function VideosPage() {
  const { t, settings } = useApp();
  const [prompt, setPrompt] = useState("");
  const [aspect, setAspect] = useState<"9:16" | "16:9">("9:16");
  const [duration, setDuration] = useState(8);
  const [negative, setNegative] = useState("");
  const [enhance, setEnhance] = useState(true);
  const [lang, setLang] = useState(settings.contentLanguage);
  const [job, setJob] = useState<Job | null>(null);
  const [error, setError] = useState("");
  const [result, setResult] = useState<Asset | null>(null);

  useEffect(() => setLang(settings.contentLanguage), [settings.contentLanguage]);
  const busy = job?.status === "queued" || job?.status === "running";

  async function run() {
    setError("");
    setResult(null);
    try {
      const r = await post<{ job: Job }>("/api/videos/generate", {
        prompt, aspect_ratio: aspect, duration_seconds: duration, negative_prompt: negative, enhance, content_language: lang,
      });
      setJob(r.job);
      const done = await waitForJob(r.job.id, setJob, 5000);
      if (done.status === "done") setResult(done.result.asset);
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    }
  }

  return (
    <>
      <PageHeader title={t.videos.title} subtitle={t.videos.subtitle} />
      <div className="notice">{t.videos.costNote}</div>
      <Card>
        <Field label={t.common.idea}>
          <textarea rows={4} value={prompt} placeholder={t.videos.placeholder} onChange={(e) => setPrompt(e.target.value)} />
        </Field>
        <div className="row3">
          <Field label={t.common.aspect}>
            <select value={aspect} onChange={(e) => setAspect(e.target.value as "9:16" | "16:9")}>
              <option value="9:16">{t.common.short}</option>
              <option value="16:9">{t.common.long}</option>
            </select>
          </Field>
          <Field label={`${t.videos.duration} (${t.common.seconds})`}>
            <select value={duration} onChange={(e) => setDuration(Number(e.target.value))}>
              {[4, 6, 8].map((d) => <option key={d} value={d}>{d}</option>)}
            </select>
          </Field>
          <ContentLanguageSelect value={lang} onChange={setLang} />
        </div>
        <Field label={t.videos.negative}>
          <input value={negative} onChange={(e) => setNegative(e.target.value)} placeholder="text, watermark, blur" />
        </Field>
        <label className="check">
          <input type="checkbox" checked={enhance} onChange={(e) => setEnhance(e.target.checked)} /> {t.common.enhance}
        </label>
        <button className="primary" disabled={busy || prompt.trim().length < 2} onClick={run}>
          {busy ? t.common.generating : t.common.generate}
        </button>
        <ErrorBox error={error} />
        <JobBar job={job} />
      </Card>
      {result && (
        <div className="grid">
          <AssetView asset={result} actions={<Link className="btn" href={`/montage/?add=${result.id}`}>{t.common.useInMontage}</Link>} />
        </div>
      )}
    </>
  );
}
