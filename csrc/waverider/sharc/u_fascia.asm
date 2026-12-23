// u_fascia.asm -- RIFT's FASCIA (machine type 36) as a genie unit. RIFT by De-Pattern (DN2-Rift),
// AGPL-3.0 (src/dnfw/rift/NOTICE.md). GENERATED from dnfw.rift.genie (unit); do not edit.

.SECTION/PM seg_pmco;

.GLOBAL wr_rift_u_fascia.;
wr_rift_u_fascia.:
      R0 = -0x6effff00;
      I5 = R0;                          // the hot scratch's base + WIN words (area 1)
      R0 = DM(0x26fc0c);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x24);                   // -> wr_ufsc_else_1.
      R9 = DM(0x26fc04);
      R12 = 0xf80;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's FASCIA voice (area 0)
      DM(-56, I5) = R12;
      R0 = R0 - R0;                     // 0
      DM(30, I2) = R0;
      DM(991, I2) = R0;
      DM(0, I2) = R0;
      DM(1, I2) = R0;
      DM(2, I2) = R0;
      DM(856, I2) = R0;
      DM(1, I2) = R0;
.GLOBAL wr_ufsc_else_1.;
wr_ufsc_else_1.:
      R0 = 0x3f800000;
      DM(6, I5) = R0;
      R0 = -0x6efffd94;
      DM(7, I5) = R0;
      R0 = 0x3f000000;
      DM(8, I5) = R0;
      R0 = 0x7fffffff;
      DM(9, I5) = R0;
      R0 = 0x3c010204;
      DM(10, I5) = R0;
      R0 = -0x6efffb94;
      DM(11, I5) = R0;
      R0 = 0x43800000;
      DM(12, I5) = R0;
      R0 = 0x40000000;
      DM(13, I5) = R0;
      R0 = 0x37aec33e;
      DM(14, I5) = R0;
      R0 = -0x4803deeb;
      DM(15, I5) = R0;
      R0 = 0x3e800000;
      DM(16, I5) = R0;
      R0 = 0x40800000;
      DM(17, I5) = R0;
      R9 = DM(0x26fc04);
      R12 = 0xf80;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's FASCIA voice (area 0)
      DM(-56, I5) = R12;
      R0 = DM(0x25c4ac);
      R0 = LSHIFT R0 BY -16;
      R1 = 0x1;
      R9 = DM(0x26fc04);
      R1 = LSHIFT R1 BY R9;
      R0 = R0 AND R1;
      DM(-0x6fff0744) = R0;
      R9 = DM(0x26fc04);
      R10 = R9 + R9;
      R12 = 0x25c4c0;
      R0 = R12 + R10;
      I12 = 0x829099;                        // return address - 1: wr_ufsc_ret_2. - 1
      JUMP (PC, 0x4ddb);                         // -> wr_ufsc_sub_half.
.GLOBAL wr_ufsc_ret_2.;
wr_ufsc_ret_2.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      R5 = DM(10, I5);                  // 0.007874015718698502
      F4 = F4 * F5;
      DM(-17, I5) = R4;
      R9 = DM(0x26fc04);
      R10 = R9 + R9;
      R12 = 0x25c48e;
      R0 = R12 + R10;
      I12 = 0x8290b9;                        // return address - 1: wr_ufsc_ret_3. - 1
      JUMP (PC, 0x4dbb);                         // -> wr_ufsc_sub_half.
.GLOBAL wr_ufsc_ret_3.;
wr_ufsc_ret_3.:
      R8 = PASS R0;
      R12 = -0x8;
      F8 = FLOAT R8 BY R12;
      DM(-10, I5) = R8;
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fcd0;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xa);                   // -> wr_ufsc_else_4.
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      DM(0, I2) = R0;
      DM(2, I2) = R0;
.GLOBAL wr_ufsc_else_4.;
wr_ufsc_else_4.:
      R0 = DM(-0x6fff0744);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x13);                   // -> wr_ufsc_else_5.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fc90;
      R12 = R11 + R12;
      I1 = R12;
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
.GLOBAL wr_ufsc_else_5.;
wr_ufsc_else_5.:
      R0 = DM(-0x6fff0744);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xa);                   // -> wr_ufsc_else_6.
      R0 = R0 - R0;                     // 0
      DM(991, I2) = R0;
      JUMP (PC, 0x99);                         // -> wr_ufsc_fi_7.
.GLOBAL wr_ufsc_else_6.;
wr_ufsc_else_6.:
      R0 = DM(0, I2);
      R6 = DM(1, I2);
      R0 = R0 OR R6;
      IF EQ JUMP (PC, 0x91);                   // -> wr_ufsc_else_8.
      R0 = DM(991, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x77);                   // -> wr_ufsc_else_9.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I1 = R0;
      R7 = R7 - R7;                     // 0.0
      R13 = PASS R7;
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_10.;
wr_ufsc_loop_10.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x8);                   // -> wr_ufsc_loop_10.
      R0 = DM(991, I2);
      R6 = LSHIFT R0 BY -30;
      R12 = 0x3fffffff;
      R0 = R0 AND R12;
      R12 = 0x37800000;                 // 1.52587890625e-05
      COMP(F7, F12);
      IF GE JUMP (PC, 0x33);                   // -> wr_ufsc_else_11.
      R13 = DM(0x26fc04);
      R11 = LSHIFT R13 BY 5;
      R13 = LSHIFT R13 BY 2;
      R11 = R11 + R13;
      R13 = LSHIFT R13 BY 1;
      R11 = R11 + R13;
      R13 = 0x2547c8;
      R11 = R11 + R13;
      I1 = R11;
      R7 = DM(0, I1);
      F7 = F7 + F12;
      R11 = R11 - R11;                  // 0.0
      COMP(F7, F11);
      IF GT JUMP (PC, 0x10);                   // -> wr_ufsc_else_12.
      R11 = 0x1;
      R0 = R11 + R0;
      R6 = PASS R6;
      IF EQ JUMP (PC, 0x5);                   // -> wr_ufsc_else_13.
      R0 = 0x1;
.GLOBAL wr_ufsc_else_13.;
wr_ufsc_else_13.:
      JUMP (PC, 0x7);                         // -> wr_ufsc_fi_14.
.GLOBAL wr_ufsc_else_12.;
wr_ufsc_else_12.:
      R11 = 0x20;
      R0 = R11 + R0;
.GLOBAL wr_ufsc_fi_14.;
wr_ufsc_fi_14.:
      JUMP (PC, 0x5);                         // -> wr_ufsc_fi_15.
.GLOBAL wr_ufsc_else_11.;
wr_ufsc_else_11.:
      R0 = 0x1;
.GLOBAL wr_ufsc_fi_15.;
wr_ufsc_fi_15.:
      DM(991, I2) = R0;
      R12 = 0x800;
      COMP(R0, R12);
      IF LE JUMP (PC, 0x8);                   // -> wr_ufsc_else_16.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
      DM(2, I2) = R0;
.GLOBAL wr_ufsc_else_16.;
wr_ufsc_else_16.:
      JUMP (PC, 0x16);                         // -> wr_ufsc_fi_17.
.GLOBAL wr_ufsc_else_9.;
wr_ufsc_else_9.:
      R10 = DM(0x26fc04);
      R0 = 0x1;
      R0 = LSHIFT R0 BY R10;
      R11 = DM(0x25c4b0);
      R0 = R0 AND R11;
      IF EQ JUMP (PC, 0x8);                   // -> wr_ufsc_else_18.
      R0 = 0x1;
      DM(991, I2) = R0;
.GLOBAL wr_ufsc_else_18.;
wr_ufsc_else_18.:
.GLOBAL wr_ufsc_fi_17.;
wr_ufsc_fi_17.:
.GLOBAL wr_ufsc_else_8.;
wr_ufsc_else_8.:
.GLOBAL wr_ufsc_fi_7.;
wr_ufsc_fi_7.:
      R0 = DM(0x25c4b0);
      R1 = 0x1;
      R9 = DM(0x26fc04);
      R1 = LSHIFT R1 BY R9;
      R0 = R0 AND R1;
      IF EQ JUMP (PC, 0x7);                   // -> wr_ufsc_else_19.
      R0 = 0x1;
      DM(32, I2) = R0;
.GLOBAL wr_ufsc_else_19.;
wr_ufsc_else_19.:
      R0 = DM(0, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_20.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_ufsc_else_20.;
wr_ufsc_else_20.:
      R0 = DM(1, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_21.
      R0 = R0 - R0;                     // 0
      DM(1, I2) = R0;
.GLOBAL wr_ufsc_else_21.;
wr_ufsc_else_21.:
      R0 = DM(2, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_22.
      R0 = R0 - R0;                     // 0
      DM(2, I2) = R0;
.GLOBAL wr_ufsc_else_22.;
wr_ufsc_else_22.:
      R0 = DM(-0x6fff0744);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x17);                   // -> wr_ufsc_else_23.
      R0 = DM(-10, I5);
      DM(3, I2) = R0;
      R0 = DM(-17, I5);
      DM(4, I2) = R0;
      R0 = 0x1;
      DM(1, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(973, I2) = R0;
      R0 = DM(0, I2);
      DM(2, I2) = R0;
.GLOBAL wr_ufsc_else_23.;
wr_ufsc_else_23.:
      R0 = DM(0, I2);
      R1 = DM(1, I2);
      R0 = R0 OR R1;
      IF EQ JUMP (PC, 0x865);                   // -> wr_ufsc_else_24.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      DM(18, I5) = R10;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
      R0 = 0x20;
      DM(-52, I5) = R0;
.GLOBAL wr_ufsc_loop_25.;
wr_ufsc_loop_25.:
      R0 = DM(-61, I5);
      R12 = LSHIFT R0 BY 2;
      R13 = -0x6dfffc54;
      R12 = R13 + R12;
      I1 = R12;
      R4 = DM(0, I1);
      R5 = LSHIFT R4 BY -24;
      DM(-40, I5) = R5;
      R12 = 0xffffff;
      R4 = R4 AND R12;
      R8 = DM(18, I5);
      R4 = R8 + R4;
      R12 = 0x2;
      R1 = R4 AND R12;
      R12 = -0x4;
      R4 = R4 AND R12;
      I1 = R4;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_26.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_ufsc_else_26.;
wr_ufsc_else_26.:
      R12 = 0xffff;
      R4 = R4 AND R12;
      R4 = LSHIFT R4 BY -8;
      R12 = R12 - R12;                  // 0
      R4 = MAX(R4, R12);
      R5 = DM(-40, I5);
      R4 = MIN(R4, R5);
      R12 = 0x7f;
      COMP(R5, R12);
      IF EQ JUMP (PC, 0x19);                   // -> wr_ufsc_else_27.
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      R12 = 0x64;
      R6 = 0x3f877777;                  // 1.0583332777023315
      COMP(R5, R12);
      IF NE JUMP (PC, 0x6);                   // -> wr_ufsc_else_28.
      R6 = 0x3fa28f5c;                  // 1.2699999809265137
.GLOBAL wr_ufsc_else_28.;
wr_ufsc_else_28.:
      F4 = F4 * F6;
      R6 = 0x3f008312;                  // 0.5019999742507935
      F4 = F4 + F6;
      R4 = TRUNC F4;
.GLOBAL wr_ufsc_else_27.;
wr_ufsc_else_27.:
      R0 = DM(-61, I5);
      R12 = LSHIFT R0 BY 2;
      R13 = -0x6dfffbd4;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R12 = -0x6fff0800;
      R0 = R12 + R0;
      I1 = R0;
      DM(0, I1) = R4;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-52, I5);
      R0 = R0 - 1;
      DM(-52, I5) = R0;
      IF NE JUMP (PC, -0x7b);                   // -> wr_ufsc_loop_25.
      R0 = DM(2, I2);
      R1 = DM(0, I2);
      R0 = R0 AND R1;
      IF EQ JUMP (PC, 0x189);                   // -> wr_ufsc_else_29.
      R8 = 0x4970;
      R11 = R11 - R11;                  // 0
      R9 = DM(-0x6fff0800);
      R13 = R13 - R13;                  // 0
      R14 = LSHIFT R9 BY 1;
      R13 = R13 + R14;
      R14 = LSHIFT R9 BY 2;
      R13 = R13 + R14;
      R9 = LSHIFT R13 BY -7;
      R12 = 0x5;
      R9 = MIN(R9, R12);
      R12 = LSHIFT R9 BY 2;
      R13 = -0x6dfff634;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R8 = R8 + R0;
      R12 = 0x3;
      COMP(R9, R12);
      IF GE JUMP (PC, 0x9);                   // -> wr_ufsc_else_30.
      R9 = PASS R9;
      IF EQ JUMP (PC, 0x5);                   // -> wr_ufsc_else_31.
      R11 = 0x1;
.GLOBAL wr_ufsc_else_31.;
wr_ufsc_else_31.:
.GLOBAL wr_ufsc_else_30.;
wr_ufsc_else_30.:
      R9 = DM(-0x6fff07fc);
      R13 = R13 - R13;                  // 0
      R14 = LSHIFT R9 BY 1;
      R13 = R13 + R14;
      R14 = LSHIFT R9 BY 2;
      R13 = R13 + R14;
      R9 = LSHIFT R13 BY -7;
      R12 = 0x5;
      R9 = MIN(R9, R12);
      R12 = LSHIFT R9 BY 2;
      R13 = -0x6dfff604;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R8 = R8 + R0;
      R12 = 0x3;
      COMP(R9, R12);
      IF GE JUMP (PC, 0x9);                   // -> wr_ufsc_else_32.
      R9 = PASS R9;
      IF EQ JUMP (PC, 0x5);                   // -> wr_ufsc_else_33.
      R11 = 0x1;
.GLOBAL wr_ufsc_else_33.;
wr_ufsc_else_33.:
.GLOBAL wr_ufsc_else_32.;
wr_ufsc_else_32.:
      R9 = DM(-0x6fff07dc);
      R13 = R13 - R13;                  // 0
      R14 = LSHIFT R9 BY 1;
      R13 = R13 + R14;
      R14 = LSHIFT R9 BY 3;
      R13 = R13 + R14;
      R9 = LSHIFT R13 BY -7;
      R12 = 0x9;
      R9 = MIN(R9, R12);
      R12 = LSHIFT R9 BY 2;
      R13 = -0x6dfff57c;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R8 = R8 + R0;
      R9 = DM(-0x6fff07e0);
      R13 = R13 - R13;                  // 0
      R14 = LSHIFT R9 BY 0;
      R13 = R13 + R14;
      R14 = LSHIFT R9 BY 3;
      R13 = R13 + R14;
      R9 = LSHIFT R13 BY -7;
      R12 = 0x8;
      R9 = MIN(R9, R12);
      R12 = LSHIFT R9 BY 2;
      R13 = -0x6dfff5c8;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R8 = R8 + R0;
      R11 = PASS R11;
      IF EQ JUMP (PC, 0x10);                   // -> wr_ufsc_else_34.
      R12 = LSHIFT R9 BY 2;
      R13 = -0x6dfff530;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R8 = R8 + R0;
.GLOBAL wr_ufsc_else_34.;
wr_ufsc_else_34.:
      R0 = DM(-0x6fff07b8);
      R12 = 0x40;
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_35.
      R12 = 0x4cf4;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_35.;
wr_ufsc_else_35.:
      R0 = DM(-0x6fff0788);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_36.
      R12 = 0x47e0;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_36.;
wr_ufsc_else_36.:
      R0 = DM(-0x6fff07b4);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_37.
      R12 = 0x157c;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_37.;
wr_ufsc_else_37.:
      R0 = DM(-0x6fff07bc);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_38.
      R12 = 0x17d4;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_38.;
wr_ufsc_else_38.:
      R0 = DM(-0x6fff07ac);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_39.
      R12 = 0x578;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_39.;
wr_ufsc_else_39.:
      R0 = DM(-0x6fff07a4);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_40.
      R12 = 0x640;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_40.;
wr_ufsc_else_40.:
      R0 = DM(-0x6fff079c);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_41.
      R12 = 0xed8;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_41.;
wr_ufsc_else_41.:
      R0 = DM(-0x6fff078c);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_42.
      R12 = 0x1068;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_42.;
wr_ufsc_else_42.:
      R0 = DM(-0x6fff07a0);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_43.
      R12 = 0x3714;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_43.;
wr_ufsc_else_43.:
      R0 = DM(-0x6fff07f0);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_44.
      R12 = 0x1af4;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_44.;
wr_ufsc_else_44.:
      R0 = DM(-0x6fff07a8);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_45.
      R12 = 0x44c;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_45.;
wr_ufsc_else_45.:
      R0 = DM(-0x6fff07c0);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_46.
      R12 = 0x1450;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_46.;
wr_ufsc_else_46.:
      R0 = DM(-0x6fff07f4);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_47.
      R12 = 0x898;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_47.;
wr_ufsc_else_47.:
      R0 = DM(-0x6fff07c8);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_48.
      R12 = 0x2a94;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_48.;
wr_ufsc_else_48.:
      DM(-44, I5) = R8;
      R0 = -0x70000000;
      R0 = LSHIFT R0 BY -24;
      R12 = 0x81;
      COMP(R0, R12);
      IF NE JUMP (PC, 0x11);                   // -> wr_ufsc_else_49.
      R9 = DM(-44, I5);
      R9 = LSHIFT R9 BY -2;
      R8 = R8 + R9;
      R9 = DM(-44, I5);
      R9 = LSHIFT R9 BY -4;
      R8 = R8 + R9;
      DM(-44, I5) = R8;
.GLOBAL wr_ufsc_else_49.;
wr_ufsc_else_49.:
      R9 = DM(990, I2);
      R10 = LSHIFT R9 BY -4;
      R9 = R9 + R10;
      R8 = DM(-44, I5);
      R10 = DM(989, I2);
      DM(989, I2) = R8;
      COMP(R8, R10);
      IF EQ JUMP (PC, 0x8);                   // -> wr_ufsc_else_50.
      R9 = MAX(R9, R8);
      JUMP (PC, 0x9);                         // -> wr_ufsc_fi_51.
.GLOBAL wr_ufsc_else_50.;
wr_ufsc_else_50.:
      R9 = PASS R9;
      IF NE JUMP (PC, 0x5);                   // -> wr_ufsc_else_52.
      R9 = MAX(R9, R8);
.GLOBAL wr_ufsc_else_52.;
wr_ufsc_else_52.:
.GLOBAL wr_ufsc_fi_51.;
wr_ufsc_fi_51.:
      DM(-44, I5) = R9;
      JUMP (PC, 0x2f9);                         // -> wr_ufsc_fi_53.
.GLOBAL wr_ufsc_else_29.;
wr_ufsc_else_29.:
      R0 = DM(1, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x16e);                   // -> wr_ufsc_else_54.
      R8 = 0xc544;
      R11 = R11 - R11;                  // 0
      R9 = DM(-0x6fff0800);
      R13 = R13 - R13;                  // 0
      R14 = LSHIFT R9 BY 1;
      R13 = R13 + R14;
      R14 = LSHIFT R9 BY 2;
      R13 = R13 + R14;
      R9 = LSHIFT R13 BY -7;
      R12 = 0x5;
      R9 = MIN(R9, R12);
      R12 = LSHIFT R9 BY 2;
      R13 = -0x6dfff64c;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R8 = R8 + R0;
      R12 = 0x3;
      COMP(R9, R12);
      IF GE JUMP (PC, 0x9);                   // -> wr_ufsc_else_55.
      R9 = PASS R9;
      IF EQ JUMP (PC, 0x5);                   // -> wr_ufsc_else_56.
      R11 = 0x1;
.GLOBAL wr_ufsc_else_56.;
wr_ufsc_else_56.:
.GLOBAL wr_ufsc_else_55.;
wr_ufsc_else_55.:
      R9 = DM(-0x6fff07fc);
      R13 = R13 - R13;                  // 0
      R14 = LSHIFT R9 BY 1;
      R13 = R13 + R14;
      R14 = LSHIFT R9 BY 2;
      R13 = R13 + R14;
      R9 = LSHIFT R13 BY -7;
      R12 = 0x5;
      R9 = MIN(R9, R12);
      R12 = LSHIFT R9 BY 2;
      R13 = -0x6dfff61c;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R8 = R8 + R0;
      R12 = 0x3;
      COMP(R9, R12);
      IF GE JUMP (PC, 0x9);                   // -> wr_ufsc_else_57.
      R9 = PASS R9;
      IF EQ JUMP (PC, 0x5);                   // -> wr_ufsc_else_58.
      R11 = 0x1;
.GLOBAL wr_ufsc_else_58.;
wr_ufsc_else_58.:
.GLOBAL wr_ufsc_else_57.;
wr_ufsc_else_57.:
      R9 = DM(-0x6fff07dc);
      R13 = R13 - R13;                  // 0
      R14 = LSHIFT R9 BY 1;
      R13 = R13 + R14;
      R14 = LSHIFT R9 BY 3;
      R13 = R13 + R14;
      R9 = LSHIFT R13 BY -7;
      R12 = 0x9;
      R9 = MIN(R9, R12);
      R12 = LSHIFT R9 BY 2;
      R13 = -0x6dfff5a4;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R8 = R8 + R0;
      R9 = DM(-0x6fff07e0);
      R13 = R13 - R13;                  // 0
      R14 = LSHIFT R9 BY 0;
      R13 = R13 + R14;
      R14 = LSHIFT R9 BY 3;
      R13 = R13 + R14;
      R9 = LSHIFT R13 BY -7;
      R12 = 0x8;
      R9 = MIN(R9, R12);
      R12 = LSHIFT R9 BY 2;
      R13 = -0x6dfff5ec;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R8 = R8 + R0;
      R11 = PASS R11;
      IF EQ JUMP (PC, 0x10);                   // -> wr_ufsc_else_59.
      R12 = LSHIFT R9 BY 2;
      R13 = -0x6dfff554;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R8 = R8 + R0;
.GLOBAL wr_ufsc_else_59.;
wr_ufsc_else_59.:
      R0 = DM(-0x6fff07b8);
      R12 = 0x40;
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_60.
      R12 = 0x6225;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_60.;
wr_ufsc_else_60.:
      R0 = DM(-0x6fff0788);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_61.
      R12 = 0x639c;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_61.;
wr_ufsc_else_61.:
      R0 = DM(-0x6fff07b4);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_62.
      R12 = 0x1964;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_62.;
wr_ufsc_else_62.:
      R0 = DM(-0x6fff07bc);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_63.
      R12 = 0x1bd5;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_63.;
wr_ufsc_else_63.:
      R0 = DM(-0x6fff07ac);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_64.
      R12 = 0xa41;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_64.;
wr_ufsc_else_64.:
      R0 = DM(-0x6fff07a4);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_65.
      R12 = 0xbb8;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_65.;
wr_ufsc_else_65.:
      R0 = DM(-0x6fff079c);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_66.
      R12 = 0x1f40;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_66.;
wr_ufsc_else_66.:
      R0 = DM(-0x6fff078c);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_67.
      R12 = 0x1211;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_67.;
wr_ufsc_else_67.:
      R0 = DM(-0x6fff07a0);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_68.
      R12 = 0x2f5d;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_68.;
wr_ufsc_else_68.:
      R0 = DM(-0x6fff07f0);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_69.
      R12 = 0x1e46;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_69.;
wr_ufsc_else_69.:
      R0 = DM(-0x6fff07a8);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_70.
      R12 = 0x465;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_70.;
wr_ufsc_else_70.:
      R0 = DM(-0x6fff07c0);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_71.
      R12 = 0x271;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_71.;
wr_ufsc_else_71.:
      R0 = DM(-0x6fff07f4);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_72.
      R12 = 0x55f;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_72.;
wr_ufsc_else_72.:
      R0 = DM(-0x6fff07c8);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_73.
      R12 = 0x9c4;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_73.;
wr_ufsc_else_73.:
      DM(-44, I5) = R8;
      R0 = -0x70000000;
      R0 = LSHIFT R0 BY -24;
      R12 = 0x81;
      COMP(R0, R12);
      IF NE JUMP (PC, 0x11);                   // -> wr_ufsc_else_74.
      R9 = DM(-44, I5);
      R9 = LSHIFT R9 BY -2;
      R8 = R8 + R9;
      R9 = DM(-44, I5);
      R9 = LSHIFT R9 BY -4;
      R8 = R8 + R9;
      DM(-44, I5) = R8;
.GLOBAL wr_ufsc_else_74.;
wr_ufsc_else_74.:
      R0 = R0 - R0;                     // 0
      DM(989, I2) = R0;
      JUMP (PC, 0x186);                         // -> wr_ufsc_fi_75.
.GLOBAL wr_ufsc_else_54.;
wr_ufsc_else_54.:
      R8 = 0x4970;
      R11 = R11 - R11;                  // 0
      R9 = DM(-0x6fff0800);
      R13 = R13 - R13;                  // 0
      R14 = LSHIFT R9 BY 1;
      R13 = R13 + R14;
      R14 = LSHIFT R9 BY 2;
      R13 = R13 + R14;
      R9 = LSHIFT R13 BY -7;
      R12 = 0x5;
      R9 = MIN(R9, R12);
      R12 = LSHIFT R9 BY 2;
      R13 = -0x6dfff634;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R8 = R8 + R0;
      R12 = 0x3;
      COMP(R9, R12);
      IF GE JUMP (PC, 0x9);                   // -> wr_ufsc_else_76.
      R9 = PASS R9;
      IF EQ JUMP (PC, 0x5);                   // -> wr_ufsc_else_77.
      R11 = 0x1;
.GLOBAL wr_ufsc_else_77.;
wr_ufsc_else_77.:
.GLOBAL wr_ufsc_else_76.;
wr_ufsc_else_76.:
      R9 = DM(-0x6fff07fc);
      R13 = R13 - R13;                  // 0
      R14 = LSHIFT R9 BY 1;
      R13 = R13 + R14;
      R14 = LSHIFT R9 BY 2;
      R13 = R13 + R14;
      R9 = LSHIFT R13 BY -7;
      R12 = 0x5;
      R9 = MIN(R9, R12);
      R12 = LSHIFT R9 BY 2;
      R13 = -0x6dfff604;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R8 = R8 + R0;
      R12 = 0x3;
      COMP(R9, R12);
      IF GE JUMP (PC, 0x9);                   // -> wr_ufsc_else_78.
      R9 = PASS R9;
      IF EQ JUMP (PC, 0x5);                   // -> wr_ufsc_else_79.
      R11 = 0x1;
.GLOBAL wr_ufsc_else_79.;
wr_ufsc_else_79.:
.GLOBAL wr_ufsc_else_78.;
wr_ufsc_else_78.:
      R9 = DM(-0x6fff07dc);
      R13 = R13 - R13;                  // 0
      R14 = LSHIFT R9 BY 1;
      R13 = R13 + R14;
      R14 = LSHIFT R9 BY 3;
      R13 = R13 + R14;
      R9 = LSHIFT R13 BY -7;
      R12 = 0x9;
      R9 = MIN(R9, R12);
      R12 = LSHIFT R9 BY 2;
      R13 = -0x6dfff57c;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R8 = R8 + R0;
      R9 = DM(-0x6fff07e0);
      R13 = R13 - R13;                  // 0
      R14 = LSHIFT R9 BY 0;
      R13 = R13 + R14;
      R14 = LSHIFT R9 BY 3;
      R13 = R13 + R14;
      R9 = LSHIFT R13 BY -7;
      R12 = 0x8;
      R9 = MIN(R9, R12);
      R12 = LSHIFT R9 BY 2;
      R13 = -0x6dfff5c8;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R8 = R8 + R0;
      R11 = PASS R11;
      IF EQ JUMP (PC, 0x10);                   // -> wr_ufsc_else_80.
      R12 = LSHIFT R9 BY 2;
      R13 = -0x6dfff530;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R8 = R8 + R0;
.GLOBAL wr_ufsc_else_80.;
wr_ufsc_else_80.:
      R0 = DM(-0x6fff07b8);
      R12 = 0x40;
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_81.
      R12 = 0x4cf4;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_81.;
wr_ufsc_else_81.:
      R0 = DM(-0x6fff0788);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_82.
      R12 = 0x47e0;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_82.;
wr_ufsc_else_82.:
      R0 = DM(-0x6fff07b4);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_83.
      R12 = 0x157c;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_83.;
wr_ufsc_else_83.:
      R0 = DM(-0x6fff07bc);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_84.
      R12 = 0x17d4;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_84.;
wr_ufsc_else_84.:
      R0 = DM(-0x6fff07ac);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_85.
      R12 = 0x578;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_85.;
wr_ufsc_else_85.:
      R0 = DM(-0x6fff07a4);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_86.
      R12 = 0x640;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_86.;
wr_ufsc_else_86.:
      R0 = DM(-0x6fff079c);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_87.
      R12 = 0xed8;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_87.;
wr_ufsc_else_87.:
      R0 = DM(-0x6fff078c);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_88.
      R12 = 0x1068;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_88.;
wr_ufsc_else_88.:
      R0 = DM(-0x6fff07a0);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_89.
      R12 = 0x3714;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_89.;
wr_ufsc_else_89.:
      R0 = DM(-0x6fff07f0);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_90.
      R12 = 0x1af4;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_90.;
wr_ufsc_else_90.:
      R0 = DM(-0x6fff07a8);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_91.
      R12 = 0x44c;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_91.;
wr_ufsc_else_91.:
      R0 = DM(-0x6fff07c0);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_92.
      R12 = 0x1450;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_92.;
wr_ufsc_else_92.:
      R0 = DM(-0x6fff07f4);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_93.
      R12 = 0x898;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_93.;
wr_ufsc_else_93.:
      R0 = DM(-0x6fff07c8);
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_94.
      R12 = 0x2a94;
      R8 = R8 + R12;
.GLOBAL wr_ufsc_else_94.;
wr_ufsc_else_94.:
      DM(-44, I5) = R8;
      R0 = -0x70000000;
      R0 = LSHIFT R0 BY -24;
      R12 = 0x81;
      COMP(R0, R12);
      IF NE JUMP (PC, 0x11);                   // -> wr_ufsc_else_95.
      R9 = DM(-44, I5);
      R9 = LSHIFT R9 BY -2;
      R8 = R8 + R9;
      R9 = DM(-44, I5);
      R9 = LSHIFT R9 BY -4;
      R8 = R8 + R9;
      DM(-44, I5) = R8;
.GLOBAL wr_ufsc_else_95.;
wr_ufsc_else_95.:
      R9 = DM(990, I2);
      R10 = LSHIFT R9 BY -4;
      R9 = R9 + R10;
      R8 = DM(-44, I5);
      R10 = DM(989, I2);
      DM(989, I2) = R8;
      COMP(R8, R10);
      IF EQ JUMP (PC, 0x8);                   // -> wr_ufsc_else_96.
      R9 = MAX(R9, R8);
      JUMP (PC, 0x9);                         // -> wr_ufsc_fi_97.
.GLOBAL wr_ufsc_else_96.;
wr_ufsc_else_96.:
      R9 = PASS R9;
      IF NE JUMP (PC, 0x5);                   // -> wr_ufsc_else_98.
      R9 = MAX(R9, R8);
.GLOBAL wr_ufsc_else_98.;
wr_ufsc_else_98.:
.GLOBAL wr_ufsc_fi_97.;
wr_ufsc_fi_97.:
      DM(-44, I5) = R9;
.GLOBAL wr_ufsc_fi_75.;
wr_ufsc_fi_75.:
.GLOBAL wr_ufsc_fi_53.;
wr_ufsc_fi_53.:
      R8 = EMUCLK;
      R9 = DM(0x2de13c);
      R8 = R8 - R9;
      R9 = DM(-44, I5);
      R8 = R8 + R9;
      R9 = DM(0x2de000);
      COMP(R8, R9);
      IF LE JUMP (PC, 0x74);                   // -> wr_ufsc_else_99.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x1c);                   // -> wr_ufsc_else_100.
      R5 = DM(971, I2);
      R6 = DM(6, I5);                   // 1.0
      R7 = 0x3d000000;                  // 0.03125
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_101.;
wr_ufsc_loop_101.:
      F6 = F6 - F7;
      F4 = F5 * F6;
      DM(I4, M6) = F4;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x5);                   // -> wr_ufsc_loop_101.
      R0 = R0 - R0;                     // 0.0
      DM(971, I2) = R0;
      JUMP (PC, 0xb);                         // -> wr_ufsc_fi_102.
.GLOBAL wr_ufsc_else_100.;
wr_ufsc_else_100.:
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_103.;
wr_ufsc_loop_103.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x2);                   // -> wr_ufsc_loop_103.
.GLOBAL wr_ufsc_fi_102.;
wr_ufsc_fi_102.:
      R8 = DM(973, I2);
      R12 = 0x1;
      R8 = R12 + R8;
      DM(973, I2) = R8;
      R0 = DM(1, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x19);                   // -> wr_ufsc_else_104.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
      DM(2, I2) = R0;
      R0 = DM(973, I2);
      R1 = 0x8;
      COMP(R0, R1);
      IF LE JUMP (PC, 0x8);                   // -> wr_ufsc_else_105.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
      DM(1, I2) = R0;
.GLOBAL wr_ufsc_else_105.;
wr_ufsc_else_105.:
      JUMP (PC, 0x11);                         // -> wr_ufsc_fi_106.
.GLOBAL wr_ufsc_else_104.;
wr_ufsc_else_104.:
      R0 = DM(973, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF LT JUMP (PC, 0x8);                   // -> wr_ufsc_else_107.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
      DM(1, I2) = R0;
.GLOBAL wr_ufsc_else_107.;
wr_ufsc_else_107.:
.GLOBAL wr_ufsc_fi_106.;
wr_ufsc_fi_106.:
      JUMP (PC, 0x2c2);                         // -> wr_ufsc_fi_108.
.GLOBAL wr_ufsc_else_99.;
wr_ufsc_else_99.:
      R0 = DM(2, I2);
      R1 = DM(0, I2);
      R0 = R0 AND R1;
      IF EQ JUMP (PC, 0x3e);                   // -> wr_ufsc_else_109.
      I12 = 0x829794;                        // return address - 1: wr_ufsc_rret_110. - 1
      JUMP (PC, 0x32a);                         // -> wr_ufsc_rt_run.
.GLOBAL wr_ufsc_rret_110.;
wr_ufsc_rret_110.:
      R0 = R0 - R0;                     // 0
      DM(2, I2) = R0;
      DM(0, I2) = R0;
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R0 = -0x6efffd14;
      I1 = R0;
      R0 = -0x6efffc14;
      I2 = R0;
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_111.;
wr_ufsc_loop_111.:
      R5 = DM(I1, M6);
      R6 = DM(I2, M6);
      R7 = DM(6, I5);                   // 1.0
      F6 = F7 - F6;
      F5 = F5 * F6;
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x9);                   // -> wr_ufsc_loop_111.
      R12 = DM(-56, I5);
      I2 = R12;
      JUMP (PC, 0x26e);                         // -> wr_ufsc_fi_112.
.GLOBAL wr_ufsc_else_109.;
wr_ufsc_else_109.:
      R0 = DM(1, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x217);                   // -> wr_ufsc_else_113.
      R0 = DM(3, I2);
      R12 = LSHIFT R0 BY -23;
      R13 = 0xff;
      R12 = R12 AND R13;
      COMP(R12, R13);
      IF NE JUMP (PC, 0x4);                   // -> wr_ufsc_else_114.
      R0 = R0 - R0;                     // 0
.GLOBAL wr_ufsc_else_114.;
wr_ufsc_else_114.:
      DM(5, I2) = R0;
      R0 = DM(4, I2);
      R12 = LSHIFT R0 BY -23;
      R13 = 0xff;
      R12 = R12 AND R13;
      COMP(R12, R13);
      IF NE JUMP (PC, 0x5);                   // -> wr_ufsc_else_115.
      R0 = DM(6, I5);                   // 1.0
.GLOBAL wr_ufsc_else_115.;
wr_ufsc_else_115.:
      R1 = R1 - R1;                     // 0.0
      F0 = MAX(F0, F1);
      R1 = DM(6, I5);                   // 1.0
      F0 = MIN(F0, F1);
      DM(6, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(1, I2) = R0;
      R0 = DM(-0x6fff0784);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = DM(10, I5);                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x404ccccd;                  // 3.200000047683716
      F0 = F0 * F1;
      DM(19, I5) = R0;
      R8 = DM(0x26fc04);
      R12 = 0x1;
      R8 = R12 + R8;
      DM(29, I2) = R8;
      R14 = LSHIFT R8 BY 16;
      R15 = 0x2545f491;
      R15 = R15 + R14;
      R15 = R15 + R8;
      IF NE JUMP (PC, 0x5);                   // -> wr_ufsc_else_116.
      R15 = 0x1;
.GLOBAL wr_ufsc_else_116.;
wr_ufsc_else_116.:
      DM(8, I2) = R15;
      R15 = DM(8, I2);
      R14 = LSHIFT R15 BY 13;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY -17;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY 5;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      DM(8, I2) = R15;
      R15 = DM(8, I2);
      R14 = LSHIFT R15 BY 13;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY -17;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY 5;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      DM(8, I2) = R15;
      R15 = DM(8, I2);
      R14 = LSHIFT R15 BY 13;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY -17;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY 5;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      DM(8, I2) = R15;
      R0 = R0 - R0;                     // 0
      DM(972, I2) = R0;
      I12 = 0x829876;                        // return address - 1: wr_ufsc_rret_117. - 1
      JUMP (PC, 0x101c);                         // -> wr_ufsc_rt_bctl.
.GLOBAL wr_ufsc_rret_117.;
wr_ufsc_rret_117.:
      I12 = 0x82987c;                        // return address - 1: wr_ufsc_rret_118. - 1
      JUMP (PC, 0x11f1);                         // -> wr_ufsc_rt_f0.
.GLOBAL wr_ufsc_rret_118.;
wr_ufsc_rret_118.:
      R0 = DM(-0x6fff07e0);
      R13 = R13 - R13;                  // 0
      R14 = LSHIFT R0 BY 0;
      R13 = R13 + R14;
      R14 = LSHIFT R0 BY 3;
      R13 = R13 + R14;
      R0 = LSHIFT R13 BY -7;
      R12 = 0x8;
      R0 = MIN(R0, R12);
      DM(23, I2) = R0;
      R0 = DM(-0x6fff07dc);
      R13 = R13 - R13;                  // 0
      R14 = LSHIFT R0 BY 1;
      R13 = R13 + R14;
      R14 = LSHIFT R0 BY 3;
      R13 = R13 + R14;
      R0 = LSHIFT R13 BY -7;
      R12 = 0x9;
      R0 = MIN(R0, R12);
      DM(24, I2) = R0;
      R0 = DM(-16, I5);
      DM(-9, I5) = R0;
      R0 = DM(-0x6fff074c);
      DM(-5, I5) = R0;
      R0 = DM(-42, I5);
      DM(-23, I5) = R0;
      R0 = DM(-0x6fff077c);
      DM(-22, I5) = R0;
      R0 = DM(23, I2);
      DM(-37, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0x15c;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I0 = R13;
      I12 = 0x8298cc;                        // return address - 1: wr_ufsc_rret_119. - 1
      JUMP (PC, 0x11e1);                         // -> wr_ufsc_rt_body_init.
.GLOBAL wr_ufsc_rret_119.;
wr_ufsc_rret_119.:
      R0 = DM(6, I5);                   // 1.0
      DM(22, I2) = R0;
      R0 = DM(24, I2);
      R1 = 0x9;
      COMP(R0, R1);
      IF EQ JUMP (PC, 0x47);                   // -> wr_ufsc_else_120.
      R0 = DM(24, I2);
      R12 = R12 - R12;                  // 0
      R0 = MAX(R0, R12);
      R12 = 0x8;
      R0 = MIN(R0, R12);
      R13 = LSHIFT R0 BY 2;
      R0 = R13 + R0;
      R12 = 0x4;
      R0 = R12 + R0;
      R12 = LSHIFT R0 BY 2;
      R13 = -0x6dfffd80;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(22, I2) = R0;
      R0 = DM(-42, I5);
      R1 = DM(22, I2);
      F0 = F0 * F1;
      DM(-23, I5) = R0;
      R0 = DM(-0x6fff077c);
      R1 = 0x3f3ae148;                  // 0.7300000190734863
      F0 = F0 * F1;
      DM(-22, I5) = R0;
      R0 = DM(24, I2);
      DM(-37, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0x54c;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I0 = R13;
      I12 = 0x82991c;                        // return address - 1: wr_ufsc_rret_121. - 1
      JUMP (PC, 0x1191);                         // -> wr_ufsc_rt_body_init.
.GLOBAL wr_ufsc_rret_121.;
wr_ufsc_rret_121.:
.GLOBAL wr_ufsc_else_120.;
wr_ufsc_else_120.:
      R0 = DM(-0x6fff0800);
      R13 = R13 - R13;                  // 0
      R14 = LSHIFT R0 BY 1;
      R13 = R13 + R14;
      R14 = LSHIFT R0 BY 2;
      R13 = R13 + R14;
      R0 = LSHIFT R13 BY -7;
      R12 = 0x5;
      R0 = MIN(R0, R12);
      DM(-37, I5) = R0;
      R8 = DM(29, I2);
      R8 = LSHIFT R8 BY 2;
      R12 = 0x1;
      R8 = R12 + R8;
      DM(-31, I5) = R8;
      R13 = DM(-56, I5);
      R12 = 0x93c;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I3 = R13;
      I12 = 0x82994c;                        // return address - 1: wr_ufsc_rret_122. - 1
      JUMP (PC, 0x16d6);                         // -> wr_ufsc_rt_exc_init.
.GLOBAL wr_ufsc_rret_122.;
wr_ufsc_rret_122.:
      R0 = DM(-0x6fff07fc);
      R13 = R13 - R13;                  // 0
      R14 = LSHIFT R0 BY 1;
      R13 = R13 + R14;
      R14 = LSHIFT R0 BY 2;
      R13 = R13 + R14;
      R0 = LSHIFT R13 BY -7;
      R12 = 0x5;
      R0 = MIN(R0, R12);
      DM(-37, I5) = R0;
      R8 = DM(29, I2);
      R8 = LSHIFT R8 BY 2;
      R12 = 0x2;
      R8 = R12 + R8;
      DM(-31, I5) = R8;
      R13 = DM(-56, I5);
      R12 = 0xb04;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I3 = R13;
      I12 = 0x82997c;                        // return address - 1: wr_ufsc_rret_123. - 1
      JUMP (PC, 0x16a6);                         // -> wr_ufsc_rt_exc_init.
.GLOBAL wr_ufsc_rret_123.;
wr_ufsc_rret_123.:
      R0 = R0 - R0;                     // 0
      DM(25, I2) = R0;
      R0 = DM(-0x6fff079c);
      R0 = PASS R0;
      IF LE JUMP (PC, 0x1e);                   // -> wr_ufsc_else_124.
      R0 = 0x1;
      DM(25, I2) = R0;
      R0 = DM(-0x6fff0798);
      R13 = R13 - R13;                  // 0
      R14 = LSHIFT R0 BY 2;
      R13 = R13 + R14;
      R0 = LSHIFT R13 BY -7;
      R12 = 0x3;
      R0 = MIN(R0, R12);
      DM(-37, I5) = R0;
      I12 = 0x8299a1;                        // return address - 1: wr_ufsc_rret_125. - 1
      JUMP (PC, 0x179d);                         // -> wr_ufsc_rt_clk_init.
.GLOBAL wr_ufsc_rret_125.;
wr_ufsc_rret_125.:
.GLOBAL wr_ufsc_else_124.;
wr_ufsc_else_124.:
      R0 = DM(6, I5);                   // 1.0
      DM(9, I2) = R0;
      DM(10, I2) = R0;
      DM(11, I2) = R0;
      DM(12, I2) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(13, I2) = R0;
      DM(14, I2) = R0;
      DM(15, I2) = R0;
      DM(16, I2) = R0;
      DM(17, I2) = R0;
      DM(18, I2) = R0;
      DM(20, I2) = R0;
      DM(21, I2) = R0;
      DM(19, I2) = R0;
      DM(26, I2) = R0;
      DM(27, I2) = R0;
      DM(28, I2) = R0;
      DM(2, I2) = R0;
      DM(7, I2) = R0;
      R13 = DM(-56, I5);
      R12 = 0x88;
      R13 = R12 + R13;
      I1 = R13;
      R5 = R5 - R5;                     // 0
      R10 = 0x35;
.GLOBAL wr_ufsc_loop_126.;
wr_ufsc_loop_126.:
      DM(I1, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x2);                   // -> wr_ufsc_loop_126.
      R0 = 0x1;
      DM(0, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(31, I2) = R0;
      DM(32, I2) = R0;
      R0 = DM(6, I5);                   // 1.0
      DM(33, I2) = R0;
.GLOBAL wr_ufsc_else_113.;
wr_ufsc_else_113.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x33);                   // -> wr_ufsc_else_127.
      I12 = 0x8299f1;                        // return address - 1: wr_ufsc_rret_128. - 1
      JUMP (PC, 0xcd);                         // -> wr_ufsc_rt_run.
.GLOBAL wr_ufsc_rret_128.;
wr_ufsc_rret_128.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R0 = -0x6efffd14;
      I1 = R0;
      R0 = -0x6efffc14;
      I2 = R0;
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_129.;
wr_ufsc_loop_129.:
      R5 = DM(I1, M6);
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x3);                   // -> wr_ufsc_loop_129.
      R12 = DM(-56, I5);
      I2 = R12;
      JUMP (PC, 0x1c);                         // -> wr_ufsc_fi_130.
.GLOBAL wr_ufsc_else_127.;
wr_ufsc_else_127.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_131.;
wr_ufsc_loop_131.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x2);                   // -> wr_ufsc_loop_131.
.GLOBAL wr_ufsc_fi_130.;
wr_ufsc_fi_130.:
.GLOBAL wr_ufsc_fi_112.;
wr_ufsc_fi_112.:
      R8 = EMUCLK;
      R9 = DM(0x2de00c);
      R8 = R8 - R9;
      R0 = DM(989, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x4);                   // -> wr_ufsc_else_132.
      R8 = R8 - R8;                     // 0
.GLOBAL wr_ufsc_else_132.;
wr_ufsc_else_132.:
      DM(990, I2) = R8;
.GLOBAL wr_ufsc_fi_108.;
wr_ufsc_fi_108.:
      R0 = 0x1;
      DM(0x2de0e4) = R0;
      JUMP (PC, 0x1c);                         // -> wr_ufsc_fi_133.
.GLOBAL wr_ufsc_else_24.;
wr_ufsc_else_24.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_134.;
wr_ufsc_loop_134.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x2);                   // -> wr_ufsc_loop_134.
.GLOBAL wr_ufsc_fi_133.;
wr_ufsc_fi_133.:
      R9 = DM(0x26fc04);
      R12 = 0xf80;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's FASCIA voice (area 0)
      DM(-56, I5) = R12;
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x3b);                   // -> wr_ufsc_else_135.
      R0 = DM(991, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x34);                   // -> wr_ufsc_else_136.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I1 = R0;
      R7 = R7 - R7;                     // 0.0
      R13 = PASS R7;
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_137.;
wr_ufsc_loop_137.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x8);                   // -> wr_ufsc_loop_137.
      R12 = 0x3b800000;                 // 0.00390625
      COMP(F7, F12);
      IF LT JUMP (PC, 0xd);                   // -> wr_ufsc_else_138.
      R0 = DM(991, I2);
      R12 = 0x40000000;
      R0 = R0 OR R12;
      DM(991, I2) = R0;
.GLOBAL wr_ufsc_else_138.;
wr_ufsc_else_138.:
.GLOBAL wr_ufsc_else_136.;
wr_ufsc_else_136.:
.GLOBAL wr_ufsc_else_135.;
wr_ufsc_else_135.:
      R12 = DM(0x26fc08);
      I12 = R12;
      JUMP (M14, I12);                  // back to the RIFT walk
.GLOBAL wr_ufsc_rt_run.;
wr_ufsc_rt_run.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff9b4) = R12;
      R0 = R0 - R0;                     // 0
      DM(972, I2) = R0;
      I12 = 0x829aca;                        // return address - 1: wr_ufsc_rret_139. - 1
      JUMP (PC, 0xdc8);                         // -> wr_ufsc_rt_bctl.
.GLOBAL wr_ufsc_rret_139.;
wr_ufsc_rret_139.:
      I12 = 0x829ad0;                        // return address - 1: wr_ufsc_rret_140. - 1
      JUMP (PC, 0xf9d);                         // -> wr_ufsc_rt_f0.
.GLOBAL wr_ufsc_rret_140.;
wr_ufsc_rret_140.:
      R0 = -0x6efffc14;
      I4 = R0;
      R8 = R8 - R8;                     // 0
      R9 = -0x5;
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_141.;
wr_ufsc_loop_141.:
      R12 = 0x1;
      R8 = R12 + R8;
      F5 = FLOAT R8 BY R9;
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x8);                   // -> wr_ufsc_loop_141.
      R0 = -0x6efffd94;
      I1 = R0;
      R5 = R5 - R5;                     // 0
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_142.;
wr_ufsc_loop_142.:
      DM(I1, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x2);                   // -> wr_ufsc_loop_142.
      R0 = R0 - R0;                     // 0
      DM(-15, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0x93c;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I3 = R13;
      R0 = DM(2, I3);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_ufsc_else_143.
      R0 = R0 - R0;                     // 0
      DM(32, I3) = R0;
      JUMP (PC, 0x40);                         // -> wr_ufsc_fi_144.
.GLOBAL wr_ufsc_else_143.;
wr_ufsc_else_143.:
      R0 = -0x6efffe94;
      DM(-27, I5) = R0;
      R0 = -0x6efffd14;
      DM(-21, I5) = R0;
      I12 = 0x829b1b;                        // return address - 1: wr_ufsc_rret_145. - 1
      JUMP (PC, 0x1757);                         // -> wr_ufsc_rt_exc_block.
.GLOBAL wr_ufsc_rret_145.;
wr_ufsc_rret_145.:
      R13 = DM(-56, I5);
      R12 = 0x93c;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I3 = R13;
      R0 = DM(1, I3);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x20);                   // -> wr_ufsc_else_146.
      R0 = 0x1;
      DM(-15, I5) = R0;
      R5 = DM(-0x6fff0778);
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = -0x6efffe14;
      I1 = R0;
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_147.;
wr_ufsc_loop_147.:
      R6 = DM(0, I4);
      R7 = DM(I1, M6);
      F7 = F7 * F5;
      F6 = F6 + F7;
      DM(I4, M6) = F6;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x7);                   // -> wr_ufsc_loop_147.
.GLOBAL wr_ufsc_else_146.;
wr_ufsc_else_146.:
.GLOBAL wr_ufsc_fi_144.;
wr_ufsc_fi_144.:
      R13 = DM(-56, I5);
      R12 = 0xb04;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I3 = R13;
      R0 = DM(2, I3);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_ufsc_else_148.
      R0 = R0 - R0;                     // 0
      DM(32, I3) = R0;
      JUMP (PC, 0x40);                         // -> wr_ufsc_fi_149.
.GLOBAL wr_ufsc_else_148.;
wr_ufsc_else_148.:
      R0 = -0x6efffe14;
      DM(-27, I5) = R0;
      R0 = -0x6efffc94;
      DM(-21, I5) = R0;
      I12 = 0x829b6e;                        // return address - 1: wr_ufsc_rret_150. - 1
      JUMP (PC, 0x1704);                         // -> wr_ufsc_rt_exc_block.
.GLOBAL wr_ufsc_rret_150.;
wr_ufsc_rret_150.:
      R13 = DM(-56, I5);
      R12 = 0xb04;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I3 = R13;
      R0 = DM(1, I3);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x20);                   // -> wr_ufsc_else_151.
      R0 = 0x1;
      DM(-15, I5) = R0;
      R5 = DM(-0x6fff0774);
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = -0x6efffe14;
      I1 = R0;
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_152.;
wr_ufsc_loop_152.:
      R6 = DM(0, I4);
      R7 = DM(I1, M6);
      F7 = F7 * F5;
      F6 = F6 + F7;
      DM(I4, M6) = F6;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x7);                   // -> wr_ufsc_loop_152.
.GLOBAL wr_ufsc_else_151.;
wr_ufsc_else_151.:
.GLOBAL wr_ufsc_fi_149.;
wr_ufsc_fi_149.:
      R0 = DM(593, I2);
      R1 = DM(707, I2);
      R0 = R0 AND R1;
      DM(-0x6fff0710) = R0;
      R0 = DM(-0x6fff0734);
      R1 = DM(9, I2);
      F0 = F0 * F1;
      DM(-0x6fff0748) = R0;
      R0 = DM(9, I2);
      R1 = 0x3f58b307;                  // 0.8464817404747009
      F0 = F0 * F1;
      DM(9, I2) = R0;
      I12 = 0x829bbc;                        // return address - 1: wr_ufsc_ret_153. - 1
      JUMP (PC, 0x42d0);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_153.;
wr_ufsc_ret_153.:
      DM(9, I2) = R0;
      R0 = DM(-0x6fff0738);
      R1 = DM(94, I2);
      F0 = F0 * F1;
      R1 = DM(-0x6fff0748);
      F0 = F0 + F1;
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      I12 = 0x829bd3;                        // return address - 1: wr_ufsc_ret_154. - 1
      JUMP (PC, 0x42cc);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_154.;
wr_ufsc_ret_154.:
      DM(-0x6fff070c) = R0;
      R0 = DM(10, I2);
      DM(-63, I5) = R0;
      R0 = DM(-16, I5);
      R1 = 0x40800000;                  // 4.0
      F0 = F0 * F1;
      R1 = 0x42c80000;                  // 100.0
      F0 = MIN(F0, F1);
      R1 = -0x4583deeb;                 // -0.0009617966716177762
      F0 = F1 * F0;
      I12 = 0x829bf0;                        // return address - 1: wr_ufsc_ret_155. - 1
      JUMP (PC, 0x42af);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_155.;
wr_ufsc_ret_155.:
      R1 = DM(10, I2);
      F0 = F1 * F0;
      DM(10, I2) = R0;
      I12 = 0x829bfc;                        // return address - 1: wr_ufsc_ret_156. - 1
      JUMP (PC, 0x4290);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_156.;
wr_ufsc_ret_156.:
      DM(10, I2) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-63, I5);
      F0 = F0 - F1;
      R1 = DM(-0x6fff0730);
      F0 = F1 * F0;
      DM(20, I5) = R0;
      R0 = DM(-0x6fff0714);
      R1 = R1 - R1;                     // 0.0
      F0 = F0 + F1;
      DM(-4, I5) = R0;
      R0 = DM(-14, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xb);                   // -> wr_ufsc_else_157.
      R0 = DM(-0x6fff0714);
      R1 = DM(-30, I5);
      F0 = F0 + F1;
      DM(-4, I5) = R0;
.GLOBAL wr_ufsc_else_157.;
wr_ufsc_else_157.:
      R0 = DM(24, I2);
      R1 = 0x9;
      COMP(R0, R1);
      IF EQ JUMP (PC, 0x56);                   // -> wr_ufsc_else_158.
      R0 = DM(-4, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x4f);                   // -> wr_ufsc_else_159.
      R0 = R0 - R0;                     // 0
      DM(-48, I5) = R0;
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_160.;
wr_ufsc_loop_160.:
      R0 = DM(-48, I5);
      R0 = LSHIFT R0 BY 2;
      R12 = DM(-56, I5);
      R1 = R12 + R0;
      I3 = R1;
      R0 = DM(55, I3);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      I12 = 0x829c54;                        // return address - 1: wr_ufsc_ret_161. - 1
      JUMP (PC, 0x428e);                         // -> wr_ufsc_sub_tanh.
.GLOBAL wr_ufsc_ret_161.;
wr_ufsc_ret_161.:
      R1 = DM(-4, I5);
      F0 = F0 * F1;
      R1 = 0x3da3d70a;                  // 0.07999999821186066
      F0 = F0 * F1;
      R1 = DM(0, I4);
      F0 = F1 + F0;
      DM(0, I4) = R0;
      R0 = DM(55, I3);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP (PC, 0x7);                   // -> wr_ufsc_else_162.
      R0 = 0x1;
      DM(-15, I5) = R0;
.GLOBAL wr_ufsc_else_162.;
wr_ufsc_else_162.:
      R12 = DM(I4, M6);
      R0 = DM(-48, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-48, I5) = R0;
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x3d);                   // -> wr_ufsc_loop_160.
.GLOBAL wr_ufsc_else_159.;
wr_ufsc_else_159.:
.GLOBAL wr_ufsc_else_158.;
wr_ufsc_else_158.:
      R0 = R0 - R0;                     // 0
      DM(-3, I5) = R0;
      R0 = DM(19, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x1c);                   // -> wr_ufsc_else_163.
      R0 = DM(-0x6fff0780);
      R1 = DM(20, I2);
      COMP(F0, F1);
      IF EQ JUMP (PC, 0x7);                   // -> wr_ufsc_else_164.
      R0 = 0x1;
      DM(-3, I5) = R0;
.GLOBAL wr_ufsc_else_164.;
wr_ufsc_else_164.:
      R0 = DM(-8, I5);
      R1 = DM(21, I2);
      COMP(F0, F1);
      IF EQ JUMP (PC, 0x7);                   // -> wr_ufsc_else_165.
      R0 = 0x1;
      DM(-3, I5) = R0;
.GLOBAL wr_ufsc_else_165.;
wr_ufsc_else_165.:
.GLOBAL wr_ufsc_else_163.;
wr_ufsc_else_163.:
      R0 = DM(-0x6fff0780);
      DM(20, I2) = R0;
      R0 = DM(-8, I5);
      DM(21, I2) = R0;
      R0 = 0x1;
      DM(19, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(-0x6fff0768) = R0;
      R0 = DM(7, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x15);                   // -> wr_ufsc_else_166.
      R0 = DM(-0x6fff0728);
      DM(18, I2) = R0;
      R1 = 0x358637bd;                  // 9.999999974752427e-07
      COMP(F0, F1);
      IF GE JUMP (PC, 0x6);                   // -> wr_ufsc_else_167.
      R0 = R0 - R0;                     // 0.0
      DM(18, I2) = R0;
.GLOBAL wr_ufsc_else_167.;
wr_ufsc_else_167.:
      JUMP (PC, 0x2e);                         // -> wr_ufsc_fi_168.
.GLOBAL wr_ufsc_else_166.;
wr_ufsc_else_166.:
      R0 = DM(18, I2);
      DM(-63, I5) = R0;
      R0 = DM(-0x6fff0728);
      R1 = DM(18, I2);
      F0 = F0 - F1;
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 * F1;
      R1 = DM(18, I2);
      F0 = F1 + F0;
      DM(18, I2) = R0;
      R1 = 0x358637bd;                  // 9.999999974752427e-07
      COMP(F0, F1);
      IF GE JUMP (PC, 0x6);                   // -> wr_ufsc_else_169.
      R0 = R0 - R0;                     // 0.0
      DM(18, I2) = R0;
.GLOBAL wr_ufsc_else_169.;
wr_ufsc_else_169.:
      R0 = DM(-63, I5);
      R1 = DM(18, I2);
      COMP(F0, F1);
      IF EQ JUMP (PC, 0x8);                   // -> wr_ufsc_else_170.
      R0 = 0x1;
      DM(-0x6fff0768) = R0;
.GLOBAL wr_ufsc_else_170.;
wr_ufsc_else_170.:
.GLOBAL wr_ufsc_fi_168.;
wr_ufsc_fi_168.:
      R0 = R0 - R0;                     // 0.0
      DM(-7, I5) = R0;
      R0 = DM(18, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x13);                   // -> wr_ufsc_else_171.
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(11, I2);
      F0 = F0 - F1;
      R1 = DM(18, I2);
      F0 = F1 * F0;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      DM(-7, I5) = R0;
.GLOBAL wr_ufsc_else_171.;
wr_ufsc_else_171.:
      R0 = DM(-16, I5);
      R1 = 0x4036db6e;                  // 2.857142925262451
      F0 = F0 * F1;
      R1 = 0x41a00000;                  // 20.0
      F0 = MIN(F0, F1);
      R1 = -0x4583deeb;                 // -0.0009617966716177762
      F0 = F1 * F0;
      I12 = 0x829d23;                        // return address - 1: wr_ufsc_ret_172. - 1
      JUMP (PC, 0x417c);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_172.;
wr_ufsc_ret_172.:
      R1 = DM(11, I2);
      F0 = F1 * F0;
      DM(11, I2) = R0;
      I12 = 0x829d2f;                        // return address - 1: wr_ufsc_ret_173. - 1
      JUMP (PC, 0x415d);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_173.;
wr_ufsc_ret_173.:
      DM(11, I2) = R0;
      R0 = DM(-42, I5);
      R1 = DM(-0x6fff070c);
      F0 = F0 * F1;
      DM(-23, I5) = R0;
      R0 = DM(-16, I5);
      DM(-9, I5) = R0;
      R0 = DM(-0x6fff077c);
      DM(-22, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0x15c;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I0 = R13;
      I12 = 0x829d52;                        // return address - 1: wr_ufsc_rret_174. - 1
      JUMP (PC, 0x1a68);                         // -> wr_ufsc_rt_coeffs.
.GLOBAL wr_ufsc_rret_174.;
wr_ufsc_rret_174.:
      R0 = R0 - R0;                     // 0
      DM(-0x6fff0764) = R0;
      DM(-27, I5) = R0;
      DM(-21, I5) = R0;
      R0 = DM(592, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x1b);                   // -> wr_ufsc_else_175.
      R0 = DM(623, I2);
      R0 = PASS R0;
      IF LE JUMP (PC, 0x14);                   // -> wr_ufsc_else_176.
      R0 = DM(-0x6fff0778);
      R1 = 0x38d1b717;                  // 9.999999747378752e-05
      COMP(F0, F1);
      IF LT JUMP (PC, 0xa);                   // -> wr_ufsc_else_177.
      R0 = 0x1;
      DM(-27, I5) = R0;
      DM(-0x6fff0764) = R0;
.GLOBAL wr_ufsc_else_177.;
wr_ufsc_else_177.:
.GLOBAL wr_ufsc_else_176.;
wr_ufsc_else_176.:
.GLOBAL wr_ufsc_else_175.;
wr_ufsc_else_175.:
      R0 = DM(706, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x1b);                   // -> wr_ufsc_else_178.
      R0 = DM(737, I2);
      R0 = PASS R0;
      IF LE JUMP (PC, 0x14);                   // -> wr_ufsc_else_179.
      R0 = DM(-0x6fff0774);
      R1 = 0x38d1b717;                  // 9.999999747378752e-05
      COMP(F0, F1);
      IF LT JUMP (PC, 0xa);                   // -> wr_ufsc_else_180.
      R0 = 0x1;
      DM(-21, I5) = R0;
      DM(-0x6fff0764) = R0;
.GLOBAL wr_ufsc_else_180.;
wr_ufsc_else_180.:
.GLOBAL wr_ufsc_else_179.;
wr_ufsc_else_179.:
.GLOBAL wr_ufsc_else_178.;
wr_ufsc_else_178.:
      R13 = DM(-56, I5);
      R12 = 0x15c;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I0 = R13;
      R0 = DM(-0x6fff0764);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xc);                   // -> wr_ufsc_else_181.
      I12 = 0x829daf;                        // return address - 1: wr_ufsc_rret_182. - 1
      JUMP (PC, 0x1cde);                         // -> wr_ufsc_rt_run_driven.
.GLOBAL wr_ufsc_rret_182.;
wr_ufsc_rret_182.:
      JUMP (PC, 0x21);                         // -> wr_ufsc_fi_183.
.GLOBAL wr_ufsc_else_181.;
wr_ufsc_else_181.:
      R0 = DM(-15, I5);
      DM(-6, I5) = R0;
      R0 = -0x6efffd94;
      DM(21, I5) = R0;
      R0 = -0x6efffe94;
      DM(-32, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0x15c;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I0 = R13;
      I12 = 0x829dd0;                        // return address - 1: wr_ufsc_rret_184. - 1
      JUMP (PC, 0x2053);                         // -> wr_ufsc_rt_run_body.
.GLOBAL wr_ufsc_rret_184.;
wr_ufsc_rret_184.:
.GLOBAL wr_ufsc_fi_183.;
wr_ufsc_fi_183.:
      R0 = R0 - R0;                     // 0
      DM(-0x6fff0770) = R0;
      R0 = DM(-2, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x81);                   // -> wr_ufsc_else_185.
      R0 = 0x1;
      DM(-0x6fff0770) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-2, I5);
      F0 = F0 - F1;
      R1 = 0x3e800000;                  // 0.25
      F0 = F1 * F0;
      R1 = 0x3b83126f;                  // 0.004000000189989805
      F0 = F0 + F1;
      DM(-57, I5) = R0;
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_186.;
wr_ufsc_loop_186.:
      I12 = 0x829e00;                        // return address - 1: wr_ufsc_ret_187. - 1
      JUMP (PC, 0x413a);                         // -> wr_ufsc_sub_vgauss.
.GLOBAL wr_ufsc_ret_187.;
wr_ufsc_ret_187.:
      DM(-54, I5) = R0;
      R1 = DM(13, I2);
      F0 = F0 - F1;
      DM(-58, I5) = R0;
      R0 = DM(-54, I5);
      DM(13, I2) = R0;
      R0 = DM(-64, I4);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(-57, I5);
      F0 = F0 - F1;
      R1 = R1 - R1;                     // 0.0
      F0 = MAX(F0, F1);
      DM(-53, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(-49, I5) = R0;
      R0 = DM(-64, I4);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0xb);                   // -> wr_ufsc_else_188.
      R0 = 0x3f800000;                  // 1.0
      DM(-49, I5) = R0;
      JUMP (PC, 0xf);                         // -> wr_ufsc_fi_189.
.GLOBAL wr_ufsc_else_188.;
wr_ufsc_else_188.:
      R0 = DM(-64, I4);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP (PC, 0x8);                   // -> wr_ufsc_else_190.
      R0 = -0x40800000;                 // -1.0
      DM(-49, I5) = R0;
.GLOBAL wr_ufsc_else_190.;
wr_ufsc_else_190.:
.GLOBAL wr_ufsc_fi_189.;
wr_ufsc_fi_189.:
      R0 = DM(-58, I5);
      R1 = DM(-53, I5);
      F0 = F0 * F1;
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      F0 = F0 * F1;
      R1 = DM(-49, I5);
      R2 = DM(-53, I5);
      F1 = F1 * F2;
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(-2, I5);
      F0 = F0 * F1;
      DM(64, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x5c);                   // -> wr_ufsc_loop_186.
.GLOBAL wr_ufsc_else_185.;
wr_ufsc_else_185.:
      R0 = -0x6efffe14;
      I1 = R0;
      R5 = R5 - R5;                     // 0
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_191.;
wr_ufsc_loop_191.:
      DM(I1, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x2);                   // -> wr_ufsc_loop_191.
      R0 = DM(24, I2);
      R1 = 0x9;
      COMP(R0, R1);
      IF EQ JUMP (PC, 0x254);                   // -> wr_ufsc_else_192.
      R0 = DM(-16, I5);
      DM(-0x6fff0760) = R0;
      R0 = DM(-0x6fff0738);
      R1 = DM(346, I2);
      F0 = F0 * F1;
      R1 = DM(-0x6fff0748);
      F0 = F0 + F1;
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      I12 = 0x829e88;                        // return address - 1: wr_ufsc_ret_193. - 1
      JUMP (PC, 0x4017);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_193.;
wr_ufsc_ret_193.:
      DM(-0x6fff075c) = R0;
      R0 = DM(-0x6fff0770);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x25);                   // -> wr_ufsc_else_194.
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_195.;
wr_ufsc_loop_195.:
      R0 = DM(64, I4);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = DM(0, I4);
      F0 = F1 + F0;
      DM(0, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x13);                   // -> wr_ufsc_loop_195.
      JUMP (PC, 0x19);                         // -> wr_ufsc_fi_196.
.GLOBAL wr_ufsc_else_194.;
wr_ufsc_else_194.:
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_197.;
wr_ufsc_loop_197.:
      R0 = DM(0, I4);
      DM(0, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0xa);                   // -> wr_ufsc_loop_197.
.GLOBAL wr_ufsc_fi_196.;
wr_ufsc_fi_196.:
      R0 = DM(-15, I5);
      R1 = DM(-0x6fff0770);
      R0 = R0 OR R1;
      DM(-6, I5) = R0;
      R0 = DM(-14, I5);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x5c);                   // -> wr_ufsc_else_198.
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_199.;
wr_ufsc_loop_199.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-30, I5);
      F0 = F0 - F1;
      R1 = DM(0, I4);
      F0 = F0 * F1;
      R1 = DM(-64, I4);
      R2 = -0x40800000;                 // -1.0
      F1 = MAX(F1, F2);
      R2 = 0x3f800000;                  // 1.0
      F1 = MIN(F1, F2);
      R2 = DM(-30, I5);
      F1 = F2 * F1;
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(0, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x26);                   // -> wr_ufsc_loop_199.
      R0 = DM(-30, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x20);                   // -> wr_ufsc_else_200.
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_201.;
wr_ufsc_loop_201.:
      R0 = DM(-64, I4);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP (PC, 0x7);                   // -> wr_ufsc_else_202.
      R0 = 0x1;
      DM(-6, I5) = R0;
.GLOBAL wr_ufsc_else_202.;
wr_ufsc_else_202.:
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x11);                   // -> wr_ufsc_loop_201.
.GLOBAL wr_ufsc_else_200.;
wr_ufsc_else_200.:
      JUMP (PC, 0xa2);                         // -> wr_ufsc_fi_203.
.GLOBAL wr_ufsc_else_198.;
wr_ufsc_else_198.:
      R0 = DM(-14, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x5c);                   // -> wr_ufsc_else_204.
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_205.;
wr_ufsc_loop_205.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-30, I5);
      F0 = F0 - F1;
      R1 = DM(0, I4);
      F0 = F0 * F1;
      R1 = DM(-64, I4);
      R2 = -0x40800000;                 // -1.0
      F1 = MAX(F1, F2);
      R2 = 0x3f800000;                  // 1.0
      F1 = MIN(F1, F2);
      R2 = DM(-30, I5);
      F1 = F2 * F1;
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(0, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x26);                   // -> wr_ufsc_loop_205.
      R0 = DM(-30, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x20);                   // -> wr_ufsc_else_206.
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_207.;
wr_ufsc_loop_207.:
      R0 = DM(-64, I4);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP (PC, 0x7);                   // -> wr_ufsc_else_208.
      R0 = 0x1;
      DM(-6, I5) = R0;
.GLOBAL wr_ufsc_else_208.;
wr_ufsc_else_208.:
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x11);                   // -> wr_ufsc_loop_207.
.GLOBAL wr_ufsc_else_206.;
wr_ufsc_else_206.:
      JUMP (PC, 0x41);                         // -> wr_ufsc_fi_209.
.GLOBAL wr_ufsc_else_204.;
wr_ufsc_else_204.:
      R0 = DM(-14, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x1a);                   // -> wr_ufsc_else_210.
      R0 = DM(-30, I5);
      R1 = DM(94, I2);
      F0 = F0 * F1;
      I12 = 0x829fa6;                        // return address - 1: wr_ufsc_ret_211. - 1
      JUMP (PC, 0x3ef9);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_211.;
wr_ufsc_ret_211.:
      R1 = DM(-0x6fff075c);
      F0 = F1 * F0;
      DM(-0x6fff075c) = R0;
      JUMP (PC, 0x22);                         // -> wr_ufsc_fi_212.
.GLOBAL wr_ufsc_else_210.;
wr_ufsc_else_210.:
      R0 = DM(-14, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x1a);                   // -> wr_ufsc_else_213.
      R0 = DM(-30, I5);
      R1 = 0x41f00000;                  // 30.0
      F0 = F0 * F1;
      R1 = DM(94, I2);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(-0x6fff0760);
      F0 = F1 * F0;
      DM(-0x6fff0760) = R0;
.GLOBAL wr_ufsc_else_213.;
wr_ufsc_else_213.:
.GLOBAL wr_ufsc_fi_212.;
wr_ufsc_fi_212.:
.GLOBAL wr_ufsc_fi_209.;
wr_ufsc_fi_209.:
.GLOBAL wr_ufsc_fi_203.;
wr_ufsc_fi_203.:
      R0 = DM(-42, I5);
      R1 = DM(22, I2);
      F0 = F0 * F1;
      R1 = DM(-0x6fff075c);
      F0 = F0 * F1;
      DM(-23, I5) = R0;
      R0 = DM(-0x6fff0760);
      DM(-9, I5) = R0;
      R0 = DM(-0x6fff077c);
      R1 = 0x3f3ae148;                  // 0.7300000190734863
      F0 = F0 * F1;
      DM(-22, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0x54c;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I0 = R13;
      I12 = 0x829ff9;                        // return address - 1: wr_ufsc_rret_214. - 1
      JUMP (PC, 0x17c1);                         // -> wr_ufsc_rt_coeffs.
.GLOBAL wr_ufsc_rret_214.;
wr_ufsc_rret_214.:
      R0 = -0x6efffd94;
      DM(21, I5) = R0;
      R0 = -0x6efffe14;
      DM(-32, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0x54c;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I0 = R13;
      I12 = 0x82a013;                        // return address - 1: wr_ufsc_rret_215. - 1
      JUMP (PC, 0x1e10);                         // -> wr_ufsc_rt_run_body.
.GLOBAL wr_ufsc_rret_215.;
wr_ufsc_rret_215.:
      R0 = DM(-14, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x7b);                   // -> wr_ufsc_else_216.
      R0 = DM(-30, I5);
      R1 = 0x3b03126f;                  // 0.0020000000949949026
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(-63, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-63, I5);
      F0 = F0 - F1;
      DM(-63, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0x15c;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I0 = R13;
      R0 = DM(1, I0);
      R1 = 0x1;
      R0 = MAX(R0, R1);
      R1 = 0x18;
      R0 = MIN(R0, R1);
      DM(-52, I5) = R0;
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
.GLOBAL wr_ufsc_vloop_217.;
wr_ufsc_vloop_217.:
      R12 = DM(-60, I5);
      I3 = R12;
      R12 = DM(-62, I5);
      I4 = R12;
      R0 = DM(-63, I5);
      R1 = DM(4, I3);
      F0 = F0 * F1;
      DM(-57, I5) = R0;
      R0 = DM(4, I3);
      R1 = DM(-57, I5);
      F0 = F0 - F1;
      DM(4, I3) = R0;
      R0 = DM(5, I3);
      R1 = DM(-57, I5);
      F0 = F0 - F1;
      DM(5, I3) = R0;
      R13 = DM(-60, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = DM(-62, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-62, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-52, I5);
      R0 = R0 - R12;
      DM(-52, I5) = R0;
      IF NE JUMP (PC, -0x3a);                   // -> wr_ufsc_vloop_217.
.GLOBAL wr_ufsc_else_216.;
wr_ufsc_else_216.:
      R0 = R0 - R0;                     // 0
      DM(-48, I5) = R0;
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_218.;
wr_ufsc_loop_218.:
      R0 = DM(-48, I5);
      R0 = LSHIFT R0 BY 2;
      R12 = DM(-56, I5);
      R1 = R12 + R0;
      I3 = R1;
      R0 = DM(-32, I4);
      DM(55, I3) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-48, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-48, I5) = R0;
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x1d);                   // -> wr_ufsc_loop_218.
.GLOBAL wr_ufsc_else_192.;
wr_ufsc_else_192.:
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_219.;
wr_ufsc_loop_219.:
      R0 = DM(-64, I4);
      R1 = DM(-32, I4);
      F0 = F0 + F1;
      DM(32, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0xd);                   // -> wr_ufsc_loop_219.
      R0 = DM(-0x6fff0770);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x1d);                   // -> wr_ufsc_else_220.
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_221.;
wr_ufsc_loop_221.:
      R0 = DM(32, I4);
      R1 = DM(64, I4);
      F0 = F0 + F1;
      DM(32, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0xe);                   // -> wr_ufsc_loop_221.
.GLOBAL wr_ufsc_else_220.;
wr_ufsc_else_220.:
      R13 = DM(-56, I5);
      R12 = 0x15c;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I0 = R13;
      R0 = DM(1, I0);
      R1 = 0x1;
      R0 = MAX(R0, R1);
      R1 = 0x18;
      R0 = MIN(R0, R1);
      DM(-52, I5) = R0;
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
.GLOBAL wr_ufsc_vloop_222.;
wr_ufsc_vloop_222.:
      R12 = DM(-60, I5);
      I3 = R12;
      R12 = DM(-62, I5);
      I4 = R12;
      R0 = DM(4, I3);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x2edbe6ff;                  // 1.000000013351432e-10
      COMP(F0, F1);
      IF GE JUMP (PC, 0x15);                   // -> wr_ufsc_else_223.
      R0 = DM(5, I3);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x2edbe6ff;                  // 1.000000013351432e-10
      COMP(F0, F1);
      IF GE JUMP (PC, 0x8);                   // -> wr_ufsc_else_224.
      R0 = R0 - R0;                     // 0.0
      DM(4, I3) = R0;
      DM(5, I3) = R0;
.GLOBAL wr_ufsc_else_224.;
wr_ufsc_else_224.:
.GLOBAL wr_ufsc_else_223.;
wr_ufsc_else_223.:
      R13 = DM(-60, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = DM(-62, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-62, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-52, I5);
      R0 = R0 - R12;
      DM(-52, I5) = R0;
      IF NE JUMP (PC, -0x44);                   // -> wr_ufsc_vloop_222.
      R0 = DM(24, I2);
      R1 = 0x9;
      COMP(R0, R1);
      IF EQ JUMP (PC, 0x70);                   // -> wr_ufsc_else_225.
      R13 = DM(-56, I5);
      R12 = 0x54c;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I0 = R13;
      R0 = DM(1, I0);
      R1 = 0x1;
      R0 = MAX(R0, R1);
      R1 = 0x18;
      R0 = MIN(R0, R1);
      DM(-52, I5) = R0;
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
.GLOBAL wr_ufsc_vloop_226.;
wr_ufsc_vloop_226.:
      R12 = DM(-60, I5);
      I3 = R12;
      R12 = DM(-62, I5);
      I4 = R12;
      R0 = DM(4, I3);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x2edbe6ff;                  // 1.000000013351432e-10
      COMP(F0, F1);
      IF GE JUMP (PC, 0x15);                   // -> wr_ufsc_else_227.
      R0 = DM(5, I3);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x2edbe6ff;                  // 1.000000013351432e-10
      COMP(F0, F1);
      IF GE JUMP (PC, 0x8);                   // -> wr_ufsc_else_228.
      R0 = R0 - R0;                     // 0.0
      DM(4, I3) = R0;
      DM(5, I3) = R0;
.GLOBAL wr_ufsc_else_228.;
wr_ufsc_else_228.:
.GLOBAL wr_ufsc_else_227.;
wr_ufsc_else_227.:
      R13 = DM(-60, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = DM(-62, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-62, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-52, I5);
      R0 = R0 - R12;
      DM(-52, I5) = R0;
      IF NE JUMP (PC, -0x44);                   // -> wr_ufsc_vloop_226.
.GLOBAL wr_ufsc_else_225.;
wr_ufsc_else_225.:
      R0 = DM(592, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x3f);                   // -> wr_ufsc_else_229.
      R0 = DM(618, I2);
      I12 = 0x82a1eb;                        // return address - 1: wr_ufsc_ret_230. - 1
      JUMP (PC, 0x3ca1);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_230.;
wr_ufsc_ret_230.:
      DM(618, I2) = R0;
      R0 = DM(619, I2);
      I12 = 0x82a1f7;                        // return address - 1: wr_ufsc_ret_231. - 1
      JUMP (PC, 0x3c95);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_231.;
wr_ufsc_ret_231.:
      DM(619, I2) = R0;
      R0 = DM(591, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x12);                   // -> wr_ufsc_else_232.
      R0 = DM(621, I2);
      I12 = 0x82a20c;                        // return address - 1: wr_ufsc_ret_233. - 1
      JUMP (PC, 0x3c80);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_233.;
wr_ufsc_ret_233.:
      DM(621, I2) = R0;
      JUMP (PC, 0xf);                         // -> wr_ufsc_fi_234.
.GLOBAL wr_ufsc_else_232.;
wr_ufsc_else_232.:
      R0 = DM(622, I2);
      I12 = 0x82a21b;                        // return address - 1: wr_ufsc_ret_235. - 1
      JUMP (PC, 0x3c71);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_235.;
wr_ufsc_ret_235.:
      DM(622, I2) = R0;
.GLOBAL wr_ufsc_fi_234.;
wr_ufsc_fi_234.:
.GLOBAL wr_ufsc_else_229.;
wr_ufsc_else_229.:
      R0 = DM(706, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x3f);                   // -> wr_ufsc_else_236.
      R0 = DM(732, I2);
      I12 = 0x82a22e;                        // return address - 1: wr_ufsc_ret_237. - 1
      JUMP (PC, 0x3c5e);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_237.;
wr_ufsc_ret_237.:
      DM(732, I2) = R0;
      R0 = DM(733, I2);
      I12 = 0x82a23a;                        // return address - 1: wr_ufsc_ret_238. - 1
      JUMP (PC, 0x3c52);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_238.;
wr_ufsc_ret_238.:
      DM(733, I2) = R0;
      R0 = DM(705, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x12);                   // -> wr_ufsc_else_239.
      R0 = DM(735, I2);
      I12 = 0x82a24f;                        // return address - 1: wr_ufsc_ret_240. - 1
      JUMP (PC, 0x3c3d);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_240.;
wr_ufsc_ret_240.:
      DM(735, I2) = R0;
      JUMP (PC, 0xf);                         // -> wr_ufsc_fi_241.
.GLOBAL wr_ufsc_else_239.;
wr_ufsc_else_239.:
      R0 = DM(736, I2);
      I12 = 0x82a25e;                        // return address - 1: wr_ufsc_ret_242. - 1
      JUMP (PC, 0x3c2e);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_242.;
wr_ufsc_ret_242.:
      DM(736, I2) = R0;
.GLOBAL wr_ufsc_fi_241.;
wr_ufsc_fi_241.:
.GLOBAL wr_ufsc_else_236.;
wr_ufsc_else_236.:
      R0 = R0 - R0;                     // 0
      DM(-0x6fff0704) = R0;
      R0 = DM(-0x6fff0710);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x2a0);                   // -> wr_ufsc_else_243.
      R0 = DM(25, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x155);                   // -> wr_ufsc_else_244.
      R0 = DM(820, I2);
      R1 = DM(821, I2);
      COMP(R0, R1);
      IF LT JUMP (PC, 0x148);                   // -> wr_ufsc_else_245.
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x141);                   // -> wr_ufsc_else_246.
      R0 = -0x6efffd14;
      I1 = R0;
      R5 = DM(I1, M6);
      R6 = 0x7fffffff;
      R5 = R5 AND R6;
      R10 = 0x1f;
.GLOBAL wr_ufsc_loop_247.;
wr_ufsc_loop_247.:
      R7 = DM(I1, M6);
      R7 = R7 AND R6;
      F5 = MAX(F5, F7);
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x5);                   // -> wr_ufsc_loop_247.
      DM(-43, I5) = R5;
      R0 = DM(-43, I5);
      R1 = 0x3727c5ac;                  // 9.999999747378752e-06
      COMP(F0, F1);
      IF GE JUMP (PC, 0x122);                   // -> wr_ufsc_else_248.
      R13 = DM(-56, I5);
      R12 = 0x15c;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I0 = R13;
      R0 = R0 - R0;                     // 0.0
      DM(234, I5) = R0;
      DM(233, I5) = R0;
      R0 = DM(1, I0);
      R1 = 0x1;
      R0 = MAX(R0, R1);
      R1 = 0x18;
      R0 = MIN(R0, R1);
      DM(-52, I5) = R0;
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
.GLOBAL wr_ufsc_vloop_249.;
wr_ufsc_vloop_249.:
      R12 = DM(-60, I5);
      I3 = R12;
      R12 = DM(-62, I5);
      I4 = R12;
      R0 = DM(4, I3);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(233, I5);
      F0 = MAX(F1, F0);
      DM(233, I5) = R0;
      R0 = DM(4, I3);
      R1 = DM(5, I3);
      F0 = F0 - F1;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(234, I5);
      F0 = MAX(F1, F0);
      DM(234, I5) = R0;
      R13 = DM(-60, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = DM(-62, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-62, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-52, I5);
      R0 = R0 - R12;
      DM(-52, I5) = R0;
      IF NE JUMP (PC, -0x44);                   // -> wr_ufsc_vloop_249.
      R0 = DM(233, I5);
      R1 = DM(234, I5);
      F0 = F0 + F1;
      DM(233, I5) = R0;
      R1 = 0x3727c5ac;                  // 9.999999747378752e-06
      COMP(F0, F1);
      IF GE JUMP (PC, 0x9d);                   // -> wr_ufsc_else_250.
      R0 = DM(24, I2);
      R1 = 0x9;
      COMP(R0, R1);
      IF EQ JUMP (PC, 0x90);                   // -> wr_ufsc_else_251.
      R13 = DM(-56, I5);
      R12 = 0x54c;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I0 = R13;
      R0 = R0 - R0;                     // 0.0
      DM(234, I5) = R0;
      DM(233, I5) = R0;
      R0 = DM(1, I0);
      R1 = 0x1;
      R0 = MAX(R0, R1);
      R1 = 0x18;
      R0 = MIN(R0, R1);
      DM(-52, I5) = R0;
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
.GLOBAL wr_ufsc_vloop_252.;
wr_ufsc_vloop_252.:
      R12 = DM(-60, I5);
      I3 = R12;
      R12 = DM(-62, I5);
      I4 = R12;
      R0 = DM(4, I3);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(233, I5);
      F0 = MAX(F1, F0);
      DM(233, I5) = R0;
      R0 = DM(4, I3);
      R1 = DM(5, I3);
      F0 = F0 - F1;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(234, I5);
      F0 = MAX(F1, F0);
      DM(234, I5) = R0;
      R13 = DM(-60, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = DM(-62, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-62, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-52, I5);
      R0 = R0 - R12;
      DM(-52, I5) = R0;
      IF NE JUMP (PC, -0x44);                   // -> wr_ufsc_vloop_252.
      R0 = DM(233, I5);
      R1 = DM(234, I5);
      F0 = F0 + F1;
      DM(233, I5) = R0;
      R1 = 0x3727c5ac;                  // 9.999999747378752e-06
      COMP(F0, F1);
      IF GE JUMP (PC, 0x8);                   // -> wr_ufsc_else_253.
      R0 = 0x1;
      DM(-0x6fff0704) = R0;
.GLOBAL wr_ufsc_else_253.;
wr_ufsc_else_253.:
      JUMP (PC, 0x8);                         // -> wr_ufsc_fi_254.
.GLOBAL wr_ufsc_else_251.;
wr_ufsc_else_251.:
      R0 = 0x1;
      DM(-0x6fff0704) = R0;
.GLOBAL wr_ufsc_fi_254.;
wr_ufsc_fi_254.:
.GLOBAL wr_ufsc_else_250.;
wr_ufsc_else_250.:
.GLOBAL wr_ufsc_else_248.;
wr_ufsc_else_248.:
.GLOBAL wr_ufsc_else_246.;
wr_ufsc_else_246.:
.GLOBAL wr_ufsc_else_245.;
wr_ufsc_else_245.:
      JUMP (PC, 0x148);                         // -> wr_ufsc_fi_255.
.GLOBAL wr_ufsc_else_244.;
wr_ufsc_else_244.:
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x141);                   // -> wr_ufsc_else_256.
      R0 = -0x6efffd14;
      I1 = R0;
      R5 = DM(I1, M6);
      R6 = 0x7fffffff;
      R5 = R5 AND R6;
      R10 = 0x1f;
.GLOBAL wr_ufsc_loop_257.;
wr_ufsc_loop_257.:
      R7 = DM(I1, M6);
      R7 = R7 AND R6;
      F5 = MAX(F5, F7);
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x5);                   // -> wr_ufsc_loop_257.
      DM(-43, I5) = R5;
      R0 = DM(-43, I5);
      R1 = 0x3727c5ac;                  // 9.999999747378752e-06
      COMP(F0, F1);
      IF GE JUMP (PC, 0x122);                   // -> wr_ufsc_else_258.
      R13 = DM(-56, I5);
      R12 = 0x15c;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I0 = R13;
      R0 = R0 - R0;                     // 0.0
      DM(234, I5) = R0;
      DM(233, I5) = R0;
      R0 = DM(1, I0);
      R1 = 0x1;
      R0 = MAX(R0, R1);
      R1 = 0x18;
      R0 = MIN(R0, R1);
      DM(-52, I5) = R0;
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
.GLOBAL wr_ufsc_vloop_259.;
wr_ufsc_vloop_259.:
      R12 = DM(-60, I5);
      I3 = R12;
      R12 = DM(-62, I5);
      I4 = R12;
      R0 = DM(4, I3);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(233, I5);
      F0 = MAX(F1, F0);
      DM(233, I5) = R0;
      R0 = DM(4, I3);
      R1 = DM(5, I3);
      F0 = F0 - F1;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(234, I5);
      F0 = MAX(F1, F0);
      DM(234, I5) = R0;
      R13 = DM(-60, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = DM(-62, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-62, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-52, I5);
      R0 = R0 - R12;
      DM(-52, I5) = R0;
      IF NE JUMP (PC, -0x44);                   // -> wr_ufsc_vloop_259.
      R0 = DM(233, I5);
      R1 = DM(234, I5);
      F0 = F0 + F1;
      DM(233, I5) = R0;
      R1 = 0x3727c5ac;                  // 9.999999747378752e-06
      COMP(F0, F1);
      IF GE JUMP (PC, 0x9d);                   // -> wr_ufsc_else_260.
      R0 = DM(24, I2);
      R1 = 0x9;
      COMP(R0, R1);
      IF EQ JUMP (PC, 0x90);                   // -> wr_ufsc_else_261.
      R13 = DM(-56, I5);
      R12 = 0x54c;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I0 = R13;
      R0 = R0 - R0;                     // 0.0
      DM(234, I5) = R0;
      DM(233, I5) = R0;
      R0 = DM(1, I0);
      R1 = 0x1;
      R0 = MAX(R0, R1);
      R1 = 0x18;
      R0 = MIN(R0, R1);
      DM(-52, I5) = R0;
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
.GLOBAL wr_ufsc_vloop_262.;
wr_ufsc_vloop_262.:
      R12 = DM(-60, I5);
      I3 = R12;
      R12 = DM(-62, I5);
      I4 = R12;
      R0 = DM(4, I3);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(233, I5);
      F0 = MAX(F1, F0);
      DM(233, I5) = R0;
      R0 = DM(4, I3);
      R1 = DM(5, I3);
      F0 = F0 - F1;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(234, I5);
      F0 = MAX(F1, F0);
      DM(234, I5) = R0;
      R13 = DM(-60, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = DM(-62, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-62, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-52, I5);
      R0 = R0 - R12;
      DM(-52, I5) = R0;
      IF NE JUMP (PC, -0x44);                   // -> wr_ufsc_vloop_262.
      R0 = DM(233, I5);
      R1 = DM(234, I5);
      F0 = F0 + F1;
      DM(233, I5) = R0;
      R1 = 0x3727c5ac;                  // 9.999999747378752e-06
      COMP(F0, F1);
      IF GE JUMP (PC, 0x8);                   // -> wr_ufsc_else_263.
      R0 = 0x1;
      DM(-0x6fff0704) = R0;
.GLOBAL wr_ufsc_else_263.;
wr_ufsc_else_263.:
      JUMP (PC, 0x8);                         // -> wr_ufsc_fi_264.
.GLOBAL wr_ufsc_else_261.;
wr_ufsc_else_261.:
      R0 = 0x1;
      DM(-0x6fff0704) = R0;
.GLOBAL wr_ufsc_fi_264.;
wr_ufsc_fi_264.:
.GLOBAL wr_ufsc_else_260.;
wr_ufsc_else_260.:
.GLOBAL wr_ufsc_else_258.;
wr_ufsc_else_258.:
.GLOBAL wr_ufsc_else_256.;
wr_ufsc_else_256.:
.GLOBAL wr_ufsc_fi_255.;
wr_ufsc_fi_255.:
.GLOBAL wr_ufsc_else_243.;
wr_ufsc_else_243.:
      R0 = DM(25, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x13);                   // -> wr_ufsc_else_265.
      R0 = DM(820, I2);
      R1 = DM(821, I2);
      COMP(R0, R1);
      IF GE JUMP (PC, 0x9);                   // -> wr_ufsc_else_266.
      I12 = 0x82a51f;                        // return address - 1: wr_ufsc_rret_267. - 1
      JUMP (PC, 0x1b50);                         // -> wr_ufsc_rt_click.
.GLOBAL wr_ufsc_rret_267.;
wr_ufsc_rret_267.:
.GLOBAL wr_ufsc_else_266.;
wr_ufsc_else_266.:
.GLOBAL wr_ufsc_else_265.;
wr_ufsc_else_265.:
      R0 = DM(14, I2);
      DM(-26, I5) = R0;
      R0 = DM(15, I2);
      DM(-36, I5) = R0;
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_268.;
wr_ufsc_loop_268.:
      R0 = DM(32, I4);
      R1 = DM(-26, I5);
      F0 = F0 - F1;
      R1 = 0x3f7f54a7;                  // 0.9973854422569275
      R2 = DM(-36, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(-36, I5) = R0;
      R0 = DM(32, I4);
      DM(-26, I5) = R0;
      R0 = DM(-36, I5);
      DM(32, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x1c);                   // -> wr_ufsc_loop_268.
      R0 = DM(-26, I5);
      DM(14, I2) = R0;
      R0 = DM(-36, I5);
      DM(15, I2) = R0;
      I12 = 0x82a55d;                        // return address - 1: wr_ufsc_ret_269. - 1
      JUMP (PC, 0x392f);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_269.;
wr_ufsc_ret_269.:
      DM(15, I2) = R0;
      R0 = -0x6efffd14;
      I1 = R0;
      R5 = DM(I1, M6);
      R6 = 0x7fffffff;
      R5 = R5 AND R6;
      R10 = 0x1f;
.GLOBAL wr_ufsc_loop_270.;
wr_ufsc_loop_270.:
      R7 = DM(I1, M6);
      R7 = R7 AND R6;
      F5 = MAX(F5, F7);
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x5);                   // -> wr_ufsc_loop_270.
      DM(-43, I5) = R5;
      R0 = DM(-43, I5);
      R1 = DM(16, I2);
      COMP(F0, F1);
      IF LE JUMP (PC, 0xa);                   // -> wr_ufsc_else_271.
      R0 = DM(-43, I5);
      DM(16, I2) = R0;
      JUMP (PC, 0xb);                         // -> wr_ufsc_fi_272.
.GLOBAL wr_ufsc_else_271.;
wr_ufsc_else_271.:
      R0 = DM(16, I2);
      R1 = 0x3f7e94ec;                  // 0.994459867477417
      F0 = F0 * F1;
      DM(16, I2) = R0;
.GLOBAL wr_ufsc_fi_272.;
wr_ufsc_fi_272.:
      R0 = DM(16, I2);
      R1 = 0x3f333333;                  // 0.699999988079071
      COMP(F0, F1);
      IF LE JUMP (PC, 0x2b);                   // -> wr_ufsc_else_273.
      R0 = DM(16, I2);
      I12 = 0x82a59d;                        // return address - 1: wr_ufsc_ret_274. - 1
      JUMP (PC, 0x39e5);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_274.;
wr_ufsc_ret_274.:
      R1 = 0x3f333333;                  // 0.699999988079071
      F0 = F1 * F0;
      DM(-63, I5) = R0;
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_275.;
wr_ufsc_loop_275.:
      R0 = DM(32, I4);
      R1 = DM(-63, I5);
      F0 = F0 * F1;
      DM(32, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0xd);                   // -> wr_ufsc_loop_275.
.GLOBAL wr_ufsc_else_273.;
wr_ufsc_else_273.:
      I12 = 0x82a5c3;                        // return address - 1: wr_ufsc_rret_276. - 1
      JUMP (PC, 0x1c1c);                         // -> wr_ufsc_rt_post.
.GLOBAL wr_ufsc_rret_276.;
wr_ufsc_rret_276.:
      R0 = DM(31, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x3e);                   // -> wr_ufsc_else_277.
      R0 = DM(32, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x38);                   // -> wr_ufsc_else_278.
      R0 = DM(33, I2);
      DM(-49, I5) = R0;
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_279.;
wr_ufsc_loop_279.:
      R0 = DM(-49, I5);
      R1 = 0x3f7fe092;                  // 0.9995204210281372
      F0 = F0 * F1;
      DM(-49, I5) = R0;
      R0 = DM(32, I4);
      R1 = DM(-49, I5);
      F0 = F0 * F1;
      DM(32, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x15);                   // -> wr_ufsc_loop_279.
      R0 = DM(-49, I5);
      DM(33, I2) = R0;
      R1 = 0x38d1b717;                  // 9.999999747378752e-05
      COMP(F0, F1);
      IF GE JUMP (PC, 0x8);                   // -> wr_ufsc_else_280.
      R0 = 0x1;
      DM(-0x6fff0704) = R0;
.GLOBAL wr_ufsc_else_280.;
wr_ufsc_else_280.:
.GLOBAL wr_ufsc_else_278.;
wr_ufsc_else_278.:
.GLOBAL wr_ufsc_else_277.;
wr_ufsc_else_277.:
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x3f);                   // -> wr_ufsc_else_281.
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_282.;
wr_ufsc_loop_282.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(96, I4);
      F0 = F0 - F1;
      R1 = DM(971, I2);
      F0 = F1 * F0;
      DM(32, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x14);                   // -> wr_ufsc_loop_282.
      R8 = DM(973, I2);
      R12 = 0x1;
      R8 = R12 + R8;
      DM(973, I2) = R8;
      R0 = DM(973, I2);
      R1 = 0x40000000;
      COMP(R0, R1);
      IF LT JUMP (PC, 0x8);                   // -> wr_ufsc_else_283.
      R0 = 0x1;
      DM(-0x6fff0704) = R0;
.GLOBAL wr_ufsc_else_283.;
wr_ufsc_else_283.:
      JUMP (PC, 0x7);                         // -> wr_ufsc_fi_284.
.GLOBAL wr_ufsc_else_281.;
wr_ufsc_else_281.:
      R0 = R0 - R0;                     // 0
      DM(973, I2) = R0;
.GLOBAL wr_ufsc_fi_284.;
wr_ufsc_fi_284.:
      R0 = DM(154, I5);
      DM(971, I2) = R0;
      R8 = DM(7, I2);
      R12 = 0x1;
      R8 = R12 + R8;
      DM(7, I2) = R8;
      R0 = R0 - R0;                     // 0
      DM(-44, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0x15c;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I0 = R13;
      R0 = DM(1, I0);
      R1 = 0x1;
      R0 = MAX(R0, R1);
      R1 = 0x18;
      R0 = MIN(R0, R1);
      DM(-52, I5) = R0;
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
.GLOBAL wr_ufsc_vloop_285.;
wr_ufsc_vloop_285.:
      R12 = DM(-60, I5);
      I3 = R12;
      R12 = DM(-62, I5);
      I4 = R12;
      R0 = DM(4, I3);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(-44, I5);
      R1 = MAX(R1, R0);
      DM(-44, I5) = R1;
      R0 = DM(5, I3);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(-44, I5);
      R1 = MAX(R1, R0);
      DM(-44, I5) = R1;
      R13 = DM(-60, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = DM(-62, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-62, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-52, I5);
      R0 = R0 - R12;
      DM(-52, I5) = R0;
      IF NE JUMP (PC, -0x3d);                   // -> wr_ufsc_vloop_285.
      R0 = DM(24, I2);
      R1 = 0x9;
      COMP(R0, R1);
      IF EQ JUMP (PC, 0x69);                   // -> wr_ufsc_else_286.
      R13 = DM(-56, I5);
      R12 = 0x54c;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I0 = R13;
      R0 = DM(1, I0);
      R1 = 0x1;
      R0 = MAX(R0, R1);
      R1 = 0x18;
      R0 = MIN(R0, R1);
      DM(-52, I5) = R0;
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
.GLOBAL wr_ufsc_vloop_287.;
wr_ufsc_vloop_287.:
      R12 = DM(-60, I5);
      I3 = R12;
      R12 = DM(-62, I5);
      I4 = R12;
      R0 = DM(4, I3);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(-44, I5);
      R1 = MAX(R1, R0);
      DM(-44, I5) = R1;
      R0 = DM(5, I3);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(-44, I5);
      R1 = MAX(R1, R0);
      DM(-44, I5) = R1;
      R13 = DM(-60, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = DM(-62, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-62, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-52, I5);
      R0 = R0 - R12;
      DM(-52, I5) = R0;
      IF NE JUMP (PC, -0x3d);                   // -> wr_ufsc_vloop_287.
.GLOBAL wr_ufsc_else_286.;
wr_ufsc_else_286.:
      R0 = R0 - R0;                     // 0
      DM(-47, I5) = R0;
      R0 = DM(-44, I5);
      R1 = 0x447a0000;
      COMP(R0, R1);
      IF LE JUMP (PC, 0xef);                   // -> wr_ufsc_else_288.
      R0 = DM(-44, I5);
      R1 = 0x7f800000;
      COMP(R0, R1);
      IF GE JUMP (PC, 0xd9);                   // -> wr_ufsc_else_289.
      R0 = DM(-44, I5);
      I12 = 0x82a74d;                        // return address - 1: wr_ufsc_ret_290. - 1
      JUMP (PC, 0x3835);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_290.;
wr_ufsc_ret_290.:
      R1 = 0x447a0000;                  // 1000.0
      F0 = F1 * F0;
      DM(-49, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0x15c;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I0 = R13;
      R0 = DM(1, I0);
      R1 = 0x1;
      R0 = MAX(R0, R1);
      R1 = 0x18;
      R0 = MIN(R0, R1);
      DM(-52, I5) = R0;
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
.GLOBAL wr_ufsc_vloop_291.;
wr_ufsc_vloop_291.:
      R12 = DM(-60, I5);
      I3 = R12;
      R12 = DM(-62, I5);
      I4 = R12;
      R0 = DM(4, I3);
      R1 = DM(-49, I5);
      F0 = F0 * F1;
      DM(4, I3) = R0;
      R0 = DM(5, I3);
      R1 = DM(-49, I5);
      F0 = F0 * F1;
      DM(5, I3) = R0;
      R13 = DM(-60, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = DM(-62, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-62, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-52, I5);
      R0 = R0 - R12;
      DM(-52, I5) = R0;
      IF NE JUMP (PC, -0x33);                   // -> wr_ufsc_vloop_291.
      R0 = DM(24, I2);
      R1 = 0x9;
      COMP(R0, R1);
      IF EQ JUMP (PC, 0x5f);                   // -> wr_ufsc_else_292.
      R13 = DM(-56, I5);
      R12 = 0x54c;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      I0 = R13;
      R0 = DM(1, I0);
      R1 = 0x1;
      R0 = MAX(R0, R1);
      R1 = 0x18;
      R0 = MIN(R0, R1);
      DM(-52, I5) = R0;
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
.GLOBAL wr_ufsc_vloop_293.;
wr_ufsc_vloop_293.:
      R12 = DM(-60, I5);
      I3 = R12;
      R12 = DM(-62, I5);
      I4 = R12;
      R0 = DM(4, I3);
      R1 = DM(-49, I5);
      F0 = F0 * F1;
      DM(4, I3) = R0;
      R0 = DM(5, I3);
      R1 = DM(-49, I5);
      F0 = F0 * F1;
      DM(5, I3) = R0;
      R13 = DM(-60, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = DM(-62, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-62, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-52, I5);
      R0 = R0 - R12;
      DM(-52, I5) = R0;
      IF NE JUMP (PC, -0x33);                   // -> wr_ufsc_vloop_293.
.GLOBAL wr_ufsc_else_292.;
wr_ufsc_else_292.:
      R0 = 0x1;
      DM(31, I2) = R0;
      JUMP (PC, 0x10);                         // -> wr_ufsc_fi_294.
.GLOBAL wr_ufsc_else_289.;
wr_ufsc_else_289.:
      R0 = DM(-44, I5);
      R1 = 0x461c4000;
      COMP(R0, R1);
      IF LT JUMP (PC, 0x7);                   // -> wr_ufsc_else_295.
      R0 = 0x1;
      DM(-47, I5) = R0;
.GLOBAL wr_ufsc_else_295.;
wr_ufsc_else_295.:
.GLOBAL wr_ufsc_fi_294.;
wr_ufsc_fi_294.:
.GLOBAL wr_ufsc_else_288.;
wr_ufsc_else_288.:
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_296.;
wr_ufsc_loop_296.:
      R0 = DM(32, I4);
      R0 = LSHIFT R0 BY -23;
      R1 = 0xff;
      R0 = R0 AND R1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x7);                   // -> wr_ufsc_else_297.
      R0 = 0x1;
      DM(-47, I5) = R0;
.GLOBAL wr_ufsc_else_297.;
wr_ufsc_else_297.:
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x16);                   // -> wr_ufsc_loop_296.
      R0 = DM(-47, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x2a);                   // -> wr_ufsc_else_298.
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x16);                   // -> wr_ufsc_else_299.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
      R0 = -0x6efffd14;
      I1 = R0;
      R5 = R5 - R5;                     // 0
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_300.;
wr_ufsc_loop_300.:
      DM(I1, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x2);                   // -> wr_ufsc_loop_300.
      JUMP (PC, 0x10);                         // -> wr_ufsc_fi_301.
.GLOBAL wr_ufsc_else_299.;
wr_ufsc_else_299.:
      R0 = -0x6efffd14;
      I1 = R0;
      R5 = R5 - R5;                     // 0
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_302.;
wr_ufsc_loop_302.:
      DM(I1, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x2);                   // -> wr_ufsc_loop_302.
.GLOBAL wr_ufsc_fi_301.;
wr_ufsc_fi_301.:
.GLOBAL wr_ufsc_else_298.;
wr_ufsc_else_298.:
      R0 = DM(-0x6fff0704);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xd);                   // -> wr_ufsc_else_303.
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x6);                   // -> wr_ufsc_else_304.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_ufsc_else_304.;
wr_ufsc_else_304.:
.GLOBAL wr_ufsc_else_303.;
wr_ufsc_else_303.:
      R12 = DM(-0x6efff9b4);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_bctl.;
wr_ufsc_rt_bctl.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff9b0) = R12;
      R0 = DM(-0x6fff07f8);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      R2 = DM(6, I2);
      F1 = F1 * F2;
      R2 = 0x3f000000;                  // 0.5
      F1 = F2 + F1;
      F0 = F0 * F1;
      DM(-20, I5) = R0;
      R0 = DM(-0x6fff07f8);
      F0 = FLOAT R0 BY R12;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(-0x6fff0740) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-20, I5);
      F0 = F0 - F1;
      R1 = 0x3f99999a;                  // 1.2000000476837158
      F0 = F1 * F0;
      DM(-0x6fff074c) = R0;
      R0 = DM(-0x6fff07d4);
      F0 = FLOAT R0 BY R12;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      F0 = F1 * F0;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F1 + F0;
      DM(-8, I5) = R0;
      R0 = DM(-0x6fff07c4);
      R1 = 0x7f;
      R0 = R1 - R0;
      DM(-40, I5) = R0;
      F0 = FLOAT R0 BY R12;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x410a4d3c;                  // 8.643856048583984
      F0 = F0 * F1;
      I12 = 0x82a8f8;                        // return address - 1: wr_ufsc_ret_305. - 1
      JUMP (PC, 0x35a7);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_305.;
wr_ufsc_ret_305.:
      R1 = 0x42055555;                  // 33.33333206176758
      F0 = F1 * F0;
      DM(-16, I5) = R0;
      R0 = DM(-0x6fff07d0);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(-0x6fff073c) = R0;
      R0 = DM(-0x6fff07cc);
      F0 = FLOAT R0 BY R12;
      F0 = F0 * F1;
      R1 = 0x3ef5c28f;                  // 0.47999998927116394
      F0 = F1 * F0;
      R1 = 0x3ca3d70a;                  // 0.019999999552965164
      F0 = F1 + F0;
      DM(-0x6fff077c) = R0;
      R0 = DM(-0x6fff07ec);
      F0 = FLOAT R0 BY R12;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x40e00000;                  // 7.0
      F0 = F0 * F1;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      R2 = DM(6, I2);
      F1 = F1 * F2;
      R2 = 0x3ecccccd;                  // 0.4000000059604645
      F1 = F2 + F1;
      F0 = F0 * F1;
      DM(-0x6fff0738) = R0;
      R0 = DM(-0x6fff07ec);
      F0 = FLOAT R0 BY R12;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(-0x6fff0758) = R0;
      R0 = DM(-0x6fff07f8);
      F0 = FLOAT R0 BY R12;
      F0 = F0 * F1;
      R1 = DM(6, I2);
      F0 = F0 * F1;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F0 * F1;
      DM(-0x6fff0734) = R0;
      R0 = DM(-0x6fff07a8);
      F0 = FLOAT R0 BY R12;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x40c00000;                  // 6.0
      F0 = F0 * F1;
      DM(-0x6fff0730) = R0;
      R0 = DM(-0x6fff07a8);
      F0 = FLOAT R0 BY R12;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(-0x6fff072c) = R0;
      R0 = DM(-0x6fff07c8);
      F0 = FLOAT R0 BY R12;
      F0 = F0 * F1;
      DM(-30, I5) = R0;
      R0 = DM(-0x6fff0790);
      F0 = FLOAT R0 BY R12;
      F0 = F0 * F1;
      DM(-0x6fff0714) = R0;
      R0 = DM(-0x6fff0794);
      R13 = R13 - R13;                  // 0
      R14 = LSHIFT R0 BY 2;
      R13 = R13 + R14;
      R0 = LSHIFT R13 BY -7;
      R12 = 0x3;
      R0 = MIN(R0, R12);
      DM(-14, I5) = R0;
      R0 = DM(-0x6fff078c);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(-2, I5) = R0;
      R0 = DM(-0x6fff07c0);
      F0 = FLOAT R0 BY R12;
      F0 = F0 * F1;
      R1 = 0x3fb33333;                  // 1.399999976158142
      F0 = F0 * F1;
      DM(-0x6fff0728) = R0;
      R0 = DM(-0x6fff07e8);
      F0 = FLOAT R0 BY R12;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3fc90fdb;                  // 1.5707963705062866
      F0 = F0 * F1;
      DM(-63, I5) = R0;
      I12 = 0x82a9c3;                        // return address - 1: wr_ufsc_ret_306. - 1
      JUMP (PC, 0x35de);                         // -> wr_ufsc_sub_cosp.
.GLOBAL wr_ufsc_ret_306.;
wr_ufsc_ret_306.:
      R1 = R1 - R1;                     // 0.0
      F0 = MAX(F0, F1);
      DM(-0x6fff0778) = R0;
      R0 = DM(-63, I5);
      I12 = 0x82a9d1;                        // return address - 1: wr_ufsc_ret_307. - 1
      JUMP (PC, 0x35f4);                         // -> wr_ufsc_sub_sinp.
.GLOBAL wr_ufsc_ret_307.;
wr_ufsc_ret_307.:
      DM(-0x6fff0774) = R0;
      R0 = DM(-0x6fff07e4);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x410f73da;                  // 8.965784072875977
      F0 = F0 * F1;
      I12 = 0x82a9e8;                        // return address - 1: wr_ufsc_ret_308. - 1
      JUMP (PC, 0x34b7);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_308.;
wr_ufsc_ret_308.:
      R1 = 0x3b83126f;                  // 0.004000000189989805
      F0 = F1 * F0;
      DM(-0x6fff076c) = R0;
      R0 = DM(-0x6fff07f4);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(-13, I5) = R0;
      R0 = DM(-0x6fff07f0);
      F0 = FLOAT R0 BY R12;
      F0 = F0 * F1;
      DM(-0x6fff0754) = R0;
      R0 = DM(-0x6fff07b0);
      F0 = FLOAT R0 BY R12;
      F0 = F0 * F1;
      DM(-63, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x1a);                   // -> wr_ufsc_else_309.
      R1 = 0xda24260;                   // 1.0000000031710769e-30
      F1 = MAX(F0, F1);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x82aa21;                        // return address - 1: wr_ufsc_ret_310. - 1
      JUMP (PC, 0x35c5);                         // -> wr_ufsc_sub_rsqrt.
.GLOBAL wr_ufsc_ret_310.;
wr_ufsc_ret_310.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      JUMP (PC, 0x4);                         // -> wr_ufsc_fi_311.
.GLOBAL wr_ufsc_else_309.;
wr_ufsc_else_309.:
      R0 = R0 - R0;                     // 0.0
.GLOBAL wr_ufsc_fi_311.;
wr_ufsc_fi_311.:
      R1 = DM(-63, I5);
      F0 = F1 * F0;
      R1 = 0x40d00000;                  // 6.5
      F0 = F1 * F0;
      R1 = 0x3f000000;                  // 0.5
      F0 = F1 + F0;
      DM(-0x6fff0750) = R0;
      R0 = DM(-0x6fff07b4);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(-0x6fff0724) = R0;
      R0 = DM(-0x6fff0788);
      F0 = FLOAT R0 BY R12;
      F0 = F0 * F1;
      DM(-0x6fff0720) = R0;
      R0 = DM(-0x6fff07ac);
      F0 = FLOAT R0 BY R12;
      F0 = F0 * F1;
      DM(-0x6fff071c) = R0;
      R0 = DM(-0x6fff07a4);
      F0 = FLOAT R0 BY R12;
      F0 = F0 * F1;
      DM(-0x6fff0718) = R0;
      R12 = DM(-0x6efff9b0);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_f0.;
wr_ufsc_rt_f0.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff9ac) = R12;
      R0 = DM(-0x6fff07d8);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3ec00000;                  // 0.375
      F0 = F0 * F1;
      R1 = DM(5, I2);
      F0 = F1 + F0;
      DM(-63, I5) = R0;
      R1 = 0x428a0000;                  // 69.0
      F0 = F0 - F1;
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      DM(-57, I5) = R0;
      I12 = 0x82aa93;                        // return address - 1: wr_ufsc_ret_312. - 1
      JUMP (PC, 0x340c);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_312.;
wr_ufsc_ret_312.:
      R1 = 0x43dc0000;                  // 440.0
      F0 = F1 * F0;
      DM(-42, I5) = R0;
      R0 = DM(-57, I5);
      R1 = 0x410c8073;                  // 8.781359672546387
      F0 = F0 + F1;
      DM(-0x6fff0780) = R0;
      R12 = DM(-0x6efff9ac);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_body_init.;
wr_ufsc_rt_body_init.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff9a8) = R12;
      R0 = DM(-37, I5);
      R1 = R1 - R1;                     // 0
      R0 = MAX(R0, R1);
      R1 = 0x8;
      R0 = MIN(R0, R1);
      DM(0, I0) = R0;
      R12 = R12 - R12;                  // 0
      R0 = MAX(R0, R12);
      R12 = 0x8;
      R0 = MIN(R0, R12);
      R13 = LSHIFT R0 BY 2;
      R0 = R13 + R0;
      R12 = R12 - R12;                  // 0
      R0 = R12 + R0;
      R12 = LSHIFT R0 BY 2;
      R13 = -0x6dfffd80;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(3, I0) = R0;
      R0 = DM(0, I0);
      R12 = R12 - R12;                  // 0
      R0 = MAX(R0, R12);
      R12 = 0x8;
      R0 = MIN(R0, R12);
      R13 = LSHIFT R0 BY 2;
      R0 = R13 + R0;
      R12 = 0x1;
      R0 = R12 + R0;
      R12 = LSHIFT R0 BY 2;
      R13 = -0x6dfffd80;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(2, I0) = R0;
      R0 = DM(0, I0);
      R12 = R12 - R12;                  // 0
      R0 = MAX(R0, R12);
      R12 = 0x8;
      R0 = MIN(R0, R12);
      R13 = LSHIFT R0 BY 2;
      R0 = R13 + R0;
      R12 = 0x3;
      R0 = R12 + R0;
      R12 = LSHIFT R0 BY 2;
      R13 = -0x6dfffd80;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(4, I0) = R0;
      R0 = 0x10;
      DM(1, I0) = R0;
      R0 = 0x41800000;                  // 16.0
      DM(8, I0) = R0;
      R0 = DM(2, I0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP (PC, 0xc);                   // -> wr_ufsc_else_313.
      R0 = 0x18;
      DM(1, I0) = R0;
      R0 = 0x42000000;                  // 32.0
      DM(8, I0) = R0;
.GLOBAL wr_ufsc_else_313.;
wr_ufsc_else_313.:
      R0 = 0x37d9f143;                  // 2.5980762075050734e-05
      R1 = DM(19, I5);
      F0 = F0 * F1;
      DM(5, I0) = R0;
      R0 = 0x3089705f;                  // 9.999999717180685e-10
      DM(6, I0) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(7, I0) = R0;
      R0 = R0 - R0;                     // 0
      DM(9, I0) = R0;
      DM(-39, I5) = R0;
      R0 = DM(0, I0);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x7);                   // -> wr_ufsc_else_314.
      R0 = 0x1;
      DM(-39, I5) = R0;
.GLOBAL wr_ufsc_else_314.;
wr_ufsc_else_314.:
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      I1 = R13;
      R5 = R5 - R5;                     // 0
      R10 = 0xf0;
.GLOBAL wr_ufsc_loop_315.;
wr_ufsc_loop_315.:
      DM(I1, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x2);                   // -> wr_ufsc_loop_315.
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
      R0 = 0x10;
      DM(-46, I5) = R0;
.GLOBAL wr_ufsc_loop_316.;
wr_ufsc_loop_316.:
      R12 = DM(-60, I5);
      I3 = R12;
      R12 = DM(-62, I5);
      I4 = R12;
      R0 = DM(0, I0);
      R0 = LSHIFT R0 BY 4;
      R1 = DM(-61, I5);
      R0 = R0 OR R1;
      DM(-38, I5) = R0;
      I12 = 0x82ab8f;                        // return address - 1: wr_ufsc_ret_317. - 1
      JUMP (PC, 0x3481);                         // -> wr_ufsc_sub_vbi.
.GLOBAL wr_ufsc_ret_317.;
wr_ufsc_ret_317.:
      DM(-63, I5) = R0;
      R0 = DM(-61, I5);
      R12 = LSHIFT R0 BY 2;
      R13 = -0x6dfffdc0;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(-57, I5) = R0;
      R1 = DM(19, I5);
      F0 = F0 * F1;
      DM(-57, I5) = R0;
      R0 = DM(-63, I5);
      R1 = DM(-57, I5);
      F0 = F0 * F1;
      DM(-63, I5) = R0;
      R0 = DM(-61, I5);
      R0 = PASS R0;
      IF NE JUMP (PC, 0xb);                   // -> wr_ufsc_else_318.
      R0 = DM(-63, I5);
      R1 = 0x3e4ccccd;                  // 0.20000000298023224
      F0 = F0 * F1;
      DM(-63, I5) = R0;
.GLOBAL wr_ufsc_else_318.;
wr_ufsc_else_318.:
      R0 = DM(-38, I5);
      R12 = LSHIFT R0 BY 2;
      R13 = -0x6e000000;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(-57, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      R1 = DM(-63, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      R1 = DM(-63, I5);
      F0 = F1 * F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      R1 = DM(-57, I5);
      F0 = F1 + F0;
      DM(0, I3) = R0;
      R13 = DM(-60, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = DM(-62, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-62, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-46, I5);
      R0 = R0 - 1;
      DM(-46, I5) = R0;
      IF NE JUMP (PC, -0x8a);                   // -> wr_ufsc_loop_316.
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
      R0 = 0x10;
      DM(-46, I5) = R0;
.GLOBAL wr_ufsc_loop_319.;
wr_ufsc_loop_319.:
      R12 = DM(-60, I5);
      I3 = R12;
      R12 = DM(-62, I5);
      I4 = R12;
      R0 = DM(0, I0);
      R0 = LSHIFT R0 BY 4;
      R1 = DM(-61, I5);
      R0 = R0 OR R1;
      DM(-38, I5) = R0;
      I12 = 0x82ac30;                        // return address - 1: wr_ufsc_ret_320. - 1
      JUMP (PC, 0x330a);                         // -> wr_ufsc_sub_vgauss.
.GLOBAL wr_ufsc_ret_320.;
wr_ufsc_ret_320.:
      DM(-63, I5) = R0;
      R0 = 0x3dcccccd;                  // 0.10000000149011612
      R1 = DM(19, I5);
      F0 = F0 * F1;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      DM(-57, I5) = R0;
      R0 = DM(-63, I5);
      R1 = DM(-57, I5);
      F0 = F0 * F1;
      I12 = 0x82ac49;                        // return address - 1: wr_ufsc_ret_321. - 1
      JUMP (PC, 0x3256);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_321.;
wr_ufsc_ret_321.:
      DM(1, I3) = R0;
      R0 = DM(-39, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x31);                   // -> wr_ufsc_else_322.
      R0 = DM(-61, I5);
      R0 = PASS R0;
      IF NE JUMP (PC, 0xb);                   // -> wr_ufsc_else_323.
      R0 = DM(1, I3);
      R1 = 0x3da3d70a;                  // 0.07999999821186066
      F0 = F0 * F1;
      DM(1, I3) = R0;
.GLOBAL wr_ufsc_else_323.;
wr_ufsc_else_323.:
      R0 = DM(-61, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xb);                   // -> wr_ufsc_else_324.
      R0 = DM(1, I3);
      R1 = 0x3e3851ec;                  // 0.18000000715255737
      F0 = F0 * F1;
      DM(1, I3) = R0;
.GLOBAL wr_ufsc_else_324.;
wr_ufsc_else_324.:
      R0 = DM(-61, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xb);                   // -> wr_ufsc_else_325.
      R0 = DM(1, I3);
      R1 = 0x3ee66666;                  // 0.44999998807907104
      F0 = F0 * F1;
      DM(1, I3) = R0;
.GLOBAL wr_ufsc_else_325.;
wr_ufsc_else_325.:
.GLOBAL wr_ufsc_else_322.;
wr_ufsc_else_322.:
      R0 = 0x3f800000;                  // 1.0
      DM(3, I3) = R0;
      R13 = DM(-60, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = DM(-62, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-62, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-46, I5);
      R0 = R0 - 1;
      DM(-46, I5) = R0;
      IF NE JUMP (PC, -0x89);                   // -> wr_ufsc_loop_319.
      R0 = DM(2, I0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP (PC, 0x370);                   // -> wr_ufsc_else_326.
      R0 = DM(0, I0);
      R12 = R12 - R12;                  // 0
      R0 = MAX(R0, R12);
      R12 = 0x8;
      R0 = MIN(R0, R12);
      R13 = LSHIFT R0 BY 2;
      R0 = R13 + R0;
      R12 = 0x2;
      R0 = R12 + R0;
      R12 = LSHIFT R0 BY 2;
      R13 = -0x6dfffd80;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(-41, I5) = R0;
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
      R0 = 0x10;
      DM(-46, I5) = R0;
.GLOBAL wr_ufsc_loop_327.;
wr_ufsc_loop_327.:
      R12 = DM(-60, I5);
      I3 = R12;
      R12 = DM(-62, I5);
      I4 = R12;
      R0 = DM(0, I0);
      R0 = LSHIFT R0 BY 4;
      R1 = DM(-61, I5);
      R0 = R0 OR R1;
      DM(-38, I5) = R0;
      I12 = 0x82acf7;                        // return address - 1: wr_ufsc_ret_328. - 1
      JUMP (PC, 0x333c);                         // -> wr_ufsc_sub_vu01.
.GLOBAL wr_ufsc_ret_328.;
wr_ufsc_ret_328.:
      DM(-63, I5) = R0;
      R0 = DM(-38, I5);
      R12 = LSHIFT R0 BY 2;
      R13 = -0x6e000000;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(-57, I5) = R0;
      I12 = 0x82ad0f;                        // return address - 1: wr_ufsc_ret_329. - 1
      JUMP (PC, 0x3190);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_329.;
wr_ufsc_ret_329.:
      DM(-57, I5) = R0;
      R0 = DM(-23, I5);
      R1 = DM(-57, I5);
      F0 = F0 * F1;
      R1 = DM(2, I0);
      F0 = F0 * F1;
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      R2 = DM(-63, I5);
      F1 = F1 * F2;
      R2 = 0x3f19999a;                  // 0.6000000238418579
      F1 = F2 + F1;
      F0 = F0 * F1;
      R1 = DM(-41, I5);
      F0 = MIN(F0, F1);
      DM(-54, I5) = R0;
      R1 = 0x3e19999a;                  // 0.15000000596046448
      F0 = MAX(F0, F1);
      DM(2, I3) = R0;
      R13 = DM(-60, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = DM(-62, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-62, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-46, I5);
      R0 = R0 - 1;
      DM(-46, I5) = R0;
      IF NE JUMP (PC, -0x70);                   // -> wr_ufsc_loop_327.
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
      R0 = 0x10;
      DM(-46, I5) = R0;
.GLOBAL wr_ufsc_loop_330.;
wr_ufsc_loop_330.:
      R12 = DM(-60, I5);
      I3 = R12;
      R12 = DM(-62, I5);
      I4 = R12;
      R0 = DM(0, I0);
      R0 = LSHIFT R0 BY 4;
      R1 = DM(-61, I5);
      R0 = R0 OR R1;
      DM(-38, I5) = R0;
      I12 = 0x82ad7e;                        // return address - 1: wr_ufsc_ret_331. - 1
      JUMP (PC, 0x32b5);                         // -> wr_ufsc_sub_vu01.
.GLOBAL wr_ufsc_ret_331.;
wr_ufsc_ret_331.:
      DM(-63, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      R1 = DM(-63, I5);
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F1 + F0;
      R1 = DM(1, I3);
      F0 = F1 * F0;
      DM(0, I4) = R0;
      R13 = DM(-60, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = DM(-62, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-62, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-46, I5);
      R0 = R0 - 1;
      DM(-46, I5) = R0;
      IF NE JUMP (PC, -0x48);                   // -> wr_ufsc_loop_330.
      R0 = DM(-0x6fff073c);
      R1 = DM(4, I0);
      F0 = F0 + F1;
      R1 = R1 - R1;                     // 0.0
      F0 = MAX(F0, F1);
      R1 = 0x3f800000;                  // 1.0
      F0 = MIN(F0, F1);
      DM(-1, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-1, I5);
      F0 = F0 - F1;
      DM(-28, I5) = R0;
      R1 = DM(-28, I5);
      F0 = F0 * F1;
      R1 = 0x40800000;                  // 4.0
      F0 = F1 * F0;
      R1 = 0x3c75c28f;                  // 0.014999999664723873
      F0 = F0 + F1;
      DM(0, I5) = R0;
      R0 = DM(-28, I5);
      R1 = DM(-28, I5);
      F0 = F0 * F1;
      R1 = DM(-28, I5);
      F0 = F0 * F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F1 * F0;
      R1 = 0x3b03126f;                  // 0.0020000000949949026
      F0 = F0 + F1;
      DM(1, I5) = R0;
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
      R0 = 0x10;
      DM(-46, I5) = R0;
.GLOBAL wr_ufsc_loop_332.;
wr_ufsc_loop_332.:
      R12 = DM(-60, I5);
      I3 = R12;
      R12 = DM(-62, I5);
      I4 = R12;
      R0 = DM(0, I0);
      R0 = LSHIFT R0 BY 4;
      R1 = DM(-61, I5);
      R0 = R0 OR R1;
      DM(-38, I5) = R0;
      R0 = DM(-8, I5);
      R1 = DM(0, I3);
      F0 = F0 * F1;
      DM(-33, I5) = R0;
      I12 = 0x82ae1d;                        // return address - 1: wr_ufsc_ret_333. - 1
      JUMP (PC, 0x3082);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_333.;
wr_ufsc_ret_333.:
      DM(-25, I5) = R0;
      R1 = DM(-23, I5);
      F0 = F0 * F1;
      R1 = 0x41700000;                  // 15.0
      F0 = MAX(F0, F1);
      R1 = 0x46a8c000;                  // 21600.0
      F0 = MIN(F0, F1);
      DM(-35, I5) = R0;
      R1 = 0x3a83126f;                  // 0.0010000000474974513
      F0 = F0 * F1;
      DM(-35, I5) = R0;
      R1 = DM(1, I5);
      F0 = F0 * F1;
      R1 = DM(0, I5);
      F0 = F0 + F1;
      R1 = DM(-35, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      R1 = DM(-9, I5);
      F0 = F1 * F0;
      R1 = 0x447a0000;                  // 1000.0
      F0 = MIN(F0, F1);
      DM(-34, I5) = R0;
      R0 = DM(3, I0);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0xa);                   // -> wr_ufsc_else_334.
      R0 = DM(-25, I5);
      DM(-35, I5) = R0;
      JUMP (PC, 0x10);                         // -> wr_ufsc_fi_335.
.GLOBAL wr_ufsc_else_334.;
wr_ufsc_else_334.:
      R0 = DM(-33, I5);
      R1 = DM(3, I0);
      F0 = F0 * F1;
      I12 = 0x82ae67;                        // return address - 1: wr_ufsc_ret_336. - 1
      JUMP (PC, 0x3038);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_336.;
wr_ufsc_ret_336.:
      DM(-35, I5) = R0;
.GLOBAL wr_ufsc_fi_335.;
wr_ufsc_fi_335.:
      R0 = DM(-22, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = DM(-35, I5);
      F0 = F1 * F0;
      I12 = 0x82ae79;                        // return address - 1: wr_ufsc_ret_337. - 1
      JUMP (PC, 0x31e0);                         // -> wr_ufsc_sub_frac.
.GLOBAL wr_ufsc_ret_337.;
wr_ufsc_ret_337.:
      R1 = 0x43800000;                  // 256.0
      F0 = F0 * F1;
      I12 = 0x82ae83;                        // return address - 1: wr_ufsc_ret_338. - 1
      JUMP (PC, 0x31ed);                         // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_338.;
wr_ufsc_ret_338.:
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      DM(-35, I5) = R0;
      R0 = -0x40cccccd;                 // -0.699999988079071
      R1 = DM(-5, I5);
      F0 = F0 * F1;
      R1 = DM(-33, I5);
      F0 = F1 * F0;
      I12 = 0x82ae99;                        // return address - 1: wr_ufsc_ret_339. - 1
      JUMP (PC, 0x3006);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_339.;
wr_ufsc_ret_339.:
      R1 = DM(-35, I5);
      F0 = F1 * F0;
      R1 = DM(1, I3);
      R2 = DM(0, I4);
      F1 = F1 + F2;
      F0 = F0 * F1;
      R1 = DM(-34, I5);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x82aeaf;                        // return address - 1: wr_ufsc_ret_340. - 1
      JUMP (PC, 0x3137);                         // -> wr_ufsc_sub_rsqrt.
.GLOBAL wr_ufsc_ret_340.;
wr_ufsc_ret_340.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      DM(1, I4) = R0;
      R0 = DM(-25, I5);
      R1 = DM(-23, I5);
      F0 = F0 * F1;
      DM(-63, I5) = R0;
      R1 = 0x46a8c000;                  // 21600.0
      COMP(F0, F1);
      IF GE JUMP (PC, 0x14);                   // -> wr_ufsc_else_341.
      R0 = DM(-63, I5);
      R1 = 0x41700000;                  // 15.0
      COMP(F0, F1);
      IF GT JUMP (PC, 0x8);                   // -> wr_ufsc_else_342.
      R0 = -0x40800000;                 // -1.0
      DM(1, I4) = R0;
.GLOBAL wr_ufsc_else_342.;
wr_ufsc_else_342.:
      JUMP (PC, 0x8);                         // -> wr_ufsc_fi_343.
.GLOBAL wr_ufsc_else_341.;
wr_ufsc_else_341.:
      R0 = -0x40800000;                 // -1.0
      DM(1, I4) = R0;
.GLOBAL wr_ufsc_fi_343.;
wr_ufsc_fi_343.:
      R0 = R0 - R0;                     // 0.0
      DM(2, I4) = R0;
      R13 = DM(-60, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = DM(-62, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-62, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-46, I5);
      R0 = R0 - 1;
      DM(-46, I5) = R0;
      IF NE JUMP (PC, -0xfc);                   // -> wr_ufsc_loop_332.
      R0 = 0x8;
      DM(-51, I5) = R0;
.GLOBAL wr_ufsc_loop_344.;
wr_ufsc_loop_344.:
      R0 = -0x1;
      DM(-32, I5) = R0;
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
      R0 = 0x10;
      DM(-46, I5) = R0;
.GLOBAL wr_ufsc_loop_345.;
wr_ufsc_loop_345.:
      R12 = DM(-60, I5);
      I3 = R12;
      R12 = DM(-62, I5);
      I4 = R12;
      R0 = DM(0, I0);
      R0 = LSHIFT R0 BY 4;
      R1 = DM(-61, I5);
      R0 = R0 OR R1;
      DM(-38, I5) = R0;
      R0 = DM(2, I4);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x24);                   // -> wr_ufsc_else_346.
      R0 = DM(-32, I5);
      R0 = PASS R0;
      IF GE JUMP (PC, 0xe);                   // -> wr_ufsc_else_347.
      R0 = DM(-61, I5);
      DM(-32, I5) = R0;
      R0 = DM(1, I4);
      DM(-50, I5) = R0;
      JUMP (PC, 0x13);                         // -> wr_ufsc_fi_348.
.GLOBAL wr_ufsc_else_347.;
wr_ufsc_else_347.:
      R0 = DM(1, I4);
      R1 = DM(-50, I5);
      COMP(F0, F1);
      IF LE JUMP (PC, 0xb);                   // -> wr_ufsc_else_349.
      R0 = DM(-61, I5);
      DM(-32, I5) = R0;
      R0 = DM(1, I4);
      DM(-50, I5) = R0;
.GLOBAL wr_ufsc_else_349.;
wr_ufsc_else_349.:
.GLOBAL wr_ufsc_fi_348.;
wr_ufsc_fi_348.:
.GLOBAL wr_ufsc_else_346.;
wr_ufsc_else_346.:
      R13 = DM(-60, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = DM(-62, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-62, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-46, I5);
      R0 = R0 - 1;
      DM(-46, I5) = R0;
      IF NE JUMP (PC, -0x57);                   // -> wr_ufsc_loop_345.
      R0 = DM(-32, I5);
      R2 = LSHIFT R0 BY 2;
      R8 = PASS R2;
      R2 = LSHIFT R0 BY 4;
      R2 = R8 + R2;
      R12 = -0x6efffb94;
      R2 = R12 + R2;
      I4 = R2;
      R0 = 0x3f800000;                  // 1.0
      DM(2, I4) = R0;
      R0 = DM(-51, I5);
      R0 = R0 - 1;
      DM(-51, I5) = R0;
      IF NE JUMP (PC, -0x8e);                   // -> wr_ufsc_loop_344.
      R13 = DM(-59, I5);
      R12 = 0x2b0;
      R13 = R12 + R13;
      DM(-41, I5) = R13;
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
      R0 = 0x10;
      DM(-46, I5) = R0;
.GLOBAL wr_ufsc_loop_350.;
wr_ufsc_loop_350.:
      R12 = DM(-60, I5);
      I3 = R12;
      R12 = DM(-62, I5);
      I4 = R12;
      R0 = DM(0, I0);
      R0 = LSHIFT R0 BY 4;
      R1 = DM(-61, I5);
      R0 = R0 OR R1;
      DM(-38, I5) = R0;
      R0 = DM(2, I4);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x23);                   // -> wr_ufsc_else_351.
      R12 = DM(-41, I5);
      I1 = R12;
      R0 = DM(0, I3);
      DM(0, I1) = R0;
      R0 = DM(2, I3);
      DM(2, I1) = R0;
      R0 = DM(0, I4);
      DM(1, I1) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(3, I1) = R0;
      R13 = DM(-41, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-41, I5) = R13;
      JUMP (PC, 0xf);                         // -> wr_ufsc_fi_352.
.GLOBAL wr_ufsc_else_351.;
wr_ufsc_else_351.:
      R0 = DM(1, I3);
      R1 = DM(0, I4);
      F0 = F0 + F1;
      DM(1, I3) = R0;
      R0 = 0x40000000;                  // 2.0
      DM(3, I3) = R0;
.GLOBAL wr_ufsc_fi_352.;
wr_ufsc_fi_352.:
      R0 = R0 - R0;                     // 0.0
      DM(2, I3) = R0;
      R13 = DM(-60, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = DM(-62, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-62, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-46, I5);
      R0 = R0 - 1;
      DM(-46, I5) = R0;
      IF NE JUMP (PC, -0x67);                   // -> wr_ufsc_loop_350.
.GLOBAL wr_ufsc_else_326.;
wr_ufsc_else_326.:
      R12 = DM(-0x6efff9a8);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_exc_init.;
wr_ufsc_rt_exc_init.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff9a4) = R12;
      R0 = DM(-37, I5);
      R1 = R1 - R1;                     // 0
      R0 = MAX(R0, R1);
      R1 = 0x5;
      R0 = MIN(R0, R1);
      DM(0, I3) = R0;
      R2 = R2 - R2;                     // 0
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x5);                   // -> wr_ufsc_else_353.
      R2 = 0x1;
.GLOBAL wr_ufsc_else_353.;
wr_ufsc_else_353.:
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x5);                   // -> wr_ufsc_else_354.
      R2 = 0x1;
.GLOBAL wr_ufsc_else_354.;
wr_ufsc_else_354.:
      DM(1, I3) = R2;
      R0 = R0 - R0;                     // 0
      DM(2, I3) = R0;
      DM(3, I3) = R0;
      DM(7, I3) = R0;
      DM(6, I3) = R0;
      R0 = 0x1;
      DM(4, I3) = R0;
      R0 = DM(6, I2);
      DM(33, I3) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(5, I3) = R0;
      R0 = DM(-0x6fff07a0);
      R0 = PASS R0;
      IF LE JUMP (PC, 0x23);                   // -> wr_ufsc_else_355.
      R0 = DM(-0x6fff07a0);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = 0x42fe0000;                  // 127.0
      F0 = MIN(F0, F1);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x41349a78;                  // 11.287712097167969
      F0 = F0 * F1;
      I12 = 0x82b076;                        // return address - 1: wr_ufsc_ret_356. - 1
      JUMP (PC, 0x2e29);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_356.;
wr_ufsc_ret_356.:
      R1 = 0x3951b717;                  // 0.00019999999494757503
      F0 = F1 * F0;
      DM(5, I3) = R0;
.GLOBAL wr_ufsc_else_355.;
wr_ufsc_else_355.:
      R0 = DM(1, I3);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x8c);                   // -> wr_ufsc_else_357.
      R13 = DM(-59, I5);
      R12 = 0x88;
      R13 = R12 + R13;
      I0 = R13;
      I12 = 0x82b091;                        // return address - 1: wr_ufsc_rret_358. - 1
      JUMP (PC, 0x1a11);                         // -> wr_ufsc_rt_gen_init.
.GLOBAL wr_ufsc_rret_358.;
wr_ufsc_rret_358.:
      R0 = DM(5, I3);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x77);                   // -> wr_ufsc_else_359.
      R0 = DM(5, I3);
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      DM(-63, I5) = R0;
      R0 = DM(-63, I5);
      R0 = TRUNC F0;
      R1 = 0x2;
      R0 = MAX(R0, R1);
      DM(15, I3) = R0;
      DM(-41, I5) = R0;
      R12 = -0x1;
      R1 = R12 + R0;
      DM(-33, I5) = R1;
      R8 = PASS R0;
      R1 = R8 + R0;
      R1 = R12 + R1;
      DM(-25, I5) = R1;
      R0 = DM(-33, I5);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = DM(-41, I5);
      F1 = FLOAT R1 BY R12;
      F0 = F0 * F1;
      R1 = DM(-25, I5);
      F1 = FLOAT R1 BY R12;
      F0 = F0 * F1;
      I12 = 0x82b0ce;                        // return address - 1: wr_ufsc_ret_360. - 1
      JUMP (PC, 0x2eb4);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_360.;
wr_ufsc_ret_360.:
      R1 = 0x40c00000;                  // 6.0
      F0 = F1 * F0;
      DM(16, I3) = R0;
      R0 = DM(-41, I5);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(17, I3) = R0;
      R0 = DM(-41, I5);
      F0 = FLOAT R0 BY R12;
      R1 = DM(-41, I5);
      F1 = FLOAT R1 BY R12;
      F0 = F0 * F1;
      DM(18, I3) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(20, I3) = R0;
      DM(21, I3) = R0;
      DM(22, I3) = R0;
      DM(24, I3) = R0;
      DM(25, I3) = R0;
      DM(26, I3) = R0;
      DM(19, I3) = R0;
      R0 = DM(-41, I5);
      DM(23, I3) = R0;
      R13 = DM(-59, I5);
      R12 = 0x128;
      R13 = R12 + R13;
      I0 = R13;
      I12 = 0x82b108;                        // return address - 1: wr_ufsc_rret_361. - 1
      JUMP (PC, 0x199a);                         // -> wr_ufsc_rt_gen_init.
.GLOBAL wr_ufsc_rret_361.;
wr_ufsc_rret_361.:
      R0 = 0x1;
      DM(6, I3) = R0;
.GLOBAL wr_ufsc_else_359.;
wr_ufsc_else_359.:
.GLOBAL wr_ufsc_else_357.;
wr_ufsc_else_357.:
      R0 = 0x3f800000;                  // 1.0
      DM(27, I3) = R0;
      DM(28, I3) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(30, I3) = R0;
      DM(31, I3) = R0;
      DM(29, I3) = R0;
      R0 = DM(0, I3);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x15);                   // -> wr_ufsc_else_362.
      I12 = 0x82b128;                        // return address - 1: wr_ufsc_ret_363. - 1
      JUMP (PC, 0x2f0b);                         // -> wr_ufsc_sub_vu01.
.GLOBAL wr_ufsc_ret_363.;
wr_ufsc_ret_363.:
      DM(-63, I5) = R0;
      R1 = 0x40c00000;                  // 6.0
      F0 = F0 * F1;
      R1 = 0x3e22f983;                  // 0.15915493667125702
      F0 = F0 * F1;
      DM(29, I3) = R0;
.GLOBAL wr_ufsc_else_362.;
wr_ufsc_else_362.:
      R12 = DM(-0x6efff9a4);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_clk_init.;
wr_ufsc_rt_clk_init.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff9a0) = R12;
      R0 = DM(-37, I5);
      DM(819, I2) = R0;
      R0 = DM(-0x6fff079c);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = DM(6, I2);
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      DM(822, I2) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-20, I5);
      F0 = F0 - F1;
      DM(-63, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(820, I2) = R0;
      DM(831, I2) = R0;
      DM(830, I2) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(832, I2) = R0;
      DM(829, I2) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(823, I2) = R0;
      DM(824, I2) = R0;
      DM(825, I2) = R0;
      DM(826, I2) = R0;
      DM(827, I2) = R0;
      DM(828, I2) = R0;
      R0 = DM(819, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x41);                   // -> wr_ufsc_else_364.
      R0 = 0x3a1d4952;                  // 0.0006000000284984708
      R1 = DM(-63, I5);
      F0 = F0 * F1;
      R1 = 0x391d4952;                  // 0.0001500000071246177
      F0 = F1 + F0;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      R0 = TRUNC F0;
      R1 = 0x3;
      R0 = MAX(R0, R1);
      DM(823, I2) = R0;
      R12 = 0x1;
      R1 = R12 + R0;
      DM(821, I2) = R1;
      R0 = DM(823, I2);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      I12 = 0x82b1b9;                        // return address - 1: wr_ufsc_ret_365. - 1
      JUMP (PC, 0x2dc9);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_365.;
wr_ufsc_ret_365.:
      DM(824, I2) = R0;
      R0 = DM(823, I2);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = 0x3eb33333;                  // 0.3499999940395355
      F0 = F0 * F1;
      DM(825, I2) = R0;
      JUMP (PC, 0x9f);                         // -> wr_ufsc_fi_366.
.GLOBAL wr_ufsc_else_364.;
wr_ufsc_else_364.:
      R0 = DM(819, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x3c);                   // -> wr_ufsc_else_367.
      R0 = 0xc0;
      DM(821, I2) = R0;
      R0 = 0x453b8000;                  // 3000.0
      R1 = DM(-20, I5);
      F0 = F0 * F1;
      R1 = 0x451c4000;                  // 2500.0
      F0 = F1 + F0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(826, I2) = R0;
      R0 = 0x3a51b717;                  // 0.0007999999797903001
      R1 = DM(-63, I5);
      F0 = F0 * F1;
      R1 = 0x39d1b717;                  // 0.00039999998989515007
      F0 = F1 + F0;
      I12 = 0x82b1fd;                        // return address - 1: wr_ufsc_ret_368. - 1
      JUMP (PC, 0x2d85);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_368.;
wr_ufsc_ret_368.:
      R1 = -0x4803deeb;                 // -3.0056145988055505e-05
      F0 = F1 * F0;
      I12 = 0x82b208;                        // return address - 1: wr_ufsc_ret_369. - 1
      JUMP (PC, 0x2c97);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_369.;
wr_ufsc_ret_369.:
      DM(827, I2) = R0;
      JUMP (PC, 0x5d);                         // -> wr_ufsc_fi_370.
.GLOBAL wr_ufsc_else_367.;
wr_ufsc_else_367.:
      R0 = DM(819, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x2a);                   // -> wr_ufsc_else_371.
      R0 = 0x240;
      DM(821, I2) = R0;
      R0 = 0x3b449ba6;                  // 0.003000000026077032
      R1 = DM(-63, I5);
      F0 = F0 * F1;
      R1 = 0x3a51b717;                  // 0.0007999999797903001
      F0 = F1 + F0;
      I12 = 0x82b22d;                        // return address - 1: wr_ufsc_ret_372. - 1
      JUMP (PC, 0x2d55);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_372.;
wr_ufsc_ret_372.:
      R1 = -0x4803deeb;                 // -3.0056145988055505e-05
      F0 = F1 * F0;
      I12 = 0x82b238;                        // return address - 1: wr_ufsc_ret_373. - 1
      JUMP (PC, 0x2c67);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_373.;
wr_ufsc_ret_373.:
      DM(827, I2) = R0;
      JUMP (PC, 0x2d);                         // -> wr_ufsc_fi_374.
.GLOBAL wr_ufsc_else_371.;
wr_ufsc_else_371.:
      R0 = 0xb40;
      DM(821, I2) = R0;
      R0 = 0x3c23d70a;                  // 0.009999999776482582
      R1 = DM(-63, I5);
      F0 = F0 * F1;
      R1 = 0x3c449ba6;                  // 0.012000000104308128
      F0 = F1 + F0;
      I12 = 0x82b254;                        // return address - 1: wr_ufsc_ret_375. - 1
      JUMP (PC, 0x2d2e);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_375.;
wr_ufsc_ret_375.:
      R1 = -0x4803deeb;                 // -3.0056145988055505e-05
      F0 = F1 * F0;
      I12 = 0x82b25f;                        // return address - 1: wr_ufsc_ret_376. - 1
      JUMP (PC, 0x2c40);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_376.;
wr_ufsc_ret_376.:
      DM(827, I2) = R0;
      R0 = 0x3f7f558e;                  // 0.9973992109298706
      DM(828, I2) = R0;
.GLOBAL wr_ufsc_fi_374.;
wr_ufsc_fi_374.:
.GLOBAL wr_ufsc_fi_370.;
wr_ufsc_fi_370.:
.GLOBAL wr_ufsc_fi_366.;
wr_ufsc_fi_366.:
      R12 = DM(-0x6efff9a0);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_exc_block.;
wr_ufsc_rt_exc_block.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff99c) = R12;
      R0 = -0x6efffe14;
      I1 = R0;
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_377.;
wr_ufsc_loop_377.:
      DM(I1, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x2);                   // -> wr_ufsc_loop_377.
      R0 = DM(5, I3);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x77);                   // -> wr_ufsc_else_378.
      R0 = DM(1, I3);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x27);                   // -> wr_ufsc_else_379.
      R0 = DM(-0x6fff076c);
      DM(-40, I5) = R0;
      R0 = DM(-0x6fff0750);
      DM(-37, I5) = R0;
      R0 = DM(-0x6fff0754);
      DM(-31, I5) = R0;
      R0 = DM(-13, I5);
      DM(-39, I5) = R0;
      R0 = DM(-0x6fff0758);
      DM(-38, I5) = R0;
      R0 = DM(-0x6fff07f4);
      DM(-41, I5) = R0;
      R0 = DM(-42, I5);
      DM(-33, I5) = R0;
      JUMP (PC, 0x4a);                         // -> wr_ufsc_fi_380.
.GLOBAL wr_ufsc_else_379.;
wr_ufsc_else_379.:
      R0 = DM(7, I3);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x28);                   // -> wr_ufsc_else_381.
      R0 = DM(-0x6fff076c);
      DM(8, I3) = R0;
      R0 = DM(-0x6fff0750);
      DM(9, I3) = R0;
      R0 = DM(-0x6fff0754);
      DM(10, I3) = R0;
      R0 = DM(-13, I5);
      DM(11, I3) = R0;
      R0 = DM(-0x6fff0758);
      DM(13, I3) = R0;
      R0 = DM(-0x6fff07f4);
      DM(12, I3) = R0;
      R0 = DM(-42, I5);
      DM(14, I3) = R0;
      R0 = 0x1;
      DM(7, I3) = R0;
.GLOBAL wr_ufsc_else_381.;
wr_ufsc_else_381.:
      R0 = DM(8, I3);
      DM(-40, I5) = R0;
      R0 = DM(9, I3);
      DM(-37, I5) = R0;
      R0 = DM(10, I3);
      DM(-31, I5) = R0;
      R0 = DM(11, I3);
      DM(-39, I5) = R0;
      R0 = DM(13, I3);
      DM(-38, I5) = R0;
      R0 = DM(12, I3);
      DM(-41, I5) = R0;
      R0 = DM(14, I3);
      DM(-33, I5) = R0;
.GLOBAL wr_ufsc_fi_380.;
wr_ufsc_fi_380.:
      JUMP (PC, 0x24);                         // -> wr_ufsc_fi_382.
.GLOBAL wr_ufsc_else_378.;
wr_ufsc_else_378.:
      R0 = DM(-0x6fff076c);
      DM(-40, I5) = R0;
      R0 = DM(-0x6fff0750);
      DM(-37, I5) = R0;
      R0 = DM(-0x6fff0754);
      DM(-31, I5) = R0;
      R0 = DM(-13, I5);
      DM(-39, I5) = R0;
      R0 = DM(-0x6fff0758);
      DM(-38, I5) = R0;
      R0 = DM(-0x6fff07f4);
      DM(-41, I5) = R0;
      R0 = DM(-42, I5);
      DM(-33, I5) = R0;
.GLOBAL wr_ufsc_fi_382.;
wr_ufsc_fi_382.:
      R0 = DM(-40, I5);
      R1 = 0x40800000;                  // 4.0
      F0 = F0 * F1;
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      F0 = F0 + F1;
      R1 = DM(5, I3);
      F0 = F0 + F1;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      R0 = TRUNC F0;
      DM(4, I3) = R0;
      R0 = R0 - R0;                     // 0
      DM(32, I3) = R0;
      R0 = DM(3, I3);
      R1 = DM(4, I3);
      COMP(R0, R1);
      IF LT JUMP (PC, 0x15);                   // -> wr_ufsc_else_383.
      R0 = 0x1;
      DM(2, I3) = R0;
      R0 = R0 - R0;                     // 0
      DM(32, I3) = R0;
      R8 = DM(3, I3);
      R12 = 0x20;
      R8 = R12 + R8;
      DM(3, I3) = R8;
      JUMP (PC, 0x464);                         // -> wr_ufsc_fi_384.
.GLOBAL wr_ufsc_else_383.;
wr_ufsc_else_383.:
      R0 = DM(2, I3);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x15);                   // -> wr_ufsc_else_385.
      R0 = 0x1;
      DM(2, I3) = R0;
      R0 = R0 - R0;                     // 0
      DM(32, I3) = R0;
      R8 = DM(3, I3);
      R12 = 0x20;
      R8 = R12 + R8;
      DM(3, I3) = R8;
      JUMP (PC, 0x44c);                         // -> wr_ufsc_fi_386.
.GLOBAL wr_ufsc_else_385.;
wr_ufsc_else_385.:
      R0 = DM(1, I3);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x1fe);                   // -> wr_ufsc_else_387.
      R0 = DM(-0x6fff076c);
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      DM(-45, I5) = R0;
      R0 = 0x3f7fe940;                  // 0.9996528625488281
      DM(-55, I5) = R0;
      R0 = 0x3f19999a;                  // 0.6000000238418579
      R1 = DM(33, I3);
      F0 = F0 * F1;
      R1 = 0x3ecccccd;                  // 0.4000000059604645
      F0 = F1 + F0;
      DM(-19, I5) = R0;
      R0 = DM(0, I3);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x15);                   // -> wr_ufsc_else_388.
      R0 = 0x3f7feef0;                  // 0.9997396469116211
      DM(-55, I5) = R0;
      R0 = 0x3f4ccccd;                  // 0.800000011920929
      R1 = DM(33, I3);
      F0 = F0 * F1;
      R1 = 0x3e4ccccd;                  // 0.20000000298023224
      F0 = F1 + F0;
      DM(-19, I5) = R0;
.GLOBAL wr_ufsc_else_388.;
wr_ufsc_else_388.:
      R0 = DM(5, I3);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x1c);                   // -> wr_ufsc_else_389.
      R0 = DM(5, I3);
      R1 = 0x3eaaaaab;                  // 0.3333333432674408
      F0 = F0 * F1;
      I12 = 0x82b3b5;                        // return address - 1: wr_ufsc_ret_390. - 1
      JUMP (PC, 0x2bcd);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_390.;
wr_ufsc_ret_390.:
      R1 = -0x4803deeb;                 // -3.0056145988055505e-05
      F0 = F1 * F0;
      I12 = 0x82b3c0;                        // return address - 1: wr_ufsc_ret_391. - 1
      JUMP (PC, 0x2adf);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_391.;
wr_ufsc_ret_391.:
      DM(-26, I5) = R0;
.GLOBAL wr_ufsc_else_389.;
wr_ufsc_else_389.:
      R0 = DM(0, I3);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x2d);                   // -> wr_ufsc_else_392.
      R0 = DM(-0x6fff07f4);
      DM(-34, I5) = R0;
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x40f49a78;                  // 7.643856048583984
      F0 = F0 * F1;
      I12 = 0x82b3e0;                        // return address - 1: wr_ufsc_ret_393. - 1
      JUMP (PC, 0x2abf);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_393.;
wr_ufsc_ret_393.:
      R1 = 0x41a00000;                  // 20.0
      F0 = F1 * F0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-43, I5) = R0;
      R0 = 0x3f333333;                  // 0.699999988079071
      F0 = F0 * F1;
      DM(-36, I5) = R0;
      JUMP (PC, 0x38);                         // -> wr_ufsc_fi_394.
.GLOBAL wr_ufsc_else_392.;
wr_ufsc_else_392.:
      R0 = DM(-0x6fff0740);
      R1 = 0x409d053f;                  // 4.906890392303467
      F0 = F0 * F1;
      I12 = 0x82b401;                        // return address - 1: wr_ufsc_ret_395. - 1
      JUMP (PC, 0x2a9e);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_395.;
wr_ufsc_ret_395.:
      R1 = 0x43c80000;                  // 400.0
      F0 = F1 * F0;
      DM(-43, I5) = R0;
      R1 = -0x46b9fa69;                 // -0.0001888483384391293
      F0 = F0 * F1;
      I12 = 0x82b412;                        // return address - 1: wr_ufsc_ret_396. - 1
      JUMP (PC, 0x2a8d);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_396.;
wr_ufsc_ret_396.:
      DM(-36, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-36, I5);
      F0 = F0 - F1;
      DM(-43, I5) = R0;
      R0 = 0x3f333333;                  // 0.699999988079071
      R1 = DM(-13, I5);
      F0 = F0 * F1;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F1 + F0;
      DM(-29, I5) = R0;
.GLOBAL wr_ufsc_fi_394.;
wr_ufsc_fi_394.:
      R0 = R0 - R0;                     // 0
      DM(-48, I5) = R0;
      R0 = 0x1;
      DM(-12, I5) = R0;
      R0 = 0x20;
      DM(-46, I5) = R0;
.GLOBAL wr_ufsc_loop_397.;
wr_ufsc_loop_397.:
      R0 = DM(-12, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x11e);                   // -> wr_ufsc_else_398.
      R8 = DM(3, I3);
      R1 = DM(-48, I5);
      R8 = R8 + R1;
      DM(-51, I5) = R8;
      R1 = DM(4, I3);
      COMP(R8, R1);
      IF LT JUMP (PC, 0x9);                   // -> wr_ufsc_else_399.
      R0 = R0 - R0;                     // 0
      DM(-12, I5) = R0;
      JUMP (PC, 0x10b);                         // -> wr_ufsc_fi_400.
.GLOBAL wr_ufsc_else_399.;
wr_ufsc_else_399.:
      R0 = DM(5, I3);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x15);                   // -> wr_ufsc_else_401.
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(27, I3);
      F0 = F0 - F1;
      DM(-63, I5) = R0;
      R0 = DM(27, I3);
      R1 = DM(-26, I5);
      F0 = F0 * F1;
      DM(27, I3) = R0;
      JUMP (PC, 0x13);                         // -> wr_ufsc_fi_402.
.GLOBAL wr_ufsc_else_401.;
wr_ufsc_else_401.:
      R0 = DM(-51, I5);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = 0x3c2aaaab;                  // 0.010416666977107525
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = MIN(F0, F1);
      DM(-63, I5) = R0;
.GLOBAL wr_ufsc_fi_402.;
wr_ufsc_fi_402.:
      R0 = DM(-51, I5);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = DM(-45, I5);
      COMP(F0, F1);
      IF LE JUMP (PC, 0xa);                   // -> wr_ufsc_else_403.
      R0 = DM(28, I3);
      R1 = DM(-55, I5);
      F0 = F0 * F1;
      DM(28, I3) = R0;
.GLOBAL wr_ufsc_else_403.;
wr_ufsc_else_403.:
      R0 = DM(-63, I5);
      R1 = DM(28, I3);
      F0 = F0 * F1;
      R1 = DM(-19, I5);
      F0 = F0 * F1;
      DM(-57, I5) = R0;
      R0 = DM(-48, I5);
      R0 = LSHIFT R0 BY 2;
      R12 = DM(-27, I5);
      R1 = R12 + R0;
      DM(-49, I5) = R1;
      R12 = DM(-21, I5);
      R1 = R12 + R0;
      DM(-44, I5) = R1;
      R0 = DM(0, I3);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x7e);                   // -> wr_ufsc_else_404.
      R0 = DM(29, I3);
      R1 = 0x43800000;                  // 256.0
      F0 = F0 * F1;
      I12 = 0x82b4b7;                        // return address - 1: wr_ufsc_ret_405. - 1
      JUMP (PC, 0x2bb9);                         // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_405.;
wr_ufsc_ret_405.:
      R1 = 0x3e19999a;                  // 0.15000000596046448
      F0 = F1 * F0;
      R1 = 0x3e800000;                  // 0.25
      F0 = F1 + F0;
      DM(-54, I5) = R0;
      R0 = DM(29, I3);
      R1 = DM(-36, I5);
      F0 = F0 + F1;
      I12 = 0x82b4ce;                        // return address - 1: wr_ufsc_ret_406. - 1
      JUMP (PC, 0x2b8b);                         // -> wr_ufsc_sub_frac.
.GLOBAL wr_ufsc_ret_406.;
wr_ufsc_ret_406.:
      DM(29, I3) = R0;
      R0 = DM(-13, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP (PC, 0x3c);                   // -> wr_ufsc_else_407.
      R0 = R0 - R0;                     // 0.0
      DM(-58, I5) = R0;
      I12 = 0x82b4e0;                        // return address - 1: wr_ufsc_ret_408. - 1
      JUMP (PC, 0x2b53);                         // -> wr_ufsc_sub_vu01.
.GLOBAL wr_ufsc_ret_408.;
wr_ufsc_ret_408.:
      DM(-53, I5) = R0;
      R1 = DM(-43, I5);
      COMP(F0, F1);
      IF GE JUMP (PC, 0xb);                   // -> wr_ufsc_else_409.
      I12 = 0x82b4ee;                        // return address - 1: wr_ufsc_ret_410. - 1
      JUMP (PC, 0x2b22);                         // -> wr_ufsc_sub_vbi.
.GLOBAL wr_ufsc_ret_410.;
wr_ufsc_ret_410.:
      DM(-58, I5) = R0;
.GLOBAL wr_ufsc_else_409.;
wr_ufsc_else_409.:
      R0 = DM(30, I3);
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F0 * F1;
      R1 = DM(-58, I5);
      F0 = F0 + F1;
      DM(30, I3) = R0;
      R1 = DM(-13, I5);
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(-54, I5);
      F0 = F1 * F0;
      DM(-54, I5) = R0;
      JUMP (PC, 0x6);                         // -> wr_ufsc_fi_411.
.GLOBAL wr_ufsc_else_407.;
wr_ufsc_else_407.:
      R0 = R0 - R0;                     // 0.0
      DM(30, I3) = R0;
.GLOBAL wr_ufsc_fi_411.;
wr_ufsc_fi_411.:
      R0 = DM(-57, I5);
      R12 = DM(-49, I5);
      I1 = R12;
      DM(0, I1) = R0;
      R0 = DM(-54, I5);
      R12 = DM(-44, I5);
      I1 = R12;
      DM(0, I1) = R0;
      JUMP (PC, 0x2a);                         // -> wr_ufsc_fi_412.
.GLOBAL wr_ufsc_else_404.;
wr_ufsc_else_404.:
      I12 = 0x82b52c;                        // return address - 1: wr_ufsc_ret_413. - 1
      JUMP (PC, 0x2a0e);                         // -> wr_ufsc_sub_vgauss.
.GLOBAL wr_ufsc_ret_413.;
wr_ufsc_ret_413.:
      DM(-58, I5) = R0;
      R0 = DM(-43, I5);
      R1 = DM(-58, I5);
      F0 = F0 * F1;
      R1 = DM(-36, I5);
      R2 = DM(31, I3);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(31, I3) = R0;
      R1 = DM(-29, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(-57, I5);
      F0 = F1 * F0;
      R12 = DM(-49, I5);
      I1 = R12;
      DM(0, I1) = R0;
.GLOBAL wr_ufsc_fi_412.;
wr_ufsc_fi_412.:
      R0 = DM(-48, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(32, I3) = R0;
.GLOBAL wr_ufsc_fi_400.;
wr_ufsc_fi_400.:
.GLOBAL wr_ufsc_else_398.;
wr_ufsc_else_398.:
      R0 = DM(-48, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-48, I5) = R0;
      R0 = DM(-46, I5);
      R0 = R0 - 1;
      DM(-46, I5) = R0;
      IF NE JUMP (PC, -0x12e);                   // -> wr_ufsc_loop_397.
      JUMP (PC, 0x237);                         // -> wr_ufsc_fi_414.
.GLOBAL wr_ufsc_else_387.;
wr_ufsc_else_387.:
      R13 = DM(-59, I5);
      R12 = 0x88;
      R13 = R12 + R13;
      R12 = -0x6efffb94;
      I4 = R13;
      I1 = R12;
      R10 = 0x14;
      R11 = 0x1;
.GLOBAL wr_ufsc_loop_415.;
wr_ufsc_loop_415.:
      R0 = DM(I4, M6);
      R13 = DM(I4, M6);
      DM(I1, M6) = F0;
      R10 = R10 - R11, DM(I1, M6) = R13;
      IF NE JUMP (PC, -0x6);                   // -> wr_ufsc_loop_415.
      R0 = DM(6, I3);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x10);                   // -> wr_ufsc_else_416.
      R10 = 0x14;
      R11 = 0x1;
.GLOBAL wr_ufsc_loop_417.;
wr_ufsc_loop_417.:
      R0 = DM(I4, M6);
      R13 = DM(I4, M6);
      DM(I1, M6) = F0;
      R10 = R10 - R11, DM(I1, M6) = R13;
      IF NE JUMP (PC, -0x6);                   // -> wr_ufsc_loop_417.
.GLOBAL wr_ufsc_else_416.;
wr_ufsc_else_416.:
      R13 = -0x6efffb94;
      I0 = R13;
      R0 = DM(-40, I5);
      DM(33, I0) = R0;
      R0 = DM(-37, I5);
      DM(34, I0) = R0;
      R0 = DM(-31, I5);
      DM(35, I0) = R0;
      R0 = DM(-39, I5);
      DM(36, I0) = R0;
      R0 = DM(-38, I5);
      DM(38, I0) = R0;
      R0 = DM(-41, I5);
      DM(37, I0) = R0;
      R0 = DM(-33, I5);
      DM(39, I0) = R0;
      R0 = DM(6, I3);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x24);                   // -> wr_ufsc_else_418.
      R13 = -0x6efffaf4;
      I0 = R13;
      R0 = DM(-40, I5);
      DM(33, I0) = R0;
      R0 = DM(-37, I5);
      DM(34, I0) = R0;
      R0 = DM(-31, I5);
      DM(35, I0) = R0;
      R0 = DM(-39, I5);
      DM(36, I0) = R0;
      R0 = DM(-38, I5);
      DM(38, I0) = R0;
      R0 = DM(-41, I5);
      DM(37, I0) = R0;
      R0 = DM(-33, I5);
      DM(39, I0) = R0;
.GLOBAL wr_ufsc_else_418.;
wr_ufsc_else_418.:
      R0 = R0 - R0;                     // 0
      DM(-48, I5) = R0;
      R0 = 0x1;
      DM(-12, I5) = R0;
      R0 = 0x20;
      DM(-46, I5) = R0;
.GLOBAL wr_ufsc_loop_419.;
wr_ufsc_loop_419.:
      R0 = DM(-12, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x174);                   // -> wr_ufsc_else_420.
      R8 = DM(3, I3);
      R1 = DM(-48, I5);
      R8 = R8 + R1;
      DM(-51, I5) = R8;
      R1 = DM(4, I3);
      COMP(R8, R1);
      IF LT JUMP (PC, 0xd);                   // -> wr_ufsc_else_421.
      R0 = 0x1;
      DM(2, I3) = R0;
      R0 = R0 - R0;                     // 0
      DM(-12, I5) = R0;
      JUMP (PC, 0x15d);                         // -> wr_ufsc_fi_422.
.GLOBAL wr_ufsc_else_421.;
wr_ufsc_else_421.:
      R13 = -0x6efffb94;
      I0 = R13;
      I12 = 0x82b610;                        // return address - 1: wr_ufsc_rret_423. - 1
      JUMP (PC, 0x161f);                         // -> wr_ufsc_rt_gen.
.GLOBAL wr_ufsc_rret_423.;
wr_ufsc_rret_423.:
      R0 = DM(-48, I5);
      R0 = LSHIFT R0 BY 2;
      R12 = -0x6efffe14;
      R0 = R12 + R0;
      DM(-44, I5) = R0;
      R0 = DM(6, I3);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x138);                   // -> wr_ufsc_else_424.
      R0 = DM(-18, I5);
      DM(-26, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(-36, I5) = R0;
      R1 = DM(15, I3);
      R0 = DM(-51, I5);
      COMP(R0, R1);
      IF LT JUMP (PC, 0x12);                   // -> wr_ufsc_else_425.
      R13 = -0x6efffaf4;
      I0 = R13;
      I12 = 0x82b63c;                        // return address - 1: wr_ufsc_rret_426. - 1
      JUMP (PC, 0x15f3);                         // -> wr_ufsc_rt_gen.
.GLOBAL wr_ufsc_rret_426.;
wr_ufsc_rret_426.:
      R0 = DM(-18, I5);
      DM(-36, I5) = R0;
.GLOBAL wr_ufsc_else_425.;
wr_ufsc_else_425.:
      R0 = R0 - R0;                     // 0.0
      DM(-43, I5) = R0;
      R8 = DM(19, I3);
      R1 = DM(15, I3);
      R8 = R8 + R1;
      R8 = R8 + R1;
      R0 = DM(-51, I5);
      COMP(R0, R8);
      IF NE JUMP (PC, 0xe);                   // -> wr_ufsc_else_427.
      R0 = DM(-51, I5);
      DM(19, I3) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(20, I3) = R0;
      DM(21, I3) = R0;
      DM(22, I3) = R0;
.GLOBAL wr_ufsc_else_427.;
wr_ufsc_else_427.:
      R1 = DM(19, I3);
      R0 = DM(-51, I5);
      COMP(R0, R1);
      IF LT JUMP (PC, 0x65);                   // -> wr_ufsc_else_428.
      R0 = 0x40000000;                  // 2.0
      R1 = DM(21, I3);
      F0 = F0 * F1;
      R1 = DM(22, I3);
      F0 = F1 + F0;
      R1 = DM(20, I3);
      F0 = F0 + F1;
      DM(22, I3) = R0;
      R0 = DM(21, I3);
      R1 = DM(20, I3);
      F0 = F0 + F1;
      DM(21, I3) = R0;
      R0 = DM(20, I3);
      R1 = DM(-26, I5);
      F0 = F0 + F1;
      DM(20, I3) = R0;
      R0 = DM(-51, I5);
      R1 = DM(15, I3);
      R0 = R0 - R1;
      R1 = DM(19, I3);
      COMP(R0, R1);
      IF LT JUMP (PC, 0x20);                   // -> wr_ufsc_else_429.
      R0 = DM(20, I3);
      R1 = DM(-36, I5);
      F0 = F0 - F1;
      DM(20, I3) = R0;
      R0 = DM(-36, I5);
      R1 = DM(17, I3);
      F0 = F0 * F1;
      R1 = DM(21, I3);
      F0 = F1 - F0;
      DM(21, I3) = R0;
      R0 = DM(-36, I5);
      R1 = DM(18, I3);
      F0 = F0 * F1;
      R1 = DM(22, I3);
      F0 = F1 - F0;
      DM(22, I3) = R0;
.GLOBAL wr_ufsc_else_429.;
wr_ufsc_else_429.:
      R8 = DM(19, I3);
      R1 = DM(15, I3);
      R1 = R8 + R1;
      R0 = DM(-51, I5);
      COMP(R0, R1);
      IF LT JUMP (PC, 0xa);                   // -> wr_ufsc_else_430.
      R0 = DM(22, I3);
      DM(-43, I5) = R0;
      JUMP (PC, 0xd);                         // -> wr_ufsc_fi_431.
.GLOBAL wr_ufsc_else_430.;
wr_ufsc_else_430.:
      R0 = DM(19, I3);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x7);                   // -> wr_ufsc_else_432.
      R0 = DM(22, I3);
      DM(-43, I5) = R0;
.GLOBAL wr_ufsc_else_432.;
wr_ufsc_else_432.:
.GLOBAL wr_ufsc_fi_431.;
wr_ufsc_fi_431.:
.GLOBAL wr_ufsc_else_428.;
wr_ufsc_else_428.:
      R8 = DM(23, I3);
      R1 = DM(15, I3);
      R8 = R8 + R1;
      R8 = R8 + R1;
      R0 = DM(-51, I5);
      COMP(R0, R8);
      IF NE JUMP (PC, 0xe);                   // -> wr_ufsc_else_433.
      R0 = DM(-51, I5);
      DM(23, I3) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(24, I3) = R0;
      DM(25, I3) = R0;
      DM(26, I3) = R0;
.GLOBAL wr_ufsc_else_433.;
wr_ufsc_else_433.:
      R1 = DM(23, I3);
      R0 = DM(-51, I5);
      COMP(R0, R1);
      IF LT JUMP (PC, 0x65);                   // -> wr_ufsc_else_434.
      R0 = 0x40000000;                  // 2.0
      R1 = DM(25, I3);
      F0 = F0 * F1;
      R1 = DM(26, I3);
      F0 = F1 + F0;
      R1 = DM(24, I3);
      F0 = F0 + F1;
      DM(26, I3) = R0;
      R0 = DM(25, I3);
      R1 = DM(24, I3);
      F0 = F0 + F1;
      DM(25, I3) = R0;
      R0 = DM(24, I3);
      R1 = DM(-26, I5);
      F0 = F0 + F1;
      DM(24, I3) = R0;
      R0 = DM(-51, I5);
      R1 = DM(15, I3);
      R0 = R0 - R1;
      R1 = DM(23, I3);
      COMP(R0, R1);
      IF LT JUMP (PC, 0x20);                   // -> wr_ufsc_else_435.
      R0 = DM(24, I3);
      R1 = DM(-36, I5);
      F0 = F0 - F1;
      DM(24, I3) = R0;
      R0 = DM(-36, I5);
      R1 = DM(17, I3);
      F0 = F0 * F1;
      R1 = DM(25, I3);
      F0 = F1 - F0;
      DM(25, I3) = R0;
      R0 = DM(-36, I5);
      R1 = DM(18, I3);
      F0 = F0 * F1;
      R1 = DM(26, I3);
      F0 = F1 - F0;
      DM(26, I3) = R0;
.GLOBAL wr_ufsc_else_435.;
wr_ufsc_else_435.:
      R8 = DM(23, I3);
      R1 = DM(15, I3);
      R1 = R8 + R1;
      R0 = DM(-51, I5);
      COMP(R0, R1);
      IF LT JUMP (PC, 0xa);                   // -> wr_ufsc_else_436.
      R0 = DM(26, I3);
      DM(-43, I5) = R0;
      JUMP (PC, 0xd);                         // -> wr_ufsc_fi_437.
.GLOBAL wr_ufsc_else_436.;
wr_ufsc_else_436.:
      R0 = DM(23, I3);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x7);                   // -> wr_ufsc_else_438.
      R0 = DM(26, I3);
      DM(-43, I5) = R0;
.GLOBAL wr_ufsc_else_438.;
wr_ufsc_else_438.:
.GLOBAL wr_ufsc_fi_437.;
wr_ufsc_fi_437.:
.GLOBAL wr_ufsc_else_434.;
wr_ufsc_else_434.:
      R0 = DM(-43, I5);
      R1 = DM(16, I3);
      F0 = F0 * F1;
      DM(-63, I5) = R0;
      R0 = DM(-63, I5);
      R12 = DM(-44, I5);
      I1 = R12;
      DM(0, I1) = R0;
      JUMP (PC, 0xb);                         // -> wr_ufsc_fi_439.
.GLOBAL wr_ufsc_else_424.;
wr_ufsc_else_424.:
      R0 = DM(-18, I5);
      R12 = DM(-44, I5);
      I1 = R12;
      DM(0, I1) = R0;
.GLOBAL wr_ufsc_fi_439.;
wr_ufsc_fi_439.:
.GLOBAL wr_ufsc_fi_422.;
wr_ufsc_fi_422.:
.GLOBAL wr_ufsc_else_420.;
wr_ufsc_else_420.:
      R0 = DM(-48, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-48, I5) = R0;
      R0 = DM(-46, I5);
      R0 = R0 - 1;
      DM(-46, I5) = R0;
      IF NE JUMP (PC, -0x184);                   // -> wr_ufsc_loop_419.
      R13 = DM(-59, I5);
      R12 = 0x88;
      R13 = R12 + R13;
      R12 = -0x6efffb94;
      I4 = R12;
      I1 = R13;
      R10 = 0x14;
      R11 = 0x1;
.GLOBAL wr_ufsc_loop_440.;
wr_ufsc_loop_440.:
      R0 = DM(I4, M6);
      R13 = DM(I4, M6);
      DM(I1, M6) = F0;
      R10 = R10 - R11, DM(I1, M6) = R13;
      IF NE JUMP (PC, -0x6);                   // -> wr_ufsc_loop_440.
      R0 = DM(6, I3);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x10);                   // -> wr_ufsc_else_441.
      R10 = 0x14;
      R11 = 0x1;
.GLOBAL wr_ufsc_loop_442.;
wr_ufsc_loop_442.:
      R0 = DM(I4, M6);
      R13 = DM(I4, M6);
      DM(I1, M6) = F0;
      R10 = R10 - R11, DM(I1, M6) = R13;
      IF NE JUMP (PC, -0x6);                   // -> wr_ufsc_loop_442.
.GLOBAL wr_ufsc_else_441.;
wr_ufsc_else_441.:
.GLOBAL wr_ufsc_fi_414.;
wr_ufsc_fi_414.:
      R8 = DM(3, I3);
      R12 = 0x20;
      R8 = R12 + R8;
      DM(3, I3) = R8;
      R0 = DM(3, I3);
      R1 = DM(4, I3);
      COMP(R0, R1);
      IF LT JUMP (PC, 0x7);                   // -> wr_ufsc_else_443.
      R0 = 0x1;
      DM(2, I3) = R0;
.GLOBAL wr_ufsc_else_443.;
wr_ufsc_else_443.:
.GLOBAL wr_ufsc_fi_386.;
wr_ufsc_fi_386.:
.GLOBAL wr_ufsc_fi_384.;
wr_ufsc_fi_384.:
      R12 = DM(-0x6efff99c);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_coeffs.;
wr_ufsc_rt_coeffs.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff998) = R12;
      R0 = DM(-0x6fff073c);
      R1 = DM(4, I0);
      F0 = F0 + F1;
      R1 = R1 - R1;                     // 0.0
      F0 = MAX(F0, F1);
      R1 = 0x3f800000;                  // 1.0
      F0 = MIN(F0, F1);
      DM(-1, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-1, I5);
      F0 = F0 - F1;
      DM(-28, I5) = R0;
      R1 = DM(-28, I5);
      F0 = F0 * F1;
      R1 = 0x40800000;                  // 4.0
      F0 = F1 * F0;
      R1 = 0x3c75c28f;                  // 0.014999999664723873
      F0 = F0 + F1;
      DM(0, I5) = R0;
      R0 = DM(-28, I5);
      R1 = DM(-28, I5);
      F0 = F0 * F1;
      R1 = DM(-28, I5);
      F0 = F0 * F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F1 * F0;
      R1 = 0x3b03126f;                  // 0.0020000000949949026
      F0 = F0 + F1;
      DM(1, I5) = R0;
      R0 = -0x40cccccd;                 // -0.699999988079071
      R1 = DM(-0x6fff074c);
      F0 = F0 * F1;
      DM(-5, I5) = R0;
      R0 = DM(-22, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      DM(-22, I5) = R0;
      R0 = -0x80000000;
      DM(2, I5) = R0;
      DM(-11, I5) = R0;
      R0 = DM(9, I0);
      DM(10, I0) = R0;
      R0 = DM(1, I0);
      R1 = 0x1;
      R0 = MAX(R0, R1);
      R1 = 0x18;
      R0 = MIN(R0, R1);
      DM(-52, I5) = R0;
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
.GLOBAL wr_ufsc_vloop_444.;
wr_ufsc_vloop_444.:
      R12 = DM(-60, I5);
      I3 = R12;
      R12 = DM(-62, I5);
      I4 = R12;
      R0 = DM(-61, I5);
      R1 = 0x3;
      R1 = R0 AND R1;
      IF NE JUMP (PC, 0xd);                   // -> wr_ufsc_else_445.
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_ufsc_else_446.
      I12 = 0x82b848;                        // return address - 1: wr_ufsc_ret_447. - 1
      JUMP (PC, 0x2856);                         // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_ret_447.;
wr_ufsc_ret_447.:
.GLOBAL wr_ufsc_else_446.;
wr_ufsc_else_446.:
.GLOBAL wr_ufsc_else_445.;
wr_ufsc_else_445.:
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x159);                   // -> wr_ufsc_else_448.
      I12 = 0x82b855;                        // return address - 1: wr_ufsc_ret_449. - 1
      JUMP (PC, 0x27bb);                         // -> wr_ufsc_sub_vbi.
.GLOBAL wr_ufsc_ret_449.;
wr_ufsc_ret_449.:
      R1 = DM(5, I0);
      F1 = F0 * F1;
      R2 = DM(6, I3);
      R12 = 0x3f7eb852;                 // 0.9950000047683716
      F2 = F2 * F12;
      F2 = F2 + F1;
      DM(6, I3) = R2;
      R3 = DM(-8, I5);
      R4 = DM(0, I3);
      F3 = F3 * F4;
      F0 = PASS F3;
      I12 = 0x82b86f;                        // return address - 1: wr_ufsc_ret_450. - 1
      JUMP (PC, 0x2630);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_450.;
wr_ufsc_ret_450.:
      R4 = 0x3f800000;                  // 1.0
      F4 = F4 + F2;
      F5 = F0 * F4;
      R6 = DM(-23, I5);
      F6 = F5 * F6;
      R7 = DM(2, I3);
      F6 = F6 + F7;
      R0 = R0 - R0;                     // 0.0
      DM(3, I4) = R0;
      R7 = 0x46a8c000;                  // 21600.0
      R8 = 0x41700000;                  // 15.0
      COMP(F6, F7);
      IF GE JUMP (PC, 0xc);                   // -> wr_ufsc_else_451.
      COMP(F6, F8);
      IF LE JUMP (PC, 0x8);                   // -> wr_ufsc_else_452.
      R0 = 0x3f800000;                  // 1.0
      DM(3, I4) = R0;
.GLOBAL wr_ufsc_else_452.;
wr_ufsc_else_452.:
.GLOBAL wr_ufsc_else_451.;
wr_ufsc_else_451.:
      F6 = MAX(F6, F8);
      F6 = MIN(F6, F7);
      R12 = 0x3889421e;                 // 6.54498435324058e-05
      F7 = F6 * F12;
      F0 = PASS F7;
      I12 = 0x82b8a3;                        // return address - 1: wr_ufsc_ret_453. - 1
      JUMP (PC, 0x2722);                         // -> wr_ufsc_sub_sinp.
.GLOBAL wr_ufsc_ret_453.;
wr_ufsc_ret_453.:
      F8 = PASS F0;
      F0 = PASS F7;
      I12 = 0x82b8ad;                        // return address - 1: wr_ufsc_ret_454. - 1
      JUMP (PC, 0x26f4);                         // -> wr_ufsc_sub_cosp.
.GLOBAL wr_ufsc_ret_454.;
wr_ufsc_ret_454.:
      R9 = 0x40000000;                  // 2.0
      F9 = F9 * F8;
      F9 = F9 * F0;
      R12 = 0x3a83126f;                 // 0.0010000000474974513
      F6 = F6 * F12;
      R10 = DM(1, I5);
      F10 = F6 * F10;
      R11 = DM(0, I5);
      F10 = F10 + F11;
      F10 = F10 * F6;
      R11 = 0x3f800000;                 // 1.0
      F10 = F10 + F11;
      F4 = F5 - F11;
      R11 = R11 - R11;                  // 0.0
      F4 = MAX(F4, F11);
      R11 = DM(20, I5);
      F4 = F11 * F4;
      R11 = 0x3f800000;                 // 1.0
      F4 = F4 + F11;
      R11 = DM(-9, I5);
      F11 = F11 * F10;
      F11 = F11 * F4;
      R10 = 0x447a0000;                 // 1000.0
      F11 = MIN(F11, F10);
      R0 = DM(3, I4);
      R12 = R12 - R12;                  // 0.0
      COMP(F0, F12);
      IF NE JUMP (PC, 0x5);                   // -> wr_ufsc_else_455.
      F11 = PASS F10;
.GLOBAL wr_ufsc_else_455.;
wr_ufsc_else_455.:
      R12 = -0x46e91908;                // -0.00014391157310456038
      F0 = F11 * F12;
      I12 = 0x82b8ec;                        // return address - 1: wr_ufsc_ret_456. - 1
      JUMP (PC, 0x27d4);                         // -> wr_ufsc_sub_expm1.
.GLOBAL wr_ufsc_ret_456.;
wr_ufsc_ret_456.:
      R12 = -0x40800000;                // -1.0
      F10 = F0 * F12;
      R12 = 0x40000000;                 // 2.0
      F12 = F12 - F10;
      F12 = F10 * F12;
      DM(0, I4) = R12;
      F4 = F8 * F8;
      F11 = F10 * F10;
      R12 = 0x3f800000;                 // 1.0
      F12 = F12 - F10;
      F12 = F12 * F4;
      R13 = 0x40800000;                 // 4.0
      F12 = F13 * F12;
      F11 = F11 + F12;
      DM(1, I4) = R11;
      R0 = DM(-3, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x2c);                   // -> wr_ufsc_else_457.
      R11 = DM(7, I3);
      R12 = 0x40000000;                 // 2.0
      F11 = F12 * F11;
      R12 = DM(4, I3);
      F11 = F11 * F12;
      R12 = DM(5, I3);
      F11 = F12 - F11;
      R0 = DM(8, I3);
      R12 = 0x358637bd;                 // 9.999999974752427e-07
      F0 = MAX(F0, F12);
      I12 = 0x82b92b;                        // return address - 1: wr_ufsc_ret_458. - 1
      JUMP (PC, 0x2657);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_458.;
wr_ufsc_ret_458.:
      F0 = F9 * F0;
      F0 = F11 * F0;
      R12 = 0x40000000;                 // 2.0
      F12 = F12 * F4;
      R13 = DM(4, I3);
      F12 = F12 * F13;
      F12 = F12 + F0;
      DM(5, I3) = R12;
.GLOBAL wr_ufsc_else_457.;
wr_ufsc_else_457.:
      DM(7, I3) = R4;
      DM(8, I3) = R9;
      R0 = DM(3, I0);
      R12 = 0x3f800000;                 // 1.0
      COMP(F0, F12);
      IF NE JUMP (PC, 0x8);                   // -> wr_ufsc_else_459.
      F6 = PASS F5;
      JUMP (PC, 0xf);                         // -> wr_ufsc_fi_460.
.GLOBAL wr_ufsc_else_459.;
wr_ufsc_else_459.:
      R12 = DM(3, I0);
      F0 = F3 * F12;
      I12 = 0x82b955;                        // return address - 1: wr_ufsc_ret_461. - 1
      JUMP (PC, 0x254a);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_461.;
wr_ufsc_ret_461.:
      F6 = PASS F0;
.GLOBAL wr_ufsc_fi_460.;
wr_ufsc_fi_460.:
      R12 = DM(-22, I5);
      F0 = F6 * F12;
      I12 = 0x82b961;                        // return address - 1: wr_ufsc_ret_462. - 1
      JUMP (PC, 0x26f8);                         // -> wr_ufsc_sub_frac.
.GLOBAL wr_ufsc_ret_462.;
wr_ufsc_ret_462.:
      R12 = 0x43800000;                 // 256.0
      F0 = F0 * F12;
      I12 = 0x82b96b;                        // return address - 1: wr_ufsc_ret_463. - 1
      JUMP (PC, 0x2705);                         // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_463.;
wr_ufsc_ret_463.:
      R12 = 0x7fffffff;
      R6 = R0 AND R12;
      R12 = DM(-5, I5);
      F0 = F3 * F12;
      I12 = 0x82b97a;                        // return address - 1: wr_ufsc_ret_464. - 1
      JUMP (PC, 0x2525);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_464.;
wr_ufsc_ret_464.:
      F0 = F6 * F0;
      R12 = DM(1, I3);
      F0 = F0 * F12;
      DM(2, I4) = R0;
      R12 = DM(2, I5);
      F12 = F12 + F0;
      DM(2, I5) = R12;
      R0 = DM(9, I3);
      DM(4, I4) = R0;
      R0 = DM(-7, I5);
      R12 = R12 - R12;                  // 0.0
      COMP(F0, F12);
      IF LE JUMP (PC, 0x17);                   // -> wr_ufsc_else_465.
      R12 = DM(-7, I5);
      F0 = F3 * F12;
      I12 = 0x82b99b;                        // return address - 1: wr_ufsc_ret_466. - 1
      JUMP (PC, 0x2504);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_466.;
wr_ufsc_ret_466.:
      DM(9, I3) = R0;
      R12 = DM(3, I3);
      F0 = F0 * F12;
      R12 = DM(-11, I5);
      F12 = F12 + F0;
      DM(-11, I5) = R12;
.GLOBAL wr_ufsc_else_465.;
wr_ufsc_else_465.:
.GLOBAL wr_ufsc_else_448.;
wr_ufsc_else_448.:
      R13 = DM(-60, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = DM(-62, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-62, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-52, I5);
      R0 = R0 - R12;
      DM(-52, I5) = R0;
      IF NE JUMP (PC, -0x195);                   // -> wr_ufsc_vloop_444.
      R0 = DM(2, I5);
      R1 = 0x358637bd;                  // 9.999999974752427e-07
      F0 = MAX(F0, F1);
      I12 = 0x82b9d2;                        // return address - 1: wr_ufsc_ret_467. - 1
      JUMP (PC, 0x25b0);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_467.;
wr_ufsc_ret_467.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F1 * F0;
      DM(22, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(9, I0) = R0;
      R0 = DM(-7, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x15);                   // -> wr_ufsc_else_468.
      R0 = 0x1;
      DM(9, I0) = R0;
      R0 = DM(-11, I5);
      I12 = 0x82b9ef;                        // return address - 1: wr_ufsc_ret_469. - 1
      JUMP (PC, 0x2593);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_469.;
wr_ufsc_ret_469.:
      R1 = DM(8, I0);
      F0 = F1 * F0;
      DM(-11, I5) = R0;
.GLOBAL wr_ufsc_else_468.;
wr_ufsc_else_468.:
      R0 = DM(1, I0);
      R1 = 0x1;
      R0 = MAX(R0, R1);
      R1 = 0x18;
      R0 = MIN(R0, R1);
      DM(-52, I5) = R0;
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
.GLOBAL wr_ufsc_vloop_470.;
wr_ufsc_vloop_470.:
      R12 = DM(-60, I5);
      I3 = R12;
      R12 = DM(-62, I5);
      I4 = R12;
      R0 = DM(-61, I5);
      R1 = 0x3;
      R1 = R0 AND R1;
      IF NE JUMP (PC, 0xd);                   // -> wr_ufsc_else_471.
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_ufsc_else_472.
      I12 = 0x82ba2c;                        // return address - 1: wr_ufsc_ret_473. - 1
      JUMP (PC, 0x2672);                         // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_ret_473.;
wr_ufsc_ret_473.:
.GLOBAL wr_ufsc_else_472.;
wr_ufsc_else_472.:
.GLOBAL wr_ufsc_else_471.;
wr_ufsc_else_471.:
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x33);                   // -> wr_ufsc_else_474.
      R0 = DM(3, I4);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x9);                   // -> wr_ufsc_else_475.
      R0 = R0 - R0;                     // 0.0
      DM(-40, I5) = R0;
      JUMP (PC, 0xa);                         // -> wr_ufsc_fi_476.
.GLOBAL wr_ufsc_else_475.;
wr_ufsc_else_475.:
      R0 = DM(2, I4);
      R1 = DM(22, I5);
      F0 = F0 * F1;
      DM(-40, I5) = R0;
.GLOBAL wr_ufsc_fi_476.;
wr_ufsc_fi_476.:
      R0 = DM(-40, I5);
      R1 = DM(8, I3);
      F0 = F0 * F1;
      DM(2, I4) = R0;
      R0 = DM(-40, I5);
      R1 = 0x41000000;                  // 8.0
      F0 = F0 * F1;
      DM(3, I4) = R0;
      R0 = DM(9, I0);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xa);                   // -> wr_ufsc_else_477.
      R0 = DM(9, I3);
      R1 = DM(-11, I5);
      F0 = F0 * F1;
      DM(9, I3) = R0;
.GLOBAL wr_ufsc_else_477.;
wr_ufsc_else_477.:
.GLOBAL wr_ufsc_else_474.;
wr_ufsc_else_474.:
      R13 = DM(-60, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = DM(-62, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-62, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-52, I5);
      R0 = R0 - R12;
      DM(-52, I5) = R0;
      IF NE JUMP (PC, -0x6f);                   // -> wr_ufsc_vloop_470.
      R12 = DM(-0x6efff998);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_run_driven.;
wr_ufsc_rt_run_driven.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff994) = R12;
      R0 = DM(-61, I5);
      R1 = 0x3;
      R1 = R0 AND R1;
      IF NE JUMP (PC, 0xd);                   // -> wr_ufsc_else_478.
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_ufsc_else_479.
      I12 = 0x82baa2;                        // return address - 1: wr_ufsc_ret_480. - 1
      JUMP (PC, 0x25fc);                         // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_ret_480.;
wr_ufsc_ret_480.:
.GLOBAL wr_ufsc_else_479.;
wr_ufsc_else_479.:
.GLOBAL wr_ufsc_else_478.;
wr_ufsc_else_478.:
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x366);                   // -> wr_ufsc_else_481.
      R0 = DM(-27, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x3c);                   // -> wr_ufsc_else_482.
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-20, I5);
      F0 = F0 - F1;
      R1 = 0x40c00000;                  // 6.0
      F0 = F1 * F0;
      R1 = 0x3fc00000;                  // 1.5
      F0 = F1 + F0;
      DM(25, I5) = R0;
      R0 = 0x40800000;                  // 4.0
      R1 = DM(-0x6fff0778);
      F0 = F0 * F1;
      R1 = 0x3fc00000;                  // 1.5
      R2 = DM(-20, I5);
      F1 = F1 * F2;
      R2 = 0x3f000000;                  // 0.5
      F1 = F2 + F1;
      F0 = F0 * F1;
      DM(3, I5) = R0;
      R0 = DM(591, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xc);                   // -> wr_ufsc_else_483.
      R0 = 0x3cf5c28f;                  // 0.029999999329447746
      R1 = DM(-0x6fff0778);
      F0 = F0 * F1;
      DM(3, I5) = R0;
.GLOBAL wr_ufsc_else_483.;
wr_ufsc_else_483.:
.GLOBAL wr_ufsc_else_482.;
wr_ufsc_else_482.:
      R0 = DM(-21, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x3c);                   // -> wr_ufsc_else_484.
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-20, I5);
      F0 = F0 - F1;
      R1 = 0x40c00000;                  // 6.0
      F0 = F1 * F0;
      R1 = 0x3fc00000;                  // 1.5
      F0 = F1 + F0;
      DM(26, I5) = R0;
      R0 = 0x40800000;                  // 4.0
      R1 = DM(-0x6fff0774);
      F0 = F0 * F1;
      R1 = 0x3fc00000;                  // 1.5
      R2 = DM(-20, I5);
      F1 = F1 * F2;
      R2 = 0x3f000000;                  // 0.5
      F1 = F2 + F1;
      F0 = F0 * F1;
      DM(4, I5) = R0;
      R0 = DM(705, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xc);                   // -> wr_ufsc_else_485.
      R0 = 0x3cf5c28f;                  // 0.029999999329447746
      R1 = DM(-0x6fff0774);
      F0 = F0 * F1;
      DM(4, I5) = R0;
.GLOBAL wr_ufsc_else_485.;
wr_ufsc_else_485.:
.GLOBAL wr_ufsc_else_484.;
wr_ufsc_else_484.:
      R0 = R0 - R0;                     // 0
      DM(-24, I5) = R0;
      R0 = DM(9, I0);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x18);                   // -> wr_ufsc_else_486.
      R0 = 0x1;
      DM(-24, I5) = R0;
      R0 = DM(-0x6fff0768);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xd);                   // -> wr_ufsc_else_487.
      R0 = DM(10, I0);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x7);                   // -> wr_ufsc_else_488.
      R0 = 0x2;
      DM(-24, I5) = R0;
.GLOBAL wr_ufsc_else_488.;
wr_ufsc_else_488.:
.GLOBAL wr_ufsc_else_487.;
wr_ufsc_else_487.:
.GLOBAL wr_ufsc_else_486.;
wr_ufsc_else_486.:
      R0 = DM(1, I0);
      R1 = 0x1;
      R0 = MAX(R0, R1);
      R1 = 0x18;
      R0 = MIN(R0, R1);
      DM(-10, I5) = R0;
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R10 = DM(-60, I5);
      R11 = DM(-62, I5);
      R9 = DM(-10, I5);
      R0 = -0x80000000;
.GLOBAL wr_ufsc_loop_489.;
wr_ufsc_loop_489.:
      I3 = R10;
      I1 = R11;
      R1 = DM(3, I1);
      R2 = DM(5, I3);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R12 = 0x28;
      R10 = R12 + R10;
      R12 = 0x14;
      R11 = R12 + R11;
      R9 = R9 - 1;
      IF NE JUMP (PC, -0x13);                   // -> wr_ufsc_loop_489.
      DM(2, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-48, I5) = R0;
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_490.;
wr_ufsc_loop_490.:
      R0 = DM(2, I5);
      R1 = 0x42200000;                  // 40.0
      F0 = F0 * F1;
      DM(-17, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(-53, I5) = R0;
      R0 = DM(-27, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x8c);                   // -> wr_ufsc_else_491.
      R0 = R0 - R0;                     // 0.0
      DM(-58, I5) = R0;
      R0 = DM(623, I2);
      R1 = DM(-48, I5);
      COMP(R1, R0);
      IF GE JUMP (PC, 0x80);                   // -> wr_ufsc_else_492.
      R0 = DM(591, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x52);                   // -> wr_ufsc_else_493.
      R0 = DM(32, I4);
      R1 = DM(-17, I5);
      F0 = F0 - F1;
      DM(-63, I5) = R0;
      R1 = DM(25, I5);
      F0 = F0 * F1;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x3f400000;                  // 0.75
      F0 = F0 + F1;
      DM(-57, I5) = R0;
      R1 = DM(-57, I5);
      F0 = F0 * F1;
      DM(-57, I5) = R0;
      R1 = DM(-57, I5);
      F0 = F0 * F1;
      R1 = 0x3f829cbc;                  // 1.0204081535339355
      F0 = MAX(F0, F1);
      R1 = 0x42c80000;                  // 100.0
      F0 = MIN(F0, F1);
      DM(-57, I5) = R0;
      I12 = 0x82bbdf;                        // return address - 1: wr_ufsc_ret_494. - 1
      JUMP (PC, 0x23a3);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_494.;
wr_ufsc_ret_494.:
      R1 = 0x3e800000;                  // 0.25
      F0 = F1 * F0;
      R1 = 0x3b23d70a;                  // 0.0024999999441206455
      F0 = MAX(F0, F1);
      R1 = 0x3e7ae148;                  // 0.24500000476837158
      F0 = MIN(F0, F1);
      DM(-57, I5) = R0;
      R0 = DM(-63, I5);
      R1 = DM(-57, I5);
      F0 = F0 * F1;
      R1 = DM(-64, I4);
      F0 = F0 * F1;
      R1 = DM(3, I5);
      F0 = F0 * F1;
      DM(-58, I5) = R0;
      JUMP (PC, 0x28);                         // -> wr_ufsc_fi_495.
.GLOBAL wr_ufsc_else_493.;
wr_ufsc_else_493.:
      R0 = DM(-17, I5);
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F0 * F1;
      R1 = DM(-64, I4);
      F0 = F1 - F0;
      DM(-63, I5) = R0;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x3f666666;                  // 0.8999999761581421
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      R1 = R1 - R1;                     // 0.0
      F0 = MAX(F1, F0);
      R1 = DM(-63, I5);
      F0 = F1 * F0;
      R1 = DM(3, I5);
      F0 = F0 * F1;
      DM(-58, I5) = R0;
.GLOBAL wr_ufsc_fi_495.;
wr_ufsc_fi_495.:
.GLOBAL wr_ufsc_else_492.;
wr_ufsc_else_492.:
.GLOBAL wr_ufsc_else_491.;
wr_ufsc_else_491.:
      R0 = DM(-27, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x7);                   // -> wr_ufsc_else_496.
      R0 = DM(-58, I5);
      DM(-53, I5) = R0;
.GLOBAL wr_ufsc_else_496.;
wr_ufsc_else_496.:
      R0 = DM(-21, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x8d);                   // -> wr_ufsc_else_497.
      R0 = R0 - R0;                     // 0.0
      DM(-58, I5) = R0;
      R0 = DM(737, I2);
      R1 = DM(-48, I5);
      COMP(R1, R0);
      IF GE JUMP (PC, 0x81);                   // -> wr_ufsc_else_498.
      R0 = DM(705, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x53);                   // -> wr_ufsc_else_499.
      R0 = DM(64, I4);
      R1 = DM(-17, I5);
      F0 = F0 - F1;
      DM(-63, I5) = R0;
      R1 = DM(26, I5);
      F0 = F0 * F1;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x3f400000;                  // 0.75
      F0 = F0 + F1;
      DM(-57, I5) = R0;
      R1 = DM(-57, I5);
      F0 = F0 * F1;
      DM(-57, I5) = R0;
      R1 = DM(-57, I5);
      F0 = F0 * F1;
      R1 = 0x3f829cbc;                  // 1.0204081535339355
      F0 = MAX(F0, F1);
      R1 = 0x42c80000;                  // 100.0
      F0 = MIN(F0, F1);
      DM(-57, I5) = R0;
      I12 = 0x82bc79;                        // return address - 1: wr_ufsc_ret_500. - 1
      JUMP (PC, 0x2309);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_500.;
wr_ufsc_ret_500.:
      R1 = 0x3e800000;                  // 0.25
      F0 = F1 * F0;
      R1 = 0x3b23d70a;                  // 0.0024999999441206455
      F0 = MAX(F0, F1);
      R1 = 0x3e7ae148;                  // 0.24500000476837158
      F0 = MIN(F0, F1);
      DM(-57, I5) = R0;
      R0 = DM(-63, I5);
      R1 = DM(-57, I5);
      F0 = F0 * F1;
      R1 = DM(-32, I4);
      F0 = F0 * F1;
      R1 = DM(4, I5);
      F0 = F0 * F1;
      DM(-58, I5) = R0;
      JUMP (PC, 0x28);                         // -> wr_ufsc_fi_501.
.GLOBAL wr_ufsc_else_499.;
wr_ufsc_else_499.:
      R0 = DM(-17, I5);
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F0 * F1;
      R1 = DM(-32, I4);
      F0 = F1 - F0;
      DM(-63, I5) = R0;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x3f666666;                  // 0.8999999761581421
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      R1 = R1 - R1;                     // 0.0
      F0 = MAX(F1, F0);
      R1 = DM(-63, I5);
      F0 = F1 * F0;
      R1 = DM(4, I5);
      F0 = F0 * F1;
      DM(-58, I5) = R0;
.GLOBAL wr_ufsc_fi_501.;
wr_ufsc_fi_501.:
.GLOBAL wr_ufsc_else_498.;
wr_ufsc_else_498.:
.GLOBAL wr_ufsc_else_497.;
wr_ufsc_else_497.:
      R0 = DM(-21, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x17);                   // -> wr_ufsc_else_502.
      R0 = DM(-27, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xd);                   // -> wr_ufsc_else_503.
      R0 = DM(-53, I5);
      R1 = DM(-58, I5);
      F0 = F0 + F1;
      DM(-53, I5) = R0;
      JUMP (PC, 0x7);                         // -> wr_ufsc_fi_504.
.GLOBAL wr_ufsc_else_503.;
wr_ufsc_else_503.:
      R0 = DM(-58, I5);
      DM(-53, I5) = R0;
.GLOBAL wr_ufsc_fi_504.;
wr_ufsc_fi_504.:
.GLOBAL wr_ufsc_else_502.;
wr_ufsc_else_502.:
      R0 = DM(-15, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xa);                   // -> wr_ufsc_else_505.
      R0 = DM(-53, I5);
      R1 = DM(0, I4);
      F0 = F0 + F1;
      DM(-53, I5) = R0;
.GLOBAL wr_ufsc_else_505.;
wr_ufsc_else_505.:
      R6 = DM(-48, I5);
      R6 = LSHIFT R6 BY 2;
      R12 = -0x6efffc14;
      R6 = R12 + R6;
      I1 = R6;
      R6 = DM(0, I1);
      R5 = DM(-53, I5);
      R13 = DM(-24, I5);
      R12 = 0x1;
      COMP(R13, R12);
      IF NE JUMP (PC, 0x43);                   // -> wr_ufsc_else_506.
      R10 = DM(-60, I5);
      R11 = DM(-62, I5);
      I3 = R10;
      I1 = R11;
      R9 = DM(-10, I5);
      R8 = -0x80000000;
      R4 = -0x80000000;
      R11 = 0x28;
      R0 = DM(4, I3);
      R1 = DM(5, I3);
      R2 = DM(I1, M6);
.GLOBAL wr_ufsc_loop_507.;
wr_ufsc_loop_507.:
      F7 = F2 * F1, R2 = DM(I1, M6);
      F1 = F1 - F7, F13 = DM(9, I3);
      F7 = F2 * F0, R2 = DM(I1, M6);
      F1 = F1 - F7;
      F7 = F2 * F5, R2 = DM(I1, M6);
      F1 = F1 + F7;
      R10 = R10 + R11;
      I3 = R10;
      F0 = F0 + F1, R3 = DM(I1, M6);
      F7 = F2 * F1, R2 = DM(I1, M6);
      F4 = F4 + F7, DM(-6, I3) = F0;
      F0 = F0 * F13, DM(-5, I3) = F1;
      F8 = F8 + F0, F1 = DM(5, I3);
      R0 = DM(4, I3);
      R9 = R9 - 1;
      IF NE JUMP (PC, -0x23);                   // -> wr_ufsc_loop_507.
      JUMP (PC, 0x85);                         // -> wr_ufsc_fi_508.
.GLOBAL wr_ufsc_else_506.;
wr_ufsc_else_506.:
      R13 = PASS R13;
      IF NE JUMP (PC, 0x40);                   // -> wr_ufsc_else_509.
      R10 = DM(-60, I5);
      R11 = DM(-62, I5);
      I3 = R10;
      I1 = R11;
      R9 = DM(-10, I5);
      R8 = -0x80000000;
      R4 = -0x80000000;
      R11 = 0x28;
      R0 = DM(4, I3);
      R1 = DM(5, I3);
      R2 = DM(I1, M6);
.GLOBAL wr_ufsc_loop_510.;
wr_ufsc_loop_510.:
      F7 = F2 * F1, R2 = DM(I1, M6);
      F1 = F1 - F7;
      F7 = F2 * F0, R2 = DM(I1, M6);
      F1 = F1 - F7;
      F7 = F2 * F5, R2 = DM(I1, M6);
      F1 = F1 + F7;
      R10 = R10 + R11;
      I3 = R10;
      F0 = F0 + F1, R3 = DM(I1, M6);
      F7 = F2 * F1, R2 = DM(I1, M6);
      F4 = F4 + F7, DM(-6, I3) = F0;
      F8 = F8 + F0, DM(-5, I3) = F1;
      R0 = DM(4, I3);
      R1 = DM(5, I3);
      R9 = R9 - 1;
      IF NE JUMP (PC, -0x20);                   // -> wr_ufsc_loop_510.
      JUMP (PC, 0x44);                         // -> wr_ufsc_fi_511.
.GLOBAL wr_ufsc_else_509.;
wr_ufsc_else_509.:
      R10 = DM(-60, I5);
      R11 = DM(-62, I5);
      I3 = R10;
      I1 = R11;
      R9 = DM(-10, I5);
      R8 = -0x80000000;
      R4 = -0x80000000;
      R11 = 0x28;
      R0 = DM(4, I3);
      R1 = DM(5, I3);
      R2 = DM(I1, M6);
.GLOBAL wr_ufsc_loop_512.;
wr_ufsc_loop_512.:
      F7 = F2 * F1, R2 = DM(I1, M6);
      F1 = F1 - F7, F13 = DM(9, I3);
      F7 = F2 * F0, R2 = DM(I1, M6);
      F1 = F1 - F7;
      F7 = F2 * F5, R2 = DM(I1, M6);
      F1 = F1 + F7;
      R10 = R10 + R11;
      I3 = R10;
      F0 = F0 + F1, R3 = DM(I1, M6);
      F7 = F2 * F1, R2 = DM(I1, M6);
      F4 = F4 + F7, DM(-6, I3) = F0;
      F13 = F13 - F3;
      F13 = F13 * F6;
      F13 = F3 + F13;
      F0 = F0 * F13, DM(-5, I3) = F1;
      F8 = F8 + F0, F1 = DM(5, I3);
      R0 = DM(4, I3);
      R9 = R9 - 1;
      IF NE JUMP (PC, -0x27);                   // -> wr_ufsc_loop_512.
.GLOBAL wr_ufsc_fi_511.;
wr_ufsc_fi_511.:
.GLOBAL wr_ufsc_fi_508.;
wr_ufsc_fi_508.:
      DM(2, I5) = R4;
      F0 = PASS F8;
      DM(-64, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-48, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-48, I5) = R0;
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x249);                   // -> wr_ufsc_loop_490.
      R0 = -0x6efffe94;
      DM(-32, I5) = R0;
      R12 = DM(-59, I5);
      I0 = R12;
      R0 = DM(-32, I5);
      I1 = R0;
      R5 = DM(I1, M6);
      R6 = 0x7fffffff;
      R5 = R5 AND R6;
      R10 = 0x1f;
.GLOBAL wr_ufsc_loop_513.;
wr_ufsc_loop_513.:
      R7 = DM(I1, M6);
      R7 = R7 AND R6;
      F5 = MAX(F5, F7);
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x5);                   // -> wr_ufsc_loop_513.
      DM(-43, I5) = R5;
      R0 = DM(6, I0);
      R1 = DM(-43, I5);
      F0 = MAX(F0, F1);
      DM(6, I0) = R0;
      I12 = 0x82be03;                        // return address - 1: wr_ufsc_ret_514. - 1
      JUMP (PC, 0x217f);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_514.;
wr_ufsc_ret_514.:
      R1 = DM(-43, I5);
      F0 = F1 * F0;
      DM(7, I0) = R0;
      JUMP (PC, 0x10);                         // -> wr_ufsc_fi_515.
.GLOBAL wr_ufsc_else_481.;
wr_ufsc_else_481.:
      R0 = -0x6efffe94;
      I1 = R0;
      R5 = R5 - R5;                     // 0
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_516.;
wr_ufsc_loop_516.:
      DM(I1, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x2);                   // -> wr_ufsc_loop_516.
.GLOBAL wr_ufsc_fi_515.;
wr_ufsc_fi_515.:
      R12 = DM(-0x6efff994);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_run_body.;
wr_ufsc_rt_run_body.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff990) = R12;
      R0 = DM(-32, I5);
      I1 = R0;
      R5 = -0x80000000;
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_517.;
wr_ufsc_loop_517.:
      DM(I1, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x2);                   // -> wr_ufsc_loop_517.
      R0 = R0 - R0;                     // 0
      DM(-24, I5) = R0;
      R0 = DM(9, I0);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x18);                   // -> wr_ufsc_else_518.
      R0 = 0x1;
      DM(-24, I5) = R0;
      R0 = DM(-0x6fff0768);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xd);                   // -> wr_ufsc_else_519.
      R0 = DM(10, I0);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x7);                   // -> wr_ufsc_else_520.
      R0 = 0x2;
      DM(-24, I5) = R0;
.GLOBAL wr_ufsc_else_520.;
wr_ufsc_else_520.:
.GLOBAL wr_ufsc_else_519.;
wr_ufsc_else_519.:
.GLOBAL wr_ufsc_else_518.;
wr_ufsc_else_518.:
      R0 = DM(1, I0);
      R1 = 0x1;
      R0 = MAX(R0, R1);
      R1 = 0x18;
      R0 = MIN(R0, R1);
      DM(-52, I5) = R0;
      R13 = DM(-59, I5);
      R12 = 0x30;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = -0x6efffb94;
      DM(-62, I5) = R13;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
.GLOBAL wr_ufsc_vloop_521.;
wr_ufsc_vloop_521.:
      R12 = DM(-60, I5);
      I3 = R12;
      R12 = DM(-62, I5);
      I4 = R12;
      R0 = DM(-61, I5);
      R1 = 0x3;
      R1 = R0 AND R1;
      IF NE JUMP (PC, 0xd);                   // -> wr_ufsc_else_522.
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_ufsc_else_523.
      I12 = 0x82be88;                        // return address - 1: wr_ufsc_ret_524. - 1
      JUMP (PC, 0x2216);                         // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_ret_524.;
wr_ufsc_ret_524.:
.GLOBAL wr_ufsc_else_523.;
wr_ufsc_else_523.:
.GLOBAL wr_ufsc_else_522.;
wr_ufsc_else_522.:
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x18c);                   // -> wr_ufsc_else_525.
      R0 = DM(4, I3);
      R1 = DM(5, I3);
      R2 = DM(0, I4);
      R3 = DM(1, I4);
      R4 = DM(2, I4);
      R5 = DM(9, I3);
      R6 = DM(4, I4);
      F6 = F5 - F6;
      R7 = DM(4, I4);
      R12 = DM(21, I5);
      I4 = R12;
      R12 = DM(-32, I5);
      I1 = R12;
      R12 = DM(-6, I5);
      R12 = PASS R12;
      IF EQ JUMP (PC, 0xbe);                   // -> wr_ufsc_else_526.
      R12 = DM(-24, I5);
      R13 = 0x1;
      COMP(R12, R13);
      IF NE JUMP (PC, 0x3d);                   // -> wr_ufsc_else_527.
      F8 = PASS F1;
      F6 = PASS F4;
      F4 = PASS F3;
      R12 = DM(-32, I5);
      I2 = R12;
      R10 = 0x10;
      R11 = 0x1;
.GLOBAL wr_ufsc_loop_528.;
wr_ufsc_loop_528.:
      F12 = F2 * F8;
      R1 = DM(I4, M6);
      F13 = F0 * F4, F9 = F8 - F12, R15 = DM(I2, M6);
      F14 = F1 * F6, F9 = F9 - F13;
      R1 = DM(I4, M6);
      F8 = F9 + F14;
      F0 = F0 + F8;
      F12 = F2 * F8;
      F13 = F0 * F4, F9 = F8 - F12;
      F14 = F1 * F6, F9 = F9 - F13;
      F9 = F0 * F5, F8 = F9 + F14;
      F0 = F0 + F8, R13 = DM(I2, M6);
      F3 = F0 * F5, F15 = F9 + F15;
      F13 = F13 + F3, DM(I1, M6) = R15;
      R10 = R10 - R11, DM(I1, M6) = R13;
      IF NE JUMP (PC, -0x24);                   // -> wr_ufsc_loop_528.
      F1 = PASS F8;
      JUMP (PC, 0x79);                         // -> wr_ufsc_fi_529.
.GLOBAL wr_ufsc_else_527.;
wr_ufsc_else_527.:
      R13 = 0x2;
      COMP(R12, R13);
      IF NE JUMP (PC, 0x3f);                   // -> wr_ufsc_else_530.
      F5 = PASS F7;
      R12 = -0x6efffc14;
      I2 = R12;
      R10 = 0x10;
.GLOBAL wr_ufsc_loop_531.;
wr_ufsc_loop_531.:
      F7 = F2 * F1;
      F1 = F1 - F7;
      F7 = F3 * F0;
      F1 = F1 - F7;
      R8 = DM(I4, M6);
      F7 = F4 * F8;
      F1 = F1 + F7;
      F0 = F0 + F1;
      R12 = DM(I2, M6);
      F12 = F6 * F12;
      F12 = F5 + F12;
      F7 = F0 * F12;
      R9 = DM(0, I1);
      F9 = F9 + F7;
      DM(I1, M6) = F9;
      F7 = F2 * F1;
      F1 = F1 - F7;
      F7 = F3 * F0;
      F1 = F1 - F7;
      R8 = DM(I4, M6);
      F7 = F4 * F8;
      F1 = F1 + F7;
      F0 = F0 + F1;
      R12 = DM(I2, M6);
      F12 = F6 * F12;
      F12 = F5 + F12;
      F7 = F0 * F12;
      R9 = DM(0, I1);
      F9 = F9 + F7;
      DM(I1, M6) = F9;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x2d);                   // -> wr_ufsc_loop_531.
      JUMP (PC, 0x37);                         // -> wr_ufsc_fi_532.
.GLOBAL wr_ufsc_else_530.;
wr_ufsc_else_530.:
      F8 = PASS F1;
      F6 = PASS F4;
      F4 = PASS F3;
      R12 = DM(-32, I5);
      I2 = R12;
      R10 = 0x10;
      R11 = 0x1;
.GLOBAL wr_ufsc_loop_533.;
wr_ufsc_loop_533.:
      F12 = F2 * F8;
      R1 = DM(I4, M6);
      F13 = F0 * F4, F9 = F8 - F12, R15 = DM(I2, M6);
      F14 = F1 * F6, F9 = F9 - F13;
      R1 = DM(I4, M6);
      F8 = F9 + F14;
      F0 = F0 + F8;
      F12 = F2 * F8;
      F13 = F0 * F4, F9 = F8 - F12;
      F14 = F1 * F6, F9 = F9 - F13;
      F8 = F9 + F14;
      F15 = F15 + F0, R12 = DM(I2, M6);
      F0 = F0 + F8;
      F12 = F12 + F0, DM(I1, M6) = R15;
      R10 = R10 - R11, DM(I1, M6) = R12;
      IF NE JUMP (PC, -0x21);                   // -> wr_ufsc_loop_533.
      F1 = PASS F8;
.GLOBAL wr_ufsc_fi_532.;
wr_ufsc_fi_532.:
.GLOBAL wr_ufsc_fi_529.;
wr_ufsc_fi_529.:
      JUMP (PC, 0xa5);                         // -> wr_ufsc_fi_534.
.GLOBAL wr_ufsc_else_526.;
wr_ufsc_else_526.:
      R12 = DM(-24, I5);
      R13 = 0x1;
      COMP(R12, R13);
      IF NE JUMP (PC, 0x36);                   // -> wr_ufsc_else_535.
      F8 = PASS F1;
      F6 = PASS F4;
      F4 = PASS F3;
      R12 = DM(-32, I5);
      I2 = R12;
      R10 = 0x10;
      R11 = 0x1;
.GLOBAL wr_ufsc_loop_536.;
wr_ufsc_loop_536.:
      F12 = F2 * F8, R15 = DM(I2, M6);
      F13 = F0 * F4, F9 = F8 - F12;
      F8 = F9 - F13;
      F0 = F0 + F8;
      F12 = F2 * F8;
      F13 = F0 * F4, F9 = F8 - F12;
      F9 = F0 * F5, F8 = F9 - F13;
      F0 = F0 + F8, R13 = DM(I2, M6);
      F3 = F0 * F5, F15 = F9 + F15;
      F13 = F13 + F3, DM(I1, M6) = R15;
      R10 = R10 - R11, DM(I1, M6) = R13;
      IF NE JUMP (PC, -0x1d);                   // -> wr_ufsc_loop_536.
      F1 = PASS F8;
      JUMP (PC, 0x6a);                         // -> wr_ufsc_fi_537.
.GLOBAL wr_ufsc_else_535.;
wr_ufsc_else_535.:
      R13 = 0x2;
      COMP(R12, R13);
      IF NE JUMP (PC, 0x37);                   // -> wr_ufsc_else_538.
      F5 = PASS F7;
      R12 = -0x6efffc14;
      I2 = R12;
      R10 = 0x10;
.GLOBAL wr_ufsc_loop_539.;
wr_ufsc_loop_539.:
      F7 = F2 * F1;
      F1 = F1 - F7;
      F7 = F3 * F0;
      F1 = F1 - F7;
      F0 = F0 + F1;
      R12 = DM(I2, M6);
      F12 = F6 * F12;
      F12 = F5 + F12;
      F7 = F0 * F12;
      R9 = DM(0, I1);
      F9 = F9 + F7;
      DM(I1, M6) = F9;
      F7 = F2 * F1;
      F1 = F1 - F7;
      F7 = F3 * F0;
      F1 = F1 - F7;
      F0 = F0 + F1;
      R12 = DM(I2, M6);
      F12 = F6 * F12;
      F12 = F5 + F12;
      F7 = F0 * F12;
      R9 = DM(0, I1);
      F9 = F9 + F7;
      DM(I1, M6) = F9;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x25);                   // -> wr_ufsc_loop_539.
      JUMP (PC, 0x30);                         // -> wr_ufsc_fi_540.
.GLOBAL wr_ufsc_else_538.;
wr_ufsc_else_538.:
      F8 = PASS F1;
      F6 = PASS F4;
      F4 = PASS F3;
      R12 = DM(-32, I5);
      I2 = R12;
      R10 = 0x10;
      R11 = 0x1;
.GLOBAL wr_ufsc_loop_541.;
wr_ufsc_loop_541.:
      F12 = F2 * F8, R15 = DM(I2, M6);
      F13 = F0 * F4, F9 = F8 - F12;
      F8 = F9 - F13;
      F0 = F0 + F8;
      F12 = F2 * F8;
      F13 = F0 * F4, F9 = F8 - F12;
      F15 = F15 + F0, R12 = DM(I2, M6);
      F8 = F9 - F13;
      F0 = F0 + F8;
      F12 = F12 + F0, DM(I1, M6) = R15;
      R10 = R10 - R11, DM(I1, M6) = R12;
      IF NE JUMP (PC, -0x1a);                   // -> wr_ufsc_loop_541.
      F1 = PASS F8;
.GLOBAL wr_ufsc_fi_540.;
wr_ufsc_fi_540.:
.GLOBAL wr_ufsc_fi_537.;
wr_ufsc_fi_537.:
.GLOBAL wr_ufsc_fi_534.;
wr_ufsc_fi_534.:
      R12 = DM(-56, I5);
      I2 = R12;
      R12 = DM(-60, I5);
      I3 = R12;
      DM(4, I3) = R0;
      DM(5, I3) = R1;
.GLOBAL wr_ufsc_else_525.;
wr_ufsc_else_525.:
      R13 = DM(-60, I5);
      R12 = 0x28;
      R13 = R12 + R13;
      DM(-60, I5) = R13;
      R13 = DM(-62, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-62, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R0 = DM(-52, I5);
      R0 = R0 - R12;
      DM(-52, I5) = R0;
      IF NE JUMP (PC, -0x1c8);                   // -> wr_ufsc_vloop_521.
      R12 = DM(-59, I5);
      I0 = R12;
      R0 = DM(-32, I5);
      I1 = R0;
      R5 = DM(I1, M6);
      R6 = 0x7fffffff;
      R5 = R5 AND R6;
      R10 = 0x1f;
.GLOBAL wr_ufsc_loop_542.;
wr_ufsc_loop_542.:
      R7 = DM(I1, M6);
      R7 = R7 AND R6;
      F5 = MAX(F5, F7);
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x5);                   // -> wr_ufsc_loop_542.
      DM(-43, I5) = R5;
      R0 = DM(6, I0);
      R1 = DM(-43, I5);
      F0 = MAX(F0, F1);
      DM(6, I0) = R0;
      I12 = 0x82c05f;                        // return address - 1: wr_ufsc_ret_543. - 1
      JUMP (PC, 0x1f23);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_543.;
wr_ufsc_ret_543.:
      R1 = DM(-43, I5);
      F0 = F1 * F0;
      DM(7, I0) = R0;
      R12 = DM(-0x6efff990);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_click.;
wr_ufsc_rt_click.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff98c) = R12;
      R13 = DM(-56, I5);
      R12 = 0xccc;
      R13 = R12 + R13;
      I3 = R13;
      R0 = -0x6efffd94;
      I1 = R0;
      R5 = R5 - R5;                     // 0
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_544.;
wr_ufsc_loop_544.:
      DM(I1, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x2);                   // -> wr_ufsc_loop_544.
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_545.;
wr_ufsc_loop_545.:
      R0 = DM(1, I3);
      R1 = DM(2, I3);
      COMP(R0, R1);
      IF GE JUMP (PC, 0x11f);                   // -> wr_ufsc_else_546.
      R0 = DM(0, I3);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x76);                   // -> wr_ufsc_else_547.
      R0 = DM(1, I3);
      DM(-35, I5) = R0;
      R12 = -0x1;
      R0 = R12 + R0;
      DM(-34, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(-63, I5) = R0;
      R0 = DM(-35, I5);
      R1 = DM(4, I3);
      COMP(R0, R1);
      IF GE JUMP (PC, 0x26);                   // -> wr_ufsc_else_548.
      R0 = PASS R0;
      IF LT JUMP (PC, 0x22);                   // -> wr_ufsc_else_549.
      R0 = DM(-35, I5);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = DM(5, I3);
      F0 = F0 * F1;
      R1 = 0x43800000;                  // 256.0
      F0 = F0 * F1;
      R1 = 0x42800000;                  // 64.0
      F0 = F0 + F1;
      I12 = 0x82c0cc;                        // return address - 1: wr_ufsc_ret_550. - 1
      JUMP (PC, 0x1fa4);                         // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_550.;
wr_ufsc_ret_550.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F1 * F0;
      F0 = F1 - F0;
      DM(-63, I5) = R0;
.GLOBAL wr_ufsc_else_549.;
wr_ufsc_else_549.:
.GLOBAL wr_ufsc_else_548.;
wr_ufsc_else_548.:
      R0 = R0 - R0;                     // 0.0
      DM(-57, I5) = R0;
      R0 = DM(-34, I5);
      R1 = DM(4, I3);
      COMP(R0, R1);
      IF GE JUMP (PC, 0x26);                   // -> wr_ufsc_else_551.
      R0 = PASS R0;
      IF LT JUMP (PC, 0x22);                   // -> wr_ufsc_else_552.
      R0 = DM(-34, I5);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = DM(5, I3);
      F0 = F0 * F1;
      R1 = 0x43800000;                  // 256.0
      F0 = F0 * F1;
      R1 = 0x42800000;                  // 64.0
      F0 = F0 + F1;
      I12 = 0x82c0fa;                        // return address - 1: wr_ufsc_ret_553. - 1
      JUMP (PC, 0x1f76);                         // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_553.;
wr_ufsc_ret_553.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F1 * F0;
      F0 = F1 - F0;
      DM(-57, I5) = R0;
.GLOBAL wr_ufsc_else_552.;
wr_ufsc_else_552.:
.GLOBAL wr_ufsc_else_551.;
wr_ufsc_else_551.:
      R0 = DM(-63, I5);
      R1 = DM(-57, I5);
      F0 = F0 - F1;
      R1 = DM(6, I3);
      F0 = F0 * F1;
      DM(-54, I5) = R0;
      JUMP (PC, 0x97);                         // -> wr_ufsc_fi_554.
.GLOBAL wr_ufsc_else_547.;
wr_ufsc_else_547.:
      R0 = DM(0, I3);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x2b);                   // -> wr_ufsc_else_555.
      R0 = DM(12, I3);
      R1 = 0x43800000;                  // 256.0
      F0 = F0 * F1;
      I12 = 0x82c124;                        // return address - 1: wr_ufsc_ret_556. - 1
      JUMP (PC, 0x1f4c);                         // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_556.;
wr_ufsc_ret_556.:
      R1 = DM(13, I3);
      F0 = F0 * F1;
      DM(-54, I5) = R0;
      R0 = DM(12, I3);
      R1 = DM(7, I3);
      F0 = F0 + F1;
      I12 = 0x82c134;                        // return address - 1: wr_ufsc_ret_557. - 1
      JUMP (PC, 0x1f25);                         // -> wr_ufsc_sub_frac.
.GLOBAL wr_ufsc_ret_557.;
wr_ufsc_ret_557.:
      DM(12, I3) = R0;
      R0 = DM(13, I3);
      R1 = DM(8, I3);
      F0 = F0 * F1;
      DM(13, I3) = R0;
      JUMP (PC, 0x67);                         // -> wr_ufsc_fi_558.
.GLOBAL wr_ufsc_else_555.;
wr_ufsc_else_555.:
      R0 = DM(0, I3);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x25);                   // -> wr_ufsc_else_559.
      I12 = 0x82c14e;                        // return address - 1: wr_ufsc_ret_560. - 1
      JUMP (PC, 0x1dec);                         // -> wr_ufsc_sub_vgauss.
.GLOBAL wr_ufsc_ret_560.;
wr_ufsc_ret_560.:
      DM(-63, I5) = R0;
      R1 = DM(11, I3);
      F0 = F0 - F1;
      R1 = DM(13, I3);
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      DM(-54, I5) = R0;
      R0 = DM(-63, I5);
      DM(11, I3) = R0;
      R0 = DM(13, I3);
      R1 = DM(8, I3);
      F0 = F0 * F1;
      DM(13, I3) = R0;
      JUMP (PC, 0x3d);                         // -> wr_ufsc_fi_561.
.GLOBAL wr_ufsc_else_559.;
wr_ufsc_else_559.:
      R0 = 0x42480000;                  // 50.0
      R1 = DM(10, I3);
      F0 = F0 * F1;
      R1 = 0x42200000;                  // 40.0
      F0 = F1 + F0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      R1 = DM(12, I3);
      F0 = F1 + F0;
      I12 = 0x82c183;                        // return address - 1: wr_ufsc_ret_562. - 1
      JUMP (PC, 0x1ed6);                         // -> wr_ufsc_sub_frac.
.GLOBAL wr_ufsc_ret_562.;
wr_ufsc_ret_562.:
      DM(12, I3) = R0;
      R0 = DM(10, I3);
      R1 = DM(9, I3);
      F0 = F0 * F1;
      DM(10, I3) = R0;
      R0 = DM(12, I3);
      R1 = 0x43800000;                  // 256.0
      F0 = F0 * F1;
      I12 = 0x82c198;                        // return address - 1: wr_ufsc_ret_563. - 1
      JUMP (PC, 0x1ed8);                         // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_563.;
wr_ufsc_ret_563.:
      R1 = DM(13, I3);
      F0 = F0 * F1;
      DM(-54, I5) = R0;
      R0 = DM(13, I3);
      R1 = DM(8, I3);
      F0 = F0 * F1;
      DM(13, I3) = R0;
.GLOBAL wr_ufsc_fi_561.;
wr_ufsc_fi_561.:
.GLOBAL wr_ufsc_fi_558.;
wr_ufsc_fi_558.:
.GLOBAL wr_ufsc_fi_554.;
wr_ufsc_fi_554.:
      R0 = DM(-54, I5);
      R1 = DM(3, I3);
      F0 = F0 * F1;
      DM(0, I4) = R0;
      R8 = DM(1, I3);
      R12 = 0x1;
      R8 = R12 + R8;
      DM(1, I3) = R8;
.GLOBAL wr_ufsc_else_546.;
wr_ufsc_else_546.:
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x12a);                   // -> wr_ufsc_loop_545.
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_564.;
wr_ufsc_loop_564.:
      R0 = DM(32, I4);
      R1 = DM(0, I4);
      F0 = F0 + F1;
      DM(32, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0xd);                   // -> wr_ufsc_loop_564.
      R12 = DM(-0x6efff98c);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_post.;
wr_ufsc_rt_post.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff988) = R12;
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x8b3);                   // -> wr_ufsc_else_565.
      R0 = R0 - R0;                     // 0
      DM(232, I5) = R0;
      R0 = DM(7, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x8);                   // -> wr_ufsc_else_566.
      R0 = 0x1;
      DM(232, I5) = R0;
.GLOBAL wr_ufsc_else_566.;
wr_ufsc_else_566.:
      R0 = DM(-16, I5);
      R1 = 0x42c80000;                  // 100.0
      F0 = MIN(F0, F1);
      R1 = -0x4803deeb;                 // -3.0056145988055505e-05
      F0 = F1 * F0;
      I12 = 0x82c209;                        // return address - 1: wr_ufsc_ret_567. - 1
      JUMP (PC, 0x1c96);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_567.;
wr_ufsc_ret_567.:
      DM(231, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-47, I5) = R0;
      R0 = DM(-0x6fff07b4);
      R0 = PASS R0;
      IF LE JUMP (PC, 0x7);                   // -> wr_ufsc_else_568.
      R0 = 0x1;
      DM(-47, I5) = R0;
.GLOBAL wr_ufsc_else_568.;
wr_ufsc_else_568.:
      R0 = DM(34, I2);
      DM(223, I5) = R0;
      I12 = 0x82c225;                        // return address - 1: wr_ufsc_rret_569. - 1
      JUMP (PC, 0xc7e);                         // -> wr_ufsc_rt_lvstep.
.GLOBAL wr_ufsc_rret_569.;
wr_ufsc_rret_569.:
      R0 = DM(224, I5);
      DM(34, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(220, I5) = R0;
      R0 = DM(41, I2);
      DM(225, I5) = R0;
      R0 = DM(48, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xf);                   // -> wr_ufsc_else_570.
      R0 = DM(232, I5);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x8);                   // -> wr_ufsc_else_571.
      R0 = 0x1;
      DM(220, I5) = R0;
.GLOBAL wr_ufsc_else_571.;
wr_ufsc_else_571.:
.GLOBAL wr_ufsc_else_570.;
wr_ufsc_else_570.:
      R0 = DM(-47, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xc);                   // -> wr_ufsc_else_572.
      R0 = DM(-0x6fff0724);
      DM(41, I2) = R0;
      R0 = 0x1;
      DM(48, I2) = R0;
.GLOBAL wr_ufsc_else_572.;
wr_ufsc_else_572.:
      R0 = DM(41, I2);
      DM(219, I5) = R0;
      R0 = DM(220, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x11);                   // -> wr_ufsc_else_573.
      R0 = DM(225, I5);
      R1 = DM(219, I5);
      COMP(F0, F1);
      IF NE JUMP (PC, 0x7);                   // -> wr_ufsc_else_574.
      R0 = R0 - R0;                     // 0
      DM(220, I5) = R0;
.GLOBAL wr_ufsc_else_574.;
wr_ufsc_else_574.:
.GLOBAL wr_ufsc_else_573.;
wr_ufsc_else_573.:
      R0 = DM(223, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0xd0);                   // -> wr_ufsc_else_575.
      R0 = DM(224, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x6);                   // -> wr_ufsc_else_576.
      JUMP (PC, 0xc2);                         // -> wr_ufsc_fi_577.
.GLOBAL wr_ufsc_else_576.;
wr_ufsc_else_576.:
      R0 = DM(-61, I5);
      R1 = 0x3;
      R1 = R0 AND R1;
      IF NE JUMP (PC, 0xd);                   // -> wr_ufsc_else_578.
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_ufsc_else_579.
      I12 = 0x82c294;                        // return address - 1: wr_ufsc_ret_580. - 1
      JUMP (PC, 0x1e0a);                         // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_ret_580.;
wr_ufsc_ret_580.:
.GLOBAL wr_ufsc_else_579.;
wr_ufsc_else_579.:
.GLOBAL wr_ufsc_else_578.;
wr_ufsc_else_578.:
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0xa2);                   // -> wr_ufsc_else_581.
      R0 = DM(-42, I5);
      R1 = 0x3fb4fdf4;                  // 1.4140000343322754
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-54, I5) = R0;
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_582.;
wr_ufsc_loop_582.:
      R0 = DM(220, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x18);                   // -> wr_ufsc_else_583.
      R0 = DM(219, I5);
      R1 = DM(225, I5);
      F0 = F0 - F1;
      R1 = DM(96, I4);
      F0 = F0 * F1;
      R1 = DM(225, I5);
      F0 = F1 + F0;
      DM(-63, I5) = R0;
      JUMP (PC, 0x8);                         // -> wr_ufsc_fi_584.
.GLOBAL wr_ufsc_else_583.;
wr_ufsc_else_583.:
      R0 = DM(219, I5);
      DM(-63, I5) = R0;
.GLOBAL wr_ufsc_fi_584.;
wr_ufsc_fi_584.:
      R0 = DM(24, I2);
      R1 = 0x9;
      COMP(R0, R1);
      IF EQ JUMP (PC, 0xe);                   // -> wr_ufsc_else_585.
      R0 = DM(-32, I4);
      R1 = 0x41000000;                  // 8.0
      F0 = F0 * F1;
      DM(-58, I5) = R0;
      JUMP (PC, 0x1e);                         // -> wr_ufsc_fi_586.
.GLOBAL wr_ufsc_else_585.;
wr_ufsc_else_585.:
      R0 = DM(17, I2);
      R1 = 0x43800000;                  // 256.0
      F0 = F0 * F1;
      I12 = 0x82c2f0;                        // return address - 1: wr_ufsc_ret_587. - 1
      JUMP (PC, 0x1d80);                         // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_587.;
wr_ufsc_ret_587.:
      DM(-58, I5) = R0;
      R0 = DM(17, I2);
      R1 = DM(-54, I5);
      F0 = F0 + F1;
      I12 = 0x82c2fd;                        // return address - 1: wr_ufsc_ret_588. - 1
      JUMP (PC, 0x1d5c);                         // -> wr_ufsc_sub_frac.
.GLOBAL wr_ufsc_ret_588.;
wr_ufsc_ret_588.:
      DM(17, I2) = R0;
.GLOBAL wr_ufsc_fi_586.;
wr_ufsc_fi_586.:
      R0 = DM(-64, I4);
      R1 = 0x41000000;                  // 8.0
      F0 = F0 * F1;
      I12 = 0x82c30b;                        // return address - 1: wr_ufsc_ret_589. - 1
      JUMP (PC, 0x1bd7);                         // -> wr_ufsc_sub_tanh.
.GLOBAL wr_ufsc_ret_589.;
wr_ufsc_ret_589.:
      R1 = DM(-58, I5);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x82c317;                        // return address - 1: wr_ufsc_ret_590. - 1
      JUMP (PC, 0x1bcb);                         // -> wr_ufsc_sub_tanh.
.GLOBAL wr_ufsc_ret_590.;
wr_ufsc_ret_590.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      R1 = 0x3e800000;                  // 0.25
      R2 = DM(-63, I5);
      F1 = F1 * F2;
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(-63, I5);
      F1 = F1 - F2;
      R2 = DM(32, I4);
      F1 = F2 * F1;
      F0 = F1 + F0;
      DM(0, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x87);                   // -> wr_ufsc_loop_582.
.GLOBAL wr_ufsc_else_581.;
wr_ufsc_else_581.:
      I12 = 0x82c340;                        // return address - 1: wr_ufsc_rret_591. - 1
      JUMP (PC, 0xbb4);                         // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_rret_591.;
wr_ufsc_rret_591.:
.GLOBAL wr_ufsc_fi_577.;
wr_ufsc_fi_577.:
      JUMP (PC, 0xc2);                         // -> wr_ufsc_fi_592.
.GLOBAL wr_ufsc_else_575.;
wr_ufsc_else_575.:
      R0 = DM(-61, I5);
      R1 = 0x3;
      R1 = R0 AND R1;
      IF NE JUMP (PC, 0xd);                   // -> wr_ufsc_else_593.
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_ufsc_else_594.
      I12 = 0x82c356;                        // return address - 1: wr_ufsc_ret_595. - 1
      JUMP (PC, 0x1d48);                         // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_ret_595.;
wr_ufsc_ret_595.:
.GLOBAL wr_ufsc_else_594.;
wr_ufsc_else_594.:
.GLOBAL wr_ufsc_else_593.;
wr_ufsc_else_593.:
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0xa2);                   // -> wr_ufsc_else_596.
      R0 = DM(-42, I5);
      R1 = 0x3fb4fdf4;                  // 1.4140000343322754
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-54, I5) = R0;
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_597.;
wr_ufsc_loop_597.:
      R0 = DM(220, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x18);                   // -> wr_ufsc_else_598.
      R0 = DM(219, I5);
      R1 = DM(225, I5);
      F0 = F0 - F1;
      R1 = DM(96, I4);
      F0 = F0 * F1;
      R1 = DM(225, I5);
      F0 = F1 + F0;
      DM(-63, I5) = R0;
      JUMP (PC, 0x8);                         // -> wr_ufsc_fi_599.
.GLOBAL wr_ufsc_else_598.;
wr_ufsc_else_598.:
      R0 = DM(219, I5);
      DM(-63, I5) = R0;
.GLOBAL wr_ufsc_fi_599.;
wr_ufsc_fi_599.:
      R0 = DM(24, I2);
      R1 = 0x9;
      COMP(R0, R1);
      IF EQ JUMP (PC, 0xe);                   // -> wr_ufsc_else_600.
      R0 = DM(-32, I4);
      R1 = 0x41000000;                  // 8.0
      F0 = F0 * F1;
      DM(-58, I5) = R0;
      JUMP (PC, 0x1e);                         // -> wr_ufsc_fi_601.
.GLOBAL wr_ufsc_else_600.;
wr_ufsc_else_600.:
      R0 = DM(17, I2);
      R1 = 0x43800000;                  // 256.0
      F0 = F0 * F1;
      I12 = 0x82c3b2;                        // return address - 1: wr_ufsc_ret_602. - 1
      JUMP (PC, 0x1cbe);                         // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_602.;
wr_ufsc_ret_602.:
      DM(-58, I5) = R0;
      R0 = DM(17, I2);
      R1 = DM(-54, I5);
      F0 = F0 + F1;
      I12 = 0x82c3bf;                        // return address - 1: wr_ufsc_ret_603. - 1
      JUMP (PC, 0x1c9a);                         // -> wr_ufsc_sub_frac.
.GLOBAL wr_ufsc_ret_603.;
wr_ufsc_ret_603.:
      DM(17, I2) = R0;
.GLOBAL wr_ufsc_fi_601.;
wr_ufsc_fi_601.:
      R0 = DM(-64, I4);
      R1 = 0x41000000;                  // 8.0
      F0 = F0 * F1;
      I12 = 0x82c3cd;                        // return address - 1: wr_ufsc_ret_604. - 1
      JUMP (PC, 0x1b15);                         // -> wr_ufsc_sub_tanh.
.GLOBAL wr_ufsc_ret_604.;
wr_ufsc_ret_604.:
      R1 = DM(-58, I5);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x82c3d9;                        // return address - 1: wr_ufsc_ret_605. - 1
      JUMP (PC, 0x1b09);                         // -> wr_ufsc_sub_tanh.
.GLOBAL wr_ufsc_ret_605.;
wr_ufsc_ret_605.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      R1 = 0x3e800000;                  // 0.25
      R2 = DM(-63, I5);
      F1 = F1 * F2;
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(-63, I5);
      F1 = F1 - F2;
      R2 = DM(32, I4);
      F1 = F2 * F1;
      F0 = F1 + F0;
      DM(0, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x87);                   // -> wr_ufsc_loop_597.
.GLOBAL wr_ufsc_else_596.;
wr_ufsc_else_596.:
      I12 = 0x82c402;                        // return address - 1: wr_ufsc_rret_606. - 1
      JUMP (PC, 0xaf2);                         // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_rret_606.;
wr_ufsc_rret_606.:
.GLOBAL wr_ufsc_fi_592.;
wr_ufsc_fi_592.:
      R0 = R0 - R0;                     // 0
      DM(-47, I5) = R0;
      R0 = DM(-0x6fff07b8);
      R1 = 0x40;
      COMP(R0, R1);
      IF EQ JUMP (PC, 0x7);                   // -> wr_ufsc_else_607.
      R0 = 0x1;
      DM(-47, I5) = R0;
.GLOBAL wr_ufsc_else_607.;
wr_ufsc_else_607.:
      R0 = DM(35, I2);
      DM(223, I5) = R0;
      I12 = 0x82c41d;                        // return address - 1: wr_ufsc_rret_608. - 1
      JUMP (PC, 0xa86);                         // -> wr_ufsc_rt_lvstep.
.GLOBAL wr_ufsc_rret_608.;
wr_ufsc_rret_608.:
      R0 = DM(224, I5);
      DM(35, I2) = R0;
      R0 = DM(-47, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x4a);                   // -> wr_ufsc_else_609.
      R0 = DM(-0x6fff07b8);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3c820821;                  // 0.01587301678955555
      F0 = F0 * F1;
      DM(-63, I5) = R0;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x410a4d3c;                  // 8.643856048583984
      F0 = F0 * F1;
      I12 = 0x82c446;                        // return address - 1: wr_ufsc_ret_610. - 1
      JUMP (PC, 0x1a59);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_610.;
wr_ufsc_ret_610.:
      R1 = 0x40a00000;                  // 5.0
      F0 = F1 * F0;
      DM(-57, I5) = R0;
      R0 = DM(-63, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0xe);                   // -> wr_ufsc_else_611.
      R0 = DM(-57, I5);
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(42, I2) = R0;
      JUMP (PC, 0xf);                         // -> wr_ufsc_fi_612.
.GLOBAL wr_ufsc_else_611.;
wr_ufsc_else_611.:
      R0 = DM(-57, I5);
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(42, I2) = R0;
.GLOBAL wr_ufsc_fi_612.;
wr_ufsc_fi_612.:
      R0 = 0x1;
      DM(49, I2) = R0;
.GLOBAL wr_ufsc_else_609.;
wr_ufsc_else_609.:
      R0 = DM(42, I2);
      DM(219, I5) = R0;
      R0 = DM(223, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x3a);                   // -> wr_ufsc_else_613.
      R0 = DM(224, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x9);                   // -> wr_ufsc_else_614.
      R0 = R0 - R0;                     // 0
      DM(26, I2) = R0;
      JUMP (PC, 0x29);                         // -> wr_ufsc_fi_615.
.GLOBAL wr_ufsc_else_614.;
wr_ufsc_else_614.:
      R0 = DM(-61, I5);
      R1 = 0x3;
      R1 = R0 AND R1;
      IF NE JUMP (PC, 0xd);                   // -> wr_ufsc_else_616.
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_ufsc_else_617.
      I12 = 0x82c49d;                        // return address - 1: wr_ufsc_ret_618. - 1
      JUMP (PC, 0x1c01);                         // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_ret_618.;
wr_ufsc_ret_618.:
.GLOBAL wr_ufsc_else_617.;
wr_ufsc_else_617.:
.GLOBAL wr_ufsc_else_616.;
wr_ufsc_else_616.:
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x9);                   // -> wr_ufsc_else_619.
      I12 = 0x82c4aa;                        // return address - 1: wr_ufsc_rret_620. - 1
      JUMP (PC, 0xaf1);                         // -> wr_ufsc_rt_shift.
.GLOBAL wr_ufsc_rret_620.;
wr_ufsc_rret_620.:
.GLOBAL wr_ufsc_else_619.;
wr_ufsc_else_619.:
      I12 = 0x82c4b0;                        // return address - 1: wr_ufsc_rret_621. - 1
      JUMP (PC, 0xa44);                         // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_rret_621.;
wr_ufsc_rret_621.:
.GLOBAL wr_ufsc_fi_615.;
wr_ufsc_fi_615.:
      JUMP (PC, 0x29);                         // -> wr_ufsc_fi_622.
.GLOBAL wr_ufsc_else_613.;
wr_ufsc_else_613.:
      R0 = DM(-61, I5);
      R1 = 0x3;
      R1 = R0 AND R1;
      IF NE JUMP (PC, 0xd);                   // -> wr_ufsc_else_623.
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_ufsc_else_624.
      I12 = 0x82c4c6;                        // return address - 1: wr_ufsc_ret_625. - 1
      JUMP (PC, 0x1bd8);                         // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_ret_625.;
wr_ufsc_ret_625.:
.GLOBAL wr_ufsc_else_624.;
wr_ufsc_else_624.:
.GLOBAL wr_ufsc_else_623.;
wr_ufsc_else_623.:
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x9);                   // -> wr_ufsc_else_626.
      I12 = 0x82c4d3;                        // return address - 1: wr_ufsc_rret_627. - 1
      JUMP (PC, 0xac8);                         // -> wr_ufsc_rt_shift.
.GLOBAL wr_ufsc_rret_627.;
wr_ufsc_rret_627.:
.GLOBAL wr_ufsc_else_626.;
wr_ufsc_else_626.:
      I12 = 0x82c4d9;                        // return address - 1: wr_ufsc_rret_628. - 1
      JUMP (PC, 0xa1b);                         // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_rret_628.;
wr_ufsc_rret_628.:
.GLOBAL wr_ufsc_fi_622.;
wr_ufsc_fi_622.:
      R0 = R0 - R0;                     // 0
      DM(-47, I5) = R0;
      R0 = DM(-0x6fff07bc);
      R0 = PASS R0;
      IF LE JUMP (PC, 0x7);                   // -> wr_ufsc_else_629.
      R0 = 0x1;
      DM(-47, I5) = R0;
.GLOBAL wr_ufsc_else_629.;
wr_ufsc_else_629.:
      R0 = DM(36, I2);
      DM(223, I5) = R0;
      I12 = 0x82c4f2;                        // return address - 1: wr_ufsc_rret_630. - 1
      JUMP (PC, 0x9b1);                         // -> wr_ufsc_rt_lvstep.
.GLOBAL wr_ufsc_rret_630.;
wr_ufsc_rret_630.:
      R0 = DM(224, I5);
      DM(36, I2) = R0;
      R0 = DM(-47, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xc);                   // -> wr_ufsc_else_631.
      R0 = DM(-0x6fff07bc);
      DM(43, I2) = R0;
      R0 = 0x1;
      DM(50, I2) = R0;
.GLOBAL wr_ufsc_else_631.;
wr_ufsc_else_631.:
      R0 = DM(43, I2);
      DM(219, I5) = R0;
      R0 = DM(223, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x3d);                   // -> wr_ufsc_else_632.
      R0 = DM(224, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0xc);                   // -> wr_ufsc_else_633.
      R0 = R0 - R0;                     // 0
      DM(27, I2) = R0;
      DM(856, I2) = R0;
      JUMP (PC, 0x29);                         // -> wr_ufsc_fi_634.
.GLOBAL wr_ufsc_else_633.;
wr_ufsc_else_633.:
      R0 = DM(-61, I5);
      R1 = 0x3;
      R1 = R0 AND R1;
      IF NE JUMP (PC, 0xd);                   // -> wr_ufsc_else_635.
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_ufsc_else_636.
      I12 = 0x82c537;                        // return address - 1: wr_ufsc_ret_637. - 1
      JUMP (PC, 0x1b67);                         // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_ret_637.;
wr_ufsc_ret_637.:
.GLOBAL wr_ufsc_else_636.;
wr_ufsc_else_636.:
.GLOBAL wr_ufsc_else_635.;
wr_ufsc_else_635.:
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x9);                   // -> wr_ufsc_else_638.
      I12 = 0x82c544;                        // return address - 1: wr_ufsc_rret_639. - 1
      JUMP (PC, 0xca1);                         // -> wr_ufsc_rt_form.
.GLOBAL wr_ufsc_rret_639.;
wr_ufsc_rret_639.:
.GLOBAL wr_ufsc_else_638.;
wr_ufsc_else_638.:
      I12 = 0x82c54a;                        // return address - 1: wr_ufsc_rret_640. - 1
      JUMP (PC, 0x9aa);                         // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_rret_640.;
wr_ufsc_rret_640.:
.GLOBAL wr_ufsc_fi_634.;
wr_ufsc_fi_634.:
      JUMP (PC, 0x29);                         // -> wr_ufsc_fi_641.
.GLOBAL wr_ufsc_else_632.;
wr_ufsc_else_632.:
      R0 = DM(-61, I5);
      R1 = 0x3;
      R1 = R0 AND R1;
      IF NE JUMP (PC, 0xd);                   // -> wr_ufsc_else_642.
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_ufsc_else_643.
      I12 = 0x82c560;                        // return address - 1: wr_ufsc_ret_644. - 1
      JUMP (PC, 0x1b3e);                         // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_ret_644.;
wr_ufsc_ret_644.:
.GLOBAL wr_ufsc_else_643.;
wr_ufsc_else_643.:
.GLOBAL wr_ufsc_else_642.;
wr_ufsc_else_642.:
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x9);                   // -> wr_ufsc_else_645.
      I12 = 0x82c56d;                        // return address - 1: wr_ufsc_rret_646. - 1
      JUMP (PC, 0xc78);                         // -> wr_ufsc_rt_form.
.GLOBAL wr_ufsc_rret_646.;
wr_ufsc_rret_646.:
.GLOBAL wr_ufsc_else_645.;
wr_ufsc_else_645.:
      I12 = 0x82c573;                        // return address - 1: wr_ufsc_rret_647. - 1
      JUMP (PC, 0x981);                         // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_rret_647.;
wr_ufsc_rret_647.:
.GLOBAL wr_ufsc_fi_641.;
wr_ufsc_fi_641.:
      R0 = R0 - R0;                     // 0
      DM(-47, I5) = R0;
      R0 = DM(-0x6fff0788);
      R0 = PASS R0;
      IF LE JUMP (PC, 0x7);                   // -> wr_ufsc_else_648.
      R0 = 0x1;
      DM(-47, I5) = R0;
.GLOBAL wr_ufsc_else_648.;
wr_ufsc_else_648.:
      R0 = DM(37, I2);
      DM(223, I5) = R0;
      I12 = 0x82c58c;                        // return address - 1: wr_ufsc_rret_649. - 1
      JUMP (PC, 0x917);                         // -> wr_ufsc_rt_lvstep.
.GLOBAL wr_ufsc_rret_649.;
wr_ufsc_rret_649.:
      R0 = DM(224, I5);
      DM(37, I2) = R0;
      R0 = DM(-47, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xc);                   // -> wr_ufsc_else_650.
      R0 = DM(-0x6fff0720);
      DM(44, I2) = R0;
      R0 = 0x1;
      DM(51, I2) = R0;
.GLOBAL wr_ufsc_else_650.;
wr_ufsc_else_650.:
      R0 = DM(44, I2);
      DM(219, I5) = R0;
      R0 = DM(223, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x3a);                   // -> wr_ufsc_else_651.
      R0 = DM(224, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x9);                   // -> wr_ufsc_else_652.
      R0 = R0 - R0;                     // 0
      DM(28, I2) = R0;
      JUMP (PC, 0x29);                         // -> wr_ufsc_fi_653.
.GLOBAL wr_ufsc_else_652.;
wr_ufsc_else_652.:
      R0 = DM(-61, I5);
      R1 = 0x3;
      R1 = R0 AND R1;
      IF NE JUMP (PC, 0xd);                   // -> wr_ufsc_else_654.
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_ufsc_else_655.
      I12 = 0x82c5ce;                        // return address - 1: wr_ufsc_ret_656. - 1
      JUMP (PC, 0x1ad0);                         // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_ret_656.;
wr_ufsc_ret_656.:
.GLOBAL wr_ufsc_else_655.;
wr_ufsc_else_655.:
.GLOBAL wr_ufsc_else_654.;
wr_ufsc_else_654.:
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x9);                   // -> wr_ufsc_else_657.
      I12 = 0x82c5db;                        // return address - 1: wr_ufsc_rret_658. - 1
      JUMP (PC, 0xe08);                         // -> wr_ufsc_rt_water.
.GLOBAL wr_ufsc_rret_658.;
wr_ufsc_rret_658.:
.GLOBAL wr_ufsc_else_657.;
wr_ufsc_else_657.:
      I12 = 0x82c5e1;                        // return address - 1: wr_ufsc_rret_659. - 1
      JUMP (PC, 0x913);                         // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_rret_659.;
wr_ufsc_rret_659.:
.GLOBAL wr_ufsc_fi_653.;
wr_ufsc_fi_653.:
      JUMP (PC, 0x29);                         // -> wr_ufsc_fi_660.
.GLOBAL wr_ufsc_else_651.;
wr_ufsc_else_651.:
      R0 = DM(-61, I5);
      R1 = 0x3;
      R1 = R0 AND R1;
      IF NE JUMP (PC, 0xd);                   // -> wr_ufsc_else_661.
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_ufsc_else_662.
      I12 = 0x82c5f7;                        // return address - 1: wr_ufsc_ret_663. - 1
      JUMP (PC, 0x1aa7);                         // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_ret_663.;
wr_ufsc_ret_663.:
.GLOBAL wr_ufsc_else_662.;
wr_ufsc_else_662.:
.GLOBAL wr_ufsc_else_661.;
wr_ufsc_else_661.:
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x9);                   // -> wr_ufsc_else_664.
      I12 = 0x82c604;                        // return address - 1: wr_ufsc_rret_665. - 1
      JUMP (PC, 0xddf);                         // -> wr_ufsc_rt_water.
.GLOBAL wr_ufsc_rret_665.;
wr_ufsc_rret_665.:
.GLOBAL wr_ufsc_else_664.;
wr_ufsc_else_664.:
      I12 = 0x82c60a;                        // return address - 1: wr_ufsc_rret_666. - 1
      JUMP (PC, 0x8ea);                         // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_rret_666.;
wr_ufsc_rret_666.:
.GLOBAL wr_ufsc_fi_660.;
wr_ufsc_fi_660.:
      R0 = R0 - R0;                     // 0
      DM(-47, I5) = R0;
      R0 = DM(-0x6fff07ac);
      R0 = PASS R0;
      IF LE JUMP (PC, 0x7);                   // -> wr_ufsc_else_667.
      R0 = 0x1;
      DM(-47, I5) = R0;
.GLOBAL wr_ufsc_else_667.;
wr_ufsc_else_667.:
      R0 = DM(38, I2);
      DM(223, I5) = R0;
      I12 = 0x82c623;                        // return address - 1: wr_ufsc_rret_668. - 1
      JUMP (PC, 0x880);                         // -> wr_ufsc_rt_lvstep.
.GLOBAL wr_ufsc_rret_668.;
wr_ufsc_rret_668.:
      R0 = DM(224, I5);
      DM(38, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(220, I5) = R0;
      R0 = DM(45, I2);
      DM(225, I5) = R0;
      R0 = DM(52, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xf);                   // -> wr_ufsc_else_669.
      R0 = DM(232, I5);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x8);                   // -> wr_ufsc_else_670.
      R0 = 0x1;
      DM(220, I5) = R0;
.GLOBAL wr_ufsc_else_670.;
wr_ufsc_else_670.:
.GLOBAL wr_ufsc_else_669.;
wr_ufsc_else_669.:
      R0 = DM(-47, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xc);                   // -> wr_ufsc_else_671.
      R0 = DM(-0x6fff071c);
      DM(45, I2) = R0;
      R0 = 0x1;
      DM(52, I2) = R0;
.GLOBAL wr_ufsc_else_671.;
wr_ufsc_else_671.:
      R0 = DM(45, I2);
      DM(219, I5) = R0;
      R0 = DM(220, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x11);                   // -> wr_ufsc_else_672.
      R0 = DM(225, I5);
      R1 = DM(219, I5);
      COMP(F0, F1);
      IF NE JUMP (PC, 0x7);                   // -> wr_ufsc_else_673.
      R0 = R0 - R0;                     // 0
      DM(220, I5) = R0;
.GLOBAL wr_ufsc_else_673.;
wr_ufsc_else_673.:
.GLOBAL wr_ufsc_else_672.;
wr_ufsc_else_672.:
      R0 = DM(223, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x8f);                   // -> wr_ufsc_else_674.
      R0 = DM(224, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x6);                   // -> wr_ufsc_else_675.
      JUMP (PC, 0x81);                         // -> wr_ufsc_fi_676.
.GLOBAL wr_ufsc_else_675.;
wr_ufsc_else_675.:
      R0 = DM(-61, I5);
      R1 = 0x3;
      R1 = R0 AND R1;
      IF NE JUMP (PC, 0xd);                   // -> wr_ufsc_else_677.
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_ufsc_else_678.
      I12 = 0x82c692;                        // return address - 1: wr_ufsc_ret_679. - 1
      JUMP (PC, 0x1a0c);                         // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_ret_679.;
wr_ufsc_ret_679.:
.GLOBAL wr_ufsc_else_678.;
wr_ufsc_else_678.:
.GLOBAL wr_ufsc_else_677.;
wr_ufsc_else_677.:
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x61);                   // -> wr_ufsc_else_680.
      R0 = DM(220, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x25);                   // -> wr_ufsc_else_681.
      R0 = DM(225, I5);
      DM(221, I5) = R0;
      I12 = 0x82c6ac;                        // return address - 1: wr_ufsc_rret_682. - 1
      JUMP (PC, 0x1346);                         // -> wr_ufsc_rt_fold.
.GLOBAL wr_ufsc_rret_682.;
wr_ufsc_rret_682.:
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_683.;
wr_ufsc_loop_683.:
      R0 = DM(0, I4);
      DM(-32, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0xa);                   // -> wr_ufsc_loop_683.
.GLOBAL wr_ufsc_else_681.;
wr_ufsc_else_681.:
      R0 = DM(219, I5);
      DM(221, I5) = R0;
      I12 = 0x82c6ce;                        // return address - 1: wr_ufsc_rret_684. - 1
      JUMP (PC, 0x1324);                         // -> wr_ufsc_rt_fold.
.GLOBAL wr_ufsc_rret_684.;
wr_ufsc_rret_684.:
      R0 = DM(220, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x25);                   // -> wr_ufsc_else_685.
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_686.;
wr_ufsc_loop_686.:
      R0 = DM(0, I4);
      R1 = DM(-32, I4);
      F0 = F0 - F1;
      R1 = DM(96, I4);
      F0 = F1 * F0;
      R1 = DM(-32, I4);
      F0 = F1 + F0;
      DM(0, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x16);                   // -> wr_ufsc_loop_686.
.GLOBAL wr_ufsc_else_685.;
wr_ufsc_else_685.:
.GLOBAL wr_ufsc_else_680.;
wr_ufsc_else_680.:
      I12 = 0x82c6fd;                        // return address - 1: wr_ufsc_rret_687. - 1
      JUMP (PC, 0x7f7);                         // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_rret_687.;
wr_ufsc_rret_687.:
.GLOBAL wr_ufsc_fi_676.;
wr_ufsc_fi_676.:
      JUMP (PC, 0x81);                         // -> wr_ufsc_fi_688.
.GLOBAL wr_ufsc_else_674.;
wr_ufsc_else_674.:
      R0 = DM(-61, I5);
      R1 = 0x3;
      R1 = R0 AND R1;
      IF NE JUMP (PC, 0xd);                   // -> wr_ufsc_else_689.
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_ufsc_else_690.
      I12 = 0x82c713;                        // return address - 1: wr_ufsc_ret_691. - 1
      JUMP (PC, 0x198b);                         // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_ret_691.;
wr_ufsc_ret_691.:
.GLOBAL wr_ufsc_else_690.;
wr_ufsc_else_690.:
.GLOBAL wr_ufsc_else_689.;
wr_ufsc_else_689.:
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x61);                   // -> wr_ufsc_else_692.
      R0 = DM(220, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x25);                   // -> wr_ufsc_else_693.
      R0 = DM(225, I5);
      DM(221, I5) = R0;
      I12 = 0x82c72d;                        // return address - 1: wr_ufsc_rret_694. - 1
      JUMP (PC, 0x12c5);                         // -> wr_ufsc_rt_fold.
.GLOBAL wr_ufsc_rret_694.;
wr_ufsc_rret_694.:
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_695.;
wr_ufsc_loop_695.:
      R0 = DM(0, I4);
      DM(-32, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0xa);                   // -> wr_ufsc_loop_695.
.GLOBAL wr_ufsc_else_693.;
wr_ufsc_else_693.:
      R0 = DM(219, I5);
      DM(221, I5) = R0;
      I12 = 0x82c74f;                        // return address - 1: wr_ufsc_rret_696. - 1
      JUMP (PC, 0x12a3);                         // -> wr_ufsc_rt_fold.
.GLOBAL wr_ufsc_rret_696.;
wr_ufsc_rret_696.:
      R0 = DM(220, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x25);                   // -> wr_ufsc_else_697.
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_698.;
wr_ufsc_loop_698.:
      R0 = DM(0, I4);
      R1 = DM(-32, I4);
      F0 = F0 - F1;
      R1 = DM(96, I4);
      F0 = F1 * F0;
      R1 = DM(-32, I4);
      F0 = F1 + F0;
      DM(0, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x16);                   // -> wr_ufsc_loop_698.
.GLOBAL wr_ufsc_else_697.;
wr_ufsc_else_697.:
.GLOBAL wr_ufsc_else_692.;
wr_ufsc_else_692.:
      I12 = 0x82c77e;                        // return address - 1: wr_ufsc_rret_699. - 1
      JUMP (PC, 0x776);                         // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_rret_699.;
wr_ufsc_rret_699.:
.GLOBAL wr_ufsc_fi_688.;
wr_ufsc_fi_688.:
      R0 = R0 - R0;                     // 0
      DM(-47, I5) = R0;
      R0 = DM(-0x6fff07a4);
      R0 = PASS R0;
      IF LE JUMP (PC, 0x7);                   // -> wr_ufsc_else_700.
      R0 = 0x1;
      DM(-47, I5) = R0;
.GLOBAL wr_ufsc_else_700.;
wr_ufsc_else_700.:
      R0 = DM(39, I2);
      DM(223, I5) = R0;
      I12 = 0x82c797;                        // return address - 1: wr_ufsc_rret_701. - 1
      JUMP (PC, 0x70c);                         // -> wr_ufsc_rt_lvstep.
.GLOBAL wr_ufsc_rret_701.;
wr_ufsc_rret_701.:
      R0 = DM(224, I5);
      DM(39, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(220, I5) = R0;
      R0 = DM(46, I2);
      DM(225, I5) = R0;
      R0 = DM(53, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xf);                   // -> wr_ufsc_else_702.
      R0 = DM(232, I5);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x8);                   // -> wr_ufsc_else_703.
      R0 = 0x1;
      DM(220, I5) = R0;
.GLOBAL wr_ufsc_else_703.;
wr_ufsc_else_703.:
.GLOBAL wr_ufsc_else_702.;
wr_ufsc_else_702.:
      R0 = DM(-47, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xc);                   // -> wr_ufsc_else_704.
      R0 = DM(-0x6fff0718);
      DM(46, I2) = R0;
      R0 = 0x1;
      DM(53, I2) = R0;
.GLOBAL wr_ufsc_else_704.;
wr_ufsc_else_704.:
      R0 = DM(46, I2);
      DM(219, I5) = R0;
      R0 = DM(220, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x11);                   // -> wr_ufsc_else_705.
      R0 = DM(225, I5);
      R1 = DM(219, I5);
      COMP(F0, F1);
      IF NE JUMP (PC, 0x7);                   // -> wr_ufsc_else_706.
      R0 = R0 - R0;                     // 0
      DM(220, I5) = R0;
.GLOBAL wr_ufsc_else_706.;
wr_ufsc_else_706.:
.GLOBAL wr_ufsc_else_705.;
wr_ufsc_else_705.:
      R0 = DM(223, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x8f);                   // -> wr_ufsc_else_707.
      R0 = DM(224, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x6);                   // -> wr_ufsc_else_708.
      JUMP (PC, 0x81);                         // -> wr_ufsc_fi_709.
.GLOBAL wr_ufsc_else_708.;
wr_ufsc_else_708.:
      R0 = DM(-61, I5);
      R1 = 0x3;
      R1 = R0 AND R1;
      IF NE JUMP (PC, 0xd);                   // -> wr_ufsc_else_710.
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_ufsc_else_711.
      I12 = 0x82c806;                        // return address - 1: wr_ufsc_ret_712. - 1
      JUMP (PC, 0x1898);                         // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_ret_712.;
wr_ufsc_ret_712.:
.GLOBAL wr_ufsc_else_711.;
wr_ufsc_else_711.:
.GLOBAL wr_ufsc_else_710.;
wr_ufsc_else_710.:
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x61);                   // -> wr_ufsc_else_713.
      R0 = DM(220, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x25);                   // -> wr_ufsc_else_714.
      R0 = DM(225, I5);
      DM(221, I5) = R0;
      I12 = 0x82c820;                        // return address - 1: wr_ufsc_rret_715. - 1
      JUMP (PC, 0x1235);                         // -> wr_ufsc_rt_char.
.GLOBAL wr_ufsc_rret_715.;
wr_ufsc_rret_715.:
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_716.;
wr_ufsc_loop_716.:
      R0 = DM(0, I4);
      DM(-32, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0xa);                   // -> wr_ufsc_loop_716.
.GLOBAL wr_ufsc_else_714.;
wr_ufsc_else_714.:
      R0 = DM(219, I5);
      DM(221, I5) = R0;
      I12 = 0x82c842;                        // return address - 1: wr_ufsc_rret_717. - 1
      JUMP (PC, 0x1213);                         // -> wr_ufsc_rt_char.
.GLOBAL wr_ufsc_rret_717.;
wr_ufsc_rret_717.:
      R0 = DM(220, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x25);                   // -> wr_ufsc_else_718.
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_719.;
wr_ufsc_loop_719.:
      R0 = DM(0, I4);
      R1 = DM(-32, I4);
      F0 = F0 - F1;
      R1 = DM(96, I4);
      F0 = F1 * F0;
      R1 = DM(-32, I4);
      F0 = F1 + F0;
      DM(0, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x16);                   // -> wr_ufsc_loop_719.
.GLOBAL wr_ufsc_else_718.;
wr_ufsc_else_718.:
.GLOBAL wr_ufsc_else_713.;
wr_ufsc_else_713.:
      I12 = 0x82c871;                        // return address - 1: wr_ufsc_rret_720. - 1
      JUMP (PC, 0x683);                         // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_rret_720.;
wr_ufsc_rret_720.:
.GLOBAL wr_ufsc_fi_709.;
wr_ufsc_fi_709.:
      JUMP (PC, 0x81);                         // -> wr_ufsc_fi_721.
.GLOBAL wr_ufsc_else_707.;
wr_ufsc_else_707.:
      R0 = DM(-61, I5);
      R1 = 0x3;
      R1 = R0 AND R1;
      IF NE JUMP (PC, 0xd);                   // -> wr_ufsc_else_722.
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_ufsc_else_723.
      I12 = 0x82c887;                        // return address - 1: wr_ufsc_ret_724. - 1
      JUMP (PC, 0x1817);                         // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_ret_724.;
wr_ufsc_ret_724.:
.GLOBAL wr_ufsc_else_723.;
wr_ufsc_else_723.:
.GLOBAL wr_ufsc_else_722.;
wr_ufsc_else_722.:
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x61);                   // -> wr_ufsc_else_725.
      R0 = DM(220, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x25);                   // -> wr_ufsc_else_726.
      R0 = DM(225, I5);
      DM(221, I5) = R0;
      I12 = 0x82c8a1;                        // return address - 1: wr_ufsc_rret_727. - 1
      JUMP (PC, 0x11b4);                         // -> wr_ufsc_rt_char.
.GLOBAL wr_ufsc_rret_727.;
wr_ufsc_rret_727.:
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_728.;
wr_ufsc_loop_728.:
      R0 = DM(0, I4);
      DM(-32, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0xa);                   // -> wr_ufsc_loop_728.
.GLOBAL wr_ufsc_else_726.;
wr_ufsc_else_726.:
      R0 = DM(219, I5);
      DM(221, I5) = R0;
      I12 = 0x82c8c3;                        // return address - 1: wr_ufsc_rret_729. - 1
      JUMP (PC, 0x1192);                         // -> wr_ufsc_rt_char.
.GLOBAL wr_ufsc_rret_729.;
wr_ufsc_rret_729.:
      R0 = DM(220, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x25);                   // -> wr_ufsc_else_730.
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_731.;
wr_ufsc_loop_731.:
      R0 = DM(0, I4);
      R1 = DM(-32, I4);
      F0 = F0 - F1;
      R1 = DM(96, I4);
      F0 = F1 * F0;
      R1 = DM(-32, I4);
      F0 = F1 + F0;
      DM(0, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x16);                   // -> wr_ufsc_loop_731.
.GLOBAL wr_ufsc_else_730.;
wr_ufsc_else_730.:
.GLOBAL wr_ufsc_else_725.;
wr_ufsc_else_725.:
      I12 = 0x82c8f2;                        // return address - 1: wr_ufsc_rret_732. - 1
      JUMP (PC, 0x602);                         // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_rret_732.;
wr_ufsc_rret_732.:
.GLOBAL wr_ufsc_fi_721.;
wr_ufsc_fi_721.:
      R0 = R0 - R0;                     // 0
      DM(-47, I5) = R0;
      R0 = DM(-0x6fff07a8);
      R0 = PASS R0;
      IF LE JUMP (PC, 0x7);                   // -> wr_ufsc_else_733.
      R0 = 0x1;
      DM(-47, I5) = R0;
.GLOBAL wr_ufsc_else_733.;
wr_ufsc_else_733.:
      R0 = DM(40, I2);
      DM(223, I5) = R0;
      I12 = 0x82c90b;                        // return address - 1: wr_ufsc_rret_734. - 1
      JUMP (PC, 0x598);                         // -> wr_ufsc_rt_lvstep.
.GLOBAL wr_ufsc_rret_734.;
wr_ufsc_rret_734.:
      R0 = DM(224, I5);
      DM(40, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(220, I5) = R0;
      R0 = DM(47, I2);
      DM(225, I5) = R0;
      R0 = DM(54, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xf);                   // -> wr_ufsc_else_735.
      R0 = DM(232, I5);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x8);                   // -> wr_ufsc_else_736.
      R0 = 0x1;
      DM(220, I5) = R0;
.GLOBAL wr_ufsc_else_736.;
wr_ufsc_else_736.:
.GLOBAL wr_ufsc_else_735.;
wr_ufsc_else_735.:
      R0 = DM(-47, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xc);                   // -> wr_ufsc_else_737.
      R0 = DM(-0x6fff072c);
      DM(47, I2) = R0;
      R0 = 0x1;
      DM(54, I2) = R0;
.GLOBAL wr_ufsc_else_737.;
wr_ufsc_else_737.:
      R0 = DM(47, I2);
      DM(219, I5) = R0;
      R0 = DM(220, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x11);                   // -> wr_ufsc_else_738.
      R0 = DM(225, I5);
      R1 = DM(219, I5);
      COMP(F0, F1);
      IF NE JUMP (PC, 0x7);                   // -> wr_ufsc_else_739.
      R0 = R0 - R0;                     // 0
      DM(220, I5) = R0;
.GLOBAL wr_ufsc_else_739.;
wr_ufsc_else_739.:
.GLOBAL wr_ufsc_else_738.;
wr_ufsc_else_738.:
      R0 = DM(12, I2);
      DM(-63, I5) = R0;
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_740.;
wr_ufsc_loop_740.:
      R0 = DM(-63, I5);
      DM(-32, I4) = R0;
      R0 = DM(-63, I5);
      R1 = DM(231, I5);
      F0 = F0 * F1;
      DM(-63, I5) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x12);                   // -> wr_ufsc_loop_740.
      R0 = DM(-63, I5);
      DM(12, I2) = R0;
      I12 = 0x82c980;                        // return address - 1: wr_ufsc_ret_741. - 1
      JUMP (PC, 0x150c);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_741.;
wr_ufsc_ret_741.:
      DM(12, I2) = R0;
      R0 = DM(223, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x7f);                   // -> wr_ufsc_else_742.
      R0 = DM(224, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x6);                   // -> wr_ufsc_else_743.
      JUMP (PC, 0x71);                         // -> wr_ufsc_fi_744.
.GLOBAL wr_ufsc_else_743.;
wr_ufsc_else_743.:
      R0 = DM(-61, I5);
      R1 = 0x3;
      R1 = R0 AND R1;
      IF NE JUMP (PC, 0xd);                   // -> wr_ufsc_else_745.
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_ufsc_else_746.
      I12 = 0x82c9a8;                        // return address - 1: wr_ufsc_ret_747. - 1
      JUMP (PC, 0x16f6);                         // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_ret_747.;
wr_ufsc_ret_747.:
.GLOBAL wr_ufsc_else_746.;
wr_ufsc_else_746.:
.GLOBAL wr_ufsc_else_745.;
wr_ufsc_else_745.:
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x51);                   // -> wr_ufsc_else_748.
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_749.;
wr_ufsc_loop_749.:
      R0 = DM(220, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x18);                   // -> wr_ufsc_else_750.
      R0 = DM(219, I5);
      R1 = DM(225, I5);
      F0 = F0 - F1;
      R1 = DM(96, I4);
      F0 = F0 * F1;
      R1 = DM(225, I5);
      F0 = F1 + F0;
      DM(-63, I5) = R0;
      JUMP (PC, 0x8);                         // -> wr_ufsc_fi_751.
.GLOBAL wr_ufsc_else_750.;
wr_ufsc_else_750.:
      R0 = DM(219, I5);
      DM(-63, I5) = R0;
.GLOBAL wr_ufsc_fi_751.;
wr_ufsc_fi_751.:
      R0 = DM(-63, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      R1 = DM(-63, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      R2 = DM(-32, I4);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(32, I4);
      F0 = F1 * F0;
      DM(0, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x42);                   // -> wr_ufsc_loop_749.
.GLOBAL wr_ufsc_else_748.;
wr_ufsc_else_748.:
      I12 = 0x82ca03;                        // return address - 1: wr_ufsc_rret_752. - 1
      JUMP (PC, 0x4f1);                         // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_rret_752.;
wr_ufsc_rret_752.:
.GLOBAL wr_ufsc_fi_744.;
wr_ufsc_fi_744.:
      JUMP (PC, 0x71);                         // -> wr_ufsc_fi_753.
.GLOBAL wr_ufsc_else_742.;
wr_ufsc_else_742.:
      R0 = DM(-61, I5);
      R1 = 0x3;
      R1 = R0 AND R1;
      IF NE JUMP (PC, 0xd);                   // -> wr_ufsc_else_754.
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_ufsc_else_755.
      I12 = 0x82ca19;                        // return address - 1: wr_ufsc_ret_756. - 1
      JUMP (PC, 0x1685);                         // -> wr_ufsc_sub_fdl.
.GLOBAL wr_ufsc_ret_756.;
wr_ufsc_ret_756.:
.GLOBAL wr_ufsc_else_755.;
wr_ufsc_else_755.:
.GLOBAL wr_ufsc_else_754.;
wr_ufsc_else_754.:
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x51);                   // -> wr_ufsc_else_757.
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_758.;
wr_ufsc_loop_758.:
      R0 = DM(220, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x18);                   // -> wr_ufsc_else_759.
      R0 = DM(219, I5);
      R1 = DM(225, I5);
      F0 = F0 - F1;
      R1 = DM(96, I4);
      F0 = F0 * F1;
      R1 = DM(225, I5);
      F0 = F1 + F0;
      DM(-63, I5) = R0;
      JUMP (PC, 0x8);                         // -> wr_ufsc_fi_760.
.GLOBAL wr_ufsc_else_759.;
wr_ufsc_else_759.:
      R0 = DM(219, I5);
      DM(-63, I5) = R0;
.GLOBAL wr_ufsc_fi_760.;
wr_ufsc_fi_760.:
      R0 = DM(-63, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      R1 = DM(-63, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      R2 = DM(-32, I4);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(32, I4);
      F0 = F1 * F0;
      DM(0, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x42);                   // -> wr_ufsc_loop_758.
.GLOBAL wr_ufsc_else_757.;
wr_ufsc_else_757.:
      I12 = 0x82ca74;                        // return address - 1: wr_ufsc_rret_761. - 1
      JUMP (PC, 0x480);                         // -> wr_ufsc_rt_mix.
.GLOBAL wr_ufsc_rret_761.;
wr_ufsc_rret_761.:
.GLOBAL wr_ufsc_fi_753.;
wr_ufsc_fi_753.:
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_762.;
wr_ufsc_loop_762.:
      R0 = DM(32, I4);
      R1 = 0x3fc00000;                  // 1.5
      F0 = F0 * F1;
      I12 = 0x82ca89;                        // return address - 1: wr_ufsc_ret_763. - 1
      JUMP (PC, 0x1459);                         // -> wr_ufsc_sub_tanh.
.GLOBAL wr_ufsc_ret_763.;
wr_ufsc_ret_763.:
      R1 = 0x3f2aaaab;                  // 0.6666666865348816
      F0 = F0 * F1;
      DM(32, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x18);                   // -> wr_ufsc_loop_762.
.GLOBAL wr_ufsc_else_565.;
wr_ufsc_else_565.:
      R12 = DM(-0x6efff988);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_gen_init.;
wr_ufsc_rt_gen_init.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff984) = R12;
      R0 = DM(0, I3);
      DM(0, I0) = R0;
      R0 = DM(33, I3);
      DM(32, I0) = R0;
      R8 = DM(-31, I5);
      R14 = LSHIFT R8 BY 16;
      R15 = 0x2545f491;
      R15 = R15 + R14;
      R15 = R15 + R8;
      IF NE JUMP (PC, 0x5);                   // -> wr_ufsc_else_764.
      R15 = 0x1;
.GLOBAL wr_ufsc_else_764.;
wr_ufsc_else_764.:
      DM(1, I0) = R15;
      R15 = DM(1, I0);
      R14 = LSHIFT R15 BY 13;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY -17;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY 5;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      DM(1, I0) = R15;
      R15 = DM(1, I0);
      R14 = LSHIFT R15 BY 13;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY -17;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY 5;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      DM(1, I0) = R15;
      R15 = DM(1, I0);
      R14 = LSHIFT R15 BY 13;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY -17;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY 5;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      DM(1, I0) = R15;
      R0 = R0 - R0;                     // 0
      DM(2, I0) = R0;
      R0 = DM(-0x6fff07f8);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      R2 = DM(32, I0);
      F1 = F1 * F2;
      R2 = 0x3f000000;                  // 0.5
      F1 = F2 + F1;
      F0 = F0 * F1;
      DM(-63, I5) = R0;
      R1 = -0x3f35b2c4;                 // -6.321928024291992
      F0 = F0 * F1;
      I12 = 0x82cb2d;                        // return address - 1: wr_ufsc_ret_765. - 1
      JUMP (PC, 0x1372);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_765.;
wr_ufsc_ret_765.:
      R1 = 0x3b83126f;                  // 0.004000000189989805
      F0 = F1 * F0;
      DM(-57, I5) = R0;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      R0 = TRUNC F0;
      R1 = 0x2;
      R0 = MAX(R0, R1);
      DM(3, I0) = R0;
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      I12 = 0x82cb49;                        // return address - 1: wr_ufsc_ret_766. - 1
      JUMP (PC, 0x1439);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_766.;
wr_ufsc_ret_766.:
      DM(4, I0) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(5, I0) = R0;
      DM(7, I0) = R0;
      DM(8, I0) = R0;
      DM(12, I0) = R0;
      DM(13, I0) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(6, I0) = R0;
      DM(10, I0) = R0;
      DM(11, I0) = R0;
      DM(20, I0) = R0;
      DM(21, I0) = R0;
      DM(22, I0) = R0;
      DM(23, I0) = R0;
      DM(19, I0) = R0;
      DM(24, I0) = R0;
      DM(25, I0) = R0;
      DM(26, I0) = R0;
      DM(27, I0) = R0;
      DM(28, I0) = R0;
      DM(29, I0) = R0;
      DM(30, I0) = R0;
      DM(31, I0) = R0;
      DM(14, I0) = R0;
      DM(15, I0) = R0;
      DM(16, I0) = R0;
      DM(17, I0) = R0;
      DM(18, I0) = R0;
      DM(9, I0) = R0;
      R0 = DM(-0x6fff07f0);
      R0 = PASS R0;
      IF LE JUMP (PC, 0xf);                   // -> wr_ufsc_else_767.
      R0 = DM(0, I0);
      R1 = 0x5;
      COMP(R0, R1);
      IF EQ JUMP (PC, 0x7);                   // -> wr_ufsc_else_768.
      R0 = 0x1;
      DM(9, I0) = R0;
.GLOBAL wr_ufsc_else_768.;
wr_ufsc_else_768.:
.GLOBAL wr_ufsc_else_767.;
wr_ufsc_else_767.:
      R0 = DM(0, I0);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x88);                   // -> wr_ufsc_else_769.
      R0 = DM(-57, I5);
      R1 = 0x38d1b717;                  // 9.999999747378752e-05
      F0 = MAX(F0, F1);
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      R0 = TRUNC F0;
      R1 = 0x2;
      R0 = MAX(R0, R1);
      DM(-41, I5) = R0;
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = DM(-41, I5);
      F1 = FLOAT R1 BY R12;
      F0 = F0 * F1;
      R1 = 0x3d05d3da;                  // 0.03267274051904678
      F0 = F1 * F0;
      DM(-54, I5) = R0;
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 * F1;
      DM(-54, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(19, I0) = R0;
      R0 = DM(-54, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x54);                   // -> wr_ufsc_else_770.
      R0 = 0x40000000;                  // 2.0
      R1 = DM(-54, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      DM(-58, I5) = R0;
      R0 = 0x40800000;                  // 4.0
      R1 = DM(-54, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x1a);                   // -> wr_ufsc_else_771.
      R1 = 0xda24260;                   // 1.0000000031710769e-30
      F1 = MAX(F0, F1);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x82cc00;                        // return address - 1: wr_ufsc_ret_772. - 1
      JUMP (PC, 0x13e6);                         // -> wr_ufsc_sub_rsqrt.
.GLOBAL wr_ufsc_ret_772.;
wr_ufsc_ret_772.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      JUMP (PC, 0x4);                         // -> wr_ufsc_fi_773.
.GLOBAL wr_ufsc_else_771.;
wr_ufsc_else_771.:
      R0 = R0 - R0;                     // 0.0
.GLOBAL wr_ufsc_fi_773.;
wr_ufsc_fi_773.:
      R1 = DM(-58, I5);
      F0 = F1 + F0;
      I12 = 0x82cc13;                        // return address - 1: wr_ufsc_ret_774. - 1
      JUMP (PC, 0x136f);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_774.;
wr_ufsc_ret_774.:
      R1 = 0x40000000;                  // 2.0
      R2 = DM(-54, I5);
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(-58, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-58, I5);
      F0 = F0 - F1;
      DM(19, I0) = R0;
.GLOBAL wr_ufsc_else_770.;
wr_ufsc_else_770.:
.GLOBAL wr_ufsc_else_769.;
wr_ufsc_else_769.:
      R12 = DM(-0x6efff984);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_gen.;
wr_ufsc_rt_gen.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff980) = R12;
      R0 = DM(2, I0);
      R1 = 0x1f;
      R0 = R0 AND R1;
      IF NE JUMP (PC, 0x9);                   // -> wr_ufsc_else_775.
      I12 = 0x82cc3f;                        // return address - 1: wr_ufsc_rret_776. - 1
      JUMP (PC, 0xe80);                         // -> wr_ufsc_rt_gsetup.
.GLOBAL wr_ufsc_rret_776.;
wr_ufsc_rret_776.:
.GLOBAL wr_ufsc_else_775.;
wr_ufsc_else_775.:
      R0 = R0 - R0;                     // 0.0
      DM(-29, I5) = R0;
      DM(-45, I5) = R0;
      R0 = DM(0, I0);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x5b);                   // -> wr_ufsc_else_777.
      R0 = DM(2, I0);
      R1 = DM(3, I0);
      COMP(R0, R1);
      IF GE JUMP (PC, 0x23);                   // -> wr_ufsc_else_778.
      R0 = DM(2, I0);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = DM(4, I0);
      F0 = F0 * F1;
      R1 = 0x43800000;                  // 256.0
      F0 = F0 * F1;
      R1 = 0x42800000;                  // 64.0
      F0 = F0 + F1;
      I12 = 0x82cc68;                        // return address - 1: wr_ufsc_ret_779. - 1
      JUMP (PC, 0x1408);                         // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_779.;
wr_ufsc_ret_779.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      R1 = DM(4, I0);
      F0 = F0 * F1;
      DM(-29, I5) = R0;
.GLOBAL wr_ufsc_else_778.;
wr_ufsc_else_778.:
      R0 = DM(25, I0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP (PC, 0x29);                   // -> wr_ufsc_else_780.
      R0 = DM(5, I0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP (PC, 0x22);                   // -> wr_ufsc_else_781.
      I12 = 0x82cc86;                        // return address - 1: wr_ufsc_ret_782. - 1
      JUMP (PC, 0x145e);                         // -> wr_ufsc_sub_ggauss.
.GLOBAL wr_ufsc_ret_782.;
wr_ufsc_ret_782.:
      DM(-55, I5) = R0;
      R1 = DM(5, I0);
      F0 = F0 * F1;
      R1 = DM(25, I0);
      F0 = F0 * F1;
      DM(-45, I5) = R0;
      R0 = DM(5, I0);
      R1 = DM(24, I0);
      F0 = F0 * F1;
      DM(5, I0) = R0;
      I12 = 0x82cc9d;                        // return address - 1: wr_ufsc_ret_783. - 1
      JUMP (PC, 0x11ef);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_783.;
wr_ufsc_ret_783.:
      DM(5, I0) = R0;
.GLOBAL wr_ufsc_else_781.;
wr_ufsc_else_781.:
.GLOBAL wr_ufsc_else_780.;
wr_ufsc_else_780.:
      JUMP (PC, 0x152);                         // -> wr_ufsc_fi_784.
.GLOBAL wr_ufsc_else_777.;
wr_ufsc_else_777.:
      R0 = DM(0, I0);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x92);                   // -> wr_ufsc_else_785.
      R0 = R0 - R0;                     // 0.0
      DM(-55, I5) = R0;
      I12 = 0x82ccb3;                        // return address - 1: wr_ufsc_ret_786. - 1
      JUMP (PC, 0x1479);                         // -> wr_ufsc_sub_gu01.
.GLOBAL wr_ufsc_ret_786.;
wr_ufsc_ret_786.:
      DM(-45, I5) = R0;
      R1 = DM(26, I0);
      R2 = DM(5, I0);
      F1 = F1 * F2;
      COMP(F0, F1);
      IF GE JUMP (PC, 0x10);                   // -> wr_ufsc_else_787.
      I12 = 0x82ccc4;                        // return address - 1: wr_ufsc_ret_788. - 1
      JUMP (PC, 0x148e);                         // -> wr_ufsc_sub_gbi.
.GLOBAL wr_ufsc_ret_788.;
wr_ufsc_ret_788.:
      DM(-55, I5) = R0;
      R1 = DM(28, I0);
      F0 = F0 * F1;
      DM(-55, I5) = R0;
.GLOBAL wr_ufsc_else_787.;
wr_ufsc_else_787.:
      R0 = DM(5, I0);
      R1 = DM(27, I0);
      F0 = F0 * F1;
      DM(5, I0) = R0;
      I12 = 0x82ccd8;                        // return address - 1: wr_ufsc_ret_789. - 1
      JUMP (PC, 0x11b4);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_789.;
wr_ufsc_ret_789.:
      DM(5, I0) = R0;
      R0 = DM(-55, I5);
      R1 = DM(20, I0);
      F0 = F0 - F1;
      R1 = DM(19, I0);
      F0 = F0 * F1;
      R1 = DM(20, I0);
      F0 = F1 + F0;
      DM(20, I0) = R0;
      I12 = 0x82ccee;                        // return address - 1: wr_ufsc_ret_790. - 1
      JUMP (PC, 0x119e);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_790.;
wr_ufsc_ret_790.:
      DM(20, I0) = R0;
      DM(-55, I5) = R0;
      R1 = DM(21, I0);
      F0 = F0 - F1;
      R1 = DM(19, I0);
      F0 = F0 * F1;
      R1 = DM(21, I0);
      F0 = F1 + F0;
      DM(21, I0) = R0;
      I12 = 0x82cd04;                        // return address - 1: wr_ufsc_ret_791. - 1
      JUMP (PC, 0x1188);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_791.;
wr_ufsc_ret_791.:
      DM(21, I0) = R0;
      DM(-55, I5) = R0;
      R1 = DM(22, I0);
      F0 = F0 - F1;
      R1 = DM(19, I0);
      F0 = F0 * F1;
      R1 = DM(22, I0);
      F0 = F1 + F0;
      DM(22, I0) = R0;
      I12 = 0x82cd1a;                        // return address - 1: wr_ufsc_ret_792. - 1
      JUMP (PC, 0x1172);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_792.;
wr_ufsc_ret_792.:
      DM(22, I0) = R0;
      DM(-55, I5) = R0;
      R1 = DM(23, I0);
      F0 = F0 - F1;
      R1 = DM(19, I0);
      F0 = F0 * F1;
      R1 = DM(23, I0);
      F0 = F1 + F0;
      DM(23, I0) = R0;
      I12 = 0x82cd30;                        // return address - 1: wr_ufsc_ret_793. - 1
      JUMP (PC, 0x115c);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_793.;
wr_ufsc_ret_793.:
      DM(23, I0) = R0;
      DM(-55, I5) = R0;
      DM(-45, I5) = R0;
      JUMP (PC, 0xbb);                         // -> wr_ufsc_fi_794.
.GLOBAL wr_ufsc_else_785.;
wr_ufsc_else_785.:
      R0 = DM(0, I0);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x41);                   // -> wr_ufsc_else_795.
      R0 = DM(2, I0);
      R1 = 0x1f;
      R0 = R0 AND R1;
      DM(-35, I5) = R0;
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = DM(30, I0);
      F0 = F0 * F1;
      R1 = DM(29, I0);
      F0 = F1 + F0;
      R1 = DM(6, I0);
      F0 = F1 + F0;
      I12 = 0x82cd5c;                        // return address - 1: wr_ufsc_ret_796. - 1
      JUMP (PC, 0x12fd);                         // -> wr_ufsc_sub_frac.
.GLOBAL wr_ufsc_ret_796.;
wr_ufsc_ret_796.:
      DM(6, I0) = R0;
      R1 = 0x43800000;                  // 256.0
      F0 = F0 * F1;
      I12 = 0x82cd68;                        // return address - 1: wr_ufsc_ret_797. - 1
      JUMP (PC, 0x1308);                         // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_797.;
wr_ufsc_ret_797.:
      R1 = DM(8, I0);
      F0 = F0 * F1;
      DM(-45, I5) = R0;
      R0 = DM(8, I0);
      R1 = DM(31, I0);
      F0 = F0 * F1;
      DM(8, I0) = R0;
      I12 = 0x82cd7a;                        // return address - 1: wr_ufsc_ret_798. - 1
      JUMP (PC, 0x1112);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_798.;
wr_ufsc_ret_798.:
      DM(8, I0) = R0;
      JUMP (PC, 0x75);                         // -> wr_ufsc_fi_799.
.GLOBAL wr_ufsc_else_795.;
wr_ufsc_else_795.:
      R0 = DM(0, I0);
      R1 = 0x5;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x6d);                   // -> wr_ufsc_else_800.
      R0 = DM(10, I0);
      R1 = 0x43800000;                  // 256.0
      F0 = F0 * F1;
      I12 = 0x82cd93;                        // return address - 1: wr_ufsc_ret_801. - 1
      JUMP (PC, 0x12dd);                         // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_801.;
wr_ufsc_ret_801.:
      DM(-55, I5) = R0;
      R0 = DM(10, I0);
      R1 = DM(15, I0);
      F0 = F0 + F1;
      I12 = 0x82cda0;                        // return address - 1: wr_ufsc_ret_802. - 1
      JUMP (PC, 0x12b9);                         // -> wr_ufsc_sub_frac.
.GLOBAL wr_ufsc_ret_802.;
wr_ufsc_ret_802.:
      DM(10, I0) = R0;
      R0 = DM(12, I0);
      R1 = DM(16, I0);
      F0 = F0 * F1;
      R1 = DM(-55, I5);
      F0 = F0 * F1;
      R1 = DM(15, I0);
      F0 = F0 * F1;
      R1 = DM(14, I0);
      F0 = F1 + F0;
      DM(-53, I5) = R0;
      R0 = DM(11, I0);
      R1 = DM(-53, I5);
      F0 = F0 + F1;
      I12 = 0x82cdbe;                        // return address - 1: wr_ufsc_ret_803. - 1
      JUMP (PC, 0x129b);                         // -> wr_ufsc_sub_frac.
.GLOBAL wr_ufsc_ret_803.;
wr_ufsc_ret_803.:
      DM(11, I0) = R0;
      R1 = 0x43800000;                  // 256.0
      F0 = F0 * F1;
      I12 = 0x82cdca;                        // return address - 1: wr_ufsc_ret_804. - 1
      JUMP (PC, 0x12a6);                         // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_804.;
wr_ufsc_ret_804.:
      R1 = DM(13, I0);
      F0 = F0 * F1;
      DM(-55, I5) = R0;
      R0 = DM(12, I0);
      R1 = DM(17, I0);
      F0 = F0 * F1;
      DM(12, I0) = R0;
      I12 = 0x82cddc;                        // return address - 1: wr_ufsc_ret_805. - 1
      JUMP (PC, 0x10b0);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_805.;
wr_ufsc_ret_805.:
      DM(12, I0) = R0;
      R0 = DM(13, I0);
      R1 = DM(18, I0);
      F0 = F0 * F1;
      DM(13, I0) = R0;
      I12 = 0x82cdeb;                        // return address - 1: wr_ufsc_ret_806. - 1
      JUMP (PC, 0x10a1);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_806.;
wr_ufsc_ret_806.:
      DM(13, I0) = R0;
      R0 = DM(-55, I5);
      DM(-45, I5) = R0;
.GLOBAL wr_ufsc_else_800.;
wr_ufsc_else_800.:
.GLOBAL wr_ufsc_fi_799.;
wr_ufsc_fi_799.:
.GLOBAL wr_ufsc_fi_794.;
wr_ufsc_fi_794.:
.GLOBAL wr_ufsc_fi_784.;
wr_ufsc_fi_784.:
      R0 = DM(0, I0);
      R1 = R1 - R1;                     // 0
      R0 = MAX(R0, R1);
      R1 = 0x5;
      R0 = MIN(R0, R1);
      R12 = LSHIFT R0 BY 2;
      R13 = -0x6dfffc84;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(-49, I5) = R0;
      R0 = DM(-29, I5);
      R1 = DM(-45, I5);
      F0 = F0 + F1;
      R1 = DM(-49, I5);
      F0 = F0 * F1;
      DM(-18, I5) = R0;
      R0 = DM(9, I0);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x75);                   // -> wr_ufsc_else_807.
      R0 = DM(10, I0);
      R1 = 0x43800000;                  // 256.0
      F0 = F0 * F1;
      I12 = 0x82ce24;                        // return address - 1: wr_ufsc_ret_808. - 1
      JUMP (PC, 0x124c);                         // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_808.;
wr_ufsc_ret_808.:
      DM(-55, I5) = R0;
      R0 = DM(10, I0);
      R1 = DM(15, I0);
      F0 = F0 + F1;
      I12 = 0x82ce31;                        // return address - 1: wr_ufsc_ret_809. - 1
      JUMP (PC, 0x1228);                         // -> wr_ufsc_sub_frac.
.GLOBAL wr_ufsc_ret_809.;
wr_ufsc_ret_809.:
      DM(10, I0) = R0;
      R0 = DM(12, I0);
      R1 = DM(16, I0);
      F0 = F0 * F1;
      R1 = DM(-55, I5);
      F0 = F0 * F1;
      R1 = DM(15, I0);
      F0 = F0 * F1;
      R1 = DM(14, I0);
      F0 = F1 + F0;
      DM(-53, I5) = R0;
      R0 = DM(11, I0);
      R1 = DM(-53, I5);
      F0 = F0 + F1;
      I12 = 0x82ce4f;                        // return address - 1: wr_ufsc_ret_810. - 1
      JUMP (PC, 0x120a);                         // -> wr_ufsc_sub_frac.
.GLOBAL wr_ufsc_ret_810.;
wr_ufsc_ret_810.:
      DM(11, I0) = R0;
      R1 = 0x43800000;                  // 256.0
      F0 = F0 * F1;
      I12 = 0x82ce5b;                        // return address - 1: wr_ufsc_ret_811. - 1
      JUMP (PC, 0x1215);                         // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_811.;
wr_ufsc_ret_811.:
      R1 = DM(13, I0);
      F0 = F0 * F1;
      DM(-55, I5) = R0;
      R0 = DM(12, I0);
      R1 = DM(17, I0);
      F0 = F0 * F1;
      DM(12, I0) = R0;
      I12 = 0x82ce6d;                        // return address - 1: wr_ufsc_ret_812. - 1
      JUMP (PC, 0x101f);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_812.;
wr_ufsc_ret_812.:
      DM(12, I0) = R0;
      R0 = DM(13, I0);
      R1 = DM(18, I0);
      F0 = F0 * F1;
      DM(13, I0) = R0;
      I12 = 0x82ce7c;                        // return address - 1: wr_ufsc_ret_813. - 1
      JUMP (PC, 0x1010);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_813.;
wr_ufsc_ret_813.:
      DM(13, I0) = R0;
      R0 = DM(-55, I5);
      R1 = 0x3c75c28f;                  // 0.014999999664723873
      F0 = F0 * F1;
      R1 = DM(-18, I5);
      F0 = F1 + F0;
      DM(-18, I5) = R0;
.GLOBAL wr_ufsc_else_807.;
wr_ufsc_else_807.:
      R8 = DM(2, I0);
      R12 = 0x1;
      R8 = R12 + R8;
      DM(2, I0) = R8;
      R0 = DM(-18, I5);
      R1 = DM(32, I0);
      F0 = F0 * F1;
      DM(-18, I5) = R0;
      R12 = DM(-0x6efff980);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_lvstep.;
wr_ufsc_rt_lvstep.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff97c) = R12;
      R0 = DM(232, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x1c);                   // -> wr_ufsc_else_814.
      R0 = R0 - R0;                     // 0.0
      DM(223, I5) = R0;
      R0 = DM(-47, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_ufsc_else_815.
      R0 = 0x3f800000;                  // 1.0
      DM(223, I5) = R0;
.GLOBAL wr_ufsc_else_815.;
wr_ufsc_else_815.:
      R0 = DM(223, I5);
      DM(224, I5) = R0;
      JUMP (PC, 0x28);                         // -> wr_ufsc_fi_816.
.GLOBAL wr_ufsc_else_814.;
wr_ufsc_else_814.:
      R0 = DM(-47, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x15);                   // -> wr_ufsc_else_817.
      R0 = DM(223, I5);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 + F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = MIN(F0, F1);
      DM(224, I5) = R0;
      JUMP (PC, 0x10);                         // -> wr_ufsc_fi_818.
.GLOBAL wr_ufsc_else_817.;
wr_ufsc_else_817.:
      R0 = DM(223, I5);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 - F1;
      R1 = R1 - R1;                     // 0.0
      F0 = MAX(F0, F1);
      DM(224, I5) = R0;
.GLOBAL wr_ufsc_fi_818.;
wr_ufsc_fi_818.:
.GLOBAL wr_ufsc_fi_816.;
wr_ufsc_fi_816.:
      R12 = DM(-0x6efff97c);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_mix.;
wr_ufsc_rt_mix.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff978) = R12;
      R0 = DM(972, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x97);                   // -> wr_ufsc_else_819.
      R0 = DM(223, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x5b);                   // -> wr_ufsc_else_820.
      R0 = DM(224, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x1c);                   // -> wr_ufsc_else_821.
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_822.;
wr_ufsc_loop_822.:
      R0 = DM(0, I4);
      DM(32, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0xa);                   // -> wr_ufsc_loop_822.
      JUMP (PC, 0x35);                         // -> wr_ufsc_fi_823.
.GLOBAL wr_ufsc_else_821.;
wr_ufsc_else_821.:
      R0 = DM(224, I5);
      R1 = DM(223, I5);
      F0 = F0 - F1;
      DM(-57, I5) = R0;
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_824.;
wr_ufsc_loop_824.:
      R0 = DM(-57, I5);
      R1 = DM(96, I4);
      F0 = F0 * F1;
      R1 = DM(223, I5);
      F0 = F1 + F0;
      R1 = DM(0, I4);
      R2 = DM(32, I4);
      F1 = F1 - F2;
      F0 = F0 * F1;
      R1 = DM(32, I4);
      F0 = F1 + F0;
      DM(32, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x1d);                   // -> wr_ufsc_loop_824.
.GLOBAL wr_ufsc_fi_823.;
wr_ufsc_fi_823.:
      JUMP (PC, 0x35);                         // -> wr_ufsc_fi_825.
.GLOBAL wr_ufsc_else_820.;
wr_ufsc_else_820.:
      R0 = DM(224, I5);
      R1 = DM(223, I5);
      F0 = F0 - F1;
      DM(-57, I5) = R0;
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_826.;
wr_ufsc_loop_826.:
      R0 = DM(-57, I5);
      R1 = DM(96, I4);
      F0 = F0 * F1;
      R1 = DM(223, I5);
      F0 = F1 + F0;
      R1 = DM(0, I4);
      R2 = DM(32, I4);
      F1 = F1 - F2;
      F0 = F0 * F1;
      R1 = DM(32, I4);
      F0 = F1 + F0;
      DM(32, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x1d);                   // -> wr_ufsc_loop_826.
.GLOBAL wr_ufsc_fi_825.;
wr_ufsc_fi_825.:
.GLOBAL wr_ufsc_else_819.;
wr_ufsc_else_819.:
      R12 = DM(-0x6efff978);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_shift.;
wr_ufsc_rt_shift.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff974) = R12;
      R13 = DM(-56, I5);
      R12 = 0xd04;
      R13 = R12 + R13;
      I3 = R13;
      R0 = DM(26, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x30);                   // -> wr_ufsc_else_827.
      R0 = R0 - R0;                     // 0.0
      DM(0, I3) = R0;
      DM(1, I3) = R0;
      DM(2, I3) = R0;
      DM(3, I3) = R0;
      DM(4, I3) = R0;
      DM(5, I3) = R0;
      DM(6, I3) = R0;
      DM(7, I3) = R0;
      DM(8, I3) = R0;
      DM(9, I3) = R0;
      DM(10, I3) = R0;
      DM(11, I3) = R0;
      DM(12, I3) = R0;
      DM(13, I3) = R0;
      DM(14, I3) = R0;
      DM(15, I3) = R0;
      DM(16, I3) = R0;
      DM(17, I3) = R0;
      DM(18, I3) = R0;
      DM(19, I3) = R0;
      R0 = 0x1;
      DM(26, I2) = R0;
.GLOBAL wr_ufsc_else_827.;
wr_ufsc_else_827.:
      R0 = DM(219, I5);
      DM(-49, I5) = R0;
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_828.;
wr_ufsc_loop_828.:
      R0 = DM(32, I4);
      DM(-54, I5) = R0;
      R0 = DM(1, I3);
      DM(-58, I5) = R0;
      R0 = DM(-54, I5);
      R1 = DM(8, I3);
      F0 = F0 + F1;
      R1 = DM(-0x6dfffccc);
      F0 = F1 * F0;
      R1 = DM(-58, I5);
      F0 = F0 - F1;
      DM(-53, I5) = R0;
      R0 = DM(8, I3);
      DM(-58, I5) = R0;
      R0 = DM(4, I3);
      DM(8, I3) = R0;
      R0 = DM(-53, I5);
      DM(4, I3) = R0;
      R0 = DM(-53, I5);
      DM(-54, I5) = R0;
      R1 = DM(9, I3);
      F0 = F0 + F1;
      R1 = DM(-0x6dfffcc8);
      F0 = F1 * F0;
      R1 = DM(-58, I5);
      F0 = F0 - F1;
      DM(-53, I5) = R0;
      R0 = DM(9, I3);
      DM(-58, I5) = R0;
      R0 = DM(5, I3);
      DM(9, I3) = R0;
      R0 = DM(-53, I5);
      DM(5, I3) = R0;
      R0 = DM(-53, I5);
      DM(-54, I5) = R0;
      R1 = DM(10, I3);
      F0 = F0 + F1;
      R1 = DM(-0x6dfffcc4);
      F0 = F1 * F0;
      R1 = DM(-58, I5);
      F0 = F0 - F1;
      DM(-53, I5) = R0;
      R0 = DM(10, I3);
      DM(-58, I5) = R0;
      R0 = DM(6, I3);
      DM(10, I3) = R0;
      R0 = DM(-53, I5);
      DM(6, I3) = R0;
      R0 = DM(-53, I5);
      DM(-54, I5) = R0;
      R1 = DM(11, I3);
      F0 = F0 + F1;
      R1 = DM(-0x6dfffcc0);
      F0 = F1 * F0;
      R1 = DM(-58, I5);
      F0 = F0 - F1;
      DM(-53, I5) = R0;
      R0 = DM(11, I3);
      DM(-58, I5) = R0;
      R0 = DM(7, I3);
      DM(11, I3) = R0;
      R0 = DM(-53, I5);
      DM(7, I3) = R0;
      R0 = DM(-53, I5);
      DM(-54, I5) = R0;
      DM(-63, I5) = R0;
      R0 = DM(32, I4);
      DM(-54, I5) = R0;
      R0 = DM(1, I3);
      DM(-58, I5) = R0;
      R0 = DM(-54, I5);
      R1 = DM(16, I3);
      F0 = F0 + F1;
      R1 = DM(-0x6dfffcbc);
      F0 = F1 * F0;
      R1 = DM(-58, I5);
      F0 = F0 - F1;
      DM(-53, I5) = R0;
      R0 = DM(16, I3);
      DM(-58, I5) = R0;
      R0 = DM(12, I3);
      DM(16, I3) = R0;
      R0 = DM(-53, I5);
      DM(12, I3) = R0;
      R0 = DM(-53, I5);
      DM(-54, I5) = R0;
      R1 = DM(17, I3);
      F0 = F0 + F1;
      R1 = DM(-0x6dfffcb8);
      F0 = F1 * F0;
      R1 = DM(-58, I5);
      F0 = F0 - F1;
      DM(-53, I5) = R0;
      R0 = DM(17, I3);
      DM(-58, I5) = R0;
      R0 = DM(13, I3);
      DM(17, I3) = R0;
      R0 = DM(-53, I5);
      DM(13, I3) = R0;
      R0 = DM(-53, I5);
      DM(-54, I5) = R0;
      R1 = DM(18, I3);
      F0 = F0 + F1;
      R1 = DM(-0x6dfffcb4);
      F0 = F1 * F0;
      R1 = DM(-58, I5);
      F0 = F0 - F1;
      DM(-53, I5) = R0;
      R0 = DM(18, I3);
      DM(-58, I5) = R0;
      R0 = DM(14, I3);
      DM(18, I3) = R0;
      R0 = DM(-53, I5);
      DM(14, I3) = R0;
      R0 = DM(-53, I5);
      DM(-54, I5) = R0;
      R1 = DM(19, I3);
      F0 = F0 + F1;
      R1 = DM(-0x6dfffcb0);
      F0 = F1 * F0;
      R1 = DM(-58, I5);
      F0 = F0 - F1;
      DM(-53, I5) = R0;
      R0 = DM(19, I3);
      DM(-58, I5) = R0;
      R0 = DM(15, I3);
      DM(19, I3) = R0;
      R0 = DM(-53, I5);
      DM(15, I3) = R0;
      R0 = DM(-53, I5);
      DM(-54, I5) = R0;
      DM(-57, I5) = R0;
      R0 = DM(0, I3);
      DM(1, I3) = R0;
      R0 = DM(32, I4);
      DM(0, I3) = R0;
      R0 = DM(3, I3);
      DM(-54, I5) = R0;
      R0 = DM(-63, I5);
      DM(3, I3) = R0;
      R0 = DM(2, I3);
      R1 = 0x43800000;                  // 256.0
      F0 = F0 * F1;
      R1 = 0x42800000;                  // 64.0
      F0 = F0 + F1;
      I12 = 0x82d106;                        // return address - 1: wr_ufsc_ret_829. - 1
      JUMP (PC, 0xf6a);                         // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_829.;
wr_ufsc_ret_829.:
      R1 = DM(-54, I5);
      F0 = F1 * F0;
      R1 = DM(2, I3);
      R2 = 0x43800000;                  // 256.0
      F1 = F1 * F2;
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x82d11a;                        // return address - 1: wr_ufsc_ret_830. - 1
      JUMP (PC, 0xf56);                         // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_830.;
wr_ufsc_ret_830.:
      F1 = PASS F0;
      F0 = PASS F2;
      R2 = DM(-57, I5);
      F1 = F2 * F1;
      F0 = F0 + F1;
      DM(0, I4) = R0;
      R0 = DM(2, I3);
      R1 = DM(-49, I5);
      F0 = F0 + F1;
      I12 = 0x82d130;                        // return address - 1: wr_ufsc_ret_831. - 1
      JUMP (PC, 0xf29);                         // -> wr_ufsc_sub_frac.
.GLOBAL wr_ufsc_ret_831.;
wr_ufsc_ret_831.:
      DM(2, I3) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x152);                   // -> wr_ufsc_loop_828.
      R0 = DM(4, I3);
      I12 = 0x82d143;                        // return address - 1: wr_ufsc_ret_832. - 1
      JUMP (PC, 0xd49);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_832.;
wr_ufsc_ret_832.:
      DM(4, I3) = R0;
      R0 = DM(5, I3);
      I12 = 0x82d14d;                        // return address - 1: wr_ufsc_ret_833. - 1
      JUMP (PC, 0xd3f);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_833.;
wr_ufsc_ret_833.:
      DM(5, I3) = R0;
      R0 = DM(6, I3);
      I12 = 0x82d157;                        // return address - 1: wr_ufsc_ret_834. - 1
      JUMP (PC, 0xd35);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_834.;
wr_ufsc_ret_834.:
      DM(6, I3) = R0;
      R0 = DM(7, I3);
      I12 = 0x82d161;                        // return address - 1: wr_ufsc_ret_835. - 1
      JUMP (PC, 0xd2b);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_835.;
wr_ufsc_ret_835.:
      DM(7, I3) = R0;
      R0 = DM(8, I3);
      I12 = 0x82d16b;                        // return address - 1: wr_ufsc_ret_836. - 1
      JUMP (PC, 0xd21);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_836.;
wr_ufsc_ret_836.:
      DM(8, I3) = R0;
      R0 = DM(9, I3);
      I12 = 0x82d175;                        // return address - 1: wr_ufsc_ret_837. - 1
      JUMP (PC, 0xd17);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_837.;
wr_ufsc_ret_837.:
      DM(9, I3) = R0;
      R0 = DM(10, I3);
      I12 = 0x82d17f;                        // return address - 1: wr_ufsc_ret_838. - 1
      JUMP (PC, 0xd0d);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_838.;
wr_ufsc_ret_838.:
      DM(10, I3) = R0;
      R0 = DM(11, I3);
      I12 = 0x82d189;                        // return address - 1: wr_ufsc_ret_839. - 1
      JUMP (PC, 0xd03);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_839.;
wr_ufsc_ret_839.:
      DM(11, I3) = R0;
      R0 = DM(12, I3);
      I12 = 0x82d193;                        // return address - 1: wr_ufsc_ret_840. - 1
      JUMP (PC, 0xcf9);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_840.;
wr_ufsc_ret_840.:
      DM(12, I3) = R0;
      R0 = DM(13, I3);
      I12 = 0x82d19d;                        // return address - 1: wr_ufsc_ret_841. - 1
      JUMP (PC, 0xcef);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_841.;
wr_ufsc_ret_841.:
      DM(13, I3) = R0;
      R0 = DM(14, I3);
      I12 = 0x82d1a7;                        // return address - 1: wr_ufsc_ret_842. - 1
      JUMP (PC, 0xce5);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_842.;
wr_ufsc_ret_842.:
      DM(14, I3) = R0;
      R0 = DM(15, I3);
      I12 = 0x82d1b1;                        // return address - 1: wr_ufsc_ret_843. - 1
      JUMP (PC, 0xcdb);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_843.;
wr_ufsc_ret_843.:
      DM(15, I3) = R0;
      R0 = DM(16, I3);
      I12 = 0x82d1bb;                        // return address - 1: wr_ufsc_ret_844. - 1
      JUMP (PC, 0xcd1);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_844.;
wr_ufsc_ret_844.:
      DM(16, I3) = R0;
      R0 = DM(17, I3);
      I12 = 0x82d1c5;                        // return address - 1: wr_ufsc_ret_845. - 1
      JUMP (PC, 0xcc7);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_845.;
wr_ufsc_ret_845.:
      DM(17, I3) = R0;
      R0 = DM(18, I3);
      I12 = 0x82d1cf;                        // return address - 1: wr_ufsc_ret_846. - 1
      JUMP (PC, 0xcbd);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_846.;
wr_ufsc_ret_846.:
      DM(18, I3) = R0;
      R0 = DM(19, I3);
      I12 = 0x82d1d9;                        // return address - 1: wr_ufsc_ret_847. - 1
      JUMP (PC, 0xcb3);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_847.;
wr_ufsc_ret_847.:
      DM(19, I3) = R0;
      R12 = DM(-0x6efff974);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_form.;
wr_ufsc_rt_form.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff970) = R12;
      R13 = DM(-56, I5);
      R12 = 0xd54;
      R13 = R12 + R13;
      I3 = R13;
      R0 = DM(27, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x14);                   // -> wr_ufsc_else_848.
      R0 = R0 - R0;                     // 0.0
      DM(5, I3) = R0;
      DM(6, I3) = R0;
      DM(10, I3) = R0;
      DM(11, I3) = R0;
      R0 = 0x1;
      DM(27, I2) = R0;
      R0 = -0x1;
      DM(0, I3) = R0;
.GLOBAL wr_ufsc_else_848.;
wr_ufsc_else_848.:
      R0 = DM(0, I3);
      R1 = DM(219, I5);
      COMP(R0, R1);
      IF EQ JUMP (PC, 0xfd);                   // -> wr_ufsc_else_849.
      R0 = DM(219, I5);
      DM(0, I3) = R0;
      R0 = DM(219, I5);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x40800000;                  // 4.0
      F0 = F0 * F1;
      DM(-49, I5) = R0;
      R0 = TRUNC F0;
      R1 = 0x3;
      R0 = MIN(R0, R1);
      DM(-35, I5) = R0;
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = DM(-49, I5);
      F0 = F1 - F0;
      DM(-44, I5) = R0;
      R0 = DM(-35, I5);
      R0 = LSHIFT R0 BY 1;
      DM(-34, I5) = R0;
      R0 = DM(-34, I5);
      R0 = R12 + R0;
      R12 = LSHIFT R0 BY 2;
      R13 = -0x6dfffcac;
      R12 = R13 + R12;
      I1 = R12;
      R1 = DM(0, I1);
      DM(-45, I5) = R1;
      R0 = DM(-34, I5);
      R12 = 0x2;
      R0 = R12 + R0;
      R12 = LSHIFT R0 BY 2;
      R12 = R13 + R12;
      I1 = R12;
      R1 = DM(0, I1);
      DM(-55, I5) = R1;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-44, I5);
      F0 = F0 - F1;
      R1 = DM(-45, I5);
      F0 = F1 * F0;
      R1 = DM(-55, I5);
      R2 = DM(-44, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(-19, I5) = R0;
      DM(221, I5) = R0;
      R0 = 0x3dffffff;                  // 0.1249999925494194
      DM(226, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0xd68;
      R13 = R12 + R13;
      DM(222, I5) = R13;
      I12 = 0x82d289;                        // return address - 1: wr_ufsc_rret_850. - 1
      JUMP (PC, 0x9f1);                         // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_850.;
wr_ufsc_rret_850.:
      R0 = DM(-34, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      R12 = LSHIFT R0 BY 2;
      R13 = -0x6dfffcac;
      R12 = R13 + R12;
      I1 = R12;
      R1 = DM(0, I1);
      DM(-45, I5) = R1;
      R0 = DM(-34, I5);
      R12 = 0x3;
      R0 = R12 + R0;
      R12 = LSHIFT R0 BY 2;
      R12 = R13 + R12;
      I1 = R12;
      R1 = DM(0, I1);
      DM(-55, I5) = R1;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-44, I5);
      F0 = F0 - F1;
      R1 = DM(-45, I5);
      F0 = F1 * F0;
      R1 = DM(-55, I5);
      R2 = DM(-44, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(-19, I5) = R0;
      DM(221, I5) = R0;
      R0 = 0x3dffffff;                  // 0.1249999925494194
      DM(226, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0xd7c;
      R13 = R12 + R13;
      DM(222, I5) = R13;
      I12 = 0x82d2d8;                        // return address - 1: wr_ufsc_rret_851. - 1
      JUMP (PC, 0x9a2);                         // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_851.;
wr_ufsc_rret_851.:
      R0 = DM(219, I5);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = 0x3d800000;                  // 0.0625
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = MIN(F0, F1);
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      F0 = F0 * F1;
      DM(-49, I5) = R0;
      R0 = DM(3, I3);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xa);                   // -> wr_ufsc_else_852.
      R0 = DM(2, I3);
      DM(1, I3) = R0;
      JUMP (PC, 0x7);                         // -> wr_ufsc_fi_853.
.GLOBAL wr_ufsc_else_852.;
wr_ufsc_else_852.:
      R0 = DM(-49, I5);
      DM(1, I3) = R0;
.GLOBAL wr_ufsc_fi_853.;
wr_ufsc_fi_853.:
      R0 = DM(-49, I5);
      DM(2, I3) = R0;
      R0 = 0x1;
      DM(3, I3) = R0;
      JUMP (PC, 0x7);                         // -> wr_ufsc_fi_854.
.GLOBAL wr_ufsc_else_849.;
wr_ufsc_else_849.:
      R0 = DM(2, I3);
      DM(1, I3) = R0;
.GLOBAL wr_ufsc_fi_854.;
wr_ufsc_fi_854.:
      R0 = DM(2, I3);
      R1 = DM(1, I3);
      F0 = F0 - F1;
      R1 = 0x3d000000;                  // 0.03125
      F0 = F0 * F1;
      DM(-19, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-48, I5) = R0;
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_855.;
wr_ufsc_loop_855.:
      R0 = DM(-48, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(230, I5) = R0;
      R0 = DM(32, I4);
      DM(227, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0xd68;
      R13 = R12 + R13;
      DM(222, I5) = R13;
      I12 = 0x82d341;                        // return address - 1: wr_ufsc_rret_856. - 1
      JUMP (PC, 0x9a2);                         // -> wr_ufsc_rt_svf_tick.
.GLOBAL wr_ufsc_rret_856.;
wr_ufsc_rret_856.:
      R0 = DM(228, I5);
      DM(-60, I5) = R0;
      R0 = DM(32, I4);
      DM(227, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0xd7c;
      R13 = R12 + R13;
      DM(222, I5) = R13;
      I12 = 0x82d35a;                        // return address - 1: wr_ufsc_rret_857. - 1
      JUMP (PC, 0x989);                         // -> wr_ufsc_rt_svf_tick.
.GLOBAL wr_ufsc_rret_857.;
wr_ufsc_rret_857.:
      R0 = DM(228, I5);
      DM(-62, I5) = R0;
      R0 = 0x3dffffff;                  // 0.1249999925494194
      R1 = DM(-60, I5);
      F0 = F0 * F1;
      R1 = 0x3dffffff;                  // 0.1249999925494194
      R2 = DM(-62, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(-49, I5) = R0;
      R0 = DM(-19, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0xa);                   // -> wr_ufsc_else_858.
      R0 = DM(2, I3);
      DM(-44, I5) = R0;
      JUMP (PC, 0x12);                         // -> wr_ufsc_fi_859.
.GLOBAL wr_ufsc_else_858.;
wr_ufsc_else_858.:
      R0 = DM(230, I5);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = DM(-19, I5);
      F0 = F0 * F1;
      R1 = DM(1, I3);
      F0 = F1 + F0;
      DM(-44, I5) = R0;
.GLOBAL wr_ufsc_fi_859.;
wr_ufsc_fi_859.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-44, I5);
      F0 = F0 - F1;
      R1 = DM(32, I4);
      F0 = F0 * F1;
      R1 = DM(-44, I5);
      R2 = DM(-49, I5);
      F1 = F1 * F2;
      R2 = 0x40000000;                  // 2.0
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(0, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-48, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-48, I5) = R0;
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x8a);                   // -> wr_ufsc_loop_855.
      R0 = DM(5, I3);
      I12 = 0x82d3b9;                        // return address - 1: wr_ufsc_ret_860. - 1
      JUMP (PC, 0xad3);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_860.;
wr_ufsc_ret_860.:
      DM(5, I3) = R0;
      R0 = DM(6, I3);
      I12 = 0x82d3c3;                        // return address - 1: wr_ufsc_ret_861. - 1
      JUMP (PC, 0xac9);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_861.;
wr_ufsc_ret_861.:
      DM(6, I3) = R0;
      R0 = DM(10, I3);
      I12 = 0x82d3cd;                        // return address - 1: wr_ufsc_ret_862. - 1
      JUMP (PC, 0xabf);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_862.;
wr_ufsc_ret_862.:
      DM(10, I3) = R0;
      R0 = DM(11, I3);
      I12 = 0x82d3d7;                        // return address - 1: wr_ufsc_ret_863. - 1
      JUMP (PC, 0xab5);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_863.;
wr_ufsc_ret_863.:
      DM(11, I3) = R0;
      R12 = DM(-0x6efff970);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_water.;
wr_ufsc_rt_water.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff96c) = R12;
      R13 = DM(-56, I5);
      R12 = 0xd90;
      R13 = R12 + R13;
      I0 = R13;
      R0 = DM(28, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x48);                   // -> wr_ufsc_else_864.
      R0 = R0 - R0;                     // 0.0
      DM(9, I0) = R0;
      DM(10, I0) = R0;
      DM(14, I0) = R0;
      DM(15, I0) = R0;
      R13 = DM(-56, I5);
      R12 = 0xddc;
      R13 = R12 + R13;
      DM(-50, I5) = R13;
      R0 = 0x6;
      DM(-51, I5) = R0;
.GLOBAL wr_ufsc_loop_865.;
wr_ufsc_loop_865.:
      R12 = DM(-50, I5);
      I3 = R12;
      R0 = R0 - R0;                     // 0.0
      DM(0, I3) = R0;
      DM(1, I3) = R0;
      DM(5, I3) = R0;
      DM(6, I3) = R0;
      DM(10, I3) = R0;
      DM(11, I3) = R0;
      R13 = DM(-50, I5);
      R12 = 0x38;
      R13 = R12 + R13;
      DM(-50, I5) = R13;
      R0 = DM(-51, I5);
      R0 = R0 - 1;
      DM(-51, I5) = R0;
      IF NE JUMP (PC, -0x1e);                   // -> wr_ufsc_loop_865.
      R0 = R0 - R0;                     // 0.0
      DM(0, I0) = R0;
      DM(1, I0) = R0;
      DM(3, I0) = R0;
      DM(5, I0) = R0;
      DM(8, I0) = R0;
      R0 = 0x1;
      DM(28, I2) = R0;
.GLOBAL wr_ufsc_else_864.;
wr_ufsc_else_864.:
      R0 = DM(219, I5);
      DM(-49, I5) = R0;
      R0 = DM(8, I0);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x219);                   // -> wr_ufsc_else_866.
      R0 = DM(6, I0);
      R1 = DM(-42, I5);
      COMP(F0, F1);
      IF NE JUMP (PC, 0x10e);                   // -> wr_ufsc_else_867.
      R0 = DM(7, I0);
      R1 = DM(-49, I5);
      COMP(F0, F1);
      IF EQ JUMP (PC, 0x103);                   // -> wr_ufsc_else_868.
      R0 = DM(-42, I5);
      DM(6, I0) = R0;
      R0 = DM(-49, I5);
      DM(7, I0) = R0;
      R0 = 0x1;
      DM(8, I0) = R0;
      R0 = DM(-42, I5);
      R1 = 0x3fe66666;                  // 1.7999999523162842
      F0 = F0 * F1;
      DM(221, I5) = R0;
      R0 = 0x3fb504f4;                  // 1.4142136573791504
      DM(226, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0xdb4;
      R13 = R12 + R13;
      DM(222, I5) = R13;
      I12 = 0x82d47d;                        // return address - 1: wr_ufsc_rret_869. - 1
      JUMP (PC, 0x7fd);                         // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_869.;
wr_ufsc_rret_869.:
      R0 = DM(-42, I5);
      R1 = 0x3fe66666;                  // 1.7999999523162842
      F0 = F0 * F1;
      DM(221, I5) = R0;
      R0 = 0x3fb504f4;                  // 1.4142136573791504
      DM(226, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0xdc8;
      R13 = R12 + R13;
      DM(222, I5) = R13;
      I12 = 0x82d49b;                        // return address - 1: wr_ufsc_rret_870. - 1
      JUMP (PC, 0x7df);                         // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_870.;
wr_ufsc_rret_870.:
      R0 = 0x413ff8a7;                  // 11.99820613861084
      R1 = DM(-0x6fff0780);
      F0 = F0 - F1;
      R1 = 0x40a00000;                  // 5.0
      F0 = MIN(F1, F0);
      DM(-44, I5) = R0;
      R0 = DM(-42, I5);
      R1 = 0x400ccccd;                  // 2.200000047683716
      F0 = F0 * F1;
      DM(-45, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0xddc;
      R13 = R12 + R13;
      DM(-50, I5) = R13;
      R0 = 0x6;
      DM(-51, I5) = R0;
.GLOBAL wr_ufsc_loop_871.;
wr_ufsc_loop_871.:
      R12 = DM(-50, I5);
      I3 = R12;
      R0 = DM(-61, I5);
      R12 = LSHIFT R0 BY 2;
      R13 = -0x6dfffc6c;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(-55, I5) = R0;
      R0 = DM(-44, I5);
      R1 = DM(-55, I5);
      F0 = F0 * F1;
      I12 = 0x82d4df;                        // return address - 1: wr_ufsc_ret_872. - 1
      JUMP (PC, 0x9c0);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_872.;
wr_ufsc_ret_872.:
      R1 = DM(-45, I5);
      F0 = F1 * F0;
      DM(-55, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(12, I3) = R0;
      R0 = DM(-55, I5);
      R1 = 0x46960000;                  // 19200.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0xb);                   // -> wr_ufsc_else_873.
      R0 = R0 - R0;                     // 0.0
      DM(12, I3) = R0;
      R0 = 0x447a0000;                  // 1000.0
      DM(-55, I5) = R0;
.GLOBAL wr_ufsc_else_873.;
wr_ufsc_else_873.:
      R0 = DM(-55, I5);
      DM(221, I5) = R0;
      R0 = 0x3eaaaaab;                  // 0.3333333432674408
      DM(226, I5) = R0;
      R13 = DM(-50, I5);
      R12 = R12 - R12;                  // 0
      R13 = R12 + R13;
      DM(222, I5) = R13;
      I12 = 0x82d514;                        // return address - 1: wr_ufsc_rret_874. - 1
      JUMP (PC, 0x766);                         // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_874.;
wr_ufsc_rret_874.:
      R0 = 0x3d23d70a;                  // 0.03999999910593033
      R1 = DM(-49, I5);
      F0 = F0 * F1;
      R1 = 0x3f851eb8;                  // 1.0399999618530273
      F0 = F1 + F0;
      R1 = DM(-55, I5);
      F0 = F1 * F0;
      DM(221, I5) = R0;
      R0 = 0x3d924924;                  // 0.0714285671710968
      DM(226, I5) = R0;
      R13 = DM(-50, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(222, I5) = R13;
      I12 = 0x82d53b;                        // return address - 1: wr_ufsc_rret_875. - 1
      JUMP (PC, 0x73f);                         // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_875.;
wr_ufsc_rret_875.:
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R13 = DM(-50, I5);
      R12 = 0x38;
      R13 = R12 + R13;
      DM(-50, I5) = R13;
      R0 = DM(-51, I5);
      R0 = R0 - 1;
      DM(-51, I5) = R0;
      IF NE JUMP (PC, -0x90);                   // -> wr_ufsc_loop_871.
.GLOBAL wr_ufsc_else_868.;
wr_ufsc_else_868.:
      JUMP (PC, 0x103);                         // -> wr_ufsc_fi_876.
.GLOBAL wr_ufsc_else_867.;
wr_ufsc_else_867.:
      R0 = DM(-42, I5);
      DM(6, I0) = R0;
      R0 = DM(-49, I5);
      DM(7, I0) = R0;
      R0 = 0x1;
      DM(8, I0) = R0;
      R0 = DM(-42, I5);
      R1 = 0x3fe66666;                  // 1.7999999523162842
      F0 = F0 * F1;
      DM(221, I5) = R0;
      R0 = 0x3fb504f4;                  // 1.4142136573791504
      DM(226, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0xdb4;
      R13 = R12 + R13;
      DM(222, I5) = R13;
      I12 = 0x82d580;                        // return address - 1: wr_ufsc_rret_877. - 1
      JUMP (PC, 0x6fa);                         // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_877.;
wr_ufsc_rret_877.:
      R0 = DM(-42, I5);
      R1 = 0x3fe66666;                  // 1.7999999523162842
      F0 = F0 * F1;
      DM(221, I5) = R0;
      R0 = 0x3fb504f4;                  // 1.4142136573791504
      DM(226, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0xdc8;
      R13 = R12 + R13;
      DM(222, I5) = R13;
      I12 = 0x82d59e;                        // return address - 1: wr_ufsc_rret_878. - 1
      JUMP (PC, 0x6dc);                         // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_878.;
wr_ufsc_rret_878.:
      R0 = 0x413ff8a7;                  // 11.99820613861084
      R1 = DM(-0x6fff0780);
      F0 = F0 - F1;
      R1 = 0x40a00000;                  // 5.0
      F0 = MIN(F1, F0);
      DM(-44, I5) = R0;
      R0 = DM(-42, I5);
      R1 = 0x400ccccd;                  // 2.200000047683716
      F0 = F0 * F1;
      DM(-45, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0xddc;
      R13 = R12 + R13;
      DM(-50, I5) = R13;
      R0 = 0x6;
      DM(-51, I5) = R0;
.GLOBAL wr_ufsc_loop_879.;
wr_ufsc_loop_879.:
      R12 = DM(-50, I5);
      I3 = R12;
      R0 = DM(-61, I5);
      R12 = LSHIFT R0 BY 2;
      R13 = -0x6dfffc6c;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(-55, I5) = R0;
      R0 = DM(-44, I5);
      R1 = DM(-55, I5);
      F0 = F0 * F1;
      I12 = 0x82d5e2;                        // return address - 1: wr_ufsc_ret_880. - 1
      JUMP (PC, 0x8bd);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_880.;
wr_ufsc_ret_880.:
      R1 = DM(-45, I5);
      F0 = F1 * F0;
      DM(-55, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(12, I3) = R0;
      R0 = DM(-55, I5);
      R1 = 0x46960000;                  // 19200.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0xb);                   // -> wr_ufsc_else_881.
      R0 = R0 - R0;                     // 0.0
      DM(12, I3) = R0;
      R0 = 0x447a0000;                  // 1000.0
      DM(-55, I5) = R0;
.GLOBAL wr_ufsc_else_881.;
wr_ufsc_else_881.:
      R0 = DM(-55, I5);
      DM(221, I5) = R0;
      R0 = 0x3eaaaaab;                  // 0.3333333432674408
      DM(226, I5) = R0;
      R13 = DM(-50, I5);
      R12 = R12 - R12;                  // 0
      R13 = R12 + R13;
      DM(222, I5) = R13;
      I12 = 0x82d617;                        // return address - 1: wr_ufsc_rret_882. - 1
      JUMP (PC, 0x663);                         // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_882.;
wr_ufsc_rret_882.:
      R0 = 0x3d23d70a;                  // 0.03999999910593033
      R1 = DM(-49, I5);
      F0 = F0 * F1;
      R1 = 0x3f851eb8;                  // 1.0399999618530273
      F0 = F1 + F0;
      R1 = DM(-55, I5);
      F0 = F1 * F0;
      DM(221, I5) = R0;
      R0 = 0x3d924924;                  // 0.0714285671710968
      DM(226, I5) = R0;
      R13 = DM(-50, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(222, I5) = R13;
      I12 = 0x82d63e;                        // return address - 1: wr_ufsc_rret_883. - 1
      JUMP (PC, 0x63c);                         // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_883.;
wr_ufsc_rret_883.:
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R13 = DM(-50, I5);
      R12 = 0x38;
      R13 = R12 + R13;
      DM(-50, I5) = R13;
      R0 = DM(-51, I5);
      R0 = R0 - 1;
      DM(-51, I5) = R0;
      IF NE JUMP (PC, -0x90);                   // -> wr_ufsc_loop_879.
.GLOBAL wr_ufsc_fi_876.;
wr_ufsc_fi_876.:
      JUMP (PC, 0x103);                         // -> wr_ufsc_fi_884.
.GLOBAL wr_ufsc_else_866.;
wr_ufsc_else_866.:
      R0 = DM(-42, I5);
      DM(6, I0) = R0;
      R0 = DM(-49, I5);
      DM(7, I0) = R0;
      R0 = 0x1;
      DM(8, I0) = R0;
      R0 = DM(-42, I5);
      R1 = 0x3fe66666;                  // 1.7999999523162842
      F0 = F0 * F1;
      DM(221, I5) = R0;
      R0 = 0x3fb504f4;                  // 1.4142136573791504
      DM(226, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0xdb4;
      R13 = R12 + R13;
      DM(222, I5) = R13;
      I12 = 0x82d683;                        // return address - 1: wr_ufsc_rret_885. - 1
      JUMP (PC, 0x5f7);                         // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_885.;
wr_ufsc_rret_885.:
      R0 = DM(-42, I5);
      R1 = 0x3fe66666;                  // 1.7999999523162842
      F0 = F0 * F1;
      DM(221, I5) = R0;
      R0 = 0x3fb504f4;                  // 1.4142136573791504
      DM(226, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0xdc8;
      R13 = R12 + R13;
      DM(222, I5) = R13;
      I12 = 0x82d6a1;                        // return address - 1: wr_ufsc_rret_886. - 1
      JUMP (PC, 0x5d9);                         // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_886.;
wr_ufsc_rret_886.:
      R0 = 0x413ff8a7;                  // 11.99820613861084
      R1 = DM(-0x6fff0780);
      F0 = F0 - F1;
      R1 = 0x40a00000;                  // 5.0
      F0 = MIN(F1, F0);
      DM(-44, I5) = R0;
      R0 = DM(-42, I5);
      R1 = 0x400ccccd;                  // 2.200000047683716
      F0 = F0 * F1;
      DM(-45, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-61, I5) = R0;
      R13 = DM(-56, I5);
      R12 = 0xddc;
      R13 = R12 + R13;
      DM(-50, I5) = R13;
      R0 = 0x6;
      DM(-51, I5) = R0;
.GLOBAL wr_ufsc_loop_887.;
wr_ufsc_loop_887.:
      R12 = DM(-50, I5);
      I3 = R12;
      R0 = DM(-61, I5);
      R12 = LSHIFT R0 BY 2;
      R13 = -0x6dfffc6c;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(-55, I5) = R0;
      R0 = DM(-44, I5);
      R1 = DM(-55, I5);
      F0 = F0 * F1;
      I12 = 0x82d6e5;                        // return address - 1: wr_ufsc_ret_888. - 1
      JUMP (PC, 0x7ba);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_888.;
wr_ufsc_ret_888.:
      R1 = DM(-45, I5);
      F0 = F1 * F0;
      DM(-55, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(12, I3) = R0;
      R0 = DM(-55, I5);
      R1 = 0x46960000;                  // 19200.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0xb);                   // -> wr_ufsc_else_889.
      R0 = R0 - R0;                     // 0.0
      DM(12, I3) = R0;
      R0 = 0x447a0000;                  // 1000.0
      DM(-55, I5) = R0;
.GLOBAL wr_ufsc_else_889.;
wr_ufsc_else_889.:
      R0 = DM(-55, I5);
      DM(221, I5) = R0;
      R0 = 0x3eaaaaab;                  // 0.3333333432674408
      DM(226, I5) = R0;
      R13 = DM(-50, I5);
      R12 = R12 - R12;                  // 0
      R13 = R12 + R13;
      DM(222, I5) = R13;
      I12 = 0x82d71a;                        // return address - 1: wr_ufsc_rret_890. - 1
      JUMP (PC, 0x560);                         // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_890.;
wr_ufsc_rret_890.:
      R0 = 0x3d23d70a;                  // 0.03999999910593033
      R1 = DM(-49, I5);
      F0 = F0 * F1;
      R1 = 0x3f851eb8;                  // 1.0399999618530273
      F0 = F1 + F0;
      R1 = DM(-55, I5);
      F0 = F1 * F0;
      DM(221, I5) = R0;
      R0 = 0x3d924924;                  // 0.0714285671710968
      DM(226, I5) = R0;
      R13 = DM(-50, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(222, I5) = R13;
      I12 = 0x82d741;                        // return address - 1: wr_ufsc_rret_891. - 1
      JUMP (PC, 0x539);                         // -> wr_ufsc_rt_svf_set.
.GLOBAL wr_ufsc_rret_891.;
wr_ufsc_rret_891.:
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-61, I5) = R0;
      R13 = DM(-50, I5);
      R12 = 0x38;
      R13 = R12 + R13;
      DM(-50, I5) = R13;
      R0 = DM(-51, I5);
      R0 = R0 - 1;
      DM(-51, I5) = R0;
      IF NE JUMP (PC, -0x90);                   // -> wr_ufsc_loop_887.
.GLOBAL wr_ufsc_fi_884.;
wr_ufsc_fi_884.:
      R12 = -0x6efffd14;
      I1 = R12;
      R12 = -0x6efffd94;
      I2 = R12;
      R0 = DM(9, I0);
      R3 = DM(10, I0);
      R4 = DM(11, I0);
      R5 = DM(12, I0);
      R6 = DM(13, I0);
      I12 = 0x82d773;                        // return address - 1: wr_ufsc_rret_892. - 1
      JUMP (PC, 0x5ac);                         // -> wr_ufsc_rt_wfil2.
.GLOBAL wr_ufsc_rret_892.;
wr_ufsc_rret_892.:
      DM(9, I0) = R0;
      DM(10, I0) = R3;
      R12 = -0x6efffd94;
      I1 = R12;
      I2 = R12;
      R0 = DM(14, I0);
      R3 = DM(15, I0);
      R4 = DM(16, I0);
      R5 = DM(17, I0);
      R6 = DM(18, I0);
      I12 = 0x82d78e;                        // return address - 1: wr_ufsc_rret_893. - 1
      JUMP (PC, 0x591);                         // -> wr_ufsc_rt_wfil2.
.GLOBAL wr_ufsc_rret_893.;
wr_ufsc_rret_893.:
      DM(14, I0) = R0;
      DM(15, I0) = R3;
      R12 = -0x6efffd14;
      I1 = R12;
      R12 = -0x6efffd94;
      I4 = R12;
      R12 = -0x6efffc94;
      I2 = R12;
      R10 = 0x10;
.GLOBAL wr_ufsc_loop_894.;
wr_ufsc_loop_894.:
      R1 = DM(I4, M6);
      R0 = DM(I1, M6);
      F0 = F0 - F1;
      DM(I2, M6) = F0;
      R1 = DM(I4, M6);
      R0 = DM(I1, M6);
      F0 = F0 - F1;
      DM(I2, M6) = F0;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x9);                   // -> wr_ufsc_loop_894.
      R0 = -0x6efffe14;
      I1 = R0;
      R5 = -0x80000000;
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_895.;
wr_ufsc_loop_895.:
      DM(I1, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x2);                   // -> wr_ufsc_loop_895.
      R13 = DM(-56, I5);
      R12 = 0xddc;
      R13 = R12 + R13;
      DM(-50, I5) = R13;
      R0 = 0x6;
      DM(-51, I5) = R0;
.GLOBAL wr_ufsc_loop_896.;
wr_ufsc_loop_896.:
      R12 = DM(-50, I5);
      I3 = R12;
      R12 = -0x6efffc94;
      I1 = R12;
      R12 = -0x6efffe94;
      I2 = R12;
      R0 = DM(0, I3);
      R3 = DM(1, I3);
      R4 = DM(2, I3);
      R5 = DM(3, I3);
      R6 = DM(4, I3);
      I12 = 0x82d7e8;                        // return address - 1: wr_ufsc_rret_897. - 1
      JUMP (PC, 0x580);                         // -> wr_ufsc_rt_wfil1.
.GLOBAL wr_ufsc_rret_897.;
wr_ufsc_rret_897.:
      DM(0, I3) = R0;
      DM(1, I3) = R3;
      R8 = DM(10, I3);
      R9 = DM(11, I3);
      I12 = 0x82d7f6;                        // return address - 1: wr_ufsc_rret_898. - 1
      JUMP (PC, 0x5bb);                         // -> wr_ufsc_rt_wgate.
.GLOBAL wr_ufsc_rret_898.;
wr_ufsc_rret_898.:
      DM(10, I3) = R8;
      DM(11, I3) = R9;
      R0 = DM(12, I3);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x35);                   // -> wr_ufsc_else_899.
      R12 = -0x6efffc94;
      I1 = R12;
      R12 = -0x6efffe94;
      I2 = R12;
      R0 = DM(5, I3);
      R3 = DM(6, I3);
      R4 = DM(7, I3);
      R5 = DM(8, I3);
      R6 = DM(9, I3);
      I12 = 0x82d81b;                        // return address - 1: wr_ufsc_rret_900. - 1
      JUMP (PC, 0x54d);                         // -> wr_ufsc_rt_wfil1.
.GLOBAL wr_ufsc_rret_900.;
wr_ufsc_rret_900.:
      DM(5, I3) = R0;
      DM(6, I3) = R3;
      R12 = -0x6efffe14;
      I1 = R12;
      I2 = R12;
      R6 = R6 - R6;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_901.;
wr_ufsc_loop_901.:
      R5 = DM(I1, M6);
      F5 = F5 + F6;
      DM(I2, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x4);                   // -> wr_ufsc_loop_901.
      JUMP (PC, 0x29);                         // -> wr_ufsc_fi_902.
.GLOBAL wr_ufsc_else_899.;
wr_ufsc_else_899.:
      R12 = -0x6efffc94;
      I1 = R12;
      R12 = -0x6efffe94;
      I4 = R12;
      R12 = -0x6efffe14;
      I2 = R12;
      R0 = DM(5, I3);
      R3 = DM(6, I3);
      R4 = DM(7, I3);
      R5 = DM(8, I3);
      R6 = DM(9, I3);
      R2 = 0x3d924924;                  // 0.0714285671710968
      I12 = 0x82d855;                        // return address - 1: wr_ufsc_rret_903. - 1
      JUMP (PC, 0x5c8);                         // -> wr_ufsc_rt_wcar.
.GLOBAL wr_ufsc_rret_903.;
wr_ufsc_rret_903.:
      DM(5, I3) = R0;
      DM(6, I3) = R3;
.GLOBAL wr_ufsc_fi_902.;
wr_ufsc_fi_902.:
      R13 = DM(-50, I5);
      R12 = 0x38;
      R13 = R12 + R13;
      DM(-50, I5) = R13;
      R0 = DM(-51, I5);
      R0 = R0 - 1;
      DM(-51, I5) = R0;
      IF NE JUMP (PC, -0x9c);                   // -> wr_ufsc_loop_896.
      R12 = DM(-56, I5);
      I2 = R12;
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_904.;
wr_ufsc_loop_904.:
      R0 = DM(64, I4);
      R1 = DM(64, I4);
      F0 = F0 * F1;
      R1 = DM(0, I0);
      F0 = F1 + F0;
      DM(0, I0) = R0;
      R0 = DM(-32, I4);
      R1 = DM(-32, I4);
      F0 = F0 * F1;
      R1 = DM(1, I0);
      F0 = F1 + F0;
      DM(1, I0) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x1e);                   // -> wr_ufsc_loop_904.
      R0 = 0x3f800000;                  // 1.0
      DM(-45, I5) = R0;
      R0 = DM(1, I0);
      R1 = 0x1e3ce508;                  // 9.999999682655225e-21
      COMP(F0, F1);
      IF LE JUMP (PC, 0x2e);                   // -> wr_ufsc_else_905.
      R0 = DM(1, I0);
      I12 = 0x82d8ad;                        // return address - 1: wr_ufsc_ret_906. - 1
      JUMP (PC, 0x6d5);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_906.;
wr_ufsc_ret_906.:
      R1 = DM(0, I0);
      F0 = F1 * F0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x1a);                   // -> wr_ufsc_else_907.
      R1 = 0xda24260;                   // 1.0000000031710769e-30
      F1 = MAX(F0, F1);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x82d8c5;                        // return address - 1: wr_ufsc_ret_908. - 1
      JUMP (PC, 0x721);                         // -> wr_ufsc_sub_rsqrt.
.GLOBAL wr_ufsc_ret_908.;
wr_ufsc_ret_908.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      JUMP (PC, 0x4);                         // -> wr_ufsc_fi_909.
.GLOBAL wr_ufsc_else_907.;
wr_ufsc_else_907.:
      R0 = R0 - R0;                     // 0.0
.GLOBAL wr_ufsc_fi_909.;
wr_ufsc_fi_909.:
      DM(-45, I5) = R0;
.GLOBAL wr_ufsc_else_905.;
wr_ufsc_else_905.:
      R0 = DM(-45, I5);
      R1 = 0x41800000;                  // 16.0
      F0 = MIN(F0, F1);
      DM(-45, I5) = R0;
      R0 = DM(3, I0);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xa);                   // -> wr_ufsc_else_910.
      R0 = DM(2, I0);
      DM(-55, I5) = R0;
      JUMP (PC, 0x7);                         // -> wr_ufsc_fi_911.
.GLOBAL wr_ufsc_else_910.;
wr_ufsc_else_910.:
      R0 = DM(-45, I5);
      DM(-55, I5) = R0;
.GLOBAL wr_ufsc_fi_911.;
wr_ufsc_fi_911.:
      R0 = DM(-45, I5);
      DM(2, I0) = R0;
      R0 = 0x1;
      DM(3, I0) = R0;
      R0 = DM(5, I0);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xa);                   // -> wr_ufsc_else_912.
      R0 = DM(4, I0);
      DM(-44, I5) = R0;
      JUMP (PC, 0x7);                         // -> wr_ufsc_fi_913.
.GLOBAL wr_ufsc_else_912.;
wr_ufsc_else_912.:
      R0 = DM(-49, I5);
      DM(-44, I5) = R0;
.GLOBAL wr_ufsc_fi_913.;
wr_ufsc_fi_913.:
      R0 = DM(-49, I5);
      DM(4, I0) = R0;
      R0 = 0x1;
      DM(5, I0) = R0;
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_914.;
wr_ufsc_loop_914.:
      R0 = DM(-45, I5);
      R1 = DM(-55, I5);
      F0 = F0 - F1;
      R1 = DM(96, I4);
      F0 = F0 * F1;
      R1 = DM(-55, I5);
      F0 = F1 + F0;
      DM(-60, I5) = R0;
      R0 = DM(-44, I5);
      R1 = DM(-49, I5);
      COMP(F0, F1);
      IF NE JUMP (PC, 0xa);                   // -> wr_ufsc_else_915.
      R0 = DM(-49, I5);
      DM(-62, I5) = R0;
      JUMP (PC, 0x12);                         // -> wr_ufsc_fi_916.
.GLOBAL wr_ufsc_else_915.;
wr_ufsc_else_915.:
      R0 = DM(-49, I5);
      R1 = DM(-44, I5);
      F0 = F0 - F1;
      R1 = DM(96, I4);
      F0 = F0 * F1;
      R1 = DM(-44, I5);
      F0 = F1 + F0;
      DM(-62, I5) = R0;
.GLOBAL wr_ufsc_fi_916.;
wr_ufsc_fi_916.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-62, I5);
      F0 = F0 - F1;
      R1 = DM(64, I4);
      F0 = F1 * F0;
      R1 = DM(0, I4);
      F0 = F1 + F0;
      R1 = DM(-32, I4);
      R2 = DM(-60, I5);
      F1 = F1 * F2;
      R2 = DM(-62, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(0, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x4d);                   // -> wr_ufsc_loop_914.
      R0 = DM(9, I0);
      I12 = 0x82d96c;                        // return address - 1: wr_ufsc_ret_917. - 1
      JUMP (PC, 0x520);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_917.;
wr_ufsc_ret_917.:
      DM(9, I0) = R0;
      R0 = DM(10, I0);
      I12 = 0x82d976;                        // return address - 1: wr_ufsc_ret_918. - 1
      JUMP (PC, 0x516);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_918.;
wr_ufsc_ret_918.:
      DM(10, I0) = R0;
      R0 = DM(14, I0);
      I12 = 0x82d980;                        // return address - 1: wr_ufsc_ret_919. - 1
      JUMP (PC, 0x50c);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_919.;
wr_ufsc_ret_919.:
      DM(14, I0) = R0;
      R0 = DM(15, I0);
      I12 = 0x82d98a;                        // return address - 1: wr_ufsc_ret_920. - 1
      JUMP (PC, 0x502);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_920.;
wr_ufsc_ret_920.:
      DM(15, I0) = R0;
      R13 = DM(-56, I5);
      R12 = 0xddc;
      R13 = R12 + R13;
      DM(-50, I5) = R13;
      R0 = 0x6;
      DM(-51, I5) = R0;
.GLOBAL wr_ufsc_loop_921.;
wr_ufsc_loop_921.:
      R12 = DM(-50, I5);
      I3 = R12;
      R0 = DM(0, I3);
      I12 = 0x82d9a4;                        // return address - 1: wr_ufsc_ret_922. - 1
      JUMP (PC, 0x4e8);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_922.;
wr_ufsc_ret_922.:
      DM(0, I3) = R0;
      R0 = DM(1, I3);
      I12 = 0x82d9ae;                        // return address - 1: wr_ufsc_ret_923. - 1
      JUMP (PC, 0x4de);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_923.;
wr_ufsc_ret_923.:
      DM(1, I3) = R0;
      R0 = DM(5, I3);
      I12 = 0x82d9b8;                        // return address - 1: wr_ufsc_ret_924. - 1
      JUMP (PC, 0x4d4);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_924.;
wr_ufsc_ret_924.:
      DM(5, I3) = R0;
      R0 = DM(6, I3);
      I12 = 0x82d9c2;                        // return address - 1: wr_ufsc_ret_925. - 1
      JUMP (PC, 0x4ca);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_925.;
wr_ufsc_ret_925.:
      DM(6, I3) = R0;
      R0 = DM(10, I3);
      I12 = 0x82d9cc;                        // return address - 1: wr_ufsc_ret_926. - 1
      JUMP (PC, 0x4c0);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_926.;
wr_ufsc_ret_926.:
      DM(10, I3) = R0;
      R0 = DM(11, I3);
      I12 = 0x82d9d6;                        // return address - 1: wr_ufsc_ret_927. - 1
      JUMP (PC, 0x4b6);                         // -> wr_ufsc_sub_fl.
.GLOBAL wr_ufsc_ret_927.;
wr_ufsc_ret_927.:
      DM(11, I3) = R0;
      R13 = DM(-50, I5);
      R12 = 0x38;
      R13 = R12 + R13;
      DM(-50, I5) = R13;
      R0 = DM(-51, I5);
      R0 = R0 - 1;
      DM(-51, I5) = R0;
      IF NE JUMP (PC, -0x4d);                   // -> wr_ufsc_loop_921.
      R12 = DM(-0x6efff96c);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_fold.;
wr_ufsc_rt_fold.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff968) = R12;
      R0 = 0x41000000;                  // 8.0
      R1 = DM(221, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      DM(-63, I5) = R0;
      R1 = 0x40800000;                  // 4.0
      F0 = F0 * F1;
      R1 = 0x3e22f983;                  // 0.15915493667125702
      F0 = F0 * F1;
      DM(-57, I5) = R0;
      R0 = DM(221, I5);
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      R1 = 0x3e800000;                  // 0.25
      F0 = F1 * F0;
      DM(-54, I5) = R0;
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_928.;
wr_ufsc_loop_928.:
      R0 = DM(32, I4);
      R1 = DM(-57, I5);
      F0 = F0 * F1;
      I12 = 0x82da33;                        // return address - 1: wr_ufsc_ret_929. - 1
      JUMP (PC, 0x626);                         // -> wr_ufsc_sub_frac.
.GLOBAL wr_ufsc_ret_929.;
wr_ufsc_ret_929.:
      R1 = 0x43800000;                  // 256.0
      F0 = F0 * F1;
      I12 = 0x82da3d;                        // return address - 1: wr_ufsc_ret_930. - 1
      JUMP (PC, 0x633);                         // -> wr_ufsc_sub_tab.
.GLOBAL wr_ufsc_ret_930.;
wr_ufsc_ret_930.:
      R1 = DM(-54, I5);
      F0 = F0 * F1;
      DM(0, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x20);                   // -> wr_ufsc_loop_928.
      R12 = DM(-0x6efff968);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_char.;
wr_ufsc_rt_char.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff964) = R12;
      R0 = DM(221, I5);
      R1 = DM(221, I5);
      F0 = F0 * F1;
      R1 = 0x41a00000;                  // 20.0
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      DM(-63, I5) = R0;
      R0 = 0x3dcccccd;                  // 0.10000000149011612
      R1 = DM(221, I5);
      F0 = F0 * F1;
      DM(-57, I5) = R0;
      R0 = DM(-63, I5);
      I12 = 0x82da7b;                        // return address - 1: wr_ufsc_ret_931. - 1
      JUMP (PC, 0x467);                         // -> wr_ufsc_sub_tanh.
.GLOBAL wr_ufsc_ret_931.;
wr_ufsc_ret_931.:
      I12 = 0x82da81;                        // return address - 1: wr_ufsc_ret_932. - 1
      JUMP (PC, 0x501);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_932.;
wr_ufsc_ret_932.:
      DM(-54, I5) = R0;
      R0 = DM(-57, I5);
      I12 = 0x82da8b;                        // return address - 1: wr_ufsc_ret_933. - 1
      JUMP (PC, 0x457);                         // -> wr_ufsc_sub_tanh.
.GLOBAL wr_ufsc_ret_933.;
wr_ufsc_ret_933.:
      DM(-58, I5) = R0;
      R0 = -0x6efffd94;
      I4 = R0;
      R0 = 0x20;
      DM(-64, I5) = R0;
.GLOBAL wr_ufsc_loop_934.;
wr_ufsc_loop_934.:
      R0 = DM(32, I4);
      R1 = DM(-63, I5);
      F0 = F0 * F1;
      R1 = DM(-57, I5);
      F0 = F0 + F1;
      I12 = 0x82daa4;                        // return address - 1: wr_ufsc_ret_935. - 1
      JUMP (PC, 0x43e);                         // -> wr_ufsc_sub_tanh.
.GLOBAL wr_ufsc_ret_935.;
wr_ufsc_ret_935.:
      R1 = DM(-54, I5);
      F0 = F0 * F1;
      R1 = DM(-58, I5);
      F0 = F0 - F1;
      DM(0, I4) = R0;
      R12 = DM(I4, M6);
      R0 = DM(-64, I5);
      R0 = R0 - 1;
      DM(-64, I5) = R0;
      IF NE JUMP (PC, -0x1c);                   // -> wr_ufsc_loop_934.
      R12 = DM(-0x6efff964);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_gsetup.;
wr_ufsc_rt_gsetup.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff960) = R12;
      R0 = DM(9, I0);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x59);                   // -> wr_ufsc_else_936.
      R0 = DM(33, I0);
      R1 = 0x3cf5c28f;                  // 0.029999999329447746
      F0 = MIN(F0, F1);
      DM(-58, I5) = R0;
      R0 = DM(39, I0);
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(14, I0) = R0;
      R0 = DM(39, I0);
      R1 = DM(34, I0);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(15, I0) = R0;
      R0 = DM(35, I0);
      R1 = 0x40c00000;                  // 6.0
      F0 = F0 * F1;
      DM(16, I0) = R0;
      R0 = DM(-58, I5);
      I12 = 0x82daf3;                        // return address - 1: wr_ufsc_ret_937. - 1
      JUMP (PC, 0x48f);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_937.;
wr_ufsc_ret_937.:
      R1 = -0x4803deeb;                 // -3.0056145988055505e-05
      F0 = F1 * F0;
      I12 = 0x82dafe;                        // return address - 1: wr_ufsc_ret_938. - 1
      JUMP (PC, 0x3a1);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_938.;
wr_ufsc_ret_938.:
      DM(17, I0) = R0;
      R0 = 0x40400000;                  // 3.0
      R1 = DM(-58, I5);
      F0 = F0 * F1;
      R1 = 0x3ba3d70a;                  // 0.004999999888241291
      F0 = F0 + F1;
      I12 = 0x82db10;                        // return address - 1: wr_ufsc_ret_939. - 1
      JUMP (PC, 0x472);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_939.;
wr_ufsc_ret_939.:
      R1 = -0x4803deeb;                 // -3.0056145988055505e-05
      F0 = F1 * F0;
      I12 = 0x82db1b;                        // return address - 1: wr_ufsc_ret_940. - 1
      JUMP (PC, 0x384);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_940.;
wr_ufsc_ret_940.:
      DM(18, I0) = R0;
.GLOBAL wr_ufsc_else_936.;
wr_ufsc_else_936.:
      R0 = DM(0, I0);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x27);                   // -> wr_ufsc_else_941.
      R0 = DM(33, I0);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 * F1;
      I12 = 0x82db2f;                        // return address - 1: wr_ufsc_ret_942. - 1
      JUMP (PC, 0x453);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_942.;
wr_ufsc_ret_942.:
      R1 = -0x4803deeb;                 // -3.0056145988055505e-05
      F0 = F1 * F0;
      I12 = 0x82db3a;                        // return address - 1: wr_ufsc_ret_943. - 1
      JUMP (PC, 0x365);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_943.;
wr_ufsc_ret_943.:
      DM(24, I0) = R0;
      R0 = 0x3e19999a;                  // 0.15000000596046448
      R1 = DM(36, I0);
      F0 = F0 * F1;
      DM(25, I0) = R0;
      JUMP (PC, 0x12c);                         // -> wr_ufsc_fi_944.
.GLOBAL wr_ufsc_else_941.;
wr_ufsc_else_941.:
      R0 = DM(0, I0);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x5b);                   // -> wr_ufsc_else_945.
      R0 = DM(37, I0);
      DM(-34, I5) = R0;
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x4113a93e;                  // 9.228818893432617
      F0 = F0 * F1;
      I12 = 0x82db64;                        // return address - 1: wr_ufsc_ret_946. - 1
      JUMP (PC, 0x33b);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_946.;
wr_ufsc_ret_946.:
      R1 = 0x40a00000;                  // 5.0
      F0 = F1 * F0;
      R1 = 0x3f000000;                  // 0.5
      R2 = DM(32, I0);
      F1 = F1 + F2;
      F0 = F0 * F1;
      DM(-54, I5) = R0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(26, I0) = R0;
      R0 = DM(33, I0);
      I12 = 0x82db80;                        // return address - 1: wr_ufsc_ret_947. - 1
      JUMP (PC, 0x402);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_947.;
wr_ufsc_ret_947.:
      R1 = -0x4803deeb;                 // -3.0056145988055505e-05
      F0 = F1 * F0;
      I12 = 0x82db8b;                        // return address - 1: wr_ufsc_ret_948. - 1
      JUMP (PC, 0x314);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_948.;
wr_ufsc_ret_948.:
      DM(27, I0) = R0;
      R0 = DM(-54, I5);
      R1 = DM(33, I0);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = MAX(F0, F1);
      I12 = 0x82db9d;                        // return address - 1: wr_ufsc_ret_949. - 1
      JUMP (PC, 0x449);                         // -> wr_ufsc_sub_rsqrt.
.GLOBAL wr_ufsc_ret_949.;
wr_ufsc_ret_949.:
      R1 = 0x40000000;                  // 2.0
      F0 = F1 * F0;
      DM(28, I0) = R0;
      JUMP (PC, 0xcc);                         // -> wr_ufsc_fi_950.
.GLOBAL wr_ufsc_else_945.;
wr_ufsc_else_945.:
      R0 = DM(0, I0);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x66);                   // -> wr_ufsc_else_951.
      R0 = DM(38, I0);
      R1 = 0x40400000;                  // 3.0
      F0 = F0 * F1;
      DM(-54, I5) = R0;
      R0 = DM(39, I0);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-58, I5) = R0;
      R0 = DM(-54, I5);
      R1 = DM(7, I0);
      F0 = F0 * F1;
      I12 = 0x82dbce;                        // return address - 1: wr_ufsc_ret_952. - 1
      JUMP (PC, 0x2d1);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_952.;
wr_ufsc_ret_952.:
      R1 = DM(-58, I5);
      F0 = F1 * F0;
      DM(29, I0) = R0;
      R0 = DM(7, I0);
      R1 = 0x3f6f7d63;                  // 0.9355069994926453
      F0 = F0 * F1;
      DM(7, I0) = R0;
      R0 = DM(-54, I5);
      R1 = DM(7, I0);
      F0 = F0 * F1;
      I12 = 0x82dbe7;                        // return address - 1: wr_ufsc_ret_953. - 1
      JUMP (PC, 0x2b8);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_953.;
wr_ufsc_ret_953.:
      R1 = DM(-58, I5);
      F0 = F1 * F0;
      DM(-53, I5) = R0;
      R1 = DM(29, I0);
      F0 = F0 - F1;
      R1 = 0x3d000000;                  // 0.03125
      F0 = F0 * F1;
      DM(30, I0) = R0;
      R0 = DM(33, I0);
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F0 * F1;
      I12 = 0x82dc02;                        // return address - 1: wr_ufsc_ret_954. - 1
      JUMP (PC, 0x380);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_954.;
wr_ufsc_ret_954.:
      R1 = -0x4803deeb;                 // -3.0056145988055505e-05
      F0 = F1 * F0;
      I12 = 0x82dc0d;                        // return address - 1: wr_ufsc_ret_955. - 1
      JUMP (PC, 0x292);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_955.;
wr_ufsc_ret_955.:
      DM(31, I0) = R0;
      JUMP (PC, 0x61);                         // -> wr_ufsc_fi_956.
.GLOBAL wr_ufsc_else_951.;
wr_ufsc_else_951.:
      R0 = DM(0, I0);
      R1 = 0x5;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x59);                   // -> wr_ufsc_else_957.
      R0 = DM(33, I0);
      DM(-58, I5) = R0;
      R0 = DM(39, I0);
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(14, I0) = R0;
      R0 = DM(39, I0);
      R1 = DM(34, I0);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(15, I0) = R0;
      R0 = DM(35, I0);
      R1 = 0x3e19999a;                  // 0.15000000596046448
      F0 = MAX(F0, F1);
      R1 = 0x40c00000;                  // 6.0
      F0 = F0 * F1;
      DM(16, I0) = R0;
      R0 = DM(-58, I5);
      I12 = 0x82dc46;                        // return address - 1: wr_ufsc_ret_958. - 1
      JUMP (PC, 0x33c);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_958.;
wr_ufsc_ret_958.:
      R1 = -0x4803deeb;                 // -3.0056145988055505e-05
      F0 = F1 * F0;
      I12 = 0x82dc51;                        // return address - 1: wr_ufsc_ret_959. - 1
      JUMP (PC, 0x24e);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_959.;
wr_ufsc_ret_959.:
      DM(17, I0) = R0;
      R0 = 0x40400000;                  // 3.0
      R1 = DM(-58, I5);
      F0 = F0 * F1;
      R1 = 0x3ba3d70a;                  // 0.004999999888241291
      F0 = F0 + F1;
      I12 = 0x82dc63;                        // return address - 1: wr_ufsc_ret_960. - 1
      JUMP (PC, 0x31f);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_960.;
wr_ufsc_ret_960.:
      R1 = -0x4803deeb;                 // -3.0056145988055505e-05
      F0 = F1 * F0;
      I12 = 0x82dc6e;                        // return address - 1: wr_ufsc_ret_961. - 1
      JUMP (PC, 0x231);                         // -> wr_ufsc_sub_exp2.
.GLOBAL wr_ufsc_ret_961.;
wr_ufsc_ret_961.:
      DM(18, I0) = R0;
.GLOBAL wr_ufsc_else_957.;
wr_ufsc_else_957.:
.GLOBAL wr_ufsc_fi_956.;
wr_ufsc_fi_956.:
.GLOBAL wr_ufsc_fi_950.;
wr_ufsc_fi_950.:
.GLOBAL wr_ufsc_fi_944.;
wr_ufsc_fi_944.:
      R12 = DM(-0x6efff960);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_svf_set.;
wr_ufsc_rt_svf_set.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff95c) = R12;
      R0 = DM(221, I5);
      R1 = 0x46a8c000;                  // 21600.0
      F0 = MIN(F0, F1);
      R1 = 0x3889421e;                  // 6.54498435324058e-05
      F0 = F0 * F1;
      DM(-63, I5) = R0;
      I12 = 0x82dc90;                        // return address - 1: wr_ufsc_ret_962. - 1
      JUMP (PC, 0x335);                         // -> wr_ufsc_sub_sinp.
.GLOBAL wr_ufsc_ret_962.;
wr_ufsc_ret_962.:
      R1 = DM(-63, I5);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x82dc9c;                        // return address - 1: wr_ufsc_ret_963. - 1
      JUMP (PC, 0x305);                         // -> wr_ufsc_sub_cosp.
.GLOBAL wr_ufsc_ret_963.;
wr_ufsc_ret_963.:
      F1 = PASS F0;
      F0 = PASS F2;
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x82dcaa;                        // return address - 1: wr_ufsc_ret_964. - 1
      JUMP (PC, 0x2d8);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_964.;
wr_ufsc_ret_964.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      DM(-57, I5) = R0;
      R1 = DM(226, I5);
      F0 = F0 + F1;
      R1 = DM(-57, I5);
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      I12 = 0x82dcc4;                        // return address - 1: wr_ufsc_ret_965. - 1
      JUMP (PC, 0x2be);                         // -> wr_ufsc_sub_recip.
.GLOBAL wr_ufsc_ret_965.;
wr_ufsc_ret_965.:
      DM(-54, I5) = R0;
      R0 = DM(-57, I5);
      R2 = DM(-54, I5);
      F3 = F0 * F2;
      F4 = F0 * F3;
      R12 = DM(222, I5);
      I1 = R12;
      DM(2, I1) = R2;
      DM(3, I1) = R3;
      DM(4, I1) = R4;
      R12 = DM(-0x6efff95c);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_svf_tick.;
wr_ufsc_rt_svf_tick.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff958) = R12;
      R12 = DM(222, I5);
      I1 = R12;
      R0 = DM(227, I5);
      R1 = DM(0, I1);
      R2 = DM(1, I1);
      R3 = DM(2, I1);
      R4 = DM(3, I1);
      R5 = DM(4, I1);
      F6 = F0 - F2;
      F7 = F3 * F1;
      F8 = F4 * F6;
      F7 = F7 + F8;
      F8 = F4 * F1;
      F8 = F2 + F8;
      F9 = F5 * F6;
      F8 = F8 + F9;
      F9 = F7 + F7;
      F9 = F9 - F1;
      DM(0, I1) = R9;
      F10 = F8 + F8;
      F10 = F10 - F2;
      DM(1, I1) = R10;
      DM(228, I5) = R7;
      DM(229, I5) = R8;
      R12 = DM(-0x6efff958);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_wfil2.;
wr_ufsc_rt_wfil2.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff954) = R12;
      F12 = PASS F3;
      R8 = DM(I1, M6);
      R7 = 0x10;
      R3 = 0x1;
.GLOBAL wr_ufsc_loop_966.;
wr_ufsc_loop_966.:
      F1 = F8 - F12, R8 = DM(I1, M6);
      F9 = F0 * F4;
      F13 = F1 * F5;
      F10 = F0 * F5, F9 = F9 + F13;
      F14 = F1 * F6, F10 = F10 + F12;
      F11 = F10 + F14;
      F15 = F9 + F9;
      F0 = F15 - F0;
      F15 = F11 + F11, DM(I2, M6) = R11;
      F12 = F15 - F12;
      F1 = F8 - F12, R8 = DM(I1, M6);
      F9 = F0 * F4;
      F13 = F1 * F5;
      F10 = F0 * F5, F9 = F9 + F13;
      F14 = F1 * F6, F10 = F10 + F12;
      F11 = F10 + F14;
      F15 = F9 + F9;
      F0 = F15 - F0;
      F15 = F11 + F11, DM(I2, M6) = R11;
      F12 = F15 - F12;
      R7 = R7 - R3;
      IF NE JUMP (PC, -0x31);                   // -> wr_ufsc_loop_966.
      F3 = PASS F12;
      R12 = DM(-0x6efff954);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_wfil1.;
wr_ufsc_rt_wfil1.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff950) = R12;
      F12 = PASS F3;
      R8 = DM(I1, M6);
      R7 = 0x10;
      R3 = 0x1;
.GLOBAL wr_ufsc_loop_967.;
wr_ufsc_loop_967.:
      F1 = F8 - F12, R8 = DM(I1, M6);
      F9 = F0 * F4;
      F13 = F1 * F5;
      F10 = F0 * F5, F9 = F9 + F13;
      F14 = F1 * F6, F10 = F10 + F12;
      F11 = F10 + F14;
      F15 = F9 + F9, DM(I2, M6) = R9;
      F0 = F15 - F0;
      F15 = F11 + F11;
      F12 = F15 - F12;
      F1 = F8 - F12, R8 = DM(I1, M6);
      F9 = F0 * F4;
      F13 = F1 * F5;
      F10 = F0 * F5, F9 = F9 + F13;
      F14 = F1 * F6, F10 = F10 + F12;
      F11 = F10 + F14;
      F15 = F9 + F9, DM(I2, M6) = R9;
      F0 = F15 - F0;
      F15 = F11 + F11;
      F12 = F15 - F12;
      R7 = R7 - R3;
      IF NE JUMP (PC, -0x31);                   // -> wr_ufsc_loop_967.
      F3 = PASS F12;
      R12 = DM(-0x6efff950);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_wgate.;
wr_ufsc_rt_wgate.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff94c) = R12;
      R12 = -0x6efffe94;
      I1 = R12;
      I2 = R12;
      R1 = 0x3eaaaaab;                  // 0.3333333432674408
      R3 = 0x40000000;                  // 2.0
      R4 = 0x3f796b5d;                  // 0.9742944836616516
      R5 = 0x3f7f8e52;                  // 0.9982653856277466
      R6 = 0x3f7fbbc5;                  // 0.9989588856697083
      R7 = 0x3f7ff6e6;                  // 0.9998611211776733
      R2 = 0x7fffffff;
      R11 = 0x7ef311c7;
      R10 = 0x20;
.GLOBAL wr_ufsc_loop_968.;
wr_ufsc_loop_968.:
      R0 = DM(I1, M6);
      F0 = F1 * F0;
      R0 = R0 AND R2;
      F13 = PASS F5;
      COMP(F0, F8);
      IF LE JUMP (PC, 0x5);                   // -> wr_ufsc_else_969.
      F13 = PASS F4;
.GLOBAL wr_ufsc_else_969.;
wr_ufsc_else_969.:
      F8 = F8 - F0;
      F8 = F8 * F13;
      F8 = F0 + F8;
      F13 = PASS F7;
      COMP(F0, F9);
      IF LE JUMP (PC, 0x5);                   // -> wr_ufsc_else_970.
      F13 = PASS F6;
.GLOBAL wr_ufsc_else_970.;
wr_ufsc_else_970.:
      F9 = F9 - F0;
      F9 = F9 * F13;
      F9 = F0 + F9;
      R12 = 0x358637bd;                 // 9.999999974752427e-07
      F15 = F9 + F12;
      R14 = R11 - R15;
      F13 = F15 * F14;
      F13 = F3 - F13;
      F14 = F14 * F13;
      F13 = F15 * F14;
      F13 = F3 - F13;
      F14 = F14 * F13;
      F13 = F15 * F14;
      F13 = F3 - F13;
      F14 = F14 * F13;
      F14 = F8 * F14;
      F14 = F14 * F14;
      R12 = 0x40c00000;                 // 6.0
      F14 = MIN(F14, F12);
      DM(I2, M6) = F14;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x3c);                   // -> wr_ufsc_loop_968.
      R12 = DM(-0x6efff94c);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_rt_wcar.;
wr_ufsc_rt_wcar.:
      R12 = I12;                        // the return address, in its own word
      DM(-0x6efff948) = R12;
      F12 = PASS F3;
      R8 = DM(I1, M6);
      R7 = 0x10;
      R3 = 0x1;
.GLOBAL wr_ufsc_loop_971.;
wr_ufsc_loop_971.:
      F1 = F8 - F12, R8 = DM(I1, M6);
      F9 = F0 * F4;
      F13 = F1 * F5;
      F10 = F0 * F5, F9 = F9 + F13;
      F14 = F1 * F6, F10 = F10 + F12;
      F11 = F10 + F14;
      F15 = F9 + F9;
      F0 = F15 - F0;
      F15 = F11 + F11;
      F12 = F15 - F12;
      F9 = F2 * F9;
      R13 = DM(I4, M6);
      F9 = F9 * F13;
      R13 = DM(0, I2);
      F13 = F13 + F9;
      DM(I2, M6) = F13;
      F1 = F8 - F12, R8 = DM(I1, M6);
      F9 = F0 * F4;
      F13 = F1 * F5;
      F10 = F0 * F5, F9 = F9 + F13;
      F14 = F1 * F6, F10 = F10 + F12;
      F11 = F10 + F14;
      F15 = F9 + F9;
      F0 = F15 - F0;
      F15 = F11 + F11;
      F12 = F15 - F12;
      F9 = F2 * F9;
      R13 = DM(I4, M6);
      F9 = F9 * F13;
      R13 = DM(0, I2);
      F13 = F13 + F9;
      DM(I2, M6) = F13;
      R7 = R7 - R3;
      IF NE JUMP (PC, -0x3f);                   // -> wr_ufsc_loop_971.
      F3 = PASS F12;
      R12 = DM(-0x6efff948);
      I12 = R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_half.;
wr_ufsc_sub_half.:
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R0 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP (PC, 0x6);                   // -> wr_ufsc_else_972.
      R0 = LSHIFT R0 BY -16;
.GLOBAL wr_ufsc_else_972.;
wr_ufsc_else_972.:
      R12 = 0xffff;
      R0 = R0 AND R12;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_fl.;
wr_ufsc_sub_fl.:
      F15 = PASS F0;
      R14 = 0x7fffffff;
      R13 = R15 AND R14;
      R14 = 0x2edbe6ff;                 // 1.000000013351432e-10
      COMP(F13, F14);
      IF GE JUMP (PC, 0x4);                   // -> wr_ufsc_else_973.
      R15 = R15 - R15;                  // 0.0
.GLOBAL wr_ufsc_else_973.;
wr_ufsc_else_973.:
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_exp2.;
wr_ufsc_sub_exp2.:
      F15 = PASS F0;
      R12 = -0x3d380000;                // -100.0
      F15 = MAX(F15, F12);
      R12 = 0x42c80000;                 // 100.0
      F15 = MIN(F15, F12);
      R13 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP (PC, 0xa);                   // -> wr_ufsc_else_974.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_ufsc_else_974.;
wr_ufsc_else_974.:
      F15 = F15 - F14;
      R14 = 0x3af4bcb9;                 // 0.0018671966390684247
      F14 = F14 * F15;
      R12 = 0x3c13ba9b;                 // 0.009016658179461956
      F14 = F14 + F12;
      F14 = F14 * F15;
      R12 = 0x3d648f08;                 // 0.05580046772956848
      F14 = F14 + F12;
      F14 = F14 * F15;
      R12 = 0x3e75ed97;                 // 0.2401641458272934
      F14 = F14 + F12;
      F14 = F14 * F15;
      R12 = 0x3f31725e;                 // 0.6931513547897339
      F14 = F14 + F12;
      F14 = F14 * F15;
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 + F12;
      R12 = 0x1;
      F15 = FLOAT R12 BY R13;
      F15 = F14 * F15;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_tanh.;
wr_ufsc_sub_tanh.:
      F15 = PASS F0;
      R12 = -0x3f60f5c3;                // -4.96999979019165
      F15 = MAX(F15, F12);
      R12 = 0x409f0a3d;                 // 4.96999979019165
      F15 = MIN(F15, F12);
      DM(23, I5) = R15;
      F14 = F15 * F15;
      R13 = 0x36f84d94;                 // 7.400007234537043e-06
      F13 = F13 * F14;
      R12 = 0x3b375147;                 // 0.002797202905640006
      F13 = F13 + F12;
      F13 = F13 * F14;
      R12 = 0x3e034835;                 // 0.12820513546466827
      F13 = F13 + F12;
      F13 = F13 * F14;
      R12 = 0x3f800000;                 // 1.0
      F13 = F13 + F12;
      R15 = DM(23, I5);
      F13 = F15 * F13;
      DM(24, I5) = R13;
      R15 = 0x395943e2;                 // 0.0002072002098429948
      F15 = F15 * F14;
      R12 = 0x3cbef4a9;                 // 0.023310022428631783
      F15 = F15 + F12;
      F15 = F15 * F14;
      R12 = 0x3eec4ec5;                 // 0.4615384638309479
      F15 = F15 + F12;
      F15 = F15 * F14;
      R12 = 0x3f800000;                 // 1.0
      F15 = F15 + F12;
      R12 = 0x7ef311c7;
      R14 = R12 - R15;
      F13 = F15 * F14;
      R12 = 0x40000000;                 // 2.0
      F13 = F12 - F13;
      F14 = F14 * F13;
      F13 = F15 * F14;
      F13 = F12 - F13;
      F14 = F14 * F13;
      F13 = F15 * F14;
      F13 = F12 - F13;
      F14 = F14 * F13;
      R15 = DM(24, I5);
      F15 = F15 * F14;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_vgauss.;
wr_ufsc_sub_vgauss.:
      F15 = PASS F0;
      R15 = DM(8, I2);
      R14 = LSHIFT R15 BY 13;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY -17;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY 5;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      DM(8, I2) = R15;
      R12 = -0x1f;
      F15 = FLOAT R15 BY R12;
      DM(5, I5) = R15;
      R15 = DM(8, I2);
      R14 = LSHIFT R15 BY 13;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY -17;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY 5;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      DM(8, I2) = R15;
      F15 = FLOAT R15 BY R12;
      R14 = DM(5, I5);
      F15 = F14 + F15;
      R12 = 0x3f9cc471;                 // 1.2247449159622192
      F15 = F15 * F12;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_recip.;
wr_ufsc_sub_recip.:
      F15 = PASS F0;
      R12 = 0x7ef311c7;
      R14 = R12 - R15;
      F13 = F15 * F14;
      R12 = 0x40000000;                 // 2.0
      F13 = F12 - F13;
      F14 = F14 * F13;
      F13 = F15 * F14;
      F13 = F12 - F13;
      F14 = F14 * F13;
      F13 = F15 * F14;
      F13 = F12 - F13;
      F14 = F14 * F13;
      F15 = PASS F14;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_cosp.;
wr_ufsc_sub_cosp.:
      F15 = PASS F0;
      F14 = F15 * F15;
      R15 = -0x4b7359ad;                // -2.6198048885817116e-07
      F15 = F15 * F14;
      R12 = 0x37cfc40e;                 // 2.4767618015175685e-05
      F15 = F15 + F12;
      F15 = F15 * F14;
      R12 = -0x4549f5f3;                // -0.0013888493413105607
      F15 = F15 + F12;
      F15 = F15 * F14;
      R12 = 0x3d2aaaa5;                 // 0.04166664555668831
      F15 = F15 + F12;
      F15 = F15 * F14;
      R12 = -0x41000000;                // -0.5
      F15 = F15 + F12;
      F15 = F15 * F14;
      R12 = 0x3f800000;                 // 1.0
      F15 = F15 + F12;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_sinp.;
wr_ufsc_sub_sinp.:
      F15 = PASS F0;
      F14 = F15 * F15;
      R13 = 0x362ed318;                 // 2.6050893211504444e-06
      F13 = F13 * F14;
      R12 = -0x46b04938;                // -0.0001980914967134595
      F13 = F13 + F12;
      F13 = F13 * F14;
      R12 = 0x3c08875f;                 // 0.0083330562338233
      F13 = F13 + F12;
      F13 = F13 * F14;
      R12 = -0x41d5555b;                // -0.16666658222675323
      F13 = F13 + F12;
      F13 = F13 * F14;
      R12 = 0x3f800000;                 // 1.0
      F13 = F13 + F12;
      F15 = F13 * F15;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_rsqrt.;
wr_ufsc_sub_rsqrt.:
      F15 = PASS F0;
      R14 = LSHIFT R15 BY -1;
      R12 = 0x5f3759df;
      R14 = R12 - R14;
      R12 = 0x3f000000;                 // 0.5
      F13 = F15 * F12;
      F15 = F14 * F14;
      F15 = F15 * F13;
      R12 = 0x3fc00000;                 // 1.5
      F15 = F12 - F15;
      F14 = F14 * F15;
      F15 = F14 * F14;
      F15 = F15 * F13;
      F15 = F12 - F15;
      F14 = F14 * F15;
      F15 = F14 * F14;
      F15 = F15 * F13;
      F15 = F12 - F15;
      F14 = F14 * F15;
      F15 = PASS F14;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_vbi.;
wr_ufsc_sub_vbi.:
      F15 = PASS F0;
      R15 = DM(8, I2);
      R14 = LSHIFT R15 BY 13;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY -17;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY 5;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      DM(8, I2) = R15;
      R12 = -0x1f;
      F15 = FLOAT R15 BY R12;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_vu01.;
wr_ufsc_sub_vu01.:
      F15 = PASS F0;
      R15 = DM(8, I2);
      R14 = LSHIFT R15 BY 13;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY -17;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY 5;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      DM(8, I2) = R15;
      R15 = LSHIFT R15 BY -8;
      R12 = -0x18;
      F15 = FLOAT R15 BY R12;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_frac.;
wr_ufsc_sub_frac.:
      F15 = PASS F0;
      R13 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP (PC, 0xa);                   // -> wr_ufsc_else_975.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_ufsc_else_975.;
wr_ufsc_else_975.:
      F15 = F15 - F14;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_tab.;
wr_ufsc_sub_tab.:
      F15 = PASS F0;
      R12 = R12 - R12;                  // 0.0
      F15 = MAX(F15, F12);
      R12 = 0x43a00000;                 // 320.0
      F15 = MIN(F15, F12);
      R14 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      R14 = MAX(R14, R12);
      R12 = 0x140;
      R14 = MIN(R14, R12);
      R12 = R12 - R12;                  // 0
      F13 = FLOAT R14 BY R12;
      F15 = F15 - F13;
      R14 = LSHIFT R14 BY 2;
      R12 = -0x6dfffb54;
      R14 = R12 + R14;
      I1 = R14;
      R13 = DM(0, I1);
      R12 = DM(1, I1);
      F12 = F12 - F13;
      F12 = F15 * F12;
      F15 = F13 + F12;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_fdl.;
wr_ufsc_sub_fdl.:
      R8 = EMUCLK;                      // the deadline
      R9 = DM(0x2de13c);
      R8 = R8 - R9;
      R10 = DM(0x2de000);
      R11 = DM(0x2de000);
      R10 = MAX(R10, R11);
      COMP(R8, R10);
      IF LE JUMP (PC, 0x11);                   // -> wr_ufsc_else_976.
      R13 = DM(0x26fe90);
      R12 = 0x1;
      R13 = R13 + R12;
      DM(0x26fe90) = R13;
      R0 = 0x1;
      DM(972, I2) = R0;
.GLOBAL wr_ufsc_else_976.;
wr_ufsc_else_976.:
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_expm1.;
wr_ufsc_sub_expm1.:
      F15 = PASS F0;
      R14 = 0x3ab60b61;                 // 0.0013888889225199819
      F14 = F14 * F15;
      R12 = 0x3c088889;                 // 0.008333333767950535
      F14 = F14 + F12;
      F14 = F14 * F15;
      R12 = 0x3d2aaaab;                 // 0.0416666679084301
      F14 = F14 + F12;
      F14 = F14 * F15;
      R12 = 0x3e2aaaab;                 // 0.1666666716337204
      F14 = F14 + F12;
      F14 = F14 * F15;
      R12 = 0x3f000000;                 // 0.5
      F14 = F14 + F12;
      F14 = F14 * F15;
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 + F12;
      F15 = F14 * F15;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_ggauss.;
wr_ufsc_sub_ggauss.:
      F15 = PASS F0;
      R15 = DM(1, I0);
      R14 = LSHIFT R15 BY 13;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY -17;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY 5;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      DM(1, I0) = R15;
      R12 = -0x1f;
      F15 = FLOAT R15 BY R12;
      DM(5, I5) = R15;
      R15 = DM(1, I0);
      R14 = LSHIFT R15 BY 13;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY -17;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY 5;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      DM(1, I0) = R15;
      F15 = FLOAT R15 BY R12;
      R14 = DM(5, I5);
      F15 = F14 + F15;
      R12 = 0x3f9cc471;                 // 1.2247449159622192
      F15 = F15 * F12;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_gu01.;
wr_ufsc_sub_gu01.:
      F15 = PASS F0;
      R15 = DM(1, I0);
      R14 = LSHIFT R15 BY 13;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY -17;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY 5;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      DM(1, I0) = R15;
      R15 = LSHIFT R15 BY -8;
      R12 = -0x18;
      F15 = FLOAT R15 BY R12;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_ufsc_sub_gbi.;
wr_ufsc_sub_gbi.:
      F15 = PASS F0;
      R15 = DM(1, I0);
      R14 = LSHIFT R15 BY 13;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY -17;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY 5;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      DM(1, I0) = R15;
      R12 = -0x1f;
      F15 = FLOAT R15 BY R12;
      F0 = PASS F15;
      JUMP (M14, I12);
