<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/banner-dark.svg">
  <img src="docs/images/banner-light.svg" alt="AI Workspace. AI 도구를 바꿔도 파일만 읽고 이어서. Codex · Claude Code · Gemini CLI" width="100%">
</picture>

# AI Workspace

여러 AI 코딩 도구(Codex, Claude Code, Gemini CLI)로 개인 프로젝트들을 진행하는 작업 공간의 **구조와 규칙**이다.
도구를 바꾸거나 세션이 끊겨도 **파일만 읽고 이어서 작업할 수 있게** 만드는 것이 목표다.

## 핵심 아이디어

1. **지침은 한 곳에만** — `AGENTS.md`가 원본이다. `CLAUDE.md`, `GEMINI.md`는 `@AGENTS.md` 한 줄로 불러오기만 한다.
   Codex는 `AGENTS.md`를 직접 읽는다. 어떤 도구로 열어도 같은 규칙이 적용된다.
2. **조정 에이전트 + 프로젝트 에이전트** — 루트에서 연 세션은 프로젝트를 만들고, 일을 나눠 주고, 결과를 확인한다.
   실제 작업은 각 `projects/<이름>/` 폴더에서 연 세션이 한다.
3. **상태는 대화가 아니라 파일에** — 프로젝트마다 `STATUS.md`(단계, 결정된 것, 사용자에게 물어볼 것, 다음 할 일)를 둔다.
   AI가 일을 마칠 때마다 갱신하고, 다음 세션·다른 도구는 이 파일부터 읽는다. 큰 결정은 `docs/decisions/`에 결정 기록으로 남긴다.
4. **공개/비공개 분리** — 구조와 규칙만 공개하고, 개인 정보·프로젝트 목록·메모는 git에서 제외한 `private/`, `docs/notes/`에 둔다.
   각 프로젝트는 `projects/` 아래에서 **자체 git 저장소**로 관리하고 공개 범위도 따로 정한다.
5. **안전 규칙** — AI는 비밀번호·API 키를 입력하지 않고, 실제 돈이 오가는 작업을 하지 않으며, 비용이 생길 변경은 사람이 확인한다.
6. **만든 사람과 검토하는 사람을 나눈다** — 변경은 이슈 → 브랜치 → PR로 올리고, 구현에 참여하지 않은 새 에이전트가 먼저 리뷰한다.
   합치는 것은 사람이 정한다. 알려진 형식의 비밀값·개인정보가 든 커밋은 git 검사가 막는다.

## 구조

```
.
├─ AGENTS.md          공통 지침 (원본)
├─ CLAUDE.md          → @AGENTS.md
├─ GEMINI.md          → @AGENTS.md
├─ .agents/skills/    도구 공통 작업 절차 (PR 리뷰 등)
├─ .claude/           Claude 권한 설정, 서브 에이전트(reviewer)
├─ .githooks/         커밋 전 검사 (tools/setup-hooks.py로 켬)
├─ docs/specs/        공통 설계 문서
├─ tools/             공통 스크립트
├─ private/           (git 제외) 사용자 정보, 프로젝트 목록, 이어받기 문서
├─ docs/notes/        (git 제외) 개인 메모
├─ projects/          (git 제외) 프로젝트별 독립 저장소
│   └─ <이름>/
│       ├─ AGENTS.md  프로젝트 지침
│       ├─ CLAUDE.md / GEMINI.md
│       ├─ STATUS.md  진행 상황
│       └─ docs/decisions/
├─ scratch/           (git 제외) 일회성 실험
└─ archive/           (git 제외) 끝난 프로젝트
```

## 새 프로젝트 만들기

루트에서 연 AI에게 "○○ 프로젝트 만들어줘"라고 하면 조정 에이전트가 `AGENTS.md`의 절차대로
폴더, 지침, `STATUS.md`, git 저장소를 만들고 첫 작업을 정리한다. 이후 그 폴더에서 AI를 열어 작업한다.
