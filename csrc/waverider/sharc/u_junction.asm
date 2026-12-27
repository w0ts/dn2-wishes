// u_junction.asm -- RIFT's JUNCTION (machine type 40) as a genie unit. RIFT by De-Pattern (DN2-Rift),
// AGPL-3.0 (src/dnfw/rift/NOTICE.md). GENERATED from dnfw.rift.genie (unit); do not edit.

.SECTION/PM seg_pmco;

.GLOBAL wr_rift_u_junction.;
wr_rift_u_junction.:
      R0 = -0x6effff00;
      I5 = R0;                          // the hot scratch's base + WIN words (area 1)
      R0 = DM(0x26fc0c);
      R0 = PASS R0;
      IF EQ JUMP 0x82a822;                   // -> wr_ujnc_else_1.
      R9 = DM(0x26fc04);
      R12 = 0x580;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's JUNCTION voice (area 0)
      DM(9, I5) = R12;
      R0 = R0 - R0;                     // 0
      DM(3, I2) = R0;
      DM(351, I2) = R0;
.GLOBAL wr_ujnc_else_1.;
wr_ujnc_else_1.:
      R9 = DM(0x26fc04);
      R12 = 0x580;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's JUNCTION voice (area 0)
      DM(9, I5) = R12;
      DM(10, I5) = R12;
      R0 = DM(0x25c4ac);
      R0 = LSHIFT R0 BY -16;
      R1 = 0x1;
      R9 = DM(0x26fc04);
      R1 = LSHIFT R1 BY R9;
      R0 = R0 AND R1;
      DM(5, I5) = R0;
      R9 = DM(0x26fc04);
      R10 = R9 + R9;
      R12 = 0x25c48e;
      R0 = R12 + R10;
      I12 = 0x82a853;                        // return address - 1: wr_ujnc_ret_2. - 1
      JUMP 0x82cf2f;                         // -> wr_ujnc_sub_half.
.GLOBAL wr_ujnc_ret_2.;
wr_ujnc_ret_2.:
      R8 = PASS R0;
      R12 = -0x8;
      F8 = FLOAT R8 BY R12;
      DM(-0x6fffa588) = R8;
      R9 = DM(0x26fc04);
      R10 = R9 + R9;
      R12 = 0x25c4c0;
      R0 = R12 + R10;
      I12 = 0x82a86b;                        // return address - 1: wr_ujnc_ret_3. - 1
      JUMP 0x82cf2f;                         // -> wr_ujnc_sub_half.
.GLOBAL wr_ujnc_ret_3.;
wr_ujnc_ret_3.:
      R8 = PASS R0;
      R8 = LSHIFT R8 BY -8;
      R12 = R12 - R12;                  // 0
      F8 = FLOAT R8 BY R12;
      R9 = 0x3c010204;                  // 0.007874015718698502
      F8 = F8 * F9;
      DM(11, I5) = R8;
      R0 = DM(3, I2);
      R1 = 0x4a4e4321;
      COMP(R0, R1);
      IF EQ JUMP 0x82a8a9;                   // -> wr_ujnc_else_4.
      R12 = DM(9, I5);
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0x15b;
.GLOBAL wr_ujnc_loop_5.;
wr_ujnc_loop_5.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x82a889;                   // -> wr_ujnc_loop_5.
      R9 = DM(0x26fc04);
      R12 = 0x2545f491;
      R0 = R9 + R12;
      DM(4, I2) = R0;
      R12 = 0x6c8e9cf5;
      R0 = R9 + R12;
      R12 = DM(9, I5);
      I4 = R12;
      DM(235, I4) = R0;
      R0 = 0x4a4e4321;
      DM(3, I2) = R0;
.GLOBAL wr_ujnc_else_4.;
wr_ujnc_else_4.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fcd0;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R0 = PASS R0;
      IF EQ JUMP 0x82a8c1;                   // -> wr_ujnc_else_6.
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      DM(0, I2) = R0;
.GLOBAL wr_ujnc_else_6.;
wr_ujnc_else_6.:
      R0 = DM(5, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82a8ce;                   // -> wr_ujnc_else_7.
      R0 = R0 - R0;                     // 0
      DM(351, I2) = R0;
      JUMP 0x82a960;                         // -> wr_ujnc_fi_8.
.GLOBAL wr_ujnc_else_7.;
wr_ujnc_else_7.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x82a960;                   // -> wr_ujnc_else_9.
      R0 = DM(351, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x82a94d;                   // -> wr_ujnc_else_10.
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
.GLOBAL wr_ujnc_loop_11.;
wr_ujnc_loop_11.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP 0x82a8f0;                   // -> wr_ujnc_loop_11.
      R0 = DM(351, I2);
      R6 = LSHIFT R0 BY -30;
      R12 = 0x3fffffff;
      R0 = R0 AND R12;
      R12 = 0x37800000;                 // 1.52587890625e-05
      COMP(F7, F12);
      IF GE JUMP 0x82a93c;                   // -> wr_ujnc_else_12.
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
      IF GT JUMP 0x82a935;                   // -> wr_ujnc_else_13.
      R11 = 0x1;
      R0 = R11 + R0;
      R6 = PASS R6;
      IF EQ JUMP 0x82a932;                   // -> wr_ujnc_else_14.
      R0 = 0x1;
.GLOBAL wr_ujnc_else_14.;
wr_ujnc_else_14.:
      JUMP 0x82a939;                         // -> wr_ujnc_fi_15.
.GLOBAL wr_ujnc_else_13.;
wr_ujnc_else_13.:
      R11 = 0x20;
      R0 = R11 + R0;
.GLOBAL wr_ujnc_fi_15.;
wr_ujnc_fi_15.:
      JUMP 0x82a93e;                         // -> wr_ujnc_fi_16.
.GLOBAL wr_ujnc_else_12.;
wr_ujnc_else_12.:
      R0 = 0x1;
.GLOBAL wr_ujnc_fi_16.;
wr_ujnc_fi_16.:
      DM(351, I2) = R0;
      R12 = 0x800;
      COMP(R0, R12);
      IF LE JUMP 0x82a94a;                   // -> wr_ujnc_else_17.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_ujnc_else_17.;
wr_ujnc_else_17.:
      JUMP 0x82a960;                         // -> wr_ujnc_fi_18.
.GLOBAL wr_ujnc_else_10.;
wr_ujnc_else_10.:
      R10 = DM(0x26fc04);
      R0 = 0x1;
      R0 = LSHIFT R0 BY R10;
      R11 = DM(0x25c4b0);
      R0 = R0 AND R11;
      IF EQ JUMP 0x82a960;                   // -> wr_ujnc_else_19.
      R0 = 0x1;
      DM(351, I2) = R0;
.GLOBAL wr_ujnc_else_19.;
wr_ujnc_else_19.:
.GLOBAL wr_ujnc_fi_18.;
wr_ujnc_fi_18.:
.GLOBAL wr_ujnc_else_9.;
wr_ujnc_else_9.:
.GLOBAL wr_ujnc_fi_8.;
wr_ujnc_fi_8.:
      R1 = DM(0, I2);
      R0 = DM(5, I5);
      R0 = R0 OR R1;
      IF EQ JUMP 0x82aabb;                   // -> wr_ujnc_else_20.
      R0 = DM(5, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82aabb;                   // -> wr_ujnc_else_21.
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
      R8 = -0x6efffeac;
      I4 = R8;
      R8 = R8 + R5;
      R8 = R8 + R5;
      R7 = 0x15;
      R6 = 0x0;
.GLOBAL wr_ujnc_TWO_22.;
wr_ujnc_TWO_22.:
      R0 = DM(I1, M6);
      R1 = LSHIFT R0 BY 16;
      R1 = LSHIFT R1 BY -24;
      R2 = LSHIFT R0 BY -24;
      F1 = FLOAT R1 BY R6;
      F2 = FLOAT R2 BY R6;
      DM(I4, M6) = F1;
      DM(I4, M6) = F2;
      R7 = R7 - 1;
      IF NE JUMP 0x82a994;                   // -> wr_ujnc_TWO_22.
      I4 = R8;
      I1 = -0x6fffa800;
      F0 = DM(0, I4);
      R1 = 0x42f00000;
      F0 = MIN(F0, F1);
      R1 = 0x3f877777;
      F0 = F0 * F1;
      R1 = 0x3f008312;
      F0 = F0 + F1;
      R0 = TRUNC F0;
      F0 = FLOAT R0 BY R6;
      R1 = 0x3d400000;
      F0 = F0 * F1;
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
      R1 = 0x3d600000;
      F0 = F0 * F1;
      R0 = TRUNC F0;
      F0 = FLOAT R0 BY R6;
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
      R1 = 0x3d200000;
      F0 = F0 * F1;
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
      R1 = 0x3d200000;
      F0 = F0 * F1;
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
      R1 = 0x3d600000;
      F0 = F0 * F1;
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
      R1 = 0x3d000000;
      F0 = F0 * F1;
      R0 = TRUNC F0;
      F0 = FLOAT R0 BY R6;
      DM(I1, M6) = F0;
      F0 = DM(36, I4);
      R1 = 0x3cc00000;
      F0 = F0 * F1;
      R0 = TRUNC F0;
      F0 = FLOAT R0 BY R6;
      DM(I1, M6) = F0;
      F0 = DM(37, I4);
      R1 = 0x3c800000;
      F0 = F0 * F1;
      R0 = TRUNC F0;
      F0 = FLOAT R0 BY R6;
      DM(I1, M6) = F0;
      F0 = DM(38, I4);
      R1 = 0x3d200000;
      F0 = F0 * F1;
      R0 = TRUNC F0;
      F0 = FLOAT R0 BY R6;
      DM(I1, M6) = F0;
.GLOBAL wr_ujnc_else_21.;
wr_ujnc_else_21.:
.GLOBAL wr_ujnc_else_20.;
wr_ujnc_else_20.:
      R1 = DM(0, I2);
      R0 = DM(5, I5);
      R0 = R0 OR R1;
      IF EQ JUMP 0x82ac4c;                   // -> wr_ujnc_else_23.
      R12 = DM(10, I5);
      I4 = R12;
      I1 = -0x6efffeac;
      R7 = 0x4d;
.GLOBAL wr_ujnc_COPY_24.;
wr_ujnc_COPY_24.:
      R0 = DM(I4, M6);
      R1 = DM(I4, M6);
      R2 = DM(I4, M6);
      R3 = DM(I4, M6);
      DM(I1, M6) = R0;
      DM(I1, M6) = R1;
      DM(I1, M6) = R2;
      R7 = R7 - 1, DM(I1, M6) = R3;
      IF NE JUMP 0x82aacc;                   // -> wr_ujnc_COPY_24.
      R12 = -0x6efffeac;
      I2 = R12;                         // this slot's JUNCTION voice, in L1 for the block
      DM(9, I5) = R12;
      R0 = R0 - R0;                     // 0.0
      DM(316, I5) = R0;
      DM(319, I5) = R0;
      R0 = DM(5, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82aafe;                   // -> wr_ujnc_else_25.
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x82aafe;                   // -> wr_ujnc_else_26.
      R0 = DM(315, I5);
      DM(316, I5) = R0;
      R0 = 0x1;
      DM(319, I5) = R0;
.GLOBAL wr_ujnc_else_26.;
wr_ujnc_else_26.:
.GLOBAL wr_ujnc_else_25.;
wr_ujnc_else_25.:
      R0 = DM(5, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82ab1a;                   // -> wr_ujnc_else_27.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fc90;
      R12 = R11 + R12;
      I1 = R12;
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      I12 = 0x82ab19;                        // return address - 1: wr_ujnc_rret_28. - 1
      JUMP 0x82accc;                         // -> wr_ujnc_rt_j_trig.
.GLOBAL wr_ujnc_rret_28.;
wr_ujnc_rret_28.:
.GLOBAL wr_ujnc_else_27.;
wr_ujnc_else_27.:
      R0 = DM(5, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82ab24;                   // -> wr_ujnc_else_29.
      R0 = R0 - R0;                     // 0
      DM(322, I5) = R0;
.GLOBAL wr_ujnc_else_29.;
wr_ujnc_else_29.:
      R0 = R0 - R0;                     // 0
      DM(318, I5) = R0;
      R0 = DM(319, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82ab5d;                   // -> wr_ujnc_else_30.
      R0 = DM(-0x6fffa800);
      R0 = TRUNC F0;
      R1 = R1 - R1;                     // 0
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF NE JUMP 0x82ab3c;                   // -> wr_ujnc_else_31.
      R1 = 0x1;
.GLOBAL wr_ujnc_else_31.;
wr_ujnc_else_31.:
      R12 = 0x1;
      COMP(R0, R12);
      IF NE JUMP 0x82ab44;                   // -> wr_ujnc_else_32.
      R1 = 0x1;
.GLOBAL wr_ujnc_else_32.;
wr_ujnc_else_32.:
      R12 = 0x3;
      COMP(R0, R12);
      IF NE JUMP 0x82ab4c;                   // -> wr_ujnc_else_33.
      R1 = 0x1;
.GLOBAL wr_ujnc_else_33.;
wr_ujnc_else_33.:
      R12 = 0x5;
      COMP(R0, R12);
      IF NE JUMP 0x82ab54;                   // -> wr_ujnc_else_34.
      R1 = 0x1;
.GLOBAL wr_ujnc_else_34.;
wr_ujnc_else_34.:
      R1 = PASS R1;
      IF EQ JUMP 0x82ab5d;                   // -> wr_ujnc_else_35.
      R0 = 0x1;
      DM(318, I5) = R0;
.GLOBAL wr_ujnc_else_35.;
wr_ujnc_else_35.:
.GLOBAL wr_ujnc_else_30.;
wr_ujnc_else_30.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF NE JUMP 0x82ab7f;                   // -> wr_ujnc_else_36.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_ujnc_loop_37.;
wr_ujnc_loop_37.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x82ab77;                   // -> wr_ujnc_loop_37.
      JUMP 0x82abfd;                         // -> wr_ujnc_fi_38.
.GLOBAL wr_ujnc_else_36.;
wr_ujnc_else_36.:
      R0 = DM(322, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82abf7;                   // -> wr_ujnc_else_39.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(-13, I5) = R0;
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fe50;
      R12 = R11 + R12;
      I1 = R12;
      R8 = DM(0, I1);
      R12 = 0x1;
      R8 = R8 + R12;
      R11 = DM(0x2de118);
      COMP(R8, R11);
      IF EQ JUMP 0x82abb1;                   // -> wr_ujnc_else_40.
      R0 = R0 - R0;                     // 0.0
      DM(321, I5) = R0;
.GLOBAL wr_ujnc_else_40.;
wr_ujnc_else_40.:
      R0 = 0x20;
      DM(-34, I5) = R0;
.GLOBAL wr_ujnc_loop_41.;
wr_ujnc_loop_41.:
      R0 = DM(321, I5);
      R1 = 0x3f7851ec;                  // 0.9700000286102295
      F0 = F0 * F1;
      DM(321, I5) = R0;
      R12 = DM(-13, I5);
      I4 = R12;
      R0 = DM(321, I5);
      DM(0, I4) = R0;
      R13 = DM(-13, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-13, I5) = R13;
      R0 = DM(-34, I5);
      R0 = R0 - 1;
      DM(-34, I5) = R0;
      IF NE JUMP 0x82abb5;                   // -> wr_ujnc_loop_41.
      R0 = DM(321, I5);
      DM(315, I5) = R0;
      R0 = DM(321, I5);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      DM(15, I5) = R0;
      R1 = 0x38d1b717;                  // 9.999999747378752e-05
      COMP(F0, F1);
      IF GE JUMP 0x82abf4;                   // -> wr_ujnc_else_42.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
      DM(322, I5) = R0;
.GLOBAL wr_ujnc_else_42.;
wr_ujnc_else_42.:
      JUMP 0x82abfd;                         // -> wr_ujnc_fi_43.
.GLOBAL wr_ujnc_else_39.;
wr_ujnc_else_39.:
      I12 = 0x82abfc;                        // return address - 1: wr_ujnc_rret_44. - 1
      JUMP 0x82b0c6;                         // -> wr_ujnc_rt_j_render.
.GLOBAL wr_ujnc_rret_44.;
wr_ujnc_rret_44.:
.GLOBAL wr_ujnc_fi_43.;
wr_ujnc_fi_43.:
.GLOBAL wr_ujnc_fi_38.;
wr_ujnc_fi_38.:
      R12 = DM(10, I5);
      I1 = R12;
      I4 = -0x6efffeac;
      R7 = 0x6;
.GLOBAL wr_ujnc_COPY_45.;
wr_ujnc_COPY_45.:
      R0 = DM(I4, M6);
      R1 = DM(I4, M6);
      R2 = DM(I4, M6);
      R3 = DM(I4, M6);
      DM(I1, M6) = R0;
      DM(I1, M6) = R1;
      DM(I1, M6) = R2;
      R7 = R7 - 1, DM(I1, M6) = R3;
      IF NE JUMP 0x82ac06;                   // -> wr_ujnc_COPY_45.
      R0 = DM(I4, M6);
      DM(I1, M6) = R0;
      R0 = DM(I4, M6);
      DM(I1, M6) = R0;
      R13 = 0xd4;
      R13 = R12 + R13;
      I1 = R13;
      I4 = -0x6efffdd8;
      M4 = 0xc;
      R7 = DM(7, I2);
      R7 = PASS R7;
      IF EQ JUMP 0x82ac35;                   // -> wr_ujnc_NONE_46.
.GLOBAL wr_ujnc_FOUR_47.;
wr_ujnc_FOUR_47.:
      R0 = DM(I4, M6);
      R1 = DM(I4, M6);
      R2 = DM(I4, M6);
      R3 = DM(I4, M4);
      DM(I1, M6) = R0;
      DM(I1, M6) = R1;
      DM(I1, M6) = R2;
      R7 = R7 - 1, DM(I1, M4) = R3;
      IF NE JUMP 0x82ac28;                   // -> wr_ujnc_FOUR_47.
.GLOBAL wr_ujnc_NONE_46.;
wr_ujnc_NONE_46.:
      R13 = 0x398;
      R13 = R12 + R13;
      I1 = R13;
      I4 = -0x6efffb14;
      R7 = 0x27;
.GLOBAL wr_ujnc_METAL_48.;
wr_ujnc_METAL_48.:
      R0 = DM(I4, M6);
      R1 = DM(I4, M6);
      DM(I1, M6) = R0;
      R7 = R7 - 1, DM(I1, M6) = R1;
      IF NE JUMP 0x82ac40;                   // -> wr_ujnc_METAL_48.
      JUMP 0x82ac65;                         // -> wr_ujnc_fi_49.
.GLOBAL wr_ujnc_else_23.;
wr_ujnc_else_23.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_ujnc_loop_50.;
wr_ujnc_loop_50.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x82ac60;                   // -> wr_ujnc_loop_50.
.GLOBAL wr_ujnc_fi_49.;
wr_ujnc_fi_49.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fe50;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0x2de118);
      DM(0, I1) = R0;
      R9 = DM(0x26fc04);
      R12 = 0x580;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's JUNCTION voice (area 0)
      DM(9, I5) = R12;
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x82acc5;                   // -> wr_ujnc_else_51.
      R0 = DM(351, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x82acc5;                   // -> wr_ujnc_else_52.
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
.GLOBAL wr_ujnc_loop_53.;
wr_ujnc_loop_53.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP 0x82aca9;                   // -> wr_ujnc_loop_53.
      R12 = 0x3b800000;                 // 0.00390625
      COMP(F7, F12);
      IF LT JUMP 0x82acc5;                   // -> wr_ujnc_else_54.
      R0 = DM(351, I2);
      R12 = 0x40000000;
      R0 = R0 OR R12;
      DM(351, I2) = R0;
.GLOBAL wr_ujnc_else_54.;
wr_ujnc_else_54.:
.GLOBAL wr_ujnc_else_52.;
wr_ujnc_else_52.:
.GLOBAL wr_ujnc_else_51.;
wr_ujnc_else_51.:
      R12 = DM(0x26fc08);
      I12 = R12;
      JUMP (M14, I12);                  // back to the RIFT walk
.GLOBAL wr_ujnc_rt_j_trig.;
wr_ujnc_rt_j_trig.:
      DM(-64, I5) = I12;                // the return address, in its own word
      R12 = DM(10, I5);
      I4 = R12;
      R0 = DM(308, I4);
      DM(13, I5) = R0;
      R12 = DM(10, I5);
      R13 = 0x4d4;
      R12 = R12 + R13;
      I1 = R12;
      R12 = -0x6fffa800;
      I4 = R12;
      R3 = R3 - R3;                     // 0
      R10 = 0x20;
.GLOBAL wr_ujnc_loop_55.;
wr_ujnc_loop_55.:
      R1 = DM(I4, M6);
      R2 = DM(I1, M6);
      R1 = R1 - R2;
      R3 = R3 OR R1;
      R10 = R10 - 1;
      IF NE JUMP 0x82ace6;                   // -> wr_ujnc_loop_55.
      R3 = PASS R3;
      IF EQ JUMP 0x82acf5;                   // -> wr_ujnc_else_56.
      R0 = R0 - R0;                     // 0
      DM(13, I5) = R0;
.GLOBAL wr_ujnc_else_56.;
wr_ujnc_else_56.:
      R12 = DM(10, I5);
      I4 = R12;
      R1 = DM(-0x6fffa588);
      R2 = DM(341, I4);
      COMP(R1, R2);
      IF EQ JUMP 0x82ad06;                   // -> wr_ujnc_else_57.
      R0 = R0 - R0;                     // 0
      DM(13, I5) = R0;
.GLOBAL wr_ujnc_else_57.;
wr_ujnc_else_57.:
      R1 = DM(11, I5);
      R2 = DM(342, I4);
      COMP(R1, R2);
      IF EQ JUMP 0x82ad12;                   // -> wr_ujnc_else_58.
      R0 = R0 - R0;                     // 0
      DM(13, I5) = R0;
.GLOBAL wr_ujnc_else_58.;
wr_ujnc_else_58.:
      R0 = DM(13, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82ad33;                   // -> wr_ujnc_else_59.
      R12 = DM(10, I5);
      I4 = R12;
      R0 = DM(343, I4);
      DM(20, I5) = R0;
      R0 = DM(344, I4);
      DM(19, I5) = R0;
      R0 = DM(345, I4);
      DM(7, I5) = R0;
      R0 = DM(346, I4);
      DM(-2, I5) = R0;
      JUMP 0x82afdc;                         // -> wr_ujnc_fi_60.
.GLOBAL wr_ujnc_else_59.;
wr_ujnc_else_59.:
      R0 = DM(-0x6fffa800);
      R0 = TRUNC F0;
      R12 = 0x914;
      R0 = R0 * R12 (SSI);
      R12 = -0x6dfffe00;
      R0 = R12 + R0;
      DM(1, I5) = R0;
      R0 = DM(-0x6fffa7a0);
      R0 = TRUNC F0;
      DM(-14, I5) = R0;
      R0 = DM(-14, I5);
      R12 = 0x68;
      R0 = R0 * R12 (SSI);
      R12 = DM(1, I5);
      R12 = R12 + R0;
      R13 = 0x18;
      R12 = R12 + R13;
      DM(-0x6fffa580) = R12;
      R0 = DM(-0x6fffa788);
      R0 = TRUNC F0;
      DM(-14, I5) = R0;
      R11 = DM(-0x6fffa580);
      I4 = R11;
      R1 = DM(-14, I5);
      R1 = PASS R1;
      R6 = DM(0, I4);
      R2 = DM(1, I4);
      IF NE R6 = PASS R2;
      DM(7, I2) = R6;
      M4 = 0xf;
      R10 = -0x6efffe64;
      R13 = 0x8;
      R13 = R11 + R13;
      I4 = R13;
      I1 = -0x6efffde4;
      R7 = PASS R6;
.GLOBAL wr_ujnc_ATa_61.;
wr_ujnc_ATa_61.:
      R0 = DM(I4, M6);
      R0 = LSHIFT R0 BY 2;
      R0 = R10 + R0;
      R7 = R7 - 1, DM(I1, M4) = R0;
      IF NE JUMP 0x82ad80;                   // -> wr_ujnc_ATa_61.
      R13 = 0x38;
      R13 = R11 + R13;
      I4 = R13;
      I1 = -0x6efffddc;
      R7 = PASS R6;
.GLOBAL wr_ujnc_ATb_62.;
wr_ujnc_ATb_62.:
      R0 = DM(I4, M6);
      R0 = LSHIFT R0 BY 2;
      R0 = R10 + R0;
      R7 = R7 - 1, DM(I1, M4) = R0;
      IF NE JUMP 0x82ad96;                   // -> wr_ujnc_ATb_62.
      R12 = DM(1, I5);
      I4 = R12;
      R0 = DM(0, I4);
      DM(8, I2) = R0;
      R0 = DM(2, I4);
      DM(16, I5) = R0;
      R0 = DM(3, I4);
      DM(17, I5) = R0;
      R0 = DM(4, I4);
      DM(18, I5) = R0;
      R0 = DM(5, I4);
      DM(14, I2) = R0;
      R0 = 0x0;
      DM(19, I5) = R0;
      DM(20, I5) = R0;
      R13 = 0x2f0;
      R13 = R12 + R13;
      I4 = R13;
      I1 = -0x6efffde0;
      R7 = PASS R6;
.GLOBAL wr_ujnc_COLrate_63.;
wr_ujnc_COLrate_63.:
      R0 = DM(I4, M6);
      R7 = R7 - 1, DM(I1, M4) = R0;
      IF NE JUMP 0x82adca;                   // -> wr_ujnc_COLrate_63.
      R13 = 0x320;
      R13 = R12 + R13;
      I4 = R13;
      I1 = -0x6efffdc8;
      R7 = PASS R6;
.GLOBAL wr_ujnc_COLdamp_64.;
wr_ujnc_COLdamp_64.:
      R0 = DM(I4, M6);
      R7 = R7 - 1, DM(I1, M4) = R0;
      IF NE JUMP 0x82addb;                   // -> wr_ujnc_COLdamp_64.
      R13 = 0x350;
      R13 = R12 + R13;
      I4 = R13;
      I1 = -0x6efffdc0;
      R7 = PASS R6;
.GLOBAL wr_ujnc_COLth_65.;
wr_ujnc_COLth_65.:
      R0 = DM(I4, M6);
      R7 = R7 - 1, DM(I1, M4) = R0;
      IF NE JUMP 0x82adec;                   // -> wr_ujnc_COLth_65.
      R13 = 0x380;
      R13 = R12 + R13;
      I4 = R13;
      I1 = -0x6efffdb8;
      R7 = PASS R6;
.GLOBAL wr_ujnc_COLtr_66.;
wr_ujnc_COLtr_66.:
      R0 = DM(I4, M6);
      R7 = R7 - 1, DM(I1, M4) = R0;
      IF NE JUMP 0x82adfd;                   // -> wr_ujnc_COLtr_66.
      R13 = 0x3b0;
      R13 = R12 + R13;
      I4 = R13;
      I1 = -0x6efffdb4;
      R7 = PASS R6;
.GLOBAL wr_ujnc_COLjit_67.;
wr_ujnc_COLjit_67.:
      R0 = DM(I4, M6);
      R7 = R7 - 1, DM(I1, M4) = R0;
      IF NE JUMP 0x82ae0e;                   // -> wr_ujnc_COLjit_67.
      R13 = 0x3e0;
      R13 = R12 + R13;
      I4 = R13;
      I1 = -0x6efffdc4;
      R7 = PASS R6;
.GLOBAL wr_ujnc_COLdrop_68.;
wr_ujnc_COLdrop_68.:
      R0 = DM(I4, M6);
      R7 = R7 - 1, DM(I1, M4) = R0;
      IF NE JUMP 0x82ae1f;                   // -> wr_ujnc_COLdrop_68.
      R13 = 0x410;
      R13 = R12 + R13;
      I4 = R13;
      I1 = -0x6efffdac;
      R7 = PASS R6;
.GLOBAL wr_ujnc_COLpj_69.;
wr_ujnc_COLpj_69.:
      R0 = DM(I4, M6);
      R7 = R7 - 1, DM(I1, M4) = R0;
      IF NE JUMP 0x82ae30;                   // -> wr_ujnc_COLpj_69.
      R13 = 0x440;
      R13 = R12 + R13;
      I4 = R13;
      I1 = -0x6efffdb0;
      R7 = PASS R6;
.GLOBAL wr_ujnc_COLdiode_70.;
wr_ujnc_COLdiode_70.:
      R0 = DM(I4, M6);
      R7 = R7 - 1, DM(I1, M4) = R0;
      IF NE JUMP 0x82ae41;                   // -> wr_ujnc_COLdiode_70.
      R0 = 0x3f000000;
      I1 = -0x6efffdbc;
      R7 = PASS R6;
.GLOBAL wr_ujnc_HALVES_71.;
wr_ujnc_HALVES_71.:
      R7 = R7 - 1, DM(I1, M4) = R0;
      IF NE JUMP 0x82ae4f;                   // -> wr_ujnc_HALVES_71.
      R13 = 0x470;
      R13 = R12 + R13;
      I4 = R13;
      I1 = -0x6efffe44;
      R7 = 0x6;
.GLOBAL wr_ujnc_COPY_72.;
wr_ujnc_COPY_72.:
      R0 = DM(I4, M6);
      R1 = DM(I4, M6);
      R2 = DM(I4, M6);
      R3 = DM(I4, M6);
      DM(I1, M6) = R0;
      DM(I1, M6) = R1;
      DM(I1, M6) = R2;
      R7 = R7 - 1, DM(I1, M6) = R3;
      IF NE JUMP 0x82ae60;                   // -> wr_ujnc_COPY_72.
      R0 = DM(-0x6fffa790);
      R0 = TRUNC F0;
      DM(-14, I5) = R0;
      R0 = DM(-14, I5);
      DM(-0x6fffa584) = R0;
      R0 = DM(-0x6fffa7fc);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      DM(-2, I5) = R0;
      R0 = DM(-0x6fffa584);
      R1 = 0x1;
      COMP(R0, R1);
      IF EQ JUMP 0x82ae98;                   // -> wr_ujnc_else_73.
      R0 = DM(-0x6fffa588);
      R1 = 0x42700000;                  // 60.0
      F0 = F0 - F1;
      R1 = DM(-2, I5);
      F0 = F1 + F0;
      DM(-2, I5) = R0;
.GLOBAL wr_ujnc_else_73.;
wr_ujnc_else_73.:
      R0 = DM(-0x6fffa584);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x82aedb;                   // -> wr_ujnc_else_74.
      R0 = DM(51, I2);
      DM(-5, I5) = R0;
      I12 = 0x82aeaa;                        // return address - 1: wr_ujnc_ret_75. - 1
      JUMP 0x82cf47;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_75.;
wr_ujnc_ret_75.:
      DM(-21, I5) = R0;
      M4 = 0xf;
      I4 = -0x6efffde4;
      R0 = DM(7, I2);
.GLOBAL wr_ujnc_OVER_76.;
wr_ujnc_OVER_76.:
      DM(-32, I5) = R0;
      R0 = DM(1, I4);
      R1 = DM(-21, I5);
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      R0 = TRUNC F0;
      R1 = 0x1;
      R0 = MAX(R0, R1);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(13, I5) = R0;
      R0 = DM(-5, I5);
      R1 = DM(13, I5);
      F0 = F0 * F1;
      DM(1, I4) = R0;
      R0 = DM(I4, M4);
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      IF NE JUMP 0x82aeb4;                   // -> wr_ujnc_OVER_76.
      JUMP 0x82af11;                         // -> wr_ujnc_fi_77.
.GLOBAL wr_ujnc_else_74.;
wr_ujnc_else_74.:
      R0 = DM(-0x6fffa584);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x82af11;                   // -> wr_ujnc_else_78.
      R0 = R0 - R0;                     // 0.0
      DM(-25, I5) = R0;
      M4 = 0xf;
      I4 = -0x6efffde4;
      R0 = DM(7, I2);
.GLOBAL wr_ujnc_OVER_79.;
wr_ujnc_OVER_79.:
      DM(-32, I5) = R0;
      R0 = 0x3df5c28f;                  // 0.11999999731779099
      R1 = DM(-25, I5);
      F0 = F0 * F1;
      I12 = 0x82aefb;                        // return address - 1: wr_ujnc_ret_80. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_80.;
wr_ujnc_ret_80.:
      R1 = DM(1, I4);
      F0 = F1 * F0;
      DM(1, I4) = R0;
      R0 = DM(-25, I5);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(-25, I5) = R0;
      R0 = DM(I4, M4);
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      IF NE JUMP 0x82aeee;                   // -> wr_ujnc_OVER_79.
.GLOBAL wr_ujnc_else_78.;
wr_ujnc_else_78.:
.GLOBAL wr_ujnc_fi_77.;
wr_ujnc_fi_77.:
      R0 = DM(-2, I5);
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      I12 = 0x82af1c;                        // return address - 1: wr_ujnc_ret_81. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_81.;
wr_ujnc_ret_81.:
      DM(7, I5) = R0;
      R0 = DM(-0x6fffa7f8);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3e71e3c8;                  // 0.23622047901153564
      F0 = F0 - F1;
      DM(-9, I5) = R0;
      R0 = 0x40000000;                  // 2.0
      R1 = DM(-9, I5);
      F0 = F0 * F1;
      I12 = 0x82af37;                        // return address - 1: wr_ujnc_ret_82. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_82.;
wr_ujnc_ret_82.:
      DM(-23, I5) = R0;
      R0 = -0x40000000;                 // -2.0
      R1 = DM(-9, I5);
      F0 = F0 * F1;
      I12 = 0x82af45;                        // return address - 1: wr_ujnc_ret_83. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_83.;
wr_ujnc_ret_83.:
      R1 = DM(18, I5);
      F0 = F1 * F0;
      DM(18, I5) = R0;
      R0 = DM(-0x6fffa7f4);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3c800000;                  // 0.015625
      F0 = F0 * F1;
      R1 = 0x40400000;                  // 3.0
      F0 = F1 * F0;
      I12 = 0x82af61;                        // return address - 1: wr_ujnc_ret_84. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_84.;
wr_ujnc_ret_84.:
      DM(-30, I5) = R0;
      F4 = DM(7, I5);
      F5 = DM(-30, I5);
      I4 = -0x6efffde4;
      M4 = 0xf;
      R7 = DM(7, I2);
.GLOBAL wr_ujnc_SCALE_85.;
wr_ujnc_SCALE_85.:
      F0 = DM(1, I4);
      F0 = F0 * F4;
      DM(1, I4) = F0;
      F0 = DM(7, I4);
      F0 = F0 * F5;
      DM(7, I4) = F0;
      R0 = DM(I4, M4);
      R7 = R7 - 1;
      IF NE JUMP 0x82af6f;                   // -> wr_ujnc_SCALE_85.
      I4 = -0x6efffe44;
      R7 = 0x8;
.GLOBAL wr_ujnc_LEAK_86.;
wr_ujnc_LEAK_86.:
      F0 = DM(0, I4);
      F0 = F0 * F5;
      DM(I4, M6) = F0;
      R7 = R7 - 1;
      IF NE JUMP 0x82af83;                   // -> wr_ujnc_LEAK_86.
      I12 = 0x82af90;                        // return address - 1: wr_ujnc_rret_87. - 1
      JUMP 0x82bdc4;                         // -> wr_ujnc_rt_j_rows.
.GLOBAL wr_ujnc_rret_87.;
wr_ujnc_rret_87.:
      I12 = 0x82af96;                        // return address - 1: wr_ujnc_rret_88. - 1
      JUMP 0x82bef6;                         // -> wr_ujnc_rt_j_page4.
.GLOBAL wr_ujnc_rret_88.;
wr_ujnc_rret_88.:
      I12 = 0x82af9c;                        // return address - 1: wr_ujnc_rret_89. - 1
      JUMP 0x82c1d1;                         // -> wr_ujnc_rt_j_hit.
.GLOBAL wr_ujnc_rret_89.;
wr_ujnc_rret_89.:
      R12 = DM(10, I5);
      R13 = 0x4d4;
      R12 = R12 + R13;
      I1 = R12;
      R12 = -0x6fffa800;
      I4 = R12;
      R10 = 0x20;
      R11 = 0x1;
.GLOBAL wr_ujnc_loop_90.;
wr_ujnc_loop_90.:
      R0 = DM(I4, M6);
      R10 = R10 - R11, DM(I1, M6) = R0;
      IF NE JUMP 0x82afad;                   // -> wr_ujnc_loop_90.
      R12 = DM(10, I5);
      I4 = R12;
      R0 = DM(-0x6fffa588);
      DM(341, I4) = R0;
      R0 = DM(11, I5);
      DM(342, I4) = R0;
      R0 = DM(20, I5);
      DM(343, I4) = R0;
      R0 = DM(19, I5);
      DM(344, I4) = R0;
      R0 = DM(7, I5);
      DM(345, I4) = R0;
      R0 = DM(-2, I5);
      DM(346, I4) = R0;
      R0 = 0x1;
      DM(308, I4) = R0;
.GLOBAL wr_ujnc_fi_60.;
wr_ujnc_fi_60.:
      F4 = DM(20, I5);
      R5 = 0x0;
      I4 = -0x6efffe64;
      M4 = 0x1;
      R7 = DM(8, I2);
      R6 = 0x8;
      R6 = R6 - R7;
.GLOBAL wr_ujnc_VK_91.;
wr_ujnc_VK_91.:
      F0 = DM(0, I4);
      F0 = F0 * F4;
      DM(I4, M4) = F0;
      R7 = R7 - 1;
      IF NE JUMP 0x82afea;                   // -> wr_ujnc_VK_91.
      R6 = PASS R6;
      IF EQ JUMP 0x82affb;                   // -> wr_ujnc_VE_92.
.GLOBAL wr_ujnc_VZ_93.;
wr_ujnc_VZ_93.:
      DM(I4, M4) = R5;
      R6 = R6 - 1;
      IF NE JUMP 0x82aff6;                   // -> wr_ujnc_VZ_93.
.GLOBAL wr_ujnc_VE_92.;
wr_ujnc_VE_92.:
      I4 = -0x6efffdd8;
      M4 = 0xf;
      R7 = DM(7, I2);
      R6 = 0xc;
      R6 = R6 - R7;
.GLOBAL wr_ujnc_JK_94.;
wr_ujnc_JK_94.:
      F0 = DM(0, I4);
      F0 = F0 * F4;
      DM(I4, M4) = F0;
      R7 = R7 - 1;
      IF NE JUMP 0x82b005;                   // -> wr_ujnc_JK_94.
      R6 = PASS R6;
      IF EQ JUMP 0x82b016;                   // -> wr_ujnc_JE_95.
.GLOBAL wr_ujnc_JZ_96.;
wr_ujnc_JZ_96.:
      DM(I4, M4) = R5;
      R6 = R6 - 1;
      IF NE JUMP 0x82b011;                   // -> wr_ujnc_JZ_96.
.GLOBAL wr_ujnc_JE_95.;
wr_ujnc_JE_95.:
      I4 = -0x6efffdd4;
      M4 = 0xd;
      R0 = 0x3f800000;
      R7 = 0xc;
.GLOBAL wr_ujnc_REST_97.;
wr_ujnc_REST_97.:
      DM(I4, M6) = R5;
      DM(I4, M6) = R0;
      DM(I4, M4) = R5;
      R7 = R7 - 1;
      IF NE JUMP 0x82b020;                   // -> wr_ujnc_REST_97.
      R0 = DM(19, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x82b035;                   // -> wr_ujnc_else_98.
      R0 = DM(18, I2);
      R1 = DM(19, I5);
      F0 = F0 + F1;
      DM(18, I2) = R0;
.GLOBAL wr_ujnc_else_98.;
wr_ujnc_else_98.:
      R0 = 0x1;
      DM(0, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(5, I2) = R0;
      DM(304, I5) = R0;
      DM(6, I2) = R0;
      DM(257, I5) = R0;
      DM(251, I5) = R0;
      DM(305, I5) = R0;
      DM(306, I5) = R0;
      DM(307, I5) = R0;
      DM(308, I5) = R0;
      DM(309, I5) = R0;
      DM(312, I5) = R0;
      DM(313, I5) = R0;
      DM(314, I5) = R0;
      R0 = 0x1;
      DM(310, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(311, I5) = R0;
      R0 = DM(324, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x82b077;                   // -> wr_ujnc_else_99.
      I12 = 0x82b076;                        // return address - 1: wr_ujnc_rret_100. - 1
      JUMP 0x82c2ec;                         // -> wr_ujnc_rt_j_metal.
.GLOBAL wr_ujnc_rret_100.;
wr_ujnc_rret_100.:
.GLOBAL wr_ujnc_else_99.;
wr_ujnc_else_99.:
      R0 = DM(324, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x82b090;                   // -> wr_ujnc_else_101.
      R0 = DM(-0x6fffa7e4);
      R1 = 0x42c00000;                  // 96.0
      COMP(F0, F1);
      IF LE JUMP 0x82b090;                   // -> wr_ujnc_else_102.
      I12 = 0x82b08f;                        // return address - 1: wr_ujnc_rret_103. - 1
      JUMP 0x82c6bf;                         // -> wr_ujnc_rt_j_snoise.
.GLOBAL wr_ujnc_rret_103.;
wr_ujnc_rret_103.:
.GLOBAL wr_ujnc_else_102.;
wr_ujnc_else_102.:
.GLOBAL wr_ujnc_else_101.;
wr_ujnc_else_101.:
      R0 = DM(324, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x82b0a9;                   // -> wr_ujnc_else_104.
      R0 = DM(-0x6fffa7ec);
      R1 = 0x42800000;                  // 64.0
      COMP(F0, F1);
      IF LE JUMP 0x82b0a9;                   // -> wr_ujnc_else_105.
      I12 = 0x82b0a8;                        // return address - 1: wr_ujnc_rret_106. - 1
      JUMP 0x82c774;                         // -> wr_ujnc_rt_j_hands.
.GLOBAL wr_ujnc_rret_106.;
wr_ujnc_rret_106.:
.GLOBAL wr_ujnc_else_105.;
wr_ujnc_else_105.:
.GLOBAL wr_ujnc_else_104.;
wr_ujnc_else_104.:
      R0 = DM(324, I5);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0x82b0c2;                   // -> wr_ujnc_else_107.
      R0 = DM(-0x6fffa7e4);
      R1 = 0x42c00000;                  // 96.0
      COMP(F0, F1);
      IF LE JUMP 0x82b0c2;                   // -> wr_ujnc_else_108.
      I12 = 0x82b0c1;                        // return address - 1: wr_ujnc_rret_109. - 1
      JUMP 0x82c8da;                         // -> wr_ujnc_rt_j_plunk.
.GLOBAL wr_ujnc_rret_109.;
wr_ujnc_rret_109.:
.GLOBAL wr_ujnc_else_108.;
wr_ujnc_else_108.:
.GLOBAL wr_ujnc_else_107.;
wr_ujnc_else_107.:
      I12 = DM(-64, I5);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_rt_j_render.;
wr_ujnc_rt_j_render.:
      DM(-63, I5) = I12;                // the return address, in its own word
      R0 = DM(257, I5);
      R0 = PASS R0;
      IF NE JUMP 0x82b17c;                   // -> wr_ujnc_else_110.
      R0 = DM(304, I5);
      R0 = PASS R0;
      IF NE JUMP 0x82b17c;                   // -> wr_ujnc_else_111.
      R8 = 0x0;
      I4 = -0x6efffe64;
      R7 = DM(8, I2);
      R12 = 0x0;
.GLOBAL wr_ujnc_VS_112.;
wr_ujnc_VS_112.:
      F0 = DM(I4, M6);
      F0 = F0 * F0;
      F8 = F8 + F0;
      R7 = R7 - 1;
      IF NE JUMP 0x82b0df;                   // -> wr_ujnc_VS_112.
      I4 = -0x6efffdd8;
      M4 = 0xf;
      R7 = DM(7, I2);
.GLOBAL wr_ujnc_JS_113.;
wr_ujnc_JS_113.:
      F0 = DM(I4, M4);
      F0 = F0 * F0;
      F8 = F8 + F0;
      R7 = R7 - 1;
      IF NE JUMP 0x82b0ed;                   // -> wr_ujnc_JS_113.
      DM(-27, I5) = R8;
      R0 = 0x3f800000;                  // 1.0
      DM(-4, I5) = R0;
      R0 = DM(5, I2);
      R1 = DM(9, I2);
      COMP(R0, R1);
      IF GT JUMP 0x82b10e;                   // -> wr_ujnc_else_114.
      R0 = DM(-27, I5);
      R1 = 0x2b8cbccc;                  // 9.999999960041972e-13
      F0 = F0 + F1;
      DM(6, I2) = R0;
      JUMP 0x82b121;                         // -> wr_ujnc_fi_115.
.GLOBAL wr_ujnc_else_114.;
wr_ujnc_else_114.:
      R0 = DM(6, I2);
      I12 = 0x82b115;                        // return address - 1: wr_ujnc_ret_116. - 1
      JUMP 0x82cf47;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_116.;
wr_ujnc_ret_116.:
      R1 = DM(-27, I5);
      F0 = F1 * F0;
      R1 = 0x40800000;                  // 4.0
      F0 = MIN(F0, F1);
      DM(-4, I5) = R0;
.GLOBAL wr_ujnc_fi_115.;
wr_ujnc_fi_115.:
      R0 = 0x1;
      DM(304, I5) = R0;
      M4 = 0xf;
      I4 = -0x6efffde4;
      R0 = DM(7, I2);
.GLOBAL wr_ujnc_OVER_117.;
wr_ujnc_OVER_117.:
      DM(-32, I5) = R0;
      R0 = DM(8, I4);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x82b13a;                   // -> wr_ujnc_else_118.
      R0 = R0 - R0;                     // 0
      DM(304, I5) = R0;
.GLOBAL wr_ujnc_else_118.;
wr_ujnc_else_118.:
      R0 = DM(8, I4);
      R1 = DM(-4, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(1, I4);
      F0 = F1 * F0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(6, I5) = R0;
      R0 = DM(323, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82b15d;                   // -> wr_ujnc_else_119.
      R0 = DM(6, I5);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(6, I5) = R0;
.GLOBAL wr_ujnc_else_119.;
wr_ujnc_else_119.:
      R0 = DM(6, I5);
      I12 = 0x82b164;                        // return address - 1: wr_ujnc_ret_120. - 1
      JUMP 0x82cfb6;                         // -> wr_ujnc_sub_o_sint.
.GLOBAL wr_ujnc_ret_120.;
wr_ujnc_ret_120.:
      DM(6, I4) = R0;
      R0 = DM(6, I5);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 + F1;
      I12 = 0x82b172;                        // return address - 1: wr_ujnc_ret_121. - 1
      JUMP 0x82cfb6;                         // -> wr_ujnc_sub_o_sint.
.GLOBAL wr_ujnc_ret_121.;
wr_ujnc_ret_121.:
      DM(5, I4) = R0;
      R0 = DM(I4, M4);
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      IF NE JUMP 0x82b12d;                   // -> wr_ujnc_OVER_117.
.GLOBAL wr_ujnc_else_111.;
wr_ujnc_else_111.:
.GLOBAL wr_ujnc_else_110.;
wr_ujnc_else_110.:
      R0 = DM(5, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82b198;                   // -> wr_ujnc_else_122.
      R12 = DM(10, I5);
      I1 = R12;
      I4 = -0x6efffeac;
      R7 = 0x4d;
.GLOBAL wr_ujnc_COPY_123.;
wr_ujnc_COPY_123.:
      R0 = DM(I4, M6);
      R1 = DM(I4, M6);
      R2 = DM(I4, M6);
      R3 = DM(I4, M6);
      DM(I1, M6) = R0;
      DM(I1, M6) = R1;
      DM(I1, M6) = R2;
      R7 = R7 - 1, DM(I1, M6) = R3;
      IF NE JUMP 0x82b18b;                   // -> wr_ujnc_COPY_123.
.GLOBAL wr_ujnc_else_122.;
wr_ujnc_else_122.:
      R0 = DM(251, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82b201;                   // -> wr_ujnc_else_124.
      R0 = DM(307, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x82b201;                   // -> wr_ujnc_else_125.
      R0 = DM(264, I5);
      R1 = DM(307, I5);
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(264, I5) = R0;
      R0 = DM(265, I5);
      R1 = DM(307, I5);
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(265, I5) = R0;
      R0 = DM(266, I5);
      R1 = DM(307, I5);
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(266, I5) = R0;
      R0 = DM(267, I5);
      R1 = DM(307, I5);
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(267, I5) = R0;
      R0 = DM(268, I5);
      R1 = DM(307, I5);
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(268, I5) = R0;
      R0 = DM(269, I5);
      R1 = DM(307, I5);
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(269, I5) = R0;
.GLOBAL wr_ujnc_else_125.;
wr_ujnc_else_125.:
.GLOBAL wr_ujnc_else_124.;
wr_ujnc_else_124.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      I0 = -0x6efffeac;
      R0 = DM(0, I1);
      I4 = R0;
      DM(-13, I5) = R0;
      R0 = 0x0;
      DM(-4, I5) = R0;
      DM(-0x6efffa0c) = R0;
      DM(-0x6efffa00) = R0;
      R0 = DM(-0x6efffa08);
      DM(-7, I5) = R0;
      R0 = 0x3f000000;
      DM(-5, I0) = R0;
      R0 = 0x40800000;
      DM(-3, I0) = R0;
      R0 = 0x40000000;
      DM(-2, I0) = R0;
      R0 = 0x0;
      DM(-4, I0) = R0;
      R2 = DM(-0x6efffb14);
      R9 = 0x82ba20;                         // return address - 1: wr_ujnc_LIMIT_126. - 1
      R1 = 0x82bae1;                         // return address - 1: wr_ujnc_METAL_127. - 1
      R2 = PASS R2;
      IF NE R9 = PASS R1;
      R3 = DM(-0x6efff9f4);
      R1 = 0x82babc;                         // return address - 1: wr_ujnc_SHIFT_128. - 1
      R3 = PASS R3;
      IF NE R9 = PASS R1;
      DM(-35, I5) = R9;
      R1 = DM(-0x6efffafc);
      R3 = LSHIFT R3 BY 1;
      R1 = PASS R1;
      IF NE R3 = PASS R1;
      DM(-17, I5) = R3;
      R0 = DM(9, I0);
      R1 = 0x0;
      F12 = FLOAT R0 BY R1;
      R11 = 0x7ef311c7;
      R1 = R11 - R12;
      R6 = 0x40000000;
      F13 = F12 * F1;
      F13 = F6 - F13;
      F1 = F1 * F13;
      F13 = F12 * F1;
      F13 = F6 - F13;
      F1 = F1 * F13;
      F13 = F12 * F1;
      F13 = F6 - F13;
      F1 = F1 * F13;
      DM(-3, I5) = F1;
      R13 = -0x6efffde0;
      R5 = -0x6efffe64;
      M4 = 0xf;
      R7 = DM(7, I0);
      R3 = DM(10, I0);
      R9 = 0x82b442;                         // return address - 1: wr_ujnc_OFF_129. - 1
      R1 = 0x82b4b1;                         // return address - 1: wr_ujnc_OFFt_130. - 1
      R3 = PASS R3;
      IF NE R9 = PASS R1;
      DM(-18, I5) = R9;
      R9 = 0x82b6d0;                         // return address - 1: wr_ujnc_OFFd_131. - 1
      R1 = 0x82b73f;                         // return address - 1: wr_ujnc_OFFdt_132. - 1
      R3 = PASS R3;
      IF NE R9 = PASS R1;
      DM(-15, I5) = R9;
      R6 = -0x6efffef8;
      IF EQ JUMP 0x82b2af;                   // -> wr_ujnc_LINKED_133.
      R6 = -0x6efffef0;
      R9 = 0x82b95e;                         // return address - 1: wr_ujnc_TRANS_134. - 1
      DM(2, I5) = R9;
.GLOBAL wr_ujnc_LINKED_133.;
wr_ujnc_LINKED_133.:
      I2 = R13;
      R2 = 0x3c;
.GLOBAL wr_ujnc_ONE_135.;
wr_ujnc_ONE_135.:
      I3 = R6;
      DM(7, I2) = R6;
      F1 = DM(10, I2);
      F1 = PASS F1;
      IF LE JUMP 0x82b300;                   // -> wr_ujnc_NONE_136.
      R1 = DM(12, I2);
      R1 = PASS R1;
      R1 = DM(3, I2);
      IF NE JUMP 0x82b2e3;                   // -> wr_ujnc_DIODE_137.
      R1 = PASS R1;
      IF NE JUMP 0x82b2d6;                   // -> wr_ujnc_LIVE_138.
      R9 = DM(-18, I5);
      R3 = PASS R3;
      IF EQ JUMP 0x82b316;                   // -> wr_ujnc_SET_139.
      R8 = 0x82b523;                         // return address - 1: wr_ujnc_OFFtn_140. - 1
      JUMP 0x82b30a;                         // -> wr_ujnc_NODE_141.
.GLOBAL wr_ujnc_LIVE_138.;
wr_ujnc_LIVE_138.:
      R9 = 0x82b5cf;                         // return address - 1: wr_ujnc_ON_142. - 1
      R3 = PASS R3;
      IF EQ JUMP 0x82b316;                   // -> wr_ujnc_SET_139.
      R8 = 0x82b631;                         // return address - 1: wr_ujnc_ONn_143. - 1
      JUMP 0x82b30a;                         // -> wr_ujnc_NODE_141.
.GLOBAL wr_ujnc_DIODE_137.;
wr_ujnc_DIODE_137.:
      R1 = PASS R1;
      IF NE JUMP 0x82b2f3;                   // -> wr_ujnc_DLIVE_144.
      R9 = DM(-15, I5);
      R3 = PASS R3;
      IF EQ JUMP 0x82b316;                   // -> wr_ujnc_SET_139.
      R8 = 0x82b7b1;                         // return address - 1: wr_ujnc_OFFdtn_145. - 1
      JUMP 0x82b30a;                         // -> wr_ujnc_NODE_141.
.GLOBAL wr_ujnc_DLIVE_144.;
wr_ujnc_DLIVE_144.:
      R9 = 0x82b85d;                         // return address - 1: wr_ujnc_ONd_146. - 1
      R3 = PASS R3;
      IF EQ JUMP 0x82b316;                   // -> wr_ujnc_SET_139.
      R8 = 0x82b8bf;                         // return address - 1: wr_ujnc_ONdn_147. - 1
      JUMP 0x82b30a;                         // -> wr_ujnc_NODE_141.
.GLOBAL wr_ujnc_NONE_136.;
wr_ujnc_NONE_136.:
      R9 = 0x82b3dc;                         // return address - 1: wr_ujnc_PLAIN_148. - 1
      R3 = PASS R3;
      IF EQ JUMP 0x82b316;                   // -> wr_ujnc_SET_139.
      R8 = 0x82b400;                         // return address - 1: wr_ujnc_PLAINn_149. - 1
.GLOBAL wr_ujnc_NODE_141.;
wr_ujnc_NODE_141.:
      R1 = DM(-1, I2);
      COMP(R1, R5);
      IF EQ R9 = PASS R8;
      R1 = DM(1, I2);
      COMP(R1, R5);
      IF EQ R9 = PASS R8;
.GLOBAL wr_ujnc_SET_139.;
wr_ujnc_SET_139.:
      DM(0, I3) = R9;
      R6 = PASS R13;
      R13 = R13 + R2;
      R1 = DM(I2, M4);
      R7 = R7 - 1;
      IF NE JUMP 0x82b2b3;                   // -> wr_ujnc_ONE_135.
      R9 = 0x82b980;                         // return address - 1: wr_ujnc_EXIT_150. - 1
      I3 = R6;
      DM(0, I3) = R9;
.GLOBAL wr_ujnc_GROUP_151.;
wr_ujnc_GROUP_151.:
      R0 = DM(5, I0);
      DM(-34, I5) = R0;
      R0 = DM(-34, I5);
      R1 = 0x3;
      R0 = R0 AND R1;
      IF NE JUMP 0x82b359;                   // -> wr_ujnc_else_152.
      R0 = DM(320, I5);
      R0 = PASS R0;
      IF NE JUMP 0x82b359;                   // -> wr_ujnc_else_153.
      R8 = EMUCLK;                      // the deadline
      R9 = DM(0x2de13c);
      R8 = R8 - R9;
      R10 = DM(0x2de000);
      R11 = DM(0x2de000);
      R10 = MAX(R10, R11);
      COMP(R8, R10);
      IF LE JUMP 0x82b359;                   // -> wr_ujnc_else_154.
      R13 = DM(0x26fe90);
      R12 = 0x1;
      R13 = R13 + R12;
      DM(0x26fe90) = R13;
      R0 = 0x1;
      DM(320, I5) = R0;
.GLOBAL wr_ujnc_else_154.;
wr_ujnc_else_154.:
.GLOBAL wr_ujnc_else_153.;
wr_ujnc_else_153.:
.GLOBAL wr_ujnc_else_152.;
wr_ujnc_else_152.:
      R0 = DM(-0x6efffa00);
      R0 = PASS R0;
      IF NE JUMP 0x82bd36;                   // -> wr_ujnc_DEAD_155.
.GLOBAL wr_ujnc_SAMPLE_156.;
wr_ujnc_SAMPLE_156.:
      R2 = DM(-17, I5);
      R2 = PASS R2;
      R0 = DM(5, I0);
      IF NE JUMP 0x82ba88;                   // -> wr_ujnc_SPECIAL_157.
.GLOBAL wr_ujnc_NET_158.;
wr_ujnc_NET_158.:
      R1 = DM(9, I0);
      COMP(R0, R1);
      IF GE JUMP 0x82b3bb;                   // -> wr_ujnc_BRANCHES_159.
      R1 = 0x0;
      F0 = FLOAT R0 BY R1;
      R4 = 0x3f000000;
      F0 = F0 + F4;
      F1 = DM(-3, I5);
      F0 = F0 * F1;
      F15 = F0 * F4;
      R1 = 0x3e800000;
      COMP(F15, F1);
      IF GT F15 = F4 - F15;
      R1 = 0x40c90fdb;
      F15 = F15 * F1;
      F14 = F15 * F15;
      R13 = -0x4d28cdd5;
      F13 = F13 * F14;
      R12 = 0x3638ef1d;
      F13 = F13 + F12;
      F13 = F13 * F14;
      R12 = -0x46aff2ff;
      F13 = F13 + F12;
      F13 = F13 * F14;
      R12 = 0x3c088889;
      F13 = F13 + F12;
      F13 = F13 * F14;
      R12 = -0x41d55555;
      F13 = F13 + F12;
      F14 = F15 * F14;
      F14 = F14 * F13;
      F15 = F15 + F14;
      F15 = F15 * F15;
      F4 = DM(15, I0);
      F4 = F15 * F4;
      I1 = -0x6efffe64;
      R7 = DM(8, I0);
      F0 = DM(16, I1);
.GLOBAL wr_ujnc_GIVE_160.;
wr_ujnc_GIVE_160.:
      F12 = F0 * F4, F8 = DM(0, I1);
      F8 = F8 + F12, F0 = DM(17, I1);
      R7 = R7 - 1, DM(I1, M6) = F8;
      IF NE JUMP 0x82b3af;                   // -> wr_ujnc_GIVE_160.
.GLOBAL wr_ujnc_BRANCHES_159.;
wr_ujnc_BRANCHES_159.:
      I2 = -0x6efffde0;
      R4 = 0x3f3504f3;
      R11 = 0x3f800000;
      R12 = -0x1f;
      R14 = 0x0;
      I3 = DM(-1, I2);
      I1 = DM(1, I2);
      F3 = DM(2, I2);
      F6 = DM(6, I2);
      F3 = F3 * F6, F6 = DM(5, I2);
      F5 = DM(4, I2);
      F0 = DM(-13, I2);
      R10 = DM(4, I0);
      I12 = DM(2, I5);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_PLAIN_148.;
wr_ujnc_PLAIN_148.:
      F8 = DM(0, I3);
      F15 = DM(0, I1);
      F13 = F3 * F6, F0 = F8 + F15, F1 = F8 - F15, DM(-13, I2) = F0;
      F2 = F1 * F4, I12 = DM(I2, M4);
      F8 = F2 * F5;
      F9 = F2 * F6, F15 = F8 - F13, F6 = DM(5, I2);
      F8 = F0 * F4, F7 = DM(6, I2);
      F13 = F3 * F5, F0 = F8 + F15, F1 = F8 - F15, F3 = DM(2, I2);
      F8 = F0 * F4, F0 = F9 + F13, F5 = DM(4, I2);
      F15 = F1 * F4, DM(0, I3) = F8;
      F3 = F3 * F7, DM(0, I1) = F15;
      I3 = DM(-1, I2);
      I1 = DM(1, I2);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_PLAINn_149.;
wr_ujnc_PLAINn_149.:
      F8 = DM(0, I3);
      F15 = DM(0, I1);
      F13 = F3 * F6, F0 = F8 + F15, F1 = F8 - F15, DM(-13, I2) = F0;
      F2 = F1 * F4, I12 = DM(I2, M4);
      F8 = F2 * F5;
      F9 = F2 * F6, F15 = F8 - F13, F6 = DM(5, I2);
      F8 = F0 * F4, F7 = DM(6, I2);
      F13 = F3 * F5, F0 = F8 + F15, F1 = F8 - F15, F3 = DM(2, I2);
      F8 = F0 * F4, F0 = F9 + F13, F5 = DM(4, I2);
      F15 = F1 * F4, DM(0, I3) = F8;
      F3 = F3 * F7, DM(0, I1) = F15;
      F7 = DM(18, I0);
      F7 = ABS F7, F15 = DM(-3, I0);
      F7 = F7 * F15;
      F7 = F11 + F7, F15 = DM(-2, I0);
      R9 = 0x7ef311c7;
      R9 = R9 - R7;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      DM(-4, I0) = F9;
      I3 = DM(-1, I2);
      I1 = DM(1, I2);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_OFF_129.;
wr_ujnc_OFF_129.:
      R9 = LSHIFT R10 BY 13;
      R10 = R10 XOR R9, F8 = DM(0, I3);
      R9 = LSHIFT R10 BY -17;
      R10 = R10 XOR R9, F15 = DM(0, I1);
      F13 = F3 * F6, F0 = F8 + F15, F1 = F8 - F15, DM(-13, I2) = F0;
      F2 = F1 * F4, I12 = DM(I2, M4);
      R9 = LSHIFT R10 BY 5;
      R10 = R10 XOR R9, F7 = DM(-4, I2);
      F8 = F2 * F5, F1 = FLOAT R10 BY R12;
      F9 = F2 * F6, F15 = F8 - F13, F2 = DM(-7, I2);
      F13 = F1 * F7, F6 = DM(6, I2);
      F8 = F0 * F4, F7 = F11 + F13;
      F13 = F3 * F5, F0 = F8 + F15, F1 = F8 - F15, F3 = DM(2, I2);
      F8 = F0 * F4, F0 = F9 + F13, F5 = DM(4, I2);
      F15 = F1 * F4, DM(0, I3) = F8;
      F1 = F2 * F7, F8 = F8 - F15, DM(0, I1) = F15;
      F8 = ABS F8, I3 = DM(M7, I2);
      F3 = F3 * F6, F6 = DM(5, I2);
      COMP(F8, F1), I1 = DM(M6, I2);
      IF GT JUMP 0x82b481;                   // -> wr_ujnc_FIRE_161.
      JUMP (M14, I12);
.GLOBAL wr_ujnc_FIRE_161.;
wr_ujnc_FIRE_161.:
      R9 = 0x1;
      DM(-12, I2) = R9;
      I3 = DM(-8, I2);
      R9 = 0x82b5cf;                         // return address - 1: wr_ujnc_ON_142. - 1
      DM(0, I3) = R9;
      F13 = DM(-6, I2);
      F9 = F8 - F13;
      IF LE JUMP 0x82b4ac;                   // -> wr_ujnc_LIT_162.
      I3 = DM(-16, I2);
      I1 = DM(-14, I2);
      F8 = DM(0, I3);
      F15 = DM(0, I1);
      F2 = F8 - F15;
      F7 = DM(-5, I0);
      F2 = F2 * F7;
      F7 = DM(-5, I2);
      F9 = F9 * F7;
      F2 = CLIP F2 BY F9;
      F8 = F8 - F2;
      F15 = F15 + F2, DM(0, I3) = F8;
      F14 = F14 + F2, DM(0, I1) = F15;
.GLOBAL wr_ujnc_LIT_162.;
wr_ujnc_LIT_162.:
      I3 = DM(-1, I2);
      I1 = DM(1, I2);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_OFFt_130.;
wr_ujnc_OFFt_130.:
      R9 = LSHIFT R10 BY 13;
      R10 = R10 XOR R9, F8 = DM(0, I3);
      R9 = LSHIFT R10 BY -17;
      R10 = R10 XOR R9, F15 = DM(0, I1);
      F13 = F3 * F6, F0 = F8 + F15, F1 = F8 - F15, DM(-13, I2) = F0;
      F2 = F1 * F4, I12 = DM(I2, M4);
      R9 = LSHIFT R10 BY 5;
      R10 = R10 XOR R9, F7 = DM(-4, I2);
      F8 = F2 * F5, F1 = FLOAT R10 BY R12;
      F9 = F2 * F6, F15 = F8 - F13, F2 = DM(-7, I2);
      F13 = F1 * F7, F6 = DM(6, I2);
      F8 = F0 * F4, F7 = F11 + F13;
      F13 = F3 * F5, F0 = F8 + F15, F1 = F8 - F15, F3 = DM(2, I2);
      F8 = F0 * F4, F0 = F9 + F13, F5 = DM(4, I2);
      F15 = F1 * F4, DM(0, I3) = F8;
      F1 = F2 * F7, F8 = F8 - F15, DM(0, I1) = F15;
      F8 = ABS F8, F7 = DM(-4, I0);
      F1 = F1 * F7, I3 = DM(M7, I2);
      F3 = F3 * F6, F6 = DM(5, I2);
      COMP(F8, F1), I1 = DM(M6, I2);
      IF GT JUMP 0x82b4f3;                   // -> wr_ujnc_FIREt_163.
      JUMP (M14, I12);
.GLOBAL wr_ujnc_FIREt_163.;
wr_ujnc_FIREt_163.:
      R9 = 0x1;
      DM(-12, I2) = R9;
      I3 = DM(-8, I2);
      R9 = 0x82b5cf;                         // return address - 1: wr_ujnc_ON_142. - 1
      DM(0, I3) = R9;
      F13 = DM(-6, I2);
      F9 = F8 - F13;
      IF LE JUMP 0x82b51e;                   // -> wr_ujnc_LITt_164.
      I3 = DM(-16, I2);
      I1 = DM(-14, I2);
      F8 = DM(0, I3);
      F15 = DM(0, I1);
      F2 = F8 - F15;
      F7 = DM(-5, I0);
      F2 = F2 * F7;
      F7 = DM(-5, I2);
      F9 = F9 * F7;
      F2 = CLIP F2 BY F9;
      F8 = F8 - F2;
      F15 = F15 + F2, DM(0, I3) = F8;
      F14 = F14 + F2, DM(0, I1) = F15;
.GLOBAL wr_ujnc_LITt_164.;
wr_ujnc_LITt_164.:
      I3 = DM(-1, I2);
      I1 = DM(1, I2);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_OFFtn_140.;
wr_ujnc_OFFtn_140.:
      R9 = LSHIFT R10 BY 13;
      R10 = R10 XOR R9, F8 = DM(0, I3);
      R9 = LSHIFT R10 BY -17;
      R10 = R10 XOR R9, F15 = DM(0, I1);
      F13 = F3 * F6, F0 = F8 + F15, F1 = F8 - F15, DM(-13, I2) = F0;
      F2 = F1 * F4, I12 = DM(I2, M4);
      R9 = LSHIFT R10 BY 5;
      R10 = R10 XOR R9, F7 = DM(-4, I2);
      F8 = F2 * F5, F1 = FLOAT R10 BY R12;
      F9 = F2 * F6, F15 = F8 - F13, F2 = DM(-7, I2);
      F13 = F1 * F7, F6 = DM(6, I2);
      F8 = F0 * F4, F7 = F11 + F13;
      F13 = F3 * F5, F0 = F8 + F15, F1 = F8 - F15, F3 = DM(2, I2);
      F8 = F0 * F4, F0 = F9 + F13, F5 = DM(4, I2);
      F15 = F1 * F4, DM(0, I3) = F8;
      F1 = F2 * F7, F8 = F8 - F15, DM(0, I1) = F15;
      F8 = ABS F8, I3 = DM(M7, I2);
      F7 = DM(18, I0);
      F7 = ABS F7, F15 = DM(-3, I0);
      F7 = F7 * F15;
      F7 = F11 + F7, F15 = DM(-2, I0);
      R9 = 0x7ef311c7;
      R9 = R9 - R7;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      DM(-4, I0) = F9;
      F1 = F1 * F9;
      F3 = F3 * F6, F6 = DM(5, I2);
      COMP(F8, F1), I1 = DM(M6, I2);
      IF GT JUMP 0x82b581;                   // -> wr_ujnc_FIREtn_165.
      JUMP (M14, I12);
.GLOBAL wr_ujnc_FIREtn_165.;
wr_ujnc_FIREtn_165.:
      R9 = 0x1;
      DM(-12, I2) = R9;
      I3 = DM(-8, I2);
      R9 = 0x82b631;                         // return address - 1: wr_ujnc_ONn_143. - 1
      DM(0, I3) = R9;
      F13 = DM(-6, I2);
      F9 = F8 - F13;
      IF LE JUMP 0x82b5ca;                   // -> wr_ujnc_LITtn_166.
      I3 = DM(-16, I2);
      I1 = DM(-14, I2);
      F8 = DM(0, I3);
      F15 = DM(0, I1);
      F2 = F8 - F15;
      F7 = DM(-5, I0);
      F2 = F2 * F7;
      F7 = DM(-5, I2);
      F9 = F9 * F7;
      F2 = CLIP F2 BY F9;
      F8 = F8 - F2;
      F15 = F15 + F2, DM(0, I3) = F8;
      F14 = F14 + F2, DM(0, I1) = F15;
      F7 = DM(18, I0);
      F7 = ABS F7, F15 = DM(-3, I0);
      F7 = F7 * F15;
      F7 = F11 + F7, F15 = DM(-2, I0);
      R9 = 0x7ef311c7;
      R9 = R9 - R7;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      DM(-4, I0) = F9;
.GLOBAL wr_ujnc_LITtn_166.;
wr_ujnc_LITtn_166.:
      I3 = DM(-1, I2);
      I1 = DM(1, I2);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_ON_142.;
wr_ujnc_ON_142.:
      R9 = LSHIFT R10 BY 13;
      R10 = R10 XOR R9, F8 = DM(0, I3);
      R9 = LSHIFT R10 BY -17;
      R10 = R10 XOR R9, F15 = DM(0, I1);
      F13 = F3 * F6, F0 = F8 + F15, F1 = F8 - F15, DM(-13, I2) = F0;
      F2 = F1 * F4, I12 = DM(I2, M4);
      F8 = F2 * F5, F7 = DM(-5, I0);
      F9 = F2 * F6, F15 = F8 - F13, F6 = DM(5, I2);
      F8 = F0 * F4;
      F13 = F3 * F5, F0 = F8 + F15, F1 = F8 - F15, F3 = DM(2, I2);
      F8 = F0 * F4, F0 = F9 + F13, F5 = DM(4, I2);
      F15 = F1 * F4, F13 = DM(-6, I2);
      F2 = F8 - F15;
      F9 = ABS F2;
      F2 = F2 * F7, F9 = F9 - F13, F7 = DM(-5, I2);
      IF LE JUMP 0x82b614;                   // -> wr_ujnc_REST_167.
      R1 = LSHIFT R10 BY 5;
      F9 = F9 * F7, F7 = DM(6, I2);
      F2 = CLIP F2 BY F9;
      F8 = F8 - F2;
      F15 = F15 + F2, DM(0, I3) = F8;
      R10 = R10 XOR R1, DM(0, I1) = F15;
      F14 = F14 + F2, I3 = DM(M7, I2);
      F3 = F3 * F7, I1 = DM(M6, I2);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_REST_167.;
wr_ujnc_REST_167.:
      DM(0, I3) = F8;
      DM(0, I1) = F15;
      IF EQ JUMP 0x82b625;                   // -> wr_ujnc_HELD_168.
      R9 = 0x0;
      DM(-12, I2) = R9;
      I3 = DM(-8, I2);
      R9 = DM(-18, I5);
      DM(0, I3) = R9;
.GLOBAL wr_ujnc_HELD_168.;
wr_ujnc_HELD_168.:
      R1 = LSHIFT R10 BY 5;
      R10 = R10 XOR R1, I3 = DM(M7, I2);
      F7 = DM(6, I2);
      F3 = F3 * F7, I1 = DM(M6, I2);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_ONn_143.;
wr_ujnc_ONn_143.:
      R9 = LSHIFT R10 BY 13;
      R10 = R10 XOR R9, F8 = DM(0, I3);
      R9 = LSHIFT R10 BY -17;
      R10 = R10 XOR R9, F15 = DM(0, I1);
      F13 = F3 * F6, F0 = F8 + F15, F1 = F8 - F15, DM(-13, I2) = F0;
      F2 = F1 * F4, I12 = DM(I2, M4);
      F8 = F2 * F5, F7 = DM(-5, I0);
      F9 = F2 * F6, F15 = F8 - F13, F6 = DM(5, I2);
      F8 = F0 * F4;
      F13 = F3 * F5, F0 = F8 + F15, F1 = F8 - F15, F3 = DM(2, I2);
      F8 = F0 * F4, F0 = F9 + F13, F5 = DM(4, I2);
      F15 = F1 * F4, F13 = DM(-6, I2);
      F2 = F8 - F15;
      F9 = ABS F2;
      F2 = F2 * F7, F9 = F9 - F13, F7 = DM(-5, I2);
      IF LE JUMP 0x82b694;                   // -> wr_ujnc_RESTn_169.
      R1 = LSHIFT R10 BY 5;
      F9 = F9 * F7, F7 = DM(6, I2);
      F2 = CLIP F2 BY F9;
      F8 = F8 - F2;
      F15 = F15 + F2, DM(0, I3) = F8;
      R10 = R10 XOR R1, DM(0, I1) = F15;
      F14 = F14 + F2, I3 = DM(M7, I2);
      F3 = F3 * F7, I1 = DM(M6, I2);
      F7 = DM(18, I0);
      F7 = ABS F7, F15 = DM(-3, I0);
      F7 = F7 * F15;
      F7 = F11 + F7, F15 = DM(-2, I0);
      R9 = 0x7ef311c7;
      R9 = R9 - R7;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      DM(-4, I0) = F9;
      JUMP (M14, I12);
.GLOBAL wr_ujnc_RESTn_169.;
wr_ujnc_RESTn_169.:
      DM(0, I3) = F8;
      DM(0, I1) = F15;
      IF EQ JUMP 0x82b6a6;                   // -> wr_ujnc_HELDn_170.
      R9 = 0x0;
      DM(-12, I2) = R9;
      I3 = DM(-8, I2);
      R9 = 0x82b523;                         // return address - 1: wr_ujnc_OFFtn_140. - 1
      DM(0, I3) = R9;
.GLOBAL wr_ujnc_HELDn_170.;
wr_ujnc_HELDn_170.:
      R1 = LSHIFT R10 BY 5;
      R10 = R10 XOR R1, I3 = DM(M7, I2);
      F7 = DM(6, I2);
      F3 = F3 * F7, I1 = DM(M6, I2);
      F7 = DM(18, I0);
      F7 = ABS F7, F15 = DM(-3, I0);
      F7 = F7 * F15;
      F7 = F11 + F7, F15 = DM(-2, I0);
      R9 = 0x7ef311c7;
      R9 = R9 - R7;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      DM(-4, I0) = F9;
      JUMP (M14, I12);
.GLOBAL wr_ujnc_OFFd_131.;
wr_ujnc_OFFd_131.:
      R9 = LSHIFT R10 BY 13;
      R10 = R10 XOR R9, F8 = DM(0, I3);
      R9 = LSHIFT R10 BY -17;
      R10 = R10 XOR R9, F15 = DM(0, I1);
      F13 = F3 * F6, F0 = F8 + F15, F1 = F8 - F15, DM(-13, I2) = F0;
      F2 = F1 * F4, I12 = DM(I2, M4);
      R9 = LSHIFT R10 BY 5;
      R10 = R10 XOR R9, F7 = DM(-4, I2);
      F8 = F2 * F5, F1 = FLOAT R10 BY R12;
      F9 = F2 * F6, F15 = F8 - F13, F2 = DM(-7, I2);
      F13 = F1 * F7, F6 = DM(6, I2);
      F8 = F0 * F4, F7 = F11 + F13;
      F13 = F3 * F5, F0 = F8 + F15, F1 = F8 - F15, F3 = DM(2, I2);
      F8 = F0 * F4, F0 = F9 + F13, F5 = DM(4, I2);
      F15 = F1 * F4, DM(0, I3) = F8;
      F1 = F2 * F7, F8 = F8 - F15, DM(0, I1) = F15;
      F8 = PASS F8, I3 = DM(M7, I2);
      F3 = F3 * F6, F6 = DM(5, I2);
      COMP(F8, F1), I1 = DM(M6, I2);
      IF GT JUMP 0x82b70f;                   // -> wr_ujnc_FIREd_171.
      JUMP (M14, I12);
.GLOBAL wr_ujnc_FIREd_171.;
wr_ujnc_FIREd_171.:
      R9 = 0x1;
      DM(-12, I2) = R9;
      I3 = DM(-8, I2);
      R9 = 0x82b85d;                         // return address - 1: wr_ujnc_ONd_146. - 1
      DM(0, I3) = R9;
      F13 = DM(-6, I2);
      F9 = F8 - F13;
      IF LE JUMP 0x82b73a;                   // -> wr_ujnc_LITd_172.
      I3 = DM(-16, I2);
      I1 = DM(-14, I2);
      F8 = DM(0, I3);
      F15 = DM(0, I1);
      F2 = F8 - F15;
      F7 = DM(-5, I0);
      F2 = F2 * F7;
      F7 = DM(-5, I2);
      F9 = F9 * F7;
      F2 = CLIP F2 BY F9;
      F8 = F8 - F2;
      F15 = F15 + F2, DM(0, I3) = F8;
      F14 = F14 + F2, DM(0, I1) = F15;
.GLOBAL wr_ujnc_LITd_172.;
wr_ujnc_LITd_172.:
      I3 = DM(-1, I2);
      I1 = DM(1, I2);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_OFFdt_132.;
wr_ujnc_OFFdt_132.:
      R9 = LSHIFT R10 BY 13;
      R10 = R10 XOR R9, F8 = DM(0, I3);
      R9 = LSHIFT R10 BY -17;
      R10 = R10 XOR R9, F15 = DM(0, I1);
      F13 = F3 * F6, F0 = F8 + F15, F1 = F8 - F15, DM(-13, I2) = F0;
      F2 = F1 * F4, I12 = DM(I2, M4);
      R9 = LSHIFT R10 BY 5;
      R10 = R10 XOR R9, F7 = DM(-4, I2);
      F8 = F2 * F5, F1 = FLOAT R10 BY R12;
      F9 = F2 * F6, F15 = F8 - F13, F2 = DM(-7, I2);
      F13 = F1 * F7, F6 = DM(6, I2);
      F8 = F0 * F4, F7 = F11 + F13;
      F13 = F3 * F5, F0 = F8 + F15, F1 = F8 - F15, F3 = DM(2, I2);
      F8 = F0 * F4, F0 = F9 + F13, F5 = DM(4, I2);
      F15 = F1 * F4, DM(0, I3) = F8;
      F1 = F2 * F7, F8 = F8 - F15, DM(0, I1) = F15;
      F8 = PASS F8, F7 = DM(-4, I0);
      F1 = F1 * F7, I3 = DM(M7, I2);
      F3 = F3 * F6, F6 = DM(5, I2);
      COMP(F8, F1), I1 = DM(M6, I2);
      IF GT JUMP 0x82b781;                   // -> wr_ujnc_FIREdt_173.
      JUMP (M14, I12);
.GLOBAL wr_ujnc_FIREdt_173.;
wr_ujnc_FIREdt_173.:
      R9 = 0x1;
      DM(-12, I2) = R9;
      I3 = DM(-8, I2);
      R9 = 0x82b85d;                         // return address - 1: wr_ujnc_ONd_146. - 1
      DM(0, I3) = R9;
      F13 = DM(-6, I2);
      F9 = F8 - F13;
      IF LE JUMP 0x82b7ac;                   // -> wr_ujnc_LITdt_174.
      I3 = DM(-16, I2);
      I1 = DM(-14, I2);
      F8 = DM(0, I3);
      F15 = DM(0, I1);
      F2 = F8 - F15;
      F7 = DM(-5, I0);
      F2 = F2 * F7;
      F7 = DM(-5, I2);
      F9 = F9 * F7;
      F2 = CLIP F2 BY F9;
      F8 = F8 - F2;
      F15 = F15 + F2, DM(0, I3) = F8;
      F14 = F14 + F2, DM(0, I1) = F15;
.GLOBAL wr_ujnc_LITdt_174.;
wr_ujnc_LITdt_174.:
      I3 = DM(-1, I2);
      I1 = DM(1, I2);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_OFFdtn_145.;
wr_ujnc_OFFdtn_145.:
      R9 = LSHIFT R10 BY 13;
      R10 = R10 XOR R9, F8 = DM(0, I3);
      R9 = LSHIFT R10 BY -17;
      R10 = R10 XOR R9, F15 = DM(0, I1);
      F13 = F3 * F6, F0 = F8 + F15, F1 = F8 - F15, DM(-13, I2) = F0;
      F2 = F1 * F4, I12 = DM(I2, M4);
      R9 = LSHIFT R10 BY 5;
      R10 = R10 XOR R9, F7 = DM(-4, I2);
      F8 = F2 * F5, F1 = FLOAT R10 BY R12;
      F9 = F2 * F6, F15 = F8 - F13, F2 = DM(-7, I2);
      F13 = F1 * F7, F6 = DM(6, I2);
      F8 = F0 * F4, F7 = F11 + F13;
      F13 = F3 * F5, F0 = F8 + F15, F1 = F8 - F15, F3 = DM(2, I2);
      F8 = F0 * F4, F0 = F9 + F13, F5 = DM(4, I2);
      F15 = F1 * F4, DM(0, I3) = F8;
      F1 = F2 * F7, F8 = F8 - F15, DM(0, I1) = F15;
      F8 = PASS F8, I3 = DM(M7, I2);
      F7 = DM(18, I0);
      F7 = ABS F7, F15 = DM(-3, I0);
      F7 = F7 * F15;
      F7 = F11 + F7, F15 = DM(-2, I0);
      R9 = 0x7ef311c7;
      R9 = R9 - R7;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      DM(-4, I0) = F9;
      F1 = F1 * F9;
      F3 = F3 * F6, F6 = DM(5, I2);
      COMP(F8, F1), I1 = DM(M6, I2);
      IF GT JUMP 0x82b80f;                   // -> wr_ujnc_FIREdtn_175.
      JUMP (M14, I12);
.GLOBAL wr_ujnc_FIREdtn_175.;
wr_ujnc_FIREdtn_175.:
      R9 = 0x1;
      DM(-12, I2) = R9;
      I3 = DM(-8, I2);
      R9 = 0x82b8bf;                         // return address - 1: wr_ujnc_ONdn_147. - 1
      DM(0, I3) = R9;
      F13 = DM(-6, I2);
      F9 = F8 - F13;
      IF LE JUMP 0x82b858;                   // -> wr_ujnc_LITdtn_176.
      I3 = DM(-16, I2);
      I1 = DM(-14, I2);
      F8 = DM(0, I3);
      F15 = DM(0, I1);
      F2 = F8 - F15;
      F7 = DM(-5, I0);
      F2 = F2 * F7;
      F7 = DM(-5, I2);
      F9 = F9 * F7;
      F2 = CLIP F2 BY F9;
      F8 = F8 - F2;
      F15 = F15 + F2, DM(0, I3) = F8;
      F14 = F14 + F2, DM(0, I1) = F15;
      F7 = DM(18, I0);
      F7 = ABS F7, F15 = DM(-3, I0);
      F7 = F7 * F15;
      F7 = F11 + F7, F15 = DM(-2, I0);
      R9 = 0x7ef311c7;
      R9 = R9 - R7;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      DM(-4, I0) = F9;
.GLOBAL wr_ujnc_LITdtn_176.;
wr_ujnc_LITdtn_176.:
      I3 = DM(-1, I2);
      I1 = DM(1, I2);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_ONd_146.;
wr_ujnc_ONd_146.:
      R9 = LSHIFT R10 BY 13;
      R10 = R10 XOR R9, F8 = DM(0, I3);
      R9 = LSHIFT R10 BY -17;
      R10 = R10 XOR R9, F15 = DM(0, I1);
      F13 = F3 * F6, F0 = F8 + F15, F1 = F8 - F15, DM(-13, I2) = F0;
      F2 = F1 * F4, I12 = DM(I2, M4);
      F8 = F2 * F5, F7 = DM(-5, I0);
      F9 = F2 * F6, F15 = F8 - F13, F6 = DM(5, I2);
      F8 = F0 * F4;
      F13 = F3 * F5, F0 = F8 + F15, F1 = F8 - F15, F3 = DM(2, I2);
      F8 = F0 * F4, F0 = F9 + F13, F5 = DM(4, I2);
      F15 = F1 * F4, F13 = DM(-6, I2);
      F2 = F8 - F15;
      F9 = PASS F2;
      F2 = F2 * F7, F9 = F9 - F13, F7 = DM(-5, I2);
      IF LE JUMP 0x82b8a2;                   // -> wr_ujnc_RESTd_177.
      R1 = LSHIFT R10 BY 5;
      F9 = F9 * F7, F7 = DM(6, I2);
      F2 = CLIP F2 BY F9;
      F8 = F8 - F2;
      F15 = F15 + F2, DM(0, I3) = F8;
      R10 = R10 XOR R1, DM(0, I1) = F15;
      F14 = F14 + F2, I3 = DM(M7, I2);
      F3 = F3 * F7, I1 = DM(M6, I2);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_RESTd_177.;
wr_ujnc_RESTd_177.:
      DM(0, I3) = F8;
      DM(0, I1) = F15;
      IF EQ JUMP 0x82b8b3;                   // -> wr_ujnc_HELDd_178.
      R9 = 0x0;
      DM(-12, I2) = R9;
      I3 = DM(-8, I2);
      R9 = DM(-15, I5);
      DM(0, I3) = R9;
.GLOBAL wr_ujnc_HELDd_178.;
wr_ujnc_HELDd_178.:
      R1 = LSHIFT R10 BY 5;
      R10 = R10 XOR R1, I3 = DM(M7, I2);
      F7 = DM(6, I2);
      F3 = F3 * F7, I1 = DM(M6, I2);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_ONdn_147.;
wr_ujnc_ONdn_147.:
      R9 = LSHIFT R10 BY 13;
      R10 = R10 XOR R9, F8 = DM(0, I3);
      R9 = LSHIFT R10 BY -17;
      R10 = R10 XOR R9, F15 = DM(0, I1);
      F13 = F3 * F6, F0 = F8 + F15, F1 = F8 - F15, DM(-13, I2) = F0;
      F2 = F1 * F4, I12 = DM(I2, M4);
      F8 = F2 * F5, F7 = DM(-5, I0);
      F9 = F2 * F6, F15 = F8 - F13, F6 = DM(5, I2);
      F8 = F0 * F4;
      F13 = F3 * F5, F0 = F8 + F15, F1 = F8 - F15, F3 = DM(2, I2);
      F8 = F0 * F4, F0 = F9 + F13, F5 = DM(4, I2);
      F15 = F1 * F4, F13 = DM(-6, I2);
      F2 = F8 - F15;
      F9 = PASS F2;
      F2 = F2 * F7, F9 = F9 - F13, F7 = DM(-5, I2);
      IF LE JUMP 0x82b922;                   // -> wr_ujnc_RESTdn_179.
      R1 = LSHIFT R10 BY 5;
      F9 = F9 * F7, F7 = DM(6, I2);
      F2 = CLIP F2 BY F9;
      F8 = F8 - F2;
      F15 = F15 + F2, DM(0, I3) = F8;
      R10 = R10 XOR R1, DM(0, I1) = F15;
      F14 = F14 + F2, I3 = DM(M7, I2);
      F3 = F3 * F7, I1 = DM(M6, I2);
      F7 = DM(18, I0);
      F7 = ABS F7, F15 = DM(-3, I0);
      F7 = F7 * F15;
      F7 = F11 + F7, F15 = DM(-2, I0);
      R9 = 0x7ef311c7;
      R9 = R9 - R7;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      DM(-4, I0) = F9;
      JUMP (M14, I12);
.GLOBAL wr_ujnc_RESTdn_179.;
wr_ujnc_RESTdn_179.:
      DM(0, I3) = F8;
      DM(0, I1) = F15;
      IF EQ JUMP 0x82b934;                   // -> wr_ujnc_HELDdn_180.
      R9 = 0x0;
      DM(-12, I2) = R9;
      I3 = DM(-8, I2);
      R9 = 0x82b7b1;                         // return address - 1: wr_ujnc_OFFdtn_145. - 1
      DM(0, I3) = R9;
.GLOBAL wr_ujnc_HELDdn_180.;
wr_ujnc_HELDdn_180.:
      R1 = LSHIFT R10 BY 5;
      R10 = R10 XOR R1, I3 = DM(M7, I2);
      F7 = DM(6, I2);
      F3 = F3 * F7, I1 = DM(M6, I2);
      F7 = DM(18, I0);
      F7 = ABS F7, F15 = DM(-3, I0);
      F7 = F7 * F15;
      F7 = F11 + F7, F15 = DM(-2, I0);
      R9 = 0x7ef311c7;
      R9 = R9 - R7;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      DM(-4, I0) = F9;
      JUMP (M14, I12);
.GLOBAL wr_ujnc_TRANS_134.;
wr_ujnc_TRANS_134.:
      F7 = DM(18, I0);
      F7 = ABS F7, F15 = DM(-3, I0);
      F7 = F7 * F15;
      F7 = F11 + F7, F15 = DM(-2, I0);
      R9 = 0x7ef311c7;
      R9 = R9 - R7;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F15 - F13;
      F9 = F9 * F13;
      DM(-4, I0) = F9;
      I12 = DM(4, I5);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_EXIT_150.;
wr_ujnc_EXIT_150.:
      DM(-13, I2) = F0;
      DM(4, I0) = R10;
      F4 = DM(11, I0);
      F8 = F14 * F4;
      I1 = -0x6efffe64;
      R7 = DM(8, I0);
      R7 = LSHIFT R7 BY -1;
      F0 = DM(0, I1);
      F4 = DM(8, I1);
.GLOBAL wr_ujnc_NODES_181.;
wr_ujnc_NODES_181.:
      F0 = F0 * F4, F5 = DM(24, I1);
      F12 = F0 * F5, DM(I1, M6) = F0;
      F8 = F8 + F12, F0 = DM(0, I1);
      F4 = DM(8, I1);
      F0 = F0 * F4, F5 = DM(24, I1);
      F12 = F0 * F5, DM(I1, M6) = F0;
      F8 = F8 + F12, F0 = DM(0, I1);
      R7 = R7 - 1, F4 = DM(8, I1);
      IF NE JUMP 0x82b995;                   // -> wr_ujnc_NODES_181.
      I1 = -0x6efffdd8;
      R7 = DM(7, I0);
      F0 = DM(I1, M4);
      F4 = DM(-4, I1);
      R12 = -0x80000000;
.GLOBAL wr_ujnc_SUM_182.;
wr_ujnc_SUM_182.:
      F12 = F0 * F4, F8 = F8 + F12, F0 = DM(I1, M4);
      R7 = R7 - 1, F4 = DM(-4, I1);
      IF NE JUMP 0x82b9ba;                   // -> wr_ujnc_SUM_182.
      F8 = F8 + F12;
      F9 = DM(16, I0);
      F9 = F8 - F9, F0 = DM(17, I0);
      R4 = 0x3f7f29b3;
      F12 = F0 * F4, DM(16, I0) = F8;
      F9 = F9 + F12, F0 = DM(12, I0);
      F0 = F9 * F0;
      DM(17, I0) = F9;
      R14 = 0x40400000;
      R7 = 0x41d80000;
      R5 = 0x41100000;
      R6 = 0x40000000;
      R11 = 0x7ef311c7;
      F8 = ABS F0;
      COMP(F8, F14);
      IF GE JUMP 0x82ba6c;                   // -> wr_ujnc_FLATN_183.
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
.GLOBAL wr_ujnc_SOFTN_184.;
wr_ujnc_SOFTN_184.:
      F1 = DM(13, I0);
      F0 = F0 * F1, F1 = DM(14, I0);
      F0 = F0 * F1;
      I12 = DM(-35, I5);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_SOFTEN_185.;
wr_ujnc_SOFTEN_185.:
      R14 = 0x40400000;
      R7 = 0x41d80000;
      R5 = 0x41100000;
      R6 = 0x40000000;
      R11 = 0x7ef311c7;
.GLOBAL wr_ujnc_LIMIT_126.;
wr_ujnc_LIMIT_126.:
      R1 = 0x3f8e38e4;
      F0 = F0 * F1;
      F8 = ABS F0;
      COMP(F8, F14);
      IF GE JUMP 0x82ba7a;                   // -> wr_ujnc_FLATO_186.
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
.GLOBAL wr_ujnc_SOFTO_187.;
wr_ujnc_SOFTO_187.:
      R1 = 0x3f666666;
      F0 = F0 * F1;
      R1 = DM(-7, I5);
      R1 = PASS R1;
      IF NE JUMP 0x82bcfc;                   // -> wr_ujnc_FADE_188.
.GLOBAL wr_ujnc_OUT_189.;
wr_ujnc_OUT_189.:
      DM(I4, M6) = F0;
      R13 = DM(5, I0);
      R13 = R13 + 1;
      DM(5, I0) = R13;
      R12 = 0x3;
      R12 = R13 AND R12;
      IF NE JUMP 0x82b360;                   // -> wr_ujnc_SAMPLE_156.
      DM(-0x6efff9fc) = F0;
      R12 = 0x1f;
      R12 = R13 AND R12;
      IF NE JUMP 0x82b326;                   // -> wr_ujnc_GROUP_151.
      JUMP 0x82bd50;                         // -> wr_ujnc_DONE_190.
.GLOBAL wr_ujnc_FLATN_183.;
wr_ujnc_FLATN_183.:
      F0 = PASS F0;
      R1 = -0x40800000;
      R0 = 0x3f800000;
      IF LT F0 = PASS F1;
      JUMP 0x82ba08;                         // -> wr_ujnc_SOFTN_184.
.GLOBAL wr_ujnc_FLATO_186.;
wr_ujnc_FLATO_186.:
      F0 = PASS F0;
      R1 = -0x40800000;
      R0 = 0x3f800000;
      IF LT F0 = PASS F1;
      JUMP 0x82ba48;                         // -> wr_ujnc_SOFTO_187.
.GLOBAL wr_ujnc_SPECIAL_157.;
wr_ujnc_SPECIAL_157.:
      R1 = 0x1;
      R2 = R2 AND R1;
      R0 = 0x0;
      IF NE JUMP 0x82bab3;                   // -> wr_ujnc_ALONE_191.
      R0 = DM(5, I0);
      R2 = R0 AND R1;
      IF EQ JUMP 0x82b368;                   // -> wr_ujnc_NET_158.
      I3 = -0x6efffb14;
      F0 = DM(75, I3);
      F1 = DM(76, I3);
      F0 = F0 + F1;
      R1 = 0x3f100000;
      F0 = F1 * F0;
      F2 = DM(74, I3);
      F1 = DM(77, I3);
      F2 = F2 + F1;
      R1 = 0x3d800000;
      F2 = F1 * F2;
      F0 = F0 - F2;
.GLOBAL wr_ujnc_ALONE_191.;
wr_ujnc_ALONE_191.:
      R1 = DM(-0x6efffb14);
      R1 = PASS R1;
      IF EQ JUMP 0x82ba12;                   // -> wr_ujnc_SOFTEN_185.
      JUMP 0x82baea;                         // -> wr_ujnc_LAYER_192.
.GLOBAL wr_ujnc_SHIFT_128.;
wr_ujnc_SHIFT_128.:
      F9 = DM(-4, I5);
      F8 = ABS F0;
      F9 = MAX(F9, F8);
      DM(-4, I5) = F9;
      I3 = -0x6efffb14;
      F1 = DM(75, I3);
      DM(74, I3) = F1;
      F2 = DM(76, I3);
      DM(75, I3) = F2;
      F1 = DM(77, I3);
      DM(76, I3) = F1;
      DM(77, I3) = F0;
      F0 = PASS F2;
      JUMP 0x82bab3;                         // -> wr_ujnc_ALONE_191.
.GLOBAL wr_ujnc_METAL_127.;
wr_ujnc_METAL_127.:
      F9 = DM(-4, I5);
      F8 = ABS F0;
      F9 = MAX(F9, F8);
      DM(-4, I5) = F9;
.GLOBAL wr_ujnc_LAYER_192.;
wr_ujnc_LAYER_192.:
      DM(15, I5) = F0;
      I3 = -0x6efffa94;
      R0 = DM(5, I0);
      R1 = DM(-1, I3);
      COMP(R0, R1);
      IF EQ JUMP 0x82bbff;                   // -> wr_ujnc_BURST_193.
.GLOBAL wr_ujnc_TONE_194.;
wr_ujnc_TONE_194.:
      R1 = DM(-5, I3);
      R1 = PASS R1;
      R8 = 0x0;
      IF EQ JUMP 0x82bb76;                   // -> wr_ujnc_NOISE_195.
      R12 = 0x3f800000;
      R13 = 0x3f000000;
      R7 = 0x40000000;
      R8 = -0x3f400000;
      F4 = DM(-25, I3);
      F1 = DM(-19, I3);
      F0 = F4 + F1, F1 = DM(-18, I3);
      F2 = F0 - F12, F4 = DM(-24, I3);
      IF GE F0 = PASS F2;
      F3 = F0 - F13, DM(-25, I3) = F0;
      IF LT F8 = F8 + F7;
      F0 = F4 + F1, F1 = DM(-17, I3);
      F2 = F0 - F12, F4 = DM(-23, I3);
      IF GE F0 = PASS F2;
      F3 = F0 - F13, DM(-24, I3) = F0;
      IF LT F8 = F8 + F7;
      F0 = F4 + F1, F1 = DM(-16, I3);
      F2 = F0 - F12, F4 = DM(-22, I3);
      IF GE F0 = PASS F2;
      F3 = F0 - F13, DM(-23, I3) = F0;
      IF LT F8 = F8 + F7;
      F0 = F4 + F1, F1 = DM(-15, I3);
      F2 = F0 - F12, F4 = DM(-21, I3);
      IF GE F0 = PASS F2;
      F3 = F0 - F13, DM(-22, I3) = F0;
      IF LT F8 = F8 + F7;
      F0 = F4 + F1, F1 = DM(-14, I3);
      F2 = F0 - F12, F4 = DM(-20, I3);
      IF GE F0 = PASS F2;
      F3 = F0 - F13, DM(-21, I3) = F0;
      IF LT F8 = F8 + F7;
      F0 = F4 + F1;
      F2 = F0 - F12;
      IF GE F0 = PASS F2;
      F3 = F0 - F13, DM(-20, I3) = F0;
      IF LT F8 = F8 + F7;
      F1 = DM(31, I3);
      R5 = TRUNC F8;
      F1 = PASS F1, F2 = DM(26, I3);
      IF NE JUMP 0x82bc84;                   // -> wr_ujnc_FEWER_196.
.GLOBAL wr_ujnc_RING_197.;
wr_ujnc_RING_197.:
      F2 = PASS F2;
      IF NE JUMP 0x82bc8b;                   // -> wr_ujnc_CHAOS_198.
.GLOBAL wr_ujnc_NOISE_195.;
wr_ujnc_NOISE_195.:
      R1 = DM(-4, I3);
      R1 = R1 - 1;
      IF NE JUMP 0x82bc9f;                   // -> wr_ujnc_HOLD_199.
      R10 = DM(-27, I3);
      R9 = LSHIFT R10 BY 13;
      R10 = R10 XOR R9, F1 = DM(-29, I3);
      R9 = LSHIFT R10 BY -17;
      R10 = R10 XOR R9, F2 = DM(-28, I3);
      R9 = LSHIFT R10 BY 5;
      R10 = R10 XOR R9, F0 = DM(-31, I3);
      R12 = -0x1f;
      F5 = FLOAT R10 BY R12, DM(-27, I3) = R10;
.GLOBAL wr_ujnc_SHAPE_200.;
wr_ujnc_SHAPE_200.:
      F1 = F1 * F8, F3 = DM(1, I3);
      F2 = F2 * F5, F4 = DM(-30, I3);
      F1 = F1 + F2, F5 = DM(2, I3);
      F9 = F0 + F3, F8 = DM(-12, I3);
      F12 = F9 * F1, F13 = DM(-13, I3);
      F0 = F0 * F4, F8 = F8 + F12, F4 = DM(4, I3);
      F3 = F3 * F5, F8 = F8 - F13, F15 = DM(-8, I3);
      F13 = F8 * F4, F8 = DM(-10, I3);
      F8 = F8 + F13, F14 = DM(-11, I3);
      F8 = F8 - F14, F5 = DM(5, I3);
      F10 = F8 * F5, DM(-31, I3) = F0;
      F9 = F12 - F15, F4 = DM(6, I3);
      F9 = F9 * F4, F1 = DM(-7, I3);
      F5 = DM(7, I3);
      F14 = F1 * F5, F2 = DM(-6, I3);
      F9 = F9 - F14, F6 = DM(8, I3);
      F14 = F2 * F6, F7 = DM(-9, I3);
      F9 = F9 - F14, DM(-13, I3) = F12;
      F4 = DM(10, I3);
      F2 = F10 * F4, F5 = DM(11, I3);
      F8 = F9 * F5, DM(-9, I3) = F12;
      F8 = F2 + F8, DM(-6, I3) = F1;
      F4 = DM(25, I3);
      F4 = PASS F4, DM(-7, I3) = F9;
      IF NE JUMP 0x82bcd2;                   // -> wr_ujnc_DIRECT_201.
.GLOBAL wr_ujnc_SLEWED_202.;
wr_ujnc_SLEWED_202.:
      F4 = DM(22, I3);
      F4 = PASS F4, DM(-12, I3) = F13;
      IF NE JUMP 0x82bcd8;                   // -> wr_ujnc_SLEW_203.
.GLOBAL wr_ujnc_CRUSHED_204.;
wr_ujnc_CRUSHED_204.:
      R1 = DM(27, I3);
      R1 = R1 - 1, DM(-11, I3) = F13;
      IF NE JUMP 0x82bce4;                   // -> wr_ujnc_CRUSH_205.
.GLOBAL wr_ujnc_MIX_206.;
wr_ujnc_MIX_206.:
      DM(-8, I3) = F7;
      F0 = DM(15, I5);
      F4 = DM(9, I3);
      F0 = F0 * F4, F5 = DM(12, I3);
      F8 = F8 * F5, DM(-10, I3) = F10;
      F0 = F0 + F8, DM(1, I3) = F3;
      JUMP 0x82ba12;                         // -> wr_ujnc_SOFTEN_185.
.GLOBAL wr_ujnc_BURST_193.;
wr_ujnc_BURST_193.:
      R0 = DM(281, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x82bc26;                   // -> wr_ujnc_else_207.
      R0 = DM(284, I5);
      R1 = DM(303, I5);
      F0 = F0 + F1;
      DM(284, I5) = R0;
      R0 = DM(252, I5);
      R1 = DM(286, I5);
      F0 = F0 + F1;
      DM(252, I5) = R0;
      R0 = -0x1;
      DM(282, I5) = R0;
      R0 = 0x4;
      DM(281, I5) = R0;
.GLOBAL wr_ujnc_else_207.;
wr_ujnc_else_207.:
      R0 = DM(281, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x82bc44;                   // -> wr_ujnc_else_208.
      R0 = DM(284, I5);
      R1 = DM(302, I5);
      F0 = F0 + F1;
      DM(284, I5) = R0;
      R0 = DM(299, I5);
      DM(282, I5) = R0;
      R0 = 0x3;
      DM(281, I5) = R0;
.GLOBAL wr_ujnc_else_208.;
wr_ujnc_else_208.:
      R0 = DM(281, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x82bc62;                   // -> wr_ujnc_else_209.
      R0 = DM(284, I5);
      R1 = DM(301, I5);
      F0 = F0 + F1;
      DM(284, I5) = R0;
      R0 = DM(298, I5);
      DM(282, I5) = R0;
      R0 = 0x2;
      DM(281, I5) = R0;
.GLOBAL wr_ujnc_else_209.;
wr_ujnc_else_209.:
      R0 = DM(281, I5);
      R0 = PASS R0;
      IF NE JUMP 0x82bc7e;                   // -> wr_ujnc_else_210.
      R0 = DM(284, I5);
      R1 = DM(300, I5);
      F0 = F0 + F1;
      DM(284, I5) = R0;
      R0 = DM(297, I5);
      DM(282, I5) = R0;
      R0 = 0x1;
      DM(281, I5) = R0;
.GLOBAL wr_ujnc_else_210.;
wr_ujnc_else_210.:
      I3 = -0x6efffa94;
      JUMP 0x82baf7;                         // -> wr_ujnc_TONE_194.
.GLOBAL wr_ujnc_FEWER_196.;
wr_ujnc_FEWER_196.:
      F4 = DM(30, I3);
      F8 = F8 + F4;
      F8 = F8 * F1;
      JUMP 0x82bb71;                         // -> wr_ujnc_RING_197.
.GLOBAL wr_ujnc_CHAOS_198.;
wr_ujnc_CHAOS_198.:
      R6 = 0x2;
      R5 = R5 AND R6;
      R1 = 0x40c00000;
      R4 = -0x3f400000;
      R5 = PASS R5;
      IF EQ F1 = PASS F4;
      F1 = F1 - F8;
      F1 = F2 * F1;
      F8 = F8 + F1;
      JUMP 0x82bb76;                         // -> wr_ujnc_NOISE_195.
.GLOBAL wr_ujnc_HOLD_199.;
wr_ujnc_HOLD_199.:
      R1 = DM(-3, I3);
      R1 = PASS R1;
      IF NE JUMP 0x82bcba;                   // -> wr_ujnc_KEPT_211.
      R10 = DM(-27, I3);
      R9 = LSHIFT R10 BY 13;
      R10 = R10 XOR R9;
      R9 = LSHIFT R10 BY -17;
      R10 = R10 XOR R9;
      R9 = LSHIFT R10 BY 5;
      R10 = R10 XOR R9;
      R12 = -0x1f;
      F5 = FLOAT R10 BY R12, DM(-27, I3) = R10;
      DM(0, I3) = F5;
.GLOBAL wr_ujnc_KEPT_211.;
wr_ujnc_KEPT_211.:
      R13 = DM(-3, I3);
      R13 = R13 + 1;
      R1 = DM(-4, I3);
      R2 = 0x0;
      COMP(R13, R1);
      IF GE R13 = PASS R2;
      DM(-3, I3) = R13;
      F5 = DM(0, I3);
      F1 = DM(-29, I3);
      F2 = DM(-28, I3);
      F0 = DM(-31, I3);
      JUMP 0x82bb95;                         // -> wr_ujnc_SHAPE_200.
.GLOBAL wr_ujnc_DIRECT_201.;
wr_ujnc_DIRECT_201.:
      F4 = F12 * F4;
      F8 = F8 + F4;
      JUMP 0x82bbdd;                         // -> wr_ujnc_SLEWED_202.
.GLOBAL wr_ujnc_SLEW_203.;
wr_ujnc_SLEW_203.:
      F1 = DM(23, I3);
      F8 = F8 - F1;
      F8 = F4 * F8;
      F8 = F1 + F8;
      DM(23, I3) = F8;
      JUMP 0x82bbe5;                         // -> wr_ujnc_CRUSHED_204.
.GLOBAL wr_ujnc_CRUSH_205.;
wr_ujnc_CRUSH_205.:
      R13 = DM(28, I3);
      R13 = PASS R13;
      IF NE JUMP 0x82bcec;                   // -> wr_ujnc_SAME_212.
      DM(29, I3) = F8;
.GLOBAL wr_ujnc_SAME_212.;
wr_ujnc_SAME_212.:
      F8 = DM(29, I3);
      R13 = R13 + 1;
      R1 = DM(27, I3);
      R2 = 0x0;
      COMP(R13, R1);
      IF GE R13 = PASS R2;
      DM(28, I3) = R13;
      JUMP 0x82bbed;                         // -> wr_ujnc_MIX_206.
.GLOBAL wr_ujnc_FADE_188.;
wr_ujnc_FADE_188.:
      I3 = -0x6efffb14;
      R1 = DM(67, I3);
      R1 = PASS R1;
      IF EQ JUMP 0x82bd19;                   // -> wr_ujnc_FADING_213.
      F1 = DM(65, I3);
      F1 = F1 - F0;
      DM(65, I3) = F1;
      R2 = 0x3d000000;
      F1 = F1 * F2;
      DM(66, I3) = F1;
      R1 = 0x0;
      DM(67, I3) = R1;
.GLOBAL wr_ujnc_FADING_213.;
wr_ujnc_FADING_213.:
      F2 = DM(66, I3);
      F2 = PASS F2;
      IF EQ JUMP 0x82ba52;                   // -> wr_ujnc_OUT_189.
      F1 = DM(65, I3);
      F1 = F1 - F2;
      DM(65, I3) = F1;
      F0 = F0 + F1;
      R1 = -0x4099999a;
      F0 = MAX(F0, F1);
      R1 = 0x3f666666;
      F0 = MIN(F0, F1);
      JUMP 0x82ba52;                         // -> wr_ujnc_OUT_189.
.GLOBAL wr_ujnc_DEAD_155.;
wr_ujnc_DEAD_155.:
      I3 = -0x6efffb14;
      F0 = DM(70, I3);
      R1 = 0x3f7851ec;
      R12 = 0x1f;
.GLOBAL wr_ujnc_DYING_214.;
wr_ujnc_DYING_214.:
      F0 = F0 * F1;
      DM(I4, M6) = F0;
      R13 = DM(5, I0);
      R13 = R13 + 1;
      DM(5, I0) = R13;
      R2 = R13 AND R12;
      IF NE JUMP 0x82bd41;                   // -> wr_ujnc_DYING_214.
      DM(70, I3) = F0;
.GLOBAL wr_ujnc_DONE_190.;
wr_ujnc_DONE_190.:
      DM(15, I5) = F0;
      I2 = -0x6efffeac;
      R0 = DM(320, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82bd61;                   // -> wr_ujnc_else_215.
      R0 = 0x1;
      DM(322, I5) = R0;
.GLOBAL wr_ujnc_else_215.;
wr_ujnc_else_215.:
      R0 = DM(15, I5);
      DM(315, I5) = R0;
      R0 = DM(5, I2);
      R1 = 0x12c0;
      COMP(R0, R1);
      IF LE JUMP 0x82bdc0;                   // -> wr_ujnc_else_216.
      R0 = DM(251, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82bd8a;                   // -> wr_ujnc_else_217.
      R0 = DM(257, I5);
      R0 = PASS R0;
      IF NE JUMP 0x82bd8a;                   // -> wr_ujnc_else_218.
      R0 = DM(-4, I5);
      R1 = 0x3983126f;                  // 0.0002500000118743628
      COMP(F0, F1);
      IF GE JUMP 0x82bd8a;                   // -> wr_ujnc_else_219.
      R0 = 0x1;
      DM(257, I5) = R0;
.GLOBAL wr_ujnc_else_219.;
wr_ujnc_else_219.:
.GLOBAL wr_ujnc_else_218.;
wr_ujnc_else_218.:
.GLOBAL wr_ujnc_else_217.;
wr_ujnc_else_217.:
      R0 = DM(-13, I5);
      I1 = R0;
      R13 = 0x0;
      R7 = 0x20;
      F8 = DM(I1, M6);
.GLOBAL wr_ujnc_PEAK_220.;
wr_ujnc_PEAK_220.:
      F8 = ABS F8;
      F13 = MAX(F13, F8), F8 = DM(I1, M6);
      R7 = R7 - 1;
      IF NE JUMP 0x82bd93;                   // -> wr_ujnc_PEAK_220.
      DM(-10, I5) = F13;
      R0 = DM(-10, I5);
      R1 = 0x3983126f;                  // 0.0002500000118743628
      COMP(F0, F1);
      IF GE JUMP 0x82bdc0;                   // -> wr_ujnc_else_221.
      R0 = DM(251, I5);
      R0 = PASS R0;
      IF NE JUMP 0x82bdb4;                   // -> wr_ujnc_else_222.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
      JUMP 0x82bdc0;                         // -> wr_ujnc_fi_223.
.GLOBAL wr_ujnc_else_222.;
wr_ujnc_else_222.:
      R0 = DM(282, I5);
      R1 = -0x1;
      COMP(R0, R1);
      IF NE JUMP 0x82bdc0;                   // -> wr_ujnc_else_224.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_ujnc_else_224.;
wr_ujnc_else_224.:
.GLOBAL wr_ujnc_fi_223.;
wr_ujnc_fi_223.:
.GLOBAL wr_ujnc_else_221.;
wr_ujnc_else_221.:
.GLOBAL wr_ujnc_else_216.;
wr_ujnc_else_216.:
      I12 = DM(-63, I5);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_rt_j_rows.;
wr_ujnc_rt_j_rows.:
      DM(-62, I5) = I12;                // the return address, in its own word
      R12 = DM(1, I5);
      R13 = 0x550;
      R13 = R12 + R13;
      I4 = R13;
      R0 = DM(I4, M6);
.GLOBAL wr_ujnc_ROW_225.;
wr_ujnc_ROW_225.:
      DM(-33, I5) = R0;
      R0 = DM(I4, M6);
      R0 = LSHIFT R0 BY 2;
      R12 = -0x6fffa800;
      R12 = R12 + R0;
      I3 = R12;
      F0 = DM(0, I3);
      R2 = DM(I4, M6);
      R3 = DM(I4, M6);
      R4 = DM(I4, M6);
      F5 = DM(I4, M6);
      R4 = PASS R4;
      IF NE JUMP 0x82bdf0;                   // -> wr_ujnc_Q_226.
      R1 = 0x42800000;
      F0 = F0 - F1;
      R1 = 0x3c800000;
      F0 = F0 * F1;
      JUMP 0x82be07;                         // -> wr_ujnc_POWER_227.
.GLOBAL wr_ujnc_Q_226.;
wr_ujnc_Q_226.:
      R1 = 0x3c010204;
      F0 = F0 * F1;
      R1 = 0x3;
      COMP(R4, R1);
      IF GE JUMP 0x82be14;                   // -> wr_ujnc_LINEAR_228.
      R1 = 0x3f800000;
      R6 = 0x1;
      COMP(R4, R6);
      IF EQ JUMP 0x82be06;                   // -> wr_ujnc_LESS_229.
      R1 = 0x3f499326;
.GLOBAL wr_ujnc_LESS_229.;
wr_ujnc_LESS_229.:
      F0 = F0 - F1;
.GLOBAL wr_ujnc_POWER_227.;
wr_ujnc_POWER_227.:
      F0 = F5 * F0;
      I12 = 0x82be0e;                        // return address - 1: wr_ujnc_ret_230. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_230.;
wr_ujnc_ret_230.:
      F8 = PASS F0;
      JUMP 0x82be2c;                         // -> wr_ujnc_HAVE_231.
.GLOBAL wr_ujnc_LINEAR_228.;
wr_ujnc_LINEAR_228.:
      F8 = F5 * F0;
      IF GT JUMP 0x82be21;                   // -> wr_ujnc_NOTQ_232.
      R1 = 0x3f800000;
      F8 = F1 + F8;
      JUMP 0x82be2c;                         // -> wr_ujnc_HAVE_231.
.GLOBAL wr_ujnc_NOTQ_232.;
wr_ujnc_NOTQ_232.:
      R1 = 0x5;
      COMP(R4, R1);
      IF NE JUMP 0x82be2c;                   // -> wr_ujnc_HAVE_231.
      R1 = 0x3f000000;
      F8 = F1 - F8;
.GLOBAL wr_ujnc_HAVE_231.;
wr_ujnc_HAVE_231.:
      R9 = 0x1;
      R1 = 0x8;
      COMP(R2, R1);
      IF GE JUMP 0x82be52;                   // -> wr_ujnc_OTHERS_233.
      R2 = LSHIFT R2 BY 2;
      R1 = 0x0;
      R1 = R1 - R2;
      R0 = -0x5173468f;
      R0 = LSHIFT R0 BY R1;
      R1 = 0xf;
      R0 = R0 AND R1;
      R0 = LSHIFT R0 BY 2;
      R12 = -0x6efffde4;
      R12 = R12 + R0;
      I1 = R12;
      M4 = 0xf;
      R7 = DM(7, I2);
      JUMP 0x82be65;                         // -> wr_ujnc_APPLY_234.
.GLOBAL wr_ujnc_OTHERS_233.;
wr_ujnc_OTHERS_233.:
      R1 = 0xb;
      COMP(R2, R1);
      IF GE JUMP 0x82bed7;                   // -> wr_ujnc_SCALAR_235.
      R2 = LSHIFT R2 BY 5;
      R12 = -0x6effff44;
      R12 = R12 + R2;
      I1 = R12;
      M4 = 0x1;
      R7 = 0x8;
.GLOBAL wr_ujnc_APPLY_234.;
wr_ujnc_APPLY_234.:
      R1 = 0x4;
      COMP(R4, R1);
      IF EQ JUMP 0x82be7f;                   // -> wr_ujnc_ADD_236.
      IF GT JUMP 0x82be90;                   // -> wr_ujnc_PUT_237.
.GLOBAL wr_ujnc_MUL_238.;
wr_ujnc_MUL_238.:
      R3 = PASS R3;
      IF NE JUMP 0x82bea1;                   // -> wr_ujnc_MULS_239.
.GLOBAL wr_ujnc_MULA_240.;
wr_ujnc_MULA_240.:
      F0 = DM(0, I1);
      F1 = F0 * F8;
      R7 = R7 - 1, DM(I1, M4) = F1;
      IF NE JUMP 0x82be72;                   // -> wr_ujnc_MULA_240.
      JUMP 0x82beec;                         // -> wr_ujnc_ROWEND_241.
.GLOBAL wr_ujnc_ADD_236.;
wr_ujnc_ADD_236.:
      R3 = PASS R3;
      IF NE JUMP 0x82beb3;                   // -> wr_ujnc_ADDS_242.
.GLOBAL wr_ujnc_ADDA_243.;
wr_ujnc_ADDA_243.:
      F0 = DM(0, I1);
      F1 = F0 + F8;
      R7 = R7 - 1, DM(I1, M4) = F1;
      IF NE JUMP 0x82be83;                   // -> wr_ujnc_ADDA_243.
      JUMP 0x82beec;                         // -> wr_ujnc_ROWEND_241.
.GLOBAL wr_ujnc_PUT_237.;
wr_ujnc_PUT_237.:
      R3 = PASS R3;
      IF NE JUMP 0x82bec5;                   // -> wr_ujnc_PUTS_244.
.GLOBAL wr_ujnc_PUTA_245.;
wr_ujnc_PUTA_245.:
      F0 = DM(0, I1);
      F1 = PASS F8;
      R7 = R7 - 1, DM(I1, M4) = F1;
      IF NE JUMP 0x82be94;                   // -> wr_ujnc_PUTA_245.
      JUMP 0x82beec;                         // -> wr_ujnc_ROWEND_241.
.GLOBAL wr_ujnc_MULS_239.;
wr_ujnc_MULS_239.:
      R2 = R3 AND R9, F0 = DM(0, I1);
      R3 = LSHIFT R3 BY -1;
      IF NE F0 = F0 * F8;
      R7 = R7 - 1, DM(I1, M4) = F0;
      IF NE JUMP 0x82bea1;                   // -> wr_ujnc_MULS_239.
      JUMP 0x82beec;                         // -> wr_ujnc_ROWEND_241.
.GLOBAL wr_ujnc_ADDS_242.;
wr_ujnc_ADDS_242.:
      R2 = R3 AND R9, F0 = DM(0, I1);
      R3 = LSHIFT R3 BY -1;
      IF NE F0 = F0 + F8;
      R7 = R7 - 1, DM(I1, M4) = F0;
      IF NE JUMP 0x82beb3;                   // -> wr_ujnc_ADDS_242.
      JUMP 0x82beec;                         // -> wr_ujnc_ROWEND_241.
.GLOBAL wr_ujnc_PUTS_244.;
wr_ujnc_PUTS_244.:
      R2 = R3 AND R9, F0 = DM(0, I1);
      R3 = LSHIFT R3 BY -1;
      IF NE F0 = PASS F8;
      R7 = R7 - 1, DM(I1, M4) = F0;
      IF NE JUMP 0x82bec5;                   // -> wr_ujnc_PUTS_244.
      JUMP 0x82beec;                         // -> wr_ujnc_ROWEND_241.
.GLOBAL wr_ujnc_SCALAR_235.;
wr_ujnc_SCALAR_235.:
      R2 = LSHIFT R2 BY 2;
      R12 = -0x6efffeec;
      R12 = R12 + R2;
      I1 = R12;
      F0 = DM(0, I1);
      R1 = 0x4;
      COMP(R4, R1);
      F1 = F0 * F8;
      IF EQ F1 = F0 + F8;
      DM(0, I1) = F1;
.GLOBAL wr_ujnc_ROWEND_241.;
wr_ujnc_ROWEND_241.:
      R0 = DM(-33, I5);
      R0 = R0 - 1;
      IF NE JUMP 0x82bdcf;                   // -> wr_ujnc_ROW_225.
      I12 = DM(-62, I5);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_rt_j_page4.;
wr_ujnc_rt_j_page4.:
      DM(-61, I5) = I12;                // the return address, in its own word
      R0 = DM(-0x6fffa79c);
      R0 = TRUNC F0;
      DM(-14, I5) = R0;
      R0 = DM(-14, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82bf41;                   // -> wr_ujnc_else_246.
      R0 = R0 - R0;                     // 0.0
      DM(4, I5) = R0;
      M4 = 0x1;
      I4 = -0x6efffe24;
      R0 = DM(8, I2);
.GLOBAL wr_ujnc_OVER_247.;
wr_ujnc_OVER_247.:
      DM(-32, I5) = R0;
      R0 = DM(0, I4);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(4, I5);
      F0 = F1 + F0;
      DM(4, I5) = R0;
      R0 = DM(I4, M4);
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      IF NE JUMP 0x82bf0f;                   // -> wr_ujnc_OVER_247.
      R0 = DM(-14, I5);
      R0 = R0 - 1;
      R0 = LSHIFT R0 BY 5;
      R12 = DM(1, I5);
      R12 = R12 + R0;
      R13 = 0x4d0;
      R12 = R12 + R13;
      I4 = R12;
      I1 = -0x6efffe24;
      F4 = DM(4, I5);
      R7 = 0x8;
.GLOBAL wr_ujnc_PAT_248.;
wr_ujnc_PAT_248.:
      F0 = DM(I4, M6);
      F0 = F0 * F4;
      R7 = R7 - 1, DM(I1, M6) = F0;
      IF NE JUMP 0x82bf39;                   // -> wr_ujnc_PAT_248.
.GLOBAL wr_ujnc_else_246.;
wr_ujnc_else_246.:
      R0 = R0 - R0;                     // 0
      DM(-0x6fffa58c) = R0;
      R0 = DM(-0x6fffa798);
      R0 = TRUNC F0;
      DM(-14, I5) = R0;
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x82bf7e;                   // -> wr_ujnc_else_249.
      M4 = 0xf;
      I4 = -0x6efffde4;
      R0 = DM(7, I2);
.GLOBAL wr_ujnc_OVER_250.;
wr_ujnc_OVER_250.:
      DM(-32, I5) = R0;
      R0 = 0x1;
      DM(13, I4) = R0;
      R0 = DM(I4, M4);
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      IF NE JUMP 0x82bf59;                   // -> wr_ujnc_OVER_250.
      M4 = 0xf;
      I4 = -0x6efffde4;
      R0 = DM(7, I2);
.GLOBAL wr_ujnc_OVER_251.;
wr_ujnc_OVER_251.:
      DM(-32, I5) = R0;
      R0 = 0x3f666666;                  // 0.8999999761581421
      DM(10, I4) = R0;
      R0 = DM(I4, M4);
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      IF NE JUMP 0x82bf6d;                   // -> wr_ujnc_OVER_251.
      JUMP 0x82bfd4;                         // -> wr_ujnc_fi_252.
.GLOBAL wr_ujnc_else_249.;
wr_ujnc_else_249.:
      R0 = DM(-14, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x82bf8e;                   // -> wr_ujnc_else_253.
      R0 = 0x1;
      DM(-0x6fffa58c) = R0;
      JUMP 0x82bfd4;                         // -> wr_ujnc_fi_254.
.GLOBAL wr_ujnc_else_253.;
wr_ujnc_else_253.:
      R0 = DM(-14, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x82bfae;                   // -> wr_ujnc_else_255.
      M4 = 0xf;
      I4 = -0x6efffde4;
      R0 = DM(7, I2);
.GLOBAL wr_ujnc_OVER_256.;
wr_ujnc_OVER_256.:
      DM(-32, I5) = R0;
      R0 = 0x3e4ccccd;                  // 0.20000000298023224
      DM(10, I4) = R0;
      R0 = DM(I4, M4);
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      IF NE JUMP 0x82bf9d;                   // -> wr_ujnc_OVER_256.
      JUMP 0x82bfd4;                         // -> wr_ujnc_fi_257.
.GLOBAL wr_ujnc_else_255.;
wr_ujnc_else_255.:
      R0 = DM(-14, I5);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0x82bfd4;                   // -> wr_ujnc_else_258.
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
      M4 = 0xf;
      I4 = -0x6efffde4;
      R0 = DM(7, I2);
.GLOBAL wr_ujnc_OVER_259.;
wr_ujnc_OVER_259.:
      DM(-32, I5) = R0;
      R0 = DM(-20, I5);
      R1 = 0x1;
      R1 = R0 AND R1;
      DM(13, I4) = R1;
      R0 = R0 + 1;
      DM(-20, I5) = R0;
      R0 = DM(I4, M4);
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      IF NE JUMP 0x82bfc0;                   // -> wr_ujnc_OVER_259.
.GLOBAL wr_ujnc_else_258.;
wr_ujnc_else_258.:
.GLOBAL wr_ujnc_fi_257.;
wr_ujnc_fi_257.:
.GLOBAL wr_ujnc_fi_254.;
wr_ujnc_fi_254.:
.GLOBAL wr_ujnc_fi_252.;
wr_ujnc_fi_252.:
      R0 = DM(-0x6fffa58c);
      DM(10, I2) = R0;
      R0 = DM(-0x6fffa794);
      R0 = TRUNC F0;
      DM(-14, I5) = R0;
      R0 = DM(-14, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82c0fa;                   // -> wr_ujnc_else_260.
      R0 = R0 - R0;                     // 0.0
      DM(-1, I5) = R0;
      M4 = 0x1;
      I4 = -0x6efffe04;
      R0 = DM(8, I2);
.GLOBAL wr_ujnc_OVER_261.;
wr_ujnc_OVER_261.:
      DM(-32, I5) = R0;
      R0 = DM(0, I4);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(-1, I5);
      F0 = F1 + F0;
      DM(-1, I5) = R0;
      R0 = DM(I4, M4);
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      IF NE JUMP 0x82bff0;                   // -> wr_ujnc_OVER_261.
      M4 = 0xf;
      I4 = -0x6efffde4;
      R0 = DM(7, I2);
.GLOBAL wr_ujnc_OVER_262.;
wr_ujnc_OVER_262.:
      DM(-32, I5) = R0;
      R0 = DM(14, I4);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(-1, I5);
      F0 = F1 + F0;
      DM(-1, I5) = R0;
      R0 = DM(I4, M4);
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      IF NE JUMP 0x82c00c;                   // -> wr_ujnc_OVER_262.
      R0 = DM(-1, I5);
      R1 = 0x3d4ccccd;                  // 0.05000000074505806
      F0 = F0 + F1;
      DM(-35, I5) = R0;
      M4 = 0x1;
      I4 = -0x6efffe04;
      R0 = 0x8;
.GLOBAL wr_ujnc_OVER_263.;
wr_ujnc_OVER_263.:
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(0, I4) = R0;
      R0 = DM(I4, M4);
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      IF NE JUMP 0x82c030;                   // -> wr_ujnc_OVER_263.
      M4 = 0xf;
      I4 = -0x6efffde4;
      R0 = DM(7, I2);
.GLOBAL wr_ujnc_OVER_264.;
wr_ujnc_OVER_264.:
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(14, I4) = R0;
      R0 = DM(I4, M4);
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      IF NE JUMP 0x82c043;                   // -> wr_ujnc_OVER_264.
      R0 = DM(-14, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x82c05e;                   // -> wr_ujnc_else_265.
      R0 = DM(-35, I5);
      DM(42, I2) = R0;
      JUMP 0x82c0fa;                         // -> wr_ujnc_fi_266.
.GLOBAL wr_ujnc_else_265.;
wr_ujnc_else_265.:
      R0 = DM(-14, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x82c06e;                   // -> wr_ujnc_else_267.
      R0 = DM(-35, I5);
      DM(64, I2) = R0;
      JUMP 0x82c0fa;                         // -> wr_ujnc_fi_268.
.GLOBAL wr_ujnc_else_267.;
wr_ujnc_else_267.:
      R0 = DM(-14, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x82c098;                   // -> wr_ujnc_else_269.
      R0 = DM(-35, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      DM(42, I2) = R0;
      R0 = DM(8, I2);
      R0 = LSHIFT R0 BY -1;
      R12 = 0x4;
      R0 = R0 * R12 (SSI);
      R12 = -0x6efffe04;
      R12 = R12 + R0;
      I4 = R12;
      R0 = DM(-35, I5);
      F0 = F0 * F1;
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      DM(0, I4) = R0;
      JUMP 0x82c0fa;                         // -> wr_ujnc_fi_270.
.GLOBAL wr_ujnc_else_269.;
wr_ujnc_else_269.:
      R0 = DM(-14, I5);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0x82c0b7;                   // -> wr_ujnc_else_271.
      R0 = 0x40800000;                  // 4.0
      R1 = DM(-35, I5);
      F0 = F0 * F1;
      R1 = DM(16, I5);
      F0 = F1 + F0;
      DM(16, I5) = R0;
      R0 = DM(-35, I5);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 * F1;
      DM(42, I2) = R0;
      JUMP 0x82c0fa;                         // -> wr_ujnc_fi_272.
.GLOBAL wr_ujnc_else_271.;
wr_ujnc_else_271.:
      R0 = DM(-14, I5);
      R1 = 0x5;
      COMP(R0, R1);
      IF NE JUMP 0x82c0d3;                   // -> wr_ujnc_else_273.
      R0 = DM(7, I2);
      R0 = R0 - 1;
      R12 = 0x3c;
      R0 = R0 * R12 (SSI);
      R12 = -0x6efffde4;
      R12 = R12 + R0;
      I4 = R12;
      R0 = DM(-35, I5);
      DM(14, I4) = R0;
      JUMP 0x82c0fa;                         // -> wr_ujnc_fi_274.
.GLOBAL wr_ujnc_else_273.;
wr_ujnc_else_273.:
      R0 = DM(8, I2);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(13, I5) = R0;
      I12 = 0x82c0df;                        // return address - 1: wr_ujnc_ret_275. - 1
      JUMP 0x82cf47;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_275.;
wr_ujnc_ret_275.:
      R1 = DM(-35, I5);
      F0 = F1 * F0;
      DM(15, I5) = R0;
      M4 = 0x1;
      I4 = -0x6efffe04;
      R0 = DM(8, I2);
.GLOBAL wr_ujnc_OVER_276.;
wr_ujnc_OVER_276.:
      DM(-32, I5) = R0;
      R0 = DM(15, I5);
      DM(0, I4) = R0;
      R0 = DM(I4, M4);
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      IF NE JUMP 0x82c0ed;                   // -> wr_ujnc_OVER_276.
.GLOBAL wr_ujnc_fi_274.;
wr_ujnc_fi_274.:
.GLOBAL wr_ujnc_fi_272.;
wr_ujnc_fi_272.:
.GLOBAL wr_ujnc_fi_270.;
wr_ujnc_fi_270.:
.GLOBAL wr_ujnc_fi_268.;
wr_ujnc_fi_268.:
.GLOBAL wr_ujnc_fi_266.;
wr_ujnc_fi_266.:
.GLOBAL wr_ujnc_else_260.;
wr_ujnc_else_260.:
      R0 = DM(-0x6fffa78c);
      R0 = TRUNC F0;
      DM(-14, I5) = R0;
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x82c112;                   // -> wr_ujnc_else_277.
      R0 = DM(17, I5);
      R1 = 0x40400000;                  // 3.0
      F0 = F0 * F1;
      DM(17, I5) = R0;
      JUMP 0x82c132;                         // -> wr_ujnc_fi_278.
.GLOBAL wr_ujnc_else_277.;
wr_ujnc_else_277.:
      R0 = DM(-14, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x82c132;                   // -> wr_ujnc_else_279.
      M4 = 0xf;
      I4 = -0x6efffde4;
      R0 = DM(7, I2);
.GLOBAL wr_ujnc_OVER_280.;
wr_ujnc_OVER_280.:
      DM(-32, I5) = R0;
      R0 = DM(8, I4);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(8, I4) = R0;
      R0 = DM(I4, M4);
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      IF NE JUMP 0x82c121;                   // -> wr_ujnc_OVER_280.
.GLOBAL wr_ujnc_else_279.;
wr_ujnc_else_279.:
.GLOBAL wr_ujnc_fi_278.;
wr_ujnc_fi_278.:
      R0 = DM(-0x6fffa784);
      R0 = TRUNC F0;
      DM(-14, I5) = R0;
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x82c162;                   // -> wr_ujnc_else_281.
      M4 = 0xf;
      I4 = -0x6efffde4;
      R0 = DM(7, I2);
.GLOBAL wr_ujnc_OVER_282.;
wr_ujnc_OVER_282.:
      DM(-32, I5) = R0;
      R0 = DM(11, I4);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 * F1;
      DM(11, I4) = R0;
      R0 = DM(7, I4);
      R1 = 0x3fc00000;                  // 1.5
      F0 = F0 * F1;
      DM(7, I4) = R0;
      R0 = DM(I4, M4);
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      IF NE JUMP 0x82c146;                   // -> wr_ujnc_OVER_282.
      JUMP 0x82c1cd;                         // -> wr_ujnc_fi_283.
.GLOBAL wr_ujnc_else_281.;
wr_ujnc_else_281.:
      R0 = DM(-14, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x82c18d;                   // -> wr_ujnc_else_284.
      M4 = 0xf;
      I4 = -0x6efffde4;
      R0 = DM(7, I2);
.GLOBAL wr_ujnc_OVER_285.;
wr_ujnc_OVER_285.:
      DM(-32, I5) = R0;
      R0 = DM(11, I4);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(11, I4) = R0;
      R0 = DM(12, I4);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      DM(12, I4) = R0;
      R0 = DM(I4, M4);
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      IF NE JUMP 0x82c171;                   // -> wr_ujnc_OVER_285.
      JUMP 0x82c1cd;                         // -> wr_ujnc_fi_286.
.GLOBAL wr_ujnc_else_284.;
wr_ujnc_else_284.:
      R0 = DM(-14, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x82c1b0;                   // -> wr_ujnc_else_287.
      R0 = R0 - R0;                     // 0.0
      R1 = DM(35, I2);
      F0 = F0 - F1;
      DM(35, I2) = R0;
      R0 = R0 - R0;                     // 0.0
      R1 = DM(37, I2);
      F0 = F0 - F1;
      DM(37, I2) = R0;
      R0 = R0 - R0;                     // 0.0
      R1 = DM(39, I2);
      F0 = F0 - F1;
      DM(39, I2) = R0;
      R0 = R0 - R0;                     // 0.0
      R1 = DM(41, I2);
      F0 = F0 - F1;
      DM(41, I2) = R0;
      JUMP 0x82c1cd;                         // -> wr_ujnc_fi_288.
.GLOBAL wr_ujnc_else_287.;
wr_ujnc_else_287.:
      R0 = DM(-14, I5);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0x82c1cd;                   // -> wr_ujnc_else_289.
      M4 = 0xf;
      I4 = -0x6efffde4;
      R0 = DM(7, I2);
.GLOBAL wr_ujnc_OVER_290.;
wr_ujnc_OVER_290.:
      DM(-32, I5) = R0;
      R0 = 0x3d4ccccd;                  // 0.05000000074505806
      DM(10, I4) = R0;
      R0 = DM(I4, M4);
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      IF NE JUMP 0x82c1bf;                   // -> wr_ujnc_OVER_290.
.GLOBAL wr_ujnc_else_289.;
wr_ujnc_else_289.:
.GLOBAL wr_ujnc_fi_288.;
wr_ujnc_fi_288.:
.GLOBAL wr_ujnc_fi_286.;
wr_ujnc_fi_286.:
.GLOBAL wr_ujnc_fi_283.;
wr_ujnc_fi_283.:
      I12 = DM(-61, I5);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_rt_j_hit.;
wr_ujnc_rt_j_hit.:
      DM(-60, I5) = I12;                // the return address, in its own word
      R0 = DM(-0x6fffa800);
      R0 = TRUNC F0;
      DM(324, I5) = R0;
      R2 = R2 - R2;                     // 0
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x82c1e4;                   // -> wr_ujnc_else_291.
      R2 = 0x1;
.GLOBAL wr_ujnc_else_291.;
wr_ujnc_else_291.:
      DM(323, I5) = R2;
      M4 = 0xf;
      I4 = -0x6efffde4;
      R0 = DM(7, I2);
.GLOBAL wr_ujnc_OVER_292.;
wr_ujnc_OVER_292.:
      DM(-32, I5) = R0;
      R0 = DM(7, I4);
      R1 = 0x38d1b717;                  // 9.999999747378752e-05
      F0 = MAX(F0, F1);
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      I12 = 0x82c200;                        // return address - 1: wr_ujnc_ret_293. - 1
      JUMP 0x82cf47;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_293.;
wr_ujnc_ret_293.:
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x82c20d;                        // return address - 1: wr_ujnc_ret_294. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_294.;
wr_ujnc_ret_294.:
      DM(7, I4) = R0;
      R0 = DM(9, I4);
      R1 = R1 - R1;                     // 0.0
      F0 = MAX(F0, F1);
      DM(9, I4) = R0;
      R1 = DM(10, I4);
      F0 = F0 * F1;
      DM(10, I4) = R0;
      R0 = DM(11, I4);
      R1 = R1 - R1;                     // 0.0
      F0 = MAX(F0, F1);
      R1 = 0x3f000000;                  // 0.5
      F0 = MIN(F0, F1);
      DM(11, I4) = R0;
      R0 = DM(323, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82c241;                   // -> wr_ujnc_else_295.
      R0 = DM(7, I4);
      R1 = DM(7, I4);
      F0 = F0 * F1;
      DM(7, I4) = R0;
      R0 = 0x40000000;                  // 2.0
      R1 = DM(11, I4);
      F0 = F0 - F1;
      R1 = DM(11, I4);
      F0 = F0 * F1;
      DM(11, I4) = R0;
.GLOBAL wr_ujnc_else_295.;
wr_ujnc_else_295.:
      R0 = DM(I4, M4);
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      IF NE JUMP 0x82c1ee;                   // -> wr_ujnc_OVER_292.
      M4 = 0x1;
      I4 = -0x6efffe44;
      R0 = DM(8, I2);
.GLOBAL wr_ujnc_OVER_296.;
wr_ujnc_OVER_296.:
      DM(-32, I5) = R0;
      R0 = DM(0, I4);
      R1 = 0x38d1b717;                  // 9.999999747378752e-05
      F0 = MAX(F0, F1);
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      I12 = 0x82c261;                        // return address - 1: wr_ujnc_ret_297. - 1
      JUMP 0x82cf47;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_297.;
wr_ujnc_ret_297.:
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x82c26e;                        // return address - 1: wr_ujnc_ret_298. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_298.;
wr_ujnc_ret_298.:
      DM(0, I4) = R0;
      R0 = DM(323, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82c27f;                   // -> wr_ujnc_else_299.
      R0 = DM(0, I4);
      R1 = DM(0, I4);
      F0 = F0 * F1;
      DM(0, I4) = R0;
.GLOBAL wr_ujnc_else_299.;
wr_ujnc_else_299.:
      R0 = DM(8, I4);
      R1 = DM(-23, I5);
      F0 = F0 * F1;
      R1 = DM(11, I5);
      F0 = F0 * F1;
      DM(8, I4) = R0;
      R0 = DM(I4, M4);
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      IF NE JUMP 0x82c24f;                   // -> wr_ujnc_OVER_296.
      R0 = DM(18, I5);
      R1 = 0x40000000;                  // 2.0
      COMP(F0, F1);
      IF GE JUMP 0x82c29e;                   // -> wr_ujnc_else_300.
      R0 = 0x2;
      JUMP 0x82c2b0;                         // -> wr_ujnc_fi_301.
.GLOBAL wr_ujnc_else_300.;
wr_ujnc_else_300.:
      R0 = DM(18, I5);
      R1 = 0x43f00000;                  // 480.0
      COMP(F0, F1);
      IF LE JUMP 0x82c2ac;                   // -> wr_ujnc_else_302.
      R0 = 0x1e0;
      JUMP 0x82c2b0;                         // -> wr_ujnc_fi_303.
.GLOBAL wr_ujnc_else_302.;
wr_ujnc_else_302.:
      R0 = DM(18, I5);
      R0 = TRUNC F0;
.GLOBAL wr_ujnc_fi_303.;
wr_ujnc_fi_303.:
.GLOBAL wr_ujnc_fi_301.;
wr_ujnc_fi_301.:
      DM(9, I2) = R0;
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(15, I5) = R0;
      I12 = 0x82c2bc;                        // return address - 1: wr_ujnc_ret_304. - 1
      JUMP 0x82cf47;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_304.;
wr_ujnc_ret_304.:
      R1 = 0x40000000;                  // 2.0
      F0 = F1 * F0;
      DM(15, I2) = R0;
      R0 = DM(323, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82c2d3;                   // -> wr_ujnc_else_305.
      R0 = DM(15, I2);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(15, I2) = R0;
.GLOBAL wr_ujnc_else_305.;
wr_ujnc_else_305.:
      R0 = DM(16, I5);
      DM(11, I2) = R0;
      R0 = DM(17, I5);
      R1 = 0x3e800000;                  // 0.25
      F0 = MAX(F0, F1);
      DM(12, I2) = R0;
      I12 = 0x82c2e5;                        // return address - 1: wr_ujnc_ret_306. - 1
      JUMP 0x82cf47;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_306.;
wr_ujnc_ret_306.:
      DM(13, I2) = R0;
      I12 = DM(-60, I5);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_rt_j_metal.;
wr_ujnc_rt_j_metal.:
      DM(-59, I5) = I12;                // the return address, in its own word
      R0 = DM(-0x6fffa7e4);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(13, I5) = R0;
      R0 = 0x43c80000;                  // 400.0
      R1 = DM(7, I5);
      F0 = F0 * F1;
      DM(-5, I5) = R0;
      R0 = DM(-0x6fffa7c0);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3d430c31;                  // 0.0476190485060215
      F0 = F0 * F1;
      R1 = R1 - R1;                     // 0.0
      F0 = MAX(F0, F1);
      DM(-9, I5) = R0;
      R0 = DM(-0x6fffa7ac);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = -0x40000000;                 // -2.0
      F0 = F0 * F1;
      I12 = 0x82c31f;                        // return address - 1: wr_ujnc_ret_307. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_307.;
wr_ujnc_ret_307.:
      DM(-27, I5) = R0;
      R0 = DM(13, I5);
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF GE JUMP 0x82c347;                   // -> wr_ujnc_else_308.
      R0 = DM(13, I5);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(-21, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-21, I5);
      F0 = F0 - F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 * F0;
      R2 = DM(-21, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(-25, I5) = R0;
      JUMP 0x82c364;                         // -> wr_ujnc_fi_309.
.GLOBAL wr_ujnc_else_308.;
wr_ujnc_else_308.:
      R0 = DM(13, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 - F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(-21, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-21, I5);
      F0 = F0 - F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 * F0;
      R2 = DM(-21, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(-25, I5) = R0;
.GLOBAL wr_ujnc_fi_309.;
wr_ujnc_fi_309.:
      R0 = DM(-25, I5);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      R1 = DM(-9, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(-25, I5);
      F0 = F1 * F0;
      DM(-25, I5) = R0;
      R1 = DM(-27, I5);
      F0 = F0 * F1;
      DM(-25, I5) = R0;
      R0 = DM(-5, I5);
      R1 = DM(-25, I5);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(264, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(258, I5) = R0;
      R0 = DM(13, I5);
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF GE JUMP 0x82c3ba;                   // -> wr_ujnc_else_310.
      R0 = DM(13, I5);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(-21, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-21, I5);
      F0 = F0 - F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F1 * F0;
      R1 = 0x3fb91c4e;                  // 1.446176290512085
      R2 = DM(-21, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(-25, I5) = R0;
      JUMP 0x82c3da;                         // -> wr_ujnc_fi_311.
.GLOBAL wr_ujnc_else_310.;
wr_ujnc_else_310.:
      R0 = DM(13, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 - F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(-21, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-21, I5);
      F0 = F0 - F1;
      R1 = 0x3fb91c4e;                  // 1.446176290512085
      F0 = F1 * F0;
      R1 = 0x3fb75eef;                  // 1.4325846433639526
      R2 = DM(-21, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(-25, I5) = R0;
.GLOBAL wr_ujnc_fi_311.;
wr_ujnc_fi_311.:
      R0 = DM(-25, I5);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      R1 = DM(-9, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(-25, I5);
      F0 = F1 * F0;
      DM(-25, I5) = R0;
      R1 = DM(-27, I5);
      F0 = F0 * F1;
      DM(-25, I5) = R0;
      R0 = DM(-5, I5);
      R1 = DM(-25, I5);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(265, I5) = R0;
      R0 = 0x3e2e147b;                  // 0.17000000178813934
      DM(259, I5) = R0;
      R0 = DM(13, I5);
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF GE JUMP 0x82c432;                   // -> wr_ujnc_else_312.
      R0 = DM(13, I5);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(-21, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-21, I5);
      F0 = F0 - F1;
      R1 = 0x40400000;                  // 3.0
      F0 = F1 * F0;
      R1 = 0x3fe3c1a7;                  // 1.77934730052948
      R2 = DM(-21, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(-25, I5) = R0;
      JUMP 0x82c452;                         // -> wr_ujnc_fi_313.
.GLOBAL wr_ujnc_else_312.;
wr_ujnc_else_312.:
      R0 = DM(13, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 - F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(-21, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-21, I5);
      F0 = F0 - F1;
      R1 = 0x3fe3c1a7;                  // 1.77934730052948
      F0 = F1 * F0;
      R1 = 0x3fdbb6a3;                  // 1.7165111303329468
      R2 = DM(-21, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(-25, I5) = R0;
.GLOBAL wr_ujnc_fi_313.;
wr_ujnc_fi_313.:
      R0 = DM(-25, I5);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      R1 = DM(-9, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(-25, I5);
      F0 = F1 * F0;
      DM(-25, I5) = R0;
      R1 = DM(-27, I5);
      F0 = F0 * F1;
      DM(-25, I5) = R0;
      R0 = DM(-5, I5);
      R1 = DM(-25, I5);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(266, I5) = R0;
      R0 = 0x3ed1eb85;                  // 0.4099999964237213
      DM(260, I5) = R0;
      R0 = DM(13, I5);
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF GE JUMP 0x82c4aa;                   // -> wr_ujnc_else_314.
      R0 = DM(13, I5);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(-21, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-21, I5);
      F0 = F0 - F1;
      R1 = 0x40800000;                  // 4.0
      F0 = F1 * F0;
      R1 = 0x3fff3082;                  // 1.9936678409576416
      R2 = DM(-21, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(-25, I5) = R0;
      JUMP 0x82c4ca;                         // -> wr_ujnc_fi_315.
.GLOBAL wr_ujnc_else_314.;
wr_ujnc_else_314.:
      R0 = DM(13, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 - F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(-21, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-21, I5);
      F0 = F0 - F1;
      R1 = 0x3fff3082;                  // 1.9936678409576416
      F0 = F1 * F0;
      R1 = 0x40121da0;                  // 2.2830581665039062
      R2 = DM(-21, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(-25, I5) = R0;
.GLOBAL wr_ujnc_fi_315.;
wr_ujnc_fi_315.:
      R0 = DM(-25, I5);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      R1 = DM(-9, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(-25, I5);
      F0 = F1 * F0;
      DM(-25, I5) = R0;
      R0 = DM(-5, I5);
      R1 = DM(-25, I5);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(267, I5) = R0;
      R0 = 0x3f170a3d;                  // 0.5899999737739563
      DM(261, I5) = R0;
      R0 = DM(13, I5);
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF GE JUMP 0x82c51d;                   // -> wr_ujnc_else_316.
      R0 = DM(13, I5);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(-21, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-21, I5);
      F0 = F0 - F1;
      R1 = 0x40a00000;                  // 5.0
      F0 = F1 * F0;
      R1 = 0x4022f229;                  // 2.546030282974243
      R2 = DM(-21, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(-25, I5) = R0;
      JUMP 0x82c53d;                         // -> wr_ujnc_fi_317.
.GLOBAL wr_ujnc_else_316.;
wr_ujnc_else_316.:
      R0 = DM(13, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 - F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(-21, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-21, I5);
      F0 = F0 - F1;
      R1 = 0x4022f229;                  // 2.546030282974243
      F0 = F1 * F0;
      R1 = 0x4037d216;                  // 2.8721976280212402
      R2 = DM(-21, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(-25, I5) = R0;
.GLOBAL wr_ujnc_fi_317.;
wr_ujnc_fi_317.:
      R0 = DM(-25, I5);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      R1 = DM(-9, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(-25, I5);
      F0 = F1 * F0;
      DM(-25, I5) = R0;
      R0 = DM(-5, I5);
      R1 = DM(-25, I5);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(268, I5) = R0;
      R0 = 0x3f3ae148;                  // 0.7300000190734863
      DM(262, I5) = R0;
      R0 = DM(13, I5);
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF GE JUMP 0x82c590;                   // -> wr_ujnc_else_318.
      R0 = DM(13, I5);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(-21, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-21, I5);
      F0 = F0 - F1;
      R1 = 0x40c00000;                  // 6.0
      F0 = F1 * F0;
      R1 = 0x402856ca;                  // 2.6302971839904785
      R2 = DM(-21, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(-25, I5) = R0;
      JUMP 0x82c5b0;                         // -> wr_ujnc_fi_319.
.GLOBAL wr_ujnc_else_318.;
wr_ujnc_else_318.:
      R0 = DM(13, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 - F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(-21, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-21, I5);
      F0 = F0 - F1;
      R1 = 0x402856ca;                  // 2.6302971839904785
      F0 = F1 * F0;
      R1 = 0x40562c3a;                  // 3.346449375152588
      R2 = DM(-21, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(-25, I5) = R0;
.GLOBAL wr_ujnc_fi_319.;
wr_ujnc_fi_319.:
      R0 = DM(-25, I5);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      R1 = DM(-9, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(-25, I5);
      F0 = F1 * F0;
      DM(-25, I5) = R0;
      R0 = DM(-5, I5);
      R1 = DM(-25, I5);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(269, I5) = R0;
      R0 = 0x3f63d70a;                  // 0.8899999856948853
      DM(263, I5) = R0;
      R0 = DM(-0x6fffa7f0);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(-9, I5) = R0;
      R0 = DM(-0x6fffa7f4);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3c800000;                  // 0.015625
      F0 = F0 * F1;
      I12 = 0x82c5f4;                        // return address - 1: wr_ujnc_ret_320. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_320.;
wr_ujnc_ret_320.:
      R1 = DM(-9, I5);
      R2 = DM(-9, I5);
      F1 = F1 * F2;
      R2 = 0x3ecccccd;                  // 0.4000000059604645
      F1 = F2 * F1;
      R2 = 0x3ca3d70a;                  // 0.019999999552965164
      F1 = F2 + F1;
      F0 = F1 * F0;
      DM(-27, I5) = R0;
      R0 = DM(-0x6fffa7c8);
      R1 = 0x42fe0000;                  // 127.0
      COMP(F0, F1);
      IF EQ JUMP 0x82c62e;                   // -> wr_ujnc_else_321.
      R0 = DM(-0x6fffa7c8);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(-9, I5) = R0;
      R1 = DM(-9, I5);
      F0 = F0 * F1;
      R1 = 0x3f75c28f;                  // 0.9599999785423279
      F0 = F1 * F0;
      R1 = 0x3d23d70a;                  // 0.03999999910593033
      F0 = F1 + F0;
      R1 = DM(-27, I5);
      F0 = F1 * F0;
      DM(-27, I5) = R0;
.GLOBAL wr_ujnc_else_321.;
wr_ujnc_else_321.:
      I12 = 0x82c633;                        // return address - 1: wr_ujnc_rret_322. - 1
      JUMP 0x82ca7e;                         // -> wr_ujnc_rt_j_mk.
.GLOBAL wr_ujnc_rret_322.;
wr_ujnc_rret_322.:
      R0 = DM(-0x6fffa7e8);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = DM(11, I5);
      F0 = F0 * F1;
      R1 = 0x3e876c8b;                  // 0.2644999921321869
      F0 = F0 * F1;
      DM(254, I5) = R0;
      R0 = DM(-0x6fffa7ec);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = DM(11, I5);
      F0 = F0 * F1;
      R1 = 0x3f4b2fec;                  // 0.7936999797821045
      F0 = F0 * F1;
      DM(255, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(252, I5) = R0;
      R0 = 0x1;
      DM(278, I5) = R0;
      DM(279, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(280, I5) = R0;
      DM(281, I5) = R0;
      R0 = -0x1;
      DM(282, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(284, I5) = R0;
      DM(285, I5) = R0;
      DM(286, I5) = R0;
      R0 = 0x3ebfd2e1;                  // 0.37465575337409973
      DM(287, I5) = R0;
      R0 = 0x3ecccc6d;                  // 0.39999714493751526
      DM(288, I5) = R0;
      R0 = 0x3e9488be;                  // 0.29010576009750366
      DM(289, I5) = R0;
      R0 = -0x41722ec3;                 // -0.2769869863986969
      DM(290, I5) = R0;
      R0 = 0x3ed6ee84;                  // 0.4197884798049927
      DM(291, I5) = R0;
      R0 = 0x3f0ccccd;                  // 0.550000011920929
      DM(292, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(293, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      DM(294, I5) = R0;
      R0 = 0x401851ec;                  // 2.380000114440918
      DM(295, I5) = R0;
      I12 = 0x82c6b5;                        // return address - 1: wr_ujnc_rret_323. - 1
      JUMP 0x82caa5;                         // -> wr_ujnc_rt_j_hat.
.GLOBAL wr_ujnc_rret_323.;
wr_ujnc_rret_323.:
      R0 = 0x1;
      DM(251, I5) = R0;
      I12 = DM(-59, I5);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_rt_j_snoise.;
wr_ujnc_rt_j_snoise.:
      DM(-58, I5) = I12;                // the return address, in its own word
      R0 = DM(-0x6fffa7e4);
      R1 = 0x42c00000;                  // 96.0
      F0 = F0 - F1;
      R1 = 0x3d042108;                  // 0.032258063554763794
      F0 = F0 * F1;
      DM(13, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(254, I5) = R0;
      R0 = DM(13, I5);
      R1 = DM(11, I5);
      F0 = F0 * F1;
      DM(255, I5) = R0;
      R0 = DM(-0x6fffa7f4);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x408fbda5;                  // 4.4918999671936035
      F0 = F1 * F0;
      I12 = 0x82c6eb;                        // return address - 1: wr_ujnc_ret_324. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_324.;
wr_ujnc_ret_324.:
      R1 = 0x3cb43958;                  // 0.02199999988079071
      F0 = F1 * F0;
      DM(-27, I5) = R0;
      I12 = 0x82c6f8;                        // return address - 1: wr_ujnc_rret_325. - 1
      JUMP 0x82ca7e;                         // -> wr_ujnc_rt_j_mk.
.GLOBAL wr_ujnc_rret_325.;
wr_ujnc_rret_325.:
      R0 = R0 - R0;                     // 0
      DM(278, I5) = R0;
      R0 = 0x1;
      DM(279, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(280, I5) = R0;
      DM(281, I5) = R0;
      R0 = -0x1;
      DM(282, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(284, I5) = R0;
      DM(285, I5) = R0;
      DM(286, I5) = R0;
      R0 = 0x3f4a42c4;                  // 0.790081262588501
      DM(287, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(288, I5) = R0;
      R0 = 0x3e84a278;                  // 0.259052038192749
      DM(289, I5) = R0;
      R0 = -0x406c96c0;                 // -1.1516494750976562
      DM(290, I5) = R0;
      R0 = 0x3ef6bb10;                  // 0.48189592361450195
      DM(291, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(292, I5) = R0;
      R0 = 0x3f4ccccd;                  // 0.800000011920929
      DM(293, I5) = R0;
      R0 = 0x3f666666;                  // 0.8999999761581421
      DM(294, I5) = R0;
      R0 = 0x3e4ccccd;                  // 0.20000000298023224
      DM(295, I5) = R0;
      R0 = DM(13, I5);
      R1 = DM(13, I5);
      F0 = F0 * F1;
      R1 = 0x40a00000;                  // 5.0
      F0 = F1 * F0;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      R0 = TRUNC F0;
      R12 = 0x1;
      R0 = R12 + R0;
      DM(279, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(252, I5) = R0;
      R0 = 0x1;
      DM(251, I5) = R0;
      I12 = DM(-58, I5);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_rt_j_hands.;
wr_ujnc_rt_j_hands.:
      DM(-57, I5) = I12;                // the return address, in its own word
      R0 = DM(-0x6fffa7ec);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3c820821;                  // 0.01587301678955555
      F0 = F0 * F1;
      DM(13, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(254, I5) = R0;
      R0 = DM(13, I5);
      R1 = DM(11, I5);
      F0 = F0 * F1;
      DM(255, I5) = R0;
      R0 = DM(-0x6fffa7f0);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(-9, I5) = R0;
      R1 = DM(-9, I5);
      F0 = F0 * F1;
      R1 = 0x3c83126f;                  // 0.01600000075995922
      F0 = F1 * F0;
      R1 = 0x39d1b717;                  // 0.00039999998989515007
      F0 = F1 + F0;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      DM(-5, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(278, I5) = R0;
      R0 = 0x1;
      DM(279, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(280, I5) = R0;
      DM(281, I5) = R0;
      R0 = -0x1;
      DM(282, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(284, I5) = R0;
      DM(285, I5) = R0;
      DM(286, I5) = R0;
      R0 = 0x3f388d2b;                  // 0.7209040522575378
      DM(287, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(288, I5) = R0;
      DM(292, I5) = R0;
      R0 = 0x3e800000;                  // 0.25
      DM(293, I5) = R0;
      R0 = 0x3fcccccd;                  // 1.600000023841858
      DM(294, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      DM(295, I5) = R0;
      R0 = DM(-5, I5);
      R1 = R1 - R1;                     // 0.0
      F0 = F0 * F1;
      R0 = TRUNC F0;
      DM(296, I5) = R0;
      R0 = 0x3f400000;                  // 0.75
      DM(300, I5) = R0;
      R0 = DM(-5, I5);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 * F1;
      R0 = TRUNC F0;
      DM(297, I5) = R0;
      R0 = 0x3f666666;                  // 0.8999999761581421
      DM(301, I5) = R0;
      R0 = DM(-5, I5);
      R1 = 0x40066666;                  // 2.0999999046325684
      F0 = F0 * F1;
      R0 = TRUNC F0;
      DM(298, I5) = R0;
      R0 = 0x3f4ccccd;                  // 0.800000011920929
      DM(302, I5) = R0;
      R0 = DM(-5, I5);
      R1 = 0x40533333;                  // 3.299999952316284
      F0 = F0 * F1;
      R0 = TRUNC F0;
      DM(299, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(303, I5) = R0;
      R0 = DM(296, I5);
      DM(282, I5) = R0;
      R0 = 0x3ee66666;                  // 0.44999998807907104
      DM(286, I5) = R0;
      R0 = 0x3f7ed14c;                  // 0.9953811168670654
      DM(285, I5) = R0;
      R0 = DM(-0x6fffa7e4);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(-9, I5) = R0;
      R1 = DM(-9, I5);
      F0 = F0 * F1;
      R1 = 0x3e800000;                  // 0.25
      F0 = F1 * F0;
      R1 = 0x3ca3d70a;                  // 0.019999999552965164
      F0 = F1 + F0;
      R1 = DM(-0x6fffa7f4);
      R2 = 0x3c010204;                  // 0.007874015718698502
      F1 = F1 * F2;
      R2 = 0x3dcccccd;                  // 0.10000000149011612
      F1 = F2 * F1;
      F0 = F0 + F1;
      DM(-27, I5) = R0;
      I12 = 0x82c869;                        // return address - 1: wr_ujnc_rret_326. - 1
      JUMP 0x82ca7e;                         // -> wr_ujnc_rt_j_mk.
.GLOBAL wr_ujnc_rret_326.;
wr_ujnc_rret_326.:
      R0 = R0 - R0;                     // 0.0
      DM(252, I5) = R0;
      R0 = DM(-0x6fffa7fc);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3ccccccd;                  // 0.02500000037252903
      F0 = F0 * F1;
      I12 = 0x82c87e;                        // return address - 1: wr_ujnc_ret_327. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_327.;
wr_ujnc_ret_327.:
      R1 = 0x448fc000;                  // 1150.0
      F0 = F1 * F0;
      DM(13, I5) = R0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-21, I5) = R0;
      I12 = 0x82c891;                        // return address - 1: wr_ujnc_ret_328. - 1
      JUMP 0x82cfb6;                         // -> wr_ujnc_sub_o_sint.
.GLOBAL wr_ujnc_ret_328.;
wr_ujnc_ret_328.:
      R1 = 0x3eb6db6e;                  // 0.3571428656578064
      F0 = F0 * F1;
      DM(-25, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-25, I5);
      F0 = F0 + F1;
      I12 = 0x82c8a3;                        // return address - 1: wr_ujnc_ret_329. - 1
      JUMP 0x82cf47;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_329.;
wr_ujnc_ret_329.:
      DM(-27, I5) = R0;
      R0 = DM(-25, I5);
      R1 = DM(-27, I5);
      F0 = F0 * F1;
      DM(289, I5) = R0;
      R0 = DM(-21, I5);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 + F1;
      I12 = 0x82c8b9;                        // return address - 1: wr_ujnc_ret_330. - 1
      JUMP 0x82cfb6;                         // -> wr_ujnc_sub_o_sint.
.GLOBAL wr_ujnc_ret_330.;
wr_ujnc_ret_330.:
      R1 = -0x40000000;                 // -2.0
      F0 = F1 * F0;
      R1 = DM(-27, I5);
      F0 = F0 * F1;
      DM(290, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-25, I5);
      F0 = F0 - F1;
      R1 = DM(-27, I5);
      F0 = F0 * F1;
      DM(291, I5) = R0;
      R0 = 0x1;
      DM(251, I5) = R0;
      I12 = DM(-57, I5);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_rt_j_plunk.;
wr_ujnc_rt_j_plunk.:
      DM(-56, I5) = I12;                // the return address, in its own word
      R0 = DM(-0x6fffa7e4);
      R1 = 0x42c00000;                  // 96.0
      F0 = F0 - F1;
      R1 = 0x3d042108;                  // 0.032258063554763794
      F0 = F0 * F1;
      DM(13, I5) = R0;
      R1 = DM(11, I5);
      F0 = F0 * F1;
      DM(-9, I5) = R0;
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 * F1;
      DM(254, I5) = R0;
      R0 = DM(-9, I5);
      R1 = 0x3df5c28f;                  // 0.11999999731779099
      F0 = F0 * F1;
      DM(255, I5) = R0;
      R0 = DM(-2, I5);
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      R1 = DM(-0x6fffa7fc);
      R2 = 0x42800000;                  // 64.0
      F1 = F1 - F2;
      R2 = 0x3d2aaaab;                  // 0.0416666679084301
      F1 = F1 * F2;
      F0 = F0 - F1;
      I12 = 0x82c915;                        // return address - 1: wr_ujnc_ret_331. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_331.;
wr_ujnc_ret_331.:
      R1 = 0x43a50000;                  // 330.0
      F0 = F1 * F0;
      DM(-5, I5) = R0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-25, I5) = R0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(264, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(258, I5) = R0;
      R0 = DM(-25, I5);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(265, I5) = R0;
      R0 = 0x3e2e147b;                  // 0.17000000178813934
      DM(259, I5) = R0;
      R0 = DM(-25, I5);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(266, I5) = R0;
      R0 = 0x3ed1eb85;                  // 0.4099999964237213
      DM(260, I5) = R0;
      R0 = DM(-25, I5);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(267, I5) = R0;
      R0 = 0x3f170a3d;                  // 0.5899999737739563
      DM(261, I5) = R0;
      R0 = DM(-25, I5);
      R1 = 0x40accccd;                  // 5.400000095367432
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(268, I5) = R0;
      R0 = 0x3f3ae148;                  // 0.7300000190734863
      DM(262, I5) = R0;
      R0 = DM(-25, I5);
      R1 = 0x40accccd;                  // 5.400000095367432
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(269, I5) = R0;
      R0 = 0x3f63d70a;                  // 0.8899999856948853
      DM(263, I5) = R0;
      R0 = DM(-0x6fffa7f4);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(-9, I5) = R0;
      R1 = DM(-9, I5);
      F0 = F0 * F1;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F1 * F0;
      R1 = 0x3d4ccccd;                  // 0.05000000074505806
      F0 = F1 + F0;
      DM(-27, I5) = R0;
      I12 = 0x82c9b4;                        // return address - 1: wr_ujnc_rret_332. - 1
      JUMP 0x82ca7e;                         // -> wr_ujnc_rt_j_mk.
.GLOBAL wr_ujnc_rret_332.;
wr_ujnc_rret_332.:
      R0 = 0x1;
      DM(278, I5) = R0;
      DM(279, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(280, I5) = R0;
      DM(281, I5) = R0;
      R0 = -0x1;
      DM(282, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(284, I5) = R0;
      DM(285, I5) = R0;
      DM(286, I5) = R0;
      R0 = 0x3f2cdc00;                  // 0.67523193359375
      DM(287, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(288, I5) = R0;
      DM(292, I5) = R0;
      R0 = 0x3eb33333;                  // 0.3499999940395355
      DM(293, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(294, I5) = R0;
      R0 = 0x3f666666;                  // 0.8999999761581421
      DM(295, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(296, I5) = R0;
      R0 = 0x3fc00000;                  // 1.5
      DM(300, I5) = R0;
      R0 = -0x1;
      DM(297, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(301, I5) = R0;
      R0 = -0x1;
      DM(298, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(302, I5) = R0;
      R0 = -0x1;
      DM(299, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(303, I5) = R0;
      DM(282, I5) = R0;
      R0 = 0x3f7b980b;                  // 0.9827887415885925
      DM(285, I5) = R0;
      R0 = DM(-5, I5);
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-21, I5) = R0;
      I12 = 0x82ca2f;                        // return address - 1: wr_ujnc_ret_333. - 1
      JUMP 0x82cfb6;                         // -> wr_ujnc_sub_o_sint.
.GLOBAL wr_ujnc_ret_333.;
wr_ujnc_ret_333.:
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      DM(-25, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-25, I5);
      F0 = F0 + F1;
      I12 = 0x82ca41;                        // return address - 1: wr_ujnc_ret_334. - 1
      JUMP 0x82cf47;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_334.;
wr_ujnc_ret_334.:
      DM(-27, I5) = R0;
      R0 = DM(-25, I5);
      R1 = DM(-27, I5);
      F0 = F0 * F1;
      DM(289, I5) = R0;
      R0 = DM(-21, I5);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 + F1;
      I12 = 0x82ca57;                        // return address - 1: wr_ujnc_ret_335. - 1
      JUMP 0x82cfb6;                         // -> wr_ujnc_sub_o_sint.
.GLOBAL wr_ujnc_ret_335.;
wr_ujnc_ret_335.:
      R1 = -0x40000000;                 // -2.0
      F0 = F1 * F0;
      R1 = DM(-27, I5);
      F0 = F0 * F1;
      DM(290, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-25, I5);
      F0 = F0 - F1;
      R1 = DM(-27, I5);
      F0 = F0 * F1;
      DM(291, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(252, I5) = R0;
      R0 = 0x1;
      DM(251, I5) = R0;
      I12 = DM(-56, I5);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_rt_j_mk.;
wr_ujnc_rt_j_mk.:
      DM(-55, I5) = I12;                // the return address, in its own word
      R0 = DM(-27, I5);
      R1 = 0x38d1b717;                  // 9.999999747378752e-05
      F0 = MAX(F0, F1);
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      I12 = 0x82ca90;                        // return address - 1: wr_ujnc_ret_336. - 1
      JUMP 0x82cf47;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_336.;
wr_ujnc_ret_336.:
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x82ca9d;                        // return address - 1: wr_ujnc_ret_337. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_337.;
wr_ujnc_ret_337.:
      DM(253, I5) = R0;
      I12 = DM(-55, I5);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_rt_j_hat.;
wr_ujnc_rt_j_hat.:
      DM(-54, I5) = I12;                // the return address, in its own word
      R0 = DM(-0x6fffa7ac);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x82cabd;                   // -> wr_ujnc_else_338.
      R0 = DM(-0x6fffa7ac);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3fc00000;                  // 1.5
      F0 = F0 * F1;
      DM(308, I5) = R0;
.GLOBAL wr_ujnc_else_338.;
wr_ujnc_else_338.:
      R0 = DM(-0x6fffa7c0);
      R1 = 0x42800000;                  // 64.0
      COMP(F0, F1);
      IF GE JUMP 0x82cb86;                   // -> wr_ujnc_else_339.
      R0 = DM(-0x6fffa7c0);
      R1 = 0x3da00000;                  // 0.078125
      F0 = F0 * F1;
      R0 = TRUNC F0;
      R0 = R0 + 1;
      DM(-33, I5) = R0;
      R1 = R1 - R1;                     // 0
      COMP(R0, R1);
      IF LE JUMP 0x82cadf;                   // -> wr_ujnc_else_340.
      R0 = R0 - R0;                     // 0.0
      DM(258, I5) = R0;
      JUMP 0x82cae9;                         // -> wr_ujnc_fi_341.
.GLOBAL wr_ujnc_else_340.;
wr_ujnc_else_340.:
      R0 = R0 - R0;                     // 0.0
      DM(264, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      DM(258, I5) = R0;
.GLOBAL wr_ujnc_fi_341.;
wr_ujnc_fi_341.:
      R0 = DM(-33, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF LE JUMP 0x82caf8;                   // -> wr_ujnc_else_342.
      R0 = R0 - R0;                     // 0.0
      DM(259, I5) = R0;
      JUMP 0x82cb02;                         // -> wr_ujnc_fi_343.
.GLOBAL wr_ujnc_else_342.;
wr_ujnc_else_342.:
      R0 = R0 - R0;                     // 0.0
      DM(265, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      DM(259, I5) = R0;
.GLOBAL wr_ujnc_fi_343.;
wr_ujnc_fi_343.:
      R0 = DM(-33, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF LE JUMP 0x82cb11;                   // -> wr_ujnc_else_344.
      R0 = R0 - R0;                     // 0.0
      DM(260, I5) = R0;
      JUMP 0x82cb1b;                         // -> wr_ujnc_fi_345.
.GLOBAL wr_ujnc_else_344.;
wr_ujnc_else_344.:
      R0 = R0 - R0;                     // 0.0
      DM(266, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      DM(260, I5) = R0;
.GLOBAL wr_ujnc_fi_345.;
wr_ujnc_fi_345.:
      R0 = DM(-33, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF LE JUMP 0x82cb2a;                   // -> wr_ujnc_else_346.
      R0 = R0 - R0;                     // 0.0
      DM(261, I5) = R0;
      JUMP 0x82cb34;                         // -> wr_ujnc_fi_347.
.GLOBAL wr_ujnc_else_346.;
wr_ujnc_else_346.:
      R0 = R0 - R0;                     // 0.0
      DM(267, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      DM(261, I5) = R0;
.GLOBAL wr_ujnc_fi_347.;
wr_ujnc_fi_347.:
      R0 = DM(-33, I5);
      R1 = 0x4;
      COMP(R0, R1);
      IF LE JUMP 0x82cb43;                   // -> wr_ujnc_else_348.
      R0 = R0 - R0;                     // 0.0
      DM(262, I5) = R0;
      JUMP 0x82cb4d;                         // -> wr_ujnc_fi_349.
.GLOBAL wr_ujnc_else_348.;
wr_ujnc_else_348.:
      R0 = R0 - R0;                     // 0.0
      DM(268, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      DM(262, I5) = R0;
.GLOBAL wr_ujnc_fi_349.;
wr_ujnc_fi_349.:
      R0 = DM(-33, I5);
      R1 = 0x5;
      COMP(R0, R1);
      IF LE JUMP 0x82cb5c;                   // -> wr_ujnc_else_350.
      R0 = R0 - R0;                     // 0.0
      DM(263, I5) = R0;
      JUMP 0x82cb66;                         // -> wr_ujnc_fi_351.
.GLOBAL wr_ujnc_else_350.;
wr_ujnc_else_350.:
      R0 = R0 - R0;                     // 0.0
      DM(269, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      DM(263, I5) = R0;
.GLOBAL wr_ujnc_fi_351.;
wr_ujnc_fi_351.:
      R0 = DM(-33, I5);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(13, I5) = R0;
      R0 = 0x40c00000;                  // 6.0
      R1 = DM(13, I5);
      F0 = F0 - F1;
      DM(313, I5) = R0;
      R0 = DM(13, I5);
      I12 = 0x82cb7d;                        // return address - 1: wr_ujnc_ret_352. - 1
      JUMP 0x82cf47;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_352.;
wr_ujnc_ret_352.:
      R1 = 0x40c00000;                  // 6.0
      F0 = F1 * F0;
      DM(314, I5) = R0;
.GLOBAL wr_ujnc_else_339.;
wr_ujnc_else_339.:
      R0 = DM(-0x6fffa7cc);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x82cb98;                   // -> wr_ujnc_else_353.
      R0 = DM(-0x6fffa7cc);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(309, I5) = R0;
.GLOBAL wr_ujnc_else_353.;
wr_ujnc_else_353.:
      R0 = DM(-0x6fffa7e0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x82cbbe;                   // -> wr_ujnc_else_354.
      R0 = DM(-0x6fffa7e0);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(13, I5) = R0;
      R1 = DM(13, I5);
      F0 = F0 * F1;
      R1 = 0x42180000;                  // 38.0
      F0 = F1 * F0;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      R0 = TRUNC F0;
      R12 = 0x2;
      R0 = R12 + R0;
      DM(310, I5) = R0;
.GLOBAL wr_ujnc_else_354.;
wr_ujnc_else_354.:
      R0 = DM(-0x6fffa7dc);
      R1 = 0x42800000;                  // 64.0
      COMP(F0, F1);
      IF EQ JUMP 0x82cbd1;                   // -> wr_ujnc_else_355.
      I12 = 0x82cbcd;                        // return address - 1: wr_ujnc_rret_356. - 1
      JUMP 0x82cdc5;                         // -> wr_ujnc_rt_j_hband.
.GLOBAL wr_ujnc_rret_356.;
wr_ujnc_rret_356.:
      JUMP 0x82cbe1;                         // -> wr_ujnc_fi_357.
.GLOBAL wr_ujnc_else_355.;
wr_ujnc_else_355.:
      R0 = DM(-0x6fffa7d8);
      R1 = 0x42800000;                  // 64.0
      COMP(F0, F1);
      IF EQ JUMP 0x82cbe1;                   // -> wr_ujnc_else_358.
      I12 = 0x82cbe0;                        // return address - 1: wr_ujnc_rret_359. - 1
      JUMP 0x82cdc5;                         // -> wr_ujnc_rt_j_hband.
.GLOBAL wr_ujnc_rret_359.;
wr_ujnc_rret_359.:
.GLOBAL wr_ujnc_else_358.;
wr_ujnc_else_358.:
.GLOBAL wr_ujnc_fi_357.;
wr_ujnc_fi_357.:
      R0 = DM(-0x6fffa7d4);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x82cc28;                   // -> wr_ujnc_else_360.
      R0 = DM(-0x6fffa7d4);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = -0x3f400000;                 // -6.0
      F0 = F0 * F1;
      I12 = 0x82cbf9;                        // return address - 1: wr_ujnc_ret_361. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_361.;
wr_ujnc_ret_361.:
      DM(13, I5) = R0;
      R0 = 0x3f7b53d1;                  // 0.9817476868629456
      R1 = DM(13, I5);
      F0 = F0 * F1;
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x82cc0e;                        // return address - 1: wr_ujnc_ret_362. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_362.;
wr_ujnc_ret_362.:
      DM(287, I5) = R0;
      R0 = 0x3f6a927f;                  // 0.9162978529930115
      R1 = DM(13, I5);
      F0 = F0 * F1;
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x82cc24;                        // return address - 1: wr_ujnc_ret_363. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_363.;
wr_ujnc_ret_363.:
      DM(288, I5) = R0;
.GLOBAL wr_ujnc_else_360.;
wr_ujnc_else_360.:
      R0 = DM(-0x6fffa7d0);
      R1 = 0x42800000;                  // 64.0
      COMP(F0, F1);
      IF EQ JUMP 0x82cc4b;                   // -> wr_ujnc_else_364.
      R0 = DM(-0x6fffa7d0);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      I12 = 0x82cc42;                        // return address - 1: wr_ujnc_ret_365. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_365.;
wr_ujnc_ret_365.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F1 * F0;
      DM(294, I5) = R0;
.GLOBAL wr_ujnc_else_364.;
wr_ujnc_else_364.:
      R0 = DM(-0x6fffa7c4);
      R1 = 0x42c80000;                  // 100.0
      COMP(F0, F1);
      IF EQ JUMP 0x82cc6e;                   // -> wr_ujnc_else_366.
      R0 = DM(-0x6fffa7c4);
      R1 = 0x42c80000;                  // 100.0
      F0 = F0 - F1;
      R1 = 0x3e4ccccd;                  // 0.20000000298023224
      F0 = F0 * F1;
      I12 = 0x82cc65;                        // return address - 1: wr_ujnc_ret_367. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_367.;
wr_ujnc_ret_367.:
      R1 = 0x3f0ccccd;                  // 0.550000011920929
      F0 = F1 * F0;
      DM(292, I5) = R0;
.GLOBAL wr_ujnc_else_366.;
wr_ujnc_else_366.:
      R0 = DM(-0x6fffa7a4);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x82cc8f;                   // -> wr_ujnc_else_368.
      R0 = DM(-0x6fffa7a4);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x40a00000;                  // 5.0
      F0 = F0 * F1;
      I12 = 0x82cc86;                        // return address - 1: wr_ujnc_ret_369. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_369.;
wr_ujnc_ret_369.:
      R1 = DM(295, I5);
      F0 = F1 * F0;
      DM(295, I5) = R0;
.GLOBAL wr_ujnc_else_368.;
wr_ujnc_else_368.:
      R0 = DM(-0x6fffa7bc);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x82cca0;                   // -> wr_ujnc_else_370.
      I12 = 0x82cc9c;                        // return address - 1: wr_ujnc_rret_371. - 1
      JUMP 0x82ce56;                         // -> wr_ujnc_rt_j_hbursts.
.GLOBAL wr_ujnc_rret_371.;
wr_ujnc_rret_371.:
      JUMP 0x82ccb0;                         // -> wr_ujnc_fi_372.
.GLOBAL wr_ujnc_else_370.;
wr_ujnc_else_370.:
      R0 = DM(-0x6fffa7b8);
      R1 = 0x42800000;                  // 64.0
      COMP(F0, F1);
      IF EQ JUMP 0x82ccb0;                   // -> wr_ujnc_else_373.
      I12 = 0x82ccaf;                        // return address - 1: wr_ujnc_rret_374. - 1
      JUMP 0x82ce56;                         // -> wr_ujnc_rt_j_hbursts.
.GLOBAL wr_ujnc_rret_374.;
wr_ujnc_rret_374.:
.GLOBAL wr_ujnc_else_373.;
wr_ujnc_else_373.:
.GLOBAL wr_ujnc_fi_372.;
wr_ujnc_fi_372.:
      R0 = DM(-0x6fffa7b4);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x82cce3;                   // -> wr_ujnc_else_375.
      R0 = DM(-0x6fffa7b4);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = -0x3f300000;                 // -6.5
      F0 = F0 * F1;
      I12 = 0x82ccc8;                        // return address - 1: wr_ujnc_ret_376. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_376.;
wr_ujnc_ret_376.:
      R1 = 0x4016cbe4;                  // 2.356194496154785
      F0 = F1 * F0;
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x82ccda;                        // return address - 1: wr_ujnc_ret_377. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_377.;
wr_ujnc_ret_377.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(305, I5) = R0;
.GLOBAL wr_ujnc_else_375.;
wr_ujnc_else_375.:
      R0 = DM(-0x6fffa7b0);
      R1 = 0x42800000;                  // 64.0
      COMP(F0, F1);
      IF EQ JUMP 0x82cd05;                   // -> wr_ujnc_else_378.
      R0 = DM(-0x6fffa7b0);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3c800000;                  // 0.015625
      F0 = F0 * F1;
      R1 = 0x3d23d70a;                  // 0.03999999910593033
      F0 = F0 * F1;
      I12 = 0x82cd01;                        // return address - 1: wr_ujnc_ret_379. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_379.;
wr_ujnc_ret_379.:
      DM(307, I5) = R0;
.GLOBAL wr_ujnc_else_378.;
wr_ujnc_else_378.:
      R0 = DM(-0x6fffa7a8);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x82cdc1;                   // -> wr_ujnc_else_380.
      R0 = DM(-0x6fffa7a8);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(13, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x82cd1c;                        // return address - 1: wr_ujnc_ret_381. - 1
      JUMP 0x82d00b;                         // -> wr_ujnc_sub_jbm.
.GLOBAL wr_ujnc_ret_381.;
wr_ujnc_ret_381.:
      R1 = DM(13, I5);
      F0 = F1 * F0;
      I12 = 0x82cd26;                        // return address - 1: wr_ujnc_ret_382. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_382.;
wr_ujnc_ret_382.:
      DM(-21, I5) = R0;
      R0 = DM(264, I5);
      R1 = DM(-21, I5);
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(264, I5) = R0;
      R0 = DM(265, I5);
      R1 = DM(-21, I5);
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(265, I5) = R0;
      R0 = DM(266, I5);
      R1 = DM(-21, I5);
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(266, I5) = R0;
      R0 = DM(267, I5);
      R1 = DM(-21, I5);
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(267, I5) = R0;
      R0 = DM(268, I5);
      R1 = DM(-21, I5);
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(268, I5) = R0;
      R0 = DM(269, I5);
      R1 = DM(-21, I5);
      F0 = F0 * F1;
      R1 = 0x3eff7cee;                  // 0.49900001287460327
      F0 = MIN(F0, F1);
      DM(269, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x82cd83;                        // return address - 1: wr_ujnc_ret_383. - 1
      JUMP 0x82d00b;                         // -> wr_ujnc_sub_jbm.
.GLOBAL wr_ujnc_ret_383.;
wr_ujnc_ret_383.:
      R1 = DM(13, I5);
      R2 = 0x3f4ccccd;                  // 0.800000011920929
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(-21, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-21, I5);
      F0 = F0 + F1;
      R1 = DM(254, I5);
      F0 = F1 * F0;
      DM(254, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-21, I5);
      F0 = F0 - F1;
      R1 = DM(255, I5);
      F0 = F1 * F0;
      DM(255, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x82cdb0;                        // return address - 1: wr_ujnc_ret_384. - 1
      JUMP 0x82d00b;                         // -> wr_ujnc_sub_jbm.
.GLOBAL wr_ujnc_ret_384.;
wr_ujnc_ret_384.:
      R1 = DM(13, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      DM(252, I5) = R0;
.GLOBAL wr_ujnc_else_380.;
wr_ujnc_else_380.:
      I12 = DM(-54, I5);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_rt_j_hband.;
wr_ujnc_rt_j_hband.:
      DM(-53, I5) = I12;                // the return address, in its own word
      R0 = DM(-0x6fffa7dc);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3d800000;                  // 0.0625
      F0 = F0 * F1;
      I12 = 0x82cdd7;                        // return address - 1: wr_ujnc_ret_385. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_385.;
wr_ujnc_ret_385.:
      R1 = 0x46241000;                  // 10500.0
      F0 = F1 * F0;
      R1 = 0x468ca000;                  // 18000.0
      F0 = MIN(F0, F1);
      DM(13, I5) = R0;
      R0 = 0x42800000;                  // 64.0
      R1 = DM(-0x6fffa7d8);
      F0 = F0 - F1;
      R1 = 0x3d800000;                  // 0.0625
      F0 = F0 * F1;
      I12 = 0x82cdf4;                        // return address - 1: wr_ujnc_ret_386. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_386.;
wr_ujnc_ret_386.:
      R1 = 0x3ed55555;                  // 0.4166666567325592
      F0 = F1 * F0;
      R1 = 0x3d000000;                  // 0.03125
      F0 = MAX(F0, F1);
      R1 = 0x40000000;                  // 2.0
      F0 = MIN(F0, F1);
      DM(-25, I5) = R0;
      R0 = DM(13, I5);
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-21, I5) = R0;
      I12 = 0x82ce13;                        // return address - 1: wr_ujnc_ret_387. - 1
      JUMP 0x82cfb6;                         // -> wr_ujnc_sub_o_sint.
.GLOBAL wr_ujnc_ret_387.;
wr_ujnc_ret_387.:
      R1 = DM(-25, I5);
      F0 = F0 * F1;
      DM(-25, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-25, I5);
      F0 = F0 + F1;
      I12 = 0x82ce24;                        // return address - 1: wr_ujnc_ret_388. - 1
      JUMP 0x82cf47;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_388.;
wr_ujnc_ret_388.:
      DM(-27, I5) = R0;
      R0 = DM(-25, I5);
      R1 = DM(-27, I5);
      F0 = F0 * F1;
      DM(289, I5) = R0;
      R0 = DM(-21, I5);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 + F1;
      I12 = 0x82ce3a;                        // return address - 1: wr_ujnc_ret_389. - 1
      JUMP 0x82cfb6;                         // -> wr_ujnc_sub_o_sint.
.GLOBAL wr_ujnc_ret_389.;
wr_ujnc_ret_389.:
      R1 = -0x40000000;                 // -2.0
      F0 = F1 * F0;
      R1 = DM(-27, I5);
      F0 = F0 * F1;
      DM(290, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-25, I5);
      F0 = F0 - F1;
      R1 = DM(-27, I5);
      F0 = F0 * F1;
      DM(291, I5) = R0;
      I12 = DM(-53, I5);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_rt_j_hbursts.;
wr_ujnc_rt_j_hbursts.:
      DM(-52, I5) = I12;                // the return address, in its own word
      R0 = R0 - R0;                     // 0
      DM(296, I5) = R0;
      DM(282, I5) = R0;
      R0 = -0x1;
      DM(297, I5) = R0;
      DM(298, I5) = R0;
      DM(299, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(300, I5) = R0;
      DM(301, I5) = R0;
      DM(302, I5) = R0;
      DM(303, I5) = R0;
      R0 = DM(-0x6fffa7bc);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x82ce8d;                   // -> wr_ujnc_else_390.
      R0 = DM(-0x6fffa7bc);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x41800000;                  // 16.0
      F0 = F0 * F1;
      DM(300, I5) = R0;
.GLOBAL wr_ujnc_else_390.;
wr_ujnc_else_390.:
      R0 = 0x3f7eab8e;                  // 0.9948052167892456
      DM(285, I5) = R0;
      R0 = DM(-0x6fffa7b8);
      R1 = 0x42800000;                  // 64.0
      COMP(F0, F1);
      IF EQ JUMP 0x82cf2b;                   // -> wr_ujnc_else_391.
      R0 = DM(-0x6fffa7b8);
      R1 = 0x42800000;                  // 64.0
      COMP(F0, F1);
      IF LE JUMP 0x82ced4;                   // -> wr_ujnc_else_392.
      R0 = 0x42800000;                  // 64.0
      R1 = DM(-0x6fffa7b8);
      F0 = F0 - F1;
      R1 = 0x3d579436;                  // 0.05263157933950424
      F0 = F0 * F1;
      I12 = 0x82ceb7;                        // return address - 1: wr_ujnc_ret_393. - 1
      JUMP 0x82cf66;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_393.;
wr_ujnc_ret_393.:
      R1 = 0x3d75c28f;                  // 0.05999999865889549
      F0 = F1 * F0;
      DM(13, I5) = R0;
      R0 = 0x3f4ccccd;                  // 0.800000011920929
      DM(301, I5) = R0;
      R0 = 0x3f333333;                  // 0.699999988079071
      DM(302, I5) = R0;
      R0 = 0x3f19999a;                  // 0.6000000238418579
      DM(303, I5) = R0;
      JUMP 0x82cefe;                         // -> wr_ujnc_fi_394.
.GLOBAL wr_ujnc_else_392.;
wr_ujnc_else_392.:
      R0 = DM(-0x6fffa7b8);
      R1 = 0x3c800000;                  // 0.015625
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      R1 = 0x3e2e147b;                  // 0.17000000178813934
      F0 = F1 * F0;
      R1 = 0x3da3d70a;                  // 0.07999999821186066
      F0 = F1 + F0;
      DM(13, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      DM(301, I5) = R0;
      R0 = 0x3e800000;                  // 0.25
      DM(302, I5) = R0;
      R0 = 0x3e000000;                  // 0.125
      DM(303, I5) = R0;
.GLOBAL wr_ujnc_fi_394.;
wr_ujnc_fi_394.:
      R0 = DM(13, I5);
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      DM(13, I5) = R0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 * F1;
      R0 = TRUNC F0;
      DM(297, I5) = R0;
      R0 = DM(13, I5);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      R0 = TRUNC F0;
      DM(298, I5) = R0;
      R0 = DM(13, I5);
      R1 = 0x40400000;                  // 3.0
      F0 = F0 * F1;
      R0 = TRUNC F0;
      DM(299, I5) = R0;
      R0 = DM(253, I5);
      DM(285, I5) = R0;
.GLOBAL wr_ujnc_else_391.;
wr_ujnc_else_391.:
      I12 = DM(-52, I5);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_sub_half.;
wr_ujnc_sub_half.:
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R0 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x82cf41;                   // -> wr_ujnc_else_395.
      R0 = LSHIFT R0 BY -16;
.GLOBAL wr_ujnc_else_395.;
wr_ujnc_else_395.:
      R12 = 0xffff;
      R0 = R0 AND R12;
      JUMP (M14, I12);
.GLOBAL wr_ujnc_sub_recip.;
wr_ujnc_sub_recip.:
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
.GLOBAL wr_ujnc_sub_o_exp2.;
wr_ujnc_sub_o_exp2.:
      F15 = PASS F0;
      R12 = -0x3d040000;                // -126.0
      COMP(F15, F12);
      IF GE JUMP 0x82cf73;                   // -> wr_ujnc_else_396.
      R15 = R15 - R15;                  // 0.0
      JUMP 0x82cfb2;                         // -> wr_ujnc_fi_397.
.GLOBAL wr_ujnc_else_396.;
wr_ujnc_else_396.:
      R12 = 0x42fe0000;                 // 127.0
      F15 = MIN(F15, F12);
      R13 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP 0x82cf88;                   // -> wr_ujnc_else_398.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_ujnc_else_398.;
wr_ujnc_else_398.:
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
.GLOBAL wr_ujnc_fi_397.;
wr_ujnc_fi_397.:
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_ujnc_sub_o_sint.;
wr_ujnc_sub_o_sint.:
      F15 = PASS F0;
      R12 = 0x3f000000;                 // 0.5
      F14 = F15 + F12;
      R12 = TRUNC F14;
      R13 = R13 - R13;                  // 0
      F13 = FLOAT R12 BY R13;
      COMP(F14, F13);
      IF GE JUMP 0x82cfca;                   // -> wr_ujnc_else_399.
      R12 = 0x3f800000;                 // 1.0
      F13 = F13 - F12;
.GLOBAL wr_ujnc_else_399.;
wr_ujnc_else_399.:
      F15 = F15 - F13;
      R12 = 0x3e800000;                 // 0.25
      COMP(F15, F12);
      IF LE JUMP 0x82cfda;                   // -> wr_ujnc_else_400.
      R12 = 0x3f000000;                 // 0.5
      F15 = F12 - F15;
      JUMP 0x82cfe6;                         // -> wr_ujnc_fi_401.
.GLOBAL wr_ujnc_else_400.;
wr_ujnc_else_400.:
      R12 = -0x41800000;                // -0.25
      COMP(F15, F12);
      IF GE JUMP 0x82cfe6;                   // -> wr_ujnc_else_402.
      R12 = -0x41000000;                // -0.5
      F15 = F12 - F15;
.GLOBAL wr_ujnc_else_402.;
wr_ujnc_else_402.:
.GLOBAL wr_ujnc_fi_401.;
wr_ujnc_fi_401.:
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
.GLOBAL wr_ujnc_sub_jbm.;
wr_ujnc_sub_jbm.:
      F15 = PASS F0;
      R15 = DM(256, I5);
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
      DM(256, I5) = R15;
      R12 = -0x1f;
      F15 = FLOAT R15 BY R12;
      F0 = PASS F15;
      JUMP (M14, I12);
