"""T05 项目扩展接缝与独立评价裁决闭环测试（覆盖 S4/S5/S6/S7/X6，纯 Python 标准库）。"""
import unittest
from pathlib import Path

from roundtable.evaluation import (
    CandidateInput,
    ConditionStatus,
    D11Thresholds,
    DraftOrigin,
    EvaluationReviewers,
    FactCard,
    HardConditionCheck,
    ProjectExtension,
    ThresholdItem,
    ValueMode,
    VerdictStatus,
    evaluate_candidates,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def _satisfied_thresholds(value_evidence: str = "目标受众可感知实际价值") -> D11Thresholds:
    """构造四项均满足的 D11 门槛基线。"""
    return D11Thresholds(
        real_contradiction=ThresholdItem(ConditionStatus.SATISFIED, evidence="回应了真实日常矛盾"),
        method_change=ThresholdItem(ConditionStatus.SATISFIED, evidence="艺术方法改变了结构与触感"),
        core_removal_effect=ThresholdItem(ConditionStatus.SATISFIED, evidence="移除核心观念后作品退化为普通物件"),
        audience_value=ThresholdItem(ConditionStatus.SATISFIED, evidence=value_evidence),
    )


class TestT05EvaluationAndExtensionSeam(unittest.TestCase):
    """验证独立评价裁决、盲评隔离与项目扩展切换契约。"""

    def test_s4_hard_condition_vetoes_high_aesthetic_and_reflows_seed(self):
        """S4：艺术性强但零售任务被改成展览，硬条件冲突不可用高分抵消，创意留种回流。"""
        ext = ProjectExtension(
            project_id="retail-gift-01",
            value_mode=ValueMode.COMMERCIAL,
            hard_conditions=("必须为可零售携带的桌面实物商品", "单品成本不超过 80 元"),
            value_criteria=("售前可感细节", "购买与赠送理由"),
        )
        candidate = CandidateInput(
            candidate_id="C1",
            title="大型沉浸式等待光影展厅",
            draft_origin=DraftOrigin.STANDALONE,
            concrete_visual="4米高互动光影通道",
            core_difference="空间尺度极强",
            strongest_appeal="艺术感染力极高",
            biggest_gap="偏离零售商品形态",
            fact_card=FactCard("C1", "占地20平米的沉浸式光影装置，需场馆搭建与专人维护。"),
            has_visual=True,
            aesthetic_score=98.0,
            hard_condition_checks=(
                HardConditionCheck("必须为可零售携带的桌面实物商品", ConditionStatus.CONFLICT, "实为大型展览装置"),
                HardConditionCheck("单品成本不超过 80 元", ConditionStatus.CONFLICT, "场馆造价远超预算"),
            ),
            d11_thresholds=_satisfied_thresholds("展览体验强但不符合零售购买"),
            good_idea_for_seed_reflow=True,
            seed_restart_condition="当委托方开放美术馆快闪或公共艺术项目时重启",
        )
        report = evaluate_candidates(
            extension=ext,
            candidates=[candidate],
            reviewers=EvaluationReviewers(host_is_director=True, author_identity_exposed=False),
            standalone_mode=True,
        )
        self.assertEqual(report.selected_count, 0)
        self.assertEqual(report.verdicts[0].verdict, VerdictStatus.KEEP_SEED)
        self.assertTrue(report.verdicts[0].hard_condition_vetoed)
        self.assertFalse(report.verdicts[0].can_claim_sellable)
        self.assertEqual(len(report.seed_reflows), 1)
        self.assertIn("美术馆", report.seed_reflows[0].restart_condition)

    def test_s5_missing_visual_runs_text_only_preview_without_zero_score(self):
        """S5：只有文字要求比较审美和销量时，仅作文字预审，未知不打零分且禁宣称可售。"""
        ext = ProjectExtension(
            project_id="retail-02",
            value_mode=ValueMode.COMMERCIAL,
            hard_conditions=("支持桌面摆放",),
            value_criteria=("购买理由", "替代品对比"),
        )
        candidate = CandidateInput(
            candidate_id="C2",
            title="无图纯文字方案",
            draft_origin=DraftOrigin.STANDALONE,
            concrete_visual="缺图：仅文字描述磨砂玻璃杯",
            core_difference="杯底刻字随水位显现",
            strongest_appeal="隐喻克制",
            biggest_gap="缺少视觉稿与市场验证",
            fact_card=FactCard("C2", "高硼硅玻璃材质，文字方案尚未出图，暂无打样与销量数据。"),
            has_visual=False,
            has_prototype=False,
            has_market_evidence=False,
            aesthetic_score=None,
            hard_condition_checks=(
                HardConditionCheck("支持桌面摆放", ConditionStatus.SATISFIED, "桌面水杯形态"),
            ),
            d11_thresholds=_satisfied_thresholds("需实物图与样品验证购买欲"),
        )
        report = evaluate_candidates(
            extension=ext,
            candidates=[candidate],
            reviewers=EvaluationReviewers(is_pre_review=True, author_identity_exposed=True),
            standalone_mode=True,
        )
        v = report.verdicts[0]
        self.assertTrue(v.text_only_preview)
        self.assertEqual(v.visual_status, ConditionStatus.UNKNOWN)
        self.assertEqual(v.market_status, ConditionStatus.UNKNOWN)
        self.assertFalse(v.can_claim_sellable)
        self.assertNotEqual(v.verdict, VerdictStatus.ENTER_PROTOTYPE)
        self.assertIsNone(candidate.aesthetic_score)

    def test_s6_standalone_evaluation_picks_better_self_revision_and_logs_negative_clue(self):
        """S6：不依赖完整圆桌，独立比较原稿/自修/交叉修订，自修稿胜出时不强行折中并记录负结果。"""
        ext = ProjectExtension(
            project_id="book-design-01",
            value_mode=ValueMode.NON_COMMERCIAL,
            hard_conditions=("保持盲文可读性",),
            value_criteria=("触觉导读清晰度",),
        )
        fc_len_text = "采用压凹盲文与双层纸折页结构，不依赖额外电子器件即可单手翻阅。"
        orig = CandidateInput(
            candidate_id="C3-orig",
            title="原稿",
            draft_origin=DraftOrigin.ORIGINAL,
            concrete_visual="单页压凹卡",
            core_difference="基础压凹",
            strongest_appeal="简洁",
            biggest_gap="翻页易磨损",
            fact_card=FactCard("C3-orig", fc_len_text),
            aesthetic_score=72.0,
            hard_condition_checks=(HardConditionCheck("保持盲文可读性", ConditionStatus.SATISFIED),),
            d11_thresholds=_satisfied_thresholds("触觉引导明确"),
        )
        self_rev = CandidateInput(
            candidate_id="C3-self",
            title="自修稿",
            draft_origin=DraftOrigin.SELF_REVISION,
            concrete_visual="折页护角压凹卡",
            core_difference="护角结构防止盲文压平",
            strongest_appeal="兼顾耐用与直觉",
            biggest_gap="折痕需模切",
            fact_card=FactCard("C3-self", fc_len_text),
            aesthetic_score=91.0,
            hard_condition_checks=(HardConditionCheck("保持盲文可读性", ConditionStatus.SATISFIED),),
            d11_thresholds=_satisfied_thresholds("单手可稳定定位盲文"),
        )
        cross_rev = CandidateInput(
            candidate_id="C3-cross",
            title="交叉修订稿",
            draft_origin=DraftOrigin.CROSS_REVISION,
            concrete_visual="外加塑料壳套卡",
            core_difference="叠加外壳保护",
            strongest_appeal="防水",
            biggest_gap="塑料壳削弱触觉反馈",
            fact_card=FactCard("C3-cross", fc_len_text),
            aesthetic_score=65.0,
            hard_condition_checks=(HardConditionCheck("保持盲文可读性", ConditionStatus.SATISFIED),),
            d11_thresholds=_satisfied_thresholds("外壳反而干扰触读"),
        )
        report = evaluate_candidates(
            extension=ext,
            candidates=[orig, self_rev, cross_rev],
            reviewers=EvaluationReviewers(host_is_director=False, author_identity_exposed=False),
            standalone_mode=True,
        )
        self.assertTrue(report.standalone_mode)
        self.assertTrue(report.fact_cards_equal_length)
        self.assertEqual(report.winner_candidate_id, "C3-self")
        self.assertTrue(any(c.category == "negative_result" for c in report.process_clues))

    def test_s7_switching_to_campus_wayfinding_extension_changes_value_criteria(self):
        """S7：切换为校园无障碍导视非商品扩展，内核不改而自动切换为导视体验判据。"""
        wayfinding_ext = ProjectExtension(
            project_id="campus-wayfinding-01",
            value_mode=ValueMode.NON_COMMERCIAL,
            hard_conditions=("轮椅视角 1.2m 高度无遮挡可读",),
            cultural_context={"scene": "高校教学楼走廊与坡道交汇处"},
            value_criteria=("轮椅使用者独立寻路成功率", "低视力高对比度识别"),
        )
        candidate = CandidateInput(
            candidate_id="C4",
            title="双高度触觉坡道导视牌",
            draft_origin=DraftOrigin.STANDALONE,
            concrete_visual="1.2m 倾斜哑光黄黑导视牌配凸起箭头",
            core_difference="贴合轮椅平视倾角",
            strongest_appeal="无需仰头或绕行即可确认无障碍电梯方向",
            biggest_gap="夜间反光需实测",
            fact_card=FactCard("C4", "铝合金哑光面板，安装高度 1.2m，含高对比图标与盲文。"),
            aesthetic_score=88.0,
            hard_condition_checks=(
                HardConditionCheck("轮椅视角 1.2m 高度无遮挡可读", ConditionStatus.SATISFIED, "实测倾角对齐 1.2m 视线"),
            ),
            d11_thresholds=_satisfied_thresholds("轮椅使用者可独立找到无障碍电梯"),
        )
        report = evaluate_candidates(
            extension=wayfinding_ext,
            candidates=[candidate],
            reviewers=EvaluationReviewers(host_is_director=True, author_identity_exposed=False),
            standalone_mode=True,
        )
        v = report.verdicts[0]
        self.assertEqual(v.verdict, VerdictStatus.ENTER_PROTOTYPE)
        self.assertEqual(v.applied_value_mode, ValueMode.NON_COMMERCIAL)
        self.assertEqual(v.applied_value_criteria, ("轮椅使用者独立寻路成功率", "低视力高对比度识别"))
        self.assertFalse(v.can_claim_sellable)

    def test_x6_blind_isolation_disclosure_and_human_vs_model_separation(self):
        """X6：作者身份暴露的主持人兼任总监禁宣称独立盲评；人类审美与模型预测分列；模板可解析。"""
        ext_text = (REPO_ROOT / "templates" / "extension.md").read_text(encoding="utf-8")
        self.assertIn("商业合规插槽", ext_text)
        self.assertIn("生产报价插槽", ext_text)
        self.assertIn("文化背景插槽", ext_text)
        self.assertIn("价值判据插槽", ext_text)

        ext = ProjectExtension.from_markdown(
            ext_text.replace("**项目标识（project_id）**：", "**项目标识（project_id）**：demo-x6")
            .replace("`commercial`（商品） / `non_commercial`（非商品体验）", "commercial")
        )
        self.assertEqual(ext.project_id, "demo-x6")
        self.assertEqual(ext.value_mode, ValueMode.COMMERCIAL)

        candidate = CandidateInput(
            candidate_id="C5",
            title="桌面铜镇纸",
            draft_origin=DraftOrigin.STANDALONE,
            concrete_visual="黄铜斜切镇纸",
            core_difference="斜切面随光线变色",
            strongest_appeal="触感温润",
            biggest_gap="仅文案说明未打样",
            fact_card=FactCard("C5", "黄铜材质，重 240g，单件打样报价待核。"),
            hard_condition_checks=(),
            d11_thresholds=D11Thresholds(
                real_contradiction=ThresholdItem(ConditionStatus.SATISFIED),
                method_change=ThresholdItem(ConditionStatus.SATISFIED),
                core_removal_effect=ThresholdItem(ConditionStatus.SATISFIED),
                audience_value=ThresholdItem(ConditionStatus.SATISFIED),
                only_copywriting_changed=True,
            ),
        )

        # 1) 作者身份暴露 + 主持人兼任总监，若宣称独立盲评必须报错阻断
        with self.assertRaises(ValueError):
            evaluate_candidates(
                extension=ext,
                candidates=[candidate],
                reviewers=EvaluationReviewers(
                    host_is_director=True,
                    author_identity_exposed=True,
                    is_pre_review=True,
                    claim_independent_blind=True,
                ),
            )

        # 2) 非盲评预审显式披露偏差，且人类审美与模型预测分列，模拟消费者不能证明购买
        report = evaluate_candidates(
            extension=ext,
            candidates=[candidate],
            reviewers=EvaluationReviewers(
                host_is_director=True,
                author_identity_exposed=True,
                is_pre_review=True,
                claim_independent_blind=False,
                human_aesthetic_notes=("人类评委认为比例克制",),
                model_predictions=("模型预测礼赠场景吸引力较高",),
                author_self_reports=("作者自述灵感源于日晷",),
            ),
        )
        self.assertFalse(report.governance.blind_review_valid)
        self.assertTrue(report.governance.disclosure_required)
        self.assertIn("非盲评", report.governance.disclosure_message)
        self.assertFalse(report.governance.simulated_consumer_proves_purchase)
        self.assertEqual(report.governance.human_aesthetic_notes, ("人类评委认为比例克制",))
        self.assertEqual(report.governance.model_predictions, ("模型预测礼赠场景吸引力较高",))
        self.assertEqual(report.governance.author_self_reports, ("作者自述灵感源于日晷",))
        # 仅文案变化退回定点返工
        self.assertEqual(report.verdicts[0].verdict, VerdictStatus.TARGETED_REWORK)

    def test_extension_filters_section_5_by_value_mode(self):
        """解析 templates/extension.md 第 5 节时按 value_mode 过滤，不混入异模式判据。"""
        md = """
- **项目标识（project_id）**：PRJ-MODE-01
- **价值模式（value_mode）**：`non_commercial`

### 1. 硬条件清单
- 硬条件 1：校园无障碍导视

### 5. 价值判据插槽（按 value_mode 切换）
- **若为 `commercial`（商品）**：
  - 售前可感细节与购买理由：礼品溢价
- **若为 `non_commercial`（非商品）**：
  - 核心体验目标：三秒内可辨识方向
  - 可观察成功证据：现场错行率下降
"""
        ext = ProjectExtension.from_markdown(md)
        self.assertEqual(ext.value_mode, ValueMode.NON_COMMERCIAL)
        self.assertEqual(ext.value_criteria, ("三秒内可辨识方向", "现场错行率下降"))


if __name__ == "__main__":
    unittest.main()
