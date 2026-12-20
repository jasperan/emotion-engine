import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403
from scenes._shared import *  # noqa: E402,F401,F403

CX = -2.0          # stack column centre
PW = 7.2           # panel width


class Layer(VGroup):
    """Rounded panel with a centred label (z-index above the box)."""

    def __init__(self, text, color, y, h, bold=False, label_color=INK, label_dx=0.0, size=BODY - 2):
        super().__init__()
        self.rect = RoundedRectangle(corner_radius=0.15, width=PW, height=h, stroke_color=color,
                                     stroke_width=3, fill_color=PANEL, fill_opacity=1.0)
        self.rect.move_to([CX, y, 0])
        self.text = T(text, size=size, color=label_color, weight=BOLD if bold else NORMAL)
        self.text.move_to(self.rect.get_center() + RIGHT * label_dx).set_z_index(3)
        self.add(self.rect, self.text)


def flow_arrow(a, b, color=MUTED, **kw):
    return Arrow(a, b, buff=0, stroke_width=3, max_tip_length_to_length_ratio=0.4,
                 max_stroke_width_to_length_ratio=10, color=color, **kw)


class S02_Stack(NarratedScene):
    def construct(self):
        play_chapter_card(self, "Part 1", "The machine")

        header = SectionHeader("Part 1 · The machine", "architecture")

        # ---------------------------------------------------------------- layout objects
        ui = Layer("", MUTED, 1.97, 0.85)
        ui.remove(ui.text)
        dash_icon = ConsumerIcon("dashboard", label=None, color=MUTED)
        app_icon = ConsumerIcon("app", label=None, color=MUTED)
        for ic in (dash_icon, app_icon):
            ic.remove(ic.label_mob)
        dash_icon.move_to([-5.1, 1.97, 0])
        dash_lab = T("SvelteKit", size=20, color=MUTED).next_to(dash_icon, RIGHT, buff=0.22)
        app_icon.move_to([-2.5, 1.97, 0])
        app_lab = T("Go TUI", size=20, color=MUTED).next_to(app_icon, RIGHT, buff=0.22)
        ssh = Chip("ssh · read-only", MUTED, font_size=20)
        ssh.move_to([0.4, 1.97, 0])
        ssh.shift(RIGHT * 0.0)

        api = Layer("FastAPI backend", ROW, 0.275, 0.75)
        eng = Layer("simulation engine", ROW, -0.825, 0.75, bold=True)
        rtr = Layer("LLM router", DOC, -2.05, 0.9, label_color=DOC, label_dx=-2.4, size=24)

        ui_top, ui_bot = ui.rect.get_top(), ui.rect.get_bottom()
        rest_x, ws_x = -4.6, -1.0
        rest_arrow = flow_arrow([rest_x, api.rect.get_top()[1], 0], [rest_x, ui_bot[1], 0], MUTED)
        ws_arrow = flow_arrow([ws_x, api.rect.get_top()[1], 0], [ws_x, ui_bot[1], 0], DOC)
        rest_lab = T("REST", size=SMALL, color=MUTED).next_to(rest_arrow, RIGHT, buff=0.2)
        ws_lab = T("WebSocket", size=SMALL, color=DOC).next_to(ws_arrow, LEFT, buff=0.2)

        a1 = flow_arrow(api.rect.get_bottom() + LEFT * 0.0, eng.rect.get_top() + LEFT * 0.0, MUTED)
        a2 = flow_arrow(eng.rect.get_bottom(), rtr.rect.get_top(), MUTED)

        chips = [Chip(n, DOC, font_size=20) for n in ("vLLM", "Ollama", "stub")]
        row = VGroup(*chips).arrange(RIGHT, buff=0.32)
        row.move_to(rtr.rect.get_center() + RIGHT * 0.7)
        chip_arrows = [flow_arrow(chips[0].get_right(), chips[1].get_left(), DOC),
                       flow_arrow(chips[1].get_right(), chips[2].get_left(), DOC)]
        for ar in chip_arrows:
            ar.set_stroke(width=2.5)

        oracle = DBCylinder("Oracle\n26ai", ROW, width=1.5).move_to([2.9, -0.825, 0])
        sqlite = DBCylinder("SQLite", MUTED, width=1.2).move_to([5.3, -0.825, 0])
        eng_db = flow_arrow(eng.rect.get_right(), [oracle.get_left()[0], eng.rect.get_right()[1], 0], ROW)
        fb = DashedLine([oracle.get_right()[0], -0.825, 0], [sqlite.get_left()[0], -0.825, 0],
                        color=MUTED, buff=0.05)
        fb.add_tip(tip_length=0.18)
        fb_lab = T("fallback", size=20, color=MUTED).next_to(fb, UP, buff=0.2)

        boundary = DashedVMobject(
            RoundedRectangle(corner_radius=0.3, width=12.0, height=5.5, stroke_color=MUTED,
                             stroke_width=2.5).move_to([0.1, -0.1, 0]),
            num_dashes=120, dashed_ratio=0.55)
        machine_lab = T("one machine", size=SMALL, color=MUTED).move_to([4.9, -2.55, 0])

        # ---------------------------------------------------------------- b01
        with self.beat("b01") as b:
            b.play(FadeIn(header, shift=DOWN * 0.15), run_time=0.8)
            b.wait_until("ui")
            self.play(FadeIn(ui, shift=DOWN * 0.2), run_time=0.5)
            b.wait(b.until_word("Svelt"))
            self.play(FadeIn(dash_icon, shift=UP * 0.15), FadeIn(dash_lab, shift=RIGHT * 0.15), run_time=0.5)
            b.wait(b.until_word("Go"))
            self.play(FadeIn(app_icon, shift=UP * 0.15), FadeIn(app_lab, shift=RIGHT * 0.15), run_time=0.5)
            b.wait(b.until_word("S"))
            self.play(FadeIn(ssh, shift=LEFT * 0.2), run_time=0.6)
            self.play(Indicate(ssh.label, color=HILITE), run_time=0.5)

        # ---------------------------------------------------------------- b02
        with self.beat("b02") as b:
            b.wait_until("api")
            self.play(FadeIn(api, shift=UP * 0.2), run_time=0.6)
            b.wait(b.until_word("REST,"))
            self.play(GrowArrow(rest_arrow), FadeIn(rest_lab, shift=RIGHT * 0.15), run_time=0.6)
            b.wait(b.until_word("WebSocket"))
            self.play(GrowArrow(ws_arrow), FadeIn(ws_lab, shift=LEFT * 0.15), run_time=0.6)
            # events: small DOC dots streaming up the WebSocket arrow
            b.wait(b.until_word("every"))
            y0, y1 = api.rect.get_top()[1] + 0.1, ui_bot[1] - 0.1
            dots = [Dot(radius=0.06, color=DOC).move_to([ws_x, y0, 0]) for _ in range(4)]
            anims = [UpdateFromAlphaFunc(d, lambda m, a, y0=y0, y1=y1: m.move_to([ws_x, y0 + (y1 - y0) * a, 0])
                                         .set_opacity(min(1, 4 * a, 4 * (1 - a))))
                     for d in dots]
            self.play(LaggedStart(*anims, lag_ratio=0.3), run_time=1.0)
            self.remove(*dots)
            b.wait_until("tokens")
            words = [T(w, size=20, color=DOC) for w in ("We", "need", "to", "move")]
            anims = [UpdateFromAlphaFunc(w, lambda m, a, y0=y0, y1=y1: m.move_to([ws_x + 0.15 + m.width / 2, y0 + (y1 - y0) * a, 0])
                                         .set_opacity(min(1, 5 * a, 5 * (1 - a))))
                     for w in words]
            self.add(*words)
            self.play(LaggedStart(*anims, lag_ratio=0.45), ShowPassingFlash(ws_arrow.copy().set_color(HILITE),
                                                                             time_width=0.5),
                      run_time=1.9)
            self.remove(*words)
            second = [T(w, size=20, color=DOC) for w in ("We", "need", "to", "move")]
            anims = [UpdateFromAlphaFunc(w, lambda m, a, y0=y0, y1=y1: m.move_to([ws_x + 0.15 + m.width / 2, y0 + (y1 - y0) * a, 0])
                                         .set_opacity(min(1, 5 * a, 5 * (1 - a))))
                     for w in second]
            self.add(*second)
            self.play(LaggedStart(*anims, lag_ratio=0.45), run_time=min(1.9, max(0.3, b.remaining() - 0.1)))
            self.remove(*second)

        # ---------------------------------------------------------------- b03
        with self.beat("b03") as b:
            b.wait_until("engine")
            self.play(FadeIn(a1), FadeIn(eng, shift=UP * 0.2), run_time=0.6)
            b.wait_until("router")
            self.play(FadeIn(a2), FadeIn(rtr, shift=UP * 0.2), run_time=0.6)
            b.wait(b.until_word("v"))
            self.play(FadeIn(chips[0], shift=DOWN * 0.15), run_time=0.5)
            b.wait(b.until_word("Ollama,"))
            self.play(GrowArrow(chip_arrows[0]), FadeIn(chips[1], shift=DOWN * 0.15), run_time=0.5)
            b.wait(b.until_word("stub."))
            self.play(GrowArrow(chip_arrows[1]), FadeIn(chips[2], shift=DOWN * 0.15), run_time=0.5)
            b.wait_until("db")
            self.play(GrowArrow(eng_db), FadeIn(oracle, shift=LEFT * 0.3), run_time=0.8)
            b.wait(b.until_word("S"))
            self.play(FadeIn(sqlite, shift=LEFT * 0.3), Create(fb), FadeIn(fb_lab, shift=UP * 0.1), run_time=0.8)

        # ---------------------------------------------------------------- b04
        stack_items = [ui, dash_icon, dash_lab, app_icon, app_lab, ssh, api, eng, rtr, rest_arrow, ws_arrow,
                       rest_lab, ws_lab, a1, a2, *chips, *chip_arrows, oracle, sqlite, eng_db, fb, fb_lab]
        with self.beat("b04", tail=0.9) as b:
            self.play(Create(boundary), FadeIn(machine_lab), run_time=1.8)
            b.wait_until("local")
            stamp = Stamp("LOCAL-FIRST", PROJ).move_to([3.7, 1.1, 0])
            self.play(FadeIn(stamp, scale=1.4), run_time=0.5)
            self.play(Indicate(stamp.label, color=HILITE), run_time=0.6)
            b.wait(b.remaining())
            self.play(FadeOut(*self.mobjects), run_time=0.8)
