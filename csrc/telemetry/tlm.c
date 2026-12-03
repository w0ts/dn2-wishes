/* Telemetry, the implementation. See tlm.h for what this is for.
 *
 * **The transmit seam is deliberately one function.** `tlm_send3` is the only
 * place that knows how a byte leaves the instrument, so locating the firmware's
 * MIDI transmit routine changes this file and nothing else. Everything above it
 * -- masking, splitting, rate limiting -- is testable without it.
 *
 * **Resolved 2026-09-24.** `MidiOutputStream`'s vtable sits at `0x40207c98`;
 * its `put(byte)` appends to a buffer at `this+20` and tail-calls `flush`, and
 * `flush` calls `0x401233f2(buffer, count, port, flags)`. The three callers
 * outside the class push `port` and `flags` as constants, so this needs no
 * stream instance and no object at all -- three bytes on our own stack and one
 * call.
 *
 * **Untested on hardware.** It faults or it does not; nothing here has sent a
 * byte to a real instrument yet. In the emulator (scripts/emu_tlm.py, stock 1.12's own USB path) it does send:
 * one USB-MIDI packet per message in the IN ring, decoded by midi_watch.
 *
 * **It must never wait (2026-11-28, docs/research/coldfire/usb-stall.md).** Stock's sink waits in three ways, all
 * measured in the emulator on the unguarded version: for a free transfer descriptor (30 messages with a host that
 * reads nothing, then up to its 50 ms watchdog), for the USB writer mutex when another task holds it, and a message
 * sent while stock's sender has a SysEx open is taken as SysEx data. A caller in the audio engine's timing cannot wait,
 * so `tlm_send3` asks first (same checks as livectl's ubx_send_ok) and leaves the message out, counted in
 * `tlm_skips`, when stock's sender would wait or mix.
 */
#include "tlm.h"

#include "dn2_111.h"

/* `tx(buffer, count, port, flags)` -- see DN2_MIDI_TX in dn2_111.h. */
typedef int (*midi_tx_fn)(const u8 *buf, u32 count, u32 port, u32 flags);

#define TLM_SLOTS 4
static u16 counter[TLM_SLOTS];

int tlm_available(void)
{
    return DN2_MIDI_TX != 0;
}

/* stock 1.12's words (usb-stall.md): the writer mutex's owner and the running task, the USB state and the controller's
 * ENDPTCTRL1, the IN ring's queued bytes, the descriptor free list (next at +52), the output parser's SysEx state */
#define W(a) (*(volatile u32 *)(a))
#define MUTEX_OWNER 0x4664BDE4u
#define TASK_NOW    0x4664BCDCu
#define USB_STATE   0x4058F220u
#define USB_HW      0xFC0B01C4u
#define USB_QUEUED  0x4058F224u
#define DTD_FREE    0x4058F364u
#define DTD_LO      0x80000200u
#define DTD_HI      0x80000A00u
#define OUT_STATE   0x4058F210u
#define RING_ROOM   4091        /* stock's sender spins while queued + the message's packets exceed this */

u32 tlm_skips;

/* 1 when stock's sender will send three bytes now without waiting (or drops them at once: USB down) */
static int tlm_can_send(void)
{
    u32 owner = W(MUTEX_OWNER);
    u32 p, n = 0;

    if (owner != 0u && owner != W(TASK_NOW))
        return 0;                           /* the take would block this task */
    if (W(OUT_STATE) == 0xF0u)
        return 0;                           /* a SysEx is open: our status byte would be read as its data */
    if (W(USB_STATE) != 1u || W(USB_HW) == 0u)
        return 1;                           /* stock drops the message at once */
    if ((int)W(USB_QUEUED) + 4 > RING_ROOM)
        return 0;                           /* the ring is full: it would spin */
    for (p = W(DTD_FREE); p >= DTD_LO && p < DTD_HI && n < 3u; p = W(p + 52u))
        n++;
    return n >= 2u;                         /* one for us, one left for the next OUT transfer's repost */
}

static void tlm_send3(u8 status, u8 d1, u8 d2)
{
    u8 msg[3];

    if (!tlm_can_send()) {
        tlm_skips++;
        return;
    }

    msg[0] = status;
    msg[1] = d1;
    msg[2] = d2;
    ((midi_tx_fn)DN2_MIDI_TX)(msg, 3u, DN2_MIDI_PORT, DN2_MIDI_FLAGS);
}

void tlm_cc(u8 cc, u8 value)
{
    tlm_send3((u8)(0xB0u | ((TLM_CHANNEL - 1) & 0x0Fu)),
              (u8)(cc & 0x7Fu), (u8)(value & 0x7Fu));
}

void tlm_cc14(u8 cc_lo, u8 cc_hi, u16 value)
{
    tlm_cc(cc_lo, (u8)(value & 0x7Fu));
    tlm_cc(cc_hi, (u8)((value >> 7) & 0x7Fu));
}

int tlm_every(u8 slot, u16 n)
{
    if (slot >= TLM_SLOTS || n == 0)
        return 0;
    if (++counter[slot] < n)
        return 0;
    counter[slot] = 0;
    return 1;
}
