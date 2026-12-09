---
name: todo
description: >-
  Reads task instructions from docs/kr/todo.md, reviews them to propose
  improvements, additions, and risks for user feedback before executing, then
  runs and verifies the approved work, resets docs/kr/todo.md upon success, and
  automatically commits and pushes a summarized change to main. Use when the
  user asks to run the todo skill, execute docs/kr/todo.md, or process queued
  tasks written in todo.md (e.g. "todo", "todo 실행", "todo.md 진행해줘").
---

# Todo Workflow (`docs/kr/todo.md`)

Execute task specifications written in `docs/kr/todo.md` through a mandatory
review-and-feedback gate, verified implementation, post-completion reset of
`docs/kr/todo.md`, and automatic commit/push to `main`.

## Target file

- Path: `docs/kr/todo.md` (relative to the repository root).

## Step 1: Check file existence and content

Read `docs/kr/todo.md` first.

Treat the document as **missing or empty** if:
- `docs/kr/todo.md` does not exist, OR
- Its content contains only whitespace, a bare `# TODO` heading, and/or HTML
  comments (`<!-- ... -->`) with no actionable task instructions.

If missing or empty:
1. **Stop immediately.** Do not make code changes, do not modify `todo.md`, and
   do not commit or push.
2. Output a clear guidance message in Korean telling the user:
   - If the file is missing: `docs/kr/todo.md` 파일이 존재하지 않으니 파일을
     생성하고 수행할 작업 지시 내역을 작성해 달라고 안내합니다.
   - If the file is empty: `docs/kr/todo.md` 파일이 비어 있으니 수행할 작업
     지시 내역을 입력해 달라고 안내합니다.
   - Include a clickable `file://` link to `docs/kr/todo.md` and a brief
     template example (목표, 요구사항, 대상 경로, 완료 조건).

## Step 2: Analyze & review before executing (Mandatory Gate)

Once Step 1 confirms `docs/kr/todo.md` has actionable content, mark the workflow
as active by creating the gitignored marker file
`.mosaico-state/todo-active` (`mkdir -p .mosaico-state && touch .mosaico-state/todo-active`).
While `.mosaico-state/todo-active` exists and `docs/kr/todo.md` is non-empty,
the workspace `Stop` hook (`.agents/hooks/check-uncommitted.sh`) skips
intermediate commit/push enforcement so review and multi-turn execution are not
interrupted before Step 4.

**Do NOT start implementation immediately.** Unless the user explicitly
instructs in the current turn to bypass review and run immediately, always
complete this review gate first:

1. Inspect `docs/kr/todo.md` thoroughly along with any referenced repository
   files, source code, or docs (read-only exploration).
2. Present a concise, structured review to the user covering:
   - **작업 요약**: `docs/kr/todo.md`에 명시된 목표, 범위, 대상 파일/프로젝트.
   - **검토 및 개선·추가 제안**: 누락된 요구사항, 모호한 결정 사항, 기술적
     제약/리스크(예: 메모리·하드웨어 제약, 저장소 경계, 회귀 위험), 더 나은
     구조나 UX 개선안.
   - **실행 및 검증 계획**: 확정 후 수행할 작업 순서와 검증 기준(빌드, 테스트,
     시뮬레이터/실기 확인, 문서 링크 점검 등).
   - **피드백 요청**: 제안 항목에 대한 선택/보완 의견과 작업 진행 승인 요청.
3. **Wait for the user's feedback and explicit go-ahead** before making any
   edits, running builds, or touching devices.

## Step 3: Execute and verify

After receiving the user's feedback and approval:

1. Incorporate all user decisions and adjustments into the execution plan.
2. Carry out the requested work according to repository rules in `AGENTS.md`
   (and project-specific guidelines where applicable).
3. Verify the completed work with concrete evidence appropriate to the task
   (tests, builds, simulator or live-device checks, link validation, etc.).

### Guard against incomplete or failed runs

If the task fails, encounters an unresolved blocker, or is only partially
completed:
- **Do NOT reset `docs/kr/todo.md`.** Preserve the task instructions so work can
  resume safely. (Keep `.mosaico-state/todo-active` while work is paused; remove
  it with `rm -f .mosaico-state/todo-active` only if the user explicitly cancels
  the todo run.)
- **Do NOT commit or push** broken or half-finished changes.
- Report the exact failure/blocker and ask the user how to proceed.

## Step 4: Reset `docs/kr/todo.md` and auto-commit/push to `main`

Only after the requested work has completed and passed verification:

1. **Reset `docs/kr/todo.md`** by replacing its contents with the clean
   initialized template:
   ```markdown
   # TODO

   <!-- 수행할 작업 지시 내역을 아래에 작성하세요. -->
   ```
   *(Keep the file present rather than deleting it so existing documentation
   links to `docs/kr/todo.md` remain valid.)*
2. **Clear active marker**:
   - Remove `.mosaico-state/todo-active` (`rm -f .mosaico-state/todo-active`) so
     normal `Stop` hook protection resumes.
3. **Verify branch and working tree**:
   - Confirm the current branch is `main` (`git branch --show-current`). If not
     on `main`, stop and ask the user before switching branches or pushing.
   - Inspect `git status --short` and `git diff --stat`.
   - Ensure no secrets, credentials, temporary build outputs, or unintended
     files are staged. Respect `.git/info/exclude` (e.g., nested repos under
     `projects/` remain independent; mention any separate `projects/` commits if
     applicable, while committing root-repository changes including the reset
     `docs/kr/todo.md` on `main`).
4. **Commit and push automatically**:
   - Stage the completed root-repository changes and the initialized
     `docs/kr/todo.md`.
   - Write a clear Conventional Commit message (`feat:`, `fix:`, `docs:`,
     `refactor:`, `chore:`, etc.) whose subject and optional concise body
     summarize the completed work from `todo.md`.
   - Commit to `main` and push to `origin/main` (`git push origin main`).
5. **Final report**:
   - Summarize the completed work and verification results.
   - Confirm `docs/kr/todo.md` has been reset.
   - Report the commit hash and push status (`main -> origin/main`).
