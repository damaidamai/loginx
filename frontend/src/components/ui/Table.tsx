/**
 * 表格组件
 * 提供灵活的数据表格展示功能
 */

'use client';

import React, { useState, useMemo } from 'react';
import { ChevronUp, ChevronDown, Search, MoreVertical } from 'lucide-react';
import { cn } from '@/lib/utils';

// 列定义接口
export interface Column<T = any> {
  key: string;
  title: string;
  dataIndex: keyof T;
  width?: string | number;
  sortable?: boolean;
  render?: (value: any, record: T, index: number) => React.ReactNode;
  align?: 'left' | 'center' | 'right';
  className?: string;
}

// 排序配置接口
interface SortConfig {
  key: string;
  direction: 'asc' | 'desc';
}

// 表格属性接口
interface TableProps<T = any> {
  columns: Column<T>[];
  data: T[];
  loading?: boolean;
  empty?: boolean;
  emptyText?: string;
  size?: 'sm' | 'md' | 'lg';
  striped?: boolean;
  bordered?: boolean;
  hoverable?: boolean;
  showHeader?: boolean;
  className?: string;
  onRowClick?: (record: T, index: number) => void;
  onSort?: (config: SortConfig) => void;
  sortConfig?: SortConfig;
  pagination?: {
    current: number;
    pageSize: number;
    total: number;
    onChange: (page: number, pageSize: number) => void;
    showSizeChanger?: boolean;
    showQuickJumper?: boolean;
    showTotal?: (total: number, range: [number, number]) => React.ReactNode;
  };
  rowSelection?: {
    selectedRowKeys: React.Key[];
    onChange: (selectedRowKeys: React.Key[], selectedRows: T[]) => void;
    getCheckboxProps?: (record: T) => { disabled?: boolean };
  };
  expandable?: {
    expandedRowKeys: React.Key[];
    onExpandedRowsChange: (expandedRows: React.Key[]) => void;
    expandedRowRender: (record: T, index: number) => React.ReactNode;
  };
}

// 基础表格组件
export function Table<T extends Record<string, any>>({
  columns,
  data,
  loading = false,
  empty = false,
  emptyText = '暂无数据',
  size = 'md',
  striped = false,
  bordered = false,
  hoverable = true,
  showHeader = true,
  className,
  onRowClick,
  onSort,
  sortConfig,
  pagination,
  rowSelection,
  expandable,
  ...props
}: TableProps<T>) {
  const [expandedRows, setExpandedRows] = useState<React.Key[]>(
    expandable?.expandedRowKeys || []
  );
  const [selectedRows, setSelectedRows] = useState<React.Key[]>(
    rowSelection?.selectedRowKeys || []
  );

  // 处理排序
  const handleSort = (column: Column<T>) => {
    if (!column.sortable || !onSort) return;

    let direction: 'asc' | 'desc' = 'asc';
    if (sortConfig?.key === column.key && sortConfig.direction === 'asc') {
      direction = 'desc';
    }

    onSort({ key: column.key, direction });
  };

  // 排序数据
  const sortedData = useMemo(() => {
    if (!sortConfig) return data;

    return [...data].sort((a, b) => {
      const aValue = a[sortConfig.key];
      const bValue = b[sortConfig.key];

      if (aValue === null || aValue === undefined) return 1;
      if (bValue === null || bValue === undefined) return -1;

      if (typeof aValue === 'number' && typeof bValue === 'number') {
        return sortConfig.direction === 'asc' ? aValue - bValue : bValue - aValue;
      }

      const aStr = String(aValue);
      const bStr = String(bValue);

      return sortConfig.direction === 'asc' 
        ? aStr.localeCompare(bStr)
        : bStr.localeCompare(aStr);
    });
  }, [data, sortConfig]);

  // 处理行选择
  const handleRowSelect = (record: T, checked: boolean) => {
    const key = getRowKey(record);
    const newSelectedRows = checked
      ? [...selectedRows, key]
      : selectedRows.filter(k => k !== key);

    setSelectedRows(newSelectedRows);
    rowSelection?.onChange(newSelectedRows, data.filter(r => getRowKey(r) === key));
  };

  const handleSelectAll = (checked: boolean) => {
    const allKeys = data.map(getRowKey);
    const newSelectedRows = checked ? allKeys : [];
    
    setSelectedRows(newSelectedRows);
    rowSelection?.onChange(newSelectedRows, checked ? data : []);
  };

  // 处理展开行
  const handleExpandRow = (key: React.Key) => {
    const newExpandedRows = expandedRows.includes(key)
      ? expandedRows.filter(k => k !== key)
      : [...expandedRows, key];

    setExpandedRows(newExpandedRows);
    expandable?.onExpandedRowsChange(newExpandedRows);
  };

  // 获取行的唯一键
  const getRowKey = (record: T): React.Key => {
    return record.id || record.key || record._id || Math.random().toString();
  };

  // 样式类名
  const sizeClasses = {
    sm: 'text-xs',
    md: 'text-sm',
    lg: 'text-base'
  };

  const paddingClasses = {
    sm: 'px-2 py-1',
    md: 'px-4 py-2',
    lg: 'px-6 py-3'
  };

  const tableClass = cn(
    'w-full',
    sizeClasses[size],
    bordered && 'border border-gray-200',
    className
  );

  const headerCellClass = cn(
    'font-medium text-gray-900 bg-gray-50',
    paddingClasses[size],
    size === 'sm' ? 'first:pl-3 first:pr-2 last:pr-3 last:pl-2' : 'first:pl-4 first:pr-3 last:pr-4 last:pl-3'
  );

  const cellClass = cn(
    'text-gray-700',
    paddingClasses[size],
    size === 'sm' ? 'first:pl-3 first:pr-2 last:pr-3 last:pl-2' : 'first:pl-4 first:pr-3 last:pr-4 last:pl-3'
  );

  const rowClass = cn(
    striped && 'even:bg-gray-50',
    hoverable && 'hover:bg-gray-50',
    onRowClick && 'cursor-pointer'
  );

  if (loading) {
    return (
      <div className="flex justify-center items-center py-8">
        <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600"></div>
        <span className="ml-2 text-gray-600">加载中...</span>
      </div>
    );
  }

  if (empty || sortedData.length === 0) {
    return (
      <div className="text-center py-8 text-gray-500">
        {emptyText}
      </div>
    );
  }

  // 计算分页数据
  const paginatedData = useMemo(() => {
    if (!pagination) return sortedData;

    const { current, pageSize } = pagination;
    const startIndex = (current - 1) * pageSize;
    return sortedData.slice(startIndex, startIndex + pageSize);
  }, [sortedData, pagination]);

  return (
    <div className="space-y-4">
      {/* 表格 */}
      <div className="overflow-x-auto">
        <table className={tableClass} {...props}>
          {/* 表头 */}
          {showHeader && (
            <thead>
              <tr>
                {/* 选择列 */}
                {rowSelection && (
                  <th className={headerCellClass}>
                    <input
                      type="checkbox"
                      className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                      checked={selectedRows.length === data.length && data.length > 0}
                      onChange={(e) => handleSelectAll(e.target.checked)}
                    />
                  </th>
                )}

                {/* 展开列 */}
                {expandable && (
                  <th className={headerCellClass}></th>
                )}

                {/* 数据列 */}
                {columns.map((column) => (
                  <th
                    key={column.key}
                    className={cn(
                      headerCellClass,
                      column.align === 'center' && 'text-center',
                      column.align === 'right' && 'text-right',
                      column.sortable && onSort && 'cursor-pointer hover:bg-gray-100',
                      column.className
                    )}
                    style={{ width: column.width }}
                    onClick={() => column.sortable && handleSort(column)}
                  >
                    <div className="flex items-center space-x-1">
                      <span>{column.title}</span>
                      {column.sortable && sortConfig?.key === column.key && (
                        sortConfig.direction === 'asc' ? (
                          <ChevronUp className="h-4 w-4" />
                        ) : (
                          <ChevronDown className="h-4 w-4" />
                        )
                      )}
                    </div>
                  </th>
                ))}
              </tr>
            </thead>
          )}

          {/* 表体 */}
          <tbody>
            {paginatedData.map((record, index) => {
              const key = getRowKey(record);
              const isExpanded = expandedRows.includes(key);
              const isSelected = selectedRows.includes(key);
              const isDisabled = rowSelection?.getCheckboxProps?.(record)?.disabled;

              return (
                <React.Fragment key={key}>
                  <tr
                    className={rowClass}
                    onClick={() => onRowClick?.(record, index)}
                  >
                    {/* 选择列 */}
                    {rowSelection && (
                      <td className={cellClass}>
                        <input
                          type="checkbox"
                          className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                          checked={isSelected}
                          disabled={isDisabled}
                          onChange={(e) => {
                            e.stopPropagation();
                            handleRowSelect(record, e.target.checked);
                          }}
                        />
                      </td>
                    )}

                    {/* 展开列 */}
                    {expandable && (
                      <td className={cellClass}>
                        <button
                          className="text-gray-400 hover:text-gray-600"
                          onClick={(e) => {
                            e.stopPropagation();
                            handleExpandRow(key);
                          }}
                        >
                          <ChevronDown
                            className={cn(
                              'h-4 w-4 transform transition-transform',
                              isExpanded && 'rotate-180'
                            )}
                          />
                        </button>
                      </td>
                    )}

                    {/* 数据列 */}
                    {columns.map((column) => {
                      const value = record[column.dataIndex];
                      const content = column.render 
                        ? column.render(value, record, index)
                        : value;

                      return (
                        <td
                          key={column.key}
                          className={cn(
                            cellClass,
                            column.align === 'center' && 'text-center',
                            column.align === 'right' && 'text-right',
                            column.className
                          )}
                          style={{ width: column.width }}
                        >
                          {content}
                        </td>
                      );
                    })}
                  </tr>

                  {/* 展开内容 */}
                  {expandable && isExpanded && (
                    <tr>
                      <td 
                        colSpan={
                          columns.length + 
                          (rowSelection ? 1 : 0) + 
                          (expandable ? 1 : 0)
                        }
                        className={cn(cellClass, 'bg-gray-50')}
                      >
                        {expandable.expandedRowRender(record, index)}
                      </td>
                    </tr>
                  )}
                </React.Fragment>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* 分页 */}
      {pagination && (
        <div className="flex items-center justify-between">
          <div className="text-sm text-gray-700">
            {pagination.showTotal ? (
              pagination.showTotal(
                pagination.total,
                [
                  (pagination.current - 1) * pagination.pageSize + 1,
                  Math.min(pagination.current * pagination.pageSize, pagination.total)
                ]
              )
            ) : (
              <span>
                显示 {((pagination.current - 1) * pagination.pageSize) + 1} 到{' '}
                {Math.min(pagination.current * pagination.pageSize, pagination.total)} 条，
                共 {pagination.total} 条记录
              </span>
            )}
          </div>

          <div className="flex items-center space-x-2">
            {/* 每页条数选择 */}
            {pagination.showSizeChanger && (
              <select
                className="border border-gray-300 rounded-md px-3 py-1 text-sm"
                value={pagination.pageSize}
                onChange={(e) => {
                  pagination.onChange(1, Number(e.target.value));
                }}
              >
                <option value={10}>10 条/页</option>
                <option value={20}>20 条/页</option>
                <option value={50}>50 条/页</option>
                <option value={100}>100 条/页</option>
              </select>
            )}

            {/* 分页按钮 */}
            <div className="flex items-center space-x-1">
              <button
                className="px-3 py-1 border border-gray-300 rounded-md text-sm disabled:opacity-50"
                disabled={pagination.current <= 1}
                onClick={() => pagination.onChange(pagination.current - 1, pagination.pageSize)}
              >
                上一页
              </button>

              {pagination.showQuickJumper ? (
                <span className="flex items-center space-x-1 text-sm">
                  <span>第</span>
                  <input
                    type="number"
                    className="w-16 px-2 py-1 border border-gray-300 rounded-md text-center"
                    value={pagination.current}
                    min={1}
                    max={Math.ceil(pagination.total / pagination.pageSize)}
                    onChange={(e) => {
                      const page = Number(e.target.value);
                      if (page >= 1 && page <= Math.ceil(pagination.total / pagination.pageSize)) {
                        pagination.onChange(page, pagination.pageSize);
                      }
                    }}
                  />
                  <span>页</span>
                </span>
              ) : (
                <span className="text-sm">
                  {pagination.current} / {Math.ceil(pagination.total / pagination.pageSize)}
                </span>
              )}

              <button
                className="px-3 py-1 border border-gray-300 rounded-md text-sm disabled:opacity-50"
                disabled={pagination.current >= Math.ceil(pagination.total / pagination.pageSize)}
                onClick={() => pagination.onChange(pagination.current + 1, pagination.pageSize)}
              >
                下一页
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// 搜索表格组件
interface SearchableTableProps<T = any> extends TableProps<T> {
  searchPlaceholder?: string;
  onSearch: (query: string) => void;
  searchQuery?: string;
}

export function SearchableTable<T extends Record<string, any>>({
  searchPlaceholder = '搜索...',
  onSearch,
  searchQuery = '',
  ...tableProps
}: SearchableTableProps<T>) {
  const [localQuery, setLocalQuery] = useState(searchQuery);

  const handleSearch = (query: string) => {
    setLocalQuery(query);
    onSearch(query);
  };

  return (
    <div className="space-y-4">
      {/* 搜索栏 */}
      <div className="relative">
        <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
        <input
          type="text"
          className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          placeholder={searchPlaceholder}
          value={localQuery}
          onChange={(e) => handleSearch(e.target.value)}
        />
      </div>

      {/* 表格 */}
      <Table {...tableProps} />
    </div>
  );
}

export default Table;