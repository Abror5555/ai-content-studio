"use client";

import { loadSettings } from "./settings";

export type AssetKind = "image" | "video" | "audio" | "file";

export interface Asset {
  id: string;
  filename: string;
  kind: AssetKind;
  source: string;
  prompt: string;
  size: number;
  created_at: number;
  url: string;
  meta: Record<string, unknown>;
}

export interface CostSummary {
  estimated_usd: number | null;
  approved_usd: number | null;
  spent_usd: number;
  by_kind: Record<string, number>;
  paid_calls: number;
  unknown_price_calls: number;
}

export interface Job {
  id: string;
  kind: string;
  title: string;
  status: "queued" | "running" | "done" | "error" | "interrupted";
  progress: number;
  message: string;
  result: any;
  error: string | null;
  error_code?: string | null;
  cost_estimate_usd?: number | null;
  cost_spent_usd?: number;
  resumable?: boolean;
  attempts?: number;
  created_at?: number;
}

export interface EstimateItem {
  key: string;
  kind: "text" | "image" | "voice" | "video";
  label: string;
  provider: string;
  model: string;
  usd: number;
  known: boolean;
  demo: boolean;
}

export interface CostEstimate {
  total_usd: number;
  by_kind: Record<string, number>;
  items: EstimateItem[];
  paid_items: number;
  demo_items: number;
  unknown_price_items: number;
  needs_approval: boolean;
  note: string;
}

export type TextProvider = "claude" | "openai" | "gemini";
export type VideoProviderId = "omni" | "seedance_flash" | "seedance";

export interface Character {
  name: string;
  description: string;
  ref_asset_id: string | null;
}

export interface StudioScene {
  id: string;
  index: number;
  duration_seconds: number;
  location: string;
  mood: string;
  image_prompt: string;
  video_prompt: string;
  narration: string;
  on_screen_text: string;
  transition: string;
  characters: string[];
  image_asset_id: string | null;
  audio_asset_id: string | null;
  video_asset_id: string | null;
}

export interface Project {
  id: string;
  title: string;
  logline: string;
  description: string;
  tags: string[];
  style_guide: string;
  characters: Character[];
  demo: boolean;
  settings: {
    provider: TextProvider; format: "short" | "long"; target_seconds: number; content_language: string;
    audience: string; genre: string; style: string; topic: string;
  };
  scenes: StudioScene[];
  output_asset_id: string | null;
  updated_at: number;
  assets: Record<string, Asset>;
}

export interface ProjectSummary {
  id: string;
  title: string;
  updated_at: number;
  scenes: number;
  demo: boolean;
  format: string;
  cover_asset_id: string | null;
  output_asset_id: string | null;
}

export interface VideoProviderInfo {
  id: VideoProviderId;
  label: string;
  key: string;
  min: number;
  max: number;
  aspects: string[];
  resolutions?: string[];
  note: string;
  configured: boolean;
}

export interface SetupStatus {
  onboarded: boolean;
  keys: Record<string, { configured: boolean; hint: string }>;
  providers: Record<string, boolean>;
  demo: boolean;
  ffmpeg: boolean;
  can_edit: boolean;
}


export class ApiError extends Error {
  /** `detail` — backend javobidagi `detail` (obyekt bo'lishi mumkin: {code, message, estimate}) */
  constructor(public status: number, message: string, public detail: any = null) {
    super(message);
  }

  get code(): string | undefined {
    return this.detail && typeof this.detail === "object" ? this.detail.code : undefined;
  }
}

/** Foydalanuvchi narx oynasida "Bekor qilish" ni bosdi. */
export const CANCELLED = "cancelled";

function base(): string {
  return loadSettings().backendUrl.replace(/\/$/, "");
}

export function mediaUrl(asset: Pick<Asset, "url">): string {
  return `${base()}${asset.url}`;
}

export async function api<T = any>(path: string, init: RequestInit = {}): Promise<T> {
  const { token } = loadSettings();
  const headers = new Headers(init.headers);
  if (init.body && !(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
  if (token) headers.set("x-app-token", token);
  let res: Response;
  try {
    res = await fetch(`${base()}${path}`, { ...init, headers });
  } catch {
    throw new ApiError(0, "offline");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const d = data.detail;
    const message = typeof d === "string" ? d : d && typeof d.message === "string" ? d.message : JSON.stringify(d ?? data);
    throw new ApiError(res.status, message, d ?? null);
  }
  return data as T;
}

export const post = <T = any>(path: string, body: unknown) => api<T>(path, { method: "POST", body: JSON.stringify(body) });

// --- pullik ish: narx taxmini va tasdiq ------------------------------------------------------------

type Confirmer = (estimate: CostEstimate) => Promise<boolean>;
let confirmer: Confirmer | null = null;

/** CostDialog (Shell ichida) o'zini shu yerga ro'yxatdan o'tkazadi. */
export function setCostConfirmer(fn: Confirmer | null): void {
  confirmer = fn;
}

/**
 * Pullik so'rov: server 409 `cost_approval_required` qaytarsa, narx oynasi ochiladi va tasdiqlansa so'rov
 * `approved_usd` bilan qayta yuboriladi. Bekor qilinsa `ApiError(0, CANCELLED)`.
 */
export async function paidPost<T = any>(path: string, body: Record<string, unknown>): Promise<T> {
  try {
    return await post<T>(path, body);
  } catch (e) {
    if (!(e instanceof ApiError) || e.code !== "cost_approval_required") throw e;
    const estimate = e.detail.estimate as CostEstimate;
    const ok = confirmer ? await confirmer(estimate) : window.confirm(e.message);
    if (!ok) throw new ApiError(-1, CANCELLED, { code: CANCELLED });
    return post<T>(path, { ...body, approved_usd: estimate.total_usd });
  }
}

/** Faqat taxmin (hech narsa boshlanmaydi). */
export async function estimate(path: string, body: Record<string, unknown>): Promise<CostEstimate> {
  return (await post<{ estimate: CostEstimate }>(path, { ...body, dry_run: true })).estimate;
}

export function usd(v: number | null | undefined): string {
  const n = Number(v || 0);
  return n > 0 && n < 0.01 ? "<$0.01" : `$${n.toFixed(2)}`;
}

export async function uploadFile(file: File): Promise<Asset> {
  const fd = new FormData();
  fd.append("file", file);
  return api<Asset>("/api/assets/upload", { method: "POST", body: fd });
}

export async function waitForJob(id: string, onUpdate?: (j: Job) => void, intervalMs = 2000): Promise<Job> {
  for (;;) {
    const job = await api<Job>(`/api/jobs/${id}`);
    onUpdate?.(job);
    if (job.status === "done" || job.status === "error" || job.status === "interrupted") return job;
    await new Promise((r) => setTimeout(r, intervalMs));
  }
}
