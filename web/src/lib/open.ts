"use client";

import { Capacitor } from "@capacitor/core";

/** Tashqi havolani ochadi: APK ichida tizim brauzerida, vebda yangi oynada. */
export async function openExternal(url: string): Promise<void> {
  if (Capacitor.isNativePlatform()) {
    const { Browser } = await import("@capacitor/browser");
    await Browser.open({ url });
  } else {
    window.open(url, "_blank", "noopener");
  }
}
