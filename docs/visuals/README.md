# Dashboard captures

`desktop.jpg` (1440 × 1080) and `mobile.jpg` (390 × 1080) show the run page of the web dashboard: the places of the scene with everybody on them, the step slider with hazard, stress and health, and what each person did in the step on show.

Both are unedited Chromium captures of the production build, showing one finished run of the built-in Rising Flood scenario: 12 steps, seed 7.

The run used the offline mode, `LLM_BACKEND=stub`. No language model was involved, so everybody gives the same canned reply and nobody changes place; the page says so under the title. The captures show the interface, not how people behave in a run with a model.

To take them again, start the backend and the dashboard, start that run from the scenario page and capture it once it has finished:

```bash
LLM_BACKEND=stub DATABASE_BACKEND=auto SQLITE_DB_PATH=/tmp/captures.db \
  python -m uvicorn emotionsim.main:app --port 8000
cd frontend && npm run dev:frontend
```
