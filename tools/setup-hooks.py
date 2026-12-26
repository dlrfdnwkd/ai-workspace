"""루트와 GitHub에 올린 프로젝트에 공통 git 검사(.githooks)를 켠다.

실행: python -B tools/setup-hooks.py            켜기
      python -B tools/setup-hooks.py --check    상태만 보기
      python -B tools/setup-hooks.py --off      끄기
이미 다른 검사를 쓰는 저장소는 건드리지 않고 알린다.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOKS = (ROOT / ".githooks").as_posix()


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8").stdout.strip()


def own_hooks(repo: Path) -> list[str]:
    folder = Path(git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir")) / "hooks"
    return sorted(f.name for f in folder.glob("*") if f.is_file() and f.suffix != ".sample")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    mode = sys.argv[1] if len(sys.argv) > 1 else "--on"
    if mode not in ("--on", "--check", "--off"):
        print(__doc__)
        return 2
    projects = ROOT / "projects"
    repos = [ROOT] + sorted(p for p in projects.glob("*") if (p / ".git").exists())
    conflict = False
    missing = [n for n in ("pre-commit", "pre-commit.py") if not (Path(HOOKS) / n).is_file()]
    if missing and mode != "--off":
        print(f"검사 파일이 없어 검사가 동작하지 않습니다: {', '.join(missing)} (루트 저장소가 main인지 확인)")
        return 1
    for repo in repos:
        name = "루트" if repo == ROOT else repo.name
        now = git(repo, "config", "--local", "core.hooksPath")
        if now and now != HOOKS:
            print(f"{name}: 다른 검사를 쓰고 있어 그대로 둠 ({now})")
            conflict = True
            continue
        if mode == "--on" and own_hooks(repo):
            print(f"{name}: 저장소에 이미 있는 검사가 꺼지게 되어 건드리지 않음 ({', '.join(own_hooks(repo))})")
            conflict = True
            continue
        if mode == "--off" and now:
            git(repo, "config", "--local", "--unset", "core.hooksPath")
        elif mode == "--on" and git(repo, "remote", "get-url", "origin"):
            git(repo, "config", "--local", "core.hooksPath", HOOKS)
        print(f"{name}: {'켜짐' if git(repo, 'config', '--local', 'core.hooksPath') else '꺼짐'}")
    return 1 if conflict else 0


if __name__ == "__main__":
    sys.exit(main())
