"""T01 构建一致性与复杂度基线守卫测试（仅使用 Python 标准库）。"""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import build  # noqa: E402


class TestBuildAndBudgetGuard(unittest.TestCase):
    """验证多端构建一致性与 v0.5.1 +20% 复杂度减法预警边界。"""

    def test_v051_baseline_constants_are_pinned(self):
        """必须保留完整的 v0.5.1 固定基线与 20% 警戒线。"""
        self.assertEqual(build.BASELINE_RULES_BYTES, 10559)
        self.assertEqual(build.BASELINE_CORE_BYTES, 11025)
        self.assertAlmostEqual(build.BUDGET_WARN_RATIO, 0.20)

    def test_measure_core_excludes_platform_adapters(self):
        """统计口径必须排除平台适配器，仅统计通用规则与任务卡正文。"""
        metrics = build.measure_core_bytes(REPO_ROOT)
        self.assertIn("rules_bytes", metrics)
        self.assertIn("core_bytes", metrics)
        self.assertGreater(metrics["core_bytes"], metrics["rules_bytes"])
        # 即使修改 adapter，core_bytes 也不应变化
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            for d in ("rules", "adapters", "templates"):
                shutil.copytree(REPO_ROOT / d, tmp_root / d)
            shutil.copy2(REPO_ROOT / "VERSION", tmp_root / "VERSION")
            (tmp_root / "adapters" / "DOT.md").write_text("极长适配器文本" * 500, encoding="utf-8")
            metrics_modified = build.measure_core_bytes(tmp_root)
            self.assertEqual(metrics_modified["core_bytes"], metrics["core_bytes"])

    def test_budget_triggers_subtraction_audit_above_20_percent(self):
        """累计增长达到或超过 +20% 时触发强制减法审计预警，--strict-budget 返回非零。"""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            for d in ("rules", "adapters", "templates"):
                shutil.copytree(REPO_ROOT / d, tmp_root / d)
            shutil.copy2(REPO_ROOT / "VERSION", tmp_root / "VERSION")
            # 注入足够字节使 rules_bytes 超过 10559 * 1.20 = 12670.8
            (tmp_root / "rules" / "00-route.md").write_text(
                (REPO_ROOT / "rules" / "00-route.md").read_text(encoding="utf-8") + "\n" + ("规" * 1000),
                encoding="utf-8",
            )
            report = build.evaluate_budget(tmp_root)
            self.assertTrue(report["warn"])
            self.assertEqual(report["status"], "SUBTRACTION_AUDIT_REQUIRED")

    def test_build_check_detects_outdated_dist(self):
        """dist 过期或缺失时 --check 必须失败，重新 build 后通过。"""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            for d in ("rules", "adapters", "templates"):
                shutil.copytree(REPO_ROOT / d, tmp_root / d)
            shutil.copy2(REPO_ROOT / "VERSION", tmp_root / "VERSION")
            shutil.copy2(REPO_ROOT / "build.py", tmp_root / "build.py")
            # 未生成 dist 前 --check 应失败
            res_fail = subprocess.run(
                [sys.executable, "build.py", "--check"],
                cwd=tmp_root,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(res_fail.returncode, 0)
            # build 后 --check 应通过
            res_build = subprocess.run(
                [sys.executable, "build.py"],
                cwd=tmp_root,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("DOT", res_build.stdout)
            res_ok = subprocess.run(
                [sys.executable, "build.py", "--check"],
                cwd=tmp_root,
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_ok.returncode, 0)


if __name__ == "__main__":
    unittest.main()
