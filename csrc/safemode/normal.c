/* The normal boot's two Multitone calls, linked into the page renderer's chunk (formerly SAFE MODE's normal-boot half).
 *
 *   sm_late   from dn7_late (lzma7late.S) at 0x400cf0f2, the eMMC-ready point, before the DSP upload and before
 *             any UI, MIDI or +Drive task exists: the Multitone boot probe's decision point and the guest's bar.
 *   sm_poll   from wr_poll, every UI pass: the probe's first UI pass and the bar at 100 %; after SM_HEALTHY panel
 *             ticks (30 s of UI) the healthy report to Multitone (csrc/multitone/guestrx.c mt_healthy), once.
 *
 * 2026-12-05 (the User's cut, for room): SAFE MODE's own half is gone (the boot record, STOP held alone at power-on,
 * the crash-loop SAFE reset, stock7rx.c's 7D 02 receiver). Multitone replaced SAFE MODE: a guest keeps stage 1's
 * STOP at power-on and its failed-boot counter; a Wishes flashed directly as the OS has no STOP recovery of its own
 * any more. The SAFE MODE kernel chunk still ships (dnfw.mods.safemode) but nothing here can enter it.
 *
 * sm_state is kept for the guest harnesses (scripts/emu_guest_long.py, emu_multitone_s1.py): 10 in a Multitone
 * guest, 0 otherwise. */

#include "sm.h"
#include "mtprobe.h"
#include "../multitone/progress.h"
#include "../multitone/guest.h"

typedef uint32_t u32;

#define SM_TICK   (*(volatile u32 *)0x466768B0u)                     /* the panel module's tick, 0..4095, wraps */
#define SM_STATE_GUEST 10u

u32 sm_state __attribute__((section(".data"))) = 0;     /* 0 flashed as the OS, 10 a Multitone guest */
static u32 sm_mono __attribute__((section(".data"))) = 0, sm_last __attribute__((section(".data"))) = 0;
static u32 sm_polls __attribute__((section(".data"))) = 0, sm_done __attribute__((section(".data"))) = 0;
static u32 mtp_ui __attribute__((section(".data"))) = 0;

void sm_late(void)
{
    mtp_stamp(0);                                       /* the Multitone boot probe: the decision point */
    mt_prog_guest(0);                                   /* booted by Multitone: its bar goes on (progress.h) */
    if (mt_guest_booted(MT_PROG_UC))
        sm_state = SM_STATE_GUEST;
}

void sm_poll(void)
{
    if (!mtp_ui) {                                      /* the Multitone boot probe: the first UI pass */
        mtp_ui = 1;
        mtp_stamp(1);
        mt_prog_guest(1);                               /* ... to 100 % */
    }
    if (sm_done)
        return;
    u32 t = SM_TICK & 4095u;
    if (sm_polls++)
        sm_mono += (t - sm_last) & 4095u;
    sm_last = t;
    if (sm_mono >= SM_HEALTHY) {
        extern void mt_healthy(void);                   /* Multitone (csrc/multitone/guestrx.c), on its own */
        sm_done = 1;
        mt_healthy();
    }
}
