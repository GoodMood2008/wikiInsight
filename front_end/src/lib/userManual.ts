/**
 * 使用手册目录与章节回退。
 * 链路：/manual 阅读面调用；不含文件读取，可供客户端使用。
 */

export type UserManualChild = {
  id: string;
  title: string;
  file: string;
};

export type UserManualChapter = {
  id: string;
  title: string;
  file: string;
  children?: UserManualChild[];
};

export type UserManualNav = {
  defaultChapter: string;
  chapters: UserManualChapter[];
};

export type UserManualBundle = {
  nav: UserManualNav;
  bodies: Record<string, string>;
};

export function visibleChapters(nav: UserManualNav): UserManualChapter[] {
  return nav.chapters;
}

function findChapter(
  nav: UserManualNav,
  requested: string,
): UserManualChapter | UserManualChild | undefined {
  for (const chapter of nav.chapters) {
    if (chapter.id === requested) return chapter;
    const child = chapter.children?.find((item) => item.id === requested);
    if (child) return child;
  }
  return undefined;
}

export function resolveChapterId(
  nav: UserManualNav,
  requested: string | null | undefined,
): string {
  const fallback = nav.defaultChapter || 'login';
  if (!requested) return fallback;
  const chapter = findChapter(nav, requested);
  if (!chapter) return fallback;
  return chapter.id;
}

export function chapterMarkdown(
  bundle: UserManualBundle,
  chapterId: string,
): string {
  return bundle.bodies[chapterId] ?? '';
}
