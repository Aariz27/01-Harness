---
name: main
description: Check the recent merges into the Housus website's main branch, split them into pushed and not pushed to GitHub, and make sure every merged branch's worktree has been deleted; a worktree that is still there must have its task marked in progress with the reason. Use when Aariz types /main or says "check main", "check the merges", or "which merges are pushed".
---

# /main: check merges into main (Housus website)

Repo: `~/Documents/BUSINESS/Housus/Website` (branch `main`, remote `origin`). Task tool: `python3 ~/Documents/BUSINESS/Housus/dashboard/task.py` (full path). Ports and worktrees: `~/Documents/BUSINESS/Housus/server_to_worktree.md`.
All steps 1–3 are read-only. Nothing is deleted or pushed without Aariz's OK.

## 1. Gather the facts (run, don't guess)
```
cd ~/Documents/BUSINESS/Housus/Website
git fetch origin
git log --first-parent --oneline -n 30 main          # recent history of main
git log --oneline origin/main..main                  # commits on main NOT pushed to GitHub
git worktree list
git branch --merged main                             # local branches whose work is all inside main
```
- A commit on main is **pushed** if `git merge-base --is-ancestor <sha> origin/main` succeeds, otherwise **not pushed**.
- Commit messages usually name the task number (C-W-…, P-W-…). Use it to link a merge to a task.

## 2. Decide which branches are really merged
A branch from `git branch --merged main` (ignore `main`) counts as merged only if it has work of its own that reached main:
- Check `git log --oneline main --grep "Merge branch '<branch>'"`, or commits whose message names the branch's task.
- **Not merged, just new:** the branch tip is the same commit as a commit on main and the branch has no merge into main and no task commit (for example a worktree created from main and not yet worked on). List these separately as "new worktree, no commits yet".
- **Not finished:** the worktree has uncommitted changes (`git -C <worktree> status --short` is not empty). Treat it as work in progress, not merged.

## 3. Check each merged branch's worktree and task
For every really-merged branch:
- No worktree → fine.
- Worktree still exists → there must be a reason. Look up the task: `python3 …/task.py list | grep <task>`.
  - Task already in progress with a note that explains why the worktree stays → fine.
  - Otherwise → collect it for the question in step 4.

## 4. Report, then ask once
Report in this shape (plain sentences, short):
- **Merged and pushed:** commit · branch · task number.
- **Merged but not pushed:** commit · branch · task number.
- **Merged branches whose worktree still exists:** branch · folder · port · task status.
- **New worktrees with no commits yet / worktrees with uncommitted changes:** branch · folder.

Then, in ONE message, for each merged branch whose worktree still exists without a reason, ask Aariz: "Do you want me to delete the `<folder>` worktree for `<branch>`, or tell me why it stays and I'll mark <task> in progress with that reason?"

## 5. Act on the answers
- Reason given → `python3 …/task.py start --item <task> --note "Merged into main; worktree <folder> kept because <reason>"`.
- Delete approved → `git worktree remove <folder>` (refuses if there are uncommitted changes; never use `--force` without Aariz's OK), then `git branch -d <branch>`, then remove that row from `server_to_worktree.md`.
- Never push. Pushing main needs Aariz to say "push".
