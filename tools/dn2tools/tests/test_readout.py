"""The label reader and the closed loop of dn2tools.readout (no unit: a drawn frame and a fake knob)."""
from dn2tools import readout as R
from dn2tools import screen as S


def draw(text: str, enc: str = "A") -> bytes:
    px = [[False] * S.W for _ in range(S.H)]
    x = R.CELL_X[enc][0] + 6
    for ch in text:
        g = R._DIGITS[int(ch)]
        for dy, row in enumerate(g):
            for dx, c in enumerate(row):
                px[R.LABEL_ROWS[0] + dy][x + dx] = c == "#"
        x += len(g[0]) + 1
    return S.from_rows(px)


def test_reads_every_digit_and_two_and_three_digit_values():
    for v in (0, 1, 5, 9, 10, 63, 70, 99, 127):
        assert R.read_value(draw(str(v)), "A") == v


def test_reads_each_top_knob():
    for enc in "ABCD":
        assert R.read_value(draw("42", enc), enc) == 42


def test_a_name_or_empty_label_is_not_a_number():
    assert R.read_value(draw(""), "A") is None
    px = [[False] * S.W for _ in range(S.H)]
    for x in range(30, 40):                        # a block that is no digit
        for y in R.LABEL_ROWS:
            px[y][x] = True
    assert R.read_value(S.from_rows(px), "A") is None


def test_set_value_converges_on_an_accelerating_knob():
    state = {"v": 0}

    def turn(_enc: str, counts: int) -> None:      # 3 counts a step at small turns, more for big ones
        state["v"] = max(0, min(127, state["v"] + int(counts / 3 * (1 + abs(counts) / 30))))

    for target in (63, 70, 0, 127, 5):
        r = R.set_value(turn, lambda: draw(str(state["v"])), "A", target, settle=0)
        assert r.ok and state["v"] == target
