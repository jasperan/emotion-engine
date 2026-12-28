"""Prints results from the real engine as JSON, for parity.test.mjs to compare."""
import asyncio
import json
import random
import re
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from emotionsim.agents.cognitive_engine import CognitiveEngine, CognitivePhase  # noqa: E402
from emotionsim.agents.grounded import character, condition, disaster, situation  # noqa: E402
from emotionsim.agents.human import HumanAgent  # noqa: E402
from emotionsim.agents.intent_memory import IntentMemory, Plan  # noqa: E402
from emotionsim.agents.lightweight_agent import LightweightAgent  # noqa: E402
from emotionsim.agents.personality_mechanics import PersonalityMechanics  # noqa: E402
from emotionsim.scenarios.rising_flood import create_rising_flood_scenario  # noqa: E402
from emotionsim.schemas.persona import Persona  # noqa: E402
from emotionsim.simulation.emotion_contagion import EmotionContagion  # noqa: E402
from emotionsim.simulation.engine import SimulationEngine  # noqa: E402
from emotionsim.simulation.opinion_dynamics import OpinionDynamics  # noqa: E402
from emotionsim.simulation.rumor import chain_id, distort_text  # noqa: E402
from emotionsim.simulation.scene_director import SceneDirector  # noqa: E402
from emotionsim.simulation.scene_processor import SceneProcessor  # noqa: E402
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
    """should_respond returns a draw < p; bisect the draw to recover p."""
    low, high = 0.0, 1.0
    for _ in range(50):
        mid = (low + high) / 2
        with patch("emotionsim.agents.human.run_random", return_value=SimpleNamespace(random=lambda: mid)):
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


def scene_order(people, seed, grounded):
    """The order in which the engine gives turns to people who are in one place."""
    order = []

    async def tick(agent_id, *_):
        order.append(int(agent_id))

    runtime = SimpleNamespace(
        agents={
            str(i): SimpleNamespace(role="human", name=str(i), persona=SimpleNamespace(**p), dynamic_state={})
            for i, p in enumerate(people)
        },
        scene_director=SceneDirector(), grounded=grounded, current_step=1, world_state={},
        _run_seed=seed, on_event=lambda *_: None,
        _tick_single_agent=tick, _update_agent_in_world_state=lambda agent_id: None,
    )
    runtime.place_in_line = lambda agent_id: SimulationEngine.place_in_line(runtime, agent_id)
    asyncio.run(SceneProcessor(runtime).run_single_scene("here", list(runtime.agents), [], [], []))
    return order


def line(names, seed, step=1):
    """Where the engine puts each of these people in the order of one step."""
    runtime = SimpleNamespace(
        _run_seed=seed, current_step=step, agents={str(i): SimpleNamespace(name=n) for i, n in enumerate(names)})
    return [SimulationEngine.place_in_line(runtime, str(i)) for i in range(len(names))]


def turn_orders(names):
    """The Rising Flood cast in the order of their turns, for seeds 1 to 5 and steps 1 to 8."""
    orders = []
    for seed in range(1, 6):
        orders.append([])
        for step in range(1, 9):
            places = line(names, seed, step)
            orders[-1].append("".join(f"{i + 1:x}" for i in sorted(range(len(names)), key=places.__getitem__)))
    return orders


def one_step(hazard, grounded, danger=True, items=()):
    """Health and stress added by one step in a place, for somebody at health 5 and stress 5."""
    person = SimpleNamespace(role="human", dynamic_state={"location": "here", "health": 5.0, "stress_level": 5})
    SimulationEngine._apply_location_health_effects(SimpleNamespace(
        grounded=grounded, agents={"a": person},
        world_state={"hazard_level": hazard, "locations": {"here": {"hazard_affected": danger, "items": list(items)}}},
    ))
    return person.dynamic_state["health"] - 5.0, person.dynamic_state["stress_level"] - 5


def environment_prompt(scenario):
    """What the environment reads in grounded mode while the whole cast is on the map."""
    world = {
        **scenario.config.initial_state, "current_step": 1,
        "agents": {str(i): t.persona.model_dump() for i, t in enumerate(scenario.agent_templates) if t.persona},
    }
    return disaster(SimpleNamespace(situation=scenario.description, told=[]), world)


def perceptions(scenario, rng):
    """What grounded people are told, with everybody and the water in random places."""
    personas = [t.persona for t in scenario.agent_templates if t.persona][:8]
    names = [re.sub(r" #\d+$", "", p.name) for p in personas]
    cases = []
    for _ in range(60):
        locations = json.loads(json.dumps(scenario.config.initial_state["locations"]))
        for place in locations.values():
            place["hazard_affected"] = rng.random() < 0.5
        people = {
            str(i): {
                "name": names[i], "role": "human", "location": rng.choice(list(locations)),
                "health": rng.randint(0, 10), "stress_level": rng.randint(1, 10),
            } for i in range(len(personas))
        }
        me, speaker = str(rng.randrange(8)), str(rng.randrange(8))
        heard_by = SimulationEngine._speak_nearby(
            SimpleNamespace(
                _agent_locations={i: p["location"] for i, p in people.items()}, current_step=1,
                world_state={"locations": locations},
                message_bus=SimpleNamespace(speak=lambda _who, _where, listeners, *_: listeners),
            ), speaker, "This way!")
        messages = [{"from_agent": "flood", "content": "The water rises."}]
        if me in heard_by:
            messages.append({
                "from_agent": speaker, "from_agent_name": names[int(speaker)],
                "location": people[speaker]["location"], "content": "This way!",
            })
        agent = SimpleNamespace(id=me, dynamic_state=people[me], grounded_history=[], grounded_plan="", _action_feedback=[])
        world = {
            "current_step": 1, "agents": people, "locations": locations,
            "_just_arrived": rng.random() < 0.3,
            "_cast": {str(i): f"{p.age}, {p.occupation.lower()}" for i, p in enumerate(personas)},
        }
        cases.append({
            "me": int(me), "led": world["_just_arrived"], "speaker": int(speaker), "people": list(people.values()),
            "danger": [name for name, place in locations.items() if place["hazard_affected"]],
            "text": situation(agent, world, messages),
        })
    return cases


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
            "character": character(persona, []),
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
        seed = rng.randint(1, 10_000)
        contagion.append({
            "people": people, "trust": trust, "after": after,
            "line": line([str(i) for i in range(size)], seed),
            "order": scene_order(people, seed, False), "grounded_order": scene_order(people, seed, True),
        })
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
        "danger": [k for k, v in scenario.config.initial_state["locations"].items() if v["hazard_affected"]],
        "conditions": [[condition({"health": h, "stress_level": s}) for s in range(1, 11)] for h in range(11)],
        "perceptions": perceptions(scenario, rng),
        "steps_in_danger": [[one_step(h, grounded) for h in range(11)] for grounded in (False, True)],
        "beside_first_aid": [one_step(5, grounded, danger=False, items=["first_aid_kit"]) for grounded in (False, True)],
        "turn_orders": turn_orders([t.name for t in scenario.agent_templates if t.role == "human"]),
        "environment": environment_prompt(scenario),
        "reply": normalize_reply(),
    }))


def normalize_reply():
    raw = {"action": "She runs.", "speech": "Go!", "thought": "Fear.", "emotion": "fear",
           "move_to": "safe_hill", "helps": "Elena", "stress_level": 7, "plan": "Cross.", "propose": "x"}
    return {"raw": raw, "out": HumanAgent(persona=Persona(name="P", age=30, sex="female", occupation="x"))._normalize_response(raw)}


main()
