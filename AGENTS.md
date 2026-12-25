# Learnerly Backend agent instructions

Use the centralized submodules: skills at `.agents/skills`, agents at `.codex/agents`,
and shared context at `.learnerly/context`.

Every product request must identify a registered Project ID in
`.learnerly/context/projects/registry.md`. Framework improvements use a separate Framework
Change ID.

- Architecture changes: `software-architect`
- PostgreSQL changes: `postgresql`
- Python/FastAPI changes: `python-fastapi`
- Combine architecture and technology skills when both apply.

Before completing work, report the skills used and any unavailable checks. Preserve
the shared FastAPI backend and existing repository conventions.
