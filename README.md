# EmotionSim

Put a group of people in a disaster, let a language model play every one of them, and watch who does what. Then change one person and run it again.

For people who study or teach how groups of AI agents behave, on their own machine: Python, a local model through Ollama or vLLM, no cloud account.

![A recorded run: eight people move across a map of a flooded district while the log shows what each one says and does](https://raw.githubusercontent.com/jasperan/emotion-engine/main/docs/images/replay.gif)

*A recorded run of Rising Flood, unedited, played by a 4-billion-parameter model. [Play it in your browser](https://jasperan.github.io/emotion-engine/) or in your terminal, below.*

## Try it

Needs Python 3.11 or newer. The demo needs no model, no database and no network.

```bash
git clone https://github.com/jasperan/emotion-engine.git
cd emotion-engine
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
emotionsim demo
```

You see each step as it happened: where people are, what they say, whom they help, and how it ended.

```text
step 5  ▮▮▮▮▮▮▮▮▯▯ hazard 8
  Marcus Thompson at the safe hill, calm
    Marcus drags Mei-Lin's hand and pulls her onto the unstable bridge
    “It's okay. We're not going back into the water.”
    → leads Mei-Lin Wu to the bridge

  Mei-Lin Wu at the bridge, fear
    Mei-Lin shakes her head no at the idea of going back to the water.
    “Stay, Marcus. We wait together here.”
```

Mei-Lin is seven, and she had been safe on that hill for two steps. In step 7 somebody else leads her onto the bridge again. Nobody wrote that.

## Run your own

Start [Ollama](https://ollama.com), then:

```bash
ollama pull qwen3.5:4b
emotionsim run --scenario "Rising Flood" --max-steps 8 --seed 1 --grounded
```

That is about 80 short model calls. Runs are stored in a SQLite file in the folder you are in. `emotionsim replay <run id> --html run.html` turns one into a single page you can send to somebody.

Without a model, `run` still works, but everybody says the same line. It tells you so. `emotionsim doctor` shows what was found on your machine.

## Change one thing

`whatif` runs every seed twice, once as written and once with one change. Both runs get the same disaster, step by step, and only people who are in both runs are counted.

```bash
emotionsim whatif --without Sarah --seeds 5     # about 40 minutes on the GPU used here
emotionsim whatif --set "Victor.neuroticism=2"
```

The first command prints this, on Rising Flood with Qwen3.5 4B, 8 steps per run:

```text
  out of danger at the end    as written    changed
  seed 1                          3 of 7     0 of 7
  seed 2                          4 of 7     5 of 7
  seed 3                          6 of 7     3 of 7
  seed 4                          3 of 7     3 of 7
  seed 5                          2 of 7     7 of 7

  average of 5 seeds              3.6 of 7   3.6 of 7   difference +0, 95% interval -4.1 to +4.1

These 5 pairs cannot tell whether the change keeps more or fewer people out of danger.
```

Seed 1 alone says that without the doctor nobody is safe. Seed 5 alone says that everybody is. Five pairs together say that this experiment cannot tell. That is why `whatif` runs pairs, and why one good story from a simulation proves nothing.

Each run is saved as a recording, so you can read what happened behind a number: `emotionsim replay runs/<experiment>/<run>.json`.

## How a turn works

1. The environment, also played by the model, moves the disaster on: how bad it is (by at most 2 of 10), which places are now in danger, what people see and hear. It is not told who is where, so the disaster does not react to people. A place in danger stays in danger.
2. In every place, people act one after another, once per step, in an order drawn from the seed.
3. A person is told only what they could know: the place, who is with them, who and how safe it is next door, what was said within earshot, what just happened to them.
4. The model answers for that person: a thought, a move, whom they help, what they do and say.
5. The engine decides what really happens. You can only walk to the next place, only help somebody who is there, and change place once per step. If you help somebody and move, they come along. Standing in danger costs up to 1 health of 10 per step, and nothing gives it back.

That is grounded mode. `whatif` always uses it and `run` uses it with `--grounded`. The older default hands every person the whole world state; it is kept so that existing seeded runs stay the same.

`whatif` counts positions, health and help that took place. Stress is the model's own word for how a person feels, so read it as part of the story, not as a measurement. The model also decides which places are in danger, which is why both runs of a pair share one disaster. A small model sometimes tells of a flooded place without marking it; only the mark counts. [How each one is defined](https://github.com/jasperan/emotion-engine/blob/main/docs/recordings.md#outcomes).

## What it is not

- **Not a forecast.** The people are characters written by a language model. Nothing here has been compared with how real people behave in a flood.
- **Not a proof.** Five pairs of runs are few, one model is one model, and another disaster is another question.
- **Not exactly repeatable on every model server.** The seed fixes the engine and is passed to the model. On one Ollama server the recorded run came out the same three times, word for word, twice from the command line and once through the web server. Another server, model file or graphics card can give another run.
- **Not subtle with a small model.** The recorded run uses Qwen3.5 4B squeezed to 3 bits. People repeat themselves, and sometimes grab the arm of somebody who is not there. The engine lets the words stand but not the deed.

## Scenarios

| Scenario | People | What happens |
|---|---:|---|
| Rising Flood | 8 | A flood spreads through a small city district |
| Airplane Crash Investigation | 8 | A small plane has come down in a suburb |
| Mass Casualty: Building Collapse | 10 | A six-story office building partly collapses |
| Volcanic Eruption Warning | 11 | A volcano threatens a town in Iceland |
| ISS Cascade Failure | 11 | Debris has hit the space station |
| Philippines Mega-Tsunami | 12 | A tsunami reaches a fishing town |
| First Contact: Alien Signal | 12 | A telescope picks up a signal from outside Earth |
| Sinking Cruise Ship | 12 | A liner goes down in the Aegean |
| Australian Bushfire Encirclement | 12 | Fire closes in on a valley |

These are the people `whatif` uses. Rising Flood and the plane crash also have two repeated characters each, which `run` keeps. Write your own in the web dashboard, then give its name, its id or an exported JSON file to `run -s` or `whatif -s`.

## Watch it live

`emotionsim dev` starts the server and, if Node.js is installed, the web dashboard on port 5173. Run `npm install` in `frontend/` once before.

![Web dashboard: the places with everybody on them, a step slider, and what each person did](https://raw.githubusercontent.com/jasperan/emotion-engine/main/docs/visuals/desktop.jpg)

There is also a [terminal interface](https://github.com/jasperan/emotion-engine/blob/main/docs/tui.md) written in Go, and a Docker setup with Oracle AI Database for keeping many runs:

```bash
curl -fsSL https://raw.githubusercontent.com/jasperan/emotion-engine/main/install.sh | bash
```

Add `-s -- --check` after `bash` to see what it needs without installing anything.

## Commands

| Command | Does |
|---|---|
| `emotionsim demo` | Plays the recorded run |
| `emotionsim scenarios` | Lists what you can run |
| `emotionsim run` | Runs one scenario and stores it |
| `emotionsim whatif` | Runs it with and without one change, and compares |
| `emotionsim replay` | Shows a stored run again, or writes it as HTML or JSON |
| `emotionsim best` | Finished runs, by average health minus average stress |
| `emotionsim auto` | Runs one after another |
| `emotionsim eval` | Checks that seeded runs repeat exactly, offline |
| `emotionsim dev`, `status`, `monitor` | Server and dashboard, its state, one of its runs |
| `emotionsim doctor` | What is installed and what will be used |

Settings are in [docs/configuration.md](https://github.com/jasperan/emotion-engine/blob/main/docs/configuration.md), the recording format in [docs/recordings.md](https://github.com/jasperan/emotion-engine/blob/main/docs/recordings.md), and an [interactive explanation of the engine](https://jasperan.github.io/emotion-engine/) on the web.

## Related work

- [Concordia](https://github.com/google-deepmind/concordia) is the closest relative: a library in which a language model acts as game master and resolves what agents attempt. EmotionSim is a finished tool with less freedom: here the engine, not a model, decides whether somebody could do what they tried.
- [Generative Agents](https://github.com/joonspk-research/generative_agents) follows 25 people through ordinary days, with long-term memory. EmotionSim follows a few people through one bad hour.
- [Mesa](https://github.com/projectmesa/mesa) is for agent-based models whose agents follow rules you write. If you can write the rules, use it: it is faster and exactly repeatable.

The design is described in [a paper](https://github.com/jasperan/emotion-engine/blob/main/paper/paper.pdf) that predates grounded mode. To cite the software, see [CITATION.cff](https://github.com/jasperan/emotion-engine/blob/main/CITATION.cff).

## Work on it

```bash
pip install -e ".[dev]"
python -m pytest tests/                  # no model, no database server
cd frontend && npm ci && npm run check && npm test
cd tui && go vet ./... && go test ./...
```

[Changelog](https://github.com/jasperan/emotion-engine/blob/main/CHANGELOG.md). MIT licensed, see [LICENSE](https://github.com/jasperan/emotion-engine/blob/main/LICENSE).
