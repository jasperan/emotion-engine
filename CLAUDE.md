# CLAUDE.md

EmotionSim: multi-agent disaster-simulation engine (FastAPI + SQLAlchemy backend in `emotionsim/`, Go TUI in `tui/`, SvelteKit dashboard in `frontend/`, Next.js explorer in `interactive/`).

- Tests: `.venv/bin/python -m pytest tests/` from the repo root (offline: in-memory SQLite, stubbed LLMs); `cd frontend && npm run check`; `cd tui && go test ./...`.
- Seeded runs must stay byte-identical by default: ship new behaviour behind an opt-in `*_ENABLED` setting that defaults to off.
- No migration tool: `create_all` only creates missing tables, so a new column on an existing table needs manual DDL for existing Oracle DBs (e.g. `ALTER TABLE runs ADD tenant_id VARCHAR2(36)`).
