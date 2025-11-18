/**
 * API客户端服务模块
 * 提供与后端API的统一接口，包含请求拦截、响应处理、错误处理等功能
 */

import { z } from 'zod';

// API基础配置
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
const API_TIMEOUT = 30000; // 30秒超时

// API响应类型定义
export interface ApiResponse<T = any> {
  success: boolean;
  data?: T;
  error?: {
    code: string;
    message: string;
    details?: any;
    timestamp: string;
  };
  meta?: {
    pagination?: {
      skip: number;
      limit: number;
      total: number;
    };
    request_id: string;
    timestamp: string;
  };
}

// 错误类型枚举
export enum ErrorType {
  NETWORK_ERROR = 'NETWORK_ERROR',
  TIMEOUT_ERROR = 'TIMEOUT_ERROR',
  VALIDATION_ERROR = 'VALIDATION_ERROR',
  AUTHENTICATION_ERROR = 'AUTHENTICATION_ERROR',
  AUTHORIZATION_ERROR = 'AUTHORIZATION_ERROR',
  SERVER_ERROR = 'SERVER_ERROR',
  UNKNOWN_ERROR = 'UNKNOWN_ERROR'
}

// API错误类
export class ApiError extends Error {
  public readonly type: ErrorType;
  public readonly code: string;
  public readonly status?: number;
  public readonly details?: any;
  public readonly timestamp: string;

  constructor(
    message: string,
    type: ErrorType = ErrorType.UNKNOWN_ERROR,
    code: string = 'UNKNOWN',
    status?: number,
    details?: any,
    timestamp?: string
  ) {
    super(message);
    this.name = 'ApiError';
    this.type = type;
    this.code = code;
    this.status = status;
    this.details = details;
    this.timestamp = timestamp || new Date().toISOString();
  }

  static fromResponse(response: Response, data: any): ApiError {
    const timestamp = data?.error?.timestamp || new Date().toISOString();
    const code = data?.error?.code || `HTTP_${response.status}`;
    const message = data?.error?.message || `请求失败 (${response.status})`;
    
    let type: ErrorType;
    if (response.status >= 400 && response.status < 500) {
      if (response.status === 401) {
        type = ErrorType.AUTHENTICATION_ERROR;
      } else if (response.status === 403) {
        type = ErrorType.AUTHORIZATION_ERROR;
      } else if (response.status === 422) {
        type = ErrorType.VALIDATION_ERROR;
      } else {
        type = ErrorType.SERVER_ERROR;
      }
    } else if (response.status >= 500) {
      type = ErrorType.SERVER_ERROR;
    } else {
      type = ErrorType.UNKNOWN_ERROR;
    }

    return new ApiError(
      message,
      type,
      code,
      response.status,
      data?.error?.details,
      timestamp
    );
  }

  static fromNetworkError(error: Error): ApiError {
    if (error.name === 'AbortError') {
      return new ApiError(
        '请求超时，请检查网络连接',
        ErrorType.TIMEOUT_ERROR,
        'TIMEOUT',
        undefined,
        error.message
      );
    }

    return new ApiError(
      '网络连接失败，请检查网络设置',
      ErrorType.NETWORK_ERROR,
      'NETWORK_ERROR',
      undefined,
      error.message
    );
  }
}

// 请求配置接口
export interface RequestConfig {
  method?: 'GET' | 'POST' | 'PUT' | 'DELETE' | 'PATCH';
  headers?: Record<string, string>;
  body?: any;
  params?: Record<string, any>;
  timeout?: number;
  retries?: number;
  signal?: AbortSignal;
}

// 会话管理
class SessionManager {
  private static instance: SessionManager;
  private sessionId: string | null = null;
  private token: string | null = null;
  private listeners: Set<(sessionId: string | null) => void> = new Set();

  static getInstance(): SessionManager {
    if (!SessionManager.instance) {
      SessionManager.instance = new SessionManager();
    }
    return SessionManager.instance;
  }

  setSession(sessionId: string, token: string): void {
    this.sessionId = sessionId;
    this.token = token;
    
    // 保存到localStorage
    if (typeof window !== 'undefined') {
      localStorage.setItem('loginx_session_id', sessionId);
      localStorage.setItem('loginx_token', token);
    }
    
    this.notifyListeners();
  }

  getSession(): { sessionId: string | null; token: string | null } {
    return {
      sessionId: this.sessionId,
      token: this.token
    };
  }

  clearSession(): void {
    this.sessionId = null;
    this.token = null;
    
    if (typeof window !== 'undefined') {
      localStorage.removeItem('loginx_session_id');
      localStorage.removeItem('loginx_token');
    }
    
    this.notifyListeners();
  }

  loadSession(): void {
    if (typeof window !== 'undefined') {
      this.sessionId = localStorage.getItem('loginx_session_id');
      this.token = localStorage.getItem('loginx_token');
    }
  }

  subscribe(listener: (sessionId: string | null) => void): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  private notifyListeners(): void {
    this.listeners.forEach(listener => listener(this.sessionId));
  }
}

// API客户端类
export class ApiClient {
  private baseUrl: string;
  private defaultTimeout: number;

  constructor(baseUrl: string = API_BASE_URL, timeout: number = API_TIMEOUT) {
    this.baseUrl = baseUrl.replace(/\/$/, ''); // 移除末尾斜杠
    this.defaultTimeout = timeout;
    
    // 初始化会话
    SessionManager.getInstance().loadSession();
  }

  private async request<T = any>(
    endpoint: string,
    config: RequestConfig = {}
  ): Promise<ApiResponse<T>> {
    const url = this.buildUrl(endpoint, config.params);
    const controller = new AbortController();
    
    // 设置超时
    const timeoutId = setTimeout(() => controller.abort(), config.timeout || this.defaultTimeout);
    
    try {
      // 构建请求配置
      const requestInit: RequestInit = {
        method: config.method || 'GET',
        headers: this.buildHeaders(config.headers),
        signal: config.signal || controller.signal
      };

      // 添加请求体
      if (config.body && config.method !== 'GET') {
        if (typeof config.body === 'string') {
          requestInit.body = config.body;
        } else {
          requestInit.body = JSON.stringify(config.body);
          requestInit.headers = {
            ...requestInit.headers,
            'Content-Type': 'application/json'
          };
        }
      }

      console.log(`[API] ${requestInit.method} ${url}`, config.body ? { body: config.body } : '');

      // 发送请求
      const response = await fetch(url, requestInit);
      
      // 解析响应
      const responseText = await response.text();
      let responseData: ApiResponse<T>;

      try {
        responseData = responseText ? JSON.parse(responseText) : {};
      } catch (parseError) {
        console.warn('[API] 响应解析失败:', parseError);
        responseData = {
          success: response.ok,
          error: response.ok ? undefined : {
            code: `HTTP_${response.status}`,
            message: `请求失败 (${response.status})`,
            timestamp: new Date().toISOString()
          }
        };
      }

      // 添加请求ID和时间戳
      if (!responseData.meta) {
        responseData.meta = {};
      }
      responseData.meta.request_id = response.headers.get('x-request-id') || '';
      responseData.meta.timestamp = new Date().toISOString();

      // 检查响应状态
      if (!response.ok) {
        throw ApiError.fromResponse(response, responseData);
      }

      console.log(`[API] ${requestInit.method} ${url} - ${response.status}`, responseData);
      
      return responseData;

    } catch (error) {
      if (error instanceof ApiError) {
        throw error;
      }

      console.error('[API] 请求失败:', error);
      throw ApiError.fromNetworkError(error as Error);

    } finally {
      clearTimeout(timeoutId);
    }
  }

  private buildUrl(endpoint: string, params?: Record<string, any>): string {
    let url = `${this.baseUrl}${endpoint.startsWith('/') ? endpoint : '/' + endpoint}`;
    
    if (params) {
      const searchParams = new URLSearchParams();
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== null) {
          searchParams.append(key, String(value));
        }
      });
      
      const paramString = searchParams.toString();
      if (paramString) {
        url += (url.includes('?') ? '&' : '?') + paramString;
      }
    }
    
    return url;
  }

  private buildHeaders(customHeaders?: Record<string, string>): Record<string, string> {
    const headers: Record<string, string> = {
      'Accept': 'application/json',
      ...customHeaders
    };

    // 添加认证头
    const session = SessionManager.getInstance().getSession();
    if (session.token) {
      headers['Authorization'] = `Bearer ${session.token}`;
    }
    if (session.sessionId) {
      headers['X-Session-ID'] = session.sessionId;
    }

    // 添加客户端信息
    if (typeof window !== 'undefined') {
      headers['User-Agent'] = navigator.userAgent;
    }

    return headers;
  }

  // HTTP方法封装
  async get<T = any>(endpoint: string, params?: Record<string, any>, config: Omit<RequestConfig, 'method' | 'body' | 'params'> = {}): Promise<ApiResponse<T>> {
    return this.request<T>(endpoint, { ...config, method: 'GET', params });
  }

  async post<T = any>(endpoint: string, body?: any, config: Omit<RequestConfig, 'method' | 'body'> = {}): Promise<ApiResponse<T>> {
    return this.request<T>(endpoint, { ...config, method: 'POST', body });
  }

  async put<T = any>(endpoint: string, body?: any, config: Omit<RequestConfig, 'method' | 'body'> = {}): Promise<ApiResponse<T>> {
    return this.request<T>(endpoint, { ...config, method: 'PUT', body });
  }

  async patch<T = any>(endpoint: string, body?: any, config: Omit<RequestConfig, 'method' | 'body'> = {}): Promise<ApiResponse<T>> {
    return this.request<T>(endpoint, { ...config, method: 'PATCH', body });
  }

  async delete<T = any>(endpoint: string, config: Omit<RequestConfig, 'method' | 'body'> = {}): Promise<ApiResponse<T>> {
    return this.request<T>(endpoint, { ...config, method: 'DELETE' });
  }

  // 会话管理
  setSession(sessionId: string, token: string): void {
    SessionManager.getInstance().setSession(sessionId, token);
  }

  getSession(): { sessionId: string | null; token: string | null } {
    return SessionManager.getInstance().getSession();
  }

  clearSession(): void {
    SessionManager.getInstance().clearSession();
  }

  subscribeToSession(listener: (sessionId: string | null) => void): () => void {
    return SessionManager.getInstance().subscribe(listener);
  }
}

// 创建API客户端实例
export const apiClient = new ApiClient();

// 具体的API服务
export class SystemApi {
  constructor(private client: ApiClient = apiClient) {}

  // 健康检查
  async healthCheck(detailed: boolean = false) {
    return this.client.get('/system/health', { detailed });
  }

  // 获取系统状态
  async getSystemStatus(includeResources: boolean = true) {
    return this.client.get('/system/status', { include_resources: includeResources });
  }

  // 获取版本信息
  async getVersion() {
    return this.client.get('/system/version');
  }

  // 获取配置信息
  async getPublicConfig() {
    return this.client.get('/system/config');
  }

  // 触发清理
  async triggerCleanup(cleanupType: string = 'all') {
    return this.client.post('/system/cleanup', null, { params: { cleanup_type: cleanupType } });
  }

  // 获取系统日志
  async getSystemLogs(level: string = 'info', lines: number = 100) {
    return this.client.get('/system/logs', { level, lines });
  }

  // 获取系统指标
  async getSystemMetrics(duration: number = 3600) {
    return this.client.get('/system/metrics', { duration });
  }
}

export class TasksApi {
  constructor(private client: ApiClient = apiClient) {}

  // 获取任务列表
  async getTasks(params?: { skip?: number; limit?: number; status?: string }) {
    return this.client.get('/tasks', params);
  }

  // 创建任务
  async createTask(taskData: any) {
    return this.client.post('/tasks', taskData);
  }

  // 获取任务详情
  async getTask(taskId: string) {
    return this.client.get(`/tasks/${taskId}`);
  }

  // 更新任务
  async updateTask(taskId: string, taskData: any) {
    return this.client.put(`/tasks/${taskId}`, taskData);
  }

  // 删除任务
  async deleteTask(taskId: string) {
    return this.client.delete(`/tasks/${taskId}`);
  }

  // 启动任务
  async startTask(taskId: string) {
    return this.client.post(`/tasks/${taskId}/start`);
  }

  // 停止任务
  async stopTask(taskId: string) {
    return this.client.post(`/tasks/${taskId}/stop`);
  }

  // 获取任务日志
  async getTaskLogs(taskId: string, lines?: number) {
    return this.client.get(`/tasks/${taskId}/logs`, { lines });
  }

  // 获取任务结果
  async getTaskResults(taskId: string) {
    return this.client.get(`/tasks/${taskId}/results`);
  }
}

export class WebsitesApi {
  constructor(private client: ApiClient = apiClient) {}

  // 获取网站列表
  async getWebsites(params?: { skip?: number; limit?: number; search?: string }) {
    return this.client.get('/websites', params);
  }

  // 创建网站
  async createWebsite(websiteData: any) {
    return this.client.post('/websites', websiteData);
  }

  // 获取网站详情
  async getWebsite(websiteId: string) {
    return this.client.get(`/websites/${websiteId}`);
  }

  // 更新网站
  async updateWebsite(websiteId: string, websiteData: any) {
    return this.client.put(`/websites/${websiteId}`, websiteData);
  }

  // 删除网站
  async deleteWebsite(websiteId: string) {
    return this.client.delete(`/websites/${websiteId}`);
  }

  // 分析网站
  async analyzeWebsite(websiteId: string, analysisOptions?: any) {
    return this.client.post(`/websites/${websiteId}/analyze`, analysisOptions);
  }

  // 测试网站连接
  async testWebsiteConnection(websiteId: string) {
    return this.client.post(`/websites/${websiteId}/test`);
  }
}

export class PasswordsApi {
  constructor(private client: ApiClient = apiClient) {}

  // 获取密码列表
  async getPasswords(params?: { skip?: number; limit?: number; website_id?: string }) {
    return this.client.get('/passwords', params);
  }

  // 创建密码
  async createPassword(passwordData: any) {
    return this.client.post('/passwords', passwordData);
  }

  // 获取密码详情
  async getPassword(passwordId: string) {
    return this.client.get(`/passwords/${passwordId}`);
  }

  // 更新密码
  async updatePassword(passwordId: string, passwordData: any) {
    return this.client.put(`/passwords/${passwordId}`, passwordData);
  }

  // 删除密码
  async deletePassword(passwordId: string) {
    return this.client.delete(`/passwords/${passwordId}`);
  }

  // 生成密码
  async generatePassword(options?: { length?: number; include_symbols?: boolean }) {
    return this.client.post('/passwords/generate', options);
  }
}

// 创建API服务实例
export const systemApi = new SystemApi();
export const tasksApi = new TasksApi();
export const websitesApi = new WebsitesApi();
export const passwordsApi = new PasswordsApi();

// 导出默认实例
export default apiClient;