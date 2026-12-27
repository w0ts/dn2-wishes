/* Bytes a frame of a sample's format, the one place that says it (docs/design/sampling/stereo-import.md): the library
 * entry's byte 12 and the pool entry's byte 12 (its word 3's low byte):
 *   0 float32, 4 bytes; 1 int16, 2 bytes; 2 int16 stereo, 4 bytes, one word a frame: left low, right high.
 * The library's 0x4C (LIB_LAMP_FMT, lib.c) is a lamp's file, not a sample: its "frames" are bytes, and it is never here.
 * STEREO (dnfw.waverider.pages.stereo_on, on by default) is the build's: off, 2 is no format of ours and each
 * expression below is the one that stood at its place before it. The format, the names and the places are those of
 * upstream's stereo branch (De-Pattern/dn2mk2-firmware, stab/stereo-v116, AGPL) */
#ifndef SMP_FRAME_H
#define SMP_FRAME_H
#ifndef STEREO
#error "STEREO is passed by the build (dnfw.waverider.cpage)"
#endif
#define FMT_ST 2u
#if STEREO
#define FRAME_BYTES(f) ((unsigned int)(f) == 1u ? 2u : 4u)
#define IS_ST(f) ((unsigned int)(f) == FMT_ST)
#else
#define FRAME_BYTES(f) ((f) ? 2u : 4u)
#define IS_ST(f) 0
#endif
#endif
