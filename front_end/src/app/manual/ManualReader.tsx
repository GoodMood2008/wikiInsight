'use client';

/**
 * 使用手册阅读面。
 * 链路：/manual → 左栏一级章 + 右栏 Markdown。
 */
import { useEffect, useMemo, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import Markdown from '@/components/markdown/Markdown';
import {
  chapterMarkdown,
  resolveChapterId,
  visibleChapters,
  type UserManualBundle,
} from '@/lib/userManual';
import styles from './manual.module.css';

export default function ManualReader({ bundle }: { bundle: UserManualBundle }) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const requested = searchParams.get('chapter');
  const chapters = useMemo(
    () => visibleChapters(bundle.nav),
    [bundle.nav],
  );
  const chapterId = resolveChapterId(bundle.nav, requested);
  const markdown = chapterMarkdown(bundle, chapterId);

  useEffect(() => {
    if (requested && requested !== chapterId) {
      router.replace(`/manual?chapter=${chapterId}`);
    }
  }, [requested, chapterId, router]);

  const goBack = () => {
    router.push('/');
  };

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <button type="button" className={styles.backBtn} onClick={goBack}>
          ← 返回首页
        </button>
        <h1 className={styles.title}>使用手册</h1>
      </header>
      <div className={styles.body}>
        <nav className={styles.nav} aria-label="手册目录">
          {chapters.map((chapter) => (
            <div key={chapter.id} className={styles.navGroup}>
              <button
                type="button"
                className={`${styles.navBtn} ${
                  chapter.id === chapterId ? styles.navBtnActive : ''
                }`}
                onClick={() => router.push(`/manual?chapter=${chapter.id}`)}
              >
                {chapter.title}
              </button>
              {(chapter.children ?? []).map((child) => (
                <button
                  key={child.id}
                  type="button"
                  className={`${styles.navBtn} ${styles.navChild} ${
                    child.id === chapterId ? styles.navBtnActive : ''
                  }`}
                  onClick={() => router.push(`/manual?chapter=${child.id}`)}
                >
                  {child.title}
                </button>
              ))}
            </div>
          ))}
        </nav>
        <article className={styles.article}>
          <Markdown content={markdown} />
        </article>
      </div>
    </div>
  );
}
