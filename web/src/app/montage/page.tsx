"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AssetView, Card, ErrorBox, errorText, Field, JobBar, PageHeader } from "@/components/ui";
import { type Asset, type Job, mediaUrl, post, uploadFile, waitForJob } from "@/lib/api";
import { useAssets } from "@/lib/hooks";
import { useApp } from "@/lib/i18n";

interface Item {
  asset: Asset;
  duration: number;
  transition: string;
  caption: string;
}

const TRANSITIONS = ["cut", "fade", "dissolve", "slideleft", "wipeleft"];

export default function MontagePage() {
  const { t } = useApp();
  const { assets, reload } = useAssets();
  const [items, setItems] = useState<Item[]>([]);
  const [format, setFormat] = useState<"short" | "long" | "square">("short");
  const [audioId, setAudioId] = useState("");
  const [audioMode, setAudioMode] = useState<"music" | "replace">("music");
  const [volume, setVolume] = useState(0.35);
  const [burn, setBurn] = useState(false);
  const [job, setJob] = useState<Job | null>(null);
  const [error, setError] = useState("");
  const [result, setResult] = useState<Asset | null>(null);

  const visual = assets.filter((a) => a.kind === "image" || a.kind === "video");
  const audio = assets.filter((a) => a.kind === "audio" || a.kind === "video");

  useEffect(() => {
    const add = new URLSearchParams(window.location.search).get("add");
    if (add && assets.length && !items.length) {
      const a = assets.find((x) => x.id === add);
      if (a) addItem(a);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [assets]);

  function addItem(a: Asset) {
    setItems((prev) => [...prev, { asset: a, duration: a.kind === "image" ? 4 : 0, transition: prev.length ? "fade" : "cut", caption: "" }]);
  }
  function move(i: number, d: number) {
    setItems((prev) => {
      const next = [...prev];
      const j = i + d;
      if (j < 0 || j >= next.length) return prev;
      [next[i], next[j]] = [next[j], next[i]];
      return next;
    });
  }
  const patch = (i: number, p: Partial<Item>) => setItems((prev) => prev.map((x, k) => (k === i ? { ...x, ...p } : x)));

  async function onUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const files = Array.from(e.target.files ?? []);
    try {
      for (const f of files) await uploadFile(f);
      await reload();
    } catch (err) {
      setError(errorText(err, t.common.backendOffline));
    }
    e.target.value = "";
  }

  async function render() {
    setError("");
    setResult(null);
    try {
      const r = await post<{ job: Job }>("/api/montage/render", {
        format,
        clips: items.map((x) => ({
          asset_id: x.asset.id, transition: x.transition, caption: x.caption,
          duration: x.duration > 0 ? x.duration : null,
        })),
        audio_asset_id: audioId || null, audio_mode: audioMode, audio_volume: volume, burn_subtitles: burn,
      });
      setJob(r.job);
      const done = await waitForJob(r.job.id, setJob, 1500);
      if (done.status === "done") {
        setResult(done.result.asset);
        reload();
      }
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    }
  }

  const running = job?.status === "queued" || job?.status === "running";

  return (
    <>
      <PageHeader title={t.montage.title} subtitle={t.montage.subtitle} />
      <div className="split">
        <Card>
          <h2>{t.montage.library}</h2>
          <label className="btn upload">
            {t.common.upload}
            <input type="file" multiple accept="image/*,video/*,audio/*" onChange={onUpload} hidden />
          </label>
          <div className="thumbs">
            {visual.map((a) => (
              <button key={a.id} className="thumb" onClick={() => addItem(a)} title={a.prompt}>
                {a.kind === "image" ? <img src={mediaUrl(a)} alt="" /> : <video src={mediaUrl(a)} muted preload="metadata" />}
                <span>+</span>
              </button>
            ))}
          </div>
        </Card>
        <Card>
          <h2>{t.montage.timeline}</h2>
          {!items.length && <p className="muted">{t.common.empty}</p>}
          {items.map((x, i) => (
            <div key={`${x.asset.id}-${i}`} className="tl-item">
              <div className="tl-thumb">
                {x.asset.kind === "image" ? <img src={mediaUrl(x.asset)} alt="" /> : <video src={mediaUrl(x.asset)} muted preload="metadata" />}
              </div>
              <div className="tl-fields">
                <div className="row3">
                  <select value={x.transition} disabled={i === 0} onChange={(e) => patch(i, { transition: e.target.value })}>
                    {TRANSITIONS.map((tr) => <option key={tr} value={tr}>{tr}</option>)}
                  </select>
                  <input type="number" min={0} step={0.5} value={x.duration} title={t.montage.duration}
                         onChange={(e) => patch(i, { duration: Number(e.target.value) })} />
                  <div className="tl-btns">
                    <button onClick={() => move(i, -1)} title={t.montage.up}>↑</button>
                    <button onClick={() => move(i, 1)} title={t.montage.down}>↓</button>
                    <button onClick={() => setItems((p) => p.filter((_, k) => k !== i))} title={t.montage.remove}>✕</button>
                  </div>
                </div>
                <input placeholder={t.montage.caption} value={x.caption} onChange={(e) => patch(i, { caption: e.target.value })} />
              </div>
            </div>
          ))}
          <div className="row3">
            <Field label={t.common.aspect}>
              <select value={format} onChange={(e) => setFormat(e.target.value as "short" | "long" | "square")}>
                <option value="short">{t.common.short}</option>
                <option value="long">{t.common.long}</option>
                <option value="square">{t.common.square}</option>
              </select>
            </Field>
            <Field label={t.montage.audio}>
              <select value={audioId} onChange={(e) => setAudioId(e.target.value)}>
                <option value="">{t.montage.none}</option>
                {audio.map((a) => <option key={a.id} value={a.id}>{a.prompt || a.filename}</option>)}
              </select>
            </Field>
            <Field label={t.montage.audioMode}>
              <select value={audioMode} onChange={(e) => setAudioMode(e.target.value as "music" | "replace")}>
                <option value="music">{t.montage.audioMix}</option>
                <option value="replace">{t.montage.audioReplace}</option>
              </select>
            </Field>
          </div>
          <Field label={`${t.montage.volume}: ${Math.round(volume * 100)}%`}>
            <input type="range" min={0} max={1.5} step={0.05} value={volume} onChange={(e) => setVolume(Number(e.target.value))} />
          </Field>
          <label className="check">
            <input type="checkbox" checked={burn} onChange={(e) => setBurn(e.target.checked)} /> {t.planner.burnSubs}
          </label>
          <button className="primary" disabled={!items.length || running} onClick={render}>{t.montage.render}</button>
          <ErrorBox error={error} />
          <JobBar job={job} />
        </Card>
      </div>
      {result && (
        <div className="grid">
          <AssetView asset={result} actions={<Link className="btn" href={`/publish/?asset=${result.id}`}>{t.common.publish}</Link>} />
        </div>
      )}
    </>
  );
}
