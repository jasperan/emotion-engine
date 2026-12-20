"""S01 what it is + roadmap: loop diagram, nine scenarios, five-act list."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403
from scenes._shared import *  # noqa: E402,F401,F403

SCENARIOS = [
    ("Rising Flood", "flood"), ("Sinking Cruise Ship", "cruise"), ("Airplane Crash", "airplane"),
    ("Building Collapse", "collapse"), ("Mega-Tsunami", "tsunami"), ("Alien Signal", "alien"),
    ("Volcano Warning", "volcano"), ("ISS Cascade Failure", "space"), ("Bushfire", "bushfire"),
]
ACTS = ["The machine", "Inside one mind", "The social fabric", "Two runs, step by step",
        "Measuring it"]
# (row, caption, anchor word, beat)
CAPTIONS = {
    "b03": [(0, "the tick loop", "tick"), (1, "personality", "personality"),
            (1, "planning", "planning"), (1, "memory", "memory"), (1, "emotion", "emotion"),
            (2, "between minds", "between")],
    "b04": [(3, "real data", "real"), (4, "output is language", "language")],
}


def hold_to(b, t):
    b.wait(max(0.0, t - b.elapsed()))


def loop_box(label, accent, icon, width=2.5, height=1.9):
    box = RoundedRectangle(corner_radius=0.16, width=width, height=height, stroke_color=accent,
                           stroke_width=3, fill_color=PANEL, fill_opacity=1.0)
    lab = T(label, size=LABEL, color=INK).move_to(box.get_top() + DOWN * 0.38)
    icon.move_to(box.get_center() + DOWN * 0.28)
    return VGroup(box, lab, icon)


class S01_Map(NarratedScene):
    def construct(self):
        # ---- b01 pieces
        title = T("EmotionSim", size=HEADING, color=INK).move_to([0, 3.05, 0])
        tag = VGroup(T("local-first", size=LABEL, color=MUTED), T("·", size=LABEL, color=MUTED),
                     T("multi-agent", size=LABEL, color=MUTED), T("·", size=LABEL, color=MUTED),
                     T("disaster scenarios", size=LABEL, color=MUTED)).arrange(RIGHT, buff=0.2)
        tag.move_to([0, 2.45, 0])

        toks = VGroup(AgentToken("MW", None, ROW), AgentToken("VK", None, ROW),
                      AgentToken("SC", None, ROW)).arrange(RIGHT, buff=0.15)
        persona = loop_box("personas", ROW, toks)
        spin = VGroup(Arc(radius=0.4, start_angle=0.5, angle=1.7 * PI, color=ROW, stroke_width=4)
                      .add_tip(tip_length=0.18))
        tick = loop_box("tick loop", ROW, spin)
        brace = T("{ }", size=40, color=DOC)
        llm = loop_box("LLM", DOC, brace)
        pts = [Dot(p, radius=0.07, color=PROJ) for p in
               (LEFT * 0.4 + DOWN * 0.1, RIGHT * 0.4 + DOWN * 0.1, UP * 0.4)]
        net = VGroup(*[Line(a.get_center(), c.get_center(), color=PROJ, stroke_width=2.5)
                       for a, c in ((pts[0], pts[1]), (pts[1], pts[2]), (pts[2], pts[0]))], *pts)
        beh = loop_box("behaviour", PROJ, net)
        boxes = VGroup(persona, tick, llm, beh).arrange(RIGHT, buff=0.7).move_to([0, 0.3, 0])
        arrows = [Arrow(boxes[i][0].get_right(), boxes[i + 1][0].get_left(), buff=0.06,
                        stroke_width=3, color=MUTED, max_tip_length_to_length_ratio=0.4)
                  for i in range(3)]
        feedback = CurvedArrow(beh[0].get_bottom() + DOWN * 0.05, tick[0].get_bottom() + DOWN * 0.05,
                               angle=-0.45 * PI, color=MUTED, stroke_width=3)
        diagram = VGroup(boxes, *arrows, feedback)

        rng = np.random.default_rng(3)
        dots = VGroup(*[Dot([rng.uniform(-5, 5), rng.uniform(-1.3, 1.5), 0], radius=0.09, color=ROW)
                        for _ in range(26)])

        with self.beat("b01") as b:
            self.play(Write(title), run_time=1.0)
            self.play(FadeIn(tag, shift=UP * 0.15), run_time=0.8)
            hold_to(b, b.at_word("local-first"))
            self.play(Indicate(tag[0], color=HILITE, scale_factor=1.15), run_time=0.7)
            hold_to(b, b.at_word("cooperation") + 0.3)
            self.play(Indicate(tag[2], color=HILITE, scale_factor=1.15), run_time=0.7)
            hold_to(b, b.at_word("swarms") - 0.1)
            self.play(LaggedStart(*[FadeIn(d, scale=0.3) for d in dots], lag_ratio=0.04), run_time=1.0)
            hold_to(b, b.at_word("disaster"))
            self.play(Indicate(tag[4], color=HILITE, scale_factor=1.1), run_time=0.7)
            b.wait_until("loop")
            self.play(*[d.animate.move_to(persona.get_center()).set_opacity(0) for d in dots],
                      FadeIn(persona, scale=0.9), run_time=0.9)
            self.remove(dots)
            hold_to(b, b.at_word("tick") - 0.2)
            self.play(Create(arrows[0]), FadeIn(tick, shift=RIGHT * 0.2), run_time=0.8)
            self.play(Rotate(spin, angle=-TAU, about_point=spin.get_center(), run_time=1.0))
            b.wait_until("voice")
            self.play(Create(arrows[1]), FadeIn(llm, shift=RIGHT * 0.2), run_time=0.7)
            hold_to(b, b.at_word("decision") - 0.4)
            self.play(Create(arrows[2]), FadeIn(beh, shift=RIGHT * 0.2), run_time=0.7)
            self.play(Create(feedback), run_time=max(0.3, b.remaining() - 0.1))

        # ---- b02
        chips = []
        cols, rows = [-4.2, 0, 4.2], [0.55, -0.75, -2.05]
        for i, (name, _) in enumerate(SCENARIOS):
            c = Chip(name, ROW, font_size=24)
            c.move_to([cols[i % 3], rows[i // 3], 0])
            chips.append(c)
        nine = T("9", size=120, color=HILITE).move_to([0, -0.7, 0])
        with self.beat("b02", tail=0.5) as b:
            self.play(FadeOut(title), FadeOut(tag),
                      diagram.animate.scale(0.6).move_to([0, 2.55, 0]), run_time=0.9)
            b.wait_until("nine")
            self.play(Write(nine), run_time=0.7)
            hold_to(b, b.at_word("flood") - 0.35)
            self.play(FadeOut(nine, scale=0.7), run_time=0.3)
            for c, (_, w) in zip(chips, SCENARIOS):
                hold_to(b, b.at_word(w) - 0.1)
                self.play(FadeIn(c, shift=UP * 0.2, scale=0.9), run_time=0.4)

        # ---- b03 / b04: roadmap
        nums = [Mono(str(i + 1), size=38, color=FAINT) for i in range(5)]
        names = [T(t, size=38, color=FAINT) for t in ACTS]
        rows_g = []
        for i, (n, t) in enumerate(zip(nums, names)):
            y = 1.9 - i * 0.95
            n.move_to([-4.3, y, 0])
            t.move_to([-3.5, y, 0])
            t.align_to([-3.5, 0, 0], LEFT)
            rows_g.append(VGroup(n, t))
        cap_x = max(t.get_right()[0] for t in names) + 0.6

        def caption(row, text):
            c = T(text, size=28, color=MUTED, slant=ITALIC)
            c.move_to([cap_x, 1.9 - row * 0.95, 0], aligned_edge=LEFT)
            c.align_to([cap_x, 0, 0], LEFT)
            return c

        def light(i):
            return [nums[i].animate.set_color(HILITE), names[i].animate.set_color(INK)]

        live = {}

        def run_captions(b, key, caps_after_mark=None):
            for row, text, word in CAPTIONS[key]:
                hold_to(b, b.at_word(word) - 0.05)
                anims = [FadeIn(caption(row, text), shift=RIGHT * 0.15)]
                new = anims[0].mobject
                old = live.get(row)
                if old is not None:
                    anims = [FadeOut(old)] + anims
                live[row] = new
                self.play(*anims, run_time=0.4)

        with self.beat("b03") as b:
            b.wait(0.6)
            self.play(FadeOut(VGroup(diagram, *chips)), run_time=0.7)
            self.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.2) for r in rows_g], lag_ratio=0.15),
                      run_time=max(0.3, b.until("machine") - 0.1))
            b.wait_until("machine")
            self.play(*light(0), run_time=0.5)
            # interleave captions with the row lights
            hold_to(b, b.at_word("tick") - 0.05)
            run_captions_b03 = CAPTIONS["b03"]
            for row, text, word in run_captions_b03:
                if row == 1 and word == "personality":
                    hold_to(b, b.mark("mind"))
                    self.play(*light(1), run_time=0.5)
                if row == 2:
                    hold_to(b, b.mark("social"))
                    self.play(*light(2), run_time=0.5)
                hold_to(b, b.at_word(word) - 0.05)
                c = caption(row, text)
                old = live.get(row)
                anims = ([FadeOut(old)] if old is not None else []) + [FadeIn(c, shift=RIGHT * 0.15)]
                live[row] = c
                self.play(*anims, run_time=0.4)

        with self.beat("b04", tail=0.3) as b:
            self.play(*light(3), run_time=0.5)
            hold_to(b, b.at_word("real") - 0.05)
            c4 = caption(3, "real data")
            self.play(FadeIn(c4, shift=RIGHT * 0.15), run_time=0.4)
            b.wait_until("measure")
            self.play(*light(4), run_time=0.5)
            hold_to(b, b.at_word("language") - 0.05)
            c5 = caption(4, "output is language")
            self.play(FadeIn(c5, shift=RIGHT * 0.15), run_time=0.4)
        self.play(FadeOut(*self.mobjects), run_time=1.0)
