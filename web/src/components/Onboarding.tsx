"use client";

import { useState } from "react";
import Icon from "@/components/Icon";
import KeysForm, { AI_KEYS, SOCIAL_KEYS } from "@/components/KeysForm";
import { ContentLanguageSelect, ErrorBox, errorText, Field } from "@/components/ui";
import { post, type SetupStatus } from "@/lib/api";
import { fmt, useApp } from "@/lib/i18n";
import type { UiLang } from "@/lib/settings";
import { useStatus } from "@/lib/status";

const TOTAL = 4;

export default function Onboarding() {
  const { t, settings, update } = useApp();
  const { status, setStatus, wizardOpen, openWizard } = useStatus();
  const [step, setStep] = useState(1);
  const [error, setError] = useState("");
  if (!wizardOpen || !status) return null;

  async function finish(goStudio = false) {
    setError("");
    try {
      if (status?.can_edit) {
        const s = await post<SetupStatus>("/api/setup/keys", { keys: {}, clear: [], onboarded: true });
        setStatus(s);
      }
      openWizard(false);
      setStep(1);
      if (goStudio) window.location.assign("/studio/");
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    }
  }

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal wizard">
        <div className="wizard-side">
          <div className="brand big"><span className="logo"><Icon name="film" size={20} /></span><span>{t.appName}</span></div>
          <ol className="wizard-steps">
            {[t.onboarding.welcomeTitle, t.onboarding.keysTitle, t.onboarding.socialTitle, t.onboarding.doneTitle].map((s, i) => (
              <li key={s} className={i + 1 === step ? "on" : i + 1 < step ? "past" : ""}>
                <span className="num">{i + 1 < step ? <Icon name="check" size={13} /> : i + 1}</span>{s}
              </li>
            ))}
          </ol>
        </div>
        <div className="wizard-main">
          <div className="eyebrow">{fmt(t.onboarding.step, { n: step, total: TOTAL })}</div>
          {step === 1 && (
            <>
              <h2>{t.onboarding.welcomeTitle}</h2>
              <p className="lead">{t.onboarding.welcomeText}</p>
              <Field label={t.settings.uiLanguage}>
                <div className="seg">
                  {([["uz", "O'zbekcha"], ["ru", "Русский"], ["en", "English"]] as [UiLang, string][]).map(([code, name]) => (
                    <button key={code} className={settings.uiLang === code ? "on" : ""} onClick={() => update({ uiLang: code })}>{name}</button>
                  ))}
                </div>
              </Field>
              <ContentLanguageSelect value={settings.contentLanguage} onChange={(v) => update({ contentLanguage: v })} />
            </>
          )}
          {step === 2 && (
            <>
              <h2>{t.onboarding.keysTitle}</h2>
              <p className="lead">{t.onboarding.keysText}</p>
              <KeysForm fields={AI_KEYS} submitLabel={t.onboarding.saveContinue} onSaved={() => setStep(3)} />
            </>
          )}
          {step === 3 && (
            <>
              <h2>{t.onboarding.socialTitle}</h2>
              <p className="lead">{t.onboarding.socialText}</p>
              <KeysForm fields={SOCIAL_KEYS} submitLabel={t.onboarding.saveContinue} onSaved={() => setStep(4)} />
            </>
          )}
          {step === 4 && (
            <>
              <h2>{t.onboarding.doneTitle}</h2>
              <div className={`mode-card ${status.demo ? "demo" : "live"}`}>
                <Icon name={status.demo ? "sparkles" : "check"} size={22} />
                <div>
                  <strong>{status.demo ? t.common.demo : t.common.live}</strong>
                  <p>{status.demo ? t.onboarding.doneDemo : t.onboarding.doneLive}</p>
                </div>
              </div>
            </>
          )}
          <ErrorBox error={error} />
          <div className="wizard-actions">
            {step > 1 && <button className="ghost back" onClick={() => setStep(step - 1)}>{t.common.back}</button>}
            <span className="spacer" />
            {step < TOTAL && (
              <>
                <button className="ghost demo" onClick={() => finish()}>{t.onboarding.continueDemo}</button>
                <button className="primary" onClick={() => setStep(step + 1)}>{step === 1 ? t.onboarding.start : t.common.next} <Icon name="arrowRight" size={16} /></button>
              </>
            )}
            {step === TOTAL && (
              <button className="primary" onClick={() => finish(true)}><Icon name="film" size={16} /> {t.onboarding.openStudio}</button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
