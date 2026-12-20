"""Recurring visuals shared by several scenes (orchestrator-owned, READ-ONLY for scene agents).

Import after lib:  from lib import *  then  from scenes._shared import *

- AgentToken(initials, name=None, accent=ROW)   circle token for one agent (+ optional name label)
- StressMeter(value, height=1.6)                 vertical 1..10 meter driven by a ValueTracker
- FloodMap()                                     the Rising Flood location graph (S00, S04, S12, S13)
- TickPipeline()                                 the six-phase tick strip (S03, S13, ...)
- VAPlane(side=4.6)                              valence/arousal plane (S08, S13, ...)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib import *  # noqa: E402,F401,F403
from script import FLOOD_LOCATIONS, FLOOD_EDGES, STATION_LOCATIONS, STATION_EDGES, TICK_PHASES  # noqa: E402

__all__ = ["AgentToken", "StressMeter", "FloodMap", "StationMap", "RunBoard", "TickPipeline", "VAPlane",
           "stress_color"]


def stress_color(v: float):
    """Semantic colour of a stress value: <=3 calm (PROJ), 4-5 (DOC), >=6 (HOT)."""
    if v <= 3.5:
        return PROJ
    if v <= 5.5:
        return DOC
    return HOT


# ============================================================================ agent token
class AgentToken(VGroup):
    """A person in the simulation: circle with initials, optional name label underneath.

    AgentToken("MW", "Mei-Lin", accent=ROW). Attributes: circle, initials, name_mob (or None).
    Indicate the `initials` (or the whole token), never just `circle`.
    """

    def __init__(self, initials: str, name: str | None = None, accent=ROW, radius: float = 0.3,
                 name_size: float = SMALL):
        super().__init__()
        self.circle = Circle(radius=radius, stroke_color=accent, stroke_width=3,
                             fill_color=PANEL, fill_opacity=1.0)
        self.initials = T(initials, size=max(20, radius * 70), color=accent, weight=BOLD)
        if self.initials.width > radius * 1.4:
            self.initials.scale_to_fit_width(radius * 1.4)
        self.initials.move_to(self.circle)
        self.initials.set_z_index(2)
        self.add(self.circle, self.initials)
        self.name_mob = None
        if name:
            self.name_mob = T(name, size=name_size, color=MUTED)
            self.name_mob.next_to(self.circle, DOWN, buff=0.1)
            self.add(self.name_mob)


# ============================================================================ stress meter
class StressMeter(VGroup):
    """Vertical 1..10 stress meter. m = StressMeter(8); self.play(m.set_value(2), run_time=1).

    The fill height and colour follow `tracker` (stress_color), and a number sits on top.
    Attributes: tracker, frame, fill, number, caption.
    """

    def __init__(self, value: float = 1, height: float = 1.6, width: float = 0.24,
                 caption: str | None = "stress"):
        super().__init__()
        self.tracker = ValueTracker(value)
        self._h = height
        self.frame = RoundedRectangle(corner_radius=0.06, width=width, height=height,
                                      stroke_color=MUTED, stroke_width=2)
        ticks = VGroup(*[Line(LEFT * width * 0.25, RIGHT * width * 0.25, stroke_color=FAINT,
                              stroke_width=1.5).move_to(self.frame.get_bottom() + UP * height * k / 10)
                         for k in range(1, 10)])

        def _fill():
            v = max(0.0, min(10.0, self.tracker.get_value()))
            h = max(0.001, height * v / 10)
            r = Rectangle(width=width - 0.06, height=h, stroke_width=0,
                          fill_color=stress_color(v), fill_opacity=0.9)
            r.move_to(self.frame.get_bottom() + UP * (h / 2 + 0.0))
            return r

        self.fill = always_redraw(_fill)

        def _num():
            v = self.tracker.get_value()
            n = Integer(round(v), font_size=26, color=stress_color(v))
            n.next_to(self.frame, UP, buff=0.1)
            return n

        self.number = always_redraw(_num)
        self.add(self.frame, ticks, self.fill, self.number)
        self.caption = None
        if caption:
            self.caption = T(caption, size=20, color=MUTED).next_to(self.frame, DOWN, buff=0.1)
            self.add(self.caption)

    def set_value(self, v: float):
        return self.tracker.animate.set_value(v)


class _LocationGraph(VGroup):
    """Shared base for FloodMap / StationMap: boxed locations joined by edges.

    Attributes: nodes {key: VGroup(box, label)}, boxes {key}, labels {key}, edges {(a, b): Line},
    edge_group, node_group. Helpers: center(key), edge(a, b), slot(key, i, n, side, per_row).
    """

    def __init__(self, places, positions, edges, accents, label_size: float = 22):
        super().__init__()
        self.nodes, self.boxes, self.labels, self.edges = {}, {}, {}, {}
        for key, label in places.items():
            lab = T(label, size=label_size, color=INK)
            box = RoundedRectangle(corner_radius=0.14, width=lab.width + 0.45, height=0.62,
                                   stroke_color=accents[key], stroke_width=2.5,
                                   fill_color=PANEL, fill_opacity=1.0)
            x, y = positions[key]
            box.move_to([x, y, 0])
            lab.move_to(box).set_z_index(2)
            self.boxes[key], self.labels[key] = box, lab
            self.nodes[key] = VGroup(box, lab)
        edge_group = VGroup()
        for a, b in edges:
            ln = Line(self.boxes[a].get_center(), self.boxes[b].get_center(),
                      stroke_color=MUTED, stroke_width=2.5, stroke_opacity=0.8)
            ln.put_start_and_end_on(self._border_point(a, b), self._border_point(b, a))
            ln.set_z_index(-1)
            self.edges[(a, b)] = ln
            edge_group.add(ln)
        self.edge_group = edge_group
        self.node_group = VGroup(*self.nodes.values())
        self.add(edge_group, self.node_group)

    def _border_point(self, a, b):
        box = self.boxes[a]
        c, d = box.get_center(), self.boxes[b].get_center() - box.get_center()
        w, h = box.width / 2, box.height / 2
        if abs(d[0]) < 1e-6 and abs(d[1]) < 1e-6:
            return c
        t = min(w / abs(d[0]) if abs(d[0]) > 1e-6 else 1e9, h / abs(d[1]) if abs(d[1]) > 1e-6 else 1e9)
        return c + d * t

    def center(self, key):
        return self.boxes[key].get_center()

    def slot(self, key, i: int, n: int, side=DOWN, gap: float = 0.95, buff: float = 0.62,
             per_row: int = 3, row_gap: float = 0.9):
        """Position of the i-th of n tokens beside a location.

        Tokens fill rows of `per_row` (centred under/over the box); extra rows stack further away
        from the box. n <= per_row gives a single row (the original behaviour).
        """
        box = self.boxes[key]
        base = box.get_bottom() if np.allclose(side, DOWN) else box.get_top()
        row, col = divmod(i, per_row)
        in_row = min(per_row, n - row * per_row)
        off = (col - (in_row - 1) / 2) * gap
        return base + side * (buff + row * row_gap) + RIGHT * off

    def edge(self, a, b):
        return self.edges.get((a, b)) or self.edges.get((b, a))


_FLOOD_POS = {
    "medical_station": (-4.9, 0.9),
    "shelter": (-2.5, 0.9),
    "rooftop": (-0.5, 2.25),
    "street": (0.6, -0.15),
    "flooded_house": (3.2, -2.0),
    "bridge": (3.1, 0.7),
    "safe_hill": (5.25, 1.7),
}


class FloodMap(_LocationGraph):
    """Rising Flood location graph (emotionsim/scenarios/rising_flood.py:220-291).

    Same construction and orientation in every scene. Hazard-affected places (street, flooded
    house, bridge) have HOT outlines; safe hill is PROJ; the rest ROW.
    """

    def __init__(self, label_size: float = 22):
        places = {k: lab for k, (lab, _hz) in FLOOD_LOCATIONS.items()}
        accents = {k: (HOT if hz else (PROJ if k == "safe_hill" else ROW))
                   for k, (_lab, hz) in FLOOD_LOCATIONS.items()}
        super().__init__(places, _FLOOD_POS, FLOOD_EDGES, accents, label_size)


_STATION_POS = {
    "crew_dragon": (-5.3, 1.1),
    "us_lab_destiny": (-2.7, 1.1),
    "european_module_columbus": (-4.0, -1.0),
    "japanese_module_kibo": (-1.4, -1.0),
    "russian_module_zvezda": (0.9, 1.1),
    "cupola": (3.7, 2.2),
    "soyuz_capsule": (3.7, -0.2),
}


class StationMap(_LocationGraph):
    """ISS Cascade Failure module graph (emotionsim/scenarios/space_station.py:288-355).

    Hazard-affected modules (Destiny, Zvezda, Columbus) have HOT outlines; the two escape
    capsules (Dragon, Soyuz) are PROJ; Kibo and Cupola are ROW. Same orientation every scene.
    """

    def __init__(self, label_size: float = 22):
        places = {k: lab for k, (lab, _kind) in STATION_LOCATIONS.items()}
        accents = {k: {"hazard": HOT, "capsule": PROJ, "safe": ROW}[kind]
                   for k, (_lab, kind) in STATION_LOCATIONS.items()}
        super().__init__(places, _STATION_POS, STATION_EDGES, accents, label_size)


# Hand-placed token clusters for RunBoard: location -> (anchor_x, anchor_y, tokens_per_row, gap).
# Anchors sit in free space next to each box so tokens and their names never cross map edges.
_FLOOD_CLUSTERS = {
    "shelter": (-3.2, 0.0, 4, 1.25),
    "street": (-0.2, -1.2, 3, 1.4),
    "rooftop": (-0.5, 3.12, 2, 1.4),
    "bridge": (4.6, -0.1, 3, 1.25),
    "safe_hill": (5.25, 0.85, 2, 1.3),
    "flooded_house": (3.2, -2.95, 3, 1.3),
    "medical_station": (-4.9, 0.0, 2, 1.3),
}
_STATION_CLUSTERS = {
    "us_lab_destiny": (-2.7, 2.05, 4, 1.45),
    "european_module_columbus": (-4.0, -1.95, 3, 1.45),
    "japanese_module_kibo": (-0.85, -1.95, 2, 1.45),
    "russian_module_zvezda": (0.9, 0.15, 3, 1.45),
    "cupola": (5.45, 1.45, 2, 1.3),
    "soyuz_capsule": (3.7, -1.15, 2, 1.4),
    "crew_dragon": (-5.3, 0.15, 2, 1.3),
}


# ============================================================================ run replay board
class RunBoard(VGroup):
    """Map + agent tokens + HUD for replaying a real run step by step (S12-S17).

    RunBoard("flood") or RunBoard("station"). Data come from script.FLOOD_RUN / STATION_RUN.
    Attributes: graph (FloodMap/StationMap), tokens {name: AgentToken}, token_group, hud (VGroup),
    hud_fields {name: VGroup(label, number)}, t_step / t_hazard / t_stress (ValueTrackers),
    rescued (Text or None; flood only).
    Helpers:
      positions(step) -> {name: point}      slots for every agent at that step
      place(step)                           move tokens instantly (setup, no animation)
      move_to_step(step) -> [animations]    tokens glide to that step's slots
      hud_to_step(step) -> [animations]     step / hazard / avg-stress trackers to that step
      token(name)                           the AgentToken
    Index 0 = initial state, 1..10 = after step N. Built identically in every scene.
    """

    def __init__(self, kind: str, token_scale: float = 0.8):
        super().__init__()
        import script as _s
        if kind == "flood":
            self.graph, run = FloodMap(), _s.FLOOD_RUN
            self.agents = list(_s.FLOOD_AGENTS)
            self.initials = dict(_s.FLOOD_INITIALS)
            self.clusters = _FLOOD_CLUSTERS
        else:
            self.graph, run = StationMap(), _s.STATION_RUN
            self.agents = list(_s.STATION_AGENTS)
            self.initials = {k: v[0] for k, v in _s.STATION_ROLES.items()}
            self.clusters = _STATION_CLUSTERS
        self.kind, self.run = kind, run
        self.tokens = {}
        for name in self.agents:
            tok = AgentToken(self.initials[name], name, name_size=27).scale(token_scale)
            self.tokens[name] = tok
        self.token_group = VGroup(*self.tokens.values())
        # HUD (two rows, top-right, clear of the SectionHeader)
        self.t_step = ValueTracker(0)
        self.t_hazard = ValueTracker(run["hazard"][0])
        self.t_stress = ValueTracker(run["avg_stress"][0])

        def field(label, tracker, decimals=0, color_fn=None):
            lab = T(label, size=24, color=MUTED)
            num = DecimalNumber(tracker.get_value(), num_decimal_places=decimals, font_size=30,
                                group_with_commas=False)

            def upd(m):
                m.set_value(tracker.get_value())
                m.set_color(color_fn(tracker.get_value()) if color_fn else INK)
                m.next_to(lab, RIGHT, buff=0.15)
            num.add_updater(upd)
            upd(num)
            return VGroup(lab, num)

        f_step = field("step", self.t_step)
        f_haz = field("hazard", self.t_hazard, color_fn=lambda v: HOT)
        f_str = field("avg stress", self.t_stress, decimals=1, color_fn=stress_color)
        self.hud_fields = {"step": f_step, "hazard": f_haz, "avg stress": f_str}
        row1 = VGroup(f_step, f_haz).arrange(RIGHT, buff=0.6)
        row2_items = [f_str]
        self.rescued = None
        if kind == "flood":
            self.rescued = T(f"rescued {run['rescued']} / {run['at_risk']}", size=24, color=INK)
            self.hud_fields["rescued"] = self.rescued
            row2_items.append(self.rescued)
        row2 = VGroup(*row2_items).arrange(RIGHT, buff=0.6)
        self.hud = VGroup(row1, row2).arrange(DOWN, aligned_edge=RIGHT, buff=0.18)
        self.hud.to_corner(UR, buff=0.45)
        self.add(self.graph, self.token_group, self.hud)

    def token(self, name):
        return self.tokens[name]

    def positions(self, step: int):
        """Token centres at `step`: each location's occupants fill a hand-placed cluster grid
        (first row centred on the cluster anchor, further rows 0.95 lower), in agent order."""
        occ = {}
        for name in self.agents:
            occ.setdefault(self.run["loc"][name][step], []).append(name)
        out = {}
        for key, names in occ.items():
            ax, ay, per_row, gap = self.clusters.get(key, (*self.graph.center(key)[:2], 3, 1.3))
            n = len(names)
            for i, name in enumerate(names):
                row, col = divmod(i, per_row)
                in_row = min(per_row, n - row * per_row)
                out[name] = np.array([ax + (col - (in_row - 1) / 2) * gap, ay - row * 0.95, 0.0])
        return out

    def place(self, step: int = 0):
        for name, p in self.positions(step).items():
            self.tokens[name].move_to(p, aligned_edge=ORIGIN)
            self.tokens[name].shift(p - self.tokens[name].circle.get_center())
        return self

    def move_to_step(self, step: int):
        anims = []
        for name, p in self.positions(step).items():
            tok = self.tokens[name]
            delta = p - tok.circle.get_center()
            if np.linalg.norm(delta) > 1e-3:
                anims.append(tok.animate.shift(delta))
        return anims

    def hud_to_step(self, step: int):
        return [self.t_step.animate.set_value(step),
                self.t_hazard.animate.set_value(self.run["hazard"][step]),
                self.t_stress.animate.set_value(self.run["avg_stress"][step])]


# ============================================================================ tick pipeline
class TickPipeline(VGroup):
    """Six-phase tick strip (environment → scenes → contagion → reactions → social → persist).

    Attributes: chips [Chip], arrows [Arrow], loop (curved arrow back to the start).
    Helpers: chip(i or name), cursor_point(i) (just above chip i).
    Phases: emotionsim/simulation/engine.py:672-804.
    """

    def __init__(self, font_size: float = SMALL, gap: float = 0.42, with_loop: bool = True):
        super().__init__()
        self.names = list(TICK_PHASES)
        self.chips = [Chip(n, ROW, font_size=font_size) for n in self.names]
        row = VGroup(*self.chips).arrange(RIGHT, buff=gap)
        self.arrows = []
        for a, b in zip(self.chips[:-1], self.chips[1:]):
            ar = Arrow(a.get_right(), b.get_left(), buff=0.05, stroke_width=2.5,
                       max_tip_length_to_length_ratio=0.35, color=MUTED)
            self.arrows.append(ar)
        self.add(row, *self.arrows)
        self.loop = None
        if with_loop:
            start = self.chips[-1].get_bottom() + DOWN * 0.08
            end = self.chips[0].get_bottom() + DOWN * 0.08
            self.loop = CurvedArrow(start, end, angle=-0.2 * PI, color=FAINT, stroke_width=2.5)
            self.add(self.loop)

    def chip(self, key):
        if isinstance(key, str):
            key = self.names.index(key)
        return self.chips[key]

    def cursor_point(self, key):
        return self.chip(key).get_top() + UP * 0.22


# ============================================================================ valence / arousal
class VAPlane(VGroup):
    """Valence (x) / arousal (y) plane, both -1..1 (emotionsim/agents/emotion_dimensions.py).

    Attributes: axes, val_labels (unpleasant, pleasant), aro_labels (calm, activated), grid.
    Helper: c2p(v, a). Build pieces in at your own pace: Create(axes) then FadeIn labels.
    """

    def __init__(self, side: float = 4.6):
        super().__init__()
        self.axes = Axes(x_range=[-1, 1, 0.5], y_range=[-1, 1, 0.5], x_length=side, y_length=side,
                         tips=False, axis_config={"color": MUTED, "stroke_width": 2,
                                                  "include_ticks": True, "tick_size": 0.05})
        self.grid = VGroup(
            Square(side_length=side, stroke_color=FAINT, stroke_width=1.5).move_to(self.axes.c2p(0, 0)))
        neg_v = T("unpleasant", size=20, color=MUTED).next_to(self.axes.c2p(-1, 0), DOWN, buff=0.15)
        pos_v = T("pleasant", size=20, color=MUTED).next_to(self.axes.c2p(1, 0), DOWN, buff=0.15)
        neg_a = T("calm", size=20, color=MUTED).next_to(self.axes.c2p(0, -1), RIGHT, buff=0.15)
        pos_a = T("activated", size=20, color=MUTED).next_to(self.axes.c2p(0, 1), RIGHT, buff=0.15)
        self.val_labels = VGroup(neg_v, pos_v)
        self.aro_labels = VGroup(neg_a, pos_a)
        self.add(self.grid, self.axes, self.val_labels, self.aro_labels)

    def c2p(self, v, a):
        return self.axes.c2p(v, a)
