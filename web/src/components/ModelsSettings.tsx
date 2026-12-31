"use client";

import { useEffect, useState } from "react";
import Icon from "@/components/Icon";
import { ErrorBox, errorText } from "@/components/ui";
import { api } from "@/lib/api";
import { fmt, useApp } from "@/lib/i18n";

interface ModelOption {
  id: string;
  label: string;
  status: "active" | "deprecated" | "shutdown" | string;
  shutdown: string | null;
  replacement: string | null;
  note: string;
  price: Record<string, any>;
  available: boolean;
}

interface RoleInfo {
  role: string;
  label: string;
  current: string;
  default: string;
  source: "default" | "env" | "settings" | string;
  known: boolean;
  available: boolean;
  warnings: string[];
  options: ModelOption[];
}

interface ModelsResponse {
  roles: RoleInfo[];
  checked: string;
  can_edit: boolean;
}

// Har sifat narxi alohida ko'rsatiladi (masalan "360p $0.0232 · 720p $0.0695"): jadvalda yo'q sifat — noma'lum.
function table(t: Record<string, number> | undefined): string {
  return Object.entries(t ?? {}).map(([k, v]) => `${k} $${v}`).join(" · ");
}

function priceText(p: Record<string, any>): string {
  if (!p?.kind) return "";
  if (p.kind === "tokens") return `$${p.input_per_m} / $${p.output_per_m} · 1M token`;
  if (p.kind === "per_image") {
    if (p.per_image) return `${table(p.per_image)} / img`;
    if (p.per_quality) {
      return Object.entries(p.per_quality as Record<string, Record<string, number>>)
        .map(([size, q]) => `${size}: medium $${q.medium}`).join(" · ") + " / img";
    }
  }
  if (p.kind === "audio") return `$${p.output_per_m} / 1M audio token`;
  if (p.kind === "per_second") return `${table(p.per_second)} / s`;
  if (p.kind === "video_tokens") return `${table(p.per_m)} / 1M video token`;
  return "";
}

/** Sozlamalar → Modellar: har rol uchun model (reestr: backend `models.py`). */
export default function ModelsSettings() {
  const { t } = useApp();
  const [data, setData] = useState<ModelsResponse | null>(null);
  const [choice, setChoice] = useState<Record<string, string>>({});
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  function load(d: ModelsResponse) {
    setData(d);
    setChoice(Object.fromEntries(d.roles.map((r) => [r.role, r.current])));
  }

  useEffect(() => {
    api<ModelsResponse>("/api/settings/models").then(load).catch((e) => setError(errorText(e, t.common.backendOffline)));
  }, [t.common.backendOffline]);

  async function save() {
    if (!data) return;
    setError("");
    const models: Record<string, string | null> = {};
    for (const r of data.roles) {
      if (choice[r.role] !== r.current) models[r.role] = choice[r.role] === r.default ? null : choice[r.role];
    }
    try {
      const d = await api<ModelsResponse>("/api/settings/models", { method: "PUT", body: JSON.stringify({ models }) });
      load({ ...data, ...d });
      setMsg(t.models.saved);
      setTimeout(() => setMsg(""), 2500);
    } catch (e) {
      setError(errorText(e, t.common.backendOffline));
    }
  }

  if (!data) return <ErrorBox error={error} />;
  const dirty = data.roles.some((r) => choice[r.role] !== r.current);

  return (
    <>
      <p className="muted small">{t.models.note}</p>
      <p className="muted small">{fmt(t.models.checked, { date: data.checked })}</p>
      {!data.can_edit && <div className="notice"><Icon name="alert" size={16} /> {t.models.readonly}</div>}
      <div className="models-list">
        {data.roles.map((r) => {
          const sel = r.options.find((o) => o.id === choice[r.role]);
          return (
            <div className="model-row" key={r.role}>
              <div className="model-role">
                <b>{t.models.roles[r.role] ?? r.label}</b>
                <small className="muted">
                  {r.source === "env" ? t.models.fromEnv : r.source === "settings" ? t.models.fromSettings : t.models.byDefault}
                </small>
              </div>
              <select value={choice[r.role]} disabled={!data.can_edit}
                onChange={(e) => setChoice((c) => ({ ...c, [r.role]: e.target.value }))}>
                {r.options.map((o) => (
                  <option key={o.id} value={o.id} disabled={!o.available}>
                    {o.label}{o.id === r.default ? ` (${t.models.byDefault})` : ""}
                    {o.status === "shutdown" || !o.available ? ` — ${t.models.shutdown}` : o.shutdown ? ` — ${fmt(t.models.deprecated, { date: o.shutdown })}` : ""}
                  </option>
                ))}
              </select>
              <div className="model-meta small muted">
                {sel?.note && <span>{sel.note}</span>}
                {sel && priceText(sel.price) && <span>{sel.note ? " · " : ""}{t.models.price}: {priceText(sel.price)}</span>}
                {r.warnings.map((w) => <span key={w} className="warn-text"> · {w}</span>)}
              </div>
            </div>
          );
        })}
      </div>
      {data.can_edit && (
        <div className="row-btns">
          <button className="primary" disabled={!dirty} onClick={save}><Icon name="save" size={16} /> {t.common.save}</button>
          {msg && <span className="ok-text small">{msg}</span>}
        </div>
      )}
      <ErrorBox error={error} />
    </>
  );
}
