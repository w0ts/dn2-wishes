# The DSP reply as a flipped double buffer (2026-12-02, claude/reply2x)

Round 2's item #3 (`sram-pool-round2.md` sections 5 and 9, R2): stock copies the SHARC's 2,748-byte reply from the
buffer eDMA 28 fills into a second buffer every audio frame; here the two buffers swap roles instead. Code:
`csrc/stocklink/hooks.S` section 10 (`DN2_REPLY2X`, on with `DN2_STOCK_LINK_FAST`: `dnfw.waverider.pages.reply2x_on`,
env `DN2_REPLY2X=0` turns it off), `csrc/include/reply.h`, the sites in `dnfw.waverider.coldfire.REPLY2X_SITES`.
Proof: `scripts/check_stocklink.py` (`rflip`, `rsites`, and the view in every older check), the gate's `linkfast`.

Tags as in round 2: **[D]** read in stock's disassembly or our code, **[M-emu]** measured in the emulator,
**UNVERIFIED** not checked.

## 1. Stock's reply path [D]

- The link routine `0x400cf922(len, frame, rlen, rdst)`, called by the audio interrupt at `0x40025e9e` with
  `(0xa80, 0x80005e60, 0xabc, 0x800053a4)` and by the service interrupt at `0x400d1150` with `rlen = rdst = 0`.
- With `rdst != 0` and `rlen > 0` it first copies RB0 = `0x80001a20` (eDMA 28's receive buffer) into RB1 =
  `0x800053a4` (2,748 B, up to the transmit frame at `0x80005e60`) at `0x400cf956`, before the DSPI SR test
  (`0x400cf960`, EOQF bit 28). Then the push programs the TCDs: TCD 28's destination is `lea 0x80001a20,%a0` at
  `0x400cf9c8`, the length `min(link length 0x42441958, 2800)`.
- So RB1 always holds the reply of the transfer before the last push; RB0 is being filled.

## 2. Every reader, and what each now reads

| Reader | Where | Reads | Now |
|---|---|---|---|
| mode-5 USB out getter `0x400253d0` (in the interrupt, after order 5) | `lea 0x800053a4,%a0` at `0x4002540c` | RB1 | `jsr skl_rlea`: `a0 = skl_rpub` |
| mode 6 (Overbridge) | `lea 0x800053ba,%a0` at `0x4002795a` | RB1 + 0x16 | `jsr skl_rlea16` |
| mode 6 | `pea 0x800053c0` at `0x400277ac`, `0x40027978`, `0x40027a08`, `0x40027a10`, `0x40027a34` | RB1 + 0x1c | `jsr skl_rpea` (pushes `skl_rpub` + 0x1c) |
| mode 6 clear (`skl_rxclr`) | ours, `0x400279e8..` | RB1 + 0x1c, 84 B | `skl_rpub` + 0x1c |
| stock's raw getter `0x400cfbf4` (called by UI code at `0x40070412`) | `move.w 0x80001a36,%d0` | RB0 word 11 | `jmp skl_rw11`: word 11 of `skl_rdst` |
| `skl_fill`'s link record | ours | RB0 + 8 (word 2) | `skl_rxw2`: `skl_rpub` + 8 (at the push it is the same reply) |
| the push watchdog's resume | ours | RB0 + bytes sent | `skl_rdst` + bytes sent |
| `smp_status`, `mix_clip_in`, `scope.c` RECORDS, devtest's dump | ours | RB1 + offsets | `REPLY_AT(off)` = `skl_rpub` + off |

Round 2 missed two of these: stock's raw getters `0x400cfb78..0x400cfc62` read RB0 directly (only `0x400cfbf4` has
a caller; the other twelve have no reference: no jsr/bsr, no pointer, no lea/pea [D]), and our `skl_fill` word 2 and
the watchdog's resume. Round 2's "stock task routine `0x40025350`" is the mode-5 getter `0x400253d0`, called inside the
interrupt by the mode-5 USB out (`skl_usbout`), after order 5.

Each stock site is one whole instruction replaced by a 6-byte `jsr`/`jmp` to ours (the shape `gate_overbridge`
allows for declared sites). Registers: the same as stock's instruction leaves them. Flags: `skl_rlea`, `skl_rlea16`
and `skl_rw11` keep or set them as stock's instruction does; `skl_rpea` and `skl_daddr` keep X and leave N Z V C
changed, which every next instruction sets before any reads them (`lsl.l`, `move.l`, `move.l`, `move.l`, `lsl.l`; a
`jsr` after `0x40027a08`; `move.l %a0,0xfc045390` after `0x400cf9c8`) [D].

## 3. The flip

- `skl_rpub` (published: what every reader of stock's RB1 reads) and `skl_rdst` (what eDMA 28 fills), in the
  16-byte line of `skl_wd_tcnt0`, which every push touches already. Power-on: stock's roles (RB1 published).
- At the audio frame's link call (the jsr at `0x400cf956`, order 5, where stock's copy is made), when the link length
  is 2,748 and EOQF is set (the last transfer into `skl_rdst` is complete and the push follows): the two swap. The
  reply just received is published, the next push fills the other buffer. Readers early in the frame (`mix_clip_in`)
  still see the previous reply, as with the copy.
- Otherwise (no push now, or a link length other than 2,748): stock's copy, from `skl_rdst` into `skl_rpub`.
- A push of any length but 2,748 while RB1 is the destination (it would run past RB1 into the frame at `0x80005e60`;
  RB0 holds 2,800) first goes back to stock's roles (`skl_unflip`, at the push's `lea` `0x400cf9c8`): the two
  buffers' bytes are exchanged, so RB1 holds the published reply and RB0 the last reply not yet published, exactly
  stock's memory before that push. A link length change is rare (a DSP restart sets it).
- Any copy other than the audio frame's (stock never asks one: its two calls copy 2,748 bytes or none) is made as
  stock's memcpy would, through the roles.

## 4. What is not bit-identical (timing only)

- The raw getter `0x400cfbf4` reads RB0's word 11 in stock, `skl_rdst`'s here. Between a push and the moment its
  transfer has written bytes 22..23 (the first 24 bytes of the transfer; its duration on the DN2 is UNVERIFIED), stock
  returns that word of the last reply, ours that word of the reply before it (the buffer it published until this
  frame). Before and after that window both return the same word. Its one caller is UI code (`0x40070412`, task
  level).
- A task preempted by the interrupt in the middle of reading the published reply tears in both, differently: in
  stock the copy rewrites that buffer with the new reply; here the other buffer is published and eDMA 28 refills the
  one being read with the transfer after it. `smp_status` (task level in some paths) reads its 32 bytes again while
  `skl_rpub` moved under it (a read preempted across exactly two flips is not caught).
- Host tools that PEEK `0x800053a4` directly (`tools/dn2watch.py`, `dn2probe`, the reply-audio and SHARC-load
  scripts, `src/dnfw/sampler/live.py`) read the published reply only half of the time; they should read `skl_rpub`
  from the build's layout first (follow-up, not in this change).

## 5. Proof

- `check_stocklink.py rflip`: runs of frames with the link modelled (each push's transfer done at once, the same random
  reply into stock's RB0 and ours' `skl_rdst`), EOQF seen or not, link lengths 2,748 / 2,800 / 2,750 / 2,700 / 2,000,
  service pushes; after every call the writes, peripheral writes and registers through the view, after every transfer
  every SRAM byte through the view and stock's raw getter. Negative controls: the flip publishes nothing, no unflip,
  no copy when there is no push, the raw getter reading the published buffer.
- `rsites`: every site alone from random registers, flags, SRAM and roles. Negative controls: `skl_rpea` pushing
  +0x16, the raw getter reading word 10.
- Every older check (`fill`, `rcopy`, `wd`, `usbout`, `rxclr`, ...) starts ours in a random phase and compares through
  the view.
- The emulator's gate steps never take the flip: their DSPI SR has EOQF clear, so the copy path runs there (stock's
  copy, through the pointers: the readers are exercised, the flip is not). The flip is proved by `linkfast` alone.

## 6. Cost [M-emu]

Round 2's method (`sram-pool-round2.md` 1.1: `emu_cpu_ab.py`'s coupled ColdFire, stock's `ui1200M`, 120 frames, then
80 measured: the sequencer tick and the audio interrupt), main 1bbd5f5c against this branch c02796c1. Two changes to
make the link run at all: stock's push hold-off `0x40287c38` (1,500 frames from power-on, every push skipped while
not 0) was still 800 / 1,380 in these states and was cleared, and DSPI SR's EOQF was forced at each `btst #28` after
its read (the emulator's DSPI never reports a transfer done), so the push, and here the flip, run every frame as on
the DN2.

| a frame | main | reply2x | change |
|---|---:|---:|---:|
| `notes`: SRAM accesses | 15,821.7 | 14,447.7 | **-1,374** (the copy: 687 long loads + 687 long stores) |
| `notes`: instructions in the interrupt | 43,884.6 | 43,364.6 | **-520** (-1.2 %): the copy 557, the flip 37 |
| `notes`: DDR lines / cold8 / warm8 | 582.0 / 596.3 / 355.6 | 582.0 / 596.2 / 355.1 | 0 |
| `stopped`: SRAM accesses | 15,706.5 | 14,332.5 | -1,374 |
| `stopped`: instructions | 42,995.3 | 42,475.3 | -520 |
| `stopped`: DDR lines / cold8 / warm8 | 488.2 / 493.7 / 218.3 | 488.2 / 493.7 / 217.7 | 0 |

The two roles sit in the same 16-byte line as the words every push already touches (`skl_pushes` .. `skl_rdst`, three
aligned lines), so no DDR line is added; the hot code keeps main's addresses up to `mix_clip_in`. On the DN2 this is
roughly 1,400-2,000 cycles of the 166,667 a frame, **~0.8-1.2 % of the CPU** [E: one cycle per SRAM access and per
instruction, UNVERIFIED on the DN2]. Without a push (EOQF clear, the gate's emulator steps) the copy is made as
before: 1,374 SRAM accesses.
