/**
 * 前端共享类型：模型配置与管理员接口。
 */
export interface ApiResponse<T = unknown> {
  code: number;
  message?: string;
  data?: T;
}

/** 模型配置（与 /api/llm-config 一致） */
export interface UserModelConfig {
  create_user_id: string;
  model_name_alpha: string;
  base_url: string;
  model_name: string;
  open_api_key: string;
  scope: string;
  is_fix: boolean;
  is_default: boolean;
  context_window: number;
  max_output_tokens: number;
  use_proxy: boolean;
  thinking_enabled: boolean;
}

export interface UserPrivateModelConfig {
  user_id: string;
  model_config_list: UserModelConfig[];
}

/** 管理员相关接口类型 */
export interface AdminMeResponse {
  user_id: string;
  is_admin: boolean;
  role: string;
}

export interface AdminListResponse {
  admin_ids: string[];
}
