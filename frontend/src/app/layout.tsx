import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "NP_AI – VoIP Log Analyzer",
  description: "Production-grade VoIP log analysis for Push Notification, XMPP, and WebRTC call flows",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
