"use client";

import Link from "next/link";
import { useState } from "react";
import { AssetGrid, ErrorBox, errorText, PageHeader } from "@/components/ui";
import { api, mediaUrl } from "@/lib/api";
import { useAssets } from "@/lib/hooks";
import { useApp } from "@/lib/i18n";

export default function LibraryPage() {
  const { t } = useApp();
  const [kind, setKind] = useState<string | undefined>(undefined);
  const { assets, error, reload } = useAssets(kind);
  const [err, setErr] = useState("");
  const tabs: [string | undefined, string][] = [[undefined, t.library.all], ["image", t.library.image], ["video", t.library.video], ["audio", t.library.audio]];

  return (
    <>
      <PageHeader title={t.library.title} />
      <div className="tabs">
        {tabs.map(([k, label]) => (
          <button key={label} className={kind === k ? "on" : ""} onClick={() => setKind(k)}>{label}</button>
        ))}
      </div>
      <ErrorBox error={error ? errorText(new Error(error), t.common.backendOffline) : err} />
      <AssetGrid
        assets={assets}
        actions={(a) => (
          <>
            <a className="btn" href={mediaUrl(a)} download>{t.common.download}</a>
            {a.kind !== "audio" && <Link className="btn" href={`/montage/?add=${a.id}`}>{t.common.useInMontage}</Link>}
            <button className="danger" onClick={() => api(`/api/assets/${a.id}`, { method: "DELETE" }).then(reload).catch((e) => setErr(String(e)))}>
              {t.common.delete}
            </button>
          </>
        )}
      />
    </>
  );
}
