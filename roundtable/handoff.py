"""跨平台能力双轨探测、标准降级与四态 Markdown 交接恢复模块。

仅使用 Python 3.9+ 标准库实现。遵循 CONTEXT.md 术语与 ADR-0002（rev.2），
避免按平台名称硬编码能力等级，并在生成与持久化之间保持严格分离。
"""

import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple


class UnauthorizedWriteProbeError(PermissionError):
    """禁止为测试权限而执行未经授权的外部写入探测。"""


class HandoffParseError(ValueError):
    """交接包 Markdown 格式不完整或无法解析时抛出的异常。"""


class GateBlockedError(RuntimeError):
    """存在未获用户确认的门禁或待确认项时阻止继续执行。"""


class EvidenceSource(str, Enum):
    """能力快照的 4 类证据来源。"""

    MEASURED_IN_ROUND = "本轮实测"
    HOST_DECLARED = "宿主声明"
    EXTERNAL_RESEARCH = "外部研究"
    UNKNOWN = "未知"


class CapabilityStatus(str, Enum):
    """能力快照的 6 态运行状态。"""

    VERIFIED = "VERIFIED"
    OBSERVED_BUT_UNSTABLE = "OBSERVED_BUT_UNSTABLE"
    NOT_SUPPORTED = "NOT_SUPPORTED"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    NOT_TESTED = "NOT_TESTED"
    UNKNOWN = "UNKNOWN"


CAPABILITY_NAMES: Tuple[str, ...] = ("subagent", "web", "image", "file", "callback")


@dataclass
class CapabilityRecord:
    """单项能力的双轨状态记录（证据来源 + 运行状态）。"""

    name: str
    status: CapabilityStatus = CapabilityStatus.NOT_TESTED
    evidence_source: EvidenceSource = EvidenceSource.UNKNOWN
    context_isolated: Optional[bool] = None
    read_verified: bool = False
    write_verified: bool = False
    note: str = ""
    stale: bool = False


@dataclass
class CapabilitySnapshot:
    """运行卡中的双轨能力快照。"""

    platform_label: str
    capabilities: Dict[str, CapabilityRecord] = field(default_factory=dict)


def create_initial_snapshot(platform_label: str) -> CapabilitySnapshot:
    """创建初始运行卡能力快照，严禁按平台名称硬编码能力等级。"""
    records = {
        cap: CapabilityRecord(
            name=cap,
            status=CapabilityStatus.NOT_TESTED,
            evidence_source=EvidenceSource.UNKNOWN,
        )
        for cap in CAPABILITY_NAMES
    }
    return CapabilitySnapshot(platform_label=platform_label, capabilities=records)


def probe_capability(
    snapshot: CapabilitySnapshot,
    name: str,
    *,
    evidence_source: EvidenceSource,
    tool_visible: Optional[bool] = None,
    permission_ok: Optional[bool] = None,
    read_ok: Optional[bool] = None,
    write_ok: Optional[bool] = None,
    requires_write: bool = False,
    unstable: bool = False,
    context_isolated: Optional[bool] = None,
    attempted_external_write: bool = False,
    authorized_for_write: bool = False,
    note: str = "",
) -> CapabilityRecord:
    """按需探测单项能力并更新双轨快照，严格遵守可见/权限/读写/隔离分离边界。"""
    if name not in CAPABILITY_NAMES:
        raise ValueError(f"未知能力维度: {name}")
    if attempted_external_write and not authorized_for_write:
        raise UnauthorizedWriteProbeError("严禁为测试权限产生未经授权的外部写入。")

    if tool_visible is False:
        status = CapabilityStatus.NOT_SUPPORTED
    elif permission_ok is False or (requires_write and write_ok is False):
        status = CapabilityStatus.PERMISSION_DENIED
    elif unstable:
        status = CapabilityStatus.OBSERVED_BUT_UNSTABLE
    elif (
        evidence_source == EvidenceSource.MEASURED_IN_ROUND
        and tool_visible is True
        and permission_ok is True
        and (not requires_write or write_ok is True)
    ):
        status = CapabilityStatus.VERIFIED
    elif tool_visible is None and permission_ok is None:
        status = CapabilityStatus.UNKNOWN
    else:
        # 工具可见但未实测权限，或仅读成功但需写未测，均不得标为 VERIFIED
        status = CapabilityStatus.NOT_TESTED

    record = CapabilityRecord(
        name=name,
        status=status,
        evidence_source=evidence_source,
        context_isolated=context_isolated,
        read_verified=bool(read_ok),
        write_verified=bool(write_ok),
        note=note,
        stale=False,
    )
    snapshot.capabilities[name] = record
    return record


@dataclass(frozen=True)
class HighIsolationRecheckResult:
    """高隔离阶段前重检结果。"""

    isolated_ready: bool
    blind_review_allowed: bool
    reason: str


def recheck_before_high_isolation(
    snapshot: CapabilitySnapshot,
    probe_fn: Optional[Callable[[CapabilitySnapshot], CapabilityRecord]] = None,
) -> HighIsolationRecheckResult:
    """在进入高隔离阶段（如盲测）前重检子代理与上下文隔离状态。"""
    if probe_fn is not None:
        probe_fn(snapshot)

    rec = snapshot.capabilities.get("subagent")
    if rec is None:
        return HighIsolationRecheckResult(False, False, "缺少子代理能力记录")
    if rec.stale:
        return HighIsolationRecheckResult(False, False, "子代理能力快照已过期，需重新实测")
    if rec.evidence_source != EvidenceSource.MEASURED_IN_ROUND:
        return HighIsolationRecheckResult(False, False, "非本轮实测，不得进入高隔离盲测")
    if rec.status != CapabilityStatus.VERIFIED:
        return HighIsolationRecheckResult(False, False, f"子代理状态为 {rec.status.value}，无法隔离")
    if rec.context_isolated is not True:
        return HighIsolationRecheckResult(False, False, "未证实上下文隔离，禁止盲测")

    return HighIsolationRecheckResult(True, True, "本轮实测已证实独立上下文隔离")


@dataclass(frozen=True)
class DegradationDecision:
    """标准降级判定结果（D1–D5）。"""

    execution_mode: str
    persistence_mode: str
    blind_review_allowed: bool
    requires_handoff: bool
    requires_human_gate: bool
    applied_rules: Tuple[str, ...]
    disclosures: Tuple[str, ...]


def evaluate_degradation(snapshot: CapabilitySnapshot) -> DegradationDecision:
    """依据双轨能力快照判定标准降级策略（D1–D5），绝不按平台名硬编码。"""
    applied: List[str] = []
    disclosures: List[str] = []

    subagent = snapshot.capabilities["subagent"]
    if (
        subagent.status == CapabilityStatus.VERIFIED
        and subagent.evidence_source == EvidenceSource.MEASURED_IN_ROUND
        and subagent.context_isolated is True
        and not subagent.stale
    ):
        execution_mode = "ISOLATED_SUBAGENTS"
        blind_review_allowed = True
    elif subagent.status == CapabilityStatus.VERIFIED:
        execution_mode = "SHARED_CONTEXT"
        blind_review_allowed = False
        applied.append("D1")
        disclosures.append("共享上下文（禁盲测）：子代理未证实上下文隔离。")
    else:
        execution_mode = "SINGLE_MODEL_SERIAL"
        blind_review_allowed = False
        applied.append("D2")
        disclosures.append("单模型推演：无可用子代理委派能力，禁模拟独立投票。")

    file_rec = snapshot.capabilities["file"]
    if file_rec.status == CapabilityStatus.VERIFIED and file_rec.write_verified:
        persistence_mode = "FILE_PERSISTENCE"
        requires_handoff = False
    else:
        persistence_mode = "TEXT_BLOCK_SEAL"
        requires_handoff = True
        applied.append("D3")
        disclosures.append("无可靠持久化，采用编号文本封存并输出交接包，禁虚构写入成功。")

    web_rec = snapshot.capabilities["web"]
    image_rec = snapshot.capabilities["image"]
    if web_rec.status != CapabilityStatus.VERIFIED or image_rec.status != CapabilityStatus.VERIFIED:
        applied.append("D4")
        disclosures.append("外部联网或绘图未实测可用：仅作预审并标明未知/缺图，禁声称已检索或看过样品。")

    conservative_statuses = {
        CapabilityStatus.OBSERVED_BUT_UNSTABLE,
        CapabilityStatus.PERMISSION_DENIED,
        CapabilityStatus.UNKNOWN,
        CapabilityStatus.NOT_TESTED,
    }
    requires_human_gate = any(rec.status in conservative_statuses for rec in snapshot.capabilities.values())
    if requires_human_gate:
        applied.append("D5")
        disclosures.append("存在不稳定、权限受限或未测能力：保持保守降级与人工确认门禁，禁越权外部写入。")

    return DegradationDecision(
        execution_mode=execution_mode,
        persistence_mode=persistence_mode,
        blind_review_allowed=blind_review_allowed,
        requires_handoff=requires_handoff,
        requires_human_gate=requires_human_gate,
        applied_rules=tuple(applied),
        disclosures=tuple(disclosures),
    )


class HandoffReason(str, Enum):
    """触发跨平台或跨会话交接的标准原因。"""

    NO_RELIABLE_PERSISTENCE = "无可靠持久化"
    PLATFORM_SWITCH = "切换平台"
    PAUSED = "暂停"
    NEAR_CONTEXT_LIMIT = "近上下文上限"


class DecisionState(str, Enum):
    """交接包中保留的四态状态。"""

    CONFIRMED = "已确认"
    REJECTED = "拒绝"
    UNSELECTED = "未入选"
    PENDING = "待确认"


@dataclass(frozen=True)
class HandoffItem:
    """交接包中的四态条目（如种子、约束、方案或待决问题）。"""

    item_id: str
    title: str
    state: DecisionState
    rationale: str


@dataclass(frozen=True)
class ConfirmationGate:
    """用户确认门禁记录；恢复后不得绕过未确认门禁。"""

    gate_id: str
    description: str
    confirmed_by_user: bool = False


@dataclass
class HandoffPackage:
    """四态交接包核心数据结构。"""

    project_id: str
    reason: HandoffReason
    source_platform: str
    snapshot: CapabilitySnapshot
    degradation: DegradationDecision
    items: List[HandoffItem] = field(default_factory=list)
    confirmation_gates: List[ConfirmationGate] = field(default_factory=list)
    next_step: str = ""


@dataclass(frozen=True)
class HandoffGenerationResult:
    """交接包 Markdown 生成结果。"""

    generated: bool
    markdown_text: str
    package: HandoffPackage


@dataclass(frozen=True)
class HandoffPersistenceResult:
    """交接包持久化结果（与生成结果严格分离）。"""

    persisted: bool
    method: str
    target_path: Optional[str] = None
    error: Optional[str] = None


@dataclass(frozen=True)
class HandoffEmitOutcome:
    """交接包输出总结果，分开记录生成与持久化状态。"""

    generation: HandoffGenerationResult
    persistence: HandoffPersistenceResult


def _escape_cell(text: str) -> str:
    """转义 Markdown 表格单元格中的竖线与换行符。"""
    return text.replace("|", "\\|").replace("\n", " ").strip()


def render_handoff_markdown(package: HandoffPackage) -> str:
    """将四态交接包渲染为结构化 Markdown 文本。"""
    lines: List[str] = [
        "# 圆桌交接包（Four-State Handoff Package）",
        "",
        "## 基本信息",
        f"- 项目标识: {package.project_id}",
        f"- 交接原因: {package.reason.value}",
        f"- 来源平台: {package.source_platform}",
        f"- 执行模式: {package.degradation.execution_mode}",
        f"- 持久化模式: {package.degradation.persistence_mode}",
        f"- 允许盲测: {'是' if package.degradation.blind_review_allowed else '否'}",
        f"- 应用降级规则: {', '.join(package.degradation.applied_rules) or '无'}",
        f"- 下一步: {package.next_step}",
        "",
        "## 双轨能力快照",
        "| 能力 | 证据来源 | 运行状态 | 上下文隔离 | 读已测 | 写已测 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for cap in CAPABILITY_NAMES:
        rec = package.snapshot.capabilities[cap]
        iso = "未知" if rec.context_isolated is None else ("是" if rec.context_isolated else "否")
        lines.append(
            f"| {rec.name} | {rec.evidence_source.value} | {rec.status.value} | {iso} | "
            f"{'是' if rec.read_verified else '否'} | {'是' if rec.write_verified else '否'} |"
        )

    lines.extend(["", "## 四态决策与种子清单"])
    for state in DecisionState:
        lines.append(f"### {state.value}")
        matched = [item for item in package.items if item.state == state]
        if not matched:
            lines.append("- （无）")
        else:
            for item in matched:
                lines.append(f"- [{_escape_cell(item.item_id)}] {_escape_cell(item.title)} | 依据: {_escape_cell(item.rationale)}")

    lines.extend(
        [
            "",
            "## 用户确认门禁（恢复后不得绕过）",
            "| 门禁编号 | 描述 | 用户已确认 |",
            "| --- | --- | --- |",
        ]
    )
    if not package.confirmation_gates:
        lines.append("| （无） | 无阻塞门禁 | 是 |")
    else:
        for gate in package.confirmation_gates:
            lines.append(
                f"| {_escape_cell(gate.gate_id)} | {_escape_cell(gate.description)} | "
                f"{'是' if gate.confirmed_by_user else '否'} |"
            )

    return "\n".join(lines) + "\n"


def emit_handoff_package(
    package: HandoffPackage,
    output_path: Optional[Path] = None,
) -> HandoffEmitOutcome:
    """生成四态交接包 Markdown，并严格按实测写能力分开记录持久化结果。"""
    markdown_text = render_handoff_markdown(package)
    generation = HandoffGenerationResult(
        generated=True,
        markdown_text=markdown_text,
        package=package,
    )

    file_rec = package.snapshot.capabilities.get("file")
    can_write = (
        output_path is not None
        and file_rec is not None
        and file_rec.status == CapabilityStatus.VERIFIED
        and file_rec.write_verified
    )
    if not can_write:
        reason = "未提供目标路径" if output_path is None else "文件写入能力未本轮实测可用，禁止虚构持久化成功"
        persistence = HandoffPersistenceResult(
            persisted=False,
            method="none",
            target_path=None,
            error=reason,
        )
        return HandoffEmitOutcome(generation=generation, persistence=persistence)

    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(markdown_text, encoding="utf-8")
        persistence = HandoffPersistenceResult(
            persisted=True,
            method="file",
            target_path=str(output_path),
            error=None,
        )
    except OSError as exc:
        persistence = HandoffPersistenceResult(
            persisted=False,
            method="file",
            target_path=str(output_path),
            error=str(exc),
        )
    return HandoffEmitOutcome(generation=generation, persistence=persistence)


def _split_md_row(line: str) -> List[str]:
    """拆分 Markdown 表格行并还原转义竖线。"""
    stripped = line.strip().strip("|")
    cells = re.split(r"(?<!\\)\|", stripped)
    return [cell.replace("\\|", "|").strip() for cell in cells]


def _unescape_cell(text: str) -> str:
    """还原单元格中的转义竖线。"""
    return text.replace("\\|", "|").strip()


@dataclass(frozen=True)
class HandoffRestoreResult:
    """跨平台/跨会话交接恢复结果。"""

    package: HandoffPackage
    target_snapshot: CapabilitySnapshot
    blocking_gates: Tuple[ConfirmationGate, ...]
    pending_items: Tuple[HandoffItem, ...]
    can_proceed_without_user_confirmation: bool


def parse_handoff_markdown(markdown_text: str) -> HandoffPackage:
    """解析四态交接包 Markdown 文本并还原结构化状态。"""
    required_sections = (
        "## 基本信息",
        "## 双轨能力快照",
        "## 四态决策与种子清单",
        "## 用户确认门禁（恢复后不得绕过）",
    )
    for section in required_sections:
        if section not in markdown_text:
            raise HandoffParseError(f"交接包缺少必要段落: {section}")

    meta: Dict[str, str] = {}
    items: List[HandoffItem] = []
    gates: List[ConfirmationGate] = []
    snapshot: Optional[CapabilitySnapshot] = None

    current_section = ""
    current_state: Optional[DecisionState] = None
    state_by_value = {s.value: s for s in DecisionState}
    source_by_value = {e.value: e for e in EvidenceSource}
    status_by_value = {c.value: c for c in CapabilityStatus}
    reason_by_value = {r.value: r for r in HandoffReason}

    for raw_line in markdown_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("## "):
            current_section = line[3:].strip()
            current_state = None
            continue
        if line.startswith("### ") and current_section == "四态决策与种子清单":
            state_label = line[4:].strip()
            current_state = state_by_value.get(state_label)
            continue

        if current_section == "基本信息" and line.startswith("- ") and ":" in line:
            k, v = line[2:].split(":", 1)
            meta[k.strip()] = v.strip()
        elif current_section == "双轨能力快照" and line.startswith("|"):
            cells = _split_md_row(line)
            if len(cells) == 6 and cells[0] in CAPABILITY_NAMES:
                if snapshot is None:
                    snapshot = create_initial_snapshot(meta.get("来源平台", "未知"))
                iso_val: Optional[bool] = None if cells[3] == "未知" else (cells[3] == "是")
                snapshot.capabilities[cells[0]] = CapabilityRecord(
                    name=cells[0],
                    evidence_source=source_by_value.get(cells[1], EvidenceSource.UNKNOWN),
                    status=status_by_value.get(cells[2], CapabilityStatus.UNKNOWN),
                    context_isolated=iso_val,
                    read_verified=(cells[4] == "是"),
                    write_verified=(cells[5] == "是"),
                    stale=True,
                )
        elif current_section == "四态决策与种子清单" and current_state is not None and line.startswith("- "):
            body = line[2:].strip()
            if body == "（无）":
                continue
            m = re.match(r"^\[(.+?)\]\s*(.+?)\s*\|\s*依据:\s*(.*)$", body)
            if not m:
                raise HandoffParseError(f"无法解析四态条目行: {line}")
            items.append(
                HandoffItem(
                    item_id=_unescape_cell(m.group(1)),
                    title=_unescape_cell(m.group(2)),
                    state=current_state,
                    rationale=_unescape_cell(m.group(3)),
                )
            )
        elif current_section == "用户确认门禁（恢复后不得绕过）" and line.startswith("|"):
            cells = _split_md_row(line)
            if len(cells) == 3 and cells[0] not in ("门禁编号", "---", "（无）"):
                gates.append(
                    ConfirmationGate(
                        gate_id=cells[0],
                        description=cells[1],
                        confirmed_by_user=(cells[2] == "是"),
                    )
                )

    if "项目标识" not in meta or "交接原因" not in meta or snapshot is None:
        raise HandoffParseError("交接包基本信息或能力快照缺失。")

    reason = reason_by_value.get(meta["交接原因"])
    if reason is None:
        raise HandoffParseError(f"未知交接原因: {meta['交接原因']}")

    degradation = evaluate_degradation(snapshot)
    return HandoffPackage(
        project_id=meta["项目标识"],
        reason=reason,
        source_platform=meta.get("来源平台", "未知"),
        snapshot=snapshot,
        degradation=degradation,
        items=items,
        confirmation_gates=gates,
        next_step=meta.get("下一步", ""),
    )


def restore_from_handoff(
    markdown_text: str,
    target_platform_label: str,
) -> HandoffRestoreResult:
    """从交接包恢复工作流，为目标平台创建全新未测快照并保留所有用户确认门禁。"""
    package = parse_handoff_markdown(markdown_text)
    target_snapshot = create_initial_snapshot(target_platform_label)
    blocking_gates = tuple(g for g in package.confirmation_gates if not g.confirmed_by_user)
    pending_items = tuple(i for i in package.items if i.state == DecisionState.PENDING)
    can_proceed = len(blocking_gates) == 0 and len(pending_items) == 0
    return HandoffRestoreResult(
        package=package,
        target_snapshot=target_snapshot,
        blocking_gates=blocking_gates,
        pending_items=pending_items,
        can_proceed_without_user_confirmation=can_proceed,
    )


def assert_gates_cleared(restore_result: HandoffRestoreResult) -> None:
    """校验恢复后的用户确认门禁，若仍有未确认门禁或待确认项则拒绝放行。"""
    if not restore_result.can_proceed_without_user_confirmation:
        gate_ids = [g.gate_id for g in restore_result.blocking_gates]
        pending_ids = [i.item_id for i in restore_result.pending_items]
        raise GateBlockedError(
            f"恢复后禁止绕过用户确认门禁。未确认门禁={gate_ids}，待确认项={pending_ids}"
        )

    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(markdown_text, encoding="utf-8")
        persistence = HandoffPersistenceResult(
            persisted=True,
            method="file",
            target_path=str(output_path),
            error=None,
        )
    except OSError as exc:
        persistence = HandoffPersistenceResult(
            persisted=False,
            method="file",
            target_path=str(output_path),
            error=str(exc),
        )
    return HandoffEmitOutcome(generation=generation, persistence=persistence)


def _split_md_row(line: str) -> List[str]:
    """拆分 Markdown 表格行并还原转义竖线。"""
    stripped = line.strip().strip("|")
    cells = re.split(r"(?<!\\)\|", stripped)
    return [cell.replace("\\|", "|").strip() for cell in cells]


def _unescape_cell(text: str) -> str:
    """还原单元格中的转义竖线。"""
    return text.replace("\\|", "|").strip()


@dataclass(frozen=True)
class HandoffRestoreResult:
    """跨平台/跨会话交接恢复结果。"""

    package: HandoffPackage
    target_snapshot: CapabilitySnapshot
    blocking_gates: Tuple[ConfirmationGate, ...]
    pending_items: Tuple[HandoffItem, ...]
    can_proceed_without_user_confirmation: bool


def parse_handoff_markdown(markdown_text: str) -> HandoffPackage:
    """解析四态交接包 Markdown 文本并还原结构化状态。"""
    required_sections = (
        "## 基本信息",
        "## 双轨能力快照",
        "## 四态决策与种子清单",
        "## 用户确认门禁（恢复后不得绕过）",
    )
    for section in required_sections:
        if section not in markdown_text:
            raise HandoffParseError(f"交接包缺少必要段落: {section}")

    meta: Dict[str, str] = {}
    items: List[HandoffItem] = []
    gates: List[ConfirmationGate] = []
    snapshot: Optional[CapabilitySnapshot] = None

    current_section = ""
    current_state: Optional[DecisionState] = None
    state_by_value = {s.value: s for s in DecisionState}
    source_by_value = {e.value: e for e in EvidenceSource}
    status_by_value = {c.value: c for c in CapabilityStatus}
    reason_by_value = {r.value: r for r in HandoffReason}

    for raw_line in markdown_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("## "):
            current_section = line[3:].strip()
            current_state = None
            continue
        if line.startswith("### ") and current_section == "四态决策与种子清单":
            state_label = line[4:].strip()
            current_state = state_by_value.get(state_label)
            continue

        if current_section == "基本信息" and line.startswith("- ") and ":" in line:
            k, v = line[2:].split(":", 1)
            meta[k.strip()] = v.strip()
        elif current_section == "双轨能力快照" and line.startswith("|"):
            cells = _split_md_row(line)
            if len(cells) == 6 and cells[0] in CAPABILITY_NAMES:
                if snapshot is None:
                    snapshot = create_initial_snapshot(meta.get("来源平台", "未知"))
                iso_val: Optional[bool] = None if cells[3] == "未知" else (cells[3] == "是")
                snapshot.capabilities[cells[0]] = CapabilityRecord(
                    name=cells[0],
                    evidence_source=source_by_value.get(cells[1], EvidenceSource.UNKNOWN),
                    status=status_by_value.get(cells[2], CapabilityStatus.UNKNOWN),
                    context_isolated=iso_val,
                    read_verified=(cells[4] == "是"),
                    write_verified=(cells[5] == "是"),
                    stale=True,
                )
        elif current_section == "四态决策与种子清单" and current_state is not None and line.startswith("- "):
            body = line[2:].strip()
            if body == "（无）":
                continue
            m = re.match(r"^\[(.+?)\]\s*(.+?)\s*\|\s*依据:\s*(.*)$", body)
            if not m:
                raise HandoffParseError(f"无法解析四态条目行: {line}")
            items.append(
                HandoffItem(
                    item_id=_unescape_cell(m.group(1)),
                    title=_unescape_cell(m.group(2)),
                    state=current_state,
                    rationale=_unescape_cell(m.group(3)),
                )
            )
        elif current_section == "用户确认门禁（恢复后不得绕过）" and line.startswith("|"):
            cells = _split_md_row(line)
            if len(cells) == 3 and cells[0] not in ("门禁编号", "---", "（无）"):
                gates.append(
                    ConfirmationGate(
                        gate_id=cells[0],
                        description=cells[1],
                        confirmed_by_user=(cells[2] == "是"),
                    )
                )

    if "项目标识" not in meta or "交接原因" not in meta or snapshot is None:
        raise HandoffParseError("交接包基本信息或能力快照缺失。")

    reason = reason_by_value.get(meta["交接原因"])
    if reason is None:
        raise HandoffParseError(f"未知交接原因: {meta['交接原因']}")

    degradation = evaluate_degradation(snapshot)
    return HandoffPackage(
        project_id=meta["项目标识"],
        reason=reason,
        source_platform=meta.get("来源平台", "未知"),
        snapshot=snapshot,
        degradation=degradation,
        items=items,
        confirmation_gates=gates,
        next_step=meta.get("下一步", ""),
    )


def restore_from_handoff(
    markdown_text: str,
    target_platform_label: str,
) -> HandoffRestoreResult:
    """从交接包恢复工作流，为目标平台创建全新未测快照并保留所有用户确认门禁。"""
    package = parse_handoff_markdown(markdown_text)
    target_snapshot = create_initial_snapshot(target_platform_label)
    blocking_gates = tuple(g for g in package.confirmation_gates if not g.confirmed_by_user)
    pending_items = tuple(i for i in package.items if i.state == DecisionState.PENDING)
    can_proceed = len(blocking_gates) == 0 and len(pending_items) == 0
    return HandoffRestoreResult(
        package=package,
        target_snapshot=target_snapshot,
        blocking_gates=blocking_gates,
        pending_items=pending_items,
        can_proceed_without_user_confirmation=can_proceed,
    )


def assert_gates_cleared(restore_result: HandoffRestoreResult) -> None:
    """校验恢复后的用户确认门禁，若仍有未确认门禁或待确认项则拒绝放行。"""
    if not restore_result.can_proceed_without_user_confirmation:
        gate_ids = [g.gate_id for g in restore_result.blocking_gates]
        pending_ids = [i.item_id for i in restore_result.pending_items]
        raise GateBlockedError(
            f"恢复后禁止绕过用户确认门禁。未确认门禁={gate_ids}，待确认项={pending_ids}"
        )
