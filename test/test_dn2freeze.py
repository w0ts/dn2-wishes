"""tools/dn2freeze.py's verdict tells the freeze cases apart from the box's own counters (no DN2 needed)"""
import importlib.util
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/dn2tools/src"))
_spec = importlib.util.spec_from_file_location("dn2freeze", ROOT / "tools/dn2freeze.py")
FZ = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(FZ)


def box(frames: int, ui: int, ui_s: float = 0.0, held: dict | None = None) -> dict:
    out = {"frames": frames, "ui_samples": ui, "ui_sample_s": ui_s, "midi_busy_s": 0.0, "in_our_send": False}
    for k in FZ.UB.WAITS:
        out[k] = None
    out.update(held or {})
    return out


DSP = {"ST": 5, "BLOCKS": 100, "LIVE": 1, "LOADING": 0, "WHY": 0, "DONE": 3}


class VerdictTest(unittest.TestCase):
    def text(self, *a) -> str:
        return "\n".join(FZ.verdict(*a))

    def test_no_answer_is_a_dead_sysex_path(self):
        self.assertIn("did not answer", self.text({"error": "TimeoutError"}, None, 2.0, None, None))

    def test_ui_pass_moving_means_the_unit_is_not_locked(self):
        t = self.text(box(0, 10), box(3000, 250), 2.0, DSP, {**DSP, "BLOCKS": 3100})
        self.assertIn("UI pass: RUNS", t)
        self.assertIn("audio interrupt: RUNS", t)
        self.assertIn("DSP: wr_ld ST 5, RUNS", t)

    def test_ui_pass_stopped_names_the_held_wait(self):
        held = {FZ.UB.WAITS[1]: {"who": "0x40123456", "s": 12.5}}
        t = self.text(box(0, 10), box(3000, 10, 14.0, held), 2.0, None, None)
        self.assertIn("UI pass: STOPPED, its last sample 14.0 s ago", t)
        self.assertIn(f"held: {FZ.UB.WAITS[1]} by 0x40123456 for 12.5 s", t)
        self.assertIn("DSP: not read", t)

    def test_audio_stopped(self):
        self.assertIn("audio interrupt: STOPPED", self.text(box(5, 1), box(5, 1), 2.0, None, None))

    def test_counters_wrap(self):
        self.assertIn("UI pass: RUNS (2 passes", self.text(box(0, 0xFFFFFFFF), box(9, 1), 2.0, None, None))


if __name__ == "__main__":
    unittest.main()
