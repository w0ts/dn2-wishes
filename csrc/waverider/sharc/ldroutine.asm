.SECTION/PM seg_pmco;
.GLOBAL ld_routine.;
ld_routine.:
      R0 = 0x4c440000;
      R0 = R0 + R1;
      R1 = R1 - 1;
      IF NE JUMP (PC, -2);
.NOCOMPRESS;
      NOP;
.COMPRESS;
      RTS;
