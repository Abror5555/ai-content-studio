"use client";

import { useEffect, useRef, useState } from "react";
import Icon from "@/components/Icon";
import { type CostEstimate, setCostConfirmer, usd } from "@/lib/api";
import { fmt, useApp } from "@/lib/i18n";

/**
 * Pullik ishdan oldingi tasdiq oynasi. Server 409 `cost_approval_required` qaytarganda `paidPost` shu oynani
 * ochadi; "Tasdiqlash" bosilsa so'rov `approved_usd` bilan qayta yuboriladi.
 */
export default function CostDialog() {
  const { t } = useApp();
  const [estimate, setEstimate] = useState<CostEstimate | null>(null);
  const resolver = useRef<((ok: boolean) => void) | null>(null);

  useEffect(() => {
    setCostConfirmer((est) => new Promise<boolean>((resolve) => {
      resolver.current?.(false);
      resolver.current = resolve;
      setEstimate(est);
    }));
    return () => setCostConfirmer(null);
  }, []);

  function close(ok: boolean) {
    resolver.current?.(ok);
    resolver.current = null;
    setEstimate(null);
  }

  if (!estimate) return null;
  const paid = estimate.items.filter((i) => !i.demo);
  const demo = estimate.items.length - paid.length;
  const kinds = Object.entries(estimate.by_kind);

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="cost-title">
      <div className="modal cost-modal">
        <h2 id="cost-title"><Icon name="alert" size={18} /> {t.cost.title}</h2>
        <p className="muted small">{t.cost.intro}</p>
        <div className="cost-total">
          <span>{t.cost.total}</span>
          <b>{usd(estimate.total_usd)}{estimate.unknown_price_items > 0 ? " + ?" : ""}</b>
        </div>
        {kinds.length > 1 && (
          <div className="cost-kinds">
            {kinds.map(([k, v]) => (
              <span key={k} className="pill">{t.cost.kinds[k as keyof typeof t.cost.kinds] ?? k}: {usd(v)}</span>
            ))}
          </div>
        )}
        {estimate.unknown_price_items > 0 && (
          <div className="notice"><Icon name="alert" size={16} /> {fmt(t.cost.unknown, { n: estimate.unknown_price_items })}</div>
        )}
        <details className="more">
          <summary>{fmt(t.cost.details, { n: paid.length })}</summary>
          <table className="cost-table">
            <tbody>
              {paid.map((i) => (
                <tr key={i.key}>
                  <td>{i.label}</td>
                  <td className="muted">{i.model}</td>
                  <td className="num">{i.known ? usd(i.usd) : t.cost.unknownPrice}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </details>
        {demo > 0 && <p className="muted small">{fmt(t.cost.demoParts, { n: demo })}</p>}
        <p className="muted small">{t.cost.providerNote}</p>
        <div className="row-btns end">
          <button onClick={() => close(false)}>{t.common.cancel}</button>
          <button className="primary" autoFocus onClick={() => close(true)}>
            <Icon name="check" size={16} /> {fmt(t.cost.confirm, { usd: usd(estimate.total_usd) + (estimate.unknown_price_items > 0 ? " + ?" : "") })}
          </button>
        </div>
      </div>
    </div>
  );
}
