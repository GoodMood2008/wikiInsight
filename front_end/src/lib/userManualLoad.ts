/**
 * 使用手册文件读取。
 * 链路：/manual 服务端 → 读 content/user-manual 的 nav.json 与各章 Markdown。
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import type { UserManualBundle, UserManualNav } from '@/lib/userManual';

const MANUAL_DIR = join(process.cwd(), 'src/content/user-manual');

export function loadUserManual(): UserManualBundle {
  const nav = JSON.parse(readFileSync(join(MANUAL_DIR, 'nav.json'), 'utf8')) as UserManualNav;
  const bodies: Record<string, string> = {};
  for (const chapter of nav.chapters) {
    bodies[chapter.id] = readFileSync(join(MANUAL_DIR, chapter.file), 'utf8');
    for (const child of chapter.children ?? []) {
      bodies[child.id] = readFileSync(join(MANUAL_DIR, child.file), 'utf8');
    }
  }
  return { nav, bodies };
}
