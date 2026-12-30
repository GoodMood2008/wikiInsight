/**
 * 使用手册正文走 Markdown 组件，标题、黑体、文字图按同一套规则渲染。
 * 链路：/manual 右栏 → @/components/markdown/Markdown。
 */
import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import Markdown from '@/components/markdown/Markdown';

describe('manual Markdown', () => {
  it('renders chapter titles, bold emphasis, numbered steps, and fenced figures', () => {
    render(
      <Markdown
        content={[
          '# 登录',
          '',
          '## 按编号做',
          '',
          '点「**登录**」。',
          '',
          '1. 打开设置',
          '2. 点登录',
          '',
          '```text',
          '┌─ 设置 ─┐',
          '│ [登录] │',
          '└────────┘',
          '```',
        ].join('\n')}
      />,
    );

    expect(screen.getByRole('heading', { level: 1, name: '登录' }).tagName).toBe('H1');
    expect(screen.getByRole('heading', { level: 2, name: '按编号做' }).tagName).toBe('H2');
    expect(screen.getByText('登录', { selector: 'strong' }).tagName).toBe('STRONG');
    expect(screen.getByRole('list').tagName).toBe('OL');
    expect(screen.getByText(/┌─ 设置 ─┐/)).toBeTruthy();
    expect(screen.getByText('text')).toBeTruthy();
  });
});
