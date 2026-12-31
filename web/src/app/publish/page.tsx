"use client";

import { useEffect, useState } from "react";
import { AssetView, Card, ContentLanguageSelect, ErrorBox, errorText, Field, JobBar, PageHeader, TextModelSelect, useTextProvider } from "@/components/ui";
import { api, type Job, paidPost, post, waitForJob } from "@/lib/api";
import { useAssets } from "@/lib/hooks";
import { useApp } from "@/lib/i18n";
import { openExternal } from "@/lib/open";

interface YtStatus { configured: boolean; connected: boolean; channel?: { title: string }; warning?: string }
interface IgStatus { configured: boolean; username?: string; public_base_url?: boolean; warning?: string }

export default function PublishPage() {
  const { t, settings } = useApp();
  const { assets } = useAssets();
  const [assetId, setAssetId] = useState("");
  const [lang, setLang] = useState(settings.contentLanguage);
  const [textProvider, setTextProvider] = useTextProvider();
  const [summary, setSummary] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [tags, setTags] = useState("");
  const [privacy, setPrivacy] = useState("private");
  const [shorts, setShorts] = useState(true);
  const [kids, setKids] = useState(false);
  const [caption, setCaption] = useState("");
  const [yt, setYt] = useState<YtStatus | null>(null);
  const [ig, setIg] = useState<IgStatus | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [job, setJob] = useState<Job | null>(null);
  const [link, setLink] = useState("");

  const asset = assets.find((a) => a.id === assetId);
  const publishable = assets.filter((a) => a.kind === "video" || a.kind === "image");

  useEffect(() => setLang(settings.contentLanguage), [settings.contentLanguage]);
  useEffect(() => {
    const q = new URLSearchParams(window.location.search).get("asset");
    if (q) setAssetId(q);
    refreshStatus();
  }, []);
  useEffect(() => {
    if (asset?.meta?.format) setShorts(asset.meta.format === "short");
  }, [asset]);

  function refreshStatus() {
    api<YtStatus>("/api/youtube/status").then(setYt).catch(() => {});
    api<IgStatus>("/api/instagram/status").then(setIg).catch(() => {});
  }

  async function connectYt() {
    try {
      const { url } = await api<{ url: string }>("/api/youtube/auth-url");
      await openExternal(url);
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    }
  }

  async function writeMeta() {
    setBusy(true);
    setError("");
    try {
      const m = await paidPost<{ title: string; description: string; tags: string[]; instagram_caption: string }>("/api/metadata", {
        summary: summary || asset?.prompt || "", content_language: lang, platform: "youtube", provider: textProvider,
      });
      setTitle(m.title);
      setDescription(m.description);
      setTags(m.tags.join(", "));
      setCaption(m.instagram_caption);
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    } finally {
      setBusy(false);
    }
  }

  async function track(path: string, body: unknown) {
    setError("");
    setLink("");
    try {
      const r = await post<{ job: Job }>(path, body);
      setJob(r.job);
      const done = await waitForJob(r.job.id, setJob, 3000);
      if (done.status === "done") setLink(done.result.url || done.result.permalink || "");
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    }
  }

  const running = job?.status === "queued" || job?.status === "running";

  return (
    <>
      <PageHeader title={t.publish.title} subtitle={t.publish.subtitle} />
      <Card>
        <div className="row2">
          <Field label={t.publish.file}>
            <select value={assetId} onChange={(e) => setAssetId(e.target.value)}>
              <option value="">—</option>
              {publishable.map((a) => <option key={a.id} value={a.id}>{a.kind} · {(a.prompt || a.filename).slice(0, 60)}</option>)}
            </select>
          </Field>
          <ContentLanguageSelect value={lang} onChange={setLang} />
        </div>
        {asset && <div className="preview"><AssetView asset={asset} /></div>}
        <Field label={t.publish.summary}>
          <textarea rows={2} value={summary} onChange={(e) => setSummary(e.target.value)} />
        </Field>
        <TextModelSelect value={textProvider} onChange={setTextProvider} />
        <button disabled={busy || !(summary || asset)} onClick={writeMeta}>{busy ? t.common.generating : t.publish.writeWithClaude}</button>
        <ErrorBox error={error} />
      </Card>

      <div className="split">
        <Card>
          <h2>{t.publish.youtube}</h2>
          <p className="small">
            <span className={`chip ${yt?.connected ? "ok" : "off"}`}>{yt?.connected ? `${t.publish.connected}: ${yt.channel?.title ?? ""}` : t.publish.notConnected}</span>{" "}
            {yt?.configured && !yt.connected && <button onClick={connectYt}>{t.publish.connect}</button>}
            {yt?.connected && <button onClick={() => post("/api/youtube/disconnect", {}).then(refreshStatus)}>{t.publish.disconnect}</button>}
            {!yt?.configured && <span className="muted"> {t.common.notConfigured}</span>}
          </p>
          <div className="notice">{t.publish.ytNote}</div>
          <Field label={t.publish.titleField}><input maxLength={100} value={title} onChange={(e) => setTitle(e.target.value)} /></Field>
          <Field label={t.publish.description}><textarea rows={4} value={description} onChange={(e) => setDescription(e.target.value)} /></Field>
          <Field label={t.publish.tags}><input value={tags} onChange={(e) => setTags(e.target.value)} /></Field>
          <div className="row3">
            <Field label={t.publish.privacy}>
              <select value={privacy} onChange={(e) => setPrivacy(e.target.value)}>
                <option value="private">{t.publish.private}</option>
                <option value="unlisted">{t.publish.unlisted}</option>
                <option value="public">{t.publish.public}</option>
              </select>
            </Field>
            <label className="check"><input type="checkbox" checked={shorts} onChange={(e) => setShorts(e.target.checked)} /> {t.publish.asShorts}</label>
            <label className="check"><input type="checkbox" checked={kids} onChange={(e) => setKids(e.target.checked)} /> {t.publish.forKids}</label>
          </div>
          <button className="primary" disabled={running || !yt?.connected || asset?.kind !== "video" || !title}
            onClick={() => track("/api/youtube/upload", {
              asset_id: assetId, title, description, privacy, shorts, made_for_kids: kids, content_language: lang,
              tags: tags.split(",").map((s) => s.trim()).filter(Boolean),
            })}>
            {t.publish.uploadYoutube}
          </button>
        </Card>
        <Card>
          <h2>{t.publish.instagram}</h2>
          <p className="small">
            <span className={`chip ${ig?.configured ? "ok" : "off"}`}>{ig?.configured ? `${t.publish.connected}: @${ig.username ?? ""}` : t.common.notConfigured}</span>
          </p>
          <div className="notice">{t.publish.igNote}</div>
          <Field label={t.publish.caption}><textarea rows={5} value={caption} onChange={(e) => setCaption(e.target.value)} /></Field>
          <button className="primary" disabled={running || !ig?.configured || !asset}
            onClick={() => track("/api/instagram/publish", { asset_id: assetId, caption })}>
            {t.publish.publishInstagram}
          </button>
        </Card>
      </div>
      <JobBar job={job} />
      {link && <p><a href={link} target="_blank" rel="noreferrer">{link}</a></p>}
    </>
  );
}
