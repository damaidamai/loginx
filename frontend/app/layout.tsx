import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "Loginx · AI弱口令探测平台",
  description: "Loginx - AI 驱动的弱口令探测与自动化管理平台",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body
        className={`${geistSans.variable} ${geistMono.variable} antialiased bg-background text-foreground`}
      >
        <div className="flex min-h-screen">
          <aside className="hidden md:flex w-60 flex-col border-r bg-gradient-to-b from-slate-950 via-slate-900 to-slate-950 text-slate-50">
            <div className="px-6 py-5 text-xl font-semibold tracking-tight flex items-center gap-2">
              <span className="inline-flex size-8 items-center justify-center rounded-lg bg-slate-800 text-slate-50">L</span>
              Loginx
            </div>
            <nav className="flex-1 px-4 py-4 space-y-1 text-sm">
              <a href="/" className="flex items-center gap-2 rounded-md px-3 py-2 hover:bg-slate-800/60 transition-colors">
                <span>首页概览</span>
              </a>
              <a href="/tasks/new" className="flex items-center gap-2 rounded-md px-3 py-2 hover:bg-slate-800/60 transition-colors">
                <span>创建任务</span>
              </a>
              <a href="/tasks" className="flex items-center gap-2 rounded-md px-3 py-2 hover:bg-slate-800/60 transition-colors">
                <span>任务列表</span>
              </a>
            </nav>
            <div className="px-6 py-4 text-xs text-slate-400">
              AI-driven weak password testing
            </div>
          </aside>
          <main className="flex-1 min-h-screen bg-slate-50 text-slate-900">
            {children}
          </main>
        </div>
      </body>
    </html>
  );
}
