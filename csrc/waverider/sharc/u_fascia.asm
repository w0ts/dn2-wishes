// u_fascia.asm -- RIFT's FASCIA (machine type 36) as a genie unit. RIFT by De-Pattern (DN2-Rift),
// AGPL-3.0 (src/dnfw/rift/NOTICE.md). GENERATED from dnfw.rift.genie (unit); do not edit.

.SECTION/PM seg_pmco;

.GLOBAL wr_rift_u_fascia.;
wr_rift_u_fascia.:
      I1 = -0x6effff80;
      R10 = DM(0x26fc0c);
      R10 = PASS R10;
      IF EQ JUMP (PC, 0x20);             // -> wr_ufsc_else_1.
.GLOBAL b_1.;
b_1.:
      R0 = DM(0x26fc04);
      R15 = 0xf80;
      R8 = R0 * R15 (SSI);
      R13 = -0x70000000;
      R13 = R13 + R8;
      I2 = R13;
      R8 = 0x0;
      DM(30, I2) = R8;
      DM(991, I2) = R8;
      DM(0, I2) = R8;
      DM(1, I2) = R8;
      DM(2, I2) = R8;
      DM(856, I2) = R8;
.GLOBAL wr_ufsc_else_1.;
wr_ufsc_else_1.:
      R12 = 0x1;
      R9 = DM(0x26fc04);
      R10 = R9 + R9, DM(-31, I1) = R12;
      R13 = 0xf80;
      R12 = -0x70000000;
      R14 = R9 * R13 (SSI), R8 = DM(-31, I1);
      R12 = R12 + R14;
      I3 = R12;
      R8 = LSHIFT R8 BY R9, DM(23, I1) = R12;
      R13 = DM(0x25c4ac);
      R1 = LSHIFT R13 BY -16;
      R8 = R8 AND R1;
      DM(-0x6fff0744) = R8;
      R14 = 0x25c4c0;
      R0 = R14 + R10;
      I12 = 0x82d851;                        // return address - 1: wr_ufsc_ret_2. - 1
      JUMP (PC, 0x4f30);                   // -> wr_ufsc_sub_half.
.GLOBAL wr_ufsc_ret_2.;
wr_ufsc_ret_2.:
      R2 = 0x3c010204;
      R12 = 0x7f;
      R8 = LSHIFT R0 BY -8;
      R14 = 0x25c48e;
      R11 = MIN(R8, R12);
      R0 = R14 + R10;
      R15 = 0x0;
      F5 = FLOAT R11 BY R15;
      F4 = F5 * F2;
      I12 = 0x82d86c;                        // return address - 1: wr_ufsc_ret_3. - 1
      JUMP (PC, 0x4f15);                   // -> wr_ufsc_sub_half.
.GLOBAL wr_ufsc_ret_3.;
wr_ufsc_ret_3.:
      R13 = LSHIFT R9 BY 2;
      R12 = 0x26fcd0;
      R13 = R13 + R12;
      I2 = R13;
      R12 = -0x8;
      F8 = FLOAT R0 BY R12, R14 = DM(0, I2);
      R14 = PASS R14;
      IF EQ JUMP (PC, 0xb);             // -> wr_ufsc_else_4.
.GLOBAL b_2.;
b_2.:
      R5 = 0x0;
      DM(0, I3) = R5;
      DM(0, I2) = R5;
      DM(2, I3) = R5;
.GLOBAL wr_ufsc_else_4.;
wr_ufsc_else_4.:
      R12 = DM(-0x6fff0744);
      R12 = PASS R12;
      IF EQ JUMP (PC, 0x10);             // -> wr_ufsc_else_5.
.GLOBAL b_3.;
b_3.:
      R13 = LSHIFT R9 BY 2;
      R5 = 0x26fc90;
      R13 = R13 + R5;
      I2 = R13;
      R7 = 0x0;
      DM(0, I2) = R7;
.GLOBAL wr_ufsc_else_5.;
wr_ufsc_else_5.:
      R5 = DM(-0x6fff0744);
      R1 = 0x10;
      R5 = PASS R5, DM(3, I1) = R1;
      IF EQ JUMP (PC, 0x2f5);             // -> wr_ufsc_else_6.
.GLOBAL b_4.;
b_4.:
      R5 = 0x0;
      DM(991, I3) = R5;
.GLOBAL wr_ufsc_fi_7.;
wr_ufsc_fi_7.:
      R14 = DM(-31, I1);
      R13 = DM(0x25c4b0);
      R12 = LSHIFT R14 BY R9;
      R12 = R12 AND R13;
      IF EQ JUMP (PC, 0x7);             // -> wr_ufsc_else_19.
.GLOBAL b_13.;
b_13.:
      R15 = DM(-31, I1);
      DM(32, I3) = R15;
.GLOBAL wr_ufsc_else_19.;
wr_ufsc_else_19.:
      R13 = DM(0, I3);
      R1 = DM(-31, I1);
      COMP(R13, R1);
      IF EQ JUMP (PC, 0x7);             // -> wr_ufsc_else_20.
.GLOBAL b_14.;
b_14.:
      R7 = 0x0;
      DM(0, I3) = R7;
.GLOBAL wr_ufsc_else_20.;
wr_ufsc_else_20.:
      R7 = DM(1, I3);
      COMP(R7, R1);
      IF EQ JUMP (PC, 0x7);             // -> wr_ufsc_else_21.
.GLOBAL b_15.;
b_15.:
      R14 = 0x0;
      DM(1, I3) = R14;
.GLOBAL wr_ufsc_else_21.;
wr_ufsc_else_21.:
      R14 = DM(2, I3);
      COMP(R14, R1);
      IF EQ JUMP (PC, 0x7);             // -> wr_ufsc_else_22.
.GLOBAL b_16.;
b_16.:
      R0 = 0x0;
      DM(2, I3) = R0;
.GLOBAL wr_ufsc_else_22.;
wr_ufsc_else_22.:
      R7 = DM(-0x6fff0744);
      R7 = PASS R7;
      IF EQ JUMP (PC, 0x12);             // -> wr_ufsc_else_23.
.GLOBAL b_17.;
b_17.:
      DM(3, I3) = R8;
      DM(4, I3) = R4;
      DM(1, I3) = R1;
      R0 = 0x0;
      R11 = DM(0, I3);
      DM(973, I3) = R0;
      DM(2, I3) = R11;
.GLOBAL wr_ufsc_else_23.;
wr_ufsc_else_23.:
      R0 = DM(0, I3);
      R15 = DM(1, I3);
      R14 = 0x40000000;
      R8 = R0 OR R15, DM(-30, I1) = R14;
      IF EQ JUMP (PC, 0xa61);             // -> wr_ufsc_else_24.
.GLOBAL b_18.;
b_18.:
      R15 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R15 = R15 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R15 + R13, R9 = DM(-31, I1);
      R8 = 0x20;
      R2 = 0x0;
      R11 = 0x64;
      R14 = 0x3f008312;
      R7 = PASS R2;
.GLOBAL wr_ufsc_loop_25.;
wr_ufsc_loop_25.:
      R15 = LSHIFT R2 BY 2;
      R12 = -0x6dfffc54;
      R12 = R12 + R15;
      I2 = R12;
      R0 = DM(0, I2);
      R12 = 0xffffff;
      R12 = R12 AND R0;
      R12 = R12 + R10;
      R1 = -0x4;
      R1 = R1 AND R12;
      R15 = 0x2;
      I2 = R1;
      R12 = R12 AND R15, R15 = DM(0, I2);
      R5 = LSHIFT R0 BY -24;
      R13 = LSHIFT R15 BY -16;
      R12 = PASS R12;
      IF NE R15 = PASS R13;
      R12 = 0xffff;
      R12 = R12 AND R15;
      R12 = LSHIFT R12 BY -8;
      R0 = MAX(R12, R7);
      R4 = MIN(R0, R5);
      R15 = 0x7f;
      COMP(R5, R15);
      IF EQ JUMP (PC, 0x14);             // -> wr_ufsc_else_27.
.GLOBAL b_20.;
b_20.:
      F1 = FLOAT R4 BY R7;
      R15 = 0x3f877777;
      R0 = 0x3fa28f5c;
      COMP(R5, R11);
      IF EQ R15 = PASS R0;
      F1 = F1 * F15;
      F1 = F1 + F14;
      R4 = TRUNC F1;
      R6 = PASS R14;
.GLOBAL wr_ufsc_else_27.;
wr_ufsc_else_27.:
      R15 = LSHIFT R2 BY 2;
      R13 = -0x6dfffbd4;
      R15 = R15 + R13;
      I2 = R15;
      R2 = R9 + R2, R13 = DM(0, I2);
      R15 = -0x6fff0800;
      R13 = R13 + R15;
      I2 = R13;
      DM(0, I2) = R4;
      R8 = R8 - 1;
      R12 = PASS R9;
      R8 = PASS R8;
      IF NE JUMP (PC, -0x5d);             // -> wr_ufsc_loop_25.
.GLOBAL wr_ufsc_else_27_x1126.;
wr_ufsc_else_27_x1126.:
      R1 = DM(2, I3);
      R15 = 0x3;
      DM(12, I1) = R15;
      R14 = DM(0, I3);
      R14 = R1 AND R14, DM(-8, I1) = R2;
      IF EQ JUMP (PC, 0x2c1);             // -> wr_ufsc_else_29.
.GLOBAL b_23.;
b_23.:
      R2 = DM(-0x6fff0800);
      R15 = LSHIFT R2 BY 1;
      R12 = LSHIFT R2 BY 2;
      R14 = 0x4970;
      R12 = R12 + R15;
      R0 = LSHIFT R12 BY -7;
      R15 = 0x5;
      R9 = MIN(R0, R15);
      R15 = LSHIFT R9 BY 2;
      R1 = -0x6dfff634;
      R15 = R15 + R1;
      I2 = R15;
      R10 = DM(0, I2);
      R8 = R14 + R10, R0 = DM(12, I1);
      R11 = PASS R7;
      COMP(R9, R0);
      IF GE JUMP (PC, 0x9);             // -> wr_ufsc_else_30.
.GLOBAL b_24.;
b_24.:
      R13 = DM(-31, I1);
      R9 = PASS R9;
      IF NE R11 = PASS R13;
.GLOBAL wr_ufsc_else_30.;
wr_ufsc_else_30.:
      R2 = DM(-0x6fff07fc);
      R15 = LSHIFT R2 BY 2;
      R1 = LSHIFT R2 BY 1;
      R15 = R15 + R1, R1 = DM(12, I1);
      R12 = LSHIFT R15 BY -7;
      R0 = 0x5;
      R9 = MIN(R12, R0);
      R15 = LSHIFT R9 BY 2;
      R12 = -0x6dfff604;
      R15 = R15 + R12;
      I2 = R15;
      R2 = DM(0, I2);
      R8 = R8 + R2;
      COMP(R9, R1);
      IF GE JUMP (PC, 0x9);             // -> wr_ufsc_else_32.
.GLOBAL b_26.;
b_26.:
      R10 = DM(-31, I1);
      R9 = PASS R9;
      IF NE R11 = PASS R10;
.GLOBAL wr_ufsc_else_32.;
wr_ufsc_else_32.:
      R15 = DM(-0x6fff07dc);
      R10 = LSHIFT R15 BY 1;
      R13 = LSHIFT R15 BY 3;
      R15 = DM(-0x6fff07e0);
      R10 = R10 + R13;
      R12 = LSHIFT R15 BY 0;
      R15 = LSHIFT R15 BY 3;
      R14 = LSHIFT R10 BY -7;
      R12 = R12 + R15;
      R2 = 0x9;
      R1 = MIN(R14, R2);
      R15 = LSHIFT R12 BY -7;
      R10 = LSHIFT R1 BY 2;
      R0 = 0x8;
      R9 = MIN(R15, R0);
      R0 = -0x6dfff57c;
      R10 = R10 + R0;
      R12 = LSHIFT R9 BY 2;
      I2 = R10;
      R10 = -0x6dfff5c8;
      R10 = R10 + R12, R12 = DM(0, I2);
      I2 = R10;
      R10 = R8 + R12, R12 = DM(0, I2);
      R8 = R10 + R12;
      R11 = PASS R11;
      IF EQ JUMP (PC, 0xf);             // -> wr_ufsc_else_34.
.GLOBAL b_28.;
b_28.:
      R13 = LSHIFT R9 BY 2;
      R15 = -0x6dfff530;
      R15 = R15 + R13;
      I2 = R15;
      R12 = DM(0, I2);
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_34.;
wr_ufsc_else_34.:
      R0 = DM(-0x6fff07b8);
      R12 = DM(-0x6fff0788);
      R15 = 0x4cf4;
      R2 = 0x40;
      R15 = R15 + R8;
      R10 = 0x47e0;
      COMP(R0, R2);
      IF NE R8 = PASS R15;
      R13 = 0x157c;
      R14 = DM(-0x6fff07bc);
      R15 = DM(-0x6fff07b4);
      R10 = R10 + R8;
      COMP(R12, R7);
      IF NE R8 = PASS R10;
      R13 = R13 + R8;
      R12 = 0x578;
      COMP(R15, R7);
      IF NE R8 = PASS R13;
      R15 = 0x17d4;
      R15 = R15 + R8;
      R2 = DM(-0x6fff07ac);
      COMP(R14, R7);
      IF NE R8 = PASS R15;
      R1 = DM(-0x6fff07a4);
      R12 = R12 + R8;
      R14 = 0x640;
      COMP(R2, R7);
      IF NE R8 = PASS R12;
      R9 = DM(-0x6fff078c);
      R15 = 0xed8;
      R2 = DM(-0x6fff079c);
      R14 = R14 + R8;
      R13 = 0x1068;
      COMP(R1, R7);
      IF NE R8 = PASS R14;
      R15 = R15 + R8;
      R14 = DM(-0x6fff07a0);
      COMP(R2, R7);
      IF NE R8 = PASS R15;
      R13 = R13 + R8;
      R15 = 0x1af4;
      COMP(R9, R7);
      IF NE R8 = PASS R13;
      R1 = 0x3714;
      R10 = DM(-0x6fff07f0);
      R1 = R8 + R1;
      COMP(R14, R7);
      IF NE R8 = PASS R1;
      R12 = DM(-0x6fff07c0);
      R15 = R15 + R8;
      R13 = 0x1450;
      COMP(R10, R7);
      IF NE R8 = PASS R15;
      R14 = 0x44c;
      R2 = DM(-0x6fff07a8);
      R14 = R14 + R8;
      R0 = DM(-0x6fff07f4);
      COMP(R2, R7);
      IF NE R8 = PASS R14;
      R10 = 0x898;
      R13 = R13 + R8;
      COMP(R12, R7);
      IF NE R8 = PASS R13;
      R14 = 0x2a94;
      R10 = R10 + R8;
      R2 = 0x90;
      COMP(R0, R7);
      IF NE R8 = PASS R10;
      R12 = DM(-0x6fff07c8);
      R14 = R14 + R8;
      COMP(R12, R7);
      IF NE R8 = PASS R14;
      R10 = 0x81;
      COMP(R2, R10), DM(-2, I1) = R8;
      IF NE JUMP (PC, 0xf);             // -> wr_ufsc_else_49.
.GLOBAL b_43.;
b_43.:
      R12 = LSHIFT R8 BY -2;
      R8 = R8 + R12, R1 = DM(-2, I1);
      R0 = LSHIFT R1 BY -4;
      R8 = R8 + R0;
      DM(-2, I1) = R8;
.GLOBAL wr_ufsc_else_49.;
wr_ufsc_else_49.:
      R14 = DM(990, I3);
      R15 = LSHIFT R14 BY -4;
      R10 = DM(989, I3);
      R9 = R14 + R15, R8 = DM(-2, I1);
      COMP(R8, R10);
      DM(989, I3) = R8;
      IF EQ JUMP (PC, 0x15f);             // -> wr_ufsc_else_50.
.GLOBAL b_44.;
b_44.:
      R9 = MAX(R9, R8);
.GLOBAL wr_ufsc_fi_51.;
wr_ufsc_fi_51.:
      DM(-2, I1) = R9;
.GLOBAL wr_ufsc_fi_53.;
wr_ufsc_fi_53.:
      R1 = DM(0x2de13c);
      R8 = EMUCLK;
      R14 = 0x3f800000;
      R15 = R8 - R1, R12 = DM(-2, I1);
      R9 = DM(0x2de000);
      R8 = R15 + R12, DM(-32, I1) = R14;
      COMP(R8, R9);
      IF LE JUMP (PC, 0x421);             // -> wr_ufsc_else_99.
.GLOBAL b_89.;
b_89.:
      R1 = DM(0x26fc04);
      R13 = LSHIFT R1 BY 2;
      R11 = 0x254a60;
      R13 = R11 + R13, R5 = DM(0, I3);
      I2 = R13;
      R5 = PASS R5, R12 = DM(0, I2);
      I0 = R12;
      IF EQ JUMP (PC, 0x3ed);             // -> wr_ufsc_else_100.
.GLOBAL b_90.;
b_90.:
      R5 = DM(971, I3);
      R6 = DM(-32, I1);
      R7 = 0x3d000000;
      R10 = DM(3, I1);
      LCNTR = R10, DO wr_ufsc_loop_101_e1. UNTIL LCE;
.GLOBAL wr_ufsc_loop_101.;
wr_ufsc_loop_101.:
      F3 = F6 - F7;
      F6 = F3 - F7;
      F3 = F3 * F5;
      F3 = F5 * F6, DM(I0, M6) = R3;
.GLOBAL wr_ufsc_loop_101_e1.;
wr_ufsc_loop_101_e1.:
      DM(I0, M6) = R3;
.GLOBAL b_91.;
b_91.:
      R14 = 0x0;
      DM(971, I3) = R14;
.GLOBAL wr_ufsc_fi_102.;
wr_ufsc_fi_102.:
      R12 = DM(973, I3);
      R15 = DM(-31, I1);
      R8 = R15 + R12, R12 = DM(1, I3);
      DM(973, I3) = R8;
      COMP(R12, R15);
      IF NE JUMP (PC, 0x3cc);             // -> wr_ufsc_else_104.
.GLOBAL b_92.;
b_92.:
      R0 = 0x0;
      R6 = 0x8;
      COMP(R8, R6), DM(0, I3) = R0;
      DM(2, I3) = R0;
      IF LE JUMP (PC, 0x5);             // -> wr_ufsc_fi_108.
.GLOBAL b_93.;
b_93.:
      DM(1, I3) = R0;
.GLOBAL wr_ufsc_fi_108.;
wr_ufsc_fi_108.:
      R9 = DM(-31, I1);
      DM(0x2de0e4) = R9;
.GLOBAL wr_ufsc_fi_133.;
wr_ufsc_fi_133.:
      R4 = DM(0, I3);
      R9 = DM(0x26fc04);
      R4 = PASS R4;
      IF EQ JUMP (PC, 0x3f);             // -> wr_ufsc_else_135.
.GLOBAL b_107.;
b_107.:
      R12 = DM(991, I3);
      R12 = PASS R12;
      IF EQ JUMP (PC, 0x38);             // -> wr_ufsc_else_135.
.GLOBAL b_108.;
b_108.:
      R15 = LSHIFT R9 BY 2;
      R11 = R11 + R15;
      I2 = R11;
      R9 = DM(0, I2);
      I0 = R9;
      R13 = 0x0;
      R7 = PASS R13;
      LCNTR = R10, DO wr_ufsc_loop_137_e2. UNTIL LCE;
.GLOBAL wr_ufsc_loop_137.;
wr_ufsc_loop_137.:
      R15 = DM(I0, M6);
      F8 = MAX(F7, F15), R12 = DM(I0, M6);
      F14 = F13 - F15;
      F15 = F13 - F12;
      F11 = MAX(F8, F14);
      F8 = MAX(F11, F12);
.GLOBAL wr_ufsc_loop_137_e2.;
wr_ufsc_loop_137_e2.:
      F7 = MAX(F8, F15);
.GLOBAL b_109.;
b_109.:
      R8 = 0x3b800000;
      COMP(F7, F8);
      IF LT JUMP (PC, 0xc);             // -> wr_ufsc_else_135.
.GLOBAL b_110.;
b_110.:
      R12 = DM(-30, I1);
      R4 = DM(991, I3);
      R4 = R4 OR R12;
      DM(991, I3) = R4;
.GLOBAL wr_ufsc_else_135.;
wr_ufsc_else_135.:
      R3 = DM(0x26fc08);
      I12 = R3;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_else_6.;
wr_ufsc_else_6.:
      R15 = DM(0, I3);
      R6 = DM(1, I3);
      R15 = R15 OR R6;
      IF EQ JUMP (PC, -0x2f2);             // -> wr_ufsc_fi_7.
.GLOBAL b_5.;
b_5.:
      R15 = DM(991, I3);
      R15 = PASS R15;
      IF EQ JUMP (PC, 0x7f);             // -> wr_ufsc_else_9.
.GLOBAL b_6.;
b_6.:
      R14 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R14 = R11 + R14, R10 = DM(3, I1);
      I5 = R14;
      R11 = DM(0, I5);
      I2 = R11;
      R13 = 0x0;
      R7 = PASS R13;
      LCNTR = R10, DO wr_ufsc_loop_10_e3. UNTIL LCE;
.GLOBAL wr_ufsc_loop_10.;
wr_ufsc_loop_10.:
      R15 = DM(I2, M6);
      F11 = MAX(F7, F15), R14 = DM(I2, M6);
      F15 = F13 - F15;
      F11 = MAX(F11, F15);
      F11 = MAX(F11, F14);
      F15 = F13 - F14;
.GLOBAL wr_ufsc_loop_10_e3.;
wr_ufsc_loop_10_e3.:
      F7 = MAX(F11, F15);
.GLOBAL b_7.;
b_7.:
      R15 = DM(991, I3);
      R6 = LSHIFT R15 BY -30;
      R12 = 0x37800000;
      R14 = 0x3fffffff;
      R0 = R15 AND R14;
      COMP(F7, F12);
      IF GE JUMP (PC, 0x3e);             // -> wr_ufsc_else_11.
.GLOBAL b_8.;
b_8.:
      R11 = LSHIFT R9 BY 5;
      R2 = LSHIFT R9 BY 2;
      R11 = R11 + R2;
      R7 = LSHIFT R2 BY 1;
      R11 = R11 + R7;
      R10 = 0x2547c8;
      R10 = R10 + R11;
      I2 = R10;
      R10 = DM(0, I2);
      F12 = F12 + F10;
      R13 = 0x0;
      COMP(F12, F13);
      IF GT JUMP (PC, 0x1d);             // -> wr_ufsc_else_12.
.GLOBAL b_9.;
b_9.:
      R10 = DM(-31, I1);
      R0 = R10 + R0;
      R6 = PASS R6;
      IF NE R0 = PASS R10;
.GLOBAL wr_ufsc_fi_15.;
wr_ufsc_fi_15.:
      DM(991, I3) = R0;
      R14 = 0x800;
      COMP(R0, R14);
      IF LE JUMP (PC, -0x360);             // -> wr_ufsc_fi_7.
.GLOBAL b_11.;
b_11.:
      R7 = 0x0;
      DM(0, I3) = R7;
      DM(2, I3) = R7;
      JUMP (PC, -0x369);                   // -> wr_ufsc_fi_7.
.GLOBAL wr_ufsc_else_12.;
wr_ufsc_else_12.:
      R12 = 0x20;
      R0 = R12 + R0;
      JUMP (PC, -0x16);                   // -> wr_ufsc_fi_15.
.GLOBAL wr_ufsc_else_11.;
wr_ufsc_else_11.:
      R0 = DM(-31, I1);
      JUMP (PC, -0x1b);                   // -> wr_ufsc_fi_15.
.GLOBAL wr_ufsc_else_9.;
wr_ufsc_else_9.:
      R11 = DM(-31, I1);
      R0 = DM(0x25c4b0);
      R5 = LSHIFT R11 BY R9;
      R5 = R5 AND R0;
      IF EQ JUMP (PC, -0x380);             // -> wr_ufsc_fi_7.
.GLOBAL b_12.;
b_12.:
      R7 = DM(-31, I1);
      DM(991, I3) = R7;
      JUMP (PC, -0x388);                   // -> wr_ufsc_fi_7.
.GLOBAL wr_ufsc_else_50.;
wr_ufsc_else_50.:
      R12 = MAX(R9, R8);
      R9 = PASS R9;
      IF NE R12 = PASS R9;
      R9 = PASS R12;
      JUMP (PC, -0x161);                   // -> wr_ufsc_fi_51.
.GLOBAL wr_ufsc_else_29.;
wr_ufsc_else_29.:
      R15 = DM(1, I3);
      R1 = PASS R9;
      COMP(R15, R12);
      IF NE JUMP (PC, 0x14a);             // -> wr_ufsc_else_54.
.GLOBAL b_46.;
b_46.:
      R15 = DM(-0x6fff0800);
      R12 = LSHIFT R15 BY 1;
      R14 = LSHIFT R15 BY 2;
      R15 = 0x3414;
      R12 = R12 + R14;
      R13 = LSHIFT R12 BY -7;
      R12 = 0x5;
      R9 = MIN(R13, R12);
      R12 = LSHIFT R9 BY 2;
      R2 = -0x6dfff64c;
      R12 = R12 + R2;
      I2 = R12;
      R12 = DM(0, I2);
      R8 = R15 + R12, R0 = DM(12, I1);
      R11 = PASS R7;
      COMP(R9, R0);
      IF GE JUMP (PC, 0x7);             // -> wr_ufsc_else_55.
.GLOBAL b_47.;
b_47.:
      R9 = PASS R9;
      IF NE R11 = PASS R1;
.GLOBAL wr_ufsc_else_55.;
wr_ufsc_else_55.:
      R14 = DM(-0x6fff07fc);
      R12 = LSHIFT R14 BY 1;
      R0 = LSHIFT R14 BY 2;
      R15 = R12 + R0, R14 = DM(12, I1);
      R12 = LSHIFT R15 BY -7;
      R2 = 0x5;
      R9 = MIN(R12, R2);
      R13 = LSHIFT R9 BY 2;
      R15 = -0x6dfff61c;
      R15 = R15 + R13;
      I2 = R15;
      R2 = DM(0, I2);
      R8 = R8 + R2;
      COMP(R9, R14);
      IF GE JUMP (PC, 0x7);             // -> wr_ufsc_else_57.
.GLOBAL b_49.;
b_49.:
      R9 = PASS R9;
      IF NE R11 = PASS R1;
.GLOBAL wr_ufsc_else_57.;
wr_ufsc_else_57.:
      R14 = DM(-0x6fff07dc);
      R15 = LSHIFT R14 BY 1;
      R13 = LSHIFT R14 BY 3;
      R14 = DM(-0x6fff07e0);
      R12 = LSHIFT R14 BY 0;
      R14 = LSHIFT R14 BY 3;
      R13 = R13 + R15;
      R0 = LSHIFT R13 BY -7;
      R14 = R14 + R12;
      R12 = 0x9;
      R13 = MIN(R0, R12);
      R1 = 0x8;
      R2 = LSHIFT R14 BY -7;
      R9 = MIN(R2, R1);
      R13 = LSHIFT R13 BY 2;
      R12 = LSHIFT R9 BY 2;
      R1 = -0x6dfff5a4;
      R13 = R13 + R1;
      R1 = -0x6dfff5ec;
      I2 = R13;
      R12 = R12 + R1, R13 = DM(0, I2);
      I2 = R12;
      R13 = R8 + R13, R0 = DM(0, I2);
      R8 = R13 + R0;
      R11 = PASS R11;
      IF EQ JUMP (PC, 0xf);             // -> wr_ufsc_else_59.
.GLOBAL b_51.;
b_51.:
      R15 = LSHIFT R9 BY 2;
      R13 = -0x6dfff554;
      R13 = R13 + R15;
      I2 = R13;
      R14 = DM(0, I2);
      R8 = R8 + R14;
.GLOBAL wr_ufsc_else_59.;
wr_ufsc_else_59.:
      R2 = DM(-0x6fff07b8);
      R15 = 0x7d1c;
      R13 = 0x40;
      R9 = DM(-0x6fff0788);
      R12 = 0x7b45;
      R12 = R12 + R8;
      COMP(R2, R13);
      IF NE R8 = PASS R12;
      R12 = 0x1fe4;
      R15 = R15 + R8;
      COMP(R9, R7);
      IF NE R8 = PASS R15;
      R12 = R12 + R8;
      R2 = DM(-0x6fff07b4);
      R13 = 0x22f5;
      COMP(R2, R7);
      IF NE R8 = PASS R12;
      R12 = 0xce1;
      R13 = R13 + R8;
      R14 = DM(-0x6fff07bc);
      COMP(R14, R7);
      IF NE R8 = PASS R13;
      R12 = R12 + R8;
      R9 = 0xeb8;
      R14 = DM(-0x6fff07ac);
      COMP(R14, R7);
      IF NE R8 = PASS R12;
      R9 = R9 + R8;
      R12 = DM(-0x6fff07a4);
      COMP(R12, R7);
      IF NE R8 = PASS R9;
      R14 = DM(-0x6fff079c);
      R9 = 0x2740;
      R2 = DM(-0x6fff07a0);
      R9 = R9 + R8;
      COMP(R14, R7);
      IF NE R8 = PASS R9;
      R0 = DM(-0x6fff078c);
      R9 = 0x16b1;
      R9 = R9 + R8;
      COMP(R0, R7);
      IF NE R8 = PASS R9;
      R12 = 0x2606;
      R1 = 0x3b7d;
      R1 = R8 + R1;
      R0 = DM(-0x6fff07a8);
      COMP(R2, R7);
      IF NE R8 = PASS R1;
      R12 = R12 + R8;
      R9 = DM(-0x6fff07f0);
      COMP(R9, R7);
      IF NE R8 = PASS R12;
      R14 = 0x311;
      R12 = 0x585;
      R12 = R12 + R8;
      COMP(R0, R7);
      IF NE R8 = PASS R12;
      R15 = 0x6bf;
      R14 = R14 + R8;
      R2 = DM(-0x6fff07c0);
      COMP(R2, R7);
      IF NE R8 = PASS R14;
      R2 = DM(-0x6fff07f4);
      R0 = DM(-0x6fff07c8);
      R15 = R15 + R8;
      COMP(R2, R7);
      IF NE R8 = PASS R15;
      R9 = 0x81;
      R1 = 0x90;
      R12 = 0xc44;
      R12 = R12 + R8;
      COMP(R0, R7);
      IF NE R8 = PASS R12;
      COMP(R1, R9), DM(-2, I1) = R8;
      IF NE JUMP (PC, 0xf);             // -> wr_ufsc_else_74.
.GLOBAL b_66.;
b_66.:
      R2 = LSHIFT R8 BY -2;
      R8 = R8 + R2, R0 = DM(-2, I1);
      R9 = LSHIFT R0 BY -4;
      R8 = R8 + R9;
      DM(-2, I1) = R8;
.GLOBAL wr_ufsc_else_74.;
wr_ufsc_else_74.:
      DM(989, I3) = R7;
      JUMP (PC, -0x2ad);                   // -> wr_ufsc_fi_53.
.GLOBAL wr_ufsc_else_54.;
wr_ufsc_else_54.:
      R2 = DM(-0x6fff0800);
      R13 = LSHIFT R2 BY 1;
      R15 = LSHIFT R2 BY 2;
      R10 = 0x4970;
      R15 = R15 + R13;
      R0 = LSHIFT R15 BY -7;
      R15 = 0x5;
      R9 = MIN(R0, R15);
      R15 = LSHIFT R9 BY 2;
      R12 = -0x6dfff634;
      R15 = R15 + R12;
      I2 = R15;
      R12 = DM(0, I2);
      R8 = R10 + R12, R0 = DM(12, I1);
      R11 = PASS R7;
      COMP(R9, R0);
      IF GE JUMP (PC, 0x7);             // -> wr_ufsc_else_76.
.GLOBAL b_67.;
b_67.:
      R9 = PASS R9;
      IF NE R11 = PASS R1;
.GLOBAL wr_ufsc_else_76.;
wr_ufsc_else_76.:
      R14 = DM(-0x6fff07fc);
      R12 = LSHIFT R14 BY 2;
      R2 = LSHIFT R14 BY 1;
      R2 = R12 + R2, R12 = DM(12, I1);
      R14 = 0x5;
      R2 = LSHIFT R2 BY -7;
      R9 = MIN(R2, R14);
      R10 = LSHIFT R9 BY 2;
      R0 = -0x6dfff604;
      R10 = R10 + R0;
      I2 = R10;
      R0 = DM(0, I2);
      R8 = R8 + R0;
      COMP(R9, R12);
      IF GE JUMP (PC, 0x7);             // -> wr_ufsc_else_78.
.GLOBAL b_69.;
b_69.:
      R9 = PASS R9;
      IF NE R11 = PASS R1;
.GLOBAL wr_ufsc_else_78.;
wr_ufsc_else_78.:
      R10 = DM(-0x6fff07dc);
      R12 = LSHIFT R10 BY 1;
      R1 = LSHIFT R10 BY 3;
      R0 = DM(-0x6fff07e0);
      R12 = R12 + R1;
      R15 = LSHIFT R0 BY 0;
      R1 = LSHIFT R0 BY 3;
      R14 = LSHIFT R12 BY -7;
      R15 = R15 + R1;
      R10 = 0x9;
      R2 = MIN(R14, R10);
      R1 = LSHIFT R15 BY -7;
      R10 = LSHIFT R2 BY 2;
      R13 = 0x8;
      R9 = MIN(R1, R13);
      R14 = -0x6dfff57c;
      R10 = R10 + R14;
      R12 = LSHIFT R9 BY 2;
      I2 = R10;
      R1 = -0x6dfff5c8;
      R13 = R12 + R1, R15 = DM(0, I2);
      I2 = R13;
      R13 = R8 + R15, R10 = DM(0, I2);
      R8 = R13 + R10;
      R11 = PASS R11;
      IF EQ JUMP (PC, 0xf);             // -> wr_ufsc_else_80.
.GLOBAL b_71.;
b_71.:
      R15 = LSHIFT R9 BY 2;
      R9 = -0x6dfff530;
      R9 = R9 + R15;
      I2 = R9;
      R13 = DM(0, I2);
      R8 = R8 + R13;
.GLOBAL wr_ufsc_else_80.;
wr_ufsc_else_80.:
      R2 = 0x40;
      R14 = DM(-0x6fff07b8);
      R10 = DM(-0x6fff0788);
      R9 = 0x4cf4;
      R12 = 0x47e0;
      R9 = R9 + R8;
      COMP(R14, R2);
      IF NE R8 = PASS R9;
      R1 = DM(-0x6fff07b4);
      R14 = 0x157c;
      R12 = R12 + R8;
      COMP(R10, R7);
      IF NE R8 = PASS R12;
      R14 = R14 + R8;
      COMP(R1, R7);
      IF NE R8 = PASS R14;
      R15 = 0x17d4;
      R2 = DM(-0x6fff07bc);
      R0 = DM(-0x6fff07ac);
      R13 = 0x578;
      R15 = R15 + R8;
      COMP(R2, R7);
      IF NE R8 = PASS R15;
      R12 = 0x640;
      R10 = DM(-0x6fff07a4);
      R13 = R13 + R8;
      COMP(R0, R7);
      IF NE R8 = PASS R13;
      R12 = R12 + R8;
      R14 = 0xed8;
      R1 = DM(-0x6fff079c);
      COMP(R10, R7);
      IF NE R8 = PASS R12;
      R15 = 0x1068;
      R14 = R14 + R8;
      R10 = DM(-0x6fff078c);
      COMP(R1, R7);
      IF NE R8 = PASS R14;
      R1 = DM(-0x6fff07a0);
      R15 = R15 + R8;
      COMP(R10, R7);
      IF NE R8 = PASS R15;
      R0 = DM(-0x6fff07f0);
      R10 = 0x3714;
      R10 = R10 + R8;
      R14 = 0x1af4;
      COMP(R1, R7);
      IF NE R8 = PASS R10;
      R12 = DM(-0x6fff07a8);
      R14 = R14 + R8;
      COMP(R0, R7);
      IF NE R8 = PASS R14;
      R1 = DM(-0x6fff07c0);
      R10 = 0x44c;
      R14 = 0x1450;
      R10 = R10 + R8;
      COMP(R12, R7);
      IF NE R8 = PASS R10;
      R2 = DM(-0x6fff07f4);
      R12 = 0x898;
      R14 = R14 + R8;
      COMP(R1, R7);
      IF NE R8 = PASS R14;
      R12 = R12 + R8;
      COMP(R2, R7);
      IF NE R8 = PASS R12;
      R0 = 0x2a94;
      R0 = R8 + R0;
      R13 = DM(-0x6fff07c8);
      R14 = 0x81;
      COMP(R13, R7);
      IF NE R8 = PASS R0;
      R0 = 0x90;
      COMP(R0, R14), DM(-2, I1) = R8;
      IF NE JUMP (PC, 0xf);             // -> wr_ufsc_else_95.
.GLOBAL b_86.;
b_86.:
      R9 = LSHIFT R8 BY -2;
      R9 = R8 + R9, R15 = DM(-2, I1);
      R14 = LSHIFT R15 BY -4;
      R9 = R9 + R14;
      DM(-2, I1) = R9;
.GLOBAL wr_ufsc_else_95.;
wr_ufsc_else_95.:
      R12 = DM(990, I3);
      R10 = DM(989, I3);
      R2 = LSHIFT R12 BY -4;
      R9 = R12 + R2, R8 = DM(-2, I1);
      DM(989, I3) = R8;
      COMP(R8, R10);
      IF EQ JUMP (PC, 0xa);             // -> wr_ufsc_else_96.
.GLOBAL b_87.;
b_87.:
      R9 = MAX(R9, R8);
.GLOBAL wr_ufsc_fi_97.;
wr_ufsc_fi_97.:
      DM(-2, I1) = R9;
      JUMP (PC, -0x408);                   // -> wr_ufsc_fi_53.
.GLOBAL wr_ufsc_else_96.;
wr_ufsc_else_96.:
      R0 = MAX(R9, R8);
      R9 = PASS R9;
      IF NE R0 = PASS R9;
      R9 = PASS R0;
      JUMP (PC, -0xc);                   // -> wr_ufsc_fi_97.
.GLOBAL wr_ufsc_else_100.;
wr_ufsc_else_100.:
      R10 = DM(3, I1);
      R5 = PASS R7;
      LCNTR = R10, DO wr_ufsc_loop_103_e4. UNTIL LCE;
.GLOBAL wr_ufsc_loop_103.;
wr_ufsc_loop_103.:
      DM(I0, M6) = R5;
.GLOBAL wr_ufsc_loop_103_e4.;
wr_ufsc_loop_103_e4.:
      DM(I0, M6) = R5;
      JUMP (PC, -0x3d5);                   // -> wr_ufsc_fi_102.
.GLOBAL wr_ufsc_else_104.;
wr_ufsc_else_104.:
      R4 = 0x2;
      COMP(R8, R4);
      IF LT JUMP (PC, -0x3be);             // -> wr_ufsc_fi_108.
.GLOBAL b_94.;
b_94.:
      R12 = 0x0;
      DM(1, I3) = R12;
      DM(0, I3) = R12;
      JUMP (PC, -0x3c7);                   // -> wr_ufsc_fi_108.
.GLOBAL wr_ufsc_else_99.;
wr_ufsc_else_99.:
      R13 = -0x4549f5f3;
      DM(18, I1) = R13;
      R15 = -0x46b04938;
      DM(14, I1) = R15;
      R12 = -0x4b7359ad;
      DM(16, I1) = R12;
      R12 = 0x3d2aaaa5;
      DM(19, I1) = R12;
      R13 = 0x3c08875f;
      DM(15, I1) = R13;
      R13 = 0x37cfc40e;
      DM(17, I1) = R13;
      R15 = 0x362ed318;
      DM(13, I1) = R15;
      R2 = -0x1f;
      DM(10, I1) = R2;
      R13 = 0x46a8c000;
      DM(11, I1) = R13;
      R13 = 0x358637bd;
      DM(9, I1) = R13;
      R15 = 0x14;
      DM(8, I1) = R15;
      R2 = 0x3f000000;
      DM(7, I1) = R2;
      R0 = 0x40c00000;
      DM(5, I1) = R0;
      R2 = 0x37aec33e;
      DM(2, I1) = R2;
      R2 = -0x4803deeb;
      DM(-3, I1) = R2;
      R12 = 0x28;
      DM(-7, I1) = R12;
      R1 = -0x6dfffb54;
      DM(-10, I1) = R1;
      R0 = 0x43a00000;
      DM(-11, I1) = R0;
      R2 = 0x43800000;
      DM(-12, I1) = R2;
      R12 = 0x140;
      DM(-14, I1) = R12;
      R1 = 0x2edbe6ff;
      DM(-15, I1) = R1;
      R12 = DM(2, I3);
      R15 = DM(0, I3);
      R14 = 0x7fffffff;
      R15 = R12 AND R15, DM(-17, I1) = R14;
      R15 = -0x3d380000;
      DM(-23, I1) = R15;
      R1 = 0x3f31725e;
      DM(-18, I1) = R1;
      R0 = 0x3e75ed97;
      DM(-19, I1) = R0;
      R1 = 0x3d648f08;
      DM(-20, I1) = R1;
      R1 = 0x3c13ba9b;
      DM(-21, I1) = R1;
      R12 = 0x3af4bcb9;
      DM(-22, I1) = R12;
      R1 = 0x42c80000;
      DM(-24, I1) = R1;
      R1 = 0x7ef311c7;
      DM(-26, I1) = R1;
      IF EQ JUMP (PC, 0x5e);             // -> wr_ufsc_else_109.
.GLOBAL b_95.;
b_95.:
      I12 = 0x82dfb0;                        // return address - 1: wr_ufsc_rret_110. - 1
      JUMP (PC, 0x3ca);                   // -> wr_ufsc_rt_run.
.GLOBAL wr_ufsc_rret_110.;
wr_ufsc_rret_110.:
      R9 = 0x0;
      DM(2, I3) = R9;
      DM(0, I3) = R9;
      R15 = DM(0x26fc04);
      R13 = LSHIFT R15 BY 2;
      R11 = 0x254a60;
      R13 = R11 + R13, R0 = DM(-32, I1);
      I4 = R13;
      R13 = DM(0, I4);
      I0 = R13;
      I2 = -0x6efffc14;
      I3 = -0x6efffd14;
      R10 = DM(3, I1);
      LCNTR = R10, DO wr_ufsc_loop_111_e5. UNTIL LCE;
.GLOBAL wr_ufsc_loop_111.;
wr_ufsc_loop_111.:
      R12 = DM(I2, M6);
      F4 = F0 - F12, R1 = DM(I3, M6);
      F1 = F1 * F4;
      DM(I0, M6) = R1;
      R13 = DM(I2, M6);
      F1 = F0 - F13, R4 = DM(I3, M6);
      F4 = F4 * F1;
.GLOBAL wr_ufsc_loop_111_e5.;
wr_ufsc_loop_111_e5.:
      DM(I0, M6) = R4;
.GLOBAL b_96.;
b_96.:
      R5 = DM(23, I1);
      I3 = R5;
.GLOBAL wr_ufsc_fi_112.;
wr_ufsc_fi_112.:
      R8 = EMUCLK;
      R15 = DM(0x2de00c);
      R12 = DM(989, I3);
      R2 = R8 - R15;
      R1 = 0x0;
      R12 = PASS R12;
      IF EQ R2 = PASS R1;
      DM(990, I3) = R2;
      JUMP (PC, -0x4bc);                   // -> wr_ufsc_fi_108.
.GLOBAL wr_ufsc_else_109.;
wr_ufsc_else_109.:
      R12 = DM(-31, I1);
      R15 = DM(1, I3);
      COMP(R15, R12);
      IF NE JUMP (PC, 0x267);             // -> wr_ufsc_else_113.
.GLOBAL b_97.;
b_97.:
      R12 = DM(0x26fc04);
      R1 = DM(-31, I1);
      R8 = R12 + R1, R12 = DM(4, I3);
      R15 = LSHIFT R8 BY 16;
      R13 = 0x2545f491;
      R15 = R13 + R15, R14 = DM(3, I3);
      R15 = R15 + R8, R13 = DM(-32, I1);
      R15 = PASS R15, DM(1, I3) = R7;
      IF NE R1 = PASS R15;
      R15 = LSHIFT R1 BY 13;
      R0 = R1 AND R15, DM(8, I3) = R1;
      R15 = R1 OR R15, DM(29, I3) = R8;
      R15 = R15 - R0;
      R1 = LSHIFT R15 BY -17;
      R0 = R15 AND R1;
      R1 = R1 OR R15;
      R1 = R1 - R0;
      R15 = LSHIFT R1 BY 5;
      R0 = R1 AND R15;
      R15 = R15 OR R1;
      R15 = R15 - R0;
      R1 = LSHIFT R15 BY 13;
      R0 = R15 AND R1, DM(8, I3) = R15;
      R15 = R15 OR R1;
      R15 = R15 - R0;
      R2 = 0xff;
      R0 = LSHIFT R12 BY -23;
      R0 = R0 AND R2;
      COMP(R0, R2);
      IF EQ R12 = PASS R13;
      F0 = MAX(F12, F7);
      F0 = MIN(F0, F13);
      R1 = LSHIFT R14 BY -23;
      R1 = R1 AND R2, DM(6, I3) = R0;
      R0 = LSHIFT R15 BY -17;
      COMP(R1, R2);
      IF EQ R14 = PASS R7;
      R12 = DM(-0x6fff0784);
      R13 = R15 AND R0, DM(5, I3) = R14;
      R15 = R15 OR R0;
      F2 = FLOAT R12 BY R7;
      R15 = R15 - R13;
      R1 = 0x3c010204;
      F1 = F1 * F2;
      R2 = LSHIFT R15 BY 5;
      R14 = 0x404ccccd;
      R12 = R15 AND R2;
      F14 = F14 * F1;
      R15 = R15 OR R2;
      DM(379, I1) = R14;
      R15 = R15 - R12;
      R14 = LSHIFT R15 BY 13;
      R12 = R15 AND R14, DM(8, I3) = R15;
      R15 = R15 OR R14;
      R15 = R15 - R12;
      R2 = LSHIFT R15 BY -17;
      R1 = R15 AND R2;
      R15 = R15 OR R2;
      R15 = R15 - R1;
      R1 = LSHIFT R15 BY 5;
      R12 = R15 AND R1;
      R1 = R1 OR R15;
      R1 = R1 - R12;
      DM(972, I3) = R7;
      DM(8, I3) = R1;
      I12 = 0x82e09f;                        // return address - 1: wr_ufsc_rret_117. - 1
      JUMP (PC, 0x1e94);                   // -> wr_ufsc_rt_bctl.
.GLOBAL wr_ufsc_rret_117.;
wr_ufsc_rret_117.:
      I12 = 0x82e0a5;                        // return address - 1: wr_ufsc_rret_118. - 1
      JUMP (PC, 0x204f);                   // -> wr_ufsc_rt_f0.
.GLOBAL wr_ufsc_rret_118.;
wr_ufsc_rret_118.:
      R0 = DM(-0x6fff07e0);
      R9 = LSHIFT R0 BY 0;
      R2 = LSHIFT R0 BY 3;
      R13 = DM(-0x6fff07dc);
      R5 = R9 + R2, R8 = DM(23, I1);
      R1 = LSHIFT R5 BY -7;
      R5 = 0x8;
      R12 = LSHIFT R13 BY 3;
      R15 = LSHIFT R13 BY 1;
      R5 = MIN(R1, R5);
      R7 = R15 + R12, DM(23, I3) = R5;
      R12 = 0x9;
      R5 = LSHIFT R7 BY -7;
      R14 = DM(50, I1);
      R7 = DM(-0x6fff077c);
      R1 = MIN(R5, R12), R12 = DM(23, I3);
      R10 = DM(388, I1);
      R13 = DM(-0x6fff074c);
      DM(40, I1) = R10;
      R10 = 0x15c;
      R9 = R10 + R8, DM(-13, I1) = R12;
      DM(24, I3) = R1;
      DM(41, I1) = R13;
      DM(37, I1) = R9;
      DM(31, I1) = R14;
      DM(33, I1) = R7;
      I4 = R9;
      I12 = 0x82e0f0;                        // return address - 1: wr_ufsc_rret_119. - 1
      JUMP (PC, 0x2043);                   // -> wr_ufsc_rt_body_init.
.GLOBAL wr_ufsc_rret_119.;
wr_ufsc_rret_119.:
      R0 = DM(24, I3);
      R12 = DM(-32, I1);
      R8 = 0x9;
      COMP(R0, R8), DM(22, I3) = R12;
      IF EQ JUMP (PC, 0x43);             // -> wr_ufsc_else_120.
.GLOBAL b_101.;
b_101.:
      R10 = 0x0;
      R7 = 0x8;
      R10 = MAX(R0, R10), R9 = DM(23, I1);
      R8 = MIN(R10, R7), R15 = DM(24, I3);
      R1 = LSHIFT R8 BY 2;
      R12 = R8 + R1, DM(-13, I1) = R15;
      R10 = -0x6dfffd80;
      R13 = 0x4;
      R7 = R13 + R12;
      R7 = LSHIFT R7 BY 2;
      R1 = R10 + R7;
      I0 = R1;
      R1 = DM(0, I0);
      DM(22, I3) = R1;
      R14 = 0x54c;
      R12 = R14 + R9, R5 = DM(22, I3);
      R1 = DM(50, I1);
      F0 = F1 * F5;
      R1 = DM(-0x6fff077c);
      R7 = 0x3f3ae148;
      F14 = F1 * F7, DM(31, I1) = R0;
      DM(37, I1) = R12;
      DM(33, I1) = R14;
      I4 = R12;
      I12 = 0x82e13c;                        // return address - 1: wr_ufsc_else_120. - 1
      JUMP (PC, 0x1ff7);                   // -> wr_ufsc_rt_body_init.
.GLOBAL wr_ufsc_else_120.;
wr_ufsc_else_120.:
      R12 = DM(-0x6fff0800);
      R14 = LSHIFT R12 BY 1;
      R15 = LSHIFT R12 BY 2;
      R14 = R14 + R15, R1 = DM(29, I3);
      R15 = 0x5;
      R12 = LSHIFT R14 BY -7;
      R2 = MIN(R12, R15), R12 = DM(-31, I1);
      DM(-13, I1) = R2;
      R1 = LSHIFT R1 BY 2;
      R8 = R12 + R1, R12 = DM(23, I1);
      DM(381, I1) = R8;
      R15 = 0x93c;
      R15 = R15 + R12;
      DM(37, I1) = R15;
      I0 = R15;
      I12 = 0x82e168;                        // return address - 1: wr_ufsc_rret_122. - 1
      JUMP (PC, 0x250c);                   // -> wr_ufsc_rt_exc_init.
.GLOBAL wr_ufsc_rret_122.;
wr_ufsc_rret_122.:
      R13 = DM(-0x6fff07fc);
      R14 = LSHIFT R13 BY 1;
      R13 = LSHIFT R13 BY 2;
      R13 = R14 + R13, R2 = DM(29, I3);
      R15 = LSHIFT R13 BY -7;
      R13 = LSHIFT R2 BY 2;
      R14 = 0x5;
      R12 = 0x2;
      R15 = MIN(R15, R14), R14 = DM(23, I1);
      R8 = R12 + R13, DM(-13, I1) = R15;
      R2 = 0xb04;
      R14 = R14 + R2;
      DM(381, I1) = R8;
      DM(37, I1) = R14;
      I0 = R14;
      I12 = 0x82e194;                        // return address - 1: wr_ufsc_rret_123. - 1
      JUMP (PC, 0x24e0);                   // -> wr_ufsc_rt_exc_init.
.GLOBAL wr_ufsc_rret_123.;
wr_ufsc_rret_123.:
      R12 = 0x0;
      R0 = DM(-0x6fff079c);
      R0 = PASS R0, DM(25, I3) = R12;
      IF LE JUMP (PC, 0x93);             // -> wr_ufsc_else_124.
.GLOBAL b_102.;
b_102.:
      R1 = DM(-0x6fff0798);
      R14 = DM(-0x6fff079c);
      R1 = LSHIFT R1 BY 2;
      R15 = DM(12, I1);
      R13 = 0x0;
      R12 = LSHIFT R1 BY -7;
      F1 = FLOAT R14 BY R13, R14 = DM(6, I3);
      R15 = MIN(R12, R15), R0 = DM(7, I1);
      DM(819, I3) = R15;
      R15 = 0x3c010204;
      F1 = F1 * F15, R12 = DM(-32, I1);
      F1 = F1 * F14, R15 = DM(-31, I1);
      F1 = F1 * F0, DM(25, I3) = R15;
      R14 = DM(385, I1);
      R0 = DM(819, I3);
      F12 = F12 - F14, R14 = DM(-32, I1);
      DM(822, I3) = R1;
      DM(823, I3) = R13;
      DM(829, I3) = R14;
      DM(831, I3) = R13;
      DM(832, I3) = R14;
      DM(826, I3) = R13;
      DM(830, I3) = R13;
      DM(827, I3) = R13;
      DM(825, I3) = R13;
      DM(828, I3) = R13;
      R0 = PASS R0, DM(-25, I1) = R12;
      DM(820, I3) = R13;
      DM(824, I3) = R13;
      IF NE JUMP (PC, 0xb4);             // -> wr_ufsc_else_364_i0.
.GLOBAL b_242_i0.;
b_242_i0.:
      R12 = DM(-25, I1);
      R13 = 0x3a1d4952;
      F13 = F13 * F12;
      R12 = 0x391d4952;
      F13 = F13 + F12;
      R14 = 0x473b8000;
      F13 = F13 * F14, R12 = DM(12, I1);
      R13 = TRUNC F13;
      R13 = MAX(R13, R12), R12 = DM(-31, I1);
      DM(823, I3) = R13;
      R1 = R12 + R13;
      DM(821, I3) = R1;
      R15 = 0x0;
      F0 = FLOAT R13 BY R15;
      I12 = 0x82e21e;                        // return address - 1: wr_ufsc_ret_365_i0. - 1
      JUMP (PC, 0x45f8);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_365_i0.;
wr_ufsc_ret_365_i0.:
      R10 = DM(823, I3);
      R12 = 0x0;
      F1 = FLOAT R10 BY R12;
      R5 = 0x3eb33333;
      F5 = F5 * F1;
      DM(825, I3) = R5;
      DM(824, I3) = R0;
.GLOBAL wr_ufsc_else_124.;
wr_ufsc_else_124.:
      R1 = DM(-32, I1);
      R5 = 0x0;
      DM(9, I3) = R1;
      DM(10, I3) = R1;
      DM(11, I3) = R1;
      DM(12, I3) = R1;
      DM(13, I3) = R5;
      DM(14, I3) = R5;
      R13 = DM(23, I1);
      DM(15, I3) = R5;
      R0 = 0x88;
      DM(16, I3) = R5;
      R13 = R13 + R0, DM(17, I3) = R5;
      DM(18, I3) = R5;
      DM(20, I3) = R5;
      DM(21, I3) = R5;
      DM(19, I3) = R5;
      DM(26, I3) = R5;
      DM(27, I3) = R5;
      DM(28, I3) = R5;
      DM(2, I3) = R5;
      DM(7, I3) = R5;
      I2 = R13;
      R10 = 0x35;
.GLOBAL wr_ufsc_loop_126.;
wr_ufsc_loop_126.:
      R10 = R10 - 1;
      DM(I2, M6) = R5;
      IF NE JUMP (PC, -0x2);             // -> wr_ufsc_loop_126.
.GLOBAL b_103.;
b_103.:
      R0 = DM(-32, I1);
      DM(33, I3) = R0;
      R14 = DM(-31, I1);
      DM(0, I3) = R14;
      DM(32, I3) = R5;
      DM(31, I3) = R5;
.GLOBAL wr_ufsc_else_113.;
wr_ufsc_else_113.:
      R12 = DM(0, I3);
      R12 = PASS R12;
      IF EQ JUMP (PC, 0xc6);             // -> wr_ufsc_else_127.
.GLOBAL b_104.;
b_104.:
      I12 = 0x82e27d;                        // return address - 1: wr_ufsc_rret_128. - 1
      JUMP (PC, 0xfd);                   // -> wr_ufsc_rt_run.
.GLOBAL wr_ufsc_rret_128.;
wr_ufsc_rret_128.:
      R15 = DM(0x26fc04);
      R14 = LSHIFT R15 BY 2;
      R11 = 0x254a60;
      R14 = R11 + R14, R10 = DM(3, I1);
      I3 = R14;
      R6 = DM(0, I3);
      I0 = R6;
      I2 = -0x6efffd14;
      LCNTR = R10, DO wr_ufsc_loop_129_e6. UNTIL LCE;
.GLOBAL wr_ufsc_loop_129.;
wr_ufsc_loop_129.:
      R15 = DM(I2, M6);
      DM(I0, M6) = R15;
      R3 = DM(I2, M6);
.GLOBAL wr_ufsc_loop_129_e6.;
wr_ufsc_loop_129_e6.:
      DM(I0, M6) = R3;
.GLOBAL b_105.;
b_105.:
      R5 = DM(23, I1);
      I3 = R5;
      JUMP (PC, -0x2b6);                   // -> wr_ufsc_fi_112.
.GLOBAL wr_ufsc_else_364_i0.;
wr_ufsc_else_364_i0.:
      R12 = DM(-31, I1);
      COMP(R0, R12);
      IF NE JUMP (PC, 0x39);             // -> wr_ufsc_else_367_i0.
.GLOBAL b_243_i0.;
b_243_i0.:
      R15 = 0xc0;
      R12 = 0x453b8000;
      R13 = DM(385, I1);
      R14 = 0x451c4000;
      DM(821, I3) = R15;
      F13 = F12 * F13, R15 = DM(2, I1);
      R0 = 0x3a51b717;
      F13 = F14 + F13, R14 = DM(-25, I1);
      F13 = F13 * F15;
      R1 = 0x39d1b717;
      F14 = F14 * F0;
      DM(826, I3) = R13;
      F0 = F1 + F14;
      I12 = 0x82e2d5;                        // return address - 1: wr_ufsc_ret_368_i0. - 1
      JUMP (PC, 0x4541);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_368_i0.;
wr_ufsc_ret_368_i0.:
      R1 = DM(-3, I1);
      F0 = F0 * F1;
      I12 = 0x82e2de;                        // return address - 1: wr_ufsc_ret_369_i0. - 1
      JUMP (PC, 0x44bb);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_369_i0.;
wr_ufsc_ret_369_i0.:
      DM(827, I3) = R0;
      JUMP (PC, -0xb2);                   // -> wr_ufsc_else_124.
.GLOBAL wr_ufsc_else_367_i0.;
wr_ufsc_else_367_i0.:
      R14 = 0x2;
      COMP(R0, R14);
      IF NE JUMP (PC, 0x28);             // -> wr_ufsc_else_371_i0.
.GLOBAL b_244_i0.;
b_244_i0.:
      R15 = DM(-25, I1);
      R14 = 0x3b449ba6;
      F15 = F15 * F14;
      R12 = 0x240;
      DM(821, I3) = R12;
      R1 = 0x3a51b717;
      F0 = F1 + F15;
      I12 = 0x82e300;                        // return address - 1: wr_ufsc_ret_372_i0. - 1
      JUMP (PC, 0x4516);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_372_i0.;
wr_ufsc_ret_372_i0.:
      R15 = DM(-3, I1);
      F0 = F0 * F15;
      I12 = 0x82e309;                        // return address - 1: wr_ufsc_ret_373_i0. - 1
      JUMP (PC, 0x4490);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_373_i0.;
wr_ufsc_ret_373_i0.:
      DM(827, I3) = R0;
      JUMP (PC, -0xdd);                   // -> wr_ufsc_else_124.
.GLOBAL wr_ufsc_else_371_i0.;
wr_ufsc_else_371_i0.:
      R15 = DM(-25, I1);
      R12 = 0x3c23d70a;
      F12 = F12 * F15;
      R13 = 0xb40;
      DM(821, I3) = R13;
      R1 = 0x3c449ba6;
      F0 = F1 + F12;
      I12 = 0x82e325;                        // return address - 1: wr_ufsc_ret_375_i0. - 1
      JUMP (PC, 0x44f1);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_375_i0.;
wr_ufsc_ret_375_i0.:
      R12 = DM(-3, I1);
      F0 = F0 * F12;
      I12 = 0x82e32e;                        // return address - 1: wr_ufsc_ret_376_i0. - 1
      JUMP (PC, 0x446b);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_376_i0.;
wr_ufsc_ret_376_i0.:
      DM(827, I3) = R0;
      R14 = 0x3f7f558e;
      DM(828, I3) = R14;
      JUMP (PC, -0x108);                   // -> wr_ufsc_else_124.
.GLOBAL wr_ufsc_else_127.;
wr_ufsc_else_127.:
      R15 = DM(0x26fc04);
      R11 = 0x254a60;
      R8 = LSHIFT R15 BY 2;
      R8 = R11 + R8, R10 = DM(3, I1);
      I2 = R8;
      R12 = DM(0, I2);
      I0 = R12;
      R5 = 0x0;
      LCNTR = R10, DO wr_ufsc_loop_131_e7. UNTIL LCE;
.GLOBAL wr_ufsc_loop_131.;
wr_ufsc_loop_131.:
      DM(I0, M6) = R5;
.GLOBAL wr_ufsc_loop_131_e7.;
wr_ufsc_loop_131_e7.:
      DM(I0, M6) = R5;
      JUMP (PC, -0x368);                   // -> wr_ufsc_fi_112.
.GLOBAL wr_ufsc_else_24.;
wr_ufsc_else_24.:
      R14 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R1 = R11 + R14, R10 = DM(3, I1);
      I2 = R1;
      R6 = DM(0, I2);
      I0 = R6;
      R5 = 0x0;
      LCNTR = R10, DO wr_ufsc_loop_134_e8. UNTIL LCE;
.GLOBAL wr_ufsc_loop_134.;
wr_ufsc_loop_134.:
      DM(I0, M6) = R5;
.GLOBAL wr_ufsc_loop_134_e8.;
wr_ufsc_loop_134_e8.:
      DM(I0, M6) = R5;
      JUMP (PC, -0x829);                   // -> wr_ufsc_fi_133.
.GLOBAL wr_ufsc_rt_run.;
wr_ufsc_rt_run.:
      R14 = I12;
      DM(371, I1) = R14;
      R15 = 0x0;
      DM(972, I3) = R15;
      I12 = 0x82e387;                        // return address - 1: wr_ufsc_rret_139. - 1
      JUMP (PC, 0x1bac);                   // -> wr_ufsc_rt_bctl.
.GLOBAL wr_ufsc_rret_139.;
wr_ufsc_rret_139.:
      I12 = 0x82e38d;                        // return address - 1: wr_ufsc_rret_140. - 1
      JUMP (PC, 0x1d67);                   // -> wr_ufsc_rt_f0.
.GLOBAL wr_ufsc_rret_140.;
wr_ufsc_rret_140.:
      R9 = -0x5;
      I0 = -0x6efffc14;
      R10 = DM(3, I1);
      R8 = 0x0;
      R0 = DM(-31, I1);
      LCNTR = R10, DO wr_ufsc_loop_141_e9. UNTIL LCE;
.GLOBAL wr_ufsc_loop_141.;
wr_ufsc_loop_141.:
      R8 = R8 + R0;
      F12 = FLOAT R8 BY R9;
      R8 = R8 + R0, DM(I0, M6) = R12;
      F12 = FLOAT R8 BY R9;
.GLOBAL wr_ufsc_loop_141_e9.;
wr_ufsc_loop_141_e9.:
      DM(I0, M6) = R12;
.GLOBAL b_111.;
b_111.:
      I0 = -0x6efffd94;
      R5 = 0x0;
      LCNTR = R10, DO wr_ufsc_loop_142_e10. UNTIL LCE;
.GLOBAL wr_ufsc_loop_142.;
wr_ufsc_loop_142.:
      DM(I0, M6) = R5;
.GLOBAL wr_ufsc_loop_142_e10.;
wr_ufsc_loop_142_e10.:
      DM(I0, M6) = R5;
.GLOBAL wr_ufsc_loop_142_z.;
wr_ufsc_loop_142_z.:
      DM(53, I1) = R5;
      R13 = DM(23, I1);
      R12 = 0x93c;
      R12 = R12 + R13;
      DM(37, I1) = R12;
      I0 = R12;
      R0 = DM(2, I0);
      R10 = PASS R5;
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x109e);             // -> wr_ufsc_else_143.
.GLOBAL b_113.;
b_113.:
      DM(32, I0) = R5;
.GLOBAL wr_ufsc_fi_144.;
wr_ufsc_fi_144.:
      R14 = DM(23, I1);
      R13 = 0xb04;
      R14 = R14 + R13;
      I0 = R14;
      DM(37, I1) = R14;
      R14 = DM(2, I0);
      R14 = PASS R14;
      IF EQ JUMP (PC, 0x10d2);             // -> wr_ufsc_else_148.
.GLOBAL b_115.;
b_115.:
      R1 = 0x0;
      DM(32, I0) = R1;
.GLOBAL wr_ufsc_fi_149.;
wr_ufsc_fi_149.:
      R1 = DM(593, I3);
      R14 = DM(707, I3);
      R0 = DM(-0x6fff0734);
      R1 = R1 AND R14, R15 = DM(9, I3);
      R14 = 0x3f58b307;
      DM(-0x6fff0710) = R1;
      F1 = F0 * F15, R12 = DM(-17, I1);
      F15 = F15 * F14, R13 = DM(-15, I1);
      DM(-0x6fff0748) = R1;
      R14 = 0x0;
      R12 = R15 AND R12, DM(9, I3) = R15;
      COMP(F12, F13);
      IF LT R15 = PASS R14;
      R1 = DM(-0x6fff0738);
      R13 = DM(94, I3);
      R12 = 0x3daaaaab;
      F13 = F1 * F13, DM(9, I3) = R15;
      R1 = DM(-0x6fff0748);
      F1 = F1 + F13;
      F0 = F1 * F12;
      I12 = 0x82e41b;                        // return address - 1: wr_ufsc_ret_154. - 1
      JUMP (PC, 0x437e);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_154.;
wr_ufsc_ret_154.:
      R1 = 0x40800000;
      R13 = -0x4583deeb;
      DM(-0x6fff070c) = R0;
      R14 = DM(-24, I1);
      R15 = DM(388, I1);
      F15 = F15 * F1;
      F12 = MIN(F15, F14), R1 = DM(10, I3);
      F0 = F13 * F12, DM(-25, I1) = R1;
      I12 = 0x82e436;                        // return address - 1: wr_ufsc_ret_155. - 1
      JUMP (PC, 0x4363);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_155.;
wr_ufsc_ret_155.:
      R15 = DM(10, I3);
      F14 = F15 * F0, R1 = DM(-17, I1);
      R1 = R14 AND R1, R13 = DM(-32, I1);
      F0 = F13 - F15, R13 = DM(-15, I1);
      R15 = DM(-0x6fff0730);
      F15 = F15 * F0, DM(10, I3) = R14;
      R0 = DM(-0x6fff0714);
      DM(380, I1) = R15;
      R12 = 0x0;
      COMP(F1, F13);
      IF LT R14 = PASS R12;
      F0 = F0 + F12, R1 = DM(12, I1);
      R13 = DM(389, I1);
      COMP(R13, R1), DM(10, I3) = R14;
      DM(6, I1) = R0;
      IF NE JUMP (PC, 0xc);             // -> wr_ufsc_else_157.
.GLOBAL b_117.;
b_117.:
      R13 = DM(-0x6fff0714);
      R15 = DM(387, I1);
      F15 = F15 + F13;
      DM(6, I1) = R15;
.GLOBAL wr_ufsc_else_157.;
wr_ufsc_else_157.:
      R13 = DM(24, I3);
      R14 = 0x9;
      COMP(R13, R14);
      IF EQ JUMP (PC, 0x81);             // -> wr_ufsc_else_158.
.GLOBAL b_118.;
b_118.:
      R15 = DM(6, I1);
      R1 = PASS R12;
      COMP(F15, F1);
      IF LE JUMP (PC, 0x7a);             // -> wr_ufsc_else_158.
.GLOBAL b_119.;
b_119.:
      R9 = DM(-32, I1);
      R7 = DM(-31, I1);
      I2 = -0x6efffd94;
      R10 = 0x20;
      DM(4, I1) = R10;
      R4 = PASS R1;
.GLOBAL wr_ufsc_loop_160.;
wr_ufsc_loop_160.:
      R13 = DM(23, I1);
      R1 = LSHIFT R4 BY 2;
      R13 = R13 + R1, R1 = DM(-30, I1);
      I0 = R13;
      R15 = DM(55, I0);
      F15 = F15 * F1;
      R12 = -0x3f60f5c3;
      F0 = MAX(F15, F12);
      R12 = 0x409f0a3d;
      F0 = MIN(F0, F12);
      F14 = F0 * F0;
      R15 = 0x395943e2;
      F15 = F15 * F14;
      R13 = 0x36f84d94;
      F13 = F13 * F14;
      R12 = 0x3cbef4a9;
      F15 = F15 + F12;
      R12 = 0x3b375147;
      F13 = F13 + F12;
      F15 = F15 * F14;
      F13 = F13 * F14;
      R12 = 0x3eec4ec5;
      F12 = F12 + F15;
      R15 = 0x3e034835;
      F13 = F13 + F15;
      F12 = F12 * F14;
      F13 = F13 * F14;
      F12 = F12 + F9, R14 = DM(-26, I1);
      F13 = F13 + F9;
      F0 = F0 * F13;
      R14 = R14 - R12, DM(-13, I1) = R0;
      F13 = F12 * F14, R0 = DM(-13, I1);
      F15 = F1 - F13, R13 = DM(6, I1);
      F14 = F14 * F15;
      F15 = F12 * F14;
      F15 = F1 - F15;
      F15 = F15 * F14;
      F12 = F12 * F15, R14 = DM(0, I2);
      F1 = F1 - F12;
      F15 = F15 * F1;
      F15 = F15 * F0;
      F15 = F15 * F13;
      R0 = 0x3da3d70a;
      F15 = F15 * F0;
      R1 = DM(55, I0);
      F14 = F14 + F15;
      R15 = 0x0;
      COMP(F1, F15), DM(0, I2) = R14;
      IF EQ JUMP (PC, 0x5);             // -> wr_ufsc_else_162.
.GLOBAL b_120.;
b_120.:
      DM(53, I1) = R7;
.GLOBAL wr_ufsc_else_162.;
wr_ufsc_else_162.:
      R0 = DM(I2, M6);
      R12 = PASS R4;
      R4 = R12 + R7;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x66);             // -> wr_ufsc_loop_160.
.GLOBAL wr_ufsc_else_162_x1123.;
wr_ufsc_else_162_x1123.:
      DM(-6, I1) = R4;
.GLOBAL wr_ufsc_else_158.;
wr_ufsc_else_158.:
      R13 = DM(19, I3);
      R13 = PASS R13;
      R1 = 0x0;
      DM(55, I1) = R1;
      IF EQ JUMP (PC, 0x1c);             // -> wr_ufsc_else_163.
.GLOBAL b_121.;
b_121.:
      R13 = DM(20, I3);
      R14 = DM(-0x6fff0780);
      COMP(F14, F13);
      IF EQ JUMP (PC, 0x7);             // -> wr_ufsc_else_164.
.GLOBAL b_122.;
b_122.:
      R15 = DM(-31, I1);
      DM(55, I1) = R15;
.GLOBAL wr_ufsc_else_164.;
wr_ufsc_else_164.:
      R15 = DM(51, I1);
      R12 = DM(21, I3);
      COMP(F15, F12);
      IF EQ JUMP (PC, 0x7);             // -> wr_ufsc_else_163.
.GLOBAL b_123.;
b_123.:
      R13 = DM(-31, I1);
      DM(55, I1) = R13;
.GLOBAL wr_ufsc_else_163.;
wr_ufsc_else_163.:
      R1 = DM(51, I1);
      R14 = DM(-31, I1);
      R13 = 0x0;
      DM(19, I3) = R14;
      DM(-0x6fff0768) = R13;
      R14 = DM(7, I3);
      R14 = PASS R14, DM(21, I3) = R1;
      R1 = DM(-0x6fff0780);
      DM(20, I3) = R1;
      IF NE JUMP (PC, 0xfbd);             // -> wr_ufsc_else_166.
.GLOBAL b_124.;
b_124.:
      R1 = DM(-0x6fff0728);
      R14 = DM(9, I1);
      COMP(F1, F14), DM(18, I3) = R1;
      IF GE JUMP (PC, 0x7);             // -> wr_ufsc_fi_168.
.GLOBAL b_125.;
b_125.:
      R15 = 0x0;
      DM(18, I3) = R15;
.GLOBAL wr_ufsc_fi_168.;
wr_ufsc_fi_168.:
      R1 = 0x0;
      R13 = 0x0;
      DM(54, I1) = R13;
      R0 = DM(18, I3);
      COMP(F0, F1);
      IF LE JUMP (PC, 0x10);             // -> wr_ufsc_else_171.
.GLOBAL b_128.;
b_128.:
      R13 = DM(-32, I1);
      R15 = DM(11, I3);
      F1 = F13 - F15, R12 = DM(18, I3);
      F1 = F12 * F1, R14 = DM(7, I1);
      F14 = F14 * F1;
      DM(54, I1) = R14;
.GLOBAL wr_ufsc_else_171.;
wr_ufsc_else_171.:
      R1 = DM(388, I1);
      R12 = 0x4036db6e;
      F1 = F1 * F12;
      R0 = -0x4583deeb;
      R15 = 0x41a00000;
      F1 = MIN(F1, F15);
      F0 = F0 * F1;
      I12 = 0x82e569;                        // return address - 1: wr_ufsc_ret_172. - 1
      JUMP (PC, 0x4230);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_172.;
wr_ufsc_ret_172.:
      R13 = DM(11, I3);
      F14 = F13 * F0, R12 = DM(-17, I1);
      R15 = R14 AND R12, R12 = DM(-15, I1);
      R13 = 0x0;
      R1 = DM(50, I1);
      COMP(F15, F12), DM(11, I3) = R14;
      IF GE R13 = PASS R14;
      R0 = DM(-0x6fff070c);
      R14 = DM(388, I1);
      R15 = DM(-0x6fff077c);
      F12 = F1 * F0, DM(11, I3) = R13;
      R13 = DM(23, I1);
      R0 = 0x15c;
      DM(40, I1) = R14;
      DM(33, I1) = R15;
      R15 = R13 + R0, DM(31, I1) = R12;
      DM(37, I1) = R15;
      I4 = R15;
      I12 = 0x82e59c;                        // return address - 1: wr_ufsc_rret_174. - 1
      JUMP (PC, 0x2728);                   // -> wr_ufsc_rt_coeffs.
.GLOBAL wr_ufsc_rret_174.;
wr_ufsc_rret_174.:
      R1 = DM(592, I3);
      R1 = PASS R1;
      R12 = 0x0;
      DM(38, I1) = R12;
      DM(35, I1) = R12;
      DM(-0x6fff0764) = R12;
      IF EQ JUMP (PC, 0x1b);             // -> wr_ufsc_else_175.
.GLOBAL b_129.;
b_129.:
      R0 = DM(623, I3);
      R0 = PASS R0;
      IF LE JUMP (PC, 0x14);             // -> wr_ufsc_else_175.
.GLOBAL b_130.;
b_130.:
      R12 = DM(-0x6fff0778);
      R0 = 0x38d1b717;
      COMP(F12, F0);
      IF LT JUMP (PC, 0xa);             // -> wr_ufsc_else_175.
.GLOBAL b_131.;
b_131.:
      R13 = DM(-31, I1);
      DM(35, I1) = R13;
      DM(-0x6fff0764) = R13;
.GLOBAL wr_ufsc_else_175.;
wr_ufsc_else_175.:
      R13 = DM(706, I3);
      R13 = PASS R13;
      IF EQ JUMP (PC, 0x1b);             // -> wr_ufsc_else_178.
.GLOBAL b_132.;
b_132.:
      R12 = DM(737, I3);
      R12 = PASS R12;
      IF LE JUMP (PC, 0x14);             // -> wr_ufsc_else_178.
.GLOBAL b_133.;
b_133.:
      R0 = DM(-0x6fff0774);
      R1 = 0x38d1b717;
      COMP(F0, F1);
      IF LT JUMP (PC, 0xa);             // -> wr_ufsc_else_178.
.GLOBAL b_134.;
b_134.:
      R13 = DM(-31, I1);
      DM(38, I1) = R13;
      DM(-0x6fff0764) = R13;
.GLOBAL wr_ufsc_else_178.;
wr_ufsc_else_178.:
      R14 = DM(-0x6fff0764);
      R14 = PASS R14;
      IF EQ JUMP (PC, 0x1014);             // -> wr_ufsc_else_181.
.GLOBAL wr_ufsc_rt_run_driven_i0.;
wr_ufsc_rt_run_driven_i0.:
      R0 = DM(-8, I1);
      R13 = DM(12, I1);
      R13 = R13 AND R0;
      IF NE JUMP (PC, 0xd);             // -> wr_ufsc_else_478_i0.
.GLOBAL b_301_i0.;
b_301_i0.:
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);             // -> wr_ufsc_else_478_i0.
.GLOBAL b_302_i0.;
b_302_i0.:
      I12 = 0x82e5fc;                        // return address - 1: wr_ufsc_else_478_i0. - 1
      JUMP (PC, 0x42d7);                   // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_else_478_i0.;
wr_ufsc_else_478_i0.:
      R0 = DM(972, I3);
      R0 = PASS R0;
      IF NE JUMP (PC, 0xfe8);             // -> wr_ufsc_else_481_i0.
.GLOBAL b_303_i0.;
b_303_i0.:
      R13 = DM(35, I1);
      R13 = PASS R13;
      IF EQ JUMP (PC, 0x3a);             // -> wr_ufsc_else_482_i0.
.GLOBAL b_304_i0.;
b_304_i0.:
      R15 = DM(385, I1);
      R0 = DM(385, I1);
      R11 = DM(-32, I1);
      R4 = 0x3fc00000;
      F8 = F0 * F4, F0 = F11 - F15, R7 = DM(5, I1);
      R5 = DM(-0x6fff0778);
      R1 = 0x40800000;
      F5 = F1 * F5, R14 = DM(7, I1);
      R13 = 0x3fc00000;
      F9 = F0 * F7, F3 = F8 + F14, R2 = DM(-31, I1);
      F5 = F3 * F5, F13 = F9 + F13;
      R9 = DM(591, I3);
      DM(383, I1) = R13;
      DM(376, I1) = R5;
      COMP(R9, R2);
      IF NE JUMP (PC, 0xd);             // -> wr_ufsc_else_482_i0.
.GLOBAL b_305_i0.;
b_305_i0.:
      R7 = 0x3cf5c28f;
      R3 = DM(-0x6fff0778);
      F3 = F3 * F7;
      DM(376, I1) = R3;
.GLOBAL wr_ufsc_else_482_i0.;
wr_ufsc_else_482_i0.:
      R4 = DM(38, I1);
      R4 = PASS R4;
      IF EQ JUMP (PC, 0x3a);             // -> wr_ufsc_else_484_i0.
.GLOBAL b_306_i0.;
b_306_i0.:
      R8 = DM(-32, I1);
      R15 = DM(385, I1);
      R2 = DM(385, I1);
      R4 = 0x3fc00000;
      R5 = DM(-0x6fff0774);
      F15 = F2 * F4, F2 = F8 - F15, R6 = DM(5, I1);
      F10 = F6 * F2, R11 = DM(7, I1);
      R2 = 0x40800000;
      F2 = F2 * F5, F7 = F11 + F15, R1 = DM(-31, I1);
      R15 = 0x3fc00000;
      F7 = F2 * F7, F15 = F10 + F15;
      R10 = DM(705, I3);
      DM(384, I1) = R15;
      COMP(R10, R1);
      DM(377, I1) = R7;
      IF NE JUMP (PC, 0xd);             // -> wr_ufsc_else_484_i0.
.GLOBAL b_307_i0.;
b_307_i0.:
      R0 = 0x3cf5c28f;
      R4 = DM(-0x6fff0774);
      F4 = F4 * F0;
      DM(377, I1) = R4;
.GLOBAL wr_ufsc_else_484_i0.;
wr_ufsc_else_484_i0.:
      R13 = DM(9, I4);
      R7 = 0x0;
      R13 = PASS R13, DM(31, I1) = R7;
      IF EQ JUMP (PC, 0x18);             // -> wr_ufsc_else_486_i0.
.GLOBAL b_308_i0.;
b_308_i0.:
      R9 = DM(-31, I1);
      R2 = DM(-0x6fff0768);
      R2 = PASS R2, DM(31, I1) = R9;
      IF EQ JUMP (PC, 0xd);             // -> wr_ufsc_else_486_i0.
.GLOBAL b_309_i0.;
b_309_i0.:
      R4 = DM(10, I4);
      R4 = PASS R4;
      IF EQ JUMP (PC, 0x7);             // -> wr_ufsc_else_486_i0.
.GLOBAL b_310_i0.;
b_310_i0.:
      R11 = 0x2;
      DM(31, I1) = R11;
.GLOBAL wr_ufsc_else_486_i0.;
wr_ufsc_else_486_i0.:
      R1 = DM(-31, I1);
      R13 = DM(37, I1);
      R2 = DM(1, I4);
      R12 = 0x30;
      R5 = 0x18;
      R7 = R12 + R13, R4 = DM(-7, I1);
      R14 = MAX(R2, R1), DM(-13, I1) = R7;
      R9 = MIN(R14, R5), R3 = DM(8, I1);
      DM(20, I1) = R9;
      R10 = DM(-13, I1);
      R0 = -0x80000000;
      R11 = -0x6efffb94;
      LCNTR = R9, DO wr_ufsc_loop_489_i0_e11. UNTIL LCE;
.GLOBAL wr_ufsc_loop_489_i0.;
wr_ufsc_loop_489_i0.:
      I0 = R10;
      I2 = R11;
      R10 = R10 + R4, R2 = DM(3, I2);
      R11 = R11 + R3, R7 = DM(5, I0);
      F7 = F7 * F2;
.GLOBAL wr_ufsc_loop_489_i0_e11.;
wr_ufsc_loop_489_i0_e11.:
      F0 = F0 + F7;
.GLOBAL b_311_i0.;
b_311_i0.:
      I5 = -0x6efffd94;
      R15 = DM(-16, I1);
      DM(24, I1) = R0;
      R7 = 0x20;
      R8 = 0x0;
      DM(-6, I1) = R8;
      DM(4, I1) = R7;
.GLOBAL wr_ufsc_loop_490_i0.;
wr_ufsc_loop_490_i0.:
      R7 = DM(24, I1);
      R1 = 0x42200000;
      R6 = DM(35, I1);
      R0 = 0x0;
      F7 = F7 * F1, DM(6, I1) = R0;
      R6 = PASS R6, DM(-16, I1) = R7;
      IF EQ JUMP (PC, 0x62);             // -> wr_ufsc_else_491_i0.
.GLOBAL b_312_i0.;
b_312_i0.:
      R2 = DM(-6, I1);
      R8 = DM(623, I3);
      R15 = 0x0;
      COMP(R2, R8);
      IF GE JUMP (PC, 0x57);             // -> wr_ufsc_else_491_i0.
.GLOBAL b_313_i0.;
b_313_i0.:
      R7 = DM(591, I3);
      R1 = 0x2;
      COMP(R7, R1);
      IF NE JUMP (PC, 0xe12);             // -> wr_ufsc_else_493_i0.
.GLOBAL b_314_i0.;
b_314_i0.:
      R10 = DM(32, I5);
      R13 = DM(-16, I1);
      F6 = F10 - F13, R4 = DM(-17, I1);
      R1 = DM(383, I1);
      F1 = F6 * F1, DM(-25, I1) = R6;
      R1 = R1 AND R4;
      R3 = 0x3f400000;
      F3 = F1 + F3, R14 = DM(-24, I1);
      F3 = F3 * F3, R0 = DM(-26, I1);
      F3 = F3 * F3;
      R12 = 0x3f829cbc;
      F8 = MAX(F3, F12), R11 = DM(-30, I1);
      F6 = MIN(F8, F14);
      R0 = R0 - R6;
      F12 = F6 * F0;
      F7 = F11 - F12;
      F0 = F0 * F7;
      F13 = F6 * F0;
      F7 = F11 - F13;
      F0 = F0 * F7;
      F6 = F6 * F0;
      F11 = F11 - F6;
      F0 = F0 * F11;
      R5 = 0x3e800000;
      F0 = F5 * F0, R3 = DM(-25, I1);
      R12 = 0x3b23d70a;
      F8 = MAX(F0, F12);
      R14 = 0x3e7ae148;
      F9 = MIN(F8, F14);
      DM(-27, I1) = R9;
      R6 = DM(-27, I1);
      F3 = F3 * F6;
      R4 = DM(-64, I5);
      F4 = F4 * F3;
      R3 = DM(376, I1);
      F15 = F4 * F3;
.GLOBAL wr_ufsc_else_491_i0.;
wr_ufsc_else_491_i0.:
      R12 = DM(35, I1);
      R12 = PASS R12;
      IF EQ JUMP (PC, 0x5);             // -> wr_ufsc_else_496_i0.
.GLOBAL b_315_i0.;
b_315_i0.:
      DM(6, I1) = R15;
.GLOBAL wr_ufsc_else_496_i0.;
wr_ufsc_else_496_i0.:
      R9 = DM(38, I1);
      R9 = PASS R9;
      IF EQ JUMP (PC, 0x63);             // -> wr_ufsc_else_497_i0.
.GLOBAL b_316_i0.;
b_316_i0.:
      R12 = DM(737, I3);
      R4 = DM(-6, I1);
      R15 = 0x0;
      COMP(R4, R12);
      IF GE JUMP (PC, 0x58);             // -> wr_ufsc_else_497_i0.
.GLOBAL b_317_i0.;
b_317_i0.:
      R1 = DM(705, I3);
      R4 = 0x2;
      COMP(R1, R4);
      IF NE JUMP (PC, 0xdc7);             // -> wr_ufsc_else_499_i0.
.GLOBAL b_318_i0.;
b_318_i0.:
      R9 = DM(64, I5);
      R13 = DM(-16, I1);
      F9 = F9 - F13, R1 = DM(-17, I1);
      R10 = DM(384, I1);
      F10 = F9 * F10, DM(-25, I1) = R9;
      R10 = R10 AND R1;
      R12 = 0x3f400000;
      F10 = F10 + F12, R14 = DM(-24, I1);
      F10 = F10 * F10, R6 = DM(-26, I1);
      F10 = F10 * F10;
      R13 = 0x3f829cbc;
      F10 = MAX(F10, F13), R9 = DM(-30, I1);
      F7 = MIN(F10, F14);
      R6 = R6 - R7;
      F13 = F7 * F6;
      F1 = F9 - F13;
      F1 = F1 * F6;
      F14 = F7 * F1;
      F4 = F9 - F14;
      F1 = F1 * F4;
      F7 = F7 * F1;
      F9 = F9 - F7;
      R2 = 0x3e800000;
      F1 = F1 * F9;
      F2 = F2 * F1, R1 = DM(-25, I1);
      R14 = 0x3b23d70a;
      F10 = MAX(F2, F14);
      R13 = 0x3e7ae148;
      F0 = MIN(F10, F13);
      DM(-27, I1) = R0;
      R5 = DM(-27, I1);
      R4 = DM(-32, I5);
      F1 = F1 * F5;
      R6 = DM(377, I1);
      F1 = F1 * F4;
      F15 = F1 * F6;
.GLOBAL wr_ufsc_else_497_i0.;
wr_ufsc_else_497_i0.:
      R4 = DM(38, I1);
      R4 = PASS R4;
      IF EQ JUMP (PC, 0xe);             // -> wr_ufsc_else_502_i0.
.GLOBAL b_319_i0.;
b_319_i0.:
      R12 = DM(35, I1);
      R12 = PASS R12;
      IF EQ JUMP (PC, 0xd91);             // -> wr_ufsc_else_503_i0.
.GLOBAL b_320_i0.;
b_320_i0.:
      R8 = DM(6, I1);
      F8 = F8 + F15;
      DM(6, I1) = R8;
.GLOBAL wr_ufsc_else_502_i0.;
wr_ufsc_else_502_i0.:
      R1 = DM(53, I1);
      R1 = PASS R1;
      IF EQ JUMP (PC, 0xa);             // -> wr_ufsc_else_505_i0.
.GLOBAL b_321_i0.;
b_321_i0.:
      R10 = DM(6, I1);
      R14 = DM(0, I5);
      F14 = F14 + F10;
      DM(6, I1) = R14;
.GLOBAL wr_ufsc_else_505_i0.;
wr_ufsc_else_505_i0.:
      R1 = DM(-6, I1);
      R12 = LSHIFT R1 BY 2;
      R7 = -0x6efffc14;
      R7 = R12 + R7, R13 = DM(31, I1);
      I0 = R7;
      R6 = DM(0, I0);
      R5 = DM(6, I1);
      R11 = DM(-31, I1);
      COMP(R13, R11);
      IF NE JUMP (PC, 0xd6d);             // -> wr_ufsc_else_506_i0.
.GLOBAL b_322_i0.;
b_322_i0.:
      R10 = DM(-13, I1);
      I0 = R10;
      R9 = DM(20, I1);
      I2 = -0x6efffb94;
      R4 = -0x80000000;
      R11 = DM(-7, I1);
      R0 = DM(4, I0);
      R1 = DM(5, I0);
      R2 = DM(I2, M6);
      R8 = PASS R4;
      LCNTR = R9, DO wr_ufsc_loop_507_i0_e12. UNTIL LCE;
.GLOBAL wr_ufsc_loop_507_i0.;
wr_ufsc_loop_507_i0.:
      F13 = F2 * F1, R6 = DM(I2, M6);
      F14 = F1 - F13, R13 = DM(I2, M6);
      F12 = F6 * F0, R7 = DM(9, I0);
      F13 = F13 * F5, R6 = DM(I2, M6);
      F12 = F14 - F12, R3 = DM(I2, M6);
      R10 = R10 + R11, R2 = DM(I2, M6);
      F1 = F12 + F13;
      I0 = R10;
      F13 = F0 + F1, R0 = DM(4, I0);
      F14 = F13 * F7, DM(-6, I0) = R13;
      F13 = F1 * F6, F8 = F8 + F14, DM(-5, I0) = R1;
.GLOBAL wr_ufsc_loop_507_i0_e12.;
wr_ufsc_loop_507_i0_e12.:
      F4 = F4 + F13, R1 = DM(5, I0);
.GLOBAL wr_ufsc_loop_507_i0_z.;
wr_ufsc_loop_507_i0_z.:
      R9 = 0x0;
.GLOBAL wr_ufsc_fi_508_i0.;
wr_ufsc_fi_508_i0.:
      DM(24, I1) = R4;
      DM(-64, I5) = R8;
      R7 = DM(I5, M6);
      R10 = DM(-6, I1);
      R0 = DM(-31, I1);
      R10 = R10 + R0, R1 = DM(4, I1);
      DM(-6, I1) = R10;
      R6 = R1 - 1;
      DM(4, I1) = R6;
      IF NE JUMP (PC, -0x162);             // -> wr_ufsc_loop_490_i0.
.GLOBAL wr_ufsc_fi_508_i0_x1139.;
wr_ufsc_fi_508_i0_x1139.:
      I2 = -0x6efffe94;
      R13 = DM(I2, M6);
      R6 = DM(-17, I1);
      R10 = 0x1f;
      R5 = R13 AND R6, DM(-16, I1) = R15;
.GLOBAL wr_ufsc_loop_513_i0.;
wr_ufsc_loop_513_i0.:
      R15 = DM(I2, M6);
      R7 = R15 AND R6;
      F5 = MAX(F5, F7);
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x6);             // -> wr_ufsc_loop_513_i0.
.GLOBAL b_327_i0.;
b_327_i0.:
      R14 = DM(6, I4);
      F0 = MAX(F14, F5);
      DM(6, I4) = R0;
      R1 = PASS R5;
      I12 = 0x82e863;                        // return address - 1: wr_ufsc_ret_514_i0. - 1
      JUMP (PC, 0x3fb3);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_514_i0.;
wr_ufsc_ret_514_i0.:
      F0 = F0 * F1;
      DM(7, I4) = R0;
.GLOBAL wr_ufsc_fi_183.;
wr_ufsc_fi_183.:
      R15 = DM(382, I1);
      R13 = 0x0;
      DM(-0x6fff0770) = R13;
      R0 = 0x0;
      COMP(F15, F0);
      IF LE JUMP (PC, 0x8f);             // -> wr_ufsc_else_185.
.GLOBAL b_136.;
b_136.:
      R9 = DM(-32, I1);
      R13 = DM(382, I1);
      R15 = 0x3b83126f;
      F4 = F9 - F13, R12 = DM(-31, I1);
      R7 = 0x20;
      DM(-0x6fff0770) = R12;
      R0 = 0x3e800000;
      F10 = F0 * F4, DM(4, I1) = R7;
      F12 = F10 + F15;
      DM(-27, I1) = R12;
      I2 = -0x6efffd94;
.GLOBAL wr_ufsc_sub_vgauss_i6.;
wr_ufsc_sub_vgauss_i6.:
      R14 = DM(8, I3);
      R15 = LSHIFT R14 BY 13;
      R2 = R14 AND R15, R12 = DM(10, I1);
      R14 = R14 OR R15, R15 = DM(13, I3);
      R14 = R14 - R2, R10 = DM(-17, I1);
      R0 = LSHIFT R14 BY -17;
      R13 = R14 AND R0, R2 = DM(-27, I1);
      R14 = R14 OR R0;
      R14 = R14 - R13;
      R13 = LSHIFT R14 BY 5;
      R0 = R14 AND R13;
      R14 = R14 OR R13;
      R14 = R14 - R0;
      F13 = FLOAT R14 BY R12, DM(8, I3) = R14;
      R0 = DM(8, I3);
      R14 = LSHIFT R0 BY 13;
      R5 = R0 AND R14;
      R14 = R14 OR R0;
      R14 = R14 - R5;
      R0 = LSHIFT R14 BY -17;
      R1 = R14 AND R0;
      R14 = R14 OR R0;
      R14 = R14 - R1;
      R0 = LSHIFT R14 BY 5;
      R5 = R14 OR R0;
      R0 = R0 AND R14;
      R5 = R5 - R0;
      F0 = FLOAT R5 BY R12, DM(8, I3) = R5;
      F0 = F0 + F13;
      R5 = 0x3f9cc471;
      F0 = F0 * F5;
      F9 = F0 - F15, DM(13, I3) = R0;
      R12 = DM(-64, I2);
      R10 = R12 AND R10, DM(-28, I1) = R0;
      F10 = F10 - F2;
      R1 = 0x0;
      F5 = MAX(F10, F1);
      R13 = DM(-64, I2);
      R4 = PASS R1;
      COMP(F13, F4);
      IF LE JUMP (PC, 0xd29);             // -> wr_ufsc_else_188.
.GLOBAL b_137.;
b_137.:
      R4 = DM(-32, I1);
.GLOBAL wr_ufsc_fi_189.;
wr_ufsc_fi_189.:
      F0 = F9 * F5, R2 = DM(7, I1);
      F5 = F5 * F4;
      R1 = 0x3f4ccccd;
      F5 = F5 * F2;
      F1 = F1 * F0;
      R0 = DM(382, I1);
      F5 = F5 + F1;
      F5 = F5 * F0;
      DM(64, I2) = R5;
      R0 = DM(I2, M6);
      R7 = R7 - 1;
      IF NE JUMP (PC, -0x68);             // -> wr_ufsc_sub_vgauss_i6.
.GLOBAL wr_ufsc_fi_189_x1133.;
wr_ufsc_fi_189_x1133.:
      DM(-5, I1) = R4;
      DM(-16, I1) = R9;
.GLOBAL wr_ufsc_else_185.;
wr_ufsc_else_185.:
      I2 = -0x6efffe14;
      R5 = 0x0;
      R10 = DM(3, I1);
      LCNTR = R10, DO wr_ufsc_loop_191_e13. UNTIL LCE;
.GLOBAL wr_ufsc_loop_191.;
wr_ufsc_loop_191.:
      DM(I2, M6) = R5;
.GLOBAL wr_ufsc_loop_191_e13.;
wr_ufsc_loop_191_e13.:
      DM(I2, M6) = R5;
.GLOBAL wr_ufsc_loop_191_z.;
wr_ufsc_loop_191_z.:
      R15 = DM(24, I3);
      R13 = 0x9;
      R10 = PASS R5;
      COMP(R15, R13);
      IF EQ JUMP (PC, 0x178);             // -> wr_ufsc_else_192.
.GLOBAL b_140.;
b_140.:
      R14 = DM(388, I1);
      DM(-0x6fff0760) = R14;
      R1 = DM(-0x6fff0738);
      R12 = DM(346, I3);
      R13 = DM(-0x6fff0748);
      F1 = F1 * F12;
      F1 = F1 + F13;
      R13 = 0x3daaaaab;
      F0 = F1 * F13;
      I12 = 0x82e935;                        // return address - 1: wr_ufsc_ret_193. - 1
      JUMP (PC, 0x3e64);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_193.;
wr_ufsc_ret_193.:
      DM(-0x6fff075c) = R0;
      R0 = DM(-0x6fff0770);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xcda);             // -> wr_ufsc_else_194.
.GLOBAL b_141.;
b_141.:
      R1 = 0x20;
      R4 = DM(3, I1);
      DM(4, I1) = R1;
      R7 = DM(7, I1);
      I2 = -0x6efffd94;
      LCNTR = R4, DO wr_ufsc_loop_195_e14. UNTIL LCE;
.GLOBAL wr_ufsc_loop_195.;
wr_ufsc_loop_195.:
      R1 = DM(64, I2);
      F15 = F1 * F7, R12 = DM(0, I2);
      F12 = F12 + F15;
      DM(0, I2) = R12;
      R1 = DM(I2, M6);
      R0 = DM(64, I2);
      F12 = F0 * F7, R1 = DM(0, I2);
      F1 = F1 + F12;
      DM(0, I2) = R1;
.GLOBAL wr_ufsc_loop_195_e14.;
wr_ufsc_loop_195_e14.:
      R0 = DM(I2, M6);
.GLOBAL wr_ufsc_loop_195_z.;
wr_ufsc_loop_195_z.:
      R4 = PASS R5;
.GLOBAL wr_ufsc_fi_196.;
wr_ufsc_fi_196.:
      R1 = DM(53, I1);
      R12 = DM(-0x6fff0770);
      R0 = DM(389, I1);
      R12 = R12 OR R1;
      R0 = PASS R0;
      DM(52, I1) = R12;
      IF NE JUMP (PC, 0xcb3);             // -> wr_ufsc_else_198.
.GLOBAL b_143.;
b_143.:
      I0 = -0x6efffd94;
      R4 = DM(-32, I1);
      R9 = DM(387, I1);
      R10 = DM(7, I1);
      R7 = 0x20;
      R13 = -0x40800000;
      LCNTR = R7, DO wr_ufsc_loop_199_e15. UNTIL LCE;
.GLOBAL wr_ufsc_loop_199.;
wr_ufsc_loop_199.:
      R12 = DM(-64, I0);
      F1 = F4 - F9, R14 = DM(0, I0);
      F15 = MAX(F12, F13);
      F14 = F14 * F1;
      F12 = MIN(F15, F4);
      F12 = F12 * F9;
      F12 = F12 * F10;
      F14 = F14 + F12;
      DM(0, I0) = R14;
      R15 = DM(I0, M6);
.GLOBAL wr_ufsc_loop_199_e15.;
wr_ufsc_loop_199_e15.:
      R2 = PASS R10;
.GLOBAL wr_ufsc_loop_199_z.;
wr_ufsc_loop_199_z.:
      R1 = PASS R5;
      R7 = PASS R1;
      COMP(F9, F7);
      IF LE JUMP (PC, 0x2a);             // -> wr_ufsc_fi_203.
.GLOBAL b_145.;
b_145.:
      I0 = -0x6efffd94;
      R7 = DM(-31, I1);
      R9 = DM(52, I1);
      R4 = DM(3, I1);
      LCNTR = R4, DO wr_ufsc_loop_201_e16. UNTIL LCE;
.GLOBAL wr_ufsc_loop_201.;
wr_ufsc_loop_201.:
      R12 = DM(-64, I0);
      R14 = DM(I0, M6);
      R15 = DM(-64, I0);
      COMP(F12, F1);
      IF NE R9 = PASS R7;
      COMP(F15, F1);
      IF NE R9 = PASS R7;
.GLOBAL wr_ufsc_loop_201_e16.;
wr_ufsc_loop_201_e16.:
      R13 = DM(I0, M6);
.GLOBAL wr_ufsc_loop_201_z.;
wr_ufsc_loop_201_z.:
      DM(52, I1) = R9;
      R4 = PASS R1;
.GLOBAL wr_ufsc_fi_203.;
wr_ufsc_fi_203.:
      R1 = DM(50, I1);
      R0 = DM(22, I3);
      R14 = DM(-0x6fff075c);
      R12 = DM(-0x6fff0760);
      F1 = F1 * F0, R13 = DM(23, I1);
      DM(40, I1) = R12;
      R0 = DM(-0x6fff077c);
      F1 = F1 * F14;
      R12 = 0x3f3ae148;
      F12 = F0 * F12, DM(31, I1) = R1;
      R14 = 0x54c;
      DM(33, I1) = R12;
      R14 = R14 + R13;
      I4 = R14;
      DM(37, I1) = R14;
      I12 = 0x82ea03;                        // return address - 1: wr_ufsc_rret_214. - 1
      JUMP (PC, 0x22c1);                   // -> wr_ufsc_rt_coeffs.
.GLOBAL wr_ufsc_rret_214.;
wr_ufsc_rret_214.:
      R15 = -0x6efffe14;
      DM(24, I1) = R15;
      I12 = 0x82ea0e;                        // return address - 1: wr_ufsc_rret_215. - 1
      JUMP (PC, 0x2691);                   // -> wr_ufsc_rt_run_body.
.GLOBAL wr_ufsc_rret_215.;
wr_ufsc_rret_215.:
      R5 = DM(12, I1);
      R15 = DM(389, I1);
      COMP(R15, R5);
      IF NE JUMP (PC, 0x55);             // -> wr_ufsc_else_216.
.GLOBAL b_153.;
b_153.:
      R6 = DM(387, I1);
      R1 = 0x3b03126f;
      F12 = F6 * F1, R9 = DM(-32, I1);
      F6 = F9 - F12, R12 = DM(23, I1);
      R0 = 0x15c;
      R13 = R12 + R0, DM(-25, I1) = R6;
      R12 = DM(-25, I1);
      I0 = R13;
      F0 = F9 - F12, R1 = DM(1, I0);
      DM(-25, I1) = R0;
      R12 = DM(-31, I1);
      R0 = 0x18;
      R12 = MAX(R1, R12), R9 = DM(-31, I1);
      R1 = 0x30;
      R0 = MIN(R12, R0), R10 = DM(8, I1);
      R6 = R13 + R1, DM(20, I1) = R0;
      R2 = -0x6efffb94;
      DM(-13, I1) = R6;
      R4 = 0x0;
      R5 = DM(-13, I1);
      R7 = DM(20, I1);
      R14 = DM(-7, I1);
      R15 = DM(-25, I1);
      LCNTR = R7, DO wr_ufsc_vloop_217_e17. UNTIL LCE;
.GLOBAL wr_ufsc_vloop_217.;
wr_ufsc_vloop_217.:
      I0 = R5;
      R5 = R14 + R5, R1 = DM(4, I0);
      F6 = F15 * F1, R0 = DM(5, I0);
      F1 = F1 - F6;
      F0 = F0 - F6, DM(4, I0) = R1;
      R2 = R10 + R2, DM(5, I0) = R0;
.GLOBAL wr_ufsc_vloop_217_e17.;
wr_ufsc_vloop_217_e17.:
      R4 = R9 + R4;
.GLOBAL wr_ufsc_vloop_217_x1116.;
wr_ufsc_vloop_217_x1116.:
      DM(-27, I1) = R6;
.GLOBAL wr_ufsc_else_216.;
wr_ufsc_else_216.:
      I0 = -0x6efffd94;
      R6 = DM(23, I1);
      R2 = 0x0;
      R5 = DM(-31, I1);
      R4 = 0x20;
      LCNTR = R4, DO wr_ufsc_loop_218_e18. UNTIL LCE;
.GLOBAL wr_ufsc_loop_218.;
wr_ufsc_loop_218.:
      R9 = LSHIFT R2 BY 2;
      R13 = R9 + R6, R7 = DM(-32, I0);
      R10 = DM(I0, M6);
      I2 = R13;
      DM(55, I2) = R7;
      R9 = PASS R2;
.GLOBAL wr_ufsc_loop_218_e18.;
wr_ufsc_loop_218_e18.:
      R2 = R9 + R5;
.GLOBAL wr_ufsc_loop_218_x1108.;
wr_ufsc_loop_218_x1108.:
      DM(-6, I1) = R2;
.GLOBAL wr_ufsc_else_192.;
wr_ufsc_else_192.:
      I0 = -0x6efffd94;
      R7 = 0x20;
      R2 = DM(3, I1);
      DM(4, I1) = R7;
      LCNTR = R2, DO wr_ufsc_loop_219_e19. UNTIL LCE;
.GLOBAL wr_ufsc_loop_219.;
wr_ufsc_loop_219.:
      R10 = DM(-64, I0);
      R13 = DM(-32, I0);
      F10 = F10 + F13;
      DM(32, I0) = R10;
      R13 = DM(I0, M6);
      R13 = DM(-32, I0);
      R9 = DM(-64, I0);
      F9 = F9 + F13;
      DM(32, I0) = R9;
.GLOBAL wr_ufsc_loop_219_e19.;
wr_ufsc_loop_219_e19.:
      R12 = DM(I0, M6);
.GLOBAL b_154.;
b_154.:
      R5 = DM(-0x6fff0770);
      R5 = PASS R5;
      IF EQ JUMP (PC, 0x27);             // -> wr_ufsc_else_220.
.GLOBAL b_155.;
b_155.:
      I0 = -0x6efffd94;
      LCNTR = R2, DO wr_ufsc_loop_221_e20. UNTIL LCE;
.GLOBAL wr_ufsc_loop_221.;
wr_ufsc_loop_221.:
      R13 = DM(32, I0);
      R9 = DM(64, I0);
      F9 = F9 + F13;
      DM(32, I0) = R9;
      R6 = DM(I0, M6);
      R14 = DM(32, I0);
      R10 = DM(64, I0);
      F10 = F10 + F14;
      DM(32, I0) = R10;
.GLOBAL wr_ufsc_loop_221_e20.;
wr_ufsc_loop_221_e20.:
      R5 = DM(I0, M6);
.GLOBAL wr_ufsc_else_220.;
wr_ufsc_else_220.:
      R12 = DM(23, I1);
      R1 = 0x15c;
      R12 = R12 + R1, R1 = DM(-31, I1);
      I4 = R12;
      R0 = DM(1, I4);
      DM(37, I1) = R12;
      R0 = MAX(R0, R1), R4 = DM(-17, I1);
      R1 = 0x18;
      R0 = MIN(R0, R1), R5 = DM(-15, I1);
      R13 = 0x30;
      R12 = R13 + R12, DM(20, I1) = R0;
      DM(-13, I1) = R12;
      R6 = -0x6efffb94;
      R2 = DM(-13, I1);
      R10 = 0x0;
      R9 = DM(20, I1);
      R14 = DM(-31, I1);
      R15 = DM(8, I1);
      R7 = PASS R10;
.GLOBAL wr_ufsc_vloop_222.;
wr_ufsc_vloop_222.:
      I0 = R2;
      R0 = DM(4, I0);
      R0 = R0 AND R4;
      COMP(F0, F5);
      IF GE JUMP (PC, 0xe);             // -> wr_ufsc_else_223.
.GLOBAL b_156.;
b_156.:
      R1 = DM(5, I0);
      R1 = R1 AND R4;
      COMP(F1, F5);
      IF GE JUMP (PC, 0x7);             // -> wr_ufsc_else_223.
.GLOBAL b_157.;
b_157.:
      DM(5, I0) = R10;
      DM(4, I0) = R10;
.GLOBAL wr_ufsc_else_223.;
wr_ufsc_else_223.:
      R6 = R15 + R6, R13 = DM(-7, I1);
      R2 = R13 + R2;
      R7 = R14 + R7;
      R9 = R9 - R14;
      IF NE JUMP (PC, -0x1c);             // -> wr_ufsc_vloop_222.
.GLOBAL wr_ufsc_else_223_x1131.;
wr_ufsc_else_223_x1131.:
      R12 = DM(24, I3);
      R2 = 0x9;
      COMP(R12, R2), DM(-8, I1) = R7;
      IF EQ JUMP (PC, 0x3e);             // -> wr_ufsc_else_225.
.GLOBAL b_159.;
b_159.:
      R13 = DM(23, I1);
      R1 = 0x54c;
      R13 = R13 + R1;
      R12 = 0x30;
      I4 = R13;
      DM(37, I1) = R13;
      R13 = R13 + R12;
      R1 = 0x18;
      R12 = DM(1, I4);
      R12 = MAX(R12, R14), DM(-13, I1) = R13;
      R9 = MIN(R12, R1), R2 = DM(-13, I1);
      R6 = -0x6efffb94;
      R7 = PASS R10;
.GLOBAL wr_ufsc_vloop_226.;
wr_ufsc_vloop_226.:
      I0 = R2;
      R0 = DM(4, I0);
      R0 = R0 AND R4;
      COMP(F0, F5);
      IF GE JUMP (PC, 0xe);             // -> wr_ufsc_else_227.
.GLOBAL b_160.;
b_160.:
      R13 = DM(5, I0);
      R13 = R13 AND R4;
      COMP(F13, F5);
      IF GE JUMP (PC, 0x7);             // -> wr_ufsc_else_227.
.GLOBAL b_161.;
b_161.:
      DM(4, I0) = R10;
      DM(5, I0) = R10;
.GLOBAL wr_ufsc_else_227.;
wr_ufsc_else_227.:
      R6 = R15 + R6, R12 = DM(-7, I1);
      R2 = R12 + R2;
      R7 = R14 + R7;
      R9 = R9 - R14;
      IF NE JUMP (PC, -0x1c);             // -> wr_ufsc_vloop_226.
.GLOBAL wr_ufsc_else_227_x1132.;
wr_ufsc_else_227_x1132.:
      DM(-8, I1) = R7;
.GLOBAL wr_ufsc_else_225.;
wr_ufsc_else_225.:
      R0 = DM(592, I3);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x31);             // -> wr_ufsc_else_229.
.GLOBAL b_162.;
b_162.:
      R2 = DM(618, I3);
      R14 = DM(619, I3);
      R1 = R2 AND R4;
      R6 = R14 AND R4;
      COMP(F1, F5);
      IF LT R2 = PASS R10;
      COMP(F6, F5);
      IF LT R14 = PASS R10;
      DM(618, I3) = R2;
      R7 = DM(591, I3);
      DM(619, I3) = R14;
      R1 = 0x2;
      R12 = PASS R10;
      COMP(R7, R1);
      IF NE JUMP (PC, 0xb39);             // -> wr_ufsc_else_232.
.GLOBAL b_163.;
b_163.:
      R15 = DM(621, I3);
      R0 = R15 AND R4;
      COMP(F0, F5);
      IF LT R15 = PASS R12;
      DM(621, I3) = R15;
.GLOBAL wr_ufsc_else_229.;
wr_ufsc_else_229.:
      R12 = DM(706, I3);
      R12 = PASS R12;
      IF EQ JUMP (PC, 0x31);             // -> wr_ufsc_else_236.
.GLOBAL b_164.;
b_164.:
      R0 = DM(732, I3);
      R1 = R0 AND R4;
      COMP(F1, F5);
      IF LT R0 = PASS R10;
      DM(732, I3) = R0;
      R13 = DM(733, I3);
      R7 = R13 AND R4;
      COMP(F7, F5);
      IF LT R13 = PASS R10;
      DM(733, I3) = R13;
      R1 = DM(705, I3);
      R13 = 0x2;
      R12 = PASS R10;
      COMP(R1, R13);
      IF NE JUMP (PC, 0xb13);             // -> wr_ufsc_else_239.
.GLOBAL b_165.;
b_165.:
      R13 = DM(735, I3);
      R1 = R13 AND R4;
      COMP(F1, F5);
      IF LT R13 = PASS R12;
      DM(735, I3) = R13;
.GLOBAL wr_ufsc_else_236.;
wr_ufsc_else_236.:
      R6 = DM(-0x6fff0710);
      DM(-0x6fff0704) = R10;
      R6 = PASS R6;
      IF EQ JUMP (PC, 0xfe);             // -> wr_ufsc_else_243.
.GLOBAL b_166.;
b_166.:
      R12 = DM(25, I3);
      R12 = PASS R12;
      IF EQ JUMP (PC, 0xb0c);             // -> wr_ufsc_else_244.
.GLOBAL b_167.;
b_167.:
      R15 = DM(821, I3);
      R14 = DM(820, I3);
      COMP(R14, R15);
      IF LT JUMP (PC, 0xee);             // -> wr_ufsc_else_243.
.GLOBAL b_168.;
b_168.:
      R1 = DM(972, I3);
      R1 = PASS R1;
      IF NE JUMP (PC, 0xe7);             // -> wr_ufsc_else_243.
.GLOBAL b_169.;
b_169.:
      I2 = -0x6efffd14;
      R12 = DM(I2, M6);
      R5 = R12 AND R4;
      R10 = 0x1f;
      R6 = PASS R4;
.GLOBAL wr_ufsc_loop_247.;
wr_ufsc_loop_247.:
      R14 = DM(I2, M6);
      R14 = R14 AND R6;
      F5 = MAX(F5, F14);
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x5);             // -> wr_ufsc_loop_247.
.GLOBAL b_170.;
b_170.:
      R1 = 0x3727c5ac;
      COMP(F5, F1);
      IF GE JUMP (PC, 0xcf);             // -> wr_ufsc_else_243.
.GLOBAL b_171.;
b_171.:
      R13 = 0x15c;
      R0 = DM(23, I1);
      R1 = 0x0;
      R13 = R13 + R0, R12 = DM(-31, I1);
      I4 = R13;
      DM(37, I1) = R13;
      DM(266, I1) = R1;
      R0 = DM(1, I4);
      DM(265, I1) = R1;
      R1 = 0x18;
      R12 = MAX(R0, R12), R14 = DM(-31, I1);
      R0 = 0x30;
      R12 = MIN(R12, R1), R15 = DM(8, I1);
      R13 = R13 + R0, DM(20, I1) = R12;
      R7 = DM(20, I1);
      DM(-13, I1) = R13;
      R5 = DM(-13, I1);
      R2 = -0x6efffb94;
      R10 = 0x0;
      R4 = PASS R10;
      R9 = PASS R4;
      LCNTR = R7, DO wr_ufsc_vloop_249_e21. UNTIL LCE;
.GLOBAL wr_ufsc_vloop_249.;
wr_ufsc_vloop_249.:
      I0 = R5;
      R2 = R15 + R2, R13 = DM(-7, I1);
      R4 = R14 + R4, R0 = DM(4, I0);
      R5 = R13 + R5, R13 = DM(4, I0);
      R0 = R0 AND R6, R12 = DM(5, I0);
      F9 = MAX(F9, F0);
      F13 = F13 - F12;
      R13 = R13 AND R6;
      F10 = MAX(F10, F13);
.GLOBAL wr_ufsc_vloop_249_e21.;
wr_ufsc_vloop_249_e21.:
      R12 = PASS R14;
.GLOBAL wr_ufsc_vloop_249_x1117.;
wr_ufsc_vloop_249_x1117.:
      F5 = F9 + F10, DM(-8, I1) = R4;
      DM(266, I1) = R10;
      R10 = 0x3727c5ac;
      DM(265, I1) = R9;
      DM(265, I1) = R5;
      COMP(F5, F10);
      IF GE JUMP (PC, 0x6c);             // -> wr_ufsc_else_243.
.GLOBAL b_173.;
b_173.:
      R13 = DM(24, I3);
      R4 = 0x9;
      COMP(R13, R4);
      IF EQ JUMP (PC, 0xa72);             // -> wr_ufsc_else_251.
.GLOBAL b_174.;
b_174.:
      R13 = DM(23, I1);
      R12 = 0x30;
      R0 = 0x0;
      R1 = 0x54c;
      DM(265, I1) = R0;
      DM(266, I1) = R0;
      R13 = R13 + R1;
      R0 = 0x18;
      DM(37, I1) = R13;
      R2 = -0x6efffb94;
      I4 = R13;
      R1 = DM(1, I4);
      R10 = 0x0;
      R1 = MAX(R1, R14);
      R13 = R13 + R12;
      R0 = MIN(R1, R0), DM(-13, I1) = R13;
      R5 = DM(-13, I1);
      DM(20, I1) = R0;
      R7 = DM(20, I1);
      R4 = PASS R10;
      R9 = PASS R4;
      LCNTR = R7, DO wr_ufsc_vloop_252_e22. UNTIL LCE;
.GLOBAL wr_ufsc_vloop_252.;
wr_ufsc_vloop_252.:
      I0 = R5;
      R4 = R14 + R4, R13 = DM(5, I0);
      R2 = R15 + R2, R12 = DM(-7, I1);
      R5 = R12 + R5, R1 = DM(4, I0);
      R1 = R1 AND R6, R0 = DM(4, I0);
      F0 = F0 - F13;
      F9 = MAX(F9, F1);
      R0 = R0 AND R6;
      F10 = MAX(F10, F0);
.GLOBAL wr_ufsc_vloop_252_e22.;
wr_ufsc_vloop_252_e22.:
      R12 = PASS R14;
.GLOBAL wr_ufsc_vloop_252_x1118.;
wr_ufsc_vloop_252_x1118.:
      F6 = F9 + F10, DM(-8, I1) = R4;
      DM(265, I1) = R9;
      DM(266, I1) = R10;
      DM(265, I1) = R6;
      R15 = 0x3727c5ac;
      COMP(F6, F15);
      IF GE JUMP (PC, 0x6);             // -> wr_ufsc_else_243.
.GLOBAL b_176.;
b_176.:
      DM(-0x6fff0704) = R12;
.GLOBAL wr_ufsc_else_243.;
wr_ufsc_else_243.:
      R10 = DM(25, I3);
      R10 = PASS R10;
      IF EQ JUMP (PC, 0x100);             // -> wr_ufsc_else_265.
.GLOBAL b_185.;
b_185.:
      R14 = DM(820, I3);
      R13 = DM(821, I3);
      COMP(R14, R13);
      IF GE JUMP (PC, 0xf6);             // -> wr_ufsc_else_265.
.GLOBAL wr_ufsc_rt_click_i0.;
wr_ufsc_rt_click_i0.:
      R14 = DM(23, I1);
      R15 = 0xccc;
      R15 = R15 + R14, R10 = DM(3, I1);
      I2 = -0x6efffd94;
      I0 = R15;
      R5 = 0x0;
      LCNTR = R10, DO wr_ufsc_loop_544_i0_e23. UNTIL LCE;
.GLOBAL wr_ufsc_loop_544_i0.;
wr_ufsc_loop_544_i0.:
      DM(I2, M6) = R5;
.GLOBAL wr_ufsc_loop_544_i0_e23.;
wr_ufsc_loop_544_i0_e23.:
      DM(I2, M6) = R5;
.GLOBAL b_348_i0.;
b_348_i0.:
      I2 = -0x6efffd94;
      R2 = DM(-28, I1);
      R4 = DM(-12, I1);
      R6 = DM(-11, I1);
      R7 = DM(-10, I1);
.GLOBAL wr_ufsc_loop_545_i0.;
wr_ufsc_loop_545_i0.:
      R15 = DM(1, I0);
      R0 = DM(2, I0);
      COMP(R15, R0);
      IF GE JUMP (PC, 0x97);             // -> wr_ufsc_else_546_i0.
.GLOBAL b_349_i0.;
b_349_i0.:
      R0 = DM(0, I0);
      R0 = PASS R0;
      IF NE JUMP (PC, 0xaca);             // -> wr_ufsc_else_547_i0.
.GLOBAL b_350_i0.;
b_350_i0.:
      R12 = DM(1, I0);
      DM(-13, I1) = R12;
      R0 = DM(-13, I1);
      R15 = DM(4, I0);
      R14 = -0x1;
      R1 = R14 + R12, DM(-25, I1) = R5;
      COMP(R0, R15), DM(25, I1) = R1;
      IF GE JUMP (PC, 0x31);             // -> wr_ufsc_else_548_i0.
.GLOBAL b_351_i0.;
b_351_i0.:
      R0 = PASS R0;
      IF LT JUMP (PC, 0x2d);             // -> wr_ufsc_else_548_i0.
.GLOBAL b_352_i0.;
b_352_i0.:
      F0 = FLOAT R0 BY R5, R8 = DM(5, I0);
      F0 = F0 * F8, R15 = DM(-14, I1);
      F0 = F0 * F4;
      R2 = 0x42800000;
      F0 = F0 + F2;
      F8 = MAX(F0, F5);
      F10 = MIN(F8, F6);
      R0 = TRUNC F10;
      R2 = MAX(R0, R5);
      R8 = MIN(R2, R15), R2 = DM(7, I1);
      R13 = LSHIFT R8 BY 2;
      F15 = FLOAT R8 BY R5;
      R13 = R13 + R7;
      I5 = R13;
      F10 = F10 - F15;
      R12 = DM(0, I5);
      R8 = DM(1, I5);
      F8 = F8 - F12;
      F8 = F8 * F10;
      F8 = F8 + F12;
      F8 = F8 * F2;
      F2 = F2 - F8;
      DM(-25, I1) = R2;
.GLOBAL wr_ufsc_else_548_i0.;
wr_ufsc_else_548_i0.:
      R0 = DM(25, I1);
      R2 = DM(4, I0);
      COMP(R0, R2), DM(-27, I1) = R5;
      IF GE JUMP (PC, 0x31);             // -> wr_ufsc_else_551_i0.
.GLOBAL b_353_i0.;
b_353_i0.:
      R0 = PASS R0;
      IF LT JUMP (PC, 0x2d);             // -> wr_ufsc_else_551_i0.
.GLOBAL b_354_i0.;
b_354_i0.:
      F0 = FLOAT R0 BY R5, R2 = DM(5, I0);
      F2 = F0 * F2, R12 = DM(-14, I1);
      F2 = F2 * F4;
      R14 = 0x42800000;
      F2 = F2 + F14;
      F8 = MAX(F2, F5);
      F8 = MIN(F8, F6);
      R10 = TRUNC F8;
      R1 = MAX(R10, R5);
      R10 = MIN(R1, R12), R2 = DM(7, I1);
      F12 = FLOAT R10 BY R5;
      R14 = LSHIFT R10 BY 2;
      R14 = R14 + R7;
      I5 = R14;
      R14 = DM(0, I5);
      R10 = DM(1, I5);
      F8 = F8 - F12;
      F10 = F10 - F14;
      F10 = F10 * F8;
      F14 = F14 + F10;
      F14 = F14 * F2;
      F2 = F2 - F14;
      DM(-27, I1) = R2;
.GLOBAL wr_ufsc_else_551_i0.;
wr_ufsc_else_551_i0.:
      R8 = DM(-25, I1);
      R13 = DM(-27, I1);
      F1 = F8 - F13, R10 = DM(6, I0);
      F2 = F1 * F10;
.GLOBAL wr_ufsc_fi_554_i0.;
wr_ufsc_fi_554_i0.:
      R10 = DM(1, I0);
      R15 = DM(3, I0);
      F0 = F2 * F15, R13 = DM(-31, I1);
      R8 = R13 + R10, DM(0, I2) = R0;
      DM(1, I0) = R8;
.GLOBAL wr_ufsc_else_546_i0.;
wr_ufsc_else_546_i0.:
      R0 = DM(4, I1);
      R10 = DM(I2, M6);
      R0 = R0 - 1;
      DM(4, I1) = R0;
      IF NE JUMP (PC, -0xa2);             // -> wr_ufsc_loop_545_i0.
.GLOBAL wr_ufsc_else_546_i0_x1138.;
wr_ufsc_else_546_i0_x1138.:
      R7 = 0x20;
      DM(4, I1) = R7;
      DM(-28, I1) = R2;
      R2 = DM(3, I1);
      I2 = -0x6efffd94;
      LCNTR = R2, DO wr_ufsc_loop_564_i0_e24. UNTIL LCE;
.GLOBAL wr_ufsc_loop_564_i0.;
wr_ufsc_loop_564_i0.:
      R14 = DM(32, I2);
      R10 = DM(0, I2);
      F14 = F14 + F10;
      DM(32, I2) = R14;
      R5 = DM(I2, M6);
      R12 = DM(0, I2);
      R10 = DM(32, I2);
      F12 = F12 + F10;
      DM(32, I2) = R12;
.GLOBAL wr_ufsc_loop_564_i0_e24.;
wr_ufsc_loop_564_i0_e24.:
      R13 = DM(I2, M6);
.GLOBAL wr_ufsc_else_265.;
wr_ufsc_else_265.:
      R1 = DM(15, I3);
      R0 = DM(14, I3);
      I2 = -0x6efffd94;
      DM(26, I1) = R0;
      R6 = DM(26, I1);
      DM(-13, I1) = R1;
      R4 = DM(-13, I1);
      R7 = 0x3f7f54a7;
      R5 = 0x20;
      LCNTR = R5, DO wr_ufsc_loop_268_e25. UNTIL LCE;
.GLOBAL wr_ufsc_loop_268.;
wr_ufsc_loop_268.:
      R10 = DM(32, I2);
      F14 = F7 * F4;
      F10 = F10 - F6;
      F14 = F14 + F10;
      R6 = DM(32, I2);
      DM(32, I2) = R14;
      R13 = DM(I2, M6);
      R2 = PASS R4;
.GLOBAL wr_ufsc_loop_268_e25.;
wr_ufsc_loop_268_e25.:
      R4 = PASS R14;
.GLOBAL wr_ufsc_loop_268_x1109.;
wr_ufsc_loop_268_x1109.:
      R7 = DM(-17, I1);
      R1 = R4 AND R7, R14 = DM(-15, I1);
      DM(15, I3) = R4;
      I2 = -0x6efffd14;
      DM(14, I3) = R6;
      R7 = 0x0;
      COMP(F1, F14), DM(26, I1) = R6;
      IF GE R7 = PASS R4;
      DM(15, I3) = R7;
      R7 = DM(I2, M6);
      R6 = DM(-17, I1);
      R5 = R7 AND R6;
      R10 = 0x1f;
.GLOBAL wr_ufsc_loop_270.;
wr_ufsc_loop_270.:
      R1 = DM(I2, M6);
      R7 = R1 AND R6;
      F5 = MAX(F5, F7);
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x6);             // -> wr_ufsc_loop_270.
.GLOBAL b_188.;
b_188.:
      R1 = DM(16, I3);
      R0 = PASS R5;
      COMP(F0, F1);
      IF LE JUMP (PC, 0xa8d);             // -> wr_ufsc_else_271.
.GLOBAL b_189.;
b_189.:
      DM(16, I3) = R0;
.GLOBAL wr_ufsc_fi_272.;
wr_ufsc_fi_272.:
      R0 = DM(16, I3);
      R1 = 0x3f333333;
      COMP(F0, F1);
      IF LE JUMP (PC, 0x2e);             // -> wr_ufsc_rt_post_i0.
.GLOBAL b_190.;
b_190.:
      I12 = 0x82ee53;                        // return address - 1: wr_ufsc_ret_274. - 1
      JUMP (PC, 0x39c3);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_274.;
wr_ufsc_ret_274.:
      F7 = F1 * F0, R4 = DM(3, I1);
      I2 = -0x6efffd94;
      DM(-25, I1) = R7;
      LCNTR = R4, DO wr_ufsc_loop_275_e26. UNTIL LCE;
.GLOBAL wr_ufsc_loop_275.;
wr_ufsc_loop_275.:
      R0 = DM(32, I2);
      F0 = F0 * F7;
      DM(32, I2) = R0;
      R14 = DM(I2, M6);
      R1 = DM(32, I2);
      F1 = F1 * F7;
      DM(32, I2) = R1;
.GLOBAL wr_ufsc_loop_275_e26.;
wr_ufsc_loop_275_e26.:
      R12 = DM(I2, M6);
.GLOBAL wr_ufsc_loop_275_z.;
wr_ufsc_loop_275_z.:
      R4 = 0x0;
.GLOBAL wr_ufsc_rt_post_i0.;
wr_ufsc_rt_post_i0.:
      R1 = DM(972, I3);
      R1 = PASS R1;
      IF NE JUMP (PC, 0x3b6);             // -> wr_ufsc_else_565_i0.
.GLOBAL b_359_i0.;
b_359_i0.:
      R12 = 0x0;
      DM(264, I1) = R12;
      R15 = DM(7, I3);
      R15 = PASS R15;
      IF NE JUMP (PC, 0x8);             // -> wr_ufsc_else_566_i0.
.GLOBAL b_360_i0.;
b_360_i0.:
      R14 = DM(-31, I1);
      DM(264, I1) = R14;
.GLOBAL wr_ufsc_else_566_i0.;
wr_ufsc_else_566_i0.:
      R14 = DM(388, I1);
      R15 = DM(-24, I1);
      F1 = MIN(F14, F15), R13 = DM(-3, I1);
      F0 = F13 * F1;
      I12 = 0x82ee9f;                        // return address - 1: wr_ufsc_ret_567_i0. - 1
      JUMP (PC, 0x38fa);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_567_i0.;
wr_ufsc_ret_567_i0.:
      R13 = DM(-0x6fff07b4);
      DM(263, I1) = R0;
      R13 = PASS R13;
      R15 = 0x0;
      DM(32, I1) = R15;
      IF LE JUMP (PC, 0x7);             // -> wr_ufsc_else_568_i0.
.GLOBAL b_361_i0.;
b_361_i0.:
      R12 = DM(-31, I1);
      DM(32, I1) = R12;
.GLOBAL wr_ufsc_else_568_i0.;
wr_ufsc_else_568_i0.:
      R14 = DM(34, I3);
      DM(255, I1) = R14;
      I12 = 0x82eebc;                        // return address - 1: wr_ufsc_rret_569_i0. - 1
      JUMP (PC, 0x2a21);                   // -> wr_ufsc_rt_lvstep.
.GLOBAL wr_ufsc_rret_569_i0.;
wr_ufsc_rret_569_i0.:
      R15 = DM(256, I1);
      DM(34, I3) = R15;
      R14 = 0x0;
      DM(252, I1) = R14;
      R0 = DM(41, I3);
      DM(257, I1) = R0;
      R12 = DM(48, I3);
      R12 = PASS R12;
      IF EQ JUMP (PC, 0xf);             // -> wr_ufsc_else_570_i0.
.GLOBAL b_362_i0.;
b_362_i0.:
      R15 = DM(264, I1);
      R15 = PASS R15;
      IF NE JUMP (PC, 0x8);             // -> wr_ufsc_else_570_i0.
.GLOBAL b_363_i0.;
b_363_i0.:
      R15 = DM(-31, I1);
      DM(252, I1) = R15;
.GLOBAL wr_ufsc_else_570_i0.;
wr_ufsc_else_570_i0.:
      R14 = DM(32, I1);
      R14 = PASS R14;
      IF EQ JUMP (PC, 0xc);             // -> wr_ufsc_else_572_i0.
.GLOBAL b_364_i0.;
b_364_i0.:
      R12 = DM(-31, I1);
      R1 = DM(-0x6fff0724);
      DM(48, I3) = R12;
      DM(41, I3) = R1;
.GLOBAL wr_ufsc_else_572_i0.;
wr_ufsc_else_572_i0.:
      R15 = DM(41, I3);
      DM(251, I1) = R15;
      R1 = DM(252, I1);
      R1 = PASS R1;
      IF EQ JUMP (PC, 0x12);             // -> wr_ufsc_else_573_i0.
.GLOBAL b_365_i0.;
b_365_i0.:
      R15 = DM(251, I1);
      R14 = DM(257, I1);
      COMP(F14, F15);
      IF NE JUMP (PC, 0x8);             // -> wr_ufsc_else_573_i0.
.GLOBAL b_366_i0.;
b_366_i0.:
      R15 = 0x0;
      DM(252, I1) = R15;
.GLOBAL wr_ufsc_else_573_i0.;
wr_ufsc_else_573_i0.:
      R1 = 0x0;
      R13 = DM(255, I1);
      COMP(F13, F1);
      IF NE JUMP (PC, 0xb15);             // -> wr_ufsc_else_575_i0.
.GLOBAL b_367_i0.;
b_367_i0.:
      R15 = DM(256, I1);
      COMP(F15, F1);
      IF NE JUMP (PC, 0x9c1);             // -> wr_ufsc_else_576_i0.
.GLOBAL wr_ufsc_fi_592_i0.;
wr_ufsc_fi_592_i0.:
      R12 = 0x40;
      R1 = 0x0;
      R15 = DM(-0x6fff07b8);
      DM(32, I1) = R1;
      COMP(R15, R12);
      IF EQ JUMP (PC, 0x7);             // -> wr_ufsc_else_607_i0.
.GLOBAL b_379_i0.;
b_379_i0.:
      R15 = DM(-31, I1);
      DM(32, I1) = R15;
.GLOBAL wr_ufsc_else_607_i0.;
wr_ufsc_else_607_i0.:
      R14 = DM(35, I3);
      DM(255, I1) = R14;
      I12 = 0x82ef33;                        // return address - 1: wr_ufsc_rret_608_i0. - 1
      JUMP (PC, 0x29aa);                   // -> wr_ufsc_rt_lvstep.
.GLOBAL wr_ufsc_rret_608_i0.;
wr_ufsc_rret_608_i0.:
      R14 = DM(256, I1);
      DM(35, I3) = R14;
      R0 = DM(32, I1);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x38);             // -> wr_ufsc_else_609_i0.
.GLOBAL b_380_i0.;
b_380_i0.:
      R1 = DM(-0x6fff07b8);
      R0 = 0x410a4d3c;
      R15 = 0x3c820821;
      R13 = 0x0;
      F1 = FLOAT R1 BY R13;
      R13 = 0x42800000;
      F1 = F1 - F13;
      F15 = F15 * F1;
      R15 = R15 AND R6, DM(-25, I1) = R15;
      F0 = F0 * F15;
      I12 = 0x82ef5a;                        // return address - 1: wr_ufsc_ret_610_i0. - 1
      JUMP (PC, 0x383f);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_610_i0.;
wr_ufsc_ret_610_i0.:
      R12 = 0x40a00000;
      F0 = F12 * F0, R15 = DM(-25, I1);
      R13 = 0x0;
      COMP(F15, F13), DM(-27, I1) = R0;
      IF LE JUMP (PC, 0xbf9);             // -> wr_ufsc_else_611_i0.
.GLOBAL b_381_i0.;
b_381_i0.:
      R1 = DM(-27, I1);
      R0 = DM(2, I1);
      F1 = F1 * F0;
      DM(42, I3) = R1;
.GLOBAL wr_ufsc_fi_612_i0.;
wr_ufsc_fi_612_i0.:
      R14 = DM(-31, I1);
      DM(49, I3) = R14;
.GLOBAL wr_ufsc_else_609_i0.;
wr_ufsc_else_609_i0.:
      R14 = DM(42, I3);
      DM(251, I1) = R14;
      R1 = 0x0;
      R12 = DM(255, I1);
      COMP(F12, F1);
      IF NE JUMP (PC, 0xc13);             // -> wr_ufsc_else_613_i0.
.GLOBAL b_382_i0.;
b_382_i0.:
      R0 = DM(256, I1);
      COMP(F0, F1);
      IF NE JUMP (PC, 0xbe7);             // -> wr_ufsc_else_614_i0.
.GLOBAL b_383_i0.;
b_383_i0.:
      DM(26, I3) = R1;
.GLOBAL wr_ufsc_fi_622_i0.;
wr_ufsc_fi_622_i0.:
      R0 = 0x0;
      R13 = DM(-0x6fff07bc);
      DM(32, I1) = R0;
      R13 = PASS R13;
      IF LE JUMP (PC, 0x7);             // -> wr_ufsc_else_629_i0.
.GLOBAL b_390_i0.;
b_390_i0.:
      R13 = DM(-31, I1);
      DM(32, I1) = R13;
.GLOBAL wr_ufsc_else_629_i0.;
wr_ufsc_else_629_i0.:
      R13 = DM(36, I3);
      DM(255, I1) = R13;
      I12 = 0x82efa4;                        // return address - 1: wr_ufsc_rret_630_i0. - 1
      JUMP (PC, 0x2939);                   // -> wr_ufsc_rt_lvstep.
.GLOBAL wr_ufsc_rret_630_i0.;
wr_ufsc_rret_630_i0.:
      R1 = DM(256, I1);
      R14 = DM(32, I1);
      DM(36, I3) = R1;
      R14 = PASS R14;
      IF EQ JUMP (PC, 0xc);             // -> wr_ufsc_else_631_i0.
.GLOBAL b_391_i0.;
b_391_i0.:
      R12 = DM(-0x6fff07bc);
      DM(43, I3) = R12;
      R14 = DM(-31, I1);
      DM(50, I3) = R14;
.GLOBAL wr_ufsc_else_631_i0.;
wr_ufsc_else_631_i0.:
      R12 = DM(43, I3);
      DM(251, I1) = R12;
      R14 = DM(255, I1);
      R1 = 0x0;
      COMP(F14, F1);
      IF NE JUMP (PC, 0xc18);             // -> wr_ufsc_else_632_i0.
.GLOBAL b_392_i0.;
b_392_i0.:
      R14 = DM(256, I1);
      COMP(F14, F1);
      IF NE JUMP (PC, 0xbec);             // -> wr_ufsc_else_633_i0.
.GLOBAL b_393_i0.;
b_393_i0.:
      DM(27, I3) = R1;
      DM(856, I3) = R1;
.GLOBAL wr_ufsc_fi_641_i0.;
wr_ufsc_fi_641_i0.:
      R14 = 0x0;
      R12 = DM(-0x6fff0788);
      DM(32, I1) = R14;
      R12 = PASS R12;
      IF LE JUMP (PC, 0x7);             // -> wr_ufsc_else_648_i0.
.GLOBAL b_400_i0.;
b_400_i0.:
      R0 = DM(-31, I1);
      DM(32, I1) = R0;
.GLOBAL wr_ufsc_else_648_i0.;
wr_ufsc_else_648_i0.:
      R14 = DM(37, I3);
      DM(255, I1) = R14;
      I12 = 0x82efec;                        // return address - 1: wr_ufsc_rret_649_i0. - 1
      JUMP (PC, 0x28f1);                   // -> wr_ufsc_rt_lvstep.
.GLOBAL wr_ufsc_rret_649_i0.;
wr_ufsc_rret_649_i0.:
      R12 = DM(256, I1);
      R0 = DM(32, I1);
      R0 = PASS R0;
      DM(37, I3) = R12;
      IF EQ JUMP (PC, 0xc);             // -> wr_ufsc_else_650_i0.
.GLOBAL b_401_i0.;
b_401_i0.:
      R0 = DM(-0x6fff0720);
      DM(44, I3) = R0;
      R12 = DM(-31, I1);
      DM(51, I3) = R12;
.GLOBAL wr_ufsc_else_650_i0.;
wr_ufsc_else_650_i0.:
      R0 = DM(44, I3);
      R1 = 0x0;
      R15 = DM(255, I1);
      COMP(F15, F1);
      DM(251, I1) = R0;
      IF NE JUMP (PC, 0xc1a);             // -> wr_ufsc_else_651_i0.
.GLOBAL b_402_i0.;
b_402_i0.:
      R14 = DM(256, I1);
      COMP(F14, F1);
      IF NE JUMP (PC, 0xbee);             // -> wr_ufsc_else_652_i0.
.GLOBAL b_403_i0.;
b_403_i0.:
      DM(28, I3) = R1;
.GLOBAL wr_ufsc_fi_660_i0.;
wr_ufsc_fi_660_i0.:
      R13 = 0x0;
      DM(32, I1) = R13;
      R15 = DM(-0x6fff07ac);
      R15 = PASS R15;
      IF LE JUMP (PC, 0x7);             // -> wr_ufsc_else_667_i0.
.GLOBAL b_410_i0.;
b_410_i0.:
      R12 = DM(-31, I1);
      DM(32, I1) = R12;
.GLOBAL wr_ufsc_else_667_i0.;
wr_ufsc_else_667_i0.:
      R13 = DM(38, I3);
      DM(255, I1) = R13;
      I12 = 0x82f031;                        // return address - 1: wr_ufsc_rret_668_i0. - 1
      JUMP (PC, 0x28ac);                   // -> wr_ufsc_rt_lvstep.
.GLOBAL wr_ufsc_rret_668_i0.;
wr_ufsc_rret_668_i0.:
      R13 = DM(256, I1);
      DM(38, I3) = R13;
      R15 = 0x0;
      DM(252, I1) = R15;
      R0 = DM(45, I3);
      DM(257, I1) = R0;
      R12 = DM(52, I3);
      R12 = PASS R12;
      IF EQ JUMP (PC, 0xf);             // -> wr_ufsc_else_669_i0.
.GLOBAL b_411_i0.;
b_411_i0.:
      R0 = DM(264, I1);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x8);             // -> wr_ufsc_else_669_i0.
.GLOBAL b_412_i0.;
b_412_i0.:
      R14 = DM(-31, I1);
      DM(252, I1) = R14;
.GLOBAL wr_ufsc_else_669_i0.;
wr_ufsc_else_669_i0.:
      R15 = DM(32, I1);
      R15 = PASS R15;
      IF EQ JUMP (PC, 0xc);             // -> wr_ufsc_else_671_i0.
.GLOBAL b_413_i0.;
b_413_i0.:
      R13 = DM(-0x6fff071c);
      R14 = DM(-31, I1);
      DM(45, I3) = R13;
      DM(52, I3) = R14;
.GLOBAL wr_ufsc_else_671_i0.;
wr_ufsc_else_671_i0.:
      R14 = DM(252, I1);
      R15 = DM(45, I3);
      DM(251, I1) = R15;
      R14 = PASS R14;
      IF EQ JUMP (PC, 0x12);             // -> wr_ufsc_else_672_i0.
.GLOBAL b_414_i0.;
b_414_i0.:
      R13 = DM(257, I1);
      R15 = DM(251, I1);
      COMP(F13, F15);
      IF NE JUMP (PC, 0x8);             // -> wr_ufsc_else_672_i0.
.GLOBAL b_415_i0.;
b_415_i0.:
      R1 = 0x0;
      DM(252, I1) = R1;
.GLOBAL wr_ufsc_else_672_i0.;
wr_ufsc_else_672_i0.:
      R15 = DM(255, I1);
      R1 = 0x0;
      COMP(F15, F1);
      IF NE JUMP (PC, 0xc4b);             // -> wr_ufsc_else_674_i0.
.GLOBAL b_416_i0.;
b_416_i0.:
      R0 = DM(256, I1);
      COMP(F0, F1);
      IF NE JUMP (PC, 0xbc1);             // -> wr_ufsc_else_675_i0.
.GLOBAL wr_ufsc_fi_688_i0.;
wr_ufsc_fi_688_i0.:
      R12 = DM(-0x6fff07a4);
      R12 = PASS R12;
      R14 = 0x0;
      DM(32, I1) = R14;
      IF LE JUMP (PC, 0x7);             // -> wr_ufsc_else_700_i0.
.GLOBAL b_428_i0.;
b_428_i0.:
      R0 = DM(-31, I1);
      DM(32, I1) = R0;
.GLOBAL wr_ufsc_else_700_i0.;
wr_ufsc_else_700_i0.:
      R15 = DM(39, I3);
      DM(255, I1) = R15;
      I12 = 0x82f0a6;                        // return address - 1: wr_ufsc_rret_701_i0. - 1
      JUMP (PC, 0x2837);                   // -> wr_ufsc_rt_lvstep.
.GLOBAL wr_ufsc_rret_701_i0.;
wr_ufsc_rret_701_i0.:
      R14 = DM(256, I1);
      DM(39, I3) = R14;
      R14 = 0x0;
      DM(252, I1) = R14;
      R15 = DM(46, I3);
      DM(257, I1) = R15;
      R12 = DM(53, I3);
      R12 = PASS R12;
      IF EQ JUMP (PC, 0xf);             // -> wr_ufsc_else_702_i0.
.GLOBAL b_429_i0.;
b_429_i0.:
      R13 = DM(264, I1);
      R13 = PASS R13;
      IF NE JUMP (PC, 0x8);             // -> wr_ufsc_else_702_i0.
.GLOBAL b_430_i0.;
b_430_i0.:
      R0 = DM(-31, I1);
      DM(252, I1) = R0;
.GLOBAL wr_ufsc_else_702_i0.;
wr_ufsc_else_702_i0.:
      R12 = DM(32, I1);
      R12 = PASS R12;
      IF EQ JUMP (PC, 0xc);             // -> wr_ufsc_else_704_i0.
.GLOBAL b_431_i0.;
b_431_i0.:
      R1 = DM(-0x6fff0718);
      DM(46, I3) = R1;
      R12 = DM(-31, I1);
      DM(53, I3) = R12;
.GLOBAL wr_ufsc_else_704_i0.;
wr_ufsc_else_704_i0.:
      R15 = DM(46, I3);
      R0 = DM(252, I1);
      DM(251, I1) = R15;
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x12);             // -> wr_ufsc_else_705_i0.
.GLOBAL b_432_i0.;
b_432_i0.:
      R15 = DM(257, I1);
      R1 = DM(251, I1);
      COMP(F15, F1);
      IF NE JUMP (PC, 0x8);             // -> wr_ufsc_else_705_i0.
.GLOBAL b_433_i0.;
b_433_i0.:
      R15 = 0x0;
      DM(252, I1) = R15;
.GLOBAL wr_ufsc_else_705_i0.;
wr_ufsc_else_705_i0.:
      R15 = DM(255, I1);
      R1 = 0x0;
      COMP(F15, F1);
      IF NE JUMP (PC, 0xce0);             // -> wr_ufsc_else_707_i0.
.GLOBAL b_434_i0.;
b_434_i0.:
      R0 = DM(256, I1);
      COMP(F0, F1);
      IF NE JUMP (PC, 0xc52);             // -> wr_ufsc_else_708_i0.
.GLOBAL wr_ufsc_fi_721_i0.;
wr_ufsc_fi_721_i0.:
      R14 = DM(-0x6fff07a8);
      R14 = PASS R14;
      R13 = 0x0;
      DM(32, I1) = R13;
      IF LE JUMP (PC, 0x7);             // -> wr_ufsc_else_733_i0.
.GLOBAL b_446_i0.;
b_446_i0.:
      R1 = DM(-31, I1);
      DM(32, I1) = R1;
.GLOBAL wr_ufsc_else_733_i0.;
wr_ufsc_else_733_i0.:
      R0 = DM(40, I3);
      DM(255, I1) = R0;
      I12 = 0x82f11b;                        // return address - 1: wr_ufsc_rret_734_i0. - 1
      JUMP (PC, 0x27c2);                   // -> wr_ufsc_rt_lvstep.
.GLOBAL wr_ufsc_rret_734_i0.;
wr_ufsc_rret_734_i0.:
      R9 = DM(256, I1);
      DM(40, I3) = R9;
      R4 = 0x0;
      DM(252, I1) = R4;
      R12 = DM(47, I3);
      DM(257, I1) = R12;
      R4 = DM(54, I3);
      R4 = PASS R4;
      IF EQ JUMP (PC, 0xf);             // -> wr_ufsc_else_735_i0.
.GLOBAL b_447_i0.;
b_447_i0.:
      R1 = DM(264, I1);
      R1 = PASS R1;
      IF NE JUMP (PC, 0x8);             // -> wr_ufsc_else_735_i0.
.GLOBAL b_448_i0.;
b_448_i0.:
      R4 = DM(-31, I1);
      DM(252, I1) = R4;
.GLOBAL wr_ufsc_else_735_i0.;
wr_ufsc_else_735_i0.:
      R12 = DM(32, I1);
      R12 = PASS R12;
      IF EQ JUMP (PC, 0xc);             // -> wr_ufsc_else_737_i0.
.GLOBAL b_449_i0.;
b_449_i0.:
      R12 = DM(-0x6fff072c);
      R7 = DM(-31, I1);
      DM(47, I3) = R12;
      DM(54, I3) = R7;
.GLOBAL wr_ufsc_else_737_i0.;
wr_ufsc_else_737_i0.:
      R0 = DM(47, I3);
      R14 = DM(252, I1);
      DM(251, I1) = R0;
      R14 = PASS R14;
      IF EQ JUMP (PC, 0x12);             // -> wr_ufsc_else_738_i0.
.GLOBAL b_450_i0.;
b_450_i0.:
      R12 = DM(251, I1);
      R7 = DM(257, I1);
      COMP(F7, F12);
      IF NE JUMP (PC, 0x8);             // -> wr_ufsc_else_738_i0.
.GLOBAL b_451_i0.;
b_451_i0.:
      R14 = 0x0;
      DM(252, I1) = R14;
.GLOBAL wr_ufsc_else_738_i0.;
wr_ufsc_else_738_i0.:
      R12 = DM(12, I3);
      DM(-25, I1) = R12;
      I2 = -0x6efffd94;
      R4 = DM(3, I1);
      R7 = DM(-25, I1);
      R9 = DM(263, I1);
      R15 = 0x20;
      DM(4, I1) = R15;
      LCNTR = R4, DO wr_ufsc_loop_740_i0_e27. UNTIL LCE;
.GLOBAL wr_ufsc_loop_740_i0.;
wr_ufsc_loop_740_i0.:
      F1 = F7 * F9, DM(-32, I2) = R7;
      F7 = F1 * F9, R14 = DM(I2, M6);
      DM(-32, I2) = R1;
.GLOBAL wr_ufsc_loop_740_i0_e27.;
wr_ufsc_loop_740_i0_e27.:
      R1 = DM(I2, M6);
.GLOBAL wr_ufsc_loop_740_i0_z.;
wr_ufsc_loop_740_i0_z.:
      DM(12, I3) = R7;
      R0 = DM(-17, I1);
      R14 = R7 AND R0, R15 = DM(-15, I1);
      R1 = 0x0;
      R12 = PASS R7;
      COMP(F14, F15), DM(-25, I1) = R7;
      IF LT R12 = PASS R1;
      DM(12, I3) = R12;
      R0 = DM(255, I1);
      R4 = PASS R1;
      COMP(F0, F4);
      IF NE JUMP (PC, 0xd16);             // -> wr_ufsc_else_742_i0.
.GLOBAL b_453_i0.;
b_453_i0.:
      R13 = DM(256, I1);
      COMP(F13, F1);
      IF NE JUMP (PC, 0xcb9);             // -> wr_ufsc_else_743_i0.
.GLOBAL wr_ufsc_fi_753_i0.;
wr_ufsc_fi_753_i0.:
      I0 = -0x6efffd94;
      R7 = 0x20;
      DM(4, I1) = R7;
      R4 = DM(-32, I1);
      R9 = 0x3cbef4a9;
      R10 = 0x3e034835;
      LCNTR = R7, DO wr_ufsc_loop_762_i0_e28. UNTIL LCE;
.GLOBAL wr_ufsc_loop_762_i0.;
wr_ufsc_loop_762_i0.:
      R1 = DM(32, I0);
      R15 = 0x3fc00000;
      F15 = F1 * F15, R1 = DM(-26, I1);
      R12 = -0x3f60f5c3;
      F8 = MAX(F15, F12), R12 = DM(-30, I1);
      R13 = 0x409f0a3d;
      F14 = MIN(F8, F13);
      F0 = F14 * F14;
      R8 = 0x395943e2;
      F8 = F8 * F0;
      F8 = F8 + F9;
      F8 = F8 * F0;
      R13 = 0x3eec4ec5;
      F8 = F8 + F13;
      F8 = F8 * F0;
      F8 = F8 + F4;
      R1 = R1 - R8;
      F15 = F8 * F1;
      F15 = F12 - F15;
      F1 = F1 * F15;
      R15 = 0x36f84d94;
      F15 = F15 * F0;
      R13 = 0x3b375147;
      F13 = F13 + F15;
      F13 = F13 * F0;
      F13 = F13 + F10;
      F13 = F13 * F0;
      F13 = F13 + F4;
      F13 = F13 * F14;
      F15 = F8 * F1;
      F14 = F12 - F15;
      F1 = F1 * F14;
      F8 = F8 * F1;
      F12 = F12 - F8;
      F1 = F1 * F12;
      F1 = F1 * F13;
      R13 = 0x3f2aaaab;
      F13 = F13 * F1;
      DM(32, I0) = R13;
.GLOBAL wr_ufsc_loop_762_i0_e28.;
wr_ufsc_loop_762_i0_e28.:
      R12 = DM(I0, M6);
.GLOBAL wr_ufsc_else_565_i0.;
wr_ufsc_else_565_i0.:
      R9 = DM(31, I3);
      R9 = PASS R9;
      IF EQ JUMP (PC, 0x41);             // -> wr_ufsc_else_277.
.GLOBAL b_191.;
b_191.:
      R14 = DM(32, I3);
      R14 = PASS R14;
      IF EQ JUMP (PC, 0x3b);             // -> wr_ufsc_else_277.
.GLOBAL b_192.;
b_192.:
      R4 = DM(33, I3);
      I0 = -0x6efffd94;
      R8 = 0x3f7fe092;
      R7 = DM(3, I1);
      LCNTR = R7, DO wr_ufsc_loop_279_e29. UNTIL LCE;
.GLOBAL wr_ufsc_loop_279.;
wr_ufsc_loop_279.:
      F4 = F4 * F8;
      R1 = DM(32, I0);
      F1 = F1 * F4;
      DM(32, I0) = R1;
      F4 = F4 * F8, R14 = DM(I0, M6);
      R1 = DM(32, I0);
      F1 = F1 * F4;
      DM(32, I0) = R1;
.GLOBAL wr_ufsc_loop_279_e29.;
wr_ufsc_loop_279_e29.:
      R15 = DM(I0, M6);
.GLOBAL wr_ufsc_loop_279_x1110.;
wr_ufsc_loop_279_x1110.:
      DM(33, I3) = R4;
      R9 = 0x38d1b717;
      COMP(F4, F9), DM(-5, I1) = R4;
      IF GE JUMP (PC, 0x8);             // -> wr_ufsc_else_277.
.GLOBAL b_194.;
b_194.:
      R0 = DM(-31, I1);
      DM(-0x6fff0704) = R0;
.GLOBAL wr_ufsc_else_277.;
wr_ufsc_else_277.:
      R12 = DM(972, I3);
      R12 = PASS R12;
      IF EQ JUMP (PC, 0xc90);             // -> wr_ufsc_else_281.
.GLOBAL b_195.;
b_195.:
      R4 = DM(3, I1);
      R7 = DM(-32, I1);
      I0 = -0x6efffd94;
      LCNTR = R4, DO wr_ufsc_loop_282_e30. UNTIL LCE;
.GLOBAL wr_ufsc_loop_282.;
wr_ufsc_loop_282.:
      R14 = DM(96, I0);
      F1 = F7 - F14;
      R9 = DM(971, I3);
      F1 = F1 * F9;
      DM(32, I0) = R1;
      R15 = DM(I0, M6);
      R12 = DM(96, I0);
      R1 = DM(971, I3);
      F14 = F7 - F12;
      F1 = F1 * F14;
      DM(32, I0) = R1;
.GLOBAL wr_ufsc_loop_282_e30.;
wr_ufsc_loop_282_e30.:
      R0 = DM(I0, M6);
.GLOBAL b_196.;
b_196.:
      R12 = DM(-31, I1);
      R4 = DM(973, I3);
      R4 = R12 + R4, R8 = DM(-30, I1);
      DM(973, I3) = R4;
      COMP(R4, R8);
      IF LT JUMP (PC, 0x6);             // -> wr_ufsc_fi_284.
.GLOBAL b_197.;
b_197.:
      DM(-0x6fff0704) = R12;
.GLOBAL wr_ufsc_fi_284.;
wr_ufsc_fi_284.:
      R13 = DM(7, I3);
      R0 = DM(-31, I1);
      R8 = R13 + R0, R12 = DM(23, I1);
      R0 = DM(186, I1);
      DM(971, I3) = R0;
      R13 = 0x15c;
      R13 = R13 + R12, DM(7, I3) = R8;
      I4 = R13;
      R12 = DM(1, I4);
      R0 = DM(-31, I1);
      R0 = MAX(R12, R0), R7 = DM(-17, I1);
      R12 = 0x30;
      R12 = R12 + R13;
      R1 = 0x18;
      R0 = MIN(R0, R1), DM(-13, I1) = R12;
      DM(20, I1) = R0;
      DM(37, I1) = R13;
      R14 = DM(-13, I1);
      R15 = DM(20, I1);
      R9 = -0x6efffb94;
      R10 = 0x0;
      R4 = PASS R10;
      LCNTR = R15, DO wr_ufsc_vloop_285_e31. UNTIL LCE;
.GLOBAL wr_ufsc_vloop_285.;
wr_ufsc_vloop_285.:
      I0 = R14;
      R0 = DM(4, I0);
      R0 = R0 AND R7, R1 = DM(5, I0);
      R0 = MAX(R4, R0), R13 = DM(-7, I1);
      R14 = R13 + R14, R12 = DM(-31, I1);
      R1 = R1 AND R7, R13 = DM(8, I1);
      R9 = R9 + R13;
      R4 = MAX(R0, R1);
.GLOBAL wr_ufsc_vloop_285_e31.;
wr_ufsc_vloop_285_e31.:
      R10 = R10 + R12;
.GLOBAL wr_ufsc_vloop_285_x1121.;
wr_ufsc_vloop_285_x1121.:
      R15 = DM(24, I3);
      R14 = 0x9;
      COMP(R15, R14), DM(-8, I1) = R10;
      DM(-2, I1) = R4;
      IF EQ JUMP (PC, 0x46);             // -> wr_ufsc_else_286.
.GLOBAL b_199.;
b_199.:
      R12 = DM(23, I1);
      R0 = 0x54c;
      R13 = R12 + R0, R1 = DM(-31, I1);
      R12 = 0x18;
      R0 = 0x30;
      R9 = -0x6efffb94;
      R10 = 0x0;
      DM(37, I1) = R13;
      I4 = R13;
      R13 = R13 + R0;
      R0 = DM(1, I4);
      R13 = MAX(R0, R1), DM(-13, I1) = R13;
      R1 = MIN(R13, R12), R14 = DM(-13, I1);
      DM(20, I1) = R1;
      R15 = DM(20, I1);
      LCNTR = R15, DO wr_ufsc_vloop_287_e32. UNTIL LCE;
.GLOBAL wr_ufsc_vloop_287.;
wr_ufsc_vloop_287.:
      I0 = R14;
      R13 = DM(4, I0);
      R13 = R13 AND R7, R0 = DM(5, I0);
      R13 = MAX(R4, R13), R12 = DM(-31, I1);
      R0 = R0 AND R7, R1 = DM(-7, I1);
      R14 = R14 + R1;
      R4 = MAX(R13, R0), R1 = DM(8, I1);
      R9 = R9 + R1;
.GLOBAL wr_ufsc_vloop_287_e32.;
wr_ufsc_vloop_287_e32.:
      R10 = R10 + R12;
.GLOBAL wr_ufsc_vloop_287_x1122.;
wr_ufsc_vloop_287_x1122.:
      DM(-2, I1) = R4;
      DM(-8, I1) = R10;
.GLOBAL wr_ufsc_else_286.;
wr_ufsc_else_286.:
      R0 = DM(-2, I1);
      R13 = 0x0;
      DM(32, I1) = R13;
      R15 = 0x447a0000;
      COMP(R0, R15);
      IF LE JUMP (PC, 0xa0);             // -> wr_ufsc_else_288.
.GLOBAL b_200.;
b_200.:
      R1 = 0x7f800000;
      COMP(R0, R1);
      IF GE JUMP (PC, 0xba6);             // -> wr_ufsc_else_289.
.GLOBAL b_201.;
b_201.:
      I12 = 0x82f375;                        // return address - 1: wr_ufsc_ret_290. - 1
      JUMP (PC, 0x34a1);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_290.;
wr_ufsc_ret_290.:
      R10 = 0x447a0000;
      F13 = F10 * F0, R11 = DM(23, I1);
      DM(-5, I1) = R13;
      R15 = 0x15c;
      R13 = R15 + R11, R12 = DM(-31, I1);
      I0 = R13;
      R10 = DM(1, I0);
      R0 = MAX(R10, R12), R6 = DM(-31, I1);
      R12 = 0x18;
      R14 = MIN(R0, R12), R7 = DM(8, I1);
      DM(20, I1) = R14;
      R15 = 0x30;
      R11 = R15 + R13, R5 = DM(20, I1);
      DM(-13, I1) = R11;
      R2 = -0x6efffb94;
      R4 = DM(-13, I1);
      R3 = 0x0;
      R8 = DM(-7, I1);
      R9 = DM(-5, I1);
      LCNTR = R5, DO wr_ufsc_vloop_291_e33. UNTIL LCE;
.GLOBAL wr_ufsc_vloop_291.;
wr_ufsc_vloop_291.:
      I0 = R4;
      R4 = R8 + R4, R13 = DM(4, I0);
      F13 = F13 * F9, R14 = DM(5, I0);
      F1 = F14 * F9, DM(4, I0) = R13;
      DM(5, I0) = R1;
      R12 = PASS R6;
      R3 = R12 + R3;
      R10 = PASS R2;
.GLOBAL wr_ufsc_vloop_291_e33.;
wr_ufsc_vloop_291_e33.:
      R2 = R10 + R7;
.GLOBAL b_202.;
b_202.:
      R4 = DM(24, I3);
      R15 = 0x9;
      COMP(R4, R15);
      IF EQ JUMP (PC, 0x3e);             // -> wr_ufsc_else_292.
.GLOBAL b_203.;
b_203.:
      R12 = DM(23, I1);
      R15 = 0x30;
      R0 = 0x54c;
      R12 = R12 + R0;
      I0 = R12;
      R14 = R15 + R12, R15 = DM(1, I0);
      R3 = 0x0;
      R10 = 0x18;
      R0 = MAX(R15, R6), DM(-13, I1) = R14;
      R13 = MIN(R0, R10), R4 = DM(-13, I1);
      DM(20, I1) = R13;
      R5 = DM(20, I1);
      R2 = -0x6efffb94;
      LCNTR = R5, DO wr_ufsc_vloop_293_e34. UNTIL LCE;
.GLOBAL wr_ufsc_vloop_293.;
wr_ufsc_vloop_293.:
      I0 = R4;
      R14 = DM(4, I0);
      F14 = F14 * F9, R10 = DM(5, I0);
      F10 = F10 * F9, DM(4, I0) = R14;
      R4 = R8 + R4, DM(5, I0) = R10;
      R12 = PASS R6;
      R3 = R12 + R3;
      R10 = PASS R2;
.GLOBAL wr_ufsc_vloop_293_e34.;
wr_ufsc_vloop_293_e34.:
      R2 = R10 + R7;
.GLOBAL wr_ufsc_else_292.;
wr_ufsc_else_292.:
      DM(31, I3) = R12;
.GLOBAL wr_ufsc_else_288.;
wr_ufsc_else_288.:
      I0 = -0x6efffd94;
      R4 = 0xff;
      R5 = DM(32, I1);
      R2 = DM(3, I1);
      R3 = PASS R12;
      LCNTR = R2, DO wr_ufsc_loop_296_e35. UNTIL LCE;
.GLOBAL wr_ufsc_loop_296.;
wr_ufsc_loop_296.:
      R1 = DM(32, I0);
      R14 = LSHIFT R1 BY -23;
      R11 = R14 AND R4, R8 = DM(I0, M6);
      R12 = DM(32, I0);
      COMP(R11, R4);
      IF EQ R5 = PASS R3;
      R6 = LSHIFT R12 BY -23;
      R6 = R6 AND R4, R13 = DM(I0, M6);
      COMP(R6, R4);
.GLOBAL wr_ufsc_loop_296_e35.;
wr_ufsc_loop_296_e35.:
      IF EQ R5 = PASS R3;
.GLOBAL b_206.;
b_206.:
      R5 = PASS R5;
      IF EQ JUMP (PC, 0x1b);             // -> wr_ufsc_else_298.
.GLOBAL b_207.;
b_207.:
      R13 = DM(972, I3);
      R13 = PASS R13;
      IF NE JUMP (PC, 0xae6);             // -> wr_ufsc_else_299.
.GLOBAL b_208.;
b_208.:
      I0 = -0x6efffd14;
      R5 = 0x0;
      DM(0, I3) = R5;
      R10 = PASS R2;
      LCNTR = R10, DO wr_ufsc_loop_300_e36. UNTIL LCE;
.GLOBAL wr_ufsc_loop_300.;
wr_ufsc_loop_300.:
      DM(I0, M6) = R5;
.GLOBAL wr_ufsc_loop_300_e36.;
wr_ufsc_loop_300_e36.:
      DM(I0, M6) = R5;
.GLOBAL wr_ufsc_else_298.;
wr_ufsc_else_298.:
      R5 = DM(-0x6fff0704);
      R5 = PASS R5;
      IF EQ JUMP (PC, 0xe);             // -> wr_ufsc_else_303.
.GLOBAL b_210.;
b_210.:
      R6 = DM(972, I3);
      R6 = PASS R6;
      IF NE JUMP (PC, 0x7);             // -> wr_ufsc_else_303.
.GLOBAL b_211.;
b_211.:
      R3 = 0x0;
      DM(0, I3) = R3;
.GLOBAL wr_ufsc_else_303.;
wr_ufsc_else_303.:
      R15 = DM(371, I1);
      I12 = R15;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_else_143.;
wr_ufsc_else_143.:
      R15 = -0x6efffd14;
      DM(38, I1) = R15;
      R10 = -0x6efffe94;
      DM(35, I1) = R10;
      I12 = 0x82f475;                        // return address - 1: wr_ufsc_rret_145. - 1
      JUMP (PC, 0x12f6);                   // -> wr_ufsc_rt_exc_block.
.GLOBAL wr_ufsc_rret_145.;
wr_ufsc_rret_145.:
      R15 = DM(1, I0);
      R15 = PASS R15;
      IF NE JUMP (PC, -0x10ac);             // -> wr_ufsc_fi_144.
.GLOBAL b_114.;
b_114.:
      R1 = DM(-31, I1);
      R5 = DM(-0x6fff0778);
      DM(53, I1) = R1;
      I0 = -0x6efffd94;
      I2 = -0x6efffe14;
      R10 = DM(3, I1);
      LCNTR = R10, DO wr_ufsc_loop_147_e37. UNTIL LCE;
.GLOBAL wr_ufsc_loop_147.;
wr_ufsc_loop_147.:
      R1 = DM(I2, M6);
      F1 = F1 * F5, R13 = DM(0, I0);
      F1 = F1 + F13;
      DM(I0, M6) = R1;
      R1 = DM(I2, M6);
      F7 = F1 * F5, R12 = DM(0, I0);
      F6 = F12 + F7;
.GLOBAL wr_ufsc_loop_147_e37.;
wr_ufsc_loop_147_e37.:
      DM(I0, M6) = R6;
.GLOBAL wr_ufsc_loop_147_z.;
wr_ufsc_loop_147_z.:
      R10 = 0x0;
      JUMP (PC, -0x10db);                   // -> wr_ufsc_fi_144.
.GLOBAL wr_ufsc_else_148.;
wr_ufsc_else_148.:
      R1 = -0x6efffe14;
      DM(35, I1) = R1;
      R14 = -0x6efffc94;
      DM(38, I1) = R14;
      I12 = 0x82f4ba;                        // return address - 1: wr_ufsc_rret_150. - 1
      JUMP (PC, 0x12b1);                   // -> wr_ufsc_rt_exc_block.
.GLOBAL wr_ufsc_rret_150.;
wr_ufsc_rret_150.:
      R12 = DM(1, I0);
      R12 = PASS R12;
      IF NE JUMP (PC, -0x10de);             // -> wr_ufsc_fi_149.
.GLOBAL b_116.;
b_116.:
      R6 = DM(-31, I1);
      R10 = DM(3, I1);
      DM(53, I1) = R6;
      I2 = -0x6efffd94;
      R5 = DM(-0x6fff0774);
      I5 = -0x6efffe14;
.GLOBAL wr_ufsc_loop_152.;
wr_ufsc_loop_152.:
      R1 = DM(I5, M6);
      F15 = F1 * F5, R0 = DM(0, I2);
      F15 = F15 + F0;
      DM(I2, M6) = R15;
      R1 = DM(I5, M6);
      F7 = F1 * F5, R14 = DM(0, I2);
      F6 = F14 + F7;
      R10 = R10 - 1;
      DM(I2, M6) = R6;
      IF NE JUMP (PC, -0xe);             // -> wr_ufsc_loop_152.
.GLOBAL wr_ufsc_loop_152_z.;
wr_ufsc_loop_152_z.:
      R10 = 0x0;
      JUMP (PC, -0x1103);                   // -> wr_ufsc_fi_149.
.GLOBAL wr_ufsc_else_166.;
wr_ufsc_else_166.:
      R14 = DM(-0x6fff0728);
      R15 = DM(18, I3);
      R0 = DM(18, I3);
      F14 = F14 - F15, DM(-25, I1) = R0;
      R0 = 0x3e800000;
      F14 = F14 * F0, R12 = DM(18, I3);
      F12 = F12 + F14, R13 = DM(9, I1);
      COMP(F12, F13), DM(18, I3) = R12;
      IF GE JUMP (PC, 0x7);             // -> wr_ufsc_else_169.
.GLOBAL b_126.;
b_126.:
      R15 = 0x0;
      DM(18, I3) = R15;
.GLOBAL wr_ufsc_else_169.;
wr_ufsc_else_169.:
      R12 = DM(-25, I1);
      R1 = DM(18, I3);
      COMP(F12, F1);
      IF EQ JUMP (PC, -0xfcd);             // -> wr_ufsc_fi_168.
.GLOBAL b_127.;
b_127.:
      R15 = DM(-31, I1);
      DM(-0x6fff0768) = R15;
      JUMP (PC, -0xfd5);                   // -> wr_ufsc_fi_168.
.GLOBAL wr_ufsc_else_493_i0.;
wr_ufsc_else_493_i0.:
      R1 = DM(-16, I1);
      R9 = DM(-64, I5);
      R7 = 0x3f19999a;
      F1 = F1 * F7, R3 = DM(-17, I1);
      F9 = F9 - F1, R8 = DM(-32, I1);
      R3 = R9 AND R3, DM(-25, I1) = R9;
      R4 = 0x3f666666;
      F13 = F3 * F4, R7 = DM(-25, I1);
      F8 = F8 - F13;
      R1 = DM(376, I1);
      F3 = MAX(F15, F8);
      F7 = F7 * F3;
      F15 = F7 * F1;
      JUMP (PC, -0xde3);                   // -> wr_ufsc_else_491_i0.
.GLOBAL wr_ufsc_else_499_i0.;
wr_ufsc_else_499_i0.:
      R5 = DM(-16, I1);
      R0 = 0x3f19999a;
      F0 = F5 * F0, R6 = DM(-17, I1);
      R10 = DM(-32, I5);
      F10 = F10 - F0, R9 = DM(-32, I1);
      R6 = R10 AND R6, DM(-25, I1) = R10;
      R0 = 0x3f666666;
      F0 = F6 * F0, R3 = DM(-25, I1);
      F9 = F9 - F0;
      F4 = MAX(F15, F9);
      F3 = F3 * F4;
      R7 = DM(377, I1);
      F15 = F3 * F7;
      JUMP (PC, -0xd97);                   // -> wr_ufsc_else_497_i0.
.GLOBAL wr_ufsc_else_503_i0.;
wr_ufsc_else_503_i0.:
      DM(6, I1) = R15;
      JUMP (PC, -0xd8b);                   // -> wr_ufsc_else_502_i0.
.GLOBAL wr_ufsc_else_506_i0.;
wr_ufsc_else_506_i0.:
      R13 = PASS R13;
      IF NE JUMP (PC, 0x43);             // -> wr_ufsc_else_509_i0.
.GLOBAL b_324_i0.;
b_324_i0.:
      R10 = DM(-13, I1);
      I2 = -0x6efffb94;
      I0 = R10;
      R9 = DM(20, I1);
      R11 = DM(-7, I1);
      R1 = DM(5, I0);
      R0 = DM(4, I0);
      R4 = -0x80000000;
      R2 = DM(I2, M6);
      R8 = PASS R4;
      LCNTR = R9, DO wr_ufsc_loop_510_i0_e38. UNTIL LCE;
.GLOBAL wr_ufsc_loop_510_i0.;
wr_ufsc_loop_510_i0.:
      R10 = R10 + R11, R6 = DM(I2, M6);
      F12 = F6 * F0, R7 = DM(I2, M6);
      I0 = R10;
      F14 = F2 * F1, R6 = DM(I2, M6);
      F13 = F7 * F5, R3 = DM(I2, M6);
      F7 = F1 - F14, R2 = DM(I2, M6);
      F14 = F7 - F12;
      F13 = F14 + F13, R1 = DM(5, I0);
      F14 = F0 + F13, R0 = DM(4, I0);
      F6 = F6 * F13, DM(-6, I0) = R14;
      F8 = F8 + F14, DM(-5, I0) = R13;
.GLOBAL wr_ufsc_loop_510_i0_e38.;
wr_ufsc_loop_510_i0_e38.:
      F4 = F4 + F6;
.GLOBAL wr_ufsc_loop_510_i0_z.;
wr_ufsc_loop_510_i0_z.:
      R9 = 0x0;
      JUMP (PC, -0xd6e);                   // -> wr_ufsc_fi_508_i0.
.GLOBAL wr_ufsc_else_509_i0.;
wr_ufsc_else_509_i0.:
      R11 = DM(-7, I1);
      R9 = DM(20, I1);
      R10 = DM(-13, I1);
      I0 = R10;
      R0 = DM(4, I0);
      I2 = -0x6efffb94;
      R2 = DM(I2, M6);
      R4 = -0x80000000;
      R1 = DM(5, I0);
      R8 = PASS R4;
      LCNTR = R9, DO wr_ufsc_loop_512_i0_e39. UNTIL LCE;
.GLOBAL wr_ufsc_loop_512_i0.;
wr_ufsc_loop_512_i0.:
      F13 = F2 * F1, R7 = DM(I2, M6);
      F14 = F7 * F0, R3 = DM(I2, M6);
      F7 = F1 - F13, R13 = DM(9, I0);
      F12 = F3 * F5, R1 = DM(I2, M6);
      F14 = F7 - F14, R3 = DM(I2, M6);
      F7 = F14 + F12, R2 = DM(I2, M6);
      R10 = R10 + R11;
      F13 = F13 - F3;
      F12 = F0 + F7;
      F13 = F13 * F6;
      I0 = R10;
      F14 = F3 + F13, DM(-6, I0) = R12;
      F13 = F12 * F14, DM(-5, I0) = R7;
      F12 = F1 * F7, F8 = F8 + F13, R0 = DM(4, I0);
.GLOBAL wr_ufsc_loop_512_i0_e39.;
wr_ufsc_loop_512_i0_e39.:
      F4 = F4 + F12, R1 = DM(5, I0);
.GLOBAL wr_ufsc_loop_512_i0_z.;
wr_ufsc_loop_512_i0_z.:
      R9 = 0x0;
      JUMP (PC, -0xdb7);                   // -> wr_ufsc_fi_508_i0.
.GLOBAL wr_ufsc_else_481_i0.;
wr_ufsc_else_481_i0.:
      R10 = DM(3, I1);
      I2 = -0x6efffe94;
      R5 = 0x0;
      LCNTR = R10, DO wr_ufsc_loop_516_i0_e40. UNTIL LCE;
.GLOBAL wr_ufsc_loop_516_i0.;
wr_ufsc_loop_516_i0.:
      DM(I2, M6) = R5;
.GLOBAL wr_ufsc_loop_516_i0_e40.;
wr_ufsc_loop_516_i0_e40.:
      DM(I2, M6) = R5;
      JUMP (PC, -0xd92);                   // -> wr_ufsc_fi_183.
.GLOBAL wr_ufsc_else_181.;
wr_ufsc_else_181.:
      R14 = DM(53, I1);
      DM(52, I1) = R14;
      R13 = -0x6efffe94;
      DM(24, I1) = R13;
      I12 = 0x82e866;                        // return address - 1: wr_ufsc_fi_183. - 1
      JUMP (PC, 0x1a95);                   // -> wr_ufsc_rt_run_body.
.GLOBAL wr_ufsc_else_188.;
wr_ufsc_else_188.:
      R13 = DM(-64, I2);
      R0 = -0x40800000;
      COMP(F13, F1);
      IF LT R4 = PASS R0;
      JUMP (PC, -0xd2d);                   // -> wr_ufsc_fi_189.
.GLOBAL wr_ufsc_else_194.;
wr_ufsc_else_194.:
      I2 = -0x6efffd94;
      R12 = 0x20;
      DM(4, I1) = R12;
      R1 = DM(3, I1);
      LCNTR = R1, DO wr_ufsc_loop_197_e41. UNTIL LCE;
.GLOBAL wr_ufsc_loop_197.;
wr_ufsc_loop_197.:
      R12 = DM(I2, M6);
.GLOBAL wr_ufsc_loop_197_e41.;
wr_ufsc_loop_197_e41.:
      R15 = DM(I2, M6);
      JUMP (PC, -0xcbc);                   // -> wr_ufsc_fi_196.
.GLOBAL wr_ufsc_else_198.;
wr_ufsc_else_198.:
      R1 = DM(12, I1);
      COMP(R0, R1);
      IF NE JUMP (PC, 0x66);             // -> wr_ufsc_else_204.
.GLOBAL b_147.;
b_147.:
      R9 = DM(387, I1);
      R10 = DM(7, I1);
      I0 = -0x6efffd94;
      R4 = DM(-32, I1);
      R7 = 0x20;
      R13 = -0x40800000;
      LCNTR = R7, DO wr_ufsc_loop_205_e42. UNTIL LCE;
.GLOBAL wr_ufsc_loop_205.;
wr_ufsc_loop_205.:
      R15 = DM(-64, I0);
      F12 = MAX(F15, F13), R1 = DM(0, I0);
      F12 = MIN(F12, F4);
      F14 = F4 - F9;
      F14 = F14 * F1;
      F12 = F12 * F9;
      F12 = F12 * F10;
      F12 = F12 + F14;
      DM(0, I0) = R12;
      R1 = DM(I0, M6);
.GLOBAL wr_ufsc_loop_205_e42.;
wr_ufsc_loop_205_e42.:
      R2 = PASS R10;
.GLOBAL wr_ufsc_loop_205_z.;
wr_ufsc_loop_205_z.:
      R1 = PASS R5;
      R7 = PASS R1;
      COMP(F9, F7);
      IF LE JUMP (PC, -0xc8c);             // -> wr_ufsc_fi_203.
.GLOBAL b_149.;
b_149.:
      R9 = DM(52, I1);
      R4 = DM(3, I1);
      R7 = DM(-31, I1);
      I0 = -0x6efffd94;
      LCNTR = R4, DO wr_ufsc_loop_207_e43. UNTIL LCE;
.GLOBAL wr_ufsc_loop_207.;
wr_ufsc_loop_207.:
      R12 = DM(-64, I0);
      COMP(F12, F1);
      IF NE R9 = PASS R7;
      R13 = DM(I0, M6);
      R12 = DM(-64, I0);
      COMP(F12, F1);
      IF NE R9 = PASS R7;
.GLOBAL wr_ufsc_loop_207_e43.;
wr_ufsc_loop_207_e43.:
      R14 = DM(I0, M6);
.GLOBAL wr_ufsc_loop_207_z.;
wr_ufsc_loop_207_z.:
      DM(52, I1) = R9;
      R4 = PASS R1;
      JUMP (PC, -0xcb6);                   // -> wr_ufsc_fi_203.
.GLOBAL wr_ufsc_else_204.;
wr_ufsc_else_204.:
      R15 = DM(-31, I1);
      COMP(R0, R15);
      IF NE JUMP (PC, 0x1b);             // -> wr_ufsc_else_210.
.GLOBAL b_151.;
b_151.:
      R1 = DM(387, I1);
      R13 = DM(94, I3);
      F0 = F1 * F13;
      I12 = 0x82f6a8;                        // return address - 1: wr_ufsc_ret_211. - 1
      JUMP (PC, 0x30f1);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_211.;
wr_ufsc_ret_211.:
      R15 = DM(-0x6fff075c);
      F0 = F0 * F15;
      DM(-0x6fff075c) = R0;
      JUMP (PC, -0xcd4);                   // -> wr_ufsc_fi_203.
.GLOBAL wr_ufsc_else_210.;
wr_ufsc_else_210.:
      R12 = 0x2;
      COMP(R0, R12);
      IF NE JUMP (PC, -0xcda);             // -> wr_ufsc_fi_203.
.GLOBAL b_152.;
b_152.:
      R0 = DM(387, I1);
      R1 = 0x41f00000;
      F0 = F0 * F1, R12 = DM(-32, I1);
      R13 = DM(94, I3);
      R1 = DM(-0x6fff0760);
      F0 = F0 * F13;
      F12 = F12 + F0;
      F12 = F12 * F1;
      DM(-0x6fff0760) = R12;
      JUMP (PC, -0xcf2);                   // -> wr_ufsc_fi_203.
.GLOBAL wr_ufsc_else_232.;
wr_ufsc_else_232.:
      R7 = DM(622, I3);
      R13 = R7 AND R4;
      COMP(F13, F5);
      IF LT R7 = PASS R12;
      DM(622, I3) = R7;
      JUMP (PC, -0xb36);                   // -> wr_ufsc_else_229.
.GLOBAL wr_ufsc_else_239.;
wr_ufsc_else_239.:
      R2 = DM(736, I3);
      R15 = R2 AND R4;
      COMP(F15, F5);
      IF LT R2 = PASS R12;
      DM(736, I3) = R2;
      JUMP (PC, -0xb10);                   // -> wr_ufsc_else_236.
.GLOBAL wr_ufsc_else_251.;
wr_ufsc_else_251.:
      DM(-0x6fff0704) = R12;
      JUMP (PC, -0xa11);                   // -> wr_ufsc_else_243.
.GLOBAL wr_ufsc_else_244.;
wr_ufsc_else_244.:
      R10 = DM(972, I3);
      R10 = PASS R10;
      IF NE JUMP (PC, -0xa18);             // -> wr_ufsc_else_243.
.GLOBAL b_177.;
b_177.:
      I2 = -0x6efffd14;
      R15 = DM(I2, M6);
      R5 = R15 AND R4;
      R10 = 0x1f;
      R6 = PASS R4;
.GLOBAL wr_ufsc_loop_257.;
wr_ufsc_loop_257.:
      R15 = DM(I2, M6);
      R15 = R15 AND R6;
      F5 = MAX(F5, F15);
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x5);             // -> wr_ufsc_loop_257.
.GLOBAL b_178.;
b_178.:
      R15 = 0x3727c5ac;
      COMP(F5, F15);
      IF GE JUMP (PC, -0xa30);             // -> wr_ufsc_else_243.
.GLOBAL b_179.;
b_179.:
      R13 = DM(23, I1);
      R12 = 0x15c;
      R12 = R12 + R13, R13 = DM(-31, I1);
      I4 = R12;
      R0 = DM(1, I4);
      R0 = MAX(R0, R13), R14 = DM(-31, I1);
      R1 = 0x18;
      R13 = MIN(R0, R1), R15 = DM(8, I1);
      DM(37, I1) = R12;
      DM(20, I1) = R13;
      R1 = 0x30;
      R1 = R12 + R1, R7 = DM(20, I1);
      DM(-13, I1) = R1;
      R12 = 0x0;
      DM(265, I1) = R12;
      DM(266, I1) = R12;
      R5 = DM(-13, I1);
      R10 = 0x0;
      R2 = -0x6efffb94;
      R4 = PASS R10;
      R9 = PASS R4;
      LCNTR = R7, DO wr_ufsc_vloop_259_e44. UNTIL LCE;
.GLOBAL wr_ufsc_vloop_259.;
wr_ufsc_vloop_259.:
      I0 = R5;
      R2 = R15 + R2, R13 = DM(4, I0);
      R4 = R14 + R4, R1 = DM(4, I0);
      R1 = R1 AND R6, R0 = DM(5, I0);
      F13 = F13 - F0;
      F9 = MAX(F9, F1), R12 = DM(-7, I1);
      R5 = R12 + R5;
      R13 = R13 AND R6;
      F10 = MAX(F10, F13);
.GLOBAL wr_ufsc_vloop_259_e44.;
wr_ufsc_vloop_259_e44.:
      R12 = PASS R14;
.GLOBAL wr_ufsc_vloop_259_x1119.;
wr_ufsc_vloop_259_x1119.:
      F13 = F9 + F10, DM(-8, I1) = R4;
      DM(265, I1) = R9;
      DM(266, I1) = R10;
      DM(265, I1) = R13;
      R7 = 0x3727c5ac;
      COMP(F13, F7);
      IF GE JUMP (PC, -0xa93);             // -> wr_ufsc_else_243.
.GLOBAL b_181.;
b_181.:
      R4 = DM(24, I3);
      R5 = 0x9;
      COMP(R4, R5);
      IF EQ JUMP (PC, 0x66);             // -> wr_ufsc_else_261.
.GLOBAL b_182.;
b_182.:
      R13 = 0x54c;
      R0 = 0x18;
      R1 = 0x0;
      R12 = 0x30;
      R10 = 0x0;
      R7 = DM(23, I1);
      R13 = R13 + R7;
      DM(37, I1) = R13;
      R12 = R12 + R13;
      I4 = R13;
      R13 = DM(1, I4);
      DM(266, I1) = R1;
      R13 = MAX(R13, R14), DM(-13, I1) = R12;
      R0 = MIN(R13, R0), R5 = DM(-13, I1);
      DM(20, I1) = R0;
      DM(265, I1) = R1;
      R7 = DM(20, I1);
      R2 = -0x6efffb94;
      R4 = PASS R10;
      R9 = PASS R4;
      LCNTR = R7, DO wr_ufsc_vloop_262_e45. UNTIL LCE;
.GLOBAL wr_ufsc_vloop_262.;
wr_ufsc_vloop_262.:
      I0 = R5;
      R2 = R15 + R2, R13 = DM(4, I0);
      R4 = R14 + R4, R0 = DM(4, I0);
      R0 = R0 AND R6, R1 = DM(5, I0);
      F13 = F13 - F1;
      F9 = MAX(F9, F0), R12 = DM(-7, I1);
      R5 = R12 + R5;
      R13 = R13 AND R6;
      F10 = MAX(F10, F13);
.GLOBAL wr_ufsc_vloop_262_e45.;
wr_ufsc_vloop_262_e45.:
      R12 = PASS R14;
.GLOBAL wr_ufsc_vloop_262_x1120.;
wr_ufsc_vloop_262_x1120.:
      F15 = F9 + F10, DM(-8, I1) = R4;
      DM(265, I1) = R9;
      DM(266, I1) = R10;
      R10 = 0x3727c5ac;
      COMP(F15, F10);
      DM(265, I1) = R15;
      IF GE JUMP (PC, -0xaf8);             // -> wr_ufsc_else_243.
.GLOBAL b_184.;
b_184.:
      DM(-0x6fff0704) = R12;
      JUMP (PC, -0xafe);                   // -> wr_ufsc_else_243.
.GLOBAL wr_ufsc_else_261.;
wr_ufsc_else_261.:
      DM(-0x6fff0704) = R12;
      JUMP (PC, -0xb04);                   // -> wr_ufsc_else_243.
.GLOBAL wr_ufsc_else_547_i0.;
wr_ufsc_else_547_i0.:
      R10 = DM(-31, I1);
      COMP(R0, R10);
      IF NE JUMP (PC, 0x3e);             // -> wr_ufsc_else_555_i0.
.GLOBAL b_355_i0.;
b_355_i0.:
      R0 = DM(12, I0);
      F0 = F0 * F4, R15 = DM(-14, I1);
      F10 = MAX(F0, F5), R8 = DM(7, I0);
      F10 = MIN(F10, F6), R13 = DM(12, I0);
      R12 = TRUNC F10, R14 = DM(-32, I1);
      R0 = MAX(R12, R5), R1 = DM(8, I0);
      R12 = MIN(R0, R15), R15 = DM(13, I0);
      F8 = F13 + F8, R0 = DM(13, I0);
      F1 = F1 * F15;
      R15 = LSHIFT R12 BY 2;
      R15 = R15 + R7, DM(13, I0) = R1;
      I5 = R15;
      R1 = TRUNC F8;
      R13 = DM(1, I5);
      F15 = FLOAT R12 BY R5;
      F10 = F10 - F15;
      R15 = DM(0, I5);
      F12 = FLOAT R1 BY R5;
      F13 = F13 - F15;
      F10 = F10 * F13;
      F14 = F12 - F14;
      COMP(F8, F12);
      IF GE R14 = PASS R12;
      F15 = F15 + F10;
      F8 = F8 - F14;
      F2 = F15 * F0, DM(12, I0) = R8;
      JUMP (PC, -0xa83);                   // -> wr_ufsc_fi_554_i0.
.GLOBAL wr_ufsc_else_555_i0.;
wr_ufsc_else_555_i0.:
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x57);             // -> wr_ufsc_else_559_i0.
.GLOBAL wr_ufsc_sub_vgauss_i19.;
wr_ufsc_sub_vgauss_i19.:
      R1 = DM(8, I3);
      R0 = LSHIFT R1 BY 13;
      R8 = R1 AND R0, R15 = DM(10, I1);
      R0 = R1 OR R0, R1 = DM(7, I1);
      R0 = R0 - R8;
      R13 = LSHIFT R0 BY -17;
      R10 = R0 AND R13;
      R0 = R0 OR R13;
      R0 = R0 - R10;
      R10 = LSHIFT R0 BY 5;
      R14 = R0 AND R10;
      R0 = R0 OR R10;
      R0 = R0 - R14;
      F10 = FLOAT R0 BY R15, DM(8, I3) = R0;
      R14 = DM(8, I3);
      R0 = LSHIFT R14 BY 13;
      R10 = R14 AND R0, DM(20, I1) = R10;
      R14 = R14 OR R0, R8 = DM(20, I1);
      R14 = R14 - R10;
      R12 = LSHIFT R14 BY -17;
      R13 = R14 AND R12;
      R12 = R12 OR R14;
      R12 = R12 - R13;
      R14 = LSHIFT R12 BY 5;
      R10 = R12 AND R14;
      R12 = R12 OR R14;
      R12 = R12 - R10;
      F12 = FLOAT R12 BY R15, DM(8, I3) = R12;
      F8 = F8 + F12, R15 = DM(11, I0);
      R12 = 0x3f9cc471;
      F8 = F8 * F12, R0 = DM(13, I0);
      F14 = F8 - F15, R15 = DM(13, I0);
      F14 = F14 * F15, R15 = DM(8, I0);
      F15 = F0 * F15, DM(11, I0) = R8;
      F2 = F14 * F1, DM(-25, I1) = R8;
      DM(13, I0) = R15;
      JUMP (PC, -0xadd);                   // -> wr_ufsc_fi_554_i0.
.GLOBAL wr_ufsc_else_559_i0.;
wr_ufsc_else_559_i0.:
      R1 = 0x42480000;
      R8 = DM(10, I0);
      F8 = F1 * F8, R1 = DM(2, I1);
      R13 = 0x42200000;
      F13 = F13 + F8, R14 = DM(12, I0);
      F10 = F13 * F1, R12 = DM(-32, I1);
      F10 = F14 + F10, R0 = DM(10, I0);
      R8 = TRUNC F10, R14 = DM(9, I0);
      F8 = FLOAT R8 BY R5;
      F14 = F14 * F0;
      F1 = F8 - F12, DM(10, I0) = R14;
      COMP(F10, F8);
      IF GE R1 = PASS R8;
      F10 = F10 - F1, R15 = DM(-14, I1);
      F10 = F10 * F4, DM(12, I0) = R10;
      F8 = MAX(F10, F5), R1 = DM(13, I0);
      F8 = MIN(F8, F6), R0 = DM(8, I0);
      R12 = TRUNC F8;
      R14 = MAX(R12, R5);
      R10 = MIN(R14, R15);
      F0 = F0 * F1;
      F14 = FLOAT R10 BY R5, DM(13, I0) = R0;
      F8 = F8 - F14;
      R13 = LSHIFT R10 BY 2;
      R13 = R13 + R7;
      I5 = R13;
      R15 = DM(0, I5);
      R10 = DM(1, I5);
      F10 = F10 - F15;
      F8 = F8 * F10;
      F15 = F15 + F8;
      F2 = F15 * F1;
      JUMP (PC, -0xb27);                   // -> wr_ufsc_fi_554_i0.
.GLOBAL wr_ufsc_else_271.;
wr_ufsc_else_271.:
      R12 = 0x3f7e94ec;
      F12 = F12 * F1;
      DM(16, I3) = R12;
      JUMP (PC, -0xa8e);                   // -> wr_ufsc_fi_272.
.GLOBAL wr_ufsc_else_576_i0.;
wr_ufsc_else_576_i0.:
      R13 = DM(12, I1);
      R0 = DM(-8, I1);
      R13 = R13 AND R0;
      IF NE JUMP (PC, 0xd);             // -> wr_ufsc_else_578_i0.
.GLOBAL b_369_i0.;
b_369_i0.:
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);             // -> wr_ufsc_else_578_i0.
.GLOBAL b_370_i0.;
b_370_i0.:
      I12 = 0x82f8e7;                        // return address - 1: wr_ufsc_else_578_i0. - 1
      JUMP (PC, 0x2fec);                   // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_else_578_i0.;
wr_ufsc_else_578_i0.:
      R14 = DM(972, I3);
      R14 = PASS R14;
      IF NE JUMP (PC, 0xf1);             // -> wr_ufsc_else_581_i0.
.GLOBAL b_371_i0.;
b_371_i0.:
      R0 = DM(50, I1);
      R13 = 0x3fb4fdf4;
      F0 = F0 * F13, R15 = DM(2, I1);
      I2 = -0x6efffd94;
      F0 = F0 * F15, R4 = DM(-32, I1);
      DM(-28, I1) = R0;
      R7 = 0x0;
.GLOBAL wr_ufsc_loop_582_i0.;
wr_ufsc_loop_582_i0.:
      R9 = DM(252, I1);
      R9 = PASS R9;
      IF EQ JUMP (PC, 0xde);             // -> wr_ufsc_else_583_i0.
.GLOBAL b_372_i0.;
b_372_i0.:
      R12 = DM(257, I1);
      R9 = DM(251, I1);
      R1 = DM(96, I2);
      F9 = F9 - F12;
      F9 = F9 * F1;
      R13 = DM(257, I1);
      F9 = F9 + F13;
      DM(-25, I1) = R9;
.GLOBAL wr_ufsc_fi_584_i0.;
wr_ufsc_fi_584_i0.:
      R14 = DM(24, I3);
      R1 = 0x9;
      COMP(R14, R1);
      IF EQ JUMP (PC, 0xcd);             // -> wr_ufsc_else_585_i0.
.GLOBAL b_373_i0.;
b_373_i0.:
      R1 = DM(-32, I2);
      R2 = 0x41000000;
      F1 = F1 * F2;
      DM(-16, I1) = R1;
.GLOBAL wr_ufsc_fi_586_i0.;
wr_ufsc_fi_586_i0.:
      R1 = 0x41000000;
      R14 = DM(-64, I2);
      F0 = F14 * F1;
      R1 = 0x395943e2;
      R12 = 0x409f0a3d;
      R14 = -0x3f60f5c3;
      F15 = MAX(F0, F14), R0 = DM(-26, I1);
      F15 = MIN(F15, F12), R9 = DM(-30, I1);
      F2 = F15 * F15;
      F14 = F1 * F2;
      R12 = 0x3cbef4a9;
      F13 = F14 + F12;
      F12 = F13 * F2;
      R1 = 0x3eec4ec5;
      F12 = F12 + F1;
      F12 = F12 * F2;
      F1 = F12 + F4;
      R0 = R0 - R1;
      F14 = F1 * F0;
      F14 = F9 - F14;
      F0 = F0 * F14;
      R12 = 0x3b375147;
      R13 = 0x36f84d94;
      F14 = F13 * F2;
      F14 = F14 + F12;
      F12 = F14 * F2;
      F14 = F1 * F0;
      F13 = F9 - F14;
      F0 = F0 * F13;
      F14 = F1 * F0;
      F14 = F9 - F14;
      R1 = 0x3e034835;
      F13 = F12 + F1;
      F12 = F13 * F2;
      F13 = F12 + F4, R9 = DM(-16, I1);
      R12 = -0x3f60f5c3;
      F1 = F15 * F13;
      R13 = 0x409f0a3d;
      F12 = MAX(F9, F12);
      F13 = MIN(F12, F13);
      R15 = 0x3cbef4a9;
      F2 = F13 * F13;
      F12 = F0 * F14;
      R0 = 0x395943e2;
      F1 = F1 * F12;
      F0 = F0 * F2, R9 = DM(-30, I1);
      F14 = F0 + F15, R0 = DM(-26, I1);
      F15 = F14 * F2;
      R12 = 0x3eec4ec5;
      F12 = F12 + F15;
      F15 = F12 * F2;
      F14 = F15 + F4;
      R0 = R0 - R14;
      F12 = F14 * F0;
      F15 = F9 - F12;
      F0 = F0 * F15;
      R15 = 0x3b375147;
      R12 = 0x36f84d94;
      F12 = F12 * F2;
      F12 = F12 + F15;
      F15 = F12 * F2;
      F12 = F14 * F0;
      F12 = F9 - F12;
      F0 = F0 * F12;
      F12 = F14 * F0;
      F12 = F9 - F12;
      R14 = 0x3e034835;
      F14 = F14 + F15;
      F0 = F0 * F12;
      F15 = F14 * F2;
      F14 = F15 + F4;
      F9 = F13 * F14;
      F0 = F9 * F0, R12 = DM(-25, I1);
      R14 = 0x3e800000;
      R2 = DM(32, I2);
      F1 = F1 * F0, R15 = DM(4, I1);
      F13 = F14 * F12;
      F14 = F1 * F13;
      F13 = F4 - F12;
      R1 = R15 - 1;
      F13 = F2 * F13, DM(4, I1) = R1;
      F13 = F13 + F14;
      R1 = PASS R1, DM(0, I2) = R13;
      R12 = DM(I2, M6);
      IF NE JUMP (PC, -0xd9);             // -> wr_ufsc_loop_582_i0.
.GLOBAL wr_ufsc_else_581_i0.;
wr_ufsc_else_581_i0.:
      I12 = 0x82ef17;                        // return address - 1: wr_ufsc_fi_592_i0. - 1
      JUMP (PC, 0x1f42);                   // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_else_583_i0.;
wr_ufsc_else_583_i0.:
      R15 = DM(251, I1);
      DM(-25, I1) = R15;
      JUMP (PC, -0xcf);                   // -> wr_ufsc_fi_584_i0.
.GLOBAL wr_ufsc_else_585_i0.;
wr_ufsc_else_585_i0.:
      R2 = DM(17, I3);
      R1 = DM(-12, I1);
      F1 = F2 * F1, R15 = DM(-11, I1);
      F9 = MAX(F1, F7), R1 = DM(-14, I1);
      F9 = MIN(F9, F15), R13 = DM(-10, I1);
      R12 = TRUNC F9, R14 = DM(17, I3);
      R2 = MAX(R12, R7), R0 = DM(-28, I1);
      R15 = MIN(R2, R1);
      R2 = LSHIFT R15 BY 2;
      R13 = R13 + R2;
      F15 = FLOAT R15 BY R7;
      F9 = F9 - F15;
      I5 = R13;
      R13 = DM(0, I5);
      R15 = DM(1, I5);
      F15 = F15 - F13;
      F14 = F14 + F0;
      F9 = F9 * F15;
      F13 = F13 + F9;
      R9 = TRUNC F14, DM(-16, I1) = R13;
      F9 = FLOAT R9 BY R7;
      F10 = F9 - F4;
      R12 = PASS R9;
      COMP(F14, F9);
      IF LT R12 = PASS R10;
      F14 = F14 - F12;
      DM(17, I3) = R14;
      JUMP (PC, -0xf7);                   // -> wr_ufsc_fi_586_i0.
.GLOBAL wr_ufsc_else_575_i0.;
wr_ufsc_else_575_i0.:
      R0 = DM(-8, I1);
      R13 = DM(12, I1);
      R13 = R13 AND R0;
      IF NE JUMP (PC, 0xd);             // -> wr_ufsc_else_593_i0.
.GLOBAL b_374_i0.;
b_374_i0.:
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);             // -> wr_ufsc_else_593_i0.
.GLOBAL b_375_i0.;
b_375_i0.:
      I12 = 0x82fa34;                        // return address - 1: wr_ufsc_else_593_i0. - 1
      JUMP (PC, 0x2e9f);                   // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_else_593_i0.;
wr_ufsc_else_593_i0.:
      R1 = DM(972, I3);
      R1 = PASS R1;
      IF NE JUMP (PC, 0xe0);             // -> wr_ufsc_else_596_i0.
.GLOBAL b_376_i0.;
b_376_i0.:
      R0 = DM(50, I1);
      R1 = 0x3fb4fdf4;
      F1 = F0 * F1, R4 = DM(2, I1);
      F1 = F1 * F4, R4 = DM(-32, I1);
      DM(-28, I1) = R1;
      I2 = -0x6efffd94;
      R7 = 0x0;
.GLOBAL wr_ufsc_loop_597_i0.;
wr_ufsc_loop_597_i0.:
      R1 = DM(252, I1);
      R1 = PASS R1;
      IF EQ JUMP (PC, 0xcd);             // -> wr_ufsc_else_598_i0.
.GLOBAL b_377_i0.;
b_377_i0.:
      R14 = DM(257, I1);
      R9 = DM(251, I1);
      R0 = DM(96, I2);
      F9 = F9 - F14;
      F9 = F9 * F0;
      R14 = DM(257, I1);
      F9 = F9 + F14;
      DM(-25, I1) = R9;
.GLOBAL wr_ufsc_fi_599_i0.;
wr_ufsc_fi_599_i0.:
      R0 = DM(24, I3);
      R13 = 0x9;
      COMP(R0, R13);
      IF EQ JUMP (PC, 0xbc);             // -> wr_ufsc_else_600_i0.
.GLOBAL b_378_i0.;
b_378_i0.:
      R2 = DM(-32, I2);
      R1 = 0x41000000;
      F2 = F2 * F1;
      DM(-16, I1) = R2;
.GLOBAL wr_ufsc_fi_601_i0.;
wr_ufsc_fi_601_i0.:
      R0 = DM(-64, I2);
      R12 = -0x3f60f5c3;
      R15 = 0x41000000;
      F15 = F15 * F0;
      F12 = MAX(F15, F12), R14 = DM(-26, I1);
      R15 = 0x409f0a3d;
      F1 = MIN(F12, F15), R9 = DM(-30, I1);
      F0 = F1 * F1;
      R13 = 0x395943e2;
      F13 = F13 * F0;
      R15 = 0x3cbef4a9;
      F15 = F15 + F13;
      F15 = F15 * F0;
      R13 = 0x3eec4ec5;
      F15 = F15 + F13;
      F15 = F15 * F0;
      F2 = F15 + F4;
      R14 = R14 - R2;
      R13 = 0x36f84d94;
      F13 = F13 * F0;
      F15 = F2 * F14;
      F15 = F9 - F15;
      F14 = F14 * F15;
      R15 = 0x3b375147;
      F15 = F15 + F13;
      F15 = F15 * F0;
      F13 = F2 * F14;
      F13 = F9 - F13;
      F14 = F14 * F13;
      F12 = F2 * F14;
      F12 = F9 - F12;
      R9 = 0x3e034835;
      F15 = F15 + F9;
      F0 = F0 * F15;
      F0 = F0 + F4, R9 = DM(-16, I1);
      F0 = F0 * F1;
      R13 = -0x3f60f5c3;
      F15 = MAX(F9, F13);
      R13 = 0x409f0a3d;
      F1 = MIN(F15, F13);
      F2 = F1 * F1;
      F12 = F12 * F14;
      R15 = 0x395943e2;
      F0 = F0 * F12;
      F13 = F15 * F2, R15 = DM(-26, I1);
      R14 = 0x3cbef4a9;
      F13 = F13 + F14;
      F13 = F13 * F2, R9 = DM(-30, I1);
      R14 = 0x3eec4ec5;
      F13 = F13 + F14;
      F13 = F13 * F2;
      F13 = F13 + F4;
      R15 = R15 - R13;
      R14 = 0x36f84d94;
      F14 = F14 * F2;
      F12 = F13 * F15;
      F12 = F9 - F12;
      F12 = F12 * F15;
      R15 = 0x3b375147;
      F15 = F15 + F14;
      F15 = F15 * F2;
      F14 = F13 * F12;
      F14 = F9 - F14;
      F12 = F12 * F14;
      F13 = F13 * F12;
      F13 = F9 - F13;
      R14 = 0x3e034835;
      F15 = F15 + F14;
      F15 = F15 * F2;
      F13 = F13 * F12;
      F12 = F15 + F4;
      F9 = F1 * F12;
      F13 = F9 * F13, R14 = DM(-25, I1);
      R2 = DM(32, I2);
      F0 = F0 * F13, R13 = DM(4, I1);
      R13 = R13 - 1;
      F1 = F4 - F14, DM(4, I1) = R13;
      F12 = F2 * F1;
      R15 = 0x3e800000;
      F1 = F15 * F14;
      F1 = F1 * F0;
      F12 = F12 + F1;
      R13 = PASS R13, DM(0, I2) = R12;
      R15 = DM(I2, M6);
      IF NE JUMP (PC, -0xc8);             // -> wr_ufsc_loop_597_i0.
.GLOBAL wr_ufsc_else_596_i0.;
wr_ufsc_else_596_i0.:
      I12 = 0x82ef17;                        // return address - 1: wr_ufsc_fi_592_i0. - 1
      JUMP (PC, 0x1e06);                   // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_else_598_i0.;
wr_ufsc_else_598_i0.:
      R12 = DM(251, I1);
      DM(-25, I1) = R12;
      JUMP (PC, -0xbe);                   // -> wr_ufsc_fi_599_i0.
.GLOBAL wr_ufsc_else_600_i0.;
wr_ufsc_else_600_i0.:
      R2 = DM(17, I3);
      R9 = DM(-12, I1);
      F9 = F2 * F9, R12 = DM(-11, I1);
      F9 = MAX(F9, F7), R2 = DM(-14, I1);
      F9 = MIN(F9, F12), R13 = DM(-10, I1);
      R1 = TRUNC F9, R14 = DM(17, I3);
      R1 = MAX(R1, R7);
      R2 = MIN(R1, R2);
      R15 = LSHIFT R2 BY 2;
      R13 = R13 + R15;
      I5 = R13;
      F12 = FLOAT R2 BY R7, R1 = DM(-28, I1);
      F1 = F1 + F14;
      R14 = TRUNC F1;
      F9 = F9 - F12;
      R15 = DM(0, I5);
      F12 = FLOAT R14 BY R7;
      R2 = DM(1, I5);
      F2 = F2 - F15;
      F9 = F9 * F2;
      F15 = F15 + F9;
      F10 = F12 - F4, DM(-16, I1) = R15;
      R13 = PASS R12;
      COMP(F1, F12);
      IF LT R13 = PASS R10;
      F1 = F1 - F13;
      DM(17, I3) = R1;
      JUMP (PC, -0xe6);                   // -> wr_ufsc_fi_601_i0.
.GLOBAL wr_ufsc_else_611_i0.;
wr_ufsc_else_611_i0.:
      R0 = DM(-27, I1);
      R1 = -0x40800000;
      F1 = F0 * F1, R12 = DM(2, I1);
      F1 = F1 * F12;
      DM(42, I3) = R1;
      JUMP (PC, -0xbfa);                   // -> wr_ufsc_fi_612_i0.
.GLOBAL wr_ufsc_else_614_i0.;
wr_ufsc_else_614_i0.:
      R0 = DM(-8, I1);
      R12 = DM(12, I1);
      R12 = R12 AND R0;
      IF NE JUMP (PC, 0xd);             // -> wr_ufsc_else_616_i0.
.GLOBAL b_384_i0.;
b_384_i0.:
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);             // -> wr_ufsc_else_616_i0.
.GLOBAL b_385_i0.;
b_385_i0.:
      I12 = 0x82fb7e;                        // return address - 1: wr_ufsc_else_616_i0. - 1
      JUMP (PC, 0x2d55);                   // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_else_616_i0.;
wr_ufsc_else_616_i0.:
      R12 = DM(972, I3);
      R12 = PASS R12;
      IF NE JUMP (PC, 0x9);             // -> wr_ufsc_else_619_i0.
.GLOBAL b_386_i0.;
b_386_i0.:
      I12 = 0x82fb8b;                        // return address - 1: wr_ufsc_else_619_i0. - 1
      JUMP (PC, 0x1e37);                   // -> wr_ufsc_rt_shift.
.GLOBAL wr_ufsc_else_619_i0.;
wr_ufsc_else_619_i0.:
      I12 = 0x82ef8a;                        // return address - 1: wr_ufsc_fi_622_i0. - 1
      JUMP (PC, 0x1d93);                   // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_else_613_i0.;
wr_ufsc_else_613_i0.:
      R0 = DM(-8, I1);
      R12 = DM(12, I1);
      R12 = R12 AND R0;
      IF NE JUMP (PC, 0xd);             // -> wr_ufsc_else_623_i0.
.GLOBAL b_387_i0.;
b_387_i0.:
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);             // -> wr_ufsc_else_623_i0.
.GLOBAL b_388_i0.;
b_388_i0.:
      I12 = 0x82fba3;                        // return address - 1: wr_ufsc_else_623_i0. - 1
      JUMP (PC, 0x2d30);                   // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_else_623_i0.;
wr_ufsc_else_623_i0.:
      R13 = DM(972, I3);
      R13 = PASS R13;
      IF NE JUMP (PC, 0x9);             // -> wr_ufsc_else_626_i0.
.GLOBAL b_389_i0.;
b_389_i0.:
      I12 = 0x82fbb0;                        // return address - 1: wr_ufsc_else_626_i0. - 1
      JUMP (PC, 0x1e12);                   // -> wr_ufsc_rt_shift.
.GLOBAL wr_ufsc_else_626_i0.;
wr_ufsc_else_626_i0.:
      I12 = 0x82ef8a;                        // return address - 1: wr_ufsc_fi_622_i0. - 1
      JUMP (PC, 0x1d6e);                   // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_else_633_i0.;
wr_ufsc_else_633_i0.:
      R0 = DM(-8, I1);
      R15 = DM(12, I1);
      R15 = R15 AND R0;
      IF NE JUMP (PC, 0xd);             // -> wr_ufsc_else_635_i0.
.GLOBAL b_394_i0.;
b_394_i0.:
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);             // -> wr_ufsc_else_635_i0.
.GLOBAL b_395_i0.;
b_395_i0.:
      I12 = 0x82fbc8;                        // return address - 1: wr_ufsc_else_635_i0. - 1
      JUMP (PC, 0x2d0b);                   // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_else_635_i0.;
wr_ufsc_else_635_i0.:
      R1 = DM(972, I3);
      R1 = PASS R1;
      IF NE JUMP (PC, 0x9);             // -> wr_ufsc_else_638_i0.
.GLOBAL b_396_i0.;
b_396_i0.:
      I12 = 0x82fbd5;                        // return address - 1: wr_ufsc_else_638_i0. - 1
      JUMP (PC, 0x20a2);                   // -> wr_ufsc_rt_form.
.GLOBAL wr_ufsc_else_638_i0.;
wr_ufsc_else_638_i0.:
      I12 = 0x82efd2;                        // return address - 1: wr_ufsc_fi_641_i0. - 1
      JUMP (PC, 0x1d49);                   // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_else_632_i0.;
wr_ufsc_else_632_i0.:
      R0 = DM(-8, I1);
      R15 = DM(12, I1);
      R15 = R15 AND R0;
      IF NE JUMP (PC, 0xd);             // -> wr_ufsc_else_642_i0.
.GLOBAL b_397_i0.;
b_397_i0.:
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);             // -> wr_ufsc_else_642_i0.
.GLOBAL b_398_i0.;
b_398_i0.:
      I12 = 0x82fbed;                        // return address - 1: wr_ufsc_else_642_i0. - 1
      JUMP (PC, 0x2ce6);                   // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_else_642_i0.;
wr_ufsc_else_642_i0.:
      R14 = DM(972, I3);
      R14 = PASS R14;
      IF NE JUMP (PC, 0x9);             // -> wr_ufsc_else_645_i0.
.GLOBAL b_399_i0.;
b_399_i0.:
      I12 = 0x82fbfa;                        // return address - 1: wr_ufsc_else_645_i0. - 1
      JUMP (PC, 0x207d);                   // -> wr_ufsc_rt_form.
.GLOBAL wr_ufsc_else_645_i0.;
wr_ufsc_else_645_i0.:
      I12 = 0x82efd2;                        // return address - 1: wr_ufsc_fi_641_i0. - 1
      JUMP (PC, 0x1d24);                   // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_else_652_i0.;
wr_ufsc_else_652_i0.:
      R12 = DM(12, I1);
      R0 = DM(-8, I1);
      R12 = R12 AND R0;
      IF NE JUMP (PC, 0xd);             // -> wr_ufsc_else_654_i0.
.GLOBAL b_404_i0.;
b_404_i0.:
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);             // -> wr_ufsc_else_654_i0.
.GLOBAL b_405_i0.;
b_405_i0.:
      I12 = 0x82fc12;                        // return address - 1: wr_ufsc_else_654_i0. - 1
      JUMP (PC, 0x2cc1);                   // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_else_654_i0.;
wr_ufsc_else_654_i0.:
      R13 = DM(972, I3);
      R13 = PASS R13;
      IF NE JUMP (PC, 0x9);             // -> wr_ufsc_else_657_i0.
.GLOBAL b_406_i0.;
b_406_i0.:
      I12 = 0x82fc1f;                        // return address - 1: wr_ufsc_else_657_i0. - 1
      JUMP (PC, 0x226b);                   // -> wr_ufsc_rt_water.
.GLOBAL wr_ufsc_else_657_i0.;
wr_ufsc_else_657_i0.:
      I12 = 0x82f017;                        // return address - 1: wr_ufsc_fi_660_i0. - 1
      JUMP (PC, 0x1cff);                   // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_else_651_i0.;
wr_ufsc_else_651_i0.:
      R0 = DM(-8, I1);
      R14 = DM(12, I1);
      R14 = R14 AND R0;
      IF NE JUMP (PC, 0xd);             // -> wr_ufsc_else_661_i0.
.GLOBAL b_407_i0.;
b_407_i0.:
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);             // -> wr_ufsc_else_661_i0.
.GLOBAL b_408_i0.;
b_408_i0.:
      I12 = 0x82fc37;                        // return address - 1: wr_ufsc_else_661_i0. - 1
      JUMP (PC, 0x2c9c);                   // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_else_661_i0.;
wr_ufsc_else_661_i0.:
      R13 = DM(972, I3);
      R13 = PASS R13;
      IF NE JUMP (PC, 0x9);             // -> wr_ufsc_else_664_i0.
.GLOBAL b_409_i0.;
b_409_i0.:
      I12 = 0x82fc44;                        // return address - 1: wr_ufsc_else_664_i0. - 1
      JUMP (PC, 0x2246);                   // -> wr_ufsc_rt_water.
.GLOBAL wr_ufsc_else_664_i0.;
wr_ufsc_else_664_i0.:
      I12 = 0x82f017;                        // return address - 1: wr_ufsc_fi_660_i0. - 1
      JUMP (PC, 0x1cda);                   // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_else_675_i0.;
wr_ufsc_else_675_i0.:
      R0 = DM(-8, I1);
      R13 = DM(12, I1);
      R13 = R13 AND R0;
      IF NE JUMP (PC, 0xd);             // -> wr_ufsc_else_677_i0.
.GLOBAL b_418_i0.;
b_418_i0.:
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);             // -> wr_ufsc_else_677_i0.
.GLOBAL b_419_i0.;
b_419_i0.:
      I12 = 0x82fc5c;                        // return address - 1: wr_ufsc_else_677_i0. - 1
      JUMP (PC, 0x2c77);                   // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_else_677_i0.;
wr_ufsc_else_677_i0.:
      R15 = DM(972, I3);
      R15 = PASS R15;
      IF NE JUMP (PC, 0x67);             // -> wr_ufsc_else_680_i0.
.GLOBAL b_420_i0.;
b_420_i0.:
      R9 = DM(252, I1);
      R9 = PASS R9;
      IF EQ JUMP (PC, 0x29);             // -> wr_ufsc_else_681_i0.
.GLOBAL b_421_i0.;
b_421_i0.:
      R7 = DM(257, I1);
      DM(253, I1) = R7;
      I12 = 0x82fc76;                        // return address - 1: wr_ufsc_rret_682_i0. - 1
      JUMP (PC, 0x293f);                   // -> wr_ufsc_rt_fold.
.GLOBAL wr_ufsc_rret_682_i0.;
wr_ufsc_rret_682_i0.:
      I2 = -0x6efffd94;
      R1 = DM(3, I1);
      LCNTR = R1, DO wr_ufsc_loop_683_i0_e46. UNTIL LCE;
.GLOBAL wr_ufsc_loop_683_i0.;
wr_ufsc_loop_683_i0.:
      R0 = DM(0, I2);
      DM(-32, I2) = R0;
      R4 = DM(I2, M6);
      R9 = DM(0, I2);
      DM(-32, I2) = R9;
.GLOBAL wr_ufsc_loop_683_i0_e46.;
wr_ufsc_loop_683_i0_e46.:
      R7 = DM(I2, M6);
.GLOBAL wr_ufsc_else_681_i0.;
wr_ufsc_else_681_i0.:
      R1 = DM(251, I1);
      DM(253, I1) = R1;
      I12 = 0x82fc9c;                        // return address - 1: wr_ufsc_rret_684_i0. - 1
      JUMP (PC, 0x2919);                   // -> wr_ufsc_rt_fold.
.GLOBAL wr_ufsc_rret_684_i0.;
wr_ufsc_rret_684_i0.:
      R14 = DM(252, I1);
      R14 = PASS R14;
      IF EQ JUMP (PC, 0x27);             // -> wr_ufsc_else_680_i0.
.GLOBAL b_422_i0.;
b_422_i0.:
      I2 = -0x6efffd94;
      R4 = 0x20;
      DM(4, I1) = R4;
      LCNTR = R4, DO wr_ufsc_loop_686_i0_e47. UNTIL LCE;
.GLOBAL wr_ufsc_loop_686_i0.;
wr_ufsc_loop_686_i0.:
      R14 = DM(0, I2);
      R13 = DM(-32, I2);
      F1 = F14 - F13, R14 = DM(-32, I2);
      R15 = DM(96, I2);
      F15 = F15 * F1;
      F14 = F14 + F15;
      DM(0, I2) = R14;
.GLOBAL wr_ufsc_loop_686_i0_e47.;
wr_ufsc_loop_686_i0_e47.:
      R12 = DM(I2, M6);
.GLOBAL wr_ufsc_loop_686_i0_z.;
wr_ufsc_loop_686_i0_z.:
      R4 = 0x0;
.GLOBAL wr_ufsc_else_680_i0.;
wr_ufsc_else_680_i0.:
      I12 = 0x82f08c;                        // return address - 1: wr_ufsc_fi_688_i0. - 1
      JUMP (PC, 0x1c57);                   // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_else_674_i0.;
wr_ufsc_else_674_i0.:
      R0 = DM(-8, I1);
      R1 = DM(12, I1);
      R1 = R1 AND R0;
      IF NE JUMP (PC, 0xd);             // -> wr_ufsc_else_689_i0.
.GLOBAL b_423_i0.;
b_423_i0.:
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);             // -> wr_ufsc_else_689_i0.
.GLOBAL b_424_i0.;
b_424_i0.:
      I12 = 0x82fcdf;                        // return address - 1: wr_ufsc_else_689_i0. - 1
      JUMP (PC, 0x2bf4);                   // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_else_689_i0.;
wr_ufsc_else_689_i0.:
      R13 = DM(972, I3);
      R13 = PASS R13;
      IF NE JUMP (PC, 0x67);             // -> wr_ufsc_else_692_i0.
.GLOBAL b_425_i0.;
b_425_i0.:
      R9 = DM(252, I1);
      R9 = PASS R9;
      IF EQ JUMP (PC, 0x29);             // -> wr_ufsc_else_693_i0.
.GLOBAL b_426_i0.;
b_426_i0.:
      R15 = DM(257, I1);
      DM(253, I1) = R15;
      I12 = 0x82fcf9;                        // return address - 1: wr_ufsc_rret_694_i0. - 1
      JUMP (PC, 0x28bc);                   // -> wr_ufsc_rt_fold.
.GLOBAL wr_ufsc_rret_694_i0.;
wr_ufsc_rret_694_i0.:
      I2 = -0x6efffd94;
      R1 = DM(3, I1);
      LCNTR = R1, DO wr_ufsc_loop_695_i0_e48. UNTIL LCE;
.GLOBAL wr_ufsc_loop_695_i0.;
wr_ufsc_loop_695_i0.:
      R13 = DM(0, I2);
      DM(-32, I2) = R13;
      R12 = DM(I2, M6);
      R12 = DM(0, I2);
      DM(-32, I2) = R12;
.GLOBAL wr_ufsc_loop_695_i0_e48.;
wr_ufsc_loop_695_i0_e48.:
      R15 = DM(I2, M6);
.GLOBAL wr_ufsc_else_693_i0.;
wr_ufsc_else_693_i0.:
      R4 = DM(251, I1);
      DM(253, I1) = R4;
      I12 = 0x82fd1f;                        // return address - 1: wr_ufsc_rret_696_i0. - 1
      JUMP (PC, 0x2896);                   // -> wr_ufsc_rt_fold.
.GLOBAL wr_ufsc_rret_696_i0.;
wr_ufsc_rret_696_i0.:
      R1 = DM(252, I1);
      R1 = PASS R1;
      IF EQ JUMP (PC, 0x27);             // -> wr_ufsc_else_692_i0.
.GLOBAL b_427_i0.;
b_427_i0.:
      I2 = -0x6efffd94;
      R4 = 0x20;
      DM(4, I1) = R4;
      LCNTR = R4, DO wr_ufsc_loop_698_i0_e49. UNTIL LCE;
.GLOBAL wr_ufsc_loop_698_i0.;
wr_ufsc_loop_698_i0.:
      R15 = DM(-32, I2);
      R0 = DM(96, I2);
      R13 = DM(0, I2);
      F13 = F13 - F15, R12 = DM(-32, I2);
      F13 = F13 * F0;
      F12 = F12 + F13;
      DM(0, I2) = R12;
.GLOBAL wr_ufsc_loop_698_i0_e49.;
wr_ufsc_loop_698_i0_e49.:
      R15 = DM(I2, M6);
.GLOBAL wr_ufsc_loop_698_i0_z.;
wr_ufsc_loop_698_i0_z.:
      R4 = 0x0;
.GLOBAL wr_ufsc_else_692_i0.;
wr_ufsc_else_692_i0.:
      I12 = 0x82f08c;                        // return address - 1: wr_ufsc_fi_688_i0. - 1
      JUMP (PC, 0x1bd4);                   // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_else_708_i0.;
wr_ufsc_else_708_i0.:
      R0 = DM(-8, I1);
      R12 = DM(12, I1);
      R12 = R12 AND R0;
      IF NE JUMP (PC, 0xd);             // -> wr_ufsc_else_710_i0.
.GLOBAL b_436_i0.;
b_436_i0.:
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);             // -> wr_ufsc_else_710_i0.
.GLOBAL b_437_i0.;
b_437_i0.:
      I12 = 0x82fd62;                        // return address - 1: wr_ufsc_else_710_i0. - 1
      JUMP (PC, 0x2b71);                   // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_else_710_i0.;
wr_ufsc_else_710_i0.:
      R15 = DM(972, I3);
      R15 = PASS R15;
      IF NE JUMP (PC, 0x6b);             // -> wr_ufsc_else_713_i0.
.GLOBAL b_438_i0.;
b_438_i0.:
      R14 = DM(252, I1);
      R14 = PASS R14;
      IF EQ JUMP (PC, 0x2d);             // -> wr_ufsc_else_714_i0.
.GLOBAL b_439_i0.;
b_439_i0.:
      R15 = DM(257, I1);
      DM(253, I1) = R15;
      I12 = 0x82fd7c;                        // return address - 1: wr_ufsc_rret_715_i0. - 1
      JUMP (PC, 0x28a8);                   // -> wr_ufsc_rt_char.
.GLOBAL wr_ufsc_rret_715_i0.;
wr_ufsc_rret_715_i0.:
      R12 = 0x20;
      DM(4, I1) = R12;
      I2 = -0x6efffd94;
      R1 = DM(3, I1);
      LCNTR = R1, DO wr_ufsc_loop_716_i0_e50. UNTIL LCE;
.GLOBAL wr_ufsc_loop_716_i0.;
wr_ufsc_loop_716_i0.:
      R0 = DM(0, I2);
      DM(-32, I2) = R0;
      R12 = DM(I2, M6);
      R0 = DM(0, I2);
      DM(-32, I2) = R0;
.GLOBAL wr_ufsc_loop_716_i0_e50.;
wr_ufsc_loop_716_i0_e50.:
      R13 = DM(I2, M6);
.GLOBAL wr_ufsc_else_714_i0.;
wr_ufsc_else_714_i0.:
      R13 = DM(251, I1);
      DM(253, I1) = R13;
      I12 = 0x82fda6;                        // return address - 1: wr_ufsc_rret_717_i0. - 1
      JUMP (PC, 0x287e);                   // -> wr_ufsc_rt_char.
.GLOBAL wr_ufsc_rret_717_i0.;
wr_ufsc_rret_717_i0.:
      R14 = DM(252, I1);
      R14 = PASS R14;
      IF EQ JUMP (PC, 0x27);             // -> wr_ufsc_else_713_i0.
.GLOBAL b_440_i0.;
b_440_i0.:
      I2 = -0x6efffd94;
      R4 = 0x20;
      DM(4, I1) = R4;
      LCNTR = R4, DO wr_ufsc_loop_719_i0_e51. UNTIL LCE;
.GLOBAL wr_ufsc_loop_719_i0.;
wr_ufsc_loop_719_i0.:
      R13 = DM(0, I2);
      R12 = DM(-32, I2);
      F13 = F13 - F12, R12 = DM(-32, I2);
      R14 = DM(96, I2);
      F14 = F14 * F13;
      F12 = F12 + F14;
      DM(0, I2) = R12;
.GLOBAL wr_ufsc_loop_719_i0_e51.;
wr_ufsc_loop_719_i0_e51.:
      R12 = DM(I2, M6);
.GLOBAL wr_ufsc_loop_719_i0_z.;
wr_ufsc_loop_719_i0_z.:
      R4 = 0x0;
.GLOBAL wr_ufsc_else_713_i0.;
wr_ufsc_else_713_i0.:
      I12 = 0x82f101;                        // return address - 1: wr_ufsc_fi_721_i0. - 1
      JUMP (PC, 0x1b4d);                   // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_else_707_i0.;
wr_ufsc_else_707_i0.:
      R0 = DM(-8, I1);
      R13 = DM(12, I1);
      R13 = R13 AND R0;
      IF NE JUMP (PC, 0xd);             // -> wr_ufsc_else_722_i0.
.GLOBAL b_441_i0.;
b_441_i0.:
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);             // -> wr_ufsc_else_722_i0.
.GLOBAL b_442_i0.;
b_442_i0.:
      I12 = 0x82fde9;                        // return address - 1: wr_ufsc_else_722_i0. - 1
      JUMP (PC, 0x2aea);                   // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_else_722_i0.;
wr_ufsc_else_722_i0.:
      R14 = DM(972, I3);
      R14 = PASS R14;
      IF NE JUMP (PC, 0x6b);             // -> wr_ufsc_else_725_i0.
.GLOBAL b_443_i0.;
b_443_i0.:
      R1 = DM(252, I1);
      R1 = PASS R1;
      IF EQ JUMP (PC, 0x2d);             // -> wr_ufsc_else_726_i0.
.GLOBAL b_444_i0.;
b_444_i0.:
      R13 = DM(257, I1);
      DM(253, I1) = R13;
      I12 = 0x82fe03;                        // return address - 1: wr_ufsc_rret_727_i0. - 1
      JUMP (PC, 0x2821);                   // -> wr_ufsc_rt_char.
.GLOBAL wr_ufsc_rret_727_i0.;
wr_ufsc_rret_727_i0.:
      I2 = -0x6efffd94;
      R12 = 0x20;
      DM(4, I1) = R12;
      R1 = DM(3, I1);
      LCNTR = R1, DO wr_ufsc_loop_728_i0_e52. UNTIL LCE;
.GLOBAL wr_ufsc_loop_728_i0.;
wr_ufsc_loop_728_i0.:
      R13 = DM(0, I2);
      DM(-32, I2) = R13;
      R15 = DM(I2, M6);
      R14 = DM(0, I2);
      DM(-32, I2) = R14;
.GLOBAL wr_ufsc_loop_728_i0_e52.;
wr_ufsc_loop_728_i0_e52.:
      R14 = DM(I2, M6);
.GLOBAL wr_ufsc_else_726_i0.;
wr_ufsc_else_726_i0.:
      R13 = DM(251, I1);
      DM(253, I1) = R13;
      I12 = 0x82fe2d;                        // return address - 1: wr_ufsc_rret_729_i0. - 1
      JUMP (PC, 0x27f7);                   // -> wr_ufsc_rt_char.
.GLOBAL wr_ufsc_rret_729_i0.;
wr_ufsc_rret_729_i0.:
      R0 = DM(252, I1);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x27);             // -> wr_ufsc_else_725_i0.
.GLOBAL b_445_i0.;
b_445_i0.:
      R4 = 0x20;
      I2 = -0x6efffd94;
      DM(4, I1) = R4;
      LCNTR = R4, DO wr_ufsc_loop_731_i0_e53. UNTIL LCE;
.GLOBAL wr_ufsc_loop_731_i0.;
wr_ufsc_loop_731_i0.:
      R12 = DM(0, I2);
      R15 = DM(-32, I2);
      R0 = DM(96, I2);
      F12 = F12 - F15, R13 = DM(-32, I2);
      F12 = F12 * F0;
      F12 = F12 + F13;
      DM(0, I2) = R12;
.GLOBAL wr_ufsc_loop_731_i0_e53.;
wr_ufsc_loop_731_i0_e53.:
      R14 = DM(I2, M6);
.GLOBAL wr_ufsc_loop_731_i0_z.;
wr_ufsc_loop_731_i0_z.:
      R4 = 0x0;
.GLOBAL wr_ufsc_else_725_i0.;
wr_ufsc_else_725_i0.:
      I12 = 0x82f101;                        // return address - 1: wr_ufsc_fi_721_i0. - 1
      JUMP (PC, 0x1ac6);                   // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_else_743_i0.;
wr_ufsc_else_743_i0.:
      R14 = DM(12, I1);
      R0 = DM(-8, I1);
      R14 = R14 AND R0;
      IF NE JUMP (PC, 0xd);             // -> wr_ufsc_else_745_i0.
.GLOBAL b_455_i0.;
b_455_i0.:
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);             // -> wr_ufsc_else_745_i0.
.GLOBAL b_456_i0.;
b_456_i0.:
      I12 = 0x82fe70;                        // return address - 1: wr_ufsc_else_745_i0. - 1
      JUMP (PC, 0x2a63);                   // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_else_745_i0.;
wr_ufsc_else_745_i0.:
      R15 = DM(972, I3);
      R15 = PASS R15;
      IF NE JUMP (PC, 0x36);             // -> wr_ufsc_else_748_i0.
.GLOBAL b_457_i0.;
b_457_i0.:
      I2 = -0x6efffd94;
      R7 = DM(7, I1);
      R10 = DM(251, I1);
      R13 = DM(257, I1);
      R9 = 0x20;
      R14 = DM(-32, I1);
      R15 = DM(252, I1);
.GLOBAL wr_ufsc_loop_749_i0.;
wr_ufsc_loop_749_i0.:
      R15 = PASS R15;
      IF EQ JUMP (PC, 0x26);             // -> wr_ufsc_else_750_i0.
.GLOBAL b_458_i0.;
b_458_i0.:
      R0 = DM(96, I2);
      F2 = F10 - F13;
      F2 = F2 * F0;
      F4 = F13 + F2;
.GLOBAL wr_ufsc_fi_751_i0.;
wr_ufsc_fi_751_i0.:
      F12 = F4 * F7, R2 = DM(-32, I2);
      F12 = F14 - F12;
      F1 = F4 * F7;
      F1 = F1 * F2;
      F1 = F1 + F12;
      R9 = R9 - 1;
      R12 = DM(32, I2);
      F12 = F12 * F1;
      DM(0, I2) = R12;
      R12 = DM(I2, M6);
      IF NE JUMP (PC, -0x1c);             // -> wr_ufsc_loop_749_i0.
.GLOBAL wr_ufsc_fi_751_i0_x1129.;
wr_ufsc_fi_751_i0_x1129.:
      DM(-25, I1) = R4;
.GLOBAL wr_ufsc_else_748_i0.;
wr_ufsc_else_748_i0.:
      I12 = 0x82f1a8;                        // return address - 1: wr_ufsc_fi_753_i0. - 1
      JUMP (PC, 0x1a74);                   // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_else_750_i0.;
wr_ufsc_else_750_i0.:
      R4 = PASS R10;
      JUMP (PC, -0x1c);                   // -> wr_ufsc_fi_751_i0.
.GLOBAL wr_ufsc_else_742_i0.;
wr_ufsc_else_742_i0.:
      R0 = DM(-8, I1);
      R14 = DM(12, I1);
      R14 = R14 AND R0;
      IF NE JUMP (PC, 0xd);             // -> wr_ufsc_else_754_i0.
.GLOBAL b_459_i0.;
b_459_i0.:
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);             // -> wr_ufsc_else_754_i0.
.GLOBAL b_460_i0.;
b_460_i0.:
      I12 = 0x82fec6;                        // return address - 1: wr_ufsc_else_754_i0. - 1
      JUMP (PC, 0x2a0d);                   // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_else_754_i0.;
wr_ufsc_else_754_i0.:
      R12 = DM(972, I3);
      R12 = PASS R12;
      IF NE JUMP (PC, 0x36);             // -> wr_ufsc_else_757_i0.
.GLOBAL b_461_i0.;
b_461_i0.:
      I2 = -0x6efffd94;
      R7 = DM(7, I1);
      R10 = DM(251, I1);
      R13 = DM(257, I1);
      R9 = 0x20;
      R14 = DM(-32, I1);
      R15 = DM(252, I1);
.GLOBAL wr_ufsc_loop_758_i0.;
wr_ufsc_loop_758_i0.:
      R15 = PASS R15;
      IF EQ JUMP (PC, 0x26);             // -> wr_ufsc_else_759_i0.
.GLOBAL b_462_i0.;
b_462_i0.:
      F1 = F10 - F13;
      R12 = DM(96, I2);
      F1 = F1 * F12;
      F4 = F13 + F1;
.GLOBAL wr_ufsc_fi_760_i0.;
wr_ufsc_fi_760_i0.:
      F12 = F4 * F7, R2 = DM(-32, I2);
      F12 = F14 - F12;
      F0 = F4 * F7;
      F0 = F0 * F2;
      F0 = F0 + F12;
      R1 = DM(32, I2);
      F0 = F0 * F1;
      DM(0, I2) = R0;
      R9 = R9 - 1;
      R1 = DM(I2, M6);
      IF NE JUMP (PC, -0x1c);             // -> wr_ufsc_loop_758_i0.
.GLOBAL wr_ufsc_fi_760_i0_x1130.;
wr_ufsc_fi_760_i0_x1130.:
      DM(-25, I1) = R4;
.GLOBAL wr_ufsc_else_757_i0.;
wr_ufsc_else_757_i0.:
      I12 = 0x82f1a8;                        // return address - 1: wr_ufsc_fi_753_i0. - 1
      JUMP (PC, 0x1a1e);                   // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_else_759_i0.;
wr_ufsc_else_759_i0.:
      R4 = PASS R10;
      JUMP (PC, -0x1c);                   // -> wr_ufsc_fi_760_i0.
.GLOBAL wr_ufsc_else_281.;
wr_ufsc_else_281.:
      R10 = 0x0;
      DM(973, I3) = R10;
      JUMP (PC, -0xc52);                   // -> wr_ufsc_fi_284.
.GLOBAL wr_ufsc_else_289.;
wr_ufsc_else_289.:
      R13 = 0x461c4000;
      COMP(R0, R13);
      IF LT JUMP (PC, -0xb11);             // -> wr_ufsc_else_288.
.GLOBAL b_204.;
b_204.:
      DM(32, I1) = R12;
      JUMP (PC, -0xb16);                   // -> wr_ufsc_else_288.
.GLOBAL wr_ufsc_else_299.;
wr_ufsc_else_299.:
      I0 = -0x6efffd14;
      R5 = 0x0;
      R10 = PASS R2;
      LCNTR = R10, DO wr_ufsc_loop_302_e54. UNTIL LCE;
.GLOBAL wr_ufsc_loop_302.;
wr_ufsc_loop_302.:
      DM(I0, M6) = R5;
.GLOBAL wr_ufsc_loop_302_e54.;
wr_ufsc_loop_302_e54.:
      DM(I0, M6) = R5;
      JUMP (PC, -0xae1);                   // -> wr_ufsc_else_298.
.GLOBAL wr_ufsc_rt_bctl.;
wr_ufsc_rt_bctl.:
      R12 = I12;
      R13 = DM(-0x6fff07f8);
      R15 = 0x0;
      R1 = 0x3c010204;
      F13 = FLOAT R13 BY R15, R14 = DM(7, I1);
      DM(396, I1) = R12;
      F1 = F13 * F1, R13 = DM(6, I3);
      F13 = F14 * F13, R2 = DM(7, I1);
      R12 = DM(-0x6fff07f8);
      F13 = F13 + F2;
      F1 = F1 * F13;
      R14 = 0x3c010204;
      DM(385, I1) = R1;
      F12 = FLOAT R12 BY R15, R13 = DM(-32, I1);
      F12 = F12 * F14;
      R1 = 0x3f99999a;
      DM(-0x6fff0740) = R12;
      R12 = DM(-0x6fff07d4);
      F14 = FLOAT R12 BY R15;
      R12 = DM(385, I1);
      F13 = F13 - F12;
      F1 = F1 * F13;
      R12 = 0x3c010204;
      DM(-0x6fff074c) = R1;
      R1 = 0x3f4ccccd;
      F14 = F14 * F12;
      R12 = 0x3f19999a;
      F14 = F14 * F1;
      R1 = DM(-0x6fff07c4);
      F12 = F12 + F14;
      R13 = 0x7f;
      DM(51, I1) = R12;
      R14 = 0x3c010204;
      R13 = R13 - R1;
      R1 = -0x40800000;
      F12 = FLOAT R13 BY R15;
      R15 = 0x410a4d3c;
      F12 = F12 * F14;
      F1 = F1 * F12;
      F0 = F1 * F15;
      I12 = 0x82ff91;                        // return address - 1: wr_ufsc_ret_305. - 1
      JUMP (PC, 0x2808);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_305.;
wr_ufsc_ret_305.:
      R14 = DM(-0x6fff07cc);
      R15 = 0x0;
      R12 = DM(-0x6fff07d0);
      F1 = FLOAT R14 BY R15, R2 = DM(6, I3);
      F14 = FLOAT R12 BY R15;
      R12 = 0x3c010204;
      F1 = F1 * F12;
      F12 = F12 * F14;
      DM(-0x6fff073c) = R12;
      R13 = 0x42055555;
      F13 = F13 * F0;
      DM(388, I1) = R13;
      R13 = DM(-0x6fff07ec);
      F14 = FLOAT R13 BY R15, R13 = DM(6, I3);
      R12 = 0x3ef5c28f;
      F12 = F12 * F1;
      R1 = 0x3c010204;
      F1 = F1 * F14;
      R14 = 0x3ca3d70a;
      F12 = F12 + F14;
      DM(-0x6fff077c) = R12;
      R12 = 0x40e00000;
      F1 = F1 * F12;
      R12 = 0x3f19999a;
      F12 = F12 * F2;
      R14 = DM(-0x6fff07f8);
      F14 = FLOAT R14 BY R15;
      R2 = DM(-0x6fff07ec);
      F0 = FLOAT R2 BY R15;
      R2 = 0x3ecccccd;
      F12 = F12 + F2;
      F12 = F12 * F1;
      DM(-0x6fff0738) = R12;
      R12 = 0x3c010204;
      F14 = F14 * F12;
      F12 = F12 * F0;
      F13 = F13 * F14;
      DM(-0x6fff0758) = R12;
      R12 = DM(-0x6fff07a8);
      F1 = FLOAT R12 BY R15, R12 = DM(5, I1);
      R14 = 0x3c010204;
      F14 = F14 * F1;
      F12 = F12 * F14;
      DM(-0x6fff0730) = R12;
      R14 = DM(-0x6fff07a8);
      F1 = FLOAT R14 BY R15, R14 = DM(12, I1);
      R12 = 0x3f19999a;
      F12 = F12 * F13;
      DM(-0x6fff0734) = R12;
      R13 = DM(-0x6fff07c8);
      F13 = FLOAT R13 BY R15;
      R0 = 0x3c010204;
      F1 = F1 * F0;
      DM(-0x6fff072c) = R1;
      F13 = F13 * F0;
      DM(387, I1) = R13;
      R13 = DM(-0x6fff0794);
      R12 = LSHIFT R13 BY 2;
      R13 = LSHIFT R12 BY -7;
      R12 = MIN(R13, R14);
      DM(389, I1) = R12;
      R1 = DM(-0x6fff0790);
      F15 = FLOAT R1 BY R15;
      R13 = DM(-0x6fff078c);
      F15 = F15 * F0;
      DM(-0x6fff0714) = R15;
      R15 = 0x0;
      F14 = FLOAT R13 BY R15;
      F14 = F14 * F0;
      DM(382, I1) = R14;
      R12 = DM(-0x6fff07c0);
      F13 = FLOAT R12 BY R15;
      F13 = F13 * F0;
      R1 = DM(-0x6fff07e8);
      F1 = FLOAT R1 BY R15;
      R12 = 0x3fb33333;
      F12 = F12 * F13;
      R14 = 0x3c010204;
      DM(-0x6fff0728) = R12;
      F1 = F1 * F14;
      R13 = 0x3fc90fdb;
      F0 = F1 * F13;
      DM(-25, I1) = R0;
      I12 = 0x830055;                        // return address - 1: wr_ufsc_ret_306. - 1
      JUMP (PC, 0x27d9);                   // -> wr_ufsc_sub_cosp.
.GLOBAL wr_ufsc_ret_306.;
wr_ufsc_ret_306.:
      R1 = 0x0;
      F13 = MAX(F0, F1), R0 = DM(-25, I1);
      DM(-0x6fff0778) = R13;
      I12 = 0x830063;                        // return address - 1: wr_ufsc_ret_307. - 1
      JUMP (PC, 0x27e6);                   // -> wr_ufsc_sub_sinp.
.GLOBAL wr_ufsc_ret_307.;
wr_ufsc_ret_307.:
      R14 = DM(-0x6fff07e4);
      DM(-0x6fff0774) = R0;
      R0 = 0x410f73da;
      F1 = FLOAT R14 BY R1;
      R15 = 0x3c010204;
      F15 = F15 * F1;
      F0 = F0 * F15;
      I12 = 0x830079;                        // return address - 1: wr_ufsc_ret_308. - 1
      JUMP (PC, 0x2720);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_308.;
wr_ufsc_ret_308.:
      R13 = 0x3b83126f;
      F13 = F13 * F0;
      R15 = DM(-0x6fff07f4);
      DM(-0x6fff076c) = R13;
      R1 = 0x0;
      F12 = FLOAT R15 BY R1;
      R0 = 0x3c010204;
      F12 = F12 * F0;
      R15 = DM(-0x6fff07f0);
      DM(36, I1) = R12;
      F13 = FLOAT R15 BY R1;
      F13 = F13 * F0;
      R15 = DM(-0x6fff07b0);
      DM(-0x6fff0754) = R13;
      F14 = FLOAT R15 BY R1;
      F0 = F0 * F14;
      COMP(F0, F1), DM(-25, I1) = R0;
      IF LE JUMP (PC, 0x4e);             // -> wr_ufsc_else_309.
.GLOBAL b_212.;
b_212.:
      R13 = 0xda24260;
      F12 = MAX(F0, F13);
      R2 = PASS R0;
      R0 = PASS R12;
      I12 = 0x8300af;                        // return address - 1: wr_ufsc_ret_310. - 1
      JUMP (PC, 0x27b1);                   // -> wr_ufsc_sub_rsqrt.
.GLOBAL wr_ufsc_ret_310.;
wr_ufsc_ret_310.:
      F0 = F0 * F2;
.GLOBAL wr_ufsc_fi_311.;
wr_ufsc_fi_311.:
      R13 = DM(-0x6fff0788);
      R1 = 0x3c010204;
      R14 = 0x40d00000;
      R15 = DM(-0x6fff07b4);
      R12 = 0x0;
      F13 = FLOAT R13 BY R12;
      F15 = FLOAT R15 BY R12;
      F15 = F15 * F1;
      DM(-0x6fff0724) = R15;
      F13 = F13 * F1, R15 = DM(7, I1);
      DM(-0x6fff0720) = R13;
      R13 = DM(-0x6fff07a4);
      F13 = FLOAT R13 BY R12;
      F13 = F13 * F1;
      DM(-0x6fff0718) = R13;
      R13 = DM(-0x6fff07ac);
      F13 = FLOAT R13 BY R12;
      F13 = F13 * F1, R1 = DM(-25, I1);
      F1 = F1 * F0;
      F14 = F14 * F1;
      F14 = F14 + F15;
      DM(-0x6fff0750) = R14;
      DM(-0x6fff071c) = R13;
      R15 = DM(396, I1);
      I12 = R15;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_else_309.;
wr_ufsc_else_309.:
      R0 = PASS R1;
      JUMP (PC, -0x3e);                   // -> wr_ufsc_fi_311.
.GLOBAL wr_ufsc_rt_f0.;
wr_ufsc_rt_f0.:
      R12 = I12;
      R14 = DM(-0x6fff07d8);
      DM(397, I1) = R12;
      R15 = 0x0;
      R12 = 0x42800000;
      F1 = FLOAT R14 BY R15, R15 = DM(5, I3);
      F1 = F1 - F12;
      R13 = 0x3ec00000;
      F13 = F13 * F1;
      F13 = F13 + F15;
      R15 = 0x428a0000;
      F13 = F13 - F15, DM(-25, I1) = R13;
      R15 = 0x3daaaaab;
      F0 = F13 * F15;
      DM(-27, I1) = R0;
      I12 = 0x83011a;                        // return address - 1: wr_ufsc_ret_312. - 1
      JUMP (PC, 0x267f);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_312.;
wr_ufsc_ret_312.:
      R5 = 0x43dc0000;
      F5 = F5 * F0, R14 = DM(-27, I1);
      DM(50, I1) = R5;
      R10 = 0x410c8073;
      F10 = F10 + F14;
      R8 = DM(397, I1);
      DM(-0x6fff0780) = R10;
      I12 = R8;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_body_init.;
wr_ufsc_rt_body_init.:
      R9 = 0x0;
      R14 = DM(-13, I1);
      R4 = MAX(R14, R9), R13 = DM(-31, I1);
      R12 = 0x8;
      R4 = MIN(R4, R12), R15 = DM(12, I1);
      R14 = -0x6dfffd80;
      DM(0, I4) = R4;
      R10 = DM(0, I4);
      R0 = DM(0, I4);
      R5 = 0x0;
      R9 = MAX(R0, R5), R1 = DM(3, I1);
      R9 = MIN(R9, R12);
      R8 = LSHIFT R9 BY 2;
      R0 = R8 + R9;
      R9 = -0x6dfffd80;
      R7 = 0x0;
      R7 = MAX(R4, R7);
      R8 = MIN(R7, R12);
      R5 = LSHIFT R8 BY 2;
      R8 = R8 + R5;
      R8 = LSHIFT R8 BY 2;
      R7 = -0x6dfffd80;
      R2 = R8 + R7;
      R7 = 0x0;
      R4 = MAX(R10, R7);
      R10 = MIN(R4, R12);
      R7 = LSHIFT R10 BY 2;
      R5 = R10 + R7;
      R12 = R13 + R0;
      R10 = LSHIFT R12 BY 2;
      R12 = R14 + R10;
      I0 = R12;
      R14 = R15 + R5, R13 = DM(0, I0);
      R5 = LSHIFT R14 BY 2;
      DM(2, I4) = R13;
      I0 = R2;
      R2 = R9 + R5, R10 = DM(0, I0);
      DM(3, I4) = R10;
      I0 = R2;
      R4 = 0x0;
      R14 = DM(2, I4);
      COMP(F14, F4), R4 = DM(0, I0);
      DM(4, I4) = R4;
      DM(1, I4) = R1;
      R1 = 0x41800000;
      DM(8, I4) = R1;
      IF EQ JUMP (PC, 0xc);             // -> wr_ufsc_else_313.
.GLOBAL b_213.;
b_213.:
      R1 = 0x18;
      DM(1, I4) = R1;
      R2 = 0x42000000;
      DM(8, I4) = R2;
.GLOBAL wr_ufsc_else_313.;
wr_ufsc_else_313.:
      R0 = 0x37d9f143;
      R5 = DM(379, I1);
      F0 = F0 * F5, R12 = DM(-32, I1);
      DM(5, I4) = R0;
      R2 = 0x3089705f;
      DM(6, I4) = R2;
      DM(7, I4) = R12;
      R12 = 0x0;
      DM(9, I4) = R12;
      DM(39, I1) = R12;
      R0 = DM(0, I4);
      R13 = 0x4;
      COMP(R0, R13);
      IF NE JUMP (PC, 0x7);             // -> wr_ufsc_else_314.
.GLOBAL b_214.;
b_214.:
      R1 = DM(-31, I1);
      DM(39, I1) = R1;
.GLOBAL wr_ufsc_else_314.;
wr_ufsc_else_314.:
      R14 = DM(37, I1);
      R12 = 0x30;
      R14 = R14 + R12;
      I0 = R14;
      R5 = 0x0;
      R10 = 0x78;
      LCNTR = R10, DO wr_ufsc_loop_315_e55. UNTIL LCE;
.GLOBAL wr_ufsc_loop_315.;
wr_ufsc_loop_315.:
      DM(I0, M6) = R5;
.GLOBAL wr_ufsc_loop_315_e55.;
wr_ufsc_loop_315_e55.:
      DM(I0, M6) = R5;
.GLOBAL b_215.;
b_215.:
      R0 = DM(37, I1);
      R1 = R12 + R0, R10 = DM(3, I1);
      DM(-13, I1) = R1;
      R8 = -0x6efffb94;
      DM(6, I1) = R8;
      R7 = DM(-13, I1);
      DM(21, I1) = R10;
      R4 = PASS R5;
.GLOBAL wr_ufsc_loop_316.;
wr_ufsc_loop_316.:
      R1 = DM(0, I4);
      I0 = R7;
      R14 = LSHIFT R1 BY 4;
      R14 = R14 OR R4, R1 = DM(8, I3);
      R0 = LSHIFT R1 BY 13;
      R14 = R1 AND R0, DM(24, I1) = R14;
      R1 = R1 OR R0, R15 = DM(10, I1);
      R1 = R1 - R14;
      R0 = LSHIFT R1 BY -17;
      R2 = R1 AND R0;
      R0 = R0 OR R1;
      R0 = R0 - R2;
      R2 = LSHIFT R0 BY 5;
      R1 = R0 AND R2;
      R0 = R0 OR R2;
      R0 = R0 - R1;
      F0 = FLOAT R0 BY R15, DM(8, I3) = R0;
      R15 = LSHIFT R4 BY 2;
      R2 = -0x6dfffdc0;
      R2 = R15 + R2, R1 = DM(24, I1);
      I2 = R2;
      R2 = DM(0, I2);
      R15 = DM(379, I1);
      F15 = F2 * F15, R2 = DM(7, I1);
      F0 = F0 * F15, R14 = DM(-32, I1);
      R15 = 0x3e4ccccd;
      F15 = F15 * F0;
      R4 = PASS R4;
      IF EQ R0 = PASS R15;
      R13 = LSHIFT R1 BY 2;
      R15 = -0x6e000000;
      R15 = R15 + R13, R13 = DM(-7, I1);
      I2 = R15;
      F2 = F2 * F0, R9 = DM(0, I2);
      F14 = F14 - F2, R15 = DM(8, I1);
      F0 = F0 * F14, R12 = DM(-31, I1);
      R1 = 0x3fb8aa3b;
      F0 = F0 * F1;
      F0 = F0 + F9;
      R7 = R13 + R7, DM(0, I0) = R0;
      R8 = R8 + R15;
      R4 = R12 + R4;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x63);             // -> wr_ufsc_loop_316.
.GLOBAL wr_ufsc_loop_316_z.;
wr_ufsc_loop_316_z.:
      R8 = DM(-32, I1);
      R10 = PASS R5;
      R2 = PASS R10;
      R4 = PASS R12;
.GLOBAL wr_ufsc_loop_319.;
wr_ufsc_loop_319.:
      R12 = DM(8, I3);
      R1 = LSHIFT R12 BY 13;
      R13 = R12 OR R1, R0 = DM(-13, I1);
      R1 = R1 AND R12;
      R13 = R13 - R1;
      R12 = LSHIFT R13 BY -17;
      I0 = R0;
      R0 = R13 AND R12;
      R12 = R12 OR R13;
      R12 = R12 - R0, R15 = DM(10, I1);
      R1 = LSHIFT R12 BY 5;
      R0 = R12 AND R1;
      R1 = R1 OR R12;
      R1 = R1 - R0;
      F0 = FLOAT R1 BY R15, DM(8, I3) = R1;
      R1 = DM(8, I3);
      R12 = LSHIFT R1 BY 13;
      R0 = R1 AND R12, DM(20, I1) = R0;
      R1 = R1 OR R12;
      R1 = R1 - R0;
      R0 = LSHIFT R1 BY -17;
      R12 = R1 AND R0;
      R1 = R1 OR R0;
      R1 = R1 - R12;
      R0 = LSHIFT R1 BY 5;
      R12 = R1 AND R0, R14 = DM(20, I1);
      R1 = R1 OR R0;
      R1 = R1 - R12;
      F0 = FLOAT R1 BY R15, DM(8, I3) = R1;
      F0 = F0 + F14;
      R1 = DM(379, I1);
      R12 = 0x3f9cc471;
      R15 = 0x3dcccccd;
      F0 = F0 * F12;
      F1 = F15 * F1, DM(-25, I1) = R0;
      R12 = 0x3fb8aa3b;
      F1 = F1 * F12, R12 = DM(-23, I1);
      F0 = F0 * F1, R13 = DM(-24, I1);
      F0 = MAX(F0, F12), DM(-27, I1) = R1;
      F15 = MIN(F0, F13);
      R13 = TRUNC F15;
      F14 = FLOAT R13 BY R5;
      COMP(F15, F14);
      IF GE JUMP (PC, 0x5);             // -> wr_ufsc_else_974_i35.
.GLOBAL b_529_i35.;
b_529_i35.:
      F14 = F14 - F8;
      R13 = R13 - R4;
.GLOBAL wr_ufsc_else_974_i35.;
wr_ufsc_else_974_i35.:
      F1 = F15 - F14, R14 = DM(-22, I1);
      F14 = F14 * F1, R15 = DM(-20, I1);
      F0 = FLOAT R4 BY R13, R13 = DM(-21, I1);
      F13 = F13 + F14;
      F13 = F13 * F1, R14 = DM(-19, I1);
      F15 = F15 + F13;
      F15 = F15 * F1, R13 = DM(-18, I1);
      F14 = F14 + F15;
      F14 = F14 * F1;
      F14 = F14 + F13;
      F14 = F14 * F1;
      F14 = F14 + F8;
      F0 = F0 * F14;
      DM(1, I0) = R0;
      R0 = DM(39, I1);
      R12 = PASS R4;
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x29);             // -> wr_ufsc_else_322.
.GLOBAL b_218.;
b_218.:
      R2 = PASS R2;
      IF NE JUMP (PC, 0xb);             // -> wr_ufsc_else_323.
.GLOBAL b_219.;
b_219.:
      R0 = DM(1, I0);
      R15 = 0x3da3d70a;
      F0 = F0 * F15;
      DM(1, I0) = R0;
.GLOBAL wr_ufsc_else_323.;
wr_ufsc_else_323.:
      COMP(R2, R12);
      IF NE JUMP (PC, 0xb);             // -> wr_ufsc_else_324.
.GLOBAL b_220.;
b_220.:
      R0 = DM(1, I0);
      R13 = 0x3e3851ec;
      F13 = F13 * F0;
      DM(1, I0) = R13;
.GLOBAL wr_ufsc_else_324.;
wr_ufsc_else_324.:
      R15 = 0x2;
      COMP(R2, R15);
      IF NE JUMP (PC, 0xb);             // -> wr_ufsc_else_322.
.GLOBAL b_221.;
b_221.:
      R1 = DM(1, I0);
      R15 = 0x3ee66666;
      F1 = F1 * F15;
      DM(1, I0) = R1;
.GLOBAL wr_ufsc_else_322.;
wr_ufsc_else_322.:
      R15 = DM(-13, I1);
      R12 = DM(6, I1);
      R14 = DM(-7, I1);
      R14 = R14 + R15, DM(3, I0) = R8;
      DM(-13, I1) = R14;
      R13 = DM(8, I1);
      R13 = R13 + R12, R1 = DM(21, I1);
      DM(6, I1) = R13;
      R12 = PASS R2;
      R2 = R12 + R4;
      R14 = R1 - 1;
      DM(21, I1) = R14;
      IF NE JUMP (PC, -0xbf);             // -> wr_ufsc_loop_319.
.GLOBAL wr_ufsc_else_322_x1136.;
wr_ufsc_else_322_x1136.:
      DM(-8, I1) = R2;
      R14 = DM(2, I4);
      R1 = PASS R5;
      COMP(F14, F1);
      IF EQ JUMP (PC, 0x2fb);             // -> wr_ufsc_else_326.
.GLOBAL b_223.;
b_223.:
      R0 = DM(0, I4);
      R12 = MAX(R0, R1), DM(-8, I1) = R1;
      R13 = 0x8;
      R13 = MIN(R12, R13), R15 = DM(3, I1);
      R14 = 0x2;
      R2 = LSHIFT R13 BY 2;
      R2 = R13 + R2, DM(21, I1) = R15;
      R2 = R14 + R2, R9 = DM(-32, I1);
      R13 = LSHIFT R2 BY 2;
      R14 = -0x6dfffd80;
      R13 = R13 + R14;
      I0 = R13;
      R13 = DM(37, I1);
      R2 = DM(0, I0);
      DM(34, I1) = R2;
      R14 = -0x6efffb94;
      R2 = 0x30;
      R13 = R13 + R2, DM(6, I1) = R14;
      DM(-13, I1) = R13;
      R8 = DM(-13, I1);
      R7 = PASS R1;
.GLOBAL wr_ufsc_loop_327.;
wr_ufsc_loop_327.:
      R2 = DM(0, I4);
      R1 = LSHIFT R2 BY 4;
      R1 = R1 OR R7, R2 = DM(8, I3);
      R12 = LSHIFT R2 BY 13;
      R14 = R2 OR R12;
      R2 = R2 AND R12;
      R2 = R14 - R2;
      R12 = LSHIFT R2 BY -17;
      R13 = R2 OR R12;
      R2 = R2 AND R12;
      R2 = R13 - R2;
      I0 = R8;
      R12 = LSHIFT R1 BY 2;
      R1 = LSHIFT R2 BY 5;
      R0 = R2 AND R1, R14 = DM(-23, I1);
      R13 = -0x6e000000;
      R12 = R12 + R13;
      I2 = R12;
      R12 = -0x18;
      R1 = R2 OR R1, R10 = DM(0, I2);
      F2 = MAX(F10, F14), R14 = DM(-24, I1);
      R1 = R1 - R0;
      F15 = MIN(F2, F14), DM(8, I3) = R1;
      R13 = TRUNC F15;
      R0 = LSHIFT R1 BY -8;
      F10 = FLOAT R0 BY R12;
      F14 = FLOAT R13 BY R5;
      COMP(F15, F14);
      IF GE JUMP (PC, 0x5);             // -> wr_ufsc_else_974_i37.
.GLOBAL b_529_i37.;
b_529_i37.:
      F14 = F14 - F9;
      R13 = R13 - R4;
.GLOBAL wr_ufsc_else_974_i37.;
wr_ufsc_else_974_i37.:
      F1 = F15 - F14, R2 = DM(-22, I1);
      F12 = F2 * F1, R15 = DM(-21, I1);
      F12 = F12 + F15, R14 = DM(-20, I1);
      F12 = F12 * F1, R15 = DM(-19, I1);
      F14 = F14 + F12;
      F14 = F14 * F1, R12 = DM(-18, I1);
      F14 = F14 + F15;
      F14 = F14 * F1, R0 = DM(31, I1);
      F12 = F12 + F14;
      F12 = F12 * F1, R15 = DM(6, I1);
      F2 = FLOAT R4 BY R13, R1 = DM(-7, I1);
      R8 = R8 + R1;
      F12 = F12 + F9, R14 = DM(8, I1);
      F2 = F2 * F12;
      R15 = R14 + R15, DM(-27, I1) = R2;
      F2 = F0 * F2, R0 = DM(21, I1);
      R14 = DM(2, I4);
      F2 = F2 * F14, DM(6, I1) = R15;
      R14 = 0x3f4ccccd;
      F14 = F14 * F10;
      R10 = 0x3f19999a;
      F14 = F14 + F10;
      R15 = DM(34, I1);
      F2 = F2 * F14;
      F10 = MIN(F2, F15);
      R13 = 0x3e19999a;
      F14 = MAX(F10, F13), DM(-28, I1) = R10;
      DM(2, I0) = R14;
      R10 = PASS R7;
      R7 = R10 + R4;
      R10 = R0 - 1;
      DM(21, I1) = R10;
      IF NE JUMP (PC, -0x8a);             // -> wr_ufsc_loop_327.
.GLOBAL b_224.;
b_224.:
      R9 = DM(3, I1);
      R10 = DM(-31, I1);
      DM(21, I1) = R9;
      R2 = -0x6efffb94;
      DM(6, I1) = R2;
      R7 = DM(7, I1);
      R4 = DM(-13, I1);
      R8 = PASS R5;
      LCNTR = R9, DO wr_ufsc_loop_330_e56. UNTIL LCE;
.GLOBAL wr_ufsc_loop_330.;
wr_ufsc_loop_330.:
      I0 = R4;
      I2 = R2;
      R8 = R10 + R8, R0 = DM(8, I3);
      R12 = LSHIFT R0 BY 13;
      R14 = R0 AND R12, R13 = DM(-7, I1);
      R12 = R0 OR R12, R15 = DM(8, I1);
      R12 = R12 - R14;
      R0 = LSHIFT R12 BY -17;
      R14 = R12 AND R0;
      R12 = R12 OR R0;
      R12 = R12 - R14;
      R0 = LSHIFT R12 BY 5;
      R14 = R12 AND R0;
      R12 = R12 OR R0;
      R12 = R12 - R14;
      R4 = R13 + R4, DM(8, I3) = R12;
      R13 = LSHIFT R12 BY -8;
      R12 = -0x18;
      F1 = FLOAT R13 BY R12, R0 = DM(1, I0);
      F1 = F1 * F7;
      F1 = F1 + F7;
      F0 = F0 * F1;
.GLOBAL wr_ufsc_loop_330_e56.;
wr_ufsc_loop_330_e56.:
      R2 = R15 + R2, DM(0, I2) = R0;
.GLOBAL b_225.;
b_225.:
      R15 = DM(4, I4);
      R9 = DM(-0x6fff073c);
      F9 = F9 + F15, R15 = DM(-32, I1);
      F9 = MAX(F9, F5), R0 = DM(-30, I1);
      F12 = MIN(F9, F15), R7 = DM(-32, I1);
      DM(20, I1) = R12;
      R13 = DM(20, I1);
      F15 = F15 - F13;
      F15 = F15 * F15, DM(20, I1) = R15;
      R1 = 0x40800000;
      F15 = F1 * F15, R1 = DM(20, I1);
      R9 = 0x3c75c28f;
      F12 = F1 * F1;
      F15 = F15 + F9;
      F12 = F12 * F1;
      DM(34, I1) = R15;
      F12 = F12 * F0;
      R4 = DM(3, I4);
      R9 = 0x3b03126f;
      F9 = F9 + F12;
      DM(39, I1) = R9;
      R8 = PASS R10;
.GLOBAL wr_ufsc_loop_332.;
wr_ufsc_loop_332.:
      R12 = DM(-13, I1);
      I2 = R12;
      R1 = DM(51, I1);
      R2 = DM(0, I2);
      F9 = F1 * F2, R12 = DM(-23, I1);
      F10 = MAX(F9, F12), R12 = DM(-24, I1);
      F15 = MIN(F10, F12), R1 = DM(6, I1);
      R13 = TRUNC F15, DM(20, I1) = R9;
      F14 = FLOAT R13 BY R5;
      I0 = R1;
      COMP(F15, F14);
      IF GE JUMP (PC, 0x5);             // -> wr_ufsc_else_974_i39.
.GLOBAL b_529_i39.;
b_529_i39.:
      F14 = F14 - F7;
      R13 = R13 - R8;
.GLOBAL wr_ufsc_else_974_i39.;
wr_ufsc_else_974_i39.:
      F1 = F15 - F14, R14 = DM(-22, I1);
      F14 = F14 * F1, R10 = DM(-21, I1);
      F10 = F14 + F10, R14 = DM(-20, I1);
      F10 = F10 * F1;
      F10 = F10 + F14, R14 = DM(-19, I1);
      F10 = F10 * F1;
      F10 = F10 + F14, R12 = DM(-18, I1);
      F10 = F10 * F1;
      F12 = F12 + F10;
      F12 = F12 * F1;
      F12 = F12 + F7;
      F13 = FLOAT R8 BY R13, R1 = DM(31, I1);
      F15 = F12 * F13;
      F1 = F15 * F1, DM(24, I1) = R15;
      R13 = 0x41700000;
      F10 = MAX(F1, F13), R12 = DM(11, I1);
      R1 = 0x3a83126f;
      F12 = MIN(F10, F12);
      F1 = F1 * F12;
      R9 = DM(39, I1);
      F9 = F9 * F1;
      R13 = DM(34, I1);
      F9 = F9 + F13;
      F1 = F1 * F9;
      R0 = DM(40, I1);
      F1 = F1 + F7;
      F0 = F0 * F1;
      R14 = 0x447a0000;
      F14 = MIN(F0, F14);
      COMP(F4, F7), DM(25, I1) = R14;
      IF NE JUMP (PC, 0x15b);             // -> wr_ufsc_else_334.
.GLOBAL b_226.;
b_226.:
      R9 = PASS R15;
.GLOBAL wr_ufsc_fi_335.;
wr_ufsc_fi_335.:
      R0 = DM(7, I1);
      R10 = DM(33, I1);
      F0 = F10 * F0, R1 = DM(-12, I1);
      F0 = F9 * F0, R12 = DM(-11, I1);
      R10 = TRUNC F0, R2 = DM(-14, I1);
      F10 = FLOAT R10 BY R5, R14 = DM(-10, I1);
      F13 = F10 - F7, R15 = DM(20, I1);
      COMP(F0, F10);
      IF GE R13 = PASS R10;
      F0 = F0 - F13;
      F10 = F0 * F1, R1 = DM(-23, I1);
      F10 = MAX(F10, F5), R0 = DM(-24, I1);
      F10 = MIN(F10, F12);
      R12 = TRUNC F10, R9 = DM(-17, I1);
      R12 = MAX(R12, R5);
      R12 = MIN(R12, R2);
      R2 = LSHIFT R12 BY 2;
      R2 = R14 + R2;
      I5 = R2;
      F12 = FLOAT R12 BY R5;
      F10 = F10 - F12;
      R12 = DM(1, I5);
      R13 = DM(0, I5);
      F12 = F12 - F13;
      F10 = F10 * F12;
      F10 = F10 + F13;
      R2 = DM(41, I1);
      R9 = R9 AND R10;
      R10 = -0x40cccccd;
      F2 = F2 * F10;
      F2 = F2 * F15;
      F10 = MAX(F2, F1);
      F15 = MIN(F10, F0);
      R13 = TRUNC F15;
      F14 = FLOAT R13 BY R5;
      COMP(F15, F14);
      IF GE JUMP (PC, 0x5);             // -> wr_ufsc_else_974_i43.
.GLOBAL b_529_i43.;
b_529_i43.:
      F14 = F14 - F7;
      R13 = R13 - R8;
.GLOBAL wr_ufsc_else_974_i43.;
wr_ufsc_else_974_i43.:
      F1 = F15 - F14, R12 = DM(-22, I1);
      F12 = F12 * F1, R10 = DM(-21, I1);
      F10 = F12 + F10, R15 = DM(-20, I1);
      F10 = F10 * F1, R12 = DM(-19, I1);
      F10 = F10 + F15, R15 = DM(-18, I1);
      F10 = F10 * F1, R14 = DM(1, I2);
      F10 = F10 + F12, R12 = DM(0, I0);
      F12 = F14 + F12, R2 = DM(25, I1);
      F10 = F10 * F1;
      F10 = F10 + F15;
      R14 = LSHIFT R2 BY -1;
      F1 = F1 * F10;
      R10 = 0x5f3759df;
      R10 = R10 - R14, R14 = DM(7, I1);
      F1 = F1 + F7;
      F2 = F2 * F14;
      F13 = FLOAT R8 BY R13;
      F14 = F10 * F10;
      F13 = F13 * F1;
      F14 = F14 * F2;
      F9 = F9 * F13;
      R15 = 0x3fc00000;
      F14 = F15 - F14;
      F10 = F10 * F14;
      F9 = F9 * F12;
      F1 = F10 * F10, R0 = DM(24, I1);
      F1 = F1 * F2, R14 = DM(31, I1);
      F0 = F0 * F14, R14 = DM(11, I1);
      F13 = F15 - F1, DM(-25, I1) = R0;
      F13 = F13 * F10;
      F12 = F13 * F13;
      F12 = F12 * F2;
      F15 = F15 - F12;
      F15 = F15 * F13;
      F15 = F15 * F9;
      COMP(F0, F14), DM(1, I0) = R15;
      IF GE JUMP (PC, 0xee);             // -> wr_ufsc_else_341.
.GLOBAL b_227.;
b_227.:
      R2 = 0x41700000;
      COMP(F0, F2);
      IF GT JUMP (PC, 0x8);             // -> wr_ufsc_fi_343.
.GLOBAL b_228.;
b_228.:
      R15 = -0x40800000;
      DM(1, I0) = R15;
.GLOBAL wr_ufsc_fi_343.;
wr_ufsc_fi_343.:
      R9 = DM(-13, I1);
      R12 = DM(6, I1);
      R10 = DM(21, I1);
      R0 = DM(-8, I1);
      R0 = R8 + R0, DM(2, I0) = R5;
      R1 = DM(-7, I1);
      R1 = R9 + R1, DM(-8, I1) = R0;
      R9 = DM(8, I1);
      R9 = R9 + R12, DM(-13, I1) = R1;
      R14 = R10 - 1;
      DM(6, I1) = R9;
      DM(21, I1) = R14;
      IF NE JUMP (PC, -0x11f);             // -> wr_ufsc_loop_332.
.GLOBAL b_229.;
b_229.:
      R1 = 0x8;
      DM(0, I1) = R1;
.GLOBAL wr_ufsc_loop_344.;
wr_ufsc_loop_344.:
      R13 = DM(37, I1);
      R0 = 0x30;
      R13 = R13 + R0, R10 = DM(3, I1);
      DM(-13, I1) = R13;
      R4 = -0x6efffb94;
      R7 = DM(-4, I1);
      R9 = DM(-13, I1);
      R14 = DM(-31, I1);
      R15 = DM(8, I1);
      R8 = -0x1;
      R2 = PASS R5;
.GLOBAL wr_ufsc_loop_345.;
wr_ufsc_loop_345.:
      I0 = R4;
      R0 = DM(2, I0);
      COMP(F0, F5);
      IF NE JUMP (PC, 0xa);             // -> wr_ufsc_else_346.
.GLOBAL b_230.;
b_230.:
      R8 = PASS R8;
      IF GE JUMP (PC, 0xa6);             // -> wr_ufsc_else_347.
.GLOBAL b_231.;
b_231.:
      R7 = DM(1, I0);
      R8 = PASS R2;
.GLOBAL wr_ufsc_else_346.;
wr_ufsc_else_346.:
      R4 = R15 + R4, R1 = DM(-7, I1);
      R9 = R9 + R1;
      R2 = R14 + R2;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x16);             // -> wr_ufsc_loop_345.
.GLOBAL wr_ufsc_else_346_x1134.;
wr_ufsc_else_346_x1134.:
      R10 = LSHIFT R8 BY 2;
      R4 = LSHIFT R8 BY 4;
      R10 = R10 + R4, DM(-4, I1) = R7;
      R7 = -0x6efffb94;
      R10 = R10 + R7, R2 = DM(0, I1);
      I0 = R10;
      R9 = DM(-32, I1);
      DM(2, I0) = R9;
      R13 = R2 - 1;
      DM(0, I1) = R13;
      IF NE JUMP (PC, -0x48);             // -> wr_ufsc_loop_344.
.GLOBAL b_234.;
b_234.:
      R13 = DM(37, I1);
      R1 = 0x2b0;
      R1 = R13 + R1, R9 = DM(3, I1);
      DM(34, I1) = R1;
      R10 = DM(34, I1);
      R15 = DM(-32, I1);
      R7 = DM(-7, I1);
      R4 = DM(-13, I1);
      R2 = -0x6efffb94;
      R8 = PASS R5;
.GLOBAL wr_ufsc_loop_350.;
wr_ufsc_loop_350.:
      I0 = R4;
      I5 = R2;
      R13 = DM(2, I5);
      R1 = PASS R15;
      COMP(F13, F1);
      IF NE JUMP (PC, 0x6a);             // -> wr_ufsc_else_351.
.GLOBAL b_235.;
b_235.:
      I2 = R10;
      R10 = R10 + R7, R0 = DM(0, I0);
      DM(0, I2) = R0;
      R12 = DM(2, I0);
      DM(2, I2) = R12;
      R0 = DM(0, I5);
      DM(1, I2) = R0;
      DM(3, I2) = R1;
.GLOBAL wr_ufsc_fi_352.;
wr_ufsc_fi_352.:
      R8 = R14 + R8, R13 = DM(8, I1);
      R2 = R13 + R2, DM(2, I0) = R5;
      R12 = PASS R4;
      R4 = R12 + R7;
      R9 = R9 - 1;
      IF NE JUMP (PC, -0x26);             // -> wr_ufsc_loop_350.
.GLOBAL wr_ufsc_fi_352_x1128.;
wr_ufsc_fi_352_x1128.:
      DM(21, I1) = R9;
      DM(-8, I1) = R8;
.GLOBAL wr_ufsc_else_326.;
wr_ufsc_else_326.:
      JUMP (M14, I12);
.GLOBAL wr_ufsc_else_334.;
wr_ufsc_else_334.:
      R1 = DM(20, I1);
      F1 = F1 * F4, R12 = DM(-23, I1);
      F9 = MAX(F1, F12), R12 = DM(-24, I1);
      F15 = MIN(F9, F12);
      R13 = TRUNC F15;
      F14 = FLOAT R13 BY R5;
      COMP(F15, F14);
      IF GE JUMP (PC, 0x5);             // -> wr_ufsc_else_974_i40.
.GLOBAL b_529_i40.;
b_529_i40.:
      F14 = F14 - F7;
      R13 = R13 - R8;
.GLOBAL wr_ufsc_else_974_i40.;
wr_ufsc_else_974_i40.:
      F1 = F15 - F14, R12 = DM(-22, I1);
      F12 = F12 * F1, R10 = DM(-21, I1);
      F0 = FLOAT R8 BY R13, R15 = DM(-19, I1);
      F12 = F12 + F10, R10 = DM(-18, I1);
      F12 = F12 * F1, R14 = DM(-20, I1);
      F14 = F14 + F12;
      F14 = F14 * F1;
      F15 = F15 + F14;
      F15 = F15 * F1;
      F15 = F15 + F10;
      F15 = F15 * F1;
      F15 = F15 + F7;
      F9 = F15 * F0;
      JUMP (PC, -0x183);                   // -> wr_ufsc_fi_335.
.GLOBAL wr_ufsc_else_341.;
wr_ufsc_else_341.:
      R15 = -0x40800000;
      DM(1, I0) = R15;
      JUMP (PC, -0xe4);                   // -> wr_ufsc_fi_343.
.GLOBAL wr_ufsc_else_347.;
wr_ufsc_else_347.:
      R12 = DM(1, I0);
      COMP(F12, F7);
      IF LE JUMP (PC, -0xa3);             // -> wr_ufsc_else_346.
.GLOBAL b_232.;
b_232.:
      R7 = DM(1, I0);
      R8 = PASS R2;
      JUMP (PC, -0xa9);                   // -> wr_ufsc_else_346.
.GLOBAL wr_ufsc_else_351.;
wr_ufsc_else_351.:
      R13 = DM(1, I0);
      R1 = DM(0, I5);
      F13 = F13 + F1, R1 = DM(-30, I1);
      DM(1, I0) = R13;
      DM(3, I0) = R1;
      JUMP (PC, -0x61);                   // -> wr_ufsc_fi_352.
.GLOBAL wr_ufsc_rt_exc_init.;
wr_ufsc_rt_exc_init.:
      R13 = 0x2;
      R1 = DM(-13, I1);
      R12 = 0x0;
      R2 = DM(-31, I1);
      R15 = I12;
      DM(398, I1) = R15;
      R15 = 0x0;
      DM(2, I0) = R15;
      R14 = 0x5;
      R0 = 0x0;
      R1 = MAX(R1, R0), DM(3, I0) = R15;
      R1 = MIN(R1, R14), DM(7, I0) = R15;
      DM(6, I0) = R15;
      COMP(R1, R13), DM(4, I0) = R2;
      IF EQ R12 = PASS R2;
      COMP(R1, R2), DM(0, I0) = R1;
      IF EQ R12 = PASS R2;
      R0 = DM(-0x6fff07a0);
      DM(1, I0) = R12;
      R14 = DM(6, I3);
      DM(33, I0) = R14;
      R14 = 0x0;
      DM(5, I0) = R14;
      R2 = PASS R12;
      R0 = PASS R0;
      IF LE JUMP (PC, 0x21);             // -> wr_ufsc_else_355.
.GLOBAL b_238.;
b_238.:
      R14 = 0x0;
      F1 = FLOAT R0 BY R14;
      R15 = 0x42fe0000;
      F1 = MIN(F1, F15);
      R12 = 0x3c010204;
      F1 = F1 * F12;
      R14 = 0x41349a78;
      F0 = F1 * F14;
      I12 = 0x8306c4;                        // return address - 1: wr_ufsc_ret_356. - 1
      JUMP (PC, 0x20d5);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_356.;
wr_ufsc_ret_356.:
      R12 = 0x3951b717;
      F0 = F0 * F12;
      DM(5, I0) = R0;
.GLOBAL wr_ufsc_else_355.;
wr_ufsc_else_355.:
      R2 = PASS R2;
      IF NE JUMP (PC, 0x6f);             // -> wr_ufsc_else_357.
.GLOBAL b_239.;
b_239.:
      R8 = DM(37, I1);
      R13 = 0x88;
      R8 = R8 + R13;
      I4 = R8;
      I12 = 0x8306db;                        // return address - 1: wr_ufsc_rret_358. - 1
      JUMP (PC, 0xc3a);                   // -> wr_ufsc_rt_gen_init.
.GLOBAL wr_ufsc_rret_358.;
wr_ufsc_rret_358.:
      R0 = DM(5, I0);
      R15 = 0x0;
      COMP(F0, F15);
      IF LE JUMP (PC, 0x5a);             // -> wr_ufsc_else_357.
.GLOBAL b_240.;
b_240.:
      R15 = 0x473b8000;
      R12 = 0x2;
      R14 = -0x1;
      F15 = F15 * F0;
      R13 = TRUNC F15, DM(-25, I1) = R15;
      R8 = MAX(R13, R12);
      R13 = R14 + R8, DM(15, I0) = R8;
      R15 = 0x0;
      R13 = R8 + R8, DM(20, I1) = R13;
      R13 = R14 + R13, R12 = DM(20, I1);
      F14 = FLOAT R12 BY R15, DM(24, I1) = R13;
      F12 = FLOAT R8 BY R15, R13 = DM(24, I1);
      F14 = F14 * F12;
      F1 = FLOAT R13 BY R15;
      F0 = F14 * F1;
      I12 = 0x83070c;                        // return address - 1: wr_ufsc_ret_360. - 1
      JUMP (PC, 0x210a);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_360.;
wr_ufsc_ret_360.:
      R12 = DM(5, I1);
      R13 = 0x0;
      F1 = FLOAT R8 BY R13, DM(20, I0) = R13;
      F2 = F12 * F0, DM(21, I0) = R13;
      F12 = F1 * F1, DM(22, I0) = R13;
      DM(24, I0) = R13;
      DM(25, I0) = R13;
      DM(26, I0) = R13;
      DM(19, I0) = R13;
      DM(17, I0) = R1;
      DM(16, I0) = R2;
      R13 = DM(37, I1);
      R15 = 0x128;
      R15 = R15 + R13, DM(23, I0) = R8;
      DM(18, I0) = R12;
      I4 = R15;
      I12 = 0x830736;                        // return address - 1: wr_ufsc_rret_361. - 1
      JUMP (PC, 0xbdf);                   // -> wr_ufsc_rt_gen_init.
.GLOBAL wr_ufsc_rret_361.;
wr_ufsc_rret_361.:
      R15 = DM(-31, I1);
      DM(6, I0) = R15;
.GLOBAL wr_ufsc_else_357.;
wr_ufsc_else_357.:
      R1 = DM(-32, I1);
      R12 = 0x0;
      R0 = DM(0, I0);
      DM(27, I0) = R1;
      R14 = 0x2;
      DM(28, I0) = R1;
      COMP(R0, R14), DM(30, I0) = R12;
      DM(31, I0) = R12;
      DM(29, I0) = R12;
      IF NE JUMP (PC, 0x14);             // -> wr_ufsc_else_362.
.GLOBAL b_241.;
b_241.:
      I12 = 0x830756;                        // return address - 1: wr_ufsc_ret_363. - 1
      JUMP (PC, 0x212c);                   // -> wr_ufsc_sub_vu01.
.GLOBAL wr_ufsc_ret_363.;
wr_ufsc_ret_363.:
      R1 = 0x3e22f983;
      R12 = DM(5, I1);
      F0 = F0 * F12, DM(-25, I1) = R0;
      F0 = F0 * F1;
      DM(29, I0) = R0;
.GLOBAL wr_ufsc_else_362.;
wr_ufsc_else_362.:
      R1 = DM(398, I1);
      I12 = R1;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_exc_block.;
wr_ufsc_rt_exc_block.:
      R1 = I12;
      DM(390, I1) = R1;
      R10 = DM(3, I1);
      I2 = -0x6efffe14;
      R5 = 0x0;
      LCNTR = R10, DO wr_ufsc_loop_377_e57. UNTIL LCE;
.GLOBAL wr_ufsc_loop_377.;
wr_ufsc_loop_377.:
      DM(I2, M6) = R5;
.GLOBAL wr_ufsc_loop_377_e57.;
wr_ufsc_loop_377_e57.:
      DM(I2, M6) = R5;
.GLOBAL wr_ufsc_loop_377_z.;
wr_ufsc_loop_377_z.:
      R15 = DM(5, I0);
      R10 = PASS R5;
      COMP(F15, F10);
      IF LE JUMP (PC, 0xa6);             // -> wr_ufsc_else_378.
.GLOBAL b_246.;
b_246.:
      R13 = DM(1, I0);
      R13 = PASS R13;
      IF EQ JUMP (PC, 0x55);             // -> wr_ufsc_else_379.
.GLOBAL b_247.;
b_247.:
      R15 = DM(-0x6fff076c);
      DM(6, I1) = R15;
      R13 = DM(-0x6fff0750);
      DM(-13, I1) = R13;
      R12 = DM(-0x6fff0754);
      DM(381, I1) = R12;
      R12 = DM(36, I1);
      DM(39, I1) = R12;
      R15 = DM(-0x6fff0758);
      DM(24, I1) = R15;
      R15 = DM(-0x6fff07f4);
      DM(34, I1) = R15;
      R0 = DM(50, I1);
      DM(20, I1) = R0;
.GLOBAL wr_ufsc_fi_382.;
wr_ufsc_fi_382.:
      R0 = DM(6, I1);
      R15 = 0x40800000;
      F15 = F0 * F15, R14 = DM(5, I0);
      R0 = 0x3c23d70a;
      F0 = F0 + F15;
      F0 = F0 + F14;
      R14 = 0x473b8000;
      F14 = F14 * F0;
      R1 = TRUNC F14, R12 = DM(3, I0);
      DM(4, I0) = R1;
      DM(32, I0) = R5;
      R14 = DM(4, I0);
      COMP(R12, R14);
      IF LT JUMP (PC, 0x85);             // -> wr_ufsc_else_383.
.GLOBAL b_249.;
b_249.:
      R15 = 0x20;
      R14 = DM(3, I0);
      R1 = DM(-31, I1);
      R8 = R15 + R14, DM(2, I0) = R1;
      DM(3, I0) = R8;
.GLOBAL wr_ufsc_fi_384.;
wr_ufsc_fi_384.:
      R1 = DM(390, I1);
      I12 = R1;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_else_379.;
wr_ufsc_else_379.:
      R13 = DM(7, I0);
      R13 = PASS R13;
      IF NE JUMP (PC, 0x28);             // -> wr_ufsc_else_381.
.GLOBAL b_248.;
b_248.:
      R12 = DM(-0x6fff0750);
      R14 = DM(-0x6fff07f4);
      R13 = DM(-0x6fff0754);
      R1 = DM(-0x6fff076c);
      DM(9, I0) = R12;
      R0 = DM(50, I1);
      DM(12, I0) = R14;
      R15 = DM(36, I1);
      DM(11, I0) = R15;
      R12 = DM(-0x6fff0758);
      DM(10, I0) = R13;
      R14 = DM(-31, I1);
      DM(7, I0) = R14;
      DM(8, I0) = R1;
      DM(13, I0) = R12;
      DM(14, I0) = R0;
.GLOBAL wr_ufsc_else_381.;
wr_ufsc_else_381.:
      R14 = DM(9, I0);
      R1 = DM(8, I0);
      DM(-13, I1) = R14;
      R12 = DM(10, I0);
      DM(6, I1) = R1;
      R15 = DM(11, I0);
      DM(39, I1) = R15;
      DM(381, I1) = R12;
      R0 = DM(12, I0);
      R1 = DM(13, I0);
      DM(24, I1) = R1;
      DM(34, I1) = R0;
      R13 = DM(14, I0);
      DM(20, I1) = R13;
      JUMP (PC, -0x78);                   // -> wr_ufsc_fi_382.
.GLOBAL wr_ufsc_else_378.;
wr_ufsc_else_378.:
      R14 = DM(-0x6fff076c);
      DM(6, I1) = R14;
      R1 = DM(-0x6fff0750);
      DM(-13, I1) = R1;
      R13 = DM(-0x6fff0754);
      DM(381, I1) = R13;
      R13 = DM(36, I1);
      R1 = DM(-0x6fff0758);
      DM(39, I1) = R13;
      DM(24, I1) = R1;
      R1 = DM(-0x6fff07f4);
      DM(34, I1) = R1;
      R0 = DM(50, I1);
      DM(20, I1) = R0;
      JUMP (PC, -0x9d);                   // -> wr_ufsc_fi_382.
.GLOBAL wr_ufsc_else_383.;
wr_ufsc_else_383.:
      R12 = DM(2, I0);
      R12 = PASS R12;
      IF EQ JUMP (PC, 0x11);             // -> wr_ufsc_else_385.
.GLOBAL b_250.;
b_250.:
      R14 = DM(3, I0);
      R0 = DM(-31, I1);
      R13 = 0x20;
      R8 = R13 + R14, DM(2, I0) = R0;
      DM(3, I0) = R8;
      JUMP (PC, -0x88);                   // -> wr_ufsc_fi_384.
.GLOBAL wr_ufsc_else_385.;
wr_ufsc_else_385.:
      R14 = DM(1, I0);
      R14 = PASS R14;
      IF EQ JUMP (PC, 0x258);             // -> wr_ufsc_else_387.
.GLOBAL b_251.;
b_251.:
      R1 = DM(-0x6fff076c);
      R0 = 0x473b8000;
      F1 = F1 * F0;
      R0 = 0x3f19999a;
      R14 = 0x3f7fe940;
      DM(-9, I1) = R1;
      R12 = DM(33, I0);
      F15 = F0 * F12, DM(-29, I1) = R14;
      R1 = 0x3ecccccd;
      F12 = F1 + F15, R0 = DM(0, I0);
      R14 = 0x2;
      COMP(R0, R14), DM(29, I1) = R12;
      IF NE JUMP (PC, 0x14);             // -> wr_ufsc_else_388.
.GLOBAL b_252.;
b_252.:
      R1 = DM(33, I0);
      R12 = 0x3f7feef0;
      R0 = 0x3f4ccccd;
      F14 = F0 * F1, DM(-29, I1) = R12;
      R13 = 0x3e4ccccd;
      F14 = F14 + F13;
      DM(29, I1) = R14;
.GLOBAL wr_ufsc_else_388.;
wr_ufsc_else_388.:
      R0 = DM(5, I0);
      COMP(F0, F5);
      IF LE JUMP (PC, 0x18);             // -> wr_ufsc_else_389.
.GLOBAL b_253.;
b_253.:
      R1 = 0x3eaaaaab;
      F0 = F0 * F1;
      I12 = 0x8308a9;                        // return address - 1: wr_ufsc_ret_390. - 1
      JUMP (PC, 0x1f6d);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_390.;
wr_ufsc_ret_390.:
      R14 = DM(-3, I1);
      F0 = F0 * F14;
      I12 = 0x8308b2;                        // return address - 1: wr_ufsc_ret_391. - 1
      JUMP (PC, 0x1ee7);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_391.;
wr_ufsc_ret_391.:
      DM(26, I1) = R0;
.GLOBAL wr_ufsc_else_389.;
wr_ufsc_else_389.:
      R12 = DM(0, I0);
      R0 = 0x2;
      COMP(R12, R0);
      IF NE JUMP (PC, 0x6a);             // -> wr_ufsc_else_392.
.GLOBAL b_254.;
b_254.:
      R14 = DM(-0x6fff07f4);
      F1 = FLOAT R14 BY R5, DM(25, I1) = R14;
      R0 = 0x40f49a78;
      R14 = 0x3c010204;
      F1 = F1 * F14;
      F0 = F0 * F1;
      I12 = 0x8308d0;                        // return address - 1: wr_ufsc_ret_393. - 1
      JUMP (PC, 0x1ec9);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_393.;
wr_ufsc_ret_393.:
      R4 = 0x41a00000;
      F1 = F4 * F0, R4 = DM(2, I1);
      R0 = 0x3f333333;
      F1 = F1 * F4;
      F0 = F0 * F4, DM(6, I1) = R1;
      DM(-13, I1) = R0;
.GLOBAL wr_ufsc_fi_394.;
wr_ufsc_fi_394.:
      DM(-6, I1) = R5;
      R1 = DM(-31, I1);
      DM(27, I1) = R1;
      R1 = 0x20;
      DM(21, I1) = R1;
      R4 = DM(-32, I1);
.GLOBAL wr_ufsc_loop_397.;
wr_ufsc_loop_397.:
      R13 = DM(27, I1);
      R13 = PASS R13;
      IF EQ JUMP (PC, 0x12);             // -> wr_ufsc_else_398.
.GLOBAL b_255.;
b_255.:
      R8 = DM(3, I0);
      R14 = DM(-6, I1);
      R8 = R8 + R14, R13 = DM(4, I0);
      COMP(R8, R13), DM(0, I1) = R8;
      IF LT JUMP (PC, 0x5c);             // -> wr_ufsc_else_399.
.GLOBAL b_256.;
b_256.:
      DM(27, I1) = R5;
.GLOBAL wr_ufsc_else_398.;
wr_ufsc_else_398.:
      R13 = DM(-31, I1);
      R8 = DM(-6, I1);
      R13 = R13 + R8, R12 = DM(21, I1);
      DM(-6, I1) = R13;
      R12 = R12 - 1;
      DM(21, I1) = R12;
      IF NE JUMP (PC, -0x21);             // -> wr_ufsc_loop_397.
.GLOBAL wr_ufsc_fi_414.;
wr_ufsc_fi_414.:
      R12 = DM(3, I0);
      R15 = 0x20;
      R8 = R15 + R12, R12 = DM(4, I0);
      COMP(R8, R12), DM(3, I0) = R8;
      IF LT JUMP (PC, -0x144);             // -> wr_ufsc_fi_384.
.GLOBAL b_283.;
b_283.:
      R1 = DM(-31, I1);
      DM(2, I0) = R1;
      JUMP (PC, -0x14b);                   // -> wr_ufsc_fi_384.
.GLOBAL wr_ufsc_else_392.;
wr_ufsc_else_392.:
      R1 = 0x409d053f;
      R12 = DM(-0x6fff0740);
      F0 = F12 * F1;
      I12 = 0x830931;                        // return address - 1: wr_ufsc_ret_395. - 1
      JUMP (PC, 0x1e68);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_395.;
wr_ufsc_ret_395.:
      R14 = 0x43c80000;
      F0 = F0 * F14;
      R14 = -0x46b9fa69;
      F0 = F0 * F14;
      I12 = 0x83093f;                        // return address - 1: wr_ufsc_ret_396. - 1
      JUMP (PC, 0x1e5a);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_396.;
wr_ufsc_ret_396.:
      DM(-13, I1) = R0;
      R4 = DM(36, I1);
      R8 = DM(-32, I1);
      R0 = 0x3f333333;
      F0 = F0 * F4, R15 = DM(-13, I1);
      R13 = 0x3e99999a;
      F8 = F8 - F15;
      F0 = F13 + F0, DM(6, I1) = R8;
      DM(22, I1) = R0;
      JUMP (PC, -0x75);                   // -> wr_ufsc_fi_394.
.GLOBAL wr_ufsc_else_399.;
wr_ufsc_else_399.:
      R12 = DM(5, I0);
      R1 = PASS R5;
      COMP(F12, F1);
      IF LE JUMP (PC, 0xf3);             // -> wr_ufsc_else_401.
.GLOBAL b_257.;
b_257.:
      R14 = DM(27, I0);
      F15 = F4 - F14, R1 = DM(26, I1);
      F15 = F14 * F1, DM(-25, I1) = R15;
      DM(27, I0) = R15;
.GLOBAL wr_ufsc_fi_402.;
wr_ufsc_fi_402.:
      R8 = DM(0, I1);
      F8 = FLOAT R8 BY R5, R15 = DM(-9, I1);
      COMP(F8, F15);
      IF LE JUMP (PC, 0xa);             // -> wr_ufsc_else_403.
.GLOBAL b_258.;
b_258.:
      R0 = DM(28, I0);
      R12 = DM(-29, I1);
      F0 = F0 * F12;
      DM(28, I0) = R0;
.GLOBAL wr_ufsc_else_403.;
wr_ufsc_else_403.:
      R0 = DM(-25, I1);
      R15 = DM(28, I0);
      F0 = F0 * F15, R14 = DM(29, I1);
      F12 = F0 * F14, R1 = DM(-6, I1);
      R14 = DM(35, I1);
      DM(-27, I1) = R12;
      R12 = LSHIFT R1 BY 2;
      R15 = DM(38, I1);
      R0 = R14 + R12, R1 = DM(0, I0);
      R15 = R15 + R12, DM(-5, I1) = R0;
      R0 = 0x2;
      COMP(R1, R0), DM(-2, I1) = R15;
      IF NE JUMP (PC, 0xcc);             // -> wr_ufsc_sub_vgauss_i49.
.GLOBAL b_259.;
b_259.:
      R0 = DM(29, I0);
      R13 = DM(-12, I1);
      F0 = F0 * F13, R12 = DM(-11, I1);
      F8 = MAX(F0, F5), R14 = DM(-14, I1);
      F8 = MIN(F8, F12), R12 = DM(-10, I1);
      R0 = TRUNC F8, R13 = DM(29, I0);
      R15 = MAX(R0, R5), R0 = DM(-13, I1);
      R15 = MIN(R15, R14);
      F0 = F0 + F13;
      R13 = LSHIFT R15 BY 2;
      R12 = R12 + R13;
      F14 = FLOAT R15 BY R5;
      F8 = F8 - F14;
      I2 = R12;
      R14 = TRUNC F0, R15 = DM(0, I2);
      F12 = FLOAT R14 BY R5, R14 = DM(1, I2);
      F14 = F14 - F15;
      F8 = F8 * F14;
      F15 = F15 + F8;
      R13 = 0x3e19999a;
      F15 = F15 * F13;
      R8 = 0x3e800000;
      F15 = F15 + F8;
      F10 = F12 - F4, DM(-28, I1) = R15;
      R14 = PASS R12;
      COMP(F0, F12);
      IF LT R14 = PASS R10;
      F0 = F0 - F14;
      R13 = DM(36, I1);
      DM(29, I0) = R0;
      R1 = PASS R5;
      COMP(F13, F1);
      IF EQ JUMP (PC, 0x85);             // -> wr_ufsc_else_407.
.GLOBAL b_260.;
b_260.:
      R14 = DM(8, I3);
      R8 = LSHIFT R14 BY 13;
      R0 = R14 OR R8, DM(-16, I1) = R1;
      R14 = R14 AND R8;
      R0 = R0 - R14;
      R15 = LSHIFT R0 BY -17;
      R14 = R0 OR R15, R8 = DM(6, I1);
      R0 = R0 AND R15;
      R14 = R14 - R0;
      R1 = LSHIFT R14 BY 5;
      R13 = R14 AND R1;
      R14 = R14 OR R1;
      R14 = R14 - R13;
      R13 = LSHIFT R14 BY -8;
      R15 = -0x18;
      F14 = FLOAT R13 BY R15, DM(8, I3) = R14;
      COMP(F14, F8);
      IF GE JUMP (PC, 0x20);             // -> wr_ufsc_else_409.
.GLOBAL wr_ufsc_sub_vbi_i48.;
wr_ufsc_sub_vbi_i48.:
      R13 = DM(8, I3);
      R14 = LSHIFT R13 BY 13;
      R0 = R13 AND R14, R12 = DM(10, I1);
      R13 = R13 OR R14;
      R13 = R13 - R0;
      R15 = LSHIFT R13 BY -17;
      R8 = R13 AND R15;
      R13 = R13 OR R15;
      R13 = R13 - R8;
      R1 = LSHIFT R13 BY 5;
      R0 = R13 OR R1;
      R1 = R1 AND R13;
      R0 = R0 - R1;
      F8 = FLOAT R0 BY R12, DM(8, I3) = R0;
      DM(-16, I1) = R8;
.GLOBAL wr_ufsc_else_409.;
wr_ufsc_else_409.:
      R0 = DM(30, I0);
      R13 = 0x3f19999a;
      F13 = F0 * F13, R8 = DM(-16, I1);
      R1 = DM(36, I1);
      F13 = F13 + F8, R0 = DM(7, I1);
      F1 = F13 * F1, R8 = DM(-28, I1);
      F1 = F1 * F0, DM(30, I0) = R13;
      F1 = F1 + F4;
      F1 = F1 * F8;
      DM(-28, I1) = R1;
.GLOBAL wr_ufsc_fi_411.;
wr_ufsc_fi_411.:
      R8 = DM(-5, I1);
      R0 = DM(-27, I1);
      I2 = R8;
      R15 = DM(-2, I1);
      DM(0, I2) = R0;
      R13 = DM(-28, I1);
      I2 = R15;
      DM(0, I2) = R13;
.GLOBAL wr_ufsc_fi_412.;
wr_ufsc_fi_412.:
      R15 = DM(-6, I1);
      R8 = DM(-31, I1);
      R8 = R8 + R15;
      DM(32, I0) = R8;
      JUMP (PC, -0x14b);                   // -> wr_ufsc_else_398.
.GLOBAL wr_ufsc_else_401.;
wr_ufsc_else_401.:
      R8 = DM(0, I1);
      F1 = FLOAT R8 BY R1;
      R8 = 0x3c2aaaab;
      F8 = F8 * F1;
      F14 = MIN(F8, F4);
      DM(-25, I1) = R14;
      JUMP (PC, -0xf2);                   // -> wr_ufsc_fi_402.
.GLOBAL wr_ufsc_else_407.;
wr_ufsc_else_407.:
      DM(30, I0) = R1;
      JUMP (PC, -0x2b);                   // -> wr_ufsc_fi_411.
.GLOBAL wr_ufsc_sub_vgauss_i49.;
wr_ufsc_sub_vgauss_i49.:
      R1 = DM(8, I3);
      R15 = LSHIFT R1 BY 13;
      R0 = R1 AND R15, R13 = DM(10, I1);
      R1 = R1 OR R15;
      R1 = R1 - R0;
      R12 = LSHIFT R1 BY -17;
      R8 = R1 OR R12;
      R1 = R1 AND R12;
      R8 = R8 - R1;
      R12 = LSHIFT R8 BY 5;
      R14 = R8 AND R12;
      R8 = R8 OR R12;
      R8 = R8 - R14;
      F0 = FLOAT R8 BY R13, DM(8, I3) = R8;
      R14 = DM(8, I3);
      R15 = LSHIFT R14 BY 13;
      R0 = R14 AND R15, DM(20, I1) = R0;
      R14 = R14 OR R15, R15 = DM(20, I1);
      R14 = R14 - R0, R0 = DM(6, I1);
      R1 = LSHIFT R14 BY -17;
      R8 = R14 OR R1, R12 = DM(-13, I1);
      R1 = R1 AND R14;
      R8 = R8 - R1, R1 = DM(22, I1);
      R14 = LSHIFT R8 BY 5;
      R2 = R8 AND R14;
      R14 = R14 OR R8;
      R14 = R14 - R2;
      F8 = FLOAT R14 BY R13, DM(8, I3) = R14;
      F8 = F15 + F8, R2 = DM(31, I0);
      R13 = 0x3f9cc471;
      F8 = F8 * F13, R13 = DM(-27, I1);
      F8 = F0 * F8, DM(-16, I1) = R8;
      F12 = F12 * F2, R0 = DM(-5, I1);
      F12 = F12 + F8;
      F1 = F12 * F1, DM(31, I0) = R12;
      F1 = F1 + F4;
      F13 = F13 * F1;
      I2 = R0;
      DM(0, I2) = R13;
      JUMP (PC, -0x74);                   // -> wr_ufsc_fi_412.
.GLOBAL wr_ufsc_else_387.;
wr_ufsc_else_387.:
      R15 = DM(37, I1);
      I4 = -0x6efffb94;
      R4 = 0x88;
      R15 = R15 + R4, R11 = DM(-31, I1);
      I2 = R15;
      R10 = 0xa;
.GLOBAL wr_ufsc_loop_415.;
wr_ufsc_loop_415.:
      R0 = DM(I2, M6);
      R1 = DM(I2, M6);
      DM(I4, M6) = R0;
      DM(I4, M6) = R1;
      R12 = DM(I2, M6);
      R14 = DM(I2, M6);
      DM(I4, M6) = R12;
      DM(I4, M6) = R14;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x9);             // -> wr_ufsc_loop_415.
.GLOBAL wr_ufsc_loop_415_z.;
wr_ufsc_loop_415_z.:
      R12 = DM(6, I0);
      R10 = PASS R5;
      R12 = PASS R12;
      IF EQ JUMP (PC, 0x12);             // -> wr_ufsc_else_416.
.GLOBAL b_264.;
b_264.:
      R10 = 0xa;
.GLOBAL wr_ufsc_loop_417.;
wr_ufsc_loop_417.:
      R13 = DM(I2, M6);
      R0 = DM(I2, M6);
      DM(I4, M6) = R13;
      R8 = DM(I2, M6);
      DM(I4, M6) = R0;
      R15 = DM(I2, M6);
      DM(I4, M6) = R8;
      R10 = R10 - 1;
      DM(I4, M6) = R15;
      IF NE JUMP (PC, -0x9);             // -> wr_ufsc_loop_417.
.GLOBAL wr_ufsc_loop_417_z.;
wr_ufsc_loop_417_z.:
      R10 = PASS R5;
.GLOBAL wr_ufsc_else_416.;
wr_ufsc_else_416.:
      R0 = DM(6, I1);
      DM(284, I1) = R0;
      I4 = -0x6efffb94;
      R15 = DM(-13, I1);
      DM(285, I1) = R15;
      R8 = DM(381, I1);
      DM(286, I1) = R8;
      R0 = DM(20, I1);
      R1 = DM(6, I0);
      R1 = PASS R1, R13 = DM(24, I1);
      R14 = DM(39, I1);
      DM(287, I1) = R14;
      R12 = DM(34, I1);
      DM(289, I1) = R13;
      DM(290, I1) = R0;
      DM(288, I1) = R12;
      IF EQ JUMP (PC, 0x2a);             // -> wr_ufsc_else_418.
.GLOBAL b_265.;
b_265.:
      R0 = DM(381, I1);
      R15 = DM(6, I1);
      R1 = DM(24, I1);
      DM(324, I1) = R15;
      R15 = DM(34, I1);
      DM(329, I1) = R1;
      R14 = DM(-13, I1);
      DM(328, I1) = R15;
      R8 = DM(20, I1);
      DM(326, I1) = R0;
      R13 = DM(39, I1);
      DM(330, I1) = R8;
      I4 = -0x6efffaf4;
      DM(327, I1) = R13;
      DM(325, I1) = R14;
.GLOBAL wr_ufsc_else_418.;
wr_ufsc_else_418.:
      DM(-6, I1) = R5;
      DM(27, I1) = R11;
      R4 = DM(0, I1);
      R0 = 0x20;
      DM(21, I1) = R0;
.GLOBAL wr_ufsc_loop_419.;
wr_ufsc_loop_419.:
      R12 = DM(27, I1);
      R12 = PASS R12;
      IF EQ JUMP (PC, 0x13);             // -> wr_ufsc_else_420.
.GLOBAL b_266.;
b_266.:
      R13 = DM(3, I0);
      R15 = DM(-6, I1);
      R4 = R13 + R15, R12 = DM(4, I0);
      R8 = PASS R4;
      COMP(R8, R12);
      IF LT JUMP (PC, 0x47);             // -> wr_ufsc_else_421.
.GLOBAL b_267.;
b_267.:
      DM(2, I0) = R11;
      DM(27, I1) = R5;
.GLOBAL wr_ufsc_else_420.;
wr_ufsc_else_420.:
      R14 = DM(-6, I1);
      R13 = R11 + R14, R15 = DM(21, I1);
      DM(-6, I1) = R13;
      R0 = R15 - 1;
      DM(21, I1) = R0;
      IF NE JUMP (PC, -0x20);             // -> wr_ufsc_loop_419.
.GLOBAL wr_ufsc_else_420_x1140.;
wr_ufsc_else_420_x1140.:
      R15 = DM(37, I1);
      R0 = 0x88;
      R12 = R15 + R0, DM(0, I1) = R4;
      I2 = -0x6efffb94;
      I5 = R12;
      R10 = 0xa;
.GLOBAL wr_ufsc_loop_440.;
wr_ufsc_loop_440.:
      R15 = DM(I2, M6);
      R13 = DM(I2, M6);
      DM(I5, M6) = R15;
      R0 = DM(I2, M6);
      R8 = DM(I2, M6);
      DM(I5, M6) = R13;
      DM(I5, M6) = R0;
      DM(I5, M6) = R8;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x9);             // -> wr_ufsc_loop_440.
.GLOBAL wr_ufsc_loop_440_z.;
wr_ufsc_loop_440_z.:
      R14 = DM(6, I0);
      R10 = PASS R5;
      R14 = PASS R14;
      IF EQ JUMP (PC, -0x27b);             // -> wr_ufsc_fi_414.
.GLOBAL b_282.;
b_282.:
      R10 = 0xa;
.GLOBAL wr_ufsc_loop_442.;
wr_ufsc_loop_442.:
      R13 = DM(I2, M6);
      R14 = DM(I2, M6);
      DM(I5, M6) = R13;
      R13 = DM(I2, M6);
      DM(I5, M6) = R14;
      R14 = DM(I2, M6);
      DM(I5, M6) = R13;
      DM(I5, M6) = R14;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x9);             // -> wr_ufsc_loop_442.
.GLOBAL wr_ufsc_loop_442_z.;
wr_ufsc_loop_442_z.:
      R10 = PASS R5;
      JUMP (PC, -0x28d);                   // -> wr_ufsc_fi_414.
.GLOBAL wr_ufsc_else_421.;
wr_ufsc_else_421.:
      I4 = -0x6efffb94;
      I12 = 0x830ba8;                        // return address - 1: wr_ufsc_rret_423. - 1
      JUMP (PC, 0x8da);                   // -> wr_ufsc_rt_gen.
.GLOBAL wr_ufsc_rret_423.;
wr_ufsc_rret_423.:
      R12 = DM(-6, I1);
      R15 = LSHIFT R12 BY 2;
      R12 = -0x6efffe14;
      R12 = R12 + R15, R14 = DM(6, I0);
      R14 = PASS R14, DM(-2, I1) = R12;
      IF EQ JUMP (PC, 0x100);             // -> wr_ufsc_else_424.
.GLOBAL b_268.;
b_268.:
      R15 = DM(1, I1);
      DM(26, I1) = R15;
      R1 = DM(15, I0);
      COMP(R4, R1), DM(-13, I1) = R5;
      IF LT JUMP (PC, 0x10);             // -> wr_ufsc_else_425.
.GLOBAL b_269.;
b_269.:
      I4 = -0x6efffaf4;
      I12 = 0x830bce;                        // return address - 1: wr_ufsc_rret_426. - 1
      JUMP (PC, 0x8b4);                   // -> wr_ufsc_rt_gen.
.GLOBAL wr_ufsc_rret_426.;
wr_ufsc_rret_426.:
      R15 = DM(1, I1);
      DM(-13, I1) = R15;
.GLOBAL wr_ufsc_else_425.;
wr_ufsc_else_425.:
      R14 = DM(19, I0);
      R12 = DM(15, I0);
      R15 = R14 + R12, DM(6, I1) = R5;
      R12 = R12 + R15;
      COMP(R4, R12);
      IF NE JUMP (PC, 0xb);             // -> wr_ufsc_else_427.
.GLOBAL b_270.;
b_270.:
      DM(19, I0) = R4;
      DM(20, I0) = R5;
      DM(21, I0) = R5;
      DM(22, I0) = R5;
.GLOBAL wr_ufsc_else_427.;
wr_ufsc_else_427.:
      R0 = DM(19, I0);
      COMP(R4, R0);
      IF LT JUMP (PC, 0x49);             // -> wr_ufsc_else_428.
.GLOBAL b_271.;
b_271.:
      R1 = DM(-30, I1);
      R13 = DM(21, I0);
      F13 = F1 * F13, R8 = DM(22, I0);
      F8 = F8 + F13, R12 = DM(26, I1);
      R15 = DM(20, I0);
      F8 = F8 + F15, R1 = DM(15, I0);
      F12 = F15 + F12, R0 = DM(21, I0);
      F15 = F0 + F15, DM(22, I0) = R8;
      R0 = R4 - R1, R1 = DM(19, I0);
      COMP(R0, R1), DM(20, I0) = R12;
      DM(21, I0) = R15;
      IF LT JUMP (PC, 0x1c);             // -> wr_ufsc_else_429.
.GLOBAL b_272.;
b_272.:
      R1 = DM(-13, I1);
      R8 = DM(20, I0);
      F13 = F8 - F1, R8 = DM(17, I0);
      F14 = F1 * F8, R1 = DM(-13, I1);
      R8 = DM(21, I0);
      F8 = F8 - F14, R12 = DM(18, I0);
      F14 = F1 * F12, DM(20, I0) = R13;
      R0 = DM(22, I0);
      F0 = F0 - F14, DM(21, I0) = R8;
      DM(22, I0) = R0;
.GLOBAL wr_ufsc_else_429.;
wr_ufsc_else_429.:
      R12 = DM(15, I0);
      R8 = DM(19, I0);
      R12 = R12 + R8;
      COMP(R4, R12);
      IF LT JUMP (PC, 0x75);             // -> wr_ufsc_else_430.
.GLOBAL b_273.;
b_273.:
      R12 = DM(22, I0);
      DM(6, I1) = R12;
.GLOBAL wr_ufsc_else_428.;
wr_ufsc_else_428.:
      R13 = DM(23, I0);
      R12 = DM(15, I0);
      R13 = R13 + R12;
      R12 = R12 + R13;
      COMP(R4, R12);
      IF NE JUMP (PC, 0xb);             // -> wr_ufsc_else_433.
.GLOBAL b_275.;
b_275.:
      DM(23, I0) = R4;
      DM(24, I0) = R5;
      DM(25, I0) = R5;
      DM(26, I0) = R5;
.GLOBAL wr_ufsc_else_433.;
wr_ufsc_else_433.:
      R15 = DM(23, I0);
      COMP(R4, R15);
      IF LT JUMP (PC, 0x49);             // -> wr_ufsc_else_434.
.GLOBAL b_276.;
b_276.:
      R0 = DM(25, I0);
      R14 = DM(26, I1);
      R15 = DM(25, I0);
      R8 = DM(24, I0);
      F14 = F8 + F14, R1 = DM(-30, I1);
      F1 = F1 * F0, R0 = DM(26, I0);
      F0 = F0 + F1, R13 = DM(15, I0);
      F0 = F0 + F8, DM(24, I0) = R14;
      R13 = R4 - R13, R1 = DM(23, I0);
      F15 = F15 + F8, DM(26, I0) = R0;
      COMP(R13, R1), DM(25, I0) = R15;
      IF LT JUMP (PC, 0x1c);             // -> wr_ufsc_else_435.
.GLOBAL b_277.;
b_277.:
      R8 = DM(24, I0);
      R0 = DM(18, I0);
      R1 = DM(17, I0);
      R14 = DM(-13, I1);
      F1 = F14 * F1, R13 = DM(-13, I1);
      F8 = F8 - F14, R14 = DM(26, I0);
      F13 = F13 * F0, R0 = DM(25, I0);
      F14 = F14 - F13, DM(24, I0) = R8;
      F0 = F0 - F1, DM(26, I0) = R14;
      DM(25, I0) = R0;
.GLOBAL wr_ufsc_else_435.;
wr_ufsc_else_435.:
      R15 = DM(15, I0);
      R8 = DM(23, I0);
      R15 = R15 + R8;
      COMP(R4, R15);
      IF LT JUMP (PC, 0x22);             // -> wr_ufsc_else_436.
.GLOBAL b_278.;
b_278.:
      R1 = DM(26, I0);
      DM(6, I1) = R1;
.GLOBAL wr_ufsc_else_434.;
wr_ufsc_else_434.:
      R0 = DM(6, I1);
      R1 = DM(16, I0);
      F0 = F0 * F1, R8 = DM(-2, I1);
      I2 = R8;
      DM(-25, I1) = R0;
      DM(0, I2) = R0;
      JUMP (PC, -0x13e);                   // -> wr_ufsc_else_420.
.GLOBAL wr_ufsc_else_430.;
wr_ufsc_else_430.:
      R8 = PASS R8;
      IF NE JUMP (PC, -0x6f);             // -> wr_ufsc_else_428.
.GLOBAL b_274.;
b_274.:
      R8 = DM(22, I0);
      DM(6, I1) = R8;
      JUMP (PC, -0x76);                   // -> wr_ufsc_else_428.
.GLOBAL wr_ufsc_else_436.;
wr_ufsc_else_436.:
      R8 = PASS R8;
      IF NE JUMP (PC, -0x1c);             // -> wr_ufsc_else_434.
.GLOBAL b_279.;
b_279.:
      R14 = DM(26, I0);
      DM(6, I1) = R14;
      JUMP (PC, -0x23);                   // -> wr_ufsc_else_434.
.GLOBAL wr_ufsc_else_424.;
wr_ufsc_else_424.:
      R8 = DM(-2, I1);
      I2 = R8;
      R15 = DM(1, I1);
      DM(0, I2) = R15;
      JUMP (PC, -0x15f);                   // -> wr_ufsc_else_420.
.GLOBAL wr_ufsc_rt_coeffs.;
wr_ufsc_rt_coeffs.:
      R15 = I12;
      R13 = DM(-0x6fff073c);
      DM(391, I1) = R15;
      R0 = DM(4, I4);
      R15 = 0x0;
      F13 = F13 + F0, R14 = DM(-32, I1);
      F12 = MAX(F13, F15), R0 = DM(-30, I1);
      F15 = MIN(F12, F14), R1 = DM(7, I1);
      DM(20, I1) = R15;
      R13 = DM(20, I1);
      F14 = F14 - F13;
      F14 = F14 * F14, DM(20, I1) = R14;
      R12 = 0x40800000;
      F14 = F12 * F14, R13 = DM(20, I1);
      R15 = 0x3c75c28f;
      F15 = F15 + F14;
      DM(34, I1) = R15;
      F15 = F13 * F13, R14 = DM(-31, I1);
      F15 = F15 * F13;
      F15 = F15 * F0;
      R13 = 0x3b03126f;
      F15 = F15 + F13;
      DM(39, I1) = R15;
      R0 = -0x40cccccd;
      R13 = DM(-0x6fff074c);
      F13 = F13 * F0;
      DM(41, I1) = R13;
      R13 = DM(33, I1);
      F1 = F1 * F13;
      R13 = -0x80000000;
      DM(33, I1) = R1;
      DM(24, I1) = R13;
      R0 = DM(1, I4);
      R15 = MAX(R0, R14), DM(30, I1) = R13;
      R12 = DM(9, I4);
      DM(10, I4) = R12;
      R1 = 0x18;
      R14 = DM(37, I1);
      R12 = MIN(R15, R1);
      R13 = 0x30;
      R14 = R13 + R14, DM(20, I1) = R12;
      DM(-13, I1) = R14;
      R15 = -0x6efffb94;
      R1 = 0x0;
      DM(6, I1) = R15;
      DM(-8, I1) = R1;
.GLOBAL wr_ufsc_vloop_444.;
wr_ufsc_vloop_444.:
      R0 = DM(-8, I1);
      R14 = DM(6, I1);
      R12 = DM(12, I1);
      R15 = R0 AND R12, R12 = DM(-13, I1);
      I0 = R12;
      I2 = R14;
      IF NE JUMP (PC, 0x22);             // -> wr_ufsc_else_445.
.GLOBAL b_284.;
b_284.:
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x1e);             // -> wr_ufsc_else_445.
.GLOBAL wr_ufsc_sub_fdl_i50.;
wr_ufsc_sub_fdl_i50.:
      R11 = DM(0x2de000);
      R8 = EMUCLK;
      R9 = DM(0x2de13c);
      R8 = R8 - R9;
      R10 = MAX(R11, R11);
      COMP(R8, R10);
      IF LE JUMP (PC, 0xf);             // -> wr_ufsc_else_445.
.GLOBAL b_531_i50.;
b_531_i50.:
      R14 = DM(0x26fe90);
      R15 = DM(-31, I1);
      R14 = R14 + R15;
      DM(0x26fe90) = R14;
      DM(972, I3) = R15;
.GLOBAL wr_ufsc_else_445.;
wr_ufsc_else_445.:
      R12 = DM(972, I3);
      R12 = PASS R12;
      IF NE JUMP (PC, 0x229);             // -> wr_ufsc_else_448.
.GLOBAL wr_ufsc_sub_vbi_i51.;
wr_ufsc_sub_vbi_i51.:
      R10 = DM(8, I3);
      R12 = LSHIFT R10 BY 13;
      R0 = R10 AND R12, R4 = DM(10, I1);
      R12 = R10 OR R12, R10 = DM(-23, I1);
      R12 = R12 - R0, R6 = DM(-24, I1);
      R0 = LSHIFT R12 BY -17;
      R7 = R12 AND R0;
      R0 = R0 OR R12;
      R0 = R0 - R7;
      R1 = LSHIFT R0 BY 5;
      R9 = R0 AND R1;
      R1 = R1 OR R0;
      R11 = R1 - R9;
      F1 = FLOAT R11 BY R4, DM(8, I3) = R11;
      R4 = DM(5, I4);
      F12 = F1 * F4, R7 = DM(6, I0);
      R0 = 0x3f7eb852;
      R5 = DM(51, I1);
      F9 = F7 * F0, R0 = DM(0, I0);
      F3 = F0 * F5, F2 = F9 + F12;
      F10 = MAX(F3, F10), DM(6, I0) = R2;
      F15 = MIN(F10, F6);
      R13 = TRUNC F15;
      R12 = 0x0;
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP (PC, 0x9);             // -> wr_ufsc_else_974_i52.
.GLOBAL b_529_i52.;
b_529_i52.:
      R12 = DM(-32, I1);
      F14 = F14 - F12, R5 = DM(-31, I1);
      R13 = R13 - R5;
.GLOBAL wr_ufsc_else_974_i52.;
wr_ufsc_else_974_i52.:
      F4 = F15 - F14, R1 = DM(-22, I1);
      F1 = F1 * F4, R12 = DM(-21, I1);
      F1 = F1 + F12, R14 = DM(-20, I1);
      F1 = F1 * F4, R11 = DM(-19, I1);
      F1 = F1 + F14, R14 = DM(-18, I1);
      F1 = F1 * F4, R10 = DM(-32, I1);
      F1 = F1 + F11, R11 = DM(-31, I1);
      F1 = F1 * F4, F0 = FLOAT R11 BY R13, R12 = DM(-32, I1);
      F1 = F1 + F14, R15 = DM(31, I1);
      F1 = F1 * F4, R11 = DM(2, I0);
      F10 = F1 + F10, R7 = DM(11, I1);
      F0 = F0 * F10;
      F12 = F12 + F2;
      F5 = F0 * F12;
      F15 = F15 * F5;
      R0 = 0x0;
      F6 = F15 + F11, DM(3, I2) = R0;
      R8 = 0x41700000;
      COMP(F6, F7);
      IF GE JUMP (PC, 0xb);             // -> wr_ufsc_else_451.
.GLOBAL b_287.;
b_287.:
      COMP(F6, F8);
      IF LE JUMP (PC, 0x7);             // -> wr_ufsc_else_451.
.GLOBAL b_288.;
b_288.:
      R4 = DM(-32, I1);
      DM(3, I2) = R4;
.GLOBAL wr_ufsc_else_451.;
wr_ufsc_else_451.:
      F10 = MAX(F6, F8), R0 = DM(13, I1);
      R6 = 0x3889421e;
      F1 = MIN(F10, F7), R12 = DM(14, I1);
      F7 = F1 * F6, R10 = DM(15, I1);
      R14 = -0x41d5555b;
      F6 = F7 * F7, R15 = DM(-32, I1);
      F13 = F0 * F6;
      F0 = F13 + F12, R12 = DM(16, I1);
      F13 = F0 * F6, R11 = DM(17, I1);
      F12 = F12 * F6;
      F0 = F13 + F10;
      F10 = F0 * F6, F0 = F11 + F12, R12 = DM(18, I1);
      F10 = F0 * F6, F0 = F10 + F14;
      F10 = F0 * F6, F0 = F10 + F12, R13 = DM(19, I1);
      F10 = F0 * F6, F0 = F10 + F15;
      R14 = -0x41000000;
      F8 = F0 * F7, F0 = F10 + F13;
      F10 = F0 * F6, R12 = DM(-32, I1);
      F0 = F10 + F14, R13 = DM(-30, I1);
      R15 = 0x3a83126f;
      R4 = DM(39, I1);
      R14 = DM(34, I1);
      F10 = F0 * F6;
      F6 = F13 * F8, R13 = DM(-32, I1);
      F1 = F1 * F15;
      F10 = F1 * F4, F0 = F10 + F12;
      R12 = 0x0;
      F11 = F5 - F13;
      F9 = F0 * F6, F6 = F10 + F14;
      R0 = DM(380, I1);
      F10 = F1 * F6, F6 = MAX(F11, F12), R14 = DM(-32, I1);
      R1 = DM(40, I1);
      R15 = 0x447a0000;
      F10 = F0 * F6, F6 = F10 + F13;
      F6 = F1 * F6, F1 = F10 + F14, R10 = DM(3, I2);
      R14 = 0x0;
      R0 = -0x46e91908;
      R12 = 0x3ab60b61;
      F6 = F6 * F1;
      R13 = 0x3c088889;
      F1 = MIN(F6, F15);
      COMP(F10, F14);
      IF EQ R1 = PASS R15;
      R14 = 0x3d2aaaab;
      R15 = 0x3e2aaaab;
      F0 = F1 * F0, R10 = DM(7, I1);
      F12 = F12 * F0;
      F6 = F12 + F13, R13 = DM(-32, I1);
      F6 = F6 * F0;
      R1 = -0x40800000;
      F6 = F6 + F14;
      F6 = F6 * F0, R12 = DM(-30, I1);
      F6 = F6 + F15;
      F15 = F6 * F0;
      F4 = F8 * F8;
      F6 = F15 + F10;
      F10 = F6 * F0, R6 = DM(-32, I1);
      F13 = F13 + F10;
      R14 = 0x40800000;
      F13 = F13 * F0;
      F13 = F13 * F1;
      R10 = DM(55, I1);
      F15 = F13 * F13;
      F0 = F6 - F13;
      F12 = F12 - F13;
      F13 = F13 * F12;
      F0 = F0 * F4, DM(0, I2) = R13;
      F0 = F0 * F14;
      F11 = F15 + F0;
      R10 = PASS R10, DM(1, I2) = R11;
      IF EQ JUMP (PC, 0x31);             // -> wr_ufsc_else_457.
.GLOBAL b_290.;
b_290.:
      R10 = DM(8, I0);
      R12 = DM(9, I1);
      F6 = MAX(F10, F12), R10 = DM(-26, I1);
      R1 = R10 - R6, R10 = DM(-30, I1);
      F15 = F6 * F1, R0 = DM(7, I0);
      F15 = F10 - F15, R13 = DM(-30, I1);
      F1 = F1 * F15, R12 = DM(4, I0);
      F14 = F6 * F1, R11 = DM(5, I0);
      F15 = F13 * F0, R0 = DM(4, I0);
      F15 = F15 * F12;
      F14 = F10 - F14;
      F1 = F1 * F14;
      F12 = F1 * F6, F11 = F11 - F15;
      F6 = F10 - F12;
      F15 = F10 * F4;
      F12 = F1 * F6;
      F15 = F15 * F0;
      F12 = F12 * F9;
      F10 = F11 * F12;
      F1 = F15 + F10;
      DM(5, I0) = R1;
.GLOBAL wr_ufsc_else_457.;
wr_ufsc_else_457.:
      DM(7, I0) = R4;
      DM(8, I0) = R9;
      R10 = DM(-32, I1);
      R0 = DM(3, I4);
      COMP(F0, F10);
      IF NE JUMP (PC, 0x19e);             // -> wr_ufsc_else_459.
.GLOBAL b_291.;
b_291.:
      R6 = PASS R5;
.GLOBAL wr_ufsc_fi_460.;
wr_ufsc_fi_460.:
      R1 = DM(33, I1);
      F1 = F6 * F1, R0 = DM(-12, I1);
      R12 = 0x0;
      R10 = TRUNC F1, R13 = DM(-32, I1);
      F12 = FLOAT R10 BY R12, R15 = DM(-11, I1);
      F10 = F12 - F13, R13 = DM(-14, I1);
      R14 = PASS R12;
      COMP(F1, F12);
      IF LT R14 = PASS R10;
      F1 = F1 - F14;
      F0 = F0 * F1;
      R12 = 0x0;
      F12 = MAX(F0, F12), R14 = DM(-10, I1);
      F1 = MIN(F12, F15);
      R12 = 0x0;
      R0 = TRUNC F1;
      R6 = 0x0;
      R0 = MAX(R0, R6);
      R0 = MIN(R0, R13);
      F12 = FLOAT R0 BY R12, R6 = DM(-17, I1);
      F1 = F1 - F12;
      R0 = LSHIFT R0 BY 2;
      R0 = R14 + R0, R12 = DM(-23, I1);
      I5 = R0;
      R0 = DM(1, I5);
      R14 = DM(0, I5);
      F0 = F0 - F14;
      F0 = F0 * F1;
      F0 = F14 + F0, R13 = DM(-24, I1);
      R6 = R6 AND R0;
      R0 = DM(41, I1);
      F0 = F0 * F3;
      F12 = MAX(F0, F12);
      F15 = MIN(F12, F13);
      R13 = TRUNC F15;
      R12 = 0x0;
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP (PC, 0x9);             // -> wr_ufsc_else_974_i59.
.GLOBAL b_529_i59.;
b_529_i59.:
      R12 = DM(-32, I1);
      F14 = F14 - F12, R0 = DM(-31, I1);
      R13 = R13 - R0;
.GLOBAL wr_ufsc_else_974_i59.;
wr_ufsc_else_974_i59.:
      F1 = F15 - F14, R14 = DM(-22, I1);
      F14 = F14 * F1, R12 = DM(-21, I1);
      F14 = F14 + F12, R15 = DM(-20, I1);
      F14 = F14 * F1, R12 = DM(-19, I1);
      F15 = F14 + F15, R14 = DM(-32, I1);
      F15 = F15 * F1, R0 = DM(-18, I1);
      F15 = F15 + F12;
      F12 = F15 * F1, R15 = DM(-31, I1);
      F12 = F12 + F0;
      F12 = F12 * F1, R1 = DM(1, I0);
      F15 = FLOAT R15 BY R13, R13 = DM(9, I0);
      F12 = F12 + F14, DM(4, I2) = R13;
      F12 = F12 * F15, R14 = DM(24, I1);
      F12 = F12 * F6;
      F12 = F12 * F1;
      R0 = DM(54, I1);
      R1 = 0x0;
      F12 = F14 + F12, DM(2, I2) = R12;
      COMP(F0, F1), DM(24, I1) = R12;
      IF LE JUMP (PC, 0x40);             // -> wr_ufsc_else_448.
.GLOBAL b_292.;
b_292.:
      F0 = F3 * F0, R12 = DM(-23, I1);
      F0 = MAX(F0, F12), R12 = DM(-24, I1);
      F15 = MIN(F0, F12);
      R13 = TRUNC F15;
      R12 = 0x0;
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP (PC, 0x9);             // -> wr_ufsc_else_974_i60.
.GLOBAL b_529_i60.;
b_529_i60.:
      R12 = DM(-32, I1);
      F14 = F14 - F12, R0 = DM(-31, I1);
      R13 = R13 - R0;
.GLOBAL wr_ufsc_else_974_i60.;
wr_ufsc_else_974_i60.:
      F0 = F15 - F14, R1 = DM(-22, I1);
      F1 = F1 * F0, R14 = DM(-21, I1);
      F14 = F14 + F1;
      F14 = F14 * F0, R15 = DM(-20, I1);
      F14 = F14 + F15;
      F14 = F14 * F0, R12 = DM(-19, I1);
      F14 = F14 + F12;
      F14 = F14 * F0, R1 = DM(-18, I1);
      F1 = F1 + F14;
      F1 = F1 * F0, R12 = DM(-32, I1);
      F1 = F1 + F12, R12 = DM(-31, I1);
      F0 = FLOAT R12 BY R13, R15 = DM(3, I0);
      F0 = F1 * F0, R14 = DM(30, I1);
      F0 = F0 * F15, DM(9, I0) = R0;
      F14 = F14 + F0;
      DM(30, I1) = R14;
.GLOBAL wr_ufsc_else_448.;
wr_ufsc_else_448.:
      R12 = DM(-7, I1);
      R13 = DM(6, I1);
      R15 = DM(8, I1);
      R15 = R15 + R13, R14 = DM(-31, I1);
      R13 = DM(-13, I1);
      R13 = R12 + R13, R0 = DM(-8, I1);
      R0 = R14 + R0, DM(-13, I1) = R13;
      DM(6, I1) = R15;
      R12 = DM(20, I1);
      R12 = R12 - R14, DM(-8, I1) = R0;
      DM(20, I1) = R12;
      IF NE JUMP (PC, -0x276);             // -> wr_ufsc_vloop_444.
.GLOBAL b_293.;
b_293.:
      R14 = DM(24, I1);
      R1 = DM(9, I1);
      F0 = MAX(F14, F1);
      I12 = 0x830fac;                        // return address - 1: wr_ufsc_ret_467. - 1
      JUMP (PC, 0x186a);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_467.;
wr_ufsc_ret_467.:
      R15 = DM(7, I1);
      F15 = F15 * F0;
      DM(378, I1) = R15;
      R12 = DM(54, I1);
      R0 = 0x0;
      DM(9, I4) = R0;
      R1 = 0x0;
      COMP(F12, F1);
      IF LE JUMP (PC, 0x14);             // -> wr_ufsc_else_468.
.GLOBAL b_294.;
b_294.:
      R15 = DM(-31, I1);
      DM(9, I4) = R15;
      R0 = DM(30, I1);
      I12 = 0x830fca;                        // return address - 1: wr_ufsc_ret_469. - 1
      JUMP (PC, 0x184c);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_469.;
wr_ufsc_ret_469.:
      R15 = DM(8, I4);
      F0 = F0 * F15;
      DM(30, I1) = R0;
.GLOBAL wr_ufsc_else_468.;
wr_ufsc_else_468.:
      R12 = DM(1, I4);
      R10 = DM(37, I1);
      R1 = 0x30;
      R1 = R10 + R1, R10 = DM(-31, I1);
      R12 = MAX(R12, R10), DM(-13, I1) = R1;
      R10 = 0x18;
      R12 = MIN(R12, R10);
      DM(20, I1) = R12;
      R15 = 0x0;
      R14 = -0x6efffb94;
.GLOBAL wr_ufsc_vloop_470.;
wr_ufsc_vloop_470.:
      R1 = DM(12, I1);
      R10 = R15 AND R1, R1 = DM(-13, I1);
      I0 = R1;
      I2 = R14;
      R0 = PASS R15;
      R10 = PASS R10;
      IF NE JUMP (PC, 0x22);             // -> wr_ufsc_else_471.
.GLOBAL b_295.;
b_295.:
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x1e);             // -> wr_ufsc_else_471.
.GLOBAL wr_ufsc_sub_fdl_i61.;
wr_ufsc_sub_fdl_i61.:
      R8 = EMUCLK;
      R9 = DM(0x2de13c);
      R11 = DM(0x2de000);
      R8 = R8 - R9;
      R1 = MAX(R11, R11);
      COMP(R8, R1);
      IF LE JUMP (PC, 0xf);             // -> wr_ufsc_else_471.
.GLOBAL b_531_i61.;
b_531_i61.:
      R10 = DM(0x26fe90);
      R0 = DM(-31, I1);
      R10 = R10 + R0;
      DM(0x26fe90) = R10;
      DM(972, I3) = R0;
.GLOBAL wr_ufsc_else_471.;
wr_ufsc_else_471.:
      R13 = DM(972, I3);
      R13 = PASS R13;
      IF NE JUMP (PC, 0x24);             // -> wr_ufsc_else_474.
.GLOBAL b_297.;
b_297.:
      R4 = DM(3, I2);
      R1 = 0x0;
      COMP(F4, F1);
      IF NE JUMP (PC, 0x74);             // -> wr_ufsc_else_475.
.GLOBAL b_298.;
b_298.:
      R4 = PASS R1;
.GLOBAL wr_ufsc_fi_476.;
wr_ufsc_fi_476.:
      R1 = 0x41000000;
      F1 = F4 * F1, R0 = DM(8, I0);
      F0 = F4 * F0, DM(3, I2) = R1;
      R13 = DM(9, I4);
      R13 = PASS R13, DM(2, I2) = R0;
      IF EQ JUMP (PC, 0xa);             // -> wr_ufsc_else_474.
.GLOBAL b_299.;
b_299.:
      R1 = DM(30, I1);
      R0 = DM(9, I0);
      F1 = F1 * F0;
      DM(9, I0) = R1;
.GLOBAL wr_ufsc_else_474.;
wr_ufsc_else_474.:
      R12 = DM(-13, I1);
      R1 = DM(-7, I1);
      R1 = R12 + R1, R10 = DM(8, I1);
      R14 = R10 + R14, R0 = DM(-31, I1);
      R15 = R15 + R0, R12 = DM(20, I1);
      R12 = R12 - R0, DM(-13, I1) = R1;
      DM(20, I1) = R12;
      IF NE JUMP (PC, -0x67);             // -> wr_ufsc_vloop_470.
.GLOBAL wr_ufsc_else_474_x1137.;
wr_ufsc_else_474_x1137.:
      R13 = DM(391, I1);
      DM(-8, I1) = R15;
      I12 = R13;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_else_459.;
wr_ufsc_else_459.:
      F10 = F3 * F0, R12 = DM(-23, I1);
      F10 = MAX(F10, F12), R12 = DM(-24, I1);
      F15 = MIN(F10, F12);
      R13 = TRUNC F15;
      R12 = 0x0;
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP (PC, 0x9);             // -> wr_ufsc_else_974_i56.
.GLOBAL b_529_i56.;
b_529_i56.:
      R12 = DM(-32, I1);
      F14 = F14 - F12, R0 = DM(-31, I1);
      R13 = R13 - R0;
.GLOBAL wr_ufsc_else_974_i56.;
wr_ufsc_else_974_i56.:
      F1 = F15 - F14, R12 = DM(-22, I1);
      F12 = F12 * F1, R10 = DM(-21, I1);
      F15 = F12 + F10, R14 = DM(-20, I1);
      F10 = F15 * F1, R15 = DM(-19, I1);
      F10 = F10 + F14, R14 = DM(-18, I1);
      F10 = F10 * F1, R12 = DM(-32, I1);
      F6 = F10 + F15, R10 = DM(-31, I1);
      F10 = F1 * F6, F0 = FLOAT R10 BY R13;
      F13 = F10 + F14;
      F10 = F13 * F1;
      F12 = F12 + F10;
      F6 = F12 * F0;
      JUMP (PC, -0x1d1);                   // -> wr_ufsc_fi_460.
.GLOBAL wr_ufsc_else_475.;
wr_ufsc_else_475.:
      R0 = DM(378, I1);
      R4 = DM(2, I2);
      F4 = F4 * F0;
      JUMP (PC, -0x76);                   // -> wr_ufsc_fi_476.
.GLOBAL wr_ufsc_rt_run_body.;
wr_ufsc_rt_run_body.:
      R13 = I12;
      DM(392, I1) = R13;
      R6 = DM(24, I1);
      I0 = R6;
      R5 = -0x80000000;
      R10 = DM(3, I1);
      LCNTR = R10, DO wr_ufsc_loop_517_e58. UNTIL LCE;
.GLOBAL wr_ufsc_loop_517.;
wr_ufsc_loop_517.:
      DM(I0, M6) = R5;
.GLOBAL wr_ufsc_loop_517_e58.;
wr_ufsc_loop_517_e58.:
      DM(I0, M6) = R5;
.GLOBAL b_328.;
b_328.:
      R14 = 0x0;
      R6 = DM(9, I4);
      R6 = PASS R6, DM(31, I1) = R14;
      IF EQ JUMP (PC, 0x18);             // -> wr_ufsc_else_518.
.GLOBAL b_329.;
b_329.:
      R6 = DM(-31, I1);
      R10 = DM(-0x6fff0768);
      R10 = PASS R10, DM(31, I1) = R6;
      IF EQ JUMP (PC, 0xd);             // -> wr_ufsc_else_518.
.GLOBAL b_330.;
b_330.:
      R12 = DM(10, I4);
      R12 = PASS R12;
      IF EQ JUMP (PC, 0x7);             // -> wr_ufsc_else_518.
.GLOBAL b_331.;
b_331.:
      R1 = 0x2;
      DM(31, I1) = R1;
.GLOBAL wr_ufsc_else_518.;
wr_ufsc_else_518.:
      R12 = 0x30;
      R10 = DM(1, I4);
      R6 = DM(37, I1);
      R5 = 0x18;
      R12 = R12 + R6, R0 = DM(-31, I1);
      R6 = -0x6efffb94;
      R7 = MAX(R10, R0), DM(-13, I1) = R12;
      R6 = MIN(R7, R5), DM(6, I1) = R6;
      DM(20, I1) = R6;
      R13 = 0x0;
      DM(-8, I1) = R13;
.GLOBAL wr_ufsc_vloop_521.;
wr_ufsc_vloop_521.:
      R1 = DM(12, I1);
      R14 = DM(-13, I1);
      R0 = DM(-8, I1);
      R15 = R0 AND R1, R13 = DM(6, I1);
      I0 = R14;
      I2 = R13;
      IF NE JUMP (PC, 0x22);             // -> wr_ufsc_else_522.
.GLOBAL b_332.;
b_332.:
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x1e);             // -> wr_ufsc_else_522.
.GLOBAL wr_ufsc_sub_fdl_i62.;
wr_ufsc_sub_fdl_i62.:
      R8 = EMUCLK;
      R9 = DM(0x2de13c);
      R11 = DM(0x2de000);
      R10 = MAX(R11, R11);
      R8 = R8 - R9;
      COMP(R8, R10);
      IF LE JUMP (PC, 0xf);             // -> wr_ufsc_else_522.
.GLOBAL b_531_i62.;
b_531_i62.:
      R15 = DM(0x26fe90);
      R0 = DM(-31, I1);
      R15 = R15 + R0;
      DM(0x26fe90) = R15;
      DM(972, I3) = R0;
.GLOBAL wr_ufsc_else_522.;
wr_ufsc_else_522.:
      R6 = DM(972, I3);
      R6 = PASS R6;
      IF NE JUMP (PC, 0x6a);             // -> wr_ufsc_else_525.
.GLOBAL b_334.;
b_334.:
      R4 = DM(2, I2);
      R13 = DM(4, I2);
      R2 = DM(0, I2);
      R5 = DM(9, I0);
      R0 = DM(4, I0);
      F6 = F5 - F13, R1 = DM(5, I0);
      R7 = DM(4, I2);
      R3 = DM(1, I2);
      R12 = DM(52, I1);
      R12 = PASS R12, R15 = DM(24, I1);
      I2 = -0x6efffd94;
      I0 = R15;
      IF EQ JUMP (PC, 0x125);             // -> wr_ufsc_else_526.
.GLOBAL b_335.;
b_335.:
      R12 = DM(31, I1);
      R13 = DM(-31, I1);
      COMP(R12, R13);
      IF NE JUMP (PC, 0x90);             // -> wr_ufsc_else_527.
.GLOBAL b_336.;
b_336.:
      R7 = DM(24, I1);
      R10 = DM(3, I1);
      I3 = R7;
      R8 = PASS R1;
      R6 = PASS R4;
      R4 = PASS R3;
      R11 = PASS R13;
      LCNTR = R10, DO wr_ufsc_loop_528_e59. UNTIL LCE;
.GLOBAL wr_ufsc_loop_528.;
wr_ufsc_loop_528.:
      F13 = F2 * F8, R1 = DM(I2, M6);
      F15 = F0 * F4, F8 = F8 - F13, R12 = DM(I3, M6);
      F13 = F1 * F6, F8 = F8 - F15, R1 = DM(I2, M6);
      F1 = F1 * F6, F8 = F8 + F13, R13 = DM(I3, M6);
      F15 = F2 * F8;
      F0 = F0 + F8;
      F14 = F0 * F4, F8 = F8 - F15;
      F9 = F0 * F5, F15 = F8 - F14;
      F8 = F15 + F1;
      F0 = F0 + F8;
      F3 = F0 * F5, F12 = F9 + F12;
      F13 = F13 + F3, DM(I0, M6) = R12;
.GLOBAL wr_ufsc_loop_528_e59.;
wr_ufsc_loop_528_e59.:
      DM(I0, M6) = R13;
.GLOBAL b_337.;
b_337.:
      R1 = PASS R8;
.GLOBAL wr_ufsc_fi_534.;
wr_ufsc_fi_534.:
      R12 = DM(23, I1);
      R13 = DM(-13, I1);
      I3 = R12;
      I0 = R13;
      DM(4, I0) = R0;
      DM(5, I0) = R1;
.GLOBAL wr_ufsc_else_525.;
wr_ufsc_else_525.:
      R15 = DM(-13, I1);
      R14 = DM(-31, I1);
      R10 = DM(-7, I1);
      R10 = R10 + R15, R15 = DM(-8, I1);
      R15 = R14 + R15, R12 = DM(6, I1);
      R13 = DM(8, I1);
      R13 = R13 + R12, R1 = DM(20, I1);
      R12 = R1 - R14, DM(-13, I1) = R10;
      DM(20, I1) = R12;
      DM(6, I1) = R13;
      DM(-8, I1) = R15;
      IF NE JUMP (PC, -0xb7);             // -> wr_ufsc_vloop_521.
.GLOBAL b_346.;
b_346.:
      R12 = DM(37, I1);
      R15 = DM(24, I1);
      I4 = R12;
      I2 = R15;
      R12 = DM(I2, M6);
      R6 = DM(-17, I1);
      R5 = R12 AND R6;
      R10 = 0x1f;
.GLOBAL wr_ufsc_loop_542.;
wr_ufsc_loop_542.:
      R0 = DM(I2, M6);
      R7 = R0 AND R6;
      F5 = MAX(F5, F7);
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x6);             // -> wr_ufsc_loop_542.
.GLOBAL b_347.;
b_347.:
      R12 = DM(6, I4);
      F0 = MAX(F12, F5);
      DM(6, I4) = R0;
      R1 = PASS R5;
      I12 = 0x8311cb;                        // return address - 1: wr_ufsc_ret_543. - 1
      JUMP (PC, 0x164b);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_543.;
wr_ufsc_ret_543.:
      R10 = DM(392, I1);
      F1 = F1 * F0;
      DM(7, I4) = R1;
      I12 = R10;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_else_527.;
wr_ufsc_else_527.:
      R10 = 0x2;
      COMP(R12, R10);
      IF NE JUMP (PC, 0x4e);             // -> wr_ufsc_else_530.
.GLOBAL b_338.;
b_338.:
      R10 = DM(3, I1);
      I3 = -0x6efffc14;
      R5 = PASS R7;
      LCNTR = R10, DO wr_ufsc_loop_531_e60. UNTIL LCE;
.GLOBAL wr_ufsc_loop_531.;
wr_ufsc_loop_531.:
      F14 = F2 * F1, R7 = DM(I2, M6);
      F13 = F1 - F14, R1 = DM(I3, M6);
      F15 = F3 * F0, R14 = DM(0, I0);
      F12 = F4 * F7;
      F8 = F13 - F15;
      F13 = F1 * F6, F7 = F8 + F12;
      F12 = F0 + F7;
      F13 = F13 + F5;
      F8 = F12 * F13;
      F13 = F2 * F7, F14 = F8 + F14;
      F14 = F7 - F13, DM(I0, M6) = R14;
      F15 = F3 * F12, R8 = DM(I2, M6);
      F15 = F14 - F15, R7 = DM(I3, M6);
      F9 = F4 * F8, R13 = DM(0, I0);
      F1 = F15 + F9;
      F14 = F6 * F7;
      F0 = F12 + F1;
      F7 = F5 + F14;
      F15 = F0 * F7;
      F9 = F13 + F15;
.GLOBAL wr_ufsc_loop_531_e60.;
wr_ufsc_loop_531_e60.:
      DM(I0, M6) = R9;
      JUMP (PC, -0xa6);                   // -> wr_ufsc_fi_534.
.GLOBAL wr_ufsc_else_530.;
wr_ufsc_else_530.:
      R7 = DM(24, I1);
      R10 = DM(3, I1);
      I3 = R7;
      R11 = DM(-31, I1);
      R8 = PASS R1;
      R6 = PASS R4;
      R4 = PASS R3;
      LCNTR = R10, DO wr_ufsc_loop_533_e61. UNTIL LCE;
.GLOBAL wr_ufsc_loop_533.;
wr_ufsc_loop_533.:
      F14 = F2 * F8, R1 = DM(I2, M6);
      F12 = F0 * F4, F8 = F8 - F14, R14 = DM(I3, M6);
      F12 = F1 * F6, F8 = F8 - F12, R1 = DM(I2, M6);
      F1 = F1 * F6, F8 = F8 + F12;
      F15 = F0 + F8;
      F12 = F2 * F8;
      F13 = F15 * F4, R7 = DM(I3, M6);
      F8 = F8 - F12;
      F9 = F8 - F13;
      F8 = F9 + F1;
      F14 = F14 + F15;
      F0 = F15 + F8, DM(I0, M6) = R14;
      F7 = F7 + F0;
.GLOBAL wr_ufsc_loop_533_e61.;
wr_ufsc_loop_533_e61.:
      DM(I0, M6) = R7;
.GLOBAL b_340.;
b_340.:
      R1 = PASS R8;
      JUMP (PC, -0xe2);                   // -> wr_ufsc_fi_534.
.GLOBAL wr_ufsc_else_526.;
wr_ufsc_else_526.:
      R13 = DM(-31, I1);
      R12 = DM(31, I1);
      COMP(R12, R13);
      IF NE JUMP (PC, 0x34);             // -> wr_ufsc_else_535.
.GLOBAL b_341.;
b_341.:
      R10 = DM(3, I1);
      R7 = DM(24, I1);
      I2 = R7;
      R8 = PASS R1;
      R4 = PASS R3;
      R11 = PASS R13;
      LCNTR = R10, DO wr_ufsc_loop_536_e62. UNTIL LCE;
.GLOBAL wr_ufsc_loop_536.;
wr_ufsc_loop_536.:
      F15 = F2 * F8, R12 = DM(I2, M6);
      F14 = F0 * F4, F8 = F8 - F15;
      F8 = F8 - F14;
      F1 = F0 + F8;
      F13 = F2 * F8;
      F15 = F1 * F4, F8 = F8 - F13;
      F9 = F1 * F5, F8 = F8 - F15, R14 = DM(I2, M6);
      F0 = F1 + F8;
      F3 = F0 * F5, F12 = F9 + F12;
      F14 = F14 + F3, DM(I0, M6) = R12;
.GLOBAL wr_ufsc_loop_536_e62.;
wr_ufsc_loop_536_e62.:
      DM(I0, M6) = R14;
.GLOBAL b_342.;
b_342.:
      R1 = PASS R8;
      JUMP (PC, -0x11b);                   // -> wr_ufsc_fi_534.
.GLOBAL wr_ufsc_else_535.;
wr_ufsc_else_535.:
      R13 = 0x2;
      COMP(R12, R13);
      IF NE JUMP (PC, 0x42);             // -> wr_ufsc_else_538.
.GLOBAL b_343.;
b_343.:
      R10 = DM(3, I1);
      I2 = -0x6efffc14;
      R5 = PASS R7;
      LCNTR = R10, DO wr_ufsc_loop_539_e63. UNTIL LCE;
.GLOBAL wr_ufsc_loop_539.;
wr_ufsc_loop_539.:
      F14 = F2 * F1, R12 = DM(I2, M6);
      F13 = F3 * F0;
      F7 = F1 - F14;
      F7 = F7 - F13, R14 = DM(0, I0);
      F15 = F6 * F12;
      F13 = F5 + F15;
      F12 = F0 + F7;
      F9 = F12 * F13;
      F15 = F2 * F7, F13 = F9 + F14;
      F14 = F3 * F12, DM(I0, M6) = R13;
      F9 = F7 - F15, R1 = DM(I2, M6);
      F15 = F1 * F6, F1 = F9 - F14, R13 = DM(0, I0);
      F0 = F12 + F1;
      F7 = F5 + F15;
      F7 = F7 * F0;
      F9 = F13 + F7;
.GLOBAL wr_ufsc_loop_539_e63.;
wr_ufsc_loop_539_e63.:
      DM(I0, M6) = R9;
      JUMP (PC, -0x160);                   // -> wr_ufsc_fi_534.
.GLOBAL wr_ufsc_else_538.;
wr_ufsc_else_538.:
      R15 = DM(24, I1);
      R11 = DM(-31, I1);
      I2 = R15;
      R10 = DM(3, I1);
      R8 = PASS R1;
      R4 = PASS R3;
      LCNTR = R10, DO wr_ufsc_loop_541_e64. UNTIL LCE;
.GLOBAL wr_ufsc_loop_541.;
wr_ufsc_loop_541.:
      F15 = F2 * F8, R14 = DM(I2, M6);
      F12 = F0 * F4, F8 = F8 - F15;
      F8 = F8 - F12, R15 = DM(I2, M6);
      F1 = F0 + F8;
      F13 = F2 * F8;
      F13 = F1 * F4, F9 = F8 - F13;
      F14 = F14 + F1;
      F8 = F9 - F13, DM(I0, M6) = R14;
      F0 = F1 + F8;
      F15 = F15 + F0;
.GLOBAL wr_ufsc_loop_541_e64.;
wr_ufsc_loop_541_e64.:
      DM(I0, M6) = R15;
.GLOBAL b_345.;
b_345.:
      R1 = PASS R8;
      JUMP (PC, -0x192);                   // -> wr_ufsc_fi_534.
.GLOBAL wr_ufsc_rt_gen_init.;
wr_ufsc_rt_gen_init.:
      R8 = DM(381, I1);
      R14 = 0x2545f491;
      R15 = LSHIFT R8 BY 16;
      R15 = R14 + R15, R14 = DM(-31, I1);
      R15 = R15 + R8, R13 = DM(0, I0);
      R15 = PASS R15;
      IF NE R14 = PASS R15;
      R12 = LSHIFT R14 BY 13;
      R1 = R14 AND R12, R15 = DM(7, I1);
      R12 = R14 OR R12, R2 = DM(7, I1);
      R12 = R12 - R1;
      R1 = LSHIFT R12 BY -17;
      DM(0, I4) = R13;
      R13 = R12 AND R1;
      R12 = R12 OR R1;
      R1 = I12;
      R12 = R12 - R13;
      R13 = DM(33, I0);
      DM(32, I4) = R13;
      DM(393, I1) = R1;
      R1 = LSHIFT R12 BY 5;
      R13 = R12 AND R1;
      R1 = R1 OR R12;
      R1 = R1 - R13;
      R13 = LSHIFT R1 BY 13;
      DM(1, I4) = R14;
      R12 = R1 AND R13;
      R13 = R13 OR R1;
      R13 = R13 - R12;
      R12 = LSHIFT R13 BY -17;
      R14 = R13 AND R12;
      R12 = R12 OR R13;
      R12 = R12 - R14;
      R14 = LSHIFT R12 BY 5;
      DM(1, I4) = R1;
      R1 = R12 OR R14;
      R14 = R14 AND R12;
      R1 = R1 - R14;
      R13 = LSHIFT R1 BY 13;
      R14 = R1 AND R13;
      R13 = R13 OR R1;
      R13 = R13 - R14;
      DM(1, I4) = R1;
      R1 = LSHIFT R13 BY -17;
      R14 = R13 AND R1;
      R1 = R1 OR R13;
      R1 = R1 - R14;
      R14 = LSHIFT R1 BY 5;
      R13 = R1 AND R14;
      R14 = R14 OR R1;
      R14 = R14 - R13;
      R12 = DM(-0x6fff07f8);
      R13 = 0x0;
      DM(1, I4) = R14;
      DM(2, I4) = R13;
      R14 = 0x0;
      F1 = FLOAT R12 BY R14;
      R12 = 0x3c010204;
      F1 = F1 * F12;
      R14 = DM(32, I4);
      F14 = F14 * F15;
      F14 = F14 + F2;
      F1 = F1 * F14;
      R12 = -0x3f35b2c4;
      F0 = F1 * F12, DM(-25, I1) = R1;
      I12 = 0x83139a;                        // return address - 1: wr_ufsc_ret_765. - 1
      JUMP (PC, 0x13ff);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_765.;
wr_ufsc_ret_765.:
      R13 = 0x3b83126f;
      F13 = F13 * F0;
      R12 = 0x473b8000;
      F13 = F13 * F12, DM(-27, I1) = R13;
      R14 = TRUNC F13;
      R1 = 0x2;
      R13 = MAX(R14, R1);
      DM(3, I4) = R13;
      R14 = 0x0;
      F0 = FLOAT R13 BY R14;
      I12 = 0x8313b6;                        // return address - 1: wr_ufsc_ret_766. - 1
      JUMP (PC, 0x1460);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_766.;
wr_ufsc_ret_766.:
      R1 = DM(-0x6fff07f0);
      R1 = PASS R1, R13 = DM(-32, I1);
      DM(7, I4) = R13;
      DM(13, I4) = R13;
      DM(5, I4) = R13;
      DM(12, I4) = R13;
      DM(8, I4) = R13;
      DM(4, I4) = R0;
      R15 = 0x0;
      DM(6, I4) = R15;
      DM(22, I4) = R15;
      DM(16, I4) = R15;
      DM(26, I4) = R15;
      DM(24, I4) = R15;
      DM(23, I4) = R15;
      DM(29, I4) = R15;
      DM(31, I4) = R15;
      DM(10, I4) = R15;
      DM(21, I4) = R15;
      DM(19, I4) = R15;
      DM(25, I4) = R15;
      DM(30, I4) = R15;
      DM(27, I4) = R15;
      DM(9, I4) = R15;
      DM(17, I4) = R15;
      DM(28, I4) = R15;
      DM(11, I4) = R15;
      DM(14, I4) = R15;
      DM(15, I4) = R15;
      DM(20, I4) = R15;
      DM(18, I4) = R15;
      IF LE JUMP (PC, 0xf);             // -> wr_ufsc_else_767.
.GLOBAL b_464.;
b_464.:
      R0 = DM(0, I4);
      R15 = 0x5;
      COMP(R0, R15);
      IF EQ JUMP (PC, 0x7);             // -> wr_ufsc_else_767.
.GLOBAL b_465.;
b_465.:
      R13 = DM(-31, I1);
      DM(9, I4) = R13;
.GLOBAL wr_ufsc_else_767.;
wr_ufsc_else_767.:
      R13 = DM(0, I4);
      R12 = DM(12, I1);
      COMP(R13, R12);
      IF NE JUMP (PC, 0x6a);             // -> wr_ufsc_else_769.
.GLOBAL b_466.;
b_466.:
      R15 = DM(-27, I1);
      R13 = 0x38d1b717;
      F0 = MAX(F15, F13), R1 = DM(-32, I1);
      R14 = 0x473b8000;
      F14 = F14 * F0;
      R0 = TRUNC F14;
      R13 = 0x2;
      R15 = MAX(R0, R13);
      R12 = 0x0;
      F15 = FLOAT R15 BY R12;
      F15 = F15 * F15;
      R14 = 0x3d05d3da;
      F15 = F15 * F14;
      R14 = 0x3e800000;
      F14 = F14 * F15;
      DM(-28, I1) = R14;
      DM(19, I4) = R1;
      R0 = DM(-28, I1);
      COMP(F0, F12);
      IF LE JUMP (PC, 0x41);             // -> wr_ufsc_else_769.
.GLOBAL b_467.;
b_467.:
      R14 = DM(-28, I1);
      R15 = DM(-30, I1);
      R13 = 0x40800000;
      F15 = F15 * F14, R14 = DM(-28, I1);
      F13 = F13 * F14, R14 = DM(-32, I1);
      F15 = F14 + F15, R14 = DM(-32, I1);
      F0 = F14 + F13, DM(-16, I1) = R15;
      R1 = PASS R12;
      COMP(F0, F1);
      IF LE JUMP (PC, 0x30);             // -> wr_ufsc_else_771.
.GLOBAL b_468.;
b_468.:
      R12 = 0xda24260;
      F14 = MAX(F0, F12);
      R2 = PASS R0;
      R0 = PASS R14;
      I12 = 0x83145b;                        // return address - 1: wr_ufsc_ret_772. - 1
      JUMP (PC, 0x1405);                   // -> wr_ufsc_sub_rsqrt.
.GLOBAL wr_ufsc_ret_772.;
wr_ufsc_ret_772.:
      F0 = F0 * F2;
.GLOBAL wr_ufsc_fi_773.;
wr_ufsc_fi_773.:
      R1 = DM(-16, I1);
      F0 = F0 + F1;
      I12 = 0x831465;                        // return address - 1: wr_ufsc_ret_774. - 1
      JUMP (PC, 0x13b1);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_774.;
wr_ufsc_ret_774.:
      R1 = DM(-30, I1);
      R2 = DM(-28, I1);
      F1 = F1 * F2, R14 = DM(-32, I1);
      F0 = F0 * F1;
      DM(-16, I1) = R0;
      R13 = DM(-16, I1);
      F14 = F14 - F13;
      DM(19, I4) = R14;
.GLOBAL wr_ufsc_else_769.;
wr_ufsc_else_769.:
      R1 = DM(393, I1);
      I12 = R1;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_else_771.;
wr_ufsc_else_771.:
      R0 = PASS R1;
      JUMP (PC, -0x20);                   // -> wr_ufsc_fi_773.
.GLOBAL wr_ufsc_rt_gen.;
wr_ufsc_rt_gen.:
      R13 = I12;
      R15 = DM(2, I4);
      R14 = 0x1f;
      R15 = R15 AND R14, DM(28, I1) = R13;
      IF NE JUMP (PC, 0x80);             // -> wr_ufsc_else_775.
.GLOBAL wr_ufsc_rt_gsetup_i0.;
wr_ufsc_rt_gsetup_i0.:
      R12 = DM(9, I4);
      R12 = PASS R12;
      IF EQ JUMP (PC, 0x53);             // -> wr_ufsc_else_936_i0.
.GLOBAL b_516_i0.;
b_516_i0.:
      R13 = DM(33, I4);
      R12 = 0x3cf5c28f;
      F12 = MIN(F13, F12), R14 = DM(2, I1);
      R15 = DM(39, I4);
      R0 = DM(39, I4);
      R13 = DM(34, I4);
      F15 = F15 * F14, DM(-16, I1) = R12;
      F0 = F0 * F13, R13 = DM(2, I1);
      DM(14, I4) = R15;
      R12 = DM(35, I4);
      F13 = F0 * F13, R1 = DM(5, I1);
      F12 = F12 * F1, R0 = DM(-16, I1);
      DM(15, I4) = R13;
      DM(16, I4) = R12;
      I12 = 0x8314b9;                        // return address - 1: wr_ufsc_ret_937_i0. - 1
      JUMP (PC, 0x135d);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_937_i0.;
wr_ufsc_ret_937_i0.:
      R12 = DM(-3, I1);
      F0 = F0 * F12;
      I12 = 0x8314c2;                        // return address - 1: wr_ufsc_ret_938_i0. - 1
      JUMP (PC, 0x12d7);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_938_i0.;
wr_ufsc_ret_938_i0.:
      R14 = DM(-16, I1);
      DM(17, I4) = R0;
      R15 = 0x40400000;
      F13 = F15 * F14;
      R1 = 0x3ba3d70a;
      F0 = F13 + F1;
      I12 = 0x8314d6;                        // return address - 1: wr_ufsc_ret_939_i0. - 1
      JUMP (PC, 0x1340);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_939_i0.;
wr_ufsc_ret_939_i0.:
      R1 = DM(-3, I1);
      F0 = F0 * F1;
      I12 = 0x8314df;                        // return address - 1: wr_ufsc_ret_940_i0. - 1
      JUMP (PC, 0x12ba);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_940_i0.;
wr_ufsc_ret_940_i0.:
      DM(18, I4) = R0;
.GLOBAL wr_ufsc_else_936_i0.;
wr_ufsc_else_936_i0.:
      R0 = DM(0, I4);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x165);             // -> wr_ufsc_else_941_i0.
.GLOBAL b_517_i0.;
b_517_i0.:
      R15 = DM(33, I4);
      R1 = 0x3e800000;
      F0 = F15 * F1;
      I12 = 0x8314f4;                        // return address - 1: wr_ufsc_ret_942_i0. - 1
      JUMP (PC, 0x1322);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_942_i0.;
wr_ufsc_ret_942_i0.:
      R1 = DM(-3, I1);
      F0 = F0 * F1;
      I12 = 0x8314fd;                        // return address - 1: wr_ufsc_ret_943_i0. - 1
      JUMP (PC, 0x129c);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_943_i0.;
wr_ufsc_ret_943_i0.:
      R1 = DM(36, I4);
      R8 = 0x3e19999a;
      F14 = F8 * F1;
      DM(24, I4) = R0;
      DM(25, I4) = R14;
.GLOBAL wr_ufsc_else_775.;
wr_ufsc_else_775.:
      DM(-9, I1) = R5;
      R0 = DM(0, I4);
      R0 = PASS R0, DM(22, I1) = R5;
      IF NE JUMP (PC, 0x24a);             // -> wr_ufsc_else_777.
.GLOBAL b_470.;
b_470.:
      R1 = DM(3, I4);
      R0 = DM(2, I4);
      COMP(R0, R1);
      IF GE JUMP (PC, 0x20);             // -> wr_ufsc_else_778.
.GLOBAL b_471.;
b_471.:
      F1 = FLOAT R0 BY R5, R8 = DM(-12, I1);
      R12 = DM(4, I4);
      F12 = F12 * F1;
      F13 = F12 * F8;
      R8 = 0x42800000;
      F0 = F13 + F8;
      I12 = 0x83152d;                        // return address - 1: wr_ufsc_ret_779. - 1
      JUMP (PC, 0x1385);                   // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_779.;
wr_ufsc_ret_779.:
      R8 = DM(-32, I1);
      F0 = F8 - F0;
      R12 = DM(4, I4);
      F13 = F0 * F12;
      DM(22, I1) = R13;
.GLOBAL wr_ufsc_else_778.;
wr_ufsc_else_778.:
      R13 = DM(25, I4);
      R1 = PASS R5;
      COMP(F13, F1);
      IF EQ JUMP (PC, 0x62);             // -> wr_ufsc_fi_784.
.GLOBAL b_472.;
b_472.:
      R0 = DM(5, I4);
      COMP(F0, F1);
      IF EQ JUMP (PC, 0x5c);             // -> wr_ufsc_fi_784.
.GLOBAL wr_ufsc_sub_ggauss_i0.;
wr_ufsc_sub_ggauss_i0.:
      R13 = DM(1, I4);
      R8 = LSHIFT R13 BY 13;
      R15 = R13 AND R8;
      R13 = R13 OR R8;
      R13 = R13 - R15;
      R8 = LSHIFT R13 BY -17;
      R15 = R13 AND R8;
      R13 = R13 OR R8;
      R13 = R13 - R15, R12 = DM(10, I1);
      R15 = LSHIFT R13 BY 5;
      R14 = R13 AND R15;
      R15 = R15 OR R13;
      R15 = R15 - R14;
      DM(1, I4) = R15;
      R13 = DM(1, I4);
      R14 = LSHIFT R13 BY 13;
      F1 = FLOAT R15 BY R12;
      R15 = R13 AND R14, DM(20, I1) = R1;
      R13 = R13 OR R14;
      R13 = R13 - R15;
      R15 = LSHIFT R13 BY -17;
      R1 = R13 AND R15;
      R13 = R13 OR R15;
      R13 = R13 - R1;
      R8 = LSHIFT R13 BY 5;
      R15 = R13 AND R8, R14 = DM(20, I1);
      R13 = R13 OR R8;
      R13 = R13 - R15;
      F8 = FLOAT R13 BY R12;
      DM(1, I4) = R13;
      F14 = F14 + F8;
      R15 = 0x3f9cc471;
      F15 = F15 * F14;
      R1 = DM(25, I4);
      F0 = F15 * F0, DM(-29, I1) = R15;
      R12 = DM(5, I4);
      F1 = F0 * F1, R13 = DM(-17, I1);
      R0 = DM(24, I4);
      F12 = F12 * F0, DM(-9, I1) = R1;
      DM(5, I4) = R12;
      R13 = R12 AND R13, R0 = DM(-15, I1);
      COMP(F13, F0);
      IF LT R12 = PASS R5;
      DM(5, I4) = R12;
.GLOBAL wr_ufsc_fi_784.;
wr_ufsc_fi_784.:
      R15 = DM(0, I4);
      R15 = MAX(R15, R5), R8 = DM(22, I1);
      R12 = 0x5;
      R13 = MIN(R15, R12), R12 = DM(-9, I1);
      R14 = LSHIFT R13 BY 2;
      R15 = -0x6dfffc84;
      R14 = R14 + R15;
      I2 = R14;
      F8 = F8 + F12, R0 = DM(0, I2);
      DM(-5, I1) = R0;
      R12 = DM(-5, I1);
      F8 = F8 * F12;
      R15 = DM(9, I4);
      R15 = PASS R15, DM(1, I1) = R8;
      IF EQ JUMP (PC, 0x7a);             // -> wr_ufsc_else_807.
.GLOBAL b_478.;
b_478.:
      R1 = DM(10, I4);
      R8 = DM(-12, I1);
      F0 = F1 * F8;
      I12 = 0x8315cc;                        // return address - 1: wr_ufsc_ret_808. - 1
      JUMP (PC, 0x12e6);                   // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_808.;
wr_ufsc_ret_808.:
      R14 = DM(10, I4);
      R10 = DM(15, I4);
      F0 = F14 + F10, DM(-29, I1) = R0;
      I12 = 0x8315d9;                        // return address - 1: wr_ufsc_ret_809. - 1
      JUMP (PC, 0x12ca);                   // -> wr_ufsc_sub_frac.
.GLOBAL wr_ufsc_ret_809.;
wr_ufsc_ret_809.:
      R1 = DM(16, I4);
      R8 = DM(12, I4);
      F1 = F8 * F1, R13 = DM(-29, I1);
      R10 = DM(15, I4);
      F1 = F1 * F13;
      R13 = DM(14, I4);
      F10 = F10 * F1;
      R14 = DM(11, I4);
      F13 = F13 + F10;
      DM(10, I4) = R0;
      DM(6, I1) = R13;
      R8 = DM(6, I1);
      F0 = F14 + F8;
      I12 = 0x8315f7;                        // return address - 1: wr_ufsc_ret_810. - 1
      JUMP (PC, 0x12ac);                   // -> wr_ufsc_sub_frac.
.GLOBAL wr_ufsc_ret_810.;
wr_ufsc_ret_810.:
      DM(11, I4) = R0;
      R1 = DM(-12, I1);
      F0 = F0 * F1;
      I12 = 0x831602;                        // return address - 1: wr_ufsc_ret_811. - 1
      JUMP (PC, 0x12b0);                   // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_811.;
wr_ufsc_ret_811.:
      R8 = DM(13, I4);
      F0 = F0 * F8, R1 = DM(-17, I1);
      R13 = DM(18, I4);
      R15 = DM(13, I4);
      R14 = DM(12, I4);
      F13 = F15 * F13, DM(-29, I1) = R0;
      R12 = DM(17, I4);
      F12 = F14 * F12, R0 = DM(-17, I1);
      R0 = R13 AND R0, R14 = DM(-29, I1);
      R15 = 0x3c75c28f;
      F14 = F14 * F15, R15 = DM(-15, I1);
      R8 = PASS R13;
      COMP(F0, F15);
      IF LT R8 = PASS R5;
      R1 = R12 AND R1, R0 = DM(1, I1);
      DM(13, I4) = R13;
      F0 = F0 + F14, R14 = DM(-15, I1);
      DM(12, I4) = R12;
      COMP(F1, F14), DM(1, I1) = R0;
      IF LT R12 = PASS R5;
      DM(13, I4) = R8;
      DM(12, I4) = R12;
.GLOBAL wr_ufsc_else_807.;
wr_ufsc_else_807.:
      R15 = DM(2, I4);
      R8 = R11 + R15, R1 = DM(1, I1);
      R15 = DM(32, I4);
      F15 = F1 * F15, R14 = DM(28, I1);
      DM(2, I4) = R8;
      DM(1, I1) = R15;
      I12 = R14;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_else_941_i0.;
wr_ufsc_else_941_i0.:
      R13 = DM(12, I1);
      COMP(R0, R13);
      IF NE JUMP (PC, 0x52);             // -> wr_ufsc_else_945_i0.
.GLOBAL b_518_i0.;
b_518_i0.:
      R15 = DM(37, I4);
      F1 = FLOAT R15 BY R5, DM(25, I1) = R15;
      R14 = 0x3c010204;
      F1 = F1 * F14;
      R12 = 0x4113a93e;
      F0 = F1 * F12;
      I12 = 0x831663;                        // return address - 1: wr_ufsc_ret_946_i0. - 1
      JUMP (PC, 0x1136);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_946_i0.;
wr_ufsc_ret_946_i0.:
      R13 = 0x40a00000;
      F0 = F13 * F0, R14 = DM(7, I1);
      R2 = DM(32, I4);
      F14 = F14 + F2, R1 = DM(2, I1);
      F14 = F14 * F0;
      R0 = DM(33, I4);
      F14 = F14 * F1, DM(-28, I1) = R14;
      DM(26, I4) = R14;
      I12 = 0x83167c;                        // return address - 1: wr_ufsc_ret_947_i0. - 1
      JUMP (PC, 0x119a);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_947_i0.;
wr_ufsc_ret_947_i0.:
      R12 = DM(-3, I1);
      F0 = F0 * F12;
      I12 = 0x831685;                        // return address - 1: wr_ufsc_ret_948_i0. - 1
      JUMP (PC, 0x1114);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_948_i0.;
wr_ufsc_ret_948_i0.:
      R1 = DM(-28, I1);
      R12 = DM(33, I4);
      F12 = F1 * F12, R15 = DM(-32, I1);
      DM(27, I4) = R0;
      F0 = MAX(F12, F15);
      I12 = 0x831696;                        // return address - 1: wr_ufsc_ret_949_i0. - 1
      JUMP (PC, 0x11ca);                   // -> wr_ufsc_sub_rsqrt.
.GLOBAL wr_ufsc_ret_949_i0.;
wr_ufsc_ret_949_i0.:
      R14 = DM(-30, I1);
      F14 = F14 * F0;
      DM(28, I4) = R14;
      JUMP (PC, -0x193);                   // -> wr_ufsc_else_775.
.GLOBAL wr_ufsc_else_945_i0.;
wr_ufsc_else_945_i0.:
      R13 = 0x4;
      COMP(R0, R13);
      IF NE JUMP (PC, 0x60);             // -> wr_ufsc_else_951_i0.
.GLOBAL b_519_i0.;
b_519_i0.:
      R1 = DM(38, I4);
      R14 = 0x40400000;
      F1 = F1 * F14, R14 = DM(-30, I1);
      R15 = DM(39, I4);
      F1 = F15 * F14, DM(-28, I1) = R1;
      R12 = DM(2, I1);
      F12 = F1 * F12, R1 = DM(-28, I1);
      R14 = DM(7, I4);
      F0 = F1 * F14, DM(-16, I1) = R12;
      I12 = 0x8316c1;                        // return address - 1: wr_ufsc_ret_952_i0. - 1
      JUMP (PC, 0x10d8);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_952_i0.;
wr_ufsc_ret_952_i0.:
      R1 = DM(7, I4);
      R14 = 0x3f6f7d63;
      F14 = F1 * F14, R1 = DM(-16, I1);
      F1 = F1 * F0, R15 = DM(-28, I1);
      DM(7, I4) = R14;
      R13 = DM(7, I4);
      DM(29, I4) = R1;
      F0 = F15 * F13;
      I12 = 0x8316da;                        // return address - 1: wr_ufsc_ret_953_i0. - 1
      JUMP (PC, 0x10bf);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_953_i0.;
wr_ufsc_ret_953_i0.:
      R13 = DM(-16, I1);
      F13 = F13 * F0;
      R12 = DM(29, I4);
      F13 = F13 - F12;
      R14 = 0x3d000000;
      F13 = F13 * F14;
      R12 = DM(33, I4);
      DM(30, I4) = R13;
      R1 = 0x3e99999a;
      F0 = F12 * F1;
      I12 = 0x8316f3;                        // return address - 1: wr_ufsc_ret_954_i0. - 1
      JUMP (PC, 0x1123);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_954_i0.;
wr_ufsc_ret_954_i0.:
      R13 = DM(-3, I1);
      F0 = F0 * F13;
      I12 = 0x8316fc;                        // return address - 1: wr_ufsc_ret_955_i0. - 1
      JUMP (PC, 0x109d);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_955_i0.;
wr_ufsc_ret_955_i0.:
      DM(31, I4) = R0;
      JUMP (PC, -0x1f6);                   // -> wr_ufsc_else_775.
.GLOBAL wr_ufsc_else_951_i0.;
wr_ufsc_else_951_i0.:
      R14 = 0x5;
      COMP(R0, R14);
      IF NE JUMP (PC, -0x1fc);             // -> wr_ufsc_else_775.
.GLOBAL b_520_i0.;
b_520_i0.:
      R12 = DM(39, I4);
      R14 = DM(33, I4);
      R13 = DM(35, I4);
      R15 = DM(34, I4);
      R0 = 0x3e19999a;
      F13 = MAX(F13, F0), DM(-16, I1) = R14;
      R0 = DM(39, I4);
      F15 = F12 * F15, R12 = DM(2, I1);
      F12 = F0 * F12, R14 = DM(2, I1);
      F15 = F15 * F14, R1 = DM(5, I1);
      DM(14, I4) = R12;
      F13 = F13 * F1, R0 = DM(-16, I1);
      DM(15, I4) = R15;
      DM(16, I4) = R13;
      I12 = 0x83172f;                        // return address - 1: wr_ufsc_ret_958_i0. - 1
      JUMP (PC, 0x10e7);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_958_i0.;
wr_ufsc_ret_958_i0.:
      R13 = DM(-3, I1);
      F0 = F0 * F13;
      I12 = 0x831738;                        // return address - 1: wr_ufsc_ret_959_i0. - 1
      JUMP (PC, 0x1061);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_959_i0.;
wr_ufsc_ret_959_i0.:
      DM(17, I4) = R0;
      R12 = 0x40400000;
      R13 = DM(-16, I1);
      F12 = F12 * F13;
      R1 = 0x3ba3d70a;
      F0 = F12 + F1;
      I12 = 0x83174b;                        // return address - 1: wr_ufsc_ret_960_i0. - 1
      JUMP (PC, 0x10cb);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_960_i0.;
wr_ufsc_ret_960_i0.:
      R14 = DM(-3, I1);
      F0 = F0 * F14;
      I12 = 0x831754;                        // return address - 1: wr_ufsc_ret_961_i0. - 1
      JUMP (PC, 0x1045);                   // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_961_i0.;
wr_ufsc_ret_961_i0.:
      DM(18, I4) = R0;
      JUMP (PC, -0x24e);                   // -> wr_ufsc_else_775.
.GLOBAL wr_ufsc_else_777.;
wr_ufsc_else_777.:
      R8 = DM(12, I1);
      COMP(R0, R8);
      IF NE JUMP (PC, 0xc6);             // -> wr_ufsc_else_785.
.GLOBAL b_474.;
b_474.:
      R13 = DM(1, I4);
      R1 = LSHIFT R13 BY 13;
      R14 = R13 AND R1, DM(-29, I1) = R5;
      R1 = R1 OR R13;
      R1 = R1 - R14;
      R15 = LSHIFT R1 BY -17;
      R13 = R1 OR R15;
      R1 = R1 AND R15;
      R13 = R13 - R1;
      R8 = LSHIFT R13 BY 5;
      R15 = R13 AND R8;
      R13 = R13 OR R8;
      R13 = R13 - R15;
      R0 = DM(26, I4);
      R2 = DM(5, I4);
      R8 = LSHIFT R13 BY -8;
      F0 = F0 * F2;
      R15 = -0x18;
      F8 = FLOAT R8 BY R15;
      DM(1, I4) = R13;
      COMP(F8, F0);
      IF GE JUMP (PC, 0x2b);             // -> wr_ufsc_else_787.
.GLOBAL wr_ufsc_sub_gbi_i0.;
wr_ufsc_sub_gbi_i0.:
      R15 = DM(1, I4);
      R8 = LSHIFT R15 BY 13;
      R1 = R15 OR R8, R14 = DM(10, I1);
      R13 = R15 AND R8;
      R12 = R1 - R13;
      R0 = LSHIFT R12 BY -17;
      R15 = R12 OR R0;
      R13 = R12 AND R0;
      R8 = R15 - R13;
      R12 = LSHIFT R8 BY 5;
      R15 = R8 OR R12;
      R1 = R8 AND R12;
      R8 = R15 - R1;
      F1 = FLOAT R8 BY R14;
      R14 = DM(28, I4);
      F0 = F1 * F14;
      DM(1, I4) = R8;
      DM(-29, I1) = R0;
.GLOBAL wr_ufsc_else_787.;
wr_ufsc_else_787.:
      R0 = DM(27, I4);
      F0 = F2 * F0, R13 = DM(-17, I1);
      R13 = R0 AND R13, R8 = DM(-29, I1);
      R14 = DM(20, I4);
      DM(5, I4) = R0;
      R1 = DM(19, I4);
      F8 = F8 - F14, R14 = DM(-15, I1);
      COMP(F13, F14);
      IF LT R0 = PASS R5;
      F8 = F8 * F1, R15 = DM(-17, I1);
      DM(5, I4) = R0;
      R14 = DM(20, I4);
      F14 = F14 + F8, R13 = DM(-15, I1);
      R1 = DM(19, I4);
      R15 = R14 AND R15, R0 = DM(-17, I1);
      DM(20, I4) = R14;
      COMP(F15, F13);
      IF LT R14 = PASS R5;
      R13 = DM(21, I4);
      DM(20, I4) = R14;
      F14 = F14 - F13, R15 = DM(-15, I1);
      R13 = DM(21, I4);
      R12 = DM(22, I4);
      F14 = F14 * F1, R8 = DM(-17, I1);
      F14 = F13 + F14, R13 = DM(-15, I1);
      DM(21, I4) = R14;
      R0 = R14 AND R0, R1 = DM(-17, I1);
      COMP(F0, F15);
      IF LT R14 = PASS R5;
      R0 = DM(19, I4);
      DM(21, I4) = R14;
      F14 = F14 - F12, R15 = DM(-15, I1);
      F14 = F14 * F0;
      R0 = DM(22, I4);
      F0 = F0 + F14;
      R14 = DM(23, I4);
      DM(22, I4) = R0;
      R8 = R8 AND R0;
      COMP(F8, F13);
      IF LT R0 = PASS R5;
      DM(22, I4) = R0;
      F0 = F0 - F14;
      R14 = DM(19, I4);
      F14 = F14 * F0;
      R8 = DM(23, I4);
      F8 = F8 + F14;
      DM(23, I4) = R8;
      R1 = R1 AND R8;
      COMP(F1, F15);
      IF LT R8 = PASS R5;
      DM(-29, I1) = R8;
      DM(23, I4) = R8;
      DM(-9, I1) = R8;
      JUMP (PC, -0x282);                   // -> wr_ufsc_fi_784.
.GLOBAL wr_ufsc_else_785.;
wr_ufsc_else_785.:
      R13 = 0x4;
      COMP(R0, R13);
      IF NE JUMP (PC, 0x3d);             // -> wr_ufsc_else_795.
.GLOBAL b_476.;
b_476.:
      R1 = DM(2, I4);
      R12 = 0x1f;
      R1 = R1 AND R12;
      F1 = FLOAT R1 BY R5;
      R8 = DM(30, I4);
      F8 = F8 * F1;
      R13 = DM(29, I4);
      F13 = F13 + F8;
      R8 = DM(6, I4);
      F0 = F8 + F13;
      I12 = 0x83183f;                        // return address - 1: wr_ufsc_ret_796. - 1
      JUMP (PC, 0x1064);                   // -> wr_ufsc_sub_frac.
.GLOBAL wr_ufsc_ret_796.;
wr_ufsc_ret_796.:
      R1 = DM(-12, I1);
      DM(6, I4) = R0;
      F0 = F0 * F1;
      I12 = 0x83184a;                        // return address - 1: wr_ufsc_ret_797. - 1
      JUMP (PC, 0x1068);                   // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_797.;
wr_ufsc_ret_797.:
      R1 = DM(31, I4);
      R15 = DM(8, I4);
      F12 = F15 * F1, R13 = DM(-15, I1);
      F8 = F0 * F15, R1 = DM(-17, I1);
      DM(8, I4) = R12;
      R8 = R12 AND R1, DM(-9, I1) = R8;
      COMP(F8, F13);
      IF LT R12 = PASS R5;
      DM(8, I4) = R12;
      JUMP (PC, -0x2c2);                   // -> wr_ufsc_fi_784.
.GLOBAL wr_ufsc_else_795.;
wr_ufsc_else_795.:
      R1 = 0x5;
      COMP(R0, R1);
      IF NE JUMP (PC, -0x2c8);             // -> wr_ufsc_fi_784.
.GLOBAL b_477.;
b_477.:
      R1 = DM(10, I4);
      R13 = DM(-12, I1);
      F0 = F1 * F13;
      I12 = 0x831874;                        // return address - 1: wr_ufsc_ret_801. - 1
      JUMP (PC, 0x103e);                   // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_801.;
wr_ufsc_ret_801.:
      R12 = DM(10, I4);
      R8 = DM(15, I4);
      F0 = F12 + F8, DM(-29, I1) = R0;
      I12 = 0x831881;                        // return address - 1: wr_ufsc_ret_802. - 1
      JUMP (PC, 0x1022);                   // -> wr_ufsc_sub_frac.
.GLOBAL wr_ufsc_ret_802.;
wr_ufsc_ret_802.:
      R1 = DM(12, I4);
      R15 = DM(16, I4);
      F1 = F1 * F15, R13 = DM(-29, I1);
      R8 = DM(15, I4);
      F13 = F13 * F1;
      R10 = DM(14, I4);
      F13 = F13 * F8;
      DM(10, I4) = R0;
      F13 = F13 + F10;
      R14 = DM(11, I4);
      DM(6, I1) = R13;
      R10 = DM(6, I1);
      F0 = F14 + F10;
      I12 = 0x83189f;                        // return address - 1: wr_ufsc_ret_803. - 1
      JUMP (PC, 0x1004);                   // -> wr_ufsc_sub_frac.
.GLOBAL wr_ufsc_ret_803.;
wr_ufsc_ret_803.:
      DM(11, I4) = R0;
      R13 = DM(-12, I1);
      F0 = F0 * F13;
      I12 = 0x8318aa;                        // return address - 1: wr_ufsc_ret_804. - 1
      JUMP (PC, 0x1008);                   // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_804.;
wr_ufsc_ret_804.:
      R15 = DM(13, I4);
      F12 = F0 * F15, R0 = DM(-17, I1);
      R1 = DM(12, I4);
      R14 = DM(17, I4);
      F1 = F1 * F14, DM(-29, I1) = R12;
      R15 = DM(18, I4);
      R0 = R1 AND R0, R13 = DM(-15, I1);
      R12 = DM(13, I4);
      F12 = F12 * F15, R8 = DM(-15, I1);
      DM(12, I4) = R1;
      DM(13, I4) = R12;
      COMP(F0, F13);
      IF LT R1 = PASS R5;
      DM(12, I4) = R1;
      R15 = DM(-17, I1);
      R15 = R12 AND R15, R1 = DM(-29, I1);
      COMP(F15, F8), DM(-9, I1) = R1;
      IF LT R12 = PASS R5;
      DM(13, I4) = R12;
      JUMP (PC, -0x33a);                   // -> wr_ufsc_fi_784.
.GLOBAL wr_ufsc_rt_lvstep.;
wr_ufsc_rt_lvstep.:
      R13 = DM(264, I1);
      R13 = PASS R13;
      IF EQ JUMP (PC, 0x1b);             // -> wr_ufsc_else_814.
.GLOBAL b_479.;
b_479.:
      R1 = 0x0;
      DM(255, I1) = R1;
      R12 = DM(32, I1);
      R12 = PASS R12;
      IF EQ JUMP (PC, 0x8);             // -> wr_ufsc_else_815.
.GLOBAL b_480.;
b_480.:
      R12 = DM(-32, I1);
      DM(255, I1) = R12;
.GLOBAL wr_ufsc_else_815.;
wr_ufsc_else_815.:
      R14 = DM(255, I1);
      DM(256, I1) = R14;
.GLOBAL wr_ufsc_fi_816.;
wr_ufsc_fi_816.:
      JUMP (M14, I12);
.GLOBAL wr_ufsc_else_814.;
wr_ufsc_else_814.:
      R1 = DM(32, I1);
      R1 = PASS R1;
      IF EQ JUMP (PC, 0x14);             // -> wr_ufsc_else_817.
.GLOBAL b_481.;
b_481.:
      R15 = DM(255, I1);
      R12 = 0x3e800000;
      F12 = F15 + F12, R13 = DM(-32, I1);
      F13 = MIN(F12, F13);
      DM(256, I1) = R13;
      JUMP (PC, -0x16);                   // -> wr_ufsc_fi_816.
.GLOBAL wr_ufsc_else_817.;
wr_ufsc_else_817.:
      R12 = DM(255, I1);
      R15 = 0x3e800000;
      F12 = F12 - F15;
      R13 = 0x0;
      F1 = MAX(F12, F13);
      DM(256, I1) = R1;
      JUMP (PC, -0x27);                   // -> wr_ufsc_fi_816.
.GLOBAL wr_ufsc_rt_mix.;
wr_ufsc_rt_mix.:
      R13 = DM(972, I3);
      R13 = PASS R13;
      IF NE JUMP (PC, 0x31);             // -> wr_ufsc_else_819.
.GLOBAL b_482.;
b_482.:
      R12 = DM(255, I1);
      R1 = DM(-32, I1);
      COMP(F12, F1);
      IF NE JUMP (PC, 0x5c);             // -> wr_ufsc_else_820.
.GLOBAL b_483.;
b_483.:
      R0 = DM(256, I1);
      COMP(F0, F1);
      IF NE JUMP (PC, 0x23);             // -> wr_ufsc_else_821.
.GLOBAL b_484.;
b_484.:
      R1 = DM(3, I1);
      I2 = -0x6efffd94;
      R12 = 0x20;
      DM(4, I1) = R12;
      LCNTR = R1, DO wr_ufsc_loop_822_e65. UNTIL LCE;
.GLOBAL wr_ufsc_loop_822.;
wr_ufsc_loop_822.:
      R14 = DM(0, I2);
      DM(32, I2) = R14;
      R13 = DM(I2, M6);
      R15 = DM(0, I2);
      DM(32, I2) = R15;
.GLOBAL wr_ufsc_loop_822_e65.;
wr_ufsc_loop_822_e65.:
      R14 = DM(I2, M6);
.GLOBAL wr_ufsc_else_819.;
wr_ufsc_else_819.:
      JUMP (M14, I12);
.GLOBAL wr_ufsc_else_821.;
wr_ufsc_else_821.:
      R9 = DM(255, I1);
      R4 = 0x20;
      F12 = F0 - F9, DM(4, I1) = R4;
      I2 = -0x6efffd94;
      DM(-27, I1) = R12;
      R7 = DM(-27, I1);
      LCNTR = R4, DO wr_ufsc_loop_824_e66. UNTIL LCE;
.GLOBAL wr_ufsc_loop_824.;
wr_ufsc_loop_824.:
      R1 = DM(96, I2);
      F1 = F7 * F1, R14 = DM(0, I2);
      R2 = DM(32, I2);
      F1 = F1 + F9;
      F14 = F14 - F2;
      F14 = F14 * F1;
      F14 = F14 + F2;
      DM(32, I2) = R14;
.GLOBAL wr_ufsc_loop_824_e66.;
wr_ufsc_loop_824_e66.:
      R13 = DM(I2, M6);
.GLOBAL wr_ufsc_loop_824_z.;
wr_ufsc_loop_824_z.:
      R4 = 0x0;
      JUMP (PC, -0x31);                   // -> wr_ufsc_else_819.
.GLOBAL wr_ufsc_else_820.;
wr_ufsc_else_820.:
      R9 = DM(255, I1);
      R4 = 0x20;
      R13 = DM(256, I1);
      F13 = F13 - F9, DM(4, I1) = R4;
      DM(-27, I1) = R13;
      R7 = DM(-27, I1);
      I2 = -0x6efffd94;
      LCNTR = R4, DO wr_ufsc_loop_826_e67. UNTIL LCE;
.GLOBAL wr_ufsc_loop_826.;
wr_ufsc_loop_826.:
      R1 = DM(96, I2);
      F15 = F7 * F1, R1 = DM(0, I2);
      R2 = DM(32, I2);
      F0 = F9 + F15;
      F1 = F1 - F2;
      F13 = F0 * F1;
      F13 = F13 + F2;
      DM(32, I2) = R13;
.GLOBAL wr_ufsc_loop_826_e67.;
wr_ufsc_loop_826_e67.:
      R1 = DM(I2, M6);
.GLOBAL wr_ufsc_loop_826_z.;
wr_ufsc_loop_826_z.:
      R4 = 0x0;
      JUMP (PC, -0x66);                   // -> wr_ufsc_else_819.
.GLOBAL wr_ufsc_rt_shift.;
wr_ufsc_rt_shift.:
      R15 = DM(23, I1);
      R2 = 0xd04;
      R15 = R15 + R2, R4 = DM(26, I3);
      R4 = PASS R4;
      I0 = R15;
      IF NE JUMP (PC, 0x31);             // -> wr_ufsc_else_827.
.GLOBAL b_486.;
b_486.:
      R12 = 0x0;
      DM(3, I0) = R12;
      DM(4, I0) = R12;
      DM(0, I0) = R12;
      DM(7, I0) = R12;
      DM(6, I0) = R12;
      DM(1, I0) = R12;
      DM(8, I0) = R12;
      DM(2, I0) = R12;
      DM(11, I0) = R12;
      DM(9, I0) = R12;
      DM(10, I0) = R12;
      DM(5, I0) = R12;
      DM(14, I0) = R12;
      DM(18, I0) = R12;
      DM(17, I0) = R12;
      DM(12, I0) = R12;
      DM(16, I0) = R12;
      DM(15, I0) = R12;
      DM(19, I0) = R12;
      DM(13, I0) = R12;
      R15 = DM(-31, I1);
      DM(26, I3) = R15;
.GLOBAL wr_ufsc_else_827.;
wr_ufsc_else_827.:
      R0 = DM(251, I1);
      DM(-5, I1) = R0;
      I2 = -0x6efffd94;
      R13 = 0x20;
      DM(4, I1) = R13;
      R4 = DM(2, I0);
      R14 = DM(1, I0);
      DM(-13, I1) = R14;
      R14 = DM(10, I0);
      DM(6, I1) = R14;
      R14 = DM(16, I0);
      DM(20, I1) = R14;
      R1 = DM(17, I0);
      DM(24, I1) = R1;
      R12 = DM(18, I0);
      DM(31, I1) = R12;
      R1 = DM(19, I0);
      DM(32, I1) = R1;
      R9 = DM(8, I0);
      DM(33, I1) = R9;
      R2 = DM(9, I0);
      DM(34, I1) = R2;
      R1 = DM(-0x6dfffccc);
      DM(-16, I1) = R1;
      R14 = DM(-0x6dfffcc8);
      DM(56, I1) = R14;
      R0 = DM(-0x6dfffcc4);
      DM(57, I1) = R0;
      R0 = DM(-0x6dfffcc0);
      DM(58, I1) = R0;
      R14 = DM(-0x6dfffcbc);
      DM(372, I1) = R14;
      R12 = DM(-0x6dfffcb8);
      DM(373, I1) = R12;
      R2 = DM(-0x6dfffcb4);
      DM(374, I1) = R2;
      R15 = DM(-0x6dfffcb0);
      DM(375, I1) = R15;
      R12 = DM(0, I0);
      DM(39, I1) = R12;
      R0 = DM(11, I0);
      DM(40, I1) = R0;
      R2 = DM(12, I0);
      DM(41, I1) = R2;
      R1 = DM(13, I0);
      DM(42, I1) = R1;
      R14 = DM(14, I0);
      DM(43, I1) = R14;
      R1 = DM(15, I0);
      DM(44, I1) = R1;
      R1 = DM(3, I0);
      DM(45, I1) = R1;
      R15 = DM(4, I0);
      DM(46, I1) = R15;
      R0 = DM(5, I0);
      DM(47, I1) = R0;
      R2 = DM(6, I0);
      DM(48, I1) = R2;
      R14 = DM(7, I0);
      DM(49, I1) = R14;
.GLOBAL wr_ufsc_loop_828.;
wr_ufsc_loop_828.:
      R15 = DM(33, I1);
      R12 = DM(46, I1);
      R0 = DM(56, I1);
      R1 = DM(57, I1);
      R14 = DM(-16, I1);
      R13 = DM(34, I1);
      R9 = DM(32, I2);
      DM(-28, I1) = R9;
      R9 = DM(-28, I1);
      F15 = F9 + F15, R9 = DM(-13, I1);
      F14 = F14 * F15, R15 = DM(6, I1);
      F14 = F14 - F9, R9 = DM(6, I1);
      R7 = DM(33, I1);
      DM(33, I1) = R12;
      R12 = DM(47, I1);
      F13 = F13 + F14;
      F13 = F13 * F0;
      R0 = DM(34, I1);
      DM(34, I1) = R12;
      F13 = F13 - F7;
      DM(47, I1) = R13;
      DM(46, I1) = R14;
      R14 = DM(40, I1);
      F13 = F13 + F9, R12 = DM(-28, I1);
      R10 = DM(49, I1);
      F13 = F1 * F13, R1 = DM(20, I1);
      F13 = F13 - F0, R0 = DM(-13, I1);
      DM(40, I1) = R10;
      F14 = F13 + F14, R9 = DM(24, I1);
      R7 = DM(372, I1);
      R10 = DM(48, I1);
      DM(6, I1) = R10;
      DM(48, I1) = R13;
      R13 = DM(58, I1);
      F13 = F13 * F14, R10 = DM(20, I1);
      F13 = F13 - F15, R14 = DM(24, I1);
      R15 = DM(41, I1);
      F12 = F12 + F10, DM(20, I1) = R15;
      F12 = F7 * F12, DM(-25, I1) = R13;
      DM(49, I1) = R13;
      F12 = F12 - F0, R15 = DM(31, I1);
      DM(41, I1) = R12;
      R0 = DM(374, I1);
      R13 = DM(373, I1);
      R10 = DM(43, I1);
      R7 = DM(42, I1);
      F12 = F12 + F9, DM(24, I1) = R7;
      R7 = DM(375, I1);
      R9 = DM(32, I1);
      F12 = F13 * F12, R13 = DM(31, I1);
      F12 = F12 - F1, DM(31, I1) = R10;
      F13 = F13 + F12;
      DM(42, I1) = R12;
      R12 = DM(32, I1);
      F13 = F0 * F13, R0 = DM(-12, I1);
      R1 = DM(44, I1);
      F13 = F13 - F14, R14 = DM(-25, I1);
      DM(43, I1) = R13;
      F13 = F13 + F12, R12 = DM(-11, I1);
      F13 = F13 * F7;
      F0 = F0 * F4;
      F2 = F13 - F15;
      DM(44, I1) = R2;
      R13 = 0x0;
      R15 = 0x0;
      DM(32, I1) = R1;
      R1 = DM(32, I2);
      DM(-27, I1) = R2;
      R7 = DM(39, I1);
      DM(39, I1) = R1;
      DM(-13, I1) = R7;
      R1 = 0x42800000;
      R7 = DM(45, I1);
      DM(45, I1) = R14;
      F0 = F0 + F1, DM(-28, I1) = R7;
      F0 = MAX(F0, F13), R14 = DM(-10, I1);
      R13 = 0x0;
      F1 = MIN(F0, F12), R0 = DM(-14, I1);
      R12 = TRUNC F1, R7 = DM(-28, I1);
      R15 = MAX(R12, R15), R12 = DM(-12, I1);
      R0 = MIN(R15, R0), R15 = DM(-14, I1);
      F13 = FLOAT R0 BY R13, R10 = DM(-11, I1);
      F1 = F1 - F13;
      R0 = LSHIFT R0 BY 2;
      R14 = R14 + R0, R13 = DM(-10, I1);
      I5 = R14;
      R14 = DM(0, I5);
      F12 = F12 * F4;
      R0 = 0x0;
      F0 = MAX(F12, F0);
      F0 = MIN(F0, F10);
      R12 = DM(1, I5);
      F12 = F12 - F14;
      F1 = F1 * F12;
      F1 = F1 + F14;
      F1 = F1 * F7;
      R12 = 0x0;
      R14 = TRUNC F0, R10 = DM(-5, I1);
      R12 = MAX(R14, R12), R14 = DM(-32, I1);
      R15 = MIN(R12, R15);
      R12 = LSHIFT R15 BY 2;
      R12 = R12 + R13;
      R13 = 0x0;
      F13 = FLOAT R15 BY R13, R15 = DM(4, I1);
      I5 = R12;
      R12 = DM(0, I5);
      F0 = F0 - F13;
      R15 = R15 - 1;
      R13 = DM(1, I5);
      F10 = F4 + F10, DM(4, I1) = R15;
      F13 = F13 - F12;
      F0 = F0 * F13;
      F0 = F0 + F12;
      R12 = 0x0;
      F0 = F0 * F2;
      F0 = F0 + F1;
      R1 = TRUNC F10, DM(0, I2) = R0;
      F1 = FLOAT R1 BY R12, R13 = DM(I2, M6);
      F0 = F1 - F14;
      R13 = PASS R1;
      COMP(F10, F1);
      IF LT R13 = PASS R0;
      F4 = F10 - F13;
      R7 = PASS R9;
      R9 = PASS R2;
      R10 = PASS R0;
      R15 = PASS R15;
      IF NE JUMP (PC, -0x10c);             // -> wr_ufsc_loop_828.
.GLOBAL wr_ufsc_loop_828_x1112.;
wr_ufsc_loop_828_x1112.:
      R12 = DM(6, I1);
      R1 = DM(20, I1);
      R14 = DM(24, I1);
      R13 = DM(31, I1);
      R0 = DM(32, I1);
      DM(10, I0) = R12;
      DM(16, I0) = R1;
      DM(17, I0) = R14;
      DM(18, I0) = R13;
      R12 = DM(-13, I1);
      DM(2, I0) = R4;
      DM(19, I0) = R0;
      DM(-16, I1) = R7;
      R15 = DM(33, I1);
      DM(8, I0) = R15;
      DM(1, I0) = R12;
      R12 = DM(34, I1);
      R14 = DM(40, I1);
      R1 = DM(41, I1);
      R15 = DM(42, I1);
      R0 = DM(43, I1);
      DM(9, I0) = R12;
      DM(11, I0) = R14;
      DM(12, I0) = R1;
      DM(13, I0) = R15;
      DM(14, I0) = R0;
      R12 = DM(44, I1);
      R15 = DM(39, I1);
      DM(15, I0) = R12;
      R14 = DM(45, I1);
      DM(0, I0) = R15;
      R12 = DM(46, I1);
      R0 = DM(47, I1);
      R1 = DM(48, I1);
      R13 = DM(49, I1);
      DM(4, I0) = R12;
      DM(5, I0) = R0;
      DM(6, I0) = R1;
      DM(7, I0) = R13;
      R15 = DM(4, I0);
      R13 = R15 AND R6, R0 = DM(-15, I1);
      R1 = 0x0;
      DM(3, I0) = R14;
      R12 = DM(5, I0);
      COMP(F13, F0);
      IF LT R15 = PASS R1;
      R13 = R12 AND R6, R14 = DM(6, I0);
      COMP(F13, F0), DM(4, I0) = R15;
      IF LT R12 = PASS R1;
      R15 = R14 AND R6, R13 = DM(7, I0);
      COMP(F15, F0), DM(5, I0) = R12;
      IF LT R14 = PASS R1;
      R15 = R13 AND R6, R12 = DM(8, I0);
      COMP(F15, F0), DM(6, I0) = R14;
      IF LT R13 = PASS R1;
      R14 = R12 AND R6, R15 = DM(9, I0);
      COMP(F14, F0), DM(7, I0) = R13;
      IF LT R12 = PASS R1;
      R14 = R15 AND R6, R13 = DM(10, I0);
      COMP(F14, F0), DM(8, I0) = R12;
      IF LT R15 = PASS R1;
      R12 = R13 AND R6, R14 = DM(11, I0);
      COMP(F12, F0), DM(9, I0) = R15;
      IF LT R13 = PASS R1;
      R15 = R14 AND R6, R12 = DM(12, I0);
      COMP(F15, F0), DM(10, I0) = R13;
      IF LT R14 = PASS R1;
      R15 = R12 AND R6, R13 = DM(13, I0);
      COMP(F15, F0), DM(11, I0) = R14;
      IF LT R12 = PASS R1;
      R14 = R13 AND R6, R15 = DM(14, I0);
      COMP(F14, F0), DM(12, I0) = R12;
      IF LT R13 = PASS R1;
      R14 = R15 AND R6, R12 = DM(16, I0);
      COMP(F14, F0), DM(13, I0) = R13;
      IF LT R15 = PASS R1;
      R14 = R2 AND R6, R13 = DM(17, I0);
      DM(14, I0) = R15;
      R15 = PASS R2;
      COMP(F14, F0);
      IF LT R15 = PASS R1;
      R14 = R12 AND R6, DM(15, I0) = R15;
      COMP(F14, F0);
      IF LT R12 = PASS R1;
      R14 = R13 AND R6, R15 = DM(18, I0);
      COMP(F14, F0), DM(16, I0) = R12;
      IF LT R13 = PASS R1;
      R14 = R15 AND R6, R12 = DM(19, I0);
      COMP(F14, F0), DM(17, I0) = R13;
      IF LT R15 = PASS R1;
      R13 = R12 AND R6, DM(18, I0) = R15;
      COMP(F13, F0);
      IF LT R12 = PASS R1;
      DM(19, I0) = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_form.;
wr_ufsc_rt_form.:
      R13 = I12;
      R12 = DM(23, I1);
      DM(394, I1) = R13;
      R14 = 0xd54;
      R12 = R14 + R12, R13 = DM(27, I3);
      I0 = R12;
      R13 = PASS R13;
      IF NE JUMP (PC, 0x15);             // -> wr_ufsc_else_848.
.GLOBAL b_488.;
b_488.:
      R0 = DM(-31, I1);
      R12 = 0x0;
      DM(6, I0) = R12;
      DM(5, I0) = R12;
      DM(10, I0) = R12;
      DM(11, I0) = R12;
      DM(27, I3) = R0;
      R0 = -0x1;
      DM(0, I0) = R0;
.GLOBAL wr_ufsc_else_848.;
wr_ufsc_else_848.:
      R1 = DM(251, I1);
      R15 = DM(0, I0);
      COMP(R15, R1);
      IF EQ JUMP (PC, 0x1d5);             // -> wr_ufsc_else_849.
.GLOBAL b_489.;
b_489.:
      R0 = 0x3c010204;
      R14 = 0x0;
      F15 = FLOAT R1 BY R14, R13 = DM(12, I1);
      F0 = F15 * F0, R15 = DM(-32, I1);
      R12 = 0x40800000;
      F12 = F0 * F12, DM(0, I0) = R1;
      R1 = TRUNC F12, DM(-5, I1) = R12;
      R12 = MIN(R1, R13), R13 = DM(-5, I1);
      F14 = FLOAT R12 BY R14, DM(-13, I1) = R12;
      F1 = F13 - F14, R12 = DM(-13, I1);
      R12 = LSHIFT R12 BY 1;
      R13 = 0x2;
      R14 = LSHIFT R12 BY 2;
      R0 = -0x6dfffcac;
      R14 = R14 + R0, DM(-2, I1) = R1;
      R1 = R13 + R12, R13 = DM(-2, I1);
      I2 = R14;
      R14 = LSHIFT R1 BY 2;
      R0 = R14 + R0, R14 = DM(0, I2);
      I2 = R0;
      F1 = F15 - F13, R15 = DM(0, I2);
      DM(-29, I1) = R15;
      R2 = DM(-2, I1);
      DM(-9, I1) = R14;
      R14 = DM(-9, I1);
      F14 = F14 * F1, R15 = DM(23, I1);
      R0 = 0xd68;
      R13 = R15 + R0, R15 = DM(-29, I1);
      F15 = F15 * F2, DM(25, I1) = R12;
      F15 = F15 + F14;
      DM(29, I1) = R15;
      R14 = 0x3dffffff;
      DM(253, I1) = R15;
      DM(258, I1) = R14;
      DM(254, I1) = R13;
      I12 = 0x831d04;                        // return address - 1: wr_ufsc_rret_850. - 1
      JUMP (PC, 0x9eb);                   // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_850.;
wr_ufsc_rret_850.:
      R12 = DM(25, I1);
      R13 = DM(-31, I1);
      R13 = R13 + R12, R14 = DM(25, I1);
      R1 = DM(12, I1);
      R14 = R14 + R1, R15 = DM(-2, I1);
      R12 = LSHIFT R13 BY 2;
      R13 = LSHIFT R14 BY 2;
      R0 = -0x6dfffcac;
      R14 = R12 + R0, R1 = DM(-32, I1);
      R13 = R13 + R0, R2 = DM(-2, I1);
      I2 = R14;
      I5 = R13;
      F0 = F1 - F15, R15 = DM(0, I2);
      R13 = DM(0, I5);
      DM(-9, I1) = R15;
      DM(-29, I1) = R13;
      R13 = DM(-9, I1);
      F15 = F13 * F0, R12 = DM(-29, I1);
      F1 = F12 * F2, R13 = DM(23, I1);
      F1 = F1 + F15;
      R0 = 0xd7c;
      R13 = R13 + R0, DM(29, I1) = R1;
      DM(253, I1) = R1;
      R15 = 0x3dffffff;
      DM(258, I1) = R15;
      DM(254, I1) = R13;
      I12 = 0x831d4c;                        // return address - 1: wr_ufsc_rret_851. - 1
      JUMP (PC, 0x9a3);                   // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_851.;
wr_ufsc_rret_851.:
      R8 = DM(251, I1);
      R14 = 0x0;
      F4 = FLOAT R8 BY R14, R14 = DM(-32, I1);
      R2 = 0x3d800000;
      F2 = F4 * F2, R4 = DM(3, I0);
      F5 = MIN(F2, F14);
      R3 = 0x3f4ccccd;
      F3 = F3 * F5;
      R4 = PASS R4, DM(-5, I1) = R3;
      IF EQ JUMP (PC, 0x109);             // -> wr_ufsc_else_852.
.GLOBAL b_490.;
b_490.:
      R1 = DM(2, I0);
      DM(1, I0) = R1;
.GLOBAL wr_ufsc_fi_853.;
wr_ufsc_fi_853.:
      R2 = DM(-5, I1);
      DM(2, I0) = R2;
      R8 = DM(-31, I1);
      DM(3, I0) = R8;
.GLOBAL wr_ufsc_fi_854.;
wr_ufsc_fi_854.:
      R9 = DM(2, I0);
      R13 = DM(1, I0);
      R4 = 0x3d000000;
      F9 = F9 - F13, R14 = DM(1, I0);
      F4 = F9 * F4, R15 = DM(2, I0);
      R8 = 0x0;
      DM(29, I1) = R4;
      DM(-6, I1) = R8;
      I5 = -0x6efffd94;
      R0 = 0x20;
      DM(4, I1) = R0;
.GLOBAL wr_ufsc_loop_855.;
wr_ufsc_loop_855.:
      R12 = DM(23, I1);
      R9 = DM(32, I5);
      R2 = 0xd68;
      R2 = R12 + R2, R12 = DM(-6, I1);
      R0 = DM(-31, I1);
      I2 = R2;
      R0 = R12 + R0, R12 = DM(1, I2);
      DM(262, I1) = R0;
      F0 = F9 - F12, R1 = DM(0, I2);
      DM(259, I1) = R9;
      R13 = DM(2, I2);
      F13 = F13 * F1, R7 = DM(3, I2);
      DM(254, I1) = R2;
      F2 = F7 * F0, R5 = DM(4, I2);
      F13 = F13 + F2;
      F8 = F7 * F1, DM(-13, I1) = R13;
      F2 = F0 * F5, F0 = F8 + F12, R8 = DM(23, I1);
      F2 = F2 + F0;
      F0 = F13 + F13;
      F0 = F0 - F1;
      F0 = F2 + F2, DM(0, I2) = R0;
      R1 = 0xd7c;
      F0 = F0 - F12;
      R12 = R8 + R1, DM(1, I2) = R0;
      DM(260, I1) = R13;
      DM(261, I1) = R2;
      I2 = R12;
      R0 = DM(0, I2);
      R13 = DM(1, I2);
      F6 = F9 - F13, R4 = DM(3, I2);
      F2 = F4 * F6, R3 = DM(2, I2);
      DM(254, I1) = R12;
      F12 = F3 * F0, R5 = DM(4, I2);
      F8 = F4 * F0;
      F7 = F12 + F2;
      F12 = F13 + F8, R2 = DM(-13, I1);
      F10 = F5 * F6;
      F8 = F12 + F10;
      F12 = F7 + F7;
      F9 = F12 - F0;
      F12 = F8 + F8, DM(0, I2) = R9;
      F10 = F12 - F13, R13 = DM(29, I1);
      DM(1, I2) = R10;
      R0 = 0x3dffffff;
      F12 = F0 * F2;
      DM(260, I1) = R7;
      DM(261, I1) = R8;
      R2 = 0x3dffffff;
      F0 = F2 * F7;
      F0 = F0 + F12;
      DM(-5, I1) = R0;
      R1 = 0x0;
      COMP(F13, F1);
      IF NE JUMP (PC, 0x71);             // -> wr_ufsc_else_858.
.GLOBAL b_491.;
b_491.:
      DM(-2, I1) = R15;
.GLOBAL wr_ufsc_fi_859.;
wr_ufsc_fi_859.:
      R12 = DM(-32, I1);
      R13 = DM(-2, I1);
      F0 = F12 - F13, R1 = DM(-2, I1);
      R12 = DM(32, I5);
      F12 = F0 * F12, R0 = DM(-5, I1);
      F0 = F1 * F0, R2 = DM(-30, I1);
      F0 = F0 * F2, R13 = DM(-6, I1);
      F12 = F12 + F0, R0 = DM(-31, I1);
      DM(0, I5) = R12;
      R12 = DM(I5, M6);
      R13 = R13 + R0, R0 = DM(4, I1);
      DM(-6, I1) = R13;
      R13 = R0 - 1;
      DM(4, I1) = R13;
      IF NE JUMP (PC, -0xa2);             // -> wr_ufsc_loop_855.
.GLOBAL b_492.;
b_492.:
      R13 = DM(5, I0);
      R15 = DM(6, I0);
      R14 = DM(-17, I1);
      R0 = R13 AND R14, R1 = DM(-15, I1);
      R14 = 0x0;
      COMP(F0, F1);
      IF LT R13 = PASS R14;
      R1 = DM(-17, I1);
      R1 = R15 AND R1, R0 = DM(-15, I1);
      COMP(F1, F0), DM(5, I0) = R13;
      IF LT R15 = PASS R14;
      R13 = DM(394, I1);
      R1 = DM(-17, I1);
      R0 = R10 AND R1, R1 = DM(-15, I1);
      R12 = PASS R10;
      COMP(F0, F1), DM(6, I0) = R15;
      IF LT R12 = PASS R14;
      R1 = DM(-15, I1);
      DM(11, I0) = R12;
      I12 = R13;
      R12 = DM(-17, I1);
      R0 = R9 AND R12;
      COMP(F0, F1);
      IF GE R14 = PASS R9;
      DM(10, I0) = R14;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_else_852.;
wr_ufsc_else_852.:
      R7 = DM(-5, I1);
      DM(1, I0) = R7;
      JUMP (PC, -0x106);                   // -> wr_ufsc_fi_853.
.GLOBAL wr_ufsc_else_849.;
wr_ufsc_else_849.:
      R5 = DM(2, I0);
      DM(1, I0) = R5;
      JUMP (PC, -0x105);                   // -> wr_ufsc_fi_854.
.GLOBAL wr_ufsc_else_858.;
wr_ufsc_else_858.:
      R13 = DM(262, I1);
      F0 = FLOAT R13 BY R1, R13 = DM(29, I1);
      F13 = F13 * F0;
      F13 = F13 + F14;
      DM(-2, I1) = R13;
      JUMP (PC, -0x76);                   // -> wr_ufsc_fi_859.
.GLOBAL wr_ufsc_rt_water.;
wr_ufsc_rt_water.:
      R1 = I12;
      DM(395, I1) = R1;
      R14 = DM(23, I1);
      R13 = 0xd90;
      R15 = R13 + R14, R14 = DM(28, I3);
      I4 = R15;
      R14 = PASS R14;
      IF NE JUMP (PC, 0x43);             // -> wr_ufsc_else_864.
.GLOBAL b_493.;
b_493.:
      R13 = DM(23, I1);
      R12 = 0x0;
      R14 = 0xddc;
      DM(9, I4) = R12;
      DM(10, I4) = R12;
      DM(14, I4) = R12;
      DM(15, I4) = R12;
      R4 = R14 + R13;
      R1 = 0x6;
      R7 = 0x0;
      R9 = 0x38;
      LCNTR = R1, DO wr_ufsc_loop_865_e68. UNTIL LCE;
.GLOBAL wr_ufsc_loop_865.;
wr_ufsc_loop_865.:
      I0 = R4;
      R4 = R9 + R4, DM(0, I0) = R7;
      DM(6, I0) = R7;
      DM(1, I0) = R7;
      DM(5, I0) = R7;
      DM(10, I0) = R7;
.GLOBAL wr_ufsc_loop_865_e68.;
wr_ufsc_loop_865_e68.:
      DM(11, I0) = R7;
.GLOBAL wr_ufsc_loop_865_z.;
wr_ufsc_loop_865_z.:
      DM(0, I1) = R7;
      DM(0, I4) = R7;
      DM(-4, I1) = R4;
      DM(1, I4) = R7;
      DM(3, I4) = R7;
      DM(8, I4) = R7;
      DM(5, I4) = R7;
      R1 = DM(-31, I1);
      DM(28, I3) = R1;
.GLOBAL wr_ufsc_else_864.;
wr_ufsc_else_864.:
      R12 = DM(251, I1);
      R14 = DM(8, I4);
      R14 = PASS R14, DM(-5, I1) = R12;
      IF EQ JUMP (PC, 0x539);             // -> wr_ufsc_else_866.
.GLOBAL b_495.;
b_495.:
      R0 = DM(6, I4);
      R1 = DM(50, I1);
      COMP(F0, F1);
      IF NE JUMP (PC, 0x414);             // -> wr_ufsc_else_867.
.GLOBAL b_496.;
b_496.:
      R0 = DM(7, I4);
      R1 = DM(-5, I1);
      COMP(F0, F1);
      IF EQ JUMP (PC, 0x103);             // -> wr_ufsc_fi_884.
.GLOBAL b_497.;
b_497.:
      R0 = DM(50, I1);
      R12 = DM(23, I1);
      R13 = DM(50, I1);
      R14 = 0xdb4;
      DM(6, I4) = R13;
      R15 = 0x3fe66666;
      R14 = R14 + R12, R13 = DM(-31, I1);
      DM(254, I1) = R14;
      F15 = F15 * F0;
      DM(253, I1) = R15;
      DM(8, I4) = R13;
      DM(7, I4) = R1;
      R0 = 0x3fb504f4;
      DM(258, I1) = R0;
      I12 = 0x831f1b;                        // return address - 1: wr_ufsc_rret_869. - 1
      JUMP (PC, 0x7d4);                   // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_869.;
wr_ufsc_rret_869.:
      R1 = DM(50, I1);
      R12 = 0x3fe66666;
      F14 = F1 * F12, R12 = DM(23, I1);
      DM(253, I1) = R14;
      R0 = 0x3fb504f4;
      DM(258, I1) = R0;
      R14 = 0xdc8;
      R14 = R14 + R12;
      DM(254, I1) = R14;
      I12 = 0x831f38;                        // return address - 1: wr_ufsc_rret_870. - 1
      JUMP (PC, 0x7b7);                   // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_870.;
wr_ufsc_rret_870.:
      R13 = DM(-0x6fff0780);
      R7 = 0x413ff8a7;
      R1 = DM(50, I1);
      F7 = F7 - F13, R12 = DM(23, I1);
      R15 = 0x40a00000;
      R0 = 0x400ccccd;
      F7 = MIN(F15, F7), R10 = DM(-31, I1);
      F1 = F1 * F0, DM(-2, I1) = R7;
      R7 = 0xddc;
      R9 = R12 + R7, DM(-9, I1) = R1;
      R0 = 0x0;
      DM(-4, I1) = R9;
      DM(-8, I1) = R0;
      R7 = 0x6;
      DM(0, I1) = R7;
.GLOBAL wr_ufsc_loop_871.;
wr_ufsc_loop_871.:
      R7 = DM(-8, I1);
      R12 = LSHIFT R7 BY 2;
      R7 = -0x6dfffc6c;
      R7 = R12 + R7, R1 = DM(-2, I1);
      I2 = R7;
      R7 = DM(0, I2);
      F1 = F1 * F7, R12 = DM(-23, I1);
      F7 = MAX(F1, F12), R12 = DM(-24, I1);
      F15 = MIN(F7, F12);
      R13 = TRUNC F15;
      R12 = 0x0;
      I0 = R9;
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP (PC, 0x7);             // -> wr_ufsc_else_974_i99.
.GLOBAL b_529_i99.;
b_529_i99.:
      R13 = R13 - R10, R12 = DM(-32, I1);
      F14 = F14 - F12;
.GLOBAL wr_ufsc_else_974_i99.;
wr_ufsc_else_974_i99.:
      F1 = F15 - F14, R12 = DM(-22, I1);
      F14 = F12 * F1, R15 = DM(-21, I1);
      F12 = F14 + F15, R14 = DM(-20, I1);
      F0 = F12 * F1, R12 = DM(-19, I1);
      F7 = F0 + F14, R15 = DM(-18, I1);
      F14 = F1 * F7, F0 = FLOAT R10 BY R13, R13 = DM(-32, I1);
      F14 = F14 + F12, DM(12, I0) = R13;
      F12 = F14 * F1, R7 = DM(-9, I1);
      F15 = F15 + F12;
      F1 = F1 * F15;
      F13 = F13 + F1;
      F0 = F0 * F13;
      F7 = F7 * F0;
      R14 = 0x46960000;
      COMP(F7, F14);
      IF LE JUMP (PC, 0xa);             // -> wr_ufsc_else_873.
.GLOBAL b_498.;
b_498.:
      R15 = 0x0;
      DM(12, I0) = R15;
      R7 = 0x447a0000;
.GLOBAL wr_ufsc_else_873.;
wr_ufsc_else_873.:
      DM(253, I1) = R7;
      R14 = 0x3eaaaaab;
      DM(258, I1) = R14;
      DM(254, I1) = R9;
      I12 = 0x831fc2;                        // return address - 1: wr_ufsc_rret_874. - 1
      JUMP (PC, 0x72d);                   // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_874.;
wr_ufsc_rret_874.:
      R0 = DM(-5, I1);
      R1 = 0x3d23d70a;
      F1 = F1 * F0;
      R15 = 0x3f851eb8;
      F1 = F1 + F15;
      F1 = F7 * F1, R12 = DM(8, I1);
      DM(253, I1) = R1;
      R12 = R12 + R9;
      DM(254, I1) = R12;
      R15 = 0x3d924924;
      DM(258, I1) = R15;
      I12 = 0x831fe2;                        // return address - 1: wr_ufsc_rret_875. - 1
      JUMP (PC, 0x70d);                   // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_875.;
wr_ufsc_rret_875.:
      R0 = DM(-8, I1);
      R0 = R10 + R0, R15 = DM(0, I1);
      R13 = 0x38;
      R9 = R13 + R9, DM(-8, I1) = R0;
      R15 = R15 - 1;
      DM(0, I1) = R15;
      IF NE JUMP (PC, -0x91);             // -> wr_ufsc_loop_871.
.GLOBAL wr_ufsc_rret_875_x1135.;
wr_ufsc_rret_875_x1135.:
      DM(-29, I1) = R7;
.GLOBAL wr_ufsc_fi_884.;
wr_ufsc_fi_884.:
      R0 = DM(9, I4);
      R4 = DM(11, I4);
      R3 = DM(10, I4);
      I0 = -0x6efffd14;
      R6 = DM(13, I4);
      I2 = -0x6efffd94;
      R5 = DM(12, I4);
      I12 = 0x83200a;                        // return address - 1: wr_ufsc_rret_892. - 1
      JUMP (PC, 0x73a);                   // -> wr_ufsc_rt_wfil2.
.GLOBAL wr_ufsc_rret_892.;
wr_ufsc_rret_892.:
      DM(9, I4) = R0;
      DM(10, I4) = R3;
      I0 = -0x6efffd94;
      I2 = -0x6efffd94;
      R0 = DM(14, I4);
      R3 = DM(15, I4);
      R4 = DM(16, I4);
      R5 = DM(17, I4);
      R6 = DM(18, I4);
      I12 = 0x832024;                        // return address - 1: wr_ufsc_rret_893. - 1
      JUMP (PC, 0x720);                   // -> wr_ufsc_rt_wfil2.
.GLOBAL wr_ufsc_rret_893.;
wr_ufsc_rret_893.:
      I2 = -0x6efffc94;
      DM(15, I4) = R3;
      DM(14, I4) = R0;
      I0 = -0x6efffd94;
      I3 = -0x6efffd14;
      R10 = DM(3, I1);
      LCNTR = R10, DO wr_ufsc_loop_894_e69. UNTIL LCE;
.GLOBAL wr_ufsc_loop_894.;
wr_ufsc_loop_894.:
      R14 = DM(I0, M6);
      R8 = DM(I3, M6);
      F8 = F8 - F14;
      DM(I2, M6) = R8;
      R14 = DM(I0, M6);
      R11 = DM(I3, M6);
      F11 = F11 - F14;
.GLOBAL wr_ufsc_loop_894_e69.;
wr_ufsc_loop_894_e69.:
      DM(I2, M6) = R11;
.GLOBAL b_501.;
b_501.:
      I0 = -0x6efffe14;
      R5 = -0x80000000;
      LCNTR = R10, DO wr_ufsc_loop_895_e70. UNTIL LCE;
.GLOBAL wr_ufsc_loop_895.;
wr_ufsc_loop_895.:
      DM(I0, M6) = R5;
.GLOBAL wr_ufsc_loop_895_e70.;
wr_ufsc_loop_895_e70.:
      DM(I0, M6) = R5;
.GLOBAL b_502.;
b_502.:
      R11 = DM(23, I1);
      R2 = 0xddc;
      R8 = 0x6;
      R4 = R11 + R2, DM(0, I1) = R8;
      DM(-4, I1) = R4;
.GLOBAL wr_ufsc_loop_896.;
wr_ufsc_loop_896.:
      I2 = -0x6efffc94;
      R9 = DM(-4, I1);
      I0 = R9;
      R4 = DM(2, I0);
      R0 = DM(0, I0);
      R5 = DM(3, I0);
      R12 = DM(1, I0);
      I3 = -0x6efffe94;
      R8 = DM(I2, M6);
      R6 = DM(4, I0);
      R7 = DM(3, I1);
      LCNTR = R7, DO wr_ufsc_loop_967_i102_e71. UNTIL LCE;
.GLOBAL wr_ufsc_loop_967_i102.;
wr_ufsc_loop_967_i102.:
      F11 = F0 * F5, F1 = F8 - F12, R10 = DM(I2, M6);
      F14 = F0 * F4, F11 = F11 + F12;
      F9 = F1 * F5;
      F15 = F1 * F6, F1 = F9 + F14;
      F15 = F11 + F15, DM(I3, M6) = R1;
      F11 = F1 + F1, R8 = DM(I2, M6);
      F9 = F15 + F15;
      F1 = F11 - F0;
      F11 = F1 * F5, F14 = F9 - F12;
      F15 = F1 * F4, F2 = F10 - F14;
      F9 = F2 * F6, F13 = F11 + F14;
      F10 = F2 * F5, F9 = F9 + F13;
      F15 = F15 + F10;
      F11 = F9 + F9, DM(I3, M6) = R15;
      F10 = F15 + F15;
      F12 = F11 - F14;
.GLOBAL wr_ufsc_loop_967_i102_e71.;
wr_ufsc_loop_967_i102_e71.:
      F0 = F10 - F1;
.GLOBAL b_522_i102.;
b_522_i102.:
      R8 = DM(10, I0);
      DM(0, I0) = R0;
      R2 = DM(-17, I1);
      R3 = DM(-30, I1);
      DM(1, I0) = R12;
      R9 = DM(11, I0);
      R5 = 0x3f7f8e52;
      R6 = 0x3f7fbbc5;
      R11 = DM(-26, I1);
      I2 = -0x6efffe94;
      R1 = 0x3eaaaaab;
      I3 = -0x6efffe94;
      R7 = 0x3f7ff6e6;
      R4 = 0x3f796b5d;
      R10 = 0x20;
      LCNTR = R10, DO wr_ufsc_loop_968_i0_e72. UNTIL LCE;
.GLOBAL wr_ufsc_loop_968_i0.;
wr_ufsc_loop_968_i0.:
      R14 = DM(I3, M6);
      F0 = F1 * F14;
      R14 = R0 AND R2;
      F0 = F9 - F14;
      R12 = PASS R7;
      COMP(F14, F9);
      IF GT R12 = PASS R6;
      F0 = F0 * F12;
      F12 = F8 - F14;
      R15 = PASS R5;
      COMP(F14, F8);
      IF GT R15 = PASS R4;
      F9 = F14 + F0, R13 = DM(9, I1);
      F15 = F15 * F12;
      F0 = F9 + F13;
      F8 = F14 + F15;
      R14 = R11 - R0;
      F13 = F0 * F14;
      F13 = F3 - F13;
      F12 = F14 * F13;
      F14 = F0 * F12;
      F13 = F3 - F14;
      F13 = F12 * F13, R14 = DM(5, I1);
      F12 = F0 * F13;
      F12 = F3 - F12;
      F0 = F13 * F12;
      F12 = F8 * F0;
      F15 = F12 * F12;
      F15 = MIN(F15, F14);
.GLOBAL wr_ufsc_loop_968_i0_e72.;
wr_ufsc_loop_968_i0_e72.:
      DM(I2, M6) = R15;
.GLOBAL b_525_i0.;
b_525_i0.:
      DM(11, I0) = R9;
      R5 = DM(12, I0);
      R13 = 0x0;
      COMP(F5, F13), DM(10, I0) = R8;
      IF NE JUMP (PC, 0x3fb);             // -> wr_ufsc_else_899.
.GLOBAL b_503.;
b_503.:
      I3 = -0x6efffe94;
      R12 = DM(6, I0);
      I2 = -0x6efffc94;
      R5 = DM(8, I0);
      R0 = DM(5, I0);
      R8 = DM(I2, M6);
      R6 = DM(9, I0);
      R4 = DM(7, I0);
      R7 = DM(3, I1);
      R3 = DM(-31, I1);
      LCNTR = R7, DO wr_ufsc_loop_967_i103_e73. UNTIL LCE;
.GLOBAL wr_ufsc_loop_967_i103.;
wr_ufsc_loop_967_i103.:
      F10 = F0 * F5, F1 = F8 - F12, R9 = DM(I2, M6);
      F10 = F0 * F4, F15 = F10 + F12;
      F13 = F1 * F5;
      F10 = F1 * F6, F14 = F10 + F13;
      F10 = F15 + F10, DM(I3, M6) = R14;
      F14 = F14 + F14, R8 = DM(I2, M6);
      F10 = F10 + F10;
      F1 = F14 - F0;
      F10 = F1 * F5, F15 = F10 - F12;
      F14 = F1 * F4, F0 = F9 - F15;
      F9 = F0 * F5, F10 = F10 + F15;
      F13 = F0 * F6, F9 = F9 + F14;
      F11 = F10 + F13, DM(I3, M6) = R9;
      F9 = F9 + F9;
      F10 = F11 + F11;
      F0 = F9 - F1;
.GLOBAL wr_ufsc_loop_967_i103_e73.;
wr_ufsc_loop_967_i103_e73.:
      F12 = F10 - F15;
.GLOBAL b_522_i103.;
b_522_i103.:
      DM(5, I0) = R0;
      DM(6, I0) = R12;
      I3 = -0x6efffe14;
      I2 = -0x6efffe14;
      R6 = 0x0;
      R10 = PASS R7;
      LCNTR = R10, DO wr_ufsc_loop_901_e74. UNTIL LCE;
.GLOBAL wr_ufsc_loop_901.;
wr_ufsc_loop_901.:
      R7 = DM(I3, M6);
      F7 = F7 + F6;
      DM(I2, M6) = R7;
      R0 = DM(I3, M6);
      F5 = F0 + F6;
.GLOBAL wr_ufsc_loop_901_e74.;
wr_ufsc_loop_901_e74.:
      DM(I2, M6) = R5;
.GLOBAL wr_ufsc_loop_901_z.;
wr_ufsc_loop_901_z.:
      R10 = PASS R6;
.GLOBAL wr_ufsc_fi_902.;
wr_ufsc_fi_902.:
      R13 = DM(-4, I1);
      R1 = 0x38;
      R9 = R13 + R1, R0 = DM(0, I1);
      R12 = R0 - 1;
      DM(0, I1) = R12;
      DM(-4, I1) = R9;
      IF NE JUMP (PC, -0x155);             // -> wr_ufsc_loop_896.
.GLOBAL b_505.;
b_505.:
      R7 = DM(1, I4);
      R4 = DM(0, I4);
      I2 = -0x6efffd94;
      R15 = DM(23, I1);
      I3 = R15;
      R9 = 0x20;
      DM(4, I1) = R9;
      LCNTR = R9, DO wr_ufsc_loop_904_e75. UNTIL LCE;
.GLOBAL wr_ufsc_loop_904.;
wr_ufsc_loop_904.:
      R15 = DM(64, I2);
      F15 = F15 * F15, R12 = DM(-32, I2);
      F12 = F12 * F12, R13 = DM(I2, M6);
      F4 = F4 + F15;
.GLOBAL wr_ufsc_loop_904_e75.;
wr_ufsc_loop_904_e75.:
      F7 = F7 + F12;
.GLOBAL wr_ufsc_loop_904_z.;
wr_ufsc_loop_904_z.:
      DM(0, I4) = R4;
      R9 = 0x0;
      DM(1, I4) = R7;
      R13 = DM(-32, I1);
      DM(-9, I1) = R13;
      R1 = 0x1e3ce508;
      R0 = PASS R7;
      COMP(F0, F1);
      IF LE JUMP (PC, 0x1f);             // -> wr_ufsc_else_905.
.GLOBAL b_507.;
b_507.:
      I12 = 0x8321f9;                        // return address - 1: wr_ufsc_ret_906. - 1
      JUMP (PC, 0x61d);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_906.;
wr_ufsc_ret_906.:
      F0 = F0 * F4;
      R1 = PASS R9;
      COMP(F0, F1);
      IF LE JUMP (PC, 0x399);             // -> wr_ufsc_else_907.
.GLOBAL b_508.;
b_508.:
      R14 = 0xda24260;
      F12 = MAX(F0, F14);
      R2 = PASS R0;
      R0 = PASS R12;
      I12 = 0x83220c;                        // return address - 1: wr_ufsc_ret_908. - 1
      JUMP (PC, 0x654);                   // -> wr_ufsc_sub_rsqrt.
.GLOBAL wr_ufsc_ret_908.;
wr_ufsc_ret_908.:
      F0 = F0 * F2;
.GLOBAL wr_ufsc_fi_909.;
wr_ufsc_fi_909.:
      DM(-9, I1) = R0;
.GLOBAL wr_ufsc_else_905.;
wr_ufsc_else_905.:
      R9 = DM(-9, I1);
      R7 = DM(3, I4);
      R14 = 0x41800000;
      F15 = MIN(F9, F14);
      R7 = PASS R7, DM(-9, I1) = R15;
      IF EQ JUMP (PC, 0x37e);             // -> wr_ufsc_else_910.
.GLOBAL b_509.;
b_509.:
      R2 = DM(2, I4);
      DM(-29, I1) = R2;
.GLOBAL wr_ufsc_fi_911.;
wr_ufsc_fi_911.:
      DM(3, I4) = R3;
      R12 = DM(5, I4);
      R12 = PASS R12, R12 = DM(-9, I1);
      DM(2, I4) = R12;
      IF EQ JUMP (PC, 0x375);             // -> wr_ufsc_else_912.
.GLOBAL b_510.;
b_510.:
      R13 = DM(4, I4);
      DM(-2, I1) = R13;
.GLOBAL wr_ufsc_fi_913.;
wr_ufsc_fi_913.:
      R4 = DM(-5, I1);
      DM(5, I4) = R3;
      I0 = -0x6efffd94;
      DM(4, I4) = R4;
      R7 = DM(-2, I1);
      R13 = DM(-29, I1);
      R14 = DM(-32, I1);
      R9 = 0x20;
      R15 = DM(-5, I1);
.GLOBAL wr_ufsc_loop_914.;
wr_ufsc_loop_914.:
      R0 = DM(-9, I1);
      R4 = DM(96, I0);
      F0 = F0 - F13;
      F4 = F4 * F0;
      F10 = F13 + F4;
      R1 = PASS R15;
      COMP(F7, F1);
      IF NE JUMP (PC, 0x357);             // -> wr_ufsc_else_915.
.GLOBAL b_511.;
b_511.:
      R4 = PASS R1;
.GLOBAL wr_ufsc_fi_916.;
wr_ufsc_fi_916.:
      R1 = DM(64, I0);
      F12 = F14 - F4, R2 = DM(-32, I0);
      F12 = F12 * F1;
      F1 = F2 * F10, R10 = DM(0, I0);
      F10 = F1 * F4, F12 = F10 + F12;
      R9 = R9 - 1;
      F12 = F12 + F10;
      DM(0, I0) = R12;
      R1 = DM(I0, M6);
      R2 = PASS R4;
      R9 = PASS R9;
      IF NE JUMP (PC, -0x23);             // -> wr_ufsc_loop_914.
.GLOBAL b_512.;
b_512.:
      R14 = DM(9, I4);
      R0 = DM(-17, I1);
      R0 = R14 AND R0, R15 = DM(-15, I1);
      R13 = 0x0;
      R12 = DM(10, I4);
      COMP(F0, F15);
      IF LT R14 = PASS R13;
      R15 = DM(-17, I1);
      DM(9, I4) = R14;
      R0 = R12 AND R15, R15 = DM(-15, I1);
      R14 = DM(14, I4);
      COMP(F0, F15);
      IF LT R12 = PASS R13;
      R15 = DM(-17, I1);
      DM(10, I4) = R12;
      R15 = R14 AND R15, R0 = DM(-15, I1);
      R12 = DM(15, I4);
      COMP(F15, F0);
      IF LT R14 = PASS R13;
      R0 = DM(-17, I1);
      DM(14, I4) = R14;
      R15 = R12 AND R0, R4 = DM(-15, I1);
      COMP(F15, F4);
      IF LT R12 = PASS R13;
      R15 = DM(23, I1);
      DM(15, I4) = R12;
      R14 = 0xddc;
      R7 = R14 + R15, R1 = DM(-17, I1);
      R9 = 0x6;
      R10 = 0x0;
      LCNTR = R9, DO wr_ufsc_loop_921_e76. UNTIL LCE;
.GLOBAL wr_ufsc_loop_921.;
wr_ufsc_loop_921.:
      I0 = R7;
      R15 = DM(0, I0);
      R12 = R15 AND R1, R14 = DM(6, I0);
      COMP(F12, F4);
      IF LT R15 = PASS R10;
      R13 = R14 AND R1, R12 = DM(1, I0);
      COMP(F13, F4), DM(0, I0) = R15;
      IF LT R14 = PASS R10;
      R15 = R12 AND R1, R13 = DM(10, I0);
      COMP(F15, F4), DM(6, I0) = R14;
      IF LT R12 = PASS R10;
      R0 = R13 AND R1, R15 = DM(5, I0);
      COMP(F0, F4), DM(1, I0) = R12;
      IF LT R13 = PASS R10;
      R12 = R15 AND R1, R14 = DM(11, I0);
      COMP(F12, F4), DM(10, I0) = R13;
      IF LT R15 = PASS R10;
      R12 = R14 AND R1, DM(5, I0) = R15;
      COMP(F12, F4);
      IF LT R14 = PASS R10;
      R12 = 0x38;
.GLOBAL wr_ufsc_loop_921_e76.;
wr_ufsc_loop_921_e76.:
      R7 = R12 + R7, DM(11, I0) = R14;
.GLOBAL wr_ufsc_loop_921_z.;
wr_ufsc_loop_921_z.:
      R1 = DM(395, I1);
      DM(-4, I1) = R7;
      I12 = R1;
      DM(0, I1) = R10;
      R9 = PASS R10;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_else_867.;
wr_ufsc_else_867.:
      R0 = DM(-5, I1);
      R13 = 0x3fe66666;
      DM(7, I4) = R0;
      F13 = F1 * F13, R12 = DM(23, I1);
      DM(6, I4) = R1;
      R14 = 0xdb4;
      R14 = R14 + R12, R12 = DM(-31, I1);
      DM(254, I1) = R14;
      DM(253, I1) = R13;
      R1 = 0x3fb504f4;
      DM(258, I1) = R1;
      DM(8, I4) = R12;
      I12 = 0x832322;                        // return address - 1: wr_ufsc_rret_877. - 1
      JUMP (PC, 0x3cd);                   // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_877.;
wr_ufsc_rret_877.:
      R0 = DM(50, I1);
      R1 = 0x3fe66666;
      F0 = F0 * F1, R12 = DM(23, I1);
      R14 = 0xdc8;
      DM(253, I1) = R0;
      R0 = 0x3fb504f4;
      R12 = R12 + R14;
      DM(258, I1) = R0;
      DM(254, I1) = R12;
      I12 = 0x83233f;                        // return address - 1: wr_ufsc_rret_878. - 1
      JUMP (PC, 0x3b0);                   // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_878.;
wr_ufsc_rret_878.:
      R0 = 0x6;
      R13 = 0x413ff8a7;
      R1 = 0x400ccccd;
      R15 = DM(50, I1);
      F0 = F15 * F1, DM(0, I1) = R0;
      R12 = 0x40a00000;
      R15 = DM(-0x6fff0780);
      F15 = F13 - F15, DM(-9, I1) = R0;
      R14 = 0xddc;
      F12 = MIN(F12, F15), R0 = DM(23, I1);
      R13 = R14 + R0, DM(-2, I1) = R12;
      DM(-4, I1) = R13;
      R15 = 0x0;
      DM(-8, I1) = R15;
.GLOBAL wr_ufsc_loop_879.;
wr_ufsc_loop_879.:
      R1 = DM(-8, I1);
      R12 = LSHIFT R1 BY 2;
      R1 = -0x6dfffc6c;
      R1 = R12 + R1, R12 = DM(-2, I1);
      I2 = R1;
      R1 = DM(0, I2);
      DM(-29, I1) = R1;
      R1 = DM(-29, I1);
      F1 = F12 * F1, R12 = DM(-23, I1);
      F1 = MAX(F1, F12), R12 = DM(-24, I1);
      F15 = MIN(F1, F12), R12 = DM(-4, I1);
      R13 = TRUNC F15;
      I0 = R12;
      R12 = 0x0;
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP (PC, 0x9);             // -> wr_ufsc_else_974_i100.
.GLOBAL b_529_i100.;
b_529_i100.:
      R12 = DM(-32, I1);
      F14 = F14 - F12, R0 = DM(-31, I1);
      R13 = R13 - R0;
.GLOBAL wr_ufsc_else_974_i100.;
wr_ufsc_else_974_i100.:
      F0 = F15 - F14, R12 = DM(-22, I1);
      F12 = F12 * F0, R15 = DM(-21, I1);
      F15 = F12 + F15, R14 = DM(-20, I1);
      F1 = F15 * F0, R15 = DM(-19, I1);
      F14 = F1 + F14, R12 = DM(-18, I1);
      F1 = F14 * F0, R14 = DM(-32, I1);
      F1 = F1 + F15;
      F1 = F1 * F0, R15 = DM(-31, I1);
      F12 = F12 + F1;
      F0 = F12 * F0, R1 = DM(-9, I1);
      F0 = F0 + F14, R12 = DM(-32, I1);
      F15 = FLOAT R15 BY R13, DM(12, I0) = R12;
      F15 = F15 * F0;
      F15 = F15 * F1;
      DM(-29, I1) = R15;
      R14 = DM(-29, I1);
      R12 = 0x46960000;
      COMP(F14, F12);
      IF LE JUMP (PC, 0xc);             // -> wr_ufsc_else_881.
.GLOBAL b_499.;
b_499.:
      R1 = 0x0;
      DM(12, I0) = R1;
      R12 = 0x447a0000;
      DM(-29, I1) = R12;
.GLOBAL wr_ufsc_else_881.;
wr_ufsc_else_881.:
      R0 = DM(-29, I1);
      R14 = 0x3eaaaaab;
      DM(253, I1) = R0;
      DM(258, I1) = R14;
      R0 = DM(-4, I1);
      DM(254, I1) = R0;
      I12 = 0x8323dd;                        // return address - 1: wr_ufsc_rret_882. - 1
      JUMP (PC, 0x312);                   // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_882.;
wr_ufsc_rret_882.:
      R1 = 0x3d23d70a;
      R0 = DM(-5, I1);
      F0 = F1 * F0, R1 = DM(-29, I1);
      R13 = 0x3f851eb8;
      F13 = F13 + F0, R14 = DM(-4, I1);
      F13 = F1 * F13, R0 = DM(8, I1);
      DM(253, I1) = R13;
      R15 = 0x3d924924;
      DM(258, I1) = R15;
      R14 = R14 + R0;
      DM(254, I1) = R14;
      I12 = 0x832401;                        // return address - 1: wr_ufsc_rret_883. - 1
      JUMP (PC, 0x2ee);                   // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_883.;
wr_ufsc_rret_883.:
      R14 = DM(-8, I1);
      R12 = DM(-31, I1);
      R15 = R12 + R14, R14 = DM(-4, I1);
      R0 = 0x38;
      R1 = R14 + R0, DM(-8, I1) = R15;
      R13 = DM(0, I1);
      DM(-4, I1) = R1;
      R1 = R13 - 1;
      DM(0, I1) = R1;
      IF NE JUMP (PC, -0xb1);             // -> wr_ufsc_loop_879.
      JUMP (PC, -0x423);                   // -> wr_ufsc_fi_884.
.GLOBAL wr_ufsc_else_866.;
wr_ufsc_else_866.:
      R0 = DM(50, I1);
      R15 = 0x3fe66666;
      R13 = 0xdb4;
      R14 = DM(50, I1);
      F0 = F0 * F15, R15 = DM(-31, I1);
      DM(6, I4) = R14;
      DM(8, I4) = R15;
      DM(253, I1) = R0;
      R14 = 0x3fb504f4;
      R15 = DM(23, I1);
      DM(258, I1) = R14;
      R0 = R13 + R15, R12 = DM(-5, I1);
      DM(254, I1) = R0;
      DM(7, I4) = R12;
      I12 = 0x832443;                        // return address - 1: wr_ufsc_rret_885. - 1
      JUMP (PC, 0x2ac);                   // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_885.;
wr_ufsc_rret_885.:
      R1 = DM(50, I1);
      R0 = 0x3fe66666;
      F1 = F1 * F0, R14 = DM(23, I1);
      DM(253, I1) = R1;
      R0 = 0x3fb504f4;
      DM(258, I1) = R0;
      R13 = 0xdc8;
      R14 = R14 + R13;
      DM(254, I1) = R14;
      I12 = 0x832460;                        // return address - 1: wr_ufsc_rret_886. - 1
      JUMP (PC, 0x28f);                   // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_886.;
wr_ufsc_rret_886.:
      R14 = DM(-0x6fff0780);
      R1 = DM(50, I1);
      R13 = 0x413ff8a7;
      F13 = F13 - F14, R12 = DM(23, I1);
      R15 = 0x400ccccd;
      R0 = 0xddc;
      F1 = F1 * F15;
      R0 = R12 + R0, DM(-9, I1) = R1;
      R14 = 0x40a00000;
      F0 = MIN(F14, F13), DM(-4, I1) = R0;
      R13 = 0x0;
      DM(-2, I1) = R0;
      DM(-8, I1) = R13;
      R12 = 0x6;
      DM(0, I1) = R12;
.GLOBAL wr_ufsc_loop_887.;
wr_ufsc_loop_887.:
      R1 = DM(-8, I1);
      R12 = LSHIFT R1 BY 2;
      R1 = -0x6dfffc6c;
      R12 = R12 + R1, R1 = DM(-2, I1);
      I2 = R12;
      R12 = DM(0, I2);
      DM(-29, I1) = R12;
      R12 = DM(-29, I1);
      F1 = F1 * F12, R12 = DM(-23, I1);
      F1 = MAX(F1, F12), R12 = DM(-24, I1);
      F15 = MIN(F1, F12), R12 = DM(-4, I1);
      R13 = TRUNC F15;
      R14 = 0x0;
      F14 = FLOAT R13 BY R14;
      I0 = R12;
      COMP(F15, F14);
      IF GE JUMP (PC, 0x9);             // -> wr_ufsc_else_974_i101.
.GLOBAL b_529_i101.;
b_529_i101.:
      R12 = DM(-32, I1);
      F14 = F14 - F12, R1 = DM(-31, I1);
      R13 = R13 - R1;
.GLOBAL wr_ufsc_else_974_i101.;
wr_ufsc_else_974_i101.:
      F0 = F15 - F14, R15 = DM(-22, I1);
      F15 = F15 * F0, R1 = DM(-21, I1);
      F15 = F15 + F1, R14 = DM(-20, I1);
      F15 = F15 * F0, R12 = DM(-19, I1);
      F14 = F14 + F15;
      F14 = F14 * F0, R15 = DM(-18, I1);
      F14 = F14 + F12;
      F14 = F14 * F0, R12 = DM(-32, I1);
      F15 = F15 + F14;
      F15 = F15 * F0, R14 = DM(-31, I1);
      F15 = F15 + F12, R1 = DM(-9, I1);
      F0 = FLOAT R14 BY R13, R12 = DM(-32, I1);
      F15 = F15 * F0, DM(12, I0) = R12;
      F1 = F1 * F15;
      DM(-29, I1) = R1;
      R14 = DM(-29, I1);
      R0 = 0x46960000;
      COMP(F14, F0);
      IF LE JUMP (PC, 0xc);             // -> wr_ufsc_else_889.
.GLOBAL b_500.;
b_500.:
      R1 = 0x0;
      DM(12, I0) = R1;
      R0 = 0x447a0000;
      DM(-29, I1) = R0;
.GLOBAL wr_ufsc_else_889.;
wr_ufsc_else_889.:
      R13 = DM(-29, I1);
      R12 = DM(-4, I1);
      R0 = 0x3eaaaaab;
      DM(258, I1) = R0;
      DM(253, I1) = R13;
      DM(254, I1) = R12;
      I12 = 0x8324fe;                        // return address - 1: wr_ufsc_rret_890. - 1
      JUMP (PC, 0x1f1);                   // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_890.;
wr_ufsc_rret_890.:
      R1 = DM(-5, I1);
      R15 = 0x3d23d70a;
      F13 = F15 * F1, R1 = DM(-29, I1);
      R0 = 0x3f851eb8;
      F0 = F0 + F13, R15 = DM(-4, I1);
      F0 = F1 * F0, R14 = DM(8, I1);
      R14 = R14 + R15;
      DM(253, I1) = R0;
      R15 = 0x3d924924;
      DM(254, I1) = R14;
      DM(258, I1) = R15;
      I12 = 0x832522;                        // return address - 1: wr_ufsc_rret_891. - 1
      JUMP (PC, 0x1cd);                   // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_891.;
wr_ufsc_rret_891.:
      R12 = DM(-8, I1);
      R13 = DM(-31, I1);
      R15 = R13 + R12, R14 = DM(-4, I1);
      DM(-8, I1) = R15;
      R1 = 0x38;
      R14 = R14 + R1, R12 = DM(0, I1);
      DM(-4, I1) = R14;
      R13 = R12 - 1;
      DM(0, I1) = R13;
      IF NE JUMP (PC, -0xb1);             // -> wr_ufsc_loop_887.
      JUMP (PC, -0x544);                   // -> wr_ufsc_fi_884.
.GLOBAL wr_ufsc_else_899.;
wr_ufsc_else_899.:
      I2 = -0x6efffe14;
      I3 = -0x6efffc94;
      I5 = -0x6efffe94;
      R0 = DM(5, I0);
      R12 = DM(6, I0);
      R4 = DM(7, I0);
      R5 = DM(8, I0);
      R6 = DM(9, I0);
      R7 = DM(3, I1);
      R3 = DM(-31, I1);
      R2 = 0x3d924924;
      R8 = DM(I3, M6);
.GLOBAL wr_ufsc_loop_971_i0.;
wr_ufsc_loop_971_i0.:
      F9 = F0 * F5, F1 = F8 - F12, R10 = DM(I3, M6);
      F13 = F1 * F6, F9 = F9 + F12;
      F14 = F1 * F5, F13 = F9 + F13;
      F9 = F0 * F4;
      F13 = F13 + F13, R15 = DM(0, I2);
      F9 = F9 + F14;
      R1 = DM(I5, M6);
      F14 = F2 * F9;
      F9 = F9 + F9;
      F13 = F13 - F12;
      F0 = F9 - F0;
      F9 = F14 * F1;
      F10 = F0 * F5, F1 = F10 - F13;
      F14 = F0 * F4, F9 = F9 + F15;
      F9 = F1 * F5, F10 = F10 + F13, DM(I2, M6) = R9;
      F1 = F1 * F6, F15 = F9 + F14, R8 = DM(I3, M6);
      R9 = DM(I5, M6);
      F11 = F10 + F1, R14 = DM(0, I2);
      F1 = F2 * F15;
      F9 = F9 * F1;
      F15 = F15 + F15;
      F1 = F11 + F11;
      F9 = F9 + F14;
      F12 = F1 - F13, DM(I2, M6) = R9;
      F0 = F15 - F0;
      R7 = R7 - 1;
      IF NE JUMP (PC, -0x35);             // -> wr_ufsc_loop_971_i0.
.GLOBAL b_526_i0.;
b_526_i0.:
      DM(6, I0) = R12;
      DM(5, I0) = R0;
      JUMP (PC, -0x3e1);                   // -> wr_ufsc_fi_902.
.GLOBAL wr_ufsc_else_907.;
wr_ufsc_else_907.:
      R0 = PASS R1;
      JUMP (PC, -0x389);                   // -> wr_ufsc_fi_909.
.GLOBAL wr_ufsc_else_910.;
wr_ufsc_else_910.:
      R4 = DM(-9, I1);
      DM(-29, I1) = R4;
      JUMP (PC, -0x37b);                   // -> wr_ufsc_fi_911.
.GLOBAL wr_ufsc_else_912.;
wr_ufsc_else_912.:
      R4 = DM(-5, I1);
      DM(-2, I1) = R4;
      JUMP (PC, -0x372);                   // -> wr_ufsc_fi_913.
.GLOBAL wr_ufsc_else_915.;
wr_ufsc_else_915.:
      F1 = F15 - F7;
      R12 = DM(96, I0);
      F1 = F1 * F12;
      F4 = F7 + F1;
      JUMP (PC, -0x35b);                   // -> wr_ufsc_fi_916.
.GLOBAL wr_ufsc_rt_fold.;
wr_ufsc_rt_fold.:
      R1 = 0x41000000;
      R10 = DM(253, I1);
      F15 = F1 * F10, R10 = DM(-32, I1);
      R1 = 0x40800000;
      R0 = 0x3e22f983;
      F10 = F10 + F15;
      R15 = DM(253, I1);
      F10 = F10 * F1, DM(-25, I1) = R10;
      R14 = 0x3e99999a;
      F0 = F10 * F0, R10 = DM(-32, I1);
      R1 = 0x3e800000;
      F15 = F15 * F14, DM(-27, I1) = R0;
      I2 = -0x6efffd94;
      R7 = 0x20;
      F10 = F10 - F15, DM(4, I1) = R7;
      R4 = 0x0;
      F10 = F1 * F10, R9 = DM(-32, I1);
      DM(-28, I1) = R10;
.GLOBAL wr_ufsc_loop_928.;
wr_ufsc_loop_928.:
      R0 = DM(32, I2);
      R15 = DM(-27, I1);
      F0 = F0 * F15, R1 = DM(-12, I1);
      R15 = TRUNC F0, R12 = DM(-11, I1);
      F13 = FLOAT R15 BY R4, R14 = DM(-14, I1);
      F10 = F13 - F9;
      R15 = PASS R13;
      COMP(F0, F13);
      IF LT R15 = PASS R10;
      F0 = F0 - F15;
      F1 = F1 * F0;
      F1 = MAX(F1, F4), R15 = DM(-10, I1);
      F0 = MIN(F1, F12);
      R7 = R7 - 1;
      R12 = TRUNC F0, R1 = DM(-28, I1);
      R12 = MAX(R12, R4);
      R14 = MIN(R12, R14);
      R13 = LSHIFT R14 BY 2;
      R13 = R13 + R15;
      I5 = R13;
      F14 = FLOAT R14 BY R4;
      F0 = F0 - F14;
      R12 = DM(0, I5);
      R15 = DM(1, I5);
      F15 = F15 - F12;
      F15 = F15 * F0;
      F12 = F12 + F15;
      F1 = F1 * F12;
      R7 = PASS R7, DM(0, I2) = R1;
      R1 = DM(I2, M6);
      IF NE JUMP (PC, -0x38);             // -> wr_ufsc_loop_928.
.GLOBAL wr_ufsc_loop_928_z.;
wr_ufsc_loop_928_z.:
      R7 = PASS R4;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_char.;
wr_ufsc_rt_char.:
      R15 = DM(253, I1);
      R12 = I12;
      F15 = F15 * F15, R14 = DM(-32, I1);
      DM(386, I1) = R12;
      R13 = 0x41a00000;
      F13 = F13 * F15;
      F14 = F14 + F13;
      DM(-25, I1) = R14;
      R15 = 0x3dcccccd;
      R1 = DM(253, I1);
      F15 = F15 * F1, R0 = DM(-25, I1);
      DM(-27, I1) = R15;
      I12 = 0x832644;                        // return address - 1: wr_ufsc_ret_931. - 1
      JUMP (PC, 0x18b);                   // -> wr_ufsc_sub_tanh.
.GLOBAL wr_ufsc_ret_931.;
wr_ufsc_ret_931.:
      I12 = 0x83264a;                        // return address - 1: wr_ufsc_ret_932. - 1
      JUMP (PC, 0x1cc);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_932.;
wr_ufsc_ret_932.:
      DM(-28, I1) = R0;
      R0 = DM(-27, I1);
      I12 = 0x832654;                        // return address - 1: wr_ufsc_ret_933. - 1
      JUMP (PC, 0x17b);                   // -> wr_ufsc_sub_tanh.
.GLOBAL wr_ufsc_ret_933.;
wr_ufsc_ret_933.:
      DM(-16, I1) = R0;
      I2 = -0x6efffd94;
      R7 = 0x20;
      R4 = DM(-32, I1);
      DM(4, I1) = R7;
      R10 = 0x3cbef4a9;
      LCNTR = R7, DO wr_ufsc_loop_934_e77. UNTIL LCE;
.GLOBAL wr_ufsc_loop_934.;
wr_ufsc_loop_934.:
      R1 = DM(32, I2);
      R12 = DM(-25, I1);
      F12 = F1 * F12, R1 = DM(-27, I1);
      F12 = F12 + F1;
      R14 = -0x3f60f5c3;
      F15 = MAX(F12, F14);
      R13 = 0x409f0a3d;
      F0 = MIN(F15, F13);
      F1 = F0 * F0;
      R13 = 0x395943e2;
      F13 = F13 * F1;
      F13 = F13 + F10;
      R15 = 0x36f84d94;
      F13 = F13 * F1;
      F15 = F15 * F1;
      R14 = 0x3eec4ec5;
      R12 = 0x3b375147;
      F13 = F13 + F14;
      F12 = F12 + F15;
      F13 = F13 * F1;
      F12 = F12 * F1;
      F13 = F13 + F4;
      R15 = 0x3e034835;
      F15 = F12 + F15, R12 = DM(-26, I1);
      R12 = R12 - R13;
      F1 = F1 * F15;
      F15 = F13 * F12;
      F1 = F1 + F4;
      F9 = F0 * F1, R0 = DM(-30, I1);
      F15 = F0 - F15, R1 = DM(-28, I1);
      F15 = F12 * F15, R12 = DM(-16, I1);
      F14 = F13 * F15;
      F14 = F0 - F14;
      F14 = F14 * F15;
      F13 = F13 * F14;
      F0 = F0 - F13;
      F0 = F0 * F14;
      F0 = F0 * F9;
      F0 = F0 * F1;
      F0 = F0 - F12;
      DM(0, I2) = R0;
.GLOBAL wr_ufsc_loop_934_e77.;
wr_ufsc_loop_934_e77.:
      R14 = DM(I2, M6);
.GLOBAL wr_ufsc_loop_934_z.;
wr_ufsc_loop_934_z.:
      R15 = DM(386, I1);
      R7 = 0x0;
      I12 = R15;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_svf_set.;
wr_ufsc_rt_svf_set.:
      R12 = DM(253, I1);
      R14 = I12;
      R13 = DM(11, I1);
      F12 = MIN(F12, F13), DM(-1, I1) = R14;
      R1 = 0x3889421e;
      F0 = F12 * F1;
      DM(-25, I1) = R0;
      I12 = 0x832703;                        // return address - 1: wr_ufsc_ret_962. - 1
      JUMP (PC, 0x146);                   // -> wr_ufsc_sub_sinp.
.GLOBAL wr_ufsc_ret_962.;
wr_ufsc_ret_962.:
      R15 = DM(-25, I1);
      R2 = PASS R0;
      R0 = PASS R15;
      I12 = 0x83270d;                        // return address - 1: wr_ufsc_ret_963. - 1
      JUMP (PC, 0x121);                   // -> wr_ufsc_sub_cosp.
.GLOBAL wr_ufsc_ret_963.;
wr_ufsc_ret_963.:
      R1 = PASS R0;
      I12 = 0x832714;                        // return address - 1: wr_ufsc_ret_964. - 1
      JUMP (PC, 0x102);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_964.;
wr_ufsc_ret_964.:
      F15 = F2 * F0, R1 = DM(-32, I1);
      R12 = DM(258, I1);
      F12 = F15 + F12, DM(-27, I1) = R15;
      R14 = DM(-27, I1);
      F14 = F14 * F12;
      F0 = F1 + F14;
      I12 = 0x832728;                        // return address - 1: wr_ufsc_ret_965. - 1
      JUMP (PC, 0xee);                   // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_965.;
wr_ufsc_ret_965.:
      R15 = DM(254, I1);
      I2 = R15;
      R1 = DM(-27, I1);
      DM(-28, I1) = R0;
      R2 = DM(-28, I1);
      F3 = F1 * F2, R0 = DM(-1, I1);
      I12 = R0;
      F4 = F1 * F3, DM(3, I2) = R3;
      DM(4, I2) = R4;
      DM(2, I2) = R2;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_wfil2.;
wr_ufsc_rt_wfil2.:
      R7 = DM(3, I1);
      R8 = DM(I0, M6);
      R12 = PASS R3;
      LCNTR = R7, DO wr_ufsc_loop_966_e78. UNTIL LCE;
.GLOBAL wr_ufsc_loop_966.;
wr_ufsc_loop_966.:
      F9 = F0 * F5, F3 = F8 - F12, R11 = DM(I0, M6);
      F14 = F0 * F4, F9 = F9 + F12;
      F13 = F3 * F6;
      F10 = F3 * F5, F9 = F9 + F13;
      F14 = F14 + F10;
      F9 = F9 + F9, DM(I2, M6) = R9;
      F14 = F14 + F14, R8 = DM(I0, M6);
      F3 = F14 - F0;
      F9 = F3 * F5, F14 = F9 - F12;
      F15 = F3 * F4, F1 = F11 - F14;
      F9 = F1 * F6, F13 = F9 + F14;
      F10 = F1 * F5, F9 = F9 + F13;
      F15 = F15 + F10;
      F9 = F9 + F9, DM(I2, M6) = R9;
      F11 = F15 + F15;
      F12 = F9 - F14;
.GLOBAL wr_ufsc_loop_966_e78.;
wr_ufsc_loop_966_e78.:
      F0 = F11 - F3;
.GLOBAL b_521.;
b_521.:
      R3 = PASS R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_half.;
wr_ufsc_sub_half.:
      R11 = -0x4;
      R11 = R11 AND R0;
      I2 = R11;
      R12 = 0x2;
      R12 = R0 AND R12, R14 = DM(0, I2);
      R1 = LSHIFT R14 BY -16;
      R12 = PASS R12;
      IF NE R14 = PASS R1;
      R11 = 0xffff;
      R0 = R14 AND R11;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_exp2.;
wr_ufsc_sub_exp2.:
      R12 = DM(-23, I1);
      F1 = MAX(F0, F12), R12 = DM(-24, I1);
      R14 = 0x0;
      F15 = MIN(F1, F12);
      R13 = TRUNC F15;
      F14 = FLOAT R13 BY R14;
      COMP(F15, F14);
      IF GE JUMP (PC, 0x9);             // -> wr_ufsc_else_974.
.GLOBAL b_529.;
b_529.:
      R12 = DM(-32, I1);
      F14 = F14 - F12, R12 = DM(-31, I1);
      R13 = R13 - R12;
.GLOBAL wr_ufsc_else_974.;
wr_ufsc_else_974.:
      F1 = F15 - F14, R15 = DM(-22, I1);
      F15 = F15 * F1, R12 = DM(-21, I1);
      F15 = F15 + F12, R14 = DM(-20, I1);
      F15 = F15 * F1, R12 = DM(-19, I1);
      F14 = F15 + F14, R15 = DM(-18, I1);
      F14 = F14 * F1, R0 = DM(-32, I1);
      F14 = F14 + F12;
      F14 = F14 * F1, R12 = DM(-31, I1);
      F14 = F14 + F15;
      F14 = F14 * F1;
      F1 = FLOAT R12 BY R13;
      F14 = F14 + F0;
      F0 = F14 * F1;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_tanh.;
wr_ufsc_sub_tanh.:
      R14 = -0x3f60f5c3;
      F12 = MAX(F0, F14);
      R15 = 0x409f0a3d;
      F12 = MIN(F12, F15);
      F0 = F12 * F12;
      R13 = 0x36f84d94;
      F13 = F13 * F0;
      R14 = 0x3b375147;
      F14 = F14 + F13;
      F14 = F14 * F0, R15 = DM(-32, I1);
      R13 = 0x3e034835;
      F14 = F14 + F13;
      F14 = F14 * F0;
      F14 = F14 + F15;
      F12 = F12 * F14;
      R15 = 0x395943e2;
      F15 = F15 * F0, DM(-13, I1) = R12;
      R12 = 0x3cbef4a9;
      F15 = F15 + F12, R12 = DM(-32, I1);
      F15 = F15 * F0, R13 = DM(-26, I1);
      R14 = 0x3eec4ec5;
      F15 = F15 + F14;
      F15 = F15 * F0;
      F12 = F15 + F12, R14 = DM(-30, I1);
      R13 = R13 - R12;
      F15 = F12 * F13;
      F15 = F14 - F15;
      F13 = F13 * F15;
      F15 = F12 * F13, R0 = DM(-13, I1);
      F15 = F14 - F15;
      F13 = F13 * F15;
      F12 = F12 * F13;
      F14 = F14 - F12;
      F13 = F13 * F14;
      F0 = F0 * F13;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_recip.;
wr_ufsc_sub_recip.:
      R14 = DM(-26, I1);
      R13 = R14 - R0, R15 = DM(-30, I1);
      F14 = F0 * F13;
      F14 = F15 - F14;
      F14 = F14 * F13;
      F12 = F0 * F14;
      F13 = F15 - F12;
      F12 = F14 * F13;
      F14 = F0 * F12;
      F14 = F15 - F14;
      F0 = F12 * F14;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_cosp.;
wr_ufsc_sub_cosp.:
      F0 = F0 * F0, R12 = DM(16, I1);
      F12 = F12 * F0, R14 = DM(17, I1);
      F14 = F12 + F14, R15 = DM(18, I1);
      F14 = F14 * F0;
      F15 = F14 + F15, R14 = DM(19, I1);
      F15 = F15 * F0;
      F14 = F14 + F15;
      F14 = F14 * F0;
      R15 = -0x41000000;
      F14 = F14 + F15, R15 = DM(-32, I1);
      F14 = F14 * F0;
      F0 = F14 + F15;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_sinp.;
wr_ufsc_sub_sinp.:
      F12 = F0 * F0, R13 = DM(13, I1);
      F13 = F13 * F12, R14 = DM(14, I1);
      F14 = F13 + F14, R13 = DM(15, I1);
      F14 = F14 * F12;
      F14 = F14 + F13, R13 = DM(-32, I1);
      F14 = F14 * F12;
      R15 = -0x41d5555b;
      F15 = F15 + F14;
      F12 = F12 * F15;
      F13 = F13 + F12;
      F0 = F0 * F13;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_rsqrt.;
wr_ufsc_sub_rsqrt.:
      R1 = 0x5f3759df;
      R15 = LSHIFT R0 BY -1;
      R1 = R1 - R15, R12 = DM(7, I1);
      F13 = F1 * F1;
      F0 = F0 * F12;
      F13 = F13 * F0;
      R15 = 0x3fc00000;
      F13 = F15 - F13;
      F1 = F1 * F13;
      F13 = F1 * F1;
      F14 = F13 * F0;
      F13 = F15 - F14;
      F1 = F1 * F13;
      F13 = F1 * F1;
      F13 = F13 * F0;
      F15 = F15 - F13;
      F0 = F1 * F15;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_vu01.;
wr_ufsc_sub_vu01.:
      R15 = DM(8, I3);
      R12 = LSHIFT R15 BY 13;
      R14 = R15 AND R12;
      R15 = R15 OR R12;
      R15 = R15 - R14;
      R13 = LSHIFT R15 BY -17;
      R12 = R15 AND R13;
      R13 = R13 OR R15;
      R13 = R13 - R12;
      R15 = LSHIFT R13 BY 5;
      R14 = R13 OR R15;
      R13 = R13 AND R15;
      R14 = R14 - R13;
      R13 = LSHIFT R14 BY -8;
      R15 = -0x18;
      F0 = FLOAT R13 BY R15, DM(8, I3) = R14;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_frac.;
wr_ufsc_sub_frac.:
      R8 = TRUNC F0, R12 = DM(-32, I1);
      F8 = FLOAT R8 BY R5;
      F10 = F8 - F12;
      R13 = PASS R8;
      COMP(F0, F8);
      IF LT R13 = PASS R10;
      F0 = F0 - F13;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_tab.;
wr_ufsc_sub_tab.:
      F8 = MAX(F0, F5), R15 = DM(-11, I1);
      F8 = MIN(F8, F15), R1 = DM(-14, I1);
      R12 = TRUNC F8, R14 = DM(-10, I1);
      R15 = MAX(R12, R5);
      R12 = MIN(R15, R1);
      R15 = LSHIFT R12 BY 2;
      R14 = R14 + R15;
      I2 = R14;
      F15 = FLOAT R12 BY R5, R14 = DM(0, I2);
      F1 = F8 - F15, R8 = DM(1, I2);
      F15 = F8 - F14;
      F8 = F1 * F15;
      F0 = F14 + F8;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_fdl.;
wr_ufsc_sub_fdl.:
      R8 = EMUCLK;
      R9 = DM(0x2de13c);
      R8 = R8 - R9;
      R11 = DM(0x2de000);
      R10 = MAX(R11, R11);
      COMP(R8, R10);
      IF LE JUMP (PC, 0xf);             // -> wr_ufsc_else_976.
.GLOBAL b_531.;
b_531.:
      R15 = DM(0x26fe90);
      R1 = DM(-31, I1);
      R15 = R15 + R1;
      DM(0x26fe90) = R15;
      DM(972, I3) = R1;
.GLOBAL wr_ufsc_else_976.;
wr_ufsc_else_976.:
      JUMP (M14, I12);
