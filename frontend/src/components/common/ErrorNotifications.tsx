/**
 * 错误通知组件
 * 显示应用程序中的错误通知
 */

'use client';

import React, { useEffect, useState } from 'react';
import { X, AlertTriangle, AlertCircle, Info, Bug } from 'lucide-react';
import { ErrorInfo, ErrorType, ErrorSeverity, globalErrorHandler } from './ErrorBoundary';

interface ErrorNotificationProps {
  error: ErrorInfo;
  onClose: (errorId: string) => void;
  autoClose?: boolean;
  duration?: number;
}

const ErrorNotification: React.FC<ErrorNotificationProps> = ({
  error,
  onClose,
  autoClose = true,
  duration = 5000
}) => {
  const [isVisible, setIsVisible] = useState(true);
  const [progress, setProgress] = useState(100);

  useEffect(() => {
    if (autoClose && duration > 0) {
      const startTime = Date.now();
      const interval = setInterval(() => {
        const elapsed = Date.now() - startTime;
        const remaining = Math.max(0, 100 - (elapsed / duration) * 100);
        setProgress(remaining);

        if (remaining === 0) {
          handleClose();
          clearInterval(interval);
        }
      }, 50);

      return () => clearInterval(interval);
    }
  }, [autoClose, duration]);

  const handleClose = () => {
    setIsVisible(false);
    setTimeout(() => {
      onClose(error.id);
    }, 200); // 等待退出动画完成
  };

  const getIcon = () => {
    switch (error.severity) {
      case ErrorSeverity.CRITICAL:
        return <AlertTriangle className="h-5 w-5 text-red-500" />;
      case ErrorSeverity.HIGH:
        return <AlertCircle className="h-5 w-5 text-red-500" />;
      case ErrorSeverity.MEDIUM:
        return <AlertTriangle className="h-5 w-5 text-yellow-500" />;
      case ErrorSeverity.LOW:
        return <Info className="h-5 w-5 text-blue-500" />;
      default:
        return <Bug className="h-5 w-5 text-gray-500" />;
    }
  };

  const getStyles = () => {
    switch (error.severity) {
      case ErrorSeverity.CRITICAL:
        return 'border-red-200 bg-red-50';
      case ErrorSeverity.HIGH:
        return 'border-red-200 bg-red-50';
      case ErrorSeverity.MEDIUM:
        return 'border-yellow-200 bg-yellow-50';
      case ErrorSeverity.LOW:
        return 'border-blue-200 bg-blue-50';
      default:
        return 'border-gray-200 bg-gray-50';
    }
  };

  const formatTimestamp = (date: Date) => {
    return date.toLocaleTimeString('zh-CN', {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit'
    });
  };

  return (
    <div
      className={`
        relative max-w-md w-full mx-4 mb-4 p-4 border rounded-lg shadow-sm
        transform transition-all duration-200 ease-in-out
        ${getStyles()}
        ${isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 -translate-y-2'}
      `}
    >
      {/* 关闭按钮 */}
      <button
        onClick={handleClose}
        className="absolute top-2 right-2 text-gray-400 hover:text-gray-600 transition-colors"
        aria-label="关闭错误通知"
      >
        <X className="h-4 w-4" />
      </button>

      {/* 错误内容 */}
      <div className="flex items-start space-x-3">
        {getIcon()}
        
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between mb-1">
            <h4 className="text-sm font-medium text-gray-900 truncate">
              {error.type.replace(/_/g, ' ').toUpperCase()}
            </h4>
            <span className="text-xs text-gray-500">
              {formatTimestamp(error.timestamp)}
            </span>
          </div>
          
          <p className="text-sm text-gray-700 break-words">
            {error.message}
          </p>

          {/* 错误详情 */}
          {error.details && typeof error.details === 'object' && (
            <details className="mt-2">
              <summary className="text-xs text-gray-500 cursor-pointer hover:text-gray-700">
                查看详情
              </summary>
              <pre className="mt-1 text-xs text-gray-600 bg-gray-100 p-2 rounded overflow-auto max-h-32">
                {JSON.stringify(error.details, null, 2)}
              </pre>
            </details>
          )}

          {/* 自动关闭进度条 */}
          {autoClose && duration > 0 && (
            <div className="mt-2 h-1 bg-gray-200 rounded-full overflow-hidden">
              <div
                className="h-full bg-gray-400 transition-all duration-100 ease-linear"
                style={{ width: `${progress}%` }}
              />
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

// 错误通知容器组件
export const ErrorNotifications: React.FC = () => {
  const [errors, setErrors] = useState<ErrorInfo[]>([]);

  useEffect(() => {
    // 订阅错误处理器
    const unsubscribe = globalErrorHandler.subscribe((newErrors) => {
      setErrors(newErrors);
    });

    // 获取初始错误列表
    setErrors(globalErrorHandler.getErrors());

    return unsubscribe;
  }, []);

  const handleClose = (errorId: string) => {
    globalErrorHandler.removeError(errorId);
  };

  const handleClearAll = () => {
    globalErrorHandler.clearErrors();
  };

  if (errors.length === 0) {
    return null;
  }

  return (
    <div className="fixed top-4 right-4 z-50 space-y-2 max-h-screen overflow-y-auto">
      {/* 清除所有按钮 */}
      {errors.length > 1 && (
        <div className="flex justify-end">
          <button
            onClick={handleClearAll}
            className="text-xs text-gray-500 hover:text-gray-700 bg-white px-3 py-1 rounded border shadow-sm"
          >
            清除所有 ({errors.length})
          </button>
        </div>
      )}
      
      {/* 错误通知列表 */}
      {errors.map((error) => (
        <ErrorNotification
          key={error.id}
          error={error}
          onClose={handleClose}
          autoClose={error.severity !== ErrorSeverity.CRITICAL}
          duration={error.severity === ErrorSeverity.CRITICAL ? 0 : 5000}
        />
      ))}
    </div>
  );
};

// 错误统计组件
export const ErrorStats: React.FC = () => {
  const [errors, setErrors] = useState<ErrorInfo[]>([]);

  useEffect(() => {
    const unsubscribe = globalErrorHandler.subscribe(setErrors);
    setErrors(globalErrorHandler.getErrors());
    return unsubscribe;
  }, []);

  const getErrorCount = (severity: ErrorSeverity) => {
    return errors.filter(error => error.severity === severity).length;
  };

  const hasErrors = errors.length > 0;

  return (
    <div className="fixed bottom-4 right-4 z-50">
      {hasErrors && (
        <div className="bg-white border border-gray-200 rounded-lg shadow-lg p-3 min-w-48">
          <div className="text-xs font-medium text-gray-700 mb-2">
            错误统计 ({errors.length})
          </div>
          <div className="space-y-1">
            <div className="flex justify-between text-xs">
              <span className="text-red-600">严重</span>
              <span className="font-medium">{getErrorCount(ErrorSeverity.CRITICAL)}</span>
            </div>
            <div className="flex justify-between text-xs">
              <span className="text-red-500">高级</span>
              <span className="font-medium">{getErrorCount(ErrorSeverity.HIGH)}</span>
            </div>
            <div className="flex justify-between text-xs">
              <span className="text-yellow-600">中级</span>
              <span className="font-medium">{getErrorCount(ErrorSeverity.MEDIUM)}</span>
            </div>
            <div className="flex justify-between text-xs">
              <span className="text-blue-600">低级</span>
              <span className="font-medium">{getErrorCount(ErrorSeverity.LOW)}</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ErrorNotifications;