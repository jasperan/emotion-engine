# Changelog

## Unreleased

### Added

- Muse-Glimmer 1.5 30B as an optional local model on the vLLM backend, with a preset in `env.example`. It needs its own server; the defaults are unchanged.

## 0.2.0 (2026-12-28)

### Added

- `emotionsim demo` plays a recorded run in the terminal. It needs no model, database or network.
- `emotionsim whatif` runs a scenario as written and with one person removed or one trait changed, for several seeds, and compares what happened to the people who are in both runs. Both runs of a pair share one disaster, and the difference comes with a 95% interval.
- `emotionsim replay` shows a stored run again, or writes it as one self-contained HTML page or a JSON recording.
- Grounded people, opt-in with `run --grounded` or `GROUNDED_AGENTS_ENABLED`: prompts hold only what a person could perceive, people can help and lead each other, and the run's seed also seeds the model.
- Every `whatif` experiment keeps its own folder with all recordings and a `result.json`.
- `whatif --scenario` takes a built-in, a saved scenario or an exported JSON file.
- The API takes `grounded` per run and returns it with the backend and model of the run. `GET /api/runs/{id}/scenario` returns the scenario as it was when the run started.
- Web dashboard: a run page with a map of the places, a step slider and what each person did; editing and copying scenarios.
- Test workflow on GitHub Actions, including a plain install that runs the README's first commands.

### Changed

- `run`, `auto` and `monitor` show each step as it finishes: where people are, what they said, whom they helped. `--simple` still streams the raw model output.
- `eval` checks that repeated runs are identical and no longer prints a cooperation score. The score was always 0.5, because nothing a person can do ever created a task to cooperate on.
- The terminal interface is redrawn: it fits 80x24, and its panels show only what a run contains.
- Every built-in scenario has one name in the command line, the dashboard and the API. Databases with the old names are updated.
- The dashboard and the terminal interface suggest 8 steps instead of 100 and show how many model calls a run needs.
- Run logs go to the user's state directory, one folder per run (`RUN_LOG_DIR`).
- The SSH view of the terminal interface listens on this machine only, unless `--ssh-host` says otherwise.
- Errors exit with a non-zero status and one line instead of a traceback.
- Starting a run twice, or controlling one in the wrong state, is an HTTP 409. Two starts used to mix two runs into one record.
- WebSocket connections from other web sites are refused, and `ALLOWED_HOSTS` limits the names the server answers to.
- A scenario name that fits several scenarios is an error that lists them.
- The scenario form asks for the kind of disaster and where danger starts. Scenes without a kind were played as a flood.
- A server restart resumes only runs that were running, not paused ones or ones nobody started.

### Fixed

- A plain `pip install` failed on the first command: `greenlet` and `aiosqlite` were missing.
- A role that asked for a model that is not installed got an arbitrary one of the same family instead of the configured default.
- The same seed could give another run in another process or on a busy server.
- Dead people counted as fully healthy in the average.
- Places the environment made up joined the map.
- Plans a model wrapped in a Markdown fence were thrown away.
- An installed `run` wrote its logs into `site-packages`, deleted the logs of the run before it, and stopped when it could not write.
- Stopping a run while it was saving could answer with an error or leave the SQLite database locked.
- Runs started from the dashboard, the terminal interface or the API did not tell the environment the scenario's description, so the same seed gave another run than on the command line.
- Editing a scenario changed how earlier runs were shown.
- After a restart, a resumed run lost its kind of disaster.
- Ollama cut long prompts silently, because the context size was never sent.
- An out-of-memory error killed every Ollama runner on the machine, including other programs' models.
- Without a model, `run` still named one and looked like a real run.
- The web dashboard never received live events through its development proxy or in Docker.

## 0.1.0 (2026-04-24)

First release on PyPI.
