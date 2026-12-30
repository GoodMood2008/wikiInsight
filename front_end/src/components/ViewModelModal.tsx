import { useLanguage } from '@/contexts/LanguageContext';
import type { UserModelConfig } from '@/types';

export interface ViewModelModalProps {
  isOpen: boolean;
  onClose: () => void;
  model: UserModelConfig;
}

export function ViewModelModal({ isOpen, onClose, model }: ViewModelModalProps) {
  const { messages } = useLanguage();
  const t = (messages.setting as Record<string, string>) ?? {};
  const tCommon = messages.common as Record<string, string> | undefined;

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex min-h-screen items-center justify-center p-4 text-center bg-black/60 backdrop-blur-sm">
        <div className="relative transform overflow-hidden rounded-xl bg-gradient-to-br from-[var(--card-bg)] to-[var(--card-bg)]/95 text-left shadow-2xl transition-all duration-300 sm:my-8 sm:max-w-xl sm:w-full border border-[var(--border-color)]/20">
          <div className="flex items-center justify-between px-6 py-5 border-b border-[var(--border-color)]/30 bg-gradient-to-r from-[var(--background)]/50 to-transparent">
            <h3 className="text-xl font-semibold bg-gradient-to-r from-[var(--accent-primary)] to-[var(--accent-primary)]/80 bg-clip-text text-transparent">
              {t.view ?? '查看'}模型配置
            </h3>
            <button
              type="button"
              onClick={onClose}
              className="text-sm px-3 py-1.5 rounded-lg border border-[var(--border-color)]/40 bg-[var(--background)]/20 text-[var(--foreground)]/70 hover:bg-[var(--background)]/40 hover:text-[var(--foreground)] hover:border-[var(--border-color)]/60 transition-all duration-200 hover:scale-105"
            >
              ✕
            </button>
          </div>

          <div className="p-6 space-y-4">
            <div className="space-y-2">
              <label className="block text-sm font-medium text-[var(--muted)] mb-2">模型别名</label>
              <div className="w-full px-4 py-3 border border-[var(--border-color)]/50 rounded-lg bg-[var(--input-bg)]/40 text-[var(--foreground)] text-sm">
                {model.model_name_alpha}
              </div>
            </div>

            <div className="space-y-2">
              <label className="block text-sm font-medium text-[var(--muted)] mb-2">{t.modelName ?? '模型名'}</label>
              <div className="w-full px-4 py-3 border border-[var(--border-color)]/50 rounded-lg bg-[var(--input-bg)]/40 text-[var(--foreground)] text-sm">
                {model.model_name}
              </div>
            </div>

            <div className="space-y-2">
              <label className="block text-sm font-medium text-[var(--muted)] mb-2">BASE_URL</label>
              <div className="w-full px-4 py-3 border border-[var(--border-color)]/50 rounded-lg bg-[var(--input-bg)]/40 text-[var(--foreground)] text-sm break-all">
                {model.base_url}
              </div>
            </div>

            <div className="space-y-2">
              <label className="block text-sm font-medium text-[var(--muted)] mb-2">OPEN_API_KEY</label>
              <div className="w-full px-4 py-3 border border-[var(--border-color)]/50 rounded-lg bg-[var(--input-bg)]/40 text-[var(--foreground)] text-sm font-mono break-all">
                {model.open_api_key}
              </div>
            </div>

            <div className="space-y-2">
              <label className="block text-sm font-medium text-[var(--muted)] mb-2">作用域</label>
              <div className="w-full px-4 py-3 border border-[var(--border-color)]/50 rounded-lg bg-[var(--input-bg)]/40 text-[var(--foreground)] text-sm">
                {model.scope === 'public' ? 'Public（公开）' : 'Private（私有）'}
              </div>
            </div>

            <div className="space-y-2">
              <label className="block text-sm font-medium text-[var(--muted)] mb-2">
                {t.contextWindow ?? '上下文窗口 (K)'}
              </label>
              <div className="w-full px-4 py-3 border border-[var(--border-color)]/50 rounded-lg bg-[var(--input-bg)]/40 text-[var(--foreground)] text-sm">
                {Math.round((model.context_window ?? 128000) / 1000)}K
              </div>
            </div>

            <div className="space-y-2">
              <label className="block text-sm font-medium text-[var(--muted)] mb-2">
                {t.maxOutputTokens ?? '最大输出 (K)'}
              </label>
              <div className="w-full px-4 py-3 border border-[var(--border-color)]/50 rounded-lg bg-[var(--input-bg)]/40 text-[var(--foreground)] text-sm">
                {Math.round((model.max_output_tokens ?? 8000) / 1000)}K
              </div>
            </div>

            <div className="space-y-2">
              <label className="block text-sm font-medium text-[var(--muted)] mb-2">思考模式</label>
              <div className="w-full px-4 py-3 border border-[var(--border-color)]/50 rounded-lg bg-[var(--input-bg)]/40 text-[var(--foreground)] text-sm">
                {(model.thinking_enabled ?? true) ? '开' : '关'}
              </div>
            </div>

            <div className="flex items-center gap-4 pt-2">
              <div className="flex items-center gap-2">
                <span className="text-sm text-[var(--muted)]">是否固定:</span>
                <span className={`text-sm font-medium ${model.is_fix ? 'text-orange-600' : 'text-green-600'}`}>
                  {model.is_fix ? '是（不可修改/删除）' : '否（可修改/删除）'}
                </span>
              </div>
              {model.is_default && (
                <span className="px-2 py-1 text-[10px] font-bold bg-green-100 text-green-700 border border-green-200 rounded">
                  默认模型
                </span>
              )}
            </div>

            <div className="flex items-center justify-end gap-3 pt-4">
              <button
                type="button"
                onClick={onClose}
                className="px-6 py-2.5 text-sm font-medium rounded-lg border border-[var(--border-color)]/50 text-[var(--muted)] bg-[var(--background)]/30 hover:bg-[var(--background)]/50 hover:text-[var(--foreground)] hover:border-[var(--border-color)]/70 transition-all duration-200 hover:scale-105"
              >
                {tCommon?.close ?? '关闭'}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
