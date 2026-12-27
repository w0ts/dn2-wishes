// u_ligature.asm -- RIFT's LIGATURE (machine type 39) as a genie unit. RIFT by De-Pattern (DN2-Rift),
// AGPL-3.0 (src/dnfw/rift/NOTICE.md). GENERATED from dnfw.rift.genie (unit); do not edit.

.SECTION/PM seg_pmco;

.GLOBAL wr_rift_u_ligature.;
wr_rift_u_ligature.:
      R0 = -0x6effff00;
      I5 = R0;                          // the hot scratch's base + WIN words (area 1)
      R0 = DM(0x26fc0c);
      R0 = PASS R0;
      IF EQ JUMP 0x822823;                   // -> wr_ulig_else_1.
      R9 = DM(0x26fc04);
      R12 = 0xcc0;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's LIGATURE voice (area 0)
      DM(111, I5) = R12;
      R0 = R0 - R0;                     // 0
      DM(3, I2) = R0;
      DM(815, I2) = R0;
.GLOBAL wr_ulig_else_1.;
wr_ulig_else_1.:
      R9 = DM(0x26fc04);
      R12 = 0xcc0;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's LIGATURE voice (area 0)
      DM(111, I5) = R12;
      R0 = DM(0x25c4ac);
      R0 = LSHIFT R0 BY -16;
      R1 = 0x1;
      R9 = DM(0x26fc04);
      R1 = LSHIFT R1 BY R9;
      R0 = R0 AND R1;
      DM(101, I5) = R0;
      R9 = DM(0x26fc04);
      R10 = R9 + R9;
      R12 = 0x25c48e;
      R0 = R12 + R10;
      I12 = 0x822854;                        // return address - 1: wr_ulig_ret_2. - 1
      JUMP 0x8247dc;                         // -> wr_ulig_sub_half.
.GLOBAL wr_ulig_ret_2.;
wr_ulig_ret_2.:
      R8 = PASS R0;
      R12 = -0x8;
      F8 = FLOAT R8 BY R12;
      DM(45, I5) = R8;
      R0 = DM(0x25c4b0);
      R1 = 0x1;
      R9 = DM(0x26fc04);
      R1 = LSHIFT R1 BY R9;
      R0 = R0 AND R1;
      DM(50, I5) = R0;
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R12 = R12 + R13;
      R13 = 0x25c568;
      R12 = R12 + R13;
      R5 = 0x2;
      R5 = R12 AND R5;
      R1 = -0x4;
      R12 = R12 AND R1;
      I1 = R12;
      R8 = -0x6efffc98;
      I4 = R8;
      R8 = R8 + R5;
      R8 = R8 + R5;
      R7 = 0x15;
      R6 = 0x0;
.GLOBAL wr_ulig_TWO_3.;
wr_ulig_TWO_3.:
      R0 = DM(I1, M6);
      R1 = LSHIFT R0 BY 16;
      R1 = LSHIFT R1 BY -24;
      R2 = LSHIFT R0 BY -24;
      F1 = FLOAT R1 BY R6;
      F2 = FLOAT R2 BY R6;
      DM(I4, M6) = F1;
      DM(I4, M6) = F2;
      R7 = R7 - 1;
      IF NE JUMP 0x82288f;                   // -> wr_ulig_TWO_3.
      I4 = R8;
      I1 = -0x6efffd18;
      F0 = DM(0, I4);
      R1 = 0x42f00000;
      F0 = MIN(F0, F1);
      R1 = 0x3f877777;
      F0 = F0 * F1;
      R1 = 0x3f008312;
      F0 = F0 + F1;
      R0 = TRUNC F0;
      F0 = FLOAT R0 BY R6;
      DM(I1, M6) = F0;
      F0 = DM(4, I4);
      DM(I1, M6) = F0;
      F0 = DM(10, I4);
      DM(I1, M6) = F0;
      F0 = DM(15, I4);
      DM(I1, M6) = F0;
      F0 = DM(14, I4);
      DM(I1, M6) = F0;
      F0 = DM(12, I4);
      DM(I1, M6) = F0;
      F0 = DM(16, I4);
      DM(I1, M6) = F0;
      F0 = DM(19, I4);
      DM(I1, M6) = F0;
      F0 = DM(17, I4);
      DM(I1, M6) = F0;
      F0 = DM(21, I4);
      DM(I1, M6) = F0;
      F0 = DM(18, I4);
      DM(I1, M6) = F0;
      F0 = DM(32, I4);
      DM(I1, M6) = F0;
      F0 = DM(33, I4);
      DM(I1, M6) = F0;
      F0 = DM(34, I4);
      DM(I1, M6) = F0;
      F0 = DM(24, I4);
      DM(I1, M6) = F0;
      F0 = DM(25, I4);
      DM(I1, M6) = F0;
      F0 = DM(26, I4);
      DM(I1, M6) = F0;
      F0 = DM(27, I4);
      DM(I1, M6) = F0;
      F0 = DM(6, I4);
      R1 = 0x42f00000;
      F0 = MIN(F0, F1);
      R1 = 0x3f877777;
      F0 = F0 * F1;
      R1 = 0x3f008312;
      F0 = F0 + F1;
      R0 = TRUNC F0;
      F0 = FLOAT R0 BY R6;
      DM(I1, M6) = F0;
      F0 = DM(22, I4);
      DM(I1, M6) = F0;
      F0 = DM(28, I4);
      DM(I1, M6) = F0;
      F0 = DM(29, I4);
      DM(I1, M6) = F0;
      F0 = DM(30, I4);
      DM(I1, M6) = F0;
      F0 = DM(31, I4);
      DM(I1, M6) = F0;
      F0 = DM(23, I4);
      DM(I1, M6) = F0;
      F0 = DM(3, I4);
      R1 = 0x42c80000;
      F0 = MIN(F0, F1);
      R1 = 0x3fa28f5c;
      F0 = F0 * F1;
      R1 = 0x3f008312;
      F0 = F0 + F1;
      R0 = TRUNC F0;
      F0 = FLOAT R0 BY R6;
      DM(I1, M6) = F0;
      F0 = DM(9, I4);
      R1 = 0x42c80000;
      F0 = MIN(F0, F1);
      R1 = 0x3fa28f5c;
      F0 = F0 * F1;
      R1 = 0x3f008312;
      F0 = F0 + F1;
      R0 = TRUNC F0;
      F0 = FLOAT R0 BY R6;
      DM(I1, M6) = F0;
      F0 = DM(8, I4);
      R1 = 0x42c80000;
      F0 = MIN(F0, F1);
      R1 = 0x3fa28f5c;
      F0 = F0 * F1;
      R1 = 0x3f008312;
      F0 = F0 + F1;
      R0 = TRUNC F0;
      F0 = FLOAT R0 BY R6;
      DM(I1, M6) = F0;
      F0 = DM(2, I4);
      R1 = 0x42c80000;
      F0 = MIN(F0, F1);
      R1 = 0x3fa28f5c;
      F0 = F0 * F1;
      R1 = 0x3f008312;
      F0 = F0 + F1;
      R0 = TRUNC F0;
      F0 = FLOAT R0 BY R6;
      DM(I1, M6) = F0;
      F0 = DM(36, I4);
      DM(I1, M6) = F0;
      F0 = DM(37, I4);
      DM(I1, M6) = F0;
      F0 = DM(38, I4);
      DM(I1, M6) = F0;
      R0 = DM(3, I2);
      R1 = 0x4c494721;
      COMP(R0, R1);
      IF EQ JUMP 0x8229ad;                   // -> wr_ulig_else_4.
      R12 = DM(111, I5);
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0x32c;
.GLOBAL wr_ulig_loop_5.;
wr_ulig_loop_5.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x82297f;                   // -> wr_ulig_loop_5.
      R9 = DM(0x26fc04);
      R9 = R9 + 1;
      R12 = 0x1000193;
      R0 = R9 * R12 (SSI);
      R8 = PASS R0;
      R12 = 0x6c696700;
      R0 = R8 + R12;
      DM(4, I2) = R0;
      R12 = 0x5bd1e995;
      R1 = PASS R0;
      R2 = R1 AND R12;
      R1 = R1 OR R12;
      R1 = R1 - R2;
      IF NE JUMP 0x8229a2;                   // -> wr_ulig_else_6.
      R1 = 0x1;
.GLOBAL wr_ulig_else_6.;
wr_ulig_else_6.:
      DM(5, I2) = R1;
      R0 = -0x1;
      DM(13, I2) = R0;
      R0 = 0x4c494721;
      DM(3, I2) = R0;
.GLOBAL wr_ulig_else_4.;
wr_ulig_else_4.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fcd0;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R0 = PASS R0;
      IF EQ JUMP 0x8229c5;                   // -> wr_ulig_else_7.
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      DM(0, I2) = R0;
.GLOBAL wr_ulig_else_7.;
wr_ulig_else_7.:
      R0 = DM(101, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x8229d3;                   // -> wr_ulig_else_8.
      R0 = R0 - R0;                     // 0
      DM(815, I2) = R0;
      JUMP 0x822a65;                         // -> wr_ulig_fi_9.
.GLOBAL wr_ulig_else_8.;
wr_ulig_else_8.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x822a65;                   // -> wr_ulig_else_10.
      R0 = DM(815, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x822a52;                   // -> wr_ulig_else_11.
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
.GLOBAL wr_ulig_loop_12.;
wr_ulig_loop_12.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP 0x8229f5;                   // -> wr_ulig_loop_12.
      R0 = DM(815, I2);
      R6 = LSHIFT R0 BY -30;
      R12 = 0x3fffffff;
      R0 = R0 AND R12;
      R12 = 0x37800000;                 // 1.52587890625e-05
      COMP(F7, F12);
      IF GE JUMP 0x822a41;                   // -> wr_ulig_else_13.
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
      IF GT JUMP 0x822a3a;                   // -> wr_ulig_else_14.
      R11 = 0x1;
      R0 = R11 + R0;
      R6 = PASS R6;
      IF EQ JUMP 0x822a37;                   // -> wr_ulig_else_15.
      R0 = 0x1;
.GLOBAL wr_ulig_else_15.;
wr_ulig_else_15.:
      JUMP 0x822a3e;                         // -> wr_ulig_fi_16.
.GLOBAL wr_ulig_else_14.;
wr_ulig_else_14.:
      R11 = 0x20;
      R0 = R11 + R0;
.GLOBAL wr_ulig_fi_16.;
wr_ulig_fi_16.:
      JUMP 0x822a43;                         // -> wr_ulig_fi_17.
.GLOBAL wr_ulig_else_13.;
wr_ulig_else_13.:
      R0 = 0x1;
.GLOBAL wr_ulig_fi_17.;
wr_ulig_fi_17.:
      DM(815, I2) = R0;
      R12 = 0x800;
      COMP(R0, R12);
      IF LE JUMP 0x822a4f;                   // -> wr_ulig_else_18.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_ulig_else_18.;
wr_ulig_else_18.:
      JUMP 0x822a65;                         // -> wr_ulig_fi_19.
.GLOBAL wr_ulig_else_11.;
wr_ulig_else_11.:
      R10 = DM(0x26fc04);
      R0 = 0x1;
      R0 = LSHIFT R0 BY R10;
      R11 = DM(0x25c4b0);
      R0 = R0 AND R11;
      IF EQ JUMP 0x822a65;                   // -> wr_ulig_else_20.
      R0 = 0x1;
      DM(815, I2) = R0;
.GLOBAL wr_ulig_else_20.;
wr_ulig_else_20.:
.GLOBAL wr_ulig_fi_19.;
wr_ulig_fi_19.:
.GLOBAL wr_ulig_else_10.;
wr_ulig_else_10.:
.GLOBAL wr_ulig_fi_9.;
wr_ulig_fi_9.:
      R0 = DM(125, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x41100000;                  // 9.0
      F0 = F0 * F1;
      I12 = 0x822a75;                        // return address - 1: wr_ulig_ret_21. - 1
      JUMP 0x8247f4;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_21.;
wr_ulig_ret_21.:
      R1 = 0x3d4ccccd;                  // 0.05000000074505806
      F0 = F1 * F0;
      DM(14, I5) = R0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      R1 = 0x42000000;                  // 32.0
      F0 = F0 * F1;
      R1 = DM(11, I2);
      F0 = F1 + F0;
      DM(11, I2) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x822ab5;                   // -> wr_ulig_else_22.
      R0 = DM(11, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(11, I2) = R0;
      COMP(F0, F1);
      IF LT JUMP 0x822ab2;                   // -> wr_ulig_else_23.
      R0 = DM(11, I2);
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x822aaf;                   // -> wr_ulig_else_24.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_ulig_else_24.;
wr_ulig_else_24.:
      F0 = F0 - F14;
      DM(11, I2) = R0;
.GLOBAL wr_ulig_else_23.;
wr_ulig_else_23.:
      JUMP 0x822add;                         // -> wr_ulig_fi_25.
.GLOBAL wr_ulig_else_22.;
wr_ulig_else_22.:
      R0 = DM(11, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x822add;                   // -> wr_ulig_else_26.
      R0 = DM(11, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(11, I2) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x822add;                   // -> wr_ulig_else_27.
      R0 = DM(11, I2);
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x822ada;                   // -> wr_ulig_else_28.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_ulig_else_28.;
wr_ulig_else_28.:
      F0 = F0 - F14;
      DM(11, I2) = R0;
.GLOBAL wr_ulig_else_27.;
wr_ulig_else_27.:
.GLOBAL wr_ulig_else_26.;
wr_ulig_else_26.:
.GLOBAL wr_ulig_fi_25.;
wr_ulig_fi_25.:
      R0 = DM(126, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x41100000;                  // 9.0
      F0 = F0 * F1;
      I12 = 0x822aed;                        // return address - 1: wr_ulig_ret_29. - 1
      JUMP 0x8247f4;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_29.;
wr_ulig_ret_29.:
      R1 = 0x3d4ccccd;                  // 0.05000000074505806
      F0 = F1 * F0;
      DM(14, I5) = R0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      R1 = 0x42000000;                  // 32.0
      F0 = F0 * F1;
      R1 = DM(12, I2);
      F0 = F1 + F0;
      DM(12, I2) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x822b2d;                   // -> wr_ulig_else_30.
      R0 = DM(12, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(12, I2) = R0;
      COMP(F0, F1);
      IF LT JUMP 0x822b2a;                   // -> wr_ulig_else_31.
      R0 = DM(12, I2);
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x822b27;                   // -> wr_ulig_else_32.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_ulig_else_32.;
wr_ulig_else_32.:
      F0 = F0 - F14;
      DM(12, I2) = R0;
.GLOBAL wr_ulig_else_31.;
wr_ulig_else_31.:
      JUMP 0x822b55;                         // -> wr_ulig_fi_33.
.GLOBAL wr_ulig_else_30.;
wr_ulig_else_30.:
      R0 = DM(12, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x822b55;                   // -> wr_ulig_else_34.
      R0 = DM(12, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(12, I2) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x822b55;                   // -> wr_ulig_else_35.
      R0 = DM(12, I2);
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x822b52;                   // -> wr_ulig_else_36.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_ulig_else_36.;
wr_ulig_else_36.:
      F0 = F0 - F14;
      DM(12, I2) = R0;
.GLOBAL wr_ulig_else_35.;
wr_ulig_else_35.:
.GLOBAL wr_ulig_else_34.;
wr_ulig_else_34.:
.GLOBAL wr_ulig_fi_33.;
wr_ulig_fi_33.:
      R0 = DM(101, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x822bc6;                   // -> wr_ulig_else_37.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fc90;
      R12 = R11 + R12;
      I1 = R12;
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      R9 = DM(0x26fc04);
      R10 = R9 + R9;
      R12 = 0x25c4c0;
      R0 = R12 + R10;
      I12 = 0x822b7b;                        // return address - 1: wr_ulig_ret_38. - 1
      JUMP 0x8247dc;                         // -> wr_ulig_sub_half.
.GLOBAL wr_ulig_ret_38.;
wr_ulig_ret_38.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      R5 = 0x3c010204;                  // 0.007874015718698502
      F4 = F4 * F5;
      DM(104, I5) = R4;
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF NE JUMP 0x822bac;                   // -> wr_ulig_else_39.
      R12 = DM(-0x6efffd44);
      R13 = 0x3c;
      R12 = R12 + R13;
      I4 = R12;
      R5 = 0x0;
      R7 = 0x54;
.GLOBAL wr_ulig_CLEAR_40.;
wr_ulig_CLEAR_40.:
      DM(I4, M6) = R5;
      DM(I4, M6) = R5;
      DM(I4, M6) = R5;
      DM(I4, M6) = R5;
      DM(I4, M6) = R5;
      DM(I4, M6) = R5;
      DM(I4, M6) = R5;
      DM(I4, M6) = R5;
      R7 = R7 - 1;
      IF NE JUMP 0x822ba0;                   // -> wr_ulig_CLEAR_40.
.GLOBAL wr_ulig_else_39.;
wr_ulig_else_39.:
      R0 = 0x1;
      DM(0, I2) = R0;
      DM(7, I2) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(14, I2) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(6, I2) = R0;
      R0 = DM(45, I5);
      DM(8, I2) = R0;
      R0 = DM(104, I5);
      DM(9, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(10, I2) = R0;
.GLOBAL wr_ulig_else_37.;
wr_ulig_else_37.:
      R0 = DM(50, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x822bcf;                   // -> wr_ulig_else_41.
      R0 = R0 - R0;                     // 0.0
      DM(6, I2) = R0;
.GLOBAL wr_ulig_else_41.;
wr_ulig_else_41.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF NE JUMP 0x822bf4;                   // -> wr_ulig_else_42.
      R0 = R0 - R0;                     // 0
      DM(7, I2) = R0;
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_ulig_loop_43.;
wr_ulig_loop_43.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x822bec;                   // -> wr_ulig_loop_43.
      JUMP 0x822bfa;                         // -> wr_ulig_fi_44.
.GLOBAL wr_ulig_else_42.;
wr_ulig_else_42.:
      I12 = 0x822bf9;                        // return address - 1: wr_ulig_rret_45. - 1
      JUMP 0x822c50;                         // -> wr_ulig_rt_l_render.
.GLOBAL wr_ulig_rret_45.;
wr_ulig_rret_45.:
.GLOBAL wr_ulig_fi_44.;
wr_ulig_fi_44.:
      R9 = DM(0x26fc04);
      R12 = 0xcc0;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's LIGATURE voice (area 0)
      DM(111, I5) = R12;
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x822c49;                   // -> wr_ulig_else_46.
      R0 = DM(815, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x822c49;                   // -> wr_ulig_else_47.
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
.GLOBAL wr_ulig_loop_48.;
wr_ulig_loop_48.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP 0x822c2d;                   // -> wr_ulig_loop_48.
      R12 = 0x3b800000;                 // 0.00390625
      COMP(F7, F12);
      IF LT JUMP 0x822c49;                   // -> wr_ulig_else_49.
      R0 = DM(815, I2);
      R12 = 0x40000000;
      R0 = R0 OR R12;
      DM(815, I2) = R0;
.GLOBAL wr_ulig_else_49.;
wr_ulig_else_49.:
.GLOBAL wr_ulig_else_47.;
wr_ulig_else_47.:
.GLOBAL wr_ulig_else_46.;
wr_ulig_else_46.:
      R12 = DM(0x26fc08);
      I12 = R12;
      JUMP (M14, I12);                  // back to the RIFT walk
.GLOBAL wr_ulig_rt_l_render.;
wr_ulig_rt_l_render.:
      DM(-64, I5) = I12;                // the return address, in its own word
      R0 = DM(122, I5);
      R0 = TRUNC F0;
      R12 = R12 - R12;                  // 0
      R0 = MAX(R0, R12);
      R12 = 0x7f;
      R0 = MIN(R0, R12);
      DM(28, I5) = R0;
      R0 = DM(28, I5);
      R12 = 0xd;
      R0 = R0 * R12 (SSI);
      R0 = LSHIFT R0 BY -7;
      R12 = 0xc;
      R0 = MIN(R0, R12);
      R9 = PASS R0;
      R12 = 0x100;
      R9 = R9 + R12;
      DM(54, I5) = R9;
      R12 = 0x62;
      R0 = R0 * R12 (SSI);
      R0 = LSHIFT R0 BY 2;
      R8 = PASS R0;
      R12 = -0x6dfffdc0;
      R0 = R8 + R12;
      DM(57, I5) = R0;
      R0 = DM(54, I5);
      R1 = DM(13, I2);
      COMP(R0, R1);
      IF EQ JUMP 0x822cac;                   // -> wr_ulig_else_50.
      R0 = DM(13, I2);
      R0 = PASS R0;
      IF LT JUMP 0x822ca8;                   // -> wr_ulig_else_51.
      R12 = DM(-0x6efffd44);
      R13 = 0x3c;
      R12 = R12 + R13;
      I4 = R12;
      R5 = 0x0;
      R7 = 0x54;
.GLOBAL wr_ulig_CLEAR_52.;
wr_ulig_CLEAR_52.:
      DM(I4, M6) = R5;
      DM(I4, M6) = R5;
      DM(I4, M6) = R5;
      DM(I4, M6) = R5;
      DM(I4, M6) = R5;
      DM(I4, M6) = R5;
      DM(I4, M6) = R5;
      DM(I4, M6) = R5;
      R7 = R7 - 1;
      IF NE JUMP 0x822c9c;                   // -> wr_ulig_CLEAR_52.
.GLOBAL wr_ulig_else_51.;
wr_ulig_else_51.:
      R0 = DM(54, I5);
      DM(13, I2) = R0;
.GLOBAL wr_ulig_else_50.;
wr_ulig_else_50.:
      R0 = DM(57, I5);
      DM(-1, I5) = R0;
      R0 = DM(123, I5);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3ec30c31;                  // 0.380952388048172
      F0 = F0 * F1;
      DM(103, I5) = R0;
      R0 = DM(124, I5);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3f4b2cb3;                  // 0.7936508059501648
      F0 = F0 * F1;
      DM(3, I5) = R0;
      R0 = DM(8, I2);
      R1 = DM(103, I5);
      F0 = F0 + F1;
      R1 = DM(3, I5);
      R2 = 0x3c23d70a;                  // 0.009999999776482582
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(99, I5) = R0;
      R1 = 0x428a0000;                  // 69.0
      F0 = F0 - F1;
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      I12 = 0x822ce8;                        // return address - 1: wr_ulig_ret_53. - 1
      JUMP 0x8247f4;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_53.;
wr_ulig_ret_53.:
      R1 = 0x43dc0000;                  // 440.0
      F0 = F1 * F0;
      R1 = 0x463b8000;                  // 12000.0
      F0 = MIN(F0, F1);
      DM(13, I5) = R0;
      R0 = DM(8, I2);
      R1 = DM(103, I5);
      F0 = F0 + F1;
      R1 = 0x42700000;                  // 60.0
      F0 = F0 - F1;
      R1 = 0x3caaaaab;                  // 0.02083333395421505
      F0 = F0 * F1;
      DM(87, I5) = R0;
      R0 = DM(11, I2);
      I12 = 0x822d0d;                        // return address - 1: wr_ulig_ret_54. - 1
      JUMP 0x824844;                         // -> wr_ulig_sub_o_sint.
.GLOBAL wr_ulig_ret_54.;
wr_ulig_ret_54.:
      DM(83, I5) = R0;
      R0 = DM(12, I2);
      I12 = 0x822d18;                        // return address - 1: wr_ulig_ret_55. - 1
      JUMP 0x824844;                         // -> wr_ulig_sub_o_sint.
.GLOBAL wr_ulig_ret_55.;
wr_ulig_ret_55.:
      DM(84, I5) = R0;
      R10 = R10 - R10;                  // 0
      R12 = 0x25c564;
      R0 = R12 + R10;
      I12 = 0x822d27;                        // return address - 1: wr_ulig_ret_56. - 1
      JUMP 0x8247dc;                         // -> wr_ulig_sub_half.
.GLOBAL wr_ulig_ret_56.;
wr_ulig_ret_56.:
      R4 = PASS R0;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(-21, I5) = R4;
      R0 = DM(-21, I5);
      R1 = 0x3c088889;                  // 0.008333333767950535
      F0 = F0 * F1;
      DM(-22, I5) = R0;
      R1 = 0x41a00000;                  // 20.0
      COMP(F0, F1);
      IF GT JUMP 0x822d42;                   // -> wr_ulig_else_57.
      R0 = 0x41a00000;                  // 20.0
      DM(-22, I5) = R0;
.GLOBAL wr_ulig_else_57.;
wr_ulig_else_57.:
      R0 = 0x37aec33e;                  // 2.0833333110203966e-05
      R1 = DM(-22, I5);
      F0 = F0 * F1;
      R1 = 0x3d888889;                  // 0.06666667014360428
      F0 = F0 * F1;
      R1 = 0x42000000;                  // 32.0
      F0 = F0 * F1;
      R1 = DM(14, I2);
      F0 = F1 + F0;
      DM(14, I2) = R0;
      R1 = 0x47800000;                  // 65536.0
      COMP(F0, F1);
      IF LT JUMP 0x822d65;                   // -> wr_ulig_else_58.
      R0 = DM(14, I2);
      R1 = 0x47800000;                  // 65536.0
      F0 = F0 - F1;
      DM(14, I2) = R0;
.GLOBAL wr_ulig_else_58.;
wr_ulig_else_58.:
      I0 = -0x6efffe7c;
      I1 = -0x6efffe7c;
      R0 = 0x0;
      DM(I1, M6) = R0;
      R0 = 0x3f800000;
      DM(I1, M6) = R0;
      R0 = 0x3f000000;
      DM(I1, M6) = R0;
      R0 = 0x40000000;
      DM(I1, M6) = R0;
      R0 = 0x3e800000;
      DM(I1, M6) = R0;
      R0 = -0x41800000;
      DM(I1, M6) = R0;
      R0 = -0x41000000;
      DM(I1, M6) = R0;
      R0 = -0x3d040000;
      DM(I1, M6) = R0;
      R0 = 0x42fe0000;
      DM(I1, M6) = R0;
      R0 = 0x40c90fdb;
      DM(I1, M6) = R0;
      R0 = 0x40a00000;
      DM(I1, M6) = R0;
      R0 = 0x41000000;
      DM(I1, M6) = R0;
      R0 = 0x40800000;
      DM(I1, M6) = R0;
      R0 = 0x3f800000;
      DM(I1, M6) = R0;
      R0 = 0x3f317214;
      DM(I1, M6) = R0;
      R0 = 0x3e75fefc;
      DM(I1, M6) = R0;
      R0 = 0x3d633f72;
      DM(I1, M6) = R0;
      R0 = 0x3c1eac13;
      DM(I1, M6) = R0;
      R0 = 0x3aa25ea2;
      DM(I1, M6) = R0;
      R0 = 0x396566fb;
      DM(I1, M6) = R0;
      R0 = -0x41d55555;
      DM(I1, M6) = R0;
      R0 = 0x3c088889;
      DM(I1, M6) = R0;
      R0 = -0x46aff2ff;
      DM(I1, M6) = R0;
      R0 = 0x3638ef1d;
      DM(I1, M6) = R0;
      R0 = -0x4d28cdd5;
      DM(I1, M6) = R0;
      R1 = -0x6efffb98;
      I1 = R1;
      R0 = 0x0;
      R7 = 0x8;
.GLOBAL wr_ulig_TRIGR_59.;
wr_ulig_TRIGR_59.:
      DM(I1, M6) = R0;
      DM(I1, M6) = R0;
      DM(I1, M6) = R0;
      DM(I1, M6) = R0;
      R7 = R7 - 1;
      IF NE JUMP 0x822dd7;                   // -> wr_ulig_TRIGR_59.
      R0 = DM(7, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x822def;                   // -> wr_ulig_NOTRIG_60.
      R1 = -0x6efffb98;
      I1 = R1;
      R0 = 0x3f800000;
      DM(0, I1) = R0;
.GLOBAL wr_ulig_NOTRIG_60.;
wr_ulig_NOTRIG_60.:
      R9 = DM(-1, I5);
      I4 = R9;
      R7 = 0xc;
      R1 = 0x11;
      M4 = 0x7;
      R0 = DM(I4, M6);
.GLOBAL wr_ulig_HAS_61.;
wr_ulig_HAS_61.:
      R0 = DM(I4, M6);
      COMP(R0, R1), R2 = DM(0, I0);
      IF EQ JUMP 0x822e47;                   // -> wr_ulig_NOISE_62.
      R0 = DM(I4, M4);
      COMP(R0, R1);
      IF EQ JUMP 0x822e47;                   // -> wr_ulig_NOISE_62.
      R7 = R7 - 1;
      IF NE JUMP 0x822dfa;                   // -> wr_ulig_HAS_61.
      R0 = DM(4, I2);
      R7 = 0x8;
.GLOBAL wr_ulig_STEPS_63.;
wr_ulig_STEPS_63.:
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      R7 = R7 - 1;
      IF NE JUMP 0x822e0e;                   // -> wr_ulig_STEPS_63.
      DM(4, I2) = R0;
      JUMP 0x822e70;                         // -> wr_ulig_ROWS_64.
.GLOBAL wr_ulig_NOISE_62.;
wr_ulig_NOISE_62.:
      R0 = DM(4, I2);
      R1 = -0x6efffb18;
      I1 = R1;
      R7 = 0x20;
      R12 = -0x18;
      R13 = 0x3f800000;
.GLOBAL wr_ulig_NOISEL_65.;
wr_ulig_NOISEL_65.:
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      R2 = LSHIFT R0 BY -8;
      F2 = FLOAT R2 BY R12;
      F2 = F2 + F2;
      F2 = F2 - F13;
      R7 = R7 - 1, DM(I1, M6) = F2;
      IF NE JUMP 0x822e55;                   // -> wr_ulig_NOISEL_65.
      DM(4, I2) = R0;
.GLOBAL wr_ulig_ROWS_64.;
wr_ulig_ROWS_64.:
      R12 = DM(111, I5);
      R13 = 0x3c;
      R9 = R12 + R13;
      DM(-19, I5) = R9;
      R13 = 0x4bc;
      R9 = R12 + R13;
      DM(119, I5) = R9;
      DM(88, I5) = R9;
      R9 = -0x6efffcf8;
      DM(31, I5) = R9;
      R9 = 0xc;
      DM(-11, I5) = R9;
      R12 = DM(-1, I5);
      I4 = R12;
      R0 = DM(97, I4);
      DM(32, I5) = R0;
.GLOBAL wr_ulig_BLOCK_66.;
wr_ulig_BLOCK_66.:
      R12 = DM(-1, I5);
      I4 = R12;
      R0 = DM(I4, M6);
      R0 = PASS R0;
      DM(106, I5) = R0;
      IF EQ JUMP 0x824672;                   // -> wr_ulig_NEXT_67.
      R9 = DM(-19, I5);
      DM(78, I5) = R9;
      R0 = DM(I4, M6);
      DM(77, I5) = R0;
      R0 = DM(I4, M6);
      DM(79, I5) = R0;
      R0 = DM(I4, M6);
      DM(18, I5) = R0;
      R0 = DM(I4, M6);
      DM(19, I5) = R0;
      R9 = DM(31, I5);
      I1 = R9;
      R12 = 0x42800000;
      R13 = 0x3c010204;
      R10 = 0x3f800000;
      R11 = 0x0;
      F0 = DM(I1, M6);
      F8 = DM(I4, M6);
      F0 = F0 - F12;
      F8 = F8 + F0;
      F8 = F8 * F13;
      F8 = MAX(F8, F11);
      F8 = MIN(F8, F10);
      DM(116, I5) = F8;
      F0 = DM(I1, M6);
      F8 = DM(I4, M6);
      F0 = F0 - F12;
      F8 = F8 + F0;
      F8 = F8 * F13;
      F8 = MAX(F8, F11);
      F8 = MIN(F8, F10);
      DM(117, I5) = F8;
      R0 = DM(77, I5);
      R1 = 0x0;
      R2 = 0x1;
      R0 = PASS R0;
      IF NE R1 = PASS R2;
      DM(-31, I5) = R1;
      R3 = 0x0;
      IF EQ JUMP 0x822f3c;                   // -> wr_ulig_CONSTA_68.
      R1 = 0xc;
      COMP(R0, R1);
      IF GT JUMP 0x822eff;                   // -> wr_ulig_OTHERA_69.
      R8 = R0 - 1;
      R8 = LSHIFT R8 BY 7;
      R1 = DM(88, I5);
      R9 = R8 + R1;
      JUMP 0x822f4b;                         // -> wr_ulig_HAVEA_70.
.GLOBAL wr_ulig_OTHERA_69.;
wr_ulig_OTHERA_69.:
      R9 = -0x6efffb18;
      R1 = 0x11;
      COMP(R0, R1);
      IF EQ JUMP 0x822f4b;                   // -> wr_ulig_HAVEA_70.
      R9 = -0x6efffb98;
      R1 = 0xf;
      COMP(R0, R1);
      IF EQ JUMP 0x822f4b;                   // -> wr_ulig_HAVEA_70.
      R2 = DM(87, I5);
      R1 = 0xd;
      COMP(R0, R1);
      IF EQ R3 = PASS R2;
      R2 = DM(6, I2);
      R1 = 0xe;
      COMP(R0, R1);
      IF EQ R3 = PASS R2;
      R2 = DM(9, I2);
      R1 = 0x10;
      COMP(R0, R1);
      IF EQ R3 = PASS R2;
      R2 = DM(83, I5);
      R1 = 0x12;
      COMP(R0, R1);
      IF EQ R3 = PASS R2;
      R2 = DM(84, I5);
      R1 = 0x13;
      COMP(R0, R1);
      IF EQ R3 = PASS R2;
.GLOBAL wr_ulig_CONSTA_68.;
wr_ulig_CONSTA_68.:
      R9 = -0x6efffc98;
      I1 = R9;
      R7 = 0x8;
.GLOBAL wr_ulig_FILLA_71.;
wr_ulig_FILLA_71.:
      DM(I1, M6) = R3;
      DM(I1, M6) = R3;
      DM(I1, M6) = R3;
      DM(I1, M6) = R3;
      R7 = R7 - 1;
      IF NE JUMP 0x822f43;                   // -> wr_ulig_FILLA_71.
.GLOBAL wr_ulig_HAVEA_70.;
wr_ulig_HAVEA_70.:
      DM(85, I5) = R9;
      R0 = DM(79, I5);
      R1 = 0x0;
      R2 = 0x1;
      R0 = PASS R0;
      IF NE R1 = PASS R2;
      DM(-25, I5) = R1;
      R3 = 0x0;
      IF EQ JUMP 0x822faf;                   // -> wr_ulig_CONSTB_72.
      R1 = 0xc;
      COMP(R0, R1);
      IF GT JUMP 0x822f72;                   // -> wr_ulig_OTHERB_73.
      R8 = R0 - 1;
      R8 = LSHIFT R8 BY 7;
      R1 = DM(88, I5);
      R9 = R8 + R1;
      JUMP 0x822fbe;                         // -> wr_ulig_HAVEB_74.
.GLOBAL wr_ulig_OTHERB_73.;
wr_ulig_OTHERB_73.:
      R9 = -0x6efffb18;
      R1 = 0x11;
      COMP(R0, R1);
      IF EQ JUMP 0x822fbe;                   // -> wr_ulig_HAVEB_74.
      R9 = -0x6efffb98;
      R1 = 0xf;
      COMP(R0, R1);
      IF EQ JUMP 0x822fbe;                   // -> wr_ulig_HAVEB_74.
      R2 = DM(87, I5);
      R1 = 0xd;
      COMP(R0, R1);
      IF EQ R3 = PASS R2;
      R2 = DM(6, I2);
      R1 = 0xe;
      COMP(R0, R1);
      IF EQ R3 = PASS R2;
      R2 = DM(9, I2);
      R1 = 0x10;
      COMP(R0, R1);
      IF EQ R3 = PASS R2;
      R2 = DM(83, I5);
      R1 = 0x12;
      COMP(R0, R1);
      IF EQ R3 = PASS R2;
      R2 = DM(84, I5);
      R1 = 0x13;
      COMP(R0, R1);
      IF EQ R3 = PASS R2;
.GLOBAL wr_ulig_CONSTB_72.;
wr_ulig_CONSTB_72.:
      R9 = -0x6efffc18;
      I1 = R9;
      R7 = 0x8;
.GLOBAL wr_ulig_FILLB_75.;
wr_ulig_FILLB_75.:
      DM(I1, M6) = R3;
      DM(I1, M6) = R3;
      DM(I1, M6) = R3;
      DM(I1, M6) = R3;
      R7 = R7 - 1;
      IF NE JUMP 0x822fb6;                   // -> wr_ulig_FILLB_75.
.GLOBAL wr_ulig_HAVEB_74.;
wr_ulig_HAVEB_74.:
      DM(121, I5) = R9;
      R0 = DM(32, I5);
      R1 = 0x1;
      R0 = R0 AND R1;
      IF EQ JUMP 0x822fed;                   // -> wr_ulig_STAYS_76.
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x822fe7;                   // -> wr_ulig_GONE_77.
      I1 = DM(121, I5);
      F0 = DM(0, I1);
      F4 = DM(19, I5);
      F0 = F0 * F4;
      F8 = DM(117, I5);
      F8 = F8 + F0;
      R11 = 0x0;
      R10 = 0x3f800000;
      F8 = MAX(F8, F11);
      F8 = MIN(F8, F10);
      DM(117, I5) = F8;
.GLOBAL wr_ulig_GONE_77.;
wr_ulig_GONE_77.:
      R0 = 0x0;
      DM(-25, I5) = R0;
      DM(19, I5) = R0;
.GLOBAL wr_ulig_STAYS_76.;
wr_ulig_STAYS_76.:
      R0 = DM(106, I5);
      R1 = 0xe;
      COMP(R0, R1);
      IF GE JUMP 0x823071;                   // -> wr_ulig_TYH_78.
      R1 = 0x6;
      COMP(R0, R1);
      IF GE JUMP 0x82302f;                   // -> wr_ulig_TYLH_79.
      R1 = 0x3;
      COMP(R0, R1);
      IF GE JUMP 0x823011;                   // -> wr_ulig_TYLLH_80.
      R1 = 0x1;
      COMP(R0, R1);
      IF EQ JUMP 0x8230ef;                   // -> wr_ulig_PHASE_81.
      R1 = 0x2;
      COMP(R0, R1);
      IF EQ JUMP 0x823216;                   // -> wr_ulig_WAVE_82.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_TYLLH_80.;
wr_ulig_TYLLH_80.:
      R1 = 0x4;
      COMP(R0, R1);
      IF GE JUMP 0x823020;                   // -> wr_ulig_TYLLHH_83.
      R1 = 0x3;
      COMP(R0, R1);
      IF EQ JUMP 0x8234b9;                   // -> wr_ulig_SLOPE_84.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_TYLLHH_83.;
wr_ulig_TYLLHH_83.:
      R1 = 0x4;
      COMP(R0, R1);
      IF EQ JUMP 0x8237b1;                   // -> wr_ulig_CYCLE_85.
      R1 = 0x5;
      COMP(R0, R1);
      IF EQ JUMP 0x82369c;                   // -> wr_ulig_SLEW_86.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_TYLH_79.;
wr_ulig_TYLH_79.:
      R1 = 0x9;
      COMP(R0, R1);
      IF GE JUMP 0x823053;                   // -> wr_ulig_TYLHH_87.
      R1 = 0x7;
      COMP(R0, R1);
      IF GE JUMP 0x823044;                   // -> wr_ulig_TYLHLH_88.
      R1 = 0x6;
      COMP(R0, R1);
      IF EQ JUMP 0x823905;                   // -> wr_ulig_FILT_89.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_TYLHLH_88.;
wr_ulig_TYLHLH_88.:
      R1 = 0x7;
      COMP(R0, R1);
      IF EQ JUMP 0x823905;                   // -> wr_ulig_FILT_89.
      R1 = 0x8;
      COMP(R0, R1);
      IF EQ JUMP 0x823905;                   // -> wr_ulig_FILT_89.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_TYLHH_87.;
wr_ulig_TYLHH_87.:
      R1 = 0xa;
      COMP(R0, R1);
      IF GE JUMP 0x823062;                   // -> wr_ulig_TYLHHH_90.
      R1 = 0x9;
      COMP(R0, R1);
      IF EQ JUMP 0x823c68;                   // -> wr_ulig_ARITH_91.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_TYLHHH_90.;
wr_ulig_TYLHHH_90.:
      R1 = 0xa;
      COMP(R0, R1);
      IF EQ JUMP 0x823c68;                   // -> wr_ulig_ARITH_91.
      R1 = 0xb;
      COMP(R0, R1);
      IF EQ JUMP 0x823c68;                   // -> wr_ulig_ARITH_91.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_TYH_78.;
wr_ulig_TYH_78.:
      R1 = 0x1a;
      COMP(R0, R1);
      IF GE JUMP 0x8230aa;                   // -> wr_ulig_TYHH_92.
      R1 = 0x12;
      COMP(R0, R1);
      IF GE JUMP 0x82308c;                   // -> wr_ulig_TYHLH_93.
      R1 = 0xe;
      COMP(R0, R1);
      IF EQ JUMP 0x823d00;                   // -> wr_ulig_FOLD_94.
      R1 = 0xf;
      COMP(R0, R1);
      IF EQ JUMP 0x823d8e;                   // -> wr_ulig_LOGIC_95.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_TYHLH_93.;
wr_ulig_TYHLH_93.:
      R1 = 0x13;
      COMP(R0, R1);
      IF GE JUMP 0x82309b;                   // -> wr_ulig_TYHLHH_96.
      R1 = 0x12;
      COMP(R0, R1);
      IF EQ JUMP 0x823d8e;                   // -> wr_ulig_LOGIC_95.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_TYHLHH_96.;
wr_ulig_TYHLHH_96.:
      R1 = 0x13;
      COMP(R0, R1);
      IF EQ JUMP 0x823d8e;                   // -> wr_ulig_LOGIC_95.
      R1 = 0x16;
      COMP(R0, R1);
      IF EQ JUMP 0x823e47;                   // -> wr_ulig_HOLD_97.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_TYHH_92.;
wr_ulig_TYHH_92.:
      R1 = 0x32;
      COMP(R0, R1);
      IF GE JUMP 0x8230ce;                   // -> wr_ulig_TYHHH_98.
      R1 = 0x1b;
      COMP(R0, R1);
      IF GE JUMP 0x8230bf;                   // -> wr_ulig_TYHHLH_99.
      R1 = 0x1a;
      COMP(R0, R1);
      IF EQ JUMP 0x823f2d;                   // -> wr_ulig_MODES_100.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_TYHHLH_99.;
wr_ulig_TYHHLH_99.:
      R1 = 0x1b;
      COMP(R0, R1);
      IF EQ JUMP 0x823f2d;                   // -> wr_ulig_MODES_100.
      R1 = 0x20;
      COMP(R0, R1);
      IF EQ JUMP 0x8242b1;                   // -> wr_ulig_SATK_101.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_TYHHH_98.;
wr_ulig_TYHHH_98.:
      R1 = 0x45;
      COMP(R0, R1);
      IF GE JUMP 0x8230dd;                   // -> wr_ulig_TYHHHH_102.
      R1 = 0x32;
      COMP(R0, R1);
      IF EQ JUMP 0x82438f;                   // -> wr_ulig_RUNGLER_103.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_TYHHHH_102.;
wr_ulig_TYHHHH_102.:
      R1 = 0x45;
      COMP(R0, R1);
      IF EQ JUMP 0x824489;                   // -> wr_ulig_IMPULSE_104.
      R1 = 0x46;
      COMP(R0, R1);
      IF EQ JUMP 0x824629;                   // -> wr_ulig_CREASE_105.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_PHASE_81.;
wr_ulig_PHASE_81.:
      R0 = DM(116, I5);
      R1 = 0x42fe0000;                  // 127.0
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      R0 = TRUNC F0;
      R12 = R12 - R12;                  // 0
      R0 = MAX(R0, R12);
      R12 = 0xf;
      R0 = MIN(R0, R12);
      DM(-6, I5) = R0;
      R0 = DM(-6, I5);
      R0 = LSHIFT R0 BY 2;
      R8 = PASS R0;
      R12 = -0x6dfffe00;
      R0 = R8 + R12;
      I1 = R0;
      R0 = DM(0, I1);
      DM(99, I5) = R0;
      R0 = DM(117, I5);
      R1 = 0x3ffe0000;                  // 1.984375
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      I12 = 0x82312b;                        // return address - 1: wr_ulig_ret_106. - 1
      JUMP 0x8247f4;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_106.;
wr_ulig_ret_106.:
      R1 = DM(13, I5);
      R2 = DM(99, I5);
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-18, I5) = R0;
      I0 = -0x6efffe7c;
      I1 = DM(85, I5);
      I4 = DM(121, I5);
      I2 = DM(119, I5);
      I3 = DM(78, I5);
      F8 = DM(0, I3);
      F13 = DM(1, I0);
      F6 = DM(-18, I5);
      F4 = DM(18, I5);
      F5 = DM(11, I0);
      R7 = 0x20;
      R0 = DM(-25, I5);
      R0 = PASS R0;
      R0 = DM(-31, I5);
      IF NE JUMP 0x8231c5;                   // -> wr_ulig_PHASEB_107.
      R0 = PASS R0;
      IF NE JUMP 0x82318a;                   // -> wr_ulig_PHASEA_108.
.GLOBAL wr_ulig_PHASE0_109.;
wr_ulig_PHASE0_109.:
      F8 = F8 + F6;
      F9 = F8 - F13;
      IF GE JUMP 0x823175;                   // -> wr_ulig_OVP1_110.
.GLOBAL wr_ulig_INP1_111.;
wr_ulig_INP1_111.:
      F9 = F8 + F8;
      F9 = F9 - F13;
      R7 = R7 - 1, DM(I2, M6) = F9;
      IF NE JUMP 0x823161;                   // -> wr_ulig_PHASE0_109.
      DM(0, I3) = F8;
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_OVP1_110.;
wr_ulig_OVP1_110.:
      F8 = PASS F9;
      F9 = F8 - F13;
      IF LT JUMP 0x823167;                   // -> wr_ulig_INP1_111.
.GLOBAL wr_ulig_FLP1_112.;
wr_ulig_FLP1_112.:
      R10 = TRUNC F8;
      R9 = 0x0;
      F9 = FLOAT R10 BY R9;
      COMP(F8, F9);
      IF LT F9 = F9 - F13;
      F8 = F8 - F9;
      JUMP 0x823167;                         // -> wr_ulig_INP1_111.
.GLOBAL wr_ulig_PHASEA_108.;
wr_ulig_PHASEA_108.:
      F0 = DM(I1, M6);
.GLOBAL wr_ulig_PHASEL_113.;
wr_ulig_PHASEL_113.:
      F0 = F0 * F4;
      F0 = F0 * F5;
      F0 = F13 + F0;
      F12 = F6 * F0, F0 = DM(I1, M6);
      F8 = F8 + F12;
      IF LT JUMP 0x8231be;                   // -> wr_ulig_UNP2_114.
      F9 = F8 - F13;
      IF GE JUMP 0x8231a9;                   // -> wr_ulig_OVP2_115.
.GLOBAL wr_ulig_INP2_116.;
wr_ulig_INP2_116.:
      F9 = F8 + F8;
      F9 = F9 - F13;
      R7 = R7 - 1, DM(I2, M6) = F9;
      IF NE JUMP 0x82318b;                   // -> wr_ulig_PHASEL_113.
      DM(0, I3) = F8;
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_OVP2_115.;
wr_ulig_OVP2_115.:
      F8 = PASS F9;
      F9 = F8 - F13;
      IF LT JUMP 0x82319b;                   // -> wr_ulig_INP2_116.
.GLOBAL wr_ulig_FLP2_117.;
wr_ulig_FLP2_117.:
      R10 = TRUNC F8;
      R9 = 0x0;
      F9 = FLOAT R10 BY R9;
      COMP(F8, F9);
      IF LT F9 = F9 - F13;
      F8 = F8 - F9;
      JUMP 0x82319b;                         // -> wr_ulig_INP2_116.
.GLOBAL wr_ulig_UNP2_114.;
wr_ulig_UNP2_114.:
      F8 = F8 + F13;
      IF GE JUMP 0x82319b;                   // -> wr_ulig_INP2_116.
      JUMP 0x8231b0;                         // -> wr_ulig_FLP2_117.
.GLOBAL wr_ulig_PHASEB_107.;
wr_ulig_PHASEB_107.:
      F3 = DM(19, I5);
      F2 = DM(4, I3);
      F0 = DM(I1, M6);
.GLOBAL wr_ulig_PHASEM_118.;
wr_ulig_PHASEM_118.:
      F0 = F0 * F4;
      F0 = F0 * F5;
      F0 = F13 + F0;
      F12 = F6 * F0, F0 = DM(I1, M6);
      F8 = F8 + F12;
      IF LT JUMP 0x82320f;                   // -> wr_ulig_UNP3_119.
      F9 = F8 - F13;
      IF GE JUMP 0x8231fa;                   // -> wr_ulig_OVP3_120.
.GLOBAL wr_ulig_INP3_121.;
wr_ulig_INP3_121.:
      F1 = DM(I4, M6);
      F1 = F1 * F3;
      F1 = PASS F1;
      IF LE JUMP 0x8231e8;                   // -> wr_ulig_SYPH_122.
      F2 = PASS F2;
      IF GT JUMP 0x8231e8;                   // -> wr_ulig_SYPH_122.
      R8 = 0x0;
.GLOBAL wr_ulig_SYPH_122.;
wr_ulig_SYPH_122.:
      F2 = PASS F1;
      F9 = F8 + F8;
      F9 = F9 - F13;
      R7 = R7 - 1, DM(I2, M6) = F9;
      IF NE JUMP 0x8231ca;                   // -> wr_ulig_PHASEM_118.
      DM(4, I3) = F2;
      DM(0, I3) = F8;
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_OVP3_120.;
wr_ulig_OVP3_120.:
      F8 = PASS F9;
      F9 = F8 - F13;
      IF LT JUMP 0x8231da;                   // -> wr_ulig_INP3_121.
.GLOBAL wr_ulig_FLP3_123.;
wr_ulig_FLP3_123.:
      R10 = TRUNC F8;
      R9 = 0x0;
      F9 = FLOAT R10 BY R9;
      COMP(F8, F9);
      IF LT F9 = F9 - F13;
      F8 = F8 - F9;
      JUMP 0x8231da;                         // -> wr_ulig_INP3_121.
.GLOBAL wr_ulig_UNP3_119.;
wr_ulig_UNP3_119.:
      F8 = F8 + F13;
      IF GE JUMP 0x8231da;                   // -> wr_ulig_INP3_121.
      JUMP 0x823201;                         // -> wr_ulig_FLP3_123.
.GLOBAL wr_ulig_WAVE_82.;
wr_ulig_WAVE_82.:
      R0 = DM(117, I5);
      R1 = 0x3ffe0000;                  // 1.984375
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F1 + F0;
      DM(30, I5) = R0;
      R1 = 0x3cf5c28f;                  // 0.029999999329447746
      COMP(F0, F1);
      IF GE JUMP 0x823238;                   // -> wr_ulig_else_124.
      R0 = 0x3cf5c28f;                  // 0.029999999329447746
      DM(30, I5) = R0;
      JUMP 0x823246;                         // -> wr_ulig_fi_125.
.GLOBAL wr_ulig_else_124.;
wr_ulig_else_124.:
      R0 = DM(30, I5);
      R1 = 0x3f7851ec;                  // 0.9700000286102295
      COMP(F0, F1);
      IF LE JUMP 0x823246;                   // -> wr_ulig_else_126.
      R0 = 0x3f7851ec;                  // 0.9700000286102295
      DM(30, I5) = R0;
.GLOBAL wr_ulig_else_126.;
wr_ulig_else_126.:
.GLOBAL wr_ulig_fi_125.;
wr_ulig_fi_125.:
      R0 = DM(30, I5);
      I12 = 0x82324d;                        // return address - 1: wr_ulig_ret_127. - 1
      JUMP 0x824899;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_127.;
wr_ulig_ret_127.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F1 * F0;
      DM(66, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(30, I5);
      F0 = F0 - F1;
      I12 = 0x823261;                        // return address - 1: wr_ulig_ret_128. - 1
      JUMP 0x824899;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_128.;
wr_ulig_ret_128.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F1 * F0;
      DM(67, I5) = R0;
      R0 = DM(116, I5);
      R1 = 0x40400000;                  // 3.0
      F0 = F0 * F1;
      DM(76, I5) = R0;
      R0 = TRUNC F0;
      R12 = 0x2;
      R0 = MIN(R0, R12);
      DM(81, I5) = R0;
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = DM(76, I5);
      F0 = F1 - F0;
      DM(6, I5) = R0;
      R0 = DM(13, I5);
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(15, I5) = R0;
      I0 = -0x6efffe7c;
      I1 = DM(85, I5);
      I4 = DM(121, I5);
      I2 = DM(119, I5);
      I3 = DM(78, I5);
      F8 = DM(0, I3);
      F13 = DM(1, I0);
      F6 = DM(15, I5);
      F4 = DM(18, I5);
      F5 = DM(2, I0);
      F3 = DM(19, I5);
      F2 = DM(30, I5);
      R7 = 0x20;
      R0 = 0x0;
      R1 = 0x1;
      R12 = -0x1;
      R11 = DM(-31, I5);
      R11 = PASS R11;
      IF NE R11 = PASS R12;
      R10 = DM(-25, I5);
      R10 = PASS R10;
      IF NE R11 = PASS R1;
      R1 = DM(81, I5);
      R10 = 0x1;
      F12 = DM(6, I5);
      COMP(R1, R10);
      IF LT JUMP 0x8232d7;                   // -> wr_ulig_WS0_129.
      IF EQ JUMP 0x8232e0;                   // -> wr_ulig_WS1_130.
      R9 = 0x8233fa;                         // return address - 1: wr_ulig_WSAWB_131. - 1
      R10 = 0x823412;                        // return address - 1: wr_ulig_WSAW_132. - 1
      JUMP 0x8232e6;                         // -> wr_ulig_WSF_133.
.GLOBAL wr_ulig_WS0_129.;
wr_ulig_WS0_129.:
      R9 = 0x823313;                         // return address - 1: wr_ulig_WSINB_134. - 1
      R10 = 0x823372;                        // return address - 1: wr_ulig_WSIN_135. - 1
      JUMP 0x8232e6;                         // -> wr_ulig_WSF_133.
.GLOBAL wr_ulig_WS1_130.;
wr_ulig_WS1_130.:
      R9 = 0x8233b8;                         // return address - 1: wr_ulig_WTRIB_136. - 1
      R10 = 0x8233dd;                        // return address - 1: wr_ulig_WTRI_137. - 1
.GLOBAL wr_ulig_WSF_133.;
wr_ulig_WSF_133.:
      F12 = PASS F12;
      IF LE R9 = PASS R10;
      DM(100, I5) = R9;
      I12 = DM(100, I5);
.GLOBAL wr_ulig_WAVEL_138.;
wr_ulig_WAVEL_138.:
      R11 = PASS R11;
      F0 = DM(I1, M6);
      IF LT JUMP 0x823424;                   // -> wr_ulig_WAVEA_139.
      IF GT JUMP 0x823433;                   // -> wr_ulig_WAVEB_140.
      F8 = F8 + F6;
      F10 = F8 - F13;
      IF GE JUMP 0x82346c;                   // -> wr_ulig_OVW1_141.
.GLOBAL wr_ulig_INW1_142.;
wr_ulig_INW1_142.:
      F9 = PASS F8;
.GLOBAL wr_ulig_WAVEP_143.;
wr_ulig_WAVEP_143.:
      COMP(F9, F2);
      IF GE JUMP 0x82330b;                   // -> wr_ulig_WAVEH_144.
      F10 = DM(66, I5);
      F9 = F9 * F10;
      JUMP (M14, I12);
.GLOBAL wr_ulig_WAVEH_144.;
wr_ulig_WAVEH_144.:
      F9 = F9 - F2;
      F10 = DM(67, I5);
      F9 = F9 * F10;
      F9 = F5 + F9;
      JUMP (M14, I12);
.GLOBAL wr_ulig_WSINB_134.;
wr_ulig_WSINB_134.:
      F15 = PASS F9;
      DM(99, I5) = F13;
      F12 = DM(2, I0);
      F14 = F15 + F12, F12 = DM(1, I0);
      COMP(F14, F12);
      IF GE F15 = F15 - F12;
      F12 = DM(4, I0);
      COMP(F15, F12), F12 = DM(2, I0);
      IF GT F15 = F12 - F15;
      F12 = DM(5, I0);
      COMP(F15, F12), F12 = DM(6, I0);
      IF LT F15 = F12 - F15;
      F12 = DM(9, I0);
      F15 = F15 * F12, F13 = DM(24, I0);
      F14 = F15 * F15, F12 = DM(23, I0);
      F13 = F13 * F14;
      F13 = F13 + F12, F12 = DM(22, I0);
      F13 = F13 * F14;
      F13 = F13 + F12, F12 = DM(21, I0);
      F13 = F13 * F14;
      F13 = F13 + F12, F12 = DM(20, I0);
      F13 = F13 * F14;
      F13 = F13 + F12;
      F14 = F15 * F14;
      F14 = F14 * F13;
      F15 = F15 + F14;
      F0 = PASS F15;
      F13 = DM(99, I5);
      F10 = DM(12, I0);
      F1 = F9 * F10, F12 = DM(4, I0);
      COMP(F9, F12), F14 = DM(3, I0);
      IF LT JUMP 0x823365;                   // -> wr_ulig_TRI1_145.
      F14 = F14 - F1;
      R12 = 0x3f400000;
      F1 = F1 - F10;
      COMP(F9, F12);
      IF LT F1 = PASS F14;
.GLOBAL wr_ulig_TRI1_145.;
wr_ulig_TRI1_145.:
      F1 = F1 - F0;
      F12 = DM(6, I5);
      F1 = F1 * F12;
      F0 = F0 + F1;
      R7 = R7 - 1, DM(I2, M6) = F0;
      IF NE JUMP 0x8232f1;                   // -> wr_ulig_WAVEL_138.
      JUMP 0x82341f;                         // -> wr_ulig_WAVEX_146.
.GLOBAL wr_ulig_WSIN_135.;
wr_ulig_WSIN_135.:
      F15 = PASS F9;
      DM(99, I5) = F13;
      F12 = DM(2, I0);
      F14 = F15 + F12, F12 = DM(1, I0);
      COMP(F14, F12);
      IF GE F15 = F15 - F12;
      F12 = DM(4, I0);
      COMP(F15, F12), F12 = DM(2, I0);
      IF GT F15 = F12 - F15;
      F12 = DM(5, I0);
      COMP(F15, F12), F12 = DM(6, I0);
      IF LT F15 = F12 - F15;
      F12 = DM(9, I0);
      F15 = F15 * F12, F13 = DM(24, I0);
      F14 = F15 * F15, F12 = DM(23, I0);
      F13 = F13 * F14;
      F13 = F13 + F12, F12 = DM(22, I0);
      F13 = F13 * F14;
      F13 = F13 + F12, F12 = DM(21, I0);
      F13 = F13 * F14;
      F13 = F13 + F12, F12 = DM(20, I0);
      F13 = F13 * F14;
      F13 = F13 + F12;
      F14 = F15 * F14;
      F14 = F14 * F13;
      F15 = F15 + F14;
      F0 = PASS F15;
      F13 = DM(99, I5);
      R7 = R7 - 1, DM(I2, M6) = F0;
      IF NE JUMP 0x8232f1;                   // -> wr_ulig_WAVEL_138.
      JUMP 0x82341f;                         // -> wr_ulig_WAVEX_146.
.GLOBAL wr_ulig_WTRIB_136.;
wr_ulig_WTRIB_136.:
      F10 = DM(12, I0);
      F0 = F9 * F10, F12 = DM(4, I0);
      COMP(F9, F12), F14 = DM(3, I0);
      IF LT JUMP 0x8233cd;                   // -> wr_ulig_TRI0_147.
      F14 = F14 - F0;
      R12 = 0x3f400000;
      F0 = F0 - F10;
      COMP(F9, F12);
      IF LT F0 = PASS F14;
.GLOBAL wr_ulig_TRI0_147.;
wr_ulig_TRI0_147.:
      F1 = F9 + F9;
      F1 = F1 - F13;
      F1 = F1 - F0;
      F12 = DM(6, I5);
      F1 = F1 * F12;
      F0 = F0 + F1;
      R7 = R7 - 1, DM(I2, M6) = F0;
      IF NE JUMP 0x8232f1;                   // -> wr_ulig_WAVEL_138.
      JUMP 0x82341f;                         // -> wr_ulig_WAVEX_146.
.GLOBAL wr_ulig_WTRI_137.;
wr_ulig_WTRI_137.:
      F10 = DM(12, I0);
      F0 = F9 * F10, F12 = DM(4, I0);
      COMP(F9, F12), F14 = DM(3, I0);
      IF LT JUMP 0x8233f2;                   // -> wr_ulig_TRIS_148.
      F14 = F14 - F0;
      R12 = 0x3f400000;
      F0 = F0 - F10;
      COMP(F9, F12);
      IF LT F0 = PASS F14;
.GLOBAL wr_ulig_TRIS_148.;
wr_ulig_TRIS_148.:
      R7 = R7 - 1, DM(I2, M6) = F0;
      IF NE JUMP 0x8232f1;                   // -> wr_ulig_WAVEL_138.
      JUMP 0x82341f;                         // -> wr_ulig_WAVEX_146.
.GLOBAL wr_ulig_WSAWB_131.;
wr_ulig_WSAWB_131.:
      F0 = F9 + F9;
      F0 = F0 - F13;
      R1 = -0x40800000;
      COMP(F9, F5);
      IF LT F1 = PASS F13;
      F1 = F1 - F0;
      F12 = DM(6, I5);
      F1 = F1 * F12;
      F0 = F0 + F1;
      R7 = R7 - 1, DM(I2, M6) = F0;
      IF NE JUMP 0x8232f1;                   // -> wr_ulig_WAVEL_138.
      JUMP 0x82341f;                         // -> wr_ulig_WAVEX_146.
.GLOBAL wr_ulig_WSAW_132.;
wr_ulig_WSAW_132.:
      F0 = F9 + F9;
      F0 = F0 - F13;
      R7 = R7 - 1, DM(I2, M6) = F0;
      IF NE JUMP 0x8232f1;                   // -> wr_ulig_WAVEL_138.
      JUMP 0x82341f;                         // -> wr_ulig_WAVEX_146.
.GLOBAL wr_ulig_WAVEX_146.;
wr_ulig_WAVEX_146.:
      DM(0, I3) = F8;
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_WAVEA_139.;
wr_ulig_WAVEA_139.:
      F0 = F0 * F4;
      F0 = F0 * F5;
      F9 = F0 + F5;
      IF LT JUMP 0x823496;                   // -> wr_ulig_UNW2_149.
      F10 = F9 - F13;
      IF GE JUMP 0x823481;                   // -> wr_ulig_OVW2_150.
.GLOBAL wr_ulig_INW2_151.;
wr_ulig_INW2_151.:
      JUMP 0x823301;                         // -> wr_ulig_WAVEP_143.
.GLOBAL wr_ulig_WAVEB_140.;
wr_ulig_WAVEB_140.:
      R10 = DM(-31, I5);
      R10 = PASS R10;
      IF NE JUMP 0x823444;                   // -> wr_ulig_WAVEC_152.
      F8 = F8 + F6;
      F10 = F8 - F13;
      IF GE JUMP 0x823457;                   // -> wr_ulig_WAVED_153.
.GLOBAL wr_ulig_WAVEE_154.;
wr_ulig_WAVEE_154.:
      F9 = PASS F8;
      JUMP 0x823448;                         // -> wr_ulig_WAVEF_155.
.GLOBAL wr_ulig_WAVEC_152.;
wr_ulig_WAVEC_152.:
      F0 = F0 * F4;
      F0 = F0 * F5;
      F9 = F0 + F5;
.GLOBAL wr_ulig_WAVEF_155.;
wr_ulig_WAVEF_155.:
      F1 = DM(I4, M6);
      F1 = F1 * F3;
      F1 = F1 * F5;
      F9 = F9 + F1;
      IF LT JUMP 0x8234b2;                   // -> wr_ulig_UNW3_156.
      F10 = F9 - F13;
      IF GE JUMP 0x82349d;                   // -> wr_ulig_OVW3_157.
.GLOBAL wr_ulig_INW3_158.;
wr_ulig_INW3_158.:
      JUMP 0x823301;                         // -> wr_ulig_WAVEP_143.
.GLOBAL wr_ulig_WAVED_153.;
wr_ulig_WAVED_153.:
      F8 = PASS F10;
      F10 = F8 - F13;
      IF LT JUMP 0x82343f;                   // -> wr_ulig_WAVEE_154.
      R12 = TRUNC F8;
      R10 = 0x0;
      F10 = FLOAT R12 BY R10;
      COMP(F8, F10);
      IF LT F10 = F10 - F13;
      F8 = F8 - F10;
      JUMP 0x82343f;                         // -> wr_ulig_WAVEE_154.
.GLOBAL wr_ulig_OVW1_141.;
wr_ulig_OVW1_141.:
      F8 = PASS F10;
      F10 = F8 - F13;
      IF LT JUMP 0x8232ff;                   // -> wr_ulig_INW1_142.
.GLOBAL wr_ulig_FLW1_159.;
wr_ulig_FLW1_159.:
      R12 = TRUNC F8;
      R10 = 0x0;
      F10 = FLOAT R12 BY R10;
      COMP(F8, F10);
      IF LT F10 = F10 - F13;
      F8 = F8 - F10;
      JUMP 0x8232ff;                         // -> wr_ulig_INW1_142.
.GLOBAL wr_ulig_OVW2_150.;
wr_ulig_OVW2_150.:
      F9 = PASS F10;
      F10 = F9 - F13;
      IF LT JUMP 0x823430;                   // -> wr_ulig_INW2_151.
.GLOBAL wr_ulig_FLW2_160.;
wr_ulig_FLW2_160.:
      R12 = TRUNC F9;
      R10 = 0x0;
      F10 = FLOAT R12 BY R10;
      COMP(F9, F10);
      IF LT F10 = F10 - F13;
      F9 = F9 - F10;
      JUMP 0x823430;                         // -> wr_ulig_INW2_151.
.GLOBAL wr_ulig_UNW2_149.;
wr_ulig_UNW2_149.:
      F9 = F9 + F13;
      IF GE JUMP 0x823430;                   // -> wr_ulig_INW2_151.
      JUMP 0x823488;                         // -> wr_ulig_FLW2_160.
.GLOBAL wr_ulig_OVW3_157.;
wr_ulig_OVW3_157.:
      F9 = PASS F10;
      F10 = F9 - F13;
      IF LT JUMP 0x823454;                   // -> wr_ulig_INW3_158.
.GLOBAL wr_ulig_FLW3_161.;
wr_ulig_FLW3_161.:
      R12 = TRUNC F9;
      R10 = 0x0;
      F10 = FLOAT R12 BY R10;
      COMP(F9, F10);
      IF LT F10 = F10 - F13;
      F9 = F9 - F10;
      JUMP 0x823454;                         // -> wr_ulig_INW3_158.
.GLOBAL wr_ulig_UNW3_156.;
wr_ulig_UNW3_156.:
      F9 = F9 + F13;
      IF GE JUMP 0x823454;                   // -> wr_ulig_INW3_158.
      JUMP 0x8234a4;                         // -> wr_ulig_FLW3_161.
.GLOBAL wr_ulig_SLOPE_84.;
wr_ulig_SLOPE_84.:
      R0 = DM(116, I5);
      R1 = 0x41600000;                  // 14.0
      F0 = F0 * F1;
      I12 = 0x8234c5;                        // return address - 1: wr_ulig_ret_162. - 1
      JUMP 0x8247f4;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_162.;
wr_ulig_ret_162.:
      R1 = 0x3a03126f;                  // 0.0005000000237487257
      F0 = F1 * F0;
      DM(115, I5) = R0;
      R1 = 0x3727c5ac;                  // 9.999999747378752e-06
      COMP(F0, F1);
      IF GT JUMP 0x8234db;                   // -> wr_ulig_else_163.
      R0 = 0x3727c5ac;                  // 9.999999747378752e-06
      DM(115, I5) = R0;
.GLOBAL wr_ulig_else_163.;
wr_ulig_else_163.:
      R0 = DM(115, I5);
      I12 = 0x8234e3;                        // return address - 1: wr_ulig_ret_164. - 1
      JUMP 0x824899;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_164.;
wr_ulig_ret_164.:
      R1 = -0x48513cc2;                 // -2.0833333110203966e-05
      F0 = F1 * F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x8234f2;                        // return address - 1: wr_ulig_ret_165. - 1
      JUMP 0x8247f4;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_165.;
wr_ulig_ret_165.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(27, I5) = R0;
      R0 = DM(117, I5);
      R1 = 0x41600000;                  // 14.0
      F0 = F0 * F1;
      I12 = 0x823506;                        // return address - 1: wr_ulig_ret_166. - 1
      JUMP 0x8247f4;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_166.;
wr_ulig_ret_166.:
      R1 = 0x3a03126f;                  // 0.0005000000237487257
      F0 = F1 * F0;
      DM(115, I5) = R0;
      R1 = 0x3727c5ac;                  // 9.999999747378752e-06
      COMP(F0, F1);
      IF GT JUMP 0x82351c;                   // -> wr_ulig_else_167.
      R0 = 0x3727c5ac;                  // 9.999999747378752e-06
      DM(115, I5) = R0;
.GLOBAL wr_ulig_else_167.;
wr_ulig_else_167.:
      R0 = DM(115, I5);
      I12 = 0x823524;                        // return address - 1: wr_ulig_ret_168. - 1
      JUMP 0x824899;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_168.;
wr_ulig_ret_168.:
      R1 = -0x48513cc2;                 // -2.0833333110203966e-05
      F0 = F1 * F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x823533;                        // return address - 1: wr_ulig_ret_169. - 1
      JUMP 0x8247f4;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_169.;
wr_ulig_ret_169.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(21, I5) = R0;
      I0 = -0x6efffe7c;
      I1 = DM(85, I5);
      I4 = DM(121, I5);
      I2 = DM(119, I5);
      I3 = DM(78, I5);
      F8 = DM(1, I3);
      R5 = DM(2, I3);
      F2 = DM(3, I3);
      F13 = DM(1, I0);
      F6 = DM(27, I5);
      F11 = DM(21, I5);
      F10 = DM(2, I0);
      R7 = 0x20;
      R14 = 0x3fa00000;
      R12 = 0x1;
      R0 = DM(-31, I5);
      R0 = PASS R0;
      IF NE JUMP 0x8235ca;                   // -> wr_ulig_SLOPEA_170.
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF NE JUMP 0x823618;                   // -> wr_ulig_SLOPEB_171.
      I2 = DM(111, I5);
      F9 = DM(6, I2);
      R1 = DM(7, I2);
      I2 = DM(119, I5);
      COMP(F9, F10);
      IF LE JUMP 0x82357d;                   // -> wr_ulig_SLOPET_172.
      COMP(F2, F10);
      IF LE R5 = PASS R12;
.GLOBAL wr_ulig_SLOPET_172.;
wr_ulig_SLOPET_172.:
      R1 = PASS R1;
      IF NE R5 = PASS R12;
      DM(3, I3) = F9;
      COMP(R5, R12);
      IF EQ JUMP 0x8235a7;                   // -> wr_ulig_SLOPEU_173.
      IF LT JUMP 0x823599;                   // -> wr_ulig_SLOPED_174.
.GLOBAL wr_ulig_SLOPEV_175.;
wr_ulig_SLOPEV_175.:
      COMP(F9, F10);
      IF LE JUMP 0x823599;                   // -> wr_ulig_SLOPED_174.
.GLOBAL wr_ulig_SLOPEH_176.;
wr_ulig_SLOPEH_176.:
      R7 = R7 - 1, DM(I2, M6) = F8;
      IF NE JUMP 0x82358e;                   // -> wr_ulig_SLOPEH_176.
      R5 = 0x2;
      JUMP 0x8235c3;                         // -> wr_ulig_SLOPEE_177.
.GLOBAL wr_ulig_SLOPED_174.;
wr_ulig_SLOPED_174.:
      R5 = 0x0;
.GLOBAL wr_ulig_SLOPEF_178.;
wr_ulig_SLOPEF_178.:
      F0 = F8 * F11;
      F8 = F8 - F0;
      R7 = R7 - 1, DM(I2, M6) = F8;
      IF NE JUMP 0x82359b;                   // -> wr_ulig_SLOPEF_178.
      JUMP 0x8235c3;                         // -> wr_ulig_SLOPEE_177.
.GLOBAL wr_ulig_SLOPEU_173.;
wr_ulig_SLOPEU_173.:
      F0 = F14 - F8;
      F0 = F0 * F6;
      F8 = F8 + F0;
      F0 = F8 - F13;
      IF GE JUMP 0x8235b9;                   // -> wr_ulig_SLOPEP_179.
      R7 = R7 - 1, DM(I2, M6) = F8;
      IF NE JUMP 0x8235a7;                   // -> wr_ulig_SLOPEU_173.
      JUMP 0x8235c3;                         // -> wr_ulig_SLOPEE_177.
.GLOBAL wr_ulig_SLOPEP_179.;
wr_ulig_SLOPEP_179.:
      F8 = PASS F13;
      R5 = 0x2;
      R7 = R7 - 1, DM(I2, M6) = F8;
      IF NE JUMP 0x82358a;                   // -> wr_ulig_SLOPEV_175.
.GLOBAL wr_ulig_SLOPEE_177.;
wr_ulig_SLOPEE_177.:
      DM(1, I3) = F8;
      DM(2, I3) = R5;
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_SLOPEA_170.;
wr_ulig_SLOPEA_170.:
      F4 = DM(18, I5);
.GLOBAL wr_ulig_SLOPEL_180.;
wr_ulig_SLOPEL_180.:
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF NE JUMP 0x82363a;                   // -> wr_ulig_SLOPEM_181.
.GLOBAL wr_ulig_SLOPEG_182.;
wr_ulig_SLOPEG_182.:
      F9 = DM(I1, M6);
      F9 = F9 * F4;
      COMP(F9, F10);
      IF LE JUMP 0x8235dc;                   // -> wr_ulig_SLOPEN_183.
      COMP(F2, F10);
      IF LE R5 = PASS R12;
.GLOBAL wr_ulig_SLOPEN_183.;
wr_ulig_SLOPEN_183.:
      F2 = PASS F9;
      COMP(R5, R12);
      IF LT JUMP 0x82360a;                   // -> wr_ulig_SLOPE0_184.
      IF GT JUMP 0x823604;                   // -> wr_ulig_SLOPE2_185.
      F0 = F14 - F8;
      F0 = F0 * F6;
      F8 = F8 + F0;
      F0 = F8 - F13;
      IF GE JUMP 0x8235f7;                   // -> wr_ulig_SLOPE1_186.
      R7 = R7 - 1, DM(I2, M6) = F8;
      IF NE JUMP 0x8235cc;                   // -> wr_ulig_SLOPEL_180.
      JUMP 0x823613;                         // -> wr_ulig_SLOPEZ_187.
.GLOBAL wr_ulig_SLOPE1_186.;
wr_ulig_SLOPE1_186.:
      F8 = PASS F13;
      R5 = 0x2;
.GLOBAL wr_ulig_SLOPES_188.;
wr_ulig_SLOPES_188.:
      R7 = R7 - 1, DM(I2, M6) = F8;
      IF NE JUMP 0x8235cc;                   // -> wr_ulig_SLOPEL_180.
      JUMP 0x823613;                         // -> wr_ulig_SLOPEZ_187.
.GLOBAL wr_ulig_SLOPE2_185.;
wr_ulig_SLOPE2_185.:
      COMP(F9, F10);
      IF GT JUMP 0x8235fb;                   // -> wr_ulig_SLOPES_188.
      R5 = 0x0;
.GLOBAL wr_ulig_SLOPE0_184.;
wr_ulig_SLOPE0_184.:
      F0 = F8 * F11;
      F8 = F8 - F0;
      R7 = R7 - 1, DM(I2, M6) = F8;
      IF NE JUMP 0x8235cc;                   // -> wr_ulig_SLOPEL_180.
.GLOBAL wr_ulig_SLOPEZ_187.;
wr_ulig_SLOPEZ_187.:
      DM(3, I3) = F2;
      JUMP 0x8235c3;                         // -> wr_ulig_SLOPEE_177.
.GLOBAL wr_ulig_SLOPEB_171.;
wr_ulig_SLOPEB_171.:
      I2 = DM(111, I5);
      R1 = DM(7, I2);
      R1 = PASS R1;
      IF NE R5 = PASS R12;
      F0 = DM(6, I2);
      R1 = -0x6efffc98;
      I1 = R1;
      I2 = R1;
      R1 = 0x20;
.GLOBAL wr_ulig_SLOPEK_189.;
wr_ulig_SLOPEK_189.:
      R1 = R1 - 1, DM(I2, M6) = F0;
      IF NE JUMP 0x82362c;                   // -> wr_ulig_SLOPEK_189.
      I2 = DM(119, I5);
      F4 = DM(1, I0);
      JUMP 0x8235cc;                         // -> wr_ulig_SLOPEL_180.
.GLOBAL wr_ulig_SLOPEM_181.;
wr_ulig_SLOPEM_181.:
      F15 = DM(I4, M6);
      F12 = DM(19, I5);
      F15 = F15 * F12;
      F12 = DM(0, I0);
      F15 = F12 - F15;
      F12 = DM(12, I0);
      F15 = F15 * F12;
      F12 = DM(7, I0);
      COMP(F15, F12), F12 = DM(8, I0);
      IF LT JUMP 0x823697;                   // -> wr_ulig_XUSM_190.
      F15 = MIN(F15, F12);
      R13 = TRUNC F15, F12 = DM(0, I0);
      F14 = FLOAT R13 BY R12, F12 = DM(1, I0);
      COMP(F15, F14);
      IF LT F14 = F14 - F12;
      IF LT R13 = R13 - 1;
      F15 = F15 - F14, F14 = DM(19, I0);
      F14 = F14 * F15, F12 = DM(18, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(17, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(16, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(15, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(14, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(13, I0);
      F14 = F14 + F12;
      R12 = 0x7f;
      R13 = R13 + R12;
      R13 = LSHIFT R13 BY 23;
      F15 = F14 * F13;
.GLOBAL wr_ulig_XDSM_191.;
wr_ulig_XDSM_191.:
      F1 = DM(1, I0);
      F6 = DM(27, I5);
      F6 = F6 * F15;
      F6 = MIN(F6, F1);
      F11 = DM(21, I5);
      F11 = F11 * F15;
      F11 = MIN(F11, F1);
      F10 = DM(2, I0);
      R12 = 0x1;
      R14 = 0x3fa00000;
      F13 = DM(1, I0);
      JUMP 0x8235d2;                         // -> wr_ulig_SLOPEG_182.
.GLOBAL wr_ulig_XUSM_190.;
wr_ulig_XUSM_190.:
      R15 = 0x0;
      JUMP 0x82367f;                         // -> wr_ulig_XDSM_191.
.GLOBAL wr_ulig_SLEW_86.;
wr_ulig_SLEW_86.:
      R0 = DM(116, I5);
      R1 = 0x41600000;                  // 14.0
      F0 = F0 * F1;
      I12 = 0x8236a8;                        // return address - 1: wr_ulig_ret_192. - 1
      JUMP 0x8247f4;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_192.;
wr_ulig_ret_192.:
      R1 = 0x3a03126f;                  // 0.0005000000237487257
      F0 = F1 * F0;
      DM(115, I5) = R0;
      R1 = 0x3727c5ac;                  // 9.999999747378752e-06
      COMP(F0, F1);
      IF GT JUMP 0x8236be;                   // -> wr_ulig_else_193.
      R0 = 0x3727c5ac;                  // 9.999999747378752e-06
      DM(115, I5) = R0;
.GLOBAL wr_ulig_else_193.;
wr_ulig_else_193.:
      R0 = DM(115, I5);
      I12 = 0x8236c6;                        // return address - 1: wr_ulig_ret_194. - 1
      JUMP 0x824899;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_194.;
wr_ulig_ret_194.:
      R1 = -0x48513cc2;                 // -2.0833333110203966e-05
      F0 = F1 * F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x8236d5;                        // return address - 1: wr_ulig_ret_195. - 1
      JUMP 0x8247f4;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_195.;
wr_ulig_ret_195.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(27, I5) = R0;
      R0 = DM(117, I5);
      R1 = 0x41600000;                  // 14.0
      F0 = F0 * F1;
      I12 = 0x8236e9;                        // return address - 1: wr_ulig_ret_196. - 1
      JUMP 0x8247f4;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_196.;
wr_ulig_ret_196.:
      R1 = 0x3a03126f;                  // 0.0005000000237487257
      F0 = F1 * F0;
      DM(115, I5) = R0;
      R1 = 0x3727c5ac;                  // 9.999999747378752e-06
      COMP(F0, F1);
      IF GT JUMP 0x8236ff;                   // -> wr_ulig_else_197.
      R0 = 0x3727c5ac;                  // 9.999999747378752e-06
      DM(115, I5) = R0;
.GLOBAL wr_ulig_else_197.;
wr_ulig_else_197.:
      R0 = DM(115, I5);
      I12 = 0x823707;                        // return address - 1: wr_ulig_ret_198. - 1
      JUMP 0x824899;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_198.;
wr_ulig_ret_198.:
      R1 = -0x48513cc2;                 // -2.0833333110203966e-05
      F0 = F1 * F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x823716;                        // return address - 1: wr_ulig_ret_199. - 1
      JUMP 0x8247f4;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_199.;
wr_ulig_ret_199.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(21, I5) = R0;
      I0 = -0x6efffe7c;
      I1 = DM(85, I5);
      I4 = DM(121, I5);
      I2 = DM(119, I5);
      I3 = DM(78, I5);
      F8 = DM(1, I3);
      F6 = DM(27, I5);
      F11 = DM(21, I5);
      F4 = DM(18, I5);
      R5 = DM(-25, I5);
      R7 = 0x20;
      F0 = DM(I1, M6);
.GLOBAL wr_ulig_SLEWL_200.;
wr_ulig_SLEWL_200.:
      R5 = PASS R5;
      F0 = F0 * F4;
      IF NE JUMP 0x823755;                   // -> wr_ulig_SLEWM_201.
.GLOBAL wr_ulig_SLEWG_202.;
wr_ulig_SLEWG_202.:
      F9 = F0 - F8;
      F10 = F9 * F11;
      COMP(F0, F8);
      IF GT F10 = F9 * F6;
      F8 = F8 + F10, F0 = DM(I1, M6);
      R7 = R7 - 1, DM(I2, M6) = F8;
      IF NE JUMP 0x82373a;                   // -> wr_ulig_SLEWL_200.
      DM(1, I3) = F8;
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_SLEWM_201.;
wr_ulig_SLEWM_201.:
      F15 = DM(I4, M6);
      F12 = DM(19, I5);
      F15 = F15 * F12;
      F12 = DM(0, I0);
      F15 = F12 - F15;
      F12 = DM(12, I0);
      F15 = F15 * F12;
      F12 = DM(7, I0);
      COMP(F15, F12), F12 = DM(8, I0);
      IF LT JUMP 0x8237ac;                   // -> wr_ulig_XUSW_203.
      F15 = MIN(F15, F12);
      R13 = TRUNC F15, F12 = DM(0, I0);
      F14 = FLOAT R13 BY R12, F12 = DM(1, I0);
      COMP(F15, F14);
      IF LT F14 = F14 - F12;
      IF LT R13 = R13 - 1;
      F15 = F15 - F14, F14 = DM(19, I0);
      F14 = F14 * F15, F12 = DM(18, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(17, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(16, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(15, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(14, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(13, I0);
      F14 = F14 + F12;
      R12 = 0x7f;
      R13 = R13 + R12;
      R13 = LSHIFT R13 BY 23;
      F15 = F14 * F13;
.GLOBAL wr_ulig_XDSW_204.;
wr_ulig_XDSW_204.:
      F1 = DM(1, I0);
      F6 = DM(27, I5);
      F6 = F6 * F15;
      F6 = MIN(F6, F1);
      F11 = DM(21, I5);
      F11 = F11 * F15;
      F11 = MIN(F11, F1);
      F0 = DM(-1, I1);
      F0 = F0 * F4;
      JUMP 0x82373f;                         // -> wr_ulig_SLEWG_202.
.GLOBAL wr_ulig_XUSW_203.;
wr_ulig_XUSW_203.:
      R15 = 0x0;
      JUMP 0x82379a;                         // -> wr_ulig_XDSW_204.
.GLOBAL wr_ulig_CYCLE_85.;
wr_ulig_CYCLE_85.:
      R0 = DM(116, I5);
      R1 = 0x41880000;                  // 17.0
      F0 = F0 * F1;
      I12 = 0x8237bd;                        // return address - 1: wr_ulig_ret_205. - 1
      JUMP 0x8247f4;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_205.;
wr_ulig_ret_205.:
      R1 = 0x3ca3d70a;                  // 0.019999999552965164
      F0 = F1 * F0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-18, I5) = R0;
      R0 = DM(117, I5);
      DM(30, I5) = R0;
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      COMP(F0, F1);
      IF GE JUMP 0x8237dd;                   // -> wr_ulig_else_206.
      R0 = 0x3c23d70a;                  // 0.009999999776482582
      DM(30, I5) = R0;
      JUMP 0x8237eb;                         // -> wr_ulig_fi_207.
.GLOBAL wr_ulig_else_206.;
wr_ulig_else_206.:
      R0 = DM(30, I5);
      R1 = 0x3f7d70a4;                  // 0.9900000095367432
      COMP(F0, F1);
      IF LE JUMP 0x8237eb;                   // -> wr_ulig_else_208.
      R0 = 0x3f7d70a4;                  // 0.9900000095367432
      DM(30, I5) = R0;
.GLOBAL wr_ulig_else_208.;
wr_ulig_else_208.:
.GLOBAL wr_ulig_fi_207.;
wr_ulig_fi_207.:
      R0 = DM(30, I5);
      I12 = 0x8237f2;                        // return address - 1: wr_ulig_ret_209. - 1
      JUMP 0x824899;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_209.;
wr_ulig_ret_209.:
      DM(66, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(30, I5);
      F0 = F0 - F1;
      I12 = 0x823801;                        // return address - 1: wr_ulig_ret_210. - 1
      JUMP 0x824899;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_210.;
wr_ulig_ret_210.:
      DM(67, I5) = R0;
      I0 = -0x6efffe7c;
      I1 = DM(85, I5);
      I4 = DM(121, I5);
      I2 = DM(119, I5);
      I3 = DM(78, I5);
      F8 = DM(0, I3);
      F13 = DM(1, I0);
      F6 = DM(67, I5);
      F5 = DM(30, I5);
      F11 = DM(66, I5);
      F9 = DM(-18, I5);
      F4 = DM(18, I5);
      F3 = DM(19, I5);
      F2 = DM(4, I3);
      R7 = 0x20;
      R0 = DM(-25, I5);
      R0 = PASS R0;
      R0 = DM(-31, I5);
      IF NE JUMP 0x823865;                   // -> wr_ulig_CYCLEB_211.
      R0 = PASS R0;
      IF NE JUMP 0x823865;                   // -> wr_ulig_CYCLEA_212.
.GLOBAL wr_ulig_CYCLE0_213.;
wr_ulig_CYCLE0_213.:
      F8 = F8 + F9;
      F10 = F8 - F13;
      IF GE JUMP 0x823850;                   // -> wr_ulig_OVC1_214.
.GLOBAL wr_ulig_INC1_215.;
wr_ulig_INC1_215.:
      F10 = F13 - F8;
      F10 = F10 * F6;
      COMP(F8, F5);
      IF LT F10 = F8 * F11;
      F10 = F10 + F10;
      F10 = F10 - F13;
      R7 = R7 - 1, DM(I2, M6) = F10;
      IF NE JUMP 0x823836;                   // -> wr_ulig_CYCLE0_213.
      DM(0, I3) = F8;
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_OVC1_214.;
wr_ulig_OVC1_214.:
      F8 = PASS F10;
      F10 = F8 - F13;
      IF LT JUMP 0x82383c;                   // -> wr_ulig_INC1_215.
.GLOBAL wr_ulig_FLC1_216.;
wr_ulig_FLC1_216.:
      R12 = TRUNC F8;
      R10 = 0x0;
      F10 = FLOAT R12 BY R10;
      COMP(F8, F10);
      IF LT F10 = F10 - F13;
      F8 = F8 - F10;
      JUMP 0x82383c;                         // -> wr_ulig_INC1_215.
.GLOBAL wr_ulig_CYCLEB_211.;
wr_ulig_CYCLEB_211.:
.GLOBAL wr_ulig_CYCLEA_212.;
wr_ulig_CYCLEA_212.:
      F0 = DM(I1, M6);
      F15 = PASS F9;
      R0 = DM(-31, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x8238b3;                   // -> wr_ulig_CYCLES_217.
      F0 = DM(-1, I1);
      F12 = DM(10, I0);
      F0 = F0 * F4;
      F15 = F0 * F12;
      F12 = DM(7, I0);
      COMP(F15, F12), F12 = DM(8, I0);
      IF LT JUMP 0x823900;                   // -> wr_ulig_XUCY_218.
      F15 = MIN(F15, F12);
      R13 = TRUNC F15, F12 = DM(0, I0);
      F14 = FLOAT R13 BY R12, F12 = DM(1, I0);
      COMP(F15, F14);
      IF LT F14 = F14 - F12;
      IF LT R13 = R13 - 1;
      F15 = F15 - F14, F14 = DM(19, I0);
      F14 = F14 * F15, F12 = DM(18, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(17, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(16, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(15, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(14, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(13, I0);
      F14 = F14 + F12;
      R12 = 0x7f;
      R13 = R13 + R12;
      R13 = LSHIFT R13 BY 23;
      F15 = F14 * F13;
.GLOBAL wr_ulig_XDCY_219.;
wr_ulig_XDCY_219.:
      F15 = F9 * F15;
      F13 = DM(1, I0);
.GLOBAL wr_ulig_CYCLES_217.;
wr_ulig_CYCLES_217.:
      F8 = F8 + F15;
      F10 = F8 - F13;
      IF GE JUMP 0x8238eb;                   // -> wr_ulig_OVC2_220.
.GLOBAL wr_ulig_INC2_221.;
wr_ulig_INC2_221.:
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x8238cf;                   // -> wr_ulig_CYCLEN_222.
      F1 = DM(I4, M6);
      F1 = F1 * F3;
      F1 = PASS F1;
      IF LE JUMP 0x8238cd;                   // -> wr_ulig_SYCY_223.
      F2 = PASS F2;
      IF GT JUMP 0x8238cd;                   // -> wr_ulig_SYCY_223.
      R8 = 0x0;
.GLOBAL wr_ulig_SYCY_223.;
wr_ulig_SYCY_223.:
      F2 = PASS F1;
.GLOBAL wr_ulig_CYCLEN_222.;
wr_ulig_CYCLEN_222.:
      F10 = F13 - F8;
      F10 = F10 * F6;
      COMP(F8, F5);
      IF LT F10 = F8 * F11;
      F10 = F10 + F10;
      F10 = F10 - F13;
      R7 = R7 - 1, DM(I2, M6) = F10;
      IF NE JUMP 0x823865;                   // -> wr_ulig_CYCLEA_212.
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x8238e6;                   // -> wr_ulig_CYCLEE_224.
      DM(4, I3) = F2;
.GLOBAL wr_ulig_CYCLEE_224.;
wr_ulig_CYCLEE_224.:
      DM(0, I3) = F8;
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_OVC2_220.;
wr_ulig_OVC2_220.:
      F8 = PASS F10;
      F10 = F8 - F13;
      IF LT JUMP 0x8238b9;                   // -> wr_ulig_INC2_221.
.GLOBAL wr_ulig_FLC2_225.;
wr_ulig_FLC2_225.:
      R12 = TRUNC F8;
      R10 = 0x0;
      F10 = FLOAT R12 BY R10;
      COMP(F8, F10);
      IF LT F10 = F10 - F13;
      F8 = F8 - F10;
      JUMP 0x8238b9;                         // -> wr_ulig_INC2_221.
.GLOBAL wr_ulig_XUCY_218.;
wr_ulig_XUCY_218.:
      R15 = 0x0;
      JUMP 0x8238af;                         // -> wr_ulig_XDCY_219.
.GLOBAL wr_ulig_FILT_89.;
wr_ulig_FILT_89.:
      R0 = DM(116, I5);
      R1 = 0x41200000;                  // 10.0
      F0 = F0 * F1;
      I12 = 0x823911;                        // return address - 1: wr_ulig_ret_226. - 1
      JUMP 0x8247f4;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_226.;
wr_ulig_ret_226.:
      R1 = 0x41a00000;                  // 20.0
      F0 = F1 * F0;
      DM(-18, I5) = R0;
      R0 = 0x3ffae148;                  // 1.9600000381469727
      R1 = DM(117, I5);
      F0 = F0 * F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F1 - F0;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F1 * F0;
      DM(-34, I5) = R0;
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF NE JUMP 0x8239ff;                   // -> wr_ulig_FILTB_227.
      R0 = DM(-18, I5);
      DM(2, I5) = R0;
      R1 = 0x41a00000;                  // 20.0
      COMP(F0, F1);
      IF GE JUMP 0x823949;                   // -> wr_ulig_else_228.
      R0 = 0x41a00000;                  // 20.0
      DM(2, I5) = R0;
      JUMP 0x823957;                         // -> wr_ulig_fi_229.
.GLOBAL wr_ulig_else_228.;
wr_ulig_else_228.:
      R0 = DM(2, I5);
      R1 = 0x468ca000;                  // 18000.0
      COMP(F0, F1);
      IF LE JUMP 0x823957;                   // -> wr_ulig_else_230.
      R0 = 0x468ca000;                  // 18000.0
      DM(2, I5) = R0;
.GLOBAL wr_ulig_else_230.;
wr_ulig_else_230.:
.GLOBAL wr_ulig_fi_229.;
wr_ulig_fi_229.:
      R0 = 0x40490fdb;                  // 3.1415927410125732
      R1 = DM(2, I5);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(105, I5) = R0;
      R1 = 0x3fc90fdb;                  // 1.5707963705062866
      F0 = F0 + F1;
      I12 = 0x82396d;                        // return address - 1: wr_ulig_ret_231. - 1
      JUMP 0x8248b8;                         // -> wr_ulig_sub_o_sinf.
.GLOBAL wr_ulig_ret_231.;
wr_ulig_ret_231.:
      DM(-16, I5) = R0;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      DM(100, I5) = R0;
      R1 = 0x33d6bf95;                  // 1.0000000116860974e-07
      COMP(F0, F1);
      IF GE JUMP 0x823992;                   // -> wr_ulig_else_232.
      R0 = DM(-16, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x82398d;                   // -> wr_ulig_else_233.
      R0 = -0x4c29406b;                 // -1.0000000116860974e-07
      DM(-16, I5) = R0;
      JUMP 0x823992;                         // -> wr_ulig_fi_234.
.GLOBAL wr_ulig_else_233.;
wr_ulig_else_233.:
      R0 = 0x33d6bf95;                  // 1.0000000116860974e-07
      DM(-16, I5) = R0;
.GLOBAL wr_ulig_fi_234.;
wr_ulig_fi_234.:
.GLOBAL wr_ulig_else_232.;
wr_ulig_else_232.:
      R0 = DM(105, I5);
      I12 = 0x82399a;                        // return address - 1: wr_ulig_ret_235. - 1
      JUMP 0x8248b8;                         // -> wr_ulig_sub_o_sinf.
.GLOBAL wr_ulig_ret_235.;
wr_ulig_ret_235.:
      R1 = DM(-16, I5);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x8239a6;                        // return address - 1: wr_ulig_ret_236. - 1
      JUMP 0x824899;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_236.;
wr_ulig_ret_236.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      DM(7, I5) = R0;
      R0 = DM(-34, I5);
      R1 = DM(7, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(7, I5);
      R2 = DM(7, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      I12 = 0x8239c3;                        // return address - 1: wr_ulig_ret_237. - 1
      JUMP 0x824899;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_237.;
wr_ulig_ret_237.:
      DM(-6, I5) = R0;
      I0 = -0x6efffe7c;
      I1 = DM(85, I5);
      I4 = DM(121, I5);
      I2 = DM(119, I5);
      I3 = DM(78, I5);
      F8 = DM(5, I3);
      F12 = DM(6, I3);
      F4 = DM(18, I5);
      F15 = DM(-34, I5);
      F14 = DM(11, I0);
      F3 = DM(7, I5);
      F6 = DM(-6, I5);
      R7 = 0x20;
      F5 = F15 + F3;
      R0 = DM(106, I5);
      R1 = 0x7;
      COMP(R0, R1);
      F0 = DM(I1, M6);
      IF EQ JUMP 0x823a94;                   // -> wr_ulig_FABP_238.
      R0 = DM(106, I5);
      R1 = 0x6;
      COMP(R0, R1);
      F0 = DM(-1, I1);
      IF EQ JUMP 0x823a34;                   // -> wr_ulig_FALP_239.
      JUMP 0x823af8;                         // -> wr_ulig_FAHP_240.
.GLOBAL wr_ulig_FILTB_227.;
wr_ulig_FILTB_227.:
      I0 = -0x6efffe7c;
      I1 = DM(85, I5);
      I4 = DM(121, I5);
      I2 = DM(119, I5);
      I3 = DM(78, I5);
      F8 = DM(5, I3);
      F12 = DM(6, I3);
      F4 = DM(18, I5);
      F15 = DM(-34, I5);
      F14 = DM(11, I0);
      R7 = 0x20;
      M4 = 0x4;
      R0 = DM(106, I5);
      R1 = 0x7;
      COMP(R0, R1);
      F0 = DM(I1, M6);
      IF EQ JUMP 0x823ac1;                   // -> wr_ulig_FBBP_241.
      R0 = DM(106, I5);
      R1 = 0x6;
      COMP(R0, R1);
      F0 = DM(-1, I1);
      IF EQ JUMP 0x823a5f;                   // -> wr_ulig_FBLP_242.
      JUMP 0x823b23;                         // -> wr_ulig_FBHP_243.
.GLOBAL wr_ulig_FALP_239.;
wr_ulig_FALP_239.:
      F0 = F0 * F4;
      F1 = F5 * F8;
      F0 = F0 - F1;
      F0 = F0 - F12;
      F0 = F0 * F6;
      F1 = F3 * F0;
      F9 = F1 + F8;
      F8 = F1 + F9;
      F1 = F3 * F9;
      F10 = F1 + F12;
      F12 = F1 + F10;
      F11 = ABS F10;
      COMP(F11, F14);
      IF GE JUMP 0x823a56;                   // -> wr_ulig_FALPX_244.
.GLOBAL wr_ulig_FALPO_245.;
wr_ulig_FALPO_245.:
      DM(I2, M6) = F10;
      R7 = R7 - 1, F0 = DM(I1, M6);
      IF NE JUMP 0x823a34;                   // -> wr_ulig_FALP_239.
      JUMP 0x823b58;                         // -> wr_ulig_FILTE_246.
.GLOBAL wr_ulig_FALPX_244.;
wr_ulig_FALPX_244.:
      R8 = 0x0;
      R12 = 0x0;
      R10 = 0x0;
      JUMP 0x823a4c;                         // -> wr_ulig_FALPO_245.
.GLOBAL wr_ulig_FBLP_242.;
wr_ulig_FBLP_242.:
      R1 = 0x3;
      R1 = R7 AND R1;
      R9 = 0x823a68;                         // return address - 1: wr_ulig_FBLPU_247. - 1
      IF EQ JUMP 0x823b5f;                   // -> wr_ulig_FILTU_248.
.GLOBAL wr_ulig_FBLPU_247.;
wr_ulig_FBLPU_247.:
      F0 = F0 * F4;
      F1 = F5 * F8;
      F0 = F0 - F1;
      F0 = F0 - F12;
      F0 = F0 * F6;
      F1 = F3 * F0;
      F9 = F1 + F8;
      F8 = F1 + F9;
      F1 = F3 * F9;
      F10 = F1 + F12;
      F12 = F1 + F10;
      F11 = ABS F10;
      COMP(F11, F14);
      IF GE JUMP 0x823a8b;                   // -> wr_ulig_FBLPX_249.
.GLOBAL wr_ulig_FBLPO_250.;
wr_ulig_FBLPO_250.:
      DM(I2, M6) = F10;
      R7 = R7 - 1, F0 = DM(I1, M6);
      IF NE JUMP 0x823a5f;                   // -> wr_ulig_FBLP_242.
      JUMP 0x823b58;                         // -> wr_ulig_FILTE_246.
.GLOBAL wr_ulig_FBLPX_249.;
wr_ulig_FBLPX_249.:
      R8 = 0x0;
      R12 = 0x0;
      R10 = 0x0;
      JUMP 0x823a81;                         // -> wr_ulig_FBLPO_250.
.GLOBAL wr_ulig_FABP_238.;
wr_ulig_FABP_238.:
      F0 = F0 * F4;
      F1 = F5 * F8;
      F0 = F0 - F1;
      F0 = F0 - F12;
      F0 = F0 * F6;
      F1 = F3 * F0;
      F9 = F1 + F8;
      F8 = F1 + F9;
      F1 = F3 * F9;
      F10 = F1 + F12;
      F12 = F1 + F10;
      F2 = F9 * F15;
      F11 = ABS F2;
      COMP(F11, F14);
      IF GE JUMP 0x823ab8;                   // -> wr_ulig_FABPX_251.
.GLOBAL wr_ulig_FABPO_252.;
wr_ulig_FABPO_252.:
      DM(I2, M6) = F2;
      R7 = R7 - 1, F0 = DM(I1, M6);
      IF NE JUMP 0x823a94;                   // -> wr_ulig_FABP_238.
      JUMP 0x823b58;                         // -> wr_ulig_FILTE_246.
.GLOBAL wr_ulig_FABPX_251.;
wr_ulig_FABPX_251.:
      R8 = 0x0;
      R12 = 0x0;
      R2 = 0x0;
      JUMP 0x823aae;                         // -> wr_ulig_FABPO_252.
.GLOBAL wr_ulig_FBBP_241.;
wr_ulig_FBBP_241.:
      R1 = 0x3;
      R1 = R7 AND R1;
      R9 = 0x823aca;                         // return address - 1: wr_ulig_FBBPU_253. - 1
      IF EQ JUMP 0x823b5f;                   // -> wr_ulig_FILTU_248.
.GLOBAL wr_ulig_FBBPU_253.;
wr_ulig_FBBPU_253.:
      F0 = F0 * F4;
      F1 = F5 * F8;
      F0 = F0 - F1;
      F0 = F0 - F12;
      F0 = F0 * F6;
      F1 = F3 * F0;
      F9 = F1 + F8;
      F8 = F1 + F9;
      F1 = F3 * F9;
      F10 = F1 + F12;
      F12 = F1 + F10;
      F2 = F9 * F15;
      F11 = ABS F2;
      COMP(F11, F14);
      IF GE JUMP 0x823aef;                   // -> wr_ulig_FBBPX_254.
.GLOBAL wr_ulig_FBBPO_255.;
wr_ulig_FBBPO_255.:
      DM(I2, M6) = F2;
      R7 = R7 - 1, F0 = DM(I1, M6);
      IF NE JUMP 0x823ac1;                   // -> wr_ulig_FBBP_241.
      JUMP 0x823b58;                         // -> wr_ulig_FILTE_246.
.GLOBAL wr_ulig_FBBPX_254.;
wr_ulig_FBBPX_254.:
      R8 = 0x0;
      R12 = 0x0;
      R2 = 0x0;
      JUMP 0x823ae5;                         // -> wr_ulig_FBBPO_255.
.GLOBAL wr_ulig_FAHP_240.;
wr_ulig_FAHP_240.:
      F0 = F0 * F4;
      F1 = F5 * F8;
      F0 = F0 - F1;
      F0 = F0 - F12;
      F0 = F0 * F6;
      F1 = F3 * F0;
      F9 = F1 + F8;
      F8 = F1 + F9;
      F1 = F3 * F9;
      F10 = F1 + F12;
      F12 = F1 + F10;
      F11 = ABS F0;
      COMP(F11, F14);
      IF GE JUMP 0x823b1a;                   // -> wr_ulig_FAHPX_256.
.GLOBAL wr_ulig_FAHPO_257.;
wr_ulig_FAHPO_257.:
      DM(I2, M6) = F0;
      R7 = R7 - 1, F0 = DM(I1, M6);
      IF NE JUMP 0x823af8;                   // -> wr_ulig_FAHP_240.
      JUMP 0x823b58;                         // -> wr_ulig_FILTE_246.
.GLOBAL wr_ulig_FAHPX_256.;
wr_ulig_FAHPX_256.:
      R8 = 0x0;
      R12 = 0x0;
      R0 = 0x0;
      JUMP 0x823b10;                         // -> wr_ulig_FAHPO_257.
.GLOBAL wr_ulig_FBHP_243.;
wr_ulig_FBHP_243.:
      R1 = 0x3;
      R1 = R7 AND R1;
      R9 = 0x823b2c;                         // return address - 1: wr_ulig_FBHPU_258. - 1
      IF EQ JUMP 0x823b5f;                   // -> wr_ulig_FILTU_248.
.GLOBAL wr_ulig_FBHPU_258.;
wr_ulig_FBHPU_258.:
      F0 = F0 * F4;
      F1 = F5 * F8;
      F0 = F0 - F1;
      F0 = F0 - F12;
      F0 = F0 * F6;
      F1 = F3 * F0;
      F9 = F1 + F8;
      F8 = F1 + F9;
      F1 = F3 * F9;
      F10 = F1 + F12;
      F12 = F1 + F10;
      F11 = ABS F0;
      COMP(F11, F14);
      IF GE JUMP 0x823b4f;                   // -> wr_ulig_FBHPX_259.
.GLOBAL wr_ulig_FBHPO_260.;
wr_ulig_FBHPO_260.:
      DM(I2, M6) = F0;
      R7 = R7 - 1, F0 = DM(I1, M6);
      IF NE JUMP 0x823b23;                   // -> wr_ulig_FBHP_243.
      JUMP 0x823b58;                         // -> wr_ulig_FILTE_246.
.GLOBAL wr_ulig_FBHPX_259.;
wr_ulig_FBHPX_259.:
      R8 = 0x0;
      R12 = 0x0;
      R0 = 0x0;
      JUMP 0x823b45;                         // -> wr_ulig_FBHPO_260.
.GLOBAL wr_ulig_FILTE_246.;
wr_ulig_FILTE_246.:
      DM(5, I3) = F8;
      DM(6, I3) = F12;
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_FILTU_248.;
wr_ulig_FILTU_248.:
      DM(99, I5) = F8;
      DM(100, I5) = F12;
      DM(-4, I5) = F0;
      DM(8, I5) = R9;
      F15 = DM(I4, M4);
      F12 = DM(19, I5);
      F15 = F15 * F12;
      F12 = DM(10, I0);
      F15 = F15 * F12;
      F12 = DM(7, I0);
      COMP(F15, F12), F12 = DM(8, I0);
      IF LT JUMP 0x823c63;                   // -> wr_ulig_XUFU_261.
      F15 = MIN(F15, F12);
      R13 = TRUNC F15, F12 = DM(0, I0);
      F14 = FLOAT R13 BY R12, F12 = DM(1, I0);
      COMP(F15, F14);
      IF LT F14 = F14 - F12;
      IF LT R13 = R13 - 1;
      F15 = F15 - F14, F14 = DM(19, I0);
      F14 = F14 * F15, F12 = DM(18, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(17, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(16, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(15, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(14, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(13, I0);
      F14 = F14 + F12;
      R12 = 0x7f;
      R13 = R13 + R12;
      R13 = LSHIFT R13 BY 23;
      F15 = F14 * F13;
.GLOBAL wr_ulig_XDFU_262.;
wr_ulig_XDFU_262.:
      F12 = DM(-18, I5);
      F15 = F12 * F15;
      R12 = 0x41a00000;
      F15 = MAX(F15, F12);
      R12 = 0x468ca000;
      F15 = MIN(F15, F12);
      R12 = 0x40490fdb;
      F15 = F12 * F15;
      R12 = 0x37aec33e;
      F15 = F15 * F12;
      R11 = 0x3fc90fdb;
      F11 = F15 + F11;
      R12 = 0x3e22f983;
      F10 = F15 * F12;
      F15 = F11 * F12;
      F12 = DM(4, I0);
      COMP(F15, F12), F12 = DM(2, I0);
      IF GT F15 = F12 - F15;
      F12 = DM(5, I0);
      COMP(F15, F12), F12 = DM(6, I0);
      IF LT F15 = F12 - F15;
      F12 = DM(9, I0);
      F15 = F15 * F12, F13 = DM(24, I0);
      F14 = F15 * F15, F12 = DM(23, I0);
      F13 = F13 * F14;
      F13 = F13 + F12, F12 = DM(22, I0);
      F13 = F13 * F14;
      F13 = F13 + F12, F12 = DM(21, I0);
      F13 = F13 * F14;
      F13 = F13 + F12, F12 = DM(20, I0);
      F13 = F13 * F14;
      F13 = F13 + F12;
      F14 = F15 * F14;
      F14 = F14 * F13;
      F15 = F15 + F14;
      F11 = PASS F15;
      F15 = PASS F10;
      F12 = DM(9, I0);
      F15 = F15 * F12, F13 = DM(24, I0);
      F14 = F15 * F15, F12 = DM(23, I0);
      F13 = F13 * F14;
      F13 = F13 + F12, F12 = DM(22, I0);
      F13 = F13 * F14;
      F13 = F13 + F12, F12 = DM(21, I0);
      F13 = F13 * F14;
      F13 = F13 + F12, F12 = DM(20, I0);
      F13 = F13 * F14;
      F13 = F13 + F12;
      F14 = F15 * F14;
      F14 = F14 * F13;
      F15 = F15 + F14;
      R9 = 0x7ef311c7;
      R9 = R9 - R11;
      F12 = DM(3, I0);
      F13 = F11 * F9;
      F13 = F12 - F13;
      F9 = F9 * F13;
      F13 = F11 * F9;
      F13 = F12 - F13;
      F9 = F9 * F13;
      F13 = F11 * F9;
      F13 = F12 - F13;
      F9 = F9 * F13;
      F15 = F15 * F9;
      F3 = PASS F15;
      DM(8, I3) = F3;
      F15 = DM(-34, I5);
      F11 = DM(1, I0);
      F8 = F15 * F3;
      F8 = F11 + F8;
      F12 = F3 * F3;
      F8 = F8 + F12;
      R14 = 0x7ef311c7;
      R14 = R14 - R8;
      F12 = DM(3, I0);
      F13 = F8 * F14;
      F13 = F12 - F13;
      F14 = F14 * F13;
      F13 = F8 * F14;
      F13 = F12 - F13;
      F14 = F14 * F13;
      F13 = F8 * F14;
      F13 = F12 - F13;
      F14 = F14 * F13;
      F6 = PASS F14;
      DM(9, I3) = F6;
      F5 = F15 + F3;
      F14 = DM(11, I0);
      F8 = DM(99, I5);
      F12 = DM(100, I5);
      F0 = DM(-4, I5);
      I12 = DM(8, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_XUFU_261.;
wr_ulig_XUFU_261.:
      R15 = 0x0;
      JUMP 0x823baa;                         // -> wr_ulig_XDFU_262.
.GLOBAL wr_ulig_ARITH_91.;
wr_ulig_ARITH_91.:
      R0 = DM(116, I5);
      R1 = 0x3ffe0000;                  // 1.984375
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(99, I5) = R0;
      R0 = DM(117, I5);
      R1 = 0x3ffe0000;                  // 1.984375
      F0 = F0 * F1;
      DM(100, I5) = R0;
      I0 = -0x6efffe7c;
      I1 = DM(85, I5);
      I4 = DM(121, I5);
      I2 = DM(119, I5);
      I3 = DM(78, I5);
      F4 = DM(18, I5);
      F5 = DM(19, I5);
      F12 = DM(99, I5);
      F6 = DM(100, I5);
      R0 = DM(106, I5);
      R7 = 0x20;
      R1 = 0xa;
      COMP(R0, R1);
      IF EQ JUMP 0x823cd4;                   // -> wr_ulig_MULT_263.
      R1 = 0x9;
      COMP(R0, R1);
      IF EQ JUMP 0x823cc3;                   // -> wr_ulig_ADD_264.
      F3 = DM(116, I5);
.GLOBAL wr_ulig_MIX_265.;
wr_ulig_MIX_265.:
      F1 = DM(I4, M6);
      F8 = F1 * F5, F0 = DM(I1, M6);
      F0 = F0 * F4;
      F8 = F8 - F0;
      F8 = F8 * F3;
      F0 = F0 + F8;
      F0 = F0 * F6;
      R7 = R7 - 1, DM(I2, M6) = F0;
      IF NE JUMP 0x823cb1;                   // -> wr_ulig_MIX_265.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_ADD_264.;
wr_ulig_ADD_264.:
      F1 = DM(I4, M6);
      F8 = F1 * F5, F0 = DM(I1, M6);
      F0 = F0 * F4;
      F0 = F0 + F8;
      F0 = F0 + F12;
      F0 = F0 * F6;
      R7 = R7 - 1, DM(I2, M6) = F0;
      IF NE JUMP 0x823cc3;                   // -> wr_ulig_ADD_264.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_MULT_263.;
wr_ulig_MULT_263.:
      R0 = DM(-25, I5);
      R0 = PASS R0;
      F9 = DM(1, I0);
      IF EQ JUMP 0x823cef;                   // -> wr_ulig_MULT1_266.
.GLOBAL wr_ulig_MULTB_267.;
wr_ulig_MULTB_267.:
      F1 = DM(I4, M6);
      F8 = F1 * F5, F0 = DM(I1, M6);
      F1 = F0 * F4, F9 = F8 + F12;
      F0 = F1 * F9;
      F0 = F0 * F6;
      R7 = R7 - 1, DM(I2, M6) = F0;
      IF NE JUMP 0x823cdc;                   // -> wr_ulig_MULTB_267.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_MULT1_266.;
wr_ulig_MULT1_266.:
      F9 = F9 + F12, F0 = DM(I1, M6);
.GLOBAL wr_ulig_MULTA_268.;
wr_ulig_MULTA_268.:
      F0 = F0 * F4;
      F0 = F0 * F9;
      F8 = F0 * F6, F0 = DM(I1, M6);
      R7 = R7 - 1, DM(I2, M6) = F8;
      IF NE JUMP 0x823cf2;                   // -> wr_ulig_MULTA_268.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_FOLD_94.;
wr_ulig_FOLD_94.:
      R0 = DM(116, I5);
      R1 = 0x41700000;                  // 15.0
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      DM(0, I5) = R0;
      R0 = DM(117, I5);
      R1 = 0x3ffe0000;                  // 1.984375
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(100, I5) = R0;
      I0 = -0x6efffe7c;
      I1 = DM(85, I5);
      I4 = DM(121, I5);
      I2 = DM(119, I5);
      I3 = DM(78, I5);
      F4 = DM(18, I5);
      F5 = DM(0, I5);
      F6 = DM(100, I5);
      F3 = DM(19, I5);
      R2 = DM(-25, I5);
      F11 = DM(1, I0);
      F10 = DM(4, I0);
      R7 = 0x20;
.GLOBAL wr_ulig_FOLDL_269.;
wr_ulig_FOLDL_269.:
      R2 = PASS R2, F0 = DM(I1, M6);
      F0 = F0 * F4;
      F0 = F0 * F5;
      IF EQ JUMP 0x823d49;                   // -> wr_ulig_FOLD1_270.
      F1 = DM(I4, M6);
      F1 = F1 * F3;
      F1 = F11 + F1;
      F0 = F0 * F1;
.GLOBAL wr_ulig_FOLD1_270.;
wr_ulig_FOLD1_270.:
      F0 = F0 + F6;
      F15 = F0 * F10;
      F12 = DM(2, I0);
      F14 = F15 + F12, F12 = DM(0, I0);
      R13 = TRUNC F14;
      F13 = FLOAT R13 BY R12, F12 = DM(1, I0);
      COMP(F14, F13);
      IF LT F13 = F13 - F12;
      F15 = F15 - F13;
      F12 = DM(4, I0);
      COMP(F15, F12), F12 = DM(2, I0);
      IF GT F15 = F12 - F15;
      F12 = DM(5, I0);
      COMP(F15, F12), F12 = DM(6, I0);
      IF LT F15 = F12 - F15;
      F12 = DM(9, I0);
      F15 = F15 * F12, F13 = DM(24, I0);
      F14 = F15 * F15, F12 = DM(23, I0);
      F13 = F13 * F14;
      F13 = F13 + F12, F12 = DM(22, I0);
      F13 = F13 * F14;
      F13 = F13 + F12, F12 = DM(21, I0);
      F13 = F13 * F14;
      F13 = F13 + F12, F12 = DM(20, I0);
      F13 = F13 * F14;
      F13 = F13 + F12;
      F14 = F15 * F14;
      F14 = F14 * F13;
      F15 = F15 + F14;
      R7 = R7 - 1, DM(I2, M6) = F15;
      IF NE JUMP 0x823d3c;                   // -> wr_ulig_FOLDL_269.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_LOGIC_95.;
wr_ulig_LOGIC_95.:
      R0 = DM(117, I5);
      R1 = 0x3ffe0000;                  // 1.984375
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(96, I5) = R0;
      R0 = DM(116, I5);
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      DM(100, I5) = R0;
      I0 = -0x6efffe7c;
      I1 = DM(85, I5);
      I4 = DM(121, I5);
      I2 = DM(119, I5);
      I3 = DM(78, I5);
      F4 = DM(18, I5);
      F5 = DM(19, I5);
      F12 = DM(96, I5);
      F9 = DM(116, I5);
      F10 = DM(100, I5);
      R0 = DM(106, I5);
      R7 = 0x20;
      R1 = 0xf;
      COMP(R0, R1);
      IF EQ JUMP 0x823df3;                   // -> wr_ulig_COMPK_271.
      R1 = 0x12;
      COMP(R0, R1);
      IF NE JUMP 0x823e08;                   // -> wr_ulig_FLIP_272.
.GLOBAL wr_ulig_XOR_273.;
wr_ulig_XOR_273.:
      F1 = DM(I4, M6);
      F8 = F1 * F5, F0 = DM(I1, M6);
      F0 = F0 * F4;
      R1 = 0x0;
      R2 = 0x1;
      COMP(F0, F12);
      IF GT R1 = PASS R2;
      COMP(F8, F12);
      IF GT R1 = R1 XOR R2;
      F11 = PASS F10;
      R1 = PASS R1;
      IF NE F11 = PASS F9;
      R7 = R7 - 1, DM(I2, M6) = F11;
      IF NE JUMP 0x823dd3;                   // -> wr_ulig_XOR_273.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_COMPK_271.;
wr_ulig_COMPK_271.:
      F1 = DM(I4, M6);
      F8 = F1 * F5, F0 = DM(I1, M6);
      F0 = F0 * F4;
      F8 = F8 + F12;
      F11 = PASS F9;
      COMP(F0, F8);
      IF LE F11 = PASS F10;
      R7 = R7 - 1, DM(I2, M6) = F11;
      IF NE JUMP 0x823df3;                   // -> wr_ulig_COMPK_271.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_FLIP_272.;
wr_ulig_FLIP_272.:
      R3 = DM(2, I3);
      F2 = DM(3, I3);
      F6 = DM(4, I3);
      R14 = 0x1;
.GLOBAL wr_ulig_FLIPL_274.;
wr_ulig_FLIPL_274.:
      F1 = DM(I4, M6);
      F8 = F1 * F5, F0 = DM(I1, M6);
      F0 = F0 * F4;
      COMP(F0, F12);
      IF LE JUMP 0x823e1e;                   // -> wr_ulig_FLIPN_275.
      COMP(F2, F12);
      IF GT JUMP 0x823e1e;                   // -> wr_ulig_FLIPN_275.
      R3 = R3 XOR R14;
.GLOBAL wr_ulig_FLIPN_275.;
wr_ulig_FLIPN_275.:
      F2 = PASS F0;
      R1 = DM(-25, I5);
      R1 = PASS R1;
      IF EQ JUMP 0x823e32;                   // -> wr_ulig_FLIPO_276.
      COMP(F8, F12);
      IF LE JUMP 0x823e30;                   // -> wr_ulig_FLIPM_277.
      COMP(F6, F12);
      IF GT JUMP 0x823e30;                   // -> wr_ulig_FLIPM_277.
      R3 = 0x0;
.GLOBAL wr_ulig_FLIPM_277.;
wr_ulig_FLIPM_277.:
      F6 = PASS F8;
.GLOBAL wr_ulig_FLIPO_276.;
wr_ulig_FLIPO_276.:
      F11 = PASS F10;
      COMP(R3, R14);
      IF EQ F11 = PASS F9;
      R7 = R7 - 1, DM(I2, M6) = F11;
      IF NE JUMP 0x823e10;                   // -> wr_ulig_FLIPL_274.
      DM(2, I3) = R3;
      DM(3, I3) = F2;
      DM(4, I3) = F6;
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_HOLD_97.;
wr_ulig_HOLD_97.:
      R0 = 0x3f800000;                  // 1.0
      DM(22, I5) = R0;
      R0 = DM(117, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x823e99;                   // -> wr_ulig_else_278.
      R0 = DM(117, I5);
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      F0 = F0 * F1;
      R1 = 0x41600000;                  // 14.0
      F0 = F0 * F1;
      I12 = 0x823e64;                        // return address - 1: wr_ulig_ret_279. - 1
      JUMP 0x8247f4;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_279.;
wr_ulig_ret_279.:
      R1 = 0x3a03126f;                  // 0.0005000000237487257
      F0 = F1 * F0;
      DM(115, I5) = R0;
      R1 = 0x3727c5ac;                  // 9.999999747378752e-06
      COMP(F0, F1);
      IF GT JUMP 0x823e7a;                   // -> wr_ulig_else_280.
      R0 = 0x3727c5ac;                  // 9.999999747378752e-06
      DM(115, I5) = R0;
.GLOBAL wr_ulig_else_280.;
wr_ulig_else_280.:
      R0 = DM(115, I5);
      I12 = 0x823e82;                        // return address - 1: wr_ulig_ret_281. - 1
      JUMP 0x824899;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_281.;
wr_ulig_ret_281.:
      R1 = -0x48513cc2;                 // -2.0833333110203966e-05
      F0 = F1 * F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x823e91;                        // return address - 1: wr_ulig_ret_282. - 1
      JUMP 0x8247f4;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_282.;
wr_ulig_ret_282.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(22, I5) = R0;
.GLOBAL wr_ulig_else_278.;
wr_ulig_else_278.:
      R0 = DM(116, I5);
      R1 = 0x41f00000;                  // 30.0
      F0 = F0 * F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F1 + F0;
      DM(99, I5) = R0;
      I12 = 0x823ead;                        // return address - 1: wr_ulig_ret_283. - 1
      JUMP 0x824899;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_283.;
wr_ulig_ret_283.:
      DM(100, I5) = R0;
      I0 = -0x6efffe7c;
      I1 = DM(85, I5);
      I4 = DM(121, I5);
      I2 = DM(119, I5);
      I3 = DM(78, I5);
      F8 = DM(1, I3);
      F9 = DM(7, I3);
      F6 = DM(22, I5);
      F4 = DM(18, I5);
      F5 = DM(19, I5);
      F2 = DM(4, I3);
      R3 = DM(-25, I5);
      R7 = 0x20;
      R3 = PASS R3;
      IF NE JUMP 0x823edd;                   // -> wr_ulig_HOLDL_284.
      R1 = -0x6efffb98;
      I4 = R1;
      F5 = DM(1, I0);
      F2 = DM(0, I0);
.GLOBAL wr_ulig_HOLDL_284.;
wr_ulig_HOLDL_284.:
      F1 = DM(I4, M6);
      F1 = F1 * F5, F0 = DM(I1, M6);
      F1 = PASS F1;
      IF LE JUMP 0x823eeb;                   // -> wr_ulig_HOLDN_285.
      F2 = PASS F2;
      IF LE JUMP 0x823f04;                   // -> wr_ulig_TAKE_286.
.GLOBAL wr_ulig_HOLDN_285.;
wr_ulig_HOLDN_285.:
      F2 = PASS F1;
      F10 = F9 - F8;
      F10 = F10 * F6;
      F8 = F8 + F10;
      R7 = R7 - 1, DM(I2, M6) = F8;
      IF NE JUMP 0x823edd;                   // -> wr_ulig_HOLDL_284.
      DM(1, I3) = F8;
      DM(7, I3) = F9;
      R3 = PASS R3;
      IF EQ JUMP 0x824672;                   // -> wr_ulig_NEXT_67.
      DM(4, I3) = F2;
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_TAKE_286.;
wr_ulig_TAKE_286.:
      F9 = F0 * F4;
      F10 = DM(116, I5);
      F10 = PASS F10;
      IF LE JUMP 0x823eeb;                   // -> wr_ulig_HOLDN_285.
      F12 = DM(2, I0);
      F9 = F9 * F12;
      F9 = F9 + F12;
      F10 = DM(99, I5);
      F9 = F9 * F10;
      F9 = F9 + F12;
      R13 = TRUNC F9;
      R14 = 0x0;
      F14 = FLOAT R13 BY R14;
      F13 = DM(1, I0);
      COMP(F9, F14);
      IF LT F14 = F14 - F13;
      F10 = DM(100, I5);
      F9 = F14 * F10;
      F9 = F9 + F9;
      F9 = F9 - F13;
      JUMP 0x823eeb;                         // -> wr_ulig_HOLDN_285.
.GLOBAL wr_ulig_MODES_100.;
wr_ulig_MODES_100.:
      I4 = DM(121, I5);
      F0 = DM(0, I4);
      DM(99, I5) = F0;
      R0 = R0 - R0;                     // 0.0
      DM(-6, I5) = R0;
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x823f46;                   // -> wr_ulig_else_287.
      R0 = DM(99, I5);
      R1 = DM(19, I5);
      F0 = F0 * F1;
      DM(-6, I5) = R0;
.GLOBAL wr_ulig_else_287.;
wr_ulig_else_287.:
      R0 = DM(-6, I5);
      I12 = 0x823f4d;                        // return address - 1: wr_ulig_ret_288. - 1
      JUMP 0x8247f4;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_288.;
wr_ulig_ret_288.:
      R1 = DM(13, I5);
      F0 = F1 * F0;
      DM(-27, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(117, I5);
      F0 = F0 - F1;
      DM(-5, I5) = R0;
      R0 = DM(116, I5);
      R1 = 0x41400000;                  // 12.0
      F0 = F0 * F1;
      I12 = 0x823f69;                        // return address - 1: wr_ulig_ret_289. - 1
      JUMP 0x8247f4;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_289.;
wr_ulig_ret_289.:
      R1 = 0x3b03126f;                  // 0.0020000000949949026
      F0 = F1 * F0;
      DM(-33, I5) = R0;
      R0 = DM(-5, I5);
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x3f99999a;                  // 1.2000000476837158
      F0 = F0 * F1;
      DM(99, I5) = R0;
      R0 = DM(-5, I5);
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x3fc00000;                  // 1.5
      F0 = F0 * F1;
      DM(100, I5) = R0;
      I0 = -0x6efffe7c;
      I1 = DM(85, I5);
      I4 = DM(121, I5);
      I2 = DM(119, I5);
      I3 = DM(78, I5);
      F4 = DM(18, I5);
      R0 = DM(106, I5);
      R7 = 0x20;
      R1 = -0x6efffc98;
      I4 = R1;
      R1 = 0x0;
.GLOBAL wr_ulig_MODEA_290.;
wr_ulig_MODEA_290.:
      F0 = DM(I1, M6);
      F0 = F0 * F4;
      DM(I4, M6) = F0;
      R7 = R7 - 1;
      IF NE JUMP 0x823fa8;                   // -> wr_ulig_MODEA_290.
      R7 = 0x20;
.GLOBAL wr_ulig_MODEZ_291.;
wr_ulig_MODEZ_291.:
      DM(I4, M6) = R1;
      R7 = R7 - 1;
      IF NE JUMP 0x823fb1;                   // -> wr_ulig_MODEZ_291.
      R1 = -0x6efffa98;
      I4 = R1;
      R0 = DM(106, I5);
      R1 = 0x1b;
      COMP(R0, R1);
      IF EQ JUMP 0x82402b;                   // -> wr_ulig_BAR_292.
.GLOBAL wr_ulig_SKIN_293.;
wr_ulig_SKIN_293.:
      R8 = 0x3f800000;
      R9 = 0x0;
      R10 = 0x0;
      R0 = 0x823fd2;                         // return address - 1: wr_ulig_SKIN0_294. - 1
      DM(8, I5) = R0;
      JUMP 0x824092;                         // -> wr_ulig_MODEC_295.
.GLOBAL wr_ulig_SKIN0_294.;
wr_ulig_SKIN0_294.:
      R8 = 0x3fcc0831;
      R9 = 0x3f2c32e6;
      R10 = 0x3f800000;
      R0 = 0x823fe3;                         // return address - 1: wr_ulig_SKIN1_296. - 1
      DM(8, I5) = R0;
      JUMP 0x824092;                         // -> wr_ulig_MODEC_295.
.GLOBAL wr_ulig_SKIN1_296.;
wr_ulig_SKIN1_296.:
      R8 = 0x4008b439;
      R9 = 0x3f8c2611;
      R10 = 0x3fcae00d;
      R0 = 0x823ff4;                         // return address - 1: wr_ulig_SKIN2_297. - 1
      DM(8, I5) = R0;
      JUMP 0x824092;                         // -> wr_ulig_MODEC_295.
.GLOBAL wr_ulig_SKIN2_297.;
wr_ulig_SKIN2_297.:
      R8 = 0x4012f1aa;
      R9 = 0x3f997cda;
      R10 = 0x40000000;
      R0 = 0x824005;                         // return address - 1: wr_ulig_SKIN3_298. - 1
      DM(8, I5) = R0;
      JUMP 0x824092;                         // -> wr_ulig_MODEC_295.
.GLOBAL wr_ulig_SKIN3_298.;
wr_ulig_SKIN3_298.:
      R8 = 0x4029cac1;
      R9 = 0x3fb42d0c;
      R10 = 0x40149a78;
      R0 = 0x824016;                         // return address - 1: wr_ulig_SKIN4_299. - 1
      DM(8, I5) = R0;
      JUMP 0x824092;                         // -> wr_ulig_MODEC_295.
.GLOBAL wr_ulig_SKIN4_299.;
wr_ulig_SKIN4_299.:
      R8 = 0x403ac083;
      R9 = 0x3fc5c1e7;
      R10 = 0x40257007;
      R0 = 0x824027;                         // return address - 1: wr_ulig_SKIN5_300. - 1
      DM(8, I5) = R0;
      JUMP 0x824092;                         // -> wr_ulig_MODEC_295.
.GLOBAL wr_ulig_SKIN5_300.;
wr_ulig_SKIN5_300.:
      JUMP 0x824226;                         // -> wr_ulig_MODER_301.
.GLOBAL wr_ulig_BAR_292.;
wr_ulig_BAR_292.:
      R8 = 0x3f800000;
      R9 = 0x0;
      R10 = 0x0;
      R0 = 0x824039;                         // return address - 1: wr_ulig_BAR0_302. - 1
      DM(8, I5) = R0;
      JUMP 0x824092;                         // -> wr_ulig_MODEC_295.
.GLOBAL wr_ulig_BAR0_302.;
wr_ulig_BAR0_302.:
      R8 = 0x4030624e;
      R9 = 0x3fbb35b0;
      R10 = 0x3f800000;
      R0 = 0x82404a;                         // return address - 1: wr_ulig_BAR1_303. - 1
      DM(8, I5) = R0;
      JUMP 0x824092;                         // -> wr_ulig_MODEC_295.
.GLOBAL wr_ulig_BAR1_303.;
wr_ulig_BAR1_303.:
      R8 = 0x40aced91;
      R9 = 0x401bc71c;
      R10 = 0x3fcae00d;
      R0 = 0x82405b;                         // return address - 1: wr_ulig_BAR2_304. - 1
      DM(8, I5) = R0;
      JUMP 0x824092;                         // -> wr_ulig_MODEC_295.
.GLOBAL wr_ulig_BAR2_304.;
wr_ulig_BAR2_304.:
      R8 = 0x410eed91;
      R9 = 0x404a2f6e;
      R10 = 0x40000000;
      R0 = 0x82406c;                         // return address - 1: wr_ulig_BAR3_305. - 1
      DM(8, I5) = R0;
      JUMP 0x824092;                         // -> wr_ulig_MODEC_295.
.GLOBAL wr_ulig_BAR3_305.;
wr_ulig_BAR3_305.:
      R8 = 0x41558106;
      R9 = 0x406f3d59;
      R10 = 0x40149a78;
      R0 = 0x82407d;                         // return address - 1: wr_ulig_BAR4_306. - 1
      DM(8, I5) = R0;
      JUMP 0x824092;                         // -> wr_ulig_MODEC_295.
.GLOBAL wr_ulig_BAR4_306.;
wr_ulig_BAR4_306.:
      R8 = 0x41951aa0;
      R9 = 0x40870bad;
      R10 = 0x40257007;
      R0 = 0x82408e;                         // return address - 1: wr_ulig_BAR5_307. - 1
      DM(8, I5) = R0;
      JUMP 0x824092;                         // -> wr_ulig_MODEC_295.
.GLOBAL wr_ulig_BAR5_307.;
wr_ulig_BAR5_307.:
      JUMP 0x824226;                         // -> wr_ulig_MODER_301.
.GLOBAL wr_ulig_MODEC_295.;
wr_ulig_MODEC_295.:
      DM(-4, I5) = F8;
      DM(23, I5) = F10;
      F15 = DM(99, I5);
      F15 = F15 * F9;
      F12 = DM(7, I0);
      COMP(F15, F12), F12 = DM(8, I0);
      IF LT JUMP 0x824217;                   // -> wr_ulig_XUM1_308.
      F15 = MIN(F15, F12);
      R13 = TRUNC F15, F12 = DM(0, I0);
      F14 = FLOAT R13 BY R12, F12 = DM(1, I0);
      COMP(F15, F14);
      IF LT F14 = F14 - F12;
      IF LT R13 = R13 - 1;
      F15 = F15 - F14, F14 = DM(19, I0);
      F14 = F14 * F15, F12 = DM(18, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(17, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(16, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(15, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(14, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(13, I0);
      F14 = F14 + F12;
      R12 = 0x7f;
      R13 = R13 + R12;
      R13 = LSHIFT R13 BY 23;
      F15 = F14 * F13;
.GLOBAL wr_ulig_XDM1_309.;
wr_ulig_XDM1_309.:
      F12 = DM(-33, I5);
      F11 = F12 * F15;
      R9 = 0x7ef311c7;
      R9 = R9 - R11;
      F12 = DM(3, I0);
      F13 = F11 * F9;
      F13 = F12 - F13;
      F9 = F9 * F13;
      F13 = F11 * F9;
      F13 = F12 - F13;
      F9 = F9 * F13;
      F13 = F11 * F9;
      F13 = F12 - F13;
      F9 = F9 * F13;
      R12 = -0x3f22f34d;
      R13 = 0x37aec33e;
      F12 = F12 * F13;
      F15 = F12 * F9;
      R12 = 0x3fb8aa3b;
      F15 = F15 * F12;
      F12 = DM(7, I0);
      COMP(F15, F12), F12 = DM(8, I0);
      IF LT JUMP 0x82421c;                   // -> wr_ulig_XUM2_310.
      F15 = MIN(F15, F12);
      R13 = TRUNC F15, F12 = DM(0, I0);
      F14 = FLOAT R13 BY R12, F12 = DM(1, I0);
      COMP(F15, F14);
      IF LT F14 = F14 - F12;
      IF LT R13 = R13 - 1;
      F15 = F15 - F14, F14 = DM(19, I0);
      F14 = F14 * F15, F12 = DM(18, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(17, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(16, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(15, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(14, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(13, I0);
      F14 = F14 + F12;
      R12 = 0x7f;
      R13 = R13 + R12;
      R13 = LSHIFT R13 BY 23;
      F15 = F14 * F13;
.GLOBAL wr_ulig_XDM2_311.;
wr_ulig_XDM2_311.:
      F11 = PASS F15;
      F15 = DM(100, I5);
      F10 = DM(23, I5);
      F15 = F15 * F10;
      F12 = DM(7, I0);
      COMP(F15, F12), F12 = DM(8, I0);
      IF LT JUMP 0x824221;                   // -> wr_ulig_XUM3_312.
      F15 = MIN(F15, F12);
      R13 = TRUNC F15, F12 = DM(0, I0);
      F14 = FLOAT R13 BY R12, F12 = DM(1, I0);
      COMP(F15, F14);
      IF LT F14 = F14 - F12;
      IF LT R13 = R13 - 1;
      F15 = F15 - F14, F14 = DM(19, I0);
      F14 = F14 * F15, F12 = DM(18, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(17, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(16, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(15, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(14, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(13, I0);
      F14 = F14 + F12;
      R12 = 0x7f;
      R13 = R13 + R12;
      R13 = LSHIFT R13 BY 23;
      F15 = F14 * F13;
.GLOBAL wr_ulig_XDM3_313.;
wr_ulig_XDM3_313.:
      F12 = DM(2, I0);
      F10 = F15 * F12;
      F8 = DM(-4, I5);
      F9 = DM(-27, I5);
      F8 = F9 * F8;
      R12 = 0x37aec33e;
      F8 = F8 * F12;
      R12 = 0x3ee66666;
      COMP(F8, F12);
      IF GT JUMP 0x82420e;                   // -> wr_ulig_MODE0_314.
      F8 = PASS F8;
      IF LE JUMP 0x82420e;                   // -> wr_ulig_MODE0_314.
      F12 = DM(4, I0);
      F15 = F8 + F12;
      F12 = DM(2, I0);
      F14 = F15 + F12, F12 = DM(1, I0);
      COMP(F14, F12);
      IF GE F15 = F15 - F12;
      F12 = DM(4, I0);
      COMP(F15, F12), F12 = DM(2, I0);
      IF GT F15 = F12 - F15;
      F12 = DM(5, I0);
      COMP(F15, F12), F12 = DM(6, I0);
      IF LT F15 = F12 - F15;
      F12 = DM(9, I0);
      F15 = F15 * F12, F13 = DM(24, I0);
      F14 = F15 * F15, F12 = DM(23, I0);
      F13 = F13 * F14;
      F13 = F13 + F12, F12 = DM(22, I0);
      F13 = F13 * F14;
      F13 = F13 + F12, F12 = DM(21, I0);
      F13 = F13 * F14;
      F13 = F13 + F12, F12 = DM(20, I0);
      F13 = F13 * F14;
      F13 = F13 + F12;
      F14 = F15 * F14;
      F14 = F14 * F13;
      F15 = F15 + F14;
      F9 = F11 + F11;
      F9 = F9 * F15;
      DM(I4, M6) = F9;
      F9 = F11 * F11;
      F12 = DM(0, I0);
      F9 = F12 - F9;
      DM(I4, M6) = F9;
      F15 = PASS F8;
      F12 = DM(2, I0);
      F14 = F15 + F12, F12 = DM(1, I0);
      COMP(F14, F12);
      IF GE F15 = F15 - F12;
      F12 = DM(4, I0);
      COMP(F15, F12), F12 = DM(2, I0);
      IF GT F15 = F12 - F15;
      F12 = DM(5, I0);
      COMP(F15, F12), F12 = DM(6, I0);
      IF LT F15 = F12 - F15;
      F12 = DM(9, I0);
      F15 = F15 * F12, F13 = DM(24, I0);
      F14 = F15 * F15, F12 = DM(23, I0);
      F13 = F13 * F14;
      F13 = F13 + F12, F12 = DM(22, I0);
      F13 = F13 * F14;
      F13 = F13 + F12, F12 = DM(21, I0);
      F13 = F13 * F14;
      F13 = F13 + F12, F12 = DM(20, I0);
      F13 = F13 * F14;
      F13 = F13 + F12;
      F14 = F15 * F14;
      F14 = F14 * F13;
      F15 = F15 + F14;
      F9 = F15 * F10;
      DM(I4, M6) = F9;
      I12 = DM(8, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_MODE0_314.;
wr_ulig_MODE0_314.:
      R9 = 0x0;
      DM(I4, M6) = R9;
      DM(I4, M6) = R9;
      DM(I4, M6) = R9;
      I12 = DM(8, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_XUM1_308.;
wr_ulig_XUM1_308.:
      R15 = 0x0;
      JUMP 0x8240d4;                         // -> wr_ulig_XDM1_309.
.GLOBAL wr_ulig_XUM2_310.;
wr_ulig_XUM2_310.:
      R15 = 0x0;
      JUMP 0x824134;                         // -> wr_ulig_XDM2_311.
.GLOBAL wr_ulig_XUM3_312.;
wr_ulig_XUM3_312.:
      R15 = 0x0;
      JUMP 0x824176;                         // -> wr_ulig_XDM3_313.
.GLOBAL wr_ulig_MODER_301.;
wr_ulig_MODER_301.:
      R1 = -0x6efffa98;
      I4 = R1;
      R10 = 0x6;
.GLOBAL wr_ulig_MODEM_315.;
wr_ulig_MODEM_315.:
      R1 = -0x6efffc98;
      I1 = R1;
      R1 = -0x6efffc18;
      I2 = R1;
      F2 = DM(10, I3);
      F3 = DM(11, I3);
      F4 = DM(I4, M6);
      F5 = DM(I4, M6);
      F6 = DM(I4, M6);
      R7 = 0x10;
.GLOBAL wr_ulig_MODEL_316.;
wr_ulig_MODEL_316.:
      F8 = F2 * F4, F11 = DM(0, I2);
      F12 = F3 * F5, F0 = DM(I1, M6);
      F13 = F0 * F6, F8 = F8 + F12;
      F3 = F8 + F13;
      F11 = F11 + F3;
      DM(I2, M6) = F11;
      F8 = F3 * F4, F11 = DM(0, I2);
      F12 = F2 * F5, F0 = DM(I1, M6);
      F13 = F0 * F6, F8 = F8 + F12;
      F2 = F8 + F13;
      F11 = F11 + F2;
      R7 = R7 - 1, DM(I2, M6) = F11;
      IF NE JUMP 0x824240;                   // -> wr_ulig_MODEL_316.
      DM(10, I3) = F2;
      DM(11, I3) = F3;
      R0 = 0x8;
      R9 = DM(78, I5);
      R9 = R9 + R0;
      DM(78, I5) = R9;
      I3 = R9;
      R10 = R10 - 1;
      IF NE JUMP 0x82422d;                   // -> wr_ulig_MODEM_315.
      R1 = -0x6efffc18;
      I1 = R1;
      I2 = DM(119, I5);
      R7 = 0x20;
      R12 = 0x41800000;
      R3 = 0x0;
.GLOBAL wr_ulig_MODEO_317.;
wr_ulig_MODEO_317.:
      F0 = DM(I1, M6);
      F1 = ABS F0;
      COMP(F1, F12);
      IF GE R3 = PASS R7;
      R7 = R7 - 1, DM(I2, M6) = F0;
      IF NE JUMP 0x824281;                   // -> wr_ulig_MODEO_317.
      R3 = PASS R3;
      IF EQ JUMP 0x824672;                   // -> wr_ulig_NEXT_67.
      R9 = DM(78, I5);
      R0 = 0x8;
      R9 = R9 - R0;
      I4 = R9;
      R0 = 0x0;
      R7 = 0xc;
.GLOBAL wr_ulig_MODEQ_318.;
wr_ulig_MODEQ_318.:
      DM(I4, M6) = R0;
      R7 = R7 - 1;
      IF NE JUMP 0x82429e;                   // -> wr_ulig_MODEQ_318.
      I2 = DM(119, I5);
      R7 = 0x20;
.GLOBAL wr_ulig_MODEY_319.;
wr_ulig_MODEY_319.:
      R7 = R7 - 1, DM(I2, M6) = R0;
      IF NE JUMP 0x8242a8;                   // -> wr_ulig_MODEY_319.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_SATK_101.;
wr_ulig_SATK_101.:
      R0 = DM(116, I5);
      R1 = 0x41700000;                  // 15.0
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      DM(0, I5) = R0;
      R0 = DM(117, I5);
      R1 = 0x3ffe0000;                  // 1.984375
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(100, I5) = R0;
      I0 = -0x6efffe7c;
      I1 = DM(85, I5);
      I4 = DM(121, I5);
      I2 = DM(119, I5);
      I3 = DM(78, I5);
      F3 = DM(18, I5);
      F4 = DM(0, I5);
      R7 = 0x20;
      DM(-13, I5) = R7;
      R14 = 0x40400000;
      R7 = 0x41d80000;
      R5 = 0x41100000;
      R6 = 0x40000000;
      R11 = 0x7ef311c7;
.GLOBAL wr_ulig_SATL_320.;
wr_ulig_SATL_320.:
      R1 = DM(-25, I5);
      R1 = PASS R1, F0 = DM(I1, M6);
      F0 = F0 * F3;
      F0 = F0 * F4;
      IF NE JUMP 0x824342;                   // -> wr_ulig_SATB_321.
.GLOBAL wr_ulig_SATN_322.;
wr_ulig_SATN_322.:
      F12 = DM(100, I5);
      F0 = F0 + F12;
      R12 = 0x3f4ccccd;
      F0 = F0 * F12;
      F8 = ABS F0;
      COMP(F8, F14);
      IF GT JUMP 0x824334;                   // -> wr_ulig_FTSK_323.
      F1 = F0 * F0;
      F8 = F7 + F1;
      F12 = F1 * F5;
      F12 = F7 + F12;
      F8 = F0 * F8;
      R1 = R11 - R12;
      F13 = F12 * F1;
      F13 = F6 - F13;
      F1 = F1 * F13;
      F13 = F12 * F1;
      F13 = F6 - F13;
      F1 = F1 * F13;
      F13 = F12 * F1;
      F13 = F6 - F13;
      F1 = F1 * F13;
      F0 = F8 * F1;
.GLOBAL wr_ulig_SDSK_324.;
wr_ulig_SDSK_324.:
      DM(I2, M6) = F0;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x8242f3;                   // -> wr_ulig_SATL_320.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_FTSK_323.;
wr_ulig_FTSK_323.:
      F0 = PASS F0;
      R0 = 0x3f800000;
      R1 = -0x40800000;
      IF LT F0 = PASS F1;
      JUMP 0x824328;                         // -> wr_ulig_SDSK_324.
.GLOBAL wr_ulig_SATB_321.;
wr_ulig_SATB_321.:
      F15 = DM(I4, M6);
      F12 = DM(19, I5);
      F15 = F15 * F12;
      F12 = DM(3, I0);
      F15 = F15 * F12;
      F12 = DM(7, I0);
      COMP(F15, F12), F12 = DM(8, I0);
      IF LT JUMP 0x82438a;                   // -> wr_ulig_XUSB_325.
      F15 = MIN(F15, F12);
      R13 = TRUNC F15, F12 = DM(0, I0);
      F14 = FLOAT R13 BY R12, F12 = DM(1, I0);
      COMP(F15, F14);
      IF LT F14 = F14 - F12;
      IF LT R13 = R13 - 1;
      F15 = F15 - F14, F14 = DM(19, I0);
      F14 = F14 * F15, F12 = DM(18, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(17, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(16, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(15, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(14, I0);
      F14 = F14 + F12;
      F14 = F14 * F15, F12 = DM(13, I0);
      F14 = F14 + F12;
      R12 = 0x7f;
      R13 = R13 + R12;
      R13 = LSHIFT R13 BY 23;
      F15 = F14 * F13;
.GLOBAL wr_ulig_XDSB_326.;
wr_ulig_XDSB_326.:
      F0 = F0 * F15;
      R14 = 0x40400000;
      JUMP 0x8242fd;                         // -> wr_ulig_SATN_322.
.GLOBAL wr_ulig_XUSB_325.;
wr_ulig_XUSB_325.:
      R15 = 0x0;
      JUMP 0x824383;                         // -> wr_ulig_XDSB_326.
.GLOBAL wr_ulig_RUNGLER_103.;
wr_ulig_RUNGLER_103.:
      R0 = DM(117, I5);
      R1 = 0x42fe0000;                  // 127.0
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      R0 = TRUNC F0;
      R12 = R12 - R12;                  // 0
      R0 = MAX(R0, R12);
      R12 = 0x5;
      R0 = MIN(R0, R12);
      DM(-6, I5) = R0;
      I0 = -0x6efffe7c;
      I1 = DM(85, I5);
      I4 = DM(121, I5);
      I2 = DM(119, I5);
      I3 = DM(78, I5);
      R5 = DM(2, I3);
      F2 = DM(3, I3);
      F4 = DM(18, I5);
      F3 = DM(19, I5);
      R6 = DM(-6, I5);
      R8 = DM(-31, I5);
      R7 = 0x20;
      R13 = -0x1;
      R8 = PASS R8;
      IF NE JUMP 0x8243d1;                   // -> wr_ulig_RUNGO_327.
      R1 = -0x6efffb98;
      I1 = R1;
      F4 = DM(1, I0);
      F2 = DM(0, I0);
.GLOBAL wr_ulig_RUNGO_327.;
wr_ulig_RUNGO_327.:
      R12 = PASS R6;
      R12 = R12 XOR R13;
      R12 = R12 + 1;
      R0 = LSHIFT R5 BY R12;
      R1 = 0x7;
      R0 = R0 AND R1;
      R12 = 0x0;
      F9 = FLOAT R0 BY R12;
      R12 = 0x3e924925;
      F9 = F9 * F12;
      R12 = 0x3f800000;
      F9 = F9 - F12;
.GLOBAL wr_ulig_RUNGL_328.;
wr_ulig_RUNGL_328.:
      F0 = DM(I1, M6);
      F0 = F0 * F4;
      F1 = DM(I4, M6);
      F0 = PASS F0;
      IF LE JUMP 0x8243f2;                   // -> wr_ulig_RUNGN_329.
      F2 = PASS F2;
      IF LE JUMP 0x824405;                   // -> wr_ulig_RUNGS_330.
.GLOBAL wr_ulig_RUNGN_329.;
wr_ulig_RUNGN_329.:
      F2 = PASS F0;
      R7 = R7 - 1, DM(I2, M6) = F9;
      IF NE JUMP 0x8243e5;                   // -> wr_ulig_RUNGL_328.
      DM(2, I3) = R5;
      R8 = PASS R8;
      IF EQ JUMP 0x824672;                   // -> wr_ulig_NEXT_67.
      DM(3, I3) = F2;
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_RUNGS_330.;
wr_ulig_RUNGS_330.:
      R12 = R6 XOR R13;
      R12 = R12 - 1;
      R10 = LSHIFT R5 BY R12;
      R11 = 0x1;
      R10 = R10 AND R11;
      R0 = DM(-25, I5);
      R0 = PASS R0;
      I0 = DM(111, I5);
      R0 = 0x0;
      IF EQ JUMP 0x824421;                   // -> wr_ulig_RUNGR_331.
      F1 = F1 * F3;
      F1 = PASS F1;
      IF GT R0 = PASS R11;
      JUMP 0x82443f;                         // -> wr_ulig_RUNGD_332.
.GLOBAL wr_ulig_RUNGR_331.;
wr_ulig_RUNGR_331.:
      R15 = DM(5, I0);
      R14 = LSHIFT R15 BY 13;
      R15 = R15 XOR R14;
      R14 = LSHIFT R15 BY -17;
      R15 = R15 XOR R14;
      R14 = LSHIFT R15 BY 5;
      R15 = R15 XOR R14;
      DM(5, I0) = R15;
      R15 = LSHIFT R15 BY -8;
      R12 = -0x18;
      F15 = FLOAT R15 BY R12;
      R12 = 0x3f000000;
      COMP(F15, F12);
      IF LT R0 = PASS R11;
.GLOBAL wr_ulig_RUNGD_332.;
wr_ulig_RUNGD_332.:
      R15 = DM(5, I0);
      R14 = LSHIFT R15 BY 13;
      R15 = R15 XOR R14;
      R14 = LSHIFT R15 BY -17;
      R15 = R15 XOR R14;
      R14 = LSHIFT R15 BY 5;
      R15 = R15 XOR R14;
      DM(5, I0) = R15;
      R15 = LSHIFT R15 BY -8;
      R12 = -0x18;
      F15 = FLOAT R15 BY R12;
      R12 = 0x3f7fbe77;
      F15 = F15 * F12;
      F12 = DM(116, I5);
      COMP(F15, F12);
      IF LT R0 = PASS R10;
      R5 = LSHIFT R5 BY 1;
      R5 = R5 OR R0;
      R12 = 0x3;
      R12 = R12 + R6;
      R1 = LSHIFT R11 BY R12;
      R1 = R1 - 1;
      R5 = R5 AND R1;
      I0 = -0x6efffe7c;
      R12 = PASS R6;
      R12 = R12 XOR R13;
      R12 = R12 + 1;
      R0 = LSHIFT R5 BY R12;
      R1 = 0x7;
      R0 = R0 AND R1;
      R12 = 0x0;
      F9 = FLOAT R0 BY R12;
      R12 = 0x3e924925;
      F9 = F9 * F12;
      R12 = 0x3f800000;
      F9 = F9 - F12;
      F0 = DM(-1, I1);
      F0 = F0 * F4;
      JUMP 0x8243f2;                         // -> wr_ulig_RUNGN_329.
.GLOBAL wr_ulig_IMPULSE_104.;
wr_ulig_IMPULSE_104.:
      R0 = DM(116, I5);
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x41100000;                  // 9.0
      F0 = F0 * F1;
      I12 = 0x824499;                        // return address - 1: wr_ulig_ret_333. - 1
      JUMP 0x8247f4;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_333.;
wr_ulig_ret_333.:
      R1 = 0x3ca3d70a;                  // 0.019999999552965164
      F0 = F1 * F0;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      DM(-6, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(117, I5);
      F0 = F0 - F1;
      DM(-4, I5) = R0;
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      COMP(F0, F1);
      IF GE JUMP 0x8244bd;                   // -> wr_ulig_else_334.
      R0 = 0x3c23d70a;                  // 0.009999999776482582
      DM(-4, I5) = R0;
      JUMP 0x8244cb;                         // -> wr_ulig_fi_335.
.GLOBAL wr_ulig_else_334.;
wr_ulig_else_334.:
      R0 = DM(-4, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x8244cb;                   // -> wr_ulig_else_336.
      R0 = 0x3f800000;                  // 1.0
      DM(-4, I5) = R0;
.GLOBAL wr_ulig_else_336.;
wr_ulig_else_336.:
.GLOBAL wr_ulig_fi_335.;
wr_ulig_fi_335.:
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x824514;                   // -> wr_ulig_IMPT_337.
      I4 = DM(121, I5);
      F0 = DM(0, I4);
      DM(99, I5) = F0;
      R0 = DM(99, I5);
      R1 = DM(19, I5);
      F0 = F0 * F1;
      DM(-26, I5) = R0;
      R1 = -0x40800000;                 // -1.0
      COMP(F0, F1);
      IF GE JUMP 0x8244f0;                   // -> wr_ulig_else_338.
      R0 = -0x40800000;                 // -1.0
      DM(-26, I5) = R0;
      JUMP 0x8244fe;                         // -> wr_ulig_fi_339.
.GLOBAL wr_ulig_else_338.;
wr_ulig_else_338.:
      R0 = DM(-26, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x8244fe;                   // -> wr_ulig_else_340.
      R0 = 0x3f800000;                  // 1.0
      DM(-26, I5) = R0;
.GLOBAL wr_ulig_else_340.;
wr_ulig_else_340.:
.GLOBAL wr_ulig_fi_339.;
wr_ulig_fi_339.:
      R0 = DM(-26, I5);
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x40400000;                  // 3.0
      F0 = F0 * F1;
      I12 = 0x82450d;                        // return address - 1: wr_ulig_ret_341. - 1
      JUMP 0x8247f4;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_341.;
wr_ulig_ret_341.:
      R1 = DM(-6, I5);
      F0 = F1 * F0;
      DM(-6, I5) = R0;
.GLOBAL wr_ulig_IMPT_337.;
wr_ulig_IMPT_337.:
      R0 = DM(-6, I5);
      R1 = 0x40000000;                  // 2.0
      COMP(F0, F1);
      IF GT JUMP 0x824522;                   // -> wr_ulig_else_342.
      R0 = 0x40000000;                  // 2.0
      DM(-6, I5) = R0;
.GLOBAL wr_ulig_else_342.;
wr_ulig_else_342.:
      R0 = DM(-4, I5);
      R1 = DM(-6, I5);
      F0 = F0 * F1;
      DM(100, I5) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF GT JUMP 0x824537;                   // -> wr_ulig_else_343.
      R0 = 0x3f800000;                  // 1.0
      DM(100, I5) = R0;
.GLOBAL wr_ulig_else_343.;
wr_ulig_else_343.:
      R0 = DM(100, I5);
      I12 = 0x82453f;                        // return address - 1: wr_ulig_ret_344. - 1
      JUMP 0x824899;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_344.;
wr_ulig_ret_344.:
      R1 = 0x40000000;                  // 2.0
      F0 = F1 * F0;
      DM(108, I5) = R0;
      R0 = DM(-4, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x824559;                   // -> wr_ulig_else_345.
      R0 = 0x40000000;                  // 2.0
      DM(-2, I5) = R0;
      JUMP 0x824582;                         // -> wr_ulig_fi_346.
.GLOBAL wr_ulig_else_345.;
wr_ulig_else_345.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-4, I5);
      F0 = F0 - F1;
      R1 = DM(-6, I5);
      F0 = F0 * F1;
      DM(100, I5) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF GT JUMP 0x824572;                   // -> wr_ulig_else_347.
      R0 = 0x3f800000;                  // 1.0
      DM(100, I5) = R0;
.GLOBAL wr_ulig_else_347.;
wr_ulig_else_347.:
      R0 = DM(100, I5);
      I12 = 0x82457a;                        // return address - 1: wr_ulig_ret_348. - 1
      JUMP 0x824899;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_348.;
wr_ulig_ret_348.:
      R1 = 0x40000000;                  // 2.0
      F0 = F1 * F0;
      DM(-2, I5) = R0;
.GLOBAL wr_ulig_fi_346.;
wr_ulig_fi_346.:
      R0 = DM(13, I5);
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(15, I5) = R0;
      I0 = -0x6efffe7c;
      I1 = DM(85, I5);
      I4 = DM(121, I5);
      I2 = DM(119, I5);
      I3 = DM(78, I5);
      F8 = DM(1, I3);
      R5 = DM(2, I3);
      F9 = DM(0, I3);
      F6 = DM(15, I5);
      F11 = DM(108, I5);
      F12 = DM(-2, I5);
      F13 = DM(1, I0);
      F4 = DM(18, I5);
      F2 = DM(3, I3);
      R3 = DM(-31, I5);
      R7 = 0x20;
      R14 = -0x40800000;
      R1 = 0x2;
      COMP(R5, R1);
      IF GT JUMP 0x8245bf;                   // -> wr_ulig_IMPR_349.
      F0 = ABS F8;
      COMP(F0, F13);
      IF LE JUMP 0x8245c3;                   // -> wr_ulig_IMPL_350.
.GLOBAL wr_ulig_IMPR_349.;
wr_ulig_IMPR_349.:
      R5 = 0x0;
      F8 = PASS F14;
.GLOBAL wr_ulig_IMPL_350.;
wr_ulig_IMPL_350.:
      R3 = PASS R3;
      IF NE JUMP 0x824603;                   // -> wr_ulig_IMPA_351.
      F9 = F9 + F6;
      COMP(F9, F13);
      IF GE JUMP 0x8245f3;                   // -> wr_ulig_IMPO_352.
.GLOBAL wr_ulig_IMPS_353.;
wr_ulig_IMPS_353.:
      R5 = PASS R5;
      IF EQ JUMP 0x8245db;                   // -> wr_ulig_IMPW_354.
      R1 = 0x1;
      COMP(R5, R1);
      IF GT JUMP 0x82461d;                   // -> wr_ulig_IMPD_355.
      F8 = F8 + F11;
      COMP(F8, F13);
      IF GE JUMP 0x824616;                   // -> wr_ulig_IMPP_356.
.GLOBAL wr_ulig_IMPW_354.;
wr_ulig_IMPW_354.:
      R7 = R7 - 1, DM(I2, M6) = F8;
      IF NE JUMP 0x8245c3;                   // -> wr_ulig_IMPL_350.
      DM(1, I3) = F8;
      DM(2, I3) = R5;
      R3 = PASS R3;
      IF NE JUMP 0x8245ee;                   // -> wr_ulig_IMPQ_357.
      DM(0, I3) = F9;
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_IMPQ_357.;
wr_ulig_IMPQ_357.:
      DM(3, I3) = F2;
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_IMPO_352.;
wr_ulig_IMPO_352.:
      R0 = TRUNC F9;
      R10 = 0x0;
      F10 = FLOAT R0 BY R10;
      COMP(F9, F10);
      IF LT F10 = F10 - F13;
      F9 = F9 - F10;
.GLOBAL wr_ulig_IMPF_358.;
wr_ulig_IMPF_358.:
      R5 = 0x1;
      JUMP 0x8245cc;                         // -> wr_ulig_IMPS_353.
.GLOBAL wr_ulig_IMPA_351.;
wr_ulig_IMPA_351.:
      F0 = DM(I1, M6);
      F0 = F0 * F4;
      F0 = PASS F0;
      F1 = PASS F2;
      F2 = PASS F0;
      IF LE JUMP 0x8245cc;                   // -> wr_ulig_IMPS_353.
      F1 = PASS F1;
      IF LE JUMP 0x8245fe;                   // -> wr_ulig_IMPF_358.
      JUMP 0x8245cc;                         // -> wr_ulig_IMPS_353.
.GLOBAL wr_ulig_IMPP_356.;
wr_ulig_IMPP_356.:
      F8 = PASS F13;
      R5 = 0x2;
      JUMP 0x8245db;                         // -> wr_ulig_IMPW_354.
.GLOBAL wr_ulig_IMPD_355.;
wr_ulig_IMPD_355.:
      F8 = F8 - F12;
      COMP(F8, F14);
      IF GT JUMP 0x8245db;                   // -> wr_ulig_IMPW_354.
      F8 = PASS F14;
      R5 = 0x0;
      JUMP 0x8245db;                         // -> wr_ulig_IMPW_354.
.GLOBAL wr_ulig_CREASE_105.;
wr_ulig_CREASE_105.:
      R0 = DM(116, I5);
      R1 = 0x3ffe0000;                  // 1.984375
      F0 = F0 * F1;
      DM(99, I5) = R0;
      R0 = DM(117, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(100, I5) = R0;
      I0 = -0x6efffe7c;
      I1 = DM(85, I5);
      I4 = DM(121, I5);
      I2 = DM(119, I5);
      I3 = DM(78, I5);
      F4 = DM(18, I5);
      F5 = DM(19, I5);
      F12 = DM(100, I5);
      F6 = DM(99, I5);
      F13 = DM(0, I0);
      R7 = 0x20;
.GLOBAL wr_ulig_CREASEL_359.;
wr_ulig_CREASEL_359.:
      F1 = DM(I4, M6);
      F8 = F1 * F5, F0 = DM(I1, M6);
      F0 = F0 * F4;
      F8 = F0 + F8;
      F8 = F8 + F12;
      F9 = F8 - F6;
      COMP(F8, F13);
      IF LT F9 = F8 + F6;
      R7 = R7 - 1, DM(I2, M6) = F9;
      IF NE JUMP 0x82465b;                   // -> wr_ulig_CREASEL_359.
      JUMP 0x824672;                         // -> wr_ulig_NEXT_67.
.GLOBAL wr_ulig_NEXT_67.;
wr_ulig_NEXT_67.:
      I2 = DM(111, I5);
      R9 = DM(-1, I5);
      R12 = 0x20;
      R9 = R9 + R12;
      DM(-1, I5) = R9;
      R9 = DM(31, I5);
      R12 = 0x8;
      R9 = R9 + R12;
      DM(31, I5) = R9;
      R9 = DM(-19, I5);
      R12 = 0x60;
      R9 = R9 + R12;
      DM(-19, I5) = R9;
      R9 = DM(119, I5);
      R12 = 0x80;
      R9 = R9 + R12;
      DM(119, I5) = R9;
      R0 = DM(32, I5);
      R0 = LSHIFT R0 BY -1;
      DM(32, I5) = R0;
      R0 = DM(-11, I5);
      R0 = R0 - 1;
      DM(-11, I5) = R0;
      IF NE JUMP 0x822e95;                   // -> wr_ulig_BLOCK_66.
      R0 = DM(127, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(112, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(112, I5);
      F0 = F0 - F1;
      R1 = DM(112, I5);
      R2 = DM(9, I2);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(129, I5);
      R2 = 0x3c010204;                  // 0.007874015718698502
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(99, I5) = R0;
      R0 = DM(128, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x40e00000;                  // 7.0
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      DM(0, I5) = R0;
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;
      R12 = DM(-1, I5);
      I1 = R12;
      R9 = DM(0, I1);
      R9 = LSHIFT R9 BY 7;
      R12 = DM(88, I5);
      R9 = R9 + R12;
      I1 = R9;
      R14 = 0x40400000;
      R7 = 0x41d80000;
      R5 = 0x41100000;
      R6 = 0x40000000;
      R11 = 0x7ef311c7;
      R4 = DM(0, I5);
      R3 = DM(99, I5);
      R15 = 0x0;
      R0 = 0x0;
      DM(-28, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_LEVEL_360.;
wr_ulig_LEVEL_360.:
      F0 = DM(I1, M6);
      F1 = ABS F0;
      R12 = 0x41800000;
      COMP(F1, F12);
      IF GE JUMP 0x824767;                   // -> wr_ulig_WILD_361.
      F0 = F0 * F4;
      F8 = ABS F0;
      COMP(F8, F14);
      IF GT JUMP 0x824759;                   // -> wr_ulig_FTLV_362.
      F1 = F0 * F0;
      F8 = F7 + F1;
      F12 = F1 * F5;
      F12 = F7 + F12;
      F8 = F0 * F8;
      R1 = R11 - R12;
      F13 = F12 * F1;
      F13 = F6 - F13;
      F1 = F1 * F13;
      F13 = F12 * F1;
      F13 = F6 - F13;
      F1 = F1 * F13;
      F13 = F12 * F1;
      F13 = F6 - F13;
      F1 = F1 * F13;
      F0 = F8 * F1;
.GLOBAL wr_ulig_SDLV_363.;
wr_ulig_SDLV_363.:
      F0 = F0 * F3;
      R12 = 0x3f19999a;
      F0 = F0 * F12;
      DM(I4, M6) = F0;
      F0 = ABS F0;
      F15 = MAX(F15, F0);
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x824716;                   // -> wr_ulig_LEVEL_360.
      JUMP 0x82476b;                         // -> wr_ulig_LEVELS_364.
.GLOBAL wr_ulig_FTLV_362.;
wr_ulig_FTLV_362.:
      F0 = PASS F0;
      R0 = 0x3f800000;
      R1 = -0x40800000;
      IF LT F0 = PASS F1;
      JUMP 0x824744;                         // -> wr_ulig_SDLV_363.
.GLOBAL wr_ulig_WILD_361.;
wr_ulig_WILD_361.:
      R0 = 0x1;
      DM(-28, I5) = R0;
.GLOBAL wr_ulig_LEVELS_364.;
wr_ulig_LEVELS_364.:
      DM(100, I5) = F15;
      R0 = DM(-28, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x8247ae;                   // -> wr_ulig_else_365.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
      R12 = DM(-0x6efffd44);
      R13 = 0x3c;
      R12 = R12 + R13;
      I4 = R12;
      R5 = 0x0;
      R7 = 0x54;
.GLOBAL wr_ulig_CLEAR_366.;
wr_ulig_CLEAR_366.:
      DM(I4, M6) = R5;
      DM(I4, M6) = R5;
      DM(I4, M6) = R5;
      DM(I4, M6) = R5;
      DM(I4, M6) = R5;
      DM(I4, M6) = R5;
      DM(I4, M6) = R5;
      DM(I4, M6) = R5;
      R7 = R7 - 1;
      IF NE JUMP 0x824783;                   // -> wr_ulig_CLEAR_366.
      R0 = R0 - R0;                     // 0
      DM(7, I2) = R0;
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_ulig_loop_367.;
wr_ulig_loop_367.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x8247a6;                   // -> wr_ulig_loop_367.
      JUMP 0x8247d8;                         // -> wr_ulig_fi_368.
.GLOBAL wr_ulig_else_365.;
wr_ulig_else_365.:
      R0 = R0 - R0;                     // 0
      DM(7, I2) = R0;
      R0 = DM(6, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP 0x8247d8;                   // -> wr_ulig_else_369.
      R0 = DM(100, I5);
      R1 = 0x38d1b717;                  // 9.999999747378752e-05
      COMP(F0, F1);
      IF GE JUMP 0x8247ca;                   // -> wr_ulig_else_370.
      R0 = DM(10, I2);
      R0 = R0 + 1;
      DM(10, I2) = R0;
      JUMP 0x8247cd;                         // -> wr_ulig_fi_371.
.GLOBAL wr_ulig_else_370.;
wr_ulig_else_370.:
      R0 = R0 - R0;                     // 0
      DM(10, I2) = R0;
.GLOBAL wr_ulig_fi_371.;
wr_ulig_fi_371.:
      R0 = DM(10, I2);
      R1 = 0x10;
      COMP(R0, R1);
      IF LT JUMP 0x8247d8;                   // -> wr_ulig_else_372.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_ulig_else_372.;
wr_ulig_else_372.:
.GLOBAL wr_ulig_else_369.;
wr_ulig_else_369.:
.GLOBAL wr_ulig_fi_368.;
wr_ulig_fi_368.:
      I12 = DM(-64, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_sub_half.;
wr_ulig_sub_half.:
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R0 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x8247ee;                   // -> wr_ulig_else_373.
      R0 = LSHIFT R0 BY -16;
.GLOBAL wr_ulig_else_373.;
wr_ulig_else_373.:
      R12 = 0xffff;
      R0 = R0 AND R12;
      JUMP (M14, I12);
.GLOBAL wr_ulig_sub_o_exp2.;
wr_ulig_sub_o_exp2.:
      F15 = PASS F0;
      R12 = -0x3d040000;                // -126.0
      COMP(F15, F12);
      IF GE JUMP 0x824801;                   // -> wr_ulig_else_374.
      R15 = R15 - R15;                  // 0.0
      JUMP 0x824840;                         // -> wr_ulig_fi_375.
.GLOBAL wr_ulig_else_374.;
wr_ulig_else_374.:
      R12 = 0x42fe0000;                 // 127.0
      F15 = MIN(F15, F12);
      R13 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP 0x824816;                   // -> wr_ulig_else_376.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_ulig_else_376.;
wr_ulig_else_376.:
      F15 = F15 - F14;
      R14 = 0x396566fb;                 // 0.00021877505059819669
      F14 = F14 * F15;
      R12 = 0x3aa25ea2;                 // 0.0012387821916490793
      F14 = F14 + F12;
      F14 = F14 * F15;
      R12 = 0x3c1eac13;                 // 0.009684580378234386
      F14 = F14 + F12;
      F14 = F14 * F15;
      R12 = 0x3d633f72;                 // 0.05548042804002762
      F14 = F14 + F12;
      F14 = F14 * F15;
      R12 = 0x3e75fefc;                 // 0.2402305006980896
      F14 = F14 + F12;
      F14 = F14 * F15;
      R12 = 0x3f317214;                 // 0.6931469440460205
      F14 = F14 + F12;
      F14 = F14 * F15;
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 + F12;
      R12 = 0x7f;
      R13 = R13 + R12;
      R13 = LSHIFT R13 BY 23;
      F15 = F14 * F13;
.GLOBAL wr_ulig_fi_375.;
wr_ulig_fi_375.:
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_ulig_sub_o_sint.;
wr_ulig_sub_o_sint.:
      F15 = PASS F0;
      R12 = 0x3f000000;                 // 0.5
      F14 = F15 + F12;
      R12 = TRUNC F14;
      R13 = R13 - R13;                  // 0
      F13 = FLOAT R12 BY R13;
      COMP(F14, F13);
      IF GE JUMP 0x824858;                   // -> wr_ulig_else_377.
      R12 = 0x3f800000;                 // 1.0
      F13 = F13 - F12;
.GLOBAL wr_ulig_else_377.;
wr_ulig_else_377.:
      F15 = F15 - F13;
      R12 = 0x3e800000;                 // 0.25
      COMP(F15, F12);
      IF LE JUMP 0x824868;                   // -> wr_ulig_else_378.
      R12 = 0x3f000000;                 // 0.5
      F15 = F12 - F15;
      JUMP 0x824874;                         // -> wr_ulig_fi_379.
.GLOBAL wr_ulig_else_378.;
wr_ulig_else_378.:
      R12 = -0x41800000;                // -0.25
      COMP(F15, F12);
      IF GE JUMP 0x824874;                   // -> wr_ulig_else_380.
      R12 = -0x41000000;                // -0.5
      F15 = F12 - F15;
.GLOBAL wr_ulig_else_380.;
wr_ulig_else_380.:
.GLOBAL wr_ulig_fi_379.;
wr_ulig_fi_379.:
      R12 = 0x40c90fdb;                 // 6.2831854820251465
      F15 = F15 * F12;
      F14 = F15 * F15;
      R13 = -0x4d28cdd5;                // -2.5052107943679403e-08
      F13 = F13 * F14;
      R12 = 0x3638ef1d;                 // 2.7557318844628753e-06
      F13 = F13 + F12;
      F13 = F13 * F14;
      R12 = -0x46aff2ff;                // -0.00019841270113829523
      F13 = F13 + F12;
      F13 = F13 * F14;
      R12 = 0x3c088889;                 // 0.008333333767950535
      F13 = F13 + F12;
      F13 = F13 * F14;
      R12 = -0x41d55555;                // -0.1666666716337204
      F13 = F13 + F12;
      F14 = F15 * F14;
      F14 = F14 * F13;
      F15 = F15 + F14;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_ulig_sub_recip.;
wr_ulig_sub_recip.:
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
.GLOBAL wr_ulig_sub_o_sinf.;
wr_ulig_sub_o_sinf.:
      F15 = PASS F0;
      R12 = 0x3e22f983;                 // 0.15915493667125702
      F14 = F15 * F12;
      R12 = 0x3f000000;                 // 0.5
      F14 = F14 + F12;
      R12 = TRUNC F14;
      R13 = R13 - R13;                  // 0
      F13 = FLOAT R12 BY R13;
      COMP(F14, F13);
      IF GE JUMP 0x8248d0;                   // -> wr_ulig_else_381.
      R12 = 0x3f800000;                 // 1.0
      F13 = F13 - F12;
.GLOBAL wr_ulig_else_381.;
wr_ulig_else_381.:
      R12 = 0x40c90000;                 // 6.28125
      F14 = F13 * F12;
      F15 = F15 - F14;
      R12 = 0x3afdaa22;                 // 0.0019353071693331003
      F14 = F13 * F12;
      F15 = F15 - F14;
      R12 = 0x3e22f983;                 // 0.15915493667125702
      F15 = F15 * F12;
      R12 = 0x3e800000;                 // 0.25
      COMP(F15, F12);
      IF LE JUMP 0x8248ef;                   // -> wr_ulig_else_382.
      R12 = 0x3f000000;                 // 0.5
      F15 = F12 - F15;
      JUMP 0x8248fb;                         // -> wr_ulig_fi_383.
.GLOBAL wr_ulig_else_382.;
wr_ulig_else_382.:
      R12 = -0x41800000;                // -0.25
      COMP(F15, F12);
      IF GE JUMP 0x8248fb;                   // -> wr_ulig_else_384.
      R12 = -0x41000000;                // -0.5
      F15 = F12 - F15;
.GLOBAL wr_ulig_else_384.;
wr_ulig_else_384.:
.GLOBAL wr_ulig_fi_383.;
wr_ulig_fi_383.:
      R12 = 0x40c90fdb;                 // 6.2831854820251465
      F15 = F15 * F12;
      F14 = F15 * F15;
      R13 = -0x4d28cdd5;                // -2.5052107943679403e-08
      F13 = F13 * F14;
      R12 = 0x3638ef1d;                 // 2.7557318844628753e-06
      F13 = F13 + F12;
      F13 = F13 * F14;
      R12 = -0x46aff2ff;                // -0.00019841270113829523
      F13 = F13 + F12;
      F13 = F13 * F14;
      R12 = 0x3c088889;                 // 0.008333333767950535
      F13 = F13 + F12;
      F13 = F13 * F14;
      R12 = -0x41d55555;                // -0.1666666716337204
      F13 = F13 + F12;
      F14 = F15 * F14;
      F14 = F14 * F13;
      F15 = F15 + F14;
      F0 = PASS F15;
      JUMP (M14, I12);
