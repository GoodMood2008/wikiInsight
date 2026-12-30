'use client';

/**
 * UsageAuditModal — 用量审计弹窗薄壳。
 * 链路：首页 footer 用量图标 → SDK UsageAuditPanel → /api/usage-audit/*。
 * 当前范围：遮罩与容器；列表与详情由 SDK 提供。
 */

import { useEffect, useMemo } from 'react';
import { createHttpUsageAuditClient, UsageAuditPanel } from 'langchain_agentx_stream_ui';

import styles from './UsageAuditModal.module.css';

export interface UsageAuditModalProps {
  onClose: () => void;
}

export function UsageAuditModal({ onClose }: UsageAuditModalProps) {
  const client = useMemo(() => createHttpUsageAuditClient(), []);

  useEffect(() => {
    const onKey = (ev: KeyboardEvent) => {
      if (ev.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  return (
    <div className={styles.overlay} role="presentation" onClick={onClose}>
      <div
        className={styles.dialog}
        role="dialog"
        aria-modal="true"
        aria-label="用量审计"
        onClick={(e) => e.stopPropagation()}
      >
        <UsageAuditPanel client={client} onClose={onClose} />
      </div>
    </div>
  );
}
