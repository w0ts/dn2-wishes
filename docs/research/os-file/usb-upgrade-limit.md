# The USB upgrade's 2 MiB limit (found 2026-10-18)

> **2026-12-12: no longer binding for Wishes.** From Wishes 1.1.0 on, Wishes ships only as a Multitone guest (the
> User, 2026-12-12): it is installed into a +Drive slot through Multitone stage 1's receiver (SysEx 7D 03: BEGIN2,
> WRITE, END) and never reaches stock's USB OS upgrade, so this buffer does not bound it. What bounds a guest is
> what stage 1 stages: its RAM window (`mt.h` `MT_WIN..MT_WIN_END`) split in two (`csrc/multitone/s1.h`), the
> unpacked MAIN OS at `MT1_IMG_AT` up to `MT1_IMG_MAX` (5 MiB since stage 1 1.3.0; 4 MiB until 1.2.x) and the container's bytes at `MT1_CONT_AT` up to
> `MT1_CONT_MAX` (2 MiB - 64 KiB since 1.3.0, 3 MiB - 64 KiB before; the container itself is bound by its span, `MT_CONT_HI - MT_CONT_LO`, and only a v1 slot stages it whole), plus what `mt1_slot2_room` checks on the ranges the installer sends
> (`docs/design/multitone/multiboot.md`, "guests leave the 2 MiB USB limit"). `mt.h`'s `MT_CONT_LO..MT_CONT_HI`
> is the SPI NOR's OS container: it binds a flashed OS, not a guest. The preflight checks a guest against
> those, read from the headers (`src/dnfw/multitone/guestfit.py`, `dnfw.safety` rule 6), and prints its 2 MiB
> figure as information only. Everything below still binds every image that is **flashed**: stock, upstream's
> mods and Multitone stage 1 (`scripts/flash_cli.py` and the flasher refuse an image over it).

**What happened.** v0.7 (CZ) sent from Elektron Transfer over USB stalled at the same
point twice, with the bar full and a fraction of a second left; stock 1.11 went
through the same route at once (owner, 2026-10-18). The file was intact (sha256
matched).

**Why.** Transfer's USB route is the running OS's `OsUpgradeStart / Write / End` RPC
(`docs/research/coldfire/midi-rpc.md`). `Write` (`0x40129c56`) appends the raw SysEx and hands each
complete message to the packet processor `0x4012229c`, the same protocol the
bootstrap speaks (`docs/research/os-file/bootstrap.md`). For a `0x7E` data packet it checks the
sequence number and the 7-bit checksum, then decodes 101 bytes to

    receive state 0x4038aec0 (from 0x40122294) + 20 + 101 x packet index

with **no bound** on the index other than the packet count the start marker declares.
The next global after the state is at `0x4058aee0`, so the buffer is `0x200000`
bytes. An image whose data packets decode to more than that writes past it into
other globals of the running OS, which stops answering before the end marker.

| image | decoded bytes | vs 2 MiB |
|---|---|---|
| stock 1.11 | 1,885,266 | +211,886 |
| v0.3 Waverider W2 | 2,095,952 | +1,200 |
| v0.4 PING .. v0.6 RESONATOR | 2,103,xxx .. 2,108,xxx | over |
| v0.7 CZ | 2,112,819 | **-15,667** |
| v0.8 (BITS and PHAS dropped) | 2,076,863 | +20,289 |

**What it did to the unit.** Nothing in flash: the image is written only after the
end marker, which never came. The overrun is in RAM and a power cycle clears it; stock
1.11 installed normally afterwards.

**The rule now.** `dnfw.safety.build_checks` refuses any image whose data packets
decode to more than `0x200000` bytes ("image fits the 2 MiB USB upgrade buffer"), and
the check fails closed if the image is not SysEx. The ship gate's preflight runs it,
so no larger build can be cleared.

**The flash slot.** The image is written to SPI NOR from `0x80000`, erased in 256 KB
blocks (`docs/research/os-file/bootstrap.md`). `0x80000 + 2 MiB = 0x280000` is a whole number of those
blocks; the 2 MiB receive buffer is consistent with a 2 MiB firmware slot, and the
same bound keeps an image inside it. What lies above `0x280000` in flash is still
unmeasured (`docs/research/hardware/hardware.md`, "Open"), which is one more reason the bound is hard.

**Budget from here.** 20 KB under the line with CZ in. Every new feature now has to
pay for itself in image size: a Waverider table is about 9 KB of image, the wave
display's spans for it about 3 KB more.
