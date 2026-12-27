"""Assemble a DN2_STOCKOPT saving's code with selas (dnfw.waverider.stockopt; docs/research/sharc/stockopt-brief.md).

    python scripts/stockopt_asm.py MODULE [--selas PATH] [--ssh HOST --remote-dir DIR] [--write]

MODULE is a module of dnfw.waverider.stockopt with `ASM = {name: source}` (selas syntax, one instruction a line, labels
`.name:` allowed). Each source is assembled with a global label before every instruction (as sharc_waverider_m3._selas
does) and goes through the same post-fixes as every object of ours (m3.fix_shift_imm, m3.fix_post_imm, the multifunction
check dnfw.perc.mf.verify, m3.check_modify). The result, in load order, is compared with the committed
`stockopt/MODULE.json` (`{name: {"source_sha256", "load_hex", "widths"}}`): a difference fails, `--write` records it.
selas runs here (`--selas`, default $DNFW_SELAS) or on another machine over ssh (`--ssh HOST --remote-dir DIR`, the
selas path there given by `--selas`): the host is named on the command line only.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]


def labelled(source: str) -> tuple[str, list[str]]:
    """SOURCE with `.GLOBAL x_iK; x_iK:` before each instruction -> (text, instruction lines)"""
    out, texts = [".SECTION/PM seg_pmco;"], []
    for line in source.splitlines():
        code = line.split("//", 1)[0].strip()
        if not code:
            continue
        if code.startswith(".") or code.endswith(":"):
            out.append(code)
            continue
        k = len(texts)
        out += [f".GLOBAL x_i{k};", f"x_i{k}:", code]
        texts.append(code)
    return "\n".join(out) + "\n", texts


def selas(text: str, a) -> bytes:
    """the .doj selas makes of TEXT"""
    with tempfile.TemporaryDirectory(dir=ROOT / "out") as tmp:
        src, obj = pathlib.Path(tmp, "so.asm"), pathlib.Path(tmp, "so.doj")
        src.write_text(text, encoding="utf-8")
        if a.ssh:
            remote = f"{a.remote_dir.rstrip('/')}/stockopt_asm"
            subprocess.run(["ssh", a.ssh, f"mkdir -p {remote}"], check=True)
            subprocess.run(["scp", "-q", str(src), f"{a.ssh}:{remote}/so.asm"], check=True)
            r = subprocess.run(["ssh", a.ssh, f"cd {remote} && rm -f so.doj && {a.selas} -proc ADSP-21569 -o so.doj so.asm"],
                               capture_output=True, text=True, check=False)
            if r.returncode:
                raise SystemExit(f"selas failed:\n{r.stdout}{r.stderr}")
            subprocess.run(["scp", "-q", f"{a.ssh}:{remote}/so.doj", str(obj)], check=True)
            subprocess.run(["ssh", a.ssh, f"rm -rf {remote}"], check=True)
        else:
            r = subprocess.run([a.selas, "-proc", "ADSP-21569", "-o", str(obj), str(src)], capture_output=True, text=True, check=False)
            if r.returncode or not obj.exists():
                raise SystemExit(f"selas failed:\n{r.stdout}{r.stderr}")
        return obj.read_bytes()


def assemble(source: str, a) -> dict:
    """SOURCE -> {"source_sha256", "load_hex", "widths"} after our post-fixes"""
    import sharc_waverider_m3 as m3

    from dnfw.image import sharc_object
    from dnfw.perc import mf
    text, texts = labelled(source)
    data = selas(text, a)
    syms = sharc_object.symbols(data)
    offs = [2 * syms[f"x_i{j}"] for j in range(len(texts))]
    be = m3.fix_post_imm(m3.fix_shift_imm(sharc_object.code(data, "seg_pmco"), offs), offs, texts)
    mf.verify(be, offs, texts)
    m3.check_modify(be, offs, texts)
    ends = offs[1:] + [len(be)]
    return {"source_sha256": hashlib.sha256(source.encode()).hexdigest(),
            "load_hex": sharc_object.load_bytes(be).hex(),
            "widths": [(e - o) // 2 for o, e in zip(offs, ends)]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("module")
    ap.add_argument("--selas", default=os.environ.get("DNFW_SELAS", "selas"))
    ap.add_argument("--ssh", help="run selas on this host")
    ap.add_argument("--remote-dir", help="a folder of this run's own on that host")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    if a.ssh and not a.remote_dir:
        ap.error("--ssh needs --remote-dir")
    mod = importlib.import_module(f"dnfw.waverider.stockopt.{a.module}")
    path = pathlib.Path(mod.__file__).with_suffix(".json")
    committed = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    made = {name: assemble(src, a) for name, src in mod.ASM.items()}
    bad = [n for n in made if committed.get(n) != made[n]]
    for n, rec in made.items():
        print(f"{n}: {len(rec['load_hex']) // 4} short words, {len(rec['widths'])} instructions"
              f"{'' if n not in bad else ' (differs from the committed)'}")
    if a.write:
        path.write_text(json.dumps(made, indent=1) + "\n", encoding="utf-8")
        print(f"wrote {path.relative_to(ROOT)}")
        return 0
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
