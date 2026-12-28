# Terminal interface

`tui/` is a Go program for starting, watching and replaying runs. It talks to the same server as the web dashboard and starts one when none is running.

```bash
cd tui
make build                      # needs Go 1.26 or newer
./emotionsim-tui                # starts a backend if port 8000 has none
./emotionsim-tui --no-backend --server http://localhost:8000
./emotionsim-tui --ssh-port 2222 --no-backend    # also a read-only view over SSH
```

The SSH view listens on this machine only. `--ssh-host 0.0.0.0` opens it to others: there is no password, and a visitor can follow and replay every run, thoughts included, but not start, pause or stop one.

If port 8000 belongs to something else, the backend gets a free port between 8001 and 8020. vLLM is started only when the run would use it; `--no-vllm` never starts it.

It works from 80x24. Below 110 columns the left side is a list of people instead of panes.

## Start a run

Pick a scenario, then set steps (8 by default), seed and mode. Grounded mode is on by default: people know only what they can perceive and can help each other. The form shows about how many model calls the run will need.

## Dashboard

![Dashboard: four people on the left, the feed and the world on the right](images/tui-dashboard.png)

`Tab` goes through seven panels: Feed, Map, Relationships, Negotiations, Social, Network and Telemetry. Relationships and Negotiations are counted from what the run contains: time spent in the same place, speech that names somebody, joining and helping. When a run has no proposals or votes, the panel says so.

| Key | Does |
|---|---|
| `Tab`, `Shift+Tab` | next, previous panel |
| `h` `l`, `1`-`9` | choose a person |
| `Enter` | everything about that person: traits, plan, inventory, last thought |
| `j` `k`, `PgUp` `PgDn`, `End` or `G` | scroll, follow the newest |
| `f` | filter the feed |
| `n` | what the Network panel counts |
| `g` | everybody at once |
| `t` | theater: speech and action only |
| `Space` | start, pause, go on |
| `s` twice | stop the run |
| `r` | replay a finished run |
| `F1` or `?` | every key of the current screen |

![Map panel](images/tui-spatial-map.png)

![A person in full](images/tui-mindview.png)

## Replay and analytics

Open a finished run from History (`h`). `h` and `l` step, `H` and `L` jump five steps, `Space` plays, `+` and `-` change the speed, `d` shows what changed, `e` jumps to the evaluation.

Analytics (`a`) compares runs. Each of them had its own disaster; `emotionsim whatif` gives the fair comparison. It reads the runs themselves and adds the datalake figures when Oracle is configured.
