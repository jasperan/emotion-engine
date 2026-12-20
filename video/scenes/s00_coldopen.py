"""S00 cold open: the Rising Flood map lights up, three people, 'they are language models', title."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403
from scenes._shared import *  # noqa: E402,F401,F403


def make_rain(n: int = 46, seed: int = 7):
    """Thin slanted FAINT streaks drifting down-left behind everything (z_index -5)."""
    rng = np.random.default_rng(seed)
    rain = VGroup()
    d = np.array([-0.22, -1.0, 0.0])
    d = d / np.linalg.norm(d)
    for _ in range(n):
        x, y = rng.uniform(-7.4, 7.4), rng.uniform(-4.4, 4.4)
        ln = rng.uniform(0.35, 0.7)
        s = Line(np.array([x, y, 0]), np.array([x, y, 0]) + d * ln, stroke_color=MUTED,
                 stroke_width=rng.uniform(1.0, 1.8), stroke_opacity=rng.uniform(0.12, 0.28))
        s.speed = rng.uniform(1.6, 2.6)
        rain.add(s)
    rain.set_z_index(-5)

    def drift(grp, dt):
        for s in grp:
            s.shift(d * s.speed * dt)
            if s.get_center()[1] < -4.6:
                s.shift(UP * 9.4 + RIGHT * 0.6)
            if s.get_center()[0] < -7.6:
                s.shift(RIGHT * 15.2)
    rain.add_updater(drift)
    return rain


def hold_to(b, t):
    b.wait(max(0.0, t - b.elapsed()))


def place(token, target):
    token.shift(np.array([target[0], target[1], 0.0]) - token.circle.get_center())
    return token


class S00_ColdOpen(NarratedScene):
    def construct(self):
        fm = FloodMap()
        fm.edge_group.set_stroke(opacity=0.35)
        fm.node_group.set_opacity(0.45)
        rain = make_rain()

        caption = T("Riverside District · evening", size=LABEL, color=MUTED).move_to([-3.6, 3.2, 0])

        mei = place(AgentToken("MW", "Mei-Lin", ROW), [1.2, 2.3])
        mei_m = StressMeter(0, height=1.2)
        mei_m.move_to([2.3, 2.5, 0])
        vic = place(AgentToken("VK", "Victor", ROW), [2.55, -0.25])
        vic_m = StressMeter(0, height=1.2).move_to([3.7, -0.5, 0])
        sar = place(AgentToken("SC", "Sarah", ROW), [-2.5, -0.1])
        sar_m = StressMeter(0, height=1.2).move_to([-3.6, -0.45, 0])
        integ = Mono("integrity 60%", size=SMALL, color=HOT).move_to([3.1, 1.3, 0])

        # ------------------------------------------------------------------ b01
        with self.beat("b01") as b:
            self.add(rain)
            rain.set_opacity(0)
            self.play(Write(caption), FadeIn(rain), Create(fm.edge_group, lag_ratio=0.1),
                      LaggedStart(*[FadeIn(n) for n in fm.nodes.values()], lag_ratio=0.12),
                      run_time=min(1.6, max(0.2, b.until("girl") - 0.1)))
            b.wait_until("girl")
            self.play(fm.nodes["rooftop"].animate.set_opacity(1),
                      Flash(fm.boxes["rooftop"], color=ROW, flash_radius=0.7, line_length=0.15,
                            num_lines=10, run_time=0.8),
                      FadeIn(mei, scale=0.5), run_time=0.8)
            hold_to(b, b.at_word("seven-year-old") + 0.0)
            self.play(Indicate(mei.initials, color=HILITE, scale_factor=1.15), run_time=0.8)
            b.wait(0.3)
            hold_to(b, b.mark("stress") - 1.0)
            self.play(FadeIn(mei_m, shift=LEFT * 0.15), run_time=0.8)
            b.wait_until("stress")
            self.play(mei_m.set_value(8), run_time=1.5)

        # ------------------------------------------------------------------ b02
        with self.beat("b02") as b:
            bridge_edge = fm.edge("street", "bridge").copy().set_stroke(color=HOT, width=5, opacity=1)
            self.play(ShowPassingFlash(bridge_edge, time_width=0.6), run_time=1.2)
            b.wait_until("victor")
            self.play(fm.nodes["bridge"].animate.set_opacity(1), FadeIn(vic, scale=0.5),
                      Flash(fm.boxes["bridge"], color=HOT, flash_radius=0.7, line_length=0.15,
                            num_lines=10, run_time=0.8), run_time=0.8)
            self.play(FadeIn(vic_m, shift=LEFT * 0.15), run_time=0.5)
            self.play(vic_m.set_value(7), run_time=1.2)
            hold_to(b, b.mark("integrity") - 0.5)
            self.play(Indicate(vic.initials, color=HILITE, scale_factor=1.15), run_time=0.8)
            b.wait_until("integrity")
            self.play(FadeIn(integ, shift=UP * 0.15), Wiggle(fm.nodes["bridge"], scale_value=1.06,
                      rotation_angle=0.03 * TAU, n_wiggles=6, run_time=1.2), run_time=1.2)
            hold_to(b, b.mark("doctor") - 0.3)
            self.play(Indicate(integ, color=HILITE, scale_factor=1.12), run_time=0.6)
            b.wait_until("doctor")
            self.play(fm.nodes["shelter"].animate.set_opacity(1), FadeIn(sar, scale=0.5),
                      Flash(fm.boxes["shelter"], color=ROW, flash_radius=0.7, line_length=0.15,
                            num_lines=10, run_time=0.8), run_time=0.8)
            self.play(FadeIn(sar_m, shift=RIGHT * 0.15), run_time=0.5)
            self.play(sar_m.set_value(2), run_time=1.2)
            hold_to(b, b.duration - 1.5)
            self.play(Indicate(sar.initials, color=HILITE, scale_factor=1.15), run_time=0.8)

        # ------------------------------------------------------------------ b03
        with self.beat("b03") as b:
            for t in (mei, vic, sar):
                self.play(Indicate(t.initials, color=HILITE, scale_factor=1.2), run_time=0.5)
            for m in (mei_m, vic_m, sar_m):
                m.fill.clear_updaters()
                m.number.clear_updaters()
            snip = [
                Mono('{"emotion": "fear"}', size=SMALL, color=DOC).move_to([2.3, 2.25, 0]),
                Mono('{"speech": "..."}', size=SMALL, color=DOC).move_to([3.5, -0.4, 0]),
                Mono('{"action": "move"}', size=SMALL, color=DOC).move_to([-2.5, -0.35, 0]),
            ]
            groups = [VGroup(mei, mei_m), VGroup(vic, vic_m, integ), VGroup(sar, sar_m)]
            hold_to(b, b.mark("llm"))
            for g, s in zip(groups, snip):
                self.play(FadeOut(g), FadeIn(s, scale=0.9), run_time=0.5)
                b.wait(0.1)
            chips = {}
            row = VGroup(*[Chip(w, MUTED, font_size=SMALL) for w in
                           ("personality", "body", "location", "memory")]).arrange(RIGHT, buff=0.4)
            row.move_to([0, -2.95, 0])
            for c, w in zip(row, ("personality", "body", "location", "memory")):
                chips[w] = c
            for w in ("personality", "body", "location", "memory"):
                hold_to(b, b.at_word(w) - 0.1)
                self.play(FadeIn(chips[w], shift=UP * 0.2), run_time=0.45)
            hold_to(b, b.mark("nobody"))
            tri = [[0, 1.6, 0], [3.2, -0.4, 0], [-3.2, -0.4, 0]]
            self.play(FadeOut(fm), *[sn.animate.move_to(t) for sn, t in zip(snip, tri)],
                      *[c.animate.fade_to(0.3) for c in chips.values()], run_time=1.0)
            arcs = VGroup(
                DashedVMobject(ArcBetweenPoints(snip[0].get_right() + RIGHT * 0.2,
                                                snip[1].get_top() + UP * 0.2, angle=-0.6),
                               num_dashes=18),
                DashedVMobject(ArcBetweenPoints(snip[1].get_bottom() + DOWN * 0.2,
                                                snip[2].get_bottom() + DOWN * 0.2, angle=-0.5),
                               num_dashes=30),
                DashedVMobject(ArcBetweenPoints(snip[2].get_top() + UP * 0.2,
                                                snip[0].get_left() + LEFT * 0.2, angle=-0.6),
                               num_dashes=18),
            ).set_color(HILITE).set_stroke(width=3)
            qmark = T("?", size=96, color=HILITE, slant=ITALIC).move_to([0, 0.35, 0])
            qmark.set_z_index(3)
            self.play(Create(arcs, lag_ratio=0.2), FadeIn(qmark, scale=0.6), run_time=1.0)
            b.wait(0.3)
            self.play(Indicate(qmark, color=HILITE, scale_factor=1.15), run_time=0.8)

        # ------------------------------------------------------------------ b04
        with self.beat("b04", tail=1.0) as b:
            self.play(FadeOut(VGroup(*snip)), FadeOut(arcs), FadeOut(qmark),
                      FadeOut(row), FadeOut(caption), run_time=1.2)
            title = T("The Emotion Engine", size=TITLE, color=INK).move_to([0, 0.4, 0])
            sub = T("emergent cooperation in LLM agent swarms", size=BODY, color=MUTED)
            sub.next_to(title, DOWN, buff=0.45)
            b.wait_until("title")
            self.play(Write(title), run_time=1.4)
            self.play(FadeIn(sub, shift=UP * 0.2), run_time=0.8)
        self.play(FadeOut(title), FadeOut(sub), FadeOut(rain), run_time=1.2)
