import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403
from scenes._shared import *  # noqa: E402,F401,F403
from script import STATION_RUN  # noqa: E402

QUOTES = STATION_RUN["quotes"]
EVAL = STATION_RUN["eval"]


def quote_card(lines, attribution, width=5.3, center=(3.8, -2.7)):
    """DOC-outlined PANEL quote card: SERIF italic lines + MUTED attribution."""
    rows = VGroup(*[T(s, size=24, color=INK, slant=ITALIC) for s in lines]).arrange(
        DOWN, aligned_edge=LEFT, buff=0.1)
    attr = T(attribution, size=20, color=MUTED)
    body = VGroup(rows, attr).arrange(DOWN, aligned_edge=LEFT, buff=0.14)
    box = RoundedRectangle(corner_radius=0.12, width=width, height=body.height + 0.3,
                           stroke_color=DOC, stroke_width=2.5, fill_color=PANEL, fill_opacity=1.0)
    card = VGroup(box, body)
    body.move_to(box)
    card.move_to([center[0], center[1], 0])
    card.rows, card.attr = rows, attr
    return card


def thumbnail(kind):
    """RunBoard at step 0 shrunk to a thumbnail: HUD dropped, token names hidden."""
    rb = RunBoard(kind)
    rb.place(0)
    for tok in rb.tokens.values():
        if tok.name_mob is not None:
            tok.remove(tok.name_mob)
            tok.name_mob = None
    thumb = VGroup(rb.graph, rb.token_group)
    return rb, thumb


class S17_StationVerdict(NarratedScene):
    def construct(self):
        header = SectionHeader("Part 4 · Run 2", "steps 6–10")
        board = RunBoard("station")
        board.place(5)
        board.t_step.set_value(5)
        board.t_hazard.set_value(STATION_RUN["hazard"][5])
        board.t_stress.set_value(STATION_RUN["avg_stress"][5])
        board.hud.update()

        # ---------------------------------------------------------------- b01
        with self.beat("b01") as b:
            self.play(FadeIn(board), FadeIn(header), run_time=0.7)
            for n in (6, 7, 8):
                self.play(*board.move_to_step(n), *board.hud_to_step(n), run_time=0.9)
            card = quote_card(["70% chance this holds, but 30%", "means we die before the solar",
                               "panels are fixed"], "Patel · thought · step 8")
            b.wait_until("odds")
            self.play(FadeIn(card, shift=UP * 0.2), run_time=0.8)
            patel = board.token("Patel")
            pc = patel.circle.get_center()
            tag = Chip("suit holds: 70%", DOC, font_size=22)
            tag.move_to([-1.15, -3.1, 0])
            stem = Circle(radius=0.34, stroke_color=HILITE, stroke_width=3).move_to(pc)
            seventy = VGroup(*card.rows[0][:3])
            link = DashedLine(tag.get_right(), [card[0].get_left()[0], seventy.get_center()[1], 0],
                              stroke_color=HILITE, stroke_width=3, dash_length=0.12)
            b.wait_until("leak")
            self.play(FadeIn(tag, shift=UP * 0.15), Create(stem), run_time=0.7)
            self.play(Create(link), Indicate(seventy, color=HILITE), run_time=1.0)

        # ---------------------------------------------------------------- b02
        with self.beat("b02") as b:
            self.play(FadeOut(VGroup(card, tag, stem, link)),
                      *board.move_to_step(9), *board.hud_to_step(9), run_time=1.3)
            self.play(*board.move_to_step(10), *board.hud_to_step(10), run_time=1.3)
            mcard = quote_card(["The handle clicks into place!", "Volkov, Kozlov\u2014move!"],
                               "Mori · step 10", width=4.6)
            b.wait_until("mori")
            soyuz = board.graph.nodes["soyuz_capsule"]
            self.play(FadeIn(mcard, shift=UP * 0.2), Indicate(soyuz, color=HILITE), run_time=1.0)
            b.wait_until("stress")
            self.play(Indicate(board.hud_fields["avg stress"], color=HILITE, scale_factor=1.25),
                      run_time=1.0)

        # ---------------------------------------------------------------- b03
        panel = RoundedRectangle(corner_radius=0.15, width=6.5, height=3.3, stroke_color=FAINT,
                                 stroke_width=2.5, fill_color=PANEL, fill_opacity=1.0)
        etitle = T("evaluator (LLM)", 26, MUTED)
        erows = VGroup(*[T(s, 34) for s in (f"overall {EVAL['overall']} / 10",
                                            f"cooperation {EVAL['cooperation']} / 10",
                                            f"empathy {EVAL['empathy']} / 10")]).arrange(
            DOWN, aligned_edge=LEFT, buff=0.26)
        egroup = VGroup(etitle, erows).arrange(DOWN, aligned_edge=LEFT, buff=0.25)
        epanel = VGroup(panel, egroup)
        egroup.move_to(panel)
        epanel.move_to([0, 1.2, 0])

        concern = T("messages 40+  vs  actions 4\u20136", 30, HOT)
        concern.move_to([0, -1.0, 0])
        lab_m = T("messages", 26, MUTED)
        lab_a = T("actions", 26, MUTED)
        bar_m = Rectangle(width=4.8, height=0.36, stroke_width=0, fill_color=DOC, fill_opacity=0.9)
        bar_a = Rectangle(width=0.55, height=0.36, stroke_width=0, fill_color=ROW, fill_opacity=0.9)
        val_m = T("40+", 26, DOC)
        val_a = T("4\u20136", 26, ROW)
        x0 = -2.2
        lab_m.move_to([x0 - 0.2, -1.65, 0], aligned_edge=RIGHT)
        lab_a.move_to([x0 - 0.2, -2.3, 0], aligned_edge=RIGHT)
        bar_m.move_to([x0, -1.65, 0], aligned_edge=LEFT)
        bar_a.move_to([x0, -2.3, 0], aligned_edge=LEFT)
        val_m.next_to(bar_m, RIGHT, buff=0.15)
        val_a.next_to(bar_a, RIGHT, buff=0.15)

        with self.beat("b03") as b:
            self.play(FadeOut(board), FadeOut(mcard), FadeIn(VGroup(panel, etitle)), run_time=0.9)
            b.wait_until("eight")
            self.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.15) for r in erows], lag_ratio=0.35),
                      run_time=1.6)
            b.wait_until("doubt")
            self.play(FadeIn(concern, shift=UP * 0.15), run_time=0.7)
            self.play(FadeIn(VGroup(lab_m, lab_a)),
                      GrowFromEdge(bar_m, LEFT), GrowFromEdge(bar_a, LEFT), run_time=1.2)
            self.play(FadeIn(VGroup(val_m, val_a)), run_time=0.5)

        # ---------------------------------------------------------------- b04
        frb, fthumb = thumbnail("flood")
        srb, sthumb = thumbnail("station")
        for rb_, keep in ((frb, "bridge"), (srb, "european_module_columbus")):
            for k_, node in rb_.graph.nodes.items():
                node.remove(rb_.graph.labels[k_])
        fthumb.scale(0.45).move_to([-3.3, 0.6, 0])
        sthumb.scale(0.45).move_to([3.3, 0.6, 0])
        # bigger tokens so initials stay readable: scale about own centre
        for tok in list(frb.tokens.values()) + list(srb.tokens.values()):
            tok.scale(1.7, about_point=tok.circle.get_center())
        def pointer_label(text, box, offset):
            lab = T(text, 24, INK).move_to(box.get_center() + offset)
            ln = Line(lab.get_bottom() if offset[1] > 0 else lab.get_right(), box.get_center(),
                      stroke_color=MUTED, stroke_width=2)
            ln.put_start_and_end_on(ln.get_start(), box.get_top() if offset[1] > 0 else box.get_left())
            return VGroup(lab, ln)

        lab_f = pointer_label("bridge", frb.graph.boxes["bridge"], np.array([-0.3, 0.8, 0]))
        lab_s = pointer_label("Columbus", srb.graph.boxes["european_module_columbus"],
                              np.array([-1.0, 0.6, 0]))
        cap_f = VGroup(T("flood: everyone on the bridge,", 26, HOT),
                       T("0 / 3 rescued", 26, HOT)).arrange(DOWN, buff=0.08)
        cap_f.move_to([-3.3, -1.75, 0])
        cap_s = VGroup(T("orbit: converge on Columbus,", 26, PROJ),
                       T("hazard falls once", 26, PROJ)).arrange(DOWN, buff=0.08)
        cap_s.move_to([3.3, -1.75, 0])
        motto = T("neither outcome was scripted", 40, HILITE, slant=ITALIC)
        motto.move_to([0, -2.7, 0])

        # thumbnail transform: derive scale/offset from a map box (same in ref and thumb)
        def thumb_deltas(rb, kind):
            ref = RunBoard(kind)
            key = next(iter(ref.graph.boxes))
            s = rb.graph.boxes[key].width / ref.graph.boxes[key].width
            tgt, src = ref.positions(10), ref.positions(0)
            return [rb.tokens[n].animate.shift((tgt[n] - src[n]) * s) for n in rb.agents
                    if np.linalg.norm(tgt[n] - src[n]) > 1e-3]

        fdelta = thumb_deltas(frb, "flood")
        sdelta = thumb_deltas(srb, "station")

        with self.beat("b04", tail=0.5) as b:
            self.play(FadeOut(VGroup(panel, etitle, erows, concern, lab_m, lab_a, bar_m, bar_a,
                                     val_m, val_a)),
                      FadeIn(fthumb), FadeIn(sthumb), FadeIn(lab_f), FadeIn(lab_s), run_time=1.2)
            sames = {w: Chip(f"same {w}", MUTED, font_size=24) for w in ("engine", "model", "seed")}
            VGroup(*sames.values()).arrange(RIGHT, buff=0.4).move_to([0, -1.75, 0])
            for w, chip_ in sames.items():
                t_w = b.until_word(w)
                if t_w > 0.05:
                    b.wait(t_w)
                self.play(FadeIn(chip_, shift=UP * 0.15), run_time=0.35)
            if b.until("flood") > 0.3:
                b.wait(b.until("flood") - 0.3)
            self.play(*[c_.animate.fade_to(0) for c_ in sames.values()], run_time=0.3)
            self.remove(*sames.values())
            b.wait_until("flood")
            self.play(*fdelta, FadeIn(cap_f, shift=UP * 0.15), run_time=1.6)
            b.wait_until("orbit")
            self.play(*sdelta, FadeIn(cap_s, shift=UP * 0.15), run_time=1.6)
            b.wait_until("none")
            self.play(FadeIn(motto, shift=UP * 0.15), run_time=0.9)
        self.play(FadeOut(VGroup(header, fthumb, sthumb, lab_f, lab_s, cap_f, cap_s, motto)), run_time=0.8)
