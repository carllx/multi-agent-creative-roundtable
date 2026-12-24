"""T06 跨平台能力双轨探测、标准降级与四态交接恢复测试（仅使用 Python 标准库）。"""

import tempfile
import unittest
from pathlib import Path

from roundtable.handoff import (
    CAPABILITY_NAMES,
    CapabilityStatus,
    ConfirmationGate,
    DecisionState,
    EvidenceSource,
    GateBlockedError,
    HandoffItem,
    HandoffPackage,
    HandoffParseError,
    HandoffReason,
    UnauthorizedWriteProbeError,
    assert_gates_cleared,
    create_initial_snapshot,
    emit_handoff_package,
    evaluate_degradation,
    parse_handoff_markdown,
    probe_capability,
    recheck_before_high_isolation,
    restore_from_handoff,
)


class TestDualTrackCapabilityStateMachine(unittest.TestCase):
    """验证双轨能力快照（4 类证据来源 + 6 态运行状态）与禁硬编码规则。"""

    def test_initial_snapshot_never_hardcodes_by_platform_name(self):
        """禁止按平台名称硬编码能力等级，初始状态必须为未测/未知。"""
        self.assertEqual(len(EvidenceSource), 4)
        self.assertEqual(len(CapabilityStatus), 6)

        dot_snap = create_initial_snapshot("DOT")
        gemini_snap = create_initial_snapshot("Gemini")
        chatgpt_snap = create_initial_snapshot("ChatGPT")

        for snap in (dot_snap, gemini_snap, chatgpt_snap):
            for cap in CAPABILITY_NAMES:
                record = snap.capabilities[cap]
                self.assertEqual(record.status, CapabilityStatus.NOT_TESTED)
                self.assertEqual(record.evidence_source, EvidenceSource.UNKNOWN)
                self.assertNotEqual(record.status, CapabilityStatus.VERIFIED)

    def test_tool_visible_is_not_permission_verified(self):
        """工具可见不等同于有权限，仅宿主声明或可见未测权不得标为 VERIFIED。"""
        snap = create_initial_snapshot("DOT")
        rec = probe_capability(
            snap,
            "file",
            evidence_source=EvidenceSource.HOST_DECLARED,
            tool_visible=True,
            permission_ok=None,
        )
        self.assertNotEqual(rec.status, CapabilityStatus.VERIFIED)
        self.assertEqual(rec.status, CapabilityStatus.NOT_TESTED)

        rec_denied = probe_capability(
            snap,
            "file",
            evidence_source=EvidenceSource.MEASURED_IN_ROUND,
            tool_visible=True,
            permission_ok=False,
        )
        self.assertEqual(rec_denied.status, CapabilityStatus.PERMISSION_DENIED)

    def test_read_success_is_not_writable_and_blocks_unauthorized_write_probe(self):
        """读成功不等同于可写，且严禁为测权限产生未经授权外部写入。"""
        snap = create_initial_snapshot("Gemini")
        rec = probe_capability(
            snap,
            "file",
            evidence_source=EvidenceSource.MEASURED_IN_ROUND,
            tool_visible=True,
            permission_ok=True,
            read_ok=True,
            write_ok=None,
            requires_write=True,
        )
        self.assertTrue(rec.read_verified)
        self.assertFalse(rec.write_verified)
        self.assertNotEqual(rec.status, CapabilityStatus.VERIFIED)

        with self.assertRaises(UnauthorizedWriteProbeError):
            probe_capability(
                snap,
                "callback",
                evidence_source=EvidenceSource.MEASURED_IN_ROUND,
                tool_visible=True,
                permission_ok=True,
                attempted_external_write=True,
                authorized_for_write=False,
            )

    def test_subagent_success_is_not_isolated_and_requires_high_isolation_recheck(self):
        """子代理调用成功不等同于上下文隔离，高隔离阶段前必须重检。"""
        snap = create_initial_snapshot("ChatGPT")
        rec = probe_capability(
            snap,
            "subagent",
            evidence_source=EvidenceSource.MEASURED_IN_ROUND,
            tool_visible=True,
            permission_ok=True,
            context_isolated=False,
        )
        self.assertEqual(rec.status, CapabilityStatus.VERIFIED)
        self.assertFalse(rec.context_isolated)

        recheck_fail = recheck_before_high_isolation(snap)
        self.assertFalse(recheck_fail.isolated_ready)
        self.assertFalse(recheck_fail.blind_review_allowed)

        # 若标记为 stale 且无重检函数，即使此前隔离成功也不得直接放行
        snap_stale = create_initial_snapshot("DOT")
        probe_capability(
            snap_stale,
            "subagent",
            evidence_source=EvidenceSource.MEASURED_IN_ROUND,
            tool_visible=True,
            permission_ok=True,
            context_isolated=True,
        )
        snap_stale.capabilities["subagent"].stale = True
        self.assertFalse(recheck_before_high_isolation(snap_stale).isolated_ready)

        # 提供重检回调并本轮实测隔离为 True 后，允许高隔离盲测
        recheck_ok = recheck_before_high_isolation(
            snap_stale,
            probe_fn=lambda s: probe_capability(
                s,
                "subagent",
                evidence_source=EvidenceSource.MEASURED_IN_ROUND,
                tool_visible=True,
                permission_ok=True,
                context_isolated=True,
            ),
        )
        self.assertTrue(recheck_ok.isolated_ready)
        self.assertTrue(recheck_ok.blind_review_allowed)


class TestStandardDegradationD1ToD5(unittest.TestCase):
    """验证标准降级判定矩阵 D1–D5。"""

    def test_d1_shared_context_disables_blind_review(self):
        """D1：有子代理但无上下文隔离时降级为共享上下文，严禁盲测。"""
        snap = create_initial_snapshot("PlatformX")
        probe_capability(
            snap,
            "subagent",
            evidence_source=EvidenceSource.MEASURED_IN_ROUND,
            tool_visible=True,
            permission_ok=True,
            context_isolated=False,
        )
        decision = evaluate_degradation(snap)
        self.assertEqual(decision.execution_mode, "SHARED_CONTEXT")
        self.assertFalse(decision.blind_review_allowed)
        self.assertIn("D1", decision.applied_rules)

    def test_d2_no_subagent_falls_back_to_single_model_serial(self):
        """D2：无子代理委派能力时降级为单模型串行，禁模拟投票。"""
        snap = create_initial_snapshot("ChatGPT")
        probe_capability(
            snap,
            "subagent",
            evidence_source=EvidenceSource.MEASURED_IN_ROUND,
            tool_visible=False,
        )
        decision = evaluate_degradation(snap)
        self.assertEqual(decision.execution_mode, "SINGLE_MODEL_SERIAL")
        self.assertFalse(decision.blind_review_allowed)
        self.assertIn("D2", decision.applied_rules)

    def test_d3_no_file_persistence_uses_text_seal_and_requires_handoff(self):
        """D3：无持久化环境降级为编号文本封存并要求交接包，禁虚构写入。"""
        snap = create_initial_snapshot("WebChat")
        probe_capability(
            snap,
            "file",
            evidence_source=EvidenceSource.MEASURED_IN_ROUND,
            tool_visible=False,
        )
        decision = evaluate_degradation(snap)
        self.assertEqual(decision.persistence_mode, "TEXT_BLOCK_SEAL")
        self.assertTrue(decision.requires_handoff)
        self.assertIn("D3", decision.applied_rules)

    def test_d4_missing_web_or_image_marks_preliminary_without_external(self):
        """D4：联网或绘图不可用时标记缺图/未知预审限制。"""
        snap = create_initial_snapshot("DOT")
        probe_capability(snap, "web", evidence_source=EvidenceSource.MEASURED_IN_ROUND, tool_visible=False)
        probe_capability(snap, "image", evidence_source=EvidenceSource.MEASURED_IN_ROUND, tool_visible=False)
        decision = evaluate_degradation(snap)
        self.assertIn("D4", decision.applied_rules)
        self.assertTrue(any("未知" in d or "缺图" in d for d in decision.disclosures))

    def test_d5_unstable_or_denied_triggers_conservative_gate(self):
        """D5：存在不稳定或权限拒绝能力时触发保守降级与人工确认门禁。"""
        snap = create_initial_snapshot("Gemini")
        probe_capability(
            snap,
            "callback",
            evidence_source=EvidenceSource.MEASURED_IN_ROUND,
            tool_visible=True,
            permission_ok=False,
        )
        probe_capability(
            snap,
            "web",
            evidence_source=EvidenceSource.MEASURED_IN_ROUND,
            tool_visible=True,
            permission_ok=True,
            unstable=True,
        )
        decision = evaluate_degradation(snap)
        self.assertIn("D5", decision.applied_rules)
        self.assertTrue(decision.requires_human_gate)


class TestFourStateHandoffGenerationAndSmokeS2(unittest.TestCase):
    """验证四态 Markdown 交接包生成、持久化结果分离与 S2 早期冒烟。"""

    def test_s2_emit_handoff_separates_generation_and_persistence_when_no_file_write(self):
        """S2：无可靠持久化时生成完整四态 Markdown，且持久化状态明确为未写入。"""
        snap = create_initial_snapshot("ChatGPT")
        probe_capability(snap, "subagent", evidence_source=EvidenceSource.MEASURED_IN_ROUND, tool_visible=False)
        probe_capability(snap, "file", evidence_source=EvidenceSource.MEASURED_IN_ROUND, tool_visible=False)
        pkg = HandoffPackage(
            project_id="proj-silent-home",
            reason=HandoffReason.NO_RELIABLE_PERSISTENCE,
            source_platform="ChatGPT",
            snapshot=snap,
            degradation=evaluate_degradation(snap),
            items=[
                HandoffItem("S1", "玄关鞋柜微光", DecisionState.CONFIRMED, "核心意象成立"),
                HandoffItem("S2", "全自动语音播报", DecisionState.REJECTED, "破坏无声氛围"),
                HandoffItem("S3", "门缝风铃", DecisionState.UNSELECTED, "保留复看权"),
                HandoffItem("G1", "是否锁定竹编材质", DecisionState.PENDING, "待用户确认"),
            ],
            confirmation_gates=[
                ConfirmationGate("GATE_MATERIAL", "确认是否锁定材质与形态", confirmed_by_user=False),
            ],
            next_step="切换至具备隔离能力的宿主后继续步骤 B。",
        )

        outcome = emit_handoff_package(pkg, output_path=Path("/tmp/should_not_write.md"))
        self.assertTrue(outcome.generation.generated)
        self.assertFalse(outcome.persistence.persisted)
        self.assertEqual(outcome.persistence.method, "none")
        self.assertIn("已确认", outcome.generation.markdown_text)
        self.assertIn("拒绝", outcome.generation.markdown_text)
        self.assertIn("未入选", outcome.generation.markdown_text)
        self.assertIn("待确认", outcome.generation.markdown_text)
        self.assertIn("GATE_MATERIAL", outcome.generation.markdown_text)

    def test_emit_handoff_persists_when_file_write_verified(self):
        """仅当文件写入能力已本轮实测可用且提供路径时，才记录持久化成功。"""
        snap = create_initial_snapshot("DOT")
        probe_capability(
            snap,
            "file",
            evidence_source=EvidenceSource.MEASURED_IN_ROUND,
            tool_visible=True,
            permission_ok=True,
            read_ok=True,
            write_ok=True,
            requires_write=True,
        )
        pkg = HandoffPackage(
            project_id="proj-campus-wayfinding",
            reason=HandoffReason.PLATFORM_SWITCH,
            source_platform="DOT",
            snapshot=snap,
            degradation=evaluate_degradation(snap),
            items=[
                HandoffItem("S1", "触觉盲道节点", DecisionState.CONFIRMED, "核实有效"),
            ],
            confirmation_gates=[
                ConfirmationGate("GATE_BUDGET", "确认加工预算上限", confirmed_by_user=False),
            ],
            next_step="在目标平台恢复运行卡并完成预算门禁确认。",
        )

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "handoff.md"
            outcome = emit_handoff_package(pkg, output_path=target)
            self.assertTrue(outcome.generation.generated)
            self.assertTrue(outcome.persistence.persisted)
            self.assertEqual(outcome.persistence.method, "file")
            self.assertEqual(outcome.persistence.target_path, str(target))
            self.assertTrue(target.exists())


class TestHandoffRestoreAndGatesX3(unittest.TestCase):
    """验证交接包解析、跨平台恢复重置与 X3 不得绕过用户确认门禁。"""

    def test_x3_restore_preserves_four_states_and_never_bypasses_gates(self):
        """X3：恢复后完整保留四态，重置目标平台能力快照，且不得绕过未确认门禁。"""
        snap = create_initial_snapshot("Gemini")
        probe_capability(
            snap,
            "subagent",
            evidence_source=EvidenceSource.MEASURED_IN_ROUND,
            tool_visible=True,
            permission_ok=True,
            context_isolated=True,
        )
        pkg = HandoffPackage(
            project_id="proj-x3-smoke",
            reason=HandoffReason.NEAR_CONTEXT_LIMIT,
            source_platform="Gemini",
            snapshot=snap,
            degradation=evaluate_degradation(snap),
            items=[
                HandoffItem("S1", "深夜末班车", DecisionState.CONFIRMED, "真实行为观察"),
                HandoffItem("S2", "商业促销灯箱", DecisionState.REJECTED, "偏离核心矛盾"),
                HandoffItem("S3", "站台广播余音", DecisionState.UNSELECTED, "保留复看权"),
                HandoffItem("Q1", "是否允许使用匿名调研问卷", DecisionState.PENDING, "涉及隐私边界"),
            ],
            confirmation_gates=[
                ConfirmationGate("GATE_PRIVACY", "用户确认匿名调研边界", confirmed_by_user=False),
                ConfirmationGate("GATE_TOPIC", "用户确认切入点方向", confirmed_by_user=True),
            ],
            next_step="在 DOT 中等待用户确认 GATE_PRIVACY 后再进入派发。",
        )

        outcome = emit_handoff_package(pkg)
        parsed = parse_handoff_markdown(outcome.generation.markdown_text)
        self.assertEqual(parsed.project_id, "proj-x3-smoke")
        self.assertEqual(parsed.reason, HandoffReason.NEAR_CONTEXT_LIMIT)
        self.assertEqual(len(parsed.items), 4)
        self.assertEqual({i.state for i in parsed.items}, set(DecisionState))

        restored = restore_from_handoff(outcome.generation.markdown_text, target_platform_label="DOT")
        self.assertFalse(restored.can_proceed_without_user_confirmation)
        self.assertEqual([g.gate_id for g in restored.blocking_gates], ["GATE_PRIVACY"])
        self.assertEqual([i.item_id for i in restored.pending_items], ["Q1"])

        # 目标平台不得继承源平台的 VERIFIED 能力
        self.assertEqual(
            restored.target_snapshot.capabilities["subagent"].status,
            CapabilityStatus.NOT_TESTED,
        )

        with self.assertRaises(GateBlockedError):
            assert_gates_cleared(restored)

    def test_parse_rejects_malformed_handoff_markdown(self):
        """缺少关键结构段落时显式报错，禁止静默降级或丢失状态。"""
        with self.assertRaises(HandoffParseError):
            parse_handoff_markdown("# 不完整的交接包\n缺少必要字段")


if __name__ == "__main__":
    unittest.main()
