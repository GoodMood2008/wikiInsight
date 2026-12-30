import type { NextConfig } from 'next';

const TARGET_SERVER_BASE_URL =
  process.env.SERVER_BASE_URL || 'http://localhost:9300';

/**
 * 开发时代理到 FastAPI（back_end/app/main.py，默认 :9300）。
 * 后端路由前缀：
 *   - /wikiinsight/health、/wikiinsight/home/*
 *   - /api/auth/*、/api/llm-config/*、/api/usage-audit/*
 */
const nextConfig: NextConfig = {
  experimental: {
    optimizePackageImports: ['react-syntax-highlighter', 'mermaid'],
  },
  async rewrites() {
    return [
      {
        source: '/wikiinsight/:path*',
        destination: `${TARGET_SERVER_BASE_URL}/wikiinsight/:path*`,
      },
      {
        source: '/api/auth/:path*',
        destination: `${TARGET_SERVER_BASE_URL}/api/auth/:path*`,
      },
      {
        source: '/api/llm-config/:path*',
        destination: `${TARGET_SERVER_BASE_URL}/api/llm-config/:path*`,
      },
      {
        source: '/api/usage-audit/:path*',
        destination: `${TARGET_SERVER_BASE_URL}/api/usage-audit/:path*`,
      },
    ];
  },
};

export default nextConfig;
