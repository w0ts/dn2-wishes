/* PARA as one voice (csrc/para/one.c, docs/design/dsp-load/paraphonic-onevoice.md): a chord per leader slot, its places. */
#ifndef PARA_ONE_H
#define PARA_ONE_H

#define PV_PLACES   10                  /* place 0 the leader's own note, 1..9 the joined ones (8 sound, one fading) */
#ifndef PV_ROW_WORDS
#define PV_ROW_WORDS 6                  /* a slot's row for the DSP: 12 halfwords (the chord, 10 places, a spare) */
#endif
_Static_assert(PV_ROW_WORDS == 6 && 1 + PV_PLACES <= 2 * PV_ROW_WORDS, "the row holds the chord and its places");

#define PV_POOL_N   32                  /* the DSP's shadow blocks, every chord's joined notes share them (dnfw.engines.analog2
                                         * .para POOL_N; 16 until 2026-11-25): a sounding joined note holds one */

#define PV_USED  0x01u                  /* the place has had a note in this chord */
#define PV_HELD  0x02u                  /* its note is held (its key, or its gate timer running) */
#define PV_SOUND 0x04u                  /* it sounds (not dropped for a newer note) */
#define PV_TIMED 0x08u                  /* a sequenced note: it ends by its gate timer, not a key-up */

#define PV_LIVE      1                  /* pv_chord.live: a note of the chord held (joins go to it) */
#define PV_RELEASING 2                  /* nothing held, its note-off sent: its row stays live for the DSP's release
                                         * tail until the DSP reports the slot quiet (2026-11-18) */

/* (2026-11-30, cpu-fix: the User, "cpu can NEVER go over") a chord's places as arrays, not an array of places: the
 * bytes every frame reads (pv_out's row, pv_final's flags: note, flags, seq, pitch) sit together, 40 bytes (3 cache
 * lines) instead of one 16-byte place each (10 lines); the gate timers, ages and births beside them. The same values,
 * the same size (168 bytes), the same rows to the DSP */
typedef struct {
    unsigned char note, flags, seq, pitch;  /* the note as recorded (the allocator's, key-ups find it); the pitch the
                                         * ISR plays it at (%d2 at the allocator call: stock's transposes and the
                                         * track's degrees, 2026-11-23) */
} pv_head;

typedef struct {
    unsigned char live, track, seq, pad;
    unsigned int ages;                  /* the chord's notes so far (each place's age) */
    pv_head e[PV_PLACES];               /* each place's note, flags, seq, pitch */
    int len[PV_PLACES];                 /* its gate timer (as 0x80005220[k] for a slot) */
    unsigned int age[PV_PLACES], born[PV_PLACES];   /* its order in the chord; the frame it came */
} pv_chord;
_Static_assert(sizeof(pv_chord) == 168, "a chord: 8 + 10 x (4 + 4 + 4 + 4) bytes");

#endif
