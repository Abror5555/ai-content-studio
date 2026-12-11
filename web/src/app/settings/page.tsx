"use client";

import { useEffect, useState } from "react";
import { Card, ContentLanguageSelect, ErrorBox, errorText, Field, PageHeader } from "@/components/ui";
import { api } from "@/lib/api";
import { useApp } from "@/lib/i18n";
import type { UiLang } from "@/lib/settings";

export default function SettingsPage() {
  const { t, settings, update } = useApp();
  const [backendUrl, setBackendUrl] = useState(settings.backendUrl);
  const [token, setToken] = useState(settings.token);
  const [contentLanguage, setContentLanguage] = useState(settings.contentLanguage);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    setBackendUrl(settings.backendUrl);
    setToken(settings.token);
    setContentLanguage(settings.contentLanguage);
  }, [settings]);

  function save() {
    update({ backendUrl: backendUrl.trim(), token: token.trim(), contentLanguage });
    setMsg(t.settings.saved);
  }

  async function test() {
    setError("");
    setMsg("");
    update({ backendUrl: backendUrl.trim(), token: token.trim() });
    try {
      await api("/api/providers");
      setMsg(t.settings.ok);
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    }
  }

  return (
    <>
      <PageHeader title={t.settings.title} />
      <Card>
        <Field label={t.settings.uiLanguage}>
          <select value={settings.uiLang} onChange={(e) => update({ uiLang: e.target.value as UiLang })}>
            <option value="uz">O'zbekcha</option>
            <option value="ru">Русский</option>
            <option value="en">English</option>
          </select>
        </Field>
        <Field label={t.settings.backendUrl} hint={t.settings.backendHint}>
          <input value={backendUrl} onChange={(e) => setBackendUrl(e.target.value)} />
        </Field>
        <Field label={t.settings.token}>
          <input type="password" value={token} onChange={(e) => setToken(e.target.value)} />
        </Field>
        <ContentLanguageSelect value={contentLanguage} onChange={setContentLanguage} />
        <div className="row-btns">
          <button className="primary" onClick={save}>{t.common.save}</button>
          <button onClick={test}>{t.settings.test}</button>
        </div>
        {msg && <p className="ok-text">{msg}</p>}
        <ErrorBox error={error} />
        <p className="muted small">{t.settings.keysNote}</p>
      </Card>
    </>
  );
}
