# 前端开发指南

> 本指南帮助开发者快速上手 WikiInsight 前端开发。

---

## 目录结构

```
front_end/src/
├── app/
│   ├── layout.tsx
│   ├── page.tsx              # 首页外壳
│   ├── globals.css
│   └── manual/               # 使用手册
├── components/
│   ├── SettingModal.tsx
│   ├── ModelConfigSection.tsx
│   └── markdown/             # 手册 Markdown 渲染
├── contexts/
├── hooks/
├── lib/
├── types/
├── messages/
└── utils/
```

---

## 开发环境

```bash
cd front_end
npm install --legacy-peer-deps
npm run dev
```

访问：http://localhost:3005

```bash
npm test
npm run build
```

---

## 核心原则

1. 页面样式优先使用 CSS Modules，首页沿用现有卡片风格。
2. 客户端交互组件加 `'use client'`。
3. 文案放在 `messages/zh.json` 与 `messages/en.json`。

新增页面：在 `front_end/src/app/<name>/page.tsx` 增加路由。

---

## API 调用

开发时由 `next.config.ts` 代理：

- `/wikiinsight/:path*` → `http://localhost:9300/wikiinsight/:path*`
- `/api/auth/:path*` → 后端登录
- `/api/llm-config/:path*` → 后端模型配置

```typescript
const res = await fetch('/wikiinsight/home/cards', { credentials: 'include' });
```

登录状态使用 `SettingsContext` 的 `authOk`。设置弹窗从首页底部齿轮打开。

---

## 常见问题

### 接口 404

检查 `next.config.ts` 的 `rewrites()` 是否包含对应前缀，以及后端是否已注册该路由。
