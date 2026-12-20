import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403
from scenes._shared import *  # noqa: E402,F401,F403
from script import STATION_RUN, FLOOD_RUN  # noqa: E402

COL = "european_module_columbus"
Q = STATION_RUN["quotes"]


def to(b, t):
    """Hold until beat-time t (seconds from beat start)."""
    b.wait(max(0.0, t - b.elapsed()))


class LeakStream(VGroup):
    """Tiny DOC particles streaming out of a point along `direction`. `level` (0..1) fades them."""

    def __init__(self, origin, direction=np.array([-1.0, 0.35, 0.0]), length=1.6, n=14):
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
            dot.set_fill(opacity=float(max(0.0, (1 - frac) * lv)))
            dot.set_stroke(opacity=0)


def side_tag(tok, text, color, below=True, size=20):
    lab = T(text, size=size, color=color)
    lab.set_z_index(3)

    def upd(m):
        c = tok.circle.get_center()
        m.move_to(c + (DOWN * 0.9 if below else UP * 0.5))
    lab.add_updater(upd)
    upd(lab)
    return lab


def quote_card(text_lines, attribution):
    """DOC-outlined PANEL card: SERIF italic 24 quote lines + MUTED attribution, bottom-right free area."""
    lines = VGroup(*[T(l, size=24, color=INK, slant=ITALIC) for l in text_lines]).arrange(
        DOWN, aligned_edge=LEFT, buff=0.14)
    attr = T(attribution, size=22, color=MUTED)
    body = VGroup(lines, attr).arrange(DOWN, aligned_edge=LEFT, buff=0.22)
    box = RoundedRectangle(corner_radius=0.14, width=body.width + 0.5, height=body.height + 0.3,
                           stroke_color=DOC, stroke_width=2.5, fill_color=PANEL, fill_opacity=1.0)
    card = VGroup(box, body)
    body.move_to(box)
    card.set_z_index(10)
    card.move_to([6.45 - box.width / 2, -3.33 + box.height / 2, 0])
    return card


def lock_glyph():
    body = Rectangle(width=0.17, height=0.13, stroke_width=0, fill_color=HOT, fill_opacity=1.0)
    arc = Arc(radius=0.055, start_angle=0, angle=PI, stroke_color=HOT, stroke_width=2.5)
    arc.next_to(body, UP, buff=0)
    return VGroup(body, arc)


def radio_arcs(tok, angle_deg, color=GRAPH):
    c = tok.circle.get_center()
    return VGroup(*[Arc(radius=r, start_angle=(angle_deg - 26) * DEGREES, angle=52 * DEGREES,
                        stroke_color=color, stroke_width=3.5, arc_center=c)
                    for r in (0.42, 0.6, 0.78)])


def conv_arrow(p0, p1, p2, p3, color=HILITE):
    curve = CubicBezier(np.array(p0, float), np.array(p1, float), np.array(p2, float), np.array(p3, float),
                        stroke_color=color, stroke_width=3)
    dashed = DashedVMobject(curve, num_dashes=22, dashed_ratio=0.55)
    d = np.array(p3, float) - np.array(p2, float)
    tip = Triangle(fill_color=color, fill_opacity=1, stroke_width=0).scale(0.12)
    tip.rotate(np.arctan2(d[1], d[0]) - PI / 2)
    tip.move_to(np.array(p3, float) - d / np.linalg.norm(d) * 0.07)
    g = VGroup(dashed, tip)
    g.set_z_index(-3)
    return g


class S16_StationRun(NarratedScene):
    def construct(self):
        board = RunBoard("station")
        board.place(0)
        g = board.graph
        header = SectionHeader("Part 4 · Run 2", "steps 1–5")
        col_c = g.center(COL)
        leak = LeakStream(g.boxes[COL].get_left() + LEFT * 0.02)
        tok = board.token

        # -------------------------------------------------------------- b01
        with self.beat("b01") as b:
            b.play(FadeIn(g), FadeIn(board.token_group), FadeIn(board.hud), FadeIn(leak), Write(header),
                   run_time=1.0)
            b.play(*board.move_to_step(1), *board.hud_to_step(1), run_time=1.3)
            to(b, b.mark("bradley"))
            c1 = quote_card(["ABORT ALL SOVIET", "EVACUATION ORDERS!"], "Bradley · Houston · step 1")
            b.play(FadeIn(c1, shift=UP * 0.15), Indicate(tok("Bradley"), color=HILITE), run_time=0.8)
            to(b, b.mark("chen") - 0.35)
            b.play(FadeOut(c1), run_time=0.3)
            to(b, b.mark("chen"))
            c2 = quote_card(["Override Houston's evacuation orders;", "we have eight minutes before the",
                             "pressure breaches are fatal."], "Chen · step 1")
            b.play(FadeIn(c2, shift=UP * 0.15), Indicate(tok("Chen"), color=HILITE), run_time=0.8)

        # -------------------------------------------------------------- b02
        with self.beat("b02") as b:
            b.play(FadeOut(c2), Indicate(tok("Hayashi"), color=HILITE), run_time=1.0)
            b.wait(0.4)
            b.play(Indicate(tok("Hayashi"), color=HILITE), run_time=1.0)
            to(b, b.mark("hide"))
            c3 = quote_card(["If I admit the injury now, everyone", "knows I'm the liability and the",
                             "station dies with them."], "Hayashi · thought · step 1")
            b.play(FadeIn(c3, shift=UP * 0.15), run_time=0.7)
            to(b, b.mark("kept"))
            htag = side_tag(tok("Hayashi"), "hidden injury", HOT)
            lock = lock_glyph()
            lock.add_updater(lambda m: m.next_to(htag, RIGHT, buff=0.12))
            lock.set_z_index(3)
            lock.next_to(htag, RIGHT, buff=0.12)
            b.play(FadeIn(htag, shift=UP * 0.1), run_time=0.6)
            b.play(FadeIn(lock, scale=0.5), Indicate(htag, color=HOT), run_time=0.8)

        # -------------------------------------------------------------- b03
        with self.beat("b03") as b:
            b.play(*board.move_to_step(2), *board.hud_to_step(2), FadeOut(c3), FadeOut(htag), FadeOut(lock),
                   run_time=1.25)
            b.play(*board.move_to_step(3), *board.hud_to_step(3), run_time=1.25)
            to(b, b.mark("override"))

            def pulse(name, ang, chip_at):
                arcs = radio_arcs(tok(name), ang)
                chip = Chip("unified command", DOC, font_size=20).move_to(chip_at)
                chip.set_z_index(6)
                b.play(LaggedStart(*[Create(a) for a in arcs], lag_ratio=0.3), FadeIn(chip, shift=UP * 0.1),
                       run_time=0.8)
                b.wait(0.2)
                b.play(FadeOut(arcs), FadeOut(chip), run_time=0.45)
            pulse("Patel", 180, [-5.35, 2.65, 0])
            pulse("Moreau", 0, [-2.55, -2.85, 0])
            pulse("Mori", 0, [-0.85, -2.85, 0])
            to(b, b.mark("seal"))
            arrows = VGroup(
                conv_arrow([-4.15, 1.42, 0], [-4.15, 0.6, 0], [-4.05, 0.0, 0], [-4.05, -0.62, 0]),
                conv_arrow([-1.0, 1.4, 0], [-1.2, 0.2, 0], [-2.4, 0.2, 0], [-3.7, -0.65, 0]),
                conv_arrow([4.65, 0.05, 0], [3.6, -1.6, 0], [0.8, -0.2, 0], [-3.3, -0.65, 0]),
                conv_arrow([6.1, 0.0, 0], [5.8, -1.4, 0], [1.0, -0.5, 0], [-3.55, -0.65, 0]),
            )
            c4 = quote_card(["Unified command is locked.", "All modules: seal the breach."],
                            "Moreau · step 3")
            b.play(LaggedStart(*[Create(a[0]) for a in arrows], lag_ratio=0.15),
                   FadeIn(c4, shift=UP * 0.15), run_time=1.0)
            self.add(*[a[1] for a in arrows])
            b.play(Indicate(g.nodes[COL], color=HILITE), run_time=0.9)

        # -------------------------------------------------------------- b04
        with self.beat("b04") as b:
            tips = VGroup(*[a[1] for a in arrows])
            b.play(*board.move_to_step(5), *board.hud_to_step(5), FadeOut(c4), *[FadeOut(a[0]) for a in arrows], FadeOut(tips),
                   run_time=1.0)
            to(b, b.mark("li"))
            c5 = quote_card(["Seal is engaged.", "Columbus is closed."], "Li · step 5")
            b.play(FadeIn(c5, shift=UP * 0.15), Indicate(tok("Li"), color=PROJ),
                   leak.level.animate.set_value(0), run_time=1.0)
            b.play(Flash(col_c, color=PROJ, line_length=0.35, flash_radius=0.65, num_lines=14, run_time=0.8),
                   g.boxes[COL].animate.set_stroke(PROJ, width=4.5), run_time=0.8)
            to(b, b.mark("drop") - 0.6)
            board.hud.clear_updaters()
            b.play(FadeOut(c5), FadeOut(g), FadeOut(board.token_group), FadeOut(board.hud), FadeOut(leak),
                   run_time=0.6)

            # chart: hazard per step, flood (HOT) vs station (ROW)
            axes = Axes(x_range=[0, 10, 1], y_range=[0, 14, 2], x_length=8.6, y_length=3.7,
                        axis_config={"color": MUTED, "stroke_width": 2.5, "include_ticks": True,
                                     "tick_size": 0.06}, tips=False)
            axes.move_to([0.2, -0.3, 0])
            xt = VGroup(*[T(str(i), 20, MUTED).next_to(axes.c2p(i, 0), DOWN, buff=0.15) for i in range(0, 11, 2)])
            yt = VGroup(*[T(str(i), 20, MUTED).next_to(axes.c2p(0, i), LEFT, buff=0.15) for i in range(0, 15, 2)])
            xl = T("step", 22, MUTED).next_to(axes.c2p(10, 0), DOWN, buff=0.15).shift(RIGHT * 0.55)
            xl.next_to(xt, DOWN, buff=0.1).set_x(axes.c2p(5, 0)[0])
            yl = T("hazard", 22, MUTED).next_to(axes.c2p(0, 14), UP, buff=0.12).shift(RIGHT * 0.5)
            frame = VGroup(axes, xt, yt, xl, yl)

            def series(vals, color):
                pts = [axes.c2p(i, v) for i, v in enumerate(vals)]
                line = VMobject(stroke_color=color, stroke_width=4).set_points_as_corners(pts)
                dots = VGroup(*[Dot(p, radius=0.06, color=color) for p in pts])
                return line, dots
            fl, fd = series(FLOOD_RUN["hazard"], HOT)
            sl, sd = series(STATION_RUN["hazard"], ROW)
            lg_f = VGroup(Line(ORIGIN, RIGHT * 0.4, color=HOT, stroke_width=4), T("flood", 22, HOT)).arrange(RIGHT, buff=0.15)
            lg_s = VGroup(Line(ORIGIN, RIGHT * 0.4, color=ROW, stroke_width=4), T("station", 22, ROW)).arrange(RIGHT, buff=0.15)
            legend = VGroup(lg_f, lg_s).arrange(DOWN, aligned_edge=LEFT, buff=0.12).move_to(axes.c2p(1.6, 12.2))

            b.play(FadeIn(frame), run_time=0.7)
            b.play(Create(fl), FadeIn(legend[0]), run_time=1.0)
            self.add(fd)
            b.play(Create(sl), FadeIn(legend[1]), run_time=1.5)
            self.add(sd)
            to(b, b.mark("drop") + 2.65)
            ring = Circle(radius=0.2, stroke_color=PROJ, stroke_width=4).move_to(axes.c2p(8, 9))
            drop_lab = Tx(r"12 \rightarrow 9", size=34, color=PROJ).move_to(axes.c2p(8.0, 6.3))
            drop_arr = Line(drop_lab.get_top() + UP * 0.05, ring.get_bottom() + DOWN * 0.02, color=PROJ, stroke_width=3)
            b.play(Create(ring), FadeIn(drop_lab, shift=UP * 0.1), Create(drop_arr), run_time=0.8)
            b.play(Indicate(ring, color=PROJ), run_time=0.8)
            b.wait(max(0.0, b.remaining() - 0.8))
            self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.75)
