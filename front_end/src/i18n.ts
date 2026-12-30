/**
 * WikiInsight i18n 配置（静态 messages）
 * 文案见 messages/{locale}.json
 */
export const locales = ['en', 'zh'] as const;
export type Locale = (typeof locales)[number];

export const defaultLocale: Locale = 'en';

export async function getMessages(locale: string): Promise<Record<string, unknown>> {
  const safeLocale = locales.includes(locale as Locale) ? locale : defaultLocale;
  const mod = await import(`./messages/${safeLocale}.json`);
  return mod.default as Record<string, unknown>;
}
