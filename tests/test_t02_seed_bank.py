"""T02 跨项目隔离的独立种子发现、筛选与未入选复看闭环测试（仅使用 Python 标准库）。"""
import tempfile
import unittest
from pathlib import Path

from roundtable.seed_bank import (
    AutoReplaceForbiddenError,
    InvalidTransitionError,
    PersistenceUnavailableError,
    ProjectIsolationError,
    ProjectSeedBank,
    SeedCategory,
    SeedStatus,
    UserConfirmationRequiredError,
)


class TestT02SeedBank(unittest.TestCase):
    """覆盖 S8、S10、S11、P1、P2、P5 及无持久化环境诚实报告。"""

    def test_p1_cross_project_isolation(self):
        """P1/D13: 不同项目各自维护独立种子库，禁止跨项目读取或混入。"""
        with tempfile.TemporaryDirectory() as tmp:
            bank_a = ProjectSeedBank("project-alpha", storage_dir=Path(tmp))
            bank_b = ProjectSeedBank("project-beta", storage_dir=Path(tmp))

            seed_a = bank_a.discover(
                category=SeedCategory.OBJECT_MATERIAL,
                raw_element="旧式铁皮暖水瓶",
                raw_context="独居老人清晨提水冲茶的动作与热气",
            )
            self.assertEqual(seed_a.project_id, "project-alpha")
            self.assertEqual(seed_a.status, SeedStatus.DISCOVERED)

            self.assertEqual(bank_b.list_seeds(), [])
            with self.assertRaises(KeyError):
                bank_b.get(seed_a.seed_id)

            with self.assertRaises(ProjectIsolationError):
                bank_b.import_seed(seed_a)

            res_a = bank_a.save()
            self.assertTrue(res_a.persisted)
            bank_b_reloaded = ProjectSeedBank("project-beta", storage_dir=Path(tmp))
            bank_b_reloaded.load()
            self.assertEqual(bank_b_reloaded.list_seeds(), [])

            # 非法项目标识直接阻断
            with self.assertRaises(ProjectIsolationError):
                ProjectSeedBank("../escape")

    def test_s8_d12_standalone_discovery_without_meeting_or_ideation(self):
        """S8/D12: 仅运行种子发现与筛选时不开会、不匹配艺术家、不生成方案。"""
        bank = ProjectSeedBank("project-standalone")
        result = bank.run_standalone_discovery(
            [
                (
                    SeedCategory.BEHAVIOR_RITUAL,
                    "菜场摊主用红绳捆扎青菜",
                    "清晨五点半湿冷摊位前的固定手势与默契交易",
                ),
                (
                    SeedCategory.CONTRADICTION_NEED,
                    "社区电梯盲文按钮被广告贴纸覆盖",
                    "视障居民摸索楼层时的犹豫与反复确认",
                ),
            ]
        )
        self.assertEqual(result.project_id, "project-standalone")
        self.assertEqual(result.mode, "seed_discovery_only")
        self.assertFalse(result.meeting_triggered)
        self.assertFalse(result.artist_matched)
        self.assertFalse(result.ideation_generated)
        self.assertEqual(len(result.seeds), 2)
        self.assertTrue(all(s.status == SeedStatus.DISCOVERED for s in result.seeds))

    def test_s10_seven_categories_and_dual_track_1_to_n_framings(self):
        """S10: 覆盖七类元素探索与双轨保留（原始元素及语境 + 1-to-N 抽象切入点）。"""
        self.assertEqual(len(SeedCategory), 7)
        bank = ProjectSeedBank("project-dual-track")
        seed = bank.discover(
            category=SeedCategory.EMOTION_MEMORY,
            raw_element="门框上的铅笔身高刻痕",
            raw_context="老屋拆迁前母亲用手机逐年拍下墙面刻痕",
        )
        f1 = bank.add_framing(
            seed.seed_id,
            question="当不可搬迁的物理痕迹即将消失时，记忆如何重新附着于日常行为？",
            core_contradiction="物理载体不可携带 vs 成长时间线需要持续见证",
        )
        f2 = bank.add_framing(
            seed.seed_id,
            question="代际之间未曾说出口的照料，如何通过可触碰的尺度变化被感知？",
            core_contradiction="隐性照料劳动 vs 显性空间留存",
        )
        self.assertEqual(seed.status, SeedStatus.FRAMED)
        self.assertEqual(len(seed.framings), 2)
        self.assertEqual([f.framing_id for f in seed.framings], [f1.framing_id, f2.framing_id])
        # 原始具体元素与语境完整保留，不被抽象切入点覆盖
        self.assertEqual(seed.raw_element, "门框上的铅笔身高刻痕")
        self.assertEqual(seed.raw_context, "老屋拆迁前母亲用手机逐年拍下墙面刻痕")

    def test_s11_seven_state_lifecycle_and_parked_reactivation_loop(self):
        """S11: 7 态流转闭环及未入选 Parked 复看激活，严禁直入 Archived。"""
        bank = ProjectSeedBank("project-lifecycle")
        s1 = bank.discover(
            category=SeedCategory.PLACE_CULTURE,
            raw_element="骑楼下的竹编晾衣杆",
            raw_context="梅雨季邻里共用檐下空间的默契轮流",
        )
        # 禁止跳过筛选与确认直入 Archived
        with self.assertRaises(InvalidTransitionError):
            bank.archive(s1.seed_id, "跳过流程")

        bank.add_framing(s1.seed_id, "半公共檐下空间如何协调私密晒晾与邻里通行？")
        with self.assertRaises(InvalidTransitionError):
            bank.archive(s1.seed_id, "Framed 禁直入归档")

        bank.screen(s1.seed_id, rationale="具有强地域动作支撑，但本轮优先聚焦室内场景")
        with self.assertRaises(InvalidTransitionError):
            bank.archive(s1.seed_id, "Screened 禁直入归档")

        # D09 用户确认未入选 -> Parked（保留复看权）
        bank.confirm_selection(
            s1.seed_id,
            select=False,
            user_confirmed=True,
            rationale="首轮暂存为未入选，留待复看",
        )
        self.assertEqual(s1.status, SeedStatus.PARKED)

        # 未入选复看激活：Parked -> Reactivated -> [D09 用户确认] -> Selected
        bank.reactivate(s1.seed_id, rationale="第二轮拓展半公共空间议题，重新评估")
        self.assertEqual(s1.status, SeedStatus.REACTIVATED)
        with self.assertRaises(InvalidTransitionError):
            bank.archive(s1.seed_id, "Reactivated 禁直入归档")

        bank.confirm_selection(
            s1.seed_id,
            select=True,
            user_confirmed=True,
            rationale="复看后确认入选",
        )
        self.assertEqual(s1.status, SeedStatus.SELECTED)
        self.assertEqual(
            s1.history,
            ["Discovered", "Framed", "Screened", "Parked", "Reactivated", "Selected"],
        )

        # 已完成生命周期后允许归档
        bank.archive(s1.seed_id, "项目结项归档")
        self.assertEqual(s1.status, SeedStatus.ARCHIVED)

    def test_p2_d09_user_confirmation_gate(self):
        """P2/D09: 未经用户显式确认，禁止将 Screened 或 Reactivated 种子转为 Selected/Parked。"""
        bank = ProjectSeedBank("project-d09")
        s1 = bank.discover(
            category=SeedCategory.SOCIAL_CHANGE,
            raw_element="外卖骑手在写字楼外墙贴的换电柜手写地图",
            raw_context="新旧园区门禁收紧后骑手自发共享绕行路径",
        )
        bank.add_framing(s1.seed_id, "算法路径盲区如何催生劳动者的线下互助标注？")
        bank.screen(s1.seed_id, rationale="事实锚点清晰")

        with self.assertRaises(UserConfirmationRequiredError):
            bank.confirm_selection(s1.seed_id, select=True, user_confirmed=False)
        self.assertEqual(s1.status, SeedStatus.SCREENED)

    def test_p5_forbid_auto_replace_selected_seeds(self):
        """P5: 复看激活并确认入选时，严禁自动替换已选种子。"""
        bank = ProjectSeedBank("project-p5")
        s1 = bank.discover(
            category=SeedCategory.PERSON_RELATION,
            raw_element="夜班公交司机与末班常客的点头暗号",
            raw_context="凌晨末班车停靠前多等十秒的默契",
        )
        bank.add_framing(s1.seed_id, "高密度通勤城市中微弱而稳定的非语言信任如何建立？")
        bank.screen(s1.seed_id, rationale="首选线索")
        bank.confirm_selection(s1.seed_id, select=True, user_confirmed=True)

        s2 = bank.discover(
            category=SeedCategory.OBJECT_MATERIAL,
            raw_element="修补过的旧瓷碗金缮裂纹",
            raw_context="年轻人收集家中破损器皿集中送修",
        )
        bank.add_framing(s2.seed_id, "器物损伤被显性保留后如何改变使用者的珍惜尺度？")
        bank.screen(s2.seed_id, rationale="首轮暂存")
        bank.confirm_selection(s2.seed_id, select=False, user_confirmed=True)
        bank.reactivate(s2.seed_id, rationale="复看拟增选")

        # 显式禁止 auto_replace=True
        with self.assertRaises(AutoReplaceForbiddenError):
            bank.confirm_selection(
                s2.seed_id,
                select=True,
                user_confirmed=True,
                auto_replace=True,
            )

        # 达到 max_selected=1 上限时禁止自动替换已有 Selected
        with self.assertRaises(AutoReplaceForbiddenError):
            bank.confirm_selection(
                s2.seed_id,
                select=True,
                user_confirmed=True,
                max_selected=1,
            )
        self.assertEqual(s1.status, SeedStatus.SELECTED)
        self.assertEqual(s2.status, SeedStatus.REACTIVATED)

    def test_honest_reporting_without_persistence(self):
        """无持久化环境时如实报告未写入，严禁虚构写入成功。"""
        bank = ProjectSeedBank("project-ephemeral", storage_dir=None)
        bank.discover(
            category=SeedCategory.OBJECT_MATERIAL,
            raw_element="褪色塑料路障",
            raw_context="老巷口居民用旧路障占位晒被子",
        )
        res = bank.save()
        self.assertFalse(res.persisted)
        self.assertEqual(res.backend, "none")

        with self.assertRaises(PersistenceUnavailableError):
            bank.save(require_persisted=True)
        with self.assertRaises(PersistenceUnavailableError):
            bank.load()

        # 目标路径被普通文件占用导致无法写入时，也必须如实报告 persisted=False
        with tempfile.TemporaryDirectory() as tmp:
            occupied = Path(tmp) / "not-a-dir"
            occupied.write_text("occupied", encoding="utf-8")
            bank_bad = ProjectSeedBank("project-bad-io", storage_dir=occupied)
            bank_bad.discover(
                category=SeedCategory.BEHAVIOR_RITUAL,
                raw_element="石阶上的粉笔跳格子",
                raw_context="放学后儿童反复涂改规则",
            )
            bad_res = bank_bad.save()
            self.assertFalse(bad_res.persisted)
            with self.assertRaises(PersistenceUnavailableError):
                bank_bad.save(require_persisted=True)

    def test_reactivated_unconfirmed_returns_to_parked_and_suggest_revisit(self):
        """未获确认的 Reactivated 退回 Parked（禁直入 Archived），支持主动复看触发。"""
        bank = ProjectSeedBank("project-revisit")
        s1 = bank.discover(
            category=SeedCategory.SOCIAL_CHANGE,
            raw_element="夜班通勤末班车",
            raw_context="凌晨两点站台乘客互相让座却零对话",
            facts=("站点末班车发车时间 01:45",),
            interpretations=("低声环境促成非语言默契",),
            assumptions=("乘客倾向不打扰他人的微信号",),
        )
        self.assertEqual(s1.facts, ("站点末班车发车时间 01:45",))
        self.assertEqual(s1.interpretations, ("低声环境促成非语言默契",))
        self.assertEqual(s1.assumptions, ("乘客倾向不打扰他人的微信号",))
        bank.add_framing("S1", "如何在零语言交流中传递安全感？")
        bank.screen("S1", "暂不匹配当前礼品场景")
        bank.confirm_selection("S1", select=False, user_confirmed=True)
        revisit_list = bank.suggest_revisit("zero_selected")
        self.assertEqual([r.seed_id for r in revisit_list], ["S1"])
        bank.reactivate("S1", "新增非礼品夜间体验线")
        # 复看后用户仍未选定，退回 Parked，不得直接进入 Archived
        back_to_parked = bank.confirm_selection("S1", select=False, user_confirmed=True)
        self.assertEqual(back_to_parked.status, SeedStatus.PARKED)


if __name__ == "__main__":
    unittest.main()
