/**
 * 加载状态组件
 * 提供各种加载状态的UI展示
 */

'use client';

import React from 'react';
import { Loader2, RefreshCw, AlertCircle } from 'lucide-react';
import { cn } from '@/lib/utils';

// 基础Loading组件
interface LoadingProps extends React.HTMLAttributes<HTMLDivElement> {
  size?: 'sm' | 'md' | 'lg';
  variant?: 'spinner' | 'dots' | 'pulse';
  text?: string;
}

export const Loading: React.FC<LoadingProps> = ({
  size = 'md',
  variant = 'spinner',
  text,
  className,
  ...props
}) => {
  const sizeClasses = {
    sm: 'h-4 w-4',
    md: 'h-6 w-6',
    lg: 'h-8 w-8'
  };

  const containerClasses = {
    sm: 'gap-2',
    md: 'gap-3',
    lg: 'gap-4'
  };

  if (variant === 'spinner') {
    return (
      <div
        className={cn(
          'flex items-center justify-center',
          containerClasses[size],
          className
        )}
        {...props}
      >
        <Loader2 className={cn('animate-spin', sizeClasses[size])} />
        {text && <span className="text-sm text-gray-600">{text}</span>}
      </div>
    );
  }

  if (variant === 'dots') {
    return (
      <div
        className={cn(
          'flex items-center justify-center',
          containerClasses[size],
          className
        )}
        {...props}
      >
        <div className="flex space-x-1">
          <div
            className={cn(
              'bg-blue-600 rounded-full animate-bounce',
              size === 'sm' ? 'h-1 w-1' : size === 'md' ? 'h-2 w-2' : 'h-3 w-3'
            )}
            style={{ animationDelay: '0ms' }}
          />
          <div
            className={cn(
              'bg-blue-600 rounded-full animate-bounce',
              size === 'sm' ? 'h-1 w-1' : size === 'md' ? 'h-2 w-2' : 'h-3 w-3'
            )}
            style={{ animationDelay: '150ms' }}
          />
          <div
            className={cn(
              'bg-blue-600 rounded-full animate-bounce',
              size === 'sm' ? 'h-1 w-1' : size === 'md' ? 'h-2 w-2' : 'h-3 w-3'
            )}
            style={{ animationDelay: '300ms' }}
          />
        </div>
        {text && <span className="text-sm text-gray-600">{text}</span>}
      </div>
    );
  }

  if (variant === 'pulse') {
    return (
      <div
        className={cn(
          'flex items-center justify-center',
          containerClasses[size],
          className
        )}
        {...props}
      >
        <div
          className={cn(
            'bg-gray-300 rounded-full animate-pulse',
            sizeClasses[size]
          )}
        />
        {text && <span className="text-sm text-gray-600">{text}</span>}
      </div>
    );
  }

  return null;
};

// 全屏加载组件
interface FullScreenLoadingProps {
  text?: string;
  subtext?: string;
}

export const FullScreenLoading: React.FC<FullScreenLoadingProps> = ({
  text = '加载中...',
  subtext
}) => {
  return (
    <div className="fixed inset-0 bg-white bg-opacity-90 flex items-center justify-center z-50">
      <div className="text-center">
        <Loader2 className="h-12 w-12 animate-spin text-blue-600 mx-auto mb-4" />
        <h3 className="text-lg font-medium text-gray-900 mb-2">{text}</h3>
        {subtext && <p className="text-sm text-gray-600">{subtext}</p>}
      </div>
    </div>
  );
};

// 页面骨架屏组件
export const PageSkeleton: React.FC = () => {
  return (
    <div className="space-y-6 animate-pulse">
      {/* 头部骨架 */}
      <div className="flex items-center justify-between">
        <div className="space-y-2">
          <div className="h-8 bg-gray-300 rounded w-48" />
          <div className="h-4 bg-gray-300 rounded w-64" />
        </div>
        <div className="h-10 bg-gray-300 rounded w-32" />
      </div>

      {/* 内容骨架 */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {Array.from({ length: 6 }).map((_, i) => (
          <div key={i} className="bg-white p-6 border rounded-lg">
            <div className="h-6 bg-gray-300 rounded w-24 mb-4" />
            <div className="space-y-2">
              <div className="h-4 bg-gray-300 rounded w-full" />
              <div className="h-4 bg-gray-300 rounded w-3/4" />
              <div className="h-4 bg-gray-300 rounded w-1/2" />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

// 表格行骨架屏
interface TableRowSkeletonProps {
  rows?: number;
  columns?: number;
}

export const TableRowSkeleton: React.FC<TableRowSkeletonProps> = ({
  rows = 5,
  columns = 4
}) => {
  return (
    <>
      {Array.from({ length: rows }).map((_, rowIndex) => (
        <tr key={rowIndex} className="animate-pulse">
          {Array.from({ length: columns }).map((_, colIndex) => (
            <td key={colIndex} className="px-6 py-4 whitespace-nowrap">
              <div
                className={cn(
                  'h-4 bg-gray-300 rounded',
                  colIndex === 0 ? 'w-24' : colIndex === columns - 1 ? 'w-16' : 'w-32'
                )}
              />
            </td>
          ))}
        </tr>
      ))}
    </>
  );
};

// 刷新按钮组件
interface RefreshButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  refreshing: boolean;
  text?: string;
}

export const RefreshButton: React.FC<RefreshButtonProps> = ({
  refreshing,
  text = '刷新',
  children,
  disabled,
  ...props
}) => {
  return (
    <button
      {...props}
      disabled={refreshing || disabled}
      className={cn(
        'inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm leading-4 font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed',
        props.className
      )}
    >
      <RefreshCw
        className={cn(
          'h-4 w-4 mr-2',
          refreshing && 'animate-spin'
        )}
      />
      {refreshing ? '刷新中...' : text}
      {children}
    </button>
  );
};

// 空状态组件
interface EmptyStateProps {
  icon?: React.ReactNode;
  title: string;
  description?: string;
  action?: {
    text: string;
    onClick: () => void;
  };
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  icon,
  title,
  description,
  action
}) => {
  return (
    <div className="text-center py-12">
      {icon || (
        <div className="mx-auto h-12 w-12 text-gray-400">
          <AlertCircle className="h-full w-full" />
        </div>
      )}
      <h3 className="mt-2 text-sm font-medium text-gray-900">{title}</h3>
      {description && (
        <p className="mt-1 text-sm text-gray-500">{description}</p>
      )}
      {action && (
        <div className="mt-6">
          <button
            type="button"
            className="inline-flex items-center px-4 py-2 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
            onClick={action.onClick}
          >
            {action.text}
          </button>
        </div>
      )}
    </div>
  );
};

// 错误状态组件
interface ErrorStateProps {
  title?: string;
  description?: string;
  error?: Error | string;
  retry?: {
    text: string;
    onClick: () => void;
  };
}

export const ErrorState: React.FC<ErrorStateProps> = ({
  title = '出现错误',
  description,
  error,
  retry
}) => {
  const errorMessage = error instanceof Error ? error.message : error;

  return (
    <div className="text-center py-12">
      <div className="mx-auto h-12 w-12 text-red-400">
        <AlertCircle className="h-full w-full" />
      </div>
      <h3 className="mt-2 text-sm font-medium text-gray-900">{title}</h3>
      {description && (
        <p className="mt-1 text-sm text-gray-500">{description}</p>
      )}
      {errorMessage && (
        <div className="mt-2 text-sm text-red-600 bg-red-50 p-3 rounded-md max-w-md mx-auto">
          {errorMessage}
        </div>
      )}
      {retry && (
        <div className="mt-6">
          <button
            type="button"
            className="inline-flex items-center px-4 py-2 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-red-600 hover:bg-red-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-red-500"
            onClick={retry.onClick}
          >
            {retry.text}
          </button>
        </div>
      )}
    </div>
  );
};

export default Loading;