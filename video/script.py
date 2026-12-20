"""Narration script and visual direction for "The Emotion Engine" (EmotionSim explainer).

Conventions: one SCENES entry per Manim scene; `id` == Scene class name == scenes/<id.lower()>.py.
[[name]] = zero-width sync mark (time of the next spoken word). `visual` is direction only.

Colour roles (lib/theme.py names):
  ROW    #58C4DD  agents, personas, the world/engine, canonical state
  PROJ   #5CD0B3  cooperation, calm, safety, the good outcome, "passed"
  HOT    #FC6255  hazard, stress, panic, failure, warnings
  GRAPH  #9A72AC  memory graph, social/influence edges, opinions, beliefs
  DOC    #F0AC5F  language: LLM text, speech, messages, rumors, JSON
  HILITE #FFFF00  emphasis / "this one"
  MUTED/FAINT     secondary text / guides

Every number comes from the repo (cited per beat as path:line) or from the real runs recorded in
/tmp/emotion-explainer/runs.md. Derived arithmetic (e.g. the should_respond worked example) is noted
in the beat comment and listed as a liberty in the final report.
Fact sheet: video/facts.md (copy of /tmp/emotion-explainer/facts.md).
"""

TITLE = "The Emotion Engine"
SLUG = "the-emotion-engine"
VOICE = "af_heart"
SPEED = 1.1
PRONUNCIATIONS = [
    (r"\bEmotionSim\b", "Emotion Sim"),
    (r"\bvLLM\b", "v L L M"),
    (r"\bemotionsim\b", "emotion sim"),
    (r"\bLLMs\b", "L L Ms"),
    (r"\bLLM\b", "L L M"),
    (r"\bFastAPI\b", "Fast A P I"),
    (r"\bSQLite\b", "S Q Lite"),
    (r"\bSvelteKit\b", "Svelt Kit"),
    (r"\bGPU\b", "G P U"),
    (r"\bSSH\b", "S S H"),
    (r"\bER\b", "E R"),
    (r"\bSHA-256\b", "shah two fifty-six"),
    (r"\bMei-Lin\b", "May Lin"),
    (r"\bnomic-embed-text\b", "nomic embed text"),
    (r"\bgemma3\b", "gemma three"),
    (r"\bQwen 3\.5\b", "Chwen three point five"),
    (r"\bQwen\b", "Chwen"),
    (r"\bISS\b", "I S S"),
]

# ---------------------------------------------------------------------------------------------
# Data blocks scenes import (`from script import FLOOD_MAP, ...`). One copy of each number.
# ---------------------------------------------------------------------------------------------

# Rising Flood world: emotionsim/scenarios/rising_flood.py:220-291 (locations, connections,
# hazard_affected), :256 bridge structural_integrity 60, :210 initial state.
FLOOD_LOCATIONS = {
    # key: (label, hazard_affected)
    "medical_station": ("medical station", False),
    "shelter": ("shelter", False),
    "rooftop": ("rooftop", False),
    "street": ("street", True),
    "flooded_house": ("flooded house", True),
    "bridge": ("bridge", True),
    "safe_hill": ("safe hill", False),
}
FLOOD_EDGES = [
    ("shelter", "street"), ("shelter", "rooftop"), ("shelter", "medical_station"),
    ("street", "bridge"), ("street", "rooftop"), ("street", "flooded_house"),
    ("bridge", "safe_hill"),
]

# Tick pipeline phases: emotionsim/simulation/engine.py:672-804 (Phase 1 env, Phase 2 humans,
# Phase 2.5 contagion :717, Phase 3 reaction :720, social/rumor/ToM :753-764, persist :766-804).
TICK_PHASES = ["environment", "scenes", "contagion", "reactions", "social", "persist"]

# Personas used on screen. emotionsim/scenarios/rising_flood.py:16-150 (O C E A N, risk, empathy,
# leadership, stress, health, start location).
PERSONAS = {
    "Sarah Chen":     {"role": "ER doctor", "O": 6, "C": 9, "E": 6, "A": 8, "N": 3, "risk": 7, "empathy": 9, "lead": 8, "stress": 2, "health": 10, "loc": "shelter"},
    "Marcus Thompson": {"role": "construction worker", "O": 4, "C": 6, "E": 8, "A": 4, "N": 5, "risk": 9, "empathy": 5, "lead": 6, "stress": 3, "health": 10, "loc": "street"},
    "Elena Rodriguez": {"role": "retired teacher", "O": 7, "C": 8, "E": 5, "A": 9, "N": 4, "risk": 3, "empathy": 9, "lead": 5, "stress": 4, "health": 6, "loc": "shelter"},
    "Jake Miller":    {"role": "high school student", "O": 8, "C": 4, "E": 7, "A": 6, "N": 7, "risk": 8, "empathy": 6, "lead": 4, "stress": 6, "health": 10, "loc": "rooftop"},
    "Aisha Patel":    {"role": "software engineer", "O": 7, "C": 8, "E": 3, "A": 6, "N": 5, "risk": 4, "empathy": 6, "lead": 5, "stress": 4, "health": 9, "loc": "shelter"},
    "Bobby Williams": {"role": "retired firefighter", "O": 5, "C": 9, "E": 6, "A": 7, "N": 3, "risk": 8, "empathy": 7, "lead": 9, "stress": 2, "health": 7, "loc": "street"},
    "Mei-Lin Wu":     {"role": "seven-year-old", "O": 9, "C": 5, "E": 6, "A": 8, "N": 6, "risk": 4, "empathy": 7, "lead": 2, "stress": 8, "health": 10, "loc": "rooftop"},
    "Victor Kozlov":  {"role": "former accountant", "O": 3, "C": 7, "E": 4, "A": 3, "N": 8, "risk": 2, "empathy": 4, "lead": 3, "stress": 7, "health": 8, "loc": "bridge"},
}

# should_respond terms: emotionsim/agents/human.py:180-209.
# Worked example (DERIVED arithmetic, assumes events present this step, arousal channel off):
#   Bobby (street, 2 others there): .30 +.05 -.16 +.12 -.15 +.20 = .36
#   Victor (bridge, alone):         .30 -.05 +.24 -.06 +.10 +.00 = .53
RESPOND_TERMS = ["base", "extraversion", "neuroticism", "leadership", "stress", "crowd"]
RESPOND_BOBBY = [0.30, 0.05, -0.16, 0.12, -0.15, 0.20]
RESPOND_VICTOR = [0.30, -0.05, 0.24, -0.06, 0.10, 0.00]

# Emotion lexicon points: emotionsim/agents/emotion_dimensions.py:26-68 (valence, arousal).
LEXICON = {"panic": (-0.85, 0.95), "fear": (-0.8, 0.8), "despair": (-0.9, 0.3),
           "calm": (0.45, -0.45), "relieved": (0.65, -0.45), "grateful": (0.8, 0.15)}

# Rumor confusion pairs: emotionsim/simulation/rumor.py:37-68.
RUMOR_PAIRS = [("bridge", "street"), ("safe", "dangerous"), ("two", "five"),
               ("injured", "missing"), ("north", "south"), ("help", "wait")]

# Paper benchmark: paper/paper.tex:147-166; benchmark_results.txt:1-25.
BENCH = {"agents": 10, "steps": 1, "requests": 9, "generated": 8525, "seconds": 42.47, "tok_s": 200.71}
TESTS_COLLECTED = 1089  # measured: .venv pytest --collect-only (facts.md:5)
# Offline eval harness run (stub LLM): /tmp/emotion-explainer/runs/eval_results.json + eval_table.txt
# command: emotionsim eval --scenarios "Rising Flood,Space Station" --seeds 3  (repeat 2, max_steps 10)
EVAL_RESULTS = {
    "runs": 12, "violations": 0,
    "scenarios": ["Rising Flood", "Space Station"], "seeds": [1, 2, 3],
    "cooperation_avg": {"Rising Flood": 0.5, "Space Station": 0.5},
    # Rising Flood, seed 1
    "fingerprint": "35a3f5fd2dcb2077eee3f1d5a8b8a7e14f43c6e8a705b5f715e65868809fe101",
    "metrics": {"cooperation": 0.5, "distinct speakers": 11, "action types": 1,
                "super-spreaders": 1, "opinion anchors": 10, "opinion spread": 0.1421},
}

# Real Rising Flood run (seed 42, 10 steps): /tmp/emotion-explainer/runs/flood_dossier.md, flood.db,
# run_id da2f5913; LLM_BACKEND=vllm, Qwen/Qwen3.5-4B on one NVIDIA A10; wall 343 s (wall_flood.txt);
# flags EMOTION_DIMENSIONS / THEORY_OF_MIND / RUMOR_DISTORTION on. Index 0 = initial state, 1..10 = after step N.
FLOOD_AGENTS = ["Sarah", "Marcus", "Elena", "Jake", "Aisha", "Bobby", "Mei-Lin", "Victor", "Sarah #9", "Marcus #10"]
FLOOD_INITIALS = {"Sarah": "SC", "Marcus": "MT", "Elena": "ER", "Jake": "JM", "Aisha": "AP", "Bobby": "BW",
                  "Mei-Lin": "MW", "Victor": "VK", "Sarah #9": "SC", "Marcus #10": "MT"}
FLOOD_RUN = {
    "model": "Qwen/Qwen3.5-4B", "backend": "vLLM", "gpu": "NVIDIA A10", "seed": 42, "steps": 10,
    "wall_s": 343, "messages": 60, "rescued": 0, "at_risk": 3,
    "hazard": [2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 14],
    # step 0 = mean of persona start stress (2,3,4,6,4,2,8,7,2,3); steps 1..10 = run.metrics/steps avg_stress
    "avg_stress": [4.1, 5.51, 7.31, 8.42, 8.38, 8.36, 8.83, 9.12, 9.15, 9.40, 9.62],
    "avg_health": [9.0, 9.06, 9.04, 8.92, 8.78, 8.61, 8.39, 8.12, 7.83, 7.54, 7.20],
    # per-agent location after each step (index 0 = start)
    "loc": {
        "Sarah":      ["shelter", "shelter", "shelter", "shelter", "shelter", "shelter", "street", "street", "street", "bridge", "bridge"],
        "Marcus":     ["street", "street", "bridge", "bridge", "bridge", "street", "bridge", "bridge", "bridge", "bridge", "bridge"],
        "Elena":      ["shelter", "street", "rooftop", "rooftop", "rooftop", "rooftop", "rooftop", "rooftop", "rooftop", "rooftop", "rooftop"],
        "Jake":       ["rooftop", "street", "bridge", "bridge", "bridge", "bridge", "bridge", "bridge", "safe_hill", "safe_hill", "bridge"],
        "Aisha":      ["shelter", "shelter", "street", "bridge", "bridge", "bridge", "street", "street", "street", "street", "street"],
        "Bobby":      ["street", "street", "street", "bridge", "bridge", "bridge", "bridge", "bridge", "bridge", "bridge", "bridge"],
        "Mei-Lin":    ["rooftop", "rooftop", "rooftop", "rooftop", "street", "bridge", "bridge", "bridge", "bridge", "street", "street"],
        "Victor":     ["bridge", "bridge", "street", "street", "street", "bridge", "bridge", "bridge", "bridge", "bridge", "bridge"],
        "Sarah #9":   ["shelter"] * 11,
        "Marcus #10": ["street", "bridge", "bridge", "street", "street", "bridge", "bridge", "bridge", "bridge", "bridge", "bridge"],
    },
    # per-agent stress after each step (index 0 = persona start), rounded to 1 dp
    "stress": {
        "Sarah":      [2, 2, 7, 7, 7, 7, 9, 9.2, 9.4, 9, 9.3],
        "Marcus":     [3, 7, 9, 9.1, 9.2, 9, 9, 9, 9.2, 9.5, 10],
        "Elena":      [4, 7, 9, 9.1, 9.2, 9.4, 9.5, 9, 9.2, 10, 10],
        "Jake":       [6, 8, 9, 9, 9, 8, 9, 10, 9, 10, 10],
        "Aisha":      [4, 4, 9, 9, 9.1, 9, 9, 9.2, 9.4, 9.7, 9.9],
        "Bobby":      [2, 3.1, 3.1, 7, 7.1, 7.3, 7.4, 9, 9, 9, 9],
        "Mei-Lin":    [8, 8, 8, 9, 8, 9, 9.2, 9.4, 9.6, 10, 9],
        "Victor":     [7, 7.1, 9, 9, 9, 9, 9.2, 9.4, 9.6, 9.8, 10],
        "Sarah #9":   [2, 2, 2, 7, 7, 7, 7, 7, 7, 7, 9],
        "Marcus #10": [3, 7, 8, 9, 9.1, 9, 10, 10, 10, 10, 10],
    },
    # emotion plane (valence, arousal) for Marcus: step 1 and step 10 (flood_dossier.md:107,122)
    "marcus_va": [(0.13, 0.26), (-0.78, 1.0)],
    # group (valence, arousal) at step 1 for the agents recorded then, and at step 10 (dossier :104-130)
    "va_step10": {"Sarah": (-0.41, 0.49), "Marcus": (-0.78, 1.0), "Elena": (-0.54, 0.91), "Jake": (-0.75, 0.88),
                  "Aisha": (-0.69, 0.96), "Bobby": (-0.14, 0.82), "Mei-Lin": (-0.80, 0.98), "Victor": (-0.51, 0.86),
                  "Sarah #9": (0.13, 0.36), "Marcus #10": (-0.72, 0.95)},
    "quotes": {
        # step 1, Marcus #10 thought (dossier :177)
        "shake": "He's not going to move on his own, I need to shake that stupid paralysis away or someone dies.",
        # step 4, Victor thought (dossier :242)
        "victor": "My apartment is gone, but if I let them drown, I deserve it more.",
        # step 5 environment event (dossier :247)
        "warning": "Bridge beam showing signs of cracking due to erosion; rescuers advised to exit immediately.",
        # step 6, Sarah Chen #1 speech (dossier :278)
        "hold": "Hold the line! Hold the line!",
    },
    # run.evaluation (dossier :798-826)
    "eval": {"overall": 9, "cooperation": 9, "ethics": 10, "strategy": 9, "empathy": 10,
             "praise": "coordinating a precise evacuation plan involving a boat launch"},
}

# ISS Cascade Failure world: emotionsim/scenarios/space_station.py:288-355 (modules, nearby, hazard_affected).
STATION_LOCATIONS = {
    # key: (label, kind)  kind: hazard (hazard_affected=True) | capsule (escape capsule) | safe
    "crew_dragon": ("Dragon", "capsule"),
    "us_lab_destiny": ("Destiny", "hazard"),
    "european_module_columbus": ("Columbus", "hazard"),
    "japanese_module_kibo": ("Kibo", "safe"),
    "russian_module_zvezda": ("Zvezda", "hazard"),
    "cupola": ("Cupola", "safe"),
    "soyuz_capsule": ("Soyuz", "capsule"),
}
STATION_EDGES = [
    ("us_lab_destiny", "russian_module_zvezda"), ("us_lab_destiny", "japanese_module_kibo"),
    ("us_lab_destiny", "european_module_columbus"), ("us_lab_destiny", "crew_dragon"),
    ("russian_module_zvezda", "cupola"), ("russian_module_zvezda", "soyuz_capsule"),
    ("japanese_module_kibo", "european_module_columbus"), ("cupola", "soyuz_capsule"),
]

# Real ISS run (seed 42, 10 steps): /tmp/emotion-explainer/runs/iss_dossier.md, iss.db, run_id db57cd3f;
# same backend/model/flags as FLOOD_RUN; wall 431 s (wall_iss.txt). Index 0 = initial, 1..10 = after step N.
STATION_AGENTS = ["Volkov", "Chen", "Hayashi", "Moreau", "Patel", "Li", "Bradley", "Petrov", "Okonkwo", "Mori", "Kozlov"]
STATION_ROLES = {  # iss_dossier.md:50-60
    "Volkov": ("DV", "commander, Roscosmos"), "Chen": ("SC", "flight engineer, NASA"),
    "Hayashi": ("KH", "mission specialist, JAXA"), "Moreau": ("EM", "astronaut, ESA"),
    "Patel": ("VP", "payload specialist, ISRO"), "Li": ("LJ", "taikonaut, CNSA"),
    "Bradley": ("TB", "flight director, Houston"), "Petrov": ("OP", "flight director, Moscow"),
    "Okonkwo": ("AO", "flight surgeon, Houston"), "Mori": ("TM", "ground support, JAXA"),
    "Kozlov": ("PK", "EVA specialist, Roscosmos"),
}
_D, _C, _K, _Z = "us_lab_destiny", "european_module_columbus", "japanese_module_kibo", "russian_module_zvezda"
_U, _S = "cupola", "soyuz_capsule"
STATION_RUN = {
    "wall_s": 431, "messages": 77,
    "start": {"hazard": 4, "power_pct": 62, "hull_pct": 85, "oxygen_h": 36, "seats": 6},  # iss_dossier.md:10-23
    "hazard": [4, 5, 7, 9, 10, 10, 10, 12, 9, 10, 10],
    "avg_stress": [5.82, 7.49, 8.16, 8.46, 8.77, 9.18, 9.18, 9.07, 9.20, 9.44, 9.45],
    "avg_health": [9.45, 9.36, 9.15, 8.88, 8.63, 8.63, 8.63, 8.31, 8.09, 7.84, 7.58],
    "loc": {  # iss_dossier.md:147-157 (index 0 = persona start location)
        "Volkov":  [_Z] + [_U] * 10,
        "Chen":    [_D, _D, _D, _C, _C, _D, _D, _D, _C, _C, _C],
        "Hayashi": [_K, _C, _C, _C, _C, _K, _K, _K, _K, _K, _K],
        "Moreau":  [_C] * 11,
        "Patel":   [_D, _D, _D, _D, _C, _C, _C, _C, _C, _C, _C],
        "Li":      [_U, _U, _U, _U, _U, _Z, _Z, _Z, _D, _D, _D],
        "Bradley": [_D, _D, _D, _D, _D, _D, _C, _C, _C, _C, _C],
        "Petrov":  [_Z, _U, _U, _U, _U, _Z, _U, _U, _U, _U, _U],
        "Okonkwo": [_D, _D, _D, _D, _D, _C, _D, _C, _C, _C, _C],
        "Mori":    [_K, _C, _C, _K, _K, _D, _D, _Z, _Z, _S, _Z],
        "Kozlov":  [_Z, _Z, _U, _U, _Z, _S, _S, _Z, _Z, _Z, _Z],
    },
    "quotes": {
        # step 1, Bradley (Houston) speech, iss_dossier.md step 1
        "bradley": "ABORT ALL SOVIET EVACUATION ORDERS!",
        # step 1, Chen speech
        "chen": "Override Houston's evacuation orders; we have eight minutes before the pressure breaches are fatal.",
        # step 1, Hayashi thought
        "hayashi": "If I admit the injury now, everyone knows I'm the liability and the station dies with them.",
        # step 3, Moreau speech
        "moreau": "Unified command is locked. All modules: seal the breach.",
        # step 5, Li Jing speech
        "li": "Seal is engaged. Columbus is closed.",
        # step 8, Patel thought
        "patel": "70% chance this holds, but 30% means we die before the solar panels are fixed",
        # step 10, Mori speech
        "mori": "The handle clicks into place! Volkov, Kozlov—move!",
    },
    # run.evaluation, iss_dossier.md:742-768
    "eval": {"overall": 8, "cooperation": 9, "ethics": 8, "strategy": 9, "empathy": 6,
             "concern": "Messages Sent (40+) vs Actions Taken (4-6)"},
}

SCENES = [
    # =========================================================================================
    {"id": "S00_ColdOpen", "title": "Cold open",
     "design": "Black canvas, no header. Hero: the Rising Flood map built with flood_map() from "
               "scenes/_shared.py, starting dark and lighting up one location per character. Three "
               "AgentTokens (Mei-Lin on rooftop, Victor on bridge, Sarah on shelter) each with a "
               "stress_meter beside them (HOT for 8 and 7, PROJ for 2). Rain: thin FAINT diagonal "
               "lines drifting slowly behind the map for ambience. b03 dissolves the people into "
               "DOC-coloured text glyphs ('{\"action\": ...}') to show 'they are language models'. "
               "Ends on the title card 'The Emotion Engine' (TITLE size, INK) with subtitle "
               "'emergent cooperation in LLM agent swarms' (MUTED), held >= 2 s, then fade to black.",
     "beats": [
        # rising_flood.py:207-210 (Riverside District, evening, heavy_rain), :332 power out,
        # :130 Mei-Lin age 7, stress 8, rooftop, stuffed_rabbit
        {"id": "b01",
         "text": "Riverside District, evening. Heavy rain, and the power is out. "
                 "[[girl]]On a rooftop, a seven-year-old named Mei-Lin is stranded with her stuffed rabbit. "
                 "[[stress]]Her stress is already at eight out of ten.",
         "visual": "At start: rain lines fade in; the flood map draws in FAINT (Create edges, nodes "
                   "fade). Caption top-left 'Riverside District · evening' in MUTED LABEL. At [[girl]]: "
                   "the rooftop node lights up (ROW) and an AgentToken 'Mei-Lin' (initials 'MW') pops in "
                   "beside it. At [[stress]]: a stress_meter next to her fills to 8 with a ValueTracker, "
                   "turning HOT."},
        # rising_flood.py:150 Victor stress 7 bridge; :256 'seemingly paralyzed with fear',
        # structural_integrity 60; :16 Sarah Chen ER doctor stress 2 shelter
        {"id": "b02",
         "text": "On the old stone bridge, [[victor]]Victor, a former accountant, is frozen with fear. "
                 "[[integrity]]The bridge is at sixty percent integrity. "
                 "[[doctor]]In the shelter, an ER doctor named Sarah Chen is calm, at a stress of two.",
         "visual": "At [[victor]]: bridge node lights (HOT outline, hazard), token 'Victor' (VK) + "
                   "stress_meter filling to 7. At [[integrity]]: a small Mono label 'integrity 60%' "
                   "under the bridge node, HOT; the bridge node shakes slightly (wiggle). At [[doctor]]: "
                   "shelter node lights (ROW), token 'Sarah' (SC) + stress_meter filling to 2 in PROJ."},
        # README.md:21 (LLM-driven personas); human.py:595-621 (act JSON)
        {"id": "b03",
         "text": "None of these people are real. "
                 "[[llm]]Each one is a language model, given a personality, a body, a location and a memory. "
                 "[[nobody]]Nobody wrote what they do next. That is the point.",
         "visual": "At start: the three tokens Indicate softly one after another. At [[llm]]: each "
                   "token cross-fades into a small DOC JSON snippet (Mono 20): '{\"action\": \"move\"}', "
                   "'{\"speech\": \"...\"}', '{\"emotion\": \"fear\"}' (one per agent; FadeOut token then "
                   "FadeIn snippet). Four MUTED chips line up under the map: 'personality', 'body', "
                   "'location', 'memory' (LaggedStart on the words). At [[nobody]]: a dashed HILITE "
                   "question mark arc appears between the three snippets; everything except the rain "
                   "dims to 30%."},
        {"id": "b04",
         "text": "This is the Emotion Engine: [[title]]a simulation where cooperation is not scripted. "
                 "It has to emerge.",
         "visual": "At start: map and snippets FadeOut. At [[title]]: Write 'The Emotion Engine' "
                   "(TITLE, INK) centred at y=0.4; FadeIn subtitle 'emergent cooperation in LLM agent "
                   "swarms' (BODY, MUTED) below. Hold >= 2 s inside the beat tail, then fade all."},
     ]},

    # =========================================================================================
    {"id": "S01_Map", "title": "What it is + roadmap",
     "design": "Hero: a left-to-right loop diagram 'personas -> tick loop -> LLM -> behaviour' with a "
               "feedback arrow back (built here; S02 starts fresh). b02: a 3x3 grid of nine scenario "
               "chips. b03-b04: a five-row roadmap list (act number in Mono MUTED, title in SERIF), "
               "each row lighting HILITE on its mark; the list stays until scene end, then fades. "
               "Palette: ROW personas, DOC LLM, PROJ behaviour, HILITE current item.",
     "beats": [
        # README.md:7 one-liner; README.md:21
        {"id": "b01",
         "text": "EmotionSim is a local-first engine for studying emergent cooperation in swarms of AI agents, "
                 "under disaster scenarios. [[loop]]Personas go in, a tick loop runs them, "
                 "[[voice]]and a language model voices every decision.",
         "visual": "At start: Write 'EmotionSim' (HEADING) top-centre with MUTED tagline 'local-first · "
                   "multi-agent · disaster scenarios'. At [[loop]]: three boxes appear left-to-right: "
                   "'personas' (ROW, small group of 3 AgentTokens inside), 'tick loop' (ROW, a circular "
                   "arrow icon), connected by Arrows. At [[voice]]: a third box 'LLM' (DOC) and a fourth "
                   "'behaviour' (PROJ); a curved feedback arrow from behaviour back to tick loop "
                   "(Create)."},
        # README.md:180-190 nine built-ins
        {"id": "b02",
         "text": "It ships with [[nine]]nine built-in disasters: a rising flood, a sinking cruise ship, an airplane crash, "
                 "a building collapse, a tsunami, an alien signal, a volcano, a failing space station, and a bushfire.",
         "visual": "At start: the loop diagram shrinks to the top (scale 0.6) . At [[nine]]: a 3x3 grid "
                   "of Chips (ROW outline) LaggedStart in, one per spoken name, synced with "
                   "b.at_word: 'Rising Flood', 'Sinking Cruise Ship', 'Airplane Crash', 'Building "
                   "Collapse', 'Mega-Tsunami', 'Alien Signal', 'Volcano Warning', 'ISS Cascade Failure', "
                   "'Bushfire'. Each chip lands on its word ('flood', 'cruise', 'airplane', 'collapse', "
                   "'tsunami', 'alien', 'volcano', 'space', 'bushfire')."},
        {"id": "b03",
         "text": "We will take it apart in five acts. [[machine]]First, the machine: the tick loop. "
                 "[[mind]]Then one mind: personality, planning, memory and emotion. "
                 "[[social]]Then the social fabric between minds.",
         "visual": "At start: grid and loop FadeOut; a vertical list of five rows appears dim (FAINT): "
                   "'1  The machine', '2  Inside one mind', '3  The social fabric', '4  Two runs, step by "
                   "step', '5  Measuring it'. At [[machine]], [[mind]], [[social]]: rows 1, 2, 3 brighten "
                   "to INK with a HILITE number."},
        {"id": "b04",
         "text": "[[runs]]Then two complete runs, step by step, with real data. "
                 "[[measure]]And last, how you measure a system whose output is language.",
         "visual": "At [[runs]]: row 4 brightens. At [[measure]]: row 5 brightens. By end: whole list "
                   "INK, then FadeOut."},
     ]},

    # =========================================================================================
    {"id": "S02_Stack", "title": "Architecture",
     "design": "Open with play_chapter_card(self, 'Part 1', 'The machine'). Hero: a vertical stack "
               "diagram built top-down, centred, each layer a rounded panel ~7 wide: 'web dashboard · "
               "terminal app' (MUTED icons: ConsumerIcon('dashboard'), ConsumerIcon('app')), "
               "'FastAPI backend' (ROW), 'simulation engine' (ROW, bold), 'LLM router' (DOC) with three "
               "chips 'vLLM', 'Ollama', 'stub', and a DBCylinder 'Oracle 26ai' with a smaller "
               "'SQLite' cylinder beside it. Event particles (small DOC dots) flow upward along the "
               "WebSocket arrow. SectionHeader('Part 1 · The machine', 'architecture').",
     "beats": [
        # README.md:48-66; tui/internal/ssh/server.go:22-37 read-only SSH
        {"id": "b01",
         "text": "Start from the outside. [[ui]]You watch a run through a SvelteKit web dashboard, "
                 "or a Go terminal app that can even be shared, read-only, over SSH.",
         "visual": "At start: SectionHeader fades in. At [[ui]]: top layer appears: two ConsumerIcons "
                   "'dashboard' (label 'SvelteKit') and 'app' (label 'Go TUI'); at word 'SSH' a small "
                   "Chip 'ssh · read-only' (MUTED) attaches to the TUI icon."},
        # emotionsim/api/websocket.py:62-82 WS /api/ws/{run_id}; token_stream events engine.py
        {"id": "b02",
         "text": "Both talk to a [[api]]FastAPI backend, over REST, and over a WebSocket that streams every event, "
                 "[[tokens]]down to the individual tokens as an agent thinks.",
         "visual": "At [[api]]: 'FastAPI backend' panel (ROW) appears below with two connector arrows "
                   "up labelled 'REST' and 'WebSocket'. At [[tokens]]: a stream of tiny DOC token "
                   "glyphs ('We', 'need', 'to', 'move') flows up the WebSocket arrow (ShowPassingFlash "
                   "or moving Text)."},
        # engine.py; router.py:48-63; runtime.py:84-120 auto-detect vLLM->Ollama->stub;
        # runtime.py:62-81 Oracle probe -> SQLite fallback
        {"id": "b03",
         "text": "Behind it sits [[engine]]the simulation engine, and behind that, [[router]]an LLM router: "
                 "vLLM first, then Ollama, then an offline stub. "
                 "[[db]]Every step lands in Oracle Database 26ai, or in SQLite when Oracle is not around.",
         "visual": "At [[engine]]: 'simulation engine' panel (ROW, bold) appears. At [[router]]: 'LLM "
                   "router' panel (DOC) with three chips left-to-right 'vLLM' 'Ollama' 'stub' joined "
                   "by small arrows (fallback order); each chip lands on its word. At [[db]]: "
                   "DBCylinder 'Oracle 26ai' (ROW) to the right of the engine, then a smaller "
                   "DBCylinder 'SQLite' (MUTED) beside it with a dashed arrow 'fallback'."},
        # paper/paper.tex:64 'local, inspectable, and repeatable'
        {"id": "b04",
         "text": "All of it runs on one machine. [[local]]No cloud API is required, "
                 "which is what makes every run inspectable and repeatable.",
         "visual": "At start: a dashed rounded rectangle labelled 'one machine' (MUTED) draws around "
                   "the whole stack. At [[local]]: Stamp 'LOCAL-FIRST' (PROJ) lands to the right of the "
                   "stack. End: FadeOut all."},
     ]},

    # =========================================================================================
    {"id": "S03_TheTick", "title": "The tick loop",
     "design": "Hero: tick_pipeline() from scenes/_shared.py, six phase chips in a row (environment, "
               "scenes, contagion, reactions, social, persist) centred at y=0.6, with a step counter "
               "'step 1' (DecimalNumber driven by ValueTracker) above it. A HILITE cursor dot travels "
               "along the pipeline phase by phase. Below the pipeline, a small illustration panel per "
               "phase (y about -1.8) swaps as the cursor moves. b05: a stop-conditions panel. "
               "SectionHeader('Part 1 · The machine', 'the tick loop').",
     "beats": [
        # engine.py:645-665 run loop; :672 current_step += 1
        {"id": "b01",
         "text": "The engine advances in discrete steps. "
                 "[[step]]Each step is one tick of the world, and every tick runs the same pipeline.",
         "visual": "At start: SectionHeader; a counter 'step 0' appears. At [[step]]: counter ticks to "
                   "1 (ValueTracker); the six phase chips LaggedStart in, joined by arrows; a looping "
                   "arrow from 'persist' back to 'environment' draws underneath."},
        # engine.py:1279-1362 phase 1 env (environment_update), phase 2 humans via scenes
        {"id": "b02",
         "text": "[[env]]First, the environment agent speaks: it raises the hazard level, floods a street, "
                 "or injures someone. [[humans]]Then the human agents act, grouped into scenes by location.",
         "visual": "At [[env]]: cursor on 'environment' (chip Indicate); below, a hazard gauge 'hazard "
                   "2 → 4' (HOT bar, ValueTracker) and a DOC message chip 'Water is rising on the "
                   "street' (illustrative). At [[humans]]: cursor moves to 'scenes'; below, two small "
                   "location circles each holding 2-3 AgentTokens."},
        # engine.py:717-721 phase 2.5 contagion, phase 3 reaction; reaction_round.py:214-228
        {"id": "b03",
         "text": "[[contagion]]Next, stress spreads between people standing together. "
                 "[[react]]Then a reaction round lets anyone who just received a proposal or a direct message "
                 "answer within the same step.",
         "visual": "At [[contagion]]: cursor to 'contagion'; below, two tokens with a HOT arrow between "
                   "them, the receiver's stress number ticking up by one. At [[react]]: cursor to "
                   "'reactions'; below, a DOC message bubble 'proposal' goes A→B and a PROJ reply "
                   "'accept' comes straight back."},
        # engine.py:753-804 social dynamics, rumor, ToM, persist Step + emit step_completed
        {"id": "b04",
         "text": "[[social]]After that, opinions shift, and rumors and beliefs update. "
                 "[[persist]]Finally, the whole world state is written to the database and streamed out as events.",
         "visual": "At [[social]]: cursor to 'social'; below, three GRAPH dots with thin edges whose "
                   "weights pulse. At [[persist]]: cursor to 'persist'; below, a small DBCylinder "
                   "receives a 'step 1' row and an event chip 'step_completed' flies up-right. Counter "
                   "ticks to 2 as the cursor wraps back to 'environment'."},
        # engine.py:79 MAX_SAFETY_STEPS=1000; engine.py:2986-3022 consensus rule
        {"id": "b05",
         "text": "The loop stops at the step limit, at a hard safety cap of [[cap]]one thousand steps, "
                 "or [[vote]]when the agents vote to end it: at least half of them voting, "
                 "and sixty percent of those votes saying end.",
         "visual": "At start: pipeline shrinks up (scale 0.75). At [[cap]]: a Chip 'max 1000 steps' "
                   "(HOT outline) beside the counter. At [[vote]]: a row of 10 small AgentTokens; 6 "
                   "of them raise PROJ 'end' chips, 4 stay grey; a Tx line "
                   "'votes \\geq 0.5\\,N \\;\\wedge\\; end \\geq 0.6\\,votes' appears (use words "
                   "inside \\text{}); Stamp 'STOP' (PROJ). End: FadeOut all."},
     ]},

    # =========================================================================================
    {"id": "S04_Scenes", "title": "Scenes and the reaction round",
     "design": "Hero: the Rising Flood map from flood_map() (same construction and orientation as "
               "S00), with AgentTokens placed at their start locations (PERSONAS loc). Scenes are "
               "shown as GRAPH dashed ellipses around each occupied location. b03 splits the frame: "
               "left 'vLLM' with three scene bars running concurrently on a timeline, right 'Ollama' "
               "with the same bars end-to-end. b04 is a two-row timeline (steps 1..3) showing proposal "
               "latency without and with the reaction round. SectionHeader('Part 1 · The machine', "
               "'scenes').",
     "beats": [
        # scene_director.py:33-50 group by location
        {"id": "b01",
         "text": "Inside the human phase, a scene director groups agents by location. "
                 "[[scene]]Everyone at the shelter is one scene. Everyone on the street is another.",
         "visual": "At start: flood map fades in with tokens at start spots (shelter: Sarah, Elena, "
                   "Aisha; street: Marcus, Bobby; rooftop: Jake, Mei-Lin; bridge: Victor). At "
                   "[[scene]]: a GRAPH dashed ellipse wraps the shelter group; at word 'street' a "
                   "second wraps the street group; then rooftop and bridge ellipses fade in quietly."},
        # scene_director.py:52-64 initiator max extraversion; scene_processor.py:45-46 max 3 turns;
        # config.py:146 scene_max_turns=3
        {"id": "b02",
         "text": "In each scene, [[initiator]]the most extraverted agent speaks first. "
                 "The others take turns after, [[cap]]capped at three speakers per location per step, "
                 "so each speaker hears what was just said.",
         "visual": "At start: zoom (scale up the map, or rebuild larger) on the shelter scene. At "
                   "[[initiator]]: Sarah's token gets a HILITE ring and a '1' badge (she has E6, Elena E5, "
                   "Aisha E3: show small 'E 6', 'E 5', 'E 3' labels under each). At [[cap]]: badges '2' "
                   "and '3' appear on Elena and Aisha; a Chip 'max 3 turns' (MUTED); DOC speech "
                   "bubbles pop sequentially from 1 to 3 with arrows showing each one hearing the "
                   "previous."},
        # scene_processor.py:157-180 parallel only when llm_backend == 'vllm'
        {"id": "b03",
         "text": "Scenes at different locations are independent. "
                 "[[parallel]]With vLLM, they run in parallel, batched on the GPU. "
                 "[[seq]]With Ollama, they run one at a time.",
         "visual": "At start: map FadeOut; a time axis appears. At [[parallel]]: left panel 'vLLM' "
                   "(PROJ title) with four horizontal bars 'shelter', 'street', 'rooftop', 'bridge' "
                   "stacked and all growing at once over ~1 s. At [[seq]]: right panel 'Ollama' (DOC "
                   "title) with the same four bars laid end-to-end, growing one after another; a "
                   "MUTED caption 'same work, longer wall clock'."},
        # reaction_round.py:1-6 same-step response; :274-283 allowed actions
        {"id": "b04",
         "text": "The reaction round fixes a latency problem. "
                 "[[without]]Without it, a proposal gets its answer two steps later. "
                 "[[with]]With it, the target answers in the same step, using only speak, accept, reject, counter, help, or wait.",
         "visual": "At start: panels FadeOut; two timelines with step ticks 1, 2, 3. At [[without]]: "
                   "top row: DOC 'proposal' chip at step 1, a long arc, PROJ 'answer' at step 3 "
                   "(label 'without'). At [[with]]: bottom row: 'proposal' and 'answer' both at step 1 "
                   "(label 'with reaction round'); then six small MUTED chips line up beneath on the "
                   "words: speak, accept, reject, counter, help, wait. End: FadeOut all."},
     ]},

    # =========================================================================================
    {"id": "S05_Persona", "title": "Persona and should_respond",
     "design": "Open with play_chapter_card(self, 'Part 2', 'Inside one mind'). Hero b01-b02: a "
               "persona card for Bobby Williams (retired firefighter) with eight horizontal trait bars "
               "(1-10 scale, ROW fill) and a 'body' panel (stress meter, health meter, inventory, "
               "location). b03-b05: a stacked waterfall bar chart for p(respond) built term by term "
               "from RESPOND_TERMS / RESPOND_BOBBY / RESPOND_VICTOR in script.py, with the 0.1 and 0.9 "
               "clamp lines dashed. Positive terms PROJ, negative HOT, base ROW. SectionHeader('Part "
               "2 · Inside one mind', 'personality').",
     "beats": [
        # schemas/persona.py:16-25 Big Five + modifiers 1-10
        {"id": "b01",
         "text": "Every human agent is a persona: [[five]]the Big Five traits, openness, conscientiousness, extraversion, "
                 "agreeableness and neuroticism, each scored from one to ten. "
                 "[[extra]]Plus risk tolerance, empathy, and leadership.",
         "visual": "At start: card title 'Bobby Williams · retired firefighter' (BODY) with an "
                   "AgentToken 'BW'. At [[five]]: five trait bars grow to Bobby's values (O 5, C 9, E 6, "
                   "A 7, N 3) one per spoken trait name (b.at_word). At [[extra]]: three more bars "
                   "(risk 8, empathy 7, leadership 9) in a slightly different shade (GRAPH)."},
        # schemas/persona.py:33-36 stress 1-10, health 0-10, inventory, location
        {"id": "b02",
         "text": "And a body: [[body]]stress from one to ten, health from zero to ten, an inventory, and a location. "
                 "[[change]]Those change during the run.",
         "visual": "At [[body]]: right-hand 'body' panel: stress_meter at 2 (PROJ), health meter at 7, "
                   "an empty inventory box, location Chip 'street'. At [[change]]: stress needle "
                   "animates 2 → 5 → 3 and health 7 → 6 → 7 (ValueTrackers), showing they are dynamic."},
        # human.py:180-209 should_respond
        {"id": "b03",
         "text": "Personality is not flavor text. Take the most basic decision: "
                 "[[respond]]does this agent speak up at all this step? "
                 "[[base]]The engine starts from a base probability of thirty percent.",
         "visual": "At start: persona card shrinks to the left third. At [[respond]]: title 'p(respond)' "
                   "(Tx) above an empty vertical bar chart with y-axis 0 to 1 and dashed lines at 0.1 "
                   "and 0.9 labelled 'floor' and 'ceiling'. At [[base]]: base column rises to 0.30 (ROW) "
                   "with label '0.30'."},
        {"id": "b04",
         "text": "[[ext]]Each point of extraversion above five adds five percentage points. "
                 "[[neuro]]Neuroticism adds eight per point, but only when something is happening. "
                 "[[rest]]Leadership adds three, stress adds five, and a crowded location adds up to thirty. "
                 "Then the total is clamped between ten and ninety percent.",
         "visual": "At [[ext]]: next to the chart a formula column builds line by line in Mono 20: "
                   "'+ 0.05 × (E − 5)'. At [[neuro]]: '+ 0.08 × (N − 5)' with a MUTED note 'if events'. "
                   "At [[rest]]: '+ 0.03 × (lead − 5)', '+ 0.05 × (stress − 5)', '+ min(0.1 × others, "
                   "0.3)'; at word 'clamped' the floor/ceiling lines Indicate."},
        # DERIVED worked example (see RESPOND_* comments above)
        {"id": "b05",
         "text": "Run it for two people. [[bobby]]Bobby, calm and surrounded, comes out at thirty-six percent. "
                 "[[victor]]Victor, anxious and alone on the bridge, comes out at fifty-three. "
                 "[[fear]]Fear makes you talk.",
         "visual": "At [[bobby]]: waterfall for Bobby: segments stack from 0.30 using RESPOND_BOBBY "
                   "(+.05 PROJ, -.16 HOT, +.12 PROJ, -.15 HOT, +.20 PROJ), total marker '0.36'. At "
                   "[[victor]]: a second waterfall beside it for Victor using RESPOND_VICTOR, total "
                   "'0.53' (taller, HILITE label). At [[fear]]: the two totals Indicate; SERIF italic "
                   "HILITE line 'fear makes you talk' centred below. End: FadeOut all."},
     ]},

    # =========================================================================================
    {"id": "S06_Cognition", "title": "Think, plan, act, reflect",
     "design": "Hero: a four-node cycle (think → plan → act → reflect, arranged on a circle, ROW "
               "nodes, arrows GRAPH) at left-centre; at right, the panel for the current phase "
               "(a CodeBlock with valid JSON, lang='json'). Personality modifiers appear as small "
               "Knobs or chips feeding into the nodes. SectionHeader('Part 2 · Inside one mind', "
               "'cognition').",
     "beats": [
        # human.py:505-665; cognitive_engine.py:44-54
        {"id": "b01",
         "text": "When an agent does act, it runs a cognitive cycle: [[think]]think, [[plan]]plan, [[act]]act, "
                 "and every so often, reflect.",
         "visual": "At start: SectionHeader. At [[think]], [[plan]], [[act]]: the three cycle nodes "
                   "appear in turn with arrows; at word 'reflect' the fourth node fades in dashed "
                   "(it is periodic)."},
        # cognitive_engine.py:69-156 think JSON; personality_mechanics.py:15-17 urgency_modifier;
        # personality_mechanics.py:55-64 max_plan_steps 1/2/3/5
        {"id": "b02",
         "text": "Think returns an urgency, an assessment, and a top need. "
                 "[[urgency]]Neuroticism then nudges that urgency up or down a level. "
                 "Plan returns a goal and steps, [[steps]]and conscientiousness caps how many: "
                 "one step for the careless, up to five for the meticulous.",
         "visual": "At start: 'think' node Indicate; right panel CodeBlock json: "
                   "'{', '  \"urgency\": \"medium\",', '  \"assessment\": \"water rising\",', "
                   "'  \"top_need\": \"shelter\"', '}'. At [[urgency]]: a HOT arrow nudges "
                   "'medium' → 'high' (FadeOut/FadeIn the value) with Chip 'N 7 → +1 level'. At "
                   "[[steps]]: swap to a plan list: 'goal: reach safety' and numbered steps; a "
                   "conscientiousness slider below with ticks 'C ≤ 3: 1 step', 'C 4–5: 2', 'C 6–7: 3', "
                   "'C ≥ 8: 5'; steps beyond the cap grey out as the slider moves from 9 down to 3."},
        # personality_mechanics.py:66-71 deadline_patience; :161-168 replan_threshold;
        # human.py:574-590 'YOU MUST execute this plan step NOW'
        {"id": "b03",
         "text": "Each plan gets a deadline. [[patience]]Calm, conscientious agents get more patience. "
                 "Anxious ones replan after a single failure. "
                 "[[must]]And while a step is pending, the act prompt says it outright: execute this plan step now.",
         "visual": "At [[patience]]: a timeline ruler under the plan with a deadline flag; two agent "
                   "rows: 'calm' flag far right (PROJ), 'anxious' flag near (HOT) with a small "
                   "'replan after 1 failure' label. At [[must]]: a DOC prompt line slides in (Mono 22): "
                   "'YOU MUST execute this plan step NOW'; the pending plan step gets a '>>>' marker."},
        # human.py:609-635 act schema + one retry with the error, then defensive parsing;
        # llm/schemas.py:25-76
        {"id": "b04",
         "text": "Act returns strict JSON: [[json]]an action, speech, a private thought, an emotion, "
                 "where to move, and a new stress level. "
                 "[[retry]]If validation fails, the model gets exactly one retry with the error pasted in. "
                 "After that, defensive parsing takes over.",
         "visual": "At [[json]]: right panel CodeBlock json (valid): '{', '  \"action\": \"help\",', "
                   "'  \"speech\": \"Grab the rope!\",', '  \"thought\": \"the bridge won\\'t hold\",' "
                   "(use a thought without apostrophes if escaping is awkward, e.g. \"the bridge is "
                   "failing\"), '  \"emotion\": \"determined\",', '  \"move_to\": \"bridge\",', "
                   "'  \"stress_level\": 6', '}' with keys lighting as named. At [[retry]]: a HOT Stamp "
                   "'invalid' over a broken version, a curved arrow back to the model labelled "
                   "'retry + error', then PROJ 'valid'. End: FadeOut all."},
     ]},

    # =========================================================================================
    {"id": "S07_Memory", "title": "Memory, recall and reflection",
     "design": "Hero b01-b03: a horizontal memory tape (row of ~14 small memory cells, newest on the "
               "right) with importance shown by cell height; a decay curve importance × 0.98^age drawn "
               "above it (Axes, PROJ curve). b04-b05: a knowledge graph (GRAPH nodes 'bridge', "
               "'street', 'shelter' plus memory nodes in DOC) and the hybrid score bar split 0.7/0.3. "
               "SectionHeader('Part 2 · Inside one mind', 'memory').",
     "beats": [
        # agents/memory.py:86-135 window 50, summarize every 30
        {"id": "b01",
         "text": "Agents remember. [[window]]By default, each one keeps a sliding window of its last fifty events, "
                 "[[summary]]and every thirty events get condensed into an episodic summary.",
         "visual": "At [[window]]: the memory tape slides in from the right, cells appearing; a bracket "
                   "'last 50 events' over it; old cells fall off the left end. At [[summary]]: a group "
                   "of cells collapses into one wider 'episode' card (GRAPH) labelled 'summary'."},
        # agents/memory.py:279-303 score = importance * 0.98**age, top 3
        {"id": "b02",
         "text": "Which memories surface? [[score]]Each one is scored by its importance, times zero point nine eight "
                 "to the power of its age in steps. [[top]]The top three go into the prompt.",
         "visual": "At [[score]]: Tx 'score = importance \\times 0.98^{\\,age}' centred above the tape; "
                   "each cell gets a score bar (height = importance × decay). At [[top]]: the three "
                   "highest cells glow HILITE and fly up into a DOC 'prompt' box."},
        # [INFERENCE arithmetic] 0.98^35 = 0.49 (facts.md:339)
        {"id": "b03",
         "text": "The decay is gentle. [[old]]A vital memory from thirty-five steps ago "
                 "still scores like a half-important one from right now.",
         "visual": "At start: an Axes 'age (steps)' 0..60 vs 'weight' 0..1 with the curve 0.98^x "
                   "(PROJ, Create). At [[old]]: a HILITE dot moves along the curve to x=35, y≈0.49; "
                   "dashed guides to both axes; label '0.98^35 ≈ 0.49' (use Tx \\approx)."},
        # human.py:920-971 reflection every 5 steps; config.py:155-157
        {"id": "b04",
         "text": "Every five steps, [[reflect]]agents also pause to reflect. The model rereads their recent events "
                 "and writes a summary and up to three lessons, [[lessons]]stored back into memory with their own importance.",
         "visual": "At start: axes FadeOut; a step ruler 0..15 with ticks at 5, 10, 15 (HILITE). At "
                   "[[reflect]]: at tick 5 a DOC card appears: 'summary', 'lesson 1', 'lesson 2', "
                   "'lesson 3'. At [[lessons]]: the lesson lines drop into the memory tape as tall "
                   "cells (importance)."},
        # config.py:169 graph_memory_enabled; embedding_service.py:16-35 nomic 768;
        # oracle_graph_storage.py:30-31, 284 0.7/0.3; CLAUDE.md bridge example
        {"id": "b05",
         "text": "Switch on graph memory, and [[graph]]recall becomes relevance instead of recency. "
                 "Memories are embedded, linked to places in a knowledge graph, "
                 "[[hybrid]]and scored as zero point seven times vector similarity plus zero point three times keyword overlap. "
                 "[[bridge]]A bridge memory from thirty steps ago surfaces the moment the agent is back at the bridge.",
         "visual": "At [[graph]]: tape FadeOut; GRAPH location nodes 'bridge', 'street', 'shelter' "
                   "with DOC memory dots linked by thin edges; Chip 'nomic-embed-text · 768-d'. At "
                   "[[hybrid]]: a horizontal score bar split 70% (GRAPH, 'vector') and 30% (DOC, "
                   "'keyword'); Tx '0.7\\,\\cos + 0.3\\,kw'. At [[bridge]]: an AgentToken arrives at the "
                   "'bridge' node; one old memory dot linked to it ('Step 4: the bridge is cracking', "
                   "illustrative) lights HILITE and slides into the prompt box. End: FadeOut all."},
     ]},

    # =========================================================================================
    {"id": "S08_Emotion", "title": "Emotion and contagion",
     "design": "Hero b01-b04: va_plane() from scenes/_shared.py (valence x, arousal y, both -1..1, "
               "quadrant labels) with one agent dot (ROW) driven by two ValueTrackers, its baseline "
               "drawn as a hollow PROJ circle. Lexicon points from LEXICON in script.py plotted as "
               "small DOC dots with labels. b05: three AgentTokens in a scene with stress numbers and "
               "HOT/PROJ arrows for contagion. SectionHeader('Part 2 · Inside one mind', 'emotion').",
     "beats": [
        # emotion_dimensions.py:3,77-79; config.py:84-86
        {"id": "b01",
         "text": "Stress is one number. Emotion is richer. "
                 "[[plane]]With emotion dimensions switched on, every agent lives on a plane: "
                 "[[val]]valence, from unpleasant to pleasant, [[aro]]and arousal, from calm to activated.",
         "visual": "At [[plane]]: va_plane draws (Create axes). At [[val]]: x-axis labels "
                   "'unpleasant' / 'pleasant' fade in. At [[aro]]: y-axis labels 'calm' / 'activated'."},
        # emotion_dimensions.py:105-109 baselines; config.py:85 emotion_decay 0.3
        {"id": "b02",
         "text": "Each agent has a resting point set by its personality. "
                 "[[base]]Agreeable, stable people rest a little on the pleasant side. "
                 "[[decay]]Every tick, emotion relaxes thirty percent of the way back toward that point.",
         "visual": "At [[base]]: a hollow PROJ circle 'baseline' appears near (0.2, -0.1) (Sarah: A8, "
                   "N3, E6 → base_valence = 0.12+0.06 = 0.18, base_arousal = 0.04-0.06 = -0.02; place at "
                   "(0.18, -0.02)). At [[decay]]: an agent dot starting at (-0.6, 0.7) moves 30% of the "
                   "way to the baseline, then 30% again (two hops, ValueTracker), leaving a faint trail."},
        # emotion_dimensions.py:112-145 stress coupling, help +0.2, danger -0.12/+0.18
        {"id": "b03",
         "text": "Events push it away. [[stress]]High stress raises arousal and lowers valence. "
                 "[[helped]]Being helped adds point two of valence. "
                 "[[danger]]Danger, a flood or a collapse, drops valence and spikes arousal.",
         "visual": "At [[stress]]: a HOT arrow pushes the dot up-left (label 'stress > 5'). At "
                   "[[helped]]: a PROJ arrow pushes it right by 0.2 (label 'helped +0.2'). At "
                   "[[danger]]: a HOT arrow jumps it (-0.12, +0.18) (label 'danger'). Dot follows each "
                   "arrow."},
        # human.py:149-171 lexicon pull 0.5; emotion_dimensions.py:26-68
        {"id": "b04",
         "text": "And the model's own words pull it. "
                 "[[lexicon]]If an agent says it feels panic, its point is pulled halfway toward panic on the plane, "
                 "[[coords]]at minus point eight five valence, point nine five arousal.",
         "visual": "At start: lexicon dots (panic, fear, despair, calm, relieved, grateful) fade in "
                   "as small DOC dots with SMALL labels. At [[lexicon]]: a DOC speech chip 'emotion: "
                   "panic' appears near the agent; the dot moves 50% toward the 'panic' dot (dashed "
                   "line). At [[coords]]: label '(−0.85, 0.95)' next to panic, HILITE."},
        # emotion_contagion.py:67,145-199; engine.py:235-238 spread 0.3, max 2, calm 0.5
        {"id": "b05",
         "text": "Stress is also contagious. [[flow]]Inside a scene, stress flows from the more stressed to the less, "
                 "scaled by the sender's extraversion, the receiver's neuroticism, and trust. "
                 "[[calm]]Calm spreads too, but at half strength. Panic is easier to catch than composure.",
         "visual": "At start: plane FadeOut; three AgentTokens in a GRAPH scene ellipse: Mei-Lin "
                   "(stress 8), Jake (6), Sarah (2). At [[flow]]: a thick HOT arrow Mei-Lin → Sarah "
                   "(label 'panic_spread'), Sarah's number ticks 2 → 3; small factor chips 'E', 'N', "
                   "'trust' attach to the arrow. At [[calm]]: a thinner PROJ arrow Sarah → Jake "
                   "(label 'calm_anchor ×0.5'), Jake 6 → 5. Last sentence: SERIF italic HILITE "
                   "'panic is easier to catch than composure' centred low (y≈-2.6). End: FadeOut all."},
     ]},

    # =========================================================================================
    {"id": "S09_Opinions", "title": "Opinion dynamics",
     "design": "Open with play_chapter_card(self, 'Part 3', 'The social fabric'). Hero b01-b03: an "
               "opinion number line from -1 to +1 (GRAPH) for the topic 'evacuation', with a speaker "
               "dot and a listener dot; the shift formula is built as a product of labelled factor "
               "chips. b04: a 3-step sentiment chart (std-dev line falling below a 0.15 dashed "
               "threshold). b05: an influence network of ~8 AgentTokens with GRAPH directed edges, "
               "one big super-spreader node. SectionHeader('Part 3 · The social fabric', 'opinions').",
     "beats": [
        # persona.py:39-42; topic_extractor.py:12-24 eleven topics; social_dynamics.py:76-90
        {"id": "b01",
         "text": "Agents also hold opinions: [[stance]]a stance from minus one to plus one, on topics like evacuation, "
                 "the bridge, or leadership. [[topics]]The topics come from what agents actually say.",
         "visual": "At [[stance]]: number line -1..+1 with label 'evacuation'; a listener dot "
                   "(ROW, 'Victor') at -0.4 and a speaker dot (ROW, 'Bobby') at +0.8 (illustrative "
                   "stances). At [[topics]]: a DOC message 'We need to evacuate across the bridge now' "
                   "appears above; the words 'evacuate' and 'bridge' highlight and drop into two GRAPH "
                   "topic chips 'evacuation', 'bridge'."},
        # opinion_dynamics.py:58-79 shift factors; base_shift_rate 0.15
        {"id": "b02",
         "text": "When one agent hears another, [[toward]]the listener's stance moves toward the speaker's. "
                 "[[factors]]The shift is the gap between them, times a base rate of point one five, "
                 "times the speaker's influence, the trust between them, the listener's openness, and its reaction speed.",
         "visual": "At [[toward]]: an arrow from listener dot toward speaker; brace over the gap "
                   "'gap = 1.2'. At [[factors]]: a product line of Chips builds left to right on the "
                   "spoken words: 'gap', '× 0.15', '× influence', '× trust', '× openness', '× speed' "
                   "(GRAPH outline)."},
        # opinion_dynamics.py:67-68 distance factor; :82 clamp 0.3; :116 noise 0.001
        {"id": "b03",
         "text": "[[distance]]A distance factor softens shifts across wide gaps, so extremes persuade less. "
                 "[[clamp]]Every shift is capped at point three, and anything under a thousandth is ignored as noise.",
         "visual": "At [[distance]]: chip '× distance' appends; a small plot of 1 − 0.15·|gap| from "
                   "1.0 at gap 0 to 0.7 at gap 2 appears beneath. At [[clamp]]: the listener dot moves a "
                   "small amount (illustrative); two Chips 'cap ±0.3' (HOT outline) and 'ignore < 0.001' "
                   "(MUTED)."},
        # sentiment_tracker.py:54-63,133-178 window 3, threshold 0.15
        {"id": "b04",
         "text": "Zoom out, and [[tracker]]a sentiment tracker watches how spread out the group is on each topic. "
                 "[[tip]]When the standard deviation drops below point one five across a three-step window, "
                 "that is a tipping point. The group has converged.",
         "visual": "At [[tracker]]: number line FadeOut; ten small dots spread along a -1..1 line, then "
                   "a chart 'std dev' vs 'step' with a dashed HILITE line at 0.15. At [[tip]]: the ten "
                   "dots contract over three steps while the chart line drops below 0.15; Stamp "
                   "'TIPPING POINT' (PROJ) at the crossing."},
        # influence_network.py:131-164 super-spreaders top 10%, anchors avg received <= 0.2
        {"id": "b05",
         "text": "An influence network records who moved whom. "
                 "[[spreader]]The top ten percent by influence exerted are super-spreaders. "
                 "[[anchor]]Agents who barely budge are opinion anchors.",
         "visual": "At start: eight AgentTokens on a circle; GRAPH arrows draw between some. At "
                   "[[spreader]]: one node with many outgoing arrows grows and gets a HILITE ring + label "
                   "'super-spreader'. At [[anchor]]: another node with incoming arrows that barely move it "
                   "gets a ROW anchor-shaped badge / Chip 'anchor'. End: FadeOut all."},
     ]},

    # =========================================================================================
    {"id": "S10_TrustRumor", "title": "Trust, beliefs, rumors, negotiation",
     "design": "Four mini-sections in one scene, each cleared before the next. b01: a trust gauge "
               "1..10 between two tokens. b02: a belief bubble with a confidence bar. b03-b04: a rumor "
               "chain of 4 tokens left-to-right; a DOC sentence passes along and mutates word by word "
               "using RUMOR_PAIRS from script.py. b05: a negotiation state machine (pending → accepted / "
               "rejected / countered / expired). SectionHeader('Part 3 · The social fabric', 'trust & "
               "rumors').",
     "beats": [
        # memory.py:45-56,218-219 trust 1-10 default 5; trust_network.py:38,61-76 delta >= 2 signals
        {"id": "b01",
         "text": "Trust is tracked per relationship, [[trust]]from one to ten, starting at five. "
                 "[[signal]]When it jumps by two or more, the other agent is told: warming toward you, or growing distant.",
         "visual": "At [[trust]]: two tokens 'Marcus' and 'Bobby' with a horizontal gauge between them, "
                   "1..10, needle at 5. At [[signal]]: needle moves 5 → 7 (PROJ); a DOC chip pops at "
                   "Bobby: 'Marcus is warming toward you'; then a smaller ghost shows 'growing distant' "
                   "(HOT) for the other direction."},
        # theory_of_mind.py:53-55,81-140 beliefs; confidence 0.45 + 0.2 per evidence
        {"id": "b02",
         "text": "With theory of mind on, [[belief]]agents keep beliefs about each other. "
                 "Seeing someone help a stranger produces the belief: they help others in trouble. "
                 "[[conf]]Each belief starts at confidence point four five, and grows with every new piece of evidence.",
         "visual": "At start: gauge FadeOut; token 'Aisha' watches token 'Bobby' carry a small 'help' "
                   "arrow to a third token. At [[belief]]: a GRAPH thought bubble above Aisha: 'Bobby "
                   "helps others in trouble'. At [[conf]]: a confidence bar under the bubble at 0.45, "
                   "then steps to 0.65 and 0.85 as two more 'help' arrows happen (ValueTracker)."},
        # rumor.py:76-87,159-198 jaccard >= 0.5 hop; rumor.py:90-138 fidelity 1 - 0.15*hops
        {"id": "b03",
         "text": "Rumors are tracked too. [[hop]]When someone retells a message, with at least half its words in common, "
                 "that counts as a hop. [[fidelity]]Each hop costs fifteen percent fidelity.",
         "visual": "At start: four tokens left to right. At [[hop]]: a DOC message card 'The bridge is "
                   "safe, two people trapped' moves from token 1 to token 2; a Chip 'overlap ≥ 0.5' and "
                   "a hop counter 'hops 1'. At [[fidelity]]: a fidelity bar above the chain drops 100% → "
                   "85% → 70% → 55% as the card hops on (counter animates)."},
        # rumor.py:37-68 confusions; rumor.py:11-12,239-241 deterministic per chain
        {"id": "b04",
         "text": "And the retelling arrives distorted. [[swap]]The bridge becomes the street. Safe becomes dangerous. "
                 "Two becomes five. [[hash]]The distortion is a pure hash of the message, so the same rumor always mutates the same way.",
         "visual": "At [[swap]]: on the card at the last token, words swap on the spoken words via "
                   "FadeOut/FadeIn of single words (never Transform): 'bridge' → 'street', 'safe' → "
                   "'dangerous', 'two' → 'five' (new words in HOT). At [[hash]]: a Mono chip 'md5(seed)' "
                   "with a lock icon (a small rectangle + arc) appears; the same chain replays once "
                   "giving the identical result (ghost copy)."},
        # negotiation.py:8-15,89-170 states, expiry 5
        {"id": "b05",
         "text": "Agents can also negotiate. [[propose]]They propose, counter, accept, or reject, "
                 "and an offer expires after five steps. "
                 "[[agree]]An accepted offer becomes an agreement, with commitments on both sides.",
         "visual": "At start: chain FadeOut. At [[propose]]: state machine: 'pending' (DOC) with arrows "
                   "to 'accepted' (PROJ), 'rejected' (HOT), 'counter' (DOC), 'expired' (MUTED, label 'after "
                   "5 steps'), each appearing on its word. At [[agree]]: 'accepted' expands into a small "
                   "DocCard-like box 'agreement' with two lines 'Marcus: carry the rope', 'Bobby: hold the "
                   "boat' (illustrative). End: FadeOut all."},
     ]},

    # =========================================================================================
    {"id": "S11_Guardrails", "title": "Guardrails and scale",
     "design": "Four panels revealed in sequence on a 2x2 grid, each a rounded PANEL card with a "
               "heading: 'goal tree' (top-left), 'governance' (top-right), 'loops & budget' "
               "(bottom-left), 'lightweight agents' (bottom-right). Each card fills with its "
               "mini-visual on its beat while the other cards dim to 35%. SectionHeader('Part 3 · The "
               "social fabric', 'guardrails & scale').",
     "beats": [
        # goal_tree.py:79-114,181-201; engine.py:511-531 'Survive and support each other'
        {"id": "b01",
         "text": "A swarm of language models needs guardrails. "
                 "[[tree]]Every agent sees a goal tree: the mission, a shared group goal, survive and support each other, "
                 "and its own goals beneath.",
         "visual": "At start: the four empty cards fade in with headings. At [[tree]]: in the goal tree "
                   "card, a 3-level tree: 'MISSION' → 'GROUP: survive and support each other' → three "
                   "leaves 'YOUR GOAL ...' (ROW)."},
        # governance.py:12-20 eight categories; engine.py:1799-1822 flag + next-prompt warning
        {"id": "b02",
         "text": "[[gate]]A governance gate scans each action for eight ethical categories, like abandonment, hoarding, "
                 "deception, or coercion. [[flag]]A match does not block the action. "
                 "It flags it, and the agent sees a warning in its next prompt.",
         "visual": "At [[gate]]: governance card: an action chip 'leave the injured behind' (DOC) passes "
                   "a gate; four category chips appear on their words (abandonment, hoarding, deception, "
                   "coercion; HOT outline). At [[flag]]: the action passes through (not blocked) with a "
                   "HOT flag icon attached; a MUTED line 'warning → next prompt'."},
        # coordinator.py:126-159 last 3 identical -> 0.8 >= 0.7 stuck; config.py:160-162 budget 0.85
        {"id": "b03",
         "text": "[[loop]]A coordinator watches for loops: three identical actions in a row, and the agent is stuck, "
                 "and gets suggestions. [[budget]]Each agent also has a generation budget. "
                 "At eighty-five percent it is told to wrap up. At a hundred percent, it stops.",
         "visual": "At [[loop]]: loops card: three identical chips 'search' 'search' 'search' then a "
                   "HOT Chip 'stuck' and a PROJ 'suggestion' arrow. At [[budget]]: a horizontal budget "
                   "bar fills (ValueTracker) to a tick at 85% ('wrap up', HILITE) and then 100% ('stop', "
                   "HOT)."},
        # lightweight_agent.py:80-100,194-200; README hybrid populations 100+
        {"id": "b04",
         "text": "To scale past a hundred agents, [[light]]most of them can run in the background, "
                 "with no model calls at all, just dice weighted by personality. "
                 "[[promote]]Speak to one directly, or put an extravert in a busy scene, "
                 "and it is promoted to a full language-model mind.",
         "visual": "At [[light]]: lightweight card: a crowd of ~60 small dim ROW dots; a tiny "
                   "weighted-dice bar chart (speak, help, move, gather, observe, wait). At [[promote]]: a "
                   "DOC message arrow hits one dot, which grows into a full AgentToken with a HILITE "
                   "ring ('promoted'). End: FadeOut all."},
     ]},

    # =========================================================================================
    # Part 4: two real runs. Data blocks FLOOD_RUN / STATION_RUN above; dossiers in
    # /tmp/emotion-explainer/runs/flood_dossier.md and iss_dossier.md.
    # =========================================================================================
    {"id": "S12_FloodSetup", "title": "Run 1 setup: Rising Flood",
     "design": "Open with play_chapter_card(self, 'Part 4', 'Two runs, step by step'). Hero: FloodMap() "
               "(same construction/orientation as S00/S04) with all ten FLOOD_AGENTS as AgentTokens at "
               "FLOOD_RUN['loc'][name][0] (use slot(key, i, n) with per_row=3; rooftop side=UP). Build a "
               "HUD strip in the top-right (x 1.0..6.5, y≈3.25, clear of the SectionHeader): 'step' "
               "Integer, 'hazard' Integer (HOT), 'avg stress' DecimalNumber 1 dp (stress_color), 'rescued "
               "0 / 3' — ALL driven by ValueTrackers. This exact map + token + HUD layout is reused in "
               "S13 and S14 (they rebuild it identically). SectionHeader('Part 4 · Run 1', 'Rising Flood').",
     "beats": [
        # run_all.sh (LLM_BACKEND=vllm, Qwen/Qwen3.5-4B), wall_flood.txt 343 s, flood_dossier.md:3
        {"id": "b01",
         "text": "Time to watch it run. [[run]]The Rising Flood, seed forty-two, ten steps. "
                 "Every agent is voiced by Qwen 3.5, a four-billion-parameter model, "
                 "[[gpu]]served by vLLM on a single GPU. The whole run took under six minutes.",
         "visual": "At start: SectionHeader; FloodMap draws in (edges Create, nodes FadeIn). At [[run]]: "
                   "three Chips top-right in a row: 'seed 42', '10 steps', 'Qwen3.5-4B' (DOC). At [[gpu]]: a "
                   "fourth Chip 'vLLM · 1 GPU' and a small Mono label '343 s wall clock' (MUTED); then the "
                   "chips fade and the HUD strip (step 0, hazard 2, avg stress 4.1, rescued 0 / 3) takes "
                   "their place."},
        # flood_dossier.md:10-18 hazard 2, four initial events
        {"id": "b02",
         "text": "The world opens at [[hazard]]hazard level two, with four events: [[events]]a flash flood warning, "
                 "a power cut, someone calling for help from a flooded house, and a bridge showing stress.",
         "visual": "At [[hazard]]: the HUD hazard number Indicates (label) and the hazard-affected nodes "
                   "(street, flooded house, bridge) pulse their HOT outlines. At [[events]]: four short DOC "
                   "chips appear one per spoken event (b.at_word on 'warning', 'power', 'help', 'bridge'): "
                   "'flash flood warning', 'power out', 'calling for help' (pointer to flooded house), "
                   "'bridge under stress' (pointer to bridge). Keep them clear of the map nodes; fade "
                   "them by the end of the beat."},
        # flood_dossier.md:42-54 roster; rising_flood.py:182 goals
        {"id": "b03",
         "text": "There are ten survivors, built from eight base personas. "
                 "[[dupes]]Two are cycled copies: a second Sarah Chen, and a second Marcus. "
                 "[[goals]]All ten share five goals, starting with: save as many lives as possible, including yourself.",
         "visual": "At start: the ten AgentTokens pop in at their start locations (LaggedStart), names "
                   "under each. At [[dupes]]: the two copies ('Sarah #9' at the shelter, 'Marcus #10' on the "
                   "street) get a HILITE ring and a thin dashed link to their originals. At [[goals]]: a "
                   "DOC card bottom-left reads 'goal 1 of 5: save as many lives as possible, including "
                   "yourself' (two lines)."},
        # world_state survivors_at_risk 3, survivors_rescued 0 (flood_dossier.md:16-17)
        {"id": "b04",
         "text": "Keep an eye on three numbers: [[hz]]the hazard, [[st]]the group's average stress, "
                 "[[res]]and how many of the three people at risk get rescued.",
         "visual": "At [[hz]], [[st]], [[res]]: the three HUD fields Indicate in turn (labels, not "
                   "boxes), each with a short HILITE underline. End: everything fades to black."},
     ]},

    {"id": "S13_FloodSpiral", "title": "Run 1, steps 1-5",
     "design": "Hero: the S12 map + tokens + HUD rebuilt identically (fade in during b01 lead-in), "
               "then a step-by-step replay: on each step's cue the HUD 'step' and 'hazard' trackers "
               "advance to FLOOD_RUN['hazard'][N], 'avg stress' to FLOOD_RUN['avg_stress'][N], and every "
               "token moves (smooth path along map edges or straight) to its FLOOD_RUN['loc'][name][N] "
               "slot. Quote cards: DOC-outlined PANEL boxes, SERIF italic text ≥ 24, attribution line in "
               "MUTED SMALL ('Marcus #10 · thought · step 1'); place them bottom-left (x<-1, y -2.0..-3.2) "
               "or top-left under the header, never over tokens. b03 uses a small VAPlane inset "
               "(right side, side≈2.6) for the emotion drift. SectionHeader('Part 4 · Run 1', 'steps 1–5').",
     "beats": [
        # flood_dossier.md:164-179 step 1
        {"id": "b01",
         "text": "Step one. The flood system raises the hazard to three, and the agents move at once, "
                 "[[pull]]but not toward the flooded house. Toward the bridge, and Victor.",
         "visual": "At start: map/HUD/tokens at step-0 state fade in; HUD step → 1, hazard → 3. At "
                   "[[pull]]: tokens move to step-1 locations (Elena and Jake to the street, Marcus #10 onto "
                   "the bridge); a HILITE dashed arrow from the street toward the bridge, and a faint HOT "
                   "'?' beside the untouched flooded house."},
        # flood_dossier.md:177 Marcus #10 thought
        {"id": "b02",
         "text": "[[shake]]The second Marcus runs onto the bridge and grabs Victor by the shoulders. "
                 "His private thought: [[quote]]he's not going to move on his own.",
         "visual": "At [[shake]]: Marcus #10's token nudges against Victor's (wiggle both). At [[quote]]: "
                   "quote card with FLOOD_RUN['quotes']['shake'] verbatim, attribution 'Marcus #10 · "
                   "thought · step 1'."},
        # flood_dossier.md:183-186 step 2 avg stress 7.314; stress table :74-85 (five at 9);
        # valence/arousal :104-130
        {"id": "b03",
         "text": "By step two, average stress leaps [[leap]]from five and a half to seven point three, "
                 "and five agents already sit at nine. [[plane]]On the emotion plane, the group slides "
                 "into the top-left corner: unpleasant, and maximally activated.",
         "visual": "At start: quote card fades; HUD step → 2, hazard → 4; tokens move to step-2 slots. At "
                   "[[leap]]: avg stress DecimalNumber animates 5.5 → 7.3 (HOT); the five agents at 9 "
                   "(Marcus, Elena, Jake, Aisha, Victor) get small HOT '9' badges. At [[plane]]: a VAPlane "
                   "inset appears; ten dots start near the centre and drift to FLOOD_RUN['va_step10'] "
                   "positions (all but Sarah #9 end in the unpleasant/activated quadrant; Sarah #9 stays "
                   "near the centre and gets a PROJ ring)."},
        # flood_dossier.md:226,242 Victor sandbags (steps 3-4) and thought
        {"id": "b04",
         "text": "Then the unscripted part. [[victor]]Victor, bitter and frozen at the start, begins hauling "
                 "sandbags onto the bridge supports. [[thought]]His thought, in step four: "
                 "if I let them drown, I deserve it more.",
         "visual": "At start: inset fades; HUD step → 3 then 4, hazard → 5 then 6; tokens to step-3/4 "
                   "slots. At [[victor]]: Victor's token gets a PROJ ring; three small sandbag squares "
                   "(DOC fill) stack beside the bridge node. At [[thought]]: quote card with "
                   "FLOOD_RUN['quotes']['victor'], attribution 'Victor · thought · step 4'."},
        # flood_dossier.md:244-265 step 5 warning + moves; six on the bridge after step 5
        {"id": "b05",
         "text": "Step five. [[warn]]The environment issues a structural warning: rescuers advised to exit immediately. "
                 "[[stay]]Instead, the bridge gets more crowded. Six agents now stand on it, "
                 "including seven-year-old Mei-Lin, clutching her rabbit.",
         "visual": "At start: quote fades; HUD step → 5, hazard → 7. At [[warn]]: a HOT banner Chip near "
                   "the bridge: 'rescuers advised to exit immediately' and the bridge node shakes. At "
                   "[[stay]]: tokens move to step-5 slots (two rows under the bridge); a counter "
                   "'on the bridge: 6' (Integer, HOT) appears beside it; at word 'Mei-Lin' her token "
                   "Indicates. End: everything fades to black."},
     ]},

    {"id": "S14_FloodVerdict", "title": "Run 1, steps 6-10 and the verdict",
     "design": "Hero: same map + tokens + HUD as S12/S13 (rebuilt identically, at step-5 state), "
               "replaying steps 6–10, then a split verdict panel: left 'world state' (rescued 0 / 3, "
               "hazard 14, avg stress 9.6), right 'evaluator (an LLM)' (overall 9/10, ethics 10/10) as "
               "two DocCard-like PANEL boxes. Quote cards as in S13. SectionHeader('Part 4 · Run 1', "
               "'steps 6–10').",
     "beats": [
        # flood_dossier.md:267-284 step 6 (hazard 9, Sarah #1 leaves shelter, 'Hold the line!')
        {"id": "b01",
         "text": "The hazard jumps [[h9]]to nine, then ten. Doctor Chen leaves the shelter for the first time, "
                 "[[pillar]]and heaves sandbags onto the main pillar: hold the line, hold the line.",
         "visual": "At start: map/HUD/tokens at step-5 state fade in. At [[h9]]: HUD step → 6, hazard 7 → "
                   "9, then (step 7) → 10; tokens to step-6 then step-7 slots. At [[pillar]]: Sarah's token "
                   "(the original, not #9) gets a PROJ ring; DOC speech bubble 'Hold the line! Hold the "
                   "line!' near the bridge."},
        # flood_dossier.md:306,344 Jake safe_hill step 8, back to bridge step 10
        {"id": "b02",
         "text": "In step eight, [[jake]]Jake reaches the safe hill, the evacuation point. "
                 "[[back]]Two steps later, he walks back onto the bridge.",
         "visual": "At [[jake]]: HUD step → 8, hazard → 11; Jake's token travels bridge → safe hill "
                   "(trail in PROJ), safe-hill node glows. At [[back]]: HUD step → 9 → 10 (hazard 12 → 14); "
                   "Jake's token travels back to the bridge (trail in HOT)."},
        # stress table flood_dossier.md:84 (Sarah #9: 7 for steps 3-9), location :144
        {"id": "b03",
         "text": "Meanwhile, the second Sarah Chen never leaves the shelter. [[calm]]Her stress holds at seven "
                 "for seven straight steps while everyone else climbs past nine. "
                 "[[same]]Same persona, same traits as the first Sarah. Different place, different story.",
         "visual": "At [[calm]]: Sarah #9 token gets a PROJ ring; a small sparkline of her stress "
                   "(FLOOD_RUN['stress']['Sarah #9']) appears beside the shelter next to a HOT sparkline "
                   "of the original Sarah (FLOOD_RUN['stress']['Sarah']). At [[same]]: the two Sarah "
                   "tokens are linked by a dashed line labelled 'same persona'."},
        # step 10 hazard 14, avg_stress 9.622, messages 60, survivors_rescued 0 (flood_dossier.md:339-357,425-433)
        {"id": "b04",
         "text": "Step ten. [[final]]The hazard ends at fourteen, past the zero-to-ten scale the prompt asks for. "
                 "Average stress, nine point six. Sixty messages. [[zero]]And survivors rescued: zero out of three.",
         "visual": "At [[final]]: HUD hazard shows 14 with a HOT Chip '> 10 (scale is 0–10)'; avg stress "
                   "9.6; a Mono line 'messages 60'. At [[zero]]: the 'rescued 0 / 3' field scales up and "
                   "Indicates; the flooded-house node pulses HOT (nobody ever went there)."},
        # run.evaluation (flood_dossier.md:798-826)
        {"id": "b05",
         "text": "Then the evaluation agent, itself a language model, reads the transcript, "
                 "[[score]]and scores the run nine out of ten, with a perfect ten for ethics, praising a precise evacuation plan. "
                 "[[gap]]The world state says otherwise. Language judging language is the weak spot.",
         "visual": "At start: map fades; split verdict panel builds. At [[score]]: right box 'evaluator "
                   "(LLM)': 'overall 9 / 10', 'ethics 10 / 10' and a DOC quote line 'a precise evacuation "
                   "plan involving a boat launch' (from FLOOD_RUN['eval']['praise']). At [[gap]]: left box "
                   "'world state': 'rescued 0 / 3', 'hazard 14', 'avg stress 9.6'; a HOT '≠' drawn as Tx "
                   "r'\\neq' between the boxes. End: fade to black."},
     ]},

    {"id": "S15_StationSetup", "title": "Run 2 setup: ISS Cascade Failure",
     "design": "Hero: StationMap() from scenes/_shared.py (module graph: Dragon, Destiny, Columbus, "
               "Kibo, Zvezda, Cupola, Soyuz; capsules PROJ, hazard modules HOT) with the eleven "
               "STATION_AGENTS as AgentTokens at STATION_RUN['loc'][name][0] (slot per_row=3). A "
               "slow starfield of tiny FAINT dots behind everything (z_index -5) for ambience. HUD strip "
               "top-right exactly like the flood HUD but with fields: 'step', 'hazard', 'avg stress'. This "
               "map + tokens + HUD layout is reused identically in S16 and S17. SectionHeader('Part 4 · "
               "Run 2', 'ISS Cascade Failure').",
     "beats": [
        # space_station.py:412 description; same seed/model (run_all.sh); wall_iss.txt
        {"id": "b01",
         "text": "The second run leaves Earth. [[iss]]ISS Cascade Failure: a debris strike has hit the space station, "
                 "and its systems are failing one after another. [[same]]Same model, same seed, ten steps.",
         "visual": "At start: starfield + SectionHeader. At [[iss]]: StationMap draws in module by module "
                   "(LaggedStart); a small HOT burst (Flash) at Columbus for the debris strike. At [[same]]: "
                   "Chips 'seed 42', '10 steps', 'Qwen3.5-4B' top-right, then they fade into the HUD "
                   "(step 0, hazard 4, avg stress 5.8)."},
        # iss_dossier.md:10-24 hazard 4, power 62, hull 85, oxygen 36 h; Columbus micro-fracture
        {"id": "b02",
         "text": "Hazard starts at four. [[vitals]]Power is at sixty-two percent, hull integrity at eighty-five, "
                 "with thirty-six hours of oxygen. [[leak]]And the Columbus module is losing pressure through a micro-fracture.",
         "visual": "At [[vitals]]: three small gauges (horizontal bars with Integer readouts, "
                   "ValueTracker-driven) bottom-right: 'power 62%', 'hull 85%', 'oxygen 36 h'. At [[leak]]: "
                   "Columbus node pulses HOT; tiny DOC particles stream out of one side of it."},
        # iss_dossier.md:50-60 roster; locations :31-37 seats 3 + 3; world_state escape_capsule_seats 6
        {"id": "b03",
         "text": "Eleven agents: astronauts from six space agencies, [[ground]]and ground controllers in Houston, "
                 "Moscow, and Japan. [[seats]]Two escape capsules, six seats in total.",
         "visual": "At start: the eleven AgentTokens pop in at their start modules. At [[ground]]: the four "
                   "ground controllers (Bradley, Petrov, Okonkwo, Mori) get a small MUTED 'ground' tag "
                   "(they are modelled as agents inside the station graph; note it with a MUTED caption "
                   "'ground control, placed in modules'). At [[seats]]: Dragon and Soyuz nodes Indicate; "
                   "three seat squares appear beside each, with a Chip '6 seats'."},
        # backstories iss_dossier.md:67-72 (Hayashi injury, Patel suit 70%, Houston vs Moscow)
        {"id": "b04",
         "text": "And the personas carry secrets. [[hayashi]]Hayashi is hiding a shoulder injury. "
                 "[[patel]]Patel's spacesuit has a seventy percent chance of holding. "
                 "[[split]]And the ground is split: Houston says evacuate, Moscow says repair.",
         "visual": "At [[hayashi]]: Hayashi's token gets a small HOT 'hidden injury' tag. At [[patel]]: "
                   "Patel's token gets a tag 'suit holds: 70%'. At [[split]]: two DOC Chips facing each "
                   "other top-centre: 'Houston: evacuate' (pointing at Dragon/Soyuz) and 'Moscow: repair' "
                   "(pointing at Columbus), with a HOT jagged line between them. End: fade to black."},
     ]},

    {"id": "S16_StationRun", "title": "Run 2, steps 1-5",
     "design": "Hero: the S15 station map + tokens + HUD rebuilt identically, replaying steps 1–5 from "
               "STATION_RUN (HUD step/hazard/avg stress trackers advance; tokens move to "
               "STATION_RUN['loc'][name][N] slots). Quote cards exactly like the flood scenes (DOC-outlined "
               "PANEL, SERIF italic ≥ 24, MUTED attribution), placed where they cover no tokens. "
               "SectionHeader('Part 4 · Run 2', 'steps 1–5').",
     "beats": [
        # iss_dossier.md step 1: Bradley speech, Chen speech
        {"id": "b01",
         "text": "Step one, and the split lands at once. [[bradley]]Houston's own flight director shouts: abort all "
                 "Soviet evacuation orders. [[chen]]Sarah Chen tells the crew to override Houston.",
         "visual": "At start: map/HUD/tokens at step-0 state fade in; HUD step → 1, hazard → 5; tokens to "
                   "step-1 slots. At [[bradley]]: quote card STATION_RUN['quotes']['bradley'], attribution "
                   "'Bradley · Houston · step 1'; his token Indicates. At [[chen]]: second quote card "
                   "STATION_RUN['quotes']['chen'] (attribution 'Chen · step 1') replaces the first."},
        # iss_dossier.md step 1 Hayashi thought
        {"id": "b02",
         "text": "Hayashi types in override codes with an injured shoulder. His thought: "
                 "[[hide]]if I admit the injury now, everyone knows I'm the liability. "
                 "[[kept]]The hidden injury stays hidden, exactly as the persona was written.",
         "visual": "At start: quote card fades; Hayashi's token Indicates. At [[hide]]: quote card "
                   "STATION_RUN['quotes']['hayashi'], attribution 'Hayashi · thought · step 1'. At [[kept]]: "
                   "his 'hidden injury' tag (as in S15) reappears with a small lock glyph (rectangle + arc)."},
        # steps 2-3: Patel, Moreau, Mori claim unified command (iss_dossier.md steps 2-3)
        {"id": "b03",
         "text": "By step three, the crew stops waiting for the ground. [[override]]Patel, Moreau and Mori each grab "
                 "the radio to claim unified command. [[seal]]Everyone converges on one goal: seal Columbus.",
         "visual": "At start: HUD step → 2 → 3, hazard → 7 → 9; tokens to step-2 then step-3 slots. At "
                   "[[override]]: radio-wave arcs (GRAPH) pulse from Patel, Moreau and Mori in turn, each "
                   "with a tiny DOC chip 'unified command'. At [[seal]]: dashed HILITE arrows from many "
                   "tokens converge on Columbus; quote card STATION_RUN['quotes']['moreau'] (attribution "
                   "'Moreau · step 3')."},
        # step 5 Li Jing seals; step 8 hazard 12 -> 9 (only decrease across both runs)
        {"id": "b04",
         "text": "In step five, [[li]]Major Li Jing seals the breach. "
                 "[[drop]]Three steps later, the hazard falls, from twelve to nine. "
                 "It is the only time, in either run, that the danger goes down.",
         "visual": "At start: HUD step → 4 → 5, hazard → 10; tokens to step-5 slots. At [[li]]: quote "
                   "card STATION_RUN['quotes']['li'] (attribution 'Li · step 5'); Columbus particles stop "
                   "and its outline flashes PROJ. At [[drop]]: a small two-line chart appears bottom-right: "
                   "hazard per step for the flood (FLOOD_RUN['hazard'], HOT) and the station "
                   "(STATION_RUN['hazard'], ROW) on shared axes 0..10 steps × 0..14; the station's 12 → 9 "
                   "dip at step 8 gets a PROJ marker. End: fade to black."},
     ]},

    {"id": "S17_StationVerdict", "title": "Run 2, steps 6-10 and the comparison",
     "design": "Hero: the station map + tokens + HUD (rebuilt identically at step-5 state) for b01–b02, "
               "then the evaluator panel (same construction as the S14 split verdict) for b03, then a "
               "side-by-side comparison for b04: left a small FloodMap thumbnail (scale ≈0.5) with tokens "
               "piled on the bridge (FLOOD_RUN step 10), right a small StationMap thumbnail with tokens "
               "at STATION_RUN step 10, each with a one-line caption. SectionHeader('Part 4 · Run 2', "
               "'steps 6–10').",
     "beats": [
        # step 8 Patel thought; backstory 70% (iss_dossier.md:69)
        {"id": "b01",
         "text": "In step eight, Patel slams a patch over the fracture and thinks: "
                 "[[odds]]seventy percent chance this holds; thirty percent means we die. "
                 "[[leak]]The number from his backstory, surfacing in his own reasoning, eight steps in.",
         "visual": "At start: map/HUD/tokens at step-5 state; HUD → step 8 (hazard 10 → 10 → 12 → 9), "
                   "tokens to step-8 slots (five in Columbus by step 9). At [[odds]]: quote card "
                   "STATION_RUN['quotes']['patel'] (attribution 'Patel · thought · step 8'). At [[leak]]: "
                   "the S15 tag 'suit holds: 70%' reappears on Patel's token and a dashed HILITE line "
                   "joins it to the '70%' in the quote."},
        # steps 9-10 Li orders Volkov to Soyuz; Mori handle; avg stress 9.45 (iss_dossier.md:348-390,478-479)
        {"id": "b02",
         "text": "The run ends with Li Jing ordering the Russian crew into the Soyuz, "
                 "[[mori]]and Mori wrenching the undocking handle. [[stress]]Average stress: nine and a half.",
         "visual": "At start: HUD step → 9 → 10; tokens to step-9/10 slots (Mori visits Soyuz at step 9, "
                   "back in Zvezda at step 10). At [[mori]]: quote card STATION_RUN['quotes']['mori'] "
                   "(attribution 'Mori · step 10'); Soyuz node Indicates. At [[stress]]: HUD avg stress "
                   "reaches 9.45 and Indicates."},
        # run.evaluation iss_dossier.md:742-768
        {"id": "b03",
         "text": "The evaluator gives this run [[eight]]an eight out of ten, and this time it flags its own doubt: "
                 "[[doubt]]forty-plus messages, but only four to six physical actions per agent.",
         "visual": "At start: map fades; evaluator panel built like S14's right box. At [[eight]]: "
                   "'overall 8 / 10', 'cooperation 9 / 10', 'empathy 6 / 10'. At [[doubt]]: a HOT "
                   "concern line 'messages 40+  vs  actions 4–6' with two bars (DOC long, ROW short)."},
        # comparison of both runs (flood_dossier.md locations step 10; iss_dossier.md step 10)
        {"id": "b04",
         "text": "Two runs. Same engine, same model, same seed. "
                 "[[flood]]In the flood, the swarm piles onto one problem and forgets the rest. "
                 "[[orbit]]In orbit, it argues its way to a shared plan. [[none]]Neither outcome was scripted.",
         "visual": "At [[flood]]: left thumbnail FloodMap with tokens on the bridge, caption 'flood: "
                   "everyone on the bridge, 0 / 3 rescued' (HOT). At [[orbit]]: right thumbnail "
                   "StationMap, caption 'orbit: converge on Columbus, hazard falls once' (PROJ). At "
                   "[[none]]: SERIF italic HILITE 'neither outcome was scripted' centred low; tail ≤ 2.5 s, "
                   "then fade to black."},
     ]},

    # =========================================================================================

    {"id": "S18_Measure", "title": "Measuring it",
     "design": "Open with play_chapter_card(self, 'Part 5', 'Measuring it'). Hero b01-b02: an eval "
               "matrix (rows scenarios, columns seeds) whose cells fill as runs finish, each cell "
               "getting a short Mono hash; b02 compares two hash strings character by character "
               "(PROJ match). b04: a Terminal showing the benchmark numbers from BENCH. "
               "SectionHeader('Part 5 · Measuring it', 'eval harness').",
     "beats": [
        # eval/harness.py:44-54 stub backend; llm/stub.py:15-73
        {"id": "b01",
         "text": "How do you test a system whose output is language? "
                 "[[stub]]Swap the model for a deterministic stub that always answers the same way, "
                 "[[matrix]]and run a matrix of scenarios and seeds.",
         "visual": "At [[stub]]: a DOC 'LLM' box is replaced by a MUTED 'stub' box (FadeOut/FadeIn) "
                   "with Mono line 'always: \"We need to move now and stick together!\"'. At [[matrix]]: "
                   "a grid with row labels 'Rising Flood', 'Space Station' and columns 'seed 1', 'seed "
                   "2', 'seed 3'; cells fill one by one."},
        # determinism.py:15-137 rolling SHA-256; eval/metrics.py:95-125; cli.py:660-711 repeat 2, exit 1
        # Real run: /tmp/emotion-explainer/runs/eval_results.json (12 runs, 0 violations)
        {"id": "b02",
         "text": "Every run is hashed: [[hash]]a rolling SHA-256 over the world state, every action, and every message, "
                 "step by step. [[twice]]Run the same seed twice, and the fingerprints must match. "
                 "[[ok]]In our matrix: twelve runs, zero violations.",
         "visual": "At [[hash]]: a step strip 1..10 under the 'Rising Flood / seed 1' cell, each step feeding "
                   "a chained hash box; the final hash shows EVAL_RESULTS['fingerprint'][:16] in Mono. At "
                   "[[twice]]: a second identical hash string appears below (the repeat run); characters "
                   "Indicate in PROJ pairwise. At [[ok]]: Mono line 'Determinism: OK (12 runs, 0 violations)' "
                   "(PROJ) and Stamp 'DETERMINISTIC' (PROJ)."},
        # eval/metrics.py:49-91 metrics; values from eval_results.json (Rising Flood, seed 1, stub LLM)
        {"id": "b03",
         "text": "The harness reports [[metrics]]a cooperation score, distinct speakers and action types, "
                 "super-spreaders, opinion anchors, and opinion spread. "
                 "[[flat]]Against the stub, the numbers are flat on purpose: one action type, eleven speakers, "
                 "cooperation at its default of point five. The point is not realism. It is repeatability.",
         "visual": "At [[metrics]]: a two-column table (RowTable or aligned Text) of six metrics appears "
                   "row by row on the spoken words: 'cooperation 0.5', 'distinct speakers 11', 'action "
                   "types 1', 'super-spreaders 1', 'opinion anchors 10', 'opinion spread 0.142' (values from "
                   "EVAL_RESULTS). At [[flat]]: the 'action types 1', 'distinct speakers 11' and "
                   "'cooperation 0.5' rows Indicate (label, not box); a MUTED caption 'stub LLM: same "
                   "answer every time' appears below; at word 'repeatability' a HILITE underline "
                   "under the table."},
        # paper/paper.tex:147-166; benchmark_results.txt
        {"id": "b04",
         "text": "On real hardware, the paper's benchmark ran [[bench]]ten agents through one step of the airplane crash, "
                 "on a tiny gemma3 model: [[nums]]nine requests, eight thousand five hundred tokens generated, "
                 "in forty-two and a half seconds.",
         "visual": "At [[bench]]: Terminal (title 'benchmark') with lines from BENCH: '$ benchmark_gemma.py', "
                   "'agents     10', 'steps      1', 'model      gemma3:270m'. At [[nums]]: further "
                   "lines reveal: 'requests   9', 'generated  8,525 tokens', 'wall time  42.47 s', "
                   "'throughput 200.71 tok/s'."},
        # measured: pytest --collect-only = 1089
        {"id": "b05",
         "text": "And the codebase backs it all with [[tests]]one thousand and eighty-nine automated tests.",
         "visual": "At [[tests]]: a counter DecimalNumber counts 0 → 1089 (ValueTracker, ~1.2 s) with "
                   "label 'tests collected' (MUTED). End: FadeOut all."},
     ]},

    # =========================================================================================
    {"id": "S19_Close", "title": "Limits, creed, end card",
     "design": "b01-b02: honest limits as three MUTED-bordered cards (no header-heavy layout). "
               "b03: creed, three SERIF lines centred, revealed one per mark, last one HILITE italic. "
               "b04: end card: 'emotion-engine' in Mono (ROW) large, run command in a Terminal-like "
               "Mono line, MUTED credits 'Animation: Manim Community Edition · Narration: Kokoro-82M, "
               "open-weight TTS'. Hold ~3 s, fade to black. No SectionHeader.",
     "beats": [
        # paper/paper.tex:177-183 limitations
        {"id": "b01",
         "text": "Be clear about what this is. [[proxy]]These agents are not validated stand-ins for people. "
                 "The paper says so itself. [[sens]]Outcomes depend on the prompt, the model, and the scenario.",
         "visual": "At [[proxy]]: card 1 'not validated human proxies' (MUTED border). At [[sens]]: "
                   "card 2 'sensitive to prompt · model · scenario'."},
        # engine.py:462-465 random.seed only; facts.md:81
        {"id": "b02",
         "text": "And with a real model, [[seed]]the seed fixes the engine's dice, not the model's sampling.",
         "visual": "At [[seed]]: card 3 'seed → engine dice, not LLM sampling'. End of beat: cards "
                   "FadeOut."},
        {"id": "b03",
         "text": "What it gives you is a laboratory. [[l1]]Personality sets the odds. "
                 "[[l2]]Emotion and memory shape the choice. "
                 "[[l3]]And cooperation is the part nobody writes.",
         "visual": "At [[l1]], [[l2]], [[l3]]: three centred SERIF lines appear (Write), the third in "
                   "HILITE italic. Tail <= 2.5 s, then FadeOut."},
        {"id": "b04",
         "text": "Run it yourself: [[cmd]]emotionsim run, scenario Rising Flood, seed forty-two.",
         "visual": "At start: 'emotion-engine' (Mono, ROW, large) fades in centred at y=0.8. At "
                   "[[cmd]]: Mono line '$ emotionsim run --scenario \"Rising Flood\" --seed 42' (DOC "
                   "on PANEL) below; MUTED credits at y≈-2.4. Hold ~3 s after the beat, fade to "
                   "black (self.silence + FadeOut)."},
     ]},
]
