'use client';

import { createContext, useContext, useState, useCallback, useEffect, type ReactNode } from 'react';
import { SettingModal } from '@/components/SettingModal';

interface SettingsContextValue {
  isOpen: boolean;
  openSettings: () => void;
  closeSettings: () => void;
  authOk: boolean | null;
  checkedOnce: boolean;
}

const SettingsContext = createContext<SettingsContextValue | null>(null);

export function SettingsProvider({ children }: { children: ReactNode }) {
  const [isOpen, setIsOpen] = useState(false);
  const [authOk, setAuthOk] = useState<boolean | null>(null);
  const [checkedOnce, setCheckedOnce] = useState(false);

  const openSettings = useCallback(() => setIsOpen(true), []);
  const closeSettings = useCallback(() => setIsOpen(false), []);

  const handleLogin = useCallback(async (username: string, password: string) => {
    try {
      const res = await fetch('/api/auth/login', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ userid: username, password }),
      });
      const data = (await res.json().catch(() => ({}))) as { detail?: string; error?: string };
      if (res.ok) {
        return { success: true };
      }
      const msg = data.detail ?? data.error ?? `Login failed. Status: ${res.status}`;
      return { success: false, error: msg };
    } catch (e) {
      return { success: false, error: (e as Error).message };
    }
  }, []);

  useEffect(() => {
    const checkAuth = async () => {
      try {
        const res = await fetch('/api/auth/check', {
          method: 'GET',
          credentials: 'include',
          headers: { 'Cache-Control': 'no-store' },
        });
        const data = await res.json().catch(() => ({}));
        setAuthOk(Boolean((data as { ok?: boolean }).ok));
      } catch {
        setAuthOk(false);
      } finally {
        setCheckedOnce(true);
      }
    };

    checkAuth();

    const onAuthUpdated = () => {
      void checkAuth();
    };
    window.addEventListener('auth:updated', onAuthUpdated);
    return () => window.removeEventListener('auth:updated', onAuthUpdated);
  }, []);

  return (
    <SettingsContext.Provider
      value={{
        isOpen,
        openSettings,
        closeSettings,
        authOk,
        checkedOnce,
      }}
    >
      {children}
      <SettingModal
        isOpen={isOpen}
        onClose={closeSettings}
        onLogin={handleLogin}
      />
    </SettingsContext.Provider>
  );
}

export function useSettings() {
  const context = useContext(SettingsContext);
  if (!context) {
    throw new Error('useSettings must be used within a SettingsProvider');
  }
  return context;
}
