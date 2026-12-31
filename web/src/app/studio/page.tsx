"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import Icon from "@/components/Icon";
import { Card, ContentLanguageSelect, CostLine, ErrorBox, errorText, Field, JobBar } from "@/components/ui";
import {
  api, type Asset, type Character, type CostEstimate, estimate, type Job, mediaUrl, paidPost, type Project,
  type ProjectSummary, type StudioScene, type TextProvider, uploadFile, usd, type VideoProviderId,
  type VideoProviderInfo, waitForJob,
} from "@/lib/api";
import { useAssets } from "@/lib/hooks";
import { fmt, useApp } from "@/lib/i18n";
import { useStatus } from "@/lib/status";

const TEXT_MODELS: { id: TextProvider; label: string; sub: string }[] = [
  { id: "claude", label: "Claude", sub: "Anthropic" },
  { id: "openai", label: "ChatGPT", sub: "OpenAI" },
  { id: "gemini", label: "Gemini", sub: "Google" },
];
const LENGTHS = [30, 60, 120, 180, 300, 600, 900, 1200];
const TRANSITIONS = ["cut", "fade", "dissolve", "slideleft", "wipeleft"];
const LAST_KEY = "acs.lastProject";

function mmss(sec: number): string {
  const s = Math.round(sec);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

type Busy = Record<string, string>;

export default function StudioPage() {
  const { t, settings } = useApp();
  const { status } = useStatus();
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [project, setProject] = useState<Project | null>(null);
  const [error, setError] = useState("");

  // yangi film formasi
  const [topic, setTopic] = useState("");
  const [provider, setProvider] = useState<TextProvider>("claude");
  const [format, setFormat] = useState<"long" | "short">("long");
  const [length, setLength] = useState(180);
  const [audience, setAudience] = useState<"kids" | "family" | "adults">("kids");
  const [genre, setGenre] = useState("");
  const [style, setStyle] = useState("");
  const [lang, setLang] = useState(settings.contentLanguage);
  const [scriptJob, setScriptJob] = useState<Job | null>(null);
  useEffect(() => setLang(settings.contentLanguage), [settings.contentLanguage]);

  const loadList = useCallback(async () => {
    try {
      setProjects((await api<{ projects: ProjectSummary[] }>("/api/studio/projects")).projects);
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    }
  }, [t.common.backendOffline]);

  const openProject = useCallback(async (id: string) => {
    try {
      const p = await api<Project>(`/api/studio/projects/${id}`);
      setProject(p);
      window.localStorage.setItem(LAST_KEY, id);
      setError("");
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    }
  }, [t.common.backendOffline]);

  useEffect(() => {
    loadList();
    const q = new URLSearchParams(window.location.search).get("p") || window.localStorage.getItem(LAST_KEY);
    if (q) openProject(q).catch(() => {});
  }, [loadList, openProject]);

  // Sozlamalarda yoqilgan modelni oldindan tanlash
  useEffect(() => {
    if (!status) return;
    const first = TEXT_MODELS.find((m) => status.providers[m.id]);
    if (first && !status.providers[provider]) setProvider(first.id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status]);

  const writing = scriptJob?.status === "queued" || scriptJob?.status === "running";

  async function writeScript() {
    setError("");
    try {
      const r = await paidPost<{ job: Job }>("/api/studio/script", {
        topic, provider, format, target_seconds: length, content_language: lang, audience, genre, style,
        max_scene_seconds: format === "short" ? 6 : 10,
      });
      setScriptJob(r.job);
      const done = await waitForJob(r.job.id, setScriptJob, 2500);
      if (done.status === "error") setError(done.error || t.common.error);
      if (done.status === "done") {
        setProject(done.result.project);
        window.localStorage.setItem(LAST_KEY, done.result.project.id);
        loadList();
      }
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    }
  }

  return (
    <>
      <header className="page-header">
        <div>
          <h1>{t.studio.title}</h1>
          <p>{t.studio.subtitle}</p>
        </div>
      </header>
      <ErrorBox error={error} />
      <div className="studio">
        <div className="studio-side">
          <Card>
            <div className="card-head"><h2><Icon name="sparkles" /> {t.studio.newProject}</h2></div>
            <Field label={t.studio.topic}>
              <textarea rows={5} value={topic} placeholder={t.studio.topicPlaceholder} onChange={(e) => setTopic(e.target.value)} />
            </Field>
            <Field label={t.studio.scriptModel} hint={t.studio.scriptModelHint}>
              <div className="model-pick">
                {TEXT_MODELS.map((m) => (
                  <button key={m.id} className={provider === m.id ? "on" : ""} onClick={() => setProvider(m.id)}>
                    {m.label}
                    <small>{status?.providers[m.id] ? m.sub : t.common.demo}</small>
                  </button>
                ))}
              </div>
            </Field>
            <Field label={t.studio.format}>
              <div className="seg full">
                <button className={format === "long" ? "on" : ""} onClick={() => setFormat("long")}>{t.studio.formatLong}</button>
                <button className={format === "short" ? "on" : ""} onClick={() => setFormat("short")}>{t.studio.formatShort}</button>
              </div>
            </Field>
            <Field label={t.studio.audience}>
              <div className="seg full">
                {(["kids", "family", "adults"] as const).map((a) => (
                  <button key={a} className={audience === a ? "on" : ""} onClick={() => setAudience(a)}>{t.studio[a]}</button>
                ))}
              </div>
            </Field>
            <div className="row2">
              <Field label={t.studio.length}>
                <select value={length} onChange={(e) => setLength(Number(e.target.value))}>
                  {LENGTHS.filter((l) => format === "long" || l <= 180).map((l) => (
                    <option key={l} value={l}>{l < 60 ? `${l} ${t.common.seconds}` : `${l / 60} ${t.common.minutes}`}</option>
                  ))}
                </select>
              </Field>
              <Field label={t.studio.genre}>
                <input value={genre} placeholder={t.studio.genrePlaceholder} onChange={(e) => setGenre(e.target.value)} />
              </Field>
            </div>
            <Field label={t.studio.visualStyle}>
              <input value={style} placeholder={t.studio.stylePlaceholder} onChange={(e) => setStyle(e.target.value)} />
            </Field>
            <ContentLanguageSelect value={lang} onChange={setLang} />
            <button className="primary big" style={{ width: "100%" }} disabled={writing || topic.trim().length < 2} onClick={writeScript}>
              <Icon name="wand" size={17} /> {writing ? t.studio.writing : t.studio.writeScript}
            </button>
            <JobBar job={scriptJob && scriptJob.status !== "done" ? scriptJob : null} />
          </Card>
          <Card>
            <div className="card-head">
              <h2><Icon name="layers" /> {t.studio.projects}</h2>
              <button className="ghost icon-btn" title={t.common.refresh} onClick={loadList}><Icon name="clock" size={16} /></button>
            </div>
            {projects.length === 0 && <p className="muted small">{t.studio.noProjects}</p>}
            <div className="project-list">
              {projects.map((p) => (
                <button key={p.id} className={`project-item ${project?.id === p.id ? "on" : ""}`} onClick={() => openProject(p.id)}>
                  <span className="cover" />
                  <span className="pi-text">
                    <b>{p.title || "—"}</b>
                    <small>{fmt(t.studio.scenesCount, { n: p.scenes })} · {p.format === "short" ? "9:16" : "16:9"}{p.demo ? ` · ${t.common.demo}` : ""}</small>
                  </span>
                </button>
              ))}
            </div>
          </Card>
        </div>
        <div>
          {project ? (
            <ProjectView key={project.id} initial={project} onChanged={loadList} onDeleted={() => { setProject(null); window.localStorage.removeItem(LAST_KEY); loadList(); }} />
          ) : (
            <Card>
              <div className="empty-state">
                <div className="big-icon"><Icon name="film" size={34} /></div>
                <h2>{t.dashboard.heroTitle}</h2>
                <p>{t.dashboard.heroText}</p>
              </div>
            </Card>
          )}
        </div>
      </div>
    </>
  );
}

function ProjectView({ initial, onChanged, onDeleted }: { initial: Project; onChanged: () => void; onDeleted: () => void }) {
  const { t } = useApp();
  const [project, setProject] = useState<Project>(initial);
  const [scenes, setScenes] = useState<StudioScene[]>(initial.scenes);
  const [characters, setCharacters] = useState<Character[]>(initial.characters || []);
  const [title, setTitle] = useState(initial.title);
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState<Busy>({});
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const [assets, setAssets] = useState<Record<string, Asset>>(initial.assets || {});
  const [videoProviders, setVideoProviders] = useState<VideoProviderInfo[]>([]);
  const [voices, setVoices] = useState<Record<string, string[]>>({ openai: ["fable"], gemini: ["Kore"] });
  const { assets: audioLib } = useAssets("audio");

  // ishlab chiqarish sozlamalari
  const [mode, setMode] = useState<"auto" | "manual">("auto");
  const [imageProvider, setImageProvider] = useState<"gemini" | "openai">("gemini");
  const [voiceProvider, setVoiceProvider] = useState<"openai" | "gemini" | "none">("gemini");
  const [voice, setVoice] = useState("");
  const [voiceStyle, setVoiceStyle] = useState("");
  const [videoProvider, setVideoProvider] = useState<"none" | VideoProviderId>("none");
  const [imageToVideo, setImageToVideo] = useState(true);
  const [characterRefs, setCharacterRefs] = useState(true);
  const [price, setPrice] = useState<CostEstimate | null>(null);
  const [resolution, setResolution] = useState("720p");
  const [music, setMusic] = useState("");
  const [musicVolume, setMusicVolume] = useState(0.18);
  const [burn, setBurn] = useState(true);
  const [regenerate, setRegenerate] = useState(false);
  const [prodJob, setProdJob] = useState<Job | null>(null);

  const vertical = project.settings?.format === "short";

  useEffect(() => {
    api<{ providers: VideoProviderInfo[] }>("/api/video-providers").then((d) => setVideoProviders(d.providers)).catch(() => {});
    api<{ voices: Record<string, string[]>; default: Record<string, string> }>("/api/tts/voices").then((d) => {
      setVoices(d.voices);
      setVoice(d.default.gemini ?? d.voices.gemini?.[0] ?? "");
    }).catch(() => {});
  }, []);

  function apply(p: Project) {
    setProject(p);
    setScenes(p.scenes);
    setCharacters(p.characters || []);
    setTitle(p.title);
    setAssets(p.assets || {});
    setDirty(false);
  }

  function edit(i: number, patch: Partial<StudioScene>) {
    setScenes((prev) => prev.map((s, j) => (j === i ? { ...s, ...patch } : s)));
    setDirty(true);
  }

  function editCharacter(i: number, patch: Partial<Character>) {
    setCharacters((prev) => prev.map((c, j) => (j === i ? { ...c, ...patch } : c)));
    setDirty(true);
  }

  async function save(nextScenes = scenes, nextChars = characters): Promise<Project | null> {
    setError("");
    try {
      const p = await api<Project>(`/api/studio/projects/${project.id}`, {
        method: "PUT", body: JSON.stringify({ title, scenes: nextScenes, characters: nextChars.filter((c) => c.name.trim()) }),
      });
      apply(p);
      onChanged();
      setMsg(t.studio.saved);
      setTimeout(() => setMsg(""), 2000);
      return p;
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
      return null;
    }
  }

  async function sceneAction(sc: StudioScene, what: "image" | "voice" | "video") {
    setError("");
    if (dirty && !(await save())) return;
    setBusy((b) => ({ ...b, [sc.id]: what }));
    try {
      const r = await paidPost<{ job: Job }>(`/api/studio/projects/${project.id}/scenes/${sc.id}/${what}`, {
        image_provider: imageProvider, voice_provider: voiceProvider === "none" ? "gemini" : voiceProvider, voice, voice_style: voiceStyle,
        video_provider: videoProvider === "none" ? "seedance_flash" : videoProvider, resolution, image_to_video: imageToVideo,
      });
      const done = await waitForJob(r.job.id, undefined, 2000);
      if (done.status === "error") setError(done.error || t.common.error);
      else apply(done.result.project);
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    } finally {
      setBusy((b) => { const n = { ...b }; delete n[sc.id]; return n; });
    }
  }

  async function characterRef(i: number) {
    setError("");
    if (dirty && !(await save())) return;
    setBusy((b) => ({ ...b, [`char-${i}`]: "image" }));
    try {
      const r = await paidPost<{ job: Job }>(`/api/studio/projects/${project.id}/characters/${i}/ref`, { image_provider: imageProvider });
      const done = await waitForJob(r.job.id, undefined, 2000);
      if (done.status === "error") setError(done.error || t.common.error);
      else apply(done.result.project);
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    } finally {
      setBusy((b) => { const n = { ...b }; delete n[`char-${i}`]; return n; });
    }
  }

  async function uploadRef(i: number, file: File) {
    setError("");
    try {
      const a = await uploadFile(file);
      setAssets((m) => ({ ...m, [a.id]: a }));
      await save(scenes, characters.map((c, j) => (j === i ? { ...c, ref_asset_id: a.id } : c)));
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    }
  }

  function toggleSceneCharacter(i: number, name: string) {
    const cur = scenes[i].characters || [];
    edit(i, { characters: cur.includes(name) ? cur.filter((n) => n !== name) : [...cur, name] });
  }

  async function uploadTo(i: number, file: File, kind: "visual" | "voice") {
    setError("");
    try {
      const a = await uploadFile(file);
      const patch: Partial<StudioScene> = kind === "voice"
        ? { audio_asset_id: a.id }
        : a.kind === "video" ? { video_asset_id: a.id } : { image_asset_id: a.id, video_asset_id: null };
      const next = scenes.map((s, j) => (j === i ? { ...s, ...patch } : s));
      setAssets((m) => ({ ...m, [a.id]: a }));
      await save(next);
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    }
  }

  function addScene() {
    const blank: StudioScene = {
      id: "", index: scenes.length, duration_seconds: 6, location: "", mood: "", image_prompt: "", video_prompt: "",
      narration: "", on_screen_text: "", transition: "cut", characters: [], image_asset_id: null, audio_asset_id: null,
      video_asset_id: null,
    };
    setScenes([...scenes, blank]);
    setDirty(true);
  }

  async function remove() {
    if (!window.confirm(t.studio.confirmDelete)) return;
    try {
      await api(`/api/studio/projects/${project.id}`, { method: "DELETE" });
      onDeleted();
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    }
  }

  const total = useMemo(() => scenes.reduce((s, x) => s + Number(x.duration_seconds || 0), 0), [scenes]);
  const missingVisual = scenes.filter((s) => !s.image_asset_id && !s.video_asset_id).length;
  const vp = videoProviders.find((p) => p.id === videoProvider);
  const producing = prodJob?.status === "queued" || prodJob?.status === "running";
  const output = project.output_asset_id ? assets[project.output_asset_id] : null;

  function produceBody() {
    return {
      mode, image_provider: imageProvider, voice_provider: voiceProvider, voice, voice_style: voiceStyle,
      video_provider: mode === "auto" ? videoProvider : "none", resolution, burn_subtitles: burn,
      music_asset_id: music || null, music_volume: musicVolume, regenerate, image_to_video: imageToVideo,
      character_refs: characterRefs,
    };
  }

  useEffect(() => setPrice(null), [mode, imageProvider, voiceProvider, videoProvider, resolution, regenerate, imageToVideo,
    characterRefs, scenes, characters]);

  async function checkPrice() {
    setError("");
    if (dirty && !(await save())) return;
    try {
      setPrice(await estimate(`/api/studio/projects/${project.id}/produce`, produceBody()));
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    }
  }

  async function produce() {
    setError("");
    if (dirty && !(await save())) return;
    try {
      const r = await paidPost<{ job: Job }>(`/api/studio/projects/${project.id}/produce`, produceBody());
      setProdJob(r.job);
      const done = await waitForJob(r.job.id, setProdJob, 2500);
      if (done.status === "error") setError(done.error || t.common.error);
      if (done.status === "done") {
        apply(done.result.project);
        onChanged();
      }
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    }
  }

  return (
    <>
      <Card>
        <div className="film-head">
          <div style={{ flex: 1, minWidth: 260 }}>
            <input className="film-title" value={title} onChange={(e) => { setTitle(e.target.value); setDirty(true); }} />
            {project.logline && <p className="logline">{project.logline}</p>}
            <div className="meta-row">
              <span className="pill accent">{TEXT_MODELS.find((m) => m.id === project.settings?.provider)?.label ?? "AI"}</span>
              <span className="pill">{vertical ? "9:16" : "16:9"}</span>
              <span className="pill"><Icon name="clock" size={12} /> {mmss(total)}</span>
              <span className="pill">{fmt(t.studio.scenesCount, { n: scenes.length })}</span>
              {project.demo && <span className="pill warn">{t.common.demo}</span>}
            </div>
          </div>
          <div className="row-btns">
            {dirty && <span className="muted small">{t.studio.unsaved}</span>}
            {msg && <span className="ok-text small">{msg}</span>}
            <button onClick={() => save()} disabled={!dirty}><Icon name="save" size={16} /> {t.studio.saveChanges}</button>
            <button className="ghost danger icon-btn" title={t.studio.deleteProject} onClick={remove}><Icon name="trash" size={16} /></button>
          </div>
        </div>
        {project.demo && <div className="notice" style={{ marginTop: 14, marginBottom: 0 }}><Icon name="sparkles" size={16} /> {t.common.demoResult}</div>}
        {project.style_guide && (
          <details className="more" style={{ marginTop: 14 }}>
            <summary>{t.studio.styleGuide}</summary>
            <p className="small muted">{project.style_guide}</p>
          </details>
        )}
      </Card>
      <ErrorBox error={error} />

      <Card>
        <div className="card-head">
          <h2><Icon name="user" /> {t.studio.charactersTitle}</h2>
          <button onClick={() => { setCharacters([...characters, { name: "", description: "", ref_asset_id: null }]); setDirty(true); }}>
            <Icon name="plus" size={16} /> {t.studio.addCharacter}
          </button>
        </div>
        <p className="muted small" style={{ marginTop: -6 }}>{t.studio.charactersHint}</p>
        <div className="char-grid">
          {characters.map((c, i) => {
            const ref = c.ref_asset_id ? assets[c.ref_asset_id] : null;
            const working = busy[`char-${i}`];
            return (
              <div className="char-card" key={i}>
                <div className="char-ref">
                  {ref ? <img src={mediaUrl(ref)} alt={c.name} /> : <span className="muted small"><Icon name="user" size={26} /><br />{t.studio.noRef}</span>}
                  {ref?.meta?.demo ? <span className="tag demo">demo</span> : null}
                </div>
                <div className="char-fields">
                  <input value={c.name} placeholder={t.studio.characterName} onChange={(e) => editCharacter(i, { name: e.target.value })} />
                  <textarea rows={3} value={c.description} placeholder={t.studio.characterDesc}
                    onChange={(e) => editCharacter(i, { description: e.target.value })} />
                  <div className="scene-tools">
                    <button disabled={!!working || !c.name.trim()} onClick={() => characterRef(i)}>
                      <Icon name="wand" size={14} /> {working ? "…" : t.studio.genRef}
                    </button>
                    <label className="upload-btn"><Icon name="upload" size={14} /> {t.studio.uploadRef}
                      <input type="file" accept="image/*" onChange={(e) => e.target.files?.[0] && uploadRef(i, e.target.files[0])} />
                    </label>
                    <button className="ghost danger icon-btn" title={t.common.delete}
                      onClick={() => { setCharacters(characters.filter((_, j) => j !== i)); setDirty(true); }}>
                      <Icon name="trash" size={14} />
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </Card>

      <div className="card-head" style={{ marginTop: 6 }}>
        <h2><Icon name="film" /> {t.studio.scenes}</h2>
        <button onClick={addScene}><Icon name="plus" size={16} /> {t.studio.addScene}</button>
      </div>
      <div className="storyboard">
        {scenes.map((sc, i) => {
          const video = sc.video_asset_id ? assets[sc.video_asset_id] : null;
          const image = sc.image_asset_id ? assets[sc.image_asset_id] : null;
          const audio = sc.audio_asset_id ? assets[sc.audio_asset_id] : null;
          const working = busy[sc.id];
          const saved = Boolean(sc.id);
          return (
            <div className="scene-card" key={sc.id || `new-${i}`}>
              <div className="scene-media">
                <div className={`frame ${vertical ? "vertical" : ""}`}>
                  {video ? <video src={mediaUrl(video)} controls preload="metadata" /> : image ? <img src={mediaUrl(image)} alt="" /> : <Icon name="image" size={28} />}
                  <span className="num">{i + 1}</span>
                  <span className="badges">
                    {(video?.meta?.demo || image?.meta?.demo) ? <span className="tag demo">demo</span> : null}
                    {video && <span className="tag">video</span>}
                  </span>
                </div>
                {audio && <audio src={mediaUrl(audio)} controls preload="none" />}
                <div className="scene-tools">
                  <button disabled={!!working || !saved} onClick={() => sceneAction(sc, "image")}><Icon name="image" size={14} /> {working === "image" ? "…" : t.studio.genImage}</button>
                  <button disabled={!!working || !saved || !sc.narration.trim()} onClick={() => sceneAction(sc, "voice")}><Icon name="mic" size={14} /> {working === "voice" ? "…" : t.studio.genVoice}</button>
                  <button disabled={!!working || !saved} onClick={() => sceneAction(sc, "video")}><Icon name="video" size={14} /> {working === "video" ? "…" : t.studio.genVideo}</button>
                </div>
                <div className="scene-tools">
                  <label className="upload-btn"><Icon name="upload" size={14} /> {t.studio.uploadVisual}
                    <input type="file" accept="image/*,video/*" onChange={(e) => e.target.files?.[0] && uploadTo(i, e.target.files[0], "visual")} />
                  </label>
                  <label className="upload-btn"><Icon name="mic" size={14} /> {t.studio.uploadVoice}
                    <input type="file" accept="audio/*" onChange={(e) => e.target.files?.[0] && uploadTo(i, e.target.files[0], "voice")} />
                  </label>
                </div>
              </div>
              <div className="scene-fields">
                <Field label={t.studio.narration}>
                  <textarea rows={3} value={sc.narration} onChange={(e) => edit(i, { narration: e.target.value })} />
                </Field>
                {characters.some((c) => c.name.trim()) && (
                  <div className="chips" aria-label={t.studio.sceneCharacters}>
                    <span className="muted small">{t.studio.sceneCharacters}:</span>
                    {characters.filter((c) => c.name.trim()).map((c) => (
                      <button key={c.name} className={`chip ${(sc.characters || []).includes(c.name) ? "on" : ""}`}
                        onClick={() => toggleSceneCharacter(i, c.name)}>{c.name}</button>
                    ))}
                  </div>
                )}
                <div className="scene-row">
                  <Field label={`${t.studio.duration} (${t.common.seconds})`}>
                    <input type="number" min={2} max={60} value={sc.duration_seconds} onChange={(e) => edit(i, { duration_seconds: Number(e.target.value) })} />
                  </Field>
                  <Field label={t.studio.transition}>
                    <select value={sc.transition} onChange={(e) => edit(i, { transition: e.target.value })}>
                      {TRANSITIONS.map((x) => <option key={x} value={x}>{x}</option>)}
                    </select>
                  </Field>
                  <Field label={t.studio.onScreen}>
                    <input value={sc.on_screen_text} onChange={(e) => edit(i, { on_screen_text: e.target.value })} />
                  </Field>
                </div>
                <details className="more">
                  <summary>{t.studio.imagePrompt} · {t.studio.videoPrompt}</summary>
                  <Field label={t.studio.imagePrompt}>
                    <textarea rows={3} value={sc.image_prompt} onChange={(e) => edit(i, { image_prompt: e.target.value })} />
                  </Field>
                  <Field label={t.studio.videoPrompt}>
                    <textarea rows={2} value={sc.video_prompt} onChange={(e) => edit(i, { video_prompt: e.target.value })} />
                  </Field>
                  <button className="ghost danger" onClick={() => { setScenes(scenes.filter((_, j) => j !== i)); setDirty(true); }}>
                    <Icon name="trash" size={14} /> {t.studio.removeScene}
                  </button>
                </details>
              </div>
            </div>
          );
        })}
      </div>

      <Card className="production" >
        <div className="card-head"><h2><Icon name="sparkles" /> {t.studio.production}</h2>
          <span className="muted small">{fmt(t.studio.estimate, { n: scenes.length, s: mmss(total) })}</span>
        </div>
        <p className="muted small" style={{ marginTop: -6 }}>{t.studio.productionHint}</p>
        <div className="mode-pick">
          <button className={mode === "auto" ? "on" : ""} onClick={() => setMode("auto")}><b>{t.studio.modeAuto}</b><small>{t.studio.modeAutoHint}</small></button>
          <button className={mode === "manual" ? "on" : ""} onClick={() => setMode("manual")}><b>{t.studio.modeManual}</b><small>{t.studio.modeManualHint}</small></button>
        </div>
        {mode === "auto" && (
          <>
            <Field label={t.studio.visuals}>
              <div className="seg full">
                <button className={videoProvider === "none" ? "on" : ""} onClick={() => setVideoProvider("none")}>{t.studio.visualsImages}</button>
                {videoProviders.map((p) => (
                  <button key={p.id} className={videoProvider === p.id ? "on" : ""} onClick={() => setVideoProvider(p.id)}>
                    {p.label}{p.configured ? "" : ` (${t.common.demo})`}
                  </button>
                ))}
              </div>
            </Field>
            {vp && <div className="notice"><Icon name="alert" size={16} /> {fmt(t.studio.videoCost, { note: vp.note, sec: Math.round(total) })}</div>}
            {vp && (
              <label className="check" title={t.studio.imageToVideoHint}>
                <input type="checkbox" checked={imageToVideo} onChange={(e) => setImageToVideo(e.target.checked)} /> {t.studio.imageToVideo}
                <span className="muted small"> — {t.studio.imageToVideoHint}</span>
              </label>
            )}
            <div className="row4">
              {(videoProvider === "none" || imageToVideo) && (
                <Field label={t.studio.imageModel}>
                  <select value={imageProvider} onChange={(e) => setImageProvider(e.target.value as "gemini" | "openai")}>
                    <option value="gemini">Gemini (Google)</option>
                    <option value="openai">GPT-Image (OpenAI)</option>
                  </select>
                </Field>
              )}
              {vp?.resolutions && (
                <Field label={t.common.resolution}>
                  <select value={resolution} onChange={(e) => setResolution(e.target.value)}>
                    {vp.resolutions.map((r) => <option key={r} value={r}>{r}</option>)}
                  </select>
                </Field>
              )}
              <Field label={t.studio.voiceModel}>
                <select value={voiceProvider} onChange={(e) => {
                  const v = e.target.value as "openai" | "gemini" | "none";
                  setVoiceProvider(v);
                  if (v !== "none") setVoice(voices[v]?.[0] ?? "");
                }}>
                  <option value="gemini">Gemini TTS</option>
                  <option value="openai">OpenAI TTS</option>
                  <option value="none">{t.studio.noVoice}</option>
                </select>
              </Field>
              {voiceProvider !== "none" && (
                <Field label={t.studio.voice}>
                  <select value={voice} onChange={(e) => setVoice(e.target.value)}>
                    {(voices[voiceProvider] ?? []).map((v) => <option key={v} value={v}>{v}</option>)}
                  </select>
                </Field>
              )}
            </div>
            {voiceProvider !== "none" && (
              <Field label={t.studio.voiceStyle}>
                <input value={voiceStyle} placeholder={t.studio.voiceStylePlaceholder} onChange={(e) => setVoiceStyle(e.target.value)} />
              </Field>
            )}
          </>
        )}
        {mode === "manual" && missingVisual > 0 && <div className="notice"><Icon name="alert" size={16} /> {fmt(t.studio.manualMissing, { n: missingVisual })}</div>}
        <div className="row2">
          <Field label={`${t.studio.music} (${t.common.optional})`}>
            <select value={music} onChange={(e) => setMusic(e.target.value)}>
              <option value="">{t.montage.none}</option>
              {audioLib.filter((a) => a.source === "upload").map((a) => <option key={a.id} value={a.id}>{a.prompt || a.filename}</option>)}
            </select>
          </Field>
          <Field label={`${t.studio.musicVolume}: ${Math.round(musicVolume * 100)}%`}>
            <input type="range" min={0} max={1} step={0.02} value={musicVolume} onChange={(e) => setMusicVolume(Number(e.target.value))} />
          </Field>
        </div>
        <label className="check"><input type="checkbox" checked={burn} onChange={(e) => setBurn(e.target.checked)} /> {t.common.burnSubs}</label>
        {mode === "auto" && <label className="check"><input type="checkbox" checked={regenerate} onChange={(e) => setRegenerate(e.target.checked)} /> {t.studio.regenerate}</label>}
        {mode === "auto" && characters.length > 0 && (
          <label className="check"><input type="checkbox" checked={characterRefs} onChange={(e) => setCharacterRefs(e.target.checked)} /> {t.studio.characterRefs}</label>
        )}
        {price && (
          <div className="notice price-line">
            <Icon name="alert" size={16} />
            {price.paid_items === 0 ? t.studio.priceFree : fmt(t.studio.priceLine, { usd: usd(price.total_usd), n: price.paid_items })}
          </div>
        )}
        <div className="row-btns">
          <button className="primary big" disabled={producing || (mode === "manual" && missingVisual > 0)} onClick={produce}>
            <Icon name="play" size={17} /> {producing ? t.studio.producing : t.studio.produce}
          </button>
          {mode === "auto" && <button disabled={producing} onClick={checkPrice}>{t.studio.checkPrice}</button>}
        </div>
        <JobBar job={prodJob && prodJob.status !== "done" ? prodJob : null} />
        {prodJob?.status === "done" && <CostLine cost={prodJob.result?.cost} />}
      </Card>

      {output && (
        <Card>
          <div className="card-head">
            <h2><Icon name="check" /> {t.studio.result}</h2>
            <div className="row-btns">
              <a className="btn" href={mediaUrl(output)} download><Icon name="upload" size={15} style={{ transform: "rotate(180deg)" }} /> {t.common.download}</a>
              <Link className="btn primary" href={`/publish/?asset=${output.id}`}><Icon name="send" size={15} /> {t.studio.toPublish}</Link>
            </div>
          </div>
          <div className="result-player"><video src={mediaUrl(output)} controls preload="metadata" /></div>
        </Card>
      )}
    </>
  );
}
