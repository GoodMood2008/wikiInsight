import { useState } from 'react';
import { useLanguage } from '@/contexts/LanguageContext';

export interface CreateModelModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
  onError: (error: string) => void;
}

export function CreateModelModal({ isOpen, onClose, onSuccess, onError }: CreateModelModalProps) {
  const { messages } = useLanguage();
  const t = (messages.setting as Record<string, string>) ?? {};

  const [formData, setFormData] = useState({
    model_name_alpha: '',
    model_name: '',
    base_url: '',
    open_api_key: '',
    scope: 'private' as 'private' | 'public',
    context_window_k: 128,
    max_output_tokens_k: 8,
    use_proxy: false,
    thinking_enabled: true,
  });
  const [submitting, setSubmitting] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!formData.model_name_alpha.trim() || !formData.model_name.trim() || !formData.base_url.trim() || !formData.open_api_key.trim()) {
      onError('请填写所有必填字段');
      return;
    }
    setSubmitting(true);
    setLocalError(null);
    try {
      const { context_window_k, max_output_tokens_k, ...rest } = formData;
      const res = await fetch('/api/llm-config/model-config', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...rest,
          context_window: context_window_k * 1000,
          max_output_tokens: max_output_tokens_k * 1000,
        }),
      });
      if (res.ok) {
        setFormData({ model_name_alpha: '', model_name: '', base_url: '', open_api_key: '', scope: 'private', context_window_k: 128, max_output_tokens_k: 8, use_proxy: false, thinking_enabled: true });
        onSuccess();
      } else {
        const err = await res.json().catch(() => ({}));
        const msg = (err as { detail?: string }).detail ?? '创建模型配置失败';
        setLocalError(msg);
        onError(msg);
      }
    } catch (err) {
      const msg = '创建模型配置时发生错误';
      setLocalError(msg);
      onError(msg);
      console.error('Create model error:', err);
    } finally {
      setSubmitting(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex min-h-screen items-center justify-center p-4 text-center bg-black/60 backdrop-blur-sm">
        <div className="relative transform overflow-hidden rounded-xl bg-gradient-to-br from-[var(--card-bg)] to-[var(--card-bg)]/95 text-left shadow-2xl transition-all duration-300 sm:my-8 sm:max-w-xl sm:w-full border border-[var(--border-color)]/20">
          <div className="flex items-center justify-between px-6 py-5 border-b border-[var(--border-color)]/30 bg-gradient-to-r from-[var(--background)]/50 to-transparent">
            <h3 className="text-xl font-semibold bg-gradient-to-r from-[var(--accent-primary)] to-[var(--accent-primary)]/80 bg-clip-text text-transparent">
              {t.addModel ?? '创建新模型'}
            </h3>
            <button
              type="button"
              onClick={onClose}
              className="text-sm px-3 py-1.5 rounded-lg border border-[var(--border-color)]/40 bg-[var(--background)]/20 text-[var(--foreground)]/70 hover:bg-[var(--background)]/40 hover:text-[var(--foreground)] hover:border-[var(--border-color)]/60 transition-all duration-200 hover:scale-105"
            >
              ✕
            </button>
          </div>

          <div className="p-6">
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="space-y-2">
                <label className="block text-sm font-medium text-[var(--muted)] mb-2">
                  模型别名 <span className="text-red-500">*</span>
                </label>
                <input
                  type="text"
                  value={formData.model_name_alpha}
                  onChange={(e) => setFormData({ ...formData, model_name_alpha: e.target.value })}
                  className="w-full px-4 py-3 border border-[var(--border-color)]/50 rounded-lg bg-[var(--input-bg)]/80 text-[var(--foreground)] focus:outline-none focus:ring-2 focus:ring-[var(--accent-primary)]/50 focus:border-[var(--accent-primary)] transition-all duration-200 text-sm shadow-sm hover:border-[var(--border-color)]/70"
                  placeholder="请输入模型别名（唯一标识符）"
                  required
                />
              </div>

              <div className="space-y-2">
                <label className="block text-sm font-medium text-[var(--muted)] mb-2">
                  {t.modelName ?? '模型名'} <span className="text-red-500">*</span>
                </label>
                <input
                  type="text"
                  value={formData.model_name}
                  onChange={(e) => setFormData({ ...formData, model_name: e.target.value })}
                  className="w-full px-4 py-3 border border-[var(--border-color)]/50 rounded-lg bg-[var(--input-bg)]/80 text-[var(--foreground)] focus:outline-none focus:ring-2 focus:ring-[var(--accent-primary)]/50 focus:border-[var(--accent-primary)] transition-all duration-200 text-sm shadow-sm hover:border-[var(--border-color)]/70"
                  placeholder="请输入模型名称"
                  required
                />
              </div>

              <div className="space-y-2">
                <label className="block text-sm font-medium text-[var(--muted)] mb-2">
                  BASE_URL <span className="text-red-500">*</span>
                </label>
                <input
                  type="text"
                  value={formData.base_url}
                  onChange={(e) => setFormData({ ...formData, base_url: e.target.value })}
                  className="w-full px-4 py-3 border border-[var(--border-color)]/50 rounded-lg bg-[var(--input-bg)]/80 text-[var(--foreground)] focus:outline-none focus:ring-2 focus:ring-[var(--accent-primary)]/50 focus:border-[var(--accent-primary)] transition-all duration-200 text-sm shadow-sm hover:border-[var(--border-color)]/70"
                  placeholder="请输入API基础URL"
                  required
                />
              </div>

              <div className="space-y-2">
                <label className="block text-sm font-medium text-[var(--muted)] mb-2">
                  OPEN_API_KEY <span className="text-red-500">*</span>
                </label>
                <input
                  type="password"
                  value={formData.open_api_key}
                  onChange={(e) => setFormData({ ...formData, open_api_key: e.target.value })}
                  className="w-full px-4 py-3 border border-[var(--border-color)]/50 rounded-lg bg-[var(--input-bg)]/80 text-[var(--foreground)] focus:outline-none focus:ring-2 focus:ring-[var(--accent-primary)]/50 focus:border-[var(--accent-primary)] transition-all duration-200 text-sm shadow-sm hover:border-[var(--border-color)]/70"
                  placeholder="请输入API密钥"
                  required
                />
              </div>

              <div className="space-y-2">
                <label className="block text-sm font-medium text-[var(--muted)] mb-2">
                  {t.contextWindow ?? '上下文窗口 (K)'}
                </label>
                <input
                  type="number"
                  min="1"
                  value={formData.context_window_k}
                  onChange={(e) => setFormData({ ...formData, context_window_k: Number(e.target.value) })}
                  className="w-full px-4 py-3 border border-[var(--border-color)]/50 rounded-lg bg-[var(--input-bg)]/80 text-[var(--foreground)] focus:outline-none focus:ring-2 focus:ring-[var(--accent-primary)]/50 focus:border-[var(--accent-primary)] transition-all duration-200 text-sm shadow-sm hover:border-[var(--border-color)]/70"
                  placeholder="128"
                />
              </div>

              <div className="space-y-2">
                <label className="block text-sm font-medium text-[var(--muted)] mb-2">
                  {t.maxOutputTokens ?? '最大输出 (K)'}
                </label>
                <input
                  type="number"
                  min="1"
                  value={formData.max_output_tokens_k}
                  onChange={(e) => setFormData({ ...formData, max_output_tokens_k: Number(e.target.value) })}
                  className="w-full px-4 py-3 border border-[var(--border-color)]/50 rounded-lg bg-[var(--input-bg)]/80 text-[var(--foreground)] focus:outline-none focus:ring-2 focus:ring-[var(--accent-primary)]/50 focus:border-[var(--accent-primary)] transition-all duration-200 text-sm shadow-sm hover:border-[var(--border-color)]/70"
                  placeholder="8"
                />
              </div>

              <div className="space-y-2">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={formData.scope === 'public'}
                    onChange={(e) => setFormData({ ...formData, scope: e.target.checked ? 'public' : 'private' })}
                    className="w-4 h-4 text-[var(--accent-primary)] border-[var(--border-color)] rounded focus:ring-[var(--accent-primary)]/50"
                  />
                  <span className="text-sm text-[var(--muted)]">{t.scopePublic ?? '是否Public（公开给其他用户）'}</span>
                </label>
              </div>

              <div className="space-y-2">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={formData.use_proxy}
                    onChange={(e) => setFormData({ ...formData, use_proxy: e.target.checked })}
                    className="w-4 h-4 text-[var(--accent-primary)] border-[var(--border-color)] rounded focus:ring-[var(--accent-primary)]/50"
                  />
                  <span className="text-sm text-[var(--muted)]">使用网络代理（通过系统代理访问 API）</span>
                </label>
              </div>

              <div className="space-y-2">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={formData.thinking_enabled}
                    onChange={(e) => setFormData({ ...formData, thinking_enabled: e.target.checked })}
                    className="w-4 h-4 text-[var(--accent-primary)] border-[var(--border-color)] rounded focus:ring-[var(--accent-primary)]/50"
                  />
                  <span className="text-sm text-[var(--muted)]">思考模式（Thinking）</span>
                </label>
              </div>

              {localError && (
                <div className="text-sm px-4 py-3 rounded-lg border text-red-600 bg-red-50 border-red-200">
                  {localError}
                </div>
              )}

              <div className="flex items-center justify-end gap-3 pt-4">
                <button
                  type="button"
                  onClick={onClose}
                  className="px-6 py-2.5 text-sm font-medium rounded-lg border border-[var(--border-color)]/50 text-[var(--muted)] bg-[var(--background)]/30 hover:bg-[var(--background)]/50 hover:text-[var(--foreground)] hover:border-[var(--border-color)]/70 transition-all duration-200 hover:scale-105"
                >
                  {t.cancel ?? '取消'}
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-8 py-2.5 text-sm font-medium rounded-lg border border-transparent bg-gradient-to-r from-[var(--accent-primary)] to-[var(--accent-primary)]/90 text-white hover:from-[var(--accent-primary)]/90 hover:to-[var(--accent-primary)] transition-all duration-200 shadow-lg hover:shadow-xl disabled:opacity-50 disabled:cursor-not-allowed hover:scale-105 active:scale-95"
                >
                  {submitting ? (
                    <span className="flex items-center">
                      <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin mr-2"></div>
                      {t.creating ?? '创建中...'}
                    </span>
                  ) : (
                    t.create ?? '创建'
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}
