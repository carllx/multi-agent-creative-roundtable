"""独立评价裁决与项目扩展接缝模块（纯 Python 3.9+ 标准库）。"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Sequence


class ValueMode(str, Enum):
    """项目扩展的价值判据模式。"""

    COMMERCIAL = "commercial"
    NON_COMMERCIAL = "non_commercial"


class ConditionStatus(str, Enum):
    """硬条件或门槛项的逐条核验状态。"""

    SATISFIED = "satisfied"
    CONFLICT = "conflict"
    UNKNOWN = "unknown"


class VerdictStatus(str, Enum):
    """总监裁决结论枚举（允许零入选）。"""

    ENTER_PROTOTYPE = "进入原型"
    TARGETED_REWORK = "定点返工"
    KEEP_SEED = "保留种子"
    REJECT = "淘汰"


class DraftOrigin(str, Enum):
    """候选作品的来源阶段。"""

    ORIGINAL = "original"
    SELF_REVISION = "self_revision"
    CROSS_REVISION = "cross_revision"
    STANDALONE = "standalone"


@dataclass(frozen=True)
class ProjectExtension:
    """外围项目扩展契约，承载商业合规、生产报价、文化背景与价值判据。"""

    project_id: str
    value_mode: ValueMode
    hard_conditions: tuple[str, ...] = ()
    commercial_compliance: dict[str, str] = field(default_factory=dict)
    production_quote: dict[str, str] = field(default_factory=dict)
    cultural_context: dict[str, str] = field(default_factory=dict)
    value_criteria: tuple[str, ...] = ()

    @classmethod
    def from_markdown(cls, text: str) -> "ProjectExtension":
        """从符合 templates/extension.md 格式的文本解析项目扩展配置。"""
        project_id = _extract_field(text, r"项目标识（project_id）")
        raw_mode = _extract_field(text, r"价值模式（value_mode）")
        if not project_id:
            raise ValueError("项目扩展缺少有效的 project_id。")
        normalized_mode = raw_mode.strip().strip("`")
        if normalized_mode not in (ValueMode.COMMERCIAL.value, ValueMode.NON_COMMERCIAL.value):
            raise ValueError(f"无效的 value_mode：{raw_mode!r}，必须为 commercial 或 non_commercial。")

        sections = _split_markdown_sections(text)
        hard_conditions = tuple(
            val for _, val in _parse_kv_bullets(sections.get("1", "")) if val
        )
        commercial_compliance = dict(_parse_kv_bullets(sections.get("2", "")))
        production_quote = dict(_parse_kv_bullets(sections.get("3", "")))
        cultural_context = dict(_parse_kv_bullets(sections.get("4", "")))
        value_criteria = _filter_value_criteria_by_mode(
            sections.get("5", ""), ValueMode(normalized_mode)
        )
        return cls(
            project_id=project_id,
            value_mode=ValueMode(normalized_mode),
            hard_conditions=hard_conditions,
            commercial_compliance=commercial_compliance,
            production_quote=production_quote,
            cultural_context=cultural_context,
            value_criteria=value_criteria,
        )


def _filter_value_criteria_by_mode(section_text: str, mode: ValueMode) -> tuple[str, ...]:
    """按 value_mode 过滤第 5 节价值判据，避免混入异模式判据。"""
    if "若为" not in section_text:
        return tuple(val for _, val in _parse_kv_bullets(section_text) if val)

    target_marker = f"`{mode.value}`"
    active = False
    selected_lines: list[str] = []
    for line in section_text.splitlines():
        if re.match(r"^\s*-\s*\*\*若为", line):
            active = target_marker in line
            continue
        if active:
            selected_lines.append(line)
    return tuple(val for _, val in _parse_kv_bullets("\n".join(selected_lines)) if val)


def _extract_field(text: str, label_pattern: str) -> str:
    """从 Markdown 列表项中提取指定字段值。"""
    pattern = re.compile(rf"^\s*-\s*\*\*{label_pattern}\*\*\s*[：:]\s*(.*)$", re.MULTILINE)
    match = pattern.search(text)
    return match.group(1).strip() if match else ""


def _split_markdown_sections(text: str) -> dict[str, str]:
    """按 '### <编号>.' 标题切分扩展模板段落。"""
    sections: dict[str, str] = {}
    current_key = ""
    buf: list[str] = []
    for line in text.splitlines():
        header = re.match(r"^\s*###\s*(\d+)\.", line)
        if header:
            if current_key:
                sections[current_key] = "\n".join(buf)
            current_key = header.group(1)
            buf = []
        elif current_key:
            buf.append(line)
    if current_key:
        sections[current_key] = "\n".join(buf)
    return sections


def _parse_kv_bullets(section_text: str) -> list[tuple[str, str]]:
    """提取段落中的键值对条目。"""
    items: list[tuple[str, str]] = []
    for line in section_text.splitlines():
        match = re.match(r"^\s*-\s*(.+?)[：:]\s*(.*)$", line)
        if match:
            key = match.group(1).strip().strip("*")
            val = match.group(2).strip()
            if val:
                items.append((key, val))
    return items


@dataclass(frozen=True)
class FactCard:
    """与作品配套的等长事实卡。"""

    candidate_id: str
    summary: str
    material_or_form: str = ""
    cost_or_quote_basis: str = ""
    evidence_notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class HardConditionCheck:
    """单条硬条件的核验记录。"""

    condition: str
    status: ConditionStatus
    evidence: str = ""


@dataclass(frozen=True)
class ThresholdItem:
    """D11 单项门槛的核验记录（含证据、反证与未知）。"""

    status: ConditionStatus
    evidence: str = ""
    counter_evidence: str = ""
    unknowns: str = ""


@dataclass(frozen=True)
class D11Thresholds:
    """D11 四项创意候选门槛及仅文案变化标记。"""

    real_contradiction: ThresholdItem
    method_change: ThresholdItem
    core_removal_effect: ThresholdItem
    audience_value: ThresholdItem
    only_copywriting_changed: bool = False

    def items_with_names(self) -> tuple[tuple[str, ThresholdItem], ...]:
        """返回带中文名称的四项门槛列表，便于统一遍历检查。"""
        return (
            ("回应的真实矛盾", self.real_contradiction),
            ("艺术方法改变之处", self.method_change),
            ("移除核心观念后的变化", self.core_removal_effect),
            ("对目标受众的实际价值", self.audience_value),
        )


@dataclass(frozen=True)
class EvaluationReviewers:
    """评审角色与视角隔离输入。"""

    host_is_director: bool = False
    author_identity_exposed: bool = False
    is_pre_review: bool = False
    claim_independent_blind: bool = False
    human_aesthetic_notes: tuple[str, ...] = ()
    model_predictions: tuple[str, ...] = ()
    author_self_reports: tuple[str, ...] = ()


@dataclass(frozen=True)
class CandidateInput:
    """独立评审输入的单个候选作品与证据。"""

    candidate_id: str
    title: str
    draft_origin: DraftOrigin
    concrete_visual: str
    core_difference: str
    strongest_appeal: str
    biggest_gap: str
    fact_card: FactCard
    has_visual: bool = True
    visual_drift: bool = False
    has_prototype: bool = False
    has_market_evidence: bool = False
    hard_condition_checks: tuple[HardConditionCheck, ...] = ()
    d11_thresholds: Optional[D11Thresholds] = None
    aesthetic_score: Optional[float] = None
    good_idea_for_seed_reflow: bool = False
    seed_restart_condition: str = ""
    chain_s_to_value: tuple[str, ...] = ()
    weakest_link: str = ""
    lowest_cost_falsification_test: str = ""


@dataclass(frozen=True)
class ReviewGovernance:
    """盲评隔离校验、偏差披露与视角分列结果。"""

    blind_review_valid: bool
    disclosure_required: bool
    disclosure_message: str
    human_aesthetic_notes: tuple[str, ...]
    model_predictions: tuple[str, ...]
    author_self_reports: tuple[str, ...]
    simulated_consumer_proves_purchase: bool = False


@dataclass(frozen=True)
class SeedReflowItem:
    """暂不适配当前委托的好创意留种回流记录。"""

    candidate_id: str
    seed_summary: str
    restart_condition: str
    conflict_reason: str


@dataclass(frozen=True)
class ProcessClue:
    """移交学习与进化模块的过程问题或负结果线索。"""

    category: str
    candidate_id: str
    detail: str


@dataclass(frozen=True)
class CandidateVerdict:
    """单案裁决结果。"""

    candidate_id: str
    title: str
    draft_origin: DraftOrigin
    verdict: VerdictStatus
    text_only_preview: bool
    visual_status: ConditionStatus
    market_status: ConditionStatus
    can_claim_sellable: bool
    applied_value_mode: ValueMode
    applied_value_criteria: tuple[str, ...]
    hard_condition_vetoed: bool
    reasons: tuple[str, ...]
    unknowns: tuple[str, ...]


@dataclass(frozen=True)
class EvaluationReport:
    """独立评价裁决完整输出。"""

    project_id: str
    value_mode: ValueMode
    standalone_mode: bool
    governance: ReviewGovernance
    fact_cards_equal_length: bool
    fact_card_length_warning: str
    verdicts: tuple[CandidateVerdict, ...]
    winner_candidate_id: Optional[str]
    selected_count: int
    seed_reflows: tuple[SeedReflowItem, ...]
    process_clues: tuple[ProcessClue, ...]


def validate_review_governance(reviewers: EvaluationReviewers) -> ReviewGovernance:
    """校验盲评隔离边界，阻断作者暴露后的盲评声明并生成偏差披露。"""
    if reviewers.claim_independent_blind and (
        reviewers.author_identity_exposed or reviewers.is_pre_review
    ):
        raise ValueError("作者身份已暴露或处于非盲评预审状态，严禁宣称独立盲评。")

    blind_valid = not reviewers.author_identity_exposed and not reviewers.is_pre_review
    disclosures: list[str] = []
    if reviewers.host_is_director:
        disclosures.append("主持人兼任总监")
    if reviewers.author_identity_exposed or reviewers.is_pre_review:
        disclosures.append("非盲评预审（作者身份已暴露，存在潜在偏差，不可冒充独立盲评）")

    return ReviewGovernance(
        blind_review_valid=blind_valid,
        disclosure_required=bool(disclosures),
        disclosure_message="；".join(disclosures),
        human_aesthetic_notes=reviewers.human_aesthetic_notes,
        model_predictions=reviewers.model_predictions,
        author_self_reports=reviewers.author_self_reports,
        simulated_consumer_proves_purchase=False,
    )


def check_fact_card_lengths(
    candidates: Sequence[CandidateInput], max_ratio_diff: float = 0.25
) -> tuple[bool, str]:
    """核查各候选等长事实卡的篇幅是否基本一致。"""
    if len(candidates) <= 1:
        return True, ""
    lengths = [len(c.fact_card.summary.strip()) for c in candidates]
    min_len, max_len = min(lengths), max(lengths)
    if min_len == 0:
        return False, "存在空事实卡，请补全等长事实卡后再作横向比较。"
    if (max_len - min_len) / min_len > max_ratio_diff:
        return False, f"事实卡长度差异过大（{min_len} vs {max_len} 字符），需对齐等长信息。"
    return True, ""


def _evaluate_single_candidate(
    extension: ProjectExtension,
    candidate: CandidateInput,
) -> tuple[CandidateVerdict, Optional[SeedReflowItem], list[ProcessClue]]:
    """对单个候选方案执行硬条件先决、图稿核查与 D11 门槛裁决。"""
    reasons: list[str] = []
    unknowns: list[str] = []
    clues: list[ProcessClue] = []
    seed_reflow: Optional[SeedReflowItem] = None

    text_only_preview = not candidate.has_visual
    visual_status = ConditionStatus.SATISFIED if candidate.has_visual else ConditionStatus.UNKNOWN
    market_status = (
        ConditionStatus.SATISFIED if candidate.has_market_evidence else ConditionStatus.UNKNOWN
    )
    if text_only_preview:
        unknowns.append("缺图仅作文字预审，视觉与市场项标为未知（不打零分）")

    # 1. 硬条件先决检查（不可用总分或审美高分抵消硬伤）
    hard_conflicts = [
        hc for hc in candidate.hard_condition_checks if hc.status == ConditionStatus.CONFLICT
    ]
    hard_unknowns = [
        hc for hc in candidate.hard_condition_checks if hc.status == ConditionStatus.UNKNOWN
    ]
    for hc in hard_unknowns:
        unknowns.append(f"硬条件未知：{hc.condition}")

    hard_vetoed = bool(hard_conflicts)
    if hard_vetoed:
        conflict_desc = "；".join(
            f"{hc.condition}（{hc.evidence or '冲突'}）" for hc in hard_conflicts
        )
        reasons.append(f"硬条件冲突一票否决（禁总分抵硬伤）：{conflict_desc}")
        if candidate.good_idea_for_seed_reflow:
            verdict = VerdictStatus.KEEP_SEED
            seed_reflow = SeedReflowItem(
                candidate_id=candidate.candidate_id,
                seed_summary=f"{candidate.title}：{candidate.core_difference}",
                restart_condition=candidate.seed_restart_condition or "当委托放宽对应硬条件时重启",
                conflict_reason=conflict_desc,
            )
        else:
            verdict = VerdictStatus.REJECT
        return (
            _build_verdict(
                extension,
                candidate,
                verdict,
                text_only_preview,
                visual_status,
                market_status,
                hard_vetoed,
                reasons,
                unknowns,
            ),
            seed_reflow,
            clues,
        )

    # 2. 图稿漂移优先修图
    if candidate.visual_drift:
        reasons.append("图稿与文字方案存在图像漂移，须先修图再评审")
        clues.append(ProcessClue("visual_drift", candidate.candidate_id, "图稿一致性核查未通过"))
        return (
            _build_verdict(
                extension,
                candidate,
                VerdictStatus.TARGETED_REWORK,
                text_only_preview,
                ConditionStatus.CONFLICT,
                market_status,
                False,
                reasons,
                unknowns,
            ),
            None,
            clues,
        )

    # 3. D11 四项门槛与仅文案变化检查
    thresholds = candidate.d11_thresholds
    d11_conflicts: list[str] = []
    d11_unknowns: list[str] = []
    if thresholds is not None:
        if thresholds.only_copywriting_changed:
            reasons.append("移除或替换后仅文案变化，退回创作定点返工")
            return (
                _build_verdict(
                    extension,
                    candidate,
                    VerdictStatus.TARGETED_REWORK,
                    text_only_preview,
                    visual_status,
                    market_status,
                    False,
                    reasons,
                    unknowns,
                ),
                None,
                clues,
            )
        for name, item in thresholds.items_with_names():
            if item.status == ConditionStatus.CONFLICT:
                d11_conflicts.append(f"{name}（{item.counter_evidence or '不成立'}）")
            elif item.status == ConditionStatus.UNKNOWN:
                d11_unknowns.append(name)
                unknowns.append(f"D11 未知：{name}")

    if d11_conflicts:
        reasons.append(f"未通过 D11 候选门槛：{'；'.join(d11_conflicts)}")
        if candidate.good_idea_for_seed_reflow:
            verdict = VerdictStatus.KEEP_SEED
            seed_reflow = SeedReflowItem(
                candidate_id=candidate.candidate_id,
                seed_summary=f"{candidate.title}：{candidate.core_difference}",
                restart_condition=candidate.seed_restart_condition or "补充核心验证条件后重启",
                conflict_reason="；".join(d11_conflicts),
            )
        else:
            verdict = VerdictStatus.REJECT
    elif text_only_preview or hard_unknowns or d11_unknowns:
        reasons.append("存在未知项或缺图预审限制，需补齐证据后再决定是否进入原型")
        verdict = VerdictStatus.TARGETED_REWORK
    else:
        reasons.append(f"通过硬条件与 D11 门槛（判据模式：{extension.value_mode.value}）")
        verdict = VerdictStatus.ENTER_PROTOTYPE

    return (
        _build_verdict(
            extension,
            candidate,
            verdict,
            text_only_preview,
            visual_status,
            market_status,
            False,
            reasons,
            unknowns,
        ),
        seed_reflow,
        clues,
    )


def _build_verdict(
    extension: ProjectExtension,
    candidate: CandidateInput,
    verdict: VerdictStatus,
    text_only_preview: bool,
    visual_status: ConditionStatus,
    market_status: ConditionStatus,
    hard_vetoed: bool,
    reasons: list[str],
    unknowns: list[str],
) -> CandidateVerdict:
    """组装不可宣称伪可售的候选裁决对象。"""
    can_sell = (
        extension.value_mode == ValueMode.COMMERCIAL
        and verdict == VerdictStatus.ENTER_PROTOTYPE
        and candidate.has_prototype
        and candidate.has_market_evidence
    )
    return CandidateVerdict(
        candidate_id=candidate.candidate_id,
        title=candidate.title,
        draft_origin=candidate.draft_origin,
        verdict=verdict,
        text_only_preview=text_only_preview,
        visual_status=visual_status,
        market_status=market_status,
        can_claim_sellable=can_sell,
        applied_value_mode=extension.value_mode,
        applied_value_criteria=extension.value_criteria,
        hard_condition_vetoed=hard_vetoed,
        reasons=tuple(reasons),
        unknowns=tuple(unknowns),
    )


def evaluate_candidates(
    extension: ProjectExtension,
    candidates: Sequence[CandidateInput],
    reviewers: EvaluationReviewers,
    standalone_mode: bool = True,
) -> EvaluationReport:
    """独立运行作品评价与裁决闭环，按项目扩展切换价值判据。"""
    governance = validate_review_governance(reviewers)
    equal_len, len_warning = check_fact_card_lengths(candidates)

    verdicts: list[CandidateVerdict] = []
    seed_reflows: list[SeedReflowItem] = []
    process_clues: list[ProcessClue] = []

    if governance.disclosure_required and not governance.blind_review_valid:
        process_clues.append(
            ProcessClue("non_blind_disclosure", "*", governance.disclosure_message)
        )

    score_by_id = {c.candidate_id: (c.aesthetic_score or 0.0) for c in candidates}
    for candidate in candidates:
        v, reflow, clues = _evaluate_single_candidate(extension, candidate)
        verdicts.append(v)
        if reflow is not None:
            seed_reflows.append(reflow)
        process_clues.extend(clues)

    eligible = [v for v in verdicts if v.verdict == VerdictStatus.ENTER_PROTOTYPE]
    winner_id: Optional[str] = None
    if eligible:
        winner = max(eligible, key=lambda v: score_by_id[v.candidate_id])
        winner_id = winner.candidate_id

        # S6 负结果线索：若存在交叉修订稿，但自修稿或原稿胜出，记录负结果而不强行折中
        has_cross = any(v.draft_origin == DraftOrigin.CROSS_REVISION for v in verdicts)
        if has_cross and winner.draft_origin in (
            DraftOrigin.SELF_REVISION,
            DraftOrigin.ORIGINAL,
        ):
            process_clues.append(
                ProcessClue(
                    category="negative_result",
                    candidate_id=winner.candidate_id,
                    detail=f"{winner.draft_origin.value} 优于交叉修订稿，保留胜出版本并记录负结果。",
                )
            )

    return EvaluationReport(
        project_id=extension.project_id,
        value_mode=extension.value_mode,
        standalone_mode=standalone_mode,
        governance=governance,
        fact_cards_equal_length=equal_len,
        fact_card_length_warning=len_warning,
        verdicts=tuple(verdicts),
        winner_candidate_id=winner_id,
        selected_count=len(eligible),
        seed_reflows=tuple(seed_reflows),
        process_clues=tuple(process_clues),
    )
