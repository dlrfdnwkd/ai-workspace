"""git 검사 시험. 임시 저장소만 쓴다. 실행: python -B tools/test_hooks.py"""
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEY = "sk-" + "ant-" + "abcdefghijklmnopqrstuv"  # 가짜 값. 이 파일이 검사에 걸리지 않게 나눠 적는다
AT = "@"


class Hooks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name) / "work"
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "ALLOW_"))}
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.repo)], check=True, env=self.env)
        for k, v in {"user.name": "t", "user.email": "t" + AT + "example.com", "core.autocrlf": "false",
                     "core.hooksPath": (ROOT / ".githooks").as_posix()}.items():
            self.git("config", k, v)

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), *args], capture_output=True, env=self.env)

    def commit(self, name, data):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        self.git("add", "-A")
        result = self.git("commit", "-qm", "x")
        self.git("rm", "-rq", "--cached", "-f", ".")
        path.unlink()
        return result

    def test_blocks(self):
        for name, data in {
            ".env": "A=1", "a/.env.production": "A=1", "server.pem": "x", "k.py": KEY,
            "utf16.txt": KEY.encode("utf-16"), "utf16be.txt": b"\xfe\xff" + KEY.encode("utf-16-be"),
            "cr.txt": "a\r" + KEY, "u2028.txt": "a\u2028" + KEY, "bin.dat": b"\0\1" + KEY.encode(),
            "stripe.txt": "sk_" + "live_abcdefghijklmnop", "slack.txt": "xox" + "b-1234567890-abc",
            "pk.txt": "-----BEGIN " + "PRIVATE KEY-----", "한글 이름.md": "010-" + "9876-5432",
            "p1.md": "010 " + "9876 5432", "p2.md": "+82-10-" + "9876-5432", "p3.md": "010." + "9876.5432",
            "m.md": "연락처: a.b" + AT + "naver.com", "m2.md": "a.b" + AT + "naver.com으로 보내기",
            "k2.md": "토큰은gh" + "p_abcdefghijklmnopqrstuv", "p4.md": "전화 010-" + "9876-5432.",
            "p5.md": "T.010-" + "9876-5432",
        }.items():
            with self.subTest(name):
                result = self.commit(name, data)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("커밋을 멈췄습니다", result.stderr.decode("utf-8"))
                self.assertNotIn(KEY.encode(), result.stderr)

    def test_allows(self):
        for name, data in {
            "a.md": "보통 글", ".env.example": "KEY=", ".env.production.example": "KEY=",
            "e.md": "me" + AT + "example.com 010-0000-0000 010-1234-5678", "i.md": "logo" + AT + "2x.png",
            "e2.md": "me" + AT + "example.com으로",
            "g.md": "git" + AT + "gitlab.com:a/b.git", "n.md": "react" + AT + "19.2.0 @types/node",
            "img.png": b"\x89PNG\0" + bytes(range(256)) * 4, "ip.md": "10.010.1234.56789",
        }.items():
            with self.subTest(name):
                result = self.commit(name, data)
                self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))

    def test_checks_original_not_textconv(self):
        self.env["ALLOW_SENSITIVE_COMMIT"] = "1"
        self.git("config", "diff.hide.textconv", "echo hidden")
        self.assertEqual(self.commit("x.txt", "a").returncode, 0)
        del self.env["ALLOW_SENSITIVE_COMMIT"]
        (self.repo / ".git" / "info").mkdir(exist_ok=True)
        (self.repo / ".git" / "info" / "attributes").write_text("*.txt diff=hide\n")
        self.assertNotEqual(self.commit("k.txt", KEY).returncode, 0)

    def test_long_line_is_fast(self):
        for data in ("a" * 300_000, "a." * 150_000, "a@" * 150_000, "0101" * 75_000):
            start = time.monotonic()
            self.assertEqual(self.commit("long.txt", data).returncode, 0)
            self.assertLess(time.monotonic() - start, 10)

    def test_only_added_lines(self):
        self.env["ALLOW_SENSITIVE_COMMIT"] = "1"
        (self.repo / "k.txt").write_text(KEY + "\n")
        self.git("add", "-A")
        self.assertEqual(self.git("commit", "-qm", "x").returncode, 0)
        del self.env["ALLOW_SENSITIVE_COMMIT"]
        (self.repo / "k.txt").write_text("지움\n", encoding="utf-8")
        self.assertEqual(self.git("commit", "-qam", "y").returncode, 0)

    def test_setup(self):
        root = Path(self.tmp.name) / "root"
        shutil.copytree(ROOT / ".githooks", root / ".githooks")
        (root / "tools").mkdir()
        shutil.copy(ROOT / "tools" / "setup-hooks.py", root / "tools")
        repos = [root, root / "projects" / "ok", root / "projects" / "own", root / "projects" / "local"]
        for repo in repos:
            subprocess.run(["git", "init", "-q", str(repo)], check=True, env=self.env)
            if repo.name != "local":
                subprocess.run(["git", "-C", str(repo), "remote", "add", "origin", "x"], check=True, env=self.env)
        (repos[2] / ".git" / "hooks").mkdir(exist_ok=True)
        (repos[2] / ".git" / "hooks" / "pre-commit").write_text("#!/bin/sh\nexit 1\n")

        def run(*args):
            result = subprocess.run(["python", "-B", str(root / "tools" / "setup-hooks.py"), *args],
                                    capture_output=True, env=self.env)
            return result.returncode, result.stdout.decode("utf-8")
        code, out = run()
        self.assertEqual(code, 1)
        for line in ("루트: 켜짐", "ok: 켜짐", "own: 저장소에 이미 있는 검사", "local: 꺼짐"):
            self.assertIn(line, out)
        self.assertIn("ok: 꺼짐", run("--off")[1])
        (root / ".githooks" / "pre-commit.py").unlink()
        self.assertIn("검사 파일이 없어", run("--check")[1])


if __name__ == "__main__":
    unittest.main()
