"""Copy only the runtime files to an Agent Skills directory. No network access."""
import argparse
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
NAME = "academic-humanizer-zh"
FILES = (
    "SKILL.md", "NOTICE.md", "agents/openai.yaml", "scripts/audit.py",
    "references/edit.md", "references/engineering.md", "references/voice.md",
    "references/patterns.md",
)
# Project-relative path, followed by the user-relative path if it differs.
PATHS = {
    "claude-code": (".claude/skills",),
    "codex": (".agents/skills",),
    "cursor": (".cursor/skills",),
    "gemini-cli": (".gemini/skills",),
    "github-copilot": (".github/skills", ".copilot/skills"),
    "opencode": (".opencode/skills", ".config/opencode/skills"),
    "kiro": (".kiro/skills",),
    "cline": (".cline/skills",),
    "qoder": (".qoder/skills",),
    "antigravity": (".agents/skills",),
    "openclaw": ("skills", ".openclaw/skills"),
    "devin": (".devin/skills", ".config/devin/skills"),
}


def destination(agent, project=None):
    base = Path.home() if project is None else Path(project)
    if not base.is_dir():
        raise ValueError(f"请选择已存在的目录。{base}")
    return base.resolve() / PATHS[agent][-1 if project is None else 0] / NAME


def install(target, dry_run=False):
    for rel in FILES:
        if not (ROOT / rel).is_file():
            raise FileNotFoundError(f"缺少技能文件 {rel}")
    if target.is_symlink():
        raise FileExistsError(f"目标为链接，保留原样。{target}")
    if target.exists():
        if all((target / rel).is_file() and
               (target / rel).read_bytes() == (ROOT / rel).read_bytes() for rel in FILES):
            return "已是当前版本"
        raise FileExistsError(f"目标已存在且内容不同。请先备份并移出旧目录。{target}")
    if dry_run:
        return "预计安装"
    target.parent.mkdir(parents=True, exist_ok=True)
    # Reserve the destination atomically. Never merge into another installation.
    target.mkdir()
    for rel in FILES:
        dest = target / rel
        dest.parent.mkdir(exist_ok=True)
        with (ROOT / rel).open("rb") as src, dest.open("xb") as out:
            shutil.copyfileobj(src, out)
    return "已安装"


def portable():
    """A pasteable edition for chat clients without a skill filesystem."""
    entry = (ROOT / "SKILL.md").read_text(encoding="utf-8").split("---\n", 2)[2]
    entry = entry.split("长稿或双稿对照可运行", 1)[0].strip()
    sections = ["# 中文工科论文润色与复核 2.0.0 · 单文件版",
                "按下列规则处理用户提供的文字或稿件。所有参考规则都在下文。"
                "此版不含检查脚本，逐项对照原稿和修订稿，明确说明未检查的文档对象。",
                entry.split("\n", 1)[1].strip()]
    for rel in ("references/voice.md", "references/patterns.md", "references/edit.md",
                "references/engineering.md", "NOTICE.md"):
        text = (ROOT / rel).read_text(encoding="utf-8").strip()
        sections.append(re.sub(r"(?m)^- 脚本的.*$", "", text))
    return re.sub(r"\[([^\]]+)\]\((?:references/|\.\./)[^)]+\)", r"《\1》", "\n\n".join(sections)) + "\n"


def main():
    parser = argparse.ArgumentParser(description="离线安装或导出中文工科论文润色技能")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--agent", choices=sorted(PATHS), help="安装到目标平台")
    mode.add_argument("--portable", type=Path, help="导出单文件 Markdown，不覆盖现有文件")
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--project", type=Path, help="指定项目根目录")
    scope.add_argument("--user", action="store_true", help="安装到当前用户目录")
    parser.add_argument("--dry-run", action="store_true", help="只显示目标，不写入")
    args = parser.parse_args()
    try:
        if args.portable is not None:
            if args.project is not None or args.user:
                parser.error("导出单文件时不指定安装范围")
            data = portable()
            if not args.dry_run:
                with args.portable.open("x", encoding="utf-8") as file:
                    file.write(data)
            print("预计导出" if args.dry_run else "已导出", args.portable)
        else:
            if args.project is None and not args.user:
                parser.error("请选择 --project 项目路径 或 --user")
            target = destination(args.agent, args.project)
            print(install(target, args.dry_run), target)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
