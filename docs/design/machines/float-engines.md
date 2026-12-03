# Float arithmetic in our own engines (2026-11-25)

The question (the User, after v0.72's float EFM `xround` and VO-6 accumulators): can our engines also leave the
56300's exact integer arithmetic where it only rounds a signal? Stage 1 measured where each engine's instructions go
and put the float form of the most promising spots behind module switches. **Stage 2 (the User's go, 2026-11-25):
every switch below is `False`** (the float form): `pi_ma.EXACT`, `pi_ml.MODE_EXACT`, `pi_ml.EXC_EXACT`,
`pi_rc.QF_EXACT`, `trx1.GRID_EXACT`. PI-MA is held by level and octave bands (`bench.PI_MAR`, the User's "Yes,
likeness test"); every other machine keeps test_md's 60 dB. The md_source references of the twelve machines whose
output changed (PI-CC, PI-HH, PI-MA, PI-ML, PI-RC, TRX-B2, TRX-BD, TRX-CL, TRX-RS, TRX-SD, TRX-XC, TRX-XT) were
re-recorded; with the switches `True` every machine matched the previous reference, with `False` exactly those
twelve differed. With the switches `True` the emitted PERC code is byte-identical to main 81f5ee9e's.

## Method

`scripts/dsp_cost.py` (one method for every engine: instructions + 4 x L2 + 10 x DDR, one voice-block, the steady
block). Two additions on this branch:

- `--steps fn [--fn-depth N]`: the engine's side by the innermost N engine functions (outside the DSL) that emitted
  each instruction, so a spot is found by name (e.g. `md.pi_rc._qf < md.pi_rc.one`);
- `--set MODULE.NAME=0|1`: a module switch for the run, so both settings are measured the same way.

Sound: each machine's golden cases (the Machinedrum's DSP2 in the 56300 emulator), with test/test_md.py's own
criteria: SNR at least 60 dB (or the error under 2^-20 RMS), else, for a machine in `bench.float_filters`, the
likeness (level within 1 dB, octave bands within 3 dB).

One voice-block is one frame's work for a voice: 666,667 cycles a frame, so 1,000 instructions = 0.15 % of the CPU
per voice.

## Measured (steady voice-block; engine = the machine's own part, host unchanged)

| engine | switch (spot) | voice now -> float | engine now -> float | engine saved | sound with the switch off |
|---|---|---:|---:|---:|---|
| PI-MA | `pi_ma.EXACT` (6 `xmul` a sample, the 48-bit envelopes and resonator) | 7,346 -> 4,082 | 5,097 -> 1,833 | -64 % (0.49 % of the CPU a voice) | min SNR 55.1 dB, 4 of 45 cases under 60 dB; likeness level 0.01 dB, bands 0.01 dB |
| PI-ML | `pi_ml.MODE_EXACT` (modes' `floor23r` each sample, output floor) | 13,400 -> 11,672 | 11,150 -> 9,422 | -15 % | min SNR 94+ dB, all pass |
| PI-ML | + `pi_ml.EXC_EXACT` (excitation: 2 `xmul` + 48-bit lowpass a sample) | -> 10,043 | -> 7,794 | -30 % both (0.50 % of the CPU a voice) | min SNR 95.5 dB, all pass |
| PI-HH | `pi_rc.QF_EXACT` (`_qf`: the store's floor in the biquads, lines' mix, one-poles) | 9,486 -> 8,195 | 7,238 -> 5,946 | -18 % | below the error floor, all pass |
| PI-RC | `pi_rc.QF_EXACT` | 10,013 -> 8,970 | 7,764 -> 6,720 | -13 % | min SNR 91.1 dB, all pass |
| PI-CC | `pi_rc.QF_EXACT` | 10,052 -> 9,016 | 7,802 -> 6,766 | -13 % | below the error floor, all pass |
| TRX-RS | `trx1.GRID_EXACT` (`env_mul`, `grid`, `sgrid`: Q23 floors of envelopes and filter words) | 7,429 -> 6,015 | 5,180 -> 3,766 | -27 % | min SNR 81.9 dB, all pass |
| TRX-SD | `trx1.GRID_EXACT` | 7,600 -> 6,832 | 5,351 -> 4,583 | -14 % | min SNR 81.2 dB, all pass |
| TRX-B2 | `trx1.GRID_EXACT` | 6,431 -> 5,887 | 4,182 -> 3,638 | -13 % | min SNR 72.5 dB, all pass |
| TRX-XT, TRX-XC | `trx1.GRID_EXACT` | 3,892 -> 3,604 | 1,644 -> 1,356 | -18 % | min SNR 80.0 dB, all pass |
| TRX-CL | `trx1.GRID_EXACT` | 5,776 -> 5,392 | 3,526 -> 3,143 | -11 % | min SNR 76.9 dB, all pass |
| TRX-BD | `trx1.GRID_EXACT` (one `env_mul`, in a branch dsp_cost's default case does not reach) | 4,004 | 1,755 | 0 in that case | min SNR 84.7 dB, all pass |

PI-MA with `EXACT = False` is under test_md's 60 dB on 4 cases: a noise-driven machine (maracas) whose grain
envelope decorrelates, held by its level and spectrum exactly as the TRX hats and P-I metals are (`bench.PI_MAR`
in `bench.float_filters`, the User's decision).

What stays exact in every float form: the pointers and phases (PI-ML's 48-bit excitation pointer, TRX's pitch
ramps), the noise and its thresholds, table indices, TRX-B2's crusher (`ffloor` is the sound), every limiter.

## Not worth it, or exactness needed

- **PI-BD / PI-MT, PI-SD / PI-RS**: the per-sample loops are float already (8 cycles a resonator sample); what is
  integer is the eight modes' coefficients, once a block (~1,300 of ~9,000 engine, estimated 10-14 %). Exact on
  purpose: in float the coefficients were one LSB off and moved the ringing modes (PI-SD: 93 -> 54 dB against the
  reference, docs in pi_sd.py). Not prototyped.
- **Monomachine FM+ / DPRO-WAVE / DENS / DDRW / SID and the decimator**: float already. What is left are the
  56300 limiters (MIN/MAX, which v0.72 kept too) and DDRW's `mul_ssf` truncation, which is the bit reduction itself.
  SID's `mul_ssi` is its integer phase.
- **PLAITS, SOPHIE, DRUM, TB303, ANALOG 2, JUNO, DRONE**: float-native; their `mul_ssi` are random generators and
  index arithmetic. No exactness emulation in the hot loops.
- **Sampler**: not measured (`dsp_cost` needs DT2 1.16/1.17's section 7, not on this Mac); by reading, float, with
  `TRUNC` only for indices. **Inserts**: not in `dsp_cost` (`dsp_cost_fx`); float, `mul_ssi` for their noise.
- Aside, not float: TRX1's `core.sat` loads TOP and -1 at every site (4 instructions, 2 with the bounds held in
  registers): 128-656 per machine.

## Stage 2

Done on claude/float-engines: the switches `False`, PI-MA's likeness hold, the twelve references. Left for the main
session: regenerate PERC's code (`scripts/gen_perc_asm.py`) and what is built from it, run hwrules (PI-ML's float
mode loop is a hardware loop: its last 11 instructions must be 48-bit; it keeps the same harmless-move padding as
the exact loop, unverified by `gate_hwrules.py`), the SHARC runner and the build's steps.
