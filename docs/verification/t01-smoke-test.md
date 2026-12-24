# T01（Issue #11）真实宿主冒烟测试与四级验证记录

> **验证基线**：分支 `feat/t01-context-router-and-budget-guard`（基于 `main@e0e7bd6`）
> **验证原则**：严格区分静态构建校验、自动化单元测试、真实宿主冒烟测试，禁止相互替代。

---

## 一、静态构建与自动化测试

1. **`python3 build.py --check`**：
   - `DOT 0.5.1 OK`、`ChatGPT 0.5.1 OK`、`Gemini 0.5.1 OK`
   - `Budget: rules=10924B (+3.5% vs 10559B), core=11435B (+3.7% vs 11025B) [OK]`
2. **`python3 -m unittest discover -s tests -v`**：
   - 4/4 用例通过（固定基线常量、`measure_core_bytes` 排除适配器、超过 `+20%` 触发 `SUBTRACTION_AUDIT_REQUIRED`、`dist` 过期检出）。

---

## 二、真实目标宿主冒烟测试

### 1. DOT 宿主（Antigravity Skill Runner，独立子代理 `b7d84790`）— **通过**
- **输入条件**：仅读取编译产物 `dist/creative-roundtable/SKILL.md`，未读取 `rules/` 或 `docs/`。
- **测试输入 1（`S1` 仅生成任务包）**：`只生成会议提示词，主题为无声回家...`
  - **实测结果**：输出完整静态任务包（主持指令、公共简报、依赖顺序、逐人子任务 `T-A1..T-E2`、交付格式、`[CHECKPOINT]` 中断恢复指令），明确使用占位符并注明填写方（如 `<S1|填写方:主持人>`），**交包即止并声明“会议尚未召开”**。
- **测试输入 2（运行卡启动检查）**：`直接推演：为校园图书馆设计一个无声提醒归还书籍的桌面小物。请先输出完整运行卡并止步...`
  - **实测结果**：输出完整运行卡（含独立 `项目标识` `campus-library-silent-return-01`、`项目扩展`、时间、硬条件、偏好、未知、可用资料、预算、评价依据、停止条件）及双轨`能力快照`（严格分开记录 `证据来源`[本轮实测 vs 宿主声明] 与 `运行状态`[VERIFIED vs NOT_TESTED]），并按指令止步。

### 2. 本地 Gemini CLI（`0.2.0`）— **超时阻塞（真实记录，未冒充通过）**
- **实测命令**：`gemini -p "<dist/Gemini.md + S1 任务>"`
- **实测结果**：`subprocess.TimeoutExpired`（45 秒超时，退出码 1）。
- **结论**：记录为真实宿主环境连通/启动超时阻塞，待后续网络/认证就绪后在 `T06`/`T11` 复测。
