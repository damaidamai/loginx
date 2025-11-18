/**
 * 错误边界组件
 * 捕获和处理React组件树中的错误
 */

'use client';

import React from 'react';
import { AlertTriangle, RefreshCw, Home, Bug } from 'lucide-react';

interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
  errorInfo: React.ErrorInfo | null;
  retryCount: number;
}

interface ErrorBoundaryProps {
  children: React.ReactNode;
  fallback?: React.ComponentType<{ error: Error; errorInfo: React.ErrorInfo; onRetry: () => void; onGoHome: () => void }>;
  onError?: (error: Error, errorInfo: React.ErrorInfo) => void;
  maxRetries?: number;
  showErrorDetails?: boolean;
}

class ErrorBoundary extends React.Component<ErrorBoundaryProps, ErrorBoundaryState> {
  private retryTimeouts: NodeJS.Timeout[] = [];

  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = {
      hasError: false,
      error: null,
      errorInfo: null,
      retryCount: 0
    };
  }

  static getDerivedStateFromError(error: Error): Partial<ErrorBoundaryState> {
    return {
      hasError: true,
      error
    };
  }

  componentDidCatch(error: Error, errorInfo: React.ErrorInfo) {
    this.setState({
      error,
      errorInfo
    });

    // 调用错误回调
    if (this.props.onError) {
      this.props.onError(error, errorInfo);
    }

    // 记录错误到控制台
    console.error('ErrorBoundary caught an error:', error, errorInfo);

    // 在开发环境下显示详细错误
    if (process.env.NODE_ENV === 'development') {
      console.group('Error Boundary Details');
      console.error('Error:', error);
      console.error('Component Stack:', errorInfo.componentStack);
      console.groupEnd();
    }
  }

  componentWillUnmount() {
    // 清理重试定时器
    this.retryTimeouts.forEach(timeout => clearTimeout(timeout));
  }

  handleRetry = () => {
    const { maxRetries = 3 } = this.props;
    const { retryCount } = this.state;

    if (retryCount < maxRetries) {
      this.setState(prevState => ({
        hasError: false,
        error: null,
        errorInfo: null,
        retryCount: prevState.retryCount + 1
      }));

      // 延迟重试，避免立即重复错误
      const timeout = setTimeout(() => {
        this.forceUpdate();
      }, 1000);

      this.retryTimeouts.push(timeout);
    }
  };

  handleGoHome = () => {
    // 重定向到首页
    window.location.href = '/';
  };

  render() {
    const { hasError, error, errorInfo, retryCount } = this.state;
    const { children, fallback: Fallback, showErrorDetails = process.env.NODE_ENV === 'development' } = this.props;

    if (hasError && error) {
      // 如果提供了自定义fallback组件，使用它
      if (Fallback) {
        return (
          <Fallback 
            error={error} 
            errorInfo={errorInfo!} 
            onRetry={this.handleRetry}
            onGoHome={this.handleGoHome}
          />
        );
      }

      // 默认错误UI
      return (
        <div className="min-h-screen bg-gray-50 flex items-center justify-center px-4">
          <div className="max-w-md w-full bg-white rounded-lg shadow-lg p-6 text-center">
            <div className="flex justify-center mb-4">
              <AlertTriangle className="h-12 w-12 text-red-500" />
            </div>
            
            <h1 className="text-xl font-semibold text-gray-900 mb-2">
              应用程序遇到错误
            </h1>
            
            <p className="text-gray-600 mb-6">
              很抱歉，应用程序遇到了意外错误。请尝试刷新页面或返回首页。
            </p>

            {retryCount > 0 && (
              <div className="mb-4 p-3 bg-yellow-50 border border-yellow-200 rounded-md">
                <p className="text-sm text-yellow-800">
                  已重试 {retryCount} 次
                </p>
              </div>
            )}

            <div className="flex flex-col sm:flex-row gap-3 justify-center">
              <button
                onClick={this.handleRetry}
                disabled={retryCount >= (this.props.maxRetries || 3)}
                className="flex items-center justify-center px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                <RefreshCw className="h-4 w-4 mr-2" />
                重试
              </button>
              
              <button
                onClick={this.handleGoHome}
                className="flex items-center justify-center px-4 py-2 bg-gray-600 text-white rounded-md hover:bg-gray-700 transition-colors"
              >
                <Home className="h-4 w-4 mr-2" />
                返回首页
              </button>
            </div>

            {showErrorDetails && errorInfo && (
              <details className="mt-6 text-left">
                <summary className="flex items-center justify-center cursor-pointer text-sm text-gray-500 hover:text-gray-700 mb-2">
                  <Bug className="h-4 w-4 mr-1" />
                  错误详情 (开发模式)
                </summary>
                <div className="mt-2 p-3 bg-gray-100 rounded text-xs font-mono text-gray-800 max-h-40 overflow-auto">
                  <div className="mb-2">
                    <strong>错误消息:</strong>
                    <div className="text-red-600">{error.message}</div>
                  </div>
                  
                  <div className="mb-2">
                    <strong>错误堆栈:</strong>
                    <pre className="whitespace-pre-wrap text-red-600">{error.stack}</pre>
                  </div>
                  
                  <div>
                    <strong>组件堆栈:</strong>
                    <pre className="whitespace-pre-wrap text-blue-600">{errorInfo.componentStack}</pre>
                  </div>
                </div>
              </details>
            )}
          </div>
        </div>
      );
    }

    return children;
  }
}

// 错误类型枚举
export enum ErrorType {
  NETWORK_ERROR = 'NETWORK_ERROR',
  VALIDATION_ERROR = 'VALIDATION_ERROR',
  AUTHENTICATION_ERROR = 'AUTHENTICATION_ERROR',
  AUTHORIZATION_ERROR = 'AUTHORIZATION_ERROR',
  SERVER_ERROR = 'SERVER_ERROR',
  UNKNOWN_ERROR = 'UNKNOWN_ERROR'
}

// 错误严重程度枚举
export enum ErrorSeverity {
  LOW = 'low',
  MEDIUM = 'medium',
  HIGH = 'high',
  CRITICAL = 'critical'
}

// 错误信息接口
export interface ErrorInfo {
  id: string;
  type: ErrorType;
  severity: ErrorSeverity;
  message: string;
  details?: any;
  timestamp: Date;
  userId?: string;
  sessionId?: string;
  url?: string;
  userAgent?: string;
  stack?: string;
}

// 错误处理器类
export class ErrorHandler {
  private static instance: ErrorHandler;
  private errors: ErrorInfo[] = [];
  private listeners: Set<(errors: ErrorInfo[]) => void> = new Set();
  private maxErrors = 100;

  static getInstance(): ErrorHandler {
    if (!ErrorHandler.instance) {
      ErrorHandler.instance = new ErrorHandler();
    }
    return ErrorHandler.instance;
  }

  private generateErrorId(): string {
    return `error_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  private getErrorSeverity(type: ErrorType): ErrorSeverity {
    switch (type) {
      case ErrorType.AUTHENTICATION_ERROR:
      case ErrorType.AUTHORIZATION_ERROR:
        return ErrorSeverity.HIGH;
      case ErrorType.SERVER_ERROR:
        return ErrorSeverity.CRITICAL;
      case ErrorType.VALIDATION_ERROR:
        return ErrorSeverity.MEDIUM;
      case ErrorType.NETWORK_ERROR:
      case ErrorType.UNKNOWN_ERROR:
      default:
        return ErrorSeverity.MEDIUM;
    }
  }

  addError(error: Error | string, type: ErrorType = ErrorType.UNKNOWN_ERROR, details?: any): string {
    const errorId = this.generateErrorId();
    const message = typeof error === 'string' ? error : error.message;
    
    const errorInfo: ErrorInfo = {
      id: errorId,
      type,
      severity: this.getErrorSeverity(type),
      message,
      details,
      timestamp: new Date(),
      url: typeof window !== 'undefined' ? window.location.href : undefined,
      userAgent: typeof navigator !== 'undefined' ? navigator.userAgent : undefined,
      stack: error instanceof Error ? error.stack : undefined
    };

    // 添加到错误列表
    this.errors.unshift(errorInfo);
    
    // 限制错误数量
    if (this.errors.length > this.maxErrors) {
      this.errors = this.errors.slice(0, this.maxErrors);
    }

    // 通知监听器
    this.notifyListeners();

    // 记录到控制台
    console.error('ErrorHandler captured error:', errorInfo);

    // 在严重错误时上报（这里可以集成错误监控服务）
    if (errorInfo.severity === ErrorSeverity.CRITICAL) {
      this.reportError(errorInfo);
    }

    return errorId;
  }

  private notifyListeners(): void {
    this.listeners.forEach(listener => listener([...this.errors]));
  }

  private async reportError(errorInfo: ErrorInfo): Promise<void> {
    // 这里可以实现错误上报逻辑
    // 例如发送到Sentry、LogRocket等错误监控服务
    try {
      console.group('Critical Error Report');
      console.error('Error:', errorInfo);
      console.groupEnd();

      // 示例：发送到错误监控服务
      // await fetch('/api/errors', {
      //   method: 'POST',
      //   headers: { 'Content-Type': 'application/json' },
      //   body: JSON.stringify(errorInfo)
      // });
    } catch (reportError) {
      console.error('Failed to report error:', reportError);
    }
  }

  getErrors(): ErrorInfo[] {
    return [...this.errors];
  }

  clearErrors(): void {
    this.errors = [];
    this.notifyListeners();
  }

  removeError(errorId: string): boolean {
    const initialLength = this.errors.length;
    this.errors = this.errors.filter(error => error.id !== errorId);
    
    if (this.errors.length < initialLength) {
      this.notifyListeners();
      return true;
    }
    
    return false;
  }

  subscribe(listener: (errors: ErrorInfo[]) => void): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  // 便捷方法
  handleNetworkError(error: Error): string {
    return this.addError(error, ErrorType.NETWORK_ERROR);
  }

  handleValidationError(message: string, details?: any): string {
    return this.addError(message, ErrorType.VALIDATION_ERROR, details);
  }

  handleAuthError(message: string): string {
    return this.addError(message, ErrorType.AUTHENTICATION_ERROR);
  }

  handleServerError(error: Error): string {
    return this.addError(error, ErrorType.SERVER_ERROR);
  }
}

// React Hook for error handling
export function useErrorHandler() {
  const errorHandler = ErrorHandler.getInstance();
  
  const handleError = React.useCallback((error: Error | string, type?: ErrorType, details?: any) => {
    return errorHandler.addError(error, type, details);
  }, []);

  const clearErrors = React.useCallback(() => {
    errorHandler.clearErrors();
  }, []);

  return {
    handleError,
    clearErrors,
    errors: errorHandler.getErrors()
  };
}

// 全局错误处理器实例
export const globalErrorHandler = ErrorHandler.getInstance();

// 全局未捕获错误处理
if (typeof window !== 'undefined') {
  // 未捕获的JavaScript错误
  window.addEventListener('error', (event) => {
    globalErrorHandler.addError(
      event.error || new Error(event.message),
      ErrorType.UNKNOWN_ERROR,
      {
        filename: event.filename,
        lineno: event.lineno,
        colno: event.colno
      }
    );
  });

  // 未捕获的Promise rejection
  window.addEventListener('unhandledrejection', (event) => {
    globalErrorHandler.addError(
      event.reason instanceof Error ? event.reason : new Error(String(event.reason)),
      ErrorType.UNKNOWN_ERROR,
      { promise: event.promise }
    );
  });
}

export default ErrorBoundary;