/**
 * 使用手册阅读页。
 * 正文 SSOT 在 content/user-manual。
 */
import { Suspense } from 'react';
import { loadUserManual } from '@/lib/userManualLoad';
import ManualReader from './ManualReader';

export default function ManualPage() {
  const bundle = loadUserManual();
  return (
    <Suspense fallback={<div style={{ background: 'var(--background)', minHeight: '100vh' }} />}>
      <ManualReader bundle={bundle} />
    </Suspense>
  );
}
