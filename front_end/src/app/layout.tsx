import type { Metadata } from 'next';
import './globals.css';
import { ThemeProvider } from 'next-themes';
import { LanguageProvider } from '@/contexts/LanguageContext';
import { SettingsProvider } from '@/contexts/SettingsContext';
import localFont from 'next/font/local';

const geistMono = localFont({
  src: '../../public/fonts/GeistMono-Regular.ttf',
  variable: '--font-geist-mono',
  display: 'swap',
});

const notoSansJP = localFont({
  src: '../../public/fonts/NotoSansJP-VariableFont_wght.ttf',
  variable: '--font-geist-sans',
  display: 'swap',
  weight: '400 700',
});

const notoSerifJP = localFont({
  src: '../../public/fonts/NotoSerifJP-VariableFont_wght.ttf',
  variable: '--font-serif-jp',
  display: 'swap',
  weight: '400 700',
});

export const metadata: Metadata = {
  title: 'WikiInsight',
  description: 'WikiInsight UI',
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh" suppressHydrationWarning>
      <body
        className={`${notoSansJP.variable} ${notoSerifJP.variable} ${geistMono.variable} antialiased`}
      >
        <ThemeProvider attribute="data-theme" defaultTheme="system" enableSystem>
          <LanguageProvider>
            <SettingsProvider>{children}</SettingsProvider>
          </LanguageProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
