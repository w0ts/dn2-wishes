"""engines-fast: output hashes of one voice per engine over many settings (dsp_cost's cases at their defaults, plus
random knob sets on both pages, notes 24..127, trigs along the way, NB blocks each) to prove a change bit-identical.

    PYTHONPATH=src python scripts/engines_golden.py FAMILY OUT.json            # record (before)
    PYTHONPATH=src python scripts/engines_golden.py FAMILY --check REF.json    # compare (after)

HIGH=N adds N cases at notes 127 / 120 / 108; NB blocks a case (40), NCASES random cases (16).

FAMILY: VO-6, TRX, EFM, SOPHIE, DRUM (dsp_cost's names: an MD family by prefix, a Monomachine engine by name)."""
import hashlib
import json
import os
import random
import struct
import sys

sys.path.insert(0, os.path.join(os.environ["PYTHONPATH"], "..", "scripts"))
import dsp_cost as DC  # noqa: E402
from dnfw.md import voice as MDV  # noqa: E402
from dnfw.mnm import machines as MM  # noqa: E402
from dnfw.perc import live as PL, machines as PM  # noqa: E402

NB = int(os.environ.get("NB", "40"))
NCASES = int(os.environ.get("NCASES", "16"))


def cases(fam):
    for name, family, setup in DC.cases():
        if family == fam or name.split("-")[0] == fam or name == fam:
            yield name, setup
    rnd = random.Random(4321)
    md = [k for k, M in enumerate(MDV.MM.MACHINES) if M.NAME.split("-")[0] == fam]
    mn = [k for k, n in enumerate(MM.NAMES) if n == fam]
    for c in range(NCASES):
        k1 = [rnd.randrange(128) for _ in range(8)]
        k2 = [rnd.randrange(128) for _ in range(7)]
        if md:
            k = md[c % len(md)]

            def s(h, k=k, k1=k1, k2=k2):
                h.set_controls(k, [x / 127 for x in k1], [x / 127 for x in k2])
            yield f"rnd{c}.{MDV.MM.MACHINES[k].NAME}", s
        elif mn:
            def s(h, k=mn[0], k1=k1, k2=k2):
                h.set_mnm_voice(k, k1)
                for (_r, slot, lo, top), x in zip(PM.FX_PARAMS, k2):
                    h._half(PM.frame_offset(slot), PL.knob_word(x, top, lo))
            yield f"rnd{c}", s
    if os.environ.get("HIGH"):                       # high notes (VO-6's pulses: the dearest blocks)
        for c in range(int(os.environ["HIGH"])):
            k1 = [rnd.randrange(128) for _ in range(8)]
            k2 = [rnd.randrange(128) for _ in range(7)]
            if md:
                k = md[c % len(md)]

                def s(h, k=k, k1=k1, k2=k2):
                    h.set_controls(k, [x / 127 for x in k1], [x / 127 for x in k2])
            else:
                def s(h, k=mn[0], k1=k1, k2=k2):
                    h.set_mnm_voice(k, k1)
                    for (_r, slot, lo, top), x in zip(PM.FX_PARAMS, k2):
                        h._half(PM.frame_offset(slot), PL.knob_word(x, top, lo))
            s.note = (127.0, 120.0, 108.0)[c % 3]
            yield f"hi{c}", s


def render(setup, seed):
    h = PL.Harness()
    setup(h)
    rnd = random.Random(seed)
    note = float(rnd.choice((24, 36, 48, 60, 72, 84, 96, 108, 127)))
    note = getattr(setup, "note", note)
    out = []
    for b in range(NB):
        trig = b in (1, 2) or rnd.random() < 0.12
        nt = note if b < NB // 2 else max(0.0, min(127.0, note + rnd.choice((-12, -5, 0, 7, 12))))
        out += h.block(note=nt, trig=trig)
    return out, h.steps


def main():
    fam = sys.argv[1]
    res = {}
    for i, (label, setup) in enumerate(cases(fam)):
        out, steps = render(setup, i)
        raw = struct.pack(f"{len(out)}f", *out)
        res[label] = {"hash": hashlib.sha256(raw).hexdigest()[:16], "steps": steps, "out": out}
        print(label, res[label]["hash"], steps, flush=True)
    if sys.argv[2] == "--check":
        ref = json.load(open(sys.argv[3]))
        bad = 0
        for label, r in res.items():
            if ref[label]["hash"] != r["hash"]:
                bad += 1
                d = max(abs(a - b) for a, b in zip(ref[label]["out"], r["out"]))
                print(f"DIFF {label}: max |d| {d:.3g}")
            else:
                print(f"same {label}: steps {ref[label]['steps']} -> {r['steps']}")
        print(f"{fam}: {len(res) - bad}/{len(res)} identical")
        sys.exit(1 if bad else 0)
    json.dump(res, open(sys.argv[2], "w"))
    print(f"{fam}: {len(res)} cases written")


main()
