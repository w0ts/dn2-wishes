# Erasing: samples, a firmware's data, a firmware, everything (design, 2026-11-27)

Stage 1 of the work: the User's decisions and what changes where. Nothing is built yet; it waits for the User's go.
Marks: **[D]** read in our code today, **[S]** proposed.

## The User's decisions (2026-11-27)

1. **Three kinds of +Drive storage, kept apart:** the **samples** (one library shared by every firmware), the
   **firmware list** (Multitone's root and its slots, owned by the Multitone root firmware in flash), and **each
   firmware's own data** (Wishes' records, another firmware's records).
2. **A firmware erases only its own data.** Wishes (and every other guest) offers ERASE THIS FIRMWARE'S DATA and
   nothing else: never the samples, never another firmware's data, never a slot.
3. **The Multitone root** (1.12 + MULTITONE, the firmware in flash) and **the web manager** offer the rest:
   - **ERASE SAMPLES**: the shared library only.
   - **REMOVE FIRMWARE (slot n)**: the firmware leaves the list; then the question **ERASE ITS DATA TOO?** (asked on
     the DN2 and in the web manager). Its data is erased only when no other slot holds the same firmware (two
     Wishes versions share one data set).
   - **ERASE EVERYTHING NON-STOCK**: back to plain 1.12 + Multitone: the samples, every firmware's data, the firmware
     list and every slot. Stock's own store (projects, presets) is never touched.
4. **On the DN2 the root's actions are in the PLAY firmware list** (PLAY held at power-on), and also in the web manager.

## Today [D]

| action | where | erases |
|---|---|---|
| ERASE MOD DATA (mode 0, `csrc/sampler/erase.c`, link 28) | Wishes' browser (+DRIVE, ▶) | Wishes' regions **and the sample library** (to its ceiling); shared cells kept when they hold another firmware's section. **2026-11-28: no longer the library. 2026-12-10: renamed ERASE THIS FIRMWARE'S DATA; + the tunings and PERFORM (`erase-mod-data.md`)** |
| ERASE ALL MOD DATA (mode 1, `eraseall.c`, link 70) | Wishes (web manager) | every registered range but stock's, samples included; never Multitone's root, stamps or slots |
| REMOVE FIRMWARE n (mode 2, `eraseall.c`, link 71) | Wishes (web manager) | slot n's 16,384 sectors (FORGET first); its data kept |

Stage 1's receiver (`csrc/multitone/s1rx.c`, 7D 03) runs when the root itself runs (no pick, STOP held, PLAY list).

## The change [S]

| action | runs in | erases | from |
|---|---|---|---|
| ERASE THIS FIRMWARE'S DATA | each firmware (Wishes: erase.c mode 0) | Wishes' regions and sections only; **no longer the library** | Wishes' browser (renamed from ERASE MOD DATA), link 28 |
| ERASE SAMPLES | the root (stage 1) | the library (`DN2L`, 0x700000 .. its ceiling) | PLAY list's TOOLS row; web manager |
| REMOVE FIRMWARE n | the root | FORGET + the slot's sectors; then, on YES to ERASE ITS DATA TOO? and no other slot with the same firmware id, that firmware's registered ranges | PLAY list (a firmware row: a key opens REMOVE); web manager |
| ERASE EVERYTHING NON-STOCK | the root | every range above stock's store: samples, every firmware's ranges, the root, the stamps, every slot | PLAY list's TOOLS row; web manager |

- Wishes loses modes 1 and 2 and link commands 70 / 71 (they move to the root's receiver, new 7D 03 commands).
- The erase driver (TRIM in calls of 2,048 sectors, busy waits, read-back) is shared code moved where stage 1 can
  link it; the register of ranges per firmware id (`dnfw.multitone.mtfw`) is compiled into stage 1.
- Each root action asks twice on the DN2 (as ERASE MOD DATA does today); the web manager asks too.
- After ERASE EVERYTHING the root comes up with no pick and an empty list: 1.12 + MULTITONE.

## Open, to settle while building

- The PLAY list's keys for REMOVE on a firmware row and the TOOLS row's place (last row, below 1.12 + MULTITONE?).
- How the web manager reaches the root: it must ask the User to boot 1.12 + MULTITONE (PLAY list or STOP) first, since
  only the root's receiver does root actions.
- Room in stage 1's flash image for the driver and the menu.

## Gate

Wishes: the erase steps (erase, eraseall rewritten), the relevant `ship_gate --only` steps. Stage 1 (it is the flash):
`ship_gate.py --profile stage1`, in full, once, on the final file (CLAUDE.md rule 2, Multitone stage 1).
