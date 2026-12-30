'use client';

/**
 * 任务目录页：左树右文、状态弹窗。立即运行、定时启停、编辑删除仅管理员可见。
 * 链路：首页任务卡 → /tasks/{id} → GET tree/file/status；写操作走运行控制接口。
 */
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import Link from 'next/link';
import { useParams, useRouter } from 'next/navigation';
import { TaskFormModal } from '@/components/TaskFormModal';
import { useAdmin } from '@/hooks/useAdmin';
import type { TaskSummary } from '@/types/home_cards';
import styles from './task.module.css';

type TreeNode = {
  name: string;
  path: string;
  type: 'dir' | 'file';
  children?: TreeNode[];
};

type TaskStatus = {
  task_id: string;
  status: string;
  phase?: string | null;
  heartbeat_at?: string | null;
  heartbeat_stale?: boolean;
  progress?: { found?: number; downloaded?: number; compiled?: number; failed?: number } | null;
  schedule_enabled: boolean;
  window_start?: string | null;
  last_run_status?: string | null;
  last_success_started_at?: string | null;
  last_error?: string | null;
  latest_report_path?: string | null;
  last_run_path?: string | null;
  last_run_started_at?: string | null;
};

function statusLabel(status?: string | null): string {
  if (status === 'running') return '运行中';
  if (status === 'failed') return '失败';
  if (status === 'canceled') return '已停止';
  return '空闲';
}

async function readError(res: Response): Promise<string> {
  const data = (await res.json().catch(() => ({}))) as { detail?: string };
  return data.detail || `请求失败（${res.status}）`;
}

function TreeView({
  nodes,
  onOpen,
  selected,
}: {
  nodes: TreeNode[];
  onOpen: (path: string) => void;
  selected: string | null;
}) {
  return (
    <ul className={styles.treeList}>
      {nodes.map((node) => (
        <li key={node.path}>
          {node.type === 'dir' ? (
            <details open>
              <summary>{node.name}/</summary>
              <TreeView nodes={node.children || []} onOpen={onOpen} selected={selected} />
            </details>
          ) : (
            <button
              type="button"
              className={selected === node.path ? styles.fileActive : styles.fileBtn}
              onClick={() => onOpen(node.path)}
            >
              {node.name}
            </button>
          )}
        </li>
      ))}
    </ul>
  );
}

export default function TaskPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const { isAdmin, checked } = useAdmin();
  const taskId = params.id;
  const [task, setTask] = useState<TaskSummary | null>(null);
  const [tree, setTree] = useState<TreeNode[]>([]);
  const [status, setStatus] = useState<TaskStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [editOpen, setEditOpen] = useState(false);
  const [statusOpen, setStatusOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [selectedPath, setSelectedPath] = useState<string | null>(null);
  const [fileContent, setFileContent] = useState<string>('');
  const [fileLoading, setFileLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const cancelDeleteRef = useRef<HTMLButtonElement | null>(null);

  const running = (status?.status || task?.status) === 'running';

  const loadTask = useCallback(async () => {
    const res = await fetch(`/wikiinsight/tasks/${taskId}`, { credentials: 'include' });
    if (!res.ok) {
      throw new Error(await readError(res));
    }
    const data = (await res.json()) as TaskSummary;
    setTask(data);
    return data;
  }, [taskId]);

  const loadTree = useCallback(async () => {
    const res = await fetch(`/wikiinsight/tasks/${taskId}/tree`, { credentials: 'include' });
    if (!res.ok) {
      throw new Error(await readError(res));
    }
    const data = (await res.json()) as { nodes?: TreeNode[] };
    setTree(data.nodes || []);
  }, [taskId]);

  const loadStatus = useCallback(async () => {
    const res = await fetch(`/wikiinsight/tasks/${taskId}/status`, { credentials: 'include' });
    if (!res.ok) {
      throw new Error(await readError(res));
    }
    const data = (await res.json()) as TaskStatus;
    setStatus(data);
    return data;
  }, [taskId]);

  const loadAll = useCallback(async (silent = false) => {
    if (!silent) {
      setLoading(true);
    }
    setError(null);
    try {
      await loadTask();
      await Promise.all([loadTree(), loadStatus()]);
    } catch (e) {
      const message = (e as Error).message;
      setError(message === '未登录' ? '未登录，请登录ZTE账号后使用' : message);
      setTask(null);
    } finally {
      setLoading(false);
    }
  }, [loadTask, loadTree, loadStatus]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  useEffect(() => {
    if (!running) return undefined;
    const statusTimer = window.setInterval(() => {
      void loadStatus().catch(() => undefined);
      void loadTask().catch(() => undefined);
    }, 3000);
    const treeTimer = window.setInterval(() => {
      void loadTree().catch(() => undefined);
    }, 9000);
    return () => {
      window.clearInterval(statusTimer);
      window.clearInterval(treeTimer);
    };
  }, [running, loadStatus, loadTask, loadTree]);

  useEffect(() => {
    const onKey = (ev: KeyboardEvent) => {
      if (ev.key !== 'Escape') return;
      if (statusOpen) setStatusOpen(false);
      if (deleteOpen) setDeleteOpen(false);
      if (drawerOpen) setDrawerOpen(false);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [statusOpen, deleteOpen, drawerOpen]);

  useEffect(() => {
    if (deleteOpen) {
      cancelDeleteRef.current?.focus();
    }
  }, [deleteOpen]);

  const openFile = async (path: string) => {
    setSelectedPath(path);
    setFileLoading(true);
    setDrawerOpen(false);
    try {
      const res = await fetch(
        `/wikiinsight/tasks/${taskId}/file?path=${encodeURIComponent(path)}`,
        { credentials: 'include' },
      );
      if (!res.ok) {
        setFileContent(await readError(res));
        return;
      }
      const data = (await res.json()) as { content?: string };
      setFileContent(data.content || '');
    } catch (e) {
      setFileContent((e as Error).message);
    } finally {
      setFileLoading(false);
    }
  };

  const postAction = async (path: string) => {
    setBusy(true);
    setActionError(null);
    try {
      const res = await fetch(path, { method: 'POST', credentials: 'include' });
      if (!res.ok) {
        setActionError(await readError(res));
        return false;
      }
      if (path.endsWith('/run')) {
        const data = (await res.json().catch(() => ({}))) as { status?: string };
        if (data.status === 'running') {
          setStatus((prev) => ({
            task_id: taskId,
            schedule_enabled: Boolean(prev?.schedule_enabled ?? task?.schedule_enabled),
            ...(prev || {}),
            status: 'running',
          }));
        }
      }
      await loadAll(true);
      return true;
    } catch (e) {
      setActionError((e as Error).message);
      return false;
    } finally {
      setBusy(false);
    }
  };

  const confirmDelete = async () => {
    setBusy(true);
    setActionError(null);
    try {
      const res = await fetch(`/wikiinsight/tasks/${taskId}`, {
        method: 'DELETE',
        credentials: 'include',
      });
      if (!res.ok) {
        setActionError(await readError(res));
        return;
      }
      router.push('/');
    } catch (e) {
      setActionError((e as Error).message);
    } finally {
      setBusy(false);
      setDeleteOpen(false);
    }
  };

  const scheduleEnabled = Boolean(status?.schedule_enabled ?? task?.schedule_enabled);
  const headerStatus = statusLabel(status?.status || task?.status);

  const progressText = useMemo(() => {
    const progress = status?.progress;
    if (!progress) return '—';
    return `发现 ${progress.found ?? 0} · 下载 ${progress.downloaded ?? 0} · 编译 ${progress.compiled ?? 0} · 失败 ${progress.failed ?? 0}`;
  }, [status]);

  return (
    <div className={`${styles.page} paper-texture`}>
      <div className={styles.header}>
        <Link href="/" className={styles.back}>
          返回首页
        </Link>
        <div className={styles.actions}>
          <button
            type="button"
            className={styles.treeToggle}
            onClick={() => setDrawerOpen(true)}
          >
            目录
          </button>
          <button
            type="button"
            disabled={!task}
            onClick={() => {
              setStatusOpen(true);
              void loadStatus().catch((e: Error) => setActionError(e.message));
            }}
          >
            状态：{headerStatus}
          </button>
          {checked && isAdmin && (
            <>
              <button
                type="button"
                disabled={busy || running || !task}
                onClick={() => void postAction(`/wikiinsight/tasks/${taskId}/run`)}
              >
                {running ? '运行中' : '立即运行'}
              </button>
              <button
                type="button"
                disabled={busy || !task}
                onClick={() =>
                  void postAction(
                    scheduleEnabled
                      ? `/wikiinsight/tasks/${taskId}/schedule/stop`
                      : `/wikiinsight/tasks/${taskId}/schedule/start`,
                  )
                }
              >
                {scheduleEnabled ? '停止定时' : '启动定时'}
              </button>
              {running && (
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void postAction(`/wikiinsight/tasks/${taskId}/stop`)}
                >
                  停止本轮
                </button>
              )}
              <button
                type="button"
                disabled={busy || running || !task}
                onClick={() => setEditOpen(true)}
              >
                编辑
              </button>
              <button
                type="button"
                disabled={busy || running || !task}
                onClick={() => setDeleteOpen(true)}
              >
                删除
              </button>
            </>
          )}
        </div>
      </div>
      {loading && <p>加载任务…</p>}
      {error && <p className={styles.error}>{error}</p>}
      {actionError && <p className={styles.error}>{actionError}</p>}
      {task && (
        <>
          <h1 className={styles.title}>{task.name}</h1>
          <div className={styles.layout}>
            <aside className={`${styles.treePane} ${drawerOpen ? styles.treePaneOpen : ''}`}>
              <div className={styles.treeHead}>
                <strong>目录</strong>
                <button type="button" className={styles.treeToggle} onClick={() => setDrawerOpen(false)}>
                  关闭
                </button>
              </div>
              {tree.length === 0 ? <p className={styles.hint}>目录为空</p> : (
                <TreeView nodes={tree} onOpen={(path) => void openFile(path)} selected={selectedPath} />
              )}
            </aside>
            <section className={styles.preview}>
              {fileLoading && <p>读取文件…</p>}
              {!fileLoading && !selectedPath && <p className={styles.hint}>选择左侧文件查看内容</p>}
              {!fileLoading && selectedPath && (
                <>
                  <div className={styles.previewPath}>{selectedPath}</div>
                  <pre className={styles.previewBody}>{fileContent}</pre>
                </>
              )}
            </section>
          </div>
        </>
      )}
      {statusOpen && (
        <div className={styles.overlay} role="presentation" onClick={() => setStatusOpen(false)}>
          <div
            className={styles.dialog}
            role="dialog"
            aria-modal="true"
            aria-label="当前看板"
            onClick={(e) => e.stopPropagation()}
          >
            <h2>当前看板</h2>
            {status?.heartbeat_stale && <p className={styles.error}>心跳超过 5 分钟未更新，可能已中断</p>}
            <p>定时：{scheduleEnabled ? '已启动' : '未启动'}</p>
            <p>状态：{statusLabel(status?.status)}</p>
            <p>最近一轮：{status?.last_run_status || '—'}</p>
            <p>阶段：{status?.phase || '—'}</p>
            <p>心跳：{status?.heartbeat_at || '—'}</p>
            <p>进度：{progressText}</p>
            <p>窗口起点：{status?.window_start || '—'}</p>
            <p>失败原因：{status?.last_error || '—'}</p>
            <p>最近报告：{status?.latest_report_path || '—'}</p>
            <p>最近轮次：{status?.last_run_path || '—'}</p>
            <button type="button" onClick={() => setStatusOpen(false)}>
              关闭
            </button>
          </div>
        </div>
      )}
      {isAdmin && deleteOpen && (
        <div className={styles.overlay} role="presentation" onClick={() => setDeleteOpen(false)}>
          <div
            className={styles.dialog}
            role="dialog"
            aria-modal="true"
            aria-label="删除确认"
            onClick={(e) => e.stopPropagation()}
          >
            <p>确认删除该任务？目录会一并去掉。</p>
            <div className={styles.dialogActions}>
              <button
                ref={cancelDeleteRef}
                type="button"
                onClick={() => setDeleteOpen(false)}
              >
                取消
              </button>
              <button type="button" disabled={busy} onClick={() => void confirmDelete()}>
                确认删除
              </button>
            </div>
          </div>
        </div>
      )}
      {isAdmin && editOpen && task && (
        <TaskFormModal
          mode="edit"
          initial={task}
          running={running}
          onClose={() => setEditOpen(false)}
          onSaved={() => {
            void loadAll(true);
            if (selectedPath === 'task.yml') {
              void openFile('task.yml');
            }
          }}
        />
      )}
    </div>
  );
}
