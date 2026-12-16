"""`dn2test shell`: a REPL (and `-c "cmd; cmd"`) over the primitives (session.py), the snapshot and the profiler.

Every command is a row in table(): (handler, one-line help, kind). "read" commands change nothing; "write" ones (arm, select,
poke, call) need a build with the debug monitor and `arm destructive`; "drive" ones go through the armed path of keys.py.
"""

from __future__ import annotations

import json
import pathlib
import shlex
import struct
import time

from . import dumpcmd
from . import layouts as L
from . import protocol as P
from . import screen as SC
from . import snapshot as SN
from .session import NotSupported, Session
from .snapenv import build_env
from .keys import Blocked
from .unit import NoTestChannel, Refused, StatusError


class ShellError(Exception):
    pass


def _int(text: str) -> int:
    try:
        return int(text, 0)
    except ValueError as e:
        raise ShellError(f"not a number: {text!r}") from e


def _opts(args: list[str], flags: dict[str, str]) -> tuple[list[str], dict[str, str]]:
    """split `--every 100 --for 5` out of ARGS"""
    pos, got, it = [], {}, iter(args)
    for a in it:
        if a in flags:
            try:
                got[flags[a]] = next(it)
            except StopIteration as e:
                raise ShellError(f"{a} needs a value") from e
        else:
            pos.append(a)
    return pos, got


def region_flags(g) -> str:
    bits = [t for f, t in ((1, "SAVED: the next SAVE may write it to the +Drive"), (2, "reboot risk"),
                           (4, "may hold other saved objects")) if g.flags & f]
    return "; ".join(bits) or "plain RAM"


def hexdump(data: bytes, base: int) -> str:
    return "\n".join(f"{base + i:08x}  {data[i:i + 16].hex(' ')}" for i in range(0, len(data), 16))


class Shell:
    def __init__(self, s: Session, env, out: pathlib.Path, say=print):
        self.s, self.env, self.out, self.say = s, env, out, say
        self.keys = None

    # --- primitives --------------------------------------------------------------------------------
    def c_peek(self, a: list[str]) -> None:
        """peek ADDR|SYMBOL [LEN] [as u8|u16|u32|i8|i32]"""
        fmt = a[a.index("as") + 1] if "as" in a[:-1] else None
        pos = a[:a.index("as")] if fmt else a
        if not pos:
            raise ShellError("peek ADDR|SYMBOL [LEN] [as u8|u16|u32]")
        n = _int(pos[1]) if len(pos) > 1 else 4
        base = self.s.addr(pos[0])
        data = self.s.peek(base, n)
        name = self.s.syms.name_of(base)
        self.say(f"{base:#010x}" + (f"  <{name}>" if name else ""))
        if fmt:
            c, w = L.FMT[fmt]
            vals = struct.unpack(f">{len(data) // w}{c}", data[:len(data) // w * w])
            self.say("  " + " ".join(f"{v:#x}" if v >= 0 else str(v) for v in vals))
        else:
            self.say(hexdump(data, base))

    def c_sym(self, a: list[str]) -> None:
        """sym NAME|ADDR|PART"""
        if not a:
            raise ShellError("sym NAME|ADDR|PART")
        hits = self.s.sym(a[0])
        if not hits:
            self.say(f"no symbol matches {a[0]!r} ({self.s.syms.source})")
        for n, ad in hits:
            self.say(f"{ad:#010x}  {n}")

    def c_decode(self, a: list[str]) -> None:
        """decode LAYOUT [BASE]"""
        if not a:
            raise ShellError("decode LAYOUT [BASE]   (layouts: " + ", ".join(sorted(self.s.layouts)) + ")")
        for n, ad, v in self.s.decode(a[0], a[1] if len(a) > 1 else None):
            self.say(f"{ad:#010x}  {n:16s} {v:#x} ({v})")

    def c_layouts(self, a: list[str]) -> None:
        """layouts [load FILE]"""
        if a[:1] == ["load"] and len(a) == 2:
            self.s.layouts.update(L.load(a[1]))
        for n, lay in sorted(self.s.layouts.items()):
            self.say(f"{n:12s} " + (f"at {lay.at}, {len(lay.fields)} fields" if lay.fields else f"{len(lay.symbols)} symbols"))

    def c_watch(self, a: list[str]) -> None:
        """watch ADDR|SYMBOL [LEN] --every MS --for S"""
        pos, o = _opts(a, {"--every": "every", "--for": "for"})
        if not pos:
            raise ShellError("watch ADDR|SYMBOL [LEN] --every MS --for S")
        n = _int(pos[1]) if len(pos) > 1 else 4
        t0 = time.strftime("%H:%M:%S")

        def emit(c) -> None:
            if c.t == 0.0:
                self.say(f"{t0} start {c.address:#010x} = {c.new.hex(' ')}")
            else:
                self.say(f"+{c.t:7.3f}s {c.address:#010x} {c.old.hex(' ')} -> {c.new.hex(' ')}")
        ch = self.s.watch(pos[0], n, _int(o.get("every", "100")), float(o.get("for", "5")), emit)
        self.say(f"{len(ch)} change(s)")

    def c_peek_any(self, a: list[str]) -> None:
        """peek_any ADDR|SYMBOL LEN [sensitive]   (the monitor: RAM, SRAM, TDM window, peripheral registers)"""
        if len(a) < 2:
            raise ShellError("peek_any ADDR|SYMBOL LEN [sensitive]")
        base = self.s.addr(a[0])
        self.say(hexdump(self.s.peek_any(base, _int(a[1]), "sensitive" in a[2:]), base))

    def c_peek_many(self, a: list[str]) -> None:
        """peek_many ADDR:LEN [ADDR:LEN ...] [sensitive]   (scattered words in as few requests as fit)"""
        rs = [x for x in a if x != "sensitive"]
        if not rs:
            raise ShellError("peek_many ADDR:LEN [ADDR:LEN ...] [sensitive]")
        pairs = []
        for r in rs:
            ad, _sep, n = r.rpartition(":")
            if not ad:
                raise ShellError(f"{r!r}: ADDR:LEN")
            pairs.append((self.s.addr(ad), _int(n)))
        for (ad, _n), data in zip(pairs, self.s.peek_many(pairs, "sensitive" in a)):
            self.say(f"{ad:#010x}  {data.hex(' ')}")

    def c_info(self, _a: list[str]) -> None:
        """info   (the monitor's INFO: capabilities, regions)"""
        i = self.s.mon_info()
        caps = [n for n in P.MON_CAPS if i.has(n)]
        self.say(f"monitor proto {i.proto}, max PEEK {i.max_peek} B, caps {', '.join(caps)}, {i.dumps} dumps, DSP peek {'yes' if i.dsp else 'no'}, "
                 f"call state {i.call_state}")

    def c_regions(self, _a: list[str]) -> None:
        """regions   (what POKE may be told to write; the selected one marked)"""
        sel = self.s.selected()
        for g in self.s.mon_info().regions:
            self.say(f"{'*' if sel and sel.id == g.id else ' '} {g.id} {g.name:9s} {region_flags(g)}")

    def c_arm(self, a: list[str]) -> None:
        """arm [destructive]   (destructive enables select / poke / call)"""
        st = self.s.arm("destructive" in a)
        if st.destructive:
            self.say("*" * 74)
            self.say(f"*** DESTRUCTIVE MODE ON: select / poke / call can change the unit's RAM. It disarms itself {st.timeout_s} s after")
            self.say("*** the last command; `disarm` ends it now. A poke can crash or reboot the unit; it cannot reach flash or the boot code.")
            self.say("*" * 74)
        else:
            self.say(f"armed (keys only), disarms itself {st.timeout_s} s after the last command; poke / call need `arm destructive`")

    def c_disarm(self, _a: list[str]) -> None:
        """disarm   (ends arming, the destructive mode and the region selection)"""
        self.s.disarm()
        self.say("disarmed: destructive mode OFF, no region selected")

    def c_select(self, a: list[str]) -> None:
        """select REGION|NONE   (armed destructive; one region at a time; ends at disarm or 60 s after the last poke)"""
        if len(a) != 1:
            raise ShellError("select REGION|NONE   (regions lists them)")
        g = self.s.select(a[0])
        self.say(f"region {g.name} selected: " + ", ".join(f"{lo:#010x}..{hi:#010x}" for lo, hi in g.ranges))
        self.warn_region(g)

    def warn_region(self, g) -> None:
        if g is not None and g.saved:
            self.say(f"  WARNING: region {g.name} is SAVED data: the next SAVE may write what is poked here to the +Drive")
        if g is not None and g.flags & 2:
            self.say(f"  WARNING: region {g.name}: a bad value here can reboot the unit")

    def c_poke(self, a: list[str]) -> None:
        """poke ADDR VALUE [u8|u16|u32]  |  poke ADDR bytes:0a0b..   (armed destructive + `select REGION` first)"""
        if len(a) < 2:
            raise ShellError("poke ADDR VALUE [u8|u16|u32]   or   poke ADDR bytes:HEX")
        if a[1].startswith("bytes:"):
            data = bytes.fromhex(a[1][6:])
        else:
            w = {"u8": 1, "u16": 2, "u32": 4}[a[2] if len(a) > 2 and a[2] in ("u8", "u16", "u32") else "u32"]
            v = _int(a[1])
            if not -(1 << (8 * w - 1)) <= v < (1 << (8 * w)):
                raise ShellError(f"{a[1]} does not fit {w} byte(s)")
            data = (v & ((1 << (8 * w)) - 1)).to_bytes(w, "big")
        ad = self.s.addr(a[0])
        old, g = self.s.poke(ad, data)
        self.say(f"POKE {ad:#010x} [{g.name if g else '?'}]: {old.hex()} -> {data.hex()}")
        self.warn_region(g)

    def c_call(self, a: list[str]) -> None:
        """call ADDR|SYMBOL [ARGS...]   (armed destructive; runs in the unit's UI task; up to 4 words; a hang needs a power cycle)"""
        if not a:
            raise ShellError("call ADDR|SYMBOL [ARGS...]")
        ad = self.s.addr(a[0])
        self.say(f"CALL {ad:#010x}({', '.join(a[1:])}) in the unit's UI task ...")
        r = self.s.call(ad, [_int(x) for x in a[1:]])
        self.say(f"  returned d0={r.d0:#x} a0={r.a0:#x} in {r.ticks} ticks ({r.ticks / 132e6 * 1e3:.3f} ms)")

    def c_dsp(self, a: list[str]) -> None:
        """dsp peek ADDR [WORDS] | regs | stack [WORDS]   (the DSP at its service point; reads only)"""
        if not a:
            raise ShellError("dsp peek ADDR [WORDS] | regs | stack [WORDS]")
        what, rest = a[0], a[1:]
        if what == "regs":
            for k, v in self.s.dsp("regs").items():
                self.say(f"  {k:8s} {v:#x}")
        elif what == "stack":
            r = self.s.dsp("stack", words=_int(rest[0]) if rest else 21)
            self.say("regs " + " ".join(f"{k}={v:#x}" for k, v in r["regs"].items()))
            for ad, w in r["stack"]:
                self.say(f"  {ad:#08x}  {w:#08x}")
            self.say("  words in the DSP's code ranges (heuristic): " + ", ".join(f"{a:#08x}={w:#08x}" for a, w in r["code"]))
        elif what == "peek" and rest:
            n = _int(rest[1]) if len(rest) > 1 else 1
            base = _int(rest[0])
            for k, w in enumerate(self.s.dsp("peek", base, n)):
                self.say(f"  {base + 4 * k:#08x}  {w:#08x}")
        else:
            raise ShellError("dsp peek ADDR [WORDS] | regs | stack [WORDS]")

    def c_log(self, a: list[str]) -> None:
        """log   (the monitor's action log: every poke / call / select / refusal, 32 entries)"""
        nxt, entries = self.s.log(_int(a[0]) if a else 0)
        for e in entries:
            self.say(f"  tick {e.tick:>10d}  {e.kind_text:8s} {e.address:#010x}  {e.value:#x}")
        self.say(f"{len(entries)} entr(ies), next since={nxt}")

    def c_ring(self, a: list[str]) -> None:
        """ring [N]   (the frame record ring, the newest N records: what the DSP was told)"""
        from . import framering
        self.say(framering.format_text(self.s.ring(_int(a[0]) if a else 40)))

    def c_fault(self, _a: list[str]) -> None:
        """fault   (the last exception's record: DUMP FAULT)"""
        d = self.s.fault()
        if not d.get("present").values[0]:
            self.say("no fault recorded since the unit started (the record is RAM only)")
            return
        self.say(dumpcmd.table(dumpcmd.rows_of(d)))

    # --- conveniences ------------------------------------------------------------------------------
    def c_screen(self, a: list[str]) -> None:
        """screen [FILE.png]"""
        buf = self.s.ch.screen()
        if a:
            self.say(f"saved {SC.write_png(buf, a[0])}")
        else:
            self.say(SC.text(buf))

    def c_snapshot(self, a: list[str]) -> None:
        """snapshot [--profile S] [--out FILE.json]"""
        _p, o = _opts(a, {"--profile": "profile", "--out": "out"})
        env = self.env if "profile" not in o else build_env(self.s.ch, profile_s=float(o["profile"]))
        snap = SN.take(env, target="shell")
        path = pathlib.Path(o.get("out", self.out / "snapshot.json"))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(snap, indent=1))
        self.say(SN.summary_text(snap) + f"saved {path}")

    def c_profile(self, a: list[str]) -> None:
        """profile SECONDS   (the CPU profile; PROFILE command)"""
        self.c_snapshot(["--profile", a[0] if a else "10"])

    def c_why_cpu(self, a: list[str]) -> None:
        """why-cpu [SECONDS]"""
        from .cli import whycpu_cli
        whycpu_cli.run_with(self.s.ch, float(a[0]) if a else 20.0, self.out / "why-cpu", self.say)

    def c_dump(self, a: list[str]) -> None:
        """dump [DIR|STATE|LINK|TASKS|STACK N|FAULT] [--save FILE.json]   (the unit's own DUMP; LIMITED fallback on a build without the monitor)"""
        pos, o = _opts(a, {"--save": "save"})
        which = pos[0] if pos else ""
        arg = _int(pos[1]) if len(pos) > 1 else 0
        rows, how, d = dumpcmd.dump(self.s, which, arg)
        self.say(how)
        self.say(dumpcmd.table(rows))
        stem = (which or "state").lower() + (f"_{arg}" if arg else "")
        path = pathlib.Path(o.get("save", self.out / f"dump_{stem}.json"))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"how": how, "fields": dumpcmd.to_json(rows), **({"addresses": d.as_dict()} if d else {})}, indent=1))
        self.say(f"saved {path}")

    # --- driving the UI (armed path only) ----------------------------------------------------------
    def _keys(self):
        if self.keys is None:
            from .keys import Keys
            self.keys = Keys(self.s.ch, False, self.out / "events.jsonl")
        return self.keys

    def c_keys(self, a: list[str]) -> None:
        """keys CHORD   (e.g. FUNC+SRC; arms first; destructive keys refused)"""
        if not a:
            raise ShellError("keys CHORD [CHORD...]")
        k = self._keys()
        if not self.s.ch.arm_status().armed:
            k.arm()
        for chord in a:
            k.press(chord)
        self.say(f"sent {' '.join(a)} (the unit disarms itself after ARMTIME)")

    def c_knobs(self, a: list[str]) -> None:
        """knobs ENCODER DELTA [push] [hand]   (A..H, LEVEL; hand: as a hand turns, for menu and list knobs)"""
        if len(a) < 2:
            raise ShellError("knobs ENCODER DELTA [push] [hand]")
        k = self._keys()
        if not self.s.ch.arm_status().armed:
            k.arm()
        k.turn(a[0], _int(a[1]), "push" in a[2:], hand="hand" in a[2:])
        self.say(f"turned {a[0]} {_int(a[1]):+d}")

    def c_help(self, _a: list[str]) -> None:
        """help"""
        for name, (_h, doc, kind) in sorted(self.table().items()):
            self.say(f"  {name:10s} [{kind:5s}] {doc}")

    def table(self) -> dict[str, tuple]:
        rows = {"peek": "read", "peek_any": "read", "peek_many": "read", "sym": "read", "decode": "read", "layouts": "read",
                "watch": "read", "screen": "read", "snapshot": "read", "profile": "read", "why-cpu": "read", "dump": "read",
                "info": "read", "regions": "read", "dsp": "read", "log": "read", "ring": "read", "fault": "read",
                "arm": "write", "disarm": "write", "select": "write", "poke": "write", "call": "write",
                "keys": "drive", "knobs": "drive", "help": "read"}
        out = {}
        for n, kind in rows.items():
            h = getattr(self, "c_" + n.replace("-", "_"))
            out[n] = (h, (h.__doc__ or "").strip().split("\n")[0], kind)
        return out

    # --- the loop ----------------------------------------------------------------------------------
    def run_line(self, line: str) -> bool:
        """one command; False to quit"""
        line = line.strip()
        if not line or line.startswith("#"):
            return True
        if line in ("quit", "exit"):
            return False
        try:
            parts = shlex.split(line)
        except ValueError as e:
            self.say(f"error: {e}")
            return True
        row = self.table().get(parts[0])
        if row is None:
            self.say(f"unknown command {parts[0]!r}; help lists them")
            return True
        try:
            row[0](parts[1:])
        except (ShellError, ValueError, NotSupported, Refused, Blocked, NoTestChannel, StatusError, TimeoutError, OSError) as e:
            self.say(f"error: {e}")
        return True

    def run_script(self, text: str) -> None:
        for cmd in text.split(";"):
            if not self.run_line(cmd):
                break

    def repl(self) -> None:
        self.say("dn2test shell: help lists the commands; quit leaves. Read only until `arm destructive` (select/poke/call) or keys/knobs.")
        while True:
            try:
                line = input("dn2> ")
            except (EOFError, KeyboardInterrupt):
                break
            if not self.run_line(line):
                break
