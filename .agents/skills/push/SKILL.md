---
name: push
description: >-
  Inspects uncommitted changes and unpushed commits in the workspace, checks
  that no secrets or build artifacts are staged, generates a concise
  Conventional Commit message summarizing the changes, commits them, and pushes
  to origin. Use when the user asks to commit and push pending changes (e.g.
  "/push", "push", "커밋하고 푸시해줘", "변경사항 푸시").
---

# Push Workflow (Commit & Push Pending Changes)

Stage verified uncommitted changes in the root repository, generate a concise
Conventional Commit message from the diff, commit to the active branch, and
push to `origin`.

## Step 1: Inspect branch and pending changes

Run read-only Git checks from the repository root:

1. Check the active branch (`git branch --show-current`).
2. Check working tree status (`git status --short`) and diff summary
   (`git diff --stat`, `git diff --cached --stat`).
3. Check whether local commits are already ahead of the remote tracking branch
   (`git rev-list --count origin/<branch>..HEAD`).

Handle empty states cleanly:
- If there are **no uncommitted changes and no unpushed commits**, report that
  the workspace is already clean and synced with `origin/<branch>`, and stop.
- If there are **no uncommitted changes, only unpushed local commits**, skip
  Step 2–3, list the commits to be pushed, and run Step 4 (`git push`).

## Step 2: Review diff and safety checks

Before staging anything:

1. Inspect modified and untracked files (`git diff` and new file contents) so
   the commit message accurately summarizes the real changes.
2. Verify no sensitive or generated files are included:
   - No `.env`, API keys, credentials, or private tokens.
   - No build outputs (`build/`, `sdkconfig`, `managed_components/`,
     `.codex-runs/`, temporary logs).
   - Respect `.git/info/exclude` (nested repositories under `/projects/` stay
     independent from the root repository commit unless the user explicitly asks
     to push a specific `projects/<app>` repo).
3. If suspicious or unintended files are present, exclude them or stop and ask
   the user before committing.

## Step 3: Stage and commit with a summarized message

1. Stage the verified changes (e.g., `git add -A` or explicit paths if some
   files must stay unstaged).
2. Generate a concise, descriptive **Conventional Commit** message (`feat:`,
   `fix:`, `docs:`, `refactor:`, `chore:`, etc.) that summarizes what changed
   and why. When multiple distinct changes are included, add a brief bulleted
   commit body.
3. Commit to the current branch (`git commit -m "..."`).

## Step 4: Push to `origin`

1. Push the current branch to `origin`:
   ```sh
   git push origin <branch>
   ```
   - Never run `git push --force`.
   - Use `--force-with-lease` only immediately after an explicit rebase.
2. If the push is rejected (e.g., remote diverged or auth/network failure),
   report the exact error and stop without running destructive resets.

## Step 5: Final report

Report concisely to the user:
- Committed files summary (or pushed existing commits)
- Commit hash and commit message
- Push status (`<branch> -> origin/<branch>`)
