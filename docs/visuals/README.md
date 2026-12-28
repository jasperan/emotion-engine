# Dashboard captures

`desktop.jpg` (1440 × 1080) and `mobile.jpg` (390 × 1080) show the run page of the web dashboard: the places of the scene with everybody on them, the step slider with hazard, stress and health, and what each person did in the step on show.

Both are unedited Chromium captures of one finished run: Rising Flood with its eight different people, 8 steps, seed 1, grounded mode, played by Qwen3.5 4B (3-bit) through Ollama.

To take them again, start the backend and the dashboard, start that run from the scenario page and capture it once it has finished:

```bash
SQLITE_DB_PATH=/tmp/captures.db python -m uvicorn emotionsim.main:app --port 8000
cd frontend && npm run dev:frontend
```
