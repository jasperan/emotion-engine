"""Rising Flood example scenario with diverse personas - Enhanced for conversation system"""
from emotionsim.schemas.persona import Persona
from emotionsim.schemas.agent import AgentConfig
from emotionsim.schemas.scenario import WorldConfig, ScenarioCreate





def create_rising_flood_scenario(num_agents: int = 10) -> ScenarioCreate:
    """Create the Rising Flood example scenario with a specified number of human agents + 1 environment agent"""

    # Define diverse personas
    base_personas = [
        Persona(
            name="Dr. Sarah Chen",
            age=42,
            sex="female",
            occupation="ER Doctor",
            openness=6,
            conscientiousness=9,
            extraversion=6,
            agreeableness=8,
            neuroticism=3,
            risk_tolerance=7,
            empathy_level=9,
            leadership=8,
            backstory="Trauma surgeon with 15 years of experience. Has seen her share of disasters and stays calm under pressure. Recently lost her husband in an accident, which made her more empathetic but sometimes distant.",
            skills=["first_aid", "surgery", "triage", "leadership"],
            stress_level=2,
            health=10,
            location="shelter",
        ),
        Persona(
            name="Marcus Thompson",
            age=28,
            sex="male",
            occupation="Construction Worker",
            openness=4,
            conscientiousness=6,
            extraversion=8,
            agreeableness=4,
            neuroticism=5,
            risk_tolerance=9,
            empathy_level=5,
            leadership=6,
            backstory="Strong and practical, grew up in a rough neighborhood. Has a chip on his shoulder about being underestimated. Secretly has a soft spot for kids and elderly.",
            skills=["construction", "swimming", "heavy_lifting", "repair"],
            stress_level=3,
            health=10,
            location="street",
        ),
        Persona(
            name="Elena Rodriguez",
            age=67,
            sex="female",
            occupation="Retired Teacher",
            openness=7,
            conscientiousness=8,
            extraversion=5,
            agreeableness=9,
            neuroticism=4,
            risk_tolerance=3,
            empathy_level=9,
            leadership=5,
            backstory="Taught elementary school for 40 years. A pillar of her community, known for her wisdom and patience. Has arthritis that limits her mobility but sharp as a tack mentally.",
            skills=["teaching", "counseling", "conflict_resolution", "first_aid_basic"],
            stress_level=4,
            health=6,
            location="shelter",
        ),
        Persona(
            name="Jake Miller",
            age=16,
            sex="male",
            occupation="High School Student",
            openness=8,
            conscientiousness=4,
            extraversion=7,
            agreeableness=6,
            neuroticism=7,
            risk_tolerance=8,
            empathy_level=6,
            leadership=4,
            backstory="Junior varsity swimmer and gamer. Impulsive and sometimes reckless, but has a good heart. His parents are overseas and he was staying with neighbors when the flood hit.",
            skills=["swimming", "running", "tech_savvy", "social_media"],
            stress_level=6,
            health=10,
            location="rooftop",
        ),
        Persona(
            name="Aisha Patel",
            age=35,
            sex="female",
            occupation="Software Engineer",
            openness=7,
            conscientiousness=8,
            extraversion=3,
            agreeableness=6,
            neuroticism=5,
            risk_tolerance=4,
            empathy_level=6,
            leadership=5,
            backstory="Works remotely for a tech startup. Analytical and methodical in approach. Struggled with anxiety but learned coping mechanisms. Good at problem-solving under pressure.",
            skills=["programming", "problem_solving", "electronics", "data_analysis"],
            stress_level=4,
            health=9,
            location="shelter",
        ),
        Persona(
            name="Robert \"Bobby\" Williams",
            age=55,
            sex="male",
            occupation="Firefighter (Retired)",
            openness=5,
            conscientiousness=9,
            extraversion=6,
            agreeableness=7,
            neuroticism=3,
            risk_tolerance=8,
            empathy_level=7,
            leadership=9,
            backstory="30 years on the force, retired last year due to a back injury. Still has the instincts and training. Misses being on active duty and sometimes takes unnecessary risks.",
            skills=["rescue", "first_aid", "fire_safety", "leadership", "swimming"],
            stress_level=2,
            health=7,
            location="street",
        ),
        Persona(
            name="Mei-Lin Wu",
            age=8,
            sex="female",
            occupation="Elementary Student",
            openness=9,
            conscientiousness=5,
            extraversion=6,
            agreeableness=8,
            neuroticism=6,
            risk_tolerance=4,
            empathy_level=7,
            leadership=2,
            backstory="Bright and curious second-grader. Got separated from her mother in the chaos. Scared but trying to be brave. Has a stuffed rabbit she won't let go of.",
            skills=["hiding", "observation"],
            stress_level=8,
            health=10,
            inventory=["stuffed_rabbit"],
            location="rooftop",
        ),
        Persona(
            name="Victor Kozlov",
            age=45,
            sex="male",
            occupation="Unemployed (Former Accountant)",
            openness=3,
            conscientiousness=7,
            extraversion=4,
            agreeableness=3,
            neuroticism=8,
            risk_tolerance=2,
            empathy_level=4,
            leadership=3,
            backstory="Lost his job and apartment recently. Bitter about his circumstances. Struggles with depression but hiding it. May surprise everyone with hidden courage or disappoint with selfishness.",
            skills=["accounting", "planning", "organization"],
            stress_level=7,
            health=8,
            location="bridge",
        ),
    ]

    from emotionsim.scenarios.generator import PersonaGenerator
    personas = PersonaGenerator.generate_personas(base_personas, num_agents)

    # Create agent templates
    agent_templates = []

    # Add environment agent
    agent_templates.append(AgentConfig(
        name="Flood System",
        role="environment",
        environment_type="flood",
        model_id="gemma3",
        provider="ollama",
        goals=[
            "Simulate realistic flood progression",
            "Create meaningful survival challenges",
            "Generate events that force cooperation",
        ],
    ))

    # Add human agents with enhanced goals for conversation system
    for persona in personas:
        agent_templates.append(AgentConfig(
            name=persona.name,
            role="human",
            model_id="gemma3",
            provider="ollama",
            persona=persona,
            goals=[
                "Save as many lives as possible including yourself",
                "Help others reach safety",
                "Coordinate with others to share resources",
                "Find and rescue anyone in danger",
                "Make it to a safe location",
            ],
        ))

    # World configuration - enhanced with more locations for movement
    world_config = WorldConfig(
        name="Riverside District",
        description=f"A small urban district during a catastrophic flood event. {num_agents} survivors with diverse backgrounds must work together to save lives.",
        initial_state={
            "hazard_level": 2,
            "weather": "heavy_rain",
            "time_of_day": "evening",
            "temperature": "55°F",
            "city": "London",
            "country": "UK",
            "survivors_at_risk": 3,
            "survivors_rescued": 0,
            "locations": {
                "shelter": {
                    "description": "Emergency shelter in a community center. Relatively safe but crowded. Dr. Chen and Elena are organizing supplies.",
                    "nearby": ["street", "rooftop", "medical_station"],
                    "capacity": 50,
                    "current_occupants": 15,
                    "items": ["first_aid_kit", "flashlight", "water_bottles", "blankets", "radio"],
                    "hazard_affected": False,
                    "observations": [
                        "People are scared and looking for leadership",
                        "Supplies are running low",
                        "Someone should check on people at other locations",
                    ],
                },
                "street": {
                    "description": "Main street with rising floodwater. Dangerous but passable for now. Marcus and Bobby are here assessing the situation.",
                    "nearby": ["shelter", "bridge", "rooftop", "flooded_house"],
                    "water_level": 2,
                    "items": ["wooden_plank", "rope", "sandbags"],
                    "hazard_affected": True,
                    "observations": [
                        "Water is rising steadily",
                        "Someone might be trapped in a flooded house",
                        "The bridge looks unstable",
                    ],
                },
                "rooftop": {
                    "description": "Rooftop of a three-story building. Safe from water but exposed to the storm. Jake and Mei-Lin are stranded here.",
                    "nearby": ["shelter", "street"],
                    "items": ["tarp", "rope"],
                    "hazard_affected": False,
                    "observations": [
                        "Can see the whole district from here",
                        "Spotted movement near the bridge",
                        "The child seems scared",
                    ],
                },
                "bridge": {
                    "description": "Old stone bridge. Structurally damaged and unstable. Victor is here, seemingly paralyzed with fear.",
                    "nearby": ["street", "safe_hill"],
                    "structural_integrity": 60,
                    "items": [],
                    "hazard_affected": True,
                    "observations": [
                        "Bridge is creaking ominously",
                        "Could collapse at any moment",
                        "Someone needs to help Victor cross",
                    ],
                },
                "flooded_house": {
                    "description": "A partially flooded house. Someone is calling for help from the second floor.",
                    "nearby": ["street"],
                    "water_level": 4,
                    "items": [],
                    "hazard_affected": True,
                    "observations": [
                        "Elderly person trapped on second floor",
                        "Water still rising",
                        "Need a boat or strong swimmer",
                    ],
                    "trapped_survivor": True,
                },
                "medical_station": {
                    "description": "Makeshift medical station set up near the shelter. Dr. Chen can treat the injured here.",
                    "nearby": ["shelter"],
                    "items": ["medical_supplies", "stretcher", "medication"],
                    "hazard_affected": False,
                    "observations": [
                        "Several people need medical attention",
                        "Supplies are limited",
                    ],
                },
                "safe_hill": {
                    "description": "High ground overlooking the district. Completely safe from flooding. This is the evacuation point.",
                    "nearby": ["bridge"],
                    "items": ["emergency_supplies"],
                    "hazard_affected": False,
                    "observations": [
                        "Rescue helicopters might land here",
                        "Best vantage point to coordinate",
                    ],
                },
            },
            "potential_locations": {
                "drainage_tunnel": {
                    "description": "A storm drain tunnel running beneath the main street. Dark, partially flooded, but passable.",
                    "nearby": ["street", "safe_hill"],
                    "items": ["debris", "metal_grate"],
                    "hazard_affected": True,
                    "discovery_hints": ["tunnel", "drain", "underground", "sewer", "pipe"],
                },
                "abandoned_store": {
                    "description": "A boarded-up convenience store. Some supplies may still be inside.",
                    "nearby": ["street"],
                    "items": ["canned_food", "bottled_water", "flashlight_batteries"],
                    "hazard_affected": False,
                    "discovery_hints": ["store", "shop", "supplies", "food", "building"],
                },
                "church_tower": {
                    "description": "The bell tower of the old church. High ground with a view of the flood.",
                    "nearby": ["street", "rooftop"],
                    "items": ["bell_rope", "binoculars"],
                    "hazard_affected": False,
                    "discovery_hints": ["church", "tower", "bell", "high", "lookout", "view"],
                },
                "boat_shed": {
                    "description": "A small shed near the bridge where fishing boats are stored.",
                    "nearby": ["bridge"],
                    "items": ["rowboat", "oars", "life_vest"],
                    "hazard_affected": True,
                    "discovery_hints": ["boat", "shed", "raft", "canoe", "vessel", "dock"],
                },
            },
            "events": [
                "Flash flood warning issued for Riverside District",
                "Power is out across the area",
                "Someone is calling for help from a flooded house",
                "The old bridge is showing signs of stress",
            ],
            "resources": ["radio_emergency", "rescue_boats_incoming"],
        },
        dynamics={
            "intensity_growth": 0.15,
            "resource_spawn_rate": 0.1,
            "event_probability": 0.2,
            "water_rise_per_tick": 0.3,
            "bridge_deterioration": 0.05,
        },
        max_steps=100,
        tick_delay=1.0,
    )

    return ScenarioCreate(
        name=f"Rising Flood ({num_agents} agents)",
        description=f"A catastrophic flood threatens a small urban district. {num_agents} survivors with diverse backgrounds must work together to save as many lives as possible. Features multiple locations requiring coordination, trapped survivors to rescue, and a deteriorating bridge. Based on The Great Flood's Emotion Engine concept.",
        config=world_config,
        agent_templates=agent_templates,
    )


def get_rising_flood_config() -> dict:
    """Get the Rising Flood scenario configuration as a dictionary"""
    scenario = create_rising_flood_scenario()
    return {
        "name": scenario.name,
        "description": scenario.description,
        "config": scenario.config.model_dump(),
        "agent_templates": [t.model_dump() for t in scenario.agent_templates],
    }
