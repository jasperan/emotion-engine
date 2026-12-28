/* The Rising Flood scenario as the engine loads it:
   emotionsim/scenarios/rising_flood.py. test/parity.test.mjs compares every
   value below with the Python original. */

import type { Place } from "./engine.ts";

export interface Person {
  /** Position in the cast, which is also the number the engine puts in the name. */
  n: number;
  name: string;
  short: string;
  occupation: string;
  openness: number;
  conscientiousness: number;
  extraversion: number;
  agreeableness: number;
  neuroticism: number;
  risk_tolerance: number;
  empathy_level: number;
  leadership: number;
  stress_level: number;
  health: number;
  age: number;
  location: string;
}

function person(
  n: number,
  name: string,
  short: string,
  occupation: string,
  location: string,
  stress_level: number,
  age: number,
  health: number,
  [openness, conscientiousness, extraversion, agreeableness, neuroticism]: number[],
  [risk_tolerance, empathy_level, leadership]: number[],
): Person {
  return {
    n, name, short, occupation, location, stress_level, age, health,
    openness, conscientiousness, extraversion, agreeableness, neuroticism,
    risk_tolerance, empathy_level, leadership,
  };
}

/** The eight people written for the scenario. */
export const PEOPLE: Person[] = [
  person(1, "Dr. Sarah Chen", "Sarah", "ER Doctor", "shelter", 2, 40, 10, [6, 9, 6, 8, 3], [7, 9, 8]),
  person(2, "Marcus Thompson", "Marcus", "Construction Worker", "street", 3, 27, 10, [4, 6, 8, 4, 5], [9, 5, 6]),
  person(3, "Elena Rodriguez", "Elena", "Retired Teacher", "shelter", 4, 67, 6, [7, 8, 5, 9, 4], [3, 9, 5]),
  person(4, "Jake Miller", "Jake", "High School Student", "rooftop", 6, 17, 10, [8, 4, 7, 6, 7], [8, 6, 4]),
  person(5, "Aisha Patel", "Aisha", "Software Engineer", "shelter", 4, 37, 9, [7, 8, 3, 6, 5], [4, 6, 5]),
  person(6, 'Robert "Bobby" Williams', "Bobby", "Firefighter (Retired)", "street", 2, 53, 7, [5, 9, 6, 7, 3], [8, 7, 9]),
  person(7, "Mei-Lin Wu", "Mei-Lin", "Elementary Student", "rooftop", 8, 7, 10, [9, 5, 6, 8, 6], [4, 7, 2]),
  person(8, "Victor Kozlov", "Victor", "Unemployed (Former Accountant)", "bridge", 7, 45, 8, [3, 7, 4, 3, 8], [2, 4, 3]),
];

/** `run` has ten people: numbers 9 and 10 are copies of 1 and 2. `whatif` leaves the copies out. */
export const CAST: Person[] = [
  ...PEOPLE,
  { ...PEOPLE[0], n: 9, short: "Sarah (copy)", age: 43 },
  { ...PEOPLE[1], n: 10, short: "Marcus (copy)", age: 30 },
];

/** Who goes before whom in grounded mode: SimulationEngine.place_in_line for this cast. One line per
    seed from 1, one word per step from 1, one hexadecimal digit per person (a is number 10). */
export const TURN_ORDER: string[][] = [
  "98a6425137 87149a3625 289735164a 7395a81462 5a64173892 3a52479816 69a2417358 538417962a",
  "a962371458 89452136a7 768a953412 6394a15782 462a751893 42a5619873 975648a321 5472a89613",
  "43589a2671 8a16345297 5914376a28 49158326a7 925468137a 283451796a 45192678a3 97825a1643",
  "31a2874569 a948316275 3a62418975 54182397a6 a648729315 612a387954 3519642a78 932715a684",
  "316a897254 3486a72159 13a5769284 2851739a46 298a157643 158a739246 9183a76425 a426871539",
].map((line) => line.split(" "));

/** What there is to see at each place. Grounded mode leaves out every sentence that names somebody. */
export const SCENE: Record<string, Place> = {
  shelter: {
    about: "Emergency shelter in a community center. Relatively safe but crowded.",
    notices: ["People are scared and looking for leadership", "Supplies are running low", "Someone should check on people at other locations"],
    nearby: ["street", "rooftop", "medical_station"],
  },
  street: {
    about: "Main street with rising floodwater. Dangerous but passable for now.",
    notices: ["Water is rising steadily", "Someone might be trapped in a flooded house", "The bridge looks unstable"],
    nearby: ["shelter", "bridge", "rooftop", "flooded_house"],
  },
  rooftop: {
    about: "Rooftop of a three-story building. Safe from water but exposed to the storm.",
    notices: ["Can see the whole district from here", "Spotted movement near the bridge", "The child seems scared"],
    nearby: ["shelter", "street"],
  },
  bridge: {
    about: "Old stone bridge. Structurally damaged and unstable.",
    notices: ["Bridge is creaking ominously", "Could collapse at any moment"],
    nearby: ["street", "safe_hill"],
  },
  flooded_house: {
    about: "A partially flooded house. Someone is calling for help from the second floor.",
    notices: ["Elderly person trapped on second floor", "Water still rising", "Need a boat or strong swimmer"],
    nearby: ["street"],
  },
  medical_station: {
    about: "Makeshift medical station set up near the shelter.",
    notices: ["Several people need medical attention", "Supplies are limited"],
    nearby: ["shelter"],
  },
  safe_hill: {
    about: "High ground overlooking the district. Completely safe from flooding. This is the evacuation point.",
    notices: ["Rescue helicopters might land here", "Best vantage point to coordinate"],
    nearby: ["bridge"],
  },
};

export const PLACES = Object.keys(SCENE);

export const NEARBY: Record<string, string[]> = Object.fromEntries(PLACES.map((place) => [place, SCENE[place].nearby]));

/** Places the water has reached before the first step. */
export const DANGER = ["street", "bridge", "flooded_house"];

export function placeName(place: string): string {
  return place.replaceAll("_", " ");
}
