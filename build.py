"""Build portable host instructions. No network or third-party packages."""
from pathlib import Path
import argparse

root = Path(__file__).resolve().parent

def read(path):
    return (root / path).read_text(encoding="utf-8").strip()

def build(check=False):
    rules = sorted((root / "rules").glob("*.md"))
    if [p.name[:2] for p in rules] != [f"{i:02}" for i in range(10)]:
        raise SystemExit("Expected one rule per index 00–09")
    body = "\n\n".join(read(p) for p in rules + [Path("templates/brief.md")])
    version = read("VERSION")
    header = f"# Multi-Agent Creative Roundtable · v{version} 候选"
    outputs = {"DOT": "creative-roundtable/SKILL.md", "ChatGPT": "ChatGPT.md", "Gemini": "Gemini.md"}
    for platform, path in outputs.items():
        target = root / "dist" / path
        prefix = ""
        if platform == "DOT":
            prefix = "---\nname: creative-roundtable\ndescription: 主持多视角创意推演、生成会议任务包、深化原稿或审查讨论质量。用于需要多种创作方法和作品评审的开放式设计任务。\n---\n\n"
        content = prefix + header + "\n\n" + read(f"adapters/{platform}.md") + "\n\n" + body + "\n"
        if check:
            if not target.exists() or target.read_bytes() != content.encode("utf-8"):
                raise SystemExit(f"Missing or outdated: {target}")
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content.encode("utf-8"))
        print(platform, version, "OK")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    build(parser.parse_args().check)
