"""Regression checks with a disposable copy and deterministic HTTP responses."""
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml
import uptime

ROOT = Path(__file__).resolve().parents[1]


class Quality(unittest.TestCase):
    def test_probes(self):
        checks = list(uptime.targets())
        for mode in ("ok", "primary", "backup", "html-pdf"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                calls = []
                summary = Path(tmp, "summary")

                def request(url, pdf):
                    calls.append(url)
                    if mode == "primary" and url == checks[0][1]:
                        return "503", b"unavailable"
                    if mode == "backup" and url.startswith(uptime.SITES[1][1]):
                        return "curl 28", b""
                    if pdf:
                        return ("200", b"<html>") if mode == "html-pdf" else ("206", b"%PDF-")
                    matches = [(n, s) for _, u, n, s in checks if u == url]
                    return str(matches[0][1]), " ".join(n for n, _ in matches).encode()

                with patch.dict(os.environ, GITHUB_STEP_SUMMARY=str(summary)), contextlib.redirect_stdout(io.StringIO()):
                    status = uptime.run(request, lambda _: None)
                has_pdf = any(item[2] == "%PDF-" for item in checks)
                should_fail = mode in ("primary", "backup") or (mode == "html-pdf" and has_pdf)
                self.assertEqual(status, int(should_fail))
                self.assertEqual(summary.read_text().count("| ["), len(checks))
                self.assertEqual(set(calls), {c[1] for c in checks})

    def test_offline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for item in ("_data", "_layouts", "_includes", "_projects", "_publications", "docs"):
                if (ROOT / item).exists():
                    shutil.copytree(ROOT / item, root / item)
            for name in ("check_portfolio_sync.py", "index_empty.html", "assets/avatar.jpg",
                         "update-date.py", "style.css", "script.js", "portfolio-single-file.html"):
                (root / name).parent.mkdir(exist_ok=True)
                shutil.copy(ROOT / name, root / name)
            # Independent Git date for the disposable data set.
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "add", "_data"], cwd=root, check=True)
            subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
                            "commit", "-qm", "fixture"], cwd=root, check=True,
                           env=dict(os.environ, GIT_COMMITTER_DATE="2001-01-01T00:00:00Z"))
            out = root / "portfolio-single-file.html"

            def run(*args, status=0, script="check_portfolio_sync.py"):
                result = subprocess.run([sys.executable, script, *args], cwd=root, capture_output=True, text=True)
                self.assertEqual(result.returncode, status, result.stdout + result.stderr)
                self.assertNotIn("Traceback", result.stderr)

            directory = root / "_projects"
            if directory.exists():
                shutil.rmtree(directory)
            directory.mkdir()
            record = {"title": "Demo", "meta": "Solo", "desc": "Test", "tech": ["Repeated-tag"]}
            (directory / "demo.md").write_text("---\n" + yaml.safe_dump(
                {"zh": record, "en": {**record, "title": "Other"}}) + "---\n")
            run("--write")
            expected = out.read_text()
            run("--write")
            self.assertEqual(out.read_text(), expected)
            for old, new in (("Repeated-tag", ""), (">Other</h3>", ">Demo</h3>")):
                self.assertIn(old, expected)
                out.write_text(expected.replace(old, new, 1))
                run(status=1)
            out.write_text(expected)
            (directory / "demo.md").unlink()
            run(status=1)
            exp = root / "_data/experience.yml"
            for roles in ("roles:\n", "roles: []\n"):
                exp.write_text(roles)
                run("--write")
                run()
                for fragment in ('id="experience"', 'href="#projects"', 'id="projects"'):
                    self.assertNotIn(fragment, out.read_text())
            exp.write_text("roles: invalid\n")
            run(status=1)
            exp.write_text("roles: []\n")
            run(script="update-date.py")
            run()
            email = yaml.safe_load((root / "_data/social.yml").read_text())["email"]
            self.assertIn("mailto:" + email, out.read_text())
            (root / "index_empty.html").write_text("var codes = [65];")
            run(status=1)

    def test_deploy_graph(self):
        jobs = yaml.safe_load((ROOT / ".github/workflows/deploy.yml").read_text())["jobs"]
        for name in ("github-pages", "cloudflare-pages"):
            self.assertEqual(jobs[name]["needs"], "verify")
            self.assertIn("needs.verify.outputs.publish == 'true'", jobs[name]["if"])


if __name__ == "__main__":
    unittest.main()
