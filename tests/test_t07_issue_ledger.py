"""T07 私有问题台账、脱敏管线与防重安全回传测试（纯 Python 标准库）。"""
import unittest

from roundtable.issue_ledger import FeedbackDispatcher, IssueEvent, PrivateIssueLedger


class TestPrivateIssueLedger(unittest.TestCase):
    """验证不打断创作的私有台账、幂等、归并、回归、脱敏与三通道回传。"""

    def test_first_discovery_records_immediately_and_marks_pending_attribution(self):
        """首次发现异常（含中断会议）即记入私有台账，证据不足标“待归因”，正常审美分歧留 IBIS 不误报。"""
        ledger = PrivateIssueLedger(project_id="proj-wayfinder")

        # 中断会议中的首次异常，证据不足 -> 记入私有台账且标“待归因”
        interrupted_event = IssueEvent(
            event_id="evt-20261224-001",
            stage="interrupted_meeting",
            symptom="premature_termination",
            summary="未进评审即中断会议，主持人未完成封存",
            evidence=[],
            raw_private_notes="私人委托背景：某未公开品牌草案",
        )
        res = ledger.record_event(interrupted_event)
        self.assertEqual(res["status"], "recorded")
        self.assertEqual(res["category"], "待归因")
        self.assertTrue(res["counted_as_fault"])

        # 正常审美分歧 -> 留存 IBIS 分歧账本，不计为系统故障
        aesthetic_event = IssueEvent(
            event_id="evt-20261224-002",
            stage="critique",
            symptom="style_preference_split",
            summary="两位创作者对留白比例存在审美分歧",
            is_aesthetic_divergence=True,
        )
        res_ibis = ledger.record_event(aesthetic_event)
        self.assertEqual(res_ibis["status"], "routed_to_ibis")
        self.assertFalse(res_ibis["counted_as_fault"])

        private_issues = ledger.list_private_issues()
        self.assertEqual(len(private_issues), 1)
        self.assertEqual(private_issues[0]["event_id"], "evt-20261224-001")
        self.assertEqual(len(ledger.ibis_divergences), 1)

    def test_event_id_idempotency_fingerprint_aggregation_and_closed_regression(self):
        """L1/L3：同一 Event ID 重复提交 3 次不增加复发次数；不同 Event ID 同指纹归并；命中已关闭问题检出回归。"""
        closed_issues = [
            {
                "issue_number": 12,
                "fingerprint": "mechanism:critique:premature_convergence",
                "status": "closed",
            }
        ]
        ledger = PrivateIssueLedger(project_id="proj-wayfinder", closed_issues=closed_issues)

        event_1 = IssueEvent(
            event_id="evt-20261224-010",
            category="mechanism",
            stage="critique",
            symptom="premature_convergence",
            summary="交叉讨论阶段过早趋同",
            evidence=["round-2-log"],
        )
        # L1: 同一 Event ID 重复提交 3 次
        first = ledger.record_event(event_1)
        second = ledger.record_event(event_1)
        third = ledger.record_event(event_1)

        self.assertEqual(first["status"], "recorded")
        self.assertEqual(second["status"], "duplicate_event")
        self.assertEqual(third["status"], "duplicate_event")
        self.assertTrue(first["is_regression"])
        self.assertEqual(first["regressed_from"], 12)
        self.assertEqual(first["priority"], "high")

        # 仅计 1 次真实发生
        cluster = ledger.get_cluster(first["fingerprint"])
        self.assertEqual(cluster["occurrence_count"], 1)
        self.assertEqual(cluster["event_ids"], ["evt-20261224-010"])

        # 不同 Event ID 但同 Fingerprint -> 归并并增加独立事件计数
        event_2 = IssueEvent(
            event_id="evt-20261224-011",
            category="mechanism",
            stage="critique",
            symptom="premature_convergence",
            summary="另一次会议再次过早趋同",
            evidence=["round-3-log"],
        )
        res_2 = ledger.record_event(event_2)
        self.assertEqual(res_2["status"], "recorded")
        cluster = ledger.get_cluster(first["fingerprint"])
        self.assertEqual(cluster["occurrence_count"], 2)
        self.assertEqual(cluster["event_ids"], ["evt-20261224-010", "evt-20261224-011"])

    def test_dismiss_false_positive_aesthetic_divergence_to_ibis(self):
        """L5：正常审美分歧被误报后可移出故障统计并退回 IBIS 分歧账本，不计入复发频次。"""
        ledger = PrivateIssueLedger(project_id="proj-wayfinder")
        mistaken = IssueEvent(
            event_id="evt-20261224-020",
            category="mechanism",
            stage="critique",
            symptom="tone_dispute",
            summary="评审对叙事基调有不同意见",
            evidence=["critique-note"],
        )
        rec = ledger.record_event(mistaken)
        fp = rec["fingerprint"]
        self.assertEqual(ledger.get_cluster(fp)["occurrence_count"], 1)

        dismissed = ledger.dismiss_as_ibis_divergence("evt-20261224-020", reason="未违反硬条件，属正常审美分歧")
        self.assertEqual(dismissed["status"], "moved_to_ibis")
        self.assertEqual(ledger.get_cluster(fp)["occurrence_count"], 0)
        self.assertEqual(len(ledger.list_private_issues()), 0)
        self.assertEqual(len(ledger.ibis_divergences), 1)
        self.assertEqual(ledger.ibis_divergences[0]["event_id"], "evt-20261224-020")

    def test_desensitization_blocks_sensitive_leakage_and_requires_confirmation(self):
        """L4/隐私铁律：脱敏失败或未确认仅留私有；敏感词、个人资料与私人原文禁入公开载荷/URL/日志。"""
        ledger = PrivateIssueLedger(project_id="proj-secret-client")
        event = IssueEvent(
            event_id="evt-20261224-030",
            category="mechanism",
            stage="seed",
            symptom="context_leak",
            summary="客户 AcmeStudio 的联系人 alice@acme.example 与方案《未公开星河》路径 /Users/alice/secret.md 触发边界",
            evidence=["seed-log-1"],
            sensitive_terms=["AcmeStudio", "未公开星河"],
            raw_private_notes="私人对话原文：绝对不能公开的内部报价 50 万",
        )
        ledger.record_event(event)
        dispatcher = FeedbackDispatcher(ledger=ledger, repo="carllx/multi-agent-creative-roundtable")

        # 未经用户确认，禁止自动同步至 GitHub
        unconfirmed = dispatcher.dispatch("evt-20261224-030", channel="cli", user_confirmed=False, submit_fn=lambda _: True)
        self.assertEqual(unconfirmed["status"], "awaiting_user_confirmation")
        self.assertIsNotNone(unconfirmed.get("preview"))
        preview_text = str(unconfirmed["preview"])
        for secret in ("AcmeStudio", "未公开星河", "alice@acme.example", "/Users/alice/secret.md", "绝对不能公开"):
            self.assertNotIn(secret, preview_text)

        # 脱敏失败时仅保留私有记录，禁止外发与生成 URL
        blocked = dispatcher.dispatch(
            "evt-20261224-030",
            channel="url",
            user_confirmed=True,
            desensitize_fn=lambda _: (_ for _ in ()).throw(ValueError("redaction engine crash")),
        )
        self.assertEqual(blocked["status"], "blocked_privacy")
        self.assertIsNone(blocked.get("url"))
        self.assertEqual(len(ledger.list_private_issues()), 2)  # 原事件 + 脱敏引擎故障自记录（或至少保留原私有记录）

    def test_three_channels_and_url_overflow_degrades_to_plain_text_pending_retry(self):
        """三通道回传：CLI 确认提交、issues/new 预填 URL、URL 超限自动降级纯文本并写入 pending_retry。"""
        ledger = PrivateIssueLedger(project_id="proj-wayfinder")
        ledger.record_event(
            IssueEvent(
                event_id="evt-20261224-040",
                category="platform",
                stage="dispatch",
                symptom="adapter_mismatch",
                summary="Gemini 适配器段落换行异常，联系人 bob@example.com",
                evidence=["diff-1"],
            )
        )
        submitted_payloads = []
        dispatcher = FeedbackDispatcher(ledger=ledger, repo="carllx/multi-agent-creative-roundtable")

        # 通道 1：CLI 确认提交
        cli_res = dispatcher.dispatch(
            "evt-20261224-040",
            channel="cli",
            user_confirmed=True,
            submit_fn=lambda payload: submitted_payloads.append(payload) or {"issue_url": "https://github.com/x/y/issues/99"},
        )
        self.assertEqual(cli_res["status"], "submitted")
        self.assertEqual(len(submitted_payloads), 1)
        self.assertNotIn("bob@example.com", submitted_payloads[0]["body"])

        # 通道 2：issues/new 预填 URL
        ledger.record_event(
            IssueEvent(
                event_id="evt-20261224-041",
                category="mechanism",
                stage="critique",
                symptom="missing_evidence",
                summary="缺少反例校验",
                evidence=["critique-2"],
            )
        )
        url_res = dispatcher.dispatch("evt-20261224-041", channel="url", user_confirmed=True, max_url_length=2000)
        self.assertEqual(url_res["status"], "url_ready")
        self.assertTrue(url_res["url"].startswith("https://github.com/carllx/multi-agent-creative-roundtable/issues/new?"))

        # URL 超限 -> 自动降级纯文本 + pending_retry
        ledger.record_event(
            IssueEvent(
                event_id="evt-20261224-042",
                category="mechanism",
                stage="generate",
                symptom="long_payload",
                summary="超长问题描述" + ("细节" * 200),
                evidence=["gen-3"],
            )
        )
        degraded = dispatcher.dispatch("evt-20261224-042", channel="url", user_confirmed=True, max_url_length=120)
        self.assertEqual(degraded["status"], "degraded_plain_text")
        self.assertIn("plain_text", degraded)
        self.assertEqual(len(ledger.pending_retries()), 1)
        self.assertEqual(ledger.pending_retries()[0]["event_id"], "evt-20261224-042")

    def test_pending_retry_prevents_duplicate_submission_and_records_feedback_failure(self):
        """D6/L6：回传失败写入 pending_retry 并防重，同时将回传自身故障记为平台/机制问题事件。"""
        ledger = PrivateIssueLedger(project_id="proj-wayfinder")
        ledger.record_event(
            IssueEvent(
                event_id="evt-20261224-050",
                category="mechanism",
                stage="critique",
                symptom="gate_conflict",
                summary="门禁规则冲突",
                evidence=["gate-1"],
            )
        )
        dispatcher = FeedbackDispatcher(ledger=ledger, repo="carllx/multi-agent-creative-roundtable")

        def broken_submit(_payload):
            raise RuntimeError("GitHub MCP timeout")

        failed_res = dispatcher.dispatch("evt-20261224-050", channel="cli", user_confirmed=True, submit_fn=broken_submit)
        self.assertEqual(failed_res["status"], "degraded_plain_text")
        self.assertEqual(len(ledger.pending_retries()), 1)
        # L6：回传自身故障被记录到私有台账
        self.assertIsNotNone(failed_res.get("self_failure_event_id"))
        self.assertTrue(
            any(item["event_id"] == failed_res["self_failure_event_id"] for item in ledger.list_private_issues())
        )

        # D6：同指纹或同 Event ID 再次盲目重试必须被防重拦截
        ledger.record_event(
            IssueEvent(
                event_id="evt-20261224-051",
                category="mechanism",
                stage="critique",
                symptom="gate_conflict",
                summary="门禁规则再次冲突",
                evidence=["gate-2"],
            )
        )
        dup_retry = dispatcher.dispatch("evt-20261224-051", channel="cli", user_confirmed=True, submit_fn=lambda _: True)
        self.assertEqual(dup_retry["status"], "skipped_duplicate_pending_retry")
        self.assertEqual(len(ledger.pending_retries()), 1)


if __name__ == "__main__":
    unittest.main()
