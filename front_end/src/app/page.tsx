'use client';

/**
 * 首页骨架：沿用卡片外壳与手册入口。任务卡片在后续业务阶段接入。
 */
import Link from 'next/link';
import { FaCog, FaWikipediaW } from 'react-icons/fa';
import { useLanguage } from '@/contexts/LanguageContext';
import { useSettings } from '@/contexts/SettingsContext';
import { version } from '@/utils/version';
import styles from './page.module.css';

export default function HomePage() {
  const { messages } = useLanguage();
  const { openSettings, authOk, checkedOnce } = useSettings();

  const t = (key: string): string => {
    const keys = key.split('.');
    let value: unknown = messages;
    for (const k of keys) {
      if (value && typeof value === 'object' && k in value) {
        value = (value as Record<string, unknown>)[k];
      } else {
        return key;
      }
    }
    return typeof value === 'string' ? value : key;
  };

  const loginMsg = messages.login as Record<string, string> | undefined;
  const settingLabel = loginMsg?.setting ?? '设置';
  const showWarning = checkedOnce && authOk === false;

  return (
    <div className={`${styles.page} paper-texture`}>
      <header className={styles.header}>
        <div className={styles.frame}>
          <div className={`${styles.headerCard} card-japanese shadow-custom`}>
            <div className={styles.headerInner}>
              <div className={styles.logoSection}>
                <div className={styles.logoIcon}>
                  <FaWikipediaW className={styles.logoIconSvg} />
                </div>
                <div>
                  <h1 className={styles.appName}>{t('common.appName')}</h1>
                  <p className={styles.tagline}>{t('common.tagline')}</p>
                </div>
              </div>

              <div className={styles.headerRight}>
                <Link href="/manual" className={styles.manualHeaderBtn}>
                  使用手册
                </Link>
              </div>
            </div>
          </div>
        </div>
      </header>

      <main className={styles.main}>
        <div className={styles.frame}>
          <div className={`${styles.mainCard} card-japanese shadow-custom`}>
            <div className={styles.mainInner}>
              <div className={styles.welcomeSection}>
                <div className={styles.welcomeHeader}>
                  <div className={styles.welcomeIcon}>
                    <FaWikipediaW className={styles.welcomeIconSvg} />
                  </div>
                  <div>
                    <h2 className={styles.welcomeTitle}>{t('home.welcome')}</h2>
                    <p className={styles.welcomeTagline}>{t('home.welcomeTagline')}</p>
                  </div>
                </div>
                <p className={styles.welcomeDescription}>{t('home.description')}</p>
                <p>
                  <Link href="/manual" className={styles.manualHeaderBtn}>
                    打开使用手册
                  </Link>
                </p>
              </div>
            </div>
          </div>
        </div>
      </main>

      <footer className={styles.footer}>
        <div className={styles.frame}>
          <div className={`${styles.footerCard} card-japanese shadow-custom`}>
            <div className={styles.footerLeft}>
              <span className={styles.footerText}>WikiInsight</span>
              <span className={styles.footerVersion}>v{version}</span>
            </div>
            <div className={styles.footerCenter}>
              {showWarning && <span className={styles.footerWarning}>未登录，请登录ZTE账号后使用</span>}
            </div>
            <div className={styles.footerRight}>
              <button
                type="button"
                onClick={openSettings}
                className={styles.footerIconBtn}
                title={settingLabel}
                aria-label="设置"
              >
                <FaCog />
              </button>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
