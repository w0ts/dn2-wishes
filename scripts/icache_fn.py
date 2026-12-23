"""icache_fn.py TRACE FRAMES CODEJSON: per function, the audio interrupt's code bytes touched in one frame (16 B
lines) and its instructions; and the model's instruction-cache line fills a frame charged to each function
(8 KB, 4-way, 16 B lines, LRU, as scripts/icache_sim.py; the first 10 frames are warm-up).

TRACE: emu_cpu_ab.py --isr-trace (big-endian u32 PCs); FRAMES: its --frames; CODEJSON: the build's
waverider_code.json. A model's fills are not the DN2's cycles (prefetch, the bus and the data cache are not
modelled). 2026-12-22 (cpusave study): on 220e5bbe, state notes, the interrupt touches ~17 KB of code a frame
against the 8 KB cache: ~1,085 fills a frame, sm_fast 166, mx_eval 137, lfo_fast 85, mods_fast 68."""
import array, bisect, collections, json, sys

pcs = array.array("I", open(sys.argv[1], "rb").read()); pcs.byteswap()
frames = int(sys.argv[2]); per = len(pcs) // frames
d = json.load(open(sys.argv[3]))
names = {a: n for n, a in d.get("c_text_symbols", {}).items()}
for n, a in d.get("layout", {}).items():
    if isinstance(a, int) and 0x46000000 <= a < 0x48000000:
        names.setdefault(a, n)
starts = sorted(names)

def fn(pc):
    if pc < 0x46000000:
        return "stock@%x" % (pc & ~0xfff)
    i = bisect.bisect_right(starts, pc) - 1
    return names[starts[i]] if i >= 0 else "?"

cache = {}
def f_of(pc):
    r = cache.get(pc)
    if r is None:
        r = cache[pc] = fn(pc)
    return r

seg = pcs[50 * per:51 * per]
lines_by = collections.defaultdict(set); ins = collections.Counter()
for p in seg:
    f = f_of(p); lines_by[f].add(p >> 4); ins[f] += 1
# fills via LRU over frames 10..
sets = [collections.OrderedDict() for _ in range(128)]
fills = collections.Counter(); last = -1
for i, p in enumerate(pcs):
    l = p >> 4
    if l == last:
        continue
    last = l
    s = sets[l & 127]
    if l in s:
        s.move_to_end(l)
    else:
        if i >= 10 * per:
            fills[f_of(p)] += 1
        s[l] = 1
        if len(s) > 4:
            s.popitem(last=False)
nf = frames - 10
print(f"{'function':28s} {'bytes':>6s} {'instr':>6s} {'fills':>6s}")
tot = sum(fills.values()) / nf
for f, v in fills.most_common(30):
    print(f"{f:28s} {len(lines_by[f]) * 16:6d} {ins[f]:6d} {v / nf:6.0f}")
print("total fills/frame", round(tot), "code bytes/frame", sum(len(s) for s in lines_by.values()) * 16)
