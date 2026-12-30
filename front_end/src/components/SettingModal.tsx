import { useState, useEffect } from 'react';
import { FaUser } from 'react-icons/fa';
import { useLanguage } from '@/contexts/LanguageContext';
import type { AdminMeResponse, AdminListResponse } from '@/types';
import { ModelConfigSection } from './ModelConfigSection';
import { AdminConfigModal } from './AdminConfigModal';

export interface SettingModalProps {
  isOpen: boolean;
  onClose: () => void;
  /** 父组件调用本工程后端 POST /api/auth/login，body: { userid: username, password }，credentials: 'include' */
  onLogin: (username: string, password: string) => Promise<{ success: boolean; error?: string }>;
}

export function SettingModal({ isOpen, onClose, onLogin }: SettingModalProps) {
  const { messages } = useLanguage();
  const t = messages.login as Record<string, string> | undefined;
  const tSetting = messages.setting as Record<string, string> | undefined;
  const tCommon = messages.common as Record<string, string> | undefined;

  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [checking, setChecking] = useState(false);
  const [loginResult, setLoginResult] = useState<boolean | null>(null);
  const [loginError, setLoginError] = useState<string | null>(null);

  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [currentUserId, setCurrentUserId] = useState<string | null>(null);
  const [isValidating, setIsValidating] = useState(false);

  // 管理员相关状态
  const [isAdmin, setIsAdmin] = useState(false);
  const [showAdminModal, setShowAdminModal] = useState(false);

  const checkAuthStatus = async () => {
    setIsValidating(true);
    try {
      const checkRes = await fetch('/api/auth/check', {
        method: 'GET',
        credentials: 'include',
        headers: { 'Cache-Control': 'no-cache' },
      });
      if (checkRes.ok) {
        const meRes = await fetch('/api/auth/me', {
          method: 'GET',
          credentials: 'include',
          headers: { 'Cache-Control': 'no-cache' },
        });
        if (meRes.ok) {
          const data = (await meRes.json()) as { userid?: string };
          setIsLoggedIn(true);
          const uid = data.userid ?? null;
          setCurrentUserId(uid);

          // 拉取管理员角色信息
          try {
            const adminRes = await fetch('/wikiinsight/admin/me', {
              method: 'GET',
              credentials: 'include',
              headers: { 'Cache-Control': 'no-cache' },
            });
            if (adminRes.ok) {
              const adminData = (await adminRes.json()) as AdminMeResponse;
              setIsAdmin(Boolean(adminData.is_admin));
            } else {
              setIsAdmin(false);
            }
          } catch {
            setIsAdmin(false);
          }
        } else {
          setIsLoggedIn(false);
          setCurrentUserId(null);
          setIsAdmin(false);
        }
      } else {
        setIsLoggedIn(false);
        setCurrentUserId(null);
        setIsAdmin(false);
      }
    } catch (err) {
      console.error('Auth check failed:', err);
      setIsLoggedIn(false);
      setCurrentUserId(null);
      setIsAdmin(false);
    } finally {
      setIsValidating(false);
    }
  };

  const handleLogout = async () => {
    try {
      const res = await fetch('/api/auth/logout', { method: 'POST', credentials: 'include' });
      if (res.ok) {
        setIsLoggedIn(false);
        setCurrentUserId(null);
        resetAllStates();
        window.dispatchEvent(new CustomEvent('auth:updated'));
      }
    } catch (err) {
      console.error('Logout failed:', err);
    }
  };

  const resetAllStates = () => {
    setUsername('');
    setPassword('');
    setChecking(false);
    setLoginResult(null);
    setLoginError(null);
    setIsAdmin(false);
    setShowAdminModal(false);
  };

  useEffect(() => {
    if (isOpen) {
      checkAuthStatus();
    }
  }, [isOpen]);

  const handleClose = () => {
    resetAllStates();
    onClose();
  };

  const handleLogin = async () => {
    setChecking(true);
    setLoginResult(null);
    setLoginError(null);
    try {
      const { success, error } = await onLogin(username, password);
      setLoginResult(success);
      if (success) {
        await checkAuthStatus();
        window.dispatchEvent(new CustomEvent('auth:updated'));
      } else if (error) {
        setLoginError(error);
      }
    } catch (err: unknown) {
      setLoginResult(false);
      setLoginError(err instanceof Error ? err.message : 'Unexpected error');
    } finally {
      setChecking(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex min-h-screen items-center justify-center p-4 text-center bg-black/60 backdrop-blur-sm">
        <div className="relative transform overflow-hidden rounded-xl bg-gradient-to-br from-[var(--card-bg)] to-[var(--card-bg)]/95 text-left shadow-2xl transition-all duration-300 sm:my-8 sm:max-w-xl sm:w-full border border-[var(--border-color)]/20">
          <div className="flex items-center justify-between px-6 py-5 border-b border-[var(--border-color)]/30 bg-gradient-to-r from-[var(--background)]/50 to-transparent">
            <h3 className="text-xl font-semibold bg-gradient-to-r from-[var(--accent-primary)] to-[var(--accent-primary)]/80 bg-clip-text text-transparent">
              {t?.setting ?? tSetting?.title ?? 'Setting'}
            </h3>
            <button
              type="button"
              onClick={handleClose}
              className="text-sm px-3 py-1.5 rounded-lg border border-[var(--border-color)]/40 bg-[var(--background)]/20 text-[var(--foreground)]/70 hover:bg-[var(--background)]/40 hover:text-[var(--foreground)] hover:border-[var(--border-color)]/60 transition-all duration-200 hover:scale-105"
            >
              ✕
            </button>
          </div>

          <div className="p-6 space-y-6">
            <div className="space-y-5">
              <h4 className="text-lg font-semibold text-[var(--foreground)] border-b border-[var(--border-color)]/40 pb-3 flex items-center">
                <span className="w-2 h-2 bg-[var(--accent-primary)] rounded-full mr-3"></span>
                {tSetting?.accountConfig ?? '账号配置'}
              </h4>

              {isValidating ? (
                <div className="py-10 flex flex-col items-center justify-center space-y-3">
                  <div className="w-8 h-8 border-4 border-[var(--accent-primary)]/20 border-t-[var(--accent-primary)] rounded-full animate-spin"></div>
                  <p className="text-sm text-[var(--muted)]">{t?.checking ?? '正在校验登录状态...'}</p>
                </div>
              ) : isLoggedIn ? (
                <div className="bg-green-50/50 border border-green-200 rounded-xl p-5 flex items-center justify-between shadow-sm animate-in fade-in slide-in-from-top-2 duration-300">
                  <div className="flex items-center space-x-4">
                    <div className="w-12 h-12 bg-green-100 rounded-full flex items-center justify-center shadow-inner">
                      <FaUser className="text-green-600 text-xl" />
                    </div>
                    <div>
                      <div className="flex items-center space-x-2">
                        <span className="text-xs font-medium text-gray-500 uppercase tracking-wider">
                          {tSetting?.loginStatus ?? '登录状态'}
                        </span>
                        <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold bg-green-100 text-green-700 border border-green-200">
                          <span className="w-1.5 h-1.5 mr-1.5 rounded-full bg-green-500 animate-pulse"></span>
                          {tSetting?.safeLoggedIn ?? '已安全登录'}
                        </span>
                      </div>
                      <div className="mt-1">
                        <span className="text-base font-bold text-gray-800">当前账户：{currentUserId}</span>
                        <div className="mt-1 text-xs text-gray-600">
                          角色：{isAdmin ? '管理员' : '普通用户'}
                        </div>
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center space-x-3">
                    {isAdmin && (
                      <button
                        type="button"
                        onClick={() => setShowAdminModal(true)}
                        className="px-4 py-2 text-sm font-medium text-indigo-600 border border-indigo-200 hover:bg-indigo-50 hover:border-indigo-300 rounded-lg transition-all duration-200"
                      >
                        管理员配置
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={handleLogout}
                      className="px-4 py-2 text-sm font-medium text-red-600 border border-red-200 hover:bg-red-50 hover:border-red-300 rounded-lg transition-all duration-200 active:scale-95"
                    >
                      {t?.logout ?? '退出登录'}
                    </button>
                  </div>
                </div>
              ) : (
                <div className="space-y-4 animate-in fade-in duration-300">
                  <div className="space-y-2">
                    <label className="block text-sm font-medium text-[var(--muted)] mb-2">
                      {t?.username ?? 'Username'}
                    </label>
                    <input
                      type="text"
                      value={username}
                      onChange={(e) => setUsername(e.target.value)}
                      className="w-full px-4 py-3 border border-[var(--border-color)]/50 rounded-lg bg-[var(--input-bg)]/80 text-[var(--foreground)] focus:outline-none focus:ring-2 focus:ring-[var(--accent-primary)]/50 focus:border-[var(--accent-primary)] transition-all duration-200 text-sm shadow-sm hover:border-[var(--border-color)]/70"
                      placeholder={t?.username ?? '请输入用户名'}
                    />
                  </div>

                  <div className="space-y-2">
                    <label className="block text-sm font-medium text-[var(--muted)] mb-2">
                      {t?.password ?? 'Password'}
                    </label>
                    <input
                      type="password"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      className="w-full px-4 py-3 border border-[var(--border-color)]/50 rounded-lg bg-[var(--input-bg)]/80 text-[var(--foreground)] focus:outline-none focus:ring-2 focus:ring-[var(--accent-primary)]/50 focus:border-[var(--accent-primary)] transition-all duration-200 text-sm shadow-sm hover:border-[var(--border-color)]/70"
                      placeholder={t?.password ?? '请输入密码'}
                    />
                  </div>

                  {checking && (
                    <div className="mt-3 text-sm text-[var(--accent-primary)] flex items-center">
                      <div className="w-4 h-4 border-2 border-[var(--accent-primary)]/30 border-t-[var(--accent-primary)] rounded-full animate-spin mr-2"></div>
                      {tSetting?.checking ?? t?.checking ?? 'Checking...'}
                    </div>
                  )}

                  {loginResult !== null && !checking && (
                    <div
                      className={`mt-3 text-sm px-4 py-3 rounded-lg border ${
                        loginResult
                          ? 'text-green-600 bg-green-50 border-green-200'
                          : 'text-red-600 bg-red-50 border-red-200'
                      }`}
                    >
                      {loginResult ? (tSetting?.success ?? t?.success ?? 'Login successful!') : (loginError ?? tSetting?.failure ?? t?.failure ?? 'Login failed.')}
                    </div>
                  )}

                  <div className="flex items-center justify-end gap-3 pt-4">
                    <button
                      type="button"
                      onClick={handleLogin}
                      disabled={checking || !username || !password}
                      className="px-8 py-2.5 text-sm font-medium rounded-lg border border-transparent bg-gradient-to-r from-[var(--accent-primary)] to-[var(--accent-primary)]/90 text-white hover:from-[var(--accent-primary)]/90 hover:to-[var(--accent-primary)] transition-all duration-200 shadow-lg hover:shadow-xl disabled:opacity-50 disabled:cursor-not-allowed hover:scale-105 active:scale-95"
                    >
                      {checking ? (tSetting?.loggingIn ?? '正在登录...') : (tSetting?.loginNow ?? t?.login ?? '立即登录')}
                    </button>
                    <button
                      type="button"
                      onClick={handleClose}
                      className="px-6 py-2.5 text-sm font-medium rounded-lg border border-[var(--border-color)]/50 text-[var(--muted)] bg-[var(--background)]/30 hover:bg-[var(--background)]/50 hover:text-[var(--foreground)] hover:border-[var(--border-color)]/70 transition-all duration-200 hover:scale-105"
                    >
                      {tCommon?.close ?? '关闭'}
                    </button>
                  </div>
                </div>
              )}
            </div>

            {isLoggedIn && currentUserId && (
              <ModelConfigSection isLoggedIn={isLoggedIn} currentUserId={currentUserId} />
            )}
          </div>
        </div>
      </div>

      {/* 管理员配置：独立弹窗 */}
      <AdminConfigModal isOpen={showAdminModal && isAdmin} onClose={() => setShowAdminModal(false)} />
    </div>
  );
}
