import { useEffect, useMemo, useState } from 'react';
import type { AdminListResponse } from '@/types';

export interface AdminConfigModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function AdminConfigModal({ isOpen, onClose }: AdminConfigModalProps) {
  const [adminIds, setAdminIds] = useState<string[]>([]);
  const [newAdminId, setNewAdminId] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const canAdd = useMemo(() => Boolean(newAdminId.trim()), [newAdminId]);

  const loadAdminList = async () => {
    setError(null);
    setLoading(true);
    try {
      const res = await fetch('/wikiinsight/admin/list', {
        method: 'GET',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-cache' },
      });
      if (!res.ok) {
        const text = await res.text();
        setError(text || '加载管理员列表失败');
        return;
      }
      const data = (await res.json()) as AdminListResponse;
      setAdminIds(data.admin_ids ?? []);
    } catch (e) {
      setError(e instanceof Error ? e.message : '加载管理员列表异常');
    } finally {
      setLoading(false);
    }
  };

  const handleAddAdmin = async () => {
    if (!newAdminId.trim()) return;
    setError(null);
    setLoading(true);
    try {
      const res = await fetch('/wikiinsight/admin/add', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: newAdminId.trim() }),
      });
      if (!res.ok) {
        const text = await res.text();
        setError(text || '添加管理员失败');
        return;
      }
      const data = (await res.json()) as { admin_ids?: string[] };
      if (data.admin_ids) setAdminIds(data.admin_ids);
      setNewAdminId('');
    } catch (e) {
      setError(e instanceof Error ? e.message : '添加管理员异常');
    } finally {
      setLoading(false);
    }
  };

  const handleRemoveAdmin = async (userId: string) => {
    setError(null);
    setLoading(true);
    try {
      const res = await fetch('/wikiinsight/admin/remove', {
        method: 'DELETE',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: userId }),
      });
      if (!res.ok) {
        const text = await res.text();
        setError(text || '删除管理员失败');
        return;
      }
      const data = (await res.json()) as { admin_ids?: string[] };
      if (data.admin_ids) setAdminIds(data.admin_ids);
    } catch (e) {
      setError(e instanceof Error ? e.message : '删除管理员异常');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (isOpen) loadAdminList();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isOpen]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-[60] overflow-y-auto">
      <div className="flex min-h-screen items-center justify-center p-4 text-center bg-black/60 backdrop-blur-sm">
        <div className="relative transform overflow-hidden rounded-xl bg-gradient-to-br from-[var(--card-bg)] to-[var(--card-bg)]/95 text-left shadow-2xl transition-all duration-300 sm:my-8 sm:max-w-xl sm:w-full border border-[var(--border-color)]/20">
          <div className="flex items-center justify-between px-6 py-5 border-b border-[var(--border-color)]/30 bg-gradient-to-r from-[var(--background)]/50 to-transparent">
            <h3 className="text-xl font-semibold bg-gradient-to-r from-[var(--accent-primary)] to-[var(--accent-primary)]/80 bg-clip-text text-transparent">
              管理员配置
            </h3>
            <button
              type="button"
              onClick={onClose}
              className="text-sm px-3 py-1.5 rounded-lg border border-[var(--border-color)]/40 bg-[var(--background)]/20 text-[var(--foreground)]/70 hover:bg-[var(--background)]/40 hover:text-[var(--foreground)] hover:border-[var(--border-color)]/60 transition-all duration-200 hover:scale-105"
            >
              ✕
            </button>
          </div>

          <div className="p-6 space-y-5">
            {loading ? (
              <div className="py-10 flex flex-col items-center justify-center space-y-3">
                <div className="w-8 h-8 border-4 border-[var(--accent-primary)]/20 border-t-[var(--accent-primary)] rounded-full animate-spin"></div>
                <p className="text-sm text-[var(--muted)]">加载中...</p>
              </div>
            ) : (
              <>
                <div>
                  <div className="text-sm font-semibold text-[var(--foreground)] mb-2">
                    当前管理员（默认管理员不可删除）
                  </div>
                  <div className="space-y-2 max-h-56 overflow-y-auto rounded-lg border border-[var(--border-color)]/40 bg-[var(--background)]/30 p-3">
                    {adminIds.length === 0 ? (
                      <div className="text-sm text-[var(--muted)]">暂无数据</div>
                    ) : (
                      adminIds.map((id) => (
                        <div key={id} className="flex items-center justify-between">
                          <span className="text-sm text-[var(--foreground)]">{id}</span>
                          {id !== '10041713' && (
                            <button
                              type="button"
                              onClick={() => handleRemoveAdmin(id)}
                              className="text-xs px-2.5 py-1 rounded-md border border-red-200 text-red-600 hover:bg-red-50 transition-all duration-150"
                            >
                              删除
                            </button>
                          )}
                        </div>
                      ))
                    )}
                  </div>
                </div>

                <div className="space-y-2">
                  <div className="text-sm font-semibold text-[var(--foreground)]">添加管理员</div>
                  <div className="flex items-center gap-2">
                    <input
                      type="text"
                      value={newAdminId}
                      onChange={(e) => setNewAdminId(e.target.value)}
                      placeholder="请输入要添加的用户ID"
                      className="flex-1 px-4 py-3 border border-[var(--border-color)]/50 rounded-lg bg-[var(--input-bg)]/80 text-[var(--foreground)] focus:outline-none focus:ring-2 focus:ring-[var(--accent-primary)]/50 focus:border-[var(--accent-primary)] transition-all duration-200 text-sm shadow-sm hover:border-[var(--border-color)]/70"
                    />
                    <button
                      type="button"
                      onClick={handleAddAdmin}
                      disabled={!canAdd}
                      className="px-5 py-3 text-sm font-medium rounded-lg border border-transparent bg-gradient-to-r from-[var(--accent-primary)] to-[var(--accent-primary)]/90 text-white hover:from-[var(--accent-primary)]/90 hover:to-[var(--accent-primary)] transition-all duration-200 shadow-lg disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                      添加
                    </button>
                  </div>
                </div>

                {error && (
                  <div className="text-sm px-4 py-3 rounded-lg border text-red-600 bg-red-50 border-red-200">
                    {error}
                  </div>
                )}

                <div className="flex items-center justify-end gap-3 pt-2">
                  <button
                    type="button"
                    onClick={loadAdminList}
                    className="px-6 py-2.5 text-sm font-medium rounded-lg border border-[var(--border-color)]/50 text-[var(--muted)] bg-[var(--background)]/30 hover:bg-[var(--background)]/50 hover:text-[var(--foreground)] hover:border-[var(--border-color)]/70 transition-all duration-200"
                  >
                    刷新
                  </button>
                  <button
                    type="button"
                    onClick={onClose}
                    className="px-6 py-2.5 text-sm font-medium rounded-lg border border-[var(--border-color)]/50 text-[var(--muted)] bg-[var(--background)]/30 hover:bg-[var(--background)]/50 hover:text-[var(--foreground)] hover:border-[var(--border-color)]/70 transition-all duration-200"
                  >
                    关闭
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

