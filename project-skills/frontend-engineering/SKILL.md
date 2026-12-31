---
name: frontend-engineering
description: "React/TS/Vite 前端单向分层与零环门禁、前后端契约联动及 Playwright 分级测试时使用。纯后端或文案微调不触发。"
license: MIT
---

# 前端工程分层与验证门禁

先读目标项目的 `frontend/package.json`、`tsconfig*.json`、现有测试与 `AGENTS.md`，结合[分层与验证规范](references/architecture.md)实施。页面级视觉与设计系统评审另由 `ui-polish-system` 负责。

1. **单向分层与零环**：按 `types`/`styles` → `utils` → `services` → `hooks`/`components` → `layouts`/`pages` → `app` 组织目录，运行期导入严禁指向更高层，全仓零循环依赖（`import type` 仅类型导入可豁免分层，但仍不得成环）。
2. **静态依赖门禁**：在前端目录运行内置脚本检查单向边界与循环依赖（仅需 Node 标准库，无需外部依赖）：

```bash
node .agents/skills/frontend-engineering/scripts/check_dependencies.mjs --root frontend --src src
```

3. **前后端契约联动与类型/格式对齐**：后端接口路径、请求/响应字段或错误码变更时，同步更新前端 `types/` 与 `services/` 映射，并补跑 `eslint`、`tsc --noEmit`、`vitest` 与受影响交互用例。`tsconfig.json` 保持 `strict: true` 使编辑器 TS LSP 与 `tsc --noEmit` 语义一致，格式化沿用项目既有的 Prettier 或 Biome，不引入第二套工具。
4. **Playwright 分级矩阵**：
   - **L1（日常默认）**：`eslint` + `tsc` + `vitest` 组件/逻辑单测，不开浏览器。
   - **L2（交互/原生媒体/布局变更）**：组件测试无法证明时，日常最多补跑一个 Linux Chromium DPR 1 场景。
   - **L3（正式发布/专项）**：明确授权后执行 Linux 四配置矩阵（Chromium DPR 1、Chromium DPR 2、Firefox、WebKit），不以开发机或历史截图代替本轮实测。
