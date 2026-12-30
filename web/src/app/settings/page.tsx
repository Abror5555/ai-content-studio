"use client";

import { useEffect, useState } from "react";
import Icon from "@/components/Icon";
import KeysForm, { AI_KEYS, SOCIAL_KEYS } from "@/components/KeysForm";
import ModelsSettings from "@/components/ModelsSettings";
import { Card, ContentLanguageSelect, ErrorBox, errorText, Field, PageHeader } from "@/components/ui";
import { api } from "@/lib/api";
import { useApp } from "@/lib/i18n";
import type { UiLang } from "@/lib/settings";
import { useStatus } from "@/lib/status";

export default function SettingsPage() {
  const { t, settings, update } = useApp();
  const { openWizard, refresh } = useStatus();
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
      await api("/api/setup/status");
      await refresh();
      setMsg(t.settings.ok);
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    }
  }

  return (
    <>
      <PageHeader
        title={t.settings.title}
        actions={<button onClick={() => openWizard(true)}><Icon name="wand" size={16} /> {t.settings.runSetup}</button>}
      />
      <div className="settings-grid">
        <div>
          <Card>
            <h2><Icon name="key" /> {t.settings.keysTitle}</h2>
            <p className="muted small">{t.settings.keysNote}</p>
            <KeysForm fields={AI_KEYS} />
          </Card>

          <Card>
            <h2><Icon name="send" /> {t.onboarding.socialTitle}</h2>
            <p className="muted small">{t.onboarding.socialText}</p>
            <KeysForm fields={SOCIAL_KEYS} />
          </Card>
        </div>
        <div>
          <Card>
            <h2><Icon name="globe" /> {t.settings.general}</h2>
            <Field label={t.settings.uiLanguage}>
              <div className="seg full">
                {([["uz", "O'zbekcha"], ["ru", "Русский"], ["en", "English"]] as [UiLang, string][]).map(([code, label]) => (
                  <button key={code} className={settings.uiLang === code ? "on" : ""} onClick={() => update({ uiLang: code })}>{label}</button>
                ))}
              </div>
            </Field>
            <ContentLanguageSelect value={contentLanguage} onChange={(v) => { setContentLanguage(v); update({ contentLanguage: v }); }} />
          </Card>
          <Card>
            <h2><Icon name="settings" /> {t.settings.connection}</h2>
            <Field label={t.settings.backendUrl} hint={t.settings.backendHint}>
              <input value={backendUrl} onChange={(e) => setBackendUrl(e.target.value)} />
            </Field>
            <Field label={t.settings.token}>
              <input type="password" value={token} onChange={(e) => setToken(e.target.value)} />
            </Field>
            <div className="row-btns">
              <button className="primary" onClick={save}><Icon name="save" size={16} /> {t.common.save}</button>
              <button onClick={test}>{t.settings.test}</button>
            </div>
            {msg && <p className="ok-text">{msg}</p>}
            <ErrorBox error={error} />
          </Card>
        </div>
      </div>
      <Card className="models-card">
        <h2 id="models"><Icon name="cpu" /> {t.models.title}</h2>
        <ModelsSettings />
      </Card>
    </>
  );
}
