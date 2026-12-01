# Agent Rules Suite

Reusable Markdown templates and operating docs for AI-assisted projects.

This repo is for project context that humans and coding agents can both use: source maps, handoffs, working rules, rulings, runbooks, and lightweight coordination docs that make a repo easier to enter and continue.

## What you will find

| Area | Contents |
| --- | --- |
| Project orientation | Templates that tell an agent what a repo does, where the important files live, how to run it, and what risks to watch. |
| Continuity | Handoff docs for active work, interrupted tasks, known blind spots, and next steps. |
| Agent behavior | Shared operating rules for coding agents, including how to edit, ask questions, manage state, and avoid unnecessary churn. |
| Human rulings | Append-only decisions that prevent agents from re-asking settled questions. |
| Local coordination | Port and service notes for avoiding development-environment conflicts. |

## Current docs

| File | Description |
| --- | --- |
| [AGENTS.md](./AGENTS.md) | **Policy:** Repo-level rules for coding agents working here. | 
| [HITL.md](./HITL.md) | **Oversight:** Human-in-the-loop governance, rulings, and escalation boundaries. |
| [PORTMASTER.md](./PORTMASTER.md) | **Orchestration:** Port assignment and local service/routing coordination notes. |
| [HANDOFF.md](./HANDOFF.md) | **Context & Continuity:** Active task state and continuity notes for the repository. |
| [SUMMARY.md](./SUMMARY.md) | **Resource Management:** Source map for the repository. |

## Skills

Agent Skills that ship with their own scripts live in [`skills/`](./skills). Copy a skill folder into your agent's skills directory to use it.

| Skill | Description |
| --- | --- |
| [dmg-background](./skills/dmg-background) | Design, build and **verify** a styled macOS DMG install window. Includes a background generator, a label-contrast checker, a window-capture verifier, and a fix for electron-builder versions that silently build a plain window. Measured on macOS 26 only; see its [compatibility record](./skills/dmg-background/references/compatibility.md). |

## License

[MIT](./LICENSE)

---
**Supplemental Markdown templates may be added here over time.**
