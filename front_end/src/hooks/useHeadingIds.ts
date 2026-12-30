import { useState, useEffect, useCallback } from 'react';

interface Heading {
  id: string;
  text: string;
  level: number;
}

export const generateHeadingId = (text: string): string => {
  const idBase = text
    .toLowerCase()
    .replace(/[^\w\s-]/g, '')
    .replace(/\s+/g, '-')
    .replace(/-+/g, '-')
    .replace(/^-|-$/g, '');
  let id = idBase;

  if (!idBase) {
    id = `heading-${text.split('').reduce((a, b) => {
      const next = ((a << 5) - a) + b.charCodeAt(0);
      return next & next;
    }, 0)}`;
  }

  return id;
};

export const useHeadingIds = (content: string) => {
  const [headings, setHeadings] = useState<Heading[]>([]);
  const [isReady, setIsReady] = useState(false);

  const parseHeadings = useCallback((value: string): Heading[] => {
    const headingRegex = /^(#{1,6})\s+(.+)$/gm;
    const extractedHeadings: Heading[] = [];
    const usedIds = new Set<string>();
    let match: RegExpExecArray | null = headingRegex.exec(value);
    while (match !== null) {
      const level = match[1].length;
      const text = match[2].trim();
      const id = generateHeadingId(text);

      let counter = 1;
      let finalId = id;
      while (usedIds.has(finalId)) {
        finalId = `${id}-${counter}`;
        counter += 1;
      }
      usedIds.add(finalId);

      extractedHeadings.push({
        id: finalId,
        text,
        level,
      });
      match = headingRegex.exec(value);
    }

    return extractedHeadings;
  }, []);

  // 不要把 DOM 的 id 用“text”回填到 parsedHeadings：
  // 当页面里存在同标题多次出现时（例如同一个接口名/同一条标题被多次渲染），
  // Map<text, id> 会只保留最后一次，进而造成目录 key 重复、React 误复用，
  // 表现为“右侧条目越来越多 / 点击切换后目录异常”。
  // 当前页面里 h3 的 id 与 markdown 解析的 ids 基于同一套规则生成，因此无需额外同步。
  const syncWithDOM = useCallback((parsedHeadings: Heading[]) => {
    const timer = setTimeout(() => {
      setHeadings(parsedHeadings);
      setIsReady(true);
    }, 50);

    return () => clearTimeout(timer);
  }, []);

  useEffect(() => {
    if (!content) {
      setHeadings([]);
      setIsReady(false);
      return;
    }

    const parsedHeadings = parseHeadings(content);
    setHeadings(parsedHeadings);
    setIsReady(false);

    const cleanup = syncWithDOM(parsedHeadings);
    return cleanup;
  }, [content, parseHeadings, syncWithDOM]);

  return { headings, isReady };
};

