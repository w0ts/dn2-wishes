"""cpu_ab_calibrate.py: emu_cpu_ab.py's instruction counts turned into % of the CPU with the DN2's own profile.

    cpu_ab_calibrate.py STOCK.json OURS.json UNIT.json [--md]

UNIT.json: {"busy": %, "isr": % at mask 5, "functions": {name: % of the CPU}} for the same state of the same build,
measured on the DN2 (dn2test profile). A frame is 166,667 cycles (250 MHz, 1,500 frames a second).

Method (each step is printed):
  1. cycles per instruction (CPI) of every ISR function the DN2 and the emulator both see in OUR build:
     DN2 % x 166,667 / emulator instructions.
  2. our ISR in cycles: the DN2's mask-5 share (measured), against the emulator's instructions x their CPIs (the check).
  3. stock's ISR in cycles: a function that is the same code in both builds takes its CPI from step 1; a function
     only stock runs takes the CPI of the function of ours that replaces it (REPLACED), else the ISR's mean CPI.
  4. the link work the emulator cannot reach (no DSP: link fill, reply copy, Overbridge clear) is added to both from
     the DN2's numbers (ours measured; stock's taken equal: the same bytes moved, an estimate).
"""
from __future__ import annotations

import json
import sys

FRAME = 166_667
# stock function -> our replacement (the same job; csrc/modulation/hooks.S, csrc/wishes/hooks.S)
#   fn_400db340: the MOD amounts' msac loop (mods_fast does its job); fn_40134770: stock's memcpy (movem 16 B a turn):
#   our copies (wish_voice_copy, sm_fast's 352 B) do most of its calls; on the DN2 its samples are mostly the UI
#   task's, so its own DN2 CPI is not the ISR's. A REPLACED entry wins over "same code".
REPLACED = {"fn_400db28e": "sm_fast", "fn_400db340": "mods_fast", "fn_40137a06": "lfo_fast",
            "fn_400db390": "mods_fast", "fn_4013748c": "lfo_fast", "fn_40134770": "wish_voice_copy"}
LINK = ("skl_fill", "skl_rcopy", "obf_clr")      # (skc_packet, smp_tdm: ours only, not added to stock)


def isr_fns(d: dict) -> dict[str, float]:
    out: dict[str, float] = {}
    for k, v in d["functions"].items():
        ph, rest = k.split(":", 1)
        if ph != "isr":
            continue
        name = rest.split("|")[0]
        out[name] = out.get(name, 0.0) + v
    return out


def main() -> int:
    st, ou, un = (json.load(open(p)) for p in sys.argv[1:4])
    s_fn, o_fn = isr_fns(st), isr_fns(ou)
    u_fn = un["functions"]
    o_total = sum(o_fn.values())
    mean_cpi = un["isr"] / 100 * FRAME / o_total
    cpi = {}
    print(f"ours: emulator ISR {o_total:,.0f} instructions a frame; DN2 mask 5 {un['isr']} % = "
          f"{un['isr'] / 100 * FRAME:,.0f} cycles -> mean CPI {mean_cpi:.2f}")
    print("\nCPI of the functions both see (DN2 % of the CPU, cycles, emulator instructions, CPI):")
    for name, ins in sorted(o_fn.items(), key=lambda kv: -kv[1]):
        if name in u_fn and ins >= 50:
            cyc = u_fn[name] / 100 * FRAME
            cpi[name] = cyc / ins
            print(f"  {name:20s} {u_fn[name]:6.2f} % {cyc:9,.0f} {ins:8,.0f}  CPI {cpi[name]:.2f}")
    seen = sum(o_fn[n] for n in cpi)
    print(f"  ({seen / o_total:.0%} of our ISR's instructions are in functions the DN2 profile names)")

    def stock_cycles() -> tuple[float, list]:
        rows, tot = [], 0.0
        for name, ins in sorted(s_fn.items(), key=lambda kv: -kv[1]):
            if name in REPLACED and REPLACED[name] in cpi:
                c, how = cpi[REPLACED[name]], f"CPI of {REPLACED[name]}"
            elif name in cpi:
                c, how = cpi[name], "same code"
            else:
                c, how = mean_cpi, "mean CPI"
            tot += ins * c
            rows.append((name, ins, c, how, ins * c))
        return tot, rows
    s_tot, rows = stock_cycles()
    print(f"\nstock: emulator ISR {sum(s_fn.values()):,.0f} instructions a frame")
    for name, ins, c, how, cyc in rows[:14]:
        print(f"  {name:20s} {ins:8,.0f} x {c:.2f} ({how}) = {cyc:9,.0f}")
    link = sum(u_fn.get(n, 0.0) for n in LINK if o_fn.get(n, 0) < 50)
    o_isr = un["isr"] + 0.0
    s_isr = s_tot / FRAME * 100 + link
    print(f"\nlink work not reached in the emulator, from the DN2 (added to stock as equal): {link:.2f} % of the CPU")
    task = un["busy"] - un["isr"]
    print(f"\nISR, % of the CPU: ours {o_isr:.1f} (measured) / stock {s_isr:.1f} (estimate) -> ours adds {o_isr - s_isr:.1f}")
    rep = [(ins, c) for name, ins, c, how, cyc in rows if how.startswith("CPI of")]
    rep_cyc = sum(i * c for i, c in rep)
    lo = s_isr - (rep_cyc - sum(i * 1.0 for i, c in rep)) / FRAME * 100     # stock's own copies at CPI 1.0
    hi = s_isr + rep_cyc * 0.5 / FRAME * 100                               # ... at 1.5 x ours
    print(f"  bounds: stock's replaced functions at CPI 1.0 -> stock {lo:.1f}, ours adds {o_isr - lo:.1f}; "
          f"at 1.5 x our CPIs -> stock {hi:.1f}, ours adds {o_isr - hi:.1f}")
    print(f"tasks (UI etc., mask 0-4, the DN2): ours {task:.1f} %; stock's not measured")
    return 0


if __name__ == "__main__":
    sys.exit(main())
