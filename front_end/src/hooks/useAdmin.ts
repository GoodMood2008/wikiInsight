/**
 * useAdmin — 登录后查询当前用户是否管理员。
 * 链路位置：首页 footer 用量图标 → 本 hook → GET /wikiinsight/admin/me。
 */
'use client';

import { useEffect, useState } from 'react';

export function useAdmin() {
  const [isAdmin, setIsAdmin] = useState(false);
  const [checked, setChecked] = useState(false);

  useEffect(() => {
    let cancelled = false;
    let seq = 0;
    const check = async () => {
      const my = ++seq;
      try {
        const r = await fetch('/wikiinsight/admin/me', { credentials: 'include' });
        if (r.ok) {
          const j = (await r.json()) as { is_admin?: boolean };
          if (!cancelled && my === seq) setIsAdmin(Boolean(j.is_admin));
        } else if (!cancelled && my === seq) {
          setIsAdmin(false);
        }
      } catch {
        if (!cancelled && my === seq) setIsAdmin(false);
      } finally {
        if (!cancelled && my === seq) setChecked(true);
      }
    };

    void check();

    const onAuthUpdated = () => {
      if (cancelled) return;
      setIsAdmin(false);
      void check();
    };
    window.addEventListener('auth:updated', onAuthUpdated);
    return () => {
      cancelled = true;
      window.removeEventListener('auth:updated', onAuthUpdated);
    };
  }, []);

  return { isAdmin, checked };
}
