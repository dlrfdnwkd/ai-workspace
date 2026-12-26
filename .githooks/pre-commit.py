"""커밋에 비밀값이나 개인정보로 보이는 것이 들어가면 막는다. 찾은 값은 출력하지 않는다."""
import os
import re
import subprocess
import sys

ALLOW = "ALLOW_SENSITIVE_COMMIT"
FILES = re.compile(r"(^|/)(\.env(\.(?!example$|.*\.example$)[^/]*)?|[^/]*\.(pem|key|p12|pfx)|id_(rsa|ed25519))$", re.I)
SKIP = re.compile(r"(^|/)(package-lock\.json|uv\.lock|yarn\.lock|pnpm-lock\.yaml)$")
# re.A: 한글 조사가 바로 붙어도("...com으로") 찾게 한다
SECRETS = {
    "개인키": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "API 키나 토큰": re.compile(
        r"sk-(?:ant|proj)-[\w-]{16}|\bsk_live_\w{16}|\bxox[abprs]-[\w-]{10}|\bgsk_\w{20}|\bAIza[\w-]{30}"
        r"|GOCSPX-[\w-]{10}|\bgh[pousr]_\w{20}|\bgithub_pat_\w{20}|\bAKIA[A-Z0-9]{16}|\b\d{8,10}:AA[\w-]{30}", re.A),
}
PERSONAL = {
    "휴대전화 번호": re.compile(
        r"(?<!\d)(?<!\d\.)(?:\+82[ .-]?1|01)[016789][ .-]?(?!0000[ .-]?0000|1234[ .-]?5678)\d{3,4}[ .-]?\d{4}(?!\.?\d)"),
    # 앞을 끊고 길이를 제한해 긴 한 줄에서도 느려지지 않게 한다
    "이메일": re.compile(
        r"(?<![\w.+-])(?!git@)[\w.+-]{1,64}@(?![23]x\.)"
        r"(?!(?:[\w-]{1,63}\.){0,5}(?:example\.(?:com|org|net|test)|github\.com|anthropic\.com)\b)"
        r"[\w-]{1,63}(?:\.[\w-]{1,63}){0,5}\.(?!test\b|invalid\b|local\b)[A-Za-z]{2,24}\b", re.A),
}


def git(*args: str) -> bytes:
    return subprocess.run(["git", "-c", "core.quotepath=false", *args], check=True, capture_output=True).stdout


def find(text: str, rules: dict) -> set[str]:
    return {kind for kind, rx in rules.items() if rx.search(text)}


def added_lines(name: str) -> str:
    """이번 커밋에서 이 파일에 더해진 줄. 줄은 git과 같이 \\n으로만 나눈다."""
    diff = git("diff", "--cached", "-U0", "--no-color", "--no-ext-diff", "--no-textconv",
               "--no-renames", "--", f":(literal,top){name}")
    lines = diff.decode("utf-8", "replace").split("\n")
    start = next((i for i, line in enumerate(lines) if line.startswith("@@")), len(lines))
    return "\n".join(line[1:] for line in lines[start:] if line.startswith("+"))


def check_file(name: str, binary: bool) -> set[str]:
    if not binary:
        return find(added_lines(name), SECRETS | PERSONAL)
    data = git("show", f":{name}")
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):  # PowerShell의 >로 만든 UTF-16 파일
        return find(data.decode("utf-16", "replace"), SECRETS | PERSONAL)
    # 그림 같은 파일은 우연히 전화번호처럼 보일 수 있어 비밀값만 찾는다
    return find(data.replace(b"\0", b"").decode("utf-8", "replace"), SECRETS)


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    if os.environ.get(ALLOW) == "1":
        return 0
    hits = []
    stat = git("diff", "--cached", "--numstat", "--no-renames", "--diff-filter=d", "-z").decode("utf-8", "replace")
    for row in filter(None, stat.split("\0")):
        added, _, name = row.split("\t", 2)
        if FILES.search(name):
            hits.append(f"{name}: 커밋하면 안 되는 파일")
        elif not SKIP.search(name):
            hits += [f"{name}: {kind}" for kind in check_file(name, added == "-")]
    if not hits:
        return 0
    print("커밋을 멈췄습니다. 비밀값이나 개인정보로 보이는 내용이 있습니다 (값은 표시하지 않음).", file=sys.stderr)
    print("\n".join(f"  - {h}" for h in sorted(hits)), file=sys.stderr)
    print(f"내용을 지우고 다시 커밋하세요. 잘못 찾은 것이면 사용자가 확인한 뒤에만 {ALLOW}=1을 그 커밋 한 번에만 붙입니다.",
          file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
