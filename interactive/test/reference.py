"""Prints results from the real engine as JSON, for parity.test.mjs to compare."""
import json
import random
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from emotionsim.agents.base import Agent  # noqa: E402
from emotionsim.agents.cognitive_engine import CognitiveEngine, CognitivePhase  # noqa: E402
from emotionsim.agents.grounded import condition  # noqa: E402
from emotionsim.agents.human import HumanAgent  # noqa: E402
from emotionsim.agents.intent_memory import IntentMemory, Plan  # noqa: E402
from emotionsim.agents.lightweight_agent import LightweightAgent  # noqa: E402
from emotionsim.agents.personality_mechanics import PersonalityMechanics  # noqa: E402
from emotionsim.scenarios.rising_flood import create_rising_flood_scenario  # noqa: E402
from emotionsim.schemas.persona import Persona  # noqa: E402
from emotionsim.simulation.emotion_contagion import EmotionContagion  # noqa: E402
from emotionsim.simulation.opinion_dynamics import OpinionDynamics  # noqa: E402
from emotionsim.simulation.rumor import chain_id, distort_text  # noqa: E402
from emotionsim.simulation.scene_director import SceneDirector  # noqa: E402
from emotionsim.simulation.topic_extractor import estimate_stance, extract_topics  # noqa: E402

TRAITS = [
    "openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism",
    "risk_tolerance", "empathy_level", "leadership", "stress_level",
]
SENTENCES = [
    "The bridge is safe, take the two injured children north to the shelter",
    "Water is rising near the bridge, help the trapped children on the roof now",
    "We need to leave now and stick together!",
    "No, the flood is a risk. Follow me to high ground",
    "Bring food",
    "Someone said the doctor is still upstairs with many injured people waiting",
]


def respond_probability(agent, happened, others):
    """should_respond returns random() < p; bisect the draw to recover p."""
    low, high = 0.0, 1.0
    for _ in range(50):
        mid = (low + high) / 2
        with patch("emotionsim.agents.human.random.random", return_value=mid):
            low, high = (mid, high) if agent.should_respond(happened, happened, others) else (low, mid)
    return low


def cycle(persona, moves):
    engine, intent, rows = CognitiveEngine(persona), IntentMemory(), []
    length = engine.mechanics.max_plan_steps()
    for step, moved in enumerate(moves, 1):
        planned = CognitivePhase.PLAN in engine.determine_phases(intent, step)
        if planned:
            if intent.plan_deadline_exceeded(step):
                intent.complete_plan("abandoned", "Deadline exceeded")
            intent.set_plan(Plan(
                goal="g", steps=["s"] * length, current_step=0, created_at_step=step,
                success_criteria="", fallback=None, retry_count=0,
                deadline_step=step + engine.mechanics.deadline_patience(),
            ))
        plan = intent.current_plan
        engine.reflect(intent, ["move"] if moved else [], step)
        rows.append([planned, plan.current_step])
    return rows


def main():
    rng = random.Random(7)
    personas, contagion, opinions = [], [], []
    for _ in range(60):
        traits = {t: rng.randint(1, 10) for t in TRAITS}
        persona = Persona(name="P", age=30, sex="female", occupation="x", **traits)
        agent = HumanAgent(persona=persona)
        mechanics = PersonalityMechanics(persona)
        happened, others = rng.random() < 0.5, rng.randint(0, 5)
        moves = [rng.random() < 0.5 for _ in range(14)]
        personas.append({
            "traits": traits, "happened": happened, "others": others, "moves": moves,
            "respond": respond_probability(agent, happened, others),
            "prompt": agent.get_system_prompt(),
            "think": mechanics.think_prompt_additions(),
            "constraints": mechanics.plan_constraints_text(),
            "urgency": mechanics.urgency_modifier(),
            "patience": mechanics.deadline_patience(),
            "threshold": mechanics.replan_threshold(),
            "cycle": cycle(persona, moves),
            "weights": LightweightAgent("a", "P", persona)._compute_action_weights(
                ["x"] if happened else [], [{}] if others else []),
        })
    for _ in range(200):
        size, trust = rng.randint(2, 7), rng.randint(1, 10)
        people = [{t: rng.randint(1, 10) for t in ("extraversion", "neuroticism", "stress_level")} for _ in range(size)]
        agents = {
            str(i): SimpleNamespace(
                role="human", name=str(i), persona=SimpleNamespace(**p),
                dynamic_state={"stress_level": p["stress_level"]},
            ) for i, p in enumerate(people)
        }
        after = [p["stress_level"] for p in people]
        for event in EmotionContagion().propagate(list(agents), agents, trust_fn=lambda *_: trust):
            after[int(event.target_id)] = event.target_stress_after
        turns = [aid for aid in agents]
        first = SceneDirector().pick_initiator(turns, agents)
        contagion.append({"people": people, "trust": trust, "after": after, "first": int(first)})
        dials = {"influence": rng.random(), "bias": rng.random(), "speed": rng.random(), "trust": trust}
        listener, speaker = rng.uniform(-1, 1), rng.uniform(-1, 1)
        opinions.append({
            **dials, "listener": listener, "speaker": speaker,
            "shift": OpinionDynamics().compute_shift(
                listener, speaker, dials["bias"], dials["influence"], dials["speed"], (trust - 1) / 9.0),
        })
    scenario = create_rising_flood_scenario()
    print(json.dumps({
        "personas": personas,
        "contagion": contagion,
        "opinions": opinions,
        "sentences": [{
            "text": s, "topics": extract_topics(s), "stance": estimate_stance(s), "chain": chain_id(s),
            "hops": [[distort_text(s, h, chain_id(s), d) for h in range(8)] for d in (0.05, 0.15, 0.3)],
        } for s in SENTENCES],
        "cast": [t.persona.model_dump() for t in scenario.agent_templates if t.persona],
        "places": {k: v["nearby"] for k, v in scenario.config.initial_state["locations"].items()},
        "conditions": [condition({"stress_level": s}) for s in range(1, 11)],
        "reply": normalize_reply(),
    }))


def normalize_reply():
    raw = {"action": "She runs.", "speech": "Go!", "thought": "Fear.", "emotion": "fear",
           "move_to": "safe_hill", "helps": "Elena", "stress_level": 7, "propose": "x"}
    return {"raw": raw, "out": Agent._normalize_response(SimpleNamespace(dynamic_state={}), raw)}


main()
