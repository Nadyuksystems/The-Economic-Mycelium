# Agents

All agents working on Economic Mycelium should follow the project doctrine:

- [PROJECT_DOCTRINE.md](PROJECT_DOCTRINE.md)
- [docs/architecture/blended-research-synthesis-v0.md](docs/architecture/blended-research-synthesis-v0.md)

Role split:

- Codex builds.
- Claude audits.
- Antigravity researches and plans.
- GitHub governs.

Default behavior:

- Preserve the local-first macro stress terminal direction.
- Prefer boring working systems before complex infrastructure.
- Keep financial-advice boundaries hard.
- Treat source quality, uncertainty, and explainability as first-class product requirements.

## Handoff Protocol

Before starting work, read:

- `docs/dev-history/CURRENT_STATE.md`
- `docs/dev-history/WORKLOG.md`
- `PROJECT_DOCTRINE.md`
- this file

If `CURRENT_STATE.md` says `OPEN`, continue that work or explicitly update the state before starting a new task.

If `CURRENT_STATE.md` says `BLOCKED`, do not pretend the block is gone. Resolve the named blocker, ask for the missing decision, or update the file with new evidence.

If `CURRENT_STATE.md` says `COMPLETE`, the agent can begin the next requested task.

At the end of a work session:

- Add a concise entry to `WORKLOG.md`.
- Update `CURRENT_STATE.md`.
- Mark unfinished work as `OPEN` or `BLOCKED`.
- Mark finished work as `COMPLETE`.
- Include verification results, especially tests or browser checks.
