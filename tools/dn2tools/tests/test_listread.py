"""The list reader and the closed-loop picker of dn2tools.listread (no unit: drawn frames and a fake list)."""
from dn2tools import listread as L
from dn2tools import screen as S

FONT = L.load_font()
GLYPH = {ch: g for g, ch in FONT.items()}


def blank() -> list[list[bool]]:
    return [[False] * S.W for _ in range(S.H)]


def draw_item(px: list[list[bool]], line: int, x: int, text: str, highlighted: bool, icon: bool = False,
              width: int = 30) -> None:
    y0 = L.LINE_Y[line]
    if highlighted:
        for y in range(y0 - 2, y0 + 6):
            for xx in range(x - 2, x - 2 + width):
                px[y][xx] = True
    if icon:                                    # a 7-pixel icon, then the name two glyphs on
        for dx in range(7):
            px[y0 + 2][x + dx] = not px[y0 + 2][x + dx]
        x += 10
    for ch in text:
        if ch != " ":
            for dx, col in enumerate(GLYPH[ch]):
                for dy in range(5):
                    if col >> dy & 1:
                        px[y0 + dy][x + dx] = not px[y0 + dy][x + dx]
        x += L.PITCH                            # a space is one empty glyph cell, as on the unit


def list_frame(names: list[str], cur: int, top: int = 0) -> bytes:
    px = blank()
    for i, name in enumerate(names[top:top + 6]):
        draw_item(px, i, 4, name, top + i == cur, icon=True, width=44)
    return S.from_rows(px)


def test_font_holds_the_insert_and_machine_names():
    for name in ("OFF", "CHOR", "DIST", "FDN8", "FILT", "FLNG", "FOLD", "FUZZ", "GATR", "HARM", "JUNO", "RECT",
                 "RING", "SUB", "TAPE", "WIDE", "XDLY", "DN2", "WISHES", "DN2MK2", "MD", "MNM", "SWARMER"):
        assert all(ch in GLYPH for ch in name), name


def test_reads_items_highlight_and_drops_the_icon():
    px = blank()
    draw_item(px, 0, 4, "DN2", True)
    draw_item(px, 0, 50, "FM TONE", True, icon=True)
    draw_item(px, 1, 4, "WISHES", False)
    draw_item(px, 1, 50, "FM DRUM", False, icon=True)
    items = L.read_items(S.from_rows(px))
    assert [(i.line, i.text, i.highlighted) for i in items] == [
        (0, "DN2", True), (0, "FM TONE", True), (1, "WISHES", False), (1, "FM DRUM", False)]
    assert L.highlighted(S.from_rows(px)) == ["DN2", "FM TONE"]


def test_an_unknown_glyph_reads_as_a_question_mark():
    px = blank()
    draw_item(px, 2, 4, "OFF", False)
    for dy in range(5):                          # a glyph no name has: a full block
        for dx in range(3):
            px[L.LINE_Y[2] + dy][4 + 3 * L.PITCH + dx] = True
    assert L.read_items(S.from_rows(px))[0].text == "OFF?"


def test_learn_adds_glyphs_and_refuses_a_contradiction():
    px = blank()
    draw_item(px, 0, 4, "RECT", False)
    f = S.from_rows(px)
    learned = L.learn(f, {0: ["RECT"]}, font={})
    assert "".join(sorted(learned.values())) == "CERT"
    try:
        L.learn(f, {0: ["TCER"]}, font=learned)
    except ValueError:
        pass
    else:
        raise AssertionError("a label that contradicts a learned glyph must raise")


class FakeList:
    """A list on the 'unit': DOWN/UP move the cursor (wrapping or not), some presses are dropped."""

    def __init__(self, names: list[str], cur: int = 0, wrap: bool = False, drop: frozenset[int] = frozenset()):
        self.names, self.cur, self.wrap, self.drop, self.n = names, cur, wrap, drop, 0
        self.pressed: list[str] = []

    def frame(self) -> bytes:
        return list_frame(self.names, self.cur, top=max(0, self.cur - 5))

    def press(self, key: str) -> None:
        self.pressed.append(key)
        self.n += 1
        if self.n in self.drop:
            return
        step = {"DOWN": 1, "UP": -1}[key]
        nxt = self.cur + step
        if self.wrap:
            nxt %= len(self.names)
        self.cur = min(max(nxt, 0), len(self.names) - 1)

    def wait_change(self, ref: bytes) -> bytes | None:
        f = self.frame()
        return None if f == ref else f


NAMES = ["OFF", "CHOR", "DIST", "FDN8", "FILT", "FLNG", "FOLD", "FUZZ", "GATR", "HARM", "JUNO", "RECT", "RING",
         "SUB", "TAPE", "WIDE", "XDLY"]


def run(fl: FakeList, name: str) -> L.PickResult:
    return L.pick(fl.press, fl.frame, fl.wait_change, name)


def test_picks_down_past_the_visible_items():
    fl = FakeList(NAMES, cur=0)
    r = run(fl, "XDLY")
    assert r.ok and fl.names[fl.cur] == "XDLY" and r.presses == 16


def test_goes_back_up_at_the_end_of_a_list_that_does_not_wrap():
    fl = FakeList(NAMES, cur=12)
    r = run(fl, "DIST")
    assert r.ok and fl.names[fl.cur] == "DIST"


def test_a_dropped_press_is_pressed_again():
    fl = FakeList(NAMES, cur=0, drop=frozenset({2}))
    r = run(fl, "FILT")
    assert r.ok and fl.names[fl.cur] == "FILT"


def test_a_wrapping_list_without_the_name_stops():
    fl = FakeList(NAMES, cur=3, wrap=True)
    r = run(fl, "NOPE")
    assert not r.ok and r.presses <= len(NAMES) + 1


def test_a_list_that_does_not_wrap_without_the_name_stops():
    fl = FakeList(NAMES, cur=3)
    r = run(fl, "NOPE")
    assert not r.ok and fl.pressed.count("UP") >= 1


def test_no_list_open_presses_nothing():
    fl = FakeList(NAMES)
    r = L.pick(fl.press, lambda: S.from_rows(blank()), fl.wait_change, "RECT")
    assert not r.ok and r.presses == 0 and fl.pressed == []


def test_insert_page_mark():
    px = blank()
    x0, y0 = L.INSERT_MARK_XY
    for dy, row in enumerate(L.INSERT_MARK):
        for dx, c in enumerate(row):
            px[y0 + dy][x0 + dx] = c == "#"
    assert L.on_insert_page(S.from_rows(px))
    assert not L.on_insert_page(S.from_rows(blank()))


def two_column_frame(names: list[str], cur: int) -> bytes:
    """the M.SEL layout: 12 items in two columns of 6 (column-major), scrolled so CUR shows"""
    top = 0 if cur < 12 else cur - 11
    px = blank()
    for i, name in enumerate(names[top:top + 12]):
        col, line = divmod(i, 6)
        draw_item(px, line, 4 + 60 * col, name, top + i == cur, icon=True, width=44)
    return S.from_rows(px)


class TwoColumnList(FakeList):
    def frame(self) -> bytes:
        return two_column_frame(self.names, self.cur)


def test_goes_straight_up_to_a_visible_name():
    fl = TwoColumnList(NAMES, cur=11)                  # RECT, DIST shows above it
    r = run(fl, "DIST")
    assert r.ok and r.presses == 9 and set(fl.pressed) == {"UP"}


class BoxList(FakeList):
    """moving onto FILT puts up a box (no list drawn) for two frames, as POOL FULL does"""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.box = 0

    def press(self, key: str) -> None:
        super().press(key)
        if self.names[self.cur] == "FILT":
            self.box = 2

    def wait_change(self, ref: bytes) -> bytes | None:
        if self.box:
            self.box -= 1
            px = blank()
            for x in range(20, 100):
                px[30][x] = True
            f = S.from_rows(px)
            return None if f == ref else f
        return super().wait_change(ref)


def test_a_message_box_on_the_way_is_waited_out():
    fl = BoxList(NAMES, cur=0)
    r = run(fl, "FOLD")
    assert r.ok and fl.names[fl.cur] == "FOLD"
