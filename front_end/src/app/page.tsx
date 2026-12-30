'use client';

/**
 * 首页卡片墙：按 GET /wikiinsight/home/cards 渲染手册、配置、任务与加号。
 * 配置卡和加号仅管理员可见。管理员 footer 在设置齿轮后出现用量图标。
 */
import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import dynamic from 'next/dynamic';
import { FaChartPie, FaCog, FaWikipediaW } from 'react-icons/fa';
import { useLanguage } from '@/contexts/LanguageContext';
import { useSettings } from '@/contexts/SettingsContext';
import { useAdmin } from '@/hooks/useAdmin';
import { TaskFormModal } from '@/components/TaskFormModal';
import { version } from '@/utils/version';
import type { HomeCardItem, HomeCardsResponse } from '@/types/home_cards';
import styles from './page.module.css';

const UsageAuditModal = dynamic(
  () => import('@/components/UsageAuditModal').then((m) => m.UsageAuditModal),
  { ssr: false },
);

function statusLabel(status?: string | null): string {
  if (status === 'running') return '运行中';
  if (status === 'failed') return '失败';
  if (status === 'canceled') return '已停止';
  return '空闲';
}

function formatTime(value?: string | null): string {
  if (!value) return '尚未运行';
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return value;
  return d.toLocaleString();
}

export default function HomePage() {
  const { messages } = useLanguage();
  const { openSettings, authOk, checkedOnce } = useSettings();
  const { isAdmin, checked } = useAdmin();
  const [cards, setCards] = useState<HomeCardItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [usageOpen, setUsageOpen] = useState(false);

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
  const loggedIn = authOk === true;

  const loadCards = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch('/wikiinsight/home/cards', {
        credentials: 'include',
        headers: { 'Cache-Control': 'no-store' },
      });
      if (!res.ok) {
        setError(`加载任务失败（${res.status}）`);
        setCards([]);
        return;
      }
      const data = (await res.json()) as HomeCardsResponse;
      setCards(data.items ?? []);
    } catch (e) {
      setError((e as Error).message || '加载任务失败');
      setCards([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadCards();
    const onAuthUpdated = () => {
      void loadCards();
    };
    window.addEventListener('auth:updated', onAuthUpdated);
    return () => window.removeEventListener('auth:updated', onAuthUpdated);
  }, [loadCards]);

  const renderCard = (card: HomeCardItem) => {
    if (card.kind === 'manual') {
      return (
        <Link key={card.id} href={card.href || '/manual'} className={styles.taskCard}>
          <div className={styles.taskCardTitle}>{card.title}</div>
          <div className={styles.taskCardMeta}>打开手册</div>
        </Link>
      );
    }
    if (card.kind === 'config') {
      if (!isAdmin) return null;
      return (
        <button
          key={card.id}
          type="button"
          className={styles.taskCard}
          onClick={openSettings}
        >
          <div className={styles.taskCardTitle}>{card.title}</div>
          <div className={styles.taskCardMeta}>打开设置</div>
        </button>
      );
    }
    if (card.kind === 'task') {
      return (
        <Link key={card.id} href={card.href || `/tasks/${card.id}`} className={styles.taskCard}>
          <div className={styles.taskCardTitle}>{card.title}</div>
          <div className={styles.taskCardMeta}>
            状态：{statusLabel(card.status)}
            {' · '}
            定时：{card.schedule_enabled ? '已启动' : '未启动'}
          </div>
          <div className={styles.taskCardMeta}>上次运行：{formatTime(card.last_run_started_at)}</div>
          <div className={styles.taskCardMeta}>
            最新报告：{card.latest_report_path || '尚无报告'}
          </div>
        </Link>
      );
    }
    if (!isAdmin) return null;
    return (
      <button
        key={card.id}
        type="button"
        className={`${styles.taskCard} ${styles.addCard}`}
        disabled={loading || !loggedIn}
        onClick={() => setCreateOpen(true)}
      >
        <div className={styles.taskCardTitle}>+ {card.title}</div>
        <div className={styles.taskCardMeta}>保存后出现在加号前</div>
      </button>
    );
  };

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
              <div className={styles.sectionHeader}>
                <div className={styles.sectionIcon}>
                  <FaWikipediaW className={styles.sectionIconSvg} />
                </div>
                <div>
                  <h2 className={styles.sectionTitle}>{t('home.welcome')}</h2>
                  <p className={styles.sectionSubtitle}>{t('home.welcomeTagline')}</p>
                </div>
              </div>
              {(loading || !checked) && <p className={styles.cardsStatus}>加载任务…</p>}
              {error && <p className={styles.cardsError}>{error}</p>}
              {!loading && checked && !error && (
                <div className={styles.cardGrid}>{cards.map(renderCard)}</div>
              )}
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
              {checked && isAdmin && (
                <button
                  type="button"
                  onClick={() => setUsageOpen(true)}
                  className={styles.footerIconBtn}
                  title="用量审计"
                  aria-label="用量审计"
                >
                  <FaChartPie />
                </button>
              )}
            </div>
          </div>
        </div>
      </footer>

      {createOpen && (
        <TaskFormModal
          mode="create"
          onClose={() => setCreateOpen(false)}
          onSaved={() => {
            void loadCards();
          }}
        />
      )}
      {usageOpen && <UsageAuditModal onClose={() => setUsageOpen(false)} />}
    </div>
  );
}
