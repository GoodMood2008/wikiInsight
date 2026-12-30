'use client';
/**
 * 使用手册与首页共用的 LanguageContext（静态 messages）
 */
import { createContext, useContext, useState, useEffect, useCallback, type ReactNode } from 'react';
import { locales, defaultLocale, getMessages, type Locale } from '@/i18n';

export type Messages = Record<string, unknown>;

type LanguageContextType = {
  language: string;
  setLanguage: (lang: string) => void;
  messages: Messages;
  supportedLanguages: Record<string, string>;
};

const LanguageContext = createContext<LanguageContextType | undefined>(undefined);

const SUPPORTED_LABELS: Record<string, string> = {
  en: 'English',
  zh: '中文',
};

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [language, setLanguageState] = useState<string>(defaultLocale);
  const [messages, setMessages] = useState<Messages>({});
  const [isLoading, setIsLoading] = useState(true);

  const loadMessages = useCallback(async (locale: string) => {
    const msgs = await getMessages(locale);
    setMessages(msgs);
    if (typeof document !== 'undefined') {
      document.documentElement.lang = locale;
    }
  }, []);

  useEffect(() => {
    const stored = typeof window !== 'undefined' ? localStorage.getItem('language') : null;
    const lang = stored && locales.includes(stored as Locale) ? stored : defaultLocale;
    setLanguageState(lang);
    getMessages(lang).then((msgs) => {
      setMessages(msgs);
      if (typeof document !== 'undefined') document.documentElement.lang = lang;
    }).finally(() => setIsLoading(false));
  }, []);

  const setLanguage = useCallback(async (lang: string) => {
    const valid = locales.includes(lang as Locale) ? lang : defaultLocale;
    await loadMessages(valid);
    setLanguageState(valid);
    if (typeof window !== 'undefined') localStorage.setItem('language', valid);
  }, [loadMessages]);

  const supportedLanguages = locales.reduce<Record<string, string>>((acc, l) => {
    acc[l] = SUPPORTED_LABELS[l] ?? l;
    return acc;
  }, {});

  if (isLoading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh' }}>
        <p>{defaultLocale === 'en' ? 'Loading...' : '加载中...'}</p>
      </div>
    );
  }

  return (
    <LanguageContext.Provider value={{ language, setLanguage, messages, supportedLanguages }}>
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  const ctx = useContext(LanguageContext);
  if (ctx === undefined) throw new Error('useLanguage must be used within LanguageProvider');
  return ctx;
}
