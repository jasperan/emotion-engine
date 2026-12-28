# Recordings

A recording is one run as plain JSON: who was where, what they did and said, how they were. `demo`, `replay`, `whatif` and the HTML page all read it, and so can you.

```bash
emotionsim replay <run id> --json run.json     # a stored run
emotionsim replay run.json --html run.html     # one page, no server or network needed
```

```python
from emotionsim.lab.recording import load
from emotionsim.lab.outcomes import outcomes

run = load("run.json")
print(outcomes(run)["out_of_danger_end"])
```

## Format, version 1

| Key | Holds |
|---|---|
| `format`, `version` | `"emotionsim.recording"`, `1` |
| `run` | `scenario`, `seed`, `change` (what-if runs), `backend`, `model`, `seconds`, `failed_turns`; for a stored run also `id` and `grounded` |
| `hazard` | hazard level before the first step, 0 to 10 |
| `places` | `name`, `description`, `nearby`, `danger`, and `x`, `y` from 0 to 1 for drawing |
| `people` | `name`, `age`, `occupation`, `starts_at`, `health`, `stress`, `traits` |
| `steps` | one entry per step, below |

A step has `step`, `hazard`, `danger` (names of the places in danger), `narration`, `people` (`at`, `health`, `stress` per name, after the step) and `turns`. A turn is one person acting:

| Key | Holds |
|---|---|
| `who`, `from`, `to` | the person, where they were, where they ended up |
| `did`, `said`, `thought`, `felt` | in the model's words; `said` is null when they stayed silent |
| `helped`, `led` | whom they helped, and whether that person came along |

## Outcomes

`outcomes()` counts from positions, health and help that took place. No model scores the people, except that stress is what the model says a person feels, changed a little by contact with others. Which places are in danger is what the environment model decided in that run.

- **Out of danger**: standing in a place the hazard has not reached.
- **Walked into danger**: left a place out of danger for one in danger.
- **Helped**: the other person was in the same place and the engine let it happen. Two people holding on to each other count once.
- **Led**: the helped person came along to another place.

`outcomes(run, among={"Ada", "Bo"})` counts only those people. `whatif` uses it: somebody who is missing from one run must not count in the other.

The interval `whatif` prints is the 95% interval of the mean difference between the two runs of a pair (paired t). When it includes zero, the runs do not show whether the change matters. That is not the same as showing that it does not. Judge by the first row, out of danger, and use the others to explain it: with seven rows, one is likely to look clear by chance.

Every experiment gets its own folder under `runs/` with both recordings of every pair and a `result.json`. If the model failed to answer in some turns, `whatif` says how many.

`--set` takes a trait from 1 to 10, but the model reads only whether it is low (1 to 3), middling (4 to 6) or high (7 to 10). A change it could not read is refused. `--set Name.location=place` moves somebody at the start.

## From Python

```python
import asyncio

from emotionsim.lab import cast
from emotionsim.lab.outcomes import outcomes
from emotionsim.lab.runner import simulate

flood = cast.distinct_people(cast.builtin_scenario("Rising Flood"))
alone, change = cast.remove_person(flood, "Sarah")

async def pair(seed):
    disaster = {}  # filled by the first run, replayed by the second
    return [await simulate(s, seed, steps=8, disaster=disaster) for s in (flood, alone)]

before, after = asyncio.run(pair(seed=1))
both = {p["name"] for p in cast.people(alone)}
print(outcomes(before, both)["out_of_danger_end"], outcomes(after, both)["out_of_danger_end"])
```

## The bundled run

`emotionsim demo` plays `emotionsim/lab/recordings/rising_flood.json`. It is unedited output: the as-written run of seed 1 from the `whatif` in the README.
