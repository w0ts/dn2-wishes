# Digiwerk ports, stage 2 plan: CMP3's TYPE and pages, TM, Deja vu (2026-12-27, waits for the ColdFire pool)

The User's answers: CMP3 is a **TYPE choice** like XDLY / FDN8 (not a replacement); RAT 0 = 1:1 stays; MIX 0 = the
summed bands; the Deja vu waves come after Wishes' LFO waves 7..13; the values are stored **per project**; the
ColdFire parts become **modules for a ColdFire code pool** (ColdFire "lamps", ROOM211's design), not code in a fixed
room. No ColdFire code is written before the pool exists. Today the C chunk has 1,500 B (image end 0x46af5a24, span
end 0x46af6000, main f13af64c).

## CMP3 on the Compressor page (the User's choice)

- **Why not like XDLY:** stock 1.12's Compressor page (list at 0x42433f78: 150 151 152 153 154 155 157 158 159) has
  no free knob (A..H = THR ATK REL MUP RAT SCS SCF MIX, plus VOL), and no hidden kit record like 122 / 131: kit
  slots 60..67 are the eight values, and 156 shares SCS's slot 65.
- **Page 1 stays stock's page, byte for byte.** A **FUNC tap** (fxpage.md's gesture) opens **page 2**:
  - A = TYPE (STOCK at the left end, then CMP3), in its cell as XDLY's; B = XLO, C = XHI (CMP3 only).
  - More taps step LOW -> MID -> HIGH (THR RAT ATK REL MUP MIX each) -> page 1. With STOCK, page 2 is TYPE alone.
- **With CMP3, page 1's title reads CMP3**, and its knobs drive all three bands at once, as offsets (below).
  - **SCS** stays the sidechain source of all three bands (the key path when it is not the input), as now.
  - **SCF** becomes the detectors' filter for all three bands: stock's table at SCF instead of the fixed 64. At 64
    it is today's bit-exact program. This is one DSP change, which `ref.py` / `program.py` and the runner step follow.
- **The offset rule.** When TYPE turns to CMP3, the six page-1 values in force are saved as references
  r[THR ATK REL MUP RAT MIX]. From then on, for each band b and each parameter p, with v = page 1's current value:
  `eff[b][p] = clamp(band[b][p] + (v[p] - r[p]), lo[p], hi[p])`.
  - Ranges: 0..127 for THR ATK REL MUP MIX. RAT runs 0..8 (0 = 1:1, 1..8 = stock's 1.5..20), and page 1's RAT
    (0..7) moves it in the same index steps.
  - A band stops alone at its end; the others go on moving.
  - Page 1 itself is never rewritten. Its values are stock's kit values, so a pattern whose kit differs moves the
    offsets as stock's compressor would change.
  - Pages 3..5 show each band's own value; the effective values go to the DSP.
- **Stored per project**, beside XDLY's page-2 values (the inserts' record sector, a 'CMP3' block after 'FXP2',
  with its check): TYPE, XLO, XHI, 3 x 6 band values and the 6 references = **27 bytes**.
  - A project saved before reads STOCK; an older build ignores the block.
  - A NEW project starts at STOCK and `dnfw.cmp3.design.DEFAULTS`.
- **To the DSP:** the 21 words of `par_words` with the effective values (MAGIC only with CMP3). They need a new 84 B
  window in the link's mirror page, because 0xED0..0xEFF is full with XDLY / FDN8.
- **DSP placement** (not the ColdFire pool): 7,748 B of code in L2, 2,252 B of state in L1; the CJUMP at
  sw 0x1c215c moves to it.

## ColdFire bytes: the resident hooks (fixed, small) apart from the pool modules (M measured, E estimated)

| part | resident hooks (fixed code) | module (pool) code | module RAM |
|---|---|---|---|
| CMP3 | ~150-250 B: fxp_pop / fxp_draw dispatch, the 'CMP3' block's save and load, TYPE read as STOCK without the module (no MAGIC) | 2.3-3.0 KB (E: `dlt_*` 714 B, `fxp_*` 2,578 B) | 30 B |
| TM | ~60 B: the arp step's trampoline; stock's four MODE clamp sites are patched in place (0 B of room) | 1.7-2.2 KB (engine 470 B M) | 356 B |
| Deja vu | ~100-150 B: LF_FN's 10 entries via one trampoline, WAVE's clamp 0..23 in hooks.S | 1.2-1.4 KB (engine 929 B M) | 3,464 B |
| key reading (shared by TM and Deja vu) | - | 278 B M: one small module, or in each (+278 B) | - |
| **all** | **~0.3-0.5 KB** | **5.5-6.9 KB** | **3.9 KB** |

Each resident hook is inert while its module is absent. Then CMP3 is STOCK, TM's modes play CYCL as stock does,
and Deja vu's waves read as wave 0. A module calls stock at fixed addresses; it reaches Wishes' own routines
(fxp's machinery, msg boxes) through the pool's symbol table (ROOM211 defines the ABI).

TM's step hook is stock's 0x4002a13c, which the `arpmodes` mod (SHUF / RAND) also takes. Check first whether
Wishes' build carries `arpmodes` (unverified). **Order once the pool exists** (own steps each, one batch gate):
1. CMP3: pages, store, link, the SCF change, DSP placement, `sharc_cmp3_step.py` into ship_gate.
2. Deja vu: `emu_lfowaves.py` extended to waves 14..23.
3. TM: `emu_arp_modes.py` extended to MODE 7..107.
