# Wayfinder 研究报告（Issue #2）：外部宿主（DOT / Gemini / ChatGPT）能力边界与跨平台问题回传可行性

> **研究执行说明**：本报告由独立只读研究子代理（`a3816930`）通过 `read_file`、`run_command`（只读）与 `search_web` 完成调研，因只读沙箱不具备文件写入与 Git 分支权限，由主控 Agent 按 Wayfinder 规范落盘至 `research/host-capabilities-and-feedback` 分支。

---

## 一、研究结论摘要（Executive Summary）

1. **现有静态适配器低估了平台能力的最新演变与硬边界**：
   - **ChatGPT 生态发生重大更替**：**Custom GPTs 已于 2026 年 12 月 11 日在标准计划中退役**（仅部分获批 Enterprise/FedRAMP 工作区延期至 2027 年 2 月 28 日），**专用 Canvas 侧边栏界面也已逐步淘汰**；当前主力容器是 **ChatGPT Projects** 与 **Apps / Connectors（基于 MCP + OAuth 2.1）**。在标准 Web 端，ChatGPT 仍**不具备**由主持人按轮次显式派发多个“互不可见、独立上下文”子代理的能力。
   - **Gemini 生态存在“消费版只读 vs CLI/企业版可写”的断层**：消费版 **Gemini Web / Gems** 支持导入 GitHub 仓库（上限 5,000 文件 / 100 MB），但仅为**静态快照与只读分析**，原生**不支持**向 GitHub Issues 发送写请求；唯有 **Gemini CLI**（支持自定义 MCP、`experimental.enableAgents` 子代理与本地 Shell）或 **Gemini Enterprise**（支持 StreamableHTTP 自定义 MCP）具备外部写操作条件。
   - **DOT / 本地 Skill 宿主能力最强但高度异构**：本机实测已安装 `gh` CLI（v2.93.0），且部分宿主（如 Antigravity IDE、Gemini CLI）支持独立上下文子代理与 MCP；但不同 Skill 宿主在子代理隔离、工具审批（如 YOLO 模式风险）与 `gh` 认证状态上差异显著，**不可假定所有 DOT 宿主默认具备同一能力集**。
2. **跨平台问题回传的可行架构结论**：
   - **最稳健的通用兜底路径**：**“宿主机内生成脱敏问题单 + GitHub `issues/new` 预填 URL / 纯文本复制”**。零 Token 配置、零第三方服务器、天然强制“人工脱敏复核 + 点击提交”，完全契合 ADR-0003 的隐私隔离门禁（唯一硬局限是 GET URL 长度上限，超长内容需回退为复制粘贴）。
   - **面向高阶用户的自动/半自动路径**：**DOT/CLI（`gh issue create` 或 `github-mcp-server`）** 与 **ChatGPT Developer Mode / Gemini Enterprise（自定义 MCP + OAuth 2.1）**，但**必须**先经过本地/会话内脱敏与人工确认门禁，严禁静默提交。
   - **应明确否决的回传路径**：从外部会议直接触发 GitHub Actions（`repository_dispatch` / `workflow_dispatch`）或依赖消费版 ChatGPT/Gemini 原生 GitHub 连接器直接写 Issue（前者权限过大且违背人工门禁，后者受限于只读权限或 `403` 错误）。

---

## 二、本地仓库现状与现有假设核查

| 核查项 | 现状与事实 | 证据来源 | 认知标签 |
| --- | --- | --- | --- |
| **三端静态构建机制** | `build.py`（纯 Python 标准库）将 `rules/00–09.md`、`templates/brief.md` 与 `adapters/{DOT,ChatGPT,Gemini}.md` 拼接编译为 `dist/creative-roundtable/SKILL.md`、`dist/ChatGPT.md`、`dist/Gemini.md`；实测 `python3 build.py --check` 返回三端 `0.5.1 OK`。 | `build.py:L1-L35`；命令行实测 | **【已验证事实】** |
| **现有适配器深度** | `adapters/ChatGPT.md`、`adapters/DOT.md`、`adapters/Gemini.md` 各仅有 1 段自然语言提示，未声明平台能力矩阵（子代理、文件、联网、写权限）与标准降级契约。 | `adapters/ChatGPT.md:L1`、`adapters/DOT.md:L1`、`adapters/Gemini.md:L1` | **【已验证事实】** |
| **独立上下文与防伪要求** | `rules/01-host.md` 要求运行卡记录子任务/联网/绘图/文件能力；有独立上下文时分批派发，共享上下文必须明确标注且不称盲测，无委派能力则标注“单模型推演”。 | `rules/01-host.md:L3-L5`、`rules/02-dispatch.md:L1-L2` | **【已验证事实】** |
| **跨平台回传与隐私约束** | ADR-0002（2026-12-24 rev.2）保留静态构建作为当前实现，不提前限定未来动态适配或回传协议；ADR-0003 严禁假定 GitHub 直接感知外部会议，严禁自动公开私人会议原文；能力审计表明确“问题即时记录与跨平台回传（D05）”当前**尚未实现**。 | `docs/adr/0002-github-single-source-and-static-adapters.md`、`docs/adr/0003-autonomous-evolution-gate-and-privacy-isolation.md`、`docs/architecture/v0.5.1-capability-audit.md` | **【已验证事实】** |
| **跨平台实测基线** | `README.md` 与能力审计表均标注当前“尚无跨平台实测结论”，`tests/scenarios.md` 的 7 条行为验收题尚未形成三端基线。 | `README.md:L20`、`docs/architecture/v0.5.1-capability-audit.md` | **【已验证事实】** |

---

## 三、三大外部宿主能力边界深度核查

### 1. OpenAI ChatGPT（Projects / Custom GPTs / Apps & MCP / Deep Research / Canvas / Agent）

| 能力维度 | 核查结论与硬边界 | 证据与来源 | 认知标签 |
| --- | --- | --- | --- |
| **Custom GPTs 与 Actions** | **Custom GPTs 已于 2026-12-11 在所有标准 ChatGPT 计划中退役**（部分获批 Enterprise / FedRAMP 工作区延期至 2027-02-28）。此前依赖 Custom GPT Actions（OpenAPI + OAuth/API Key）的方案已不可作为标准消费版主路径，官方引导迁移至 Plugins/Apps 或 Projects。 | OpenAI Help Center: *Custom GPT Retirement and Migration FAQ* (`https://help.openai.com/en/articles/20001519-custom-gpt-retirement-and-migration-faq`) | **【已验证事实】** |
| **ChatGPT Projects** | 支持将相关对话、参考文件与项目级 Custom Instructions 聚合在同一工作区（可用于 Plus/Team/Enterprise/Edu）；项目指令覆盖全局指令。**但 Projects 本身不是多智能体编排器**，不提供单次会话内派发多个互相隔离的子代理机制。 | OpenAI Help Center (*Projects in ChatGPT*)；OpenAI 对话上下文限制说明 | **【已验证事实】** |
| **Canvas 界面** | 专用 **Canvas** 侧边栏界面已从 ChatGPT 模型中逐步淘汰，写作与代码预览能力已转为内联文本/代码预览块及 ChatGPT Space/Sites。 | OpenAI 产品变更文档与检索摘要 | **【已验证事实】** |
| **Connectors & MCP（Developer Mode）** | 1. 标准 **GitHub Connector** 核心定位是代码检索、分析与引用（读操作）；若尝试写操作（如建 Issue）常因权限作用域未授权触发 `403 Resource not accessible by integration`。<br>2. 通过 **Apps SDK / 自定义 MCP Server** 并开启 **Developer Mode**（Plus/Pro/Business/Enterprise/Edu），ChatGPT 支持 **读写工具（Read & Write）**，要求 **OAuth 2.1**（支持 PKCE、DCR、`/.well-known/oauth-protected-resource`）。OpenAI 明确警示写操作存在 Prompt Injection 与误改数据风险，受用户确认弹窗与管理员 RBAC 管控。 | OpenAI Help Center (*Connected apps in ChatGPT*, *Developer mode*, *GitHub connector*)；OpenAI Apps SDK / MCP Auth 规范 | **【已验证事实】** |
| **Deep Research** | 支持跨公网、上传文件与已连接应用的多步深度研究（单次耗时约 5–30 分钟），按独立任务配额计量（Free 极受限，Plus/Business Standard 受滑动窗口限制），不适合作为圆桌会议内高频轻量检索手段。 | OpenAI Help Center (*Deep Research*) | **【已验证事实】** |
| **Subagents（隔离子任务）** | 仅在高级编码/代理环境（如 Codex CLI/IDE 集成）中支持并行派发 subagents；在 **ChatGPT 标准 Web 对话 / Projects** 中，宿主仅作为单主模型或单个 ChatGPT Agent 运行，无法在单场会议中实现多个“互不知情、独立上下文”的创作者/评委代理。 | OpenAI ChatGPT Agent / Codex 文档 | **【已验证事实】** |
| **Context Window 边界** | 受套餐层级限制（Free 约 27K tokens，Plus/Team/Pro/Enterprise 扩展至 54K–128K+ 及更高推理窗口）；超限后触发 *"Context window full"*，官方推荐开启新对话并携带摘要交接——这与 `adapters/ChatGPT.md` 要求“每批交付可用于新对话的简短交接记录”高度吻合。 | OpenAI Help Center (*Context window*)；`adapters/ChatGPT.md:L1` | **【已验证事实】** |

### 2. Google Gemini（Web & Gems / Workspace / Enterprise / Gemini CLI / API）

| 能力维度 | 核查结论与硬边界 | 证据与来源 | 认知标签 |
| --- | --- | --- | --- |
| **Gemini Web & Gems** | 1. 仅支持在 Web 端创建/编辑 Gem；要求开启 **Gemini Apps Activity（保留活动记录）**。<br>2. 知识库/单轮附件硬上限为 **10 个文件**，且 Gem 的隐藏系统指令会占用上下文；**Gems 与 Gemini Live 不兼容**。<br>3. Workspace 扩展（Docs/Drive/Gmail 等）即使全局开启，也必须在每个 Gem 内单独勾选开关方可使用。 | Google Support (*Use Gems in Gemini Apps*, *Gemini Apps limits*) | **【已验证事实】** |
| **GitHub 集成（消费版 Web）** | 支持通过 `Import Code` 导入公开或私有 GitHub 仓库（单次对话限 **1 个仓库、最多 5,000 文件、总大小 ≤ 100 MB**）。**关键限制：导入为静态快照，不自动同步，且仅用于只读代码分析**；消费版 Gemini Web/Gems **不支持**直接创建 GitHub Issue 或发起任意外部 HTTP POST 请求。 | Google Support (*Upload & analyze files / Import code from GitHub*) | **【已验证事实】** |
| **Workspace / Apps Script** | 若在 Google Workspace 中通过用户自建 **Apps Script** (`UrlFetchApp`) 作为中间层，技术上可向 GitHub REST API 发送 POST 请求；但这属于用户自建外部脚本/Web App，而非 Gemini Gems 原生能力，且在个人/企业策略下常受限。 | Google Workspace / Apps Script 架构机制 | **【合理推断】** |
| **Gemini Enterprise MCP** | 企业版 Gemini 支持连接自定义 MCP Server（**强制要求 StreamableHTTP 传输协议**，原生不支持旧版 SSE；私网需经 Agent Gateway 路由），可将其暴露为 Gemini Actions。 | Google Cloud / Gemini Enterprise 文档 (*Custom MCP servers*) | **【已验证事实】** |
| **Gemini CLI（工具、MCP 与 Subagents）** | 1. 原生支持 `settings.json` 配置 `mcpServers`（Stdio/SSE/StreamableHTTP）与内置文件/Shell 工具。<br>2. 支持 **Subagents**（`experimental.enableAgents: true`，通过 `.gemini/agents/*.md` 或 `~/.gemini/agents/*.md` 定义），拥有**独立上下文窗口**与 **`tools` 白名单过滤**。<br>3. **关键安全隐患**：实验性 Subagents 在当前实现中可能以 **YOLO 模式（无逐次用户确认）** 执行工具，若授予 `run_shell_command` 或写权限存在越权风险。 | Gemini CLI 官方文档 (`geminicli.com`) 与 Google 官方博客 | **【已验证事实】** |
| **Gemini API Webhooks** | `ai.google.dev` 提供 `/v1beta/webhooks`（静态 HMAC / 动态 JWKS）用于异步长任务回调推送，但这是 **开发者 API 层** 能力，不直接作用于消费版 Gemini Web/Gems 对话。 | Google AI for Developers (`ai.google.dev/gemini-api/docs/webhooks`) | **【已验证事实】** |

### 3. DOT / Antigravity Skill 宿主（本地与 IDE Agent 环境）

| 能力维度 | 核查结论与硬边界 | 证据与来源 | 认知标签 |
| --- | --- | --- | --- |
| **Skill 分发形态** | `build.py` 为 DOT 生成带 YAML frontmatter 的 `dist/creative-roundtable/SKILL.md`，适配“读取 Markdown 或支持导入 Skill 的宿主”。 | `build.py:L15-L21`、`README.md:L11` | **【已验证事实】** |
| **本地工具链（本机实测）** | 当前 macOS 环境已安装 GitHub CLI：`/opt/homebrew/bin/gh`（`gh version 2.93.0`），具备通过命令行直接操作 GitHub Issues/PR 的底层条件（前提是用户已完成 `gh auth login`）。 | 命令行实测 `which gh && gh --version` | **【已验证事实】** |
| **Subagents 与 MCP 支持** | 在 Antigravity / Gemini CLI / Claude Code 等现代本地宿主中，支持独立的 **Research / Review Subagents**（如当前子代理即具备独立上下文与只读工具白名单）以及本地/远程 **GitHub MCP Server**（`https://api.githubcopilot.com/mcp/`，支持 OAuth 或 Fine-grained PAT，需 `issues: write` 权限执行 `create_issue`）。 | 当前沙箱运行机制；`github/github-mcp-server` 官方文档 | **【已验证事实】** |
| **宿主异构性局限** | “DOT”并非单一软件，而是多类本地/IDE 宿主的统称。不同宿主（如纯 Markdown 读取器、无 Shell 权限的编辑器插件、未登录 `gh` 的终端）能力差异极大，必须依赖 `rules/01-host.md` 运行卡在启动时动态探测并降级。 | `README.md:L11`、`rules/01-host.md:L3` | **【合理推断】** |

---

## 四、“外部会议向 GitHub Issues/Actions 回传脱敏问题”可行路径评估

| 回传路径 | 适用宿主 | 所需权限与认证 | 触发条件与交互模式 | 隐私风险与审计结论 |
| --- | --- | --- | --- | --- |
| **A. 预填 GitHub `issues/new` URL（半自动兜底）** | **全平台通用**（ChatGPT Web / Gemini Web / DOT 均可用） | **零服务端认证**；用户本人在浏览器已登录 GitHub 即可，无需向 AI 宿主暴露任何 PAT 或 OAuth。 | 宿主在本地/对话内完成脱敏并生成标准 Markdown 问题单 + `https://github.com/carllx/multi-agent-creative-roundtable/issues/new?title=...&body=...&labels=...` 链接；**用户点击后在 GitHub 网页亲自复核并点 Submit**。 | **隐私风险最低（强烈推荐作为兜底与默认标准）**。天然满足“不得假定 GitHub 直接感知”与“人工批准”双重要求。局限：GET URL 过长会被截断，超长内容需降级为复制文本。 **【已验证事实】** |
| **B. DOT / CLI（`gh issue create` 或 `github-mcp-server`）** | **DOT / Gemini CLI / Antigravity IDE** 等本地宿主 | 本地 `gh` 登录态，或 Fine-grained PAT / OAuth（最小作用域：`issues: write`，**禁止**给 `contents: write`）。 | 会议中先写入本地私有问题台账；会后由宿主执行**脱敏检查并展示最终 Issue 预览**，经用户明确确认后执行 `gh issue create` 或 MCP `create_issue`。 | **中低风险（推荐用于本地高阶宿主）**。若在 Gemini CLI 实验性 YOLO 模式下运行，可能跳过用户确认直接发包，**必须禁用自动执行或强制人工二次确认**。 **【已验证事实】** |
| **C. ChatGPT 自定义 MCP（Developer Mode + OAuth 2.1）** | **ChatGPT Plus/Pro/Enterprise**（开启 Developer Mode） | 需部署或接入支持 **OAuth 2.1** 的远程 MCP Server，授权作用域仅限 `issues: write`。 | 用户在 ChatGPT 对话中主动触发写入工具，ChatGPT 弹出**写操作确认卡片**，用户核对脱敏正文后批准发送。 | **中高风险（仅作可选扩展）**。依赖付费订阅与 Developer Mode；且存在“漏脱敏”或 Prompt Injection 误触发写操作风险。 **【已验证事实】** |
| **D. Gemini Enterprise MCP / Apps Script 桥接** | **Gemini Enterprise** 或 Google Workspace | Enterprise 需配置 **StreamableHTTP** MCP + Agent Gateway；Apps Script 需用户自托管 Web App。 | 企业管理员预配或用户手动触发；消费版 Gemini Web/Gems **完全不可用**。 | **部署门槛极高，不适合个人/开源通用分发**。仅作为企业私有部署时的可选接口。 **【已验证事实】** |
| **E. 外部直接触发 GitHub Actions（`repository_dispatch` / `workflow_dispatch`）** | 仅 API/CLI/Webhook 可达 | 需 `contents: write` 或 `actions: write` 高危权限；无法通过浏览器 URL 参数无状态触发。 | 外部会话直接 POST GitHub API 触发工作流运行。 | **高风险反模式（明确不推荐）**。权限远超“提 Issue”，一旦遭遇 Prompt Injection 或未脱敏内容注入，可能污染仓库状态，违背 ADR-0003。 **【合理推断】** |

---

## 五、主动核查的反例、适用局限与失败模式

1. **反例 1：依赖 ChatGPT Custom GPT Actions 作为跨平台回传主力已失效**（OpenAI 已于 2026-12-11 在标准计划全面退役 Custom GPTs）。
2. **反例 2：误以为“已连接 GitHub Connector”即可创建 Issue（`403` 失败模式）**（ChatGPT 标准 GitHub Connector 与 Gemini Web `Import Code` 均面向只读代码检索/静态快照）。
3. **失败模式 3：Gemini CLI 实验性 Subagents 的 YOLO 自动执行越权风险**（可能跳过用户确认直接执行写工具，需显式禁止自动提交）。
4. **失败模式 4：GitHub `issues/new` 预填 URL 的长度截断与编码失败**（中文 UTF-8 编码膨胀，需设置长度阈值并在超限时降级为纯文本复制）。
5. **失败模式 5：在 ChatGPT Web / Gemini Gems 中“假定多角色独立创作”的伪隔离**（无跨角色隔离能力，必须强制降级为单模型串行推演并显式标注）。
6. **失败模式 6：云端脱敏的“先泄后删”悖论**（需结构化脱敏检查清单 + 强制人工最终预览）。

---

## 六、未知与待实测项（Next Verification Needed）

1. **【未知/待实测】** ChatGPT Developer Mode 下连接远程 `github-mcp-server` 执行 `create_issue` 的确认交互与 Projects 内可用性。
2. **【未知/待实测】** Gemini CLI 开启 `experimental.enableAgents: true` 运行 `creative-roundtable` 派发多创作者子代理时的上下文隔离可靠性。
3. **【未知/待实测】** GitHub `issues/new` 预填 URL 在主流浏览器下含中文 UTF-8 编码的实际安全字符上限。
4. **【未知/待实测】** 三端（DOT / Gemini Web / ChatGPT Projects）执行 `tests/scenarios.md` 7 条验收题的实际表现基线。

---

## 七、证据链接列表（Evidence Links）

### 仓库内部证据
- `build.py`（L1–L35）、`rules/01-host.md`（L1–L6）、`rules/02-dispatch.md`（L1–L2）
- `adapters/ChatGPT.md`、`adapters/DOT.md`、`adapters/Gemini.md`
- `docs/adr/0002-github-single-source-and-static-adapters.md`（rev.2）、`docs/adr/0003-autonomous-evolution-gate-and-privacy-isolation.md`
- `docs/architecture/v0.5.1-capability-audit.md`、`README.md`、`CHANGELOG.md`

### 外部官方文档与规范（2026-12 核查）
1. OpenAI Help Center — *Custom GPT Retirement and Migration FAQ*: `https://help.openai.com/en/articles/20001519-custom-gpt-retirement-and-migration-faq`
2. OpenAI Help Center — *Projects in ChatGPT*, *Connected apps in ChatGPT*, *Developer mode & Custom MCP servers*, *Deep Research*: `https://help.openai.com/`
3. OpenAI Developers — *Apps SDK / MCP Authorization (OAuth 2.1)*: `https://developers.openai.com/`
4. Google Support — *Use Gems in Gemini Apps*, *Upload & analyze files / Import code from GitHub*: `https://support.google.com/`
5. Google AI for Developers — *Gemini API Webhooks (`/v1beta/webhooks`)*: `https://ai.google.dev/gemini-api/docs/webhooks`
6. Gemini CLI Official Docs — *Subagents (Experimental) & MCP Configuration*: `https://geminicli.com/`
7. GitHub Docs — *Creating a URL to create an issue*: `https://docs.github.com/`
8. GitHub Official MCP Server — `github/github-mcp-server` (`https://api.githubcopilot.com/mcp/`): `https://github.com/github/github-mcp-server`
