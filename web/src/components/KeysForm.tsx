"use client";

import { useState } from "react";
import Icon from "@/components/Icon";
import { ErrorBox, errorText } from "@/components/ui";
import { post, type SetupStatus } from "@/lib/api";
import { useApp } from "@/lib/i18n";
import { openExternal } from "@/lib/open";
import { useStatus } from "@/lib/status";

export const KEY_META: Record<string, { label: string; link: string; secret: boolean }> = {
  anthropic_api_key: { label: "Anthropic · Claude", link: "https://console.anthropic.com/settings/keys", secret: true },
  openai_api_key: { label: "OpenAI · ChatGPT", link: "https://platform.openai.com/api-keys", secret: true },
  gemini_api_key: { label: "Google · Gemini / Omni", link: "https://aistudio.google.com/apikey", secret: true },
  byteplus_api_key: { label: "BytePlus · Seedance", link: "https://console.byteplus.com/", secret: true },
  youtube_client_id: { label: "YouTube · Client ID", link: "https://console.cloud.google.com/apis/credentials", secret: false },
  youtube_client_secret: { label: "YouTube · Client secret", link: "https://console.cloud.google.com/apis/credentials", secret: true },
  instagram_access_token: { label: "Instagram · Access token", link: "https://developers.facebook.com/apps/", secret: true },
  instagram_user_id: { label: "Instagram · User ID", link: "https://developers.facebook.com/apps/", secret: false },
};

export const AI_KEYS = ["anthropic_api_key", "openai_api_key", "gemini_api_key", "byteplus_api_key"];
export const SOCIAL_KEYS = ["youtube_client_id", "youtube_client_secret", "instagram_access_token", "instagram_user_id"];

export default function KeysForm({ fields, onSaved, submitLabel, extra }: {
  fields: string[];
  onSaved?: (s: SetupStatus) => void;
  submitLabel?: string;
  extra?: { onboarded?: boolean };
}) {
  const { t } = useApp();
  const { status, setStatus } = useStatus();
  const [values, setValues] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const canEdit = status?.can_edit ?? true;

  async function save(clear: string[] = []) {
    setBusy(true);
    setError("");
    setMsg("");
    try {
      const keys = Object.fromEntries(Object.entries(values).filter(([, v]) => v.trim()));
      const s = await post<SetupStatus>("/api/setup/keys", { keys, clear, ...(extra ?? {}) });
      setStatus(s);
      setValues({});
      setMsg(t.settings.saved);
      onSaved?.(s);
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="keys-form">
      {!canEdit && <div className="notice">{t.settings.keysLocalOnly}</div>}
      {fields.map((f) => {
        const info = status?.keys[f];
        const meta = KEY_META[f];
        return (
          <div className="key-row" key={f}>
            <div className="key-head">
              <span className="key-name"><Icon name="key" size={15} /> {meta.label}</span>
              {info?.configured ? (
                <span className="pill ok"><Icon name="check" size={13} /> {t.common.configured} {info.hint}</span>
              ) : (
                <span className="pill">{t.common.notConfigured}</span>
              )}
            </div>
            <p className="key-help">{t.keys[f as keyof typeof t.keys]}</p>
            <div className="key-input">
              <input type={meta.secret ? "password" : "text"} autoComplete="off" spellCheck={false}
                placeholder={t.settings.keyPlaceholder} value={values[f] ?? ""} disabled={!canEdit}
                onChange={(e) => setValues({ ...values, [f]: e.target.value })} />
              <button className="ghost" type="button" onClick={() => openExternal(meta.link)}>{t.settings.getKey}</button>
              {info?.configured && canEdit && (
                <button className="ghost danger" title={t.settings.removeKey} disabled={busy} onClick={() => save([f])}>
                  <Icon name="trash" size={15} />
                </button>
              )}
            </div>
          </div>
        );
      })}
      <div className="row-btns">
        <button className="primary" disabled={busy || !canEdit} onClick={() => save()}>
          <Icon name="save" size={16} /> {submitLabel ?? t.settings.saveKeys}
        </button>
        {msg && <span className="ok-text">{msg}</span>}
      </div>
      <ErrorBox error={error} />
    </div>
  );
}
