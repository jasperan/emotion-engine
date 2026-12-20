import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403
from scenes._shared import *  # noqa: E402,F401,F403
from script import STATION_RUN  # noqa: E402

COL = "european_module_columbus"


def to(b, t):
    """Hold until beat-time t (seconds from beat start)."""
    b.wait(max(0.0, t - b.elapsed()))


class Starfield(VGroup):
    """Slow drifting FAINT dots behind everything (z_index -5)."""

    def __init__(self, n=80, seed=7):
        super().__init__()
        rng = np.random.default_rng(seed)
        self.speeds = []
        for _ in range(n):
            d = Dot(point=[rng.uniform(-7.2, 7.2), rng.uniform(-4.0, 4.0), 0],
                    radius=float(rng.uniform(0.012, 0.03)), color=FAINT)
            d.set_z_index(-5)
            self.add(d)
            self.speeds.append(float(rng.uniform(0.03, 0.12)))
        self.add_updater(self._drift)

    def _drift(self, m, dt):
        for d, s in zip(self.submobjects, self.speeds):
            d.shift(LEFT * s * dt)
            if d.get_x() < -7.3:
                d.set_x(7.3)


class LeakStream(VGroup):
    """Tiny DOC particles streaming out of a point along `direction`. `level` (0..1) fades them."""

    def __init__(self, origin, direction=np.array([-1.0, 0.4, 0.0]), length=1.5, n=14):
        super().__init__()
        self.origin = np.array(origin, dtype=float)
        d = np.array(direction, dtype=float)
        self.dir = d / np.linalg.norm(d)
        self.perp = np.array([-self.dir[1], self.dir[0], 0.0])
        self.length, self.n, self.clock = length, n, 0.0
        self.level = ValueTracker(1.0)
        for _ in range(n):
            self.add(Dot(radius=0.04, color=DOC))
        self.add_updater(self._tick)
        self._tick(self, 0.0)

    def _tick(self, m, dt):
        self.clock += dt
        lv = self.level.get_value()
        for i, dot in enumerate(self.submobjects):
            frac = (self.clock * 0.45 + i / self.n) % 1.0
            wob = np.sin(i * 2.3 + self.clock * 2.0) * 0.1 * frac
            dot.move_to(self.origin + self.dir * frac * self.length + self.perp * wob)
            a = float(max(0.0, (1 - frac) * lv))
            dot.set_fill(opacity=a)
            dot.set_stroke(opacity=0)


def side_tag(tok, text, color, below=True, size=20):
    """Small label glued to a token (follows it when it moves)."""
    lab = T(text, size=size, color=color)
    lab.set_z_index(3)

    def upd(m):
        c = tok.circle.get_center()
        if below:
            m.move_to(c + DOWN * 0.9)
        else:
            m.move_to(c + UP * 0.5)
    lab.add_updater(upd)
    upd(lab)
    return lab


def curve_arrow(p0, p1, p2, p3, color=DOC):
    """Cubic Bezier with a filled arrow tip. Returns VGroup(curve, tip) (add the tip after the draw)."""
    curve = CubicBezier(np.array(p0, float), np.array(p1, float), np.array(p2, float), np.array(p3, float),
                        stroke_color=color, stroke_width=3, stroke_opacity=0.75)
    d = np.array(p3, float) - np.array(p2, float)
    tip = Triangle(fill_color=color, fill_opacity=0.9, stroke_width=0).scale(0.11)
    tip.rotate(np.arctan2(d[1], d[0]) - PI / 2)
    tip.move_to(np.array(p3, float) - d / np.linalg.norm(d) * 0.06)
    curve.set_z_index(-3)
    tip.set_z_index(-3)
    return VGroup(curve, tip)


class Gauge(VGroup):
    """Horizontal bar + animated integer readout, driven by a ValueTracker."""

    def __init__(self, label, target, scale_max, unit, y, fill=ROW):
        super().__init__()
        self.tracker = ValueTracker(0)
        lab = T(label, size=22, color=MUTED)
        lab.move_to([1.3, y, 0], aligned_edge=LEFT)
        frame = Rectangle(width=2.2, height=0.2, stroke_color=MUTED, stroke_width=2, fill_opacity=0)
        frame.move_to([2.75 + 1.1, y, 0])
        self.frame = frame
        left = frame.get_left()

        def bar_upd(m):
            frac = max(0.001, self.tracker.get_value() / scale_max)
            m.become(Rectangle(width=2.2 * frac, height=0.2, stroke_width=0, fill_color=fill,
                               fill_opacity=0.85).move_to(left, aligned_edge=LEFT))
        bar = Rectangle(width=0.01, height=0.2, stroke_width=0)
        bar.add_updater(bar_upd)
        num = DecimalNumber(0, num_decimal_places=0, font_size=30, group_with_commas=False)
        un = T(unit, size=24, color=MUTED)
        x_num = 5.2

        def num_upd(m):
            m.set_value(self.tracker.get_value())
            m.move_to([x_num, y, 0], aligned_edge=LEFT)
            un.next_to(m, RIGHT, buff=0.08)
        num.add_updater(num_upd)
        num_upd(num)
        self.add(lab, frame, bar, num, un)
        self.target = target


class S15_StationSetup(NarratedScene):
    def construct(self):
        R = STATION_RUN
        board = RunBoard("station")
        board.place(0)
        g = board.graph
        stars = Starfield()
        header = SectionHeader("Part 4 · Run 2", "ISS Cascade Failure")
        col_c = g.center(COL)

        # -------------------------------------------------------------- b01
        with self.beat("b01") as b:
            b.play(FadeIn(stars), Write(header), until="iss")
            nodes = list(g.nodes.values())
            b.play(LaggedStart(*[FadeIn(n, scale=0.7) for n in nodes], lag_ratio=0.35),
                   LaggedStart(*[Create(e) for e in g.edge_group], lag_ratio=0.2), run_time=3.2)
            streak = Line([-6.3, -2.9, 0], g.boxes[COL].get_left() + LEFT * 0.05, color=HOT, stroke_width=5)
            b.play(ShowPassingFlash(streak, time_width=0.5), run_time=0.5)
            b.play(Flash(col_c, color=HOT, line_length=0.35, flash_radius=0.65, num_lines=14, run_time=0.9),
                   Indicate(g.nodes[COL], color=HOT), run_time=0.9)
            b.play(Indicate(g.nodes["us_lab_destiny"], color=HOT), run_time=0.8)
            b.play(Indicate(g.nodes["russian_module_zvezda"], color=HOT), run_time=0.8)
            to(b, b.mark("same"))
            chips = VGroup(Chip("seed 42", ROW), Chip("10 steps", ROW), Chip("Qwen3.5-4B", DOC)).arrange(RIGHT, buff=0.2)
            chips.move_to([6.55 - chips.width / 2, 3.2, 0])
            b.play(LaggedStart(*[FadeIn(c, shift=DOWN * 0.15) for c in chips], lag_ratio=0.25), run_time=0.9)
            to(b, b.elapsed() + 0.7)
            hud_c = board.hud.get_center()
            b.play(FadeIn(board.hud),
                   *[c.animate.move_to(hud_c).scale(0.4).fade_to(0) for c in chips], run_time=0.9)
            self.remove(chips)

        # -------------------------------------------------------------- b02
        with self.beat("b02") as b:
            b.play(Indicate(board.hud_fields["hazard"], color=HILITE), run_time=1.2)
            to(b, b.mark("vitals"))
            s = R["start"]
            gauges = VGroup(Gauge("power", s["power_pct"], 100, "%", -1.95),
                            Gauge("hull", s["hull_pct"], 100, "%", -2.5),
                            Gauge("oxygen", s["oxygen_h"], 72, "h", -3.05))
            b.play(FadeIn(gauges), run_time=0.5)
            b.play(*[gg.tracker.animate.set_value(gg.target) for gg in gauges], run_time=1.6)
            to(b, b.mark("leak") - 0.2)
            leak = LeakStream(g.boxes[COL].get_left() + LEFT * 0.02, direction=[-1.0, 0.35, 0.0], length=1.6)
            self.add(leak)
            b.play(Indicate(g.nodes[COL], color=HOT), run_time=1.0)
            b.play(Flash(col_c, color=HOT, line_length=0.3, flash_radius=0.6, run_time=0.8))
            b.play(Indicate(g.nodes[COL], color=HOT), run_time=1.0)

        # -------------------------------------------------------------- b03
        with self.beat("b03") as b:
            toks = [board.token(n) for n in board.agents]
            b.play(LaggedStart(*[FadeIn(t, scale=0.4) for t in toks], lag_ratio=0.22), run_time=3.0)
            to(b, b.mark("ground"))
            ground = ["Bradley", "Petrov", "Okonkwo", "Mori"]
            gtags = VGroup(*[side_tag(board.token(n), "ground", MUTED, below=False) for n in ground])
            cap = T("ground control, placed in modules", size=22, color=MUTED).move_to([-3.5, -3.1, 0])
            b.play(LaggedStart(*[FadeIn(t, shift=DOWN * 0.1) for t in gtags], lag_ratio=0.2),
                   FadeIn(cap), run_time=1.2)
            to(b, b.mark("seats"))
            dragon, soyuz = g.nodes["crew_dragon"], g.nodes["soyuz_capsule"]

            def seats(node, y):
                sq = VGroup(*[Square(0.3, stroke_color=PROJ, stroke_width=2.5, fill_color=PROJ,
                                     fill_opacity=0.25) for _ in range(3)]).arrange(RIGHT, buff=0.12)
                return sq.move_to([node.get_center()[0], y, 0])
            sd, ss = seats(dragon, 0.5), seats(soyuz, -0.85)
            chip6 = Chip("6 seats", PROJ).move_to([5.45, -0.85, 0])
            b.play(Indicate(dragon, color=PROJ), Indicate(soyuz, color=PROJ), run_time=0.9)
            b.play(LaggedStart(*[FadeIn(q, scale=0.5) for q in [*sd, *ss]], lag_ratio=0.15),
                   FadeIn(chip6), run_time=1.2)

        # -------------------------------------------------------------- b04
        with self.beat("b04") as b:
            b.play(FadeOut(cap), FadeOut(gtags), run_time=0.8)
            to(b, b.mark("hayashi"))
            htag = side_tag(board.token("Hayashi"), "hidden injury", HOT)
            b.play(FadeIn(htag, shift=UP * 0.1), Indicate(board.token("Hayashi"), color=HOT), run_time=0.8)
            to(b, b.mark("patel"))
            ptag = side_tag(board.token("Patel"), "suit holds: 70%", DOC, below=False)
            b.play(FadeIn(ptag, shift=DOWN * 0.1), Indicate(board.token("Patel"), color=DOC), run_time=0.8)
            to(b, b.mark("split"))
            hc = Chip("Houston: evacuate", DOC).move_to([-2.0, 3.28, 0])
            mc = Chip("Moscow: repair", DOC).move_to([1.55, 3.28, 0])
            pts = [hc.get_right() + RIGHT * 0.06, [-0.30, 3.45, 0], [-0.05, 3.1, 0], [0.1, 3.45, 0],
                   [0.35, 3.1, 0], mc.get_left() + LEFT * 0.06]
            zig = VMobject(stroke_color=HOT, stroke_width=4).set_points_as_corners(pts)
            a_dr = curve_arrow([-3.3, 2.9, 0], [-4.3, 2.85, 0], [-6.3, 2.6, 0], [-6.0, 1.48, 0])
            a_so = curve_arrow([-1.0, 2.98, 0], [1.6, 2.6, 0], [2.4, 1.4, 0], [3.4, 0.17, 0])
            a_co = curve_arrow([0.3, 2.95, 0], [-1.6, 2.9, 0], [-1.0, 0.9, 0], [-3.25, -0.66, 0])
            b.play(FadeIn(hc, shift=RIGHT * 0.4), FadeIn(mc, shift=LEFT * 0.4), run_time=0.7)
            b.play(Create(zig), run_time=0.6)
            b.play(*[Create(a[0]) for a in (a_dr, a_so, a_co)], run_time=1.2)
            self.add(a_dr[1], a_so[1], a_co[1])
            b.play(Indicate(zig, color=HOT), run_time=0.8)
            to(b, b.mark("split") + 3.0)
            b.wait(max(0.0, b.remaining() - 0.8))
            self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.75)
