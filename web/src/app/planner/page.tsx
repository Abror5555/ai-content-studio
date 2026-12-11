"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AssetView, Card, ContentLanguageSelect, ErrorBox, errorText, Field, JobBar, PageHeader } from "@/components/ui";
import { type Asset, type Job, type Plan, type Scene, post, waitForJob } from "@/lib/api";
import { useAssets } from "@/lib/hooks";
import { fmt, useApp } from "@/lib/i18n";

const TRANSITIONS = ["cut", "fade", "dissolve", "slideleft", "wipeleft"];

export default function PlannerPage() {
  const { t, settings } = useApp();
  const [topic, setTopic] = useState("");
  const [format, setFormat] = useState<"short" | "long">("short");
  const [seconds, setSeconds] = useState(30);
  const [style, setStyle] = useState("");
  const [lang, setLang] = useState(settings.contentLanguage);
  const [plan, setPlan] = useState<Plan | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [burn, setBurn] = useState(true);
  const [music, setMusic] = useState("");
  const [job, setJob] = useState<Job | null>(null);
  const [result, setResult] = useState<Asset | null>(null);
  const { assets: audio } = useAssets("audio");

  useEffect(() => setLang(settings.contentLanguage), [settings.contentLanguage]);

  async function makePlan() {
    setBusy(true);
    setError("");
    try {
      setPlan(await post<Plan>("/api/plans", { topic, format, target_seconds: seconds, content_language: lang, style }));
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    } finally {
      setBusy(false);
    }
  }

  function setScene(i: number, patch: Partial<Scene>) {
    if (!plan) return;
    setPlan({ ...plan, scenes: plan.scenes.map((s, k) => (k === i ? { ...s, ...patch } : s)) });
  }

  async function generateAll() {
    if (!plan) return;
    setError("");
    setResult(null);
    try {
      const r = await post<{ job: Job }>("/api/plans/generate", {
        scenes: plan.scenes, format: plan.format, auto_render: true, burn_subtitles: burn, music_asset_id: music || null,
      });
      setJob(r.job);
      const done = await waitForJob(r.job.id, setJob, 5000);
      if (done.status === "done" && done.result.montage) setResult(done.result.montage.asset);
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    }
  }

  const total = plan?.scenes.reduce((s, x) => s + x.duration_seconds, 0) ?? 0;
  const running = job?.status === "queued" || job?.status === "running";

  return (
    <>
      <PageHeader title={t.planner.title} subtitle={t.planner.subtitle} />
      <Card>
        <Field label={t.planner.topic}>
          <textarea rows={3} value={topic} placeholder={t.planner.placeholder} onChange={(e) => setTopic(e.target.value)} />
        </Field>
        <div className="row3">
          <Field label={t.common.aspect}>
            <select value={format} onChange={(e) => setFormat(e.target.value as "short" | "long")}>
              <option value="short">{t.common.short}</option>
              <option value="long">{t.common.long}</option>
            </select>
          </Field>
          <Field label={`${t.planner.targetLength} (${t.common.seconds})`}>
            <input type="number" min={8} max={600} value={seconds} onChange={(e) => setSeconds(Number(e.target.value))} />
          </Field>
          <ContentLanguageSelect value={lang} onChange={setLang} />
        </div>
        <Field label={t.common.style}>
          <input value={style} onChange={(e) => setStyle(e.target.value)} placeholder="documentary, Pixar-like 3D, anime..." />
        </Field>
        <button className="primary" disabled={busy || topic.trim().length < 2} onClick={makePlan}>
          {busy ? t.common.generating : t.planner.makePlan}
        </button>
        <ErrorBox error={error} />
      </Card>

      {plan && (
        <Card>
          <h2>{plan.title}</h2>
          <p className="muted">{plan.description}</p>
          <div className="chips">{plan.tags.map((tag) => <span key={tag} className="chip">#{tag}</span>)}</div>
          <h3>{t.planner.scenes}</h3>
          {plan.scenes.map((s, i) => (
            <div key={i} className="scene">
              <div className="scene-head">
                <b>#{i + 1}</b>
                <select value={s.duration_seconds} onChange={(e) => setScene(i, { duration_seconds: Number(e.target.value) })}>
                  {[4, 6, 8].map((d) => <option key={d} value={d}>{d} {t.common.seconds}</option>)}
                </select>
                <select value={s.transition} onChange={(e) => setScene(i, { transition: e.target.value })}>
                  {TRANSITIONS.map((tr) => <option key={tr} value={tr}>{tr}</option>)}
                </select>
              </div>
              <Field label="Veo prompt">
                <textarea rows={3} value={s.video_prompt} onChange={(e) => setScene(i, { video_prompt: e.target.value })} />
              </Field>
              <div className="row2">
                <Field label={t.planner.narration}>
                  <textarea rows={2} value={s.narration} onChange={(e) => setScene(i, { narration: e.target.value })} />
                </Field>
                <Field label={t.planner.onScreen}>
                  <textarea rows={2} value={s.on_screen_text} onChange={(e) => setScene(i, { on_screen_text: e.target.value })} />
                </Field>
              </div>
            </div>
          ))}
          <div className="notice">{fmt(t.planner.estimate, { n: total })}. {t.videos.costNote}</div>
          <div className="row2">
            <label className="check">
              <input type="checkbox" checked={burn} onChange={(e) => setBurn(e.target.checked)} /> {t.planner.burnSubs}
            </label>
            <Field label={t.planner.music}>
              <select value={music} onChange={(e) => setMusic(e.target.value)}>
                <option value="">{t.montage.none}</option>
                {audio.map((a) => <option key={a.id} value={a.id}>{a.prompt || a.filename}</option>)}
              </select>
            </Field>
          </div>
          <button className="primary" disabled={running} onClick={generateAll}>{t.planner.generateAll}</button>
          <JobBar job={job} />
        </Card>
      )}

      {result && (
        <div className="grid">
          <AssetView asset={result} actions={<Link className="btn" href={`/publish/?asset=${result.id}`}>{t.common.publish}</Link>} />
        </div>
      )}
    </>
  );
}
