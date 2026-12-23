# Total Recall capture: results (2026-12-18)

Live 12.4.17, Elektron's Digitone II plugin 2.26.10, stock 1.12, a nearly empty project. One save, one recall.
Recording `capture/recall1.pcap`; read it with `capture/follow.py FILE --once` and `capture/recall_images.py FILE OUTDIR`.

## Message order

| moment | app to DN2 | DN2 answers |
|---|---|---|
| ENABLE NOW | `50 04` + id, `20 2c`, `50 0c` (id 0), `20 1d` | state 6, state 12, image after 2.3 s, state 2 |
| Live save ("Sync automatically on save" on) | `50 0c` + id, `20 1d` | state 12, image after 2.2 s, state 2 |
| set reopened, states differ | `50 07` + id | state 8, then nothing until somebody chooses |
| Plugin State chosen | `50 04` + id, `20 2c`, `50 0b`, `10 1d` at once | state 6, state 11, state 2 after 4.9 s |

- Live wrote its file only after the image had arrived.
- A knob changed in the plugin: no fetch during the next minute.
- On reopening, the plugin asks "Which state would you like to use for total recall?" (Plugin State / Device State /
  Cancel). It is not fully automatic.
- The recall brought T1's filter frequency back (72.92 -> 108.64).

## Image

- Raw 12,890,116 B; inner LZ4 frame 73,141 B; on the wire 7,603 B in 8 pieces.
- **The plugin repacks the outer frame (7,539 B back) and keeps the inner one byte-identical.**
- The set holds the inner frame as text, length in front: `TotalRecallDataCompressed` = `73141.` + JUCE base64.
  `TotalRecallSessionId` holds the id.
- Two copies differ only in the changed value (0xae02ec, two bytes).

## Second capture: data of ours behind the image (the same day, Wishes test build in a guest slot)

Recording `capture/recall2.pcap`. The test build adds a skippable LZ4 frame with checksums behind the image's frame, in the
inner layer. `capture/als_inner.py SET.als OUT.dn2r` takes the project out of a set, `capture/rtst_check.py` checks the frame.

| | 22,336 B | 1,219,584 B |
|---|---|---|
| inner / on the wire, fetched | 95,642 / 30,232 B | 1,293,278 / 1,227,829 B, 1,238 pieces |
| fetch at ENABLE NOW / at Live's save | 5.4 / 5.0 s | 10.6 / 10.0 s |
| in the set | whole | whole (.als 1,557,488 B) |
| sent back | inner layer byte-identical | inner layer byte-identical |
| SET to state 2 | 9.8 s | 13.1 s |
| the DN2's screen / T1's LFO SPD, -64 before | WHOLE / +48 | WHOLE / +48 |

- **Elektron's plugin carries data behind the image both ways, unchanged.** The length field has 32 bits (top bit = packed).
- It sends no GET of its own after a recall (watched 64 s and 46 s). A Live save within about 1 s of state 2 could still
  store an old value (total-recall.md: the image lags).
- It asked "Plugin State / Device State" each time; nothing about the larger project was said.

## Not known

- Cancel on the DN2, Device State, a set opened with equal states, how long the plugin waits for state 2.
- What the DN2's screen showed on stock (nobody noted it).
