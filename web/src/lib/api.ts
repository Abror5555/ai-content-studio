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

export interface Job {
  id: string;
  kind: string;
  title: string;
  status: "queued" | "running" | "done" | "error";
  progress: number;
  message: string;
  result: any;
  error: string | null;
}

export type TextProvider = "claude" | "openai" | "gemini";
export type VideoProviderId = "veo" | "seedance_flash" | "seedance";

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
  characters: { name: string; description: string }[];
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
  constructor(public status: number, message: string) {
    super(message);
  }
}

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
    const detail = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail ?? data);
    throw new ApiError(res.status, detail);
  }
  return data as T;
}

export const post = <T = any>(path: string, body: unknown) => api<T>(path, { method: "POST", body: JSON.stringify(body) });

export async function uploadFile(file: File): Promise<Asset> {
  const fd = new FormData();
  fd.append("file", file);
  return api<Asset>("/api/assets/upload", { method: "POST", body: fd });
}

export async function waitForJob(id: string, onUpdate?: (j: Job) => void, intervalMs = 2000): Promise<Job> {
  for (;;) {
    const job = await api<Job>(`/api/jobs/${id}`);
    onUpdate?.(job);
    if (job.status === "done" || job.status === "error") return job;
    await new Promise((r) => setTimeout(r, intervalMs));
  }
}
