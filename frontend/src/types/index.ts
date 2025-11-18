// 通用API响应类型
export interface ApiResponse<T = any> {
  success: boolean;
  message?: string;
  data?: T;
  error?: {
    code: string;
    message: string;
    details?: any;
  };
}

// 分页响应类型
export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  skip: number;
  limit: number;
}

// 网站相关类型
export interface Website {
  id: number;
  name: string;
  url: string;
  login_selector: string;
  password_selector: string;
  submit_selector: string;
  success_indicator?: string;
  failure_indicator?: string;
  created_at: string;
  updated_at: string;
}

export interface WebsiteCreate {
  name: string;
  url: string;
  login_selector: string;
  password_selector: string;
  submit_selector: string;
  success_indicator?: string;
  failure_indicator?: string;
}

export interface WebsiteUpdate {
  name?: string;
  url?: string;
  login_selector?: string;
  password_selector?: string;
  submit_selector?: string;
  success_indicator?: string;
  failure_indicator?: string;
}

// 密码字典相关类型
export interface PasswordDictionary {
  id: number;
  name: string;
  description?: string;
  source?: string;
  password_count: number;
  created_at: string;
}

export interface PasswordDictionaryCreate {
  name: string;
  description?: string;
  source?: string;
}

export interface Password {
  id: number;
  dictionary_id: number;
  password: string;
  strength_score?: number;
  common_rank?: number;
}

// 任务相关类型
export enum TaskStatus {
  PENDING = 'pending',
  RUNNING = 'running',
  COMPLETED = 'completed',
  FAILED = 'failed',
  STOPPED = 'stopped'
}

export interface TestTask {
  id: number;
  website_id: number;
  website_name?: string;
  website_url?: string;
  dictionary_id?: number;
  dictionary_name?: string;
  username?: string;
  status: TaskStatus;
  progress: number;
  total_passwords: number;
  successful_passwords: number;
  started_at?: string;
  completed_at?: string;
  created_at: string;
  config?: TaskConfig;
}

export interface TestTaskCreate {
  website_id: number;
  dictionary_id?: number;
  username?: string;
  timeout_config?: number;
  retry_count?: number;
  delay_between_requests?: number;
  max_concurrent_requests?: number;
  screenshot_on_success?: boolean;
  screenshot_on_failure?: boolean;
}

export interface TaskConfig {
  browser_config: string;
  timeout_config: number;
  retry_count: number;
  delay_between_requests: number;
  max_concurrent_requests: number;
  screenshot_on_success: boolean;
  screenshot_on_failure: boolean;
}

// 测试结果相关类型
export interface TestResult {
  id: number;
  task_id: number;
  password: string;
  result: 'success' | 'failure';
  screenshot_path?: string;
  response_time?: number;
  error_message?: string;
  tested_at: string;
}

export interface TaskSummary {
  task_id: number;
  website_name?: string;
  dictionary_name?: string;
  status: TaskStatus;
  progress: number;
  total_passwords: number;
  successful_passwords: number;
  tested_passwords: number;
  success_count: number;
  failure_count: number;
  success_rate: number;
  execution_time_seconds?: number;
  started_at?: string;
  completed_at?: string;
  result_statistics: Record<string, {
    count: number;
    avg_response_time?: number;
    min_response_time?: number;
    max_response_time?: number;
  }>;
}

// 仪表板统计类型
export interface DashboardStats {
  overview: {
    total_websites: number;
    total_dictionaries: number;
    total_passwords: number;
    total_tasks: number;
  };
  task_statistics: Record<TaskStatus, number>;
  recent_tasks: Array<{
    date: string;
    count: number;
  }>;
  top_successful_websites: Array<{
    name: string;
    success_count: number;
    total_tests: number;
    success_rate: number;
  }>;
}

// 表单相关类型
export interface FormField<T = any> {
  name: string;
  label: string;
  type: 'text' | 'password' | 'email' | 'url' | 'number' | 'select' | 'textarea';
  placeholder?: string;
  required?: boolean;
  options?: Array<{ label: string; value: T }>;
  validation?: {
    min?: number;
    max?: number;
    pattern?: string;
    message?: string;
  };
}

// 表格相关类型
export interface TableColumn<T = any> {
  key: keyof T;
  title: string;
  sortable?: boolean;
  width?: string;
  render?: (value: any, record: T) => React.ReactNode;
}

export interface TableAction<T = any> {
  label: string;
  icon?: React.ReactNode;
  onClick: (record: T) => void;
  disabled?: (record: T) => boolean;
  danger?: boolean;
}

// 搜索和筛选类型
export interface SearchFilters {
  keyword?: string;
  status?: string;
  date_range?: {
    start: string;
    end: string;
  };
  [key: string]: any;
}

// 导出类型
export type ExportFormat = 'json' | 'csv';

// 文件上传类型
export interface UploadProgress {
  loaded: number;
  total: number;
  percentage: number;
}

// 通知类型
export interface Notification {
  id: string;
  type: 'success' | 'error' | 'warning' | 'info';
  title: string;
  message?: string;
  duration?: number;
  action?: {
    label: string;
    onClick: () => void;
  };
}