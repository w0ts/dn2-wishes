# Voyce, vendored for the Voyce genie (dnfw.voyce)

**Voyce**, a singing voice machine for the Digitone II: <https://github.com/shhimhuntingrabbits/digivoice-voyce>,
commit `f5f3f61e54ab69a9e3ab0b2925b1e962ab194a85`. Code: **AGPL-3.0-or-later** (the same licence as Wishes). Voyce
derives from dnfw (angellinares/dn2_firmware_explore, AGPL-3.0-or-later); its CREDITS.md names everyone it stands on.

**The voices:** VocalSet: A Singing Voice Dataset, by Julia Wilkins, Prem Seetharaman, Alison Wahl and Bryan Pardo,
ISMIR 2018, doi:10.5281/zenodo.1442513, **CC BY 4.0** (<https://creativecommons.org/licenses/by/4.0/>). Voyce made its
sounds from singers m1, m2, m3, m4, m6, m8, f1, f2, f3, f5 and f7: cut, levelled, resampled to 24 kHz and compressed to 4
or 8 bits, some consonants used backwards, and Classic re-synthesised from the mouth shapes of m1 and m2. This credit
travels with the sound bank and with any lamp or firmware that holds it.

**Methods (Voyce's, no code copied by Voyce):** PSOLA, E. Moulines and F. Charpentier, Speech Communication 9 (1990)
453-467; ADPCM, P. Cummiskey, N. S. Jayant, J. L. Flanagan, BSTJ 52 (1973); register allocation, M. Poletto and V. Sarkar,
ACM TOPLAS 21 (1999).

## The files

| file here | Voyce's file | sha256 of Voyce's file (vy_asm, vy_cc, vy_tables have CRLF line ends there; git keeps LF here) | changed |
|---|---|---|---|
| `vy_eng.py` | `engine/voyce/vy_eng.py` | `45989064a7ff8eca6a0e6c1b20770384840402f4042ecd75bb38fd02a73ea709` | yes, below |
| `vy_cc.py` | `engine/voyce/vy_cc.py` | `1cea9ca13e5b3f36d9a9c4371b991c2ae0b81ef8ebc128434fd0f9625a8bbfe3` | yes, below |
| `vy_sched.py` | `engine/voyce/vy_sched.py` | `a396adec1bf9fb2e3777630f01a4fa3abca194ffcd7d619fcfe6a8288ca77781` | no |
| `vy_asm.py` | `engine/voyce/vy_asm.py` | `70e9b2438ca1cdce984547fc4b69ba1376d0146946e1a42d9ed5e071ffecc540` | yes, below |
| `vy_tables.py` | `engine/voyce/vy_tables.py` | `ddb390544cc8ee8bb4fddaccf6358c2c9068f09b3e7a58bbaa2c09559fbec44a` | yes, below (its BASE is set by dnfw.voyce.genie) |
| `vs_const.py` | `tools/vox_cf/vs_const.py` | `cfb64d522b5c64d9b3e2bbc29772a17f182bb1fbebe9bc2e702307cb4a6ead44` | no |
| `../asm/vx_fdiv.asm` | `engine/asm/vx_fdiv.asm` | `190ffb817691337760bc0c932c915439ee46dfdaeeb12bfae8f0ca6e10e24619` | no (vy_asm reads it from there) |

**Changes in `vy_eng.py` (Wishes, 2026-12-27), each marked "(Wishes genie)":** three words at the end of `Glob`
(`ready`, `last`, `mine`); `ctl()` tests a track's type against `G.mine` (this power-on's runtime type of the genie,
a wide slot) instead of Voyce's 5 on 1.11; a new function `genie()` at the end, the RIFT walk's entry: boot once, the
slot's type, FRESH (the slot's tail and filter history cleared, what Voyce's `voice()` does for a track of another
machine), `ctl()` on the block's first Voyce slot, then `voice()` for the slot into its buffer.

**Changes for the 16-bit sound (Wishes, 2.1.x stage 2, 2026-12-27; the User: the sound bank stored as 16 bits):**
- `vy_eng.py`: the sound is 16-bit (`play()` reads a shot's even samples, each a word's low half: `x16 << 16` as a
  float times 2^-31, exact; `shoot()` starts a shot on a word); `boot()` no longer zeroes the state (the lamp loader zeroes it); the genie's first blocks
  unpack the sound from the lamp's data part (`unpack()`, `unpack_tables()`, `unpack4()`, `unpack8()`,
  `unpack_emit()`, `unpack_copy()`: Voyce's own 4-bit ADPCM and 8-bit mu-law decoders, `vc_codec.decode4/decode8`,
  written in Voyce's language, then the 24 -> 48 kHz expansion of `vc_bank.expand`, rounded to 16 bits), silent until
  done; VOICE is read with the choice knob's rule (`voice_of()`, dnfw.voyce.genie's docstring); Glob gains the
  unpack's words.
- `vy_cc.py`: a builtin `ash(x, k)`, an arithmetic shift right by a constant (`ASHIFT Rx BY -k`).
- `vy_tables.py`: `tables(bank, loaded)`: with a 16-bit bank (dnfw.voyce.bank16) the sound's pointers step 2 bytes and
  the tables carry the sound as int16 (`x16`), exact.
- `vy_asm.py`: in `fir`, the one compute + `F1 = DM(I5, M4)` is split into the compute and the move, the same result
  (scripts/mf_moves.py proves compute + move forms through I4..I7 on stock's words; stock's two DM(I5, M4) words prove
  nothing): one instruction more a loop turn, 16 a call.
- not Voyce's: `../mix16.py` is Voyce's grain loop (`vy_asm.mix`) changed for the 16-bit sound (dnfw.voyce.mix16);
  `../bank16.py` packs Voyce's codes for the lamp and builds the 16-bit sound.

The model is Voyce's own Python reference (`engine/voyce/vy_ref.py`, `engine/samples/voice_chip_261220/vc_ref.py`), run
from `third_party/voyce` (unchanged, its own NOTICE.md; dnfw.voyce.ref); with the 16-bit bank (bank16.loaded16) it is the Wishes model. Measured
against Voyce's floats (scripts/voyce_genie_check.py `float`, 7 render cases): SNR 94.3 to 97.4 dB, error peak 87.8 to
95.5 dB below each case's peak.

**Credits line for docs:** Voyce by shhimhuntingrabbits (github.com/shhimhuntingrabbits/digivoice-voyce, AGPL-3.0-or-later),
built on dnfw; voices from VocalSet by Julia Wilkins, Prem Seetharaman, Alison Wahl and Bryan Pardo (CC BY 4.0), changed
for Voyce (cut, levelled, resampled, compressed).
