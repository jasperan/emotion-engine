# Configuration

Settings are read from the environment or from a `.env` file in the folder you run in. `cp env.example .env` starts from the defaults, with a comment on every setting; `emotionsim doctor` shows what was found and what will be used.

## Main settings

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_BACKEND` | `auto` | `auto` takes vLLM, then Ollama, then the offline stub. Or name one: `vllm`, `ollama`, `openai`, `stub` |
| `VLLM_BASE_URL` | `http://localhost:8010` | vLLM server address |
| `VLLM_DEFAULT_MODEL` | `Qwen/Qwen3.5-4B` | Model loaded in vLLM |
| `OLLAMA_BASE_URL` | `http://localhost:11434/v1` | Ollama server address |
| `OLLAMA_DEFAULT_MODEL` | `qwen3.5:4b` | Model for Ollama inference |
| `OLLAMA_NUM_CTX` | `8192` | Context window per request |
| `OLLAMA_KEEP_ALIVE` | `30m` | How long a model stays loaded between steps |
| `OLLAMA_FALLBACK_MODEL` | `qwen3.5:4b` | Fallback Ollama model after primary failure |
| `DOCKER_LLM_BACKEND` | `ollama` | Docker-only LLM backend override |
| `DOCKER_VLLM_BASE_URL` | `http://host.docker.internal:8010` | Docker-only vLLM server address |
| `DOCKER_VLLM_DEFAULT_MODEL` | `Qwen/Qwen3.5-4B` | Docker-only vLLM model |
| `DOCKER_OLLAMA_BASE_URL` | `http://host.docker.internal:11434/v1` | Docker-only Ollama address |
| `DOCKER_OLLAMA_DEFAULT_MODEL` | `qwen3.5:4b` | Docker-only Ollama primary model |
| `DATABASE_BACKEND` | `auto` | `auto` uses Oracle when it answers, otherwise a SQLite file. `oracle_forced` fails without Oracle |
| `SQLITE_DB_PATH` | `emotionsim_runtime.db` | That file |
| `ORACLE_DB_HOST` | `localhost` | Oracle DB host |
| `ORACLE_DB_PORT` | `1522` | Oracle DB port |
| `ORACLE_DB_USER` | `emotionsim` | DB username (dev default) |
| `ORACLE_DB_PASSWORD` | `emotionsim` | DB password (dev default; override outside local-only installs) |
| `ORACLE_PASSWORD` | `oracle` | Docker Oracle admin password (dev default; override outside local-only installs) |
| `COMPOSE_BIND_ADDR` | `127.0.0.1` | Docker Compose bind IP for the installer (`0.0.0.0` exposes services on all interfaces) |
| `RUN_LOG_DIR` | empty | Where run logs go, one folder per run. Empty: `$XDG_STATE_HOME/emotionsim/logs` or `~/.local/state/emotionsim/logs` on Linux, the usual application folders on macOS and Windows |
| `DEFAULT_MAX_STEPS` | `10` | Default simulation length |
| `SCENE_MODE` | `true` | Run separate places in parallel (vLLM only) |
| `DATALAKE_ENABLED` | `true` | Cross-run analytics tables, Oracle only |
| `CORS_ORIGINS` | `localhost:3000,5173` | Allowed CORS origins |
| `ALLOWED_HOSTS` | empty | Host names the server answers to, without ports. Empty means any; set it when other machines can reach the server |

## Muse-Glimmer

[Muse-Glimmer 1.5 30B](https://huggingface.co/oracomputing/Muse-Glimmer-1.5-30B-Ora-1.9bpw-OR) is an optional local reasoning model, not a default. It needs its own server, ExLlamaV3 through TabbyAPI with about 8.7 GB of free GPU memory; it does not run in Ollama. Add `--served-model-name muse-glimmer --port 8020 --disable-auth true --max-seq-len 32768` to the model page's TabbyAPI start command, and keep it on `127.0.0.1`, because it has no login. With that server listening on port 8020, choose it through the vLLM backend, in `.env` or the environment:

```bash
LLM_BACKEND=vllm
VLLM_BASE_URL=http://127.0.0.1:8020
VLLM_DEFAULT_MODEL=muse-glimmer
OLLAMA_AUTO_FALLBACK=false   # a failed call is an error, not an answer from another model
AGENT_TICK_TIMEOUT=600       # a person's turn can take several calls
```

When the model name contains `muse-glimmer`, requests ask for at least 4096 `max_tokens` (its thinking counts against them) with `reasoning_effort` `low`, send no temperature and wait up to 600 seconds. A reply with no answer is an error.

The server ignores the seed, so two runs with the same seed can differ. The model is text only and has no embeddings. In the terminal interface, pass `--no-vllm` so that it does not start a vLLM server of its own.

## Opt-in behaviour

Off by default, so that a seeded run on the offline stub stays byte for byte the same between versions.

| Variable | What it adds |
|---|---|
| `GROUNDED_AGENTS_ENABLED` | People know only what they can perceive, can help and lead each other, and the seed reaches the model. `whatif` always uses it; `run --grounded` turns it on for one run |
| `GRAPH_MEMORY_ENABLED` | Memories are recalled by relevance instead of recency |
| `EMOTION_DIMENSIONS_ENABLED` | Continuous valence and arousal per person |
| `RUMOR_DISTORTION_ENABLED` | Retold stories lose detail with every hop |
| `THEORY_OF_MIND_ENABLED` | People infer what others want from what they do |
| `DYNAMIC_SPAWNING_ENABLED` | Evacuees arrive during the run, exhausted people leave |
| `LLM_CACHE_ENABLED` | Near-identical prompts reuse an earlier answer |

## Docker

`install.sh` or `docker compose up -d` starts Oracle AI Database 26ai Free, the API on port 8000 and the dashboard on port 3000. The backend container reaches a model server on the host through its own settings:

```bash
# Ollama on another port
DOCKER_OLLAMA_BASE_URL=http://host.docker.internal:11436/v1 DOCKER_OLLAMA_DEFAULT_MODEL=qwen3.5:4b docker compose up -d

# vLLM on the host
DOCKER_LLM_BACKEND=vllm DOCKER_VLLM_BASE_URL=http://host.docker.internal:8010 docker compose up -d
```

`COMPOSE_BIND_ADDR=0.0.0.0` exposes the services beyond this machine. Change the database passwords first.
