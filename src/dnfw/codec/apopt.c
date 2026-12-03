/* apopt: the optimal parse for dnfw's aPLib variant (v0.65, docs/design/system/packer.md).
 *
 * The format, the cost model and the limits are codec/aplibpack.py's (ported there from
 * mischa85/elektron-firmware-tool's compress.c): a literal is 9 bits; a match is a 0 bit, the
 * offset (2 bits when it reuses the last one, else gamma((offset + 767) >> 8) and a byte) and
 * the length (2 bits up to base 3, else 2 + gamma(base - 2)); offsets past 3328 take one more
 * byte of length and a minimum of 3. No match reaches further back than MAX_OFFSET (inside
 * Elektron's 1 MiB window, codec/limits.py) or copies more than MAX_MATCH bytes.
 *
 * What differs from aplibpack.pack is only the CHOICE of tokens: a forward dynamic program over
 * every position instead of greedy matching with one step of lookahead. The tokens are written
 * by aplibpack's own _Writer, so the bit stream is the same code's.
 *
 * 2026-11-30 (room): ARRIVALS ways to reach each position are kept, each with its own last
 * offset (the cheapest path for each of up to ARRIVALS distinct last offsets), so the 2-bit
 * reuse of the last offset is tried from a path that is not the cheapest one too. ARRIVALS 1 is
 * v0.65's parse exactly; 4 packs the mod's MAIN OS about 16.5 KB smaller (1,391,449 ->
 * 1,374,983 B on lists2col 9b99d361), same format, same limits, same depacker.
 *
 * Lives beside codec/aplibopt.py, which compiles it (natively) or loads apopt.wasm (built from
 * it by scripts/build_apopt_wasm.py). Built twice from this one file: natively (a shared library, called through ctypes) and for
 * wasm32 (the in-browser patcher, under Pyodide). Integer arithmetic on fixed-width types only,
 * no libc, no floating point, so both give the same tokens (test/test_apopt.py checks it).
 *
 * Memory: the caller gives one region of apopt_need(n) bytes with the n input bytes at its
 * start; apopt_plan returns the token count, and the tokens (u32 offset, u32 length; offset 0 a
 * literal) start at apopt_tokens(n). */
typedef unsigned int u32;
typedef unsigned char u8;

#define OFFSET_BIAS 767u
#define FAR_THRESHOLD 3328u
#define MIN_MATCH 2u
#define MAX_MATCH 2048u
#define MAX_OFFSET (1048576u - 4096u)
#define LITERAL_BITS 9u
#define HEADS 65536u
#define NONE 0xFFFFFFFFu
#define ARRIVALS 4u

static u32 bitlen(u32 v) { u32 n = 0; while (v) { n++; v >>= 1; } return n; }
static u32 gcost(u32 v) { return 2u * (bitlen(v) - 1u); }
static u32 len_cost(u32 off, u32 len)
{
    u32 base = len - 1u - (off > FAR_THRESHOLD ? 1u : 0u);
    return base <= 3u ? 2u : 2u + gcost(base - 2u);
}
static u32 off_cost(u32 off, u32 last)
{
    return 1u + (off == last ? 2u : gcost((off + OFFSET_BIAS) >> 8) + 8u);
}
static u32 min_match(u32 off) { return off > FAR_THRESHOLD ? MIN_MATCH + 1u : MIN_MATCH; }

static u32 al(u32 x) { return (x + 7u) & ~7u; }
/* the region: input | cost | last | from (ARRIVALS a position each) | prev | head | tokens.
 * An arrival is (cost, last offset, from = the arrival it came from, position * ARRIVALS + slot);
 * its token's offset is 0 for a literal (one byte), else its last offset. */
#define SLOTS(n) (ARRIVALS * ((n) + 1u))
#define O_COST(n) al((n) + 8u)
#define O_LAST(n) (O_COST(n) + al(4u * SLOTS(n)))
#define O_FROM(n) (O_LAST(n) + al(4u * SLOTS(n)))
#define O_PREV(n) (O_FROM(n) + al(4u * SLOTS(n)))
#define O_HEAD(n) (O_PREV(n) + al(4u * ((n) + 1u)))
#define O_TOK(n) (O_HEAD(n) + 4u * HEADS)

u32 apopt_need(u32 n) { return O_TOK(n) + 8u * (n + 1u); }
u32 apopt_tokens(u32 n) { return O_TOK(n); }

/* position j reached at cost c with last offset `last` from arrival src: kept if it is the
 * cheapest with that last offset, else in a free slot, else in place of the dearest one */
static void relax(u32 *cost, u32 *last, u32 *from, u32 j, u32 c, u32 src, u32 lo)
{
    u32 *cs = cost + j * ARRIVALS, *ls = last + j * ARRIVALS, *fs = from + j * ARRIVALS;
    u32 worst = 0;
    for (u32 k = 0; k < ARRIVALS; k++) {
        if (cs[k] != NONE && ls[k] == lo) {
            if (c < cs[k]) { cs[k] = c; fs[k] = src; }
            return;
        }
        if (cs[k] == NONE || (cs[worst] != NONE && cs[k] > cs[worst])) worst = k;
    }
    if (cs[worst] == NONE || c < cs[worst]) { cs[worst] = c; ls[worst] = lo; fs[worst] = src; }
}

u32 apopt_plan(u8 *base, u32 n, u32 depth)
{
    const u8 *d = base;
    u32 *cost = (u32 *)(base + O_COST(n));
    u32 *last = (u32 *)(base + O_LAST(n));
    u32 *from = (u32 *)(base + O_FROM(n));
    u32 *prev = (u32 *)(base + O_PREV(n));
    u32 *head = (u32 *)(base + O_HEAD(n));
    u32 *tok = (u32 *)(base + O_TOK(n));

    for (u32 s = 0; s < SLOTS(n); s++) cost[s] = NONE;
    for (u32 k = 0; k < HEADS; k++) head[k] = NONE;
    cost[0] = 0; last[0] = 1; from[0] = 0;

    for (u32 i = 0; i < n; i++) {
        u32 cap = n - i < MAX_MATCH ? n - i : MAX_MATCH;
        u32 best = NONE;
        for (u32 k = 0; k < ARRIVALS; k++) {                     /* each arrival: a literal, */
            u32 s = i * ARRIVALS + k;                            /* its last offset again */
            u32 c0 = cost[s];
            if (c0 == NONE) continue;
            if (best == NONE || c0 < cost[best]) best = s;
            u32 lo = last[s];
            relax(cost, last, from, i + 1u, c0 + LITERAL_BITS, s, lo);
            if (lo > 0u && lo <= i && lo <= MAX_OFFSET) {
                u32 L = 0;
                while (L < cap && d[i - lo + L] == d[i + L]) L++;
                for (u32 l = min_match(lo); l <= L; l++)
                    relax(cost, last, from, i + l, c0 + off_cost(lo, lo) + len_cost(lo, l), s, lo);
            }
        }
        if (i + 2u <= n) {                                      /* the chain, nearest first, */
            u32 key = (u32)d[i] << 8 | d[i + 1u];               /* from the cheapest arrival */
            u32 cand = head[key];
            u32 got = 1u;                                       /* each length takes the */
            u32 left = depth;                                   /* nearest offset reaching it */
            u32 c0 = cost[best];
            while (cand != NONE && left) {
                left--;
                u32 off = i - cand;
                if (off > MAX_OFFSET) break;
                if (got < cap && d[cand + got] == d[i + got]) {
                    u32 L = 0;
                    while (L < cap && d[cand + L] == d[i + L]) L++;
                    if (L > got) {
                        u32 s = got + 1u > min_match(off) ? got + 1u : min_match(off);
                        for (u32 l = s; l <= L; l++)
                            relax(cost, last, from, i + l, c0 + off_cost(off, last[best]) + len_cost(off, l), best, off);
                        got = L;
                        if (got >= cap) break;
                    }
                }
                cand = prev[cand];
            }
            prev[i] = head[key];
            head[key] = i;
        }
    }
    u32 end = n * ARRIVALS;
    for (u32 k = 1; k < ARRIVALS; k++)
        if (cost[n * ARRIVALS + k] < cost[end]) end = n * ARRIVALS + k;
    u32 cnt = 0;
    for (u32 s = end; s >= ARRIVALS; s = from[s]) cnt++;
    u32 k = cnt;
    for (u32 s = end; s >= ARRIVALS; s = from[s]) {
        k--;
        u32 len = s / ARRIVALS - from[s] / ARRIVALS;
        tok[2u * k] = len == 1u ? 0u : last[s];               /* a match copies 2 bytes or more */
        tok[2u * k + 1u] = len;
    }
    return cnt;
}
