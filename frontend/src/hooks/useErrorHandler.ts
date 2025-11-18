'use client';

import { useCallback } from 'react';
import { useNotifications } from './NotificationProvider';
import { ApiError, ErrorType } from '../lib/api';

export interface ErrorHandlerOptions {
  showToast?: boolean;
  logToConsole?: boolean;
  reportToService?: boolean;
  fallbackMessage?: string;
}

const defaultOptions: ErrorHandlerOptions = {
  showToast: true,
  logToConsole: true,
  reportToService: process.env.NODE_ENV === 'production',
  fallbackMessage: '操作失败，请稍后重试'
};

export const useErrorHandler = () => {
  const { showError, showWarning, showInfo } = useNotifications();

  const handleError = useCallback((
    error: Error | ApiError | string,
    options: ErrorHandlerOptions = {}
  ) => {
    const opts = { ...defaultOptions, ...options };

    // 统一错误对象
    let errorObj: Error;
    if (typeof error === 'string') {
      errorObj = new Error(error);
    } else {
      errorObj = error;
    }

    // 控制台日志
    if (opts.logToConsole) {
      console.error('Error handled by useErrorHandler:', errorObj);
    }

    // 显示Toast通知
    if (opts.showToast) {
      if (errorObj instanceof ApiError) {
        // 根据API错误类型显示不同的通知
        switch (errorObj.type) {
          case ErrorType.NETWORK_ERROR:
            showError(errorObj, '网络错误');
            break;
          case ErrorType.TIMEOUT_ERROR:
            showError(errorObj, '请求超时');
            break;
          case ErrorType.VALIDATION_ERROR:
            showWarning(errorObj.message, '输入验证失败');
            break;
          case ErrorType.AUTHENTICATION_ERROR:
            showError(errorObj, '认证失败');
            break;
          case ErrorType.AUTHORIZATION_ERROR:
            showError(errorObj, '权限不足');
            break;
          case ErrorType.SERVER_ERROR:
            showError(errorObj, '服务器错误');
            break;
          default:
            showError(errorObj);
        }
      } else {
        showError(errorObj);
      }
    }

    // 错误报告
    if (opts.reportToService) {
      reportError(errorObj);
    }

    return errorObj;
  }, [showError, showWarning]);

  const reportError = useCallback((error: Error) => {
    try {
      // 发送错误到报告服务
      fetch('/api/errors', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          name: error.name,
          message: error.message,
          stack: error.stack,
          timestamp: new Date().toISOString(),
          userAgent: navigator.userAgent,
          url: window.location.href,
          userId: 'anonymous' // 可以从认证上下文获取
        })
      }).catch(reportError => {
        console.warn('Failed to report error:', reportError);
      });
    } catch (reportError) {
      console.warn('Error reporting failed:', reportError);
    }
  }, []);

  const handleAsyncError = useCallback(async <T>(
    asyncFn: () => Promise<T>,
    options: ErrorHandlerOptions = {}
  ): Promise<T | null> => {
    try {
      return await asyncFn();
    } catch (error) {
      handleError(error as Error, options);
      return null;
    }
  }, [handleError]);

  const createErrorHandler = useCallback((
    customOptions: ErrorHandlerOptions = {}
  ) => {
    return (error: Error | ApiError | string) => {
      handleError(error, { ...defaultOptions, ...customOptions });
    };
  }, [handleError]);

  // 便捷的错误处理函数
  const handleNetworkError = useCallback((error: any) => {
    handleError(new Error('网络连接失败，请检查网络设置'), {
      fallbackMessage: '网络错误，请稍后重试'
    });
  }, [handleError]);

  const handleValidationError = useCallback((message: string, details?: any) => {
    const error = new ApiError(message, ErrorType.VALIDATION_ERROR, 'VALIDATION_ERROR', 400, details);
    handleError(error, {
      showToast: true,
      fallbackMessage: '输入数据有误'
    });
  }, [handleError]);

  const handleAuthError = useCallback(() => {
    const error = new ApiError('登录已过期，请重新登录', ErrorType.AUTHENTICATION_ERROR, 'AUTH_REQUIRED', 401);
    handleError(error, {
      showToast: true,
      fallbackMessage: '请重新登录'
    });
    
    // 可以在这里触发登录流程
    // 例如: router.push('/login');
  }, [handleError]);

  const handleServerError = useCallback((error: any) => {
    if (error instanceof ApiError && error.type === ErrorType.SERVER_ERROR) {
      handleError(error, {
        fallbackMessage: '服务器暂时不可用，请稍后重试'
      });
    } else {
      handleError(new Error('服务器处理请求时发生错误'), {
        fallbackMessage: '服务器错误，请稍后重试'
      });
    }
  }, [handleError]);

  return {
    handleError,
    handleAsyncError,
    createErrorHandler,
    handleNetworkError,
    handleValidationError,
    handleAuthError,
    handleServerError,
    reportError
  };
};

export default useErrorHandler;