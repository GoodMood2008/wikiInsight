'use client';
// Markdown 渲染组件。支持表格预处理、代码高亮、Mermaid/PlantUML。
// 链路位置：/manual 阅读页 → 本组件 → markdown/Mermaid
import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeRaw from 'rehype-raw';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { tomorrow } from 'react-syntax-highlighter/dist/cjs/styles/prism';
import { PlantUMLDiagram } from 'langchain_agentx_stream_ui';
import Mermaid from './Mermaid';
import { generateHeadingId } from '@/hooks/useHeadingIds';

interface MarkdownProps {
  content: string;
}

// CodeBlock组件，支持复制功能
interface CodeBlockProps {
  language: string;
  content: string;
  [key: string]: unknown;
}

const CodeBlock: React.FC<CodeBlockProps> = ({ language, content, ...otherProps }) => {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy text: ', err);
      // 降级方案：使用传统的复制方法
      const textArea = document.createElement('textarea');
      textArea.value = content;
      document.body.appendChild(textArea);
      textArea.select();
      try {
        document.execCommand('copy');
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
      } catch (fallbackErr) {
        console.error('Fallback copy failed: ', fallbackErr);
      }
      document.body.removeChild(textArea);
    }
  };

  return (
    <div className="my-6 rounded-md overflow-hidden text-sm shadow-sm">
      <div className="bg-gray-800 text-gray-200 px-5 py-2 text-sm flex justify-between items-center">
        <span>{language}</span>
        <button
          onClick={handleCopy}
          className={`flex items-center gap-2 px-3 py-1 rounded text-sm transition-colors ${
            copied 
              ? 'bg-green-600 text-white' 
              : 'text-gray-400 hover:text-white hover:bg-gray-700'
          }`}
          title={copied ? "Copied!" : "Copy code"}
        >
          {copied ? (
            <>
              <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
              </svg>
              Copied!
            </>
          ) : (
            <>
              <svg
                xmlns="http://www.w3.org/2000/svg"
                className="h-4 w-4"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"
                />
              </svg>
              Copy
            </>
          )}
        </button>
      </div>
      <SyntaxHighlighter
        language={language}
        style={tomorrow}
        className="!text-sm"
        customStyle={{ margin: 0, borderRadius: '0 0 0.375rem 0.375rem', padding: '1rem' }}
        showLineNumbers={true}
        wrapLines={true}
        wrapLongLines={true}
        {...otherProps}
      >
        {content}
      </SyntaxHighlighter>
    </div>
  );
};

// PlantUML代码块组件，支持复制功能
interface PlantUMLBlockProps {
  content: string;
  [key: string]: unknown;
}

const PlantUMLBlock: React.FC<PlantUMLBlockProps> = ({ content, ...otherProps }) => {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy PlantUML code: ', err);
      // 降级方案：使用传统的复制方法
      const textArea = document.createElement('textarea');
      textArea.value = content;
      document.body.appendChild(textArea);
      textArea.select();
      try {
        document.execCommand('copy');
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
      } catch (fallbackErr) {
        console.error('Fallback copy failed: ', fallbackErr);
      }
      document.body.removeChild(textArea);
    }
  };

  return (
    <div className="my-6 rounded-md overflow-hidden text-sm shadow-sm">
      {/* PlantUML代码块头部 - 更柔和的样式 */}
      <div className="bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 px-4 py-2 text-sm flex justify-between items-center border-b border-gray-200 dark:border-gray-600">
        <span className="font-medium">PlantUML</span>
        <button
          onClick={handleCopy}
          className={`flex items-center gap-1.5 px-2 py-1 rounded-md text-xs transition-all duration-200 ${
            copied 
              ? 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400 border border-green-200 dark:border-green-800' 
              : 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-200 hover:bg-gray-200 dark:hover:bg-gray-600 border border-gray-300 dark:border-gray-500'
          }`}
          title={copied ? "Copied!" : "Copy PlantUML code"}
        >
          {copied ? (
            <>
              <svg className="h-3 w-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
              </svg>
              <span className="text-xs">Copied</span>
            </>
          ) : (
            <>
              <svg
                xmlns="http://www.w3.org/2000/svg"
                className="h-3 w-3"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"
                />
              </svg>
              <span className="text-xs">Copy</span>
            </>
          )}
        </button>
      </div>
      <SyntaxHighlighter
        language="text"
        style={tomorrow}
        className="!text-sm"
        customStyle={{ margin: 0, borderRadius: '0 0 0.375rem 0.375rem', padding: '1rem' }}
        showLineNumbers={true}
        wrapLines={true}
        wrapLongLines={true}
        {...otherProps}
      >
        {content}
      </SyntaxHighlighter>
    </div>
  );
};

/** 流式场景下 mermaid 代码块可能混入闭合符或后续 Markdown，只保留到闭合符/标题前 */
function sanitizeMermaidContent(raw: string): string {
  if (!raw || typeof raw !== 'string') return '';
  const lines = raw.split('\n');
  const result: string[] = [];
  for (const line of lines) {
    const trimmed = line.trim();
    if (trimmed === '```') break;
    if (/^#{1,6}\s/.test(trimmed)) break;
    result.push(line);
  }
  return result.join('\n').trim();
}

/** 智能表格识别：去空行、连续表格分隔、表格前补空行 */
function preprocessContent(text: string): string {
  if (!text || typeof text !== 'string') {
    return text;
  }
  
  const lines = text.split('\n');
  const processedLines: string[] = [];
  let i = 0;
  
  const isTableLine = (line: string): boolean => {
    const stripped = line.trim();
    return stripped.includes('|') && stripped !== '';
  };
  
  const isTableSeparator = (line: string): boolean => {
    const stripped = line.trim();
    if (!stripped.startsWith('|') || !stripped.endsWith('|')) {
      return false;
    }
    // 移除首尾的|，检查是否只包含-、:、空格和|
    const content = stripped.slice(1, -1);
    const parts = content.split('|');
    for (const part of parts) {
      const cleaned = part.trim();
      if (!/^[-:]+$/.test(cleaned) || cleaned.length === 0) {
        return false;
      }
    }
    return true;
  };
  
  const isTableDataLine = (line: string): boolean => {
    return isTableLine(line) && !isTableSeparator(line);
  };
  
  const isNextLineSeparator = (lineIdx: number): boolean => {
    if (lineIdx + 1 < lines.length) {
      return isTableSeparator(lines[lineIdx + 1]);
    }
    return false;
  };
  
  const findTableEnd = (startIdx: number): number => {
    let tableEnd = startIdx;
    let consecutiveEmpty = 0;
    
    for (let j = startIdx; j < lines.length; j++) {
      const currentLine = lines[j];
      const trimmed = currentLine.trim();
      
      if (isTableLine(currentLine)) {
        // 检查是否是新表格的开始：表格行 + 下一行是分隔符
        if (j > startIdx && 
            isTableDataLine(currentLine) && 
            isNextLineSeparator(j)) {
          // 这是一个新表格的开始（表头+分隔符模式）
          break;
        }
        
        // 当前是表格行，继续表格
        consecutiveEmpty = 0;
        tableEnd = j;
      } else if (trimmed === '') {
        // 空行：计数
        consecutiveEmpty++;
        // 如果连续空行过多，表格结束
        if (consecutiveEmpty >= 2) {
          break;
        }
        // 检查空行后是否有新的表格开始
        if (j + 1 < lines.length) {
          const nextLine = lines[j + 1];
          // 如果下一行不是表格行，表格结束
          if (!isTableLine(nextLine)) {
            break;
          }
          // 如果下一行是表格行，且下下行是分隔符，说明新表格开始
          if (isTableDataLine(nextLine) && isNextLineSeparator(j + 1)) {
            // 新表格开始，当前表格结束
            break;
          }
        }
      } else {
        // 非表格行：表格结束
        break;
      }
    }
    
    return tableEnd;
  };
  
  let consecutiveTableCounter = 0; // 连续表格计数器
  let lastTableEnd = -1; // 上一个表格的结束位置
  
  while (i < lines.length) {
    const line = lines[i];
    
    if (isTableDataLine(line)) {
      // 检查是否是连续表格
      let isConsecutive = false;
      if (lastTableEnd >= 0) {
        // 检查上一个表格结束到当前表格开始之间是否只有空行
        let hasNonEmptyContent = false;
        let consecutiveEmptyCount = 0;
        
        for (let j = lastTableEnd + 1; j < i; j++) {
          if (lines[j].trim() !== '') {
            hasNonEmptyContent = true;
            break;
          } else {
            consecutiveEmptyCount++;
          }
        }
        
        // 如果没有非空内容且连续空行不超过2行，则认为是连续表格
        isConsecutive = !hasNonEmptyContent && consecutiveEmptyCount <= 2;
      }
      
      if (isConsecutive) {
        // 连续表格，计数器递增
        consecutiveTableCounter++;
      } else {
        // 非连续表格，重置计数器
        consecutiveTableCounter = 1;
      }
      
      // 检测到表格开始
      // 在表格前添加空行
      if (processedLines.length > 0 && processedLines[processedLines.length - 1].trim() !== '') {
        processedLines.push('');
      }
      
      // 只有连续表格的第二个及以后才添加表格标识
      if (consecutiveTableCounter > 1) {
        processedLines.push(`表格${consecutiveTableCounter}`);
        processedLines.push(''); // 表格标识后添加空行
      }
      
      // 找到表格结束位置
      const tableEnd = findTableEnd(i);
      
      // 收集表格行，跳过空行
      for (let j = i; j <= tableEnd; j++) {
        const currentLine = lines[j];
        if (currentLine.trim() !== '') { // 跳过表格内的空行
          processedLines.push(currentLine);
        }
      }
      
      // 更新上一个表格的结束位置
      lastTableEnd = tableEnd;
      
      // 表格结束后，如果还有后续内容，添加空行
      if (tableEnd + 1 < lines.length) {
        // 检查后续是否还有表格
        let hasNextTable = false;
        for (let k = tableEnd + 1; k < lines.length; k++) {
          if (isTableDataLine(lines[k])) {
            hasNextTable = true;
            break;
          } else if (lines[k].trim() !== '' && !isTableLine(lines[k])) {
            break;
          }
        }
        
        if (hasNextTable) {
          processedLines.push(''); // 为下一个表格标识预留空行
        }
      }
      
      i = tableEnd + 1;
    } else {
      // 非表格行
      processedLines.push(line);
      i++;
    }
  }
  
  return processedLines.join('\n');
};


const MarkdownComponents: React.ComponentProps<typeof ReactMarkdown>['components'] = {
  p({ children, ...props }: { children?: React.ReactNode }) {
    return <p className="mb-3 text-sm leading-relaxed dark:text-white" {...props}>{children}</p>;
  },
  h1({ children, ...props }: { children?: React.ReactNode }) {
    const text = children ? String(children) : '';
    const id = generateHeadingId(text);
    return <h1 id={id} className="text-xl font-bold mt-6 mb-3 dark:text-white" {...props}>{children}</h1>;
  },
  h2({ children, ...props }: { children?: React.ReactNode }) {
    const text = children ? String(children) : '';
    const id = generateHeadingId(text);
    
    // Special styling for ReAct headings
    if (text.includes('Thought') || text.includes('Action') || text.includes('Observation') || text.includes('Answer')) {
      return (
        <h2
          id={id}
          className={`text-base font-bold mt-5 mb-3 p-2 rounded ${
            text.includes('Thought') ? 'bg-blue-100 dark:bg-blue-900/30 text-blue-800 dark:text-blue-300' :
            text.includes('Action') ? 'bg-green-100 dark:bg-green-900/30 text-green-800 dark:text-green-300' :
            text.includes('Observation') ? 'bg-amber-100 dark:bg-amber-900/30 text-amber-800 dark:text-amber-300' :
            text.includes('Answer') ? 'bg-purple-100 dark:bg-purple-900/30 text-purple-800 dark:text-purple-300' :
            'dark:text-white'
          }`}
          {...props}
        >
          {children}
        </h2>
      );
    }
    return <h2 id={id} className="text-lg font-bold mt-5 mb-3 dark:text-white" {...props}>{children}</h2>;
  },
  h3({ children, ...props }: { children?: React.ReactNode }) {
    const text = children ? String(children) : '';
    const id = generateHeadingId(text);
    return <h3 id={id} className="text-base font-semibold mt-4 mb-2 dark:text-white" {...props}>{children}</h3>;
  },
  h4({ children, ...props }: { children?: React.ReactNode }) {
    const text = children ? String(children) : '';
    const id = generateHeadingId(text);
    return <h4 id={id} className="text-sm font-semibold mt-3 mb-2 dark:text-white" {...props}>{children}</h4>;
  },
  h5({ children, ...props }: { children?: React.ReactNode }) {
    const text = children ? String(children) : '';
    const id = generateHeadingId(text);
    return <h5 id={id} className="text-sm font-semibold mt-3 mb-2 dark:text-white" {...props}>{children}</h5>;
  },
  h6({ children, ...props }: { children?: React.ReactNode }) {
    const text = children ? String(children) : '';
    const id = generateHeadingId(text);
    return <h6 id={id} className="text-sm font-semibold mt-3 mb-2 dark:text-white" {...props}>{children}</h6>;
  },
  ul({ children, ...props }: { children?: React.ReactNode }) {
    return <ul className="list-disc pl-6 mb-4 text-sm dark:text-white space-y-2" {...props}>{children}</ul>;
  },
  ol({ children, ...props }: { children?: React.ReactNode }) {
    return <ol className="list-decimal pl-6 mb-4 text-sm dark:text-white space-y-2" {...props}>{children}</ol>;
  },
  li({ children, ...props }: { children?: React.ReactNode }) {
    return <li className="mb-2 text-sm leading-relaxed dark:text-white" {...props}>{children}</li>;
  },
  a({ children, href, ...props }: { children?: React.ReactNode; href?: string }) {
    return (
      <a
        href={href}
        className="text-purple-600 dark:text-purple-400 hover:underline font-medium"
        target="_blank"
        rel="noopener noreferrer"
        {...props}
      >
        {children}
      </a>
    );
  },
  blockquote({ children, ...props }: { children?: React.ReactNode }) {
    return (
      <blockquote
        className="border-l-4 border-gray-300 dark:border-gray-700 pl-4 py-1 text-gray-700 dark:text-gray-300 italic my-4 text-sm"
        {...props}
      >
        {children}
      </blockquote>
    );
  },
  table({ children, ...props }: { children?: React.ReactNode }) {
    return (
      <div className="overflow-x-auto my-6 rounded-md">
        <table className="min-w-full text-sm border-collapse" {...props}>
          {children}
        </table>
      </div>
    );
  },
  thead({ children, ...props }: { children?: React.ReactNode }) {
    return <thead className="bg-gray-100 dark:bg-gray-800" {...props}>{children}</thead>;
  },
  tbody({ children, ...props }: { children?: React.ReactNode }) {
    return <tbody className="divide-y divide-gray-200 dark:divide-gray-700" {...props}>{children}</tbody>;
  },
  tr({ children, ...props }: { children?: React.ReactNode }) {
    return <tr className="hover:bg-gray-50 dark:hover:bg-gray-900" {...props}>{children}</tr>;
  },
  th({ children, ...props }: { children?: React.ReactNode }) {
    return (
      <th
        className="px-4 py-3 text-left font-medium text-gray-700 dark:text-gray-300"
        {...props}
      >
        {children}
      </th>
    );
  },
  td({ children, ...props }: { children?: React.ReactNode }) {
    return <td className="px-4 py-3 border-t border-gray-200 dark:border-gray-700" {...props}>{children}</td>;
  },
  code(props) {
    const { className, children, ...otherProps } = props;
    const inline = 'inline' in props ? (props as { inline?: boolean }).inline : undefined;
    const match = /language-(\w+)/.exec(className || '');
    const codeContent = children ? String(children).replace(/\n$/, '') : '';

    // Handle Mermaid diagrams（流式时 language 可能变成 mermaidclassDiagram 等，需兼容；内容需截断到闭合符/标题前）
    const lang = match?.[1] ?? '';
    const isMermaid = !inline && match && lang.toLowerCase().startsWith('mermaid');
    if (isMermaid) {
      let mermaidBody = codeContent;
      if (lang.toLowerCase() !== 'mermaid') {
        const suffix = lang.slice(7);
        if (suffix) mermaidBody = suffix + '\n' + mermaidBody;
      }
      const sanitized = sanitizeMermaidContent(mermaidBody);
      if (sanitized.trim()) {
        return (
          <div className="my-8 bg-gray-50 dark:bg-gray-800 rounded-md overflow-hidden shadow-sm">
            <Mermaid
              chart={sanitized}
              className="w-full max-w-full"
              zoomingEnabled={true}
            />
          </div>
        );
      }
    }

    // Handle code blocks
    if (!inline && match) {
      // 特殊处理PlantUML代码块：通过库组件渲染为 SVG（同源 /api/kroki 代理到 Kroki）
      if (match[1] === 'plantuml') {
        return (
          <PlantUMLDiagram
            content={codeContent}
            serverUrl="/api/kroki"
          />
        );
      }
      
      return (
        <CodeBlock 
          language={match[1]} 
          content={codeContent}
          {...otherProps}
        />
      );
    }

    // Handle inline code
    return (
      <code
        className={`${className} font-mono bg-gray-100 dark:bg-gray-800 px-2 py-0.5 rounded text-pink-500 dark:text-pink-400 text-sm`}
        {...otherProps}
      >
        {children}
      </code>
    );
  },
};


const Markdown: React.FC<MarkdownProps> = ({ content }) => {
  const processedContent = preprocessContent(content);

  return (
    <div className="prose prose-base dark:prose-invert max-w-none px-2 py-4">
      <style jsx global>{`
        /* 思考过程样式 - 模仿豆包效果 */
        details#thinking-process {
          margin: 1rem 0;
          padding: 0.75rem 1rem;
          border-radius: 0.5rem;
          background-color: #f9fafb;
          border: 1px solid #e5e7eb;
        }

        /* 暗色模式 */
        :global(.dark) details#thinking-process {
          background-color: #1f2937;
          border-color: #374151;
        }

        /* summary 样式 */
        details#thinking-process > summary {
          cursor: pointer;
          font-weight: 500;
          color: #6b7280;
          list-style: none;
          padding: 0.25rem 0;
          user-select: none;
        }

        /* 暗色模式下的 summary */
        :global(.dark) details#thinking-process > summary {
          color: #9ca3af;
        }

        /* 隐藏默认的三角图标 */
        details#thinking-process > summary::-webkit-details-marker {
          display: none;
        }

        /* summary hover 效果 */
        details#thinking-process > summary:hover {
          color: #4b5563;
        }

        :global(.dark) details#thinking-process > summary:hover {
          color: #d1d5db;
        }

        /* 思考过程内容样式 - 灰色字体 */
        details#thinking-process > *:not(summary) {
          color: #6b7280 !important;
        }

        /* 暗色模式下的思考过程内容 */
        :global(.dark) details#thinking-process > *:not(summary) {
          color: #9ca3af !important;
        }

        /* 确保思考过程内的所有子元素都是灰色 */
        details#thinking-process p,
        details#thinking-process li,
        details#thinking-process span,
        details#thinking-process div,
        details#thinking-process h1,
        details#thinking-process h2,
        details#thinking-process h3,
        details#thinking-process h4,
        details#thinking-process h5,
        details#thinking-process h6 {
          color: #6b7280 !important;
        }

        :global(.dark) details#thinking-process p,
        :global(.dark) details#thinking-process li,
        :global(.dark) details#thinking-process span,
        :global(.dark) details#thinking-process div,
        :global(.dark) details#thinking-process h1,
        :global(.dark) details#thinking-process h2,
        :global(.dark) details#thinking-process h3,
        :global(.dark) details#thinking-process h4,
        :global(.dark) details#thinking-process h5,
        :global(.dark) details#thinking-process h6 {
          color: #9ca3af !important;
        }

        /* 展开后的内容区域 */
        details#thinking-process[open] > *:not(summary) {
          margin-top: 0.75rem;
          padding-top: 0.75rem;
          border-top: 1px solid #e5e7eb;
        }

        :global(.dark) details#thinking-process[open] > *:not(summary) {
          border-top-color: #374151;
        }
      `}</style>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[rehypeRaw]}
        components={MarkdownComponents}
      >
        {processedContent}
      </ReactMarkdown>
    </div>
  );
};

export default Markdown;