import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import path from 'node:path';

// vitest 配置：jsdom 环境 + React 插件 + @/* 路径别名（对齐 tsconfig.json）
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
      // ESM package 目录 import 需落到 index.js（stream_ui → prism styles）
      'react-syntax-highlighter/dist/esm/styles/prism': path.resolve(
        __dirname,
        './node_modules/react-syntax-highlighter/dist/esm/styles/prism/index.js',
      ),
    },
  },
  // 测试不涉及 CSS：显式给空 postcss 配置，避免 Vite 加载项目根的 postcss.config.mjs
  //（其 plugins 用字符串形式，仅 Next.js 识别，Vite 会报 Invalid PostCSS Plugin）。
  css: { postcss: { plugins: [] } },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./vitest.setup.ts'],
    include: ['src/**/*.{test,spec}.{ts,tsx}'],
    server: {
      deps: {
        // 让 Vite 处理 stream_ui，使 prism styles 的 alias 生效
        inline: ['langchain_agentx_stream_ui'],
      },
    },
  },
});
