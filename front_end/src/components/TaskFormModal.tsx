'use client';

/**
 * TaskFormModal — 新建 / 编辑任务弹窗。
 * 链路：首页加号或任务页编辑 → POST/PUT /wikiinsight/tasks。
 * 当前范围：名称、地址、描述、常驻 prompt、起始时间、daily_at 与 interval_minutes。
 */

import { useEffect, useState } from 'react';
import type { TaskSchedule, TaskSummary } from '@/types/home_cards';
import styles from './TaskFormModal.module.css';

export interface TaskFormModalProps {
  mode: 'create' | 'edit';
  initial?: TaskSummary | null;
  running?: boolean;
  onClose: () => void;
  onSaved: () => void;
}

function emptyUrls(urls?: string[]): string[] {
  return urls && urls.length > 0 ? [...urls] : [''];
}

export function TaskFormModal({
  mode,
  initial,
  running = false,
  onClose,
  onSaved,
}: TaskFormModalProps) {
  const [name, setName] = useState(initial?.name ?? '');
  const [urls, setUrls] = useState<string[]>(emptyUrls(initial?.urls));
  const [description, setDescription] = useState(initial?.description ?? '');
  const [prompt, setPrompt] = useState(initial?.prompt ?? '');
  const [startAt, setStartAt] = useState(
    initial?.start_at ? initial.start_at.slice(0, 16) : '',
  );
  const [scheduleMode, setScheduleMode] = useState<'daily_at' | 'interval_minutes'>(
    initial?.schedule?.mode === 'interval_minutes' ? 'interval_minutes' : 'daily_at',
  );
  const [dailyAt, setDailyAt] = useState(
    initial?.schedule && initial.schedule.mode === 'daily_at'
      ? initial.schedule.daily_at
      : '09:00',
  );
  const [intervalMinutes, setIntervalMinutes] = useState(
    initial?.schedule && initial.schedule.mode === 'interval_minutes'
      ? String(initial.schedule.interval_minutes)
      : '60',
  );
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const onKey = (ev: KeyboardEvent) => {
      if (ev.key === 'Escape' && !saving) onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose, saving]);

  const updateUrl = (index: number, value: string) => {
    setUrls((prev) => prev.map((item, i) => (i === index ? value : item)));
  };

  const buildSchedule = (): TaskSchedule => {
    if (scheduleMode === 'interval_minutes') {
      return { mode: 'interval_minutes', interval_minutes: Number(intervalMinutes) };
    }
    return { mode: 'daily_at', daily_at: dailyAt };
  };

  const submit = async () => {
    setError(null);
    const cleanUrls = urls.map((item) => item.trim()).filter(Boolean);
    if (!name.trim()) {
      setError('请填写名称');
      return;
    }
    if (cleanUrls.length === 0) {
      setError('至少填写一个 iCenter 地址');
      return;
    }
    if (mode === 'create' && !startAt) {
      setError('请填写起始时间');
      return;
    }
    setSaving(true);
    try {
      const schedule = buildSchedule();
      const payload =
        mode === 'create'
          ? {
              name: name.trim(),
              urls: cleanUrls,
              description,
              prompt,
              start_at: new Date(startAt).toISOString(),
              schedule,
            }
          : {
              name: name.trim(),
              urls: cleanUrls,
              description,
              prompt,
              schedule,
            };
      const url = mode === 'create' ? '/wikiinsight/tasks' : `/wikiinsight/tasks/${initial?.id}`;
      const res = await fetch(url, {
        method: mode === 'create' ? 'POST' : 'PUT',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = (await res.json().catch(() => ({}))) as { detail?: string };
      if (!res.ok) {
        setError(data.detail || `保存失败（${res.status}）`);
        return;
      }
      onSaved();
      onClose();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className={styles.overlay} role="presentation" onClick={() => !saving && onClose()}>
      <div
        className={styles.dialog}
        role="dialog"
        aria-modal="true"
        aria-label={mode === 'create' ? '新建任务' : '编辑任务'}
        onClick={(e) => e.stopPropagation()}
      >
        <div className={styles.header}>
          <h2>{mode === 'create' ? '新建任务' : '编辑任务'}</h2>
          <button type="button" onClick={onClose} disabled={saving} aria-label="关闭">
            ×
          </button>
        </div>
        <label className={styles.field}>
          名称
          <input value={name} onChange={(e) => setName(e.target.value)} disabled={saving || running} />
        </label>
        <div className={styles.field}>
          iCenter 地址
          {urls.map((url, index) => (
            <div key={index} className={styles.urlRow}>
              <input
                value={url}
                onChange={(e) => updateUrl(index, e.target.value)}
                disabled={saving || running}
                placeholder="https://i.zte.com.cn/..."
              />
              {urls.length > 1 && (
                <button
                  type="button"
                  onClick={() => setUrls((prev) => prev.filter((_, i) => i !== index))}
                  disabled={saving || running}
                >
                  删
                </button>
              )}
            </div>
          ))}
          <button
            type="button"
            onClick={() => setUrls((prev) => [...prev, ''])}
            disabled={saving || running}
          >
            + 再加一个地址
          </button>
        </div>
        <label className={styles.field}>
          任务描述
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            disabled={saving || running}
            rows={3}
          />
        </label>
        <label className={styles.field}>
          常驻 prompt
          <textarea
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            disabled={saving || running}
            rows={3}
          />
        </label>
        {mode === 'create' ? (
          <label className={styles.field}>
            起始时间
            <input
              type="datetime-local"
              value={startAt}
              onChange={(e) => setStartAt(e.target.value)}
              disabled={saving}
            />
          </label>
        ) : (
          <div className={styles.field}>
            起始时间
            <div className={styles.readonly}>{initial?.start_at || '—'}</div>
          </div>
        )}
        <label className={styles.field}>
          定时
          <select
            value={scheduleMode}
            onChange={(e) => setScheduleMode(e.target.value as 'daily_at' | 'interval_minutes')}
            disabled={saving || running}
          >
            <option value="daily_at">每天定点</option>
            <option value="interval_minutes">间隔分钟</option>
          </select>
        </label>
        {scheduleMode === 'daily_at' ? (
          <label className={styles.field}>
            每天
            <input
              type="time"
              value={dailyAt}
              onChange={(e) => setDailyAt(e.target.value)}
              disabled={saving || running}
            />
          </label>
        ) : (
          <label className={styles.field}>
            间隔分钟
            <input
              type="number"
              min={1}
              value={intervalMinutes}
              onChange={(e) => setIntervalMinutes(e.target.value)}
              disabled={saving || running}
            />
          </label>
        )}
        {error && <p className={styles.error}>{error}</p>}
        <div className={styles.actions}>
          <button type="button" onClick={onClose} disabled={saving}>
            取消
          </button>
          <button type="button" onClick={() => void submit()} disabled={saving || running}>
            {saving ? '保存中' : '保存'}
          </button>
        </div>
      </div>
    </div>
  );
}
