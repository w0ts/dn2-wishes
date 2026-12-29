/* THRU's ColdFire module (csrc/thru/th_frame.c) on the host: test/test_thru_frame.py writes th_frame_gen.h (dnfw.thru.lamp
 * cf_header(host=True)) and builds this with it. Each case builds a frame, a kit and the voices' tracks, calls th_frame
 * the way rectrig.c ms_frame does, and checks the note bits, LEVELs and sends it leaves. Prints "fails N". */
#include <stdio.h>
#include <string.h>

const unsigned char *th_host_kit;
unsigned int th_host_vt[16];
static unsigned short frame[1344];
#define TH_FRAME_OF(x) ((void)(x), (volatile u16 *)frame)

#include "th_frame.c"

#define THRU_TYPE 64u                               /* the kit's type byte for THRU (a wide slot) */
#define OTHER_TYPE 65u                              /* another wide machine */
u32 smp_wide_word(u32 type)
{
    return type == THRU_TYPE ? TH_WORD : type == OTHER_TYPE ? 0x80401200u : 0u;
}

static unsigned char kit[52 + 1163 * 16 + 0x100];
static int fails;

#define CHECK(c, ...) do { if (!(c)) { fails++; printf("FAIL %s:%d ", __FILE__, __LINE__); printf(__VA_ARGS__); printf("\n"); } } while (0)

static void reset(void)
{
    memset(kit, 0, sizeof kit);
    memset(frame, 0, sizeof frame);
    memset(th_last, 0, sizeof th_last);
    memset(th_ours, 0, sizeof th_ours);
    memset(th_att, 0, sizeof th_att);
    memset(th_att_t, 0, sizeof th_att_t);
    th_host_kit = kit;
    for (u32 v = 0; v < 16u; v++)
        th_host_vt[v] = v;                          /* voice v plays track v */
}

static void type_of(u32 t, u32 ty) { kit[TH_TYPE + TH_STRIDE * t] = (u8)ty; }
static u32 k_of_choice(u32 i, u32 n) { u32 k = 0; while (((k * n) >> 7) < i) k++; return k; }
static void set_knob(u32 v, u32 slot, u32 k) { frame[TH_SLOT(v, slot)] = (u16)(k << 8); }

static void thru_on(u32 t, u32 src_choice, u32 mix, u32 layr)  /* track T is THRU, its voice T; SRC, MIX, LAYR */
{
    type_of(t, THRU_TYPE);
    set_knob(t, TH_SLOT_SRC, k_of_choice(src_choice, TH_NSRC));
    set_knob(t, TH_SLOT_MIX, mix);
    set_knob(t, TH_SLOT_LAYR, layr ? 127u : 0u);
}

static void levels(void)
{
    for (u32 v = 0; v < 16u; v++) {
        frame[TH_LEVEL(v)] = 0x6400;
        for (u32 s = 86u; s <= 88u; s++)
            frame[TH_SLOT(v, s)] = 0x4000;
    }
}

/* one frame: stock's note bits ON, OFF and the levels set, the hook called -> its ON, OFF */
static void step(u32 on, u32 off, u32 *on_out, u32 *off_out)
{
    frame[TH_NOTE_ON] = (u16)on;
    frame[TH_NOTE_OFF] = (u16)off;
    levels();
    th_frame(0, 0, 0, 0);
    *on_out = frame[TH_NOTE_ON];
    *off_out = frame[TH_NOTE_OFF];
}

int main(void)
{
    u32 on, off;

    /* 1. no THRU in the kit: nothing changes (negative control) */
    reset();
    type_of(1, OTHER_TYPE);
    set_knob(1, TH_SLOT_SRC, k_of_choice(1, TH_NSRC));
    step(1u << 0, 0, &on, &off);
    CHECK(on == 1u && off == 0u, "no THRU: bits %x %x", on, off);
    CHECK(frame[TH_LEVEL(0)] == 0x6400, "no THRU: level %x", frame[TH_LEVEL(0)]);
    CHECK(th_thru_mask == 0u, "no THRU: mask %x", th_thru_mask);

    /* 2. track 1 THRU of T1 (track 0), MIX 127, LAYR ON. THRU's voice took a note first */
    reset();
    thru_on(1, 1, 127, 1);
    step(1u << 1, 0, &on, &off);                    /* THRU's own trig, no source voice yet: only its own bit */
    CHECK(on == 2u, "own trig, no source voice: %x", on);
    step(1u << 0, 0, &on, &off);                    /* the source plays: THRU opens with it */
    CHECK(on == 3u, "source trig opens THRU: %x", on);
    CHECK(frame[TH_LEVEL(0)] < 0x6400 && frame[TH_LEVEL(1)] == 0x6400, "MIX 127 starts the cut: %x %x",
          frame[TH_LEVEL(0)], frame[TH_LEVEL(1)]);
    for (int k = 0; k < 40; k++)
        step(0, 0, &on, &off);
    CHECK(frame[TH_LEVEL(0)] == 0 && frame[TH_SLOT(0, 86)] == 0 && frame[TH_SLOT(0, 88)] == 0,
          "MIX 127 after the fade: level %x sends %x", frame[TH_LEVEL(0)], frame[TH_SLOT(0, 86)]);
    step(0, 1u << 0, &on, &off);                    /* the source's note off closes THRU's (ours) */
    CHECK(off == 3u, "source off closes THRU: %x", off);
    step(1u << 1, 0, &on, &off);                    /* THRU's own trig: the source's last voice plays too */
    CHECK(on == 3u, "THRU trig plays the source: %x", on);
    step(0, 1u << 0, &on, &off);                    /* the source's own note off now: THRU's note is its own, kept */
    CHECK(off == 1u, "own THRU note kept on the source's off: %x", off);
    step(0, 1u << 1, &on, &off);                    /* THRU's off closes the source note it opened */
    CHECK(off == 3u, "THRU off closes the source it opened: %x", off);

    /* 3. MIX 0: the source untouched; MIX 64: about half */
    reset();
    thru_on(1, 1, 0, 0);
    step(3u, 0, &on, &off);
    for (int k = 0; k < 40; k++)
        step(0, 0, &on, &off);
    CHECK(frame[TH_LEVEL(0)] == 0x6400, "MIX 0: %x", frame[TH_LEVEL(0)]);
    reset();
    thru_on(1, 1, 64, 0);
    step(3u, 0, &on, &off);
    for (int k = 0; k < 40; k++)
        step(0, 0, &on, &off);
    CHECK(frame[TH_LEVEL(0)] > 0x3000 && frame[TH_LEVEL(0)] < 0x3500, "MIX 64: %x", frame[TH_LEVEL(0)]);

    /* 4. LAYR OFF: no bits added, MIX still cuts */
    reset();
    thru_on(1, 1, 127, 0);
    step(1u << 1, 0, &on, &off);
    step(1u << 0, 0, &on, &off);
    CHECK(on == 1u, "LAYR OFF: %x", on);
    for (int k = 0; k < 40; k++)
        step(0, 0, &on, &off);
    CHECK(frame[TH_LEVEL(0)] == 0, "LAYR OFF, MIX 127: %x", frame[TH_LEVEL(0)]);

    /* 5. refused: SRC its own track, SRC a THRU track, SRC OFF, SRC IN: nothing added, nothing cut */
    reset();
    thru_on(1, 2, 127, 1);                          /* SRC T2 = track 1 itself */
    step(3u, 0, &on, &off);
    step(1u << 0, 0, &on, &off);
    CHECK(on == 1u && frame[TH_LEVEL(1)] == 0x6400, "SRC itself: %x %x", on, frame[TH_LEVEL(1)]);
    reset();
    thru_on(1, 3, 127, 1);                          /* track 1 THRU of T3 (track 2), which is THRU too */
    thru_on(2, 1, 127, 1);
    step(7u, 0, &on, &off);
    step(1u << 2, 0, &on, &off);
    CHECK(!(on & 2u), "SRC a THRU: %x", on);
    for (int k = 0; k < 40; k++)
        step(0, 0, &on, &off);
    CHECK(frame[TH_LEVEL(2)] == 0x6400 && frame[TH_LEVEL(0)] == 0, "SRC a THRU: %x, its own source %x",
          frame[TH_LEVEL(2)], frame[TH_LEVEL(0)]);
    reset();
    thru_on(1, 0, 127, 1);
    step(3u, 0, &on, &off);
    step(1u << 0, 0, &on, &off);
    CHECK(on == 1u && frame[TH_LEVEL(0)] == 0x6400, "SRC OFF: %x %x", on, frame[TH_LEVEL(0)]);
    reset();
    thru_on(1, 17, 127, 1);                         /* IN */
    step(3u, 0, &on, &off);
    step(1u << 0, 0, &on, &off);
    CHECK(on == 1u && frame[TH_LEVEL(0)] == 0x6400, "SRC IN: %x %x", on, frame[TH_LEVEL(0)]);

    /* 6. one voice: THRU's newest voice is the one opened; a voice moved to another track snaps back, no fade over */
    reset();
    thru_on(1, 1, 127, 1);
    th_host_vt[5] = 1;                              /* voice 5 plays track 1 too (its frame words: track 1's knobs) */
    set_knob(5, TH_SLOT_SRC, k_of_choice(1, TH_NSRC));
    set_knob(5, TH_SLOT_MIX, 127);
    set_knob(5, TH_SLOT_LAYR, 127);
    step(1u << 1, 0, &on, &off);
    step(1u << 5, 0, &on, &off);                    /* THRU's newest voice is 5 */
    step(1u << 0, 0, &on, &off);
    CHECK(on == (1u | 1u << 5), "the newest THRU voice opens: %x", on);
    for (int k = 0; k < 40; k++)
        step(0, 0, &on, &off);
    th_host_vt[0] = 7;                              /* the source's voice now plays track 7 */
    step(0, 0, &on, &off);
    CHECK(frame[TH_LEVEL(0)] == 0x6400, "a voice moved off the source: %x", frame[TH_LEVEL(0)]);

    /* 7. no kit yet (the pointer 0): nothing */
    reset();
    th_host_kit = 0;
    step(1u, 0, &on, &off);
    CHECK(on == 1u && th_thru_mask == 0u, "no kit: %x", on);

    printf("frames %u fails %d\n", th_frames, fails);
    return fails ? 1 : 0;
}
