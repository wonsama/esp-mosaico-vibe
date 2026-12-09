#!/usr/bin/env bash
set -uo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
INPUT="$(cat || true)"

python3 - "$REPO_ROOT" "$INPUT" <<'PY'
import json
import os
import re
import subprocess
import sys

repo_root = sys.argv[1]
raw_input = sys.argv[2].strip()
payload = {}
if raw_input:
    try:
        payload = json.loads(raw_input)
    except ValueError:
        payload = {}

# Only guard normal idle completions, and never loop more than once per turn.
term_reason = payload.get("terminationReason") or payload.get("termination_reason")
if term_reason != "NO_TOOL_CALL":
    print("{}")
    sys.exit(0)
if payload.get("fullyIdle") is False or payload.get("fully_idle") is False:
    print("{}")
    sys.exit(0)
exec_num = payload.get("executionNum", payload.get("execution_num", 0)) or 0
if payload.get("continuationActive") or payload.get("continuation_active") or int(exec_num) > 0:
    print("{}")
    sys.exit(0)

def todo_has_active_content(root: str) -> bool:
    todo_path = os.path.join(root, "docs", "kr", "todo.md")
    if not os.path.isfile(todo_path):
        return False
    try:
        with open(todo_path, "r", encoding="utf-8") as fh:
            content = fh.read()
    except OSError:
        return False
    cleaned = re.sub(r"<!--.*?-->", "", content, flags=re.S)
    lines = [
        line.strip()
        for line in cleaned.splitlines()
        if line.strip() and line.strip().lower() != "# todo"
    ]
    return bool(lines)

# Skip Stop-hook enforcement while the todo skill workflow is in progress
# (the todo skill commits and pushes at Step 4 upon completion).
todo_marker = os.path.join(repo_root, ".mosaico-state", "todo-active")
todo_active = todo_has_active_content(repo_root)
if os.path.exists(todo_marker) and todo_active:
    print("{}")
    sys.exit(0)

def git(*args: str) -> tuple[int, str]:
    proc = subprocess.run(
        ["git", "-C", repo_root, *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        check=False,
    )
    return proc.returncode, proc.stdout.rstrip("\r\n")

code, branch = git("symbolic-ref", "--short", "HEAD")
if code != 0 or branch != "main":
    print("{}")
    sys.exit(0)

code, status = git("status", "--porcelain")
if code == 0 and status:
    # Ignore an unexecuted user draft in docs/kr/todo.md when it is the only dirty file.
    dirty_lines = [line for line in status.splitlines() if line.strip()]
    if todo_active:
        dirty_lines = [
            line for line in dirty_lines
            if line[3:].strip().strip('"') != "docs/kr/todo.md"
        ]
    if dirty_lines:
        print(json.dumps({
            "decision": "continue",
            "reason": (
                "루트 워크스페이스(main)에 커밋되지 않은 변경 사항이 남아 있습니다. "
                "작업 내역을 반영한 커밋 메시지를 작성해 main에 커밋하고 origin/main에 푸시한 뒤 응답을 마무리하세요."
            ),
        }, ensure_ascii=False))
        sys.exit(0)

# Also check if local main has unpushed commits ahead of origin/main.
code, ahead = git("rev-list", "--count", "origin/main..main")
if code == 0 and ahead.isdigit() and int(ahead) > 0:
    print(json.dumps({
        "decision": "continue",
        "reason": (
            f"로컬 main에 origin/main으로 푸시되지 않은 커밋이 {ahead}개 있습니다. "
            "git push origin main으로 푸시한 뒤 응답을 마무리하세요."
        ),
    }, ensure_ascii=False))
    sys.exit(0)

print("{}")
PY
