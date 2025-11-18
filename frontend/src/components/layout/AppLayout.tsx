/**
 * 应用布局组件
 * 提供应用程序的整体布局结构
 */

'use client';

import React, { useState } from 'react';
import { 
  LayoutDashboard, 
  Globe, 
  Key, 
  Settings, 
  Menu, 
  X,
  Activity,
  Shield
} from 'lucide-react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { cn } from '@/lib/utils';

interface LayoutProps {
  children: React.ReactNode;
}

const navigation = [
  { name: '仪表板', href: '/', icon: LayoutDashboard },
  { name: '网站管理', href: '/websites', icon: Globe },
  { name: '任务列表', href: '/tasks', icon: Activity },
  { name: '密码管理', href: '/passwords', icon: Key },
  { name: '系统设置', href: '/settings', icon: Settings },
  { name: '安全中心', href: '/security', icon: Shield },
];

export default function AppLayout({ children }: LayoutProps) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const pathname = usePathname();

  return (
    <div className="min-h-screen bg-gray-50 flex">
      {/* 侧边栏 - 桌面端固定，移动端滑动 */}
      <>
        {/* 移动端背景遮罩 */}
        {sidebarOpen && (
          <div
            className="fixed inset-0 z-40 bg-black bg-opacity-25 lg:hidden"
            onClick={() => setSidebarOpen(false)}
          />
        )}

        {/* 侧边栏本体 */}
        <div className={cn(
          "fixed lg:static inset-y-0 left-0 z-50 w-64 bg-white shadow-lg transform transition-transform duration-300 ease-in-out lg:translate-x-0",
          sidebarOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        )}>
          {/* 侧边栏头部 */}
          <div className="flex items-center justify-between h-16 px-6 border-b border-gray-200">
            <div className="flex items-center">
              <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center">
                <span className="text-white font-bold text-lg">L</span>
              </div>
              <div className="ml-3">
                <h1 className="text-xl font-semibold text-gray-900">LoginX</h1>
                <p className="text-xs text-gray-500">登录目标分析平台</p>
              </div>
            </div>
            
            {/* 移动端关闭按钮 */}
            <button
              className="lg:hidden p-1 rounded-md text-gray-400 hover:text-gray-600"
              onClick={() => setSidebarOpen(false)}
            >
              <X className="h-6 w-6" />
            </button>
          </div>

          {/* 导航菜单 */}
          <nav className="flex-1 px-3 py-6">
            <div className="space-y-1">
              {navigation.map((item) => {
                const isActive = pathname === item.href;
                const Icon = item.icon;

                return (
                  <Link
                    key={item.name}
                    href={item.href}
                    className={cn(
                      'group flex items-center px-3 py-2 text-sm font-medium rounded-md transition-colors',
                      isActive
                        ? 'bg-blue-50 text-blue-700 border-r-2 border-blue-700'
                        : 'text-gray-600 hover:text-gray-900 hover:bg-gray-50'
                    )}
                    onClick={() => setSidebarOpen(false)}
                  >
                    <Icon
                      className={cn(
                        'mr-3 h-5 w-5 flex-shrink-0',
                        isActive ? 'text-blue-700' : 'text-gray-400 group-hover:text-gray-500'
                      )}
                    />
                    {item.name}
                  </Link>
                );
              })}
            </div>
          </nav>

          {/* 侧边栏底部 */}
          <div className="px-4 py-4 border-t border-gray-200">
            <div className="text-xs text-gray-500">
              <div className="mb-1">版本 1.0.0</div>
              <div>© 2024 LoginX</div>
            </div>
          </div>
        </div>
      </>

      {/* 主内容区域 */}
      <div className="flex-1 lg:ml-0 flex flex-col min-h-screen">
        {/* 顶部导航栏 */}
        <header className="bg-white shadow-sm border-b border-gray-200 lg:ml-0">
          <div className="flex items-center justify-between h-16 px-4 sm:px-6 lg:px-8">
            {/* 移动端菜单按钮 */}
            <button
              className="lg:hidden p-2 rounded-md text-gray-400 hover:text-gray-600"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu className="h-6 w-6" />
            </button>

            {/* 面包屑导航 */}
            <div className="flex-1 min-w-0">
              <nav className="flex items-center space-x-2 text-sm text-gray-500">
                <span>应用</span>
                <span>/</span>
                <span className="text-gray-900">
                  {navigation.find(item => item.href === pathname)?.name || '仪表板'}
                </span>
              </nav>
            </div>

            {/* 右侧工具栏 */}
            <div className="flex items-center space-x-4">
              {/* 用户信息 */}
              <div className="flex items-center space-x-3">
                <div className="w-8 h-8 bg-gray-300 rounded-full flex items-center justify-center">
                  <span className="text-sm font-medium text-gray-600">A</span>
                </div>
                <div className="hidden sm:block">
                  <div className="text-sm font-medium text-gray-900">管理员</div>
                  <div className="text-xs text-gray-500">在线</div>
                </div>
              </div>
            </div>
          </div>
        </header>

        {/* 主内容 */}
        <main className="flex-1 bg-gray-50">
          <div className="py-6">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
              {children}
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}