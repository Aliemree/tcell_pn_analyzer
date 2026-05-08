import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "PN_AI – VoIP Log Analyzer",
  description: "VoIP log analysis for Push Notification, XMPP, and WebRTC call flows",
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
