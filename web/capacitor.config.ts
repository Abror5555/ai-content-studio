import type { CapacitorConfig } from "@capacitor/cli";

const config: CapacitorConfig = {
  appId: "uz.abror.aicontentstudio",
  appName: "AI Content Studio",
  webDir: "out",
  server: {
    // Backend lokal tarmoqda http:// orqali ishlaganda so'rovlar bloklanmasligi uchun
    androidScheme: "http",
    cleartext: true,
  },
  android: { allowMixedContent: true },
};

export default config;
