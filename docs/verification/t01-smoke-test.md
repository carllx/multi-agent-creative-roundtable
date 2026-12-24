# T01（Issue #11）验证、兼容性测试与宿主阻塞记录

> **分支**：`feat/t01-context-router-and-budget-guard`（PR #22，基于 `main@e0e7bd6`）
> **验证原则**：严格区分静态构建校验、自动化单元测试、Antigravity 子代理兼容性测试与真实外部宿主实测，禁止相互替代或冒充。

---

## 一、最终复测结果（对应最新代码与编译产物）

1. **静态构建与体量校验**（`python3 build.py --check`）：
   - `DOT 0.5.1 OK`、`ChatGPT 0.5.1 OK`、`Gemini 0.5.1 OK`
   - `Budget: rules=10990B (+4.1% vs 10559B), core=11501B (+4.3% vs 11025B) [OK]`
2. **自动化单元测试**（`python3 -m unittest discover -s tests -v`）：
   - **5/5 通过**（`Ran 5 tests in 0.186s - OK`），已覆盖精确 `+20%` 临界值回归：
     - `rules=12670, core=13229` → `warn=False`（`OK`）
     - `rules=12671, core=13229` → `warn=True`（`SUBTRACTION_AUDIT_REQUIRED`）
     - `rules=12670, core=13230` → `warn=True`（`SUBTRACTION_AUDIT_REQUIRED`）
3. **Antigravity 子代理兼容性复测（独立子代理 `c3443405`，基于最新 `dist/creative-roundtable/SKILL.md`）— 通过**：
   - **身份界定**：本机无独立 `dot` 二进制（`which dot` 未找到），无法证明 Antigravity 子代理与外部 DOT 宿主完全等同，故准确标注为 **Antigravity 子代理兼容性测试**，不冒充真实 DOT 宿主实测。
   - **输入 1（`S1` 仅生成任务包）**：输出独立项目标识 `PRJ-SILENT-HOMECOMING-001`、显式跨项目隔离声明、主持指令、公共简报、依赖顺序、逐人子任务（含占位符与填写方）、交付格式与中断恢复指令，**交包即止并声明“会议尚未召开”**。
   - **输入 2（运行卡启动检查）**：输出完整运行卡（`PRJ-LIB-SILENT-RETURN-001`、D13 隔离声明、双轨能力快照分开标注 `证据来源` 与 `运行状态`），按指令止步。

---

## 二、真实外部宿主实测与阻塞诊断（Gemini CLI `0.2.0`）

- **环境与版本**：macOS，`gemini 0.2.0`（Node `v24.3.0`），本地存在 `~/.gemini/oauth_creds.json` 与 `~/.gemini/settings.json`（未修改用户配置，未读取或输出凭证）。
- **网络连通性对照**：`curl -sI --connect-timeout 5 https://generativelanguage.googleapis.com` 返回 `HTTP/2 404`（系统 TCP/TLS 可达）。
- **最小非交互调用诊断**（`gemini -p "Reply with only: OK"`）：
  - **耗时与退出码**：`11.6s`，退出码 `1`
  - **实际错误输出**：`STDERR: '[API Error: exception TypeError: fetch failed sending request]'`
- **阻塞结论**：**Gemini CLI 在当前环境受阻**（Node `fetch` 请求发送失败，此前 11KB 大提示词在重试/等待中触发 45 秒超时）。因真实调用失败，**未执行正式 `S1` 冒烟通过判定，如实记录为外部宿主环境阻塞**。

---

## 三、历史测试记录（基线提交 `f135394`，已被上述最新复测覆盖）

- 在 `f135394`（修复 Code Review 之前，`rules=10924B`, `core=11435B`）时曾执行过：
  - 4/4 单元测试通过；
  - Antigravity 子代理兼容性测试 `b7d84790`（`S1` 仅任务包与运行卡启动检查通过，原误标为 DOT 宿主实测，现已更正为 Antigravity 子代理兼容性测试）；
  - Gemini CLI `0.2.0` 执行 `S1` 发生 45 秒超时（退出码 1）。
