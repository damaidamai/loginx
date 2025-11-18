/**
 * 网站管理页面
 */

'use client';

import React, { useState, useEffect } from 'react';
import { Plus, Search, MoreVertical, Globe, ExternalLink, Trash2, Edit } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle, Button, Table, EmptyState } from '@/components/ui';
import { websitesApi } from '@/services/api';

interface Website {
  id: string;
  name: string;
  url: string;
  description?: string;
  status: 'active' | 'inactive' | 'error';
  created_at: string;
  last_analyzed?: string;
}

export default function WebsitesPage() {
  const [websites, setWebsites] = useState<Website[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    loadWebsites();
  }, []);

  const loadWebsites = async () => {
    try {
      setLoading(true);
      const response = await websitesApi.getWebsites();
      // 模拟数据
      setWebsites([
        {
          id: '1',
          name: 'Example Website',
          url: 'https://example.com',
          description: '示例网站用于测试',
          status: 'active',
          created_at: '2024-01-15T10:30:00Z',
          last_analyzed: '2024-01-15T14:20:00Z'
        },
        {
          id: '2',
          name: 'Test Site',
          url: 'https://test-site.org',
          status: 'inactive',
          created_at: '2024-01-14T09:15:00Z'
        }
      ]);
    } catch (error) {
      console.error('加载网站列表失败:', error);
    } finally {
      setLoading(false);
    }
  };

  const filteredWebsites = websites.filter(website =>
    website.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    website.url.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const columns = [
    {
      key: 'name',
      title: '网站名称',
      dataIndex: 'name' as keyof Website,
      render: (value: string, record: Website) => (
        <div>
          <div className="font-medium text-gray-900">{value}</div>
          <div className="text-sm text-gray-500">{record.url}</div>
        </div>
      )
    },
    {
      key: 'status',
      title: '状态',
      dataIndex: 'status' as keyof Website,
      render: (value: string) => {
        const statusConfig = {
          active: { color: 'green', text: '活跃' },
          inactive: { color: 'gray', text: '未活跃' },
          error: { color: 'red', text: '错误' }
        };
        const config = statusConfig[value as keyof typeof statusConfig];
        return (
          <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-${config.color}-100 text-${config.color}-800`}>
            {config.text}
          </span>
        );
      }
    },
    {
      key: 'last_analyzed',
      title: '最后分析',
      dataIndex: 'last_analyzed' as keyof Website,
      render: (value: string) => value ? new Date(value).toLocaleString('zh-CN') : '从未分析'
    },
    {
      key: 'actions',
      title: '操作',
      dataIndex: 'id' as keyof Website,
      render: (value: string, record: Website) => (
        <div className="flex items-center space-x-2">
          <button
            className="text-blue-600 hover:text-blue-800"
            title="分析网站"
          >
            <ExternalLink className="h-4 w-4" />
          </button>
          <button
            className="text-gray-600 hover:text-gray-800"
            title="编辑"
          >
            <Edit className="h-4 w-4" />
          </button>
          <button
            className="text-red-600 hover:text-red-800"
            title="删除"
          >
            <Trash2 className="h-4 w-4" />
          </button>
        </div>
      )
    }
  ];

  return (
    <div className="space-y-6">
      {/* 页面标题 */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">网站管理</h1>
          <p className="text-gray-600">管理需要分析的登录目标网站</p>
        </div>
        <Button className="flex items-center space-x-2">
          <Plus className="h-4 w-4" />
          <span>添加网站</span>
        </Button>
      </div>

      {/* 统计卡片 */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-gray-600">总网站数</CardTitle>
            <Globe className="h-4 w-4 text-blue-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-gray-900">{websites.length}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-gray-600">活跃网站</CardTitle>
            <div className="w-4 h-4 bg-green-500 rounded-full"></div>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-gray-900">
              {websites.filter(w => w.status === 'active').length}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-gray-600">待分析</CardTitle>
            <div className="w-4 h-4 bg-gray-500 rounded-full"></div>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-gray-900">
              {websites.filter(w => w.status === 'inactive').length}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* 网站列表 */}
      <Card>
        <CardHeader>
          <CardTitle>网站列表</CardTitle>
        </CardHeader>
        <CardContent>
          {filteredWebsites.length > 0 ? (
            <Table
              columns={columns}
              data={filteredWebsites}
              loading={loading}
              hoverable
              striped
            />
          ) : (
            <EmptyState
              icon={<Globe className="h-12 w-12 text-gray-400" />}
              title="暂无网站"
              description="还没有添加任何网站，点击上方按钮添加第一个网站。"
              action={{
                text: '添加网站',
                onClick: () => console.log('添加网站')
              }}
            />
          )}
        </CardContent>
      </Card>
    </div>
  );
}