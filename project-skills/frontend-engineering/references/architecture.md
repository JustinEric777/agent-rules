# 前端工程架构、依赖门禁与分级验证

## 1. 标准单向分层

| 层级 | 目录 | 职责 |
|---|---|---|
| 0 | `src/types/`、`src/styles/` | 稳定数据结构、后端契约类型、主题与语义化样式令牌 |
| 1 | `src/utils/` | 无状态纯函数（格式化、时间轴/队列计算、几何映射），不发网络请求 |
| 2 | `src/services/` | API 客户端、信封解包、错误码映射与平台适配 |
| 3 | `src/hooks/`、`src/components/` | 状态编排 Hook 与可复用展示/交互组件 |
| 4 | `src/layouts/`、`src/pages/` | 应用壳布局与业务页面组合 |
| 5 | `src/app/` | 根路由、顶层 Provider 与全局应用上下文 |

### 依赖规则
- **零循环**：任意相对导入链不得成环（含动态 `import()` 与 `export ... from`）。
- **单向运行时边界**：低层不得在运行期导入高层模块；纯类型导入（`import type` / `export type`）允许跨层引用稳定类型；`app/` 下的纯 Context / 路由元数据文件可作为受控白名单供 `layouts/`、`pages/`、`components/` 消费。
- **构建与生成物隔离**：源码仅在 `frontend/src/` 维护；禁止直接修改编译产物目录（如 `dist/`、`ui/apphome_*/`）。

## 2. 前后端契约联动检查

当后端 API 路径、字段、错误码或流式响应变更时，按序核对：
1. **契约单一真相源**：优先从后端 OpenAPI / JSON Schema 自动生成或快照比对前端 `src/types/`（避免手工抄写漂移与 `any` 兜底）；
2. **统一错误与异步防竞态**：`src/services/` 统一解析后端结构化错误体（`error_code`、字段校验明细、`request_id`），处理请求编码、超时、取消（`AbortSignal`）与迟到响应防覆盖；
3. 执行 `npm run lint`、`npm run build`（含 `tsc --noEmit`）、`npm test` 与 `check_dependencies.mjs`。

## 3. Playwright 浏览器分级验证

| 等级 | 触发条件 | 最小范围 |
|---|---|---|
| L1 | 纯逻辑、工具函数、常规组件与类型调整 | `eslint` + `tsc` + `vitest`，**不开浏览器** |
| L2 | 原生布局、滚动、文件选择、媒体播放或组件无法证明的交互 | 仅 Linux Chromium DPR 1 定向场景 |
| L3 | 正式发布、跨浏览器兼容性或明确授权的完整验收 | Linux 四配置矩阵：Chromium DPR 1、Chromium DPR 2、Firefox、WebKit |
