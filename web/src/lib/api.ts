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

export interface Scene {
  index: number;
  duration_seconds: number;
  video_prompt: string;
  narration: string;
  on_screen_text: string;
  transition: string;
}

export interface Plan {
  title: string;
  description: string;
  tags: string[];
  scenes: Scene[];
  format: "short" | "long";
  content_language: string;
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
