/**
 * 任务目录页：空态、运行中、失败看板、立即运行与启动定时失败提示。
 */
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';

const push = vi.fn();

vi.mock('next/navigation', () => ({
  useParams: () => ({ id: 'task-1' }),
  useRouter: () => ({ push }),
}));

const adminState = { isAdmin: true, checked: true };

vi.mock('@/hooks/useAdmin', () => ({
  useAdmin: () => adminState,
}));

import TaskPage from './page';

const idleTask = {
  id: 'task-1',
  owner_user_id: 'u1',
  name: '发布跟踪',
  urls: ['https://i.zte.com.cn/#/space/abc'],
  description: '给人看',
  prompt: '只写发布',
  start_at: '2026-12-01T00:00:00+00:00',
  schedule: { mode: 'daily_at', daily_at: '09:00' },
  schedule_enabled: false,
  status: 'idle',
};

function jsonResponse(body: unknown, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  };
}

function mockFetch(handler: (url: string, init?: RequestInit) => unknown) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: RequestInfo, init?: RequestInit) => {
      const url = String(input);
      return handler(url, init);
    }),
  );
}

describe('TaskPage', () => {
  beforeEach(() => {
    push.mockReset();
    adminState.isAdmin = true;
    adminState.checked = true;
  });

  it('shows empty preview and directory tree', async () => {
    mockFetch((url) => {
      if (url.endsWith('/tree')) {
        return jsonResponse({
          nodes: [
            { name: 'task.yml', path: 'task.yml', type: 'file' },
            { name: 'wiki', path: 'wiki', type: 'dir', children: [] },
          ],
        });
      }
      if (url.endsWith('/status')) {
        return jsonResponse({
          status: 'idle',
          schedule_enabled: false,
          heartbeat_stale: false,
        });
      }
      return jsonResponse(idleTask);
    });
    render(<TaskPage />);
    await waitFor(() => {
      expect(screen.getByText('发布跟踪')).toBeInTheDocument();
    });
    expect(screen.getByText('选择左侧文件查看内容')).toBeInTheDocument();
    expect(screen.getByText('task.yml')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '启动定时' })).toBeInTheDocument();
  });

  it('shows stop button while running and failed dashboard', async () => {
    mockFetch((url) => {
      if (url.endsWith('/tree')) {
        return jsonResponse({ nodes: [] });
      }
      if (url.endsWith('/status')) {
        return jsonResponse({
          status: 'running',
          phase: 'compile',
          heartbeat_at: '2026-12-30T01:00:00+00:00',
          heartbeat_stale: false,
          schedule_enabled: false,
          last_run_status: null,
          progress: { found: 2, downloaded: 2, compiled: 1, failed: 0 },
        });
      }
      return jsonResponse({ ...idleTask, status: 'running' });
    });
    render(<TaskPage />);
    await waitFor(() => {
      expect(screen.getByRole('button', { name: '停止本轮' })).toBeInTheDocument();
    });
    expect(screen.getByRole('button', { name: '运行中' })).toBeDisabled();
  });

  it('shows stop button after run is accepted as running', async () => {
    let currentStatus = 'idle';
    mockFetch((url, init) => {
      if (url.endsWith('/run') && init?.method === 'POST') {
        currentStatus = 'running';
        return jsonResponse({ accepted: true, task_id: 'task-1', status: 'running' });
      }
      if (url.endsWith('/tree')) {
        return jsonResponse({ nodes: [] });
      }
      if (url.endsWith('/status')) {
        return jsonResponse({
          status: currentStatus,
          schedule_enabled: false,
          heartbeat_stale: false,
        });
      }
      return jsonResponse({ ...idleTask, status: currentStatus });
    });
    render(<TaskPage />);
    await waitFor(() => {
      expect(screen.getByRole('button', { name: '立即运行' })).toBeInTheDocument();
    });
    await userEvent.click(screen.getByRole('button', { name: '立即运行' }));
    await waitFor(() => {
      expect(screen.getByRole('button', { name: '停止本轮' })).toBeInTheDocument();
    });
  });

  it('shows login hint when task load is unauthenticated', async () => {
    mockFetch(() => jsonResponse({ detail: '未登录' }, 401));
    render(<TaskPage />);
    await waitFor(() => {
      expect(screen.getByText('未登录，请登录ZTE账号后使用')).toBeInTheDocument();
    });
    expect(screen.getByRole('button', { name: /状态：/ })).toBeDisabled();
  });

  it('keeps start-schedule label when start check fails', async () => {
    mockFetch((url, init) => {
      if (url.endsWith('/schedule/start') && init?.method === 'POST') {
        return jsonResponse({ detail: '没有可用模型，请先在配置管理里配模型' }, 400);
      }
      if (url.endsWith('/tree')) {
        return jsonResponse({ nodes: [] });
      }
      if (url.endsWith('/status')) {
        return jsonResponse({ status: 'idle', schedule_enabled: false });
      }
      return jsonResponse(idleTask);
    });
    render(<TaskPage />);
    await waitFor(() => {
      expect(screen.getByRole('button', { name: '启动定时' })).toBeInTheDocument();
    });
    await userEvent.click(screen.getByRole('button', { name: '启动定时' }));
    await waitFor(() => {
      expect(screen.getByText('没有可用模型，请先在配置管理里配模型')).toBeInTheDocument();
    });
    expect(screen.getByRole('button', { name: '启动定时' })).toBeInTheDocument();
  });

  it('shows run failure without changing idle actions', async () => {
    mockFetch((url, init) => {
      if (url.endsWith('/run') && init?.method === 'POST') {
        return jsonResponse({ detail: '登录不了，请重新登录' }, 400);
      }
      if (url.endsWith('/tree')) {
        return jsonResponse({ nodes: [] });
      }
      if (url.endsWith('/status')) {
        return jsonResponse({
          status: 'failed',
          last_run_status: 'failed',
          last_error: '下载失败',
          schedule_enabled: false,
        });
      }
      return jsonResponse({ ...idleTask, status: 'failed' });
    });
    render(<TaskPage />);
    await waitFor(() => {
      expect(screen.getByRole('button', { name: '立即运行' })).toBeInTheDocument();
    });
    await userEvent.click(screen.getByRole('button', { name: '立即运行' }));
    await waitFor(() => {
      expect(screen.getByText('登录不了，请重新登录')).toBeInTheDocument();
    });
  });

  it('hides operate buttons for a regular user', async () => {
    adminState.isAdmin = false;
    mockFetch((url) => {
      if (url.endsWith('/tree')) {
        return jsonResponse({ nodes: [] });
      }
      if (url.endsWith('/status')) {
        return jsonResponse({ status: 'idle', schedule_enabled: false });
      }
      return jsonResponse(idleTask);
    });
    render(<TaskPage />);
    await waitFor(() => {
      expect(screen.getByText('发布跟踪')).toBeInTheDocument();
    });
    expect(screen.getByRole('button', { name: /状态：/ })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: '立即运行' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: '启动定时' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: '编辑' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: '删除' })).not.toBeInTheDocument();
  });
});
