"""Check portable packaging and both installation scopes without using a real home."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import install


# Project and user skill directories as documented by each platform.
EXPECTED = {
    "claude-code": (".claude/skills", ".claude/skills"),
    "codex": (".agents/skills", ".agents/skills"),
    "cursor": (".cursor/skills", ".cursor/skills"),
    "gemini-cli": (".gemini/skills", ".gemini/skills"),
    "github-copilot": (".github/skills", ".copilot/skills"),
    "opencode": (".opencode/skills", ".config/opencode/skills"),
    "kiro": (".kiro/skills", ".kiro/skills"),
    "cline": (".cline/skills", ".cline/skills"),
    "qoder": (".qoder/skills", ".qoder/skills"),
    "antigravity": (".agents/skills", ".agents/skills"),
    "openclaw": ("skills", ".openclaw/skills"),
    "devin": (".devin/skills", ".config/devin/skills"),
}


class PackageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="安装 test ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def test_platform_matrix(self):
        self.assertEqual(set(EXPECTED), set(install.PATHS))
        for agent, paths in EXPECTED.items():
            for scope, expected in zip(("project", "user"), paths):
                with self.subTest(agent=agent, scope=scope):
                    root = self.root / agent / scope
                    root.mkdir(parents=True)
                    with patch.object(Path, "home", return_value=root):
                        target = install.destination(agent, root if scope == "project" else None)
                    self.assertEqual(target, root / expected / "academic-humanizer-zh")
                    install.install(target)
                    self.assertEqual({p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file()},
                                     set(install.FILES))
                    for rel in install.FILES:
                        self.assertEqual((target / rel).read_bytes(), (install.ROOT / rel).read_bytes())
                    self.check_links(target)

    def check_links(self, folder):
        for p in folder.rglob("*.md"):
            for ref in re.findall(r"\]\(([^)]+)\)", p.read_text(encoding="utf-8")):
                if not ref.startswith(("https://", "#")):
                    target = (p.parent / ref.split("#")[0]).resolve()
                    self.assertTrue(target.is_relative_to(folder) and target.is_file(), ref)

    def test_frontmatter(self):
        data = (install.ROOT / "SKILL.md").read_text(encoding="utf-8")
        meta = data.split("---\n")[1]
        self.assertIn("name: " + install.NAME + "\n", meta)
        self.assertIn('version: "2.0.0"', meta)
        desc = re.search(r"(?m)^description: (.+)$", meta).group(1)
        self.assertTrue(1 <= len(desc) <= 1024)
        self.assertIn("$" + install.NAME, (install.ROOT / "agents/openai.yaml").read_text(encoding="utf-8"))

    def test_dry_and_existing(self):
        target = install.destination("codex", self.root)
        install.install(target, dry_run=True)
        self.assertFalse(target.parent.exists())
        install.install(target)
        self.assertEqual(install.install(target), "已是当前版本")
        existing = target / "SKILL.md"
        existing.write_bytes(b"local edit")
        with self.assertRaises(FileExistsError):
            install.install(target)
        self.assertEqual(existing.read_bytes(), b"local edit")

    def test_portable(self):
        body = install.portable()
        self.assertNotIn("](references/", body)
        self.assertNotIn("scripts/audit.py", body)
        self.assertIn("Copyright (c) 2025 Siqi Chen", body)
        self.assertEqual(re.findall(r"(?m)^\| (\d\d) \|", body), [f"{i:02d}" for i in range(1, 27)])
        self.assertIn("交付前 18 项自检", body)
        self.assertIn("范例一", body)
        self.assertIn("Word 交付", body)

    def test_standalone_cli(self):
        result = self.root / "中文 单文件.md"
        cmd = [sys.executable, "-X", "utf8", "scripts/install.py", "--portable", str(result)]
        self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        self.assertEqual(result.read_text(encoding="utf-8"), install.portable())
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)

    def test_cli_install_and_run(self):
        subprocess.run([sys.executable, "-X", "utf8", "scripts/install.py", "--agent", "claude-code",
                        "--project", str(self.root)], check=True, capture_output=True)
        script = self.root / ".claude/skills/academic-humanizer-zh/scripts/audit.py"
        sample = self.root / "样本.txt"
        sample.write_text("具有重要意义", encoding="utf-8")
        r = subprocess.check_output([sys.executable, str(script), str(sample)], cwd=self.root)
        self.assertIn("具有重要意义", r.decode("utf-8"))
