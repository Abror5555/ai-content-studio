import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import Shell from "@/components/Shell";
import { AppProvider } from "@/lib/i18n";
import { StatusProvider } from "@/lib/status";
import "./globals.css";

export const metadata: Metadata = {
  title: "AI Content Studio",
  description: "AI bilan rasm, video, montaj va YouTube/Instagram'ga joylash",
};

export const viewport: Viewport = { width: "device-width", initialScale: 1, themeColor: "#07090f" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="uz">
      <body>
        <AppProvider>
          <StatusProvider>
            <Shell>{children}</Shell>
          </StatusProvider>
        </AppProvider>
      </body>
    </html>
  );
}
