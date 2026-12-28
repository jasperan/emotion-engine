/* The Rising Flood scenario as the engine loads it:
   emotionsim/scenarios/rising_flood.py. test/parity.test.mjs compares every
   value below with the Python original. */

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
  location: string;
}

function person(
  n: number,
  name: string,
  short: string,
  occupation: string,
  location: string,
  stress_level: number,
  [openness, conscientiousness, extraversion, agreeableness, neuroticism]: number[],
  [risk_tolerance, empathy_level, leadership]: number[],
): Person {
  return {
    n, name, short, occupation, location, stress_level,
    openness, conscientiousness, extraversion, agreeableness, neuroticism,
    risk_tolerance, empathy_level, leadership,
  };
}

/** The eight people written for the scenario. */
export const PEOPLE: Person[] = [
  person(1, "Dr. Sarah Chen", "Sarah", "ER Doctor", "shelter", 2, [6, 9, 6, 8, 3], [7, 9, 8]),
  person(2, "Marcus Thompson", "Marcus", "Construction Worker", "street", 3, [4, 6, 8, 4, 5], [9, 5, 6]),
  person(3, "Elena Rodriguez", "Elena", "Retired Teacher", "shelter", 4, [7, 8, 5, 9, 4], [3, 9, 5]),
  person(4, "Jake Miller", "Jake", "High School Student", "rooftop", 6, [8, 4, 7, 6, 7], [8, 6, 4]),
  person(5, "Aisha Patel", "Aisha", "Software Engineer", "shelter", 4, [7, 8, 3, 6, 5], [4, 6, 5]),
  person(6, 'Robert "Bobby" Williams', "Bobby", "Firefighter (Retired)", "street", 2, [5, 9, 6, 7, 3], [8, 7, 9]),
  person(7, "Mei-Lin Wu", "Mei-Lin", "Elementary Student", "rooftop", 8, [9, 5, 6, 8, 6], [4, 7, 2]),
  person(8, "Victor Kozlov", "Victor", "Unemployed (Former Accountant)", "bridge", 7, [3, 7, 4, 3, 8], [2, 4, 3]),
];

/** The default run has ten people: numbers 9 and 10 are copies of 1 and 2. */
export const CAST: Person[] = [
  ...PEOPLE,
  { ...PEOPLE[0], n: 9, short: "Sarah (copy)" },
  { ...PEOPLE[1], n: 10, short: "Marcus (copy)" },
];

export const NEARBY: Record<string, string[]> = {
  shelter: ["street", "rooftop", "medical_station"],
  street: ["shelter", "bridge", "rooftop", "flooded_house"],
  rooftop: ["shelter", "street"],
  bridge: ["street", "safe_hill"],
  flooded_house: ["street"],
  medical_station: ["shelter"],
  safe_hill: ["bridge"],
};

export const PLACES = Object.keys(NEARBY);

export function placeName(place: string): string {
  return place.replaceAll("_", " ");
}
