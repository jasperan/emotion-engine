import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403
from scenes._shared import *  # noqa: E402,F401,F403


def to(b, t):
    """Hold until beat-time t (seconds from beat start)."""
    b.wait(max(0.0, t - b.elapsed()))


CW, CH = 4.0, 2.7
CX = [-4.3, 0.0, 4.3]
CY = -0.1


def card(lines, x):
    r = RoundedRectangle(corner_radius=0.15, width=CW, height=CH, stroke_color=MUTED,
                         stroke_width=3, fill_color=PANEL, fill_opacity=1)
    ls = VGroup(*lines).arrange(DOWN, buff=0.18)
    ls.move_to(r)
    ls.set_z_index(r.z_index + 1)
    return VGroup(r, ls).move_to([x, CY, 0])


def slot(x):
    return RoundedRectangle(corner_radius=0.15, width=CW, height=CH, stroke_color=FAINT,
                            stroke_width=2).move_to([x, CY, 0])


class S19_Close(NarratedScene):
    def construct(self):
        # =====================================================================  b01 limits 1-2
        with self.beat("b01") as b:
            head = T("honest limits", 34, MUTED).move_to([0, 1.8, 0])
            slots = [slot(x) for x in CX]
            self.play(FadeIn(head, shift=DOWN * 0.15), run_time=0.4)
            self.play(LaggedStart(*[Create(s) for s in slots], lag_ratio=0.2), run_time=1.0)
            to(b, b.mark("proxy"))
            c1 = card([T("not validated", 32, INK), T("human proxies", 32, INK)], CX[0])
            self.play(FadeIn(c1, scale=0.95), run_time=0.7)
            to(b, b.mark("sens"))
            c2 = card([T("sensitive to", 32, INK), T("prompt · model ·", 32, INK),
                       T("scenario", 32, INK)], CX[1])
            self.play(FadeIn(c2, scale=0.95), run_time=0.7)

        # =====================================================================  b02 limit 3
        with self.beat("b02") as b:
            self.play(slots[2].animate.set_stroke(MUTED, 3), run_time=1.0)
            to(b, b.mark("seed"))
            arrow_line = VGroup(T("seed", 30, INK), Tx(r"\rightarrow", size=30, color=INK),
                                T("engine dice", 30, INK)).arrange(RIGHT, buff=0.2)
            c3 = card([arrow_line, T("not LLM sampling", 30, INK)], CX[2])
            self.play(FadeIn(c3, scale=0.95), run_time=0.7)
            b.wait(max(0.0, b.remaining() - 0.05))

        # =====================================================================  b03 creed
        with self.beat("b03") as b:
            lab = T("a laboratory", 36, INK, slant=ITALIC).move_to([0, 1.9, 0])
            rule = Line([-1.8, 1.45, 0], [1.8, 1.45, 0], stroke_color=MUTED, stroke_width=2)
            self.play(FadeOut(VGroup(head, c1, c2, c3, *slots), shift=DOWN * 0.2), run_time=0.4)
            self.play(FadeIn(lab, shift=DOWN * 0.15), Create(rule), run_time=0.5)
            l1 = T("Personality sets the odds.", 42, INK).move_to([0, 0.6, 0])
            l2 = T("Emotion and memory shape the choice.", 42, INK).move_to([0, -0.4, 0])
            l3 = T("And cooperation is the part nobody writes.", 42, HILITE,
                   slant=ITALIC).move_to([0, -1.4, 0])
            for ln in (l1, l2, l3):
                if ln.width > 12.0:
                    ln.scale_to_fit_width(12.0)
            to(b, b.mark("l1"))
            self.play(Write(l1), run_time=1.2)
            to(b, b.mark("l2"))
            self.play(Write(l2), run_time=1.4)
            to(b, b.mark("l3"))
            self.play(Write(l3), run_time=1.4)
            b.wait(max(0.0, b.remaining() - 0.05))
        self.silence(1.6)
        self.play(FadeOut(VGroup(lab, rule, l1, l2, l3)), run_time=0.7)

        # =====================================================================  b04 end card
        with self.beat("b04", tail=0.0) as b:
            name = Mono("emotion-engine", 72, ROW)
            if name.width > 10.5:
                name.scale_to_fit_width(10.5)
            name.move_to([0, 0.8, 0])
            self.play(FadeIn(name, shift=UP * 0.2), run_time=0.9)
            to(b, b.mark("cmd"))
            cmd = Mono('$ emotionsim run --scenario "Rising Flood" --seed 42', 26, DOC)
            if cmd.width > 11.2:
                cmd.scale_to_fit_width(11.2)
            panel = RoundedRectangle(corner_radius=0.12, width=cmd.width + 0.7, height=cmd.height + 0.5,
                                     stroke_color=DOC, stroke_width=2.5, fill_color=PANEL,
                                     fill_opacity=1).move_to([0, -0.5, 0])
            cmd.move_to(panel)
            cmd.set_z_index(panel.z_index + 1)
            credits = VGroup(T("Animation: Manim Community Edition", 24, MUTED),
                             T("Narration: Kokoro-82M, open-weight TTS", 24, MUTED)
                             ).arrange(DOWN, buff=0.15).move_to([0, -2.3, 0])
            self.play(FadeIn(panel), Write(cmd), FadeIn(credits, shift=UP * 0.15), run_time=1.4)
        self.silence(3.0)
        self.play(FadeOut(*self.mobjects), run_time=1.0)
