/**
 * 仪表板页面
 * 显示系统概览和关键指标
 */

'use client';

import React, { useState, useEffect } from 'react';
import { 
  Activity, 
  Globe, 
  Key, 
  AlertTriangle, 
  CheckCircle, 
  Clock,
  TrendingUp,
  Users
} from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui';
import { systemApi } from '@/services/api';

interface SystemStats {
  totalWebsites: number;
  activeTasks: number;
  totalPasswords: number;
  systemHealth: string;
  recentActivity: Array<{
    id: string;
    type: string;
    description: string;
    timestamp: string;
  }>;
}

export default function Dashboard() {
  const [stats, setStats] = useState<SystemStats>({
    totalWebsites: 0,
    activeTasks: 0,
    totalPasswords: 0,
    systemHealth: 'healthy',
    recentActivity: []
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadDashboardData();
  }, []);

  const loadDashboardData = async () => {
    try {
      setLoading(true);
      
      // 获取系统状态
      const statusResponse = await systemApi.getSystemStatus();
      
      // 模拟数据 - 实际应用中应该从API获取
      setStats({
        totalWebsites: 12,
        activeTasks: 3,
        totalPasswords: 45,
        systemHealth: 'healthy',
        recentActivity: [
          {
            id: '1',
            type: 'task_completed',
            description: '网站 "example.com" 分析完成',
            timestamp: '2024-01-15T10:30:00Z'
          },
          {
            id: '2',
            type: 'website_added',
            description: '添加新网站 "test-site.org"',
            timestamp: '2024-01-15T09:45:00Z'
          },
          {
            id: '3',
            type: 'password_created',
            description: '创建新密码记录',
            timestamp: '2024-01-15T08:20:00Z'
          }
        ]
      });
    } catch (error) {
      console.error('加载仪表板数据失败:', error);
    } finally {
      setLoading(false);
    }
  };

  const getActivityIcon = (type: string) => {
    switch (type) {
      case 'task_completed':
        return <CheckCircle className="h-4 w-4 text-green-500" />;
      case 'website_added':
        return <Globe className="h-4 w-4 text-blue-500" />;
      case 'password_created':
        return <Key className="h-4 w-4 text-yellow-500" />;
      case 'error':
        return <AlertTriangle className="h-4 w-4 text-red-500" />;
      default:
        return <Activity className="h-4 w-4 text-gray-500" />;
    }
  };

  const formatTime = (timestamp: string) => {
    const date = new Date(timestamp);
    const now = new Date();
    const diffInMinutes = Math.floor((now.getTime() - date.getTime()) / (1000 * 60));
    
    if (diffInMinutes < 1) return '刚刚';
    if (diffInMinutes < 60) return `${diffInMinutes} 分钟前`;
    if (diffInMinutes < 1440) return `${Math.floor(diffInMinutes / 60)} 小时前`;
    return `${Math.floor(diffInMinutes / 1440)} 天前`;
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="animate-pulse">
          <div className="h-8 bg-gray-300 rounded w-48 mb-6"></div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className="bg-white p-6 rounded-lg shadow">
                <div className="h-6 bg-gray-300 rounded w-24 mb-2"></div>
                <div className="h-8 bg-gray-300 rounded w-16"></div>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* 页面标题 */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">仪表板</h1>
        <p className="text-gray-600">系统概览和关键指标</p>
      </div>

      {/* 统计卡片 */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-gray-600">网站总数</CardTitle>
            <Globe className="h-4 w-4 text-blue-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-gray-900">{stats.totalWebsites}</div>
            <p className="text-xs text-green-600 flex items-center mt-1">
              <TrendingUp className="h-3 w-3 mr-1" />
              较上月增加 2 个
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-gray-600">活跃任务</CardTitle>
            <Activity className="h-4 w-4 text-green-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-gray-900">{stats.activeTasks}</div>
            <p className="text-xs text-gray-500 flex items-center mt-1">
              <Clock className="h-3 w-3 mr-1" />
              正在运行中
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-gray-600">密码总数</CardTitle>
            <Key className="h-4 w-4 text-yellow-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-gray-900">{stats.totalPasswords}</div>
            <p className="text-xs text-blue-600 flex items-center mt-1">
              <Users className="h-3 w-3 mr-1" />
              分配给 8 个网站
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-gray-600">系统状态</CardTitle>
            {stats.systemHealth === 'healthy' ? (
              <CheckCircle className="h-4 w-4 text-green-500" />
            ) : (
              <AlertTriangle className="h-4 w-4 text-red-500" />
            )}
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-gray-900">
              {stats.systemHealth === 'healthy' ? '正常' : '异常'}
            </div>
            <p className="text-xs text-green-600 mt-1">
              所有服务运行正常
            </p>
          </CardContent>
        </Card>
      </div>

      {/* 最近活动 */}
      <Card>
        <CardHeader>
          <CardTitle>最近活动</CardTitle>
        </CardHeader>
        <CardContent>
          {stats.recentActivity.length > 0 ? (
            <div className="space-y-4">
              {stats.recentActivity.map((activity) => (
                <div key={activity.id} className="flex items-start space-x-3">
                  {getActivityIcon(activity.type)}
                  <div className="flex-1 min-w-0">
                    <p className="text-sm text-gray-900">{activity.description}</p>
                    <p className="text-xs text-gray-500">{formatTime(activity.timestamp)}</p>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-8 text-gray-500">
              <Activity className="h-12 w-12 mx-auto mb-3 text-gray-300" />
              <p>暂无最近活动</p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* 快速操作 */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">添加网站</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-gray-600 mb-4">添加需要分析的登录目标网站</p>
            <button className="w-full px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors">
              立即添加
            </button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">创建任务</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-gray-600 mb-4">创建新的分析任务</p>
            <button className="w-full px-4 py-2 bg-green-600 text-white rounded-md hover:bg-green-700 transition-colors">
              创建任务
            </button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">系统设置</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-gray-600 mb-4">配置系统参数和偏好设置</p>
            <button className="w-full px-4 py-2 bg-gray-600 text-white rounded-md hover:bg-gray-700 transition-colors">
              进入设置
            </button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
