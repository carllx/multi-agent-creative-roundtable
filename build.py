"""Build portable host instructions. No network or third-party packages."""
from pathlib import Path
import argparse

root = Path(__file__).resolve().parent

# v0.5.1 固定基线（对应 0b0034d / d168264，排除平台适配器）
BASELINE_RULES_BYTES = 10559
BASELINE_CORE_BYTES = 11025
BUDGET_WARN_RATIO = 0.20


def read(path, base_root=root):
    """读取并去除首尾空白的 UTF-8 文本文件。"""
    return (base_root / path).read_text(encoding="utf-8").strip()


def _load_sorted_rules(base_root=root):
    """按 00–09 顺序加载通用规则文件列表，校验索引完整性。"""
    rules = sorted((base_root / "rules").glob("*.md"))
    if [p.name[:2] for p in rules] != [f"{i:02}" for i in range(10)]:
        raise SystemExit("Expected one rule per index 00–09")
    return rules


def _join_core(rules, include_brief=True, base_root=root):
    """按构建顺序拼接通用规则（及可选任务卡模板）正文。"""
    paths = rules + ([Path("templates/brief.md")] if include_brief else [])
    return "\n\n".join(read(p, base_root) for p in paths)


def _delta_ratio(current_bytes, baseline_bytes):
    """计算相对基线字节数的增长比例。"""
    return (current_bytes - baseline_bytes) / baseline_bytes


def measure_core_bytes(base_root=root):
    """统计编译后通用规则与任务卡正文的 UTF-8 字节数（排除平台适配器）。"""
    rules = _load_sorted_rules(base_root)
    return {
        "rules_bytes": len(_join_core(rules, include_brief=False, base_root=base_root).encode("utf-8")),
        "core_bytes": len(_join_core(rules, include_brief=True, base_root=base_root).encode("utf-8")),
    }


def evaluate_budget(base_root=root):
    """对照 v0.5.1 基线评估规则体量增长，达到 +20% 时返回减法审计预警。"""
    metrics = measure_core_bytes(base_root)
    rules_delta_ratio = _delta_ratio(metrics["rules_bytes"], BASELINE_RULES_BYTES)
    core_delta_ratio = _delta_ratio(metrics["core_bytes"], BASELINE_CORE_BYTES)
    warn = rules_delta_ratio >= BUDGET_WARN_RATIO or core_delta_ratio >= BUDGET_WARN_RATIO
    return {
        **metrics,
        "baseline_rules_bytes": BASELINE_RULES_BYTES,
        "baseline_core_bytes": BASELINE_CORE_BYTES,
        "rules_delta_ratio": rules_delta_ratio,
        "core_delta_ratio": core_delta_ratio,
        "warn": warn,
        "status": "SUBTRACTION_AUDIT_REQUIRED" if warn else "OK",
    }


def build(check=False, base_root=root):
    """编译多端产物并执行一致性校验与复杂度基线检查。"""
    rules = _load_sorted_rules(base_root)
    body = _join_core(rules, include_brief=True, base_root=base_root)
    version = read("VERSION", base_root)
    header = f"# Multi-Agent Creative Roundtable · v{version} 候选"
    outputs = {"DOT": "creative-roundtable/SKILL.md", "ChatGPT": "ChatGPT.md", "Gemini": "Gemini.md"}
    for platform, path in outputs.items():
        target = base_root / "dist" / path
        prefix = ""
        if platform == "DOT":
            prefix = "---\nname: creative-roundtable\ndescription: 主持多视角创意推演、生成会议任务包、深化原稿或审查讨论质量。用于需要多种创作方法和作品评审的开放式设计任务。\n---\n\n"
        content = prefix + header + "\n\n" + read(f"adapters/{platform}.md", base_root) + "\n\n" + body + "\n"
        if check:
            if not target.exists() or target.read_bytes() != content.encode("utf-8"):
                raise SystemExit(f"Missing or outdated: {target}")
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content.encode("utf-8"))
        print(platform, version, "OK")

    budget = evaluate_budget(base_root)
    print(
        f"Budget: rules={budget['rules_bytes']}B ({budget['rules_delta_ratio']:+.1%} vs {BASELINE_RULES_BYTES}B), "
        f"core={budget['core_bytes']}B ({budget['core_delta_ratio']:+.1%} vs {BASELINE_CORE_BYTES}B) [{budget['status']}]"
    )
    if budget["warn"]:
        print("WARNING: 通用规则体量累计增长已达 +20% 警戒线，请执行强制规则减法审计。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    build(check=parser.parse_args().check)
