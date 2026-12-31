"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AssetGrid, Card, ContentLanguageSelect, ErrorBox, errorText, Field, PageHeader, TextModelSelect, useTextProvider } from "@/components/ui";
import { type Asset, paidPost } from "@/lib/api";
import { useApp } from "@/lib/i18n";

export default function ImagesPage() {
  const { t, settings } = useApp();
  const [prompt, setPrompt] = useState("");
  const [provider, setProvider] = useState<"gemini" | "openai">("gemini");
  const [aspect, setAspect] = useState("1:1");
  const [n, setN] = useState(1);
  const [enhance, setEnhance] = useState(true);
  const [style, setStyle] = useState("");
  const [lang, setLang] = useState(settings.contentLanguage);
  const [textProvider, setTextProvider] = useTextProvider();
  const [demo, setDemo] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [usedPrompt, setUsedPrompt] = useState("");
  const [results, setResults] = useState<Asset[]>([]);

  useEffect(() => setLang(settings.contentLanguage), [settings.contentLanguage]);

  async function run() {
    setBusy(true);
    setError("");
    try {
      const r = await paidPost<{ prompt: string; assets: Asset[]; demo?: boolean }>("/api/images/generate", {
        prompt, provider, aspect_ratio: aspect, n, enhance, content_language: lang, style, text_provider: textProvider,
      });
      setDemo(Boolean(r.demo));
      setUsedPrompt(r.prompt);
      setResults((prev) => [...r.assets, ...prev]);
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PageHeader title={t.images.title} subtitle={t.images.subtitle} />
      <Card>
        <Field label={t.common.idea}>
          <textarea rows={4} value={prompt} placeholder={t.images.placeholder} onChange={(e) => setPrompt(e.target.value)} />
        </Field>
        <div className="row3">
          <Field label={t.common.provider}>
            <select value={provider} onChange={(e) => setProvider(e.target.value as "gemini" | "openai")}>
              <option value="gemini">Gemini</option>
              <option value="openai">OpenAI (gpt-image-1)</option>
            </select>
          </Field>
          <Field label={t.common.aspect}>
            <select value={aspect} onChange={(e) => setAspect(e.target.value)}>
              <option value="1:1">1:1</option>
              <option value="9:16">9:16</option>
              <option value="16:9">16:9</option>
            </select>
          </Field>
          <Field label={t.common.count}>
            <input type="number" min={1} max={4} value={n} onChange={(e) => setN(Number(e.target.value))} />
          </Field>
        </div>
        <div className="row2">
          <Field label={t.common.style}>
            <input value={style} onChange={(e) => setStyle(e.target.value)} placeholder="cinematic, 3D cartoon, watercolor..." />
          </Field>
          <ContentLanguageSelect value={lang} onChange={setLang} />
        </div>
        <label className="check">
          <input type="checkbox" checked={enhance} onChange={(e) => setEnhance(e.target.checked)} /> {t.common.enhance}
        </label>
        {enhance && <TextModelSelect value={textProvider} onChange={setTextProvider} />}
        <button className="primary" disabled={busy || prompt.trim().length < 2} onClick={run}>
          {busy ? t.common.generating : t.common.generate}
        </button>
        <ErrorBox error={error} />
        {demo && <div className="notice">{t.common.demoResult}</div>}
        {usedPrompt && <p className="muted small">{t.common.prompt}: {usedPrompt}</p>}
      </Card>
      <AssetGrid
        assets={results}
        actions={(a) => (
          <Link className="btn" href={`/montage/?add=${a.id}`}>{t.common.useInMontage}</Link>
        )}
      />
    </>
  );
}
