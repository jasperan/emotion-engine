import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403
from scenes._shared import *  # noqa: E402,F401,F403

PX = 2.9  # centre x of the right-hand panel
C0 = np.array([-3.9, -0.2, 0.0])  # centre of the cycle ring
RING = 1.75
ANG = {"think": 90, "plan": 0, "act": -90, "reflect": 180}


def cycle_node(name: str, dashed: bool = False) -> VGroup:
    lab = T(name, size=28, color=INK)
    box = RoundedRectangle(corner_radius=0.14, width=max(1.35, lab.width + 0.5), height=0.64,
                           stroke_color=ROW, stroke_width=0 if dashed else 2.5,
                           fill_color=PANEL, fill_opacity=1.0)
    a = np.deg2rad(ANG[name])
    box.move_to(C0 + RING * np.array([np.cos(a), np.sin(a), 0]))
    lab.move_to(box).set_z_index(3)
    g = VGroup(box)
    if dashed:
        outline = RoundedRectangle(corner_radius=0.14, width=box.width, height=box.height,
                                   stroke_color=ROW, stroke_width=2.5).move_to(box)
        g.add(DashedVMobject(outline, num_dashes=26, dashed_ratio=0.6))
    g.add(lab)
    g.box, g.label = box, lab
    return g


def cycle_arrow(src: VGroup, dst: VGroup, a_from: int, dashed: bool = False):
    """GRAPH arc along the ring from node src to node dst (clockwise)."""

    def inside(deg, node):
        p = C0 + RING * np.array([np.cos(np.deg2rad(deg)), np.sin(np.deg2rad(deg)), 0])
        c = node.box.get_center()
        return abs(p[0] - c[0]) < node.box.width / 2 + 0.12 and abs(p[1] - c[1]) < node.box.height / 2 + 0.12

    s = a_from
    while inside(s, src):
        s -= 0.5
    e = a_from - 90
    while inside(e, dst):
        e += 0.5
    arc = Arc(radius=RING, start_angle=np.deg2rad(s), angle=-np.deg2rad(s - e), arc_center=C0,
              color=GRAPH, stroke_width=3.5)
    if not dashed:
        arc.add_tip(tip_length=0.2, tip_width=0.2)
        return arc
    dashes = DashedVMobject(arc.copy(), num_dashes=7, dashed_ratio=0.55)
    arc.add_tip(tip_length=0.2, tip_width=0.2)
    return VGroup(dashes, arc.tip)


class S06_Cognition(NarratedScene):
    def at(self, b, t):
        d = t - b.elapsed()
        if d > 0.02:
            b.wait(d)

    def construct(self):
        header = SectionHeader("Part 2 · Inside one mind", "cognition")

        # ----------------------------------------------------------------- cycle (built once)
        n_think, n_plan, n_act = cycle_node("think"), cycle_node("plan"), cycle_node("act")
        n_reflect = cycle_node("reflect", dashed=True)
        a_tp = cycle_arrow(n_think, n_plan, 90)
        a_pa = cycle_arrow(n_plan, n_act, 0)
        a_ar = cycle_arrow(n_act, n_reflect, -90, dashed=True)
        a_rt = cycle_arrow(n_reflect, n_think, 180, dashed=True)
        ring = Circle(radius=RING, stroke_color=FAINT, stroke_width=1.5).move_to(C0)
        token = AgentToken("JM", "Jake", ROW).move_to(C0)

        # ================================================================== b01
        with self.beat("b01") as b:
            b.play(FadeIn(header, shift=DOWN * 0.2), Create(ring), run_time=1.2)
            b.play(FadeIn(token, scale=0.8), run_time=0.6)
            b.wait(b.until_word("cycle"))
            self.play(Indicate(token.initials, color=HILITE), run_time=0.7)
            b.wait_until("think")
            b.play(FadeIn(n_think, scale=0.85), run_time=0.45)
            b.wait_until("plan")
            b.play(Create(a_tp), FadeIn(n_plan, scale=0.85), run_time=0.4)
            b.wait_until("act")
            b.play(Create(a_pa), FadeIn(n_act, scale=0.85), run_time=0.4)
            self.at(b, b.at_word("reflect"))
            b.play(FadeIn(n_reflect, scale=0.85), FadeIn(a_ar), FadeIn(a_rt), FadeOut(ring), run_time=0.6)

        # ================================================================== b02
        think_code = CodeBlock(['{', '  "urgency": "medium",', '  "assessment": "water rising",',
                                '  "top_need": "shelter"', '}'], "json", title="think output")
        think_code.move_to([PX, -0.1, 0])
        with self.beat("b02") as b:
            b.play(FadeIn(think_code, shift=LEFT * 0.3), Indicate(n_think.label, color=HILITE), run_time=0.8)
            lit = None
            for word, line in (("urgency", 1), ("assessment", 2), ("need", 3)):
                self.at(b, b.at_word(word))
                rect = think_code.highlight(line)
                self.play(FadeIn(rect), *([FadeOut(lit)] if lit else []), run_time=0.25)
                lit = rect
            b.wait_until("urgency")
            line1 = think_code.lines_src[1]
            a = line1.index('"medium"')
            old_val = think_code.chars(1, a, len(line1))
            chip = Chip("N 7 → +1 level", HOT, font_size=SMALL).move_to([PX + 0.4, 2.0, 0])
            chip.set_x(old_val.get_center()[0])
            nudge = Arrow(chip.get_bottom(), old_val.get_top() + UP * 0.06, buff=0.05, color=HOT,
                          stroke_width=4, max_tip_length_to_length_ratio=0.3)
            self.play(FadeOut(lit), FadeIn(chip, shift=DOWN * 0.2), run_time=0.4)
            self.play(GrowArrow(nudge), run_time=0.5)
            self.at(b, b.at_word("up"))
            high = Mono('"high",', 20, HOT).align_to(old_val, LEFT)
            high.set_y(think_code.line(1).get_center()[1])
            self.play(FadeOut(old_val), FadeIn(high), run_time=0.5)
            self.at(b, b.at_word("Plan"))
            self.play(Indicate(n_plan.label, color=HILITE), run_time=0.7)

            # ---- plan list + conscientiousness slider
            b.wait_until("steps")
            plan_code = CodeBlock(['{', '  "goal": "reach safety",', '  "steps": [',
                                   '    "gather supplies",', '    "move to the street",',
                                   '    "cross the bridge",', '    "reach the safe hill",',
                                   '    "check on the others"', '  ]', '}'], "json")
            plan_code.move_to([PX, 0.95, 0])
            x0, L = PX - 3.0, 6.0

            def cx(c):
                return x0 + (c - 0.5) / 10 * L

            zones = [(0.5, 3.5, "C 1–3", "1 step"), (3.5, 5.5, "C 4–5", "2 steps"),
                     (5.5, 7.5, "C 6–7", "3 steps"), (7.5, 10.5, "C 8–10", "5 steps")]
            ty = -2.0
            track = VGroup(*[Line([cx(lo) + 0.03, ty, 0], [cx(hi) - 0.03, ty, 0], color=ROW, stroke_width=6)
                             for lo, hi, _, _ in zones])
            ticks = VGroup(*[Line([cx(c), ty - 0.12, 0], [cx(c), ty + 0.12, 0], color=MUTED, stroke_width=2)
                             for c in (3.5, 5.5, 7.5)])
            zlabels = VGroup(*[VGroup(T(k, 20, MUTED), T(v, 20, INK)).arrange(DOWN, buff=0.04)
                               .move_to([cx((lo + hi) / 2), ty - 0.55, 0])
                               for lo, hi, k, v in zones])
            ctr = ValueTracker(9)
            dot = Dot([cx(9), ty, 0], radius=0.13, color=HILITE).set_z_index(5)
            num = DecimalNumber(9, num_decimal_places=0, font_size=26, color=HILITE)
            clabel = VGroup(T("C =", 24, HILITE), num).arrange(RIGHT, buff=0.12)
            clabel.next_to(dot, UP, buff=0.18)
            slider = VGroup(track, ticks, zlabels, dot, clabel)
            self.play(FadeOut(think_code, high, chip, nudge), FadeIn(plan_code, shift=LEFT * 0.3),
                      FadeIn(slider), run_time=0.7)

            def cap(c):
                return 1 if c <= 3.5 else 2 if c <= 5.5 else 3 if c <= 7.5 else 5

            def drive(m):
                c = round(ctr.get_value())
                num.set_value(c)
                dot.move_to([cx(ctr.get_value()), ty, 0])
                clabel.arrange(RIGHT, buff=0.12).next_to(dot, UP, buff=0.18)
                for k in range(5):
                    plan_code.line(3 + k).set_opacity(1.0 if k < cap(c) else 0.18)

            slider.add_updater(drive)
            self.at(b, b.at_word("one"))
            b.play(ctr.animate.set_value(3), run_time=1.0, rate_func=smooth)
            self.at(b, b.at_word("up", 2))
            b.play(ctr.animate.set_value(9), run_time=max(0.6, b.remaining() - 0.15), rate_func=smooth)
            slider.remove_updater(drive)

        # ================================================================== b03
        with self.beat("b03") as b:
            shrink = 0.85
            ruler_y = -0.75
            rx0, rx1 = 0.45, 5.65
            b.play(FadeOut(slider), plan_code.animate.scale(shrink).move_to([PX, 1.5, 0]), run_time=0.6)
            ruler = Line([rx0, ruler_y, 0], [rx1, ruler_y, 0], color=MUTED, stroke_width=3)
            rticks = VGroup(*[Line([x, ruler_y - 0.1, 0], [x, ruler_y + 0.1, 0], color=MUTED, stroke_width=2)
                              for x in np.linspace(rx0, rx1, 7)])
            rlabel = T("steps", 22, MUTED).next_to(ruler, LEFT, buff=0.25)

            def flag(x, y, color):
                pole = Line([x, y, 0], [x, y + 0.5, 0], color=color, stroke_width=4)
                tri = Polygon([x, y + 0.5, 0], [x + 0.35, y + 0.37, 0], [x, y + 0.24, 0],
                              color=color, fill_color=color, fill_opacity=0.9, stroke_width=2)
                return VGroup(pole, tri)

            dflag = flag(3.1, ruler_y, HILITE)
            dlabel = T("deadline", 22, HILITE).next_to(dflag, UP, buff=0.08)
            b.play(Create(ruler), Create(rticks), FadeIn(rlabel), run_time=0.6)
            self.at(b, b.at_word("deadline"))
            b.play(FadeIn(dflag, shift=DOWN * 0.2), FadeIn(dlabel), run_time=0.5)

            # calm / anxious rows
            y_calm, y_anx = -1.55, -2.4
            calm_lab = T("calm", 24, PROJ).move_to([-0.75, y_calm, 0])
            anx_lab = T("anxious", 24, HOT).move_to([-0.55, y_anx, 0])
            calm_bar = Line([rx0, y_calm, 0], [5.3, y_calm, 0], color=PROJ, stroke_width=5)
            anx_bar = Line([rx0, y_anx, 0], [1.6, y_anx, 0], color=HOT, stroke_width=5)
            calm_flag = flag(5.3, y_calm, PROJ)
            anx_flag = flag(1.6, y_anx, HOT)
            replan = Chip("replan after 1 failure", HOT, font_size=SMALL).move_to([3.95, y_anx + 0.05, 0])
            b.wait_until("patience")
            b.play(FadeOut(dflag), FadeOut(dlabel), FadeIn(calm_lab, shift=RIGHT * 0.2),
                   Create(calm_bar), run_time=1.2)
            b.play(FadeIn(calm_flag, shift=DOWN * 0.2), run_time=0.4)
            self.at(b, b.at_word("Anxious"))
            b.play(FadeIn(anx_lab, shift=RIGHT * 0.2), Create(anx_bar), run_time=0.6)
            b.play(FadeIn(anx_flag, shift=DOWN * 0.2), run_time=0.3)
            self.at(b, b.at_word("replan"))
            b.play(FadeIn(replan, shift=LEFT * 0.3), run_time=0.5)

            # prompt line
            b.wait_until("must")
            region = VGroup(ruler, rticks, rlabel, calm_lab, anx_lab, calm_bar, anx_bar, calm_flag,
                            anx_flag, replan)
            prompt_txt = Mono("YOU MUST execute this plan step NOW", 22, DOC)
            prompt_box = RoundedRectangle(corner_radius=0.12, width=prompt_txt.width + 0.6, height=0.75,
                                          stroke_color=DOC, stroke_width=2.5, fill_color=PANEL,
                                          fill_opacity=1.0).move_to([PX, -1.7, 0])
            prompt_txt.move_to(prompt_box).set_z_index(3)
            prompt = VGroup(prompt_box, prompt_txt)
            ptitle = T("act prompt", 22, MUTED).next_to(prompt_box, UP, buff=0.1, aligned_edge=LEFT)
            self.play(FadeOut(region), Indicate(n_act.label, color=HILITE), run_time=0.5)
            self.play(FadeIn(prompt, shift=LEFT * 1.4), FadeIn(ptitle), run_time=0.7)
            hl = plan_code.highlight(3)
            marker = Mono(">>>", 22, HILITE).next_to(plan_code.line(3), LEFT, buff=0.15)
            marker.set_x(plan_code.panel.get_left()[0] - 0.4)
            self.at(b, b.at_word("pending"))
            b.play(FadeIn(hl), FadeIn(marker, shift=RIGHT * 0.2), run_time=0.5)
            self.at(b, b.at_word("execute"))
            self.play(Indicate(prompt_txt, color=HILITE), run_time=0.8)

        # ================================================================== b04
        act_lines = ['{', '  "action": "help",', '  "speech": "Grab the rope!",',
                     '  "thought": "the bridge is failing",', '  "emotion": "determined",',
                     '  "move_to": "bridge",', '  "stress_level": 6', '}']
        bad_lines = act_lines[:6] + ['  "stress_level": "very high"', '}']
        act_code = CodeBlock(act_lines, "json", title="act output").move_to([PX, 0.55, 0])
        with self.beat("b04", tail=0.1) as b:
            b.play(FadeOut(plan_code), FadeOut(prompt), FadeOut(ptitle), FadeOut(hl), FadeOut(marker),
                   Indicate(n_act.label, color=HILITE), run_time=0.8)
            self.at(b, b.at_word("JSON"))
            b.play(FadeIn(act_code, shift=LEFT * 0.3), run_time=0.9)
            lit = None
            for word, line in (("action", 1), ("speech", 2), ("thought", 3), ("emotion", 4),
                               ("move", 5), ("stress", 6)):
                self.at(b, b.at_word(word))
                rect = act_code.highlight(line)
                self.play(FadeIn(rect), *([FadeOut(lit)] if lit else []), run_time=0.2)
                lit = rect

            # invalid -> retry -> valid
            b.wait_until("retry")
            bad_code = CodeBlock(bad_lines, "json", title="act output").move_to(act_code)
            bad_hl = bad_code.highlight(6, color=HOT)
            stamp = Stamp("invalid", HOT, size=30).move_to(bad_code.panel.get_top() + RIGHT * 1.9 + UP * 0.6)
            self.play(FadeOut(lit), FadeOut(act_code), FadeIn(bad_code), run_time=0.4)
            self.play(FadeIn(bad_hl), FadeIn(stamp, scale=1.5), run_time=0.4)
            self.at(b, b.at_word("model"))
            llm = Chip("LLM", DOC, font_size=BODY - 4).move_to([0.7, -2.6, 0])
            back = CurvedArrow(bad_code.panel.get_bottom() + LEFT * 1.5 + DOWN * 0.08,
                               llm.get_right() + RIGHT * 0.05, angle=-TAU / 5, color=DOC, stroke_width=4)
            b.play(FadeIn(llm, shift=UP * 0.2), Create(back), run_time=0.9)
            self.at(b, b.at_word("retry"))
            rlab = T("retry + error", 24, DOC).move_to([3.6, -1.8, 0])
            b.play(FadeIn(rlab, shift=UP * 0.15), run_time=0.5)
            self.at(b, b.at_word("error"))
            err = Mono("stress_level: not a number", 20, HOT).move_to([4.3, -2.6, 0])
            b.play(FadeIn(err, shift=LEFT * 0.2), run_time=0.5)
            self.at(b, b.at_word("pasted"))
            act_code2 = CodeBlock(act_lines, "json", title="act output").move_to(act_code)
            ok = Stamp("valid", PROJ, size=30).move_to(act_code2.panel.get_top() + RIGHT * 1.9 + UP * 0.6)
            self.play(FadeOut(bad_code), FadeOut(bad_hl), FadeOut(stamp), FadeIn(act_code2),
                      FadeOut(err), FadeOut(rlab), run_time=0.5)
            self.play(FadeIn(ok, scale=1.5), run_time=0.4)
            self.at(b, b.at_word("After"))
            defensive = Chip("defensive parsing", DOC, font_size=SMALL + 2).move_to([4.55, -2.6, 0])
            b.play(FadeIn(defensive, shift=UP * 0.2), run_time=0.5)
            self.at(b, b.at_word("defensive"))
            self.play(Indicate(defensive.label, color=HILITE), run_time=0.7)
            self.at(b, b.duration - 0.95)
            b.play(FadeOut(*self.mobjects), run_time=0.9)
