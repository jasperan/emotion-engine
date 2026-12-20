import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403
from scenes._shared import *  # noqa: E402,F401,F403
from script import LEXICON, PERSONAS  # noqa: E402


def wt(b, t):
    """Hold until beat-relative time t (seconds)."""
    b.wait(max(0.0, t - b.elapsed()))


def pl(scene, b, t_end, *anims, **kw):
    """Play anims so they finish at beat-relative time t_end."""
    scene.play(*anims, run_time=max(0.2, t_end - b.elapsed()), **kw)


def halo(label, buff=0.0):
    """Black outline behind text so it stays legible over grid lines."""
    label.set_stroke(BLACK, width=6, background=True)
    return label


class S08_Emotion(NarratedScene):
    def construct(self):
        hdr = SectionHeader("Part 2 · Inside one mind", "emotion")

        plane = VAPlane(side=5.6).move_to([0, -0.35, 0])
        P = plane.c2p

        vx, va = ValueTracker(-0.6), ValueTracker(0.7)
        dot = always_redraw(lambda: Dot(P(vx.get_value(), va.get_value()), radius=0.15,
                                        color=ROW).set_z_index(5))
        pos = lambda: (vx.get_value(), va.get_value())  # noqa: E731

        # ------------------------------------------------------------------ b01
        with self.beat("b01") as b:
            meter = StressMeter(6, height=2.6, caption="stress").move_to([0, -0.4, 0])
            self.play(FadeIn(hdr), FadeIn(meter, shift=UP * 0.2), run_time=0.7)
            pl(self, b, 1.5, meter.set_value(9))
            pl(self, b, 2.3, meter.set_value(2))
            pl(self, b, b.mark("plane"), FadeOut(meter, shift=DOWN * 0.2))
            b.wait_until("plane")
            self.play(Create(plane.grid), Create(plane.axes), run_time=1.5)
            agent_lbl = T("agent", size=20, color=ROW).move_to(P(-0.6, 0.7) + RIGHT * 0.55 + UP * 0.05)
            halo(agent_lbl)
            wt(b, 5.0)
            self.play(FadeIn(dot, scale=0.3), FadeIn(agent_lbl), run_time=0.8)
            b.wait_until("val")
            self.play(FadeIn(plane.val_labels, shift=UP * 0.15), run_time=0.7)
            self.play(Indicate(plane.val_labels, color=HILITE), run_time=0.9)
            b.wait_until("aro")
            self.play(FadeIn(plane.aro_labels, shift=LEFT * 0.15), run_time=0.7)
            self.play(Indicate(plane.aro_labels, color=HILITE), run_time=0.9)

        # ------------------------------------------------------------------ b02
        p0 = np.array([-0.6, 0.7])
        base = np.array([0.18, -0.02])
        p1 = p0 + 0.3 * (base - p0)
        p2 = p1 + 0.3 * (base - p1)
        sarah = PERSONAS["Sarah Chen"]
        with self.beat("b02") as b:
            tok = AgentToken("SC", "Sarah", accent=ROW, radius=0.38).move_to([-4.4, 1.3, 0])
            traits = Mono(f"A{sarah['A']}  N{sarah['N']}  E{sarah['E']}", size=20, color=MUTED)
            traits.next_to(tok, DOWN, buff=0.2)
            self.play(FadeOut(agent_lbl), FadeIn(tok, shift=RIGHT * 0.3), run_time=0.7)
            self.play(FadeIn(traits, shift=UP * 0.1), run_time=0.6)
            wt(b, 2.2)
            self.play(Indicate(traits, color=HILITE), run_time=0.9)
            b.wait_until("base")
            ring = Circle(radius=0.2, stroke_color=PROJ, stroke_width=5).move_to(P(*base))
            ring_lbl = halo(T("baseline", size=20, color=PROJ)).next_to(ring, UR, buff=0.02)
            rest = VGroup(T(f"valence {base[0]:.2f}", size=20, color=PROJ),
                          T(f"arousal \u2212{abs(base[1]):.2f}", size=20, color=PROJ)).arrange(
                DOWN, aligned_edge=LEFT, buff=0.12).next_to(traits, DOWN, buff=0.3)
            self.play(GrowFromCenter(ring), FadeIn(ring_lbl, shift=LEFT * 0.2),
                      FadeIn(rest, shift=UP * 0.1), run_time=0.9)
            self.play(Indicate(ring_lbl, color=HILITE), run_time=0.8)
            decay_lbl = Mono("decay = 0.3", size=20, color=MUTED).move_to([-4.4, -1.4, 0])
            b.wait_until("decay")
            self.play(FadeIn(decay_lbl, shift=UP * 0.1), run_time=0.4)
            tr1 = DashedLine(P(*p0), P(*p1), color=MUTED, dash_length=0.1, stroke_width=3)
            self.play(vx.animate.set_value(p1[0]), va.animate.set_value(p1[1]), Create(tr1),
                      run_time=1.1)
            l1 = halo(T("30%", size=20, color=MUTED)).next_to(tr1.get_center(), UR, buff=0.08)
            self.play(FadeIn(l1), run_time=0.3)
            wt(b, b.mark("decay") + 2.8)
            tr2 = DashedLine(P(*p1), P(*p2), color=MUTED, dash_length=0.1, stroke_width=3)
            self.play(vx.animate.set_value(p2[0]), va.animate.set_value(p2[1]), Create(tr2),
                      run_time=1.1)
            l2 = halo(T("30%", size=20, color=MUTED)).next_to(tr2.get_center(), UR, buff=0.08)
            self.play(FadeIn(l2), run_time=0.3)

        # ------------------------------------------------------------------ b03
        with self.beat("b03") as b:
            self.play(FadeOut(VGroup(tr1, tr2, l1, l2, decay_lbl)),
                      Flash(dot, color=HILITE, flash_radius=0.4), run_time=0.9)
            b.wait_until("stress")

            def push(dv, da, color, text, side, t_end):
                x, y = pos()
                k = 2.5  # drawn arrow exaggerated x2.5 (illustrative); dot moves the true amount
                a = Arrow(P(x, y), P(x + k * dv, y + k * da), buff=0, color=color, stroke_width=6,
                          tip_length=0.2, max_tip_length_to_length_ratio=0.5).set_z_index(4)
                lab = halo(T(text, size=22, color=color))
                lab.next_to(P(x + k * dv, y + k * da), side, buff=0.2)
                self.play(GrowArrow(a), vx.animate.set_value(x + dv), va.animate.set_value(y + da),
                          run_time=0.8)
                self.play(FadeIn(lab, shift=-side * 0.15), run_time=0.4)
                return a, lab

            a1, l1 = push(-0.08, 0.24, HOT, "stress > 5", LEFT, 0)
            wt(b, b.mark("helped") - 0.3)
            self.play(FadeOut(l1), a1.animate.set_opacity(0.35), run_time=0.3)
            b.wait_until("helped")
            a2, l2 = push(0.2, 0.0, PROJ, "helped +0.2", RIGHT, 0)
            wt(b, b.mark("danger") - 0.3)
            self.play(FadeOut(l2), a2.animate.set_opacity(0.35), run_time=0.3)
            b.wait_until("danger")
            a3, l3 = push(-0.12, 0.18, HOT, "danger", LEFT, 0)

        # ------------------------------------------------------------------ b04
        with self.beat("b04") as b:
            pts, lbls = {}, {}
            where = {"panic": UP, "fear": DOWN, "despair": DOWN, "calm": UP, "relieved": DOWN,
                     "grateful": UP}
            for name, (v, a) in LEXICON.items():
                pts[name] = Dot(P(v, a), radius=0.08, color=DOC)
                lbls[name] = halo(T(name, size=20, color=DOC)).next_to(pts[name], where[name],
                                                                     buff=0.12)
            self.play(FadeOut(VGroup(a1, a2, a3, l3)),
                      LaggedStart(*[AnimationGroup(FadeIn(pts[n], scale=0.3), FadeIn(lbls[n]))
                                    for n in LEXICON], lag_ratio=0.25), run_time=1.9)
            b.wait_until("lexicon")
            chip = Chip("emotion: panic", DOC, font_size=24).move_to([4.35, 1.5, 0])
            pull = Mono("pull = 0.5", size=20, color=MUTED).next_to(chip, DOWN, buff=0.3)
            self.play(FadeIn(chip, shift=LEFT * 0.3), run_time=0.5)
            x, y = pos()
            tx, ty = LEXICON["panic"]
            dl = DashedLine(P(x, y), P(tx, ty), color=DOC, dash_length=0.1, stroke_width=3)
            self.play(Create(dl), run_time=0.5)
            self.play(vx.animate.set_value((x + tx) / 2), va.animate.set_value((y + ty) / 2),
                      run_time=1.3)
            self.play(FadeIn(pull, shift=UP * 0.1), Indicate(lbls["panic"], color=HILITE),
                      run_time=0.8)
            b.wait_until("coords")
            coords = halo(T("(\u22120.85, 0.95)", size=22, color=HILITE))
            coords.next_to(lbls["panic"], RIGHT, buff=0.2)
            self.play(FadeIn(coords, shift=LEFT * 0.2), Flash(pts["panic"], color=HILITE,
                                                              flash_radius=0.3), run_time=0.7)
            self.play(Indicate(coords, color=HILITE, scale_factor=1.1), run_time=0.9)

        # ------------------------------------------------------------------ b05
        with self.beat("b05", tail=0.95) as b:
            stage = [plane, dot, ring, ring_lbl, tok, traits, rest, chip, pull, dl, coords,
                     *pts.values(), *lbls.values()]
            self.play(*[FadeOut(m) for m in stage], run_time=0.6)

            ell = Ellipse(width=11.8, height=4.7, stroke_color=GRAPH, stroke_width=2).move_to(
                [0, 0.4, 0])
            ml = AgentToken("MW", "Mei-Lin", accent=ROW, radius=0.45).move_to([-3.9, 0.6, 0])
            sa = AgentToken("SC", "Sarah", accent=ROW, radius=0.45).move_to([3.9, 0.6, 0])
            jk = AgentToken("JM", "Jake", accent=ROW, radius=0.45).move_to([0, -1.0, 0])
            nums = {}

            def make_num(key, tr, tok_):
                def f():
                    v = tr.get_value()
                    n = Integer(int(round(v)), font_size=44, color=stress_color(v))
                    n.next_to(tok_.circle, UP, buff=0.18)
                    return n
                return always_redraw(f)

            trk = {"ml": ValueTracker(8), "jk": ValueTracker(6), "sa": ValueTracker(2)}
            numbers = {"ml": make_num("ml", trk["ml"], ml), "jk": make_num("jk", trk["jk"], jk),
                       "sa": make_num("sa", trk["sa"], sa)}
            self.play(Create(ell), LaggedStart(*[FadeIn(t, scale=0.6) for t in (ml, jk, sa)],
                                               lag_ratio=0.3),
                      LaggedStart(*[FadeIn(numbers[k]) for k in ("ml", "jk", "sa")], lag_ratio=0.3),
                      run_time=1.2)
            # flow
            b.wait_until("flow")
            panic_arrow = Arrow(ml.circle.get_right() + RIGHT * 0.1, sa.circle.get_left() + LEFT * 0.1,
                                buff=0, color=HOT, stroke_width=10, tip_length=0.3,
                                max_tip_length_to_length_ratio=0.2)
            panic_lbl = Mono("panic_spread", size=20, color=HOT).next_to(panic_arrow, DOWN, buff=0.15)
            panic_lbl.shift(LEFT * 1.4)
            self.play(GrowArrow(panic_arrow), FadeIn(panic_lbl, shift=UP * 0.1), run_time=1.0)
            wt(b, b.at_word("flows"))
            self.play(trk["sa"].animate.set_value(3), Indicate(numbers["sa"], color=HOT),
                      run_time=1.0)
            chips = []
            for word, txt in (("extraversion", "E"), ("neuroticism", "N"), ("trust", "trust")):
                c = Chip(txt, GRAPH, font_size=24)
                chips.append((word, c))
            row = VGroup(*[c for _, c in chips]).arrange(RIGHT, buff=0.35).move_to(
                [0, 1.15, 0])
            for word, c in chips:
                wt(b, b.at_word(word) - 0.1)
                self.play(FadeIn(c, shift=DOWN * 0.25), run_time=0.5)
            b.wait_until("calm")
            calm_arrow = Arrow(sa.circle.point_at_angle(np.radians(235)) + DL * 0.05,
                               jk.circle.get_right() + RIGHT * 0.1, buff=0.05, color=PROJ,
                               stroke_width=5, tip_length=0.25)
            calm_lbl = Mono("calm_anchor \u00d70.5", size=20, color=PROJ)
            calm_lbl.move_to([3.0, -0.75, 0])
            self.play(GrowArrow(calm_arrow), FadeIn(calm_lbl, shift=UP * 0.1), run_time=0.9)
            self.play(trk["jk"].animate.set_value(5), Indicate(numbers["jk"], color=PROJ),
                      run_time=0.9)
            wt(b, b.at_word("Panic") - 0.15)
            motto = T("panic is easier to catch than composure", size=BODY, color=HILITE,
                      slant=ITALIC).move_to([0, -2.65, 0])
            self.play(Write(motto), run_time=0.8)
            wt(b, b.duration + 0.3)
            self.play(FadeOut(*self.mobjects), run_time=0.6)
