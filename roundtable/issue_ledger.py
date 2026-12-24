"""不打断创作的私有问题台账、脱敏管线与防重安全回传模块（纯 Python 标准库）。"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable
from urllib.parse import urlencode

PENDING_ATTRIBUTION = "待归因"
VALID_CATEGORIES = ("work", "mechanism", "platform", "misjudgment", PENDING_ATTRIBUTION)
PRIVATE_ONLY_CATEGORIES = ("work", PENDING_ATTRIBUTION)

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d{1,3}[- ]?)?1[3-9]\d{9}(?!\d)")
_TOKEN_RE = re.compile(r"\b(?:ghp_[A-Za-z0-9]{10,}|sk-[A-Za-z0-9]{10,}|Bearer\s+[A-Za-z0-9._-]+)\b")
_PATH_RE = re.compile(r"(?:/Users/[^\s]+|/home/[^\s]+|[A-Za-z]:\\[^\s]+)")


def build_fingerprint(category: str, stage: str, symptom: str) -> str:
    """根据问题类别、触发环节与核心症状标签生成结构化指纹。"""
    norm_cat = (category or PENDING_ATTRIBUTION).strip().lower()
    norm_stage = (stage or "unknown").strip().lower()
    norm_symptom = (symptom or "unknown").strip().lower()
    return f"{norm_cat}:{norm_stage}:{norm_symptom}"


def _redact_text(text: str, sensitive_terms: list[str]) -> str:
    """对单段文本执行内置模式与指定敏感词替换。"""
    redacted = text
    for term in sorted((t for t in sensitive_terms if t), key=len, reverse=True):
        redacted = redacted.replace(term, "[REDACTED]")
    for pattern, placeholder in (
        (_EMAIL_RE, "[REDACTED_EMAIL]"),
        (_PHONE_RE, "[REDACTED_PHONE]"),
        (_TOKEN_RE, "[REDACTED_TOKEN]"),
        (_PATH_RE, "[REDACTED_PATH]"),
    ):
        redacted = pattern.sub(placeholder, redacted)
    return redacted


def _contains_sensitive_leak(text: str, record: dict[str, Any]) -> bool:
    """校验脱敏后的文本是否仍残留敏感词、私人原文或常见敏感特征。"""
    for term in record.get("sensitive_terms", []):
        if term and term in text:
            return True
    raw_notes = record.get("raw_private_notes", "")
    if raw_notes and raw_notes in text:
        return True
    return any(p.search(text) for p in (_EMAIL_RE, _PHONE_RE, _TOKEN_RE, _PATH_RE))


def desensitize_record(record: dict[str, Any]) -> dict[str, Any]:
    """生成仅含安全摘要的公开脱敏载荷，绝不包含原始私人对话或敏感资料。"""
    terms = list(record.get("sensitive_terms", []))
    title = f"[{record['category']}] {record['stage']}: {_redact_text(record['symptom'], terms)}"
    summary = _redact_text(record["summary"], terms)
    evidence_count = len(record.get("evidence", []))
    body = (
        f"Event ID: {record['event_id']}\n"
        f"Fingerprint: {record['fingerprint']}\n"
        f"Category: {record['category']}\n"
        f"Stage: {record['stage']}\n"
        f"Evidence Count: {evidence_count}\n"
        f"Regression: {record.get('is_regression', False)}\n\n"
        f"Summary:\n{summary}"
    )
    return {
        "title": title,
        "body": body,
        "labels": [record["category"], f"stage:{record['stage']}"],
        "fingerprint": record["fingerprint"],
        "event_id": record["event_id"],
    }


@dataclass
class IssueEvent:
    """单次异常事件记录，对应唯一 Event ID 与私有上下文。"""

    event_id: str
    stage: str
    symptom: str
    summary: str
    category: str = PENDING_ATTRIBUTION
    evidence: list[str] = field(default_factory=list)
    is_aesthetic_divergence: bool = False
    sensitive_terms: list[str] = field(default_factory=list)
    raw_private_notes: str = ""
    timestamp: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


class PrivateIssueLedger:
    """面向单一项目的私有问题台账，负责首次记录、幂等去重、指纹归并与回归检出。"""

    def __init__(self, project_id: str, closed_issues: list[dict[str, Any]] | None = None) -> None:
        """初始化项目私有台账及可选的已关闭问题索引。"""
        self.project_id = project_id
        self.closed_issues = list(closed_issues or [])
        self.ibis_divergences: list[dict[str, Any]] = []
        self._events_by_id: dict[str, dict[str, Any]] = {}
        self._clusters: dict[str, dict[str, Any]] = {}
        self._pending_retries: list[dict[str, Any]] = []

    def _find_closed_match(self, fingerprint: str) -> dict[str, Any] | None:
        """检查当前问题指纹是否命中已关闭问题（用于检出回归复发）。"""
        for issue in self.closed_issues:
            if issue.get("status", "closed") == "closed" and issue.get("fingerprint") == fingerprint:
                return issue
        return None

    def record_event(self, event: IssueEvent) -> dict[str, Any]:
        """不打断创作地记录首次异常；正常审美分歧路由至 IBIS 分歧账本。"""
        if event.is_aesthetic_divergence:
            self.ibis_divergences.append(
                {
                    "event_id": event.event_id,
                    "stage": event.stage,
                    "symptom": event.symptom,
                    "summary": event.summary,
                    "source": "ibis_divergence",
                }
            )
            return {
                "status": "routed_to_ibis",
                "event_id": event.event_id,
                "counted_as_fault": False,
            }

        if event.event_id in self._events_by_id:
            existing = self._events_by_id[event.event_id]
            return {
                "status": "duplicate_event",
                "event_id": event.event_id,
                "deduplicated": True,
                "category": existing["category"],
                "fingerprint": existing["fingerprint"],
                "counted_as_fault": existing.get("active_fault", True),
            }

        resolved_category = (
            event.category
            if event.evidence and event.category in VALID_CATEGORIES and event.category != PENDING_ATTRIBUTION
            else PENDING_ATTRIBUTION
        )
        fingerprint = build_fingerprint(resolved_category, event.stage, event.symptom)
        closed_match = self._find_closed_match(fingerprint)
        is_regression = closed_match is not None
        regressed_from = closed_match.get("issue_number") if closed_match else None
        priority = "high" if is_regression else "normal"

        record = {
            "event_id": event.event_id,
            "project_id": self.project_id,
            "category": resolved_category,
            "stage": event.stage,
            "symptom": event.symptom,
            "summary": event.summary,
            "fingerprint": fingerprint,
            "evidence": list(event.evidence),
            "sensitive_terms": list(event.sensitive_terms),
            "raw_private_notes": event.raw_private_notes,
            "timestamp": event.timestamp,
            "metadata": dict(event.metadata),
            "active_fault": True,
            "is_regression": is_regression,
            "regressed_from": regressed_from,
            "priority": priority,
        }
        self._events_by_id[event.event_id] = record

        cluster = self._clusters.setdefault(
            fingerprint,
            {
                "fingerprint": fingerprint,
                "category": resolved_category,
                "event_ids": [],
                "occurrence_count": 0,
                "is_regression": False,
                "regressed_from": None,
                "priority": "normal",
            },
        )
        cluster["event_ids"].append(event.event_id)
        cluster["occurrence_count"] += 1
        if is_regression:
            cluster["is_regression"] = True
            cluster["regressed_from"] = regressed_from
            cluster["priority"] = "high"

        return {
            "status": "recorded",
            "event_id": event.event_id,
            "category": resolved_category,
            "fingerprint": fingerprint,
            "counted_as_fault": True,
            "is_regression": is_regression,
            "regressed_from": regressed_from,
            "priority": priority,
        }

    def get_event(self, event_id: str) -> dict[str, Any] | None:
        """按 Event ID 获取私有事件记录副本。"""
        record = self._events_by_id.get(event_id)
        return dict(record) if record is not None else None

    def get_cluster(self, fingerprint: str) -> dict[str, Any] | None:
        """按指纹获取归并后的问题簇统计信息。"""
        cluster = self._clusters.get(fingerprint)
        return dict(cluster) if cluster is not None else None

    def dismiss_as_ibis_divergence(self, event_id: str, reason: str = "") -> dict[str, Any]:
        """将误报的正常审美分歧移出故障统计并退回 IBIS 分歧账本。"""
        record = self._events_by_id.get(event_id)
        if not record:
            return {"status": "not_found", "event_id": event_id}
        if not record.get("active_fault", True):
            return {"status": "already_moved_to_ibis", "event_id": event_id}

        record["active_fault"] = False
        cluster = self._clusters.get(record["fingerprint"])
        if cluster and event_id in cluster["event_ids"]:
            cluster["event_ids"].remove(event_id)
            cluster["occurrence_count"] = max(0, cluster["occurrence_count"] - 1)

        self.ibis_divergences.append(
            {
                "event_id": event_id,
                "stage": record["stage"],
                "symptom": record["symptom"],
                "summary": record["summary"],
                "reason": reason,
                "source": "ibis_divergence",
            }
        )
        return {
            "status": "moved_to_ibis",
            "event_id": event_id,
            "fingerprint": record["fingerprint"],
            "counted_as_fault": False,
        }

    def has_pending_retry(self, event_id: str, fingerprint: str) -> bool:
        """检查是否已存在同 Event ID 或同 Fingerprint 的 pending_retry 记录以防止重复提交。"""
        return any(
            item["status"] == "pending_retry"
            and (item["event_id"] == event_id or item["fingerprint"] == fingerprint)
            for item in self._pending_retries
        )

    def add_pending_retry(self, event_id: str, fingerprint: str, plain_text: str, reason: str) -> bool:
        """写入带 Event ID 与 Fingerprint 的待重试记录；若已存在则防重跳过。"""
        if self.has_pending_retry(event_id, fingerprint):
            return False
        self._pending_retries.append(
            {
                "event_id": event_id,
                "fingerprint": fingerprint,
                "plain_text": plain_text,
                "reason": reason,
                "status": "pending_retry",
            }
        )
        return True

    def pending_retries(self) -> list[dict[str, Any]]:
        """返回当前待重试队列中的记录副本。"""
        return [dict(item) for item in self._pending_retries]

    def list_private_issues(self) -> list[dict[str, Any]]:
        """返回私有台账中的全部有效问题记录（供授权宿主内私有复盘）。"""
        return [dict(item) for item in self._events_by_id.values() if item.get("active_fault", True)]


class FeedbackDispatcher:
    """脱敏管线与三通道安全回传调度器（CLI/MCP、issues/new URL、纯文本降级 + pending_retry 防重）。"""

    def __init__(self, ledger: PrivateIssueLedger, repo: str = "carllx/multi-agent-creative-roundtable") -> None:
        """绑定私有问题台账与目标 GitHub 仓库标识。"""
        self.ledger = ledger
        self.repo = repo
        self._self_failure_seq = 0

    def _record_self_failure(self, stage: str, symptom: str, detail: str) -> str:
        """将回传/脱敏机制自身发生的故障记为平台/机制问题事件，不递归外发。"""
        self._self_failure_seq += 1
        failure_id = f"evt-feedback-self-{self._self_failure_seq:03d}"
        self.ledger.record_event(
            IssueEvent(
                event_id=failure_id,
                category="platform",
                stage=stage,
                symptom=symptom,
                summary=f"回传机制自身故障：{detail}",
                evidence=[f"feedback_pipeline:{stage}"],
            )
        )
        return failure_id

    def _degrade_to_plain_text(
        self,
        record: dict[str, Any],
        payload: dict[str, Any],
        reason: str,
        self_failure_event_id: str | None = None,
    ) -> dict[str, Any]:
        """降级生成纯文本问题单并写入 pending_retry 防重记录。"""
        plain_text = f"# {payload['title']}\n\n{payload['body']}"
        self.ledger.add_pending_retry(
            event_id=record["event_id"],
            fingerprint=record["fingerprint"],
            plain_text=plain_text,
            reason=reason,
        )
        result: dict[str, Any] = {
            "status": "degraded_plain_text",
            "event_id": record["event_id"],
            "fingerprint": record["fingerprint"],
            "plain_text": plain_text,
            "reason": reason,
        }
        if self_failure_event_id is not None:
            result["self_failure_event_id"] = self_failure_event_id
        return result

    def dispatch(
        self,
        event_id: str,
        channel: str = "cli",
        user_confirmed: bool = False,
        submit_fn: Callable[[dict[str, Any]], Any] | None = None,
        desensitize_fn: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
        max_url_length: int = 2000,
    ) -> dict[str, Any]:
        """按安全铁律与三通道降级策略执行脱敏回传。"""
        record = self.ledger.get_event(event_id)
        if not record or not record.get("active_fault", True):
            return {"status": "not_found", "event_id": event_id}

        if record["category"] in PRIVATE_ONLY_CATEGORIES:
            return {
                "status": "private_only",
                "event_id": event_id,
                "reason": f"category '{record['category']}' stays in private ledger",
            }

        if self.ledger.has_pending_retry(record["event_id"], record["fingerprint"]):
            return {
                "status": "skipped_duplicate_pending_retry",
                "event_id": record["event_id"],
                "fingerprint": record["fingerprint"],
            }

        # 1. 执行脱敏并二次校验，失败仅留私有并记录自身故障
        try:
            payload = (desensitize_fn or desensitize_record)(record)
            combined = f"{payload.get('title', '')}\n{payload.get('body', '')}"
            if _contains_sensitive_leak(combined, record):
                raise ValueError("sensitive content detected after desensitization")
        except Exception as exc:
            self_id = self._record_self_failure("desensitize", "desensitization_failed", str(exc))
            return {
                "status": "blocked_privacy",
                "event_id": event_id,
                "url": None,
                "self_failure_event_id": self_id,
                "reason": "脱敏失败，仅保留私有记录",
            }

        # 2. 必须经用户确认才允许外发预览以外的实质提交/生成动作
        if not user_confirmed:
            return {
                "status": "awaiting_user_confirmation",
                "event_id": event_id,
                "preview": payload,
            }

        # 3. 三通道路由与降级
        if channel in ("cli", "mcp"):
            if submit_fn is None:
                return self._degrade_to_plain_text(record, payload, reason="missing_cli_mcp_capability")
            try:
                receipt = submit_fn(payload)
                return {
                    "status": "submitted",
                    "event_id": event_id,
                    "fingerprint": record["fingerprint"],
                    "receipt": receipt,
                }
            except Exception as exc:
                self_id = self._record_self_failure("feedback_submit", "channel_submit_failed", str(exc))
                return self._degrade_to_plain_text(
                    record,
                    payload,
                    reason=f"submit_failed: {exc}",
                    self_failure_event_id=self_id,
                )

        if channel == "url":
            query = urlencode(
                {
                    "title": payload["title"],
                    "body": payload["body"],
                    "labels": ",".join(payload.get("labels", [])),
                }
            )
            url = f"https://github.com/{self.repo}/issues/new?{query}"
            if len(url) > max_url_length:
                return self._degrade_to_plain_text(record, payload, reason="url_length_exceeded")
            return {
                "status": "url_ready",
                "event_id": event_id,
                "fingerprint": record["fingerprint"],
                "url": url,
            }

        return self._degrade_to_plain_text(record, payload, reason=f"channel:{channel}")
