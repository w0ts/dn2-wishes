// u_silt.asm -- RIFT's SILT (machine type 38) as a genie unit. RIFT by De-Pattern (DN2-Rift),
// AGPL-3.0 (src/dnfw/rift/NOTICE.md). GENERATED from dnfw.rift.genie (unit); do not edit.

.SECTION/PM seg_pmco;

.GLOBAL wr_rift_u_silt.;
wr_rift_u_silt.:
      R0 = -0x6effff00;
      I5 = R0;                          // the hot scratch's base + WIN words (area 1)
      R0 = -0x6fffc780;
      I0 = R0;                          // the cold words' window (area 0)
      R0 = DM(0x26fc0c);
      R0 = PASS R0;
      IF EQ JUMP 0x82202d;                   // -> wr_uslt_else_1.
      R9 = DM(0x26fc04);
      R12 = 0x380;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's SILT voice (area 0)
      DM(112, I5) = R12;
      DM(113, I5) = R12;
      R0 = R0 - R0;                     // 0
      DM(3, I2) = R0;
      DM(223, I2) = R0;
      DM(9, I2) = R0;
.GLOBAL wr_uslt_else_1.;
wr_uslt_else_1.:
      R9 = DM(0x26fc04);
      R12 = 0x380;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's SILT voice (area 0)
      DM(112, I5) = R12;
      DM(113, I5) = R12;
      R9 = DM(0x26fc04);
      R12 = 0xc000;
      R12 = R9 * R12 (SSI);
      R13 = -0x6d000000;
      R12 = R13 + R12;
      DM(50, I5) = R12;
      R0 = DM(0x25c4ac);
      R0 = LSHIFT R0 BY -16;
      R1 = 0x1;
      R9 = DM(0x26fc04);
      R1 = LSHIFT R1 BY R9;
      R0 = R0 AND R1;
      DM(21, I0) = R0;
      R9 = DM(0x26fc04);
      R10 = R9 + R9;
      R12 = 0x25c48e;
      R0 = R12 + R10;
      I12 = 0x82206f;                        // return address - 1: wr_uslt_ret_2. - 1
      JUMP 0x825e0c;                         // -> wr_uslt_sub_half.
.GLOBAL wr_uslt_ret_2.;
wr_uslt_ret_2.:
      R8 = PASS R0;
      R12 = -0x8;
      F8 = FLOAT R8 BY R12;
      DM(2, I0) = R8;
      R0 = DM(0x25c4b0);
      R1 = 0x1;
      R9 = DM(0x26fc04);
      R1 = LSHIFT R1 BY R9;
      R0 = R0 AND R1;
      DM(76, I0) = R0;
      R0 = DM(21, I0);
      R1 = DM(0, I2);
      R0 = R0 OR R1;
      R1 = DM(9, I2);
      R0 = R0 OR R1;
      R1 = DM(7, I2);
      R0 = R0 OR R1;
      IF EQ JUMP 0x82211a;                   // -> wr_uslt_else_3.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      DM(44, I5) = R10;
      R0 = 0x20;
      DM(3, I5) = R0;
      R0 = -0x6dffff48;
      DM(49, I5) = R0;
      R0 = -0x6efffd1c;
      DM(45, I5) = R0;
.GLOBAL wr_uslt_vloop_4.;
wr_uslt_vloop_4.:
      R12 = DM(49, I5);
      I3 = R12;
      R10 = DM(0, I3);
      R12 = DM(44, I5);
      R10 = R12 + R10;
      R12 = 0x25c48c;
      R0 = R12 + R10;
      I12 = 0x8220c6;                        // return address - 1: wr_uslt_ret_5. - 1
      JUMP 0x825e0c;                         // -> wr_uslt_sub_half.
.GLOBAL wr_uslt_ret_5.;
wr_uslt_ret_5.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = DM(49, I5);
      I3 = R12;
      R12 = DM(1, I3);
      R4 = MIN(R4, R12);
      R5 = DM(3, I3);
      R5 = PASS R5;
      IF EQ JUMP 0x8220e3;                   // -> wr_uslt_else_6.
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      F4 = F4 * F5;
      R6 = 0x3f008312;                  // 0.5019999742507935
      F4 = F4 + F6;
      R4 = TRUNC F4;
.GLOBAL wr_uslt_else_6.;
wr_uslt_else_6.:
      R12 = DM(49, I5);
      I3 = R12;
      R12 = DM(2, I3);
      R12 = PASS R12;
      IF EQ JUMP 0x8220f7;                   // -> wr_uslt_else_7.
      R4 = R4 * R12 (SSI);
      R4 = LSHIFT R4 BY -7;
      R13 = 0x1;
      R12 = R12 - R13;
      R4 = MIN(R4, R12);
.GLOBAL wr_uslt_else_7.;
wr_uslt_else_7.:
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      R12 = DM(45, I5);
      I3 = R12;
      DM(0, I3) = R4;
      R13 = DM(49, I5);
      R12 = 0x10;
      R13 = R12 + R13;
      DM(49, I5) = R13;
      R13 = DM(45, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(45, I5) = R13;
      R0 = DM(3, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(3, I5) = R0;
      IF NE JUMP 0x8220b2;                   // -> wr_uslt_vloop_4.
.GLOBAL wr_uslt_else_3.;
wr_uslt_else_3.:
      R0 = DM(3, I2);
      R1 = 0x53494c54;
      COMP(R0, R1);
      IF EQ JUMP 0x822173;                   // -> wr_uslt_else_8.
      R0 = DM(222, I2);
      DM(0x26fe94) = R0;
      R12 = DM(112, I5);
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0xdd;
.GLOBAL wr_uslt_loop_9.;
wr_uslt_loop_9.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x822131;                   // -> wr_uslt_loop_9.
      R0 = 0x3f800000;                  // 1.0
      DM(60, I2) = R0;
      DM(62, I2) = R0;
      R0 = 0x42dc0000;                  // 110.0
      DM(61, I2) = R0;
      R0 = 0x1;
      DM(6, I2) = R0;
      R9 = DM(0x26fc04);
      R12 = 0x2545f491;
      R0 = R12 + R9;
      R12 = 0x1;
      R0 = R0 OR R12;
      DM(4, I2) = R0;
      R12 = 0x7;
      R1 = R0 * R12 (SSI);
      R12 = 0x1;
      R1 = R1 OR R12;
      DM(5, I2) = R1;
      R0 = 0x53494c54;
      DM(3, I2) = R0;
      R1 = 0x1;
      R9 = DM(0x26fc04);
      R1 = LSHIFT R1 BY R9;
      R0 = DM(0x26fe94);
      R0 = R0 AND R1;
      IF EQ JUMP 0x822173;                   // -> wr_uslt_else_10.
      R0 = 0x3000;
      DM(8, I2) = R0;
.GLOBAL wr_uslt_else_10.;
wr_uslt_else_10.:
.GLOBAL wr_uslt_else_8.;
wr_uslt_else_8.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fcd0;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R0 = PASS R0;
      IF EQ JUMP 0x82218d;                   // -> wr_uslt_else_11.
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      R0 = 0x1;
      DM(6, I2) = R0;
.GLOBAL wr_uslt_else_11.;
wr_uslt_else_11.:
      R0 = DM(21, I0);
      R0 = PASS R0;
      IF EQ JUMP 0x82219a;                   // -> wr_uslt_else_12.
      R0 = R0 - R0;                     // 0
      DM(223, I2) = R0;
      JUMP 0x82222f;                         // -> wr_uslt_fi_13.
.GLOBAL wr_uslt_else_12.;
wr_uslt_else_12.:
      R0 = DM(0, I2);
      R6 = DM(9, I2);
      R0 = R0 OR R6;
      IF EQ JUMP 0x82222f;                   // -> wr_uslt_else_14.
      R0 = DM(223, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x82221c;                   // -> wr_uslt_else_15.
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
.GLOBAL wr_uslt_loop_16.;
wr_uslt_loop_16.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP 0x8221be;                   // -> wr_uslt_loop_16.
      R0 = DM(223, I2);
      R6 = LSHIFT R0 BY -30;
      R12 = 0x3fffffff;
      R0 = R0 AND R12;
      R12 = 0x37800000;                 // 1.52587890625e-05
      COMP(F7, F12);
      IF GE JUMP 0x82220a;                   // -> wr_uslt_else_17.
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
      IF GT JUMP 0x822203;                   // -> wr_uslt_else_18.
      R11 = 0x1;
      R0 = R11 + R0;
      R6 = PASS R6;
      IF EQ JUMP 0x822200;                   // -> wr_uslt_else_19.
      R0 = 0x1;
.GLOBAL wr_uslt_else_19.;
wr_uslt_else_19.:
      JUMP 0x822207;                         // -> wr_uslt_fi_20.
.GLOBAL wr_uslt_else_18.;
wr_uslt_else_18.:
      R11 = 0x8;
      R0 = R11 + R0;
.GLOBAL wr_uslt_fi_20.;
wr_uslt_fi_20.:
      JUMP 0x82220c;                         // -> wr_uslt_fi_21.
.GLOBAL wr_uslt_else_17.;
wr_uslt_else_17.:
      R0 = 0x1;
.GLOBAL wr_uslt_fi_21.;
wr_uslt_fi_21.:
      DM(223, I2) = R0;
      R12 = 0x200;
      COMP(R0, R12);
      IF LE JUMP 0x822219;                   // -> wr_uslt_else_22.
      R0 = 0x1;
      DM(6, I2) = R0;
.GLOBAL wr_uslt_else_22.;
wr_uslt_else_22.:
      JUMP 0x82222f;                         // -> wr_uslt_fi_23.
.GLOBAL wr_uslt_else_15.;
wr_uslt_else_15.:
      R10 = DM(0x26fc04);
      R0 = 0x1;
      R0 = LSHIFT R0 BY R10;
      R11 = DM(0x25c4b0);
      R0 = R0 AND R11;
      IF EQ JUMP 0x82222f;                   // -> wr_uslt_else_24.
      R0 = 0x1;
      DM(223, I2) = R0;
.GLOBAL wr_uslt_else_24.;
wr_uslt_else_24.:
.GLOBAL wr_uslt_fi_23.;
wr_uslt_fi_23.:
.GLOBAL wr_uslt_else_14.;
wr_uslt_else_14.:
.GLOBAL wr_uslt_fi_13.;
wr_uslt_fi_13.:
      R0 = DM(21, I0);
      R0 = PASS R0;
      IF EQ JUMP 0x8222e0;                   // -> wr_uslt_else_25.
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
      I12 = 0x822254;                        // return address - 1: wr_uslt_ret_26. - 1
      JUMP 0x825e0c;                         // -> wr_uslt_sub_half.
.GLOBAL wr_uslt_ret_26.;
wr_uslt_ret_26.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      R5 = 0x3c010204;                  // 0.007874015718698502
      F4 = F4 * F5;
      DM(-1, I0) = R4;
      R0 = DM(8, I2);
      R1 = 0x3000;
      COMP(R0, R1);
      IF GE JUMP 0x822280;                   // -> wr_uslt_else_27.
      R0 = DM(2, I0);
      DM(10, I2) = R0;
      R0 = DM(-1, I0);
      DM(11, I2) = R0;
      R0 = 0x1;
      DM(9, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(12, I2) = R0;
      JUMP 0x8222e0;                         // -> wr_uslt_fi_28.
.GLOBAL wr_uslt_else_27.;
wr_uslt_else_27.:
      R0 = DM(7, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x822298;                   // -> wr_uslt_else_29.
      R0 = DM(2, I0);
      DM(10, I2) = R0;
      R0 = DM(-1, I0);
      DM(11, I2) = R0;
      R0 = 0x1;
      DM(9, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(12, I2) = R0;
      JUMP 0x8222e0;                         // -> wr_uslt_fi_30.
.GLOBAL wr_uslt_else_29.;
wr_uslt_else_29.:
      R0 = DM(6, I2);
      R0 = PASS R0;
      IF NE JUMP 0x8222d2;                   // -> wr_uslt_else_31.
      R0 = DM(64, I2);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = DM(145, I5);
      COMP(F0, F1);
      IF EQ JUMP 0x8222c1;                   // -> wr_uslt_else_32.
      R0 = 0x1;
      DM(7, I2) = R0;
      R0 = DM(2, I0);
      DM(10, I2) = R0;
      R0 = DM(-1, I0);
      DM(11, I2) = R0;
      R0 = 0x1;
      DM(9, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(12, I2) = R0;
      JUMP 0x8222cf;                         // -> wr_uslt_fi_33.
.GLOBAL wr_uslt_else_32.;
wr_uslt_else_32.:
      R0 = DM(2, I0);
      DM(28, I0) = R0;
      R0 = DM(-1, I0);
      DM(27, I0) = R0;
      I12 = 0x8222ce;                        // return address - 1: wr_uslt_rret_34. - 1
      JUMP 0x822407;                         // -> wr_uslt_rt_s_strike.
.GLOBAL wr_uslt_rret_34.;
wr_uslt_rret_34.:
.GLOBAL wr_uslt_fi_33.;
wr_uslt_fi_33.:
      JUMP 0x8222e0;                         // -> wr_uslt_fi_35.
.GLOBAL wr_uslt_else_31.;
wr_uslt_else_31.:
      R0 = DM(2, I0);
      DM(28, I0) = R0;
      R0 = DM(-1, I0);
      DM(27, I0) = R0;
      I12 = 0x8222df;                        // return address - 1: wr_uslt_rret_36. - 1
      JUMP 0x822407;                         // -> wr_uslt_rt_s_strike.
.GLOBAL wr_uslt_rret_36.;
wr_uslt_rret_36.:
.GLOBAL wr_uslt_fi_35.;
wr_uslt_fi_35.:
.GLOBAL wr_uslt_fi_30.;
wr_uslt_fi_30.:
.GLOBAL wr_uslt_fi_28.;
wr_uslt_fi_28.:
.GLOBAL wr_uslt_else_25.;
wr_uslt_else_25.:
      R0 = DM(76, I0);
      R0 = PASS R0;
      IF EQ JUMP 0x8222f7;                   // -> wr_uslt_else_37.
      R0 = DM(9, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x8222f4;                   // -> wr_uslt_else_38.
      R0 = 0x1;
      DM(12, I2) = R0;
      JUMP 0x8222f7;                         // -> wr_uslt_fi_39.
.GLOBAL wr_uslt_else_38.;
wr_uslt_else_38.:
      R0 = R0 - R0;                     // 0
      DM(13, I2) = R0;
.GLOBAL wr_uslt_fi_39.;
wr_uslt_fi_39.:
.GLOBAL wr_uslt_else_37.;
wr_uslt_else_37.:
      R0 = R0 - R0;                     // 0
      DM(23, I5) = R0;
      R0 = DM(7, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x82231a;                   // -> wr_uslt_else_40.
      R0 = R0 - R0;                     // 0
      DM(7, I2) = R0;
      R0 = 0x1;
      DM(23, I5) = R0;
      I12 = 0x82230c;                        // return address - 1: wr_uslt_rret_41. - 1
      JUMP 0x8226cf;                         // -> wr_uslt_rt_s_render.
.GLOBAL wr_uslt_rret_41.;
wr_uslt_rret_41.:
      R0 = 0x1;
      DM(6, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(8, I2) = R0;
      DM(222, I2) = R0;
      JUMP 0x8223a6;                         // -> wr_uslt_fi_42.
.GLOBAL wr_uslt_else_40.;
wr_uslt_else_40.:
      R0 = DM(8, I2);
      R1 = 0x3000;
      COMP(R0, R1);
      IF GE JUMP 0x822359;                   // -> wr_uslt_else_43.
      R9 = DM(8, I2);
      R12 = LSHIFT R9 BY 2;
      R11 = DM(50, I5);
      R12 = R11 + R12;
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0x200;
.GLOBAL wr_uslt_loop_44.;
wr_uslt_loop_44.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x822330;                   // -> wr_uslt_loop_44.
      R9 = DM(8, I2);
      R12 = 0x200;
      R9 = R12 + R9;
      DM(8, I2) = R9;
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_uslt_loop_45.;
wr_uslt_loop_45.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x822351;                   // -> wr_uslt_loop_45.
      JUMP 0x8223a6;                         // -> wr_uslt_fi_46.
.GLOBAL wr_uslt_else_43.;
wr_uslt_else_43.:
      R0 = -0x1;
      DM(222, I2) = R0;
      R0 = DM(9, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x82237e;                   // -> wr_uslt_else_47.
      R0 = R0 - R0;                     // 0
      DM(9, I2) = R0;
      R0 = DM(10, I2);
      DM(28, I0) = R0;
      R0 = DM(11, I2);
      DM(27, I0) = R0;
      I12 = 0x822374;                        // return address - 1: wr_uslt_rret_48. - 1
      JUMP 0x822407;                         // -> wr_uslt_rt_s_strike.
.GLOBAL wr_uslt_rret_48.;
wr_uslt_rret_48.:
      R0 = DM(12, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x82237e;                   // -> wr_uslt_else_49.
      R0 = R0 - R0;                     // 0
      DM(13, I2) = R0;
.GLOBAL wr_uslt_else_49.;
wr_uslt_else_49.:
.GLOBAL wr_uslt_else_47.;
wr_uslt_else_47.:
      R0 = DM(6, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x8223a0;                   // -> wr_uslt_else_50.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_uslt_loop_51.;
wr_uslt_loop_51.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x822398;                   // -> wr_uslt_loop_51.
      JUMP 0x8223a6;                         // -> wr_uslt_fi_52.
.GLOBAL wr_uslt_else_50.;
wr_uslt_else_50.:
      I12 = 0x8223a5;                        // return address - 1: wr_uslt_rret_53. - 1
      JUMP 0x8226cf;                         // -> wr_uslt_rt_s_render.
.GLOBAL wr_uslt_rret_53.;
wr_uslt_rret_53.:
.GLOBAL wr_uslt_fi_52.;
wr_uslt_fi_52.:
.GLOBAL wr_uslt_fi_46.;
wr_uslt_fi_46.:
.GLOBAL wr_uslt_fi_42.;
wr_uslt_fi_42.:
      R0 = DM(6, I2);
      R1 = 0x1;
      R0 = R1 - R0;
      DM(0, I2) = R0;
      R9 = DM(0x26fc04);
      R12 = 0x380;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's SILT voice (area 0)
      DM(112, I5) = R12;
      DM(113, I5) = R12;
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x822400;                   // -> wr_uslt_else_54.
      R0 = DM(223, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x822400;                   // -> wr_uslt_else_55.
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
.GLOBAL wr_uslt_loop_56.;
wr_uslt_loop_56.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP 0x8223e4;                   // -> wr_uslt_loop_56.
      R12 = 0x3b800000;                 // 0.00390625
      COMP(F7, F12);
      IF LT JUMP 0x822400;                   // -> wr_uslt_else_57.
      R0 = DM(223, I2);
      R12 = 0x40000000;
      R0 = R0 OR R12;
      DM(223, I2) = R0;
.GLOBAL wr_uslt_else_57.;
wr_uslt_else_57.:
.GLOBAL wr_uslt_else_55.;
wr_uslt_else_55.:
.GLOBAL wr_uslt_else_54.;
wr_uslt_else_54.:
      R12 = DM(0x26fc08);
      I12 = R12;
      JUMP (M14, I12);                  // back to the RIFT walk
.GLOBAL wr_uslt_rt_s_strike.;
wr_uslt_rt_s_strike.:
      DM(-64, I5) = I12;                // the return address, in its own word
      R0 = DM(28, I0);
      R1 = 0x428a0000;                  // 69.0
      F0 = F0 - F1;
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      I12 = 0x822418;                        // return address - 1: wr_uslt_ret_58. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_58.;
wr_uslt_ret_58.:
      R1 = 0x43dc0000;                  // 440.0
      F0 = F1 * F0;
      DM(61, I2) = R0;
      R0 = DM(27, I0);
      DM(62, I2) = R0;
      R0 = 0x1;
      DM(13, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(6, I2) = R0;
      DM(52, I2) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(55, I2) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(54, I2) = R0;
      DM(58, I2) = R0;
      DM(59, I2) = R0;
      R0 = DM(145, I5);
      R0 = TRUNC F0;
      DM(64, I2) = R0;
      R0 = DM(146, I5);
      R0 = TRUNC F0;
      DM(65, I2) = R0;
      R0 = DM(147, I5);
      R0 = TRUNC F0;
      DM(66, I2) = R0;
      R0 = DM(148, I5);
      R0 = TRUNC F0;
      DM(67, I2) = R0;
      R0 = DM(149, I5);
      R0 = TRUNC F0;
      DM(68, I2) = R0;
      R0 = DM(150, I5);
      R0 = TRUNC F0;
      DM(69, I2) = R0;
      R0 = DM(151, I5);
      R0 = TRUNC F0;
      DM(70, I2) = R0;
      R0 = DM(152, I5);
      R0 = TRUNC F0;
      DM(71, I2) = R0;
      R0 = DM(137, I5);
      DM(103, I5) = R0;
      R0 = 0x8;
      DM(3, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(47, I5) = R0;
.GLOBAL wr_uslt_vloop_59.;
wr_uslt_vloop_59.:
      R9 = DM(47, I5);
      R9 = LSHIFT R9 BY 2;
      R12 = DM(113, I5);
      R12 = R12 + R9;
      I3 = R12;
      R12 = -0x6efffb0c;
      R12 = R12 + R9;
      I4 = R12;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x82249d;                        // return address - 1: wr_uslt_ret_60. - 1
      JUMP 0x825e67;                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_60.;
wr_uslt_ret_60.:
      DM(11, I0) = R0;
      R0 = DM(67, I2);
      R0 = PASS R0;
      IF NE JUMP 0x8224b2;                   // -> wr_uslt_else_61.
      R0 = DM(11, I0);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      DM(8, I0) = R0;
      JUMP 0x82251d;                         // -> wr_uslt_fi_62.
.GLOBAL wr_uslt_else_61.;
wr_uslt_else_61.:
      R0 = DM(67, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x8224c2;                   // -> wr_uslt_else_63.
      R0 = DM(11, I0);
      DM(8, I0) = R0;
      JUMP 0x82251d;                         // -> wr_uslt_fi_64.
.GLOBAL wr_uslt_else_63.;
wr_uslt_else_63.:
      R0 = DM(67, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x8224f3;                   // -> wr_uslt_else_65.
      R12 = DM(47, I5);
      R12 = LSHIFT R12 BY 2;
      R13 = -0x6dffffa0;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(43, I0) = R0;
      R0 = DM(11, I0);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x3ecccccd;                  // 0.4000000059604645
      F0 = F1 * F0;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F1 + F0;
      R1 = DM(43, I0);
      F0 = F0 * F1;
      DM(8, I0) = R0;
      JUMP 0x82251d;                         // -> wr_uslt_fi_66.
.GLOBAL wr_uslt_else_65.;
wr_uslt_else_65.:
      R0 = DM(11, I0);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      DM(79, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP 0x822507;                   // -> wr_uslt_else_67.
      R0 = R0 - R0;                     // 0.0
      DM(8, I0) = R0;
      JUMP 0x82251d;                         // -> wr_uslt_fi_68.
.GLOBAL wr_uslt_else_67.;
wr_uslt_else_67.:
      R0 = DM(79, I5);
      I12 = 0x82250f;                        // return address - 1: wr_uslt_ret_69. - 1
      JUMP 0x825e8a;                         // -> wr_uslt_sub_s_log2.
.GLOBAL wr_uslt_ret_69.;
wr_uslt_ret_69.:
      R1 = 0x3f333333;                  // 0.699999988079071
      F0 = F1 * F0;
      I12 = 0x82251a;                        // return address - 1: wr_uslt_ret_70. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_70.;
wr_uslt_ret_70.:
      DM(8, I0) = R0;
.GLOBAL wr_uslt_fi_68.;
wr_uslt_fi_68.:
.GLOBAL wr_uslt_fi_66.;
wr_uslt_fi_66.:
.GLOBAL wr_uslt_fi_64.;
wr_uslt_fi_64.:
.GLOBAL wr_uslt_fi_62.;
wr_uslt_fi_62.:
      R0 = DM(103, I5);
      R1 = 0x3fc48912;                  // 1.535433053970337
      F0 = F0 * F1;
      R1 = 0x40a00000;                  // 5.0
      F0 = F1 + F0;
      R1 = DM(8, I0);
      F0 = F1 * F0;
      DM(-1, I5) = R0;
      R0 = DM(70, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x822568;                   // -> wr_uslt_else_71.
      R0 = DM(103, I5);
      R1 = 0x428c0000;                  // 70.0
      COMP(F0, F1);
      IF LE JUMP 0x822565;                   // -> wr_uslt_else_72.
      R0 = DM(-1, I5);
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x82255b;                   // -> wr_uslt_else_73.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_uslt_else_73.;
wr_uslt_else_73.:
      F0 = PASS F14;
      DM(-1, I5) = R0;
      R1 = 0x42c80000;                  // 100.0
      F0 = F0 * F1;
      DM(-1, I5) = R0;
.GLOBAL wr_uslt_else_72.;
wr_uslt_else_72.:
      JUMP 0x8225cb;                         // -> wr_uslt_fi_74.
.GLOBAL wr_uslt_else_71.;
wr_uslt_else_71.:
      R0 = DM(70, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x822597;                   // -> wr_uslt_else_75.
      R0 = DM(-1, I5);
      R1 = 0x3ca3d70a;                  // 0.019999999552965164
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x82258a;                   // -> wr_uslt_else_76.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_uslt_else_76.;
wr_uslt_else_76.:
      F0 = PASS F14;
      DM(-1, I5) = R0;
      R1 = 0x42480000;                  // 50.0
      F0 = F0 * F1;
      DM(-1, I5) = R0;
      JUMP 0x8225cb;                         // -> wr_uslt_fi_77.
.GLOBAL wr_uslt_else_75.;
wr_uslt_else_75.:
      R0 = DM(70, I2);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x8225cb;                   // -> wr_uslt_else_78.
      R12 = DM(47, I5);
      R12 = LSHIFT R12 BY 2;
      R13 = -0x6dffff80;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(86, I0) = R0;
      R0 = DM(-1, I5);
      R1 = 0x3e4ccccd;                  // 0.20000000298023224
      F0 = F0 * F1;
      R1 = DM(103, I5);
      R2 = 0x3c800000;                  // 0.015625
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = MIN(F2, F1);
      R2 = DM(86, I0);
      F1 = F2 * F1;
      F0 = F0 + F1;
      DM(-1, I5) = R0;
.GLOBAL wr_uslt_else_78.;
wr_uslt_else_78.:
.GLOBAL wr_uslt_fi_77.;
wr_uslt_fi_77.:
.GLOBAL wr_uslt_fi_74.;
wr_uslt_fi_74.:
      R0 = DM(-1, I5);
      DM(148, I3) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(140, I3) = R0;
      I12 = 0x8225d9;                        // return address - 1: wr_uslt_ret_79. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_79.;
wr_uslt_ret_79.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(143, I5);
      R2 = 0x3c010204;                  // 0.007874015718698502
      F1 = F1 * F2;
      R2 = 0x3d0f5c29;                  // 0.03500000014901161
      F1 = F1 * F2;
      R2 = 0x3b03126f;                  // 0.0020000000949949026
      F1 = F2 + F1;
      R2 = DM(124, I5);
      R3 = 0x3c010204;                  // 0.007874015718698502
      F2 = F2 * F3;
      R3 = 0x3f800000;                  // 1.0
      F2 = F3 - F2;
      R3 = 0x3ca3d70a;                  // 0.019999999552965164
      F2 = F2 * F3;
      F1 = F1 + F2;
      F0 = F1 * F0;
      DM(196, I3) = R0;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      R0 = TRUNC F0;
      R12 = R12 - R12;                  // 0
      R0 = R12 - R0;
      DM(204, I3) = R0;
      R9 = DM(47, I5);
      R12 = 0x1;
      R9 = R12 + R9;
      DM(47, I5) = R9;
      R0 = DM(3, I5);
      R0 = R0 - R12;
      DM(3, I5) = R0;
      IF NE JUMP 0x822486;                   // -> wr_uslt_vloop_59.
      R0 = DM(65, I2);
      R1 = 0x5;
      COMP(R0, R1);
      IF NE JUMP 0x82263a;                   // -> wr_uslt_else_80.
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(62, I2);
      F0 = F0 * F1;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F1 + F0;
      DM(63, I2) = R0;
      JUMP 0x822697;                         // -> wr_uslt_fi_81.
.GLOBAL wr_uslt_else_80.;
wr_uslt_else_80.:
      R0 = DM(65, I2);
      R1 = 0x7;
      COMP(R0, R1);
      IF NE JUMP 0x822653;                   // -> wr_uslt_else_82.
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(62, I2);
      F0 = F0 * F1;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F1 + F0;
      DM(63, I2) = R0;
      JUMP 0x822697;                         // -> wr_uslt_fi_83.
.GLOBAL wr_uslt_else_82.;
wr_uslt_else_82.:
      R0 = DM(64, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x822694;                   // -> wr_uslt_else_84.
      R0 = DM(65, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x822675;                   // -> wr_uslt_else_85.
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(62, I2);
      F0 = F0 * F1;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F1 + F0;
      DM(63, I2) = R0;
      JUMP 0x822691;                         // -> wr_uslt_fi_86.
.GLOBAL wr_uslt_else_85.;
wr_uslt_else_85.:
      R0 = DM(65, I2);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0x82268e;                   // -> wr_uslt_else_87.
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(62, I2);
      F0 = F0 * F1;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F1 + F0;
      DM(63, I2) = R0;
      JUMP 0x822691;                         // -> wr_uslt_fi_88.
.GLOBAL wr_uslt_else_87.;
wr_uslt_else_87.:
      R0 = R0 - R0;                     // 0.0
      DM(63, I2) = R0;
.GLOBAL wr_uslt_fi_88.;
wr_uslt_fi_88.:
.GLOBAL wr_uslt_fi_86.;
wr_uslt_fi_86.:
      JUMP 0x822697;                         // -> wr_uslt_fi_89.
.GLOBAL wr_uslt_else_84.;
wr_uslt_else_84.:
      R0 = R0 - R0;                     // 0.0
      DM(63, I2) = R0;
.GLOBAL wr_uslt_fi_89.;
wr_uslt_fi_89.:
.GLOBAL wr_uslt_fi_83.;
wr_uslt_fi_83.:
.GLOBAL wr_uslt_fi_81.;
wr_uslt_fi_81.:
      R0 = R0 - R0;                     // 0.0
      DM(36, I2) = R0;
      I12 = 0x82269f;                        // return address - 1: wr_uslt_ret_90. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_90.;
wr_uslt_ret_90.:
      R1 = DM(133, I5);
      R2 = DM(143, I5);
      F1 = F1 + F2;
      R2 = 0x3b4e69a0;                  // 0.0031496062874794006
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(130, I5);
      R2 = 0x3c010204;                  // 0.007874015718698502
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 - F1;
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      R2 = 0x3d23d70a;                  // 0.03999999910593033
      F1 = F2 + F1;
      F0 = F1 * F0;
      DM(60, I2) = R0;
      I12 = DM(-64, I5);
      JUMP (M14, I12);
.GLOBAL wr_uslt_rt_s_render.;
wr_uslt_rt_s_render.:
      DM(-63, I5) = I12;                // the return address, in its own word
      R0 = DM(52, I2);
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 + F1;
      DM(-32, I0) = R0;
      R0 = DM(13, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x8227c3;                   // -> wr_uslt_else_91.
      R0 = DM(68, I2);
      R0 = PASS R0;
      IF LE JUMP 0x8227c3;                   // -> wr_uslt_else_92.
      R0 = DM(-32, I0);
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      COMP(F0, F1);
      IF LE JUMP 0x8227c3;                   // -> wr_uslt_else_93.
      R0 = DM(68, I2);
      R1 = 0x4;
      COMP(R0, R1);
      IF GE JUMP 0x822732;                   // -> wr_uslt_else_94.
      R0 = DM(68, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x822709;                   // -> wr_uslt_else_95.
      R0 = 0x3e800000;                  // 0.25
      DM(32, I0) = R0;
      JUMP 0x82271f;                         // -> wr_uslt_fi_96.
.GLOBAL wr_uslt_else_95.;
wr_uslt_else_95.:
      R0 = DM(68, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x82271a;                   // -> wr_uslt_else_97.
      R0 = 0x3f000000;                  // 0.5
      DM(32, I0) = R0;
      JUMP 0x82271f;                         // -> wr_uslt_fi_98.
.GLOBAL wr_uslt_else_97.;
wr_uslt_else_97.:
      R0 = 0x3f800000;                  // 1.0
      DM(32, I0) = R0;
.GLOBAL wr_uslt_fi_98.;
wr_uslt_fi_98.:
.GLOBAL wr_uslt_fi_96.;
wr_uslt_fi_96.:
      R0 = 0x42f00000;                  // 120.0
      I12 = 0x822727;                        // return address - 1: wr_uslt_ret_99. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_99.;
wr_uslt_ret_99.:
      R1 = 0x42700000;                  // 60.0
      F0 = F1 * F0;
      R1 = DM(32, I0);
      F0 = F0 * F1;
      DM(60, I2) = R0;
.GLOBAL wr_uslt_else_94.;
wr_uslt_else_94.:
      R0 = DM(36, I2);
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 + F1;
      DM(36, I2) = R0;
      R1 = DM(60, I2);
      COMP(F0, F1);
      IF LT JUMP 0x8227c3;                   // -> wr_uslt_else_100.
      R0 = DM(36, I2);
      R1 = DM(60, I2);
      F0 = F0 - F1;
      DM(36, I2) = R0;
      R0 = 0x3a2ec33e;                  // 0.0006666666595265269
      DM(-32, I0) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(55, I2) = R0;
      R0 = 0x8;
      DM(4, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(47, I5) = R0;
.GLOBAL wr_uslt_vloop_101.;
wr_uslt_vloop_101.:
      R9 = DM(47, I5);
      R9 = LSHIFT R9 BY 2;
      R12 = DM(113, I5);
      R12 = R12 + R9;
      I3 = R12;
      R12 = -0x6efffb0c;
      R12 = R12 + R9;
      I4 = R12;
      R0 = DM(196, I3);
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      R0 = TRUNC F0;
      R12 = R12 - R12;                  // 0
      R0 = R12 - R0;
      DM(204, I3) = R0;
      R9 = DM(47, I5);
      R12 = 0x1;
      R9 = R12 + R9;
      DM(47, I5) = R9;
      R0 = DM(4, I5);
      R0 = R0 - R12;
      DM(4, I5) = R0;
      IF NE JUMP 0x822758;                   // -> wr_uslt_vloop_101.
      R0 = DM(68, I2);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0x8227c3;                   // -> wr_uslt_else_102.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x822797;                        // return address - 1: wr_uslt_ret_103. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_103.;
wr_uslt_ret_103.:
      R1 = DM(133, I5);
      R2 = DM(143, I5);
      F1 = F1 + F2;
      R2 = 0x3b4e69a0;                  // 0.0031496062874794006
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(130, I5);
      R2 = 0x3c010204;                  // 0.007874015718698502
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 - F1;
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      R2 = 0x3d23d70a;                  // 0.03999999910593033
      F1 = F2 + F1;
      F0 = F1 * F0;
      DM(60, I2) = R0;
.GLOBAL wr_uslt_else_102.;
wr_uslt_else_102.:
.GLOBAL wr_uslt_else_100.;
wr_uslt_else_100.:
.GLOBAL wr_uslt_else_93.;
wr_uslt_else_93.:
.GLOBAL wr_uslt_else_92.;
wr_uslt_else_92.:
.GLOBAL wr_uslt_else_91.;
wr_uslt_else_91.:
      R0 = DM(-32, I0);
      DM(52, I2) = R0;
      R0 = DM(121, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(-8, I0) = R0;
      R0 = DM(122, I5);
      F0 = F0 * F1;
      DM(-12, I0) = R0;
      R0 = DM(123, I5);
      F0 = F0 * F1;
      DM(56, I5) = R0;
      R0 = DM(124, I5);
      F0 = F0 * F1;
      DM(-23, I0) = R0;
      R0 = DM(125, I5);
      F0 = F0 * F1;
      DM(-26, I0) = R0;
      R0 = DM(126, I5);
      F0 = F0 * F1;
      DM(-7, I0) = R0;
      R0 = DM(127, I5);
      F0 = F0 * F1;
      DM(-29, I0) = R0;
      R0 = DM(128, I5);
      F0 = F0 * F1;
      DM(-9, I5) = R0;
      R0 = DM(129, I5);
      F0 = F0 * F1;
      DM(74, I5) = R0;
      R0 = DM(130, I5);
      F0 = F0 * F1;
      DM(-17, I0) = R0;
      R0 = DM(131, I5);
      F0 = F0 * F1;
      DM(-19, I0) = R0;
      R0 = DM(132, I5);
      F0 = F0 * F1;
      DM(29, I0) = R0;
      R0 = DM(133, I5);
      F0 = F0 * F1;
      DM(24, I0) = R0;
      R0 = DM(134, I5);
      F0 = F0 * F1;
      DM(101, I5) = R0;
      R0 = DM(135, I5);
      F0 = F0 * F1;
      DM(-27, I5) = R0;
      R0 = DM(136, I5);
      F0 = F0 * F1;
      DM(-14, I0) = R0;
      R0 = DM(137, I5);
      F0 = F0 * F1;
      DM(103, I5) = R0;
      R0 = DM(138, I5);
      F0 = F0 * F1;
      DM(114, I5) = R0;
      R0 = DM(139, I5);
      F0 = F0 * F1;
      DM(37, I0) = R0;
      R0 = DM(140, I5);
      F0 = F0 * F1;
      DM(44, I0) = R0;
      R0 = DM(141, I5);
      F0 = F0 * F1;
      DM(107, I0) = R0;
      R0 = DM(142, I5);
      F0 = F0 * F1;
      DM(30, I5) = R0;
      R0 = DM(143, I5);
      F0 = F0 * F1;
      DM(71, I0) = R0;
      R0 = DM(144, I5);
      F0 = F0 * F1;
      DM(-31, I0) = R0;
      R0 = DM(-23, I0);
      R1 = 0x3f0ccccd;                  // 0.550000011920929
      COMP(F0, F1);
      IF LE JUMP 0x822878;                   // -> wr_uslt_else_104.
      R0 = DM(-23, I0);
      R1 = 0x3f0ccccd;                  // 0.550000011920929
      F0 = F0 - F1;
      R1 = 0x400e38e4;                  // 2.222222328186035
      F0 = F0 * F1;
      DM(-5, I0) = R0;
      JUMP 0x82287b;                         // -> wr_uslt_fi_105.
.GLOBAL wr_uslt_else_104.;
wr_uslt_else_104.:
      R0 = R0 - R0;                     // 0.0
      DM(-5, I0) = R0;
.GLOBAL wr_uslt_fi_105.;
wr_uslt_fi_105.:
      R0 = DM(-23, I0);
      R1 = 0x3f0ccccd;                  // 0.550000011920929
      COMP(F0, F1);
      IF GE JUMP 0x822893;                   // -> wr_uslt_else_106.
      R0 = 0x3f0ccccd;                  // 0.550000011920929
      R1 = DM(-23, I0);
      F0 = F0 - F1;
      R1 = 0x3fe8ba2f;                  // 1.8181818723678589
      F0 = F0 * F1;
      DM(4, I0) = R0;
      JUMP 0x822896;                         // -> wr_uslt_fi_107.
.GLOBAL wr_uslt_else_106.;
wr_uslt_else_106.:
      R0 = R0 - R0;                     // 0.0
      DM(4, I0) = R0;
.GLOBAL wr_uslt_fi_107.;
wr_uslt_fi_107.:
      R0 = R0 - R0;                     // 0.0
      DM(26, I0) = R0;
      DM(108, I5) = R0;
      DM(-10, I0) = R0;
      DM(39, I5) = R0;
      DM(52, I0) = R0;
      DM(-13, I0) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(60, I0) = R0;
      DM(-3, I0) = R0;
      R1 = DM(101, I5);
      F0 = F0 - F1;
      DM(-25, I0) = R0;
      R0 = DM(69, I2);
      R0 = PASS R0;
      IF NE JUMP 0x8228c0;                   // -> wr_uslt_else_108.
      R0 = 0x40400000;                  // 3.0
      DM(23, I0) = R0;
      JUMP 0x8228d6;                         // -> wr_uslt_fi_109.
.GLOBAL wr_uslt_else_108.;
wr_uslt_else_108.:
      R0 = DM(69, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x8228d1;                   // -> wr_uslt_else_110.
      R0 = 0x3e99999a;                  // 0.30000001192092896
      DM(23, I0) = R0;
      JUMP 0x8228d6;                         // -> wr_uslt_fi_111.
.GLOBAL wr_uslt_else_110.;
wr_uslt_else_110.:
      R0 = 0x3f800000;                  // 1.0
      DM(23, I0) = R0;
.GLOBAL wr_uslt_fi_111.;
wr_uslt_fi_111.:
.GLOBAL wr_uslt_fi_109.;
wr_uslt_fi_109.:
      R0 = DM(-25, I0);
      R1 = DM(-25, I0);
      F0 = F0 * F1;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F0 * F1;
      R1 = 0x3b83126f;                  // 0.004000000189989805
      F0 = F1 + F0;
      R1 = DM(23, I0);
      F0 = F0 * F1;
      DM(104, I0) = R0;
      R0 = DM(-17, I0);
      R1 = 0x3e8f5c29;                  // 0.2800000011920929
      F0 = F0 * F1;
      R1 = 0x3d23d70a;                  // 0.03999999910593033
      F0 = F1 + F0;
      R1 = 0x3ecccccd;                  // 0.4000000059604645
      R2 = DM(62, I2);
      F1 = F1 * F2;
      R2 = 0x3f19999a;                  // 0.6000000238418579
      F1 = F2 + F1;
      F0 = F0 * F1;
      DM(-16, I0) = R0;
      R0 = DM(-7, I0);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 * F1;
      R1 = 0x3cf5c28f;                  // 0.029999999329447746
      F0 = F1 + F0;
      DM(-11, I0) = R0;
      R0 = 0x1;
      DM(-4, I0) = R0;
      R0 = DM(13, I2);
      R0 = PASS R0;
      IF NE JUMP 0x822926;                   // -> wr_uslt_else_112.
      R0 = DM(-32, I0);
      R1 = 0x3d4ccccd;                  // 0.05000000074505806
      COMP(F0, F1);
      IF LT JUMP 0x822926;                   // -> wr_uslt_else_113.
      R0 = R0 - R0;                     // 0
      DM(-4, I0) = R0;
.GLOBAL wr_uslt_else_113.;
wr_uslt_else_113.:
.GLOBAL wr_uslt_else_112.;
wr_uslt_else_112.:
      R0 = DM(65, I2);
      R0 = PASS R0;
      IF NE JUMP 0x822942;                   // -> wr_uslt_else_114.
      R0 = DM(-4, I0);
      R0 = PASS R0;
      IF EQ JUMP 0x82293b;                   // -> wr_uslt_else_115.
      R0 = DM(-16, I0);
      DM(108, I5) = R0;
      JUMP 0x82293f;                         // -> wr_uslt_fi_116.
.GLOBAL wr_uslt_else_115.;
wr_uslt_else_115.:
      R0 = R0 - R0;                     // 0.0
      DM(108, I5) = R0;
.GLOBAL wr_uslt_fi_116.;
wr_uslt_fi_116.:
      JUMP 0x822cfd;                         // -> wr_uslt_fi_117.
.GLOBAL wr_uslt_else_114.;
wr_uslt_else_114.:
      R0 = DM(65, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x82299a;                   // -> wr_uslt_else_118.
      R0 = 0x41100000;                  // 9.0
      DM(116, I5) = R0;
      R12 = DM(112, I5);
      R9 = 0x1c8;
      R12 = R12 + R9;
      I0 = R12;
      I12 = 0x82295e;                        // return address - 1: wr_uslt_rret_119. - 1
      JUMP 0x825c3b;                         // -> wr_uslt_rt_s_wand1_1.
.GLOBAL wr_uslt_rret_119.;
wr_uslt_rret_119.:
      R12 = -0x6fffc780;
      I0 = R12;                         // the cold words' window (area 0)
      R0 = DM(-4, I0);
      R0 = PASS R0;
      IF EQ JUMP 0x822980;                   // -> wr_uslt_else_120.
      R0 = 0x3f19999a;                  // 0.6000000238418579
      R1 = DM(114, I2);
      F0 = F0 * F1;
      R1 = 0x3f333333;                  // 0.699999988079071
      F0 = F1 + F0;
      R1 = DM(-16, I0);
      F0 = F1 * F0;
      DM(108, I5) = R0;
      JUMP 0x822984;                         // -> wr_uslt_fi_121.
.GLOBAL wr_uslt_else_120.;
wr_uslt_else_120.:
      R0 = R0 - R0;                     // 0.0
      DM(108, I5) = R0;
.GLOBAL wr_uslt_fi_121.;
wr_uslt_fi_121.:
      R0 = 0x3e4ccccd;                  // 0.20000000298023224
      R1 = DM(114, I2);
      F0 = F0 * F1;
      R1 = 0x3eb33333;                  // 0.3499999940395355
      F0 = F1 + F0;
      DM(-10, I0) = R0;
      R0 = 0x3e800000;                  // 0.25
      DM(52, I0) = R0;
      JUMP 0x822cfd;                         // -> wr_uslt_fi_122.
.GLOBAL wr_uslt_else_118.;
wr_uslt_else_118.:
      R0 = DM(65, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x8229ea;                   // -> wr_uslt_else_123.
      R0 = DM(-32, I0);
      R1 = DM(-11, I0);
      COMP(F0, F1);
      IF GE JUMP 0x8229b7;                   // -> wr_uslt_else_124.
      R0 = DM(-16, I0);
      R1 = 0x3fa66666;                  // 1.2999999523162842
      F0 = F0 * F1;
      DM(108, I5) = R0;
      JUMP 0x8229bb;                         // -> wr_uslt_fi_125.
.GLOBAL wr_uslt_else_124.;
wr_uslt_else_124.:
      R0 = R0 - R0;                     // 0.0
      DM(108, I5) = R0;
.GLOBAL wr_uslt_fi_125.;
wr_uslt_fi_125.:
      R0 = 0x3e19999a;                  // 0.15000000596046448
      DM(-10, I0) = R0;
      R0 = DM(-32, I0);
      R1 = DM(-11, I0);
      COMP(F0, F1);
      IF LT JUMP 0x8229e7;                   // -> wr_uslt_else_126.
      R0 = DM(-32, I0);
      R1 = DM(-11, I0);
      F0 = F0 - F1;
      R1 = 0x41480000;                  // 12.5
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = MIN(F1, F0);
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      R1 = 0x40c00000;                  // 6.0
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      DM(-3, I0) = R0;
.GLOBAL wr_uslt_else_126.;
wr_uslt_else_126.:
      JUMP 0x822cfd;                         // -> wr_uslt_fi_127.
.GLOBAL wr_uslt_else_123.;
wr_uslt_else_123.:
      R0 = DM(65, I2);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x822a5d;                   // -> wr_uslt_else_128.
      R0 = DM(-17, I0);
      R1 = 0x41600000;                  // 14.0
      F0 = F0 * F1;
      R1 = 0x40c00000;                  // 6.0
      F0 = F1 + F0;
      DM(72, I0) = R0;
      R0 = DM(-32, I0);
      R1 = DM(72, I0);
      F0 = F0 * F1;
      DM(31, I0) = R0;
      R0 = DM(31, I0);
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x822a1a;                   // -> wr_uslt_else_129.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_uslt_else_129.;
wr_uslt_else_129.:
      F0 = F0 - F14;
      DM(31, I0) = R0;
      R0 = 0x1;
      DM(56, I0) = R0;
      R0 = DM(13, I2);
      R0 = PASS R0;
      IF NE JUMP 0x822a33;                   // -> wr_uslt_else_130.
      R0 = DM(-32, I0);
      R1 = 0x3dcccccd;                  // 0.10000000149011612
      COMP(F0, F1);
      IF LT JUMP 0x822a33;                   // -> wr_uslt_else_131.
      R0 = R0 - R0;                     // 0
      DM(56, I0) = R0;
.GLOBAL wr_uslt_else_131.;
wr_uslt_else_131.:
.GLOBAL wr_uslt_else_130.;
wr_uslt_else_130.:
      R0 = DM(56, I0);
      R0 = PASS R0;
      IF EQ JUMP 0x822a56;                   // -> wr_uslt_else_132.
      R0 = DM(31, I0);
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF GE JUMP 0x822a4a;                   // -> wr_uslt_else_133.
      R0 = DM(-16, I0);
      DM(108, I5) = R0;
      JUMP 0x822a53;                         // -> wr_uslt_fi_134.
.GLOBAL wr_uslt_else_133.;
wr_uslt_else_133.:
      R0 = DM(-16, I0);
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      DM(108, I5) = R0;
.GLOBAL wr_uslt_fi_134.;
wr_uslt_fi_134.:
      JUMP 0x822a5a;                         // -> wr_uslt_fi_135.
.GLOBAL wr_uslt_else_132.;
wr_uslt_else_132.:
      R0 = R0 - R0;                     // 0.0
      DM(108, I5) = R0;
.GLOBAL wr_uslt_fi_135.;
wr_uslt_fi_135.:
      JUMP 0x822cfd;                         // -> wr_uslt_fi_136.
.GLOBAL wr_uslt_else_128.;
wr_uslt_else_128.:
      R0 = DM(65, I2);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0x822af7;                   // -> wr_uslt_else_137.
      R0 = R0 - R0;                     // 0
      DM(34, I0) = R0;
      R0 = DM(-32, I0);
      DM(12, I0) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-17, I0);
      F0 = F0 - F1;
      R1 = 0x3df5c28f;                  // 0.11999999731779099
      F0 = F0 * F1;
      R1 = 0x3db851ec;                  // 0.09000000357627869
      F0 = F1 + F0;
      DM(-9, I0) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(42, I0) = R0;
      R0 = R0 - R0;                     // 0
      DM(62, I0) = R0;
      R0 = 0xc;
      DM(4, I5) = R0;
.GLOBAL wr_uslt_loop_138.;
wr_uslt_loop_138.:
      R0 = DM(62, I0);
      R0 = PASS R0;
      IF NE JUMP 0x822abe;                   // -> wr_uslt_else_139.
      R0 = DM(12, I0);
      R1 = DM(-9, I0);
      COMP(F0, F1);
      IF LE JUMP 0x822aba;                   // -> wr_uslt_else_140.
      R0 = DM(12, I0);
      R1 = DM(-9, I0);
      F0 = F0 - F1;
      DM(12, I0) = R0;
      R0 = DM(-9, I0);
      R1 = 0x3f51eb85;                  // 0.8199999928474426
      F0 = F0 * F1;
      DM(-9, I0) = R0;
      R9 = DM(34, I0);
      R12 = 0x1;
      R9 = R12 + R9;
      DM(34, I0) = R9;
      R0 = DM(42, I0);
      R1 = 0x3f59999a;                  // 0.8500000238418579
      F0 = F0 * F1;
      DM(42, I0) = R0;
      JUMP 0x822abe;                         // -> wr_uslt_fi_141.
.GLOBAL wr_uslt_else_140.;
wr_uslt_else_140.:
      R0 = 0x1;
      DM(62, I0) = R0;
.GLOBAL wr_uslt_fi_141.;
wr_uslt_fi_141.:
.GLOBAL wr_uslt_else_139.;
wr_uslt_else_139.:
      R0 = DM(4, I5);
      R0 = R0 - 1;
      DM(4, I5) = R0;
      IF NE JUMP 0x822a8a;                   // -> wr_uslt_loop_138.
      R0 = DM(34, I0);
      R1 = 0xc;
      COMP(R0, R1);
      IF GE JUMP 0x822af0;                   // -> wr_uslt_else_142.
      R0 = DM(12, I0);
      R1 = DM(-11, I0);
      R2 = 0x3f19999a;                  // 0.6000000238418579
      F1 = F1 * F2;
      COMP(F0, F1);
      IF GE JUMP 0x822ae9;                   // -> wr_uslt_else_143.
      R0 = DM(-16, I0);
      R1 = 0x3fb33333;                  // 1.399999976158142
      F0 = F0 * F1;
      R1 = DM(42, I0);
      F0 = F0 * F1;
      DM(108, I5) = R0;
      JUMP 0x822aed;                         // -> wr_uslt_fi_144.
.GLOBAL wr_uslt_else_143.;
wr_uslt_else_143.:
      R0 = R0 - R0;                     // 0.0
      DM(108, I5) = R0;
.GLOBAL wr_uslt_fi_144.;
wr_uslt_fi_144.:
      JUMP 0x822af4;                         // -> wr_uslt_fi_145.
.GLOBAL wr_uslt_else_142.;
wr_uslt_else_142.:
      R0 = R0 - R0;                     // 0.0
      DM(108, I5) = R0;
.GLOBAL wr_uslt_fi_145.;
wr_uslt_fi_145.:
      JUMP 0x822cfd;                         // -> wr_uslt_fi_146.
.GLOBAL wr_uslt_else_137.;
wr_uslt_else_137.:
      R0 = DM(65, I2);
      R1 = 0x5;
      COMP(R0, R1);
      IF NE JUMP 0x822b14;                   // -> wr_uslt_else_147.
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(62, I2);
      F0 = F0 * F1;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F1 + F0;
      R1 = DM(55, I2);
      F0 = F1 * F0;
      DM(39, I5) = R0;
      JUMP 0x822cfd;                         // -> wr_uslt_fi_148.
.GLOBAL wr_uslt_else_147.;
wr_uslt_else_147.:
      R0 = DM(65, I2);
      R1 = 0x6;
      COMP(R0, R1);
      IF NE JUMP 0x822b79;                   // -> wr_uslt_else_149.
      R0 = DM(-4, I0);
      R0 = PASS R0;
      IF EQ JUMP 0x822b2b;                   // -> wr_uslt_else_150.
      R0 = DM(-16, I0);
      DM(108, I5) = R0;
      JUMP 0x822b2f;                         // -> wr_uslt_fi_151.
.GLOBAL wr_uslt_else_150.;
wr_uslt_else_150.:
      R0 = R0 - R0;                     // 0.0
      DM(108, I5) = R0;
.GLOBAL wr_uslt_fi_151.;
wr_uslt_fi_151.:
      R0 = DM(141, I5);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3c820821;                  // 0.01587301678955555
      F0 = F0 * F1;
      R1 = -0x40800000;                 // -1.0
      F0 = MAX(F0, F1);
      R1 = 0x3f800000;                  // 1.0
      F0 = MIN(F0, F1);
      DM(-13, I0) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-17, I0);
      F0 = F0 - F1;
      R1 = 0x40400000;                  // 3.0
      F0 = F0 * F1;
      R1 = 0x3ecccccd;                  // 0.4000000059604645
      F0 = F1 + F0;
      I12 = 0x822b5a;                        // return address - 1: wr_uslt_ret_152. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_152.;
wr_uslt_ret_152.:
      R1 = DM(-32, I0);
      F0 = F1 * F0;
      DM(-28, I0) = R0;
      I12 = 0x822b66;                        // return address - 1: wr_uslt_rret_153. - 1
      JUMP 0x825c82;                         // -> wr_uslt_rt_s_crv.
.GLOBAL wr_uslt_rret_153.;
wr_uslt_rret_153.:
      R0 = DM(-24, I0);
      DM(7, I0) = R0;
      R0 = DM(-13, I0);
      R1 = 0x41400000;                  // 12.0
      F0 = F0 * F1;
      R1 = DM(7, I0);
      F0 = F0 * F1;
      DM(59, I2) = R0;
      JUMP 0x822cfd;                         // -> wr_uslt_fi_154.
.GLOBAL wr_uslt_else_149.;
wr_uslt_else_149.:
      R0 = DM(65, I2);
      R1 = 0x8;
      COMP(R0, R1);
      IF NE JUMP 0x822bdd;                   // -> wr_uslt_else_155.
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-17, I0);
      F0 = F0 - F1;
      R1 = 0x40800000;                  // 4.0
      F0 = F0 * F1;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F1 + F0;
      I12 = 0x822b96;                        // return address - 1: wr_uslt_ret_156. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_156.;
wr_uslt_ret_156.:
      R1 = DM(-32, I0);
      F0 = F1 * F0;
      DM(-28, I0) = R0;
      I12 = 0x822ba2;                        // return address - 1: wr_uslt_rret_157. - 1
      JUMP 0x825c82;                         // -> wr_uslt_rt_s_crv.
.GLOBAL wr_uslt_rret_157.;
wr_uslt_rret_157.:
      R0 = DM(-24, I0);
      DM(-20, I0) = R0;
      R0 = DM(-4, I0);
      R0 = PASS R0;
      IF EQ JUMP 0x822bc2;                   // -> wr_uslt_else_158.
      R0 = 0x3f59999a;                  // 0.8500000238418579
      R1 = DM(-20, I0);
      F0 = F0 * F1;
      R1 = 0x3e19999a;                  // 0.15000000596046448
      F0 = F1 + F0;
      R1 = DM(-16, I0);
      F0 = F1 * F0;
      DM(108, I5) = R0;
      JUMP 0x822bc6;                         // -> wr_uslt_fi_159.
.GLOBAL wr_uslt_else_158.;
wr_uslt_else_158.:
      R0 = R0 - R0;                     // 0.0
      DM(108, I5) = R0;
.GLOBAL wr_uslt_fi_159.;
wr_uslt_fi_159.:
      R0 = 0x3e99999a;                  // 0.30000001192092896
      R1 = DM(-20, I0);
      F0 = F0 * F1;
      DM(-10, I0) = R0;
      R0 = 0x3eb33333;                  // 0.3499999940395355
      R1 = DM(-20, I0);
      F0 = F0 * F1;
      DM(26, I0) = R0;
      R0 = DM(-20, I0);
      DM(60, I0) = R0;
      JUMP 0x822cfd;                         // -> wr_uslt_fi_160.
.GLOBAL wr_uslt_else_155.;
wr_uslt_else_155.:
      R0 = DM(65, I2);
      R1 = 0x9;
      COMP(R0, R1);
      IF NE JUMP 0x822ca1;                   // -> wr_uslt_else_161.
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-17, I0);
      F0 = F0 - F1;
      R1 = 0x40800000;                  // 4.0
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F1 + F0;
      I12 = 0x822bfa;                        // return address - 1: wr_uslt_ret_162. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_162.;
wr_uslt_ret_162.:
      R1 = DM(-32, I0);
      F0 = F1 * F0;
      DM(-28, I0) = R0;
      I12 = 0x822c06;                        // return address - 1: wr_uslt_rret_163. - 1
      JUMP 0x825c82;                         // -> wr_uslt_rt_s_crv.
.GLOBAL wr_uslt_rret_163.;
wr_uslt_rret_163.:
      R0 = DM(-24, I0);
      DM(-20, I0) = R0;
      R0 = 0x41880000;                  // 17.0
      R1 = DM(-20, I0);
      F0 = F0 * F1;
      R1 = 0x40400000;                  // 3.0
      F0 = F1 + F0;
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 * F1;
      R1 = DM(37, I2);
      F0 = F1 + F0;
      DM(37, I2) = R0;
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x822c2f;                   // -> wr_uslt_else_164.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_uslt_else_164.;
wr_uslt_else_164.:
      F0 = F0 - F14;
      DM(37, I2) = R0;
      R0 = 0x41a00000;                  // 20.0
      R1 = DM(-0x6fffc7d0);
      F0 = F0 * F1;
      R1 = 0x40c00000;                  // 6.0
      F0 = F1 + F0;
      DM(116, I5) = R0;
      R12 = DM(112, I5);
      R9 = 0x1d8;
      R12 = R12 + R9;
      I0 = R12;
      I12 = 0x822c4e;                        // return address - 1: wr_uslt_rret_165. - 1
      JUMP 0x825c3b;                         // -> wr_uslt_rt_s_wand1_1.
.GLOBAL wr_uslt_rret_165.;
wr_uslt_rret_165.:
      R12 = -0x6fffc780;
      I0 = R12;                         // the cold words' window (area 0)
      R0 = DM(-4, I0);
      R0 = PASS R0;
      IF EQ JUMP 0x822c7d;                   // -> wr_uslt_else_166.
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      R1 = DM(37, I2);
      F0 = F0 * F1;
      I12 = 0x822c65;                        // return address - 1: wr_uslt_ret_167. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_167.;
wr_uslt_ret_167.:
      R1 = 0x3f000000;                  // 0.5
      R2 = DM(-20, I0);
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(-16, I0);
      F0 = F1 * F0;
      DM(108, I5) = R0;
      JUMP 0x822c81;                         // -> wr_uslt_fi_168.
.GLOBAL wr_uslt_else_166.;
wr_uslt_else_166.:
      R0 = R0 - R0;                     // 0.0
      DM(108, I5) = R0;
.GLOBAL wr_uslt_fi_168.;
wr_uslt_fi_168.:
      R0 = 0x3e99999a;                  // 0.30000001192092896
      R1 = DM(-20, I0);
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      R2 = DM(118, I2);
      F1 = F1 * F2;
      R2 = 0x3f000000;                  // 0.5
      F1 = F2 + F1;
      F0 = F0 * F1;
      DM(-10, I0) = R0;
      R0 = 0x3f333333;                  // 0.699999988079071
      R1 = DM(-20, I0);
      F0 = F0 * F1;
      DM(26, I0) = R0;
      JUMP 0x822cfd;                         // -> wr_uslt_fi_169.
.GLOBAL wr_uslt_else_161.;
wr_uslt_else_161.:
      R0 = DM(55, I2);
      DM(39, I5) = R0;
      R0 = DM(-32, I0);
      R1 = DM(-7, I0);
      R2 = 0x3f4ccccd;                  // 0.800000011920929
      F1 = F1 * F2;
      R2 = 0x3d4ccccd;                  // 0.05000000074505806
      F1 = F2 + F1;
      COMP(F0, F1);
      IF GE JUMP 0x822cfd;                   // -> wr_uslt_else_170.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x822cbc;                        // return address - 1: wr_uslt_ret_171. - 1
      JUMP 0x825e67;                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_171.;
wr_uslt_ret_171.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(-29, I0);
      R2 = 0x3f4ccccd;                  // 0.800000011920929
      F1 = F1 * F2;
      R2 = 0x3e19999a;                  // 0.15000000596046448
      F1 = F2 + F1;
      R2 = 0x3f800000;                  // 1.0
      R3 = DM(-32, I0);
      F2 = F2 - F3;
      F1 = F1 * F2;
      COMP(F0, F1);
      IF GE JUMP 0x822cfd;                   // -> wr_uslt_else_172.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x822cde;                        // return address - 1: wr_uslt_ret_173. - 1
      JUMP 0x825e67;                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_173.;
wr_uslt_ret_173.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      F0 = F1 * F0;
      R1 = DM(-32, I0);
      R2 = 0x3fc00000;                  // 1.5
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = MIN(F2, F1);
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 - F1;
      F0 = F0 * F1;
      R1 = DM(39, I5);
      F0 = F1 + F0;
      DM(39, I5) = R0;
.GLOBAL wr_uslt_else_172.;
wr_uslt_else_172.:
.GLOBAL wr_uslt_else_170.;
wr_uslt_else_170.:
.GLOBAL wr_uslt_fi_169.;
wr_uslt_fi_169.:
.GLOBAL wr_uslt_fi_160.;
wr_uslt_fi_160.:
.GLOBAL wr_uslt_fi_154.;
wr_uslt_fi_154.:
.GLOBAL wr_uslt_fi_148.;
wr_uslt_fi_148.:
.GLOBAL wr_uslt_fi_146.;
wr_uslt_fi_146.:
.GLOBAL wr_uslt_fi_136.;
wr_uslt_fi_136.:
.GLOBAL wr_uslt_fi_127.;
wr_uslt_fi_127.:
.GLOBAL wr_uslt_fi_122.;
wr_uslt_fi_122.:
.GLOBAL wr_uslt_fi_117.;
wr_uslt_fi_117.:
      R0 = DM(65, I2);
      R1 = 0x7;
      COMP(R0, R1);
      IF NE JUMP 0x822d10;                   // -> wr_uslt_else_174.
      R0 = DM(39, I5);
      R1 = DM(55, I2);
      F0 = F0 - F1;
      DM(40, I5) = R0;
      JUMP 0x822d13;                         // -> wr_uslt_fi_175.
.GLOBAL wr_uslt_else_174.;
wr_uslt_else_174.:
      R0 = R0 - R0;                     // 0.0
      DM(40, I5) = R0;
.GLOBAL wr_uslt_fi_175.;
wr_uslt_fi_175.:
      R0 = R0 - R0;                     // 0.0
      DM(55, I2) = R0;
      R0 = DM(65, I2);
      R1 = 0x6;
      COMP(R0, R1);
      IF EQ JUMP 0x822d7c;                   // -> wr_uslt_else_176.
      R0 = DM(141, I5);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF LE JUMP 0x822d7c;                   // -> wr_uslt_else_177.
      R0 = DM(141, I5);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3c820821;                  // 0.01587301678955555
      F0 = F0 * F1;
      R1 = -0x40800000;                 // -1.0
      F0 = MAX(F0, F1);
      R1 = 0x3f800000;                  // 1.0
      F0 = MIN(F0, F1);
      DM(-13, I0) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-17, I0);
      F0 = F0 - F1;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F0 * F1;
      R1 = 0x3cf5c28f;                  // 0.029999999329447746
      F0 = F1 + F0;
      I12 = 0x822d5c;                        // return address - 1: wr_uslt_ret_178. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_178.;
wr_uslt_ret_178.:
      R1 = DM(-32, I0);
      F0 = F1 * F0;
      DM(-28, I0) = R0;
      I12 = 0x822d68;                        // return address - 1: wr_uslt_rret_179. - 1
      JUMP 0x825c82;                         // -> wr_uslt_rt_s_crv.
.GLOBAL wr_uslt_rret_179.;
wr_uslt_rret_179.:
      R0 = DM(-24, I0);
      DM(7, I0) = R0;
      R0 = DM(-13, I0);
      R1 = 0x41400000;                  // 12.0
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(7, I0);
      F1 = F1 - F2;
      F0 = F0 * F1;
      DM(59, I2) = R0;
.GLOBAL wr_uslt_else_177.;
wr_uslt_else_177.:
.GLOBAL wr_uslt_else_176.;
wr_uslt_else_176.:
      R0 = DM(4, I0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x822dbb;                   // -> wr_uslt_else_180.
      R0 = DM(108, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x822dbb;                   // -> wr_uslt_else_181.
      R0 = 0x40200000;                  // 2.5
      DM(116, I5) = R0;
      R12 = DM(112, I5);
      R9 = 0x1e0;
      R12 = R12 + R9;
      I0 = R12;
      I12 = 0x822d9e;                        // return address - 1: wr_uslt_rret_182. - 1
      JUMP 0x825cf9;                         // -> wr_uslt_rt_s_wand2_1.
.GLOBAL wr_uslt_rret_182.;
wr_uslt_rret_182.:
      R12 = -0x6fffc780;
      I0 = R12;                         // the cold words' window (area 0)
      R0 = DM(4, I0);
      R1 = 0x3ee66666;                  // 0.44999998807907104
      F0 = F0 * F1;
      R1 = DM(120, I2);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(108, I5);
      F0 = F1 * F0;
      DM(108, I5) = R0;
.GLOBAL wr_uslt_else_181.;
wr_uslt_else_181.:
.GLOBAL wr_uslt_else_180.;
wr_uslt_else_180.:
      R0 = DM(69, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x822dec;                   // -> wr_uslt_else_183.
      R0 = DM(-32, I0);
      R1 = 0x3e19999a;                  // 0.15000000596046448
      COMP(F0, F1);
      IF GE JUMP 0x822dec;                   // -> wr_uslt_else_184.
      R0 = DM(-32, I0);
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x41a00000;                  // 20.0
      F0 = F0 * F1;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x822de0;                        // return address - 1: wr_uslt_ret_185. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_185.;
wr_uslt_ret_185.:
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F1 * F0;
      R1 = DM(-10, I0);
      F0 = F1 + F0;
      DM(-10, I0) = R0;
.GLOBAL wr_uslt_else_184.;
wr_uslt_else_184.:
.GLOBAL wr_uslt_else_183.;
wr_uslt_else_183.:
      R0 = 0x3ee66666;                  // 0.44999998807907104
      R1 = DM(74, I5);
      F0 = F0 * F1;
      R1 = DM(74, I5);
      F0 = F0 * F1;
      R1 = 0x3e800000;                  // 0.25
      R2 = DM(29, I0);
      F1 = F1 * F2;
      R2 = DM(-14, I0);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = 0x3f000000;                  // 0.5
      R2 = DM(-14, I0);
      F1 = F1 * F2;
      R2 = DM(-14, I0);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      R2 = DM(71, I0);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = 0x3e800000;                  // 0.25
      R2 = DM(24, I0);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(26, I0);
      F0 = F0 + F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = MIN(F1, F0);
      DM(106, I5) = R0;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      COMP(F0, F1);
      IF LE JUMP 0x822e4a;                   // -> wr_uslt_else_186.
      R0 = DM(106, I5);
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F0 - F1;
      R1 = 0x40800000;                  // 4.0
      F0 = F0 * F1;
      I12 = 0x822e3c;                        // return address - 1: wr_uslt_ret_187. - 1
      JUMP 0x825fa4;                         // -> wr_uslt_sub_tanh.
.GLOBAL wr_uslt_ret_187.;
wr_uslt_ret_187.:
      R1 = 0x3e800000;                  // 0.25
      F0 = F1 * F0;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F1 + F0;
      DM(106, I5) = R0;
.GLOBAL wr_uslt_else_186.;
wr_uslt_else_186.:
      R0 = DM(-31, I0);
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      COMP(F0, F1);
      IF LE JUMP 0x822fc8;                   // -> wr_uslt_else_188.
      R0 = DM(65, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x822eb1;                   // -> wr_uslt_else_189.
      R0 = DM(108, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP 0x822eae;                   // -> wr_uslt_else_190.
      R0 = DM(-32, I0);
      R1 = 0x3f19999a;                  // 0.6000000238418579
      R2 = DM(-31, I0);
      F1 = F1 * F2;
      R2 = 0x3d4ccccd;                  // 0.05000000074505806
      F1 = F2 + F1;
      COMP(F0, F1);
      IF GE JUMP 0x822eae;                   // -> wr_uslt_else_191.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x822e7b;                        // return address - 1: wr_uslt_ret_192. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_192.;
wr_uslt_ret_192.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(-29, I0);
      R2 = 0x3f19999a;                  // 0.6000000238418579
      F1 = F1 * F2;
      R2 = 0x3dcccccd;                  // 0.10000000149011612
      F1 = F2 + F1;
      R2 = DM(-31, I0);
      F1 = F2 * F1;
      COMP(F0, F1);
      IF GE JUMP 0x822eae;                   // -> wr_uslt_else_193.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x822e9a;                        // return address - 1: wr_uslt_ret_194. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_194.;
wr_uslt_ret_194.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(-31, I0);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = DM(39, I5);
      F0 = F1 + F0;
      DM(39, I5) = R0;
.GLOBAL wr_uslt_else_193.;
wr_uslt_else_193.:
.GLOBAL wr_uslt_else_191.;
wr_uslt_else_191.:
.GLOBAL wr_uslt_else_190.;
wr_uslt_else_190.:
      JUMP 0x822fc8;                         // -> wr_uslt_fi_195.
.GLOBAL wr_uslt_else_189.;
wr_uslt_else_189.:
      R0 = DM(65, I2);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0x822f0f;                   // -> wr_uslt_else_196.
      R0 = DM(108, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP 0x822f0c;                   // -> wr_uslt_else_197.
      R0 = DM(-32, I0);
      R1 = 0x3f19999a;                  // 0.6000000238418579
      R2 = DM(-31, I0);
      F1 = F1 * F2;
      R2 = 0x3d4ccccd;                  // 0.05000000074505806
      F1 = F2 + F1;
      COMP(F0, F1);
      IF GE JUMP 0x822f0c;                   // -> wr_uslt_else_198.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x822ed9;                        // return address - 1: wr_uslt_ret_199. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_199.;
wr_uslt_ret_199.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(-29, I0);
      R2 = 0x3f19999a;                  // 0.6000000238418579
      F1 = F1 * F2;
      R2 = 0x3dcccccd;                  // 0.10000000149011612
      F1 = F2 + F1;
      R2 = DM(-31, I0);
      F1 = F2 * F1;
      COMP(F0, F1);
      IF GE JUMP 0x822f0c;                   // -> wr_uslt_else_200.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x822ef8;                        // return address - 1: wr_uslt_ret_201. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_201.;
wr_uslt_ret_201.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(-31, I0);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = DM(39, I5);
      F0 = F1 + F0;
      DM(39, I5) = R0;
.GLOBAL wr_uslt_else_200.;
wr_uslt_else_200.:
.GLOBAL wr_uslt_else_198.;
wr_uslt_else_198.:
.GLOBAL wr_uslt_else_197.;
wr_uslt_else_197.:
      JUMP 0x822fc8;                         // -> wr_uslt_fi_202.
.GLOBAL wr_uslt_else_196.;
wr_uslt_else_196.:
      R0 = DM(65, I2);
      R1 = 0x5;
      COMP(R0, R1);
      IF NE JUMP 0x822f6d;                   // -> wr_uslt_else_203.
      R0 = DM(108, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP 0x822f6a;                   // -> wr_uslt_else_204.
      R0 = DM(-32, I0);
      R1 = 0x3f19999a;                  // 0.6000000238418579
      R2 = DM(-31, I0);
      F1 = F1 * F2;
      R2 = 0x3d4ccccd;                  // 0.05000000074505806
      F1 = F2 + F1;
      COMP(F0, F1);
      IF GE JUMP 0x822f6a;                   // -> wr_uslt_else_205.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x822f37;                        // return address - 1: wr_uslt_ret_206. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_206.;
wr_uslt_ret_206.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(-29, I0);
      R2 = 0x3f19999a;                  // 0.6000000238418579
      F1 = F1 * F2;
      R2 = 0x3dcccccd;                  // 0.10000000149011612
      F1 = F2 + F1;
      R2 = DM(-31, I0);
      F1 = F2 * F1;
      COMP(F0, F1);
      IF GE JUMP 0x822f6a;                   // -> wr_uslt_else_207.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x822f56;                        // return address - 1: wr_uslt_ret_208. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_208.;
wr_uslt_ret_208.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(-31, I0);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = DM(39, I5);
      F0 = F1 + F0;
      DM(39, I5) = R0;
.GLOBAL wr_uslt_else_207.;
wr_uslt_else_207.:
.GLOBAL wr_uslt_else_205.;
wr_uslt_else_205.:
.GLOBAL wr_uslt_else_204.;
wr_uslt_else_204.:
      JUMP 0x822fc8;                         // -> wr_uslt_fi_209.
.GLOBAL wr_uslt_else_203.;
wr_uslt_else_203.:
      R0 = DM(65, I2);
      R1 = 0x7;
      COMP(R0, R1);
      IF NE JUMP 0x822fc8;                   // -> wr_uslt_else_210.
      R0 = DM(108, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP 0x822fc8;                   // -> wr_uslt_else_211.
      R0 = DM(-32, I0);
      R1 = 0x3f19999a;                  // 0.6000000238418579
      R2 = DM(-31, I0);
      F1 = F1 * F2;
      R2 = 0x3d4ccccd;                  // 0.05000000074505806
      F1 = F2 + F1;
      COMP(F0, F1);
      IF GE JUMP 0x822fc8;                   // -> wr_uslt_else_212.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x822f95;                        // return address - 1: wr_uslt_ret_213. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_213.;
wr_uslt_ret_213.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(-29, I0);
      R2 = 0x3f19999a;                  // 0.6000000238418579
      F1 = F1 * F2;
      R2 = 0x3dcccccd;                  // 0.10000000149011612
      F1 = F2 + F1;
      R2 = DM(-31, I0);
      F1 = F2 * F1;
      COMP(F0, F1);
      IF GE JUMP 0x822fc8;                   // -> wr_uslt_else_214.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x822fb4;                        // return address - 1: wr_uslt_ret_215. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_215.;
wr_uslt_ret_215.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(-31, I0);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = DM(39, I5);
      F0 = F1 + F0;
      DM(39, I5) = R0;
.GLOBAL wr_uslt_else_214.;
wr_uslt_else_214.:
.GLOBAL wr_uslt_else_212.;
wr_uslt_else_212.:
.GLOBAL wr_uslt_else_211.;
wr_uslt_else_211.:
.GLOBAL wr_uslt_else_210.;
wr_uslt_else_210.:
.GLOBAL wr_uslt_fi_209.;
wr_uslt_fi_209.:
.GLOBAL wr_uslt_fi_202.;
wr_uslt_fi_202.:
.GLOBAL wr_uslt_fi_195.;
wr_uslt_fi_195.:
.GLOBAL wr_uslt_else_188.;
wr_uslt_else_188.:
      R0 = DM(64, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x823028;                   // -> wr_uslt_else_216.
      R0 = DM(127, I5);
      R1 = 0x42000000;                  // 32.0
      COMP(F0, F1);
      IF LE JUMP 0x823028;                   // -> wr_uslt_else_217.
      R0 = DM(-32, I0);
      R1 = DM(-7, I0);
      R2 = 0x3ecccccd;                  // 0.4000000059604645
      F1 = F1 * F2;
      R2 = 0x3d4ccccd;                  // 0.05000000074505806
      F1 = F2 + F1;
      COMP(F0, F1);
      IF GE JUMP 0x823028;                   // -> wr_uslt_else_218.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x822ff2;                        // return address - 1: wr_uslt_ret_219. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_219.;
wr_uslt_ret_219.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(127, I5);
      R2 = 0x42000000;                  // 32.0
      F1 = F1 - F2;
      R2 = 0x3b2c7692;                  // 0.0026315790601074696
      F1 = F1 * F2;
      COMP(F0, F1);
      IF GE JUMP 0x823028;                   // -> wr_uslt_else_220.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x82300d;                        // return address - 1: wr_uslt_ret_221. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_221.;
wr_uslt_ret_221.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F1 * F0;
      R1 = 0x3ecccccd;                  // 0.4000000059604645
      F0 = F1 + F0;
      R1 = 0x3e800000;                  // 0.25
      F0 = F1 * F0;
      R1 = DM(39, I5);
      F0 = F1 + F0;
      DM(39, I5) = R0;
.GLOBAL wr_uslt_else_220.;
wr_uslt_else_220.:
.GLOBAL wr_uslt_else_218.;
wr_uslt_else_218.:
.GLOBAL wr_uslt_else_217.;
wr_uslt_else_217.:
.GLOBAL wr_uslt_else_216.;
wr_uslt_else_216.:
      R0 = DM(39, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x823050;                   // -> wr_uslt_else_222.
      R0 = DM(-25, I0);
      R1 = DM(-25, I0);
      F0 = F0 * F1;
      R1 = 0x3b83126f;                  // 0.004000000189989805
      F0 = F0 * F1;
      R1 = 0x391d4952;                  // 0.0001500000071246177
      F0 = F1 + F0;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      R0 = TRUNC F0;
      R12 = 0x4;
      R0 = MAX(R0, R12);
      DM(16, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(17, I2) = R0;
      R0 = DM(39, I5);
      DM(33, I2) = R0;
.GLOBAL wr_uslt_else_222.;
wr_uslt_else_222.:
      R0 = DM(64, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x82310a;                   // -> wr_uslt_else_223.
      R0 = DM(108, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x82310a;                   // -> wr_uslt_else_224.
      R0 = DM(35, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP 0x82310a;                   // -> wr_uslt_else_225.
      R0 = DM(65, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x82309f;                   // -> wr_uslt_else_226.
      R0 = DM(-25, I0);
      R1 = DM(-25, I0);
      F0 = F0 * F1;
      R1 = 0x3b449ba6;                  // 0.003000000026077032
      F0 = F0 * F1;
      R1 = 0x3951b717;                  // 0.00019999999494757503
      F0 = F1 + F0;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      R0 = TRUNC F0;
      R12 = 0x4;
      R0 = MAX(R0, R12);
      DM(16, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(17, I2) = R0;
      R0 = 0x3f000000;                  // 0.5
      R1 = DM(101, I5);
      F0 = F0 * F1;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F1 + F0;
      DM(33, I2) = R0;
      JUMP 0x82310a;                         // -> wr_uslt_fi_227.
.GLOBAL wr_uslt_else_226.;
wr_uslt_else_226.:
      R0 = DM(65, I2);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x8230d6;                   // -> wr_uslt_else_228.
      R0 = DM(-25, I0);
      R1 = DM(-25, I0);
      F0 = F0 * F1;
      R1 = 0x3b449ba6;                  // 0.003000000026077032
      F0 = F0 * F1;
      R1 = 0x3951b717;                  // 0.00019999999494757503
      F0 = F1 + F0;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      R0 = TRUNC F0;
      R12 = 0x4;
      R0 = MAX(R0, R12);
      DM(16, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(17, I2) = R0;
      R0 = 0x3f000000;                  // 0.5
      R1 = DM(101, I5);
      F0 = F0 * F1;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F1 + F0;
      DM(33, I2) = R0;
      JUMP 0x82310a;                         // -> wr_uslt_fi_229.
.GLOBAL wr_uslt_else_228.;
wr_uslt_else_228.:
      R0 = DM(65, I2);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0x82310a;                   // -> wr_uslt_else_230.
      R0 = DM(-25, I0);
      R1 = DM(-25, I0);
      F0 = F0 * F1;
      R1 = 0x3b449ba6;                  // 0.003000000026077032
      F0 = F0 * F1;
      R1 = 0x3951b717;                  // 0.00019999999494757503
      F0 = F1 + F0;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      R0 = TRUNC F0;
      R12 = 0x4;
      R0 = MAX(R0, R12);
      DM(16, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(17, I2) = R0;
      R0 = 0x3f000000;                  // 0.5
      R1 = DM(101, I5);
      F0 = F0 * F1;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F1 + F0;
      DM(33, I2) = R0;
.GLOBAL wr_uslt_else_230.;
wr_uslt_else_230.:
.GLOBAL wr_uslt_fi_229.;
wr_uslt_fi_229.:
.GLOBAL wr_uslt_fi_227.;
wr_uslt_fi_227.:
.GLOBAL wr_uslt_else_225.;
wr_uslt_else_225.:
.GLOBAL wr_uslt_else_224.;
wr_uslt_else_224.:
.GLOBAL wr_uslt_else_223.;
wr_uslt_else_223.:
      R0 = DM(108, I5);
      DM(35, I2) = R0;
      R0 = DM(69, I2);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x823145;                   // -> wr_uslt_else_231.
      R0 = 0x40a00000;                  // 5.0
      DM(116, I5) = R0;
      R12 = DM(112, I5);
      R9 = 0x1d0;
      R12 = R12 + R9;
      I0 = R12;
      I12 = 0x82312b;                        // return address - 1: wr_uslt_rret_232. - 1
      JUMP 0x825c3b;                         // -> wr_uslt_rt_s_wand1_1.
.GLOBAL wr_uslt_rret_232.;
wr_uslt_rret_232.:
      R12 = -0x6fffc780;
      I0 = R12;                         // the cold words' window (area 0)
      R0 = 0x3f000000;                  // 0.5
      R1 = DM(116, I2);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(108, I5);
      F0 = F1 * F0;
      DM(108, I5) = R0;
.GLOBAL wr_uslt_else_231.;
wr_uslt_else_231.:
      R0 = DM(-31, I0);
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      COMP(F0, F1);
      IF LE JUMP 0x8231f8;                   // -> wr_uslt_else_233.
      R0 = DM(108, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x8231f8;                   // -> wr_uslt_else_234.
      R0 = DM(53, I2);
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 - F1;
      DM(53, I2) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-29, I0);
      F0 = F0 - F1;
      R1 = 0x3da3d70a;                  // 0.07999999821186066
      F0 = F0 * F1;
      R1 = 0x3b03126f;                  // 0.0020000000949949026
      F0 = F1 + F0;
      DM(47, I0) = R0;
      R0 = DM(53, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP 0x8231c6;                   // -> wr_uslt_else_235.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x82317c;                        // return address - 1: wr_uslt_ret_236. - 1
      JUMP 0x825e67;                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_236.;
wr_uslt_ret_236.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      F0 = F1 + F0;
      R1 = DM(47, I0);
      F0 = F1 * F0;
      DM(53, I2) = R0;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x823190;                        // return address - 1: wr_uslt_ret_237. - 1
      JUMP 0x825e67;                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_237.;
wr_uslt_ret_237.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = 0x3f333333;                  // 0.699999988079071
      R2 = DM(-23, I0);
      F1 = F1 * F2;
      R2 = 0x3e99999a;                  // 0.30000001192092896
      F1 = F2 + F1;
      COMP(F0, F1);
      IF GE JUMP 0x8231ad;                   // -> wr_uslt_else_238.
      R0 = 0x3f800000;                  // 1.0
      DM(54, I2) = R0;
      JUMP 0x8231b2;                         // -> wr_uslt_fi_239.
.GLOBAL wr_uslt_else_238.;
wr_uslt_else_238.:
      R0 = 0x3e99999a;                  // 0.30000001192092896
      DM(54, I2) = R0;
.GLOBAL wr_uslt_fi_239.;
wr_uslt_fi_239.:
      R0 = R0 - R0;                     // 0.0
      I12 = 0x8231b8;                        // return address - 1: wr_uslt_ret_240. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_240.;
wr_uslt_ret_240.:
      R1 = DM(-31, I0);
      R2 = DM(-31, I0);
      F1 = F1 * F2;
      R2 = 0x43af0000;                  // 350.0
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(40, I2) = R0;
.GLOBAL wr_uslt_else_235.;
wr_uslt_else_235.:
      R0 = DM(53, I2);
      R1 = DM(47, I0);
      R2 = 0x3f19999a;                  // 0.6000000238418579
      F1 = F1 * F2;
      COMP(F0, F1);
      IF LE JUMP 0x8231da;                   // -> wr_uslt_else_241.
      R0 = 0x40000000;                  // 2.0
      DM(-30, I0) = R0;
      JUMP 0x8231dd;                         // -> wr_uslt_fi_242.
.GLOBAL wr_uslt_else_241.;
wr_uslt_else_241.:
      R0 = R0 - R0;                     // 0.0
      DM(-30, I0) = R0;
.GLOBAL wr_uslt_fi_242.;
wr_uslt_fi_242.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-31, I0);
      F0 = F0 - F1;
      R1 = DM(108, I5);
      F0 = F1 * F0;
      R1 = DM(108, I5);
      R2 = DM(-31, I0);
      F1 = F1 * F2;
      R2 = DM(54, I2);
      F1 = F1 * F2;
      R2 = DM(-30, I0);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(108, I5) = R0;
.GLOBAL wr_uslt_else_234.;
wr_uslt_else_234.:
.GLOBAL wr_uslt_else_233.;
wr_uslt_else_233.:
      R0 = 0x3a2ec33e;                  // 0.0006666666595265269
      R1 = 0x3fd55555;                  // 1.6666666269302368
      F0 = F0 * F1;
      R1 = DM(58, I2);
      F0 = F1 + F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = MIN(F1, F0);
      DM(58, I2) = R0;
      R0 = 0x40000000;                  // 2.0
      R1 = DM(-14, I0);
      F0 = F0 * F1;
      R1 = 0x40900000;                  // 4.5
      F0 = F1 + F0;
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 * F1;
      R1 = DM(57, I2);
      F0 = F1 + F0;
      DM(57, I2) = R0;
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x82322e;                   // -> wr_uslt_else_243.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_uslt_else_243.;
wr_uslt_else_243.:
      F0 = F0 - F14;
      DM(57, I2) = R0;
      R0 = 0x3f19999a;                  // 0.6000000238418579
      DM(116, I5) = R0;
      R12 = DM(112, I5);
      R9 = 0x1b0;
      R12 = R12 + R9;
      I0 = R12;
      I12 = 0x823244;                        // return address - 1: wr_uslt_rret_244. - 1
      JUMP 0x825c3b;                         // -> wr_uslt_rt_s_wand1_1.
.GLOBAL wr_uslt_rret_244.;
wr_uslt_rret_244.:
      R12 = -0x6fffc780;
      I0 = R12;                         // the cold words' window (area 0)
      R0 = 0x41300000;                  // 11.0
      DM(116, I5) = R0;
      R12 = DM(112, I5);
      R9 = 0x1b8;
      R12 = R12 + R9;
      I0 = R12;
      I12 = 0x82325d;                        // return address - 1: wr_uslt_rret_245. - 1
      JUMP 0x825c3b;                         // -> wr_uslt_rt_s_wand1_1.
.GLOBAL wr_uslt_rret_245.;
wr_uslt_rret_245.:
      R12 = -0x6fffc780;
      I0 = R12;                         // the cold words' window (area 0)
      R0 = 0x40e00000;                  // 7.0
      DM(116, I5) = R0;
      R12 = DM(112, I5);
      R9 = 0x1c0;
      R12 = R12 + R9;
      I0 = R12;
      I12 = 0x823276;                        // return address - 1: wr_uslt_rret_246. - 1
      JUMP 0x825c3b;                         // -> wr_uslt_rt_s_wand1_1.
.GLOBAL wr_uslt_rret_246.;
wr_uslt_rret_246.:
      R12 = -0x6fffc780;
      I0 = R12;                         // the cold words' window (area 0)
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      R1 = DM(57, I2);
      F0 = F0 * F1;
      I12 = 0x823287;                        // return address - 1: wr_uslt_ret_247. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_247.;
wr_uslt_ret_247.:
      DM(66, I0) = R0;
      R0 = DM(44, I0);
      R1 = 0x42340000;                  // 45.0
      F0 = F0 * F1;
      R1 = DM(58, I2);
      F0 = F0 * F1;
      R1 = DM(66, I0);
      F0 = F0 * F1;
      R1 = DM(37, I0);
      R2 = 0x41c80000;                  // 25.0
      F1 = F1 * F2;
      R2 = DM(108, I2);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(106, I5);
      R2 = DM(106, I5);
      F1 = F1 * F2;
      R2 = 0x41c80000;                  // 25.0
      F1 = F1 * F2;
      R2 = DM(110, I2);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(-1, I5) = R0;
      R0 = DM(67, I2);
      R1 = 0x3;
      COMP(R0, R1);
      IF EQ JUMP 0x8232c9;                   // -> wr_uslt_else_248.
      R0 = DM(59, I2);
      R1 = 0x42c80000;                  // 100.0
      F0 = F0 * F1;
      DM(36, I0) = R0;
      JUMP 0x8232cc;                         // -> wr_uslt_fi_249.
.GLOBAL wr_uslt_else_248.;
wr_uslt_else_248.:
      R0 = R0 - R0;                     // 0.0
      DM(36, I0) = R0;
.GLOBAL wr_uslt_fi_249.;
wr_uslt_fi_249.:
      R0 = DM(-1, I5);
      R1 = DM(36, I0);
      F0 = F0 + F1;
      DM(-1, I5) = R0;
      R0 = DM(-31, I0);
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      COMP(F0, F1);
      IF LE JUMP 0x8232e3;                   // -> wr_uslt_else_250.
      R0 = DM(-1, I5);
      R1 = DM(40, I2);
      F0 = F0 + F1;
      DM(-1, I5) = R0;
.GLOBAL wr_uslt_else_250.;
wr_uslt_else_250.:
      R0 = DM(64, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x8232f3;                   // -> wr_uslt_else_251.
      R0 = R0 - R0;                     // 0.0
      DM(65, I0) = R0;
      JUMP 0x8232f9;                         // -> wr_uslt_fi_252.
.GLOBAL wr_uslt_else_251.;
wr_uslt_else_251.:
      R0 = 0x3e800000;                  // 0.25
      DM(65, I0) = R0;
.GLOBAL wr_uslt_fi_252.;
wr_uslt_fi_252.:
      R0 = 0x3f19999a;                  // 0.6000000238418579
      R1 = DM(74, I5);
      F0 = F0 * F1;
      R1 = 0x3e19999a;                  // 0.15000000596046448
      F0 = F1 + F0;
      R1 = DM(101, I5);
      F0 = F0 * F1;
      R1 = DM(65, I0);
      F0 = F0 * F1;
      DM(105, I0) = R0;
      R0 = DM(56, I5);
      R1 = 0x3df5c28f;                  // 0.11999999731779099
      F0 = F0 * F1;
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      F0 = F1 + F0;
      DM(67, I0) = R0;
      R0 = DM(67, I0);
      I12 = 0x823326;                        // return address - 1: wr_uslt_ret_253. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_253.;
wr_uslt_ret_253.:
      R1 = DM(-32, I0);
      R2 = -0x40800000;                 // -1.0
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x823338;                        // return address - 1: wr_uslt_ret_254. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_254.;
wr_uslt_ret_254.:
      R1 = DM(105, I0);
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      I12 = 0x823348;                        // return address - 1: wr_uslt_ret_255. - 1
      JUMP 0x825e8a;                         // -> wr_uslt_sub_s_log2.
.GLOBAL wr_uslt_ret_255.;
wr_uslt_ret_255.:
      R1 = 0x44960000;                  // 1200.0
      F0 = F1 * F0;
      DM(50, I0) = R0;
      R0 = DM(-1, I5);
      R1 = DM(50, I0);
      F0 = F0 + F1;
      DM(-1, I5) = R0;
      R0 = DM(56, I2);
      R1 = 0x3f2b9a18;                  // 0.6703200340270996
      F0 = F0 * F1;
      DM(56, I2) = R0;
      R0 = DM(64, I2);
      R0 = PASS R0;
      IF NE JUMP 0x8233a9;                   // -> wr_uslt_else_256.
      R0 = DM(106, I5);
      R1 = 0x3eb33333;                  // 0.3499999940395355
      COMP(F0, F1);
      IF LE JUMP 0x8233a9;                   // -> wr_uslt_else_257.
      R0 = DM(108, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x8233a9;                   // -> wr_uslt_else_258.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x82337e;                        // return address - 1: wr_uslt_ret_259. - 1
      JUMP 0x825e67;                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_259.;
wr_uslt_ret_259.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(106, I5);
      R2 = DM(106, I5);
      F1 = F1 * F2;
      R2 = DM(106, I5);
      F1 = F1 * F2;
      R2 = 0x3a2ec33e;                  // 0.0006666666595265269
      F1 = F1 * F2;
      R2 = 0x40c00000;                  // 6.0
      F1 = F1 * F2;
      COMP(F0, F1);
      IF GE JUMP 0x8233a9;                   // -> wr_uslt_else_260.
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(106, I5);
      F0 = F0 * F1;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F1 + F0;
      DM(56, I2) = R0;
.GLOBAL wr_uslt_else_260.;
wr_uslt_else_260.:
.GLOBAL wr_uslt_else_258.;
wr_uslt_else_258.:
.GLOBAL wr_uslt_else_257.;
wr_uslt_else_257.:
.GLOBAL wr_uslt_else_256.;
wr_uslt_else_256.:
      R0 = DM(-1, I5);
      R1 = 0x3a5a740e;                  // 0.0008333333535119891
      F0 = F0 * F1;
      I12 = 0x8233b4;                        // return address - 1: wr_uslt_ret_261. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_261.;
wr_uslt_ret_261.:
      R1 = DM(61, I2);
      F0 = F1 * F0;
      DM(-6, I0) = R0;
      R0 = DM(-6, I0);
      R1 = 0x41c80000;                  // 25.0
      F0 = MAX(F0, F1);
      I12 = 0x8233c7;                        // return address - 1: wr_uslt_ret_262. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_262.;
wr_uslt_ret_262.:
      R1 = 0x473b8000;                  // 48000.0
      F0 = F1 * F0;
      DM(-9, I0) = R0;
      R0 = DM(-26, I0);
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      R1 = 0x3f0ccccd;                  // 0.550000011920929
      F0 = F1 * F0;
      R1 = 0x3ee66666;                  // 0.44999998807907104
      R2 = DM(-12, I0);
      F1 = F1 * F2;
      R2 = 0x3f0ccccd;                  // 0.550000011920929
      F1 = F2 + F1;
      F0 = F0 * F1;
      R1 = 0x3ea3d70a;                  // 0.3199999928474426
      F0 = F1 + F0;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      R2 = DM(56, I5);
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 - F1;
      F0 = F0 * F1;
      DM(53, I5) = R0;
      R0 = DM(-3, I0);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF EQ JUMP 0x823432;                   // -> wr_uslt_else_263.
      R0 = DM(-3, I0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x823425;                   // -> wr_uslt_else_264.
      R1 = 0xda24260;                   // 1.0000000031710769e-30
      F1 = MAX(F0, F1);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x82341c;                        // return address - 1: wr_uslt_ret_265. - 1
      JUMP 0x825ffc;                         // -> wr_uslt_sub_rsqrt.
.GLOBAL wr_uslt_ret_265.;
wr_uslt_ret_265.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      JUMP 0x823426;                         // -> wr_uslt_fi_266.
.GLOBAL wr_uslt_else_264.;
wr_uslt_else_264.:
      R0 = R0 - R0;                     // 0.0
.GLOBAL wr_uslt_fi_266.;
wr_uslt_fi_266.:
      I12 = 0x82342b;                        // return address - 1: wr_uslt_ret_267. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_267.;
wr_uslt_ret_267.:
      R1 = DM(53, I5);
      F0 = F1 * F0;
      DM(53, I5) = R0;
.GLOBAL wr_uslt_else_263.;
wr_uslt_else_263.:
      R0 = DM(53, I5);
      R1 = 0x3da3d70a;                  // 0.07999999821186066
      F0 = MAX(F0, F1);
      R1 = 0x3f733333;                  // 0.949999988079071
      F0 = MIN(F0, F1);
      DM(53, I5) = R0;
      I12 = 0x823445;                        // return address - 1: wr_uslt_ret_268. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_268.;
wr_uslt_ret_268.:
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(53, I5);
      F1 = F1 - F2;
      F0 = F1 * F0;
      DM(80, I0) = R0;
      R0 = DM(-9, I0);
      R1 = DM(80, I0);
      F0 = F0 - F1;
      R1 = 0x44ff8000;                  // 2044.0
      F0 = MIN(F0, F1);
      DM(13, I0) = R0;
      R0 = DM(-19, I0);
      R1 = 0x3ecccccd;                  // 0.4000000059604645
      F0 = F0 * F1;
      R1 = 0x3d23d70a;                  // 0.03999999910593033
      F0 = F1 + F0;
      DM(101, I0) = R0;
      R0 = DM(13, I0);
      R1 = DM(101, I0);
      F0 = F0 * F1;
      R1 = 0x3fc00000;                  // 1.5
      F0 = MAX(F0, F1);
      R1 = 0x44ff8000;                  // 2044.0
      F0 = MIN(F0, F1);
      DM(7, I5) = R0;
      R0 = DM(13, I0);
      R1 = DM(7, I5);
      F0 = F0 - F1;
      R1 = 0x3fc00000;                  // 1.5
      F0 = MAX(F0, F1);
      R1 = 0x44ff8000;                  // 2044.0
      F0 = MIN(F0, F1);
      DM(12, I5) = R0;
      R0 = DM(-9, I0);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = DM(7, I5);
      F0 = F1 + F0;
      R1 = 0x40000000;                  // 2.0
      F0 = MAX(F0, F1);
      R1 = 0x44ff8000;                  // 2044.0
      F0 = MIN(F0, F1);
      DM(87, I0) = R0;
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      R1 = 0x3ee66666;                  // 0.44999998807907104
      F0 = F0 * F1;
      R1 = DM(-6, I0);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      I12 = 0x8234be;                        // return address - 1: wr_uslt_ret_269. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_269.;
wr_uslt_ret_269.:
      DM(-30, I5) = R0;
      R0 = DM(-31, I0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x8234db;                   // -> wr_uslt_else_270.
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(-31, I0);
      F0 = F0 * F1;
      R1 = DM(-31, I0);
      F0 = F0 * F1;
      R1 = 0x3f7eb852;                  // 0.9950000047683716
      F0 = F1 - F0;
      DM(52, I5) = R0;
      JUMP 0x8234e0;                         // -> wr_uslt_fi_271.
.GLOBAL wr_uslt_else_270.;
wr_uslt_else_270.:
      R0 = 0x3f7eb852;                  // 0.9950000047683716
      DM(52, I5) = R0;
.GLOBAL wr_uslt_fi_271.;
wr_uslt_fi_271.:
      R0 = DM(121, I5);
      R1 = 0x42280000;                  // 42.0
      COMP(F0, F1);
      IF LE JUMP 0x8234fb;                   // -> wr_uslt_else_272.
      R0 = DM(121, I5);
      R1 = 0x42280000;                  // 42.0
      F0 = F0 - F1;
      R1 = 0x3c40c0c1;                  // 0.0117647061124444
      F0 = F0 * F1;
      DM(104, I5) = R0;
      JUMP 0x8234ff;                         // -> wr_uslt_fi_273.
.GLOBAL wr_uslt_else_272.;
wr_uslt_else_272.:
      R0 = R0 - R0;                     // 0.0
      DM(104, I5) = R0;
.GLOBAL wr_uslt_fi_273.;
wr_uslt_fi_273.:
      R0 = -0x4099999a;                 // -0.8999999761581421
      R1 = DM(104, I5);
      F0 = F0 * F1;
      DM(24, I5) = R0;
      R0 = DM(104, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x823561;                   // -> wr_uslt_else_274.
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(24, I5);
      F0 = F0 + F1;
      I12 = 0x82351b;                        // return address - 1: wr_uslt_ret_275. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_275.;
wr_uslt_ret_275.:
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(24, I5);
      F1 = F1 - F2;
      F0 = F1 * F0;
      DM(6, I0) = R0;
      R0 = DM(6, I0);
      R1 = DM(13, I0);
      R2 = 0x3e800000;                  // 0.25
      F1 = F1 * F2;
      COMP(F0, F1);
      IF LE JUMP 0x823550;                   // -> wr_uslt_else_276.
      R0 = DM(13, I0);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 * F1;
      DM(6, I0) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(6, I0);
      F0 = F0 + F1;
      I12 = 0x823545;                        // return address - 1: wr_uslt_ret_277. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_277.;
wr_uslt_ret_277.:
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(6, I0);
      F1 = F1 - F2;
      F0 = F1 * F0;
      DM(24, I5) = R0;
.GLOBAL wr_uslt_else_276.;
wr_uslt_else_276.:
      R0 = DM(7, I5);
      R1 = DM(6, I0);
      F0 = F0 - F1;
      R1 = 0x3fc00000;                  // 1.5
      F0 = MAX(F0, F1);
      R1 = 0x44ff8000;                  // 2044.0
      F0 = MIN(F0, F1);
      DM(7, I5) = R0;
.GLOBAL wr_uslt_else_274.;
wr_uslt_else_274.:
      R0 = DM(126, I5);
      R1 = 0x425c0000;                  // 55.0
      COMP(F0, F1);
      IF LE JUMP 0x82358c;                   // -> wr_uslt_else_278.
      R0 = DM(126, I5);
      R1 = 0x425c0000;                  // 55.0
      F0 = F0 - F1;
      R1 = 0x3c638e39;                  // 0.013888888992369175
      F0 = F0 * F1;
      DM(58, I0) = R0;
      R0 = DM(58, I0);
      R1 = DM(58, I0);
      F0 = F0 * F1;
      R1 = 0x42700000;                  // 60.0
      F0 = F0 * F1;
      R0 = TRUNC F0;
      R12 = 0x1;
      R0 = R12 + R0;
      DM(33, I5) = R0;
      JUMP 0x823590;                         // -> wr_uslt_fi_279.
.GLOBAL wr_uslt_else_278.;
wr_uslt_else_278.:
      R0 = 0x1;
      DM(33, I5) = R0;
.GLOBAL wr_uslt_fi_279.;
wr_uslt_fi_279.:
      R0 = DM(127, I5);
      R1 = 0x42000000;                  // 32.0
      COMP(F0, F1);
      IF LE JUMP 0x8235aa;                   // -> wr_uslt_else_280.
      R0 = DM(127, I5);
      R1 = 0x42000000;                  // 32.0
      F0 = F0 - F1;
      R1 = 0x3c2c7692;                  // 0.010526316240429878
      F0 = F0 * F1;
      DM(5, I5) = R0;
      JUMP 0x8235ad;                         // -> wr_uslt_fi_281.
.GLOBAL wr_uslt_else_280.;
wr_uslt_else_280.:
      R0 = R0 - R0;                     // 0.0
      DM(5, I5) = R0;
.GLOBAL wr_uslt_fi_281.;
wr_uslt_fi_281.:
      R0 = DM(74, I5);
      R1 = 0x3f59999a;                  // 0.8500000238418579
      F0 = F0 * F1;
      R1 = DM(-10, I0);
      F0 = F0 + F1;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      R2 = DM(106, I5);
      F1 = F1 * F2;
      R2 = DM(112, I2);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = MIN(F1, F0);
      DM(14, I0) = R0;
      R0 = DM(14, I0);
      R1 = 0x40866666;                  // 4.199999809265137
      F0 = F0 * F1;
      R1 = 0x40b00000;                  // 5.5
      F0 = F1 - F0;
      DM(100, I5) = R0;
      R0 = DM(29, I0);
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F0 * F1;
      R1 = 0x3f6b851f;                  // 0.9200000166893005
      F0 = F1 - F0;
      DM(65, I5) = R0;
      R0 = DM(14, I0);
      R1 = 0x3f333333;                  // 0.699999988079071
      COMP(F0, F1);
      IF LE JUMP 0x8235fe;                   // -> wr_uslt_else_282.
      R0 = DM(14, I0);
      R1 = 0x3f333333;                  // 0.699999988079071
      F0 = F0 - F1;
      R1 = 0x3fcccccd;                  // 1.600000023841858
      F0 = F0 * F1;
      DM(-8, I5) = R0;
      JUMP 0x823601;                         // -> wr_uslt_fi_283.
.GLOBAL wr_uslt_else_282.;
wr_uslt_else_282.:
      R0 = R0 - R0;                     // 0.0
      DM(-8, I5) = R0;
.GLOBAL wr_uslt_fi_283.;
wr_uslt_fi_283.:
      R0 = DM(104, I0);
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      I12 = 0x82360d;                        // return address - 1: wr_uslt_ret_284. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_284.;
wr_uslt_ret_284.:
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x82361b;                        // return address - 1: wr_uslt_ret_285. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_285.;
wr_uslt_ret_285.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(-22, I5) = R0;
      R0 = 0x3a35fb2d;                  // 0.0006942030158825219
      DM(88, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      R1 = DM(24, I0);
      F0 = F0 * F1;
      R1 = DM(52, I0);
      F0 = F0 + F1;
      R1 = DM(106, I5);
      R2 = 0x3e19999a;                  // 0.15000000596046448
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = MIN(F1, F0);
      DM(95, I5) = R0;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      COMP(F0, F1);
      IF LE JUMP 0x82365c;                   // -> wr_uslt_else_286.
      R0 = DM(95, I5);
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F0 - F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F1 + F0;
      DM(95, I5) = R0;
.GLOBAL wr_uslt_else_286.;
wr_uslt_else_286.:
      R0 = DM(56, I5);
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x3ff33333;                  // 1.899999976158142
      F0 = F0 * F1;
      I12 = 0x82366b;                        // return address - 1: wr_uslt_ret_287. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_287.;
wr_uslt_ret_287.:
      DM(18, I0) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-26, I0);
      F0 = F0 - F1;
      R1 = 0x3cf5c28f;                  // 0.029999999329447746
      F0 = F1 * F0;
      R1 = 0x3ca3d70a;                  // 0.019999999552965164
      F0 = F1 + F0;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      I12 = 0x823687;                        // return address - 1: wr_uslt_ret_288. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_288.;
wr_uslt_ret_288.:
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x823695;                        // return address - 1: wr_uslt_ret_289. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_289.;
wr_uslt_ret_289.:
      DM(-15, I0) = R0;
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      R1 = 0x43910000;                  // 290.0
      F0 = F0 * F1;
      R1 = DM(18, I0);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-22, I0) = R0;
      R0 = DM(-22, I0);
      R1 = 0x3fc90fdb;                  // 1.5707963705062866
      F0 = F0 + F1;
      I12 = 0x8236b3;                        // return address - 1: wr_uslt_ret_290. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_290.;
wr_uslt_ret_290.:
      R1 = DM(-15, I0);
      F0 = F1 * F0;
      DM(341, I5) = R0;
      R0 = DM(-22, I0);
      I12 = 0x8236c2;                        // return address - 1: wr_uslt_ret_291. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_291.;
wr_uslt_ret_291.:
      R1 = DM(-15, I0);
      F0 = F1 * F0;
      DM(345, I5) = R0;
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      R1 = 0x43eb0000;                  // 470.0
      F0 = F0 * F1;
      R1 = DM(18, I0);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-22, I0) = R0;
      R0 = DM(-22, I0);
      R1 = 0x3fc90fdb;                  // 1.5707963705062866
      F0 = F0 + F1;
      I12 = 0x8236e5;                        // return address - 1: wr_uslt_ret_292. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_292.;
wr_uslt_ret_292.:
      R1 = DM(-15, I0);
      F0 = F1 * F0;
      DM(342, I5) = R0;
      R0 = DM(-22, I0);
      I12 = 0x8236f4;                        // return address - 1: wr_uslt_ret_293. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_293.;
wr_uslt_ret_293.:
      R1 = DM(-15, I0);
      F0 = F1 * F0;
      DM(346, I5) = R0;
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      R1 = 0x448fc000;                  // 1150.0
      F0 = F0 * F1;
      R1 = DM(18, I0);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-22, I0) = R0;
      R0 = DM(-22, I0);
      R1 = 0x3fc90fdb;                  // 1.5707963705062866
      F0 = F0 + F1;
      I12 = 0x823717;                        // return address - 1: wr_uslt_ret_294. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_294.;
wr_uslt_ret_294.:
      R1 = DM(-15, I0);
      F0 = F1 * F0;
      DM(343, I5) = R0;
      R0 = DM(-22, I0);
      I12 = 0x823726;                        // return address - 1: wr_uslt_ret_295. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_295.;
wr_uslt_ret_295.:
      R1 = DM(-15, I0);
      F0 = F1 * F0;
      DM(347, I5) = R0;
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      R1 = 0x45228000;                  // 2600.0
      F0 = F0 * F1;
      R1 = DM(18, I0);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-22, I0) = R0;
      R0 = DM(-22, I0);
      R1 = 0x3fc90fdb;                  // 1.5707963705062866
      F0 = F0 + F1;
      I12 = 0x823749;                        // return address - 1: wr_uslt_ret_296. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_296.;
wr_uslt_ret_296.:
      R1 = DM(-15, I0);
      F0 = F1 * F0;
      DM(344, I5) = R0;
      R0 = DM(-22, I0);
      I12 = 0x823758;                        // return address - 1: wr_uslt_ret_297. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_297.;
wr_uslt_ret_297.:
      R1 = DM(-15, I0);
      F0 = F1 * F0;
      DM(348, I5) = R0;
      R0 = DM(30, I5);
      R1 = 0x40900000;                  // 4.5
      F0 = F0 * F1;
      R1 = DM(24, I2);
      R2 = 0x40000000;                  // 2.0
      F1 = F1 * F2;
      R2 = DM(30, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      I12 = 0x823775;                        // return address - 1: wr_uslt_ret_298. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_298.;
wr_uslt_ret_298.:
      R1 = 0x43960000;                  // 300.0
      F0 = F1 * F0;
      DM(91, I0) = R0;
      R0 = DM(91, I0);
      R1 = 0x467a0000;                  // 16000.0
      F0 = MIN(F0, F1);
      R1 = 0x40490fdb;                  // 3.1415927410125732
      F0 = F1 * F0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(0, I0) = R0;
      R0 = DM(0, I0);
      R1 = 0x3fc90fdb;                  // 1.5707963705062866
      F0 = F0 + F1;
      I12 = 0x82379c;                        // return address - 1: wr_uslt_ret_299. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_299.;
wr_uslt_ret_299.:
      DM(-27, I0) = R0;
      R0 = DM(-27, I0);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      DM(22, I0) = R0;
      R0 = DM(22, I0);
      R1 = 0x33d6bf95;                  // 1.0000000116860974e-07
      COMP(F0, F1);
      IF GE JUMP 0x8237c4;                   // -> wr_uslt_else_300.
      R0 = DM(-27, I0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x8237bf;                   // -> wr_uslt_else_301.
      R0 = -0x4c29406b;                 // -1.0000000116860974e-07
      DM(-27, I0) = R0;
      JUMP 0x8237c4;                         // -> wr_uslt_fi_302.
.GLOBAL wr_uslt_else_301.;
wr_uslt_else_301.:
      R0 = 0x33d6bf95;                  // 1.0000000116860974e-07
      DM(-27, I0) = R0;
.GLOBAL wr_uslt_fi_302.;
wr_uslt_fi_302.:
.GLOBAL wr_uslt_else_300.;
wr_uslt_else_300.:
      R0 = DM(0, I0);
      I12 = 0x8237cb;                        // return address - 1: wr_uslt_ret_303. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_303.;
wr_uslt_ret_303.:
      R1 = DM(-27, I0);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x8237d7;                        // return address - 1: wr_uslt_ret_304. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_304.;
wr_uslt_ret_304.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      DM(16, I0) = R0;
      R0 = DM(16, I0);
      R1 = 0x3eaaaaab;                  // 0.3333333432674408
      F0 = F0 + F1;
      R1 = DM(16, I0);
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      I12 = 0x8237f3;                        // return address - 1: wr_uslt_ret_305. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_305.;
wr_uslt_ret_305.:
      DM(20, I5) = R0;
      R0 = DM(16, I0);
      R1 = DM(20, I5);
      F0 = F0 * F1;
      DM(21, I5) = R0;
      R0 = DM(16, I0);
      R1 = DM(21, I5);
      F0 = F0 * F1;
      DM(22, I5) = R0;
      R0 = 0x40800000;                  // 4.0
      R1 = DM(114, I5);
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      R0 = TRUNC F0;
      R12 = 0x2;
      R0 = R12 + R0;
      DM(59, I5) = R0;
      R0 = DM(64, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x82397d;                   // -> wr_uslt_else_306.
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-8, I0);
      F0 = F0 + F1;
      DM(74, I0) = R0;
      R0 = 0x6;
      DM(3, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(47, I5) = R0;
      DM(46, I5) = R0;
.GLOBAL wr_uslt_vloop_307.;
wr_uslt_vloop_307.:
      R9 = DM(47, I5);
      R9 = LSHIFT R9 BY 2;
      R12 = DM(113, I5);
      R12 = R12 + R9;
      I3 = R12;
      R12 = -0x6efffb0c;
      R12 = R12 + R9;
      I4 = R12;
      R12 = DM(47, I5);
      R12 = LSHIFT R12 BY 2;
      R13 = -0x6dffff60;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(54, I0) = R0;
      R0 = DM(46, I5);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(55, I0) = R0;
      R0 = DM(55, I0);
      R1 = DM(54, I0);
      F0 = F0 - F1;
      R1 = DM(-12, I0);
      F0 = F0 * F1;
      R1 = DM(54, I0);
      F0 = F1 + F0;
      DM(79, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP 0x823875;                   // -> wr_uslt_else_308.
      R0 = R0 - R0;                     // 0.0
      DM(53, I0) = R0;
      JUMP 0x82388b;                         // -> wr_uslt_fi_309.
.GLOBAL wr_uslt_else_308.;
wr_uslt_else_308.:
      R0 = DM(79, I5);
      I12 = 0x82387d;                        // return address - 1: wr_uslt_ret_310. - 1
      JUMP 0x825e8a;                         // -> wr_uslt_sub_s_log2.
.GLOBAL wr_uslt_ret_310.;
wr_uslt_ret_310.:
      R1 = DM(74, I0);
      F0 = F1 * F0;
      I12 = 0x823888;                        // return address - 1: wr_uslt_ret_311. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_311.;
wr_uslt_ret_311.:
      DM(53, I0) = R0;
.GLOBAL wr_uslt_fi_309.;
wr_uslt_fi_309.:
      R0 = DM(-6, I0);
      R1 = DM(53, I0);
      F0 = F0 * F1;
      R1 = DM(-14, I0);
      R2 = 0x3ca3d70a;                  // 0.019999999552965164
      F1 = F1 * F2;
      R2 = DM(24, I2);
      F1 = F1 * F2;
      R2 = DM(55, I0);
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 + F1;
      F0 = F0 * F1;
      DM(25, I5) = R0;
      R0 = DM(148, I3);
      R1 = DM(103, I5);
      F0 = F0 * F1;
      R1 = 0x3b23d70a;                  // 0.0024999999441206455
      F0 = F0 * F1;
      I12 = 0x8238b4;                        // return address - 1: wr_uslt_ret_312. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_312.;
wr_uslt_ret_312.:
      R1 = DM(25, I5);
      F0 = F1 * F0;
      DM(25, I5) = R0;
      R1 = 0x469c4000;                  // 20000.0
      F0 = MIN(F0, F1);
      DM(25, I5) = R0;
      R0 = 0x3f19999a;                  // 0.6000000238418579
      R1 = DM(46, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(-3, I0);
      F0 = F0 * F1;
      I12 = 0x8238d5;                        // return address - 1: wr_uslt_ret_313. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_313.;
wr_uslt_ret_313.:
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(-26, I0);
      F1 = F1 - F2;
      R2 = 0x3f666666;                  // 0.8999999761581421
      F1 = F1 * F2;
      R2 = 0x3d23d70a;                  // 0.03999999910593033
      F1 = F2 + F1;
      R2 = 0x3f800000;                  // 1.0
      R3 = DM(56, I5);
      F2 = F2 + F3;
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(10, I5) = R0;
      R0 = 0x3f59999a;                  // 0.8500000238418579
      R1 = DM(-31, I0);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      R1 = DM(10, I5);
      F0 = F1 * F0;
      DM(10, I5) = R0;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      I12 = 0x82390a;                        // return address - 1: wr_uslt_ret_314. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_314.;
wr_uslt_ret_314.:
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x823918;                        // return address - 1: wr_uslt_ret_315. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_315.;
wr_uslt_ret_315.:
      DM(80, I5) = R0;
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      R1 = DM(25, I5);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      R1 = 0x3fc90fdb;                  // 1.5707963705062866
      F0 = F0 + F1;
      I12 = 0x82392f;                        // return address - 1: wr_uslt_ret_316. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_316.;
wr_uslt_ret_316.:
      R1 = DM(80, I5);
      F0 = F1 * F0;
      DM(79, I0) = R0;
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      R1 = DM(25, I5);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      I12 = 0x823947;                        // return address - 1: wr_uslt_ret_317. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_317.;
wr_uslt_ret_317.:
      R1 = DM(80, I5);
      F0 = F1 * F0;
      DM(78, I0) = R0;
      R9 = DM(47, I5);
      R9 = LSHIFT R9 BY 2;
      R12 = -0x6efff98c;
      R12 = R12 + R9;
      I4 = R12;
      R0 = DM(79, I0);
      DM(0, I4) = R0;
      R0 = DM(78, I0);
      DM(6, I4) = R0;
      R0 = DM(46, I5);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(46, I5) = R0;
      R9 = DM(47, I5);
      R12 = 0x1;
      R9 = R12 + R9;
      DM(47, I5) = R9;
      R0 = DM(3, I5);
      R0 = R0 - R12;
      DM(3, I5) = R0;
      IF NE JUMP 0x823832;                   // -> wr_uslt_vloop_307.
.GLOBAL wr_uslt_else_306.;
wr_uslt_else_306.:
      R0 = DM(64, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x823c47;                   // -> wr_uslt_else_318.
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-12, I0);
      F0 = F0 - F1;
      R1 = 0x3e19999a;                  // 0.15000000596046448
      F0 = F0 * F1;
      R1 = 0x3cf5c28f;                  // 0.029999999329447746
      F0 = F1 + F0;
      R1 = DM(74, I5);
      R2 = 0x3da3d70a;                  // 0.07999999821186066
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(94, I0) = R0;
      R0 = 0x41f00000;                  // 30.0
      R1 = DM(30, I2);
      F0 = F0 * F1;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      R2 = DM(74, I5);
      F1 = F1 + F2;
      F0 = F0 * F1;
      R1 = 0x40400000;                  // 3.0
      R2 = DM(-12, I0);
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 + F1;
      F0 = F1 + F0;
      R1 = DM(-6, I0);
      F0 = F1 * F0;
      R1 = 0x451c4000;                  // 2500.0
      R2 = DM(101, I5);
      F1 = F1 * F2;
      R2 = DM(30, I2);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = 0x3ecccccd;                  // 0.4000000059604645
      R2 = DM(-26, I0);
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 - F1;
      F0 = F0 * F1;
      R1 = 0x467a0000;                  // 16000.0
      F0 = MIN(F1, F0);
      DM(68, I0) = R0;
      R0 = 0x41c80000;                  // 25.0
      R1 = DM(-12, I0);
      F0 = F0 * F1;
      R1 = 0x40400000;                  // 3.0
      F0 = F1 + F0;
      R1 = DM(-6, I0);
      F0 = F1 * F0;
      R1 = 0x3f000000;                  // 0.5
      R2 = DM(30, I2);
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 + F1;
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      R2 = DM(-26, I0);
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 - F1;
      F0 = F0 * F1;
      R1 = 0x468ca000;                  // 18000.0
      F0 = MIN(F1, F0);
      DM(100, I0) = R0;
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = DM(100, I0);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x823a25;                        // return address - 1: wr_uslt_ret_319. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_319.;
wr_uslt_ret_319.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(-29, I5) = R0;
      R0 = DM(94, I0);
      R1 = 0x40200000;                  // 2.5
      F0 = F0 * F1;
      R1 = DM(30, I2);
      R2 = DM(28, I2);
      F1 = F1 - F2;
      R2 = R2 - R2;                     // 0.0
      F1 = MAX(F2, F1);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(-6, I0);
      F0 = F1 * F0;
      DM(59, I0) = R0;
      R0 = DM(59, I0);
      I12 = 0x823a4f;                        // return address - 1: wr_uslt_ret_320. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_320.;
wr_uslt_ret_320.:
      R1 = 0x473b8000;                  // 48000.0
      F0 = F1 * F0;
      DM(48, I0) = R0;
      R0 = DM(48, I0);
      R1 = 0x3d800000;                  // 0.0625
      F0 = F0 * F1;
      DM(39, I0) = R0;
      R0 = DM(-8, I0);
      DM(79, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP 0x823a6f;                   // -> wr_uslt_else_321.
      R0 = R0 - R0;                     // 0.0
      DM(45, I0) = R0;
      JUMP 0x823a85;                         // -> wr_uslt_fi_322.
.GLOBAL wr_uslt_else_321.;
wr_uslt_else_321.:
      R0 = DM(79, I5);
      I12 = 0x823a77;                        // return address - 1: wr_uslt_ret_323. - 1
      JUMP 0x825e8a;                         // -> wr_uslt_sub_s_log2.
.GLOBAL wr_uslt_ret_323.;
wr_uslt_ret_323.:
      R1 = 0x3f333333;                  // 0.699999988079071
      F0 = F1 * F0;
      I12 = 0x823a82;                        // return address - 1: wr_uslt_ret_324. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_324.;
wr_uslt_ret_324.:
      DM(45, I0) = R0;
.GLOBAL wr_uslt_fi_322.;
wr_uslt_fi_322.:
      R0 = -0x408ccccd;                 // -0.949999988079071
      R1 = DM(45, I0);
      F0 = F0 * F1;
      DM(-25, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-25, I5);
      F0 = F0 + F1;
      I12 = 0x823a98;                        // return address - 1: wr_uslt_ret_325. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_325.;
wr_uslt_ret_325.:
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(-25, I5);
      F1 = F1 - F2;
      F0 = F1 * F0;
      R1 = DM(39, I0);
      COMP(F0, F1);
      IF LE JUMP 0x823abd;                   // -> wr_uslt_else_326.
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(39, I0);
      F0 = F0 + F1;
      I12 = 0x823ab2;                        // return address - 1: wr_uslt_ret_327. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_327.;
wr_uslt_ret_327.:
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(39, I0);
      F1 = F1 - F2;
      F0 = F1 * F0;
      DM(-25, I5) = R0;
.GLOBAL wr_uslt_else_326.;
wr_uslt_else_326.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-25, I5);
      F0 = F0 + F1;
      I12 = 0x823ac8;                        // return address - 1: wr_uslt_ret_328. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_328.;
wr_uslt_ret_328.:
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(-25, I5);
      F1 = F1 - F2;
      R2 = 0x40800000;                  // 4.0
      F1 = F2 * F1;
      F0 = F1 * F0;
      R1 = DM(-29, I5);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x823ae1;                        // return address - 1: wr_uslt_ret_329. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_329.;
wr_uslt_ret_329.:
      F1 = PASS F0;
      F0 = PASS F2;
      R2 = 0x3f800000;                  // 1.0
      R3 = DM(-29, I5);
      F2 = F2 - F3;
      F1 = F2 * F1;
      R2 = DM(48, I0);
      F1 = F2 - F1;
      F0 = F1 - F0;
      R1 = 0x40000000;                  // 2.0
      F0 = MAX(F0, F1);
      R1 = 0x44ff8000;                  // 2044.0
      F0 = MIN(F0, F1);
      DM(-34, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-26, I0);
      F0 = F0 - F1;
      DM(51, I0) = R0;
      R0 = DM(51, I0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x823b26;                   // -> wr_uslt_else_330.
      R1 = 0xda24260;                   // 1.0000000031710769e-30
      F1 = MAX(F0, F1);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x823b1d;                        // return address - 1: wr_uslt_ret_331. - 1
      JUMP 0x825ffc;                         // -> wr_uslt_sub_rsqrt.
.GLOBAL wr_uslt_ret_331.;
wr_uslt_ret_331.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      JUMP 0x823b27;                         // -> wr_uslt_fi_332.
.GLOBAL wr_uslt_else_330.;
wr_uslt_else_330.:
      R0 = R0 - R0;                     // 0.0
.GLOBAL wr_uslt_fi_332.;
wr_uslt_fi_332.:
      R1 = DM(51, I0);
      F0 = F1 * F0;
      R1 = 0x40200000;                  // 2.5
      F0 = F0 * F1;
      R1 = 0x3d4ccccd;                  // 0.05000000074505806
      F0 = F1 + F0;
      R1 = 0x3f000000;                  // 0.5
      R2 = DM(56, I5);
      F1 = F1 + F2;
      F0 = F0 * F1;
      R1 = DM(-3, I0);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x823b46;                        // return address - 1: wr_uslt_ret_333. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_333.;
wr_uslt_ret_333.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      R2 = DM(-31, I0);
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 - F1;
      F0 = F0 * F1;
      DM(95, I0) = R0;
      R0 = DM(95, I0);
      R1 = DM(59, I0);
      F0 = F0 * F1;
      I12 = 0x823b66;                        // return address - 1: wr_uslt_ret_334. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_334.;
wr_uslt_ret_334.:
      R1 = -0x3fc00000;                 // -3.0
      R2 = 0x40549a78;                  // 3.321928024291992
      F1 = F1 * F2;
      F0 = F1 * F0;
      I12 = 0x823b75;                        // return address - 1: wr_uslt_ret_335. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_335.;
wr_uslt_ret_335.:
      DM(35, I5) = R0;
      R0 = 0x40000000;                  // 2.0
      R1 = DM(-14, I0);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = 0x3fc00000;                  // 1.5
      R2 = DM(106, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(58, I5) = R0;
      I12 = 0x823b92;                        // return address - 1: wr_uslt_ret_336. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_336.;
wr_uslt_ret_336.:
      DM(41, I5) = R0;
      R0 = DM(68, I0);
      R1 = 0x468ca000;                  // 18000.0
      F0 = MIN(F0, F1);
      R1 = 0x40490fdb;                  // 3.1415927410125732
      F0 = F1 * F0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(0, I0) = R0;
      R0 = DM(0, I0);
      R1 = 0x3fc90fdb;                  // 1.5707963705062866
      F0 = F0 + F1;
      I12 = 0x823bb3;                        // return address - 1: wr_uslt_ret_337. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_337.;
wr_uslt_ret_337.:
      DM(-27, I0) = R0;
      R0 = DM(-27, I0);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      DM(22, I0) = R0;
      R0 = DM(22, I0);
      R1 = 0x33d6bf95;                  // 1.0000000116860974e-07
      COMP(F0, F1);
      IF GE JUMP 0x823bdb;                   // -> wr_uslt_else_338.
      R0 = DM(-27, I0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x823bd6;                   // -> wr_uslt_else_339.
      R0 = -0x4c29406b;                 // -1.0000000116860974e-07
      DM(-27, I0) = R0;
      JUMP 0x823bdb;                         // -> wr_uslt_fi_340.
.GLOBAL wr_uslt_else_339.;
wr_uslt_else_339.:
      R0 = 0x33d6bf95;                  // 1.0000000116860974e-07
      DM(-27, I0) = R0;
.GLOBAL wr_uslt_fi_340.;
wr_uslt_fi_340.:
.GLOBAL wr_uslt_else_338.;
wr_uslt_else_338.:
      R0 = DM(0, I0);
      I12 = 0x823be2;                        // return address - 1: wr_uslt_ret_341. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_341.;
wr_uslt_ret_341.:
      R1 = DM(-27, I0);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x823bee;                        // return address - 1: wr_uslt_ret_342. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_342.;
wr_uslt_ret_342.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      DM(17, I0) = R0;
      R0 = DM(-14, I0);
      R1 = 0x40200000;                  // 2.5
      F0 = F0 * F1;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F1 + F0;
      I12 = 0x823c06;                        // return address - 1: wr_uslt_ret_343. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_343.;
wr_uslt_ret_343.:
      DM(83, I0) = R0;
      R0 = DM(17, I0);
      R1 = DM(83, I0);
      F0 = F0 + F1;
      R1 = DM(17, I0);
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      I12 = 0x823c1e;                        // return address - 1: wr_uslt_ret_344. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_344.;
wr_uslt_ret_344.:
      DM(-19, I5) = R0;
      R0 = DM(17, I0);
      R1 = DM(-19, I5);
      F0 = F0 * F1;
      DM(-17, I5) = R0;
      R0 = DM(17, I0);
      R1 = DM(-17, I5);
      F0 = F0 * F1;
      DM(-16, I5) = R0;
      R0 = 0x3ef0a3d7;                  // 0.4699999988079071
      R1 = DM(-19, I0);
      F0 = F0 * F1;
      R1 = 0x3cf5c28f;                  // 0.029999999329447746
      F0 = F1 + F0;
      R1 = DM(-34, I5);
      F0 = F1 * F0;
      R0 = TRUNC F0;
      R12 = 0x1;
      R0 = MAX(R0, R12);
      DM(98, I5) = R0;
.GLOBAL wr_uslt_else_318.;
wr_uslt_else_318.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-0x6fffc7e8);
      F0 = F0 - F1;
      R1 = 0x40400000;                  // 3.0
      F0 = F1 * F0;
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      F0 = F1 + F0;
      DM(116, I5) = R0;
      R12 = DM(112, I5);
      R9 = 0x1e8;
      R12 = R12 + R9;
      I0 = R12;
      I12 = 0x823c68;                        // return address - 1: wr_uslt_rret_345. - 1
      JUMP 0x825cf9;                         // -> wr_uslt_rt_s_wand2_1.
.GLOBAL wr_uslt_rret_345.;
wr_uslt_rret_345.:
      R12 = -0x6fffc780;
      I0 = R12;                         // the cold words' window (area 0)
      R0 = DM(64, I2);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x823e6b;                   // -> wr_uslt_else_346.
      R0 = DM(-26, I0);
      R1 = 0x40800000;                  // 4.0
      F0 = F0 * F1;
      R1 = 0x3ecccccd;                  // 0.4000000059604645
      F0 = F1 + F0;
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(-17, I0);
      F1 = F1 - F2;
      R2 = 0x3f000000;                  // 0.5
      F1 = F2 + F1;
      F0 = F0 * F1;
      I12 = 0x823c93;                        // return address - 1: wr_uslt_ret_347. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_347.;
wr_uslt_ret_347.:
      R1 = DM(-32, I0);
      F0 = F1 * F0;
      DM(-28, I0) = R0;
      I12 = 0x823c9f;                        // return address - 1: wr_uslt_rret_348. - 1
      JUMP 0x825c82;                         // -> wr_uslt_rt_s_crv.
.GLOBAL wr_uslt_rret_348.;
wr_uslt_rret_348.:
      R0 = DM(-24, I0);
      DM(3, I0) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-12, I0);
      F0 = F0 - F1;
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x3e088889;                  // 0.13333334028720856
      F0 = F0 * F1;
      R1 = DM(3, I0);
      F0 = F0 * F1;
      I12 = 0x823cba;                        // return address - 1: wr_uslt_ret_349. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_349.;
wr_uslt_ret_349.:
      R1 = DM(-6, I0);
      F0 = F1 * F0;
      DM(5, I0) = R0;
      R0 = 0x41b00000;                  // 22.0
      R1 = DM(-12, I0);
      F0 = F0 * F1;
      R1 = 0x3f333333;                  // 0.699999988079071
      R2 = DM(3, I0);
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 - F1;
      F0 = F0 * F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F1 + F0;
      R1 = DM(5, I0);
      F0 = F1 * F0;
      R1 = 0x3f000000;                  // 0.5
      R2 = DM(-26, I0);
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 - F1;
      F0 = F0 * F1;
      R1 = 0x467a0000;                  // 16000.0
      F0 = MIN(F1, F0);
      DM(88, I0) = R0;
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = DM(88, I0);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x823d08;                        // return address - 1: wr_uslt_ret_350. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_350.;
wr_uslt_ret_350.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(27, I5) = R0;
      R0 = 0x3e99999a;                  // 0.30000001192092896
      R1 = DM(3, I0);
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      R2 = DM(122, I2);
      F1 = F1 * F2;
      R2 = 0x3f000000;                  // 0.5
      F1 = F2 + F1;
      F0 = F0 * F1;
      R1 = -0x41000000;                 // -0.5
      R2 = DM(-8, I0);
      F1 = F1 * F2;
      F0 = F1 - F0;
      DM(28, I5) = R0;
      R0 = DM(5, I0);
      I12 = 0x823d34;                        // return address - 1: wr_uslt_ret_351. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_351.;
wr_uslt_ret_351.:
      R1 = 0x473b8000;                  // 48000.0
      F0 = F1 * F0;
      DM(49, I0) = R0;
      R0 = DM(49, I0);
      R1 = 0x3d800000;                  // 0.0625
      F0 = F0 * F1;
      DM(38, I0) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(28, I5);
      F0 = F0 + F1;
      I12 = 0x823d4f;                        // return address - 1: wr_uslt_ret_352. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_352.;
wr_uslt_ret_352.:
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(28, I5);
      F1 = F1 - F2;
      F0 = F1 * F0;
      R1 = DM(38, I0);
      COMP(F0, F1);
      IF LE JUMP 0x823d74;                   // -> wr_uslt_else_353.
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(38, I0);
      F0 = F0 + F1;
      I12 = 0x823d69;                        // return address - 1: wr_uslt_ret_354. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_354.;
wr_uslt_ret_354.:
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(38, I0);
      F1 = F1 - F2;
      F0 = F1 * F0;
      DM(28, I5) = R0;
.GLOBAL wr_uslt_else_353.;
wr_uslt_else_353.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(28, I5);
      F0 = F0 + F1;
      I12 = 0x823d7f;                        // return address - 1: wr_uslt_ret_355. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_355.;
wr_uslt_ret_355.:
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(28, I5);
      F1 = F1 - F2;
      R2 = 0x40800000;                  // 4.0
      F1 = F2 * F1;
      F0 = F1 * F0;
      R1 = DM(27, I5);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x823d98;                        // return address - 1: wr_uslt_ret_356. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_356.;
wr_uslt_ret_356.:
      F1 = PASS F0;
      F0 = PASS F2;
      R2 = 0x3f800000;                  // 1.0
      R3 = DM(27, I5);
      F2 = F2 - F3;
      F1 = F2 * F1;
      R2 = DM(49, I0);
      F1 = F2 - F1;
      F0 = F1 - F0;
      R1 = 0x40000000;                  // 2.0
      F0 = MAX(F0, F1);
      R1 = 0x44ff8000;                  // 2044.0
      F0 = MIN(F0, F1);
      DM(26, I5) = R0;
      R0 = DM(-3, I0);
      I12 = 0x823dbe;                        // return address - 1: wr_uslt_ret_357. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_357.;
wr_uslt_ret_357.:
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(-26, I0);
      F1 = F1 - F2;
      R2 = 0x40000000;                  // 2.0
      F1 = F2 * F1;
      R2 = 0x3e99999a;                  // 0.30000001192092896
      F1 = F2 + F1;
      R2 = 0x3f000000;                  // 0.5
      R3 = DM(56, I5);
      F2 = F2 + F3;
      F1 = F1 * F2;
      R2 = 0x3f000000;                  // 0.5
      R3 = DM(3, I0);
      F2 = F2 * F3;
      R3 = 0x3f800000;                  // 1.0
      F2 = F3 - F2;
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      R2 = DM(-31, I0);
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 - F1;
      F0 = F0 * F1;
      DM(99, I0) = R0;
      R0 = DM(99, I0);
      R1 = DM(5, I0);
      F0 = F0 * F1;
      I12 = 0x823dfe;                        // return address - 1: wr_uslt_ret_358. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_358.;
wr_uslt_ret_358.:
      R1 = -0x3fc00000;                 // -3.0
      R2 = 0x40549a78;                  // 3.321928024291992
      F1 = F1 * F2;
      F0 = F1 * F0;
      I12 = 0x823e0d;                        // return address - 1: wr_uslt_ret_359. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_359.;
wr_uslt_ret_359.:
      DM(32, I5) = R0;
      R0 = DM(-29, I0);
      R1 = DM(-29, I0);
      F0 = F0 * F1;
      R1 = 0x41f00000;                  // 30.0
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F1 + F0;
      R1 = 0x3f333333;                  // 0.699999988079071
      R2 = DM(3, I0);
      F1 = F1 * F2;
      R2 = 0x3e99999a;                  // 0.30000001192092896
      F1 = F2 + F1;
      F0 = F0 * F1;
      R1 = 0x40000000;                  // 2.0
      R2 = DM(106, I5);
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 + F1;
      F0 = F0 * F1;
      DM(13, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-26, I0);
      F0 = F0 - F1;
      R1 = 0x3d4ccccd;                  // 0.05000000074505806
      F0 = F1 * F0;
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      F0 = F1 + F0;
      R1 = 0x3cf5c28f;                  // 0.029999999329447746
      R2 = DM(-7, I0);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      I12 = 0x823e59;                        // return address - 1: wr_uslt_ret_360. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_360.;
wr_uslt_ret_360.:
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x823e67;                        // return address - 1: wr_uslt_ret_361. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_361.;
wr_uslt_ret_361.:
      DM(96, I0) = R0;
.GLOBAL wr_uslt_else_346.;
wr_uslt_else_346.:
      R0 = DM(-25, I0);
      R1 = DM(-25, I0);
      F0 = F0 * F1;
      R1 = 0x3b83126f;                  // 0.004000000189989805
      F0 = F0 * F1;
      R1 = 0x391d4952;                  // 0.0001500000071246177
      F0 = F1 + F0;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      R0 = TRUNC F0;
      R12 = 0x4;
      R0 = MAX(R0, R12);
      DM(78, I5) = R0;
      R0 = DM(-7, I0);
      R1 = 0x3da3d70a;                  // 0.07999999821186066
      F0 = F0 * F1;
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      F0 = F1 + F0;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      I12 = 0x823e9a;                        // return address - 1: wr_uslt_ret_362. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_362.;
wr_uslt_ret_362.:
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x823ea8;                        // return address - 1: wr_uslt_ret_363. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_363.;
wr_uslt_ret_363.:
      DM(-21, I5) = R0;
      R0 = DM(64, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x823fb0;                   // -> wr_uslt_else_364.
      R0 = 0x40490fdb;                  // 3.1415927410125732
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 * F1;
      R1 = 0x3ef0a3d7;                  // 0.4699999988079071
      R2 = DM(-19, I0);
      F1 = F1 * F2;
      R2 = 0x3cf5c28f;                  // 0.029999999329447746
      F1 = F2 + F1;
      F0 = F0 * F1;
      I12 = 0x823ecc;                        // return address - 1: wr_uslt_ret_365. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_365.;
wr_uslt_ret_365.:
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x3f400000;                  // 0.75
      F0 = F1 * F0;
      R1 = 0x3e800000;                  // 0.25
      F0 = F1 + F0;
      DM(361, I5) = R0;
      R0 = 0x40490fdb;                  // 3.1415927410125732
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      R1 = 0x3ef0a3d7;                  // 0.4699999988079071
      R2 = DM(-19, I0);
      F1 = F1 * F2;
      R2 = 0x3cf5c28f;                  // 0.029999999329447746
      F1 = F2 + F1;
      F0 = F0 * F1;
      I12 = 0x823ef6;                        // return address - 1: wr_uslt_ret_366. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_366.;
wr_uslt_ret_366.:
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x3f400000;                  // 0.75
      F0 = F1 * F0;
      R1 = 0x3e800000;                  // 0.25
      F0 = F1 + F0;
      DM(362, I5) = R0;
      R0 = 0x40490fdb;                  // 3.1415927410125732
      R1 = 0x40400000;                  // 3.0
      F0 = F0 * F1;
      R1 = 0x3ef0a3d7;                  // 0.4699999988079071
      R2 = DM(-19, I0);
      F1 = F1 * F2;
      R2 = 0x3cf5c28f;                  // 0.029999999329447746
      F1 = F2 + F1;
      F0 = F0 * F1;
      I12 = 0x823f20;                        // return address - 1: wr_uslt_ret_367. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_367.;
wr_uslt_ret_367.:
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x3f400000;                  // 0.75
      F0 = F1 * F0;
      R1 = 0x3e800000;                  // 0.25
      F0 = F1 + F0;
      DM(363, I5) = R0;
      R0 = 0x40490fdb;                  // 3.1415927410125732
      R1 = 0x40800000;                  // 4.0
      F0 = F0 * F1;
      R1 = 0x3ef0a3d7;                  // 0.4699999988079071
      R2 = DM(-19, I0);
      F1 = F1 * F2;
      R2 = 0x3cf5c28f;                  // 0.029999999329447746
      F1 = F2 + F1;
      F0 = F0 * F1;
      I12 = 0x823f4a;                        // return address - 1: wr_uslt_ret_368. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_368.;
wr_uslt_ret_368.:
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x3f400000;                  // 0.75
      F0 = F1 * F0;
      R1 = 0x3e800000;                  // 0.25
      F0 = F1 + F0;
      DM(364, I5) = R0;
      R0 = 0x40490fdb;                  // 3.1415927410125732
      R1 = 0x40a00000;                  // 5.0
      F0 = F0 * F1;
      R1 = 0x3ef0a3d7;                  // 0.4699999988079071
      R2 = DM(-19, I0);
      F1 = F1 * F2;
      R2 = 0x3cf5c28f;                  // 0.029999999329447746
      F1 = F2 + F1;
      F0 = F0 * F1;
      I12 = 0x823f74;                        // return address - 1: wr_uslt_ret_369. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_369.;
wr_uslt_ret_369.:
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x3f400000;                  // 0.75
      F0 = F1 * F0;
      R1 = 0x3e800000;                  // 0.25
      F0 = F1 + F0;
      DM(365, I5) = R0;
      R0 = 0x40490fdb;                  // 3.1415927410125732
      R1 = 0x40c00000;                  // 6.0
      F0 = F0 * F1;
      R1 = 0x3ef0a3d7;                  // 0.4699999988079071
      R2 = DM(-19, I0);
      F1 = F1 * F2;
      R2 = 0x3cf5c28f;                  // 0.029999999329447746
      F1 = F2 + F1;
      F0 = F0 * F1;
      I12 = 0x823f9e;                        // return address - 1: wr_uslt_ret_370. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_370.;
wr_uslt_ret_370.:
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x3f400000;                  // 0.75
      F0 = F1 * F0;
      R1 = 0x3e800000;                  // 0.25
      F0 = F1 + F0;
      DM(366, I5) = R0;
.GLOBAL wr_uslt_else_364.;
wr_uslt_else_364.:
      R0 = R0 - R0;                     // 0
      DM(61, I5) = R0;
      R0 = DM(66, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF LT JUMP 0x82400c;                   // -> wr_uslt_else_371.
      R0 = DM(71, I2);
      R0 = PASS R0;
      IF NE JUMP 0x823fcb;                   // -> wr_uslt_else_372.
      R0 = 0x40000000;                  // 2.0
      DM(-21, I0) = R0;
      JUMP 0x823fe1;                         // -> wr_uslt_fi_373.
.GLOBAL wr_uslt_else_372.;
wr_uslt_else_372.:
      R0 = DM(71, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x823fdc;                   // -> wr_uslt_else_374.
      R0 = 0x40400000;                  // 3.0
      DM(-21, I0) = R0;
      JUMP 0x823fe1;                         // -> wr_uslt_fi_375.
.GLOBAL wr_uslt_else_374.;
wr_uslt_else_374.:
      R0 = 0x40800000;                  // 4.0
      DM(-21, I0) = R0;
.GLOBAL wr_uslt_fi_375.;
wr_uslt_fi_375.:
.GLOBAL wr_uslt_fi_373.;
wr_uslt_fi_373.:
      R0 = 0x3f400000;                  // 0.75
      R1 = DM(114, I5);
      F0 = F0 * F1;
      R1 = 0x3e800000;                  // 0.25
      F0 = F1 + F0;
      R1 = DM(-21, I0);
      F0 = F1 * F0;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      R2 = DM(62, I2);
      F1 = F1 * F2;
      R2 = 0x3ecccccd;                  // 0.4000000059604645
      F1 = F2 + F1;
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      R0 = TRUNC F0;
      R12 = 0x1;
      R0 = MAX(R0, R12);
      DM(61, I5) = R0;
      JUMP 0x824097;                         // -> wr_uslt_fi_376.
.GLOBAL wr_uslt_else_371.;
wr_uslt_else_371.:
      R0 = DM(114, I5);
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      COMP(F0, F1);
      IF LE JUMP 0x824097;                   // -> wr_uslt_else_377.
      R0 = DM(64, I2);
      R0 = PASS R0;
      IF NE JUMP 0x824057;                   // -> wr_uslt_else_378.
      R0 = DM(71, I2);
      R0 = PASS R0;
      IF NE JUMP 0x82402c;                   // -> wr_uslt_else_379.
      R0 = 0x3f800000;                  // 1.0
      DM(-21, I0) = R0;
      JUMP 0x824042;                         // -> wr_uslt_fi_380.
.GLOBAL wr_uslt_else_379.;
wr_uslt_else_379.:
      R0 = DM(71, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x82403d;                   // -> wr_uslt_else_381.
      R0 = 0x40000000;                  // 2.0
      DM(-21, I0) = R0;
      JUMP 0x824042;                         // -> wr_uslt_fi_382.
.GLOBAL wr_uslt_else_381.;
wr_uslt_else_381.:
      R0 = 0x40800000;                  // 4.0
      DM(-21, I0) = R0;
.GLOBAL wr_uslt_fi_382.;
wr_uslt_fi_382.:
.GLOBAL wr_uslt_fi_380.;
wr_uslt_fi_380.:
      R0 = DM(-21, I0);
      R1 = DM(114, I5);
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      R0 = TRUNC F0;
      R12 = 0x1;
      R0 = MAX(R0, R12);
      DM(61, I5) = R0;
      JUMP 0x824097;                         // -> wr_uslt_fi_383.
.GLOBAL wr_uslt_else_378.;
wr_uslt_else_378.:
      R0 = DM(64, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x824097;                   // -> wr_uslt_else_384.
      R0 = DM(71, I2);
      R0 = PASS R0;
      IF NE JUMP 0x82406f;                   // -> wr_uslt_else_385.
      R0 = 0x3f800000;                  // 1.0
      DM(-21, I0) = R0;
      JUMP 0x824085;                         // -> wr_uslt_fi_386.
.GLOBAL wr_uslt_else_385.;
wr_uslt_else_385.:
      R0 = DM(71, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x824080;                   // -> wr_uslt_else_387.
      R0 = 0x40000000;                  // 2.0
      DM(-21, I0) = R0;
      JUMP 0x824085;                         // -> wr_uslt_fi_388.
.GLOBAL wr_uslt_else_387.;
wr_uslt_else_387.:
      R0 = 0x40800000;                  // 4.0
      DM(-21, I0) = R0;
.GLOBAL wr_uslt_fi_388.;
wr_uslt_fi_388.:
.GLOBAL wr_uslt_fi_386.;
wr_uslt_fi_386.:
      R0 = DM(-21, I0);
      R1 = DM(114, I5);
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      R0 = TRUNC F0;
      R12 = 0x1;
      R0 = MAX(R0, R12);
      DM(61, I5) = R0;
.GLOBAL wr_uslt_else_384.;
wr_uslt_else_384.:
.GLOBAL wr_uslt_fi_383.;
wr_uslt_fi_383.:
.GLOBAL wr_uslt_else_377.;
wr_uslt_else_377.:
.GLOBAL wr_uslt_fi_376.;
wr_uslt_fi_376.:
      R0 = DM(-1, I5);
      R1 = DM(36, I0);
      F0 = F0 - F1;
      R1 = DM(50, I0);
      F0 = F0 - F1;
      DM(102, I0) = R0;
      R0 = DM(61, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      R0 = MAX(R0, R12);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(77, I0) = R0;
      R0 = DM(61, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x8243af;                   // -> wr_uslt_else_389.
      R0 = DM(61, I5);
      DM(3, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(46, I5) = R0;
      DM(47, I5) = R0;
.GLOBAL wr_uslt_vloop_390.;
wr_uslt_vloop_390.:
      R9 = DM(47, I5);
      R9 = LSHIFT R9 BY 2;
      R12 = DM(113, I5);
      R12 = R12 + R9;
      I3 = R12;
      R12 = -0x6efffb0c;
      R12 = R12 + R9;
      I4 = R12;
      R0 = 0x3f4ccccd;                  // 0.800000011920929
      R1 = DM(-0x6fffc6ec);
      F0 = F0 * F1;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F1 + F0;
      DM(116, I5) = R0;
      R12 = DM(112, I5);
      R9 = DM(47, I5);
      R9 = LSHIFT R9 BY 2;
      R12 = R12 + R9;
      R9 = 0x2b0;
      R12 = R12 + R9;
      I0 = R12;
      I12 = 0x8240f1;                        // return address - 1: wr_uslt_rret_391. - 1
      JUMP 0x825d40;                         // -> wr_uslt_rt_s_wand1_8.
.GLOBAL wr_uslt_rret_391.;
wr_uslt_rret_391.:
      R12 = -0x6fffc780;
      I0 = R12;                         // the cold words' window (area 0)
      R0 = 0x3ebd70a4;                  // 0.3700000047683716
      R1 = DM(46, I5);
      F0 = F0 * F1;
      R1 = 0x40800000;                  // 4.0
      F0 = F1 + F0;
      R1 = 0x40000000;                  // 2.0
      R2 = DM(-14, I0);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 * F1;
      R1 = DM(188, I3);
      F0 = F1 + F0;
      DM(188, I3) = R0;
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x824124;                   // -> wr_uslt_else_392.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_uslt_else_392.;
wr_uslt_else_392.:
      F0 = F0 - F14;
      DM(188, I3) = R0;
      R0 = DM(-5, I0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x82416a;                   // -> wr_uslt_else_393.
      R0 = DM(57, I2);
      R1 = DM(188, I3);
      F0 = F0 - F1;
      DM(19, I0) = R0;
      R0 = DM(19, I0);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x82414c;                   // -> wr_uslt_else_394.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_uslt_else_394.;
wr_uslt_else_394.:
      F0 = PASS F14;
      DM(89, I0) = R0;
      R0 = DM(19, I0);
      R1 = DM(89, I0);
      F0 = F0 - F1;
      DM(19, I0) = R0;
      R0 = DM(19, I0);
      R1 = DM(-5, I0);
      F0 = F0 * F1;
      R1 = 0x3e4ccccd;                  // 0.20000000298023224
      F0 = F0 * F1;
      R1 = DM(188, I3);
      F0 = F1 + F0;
      DM(188, I3) = R0;
.GLOBAL wr_uslt_else_393.;
wr_uslt_else_393.:
      R0 = DM(77, I0);
      I12 = 0x824172;                        // return address - 1: wr_uslt_ret_395. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_395.;
wr_uslt_ret_395.:
      R1 = DM(46, I5);
      F0 = F1 * F0;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 - F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(20, I0) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(25, I0) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(15, I0) = R0;
      R0 = DM(65, I2);
      R1 = 0x6;
      COMP(R0, R1);
      IF NE JUMP 0x82426a;                   // -> wr_uslt_else_396.
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-17, I0);
      F0 = F0 - F1;
      R1 = 0x40400000;                  // 3.0
      F0 = F0 * F1;
      R1 = 0x3ecccccd;                  // 0.4000000059604645
      F0 = F1 + F0;
      I12 = 0x8241a6;                        // return address - 1: wr_uslt_ret_397. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_397.;
wr_uslt_ret_397.:
      R1 = DM(-32, I0);
      F0 = F1 * F0;
      DM(57, I0) = R0;
      R0 = DM(67, I2);
      R0 = PASS R0;
      IF NE JUMP 0x8241bf;                   // -> wr_uslt_else_398.
      R0 = DM(59, I2);
      R1 = 0x42c80000;                  // 100.0
      F0 = F0 * F1;
      DM(15, I0) = R0;
      JUMP 0x82426a;                         // -> wr_uslt_fi_399.
.GLOBAL wr_uslt_else_398.;
wr_uslt_else_398.:
      R0 = DM(67, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x824203;                   // -> wr_uslt_else_400.
      R0 = 0x3eb33333;                  // 0.3499999940395355
      R1 = DM(20, I0);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      I12 = 0x8241d8;                        // return address - 1: wr_uslt_ret_401. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_401.;
wr_uslt_ret_401.:
      R1 = DM(57, I0);
      F0 = F1 * F0;
      DM(-28, I0) = R0;
      I12 = 0x8241e4;                        // return address - 1: wr_uslt_rret_402. - 1
      JUMP 0x825c82;                         // -> wr_uslt_rt_s_crv.
.GLOBAL wr_uslt_rret_402.;
wr_uslt_rret_402.:
      R0 = DM(-24, I0);
      DM(7, I0) = R0;
      R0 = DM(-13, I0);
      R1 = 0x44960000;                  // 1200.0
      F0 = F0 * F1;
      R1 = DM(7, I0);
      F0 = F0 * F1;
      R1 = 0x3e19999a;                  // 0.15000000596046448
      R2 = DM(20, I0);
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 + F1;
      F0 = F0 * F1;
      DM(15, I0) = R0;
      JUMP 0x82426a;                         // -> wr_uslt_fi_403.
.GLOBAL wr_uslt_else_400.;
wr_uslt_else_400.:
      R0 = DM(67, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x824236;                   // -> wr_uslt_else_404.
      R12 = DM(47, I5);
      R12 = LSHIFT R12 BY 2;
      R13 = -0x6dffffa0;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(43, I0) = R0;
      R0 = DM(59, I2);
      R1 = 0x42c80000;                  // 100.0
      F0 = F0 * F1;
      R1 = DM(43, I0);
      F0 = F0 * F1;
      R1 = 0x3f400000;                  // 0.75
      R2 = DM(20, I0);
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 + F1;
      F0 = F0 * F1;
      DM(15, I0) = R0;
      JUMP 0x82426a;                         // -> wr_uslt_fi_405.
.GLOBAL wr_uslt_else_404.;
wr_uslt_else_404.:
      R0 = DM(57, I0);
      DM(-28, I0) = R0;
      I12 = 0x82423f;                        // return address - 1: wr_uslt_rret_406. - 1
      JUMP 0x825c82;                         // -> wr_uslt_rt_s_crv.
.GLOBAL wr_uslt_rret_406.;
wr_uslt_rret_406.:
      R0 = DM(-24, I0);
      DM(46, I0) = R0;
      R0 = DM(-13, I0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x82425e;                   // -> wr_uslt_else_407.
      R0 = DM(-13, I0);
      R1 = DM(46, I0);
      F0 = F0 * F1;
      R1 = 0x40400000;                  // 3.0
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      DM(25, I0) = R0;
      JUMP 0x82426a;                         // -> wr_uslt_fi_408.
.GLOBAL wr_uslt_else_407.;
wr_uslt_else_407.:
      R0 = DM(-13, I0);
      R1 = DM(46, I0);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      DM(25, I0) = R0;
.GLOBAL wr_uslt_fi_408.;
wr_uslt_fi_408.:
.GLOBAL wr_uslt_fi_405.;
wr_uslt_fi_405.:
.GLOBAL wr_uslt_fi_403.;
wr_uslt_fi_403.:
.GLOBAL wr_uslt_fi_399.;
wr_uslt_fi_399.:
.GLOBAL wr_uslt_else_396.;
wr_uslt_else_396.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-5, I0);
      F0 = F0 - F1;
      R1 = DM(172, I3);
      F0 = F1 * F0;
      R1 = DM(108, I2);
      R2 = DM(-5, I0);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(97, I0) = R0;
      R12 = DM(47, I5);
      R12 = LSHIFT R12 BY 2;
      R13 = -0x6dffffc0;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(70, I0) = R0;
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      R1 = DM(188, I3);
      F0 = F0 * F1;
      I12 = 0x82429c;                        // return address - 1: wr_uslt_ret_409. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_409.;
wr_uslt_ret_409.:
      R1 = DM(44, I0);
      R2 = 0x42200000;                  // 40.0
      F1 = F1 * F2;
      R2 = DM(58, I2);
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = DM(37, I0);
      R2 = 0x42700000;                  // 60.0
      F1 = F1 * F2;
      R2 = DM(97, I0);
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      R3 = DM(4, I0);
      F2 = F2 + F3;
      F1 = F1 * F2;
      R2 = DM(148, I3);
      R3 = DM(25, I0);
      F2 = F2 * F3;
      F1 = F2 + F1;
      F0 = F1 + F0;
      R1 = DM(15, I0);
      F0 = F0 + F1;
      R1 = DM(106, I5);
      R2 = 0x41f00000;                  // 30.0
      F1 = F1 * F2;
      R2 = DM(110, I2);
      F1 = F1 * F2;
      R2 = DM(70, I0);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(-27, I0) = R0;
      R0 = DM(-27, I0);
      R1 = DM(102, I0);
      F0 = F0 + F1;
      R1 = 0x3a5a740e;                  // 0.0008333333535119891
      F0 = F0 * F1;
      I12 = 0x8242e7;                        // return address - 1: wr_uslt_ret_410. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_410.;
wr_uslt_ret_410.:
      R1 = DM(61, I2);
      F0 = F1 * F0;
      DM(25, I5) = R0;
      R1 = 0x41c80000;                  // 25.0
      F0 = MAX(F0, F1);
      I12 = 0x8242f8;                        // return address - 1: wr_uslt_ret_411. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_411.;
wr_uslt_ret_411.:
      R1 = 0x473b8000;                  // 48000.0
      F0 = F1 * F0;
      R1 = 0x447f0000;                  // 1020.0
      F0 = MIN(F0, F1);
      R1 = 0x40000000;                  // 2.0
      F0 = MAX(F0, F1);
      DM(0, I4) = R0;
      R12 = DM(47, I5);
      R12 = LSHIFT R12 BY 2;
      R13 = -0x6e000000;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(92, I0) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-5, I0);
      F0 = F0 - F1;
      R1 = DM(92, I0);
      F0 = F1 * F0;
      R1 = 0x40000000;                  // 2.0
      R2 = DM(4, I0);
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 + F1;
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      DM(93, I0) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(61, I0) = R0;
      R0 = DM(65, I2);
      R1 = 0x8;
      COMP(R0, R1);
      IF NE JUMP 0x82435e;                   // -> wr_uslt_else_412.
      R0 = DM(61, I5);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = DM(60, I0);
      F0 = F1 * F0;
      R1 = DM(46, I5);
      F0 = F0 - F1;
      R1 = R1 - R1;                     // 0.0
      F0 = MAX(F0, F1);
      R1 = 0x3f800000;                  // 1.0
      F0 = MIN(F0, F1);
      DM(61, I0) = R0;
.GLOBAL wr_uslt_else_412.;
wr_uslt_else_412.:
      R0 = DM(108, I5);
      R1 = DM(93, I0);
      F0 = F0 * F1;
      R1 = DM(61, I0);
      F0 = F0 * F1;
      DM(8, I4) = R0;
      R12 = DM(47, I5);
      R12 = LSHIFT R12 BY 2;
      R13 = -0x6dffffe0;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(85, I0) = R0;
      R0 = DM(40, I5);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 * F1;
      R1 = DM(85, I0);
      F0 = F0 * F1;
      DM(24, I4) = R0;
      R9 = DM(47, I5);
      R12 = 0x1000;
      R9 = R9 * R12 (SSI);
      R12 = 0x4000;
      R9 = R12 + R9;
      R12 = DM(50, I5);
      R9 = R12 + R9;
      DM(16, I4) = R9;
      R0 = DM(46, I5);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(46, I5) = R0;
      R9 = DM(47, I5);
      R12 = 0x1;
      R9 = R12 + R9;
      DM(47, I5) = R9;
      R0 = DM(3, I5);
      R0 = R0 - R12;
      DM(3, I5) = R0;
      IF NE JUMP 0x8240be;                   // -> wr_uslt_vloop_390.
.GLOBAL wr_uslt_else_389.;
wr_uslt_else_389.:
      R0 = R0 - R0;                     // 0
      DM(76, I5) = R0;
      R0 = DM(66, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF LT JUMP 0x8243e1;                   // -> wr_uslt_else_413.
      R0 = DM(64, I2);
      R0 = PASS R0;
      IF NE JUMP 0x8243cb;                   // -> wr_uslt_else_414.
      R0 = 0x1;
      DM(76, I5) = R0;
      JUMP 0x8243e1;                         // -> wr_uslt_fi_415.
.GLOBAL wr_uslt_else_414.;
wr_uslt_else_414.:
      R0 = DM(64, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x8243dc;                   // -> wr_uslt_else_416.
      R0 = 0x1;
      DM(76, I5) = R0;
      JUMP 0x8243e1;                         // -> wr_uslt_fi_417.
.GLOBAL wr_uslt_else_416.;
wr_uslt_else_416.:
      R0 = 0x2;
      DM(76, I5) = R0;
.GLOBAL wr_uslt_fi_417.;
wr_uslt_fi_417.:
.GLOBAL wr_uslt_fi_415.;
wr_uslt_fi_415.:
.GLOBAL wr_uslt_else_413.;
wr_uslt_else_413.:
      R0 = R0 - R0;                     // 0
      DM(55, I5) = R0;
      R0 = DM(66, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x8243f1;                   // -> wr_uslt_else_418.
      R0 = 0x1;
      DM(55, I5) = R0;
.GLOBAL wr_uslt_else_418.;
wr_uslt_else_418.:
      R0 = R0 - R0;                     // 0
      DM(18, I5) = R0;
      R0 = DM(66, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x824401;                   // -> wr_uslt_else_419.
      R0 = 0x1;
      DM(18, I5) = R0;
.GLOBAL wr_uslt_else_419.;
wr_uslt_else_419.:
      R0 = DM(66, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x82440e;                   // -> wr_uslt_else_420.
      R0 = 0x1;
      DM(18, I5) = R0;
.GLOBAL wr_uslt_else_420.;
wr_uslt_else_420.:
      R0 = R0 - R0;                     // 0
      DM(0, I5) = R0;
      R0 = DM(108, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x82441d;                   // -> wr_uslt_else_421.
      R0 = 0x1;
      DM(0, I5) = R0;
.GLOBAL wr_uslt_else_421.;
wr_uslt_else_421.:
      R0 = DM(65, I2);
      R0 = PASS R0;
      IF NE JUMP 0x824428;                   // -> wr_uslt_else_422.
      R0 = 0x1;
      DM(0, I5) = R0;
.GLOBAL wr_uslt_else_422.;
wr_uslt_else_422.:
      R0 = DM(65, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x824435;                   // -> wr_uslt_else_423.
      R0 = 0x1;
      DM(0, I5) = R0;
.GLOBAL wr_uslt_else_423.;
wr_uslt_else_423.:
      R0 = DM(65, I2);
      R1 = 0x6;
      COMP(R0, R1);
      IF NE JUMP 0x824442;                   // -> wr_uslt_else_424.
      R0 = 0x1;
      DM(0, I5) = R0;
.GLOBAL wr_uslt_else_424.;
wr_uslt_else_424.:
      R0 = DM(65, I2);
      R1 = 0x8;
      COMP(R0, R1);
      IF NE JUMP 0x82444f;                   // -> wr_uslt_else_425.
      R0 = 0x1;
      DM(0, I5) = R0;
.GLOBAL wr_uslt_else_425.;
wr_uslt_else_425.:
      R0 = DM(65, I2);
      R1 = 0x9;
      COMP(R0, R1);
      IF NE JUMP 0x82445c;                   // -> wr_uslt_else_426.
      R0 = 0x1;
      DM(0, I5) = R0;
.GLOBAL wr_uslt_else_426.;
wr_uslt_else_426.:
      R0 = R0 - R0;                     // 0
      DM(105, I5) = R0;
      R0 = DM(63, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x824475;                   // -> wr_uslt_else_427.
      R0 = DM(66, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF LT JUMP 0x824475;                   // -> wr_uslt_else_428.
      R0 = 0x1;
      DM(105, I5) = R0;
.GLOBAL wr_uslt_else_428.;
wr_uslt_else_428.:
.GLOBAL wr_uslt_else_427.;
wr_uslt_else_427.:
      R0 = 0x3f99999a;                  // 1.2000000476837158
      R1 = DM(-23, I0);
      F0 = F0 * F1;
      R1 = 0x3ecccccd;                  // 0.4000000059604645
      F0 = F1 + F0;
      DM(-3, I5) = R0;
      R0 = DM(100, I5);
      R1 = 0x3f8ccccd;                  // 1.100000023841858
      F0 = F0 * F1;
      DM(99, I5) = R0;
      R0 = DM(108, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x82449b;                   // -> wr_uslt_else_429.
      R0 = DM(-22, I5);
      DM(-23, I5) = R0;
      JUMP 0x8244a0;                         // -> wr_uslt_fi_430.
.GLOBAL wr_uslt_else_429.;
wr_uslt_else_429.:
      R0 = DM(88, I5);
      DM(-23, I5) = R0;
.GLOBAL wr_uslt_fi_430.;
wr_uslt_fi_430.:
      R0 = DM(78, I5);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(73, I0) = R0;
      R0 = DM(73, I0);
      I12 = 0x8244b1;                        // return address - 1: wr_uslt_ret_431. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_431.;
wr_uslt_ret_431.:
      DM(90, I5) = R0;
      R0 = 0x41000000;                  // 8.0
      R1 = DM(90, I5);
      F0 = F0 * F1;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x8244d8;                   // -> wr_uslt_else_432.
      R1 = 0xda24260;                   // 1.0000000031710769e-30
      F1 = MAX(F0, F1);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x8244cf;                        // return address - 1: wr_uslt_ret_433. - 1
      JUMP 0x825ffc;                         // -> wr_uslt_sub_rsqrt.
.GLOBAL wr_uslt_ret_433.;
wr_uslt_ret_433.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      JUMP 0x8244d9;                         // -> wr_uslt_fi_434.
.GLOBAL wr_uslt_else_432.;
wr_uslt_else_432.:
      R0 = R0 - R0;                     // 0.0
.GLOBAL wr_uslt_fi_434.;
wr_uslt_fi_434.:
      R1 = DM(63, I2);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(92, I5) = R0;
      R0 = DM(18, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x8244f3;                   // -> wr_uslt_else_435.
      R0 = 0x3f0ccccd;                  // 0.550000011920929
      DM(119, I5) = R0;
      JUMP 0x8244f9;                         // -> wr_uslt_fi_436.
.GLOBAL wr_uslt_else_435.;
wr_uslt_else_435.:
      R0 = 0x3f4ccccd;                  // 0.800000011920929
      DM(119, I5) = R0;
.GLOBAL wr_uslt_fi_436.;
wr_uslt_fi_436.:
      R0 = DM(61, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82452d;                   // -> wr_uslt_else_437.
      R0 = DM(61, I5);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x824520;                   // -> wr_uslt_else_438.
      R1 = 0xda24260;                   // 1.0000000031710769e-30
      F1 = MAX(F0, F1);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x824517;                        // return address - 1: wr_uslt_ret_439. - 1
      JUMP 0x825ffc;                         // -> wr_uslt_sub_rsqrt.
.GLOBAL wr_uslt_ret_439.;
wr_uslt_ret_439.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      JUMP 0x824521;                         // -> wr_uslt_fi_440.
.GLOBAL wr_uslt_else_438.;
wr_uslt_else_438.:
      R0 = R0 - R0;                     // 0.0
.GLOBAL wr_uslt_fi_440.;
wr_uslt_fi_440.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      I12 = 0x82452a;                        // return address - 1: wr_uslt_ret_441. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_441.;
wr_uslt_ret_441.:
      DM(57, I5) = R0;
.GLOBAL wr_uslt_else_437.;
wr_uslt_else_437.:
      R12 = DM(112, I5);
      R0 = 0x210;
      R12 = R12 + R0;
      I1 = R12;
      R12 = -0x6efffa8c;
      I4 = R12;
      R0 = 0x10;
      DM(2, I5) = R0;
.GLOBAL wr_uslt_loop_442.;
wr_uslt_loop_442.:
      R0 = DM(I1, M6);
      DM(I4, M6) = F0;
      R0 = DM(2, I5);
      R0 = R0 - 1;
      DM(2, I5) = R0;
      IF NE JUMP 0x82453e;                   // -> wr_uslt_loop_442.
      R12 = DM(112, I5);
      R0 = 0x270;
      R12 = R12 + R0;
      I1 = R12;
      R12 = -0x6efffa4c;
      I4 = R12;
      R0 = 0x10;
      DM(2, I5) = R0;
.GLOBAL wr_uslt_loop_443.;
wr_uslt_loop_443.:
      R0 = DM(I1, M6);
      DM(I4, M6) = F0;
      R0 = DM(2, I5);
      R0 = R0 - 1;
      DM(2, I5) = R0;
      IF NE JUMP 0x824559;                   // -> wr_uslt_loop_443.
      R12 = DM(112, I5);
      R0 = 0x350;
      R12 = R12 + R0;
      I1 = R12;
      R12 = -0x6efffa0c;
      I4 = R12;
      R0 = 0x8;
      DM(2, I5) = R0;
.GLOBAL wr_uslt_loop_444.;
wr_uslt_loop_444.:
      R0 = DM(I1, M6);
      DM(I4, M6) = F0;
      R0 = DM(2, I5);
      R0 = R0 - 1;
      DM(2, I5) = R0;
      IF NE JUMP 0x824574;                   // -> wr_uslt_loop_444.
      R12 = DM(112, I5);
      R0 = 0x330;
      R12 = R12 + R0;
      I1 = R12;
      R12 = -0x6efff9ec;
      I4 = R12;
      R0 = 0x8;
      DM(2, I5) = R0;
.GLOBAL wr_uslt_loop_445.;
wr_uslt_loop_445.:
      R0 = DM(I1, M6);
      DM(I4, M6) = F0;
      R0 = DM(2, I5);
      R0 = R0 - 1;
      DM(2, I5) = R0;
      IF NE JUMP 0x82458f;                   // -> wr_uslt_loop_445.
      R12 = DM(112, I5);
      I3 = R12;
      R12 = -0x6efffb0c;
      I4 = R12;
      R0 = DM(-29, I0);
      R1 = DM(-29, I0);
      F0 = F0 * F1;
      R1 = 0x451c4000;                  // 2500.0
      F0 = F0 * F1;
      R1 = 0x40a00000;                  // 5.0
      F0 = F1 + F0;
      DM(30, I0) = R0;
      R0 = DM(20, I2);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x40c00000;                  // 6.0
      F0 = F0 * F1;
      R1 = DM(39, I5);
      R2 = 0x42200000;                  // 40.0
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(30, I0);
      F0 = F1 * F0;
      R1 = DM(34, I2);
      R2 = 0x41f00000;                  // 30.0
      F1 = F1 * F2;
      R2 = DM(-29, I0);
      R3 = 0x3e4ccccd;                  // 0.20000000298023224
      F2 = F2 + F3;
      F1 = F1 * F2;
      R2 = DM(30, I0);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = 0x3b23d70a;                  // 0.0024999999441206455
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x8245fe;                   // -> wr_uslt_else_446.
      R1 = 0xda24260;                   // 1.0000000031710769e-30
      F1 = MAX(F0, F1);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x8245f5;                        // return address - 1: wr_uslt_ret_447. - 1
      JUMP 0x825ffc;                         // -> wr_uslt_sub_rsqrt.
.GLOBAL wr_uslt_ret_447.;
wr_uslt_ret_447.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      JUMP 0x8245ff;                         // -> wr_uslt_fi_448.
.GLOBAL wr_uslt_else_446.;
wr_uslt_else_446.:
      R0 = R0 - R0;                     // 0.0
.GLOBAL wr_uslt_fi_448.;
wr_uslt_fi_448.:
      I12 = 0x824604;                        // return address - 1: wr_uslt_ret_449. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_449.;
wr_uslt_ret_449.:
      DM(96, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(9, I0) = R0;
      R0 = DM(65, I2);
      R0 = PASS R0;
      IF NE JUMP 0x824616;                   // -> wr_uslt_else_450.
      R0 = 0x1;
      DM(9, I0) = R0;
.GLOBAL wr_uslt_else_450.;
wr_uslt_else_450.:
      R0 = DM(65, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x824623;                   // -> wr_uslt_else_451.
      R0 = 0x1;
      DM(9, I0) = R0;
.GLOBAL wr_uslt_else_451.;
wr_uslt_else_451.:
      R0 = DM(65, I2);
      R1 = 0x6;
      COMP(R0, R1);
      IF NE JUMP 0x824630;                   // -> wr_uslt_else_452.
      R0 = 0x1;
      DM(9, I0) = R0;
.GLOBAL wr_uslt_else_452.;
wr_uslt_else_452.:
      R0 = DM(65, I2);
      R1 = 0x8;
      COMP(R0, R1);
      IF NE JUMP 0x82463d;                   // -> wr_uslt_else_453.
      R0 = 0x1;
      DM(9, I0) = R0;
.GLOBAL wr_uslt_else_453.;
wr_uslt_else_453.:
      R0 = DM(65, I2);
      R1 = 0x9;
      COMP(R0, R1);
      IF NE JUMP 0x82464a;                   // -> wr_uslt_else_454.
      R0 = 0x1;
      DM(9, I0) = R0;
.GLOBAL wr_uslt_else_454.;
wr_uslt_else_454.:
      R0 = 0x1;
      DM(38, I5) = R0;
      R0 = DM(65, I2);
      R0 = PASS R0;
      IF NE JUMP 0x824658;                   // -> wr_uslt_else_455.
      R0 = R0 - R0;                     // 0
      DM(38, I5) = R0;
.GLOBAL wr_uslt_else_455.;
wr_uslt_else_455.:
      R0 = DM(65, I2);
      R1 = 0x6;
      COMP(R0, R1);
      IF NE JUMP 0x824664;                   // -> wr_uslt_else_456.
      R0 = R0 - R0;                     // 0
      DM(38, I5) = R0;
.GLOBAL wr_uslt_else_456.;
wr_uslt_else_456.:
      R0 = DM(65, I2);
      R1 = 0x8;
      COMP(R0, R1);
      IF NE JUMP 0x824670;                   // -> wr_uslt_else_457.
      R0 = R0 - R0;                     // 0
      DM(38, I5) = R0;
.GLOBAL wr_uslt_else_457.;
wr_uslt_else_457.:
      R0 = DM(30, I0);
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(73, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(18, I5) = R0;
      R0 = DM(66, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x824689;                   // -> wr_uslt_else_458.
      R0 = 0x1;
      DM(18, I5) = R0;
.GLOBAL wr_uslt_else_458.;
wr_uslt_else_458.:
      R0 = DM(66, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x824696;                   // -> wr_uslt_else_459.
      R0 = 0x1;
      DM(18, I5) = R0;
.GLOBAL wr_uslt_else_459.;
wr_uslt_else_459.:
      R0 = R0 - R0;                     // 0
      DM(64, I0) = R0;
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(66, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(97, I5) = R0;
      R0 = DM(17, I2);
      R1 = DM(16, I2);
      COMP(R0, R1);
      IF GE JUMP 0x8246f7;                   // -> wr_uslt_else_460.
      R0 = DM(16, I2);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(75, I0) = R0;
      R0 = DM(75, I0);
      I12 = 0x8246c8;                        // return address - 1: wr_uslt_ret_461. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_461.;
wr_uslt_ret_461.:
      DM(91, I5) = R0;
      R0 = 0x41000000;                  // 8.0
      R1 = DM(91, I5);
      F0 = F0 * F1;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x8246ef;                   // -> wr_uslt_else_462.
      R1 = 0xda24260;                   // 1.0000000031710769e-30
      F1 = MAX(F0, F1);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x8246e6;                        // return address - 1: wr_uslt_ret_463. - 1
      JUMP 0x825ffc;                         // -> wr_uslt_sub_rsqrt.
.GLOBAL wr_uslt_ret_463.;
wr_uslt_ret_463.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      JUMP 0x8246f0;                         // -> wr_uslt_fi_464.
.GLOBAL wr_uslt_else_462.;
wr_uslt_else_462.:
      R0 = R0 - R0;                     // 0.0
.GLOBAL wr_uslt_fi_464.;
wr_uslt_fi_464.:
      R1 = DM(33, I2);
      F0 = F1 * F0;
      DM(75, I5) = R0;
.GLOBAL wr_uslt_else_460.;
wr_uslt_else_460.:
      R0 = DM(30, I5);
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(29, I5) = R0;
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(14, I0);
      F0 = F0 + F1;
      DM(67, I5) = R0;
      R0 = DM(-29, I0);
      R1 = 0x3e4ccccd;                  // 0.20000000298023224
      F0 = F0 + F1;
      DM(11, I5) = R0;
      R0 = DM(-23, I0);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(-4, I5) = R0;
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(74, I5);
      F0 = F0 + F1;
      DM(72, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      R1 = DM(106, I5);
      F0 = F0 * F1;
      R1 = 0x3e800000;                  // 0.25
      F0 = F1 + F0;
      R1 = DM(-23, I0);
      F0 = F1 * F0;
      R1 = 0x3f000000;                  // 0.5
      R2 = DM(29, I0);
      F1 = F1 * F2;
      R2 = 0x3f000000;                  // 0.5
      F1 = F2 + F1;
      F0 = F0 * F1;
      DM(-20, I5) = R0;
      R0 = DM(-8, I0);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(37, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      R1 = DM(-31, I0);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(54, I5) = R0;
      R0 = DM(-7, I0);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      R1 = DM(-31, I0);
      R2 = 0x40400000;                  // 3.0
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(34, I5) = R0;
      R0 = DM(24, I0);
      R1 = 0x3df5c28f;                  // 0.11999999731779099
      F0 = F0 * F1;
      R1 = DM(-27, I5);
      R2 = 0x3d75c28f;                  // 0.05999999865889549
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(93, I5) = R0;
      R0 = 0x3e99999a;                  // 0.30000001192092896
      R1 = DM(-23, I0);
      F0 = F0 + F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F1 * F0;
      DM(63, I0) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-23, I0);
      F0 = F0 - F1;
      R1 = 0x3b03126f;                  // 0.0020000000949949026
      F0 = F0 * F1;
      R1 = 0x3f7fdf3b;                  // 0.9994999766349792
      F0 = F1 - F0;
      DM(-14, I5) = R0;
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(-8, I0);
      F0 = F0 * F1;
      R1 = 0x3d4ccccd;                  // 0.05000000074505806
      F0 = F1 + F0;
      DM(36, I5) = R0;
      R0 = 0x3e99999a;                  // 0.30000001192092896
      R1 = DM(-7, I0);
      F0 = F0 + F1;
      DM(31, I5) = R0;
      R0 = DM(-29, I0);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 - F1;
      DM(98, I0) = R0;
      R0 = DM(-8, I5);
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F0 * F1;
      DM(103, I0) = R0;
      R0 = DM(13, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x8247d8;                   // -> wr_uslt_else_465.
      R0 = 0x3f800000;                  // 1.0
      DM(107, I5) = R0;
      R0 = 0x3c23d70a;                  // 0.009999999776482582
      DM(81, I5) = R0;
      JUMP 0x8247e2;                         // -> wr_uslt_fi_466.
.GLOBAL wr_uslt_else_465.;
wr_uslt_else_465.:
      R0 = R0 - R0;                     // 0.0
      DM(107, I5) = R0;
      R0 = 0x39d1b717;                  // 0.00039999998989515007
      DM(81, I5) = R0;
.GLOBAL wr_uslt_fi_466.;
wr_uslt_fi_466.:
      R0 = R0 - R0;                     // 0
      DM(9, I5) = R0;
      R12 = DM(112, I5);
      I4 = R12;
      R12 = -0x6efffd1c;
      I1 = R12;
      R10 = 0x42;
      R11 = 0x1;
.GLOBAL wr_uslt_loop_467.;
wr_uslt_loop_467.:
      R0 = DM(I4, M6);
      R13 = DM(I4, M6);
      DM(I1, M6) = F0;
      R10 = R10 - R11, DM(I1, M6) = R13;
      IF NE JUMP 0x8247f3;                   // -> wr_uslt_loop_467.
      R12 = -0x6efffd1c;
      I2 = R12;
      DM(113, I5) = R12;
      R0 = 0x20;
      DM(2, I5) = R0;
.GLOBAL wr_uslt_loop_468.;
wr_uslt_loop_468.:
      R0 = DM(2, I5);
      R1 = 0x7;
      R1 = R0 AND R1;
      IF NE JUMP 0x82483f;                   // -> wr_uslt_else_469.
      R1 = 0x20;
      COMP(R0, R1);
      IF EQ JUMP 0x82483f;                   // -> wr_uslt_else_470.
      R8 = EMUCLK;                      // the deadline
      R9 = DM(0x2de13c);
      R8 = R8 - R9;
      R10 = DM(0x2de000);
      R11 = DM(0x2de000);
      R10 = MAX(R10, R11);
      COMP(R8, R10);
      IF LE JUMP 0x82483f;                   // -> wr_uslt_else_471.
      R13 = DM(0x26fe90);
      R12 = 0x1;
      R13 = R13 + R12;
      DM(0x26fe90) = R13;
      R0 = 0x1;
      DM(9, I5) = R0;
      R12 = DM(66, I5);
      I3 = R12;
      R1 = DM(-1, I3);
      DM(40, I0) = R1;
.GLOBAL wr_uslt_else_471.;
wr_uslt_else_471.:
.GLOBAL wr_uslt_else_470.;
wr_uslt_else_470.:
.GLOBAL wr_uslt_else_469.;
wr_uslt_else_469.:
      R0 = DM(9, I5);
      R0 = PASS R0;
      IF NE JUMP 0x825ac4;                   // -> wr_uslt_else_472.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x82484b;                        // return address - 1: wr_uslt_ret_473. - 1
      JUMP 0x825e67;                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_473.;
wr_uslt_ret_473.:
      DM(63, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(118, I5) = R0;
      DM(77, I5) = R0;
      R0 = DM(17, I2);
      R1 = DM(16, I2);
      COMP(R0, R1);
      IF GE JUMP 0x8248a5;                   // -> wr_uslt_else_474.
      R0 = DM(17, I2);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(69, I5) = R0;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      R1 = 0x40490fdb;                  // 3.1415927410125732
      F0 = F1 * F0;
      R1 = DM(91, I5);
      F0 = F0 * F1;
      I12 = 0x824877;                        // return address - 1: wr_uslt_ret_475. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_475.;
wr_uslt_ret_475.:
      R1 = DM(75, I5);
      F0 = F1 * F0;
      DM(77, I5) = R0;
      R0 = DM(17, I2);
      R1 = 0x18;
      COMP(R0, R1);
      IF GE JUMP 0x82489d;                   // -> wr_uslt_else_476.
      R0 = DM(63, I5);
      R1 = DM(101, I5);
      F0 = F0 * F1;
      R1 = 0x3ecccccd;                  // 0.4000000059604645
      F0 = F0 * F1;
      R1 = DM(33, I2);
      F0 = F0 * F1;
      R1 = DM(77, I5);
      F0 = F1 + F0;
      DM(77, I5) = R0;
.GLOBAL wr_uslt_else_476.;
wr_uslt_else_476.:
      R9 = DM(17, I2);
      R12 = 0x1;
      R9 = R12 + R9;
      DM(17, I2) = R9;
.GLOBAL wr_uslt_else_474.;
wr_uslt_else_474.:
      R0 = R0 - R0;                     // 0.0
      DM(19, I5) = R0;
      R0 = DM(64, I2);
      R0 = PASS R0;
      IF NE JUMP 0x824b79;                   // -> wr_uslt_else_477.
      R1 = DM(7, I5);
      R2 = TRUNC F1;
      R12 = R12 - R12;                  // 0
      F3 = FLOAT R2 BY R12;
      F4 = F1 - F3;
      R5 = DM(14, I2);
      R5 = R5 - R2;
      R12 = 0x800;
      R5 = PASS R5;
      IF GE JUMP 0x8248c3;                   // -> wr_uslt_else_478.
      R5 = R12 + R5;
.GLOBAL wr_uslt_else_478.;
wr_uslt_else_478.:
      R7 = DM(50, I5);
      R12 = R12 - R12;                  // 0
      R7 = R12 + R7;
      R8 = LSHIFT R5 BY 2;
      R8 = R8 + R7;
      I1 = R8;
      R9 = DM(0, I1);
      R0 = DM(97, I5);
      R0 = PASS R0;
      IF NE JUMP 0x8248ee;                   // -> wr_uslt_else_479.
      R13 = 0x1;
      R6 = R5 - R13;
      R6 = PASS R6;
      IF GE JUMP 0x8248e3;                   // -> wr_uslt_else_480.
      R12 = 0x800;
      R6 = R12 + R6;
.GLOBAL wr_uslt_else_480.;
wr_uslt_else_480.:
      R8 = LSHIFT R6 BY 2;
      R8 = R8 + R7;
      I1 = R8;
      R10 = DM(0, I1);
      JUMP 0x8248f0;                         // -> wr_uslt_fi_481.
.GLOBAL wr_uslt_else_479.;
wr_uslt_else_479.:
      R10 = DM(-2, I5);
.GLOBAL wr_uslt_fi_481.;
wr_uslt_fi_481.:
      DM(-2, I5) = R9;
      F10 = F10 - F9;
      F10 = F10 * F4;
      F9 = F9 + F10;
      DM(-32, I5) = R9;
      R1 = DM(12, I5);
      R2 = TRUNC F1;
      R12 = R12 - R12;                  // 0
      F3 = FLOAT R2 BY R12;
      F4 = F1 - F3;
      R5 = DM(15, I2);
      R5 = R5 - R2;
      R12 = 0x800;
      R5 = PASS R5;
      IF GE JUMP 0x82490b;                   // -> wr_uslt_else_482.
      R5 = R12 + R5;
.GLOBAL wr_uslt_else_482.;
wr_uslt_else_482.:
      R7 = DM(50, I5);
      R12 = 0x9000;
      R7 = R12 + R7;
      R8 = LSHIFT R5 BY 2;
      R8 = R8 + R7;
      I1 = R8;
      R9 = DM(0, I1);
      R0 = DM(97, I5);
      R0 = PASS R0;
      IF NE JUMP 0x824938;                   // -> wr_uslt_else_483.
      R13 = 0x1;
      R6 = R5 - R13;
      R6 = PASS R6;
      IF GE JUMP 0x82492d;                   // -> wr_uslt_else_484.
      R12 = 0x800;
      R6 = R12 + R6;
.GLOBAL wr_uslt_else_484.;
wr_uslt_else_484.:
      R8 = LSHIFT R6 BY 2;
      R8 = R8 + R7;
      I1 = R8;
      R10 = DM(0, I1);
      JUMP 0x82493a;                         // -> wr_uslt_fi_485.
.GLOBAL wr_uslt_else_483.;
wr_uslt_else_483.:
      R10 = DM(1, I5);
.GLOBAL wr_uslt_fi_485.;
wr_uslt_fi_485.:
      DM(1, I5) = R9;
      F10 = F10 - F9;
      F10 = F10 * F4;
      F9 = F9 + F10;
      DM(-31, I5) = R9;
      R0 = DM(-32, I5);
      R1 = DM(19, I2);
      F2 = F0 - F1;
      R3 = DM(53, I5);
      F2 = F2 * F3;
      F1 = F1 + F2;
      DM(19, I2) = R1;
      R2 = DM(104, I5);
      R3 = R3 - R3;                     // 0.0
      COMP(F2, F3);
      IF LE JUMP 0x824970;                   // -> wr_uslt_else_486.
      R2 = DM(24, I5);
      F3 = F2 * F1;
      R4 = DM(49, I2);
      F3 = F3 + F4;
      R4 = DM(50, I2);
      F4 = F2 * F4;
      F3 = F3 - F4;
      DM(49, I2) = R1;
      DM(50, I2) = R3;
      R4 = -0x40800000;                 // -1.0
      F3 = F3 * F4;
      R4 = DM(52, I5);
      F5 = F3 * F4;
      JUMP 0x824979;                         // -> wr_uslt_fi_487.
.GLOBAL wr_uslt_else_486.;
wr_uslt_else_486.:
      R4 = -0x40800000;                 // -1.0
      F3 = F1 * F4;
      R4 = DM(52, I5);
      F5 = F3 * F4;
.GLOBAL wr_uslt_fi_487.;
wr_uslt_fi_487.:
      DM(-7, I5) = R5;
      R6 = DM(-31, I5);
      R4 = -0x40800000;                 // -1.0
      F6 = F6 * F4;
      DM(60, I5) = R6;
      F7 = F5 + F6;
      R8 = DM(20, I2);
      R9 = DM(108, I5);
      F9 = F9 - F8;
      R10 = DM(-23, I5);
      F9 = F9 * F10;
      F8 = F8 + F9;
      DM(20, I2) = R8;
      F9 = F8 - F7;
      DM(16, I5) = R9;
      R10 = DM(100, I5);
      F10 = F9 * F10;
      R11 = 0x7fffffff;
      R10 = R10 AND R11;
      R11 = DM(65, I5);
      F10 = F10 + F11;
      F11 = F10 * F10;
      F11 = F11 * F11;
      R0 = 0x3f800000;                  // 1.0
      COMP(F11, F0);
      IF LE JUMP 0x8249c3;                   // -> wr_uslt_else_488.
      R12 = 0x7ef311c7;
      R0 = R12 - R11;
      F10 = F11 * F0;
      R12 = 0x40000000;                 // 2.0
      F10 = F12 - F10;
      F0 = F0 * F10;
      F10 = F11 * F0;
      F10 = F12 - F10;
      F0 = F0 * F10;
      F10 = F11 * F0;
      F10 = F12 - F10;
      F0 = F0 * F10;
.GLOBAL wr_uslt_else_488.;
wr_uslt_else_488.:
      R1 = DM(-8, I5);
      R2 = R2 - R2;                     // 0.0
      COMP(F1, F2);
      IF LE JUMP 0x8249d6;                   // -> wr_uslt_else_489.
      R1 = DM(103, I0);
      R2 = DM(63, I5);
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 + F1;
      F0 = F0 * F1;
.GLOBAL wr_uslt_else_489.;
wr_uslt_else_489.:
      R1 = 0x3f800000;                  // 1.0
      F1 = F1 - F0;
      R2 = DM(63, I5);
      R3 = DM(33, I5);
      R4 = 0x1;
      COMP(R3, R4);
      IF LE JUMP 0x8249fb;                   // -> wr_uslt_else_490.
      R3 = DM(18, I2);
      R12 = 0x1;
      R3 = R3 - R12;
      R3 = PASS R3;
      IF GT JUMP 0x8249f3;                   // -> wr_uslt_else_491.
      R4 = DM(63, I5);
      DM(51, I2) = R4;
      R3 = DM(33, I5);
.GLOBAL wr_uslt_else_491.;
wr_uslt_else_491.:
      DM(18, I2) = R3;
      R2 = DM(51, I2);
      R3 = 0x3fb33333;                  // 1.399999976158142
      F2 = F2 * F3;
.GLOBAL wr_uslt_else_490.;
wr_uslt_else_490.:
      R3 = DM(95, I5);
      F2 = F2 * F3;
      F2 = F2 * F1;
      R3 = 0x3d75c28f;                  // 0.05999999865889549
      F2 = F2 * F3;
      R3 = DM(67, I5);
      F2 = F2 * F3;
      R9 = DM(16, I5);
      F3 = F9 * F0;
      F3 = F3 + F2;
      R4 = DM(0, I5);
      R4 = PASS R4;
      IF NE JUMP 0x824a23;                   // -> wr_uslt_else_492.
      R4 = DM(20, I2);
      R5 = 0x7fffffff;
      R4 = R4 AND R5;
      R5 = 0x42700000;                  // 60.0
      F4 = F4 * F5;
      R5 = 0x3f800000;                  // 1.0
      F4 = MIN(F4, F5);
      F3 = F3 * F4;
.GLOBAL wr_uslt_else_492.;
wr_uslt_else_492.:
      DM(62, I5) = R3;
      R0 = DM(5, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x824a60;                   // -> wr_uslt_else_493.
      R0 = DM(20, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x824a60;                   // -> wr_uslt_else_494.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x824a39;                        // return address - 1: wr_uslt_ret_495. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_495.;
wr_uslt_ret_495.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(5, I5);
      R2 = DM(5, I5);
      F1 = F1 * F2;
      R2 = 0x3b83126f;                  // 0.004000000189989805
      F1 = F1 * F2;
      COMP(F0, F1);
      IF GE JUMP 0x824a60;                   // -> wr_uslt_else_496.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x824a52;                        // return address - 1: wr_uslt_ret_497. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_497.;
wr_uslt_ret_497.:
      R1 = 0x3eb33333;                  // 0.3499999940395355
      F0 = F0 * F1;
      R1 = DM(5, I5);
      F0 = F0 * F1;
      R1 = DM(62, I5);
      F0 = F1 + F0;
      DM(62, I5) = R0;
.GLOBAL wr_uslt_else_496.;
wr_uslt_else_496.:
.GLOBAL wr_uslt_else_494.;
wr_uslt_else_494.:
.GLOBAL wr_uslt_else_493.;
wr_uslt_else_493.:
      R3 = DM(62, I5);
      R4 = DM(77, I5);
      R5 = 0x3f666666;                  // 0.8999999761581421
      F4 = F4 * F5;
      F3 = F3 + F4;
      DM(62, I5) = R3;
      DM(19, I5) = R3;
      R0 = DM(-7, I5);
      R1 = DM(62, I5);
      F0 = F0 + F1;
      R1 = -0x40000000;                 // -2.0
      F0 = MAX(F0, F1);
      R1 = 0x40000000;                  // 2.0
      F0 = MIN(F0, F1);
      R9 = DM(15, I2);
      R11 = DM(50, I5);
      R12 = 0x9000;
      R11 = R12 + R11;
      R12 = LSHIFT R9 BY 2;
      R12 = R12 + R11;
      I1 = R12;
      DM(0, I1) = R0;
      R0 = DM(60, I5);
      R1 = DM(62, I5);
      F0 = F0 + F1;
      R1 = -0x40000000;                 // -2.0
      F0 = MAX(F0, F1);
      R1 = 0x40000000;                  // 2.0
      F0 = MIN(F0, F1);
      R9 = DM(14, I2);
      R11 = DM(50, I5);
      R12 = R12 - R12;                  // 0
      R11 = R12 + R11;
      R12 = LSHIFT R9 BY 2;
      R12 = R12 + R11;
      I1 = R12;
      DM(0, I1) = R0;
      R9 = DM(14, I2);
      R9 = R9 + 1;
      R12 = 0x800;
      COMP(R9, R12);
      IF LT JUMP 0x824ab6;                   // -> wr_uslt_else_498.
      R9 = R9 - R9;                     // 0
.GLOBAL wr_uslt_else_498.;
wr_uslt_else_498.:
      DM(14, I2) = R9;
      R9 = DM(15, I2);
      R9 = R9 + 1;
      R12 = 0x800;
      COMP(R9, R12);
      IF LT JUMP 0x824ac2;                   // -> wr_uslt_else_499.
      R9 = R9 - R9;                     // 0
.GLOBAL wr_uslt_else_499.;
wr_uslt_else_499.:
      DM(15, I2) = R9;
      R0 = DM(-32, I5);
      DM(118, I5) = R0;
      R0 = DM(56, I2);
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      COMP(F0, F1);
      IF LE JUMP 0x824b0d;                   // -> wr_uslt_else_500.
      R0 = R0 - R0;                     // 0
      DM(51, I5) = R0;
      R0 = DM(87, I0);
      DM(84, I5) = R0;
      R0 = 0x800;
      DM(82, I5) = R0;
      R0 = DM(14, I2);
      DM(83, I5) = R0;
      I12 = 0x824aea;                        // return address - 1: wr_uslt_rret_501. - 1
      JUMP 0x825d87;                         // -> wr_uslt_rt_s_rd.
.GLOBAL wr_uslt_rret_501.;
wr_uslt_rret_501.:
      R0 = DM(85, I5);
      DM(106, I0) = R0;
      R0 = DM(56, I2);
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      F0 = F0 * F1;
      R1 = DM(-32, I5);
      R2 = DM(106, I0);
      F1 = F1 + F2;
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(56, I2);
      F1 = F1 - F2;
      R2 = DM(-32, I5);
      F1 = F2 * F1;
      F0 = F1 + F0;
      DM(118, I5) = R0;
.GLOBAL wr_uslt_else_500.;
wr_uslt_else_500.:
      R0 = DM(38, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x824b53;                   // -> wr_uslt_else_502.
      R0 = DM(118, I5);
      R1 = DM(-30, I5);
      R2 = DM(41, I2);
      F2 = F2 + F0;
      R3 = DM(45, I2);
      F2 = F2 - F3;
      F2 = F1 * F2;
      DM(45, I2) = R0;
      DM(41, I2) = R2;
      F0 = PASS F2;
      R2 = DM(42, I2);
      F2 = F2 + F0;
      R3 = DM(46, I2);
      F2 = F2 - F3;
      F2 = F1 * F2;
      DM(46, I2) = R0;
      DM(42, I2) = R2;
      F0 = PASS F2;
      R2 = DM(43, I2);
      F2 = F2 + F0;
      R3 = DM(47, I2);
      F2 = F2 - F3;
      F2 = F1 * F2;
      DM(47, I2) = R0;
      DM(43, I2) = R2;
      F0 = PASS F2;
      R2 = DM(44, I2);
      F2 = F2 + F0;
      R3 = DM(48, I2);
      F2 = F2 - F3;
      F2 = F1 * F2;
      DM(48, I2) = R0;
      DM(44, I2) = R2;
      F0 = PASS F2;
      DM(118, I5) = R0;
.GLOBAL wr_uslt_else_502.;
wr_uslt_else_502.:
      R0 = DM(63, I5);
      R1 = DM(21, I2);
      F2 = F0 - F1;
      R3 = 0x3e800000;                  // 0.25
      F3 = F2 * F3;
      F1 = F1 + F3;
      DM(21, I2) = R1;
      R3 = DM(-27, I5);
      F2 = F2 * F3;
      R3 = DM(20, I2);
      R4 = 0x7fffffff;
      R3 = R3 AND R4;
      F2 = F2 * F3;
      R3 = 0x3e99999a;                  // 0.30000001192092896
      F2 = F2 * F3;
      R0 = DM(118, I5);
      F0 = F0 + F2;
      DM(118, I5) = R0;
      JUMP 0x8256b5;                         // -> wr_uslt_fi_503.
.GLOBAL wr_uslt_else_477.;
wr_uslt_else_477.:
      R0 = DM(64, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x824e6e;                   // -> wr_uslt_else_504.
      R0 = DM(108, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x824b91;                   // -> wr_uslt_else_505.
      R0 = DM(-22, I5);
      DM(-23, I5) = R0;
      JUMP 0x824b96;                         // -> wr_uslt_fi_506.
.GLOBAL wr_uslt_else_505.;
wr_uslt_else_505.:
      R0 = DM(88, I5);
      DM(-23, I5) = R0;
.GLOBAL wr_uslt_fi_506.;
wr_uslt_fi_506.:
      R0 = DM(108, I5);
      R1 = DM(20, I2);
      F0 = F0 - F1;
      R1 = DM(-23, I5);
      F0 = F0 * F1;
      R1 = DM(20, I2);
      F0 = F1 + F0;
      DM(20, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(51, I5) = R0;
      R0 = DM(-34, I5);
      DM(84, I5) = R0;
      R0 = 0x800;
      DM(82, I5) = R0;
      R0 = DM(14, I2);
      DM(83, I5) = R0;
      I12 = 0x824bbc;                        // return address - 1: wr_uslt_rret_507. - 1
      JUMP 0x825d87;                         // -> wr_uslt_rt_s_rd.
.GLOBAL wr_uslt_rret_507.;
wr_uslt_rret_507.:
      R0 = DM(85, I5);
      DM(-33, I5) = R0;
      R1 = DM(29, I2);
      F0 = F0 - F1;
      R1 = DM(-29, I5);
      F0 = F0 * F1;
      R1 = DM(29, I2);
      F0 = F1 + F0;
      DM(29, I2) = R0;
      DM(117, I5) = R0;
      R0 = DM(-25, I5);
      R1 = DM(117, I5);
      F0 = F0 * F1;
      R1 = DM(124, I2);
      F0 = F0 + F1;
      R1 = DM(-25, I5);
      R2 = DM(125, I2);
      F1 = F1 * F2;
      F0 = F0 - F1;
      DM(-24, I5) = R0;
      R0 = DM(117, I5);
      DM(124, I2) = R0;
      R0 = DM(-24, I5);
      DM(125, I2) = R0;
      R0 = DM(-24, I5);
      DM(117, I5) = R0;
      R0 = DM(-25, I5);
      R1 = DM(117, I5);
      F0 = F0 * F1;
      R1 = DM(126, I2);
      F0 = F0 + F1;
      R1 = DM(-25, I5);
      R2 = DM(127, I2);
      F1 = F1 * F2;
      F0 = F0 - F1;
      DM(-24, I5) = R0;
      R0 = DM(117, I5);
      DM(126, I2) = R0;
      R0 = DM(-24, I5);
      DM(127, I2) = R0;
      R0 = DM(-24, I5);
      DM(117, I5) = R0;
      R0 = DM(-25, I5);
      R1 = DM(117, I5);
      F0 = F0 * F1;
      R1 = DM(128, I2);
      F0 = F0 + F1;
      R1 = DM(-25, I5);
      R2 = DM(129, I2);
      F1 = F1 * F2;
      F0 = F0 - F1;
      DM(-24, I5) = R0;
      R0 = DM(117, I5);
      DM(128, I2) = R0;
      R0 = DM(-24, I5);
      DM(129, I2) = R0;
      R0 = DM(-24, I5);
      DM(117, I5) = R0;
      R0 = DM(-25, I5);
      R1 = DM(117, I5);
      F0 = F0 * F1;
      R1 = DM(130, I2);
      F0 = F0 + F1;
      R1 = DM(-25, I5);
      R2 = DM(131, I2);
      F1 = F1 * F2;
      F0 = F0 - F1;
      DM(-24, I5) = R0;
      R0 = DM(117, I5);
      DM(130, I2) = R0;
      R0 = DM(-24, I5);
      DM(131, I2) = R0;
      R0 = DM(-24, I5);
      DM(117, I5) = R0;
      R1 = DM(35, I5);
      F0 = F0 * F1;
      R1 = DM(58, I5);
      F0 = F0 * F1;
      I12 = 0x824c68;                        // return address - 1: wr_uslt_ret_508. - 1
      JUMP 0x825fa4;                         // -> wr_uslt_sub_tanh.
.GLOBAL wr_uslt_ret_508.;
wr_uslt_ret_508.:
      R1 = DM(41, I5);
      F0 = F0 * F1;
      DM(115, I5) = R0;
      R1 = DM(26, I2);
      F0 = F0 - F1;
      R1 = 0x3f7eb852;                  // 0.9950000047683716
      R2 = DM(27, I2);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(8, I5) = R0;
      R0 = DM(115, I5);
      DM(26, I2) = R0;
      R0 = DM(8, I5);
      DM(27, I2) = R0;
      R0 = DM(8, I5);
      DM(115, I5) = R0;
      R0 = DM(77, I5);
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      F0 = F0 * F1;
      DM(14, I5) = R0;
      R0 = DM(20, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x824d08;                   // -> wr_uslt_else_509.
      R0 = DM(115, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = DM(20, I2);
      F0 = F1 - F0;
      DM(16, I5) = R0;
      DM(-13, I5) = R0;
      R0 = DM(100, I5);
      DM(-11, I5) = R0;
      R0 = DM(65, I5);
      DM(-12, I5) = R0;
      I12 = 0x824cb7;                        // return address - 1: wr_uslt_rret_510. - 1
      JUMP 0x825dd5;                         // -> wr_uslt_rt_s_bowk.
.GLOBAL wr_uslt_rret_510.;
wr_uslt_rret_510.:
      R0 = DM(-10, I5);
      DM(-5, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      R1 = DM(74, I5);
      F0 = F0 * F1;
      R1 = 0x3e4ccccd;                  // 0.20000000298023224
      F0 = F1 + F0;
      R1 = DM(30, I2);
      F0 = F1 - F0;
      R1 = R1 - R1;                     // 0.0
      F0 = MAX(F1, F0);
      R1 = 0x40c00000;                  // 6.0
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      I12 = 0x824cde;                        // return address - 1: wr_uslt_ret_511. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_511.;
wr_uslt_ret_511.:
      DM(87, I5) = R0;
      R0 = DM(63, I5);
      R1 = DM(95, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(-5, I5);
      F1 = F1 - F2;
      F0 = F0 * F1;
      R1 = 0x3cf5c28f;                  // 0.029999999329447746
      F0 = F0 * F1;
      R1 = DM(16, I5);
      R2 = DM(-5, I5);
      F1 = F1 * F2;
      R2 = 0x3fcccccd;                  // 1.600000023841858
      F1 = F1 * F2;
      F0 = F1 + F0;
      R1 = DM(87, I5);
      F0 = F0 * F1;
      R1 = DM(14, I5);
      F0 = F1 + F0;
      DM(14, I5) = R0;
.GLOBAL wr_uslt_else_509.;
wr_uslt_else_509.:
      R0 = DM(106, I5);
      R1 = 0x3e99999a;                  // 0.30000001192092896
      COMP(F0, F1);
      IF LE JUMP 0x824d41;                   // -> wr_uslt_else_512.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x824d18;                        // return address - 1: wr_uslt_ret_513. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_513.;
wr_uslt_ret_513.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(106, I5);
      R2 = DM(106, I5);
      F1 = F1 * F2;
      R2 = DM(106, I5);
      F1 = F1 * F2;
      R2 = 0x3b03126f;                  // 0.0020000000949949026
      F1 = F1 * F2;
      COMP(F0, F1);
      IF GE JUMP 0x824d41;                   // -> wr_uslt_else_514.
      R0 = DM(63, I5);
      R1 = 0x3e4ccccd;                  // 0.20000000298023224
      F0 = F0 * F1;
      R1 = DM(106, I5);
      F0 = F0 * F1;
      R1 = DM(14, I5);
      F0 = F1 + F0;
      DM(14, I5) = R0;
.GLOBAL wr_uslt_else_514.;
wr_uslt_else_514.:
.GLOBAL wr_uslt_else_512.;
wr_uslt_else_512.:
      R0 = DM(14, I5);
      DM(19, I5) = R0;
      R0 = DM(77, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x824d86;                   // -> wr_uslt_else_515.
      R9 = DM(14, I2);
      R10 = DM(98, I5);
      R9 = R9 - R10;
      R12 = 0x800;
      R9 = PASS R9;
      IF GE JUMP 0x824d5b;                   // -> wr_uslt_else_516.
      R9 = R12 + R9;
.GLOBAL wr_uslt_else_516.;
wr_uslt_else_516.:
      DM(43, I5) = R9;
      R11 = DM(50, I5);
      R12 = R12 - R12;                  // 0
      R11 = R12 + R11;
      R12 = LSHIFT R9 BY 2;
      R12 = R12 + R11;
      I1 = R12;
      R0 = DM(0, I1);
      DM(42, I5) = R0;
      R0 = DM(77, I5);
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      F0 = F0 * F1;
      R1 = DM(42, I5);
      F0 = F1 - F0;
      R9 = DM(43, I5);
      R11 = DM(50, I5);
      R12 = R12 - R12;                  // 0
      R11 = R12 + R11;
      R12 = LSHIFT R9 BY 2;
      R12 = R12 + R11;
      I1 = R12;
      DM(0, I1) = R0;
.GLOBAL wr_uslt_else_515.;
wr_uslt_else_515.:
      R0 = DM(115, I5);
      R1 = DM(14, I5);
      F0 = F0 + F1;
      R1 = -0x40000000;                 // -2.0
      F0 = MAX(F0, F1);
      R1 = 0x40000000;                  // 2.0
      F0 = MIN(F0, F1);
      R9 = DM(14, I2);
      R11 = DM(50, I5);
      R12 = R12 - R12;                  // 0
      R11 = R12 + R11;
      R12 = LSHIFT R9 BY 2;
      R12 = R12 + R11;
      I1 = R12;
      DM(0, I1) = R0;
      R9 = DM(14, I2);
      R9 = R9 + 1;
      R12 = 0x800;
      COMP(R9, R12);
      IF LT JUMP 0x824daf;                   // -> wr_uslt_else_517.
      R9 = R9 - R9;                     // 0
.GLOBAL wr_uslt_else_517.;
wr_uslt_else_517.:
      DM(14, I2) = R9;
      R0 = DM(-33, I5);
      R1 = DM(32, I2);
      F0 = F0 - F1;
      DM(111, I5) = R0;
      R0 = DM(-19, I5);
      R1 = DM(31, I2);
      F0 = F0 * F1;
      R1 = DM(-17, I5);
      R2 = DM(111, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(109, I5) = R0;
      R0 = DM(-17, I5);
      R1 = DM(31, I2);
      F0 = F0 * F1;
      R1 = DM(32, I2);
      F0 = F1 + F0;
      R1 = DM(-16, I5);
      R2 = DM(111, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(110, I5) = R0;
      R0 = 0x40000000;                  // 2.0
      R1 = DM(109, I5);
      F0 = F0 * F1;
      R1 = DM(31, I2);
      F0 = F0 - F1;
      DM(31, I2) = R0;
      R0 = 0x40000000;                  // 2.0
      R1 = DM(110, I5);
      F0 = F0 * F1;
      R1 = DM(32, I2);
      F0 = F0 - F1;
      DM(32, I2) = R0;
      R0 = DM(20, I2);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(77, I5);
      R2 = 0x7fffffff;
      R1 = R1 AND R2;
      F0 = F0 + F1;
      R1 = DM(63, I5);
      R2 = DM(-27, I5);
      F1 = F1 * F2;
      R2 = 0x3ca3d70a;                  // 0.019999999552965164
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = DM(110, I5);
      R2 = 0x400ccccd;                  // 2.200000047683716
      F1 = F1 * F2;
      F0 = F1 + F0;
      DM(118, I5) = R0;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x40200000;                  // 2.5
      F0 = F0 * F1;
      DM(17, I5) = R0;
      R1 = DM(30, I2);
      COMP(F0, F1);
      IF LE JUMP 0x824e30;                   // -> wr_uslt_else_518.
      R0 = 0x3c23d70a;                  // 0.009999999776482582
      DM(48, I5) = R0;
      JUMP 0x824e35;                         // -> wr_uslt_fi_519.
.GLOBAL wr_uslt_else_518.;
wr_uslt_else_518.:
      R0 = 0x3a1d4952;                  // 0.0006000000284984708
      DM(48, I5) = R0;
.GLOBAL wr_uslt_fi_519.;
wr_uslt_fi_519.:
      R0 = DM(17, I5);
      R1 = DM(30, I2);
      F0 = F0 - F1;
      R1 = DM(48, I5);
      F0 = F0 * F1;
      R1 = DM(30, I2);
      F0 = F1 + F0;
      DM(30, I2) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x824e4f;                   // -> wr_uslt_else_520.
      R0 = 0x3f800000;                  // 1.0
      DM(30, I2) = R0;
.GLOBAL wr_uslt_else_520.;
wr_uslt_else_520.:
      R0 = DM(30, I2);
      R1 = DM(28, I2);
      F0 = F0 - F1;
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(56, I5);
      F1 = F1 - F2;
      R2 = 0x3a1d4952;                  // 0.0006000000284984708
      F1 = F2 * F1;
      R2 = 0x391d4952;                  // 0.0001500000071246177
      F1 = F2 + F1;
      F0 = F0 * F1;
      R1 = DM(28, I2);
      F0 = F1 + F0;
      DM(28, I2) = R0;
      JUMP 0x8256b5;                         // -> wr_uslt_fi_521.
.GLOBAL wr_uslt_else_504.;
wr_uslt_else_504.:
      R0 = DM(64, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x8251dd;                   // -> wr_uslt_else_522.
      I12 = 0x824e7c;                        // return address - 1: wr_uslt_ret_523. - 1
      JUMP 0x825e67;                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_523.;
wr_uslt_ret_523.:
      R12 = 0x3f000000;                 // 0.5
      F0 = F0 * F12;
      F1 = F0 + F12;
      R2 = DM(20, I2);
      R3 = 0x7fffffff;
      R2 = R2 AND R3;
      R3 = 0x40c00000;                  // 6.0
      F2 = F2 * F3;
      R3 = DM(39, I5);
      R4 = 0x42200000;                  // 40.0
      F3 = F3 * F4;
      F2 = F2 + F3;
      R3 = DM(34, I2);
      R4 = 0x41f00000;                  // 30.0
      F3 = F3 * F4;
      R4 = DM(11, I5);
      F3 = F3 * F4;
      F2 = F2 + F3;
      R3 = DM(73, I5);
      F2 = F3 * F2;
      R5 = R5 - R5;                     // 0.0
      DM(6, I5) = R5;
      COMP(F1, F2);
      IF GE JUMP 0x824ee4;                   // -> wr_uslt_else_524.
      I12 = 0x824eaf;                        // return address - 1: wr_uslt_ret_525. - 1
      JUMP 0x825e67;                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_525.;
wr_uslt_ret_525.:
      R12 = 0x3f000000;                 // 0.5
      F0 = F0 * F12;
      F1 = F0 + F12;
      R2 = 0x3f333333;                  // 0.699999988079071
      F1 = F1 * F2;
      R2 = 0x3e99999a;                  // 0.30000001192092896
      F1 = F2 + F1;
      R2 = DM(-4, I5);
      R3 = DM(54, I2);
      F2 = F2 * F3;
      R3 = 0x3f800000;                  // 1.0
      F2 = F3 + F2;
      F1 = F1 * F2;
      R2 = 0x3c449ba6;                  // 0.012000000104308128
      F1 = F1 * F2;
      R2 = DM(72, I5);
      F1 = F1 * F2;
      R2 = DM(96, I5);
      F1 = F1 * F2;
      DM(6, I5) = R1;
      R2 = DM(34, I2);
      R3 = DM(-20, I5);
      F2 = F2 + F3;
      R3 = 0x3fc00000;                  // 1.5
      F2 = MIN(F2, F3);
      DM(34, I2) = R2;
.GLOBAL wr_uslt_else_524.;
wr_uslt_else_524.:
      R2 = DM(34, I2);
      R3 = DM(-21, I5);
      F2 = F2 * F3;
      DM(34, I2) = R2;
      R1 = DM(6, I5);
      R2 = DM(77, I5);
      R3 = 0x3da3d70a;                  // 0.07999999821186066
      F2 = F2 * F3;
      F1 = F1 + F2;
      DM(6, I5) = R1;
      DM(19, I5) = R1;
      R1 = R1 - R1;                     // 0.0
      DM(-28, I5) = R1;
      R1 = 0x3f800000;                  // 1.0
      DM(70, I5) = R1;
      R2 = DM(349, I5);
      R3 = DM(355, I5);
      R4 = DM(80, I2);
      R5 = DM(81, I2);
      F6 = F2 * F4;
      F7 = F3 * F5;
      F6 = F6 - F7;
      F7 = F3 * F4;
      F8 = F2 * F5;
      F7 = F7 + F8;
      DM(81, I2) = R7;
      DM(86, I5) = R6;
      R0 = DM(59, I5);
      R1 = R1 - R1;                     // 0
      COMP(R1, R0);
      IF GE JUMP 0x824f54;                   // -> wr_uslt_else_526.
      R1 = DM(6, I5);
      R2 = R2 - R2;                     // 0.0
      COMP(F1, F2);
      IF EQ JUMP 0x824f54;                   // -> wr_uslt_else_527.
      I12 = 0x824f31;                        // return address - 1: wr_uslt_ret_528. - 1
      JUMP 0x825e67;                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_528.;
wr_uslt_ret_528.:
      R12 = 0x3f000000;                 // 0.5
      F0 = F0 * F12;
      F1 = F0 + F12;
      R2 = 0x3f19999a;                  // 0.6000000238418579
      F1 = F1 * F2;
      R2 = 0x3ecccccd;                  // 0.4000000059604645
      F1 = F2 + F1;
      R2 = DM(6, I5);
      F1 = F2 * F1;
      R2 = DM(70, I5);
      F1 = F1 * F2;
      R2 = DM(361, I5);
      F1 = F1 * F2;
      R2 = DM(86, I5);
      F2 = F2 + F1;
      DM(86, I5) = R2;
.GLOBAL wr_uslt_else_527.;
wr_uslt_else_527.:
.GLOBAL wr_uslt_else_526.;
wr_uslt_else_526.:
      R6 = DM(86, I5);
      DM(80, I2) = R6;
      R7 = DM(81, I2);
      R8 = DM(-28, I5);
      F8 = F8 + F7;
      DM(-28, I5) = R8;
      R8 = DM(70, I5);
      R9 = DM(37, I5);
      F8 = F8 * F9;
      DM(70, I5) = R8;
      R2 = DM(350, I5);
      R3 = DM(356, I5);
      R4 = DM(82, I2);
      R5 = DM(83, I2);
      F6 = F2 * F4;
      F7 = F3 * F5;
      F6 = F6 - F7;
      F7 = F3 * F4;
      F8 = F2 * F5;
      F7 = F7 + F8;
      DM(83, I2) = R7;
      DM(86, I5) = R6;
      R0 = DM(59, I5);
      R1 = 0x1;
      COMP(R1, R0);
      IF GE JUMP 0x824fbe;                   // -> wr_uslt_else_529.
      R1 = DM(6, I5);
      R2 = R2 - R2;                     // 0.0
      COMP(F1, F2);
      IF EQ JUMP 0x824fbe;                   // -> wr_uslt_else_530.
      I12 = 0x824f9b;                        // return address - 1: wr_uslt_ret_531. - 1
      JUMP 0x825e67;                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_531.;
wr_uslt_ret_531.:
      R12 = 0x3f000000;                 // 0.5
      F0 = F0 * F12;
      F1 = F0 + F12;
      R2 = 0x3f19999a;                  // 0.6000000238418579
      F1 = F1 * F2;
      R2 = 0x3ecccccd;                  // 0.4000000059604645
      F1 = F2 + F1;
      R2 = DM(6, I5);
      F1 = F2 * F1;
      R2 = DM(70, I5);
      F1 = F1 * F2;
      R2 = DM(362, I5);
      F1 = F1 * F2;
      R2 = DM(86, I5);
      F2 = F2 + F1;
      DM(86, I5) = R2;
.GLOBAL wr_uslt_else_530.;
wr_uslt_else_530.:
.GLOBAL wr_uslt_else_529.;
wr_uslt_else_529.:
      R6 = DM(86, I5);
      DM(82, I2) = R6;
      R7 = DM(83, I2);
      R8 = DM(-28, I5);
      F8 = F8 + F7;
      DM(-28, I5) = R8;
      R8 = DM(70, I5);
      R9 = DM(37, I5);
      F8 = F8 * F9;
      DM(70, I5) = R8;
      R2 = DM(351, I5);
      R3 = DM(357, I5);
      R4 = DM(84, I2);
      R5 = DM(85, I2);
      F6 = F2 * F4;
      F7 = F3 * F5;
      F6 = F6 - F7;
      F7 = F3 * F4;
      F8 = F2 * F5;
      F7 = F7 + F8;
      DM(85, I2) = R7;
      DM(86, I5) = R6;
      R0 = DM(59, I5);
      R1 = 0x2;
      COMP(R1, R0);
      IF GE JUMP 0x825028;                   // -> wr_uslt_else_532.
      R1 = DM(6, I5);
      R2 = R2 - R2;                     // 0.0
      COMP(F1, F2);
      IF EQ JUMP 0x825028;                   // -> wr_uslt_else_533.
      I12 = 0x825005;                        // return address - 1: wr_uslt_ret_534. - 1
      JUMP 0x825e67;                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_534.;
wr_uslt_ret_534.:
      R12 = 0x3f000000;                 // 0.5
      F0 = F0 * F12;
      F1 = F0 + F12;
      R2 = 0x3f19999a;                  // 0.6000000238418579
      F1 = F1 * F2;
      R2 = 0x3ecccccd;                  // 0.4000000059604645
      F1 = F2 + F1;
      R2 = DM(6, I5);
      F1 = F2 * F1;
      R2 = DM(70, I5);
      F1 = F1 * F2;
      R2 = DM(363, I5);
      F1 = F1 * F2;
      R2 = DM(86, I5);
      F2 = F2 + F1;
      DM(86, I5) = R2;
.GLOBAL wr_uslt_else_533.;
wr_uslt_else_533.:
.GLOBAL wr_uslt_else_532.;
wr_uslt_else_532.:
      R6 = DM(86, I5);
      DM(84, I2) = R6;
      R7 = DM(85, I2);
      R8 = DM(-28, I5);
      F8 = F8 + F7;
      DM(-28, I5) = R8;
      R8 = DM(70, I5);
      R9 = DM(37, I5);
      F8 = F8 * F9;
      DM(70, I5) = R8;
      R2 = DM(352, I5);
      R3 = DM(358, I5);
      R4 = DM(86, I2);
      R5 = DM(87, I2);
      F6 = F2 * F4;
      F7 = F3 * F5;
      F6 = F6 - F7;
      F7 = F3 * F4;
      F8 = F2 * F5;
      F7 = F7 + F8;
      DM(87, I2) = R7;
      DM(86, I5) = R6;
      R0 = DM(59, I5);
      R1 = 0x3;
      COMP(R1, R0);
      IF GE JUMP 0x825092;                   // -> wr_uslt_else_535.
      R1 = DM(6, I5);
      R2 = R2 - R2;                     // 0.0
      COMP(F1, F2);
      IF EQ JUMP 0x825092;                   // -> wr_uslt_else_536.
      I12 = 0x82506f;                        // return address - 1: wr_uslt_ret_537. - 1
      JUMP 0x825e67;                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_537.;
wr_uslt_ret_537.:
      R12 = 0x3f000000;                 // 0.5
      F0 = F0 * F12;
      F1 = F0 + F12;
      R2 = 0x3f19999a;                  // 0.6000000238418579
      F1 = F1 * F2;
      R2 = 0x3ecccccd;                  // 0.4000000059604645
      F1 = F2 + F1;
      R2 = DM(6, I5);
      F1 = F2 * F1;
      R2 = DM(70, I5);
      F1 = F1 * F2;
      R2 = DM(364, I5);
      F1 = F1 * F2;
      R2 = DM(86, I5);
      F2 = F2 + F1;
      DM(86, I5) = R2;
.GLOBAL wr_uslt_else_536.;
wr_uslt_else_536.:
.GLOBAL wr_uslt_else_535.;
wr_uslt_else_535.:
      R6 = DM(86, I5);
      DM(86, I2) = R6;
      R7 = DM(87, I2);
      R8 = DM(-28, I5);
      F8 = F8 + F7;
      DM(-28, I5) = R8;
      R8 = DM(70, I5);
      R9 = DM(37, I5);
      F8 = F8 * F9;
      DM(70, I5) = R8;
      R2 = DM(353, I5);
      R3 = DM(359, I5);
      R4 = DM(88, I2);
      R5 = DM(89, I2);
      F6 = F2 * F4;
      F7 = F3 * F5;
      F6 = F6 - F7;
      F7 = F3 * F4;
      F8 = F2 * F5;
      F7 = F7 + F8;
      DM(89, I2) = R7;
      DM(86, I5) = R6;
      R0 = DM(59, I5);
      R1 = 0x4;
      COMP(R1, R0);
      IF GE JUMP 0x8250fc;                   // -> wr_uslt_else_538.
      R1 = DM(6, I5);
      R2 = R2 - R2;                     // 0.0
      COMP(F1, F2);
      IF EQ JUMP 0x8250fc;                   // -> wr_uslt_else_539.
      I12 = 0x8250d9;                        // return address - 1: wr_uslt_ret_540. - 1
      JUMP 0x825e67;                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_540.;
wr_uslt_ret_540.:
      R12 = 0x3f000000;                 // 0.5
      F0 = F0 * F12;
      F1 = F0 + F12;
      R2 = 0x3f19999a;                  // 0.6000000238418579
      F1 = F1 * F2;
      R2 = 0x3ecccccd;                  // 0.4000000059604645
      F1 = F2 + F1;
      R2 = DM(6, I5);
      F1 = F2 * F1;
      R2 = DM(70, I5);
      F1 = F1 * F2;
      R2 = DM(365, I5);
      F1 = F1 * F2;
      R2 = DM(86, I5);
      F2 = F2 + F1;
      DM(86, I5) = R2;
.GLOBAL wr_uslt_else_539.;
wr_uslt_else_539.:
.GLOBAL wr_uslt_else_538.;
wr_uslt_else_538.:
      R6 = DM(86, I5);
      DM(88, I2) = R6;
      R7 = DM(89, I2);
      R8 = DM(-28, I5);
      F8 = F8 + F7;
      DM(-28, I5) = R8;
      R8 = DM(70, I5);
      R9 = DM(37, I5);
      F8 = F8 * F9;
      DM(70, I5) = R8;
      R2 = DM(354, I5);
      R3 = DM(360, I5);
      R4 = DM(90, I2);
      R5 = DM(91, I2);
      F6 = F2 * F4;
      F7 = F3 * F5;
      F6 = F6 - F7;
      F7 = F3 * F4;
      F8 = F2 * F5;
      F7 = F7 + F8;
      DM(91, I2) = R7;
      DM(86, I5) = R6;
      R0 = DM(59, I5);
      R1 = 0x5;
      COMP(R1, R0);
      IF GE JUMP 0x825166;                   // -> wr_uslt_else_541.
      R1 = DM(6, I5);
      R2 = R2 - R2;                     // 0.0
      COMP(F1, F2);
      IF EQ JUMP 0x825166;                   // -> wr_uslt_else_542.
      I12 = 0x825143;                        // return address - 1: wr_uslt_ret_543. - 1
      JUMP 0x825e67;                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_543.;
wr_uslt_ret_543.:
      R12 = 0x3f000000;                 // 0.5
      F0 = F0 * F12;
      F1 = F0 + F12;
      R2 = 0x3f19999a;                  // 0.6000000238418579
      F1 = F1 * F2;
      R2 = 0x3ecccccd;                  // 0.4000000059604645
      F1 = F2 + F1;
      R2 = DM(6, I5);
      F1 = F2 * F1;
      R2 = DM(70, I5);
      F1 = F1 * F2;
      R2 = DM(366, I5);
      F1 = F1 * F2;
      R2 = DM(86, I5);
      F2 = F2 + F1;
      DM(86, I5) = R2;
.GLOBAL wr_uslt_else_542.;
wr_uslt_else_542.:
.GLOBAL wr_uslt_else_541.;
wr_uslt_else_541.:
      R6 = DM(86, I5);
      DM(90, I2) = R6;
      R7 = DM(91, I2);
      R8 = DM(-28, I5);
      F8 = F8 + F7;
      DM(-28, I5) = R8;
      R8 = DM(70, I5);
      R9 = DM(37, I5);
      F8 = F8 * F9;
      DM(70, I5) = R8;
      R1 = DM(-28, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      R2 = DM(54, I5);
      F1 = F1 * F2;
      R2 = DM(63, I5);
      R3 = DM(6, I5);
      F2 = F2 * F3;
      R3 = DM(34, I5);
      F2 = F2 * F3;
      F1 = F1 + F2;
      R2 = DM(63, I5);
      R3 = DM(21, I2);
      F4 = F2 - F3;
      R5 = 0x3e99999a;                  // 0.30000001192092896
      F4 = F4 * F5;
      F3 = F3 + F4;
      DM(21, I2) = R3;
      R4 = DM(20, I2);
      R5 = 0x7fffffff;
      R4 = R4 AND R5;
      F3 = F3 * F4;
      R4 = DM(93, I5);
      F3 = F3 * F4;
      R4 = DM(34, I2);
      F4 = F2 * F4;
      R5 = DM(-27, I5);
      F4 = F4 * F5;
      R5 = 0x3c23d70a;                  // 0.009999999776482582
      F4 = F4 * F5;
      F3 = F3 + F4;
      F1 = F1 + F3;
      DM(118, I5) = R1;
      R0 = DM(108, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x8251c6;                   // -> wr_uslt_else_544.
      R0 = DM(-22, I5);
      DM(-23, I5) = R0;
      JUMP 0x8251cb;                         // -> wr_uslt_fi_545.
.GLOBAL wr_uslt_else_544.;
wr_uslt_else_544.:
      R0 = DM(88, I5);
      DM(-23, I5) = R0;
.GLOBAL wr_uslt_fi_545.;
wr_uslt_fi_545.:
      R0 = DM(108, I5);
      R1 = DM(20, I2);
      F0 = F0 - F1;
      R1 = DM(-23, I5);
      F0 = F0 * F1;
      R1 = DM(20, I2);
      F0 = F1 + F0;
      DM(20, I2) = R0;
      JUMP 0x8256b5;                         // -> wr_uslt_fi_546.
.GLOBAL wr_uslt_else_522.;
wr_uslt_else_522.:
      R0 = DM(108, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x8251ec;                   // -> wr_uslt_else_547.
      R0 = DM(-22, I5);
      DM(-23, I5) = R0;
      JUMP 0x8251f1;                         // -> wr_uslt_fi_548.
.GLOBAL wr_uslt_else_547.;
wr_uslt_else_547.:
      R0 = DM(88, I5);
      DM(-23, I5) = R0;
.GLOBAL wr_uslt_fi_548.;
wr_uslt_fi_548.:
      R0 = DM(108, I5);
      R1 = DM(20, I2);
      F0 = F0 - F1;
      R1 = DM(-23, I5);
      F0 = F0 * F1;
      R1 = DM(20, I2);
      F0 = F1 + F0;
      DM(20, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(51, I5) = R0;
      R0 = DM(26, I5);
      DM(84, I5) = R0;
      R0 = 0x800;
      DM(82, I5) = R0;
      R0 = DM(14, I2);
      DM(83, I5) = R0;
      I12 = 0x825217;                        // return address - 1: wr_uslt_rret_549. - 1
      JUMP 0x825d87;                         // -> wr_uslt_rt_s_rd.
.GLOBAL wr_uslt_rret_549.;
wr_uslt_rret_549.:
      R0 = DM(85, I5);
      DM(-33, I5) = R0;
      R1 = DM(29, I2);
      F0 = F0 - F1;
      R1 = DM(27, I5);
      F0 = F0 * F1;
      R1 = DM(29, I2);
      F0 = F1 + F0;
      DM(29, I2) = R0;
      DM(117, I5) = R0;
      R0 = DM(28, I5);
      R1 = DM(117, I5);
      F0 = F0 * F1;
      R1 = DM(124, I2);
      F0 = F0 + F1;
      R1 = DM(28, I5);
      R2 = DM(125, I2);
      F1 = F1 * F2;
      F0 = F0 - F1;
      DM(-24, I5) = R0;
      R0 = DM(117, I5);
      DM(124, I2) = R0;
      R0 = DM(-24, I5);
      DM(125, I2) = R0;
      R0 = DM(-24, I5);
      DM(117, I5) = R0;
      R0 = DM(28, I5);
      R1 = DM(117, I5);
      F0 = F0 * F1;
      R1 = DM(126, I2);
      F0 = F0 + F1;
      R1 = DM(28, I5);
      R2 = DM(127, I2);
      F1 = F1 * F2;
      F0 = F0 - F1;
      DM(-24, I5) = R0;
      R0 = DM(117, I5);
      DM(126, I2) = R0;
      R0 = DM(-24, I5);
      DM(127, I2) = R0;
      R0 = DM(-24, I5);
      DM(117, I5) = R0;
      R0 = DM(28, I5);
      R1 = DM(117, I5);
      F0 = F0 * F1;
      R1 = DM(128, I2);
      F0 = F0 + F1;
      R1 = DM(28, I5);
      R2 = DM(129, I2);
      F1 = F1 * F2;
      F0 = F0 - F1;
      DM(-24, I5) = R0;
      R0 = DM(117, I5);
      DM(128, I2) = R0;
      R0 = DM(-24, I5);
      DM(129, I2) = R0;
      R0 = DM(-24, I5);
      DM(117, I5) = R0;
      R0 = DM(28, I5);
      R1 = DM(117, I5);
      F0 = F0 * F1;
      R1 = DM(130, I2);
      F0 = F0 + F1;
      R1 = DM(28, I5);
      R2 = DM(131, I2);
      F1 = F1 * F2;
      F0 = F0 - F1;
      DM(-24, I5) = R0;
      R0 = DM(117, I5);
      DM(130, I2) = R0;
      R0 = DM(-24, I5);
      DM(131, I2) = R0;
      R0 = DM(-24, I5);
      DM(117, I5) = R0;
      R1 = DM(32, I5);
      F0 = F0 * F1;
      DM(115, I5) = R0;
      R1 = DM(26, I2);
      F0 = F0 - F1;
      R1 = 0x3f7eb852;                  // 0.9950000047683716
      R2 = DM(27, I2);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(8, I5) = R0;
      R0 = DM(115, I5);
      DM(26, I2) = R0;
      R0 = DM(8, I5);
      DM(27, I2) = R0;
      R0 = DM(8, I5);
      DM(115, I5) = R0;
      R0 = DM(77, I5);
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F0 * F1;
      DM(14, I5) = R0;
      R0 = DM(20, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x825344;                   // -> wr_uslt_else_550.
      R0 = DM(115, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = DM(20, I2);
      F0 = F1 - F0;
      DM(16, I5) = R0;
      DM(-13, I5) = R0;
      R0 = DM(100, I5);
      DM(-11, I5) = R0;
      R0 = DM(65, I5);
      DM(-12, I5) = R0;
      I12 = 0x825306;                        // return address - 1: wr_uslt_rret_551. - 1
      JUMP 0x825dd5;                         // -> wr_uslt_rt_s_bowk.
.GLOBAL wr_uslt_rret_551.;
wr_uslt_rret_551.:
      R0 = DM(-10, I5);
      DM(-5, I5) = R0;
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(74, I5);
      F0 = F0 * F1;
      R1 = 0x3e19999a;                  // 0.15000000596046448
      F0 = F1 + F0;
      R1 = DM(30, I2);
      F0 = F1 - F0;
      R1 = R1 - R1;                     // 0.0
      F0 = MAX(F1, F0);
      R1 = 0x40c00000;                  // 6.0
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      I12 = 0x82532d;                        // return address - 1: wr_uslt_ret_552. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_552.;
wr_uslt_ret_552.:
      DM(87, I5) = R0;
      R0 = DM(16, I5);
      R1 = DM(-5, I5);
      F0 = F0 * F1;
      R1 = 0x3f99999a;                  // 1.2000000476837158
      F0 = F0 * F1;
      R1 = DM(87, I5);
      F0 = F0 * F1;
      R1 = DM(14, I5);
      F0 = F1 + F0;
      DM(14, I5) = R0;
.GLOBAL wr_uslt_else_550.;
wr_uslt_else_550.:
      R0 = DM(13, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x825452;                   // -> wr_uslt_else_553.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825350;                        // return address - 1: wr_uslt_ret_554. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_554.;
wr_uslt_ret_554.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(34, I2);
      R2 = 0x40800000;                  // 4.0
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 + F1;
      R2 = DM(13, I5);
      F1 = F2 * F1;
      R2 = 0x37aec33e;                  // 2.0833333110203966e-05
      F1 = F1 * F2;
      COMP(F0, F1);
      IF GE JUMP 0x82544f;                   // -> wr_uslt_else_555.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825373;                        // return address - 1: wr_uslt_ret_556. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_556.;
wr_uslt_ret_556.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = 0x407fef9e;                  // 3.999000072479248
      F0 = F0 * F1;
      R0 = TRUNC F0;
      DM(35, I0) = R0;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825387;                        // return address - 1: wr_uslt_ret_557. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_557.;
wr_uslt_ret_557.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(-18, I0) = R0;
      R0 = DM(-18, I0);
      DM(79, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP 0x82539f;                   // -> wr_uslt_else_558.
      R0 = R0 - R0;                     // 0.0
      DM(1, I0) = R0;
      JUMP 0x8253bd;                         // -> wr_uslt_fi_559.
.GLOBAL wr_uslt_else_558.;
wr_uslt_else_558.:
      R0 = DM(79, I5);
      I12 = 0x8253a7;                        // return address - 1: wr_uslt_ret_560. - 1
      JUMP 0x825e8a;                         // -> wr_uslt_sub_s_log2.
.GLOBAL wr_uslt_ret_560.;
wr_uslt_ret_560.:
      R1 = DM(-19, I0);
      R2 = 0x3fc00000;                  // 1.5
      F1 = F1 * F2;
      R2 = 0x3f000000;                  // 0.5
      F1 = F2 + F1;
      F0 = F1 * F0;
      I12 = 0x8253ba;                        // return address - 1: wr_uslt_ret_561. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_561.;
wr_uslt_ret_561.:
      DM(1, I0) = R0;
.GLOBAL wr_uslt_fi_559.;
wr_uslt_fi_559.:
      R0 = DM(-8, I0);
      R1 = 0x40c00000;                  // 6.0
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(1, I0);
      F0 = F1 * F0;
      R0 = TRUNC F0;
      R0 = R0 + 1;
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(33, I0) = R0;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x8253da;                        // return address - 1: wr_uslt_ret_562. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_562.;
wr_uslt_ret_562.:
      R1 = 0x3b83126f;                  // 0.004000000189989805
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(5, I0);
      R2 = DM(33, I0);
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(41, I0) = R0;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x8253f4;                        // return address - 1: wr_uslt_ret_563. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_563.;
wr_uslt_ret_563.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = 0x3f333333;                  // 0.699999988079071
      F0 = F1 * F0;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F1 + F0;
      R2 = DM(74, I5);
      F1 = F1 + F2;
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      DM(10, I0) = R0;
      R0 = DM(35, I0);
      DM(47, I5) = R0;
      R9 = DM(47, I5);
      R9 = LSHIFT R9 BY 2;
      R12 = DM(113, I5);
      R12 = R12 + R9;
      I3 = R12;
      R12 = -0x6efffb0c;
      R12 = R12 + R9;
      I4 = R12;
      R0 = DM(41, I0);
      DM(92, I3) = R0;
      R0 = DM(10, I0);
      DM(96, I3) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(104, I3) = R0;
      R0 = DM(10, I0);
      R1 = 0x3e19999a;                  // 0.15000000596046448
      F0 = F0 * F1;
      R1 = DM(14, I5);
      F0 = F1 + F0;
      DM(14, I5) = R0;
      R0 = DM(-23, I0);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = DM(34, I2);
      F0 = F1 + F0;
      R1 = 0x3fc00000;                  // 1.5
      F0 = MIN(F1, F0);
      DM(34, I2) = R0;
.GLOBAL wr_uslt_else_555.;
wr_uslt_else_555.:
      JUMP 0x825560;                         // -> wr_uslt_fi_564.
.GLOBAL wr_uslt_else_553.;
wr_uslt_else_553.:
      R0 = DM(-32, I0);
      R1 = 0x40000000;                  // 2.0
      COMP(F0, F1);
      IF GE JUMP 0x825560;                   // -> wr_uslt_else_565.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825461;                        // return address - 1: wr_uslt_ret_566. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_566.;
wr_uslt_ret_566.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(34, I2);
      R2 = 0x40800000;                  // 4.0
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 + F1;
      R2 = DM(13, I5);
      F1 = F2 * F1;
      R2 = 0x37aec33e;                  // 2.0833333110203966e-05
      F1 = F1 * F2;
      COMP(F0, F1);
      IF GE JUMP 0x825560;                   // -> wr_uslt_else_567.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825484;                        // return address - 1: wr_uslt_ret_568. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_568.;
wr_uslt_ret_568.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = 0x407fef9e;                  // 3.999000072479248
      F0 = F0 * F1;
      R0 = TRUNC F0;
      DM(35, I0) = R0;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825498;                        // return address - 1: wr_uslt_ret_569. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_569.;
wr_uslt_ret_569.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(-18, I0) = R0;
      R0 = DM(-18, I0);
      DM(79, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP 0x8254b0;                   // -> wr_uslt_else_570.
      R0 = R0 - R0;                     // 0.0
      DM(1, I0) = R0;
      JUMP 0x8254ce;                         // -> wr_uslt_fi_571.
.GLOBAL wr_uslt_else_570.;
wr_uslt_else_570.:
      R0 = DM(79, I5);
      I12 = 0x8254b8;                        // return address - 1: wr_uslt_ret_572. - 1
      JUMP 0x825e8a;                         // -> wr_uslt_sub_s_log2.
.GLOBAL wr_uslt_ret_572.;
wr_uslt_ret_572.:
      R1 = DM(-19, I0);
      R2 = 0x3fc00000;                  // 1.5
      F1 = F1 * F2;
      R2 = 0x3f000000;                  // 0.5
      F1 = F2 + F1;
      F0 = F1 * F0;
      I12 = 0x8254cb;                        // return address - 1: wr_uslt_ret_573. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_573.;
wr_uslt_ret_573.:
      DM(1, I0) = R0;
.GLOBAL wr_uslt_fi_571.;
wr_uslt_fi_571.:
      R0 = DM(-8, I0);
      R1 = 0x40c00000;                  // 6.0
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(1, I0);
      F0 = F1 * F0;
      R0 = TRUNC F0;
      R0 = R0 + 1;
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(33, I0) = R0;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x8254eb;                        // return address - 1: wr_uslt_ret_574. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_574.;
wr_uslt_ret_574.:
      R1 = 0x3b83126f;                  // 0.004000000189989805
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(5, I0);
      R2 = DM(33, I0);
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(41, I0) = R0;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825505;                        // return address - 1: wr_uslt_ret_575. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_575.;
wr_uslt_ret_575.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = 0x3f333333;                  // 0.699999988079071
      F0 = F1 * F0;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F1 + F0;
      R2 = DM(74, I5);
      F1 = F1 + F2;
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      DM(10, I0) = R0;
      R0 = DM(35, I0);
      DM(47, I5) = R0;
      R9 = DM(47, I5);
      R9 = LSHIFT R9 BY 2;
      R12 = DM(113, I5);
      R12 = R12 + R9;
      I3 = R12;
      R12 = -0x6efffb0c;
      R12 = R12 + R9;
      I4 = R12;
      R0 = DM(41, I0);
      DM(92, I3) = R0;
      R0 = DM(10, I0);
      DM(96, I3) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(104, I3) = R0;
      R0 = DM(10, I0);
      R1 = 0x3e19999a;                  // 0.15000000596046448
      F0 = F0 * F1;
      R1 = DM(14, I5);
      F0 = F1 + F0;
      DM(14, I5) = R0;
      R0 = DM(-23, I0);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = DM(34, I2);
      F0 = F1 + F0;
      R1 = 0x3fc00000;                  // 1.5
      F0 = MIN(F1, F0);
      DM(34, I2) = R0;
.GLOBAL wr_uslt_else_567.;
wr_uslt_else_567.:
.GLOBAL wr_uslt_else_565.;
wr_uslt_else_565.:
.GLOBAL wr_uslt_fi_564.;
wr_uslt_fi_564.:
      R0 = DM(34, I2);
      R1 = DM(-21, I5);
      F0 = F0 * F1;
      DM(34, I2) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(15, I5) = R0;
      R0 = 0x4;
      DM(4, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(47, I5) = R0;
.GLOBAL wr_uslt_vloop_576.;
wr_uslt_vloop_576.:
      R9 = DM(47, I5);
      R9 = LSHIFT R9 BY 2;
      R12 = DM(113, I5);
      R12 = R12 + R9;
      I3 = R12;
      R12 = -0x6efffb0c;
      R12 = R12 + R9;
      I4 = R12;
      R0 = DM(96, I3);
      R1 = 0x38d1b717;                  // 9.999999747378752e-05
      COMP(F0, F1);
      IF LE JUMP 0x8255fa;                   // -> wr_uslt_else_577.
      R0 = DM(104, I3);
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 + F1;
      DM(104, I3) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-26, I0);
      F0 = F0 - F1;
      R1 = 0x40400000;                  // 3.0
      F0 = F0 * F1;
      R1 = DM(104, I3);
      R2 = 0x3cf5c28f;                  // 0.029999999329447746
      F1 = MIN(F1, F2);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(92, I3);
      F0 = F1 * F0;
      DM(90, I0) = R0;
      R0 = DM(90, I0);
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      R1 = DM(100, I3);
      F0 = F1 + F0;
      DM(100, I3) = R0;
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x8255d4;                   // -> wr_uslt_else_578.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_uslt_else_578.;
wr_uslt_else_578.:
      F0 = F0 - F14;
      DM(100, I3) = R0;
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      R1 = DM(100, I3);
      F0 = F0 * F1;
      I12 = 0x8255e4;                        // return address - 1: wr_uslt_ret_579. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_579.;
wr_uslt_ret_579.:
      R1 = DM(96, I3);
      F0 = F1 * F0;
      R1 = DM(15, I5);
      F0 = F1 + F0;
      DM(15, I5) = R0;
      R0 = DM(96, I3);
      R1 = DM(96, I0);
      F0 = F0 * F1;
      DM(96, I3) = R0;
.GLOBAL wr_uslt_else_577.;
wr_uslt_else_577.:
      R9 = DM(47, I5);
      R12 = 0x1;
      R9 = R12 + R9;
      DM(47, I5) = R9;
      R0 = DM(4, I5);
      R0 = R0 - R12;
      DM(4, I5) = R0;
      IF NE JUMP 0x825571;                   // -> wr_uslt_vloop_576.
      R0 = DM(15, I5);
      R1 = 0x3dcccccd;                  // 0.10000000149011612
      F0 = F0 * F1;
      R1 = DM(14, I5);
      F0 = F1 + F0;
      DM(19, I5) = R0;
      R0 = DM(115, I5);
      R1 = DM(14, I5);
      F0 = F0 + F1;
      R1 = -0x40000000;                 // -2.0
      F0 = MAX(F0, F1);
      R1 = 0x40000000;                  // 2.0
      F0 = MIN(F0, F1);
      R9 = DM(14, I2);
      R11 = DM(50, I5);
      R12 = R12 - R12;                  // 0
      R11 = R12 + R11;
      R12 = LSHIFT R9 BY 2;
      R12 = R12 + R11;
      I1 = R12;
      DM(0, I1) = R0;
      R9 = DM(14, I2);
      R9 = R9 + 1;
      R12 = 0x800;
      COMP(R9, R12);
      IF LT JUMP 0x82563f;                   // -> wr_uslt_else_580.
      R9 = R9 - R9;                     // 0
.GLOBAL wr_uslt_else_580.;
wr_uslt_else_580.:
      DM(14, I2) = R9;
      R0 = DM(-33, I5);
      R1 = 0x3fcccccd;                  // 1.600000023841858
      F0 = F0 * F1;
      R1 = DM(15, I5);
      R2 = 0x3eb33333;                  // 0.3499999940395355
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(118, I5) = R0;
      R0 = DM(63, I5);
      R1 = DM(21, I2);
      F0 = F0 - F1;
      R1 = 0x3da3d70a;                  // 0.07999999821186066
      F0 = F0 * F1;
      R1 = DM(21, I2);
      F0 = F1 + F0;
      DM(21, I2) = R0;
      R0 = DM(20, I2);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(15, I5);
      F0 = F0 + F1;
      R1 = DM(21, I2);
      F0 = F1 * F0;
      R1 = DM(-27, I5);
      F0 = F0 * F1;
      R1 = 0x3dcccccd;                  // 0.10000000149011612
      F0 = F0 * F1;
      R1 = DM(118, I5);
      F0 = F1 + F0;
      DM(118, I5) = R0;
      R0 = DM(-33, I5);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x40200000;                  // 2.5
      F0 = F0 * F1;
      DM(17, I5) = R0;
      R1 = DM(30, I2);
      COMP(F0, F1);
      IF LE JUMP 0x825696;                   // -> wr_uslt_else_581.
      R0 = 0x3c23d70a;                  // 0.009999999776482582
      DM(48, I5) = R0;
      JUMP 0x82569b;                         // -> wr_uslt_fi_582.
.GLOBAL wr_uslt_else_581.;
wr_uslt_else_581.:
      R0 = 0x3a1d4952;                  // 0.0006000000284984708
      DM(48, I5) = R0;
.GLOBAL wr_uslt_fi_582.;
wr_uslt_fi_582.:
      R0 = DM(17, I5);
      R1 = DM(30, I2);
      F0 = F0 - F1;
      R1 = DM(48, I5);
      F0 = F0 * F1;
      R1 = DM(30, I2);
      F0 = F1 + F0;
      DM(30, I2) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x8256b5;                   // -> wr_uslt_else_583.
      R0 = 0x3f800000;                  // 1.0
      DM(30, I2) = R0;
.GLOBAL wr_uslt_else_583.;
wr_uslt_else_583.:
.GLOBAL wr_uslt_fi_546.;
wr_uslt_fi_546.:
.GLOBAL wr_uslt_fi_521.;
wr_uslt_fi_521.:
.GLOBAL wr_uslt_fi_503.;
wr_uslt_fi_503.:
      R0 = DM(118, I5);
      DM(120, I5) = R0;
      R0 = DM(61, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x8258bc;                   // -> wr_uslt_else_584.
      R0 = R0 - R0;                     // 0.0
      DM(94, I5) = R0;
      R0 = DM(63, I5);
      R1 = DM(95, I5);
      F0 = F0 * F1;
      DM(64, I5) = R0;
      R0 = DM(76, I5);
      R0 = PASS R0;
      IF NE JUMP 0x8256e5;                   // -> wr_uslt_else_585.
      R0 = DM(120, I5);
      R1 = 0x3cf5c28f;                  // 0.029999999329447746
      F0 = F0 * F1;
      R1 = DM(-3, I5);
      F0 = F0 * F1;
      DM(71, I5) = R0;
      JUMP 0x8256ee;                         // -> wr_uslt_fi_586.
.GLOBAL wr_uslt_else_585.;
wr_uslt_else_585.:
      R0 = DM(19, I5);
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F0 * F1;
      DM(71, I5) = R0;
.GLOBAL wr_uslt_fi_586.;
wr_uslt_fi_586.:
      R0 = R0 - R0;                     // 0
      DM(102, I5) = R0;
      R0 = DM(40, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x82571f;                   // -> wr_uslt_else_587.
      R0 = DM(97, I5);
      R1 = 0x6;
      COMP(R0, R1);
      IF GE JUMP 0x82571f;                   // -> wr_uslt_else_588.
      R0 = 0x1;
      DM(102, I5) = R0;
      R0 = DM(97, I5);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(69, I0) = R0;
      R0 = DM(69, I0);
      R1 = 0x3e2aaaab;                  // 0.1666666716337204
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(84, I0) = R0;
.GLOBAL wr_uslt_else_588.;
wr_uslt_else_588.:
.GLOBAL wr_uslt_else_587.;
wr_uslt_else_587.:
      R0 = DM(61, I5);
      DM(4, I5) = R0;
      R11 = -0x6efffb0c;
.GLOBAL wr_uslt_vloop_589.;
wr_uslt_vloop_589.:
      I3 = R11;
      R1 = DM(0, I3);
      R2 = TRUNC F1;
      R12 = R12 - R12;                  // 0
      F3 = FLOAT R2 BY R12;
      F4 = F1 - F3;
      R5 = DM(64, I3);
      R5 = R5 - R2;
      R12 = 0x400;
      R5 = PASS R5;
      IF GE JUMP 0x82573d;                   // -> wr_uslt_else_590.
      R5 = R12 + R5;
.GLOBAL wr_uslt_else_590.;
wr_uslt_else_590.:
      R7 = DM(16, I3);
      R8 = LSHIFT R5 BY 2;
      R8 = R8 + R7;
      I1 = R8;
      R9 = DM(0, I1);
      R0 = DM(97, I5);
      R0 = PASS R0;
      IF NE JUMP 0x825765;                   // -> wr_uslt_else_591.
      R13 = 0x1;
      R6 = R5 - R13;
      R6 = PASS R6;
      IF GE JUMP 0x82575a;                   // -> wr_uslt_else_592.
      R12 = 0x400;
      R6 = R12 + R6;
.GLOBAL wr_uslt_else_592.;
wr_uslt_else_592.:
      R8 = LSHIFT R6 BY 2;
      R8 = R8 + R7;
      I1 = R8;
      R10 = DM(0, I1);
      JUMP 0x825768;                         // -> wr_uslt_fi_593.
.GLOBAL wr_uslt_else_591.;
wr_uslt_else_591.:
      R10 = DM(80, I3);
.GLOBAL wr_uslt_fi_593.;
wr_uslt_fi_593.:
      DM(80, I3) = R9;
      F10 = F10 - F9;
      F10 = F10 * F4;
      F9 = F9 + F10;
      DM(68, I5) = R9;
      R0 = DM(32, I3);
      F1 = F9 - F0;
      R2 = DM(53, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(32, I3) = R0;
      R2 = 0x3f7ef9db;                  // 0.9959999918937683
      F1 = F0 * F2;
      R0 = DM(55, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82578d;                   // -> wr_uslt_else_594.
      R2 = -0x40800000;                 // -1.0
      F1 = F1 * F2;
      JUMP 0x82579e;                         // -> wr_uslt_fi_595.
.GLOBAL wr_uslt_else_594.;
wr_uslt_else_594.:
      R3 = DM(48, I3);
      F4 = F1 - F3;
      R5 = DM(56, I3);
      R6 = 0x3f7eb852;                  // 0.9950000047683716
      F5 = F5 * F6;
      F4 = F4 + F5;
      DM(48, I3) = R1;
      DM(56, I3) = R4;
      F1 = PASS F4;
.GLOBAL wr_uslt_fi_595.;
wr_uslt_fi_595.:
      R0 = DM(76, I5);
      R12 = 0x1;
      COMP(R0, R12);
      IF NE JUMP 0x825819;                   // -> wr_uslt_else_596.
      R4 = DM(40, I3);
      R5 = DM(8, I3);
      F5 = F5 - F4;
      R6 = DM(-23, I5);
      F5 = F5 * F6;
      F4 = F4 + F5;
      DM(40, I3) = R4;
      F5 = F4 - F1;
      R6 = DM(99, I5);
      F6 = F5 * F6;
      R7 = 0x7fffffff;
      R6 = R6 AND R7;
      R7 = DM(65, I5);
      F6 = F6 + F7;
      F7 = F6 * F6;
      F7 = F7 * F7;
      R8 = 0x3f800000;                  // 1.0
      COMP(F7, F8);
      IF LE JUMP 0x8257e2;                   // -> wr_uslt_else_597.
      R12 = 0x7ef311c7;
      R8 = R12 - R7;
      F6 = F7 * F8;
      R12 = 0x40000000;                 // 2.0
      F6 = F12 - F6;
      F8 = F8 * F6;
      F6 = F7 * F8;
      F6 = F12 - F6;
      F8 = F8 * F6;
      F6 = F7 * F8;
      F6 = F12 - F6;
      F8 = F8 * F6;
.GLOBAL wr_uslt_else_597.;
wr_uslt_else_597.:
      R6 = 0x3f800000;                  // 1.0
      F6 = F6 - F8;
      R7 = DM(64, I5);
      F6 = F7 * F6;
      R7 = 0x3d4ccccd;                  // 0.05000000074505806
      F6 = F6 * F7;
      F7 = F5 * F8;
      F3 = F7 + F6;
      R0 = DM(0, I5);
      R0 = PASS R0;
      IF NE JUMP 0x825808;                   // -> wr_uslt_else_598.
      R7 = 0x7fffffff;
      R7 = R4 AND R7;
      R8 = 0x42700000;                  // 60.0
      F7 = F7 * F8;
      R8 = 0x3f800000;                  // 1.0
      F7 = MIN(F7, F8);
      F3 = F3 * F7;
.GLOBAL wr_uslt_else_598.;
wr_uslt_else_598.:
      R0 = DM(102, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x825816;                   // -> wr_uslt_else_599.
      R7 = DM(24, I3);
      R8 = DM(84, I0);
      F7 = F7 * F8;
      F3 = F3 + F7;
.GLOBAL wr_uslt_else_599.;
wr_uslt_else_599.:
      JUMP 0x82581c;                         // -> wr_uslt_fi_600.
.GLOBAL wr_uslt_else_596.;
wr_uslt_else_596.:
      R3 = DM(71, I5);
.GLOBAL wr_uslt_fi_600.;
wr_uslt_fi_600.:
      R0 = DM(105, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82584f;                   // -> wr_uslt_else_601.
      R4 = DM(72, I3);
      R5 = DM(78, I5);
      COMP(R4, R5);
      IF GE JUMP 0x82584f;                   // -> wr_uslt_else_602.
      R4 = R4 + 1;
      DM(72, I3) = R4;
      R4 = PASS R4;
      IF LE JUMP 0x82584f;                   // -> wr_uslt_else_603.
      R12 = R12 - R12;                  // 0
      F5 = FLOAT R4 BY R12;
      R6 = 0x40490fdb;                  // 3.1415927410125732
      F5 = F6 * F5;
      R6 = DM(90, I5);
      F5 = F5 * F6;
      F0 = PASS F5;
      I12 = 0x825848;                        // return address - 1: wr_uslt_ret_604. - 1
      JUMP 0x825f3c;                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_604.;
wr_uslt_ret_604.:
      R6 = DM(92, I5);
      F0 = F6 * F0;
      F3 = F3 + F0;
.GLOBAL wr_uslt_else_603.;
wr_uslt_else_603.:
.GLOBAL wr_uslt_else_602.;
wr_uslt_else_602.:
.GLOBAL wr_uslt_else_601.;
wr_uslt_else_601.:
      F4 = F1 + F3;
      R5 = -0x40000000;                 // -2.0
      F4 = MAX(F4, F5);
      R5 = 0x40000000;                  // 2.0
      F4 = MIN(F4, F5);
      R5 = DM(64, I3);
      R8 = LSHIFT R5 BY 2;
      R7 = DM(16, I3);
      R8 = R8 + R7;
      I1 = R8;
      DM(0, I1) = R4;
      R5 = R5 + 1;
      R12 = 0x400;
      COMP(R5, R12);
      IF LT JUMP 0x825870;                   // -> wr_uslt_else_605.
      R5 = R5 - R5;                     // 0
.GLOBAL wr_uslt_else_605.;
wr_uslt_else_605.:
      DM(64, I3) = R5;
      R5 = DM(94, I5);
      R6 = DM(68, I5);
      F5 = F5 + F6;
      DM(94, I5) = R5;
      R12 = 0x4;
      R11 = R11 + R12;
      R0 = DM(4, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(4, I5) = R0;
      IF NE JUMP 0x825726;                   // -> wr_uslt_vloop_589.
      R0 = DM(66, I2);
      R0 = PASS R0;
      IF NE JUMP 0x8258a7;                   // -> wr_uslt_else_606.
      R0 = DM(94, I5);
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F0 * F1;
      R1 = DM(114, I5);
      F0 = F0 * F1;
      R1 = DM(118, I5);
      F0 = F1 + F0;
      DM(118, I5) = R0;
      JUMP 0x8258bc;                         // -> wr_uslt_fi_607.
.GLOBAL wr_uslt_else_606.;
wr_uslt_else_606.:
      R0 = DM(118, I5);
      R1 = DM(119, I5);
      F0 = F0 * F1;
      R1 = DM(94, I5);
      R2 = 0x3fcccccd;                  // 1.600000023841858
      F1 = F1 * F2;
      R2 = DM(57, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(118, I5) = R0;
.GLOBAL wr_uslt_fi_607.;
wr_uslt_fi_607.:
.GLOBAL wr_uslt_else_584.;
wr_uslt_else_584.:
      R0 = DM(66, I2);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x825916;                   // -> wr_uslt_else_608.
      I12 = 0x8258ca;                        // return address - 1: wr_uslt_ret_609. - 1
      JUMP 0x825e67;                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_609.;
wr_uslt_ret_609.:
      R12 = 0x3f000000;                 // 0.5
      F0 = F0 * F12;
      F1 = F0 + F12;
      R2 = DM(20, I2);
      R3 = 0x7fffffff;
      R2 = R2 AND R3;
      R3 = 0x41000000;                  // 8.0
      F2 = F2 * F3;
      R3 = 0x3e4ccccd;                  // 0.20000000298023224
      F2 = F2 + F3;
      R3 = DM(73, I5);
      F2 = F3 * F2;
      COMP(F1, F2);
      IF GE JUMP 0x8258f4;                   // -> wr_uslt_else_610.
      R3 = DM(54, I2);
      R4 = DM(63, I0);
      F3 = F3 + F4;
      R4 = 0x3fc00000;                  // 1.5
      F3 = MIN(F3, F4);
      DM(54, I2) = R3;
.GLOBAL wr_uslt_else_610.;
wr_uslt_else_610.:
      R3 = DM(54, I2);
      R4 = DM(-14, I5);
      F3 = F3 * F4;
      DM(54, I2) = R3;
      R1 = DM(63, I5);
      R4 = DM(21, I2);
      F5 = F1 - F4;
      R6 = DM(36, I5);
      F5 = F5 * F6;
      F4 = F4 + F5;
      DM(21, I2) = R4;
      F4 = F4 * F3;
      R5 = 0x3df5c28f;                  // 0.11999999731779099
      F4 = F4 * F5;
      R5 = DM(31, I5);
      F4 = F4 * F5;
      R1 = DM(118, I5);
      F1 = F1 + F4;
      DM(118, I5) = R1;
.GLOBAL wr_uslt_else_608.;
wr_uslt_else_608.:
      R0 = DM(18, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82597e;                   // -> wr_uslt_else_611.
      R0 = DM(-29, I0);
      R1 = 0x3e800000;                  // 0.25
      COMP(F0, F1);
      IF LE JUMP 0x82597e;                   // -> wr_uslt_else_612.
      I12 = 0x82592a;                        // return address - 1: wr_uslt_ret_613. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_613.;
wr_uslt_ret_613.:
      R12 = 0x3f000000;                 // 0.5
      F0 = F0 * F12;
      F1 = F0 + F12;
      R2 = DM(20, I2);
      R3 = 0x7fffffff;
      R2 = R2 AND R3;
      R3 = 0x41000000;                  // 8.0
      F2 = F2 * F3;
      R3 = 0x3dcccccd;                  // 0.10000000149011612
      F2 = F2 + F3;
      R3 = DM(73, I5);
      F2 = F3 * F2;
      COMP(F1, F2);
      IF GE JUMP 0x825954;                   // -> wr_uslt_else_614.
      R3 = DM(39, I2);
      R4 = DM(63, I0);
      F3 = F3 + F4;
      R4 = 0x3fc00000;                  // 1.5
      F3 = MIN(F3, F4);
      DM(39, I2) = R3;
.GLOBAL wr_uslt_else_614.;
wr_uslt_else_614.:
      R3 = DM(39, I2);
      R4 = DM(-14, I5);
      F3 = F3 * F4;
      DM(39, I2) = R3;
      R1 = DM(63, I5);
      R4 = DM(38, I2);
      F5 = F1 - F4;
      R6 = DM(36, I5);
      F5 = F5 * F6;
      F4 = F4 + F5;
      DM(38, I2) = R4;
      F4 = F4 * F3;
      R5 = 0x3df5c28f;                  // 0.11999999731779099
      F4 = F4 * F5;
      R5 = DM(31, I5);
      F4 = F4 * F5;
      R5 = DM(98, I0);
      F4 = F4 * F5;
      R5 = 0x3faaaaab;                  // 1.3333333730697632
      F4 = F4 * F5;
      R1 = DM(118, I5);
      F1 = F1 + F4;
      DM(118, I5) = R1;
.GLOBAL wr_uslt_else_612.;
wr_uslt_else_612.:
.GLOBAL wr_uslt_else_611.;
wr_uslt_else_611.:
      R0 = DM(118, I5);
      R1 = R1 - R1;                     // 0.0
      R2 = DM(72, I2);
      R3 = DM(73, I2);
      R4 = DM(341, I5);
      R5 = DM(345, I5);
      F6 = F4 * F2;
      F7 = F5 * F3;
      F6 = F6 - F7;
      R7 = 0x3c449ba6;                  // 0.012000000104308128
      F7 = F0 * F7;
      F6 = F6 + F7;
      F7 = F5 * F2;
      F8 = F4 * F3;
      F7 = F7 + F8;
      DM(72, I2) = R6;
      DM(73, I2) = R7;
      F1 = F1 + F7;
      R2 = DM(74, I2);
      R3 = DM(75, I2);
      R4 = DM(342, I5);
      R5 = DM(346, I5);
      F6 = F4 * F2;
      F7 = F5 * F3;
      F6 = F6 - F7;
      R7 = 0x3c09a027;                  // 0.00839999970048666
      F7 = F0 * F7;
      F6 = F6 + F7;
      F7 = F5 * F2;
      F8 = F4 * F3;
      F7 = F7 + F8;
      DM(74, I2) = R6;
      DM(75, I2) = R7;
      F1 = F1 + F7;
      R2 = DM(76, I2);
      R3 = DM(77, I2);
      R4 = DM(343, I5);
      R5 = DM(347, I5);
      F6 = F4 * F2;
      F7 = F5 * F3;
      F6 = F6 - F7;
      R7 = 0x3bb0f27c;                  // 0.005400000140070915
      F7 = F0 * F7;
      F6 = F6 + F7;
      F7 = F5 * F2;
      F8 = F4 * F3;
      F7 = F7 + F8;
      DM(76, I2) = R6;
      DM(77, I2) = R7;
      F1 = F1 + F7;
      R2 = DM(78, I2);
      R3 = DM(79, I2);
      R4 = DM(344, I5);
      R5 = DM(348, I5);
      F6 = F4 * F2;
      F7 = F5 * F3;
      F6 = F6 - F7;
      R7 = 0x3b449ba6;                  // 0.003000000026077032
      F7 = F0 * F7;
      F6 = F6 + F7;
      F7 = F5 * F2;
      F8 = F4 * F3;
      F7 = F7 + F8;
      DM(78, I2) = R6;
      DM(79, I2) = R7;
      F1 = F1 + F7;
      R2 = DM(-9, I5);
      F2 = F2 * F1;
      R3 = 0x3fc00000;                  // 1.5
      F2 = F2 * F3;
      F0 = F0 + F2;
      R2 = DM(22, I2);
      R3 = DM(23, I2);
      F4 = F0 - F3;
      R5 = DM(20, I5);
      F5 = F5 * F2;
      R6 = DM(21, I5);
      F7 = F6 * F4;
      F5 = F5 + F7;
      F7 = F6 * F2;
      F7 = F3 + F7;
      R8 = DM(22, I5);
      F8 = F8 * F4;
      F7 = F7 + F8;
      R8 = 0x40000000;                  // 2.0
      F9 = F8 * F5;
      F9 = F9 - F2;
      DM(22, I2) = R9;
      F9 = F8 * F7;
      F9 = F9 - F3;
      DM(23, I2) = R9;
      R2 = DM(29, I5);
      F0 = F0 * F2;
      R2 = DM(30, I5);
      F5 = F5 * F2;
      R2 = 0x3fe66666;                  // 1.7999999523162842
      F5 = F5 * F2;
      F0 = F0 + F5;
      R2 = DM(19, I5);
      R3 = 0x7fffffff;
      R2 = R2 AND R3;
      R3 = 0x40800000;                  // 4.0
      F2 = F2 * F3;
      R3 = 0x3f800000;                  // 1.0
      F2 = MIN(F2, F3);
      R3 = DM(24, I2);
      R4 = 0x3ac49ba6;                  // 0.001500000013038516
      COMP(F2, F3);
      IF LE JUMP 0x825a5f;                   // -> wr_uslt_else_615.
      R4 = 0x3ca3d70a;                  // 0.019999999552965164
.GLOBAL wr_uslt_else_615.;
wr_uslt_else_615.:
      F5 = F2 - F3;
      F5 = F5 * F4;
      F3 = F3 + F5;
      DM(24, I2) = R3;
      R2 = DM(25, I2);
      R3 = DM(107, I5);
      F3 = F3 - F2;
      R4 = DM(81, I5);
      F3 = F3 * F4;
      F2 = F2 + F3;
      DM(25, I2) = R2;
      DM(-26, I5) = R2;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F0 * F1;
      I12 = 0x825a7d;                        // return address - 1: wr_uslt_ret_616. - 1
      JUMP 0x825fa4;                         // -> wr_uslt_sub_tanh.
.GLOBAL wr_uslt_ret_616.;
wr_uslt_ret_616.:
      R1 = DM(-26, I5);
      F0 = F0 * F1;
      R1 = DM(23, I5);
      R1 = PASS R1;
      IF EQ JUMP 0x825a98;                   // -> wr_uslt_else_617.
      R1 = DM(97, I5);
      R1 = R1 + 1;
      R12 = R12 - R12;                  // 0
      F1 = FLOAT R1 BY R12;
      R2 = 0x3d000000;                  // 0.03125
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 - F1;
      F0 = F0 * F1;
.GLOBAL wr_uslt_else_617.;
wr_uslt_else_617.:
      R12 = DM(66, I5);
      I3 = R12;
      DM(0, I3) = R0;
      R1 = 0x7f800000;
      R2 = R0 AND R1;
      COMP(R2, R1);
      IF NE JUMP 0x825aad;                   // -> wr_uslt_else_618.
      R3 = 0x1;
      DM(64, I0) = R3;
.GLOBAL wr_uslt_else_618.;
wr_uslt_else_618.:
      R13 = DM(66, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(66, I5) = R13;
      R9 = DM(97, I5);
      R12 = 0x1;
      R9 = R12 + R9;
      DM(97, I5) = R9;
      JUMP 0x825ae9;                         // -> wr_uslt_fi_619.
.GLOBAL wr_uslt_else_472.;
wr_uslt_else_472.:
      R0 = DM(40, I0);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      DM(40, I0) = R0;
      R0 = DM(40, I0);
      R12 = DM(66, I5);
      I3 = R12;
      DM(0, I3) = R0;
      R13 = DM(66, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(66, I5) = R13;
      R9 = DM(97, I5);
      R12 = 0x1;
      R9 = R12 + R9;
      DM(97, I5) = R9;
.GLOBAL wr_uslt_fi_619.;
wr_uslt_fi_619.:
      R0 = DM(2, I5);
      R0 = R0 - 1;
      DM(2, I5) = R0;
      IF NE JUMP 0x824808;                   // -> wr_uslt_loop_468.
      R12 = -0x6efffd1c;
      I4 = R12;
      R12 = DM(112, I5);
      I1 = R12;
      R10 = 0x42;
      R11 = 0x1;
.GLOBAL wr_uslt_loop_620.;
wr_uslt_loop_620.:
      R0 = DM(I4, M6);
      R13 = DM(I4, M6);
      DM(I1, M6) = F0;
      R10 = R10 - R11, DM(I1, M6) = R13;
      IF NE JUMP 0x825aff;                   // -> wr_uslt_loop_620.
      R12 = DM(112, I5);
      I2 = R12;
      DM(113, I5) = R12;
      R0 = DM(9, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x825b34;                   // -> wr_uslt_else_621.
      R8 = DM(220, I2);
      R12 = 0x1;
      R8 = R12 + R8;
      DM(220, I2) = R8;
      R0 = DM(220, I2);
      R1 = 0x40000000;
      COMP(R0, R1);
      IF LT JUMP 0x825b31;                   // -> wr_uslt_else_622.
      R0 = 0x1;
      DM(6, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(8, I2) = R0;
.GLOBAL wr_uslt_else_622.;
wr_uslt_else_622.:
      JUMP 0x825b38;                         // -> wr_uslt_fi_623.
.GLOBAL wr_uslt_else_621.;
wr_uslt_else_621.:
      R0 = R0 - R0;                     // 0
      DM(220, I2) = R0;
.GLOBAL wr_uslt_fi_623.;
wr_uslt_fi_623.:
      R12 = DM(112, I5);
      R0 = 0x210;
      R12 = R12 + R0;
      I1 = R12;
      R12 = -0x6efffa8c;
      I4 = R12;
      R0 = 0x10;
      DM(2, I5) = R0;
.GLOBAL wr_uslt_loop_624.;
wr_uslt_loop_624.:
      R0 = DM(I4, M6);
      DM(I1, M6) = F0;
      R0 = DM(2, I5);
      R0 = R0 - 1;
      DM(2, I5) = R0;
      IF NE JUMP 0x825b49;                   // -> wr_uslt_loop_624.
      R12 = DM(112, I5);
      R0 = 0x270;
      R12 = R12 + R0;
      I1 = R12;
      R12 = -0x6efffa4c;
      I4 = R12;
      R0 = 0x10;
      DM(2, I5) = R0;
.GLOBAL wr_uslt_loop_625.;
wr_uslt_loop_625.:
      R0 = DM(I4, M6);
      DM(I1, M6) = F0;
      R0 = DM(2, I5);
      R0 = R0 - 1;
      DM(2, I5) = R0;
      IF NE JUMP 0x825b64;                   // -> wr_uslt_loop_625.
      R12 = DM(112, I5);
      R0 = 0x350;
      R12 = R12 + R0;
      I1 = R12;
      R12 = -0x6efffa0c;
      I4 = R12;
      R0 = 0x8;
      DM(2, I5) = R0;
.GLOBAL wr_uslt_loop_626.;
wr_uslt_loop_626.:
      R0 = DM(I4, M6);
      DM(I1, M6) = F0;
      R0 = DM(2, I5);
      R0 = R0 - 1;
      DM(2, I5) = R0;
      IF NE JUMP 0x825b7f;                   // -> wr_uslt_loop_626.
      R12 = DM(112, I5);
      R0 = 0x330;
      R12 = R12 + R0;
      I1 = R12;
      R12 = -0x6efff9ec;
      I4 = R12;
      R0 = 0x8;
      DM(2, I5) = R0;
.GLOBAL wr_uslt_loop_627.;
wr_uslt_loop_627.:
      R0 = DM(I4, M6);
      DM(I1, M6) = F0;
      R0 = DM(2, I5);
      R0 = R0 - 1;
      DM(2, I5) = R0;
      IF NE JUMP 0x825b9a;                   // -> wr_uslt_loop_627.
      R12 = DM(112, I5);
      I3 = R12;
      R12 = -0x6efffb0c;
      I4 = R12;
      R0 = DM(64, I0);
      R0 = PASS R0;
      IF EQ JUMP 0x825c24;                   // -> wr_uslt_else_628.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_uslt_loop_629.;
wr_uslt_loop_629.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x825bc9;                   // -> wr_uslt_loop_629.
      R0 = DM(222, I2);
      DM(0x26fe94) = R0;
      R12 = DM(112, I5);
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0xdd;
.GLOBAL wr_uslt_loop_630.;
wr_uslt_loop_630.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x825bdc;                   // -> wr_uslt_loop_630.
      R0 = 0x3f800000;                  // 1.0
      DM(60, I2) = R0;
      DM(62, I2) = R0;
      R0 = 0x42dc0000;                  // 110.0
      DM(61, I2) = R0;
      R0 = 0x1;
      DM(6, I2) = R0;
      R9 = DM(0x26fc04);
      R12 = 0x2545f491;
      R0 = R12 + R9;
      R12 = 0x1;
      R0 = R0 OR R12;
      DM(4, I2) = R0;
      R12 = 0x7;
      R1 = R0 * R12 (SSI);
      R12 = 0x1;
      R1 = R1 OR R12;
      DM(5, I2) = R1;
      R0 = 0x53494c54;
      DM(3, I2) = R0;
      R1 = 0x1;
      R9 = DM(0x26fc04);
      R1 = LSHIFT R1 BY R9;
      R0 = DM(0x26fe94);
      R0 = R0 AND R1;
      IF EQ JUMP 0x825c1e;                   // -> wr_uslt_else_631.
      R0 = 0x3000;
      DM(8, I2) = R0;
.GLOBAL wr_uslt_else_631.;
wr_uslt_else_631.:
      R0 = R0 - R0;                     // 0
      DM(8, I2) = R0;
      DM(222, I2) = R0;
.GLOBAL wr_uslt_else_628.;
wr_uslt_else_628.:
      R0 = DM(13, I2);
      R0 = PASS R0;
      IF NE JUMP 0x825c37;                   // -> wr_uslt_else_632.
      R0 = DM(25, I2);
      R1 = 0x38d1b717;                  // 9.999999747378752e-05
      COMP(F0, F1);
      IF GE JUMP 0x825c37;                   // -> wr_uslt_else_633.
      R0 = 0x1;
      DM(6, I2) = R0;
.GLOBAL wr_uslt_else_633.;
wr_uslt_else_633.:
.GLOBAL wr_uslt_else_632.;
wr_uslt_else_632.:
      I12 = DM(-63, I5);
      JUMP (M14, I12);
.GLOBAL wr_uslt_rt_s_wand1_1.;
wr_uslt_rt_s_wand1_1.:
      DM(-62, I5) = I12;                // the return address, in its own word
      R0 = DM(116, I5);
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 * F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = MIN(F1, F0);
      DM(-0x6fffc788) = R0;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825c56;                        // return address - 1: wr_uslt_ret_634. - 1
      JUMP 0x825e67;                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_634.;
wr_uslt_ret_634.:
      R1 = 0x3fd9999a;                  // 1.7000000476837158
      F0 = F0 * F1;
      R1 = DM(1, I0);
      F0 = F0 - F1;
      R1 = DM(-0x6fffc788);
      F0 = F0 * F1;
      R1 = DM(1, I0);
      F0 = F1 + F0;
      DM(1, I0) = R0;
      R1 = DM(0, I0);
      F0 = F0 - F1;
      R1 = DM(116, I5);
      R2 = 0x3a2ec33e;                  // 0.0006666666595265269
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = MIN(F2, F1);
      F0 = F0 * F1;
      R1 = DM(0, I0);
      F0 = F1 + F0;
      DM(0, I0) = R0;
      I12 = DM(-62, I5);
      JUMP (M14, I12);
.GLOBAL wr_uslt_rt_s_crv.;
wr_uslt_rt_s_crv.:
      DM(-61, I5) = I12;                // the return address, in its own word
      R0 = DM(-28, I0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP 0x825c91;                   // -> wr_uslt_else_635.
      R0 = R0 - R0;                     // 0.0
      DM(-24, I0) = R0;
      JUMP 0x825cf5;                         // -> wr_uslt_fi_636.
.GLOBAL wr_uslt_else_635.;
wr_uslt_else_635.:
      R0 = DM(-28, I0);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x825ca2;                   // -> wr_uslt_else_637.
      R0 = 0x3f800000;                  // 1.0
      DM(-24, I0) = R0;
      JUMP 0x825cf5;                         // -> wr_uslt_fi_638.
.GLOBAL wr_uslt_else_637.;
wr_uslt_else_637.:
      R0 = DM(69, I2);
      R0 = PASS R0;
      IF NE JUMP 0x825cbf;                   // -> wr_uslt_else_639.
      R0 = DM(-28, I0);
      R1 = DM(-28, I0);
      F0 = F0 * F1;
      R1 = 0x40000000;                  // 2.0
      R2 = DM(-28, I0);
      F1 = F1 * F2;
      R2 = 0x40400000;                  // 3.0
      F1 = F2 - F1;
      F0 = F0 * F1;
      DM(-24, I0) = R0;
      JUMP 0x825cf5;                         // -> wr_uslt_fi_640.
.GLOBAL wr_uslt_else_639.;
wr_uslt_else_639.:
      R0 = DM(69, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x825cf1;                   // -> wr_uslt_else_641.
      R0 = DM(-28, I0);
      DM(79, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP 0x825cd8;                   // -> wr_uslt_else_642.
      R0 = R0 - R0;                     // 0.0
      DM(-24, I0) = R0;
      JUMP 0x825cee;                         // -> wr_uslt_fi_643.
.GLOBAL wr_uslt_else_642.;
wr_uslt_else_642.:
      R0 = DM(79, I5);
      I12 = 0x825ce0;                        // return address - 1: wr_uslt_ret_644. - 1
      JUMP 0x825e8a;                         // -> wr_uslt_sub_s_log2.
.GLOBAL wr_uslt_ret_644.;
wr_uslt_ret_644.:
      R1 = 0x40200000;                  // 2.5
      F0 = F1 * F0;
      I12 = 0x825ceb;                        // return address - 1: wr_uslt_ret_645. - 1
      JUMP 0x825e24;                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_645.;
wr_uslt_ret_645.:
      DM(-24, I0) = R0;
.GLOBAL wr_uslt_fi_643.;
wr_uslt_fi_643.:
      JUMP 0x825cf5;                         // -> wr_uslt_fi_646.
.GLOBAL wr_uslt_else_641.;
wr_uslt_else_641.:
      R0 = DM(-28, I0);
      DM(-24, I0) = R0;
.GLOBAL wr_uslt_fi_646.;
wr_uslt_fi_646.:
.GLOBAL wr_uslt_fi_640.;
wr_uslt_fi_640.:
.GLOBAL wr_uslt_fi_638.;
wr_uslt_fi_638.:
.GLOBAL wr_uslt_fi_636.;
wr_uslt_fi_636.:
      I12 = DM(-61, I5);
      JUMP (M14, I12);
.GLOBAL wr_uslt_rt_s_wand2_1.;
wr_uslt_rt_s_wand2_1.:
      DM(-60, I5) = I12;                // the return address, in its own word
      R0 = DM(116, I5);
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 * F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = MIN(F1, F0);
      DM(-0x6fffc788) = R0;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825d14;                        // return address - 1: wr_uslt_ret_647. - 1
      JUMP 0x825efa;                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_647.;
wr_uslt_ret_647.:
      R1 = 0x3fd9999a;                  // 1.7000000476837158
      F0 = F0 * F1;
      R1 = DM(1, I0);
      F0 = F0 - F1;
      R1 = DM(-0x6fffc788);
      F0 = F0 * F1;
      R1 = DM(1, I0);
      F0 = F1 + F0;
      DM(1, I0) = R0;
      R1 = DM(0, I0);
      F0 = F0 - F1;
      R1 = DM(116, I5);
      R2 = 0x3a2ec33e;                  // 0.0006666666595265269
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = MIN(F2, F1);
      F0 = F0 * F1;
      R1 = DM(0, I0);
      F0 = F1 + F0;
      DM(0, I0) = R0;
      I12 = DM(-60, I5);
      JUMP (M14, I12);
.GLOBAL wr_uslt_rt_s_wand1_8.;
wr_uslt_rt_s_wand1_8.:
      DM(-59, I5) = I12;                // the return address, in its own word
      R0 = DM(116, I5);
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 * F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = MIN(F1, F0);
      DM(-0x6fffc788) = R0;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825d5b;                        // return address - 1: wr_uslt_ret_648. - 1
      JUMP 0x825e67;                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_648.;
wr_uslt_ret_648.:
      R1 = 0x3fd9999a;                  // 1.7000000476837158
      F0 = F0 * F1;
      R1 = DM(8, I0);
      F0 = F0 - F1;
      R1 = DM(-0x6fffc788);
      F0 = F0 * F1;
      R1 = DM(8, I0);
      F0 = F1 + F0;
      DM(8, I0) = R0;
      R1 = DM(0, I0);
      F0 = F0 - F1;
      R1 = DM(116, I5);
      R2 = 0x3a2ec33e;                  // 0.0006666666595265269
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = MIN(F2, F1);
      F0 = F0 * F1;
      R1 = DM(0, I0);
      F0 = F1 + F0;
      DM(0, I0) = R0;
      I12 = DM(-59, I5);
      JUMP (M14, I12);
.GLOBAL wr_uslt_rt_s_rd.;
wr_uslt_rt_s_rd.:
      DM(-58, I5) = I12;                // the return address, in its own word
      R0 = DM(84, I5);
      R1 = TRUNC F0;
      R12 = R12 - R12;                  // 0
      F2 = FLOAT R1 BY R12;
      F0 = F0 - F2;
      DM(89, I5) = R0;
      R9 = DM(83, I5);
      R9 = R9 - R1;
      R12 = DM(82, I5);
      R9 = PASS R9;
      IF GE JUMP 0x825da2;                   // -> wr_uslt_else_649.
      R9 = R12 + R9;
.GLOBAL wr_uslt_else_649.;
wr_uslt_else_649.:
      R13 = 0x1;
      R10 = R9 - R13;
      R10 = PASS R10;
      IF GE JUMP 0x825daf;                   // -> wr_uslt_else_650.
      R12 = DM(82, I5);
      R10 = R12 + R10;
.GLOBAL wr_uslt_else_650.;
wr_uslt_else_650.:
      R11 = DM(50, I5);
      R12 = DM(51, I5);
      R12 = LSHIFT R12 BY 2;
      R11 = R12 + R11;
      R12 = LSHIFT R9 BY 2;
      R12 = R12 + R11;
      I1 = R12;
      R3 = DM(0, I1);
      R12 = LSHIFT R10 BY 2;
      R12 = R12 + R11;
      I1 = R12;
      R4 = DM(0, I1);
      F4 = F4 - F3;
      R5 = DM(89, I5);
      F4 = F4 * F5;
      F3 = F3 + F4;
      DM(85, I5) = R3;
      I12 = DM(-58, I5);
      JUMP (M14, I12);
.GLOBAL wr_uslt_rt_s_bowk.;
wr_uslt_rt_s_bowk.:
      DM(-57, I5) = I12;                // the return address, in its own word
      R0 = DM(-13, I5);
      R1 = DM(-11, I5);
      F0 = F0 * F1;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = DM(-12, I5);
      F0 = F0 + F1;
      DM(-6, I5) = R0;
      R1 = DM(-6, I5);
      F0 = F0 * F1;
      DM(-18, I5) = R0;
      R1 = DM(-18, I5);
      F0 = F0 * F1;
      DM(-15, I5) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF GT JUMP 0x825dfe;                   // -> wr_uslt_else_651.
      R0 = 0x3f800000;                  // 1.0
      DM(-10, I5) = R0;
      JUMP 0x825e08;                         // -> wr_uslt_fi_652.
.GLOBAL wr_uslt_else_651.;
wr_uslt_else_651.:
      R0 = DM(-15, I5);
      I12 = 0x825e05;                        // return address - 1: wr_uslt_ret_653. - 1
      JUMP 0x825f1d;                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_653.;
wr_uslt_ret_653.:
      DM(-10, I5) = R0;
.GLOBAL wr_uslt_fi_652.;
wr_uslt_fi_652.:
      I12 = DM(-57, I5);
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_half.;
wr_uslt_sub_half.:
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R0 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x825e1e;                   // -> wr_uslt_else_654.
      R0 = LSHIFT R0 BY -16;
.GLOBAL wr_uslt_else_654.;
wr_uslt_else_654.:
      R12 = 0xffff;
      R0 = R0 AND R12;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_exp2.;
wr_uslt_sub_exp2.:
      F15 = PASS F0;
      R12 = -0x3d380000;                // -100.0
      F15 = MAX(F15, F12);
      R12 = 0x42c80000;                 // 100.0
      F15 = MIN(F15, F12);
      R13 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP 0x825e40;                   // -> wr_uslt_else_655.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_uslt_else_655.;
wr_uslt_else_655.:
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
.GLOBAL wr_uslt_sub_sb1.;
wr_uslt_sub_sb1.:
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
      R12 = -0x1f;
      F15 = FLOAT R15 BY R12;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_s_log2.;
wr_uslt_sub_s_log2.:
      F15 = PASS F0;
      R12 = R12 - R12;                  // 0.0
      COMP(F15, F12);
      IF GT JUMP 0x825e97;                   // -> wr_uslt_else_656.
      R15 = -0x3d040000;                // -126.0
      JUMP 0x825ef6;                         // -> wr_uslt_fi_657.
.GLOBAL wr_uslt_else_656.;
wr_uslt_else_656.:
      R14 = LSHIFT R15 BY -23;
      R13 = 0xff;
      R14 = R14 AND R13;
      R13 = 0x7f;
      R14 = R14 - R13;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R14 BY R12;
      DM(82, I0) = R14;
      R13 = 0x7fffff;
      R15 = R15 AND R13;
      R13 = 0x3f800000;
      R15 = R15 OR R13;
      R12 = 0x3f800000;                 // 1.0
      F13 = F15 + F12;
      F15 = F15 - F12;
      DM(81, I0) = R15;
      R12 = 0x7ef311c7;
      R14 = R12 - R13;
      F15 = F13 * F14;
      R12 = 0x40000000;                 // 2.0
      F15 = F12 - F15;
      F14 = F14 * F15;
      F15 = F13 * F14;
      F15 = F12 - F15;
      F14 = F14 * F15;
      F15 = F13 * F14;
      F15 = F12 - F15;
      F14 = F14 * F15;
      R15 = DM(81, I0);
      F15 = F15 * F14;
      F14 = F15 * F15;
      R13 = 0x3de38e39;                 // 0.1111111119389534
      F13 = F13 * F14;
      R12 = 0x3e124925;                 // 0.1428571492433548
      F13 = F13 + F12;
      F13 = F13 * F14;
      R12 = 0x3e4ccccd;                 // 0.20000000298023224
      F13 = F13 + F12;
      F13 = F13 * F14;
      R12 = 0x3eaaaaab;                 // 0.3333333432674408
      F13 = F13 + F12;
      F13 = F13 * F14;
      R12 = 0x3f800000;                 // 1.0
      F13 = F13 + F12;
      F15 = F15 * F13;
      R12 = 0x4038aa3b;                 // 2.885390043258667
      F15 = F12 * F15;
      R14 = DM(82, I0);
      F15 = F14 + F15;
.GLOBAL wr_uslt_fi_657.;
wr_uslt_fi_657.:
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_sb2.;
wr_uslt_sub_sb2.:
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
      R12 = -0x1f;
      F15 = FLOAT R15 BY R12;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_recip.;
wr_uslt_sub_recip.:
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
.GLOBAL wr_uslt_sub_o_sinf.;
wr_uslt_sub_o_sinf.:
      F15 = PASS F0;
      R12 = 0x3e22f983;                 // 0.15915493667125702
      F14 = F15 * F12;
      R12 = 0x3f000000;                 // 0.5
      F14 = F14 + F12;
      R12 = TRUNC F14;
      R13 = R13 - R13;                  // 0
      F13 = FLOAT R12 BY R13;
      COMP(F14, F13);
      IF GE JUMP 0x825f54;                   // -> wr_uslt_else_658.
      R12 = 0x3f800000;                 // 1.0
      F13 = F13 - F12;
.GLOBAL wr_uslt_else_658.;
wr_uslt_else_658.:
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
      IF LE JUMP 0x825f73;                   // -> wr_uslt_else_659.
      R12 = 0x3f000000;                 // 0.5
      F15 = F12 - F15;
      JUMP 0x825f7f;                         // -> wr_uslt_fi_660.
.GLOBAL wr_uslt_else_659.;
wr_uslt_else_659.:
      R12 = -0x41800000;                // -0.25
      COMP(F15, F12);
      IF GE JUMP 0x825f7f;                   // -> wr_uslt_else_661.
      R12 = -0x41000000;                // -0.5
      F15 = F12 - F15;
.GLOBAL wr_uslt_else_661.;
wr_uslt_else_661.:
.GLOBAL wr_uslt_fi_660.;
wr_uslt_fi_660.:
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
.GLOBAL wr_uslt_sub_tanh.;
wr_uslt_sub_tanh.:
      F15 = PASS F0;
      R12 = -0x3f60f5c3;                // -4.96999979019165
      F15 = MAX(F15, F12);
      R12 = 0x409f0a3d;                 // 4.96999979019165
      F15 = MIN(F15, F12);
      DM(-36, I5) = R15;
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
      R15 = DM(-36, I5);
      F13 = F15 * F13;
      DM(-35, I5) = R13;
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
      R15 = DM(-35, I5);
      F15 = F15 * F14;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_rsqrt.;
wr_uslt_sub_rsqrt.:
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
