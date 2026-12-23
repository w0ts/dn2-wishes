// u_junction.asm -- RIFT's JUNCTION (machine type 40) as a genie unit. RIFT by De-Pattern (DN2-Rift),
// AGPL-3.0 (src/dnfw/rift/NOTICE.md). GENERATED from dnfw.rift.genie (unit); do not edit.

.SECTION/PM seg_pmco;

.GLOBAL wr_rift_u_junction.;
wr_rift_u_junction.:
      R0 = -0x6effff00;
      I5 = R0;                          // the hot scratch's base + WIN words (area 1)
      R0 = DM(0x26fc0c);
      R0 = PASS R0;
      IF EQ JUMP 0x826822;                   // -> wr_ujnc_else_1.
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
      I12 = 0x826853;                        // return address - 1: wr_ujnc_ret_2. - 1
      JUMP 0x828e2d;                         // -> wr_ujnc_sub_half.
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
      I12 = 0x82686b;                        // return address - 1: wr_ujnc_ret_3. - 1
      JUMP 0x828e2d;                         // -> wr_ujnc_sub_half.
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
      IF EQ JUMP 0x8268a9;                   // -> wr_ujnc_else_4.
      R12 = DM(9, I5);
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0x15b;
.GLOBAL wr_ujnc_loop_5.;
wr_ujnc_loop_5.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x826889;                   // -> wr_ujnc_loop_5.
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
      IF EQ JUMP 0x8268c1;                   // -> wr_ujnc_else_6.
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      DM(0, I2) = R0;
.GLOBAL wr_ujnc_else_6.;
wr_ujnc_else_6.:
      R0 = DM(5, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x8268ce;                   // -> wr_ujnc_else_7.
      R0 = R0 - R0;                     // 0
      DM(351, I2) = R0;
      JUMP 0x826960;                         // -> wr_ujnc_fi_8.
.GLOBAL wr_ujnc_else_7.;
wr_ujnc_else_7.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x826960;                   // -> wr_ujnc_else_9.
      R0 = DM(351, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x82694d;                   // -> wr_ujnc_else_10.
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
      IF NE JUMP 0x8268f0;                   // -> wr_ujnc_loop_11.
      R0 = DM(351, I2);
      R6 = LSHIFT R0 BY -30;
      R12 = 0x3fffffff;
      R0 = R0 AND R12;
      R12 = 0x37800000;                 // 1.52587890625e-05
      COMP(F7, F12);
      IF GE JUMP 0x82693c;                   // -> wr_ujnc_else_12.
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
      IF GT JUMP 0x826935;                   // -> wr_ujnc_else_13.
      R11 = 0x1;
      R0 = R11 + R0;
      R6 = PASS R6;
      IF EQ JUMP 0x826932;                   // -> wr_ujnc_else_14.
      R0 = 0x1;
.GLOBAL wr_ujnc_else_14.;
wr_ujnc_else_14.:
      JUMP 0x826939;                         // -> wr_ujnc_fi_15.
.GLOBAL wr_ujnc_else_13.;
wr_ujnc_else_13.:
      R11 = 0x20;
      R0 = R11 + R0;
.GLOBAL wr_ujnc_fi_15.;
wr_ujnc_fi_15.:
      JUMP 0x82693e;                         // -> wr_ujnc_fi_16.
.GLOBAL wr_ujnc_else_12.;
wr_ujnc_else_12.:
      R0 = 0x1;
.GLOBAL wr_ujnc_fi_16.;
wr_ujnc_fi_16.:
      DM(351, I2) = R0;
      R12 = 0x800;
      COMP(R0, R12);
      IF LE JUMP 0x82694a;                   // -> wr_ujnc_else_17.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_ujnc_else_17.;
wr_ujnc_else_17.:
      JUMP 0x826960;                         // -> wr_ujnc_fi_18.
.GLOBAL wr_ujnc_else_10.;
wr_ujnc_else_10.:
      R10 = DM(0x26fc04);
      R0 = 0x1;
      R0 = LSHIFT R0 BY R10;
      R11 = DM(0x25c4b0);
      R0 = R0 AND R11;
      IF EQ JUMP 0x826960;                   // -> wr_ujnc_else_19.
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
      IF EQ JUMP 0x8269c3;                   // -> wr_ujnc_else_20.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      R9 = PASS R10;
      R12 = -0x6e000000;
      I4 = R12;
      R8 = -0x6fffa800;
      R11 = 0x20;
.GLOBAL wr_ujnc_loop_21.;
wr_ujnc_loop_21.:
      R10 = DM(I4, M6);
      R14 = DM(I4, M6);
      R15 = DM(I4, M6);
      R5 = DM(I4, M6);
      R10 = R9 + R10;
      R12 = 0x25c48c;
      R0 = R12 + R10;
      I12 = 0x826992;                        // return address - 1: wr_ujnc_ret_22. - 1
      JUMP 0x828e2d;                         // -> wr_ujnc_sub_half.
.GLOBAL wr_ujnc_ret_22.;
wr_ujnc_ret_22.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R4 = MIN(R4, R14);
      R5 = PASS R5;
      IF EQ JUMP 0x8269a7;                   // -> wr_ujnc_else_23.
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      F4 = F4 * F5;
      R6 = 0x3f008312;                  // 0.5019999742507935
      F4 = F4 + F6;
      R4 = TRUNC F4;
.GLOBAL wr_ujnc_else_23.;
wr_ujnc_else_23.:
      R15 = PASS R15;
      IF EQ JUMP 0x8269b5;                   // -> wr_ujnc_else_24.
      R4 = R4 * R15 (SSI);
      R4 = LSHIFT R4 BY -7;
      R13 = 0x1;
      R15 = R15 - R13;
      R4 = MIN(R4, R15);
.GLOBAL wr_ujnc_else_24.;
wr_ujnc_else_24.:
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      I1 = R8;
      DM(0, I1) = R4;
      R12 = 0x4;
      R8 = R8 + R12;
      R11 = R11 - 1;
      IF NE JUMP 0x826982;                   // -> wr_ujnc_loop_21.
.GLOBAL wr_ujnc_else_20.;
wr_ujnc_else_20.:
      R1 = DM(0, I2);
      R0 = DM(5, I5);
      R0 = R0 OR R1;
      IF EQ JUMP 0x826b3a;                   // -> wr_ujnc_else_25.
      R12 = DM(10, I5);
      I4 = R12;
      R12 = -0x6efffeac;
      I1 = R12;
      R10 = 0xe6;
      R11 = 0x1;
.GLOBAL wr_ujnc_loop_26.;
wr_ujnc_loop_26.:
      R0 = DM(I4, M6);
      R10 = R10 - R11, DM(I1, M6) = R0;
      IF NE JUMP 0x8269d8;                   // -> wr_ujnc_loop_26.
      R12 = -0x6efffb14;
      I1 = R12;
      R10 = 0x4e;
      R11 = 0x1;
.GLOBAL wr_ujnc_loop_27.;
wr_ujnc_loop_27.:
      R0 = DM(I4, M6);
      R10 = R10 - R11, DM(I1, M6) = R0;
      IF NE JUMP 0x8269e8;                   // -> wr_ujnc_loop_27.
      R12 = -0x6efffeac;
      I2 = R12;                         // this slot's JUNCTION voice, in L1 for the block
      DM(9, I5) = R12;
      R0 = R0 - R0;                     // 0.0
      DM(316, I5) = R0;
      DM(319, I5) = R0;
      R0 = DM(5, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x826a14;                   // -> wr_ujnc_else_28.
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x826a14;                   // -> wr_ujnc_else_29.
      R0 = DM(315, I5);
      DM(316, I5) = R0;
      R0 = 0x1;
      DM(319, I5) = R0;
.GLOBAL wr_ujnc_else_29.;
wr_ujnc_else_29.:
.GLOBAL wr_ujnc_else_28.;
wr_ujnc_else_28.:
      R0 = DM(5, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x826a30;                   // -> wr_ujnc_else_30.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fc90;
      R12 = R11 + R12;
      I1 = R12;
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      I12 = 0x826a2f;                        // return address - 1: wr_ujnc_rret_31. - 1
      JUMP 0x826bba;                         // -> wr_ujnc_rt_j_trig.
.GLOBAL wr_ujnc_rret_31.;
wr_ujnc_rret_31.:
.GLOBAL wr_ujnc_else_30.;
wr_ujnc_else_30.:
      R0 = DM(5, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x826a3a;                   // -> wr_ujnc_else_32.
      R0 = R0 - R0;                     // 0
      DM(322, I5) = R0;
.GLOBAL wr_ujnc_else_32.;
wr_ujnc_else_32.:
      R0 = R0 - R0;                     // 0
      DM(318, I5) = R0;
      R0 = DM(319, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x826a73;                   // -> wr_ujnc_else_33.
      R0 = DM(-0x6fffa800);
      R0 = TRUNC F0;
      R1 = R1 - R1;                     // 0
      R12 = R12 - R12;                  // 0
      COMP(R0, R12);
      IF NE JUMP 0x826a52;                   // -> wr_ujnc_else_34.
      R1 = 0x1;
.GLOBAL wr_ujnc_else_34.;
wr_ujnc_else_34.:
      R12 = 0x1;
      COMP(R0, R12);
      IF NE JUMP 0x826a5a;                   // -> wr_ujnc_else_35.
      R1 = 0x1;
.GLOBAL wr_ujnc_else_35.;
wr_ujnc_else_35.:
      R12 = 0x3;
      COMP(R0, R12);
      IF NE JUMP 0x826a62;                   // -> wr_ujnc_else_36.
      R1 = 0x1;
.GLOBAL wr_ujnc_else_36.;
wr_ujnc_else_36.:
      R12 = 0x5;
      COMP(R0, R12);
      IF NE JUMP 0x826a6a;                   // -> wr_ujnc_else_37.
      R1 = 0x1;
.GLOBAL wr_ujnc_else_37.;
wr_ujnc_else_37.:
      R1 = PASS R1;
      IF EQ JUMP 0x826a73;                   // -> wr_ujnc_else_38.
      R0 = 0x1;
      DM(318, I5) = R0;
.GLOBAL wr_ujnc_else_38.;
wr_ujnc_else_38.:
.GLOBAL wr_ujnc_else_33.;
wr_ujnc_else_33.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF NE JUMP 0x826a95;                   // -> wr_ujnc_else_39.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_ujnc_loop_40.;
wr_ujnc_loop_40.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x826a8d;                   // -> wr_ujnc_loop_40.
      JUMP 0x826b13;                         // -> wr_ujnc_fi_41.
.GLOBAL wr_ujnc_else_39.;
wr_ujnc_else_39.:
      R0 = DM(322, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x826b0d;                   // -> wr_ujnc_else_42.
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
      IF EQ JUMP 0x826ac7;                   // -> wr_ujnc_else_43.
      R0 = R0 - R0;                     // 0.0
      DM(321, I5) = R0;
.GLOBAL wr_ujnc_else_43.;
wr_ujnc_else_43.:
      R0 = 0x20;
      DM(-34, I5) = R0;
.GLOBAL wr_ujnc_loop_44.;
wr_ujnc_loop_44.:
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
      IF NE JUMP 0x826acb;                   // -> wr_ujnc_loop_44.
      R0 = DM(321, I5);
      DM(315, I5) = R0;
      R0 = DM(321, I5);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      DM(15, I5) = R0;
      R1 = 0x38d1b717;                  // 9.999999747378752e-05
      COMP(F0, F1);
      IF GE JUMP 0x826b0a;                   // -> wr_ujnc_else_45.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
      DM(322, I5) = R0;
.GLOBAL wr_ujnc_else_45.;
wr_ujnc_else_45.:
      JUMP 0x826b13;                         // -> wr_ujnc_fi_46.
.GLOBAL wr_ujnc_else_42.;
wr_ujnc_else_42.:
      I12 = 0x826b12;                        // return address - 1: wr_ujnc_rret_47. - 1
      JUMP 0x827193;                         // -> wr_ujnc_rt_j_render.
.GLOBAL wr_ujnc_rret_47.;
wr_ujnc_rret_47.:
.GLOBAL wr_ujnc_fi_46.;
wr_ujnc_fi_46.:
.GLOBAL wr_ujnc_fi_41.;
wr_ujnc_fi_41.:
      R12 = -0x6efffeac;
      I4 = R12;
      R12 = DM(10, I5);
      I1 = R12;
      R10 = 0xe6;
      R11 = 0x1;
.GLOBAL wr_ujnc_loop_48.;
wr_ujnc_loop_48.:
      R0 = DM(I4, M6);
      R10 = R10 - R11, DM(I1, M6) = R0;
      IF NE JUMP 0x826b20;                   // -> wr_ujnc_loop_48.
      R12 = -0x6efffb14;
      I4 = R12;
      R10 = 0x4e;
      R11 = 0x1;
.GLOBAL wr_ujnc_loop_49.;
wr_ujnc_loop_49.:
      R0 = DM(I4, M6);
      R10 = R10 - R11, DM(I1, M6) = R0;
      IF NE JUMP 0x826b30;                   // -> wr_ujnc_loop_49.
      JUMP 0x826b53;                         // -> wr_ujnc_fi_50.
.GLOBAL wr_ujnc_else_25.;
wr_ujnc_else_25.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_ujnc_loop_51.;
wr_ujnc_loop_51.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x826b4e;                   // -> wr_ujnc_loop_51.
.GLOBAL wr_ujnc_fi_50.;
wr_ujnc_fi_50.:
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
      IF EQ JUMP 0x826bb3;                   // -> wr_ujnc_else_52.
      R0 = DM(351, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x826bb3;                   // -> wr_ujnc_else_53.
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
.GLOBAL wr_ujnc_loop_54.;
wr_ujnc_loop_54.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP 0x826b97;                   // -> wr_ujnc_loop_54.
      R12 = 0x3b800000;                 // 0.00390625
      COMP(F7, F12);
      IF LT JUMP 0x826bb3;                   // -> wr_ujnc_else_55.
      R0 = DM(351, I2);
      R12 = 0x40000000;
      R0 = R0 OR R12;
      DM(351, I2) = R0;
.GLOBAL wr_ujnc_else_55.;
wr_ujnc_else_55.:
.GLOBAL wr_ujnc_else_53.;
wr_ujnc_else_53.:
.GLOBAL wr_ujnc_else_52.;
wr_ujnc_else_52.:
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
.GLOBAL wr_ujnc_loop_56.;
wr_ujnc_loop_56.:
      R1 = DM(I4, M6);
      R2 = DM(I1, M6);
      R1 = R1 - R2;
      R3 = R3 OR R1;
      R10 = R10 - 1;
      IF NE JUMP 0x826bd4;                   // -> wr_ujnc_loop_56.
      R3 = PASS R3;
      IF EQ JUMP 0x826be3;                   // -> wr_ujnc_else_57.
      R0 = R0 - R0;                     // 0
      DM(13, I5) = R0;
.GLOBAL wr_ujnc_else_57.;
wr_ujnc_else_57.:
      R12 = DM(10, I5);
      I4 = R12;
      R1 = DM(-0x6fffa588);
      R2 = DM(341, I4);
      COMP(R1, R2);
      IF EQ JUMP 0x826bf4;                   // -> wr_ujnc_else_58.
      R0 = R0 - R0;                     // 0
      DM(13, I5) = R0;
.GLOBAL wr_ujnc_else_58.;
wr_ujnc_else_58.:
      R1 = DM(11, I5);
      R2 = DM(342, I4);
      COMP(R1, R2);
      IF EQ JUMP 0x826c00;                   // -> wr_ujnc_else_59.
      R0 = R0 - R0;                     // 0
      DM(13, I5) = R0;
.GLOBAL wr_ujnc_else_59.;
wr_ujnc_else_59.:
      R0 = DM(13, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x826c21;                   // -> wr_ujnc_else_60.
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
      JUMP 0x827012;                         // -> wr_ujnc_fi_61.
.GLOBAL wr_ujnc_else_60.;
wr_ujnc_else_60.:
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
      R1 = DM(-14, I5);
      R12 = DM(-0x6fffa580);
      I3 = R12;
      R1 = PASS R1;
      IF EQ JUMP 0x826c5e;                   // -> wr_ujnc_else_62.
      R0 = DM(1, I3);
      JUMP 0x826c60;                         // -> wr_ujnc_fi_63.
.GLOBAL wr_ujnc_else_62.;
wr_ujnc_else_62.:
      R0 = DM(0, I3);
.GLOBAL wr_ujnc_fi_63.;
wr_ujnc_fi_63.:
      DM(7, I2) = R0;
      R12 = DM(-0x6fffa580);
      R13 = 0x8;
      R12 = R12 + R13;
      DM(-12, I5) = R12;
      R12 = DM(9, I5);
      R13 = 0x188;
      R12 = R12 + R13;
      DM(-11, I5) = R12;
      R0 = 0xc;
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_64.;
wr_ujnc_vloop_64.:
      R12 = DM(-12, I5);
      I3 = R12;
      R0 = DM(0, I3);
      R0 = LSHIFT R0 BY 2;
      R12 = DM(9, I5);
      R0 = R12 + R0;
      R12 = 0x48;
      R0 = R12 + R0;
      R12 = DM(-11, I5);
      I4 = R12;
      DM(0, I4) = R0;
      R13 = DM(-12, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-12, I5) = R13;
      R13 = DM(-11, I5);
      R13 = R12 + R13;
      DM(-11, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x826c78;                   // -> wr_ujnc_vloop_64.
      R12 = DM(-0x6fffa580);
      R13 = 0x38;
      R12 = R12 + R13;
      DM(-12, I5) = R12;
      R12 = DM(9, I5);
      R13 = 0x1b8;
      R12 = R12 + R13;
      DM(-11, I5) = R12;
      R0 = 0xc;
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_65.;
wr_ujnc_vloop_65.:
      R12 = DM(-12, I5);
      I3 = R12;
      R0 = DM(0, I3);
      R0 = LSHIFT R0 BY 2;
      R12 = DM(9, I5);
      R0 = R12 + R0;
      R12 = 0x48;
      R0 = R12 + R0;
      R12 = DM(-11, I5);
      I4 = R12;
      DM(0, I4) = R0;
      R13 = DM(-12, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-12, I5) = R13;
      R13 = DM(-11, I5);
      R13 = R12 + R13;
      DM(-11, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x826cc3;                   // -> wr_ujnc_vloop_65.
      R12 = DM(1, I5);
      R13 = R13 - R13;                  // 0
      R12 = R12 + R13;
      I3 = R12;
      R0 = DM(0, I3);
      DM(8, I2) = R0;
      R0 = R0 - R0;                     // 0
      R12 = DM(1, I5);
      R13 = 0x2f0;
      R12 = R12 + R13;
      DM(-12, I5) = R12;
      R0 = -0x6fffa780;
      DM(-11, I5) = R0;
      R0 = 0x54;
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_66.;
wr_ujnc_vloop_66.:
      R12 = DM(-12, I5);
      I3 = R12;
      R0 = DM(0, I3);
      R12 = DM(-11, I5);
      I4 = R12;
      DM(0, I4) = R0;
      R13 = DM(-12, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-12, I5) = R13;
      R13 = DM(-11, I5);
      R13 = R12 + R13;
      DM(-11, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x826d16;                   // -> wr_ujnc_vloop_66.
      R12 = DM(1, I5);
      R13 = 0x440;
      R12 = R12 + R13;
      I3 = R12;
      R12 = DM(1, I5);
      R12 = R12 + R13;
      DM(-12, I5) = R12;
      R12 = DM(9, I5);
      R13 = 0x338;
      R12 = R12 + R13;
      DM(-11, I5) = R12;
      R0 = 0xc;
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_67.;
wr_ujnc_vloop_67.:
      R12 = DM(-12, I5);
      I3 = R12;
      R0 = DM(0, I3);
      R12 = DM(-11, I5);
      I4 = R12;
      DM(0, I4) = R0;
      R13 = DM(-12, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-12, I5) = R13;
      R13 = DM(-11, I5);
      R13 = R12 + R13;
      DM(-11, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x826d5a;                   // -> wr_ujnc_vloop_67.
      R0 = 0x3f000000;                  // 0.5
      DM(-0x6fffa630) = R0;
      DM(-0x6fffa62c) = R0;
      DM(-0x6fffa628) = R0;
      DM(-0x6fffa624) = R0;
      DM(-0x6fffa620) = R0;
      DM(-0x6fffa61c) = R0;
      DM(-0x6fffa618) = R0;
      DM(-0x6fffa614) = R0;
      DM(-0x6fffa610) = R0;
      DM(-0x6fffa60c) = R0;
      DM(-0x6fffa608) = R0;
      DM(-0x6fffa604) = R0;
      R12 = DM(1, I5);
      R13 = 0x470;
      R12 = R12 + R13;
      DM(-12, I5) = R12;
      R0 = -0x6fffa600;
      DM(-11, I5) = R0;
      R0 = 0x18;
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_68.;
wr_ujnc_vloop_68.:
      R12 = DM(-12, I5);
      I3 = R12;
      R0 = DM(0, I3);
      R12 = DM(-11, I5);
      I4 = R12;
      DM(0, I4) = R0;
      R13 = DM(-12, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-12, I5) = R13;
      R13 = DM(-11, I5);
      R13 = R12 + R13;
      DM(-11, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x826dbe;                   // -> wr_ujnc_vloop_68.
      R12 = DM(1, I5);
      R13 = 0x8;
      R12 = R12 + R13;
      I3 = R12;
      R0 = DM(0, I3);
      DM(16, I5) = R0;
      R0 = DM(1, I3);
      DM(17, I5) = R0;
      R0 = DM(2, I3);
      DM(18, I5) = R0;
      R0 = DM(3, I3);
      DM(14, I2) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(19, I5) = R0;
      DM(20, I5) = R0;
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
      IF EQ JUMP 0x826e2f;                   // -> wr_ujnc_else_69.
      R0 = DM(-0x6fffa588);
      R1 = 0x42700000;                  // 60.0
      F0 = F0 - F1;
      R1 = DM(-2, I5);
      F0 = F1 + F0;
      DM(-2, I5) = R0;
.GLOBAL wr_ujnc_else_69.;
wr_ujnc_else_69.:
      R0 = DM(-0x6fffa584);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x826e93;                   // -> wr_ujnc_else_70.
      R0 = DM(-0x6fffa780);
      DM(-5, I5) = R0;
      I12 = 0x826e42;                        // return address - 1: wr_ujnc_ret_71. - 1
      JUMP 0x828e45;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_71.;
wr_ujnc_ret_71.:
      DM(-21, I5) = R0;
      R0 = -0x6fffa780;
      DM(-8, I5) = R0;
      R0 = DM(7, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_72.;
wr_ujnc_vloop_72.:
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = DM(0, I4);
      R1 = DM(-21, I5);
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      DM(13, I5) = R0;
      R0 = DM(13, I5);
      R0 = TRUNC F0;
      R1 = 0x1;
      R0 = MAX(R0, R1);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(13, I5) = R0;
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = DM(-5, I5);
      R1 = DM(13, I5);
      F0 = F0 * F1;
      DM(0, I4) = R0;
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x826e51;                   // -> wr_ujnc_vloop_72.
      JUMP 0x826ee1;                         // -> wr_ujnc_fi_73.
.GLOBAL wr_ujnc_else_70.;
wr_ujnc_else_70.:
      R0 = DM(-0x6fffa584);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x826ee1;                   // -> wr_ujnc_else_74.
      R0 = -0x6fffa780;
      DM(-8, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(-25, I5) = R0;
      R0 = DM(7, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_75.;
wr_ujnc_vloop_75.:
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = 0x3df5c28f;                  // 0.11999999731779099
      R1 = DM(-25, I5);
      F0 = F0 * F1;
      I12 = 0x826eba;                        // return address - 1: wr_ujnc_ret_76. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_76.;
wr_ujnc_ret_76.:
      R1 = DM(0, I4);
      F0 = F1 * F0;
      DM(0, I4) = R0;
      R0 = DM(-25, I5);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(-25, I5) = R0;
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x826eab;                   // -> wr_ujnc_vloop_75.
.GLOBAL wr_ujnc_else_74.;
wr_ujnc_else_74.:
.GLOBAL wr_ujnc_fi_73.;
wr_ujnc_fi_73.:
      R0 = DM(-2, I5);
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      I12 = 0x826eec;                        // return address - 1: wr_ujnc_ret_77. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_77.;
wr_ujnc_ret_77.:
      DM(7, I5) = R0;
      R0 = -0x6fffa780;
      DM(-8, I5) = R0;
      R0 = DM(7, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_78.;
wr_ujnc_vloop_78.:
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = DM(0, I4);
      R1 = DM(7, I5);
      F0 = F0 * F1;
      DM(0, I4) = R0;
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x826efb;                   // -> wr_ujnc_vloop_78.
      R0 = DM(-0x6fffa7f8);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3e71e3c8;                  // 0.23622047901153564
      F0 = F0 - F1;
      DM(-9, I5) = R0;
      R0 = 0x40000000;                  // 2.0
      R1 = DM(-9, I5);
      F0 = F0 * F1;
      I12 = 0x826f36;                        // return address - 1: wr_ujnc_ret_79. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_79.;
wr_ujnc_ret_79.:
      DM(-23, I5) = R0;
      R0 = -0x40000000;                 // -2.0
      R1 = DM(-9, I5);
      F0 = F0 * F1;
      I12 = 0x826f44;                        // return address - 1: wr_ujnc_ret_80. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_80.;
wr_ujnc_ret_80.:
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
      I12 = 0x826f60;                        // return address - 1: wr_ujnc_ret_81. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_81.;
wr_ujnc_ret_81.:
      DM(-30, I5) = R0;
      R0 = -0x6fffa750;
      DM(-8, I5) = R0;
      R0 = DM(7, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_82.;
wr_ujnc_vloop_82.:
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = DM(0, I4);
      R1 = DM(-30, I5);
      F0 = F0 * F1;
      DM(0, I4) = R0;
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x826f6f;                   // -> wr_ujnc_vloop_82.
      R0 = -0x6fffa600;
      DM(-8, I5) = R0;
      R0 = 0x8;
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_83.;
wr_ujnc_vloop_83.:
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = DM(0, I4);
      R1 = DM(-30, I5);
      F0 = F0 * F1;
      DM(0, I4) = R0;
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x826f9e;                   // -> wr_ujnc_vloop_83.
      I12 = 0x826fc6;                        // return address - 1: wr_ujnc_rret_84. - 1
      JUMP 0x8279ee;                         // -> wr_ujnc_rt_j_rows.
.GLOBAL wr_ujnc_rret_84.;
wr_ujnc_rret_84.:
      I12 = 0x826fcc;                        // return address - 1: wr_ujnc_rret_85. - 1
      JUMP 0x827b86;                         // -> wr_ujnc_rt_j_page4.
.GLOBAL wr_ujnc_rret_85.;
wr_ujnc_rret_85.:
      I12 = 0x826fd2;                        // return address - 1: wr_ujnc_rret_86. - 1
      JUMP 0x828053;                         // -> wr_ujnc_rt_j_hit.
.GLOBAL wr_ujnc_rret_86.;
wr_ujnc_rret_86.:
      R12 = DM(10, I5);
      R13 = 0x4d4;
      R12 = R12 + R13;
      I1 = R12;
      R12 = -0x6fffa800;
      I4 = R12;
      R10 = 0x20;
      R11 = 0x1;
.GLOBAL wr_ujnc_loop_87.;
wr_ujnc_loop_87.:
      R0 = DM(I4, M6);
      R10 = R10 - R11, DM(I1, M6) = R0;
      IF NE JUMP 0x826fe3;                   // -> wr_ujnc_loop_87.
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
.GLOBAL wr_ujnc_fi_61.;
wr_ujnc_fi_61.:
      R0 = DM(20, I5);
      DM(-19, I5) = R0;
      R12 = DM(9, I5);
      R13 = 0x48;
      R12 = R12 + R13;
      DM(-11, I5) = R12;
      R0 = 0x8;
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_88.;
wr_ujnc_vloop_88.:
      R12 = DM(-11, I5);
      I4 = R12;
      R1 = DM(8, I2);
      R0 = DM(-20, I5);
      COMP(R0, R1);
      IF GE JUMP 0x82703a;                   // -> wr_ujnc_else_89.
      R0 = DM(0, I4);
      R1 = DM(-19, I5);
      F0 = F0 * F1;
      DM(0, I4) = R0;
      JUMP 0x82703d;                         // -> wr_ujnc_fi_90.
.GLOBAL wr_ujnc_else_89.;
wr_ujnc_else_89.:
      R0 = R0 - R0;                     // 0.0
      DM(0, I4) = R0;
.GLOBAL wr_ujnc_fi_90.;
wr_ujnc_fi_90.:
      R13 = DM(-11, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-11, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x827024;                   // -> wr_ujnc_vloop_88.
      R12 = DM(9, I5);
      R13 = 0xc8;
      R12 = R12 + R13;
      DM(-11, I5) = R12;
      R0 = 0xc;
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_91.;
wr_ujnc_vloop_91.:
      R12 = DM(-11, I5);
      I4 = R12;
      R1 = DM(7, I2);
      R0 = DM(-20, I5);
      COMP(R0, R1);
      IF GE JUMP 0x827079;                   // -> wr_ujnc_else_92.
      R0 = DM(0, I4);
      R1 = DM(-19, I5);
      F0 = F0 * F1;
      DM(0, I4) = R0;
      JUMP 0x82707c;                         // -> wr_ujnc_fi_93.
.GLOBAL wr_ujnc_else_92.;
wr_ujnc_else_92.:
      R0 = R0 - R0;                     // 0.0
      DM(0, I4) = R0;
.GLOBAL wr_ujnc_fi_93.;
wr_ujnc_fi_93.:
      R13 = DM(-11, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-11, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x827063;                   // -> wr_ujnc_vloop_91.
      R0 = DM(19, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x8270a2;                   // -> wr_ujnc_else_94.
      R0 = DM(18, I2);
      R1 = DM(19, I5);
      F0 = F0 + F1;
      DM(18, I2) = R0;
.GLOBAL wr_ujnc_else_94.;
wr_ujnc_else_94.:
      R12 = DM(9, I5);
      R13 = 0xf8;
      R12 = R12 + R13;
      DM(-11, I5) = R12;
      R0 = 0xc;
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_95.;
wr_ujnc_vloop_95.:
      R12 = DM(-11, I5);
      I4 = R12;
      R0 = R0 - R0;                     // 0
      DM(0, I4) = R0;
      R13 = DM(-11, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-11, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x8270b0;                   // -> wr_ujnc_vloop_95.
      R0 = 0x1;
      DM(0, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(5, I2) = R0;
      DM(304, I5) = R0;
      DM(6, I2) = R0;
      R12 = DM(9, I5);
      R13 = 0x128;
      R12 = R12 + R13;
      DM(-11, I5) = R12;
      R0 = 0xc;
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_96.;
wr_ujnc_vloop_96.:
      R12 = DM(-11, I5);
      I4 = R12;
      R0 = 0x3f800000;                  // 1.0
      DM(0, I4) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(12, I4) = R0;
      R13 = DM(-11, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-11, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x8270e9;                   // -> wr_ujnc_vloop_96.
      R0 = R0 - R0;                     // 0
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
      IF NE JUMP 0x827144;                   // -> wr_ujnc_else_97.
      I12 = 0x827143;                        // return address - 1: wr_ujnc_rret_98. - 1
      JUMP 0x8281ea;                         // -> wr_ujnc_rt_j_metal.
.GLOBAL wr_ujnc_rret_98.;
wr_ujnc_rret_98.:
.GLOBAL wr_ujnc_else_97.;
wr_ujnc_else_97.:
      R0 = DM(324, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x82715d;                   // -> wr_ujnc_else_99.
      R0 = DM(-0x6fffa7e4);
      R1 = 0x42c00000;                  // 96.0
      COMP(F0, F1);
      IF LE JUMP 0x82715d;                   // -> wr_ujnc_else_100.
      I12 = 0x82715c;                        // return address - 1: wr_ujnc_rret_101. - 1
      JUMP 0x8285bd;                         // -> wr_ujnc_rt_j_snoise.
.GLOBAL wr_ujnc_rret_101.;
wr_ujnc_rret_101.:
.GLOBAL wr_ujnc_else_100.;
wr_ujnc_else_100.:
.GLOBAL wr_ujnc_else_99.;
wr_ujnc_else_99.:
      R0 = DM(324, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x827176;                   // -> wr_ujnc_else_102.
      R0 = DM(-0x6fffa7ec);
      R1 = 0x42800000;                  // 64.0
      COMP(F0, F1);
      IF LE JUMP 0x827176;                   // -> wr_ujnc_else_103.
      I12 = 0x827175;                        // return address - 1: wr_ujnc_rret_104. - 1
      JUMP 0x828672;                         // -> wr_ujnc_rt_j_hands.
.GLOBAL wr_ujnc_rret_104.;
wr_ujnc_rret_104.:
.GLOBAL wr_ujnc_else_103.;
wr_ujnc_else_103.:
.GLOBAL wr_ujnc_else_102.;
wr_ujnc_else_102.:
      R0 = DM(324, I5);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0x82718f;                   // -> wr_ujnc_else_105.
      R0 = DM(-0x6fffa7e4);
      R1 = 0x42c00000;                  // 96.0
      COMP(F0, F1);
      IF LE JUMP 0x82718f;                   // -> wr_ujnc_else_106.
      I12 = 0x82718e;                        // return address - 1: wr_ujnc_rret_107. - 1
      JUMP 0x8287d8;                         // -> wr_ujnc_rt_j_plunk.
.GLOBAL wr_ujnc_rret_107.;
wr_ujnc_rret_107.:
.GLOBAL wr_ujnc_else_106.;
wr_ujnc_else_106.:
.GLOBAL wr_ujnc_else_105.;
wr_ujnc_else_105.:
      I12 = DM(-64, I5);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_rt_j_render.;
wr_ujnc_rt_j_render.:
      DM(-63, I5) = I12;                // the return address, in its own word
      R0 = DM(257, I5);
      R0 = PASS R0;
      IF NE JUMP 0x8272b5;                   // -> wr_ujnc_else_108.
      R0 = DM(304, I5);
      R0 = PASS R0;
      IF NE JUMP 0x8272b5;                   // -> wr_ujnc_else_109.
      R0 = R0 - R0;                     // 0.0
      DM(-27, I5) = R0;
      R12 = DM(9, I5);
      R13 = 0x48;
      R12 = R12 + R13;
      DM(-11, I5) = R12;
      R0 = DM(8, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_110.;
wr_ujnc_vloop_110.:
      R12 = DM(-11, I5);
      I4 = R12;
      R0 = DM(0, I4);
      R1 = DM(0, I4);
      F0 = F0 * F1;
      R1 = DM(-27, I5);
      F0 = F1 + F0;
      DM(-27, I5) = R0;
      R13 = DM(-11, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-11, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x8271b4;                   // -> wr_ujnc_vloop_110.
      R12 = DM(9, I5);
      R13 = 0xc8;
      R12 = R12 + R13;
      DM(-11, I5) = R12;
      R0 = DM(7, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_111.;
wr_ujnc_vloop_111.:
      R12 = DM(-11, I5);
      I4 = R12;
      R0 = DM(0, I4);
      R1 = DM(0, I4);
      F0 = F0 * F1;
      R1 = DM(-27, I5);
      F0 = F1 + F0;
      DM(-27, I5) = R0;
      R13 = DM(-11, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-11, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x8271e9;                   // -> wr_ujnc_vloop_111.
      R0 = DM(5, I2);
      R1 = DM(9, I2);
      COMP(R0, R1);
      IF GT JUMP 0x827220;                   // -> wr_ujnc_else_112.
      R0 = DM(-27, I5);
      R1 = 0x2b8cbccc;                  // 9.999999960041972e-13
      F0 = F0 + F1;
      DM(6, I2) = R0;
.GLOBAL wr_ujnc_else_112.;
wr_ujnc_else_112.:
      R0 = 0x3f800000;                  // 1.0
      DM(-4, I5) = R0;
      R0 = DM(5, I2);
      R1 = DM(9, I2);
      COMP(R0, R1);
      IF LE JUMP 0x827240;                   // -> wr_ujnc_else_113.
      R0 = DM(6, I2);
      I12 = 0x827234;                        // return address - 1: wr_ujnc_ret_114. - 1
      JUMP 0x828e45;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_114.;
wr_ujnc_ret_114.:
      R1 = DM(-27, I5);
      F0 = F1 * F0;
      R1 = 0x40800000;                  // 4.0
      F0 = MIN(F0, F1);
      DM(-4, I5) = R0;
.GLOBAL wr_ujnc_else_113.;
wr_ujnc_else_113.:
      R12 = DM(9, I5);
      R13 = 0x128;
      R12 = R12 + R13;
      DM(-11, I5) = R12;
      R0 = 0x1;
      DM(304, I5) = R0;
      R0 = DM(7, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_115.;
wr_ujnc_vloop_115.:
      R12 = DM(-11, I5);
      I4 = R12;
      R0 = DM(60, I4);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x827262;                   // -> wr_ujnc_else_116.
      R0 = R0 - R0;                     // 0
      DM(304, I5) = R0;
.GLOBAL wr_ujnc_else_116.;
wr_ujnc_else_116.:
      R0 = DM(60, I4);
      R1 = DM(-4, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(48, I4);
      F0 = F1 * F0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(6, I5) = R0;
      R0 = DM(323, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x827285;                   // -> wr_ujnc_else_117.
      R0 = DM(6, I5);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(6, I5) = R0;
.GLOBAL wr_ujnc_else_117.;
wr_ujnc_else_117.:
      R0 = DM(6, I5);
      I12 = 0x82728c;                        // return address - 1: wr_ujnc_ret_118. - 1
      JUMP 0x828eb4;                         // -> wr_ujnc_sub_o_sint.
.GLOBAL wr_ujnc_ret_118.;
wr_ujnc_ret_118.:
      DM(12, I4) = R0;
      R0 = DM(6, I5);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 + F1;
      I12 = 0x82729a;                        // return address - 1: wr_ujnc_ret_119. - 1
      JUMP 0x828eb4;                         // -> wr_ujnc_sub_o_sint.
.GLOBAL wr_ujnc_ret_119.;
wr_ujnc_ret_119.:
      DM(0, I4) = R0;
      R13 = DM(-11, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-11, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x827253;                   // -> wr_ujnc_vloop_115.
.GLOBAL wr_ujnc_else_109.;
wr_ujnc_else_109.:
.GLOBAL wr_ujnc_else_108.;
wr_ujnc_else_108.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(-13, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(-10, I5) = R0;
      DM(-4, I5) = R0;
      DM(317, I5) = R0;
      R12 = DM(9, I5);
      R13 = 0xc8;
      R12 = R12 + R13;
      DM(-12, I5) = R12;
      R12 = DM(9, I5);
      R13 = 0x48;
      R12 = R12 + R13;
      DM(-8, I5) = R12;
      R0 = DM(251, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x827345;                   // -> wr_ujnc_else_120.
      R0 = DM(307, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x827345;                   // -> wr_ujnc_else_121.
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
.GLOBAL wr_ujnc_else_121.;
wr_ujnc_else_121.:
.GLOBAL wr_ujnc_else_120.;
wr_ujnc_else_120.:
      R0 = R0 - R0;                     // 0
      DM(320, I5) = R0;
      R0 = 0x20;
      DM(-34, I5) = R0;
.GLOBAL wr_ujnc_loop_122.;
wr_ujnc_loop_122.:
      R0 = DM(-34, I5);
      R1 = 0x3;
      R0 = R0 AND R1;
      IF NE JUMP 0x82737c;                   // -> wr_ujnc_else_123.
      R0 = DM(320, I5);
      R0 = PASS R0;
      IF NE JUMP 0x82737c;                   // -> wr_ujnc_else_124.
      R8 = EMUCLK;                      // the deadline
      R9 = DM(0x2de13c);
      R8 = R8 - R9;
      R10 = DM(0x2de000);
      R11 = DM(0x2de000);
      R10 = MAX(R10, R11);
      COMP(R8, R10);
      IF LE JUMP 0x82737c;                   // -> wr_ujnc_else_125.
      R13 = DM(0x26fe90);
      R12 = 0x1;
      R13 = R13 + R12;
      DM(0x26fe90) = R13;
      R0 = 0x1;
      DM(320, I5) = R0;
.GLOBAL wr_ujnc_else_125.;
wr_ujnc_else_125.:
.GLOBAL wr_ujnc_else_124.;
wr_ujnc_else_124.:
.GLOBAL wr_ujnc_else_123.;
wr_ujnc_else_123.:
      R0 = DM(320, I5);
      R0 = PASS R0;
      IF NE JUMP 0x82794e;                   // -> wr_ujnc_else_126.
      R0 = DM(257, I5);
      R0 = PASS R0;
      IF NE JUMP 0x8275eb;                   // -> wr_ujnc_else_127.
      R0 = DM(5, I2);
      R1 = DM(323, I5);
      R0 = R0 AND R1;
      IF EQ JUMP 0x8273b1;                   // -> wr_ujnc_else_128.
      R0 = DM(326, I5);
      R1 = DM(327, I5);
      F0 = F0 + F1;
      R1 = 0x3f100000;                  // 0.5625
      F0 = F1 * F0;
      R1 = DM(325, I5);
      R2 = DM(328, I5);
      F1 = F1 + F2;
      R2 = 0x3d800000;                  // 0.0625
      F1 = F2 * F1;
      F0 = F0 - F1;
      DM(15, I5) = R0;
      JUMP 0x8275e8;                         // -> wr_ujnc_fi_129.
.GLOBAL wr_ujnc_else_128.;
wr_ujnc_else_128.:
      R0 = DM(5, I2);
      R1 = DM(9, I2);
      COMP(R0, R1);
      IF GE JUMP 0x82740d;                   // -> wr_ujnc_else_130.
      R0 = DM(5, I2);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(13, I5) = R0;
      R0 = DM(9, I2);
      F0 = FLOAT R0 BY R12;
      DM(15, I5) = R0;
      I12 = 0x8273cb;                        // return address - 1: wr_ujnc_ret_131. - 1
      JUMP 0x828e45;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_131.;
wr_ujnc_ret_131.:
      R1 = DM(13, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 + F2;
      F0 = F1 * F0;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      I12 = 0x8273dd;                        // return address - 1: wr_ujnc_ret_132. - 1
      JUMP 0x828eb4;                         // -> wr_ujnc_sub_o_sint.
.GLOBAL wr_ujnc_ret_132.;
wr_ujnc_ret_132.:
      DM(12, I5) = R0;
      R1 = DM(12, I5);
      F0 = F0 * F1;
      R1 = DM(15, I2);
      F0 = F0 * F1;
      DM(12, I5) = R0;
      R12 = DM(9, I5);
      R13 = 0x48;
      R12 = R12 + R13;
      DM(-11, I5) = R12;
      R12 = DM(-11, I5);
      I4 = R12;
      R0 = DM(8, I2);
      DM(-32, I5) = R0;
.GLOBAL wr_ujnc_vloop_133.;
wr_ujnc_vloop_133.:
      R0 = DM(16, I4);
      R1 = DM(12, I5);
      F0 = F0 * F1;
      R1 = DM(0, I4);
      F0 = F1 + F0;
      DM(0, I4) = R0;
      R0 = DM(I4, M6);
      R0 = DM(-32, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x8273f7;                   // -> wr_ujnc_vloop_133.
.GLOBAL wr_ujnc_else_130.;
wr_ujnc_else_130.:
      R0 = R0 - R0;                     // 0.0
      DM(-24, I5) = R0;
      R12 = DM(-12, I5);
      I4 = R12;
      R11 = DM(7, I2);
.GLOBAL wr_ujnc_loop_134.;
wr_ujnc_loop_134.:
      R0 = DM(48, I4);
      I3 = R0;
      R0 = DM(60, I4);
      I1 = R0;
      R8 = DM(0, I3);
      R12 = DM(0, I1);
      R4 = 0x3f3504f3;                  // 0.7071067690849304
      F0 = F8 - F12;
      F2 = F0 * F4, F1 = F8 + F12;
      R0 = DM(0, I4);
      R5 = DM(96, I4);
      R6 = DM(24, I4);
      R7 = DM(36, I4);
      F8 = F1 * F4;
      F1 = F0 * F5;
      F9 = F2 * F6;
      F13 = F1 * F7;
      F10 = F2 * F7, F12 = F9 - F13;
      F14 = F1 * F6;
      F0 = F10 + F14;
      DM(0, I4) = R0;
      F1 = F8 + F12;
      F9 = F1 * F4, F2 = F8 - F12;
      F10 = F2 * F4;
      DM(0, I3) = R9;
      DM(0, I1) = R10;
      R7 = DM(132, I4);
      R1 = R1 - R1;                     // 0.0
      COMP(F7, F1);
      IF LE JUMP 0x827514;                   // -> wr_ujnc_else_135.
      R15 = DM(4, I2);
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
      DM(4, I2) = R15;
      R12 = -0x1f;
      F15 = FLOAT R15 BY R12;
      F6 = F9 - F10;
      R0 = DM(156, I4);
      R0 = PASS R0;
      IF EQ JUMP 0x827482;                   // -> wr_ujnc_else_136.
      F13 = PASS F6;
      JUMP 0x827487;                         // -> wr_ujnc_fi_137.
.GLOBAL wr_ujnc_else_136.;
wr_ujnc_else_136.:
      R13 = 0x7fffffff;
      R13 = R6 AND R13;
.GLOBAL wr_ujnc_fi_137.;
wr_ujnc_fi_137.:
      R0 = DM(144, I4);
      F0 = F0 * F15;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(108, I4);
      F5 = F1 * F0;
      R0 = DM(10, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x8274d3;                   // -> wr_ujnc_else_138.
      DM(-28, I5) = R6;
      DM(-36, I5) = R13;
      DM(3, I5) = R5;
      DM(-7, I5) = R7;
      R0 = DM(18, I2);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x40800000;                  // 4.0
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      I12 = 0x8274b8;                        // return address - 1: wr_ujnc_ret_139. - 1
      JUMP 0x828e45;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_139.;
wr_ujnc_ret_139.:
      R1 = DM(3, I5);
      F0 = F1 * F0;
      DM(3, I5) = R0;
      R6 = DM(-28, I5);
      R13 = DM(-36, I5);
      R5 = DM(3, I5);
      R7 = DM(-7, I5);
      R0 = DM(48, I4);
      I3 = R0;
      R0 = DM(60, I4);
      I1 = R0;
      R9 = DM(0, I3);
      R10 = DM(0, I1);
.GLOBAL wr_ujnc_else_138.;
wr_ujnc_else_138.:
      R2 = DM(120, I4);
      R0 = DM(12, I4);
      R0 = PASS R0;
      IF NE JUMP 0x8274e7;                   // -> wr_ujnc_else_140.
      COMP(F13, F5);
      IF LE JUMP 0x8274e4;                   // -> wr_ujnc_else_141.
      R0 = 0x1;
      DM(12, I4) = R0;
.GLOBAL wr_ujnc_else_141.;
wr_ujnc_else_141.:
      JUMP 0x8274ee;                         // -> wr_ujnc_fi_142.
.GLOBAL wr_ujnc_else_140.;
wr_ujnc_else_140.:
      COMP(F13, F2);
      IF GE JUMP 0x8274ee;                   // -> wr_ujnc_else_143.
      R0 = R0 - R0;                     // 0
      DM(12, I4) = R0;
.GLOBAL wr_ujnc_else_143.;
wr_ujnc_else_143.:
.GLOBAL wr_ujnc_fi_142.;
wr_ujnc_fi_142.:
      R0 = DM(12, I4);
      R0 = PASS R0;
      IF EQ JUMP 0x827514;                   // -> wr_ujnc_else_144.
      COMP(F13, F2);
      IF LE JUMP 0x827514;                   // -> wr_ujnc_else_145.
      R0 = 0x3f000000;                  // 0.5
      F0 = F0 * F13;
      F1 = F13 - F2;
      F1 = F7 * F1;
      F0 = MIN(F0, F1);
      R1 = R1 - R1;                     // 0.0
      COMP(F6, F1);
      IF GE JUMP 0x827509;                   // -> wr_ujnc_else_146.
      F0 = F1 - F0;
.GLOBAL wr_ujnc_else_146.;
wr_ujnc_else_146.:
      F9 = F9 - F0;
      DM(0, I3) = R9;
      F10 = F10 + F0;
      DM(0, I1) = R10;
      R1 = DM(-24, I5);
      F1 = F1 + F0;
      DM(-24, I5) = R1;
.GLOBAL wr_ujnc_else_145.;
wr_ujnc_else_145.:
.GLOBAL wr_ujnc_else_144.;
wr_ujnc_else_144.:
.GLOBAL wr_ujnc_else_135.;
wr_ujnc_else_135.:
      R0 = DM(I4, M6);
      R11 = R11 - 1;
      IF NE JUMP 0x827416;                   // -> wr_ujnc_loop_134.
      R0 = DM(-24, I5);
      R4 = DM(11, I2);
      F8 = F0 * F4;
      R12 = DM(-8, I5);
      I1 = R12;
      R11 = DM(8, I2);
      R12 = 0x1;
.GLOBAL wr_ujnc_loop_147.;
wr_ujnc_loop_147.:
      R0 = DM(0, I1);
      R4 = DM(8, I1);
      F0 = F0 * F4;
      R4 = DM(24, I1);
      F1 = F0 * F4;
      F8 = F8 + F1;
      R11 = R11 - R12, DM(I1, M6) = R0;
      IF NE JUMP 0x827527;                   // -> wr_ujnc_loop_147.
      R12 = DM(-12, I5);
      I1 = R12;
      R11 = DM(7, I2);
      R12 = 0x1;
.GLOBAL wr_ujnc_loop_148.;
wr_ujnc_loop_148.:
      R0 = DM(0, I1);
      R4 = DM(168, I1);
      F0 = F0 * F4;
      F8 = F8 + F0;
      R11 = R11 - R12, R0 = DM(I1, M6);
      IF NE JUMP 0x82753f;                   // -> wr_ujnc_loop_148.
      DM(-14, I5) = R8;
      R0 = DM(-14, I5);
      R1 = DM(16, I2);
      F0 = F0 - F1;
      R1 = 0x3f7f29b3;                  // 0.9967300295829773
      R2 = DM(17, I2);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(-22, I5) = R0;
      R0 = DM(-14, I5);
      DM(16, I2) = R0;
      R0 = DM(-22, I5);
      DM(17, I2) = R0;
      R0 = DM(-22, I5);
      R1 = DM(12, I2);
      F0 = F0 * F1;
      DM(0, I5) = R0;
      R1 = 0x40400000;                  // 3.0
      COMP(F0, F1);
      IF LT JUMP 0x82757a;                   // -> wr_ujnc_else_149.
      R0 = 0x3f800000;                  // 1.0
      DM(0, I5) = R0;
      JUMP 0x8275b1;                         // -> wr_ujnc_fi_150.
.GLOBAL wr_ujnc_else_149.;
wr_ujnc_else_149.:
      R0 = DM(0, I5);
      R1 = -0x3fc00000;                 // -3.0
      COMP(F0, F1);
      IF GT JUMP 0x82758b;                   // -> wr_ujnc_else_151.
      R0 = -0x40800000;                 // -1.0
      DM(0, I5) = R0;
      JUMP 0x8275b1;                         // -> wr_ujnc_fi_152.
.GLOBAL wr_ujnc_else_151.;
wr_ujnc_else_151.:
      R0 = DM(0, I5);
      R1 = DM(0, I5);
      F0 = F0 * F1;
      DM(14, I5) = R0;
      R0 = 0x41100000;                  // 9.0
      R1 = DM(14, I5);
      F0 = F0 * F1;
      R1 = 0x41d80000;                  // 27.0
      F0 = F1 + F0;
      I12 = 0x8275a2;                        // return address - 1: wr_ujnc_ret_153. - 1
      JUMP 0x828e45;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_153.;
wr_ujnc_ret_153.:
      R1 = 0x41d80000;                  // 27.0
      R2 = DM(14, I5);
      F1 = F1 + F2;
      R2 = DM(0, I5);
      F1 = F2 * F1;
      F0 = F1 * F0;
      DM(0, I5) = R0;
.GLOBAL wr_ujnc_fi_152.;
wr_ujnc_fi_152.:
.GLOBAL wr_ujnc_fi_150.;
wr_ujnc_fi_150.:
      R0 = DM(0, I5);
      R1 = DM(13, I2);
      F0 = F0 * F1;
      R1 = DM(14, I2);
      F0 = F0 * F1;
      DM(15, I5) = R0;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(-4, I5);
      F0 = MAX(F1, F0);
      DM(-4, I5) = R0;
      R0 = DM(323, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x8275e8;                   // -> wr_ujnc_else_154.
      R0 = DM(326, I5);
      DM(325, I5) = R0;
      R0 = DM(327, I5);
      DM(326, I5) = R0;
      R0 = DM(328, I5);
      DM(327, I5) = R0;
      R0 = DM(15, I5);
      DM(328, I5) = R0;
      R0 = DM(326, I5);
      DM(15, I5) = R0;
.GLOBAL wr_ujnc_else_154.;
wr_ujnc_else_154.:
.GLOBAL wr_ujnc_fi_129.;
wr_ujnc_fi_129.:
      JUMP 0x8275ee;                         // -> wr_ujnc_fi_155.
.GLOBAL wr_ujnc_else_127.;
wr_ujnc_else_127.:
      R0 = R0 - R0;                     // 0.0
      DM(15, I5) = R0;
.GLOBAL wr_ujnc_fi_155.;
wr_ujnc_fi_155.:
      R0 = DM(251, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x8278b4;                   // -> wr_ujnc_else_156.
      R0 = R0 - R0;                     // 0.0
      DM(-31, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(-14, I5) = R0;
      R0 = DM(278, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x8276df;                   // -> wr_ujnc_else_157.
      R8 = R8 - R8;                     // 0.0
      R9 = 0x3f800000;                  // 1.0
      R12 = 0x3f800000;                 // 1.0
      R13 = 0x3f000000;                 // 0.5
      R14 = R14 - R14;                  // 0.0
      R0 = DM(258, I5);
      R1 = DM(264, I5);
      F0 = F0 + F1;
      COMP(F0, F12);
      IF LT JUMP 0x82761b;                   // -> wr_ujnc_else_158.
      F0 = F0 - F12;
.GLOBAL wr_ujnc_else_158.;
wr_ujnc_else_158.:
      DM(258, I5) = R0;
      COMP(F0, F13);
      IF GE JUMP 0x827626;                   // -> wr_ujnc_else_159.
      F8 = F8 + F12;
      JUMP 0x827629;                         // -> wr_ujnc_fi_160.
.GLOBAL wr_ujnc_else_159.;
wr_ujnc_else_159.:
      F8 = F8 - F12;
      F9 = F14 - F9;
.GLOBAL wr_ujnc_fi_160.;
wr_ujnc_fi_160.:
      R0 = DM(259, I5);
      R1 = DM(265, I5);
      F0 = F0 + F1;
      COMP(F0, F12);
      IF LT JUMP 0x827635;                   // -> wr_ujnc_else_161.
      F0 = F0 - F12;
.GLOBAL wr_ujnc_else_161.;
wr_ujnc_else_161.:
      DM(259, I5) = R0;
      COMP(F0, F13);
      IF GE JUMP 0x827640;                   // -> wr_ujnc_else_162.
      F8 = F8 + F12;
      JUMP 0x827643;                         // -> wr_ujnc_fi_163.
.GLOBAL wr_ujnc_else_162.;
wr_ujnc_else_162.:
      F8 = F8 - F12;
      F9 = F14 - F9;
.GLOBAL wr_ujnc_fi_163.;
wr_ujnc_fi_163.:
      R0 = DM(260, I5);
      R1 = DM(266, I5);
      F0 = F0 + F1;
      COMP(F0, F12);
      IF LT JUMP 0x82764f;                   // -> wr_ujnc_else_164.
      F0 = F0 - F12;
.GLOBAL wr_ujnc_else_164.;
wr_ujnc_else_164.:
      DM(260, I5) = R0;
      COMP(F0, F13);
      IF GE JUMP 0x82765a;                   // -> wr_ujnc_else_165.
      F8 = F8 + F12;
      JUMP 0x82765d;                         // -> wr_ujnc_fi_166.
.GLOBAL wr_ujnc_else_165.;
wr_ujnc_else_165.:
      F8 = F8 - F12;
      F9 = F14 - F9;
.GLOBAL wr_ujnc_fi_166.;
wr_ujnc_fi_166.:
      R0 = DM(261, I5);
      R1 = DM(267, I5);
      F0 = F0 + F1;
      COMP(F0, F12);
      IF LT JUMP 0x827669;                   // -> wr_ujnc_else_167.
      F0 = F0 - F12;
.GLOBAL wr_ujnc_else_167.;
wr_ujnc_else_167.:
      DM(261, I5) = R0;
      COMP(F0, F13);
      IF GE JUMP 0x827674;                   // -> wr_ujnc_else_168.
      F8 = F8 + F12;
      JUMP 0x827677;                         // -> wr_ujnc_fi_169.
.GLOBAL wr_ujnc_else_168.;
wr_ujnc_else_168.:
      F8 = F8 - F12;
      F9 = F14 - F9;
.GLOBAL wr_ujnc_fi_169.;
wr_ujnc_fi_169.:
      R0 = DM(262, I5);
      R1 = DM(268, I5);
      F0 = F0 + F1;
      COMP(F0, F12);
      IF LT JUMP 0x827683;                   // -> wr_ujnc_else_170.
      F0 = F0 - F12;
.GLOBAL wr_ujnc_else_170.;
wr_ujnc_else_170.:
      DM(262, I5) = R0;
      COMP(F0, F13);
      IF GE JUMP 0x82768e;                   // -> wr_ujnc_else_171.
      F8 = F8 + F12;
      JUMP 0x827691;                         // -> wr_ujnc_fi_172.
.GLOBAL wr_ujnc_else_171.;
wr_ujnc_else_171.:
      F8 = F8 - F12;
      F9 = F14 - F9;
.GLOBAL wr_ujnc_fi_172.;
wr_ujnc_fi_172.:
      R0 = DM(263, I5);
      R1 = DM(269, I5);
      F0 = F0 + F1;
      COMP(F0, F12);
      IF LT JUMP 0x82769d;                   // -> wr_ujnc_else_173.
      F0 = F0 - F12;
.GLOBAL wr_ujnc_else_173.;
wr_ujnc_else_173.:
      DM(263, I5) = R0;
      COMP(F0, F13);
      IF GE JUMP 0x8276a8;                   // -> wr_ujnc_else_174.
      F8 = F8 + F12;
      JUMP 0x8276ab;                         // -> wr_ujnc_fi_175.
.GLOBAL wr_ujnc_else_174.;
wr_ujnc_else_174.:
      F8 = F8 - F12;
      F9 = F14 - F9;
.GLOBAL wr_ujnc_fi_175.;
wr_ujnc_fi_175.:
      DM(-31, I5) = R8;
      DM(-14, I5) = R9;
      R0 = DM(314, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x8276c3;                   // -> wr_ujnc_else_176.
      R0 = DM(-31, I5);
      R1 = DM(313, I5);
      F0 = F0 + F1;
      R1 = DM(314, I5);
      F0 = F0 * F1;
      DM(-31, I5) = R0;
.GLOBAL wr_ujnc_else_176.;
wr_ujnc_else_176.:
      R0 = DM(309, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x8276df;                   // -> wr_ujnc_else_177.
      R0 = 0x40c00000;                  // 6.0
      R1 = DM(-14, I5);
      F0 = F0 * F1;
      R1 = DM(-31, I5);
      F0 = F0 - F1;
      R1 = DM(309, I5);
      F0 = F1 * F0;
      R1 = DM(-31, I5);
      F0 = F1 + F0;
      DM(-31, I5) = R0;
.GLOBAL wr_ujnc_else_177.;
wr_ujnc_else_177.:
.GLOBAL wr_ujnc_else_157.;
wr_ujnc_else_157.:
      R13 = DM(5, I2);
      R14 = DM(282, I5);
      COMP(R13, R14);
      IF NE JUMP 0x827767;                   // -> wr_ujnc_else_178.
      R0 = DM(281, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x82770f;                   // -> wr_ujnc_else_179.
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
.GLOBAL wr_ujnc_else_179.;
wr_ujnc_else_179.:
      R0 = DM(281, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x82772d;                   // -> wr_ujnc_else_180.
      R0 = DM(284, I5);
      R1 = DM(302, I5);
      F0 = F0 + F1;
      DM(284, I5) = R0;
      R0 = DM(299, I5);
      DM(282, I5) = R0;
      R0 = 0x3;
      DM(281, I5) = R0;
.GLOBAL wr_ujnc_else_180.;
wr_ujnc_else_180.:
      R0 = DM(281, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x82774b;                   // -> wr_ujnc_else_181.
      R0 = DM(284, I5);
      R1 = DM(301, I5);
      F0 = F0 + F1;
      DM(284, I5) = R0;
      R0 = DM(298, I5);
      DM(282, I5) = R0;
      R0 = 0x2;
      DM(281, I5) = R0;
.GLOBAL wr_ujnc_else_181.;
wr_ujnc_else_181.:
      R0 = DM(281, I5);
      R0 = PASS R0;
      IF NE JUMP 0x827767;                   // -> wr_ujnc_else_182.
      R0 = DM(284, I5);
      R1 = DM(300, I5);
      F0 = F0 + F1;
      DM(284, I5) = R0;
      R0 = DM(297, I5);
      DM(282, I5) = R0;
      R0 = 0x1;
      DM(281, I5) = R0;
.GLOBAL wr_ujnc_else_182.;
wr_ujnc_else_182.:
.GLOBAL wr_ujnc_else_178.;
wr_ujnc_else_178.:
      R0 = DM(279, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x82777c;                   // -> wr_ujnc_else_183.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x827776;                        // return address - 1: wr_ujnc_ret_184. - 1
      JUMP 0x828f09;                         // -> wr_ujnc_sub_jbm.
.GLOBAL wr_ujnc_ret_184.;
wr_ujnc_ret_184.:
      DM(-6, I5) = R0;
      JUMP 0x8277a4;                         // -> wr_ujnc_fi_185.
.GLOBAL wr_ujnc_else_183.;
wr_ujnc_else_183.:
      R0 = DM(280, I5);
      R0 = PASS R0;
      IF NE JUMP 0x82778d;                   // -> wr_ujnc_else_186.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x827789;                        // return address - 1: wr_ujnc_ret_187. - 1
      JUMP 0x828f09;                         // -> wr_ujnc_sub_jbm.
.GLOBAL wr_ujnc_ret_187.;
wr_ujnc_ret_187.:
      DM(283, I5) = R0;
.GLOBAL wr_ujnc_else_186.;
wr_ujnc_else_186.:
      R0 = DM(283, I5);
      DM(-6, I5) = R0;
      R13 = DM(280, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      R14 = DM(279, I5);
      COMP(R13, R14);
      IF LT JUMP 0x8277a1;                   // -> wr_ujnc_else_188.
      R13 = R13 - R13;                  // 0
.GLOBAL wr_ujnc_else_188.;
wr_ujnc_else_188.:
      DM(280, I5) = R13;
.GLOBAL wr_ujnc_fi_185.;
wr_ujnc_fi_185.:
      R0 = DM(254, I5);
      R1 = DM(-31, I5);
      F0 = F0 * F1;
      R1 = DM(255, I5);
      R2 = DM(-6, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(252, I5);
      R2 = DM(284, I5);
      F1 = F1 + F2;
      F0 = F1 * F0;
      DM(-16, I5) = R0;
      R0 = DM(252, I5);
      R1 = DM(253, I5);
      F0 = F0 * F1;
      DM(252, I5) = R0;
      R0 = DM(284, I5);
      R1 = DM(285, I5);
      F0 = F0 * F1;
      DM(284, I5) = R0;
      R0 = DM(271, I5);
      R1 = DM(-16, I5);
      F0 = F0 + F1;
      R1 = DM(270, I5);
      F0 = F0 - F1;
      R1 = DM(287, I5);
      F0 = F1 * F0;
      DM(8, I5) = R0;
      R0 = DM(-16, I5);
      DM(270, I5) = R0;
      R0 = DM(8, I5);
      DM(271, I5) = R0;
      R0 = DM(273, I5);
      R1 = DM(8, I5);
      F0 = F0 + F1;
      R1 = DM(272, I5);
      F0 = F0 - F1;
      R1 = DM(288, I5);
      F0 = F1 * F0;
      DM(-29, I5) = R0;
      R0 = DM(8, I5);
      DM(272, I5) = R0;
      R0 = DM(-29, I5);
      DM(273, I5) = R0;
      R0 = DM(-16, I5);
      R1 = DM(275, I5);
      F0 = F0 - F1;
      R1 = DM(289, I5);
      F0 = F1 * F0;
      R1 = DM(290, I5);
      R2 = DM(276, I5);
      F1 = F1 * F2;
      F0 = F0 - F1;
      R1 = DM(291, I5);
      R2 = DM(277, I5);
      F1 = F1 * F2;
      F0 = F0 - F1;
      DM(-28, I5) = R0;
      R0 = DM(274, I5);
      DM(275, I5) = R0;
      R0 = DM(-16, I5);
      DM(274, I5) = R0;
      R0 = DM(276, I5);
      DM(277, I5) = R0;
      R0 = DM(-28, I5);
      DM(276, I5) = R0;
      R0 = DM(-29, I5);
      R1 = DM(293, I5);
      F0 = F0 * F1;
      R1 = DM(-28, I5);
      R2 = DM(294, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(13, I5) = R0;
      R0 = DM(308, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x82785c;                   // -> wr_ujnc_else_189.
      R0 = DM(-16, I5);
      R1 = DM(308, I5);
      F0 = F0 * F1;
      R1 = DM(13, I5);
      F0 = F1 + F0;
      DM(13, I5) = R0;
.GLOBAL wr_ujnc_else_189.;
wr_ujnc_else_189.:
      R0 = DM(305, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x827879;                   // -> wr_ujnc_else_190.
      R0 = DM(13, I5);
      R1 = DM(306, I5);
      F0 = F0 - F1;
      R1 = DM(305, I5);
      F0 = F1 * F0;
      R1 = DM(306, I5);
      F0 = F1 + F0;
      DM(306, I5) = R0;
      DM(13, I5) = R0;
.GLOBAL wr_ujnc_else_190.;
wr_ujnc_else_190.:
      R0 = DM(310, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF EQ JUMP 0x8278a5;                   // -> wr_ujnc_else_191.
      R0 = DM(311, I5);
      R0 = PASS R0;
      IF NE JUMP 0x82788e;                   // -> wr_ujnc_else_192.
      R0 = DM(13, I5);
      DM(312, I5) = R0;
.GLOBAL wr_ujnc_else_192.;
wr_ujnc_else_192.:
      R0 = DM(312, I5);
      DM(13, I5) = R0;
      R13 = DM(311, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      R14 = DM(310, I5);
      COMP(R13, R14);
      IF LT JUMP 0x8278a2;                   // -> wr_ujnc_else_193.
      R13 = R13 - R13;                  // 0
.GLOBAL wr_ujnc_else_193.;
wr_ujnc_else_193.:
      DM(311, I5) = R13;
.GLOBAL wr_ujnc_else_191.;
wr_ujnc_else_191.:
      R0 = DM(15, I5);
      R1 = DM(292, I5);
      F0 = F0 * F1;
      R1 = DM(13, I5);
      R2 = DM(295, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(15, I5) = R0;
.GLOBAL wr_ujnc_else_156.;
wr_ujnc_else_156.:
      R0 = DM(15, I5);
      R1 = 0x3f8e38e4;                  // 1.1111111640930176
      F0 = F0 * F1;
      DM(0, I5) = R0;
      R1 = 0x40400000;                  // 3.0
      COMP(F0, F1);
      IF LT JUMP 0x8278cb;                   // -> wr_ujnc_else_194.
      R0 = 0x3f800000;                  // 1.0
      DM(0, I5) = R0;
      JUMP 0x827902;                         // -> wr_ujnc_fi_195.
.GLOBAL wr_ujnc_else_194.;
wr_ujnc_else_194.:
      R0 = DM(0, I5);
      R1 = -0x3fc00000;                 // -3.0
      COMP(F0, F1);
      IF GT JUMP 0x8278dc;                   // -> wr_ujnc_else_196.
      R0 = -0x40800000;                 // -1.0
      DM(0, I5) = R0;
      JUMP 0x827902;                         // -> wr_ujnc_fi_197.
.GLOBAL wr_ujnc_else_196.;
wr_ujnc_else_196.:
      R0 = DM(0, I5);
      R1 = DM(0, I5);
      F0 = F0 * F1;
      DM(14, I5) = R0;
      R0 = 0x41100000;                  // 9.0
      R1 = DM(14, I5);
      F0 = F0 * F1;
      R1 = 0x41d80000;                  // 27.0
      F0 = F1 + F0;
      I12 = 0x8278f3;                        // return address - 1: wr_ujnc_ret_198. - 1
      JUMP 0x828e45;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_198.;
wr_ujnc_ret_198.:
      R1 = 0x41d80000;                  // 27.0
      R2 = DM(14, I5);
      F1 = F1 + F2;
      R2 = DM(0, I5);
      F1 = F2 * F1;
      F0 = F1 * F0;
      DM(0, I5) = R0;
.GLOBAL wr_ujnc_fi_197.;
wr_ujnc_fi_197.:
.GLOBAL wr_ujnc_fi_195.;
wr_ujnc_fi_195.:
      R0 = DM(0, I5);
      R1 = 0x3f666666;                  // 0.8999999761581421
      F0 = F0 * F1;
      DM(15, I5) = R0;
      R0 = DM(318, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x827925;                   // -> wr_ujnc_else_199.
      R0 = DM(316, I5);
      R1 = DM(15, I5);
      F0 = F0 - F1;
      DM(316, I5) = R0;
      R1 = 0x3d000000;                  // 0.03125
      F0 = F0 * F1;
      DM(317, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(318, I5) = R0;
.GLOBAL wr_ujnc_else_199.;
wr_ujnc_else_199.:
      R0 = DM(317, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x82794b;                   // -> wr_ujnc_else_200.
      R0 = DM(316, I5);
      R1 = DM(317, I5);
      F0 = F0 - F1;
      DM(316, I5) = R0;
      R0 = DM(15, I5);
      R1 = DM(316, I5);
      F0 = F0 + F1;
      R1 = R1 - R1;                     // 0.0
      R2 = 0x3f666666;                  // 0.8999999761581421
      F1 = F1 - F2;
      F0 = MAX(F0, F1);
      R1 = 0x3f666666;                  // 0.8999999761581421
      F0 = MIN(F0, F1);
      DM(15, I5) = R0;
.GLOBAL wr_ujnc_else_200.;
wr_ujnc_else_200.:
      JUMP 0x82795a;                         // -> wr_ujnc_fi_201.
.GLOBAL wr_ujnc_else_126.;
wr_ujnc_else_126.:
      R0 = DM(321, I5);
      R1 = 0x3f7851ec;                  // 0.9700000286102295
      F0 = F0 * F1;
      DM(321, I5) = R0;
      DM(15, I5) = R0;
.GLOBAL wr_ujnc_fi_201.;
wr_ujnc_fi_201.:
      R12 = DM(-13, I5);
      I4 = R12;
      R0 = DM(15, I5);
      DM(0, I4) = R0;
      R0 = DM(15, I5);
      DM(321, I5) = R0;
      R13 = DM(-13, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-13, I5) = R13;
      R0 = DM(15, I5);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(-10, I5);
      F0 = MAX(F1, F0);
      DM(-10, I5) = R0;
      R13 = DM(5, I2);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(5, I2) = R13;
      R0 = DM(-34, I5);
      R0 = R0 - 1;
      DM(-34, I5) = R0;
      IF NE JUMP 0x82734d;                   // -> wr_ujnc_loop_122.
      R0 = DM(320, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x827997;                   // -> wr_ujnc_else_202.
      R0 = 0x1;
      DM(322, I5) = R0;
.GLOBAL wr_ujnc_else_202.;
wr_ujnc_else_202.:
      R0 = DM(15, I5);
      DM(315, I5) = R0;
      R0 = DM(251, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x8279c0;                   // -> wr_ujnc_else_203.
      R0 = DM(257, I5);
      R0 = PASS R0;
      IF NE JUMP 0x8279c0;                   // -> wr_ujnc_else_204.
      R0 = DM(5, I2);
      R1 = 0x12c0;
      COMP(R0, R1);
      IF LE JUMP 0x8279c0;                   // -> wr_ujnc_else_205.
      R0 = DM(-4, I5);
      R1 = 0x3983126f;                  // 0.0002500000118743628
      COMP(F0, F1);
      IF GE JUMP 0x8279c0;                   // -> wr_ujnc_else_206.
      R0 = 0x1;
      DM(257, I5) = R0;
.GLOBAL wr_ujnc_else_206.;
wr_ujnc_else_206.:
.GLOBAL wr_ujnc_else_205.;
wr_ujnc_else_205.:
.GLOBAL wr_ujnc_else_204.;
wr_ujnc_else_204.:
.GLOBAL wr_ujnc_else_203.;
wr_ujnc_else_203.:
      R0 = DM(5, I2);
      R1 = 0x12c0;
      COMP(R0, R1);
      IF LE JUMP 0x8279ea;                   // -> wr_ujnc_else_207.
      R0 = DM(-10, I5);
      R1 = 0x3983126f;                  // 0.0002500000118743628
      COMP(F0, F1);
      IF GE JUMP 0x8279ea;                   // -> wr_ujnc_else_208.
      R0 = DM(251, I5);
      R0 = PASS R0;
      IF NE JUMP 0x8279de;                   // -> wr_ujnc_else_209.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
      JUMP 0x8279ea;                         // -> wr_ujnc_fi_210.
.GLOBAL wr_ujnc_else_209.;
wr_ujnc_else_209.:
      R0 = DM(282, I5);
      R1 = -0x1;
      COMP(R0, R1);
      IF NE JUMP 0x8279ea;                   // -> wr_ujnc_else_211.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_ujnc_else_211.;
wr_ujnc_else_211.:
.GLOBAL wr_ujnc_fi_210.;
wr_ujnc_fi_210.:
.GLOBAL wr_ujnc_else_208.;
wr_ujnc_else_208.:
.GLOBAL wr_ujnc_else_207.;
wr_ujnc_else_207.:
      I12 = DM(-63, I5);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_rt_j_rows.;
wr_ujnc_rt_j_rows.:
      DM(-62, I5) = I12;                // the return address, in its own word
      R12 = DM(1, I5);
      R13 = 0x550;
      R12 = R12 + R13;
      I3 = R12;
      R0 = DM(0, I3);
      DM(-33, I5) = R0;
      R12 = DM(1, I5);
      R13 = 0x554;
      R12 = R12 + R13;
      DM(-3, I5) = R12;
.GLOBAL wr_ujnc_vloop_212.;
wr_ujnc_vloop_212.:
      R12 = DM(-3, I5);
      I3 = R12;
      R0 = DM(0, I3);
      R0 = LSHIFT R0 BY 2;
      R12 = -0x6fffa800;
      R0 = R12 + R0;
      I4 = R0;
      R0 = DM(0, I4);
      DM(-17, I5) = R0;
      R12 = DM(-3, I5);
      I3 = R12;
      R0 = DM(1, I3);
      DM(2, I5) = R0;
      R0 = DM(2, I3);
      DM(-15, I5) = R0;
      R0 = DM(3, I3);
      DM(-18, I5) = R0;
      R0 = DM(4, I3);
      DM(-35, I5) = R0;
      R0 = DM(-18, I5);
      R0 = PASS R0;
      IF NE JUMP 0x827a49;                   // -> wr_ujnc_else_213.
      R0 = DM(-17, I5);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3c800000;                  // 0.015625
      F0 = F0 * F1;
      R1 = DM(-35, I5);
      F0 = F1 * F0;
      I12 = 0x827a43;                        // return address - 1: wr_ujnc_ret_214. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_214.;
wr_ujnc_ret_214.:
      DM(-26, I5) = R0;
      JUMP 0x827acf;                         // -> wr_ujnc_fi_215.
.GLOBAL wr_ujnc_else_213.;
wr_ujnc_else_213.:
      R0 = DM(-18, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x827a6a;                   // -> wr_ujnc_else_216.
      R0 = DM(-17, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      R1 = DM(-35, I5);
      F0 = F1 * F0;
      I12 = 0x827a64;                        // return address - 1: wr_ujnc_ret_217. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_217.;
wr_ujnc_ret_217.:
      DM(-26, I5) = R0;
      JUMP 0x827acf;                         // -> wr_ujnc_fi_218.
.GLOBAL wr_ujnc_else_216.;
wr_ujnc_else_216.:
      R0 = DM(-18, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x827a8b;                   // -> wr_ujnc_else_219.
      R0 = DM(-17, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3f499326;                  // 0.787401556968689
      F0 = F0 - F1;
      R1 = DM(-35, I5);
      F0 = F1 * F0;
      I12 = 0x827a85;                        // return address - 1: wr_ujnc_ret_220. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_220.;
wr_ujnc_ret_220.:
      DM(-26, I5) = R0;
      JUMP 0x827acf;                         // -> wr_ujnc_fi_221.
.GLOBAL wr_ujnc_else_219.;
wr_ujnc_else_219.:
      R0 = DM(-18, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x827aa7;                   // -> wr_ujnc_else_222.
      R0 = DM(-17, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = DM(-35, I5);
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      DM(-26, I5) = R0;
      JUMP 0x827acf;                         // -> wr_ujnc_fi_223.
.GLOBAL wr_ujnc_else_222.;
wr_ujnc_else_222.:
      R0 = DM(-18, I5);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0x827abe;                   // -> wr_ujnc_else_224.
      R0 = DM(-17, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = DM(-35, I5);
      F0 = F1 * F0;
      DM(-26, I5) = R0;
      JUMP 0x827acf;                         // -> wr_ujnc_fi_225.
.GLOBAL wr_ujnc_else_224.;
wr_ujnc_else_224.:
      R0 = DM(-17, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = DM(-35, I5);
      F0 = F1 * F0;
      R1 = 0x3f000000;                  // 0.5
      F0 = F1 - F0;
      DM(-26, I5) = R0;
.GLOBAL wr_ujnc_fi_225.;
wr_ujnc_fi_225.:
.GLOBAL wr_ujnc_fi_223.;
wr_ujnc_fi_223.:
.GLOBAL wr_ujnc_fi_221.;
wr_ujnc_fi_221.:
.GLOBAL wr_ujnc_fi_218.;
wr_ujnc_fi_218.:
.GLOBAL wr_ujnc_fi_215.;
wr_ujnc_fi_215.:
      R0 = DM(2, I5);
      R1 = 0xb;
      COMP(R0, R1);
      IF LT JUMP 0x827b06;                   // -> wr_ujnc_else_226.
      R0 = DM(2, I5);
      R12 = 0xb;
      R0 = R0 - R12;
      R0 = LSHIFT R0 BY 2;
      R12 = -0x6efffec0;
      R0 = R12 + R0;
      DM(-8, I5) = R0;
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = DM(-18, I5);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0x827afc;                   // -> wr_ujnc_else_227.
      R0 = DM(0, I4);
      R1 = DM(-26, I5);
      F0 = F0 + F1;
      DM(0, I4) = R0;
      JUMP 0x827b03;                         // -> wr_ujnc_fi_228.
.GLOBAL wr_ujnc_else_227.;
wr_ujnc_else_227.:
      R0 = DM(0, I4);
      R1 = DM(-26, I5);
      F0 = F0 * F1;
      DM(0, I4) = R0;
.GLOBAL wr_ujnc_fi_228.;
wr_ujnc_fi_228.:
      JUMP 0x827b70;                         // -> wr_ujnc_fi_229.
.GLOBAL wr_ujnc_else_226.;
wr_ujnc_else_226.:
      R0 = DM(2, I5);
      R1 = 0x8;
      COMP(R0, R1);
      IF GE JUMP 0x827b22;                   // -> wr_ujnc_else_230.
      R0 = DM(2, I5);
      R12 = 0x30;
      R0 = R0 * R12 (SSI);
      R12 = -0x6fffa780;
      R0 = R12 + R0;
      DM(-8, I5) = R0;
      R0 = DM(7, I2);
      DM(-34, I5) = R0;
      JUMP 0x827b36;                         // -> wr_ujnc_fi_231.
.GLOBAL wr_ujnc_else_230.;
wr_ujnc_else_230.:
      R0 = DM(2, I5);
      R12 = 0x8;
      R0 = R0 - R12;
      R12 = 0x20;
      R0 = R0 * R12 (SSI);
      R12 = -0x6fffa600;
      R0 = R12 + R0;
      DM(-8, I5) = R0;
      R0 = 0x8;
      DM(-34, I5) = R0;
.GLOBAL wr_ujnc_fi_231.;
wr_ujnc_fi_231.:
      R8 = DM(-26, I5);
      R9 = DM(-18, I5);
      R10 = DM(-15, I5);
      R11 = 0x1;
      R12 = DM(-8, I5);
      I4 = R12;
      R14 = DM(-34, I5);
.GLOBAL wr_ujnc_loop_232.;
wr_ujnc_loop_232.:
      R0 = R10 AND R11;
      R10 = PASS R10;
      IF NE JUMP 0x827b4c;                   // -> wr_ujnc_else_233.
      R0 = 0x1;
.GLOBAL wr_ujnc_else_233.;
wr_ujnc_else_233.:
      R0 = PASS R0;
      IF EQ JUMP 0x827b6a;                   // -> wr_ujnc_else_234.
      R1 = DM(0, I4);
      R12 = 0x5;
      COMP(R9, R12);
      IF NE JUMP 0x827b5d;                   // -> wr_ujnc_else_235.
      F1 = PASS F8;
      JUMP 0x827b68;                         // -> wr_ujnc_fi_236.
.GLOBAL wr_ujnc_else_235.;
wr_ujnc_else_235.:
      R12 = 0x4;
      COMP(R9, R12);
      IF NE JUMP 0x827b67;                   // -> wr_ujnc_else_237.
      F1 = F1 + F8;
      JUMP 0x827b68;                         // -> wr_ujnc_fi_238.
.GLOBAL wr_ujnc_else_237.;
wr_ujnc_else_237.:
      F1 = F1 * F8;
.GLOBAL wr_ujnc_fi_238.;
wr_ujnc_fi_238.:
.GLOBAL wr_ujnc_fi_236.;
wr_ujnc_fi_236.:
      DM(0, I4) = R1;
.GLOBAL wr_ujnc_else_234.;
wr_ujnc_else_234.:
      R1 = DM(I4, M6);
      R11 = R11 + R11;
      R14 = R14 - 1;
      IF NE JUMP 0x827b44;                   // -> wr_ujnc_loop_232.
.GLOBAL wr_ujnc_fi_229.;
wr_ujnc_fi_229.:
      R13 = DM(-3, I5);
      R12 = 0x14;
      R13 = R12 + R13;
      DM(-3, I5) = R13;
      R0 = DM(-33, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-33, I5) = R0;
      IF NE JUMP 0x827a02;                   // -> wr_ujnc_vloop_212.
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
      IF EQ JUMP 0x827c18;                   // -> wr_ujnc_else_239.
      R0 = R0 - R0;                     // 0.0
      DM(4, I5) = R0;
      R0 = -0x6fffa5e0;
      DM(-8, I5) = R0;
      R0 = DM(8, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_240.;
wr_ujnc_vloop_240.:
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = DM(0, I4);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(4, I5);
      F0 = F1 + F0;
      DM(4, I5) = R0;
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x827ba4;                   // -> wr_ujnc_vloop_240.
      R0 = DM(-14, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      R12 = 0x20;
      R0 = R0 * R12 (SSI);
      R12 = DM(1, I5);
      R0 = R12 + R0;
      R12 = 0x4d0;
      R0 = R12 + R0;
      DM(-12, I5) = R0;
      R0 = -0x6fffa5e0;
      DM(-8, I5) = R0;
      R0 = 0x8;
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_241.;
wr_ujnc_vloop_241.:
      R12 = DM(-12, I5);
      I3 = R12;
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = DM(0, I3);
      R1 = DM(4, I5);
      F0 = F0 * F1;
      DM(0, I4) = R0;
      R13 = DM(-12, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-12, I5) = R13;
      R13 = DM(-8, I5);
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x827beb;                   // -> wr_ujnc_vloop_241.
.GLOBAL wr_ujnc_else_239.;
wr_ujnc_else_239.:
      R0 = R0 - R0;                     // 0
      DM(-0x6fffa58c) = R0;
      R0 = DM(-0x6fffa798);
      R0 = TRUNC F0;
      DM(-14, I5) = R0;
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x827c87;                   // -> wr_ujnc_else_242.
      R12 = DM(9, I5);
      R13 = 0x338;
      R12 = R12 + R13;
      DM(-8, I5) = R12;
      R0 = DM(7, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_243.;
wr_ujnc_vloop_243.:
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = 0x1;
      DM(0, I4) = R0;
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x827c37;                   // -> wr_ujnc_vloop_243.
      R0 = -0x6fffa630;
      DM(-8, I5) = R0;
      R0 = DM(7, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_244.;
wr_ujnc_vloop_244.:
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = 0x3f666666;                  // 0.8999999761581421
      DM(0, I4) = R0;
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x827c63;                   // -> wr_ujnc_vloop_244.
      JUMP 0x827d08;                         // -> wr_ujnc_fi_245.
.GLOBAL wr_ujnc_else_242.;
wr_ujnc_else_242.:
      R0 = DM(-14, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x827c97;                   // -> wr_ujnc_else_246.
      R0 = 0x1;
      DM(-0x6fffa58c) = R0;
      JUMP 0x827d08;                         // -> wr_ujnc_fi_247.
.GLOBAL wr_ujnc_else_246.;
wr_ujnc_else_246.:
      R0 = DM(-14, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x827ccf;                   // -> wr_ujnc_else_248.
      R0 = -0x6fffa630;
      DM(-8, I5) = R0;
      R0 = DM(7, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_249.;
wr_ujnc_vloop_249.:
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = 0x3e4ccccd;                  // 0.20000000298023224
      DM(0, I4) = R0;
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x827cab;                   // -> wr_ujnc_vloop_249.
      JUMP 0x827d08;                         // -> wr_ujnc_fi_250.
.GLOBAL wr_ujnc_else_248.;
wr_ujnc_else_248.:
      R0 = DM(-14, I5);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0x827d08;                   // -> wr_ujnc_else_251.
      R12 = DM(9, I5);
      R13 = 0x338;
      R12 = R12 + R13;
      DM(-8, I5) = R12;
      R0 = DM(7, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_252.;
wr_ujnc_vloop_252.:
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = DM(-20, I5);
      R12 = 0x1;
      R0 = R0 AND R12;
      DM(0, I4) = R0;
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x827ce5;                   // -> wr_ujnc_vloop_252.
.GLOBAL wr_ujnc_else_251.;
wr_ujnc_else_251.:
.GLOBAL wr_ujnc_fi_250.;
wr_ujnc_fi_250.:
.GLOBAL wr_ujnc_fi_247.;
wr_ujnc_fi_247.:
.GLOBAL wr_ujnc_fi_245.;
wr_ujnc_fi_245.:
      R0 = DM(-0x6fffa58c);
      DM(10, I2) = R0;
      R0 = DM(-0x6fffa794);
      R0 = TRUNC F0;
      DM(-14, I5) = R0;
      R0 = DM(-14, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x827eae;                   // -> wr_ujnc_else_253.
      R0 = R0 - R0;                     // 0.0
      DM(-1, I5) = R0;
      R0 = -0x6fffa5c0;
      DM(-8, I5) = R0;
      R0 = DM(8, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_254.;
wr_ujnc_vloop_254.:
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = DM(0, I4);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(-1, I5);
      F0 = F1 + F0;
      DM(-1, I5) = R0;
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x827d29;                   // -> wr_ujnc_vloop_254.
      R0 = -0x6fffa660;
      DM(-8, I5) = R0;
      R0 = DM(7, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_255.;
wr_ujnc_vloop_255.:
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = DM(0, I4);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(-1, I5);
      F0 = F1 + F0;
      DM(-1, I5) = R0;
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x827d5d;                   // -> wr_ujnc_vloop_255.
      R0 = DM(-1, I5);
      R1 = 0x3d4ccccd;                  // 0.05000000074505806
      F0 = F0 + F1;
      DM(-35, I5) = R0;
      R0 = -0x6fffa5c0;
      DM(-8, I5) = R0;
      R0 = 0x8;
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_256.;
wr_ujnc_vloop_256.:
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = R0 - R0;                     // 0.0
      DM(0, I4) = R0;
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x827d99;                   // -> wr_ujnc_vloop_256.
      R0 = -0x6fffa660;
      DM(-8, I5) = R0;
      R0 = DM(7, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_257.;
wr_ujnc_vloop_257.:
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = R0 - R0;                     // 0.0
      DM(0, I4) = R0;
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x827dc4;                   // -> wr_ujnc_vloop_257.
      R0 = DM(-14, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x827df3;                   // -> wr_ujnc_else_258.
      R0 = DM(-35, I5);
      DM(-0x6fffa5c0) = R0;
      JUMP 0x827eae;                         // -> wr_ujnc_fi_259.
.GLOBAL wr_ujnc_else_258.;
wr_ujnc_else_258.:
      R0 = DM(-14, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x827e03;                   // -> wr_ujnc_else_260.
      R0 = DM(-35, I5);
      DM(-0x6fffa660) = R0;
      JUMP 0x827eae;                         // -> wr_ujnc_fi_261.
.GLOBAL wr_ujnc_else_260.;
wr_ujnc_else_260.:
      R0 = DM(-14, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x827e2e;                   // -> wr_ujnc_else_262.
      R0 = DM(-35, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      DM(-0x6fffa5c0) = R0;
      R0 = DM(8, I2);
      R0 = LSHIFT R0 BY -1;
      R0 = LSHIFT R0 BY 2;
      R12 = -0x6fffa5c0;
      R0 = R12 + R0;
      I4 = R0;
      R0 = DM(-35, I5);
      F0 = F0 * F1;
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      DM(0, I4) = R0;
      JUMP 0x827eae;                         // -> wr_ujnc_fi_263.
.GLOBAL wr_ujnc_else_262.;
wr_ujnc_else_262.:
      R0 = DM(-14, I5);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0x827e4e;                   // -> wr_ujnc_else_264.
      R0 = 0x40800000;                  // 4.0
      R1 = DM(-35, I5);
      F0 = F0 * F1;
      R1 = DM(16, I5);
      F0 = F1 + F0;
      DM(16, I5) = R0;
      R0 = DM(-35, I5);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 * F1;
      DM(-0x6fffa5c0) = R0;
      JUMP 0x827eae;                         // -> wr_ujnc_fi_265.
.GLOBAL wr_ujnc_else_264.;
wr_ujnc_else_264.:
      R0 = DM(-14, I5);
      R1 = 0x5;
      COMP(R0, R1);
      IF NE JUMP 0x827e6f;                   // -> wr_ujnc_else_266.
      R0 = -0x6fffa660;
      DM(-8, I5) = R0;
      R0 = DM(7, I2);
      R12 = 0x1;
      R0 = R0 - R12;
      R0 = LSHIFT R0 BY 2;
      R12 = DM(-8, I5);
      R12 = R12 + R0;
      I4 = R12;
      R0 = DM(-35, I5);
      DM(0, I4) = R0;
      JUMP 0x827eae;                         // -> wr_ujnc_fi_267.
.GLOBAL wr_ujnc_else_266.;
wr_ujnc_else_266.:
      R0 = DM(8, I2);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(13, I5) = R0;
      I12 = 0x827e7b;                        // return address - 1: wr_ujnc_ret_268. - 1
      JUMP 0x828e45;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_268.;
wr_ujnc_ret_268.:
      R1 = DM(-35, I5);
      F0 = F1 * F0;
      DM(15, I5) = R0;
      R0 = -0x6fffa5c0;
      DM(-8, I5) = R0;
      R0 = DM(8, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_269.;
wr_ujnc_vloop_269.:
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = DM(15, I5);
      DM(0, I4) = R0;
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x827e8e;                   // -> wr_ujnc_vloop_269.
.GLOBAL wr_ujnc_fi_267.;
wr_ujnc_fi_267.:
.GLOBAL wr_ujnc_fi_265.;
wr_ujnc_fi_265.:
.GLOBAL wr_ujnc_fi_263.;
wr_ujnc_fi_263.:
.GLOBAL wr_ujnc_fi_261.;
wr_ujnc_fi_261.:
.GLOBAL wr_ujnc_fi_259.;
wr_ujnc_fi_259.:
.GLOBAL wr_ujnc_else_253.;
wr_ujnc_else_253.:
      R0 = DM(-0x6fffa78c);
      R0 = TRUNC F0;
      DM(-14, I5) = R0;
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x827ec6;                   // -> wr_ujnc_else_270.
      R0 = DM(17, I5);
      R1 = 0x40400000;                  // 3.0
      F0 = F0 * F1;
      DM(17, I5) = R0;
      JUMP 0x827efe;                         // -> wr_ujnc_fi_271.
.GLOBAL wr_ujnc_else_270.;
wr_ujnc_else_270.:
      R0 = DM(-14, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x827efe;                   // -> wr_ujnc_else_272.
      R0 = -0x6fffa690;
      DM(-8, I5) = R0;
      R0 = DM(7, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_273.;
wr_ujnc_vloop_273.:
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = DM(0, I4);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(0, I4) = R0;
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x827eda;                   // -> wr_ujnc_vloop_273.
.GLOBAL wr_ujnc_else_272.;
wr_ujnc_else_272.:
.GLOBAL wr_ujnc_fi_271.;
wr_ujnc_fi_271.:
      R0 = DM(-0x6fffa784);
      R0 = TRUNC F0;
      DM(-14, I5) = R0;
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x827f6e;                   // -> wr_ujnc_else_274.
      R0 = -0x6fffa6f0;
      DM(-8, I5) = R0;
      R0 = DM(7, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_275.;
wr_ujnc_vloop_275.:
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = DM(0, I4);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 * F1;
      DM(0, I4) = R0;
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x827f17;                   // -> wr_ujnc_vloop_275.
      R0 = -0x6fffa750;
      DM(-8, I5) = R0;
      R0 = DM(7, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_276.;
wr_ujnc_vloop_276.:
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = DM(0, I4);
      R1 = 0x3fc00000;                  // 1.5
      F0 = F0 * F1;
      DM(0, I4) = R0;
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x827f47;                   // -> wr_ujnc_vloop_276.
      JUMP 0x82804f;                         // -> wr_ujnc_fi_277.
.GLOBAL wr_ujnc_else_274.;
wr_ujnc_else_274.:
      R0 = DM(-14, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x827fd9;                   // -> wr_ujnc_else_278.
      R0 = -0x6fffa6f0;
      DM(-8, I5) = R0;
      R0 = DM(7, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_279.;
wr_ujnc_vloop_279.:
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = DM(0, I4);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(0, I4) = R0;
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x827f82;                   // -> wr_ujnc_vloop_279.
      R0 = -0x6fffa6c0;
      DM(-8, I5) = R0;
      R0 = DM(7, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_280.;
wr_ujnc_vloop_280.:
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = DM(0, I4);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      DM(0, I4) = R0;
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x827fb2;                   // -> wr_ujnc_vloop_280.
      JUMP 0x82804f;                         // -> wr_ujnc_fi_281.
.GLOBAL wr_ujnc_else_278.;
wr_ujnc_else_278.:
      R0 = DM(-14, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x82801a;                   // -> wr_ujnc_else_282.
      R0 = -0x6fffa5e0;
      DM(-8, I5) = R0;
      R0 = 0x8;
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_283.;
wr_ujnc_vloop_283.:
      R0 = DM(-20, I5);
      R12 = 0x1;
      R0 = R0 AND R12;
      IF EQ JUMP 0x827fff;                   // -> wr_ujnc_else_284.
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = R0 - R0;                     // 0.0
      R1 = DM(0, I4);
      F0 = F0 - F1;
      DM(0, I4) = R0;
.GLOBAL wr_ujnc_else_284.;
wr_ujnc_else_284.:
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x827fed;                   // -> wr_ujnc_vloop_283.
      JUMP 0x82804f;                         // -> wr_ujnc_fi_285.
.GLOBAL wr_ujnc_else_282.;
wr_ujnc_else_282.:
      R0 = DM(-14, I5);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0x82804f;                   // -> wr_ujnc_else_286.
      R0 = -0x6fffa630;
      DM(-8, I5) = R0;
      R0 = DM(7, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_287.;
wr_ujnc_vloop_287.:
      R12 = DM(-8, I5);
      I4 = R12;
      R0 = 0x3d4ccccd;                  // 0.05000000074505806
      DM(0, I4) = R0;
      R13 = DM(-8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-8, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x82802e;                   // -> wr_ujnc_vloop_287.
.GLOBAL wr_ujnc_else_286.;
wr_ujnc_else_286.:
.GLOBAL wr_ujnc_fi_285.;
wr_ujnc_fi_285.:
.GLOBAL wr_ujnc_fi_281.;
wr_ujnc_fi_281.:
.GLOBAL wr_ujnc_fi_277.;
wr_ujnc_fi_277.:
      I12 = DM(-61, I5);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_rt_j_hit.;
wr_ujnc_rt_j_hit.:
      DM(-60, I5) = I12;                // the return address, in its own word
      R0 = R0 - R0;                     // 0
      DM(323, I5) = R0;
      R0 = DM(-0x6fffa800);
      R0 = TRUNC F0;
      DM(324, I5) = R0;
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x82806c;                   // -> wr_ujnc_else_288.
      R0 = 0x1;
      DM(323, I5) = R0;
.GLOBAL wr_ujnc_else_288.;
wr_ujnc_else_288.:
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
      R0 = -0x6fffa780;
      DM(-12, I5) = R0;
      R12 = DM(9, I5);
      R13 = 0x1e8;
      R12 = R12 + R13;
      DM(-11, I5) = R12;
      R0 = DM(7, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_289.;
wr_ujnc_vloop_289.:
      R12 = DM(-12, I5);
      I3 = R12;
      R12 = DM(-11, I5);
      I4 = R12;
      R0 = DM(0, I3);
      DM(0, I4) = R0;
      R0 = DM(60, I3);
      DM(12, I4) = R0;
      R0 = DM(12, I3);
      R1 = 0x38d1b717;                  // 9.999999747378752e-05
      F0 = MAX(F0, F1);
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      I12 = 0x8280a2;                        // return address - 1: wr_ujnc_ret_290. - 1
      JUMP 0x828e45;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_290.;
wr_ujnc_ret_290.:
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x8280af;                        // return address - 1: wr_ujnc_ret_291. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_291.;
wr_ujnc_ret_291.:
      DM(24, I4) = R0;
      R0 = DM(24, I3);
      R1 = R1 - R1;                     // 0.0
      F0 = MAX(F0, F1);
      DM(13, I5) = R0;
      DM(36, I4) = R0;
      R0 = DM(13, I5);
      R1 = DM(84, I3);
      F0 = F0 * F1;
      DM(48, I4) = R0;
      R0 = DM(36, I3);
      R1 = R1 - R1;                     // 0.0
      F0 = MAX(F0, F1);
      R1 = 0x3f000000;                  // 0.5
      F0 = MIN(F0, F1);
      DM(60, I4) = R0;
      R0 = DM(323, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x8280e8;                   // -> wr_ujnc_else_292.
      R0 = DM(24, I4);
      R1 = DM(24, I4);
      F0 = F0 * F1;
      DM(24, I4) = R0;
      R0 = 0x40000000;                  // 2.0
      R1 = DM(60, I4);
      F0 = F0 - F1;
      R1 = DM(60, I4);
      F0 = F0 * F1;
      DM(60, I4) = R0;
.GLOBAL wr_ujnc_else_292.;
wr_ujnc_else_292.:
      R0 = DM(48, I3);
      DM(72, I4) = R0;
      R0 = DM(72, I3);
      DM(96, I4) = R0;
      R13 = DM(-12, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-12, I5) = R13;
      R13 = DM(-11, I5);
      R13 = R12 + R13;
      DM(-11, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x828082;                   // -> wr_ujnc_vloop_289.
      R0 = -0x6fffa600;
      DM(-12, I5) = R0;
      R12 = DM(9, I5);
      R13 = 0x68;
      R12 = R12 + R13;
      DM(-11, I5) = R12;
      R0 = DM(8, I2);
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-20, I5) = R0;
.GLOBAL wr_ujnc_vloop_293.;
wr_ujnc_vloop_293.:
      R12 = DM(-12, I5);
      I3 = R12;
      R12 = DM(-11, I5);
      I4 = R12;
      R0 = DM(0, I3);
      R1 = 0x38d1b717;                  // 9.999999747378752e-05
      F0 = MAX(F0, F1);
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      I12 = 0x82813c;                        // return address - 1: wr_ujnc_ret_294. - 1
      JUMP 0x828e45;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_294.;
wr_ujnc_ret_294.:
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x828149;                        // return address - 1: wr_ujnc_ret_295. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_295.;
wr_ujnc_ret_295.:
      DM(0, I4) = R0;
      R0 = DM(323, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82815a;                   // -> wr_ujnc_else_296.
      R0 = DM(0, I4);
      R1 = DM(0, I4);
      F0 = F0 * F1;
      DM(0, I4) = R0;
.GLOBAL wr_ujnc_else_296.;
wr_ujnc_else_296.:
      R0 = DM(8, I3);
      R1 = DM(-23, I5);
      F0 = F0 * F1;
      R1 = DM(11, I5);
      F0 = F0 * F1;
      DM(8, I4) = R0;
      R0 = DM(16, I3);
      DM(16, I4) = R0;
      R13 = DM(-12, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-12, I5) = R13;
      R13 = DM(-11, I5);
      R13 = R12 + R13;
      DM(-11, I5) = R13;
      R13 = DM(-20, I5);
      R12 = 0x1;
      R13 = R12 + R13;
      DM(-20, I5) = R13;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP 0x828124;                   // -> wr_ujnc_vloop_293.
      R0 = DM(18, I5);
      R1 = 0x40000000;                  // 2.0
      COMP(F0, F1);
      IF GE JUMP 0x828196;                   // -> wr_ujnc_else_297.
      R0 = 0x2;
      DM(13, I5) = R0;
      JUMP 0x8281ac;                         // -> wr_ujnc_fi_298.
.GLOBAL wr_ujnc_else_297.;
wr_ujnc_else_297.:
      R0 = DM(18, I5);
      R1 = 0x43f00000;                  // 480.0
      COMP(F0, F1);
      IF LE JUMP 0x8281a6;                   // -> wr_ujnc_else_299.
      R0 = 0x1e0;
      DM(13, I5) = R0;
      JUMP 0x8281ac;                         // -> wr_ujnc_fi_300.
.GLOBAL wr_ujnc_else_299.;
wr_ujnc_else_299.:
      R0 = DM(18, I5);
      R0 = TRUNC F0;
      DM(13, I5) = R0;
.GLOBAL wr_ujnc_fi_300.;
wr_ujnc_fi_300.:
.GLOBAL wr_ujnc_fi_298.;
wr_ujnc_fi_298.:
      R0 = DM(13, I5);
      DM(9, I2) = R0;
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(15, I5) = R0;
      I12 = 0x8281ba;                        // return address - 1: wr_ujnc_ret_301. - 1
      JUMP 0x828e45;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_301.;
wr_ujnc_ret_301.:
      R1 = 0x40000000;                  // 2.0
      F0 = F1 * F0;
      DM(15, I2) = R0;
      R0 = DM(323, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x8281d1;                   // -> wr_ujnc_else_302.
      R0 = DM(15, I2);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(15, I2) = R0;
.GLOBAL wr_ujnc_else_302.;
wr_ujnc_else_302.:
      R0 = DM(16, I5);
      DM(11, I2) = R0;
      R0 = DM(17, I5);
      R1 = 0x3e800000;                  // 0.25
      F0 = MAX(F0, F1);
      DM(12, I2) = R0;
      I12 = 0x8281e3;                        // return address - 1: wr_ujnc_ret_303. - 1
      JUMP 0x828e45;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_303.;
wr_ujnc_ret_303.:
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
      I12 = 0x82821d;                        // return address - 1: wr_ujnc_ret_304. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_304.;
wr_ujnc_ret_304.:
      DM(-27, I5) = R0;
      R0 = DM(13, I5);
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF GE JUMP 0x828245;                   // -> wr_ujnc_else_305.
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
      JUMP 0x828262;                         // -> wr_ujnc_fi_306.
.GLOBAL wr_ujnc_else_305.;
wr_ujnc_else_305.:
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
.GLOBAL wr_ujnc_fi_306.;
wr_ujnc_fi_306.:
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
      IF GE JUMP 0x8282b8;                   // -> wr_ujnc_else_307.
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
      JUMP 0x8282d8;                         // -> wr_ujnc_fi_308.
.GLOBAL wr_ujnc_else_307.;
wr_ujnc_else_307.:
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
.GLOBAL wr_ujnc_fi_308.;
wr_ujnc_fi_308.:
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
      IF GE JUMP 0x828330;                   // -> wr_ujnc_else_309.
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
      JUMP 0x828350;                         // -> wr_ujnc_fi_310.
.GLOBAL wr_ujnc_else_309.;
wr_ujnc_else_309.:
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
.GLOBAL wr_ujnc_fi_310.;
wr_ujnc_fi_310.:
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
      IF GE JUMP 0x8283a8;                   // -> wr_ujnc_else_311.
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
      JUMP 0x8283c8;                         // -> wr_ujnc_fi_312.
.GLOBAL wr_ujnc_else_311.;
wr_ujnc_else_311.:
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
.GLOBAL wr_ujnc_fi_312.;
wr_ujnc_fi_312.:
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
      IF GE JUMP 0x82841b;                   // -> wr_ujnc_else_313.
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
      JUMP 0x82843b;                         // -> wr_ujnc_fi_314.
.GLOBAL wr_ujnc_else_313.;
wr_ujnc_else_313.:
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
.GLOBAL wr_ujnc_fi_314.;
wr_ujnc_fi_314.:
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
      IF GE JUMP 0x82848e;                   // -> wr_ujnc_else_315.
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
      JUMP 0x8284ae;                         // -> wr_ujnc_fi_316.
.GLOBAL wr_ujnc_else_315.;
wr_ujnc_else_315.:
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
.GLOBAL wr_ujnc_fi_316.;
wr_ujnc_fi_316.:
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
      I12 = 0x8284f2;                        // return address - 1: wr_ujnc_ret_317. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_317.;
wr_ujnc_ret_317.:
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
      IF EQ JUMP 0x82852c;                   // -> wr_ujnc_else_318.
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
.GLOBAL wr_ujnc_else_318.;
wr_ujnc_else_318.:
      I12 = 0x828531;                        // return address - 1: wr_ujnc_rret_319. - 1
      JUMP 0x82897c;                         // -> wr_ujnc_rt_j_mk.
.GLOBAL wr_ujnc_rret_319.;
wr_ujnc_rret_319.:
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
      I12 = 0x8285b3;                        // return address - 1: wr_ujnc_rret_320. - 1
      JUMP 0x8289a3;                         // -> wr_ujnc_rt_j_hat.
.GLOBAL wr_ujnc_rret_320.;
wr_ujnc_rret_320.:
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
      I12 = 0x8285e9;                        // return address - 1: wr_ujnc_ret_321. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_321.;
wr_ujnc_ret_321.:
      R1 = 0x3cb43958;                  // 0.02199999988079071
      F0 = F1 * F0;
      DM(-27, I5) = R0;
      I12 = 0x8285f6;                        // return address - 1: wr_ujnc_rret_322. - 1
      JUMP 0x82897c;                         // -> wr_ujnc_rt_j_mk.
.GLOBAL wr_ujnc_rret_322.;
wr_ujnc_rret_322.:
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
      I12 = 0x828767;                        // return address - 1: wr_ujnc_rret_323. - 1
      JUMP 0x82897c;                         // -> wr_ujnc_rt_j_mk.
.GLOBAL wr_ujnc_rret_323.;
wr_ujnc_rret_323.:
      R0 = R0 - R0;                     // 0.0
      DM(252, I5) = R0;
      R0 = DM(-0x6fffa7fc);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3ccccccd;                  // 0.02500000037252903
      F0 = F0 * F1;
      I12 = 0x82877c;                        // return address - 1: wr_ujnc_ret_324. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_324.;
wr_ujnc_ret_324.:
      R1 = 0x448fc000;                  // 1150.0
      F0 = F1 * F0;
      DM(13, I5) = R0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-21, I5) = R0;
      I12 = 0x82878f;                        // return address - 1: wr_ujnc_ret_325. - 1
      JUMP 0x828eb4;                         // -> wr_ujnc_sub_o_sint.
.GLOBAL wr_ujnc_ret_325.;
wr_ujnc_ret_325.:
      R1 = 0x3eb6db6e;                  // 0.3571428656578064
      F0 = F0 * F1;
      DM(-25, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-25, I5);
      F0 = F0 + F1;
      I12 = 0x8287a1;                        // return address - 1: wr_ujnc_ret_326. - 1
      JUMP 0x828e45;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_326.;
wr_ujnc_ret_326.:
      DM(-27, I5) = R0;
      R0 = DM(-25, I5);
      R1 = DM(-27, I5);
      F0 = F0 * F1;
      DM(289, I5) = R0;
      R0 = DM(-21, I5);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 + F1;
      I12 = 0x8287b7;                        // return address - 1: wr_ujnc_ret_327. - 1
      JUMP 0x828eb4;                         // -> wr_ujnc_sub_o_sint.
.GLOBAL wr_ujnc_ret_327.;
wr_ujnc_ret_327.:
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
      I12 = 0x828813;                        // return address - 1: wr_ujnc_ret_328. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_328.;
wr_ujnc_ret_328.:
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
      I12 = 0x8288b2;                        // return address - 1: wr_ujnc_rret_329. - 1
      JUMP 0x82897c;                         // -> wr_ujnc_rt_j_mk.
.GLOBAL wr_ujnc_rret_329.;
wr_ujnc_rret_329.:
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
      I12 = 0x82892d;                        // return address - 1: wr_ujnc_ret_330. - 1
      JUMP 0x828eb4;                         // -> wr_ujnc_sub_o_sint.
.GLOBAL wr_ujnc_ret_330.;
wr_ujnc_ret_330.:
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      DM(-25, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-25, I5);
      F0 = F0 + F1;
      I12 = 0x82893f;                        // return address - 1: wr_ujnc_ret_331. - 1
      JUMP 0x828e45;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_331.;
wr_ujnc_ret_331.:
      DM(-27, I5) = R0;
      R0 = DM(-25, I5);
      R1 = DM(-27, I5);
      F0 = F0 * F1;
      DM(289, I5) = R0;
      R0 = DM(-21, I5);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 + F1;
      I12 = 0x828955;                        // return address - 1: wr_ujnc_ret_332. - 1
      JUMP 0x828eb4;                         // -> wr_ujnc_sub_o_sint.
.GLOBAL wr_ujnc_ret_332.;
wr_ujnc_ret_332.:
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
      I12 = 0x82898e;                        // return address - 1: wr_ujnc_ret_333. - 1
      JUMP 0x828e45;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_333.;
wr_ujnc_ret_333.:
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x82899b;                        // return address - 1: wr_ujnc_ret_334. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_334.;
wr_ujnc_ret_334.:
      DM(253, I5) = R0;
      I12 = DM(-55, I5);
      JUMP (M14, I12);
.GLOBAL wr_ujnc_rt_j_hat.;
wr_ujnc_rt_j_hat.:
      DM(-54, I5) = I12;                // the return address, in its own word
      R0 = DM(-0x6fffa7ac);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x8289bb;                   // -> wr_ujnc_else_335.
      R0 = DM(-0x6fffa7ac);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3fc00000;                  // 1.5
      F0 = F0 * F1;
      DM(308, I5) = R0;
.GLOBAL wr_ujnc_else_335.;
wr_ujnc_else_335.:
      R0 = DM(-0x6fffa7c0);
      R1 = 0x42800000;                  // 64.0
      COMP(F0, F1);
      IF GE JUMP 0x828a84;                   // -> wr_ujnc_else_336.
      R0 = DM(-0x6fffa7c0);
      R1 = 0x3da00000;                  // 0.078125
      F0 = F0 * F1;
      R0 = TRUNC F0;
      R0 = R0 + 1;
      DM(-33, I5) = R0;
      R1 = R1 - R1;                     // 0
      COMP(R0, R1);
      IF LE JUMP 0x8289dd;                   // -> wr_ujnc_else_337.
      R0 = R0 - R0;                     // 0.0
      DM(258, I5) = R0;
      JUMP 0x8289e7;                         // -> wr_ujnc_fi_338.
.GLOBAL wr_ujnc_else_337.;
wr_ujnc_else_337.:
      R0 = R0 - R0;                     // 0.0
      DM(264, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      DM(258, I5) = R0;
.GLOBAL wr_ujnc_fi_338.;
wr_ujnc_fi_338.:
      R0 = DM(-33, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF LE JUMP 0x8289f6;                   // -> wr_ujnc_else_339.
      R0 = R0 - R0;                     // 0.0
      DM(259, I5) = R0;
      JUMP 0x828a00;                         // -> wr_ujnc_fi_340.
.GLOBAL wr_ujnc_else_339.;
wr_ujnc_else_339.:
      R0 = R0 - R0;                     // 0.0
      DM(265, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      DM(259, I5) = R0;
.GLOBAL wr_ujnc_fi_340.;
wr_ujnc_fi_340.:
      R0 = DM(-33, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF LE JUMP 0x828a0f;                   // -> wr_ujnc_else_341.
      R0 = R0 - R0;                     // 0.0
      DM(260, I5) = R0;
      JUMP 0x828a19;                         // -> wr_ujnc_fi_342.
.GLOBAL wr_ujnc_else_341.;
wr_ujnc_else_341.:
      R0 = R0 - R0;                     // 0.0
      DM(266, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      DM(260, I5) = R0;
.GLOBAL wr_ujnc_fi_342.;
wr_ujnc_fi_342.:
      R0 = DM(-33, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF LE JUMP 0x828a28;                   // -> wr_ujnc_else_343.
      R0 = R0 - R0;                     // 0.0
      DM(261, I5) = R0;
      JUMP 0x828a32;                         // -> wr_ujnc_fi_344.
.GLOBAL wr_ujnc_else_343.;
wr_ujnc_else_343.:
      R0 = R0 - R0;                     // 0.0
      DM(267, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      DM(261, I5) = R0;
.GLOBAL wr_ujnc_fi_344.;
wr_ujnc_fi_344.:
      R0 = DM(-33, I5);
      R1 = 0x4;
      COMP(R0, R1);
      IF LE JUMP 0x828a41;                   // -> wr_ujnc_else_345.
      R0 = R0 - R0;                     // 0.0
      DM(262, I5) = R0;
      JUMP 0x828a4b;                         // -> wr_ujnc_fi_346.
.GLOBAL wr_ujnc_else_345.;
wr_ujnc_else_345.:
      R0 = R0 - R0;                     // 0.0
      DM(268, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      DM(262, I5) = R0;
.GLOBAL wr_ujnc_fi_346.;
wr_ujnc_fi_346.:
      R0 = DM(-33, I5);
      R1 = 0x5;
      COMP(R0, R1);
      IF LE JUMP 0x828a5a;                   // -> wr_ujnc_else_347.
      R0 = R0 - R0;                     // 0.0
      DM(263, I5) = R0;
      JUMP 0x828a64;                         // -> wr_ujnc_fi_348.
.GLOBAL wr_ujnc_else_347.;
wr_ujnc_else_347.:
      R0 = R0 - R0;                     // 0.0
      DM(269, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      DM(263, I5) = R0;
.GLOBAL wr_ujnc_fi_348.;
wr_ujnc_fi_348.:
      R0 = DM(-33, I5);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(13, I5) = R0;
      R0 = 0x40c00000;                  // 6.0
      R1 = DM(13, I5);
      F0 = F0 - F1;
      DM(313, I5) = R0;
      R0 = DM(13, I5);
      I12 = 0x828a7b;                        // return address - 1: wr_ujnc_ret_349. - 1
      JUMP 0x828e45;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_349.;
wr_ujnc_ret_349.:
      R1 = 0x40c00000;                  // 6.0
      F0 = F1 * F0;
      DM(314, I5) = R0;
.GLOBAL wr_ujnc_else_336.;
wr_ujnc_else_336.:
      R0 = DM(-0x6fffa7cc);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x828a96;                   // -> wr_ujnc_else_350.
      R0 = DM(-0x6fffa7cc);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(309, I5) = R0;
.GLOBAL wr_ujnc_else_350.;
wr_ujnc_else_350.:
      R0 = DM(-0x6fffa7e0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x828abc;                   // -> wr_ujnc_else_351.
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
.GLOBAL wr_ujnc_else_351.;
wr_ujnc_else_351.:
      R0 = DM(-0x6fffa7dc);
      R1 = 0x42800000;                  // 64.0
      COMP(F0, F1);
      IF EQ JUMP 0x828acf;                   // -> wr_ujnc_else_352.
      I12 = 0x828acb;                        // return address - 1: wr_ujnc_rret_353. - 1
      JUMP 0x828cc3;                         // -> wr_ujnc_rt_j_hband.
.GLOBAL wr_ujnc_rret_353.;
wr_ujnc_rret_353.:
      JUMP 0x828adf;                         // -> wr_ujnc_fi_354.
.GLOBAL wr_ujnc_else_352.;
wr_ujnc_else_352.:
      R0 = DM(-0x6fffa7d8);
      R1 = 0x42800000;                  // 64.0
      COMP(F0, F1);
      IF EQ JUMP 0x828adf;                   // -> wr_ujnc_else_355.
      I12 = 0x828ade;                        // return address - 1: wr_ujnc_rret_356. - 1
      JUMP 0x828cc3;                         // -> wr_ujnc_rt_j_hband.
.GLOBAL wr_ujnc_rret_356.;
wr_ujnc_rret_356.:
.GLOBAL wr_ujnc_else_355.;
wr_ujnc_else_355.:
.GLOBAL wr_ujnc_fi_354.;
wr_ujnc_fi_354.:
      R0 = DM(-0x6fffa7d4);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x828b26;                   // -> wr_ujnc_else_357.
      R0 = DM(-0x6fffa7d4);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = -0x3f400000;                 // -6.0
      F0 = F0 * F1;
      I12 = 0x828af7;                        // return address - 1: wr_ujnc_ret_358. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_358.;
wr_ujnc_ret_358.:
      DM(13, I5) = R0;
      R0 = 0x3f7b53d1;                  // 0.9817476868629456
      R1 = DM(13, I5);
      F0 = F0 * F1;
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x828b0c;                        // return address - 1: wr_ujnc_ret_359. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_359.;
wr_ujnc_ret_359.:
      DM(287, I5) = R0;
      R0 = 0x3f6a927f;                  // 0.9162978529930115
      R1 = DM(13, I5);
      F0 = F0 * F1;
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x828b22;                        // return address - 1: wr_ujnc_ret_360. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_360.;
wr_ujnc_ret_360.:
      DM(288, I5) = R0;
.GLOBAL wr_ujnc_else_357.;
wr_ujnc_else_357.:
      R0 = DM(-0x6fffa7d0);
      R1 = 0x42800000;                  // 64.0
      COMP(F0, F1);
      IF EQ JUMP 0x828b49;                   // -> wr_ujnc_else_361.
      R0 = DM(-0x6fffa7d0);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      I12 = 0x828b40;                        // return address - 1: wr_ujnc_ret_362. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_362.;
wr_ujnc_ret_362.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F1 * F0;
      DM(294, I5) = R0;
.GLOBAL wr_ujnc_else_361.;
wr_ujnc_else_361.:
      R0 = DM(-0x6fffa7c4);
      R1 = 0x42c80000;                  // 100.0
      COMP(F0, F1);
      IF EQ JUMP 0x828b6c;                   // -> wr_ujnc_else_363.
      R0 = DM(-0x6fffa7c4);
      R1 = 0x42c80000;                  // 100.0
      F0 = F0 - F1;
      R1 = 0x3e4ccccd;                  // 0.20000000298023224
      F0 = F0 * F1;
      I12 = 0x828b63;                        // return address - 1: wr_ujnc_ret_364. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_364.;
wr_ujnc_ret_364.:
      R1 = 0x3f0ccccd;                  // 0.550000011920929
      F0 = F1 * F0;
      DM(292, I5) = R0;
.GLOBAL wr_ujnc_else_363.;
wr_ujnc_else_363.:
      R0 = DM(-0x6fffa7a4);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x828b8d;                   // -> wr_ujnc_else_365.
      R0 = DM(-0x6fffa7a4);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x40a00000;                  // 5.0
      F0 = F0 * F1;
      I12 = 0x828b84;                        // return address - 1: wr_ujnc_ret_366. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_366.;
wr_ujnc_ret_366.:
      R1 = DM(295, I5);
      F0 = F1 * F0;
      DM(295, I5) = R0;
.GLOBAL wr_ujnc_else_365.;
wr_ujnc_else_365.:
      R0 = DM(-0x6fffa7bc);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x828b9e;                   // -> wr_ujnc_else_367.
      I12 = 0x828b9a;                        // return address - 1: wr_ujnc_rret_368. - 1
      JUMP 0x828d54;                         // -> wr_ujnc_rt_j_hbursts.
.GLOBAL wr_ujnc_rret_368.;
wr_ujnc_rret_368.:
      JUMP 0x828bae;                         // -> wr_ujnc_fi_369.
.GLOBAL wr_ujnc_else_367.;
wr_ujnc_else_367.:
      R0 = DM(-0x6fffa7b8);
      R1 = 0x42800000;                  // 64.0
      COMP(F0, F1);
      IF EQ JUMP 0x828bae;                   // -> wr_ujnc_else_370.
      I12 = 0x828bad;                        // return address - 1: wr_ujnc_rret_371. - 1
      JUMP 0x828d54;                         // -> wr_ujnc_rt_j_hbursts.
.GLOBAL wr_ujnc_rret_371.;
wr_ujnc_rret_371.:
.GLOBAL wr_ujnc_else_370.;
wr_ujnc_else_370.:
.GLOBAL wr_ujnc_fi_369.;
wr_ujnc_fi_369.:
      R0 = DM(-0x6fffa7b4);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x828be1;                   // -> wr_ujnc_else_372.
      R0 = DM(-0x6fffa7b4);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = -0x3f300000;                 // -6.5
      F0 = F0 * F1;
      I12 = 0x828bc6;                        // return address - 1: wr_ujnc_ret_373. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_373.;
wr_ujnc_ret_373.:
      R1 = 0x4016cbe4;                  // 2.356194496154785
      F0 = F1 * F0;
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x828bd8;                        // return address - 1: wr_ujnc_ret_374. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_374.;
wr_ujnc_ret_374.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(305, I5) = R0;
.GLOBAL wr_ujnc_else_372.;
wr_ujnc_else_372.:
      R0 = DM(-0x6fffa7b0);
      R1 = 0x42800000;                  // 64.0
      COMP(F0, F1);
      IF EQ JUMP 0x828c03;                   // -> wr_ujnc_else_375.
      R0 = DM(-0x6fffa7b0);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3c800000;                  // 0.015625
      F0 = F0 * F1;
      R1 = 0x3d23d70a;                  // 0.03999999910593033
      F0 = F0 * F1;
      I12 = 0x828bff;                        // return address - 1: wr_ujnc_ret_376. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_376.;
wr_ujnc_ret_376.:
      DM(307, I5) = R0;
.GLOBAL wr_ujnc_else_375.;
wr_ujnc_else_375.:
      R0 = DM(-0x6fffa7a8);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x828cbf;                   // -> wr_ujnc_else_377.
      R0 = DM(-0x6fffa7a8);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(13, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x828c1a;                        // return address - 1: wr_ujnc_ret_378. - 1
      JUMP 0x828f09;                         // -> wr_ujnc_sub_jbm.
.GLOBAL wr_ujnc_ret_378.;
wr_ujnc_ret_378.:
      R1 = DM(13, I5);
      F0 = F1 * F0;
      I12 = 0x828c24;                        // return address - 1: wr_ujnc_ret_379. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_379.;
wr_ujnc_ret_379.:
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
      I12 = 0x828c81;                        // return address - 1: wr_ujnc_ret_380. - 1
      JUMP 0x828f09;                         // -> wr_ujnc_sub_jbm.
.GLOBAL wr_ujnc_ret_380.;
wr_ujnc_ret_380.:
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
      I12 = 0x828cae;                        // return address - 1: wr_ujnc_ret_381. - 1
      JUMP 0x828f09;                         // -> wr_ujnc_sub_jbm.
.GLOBAL wr_ujnc_ret_381.;
wr_ujnc_ret_381.:
      R1 = DM(13, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      DM(252, I5) = R0;
.GLOBAL wr_ujnc_else_377.;
wr_ujnc_else_377.:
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
      I12 = 0x828cd5;                        // return address - 1: wr_ujnc_ret_382. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_382.;
wr_ujnc_ret_382.:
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
      I12 = 0x828cf2;                        // return address - 1: wr_ujnc_ret_383. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_383.;
wr_ujnc_ret_383.:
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
      I12 = 0x828d11;                        // return address - 1: wr_ujnc_ret_384. - 1
      JUMP 0x828eb4;                         // -> wr_ujnc_sub_o_sint.
.GLOBAL wr_ujnc_ret_384.;
wr_ujnc_ret_384.:
      R1 = DM(-25, I5);
      F0 = F0 * F1;
      DM(-25, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-25, I5);
      F0 = F0 + F1;
      I12 = 0x828d22;                        // return address - 1: wr_ujnc_ret_385. - 1
      JUMP 0x828e45;                         // -> wr_ujnc_sub_recip.
.GLOBAL wr_ujnc_ret_385.;
wr_ujnc_ret_385.:
      DM(-27, I5) = R0;
      R0 = DM(-25, I5);
      R1 = DM(-27, I5);
      F0 = F0 * F1;
      DM(289, I5) = R0;
      R0 = DM(-21, I5);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 + F1;
      I12 = 0x828d38;                        // return address - 1: wr_ujnc_ret_386. - 1
      JUMP 0x828eb4;                         // -> wr_ujnc_sub_o_sint.
.GLOBAL wr_ujnc_ret_386.;
wr_ujnc_ret_386.:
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
      IF EQ JUMP 0x828d8b;                   // -> wr_ujnc_else_387.
      R0 = DM(-0x6fffa7bc);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x41800000;                  // 16.0
      F0 = F0 * F1;
      DM(300, I5) = R0;
.GLOBAL wr_ujnc_else_387.;
wr_ujnc_else_387.:
      R0 = 0x3f7eab8e;                  // 0.9948052167892456
      DM(285, I5) = R0;
      R0 = DM(-0x6fffa7b8);
      R1 = 0x42800000;                  // 64.0
      COMP(F0, F1);
      IF EQ JUMP 0x828e29;                   // -> wr_ujnc_else_388.
      R0 = DM(-0x6fffa7b8);
      R1 = 0x42800000;                  // 64.0
      COMP(F0, F1);
      IF LE JUMP 0x828dd2;                   // -> wr_ujnc_else_389.
      R0 = 0x42800000;                  // 64.0
      R1 = DM(-0x6fffa7b8);
      F0 = F0 - F1;
      R1 = 0x3d579436;                  // 0.05263157933950424
      F0 = F0 * F1;
      I12 = 0x828db5;                        // return address - 1: wr_ujnc_ret_390. - 1
      JUMP 0x828e64;                         // -> wr_ujnc_sub_o_exp2.
.GLOBAL wr_ujnc_ret_390.;
wr_ujnc_ret_390.:
      R1 = 0x3d75c28f;                  // 0.05999999865889549
      F0 = F1 * F0;
      DM(13, I5) = R0;
      R0 = 0x3f4ccccd;                  // 0.800000011920929
      DM(301, I5) = R0;
      R0 = 0x3f333333;                  // 0.699999988079071
      DM(302, I5) = R0;
      R0 = 0x3f19999a;                  // 0.6000000238418579
      DM(303, I5) = R0;
      JUMP 0x828dfc;                         // -> wr_ujnc_fi_391.
.GLOBAL wr_ujnc_else_389.;
wr_ujnc_else_389.:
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
.GLOBAL wr_ujnc_fi_391.;
wr_ujnc_fi_391.:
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
.GLOBAL wr_ujnc_else_388.;
wr_ujnc_else_388.:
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
      IF EQ JUMP 0x828e3f;                   // -> wr_ujnc_else_392.
      R0 = LSHIFT R0 BY -16;
.GLOBAL wr_ujnc_else_392.;
wr_ujnc_else_392.:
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
      IF GE JUMP 0x828e71;                   // -> wr_ujnc_else_393.
      R15 = R15 - R15;                  // 0.0
      JUMP 0x828eb0;                         // -> wr_ujnc_fi_394.
.GLOBAL wr_ujnc_else_393.;
wr_ujnc_else_393.:
      R12 = 0x42fe0000;                 // 127.0
      F15 = MIN(F15, F12);
      R13 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP 0x828e86;                   // -> wr_ujnc_else_395.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_ujnc_else_395.;
wr_ujnc_else_395.:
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
.GLOBAL wr_ujnc_fi_394.;
wr_ujnc_fi_394.:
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
      IF GE JUMP 0x828ec8;                   // -> wr_ujnc_else_396.
      R12 = 0x3f800000;                 // 1.0
      F13 = F13 - F12;
.GLOBAL wr_ujnc_else_396.;
wr_ujnc_else_396.:
      F15 = F15 - F13;
      R12 = 0x3e800000;                 // 0.25
      COMP(F15, F12);
      IF LE JUMP 0x828ed8;                   // -> wr_ujnc_else_397.
      R12 = 0x3f000000;                 // 0.5
      F15 = F12 - F15;
      JUMP 0x828ee4;                         // -> wr_ujnc_fi_398.
.GLOBAL wr_ujnc_else_397.;
wr_ujnc_else_397.:
      R12 = -0x41800000;                // -0.25
      COMP(F15, F12);
      IF GE JUMP 0x828ee4;                   // -> wr_ujnc_else_399.
      R12 = -0x41000000;                // -0.5
      F15 = F12 - F15;
.GLOBAL wr_ujnc_else_399.;
wr_ujnc_else_399.:
.GLOBAL wr_ujnc_fi_398.;
wr_ujnc_fi_398.:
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
