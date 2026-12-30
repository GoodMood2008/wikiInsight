/**
 * 首页卡片墙：未登录不展示任务与加号；用量图标仅管理员可见。
 */
import { render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

const settingsState = {
  openSettings: vi.fn(),
  authOk: false as boolean | null,
  checkedOnce: true,
};

const adminState = { isAdmin: false, checked: true };

vi.mock('@/contexts/LanguageContext', () => ({
  useLanguage: () => ({
    messages: {
      common: { appName: 'WikiInsight', tagline: 'tag' },
      home: { welcome: '欢迎', welcomeTagline: 'sub', description: '' },
      login: { setting: '设置' },
    },
  }),
}));

vi.mock('@/contexts/SettingsContext', () => ({
  useSettings: () => settingsState,
}));

vi.mock('@/hooks/useAdmin', () => ({
  useAdmin: () => adminState,
}));

vi.mock('next/dynamic', () => ({
  default: () => function MockModal() {
    return <div>用量弹窗</div>;
  },
}));

import HomePage from './page';

function mockCards(items: unknown[]) {
  vi.stubGlobal(
    'fetch',
    vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ items, total: items.length }),
    }),
  );
}

describe('HomePage cards', () => {
  beforeEach(() => {
    settingsState.authOk = false;
    settingsState.checkedOnce = true;
    adminState.isAdmin = false;
    adminState.checked = true;
  });

  it('hides config card, task cards and add button when not logged in', async () => {
    mockCards([{ kind: 'manual', id: 'manual', title: '帮助手册', href: '/manual' }]);
    render(<HomePage />);
    await waitFor(() => {
      expect(screen.getByText('帮助手册')).toBeInTheDocument();
    });
    expect(screen.queryByText('配置管理')).not.toBeInTheDocument();
    expect(screen.queryByText('+ 新建任务')).not.toBeInTheDocument();
    expect(screen.queryByLabelText('用量审计')).not.toBeInTheDocument();
  });

  it('hides config and add cards for a regular logged-in user', async () => {
    settingsState.authOk = true;
    adminState.isAdmin = false;
    mockCards([
      { kind: 'manual', id: 'manual', title: '帮助手册', href: '/manual' },
      { kind: 'config', id: 'config', title: '配置管理', action: 'open_settings' },
      {
        kind: 'task',
        id: 'task-1',
        title: '发布跟踪',
        href: '/tasks/task-1',
        status: 'idle',
        schedule_enabled: false,
      },
      { kind: 'add', id: 'add', title: '新建任务', action: 'create_task' },
    ]);
    render(<HomePage />);
    await waitFor(() => {
      expect(screen.getByText('发布跟踪')).toBeInTheDocument();
    });
    expect(screen.queryByText('配置管理')).not.toBeInTheDocument();
    expect(screen.queryByText('+ 新建任务')).not.toBeInTheDocument();
    expect(screen.queryByLabelText('用量审计')).not.toBeInTheDocument();
  });

  it('shows add card after login and usage icon only for admin', async () => {
    settingsState.authOk = true;
    adminState.isAdmin = true;
    mockCards([
      { kind: 'manual', id: 'manual', title: '帮助手册', href: '/manual' },
      { kind: 'config', id: 'config', title: '配置管理', action: 'open_settings' },
      { kind: 'add', id: 'add', title: '新建任务', action: 'create_task' },
    ]);
    render(<HomePage />);
    await waitFor(() => {
      expect(screen.getByText('+ 新建任务')).toBeInTheDocument();
    });
    expect(screen.getByText('配置管理')).toBeInTheDocument();
    expect(screen.getByLabelText('用量审计')).toBeInTheDocument();
  });

  it('links a task card to the task directory page', async () => {
    settingsState.authOk = true;
    mockCards([
      { kind: 'manual', id: 'manual', title: '帮助手册', href: '/manual' },
      {
        kind: 'task',
        id: 'task-1',
        title: '发布跟踪',
        href: '/tasks/task-1',
        status: 'idle',
        schedule_enabled: false,
      },
    ]);
    render(<HomePage />);
    await waitFor(() => {
      expect(screen.getByText('发布跟踪')).toBeInTheDocument();
    });
    expect(screen.getByText('发布跟踪').closest('a')).toHaveAttribute('href', '/tasks/task-1');
  });
});
