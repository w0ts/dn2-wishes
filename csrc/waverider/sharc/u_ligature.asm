// u_ligature.asm -- RIFT's LIGATURE (machine type 39) as a genie unit. RIFT by De-Pattern (DN2-Rift),
// AGPL-3.0 (src/dnfw/rift/NOTICE.md). GENERATED from dnfw.rift.genie (unit); do not edit.

.SECTION/PM seg_pmco;

.GLOBAL wr_rift_u_ligature.;
wr_rift_u_ligature.:
      R0 = -0x6effff00;
      I5 = R0;                          // the hot scratch's base + WIN words (area 1)
      R0 = DM(0x26fc0c);
      R0 = PASS R0;
      IF EQ JUMP 0x81f823;                   // -> wr_ulig_else_1.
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
      I12 = 0x81f854;                        // return address - 1: wr_ulig_ret_2. - 1
      JUMP 0x821da7;                         // -> wr_ulig_sub_half.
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
      R10 = R12 + R13;
      DM(17, I5) = R10;
      R0 = 0x20;
      DM(-12, I5) = R0;
      R0 = -0x6e000000;
      DM(29, I5) = R0;
      R0 = -0x6efffd18;
      DM(20, I5) = R0;
.GLOBAL wr_ulig_vloop_3.;
wr_ulig_vloop_3.:
      R12 = DM(29, I5);
      I3 = R12;
      R10 = DM(0, I3);
      R12 = DM(17, I5);
      R10 = R12 + R10;
      R12 = 0x25c48c;
      R0 = R12 + R10;
      I12 = 0x81f89c;                        // return address - 1: wr_ulig_ret_4. - 1
      JUMP 0x821da7;                         // -> wr_ulig_sub_half.
.GLOBAL wr_ulig_ret_4.;
wr_ulig_ret_4.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = DM(29, I5);
      I3 = R12;
      R12 = DM(1, I3);
      R4 = MIN(R4, R12);
      R5 = DM(3, I3);
      R5 = PASS R5;
      IF EQ JUMP 0x81f8b9;                   // -> wr_ulig_else_5.
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      F4 = F4 * F5;
      R6 = 0x3f008312;                  // 0.5019999742507935
      F4 = F4 + F6;
      R4 = TRUNC F4;
.GLOBAL wr_ulig_else_5.;
wr_ulig_else_5.:
      R12 = DM(29, I5);
      I3 = R12;
      R12 = DM(2, I3);
      R12 = PASS R12;
      IF EQ JUMP 0x81f8cd;                   // -> wr_ulig_else_6.
      R4 = R4 * R12 (SSI);
      R4 = LSHIFT R4 BY -7;
      R13 = 0x1;
      R12 = R12 - R13;
      R4 = MIN(R4, R12);
.GLOBAL wr_ulig_else_6.;
wr_ulig_else_6.:
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      R12 = DM(20, I5);
      I3 = R12;
      DM(0, I3) = R4;
      R13 = DM(29, I5);
      R12 = 0x10;
      R13 = R12 + R13;
      DM(29, I5) = R13;
      R13 = DM(20, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(20, I5) = R13;
      R0 = DM(-12, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-12, I5) = R0;
      IF NE JUMP 0x81f888;                   // -> wr_ulig_vloop_3.
      R0 = DM(3, I2);
      R1 = 0x4c494721;
      COMP(R0, R1);
      IF EQ JUMP 0x81f92f;                   // -> wr_ulig_else_7.
      R12 = DM(111, I5);
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0x32c;
.GLOBAL wr_ulig_loop_8.;
wr_ulig_loop_8.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x81f901;                   // -> wr_ulig_loop_8.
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
      IF NE JUMP 0x81f924;                   // -> wr_ulig_else_9.
      R1 = 0x1;
.GLOBAL wr_ulig_else_9.;
wr_ulig_else_9.:
      DM(5, I2) = R1;
      R0 = -0x1;
      DM(13, I2) = R0;
      R0 = 0x4c494721;
      DM(3, I2) = R0;
.GLOBAL wr_ulig_else_7.;
wr_ulig_else_7.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fcd0;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R0 = PASS R0;
      IF EQ JUMP 0x81f947;                   // -> wr_ulig_else_10.
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      DM(0, I2) = R0;
.GLOBAL wr_ulig_else_10.;
wr_ulig_else_10.:
      R0 = DM(101, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81f955;                   // -> wr_ulig_else_11.
      R0 = R0 - R0;                     // 0
      DM(815, I2) = R0;
      JUMP 0x81f9e7;                         // -> wr_ulig_fi_12.
.GLOBAL wr_ulig_else_11.;
wr_ulig_else_11.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81f9e7;                   // -> wr_ulig_else_13.
      R0 = DM(815, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81f9d4;                   // -> wr_ulig_else_14.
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
.GLOBAL wr_ulig_loop_15.;
wr_ulig_loop_15.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP 0x81f977;                   // -> wr_ulig_loop_15.
      R0 = DM(815, I2);
      R6 = LSHIFT R0 BY -30;
      R12 = 0x3fffffff;
      R0 = R0 AND R12;
      R12 = 0x37800000;                 // 1.52587890625e-05
      COMP(F7, F12);
      IF GE JUMP 0x81f9c3;                   // -> wr_ulig_else_16.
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
      IF GT JUMP 0x81f9bc;                   // -> wr_ulig_else_17.
      R11 = 0x1;
      R0 = R11 + R0;
      R6 = PASS R6;
      IF EQ JUMP 0x81f9b9;                   // -> wr_ulig_else_18.
      R0 = 0x1;
.GLOBAL wr_ulig_else_18.;
wr_ulig_else_18.:
      JUMP 0x81f9c0;                         // -> wr_ulig_fi_19.
.GLOBAL wr_ulig_else_17.;
wr_ulig_else_17.:
      R11 = 0x20;
      R0 = R11 + R0;
.GLOBAL wr_ulig_fi_19.;
wr_ulig_fi_19.:
      JUMP 0x81f9c5;                         // -> wr_ulig_fi_20.
.GLOBAL wr_ulig_else_16.;
wr_ulig_else_16.:
      R0 = 0x1;
.GLOBAL wr_ulig_fi_20.;
wr_ulig_fi_20.:
      DM(815, I2) = R0;
      R12 = 0x800;
      COMP(R0, R12);
      IF LE JUMP 0x81f9d1;                   // -> wr_ulig_else_21.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_ulig_else_21.;
wr_ulig_else_21.:
      JUMP 0x81f9e7;                         // -> wr_ulig_fi_22.
.GLOBAL wr_ulig_else_14.;
wr_ulig_else_14.:
      R10 = DM(0x26fc04);
      R0 = 0x1;
      R0 = LSHIFT R0 BY R10;
      R11 = DM(0x25c4b0);
      R0 = R0 AND R11;
      IF EQ JUMP 0x81f9e7;                   // -> wr_ulig_else_23.
      R0 = 0x1;
      DM(815, I2) = R0;
.GLOBAL wr_ulig_else_23.;
wr_ulig_else_23.:
.GLOBAL wr_ulig_fi_22.;
wr_ulig_fi_22.:
.GLOBAL wr_ulig_else_13.;
wr_ulig_else_13.:
.GLOBAL wr_ulig_fi_12.;
wr_ulig_fi_12.:
      R0 = DM(125, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x41100000;                  // 9.0
      F0 = F0 * F1;
      I12 = 0x81f9f7;                        // return address - 1: wr_ulig_ret_24. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_24.;
wr_ulig_ret_24.:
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
      IF LT JUMP 0x81fa37;                   // -> wr_ulig_else_25.
      R0 = DM(11, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(11, I2) = R0;
      COMP(F0, F1);
      IF LT JUMP 0x81fa34;                   // -> wr_ulig_else_26.
      R0 = DM(11, I2);
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x81fa31;                   // -> wr_ulig_else_27.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_ulig_else_27.;
wr_ulig_else_27.:
      F0 = F0 - F14;
      DM(11, I2) = R0;
.GLOBAL wr_ulig_else_26.;
wr_ulig_else_26.:
      JUMP 0x81fa5f;                         // -> wr_ulig_fi_28.
.GLOBAL wr_ulig_else_25.;
wr_ulig_else_25.:
      R0 = DM(11, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81fa5f;                   // -> wr_ulig_else_29.
      R0 = DM(11, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(11, I2) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81fa5f;                   // -> wr_ulig_else_30.
      R0 = DM(11, I2);
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x81fa5c;                   // -> wr_ulig_else_31.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_ulig_else_31.;
wr_ulig_else_31.:
      F0 = F0 - F14;
      DM(11, I2) = R0;
.GLOBAL wr_ulig_else_30.;
wr_ulig_else_30.:
.GLOBAL wr_ulig_else_29.;
wr_ulig_else_29.:
.GLOBAL wr_ulig_fi_28.;
wr_ulig_fi_28.:
      R0 = DM(126, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x41100000;                  // 9.0
      F0 = F0 * F1;
      I12 = 0x81fa6f;                        // return address - 1: wr_ulig_ret_32. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_32.;
wr_ulig_ret_32.:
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
      IF LT JUMP 0x81faaf;                   // -> wr_ulig_else_33.
      R0 = DM(12, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(12, I2) = R0;
      COMP(F0, F1);
      IF LT JUMP 0x81faac;                   // -> wr_ulig_else_34.
      R0 = DM(12, I2);
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x81faa9;                   // -> wr_ulig_else_35.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_ulig_else_35.;
wr_ulig_else_35.:
      F0 = F0 - F14;
      DM(12, I2) = R0;
.GLOBAL wr_ulig_else_34.;
wr_ulig_else_34.:
      JUMP 0x81fad7;                         // -> wr_ulig_fi_36.
.GLOBAL wr_ulig_else_33.;
wr_ulig_else_33.:
      R0 = DM(12, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81fad7;                   // -> wr_ulig_else_37.
      R0 = DM(12, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(12, I2) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81fad7;                   // -> wr_ulig_else_38.
      R0 = DM(12, I2);
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x81fad4;                   // -> wr_ulig_else_39.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_ulig_else_39.;
wr_ulig_else_39.:
      F0 = F0 - F14;
      DM(12, I2) = R0;
.GLOBAL wr_ulig_else_38.;
wr_ulig_else_38.:
.GLOBAL wr_ulig_else_37.;
wr_ulig_else_37.:
.GLOBAL wr_ulig_fi_36.;
wr_ulig_fi_36.:
      R0 = DM(101, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81fb40;                   // -> wr_ulig_else_40.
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
      I12 = 0x81fafd;                        // return address - 1: wr_ulig_ret_41. - 1
      JUMP 0x821da7;                         // -> wr_ulig_sub_half.
.GLOBAL wr_ulig_ret_41.;
wr_ulig_ret_41.:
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
      IF NE JUMP 0x81fb26;                   // -> wr_ulig_else_42.
      R12 = DM(111, I5);
      R13 = 0x3c;
      R12 = R12 + R13;
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0x2a0;
.GLOBAL wr_ulig_loop_43.;
wr_ulig_loop_43.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x81fb21;                   // -> wr_ulig_loop_43.
.GLOBAL wr_ulig_else_42.;
wr_ulig_else_42.:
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
.GLOBAL wr_ulig_else_40.;
wr_ulig_else_40.:
      R0 = DM(50, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81fb49;                   // -> wr_ulig_else_44.
      R0 = R0 - R0;                     // 0.0
      DM(6, I2) = R0;
.GLOBAL wr_ulig_else_44.;
wr_ulig_else_44.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF NE JUMP 0x81fb6e;                   // -> wr_ulig_else_45.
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
.GLOBAL wr_ulig_loop_46.;
wr_ulig_loop_46.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x81fb66;                   // -> wr_ulig_loop_46.
      JUMP 0x81fb74;                         // -> wr_ulig_fi_47.
.GLOBAL wr_ulig_else_45.;
wr_ulig_else_45.:
      I12 = 0x81fb73;                        // return address - 1: wr_ulig_rret_48. - 1
      JUMP 0x81fbca;                         // -> wr_ulig_rt_l_render.
.GLOBAL wr_ulig_rret_48.;
wr_ulig_rret_48.:
.GLOBAL wr_ulig_fi_47.;
wr_ulig_fi_47.:
      R9 = DM(0x26fc04);
      R12 = 0xcc0;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's LIGATURE voice (area 0)
      DM(111, I5) = R12;
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81fbc3;                   // -> wr_ulig_else_49.
      R0 = DM(815, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81fbc3;                   // -> wr_ulig_else_50.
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
.GLOBAL wr_ulig_loop_51.;
wr_ulig_loop_51.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP 0x81fba7;                   // -> wr_ulig_loop_51.
      R12 = 0x3b800000;                 // 0.00390625
      COMP(F7, F12);
      IF LT JUMP 0x81fbc3;                   // -> wr_ulig_else_52.
      R0 = DM(815, I2);
      R12 = 0x40000000;
      R0 = R0 OR R12;
      DM(815, I2) = R0;
.GLOBAL wr_ulig_else_52.;
wr_ulig_else_52.:
.GLOBAL wr_ulig_else_50.;
wr_ulig_else_50.:
.GLOBAL wr_ulig_else_49.;
wr_ulig_else_49.:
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
      R12 = -0x6e000000;
      I1 = R12;
      R9 = DM(0, I1);
      R12 = 0x5747494c;
      COMP(R9, R12);
      IF NE JUMP 0x81fc0d;                   // -> wr_ulig_else_53.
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
      JUMP 0x81fc2f;                         // -> wr_ulig_fi_54.
.GLOBAL wr_ulig_else_53.;
wr_ulig_else_53.:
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
.GLOBAL wr_ulig_fi_54.;
wr_ulig_fi_54.:
      R0 = DM(54, I5);
      R1 = DM(13, I2);
      COMP(R0, R1);
      IF EQ JUMP 0x81fc51;                   // -> wr_ulig_else_55.
      R0 = DM(13, I2);
      R0 = PASS R0;
      IF LT JUMP 0x81fc4d;                   // -> wr_ulig_else_56.
      R12 = DM(111, I5);
      R13 = 0x3c;
      R12 = R12 + R13;
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0x2a0;
.GLOBAL wr_ulig_loop_57.;
wr_ulig_loop_57.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x81fc48;                   // -> wr_ulig_loop_57.
.GLOBAL wr_ulig_else_56.;
wr_ulig_else_56.:
      R0 = DM(54, I5);
      DM(13, I2) = R0;
.GLOBAL wr_ulig_else_55.;
wr_ulig_else_55.:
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
      DM(46, I5) = R0;
      R1 = 0x428a0000;                  // 69.0
      F0 = F0 - F1;
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      I12 = 0x81fc88;                        // return address - 1: wr_ulig_ret_58. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_58.;
wr_ulig_ret_58.:
      R1 = 0x43dc0000;                  // 440.0
      F0 = F1 * F0;
      DM(13, I5) = R0;
      R1 = 0x463b8000;                  // 12000.0
      COMP(F0, F1);
      IF LT JUMP 0x81fc9c;                   // -> wr_ulig_else_59.
      R0 = 0x463b8000;                  // 12000.0
      DM(13, I5) = R0;
.GLOBAL wr_ulig_else_59.;
wr_ulig_else_59.:
      R0 = DM(8, I2);
      R1 = DM(103, I5);
      F0 = F0 + F1;
      R1 = 0x42700000;                  // 60.0
      F0 = F0 - F1;
      R1 = 0x3caaaaab;                  // 0.02083333395421505
      F0 = F0 * F1;
      DM(87, I5) = R0;
      R0 = DM(11, I2);
      I12 = 0x81fcb4;                        // return address - 1: wr_ulig_ret_60. - 1
      JUMP 0x821e0f;                         // -> wr_ulig_sub_o_sint.
.GLOBAL wr_ulig_ret_60.;
wr_ulig_ret_60.:
      DM(83, I5) = R0;
      R0 = DM(12, I2);
      I12 = 0x81fcbf;                        // return address - 1: wr_ulig_ret_61. - 1
      JUMP 0x821e0f;                         // -> wr_ulig_sub_o_sint.
.GLOBAL wr_ulig_ret_61.;
wr_ulig_ret_61.:
      DM(84, I5) = R0;
      R0 = -0x6efffb18;
      DM(-1, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_62.;
wr_ulig_loop_62.:
      R12 = DM(-1, I5);
      I4 = R12;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x81fcd6;                        // return address - 1: wr_ulig_ret_63. - 1
      JUMP 0x821e64;                         // -> wr_ulig_sub_lnz.
.GLOBAL wr_ulig_ret_63.;
wr_ulig_ret_63.:
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(0, I4) = R0;
      R13 = DM(-1, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-1, I5) = R13;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x81fccc;                   // -> wr_ulig_loop_62.
      R10 = R10 - R10;                  // 0
      R12 = 0x25c564;
      R0 = R12 + R10;
      I12 = 0x81fcfc;                        // return address - 1: wr_ulig_ret_64. - 1
      JUMP 0x821da7;                         // -> wr_ulig_sub_half.
.GLOBAL wr_ulig_ret_64.;
wr_ulig_ret_64.:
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
      IF GT JUMP 0x81fd17;                   // -> wr_ulig_else_65.
      R0 = 0x41a00000;                  // 20.0
      DM(-22, I5) = R0;
.GLOBAL wr_ulig_else_65.;
wr_ulig_else_65.:
      R0 = 0x37aec33e;                  // 2.0833333110203966e-05
      R1 = DM(-22, I5);
      F0 = F0 * F1;
      R1 = 0x3d888889;                  // 0.06666667014360428
      F0 = F0 * F1;
      DM(53, I5) = R0;
      R0 = DM(-22, I5);
      I12 = 0x81fd2a;                        // return address - 1: wr_ulig_ret_66. - 1
      JUMP 0x821e8a;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_66.;
wr_ulig_ret_66.:
      R1 = 0x473b8000;                  // 48000.0
      R2 = 0x41700000;                  // 15.0
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(86, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-24, I5) = R0;
      R0 = 0xc;
      DM(-11, I5) = R0;
.GLOBAL wr_ulig_vloop_67.;
wr_ulig_vloop_67.:
      R12 = DM(57, I5);
      R13 = R13 - R13;                  // 0
      R12 = R12 + R13;
      I1 = R12;
      R0 = DM(0, I1);
      DM(106, I5) = R0;
      R0 = PASS R0;
      IF EQ JUMP 0x82040b;                   // -> wr_ulig_else_68.
      R9 = DM(-24, I5);
      R12 = 0x60;
      R0 = R9 * R12 (SSI);
      R8 = PASS R0;
      R12 = DM(111, I5);
      R0 = R8 + R12;
      R12 = 0x3c;
      R8 = PASS R0;
      R0 = R8 + R12;
      DM(-19, I5) = R0;
      R9 = DM(-24, I5);
      R0 = LSHIFT R9 BY 7;
      R8 = PASS R0;
      R12 = DM(111, I5);
      R0 = R8 + R12;
      R12 = 0x4bc;
      R8 = PASS R0;
      R0 = R8 + R12;
      DM(119, I5) = R0;
      R12 = DM(57, I5);
      R13 = 0x14;
      R12 = R12 + R13;
      I1 = R12;
      R0 = DM(0, I1);
      DM(-4, I5) = R0;
      R9 = DM(-24, I5);
      R9 = LSHIFT R9 BY 3;
      R12 = -0x6efffcf8;
      R9 = R9 + R12;
      I1 = R9;
      R0 = DM(0, I1);
      DM(31, I5) = R0;
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = DM(-4, I5);
      F0 = F1 + F0;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(116, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81fda8;                   // -> wr_ulig_else_69.
      R0 = R0 - R0;                     // 0.0
      DM(116, I5) = R0;
      JUMP 0x81fdb8;                         // -> wr_ulig_fi_70.
.GLOBAL wr_ulig_else_69.;
wr_ulig_else_69.:
      R0 = DM(116, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x81fdb8;                   // -> wr_ulig_else_71.
      R0 = 0x3f800000;                  // 1.0
      DM(116, I5) = R0;
.GLOBAL wr_ulig_else_71.;
wr_ulig_else_71.:
.GLOBAL wr_ulig_fi_70.;
wr_ulig_fi_70.:
      R12 = DM(57, I5);
      R13 = 0x18;
      R12 = R12 + R13;
      I1 = R12;
      R0 = DM(0, I1);
      DM(-4, I5) = R0;
      R9 = DM(-24, I5);
      R9 = LSHIFT R9 BY 3;
      R12 = -0x6efffcf4;
      R9 = R9 + R12;
      I1 = R9;
      R0 = DM(0, I1);
      DM(32, I5) = R0;
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = DM(-4, I5);
      F0 = F1 + F0;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(117, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81fded;                   // -> wr_ulig_else_72.
      R0 = R0 - R0;                     // 0.0
      DM(117, I5) = R0;
      JUMP 0x81fdfd;                         // -> wr_ulig_fi_73.
.GLOBAL wr_ulig_else_72.;
wr_ulig_else_72.:
      R0 = DM(117, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x81fdfd;                   // -> wr_ulig_else_74.
      R0 = 0x3f800000;                  // 1.0
      DM(117, I5) = R0;
.GLOBAL wr_ulig_else_74.;
wr_ulig_else_74.:
.GLOBAL wr_ulig_fi_73.;
wr_ulig_fi_73.:
      R12 = DM(57, I5);
      R13 = 0x4;
      R12 = R12 + R13;
      I1 = R12;
      R0 = DM(0, I1);
      DM(77, I5) = R0;
      R12 = DM(57, I5);
      R13 = 0x8;
      R12 = R12 + R13;
      I1 = R12;
      R0 = DM(0, I1);
      DM(79, I5) = R0;
      R12 = DM(57, I5);
      R13 = 0xc;
      R12 = R12 + R13;
      I1 = R12;
      R0 = DM(0, I1);
      DM(18, I5) = R0;
      R12 = DM(57, I5);
      R13 = 0x10;
      R12 = R12 + R13;
      I1 = R12;
      R0 = DM(0, I1);
      DM(19, I5) = R0;
      R9 = DM(-24, I5);
      R9 = LSHIFT R9 BY 5;
      R12 = DM(57, I5);
      R0 = R12 - R9;
      R12 = 0x184;
      R8 = PASS R0;
      R0 = R8 + R12;
      I1 = R0;
      R0 = DM(0, I1);
      R9 = DM(-24, I5);
      R12 = R12 - R12;                  // 0
      R9 = R12 - R9;
      R0 = LSHIFT R0 BY R9;
      R12 = 0x1;
      R0 = R0 AND R12;
      DM(43, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-31, I5) = R0;
      R0 = DM(77, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81fe57;                   // -> wr_ulig_else_75.
      R0 = 0x1;
      DM(-31, I5) = R0;
.GLOBAL wr_ulig_else_75.;
wr_ulig_else_75.:
      R0 = R0 - R0;                     // 0
      DM(-25, I5) = R0;
      R0 = DM(79, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81fe6b;                   // -> wr_ulig_else_76.
      R0 = DM(43, I5);
      R0 = PASS R0;
      IF NE JUMP 0x81fe6b;                   // -> wr_ulig_else_77.
      R0 = 0x1;
      DM(-25, I5) = R0;
.GLOBAL wr_ulig_else_77.;
wr_ulig_else_77.:
.GLOBAL wr_ulig_else_76.;
wr_ulig_else_76.:
      R0 = DM(43, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81ffed;                   // -> wr_ulig_else_78.
      R0 = DM(79, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81ffed;                   // -> wr_ulig_else_79.
      R0 = DM(79, I5);
      R0 = DM(79, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF LT JUMP 0x81ff16;                   // -> wr_ulig_else_80.
      R0 = DM(79, I5);
      R1 = 0xc;
      COMP(R0, R1);
      IF GT JUMP 0x81fea6;                   // -> wr_ulig_else_81.
      R9 = DM(79, I5);
      R12 = 0x1;
      R9 = R9 - R12;
      R9 = LSHIFT R9 BY 7;
      R12 = DM(111, I5);
      R0 = R9 + R12;
      R12 = 0x4bc;
      R8 = PASS R0;
      R0 = R8 + R12;
      DM(78, I5) = R0;
      JUMP 0x81ff13;                         // -> wr_ulig_fi_82.
.GLOBAL wr_ulig_else_81.;
wr_ulig_else_81.:
      R0 = R0 - R0;                     // 0
      DM(78, I5) = R0;
      DM(88, I5) = R0;
      R0 = DM(79, I5);
      R1 = 0xd;
      COMP(R0, R1);
      IF NE JUMP 0x81febc;                   // -> wr_ulig_else_83.
      R0 = DM(87, I5);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_83.;
wr_ulig_else_83.:
      R0 = DM(79, I5);
      R1 = 0xe;
      COMP(R0, R1);
      IF NE JUMP 0x81feca;                   // -> wr_ulig_else_84.
      R0 = DM(6, I2);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_84.;
wr_ulig_else_84.:
      R0 = DM(79, I5);
      R1 = 0x10;
      COMP(R0, R1);
      IF NE JUMP 0x81fed8;                   // -> wr_ulig_else_85.
      R0 = DM(9, I2);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_85.;
wr_ulig_else_85.:
      R0 = DM(79, I5);
      R1 = 0x12;
      COMP(R0, R1);
      IF NE JUMP 0x81fee7;                   // -> wr_ulig_else_86.
      R0 = DM(83, I5);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_86.;
wr_ulig_else_86.:
      R0 = DM(79, I5);
      R1 = 0x13;
      COMP(R0, R1);
      IF NE JUMP 0x81fef6;                   // -> wr_ulig_else_87.
      R0 = DM(84, I5);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_87.;
wr_ulig_else_87.:
      R0 = DM(79, I5);
      R1 = 0x11;
      COMP(R0, R1);
      IF NE JUMP 0x81ff05;                   // -> wr_ulig_else_88.
      R0 = -0x6efffb18;
      DM(78, I5) = R0;
.GLOBAL wr_ulig_else_88.;
wr_ulig_else_88.:
      R0 = DM(79, I5);
      R1 = 0xf;
      COMP(R0, R1);
      IF NE JUMP 0x81ff13;                   // -> wr_ulig_else_89.
      R0 = -0x1;
      DM(78, I5) = R0;
.GLOBAL wr_ulig_else_89.;
wr_ulig_else_89.:
.GLOBAL wr_ulig_fi_82.;
wr_ulig_fi_82.:
      JUMP 0x81ff83;                         // -> wr_ulig_fi_90.
.GLOBAL wr_ulig_else_80.;
wr_ulig_else_80.:
      R0 = R0 - R0;                     // 0
      DM(78, I5) = R0;
      DM(88, I5) = R0;
      R0 = DM(79, I5);
      R1 = 0xd;
      COMP(R0, R1);
      IF NE JUMP 0x81ff2c;                   // -> wr_ulig_else_91.
      R0 = DM(87, I5);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_91.;
wr_ulig_else_91.:
      R0 = DM(79, I5);
      R1 = 0xe;
      COMP(R0, R1);
      IF NE JUMP 0x81ff3a;                   // -> wr_ulig_else_92.
      R0 = DM(6, I2);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_92.;
wr_ulig_else_92.:
      R0 = DM(79, I5);
      R1 = 0x10;
      COMP(R0, R1);
      IF NE JUMP 0x81ff48;                   // -> wr_ulig_else_93.
      R0 = DM(9, I2);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_93.;
wr_ulig_else_93.:
      R0 = DM(79, I5);
      R1 = 0x12;
      COMP(R0, R1);
      IF NE JUMP 0x81ff57;                   // -> wr_ulig_else_94.
      R0 = DM(83, I5);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_94.;
wr_ulig_else_94.:
      R0 = DM(79, I5);
      R1 = 0x13;
      COMP(R0, R1);
      IF NE JUMP 0x81ff66;                   // -> wr_ulig_else_95.
      R0 = DM(84, I5);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_95.;
wr_ulig_else_95.:
      R0 = DM(79, I5);
      R1 = 0x11;
      COMP(R0, R1);
      IF NE JUMP 0x81ff75;                   // -> wr_ulig_else_96.
      R0 = -0x6efffb18;
      DM(78, I5) = R0;
.GLOBAL wr_ulig_else_96.;
wr_ulig_else_96.:
      R0 = DM(79, I5);
      R1 = 0xf;
      COMP(R0, R1);
      IF NE JUMP 0x81ff83;                   // -> wr_ulig_else_97.
      R0 = -0x1;
      DM(78, I5) = R0;
.GLOBAL wr_ulig_else_97.;
wr_ulig_else_97.:
.GLOBAL wr_ulig_fi_90.;
wr_ulig_fi_90.:
      R0 = DM(78, I5);
      R1 = -0x1;
      COMP(R0, R1);
      IF NE JUMP 0x81ffa7;                   // -> wr_ulig_else_98.
      R0 = R0 - R0;                     // 0.0
      DM(99, I5) = R0;
      R0 = DM(7, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81ff9c;                   // -> wr_ulig_else_99.
      R0 = 0x3f800000;                  // 1.0
      DM(99, I5) = R0;
.GLOBAL wr_ulig_else_99.;
wr_ulig_else_99.:
      R0 = DM(99, I5);
      R1 = DM(19, I5);
      F0 = F0 * F1;
      DM(-29, I5) = R0;
      JUMP 0x81ffc8;                         // -> wr_ulig_fi_100.
.GLOBAL wr_ulig_else_98.;
wr_ulig_else_98.:
      R0 = DM(78, I5);
      R0 = PASS R0;
      IF NE JUMP 0x81ffb9;                   // -> wr_ulig_else_101.
      R0 = DM(88, I5);
      R1 = DM(19, I5);
      F0 = F0 * F1;
      DM(-29, I5) = R0;
      JUMP 0x81ffc8;                         // -> wr_ulig_fi_102.
.GLOBAL wr_ulig_else_101.;
wr_ulig_else_101.:
      R12 = DM(78, I5);
      I1 = R12;
      R0 = DM(0, I1);
      DM(99, I5) = R0;
      R1 = DM(19, I5);
      F0 = F0 * F1;
      DM(-29, I5) = R0;
.GLOBAL wr_ulig_fi_102.;
wr_ulig_fi_102.:
.GLOBAL wr_ulig_fi_100.;
wr_ulig_fi_100.:
      R0 = DM(117, I5);
      R1 = DM(-29, I5);
      F0 = F0 + F1;
      DM(117, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81ffdd;                   // -> wr_ulig_else_103.
      R0 = R0 - R0;                     // 0.0
      DM(117, I5) = R0;
      JUMP 0x81ffed;                         // -> wr_ulig_fi_104.
.GLOBAL wr_ulig_else_103.;
wr_ulig_else_103.:
      R0 = DM(117, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x81ffed;                   // -> wr_ulig_else_105.
      R0 = 0x3f800000;                  // 1.0
      DM(117, I5) = R0;
.GLOBAL wr_ulig_else_105.;
wr_ulig_else_105.:
.GLOBAL wr_ulig_fi_104.;
wr_ulig_fi_104.:
.GLOBAL wr_ulig_else_79.;
wr_ulig_else_79.:
.GLOBAL wr_ulig_else_78.;
wr_ulig_else_78.:
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF NE JUMP 0x81fff6;                   // -> wr_ulig_else_106.
      R0 = R0 - R0;                     // 0.0
      DM(19, I5) = R0;
.GLOBAL wr_ulig_else_106.;
wr_ulig_else_106.:
      R0 = DM(77, I5);
      R0 = DM(77, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF LT JUMP 0x820094;                   // -> wr_ulig_else_107.
      R0 = DM(77, I5);
      R1 = 0xc;
      COMP(R0, R1);
      IF GT JUMP 0x820024;                   // -> wr_ulig_else_108.
      R9 = DM(77, I5);
      R12 = 0x1;
      R9 = R9 - R12;
      R9 = LSHIFT R9 BY 7;
      R12 = DM(111, I5);
      R0 = R9 + R12;
      R12 = 0x4bc;
      R8 = PASS R0;
      R0 = R8 + R12;
      DM(78, I5) = R0;
      JUMP 0x820091;                         // -> wr_ulig_fi_109.
.GLOBAL wr_ulig_else_108.;
wr_ulig_else_108.:
      R0 = R0 - R0;                     // 0
      DM(78, I5) = R0;
      DM(88, I5) = R0;
      R0 = DM(77, I5);
      R1 = 0xd;
      COMP(R0, R1);
      IF NE JUMP 0x82003a;                   // -> wr_ulig_else_110.
      R0 = DM(87, I5);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_110.;
wr_ulig_else_110.:
      R0 = DM(77, I5);
      R1 = 0xe;
      COMP(R0, R1);
      IF NE JUMP 0x820048;                   // -> wr_ulig_else_111.
      R0 = DM(6, I2);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_111.;
wr_ulig_else_111.:
      R0 = DM(77, I5);
      R1 = 0x10;
      COMP(R0, R1);
      IF NE JUMP 0x820056;                   // -> wr_ulig_else_112.
      R0 = DM(9, I2);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_112.;
wr_ulig_else_112.:
      R0 = DM(77, I5);
      R1 = 0x12;
      COMP(R0, R1);
      IF NE JUMP 0x820065;                   // -> wr_ulig_else_113.
      R0 = DM(83, I5);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_113.;
wr_ulig_else_113.:
      R0 = DM(77, I5);
      R1 = 0x13;
      COMP(R0, R1);
      IF NE JUMP 0x820074;                   // -> wr_ulig_else_114.
      R0 = DM(84, I5);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_114.;
wr_ulig_else_114.:
      R0 = DM(77, I5);
      R1 = 0x11;
      COMP(R0, R1);
      IF NE JUMP 0x820083;                   // -> wr_ulig_else_115.
      R0 = -0x6efffb18;
      DM(78, I5) = R0;
.GLOBAL wr_ulig_else_115.;
wr_ulig_else_115.:
      R0 = DM(77, I5);
      R1 = 0xf;
      COMP(R0, R1);
      IF NE JUMP 0x820091;                   // -> wr_ulig_else_116.
      R0 = -0x1;
      DM(78, I5) = R0;
.GLOBAL wr_ulig_else_116.;
wr_ulig_else_116.:
.GLOBAL wr_ulig_fi_109.;
wr_ulig_fi_109.:
      JUMP 0x820101;                         // -> wr_ulig_fi_117.
.GLOBAL wr_ulig_else_107.;
wr_ulig_else_107.:
      R0 = R0 - R0;                     // 0
      DM(78, I5) = R0;
      DM(88, I5) = R0;
      R0 = DM(77, I5);
      R1 = 0xd;
      COMP(R0, R1);
      IF NE JUMP 0x8200aa;                   // -> wr_ulig_else_118.
      R0 = DM(87, I5);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_118.;
wr_ulig_else_118.:
      R0 = DM(77, I5);
      R1 = 0xe;
      COMP(R0, R1);
      IF NE JUMP 0x8200b8;                   // -> wr_ulig_else_119.
      R0 = DM(6, I2);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_119.;
wr_ulig_else_119.:
      R0 = DM(77, I5);
      R1 = 0x10;
      COMP(R0, R1);
      IF NE JUMP 0x8200c6;                   // -> wr_ulig_else_120.
      R0 = DM(9, I2);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_120.;
wr_ulig_else_120.:
      R0 = DM(77, I5);
      R1 = 0x12;
      COMP(R0, R1);
      IF NE JUMP 0x8200d5;                   // -> wr_ulig_else_121.
      R0 = DM(83, I5);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_121.;
wr_ulig_else_121.:
      R0 = DM(77, I5);
      R1 = 0x13;
      COMP(R0, R1);
      IF NE JUMP 0x8200e4;                   // -> wr_ulig_else_122.
      R0 = DM(84, I5);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_122.;
wr_ulig_else_122.:
      R0 = DM(77, I5);
      R1 = 0x11;
      COMP(R0, R1);
      IF NE JUMP 0x8200f3;                   // -> wr_ulig_else_123.
      R0 = -0x6efffb18;
      DM(78, I5) = R0;
.GLOBAL wr_ulig_else_123.;
wr_ulig_else_123.:
      R0 = DM(77, I5);
      R1 = 0xf;
      COMP(R0, R1);
      IF NE JUMP 0x820101;                   // -> wr_ulig_else_124.
      R0 = -0x1;
      DM(78, I5) = R0;
.GLOBAL wr_ulig_else_124.;
wr_ulig_else_124.:
.GLOBAL wr_ulig_fi_117.;
wr_ulig_fi_117.:
      R0 = -0x6efffc98;
      DM(-1, I5) = R0;
      R0 = DM(78, I5);
      R1 = -0x1;
      COMP(R0, R1);
      IF NE JUMP 0x820141;                   // -> wr_ulig_else_125.
      R0 = R0 - R0;                     // 0.0
      DM(99, I5) = R0;
      R0 = DM(7, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x82011f;                   // -> wr_ulig_else_126.
      R0 = 0x3f800000;                  // 1.0
      DM(99, I5) = R0;
.GLOBAL wr_ulig_else_126.;
wr_ulig_else_126.:
      R0 = DM(99, I5);
      R1 = DM(18, I5);
      F0 = F0 * F1;
      DM(154, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      R1 = DM(18, I5);
      F0 = F0 * F1;
      DM(100, I5) = R0;
      R5 = DM(100, I5);
      R12 = -0x6efffc94;
      I4 = R12;
      R10 = 0x1f;
.GLOBAL wr_ulig_loop_127.;
wr_ulig_loop_127.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x820139;                   // -> wr_ulig_loop_127.
      JUMP 0x820195;                         // -> wr_ulig_fi_128.
.GLOBAL wr_ulig_else_125.;
wr_ulig_else_125.:
      R0 = DM(78, I5);
      R0 = PASS R0;
      IF NE JUMP 0x820163;                   // -> wr_ulig_else_129.
      R0 = DM(88, I5);
      R1 = DM(18, I5);
      F0 = F0 * F1;
      DM(100, I5) = R0;
      R5 = DM(100, I5);
      R12 = -0x6efffc98;
      I4 = R12;
      R10 = 0x20;
.GLOBAL wr_ulig_loop_130.;
wr_ulig_loop_130.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x82015b;                   // -> wr_ulig_loop_130.
      JUMP 0x820195;                         // -> wr_ulig_fi_131.
.GLOBAL wr_ulig_else_129.;
wr_ulig_else_129.:
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_132.;
wr_ulig_loop_132.:
      R12 = DM(78, I5);
      I1 = R12;
      R0 = DM(0, I1);
      DM(99, I5) = R0;
      R12 = DM(-1, I5);
      I4 = R12;
      R0 = DM(99, I5);
      R1 = DM(18, I5);
      F0 = F0 * F1;
      DM(0, I4) = R0;
      R13 = DM(78, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(78, I5) = R13;
      R13 = DM(-1, I5);
      R13 = R12 + R13;
      DM(-1, I5) = R13;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x820167;                   // -> wr_ulig_loop_132.
.GLOBAL wr_ulig_fi_131.;
wr_ulig_fi_131.:
.GLOBAL wr_ulig_fi_128.;
wr_ulig_fi_128.:
      R0 = DM(79, I5);
      R0 = DM(79, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF LT JUMP 0x820233;                   // -> wr_ulig_else_133.
      R0 = DM(79, I5);
      R1 = 0xc;
      COMP(R0, R1);
      IF GT JUMP 0x8201c3;                   // -> wr_ulig_else_134.
      R9 = DM(79, I5);
      R12 = 0x1;
      R9 = R9 - R12;
      R9 = LSHIFT R9 BY 7;
      R12 = DM(111, I5);
      R0 = R9 + R12;
      R12 = 0x4bc;
      R8 = PASS R0;
      R0 = R8 + R12;
      DM(78, I5) = R0;
      JUMP 0x820230;                         // -> wr_ulig_fi_135.
.GLOBAL wr_ulig_else_134.;
wr_ulig_else_134.:
      R0 = R0 - R0;                     // 0
      DM(78, I5) = R0;
      DM(88, I5) = R0;
      R0 = DM(79, I5);
      R1 = 0xd;
      COMP(R0, R1);
      IF NE JUMP 0x8201d9;                   // -> wr_ulig_else_136.
      R0 = DM(87, I5);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_136.;
wr_ulig_else_136.:
      R0 = DM(79, I5);
      R1 = 0xe;
      COMP(R0, R1);
      IF NE JUMP 0x8201e7;                   // -> wr_ulig_else_137.
      R0 = DM(6, I2);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_137.;
wr_ulig_else_137.:
      R0 = DM(79, I5);
      R1 = 0x10;
      COMP(R0, R1);
      IF NE JUMP 0x8201f5;                   // -> wr_ulig_else_138.
      R0 = DM(9, I2);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_138.;
wr_ulig_else_138.:
      R0 = DM(79, I5);
      R1 = 0x12;
      COMP(R0, R1);
      IF NE JUMP 0x820204;                   // -> wr_ulig_else_139.
      R0 = DM(83, I5);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_139.;
wr_ulig_else_139.:
      R0 = DM(79, I5);
      R1 = 0x13;
      COMP(R0, R1);
      IF NE JUMP 0x820213;                   // -> wr_ulig_else_140.
      R0 = DM(84, I5);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_140.;
wr_ulig_else_140.:
      R0 = DM(79, I5);
      R1 = 0x11;
      COMP(R0, R1);
      IF NE JUMP 0x820222;                   // -> wr_ulig_else_141.
      R0 = -0x6efffb18;
      DM(78, I5) = R0;
.GLOBAL wr_ulig_else_141.;
wr_ulig_else_141.:
      R0 = DM(79, I5);
      R1 = 0xf;
      COMP(R0, R1);
      IF NE JUMP 0x820230;                   // -> wr_ulig_else_142.
      R0 = -0x1;
      DM(78, I5) = R0;
.GLOBAL wr_ulig_else_142.;
wr_ulig_else_142.:
.GLOBAL wr_ulig_fi_135.;
wr_ulig_fi_135.:
      JUMP 0x8202a0;                         // -> wr_ulig_fi_143.
.GLOBAL wr_ulig_else_133.;
wr_ulig_else_133.:
      R0 = R0 - R0;                     // 0
      DM(78, I5) = R0;
      DM(88, I5) = R0;
      R0 = DM(79, I5);
      R1 = 0xd;
      COMP(R0, R1);
      IF NE JUMP 0x820249;                   // -> wr_ulig_else_144.
      R0 = DM(87, I5);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_144.;
wr_ulig_else_144.:
      R0 = DM(79, I5);
      R1 = 0xe;
      COMP(R0, R1);
      IF NE JUMP 0x820257;                   // -> wr_ulig_else_145.
      R0 = DM(6, I2);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_145.;
wr_ulig_else_145.:
      R0 = DM(79, I5);
      R1 = 0x10;
      COMP(R0, R1);
      IF NE JUMP 0x820265;                   // -> wr_ulig_else_146.
      R0 = DM(9, I2);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_146.;
wr_ulig_else_146.:
      R0 = DM(79, I5);
      R1 = 0x12;
      COMP(R0, R1);
      IF NE JUMP 0x820274;                   // -> wr_ulig_else_147.
      R0 = DM(83, I5);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_147.;
wr_ulig_else_147.:
      R0 = DM(79, I5);
      R1 = 0x13;
      COMP(R0, R1);
      IF NE JUMP 0x820283;                   // -> wr_ulig_else_148.
      R0 = DM(84, I5);
      DM(88, I5) = R0;
.GLOBAL wr_ulig_else_148.;
wr_ulig_else_148.:
      R0 = DM(79, I5);
      R1 = 0x11;
      COMP(R0, R1);
      IF NE JUMP 0x820292;                   // -> wr_ulig_else_149.
      R0 = -0x6efffb18;
      DM(78, I5) = R0;
.GLOBAL wr_ulig_else_149.;
wr_ulig_else_149.:
      R0 = DM(79, I5);
      R1 = 0xf;
      COMP(R0, R1);
      IF NE JUMP 0x8202a0;                   // -> wr_ulig_else_150.
      R0 = -0x1;
      DM(78, I5) = R0;
.GLOBAL wr_ulig_else_150.;
wr_ulig_else_150.:
.GLOBAL wr_ulig_fi_143.;
wr_ulig_fi_143.:
      R0 = -0x6efffc18;
      DM(-1, I5) = R0;
      R0 = DM(78, I5);
      R1 = -0x1;
      COMP(R0, R1);
      IF NE JUMP 0x8202e0;                   // -> wr_ulig_else_151.
      R0 = R0 - R0;                     // 0.0
      DM(99, I5) = R0;
      R0 = DM(7, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x8202be;                   // -> wr_ulig_else_152.
      R0 = 0x3f800000;                  // 1.0
      DM(99, I5) = R0;
.GLOBAL wr_ulig_else_152.;
wr_ulig_else_152.:
      R0 = DM(99, I5);
      R1 = DM(19, I5);
      F0 = F0 * F1;
      DM(186, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      R1 = DM(19, I5);
      F0 = F0 * F1;
      DM(100, I5) = R0;
      R5 = DM(100, I5);
      R12 = -0x6efffc14;
      I4 = R12;
      R10 = 0x1f;
.GLOBAL wr_ulig_loop_153.;
wr_ulig_loop_153.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x8202d8;                   // -> wr_ulig_loop_153.
      JUMP 0x820334;                         // -> wr_ulig_fi_154.
.GLOBAL wr_ulig_else_151.;
wr_ulig_else_151.:
      R0 = DM(78, I5);
      R0 = PASS R0;
      IF NE JUMP 0x820302;                   // -> wr_ulig_else_155.
      R0 = DM(88, I5);
      R1 = DM(19, I5);
      F0 = F0 * F1;
      DM(100, I5) = R0;
      R5 = DM(100, I5);
      R12 = -0x6efffc18;
      I4 = R12;
      R10 = 0x20;
.GLOBAL wr_ulig_loop_156.;
wr_ulig_loop_156.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x8202fa;                   // -> wr_ulig_loop_156.
      JUMP 0x820334;                         // -> wr_ulig_fi_157.
.GLOBAL wr_ulig_else_155.;
wr_ulig_else_155.:
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_158.;
wr_ulig_loop_158.:
      R12 = DM(78, I5);
      I1 = R12;
      R0 = DM(0, I1);
      DM(99, I5) = R0;
      R12 = DM(-1, I5);
      I4 = R12;
      R0 = DM(99, I5);
      R1 = DM(19, I5);
      F0 = F0 * F1;
      DM(0, I4) = R0;
      R13 = DM(78, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(78, I5) = R13;
      R13 = DM(-1, I5);
      R13 = R12 + R13;
      DM(-1, I5) = R13;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x820306;                   // -> wr_ulig_loop_158.
.GLOBAL wr_ulig_fi_157.;
wr_ulig_fi_157.:
.GLOBAL wr_ulig_fi_154.;
wr_ulig_fi_154.:
      R12 = -0x6efffb98;
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_ulig_loop_159.;
wr_ulig_loop_159.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x82033c;                   // -> wr_ulig_loop_159.
      R0 = DM(7, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x82034d;                   // -> wr_ulig_else_160.
      R0 = 0x3f800000;                  // 1.0
      DM(218, I5) = R0;
.GLOBAL wr_ulig_else_160.;
wr_ulig_else_160.:
      R12 = DM(-19, I5);
      I3 = R12;
      I12 = 0x82040a;                        // return address - 1: wr_ulig_ldisp_161. - 1
      R0 = DM(106, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF EQ JUMP 0x82058a;                   // -> wr_ulig_rt_l_phase.
      R1 = 0x2;
      COMP(R0, R1);
      IF EQ JUMP 0x8206bb;                   // -> wr_ulig_rt_l_wave.
      R1 = 0x3;
      COMP(R0, R1);
      IF EQ JUMP 0x82098e;                   // -> wr_ulig_rt_l_slope.
      R1 = 0x5;
      COMP(R0, R1);
      IF EQ JUMP 0x82098e;                   // -> wr_ulig_rt_l_slope.
      R1 = 0x4;
      COMP(R0, R1);
      IF EQ JUMP 0x820bb0;                   // -> wr_ulig_rt_l_cycle.
      R1 = 0x6;
      COMP(R0, R1);
      IF EQ JUMP 0x820d1d;                   // -> wr_ulig_rt_l_filt.
      R1 = 0x7;
      COMP(R0, R1);
      IF EQ JUMP 0x820d1d;                   // -> wr_ulig_rt_l_filt.
      R1 = 0x8;
      COMP(R0, R1);
      IF EQ JUMP 0x820d1d;                   // -> wr_ulig_rt_l_filt.
      R1 = 0x9;
      COMP(R0, R1);
      IF EQ JUMP 0x820f6d;                   // -> wr_ulig_rt_l_arith.
      R1 = 0xa;
      COMP(R0, R1);
      IF EQ JUMP 0x820f6d;                   // -> wr_ulig_rt_l_arith.
      R1 = 0xb;
      COMP(R0, R1);
      IF EQ JUMP 0x820f6d;                   // -> wr_ulig_rt_l_arith.
      R1 = 0xe;
      COMP(R0, R1);
      IF EQ JUMP 0x82102e;                   // -> wr_ulig_rt_l_fold.
      R1 = 0xf;
      COMP(R0, R1);
      IF EQ JUMP 0x8210a8;                   // -> wr_ulig_rt_l_logic.
      R1 = 0x12;
      COMP(R0, R1);
      IF EQ JUMP 0x8210a8;                   // -> wr_ulig_rt_l_logic.
      R1 = 0x13;
      COMP(R0, R1);
      IF EQ JUMP 0x8210a8;                   // -> wr_ulig_rt_l_logic.
      R1 = 0x16;
      COMP(R0, R1);
      IF EQ JUMP 0x8211e1;                   // -> wr_ulig_rt_l_hold.
      R1 = 0x1a;
      COMP(R0, R1);
      IF EQ JUMP 0x82131d;                   // -> wr_ulig_rt_l_modes.
      R1 = 0x1b;
      COMP(R0, R1);
      IF EQ JUMP 0x82131d;                   // -> wr_ulig_rt_l_modes.
      R1 = 0x20;
      COMP(R0, R1);
      IF EQ JUMP 0x821809;                   // -> wr_ulig_rt_l_satk.
      R1 = 0x32;
      COMP(R0, R1);
      IF EQ JUMP 0x8218a1;                   // -> wr_ulig_rt_l_rung.
      R1 = 0x45;
      COMP(R0, R1);
      IF EQ JUMP 0x8219d4;                   // -> wr_ulig_rt_l_impl.
      R1 = 0x46;
      COMP(R0, R1);
      IF EQ JUMP 0x821be7;                   // -> wr_ulig_rt_l_creas.
      R1 = 0x18;
      COMP(R0, R1);
      IF EQ JUMP 0x821c64;                   // -> wr_ulig_rt_l_tick.
      R1 = 0x38;
      COMP(R0, R1);
      IF EQ JUMP 0x821c6a;                   // -> wr_ulig_rt_l_cdiv.
      R1 = 0x17;
      COMP(R0, R1);
      IF EQ JUMP 0x821c70;                   // -> wr_ulig_rt_l_dust.
      R1 = 0x28;
      COMP(R0, R1);
      IF EQ JUMP 0x821c76;                   // -> wr_ulig_rt_l_chaos.
      R1 = 0x29;
      COMP(R0, R1);
      IF EQ JUMP 0x821c7c;                   // -> wr_ulig_rt_l_crush.
      R1 = 0x48;
      COMP(R0, R1);
      IF EQ JUMP 0x821c82;                   // -> wr_ulig_rt_l_vca.
      R1 = 0x49;
      COMP(R0, R1);
      IF EQ JUMP 0x821c88;                   // -> wr_ulig_rt_l_env.
      R1 = 0x33;
      COMP(R0, R1);
      IF EQ JUMP 0x821c8e;                   // -> wr_ulig_rt_l_lissa.
.GLOBAL wr_ulig_ldisp_161.;
wr_ulig_ldisp_161.:
.GLOBAL wr_ulig_else_68.;
wr_ulig_else_68.:
      R13 = DM(57, I5);
      R12 = 0x20;
      R13 = R12 + R13;
      DM(57, I5) = R13;
      R9 = DM(-24, I5);
      R12 = 0x1;
      R9 = R9 + R12;
      DM(-24, I5) = R9;
      R0 = DM(-11, I5);
      R0 = R0 - R12;
      DM(-11, I5) = R0;
      IF NE JUMP 0x81fd3e;                   // -> wr_ulig_vloop_67.
      R0 = DM(53, I5);
      R1 = 0x42000000;                  // 32.0
      F0 = F0 * F1;
      R1 = DM(14, I2);
      F0 = F1 + F0;
      DM(14, I2) = R0;
      R1 = 0x47800000;                  // 65536.0
      COMP(F0, F1);
      IF LT JUMP 0x82043d;                   // -> wr_ulig_else_162.
      R0 = DM(14, I2);
      R1 = 0x47800000;                  // 65536.0
      F0 = F0 - F1;
      DM(14, I2) = R0;
.GLOBAL wr_ulig_else_162.;
wr_ulig_else_162.:
      R0 = DM(57, I5);
      I1 = R0;
      R9 = DM(0, I1);
      R9 = LSHIFT R9 BY 7;
      R12 = DM(111, I5);
      R0 = R9 + R12;
      R12 = 0x4bc;
      R8 = PASS R0;
      R0 = R8 + R12;
      DM(85, I5) = R0;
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
      DM(38, I5) = R0;
      R0 = DM(128, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x40e00000;                  // 7.0
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      DM(0, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-28, I5) = R0;
      DM(52, I5) = R0;
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(51, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_163.;
wr_ulig_loop_163.:
      R12 = DM(85, I5);
      I4 = R12;
      R0 = DM(0, I4);
      DM(109, I5) = R0;
      R1 = -0x3e800000;                 // -16.0
      COMP(F0, F1);
      IF LE JUMP 0x8204f4;                   // -> wr_ulig_else_164.
      R0 = DM(109, I5);
      R1 = 0x41800000;                  // 16.0
      COMP(F0, F1);
      IF GE JUMP 0x8204ed;                   // -> wr_ulig_else_165.
      R0 = DM(109, I5);
      R1 = DM(0, I5);
      F0 = F0 * F1;
      DM(89, I5) = R0;
      I12 = 0x8204cb;                        // return address - 1: wr_ulig_rret_166. - 1
      JUMP 0x821c94;                         // -> wr_ulig_rt_l_sat.
.GLOBAL wr_ulig_rret_166.;
wr_ulig_rret_166.:
      R0 = DM(91, I5);
      DM(48, I5) = R0;
      R1 = DM(38, I5);
      F0 = F0 * F1;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F0 * F1;
      DM(48, I5) = R0;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      DM(49, I5) = R0;
      R1 = DM(52, I5);
      COMP(F0, F1);
      IF LE JUMP 0x8204ea;                   // -> wr_ulig_else_167.
      R0 = DM(49, I5);
      DM(52, I5) = R0;
.GLOBAL wr_ulig_else_167.;
wr_ulig_else_167.:
      JUMP 0x8204f1;                         // -> wr_ulig_fi_168.
.GLOBAL wr_ulig_else_165.;
wr_ulig_else_165.:
      R0 = 0x1;
      DM(-28, I5) = R0;
.GLOBAL wr_ulig_fi_168.;
wr_ulig_fi_168.:
      JUMP 0x8204f8;                         // -> wr_ulig_fi_169.
.GLOBAL wr_ulig_else_164.;
wr_ulig_else_164.:
      R0 = 0x1;
      DM(-28, I5) = R0;
.GLOBAL wr_ulig_fi_169.;
wr_ulig_fi_169.:
      R0 = DM(-28, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x820501;                   // -> wr_ulig_else_170.
      R0 = R0 - R0;                     // 0.0
      DM(48, I5) = R0;
.GLOBAL wr_ulig_else_170.;
wr_ulig_else_170.:
      R12 = DM(51, I5);
      I4 = R12;
      R0 = DM(48, I5);
      DM(0, I4) = R0;
      R13 = DM(85, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(85, I5) = R13;
      R13 = DM(51, I5);
      R13 = R12 + R13;
      DM(51, I5) = R13;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x8204a2;                   // -> wr_ulig_loop_163.
      R0 = DM(-28, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x820559;                   // -> wr_ulig_else_171.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
      R12 = DM(111, I5);
      R13 = 0x3c;
      R12 = R12 + R13;
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0x2a0;
.GLOBAL wr_ulig_loop_172.;
wr_ulig_loop_172.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x820535;                   // -> wr_ulig_loop_172.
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
.GLOBAL wr_ulig_loop_173.;
wr_ulig_loop_173.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x820551;                   // -> wr_ulig_loop_173.
      JUMP 0x820586;                         // -> wr_ulig_fi_174.
.GLOBAL wr_ulig_else_171.;
wr_ulig_else_171.:
      R0 = R0 - R0;                     // 0
      DM(7, I2) = R0;
      R0 = DM(6, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP 0x820586;                   // -> wr_ulig_else_175.
      R0 = DM(52, I5);
      R1 = 0x38d1b717;                  // 9.999999747378752e-05
      COMP(F0, F1);
      IF GE JUMP 0x820578;                   // -> wr_ulig_else_176.
      R0 = DM(10, I2);
      R12 = 0x1;
      R8 = PASS R0;
      R0 = R8 + R12;
      DM(10, I2) = R0;
      JUMP 0x82057b;                         // -> wr_ulig_fi_177.
.GLOBAL wr_ulig_else_176.;
wr_ulig_else_176.:
      R0 = R0 - R0;                     // 0
      DM(10, I2) = R0;
.GLOBAL wr_ulig_fi_177.;
wr_ulig_fi_177.:
      R0 = DM(10, I2);
      R1 = 0x10;
      COMP(R0, R1);
      IF LT JUMP 0x820586;                   // -> wr_ulig_else_178.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_ulig_else_178.;
wr_ulig_else_178.:
.GLOBAL wr_ulig_else_175.;
wr_ulig_else_175.:
.GLOBAL wr_ulig_fi_174.;
wr_ulig_fi_174.:
      I12 = DM(-64, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_phase.;
wr_ulig_rt_l_phase.:
      DM(-63, I5) = I12;                // the return address, in its own word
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
      DM(65, I5) = R0;
      R0 = DM(65, I5);
      R0 = LSHIFT R0 BY 2;
      R8 = PASS R0;
      R12 = -0x6dfffe00;
      R0 = R8 + R12;
      I1 = R0;
      R0 = DM(0, I1);
      DM(61, I5) = R0;
      R0 = DM(117, I5);
      R1 = 0x3ffe0000;                  // 1.984375
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      I12 = 0x8205c9;                        // return address - 1: wr_ulig_ret_179. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_179.;
wr_ulig_ret_179.:
      R1 = DM(13, I5);
      R2 = DM(61, I5);
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-18, I5) = R0;
      R0 = -0x6efffc98;
      DM(85, I5) = R0;
      R0 = DM(119, I5);
      DM(121, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(16, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_180.;
wr_ulig_loop_180.:
      R12 = DM(85, I5);
      I4 = R12;
      R12 = DM(121, I5);
      I0 = R12;
      R0 = 0x41000000;                  // 8.0
      R1 = DM(0, I4);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(-18, I5);
      F0 = F1 * F0;
      R1 = DM(0, I3);
      F0 = F1 + F0;
      DM(0, I3) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x820633;                   // -> wr_ulig_else_181.
      R0 = DM(0, I3);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(0, I3) = R0;
      COMP(F0, F1);
      IF LT JUMP 0x820630;                   // -> wr_ulig_else_182.
      R0 = DM(0, I3);
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x82062d;                   // -> wr_ulig_else_183.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_ulig_else_183.;
wr_ulig_else_183.:
      F0 = F0 - F14;
      DM(0, I3) = R0;
.GLOBAL wr_ulig_else_182.;
wr_ulig_else_182.:
      JUMP 0x82065b;                         // -> wr_ulig_fi_184.
.GLOBAL wr_ulig_else_181.;
wr_ulig_else_181.:
      R0 = DM(0, I3);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x82065b;                   // -> wr_ulig_else_185.
      R0 = DM(0, I3);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(0, I3) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x82065b;                   // -> wr_ulig_else_186.
      R0 = DM(0, I3);
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x820658;                   // -> wr_ulig_else_187.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_ulig_else_187.;
wr_ulig_else_187.:
      F0 = F0 - F14;
      DM(0, I3) = R0;
.GLOBAL wr_ulig_else_186.;
wr_ulig_else_186.:
.GLOBAL wr_ulig_else_185.;
wr_ulig_else_185.:
.GLOBAL wr_ulig_fi_184.;
wr_ulig_fi_184.:
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82068a;                   // -> wr_ulig_else_188.
      R0 = DM(32, I4);
      DM(75, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(1, I5) = R0;
      R0 = DM(75, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x82067c;                   // -> wr_ulig_else_189.
      R0 = DM(4, I3);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP 0x82067c;                   // -> wr_ulig_else_190.
      R0 = 0x1;
      DM(1, I5) = R0;
.GLOBAL wr_ulig_else_190.;
wr_ulig_else_190.:
.GLOBAL wr_ulig_else_189.;
wr_ulig_else_189.:
      R0 = DM(75, I5);
      DM(4, I3) = R0;
      R0 = DM(1, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82068a;                   // -> wr_ulig_else_191.
      R0 = R0 - R0;                     // 0.0
      DM(0, I3) = R0;
.GLOBAL wr_ulig_else_191.;
wr_ulig_else_191.:
.GLOBAL wr_ulig_else_188.;
wr_ulig_else_188.:
      R0 = DM(0, I3);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(0, I0) = R0;
      R13 = DM(85, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(85, I5) = R13;
      R13 = DM(121, I5);
      R13 = R12 + R13;
      DM(121, I5) = R13;
      R9 = DM(16, I5);
      R12 = 0x1;
      R9 = R9 + R12;
      DM(16, I5) = R9;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x8205ea;                   // -> wr_ulig_loop_180.
      I12 = DM(-63, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_wave.;
wr_ulig_rt_l_wave.:
      DM(-62, I5) = I12;                // the return address, in its own word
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
      IF GE JUMP 0x8206df;                   // -> wr_ulig_else_192.
      R0 = 0x3cf5c28f;                  // 0.029999999329447746
      DM(30, I5) = R0;
      JUMP 0x8206ed;                         // -> wr_ulig_fi_193.
.GLOBAL wr_ulig_else_192.;
wr_ulig_else_192.:
      R0 = DM(30, I5);
      R1 = 0x3f7851ec;                  // 0.9700000286102295
      COMP(F0, F1);
      IF LE JUMP 0x8206ed;                   // -> wr_ulig_else_194.
      R0 = 0x3f7851ec;                  // 0.9700000286102295
      DM(30, I5) = R0;
.GLOBAL wr_ulig_else_194.;
wr_ulig_else_194.:
.GLOBAL wr_ulig_fi_193.;
wr_ulig_fi_193.:
      R0 = DM(30, I5);
      I12 = 0x8206f4;                        // return address - 1: wr_ulig_ret_195. - 1
      JUMP 0x821e8a;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_195.;
wr_ulig_ret_195.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F1 * F0;
      DM(66, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(30, I5);
      F0 = F0 - F1;
      I12 = 0x820708;                        // return address - 1: wr_ulig_ret_196. - 1
      JUMP 0x821e8a;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_196.;
wr_ulig_ret_196.:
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
      R0 = -0x6efffc98;
      DM(85, I5) = R0;
      R0 = DM(119, I5);
      DM(121, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(16, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_197.;
wr_ulig_loop_197.:
      R12 = DM(85, I5);
      I4 = R12;
      R12 = DM(121, I5);
      I0 = R12;
      R0 = DM(-31, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x820765;                   // -> wr_ulig_else_198.
      R0 = DM(0, I4);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(56, I5) = R0;
      JUMP 0x8207c2;                         // -> wr_ulig_fi_199.
.GLOBAL wr_ulig_else_198.;
wr_ulig_else_198.:
      R0 = DM(0, I3);
      R1 = DM(15, I5);
      F0 = F0 + F1;
      DM(0, I3) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x820796;                   // -> wr_ulig_else_200.
      R0 = DM(0, I3);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(0, I3) = R0;
      COMP(F0, F1);
      IF LT JUMP 0x820793;                   // -> wr_ulig_else_201.
      R0 = DM(0, I3);
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x820790;                   // -> wr_ulig_else_202.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_ulig_else_202.;
wr_ulig_else_202.:
      F0 = F0 - F14;
      DM(0, I3) = R0;
.GLOBAL wr_ulig_else_201.;
wr_ulig_else_201.:
      JUMP 0x8207be;                         // -> wr_ulig_fi_203.
.GLOBAL wr_ulig_else_200.;
wr_ulig_else_200.:
      R0 = DM(0, I3);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x8207be;                   // -> wr_ulig_else_204.
      R0 = DM(0, I3);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(0, I3) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x8207be;                   // -> wr_ulig_else_205.
      R0 = DM(0, I3);
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x8207bb;                   // -> wr_ulig_else_206.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_ulig_else_206.;
wr_ulig_else_206.:
      F0 = F0 - F14;
      DM(0, I3) = R0;
.GLOBAL wr_ulig_else_205.;
wr_ulig_else_205.:
.GLOBAL wr_ulig_else_204.;
wr_ulig_else_204.:
.GLOBAL wr_ulig_fi_203.;
wr_ulig_fi_203.:
      R0 = DM(0, I3);
      DM(56, I5) = R0;
.GLOBAL wr_ulig_fi_199.;
wr_ulig_fi_199.:
      R0 = DM(32, I4);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = DM(56, I5);
      F0 = F1 + F0;
      DM(56, I5) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x8207f8;                   // -> wr_ulig_else_207.
      R0 = DM(56, I5);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(56, I5) = R0;
      COMP(F0, F1);
      IF LT JUMP 0x8207f5;                   // -> wr_ulig_else_208.
      R0 = DM(56, I5);
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x8207f2;                   // -> wr_ulig_else_209.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_ulig_else_209.;
wr_ulig_else_209.:
      F0 = F0 - F14;
      DM(56, I5) = R0;
.GLOBAL wr_ulig_else_208.;
wr_ulig_else_208.:
      JUMP 0x820820;                         // -> wr_ulig_fi_210.
.GLOBAL wr_ulig_else_207.;
wr_ulig_else_207.:
      R0 = DM(56, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x820820;                   // -> wr_ulig_else_211.
      R0 = DM(56, I5);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(56, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x820820;                   // -> wr_ulig_else_212.
      R0 = DM(56, I5);
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x82081d;                   // -> wr_ulig_else_213.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_ulig_else_213.;
wr_ulig_else_213.:
      F0 = F0 - F14;
      DM(56, I5) = R0;
.GLOBAL wr_ulig_else_212.;
wr_ulig_else_212.:
.GLOBAL wr_ulig_else_211.;
wr_ulig_else_211.:
.GLOBAL wr_ulig_fi_210.;
wr_ulig_fi_210.:
      R0 = DM(56, I5);
      R1 = DM(30, I5);
      COMP(F0, F1);
      IF GE JUMP 0x820833;                   // -> wr_ulig_else_214.
      R0 = DM(56, I5);
      R1 = DM(66, I5);
      F0 = F0 * F1;
      DM(56, I5) = R0;
      JUMP 0x820843;                         // -> wr_ulig_fi_215.
.GLOBAL wr_ulig_else_214.;
wr_ulig_else_214.:
      R0 = DM(56, I5);
      R1 = DM(30, I5);
      F0 = F0 - F1;
      R1 = DM(67, I5);
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F1 + F0;
      DM(56, I5) = R0;
.GLOBAL wr_ulig_fi_215.;
wr_ulig_fi_215.:
      R0 = DM(81, I5);
      R0 = PASS R0;
      IF NE JUMP 0x820855;                   // -> wr_ulig_else_216.
      R0 = DM(56, I5);
      I12 = 0x820851;                        // return address - 1: wr_ulig_ret_217. - 1
      JUMP 0x821e0f;                         // -> wr_ulig_sub_o_sint.
.GLOBAL wr_ulig_ret_217.;
wr_ulig_ret_217.:
      DM(109, I5) = R0;
.GLOBAL wr_ulig_else_216.;
wr_ulig_else_216.:
      R0 = DM(81, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x82089a;                   // -> wr_ulig_else_218.
      R0 = DM(56, I5);
      R1 = 0x3e800000;                  // 0.25
      COMP(F0, F1);
      IF GE JUMP 0x820873;                   // -> wr_ulig_else_219.
      R0 = 0x40800000;                  // 4.0
      R1 = DM(56, I5);
      F0 = F0 * F1;
      DM(109, I5) = R0;
      JUMP 0x82089a;                         // -> wr_ulig_fi_220.
.GLOBAL wr_ulig_else_219.;
wr_ulig_else_219.:
      R0 = DM(56, I5);
      R1 = 0x3f400000;                  // 0.75
      COMP(F0, F1);
      IF GE JUMP 0x82088d;                   // -> wr_ulig_else_221.
      R0 = 0x40800000;                  // 4.0
      R1 = DM(56, I5);
      F0 = F0 * F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F1 - F0;
      DM(109, I5) = R0;
      JUMP 0x82089a;                         // -> wr_ulig_fi_222.
.GLOBAL wr_ulig_else_221.;
wr_ulig_else_221.:
      R0 = 0x40800000;                  // 4.0
      R1 = DM(56, I5);
      F0 = F0 * F1;
      R1 = 0x40800000;                  // 4.0
      F0 = F0 - F1;
      DM(109, I5) = R0;
.GLOBAL wr_ulig_fi_222.;
wr_ulig_fi_222.:
.GLOBAL wr_ulig_fi_220.;
wr_ulig_fi_220.:
.GLOBAL wr_ulig_else_218.;
wr_ulig_else_218.:
      R0 = DM(81, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x8208b0;                   // -> wr_ulig_else_223.
      R0 = 0x40000000;                  // 2.0
      R1 = DM(56, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(109, I5) = R0;
.GLOBAL wr_ulig_else_223.;
wr_ulig_else_223.:
      R0 = DM(81, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x8208d1;                   // -> wr_ulig_else_224.
      R0 = DM(56, I5);
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF GE JUMP 0x8208cb;                   // -> wr_ulig_else_225.
      R0 = 0x3f800000;                  // 1.0
      DM(109, I5) = R0;
      JUMP 0x8208d1;                         // -> wr_ulig_fi_226.
.GLOBAL wr_ulig_else_225.;
wr_ulig_else_225.:
      R0 = -0x40800000;                 // -1.0
      DM(109, I5) = R0;
.GLOBAL wr_ulig_fi_226.;
wr_ulig_fi_226.:
.GLOBAL wr_ulig_else_224.;
wr_ulig_else_224.:
      R0 = DM(6, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x820964;                   // -> wr_ulig_else_227.
      R0 = DM(81, I5);
      R0 = PASS R0;
      IF NE JUMP 0x82091b;                   // -> wr_ulig_else_228.
      R0 = DM(56, I5);
      R1 = 0x3e800000;                  // 0.25
      COMP(F0, F1);
      IF GE JUMP 0x8208f4;                   // -> wr_ulig_else_229.
      R0 = 0x40800000;                  // 4.0
      R1 = DM(56, I5);
      F0 = F0 * F1;
      DM(110, I5) = R0;
      JUMP 0x82091b;                         // -> wr_ulig_fi_230.
.GLOBAL wr_ulig_else_229.;
wr_ulig_else_229.:
      R0 = DM(56, I5);
      R1 = 0x3f400000;                  // 0.75
      COMP(F0, F1);
      IF GE JUMP 0x82090e;                   // -> wr_ulig_else_231.
      R0 = 0x40800000;                  // 4.0
      R1 = DM(56, I5);
      F0 = F0 * F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F1 - F0;
      DM(110, I5) = R0;
      JUMP 0x82091b;                         // -> wr_ulig_fi_232.
.GLOBAL wr_ulig_else_231.;
wr_ulig_else_231.:
      R0 = 0x40800000;                  // 4.0
      R1 = DM(56, I5);
      F0 = F0 * F1;
      R1 = 0x40800000;                  // 4.0
      F0 = F0 - F1;
      DM(110, I5) = R0;
.GLOBAL wr_ulig_fi_232.;
wr_ulig_fi_232.:
.GLOBAL wr_ulig_fi_230.;
wr_ulig_fi_230.:
.GLOBAL wr_ulig_else_228.;
wr_ulig_else_228.:
      R0 = DM(81, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x820931;                   // -> wr_ulig_else_233.
      R0 = 0x40000000;                  // 2.0
      R1 = DM(56, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(110, I5) = R0;
.GLOBAL wr_ulig_else_233.;
wr_ulig_else_233.:
      R0 = DM(81, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x820952;                   // -> wr_ulig_else_234.
      R0 = DM(56, I5);
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF GE JUMP 0x82094c;                   // -> wr_ulig_else_235.
      R0 = 0x3f800000;                  // 1.0
      DM(110, I5) = R0;
      JUMP 0x820952;                         // -> wr_ulig_fi_236.
.GLOBAL wr_ulig_else_235.;
wr_ulig_else_235.:
      R0 = -0x40800000;                 // -1.0
      DM(110, I5) = R0;
.GLOBAL wr_ulig_fi_236.;
wr_ulig_fi_236.:
.GLOBAL wr_ulig_else_234.;
wr_ulig_else_234.:
      R0 = DM(110, I5);
      R1 = DM(109, I5);
      F0 = F0 - F1;
      R1 = DM(6, I5);
      F0 = F0 * F1;
      R1 = DM(109, I5);
      F0 = F1 + F0;
      DM(109, I5) = R0;
.GLOBAL wr_ulig_else_227.;
wr_ulig_else_227.:
      R0 = DM(109, I5);
      DM(0, I0) = R0;
      R13 = DM(85, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(85, I5) = R13;
      R13 = DM(121, I5);
      R13 = R12 + R13;
      DM(121, I5) = R13;
      R9 = DM(16, I5);
      R12 = 0x1;
      R9 = R9 + R12;
      DM(16, I5) = R9;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x820749;                   // -> wr_ulig_loop_197.
      I12 = DM(-62, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_slope.;
wr_ulig_rt_l_slope.:
      DM(-61, I5) = I12;                // the return address, in its own word
      R0 = DM(116, I5);
      R1 = 0x41600000;                  // 14.0
      F0 = F0 * F1;
      I12 = 0x82099c;                        // return address - 1: wr_ulig_ret_237. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_237.;
wr_ulig_ret_237.:
      R1 = 0x3a03126f;                  // 0.0005000000237487257
      F0 = F1 * F0;
      DM(115, I5) = R0;
      R1 = 0x3727c5ac;                  // 9.999999747378752e-06
      COMP(F0, F1);
      IF GT JUMP 0x8209b2;                   // -> wr_ulig_else_238.
      R0 = 0x3727c5ac;                  // 9.999999747378752e-06
      DM(115, I5) = R0;
.GLOBAL wr_ulig_else_238.;
wr_ulig_else_238.:
      R0 = DM(115, I5);
      I12 = 0x8209ba;                        // return address - 1: wr_ulig_ret_239. - 1
      JUMP 0x821e8a;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_239.;
wr_ulig_ret_239.:
      R1 = -0x48513cc2;                 // -2.0833333110203966e-05
      F0 = F1 * F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x8209c9;                        // return address - 1: wr_ulig_ret_240. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_240.;
wr_ulig_ret_240.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(27, I5) = R0;
      R0 = DM(117, I5);
      R1 = 0x41600000;                  // 14.0
      F0 = F0 * F1;
      I12 = 0x8209dd;                        // return address - 1: wr_ulig_ret_241. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_241.;
wr_ulig_ret_241.:
      R1 = 0x3a03126f;                  // 0.0005000000237487257
      F0 = F1 * F0;
      DM(115, I5) = R0;
      R1 = 0x3727c5ac;                  // 9.999999747378752e-06
      COMP(F0, F1);
      IF GT JUMP 0x8209f3;                   // -> wr_ulig_else_242.
      R0 = 0x3727c5ac;                  // 9.999999747378752e-06
      DM(115, I5) = R0;
.GLOBAL wr_ulig_else_242.;
wr_ulig_else_242.:
      R0 = DM(115, I5);
      I12 = 0x8209fb;                        // return address - 1: wr_ulig_ret_243. - 1
      JUMP 0x821e8a;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_243.;
wr_ulig_ret_243.:
      R1 = -0x48513cc2;                 // -2.0833333110203966e-05
      F0 = F1 * F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x820a0a;                        // return address - 1: wr_ulig_ret_244. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_244.;
wr_ulig_ret_244.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(21, I5) = R0;
      R0 = -0x6efffc98;
      DM(85, I5) = R0;
      R0 = DM(119, I5);
      DM(121, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(16, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_245.;
wr_ulig_loop_245.:
      R12 = DM(85, I5);
      I4 = R12;
      R12 = DM(121, I5);
      I0 = R12;
      R0 = 0x3f800000;                  // 1.0
      DM(80, I5) = R0;
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x820a4e;                   // -> wr_ulig_else_246.
      R0 = DM(32, I4);
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x40800000;                  // 4.0
      F0 = F0 * F1;
      I12 = 0x820a4a;                        // return address - 1: wr_ulig_ret_247. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_247.;
wr_ulig_ret_247.:
      DM(80, I5) = R0;
.GLOBAL wr_ulig_else_246.;
wr_ulig_else_246.:
      R0 = DM(106, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x820b3f;                   // -> wr_ulig_else_248.
      R0 = DM(-31, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x820a64;                   // -> wr_ulig_else_249.
      R0 = DM(0, I4);
      DM(8, I5) = R0;
      JUMP 0x820a68;                         // -> wr_ulig_fi_250.
.GLOBAL wr_ulig_else_249.;
wr_ulig_else_249.:
      R0 = DM(6, I2);
      DM(8, I5) = R0;
.GLOBAL wr_ulig_fi_250.;
wr_ulig_fi_250.:
      R0 = DM(8, I5);
      DM(75, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(1, I5) = R0;
      R0 = DM(75, I5);
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF LE JUMP 0x820a87;                   // -> wr_ulig_else_251.
      R0 = DM(3, I3);
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF GT JUMP 0x820a87;                   // -> wr_ulig_else_252.
      R0 = 0x1;
      DM(1, I5) = R0;
.GLOBAL wr_ulig_else_252.;
wr_ulig_else_252.:
.GLOBAL wr_ulig_else_251.;
wr_ulig_else_251.:
      R0 = DM(75, I5);
      DM(3, I3) = R0;
      R0 = DM(1, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x820a99;                   // -> wr_ulig_else_253.
      R0 = 0x1;
      DM(2, I3) = R0;
      JUMP 0x820aab;                         // -> wr_ulig_fi_254.
.GLOBAL wr_ulig_else_253.;
wr_ulig_else_253.:
      R0 = DM(-31, I5);
      R0 = PASS R0;
      IF NE JUMP 0x820aab;                   // -> wr_ulig_else_255.
      R0 = DM(64, I4);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x820aab;                   // -> wr_ulig_else_256.
      R0 = 0x1;
      DM(2, I3) = R0;
.GLOBAL wr_ulig_else_256.;
wr_ulig_else_256.:
.GLOBAL wr_ulig_else_255.;
wr_ulig_else_255.:
.GLOBAL wr_ulig_fi_254.;
wr_ulig_fi_254.:
      R0 = DM(2, I3);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x820af6;                   // -> wr_ulig_else_257.
      R0 = DM(27, I5);
      R1 = DM(80, I5);
      F0 = F0 * F1;
      DM(23, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x820ac6;                   // -> wr_ulig_else_258.
      R0 = R0 - R0;                     // 0.0
      DM(23, I5) = R0;
      JUMP 0x820ad4;                         // -> wr_ulig_fi_259.
.GLOBAL wr_ulig_else_258.;
wr_ulig_else_258.:
      R0 = DM(23, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x820ad4;                   // -> wr_ulig_else_260.
      R0 = 0x3f800000;                  // 1.0
      DM(23, I5) = R0;
.GLOBAL wr_ulig_else_260.;
wr_ulig_else_260.:
.GLOBAL wr_ulig_fi_259.;
wr_ulig_fi_259.:
      R0 = 0x3fa00000;                  // 1.25
      R1 = DM(1, I3);
      F0 = F0 - F1;
      R1 = DM(23, I5);
      F0 = F0 * F1;
      R1 = DM(1, I3);
      F0 = F1 + F0;
      DM(1, I3) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x820af3;                   // -> wr_ulig_else_261.
      R0 = 0x3f800000;                  // 1.0
      DM(1, I3) = R0;
      R0 = 0x2;
      DM(2, I3) = R0;
.GLOBAL wr_ulig_else_261.;
wr_ulig_else_261.:
      JUMP 0x820b0a;                         // -> wr_ulig_fi_262.
.GLOBAL wr_ulig_else_257.;
wr_ulig_else_257.:
      R0 = DM(2, I3);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x820b0a;                   // -> wr_ulig_else_263.
      R0 = DM(8, I5);
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF GT JUMP 0x820b0a;                   // -> wr_ulig_else_264.
      R0 = R0 - R0;                     // 0
      DM(2, I3) = R0;
.GLOBAL wr_ulig_else_264.;
wr_ulig_else_264.:
.GLOBAL wr_ulig_else_263.;
wr_ulig_else_263.:
.GLOBAL wr_ulig_fi_262.;
wr_ulig_fi_262.:
      R0 = DM(2, I3);
      R0 = PASS R0;
      IF NE JUMP 0x820b3c;                   // -> wr_ulig_else_265.
      R0 = DM(21, I5);
      R1 = DM(80, I5);
      F0 = F0 * F1;
      DM(23, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x820b23;                   // -> wr_ulig_else_266.
      R0 = R0 - R0;                     // 0.0
      DM(23, I5) = R0;
      JUMP 0x820b31;                         // -> wr_ulig_fi_267.
.GLOBAL wr_ulig_else_266.;
wr_ulig_else_266.:
      R0 = DM(23, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x820b31;                   // -> wr_ulig_else_268.
      R0 = 0x3f800000;                  // 1.0
      DM(23, I5) = R0;
.GLOBAL wr_ulig_else_268.;
wr_ulig_else_268.:
.GLOBAL wr_ulig_fi_267.;
wr_ulig_fi_267.:
      R0 = DM(1, I3);
      R1 = DM(23, I5);
      F0 = F0 * F1;
      R1 = DM(1, I3);
      F0 = F1 - F0;
      DM(1, I3) = R0;
.GLOBAL wr_ulig_else_265.;
wr_ulig_else_265.:
      JUMP 0x820b87;                         // -> wr_ulig_fi_269.
.GLOBAL wr_ulig_else_248.;
wr_ulig_else_248.:
      R0 = DM(0, I4);
      DM(73, I5) = R0;
      R1 = DM(1, I3);
      COMP(F0, F1);
      IF LE JUMP 0x820b55;                   // -> wr_ulig_else_270.
      R0 = DM(27, I5);
      R1 = DM(80, I5);
      F0 = F0 * F1;
      DM(23, I5) = R0;
      JUMP 0x820b5d;                         // -> wr_ulig_fi_271.
.GLOBAL wr_ulig_else_270.;
wr_ulig_else_270.:
      R0 = DM(21, I5);
      R1 = DM(80, I5);
      F0 = F0 * F1;
      DM(23, I5) = R0;
.GLOBAL wr_ulig_fi_271.;
wr_ulig_fi_271.:
      R0 = DM(23, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x820b6a;                   // -> wr_ulig_else_272.
      R0 = R0 - R0;                     // 0.0
      DM(23, I5) = R0;
      JUMP 0x820b78;                         // -> wr_ulig_fi_273.
.GLOBAL wr_ulig_else_272.;
wr_ulig_else_272.:
      R0 = DM(23, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x820b78;                   // -> wr_ulig_else_274.
      R0 = 0x3f800000;                  // 1.0
      DM(23, I5) = R0;
.GLOBAL wr_ulig_else_274.;
wr_ulig_else_274.:
.GLOBAL wr_ulig_fi_273.;
wr_ulig_fi_273.:
      R0 = DM(73, I5);
      R1 = DM(1, I3);
      F0 = F0 - F1;
      R1 = DM(23, I5);
      F0 = F0 * F1;
      R1 = DM(1, I3);
      F0 = F1 + F0;
      DM(1, I3) = R0;
.GLOBAL wr_ulig_fi_269.;
wr_ulig_fi_269.:
      R0 = DM(1, I3);
      DM(0, I0) = R0;
      R13 = DM(85, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(85, I5) = R13;
      R13 = DM(121, I5);
      R13 = R12 + R13;
      DM(121, I5) = R13;
      R9 = DM(16, I5);
      R12 = 0x1;
      R9 = R9 + R12;
      DM(16, I5) = R9;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x820a25;                   // -> wr_ulig_loop_245.
      I12 = DM(-61, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_cycle.;
wr_ulig_rt_l_cycle.:
      DM(-60, I5) = I12;                // the return address, in its own word
      R0 = DM(116, I5);
      R1 = 0x41880000;                  // 17.0
      F0 = F0 * F1;
      I12 = 0x820bbe;                        // return address - 1: wr_ulig_ret_275. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_275.;
wr_ulig_ret_275.:
      R1 = 0x3ca3d70a;                  // 0.019999999552965164
      F0 = F1 * F0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-18, I5) = R0;
      R0 = DM(117, I5);
      DM(30, I5) = R0;
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      COMP(F0, F1);
      IF GE JUMP 0x820bde;                   // -> wr_ulig_else_276.
      R0 = 0x3c23d70a;                  // 0.009999999776482582
      DM(30, I5) = R0;
      JUMP 0x820bec;                         // -> wr_ulig_fi_277.
.GLOBAL wr_ulig_else_276.;
wr_ulig_else_276.:
      R0 = DM(30, I5);
      R1 = 0x3f7d70a4;                  // 0.9900000095367432
      COMP(F0, F1);
      IF LE JUMP 0x820bec;                   // -> wr_ulig_else_278.
      R0 = 0x3f7d70a4;                  // 0.9900000095367432
      DM(30, I5) = R0;
.GLOBAL wr_ulig_else_278.;
wr_ulig_else_278.:
.GLOBAL wr_ulig_fi_277.;
wr_ulig_fi_277.:
      R0 = DM(30, I5);
      I12 = 0x820bf3;                        // return address - 1: wr_ulig_ret_279. - 1
      JUMP 0x821e8a;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_279.;
wr_ulig_ret_279.:
      DM(66, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(30, I5);
      F0 = F0 - F1;
      I12 = 0x820c02;                        // return address - 1: wr_ulig_ret_280. - 1
      JUMP 0x821e8a;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_280.;
wr_ulig_ret_280.:
      DM(67, I5) = R0;
      R0 = -0x6efffc98;
      DM(85, I5) = R0;
      R0 = DM(119, I5);
      DM(121, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(16, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_281.;
wr_ulig_loop_281.:
      R12 = DM(85, I5);
      I4 = R12;
      R12 = DM(121, I5);
      I0 = R12;
      R0 = DM(-31, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x820c3e;                   // -> wr_ulig_else_282.
      R0 = DM(0, I4);
      R1 = 0x40a00000;                  // 5.0
      F0 = F0 * F1;
      I12 = 0x820c34;                        // return address - 1: wr_ulig_ret_283. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_283.;
wr_ulig_ret_283.:
      R1 = DM(-18, I5);
      F0 = F1 * F0;
      DM(15, I5) = R0;
      JUMP 0x820c42;                         // -> wr_ulig_fi_284.
.GLOBAL wr_ulig_else_282.;
wr_ulig_else_282.:
      R0 = DM(-18, I5);
      DM(15, I5) = R0;
.GLOBAL wr_ulig_fi_284.;
wr_ulig_fi_284.:
      R0 = DM(0, I3);
      R1 = DM(15, I5);
      F0 = F0 + F1;
      DM(0, I3) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x820c73;                   // -> wr_ulig_else_285.
      R0 = DM(0, I3);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(0, I3) = R0;
      COMP(F0, F1);
      IF LT JUMP 0x820c70;                   // -> wr_ulig_else_286.
      R0 = DM(0, I3);
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x820c6d;                   // -> wr_ulig_else_287.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_ulig_else_287.;
wr_ulig_else_287.:
      F0 = F0 - F14;
      DM(0, I3) = R0;
.GLOBAL wr_ulig_else_286.;
wr_ulig_else_286.:
      JUMP 0x820c9b;                         // -> wr_ulig_fi_288.
.GLOBAL wr_ulig_else_285.;
wr_ulig_else_285.:
      R0 = DM(0, I3);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x820c9b;                   // -> wr_ulig_else_289.
      R0 = DM(0, I3);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(0, I3) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x820c9b;                   // -> wr_ulig_else_290.
      R0 = DM(0, I3);
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x820c98;                   // -> wr_ulig_else_291.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_ulig_else_291.;
wr_ulig_else_291.:
      F0 = F0 - F14;
      DM(0, I3) = R0;
.GLOBAL wr_ulig_else_290.;
wr_ulig_else_290.:
.GLOBAL wr_ulig_else_289.;
wr_ulig_else_289.:
.GLOBAL wr_ulig_fi_288.;
wr_ulig_fi_288.:
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x820cca;                   // -> wr_ulig_else_292.
      R0 = DM(32, I4);
      DM(75, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(1, I5) = R0;
      R0 = DM(75, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x820cbc;                   // -> wr_ulig_else_293.
      R0 = DM(4, I3);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP 0x820cbc;                   // -> wr_ulig_else_294.
      R0 = 0x1;
      DM(1, I5) = R0;
.GLOBAL wr_ulig_else_294.;
wr_ulig_else_294.:
.GLOBAL wr_ulig_else_293.;
wr_ulig_else_293.:
      R0 = DM(75, I5);
      DM(4, I3) = R0;
      R0 = DM(1, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x820cca;                   // -> wr_ulig_else_295.
      R0 = R0 - R0;                     // 0.0
      DM(0, I3) = R0;
.GLOBAL wr_ulig_else_295.;
wr_ulig_else_295.:
.GLOBAL wr_ulig_else_292.;
wr_ulig_else_292.:
      R0 = DM(0, I3);
      R1 = DM(30, I5);
      COMP(F0, F1);
      IF GE JUMP 0x820cde;                   // -> wr_ulig_else_296.
      R0 = DM(0, I3);
      R1 = DM(66, I5);
      F0 = F0 * F1;
      DM(109, I5) = R0;
      JUMP 0x820ceb;                         // -> wr_ulig_fi_297.
.GLOBAL wr_ulig_else_296.;
wr_ulig_else_296.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(0, I3);
      F0 = F0 - F1;
      R1 = DM(67, I5);
      F0 = F0 * F1;
      DM(109, I5) = R0;
.GLOBAL wr_ulig_fi_297.;
wr_ulig_fi_297.:
      R0 = DM(109, I5);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(0, I0) = R0;
      R13 = DM(85, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(85, I5) = R13;
      R13 = DM(121, I5);
      R13 = R12 + R13;
      DM(121, I5) = R13;
      R9 = DM(16, I5);
      R12 = 0x1;
      R9 = R9 + R12;
      DM(16, I5) = R9;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x820c19;                   // -> wr_ulig_loop_281.
      I12 = DM(-60, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_filt.;
wr_ulig_rt_l_filt.:
      DM(-59, I5) = I12;                // the return address, in its own word
      R0 = DM(116, I5);
      R1 = 0x41200000;                  // 10.0
      F0 = F0 * F1;
      I12 = 0x820d2b;                        // return address - 1: wr_ulig_ret_298. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_298.;
wr_ulig_ret_298.:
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
      R0 = DM(-18, I5);
      DM(2, I5) = R0;
      R1 = 0x41a00000;                  // 20.0
      COMP(F0, F1);
      IF GE JUMP 0x820d5d;                   // -> wr_ulig_else_299.
      R0 = 0x41a00000;                  // 20.0
      DM(2, I5) = R0;
      JUMP 0x820d6b;                         // -> wr_ulig_fi_300.
.GLOBAL wr_ulig_else_299.;
wr_ulig_else_299.:
      R0 = DM(2, I5);
      R1 = 0x468ca000;                  // 18000.0
      COMP(F0, F1);
      IF LE JUMP 0x820d6b;                   // -> wr_ulig_else_301.
      R0 = 0x468ca000;                  // 18000.0
      DM(2, I5) = R0;
.GLOBAL wr_ulig_else_301.;
wr_ulig_else_301.:
.GLOBAL wr_ulig_fi_300.;
wr_ulig_fi_300.:
      R0 = 0x40490fdb;                  // 3.1415927410125732
      R1 = DM(2, I5);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(105, I5) = R0;
      R1 = 0x3fc90fdb;                  // 1.5707963705062866
      F0 = F0 + F1;
      I12 = 0x820d81;                        // return address - 1: wr_ulig_ret_302. - 1
      JUMP 0x821ea9;                         // -> wr_ulig_sub_o_sinf.
.GLOBAL wr_ulig_ret_302.;
wr_ulig_ret_302.:
      DM(-16, I5) = R0;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      DM(100, I5) = R0;
      R1 = 0x33d6bf95;                  // 1.0000000116860974e-07
      COMP(F0, F1);
      IF GE JUMP 0x820da6;                   // -> wr_ulig_else_303.
      R0 = DM(-16, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x820da1;                   // -> wr_ulig_else_304.
      R0 = -0x4c29406b;                 // -1.0000000116860974e-07
      DM(-16, I5) = R0;
      JUMP 0x820da6;                         // -> wr_ulig_fi_305.
.GLOBAL wr_ulig_else_304.;
wr_ulig_else_304.:
      R0 = 0x33d6bf95;                  // 1.0000000116860974e-07
      DM(-16, I5) = R0;
.GLOBAL wr_ulig_fi_305.;
wr_ulig_fi_305.:
.GLOBAL wr_ulig_else_303.;
wr_ulig_else_303.:
      R0 = DM(105, I5);
      I12 = 0x820dae;                        // return address - 1: wr_ulig_ret_306. - 1
      JUMP 0x821ea9;                         // -> wr_ulig_sub_o_sinf.
.GLOBAL wr_ulig_ret_306.;
wr_ulig_ret_306.:
      R1 = DM(-16, I5);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x820dba;                        // return address - 1: wr_ulig_ret_307. - 1
      JUMP 0x821e8a;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_307.;
wr_ulig_ret_307.:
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
      I12 = 0x820dd7;                        // return address - 1: wr_ulig_ret_308. - 1
      JUMP 0x821e8a;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_308.;
wr_ulig_ret_308.:
      DM(-6, I5) = R0;
      R0 = -0x6efffc98;
      DM(85, I5) = R0;
      R0 = DM(119, I5);
      DM(121, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(16, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_309.;
wr_ulig_loop_309.:
      R12 = DM(85, I5);
      I4 = R12;
      R12 = DM(121, I5);
      I0 = R12;
      R0 = DM(7, I5);
      DM(8, I5) = R0;
      R0 = DM(-6, I5);
      DM(-4, I5) = R0;
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x820eb6;                   // -> wr_ulig_else_310.
      R0 = DM(16, I5);
      R1 = 0x3;
      R0 = R0 AND R1;
      IF NE JUMP 0x820eae;                   // -> wr_ulig_else_311.
      R0 = DM(32, I4);
      R1 = 0x40a00000;                  // 5.0
      F0 = F0 * F1;
      I12 = 0x820e18;                        // return address - 1: wr_ulig_ret_312. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_312.;
wr_ulig_ret_312.:
      R1 = DM(-18, I5);
      F0 = F1 * F0;
      DM(2, I5) = R0;
      R1 = 0x41a00000;                  // 20.0
      COMP(F0, F1);
      IF GE JUMP 0x820e2e;                   // -> wr_ulig_else_313.
      R0 = 0x41a00000;                  // 20.0
      DM(2, I5) = R0;
      JUMP 0x820e3c;                         // -> wr_ulig_fi_314.
.GLOBAL wr_ulig_else_313.;
wr_ulig_else_313.:
      R0 = DM(2, I5);
      R1 = 0x468ca000;                  // 18000.0
      COMP(F0, F1);
      IF LE JUMP 0x820e3c;                   // -> wr_ulig_else_315.
      R0 = 0x468ca000;                  // 18000.0
      DM(2, I5) = R0;
.GLOBAL wr_ulig_else_315.;
wr_ulig_else_315.:
.GLOBAL wr_ulig_fi_314.;
wr_ulig_fi_314.:
      R0 = 0x40490fdb;                  // 3.1415927410125732
      R1 = DM(2, I5);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(105, I5) = R0;
      R1 = 0x3fc90fdb;                  // 1.5707963705062866
      F0 = F0 + F1;
      I12 = 0x820e52;                        // return address - 1: wr_ulig_ret_316. - 1
      JUMP 0x821ea9;                         // -> wr_ulig_sub_o_sinf.
.GLOBAL wr_ulig_ret_316.;
wr_ulig_ret_316.:
      DM(-16, I5) = R0;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      DM(100, I5) = R0;
      R1 = 0x33d6bf95;                  // 1.0000000116860974e-07
      COMP(F0, F1);
      IF GE JUMP 0x820e77;                   // -> wr_ulig_else_317.
      R0 = DM(-16, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x820e72;                   // -> wr_ulig_else_318.
      R0 = -0x4c29406b;                 // -1.0000000116860974e-07
      DM(-16, I5) = R0;
      JUMP 0x820e77;                         // -> wr_ulig_fi_319.
.GLOBAL wr_ulig_else_318.;
wr_ulig_else_318.:
      R0 = 0x33d6bf95;                  // 1.0000000116860974e-07
      DM(-16, I5) = R0;
.GLOBAL wr_ulig_fi_319.;
wr_ulig_fi_319.:
.GLOBAL wr_ulig_else_317.;
wr_ulig_else_317.:
      R0 = DM(105, I5);
      I12 = 0x820e7f;                        // return address - 1: wr_ulig_ret_320. - 1
      JUMP 0x821ea9;                         // -> wr_ulig_sub_o_sinf.
.GLOBAL wr_ulig_ret_320.;
wr_ulig_ret_320.:
      R1 = DM(-16, I5);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x820e8b;                        // return address - 1: wr_ulig_ret_321. - 1
      JUMP 0x821e8a;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_321.;
wr_ulig_ret_321.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      DM(95, I5) = R0;
      DM(8, I3) = R0;
      R0 = DM(-34, I5);
      R1 = DM(8, I3);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(8, I3);
      R2 = DM(8, I3);
      F1 = F1 * F2;
      F0 = F0 + F1;
      I12 = 0x820eab;                        // return address - 1: wr_ulig_ret_322. - 1
      JUMP 0x821e8a;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_322.;
wr_ulig_ret_322.:
      DM(9, I3) = R0;
.GLOBAL wr_ulig_else_311.;
wr_ulig_else_311.:
      R0 = DM(8, I3);
      DM(8, I5) = R0;
      R0 = DM(9, I3);
      DM(-4, I5) = R0;
.GLOBAL wr_ulig_else_310.;
wr_ulig_else_310.:
      R0 = DM(-34, I5);
      R1 = DM(8, I5);
      F0 = F0 + F1;
      R1 = DM(5, I3);
      F0 = F0 * F1;
      R1 = DM(0, I4);
      F0 = F1 - F0;
      R1 = DM(6, I3);
      F0 = F0 - F1;
      R1 = DM(-4, I5);
      F0 = F0 * F1;
      DM(12, I5) = R0;
      R0 = DM(8, I5);
      R1 = DM(12, I5);
      F0 = F0 * F1;
      R1 = DM(5, I3);
      F0 = F0 + F1;
      DM(-22, I5) = R0;
      R0 = DM(8, I5);
      R1 = DM(12, I5);
      F0 = F0 * F1;
      R1 = DM(-22, I5);
      F0 = F0 + F1;
      DM(5, I3) = R0;
      R0 = DM(8, I5);
      R1 = DM(-22, I5);
      F0 = F0 * F1;
      R1 = DM(6, I3);
      F0 = F0 + F1;
      DM(34, I5) = R0;
      R0 = DM(8, I5);
      R1 = DM(-22, I5);
      F0 = F0 * F1;
      R1 = DM(34, I5);
      F0 = F0 + F1;
      DM(6, I3) = R0;
      R0 = DM(106, I5);
      R1 = 0x6;
      COMP(R0, R1);
      IF NE JUMP 0x820f03;                   // -> wr_ulig_else_323.
      R0 = DM(34, I5);
      DM(109, I5) = R0;
      JUMP 0x820f1c;                         // -> wr_ulig_fi_324.
.GLOBAL wr_ulig_else_323.;
wr_ulig_else_323.:
      R0 = DM(106, I5);
      R1 = 0x7;
      COMP(R0, R1);
      IF NE JUMP 0x820f17;                   // -> wr_ulig_else_325.
      R0 = DM(-22, I5);
      R1 = DM(-34, I5);
      F0 = F0 * F1;
      DM(109, I5) = R0;
      JUMP 0x820f1c;                         // -> wr_ulig_fi_326.
.GLOBAL wr_ulig_else_325.;
wr_ulig_else_325.:
      R0 = DM(12, I5);
      DM(109, I5) = R0;
.GLOBAL wr_ulig_fi_326.;
wr_ulig_fi_326.:
.GLOBAL wr_ulig_fi_324.;
wr_ulig_fi_324.:
      R0 = DM(109, I5);
      R1 = -0x3f000000;                 // -8.0
      COMP(F0, F1);
      IF LE JUMP 0x820f3b;                   // -> wr_ulig_else_327.
      R0 = DM(109, I5);
      R1 = 0x41000000;                  // 8.0
      COMP(F0, F1);
      IF LT JUMP 0x820f38;                   // -> wr_ulig_else_328.
      R0 = R0 - R0;                     // 0.0
      DM(5, I3) = R0;
      DM(6, I3) = R0;
      DM(109, I5) = R0;
.GLOBAL wr_ulig_else_328.;
wr_ulig_else_328.:
      JUMP 0x820f43;                         // -> wr_ulig_fi_329.
.GLOBAL wr_ulig_else_327.;
wr_ulig_else_327.:
      R0 = R0 - R0;                     // 0.0
      DM(5, I3) = R0;
      DM(6, I3) = R0;
      DM(109, I5) = R0;
.GLOBAL wr_ulig_fi_329.;
wr_ulig_fi_329.:
      R0 = DM(109, I5);
      DM(0, I0) = R0;
      R13 = DM(85, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(85, I5) = R13;
      R13 = DM(121, I5);
      R13 = R12 + R13;
      DM(121, I5) = R13;
      R9 = DM(16, I5);
      R12 = 0x1;
      R9 = R9 + R12;
      DM(16, I5) = R9;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x820ded;                   // -> wr_ulig_loop_309.
      I12 = DM(-59, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_arith.;
wr_ulig_rt_l_arith.:
      DM(-58, I5) = I12;                // the return address, in its own word
      R0 = DM(116, I5);
      R1 = 0x3ffe0000;                  // 1.984375
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(48, I5) = R0;
      R0 = DM(117, I5);
      R1 = 0x3ffe0000;                  // 1.984375
      F0 = F0 * F1;
      DM(10, I5) = R0;
      R0 = -0x6efffc98;
      DM(85, I5) = R0;
      R0 = DM(119, I5);
      DM(121, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(16, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_330.;
wr_ulig_loop_330.:
      R12 = DM(85, I5);
      I4 = R12;
      R12 = DM(121, I5);
      I0 = R12;
      R0 = DM(106, I5);
      R1 = 0x9;
      COMP(R0, R1);
      IF NE JUMP 0x820fbf;                   // -> wr_ulig_else_331.
      R0 = DM(0, I4);
      R1 = DM(32, I4);
      F0 = F0 + F1;
      R1 = DM(48, I5);
      F0 = F0 + F1;
      R1 = DM(10, I5);
      F0 = F0 * F1;
      DM(0, I0) = R0;
      JUMP 0x821009;                         // -> wr_ulig_fi_332.
.GLOBAL wr_ulig_else_331.;
wr_ulig_else_331.:
      R0 = DM(106, I5);
      R1 = 0xa;
      COMP(R0, R1);
      IF NE JUMP 0x820ff0;                   // -> wr_ulig_else_333.
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x820fd9;                   // -> wr_ulig_else_334.
      R0 = DM(32, I4);
      R1 = DM(48, I5);
      F0 = F0 + F1;
      DM(109, I5) = R0;
      JUMP 0x820fe2;                         // -> wr_ulig_fi_335.
.GLOBAL wr_ulig_else_334.;
wr_ulig_else_334.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(48, I5);
      F0 = F0 + F1;
      DM(109, I5) = R0;
.GLOBAL wr_ulig_fi_335.;
wr_ulig_fi_335.:
      R0 = DM(0, I4);
      R1 = DM(109, I5);
      F0 = F0 * F1;
      R1 = DM(10, I5);
      F0 = F0 * F1;
      DM(0, I0) = R0;
      JUMP 0x821009;                         // -> wr_ulig_fi_336.
.GLOBAL wr_ulig_else_333.;
wr_ulig_else_333.:
      R0 = DM(0, I4);
      DM(109, I5) = R0;
      R0 = DM(32, I4);
      R1 = DM(109, I5);
      F0 = F0 - F1;
      R1 = DM(116, I5);
      F0 = F0 * F1;
      R1 = DM(109, I5);
      F0 = F1 + F0;
      R1 = DM(10, I5);
      F0 = F0 * F1;
      DM(0, I0) = R0;
.GLOBAL wr_ulig_fi_336.;
wr_ulig_fi_336.:
.GLOBAL wr_ulig_fi_332.;
wr_ulig_fi_332.:
      R13 = DM(85, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(85, I5) = R13;
      R13 = DM(121, I5);
      R13 = R12 + R13;
      DM(121, I5) = R13;
      R9 = DM(16, I5);
      R12 = 0x1;
      R9 = R9 + R12;
      DM(16, I5) = R9;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x820f9c;                   // -> wr_ulig_loop_330.
      I12 = DM(-58, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_fold.;
wr_ulig_rt_l_fold.:
      DM(-57, I5) = I12;                // the return address, in its own word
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
      DM(48, I5) = R0;
      R0 = -0x6efffc98;
      DM(85, I5) = R0;
      R0 = DM(119, I5);
      DM(121, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(16, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_337.;
wr_ulig_loop_337.:
      R12 = DM(85, I5);
      I4 = R12;
      R12 = DM(121, I5);
      I0 = R12;
      R0 = DM(0, I4);
      R1 = DM(0, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(32, I4);
      F1 = F1 + F2;
      F0 = F0 * F1;
      R1 = DM(48, I5);
      F0 = F0 + F1;
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 * F1;
      I12 = 0x821080;                        // return address - 1: wr_ulig_ret_338. - 1
      JUMP 0x821e0f;                         // -> wr_ulig_sub_o_sint.
.GLOBAL wr_ulig_ret_338.;
wr_ulig_ret_338.:
      DM(0, I0) = R0;
      R13 = DM(85, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(85, I5) = R13;
      R13 = DM(121, I5);
      R13 = R12 + R13;
      DM(121, I5) = R13;
      R9 = DM(16, I5);
      R12 = 0x1;
      R9 = R9 + R12;
      DM(16, I5) = R9;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x82105e;                   // -> wr_ulig_loop_337.
      I12 = DM(-57, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_logic.;
wr_ulig_rt_l_logic.:
      DM(-56, I5) = I12;                // the return address, in its own word
      R0 = DM(117, I5);
      R1 = 0x3ffe0000;                  // 1.984375
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(96, I5) = R0;
      R0 = -0x6efffc98;
      DM(85, I5) = R0;
      R0 = DM(119, I5);
      DM(121, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(16, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_339.;
wr_ulig_loop_339.:
      R12 = DM(85, I5);
      I4 = R12;
      R12 = DM(121, I5);
      I0 = R12;
      R0 = R0 - R0;                     // 0
      DM(59, I5) = R0;
      R0 = DM(106, I5);
      R1 = 0xf;
      COMP(R0, R1);
      IF NE JUMP 0x8210f4;                   // -> wr_ulig_else_340.
      R0 = DM(0, I4);
      R1 = DM(32, I4);
      R2 = DM(96, I5);
      F1 = F1 + F2;
      COMP(F0, F1);
      IF LE JUMP 0x8210f1;                   // -> wr_ulig_else_341.
      R0 = 0x1;
      DM(59, I5) = R0;
.GLOBAL wr_ulig_else_341.;
wr_ulig_else_341.:
      JUMP 0x8211a5;                         // -> wr_ulig_fi_342.
.GLOBAL wr_ulig_else_340.;
wr_ulig_else_340.:
      R0 = DM(106, I5);
      R1 = 0x12;
      COMP(R0, R1);
      IF NE JUMP 0x821132;                   // -> wr_ulig_else_343.
      R0 = R0 - R0;                     // 0
      DM(93, I5) = R0;
      R0 = DM(0, I4);
      R1 = DM(96, I5);
      COMP(F0, F1);
      IF LE JUMP 0x82110f;                   // -> wr_ulig_else_344.
      R0 = 0x1;
      DM(93, I5) = R0;
.GLOBAL wr_ulig_else_344.;
wr_ulig_else_344.:
      R0 = R0 - R0;                     // 0
      DM(94, I5) = R0;
      R0 = DM(32, I4);
      R1 = DM(96, I5);
      COMP(F0, F1);
      IF LE JUMP 0x821121;                   // -> wr_ulig_else_345.
      R0 = 0x1;
      DM(94, I5) = R0;
.GLOBAL wr_ulig_else_345.;
wr_ulig_else_345.:
      R0 = DM(93, I5);
      R1 = DM(94, I5);
      COMP(R0, R1);
      IF EQ JUMP 0x82112f;                   // -> wr_ulig_else_346.
      R0 = 0x1;
      DM(59, I5) = R0;
.GLOBAL wr_ulig_else_346.;
wr_ulig_else_346.:
      JUMP 0x8211a5;                         // -> wr_ulig_fi_347.
.GLOBAL wr_ulig_else_343.;
wr_ulig_else_343.:
      R0 = DM(0, I4);
      DM(75, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(1, I5) = R0;
      R0 = DM(75, I5);
      R1 = DM(96, I5);
      COMP(F0, F1);
      IF LE JUMP 0x821151;                   // -> wr_ulig_else_348.
      R0 = DM(3, I3);
      R1 = DM(96, I5);
      COMP(F0, F1);
      IF GT JUMP 0x821151;                   // -> wr_ulig_else_349.
      R0 = 0x1;
      DM(1, I5) = R0;
.GLOBAL wr_ulig_else_349.;
wr_ulig_else_349.:
.GLOBAL wr_ulig_else_348.;
wr_ulig_else_348.:
      R0 = DM(75, I5);
      DM(3, I3) = R0;
      R0 = DM(1, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x821166;                   // -> wr_ulig_else_350.
      R0 = DM(2, I3);
      R1 = 0x1;
      R2 = R0 AND R1;
      R0 = R0 OR R1;
      R0 = R0 - R2;
      DM(2, I3) = R0;
.GLOBAL wr_ulig_else_350.;
wr_ulig_else_350.:
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x821199;                   // -> wr_ulig_else_351.
      R0 = DM(32, I4);
      DM(75, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(1, I5) = R0;
      R0 = DM(75, I5);
      R1 = DM(96, I5);
      COMP(F0, F1);
      IF LE JUMP 0x82118b;                   // -> wr_ulig_else_352.
      R0 = DM(4, I3);
      R1 = DM(96, I5);
      COMP(F0, F1);
      IF GT JUMP 0x82118b;                   // -> wr_ulig_else_353.
      R0 = 0x1;
      DM(1, I5) = R0;
.GLOBAL wr_ulig_else_353.;
wr_ulig_else_353.:
.GLOBAL wr_ulig_else_352.;
wr_ulig_else_352.:
      R0 = DM(75, I5);
      DM(4, I3) = R0;
      R0 = DM(1, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x821199;                   // -> wr_ulig_else_354.
      R0 = R0 - R0;                     // 0
      DM(2, I3) = R0;
.GLOBAL wr_ulig_else_354.;
wr_ulig_else_354.:
.GLOBAL wr_ulig_else_351.;
wr_ulig_else_351.:
      R0 = DM(2, I3);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x8211a5;                   // -> wr_ulig_else_355.
      R0 = 0x1;
      DM(59, I5) = R0;
.GLOBAL wr_ulig_else_355.;
wr_ulig_else_355.:
.GLOBAL wr_ulig_fi_347.;
wr_ulig_fi_347.:
.GLOBAL wr_ulig_fi_342.;
wr_ulig_fi_342.:
      R0 = DM(59, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x8211b3;                   // -> wr_ulig_else_356.
      R0 = DM(116, I5);
      DM(0, I0) = R0;
      JUMP 0x8211bc;                         // -> wr_ulig_fi_357.
.GLOBAL wr_ulig_else_356.;
wr_ulig_else_356.:
      R0 = DM(116, I5);
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      DM(0, I0) = R0;
.GLOBAL wr_ulig_fi_357.;
wr_ulig_fi_357.:
      R13 = DM(85, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(85, I5) = R13;
      R13 = DM(121, I5);
      R13 = R12 + R13;
      DM(121, I5) = R13;
      R9 = DM(16, I5);
      R12 = 0x1;
      R9 = R9 + R12;
      DM(16, I5) = R9;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x8210cb;                   // -> wr_ulig_loop_339.
      I12 = DM(-56, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_hold.;
wr_ulig_rt_l_hold.:
      DM(-55, I5) = I12;                // the return address, in its own word
      R0 = 0x3f800000;                  // 1.0
      DM(22, I5) = R0;
      R0 = DM(117, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x821235;                   // -> wr_ulig_else_358.
      R0 = DM(117, I5);
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      F0 = F0 * F1;
      R1 = 0x41600000;                  // 14.0
      F0 = F0 * F1;
      I12 = 0x821200;                        // return address - 1: wr_ulig_ret_359. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_359.;
wr_ulig_ret_359.:
      R1 = 0x3a03126f;                  // 0.0005000000237487257
      F0 = F1 * F0;
      DM(115, I5) = R0;
      R1 = 0x3727c5ac;                  // 9.999999747378752e-06
      COMP(F0, F1);
      IF GT JUMP 0x821216;                   // -> wr_ulig_else_360.
      R0 = 0x3727c5ac;                  // 9.999999747378752e-06
      DM(115, I5) = R0;
.GLOBAL wr_ulig_else_360.;
wr_ulig_else_360.:
      R0 = DM(115, I5);
      I12 = 0x82121e;                        // return address - 1: wr_ulig_ret_361. - 1
      JUMP 0x821e8a;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_361.;
wr_ulig_ret_361.:
      R1 = -0x48513cc2;                 // -2.0833333110203966e-05
      F0 = F1 * F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x82122d;                        // return address - 1: wr_ulig_ret_362. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_362.;
wr_ulig_ret_362.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(22, I5) = R0;
.GLOBAL wr_ulig_else_358.;
wr_ulig_else_358.:
      R0 = DM(116, I5);
      R1 = 0x41f00000;                  // 30.0
      F0 = F0 * F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F1 + F0;
      DM(37, I5) = R0;
      I12 = 0x821248;                        // return address - 1: wr_ulig_ret_363. - 1
      JUMP 0x821e8a;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_363.;
wr_ulig_ret_363.:
      DM(68, I5) = R0;
      R0 = -0x6efffc98;
      DM(85, I5) = R0;
      R0 = DM(119, I5);
      DM(121, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(16, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_364.;
wr_ulig_loop_364.:
      R12 = DM(85, I5);
      I4 = R12;
      R12 = DM(121, I5);
      I0 = R12;
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x821292;                   // -> wr_ulig_else_365.
      R0 = DM(32, I4);
      DM(75, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(1, I5) = R0;
      R0 = DM(75, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x82128a;                   // -> wr_ulig_else_366.
      R0 = DM(4, I3);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP 0x82128a;                   // -> wr_ulig_else_367.
      R0 = 0x1;
      DM(1, I5) = R0;
.GLOBAL wr_ulig_else_367.;
wr_ulig_else_367.:
.GLOBAL wr_ulig_else_366.;
wr_ulig_else_366.:
      R0 = DM(75, I5);
      DM(4, I3) = R0;
      JUMP 0x8212a1;                         // -> wr_ulig_fi_368.
.GLOBAL wr_ulig_else_365.;
wr_ulig_else_365.:
      R0 = R0 - R0;                     // 0
      DM(1, I5) = R0;
      R0 = DM(64, I4);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x8212a1;                   // -> wr_ulig_else_369.
      R0 = 0x1;
      DM(1, I5) = R0;
.GLOBAL wr_ulig_else_369.;
wr_ulig_else_369.:
.GLOBAL wr_ulig_fi_368.;
wr_ulig_fi_368.:
      R0 = DM(1, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x8212e8;                   // -> wr_ulig_else_370.
      R0 = DM(0, I4);
      DM(58, I5) = R0;
      R0 = DM(116, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x8212e4;                   // -> wr_ulig_else_371.
      R0 = DM(58, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(37, I5);
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x8212d0;                   // -> wr_ulig_else_372.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_ulig_else_372.;
wr_ulig_else_372.:
      DM(99, I5) = R14;
      R0 = DM(99, I5);
      R1 = DM(68, I5);
      F0 = F0 * F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(58, I5) = R0;
.GLOBAL wr_ulig_else_371.;
wr_ulig_else_371.:
      R0 = DM(58, I5);
      DM(7, I3) = R0;
.GLOBAL wr_ulig_else_370.;
wr_ulig_else_370.:
      R0 = DM(7, I3);
      R1 = DM(1, I3);
      F0 = F0 - F1;
      R1 = DM(22, I5);
      F0 = F0 * F1;
      R1 = DM(1, I3);
      F0 = F1 + F0;
      DM(1, I3) = R0;
      DM(0, I0) = R0;
      R13 = DM(85, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(85, I5) = R13;
      R13 = DM(121, I5);
      R13 = R12 + R13;
      DM(121, I5) = R13;
      R9 = DM(16, I5);
      R12 = 0x1;
      R9 = R9 + R12;
      DM(16, I5) = R9;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x82125f;                   // -> wr_ulig_loop_364.
      I12 = DM(-55, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_modes.;
wr_ulig_rt_l_modes.:
      DM(-54, I5) = I12;                // the return address, in its own word
      R0 = R0 - R0;                     // 0.0
      DM(55, I5) = R0;
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82132d;                   // -> wr_ulig_else_373.
      R0 = DM(186, I5);
      DM(55, I5) = R0;
.GLOBAL wr_ulig_else_373.;
wr_ulig_else_373.:
      R0 = DM(55, I5);
      I12 = 0x821334;                        // return address - 1: wr_ulig_ret_374. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_374.;
wr_ulig_ret_374.:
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
      I12 = 0x821350;                        // return address - 1: wr_ulig_ret_375. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_375.;
wr_ulig_ret_375.:
      R1 = 0x3b03126f;                  // 0.0020000000949949026
      F0 = F1 * F0;
      DM(-33, I5) = R0;
      R0 = DM(106, I5);
      R1 = 0x1a;
      COMP(R0, R1);
      IF NE JUMP 0x821437;                   // -> wr_ulig_else_376.
      R0 = 0x3f800000;                  // 1.0
      DM(24, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(26, I5) = R0;
      DM(25, I5) = R0;
      I12 = 0x821370;                        // return address - 1: wr_ulig_rret_377. - 1
      JUMP 0x821ced;                         // -> wr_ulig_rt_l_mode.
.GLOBAL wr_ulig_rret_377.;
wr_ulig_rret_377.:
      R0 = DM(40, I5);
      DM(282, I5) = R0;
      R0 = DM(41, I5);
      DM(283, I5) = R0;
      R0 = DM(42, I5);
      DM(284, I5) = R0;
      R0 = 0x3fcc0831;                  // 1.593999981880188
      DM(24, I5) = R0;
      R0 = 0x3f2c32e6;                  // 0.6726516485214233
      DM(26, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(25, I5) = R0;
      I12 = 0x821394;                        // return address - 1: wr_ulig_rret_378. - 1
      JUMP 0x821ced;                         // -> wr_ulig_rt_l_mode.
.GLOBAL wr_ulig_rret_378.;
wr_ulig_rret_378.:
      R0 = DM(40, I5);
      DM(285, I5) = R0;
      R0 = DM(41, I5);
      DM(286, I5) = R0;
      R0 = DM(42, I5);
      DM(287, I5) = R0;
      R0 = 0x4008b439;                  // 2.135999917984009
      DM(24, I5) = R0;
      R0 = 0x3f8c2611;                  // 1.0949116945266724
      DM(26, I5) = R0;
      R0 = 0x3fcae00d;                  // 1.5849624872207642
      DM(25, I5) = R0;
      I12 = 0x8213b8;                        // return address - 1: wr_ulig_rret_379. - 1
      JUMP 0x821ced;                         // -> wr_ulig_rt_l_mode.
.GLOBAL wr_ulig_rret_379.;
wr_ulig_rret_379.:
      R0 = DM(40, I5);
      DM(288, I5) = R0;
      R0 = DM(41, I5);
      DM(289, I5) = R0;
      R0 = DM(42, I5);
      DM(290, I5) = R0;
      R0 = 0x4012f1aa;                  // 2.2960000038146973
      DM(24, I5) = R0;
      R0 = 0x3f997cda;                  // 1.199122667312622
      DM(26, I5) = R0;
      R0 = 0x40000000;                  // 2.0
      DM(25, I5) = R0;
      I12 = 0x8213dc;                        // return address - 1: wr_ulig_rret_380. - 1
      JUMP 0x821ced;                         // -> wr_ulig_rt_l_mode.
.GLOBAL wr_ulig_rret_380.;
wr_ulig_rret_380.:
      R0 = DM(40, I5);
      DM(291, I5) = R0;
      R0 = DM(41, I5);
      DM(292, I5) = R0;
      R0 = DM(42, I5);
      DM(293, I5) = R0;
      R0 = 0x4029cac1;                  // 2.6530001163482666
      DM(24, I5) = R0;
      R0 = 0x3fb42d0c;                  // 1.4076247215270996
      DM(26, I5) = R0;
      R0 = 0x40149a78;                  // 2.321928024291992
      DM(25, I5) = R0;
      I12 = 0x821400;                        // return address - 1: wr_ulig_rret_381. - 1
      JUMP 0x821ced;                         // -> wr_ulig_rt_l_mode.
.GLOBAL wr_ulig_rret_381.;
wr_ulig_rret_381.:
      R0 = DM(40, I5);
      DM(294, I5) = R0;
      R0 = DM(41, I5);
      DM(295, I5) = R0;
      R0 = DM(42, I5);
      DM(296, I5) = R0;
      R0 = 0x403ac083;                  // 2.9179999828338623
      DM(24, I5) = R0;
      R0 = 0x3fc5c1e7;                  // 1.5449799299240112
      DM(26, I5) = R0;
      R0 = 0x40257007;                  // 2.5849626064300537
      DM(25, I5) = R0;
      I12 = 0x821424;                        // return address - 1: wr_ulig_rret_382. - 1
      JUMP 0x821ced;                         // -> wr_ulig_rt_l_mode.
.GLOBAL wr_ulig_rret_382.;
wr_ulig_rret_382.:
      R0 = DM(40, I5);
      DM(297, I5) = R0;
      R0 = DM(41, I5);
      DM(298, I5) = R0;
      R0 = DM(42, I5);
      DM(299, I5) = R0;
      JUMP 0x82150a;                         // -> wr_ulig_fi_383.
.GLOBAL wr_ulig_else_376.;
wr_ulig_else_376.:
      R0 = 0x3f800000;                  // 1.0
      DM(24, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(26, I5) = R0;
      DM(25, I5) = R0;
      I12 = 0x821446;                        // return address - 1: wr_ulig_rret_384. - 1
      JUMP 0x821ced;                         // -> wr_ulig_rt_l_mode.
.GLOBAL wr_ulig_rret_384.;
wr_ulig_rret_384.:
      R0 = DM(40, I5);
      DM(282, I5) = R0;
      R0 = DM(41, I5);
      DM(283, I5) = R0;
      R0 = DM(42, I5);
      DM(284, I5) = R0;
      R0 = 0x4030624e;                  // 2.75600004196167
      DM(24, I5) = R0;
      R0 = 0x3fbb35b0;                  // 1.462575912475586
      DM(26, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(25, I5) = R0;
      I12 = 0x82146a;                        // return address - 1: wr_ulig_rret_385. - 1
      JUMP 0x821ced;                         // -> wr_ulig_rt_l_mode.
.GLOBAL wr_ulig_rret_385.;
wr_ulig_rret_385.:
      R0 = DM(40, I5);
      DM(285, I5) = R0;
      R0 = DM(41, I5);
      DM(286, I5) = R0;
      R0 = DM(42, I5);
      DM(287, I5) = R0;
      R0 = 0x40aced91;                  // 5.4039998054504395
      DM(24, I5) = R0;
      R0 = 0x401bc71c;                  // 2.434027671813965
      DM(26, I5) = R0;
      R0 = 0x3fcae00d;                  // 1.5849624872207642
      DM(25, I5) = R0;
      I12 = 0x82148e;                        // return address - 1: wr_ulig_rret_386. - 1
      JUMP 0x821ced;                         // -> wr_ulig_rt_l_mode.
.GLOBAL wr_ulig_rret_386.;
wr_ulig_rret_386.:
      R0 = DM(40, I5);
      DM(288, I5) = R0;
      R0 = DM(41, I5);
      DM(289, I5) = R0;
      R0 = DM(42, I5);
      DM(290, I5) = R0;
      R0 = 0x410eed91;                  // 8.932999610900879
      DM(24, I5) = R0;
      R0 = 0x404a2f6e;                  // 3.159144878387451
      DM(26, I5) = R0;
      R0 = 0x40000000;                  // 2.0
      DM(25, I5) = R0;
      I12 = 0x8214b2;                        // return address - 1: wr_ulig_rret_387. - 1
      JUMP 0x821ced;                         // -> wr_ulig_rt_l_mode.
.GLOBAL wr_ulig_rret_387.;
wr_ulig_rret_387.:
      R0 = DM(40, I5);
      DM(291, I5) = R0;
      R0 = DM(41, I5);
      DM(292, I5) = R0;
      R0 = DM(42, I5);
      DM(293, I5) = R0;
      R0 = 0x41558106;                  // 13.343999862670898
      DM(24, I5) = R0;
      R0 = 0x406f3d59;                  // 3.73811936378479
      DM(26, I5) = R0;
      R0 = 0x40149a78;                  // 2.321928024291992
      DM(25, I5) = R0;
      I12 = 0x8214d6;                        // return address - 1: wr_ulig_rret_388. - 1
      JUMP 0x821ced;                         // -> wr_ulig_rt_l_mode.
.GLOBAL wr_ulig_rret_388.;
wr_ulig_rret_388.:
      R0 = DM(40, I5);
      DM(294, I5) = R0;
      R0 = DM(41, I5);
      DM(295, I5) = R0;
      R0 = DM(42, I5);
      DM(296, I5) = R0;
      R0 = 0x41951aa0;                  // 18.63800048828125
      DM(24, I5) = R0;
      R0 = 0x40870bad;                  // 4.220175266265869
      DM(26, I5) = R0;
      R0 = 0x40257007;                  // 2.5849626064300537
      DM(25, I5) = R0;
      I12 = 0x8214fa;                        // return address - 1: wr_ulig_rret_389. - 1
      JUMP 0x821ced;                         // -> wr_ulig_rt_l_mode.
.GLOBAL wr_ulig_rret_389.;
wr_ulig_rret_389.:
      R0 = DM(40, I5);
      DM(297, I5) = R0;
      R0 = DM(41, I5);
      DM(298, I5) = R0;
      R0 = DM(42, I5);
      DM(299, I5) = R0;
.GLOBAL wr_ulig_fi_383.;
wr_ulig_fi_383.:
      R12 = DM(119, I5);
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_ulig_loop_390.;
wr_ulig_loop_390.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x821512;                   // -> wr_ulig_loop_390.
      R0 = -0x6efffc98;
      DM(85, I5) = R0;
      R0 = DM(119, I5);
      DM(121, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(16, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_391.;
wr_ulig_loop_391.:
      R12 = DM(85, I5);
      I4 = R12;
      R12 = DM(121, I5);
      I0 = R12;
      R0 = DM(282, I5);
      R1 = DM(10, I3);
      F0 = F0 * F1;
      R1 = DM(283, I5);
      R2 = DM(11, I3);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(284, I5);
      R2 = DM(0, I4);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(120, I5) = R0;
      R0 = DM(10, I3);
      DM(11, I3) = R0;
      R0 = DM(120, I5);
      DM(10, I3) = R0;
      R0 = DM(0, I0);
      R1 = DM(120, I5);
      F0 = F0 + F1;
      DM(0, I0) = R0;
      R13 = DM(85, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(85, I5) = R13;
      R13 = DM(121, I5);
      R13 = R12 + R13;
      DM(121, I5) = R13;
      R9 = DM(16, I5);
      R12 = 0x1;
      R9 = R9 + R12;
      DM(16, I5) = R9;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x82152a;                   // -> wr_ulig_loop_391.
      R0 = -0x6efffc98;
      DM(85, I5) = R0;
      R0 = DM(119, I5);
      DM(121, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(16, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_392.;
wr_ulig_loop_392.:
      R12 = DM(85, I5);
      I4 = R12;
      R12 = DM(121, I5);
      I0 = R12;
      R0 = DM(285, I5);
      R1 = DM(12, I3);
      F0 = F0 * F1;
      R1 = DM(286, I5);
      R2 = DM(13, I3);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(287, I5);
      R2 = DM(0, I4);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(120, I5) = R0;
      R0 = DM(12, I3);
      DM(13, I3) = R0;
      R0 = DM(120, I5);
      DM(12, I3) = R0;
      R0 = DM(0, I0);
      R1 = DM(120, I5);
      F0 = F0 + F1;
      DM(0, I0) = R0;
      R13 = DM(85, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(85, I5) = R13;
      R13 = DM(121, I5);
      R13 = R12 + R13;
      DM(121, I5) = R13;
      R9 = DM(16, I5);
      R12 = 0x1;
      R9 = R9 + R12;
      DM(16, I5) = R9;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x821590;                   // -> wr_ulig_loop_392.
      R0 = -0x6efffc98;
      DM(85, I5) = R0;
      R0 = DM(119, I5);
      DM(121, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(16, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_393.;
wr_ulig_loop_393.:
      R12 = DM(85, I5);
      I4 = R12;
      R12 = DM(121, I5);
      I0 = R12;
      R0 = DM(288, I5);
      R1 = DM(14, I3);
      F0 = F0 * F1;
      R1 = DM(289, I5);
      R2 = DM(15, I3);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(290, I5);
      R2 = DM(0, I4);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(120, I5) = R0;
      R0 = DM(14, I3);
      DM(15, I3) = R0;
      R0 = DM(120, I5);
      DM(14, I3) = R0;
      R0 = DM(0, I0);
      R1 = DM(120, I5);
      F0 = F0 + F1;
      DM(0, I0) = R0;
      R13 = DM(85, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(85, I5) = R13;
      R13 = DM(121, I5);
      R13 = R12 + R13;
      DM(121, I5) = R13;
      R9 = DM(16, I5);
      R12 = 0x1;
      R9 = R9 + R12;
      DM(16, I5) = R9;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x8215f6;                   // -> wr_ulig_loop_393.
      R0 = -0x6efffc98;
      DM(85, I5) = R0;
      R0 = DM(119, I5);
      DM(121, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(16, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_394.;
wr_ulig_loop_394.:
      R12 = DM(85, I5);
      I4 = R12;
      R12 = DM(121, I5);
      I0 = R12;
      R0 = DM(291, I5);
      R1 = DM(16, I3);
      F0 = F0 * F1;
      R1 = DM(292, I5);
      R2 = DM(17, I3);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(293, I5);
      R2 = DM(0, I4);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(120, I5) = R0;
      R0 = DM(16, I3);
      DM(17, I3) = R0;
      R0 = DM(120, I5);
      DM(16, I3) = R0;
      R0 = DM(0, I0);
      R1 = DM(120, I5);
      F0 = F0 + F1;
      DM(0, I0) = R0;
      R13 = DM(85, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(85, I5) = R13;
      R13 = DM(121, I5);
      R13 = R12 + R13;
      DM(121, I5) = R13;
      R9 = DM(16, I5);
      R12 = 0x1;
      R9 = R9 + R12;
      DM(16, I5) = R9;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x82165c;                   // -> wr_ulig_loop_394.
      R0 = -0x6efffc98;
      DM(85, I5) = R0;
      R0 = DM(119, I5);
      DM(121, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(16, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_395.;
wr_ulig_loop_395.:
      R12 = DM(85, I5);
      I4 = R12;
      R12 = DM(121, I5);
      I0 = R12;
      R0 = DM(294, I5);
      R1 = DM(18, I3);
      F0 = F0 * F1;
      R1 = DM(295, I5);
      R2 = DM(19, I3);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(296, I5);
      R2 = DM(0, I4);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(120, I5) = R0;
      R0 = DM(18, I3);
      DM(19, I3) = R0;
      R0 = DM(120, I5);
      DM(18, I3) = R0;
      R0 = DM(0, I0);
      R1 = DM(120, I5);
      F0 = F0 + F1;
      DM(0, I0) = R0;
      R13 = DM(85, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(85, I5) = R13;
      R13 = DM(121, I5);
      R13 = R12 + R13;
      DM(121, I5) = R13;
      R9 = DM(16, I5);
      R12 = 0x1;
      R9 = R9 + R12;
      DM(16, I5) = R9;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x8216c2;                   // -> wr_ulig_loop_395.
      R0 = -0x6efffc98;
      DM(85, I5) = R0;
      R0 = DM(119, I5);
      DM(121, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(16, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_396.;
wr_ulig_loop_396.:
      R12 = DM(85, I5);
      I4 = R12;
      R12 = DM(121, I5);
      I0 = R12;
      R0 = DM(297, I5);
      R1 = DM(20, I3);
      F0 = F0 * F1;
      R1 = DM(298, I5);
      R2 = DM(21, I3);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(299, I5);
      R2 = DM(0, I4);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(120, I5) = R0;
      R0 = DM(20, I3);
      DM(21, I3) = R0;
      R0 = DM(120, I5);
      DM(20, I3) = R0;
      R0 = DM(0, I0);
      R1 = DM(120, I5);
      F0 = F0 + F1;
      DM(0, I0) = R0;
      R13 = DM(85, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(85, I5) = R13;
      R13 = DM(121, I5);
      R13 = R12 + R13;
      DM(121, I5) = R13;
      R9 = DM(16, I5);
      R12 = 0x1;
      R9 = R9 + R12;
      DM(16, I5) = R9;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x821728;                   // -> wr_ulig_loop_396.
      R0 = R0 - R0;                     // 0
      DM(-28, I5) = R0;
      R0 = -0x6efffc98;
      DM(85, I5) = R0;
      R0 = DM(119, I5);
      DM(121, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(16, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_397.;
wr_ulig_loop_397.:
      R12 = DM(85, I5);
      I4 = R12;
      R12 = DM(121, I5);
      I0 = R12;
      R0 = DM(0, I0);
      R1 = -0x3e800000;                 // -16.0
      COMP(F0, F1);
      IF LE JUMP 0x8217b4;                   // -> wr_ulig_else_398.
      R0 = DM(0, I0);
      R1 = 0x41800000;                  // 16.0
      COMP(F0, F1);
      IF LT JUMP 0x8217b1;                   // -> wr_ulig_else_399.
      R0 = 0x1;
      DM(-28, I5) = R0;
.GLOBAL wr_ulig_else_399.;
wr_ulig_else_399.:
      JUMP 0x8217b8;                         // -> wr_ulig_fi_400.
.GLOBAL wr_ulig_else_398.;
wr_ulig_else_398.:
      R0 = 0x1;
      DM(-28, I5) = R0;
.GLOBAL wr_ulig_fi_400.;
wr_ulig_fi_400.:
      R13 = DM(85, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(85, I5) = R13;
      R13 = DM(121, I5);
      R13 = R12 + R13;
      DM(121, I5) = R13;
      R9 = DM(16, I5);
      R12 = 0x1;
      R9 = R9 + R12;
      DM(16, I5) = R9;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x821791;                   // -> wr_ulig_loop_397.
      R0 = DM(-28, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x821805;                   // -> wr_ulig_else_401.
      R0 = R0 - R0;                     // 0.0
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
      DM(20, I3) = R0;
      DM(21, I3) = R0;
      R12 = DM(119, I5);
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_ulig_loop_402.;
wr_ulig_loop_402.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x821800;                   // -> wr_ulig_loop_402.
.GLOBAL wr_ulig_else_401.;
wr_ulig_else_401.:
      I12 = DM(-54, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_satk.;
wr_ulig_rt_l_satk.:
      DM(-53, I5) = I12;                // the return address, in its own word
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
      DM(48, I5) = R0;
      R0 = -0x6efffc98;
      DM(85, I5) = R0;
      R0 = DM(119, I5);
      DM(121, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(16, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_403.;
wr_ulig_loop_403.:
      R12 = DM(85, I5);
      I4 = R12;
      R12 = DM(121, I5);
      I0 = R12;
      R0 = 0x3f800000;                  // 1.0
      DM(39, I5) = R0;
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82185c;                   // -> wr_ulig_else_404.
      R0 = DM(32, I4);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      I12 = 0x821859;                        // return address - 1: wr_ulig_ret_405. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_405.;
wr_ulig_ret_405.:
      DM(39, I5) = R0;
.GLOBAL wr_ulig_else_404.;
wr_ulig_else_404.:
      R0 = DM(0, I4);
      R1 = DM(0, I5);
      F0 = F0 * F1;
      R1 = DM(39, I5);
      F0 = F0 * F1;
      R1 = DM(48, I5);
      F0 = F0 + F1;
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      F0 = F0 * F1;
      DM(89, I5) = R0;
      I12 = 0x821873;                        // return address - 1: wr_ulig_rret_406. - 1
      JUMP 0x821c94;                         // -> wr_ulig_rt_l_sat.
.GLOBAL wr_ulig_rret_406.;
wr_ulig_rret_406.:
      R0 = DM(91, I5);
      DM(109, I5) = R0;
      DM(0, I0) = R0;
      R13 = DM(85, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(85, I5) = R13;
      R13 = DM(121, I5);
      R13 = R12 + R13;
      DM(121, I5) = R13;
      R9 = DM(16, I5);
      R12 = 0x1;
      R9 = R9 + R12;
      DM(16, I5) = R9;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x821839;                   // -> wr_ulig_loop_403.
      I12 = DM(-53, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_rung.;
wr_ulig_rt_l_rung.:
      DM(-52, I5) = I12;                // the return address, in its own word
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
      DM(69, I5) = R0;
      R12 = 0x3;
      R8 = PASS R0;
      R0 = R8 + R12;
      DM(60, I5) = R0;
      R1 = 0x1;
      R9 = DM(60, I5);
      R1 = LSHIFT R1 BY R9;
      R12 = 0x1;
      R1 = R1 - R12;
      DM(71, I5) = R1;
      R0 = -0x6efffc98;
      DM(85, I5) = R0;
      R0 = DM(119, I5);
      DM(121, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(16, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_407.;
wr_ulig_loop_407.:
      R12 = DM(85, I5);
      I4 = R12;
      R12 = DM(121, I5);
      I0 = R12;
      R0 = DM(-31, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x821913;                   // -> wr_ulig_else_408.
      R0 = DM(0, I4);
      DM(75, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(1, I5) = R0;
      R0 = DM(75, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x82190b;                   // -> wr_ulig_else_409.
      R0 = DM(3, I3);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP 0x82190b;                   // -> wr_ulig_else_410.
      R0 = 0x1;
      DM(1, I5) = R0;
.GLOBAL wr_ulig_else_410.;
wr_ulig_else_410.:
.GLOBAL wr_ulig_else_409.;
wr_ulig_else_409.:
      R0 = DM(75, I5);
      DM(3, I3) = R0;
      JUMP 0x821922;                         // -> wr_ulig_fi_411.
.GLOBAL wr_ulig_else_408.;
wr_ulig_else_408.:
      R0 = R0 - R0;                     // 0
      DM(1, I5) = R0;
      R0 = DM(64, I4);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x821922;                   // -> wr_ulig_else_412.
      R0 = 0x1;
      DM(1, I5) = R0;
.GLOBAL wr_ulig_else_412.;
wr_ulig_else_412.:
.GLOBAL wr_ulig_fi_411.;
wr_ulig_fi_411.:
      R0 = DM(1, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x821992;                   // -> wr_ulig_else_413.
      R0 = DM(2, I3);
      R9 = DM(60, I5);
      R12 = 0x1;
      R9 = R9 - R12;
      R12 = R12 - R12;                  // 0
      R9 = R12 - R9;
      R0 = LSHIFT R0 BY R9;
      R12 = 0x1;
      R0 = R0 AND R12;
      DM(33, I5) = R0;
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x821950;                   // -> wr_ulig_else_414.
      R0 = R0 - R0;                     // 0
      DM(44, I5) = R0;
      R0 = DM(32, I4);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x82194d;                   // -> wr_ulig_else_415.
      R0 = 0x1;
      DM(44, I5) = R0;
.GLOBAL wr_ulig_else_415.;
wr_ulig_else_415.:
      JUMP 0x821964;                         // -> wr_ulig_fi_416.
.GLOBAL wr_ulig_else_414.;
wr_ulig_else_414.:
      R0 = R0 - R0;                     // 0
      DM(44, I5) = R0;
      I12 = 0x821958;                        // return address - 1: wr_ulig_ret_417. - 1
      JUMP 0x821f11;                         // -> wr_ulig_sub_lrg.
.GLOBAL wr_ulig_ret_417.;
wr_ulig_ret_417.:
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF GE JUMP 0x821964;                   // -> wr_ulig_else_418.
      R0 = 0x1;
      DM(44, I5) = R0;
.GLOBAL wr_ulig_else_418.;
wr_ulig_else_418.:
.GLOBAL wr_ulig_fi_416.;
wr_ulig_fi_416.:
      R0 = R0 - R0;                     // 0.0
      I12 = 0x82196a;                        // return address - 1: wr_ulig_ret_419. - 1
      JUMP 0x821f11;                         // -> wr_ulig_sub_lrg.
.GLOBAL wr_ulig_ret_419.;
wr_ulig_ret_419.:
      R1 = 0x3f7fbe77;                  // 0.9990000128746033
      F0 = F0 * F1;
      DM(100, I5) = R0;
      R1 = DM(116, I5);
      COMP(F0, F1);
      IF GE JUMP 0x821980;                   // -> wr_ulig_else_420.
      R0 = DM(33, I5);
      DM(-23, I5) = R0;
      JUMP 0x821984;                         // -> wr_ulig_fi_421.
.GLOBAL wr_ulig_else_420.;
wr_ulig_else_420.:
      R0 = DM(44, I5);
      DM(-23, I5) = R0;
.GLOBAL wr_ulig_fi_421.;
wr_ulig_fi_421.:
      R0 = DM(2, I3);
      R0 = LSHIFT R0 BY 1;
      R1 = DM(-23, I5);
      R0 = R0 OR R1;
      R1 = DM(71, I5);
      R0 = R0 AND R1;
      DM(2, I3) = R0;
.GLOBAL wr_ulig_else_413.;
wr_ulig_else_413.:
      R0 = DM(2, I3);
      R9 = DM(69, I5);
      R12 = R12 - R12;                  // 0
      R9 = R12 - R9;
      R0 = LSHIFT R0 BY R9;
      R12 = 0x7;
      R0 = R0 AND R12;
      DM(65, I5) = R0;
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = 0x3e924925;                  // 0.2857142984867096
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(0, I0) = R0;
      R13 = DM(85, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(85, I5) = R13;
      R13 = DM(121, I5);
      R13 = R12 + R13;
      DM(121, I5) = R13;
      R9 = DM(16, I5);
      R12 = 0x1;
      R9 = R9 + R12;
      DM(16, I5) = R9;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x8218e0;                   // -> wr_ulig_loop_407.
      I12 = DM(-52, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_impl.;
wr_ulig_rt_l_impl.:
      DM(-51, I5) = I12;                // the return address, in its own word
      R0 = DM(116, I5);
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x41100000;                  // 9.0
      F0 = F0 * F1;
      I12 = 0x8219e6;                        // return address - 1: wr_ulig_ret_422. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_422.;
wr_ulig_ret_422.:
      R1 = 0x3ca3d70a;                  // 0.019999999552965164
      F0 = F1 * F0;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      DM(-6, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(117, I5);
      F0 = F0 - F1;
      DM(59, I5) = R0;
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      COMP(F0, F1);
      IF GE JUMP 0x821a0a;                   // -> wr_ulig_else_423.
      R0 = 0x3c23d70a;                  // 0.009999999776482582
      DM(59, I5) = R0;
      JUMP 0x821a18;                         // -> wr_ulig_fi_424.
.GLOBAL wr_ulig_else_423.;
wr_ulig_else_423.:
      R0 = DM(59, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x821a18;                   // -> wr_ulig_else_425.
      R0 = 0x3f800000;                  // 1.0
      DM(59, I5) = R0;
.GLOBAL wr_ulig_else_425.;
wr_ulig_else_425.:
.GLOBAL wr_ulig_fi_424.;
wr_ulig_fi_424.:
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x821a56;                   // -> wr_ulig_else_426.
      R0 = DM(186, I5);
      DM(-26, I5) = R0;
      R1 = -0x40800000;                 // -1.0
      COMP(F0, F1);
      IF GE JUMP 0x821a32;                   // -> wr_ulig_else_427.
      R0 = -0x40800000;                 // -1.0
      DM(-26, I5) = R0;
      JUMP 0x821a40;                         // -> wr_ulig_fi_428.
.GLOBAL wr_ulig_else_427.;
wr_ulig_else_427.:
      R0 = DM(-26, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x821a40;                   // -> wr_ulig_else_429.
      R0 = 0x3f800000;                  // 1.0
      DM(-26, I5) = R0;
.GLOBAL wr_ulig_else_429.;
wr_ulig_else_429.:
.GLOBAL wr_ulig_fi_428.;
wr_ulig_fi_428.:
      R0 = DM(-26, I5);
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x40400000;                  // 3.0
      F0 = F0 * F1;
      I12 = 0x821a4f;                        // return address - 1: wr_ulig_ret_430. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_430.;
wr_ulig_ret_430.:
      R1 = DM(-6, I5);
      F0 = F1 * F0;
      DM(-6, I5) = R0;
.GLOBAL wr_ulig_else_426.;
wr_ulig_else_426.:
      R0 = DM(-6, I5);
      R1 = 0x40000000;                  // 2.0
      COMP(F0, F1);
      IF GT JUMP 0x821a64;                   // -> wr_ulig_else_431.
      R0 = 0x40000000;                  // 2.0
      DM(-6, I5) = R0;
.GLOBAL wr_ulig_else_431.;
wr_ulig_else_431.:
      R0 = DM(59, I5);
      R1 = DM(-6, I5);
      F0 = F0 * F1;
      DM(64, I5) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF GT JUMP 0x821a79;                   // -> wr_ulig_else_432.
      R0 = 0x3f800000;                  // 1.0
      DM(64, I5) = R0;
.GLOBAL wr_ulig_else_432.;
wr_ulig_else_432.:
      R0 = DM(64, I5);
      I12 = 0x821a81;                        // return address - 1: wr_ulig_ret_433. - 1
      JUMP 0x821e8a;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_433.;
wr_ulig_ret_433.:
      R1 = 0x40000000;                  // 2.0
      F0 = F1 * F0;
      DM(108, I5) = R0;
      R0 = DM(59, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x821a9b;                   // -> wr_ulig_else_434.
      R0 = 0x40000000;                  // 2.0
      DM(-2, I5) = R0;
      JUMP 0x821ac4;                         // -> wr_ulig_fi_435.
.GLOBAL wr_ulig_else_434.;
wr_ulig_else_434.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(59, I5);
      F0 = F0 - F1;
      R1 = DM(-6, I5);
      F0 = F0 * F1;
      DM(64, I5) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF GT JUMP 0x821ab4;                   // -> wr_ulig_else_436.
      R0 = 0x3f800000;                  // 1.0
      DM(64, I5) = R0;
.GLOBAL wr_ulig_else_436.;
wr_ulig_else_436.:
      R0 = DM(64, I5);
      I12 = 0x821abc;                        // return address - 1: wr_ulig_ret_437. - 1
      JUMP 0x821e8a;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_437.;
wr_ulig_ret_437.:
      R1 = 0x40000000;                  // 2.0
      F0 = F1 * F0;
      DM(-2, I5) = R0;
.GLOBAL wr_ulig_fi_435.;
wr_ulig_fi_435.:
      R0 = DM(1, I3);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      DM(100, I5) = R0;
      R0 = DM(2, I3);
      R1 = 0x2;
      COMP(R0, R1);
      IF LE JUMP 0x821ae0;                   // -> wr_ulig_else_438.
      R0 = R0 - R0;                     // 0
      DM(2, I3) = R0;
      R0 = -0x40800000;                 // -1.0
      DM(1, I3) = R0;
      JUMP 0x821af2;                         // -> wr_ulig_fi_439.
.GLOBAL wr_ulig_else_438.;
wr_ulig_else_438.:
      R0 = DM(100, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x821af2;                   // -> wr_ulig_else_440.
      R0 = R0 - R0;                     // 0
      DM(2, I3) = R0;
      R0 = -0x40800000;                 // -1.0
      DM(1, I3) = R0;
.GLOBAL wr_ulig_else_440.;
wr_ulig_else_440.:
.GLOBAL wr_ulig_fi_439.;
wr_ulig_fi_439.:
      R0 = DM(13, I5);
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(15, I5) = R0;
      R0 = -0x6efffc98;
      DM(85, I5) = R0;
      R0 = DM(119, I5);
      DM(121, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(16, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_441.;
wr_ulig_loop_441.:
      R12 = DM(85, I5);
      I4 = R12;
      R12 = DM(121, I5);
      I0 = R12;
      R0 = DM(-31, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x821b40;                   // -> wr_ulig_else_442.
      R0 = DM(0, I4);
      DM(75, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(1, I5) = R0;
      R0 = DM(75, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x821b38;                   // -> wr_ulig_else_443.
      R0 = DM(3, I3);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP 0x821b38;                   // -> wr_ulig_else_444.
      R0 = 0x1;
      DM(1, I5) = R0;
.GLOBAL wr_ulig_else_444.;
wr_ulig_else_444.:
.GLOBAL wr_ulig_else_443.;
wr_ulig_else_443.:
      R0 = DM(75, I5);
      DM(3, I3) = R0;
      JUMP 0x821b6b;                         // -> wr_ulig_fi_445.
.GLOBAL wr_ulig_else_442.;
wr_ulig_else_442.:
      R0 = DM(0, I3);
      R1 = DM(15, I5);
      F0 = F0 + F1;
      DM(0, I3) = R0;
      R0 = R0 - R0;                     // 0
      DM(1, I5) = R0;
      R0 = DM(0, I3);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x821b6b;                   // -> wr_ulig_else_446.
      R0 = 0x1;
      DM(1, I5) = R0;
      R0 = DM(0, I3);
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x821b68;                   // -> wr_ulig_else_447.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_ulig_else_447.;
wr_ulig_else_447.:
      F0 = F0 - F14;
      DM(0, I3) = R0;
.GLOBAL wr_ulig_else_446.;
wr_ulig_else_446.:
.GLOBAL wr_ulig_fi_445.;
wr_ulig_fi_445.:
      R0 = DM(1, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x821b7d;                   // -> wr_ulig_else_448.
      R0 = DM(2, I3);
      R1 = 0x1;
      COMP(R0, R1);
      IF EQ JUMP 0x821b7d;                   // -> wr_ulig_else_449.
      R0 = 0x1;
      DM(2, I3) = R0;
.GLOBAL wr_ulig_else_449.;
wr_ulig_else_449.:
.GLOBAL wr_ulig_else_448.;
wr_ulig_else_448.:
      R0 = DM(2, I3);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x821ba0;                   // -> wr_ulig_else_450.
      R0 = DM(1, I3);
      R1 = DM(108, I5);
      F0 = F0 + F1;
      DM(1, I3) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x821b9d;                   // -> wr_ulig_else_451.
      R0 = 0x3f800000;                  // 1.0
      DM(1, I3) = R0;
      R0 = 0x2;
      DM(2, I3) = R0;
.GLOBAL wr_ulig_else_451.;
wr_ulig_else_451.:
      JUMP 0x821bbe;                         // -> wr_ulig_fi_452.
.GLOBAL wr_ulig_else_450.;
wr_ulig_else_450.:
      R0 = DM(2, I3);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x821bbe;                   // -> wr_ulig_else_453.
      R0 = DM(1, I3);
      R1 = DM(-2, I5);
      F0 = F0 - F1;
      DM(1, I3) = R0;
      R1 = -0x40800000;                 // -1.0
      COMP(F0, F1);
      IF GT JUMP 0x821bbe;                   // -> wr_ulig_else_454.
      R0 = -0x40800000;                 // -1.0
      DM(1, I3) = R0;
      R0 = R0 - R0;                     // 0
      DM(2, I3) = R0;
.GLOBAL wr_ulig_else_454.;
wr_ulig_else_454.:
.GLOBAL wr_ulig_else_453.;
wr_ulig_else_453.:
.GLOBAL wr_ulig_fi_452.;
wr_ulig_fi_452.:
      R0 = DM(1, I3);
      DM(0, I0) = R0;
      R13 = DM(85, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(85, I5) = R13;
      R13 = DM(121, I5);
      R13 = R12 + R13;
      DM(121, I5) = R13;
      R9 = DM(16, I5);
      R12 = 0x1;
      R9 = R9 + R12;
      DM(16, I5) = R9;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x821b0d;                   // -> wr_ulig_loop_441.
      I12 = DM(-51, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_creas.;
wr_ulig_rt_l_creas.:
      DM(-50, I5) = I12;                // the return address, in its own word
      R0 = DM(116, I5);
      R1 = 0x3ffe0000;                  // 1.984375
      F0 = F0 * F1;
      DM(82, I5) = R0;
      R0 = DM(117, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(48, I5) = R0;
      R0 = -0x6efffc98;
      DM(85, I5) = R0;
      R0 = DM(119, I5);
      DM(121, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(16, I5) = R0;
      R0 = 0x20;
      DM(-13, I5) = R0;
.GLOBAL wr_ulig_loop_455.;
wr_ulig_loop_455.:
      R12 = DM(85, I5);
      I4 = R12;
      R12 = DM(121, I5);
      I0 = R12;
      R0 = DM(0, I4);
      R1 = DM(32, I4);
      F0 = F0 + F1;
      R1 = DM(48, I5);
      F0 = F0 + F1;
      DM(109, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x821c36;                   // -> wr_ulig_else_456.
      R0 = DM(109, I5);
      R1 = DM(82, I5);
      F0 = F0 + F1;
      DM(0, I0) = R0;
      JUMP 0x821c3f;                         // -> wr_ulig_fi_457.
.GLOBAL wr_ulig_else_456.;
wr_ulig_else_456.:
      R0 = DM(109, I5);
      R1 = DM(82, I5);
      F0 = F0 - F1;
      DM(0, I0) = R0;
.GLOBAL wr_ulig_fi_457.;
wr_ulig_fi_457.:
      R13 = DM(85, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(85, I5) = R13;
      R13 = DM(121, I5);
      R13 = R12 + R13;
      DM(121, I5) = R13;
      R9 = DM(16, I5);
      R12 = 0x1;
      R9 = R9 + R12;
      DM(16, I5) = R9;
      R0 = DM(-13, I5);
      R0 = R0 - 1;
      DM(-13, I5) = R0;
      IF NE JUMP 0x821c10;                   // -> wr_ulig_loop_455.
      I12 = DM(-50, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_tick.;
wr_ulig_rt_l_tick.:
      DM(-49, I5) = I12;                // the return address, in its own word
      I12 = DM(-49, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_cdiv.;
wr_ulig_rt_l_cdiv.:
      DM(-48, I5) = I12;                // the return address, in its own word
      I12 = DM(-48, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_dust.;
wr_ulig_rt_l_dust.:
      DM(-47, I5) = I12;                // the return address, in its own word
      I12 = DM(-47, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_chaos.;
wr_ulig_rt_l_chaos.:
      DM(-46, I5) = I12;                // the return address, in its own word
      I12 = DM(-46, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_crush.;
wr_ulig_rt_l_crush.:
      DM(-45, I5) = I12;                // the return address, in its own word
      I12 = DM(-45, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_vca.;
wr_ulig_rt_l_vca.:
      DM(-44, I5) = I12;                // the return address, in its own word
      I12 = DM(-44, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_env.;
wr_ulig_rt_l_env.:
      DM(-43, I5) = I12;                // the return address, in its own word
      I12 = DM(-43, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_lissa.;
wr_ulig_rt_l_lissa.:
      DM(-42, I5) = I12;                // the return address, in its own word
      I12 = DM(-42, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_sat.;
wr_ulig_rt_l_sat.:
      DM(-41, I5) = I12;                // the return address, in its own word
      R0 = DM(89, I5);
      R1 = 0x40400000;                  // 3.0
      COMP(F0, F1);
      IF LE JUMP 0x821ca9;                   // -> wr_ulig_else_458.
      R0 = 0x3f800000;                  // 1.0
      DM(91, I5) = R0;
      JUMP 0x821ce9;                         // -> wr_ulig_fi_459.
.GLOBAL wr_ulig_else_458.;
wr_ulig_else_458.:
      R0 = DM(89, I5);
      R1 = -0x3fc00000;                 // -3.0
      COMP(F0, F1);
      IF GE JUMP 0x821cbc;                   // -> wr_ulig_else_460.
      R0 = -0x40800000;                 // -1.0
      DM(91, I5) = R0;
      JUMP 0x821ce9;                         // -> wr_ulig_fi_461.
.GLOBAL wr_ulig_else_460.;
wr_ulig_else_460.:
      R0 = DM(89, I5);
      R1 = DM(89, I5);
      F0 = F0 * F1;
      DM(90, I5) = R0;
      R0 = 0x41100000;                  // 9.0
      R1 = DM(90, I5);
      F0 = F0 * F1;
      R1 = 0x41d80000;                  // 27.0
      F0 = F1 + F0;
      I12 = 0x821cd7;                        // return address - 1: wr_ulig_ret_462. - 1
      JUMP 0x821e8a;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_462.;
wr_ulig_ret_462.:
      R1 = 0x41d80000;                  // 27.0
      R2 = DM(90, I5);
      F1 = F1 + F2;
      R2 = DM(89, I5);
      F1 = F2 * F1;
      F0 = F1 * F0;
      DM(91, I5) = R0;
.GLOBAL wr_ulig_fi_461.;
wr_ulig_fi_461.:
.GLOBAL wr_ulig_fi_459.;
wr_ulig_fi_459.:
      I12 = DM(-41, I5);
      JUMP (M14, I12);
.GLOBAL wr_ulig_rt_l_mode.;
wr_ulig_rt_l_mode.:
      DM(-40, I5) = I12;                // the return address, in its own word
      R0 = DM(-27, I5);
      R1 = DM(24, I5);
      F0 = F0 * F1;
      DM(5, I5) = R0;
      R0 = DM(-5, I5);
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x3f99999a;                  // 1.2000000476837158
      F0 = F0 * F1;
      R1 = DM(26, I5);
      F0 = F0 * F1;
      I12 = 0x821d08;                        // return address - 1: wr_ulig_ret_463. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_463.;
wr_ulig_ret_463.:
      R1 = DM(-33, I5);
      F0 = F1 * F0;
      DM(-32, I5) = R0;
      I12 = 0x821d14;                        // return address - 1: wr_ulig_ret_464. - 1
      JUMP 0x821e8a;                         // -> wr_ulig_sub_recip.
.GLOBAL wr_ulig_ret_464.;
wr_ulig_ret_464.:
      R1 = -0x3f22f34d;                 // -6.907800197601318
      R2 = 0x37aec33e;                  // 2.0833333110203966e-05
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x821d27;                        // return address - 1: wr_ulig_ret_465. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_465.;
wr_ulig_ret_465.:
      DM(70, I5) = R0;
      R0 = DM(-5, I5);
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x3fc00000;                  // 1.5
      F0 = F0 * F1;
      R1 = DM(25, I5);
      F0 = F0 * F1;
      I12 = 0x821d3d;                        // return address - 1: wr_ulig_ret_466. - 1
      JUMP 0x821dbf;                         // -> wr_ulig_sub_o_exp2.
.GLOBAL wr_ulig_ret_466.;
wr_ulig_ret_466.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      DM(9, I5) = R0;
      R0 = DM(5, I5);
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(118, I5) = R0;
      R1 = 0x3ee66666;                  // 0.44999998807907104
      COMP(F0, F1);
      IF LE JUMP 0x821d5e;                   // -> wr_ulig_else_467.
      R0 = R0 - R0;                     // 0.0
      DM(40, I5) = R0;
      DM(41, I5) = R0;
      DM(42, I5) = R0;
      JUMP 0x821da3;                         // -> wr_ulig_fi_468.
.GLOBAL wr_ulig_else_467.;
wr_ulig_else_467.:
      R0 = DM(118, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP 0x821d70;                   // -> wr_ulig_else_469.
      R0 = R0 - R0;                     // 0.0
      DM(40, I5) = R0;
      DM(41, I5) = R0;
      DM(42, I5) = R0;
      JUMP 0x821da3;                         // -> wr_ulig_fi_470.
.GLOBAL wr_ulig_else_469.;
wr_ulig_else_469.:
      R0 = DM(118, I5);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 + F1;
      I12 = 0x821d7c;                        // return address - 1: wr_ulig_ret_471. - 1
      JUMP 0x821e0f;                         // -> wr_ulig_sub_o_sint.
.GLOBAL wr_ulig_ret_471.;
wr_ulig_ret_471.:
      R1 = 0x40000000;                  // 2.0
      R2 = DM(70, I5);
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(40, I5) = R0;
      R0 = DM(70, I5);
      R1 = DM(70, I5);
      F0 = F0 * F1;
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      DM(41, I5) = R0;
      R0 = DM(118, I5);
      I12 = 0x821d9d;                        // return address - 1: wr_ulig_ret_472. - 1
      JUMP 0x821e0f;                         // -> wr_ulig_sub_o_sint.
.GLOBAL wr_ulig_ret_472.;
wr_ulig_ret_472.:
      R1 = DM(9, I5);
      F0 = F0 * F1;
      DM(42, I5) = R0;
.GLOBAL wr_ulig_fi_470.;
wr_ulig_fi_470.:
.GLOBAL wr_ulig_fi_468.;
wr_ulig_fi_468.:
      I12 = DM(-40, I5);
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
      IF EQ JUMP 0x821db9;                   // -> wr_ulig_else_473.
      R0 = LSHIFT R0 BY -16;
.GLOBAL wr_ulig_else_473.;
wr_ulig_else_473.:
      R12 = 0xffff;
      R0 = R0 AND R12;
      JUMP (M14, I12);
.GLOBAL wr_ulig_sub_o_exp2.;
wr_ulig_sub_o_exp2.:
      F15 = PASS F0;
      R12 = -0x3d040000;                // -126.0
      COMP(F15, F12);
      IF GE JUMP 0x821dcc;                   // -> wr_ulig_else_474.
      R15 = R15 - R15;                  // 0.0
      JUMP 0x821e0b;                         // -> wr_ulig_fi_475.
.GLOBAL wr_ulig_else_474.;
wr_ulig_else_474.:
      R12 = 0x42fe0000;                 // 127.0
      F15 = MIN(F15, F12);
      R13 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP 0x821de1;                   // -> wr_ulig_else_476.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_ulig_else_476.;
wr_ulig_else_476.:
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
.GLOBAL wr_ulig_fi_475.;
wr_ulig_fi_475.:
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
      IF GE JUMP 0x821e23;                   // -> wr_ulig_else_477.
      R12 = 0x3f800000;                 // 1.0
      F13 = F13 - F12;
.GLOBAL wr_ulig_else_477.;
wr_ulig_else_477.:
      F15 = F15 - F13;
      R12 = 0x3e800000;                 // 0.25
      COMP(F15, F12);
      IF LE JUMP 0x821e33;                   // -> wr_ulig_else_478.
      R12 = 0x3f000000;                 // 0.5
      F15 = F12 - F15;
      JUMP 0x821e3f;                         // -> wr_ulig_fi_479.
.GLOBAL wr_ulig_else_478.;
wr_ulig_else_478.:
      R12 = -0x41800000;                // -0.25
      COMP(F15, F12);
      IF GE JUMP 0x821e3f;                   // -> wr_ulig_else_480.
      R12 = -0x41000000;                // -0.5
      F15 = F12 - F15;
.GLOBAL wr_ulig_else_480.;
wr_ulig_else_480.:
.GLOBAL wr_ulig_fi_479.;
wr_ulig_fi_479.:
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
.GLOBAL wr_ulig_sub_lnz.;
wr_ulig_sub_lnz.:
      F15 = PASS F0;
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
      R15 = LSHIFT R15 BY -8;
      R12 = -0x18;
      F15 = FLOAT R15 BY R12;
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
      IF GE JUMP 0x821ec1;                   // -> wr_ulig_else_481.
      R12 = 0x3f800000;                 // 1.0
      F13 = F13 - F12;
.GLOBAL wr_ulig_else_481.;
wr_ulig_else_481.:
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
      IF LE JUMP 0x821ee0;                   // -> wr_ulig_else_482.
      R12 = 0x3f000000;                 // 0.5
      F15 = F12 - F15;
      JUMP 0x821eec;                         // -> wr_ulig_fi_483.
.GLOBAL wr_ulig_else_482.;
wr_ulig_else_482.:
      R12 = -0x41800000;                // -0.25
      COMP(F15, F12);
      IF GE JUMP 0x821eec;                   // -> wr_ulig_else_484.
      R12 = -0x41000000;                // -0.5
      F15 = F12 - F15;
.GLOBAL wr_ulig_else_484.;
wr_ulig_else_484.:
.GLOBAL wr_ulig_fi_483.;
wr_ulig_fi_483.:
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
.GLOBAL wr_ulig_sub_lrg.;
wr_ulig_sub_lrg.:
      F15 = PASS F0;
      R15 = DM(5, I2);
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
      DM(5, I2) = R15;
      R15 = LSHIFT R15 BY -8;
      R12 = -0x18;
      F15 = FLOAT R15 BY R12;
      F0 = PASS F15;
      JUMP (M14, I12);
