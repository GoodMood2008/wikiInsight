import { useState, useEffect, useCallback } from 'react';
import {
  FaEye as FaViewIcon,
  FaEdit,
  FaTrash,
  FaPlus,
  FaPlay,
  FaSpinner,
  FaCheckCircle,
  FaTimesCircle,
} from 'react-icons/fa';
import { useLanguage } from '@/contexts/LanguageContext';
import type { UserModelConfig, UserPrivateModelConfig } from '@/types';
import { CreateModelModal } from './CreateModelModal';
import { EditModelModal } from './EditModelModal';
import { ViewModelModal } from './ViewModelModal';

export interface ModelConfigSectionProps {
  isLoggedIn: boolean;
  currentUserId: string | null;
}

export function ModelConfigSection({ isLoggedIn }: ModelConfigSectionProps) {
  const { messages } = useLanguage();
  const t = (messages.setting as Record<string, string>) ?? {};

  const [modelConfigs, setModelConfigs] = useState<UserModelConfig[]>([]);
  const [loadingModels, setLoadingModels] = useState(false);
  const [modelError, setModelError] = useState<string | null>(null);
  const [modelSuccess, setModelSuccess] = useState<string | null>(null);
  const [testingStatus, setTestingStatus] = useState<Map<string, 'idle' | 'testing' | 'success' | 'error'>>(new Map());
  const [testingMessages, setTestingMessages] = useState<Map<string, string>>(new Map());
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [showViewModal, setShowViewModal] = useState(false);
  const [selectedModel, setSelectedModel] = useState<UserModelConfig | null>(null);

  const loadModelConfigs = useCallback(async () => {
    if (!isLoggedIn) return;
    setLoadingModels(true);
    setModelError(null);
    setModelSuccess(null);
    try {
      const res = await fetch('/api/llm-config/user-models', {
        method: 'GET',
        credentials: 'include',
        headers: { 'Cache-Control': 'no-cache' },
      });
      if (res.ok) {
        const data: UserPrivateModelConfig = await res.json();
        setModelConfigs(data.model_config_list ?? []);
      } else {
        const err = await res.json().catch(() => ({}));
        setModelError((err as { detail?: string }).detail ?? t.noModels ?? '加载模型配置失败');
      }
    } catch (err) {
      setModelError(t.noModels ?? '加载模型配置时发生错误');
      console.error('Load model configs error:', err);
    } finally {
      setLoadingModels(false);
    }
  }, [isLoggedIn, t.noModels]);

  useEffect(() => {
    if (isLoggedIn) {
      loadModelConfigs();
    } else {
      setModelConfigs([]);
    }
  }, [isLoggedIn, loadModelConfigs]);

  const handleSetDefault = async (modelNameAlpha: string) => {
    setModelError(null);
    setModelSuccess(null);
    try {
      const res = await fetch('/api/llm-config/default-model', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ model_name_alpha: modelNameAlpha }),
      });
      if (res.ok) {
        await loadModelConfigs();
        setModelSuccess(t.defaultModelSet ?? '默认模型设置成功');
      } else {
        const errJson = await res.json().catch(() => ({}));
        setModelError((errJson as { detail?: string }).detail ?? '设置默认模型失败');
      }
    } catch (error) {
      setModelError('设置默认模型时发生错误');
      console.error('Set default model error', error);
    }
  };

  const handleDeleteModel = async (modelNameAlpha: string) => {
    const msg = (t.confirmDelete ?? '确定要删除模型配置 "{name}" 吗？').replace('{name}', modelNameAlpha);
    if (!confirm(msg)) return;
    setModelError(null);
    setModelSuccess(null);
    try {
      const res = await fetch('/api/llm-config/model-config', {
        method: 'DELETE',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ model_name_alpha: modelNameAlpha }),
      });
      if (res.ok) {
        setModelSuccess('模型配置删除成功');
        await loadModelConfigs();
      } else {
        const err = await res.json().catch(() => ({}));
        setModelError((err as { detail?: string }).detail ?? '删除模型配置失败');
      }
    } catch (err) {
      setModelError('删除模型配置时发生错误');
      console.error('Delete model error:', err);
    }
  };

  const handleTestModel = async (modelNameAlpha: string) => {
    setTestingStatus((prev) => new Map(prev).set(modelNameAlpha, 'testing'));
    setTestingMessages((prev) => new Map(prev).set(modelNameAlpha, ''));
    setModelError(null);
    setModelSuccess(null);
    try {
      const res = await fetch('/api/llm-config/test-model', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ model_name_alpha: modelNameAlpha, timeout: 10 }),
      });
      const data = (await res.json()) as { success?: boolean; message?: string };
      if (res.ok && data.success) {
        setTestingStatus((prev) => new Map(prev).set(modelNameAlpha, 'success'));
        setTestingMessages((prev) => new Map(prev).set(modelNameAlpha, data.message ?? (t.testSuccess ?? '测试成功')));
        setModelSuccess(`${t.testSuccess ?? '测试成功'} ${modelNameAlpha}`);
        setTimeout(() => setTestingStatus((prev) => new Map(prev).set(modelNameAlpha, 'idle')), 3000);
      } else {
        setTestingStatus((prev) => new Map(prev).set(modelNameAlpha, 'error'));
        setTestingMessages((prev) => new Map(prev).set(modelNameAlpha, data.message ?? (t.testFailed ?? '测试失败')));
        setModelError(`${modelNameAlpha}: ${data.message ?? (t.testFailed ?? '测试失败')}`);
        setTimeout(() => setTestingStatus((prev) => new Map(prev).set(modelNameAlpha, 'idle')), 5000);
      }
    } catch {
      const errorMsg = t.testFailed ?? '测试模型时发生网络错误';
      setTestingStatus((prev) => new Map(prev).set(modelNameAlpha, 'error'));
      setTestingMessages((prev) => new Map(prev).set(modelNameAlpha, errorMsg));
      setModelError(`${modelNameAlpha}: ${errorMsg}`);
      setTimeout(() => setTestingStatus((prev) => new Map(prev).set(modelNameAlpha, 'idle')), 5000);
    }
  };

  const handleView = (model: UserModelConfig) => {
    setSelectedModel(model);
    setShowViewModal(true);
  };

  const handleEdit = (model: UserModelConfig) => {
    if (model.is_fix) {
      setModelError('系统配置或他人配置不可修改');
      return;
    }
    setSelectedModel(model);
    setShowEditModal(true);
  };

  const handleModalSuccess = () => {
    setShowCreateModal(false);
    setShowEditModal(false);
    setSelectedModel(null);
    loadModelConfigs();
  };

  if (!isLoggedIn) return null;

  return (
    <>
      <div className="border-t border-[var(--border-color)]/30 my-6"></div>

      <div className="space-y-5">
        <h4 className="text-lg font-semibold text-[var(--foreground)] border-b border-[var(--border-color)]/40 pb-3 flex items-center">
          <span className="w-2 h-2 bg-purple-500 rounded-full mr-3"></span>
          {t.modelConfig ?? '模型配置'}
        </h4>

        {modelError && (
          <div className="text-sm px-4 py-3 rounded-lg border text-red-600 bg-red-50 border-red-200">
            {modelError}
          </div>
        )}
        {modelSuccess && (
          <div className="text-sm px-4 py-3 rounded-lg border text-green-600 bg-green-50 border-green-200">
            {modelSuccess}
          </div>
        )}

        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <label className="block text-sm font-medium text-[var(--muted)]">{t.modelList ?? '模型列表:'}</label>
            <button
              type="button"
              onClick={() => setShowCreateModal(true)}
              className="flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-lg border border-transparent bg-gradient-to-r from-blue-500 to-blue-600 text-white hover:from-blue-600 hover:to-blue-700 transition-all duration-200 shadow-lg hover:shadow-xl hover:scale-105 active:scale-95"
            >
              <FaPlus className="text-xs" />
              {t.addModel ?? '创建新模型'}
            </button>
          </div>

          {loadingModels ? (
            <div className="py-8 flex flex-col items-center justify-center space-y-3">
              <div className="w-6 h-6 border-3 border-[var(--accent-primary)]/20 border-t-[var(--accent-primary)] rounded-full animate-spin"></div>
              <p className="text-sm text-[var(--muted)]">{(messages.common as Record<string, string> | undefined)?.loading ?? '加载中...'}</p>
            </div>
          ) : modelConfigs.length === 0 ? (
            <div className="py-8 text-center text-sm text-[var(--muted)]">{t.noModels ?? '暂无模型配置'}</div>
          ) : (
            <div className="space-y-2">
              {modelConfigs.map((model) => (
                <div
                  key={model.model_name_alpha}
                  className="flex items-center gap-3 p-3 border border-[var(--border-color)]/30 rounded-lg bg-[var(--background)]/30 hover:bg-[var(--background)]/50 transition-all duration-200"
                >
                  <div className="flex-1 min-w-0">
                    <div className="text-sm font-medium text-[var(--foreground)] truncate">
                      {model.model_name_alpha}
                      {model.is_default && (
                        <span className="ml-2 px-2 py-0.5 text-[10px] font-bold bg-green-100 text-green-700 border border-green-200 rounded">
                          默认
                        </span>
                      )}
                      {model.use_proxy && (
                        <span className="ml-1 px-2 py-0.5 text-[10px] font-bold bg-blue-100 text-blue-700 border border-blue-200 rounded">
                          代理
                        </span>
                      )}
                      {(model.thinking_enabled ?? true) && (
                        <span className="ml-1 px-2 py-0.5 text-[10px] font-bold bg-violet-100 text-violet-700 border border-violet-200 rounded">
                          Thinking
                        </span>
                      )}
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => handleView(model)}
                      className="p-2 text-[var(--muted)] hover:text-[var(--accent-primary)] hover:bg-[var(--background)]/50 rounded-lg transition-all duration-200"
                      title={t.view ?? '查看'}
                    >
                      <FaViewIcon className="text-sm" />
                    </button>

                    <button
                      type="button"
                      onClick={() => handleEdit(model)}
                      disabled={model.is_fix}
                      className={`p-2 rounded-lg transition-all duration-200 ${
                        model.is_fix
                          ? 'text-gray-400 cursor-not-allowed opacity-50'
                          : 'text-[var(--muted)] hover:text-[var(--accent-primary)] hover:bg-[var(--background)]/50'
                      }`}
                      title={model.is_fix ? '系统配置不可修改' : t.edit ?? '修改'}
                    >
                      <FaEdit className="text-sm" />
                    </button>

                    <button
                      type="button"
                      onClick={() => handleDeleteModel(model.model_name_alpha)}
                      disabled={model.is_fix}
                      className={`p-2 rounded-lg transition-all duration-200 ${
                        model.is_fix ? 'text-gray-400 cursor-not-allowed opacity-50' : 'text-red-500 hover:text-red-600 hover:bg-red-50'
                      }`}
                      title={model.is_fix ? '系统配置不可删除' : t.delete ?? '删除'}
                    >
                      <FaTrash className="text-sm" />
                    </button>

                    <button
                      type="button"
                      onClick={() => handleTestModel(model.model_name_alpha)}
                      disabled={testingStatus.get(model.model_name_alpha) === 'testing'}
                      className={`p-2 rounded-lg transition-all duration-200 ${
                        testingStatus.get(model.model_name_alpha) === 'testing'
                          ? 'text-blue-400 cursor-not-allowed opacity-50'
                          : testingStatus.get(model.model_name_alpha) === 'success'
                            ? 'text-green-500 hover:text-green-600 hover:bg-green-50'
                            : testingStatus.get(model.model_name_alpha) === 'error'
                              ? 'text-red-500 hover:text-red-600 hover:bg-red-50'
                              : 'text-blue-500 hover:text-blue-600 hover:bg-blue-50'
                      }`}
                      title={
                        testingStatus.get(model.model_name_alpha) === 'testing'
                          ? '测试中...'
                          : testingStatus.get(model.model_name_alpha) === 'success'
                            ? `测试成功: ${testingMessages.get(model.model_name_alpha) || ''}`
                            : testingStatus.get(model.model_name_alpha) === 'error'
                              ? `测试失败: ${testingMessages.get(model.model_name_alpha) || ''}`
                              : t.test ?? '测试模型'
                      }
                    >
                      {testingStatus.get(model.model_name_alpha) === 'testing' ? (
                        <FaSpinner className="text-sm animate-spin" />
                      ) : testingStatus.get(model.model_name_alpha) === 'success' ? (
                        <FaCheckCircle className="text-sm" />
                      ) : testingStatus.get(model.model_name_alpha) === 'error' ? (
                        <FaTimesCircle className="text-sm" />
                      ) : (
                        <FaPlay className="text-sm" />
                      )}
                    </button>

                    <div className="flex items-center gap-2">
                      <input
                        type="checkbox"
                        checked={model.scope === 'public'}
                        disabled
                        className="w-4 h-4 text-[var(--accent-primary)] border-[var(--border-color)] rounded opacity-50 cursor-not-allowed"
                      />
                      <span className="text-xs text-[var(--muted)]">Public</span>
                    </div>

                    <label className="flex items-center gap-2 cursor-pointer">
                      <input
                        type="radio"
                        name="default-model"
                        checked={model.is_default}
                        onChange={() => {
                          if (!model.is_default) handleSetDefault(model.model_name_alpha);
                        }}
                        className="w-4 h-4 text-[var(--accent-primary)] border-[var(--border-color)] focus:ring-[var(--accent-primary)]/50"
                      />
                      <span className="text-xs text-[var(--muted)]">默认</span>
                    </label>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {showCreateModal && (
        <CreateModelModal
          isOpen={showCreateModal}
          onClose={() => {
            setShowCreateModal(false);
            setModelError(null);
            setModelSuccess(null);
          }}
          onSuccess={handleModalSuccess}
          onError={(err) => setModelError(err)}
        />
      )}
      {showEditModal && selectedModel && (
        <EditModelModal
          isOpen={showEditModal}
          onClose={() => {
            setShowEditModal(false);
            setSelectedModel(null);
            setModelError(null);
            setModelSuccess(null);
          }}
          onSuccess={handleModalSuccess}
          onError={(err) => setModelError(err)}
          model={selectedModel}
        />
      )}
      {showViewModal && selectedModel && (
        <ViewModelModal
          isOpen={showViewModal}
          onClose={() => {
            setShowViewModal(false);
            setSelectedModel(null);
          }}
          model={selectedModel}
        />
      )}
    </>
  );
}
