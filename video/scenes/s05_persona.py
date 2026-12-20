import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403
from scenes._shared import *  # noqa: E402,F401,F403
from script import PERSONAS, RESPOND_TERMS, RESPOND_BOBBY, RESPOND_VICTOR  # noqa: E402

BOBBY = PERSONAS["Bobby Williams"]

# ---- persona card geometry
CARD_C = np.array([-3.05, -0.3, 0])
CARD_W, CARD_H = 6.7, 5.1
TRACK_X0, TRACK_UNIT = -3.35, 0.28
ROW_Y0, ROW_DY = 0.75, 0.47
TRAITS = [  # label, key, colour
    ("openness", "O", ROW), ("conscientiousness", "C", ROW), ("extraversion", "E", ROW),
    ("agreeableness", "A", ROW), ("neuroticism", "N", ROW),
    ("risk tolerance", "risk", GRAPH), ("empathy", "empathy", GRAPH), ("leadership", "lead", GRAPH),
]

# ---- waterfall geometry
YB, YS = -2.65, 4.4          # baseline y, units of y per 1.0 probability
COL_W, PITCH = 0.7, 0.8
X0_BOBBY, X0_VICTOR = -5.4, 0.55
AXIS_X = -6.0
ABBR = {"extraversion": "E", "neuroticism": "N", "leadership": "lead"}


def _at(b, t):
    b.wait(max(0.0, t - b.elapsed()))


def _base_label(name, x, y, size=22):
    """Left-aligned label whose baseline sits at a fixed offset below y (descenders don't shift it)."""
    lab = T(name, size=size, color=INK).move_to([x, y, 0], aligned_edge=LEFT)
    desc = T("pH", size=size).height - T("H", size=size).height
    base = lab.get_bottom()[1] + (desc if any(c in name for c in "gpqyj") else 0.0)
    lab.shift(UP * ((y - 0.1) - base))
    return lab


def _py(p):
    return YB + p * YS


def _initials(name):
    p = name.split()
    return (p[0][0] + p[-1][0]).upper()


class HealthMeter(VGroup):
    """Vertical 0..10 meter; high health is good (PROJ), low is HOT."""

    def __init__(self, value=10, height=1.9, width=0.24, caption="health"):
        super().__init__()
        self.tracker = ValueTracker(value)
        self.frame = RoundedRectangle(corner_radius=0.06, width=width, height=height,
                                      stroke_color=MUTED, stroke_width=2)
        ticks = VGroup(*[Line(LEFT * width * 0.25, RIGHT * width * 0.25, stroke_color=FAINT,
                              stroke_width=1.5).move_to(self.frame.get_bottom() + UP * height * k / 10)
                         for k in range(1, 10)])

        def col(v):
            return PROJ if v >= 6.5 else (DOC if v >= 3.5 else HOT)

        def _fill():
            v = max(0.0, min(10.0, self.tracker.get_value()))
            h = max(0.001, height * v / 10)
            r = Rectangle(width=width - 0.06, height=h, stroke_width=0, fill_color=col(v),
                          fill_opacity=0.9)
            r.move_to(self.frame.get_bottom() + UP * (h / 2))
            return r

        def _num():
            v = self.tracker.get_value()
            n = Integer(round(v), font_size=26, color=col(v))
            n.next_to(self.frame, UP, buff=0.1)
            return n

        self.fill = always_redraw(_fill)
        self.number = always_redraw(_num)
        self.caption = T(caption, size=20, color=MUTED).next_to(self.frame, DOWN, buff=0.1)
        self.add(self.frame, ticks, self.fill, self.number, self.caption)

    def set_value(self, v):
        return self.tracker.animate.set_value(v)


def _mini_card(initials, name):
    tok = AgentToken(initials, None, accent=ROW)
    lab = T(name, size=26, color=INK)
    box = RoundedRectangle(corner_radius=0.16, width=2.3, height=0.8, stroke_color=ROW, stroke_width=2.5,
                           fill_color=PANEL, fill_opacity=1)
    tok.move_to(box.get_left() + RIGHT * 0.5)
    lab.next_to(tok, RIGHT, buff=0.2)
    return VGroup(box, tok, lab)


class Waterfall:
    """One p(respond) waterfall. Segment i (0 = base) spans [cum_{i-1}, cum_i]."""

    def __init__(self, values, x0):
        self.values = values
        self.x0 = x0
        self.xs = [x0 + PITCH * i for i in range(7)]
        cum, c = [], 0.0
        for v in values:
            c += v
            cum.append(c)
        self.cum = cum
        self.total = cum[-1]
        self.segs, self.labels, self.conns = [], [], []
        for i, v in enumerate(values):
            lo, hi = (0.0, v) if i == 0 else ((cum[i - 1], cum[i]) if v >= 0 else (cum[i], cum[i - 1]))
            colr = ROW if i == 0 else (PROJ if v >= 0 else HOT)
            h = max((hi - lo) * YS, 0.012)
            r = Rectangle(width=COL_W, height=h, stroke_width=0, fill_color=colr, fill_opacity=0.95)
            r.move_to([self.xs[i], _py(lo) + h / 2, 0])
            self.segs.append(r)
            txt = f"{v:.2f}" if i == 0 else (f"+{v:.2f}" if v > 0 else (f"\u2212{abs(v):.2f}" if v < 0 else "0.00"))
            lab = T(txt, size=20, color=colr if v != 0 else MUTED)
            if i > 0 and v < 0 and h >= 0.45:
                lab.move_to(r)
                lab.set_color(BG).set_z_index(3)
            elif i > 0 and v < 0:
                lab.next_to(r, DOWN, buff=0.08)
            else:
                lab.next_to(r, UP, buff=0.08)
            self.labels.append(lab)
        for i in range(6):
            y = _py(cum[i])
            self.conns.append(DashedLine([self.xs[i] + COL_W / 2, y, 0], [self.xs[i + 1] - COL_W / 2, y, 0],
                                         stroke_color=MUTED, stroke_width=2, dash_length=0.06))
        # total column driven by a tracker (bar + counter)
        self.tt = ValueTracker(0.0)
        self.total_bar = always_redraw(self._total_bar)
        self.total_label = always_redraw(self._total_label)
        self.col_labels = [T(self._abbr(n), size=20, color=MUTED).move_to([x, YB - 0.33, 0])
                           for n, x in zip(RESPOND_TERMS + ["total"], self.xs)]

    @staticmethod
    def _abbr(n):
        return ABBR.get(n, n)

    def _total_bar(self):
        h = max(self.tt.get_value() * YS, 0.001)
        r = Rectangle(width=COL_W, height=h, stroke_width=0, fill_color=ROW, fill_opacity=0.95)
        r.move_to([self.xs[6], YB + h / 2, 0])
        return r

    def _total_label(self):
        d = DecimalNumber(self.tt.get_value(), num_decimal_places=2, font_size=30,
                          color=self.total_color)
        d.next_to([self.xs[6], YB + max(self.tt.get_value() * YS, 0.001), 0], UP, buff=0.1)
        return d

    total_color = INK

    def freeze_total(self):
        self.total_bar.clear_updaters()
        self.total_label.clear_updaters()


class S05_Persona(NarratedScene):
    def construct(self):
        play_chapter_card(self, "Part 2", "Inside one mind")
        header = SectionHeader("Part 2 · Inside one mind", "personality")

        # ================================================================= persona card
        card = RoundedRectangle(corner_radius=0.2, width=CARD_W, height=CARD_H, stroke_color=ROW,
                                stroke_width=2.5, fill_color=PANEL, fill_opacity=1).move_to(CARD_C)
        card.set_z_index(-2)
        top = CARD_C[1] + CARD_H / 2
        tok_bw = AgentToken("BW", None, accent=ROW).move_to([-5.85, top - 0.55, 0])
        title = VGroup(T("Bobby Williams", size=30, color=INK, weight=BOLD),
                       T("retired firefighter", size=22, color=MUTED))
        title.arrange(DOWN, buff=0.08, aligned_edge=LEFT)
        title.next_to(tok_bw, RIGHT, buff=0.25)

        trk, labs, tracks, nums, bars = [], [], [], [], []
        for i, (name, key, colr) in enumerate(TRAITS):
            y = ROW_Y0 - ROW_DY * i
            lab = _base_label(name, -6.1, y)
            track = Rectangle(width=10 * TRACK_UNIT, height=0.3, stroke_color=FAINT, stroke_width=1.5,
                              fill_opacity=0).move_to([TRACK_X0 + 5 * TRACK_UNIT, y, 0])
            tr = ValueTracker(0)

            def mk_bar(tr=tr, y=y, colr=colr):
                w = max(tr.get_value() * TRACK_UNIT, 0.001)
                r = Rectangle(width=w, height=0.3, stroke_width=0, fill_color=colr, fill_opacity=0.95)
                r.move_to([TRACK_X0 + w / 2, y, 0])
                return r

            def mk_num(tr=tr, y=y):
                v = tr.get_value()
                n = Integer(round(v), font_size=24, color=INK)
                n.move_to([TRACK_X0 + 10 * TRACK_UNIT + 0.35, y, 0])
                if v < 0.5:
                    n.set_opacity(0)
                return n

            trk.append(tr)
            labs.append(lab)
            tracks.append(track)
            bars.append(always_redraw(mk_bar))
            nums.append(always_redraw(mk_num))
        scale_lo = T("1", size=20, color=MUTED).next_to(tracks[0], UP, buff=0.12).align_to(tracks[0], LEFT)
        scale_hi = T("10", size=20, color=MUTED).next_to(tracks[0], UP, buff=0.12).align_to(tracks[0], RIGHT)
        scale_lo.shift(RIGHT * 0.0)

        # ================================================================= body panel
        BODY_C = np.array([3.6, CARD_C[1], 0])
        body = RoundedRectangle(corner_radius=0.2, width=5.5, height=CARD_H, stroke_color=ROW,
                                stroke_width=2.5, fill_color=PANEL, fill_opacity=1).move_to(BODY_C)
        body.set_z_index(-2)
        body_title = T("body", size=28, color=INK, weight=BOLD).move_to([BODY_C[0], top - 0.4, 0])
        sm = StressMeter(BOBBY["stress"], height=1.9, caption="stress").move_to([1.9, 0.3, 0])
        hm = HealthMeter(BOBBY["health"], height=1.9).move_to([3.4, 0.3, 0])
        inv = DashedVMobject(RoundedRectangle(corner_radius=0.1, width=1.7, height=1.9),
                             num_dashes=30, dashed_ratio=0.6).set_stroke(MUTED, 2.5).move_to([5.1, 0.3, 0])
        inv_cap = T("inventory", size=20, color=MUTED).next_to(inv, DOWN, buff=0.1)
        inv_empty = T("empty", size=22, color=MUTED, slant=ITALIC).move_to(inv)
        loc_lab = T("location", size=22, color=MUTED)
        loc_chip = Chip("street", ROW, font_size=SMALL)
        VGroup(loc_lab, loc_chip).arrange(RIGHT, buff=0.3).move_to([BODY_C[0], -2.1, 0])

        # ================================================================= b01
        with self.beat("b01") as b:
            self.play(FadeIn(header, shift=DOWN * 0.2), Create(card), run_time=0.9)
            self.play(FadeIn(tok_bw, scale=0.8), Write(title), run_time=0.8)
            self.add(*bars, *nums)
            self.play(LaggedStart(*[FadeIn(VGroup(labs[i], tracks[i]), shift=RIGHT * 0.15) for i in range(5)],
                                  lag_ratio=0.12), run_time=0.9)
            for i, w in enumerate(["openness", "conscientiousness", "extraversion", "agreeableness",
                                   "neuroticism"]):
                _at(b, b.at_word(w))
                self.play(trk[i].animate.set_value(BOBBY[TRAITS[i][1]]), run_time=0.5)
            _at(b, b.at_word("one"))
            self.play(FadeIn(scale_lo, shift=DOWN * 0.1), run_time=0.3)
            _at(b, b.at_word("ten"))
            self.play(FadeIn(scale_hi, shift=DOWN * 0.1), run_time=0.3)
            b.wait_until("extra")
            self.play(LaggedStart(*[FadeIn(VGroup(labs[i], tracks[i]), shift=RIGHT * 0.15) for i in (5, 6, 7)],
                                  lag_ratio=0.15), run_time=0.5)
            for i, w in zip((5, 6, 7), ["risk", "empathy", "leadership"]):
                _at(b, b.at_word(w))
                self.play(trk[i].animate.set_value(BOBBY[TRAITS[i][1]]), run_time=0.45)

        # ================================================================= b02
        with self.beat("b02") as b:
            self.play(FadeIn(body, scale=0.97), FadeIn(body_title), run_time=0.7)
            self.play(FadeIn(sm, shift=UP * 0.15), run_time=0.6)
            _at(b, b.at_word("health"))
            self.play(FadeIn(hm, shift=UP * 0.15), run_time=0.6)
            _at(b, b.at_word("inventory"))
            self.play(FadeIn(inv), FadeIn(inv_cap), FadeIn(inv_empty), run_time=0.6)
            _at(b, b.at_word("location"))
            self.play(FadeIn(loc_lab, shift=RIGHT * 0.1), FadeIn(loc_chip, shift=LEFT * 0.1), run_time=0.6)
            b.wait_until("change")
            self.play(sm.set_value(5), hm.set_value(6), run_time=0.6, rate_func=smooth)
            self.play(sm.set_value(3), hm.set_value(7), run_time=0.6, rate_func=smooth)

        # ================================================================= chart scaffolding
        mini_b = _mini_card("BW", "Bobby")
        mini_b.move_to([-4.0, 2.3, 0])
        y_axis = Line([AXIS_X, YB, 0], [AXIS_X, _py(1.0), 0], stroke_color=MUTED, stroke_width=2.5)
        base_line = Line([AXIS_X, YB, 0], [5.8, YB, 0], stroke_color=FAINT, stroke_width=2)
        ticks, tick_labs = VGroup(), VGroup()
        for v in (0.0, 0.5, 1.0):
            ticks.add(Line([AXIS_X - 0.08, _py(v), 0], [AXIS_X + 0.08, _py(v), 0], stroke_color=MUTED,
                           stroke_width=2.5))
            tick_labs.add(T(f"{v:g}" if v else "0", size=20, color=MUTED).next_to([AXIS_X - 0.1, _py(v), 0], LEFT, buff=0.08))
        floor_line = DashedLine([AXIS_X, _py(0.1), 0], [5.8, _py(0.1), 0], stroke_color=MUTED,
                                stroke_width=2, dash_length=0.14)
        ceil_line = DashedLine([AXIS_X, _py(0.9), 0], [5.8, _py(0.9), 0], stroke_color=MUTED,
                               stroke_width=2, dash_length=0.14)
        floor_lab = T("floor", size=20, color=MUTED).move_to([6.22, _py(0.1), 0])
        ceil_lab = T("ceiling", size=20, color=MUTED).move_to([6.22, _py(0.9), 0])
        floor_v = T("0.1", size=20, color=MUTED).next_to([AXIS_X - 0.1, _py(0.1), 0], LEFT, buff=0.08)
        ceil_v = T("0.9", size=20, color=MUTED).next_to([AXIS_X - 0.1, _py(0.9), 0], LEFT, buff=0.08)
        chart_title = Tx(r"p(\mathrm{respond})", size=44, color=INK).move_to([-0.3, 2.3, 0])

        wf_b = Waterfall(RESPOND_BOBBY, X0_BOBBY)
        wf_b.total_color = INK
        wf_v = Waterfall(RESPOND_VICTOR, X0_VICTOR)
        wf_v.total_color = HILITE

        # ================================================================= b03
        with self.beat("b03") as b:
            # persona card shrinks into a compact identity chip
            self.play(FadeOut(VGroup(title, *labs, *tracks, scale_lo, scale_hi)),
                      FadeOut(*bars, *nums), FadeOut(body, body_title, sm, hm, inv, inv_cap, inv_empty,
                                                     loc_lab, loc_chip),
                      ReplacementTransform(card, mini_b[0]), tok_bw.animate.move_to(mini_b[1]),
                      run_time=1.0)
            self.add(mini_b)
            self.remove(tok_bw)
            self.play(FadeIn(mini_b[2], shift=RIGHT * 0.15), run_time=0.5)
            self.play(Create(y_axis), Create(base_line), FadeIn(ticks), FadeIn(tick_labs), run_time=1.0)
            _at(b, b.at_word("decision"))
            self.play(Circumscribe(mini_b[0], color=HILITE, time_width=1.0), run_time=0.8)
            b.wait_until("respond")
            self.play(Write(chart_title), Create(floor_line), Create(ceil_line), FadeIn(floor_lab),
                      FadeIn(ceil_lab), FadeIn(floor_v), FadeIn(ceil_v), run_time=1.0)
            b.wait_until("base")
            self.play(GrowFromEdge(wf_b.segs[0], DOWN), FadeIn(wf_b.labels[0], shift=UP * 0.1),
                      FadeIn(wf_b.col_labels[0]), run_time=0.8)

        # ================================================================= b04
        formulas = [
            ("+ 0.05 × (E − 5)", None),
            ("+ 0.08 × (N − 5)", "if events"),
            ("+ 0.03 × (lead − 5)", None),
            ("+ 0.05 × (stress − 5)", None),
            ("+ min(0.1 × others, 0.3)", None),
        ]
        FY0, FDY, FX = 0.55, 0.55, 1.1
        f_mobs, f_notes = [], []
        for i, (txt, note) in enumerate(formulas):
            m = Mono(txt, size=22, color=INK).move_to([FX, FY0 - FDY * i, 0], aligned_edge=LEFT)
            f_mobs.append(m)
            n = None
            if note:
                n = T(note, size=22, color=MUTED, slant=ITALIC).next_to(m, RIGHT, buff=0.25)
            f_notes.append(n)

        with self.beat("b04") as b:
            self.play(Write(f_mobs[0]), FadeIn(wf_b.col_labels[1], shift=UP * 0.1), run_time=0.9)
            b.wait_until("neuro")
            self.play(Write(f_mobs[1]), FadeIn(wf_b.col_labels[2], shift=UP * 0.1), run_time=0.9)
            _at(b, b.at_word("only"))
            self.play(FadeIn(f_notes[1], shift=LEFT * 0.15), run_time=0.5)
            b.wait_until("rest")
            self.play(Write(f_mobs[2]), FadeIn(wf_b.col_labels[3], shift=UP * 0.1), run_time=0.8)
            _at(b, b.at_word("stress"))
            self.play(Write(f_mobs[3]), FadeIn(wf_b.col_labels[4], shift=UP * 0.1), run_time=0.8)
            _at(b, b.at_word("crowded"))
            self.play(Write(f_mobs[4]), FadeIn(wf_b.col_labels[5], shift=UP * 0.1), run_time=1.0)
            _at(b, b.at_word("clamped"))
            self.play(FadeIn(wf_b.col_labels[6], shift=UP * 0.1),
                      Indicate(floor_lab, color=HILITE), Indicate(ceil_lab, color=HILITE),
                      Indicate(floor_v, color=HILITE), Indicate(ceil_v, color=HILITE),
                      Flash(floor_line.get_center() + RIGHT * 2, color=HILITE, flash_radius=0.3, line_length=0.15),
                      Flash(ceil_line.get_center() + RIGHT * 2, color=HILITE, flash_radius=0.3, line_length=0.15),
                      run_time=1.0)

        # ================================================================= b05
        mini_v = _mini_card("VK", "Victor")
        mini_v.move_to([wf_v.xs[3], 0.8, 0])
        victor_cols = VGroup(*wf_v.col_labels)
        motto = T("fear makes you talk", size=40, color=HILITE, slant=ITALIC).move_to([0.3, 2.3, 0])

        def build(wf, first=0, per=0.42):
            for i in range(1, 6):
                v = wf.values[i]
                seg = wf.segs[i]
                self.play(GrowFromEdge(seg, DOWN if v >= 0 else UP),
                          FadeIn(wf.labels[i], shift=UP * 0.1 if v >= 0 else DOWN * 0.1),
                          Create(wf.conns[i - 1]), run_time=per)
            self.add(wf.total_bar, wf.total_label)
            self.play(wf.tt.animate.set_value(wf.total), Create(wf.conns[5]), run_time=0.7,
                      rate_func=smooth)
            wf.freeze_total()

        with self.beat("b05") as b:
            self.play(FadeOut(*f_mobs, f_notes[1], chart_title),
                      mini_b.animate.move_to([wf_b.xs[3], 0.8, 0]), run_time=0.9)
            self.play(Create(wf_b.conns[0]), run_time=0.3)
            b.wait_until("bobby")
            build(wf_b)
            b.wait_until("victor")
            self.play(FadeIn(mini_v, shift=DOWN * 0.15), FadeIn(victor_cols, shift=UP * 0.1),
                      GrowFromEdge(wf_v.segs[0], DOWN), FadeIn(wf_v.labels[0], shift=UP * 0.1),
                      run_time=0.7)
            build(wf_v, per=0.5)
            b.wait_until("fear")
            self.play(Write(motto),
                      Indicate(wf_b.total_label, color=HILITE, scale_factor=1.3),
                      Indicate(wf_v.total_label, color=HILITE, scale_factor=1.3), run_time=1.0)
        self.play(FadeOut(*self.mobjects), run_time=0.6)
