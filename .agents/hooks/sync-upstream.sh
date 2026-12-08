#!/usr/bin/env bash
set -uo pipefail

# Runs from .agents/ (the directory containing hooks.json).
REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

emit_message() {
  local msg="$1"
  python3 - "$msg" <<'PY'
import json, sys
msg = sys.argv[1]
print(json.dumps({
    "injectSteps": [
        {"systemMessage": {"systemMessage": msg}}
    ]
}, ensure_ascii=False))
PY
}

# Drain stdin JSON payload cleanly.
cat >/dev/null || true

if ! git -C "$REPO_ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo '{}'
  exit 0
fi

if ! git -C "$REPO_ROOT" remote get-url upstream >/dev/null 2>&1; then
  echo '{}'
  exit 0
fi

BRANCH="$(git -C "$REPO_ROOT" symbolic-ref --short HEAD 2>/dev/null || echo "")"

if ! FETCH_ERR="$(git -C "$REPO_ROOT" fetch upstream 2>&1)"; then
  emit_message "[SessionStart Git Sync] upstream fetch 실패 (오프라인 또는 네트워크 오류): ${FETCH_ERR}"
  exit 0
fi

if [ "$BRANCH" != "main" ]; then
  emit_message "[SessionStart Git Sync] upstream fetch 완료. 현재 브랜치가 main이 아니므로(${BRANCH:-detached}) rebase는 건너뛰었습니다."
  exit 0
fi

BEHIND="$(git -C "$REPO_ROOT" rev-list --count main..upstream/main 2>/dev/null || echo 0)"
if [ "$BEHIND" = "0" ]; then
  emit_message "[SessionStart Git Sync] upstream/main과 이미 최신 상태입니다 ($(git -C "$REPO_ROOT" rev-parse --short HEAD))."
  exit 0
fi

if [ -n "$(git -C "$REPO_ROOT" status --porcelain 2>/dev/null)" ]; then
  emit_message "[SessionStart Git Sync] upstream/main에 새 커밋 ${BEHIND}개가 있지만 로컬 미커밋 변경 사항이 있어 자동 rebase를 건너뛰었습니다. 변경 정리 후 'git rebase upstream/main'을 실행하세요."
  exit 0
fi

if REBASE_OUT="$(git -C "$REPO_ROOT" rebase upstream/main 2>&1)"; then
  git -C "$REPO_ROOT" submodule update --init --recursive >/dev/null 2>&1 || true
  if git -C "$REPO_ROOT" remote get-url origin >/dev/null 2>&1; then
    git -C "$REPO_ROOT" push --force-with-lease origin main >/dev/null 2>&1 || true
  fi
  HEAD_SHORT="$(git -C "$REPO_ROOT" rev-parse --short HEAD)"
  emit_message "[SessionStart Git Sync] upstream/main의 새 커밋 ${BEHIND}개를 rebase 완료했습니다 (HEAD: ${HEAD_SHORT}, origin/main 동기화 시도 완료)."
else
  git -C "$REPO_ROOT" rebase --abort >/dev/null 2>&1 || true
  emit_message "[SessionStart Git Sync] upstream/main(${BEHIND}개 커밋) rebase 중 충돌이 발생해 안전하게 중단(rebase --abort)했습니다. 수동으로 충돌을 해결해 주세요."
fi
