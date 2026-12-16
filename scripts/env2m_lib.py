"""env2m harness lib: trace one call (PCs in order, memory accesses with PC), disassemble, segment."""
import collections, json, pathlib, struct, sys

TREE = pathlib.Path.cwd()
sys.path.insert(0, str(TREE / "scripts")); sys.path.insert(0, str(TREE / "src"))
import emu_matrix as MX      # noqa: E402
import emu_modulation as MO  # noqa: E402

SYM = json.loads((TREE / "src/dnfw/mods/waverider_code.json").read_text())["layout"]


def region(a):
    if 0x80001210 <= a < 0x80001990: return "sram_lfostate"
    if 0x8000F990 <= a < 0x8000FB10: return "sram_envstate"
    if 0x80000000 <= a < 0x80010000: return "sram_other"
    if 0x469F0000 <= a < 0x46A10000: return "stack_harness(K sram in the frame)"
    if 0x40000000 <= a < 0x40300000: return "img40"
    if 0x44000000 <= a < 0x46000000: return "ddr44"
    if 0x46000000 <= a < 0x46A00000: return "ddr46_ours"
    if 0x46A10000 <= a < 0x47000000: return "ddr46_chunk"
    if 0x47000000 <= a < 0x48000000: return "ddr47_wishes"
    return f"other{a >> 24:#x}"


def trace(m, fn, *args, limit=4_000_000):
    """-> (pcs, mem): pcs the executed PCs in order, mem a list of (index into pcs, 'R'/'W', addr, size)"""
    from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
    pcs, mem = [], []
    def code(uc, a, s, u): pcs.append(a)
    def mr(uc, acc, a, s, v, u): mem.append((len(pcs) - 1, "R", a, s))
    def mw(uc, acc, a, s, v, u): mem.append((len(pcs) - 1, "W", a, s))
    h = [m.uc.hook_add(UC_HOOK_CODE, code), m.uc.hook_add(UC_HOOK_MEM_READ, mr), m.uc.hook_add(UC_HOOK_MEM_WRITE, mw)]
    try:
        m.call(fn, *args, limit=limit)
    finally:
        for x in h: m.uc.hook_del(x)
    return pcs, mem


def count(pcs, mem, lo=0, hi=None):
    """instructions and memory accesses (by region, R/W) within pcs[lo:hi]"""
    hi = len(pcs) if hi is None else hi
    r, w = collections.Counter(), collections.Counter()
    for i, k, a, s in mem:
        if lo <= i < hi:
            (r if k == "R" else w)[region(a)] += 1
    return {"instr": hi - lo, "R": dict(r), "W": dict(w), "loads": sum(r.values()), "stores": sum(w.values())}


def disasm(m, lo, hi):
    import capstone
    cs = capstone.Cs(capstone.CS_ARCH_M68K, capstone.CS_MODE_M68K_040)
    b = bytes(m.read(lo, hi - lo)); out = {}; a = lo
    while a < hi:
        d = next(cs.disasm(b[a - lo:a - lo + 12], a), None)
        if d is None: out[a] = ".word"; a += 2; continue
        out[a] = f"{d.mnemonic} {d.op_str}"; a += d.size
    return out
