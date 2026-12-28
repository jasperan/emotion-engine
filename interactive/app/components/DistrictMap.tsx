import { NEARBY, PLACES, placeName, type Person } from "../lib/riverside.ts";
import { stressColor } from "./widgets/parts";

/* Where each place sits, in percent. The scenario only says which places are
   next to each other; the drawing is ours. */
const SPOTS: Record<string, [number, number]> = {
  medical_station: [14, 16],
  shelter: [36, 34],
  rooftop: [58, 9],
  street: [42, 64],
  flooded_house: [14, 82],
  bridge: [69, 71],
  safe_hill: [86, 34],
};

const PATHS = PLACES.flatMap((a) => NEARBY[a].filter((b) => a < b).map((b) => [a, b] as const));

export default function DistrictMap({ people, idle, danger, selected, onPerson, onPlace }: {
  people: Person[];
  /** People drawn hollow: they get no turn, or are out of sight. */
  idle?: Set<number>;
  /** Places drawn as in danger. */
  danger?: Set<string>;
  selected?: number;
  onPerson?: (n: number) => void;
  onPlace?: (place: string) => void;
}) {
  return (
    <div className="map">
      <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
        <path
          d="M 80 -5 C 72 22, 76 48, 70 70 C 64 92, 30 86, -5 96"
          fill="none"
          stroke="var(--water)"
          strokeWidth="44"
          vectorEffect="non-scaling-stroke"
        />
        {PATHS.map(([a, b]) => (
          <line
            key={a + b}
            x1={SPOTS[a][0]} y1={SPOTS[a][1]} x2={SPOTS[b][0]} y2={SPOTS[b][1]}
            stroke="var(--text-muted)"
            strokeWidth="1"
            vectorEffect="non-scaling-stroke"
          />
        ))}
      </svg>
      {PLACES.map((place) => {
        const here = people.filter((p) => p.location === place);
        const [left, top] = SPOTS[place];
        return (
          <div key={place} className="map-place" style={{ left: `${left}%`, top: `${top}%` }}>
            {onPlace ? (
              <button type="button" className="map-label" data-danger={danger?.has(place)} onClick={() => onPlace(place)}>
                <span className="sr-only">Move to </span>{placeName(place)}
                {danger?.has(place) && <span className="sr-only">, in danger</span>}
              </button>
            ) : (
              <span className="map-label">{placeName(place)}</span>
            )}
            {here.length > 0 && (
              <div className="map-people">
                {here.map((p) => {
                  const props = {
                    className: "dot",
                    style: { background: stressColor(p.stress_level) },
                    title: `${p.short}, stress ${p.stress_level}`,
                    "data-idle": idle?.has(p.n) ?? false,
                  };
                  return onPerson ? (
                    <button
                      key={p.n}
                      type="button"
                      {...props}
                      aria-pressed={selected === p.n}
                      aria-label={`${p.n}, ${p.short}`}
                      onClick={() => onPerson(p.n)}
                    >
                      {p.n}
                    </button>
                  ) : (
                    <span key={p.n} {...props}>{p.n}</span>
                  );
                })}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
