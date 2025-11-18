import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";
import AppLayout from "@/components/layout/AppLayout";
import ErrorBoundary from "@/components/common/ErrorBoundary";
import ErrorNotifications from "@/components/common/ErrorNotifications";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "LoginX - 登录目标分析平台",
  description: "智能化的登录目标分析和自动化测试平台",
  keywords: "登录分析, 自动化测试, 网站安全, 表单分析",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN">
      <body
        className={`${geistSans.variable} ${geistMono.variable} antialiased`}
      >
        <ErrorBoundary>
          <AppLayout>
            {children}
          </AppLayout>
          <ErrorNotifications />
        </ErrorBoundary>
      </body>
    </html>
  );
}
