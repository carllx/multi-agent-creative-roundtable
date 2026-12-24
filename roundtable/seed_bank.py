"""跨项目隔离的独立种子发现、筛选与未入选复看闭环模块（ADR-0005）。"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Iterable


_PROJECT_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


class SeedBankError(Exception):
    """项目种子库基础异常。"""


class InvalidTransitionError(SeedBankError):
    """非法状态流转异常。"""


class UserConfirmationRequiredError(InvalidTransitionError):
    """缺少 D09 用户显式确认异常。"""


class ProjectIsolationError(SeedBankError):
    """违反 D13/ADR-0005 跨项目隔离约束异常。"""


class AutoReplaceForbiddenError(SeedBankError):
    """禁止自动替换已选种子异常。"""


class PersistenceUnavailableError(SeedBankError):
    """无持久化环境或写入不可用异常。"""


class SeedCategory(str, Enum):
    """七类种子探索维度。"""

    OBJECT_MATERIAL = "object_material"
    PERSON_RELATION = "person_relation"
    BEHAVIOR_RITUAL = "behavior_ritual"
    PLACE_CULTURE = "place_culture"
    EMOTION_MEMORY = "emotion_memory"
    SOCIAL_CHANGE = "social_change"
    CONTRADICTION_NEED = "contradiction_need"


class SeedStatus(str, Enum):
    """种子 7 态生命周期状态。"""

    DISCOVERED = "Discovered"
    FRAMED = "Framed"
    SCREENED = "Screened"
    SELECTED = "Selected"
    PARKED = "Parked"
    REACTIVATED = "Reactivated"
    ARCHIVED = "Archived"


@dataclass
class ProblemFraming:
    """抽象切入点（Problem Framing），与原始具体元素双轨并存。"""

    framing_id: str
    question: str
    core_contradiction: str = ""


@dataclass
class SeedRecord:
    """双轨保留的种子记录。"""

    seed_id: str
    project_id: str
    category: SeedCategory
    raw_element: str
    raw_context: str
    framings: list[ProblemFraming] = field(default_factory=list)
    status: SeedStatus = SeedStatus.DISCOVERED
    rationale: str = ""
    user_confirmed: bool = False
    facts: tuple[str, ...] = ()
    interpretations: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()
    history: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class DiscoverySessionResult:
    """D12 独立运行结果：仅发现与筛选，不触发开会、匹配艺术家或生成方案。"""

    project_id: str
    mode: str
    meeting_triggered: bool
    artist_matched: bool
    ideation_generated: bool
    seeds: list[SeedRecord]


@dataclass(frozen=True)
class PersistenceResult:
    """持久化操作结果，如实报告是否写入持久存储。"""

    persisted: bool
    backend: str
    location: str
    message: str


def _validate_project_id(project_id: str) -> str:
    """校验项目标识，防止空值或路径穿越破坏单项目隔离。"""
    if not isinstance(project_id, str) or not _PROJECT_ID_PATTERN.match(project_id):
        raise ProjectIsolationError(f"非法的项目标识: {project_id!r}")
    return project_id


class ProjectSeedBank:
    """按单个项目独立维护的种子库（Project Seed Bank）与 7 态状态机。"""

    def __init__(self, project_id: str, storage_dir: Path | str | None = None) -> None:
        self.project_id: str = _validate_project_id(project_id)
        self.storage_dir: Path | None = Path(storage_dir) if storage_dir is not None else None
        self._seeds: dict[str, SeedRecord] = {}
        self._counter: int = 0

    def _next_seed_id(self) -> str:
        """生成不冲突的种子编号 S1, S2, ..."""
        while True:
            self._counter += 1
            candidate = f"S{self._counter}"
            if candidate not in self._seeds:
                return candidate

    def discover(
        self,
        category: SeedCategory | str,
        raw_element: str,
        raw_context: str,
        facts: tuple[str, ...] | list[str] = (),
        interpretations: tuple[str, ...] | list[str] = (),
        assumptions: tuple[str, ...] | list[str] = (),
        seed_id: str | None = None,
    ) -> SeedRecord:
        """记录新发现的具体线索，初始状态为 Discovered。"""
        cat = category if isinstance(category, SeedCategory) else SeedCategory(category)
        if not raw_element.strip() or not raw_context.strip():
            raise ValueError("原始具体元素与语境均不能为空")
        sid = seed_id or self._next_seed_id()
        if sid in self._seeds:
            raise ValueError(f"种子编号已存在: {sid}")
        record = SeedRecord(
            seed_id=sid,
            project_id=self.project_id,
            category=cat,
            raw_element=raw_element.strip(),
            raw_context=raw_context.strip(),
            facts=tuple(facts),
            interpretations=tuple(interpretations),
            assumptions=tuple(assumptions),
            status=SeedStatus.DISCOVERED,
            history=[SeedStatus.DISCOVERED.value],
        )
        self._seeds[sid] = record
        return record

    def add_framing(
        self,
        seed_id: str,
        question: str,
        core_contradiction: str = "",
        framing_id: str | None = None,
    ) -> ProblemFraming:
        """为种子添加抽象切入点（支持 1-to-N），同时保留原始具体元素与语境。"""
        record = self.get(seed_id)
        if record.status not in (SeedStatus.DISCOVERED, SeedStatus.FRAMED):
            raise InvalidTransitionError(
                f"当前状态 {record.status.value} 不允许补充切入点"
            )
        if not question.strip():
            raise ValueError("切入点问题不能为空")
        fid = framing_id or f"{record.seed_id}-F{len(record.framings) + 1}"
        framing = ProblemFraming(
            framing_id=fid,
            question=question.strip(),
            core_contradiction=core_contradiction.strip(),
        )
        record.framings.append(framing)
        if record.status == SeedStatus.DISCOVERED:
            record.status = SeedStatus.FRAMED
            record.history.append(SeedStatus.FRAMED.value)
        return framing

    def screen(self, seed_id: str, rationale: str) -> SeedRecord:
        """初筛已提炼切入点的种子，进入 Screened 等待 D09 用户确认。"""
        record = self.get(seed_id)
        if record.status != SeedStatus.FRAMED:
            raise InvalidTransitionError(
                f"仅 Framed 状态可进入 Screened，当前为 {record.status.value}"
            )
        if not record.framings:
            raise InvalidTransitionError("缺少抽象切入点，无法完成筛选")
        if not rationale.strip():
            raise ValueError("种子筛选必须说明入选或未入选依据")
        record.rationale = rationale.strip()
        record.status = SeedStatus.SCREENED
        record.history.append(SeedStatus.SCREENED.value)
        return record

    def confirm_selection(
        self,
        seed_id: str,
        select: bool,
        user_confirmed: bool,
        rationale: str = "",
        max_selected: int | None = None,
        auto_replace: bool = False,
    ) -> SeedRecord:
        """D09 用户确认门控：将 Screened 或 Reactivated 种子确认为 Selected 或 Parked。"""
        record = self.get(seed_id)
        if not user_confirmed:
            raise UserConfirmationRequiredError(
                "必须经由 D09 用户显式确认，禁止模型擅自决定入选或替换"
            )
        if auto_replace:
            raise AutoReplaceForbiddenError("禁止自动替换已有 Selected 种子")
        if record.status not in (SeedStatus.SCREENED, SeedStatus.REACTIVATED):
            raise InvalidTransitionError(
                f"仅 Screened 或 Reactivated 状态可接受用户确认，当前为 {record.status.value}"
            )

        if select:
            if max_selected is not None:
                selected_count = sum(
                    1 for s in self._seeds.values() if s.status == SeedStatus.SELECTED
                )
                if selected_count >= max_selected:
                    raise AutoReplaceForbiddenError(
                        f"已达已选上限 ({max_selected})，禁止自动替换已有 Selected 种子"
                    )
            target = SeedStatus.SELECTED
        else:
            target = SeedStatus.PARKED

        if rationale.strip():
            record.rationale = rationale.strip()
        record.user_confirmed = True
        record.status = target
        record.history.append(target.value)
        return record

    def reactivate(self, seed_id: str, rationale: str = "") -> SeedRecord:
        """未入选复看闭环：仅允许 Parked 状态重新激活为 Reactivated。"""
        record = self.get(seed_id)
        if record.status != SeedStatus.PARKED:
            raise InvalidTransitionError(
                f"仅 Parked 状态可复看激活，当前为 {record.status.value}"
            )
        if rationale.strip():
            record.rationale = rationale.strip()
        record.user_confirmed = False
        record.status = SeedStatus.REACTIVATED
        record.history.append(SeedStatus.REACTIVATED.value)
        return record

    def archive(self, seed_id: str, reason: str = "") -> SeedRecord:
        """归档种子：严禁 Discovered/Framed/Screened/Reactivated 直入 Archived。"""
        record = self.get(seed_id)
        if record.status not in (SeedStatus.SELECTED, SeedStatus.PARKED):
            raise InvalidTransitionError(
                f"禁止从 {record.status.value} 直入 Archived"
            )
        if reason.strip():
            record.rationale = reason.strip()
        record.status = SeedStatus.ARCHIVED
        record.history.append(SeedStatus.ARCHIVED.value)
        return record

    def suggest_revisit(self, trigger_reason: str) -> list[SeedRecord]:
        """在零入选、硬条件冲突或项目条件变化时，主动返回 Parked 种子清单供用户复看。"""
        valid_triggers = ("zero_selected", "hard_condition_conflict", "project_condition_changed")
        if trigger_reason not in valid_triggers:
            raise ValueError(f"无效复看触发原因: {trigger_reason}")
        return [s for s in self._seeds.values() if s.status == SeedStatus.PARKED]

    def get(self, seed_id: str) -> SeedRecord:
        """读取当前项目内的指定种子。"""
        if seed_id not in self._seeds:
            raise KeyError(f"项目 {self.project_id} 中不存在种子 {seed_id}")
        return self._seeds[seed_id]

    def list_seeds(self, status: SeedStatus | None = None) -> list[SeedRecord]:
        """列出当前项目内的种子，可按状态过滤。"""
        seeds = list(self._seeds.values())
        if status is not None:
            return [s for s in seeds if s.status == status]
        return seeds

    def import_seed(self, seed: SeedRecord) -> None:
        """仅允许导入同项目种子，跨项目混入直接阻断。"""
        if seed.project_id != self.project_id:
            raise ProjectIsolationError(
                f"D13 隔离阻断：禁止将项目 {seed.project_id} 的种子 {seed.seed_id} 混入 {self.project_id}"
            )
        self._seeds[seed.seed_id] = seed

    def run_standalone_discovery(
        self, items: Iterable[tuple[SeedCategory | str, str, str]]
    ) -> DiscoverySessionResult:
        """D12 独立运行模式：仅执行发现与双轨记录，不开会、不匹配艺术家、不生成方案。"""
        created: list[SeedRecord] = []
        for category, raw_element, raw_context in items:
            created.append(self.discover(category, raw_element, raw_context))
        return DiscoverySessionResult(
            project_id=self.project_id,
            mode="seed_discovery_only",
            meeting_triggered=False,
            artist_matched=False,
            ideation_generated=False,
            seeds=created,
        )

    def _project_file(self) -> Path | None:
        if self.storage_dir is None:
            return None
        return self.storage_dir / f"{self.project_id}.json"

    def save(self, require_persisted: bool = False) -> PersistenceResult:
        """将单项目种子库写入磁盘；无持久化环境时如实报告，严禁虚构成功。"""
        target = self._project_file()
        if target is None:
            if require_persisted:
                raise PersistenceUnavailableError("无持久化环境（storage_dir 未配置），无法保存")
            return PersistenceResult(
                persisted=False,
                backend="none",
                location="",
                message="无持久化环境，未写入磁盘",
            )

        payload = {
            "project_id": self.project_id,
            "seeds": [
                {
                    **asdict(s),
                    "category": s.category.value,
                    "status": s.status.value,
                }
                for s in self._seeds.values()
            ],
        }
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError as exc:
            if require_persisted:
                raise PersistenceUnavailableError(f"持久化写入失败: {exc}") from exc
            return PersistenceResult(
                persisted=False,
                backend="json_file",
                location=str(target),
                message=f"写入失败，未持久化: {exc}",
            )

        return PersistenceResult(
            persisted=True,
            backend="json_file",
            location=str(target),
            message="已按单项目隔离路径写入",
        )

    def load(self) -> list[SeedRecord]:
        """从单项目隔离文件加载种子库。"""
        target = self._project_file()
        if target is None:
            raise PersistenceUnavailableError("无持久化环境（storage_dir 未配置），无法加载")
        if not target.exists():
            return []
        data = json.loads(target.read_text(encoding="utf-8"))
        if data.get("project_id") != self.project_id:
            raise ProjectIsolationError("磁盘文件项目标识与当前种子库不一致")
        loaded: dict[str, SeedRecord] = {}
        for item in data.get("seeds", []):
            framings = [ProblemFraming(**f) for f in item.get("framings", [])]
            record = SeedRecord(
                seed_id=item["seed_id"],
                project_id=item["project_id"],
                category=SeedCategory(item["category"]),
                raw_element=item["raw_element"],
                raw_context=item["raw_context"],
                framings=framings,
                status=SeedStatus(item["status"]),
                rationale=item.get("rationale", ""),
                user_confirmed=item.get("user_confirmed", False),
                history=list(item.get("history", [])),
            )
            loaded[record.seed_id] = record
        self._seeds = loaded
        return list(self._seeds.values())
