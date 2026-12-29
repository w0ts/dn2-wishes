"""Put the honest board models in digikit's place (nobs2 B0): pins.py's HonestSdGate for `emu.gpio.SdGate`,
esdhc_honest.py's HonestEsdhc for `emu.esdhc.Esdhc`. docs/design/multitone/nobs2.md, section 4.1.

`install()` is called when emulib's quickboot or machine module is imported, so every harness that boots through
digikit's `emu.dspboot.prepare` (directly, through quickboot, or through emulib.machine's snapshots) gets them.
A machine built by `prepare` from its entry (no `resume_from`) is a cold boot: its models are strict (the pins and the
clock gate from reset, the card from power-on, every rule enforced). A machine resumed from a snapshot gets them
non-strict (digikit's behaviour, rule breaks only recorded): its pin check and eMMC init ran before the snapshot.

DNFW_EMU_HONEST=0 leaves digikit's own models in place: the A/B of the models themselves
(scripts/emu_sdgate_control.py), never for a gate step.
"""

from __future__ import annotations

import functools
import inspect
import os

_STATE = {"installed": False, "cold": False}


def enabled() -> bool:
    return os.environ.get("DNFW_EMU_HONEST", "1") != "0"


def install() -> bool:
    """-> True when the honest models are in place (idempotent)"""
    if _STATE["installed"]:
        return True
    if not enabled():
        return False
    from emu import dspboot, esdhc, gpio

    from .esdhc_honest import HonestEsdhc
    from .pins import HonestSdGate

    class Gate(HonestSdGate):
        def __init__(self, m) -> None:
            super().__init__(m, cold=_STATE["cold"])

    class Controller(HonestEsdhc):
        def __init__(self, m, *a, **k) -> None:
            k.setdefault("strict", _STATE["cold"])
            super().__init__(m, *a, **k)

    prepare = dspboot.prepare
    signature = inspect.signature(prepare)

    @functools.wraps(prepare)
    def prepare_cold(*a, **k):
        before = _STATE["cold"]
        _STATE["cold"] = signature.bind(*a, **k).arguments.get("resume_from") is None
        try:
            return prepare(*a, **k)
        finally:
            _STATE["cold"] = before

    gpio.SdGate = Gate
    esdhc.Esdhc = Controller
    dspboot.prepare = prepare_cold
    _STATE["installed"] = True
    return True


PIN_RESULT, MT_READY = 0x4243989C, 0x4461C68C   # stock 1.12: 0x4012bddc's result (0x400cf0f2), the drive up
# per stock base (MT111, 2026-12-28: a 1.11-based guest; measured on stock 1.11, its decision point 0x400cef8e)
VERDICT_AT = {0x0112: (PIN_RESULT, MT_READY), 0x0111: (0x4243889C, 0x4461B68C)}


def report(m, base: int = 0x0112) -> dict:
    """the models' record of one machine: the pin check's reads, the eSDHC's state and violations, and stock's own
    verdict (its pin check's result word and MT_READY, at BASE's addresses; meaningful on a stock-based image past its
    eMMC init)"""
    import struct

    from unicorn import UcError
    out = {}
    try:
        out["pin_check"], out["mt_ready"] = (struct.unpack(">I", bytes(m.uc.mem_read(a, 4)))[0]
                                             for a in VERDICT_AT[base])
    except UcError:            # a page never touched: no verdict
        out["pin_check"] = out["mt_ready"] = None
    gate = getattr(m, "sdgate", None)
    if hasattr(gate, "summary"):
        out["sdgate"] = gate.summary()
    ctl = getattr(m, "esdhc", None)
    if hasattr(ctl, "summary"):
        out["esdhc"] = ctl.summary()
    return out


def storage_ok(rep: dict) -> bool:
    """stock's pin check passed, its +Drive came up, and the eSDHC model saw no rule broken"""
    return (rep.get("pin_check") == 0 and rep.get("mt_ready") == 1
            and not rep.get("esdhc", {}).get("n_violations", 0))
