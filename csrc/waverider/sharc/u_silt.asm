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
      IF EQ JUMP (PC, 0x1d);                   // -> wr_uslt_else_1.
      R9 = DM(0x26fc04);
      R12 = 0x380;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's SILT voice (area 0)
      DM(-16, I5) = R12;
      DM(-15, I5) = R12;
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
      DM(-16, I5) = R12;
      DM(-15, I5) = R12;
      R9 = DM(0x26fc04);
      R12 = 0xc000;
      R12 = R9 * R12 (SSI);
      R13 = -0x6d000000;
      R12 = R13 + R12;
      DM(-25, I5) = R12;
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
      I12 = 0x82506b;                        // return address - 1: wr_uslt_ret_2. - 1
      JUMP (PC, 0x3ee7);                         // -> wr_uslt_sub_half.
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
      IF EQ JUMP (PC, 0x68);                   // -> wr_uslt_else_3.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      DM(23, I5) = R10;
      R12 = 0x25c48c;
      R7 = R12 + R10;
      R12 = -0x6dffff48;
      I1 = R12;
      R12 = -0x6efffd1c;
      I4 = R12;
      R2 = 0x2;
      R3 = -0x4;
      R6 = 0xff;
      R15 = R15 - R15;                  // 0
      R14 = 0x3f008312;                 // 0.5019999742507935
      R11 = 0x20;
      R13 = 0x1;
.GLOBAL wr_uslt_loop_4.;
wr_uslt_loop_4.:
      R10 = DM(I1, M6);
      R9 = DM(I1, M6);
      R8 = DM(I1, M6);
      R5 = DM(I1, M6);
      R0 = R10 + R7;
      R1 = R0 AND R2;
      R0 = R0 AND R3;
      I3 = R0;
      R4 = DM(0, I3);
      R1 = PASS R1;
      IF EQ JUMP (PC, 0x6);                   // -> wr_uslt_else_5.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_uslt_else_5.;
wr_uslt_else_5.:
      R4 = LSHIFT R4 BY -8;
      R4 = R4 AND R6;
      R4 = MIN(R4, R9);
      R5 = PASS R5;
      IF EQ JUMP (PC, 0x9);                   // -> wr_uslt_else_6.
      F4 = FLOAT R4 BY R15;
      F4 = F4 * F5;
      F4 = F4 + F14;
      R4 = TRUNC F4;
.GLOBAL wr_uslt_else_6.;
wr_uslt_else_6.:
      R8 = PASS R8;
      IF EQ JUMP (PC, 0xb);                   // -> wr_uslt_else_7.
      R4 = R4 * R8 (SSI);
      R4 = LSHIFT R4 BY -7;
      R8 = R8 - R13;
      R4 = MIN(R4, R8);
.GLOBAL wr_uslt_else_7.;
wr_uslt_else_7.:
      F4 = FLOAT R4 BY R15;
      DM(I4, M6) = F4;
      R11 = R11 - R13;
      IF NE JUMP (PC, -0x34);                   // -> wr_uslt_loop_4.
.GLOBAL wr_uslt_else_3.;
wr_uslt_else_3.:
      R0 = DM(3, I2);
      R1 = 0x53494c54;
      COMP(R0, R1);
      IF EQ JUMP (PC, 0x52);                   // -> wr_uslt_else_8.
      R0 = DM(222, I2);
      DM(0x26fe94) = R0;
      R12 = DM(-16, I5);
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0xdd;
.GLOBAL wr_uslt_loop_9.;
wr_uslt_loop_9.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x2);                   // -> wr_uslt_loop_9.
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
      IF EQ JUMP (PC, 0x7);                   // -> wr_uslt_else_10.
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
      IF EQ JUMP (PC, 0xa);                   // -> wr_uslt_else_11.
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      R0 = 0x1;
      DM(6, I2) = R0;
.GLOBAL wr_uslt_else_11.;
wr_uslt_else_11.:
      R0 = DM(21, I0);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xa);                   // -> wr_uslt_else_12.
      R0 = R0 - R0;                     // 0
      DM(223, I2) = R0;
      JUMP (PC, 0x98);                         // -> wr_uslt_fi_13.
.GLOBAL wr_uslt_else_12.;
wr_uslt_else_12.:
      R0 = DM(0, I2);
      R6 = DM(9, I2);
      R0 = R0 OR R6;
      IF EQ JUMP (PC, 0x90);                   // -> wr_uslt_else_14.
      R0 = DM(223, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x76);                   // -> wr_uslt_else_15.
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
      IF NE JUMP (PC, -0x8);                   // -> wr_uslt_loop_16.
      R0 = DM(223, I2);
      R6 = LSHIFT R0 BY -30;
      R12 = 0x3fffffff;
      R0 = R0 AND R12;
      R12 = 0x37800000;                 // 1.52587890625e-05
      COMP(F7, F12);
      IF GE JUMP (PC, 0x33);                   // -> wr_uslt_else_17.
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
      IF GT JUMP (PC, 0x10);                   // -> wr_uslt_else_18.
      R11 = 0x1;
      R0 = R11 + R0;
      R6 = PASS R6;
      IF EQ JUMP (PC, 0x5);                   // -> wr_uslt_else_19.
      R0 = 0x1;
.GLOBAL wr_uslt_else_19.;
wr_uslt_else_19.:
      JUMP (PC, 0x7);                         // -> wr_uslt_fi_20.
.GLOBAL wr_uslt_else_18.;
wr_uslt_else_18.:
      R11 = 0x8;
      R0 = R11 + R0;
.GLOBAL wr_uslt_fi_20.;
wr_uslt_fi_20.:
      JUMP (PC, 0x5);                         // -> wr_uslt_fi_21.
.GLOBAL wr_uslt_else_17.;
wr_uslt_else_17.:
      R0 = 0x1;
.GLOBAL wr_uslt_fi_21.;
wr_uslt_fi_21.:
      DM(223, I2) = R0;
      R12 = 0x200;
      COMP(R0, R12);
      IF LE JUMP (PC, 0x7);                   // -> wr_uslt_else_22.
      R0 = 0x1;
      DM(6, I2) = R0;
.GLOBAL wr_uslt_else_22.;
wr_uslt_else_22.:
      JUMP (PC, 0x16);                         // -> wr_uslt_fi_23.
.GLOBAL wr_uslt_else_15.;
wr_uslt_else_15.:
      R10 = DM(0x26fc04);
      R0 = 0x1;
      R0 = LSHIFT R0 BY R10;
      R11 = DM(0x25c4b0);
      R0 = R0 AND R11;
      IF EQ JUMP (PC, 0x8);                   // -> wr_uslt_else_24.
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
      IF EQ JUMP (PC, 0xae);                   // -> wr_uslt_else_25.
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
      I12 = 0x82522d;                        // return address - 1: wr_uslt_ret_26. - 1
      JUMP (PC, 0x3d25);                         // -> wr_uslt_sub_half.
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
      IF GE JUMP (PC, 0x15);                   // -> wr_uslt_else_27.
      R0 = DM(2, I0);
      DM(10, I2) = R0;
      R0 = DM(-1, I0);
      DM(11, I2) = R0;
      R0 = 0x1;
      DM(9, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(12, I2) = R0;
      JUMP (PC, 0x63);                         // -> wr_uslt_fi_28.
.GLOBAL wr_uslt_else_27.;
wr_uslt_else_27.:
      R0 = DM(7, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x15);                   // -> wr_uslt_else_29.
      R0 = DM(2, I0);
      DM(10, I2) = R0;
      R0 = DM(-1, I0);
      DM(11, I2) = R0;
      R0 = 0x1;
      DM(9, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(12, I2) = R0;
      JUMP (PC, 0x4b);                         // -> wr_uslt_fi_30.
.GLOBAL wr_uslt_else_29.;
wr_uslt_else_29.:
      R0 = DM(6, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x37);                   // -> wr_uslt_else_31.
      R0 = DM(64, I2);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = DM(145, I5);
      COMP(F0, F1);
      IF EQ JUMP (PC, 0x19);                   // -> wr_uslt_else_32.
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
      JUMP (PC, 0x11);                         // -> wr_uslt_fi_33.
.GLOBAL wr_uslt_else_32.;
wr_uslt_else_32.:
      R0 = DM(2, I0);
      DM(28, I0) = R0;
      R0 = DM(-1, I0);
      DM(27, I0) = R0;
      I12 = 0x8252a7;                        // return address - 1: wr_uslt_rret_34. - 1
      JUMP (PC, 0x139);                         // -> wr_uslt_rt_s_strike.
.GLOBAL wr_uslt_rret_34.;
wr_uslt_rret_34.:
.GLOBAL wr_uslt_fi_33.;
wr_uslt_fi_33.:
      JUMP (PC, 0x11);                         // -> wr_uslt_fi_35.
.GLOBAL wr_uslt_else_31.;
wr_uslt_else_31.:
      R0 = DM(2, I0);
      DM(28, I0) = R0;
      R0 = DM(-1, I0);
      DM(27, I0) = R0;
      I12 = 0x8252b8;                        // return address - 1: wr_uslt_rret_36. - 1
      JUMP (PC, 0x128);                         // -> wr_uslt_rt_s_strike.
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
      IF EQ JUMP (PC, 0x13);                   // -> wr_uslt_else_37.
      R0 = DM(9, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xa);                   // -> wr_uslt_else_38.
      R0 = 0x1;
      DM(12, I2) = R0;
      JUMP (PC, 0x6);                         // -> wr_uslt_fi_39.
.GLOBAL wr_uslt_else_38.;
wr_uslt_else_38.:
      R0 = R0 - R0;                     // 0
      DM(13, I2) = R0;
.GLOBAL wr_uslt_fi_39.;
wr_uslt_fi_39.:
.GLOBAL wr_uslt_else_37.;
wr_uslt_else_37.:
      R0 = R0 - R0;                     // 0
      DM(-26, I5) = R0;
      R0 = DM(7, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x1d);                   // -> wr_uslt_else_40.
      R0 = R0 - R0;                     // 0
      DM(7, I2) = R0;
      R0 = 0x1;
      DM(-26, I5) = R0;
      I12 = 0x8252e5;                        // return address - 1: wr_uslt_rret_41. - 1
      JUMP (PC, 0x3c0);                         // -> wr_uslt_rt_s_render.
.GLOBAL wr_uslt_rret_41.;
wr_uslt_rret_41.:
      R0 = 0x1;
      DM(6, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(8, I2) = R0;
      DM(222, I2) = R0;
      JUMP (PC, 0x8f);                         // -> wr_uslt_fi_42.
.GLOBAL wr_uslt_else_40.;
wr_uslt_else_40.:
      R0 = DM(8, I2);
      R1 = 0x3000;
      COMP(R0, R1);
      IF GE JUMP (PC, 0x3a);                   // -> wr_uslt_else_43.
      R9 = DM(8, I2);
      R12 = LSHIFT R9 BY 2;
      R11 = DM(-25, I5);
      R12 = R11 + R12;
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0x200;
.GLOBAL wr_uslt_loop_44.;
wr_uslt_loop_44.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x2);                   // -> wr_uslt_loop_44.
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
      IF NE JUMP (PC, -0x2);                   // -> wr_uslt_loop_45.
      JUMP (PC, 0x50);                         // -> wr_uslt_fi_46.
.GLOBAL wr_uslt_else_43.;
wr_uslt_else_43.:
      R0 = -0x1;
      DM(222, I2) = R0;
      R0 = DM(9, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x1d);                   // -> wr_uslt_else_47.
      R0 = R0 - R0;                     // 0
      DM(9, I2) = R0;
      R0 = DM(10, I2);
      DM(28, I0) = R0;
      R0 = DM(11, I2);
      DM(27, I0) = R0;
      I12 = 0x82534d;                        // return address - 1: wr_uslt_rret_48. - 1
      JUMP (PC, 0x93);                         // -> wr_uslt_rt_s_strike.
.GLOBAL wr_uslt_rret_48.;
wr_uslt_rret_48.:
      R0 = DM(12, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x6);                   // -> wr_uslt_else_49.
      R0 = R0 - R0;                     // 0
      DM(13, I2) = R0;
.GLOBAL wr_uslt_else_49.;
wr_uslt_else_49.:
.GLOBAL wr_uslt_else_47.;
wr_uslt_else_47.:
      R0 = DM(6, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x1f);                   // -> wr_uslt_else_50.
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
      IF NE JUMP (PC, -0x2);                   // -> wr_uslt_loop_51.
      JUMP (PC, 0x9);                         // -> wr_uslt_fi_52.
.GLOBAL wr_uslt_else_50.;
wr_uslt_else_50.:
      I12 = 0x82537e;                        // return address - 1: wr_uslt_rret_53. - 1
      JUMP (PC, 0x327);                         // -> wr_uslt_rt_s_render.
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
      DM(-16, I5) = R12;
      DM(-15, I5) = R12;
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x3b);                   // -> wr_uslt_else_54.
      R0 = DM(223, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x34);                   // -> wr_uslt_else_55.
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
      IF NE JUMP (PC, -0x8);                   // -> wr_uslt_loop_56.
      R12 = 0x3b800000;                 // 0.00390625
      COMP(F7, F12);
      IF LT JUMP (PC, 0xd);                   // -> wr_uslt_else_57.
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
      I12 = 0x8253ef;                        // return address - 1: wr_uslt_ret_58. - 1
      JUMP (PC, 0x3b7b);                         // -> wr_uslt_sub_exp2.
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
      DM(112, I5) = R0;
      R0 = 0x8;
      DM(-33, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(26, I5) = R0;
.GLOBAL wr_uslt_vloop_59.;
wr_uslt_vloop_59.:
      R9 = DM(26, I5);
      R9 = LSHIFT R9 BY 2;
      R12 = DM(-15, I5);
      R12 = R12 + R9;
      I3 = R12;
      R12 = -0x6efffb0c;
      R12 = R12 + R9;
      I4 = R12;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825473;                        // return address - 1: wr_uslt_ret_60. - 1
      JUMP (PC, 0x3b3a);                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_60.;
wr_uslt_ret_60.:
      DM(11, I0) = R0;
      R0 = DM(67, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0xe);                   // -> wr_uslt_else_61.
      R0 = DM(11, I0);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      DM(8, I0) = R0;
      JUMP (PC, 0x6c);                         // -> wr_uslt_fi_62.
.GLOBAL wr_uslt_else_61.;
wr_uslt_else_61.:
      R0 = DM(67, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xa);                   // -> wr_uslt_else_63.
      R0 = DM(11, I0);
      DM(8, I0) = R0;
      JUMP (PC, 0x5c);                         // -> wr_uslt_fi_64.
.GLOBAL wr_uslt_else_63.;
wr_uslt_else_63.:
      R0 = DM(67, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x2b);                   // -> wr_uslt_else_65.
      R12 = DM(26, I5);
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
      JUMP (PC, 0x2b);                         // -> wr_uslt_fi_66.
.GLOBAL wr_uslt_else_65.;
wr_uslt_else_65.:
      R0 = DM(11, I0);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      DM(-18, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP (PC, 0x9);                   // -> wr_uslt_else_67.
      R0 = R0 - R0;                     // 0.0
      DM(8, I0) = R0;
      JUMP (PC, 0x18);                         // -> wr_uslt_fi_68.
.GLOBAL wr_uslt_else_67.;
wr_uslt_else_67.:
      R0 = DM(-18, I5);
      I12 = 0x8254e3;                        // return address - 1: wr_uslt_ret_69. - 1
      JUMP (PC, 0x3aed);                         // -> wr_uslt_sub_s_log2.
.GLOBAL wr_uslt_ret_69.;
wr_uslt_ret_69.:
      R1 = 0x3f333333;                  // 0.699999988079071
      F0 = F1 * F0;
      I12 = 0x8254ee;                        // return address - 1: wr_uslt_ret_70. - 1
      JUMP (PC, 0x3a7c);                         // -> wr_uslt_sub_exp2.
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
      R0 = DM(112, I5);
      R1 = 0x3fc48912;                  // 1.535433053970337
      F0 = F0 * F1;
      R1 = 0x40a00000;                  // 5.0
      F0 = F1 + F0;
      R1 = DM(8, I0);
      F0 = F1 * F0;
      DM(6, I5) = R0;
      R0 = DM(70, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x33);                   // -> wr_uslt_else_71.
      R0 = DM(112, I5);
      R1 = 0x428c0000;                  // 70.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x26);                   // -> wr_uslt_else_72.
      R0 = DM(6, I5);
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP (PC, 0x7);                   // -> wr_uslt_else_73.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_uslt_else_73.;
wr_uslt_else_73.:
      F0 = PASS F14;
      DM(6, I5) = R0;
      R1 = 0x42c80000;                  // 100.0
      F0 = F0 * F1;
      DM(6, I5) = R0;
.GLOBAL wr_uslt_else_72.;
wr_uslt_else_72.:
      JUMP (PC, 0x66);                         // -> wr_uslt_fi_74.
.GLOBAL wr_uslt_else_71.;
wr_uslt_else_71.:
      R0 = DM(70, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x29);                   // -> wr_uslt_else_75.
      R0 = DM(6, I5);
      R1 = 0x3ca3d70a;                  // 0.019999999552965164
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP (PC, 0x7);                   // -> wr_uslt_else_76.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_uslt_else_76.;
wr_uslt_else_76.:
      F0 = PASS F14;
      DM(6, I5) = R0;
      R1 = 0x42480000;                  // 50.0
      F0 = F0 * F1;
      DM(6, I5) = R0;
      JUMP (PC, 0x37);                         // -> wr_uslt_fi_77.
.GLOBAL wr_uslt_else_75.;
wr_uslt_else_75.:
      R0 = DM(70, I2);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x2e);                   // -> wr_uslt_else_78.
      R12 = DM(26, I5);
      R12 = LSHIFT R12 BY 2;
      R13 = -0x6dffff80;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(86, I0) = R0;
      R0 = DM(6, I5);
      R1 = 0x3e4ccccd;                  // 0.20000000298023224
      F0 = F0 * F1;
      R1 = DM(112, I5);
      R2 = 0x3c800000;                  // 0.015625
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = MIN(F2, F1);
      R2 = DM(86, I0);
      F1 = F2 * F1;
      F0 = F0 + F1;
      DM(6, I5) = R0;
.GLOBAL wr_uslt_else_78.;
wr_uslt_else_78.:
.GLOBAL wr_uslt_fi_77.;
wr_uslt_fi_77.:
.GLOBAL wr_uslt_fi_74.;
wr_uslt_fi_74.:
      R0 = DM(6, I5);
      DM(148, I3) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(140, I3) = R0;
      I12 = 0x8255ad;                        // return address - 1: wr_uslt_ret_79. - 1
      JUMP (PC, 0x3a93);                         // -> wr_uslt_sub_sb2.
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
      R9 = DM(26, I5);
      R12 = 0x1;
      R9 = R12 + R9;
      DM(26, I5) = R9;
      R0 = DM(-33, I5);
      R0 = R0 - R12;
      DM(-33, I5) = R0;
      IF NE JUMP (PC, -0x195);                   // -> wr_uslt_vloop_59.
      R0 = DM(65, I2);
      R1 = 0x5;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x13);                   // -> wr_uslt_else_80.
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(62, I2);
      F0 = F0 * F1;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F1 + F0;
      DM(63, I2) = R0;
      JUMP (PC, 0x60);                         // -> wr_uslt_fi_81.
.GLOBAL wr_uslt_else_80.;
wr_uslt_else_80.:
      R0 = DM(65, I2);
      R1 = 0x7;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x13);                   // -> wr_uslt_else_82.
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(62, I2);
      F0 = F0 * F1;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F1 + F0;
      DM(63, I2) = R0;
      JUMP (PC, 0x47);                         // -> wr_uslt_fi_83.
.GLOBAL wr_uslt_else_82.;
wr_uslt_else_82.:
      R0 = DM(64, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x3b);                   // -> wr_uslt_else_84.
      R0 = DM(65, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x13);                   // -> wr_uslt_else_85.
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(62, I2);
      F0 = F0 * F1;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F1 + F0;
      DM(63, I2) = R0;
      JUMP (PC, 0x1f);                         // -> wr_uslt_fi_86.
.GLOBAL wr_uslt_else_85.;
wr_uslt_else_85.:
      R0 = DM(65, I2);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x13);                   // -> wr_uslt_else_87.
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(62, I2);
      F0 = F0 * F1;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F1 + F0;
      DM(63, I2) = R0;
      JUMP (PC, 0x6);                         // -> wr_uslt_fi_88.
.GLOBAL wr_uslt_else_87.;
wr_uslt_else_87.:
      R0 = R0 - R0;                     // 0.0
      DM(63, I2) = R0;
.GLOBAL wr_uslt_fi_88.;
wr_uslt_fi_88.:
.GLOBAL wr_uslt_fi_86.;
wr_uslt_fi_86.:
      JUMP (PC, 0x6);                         // -> wr_uslt_fi_89.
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
      I12 = 0x825673;                        // return address - 1: wr_uslt_ret_90. - 1
      JUMP (PC, 0x39cd);                         // -> wr_uslt_sub_sb2.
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
      IF EQ JUMP (PC, 0xe6);                   // -> wr_uslt_else_91.
      R0 = DM(68, I2);
      R0 = PASS R0;
      IF LE JUMP (PC, 0xdf);                   // -> wr_uslt_else_92.
      R0 = DM(-32, I0);
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      COMP(F0, F1);
      IF LE JUMP (PC, 0xd6);                   // -> wr_uslt_else_93.
      R0 = DM(68, I2);
      R1 = 0x4;
      COMP(R0, R1);
      IF GE JUMP (PC, 0x3d);                   // -> wr_uslt_else_94.
      R0 = DM(68, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xb);                   // -> wr_uslt_else_95.
      R0 = 0x3e800000;                  // 0.25
      DM(32, I0) = R0;
      JUMP (PC, 0x19);                         // -> wr_uslt_fi_96.
.GLOBAL wr_uslt_else_95.;
wr_uslt_else_95.:
      R0 = DM(68, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xb);                   // -> wr_uslt_else_97.
      R0 = 0x3f000000;                  // 0.5
      DM(32, I0) = R0;
      JUMP (PC, 0x8);                         // -> wr_uslt_fi_98.
.GLOBAL wr_uslt_else_97.;
wr_uslt_else_97.:
      R0 = 0x3f800000;                  // 1.0
      DM(32, I0) = R0;
.GLOBAL wr_uslt_fi_98.;
wr_uslt_fi_98.:
.GLOBAL wr_uslt_fi_96.;
wr_uslt_fi_96.:
      R0 = 0x42f00000;                  // 120.0
      I12 = 0x8256fb;                        // return address - 1: wr_uslt_ret_99. - 1
      JUMP (PC, 0x3968);                         // -> wr_uslt_sub_recip.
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
      IF LT JUMP (PC, 0x85);                   // -> wr_uslt_else_100.
      R0 = DM(36, I2);
      R1 = DM(60, I2);
      F0 = F0 - F1;
      DM(36, I2) = R0;
      R0 = 0x3a2ec33e;                  // 0.0006666666595265269
      DM(-32, I0) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(55, I2) = R0;
      R0 = 0x8;
      DM(-32, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(26, I5) = R0;
.GLOBAL wr_uslt_vloop_101.;
wr_uslt_vloop_101.:
      R9 = DM(26, I5);
      R9 = LSHIFT R9 BY 2;
      R12 = DM(-15, I5);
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
      R9 = DM(26, I5);
      R12 = 0x1;
      R9 = R12 + R9;
      DM(26, I5) = R9;
      R0 = DM(-32, I5);
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP (PC, -0x2c);                   // -> wr_uslt_vloop_101.
      R0 = DM(68, I2);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x35);                   // -> wr_uslt_else_102.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x82576a;                        // return address - 1: wr_uslt_ret_103. - 1
      JUMP (PC, 0x38d6);                         // -> wr_uslt_sub_sb2.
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
      DM(51, I5) = R0;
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
      DM(83, I5) = R0;
      R0 = DM(129, I5);
      F0 = F0 * F1;
      DM(-17, I5) = R0;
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
      DM(86, I5) = R0;
      R0 = DM(135, I5);
      F0 = F0 * F1;
      DM(40, I5) = R0;
      R0 = DM(136, I5);
      F0 = F0 * F1;
      DM(-14, I0) = R0;
      R0 = DM(137, I5);
      F0 = F0 * F1;
      DM(112, I5) = R0;
      R0 = DM(138, I5);
      F0 = F0 * F1;
      DM(74, I5) = R0;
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
      DM(80, I5) = R0;
      R0 = DM(143, I5);
      F0 = F0 * F1;
      DM(71, I0) = R0;
      R0 = DM(144, I5);
      F0 = F0 * F1;
      DM(-31, I0) = R0;
      R0 = DM(-23, I0);
      R1 = 0x3f0ccccd;                  // 0.550000011920929
      COMP(F0, F1);
      IF LE JUMP (PC, 0x12);                   // -> wr_uslt_else_104.
      R0 = DM(-23, I0);
      R1 = 0x3f0ccccd;                  // 0.550000011920929
      F0 = F0 - F1;
      R1 = 0x400e38e4;                  // 2.222222328186035
      F0 = F0 * F1;
      DM(-5, I0) = R0;
      JUMP (PC, 0x6);                         // -> wr_uslt_fi_105.
.GLOBAL wr_uslt_else_104.;
wr_uslt_else_104.:
      R0 = R0 - R0;                     // 0.0
      DM(-5, I0) = R0;
.GLOBAL wr_uslt_fi_105.;
wr_uslt_fi_105.:
      R0 = DM(-23, I0);
      R1 = 0x3f0ccccd;                  // 0.550000011920929
      COMP(F0, F1);
      IF GE JUMP (PC, 0x12);                   // -> wr_uslt_else_106.
      R0 = 0x3f0ccccd;                  // 0.550000011920929
      R1 = DM(-23, I0);
      F0 = F0 - F1;
      R1 = 0x3fe8ba2f;                  // 1.8181818723678589
      F0 = F0 * F1;
      DM(4, I0) = R0;
      JUMP (PC, 0x6);                         // -> wr_uslt_fi_107.
.GLOBAL wr_uslt_else_106.;
wr_uslt_else_106.:
      R0 = R0 - R0;                     // 0.0
      DM(4, I0) = R0;
.GLOBAL wr_uslt_fi_107.;
wr_uslt_fi_107.:
      R0 = R0 - R0;                     // 0.0
      DM(26, I0) = R0;
      DM(36, I5) = R0;
      DM(-10, I0) = R0;
      DM(57, I5) = R0;
      DM(52, I0) = R0;
      DM(-13, I0) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(60, I0) = R0;
      DM(-3, I0) = R0;
      R1 = DM(86, I5);
      F0 = F0 - F1;
      DM(-25, I0) = R0;
      R0 = DM(69, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0xb);                   // -> wr_uslt_else_108.
      R0 = 0x40400000;                  // 3.0
      DM(23, I0) = R0;
      JUMP (PC, 0x19);                         // -> wr_uslt_fi_109.
.GLOBAL wr_uslt_else_108.;
wr_uslt_else_108.:
      R0 = DM(69, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xb);                   // -> wr_uslt_else_110.
      R0 = 0x3e99999a;                  // 0.30000001192092896
      DM(23, I0) = R0;
      JUMP (PC, 0x8);                         // -> wr_uslt_fi_111.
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
      IF NE JUMP (PC, 0xf);                   // -> wr_uslt_else_112.
      R0 = DM(-32, I0);
      R1 = 0x3d4ccccd;                  // 0.05000000074505806
      COMP(F0, F1);
      IF LT JUMP (PC, 0x6);                   // -> wr_uslt_else_113.
      R0 = R0 - R0;                     // 0
      DM(-4, I0) = R0;
.GLOBAL wr_uslt_else_113.;
wr_uslt_else_113.:
.GLOBAL wr_uslt_else_112.;
wr_uslt_else_112.:
      R0 = DM(65, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x16);                   // -> wr_uslt_else_114.
      R0 = DM(-4, I0);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xa);                   // -> wr_uslt_else_115.
      R0 = DM(-16, I0);
      DM(36, I5) = R0;
      JUMP (PC, 0x6);                         // -> wr_uslt_fi_116.
.GLOBAL wr_uslt_else_115.;
wr_uslt_else_115.:
      R0 = R0 - R0;                     // 0.0
      DM(36, I5) = R0;
.GLOBAL wr_uslt_fi_116.;
wr_uslt_fi_116.:
      JUMP (PC, 0x3ac);                         // -> wr_uslt_fi_117.
.GLOBAL wr_uslt_else_114.;
wr_uslt_else_114.:
      R0 = DM(65, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x4f);                   // -> wr_uslt_else_118.
      R0 = 0x41100000;                  // 9.0
      DM(117, I5) = R0;
      R12 = DM(-16, I5);
      R9 = 0x1c8;
      R12 = R12 + R9;
      I0 = R12;
      I12 = 0x82592e;                        // return address - 1: wr_uslt_rret_119. - 1
      JUMP (PC, 0x33f5);                         // -> wr_uslt_rt_s_wand1_1.
.GLOBAL wr_uslt_rret_119.;
wr_uslt_rret_119.:
      R12 = -0x6fffc780;
      I0 = R12;                         // the cold words' window (area 0)
      R0 = DM(-4, I0);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x18);                   // -> wr_uslt_else_120.
      R0 = 0x3f19999a;                  // 0.6000000238418579
      R1 = DM(114, I2);
      F0 = F0 * F1;
      R1 = 0x3f333333;                  // 0.699999988079071
      F0 = F1 + F0;
      R1 = DM(-16, I0);
      F0 = F1 * F0;
      DM(36, I5) = R0;
      JUMP (PC, 0x6);                         // -> wr_uslt_fi_121.
.GLOBAL wr_uslt_else_120.;
wr_uslt_else_120.:
      R0 = R0 - R0;                     // 0.0
      DM(36, I5) = R0;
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
      JUMP (PC, 0x357);                         // -> wr_uslt_fi_122.
.GLOBAL wr_uslt_else_118.;
wr_uslt_else_118.:
      R0 = DM(65, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x48);                   // -> wr_uslt_else_123.
      R0 = DM(-32, I0);
      R1 = DM(-11, I0);
      COMP(F0, F1);
      IF GE JUMP (PC, 0xe);                   // -> wr_uslt_else_124.
      R0 = DM(-16, I0);
      R1 = 0x3fa66666;                  // 1.2999999523162842
      F0 = F0 * F1;
      DM(36, I5) = R0;
      JUMP (PC, 0x6);                         // -> wr_uslt_fi_125.
.GLOBAL wr_uslt_else_124.;
wr_uslt_else_124.:
      R0 = R0 - R0;                     // 0.0
      DM(36, I5) = R0;
.GLOBAL wr_uslt_fi_125.;
wr_uslt_fi_125.:
      R0 = 0x3e19999a;                  // 0.15000000596046448
      DM(-10, I0) = R0;
      R0 = DM(-32, I0);
      R1 = DM(-11, I0);
      COMP(F0, F1);
      IF LT JUMP (PC, 0x22);                   // -> wr_uslt_else_126.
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
      JUMP (PC, 0x309);                         // -> wr_uslt_fi_127.
.GLOBAL wr_uslt_else_123.;
wr_uslt_else_123.:
      R0 = DM(65, I2);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x6a);                   // -> wr_uslt_else_128.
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
      IF GE JUMP (PC, 0x7);                   // -> wr_uslt_else_129.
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
      IF NE JUMP (PC, 0xf);                   // -> wr_uslt_else_130.
      R0 = DM(-32, I0);
      R1 = 0x3dcccccd;                  // 0.10000000149011612
      COMP(F0, F1);
      IF LT JUMP (PC, 0x6);                   // -> wr_uslt_else_131.
      R0 = R0 - R0;                     // 0
      DM(56, I0) = R0;
.GLOBAL wr_uslt_else_131.;
wr_uslt_else_131.:
.GLOBAL wr_uslt_else_130.;
wr_uslt_else_130.:
      R0 = DM(56, I0);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x1e);                   // -> wr_uslt_else_132.
      R0 = DM(31, I0);
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF GE JUMP (PC, 0xa);                   // -> wr_uslt_else_133.
      R0 = DM(-16, I0);
      DM(36, I5) = R0;
      JUMP (PC, 0xb);                         // -> wr_uslt_fi_134.
.GLOBAL wr_uslt_else_133.;
wr_uslt_else_133.:
      R0 = DM(-16, I0);
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      DM(36, I5) = R0;
.GLOBAL wr_uslt_fi_134.;
wr_uslt_fi_134.:
      JUMP (PC, 0x6);                         // -> wr_uslt_fi_135.
.GLOBAL wr_uslt_else_132.;
wr_uslt_else_132.:
      R0 = R0 - R0;                     // 0.0
      DM(36, I5) = R0;
.GLOBAL wr_uslt_fi_135.;
wr_uslt_fi_135.:
      JUMP (PC, 0x299);                         // -> wr_uslt_fi_136.
.GLOBAL wr_uslt_else_128.;
wr_uslt_else_128.:
      R0 = DM(65, I2);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x91);                   // -> wr_uslt_else_137.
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
      DM(-32, I5) = R0;
.GLOBAL wr_uslt_loop_138.;
wr_uslt_loop_138.:
      R0 = DM(62, I0);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x31);                   // -> wr_uslt_else_139.
      R0 = DM(12, I0);
      R1 = DM(-9, I0);
      COMP(F0, F1);
      IF LE JUMP (PC, 0x25);                   // -> wr_uslt_else_140.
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
      JUMP (PC, 0x7);                         // -> wr_uslt_fi_141.
.GLOBAL wr_uslt_else_140.;
wr_uslt_else_140.:
      R0 = 0x1;
      DM(62, I0) = R0;
.GLOBAL wr_uslt_fi_141.;
wr_uslt_fi_141.:
.GLOBAL wr_uslt_else_139.;
wr_uslt_else_139.:
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      DM(-32, I5) = R0;
      IF NE JUMP (PC, -0x39);                   // -> wr_uslt_loop_138.
      R0 = DM(34, I0);
      R1 = 0xc;
      COMP(R0, R1);
      IF GE JUMP (PC, 0x23);                   // -> wr_uslt_else_142.
      R0 = DM(12, I0);
      R1 = DM(-11, I0);
      R2 = 0x3f19999a;                  // 0.6000000238418579
      F1 = F1 * F2;
      COMP(F0, F1);
      IF GE JUMP (PC, 0x11);                   // -> wr_uslt_else_143.
      R0 = DM(-16, I0);
      R1 = 0x3fb33333;                  // 1.399999976158142
      F0 = F0 * F1;
      R1 = DM(42, I0);
      F0 = F0 * F1;
      DM(36, I5) = R0;
      JUMP (PC, 0x6);                         // -> wr_uslt_fi_144.
.GLOBAL wr_uslt_else_143.;
wr_uslt_else_143.:
      R0 = R0 - R0;                     // 0.0
      DM(36, I5) = R0;
.GLOBAL wr_uslt_fi_144.;
wr_uslt_fi_144.:
      JUMP (PC, 0x6);                         // -> wr_uslt_fi_145.
.GLOBAL wr_uslt_else_142.;
wr_uslt_else_142.:
      R0 = R0 - R0;                     // 0.0
      DM(36, I5) = R0;
.GLOBAL wr_uslt_fi_145.;
wr_uslt_fi_145.:
      JUMP (PC, 0x202);                         // -> wr_uslt_fi_146.
.GLOBAL wr_uslt_else_137.;
wr_uslt_else_137.:
      R0 = DM(65, I2);
      R1 = 0x5;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x17);                   // -> wr_uslt_else_147.
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(62, I2);
      F0 = F0 * F1;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F1 + F0;
      R1 = DM(55, I2);
      F0 = F1 * F0;
      DM(57, I5) = R0;
      JUMP (PC, 0x1e5);                         // -> wr_uslt_fi_148.
.GLOBAL wr_uslt_else_147.;
wr_uslt_else_147.:
      R0 = DM(65, I2);
      R1 = 0x6;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x5d);                   // -> wr_uslt_else_149.
      R0 = DM(-4, I0);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xa);                   // -> wr_uslt_else_150.
      R0 = DM(-16, I0);
      DM(36, I5) = R0;
      JUMP (PC, 0x6);                         // -> wr_uslt_fi_151.
.GLOBAL wr_uslt_else_150.;
wr_uslt_else_150.:
      R0 = R0 - R0;                     // 0.0
      DM(36, I5) = R0;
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
      I12 = 0x825b1e;                        // return address - 1: wr_uslt_ret_152. - 1
      JUMP (PC, 0x3545);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_152.;
wr_uslt_ret_152.:
      R1 = DM(-32, I0);
      F0 = F1 * F0;
      DM(-28, I0) = R0;
      I12 = 0x825b2a;                        // return address - 1: wr_uslt_rret_153. - 1
      JUMP (PC, 0x3240);                         // -> wr_uslt_rt_s_crv.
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
      JUMP (PC, 0x182);                         // -> wr_uslt_fi_154.
.GLOBAL wr_uslt_else_149.;
wr_uslt_else_149.:
      R0 = DM(65, I2);
      R1 = 0x8;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x5c);                   // -> wr_uslt_else_155.
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-17, I0);
      F0 = F0 - F1;
      R1 = 0x40800000;                  // 4.0
      F0 = F0 * F1;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F1 + F0;
      I12 = 0x825b5a;                        // return address - 1: wr_uslt_ret_156. - 1
      JUMP (PC, 0x3509);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_156.;
wr_uslt_ret_156.:
      R1 = DM(-32, I0);
      F0 = F1 * F0;
      DM(-28, I0) = R0;
      I12 = 0x825b66;                        // return address - 1: wr_uslt_rret_157. - 1
      JUMP (PC, 0x3204);                         // -> wr_uslt_rt_s_crv.
.GLOBAL wr_uslt_rret_157.;
wr_uslt_rret_157.:
      R0 = DM(-24, I0);
      DM(-20, I0) = R0;
      R0 = DM(-4, I0);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x17);                   // -> wr_uslt_else_158.
      R0 = 0x3f59999a;                  // 0.8500000238418579
      R1 = DM(-20, I0);
      F0 = F0 * F1;
      R1 = 0x3e19999a;                  // 0.15000000596046448
      F0 = F1 + F0;
      R1 = DM(-16, I0);
      F0 = F1 * F0;
      DM(36, I5) = R0;
      JUMP (PC, 0x6);                         // -> wr_uslt_fi_159.
.GLOBAL wr_uslt_else_158.;
wr_uslt_else_158.:
      R0 = R0 - R0;                     // 0.0
      DM(36, I5) = R0;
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
      JUMP (PC, 0x120);                         // -> wr_uslt_fi_160.
.GLOBAL wr_uslt_else_155.;
wr_uslt_else_155.:
      R0 = DM(65, I2);
      R1 = 0x9;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xbb);                   // -> wr_uslt_else_161.
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-17, I0);
      F0 = F0 - F1;
      R1 = 0x40800000;                  // 4.0
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F1 + F0;
      I12 = 0x825bbc;                        // return address - 1: wr_uslt_ret_162. - 1
      JUMP (PC, 0x34a7);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_162.;
wr_uslt_ret_162.:
      R1 = DM(-32, I0);
      F0 = F1 * F0;
      DM(-28, I0) = R0;
      I12 = 0x825bc8;                        // return address - 1: wr_uslt_rret_163. - 1
      JUMP (PC, 0x31a2);                         // -> wr_uslt_rt_s_crv.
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
      IF GE JUMP (PC, 0x7);                   // -> wr_uslt_else_164.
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
      DM(117, I5) = R0;
      R12 = DM(-16, I5);
      R9 = 0x1d8;
      R12 = R12 + R9;
      I0 = R12;
      I12 = 0x825c0f;                        // return address - 1: wr_uslt_rret_165. - 1
      JUMP (PC, 0x3114);                         // -> wr_uslt_rt_s_wand1_1.
.GLOBAL wr_uslt_rret_165.;
wr_uslt_rret_165.:
      R12 = -0x6fffc780;
      I0 = R12;                         // the cold words' window (area 0)
      R0 = DM(-4, I0);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x25);                   // -> wr_uslt_else_166.
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      R1 = DM(37, I2);
      F0 = F0 * F1;
      I12 = 0x825c26;                        // return address - 1: wr_uslt_ret_167. - 1
      JUMP (PC, 0x345c);                         // -> wr_uslt_sub_o_sinf.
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
      DM(36, I5) = R0;
      JUMP (PC, 0x6);                         // -> wr_uslt_fi_168.
.GLOBAL wr_uslt_else_166.;
wr_uslt_else_166.:
      R0 = R0 - R0;                     // 0.0
      DM(36, I5) = R0;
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
      JUMP (PC, 0x5f);                         // -> wr_uslt_fi_169.
.GLOBAL wr_uslt_else_161.;
wr_uslt_else_161.:
      R0 = DM(55, I2);
      DM(57, I5) = R0;
      R0 = DM(-32, I0);
      R1 = DM(-7, I0);
      R2 = 0x3f4ccccd;                  // 0.800000011920929
      F1 = F1 * F2;
      R2 = 0x3d4ccccd;                  // 0.05000000074505806
      F1 = F2 + F1;
      COMP(F0, F1);
      IF GE JUMP (PC, 0x4a);                   // -> wr_uslt_else_170.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825c7b;                        // return address - 1: wr_uslt_ret_171. - 1
      JUMP (PC, 0x3332);                         // -> wr_uslt_sub_sb1.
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
      IF GE JUMP (PC, 0x28);                   // -> wr_uslt_else_172.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825c9d;                        // return address - 1: wr_uslt_ret_173. - 1
      JUMP (PC, 0x3310);                         // -> wr_uslt_sub_sb1.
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
      R1 = DM(57, I5);
      F0 = F1 + F0;
      DM(57, I5) = R0;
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
      IF NE JUMP (PC, 0xe);                   // -> wr_uslt_else_174.
      R0 = DM(57, I5);
      R1 = DM(55, I2);
      F0 = F0 - F1;
      DM(88, I5) = R0;
      JUMP (PC, 0x7);                         // -> wr_uslt_fi_175.
.GLOBAL wr_uslt_else_174.;
wr_uslt_else_174.:
      R0 = R0 - R0;                     // 0.0
      DM(88, I5) = R0;
.GLOBAL wr_uslt_fi_175.;
wr_uslt_fi_175.:
      R0 = R0 - R0;                     // 0.0
      DM(55, I2) = R0;
      R0 = DM(65, I2);
      R1 = 0x6;
      COMP(R0, R1);
      IF EQ JUMP (PC, 0x60);                   // -> wr_uslt_else_176.
      R0 = DM(141, I5);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF LE JUMP (PC, 0x4e);                   // -> wr_uslt_else_177.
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
      I12 = 0x825d1d;                        // return address - 1: wr_uslt_ret_178. - 1
      JUMP (PC, 0x3346);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_178.;
wr_uslt_ret_178.:
      R1 = DM(-32, I0);
      F0 = F1 * F0;
      DM(-28, I0) = R0;
      I12 = 0x825d29;                        // return address - 1: wr_uslt_rret_179. - 1
      JUMP (PC, 0x3041);                         // -> wr_uslt_rt_s_crv.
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
      IF LE JUMP (PC, 0x37);                   // -> wr_uslt_else_180.
      R0 = DM(36, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP (PC, 0x30);                   // -> wr_uslt_else_181.
      R0 = 0x40200000;                  // 2.5
      DM(117, I5) = R0;
      R12 = DM(-16, I5);
      R9 = 0x1e0;
      R12 = R12 + R9;
      I0 = R12;
      I12 = 0x825d5d;                        // return address - 1: wr_uslt_rret_182. - 1
      JUMP (PC, 0x3082);                         // -> wr_uslt_rt_s_wand2_1.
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
      R1 = DM(36, I5);
      F0 = F1 * F0;
      DM(36, I5) = R0;
.GLOBAL wr_uslt_else_181.;
wr_uslt_else_181.:
.GLOBAL wr_uslt_else_180.;
wr_uslt_else_180.:
      R0 = DM(69, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x2b);                   // -> wr_uslt_else_183.
      R0 = DM(-32, I0);
      R1 = 0x3e19999a;                  // 0.15000000596046448
      COMP(F0, F1);
      IF GE JUMP (PC, 0x22);                   // -> wr_uslt_else_184.
      R0 = DM(-32, I0);
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x41a00000;                  // 20.0
      F0 = F0 * F1;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x825d9d;                        // return address - 1: wr_uslt_ret_185. - 1
      JUMP (PC, 0x31cd);                         // -> wr_uslt_sub_exp2.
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
      R1 = DM(-17, I5);
      F0 = F0 * F1;
      R1 = DM(-17, I5);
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
      DM(65, I5) = R0;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      COMP(F0, F1);
      IF LE JUMP (PC, 0x21);                   // -> wr_uslt_else_186.
      R0 = DM(65, I5);
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F0 - F1;
      R1 = 0x40800000;                  // 4.0
      F0 = F0 * F1;
      I12 = 0x825df7;                        // return address - 1: wr_uslt_ret_187. - 1
      JUMP (PC, 0x32f3);                         // -> wr_uslt_sub_tanh.
.GLOBAL wr_uslt_ret_187.;
wr_uslt_ret_187.:
      R1 = 0x3e800000;                  // 0.25
      F0 = F1 * F0;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F1 + F0;
      DM(65, I5) = R0;
.GLOBAL wr_uslt_else_186.;
wr_uslt_else_186.:
      R0 = DM(-31, I0);
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      COMP(F0, F1);
      IF LE JUMP (PC, 0x174);                   // -> wr_uslt_else_188.
      R0 = DM(65, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x57);                   // -> wr_uslt_else_189.
      R0 = DM(36, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x4d);                   // -> wr_uslt_else_190.
      R0 = DM(-32, I0);
      R1 = 0x3f19999a;                  // 0.6000000238418579
      R2 = DM(-31, I0);
      F1 = F1 * F2;
      R2 = 0x3d4ccccd;                  // 0.05000000074505806
      F1 = F2 + F1;
      COMP(F0, F1);
      IF GE JUMP (PC, 0x3c);                   // -> wr_uslt_else_191.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825e35;                        // return address - 1: wr_uslt_ret_192. - 1
      JUMP (PC, 0x320b);                         // -> wr_uslt_sub_sb2.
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
      IF GE JUMP (PC, 0x1d);                   // -> wr_uslt_else_193.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825e54;                        // return address - 1: wr_uslt_ret_194. - 1
      JUMP (PC, 0x31ec);                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_194.;
wr_uslt_ret_194.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(-31, I0);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = DM(57, I5);
      F0 = F1 + F0;
      DM(57, I5) = R0;
.GLOBAL wr_uslt_else_193.;
wr_uslt_else_193.:
.GLOBAL wr_uslt_else_191.;
wr_uslt_else_191.:
.GLOBAL wr_uslt_else_190.;
wr_uslt_else_190.:
      JUMP (PC, 0x117);                         // -> wr_uslt_fi_195.
.GLOBAL wr_uslt_else_189.;
wr_uslt_else_189.:
      R0 = DM(65, I2);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x57);                   // -> wr_uslt_else_196.
      R0 = DM(36, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x4d);                   // -> wr_uslt_else_197.
      R0 = DM(-32, I0);
      R1 = 0x3f19999a;                  // 0.6000000238418579
      R2 = DM(-31, I0);
      F1 = F1 * F2;
      R2 = 0x3d4ccccd;                  // 0.05000000074505806
      F1 = F2 + F1;
      COMP(F0, F1);
      IF GE JUMP (PC, 0x3c);                   // -> wr_uslt_else_198.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825e92;                        // return address - 1: wr_uslt_ret_199. - 1
      JUMP (PC, 0x31ae);                         // -> wr_uslt_sub_sb2.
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
      IF GE JUMP (PC, 0x1d);                   // -> wr_uslt_else_200.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825eb1;                        // return address - 1: wr_uslt_ret_201. - 1
      JUMP (PC, 0x318f);                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_201.;
wr_uslt_ret_201.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(-31, I0);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = DM(57, I5);
      F0 = F1 + F0;
      DM(57, I5) = R0;
.GLOBAL wr_uslt_else_200.;
wr_uslt_else_200.:
.GLOBAL wr_uslt_else_198.;
wr_uslt_else_198.:
.GLOBAL wr_uslt_else_197.;
wr_uslt_else_197.:
      JUMP (PC, 0xba);                         // -> wr_uslt_fi_202.
.GLOBAL wr_uslt_else_196.;
wr_uslt_else_196.:
      R0 = DM(65, I2);
      R1 = 0x5;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x57);                   // -> wr_uslt_else_203.
      R0 = DM(36, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x4d);                   // -> wr_uslt_else_204.
      R0 = DM(-32, I0);
      R1 = 0x3f19999a;                  // 0.6000000238418579
      R2 = DM(-31, I0);
      F1 = F1 * F2;
      R2 = 0x3d4ccccd;                  // 0.05000000074505806
      F1 = F2 + F1;
      COMP(F0, F1);
      IF GE JUMP (PC, 0x3c);                   // -> wr_uslt_else_205.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825eef;                        // return address - 1: wr_uslt_ret_206. - 1
      JUMP (PC, 0x3151);                         // -> wr_uslt_sub_sb2.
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
      IF GE JUMP (PC, 0x1d);                   // -> wr_uslt_else_207.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825f0e;                        // return address - 1: wr_uslt_ret_208. - 1
      JUMP (PC, 0x3132);                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_208.;
wr_uslt_ret_208.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(-31, I0);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = DM(57, I5);
      F0 = F1 + F0;
      DM(57, I5) = R0;
.GLOBAL wr_uslt_else_207.;
wr_uslt_else_207.:
.GLOBAL wr_uslt_else_205.;
wr_uslt_else_205.:
.GLOBAL wr_uslt_else_204.;
wr_uslt_else_204.:
      JUMP (PC, 0x5d);                         // -> wr_uslt_fi_209.
.GLOBAL wr_uslt_else_203.;
wr_uslt_else_203.:
      R0 = DM(65, I2);
      R1 = 0x7;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x54);                   // -> wr_uslt_else_210.
      R0 = DM(36, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0x4d);                   // -> wr_uslt_else_211.
      R0 = DM(-32, I0);
      R1 = 0x3f19999a;                  // 0.6000000238418579
      R2 = DM(-31, I0);
      F1 = F1 * F2;
      R2 = 0x3d4ccccd;                  // 0.05000000074505806
      F1 = F2 + F1;
      COMP(F0, F1);
      IF GE JUMP (PC, 0x3c);                   // -> wr_uslt_else_212.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825f4c;                        // return address - 1: wr_uslt_ret_213. - 1
      JUMP (PC, 0x30f4);                         // -> wr_uslt_sub_sb2.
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
      IF GE JUMP (PC, 0x1d);                   // -> wr_uslt_else_214.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825f6b;                        // return address - 1: wr_uslt_ret_215. - 1
      JUMP (PC, 0x30d5);                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_215.;
wr_uslt_ret_215.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(-31, I0);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = DM(57, I5);
      F0 = F1 + F0;
      DM(57, I5) = R0;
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
      IF NE JUMP (PC, 0x5a);                   // -> wr_uslt_else_216.
      R0 = DM(127, I5);
      R1 = 0x42000000;                  // 32.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x50);                   // -> wr_uslt_else_217.
      R0 = DM(-32, I0);
      R1 = DM(-7, I0);
      R2 = 0x3ecccccd;                  // 0.4000000059604645
      F1 = F1 * F2;
      R2 = 0x3d4ccccd;                  // 0.05000000074505806
      F1 = F2 + F1;
      COMP(F0, F1);
      IF GE JUMP (PC, 0x3f);                   // -> wr_uslt_else_218.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825fa9;                        // return address - 1: wr_uslt_ret_219. - 1
      JUMP (PC, 0x3097);                         // -> wr_uslt_sub_sb2.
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
      IF GE JUMP (PC, 0x24);                   // -> wr_uslt_else_220.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x825fc4;                        // return address - 1: wr_uslt_ret_221. - 1
      JUMP (PC, 0x307c);                         // -> wr_uslt_sub_sb2.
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
      R1 = DM(57, I5);
      F0 = F1 + F0;
      DM(57, I5) = R0;
.GLOBAL wr_uslt_else_220.;
wr_uslt_else_220.:
.GLOBAL wr_uslt_else_218.;
wr_uslt_else_218.:
.GLOBAL wr_uslt_else_217.;
wr_uslt_else_217.:
.GLOBAL wr_uslt_else_216.;
wr_uslt_else_216.:
      R0 = DM(57, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x24);                   // -> wr_uslt_else_222.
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
      R0 = DM(57, I5);
      DM(33, I2) = R0;
.GLOBAL wr_uslt_else_222.;
wr_uslt_else_222.:
      R0 = DM(64, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xb3);                   // -> wr_uslt_else_223.
      R0 = DM(36, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP (PC, 0xac);                   // -> wr_uslt_else_224.
      R0 = DM(35, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP (PC, 0xa5);                   // -> wr_uslt_else_225.
      R0 = DM(65, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x31);                   // -> wr_uslt_else_226.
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
      R1 = DM(86, I5);
      F0 = F0 * F1;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F1 + F0;
      DM(33, I2) = R0;
      JUMP (PC, 0x6e);                         // -> wr_uslt_fi_227.
.GLOBAL wr_uslt_else_226.;
wr_uslt_else_226.:
      R0 = DM(65, I2);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x31);                   // -> wr_uslt_else_228.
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
      R1 = DM(86, I5);
      F0 = F0 * F1;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F1 + F0;
      DM(33, I2) = R0;
      JUMP (PC, 0x37);                         // -> wr_uslt_fi_229.
.GLOBAL wr_uslt_else_228.;
wr_uslt_else_228.:
      R0 = DM(65, I2);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x2e);                   // -> wr_uslt_else_230.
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
      R1 = DM(86, I5);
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
      R0 = DM(36, I5);
      DM(35, I2) = R0;
      R0 = DM(69, I2);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x2d);                   // -> wr_uslt_else_231.
      R0 = 0x40a00000;                  // 5.0
      DM(117, I5) = R0;
      R12 = DM(-16, I5);
      R9 = 0x1d0;
      R12 = R12 + R9;
      I0 = R12;
      I12 = 0x8260df;                        // return address - 1: wr_uslt_rret_232. - 1
      JUMP (PC, 0x2c44);                         // -> wr_uslt_rt_s_wand1_1.
.GLOBAL wr_uslt_rret_232.;
wr_uslt_rret_232.:
      R12 = -0x6fffc780;
      I0 = R12;                         // the cold words' window (area 0)
      R0 = 0x3f000000;                  // 0.5
      R1 = DM(116, I2);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(36, I5);
      F0 = F1 * F0;
      DM(36, I5) = R0;
.GLOBAL wr_uslt_else_231.;
wr_uslt_else_231.:
      R0 = DM(-31, I0);
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      COMP(F0, F1);
      IF LE JUMP (PC, 0xa9);                   // -> wr_uslt_else_233.
      R0 = DM(36, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP (PC, 0xa2);                   // -> wr_uslt_else_234.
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
      IF GT JUMP (PC, 0x53);                   // -> wr_uslt_else_235.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x82612d;                        // return address - 1: wr_uslt_ret_236. - 1
      JUMP (PC, 0x2e80);                         // -> wr_uslt_sub_sb1.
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
      I12 = 0x826141;                        // return address - 1: wr_uslt_ret_237. - 1
      JUMP (PC, 0x2e6c);                         // -> wr_uslt_sub_sb1.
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
      IF GE JUMP (PC, 0xb);                   // -> wr_uslt_else_238.
      R0 = 0x3f800000;                  // 1.0
      DM(54, I2) = R0;
      JUMP (PC, 0x8);                         // -> wr_uslt_fi_239.
.GLOBAL wr_uslt_else_238.;
wr_uslt_else_238.:
      R0 = 0x3e99999a;                  // 0.30000001192092896
      DM(54, I2) = R0;
.GLOBAL wr_uslt_fi_239.;
wr_uslt_fi_239.:
      R0 = R0 - R0;                     // 0.0
      I12 = 0x826169;                        // return address - 1: wr_uslt_ret_240. - 1
      JUMP (PC, 0x2ed7);                         // -> wr_uslt_sub_sb2.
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
      IF LE JUMP (PC, 0xb);                   // -> wr_uslt_else_241.
      R0 = 0x40000000;                  // 2.0
      DM(-30, I0) = R0;
      JUMP (PC, 0x6);                         // -> wr_uslt_fi_242.
.GLOBAL wr_uslt_else_241.;
wr_uslt_else_241.:
      R0 = R0 - R0;                     // 0.0
      DM(-30, I0) = R0;
.GLOBAL wr_uslt_fi_242.;
wr_uslt_fi_242.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-31, I0);
      F0 = F0 - F1;
      R1 = DM(36, I5);
      F0 = F1 * F0;
      R1 = DM(36, I5);
      R2 = DM(-31, I0);
      F1 = F1 * F2;
      R2 = DM(54, I2);
      F1 = F1 * F2;
      R2 = DM(-30, I0);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(36, I5) = R0;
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
      IF GE JUMP (PC, 0x7);                   // -> wr_uslt_else_243.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_uslt_else_243.;
wr_uslt_else_243.:
      F0 = F0 - F14;
      DM(57, I2) = R0;
      R0 = 0x3f19999a;                  // 0.6000000238418579
      DM(117, I5) = R0;
      R12 = DM(-16, I5);
      R9 = 0x1b0;
      R12 = R12 + R9;
      I0 = R12;
      I12 = 0x8261f1;                        // return address - 1: wr_uslt_rret_244. - 1
      JUMP (PC, 0x2b32);                         // -> wr_uslt_rt_s_wand1_1.
.GLOBAL wr_uslt_rret_244.;
wr_uslt_rret_244.:
      R12 = -0x6fffc780;
      I0 = R12;                         // the cold words' window (area 0)
      R0 = 0x41300000;                  // 11.0
      DM(117, I5) = R0;
      R12 = DM(-16, I5);
      R9 = 0x1b8;
      R12 = R12 + R9;
      I0 = R12;
      I12 = 0x826209;                        // return address - 1: wr_uslt_rret_245. - 1
      JUMP (PC, 0x2b1a);                         // -> wr_uslt_rt_s_wand1_1.
.GLOBAL wr_uslt_rret_245.;
wr_uslt_rret_245.:
      R12 = -0x6fffc780;
      I0 = R12;                         // the cold words' window (area 0)
      R0 = 0x40e00000;                  // 7.0
      DM(117, I5) = R0;
      R12 = DM(-16, I5);
      R9 = 0x1c0;
      R12 = R12 + R9;
      I0 = R12;
      I12 = 0x826221;                        // return address - 1: wr_uslt_rret_246. - 1
      JUMP (PC, 0x2b02);                         // -> wr_uslt_rt_s_wand1_1.
.GLOBAL wr_uslt_rret_246.;
wr_uslt_rret_246.:
      R12 = -0x6fffc780;
      I0 = R12;                         // the cold words' window (area 0)
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      R1 = DM(57, I2);
      F0 = F0 * F1;
      I12 = 0x826232;                        // return address - 1: wr_uslt_ret_247. - 1
      JUMP (PC, 0x2e50);                         // -> wr_uslt_sub_o_sinf.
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
      R1 = DM(65, I5);
      R2 = DM(65, I5);
      F1 = F1 * F2;
      R2 = 0x41c80000;                  // 25.0
      F1 = F1 * F2;
      R2 = DM(110, I2);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(6, I5) = R0;
      R0 = DM(67, I2);
      R1 = 0x3;
      COMP(R0, R1);
      IF EQ JUMP (PC, 0xe);                   // -> wr_uslt_else_248.
      R0 = DM(59, I2);
      R1 = 0x42c80000;                  // 100.0
      F0 = F0 * F1;
      DM(36, I0) = R0;
      JUMP (PC, 0x6);                         // -> wr_uslt_fi_249.
.GLOBAL wr_uslt_else_248.;
wr_uslt_else_248.:
      R0 = R0 - R0;                     // 0.0
      DM(36, I0) = R0;
.GLOBAL wr_uslt_fi_249.;
wr_uslt_fi_249.:
      R0 = DM(6, I5);
      R1 = DM(36, I0);
      F0 = F0 + F1;
      DM(6, I5) = R0;
      R0 = DM(-31, I0);
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      COMP(F0, F1);
      IF LE JUMP (PC, 0xa);                   // -> wr_uslt_else_250.
      R0 = DM(6, I5);
      R1 = DM(40, I2);
      F0 = F0 + F1;
      DM(6, I5) = R0;
.GLOBAL wr_uslt_else_250.;
wr_uslt_else_250.:
      R0 = DM(64, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xa);                   // -> wr_uslt_else_251.
      R0 = R0 - R0;                     // 0.0
      DM(65, I0) = R0;
      JUMP (PC, 0x9);                         // -> wr_uslt_fi_252.
.GLOBAL wr_uslt_else_251.;
wr_uslt_else_251.:
      R0 = 0x3e800000;                  // 0.25
      DM(65, I0) = R0;
.GLOBAL wr_uslt_fi_252.;
wr_uslt_fi_252.:
      R0 = 0x3f19999a;                  // 0.6000000238418579
      R1 = DM(-17, I5);
      F0 = F0 * F1;
      R1 = 0x3e19999a;                  // 0.15000000596046448
      F0 = F1 + F0;
      R1 = DM(86, I5);
      F0 = F0 * F1;
      R1 = DM(65, I0);
      F0 = F0 * F1;
      DM(105, I0) = R0;
      R0 = DM(51, I5);
      R1 = 0x3df5c28f;                  // 0.11999999731779099
      F0 = F0 * F1;
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      F0 = F1 + F0;
      DM(67, I0) = R0;
      R0 = DM(67, I0);
      I12 = 0x8262d0;                        // return address - 1: wr_uslt_ret_253. - 1
      JUMP (PC, 0x2d93);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_253.;
wr_uslt_ret_253.:
      R1 = DM(-32, I0);
      R2 = -0x40800000;                 // -1.0
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x8262e2;                        // return address - 1: wr_uslt_ret_254. - 1
      JUMP (PC, 0x2c88);                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_254.;
wr_uslt_ret_254.:
      R1 = DM(105, I0);
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      I12 = 0x8262f2;                        // return address - 1: wr_uslt_ret_255. - 1
      JUMP (PC, 0x2cde);                         // -> wr_uslt_sub_s_log2.
.GLOBAL wr_uslt_ret_255.;
wr_uslt_ret_255.:
      R1 = 0x44960000;                  // 1200.0
      F0 = F1 * F0;
      DM(50, I0) = R0;
      R0 = DM(6, I5);
      R1 = DM(50, I0);
      F0 = F0 + F1;
      DM(6, I5) = R0;
      R0 = DM(56, I2);
      R1 = 0x3f2b9a18;                  // 0.6703200340270996
      F0 = F0 * F1;
      DM(56, I2) = R0;
      R0 = DM(64, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x45);                   // -> wr_uslt_else_256.
      R0 = DM(65, I5);
      R1 = 0x3eb33333;                  // 0.3499999940395355
      COMP(F0, F1);
      IF LE JUMP (PC, 0x3b);                   // -> wr_uslt_else_257.
      R0 = DM(36, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP (PC, 0x34);                   // -> wr_uslt_else_258.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x826327;                        // return address - 1: wr_uslt_ret_259. - 1
      JUMP (PC, 0x2c86);                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_259.;
wr_uslt_ret_259.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(65, I5);
      R2 = DM(65, I5);
      F1 = F1 * F2;
      R2 = DM(65, I5);
      F1 = F1 * F2;
      R2 = 0x3a2ec33e;                  // 0.0006666666595265269
      F1 = F1 * F2;
      R2 = 0x40c00000;                  // 6.0
      F1 = F1 * F2;
      COMP(F0, F1);
      IF GE JUMP (PC, 0x11);                   // -> wr_uslt_else_260.
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(65, I5);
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
      R0 = DM(6, I5);
      R1 = 0x3a5a740e;                  // 0.0008333333535119891
      F0 = F0 * F1;
      I12 = 0x82635d;                        // return address - 1: wr_uslt_ret_261. - 1
      JUMP (PC, 0x2c0d);                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_261.;
wr_uslt_ret_261.:
      R1 = DM(61, I2);
      F0 = F1 * F0;
      DM(-6, I0) = R0;
      R0 = DM(-6, I0);
      R1 = 0x41c80000;                  // 25.0
      F0 = MAX(F0, F1);
      I12 = 0x826370;                        // return address - 1: wr_uslt_ret_262. - 1
      JUMP (PC, 0x2cf3);                         // -> wr_uslt_sub_recip.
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
      R2 = DM(51, I5);
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 - F1;
      F0 = F0 * F1;
      DM(41, I5) = R0;
      R0 = DM(-3, I0);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF EQ JUMP (PC, 0x2e);                   // -> wr_uslt_else_263.
      R0 = DM(-3, I0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x1a);                   // -> wr_uslt_else_264.
      R1 = 0xda24260;                   // 1.0000000031710769e-30
      F1 = MAX(F0, F1);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x8263c5;                        // return address - 1: wr_uslt_ret_265. - 1
      JUMP (PC, 0x2d7d);                         // -> wr_uslt_sub_rsqrt.
.GLOBAL wr_uslt_ret_265.;
wr_uslt_ret_265.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      JUMP (PC, 0x4);                         // -> wr_uslt_fi_266.
.GLOBAL wr_uslt_else_264.;
wr_uslt_else_264.:
      R0 = R0 - R0;                     // 0.0
.GLOBAL wr_uslt_fi_266.;
wr_uslt_fi_266.:
      I12 = 0x8263d4;                        // return address - 1: wr_uslt_ret_267. - 1
      JUMP (PC, 0x2c8f);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_267.;
wr_uslt_ret_267.:
      R1 = DM(41, I5);
      F0 = F1 * F0;
      DM(41, I5) = R0;
.GLOBAL wr_uslt_else_263.;
wr_uslt_else_263.:
      R0 = DM(41, I5);
      R1 = 0x3da3d70a;                  // 0.07999999821186066
      F0 = MAX(F0, F1);
      R1 = 0x3f733333;                  // 0.949999988079071
      F0 = MIN(F0, F1);
      DM(41, I5) = R0;
      I12 = 0x8263ee;                        // return address - 1: wr_uslt_ret_268. - 1
      JUMP (PC, 0x2c75);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_268.;
wr_uslt_ret_268.:
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(41, I5);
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
      DM(-28, I5) = R0;
      R0 = DM(13, I0);
      R1 = DM(-28, I5);
      F0 = F0 - F1;
      R1 = 0x3fc00000;                  // 1.5
      F0 = MAX(F0, F1);
      R1 = 0x44ff8000;                  // 2044.0
      F0 = MIN(F0, F1);
      DM(-27, I5) = R0;
      R0 = DM(-9, I0);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = DM(-28, I5);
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
      I12 = 0x826467;                        // return address - 1: wr_uslt_ret_269. - 1
      JUMP (PC, 0x2bfc);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_269.;
wr_uslt_ret_269.:
      DM(39, I5) = R0;
      R0 = DM(-31, I0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x16);                   // -> wr_uslt_else_270.
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(-31, I0);
      F0 = F0 * F1;
      R1 = DM(-31, I0);
      F0 = F0 * F1;
      R1 = 0x3f7eb852;                  // 0.9950000047683716
      F0 = F1 - F0;
      DM(33, I5) = R0;
      JUMP (PC, 0x8);                         // -> wr_uslt_fi_271.
.GLOBAL wr_uslt_else_270.;
wr_uslt_else_270.:
      R0 = 0x3f7eb852;                  // 0.9950000047683716
      DM(33, I5) = R0;
.GLOBAL wr_uslt_fi_271.;
wr_uslt_fi_271.:
      R0 = DM(121, I5);
      R1 = 0x42280000;                  // 42.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x14);                   // -> wr_uslt_else_272.
      R0 = DM(121, I5);
      R1 = 0x42280000;                  // 42.0
      F0 = F0 - F1;
      R1 = 0x3c40c0c1;                  // 0.0117647061124444
      F0 = F0 * F1;
      DM(90, I5) = R0;
      JUMP (PC, 0x7);                         // -> wr_uslt_fi_273.
.GLOBAL wr_uslt_else_272.;
wr_uslt_else_272.:
      R0 = R0 - R0;                     // 0.0
      DM(90, I5) = R0;
.GLOBAL wr_uslt_fi_273.;
wr_uslt_fi_273.:
      R0 = -0x4099999a;                 // -0.8999999761581421
      R1 = DM(90, I5);
      F0 = F0 * F1;
      DM(35, I5) = R0;
      R0 = DM(90, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x54);                   // -> wr_uslt_else_274.
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(35, I5);
      F0 = F0 + F1;
      I12 = 0x8264c4;                        // return address - 1: wr_uslt_ret_275. - 1
      JUMP (PC, 0x2b9f);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_275.;
wr_uslt_ret_275.:
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(35, I5);
      F1 = F1 - F2;
      F0 = F1 * F0;
      DM(6, I0) = R0;
      R0 = DM(6, I0);
      R1 = DM(13, I0);
      R2 = 0x3e800000;                  // 0.25
      F1 = F1 * F2;
      COMP(F0, F1);
      IF LE JUMP (PC, 0x21);                   // -> wr_uslt_else_276.
      R0 = DM(13, I0);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 * F1;
      DM(6, I0) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(6, I0);
      F0 = F0 + F1;
      I12 = 0x8264ee;                        // return address - 1: wr_uslt_ret_277. - 1
      JUMP (PC, 0x2b75);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_277.;
wr_uslt_ret_277.:
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(6, I0);
      F1 = F1 - F2;
      F0 = F1 * F0;
      DM(35, I5) = R0;
.GLOBAL wr_uslt_else_276.;
wr_uslt_else_276.:
      R0 = DM(-28, I5);
      R1 = DM(6, I0);
      F0 = F0 - F1;
      R1 = 0x3fc00000;                  // 1.5
      F0 = MAX(F0, F1);
      R1 = 0x44ff8000;                  // 2044.0
      F0 = MIN(F0, F1);
      DM(-28, I5) = R0;
.GLOBAL wr_uslt_else_274.;
wr_uslt_else_274.:
      R0 = DM(126, I5);
      R1 = 0x425c0000;                  // 55.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x25);                   // -> wr_uslt_else_278.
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
      DM(87, I5) = R0;
      JUMP (PC, 0x8);                         // -> wr_uslt_fi_279.
.GLOBAL wr_uslt_else_278.;
wr_uslt_else_278.:
      R0 = 0x1;
      DM(87, I5) = R0;
.GLOBAL wr_uslt_fi_279.;
wr_uslt_fi_279.:
      R0 = DM(127, I5);
      R1 = 0x42000000;                  // 32.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x13);                   // -> wr_uslt_else_280.
      R0 = DM(127, I5);
      R1 = 0x42000000;                  // 32.0
      F0 = F0 - F1;
      R1 = 0x3c2c7692;                  // 0.010526316240429878
      F0 = F0 * F1;
      DM(-31, I5) = R0;
      JUMP (PC, 0x6);                         // -> wr_uslt_fi_281.
.GLOBAL wr_uslt_else_280.;
wr_uslt_else_280.:
      R0 = R0 - R0;                     // 0.0
      DM(-31, I5) = R0;
.GLOBAL wr_uslt_fi_281.;
wr_uslt_fi_281.:
      R0 = DM(-17, I5);
      R1 = 0x3f59999a;                  // 0.8500000238418579
      F0 = F0 * F1;
      R1 = DM(-10, I0);
      F0 = F0 + F1;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      R2 = DM(65, I5);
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
      DM(31, I5) = R0;
      R0 = DM(29, I0);
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F0 * F1;
      R1 = 0x3f6b851f;                  // 0.9200000166893005
      F0 = F1 - F0;
      DM(32, I5) = R0;
      R0 = DM(14, I0);
      R1 = 0x3f333333;                  // 0.699999988079071
      COMP(F0, F1);
      IF LE JUMP (PC, 0x12);                   // -> wr_uslt_else_282.
      R0 = DM(14, I0);
      R1 = 0x3f333333;                  // 0.699999988079071
      F0 = F0 - F1;
      R1 = 0x3fcccccd;                  // 1.600000023841858
      F0 = F0 * F1;
      DM(58, I5) = R0;
      JUMP (PC, 0x6);                         // -> wr_uslt_fi_283.
.GLOBAL wr_uslt_else_282.;
wr_uslt_else_282.:
      R0 = R0 - R0;                     // 0.0
      DM(58, I5) = R0;
.GLOBAL wr_uslt_fi_283.;
wr_uslt_fi_283.:
      R0 = DM(104, I0);
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      I12 = 0x8265b5;                        // return address - 1: wr_uslt_ret_284. - 1
      JUMP (PC, 0x2aae);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_284.;
wr_uslt_ret_284.:
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x8265c3;                        // return address - 1: wr_uslt_ret_285. - 1
      JUMP (PC, 0x29a7);                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_285.;
wr_uslt_ret_285.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(93, I5) = R0;
      R0 = 0x3a35fb2d;                  // 0.0006942030158825219
      DM(94, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      R1 = DM(24, I0);
      F0 = F0 * F1;
      R1 = DM(52, I0);
      F0 = F0 + F1;
      R1 = DM(65, I5);
      R2 = 0x3e19999a;                  // 0.15000000596046448
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = MIN(F1, F0);
      DM(38, I5) = R0;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      COMP(F0, F1);
      IF LE JUMP (PC, 0x14);                   // -> wr_uslt_else_286.
      R0 = DM(38, I5);
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F0 - F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F1 + F0;
      DM(38, I5) = R0;
.GLOBAL wr_uslt_else_286.;
wr_uslt_else_286.:
      R0 = DM(51, I5);
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x3ff33333;                  // 1.899999976158142
      F0 = F0 * F1;
      I12 = 0x826611;                        // return address - 1: wr_uslt_ret_287. - 1
      JUMP (PC, 0x2959);                         // -> wr_uslt_sub_exp2.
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
      I12 = 0x82662d;                        // return address - 1: wr_uslt_ret_288. - 1
      JUMP (PC, 0x2a36);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_288.;
wr_uslt_ret_288.:
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x82663b;                        // return address - 1: wr_uslt_ret_289. - 1
      JUMP (PC, 0x292f);                         // -> wr_uslt_sub_exp2.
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
      I12 = 0x826659;                        // return address - 1: wr_uslt_ret_290. - 1
      JUMP (PC, 0x2a29);                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_290.;
wr_uslt_ret_290.:
      R1 = DM(-15, I0);
      F0 = F1 * F0;
      DM(341, I5) = R0;
      R0 = DM(-22, I0);
      I12 = 0x826668;                        // return address - 1: wr_uslt_ret_291. - 1
      JUMP (PC, 0x2a1a);                         // -> wr_uslt_sub_o_sinf.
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
      I12 = 0x82668b;                        // return address - 1: wr_uslt_ret_292. - 1
      JUMP (PC, 0x29f7);                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_292.;
wr_uslt_ret_292.:
      R1 = DM(-15, I0);
      F0 = F1 * F0;
      DM(342, I5) = R0;
      R0 = DM(-22, I0);
      I12 = 0x82669a;                        // return address - 1: wr_uslt_ret_293. - 1
      JUMP (PC, 0x29e8);                         // -> wr_uslt_sub_o_sinf.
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
      I12 = 0x8266bd;                        // return address - 1: wr_uslt_ret_294. - 1
      JUMP (PC, 0x29c5);                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_294.;
wr_uslt_ret_294.:
      R1 = DM(-15, I0);
      F0 = F1 * F0;
      DM(343, I5) = R0;
      R0 = DM(-22, I0);
      I12 = 0x8266cc;                        // return address - 1: wr_uslt_ret_295. - 1
      JUMP (PC, 0x29b6);                         // -> wr_uslt_sub_o_sinf.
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
      I12 = 0x8266ef;                        // return address - 1: wr_uslt_ret_296. - 1
      JUMP (PC, 0x2993);                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_296.;
wr_uslt_ret_296.:
      R1 = DM(-15, I0);
      F0 = F1 * F0;
      DM(344, I5) = R0;
      R0 = DM(-22, I0);
      I12 = 0x8266fe;                        // return address - 1: wr_uslt_ret_297. - 1
      JUMP (PC, 0x2984);                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_297.;
wr_uslt_ret_297.:
      R1 = DM(-15, I0);
      F0 = F1 * F0;
      DM(348, I5) = R0;
      R0 = DM(80, I5);
      R1 = 0x40900000;                  // 4.5
      F0 = F0 * F1;
      R1 = DM(24, I2);
      R2 = 0x40000000;                  // 2.0
      F1 = F1 * F2;
      R2 = DM(80, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      I12 = 0x82671d;                        // return address - 1: wr_uslt_ret_298. - 1
      JUMP (PC, 0x284d);                         // -> wr_uslt_sub_exp2.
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
      I12 = 0x826744;                        // return address - 1: wr_uslt_ret_299. - 1
      JUMP (PC, 0x293e);                         // -> wr_uslt_sub_o_sinf.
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
      IF GE JUMP (PC, 0x17);                   // -> wr_uslt_else_300.
      R0 = DM(-27, I0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP (PC, 0xb);                   // -> wr_uslt_else_301.
      R0 = -0x4c29406b;                 // -1.0000000116860974e-07
      DM(-27, I0) = R0;
      JUMP (PC, 0x8);                         // -> wr_uslt_fi_302.
.GLOBAL wr_uslt_else_301.;
wr_uslt_else_301.:
      R0 = 0x33d6bf95;                  // 1.0000000116860974e-07
      DM(-27, I0) = R0;
.GLOBAL wr_uslt_fi_302.;
wr_uslt_fi_302.:
.GLOBAL wr_uslt_else_300.;
wr_uslt_else_300.:
      R0 = DM(0, I0);
      I12 = 0x826773;                        // return address - 1: wr_uslt_ret_303. - 1
      JUMP (PC, 0x290f);                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_303.;
wr_uslt_ret_303.:
      R1 = DM(-27, I0);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x82677f;                        // return address - 1: wr_uslt_ret_304. - 1
      JUMP (PC, 0x28e4);                         // -> wr_uslt_sub_recip.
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
      I12 = 0x82679b;                        // return address - 1: wr_uslt_ret_305. - 1
      JUMP (PC, 0x28c8);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_305.;
wr_uslt_ret_305.:
      DM(76, I5) = R0;
      R0 = DM(16, I0);
      R1 = DM(76, I5);
      F0 = F0 * F1;
      DM(77, I5) = R0;
      R0 = DM(16, I0);
      R1 = DM(77, I5);
      F0 = F0 * F1;
      DM(78, I5) = R0;
      R0 = 0x40800000;                  // 4.0
      R1 = DM(74, I5);
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      R0 = TRUNC F0;
      R12 = 0x2;
      R0 = R12 + R0;
      DM(95, I5) = R0;
      R0 = DM(64, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x15d);                   // -> wr_uslt_else_306.
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-8, I0);
      F0 = F0 + F1;
      DM(74, I0) = R0;
      R0 = 0x6;
      DM(-33, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(26, I5) = R0;
      DM(25, I5) = R0;
.GLOBAL wr_uslt_vloop_307.;
wr_uslt_vloop_307.:
      R9 = DM(26, I5);
      R9 = LSHIFT R9 BY 2;
      R12 = DM(-15, I5);
      R12 = R12 + R9;
      I3 = R12;
      R12 = -0x6efffb0c;
      R12 = R12 + R9;
      I4 = R12;
      R12 = DM(26, I5);
      R12 = LSHIFT R12 BY 2;
      R13 = -0x6dffff60;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(54, I0) = R0;
      R0 = DM(25, I5);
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
      DM(-18, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP (PC, 0x9);                   // -> wr_uslt_else_308.
      R0 = R0 - R0;                     // 0.0
      DM(53, I0) = R0;
      JUMP (PC, 0x18);                         // -> wr_uslt_fi_309.
.GLOBAL wr_uslt_else_308.;
wr_uslt_else_308.:
      R0 = DM(-18, I5);
      I12 = 0x826828;                        // return address - 1: wr_uslt_ret_310. - 1
      JUMP (PC, 0x27a8);                         // -> wr_uslt_sub_s_log2.
.GLOBAL wr_uslt_ret_310.;
wr_uslt_ret_310.:
      R1 = DM(74, I0);
      F0 = F1 * F0;
      I12 = 0x826833;                        // return address - 1: wr_uslt_ret_311. - 1
      JUMP (PC, 0x2737);                         // -> wr_uslt_sub_exp2.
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
      DM(17, I5) = R0;
      R0 = DM(148, I3);
      R1 = DM(112, I5);
      F0 = F0 * F1;
      R1 = 0x3b23d70a;                  // 0.0024999999441206455
      F0 = F0 * F1;
      I12 = 0x82685f;                        // return address - 1: wr_uslt_ret_312. - 1
      JUMP (PC, 0x270b);                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_312.;
wr_uslt_ret_312.:
      R1 = DM(17, I5);
      F0 = F1 * F0;
      DM(17, I5) = R0;
      R1 = 0x469c4000;                  // 20000.0
      F0 = MIN(F0, F1);
      DM(17, I5) = R0;
      R0 = 0x3f19999a;                  // 0.6000000238418579
      R1 = DM(25, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(-3, I0);
      F0 = F0 * F1;
      I12 = 0x826880;                        // return address - 1: wr_uslt_ret_313. - 1
      JUMP (PC, 0x27e3);                         // -> wr_uslt_sub_recip.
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
      R3 = DM(51, I5);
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
      I12 = 0x8268b5;                        // return address - 1: wr_uslt_ret_314. - 1
      JUMP (PC, 0x27ae);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_314.;
wr_uslt_ret_314.:
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x8268c3;                        // return address - 1: wr_uslt_ret_315. - 1
      JUMP (PC, 0x26a7);                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_315.;
wr_uslt_ret_315.:
      DM(100, I5) = R0;
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      R1 = DM(17, I5);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      R1 = 0x3fc90fdb;                  // 1.5707963705062866
      F0 = F0 + F1;
      I12 = 0x8268da;                        // return address - 1: wr_uslt_ret_316. - 1
      JUMP (PC, 0x27a8);                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_316.;
wr_uslt_ret_316.:
      R1 = DM(100, I5);
      F0 = F1 * F0;
      DM(79, I0) = R0;
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      R1 = DM(17, I5);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      I12 = 0x8268f2;                        // return address - 1: wr_uslt_ret_317. - 1
      JUMP (PC, 0x2790);                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_317.;
wr_uslt_ret_317.:
      R1 = DM(100, I5);
      F0 = F1 * F0;
      DM(78, I0) = R0;
      R9 = DM(26, I5);
      R9 = LSHIFT R9 BY 2;
      R12 = -0x6efff98c;
      R12 = R12 + R9;
      I4 = R12;
      R0 = DM(79, I0);
      DM(0, I4) = R0;
      R0 = DM(78, I0);
      DM(6, I4) = R0;
      R0 = DM(25, I5);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(25, I5) = R0;
      R9 = DM(26, I5);
      R12 = 0x1;
      R9 = R12 + R9;
      DM(26, I5) = R9;
      R0 = DM(-33, I5);
      R0 = R0 - R12;
      DM(-33, I5) = R0;
      IF NE JUMP (PC, -0x145);                   // -> wr_uslt_vloop_307.
.GLOBAL wr_uslt_else_306.;
wr_uslt_else_306.:
      R0 = DM(64, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x2c0);                   // -> wr_uslt_else_318.
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-12, I0);
      F0 = F0 - F1;
      R1 = 0x3e19999a;                  // 0.15000000596046448
      F0 = F0 * F1;
      R1 = 0x3cf5c28f;                  // 0.029999999329447746
      F0 = F1 + F0;
      R1 = DM(-17, I5);
      R2 = 0x3da3d70a;                  // 0.07999999821186066
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(94, I0) = R0;
      R0 = 0x41f00000;                  // 30.0
      R1 = DM(30, I2);
      F0 = F0 * F1;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      R2 = DM(-17, I5);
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
      R2 = DM(86, I5);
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
      I12 = 0x8269ce;                        // return address - 1: wr_uslt_ret_319. - 1
      JUMP (PC, 0x259c);                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_319.;
wr_uslt_ret_319.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(43, I5) = R0;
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
      I12 = 0x8269f8;                        // return address - 1: wr_uslt_ret_320. - 1
      JUMP (PC, 0x266b);                         // -> wr_uslt_sub_recip.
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
      DM(-18, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP (PC, 0x9);                   // -> wr_uslt_else_321.
      R0 = R0 - R0;                     // 0.0
      DM(45, I0) = R0;
      JUMP (PC, 0x18);                         // -> wr_uslt_fi_322.
.GLOBAL wr_uslt_else_321.;
wr_uslt_else_321.:
      R0 = DM(-18, I5);
      I12 = 0x826a1e;                        // return address - 1: wr_uslt_ret_323. - 1
      JUMP (PC, 0x25b2);                         // -> wr_uslt_sub_s_log2.
.GLOBAL wr_uslt_ret_323.;
wr_uslt_ret_323.:
      R1 = 0x3f333333;                  // 0.699999988079071
      F0 = F1 * F0;
      I12 = 0x826a29;                        // return address - 1: wr_uslt_ret_324. - 1
      JUMP (PC, 0x2541);                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_324.;
wr_uslt_ret_324.:
      DM(45, I0) = R0;
.GLOBAL wr_uslt_fi_322.;
wr_uslt_fi_322.:
      R0 = -0x408ccccd;                 // -0.949999988079071
      R1 = DM(45, I0);
      F0 = F0 * F1;
      DM(44, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(44, I5);
      F0 = F0 + F1;
      I12 = 0x826a3f;                        // return address - 1: wr_uslt_ret_325. - 1
      JUMP (PC, 0x2624);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_325.;
wr_uslt_ret_325.:
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(44, I5);
      F1 = F1 - F2;
      F0 = F1 * F0;
      R1 = DM(39, I0);
      COMP(F0, F1);
      IF LE JUMP (PC, 0x19);                   // -> wr_uslt_else_326.
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(39, I0);
      F0 = F0 + F1;
      I12 = 0x826a59;                        // return address - 1: wr_uslt_ret_327. - 1
      JUMP (PC, 0x260a);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_327.;
wr_uslt_ret_327.:
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(39, I0);
      F1 = F1 - F2;
      F0 = F1 * F0;
      DM(44, I5) = R0;
.GLOBAL wr_uslt_else_326.;
wr_uslt_else_326.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(44, I5);
      F0 = F0 + F1;
      I12 = 0x826a6f;                        // return address - 1: wr_uslt_ret_328. - 1
      JUMP (PC, 0x25f4);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_328.;
wr_uslt_ret_328.:
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(44, I5);
      F1 = F1 - F2;
      R2 = 0x40800000;                  // 4.0
      F1 = F2 * F1;
      F0 = F1 * F0;
      R1 = DM(43, I5);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x826a88;                        // return address - 1: wr_uslt_ret_329. - 1
      JUMP (PC, 0x25db);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_329.;
wr_uslt_ret_329.:
      F1 = PASS F0;
      F0 = PASS F2;
      R2 = 0x3f800000;                  // 1.0
      R3 = DM(43, I5);
      F2 = F2 - F3;
      F1 = F2 * F1;
      R2 = DM(48, I0);
      F1 = F2 - F1;
      F0 = F1 - F0;
      R1 = 0x40000000;                  // 2.0
      F0 = MAX(F0, F1);
      R1 = 0x44ff8000;                  // 2044.0
      F0 = MIN(F0, F1);
      DM(42, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-26, I0);
      F0 = F0 - F1;
      DM(51, I0) = R0;
      R0 = DM(51, I0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x1a);                   // -> wr_uslt_else_330.
      R1 = 0xda24260;                   // 1.0000000031710769e-30
      F1 = MAX(F0, F1);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x826ac4;                        // return address - 1: wr_uslt_ret_331. - 1
      JUMP (PC, 0x267e);                         // -> wr_uslt_sub_rsqrt.
.GLOBAL wr_uslt_ret_331.;
wr_uslt_ret_331.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      JUMP (PC, 0x4);                         // -> wr_uslt_fi_332.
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
      R2 = DM(51, I5);
      F1 = F1 + F2;
      F0 = F0 * F1;
      R1 = DM(-3, I0);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x826aed;                        // return address - 1: wr_uslt_ret_333. - 1
      JUMP (PC, 0x2576);                         // -> wr_uslt_sub_recip.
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
      I12 = 0x826b0d;                        // return address - 1: wr_uslt_ret_334. - 1
      JUMP (PC, 0x2556);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_334.;
wr_uslt_ret_334.:
      R1 = -0x3fc00000;                 // -3.0
      R2 = 0x40549a78;                  // 3.321928024291992
      F1 = F1 * F2;
      F0 = F1 * F0;
      I12 = 0x826b1c;                        // return address - 1: wr_uslt_ret_335. - 1
      JUMP (PC, 0x244e);                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_335.;
wr_uslt_ret_335.:
      DM(45, I5) = R0;
      R0 = 0x40000000;                  // 2.0
      R1 = DM(-14, I0);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = 0x3fc00000;                  // 1.5
      R2 = DM(65, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(46, I5) = R0;
      I12 = 0x826b39;                        // return address - 1: wr_uslt_ret_336. - 1
      JUMP (PC, 0x252a);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_336.;
wr_uslt_ret_336.:
      DM(47, I5) = R0;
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
      I12 = 0x826b5a;                        // return address - 1: wr_uslt_ret_337. - 1
      JUMP (PC, 0x2528);                         // -> wr_uslt_sub_o_sinf.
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
      IF GE JUMP (PC, 0x17);                   // -> wr_uslt_else_338.
      R0 = DM(-27, I0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP (PC, 0xb);                   // -> wr_uslt_else_339.
      R0 = -0x4c29406b;                 // -1.0000000116860974e-07
      DM(-27, I0) = R0;
      JUMP (PC, 0x8);                         // -> wr_uslt_fi_340.
.GLOBAL wr_uslt_else_339.;
wr_uslt_else_339.:
      R0 = 0x33d6bf95;                  // 1.0000000116860974e-07
      DM(-27, I0) = R0;
.GLOBAL wr_uslt_fi_340.;
wr_uslt_fi_340.:
.GLOBAL wr_uslt_else_338.;
wr_uslt_else_338.:
      R0 = DM(0, I0);
      I12 = 0x826b89;                        // return address - 1: wr_uslt_ret_341. - 1
      JUMP (PC, 0x24f9);                         // -> wr_uslt_sub_o_sinf.
.GLOBAL wr_uslt_ret_341.;
wr_uslt_ret_341.:
      R1 = DM(-27, I0);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x826b95;                        // return address - 1: wr_uslt_ret_342. - 1
      JUMP (PC, 0x24ce);                         // -> wr_uslt_sub_recip.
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
      I12 = 0x826bad;                        // return address - 1: wr_uslt_ret_343. - 1
      JUMP (PC, 0x24b6);                         // -> wr_uslt_sub_recip.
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
      I12 = 0x826bc5;                        // return address - 1: wr_uslt_ret_344. - 1
      JUMP (PC, 0x249e);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_344.;
wr_uslt_ret_344.:
      DM(48, I5) = R0;
      R0 = DM(17, I0);
      R1 = DM(48, I5);
      F0 = F0 * F1;
      DM(49, I5) = R0;
      R0 = DM(17, I0);
      R1 = DM(49, I5);
      F0 = F0 * F1;
      DM(50, I5) = R0;
      R0 = 0x3ef0a3d7;                  // 0.4699999988079071
      R1 = DM(-19, I0);
      F0 = F0 * F1;
      R1 = 0x3cf5c28f;                  // 0.029999999329447746
      F0 = F1 + F0;
      R1 = DM(42, I5);
      F0 = F1 * F0;
      R0 = TRUNC F0;
      R12 = 0x1;
      R0 = MAX(R0, R12);
      DM(64, I5) = R0;
.GLOBAL wr_uslt_else_318.;
wr_uslt_else_318.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-0x6fffc7e8);
      F0 = F0 - F1;
      R1 = 0x40400000;                  // 3.0
      F0 = F1 * F0;
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      F0 = F1 + F0;
      DM(117, I5) = R0;
      R12 = DM(-16, I5);
      R9 = 0x1e8;
      R12 = R12 + R9;
      I0 = R12;
      I12 = 0x826c0e;                        // return address - 1: wr_uslt_rret_345. - 1
      JUMP (PC, 0x21d1);                         // -> wr_uslt_rt_s_wand2_1.
.GLOBAL wr_uslt_rret_345.;
wr_uslt_rret_345.:
      R12 = -0x6fffc780;
      I0 = R12;                         // the cold words' window (area 0)
      R0 = DM(64, I2);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x1f7);                   // -> wr_uslt_else_346.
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
      I12 = 0x826c39;                        // return address - 1: wr_uslt_ret_347. - 1
      JUMP (PC, 0x242a);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_347.;
wr_uslt_ret_347.:
      R1 = DM(-32, I0);
      F0 = F1 * F0;
      DM(-28, I0) = R0;
      I12 = 0x826c45;                        // return address - 1: wr_uslt_rret_348. - 1
      JUMP (PC, 0x2125);                         // -> wr_uslt_rt_s_crv.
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
      I12 = 0x826c60;                        // return address - 1: wr_uslt_ret_349. - 1
      JUMP (PC, 0x230a);                         // -> wr_uslt_sub_exp2.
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
      I12 = 0x826cae;                        // return address - 1: wr_uslt_ret_350. - 1
      JUMP (PC, 0x22bc);                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_350.;
wr_uslt_ret_350.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(53, I5) = R0;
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
      DM(54, I5) = R0;
      R0 = DM(5, I0);
      I12 = 0x826cda;                        // return address - 1: wr_uslt_ret_351. - 1
      JUMP (PC, 0x2389);                         // -> wr_uslt_sub_recip.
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
      R1 = DM(54, I5);
      F0 = F0 + F1;
      I12 = 0x826cf5;                        // return address - 1: wr_uslt_ret_352. - 1
      JUMP (PC, 0x236e);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_352.;
wr_uslt_ret_352.:
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(54, I5);
      F1 = F1 - F2;
      F0 = F1 * F0;
      R1 = DM(38, I0);
      COMP(F0, F1);
      IF LE JUMP (PC, 0x19);                   // -> wr_uslt_else_353.
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(38, I0);
      F0 = F0 + F1;
      I12 = 0x826d0f;                        // return address - 1: wr_uslt_ret_354. - 1
      JUMP (PC, 0x2354);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_354.;
wr_uslt_ret_354.:
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(38, I0);
      F1 = F1 - F2;
      F0 = F1 * F0;
      DM(54, I5) = R0;
.GLOBAL wr_uslt_else_353.;
wr_uslt_else_353.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(54, I5);
      F0 = F0 + F1;
      I12 = 0x826d25;                        // return address - 1: wr_uslt_ret_355. - 1
      JUMP (PC, 0x233e);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_355.;
wr_uslt_ret_355.:
      R1 = 0x3f800000;                  // 1.0
      R2 = DM(54, I5);
      F1 = F1 - F2;
      R2 = 0x40800000;                  // 4.0
      F1 = F2 * F1;
      F0 = F1 * F0;
      R1 = DM(53, I5);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x826d3e;                        // return address - 1: wr_uslt_ret_356. - 1
      JUMP (PC, 0x2325);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_356.;
wr_uslt_ret_356.:
      F1 = PASS F0;
      F0 = PASS F2;
      R2 = 0x3f800000;                  // 1.0
      R3 = DM(53, I5);
      F2 = F2 - F3;
      F1 = F2 * F1;
      R2 = DM(49, I0);
      F1 = F2 - F1;
      F0 = F1 - F0;
      R1 = 0x40000000;                  // 2.0
      F0 = MAX(F0, F1);
      R1 = 0x44ff8000;                  // 2044.0
      F0 = MIN(F0, F1);
      DM(52, I5) = R0;
      R0 = DM(-3, I0);
      I12 = 0x826d64;                        // return address - 1: wr_uslt_ret_357. - 1
      JUMP (PC, 0x22ff);                         // -> wr_uslt_sub_recip.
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
      R3 = DM(51, I5);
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
      I12 = 0x826da4;                        // return address - 1: wr_uslt_ret_358. - 1
      JUMP (PC, 0x22bf);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_358.;
wr_uslt_ret_358.:
      R1 = -0x3fc00000;                 // -3.0
      R2 = 0x40549a78;                  // 3.321928024291992
      F1 = F1 * F2;
      F0 = F1 * F0;
      I12 = 0x826db3;                        // return address - 1: wr_uslt_ret_359. - 1
      JUMP (PC, 0x21b7);                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_359.;
wr_uslt_ret_359.:
      DM(55, I5) = R0;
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
      R2 = DM(65, I5);
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 + F1;
      F0 = F0 * F1;
      DM(56, I5) = R0;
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
      I12 = 0x826dff;                        // return address - 1: wr_uslt_ret_360. - 1
      JUMP (PC, 0x2264);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_360.;
wr_uslt_ret_360.:
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x826e0d;                        // return address - 1: wr_uslt_ret_361. - 1
      JUMP (PC, 0x215d);                         // -> wr_uslt_sub_exp2.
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
      DM(-20, I5) = R0;
      R0 = DM(-7, I0);
      R1 = 0x3da3d70a;                  // 0.07999999821186066
      F0 = F0 * F1;
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      F0 = F1 + F0;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      I12 = 0x826e3f;                        // return address - 1: wr_uslt_ret_362. - 1
      JUMP (PC, 0x2224);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_362.;
wr_uslt_ret_362.:
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x826e4d;                        // return address - 1: wr_uslt_ret_363. - 1
      JUMP (PC, 0x211d);                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_363.;
wr_uslt_ret_363.:
      DM(59, I5) = R0;
      R0 = DM(64, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xff);                   // -> wr_uslt_else_364.
      R0 = 0x40490fdb;                  // 3.1415927410125732
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 * F1;
      R1 = 0x3ef0a3d7;                  // 0.4699999988079071
      R2 = DM(-19, I0);
      F1 = F1 * F2;
      R2 = 0x3cf5c28f;                  // 0.029999999329447746
      F1 = F2 + F1;
      F0 = F0 * F1;
      I12 = 0x826e71;                        // return address - 1: wr_uslt_ret_365. - 1
      JUMP (PC, 0x2211);                         // -> wr_uslt_sub_o_sinf.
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
      I12 = 0x826e9b;                        // return address - 1: wr_uslt_ret_366. - 1
      JUMP (PC, 0x21e7);                         // -> wr_uslt_sub_o_sinf.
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
      I12 = 0x826ec5;                        // return address - 1: wr_uslt_ret_367. - 1
      JUMP (PC, 0x21bd);                         // -> wr_uslt_sub_o_sinf.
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
      I12 = 0x826eef;                        // return address - 1: wr_uslt_ret_368. - 1
      JUMP (PC, 0x2193);                         // -> wr_uslt_sub_o_sinf.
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
      I12 = 0x826f19;                        // return address - 1: wr_uslt_ret_369. - 1
      JUMP (PC, 0x2169);                         // -> wr_uslt_sub_o_sinf.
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
      I12 = 0x826f43;                        // return address - 1: wr_uslt_ret_370. - 1
      JUMP (PC, 0x213f);                         // -> wr_uslt_sub_o_sinf.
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
      DM(-23, I5) = R0;
      R0 = DM(66, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF LT JUMP (PC, 0x53);                   // -> wr_uslt_else_371.
      R0 = DM(71, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0xb);                   // -> wr_uslt_else_372.
      R0 = 0x40000000;                  // 2.0
      DM(-21, I0) = R0;
      JUMP (PC, 0x19);                         // -> wr_uslt_fi_373.
.GLOBAL wr_uslt_else_372.;
wr_uslt_else_372.:
      R0 = DM(71, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xb);                   // -> wr_uslt_else_374.
      R0 = 0x40400000;                  // 3.0
      DM(-21, I0) = R0;
      JUMP (PC, 0x8);                         // -> wr_uslt_fi_375.
.GLOBAL wr_uslt_else_374.;
wr_uslt_else_374.:
      R0 = 0x40800000;                  // 4.0
      DM(-21, I0) = R0;
.GLOBAL wr_uslt_fi_375.;
wr_uslt_fi_375.:
.GLOBAL wr_uslt_fi_373.;
wr_uslt_fi_373.:
      R0 = 0x3f400000;                  // 0.75
      R1 = DM(74, I5);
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
      DM(-23, I5) = R0;
      JUMP (PC, 0x8e);                         // -> wr_uslt_fi_376.
.GLOBAL wr_uslt_else_371.;
wr_uslt_else_371.:
      R0 = DM(74, I5);
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      COMP(F0, F1);
      IF LE JUMP (PC, 0x84);                   // -> wr_uslt_else_377.
      R0 = DM(64, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x3d);                   // -> wr_uslt_else_378.
      R0 = DM(71, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0xb);                   // -> wr_uslt_else_379.
      R0 = 0x3f800000;                  // 1.0
      DM(-21, I0) = R0;
      JUMP (PC, 0x19);                         // -> wr_uslt_fi_380.
.GLOBAL wr_uslt_else_379.;
wr_uslt_else_379.:
      R0 = DM(71, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xb);                   // -> wr_uslt_else_381.
      R0 = 0x40000000;                  // 2.0
      DM(-21, I0) = R0;
      JUMP (PC, 0x8);                         // -> wr_uslt_fi_382.
.GLOBAL wr_uslt_else_381.;
wr_uslt_else_381.:
      R0 = 0x40800000;                  // 4.0
      DM(-21, I0) = R0;
.GLOBAL wr_uslt_fi_382.;
wr_uslt_fi_382.:
.GLOBAL wr_uslt_fi_380.;
wr_uslt_fi_380.:
      R0 = DM(-21, I0);
      R1 = DM(74, I5);
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      R0 = TRUNC F0;
      R12 = 0x1;
      R0 = MAX(R0, R12);
      DM(-23, I5) = R0;
      JUMP (PC, 0x43);                         // -> wr_uslt_fi_383.
.GLOBAL wr_uslt_else_378.;
wr_uslt_else_378.:
      R0 = DM(64, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x3a);                   // -> wr_uslt_else_384.
      R0 = DM(71, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0xb);                   // -> wr_uslt_else_385.
      R0 = 0x3f800000;                  // 1.0
      DM(-21, I0) = R0;
      JUMP (PC, 0x19);                         // -> wr_uslt_fi_386.
.GLOBAL wr_uslt_else_385.;
wr_uslt_else_385.:
      R0 = DM(71, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xb);                   // -> wr_uslt_else_387.
      R0 = 0x40000000;                  // 2.0
      DM(-21, I0) = R0;
      JUMP (PC, 0x8);                         // -> wr_uslt_fi_388.
.GLOBAL wr_uslt_else_387.;
wr_uslt_else_387.:
      R0 = 0x40800000;                  // 4.0
      DM(-21, I0) = R0;
.GLOBAL wr_uslt_fi_388.;
wr_uslt_fi_388.:
.GLOBAL wr_uslt_fi_386.;
wr_uslt_fi_386.:
      R0 = DM(-21, I0);
      R1 = DM(74, I5);
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      R0 = TRUNC F0;
      R12 = 0x1;
      R0 = MAX(R0, R12);
      DM(-23, I5) = R0;
.GLOBAL wr_uslt_else_384.;
wr_uslt_else_384.:
.GLOBAL wr_uslt_fi_383.;
wr_uslt_fi_383.:
.GLOBAL wr_uslt_else_377.;
wr_uslt_else_377.:
.GLOBAL wr_uslt_fi_376.;
wr_uslt_fi_376.:
      R0 = DM(6, I5);
      R1 = DM(36, I0);
      F0 = F0 - F1;
      R1 = DM(50, I0);
      F0 = F0 - F1;
      DM(102, I0) = R0;
      R0 = DM(-23, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      R0 = MAX(R0, R12);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(77, I0) = R0;
      R0 = DM(-23, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x2fb);                   // -> wr_uslt_else_389.
      R0 = DM(-23, I5);
      DM(-33, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(25, I5) = R0;
      DM(26, I5) = R0;
.GLOBAL wr_uslt_vloop_390.;
wr_uslt_vloop_390.:
      R9 = DM(26, I5);
      R9 = LSHIFT R9 BY 2;
      R12 = DM(-15, I5);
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
      DM(117, I5) = R0;
      R12 = DM(-16, I5);
      R9 = DM(26, I5);
      R9 = LSHIFT R9 BY 2;
      R12 = R12 + R9;
      R9 = 0x2b0;
      R12 = R12 + R9;
      I0 = R12;
      I12 = 0x827094;                        // return address - 1: wr_uslt_rret_391. - 1
      JUMP (PC, 0x1d92);                         // -> wr_uslt_rt_s_wand1_8.
.GLOBAL wr_uslt_rret_391.;
wr_uslt_rret_391.:
      R12 = -0x6fffc780;
      I0 = R12;                         // the cold words' window (area 0)
      R0 = 0x3ebd70a4;                  // 0.3700000047683716
      R1 = DM(25, I5);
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
      IF GE JUMP (PC, 0x7);                   // -> wr_uslt_else_392.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_uslt_else_392.;
wr_uslt_else_392.:
      F0 = F0 - F14;
      DM(188, I3) = R0;
      R0 = DM(-5, I0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x3e);                   // -> wr_uslt_else_393.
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
      IF GE JUMP (PC, 0x7);                   // -> wr_uslt_else_394.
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
      I12 = 0x827115;                        // return address - 1: wr_uslt_ret_395. - 1
      JUMP (PC, 0x1f4e);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_395.;
wr_uslt_ret_395.:
      R1 = DM(25, I5);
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
      IF NE JUMP (PC, 0xdb);                   // -> wr_uslt_else_396.
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-17, I0);
      F0 = F0 - F1;
      R1 = 0x40400000;                  // 3.0
      F0 = F0 * F1;
      R1 = 0x3ecccccd;                  // 0.4000000059604645
      F0 = F1 + F0;
      I12 = 0x827149;                        // return address - 1: wr_uslt_ret_397. - 1
      JUMP (PC, 0x1f1a);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_397.;
wr_uslt_ret_397.:
      R1 = DM(-32, I0);
      F0 = F1 * F0;
      DM(57, I0) = R0;
      R0 = DM(67, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0xe);                   // -> wr_uslt_else_398.
      R0 = DM(59, I2);
      R1 = 0x42c80000;                  // 100.0
      F0 = F0 * F1;
      DM(15, I0) = R0;
      JUMP (PC, 0xae);                         // -> wr_uslt_fi_399.
.GLOBAL wr_uslt_else_398.;
wr_uslt_else_398.:
      R0 = DM(67, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x3e);                   // -> wr_uslt_else_400.
      R0 = 0x3eb33333;                  // 0.3499999940395355
      R1 = DM(20, I0);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      I12 = 0x82717b;                        // return address - 1: wr_uslt_ret_401. - 1
      JUMP (PC, 0x1ee8);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_401.;
wr_uslt_ret_401.:
      R1 = DM(57, I0);
      F0 = F1 * F0;
      DM(-28, I0) = R0;
      I12 = 0x827187;                        // return address - 1: wr_uslt_rret_402. - 1
      JUMP (PC, 0x1be3);                         // -> wr_uslt_rt_s_crv.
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
      JUMP (PC, 0x6a);                         // -> wr_uslt_fi_403.
.GLOBAL wr_uslt_else_400.;
wr_uslt_else_400.:
      R0 = DM(67, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x2d);                   // -> wr_uslt_else_404.
      R12 = DM(26, I5);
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
      JUMP (PC, 0x37);                         // -> wr_uslt_fi_405.
.GLOBAL wr_uslt_else_404.;
wr_uslt_else_404.:
      R0 = DM(57, I0);
      DM(-28, I0) = R0;
      I12 = 0x8271e2;                        // return address - 1: wr_uslt_rret_406. - 1
      JUMP (PC, 0x1b88);                         // -> wr_uslt_rt_s_crv.
.GLOBAL wr_uslt_rret_406.;
wr_uslt_rret_406.:
      R0 = DM(-24, I0);
      DM(46, I0) = R0;
      R0 = DM(-13, I0);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x16);                   // -> wr_uslt_else_407.
      R0 = DM(-13, I0);
      R1 = DM(46, I0);
      F0 = F0 * F1;
      R1 = 0x40400000;                  // 3.0
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      DM(25, I0) = R0;
      JUMP (PC, 0xf);                         // -> wr_uslt_fi_408.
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
      R12 = DM(26, I5);
      R12 = LSHIFT R12 BY 2;
      R13 = -0x6dffffc0;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(70, I0) = R0;
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      R1 = DM(188, I3);
      F0 = F0 * F1;
      I12 = 0x82723f;                        // return address - 1: wr_uslt_ret_409. - 1
      JUMP (PC, 0x1e43);                         // -> wr_uslt_sub_o_sinf.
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
      R1 = DM(65, I5);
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
      I12 = 0x82728a;                        // return address - 1: wr_uslt_ret_410. - 1
      JUMP (PC, 0x1ce0);                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_410.;
wr_uslt_ret_410.:
      R1 = DM(61, I2);
      F0 = F1 * F0;
      DM(17, I5) = R0;
      R1 = 0x41c80000;                  // 25.0
      F0 = MAX(F0, F1);
      I12 = 0x82729b;                        // return address - 1: wr_uslt_ret_411. - 1
      JUMP (PC, 0x1dc8);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_411.;
wr_uslt_ret_411.:
      R1 = 0x473b8000;                  // 48000.0
      F0 = F1 * F0;
      R1 = 0x447f0000;                  // 1020.0
      F0 = MIN(F0, F1);
      R1 = 0x40000000;                  // 2.0
      F0 = MAX(F0, F1);
      DM(0, I4) = R0;
      R12 = DM(26, I5);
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
      IF NE JUMP (PC, 0x19);                   // -> wr_uslt_else_412.
      R0 = DM(-23, I5);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = DM(60, I0);
      F0 = F1 * F0;
      R1 = DM(25, I5);
      F0 = F0 - F1;
      R1 = R1 - R1;                     // 0.0
      F0 = MAX(F0, F1);
      R1 = 0x3f800000;                  // 1.0
      F0 = MIN(F0, F1);
      DM(61, I0) = R0;
.GLOBAL wr_uslt_else_412.;
wr_uslt_else_412.:
      R0 = DM(36, I5);
      R1 = DM(93, I0);
      F0 = F0 * F1;
      R1 = DM(61, I0);
      F0 = F0 * F1;
      DM(8, I4) = R0;
      R12 = DM(26, I5);
      R12 = LSHIFT R12 BY 2;
      R13 = -0x6dffffe0;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(85, I0) = R0;
      R0 = DM(88, I5);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 * F1;
      R1 = DM(85, I0);
      F0 = F0 * F1;
      DM(24, I4) = R0;
      R9 = DM(26, I5);
      R12 = 0x1000;
      R9 = R9 * R12 (SSI);
      R12 = 0x4000;
      R9 = R12 + R9;
      R12 = DM(-25, I5);
      R9 = R12 + R9;
      DM(16, I4) = R9;
      R0 = DM(25, I5);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(25, I5) = R0;
      R9 = DM(26, I5);
      R12 = 0x1;
      R9 = R12 + R9;
      DM(26, I5) = R9;
      R0 = DM(-33, I5);
      R0 = R0 - R12;
      DM(-33, I5) = R0;
      IF NE JUMP (PC, -0x2ec);                   // -> wr_uslt_vloop_390.
.GLOBAL wr_uslt_else_389.;
wr_uslt_else_389.:
      R0 = R0 - R0;                     // 0
      DM(-21, I5) = R0;
      R0 = DM(66, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF LT JUMP (PC, 0x25);                   // -> wr_uslt_else_413.
      R0 = DM(64, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0xa);                   // -> wr_uslt_else_414.
      R0 = 0x1;
      DM(-21, I5) = R0;
      JUMP (PC, 0x17);                         // -> wr_uslt_fi_415.
.GLOBAL wr_uslt_else_414.;
wr_uslt_else_414.:
      R0 = DM(64, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xa);                   // -> wr_uslt_else_416.
      R0 = 0x1;
      DM(-21, I5) = R0;
      JUMP (PC, 0x7);                         // -> wr_uslt_fi_417.
.GLOBAL wr_uslt_else_416.;
wr_uslt_else_416.:
      R0 = 0x2;
      DM(-21, I5) = R0;
.GLOBAL wr_uslt_fi_417.;
wr_uslt_fi_417.:
.GLOBAL wr_uslt_fi_415.;
wr_uslt_fi_415.:
.GLOBAL wr_uslt_else_413.;
wr_uslt_else_413.:
      R0 = R0 - R0;                     // 0
      DM(-24, I5) = R0;
      R0 = DM(66, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x7);                   // -> wr_uslt_else_418.
      R0 = 0x1;
      DM(-24, I5) = R0;
.GLOBAL wr_uslt_else_418.;
wr_uslt_else_418.:
      R0 = R0 - R0;                     // 0
      DM(66, I5) = R0;
      R0 = DM(66, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x8);                   // -> wr_uslt_else_419.
      R0 = 0x1;
      DM(66, I5) = R0;
.GLOBAL wr_uslt_else_419.;
wr_uslt_else_419.:
      R0 = DM(66, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x8);                   // -> wr_uslt_else_420.
      R0 = 0x1;
      DM(66, I5) = R0;
.GLOBAL wr_uslt_else_420.;
wr_uslt_else_420.:
      R0 = R0 - R0;                     // 0
      DM(-30, I5) = R0;
      R0 = DM(36, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP (PC, 0x7);                   // -> wr_uslt_else_421.
      R0 = 0x1;
      DM(-30, I5) = R0;
.GLOBAL wr_uslt_else_421.;
wr_uslt_else_421.:
      R0 = DM(65, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x7);                   // -> wr_uslt_else_422.
      R0 = 0x1;
      DM(-30, I5) = R0;
.GLOBAL wr_uslt_else_422.;
wr_uslt_else_422.:
      R0 = DM(65, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x7);                   // -> wr_uslt_else_423.
      R0 = 0x1;
      DM(-30, I5) = R0;
.GLOBAL wr_uslt_else_423.;
wr_uslt_else_423.:
      R0 = DM(65, I2);
      R1 = 0x6;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x7);                   // -> wr_uslt_else_424.
      R0 = 0x1;
      DM(-30, I5) = R0;
.GLOBAL wr_uslt_else_424.;
wr_uslt_else_424.:
      R0 = DM(65, I2);
      R1 = 0x8;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x7);                   // -> wr_uslt_else_425.
      R0 = 0x1;
      DM(-30, I5) = R0;
.GLOBAL wr_uslt_else_425.;
wr_uslt_else_425.:
      R0 = DM(65, I2);
      R1 = 0x9;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x7);                   // -> wr_uslt_else_426.
      R0 = 0x1;
      DM(-30, I5) = R0;
.GLOBAL wr_uslt_else_426.;
wr_uslt_else_426.:
      R0 = R0 - R0;                     // 0
      DM(89, I5) = R0;
      R0 = DM(63, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x11);                   // -> wr_uslt_else_427.
      R0 = DM(66, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF LT JUMP (PC, 0x8);                   // -> wr_uslt_else_428.
      R0 = 0x1;
      DM(89, I5) = R0;
.GLOBAL wr_uslt_else_428.;
wr_uslt_else_428.:
.GLOBAL wr_uslt_else_427.;
wr_uslt_else_427.:
      R0 = 0x3f99999a;                  // 1.2000000476837158
      R1 = DM(-23, I0);
      F0 = F0 * F1;
      R1 = 0x3ecccccd;                  // 0.4000000059604645
      F0 = F1 + F0;
      DM(75, I5) = R0;
      R0 = DM(31, I5);
      R1 = 0x3f8ccccd;                  // 1.100000023841858
      F0 = F0 * F1;
      DM(71, I5) = R0;
      R0 = DM(36, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP (PC, 0xb);                   // -> wr_uslt_else_429.
      R0 = DM(93, I5);
      DM(37, I5) = R0;
      JUMP (PC, 0x8);                         // -> wr_uslt_fi_430.
.GLOBAL wr_uslt_else_429.;
wr_uslt_else_429.:
      R0 = DM(94, I5);
      DM(37, I5) = R0;
.GLOBAL wr_uslt_fi_430.;
wr_uslt_fi_430.:
      R0 = DM(-20, I5);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(73, I0) = R0;
      R0 = DM(73, I0);
      I12 = 0x827451;                        // return address - 1: wr_uslt_ret_431. - 1
      JUMP (PC, 0x1c12);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_431.;
wr_uslt_ret_431.:
      DM(84, I5) = R0;
      R0 = 0x41000000;                  // 8.0
      R1 = DM(84, I5);
      F0 = F0 * F1;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x1a);                   // -> wr_uslt_else_432.
      R1 = 0xda24260;                   // 1.0000000031710769e-30
      F1 = MAX(F0, F1);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x82746f;                        // return address - 1: wr_uslt_ret_433. - 1
      JUMP (PC, 0x1cd3);                         // -> wr_uslt_sub_rsqrt.
.GLOBAL wr_uslt_ret_433.;
wr_uslt_ret_433.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      JUMP (PC, 0x4);                         // -> wr_uslt_fi_434.
.GLOBAL wr_uslt_else_432.;
wr_uslt_else_432.:
      R0 = R0 - R0;                     // 0.0
.GLOBAL wr_uslt_fi_434.;
wr_uslt_fi_434.:
      R1 = DM(63, I2);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(85, I5) = R0;
      R0 = DM(66, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xc);                   // -> wr_uslt_else_435.
      R0 = 0x3f0ccccd;                  // 0.550000011920929
      DM(72, I5) = R0;
      JUMP (PC, 0x9);                         // -> wr_uslt_fi_436.
.GLOBAL wr_uslt_else_435.;
wr_uslt_else_435.:
      R0 = 0x3f4ccccd;                  // 0.800000011920929
      DM(72, I5) = R0;
.GLOBAL wr_uslt_fi_436.;
wr_uslt_fi_436.:
      R0 = DM(-23, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x32);                   // -> wr_uslt_else_437.
      R0 = DM(-23, I5);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x1a);                   // -> wr_uslt_else_438.
      R1 = 0xda24260;                   // 1.0000000031710769e-30
      F1 = MAX(F0, F1);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x8274b8;                        // return address - 1: wr_uslt_ret_439. - 1
      JUMP (PC, 0x1c8a);                         // -> wr_uslt_sub_rsqrt.
.GLOBAL wr_uslt_ret_439.;
wr_uslt_ret_439.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      JUMP (PC, 0x4);                         // -> wr_uslt_fi_440.
.GLOBAL wr_uslt_else_438.;
wr_uslt_else_438.:
      R0 = R0 - R0;                     // 0.0
.GLOBAL wr_uslt_fi_440.;
wr_uslt_fi_440.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      I12 = 0x8274cb;                        // return address - 1: wr_uslt_ret_441. - 1
      JUMP (PC, 0x1b98);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_441.;
wr_uslt_ret_441.:
      DM(73, I5) = R0;
.GLOBAL wr_uslt_else_437.;
wr_uslt_else_437.:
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
      R1 = DM(57, I5);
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
      IF LE JUMP (PC, 0x1a);                   // -> wr_uslt_else_442.
      R1 = 0xda24260;                   // 1.0000000031710769e-30
      F1 = MAX(F0, F1);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x827521;                        // return address - 1: wr_uslt_ret_443. - 1
      JUMP (PC, 0x1c21);                         // -> wr_uslt_sub_rsqrt.
.GLOBAL wr_uslt_ret_443.;
wr_uslt_ret_443.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      JUMP (PC, 0x4);                         // -> wr_uslt_fi_444.
.GLOBAL wr_uslt_else_442.;
wr_uslt_else_442.:
      R0 = R0 - R0;                     // 0.0
.GLOBAL wr_uslt_fi_444.;
wr_uslt_fi_444.:
      I12 = 0x827530;                        // return address - 1: wr_uslt_ret_445. - 1
      JUMP (PC, 0x1b33);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_445.;
wr_uslt_ret_445.:
      DM(-12, I5) = R0;
      R0 = DM(13, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x12);                   // -> wr_uslt_else_446.
      R0 = 0x3f800000;                  // 1.0
      DM(81, I5) = R0;
      R0 = 0x3c23d70a;                  // 0.009999999776482582
      DM(82, I5) = R0;
      JUMP (PC, 0xd);                         // -> wr_uslt_fi_447.
.GLOBAL wr_uslt_else_446.;
wr_uslt_else_446.:
      R0 = R0 - R0;                     // 0.0
      DM(81, I5) = R0;
      R0 = 0x39d1b717;                  // 0.00039999998989515007
      DM(82, I5) = R0;
.GLOBAL wr_uslt_fi_447.;
wr_uslt_fi_447.:
      R0 = DM(80, I5);
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(79, I5) = R0;
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(-22, I5) = R0;
      R0 = DM(-16, I5);
      DM(-10, I5) = R0;
      R0 = DM(84, I5);
      DM(-2, I5) = R0;
      R0 = DM(85, I5);
      DM(-1, I5) = R0;
      R0 = DM(86, I5);
      DM(2, I5) = R0;
      R0 = DM(87, I5);
      DM(5, I5) = R0;
      R0 = DM(88, I5);
      DM(6, I5) = R0;
      R0 = DM(89, I5);
      DM(7, I5) = R0;
      R0 = DM(90, I5);
      DM(11, I5) = R0;
      R0 = DM(64, I2);
      DM(12, I5) = R0;
      R0 = DM(14, I2);
      DM(-8, I5) = R0;
      R0 = DM(15, I2);
      DM(-7, I5) = R0;
      R0 = DM(17, I2);
      DM(-6, I5) = R0;
      R0 = DM(16, I2);
      DM(-5, I5) = R0;
      R0 = DM(18, I2);
      DM(-4, I5) = R0;
      R0 = DM(51, I2);
      DM(-3, I5) = R0;
      R0 = DM(33, I2);
      DM(3, I5) = R0;
      R0 = DM(56, I2);
      DM(8, I5) = R0;
      R0 = DM(17, I2);
      R1 = DM(16, I2);
      COMP(R0, R1);
      IF GE JUMP (PC, 0x3f);                   // -> wr_uslt_else_448.
      R0 = DM(16, I2);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(75, I0) = R0;
      R0 = DM(75, I0);
      I12 = 0x8275d6;                        // return address - 1: wr_uslt_ret_449. - 1
      JUMP (PC, 0x1a8d);                         // -> wr_uslt_sub_recip.
.GLOBAL wr_uslt_ret_449.;
wr_uslt_ret_449.:
      DM(0, I5) = R0;
      R0 = 0x41000000;                  // 8.0
      R1 = DM(0, I5);
      F0 = F0 * F1;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x1a);                   // -> wr_uslt_else_450.
      R1 = 0xda24260;                   // 1.0000000031710769e-30
      F1 = MAX(F0, F1);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x8275f2;                        // return address - 1: wr_uslt_ret_451. - 1
      JUMP (PC, 0x1b50);                         // -> wr_uslt_sub_rsqrt.
.GLOBAL wr_uslt_ret_451.;
wr_uslt_ret_451.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      JUMP (PC, 0x4);                         // -> wr_uslt_fi_452.
.GLOBAL wr_uslt_else_450.;
wr_uslt_else_450.:
      R0 = R0 - R0;                     // 0.0
.GLOBAL wr_uslt_fi_452.;
wr_uslt_fi_452.:
      R1 = DM(33, I2);
      F0 = F1 * F0;
      DM(1, I5) = R0;
.GLOBAL wr_uslt_else_448.;
wr_uslt_else_448.:
      R0 = DM(41, I5);
      I1 = -0x6efffc44;
      DM(I1, M6) = F0;
      R0 = 0x3f7ef9db;                  // 0.9959999918937683
      DM(I1, M6) = F0;
      R0 = 0x3f7eb852;                  // 0.9950000047683716
      DM(I1, M6) = F0;
      R0 = DM(37, I5);
      DM(I1, M6) = F0;
      R0 = DM(71, I5);
      DM(I1, M6) = F0;
      R0 = DM(32, I5);
      DM(I1, M6) = F0;
      R0 = 0x3f800000;                  // 1.0
      DM(I1, M6) = F0;
      R0 = 0x40000000;                  // 2.0
      DM(I1, M6) = F0;
      R0 = -0x40000000;                 // -2.0
      DM(I1, M6) = F0;
      R0 = 0x7ef311c7;
      DM(I1, M6) = F0;
      R0 = 0x3d4ccccd;                  // 0.05000000074505806
      DM(I1, M6) = F0;
      R0 = 0x42700000;                  // 60.0
      DM(I1, M6) = F0;
      R0 = R0 - R0;                     // 0.0
      I1 = -0x6efffc08;
      DM(I1, M6) = F0;
      R0 = DM(-23, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x44);                   // -> wr_uslt_else_453.
      R0 = DM(66, I2);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x20);                   // -> wr_uslt_else_454.
      R0 = DM(72, I5);
      I1 = -0x6efffc14;
      DM(I1, M6) = F0;
      R0 = 0x3fcccccd;                  // 1.600000023841858
      DM(I1, M6) = F0;
      R0 = DM(73, I5);
      DM(I1, M6) = F0;
      R0 = 0x3e99999a;                  // 0.30000001192092896
      I1 = -0x6efffc04;
      DM(I1, M6) = F0;
      R0 = 0x3f800000;                  // 1.0
      DM(I1, M6) = F0;
      JUMP (PC, 0x1d);                         // -> wr_uslt_fi_455.
.GLOBAL wr_uslt_else_454.;
wr_uslt_else_454.:
      R0 = 0x3f800000;                  // 1.0
      I1 = -0x6efffc14;
      DM(I1, M6) = F0;
      R0 = 0x3f19999a;                  // 0.6000000238418579
      DM(I1, M6) = F0;
      R0 = DM(74, I5);
      DM(I1, M6) = F0;
      R0 = 0x3cf5c28f;                  // 0.029999999329447746
      I1 = -0x6efffc04;
      DM(I1, M6) = F0;
      R0 = DM(75, I5);
      DM(I1, M6) = F0;
.GLOBAL wr_uslt_fi_455.;
wr_uslt_fi_455.:
      JUMP (PC, 0xc);                         // -> wr_uslt_fi_456.
.GLOBAL wr_uslt_else_453.;
wr_uslt_else_453.:
      R0 = 0x3f800000;                  // 1.0
      I1 = -0x6efffc14;
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
.GLOBAL wr_uslt_fi_456.;
wr_uslt_fi_456.:
      I1 = -0x6efffc84;
      R0 = -0x80000000;
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      I1 = -0x6efffc64;
      R0 = -0x80000000;
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      R0 = DM(76, I5);
      I1 = -0x6efffbe4;
      DM(I1, M6) = F0;
      R0 = DM(77, I5);
      DM(I1, M6) = F0;
      R0 = DM(78, I5);
      DM(I1, M6) = F0;
      R0 = DM(79, I5);
      DM(I1, M6) = F0;
      R0 = DM(80, I5);
      DM(I1, M6) = F0;
      R0 = 0x3fe66666;                  // 1.7999999523162842
      DM(I1, M6) = F0;
      R0 = 0x40800000;                  // 4.0
      DM(I1, M6) = F0;
      R0 = 0x3ca3d70a;                  // 0.019999999552965164
      DM(I1, M6) = F0;
      R0 = 0x3ac49ba6;                  // 0.001500000013038516
      DM(I1, M6) = F0;
      R0 = DM(81, I5);
      DM(I1, M6) = F0;
      R0 = DM(82, I5);
      DM(I1, M6) = F0;
      R0 = 0x3f19999a;                  // 0.6000000238418579
      DM(I1, M6) = F0;
      R0 = 0x409f0a3d;                  // 4.96999979019165
      DM(I1, M6) = F0;
      R0 = -0x3f60f5c3;                 // -4.96999979019165
      DM(I1, M6) = F0;
      R0 = 0x3f800000;                  // 1.0
      DM(I1, M6) = F0;
      R0 = 0x3e034835;                  // 0.12820513546466827
      DM(I1, M6) = F0;
      R0 = 0x3b375147;                  // 0.002797202905640006
      DM(I1, M6) = F0;
      R0 = 0x36f84d94;                  // 7.400007234537043e-06
      DM(I1, M6) = F0;
      R0 = 0x3f800000;                  // 1.0
      DM(I1, M6) = F0;
      R0 = 0x3eec4ec5;                  // 0.4615384638309479
      DM(I1, M6) = F0;
      R0 = 0x3cbef4a9;                  // 0.023310022428631783
      DM(I1, M6) = F0;
      R0 = 0x395943e2;                  // 0.0002072002098429948
      DM(I1, M6) = F0;
      R0 = 0x3f800000;                  // 1.0
      DM(I1, M6) = F0;
      R0 = 0x40000000;                  // 2.0
      DM(I1, M6) = F0;
      R0 = 0x7ef311c7;
      DM(I1, M6) = F0;
      R0 = DM(83, I5);
      DM(I1, M6) = F0;
      R0 = 0x3fc00000;                  // 1.5
      DM(I1, M6) = F0;
      R0 = DM(22, I2);
      DM(I1, M6) = F0;
      R0 = DM(23, I2);
      DM(I1, M6) = F0;
      R0 = DM(24, I2);
      DM(I1, M6) = F0;
      R0 = DM(25, I2);
      DM(I1, M6) = F0;
      R0 = R0 - R0;                     // 0.0
      DM(I1, M6) = F0;
      R0 = DM(72, I2);
      DM(I1, M6) = F0;
      R0 = DM(73, I2);
      DM(I1, M6) = F0;
      R0 = DM(341, I5);
      DM(I1, M6) = F0;
      R0 = DM(345, I5);
      DM(I1, M6) = F0;
      R0 = 0x3c449ba6;                  // 0.012000000104308128
      DM(I1, M6) = F0;
      R0 = DM(74, I2);
      DM(I1, M6) = F0;
      R0 = DM(75, I2);
      DM(I1, M6) = F0;
      R0 = DM(342, I5);
      DM(I1, M6) = F0;
      R0 = DM(346, I5);
      DM(I1, M6) = F0;
      R0 = 0x3c09a027;                  // 0.00839999970048666
      DM(I1, M6) = F0;
      R0 = DM(76, I2);
      DM(I1, M6) = F0;
      R0 = DM(77, I2);
      DM(I1, M6) = F0;
      R0 = DM(343, I5);
      DM(I1, M6) = F0;
      R0 = DM(347, I5);
      DM(I1, M6) = F0;
      R0 = 0x3bb0f27c;                  // 0.005400000140070915
      DM(I1, M6) = F0;
      R0 = DM(78, I2);
      DM(I1, M6) = F0;
      R0 = DM(79, I2);
      DM(I1, M6) = F0;
      R0 = DM(344, I5);
      DM(I1, M6) = F0;
      R0 = DM(348, I5);
      DM(I1, M6) = F0;
      R0 = 0x3b449ba6;                  // 0.003000000026077032
      DM(I1, M6) = F0;
      R0 = DM(12, I5);
      R0 = PASS R0;
      IF NE JUMP (PC, 0xd9);                   // -> wr_uslt_else_457.
      R1 = DM(-28, I5);
      R2 = TRUNC F1;
      R12 = R12 - R12;                  // 0
      F3 = FLOAT R2 BY R12;
      F4 = F1 - F3;
      DM(-28, I5) = R2;
      DM(13, I5) = R4;
      R1 = DM(-27, I5);
      R2 = TRUNC F1;
      F3 = FLOAT R2 BY R12;
      F4 = F1 - F3;
      DM(-27, I5) = R2;
      DM(14, I5) = R4;
      R0 = DM(13, I5);
      I1 = -0x6efffddc;
      DM(I1, M6) = F0;
      R0 = DM(14, I5);
      DM(I1, M6) = F0;
      R0 = DM(41, I5);
      DM(I1, M6) = F0;
      R0 = DM(33, I5);
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      DM(I1, M6) = F0;
      R0 = DM(31, I5);
      DM(I1, M6) = F0;
      R0 = DM(32, I5);
      DM(I1, M6) = F0;
      R0 = 0x3f800000;                  // 1.0
      DM(I1, M6) = F0;
      R0 = 0x40000000;                  // 2.0
      DM(I1, M6) = F0;
      R0 = -0x40000000;                 // -2.0
      DM(I1, M6) = F0;
      R0 = 0x7ef311c7;
      DM(I1, M6) = F0;
      R0 = 0x3d75c28f;                  // 0.05999999865889549
      DM(I1, M6) = F0;
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(14, I0);
      F0 = F0 + F1;
      DM(I1, M6) = F0;
      R0 = DM(35, I5);
      DM(I1, M6) = F0;
      R0 = 0x42700000;                  // 60.0
      DM(I1, M6) = F0;
      R0 = DM(19, I2);
      DM(I1, M6) = F0;
      R0 = DM(49, I2);
      I1 = -0x6efffd98;
      DM(I1, M6) = F0;
      R0 = DM(50, I2);
      DM(I1, M6) = F0;
      R0 = DM(-30, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0xc);                   // -> wr_uslt_else_458.
      R0 = 0x3f800000;                  // 1.0
      DM(92, I5) = R0;
      JUMP (PC, 0x7);                         // -> wr_uslt_fi_459.
.GLOBAL wr_uslt_else_458.;
wr_uslt_else_458.:
      R0 = R0 - R0;                     // 0.0
      DM(92, I5) = R0;
.GLOBAL wr_uslt_fi_459.;
wr_uslt_fi_459.:
      R9 = DM(-8, I5);
      R2 = DM(-28, I5);
      R9 = R9 - R2;
      R9 = R9 - 1;
      R12 = 0x800;
      R9 = PASS R9;
      IF GE JUMP (PC, 0x5);                   // -> wr_uslt_else_460.
      R9 = R12 + R9;
.GLOBAL wr_uslt_else_460.;
wr_uslt_else_460.:
      R8 = LSHIFT R9 BY 2;
      R12 = DM(-25, I5);
      R8 = R8 + R12;
      I1 = R8;
      R0 = DM(0, I1);
      DM(88, I5) = R0;
      R9 = DM(-7, I5);
      R2 = DM(-27, I5);
      R9 = R9 - R2;
      R9 = R9 - 1;
      R12 = 0x800;
      R9 = PASS R9;
      IF GE JUMP (PC, 0x5);                   // -> wr_uslt_else_461.
      R9 = R12 + R9;
.GLOBAL wr_uslt_else_461.;
wr_uslt_else_461.:
      R8 = LSHIFT R9 BY 2;
      R12 = DM(-25, I5);
      R8 = R8 + R12;
      R12 = 0x9000;
      R8 = R8 + R12;
      I1 = R8;
      R0 = DM(0, I1);
      DM(89, I5) = R0;
      R0 = 0x1;
      DM(4, I5) = R0;
      R0 = DM(65, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x6);                   // -> wr_uslt_else_462.
      R0 = R0 - R0;                     // 0
      DM(4, I5) = R0;
.GLOBAL wr_uslt_else_462.;
wr_uslt_else_462.:
      R0 = DM(65, I2);
      R1 = 0x6;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x6);                   // -> wr_uslt_else_463.
      R0 = R0 - R0;                     // 0
      DM(4, I5) = R0;
.GLOBAL wr_uslt_else_463.;
wr_uslt_else_463.:
      R0 = DM(65, I2);
      R1 = 0x8;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x6);                   // -> wr_uslt_else_464.
      R0 = R0 - R0;                     // 0
      DM(4, I5) = R0;
.GLOBAL wr_uslt_else_464.;
wr_uslt_else_464.:
      JUMP (PC, 0x2d2);                         // -> wr_uslt_fi_465.
.GLOBAL wr_uslt_else_457.;
wr_uslt_else_457.:
      R0 = DM(12, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x163);                   // -> wr_uslt_else_466.
      R0 = DM(-23, I0);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(-14, I5) = R0;
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(-17, I5);
      F0 = F0 + F1;
      DM(-13, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      R1 = DM(65, I5);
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
      DM(-11, I5) = R0;
      R0 = DM(95, I5);
      DM(5, I5) = R0;
      R0 = DM(80, I2);
      I1 = -0x6efffde4;
      DM(I1, M6) = F0;
      R0 = DM(81, I2);
      DM(I1, M6) = F0;
      R0 = DM(349, I5);
      DM(I1, M6) = F0;
      R0 = DM(355, I5);
      DM(I1, M6) = F0;
      R0 = DM(82, I2);
      DM(I1, M6) = F0;
      R0 = DM(83, I2);
      DM(I1, M6) = F0;
      R0 = DM(350, I5);
      DM(I1, M6) = F0;
      R0 = DM(356, I5);
      DM(I1, M6) = F0;
      R0 = DM(84, I2);
      DM(I1, M6) = F0;
      R0 = DM(85, I2);
      DM(I1, M6) = F0;
      R0 = DM(351, I5);
      DM(I1, M6) = F0;
      R0 = DM(357, I5);
      DM(I1, M6) = F0;
      R0 = DM(86, I2);
      DM(I1, M6) = F0;
      R0 = DM(87, I2);
      DM(I1, M6) = F0;
      R0 = DM(352, I5);
      DM(I1, M6) = F0;
      R0 = DM(358, I5);
      DM(I1, M6) = F0;
      R0 = DM(88, I2);
      DM(I1, M6) = F0;
      R0 = DM(89, I2);
      DM(I1, M6) = F0;
      R0 = DM(353, I5);
      DM(I1, M6) = F0;
      R0 = DM(359, I5);
      DM(I1, M6) = F0;
      R0 = DM(90, I2);
      DM(I1, M6) = F0;
      R0 = DM(91, I2);
      DM(I1, M6) = F0;
      R0 = DM(354, I5);
      DM(I1, M6) = F0;
      R0 = DM(360, I5);
      DM(I1, M6) = F0;
      R0 = DM(4, I2);
      DM(I1, M6) = F0;
      R0 = -0x1f;
      DM(I1, M6) = F0;
      R0 = 0x3f000000;                  // 0.5
      DM(I1, M6) = F0;
      R0 = 0x40c00000;                  // 6.0
      DM(I1, M6) = F0;
      R0 = DM(57, I5);
      R1 = 0x42200000;                  // 40.0
      F0 = F0 * F1;
      DM(I1, M6) = F0;
      R0 = 0x41f00000;                  // 30.0
      DM(I1, M6) = F0;
      R0 = DM(-29, I0);
      R1 = 0x3e4ccccd;                  // 0.20000000298023224
      F0 = F0 + F1;
      DM(I1, M6) = F0;
      R0 = DM(30, I0);
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(I1, M6) = F0;
      R0 = R0 - R0;                     // 0.0
      DM(I1, M6) = F0;
      R0 = 0x3da3d70a;                  // 0.07999999821186066
      DM(I1, M6) = F0;
      R0 = DM(20, I2);
      DM(I1, M6) = F0;
      R0 = DM(36, I5);
      DM(I1, M6) = F0;
      R0 = DM(37, I5);
      DM(I1, M6) = F0;
      R0 = DM(38, I5);
      DM(I1, M6) = F0;
      R0 = DM(59, I5);
      DM(I1, M6) = F0;
      R0 = DM(34, I2);
      DM(I1, M6) = F0;
      R0 = 0x3f19999a;                  // 0.6000000238418579
      I1 = -0x6efffd34;
      DM(I1, M6) = F0;
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      DM(I1, M6) = F0;
      R0 = -0x80000000;
      DM(I1, M6) = F0;
      R0 = DM(-8, I0);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(I1, M6) = F0;
      R0 = DM(118, I5);
      R1 = DM(118, I5);
      F0 = F0 * F1;
      DM(I1, M6) = F0;
      R0 = DM(119, I5);
      R1 = DM(118, I5);
      F0 = F0 * F1;
      DM(I1, M6) = F0;
      R0 = DM(120, I5);
      R1 = DM(118, I5);
      F0 = F0 * F1;
      DM(I1, M6) = F0;
      R0 = DM(121, I5);
      R1 = DM(118, I5);
      F0 = F0 * F1;
      DM(I1, M6) = F0;
      R0 = DM(361, I5);
      DM(I1, M6) = F0;
      R0 = DM(362, I5);
      DM(I1, M6) = F0;
      R0 = DM(363, I5);
      DM(I1, M6) = F0;
      R0 = DM(364, I5);
      DM(I1, M6) = F0;
      R0 = DM(365, I5);
      DM(I1, M6) = F0;
      R0 = DM(366, I5);
      DM(I1, M6) = F0;
      R0 = DM(21, I2);
      DM(I1, M6) = F0;
      R0 = DM(20, I2);
      DM(I1, M6) = F0;
      R0 = 0x3f000000;                  // 0.5
      R1 = DM(-31, I0);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(I1, M6) = F0;
      R0 = DM(-7, I0);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      R1 = DM(-31, I0);
      R2 = 0x40400000;                  // 3.0
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(I1, M6) = F0;
      R0 = DM(24, I0);
      R1 = 0x3df5c28f;                  // 0.11999999731779099
      F0 = F0 * F1;
      R1 = DM(40, I5);
      R2 = 0x3d75c28f;                  // 0.05999999865889549
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(I1, M6) = F0;
      R0 = DM(33, I2);
      DM(I1, M6) = F0;
      R0 = DM(54, I2);
      DM(-3, I5) = R0;
      JUMP (PC, 0x16a);                         // -> wr_uslt_fi_467.
.GLOBAL wr_uslt_else_466.;
wr_uslt_else_466.:
      R0 = DM(29, I2);
      I1 = -0x6efffde4;
      DM(I1, M6) = F0;
      R0 = DM(124, I2);
      DM(I1, M6) = F0;
      R0 = DM(125, I2);
      DM(I1, M6) = F0;
      R0 = DM(126, I2);
      DM(I1, M6) = F0;
      R0 = DM(127, I2);
      DM(I1, M6) = F0;
      R0 = DM(128, I2);
      DM(I1, M6) = F0;
      R0 = DM(129, I2);
      DM(I1, M6) = F0;
      R0 = DM(130, I2);
      DM(I1, M6) = F0;
      R0 = DM(131, I2);
      DM(I1, M6) = F0;
      R0 = DM(26, I2);
      DM(I1, M6) = F0;
      R0 = DM(27, I2);
      DM(I1, M6) = F0;
      R0 = DM(30, I2);
      DM(I1, M6) = F0;
      R0 = 0x3f7eb852;                  // 0.9950000047683716
      I1 = -0x6efffd94;
      DM(I1, M6) = F0;
      R0 = 0x3f000000;                  // 0.5
      DM(I1, M6) = F0;
      R0 = DM(31, I5);
      DM(I1, M6) = F0;
      R0 = DM(32, I5);
      DM(I1, M6) = F0;
      R0 = 0x3f800000;                  // 1.0
      DM(I1, M6) = F0;
      R0 = 0x40000000;                  // 2.0
      DM(I1, M6) = F0;
      R0 = 0x7ef311c7;
      DM(I1, M6) = F0;
      R0 = -0x40000000;                 // -2.0
      DM(I1, M6) = F0;
      R0 = R0 - R0;                     // 0.0
      DM(I1, M6) = F0;
      R0 = 0x40c00000;                  // 6.0
      DM(I1, M6) = F0;
      R0 = 0x3fcccccd;                  // 1.600000023841858
      I1 = -0x6efffd68;
      DM(I1, M6) = F0;
      R0 = 0x40200000;                  // 2.5
      DM(I1, M6) = F0;
      R0 = 0x3c23d70a;                  // 0.009999999776482582
      DM(I1, M6) = F0;
      R0 = 0x3a1d4952;                  // 0.0006000000284984708
      DM(I1, M6) = F0;
      R0 = DM(40, I5);
      DM(I1, M6) = F0;
      R0 = DM(12, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x8f);                   // -> wr_uslt_else_468.
      R0 = DM(31, I2);
      I1 = -0x6efffdb0;
      DM(I1, M6) = F0;
      R0 = DM(32, I2);
      DM(I1, M6) = F0;
      R0 = DM(28, I2);
      DM(I1, M6) = F0;
      R0 = DM(43, I5);
      I1 = -0x6efffda0;
      DM(I1, M6) = F0;
      R0 = DM(44, I5);
      DM(I1, M6) = F0;
      R0 = DM(45, I5);
      DM(I1, M6) = F0;
      R0 = 0x3f000000;                  // 0.5
      R1 = DM(-17, I5);
      F0 = F0 * F1;
      R1 = 0x3e4ccccd;                  // 0.20000000298023224
      F0 = F1 + F0;
      I1 = -0x6efffd6c;
      DM(I1, M6) = F0;
      R0 = 0x3f4ccccd;                  // 0.800000011920929
      I1 = -0x6efffd54;
      DM(I1, M6) = F0;
      R0 = DM(46, I5);
      DM(I1, M6) = F0;
      R0 = DM(47, I5);
      DM(I1, M6) = F0;
      R0 = 0x3cf5c28f;                  // 0.029999999329447746
      DM(I1, M6) = F0;
      R0 = DM(48, I5);
      DM(I1, M6) = F0;
      R0 = DM(49, I5);
      DM(I1, M6) = F0;
      R0 = DM(50, I5);
      DM(I1, M6) = F0;
      R0 = 0x400ccccd;                  // 2.200000047683716
      DM(I1, M6) = F0;
      R0 = 0x3ca3d70a;                  // 0.019999999552965164
      DM(I1, M6) = F0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(51, I5);
      F0 = F0 - F1;
      R1 = 0x3a1d4952;                  // 0.0006000000284984708
      F0 = F1 * F0;
      R1 = 0x391d4952;                  // 0.0001500000071246177
      F0 = F1 + F0;
      DM(I1, M6) = F0;
      R0 = 0x409f0a3d;                  // 4.96999979019165
      DM(I1, M6) = F0;
      R0 = -0x3f60f5c3;                 // -4.96999979019165
      DM(I1, M6) = F0;
      R0 = 0x3f800000;                  // 1.0
      DM(I1, M6) = F0;
      R0 = 0x3e034835;                  // 0.12820513546466827
      DM(I1, M6) = F0;
      R0 = 0x3b375147;                  // 0.002797202905640006
      DM(I1, M6) = F0;
      R0 = 0x36f84d94;                  // 7.400007234537043e-06
      DM(I1, M6) = F0;
      R0 = 0x3f800000;                  // 1.0
      DM(I1, M6) = F0;
      R0 = 0x3eec4ec5;                  // 0.4615384638309479
      DM(I1, M6) = F0;
      R0 = 0x3cbef4a9;                  // 0.023310022428631783
      DM(I1, M6) = F0;
      R0 = 0x395943e2;                  // 0.0002072002098429948
      DM(I1, M6) = F0;
      R0 = DM(64, I5);
      DM(4, I5) = R0;
      R0 = DM(42, I5);
      JUMP (PC, 0x3d);                         // -> wr_uslt_fi_469.
.GLOBAL wr_uslt_else_468.;
wr_uslt_else_468.:
      R0 = DM(21, I2);
      I1 = -0x6efffdb0;
      DM(I1, M6) = F0;
      R0 = DM(53, I5);
      I1 = -0x6efffda0;
      DM(I1, M6) = F0;
      R0 = DM(54, I5);
      DM(I1, M6) = F0;
      R0 = DM(55, I5);
      DM(I1, M6) = F0;
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(-17, I5);
      F0 = F0 * F1;
      R1 = 0x3e19999a;                  // 0.15000000596046448
      F0 = F1 + F0;
      I1 = -0x6efffd6c;
      DM(I1, M6) = F0;
      R0 = 0x3f19999a;                  // 0.6000000238418579
      I1 = -0x6efffd54;
      DM(I1, M6) = F0;
      R0 = 0x3f99999a;                  // 1.2000000476837158
      DM(I1, M6) = F0;
      R0 = 0x3eb33333;                  // 0.3499999940395355
      DM(I1, M6) = F0;
      R0 = 0x3dcccccd;                  // 0.10000000149011612
      DM(I1, M6) = F0;
      R0 = 0x3da3d70a;                  // 0.07999999821186066
      DM(I1, M6) = F0;
      R0 = DM(52, I5);
.GLOBAL wr_uslt_fi_469.;
wr_uslt_fi_469.:
      DM(-28, I5) = R0;
      R1 = DM(-28, I5);
      R2 = TRUNC F1;
      R12 = R12 - R12;                  // 0
      F3 = FLOAT R2 BY R12;
      F4 = F1 - F3;
      DM(-28, I5) = R2;
      DM(13, I5) = R4;
      DM(87, I5) = R4;
      R9 = DM(-8, I5);
      R2 = DM(-28, I5);
      R9 = R9 - R2;
      R9 = R9 - 1;
      R12 = 0x800;
      R9 = PASS R9;
      IF GE JUMP (PC, 0x5);                   // -> wr_uslt_else_470.
      R9 = R12 + R9;
.GLOBAL wr_uslt_else_470.;
wr_uslt_else_470.:
      R8 = LSHIFT R9 BY 2;
      R12 = DM(-25, I5);
      R8 = R8 + R12;
      I1 = R8;
      R0 = DM(0, I1);
      DM(83, I5) = R0;
.GLOBAL wr_uslt_fi_467.;
wr_uslt_fi_467.:
.GLOBAL wr_uslt_fi_465.;
wr_uslt_fi_465.:
      R0 = DM(-23, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x63);                   // -> wr_uslt_else_471.
      DM(-32, I5) = R0;
      I1 = -0x6efffa24;
      R11 = DM(-16, I5);
      R10 = -0x6efffb0c;
.GLOBAL wr_uslt_vloop_472.;
wr_uslt_vloop_472.:
      I3 = R11;
      I4 = R10;
      R1 = DM(0, I4);
      R2 = TRUNC F1;
      R12 = R12 - R12;                  // 0
      F3 = FLOAT R2 BY R12;
      F4 = F1 - F3;
      DM(I1, M6) = F4;
      R0 = DM(8, I4);
      R7 = DM(16, I4);
      R9 = DM(24, I4);
      DM(I1, M6) = F0;
      R0 = DM(132, I3);
      DM(I1, M6) = F0;
      R0 = DM(140, I3);
      DM(I1, M6) = F0;
      R0 = DM(156, I3);
      DM(I1, M6) = F0;
      R0 = DM(164, I3);
      DM(I1, M6) = F0;
      R5 = DM(212, I3);
      R8 = R5 - R2;
      R8 = R8 - 1;
      R12 = 0x400;
      R8 = PASS R8;
      IF GE JUMP (PC, 0x4);                   // -> wr_uslt_else_473.
      R8 = R8 + R12;
.GLOBAL wr_uslt_else_473.;
wr_uslt_else_473.:
      R8 = LSHIFT R8 BY 2;
      R8 = R8 + R7;
      I4 = R8;
      R0 = DM(0, I4);
      DM(I1, M6) = F0;
      DM(I1, M6) = F5;
      R0 = DM(204, I3);
      DM(I1, M6) = F0;
      DM(I1, M6) = F2;
      DM(I1, M6) = F7;
      DM(I1, M6) = F9;
      R0 = -0x80000000;
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      R12 = 0x4;
      R11 = R11 + R12;
      R10 = R10 + R12;
      R0 = DM(-32, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP (PC, -0x53);                   // -> wr_uslt_vloop_472.
.GLOBAL wr_uslt_else_471.;
wr_uslt_else_471.:
      R0 = DM(12, I5);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x58);                   // -> wr_uslt_else_474.
      R0 = DM(4, I2);
      I1 = -0x6efffae4;
      DM(I1, M6) = F0;
      R0 = -0x1f;
      DM(I1, M6) = F0;
      R0 = DM(37, I5);
      DM(I1, M6) = F0;
      R0 = DM(36, I5);
      DM(I1, M6) = F0;
      R0 = DM(20, I2);
      DM(I1, M6) = F0;
      R0 = DM(58, I5);
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F0 * F1;
      DM(I1, M6) = F0;
      R0 = DM(38, I5);
      DM(I1, M6) = F0;
      R0 = 0x3f800000;                  // 1.0
      DM(I1, M6) = F0;
      R0 = -0x80000000;
      DM(I1, M6) = F0;
      R0 = DM(39, I5);
      DM(I1, M6) = F0;
      R0 = DM(40, I5);
      DM(I1, M6) = F0;
      R0 = 0x3e800000;                  // 0.25
      DM(I1, M6) = F0;
      R0 = 0x3e99999a;                  // 0.30000001192092896
      DM(I1, M6) = F0;
      R0 = DM(21, I2);
      DM(I1, M6) = F0;
      R0 = DM(41, I2);
      DM(I1, M6) = F0;
      R0 = DM(42, I2);
      DM(I1, M6) = F0;
      R0 = DM(43, I2);
      DM(I1, M6) = F0;
      R0 = DM(44, I2);
      DM(I1, M6) = F0;
      R0 = DM(45, I2);
      DM(I1, M6) = F0;
      R0 = DM(46, I2);
      DM(I1, M6) = F0;
      R0 = DM(47, I2);
      DM(I1, M6) = F0;
      R0 = DM(48, I2);
      DM(I1, M6) = F0;
      R0 = R0 - R0;                     // 0.0
      I1 = -0x6efffa88;
      DM(I1, M6) = F0;
      JUMP (PC, 0x8e);                         // -> wr_uslt_fi_475.
.GLOBAL wr_uslt_else_474.;
wr_uslt_else_474.:
      R0 = DM(12, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x17);                   // -> wr_uslt_else_476.
      R0 = 0x3e99999a;                  // 0.30000001192092896
      I1 = -0x6efffaf4;
      DM(I1, M6) = F0;
      R0 = 0x3c23d70a;                  // 0.009999999776482582
      DM(I1, M6) = F0;
      R0 = DM(40, I5);
      I1 = -0x6efffae8;
      DM(I1, M6) = F0;
      JUMP (PC, 0x72);                         // -> wr_uslt_fi_477.
.GLOBAL wr_uslt_else_476.;
wr_uslt_else_476.:
      R0 = DM(4, I2);
      I1 = -0x6efffae4;
      DM(I1, M6) = F0;
      R0 = -0x1f;
      DM(I1, M6) = F0;
      R0 = DM(37, I5);
      DM(I1, M6) = F0;
      R0 = DM(36, I5);
      DM(I1, M6) = F0;
      R0 = DM(20, I2);
      DM(I1, M6) = F0;
      R0 = 0x3f800000;                  // 1.0
      DM(I1, M6) = F0;
      R0 = DM(38, I5);
      DM(I1, M6) = F0;
      R0 = -0x80000000;
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      R0 = DM(21, I2);
      I1 = -0x6efffab0;
      DM(I1, M6) = F0;
      R0 = DM(56, I5);
      DM(I1, M6) = F0;
      R0 = DM(59, I5);
      DM(I1, M6) = F0;
      R0 = DM(65, I5);
      DM(I1, M6) = F0;
      R0 = R0 - R0;                     // 0.0
      I1 = -0x6efffa88;
      DM(I1, M6) = F0;
      R0 = DM(12, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x37);                   // -> wr_uslt_else_478.
      R0 = 0x37aec33e;                  // 2.0833333110203966e-05
      I1 = -0x6efffa74;
      DM(I1, M6) = F0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-26, I0);
      F0 = F0 - F1;
      R1 = 0x40400000;                  // 3.0
      F0 = F0 * F1;
      DM(I1, M6) = F0;
      R0 = 0x3cf5c28f;                  // 0.029999999329447746
      DM(I1, M6) = F0;
      R0 = DM(96, I0);
      DM(I1, M6) = F0;
      R0 = DM(34, I2);
      DM(8, I5) = R0;
      R8 = 0x1;
      R0 = DM(13, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0xf);                   // -> wr_uslt_else_479.
      R8 = R8 - R8;                     // 0
      R0 = DM(-32, I0);
      R1 = 0x40000000;                  // 2.0
      COMP(F0, F1);
      IF GE JUMP (PC, 0x5);                   // -> wr_uslt_else_480.
      R8 = 0x1;
.GLOBAL wr_uslt_else_480.;
wr_uslt_else_480.:
.GLOBAL wr_uslt_else_479.;
wr_uslt_else_479.:
      DM(5, I5) = R8;
.GLOBAL wr_uslt_else_478.;
wr_uslt_else_478.:
.GLOBAL wr_uslt_fi_477.;
wr_uslt_fi_477.:
.GLOBAL wr_uslt_fi_475.;
wr_uslt_fi_475.:
      R0 = R0 - R0;                     // 0.0
      R1 = DM(-23, I5);
      R1 = PASS R1;
      IF NE JUMP (PC, 0x6);                   // -> wr_uslt_else_481.
      R0 = -0x80000000;
.GLOBAL wr_uslt_else_481.;
wr_uslt_else_481.:
      DM(285, I5) = R0;
      R0 = DM(12, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x9);                   // -> wr_uslt_else_482.
      R0 = DM(285, I5);
      DM(261, I5) = R0;
.GLOBAL wr_uslt_else_482.;
wr_uslt_else_482.:
      R0 = DM(7, I5);
      R8 = DM(-6, I5);
      R9 = DM(-5, I5);
      COMP(R8, R9);
      IF GE JUMP (PC, 0x5);                   // -> wr_uslt_else_483.
      R0 = 0x1;
.GLOBAL wr_uslt_else_483.;
wr_uslt_else_483.:
      R8 = DM(12, I5);
      R9 = 0x3;
      COMP(R8, R9);
      IF NE JUMP (PC, 0x5);                   // -> wr_uslt_else_484.
      R0 = 0x1;
.GLOBAL wr_uslt_else_484.;
wr_uslt_else_484.:
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x3a);                   // -> wr_uslt_else_485.
      R0 = 0x40490fdb;                  // 3.1415927410125732
      I1 = -0x6efffa58;
      DM(I1, M6) = F0;
      R0 = 0x3f800000;                  // 1.0
      DM(I1, M6) = F0;
      R0 = 0x3e22f983;                  // 0.15915493667125702
      DM(I1, M6) = F0;
      R0 = 0x3f000000;                  // 0.5
      DM(I1, M6) = F0;
      R0 = 0x40c90000;                  // 6.28125
      DM(I1, M6) = F0;
      R0 = 0x3afdaa22;                  // 0.0019353071693331003
      DM(I1, M6) = F0;
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      DM(I1, M6) = F0;
      R0 = -0x41d55555;                 // -0.1666666716337204
      DM(I1, M6) = F0;
      R0 = 0x3c088889;                  // 0.008333333767950535
      DM(I1, M6) = F0;
      R0 = -0x46aff2ff;                 // -0.00019841270113829523
      DM(I1, M6) = F0;
      R0 = 0x3638ef1d;                  // 2.7557318844628753e-06
      DM(I1, M6) = F0;
      R0 = -0x4d28cdd5;                 // -2.5052107943679403e-08
      DM(I1, M6) = F0;
      R0 = -0x41000000;                 // -0.5
      DM(I1, M6) = F0;
.GLOBAL wr_uslt_else_485.;
wr_uslt_else_485.:
      R0 = R0 - R0;                     // 0
      DM(10, I5) = R0;
      R0 = DM(66, I2);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x65);                   // -> wr_uslt_else_486.
      R0 = -0x1f;
      I1 = -0x6efffec0;
      DM(I1, M6) = F0;
      R0 = 0x3f000000;                  // 0.5
      DM(I1, M6) = F0;
      R0 = 0x41000000;                  // 8.0
      DM(I1, M6) = F0;
      R0 = 0x3e4ccccd;                  // 0.20000000298023224
      DM(I1, M6) = F0;
      R0 = DM(30, I0);
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(I1, M6) = F0;
      R0 = 0x3e99999a;                  // 0.30000001192092896
      R1 = DM(-23, I0);
      F0 = F0 + F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F1 * F0;
      DM(I1, M6) = F0;
      R0 = 0x3fc00000;                  // 1.5
      DM(I1, M6) = F0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-23, I0);
      F0 = F0 - F1;
      R1 = 0x3b03126f;                  // 0.0020000000949949026
      F0 = F0 * F1;
      R1 = 0x3f7fdf3b;                  // 0.9994999766349792
      F0 = F1 - F0;
      DM(I1, M6) = F0;
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(-8, I0);
      F0 = F0 * F1;
      R1 = 0x3d4ccccd;                  // 0.05000000074505806
      F0 = F1 + F0;
      DM(I1, M6) = F0;
      R0 = 0x3df5c28f;                  // 0.11999999731779099
      DM(I1, M6) = F0;
      R0 = 0x3e99999a;                  // 0.30000001192092896
      R1 = DM(-7, I0);
      F0 = F0 + F1;
      DM(I1, M6) = F0;
      R0 = DM(-29, I0);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 - F1;
      DM(I1, M6) = F0;
      R0 = 0x3faaaaab;                  // 1.3333333730697632
      DM(I1, M6) = F0;
      R0 = DM(54, I2);
      DM(I1, M6) = F0;
      R0 = 0x1;
      DM(10, I5) = R0;
.GLOBAL wr_uslt_else_486.;
wr_uslt_else_486.:
      R0 = DM(66, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x74);                   // -> wr_uslt_else_487.
      R0 = DM(-29, I0);
      R1 = 0x3e800000;                  // 0.25
      COMP(F0, F1);
      IF LE JUMP (PC, 0x6b);                   // -> wr_uslt_else_488.
      R0 = DM(5, I2);
      I1 = -0x6efffec4;
      DM(I1, M6) = F0;
      R0 = -0x1f;
      DM(I1, M6) = F0;
      R0 = 0x3f000000;                  // 0.5
      DM(I1, M6) = F0;
      R0 = 0x41000000;                  // 8.0
      DM(I1, M6) = F0;
      R0 = 0x3dcccccd;                  // 0.10000000149011612
      DM(I1, M6) = F0;
      R0 = DM(30, I0);
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(I1, M6) = F0;
      R0 = 0x3e99999a;                  // 0.30000001192092896
      R1 = DM(-23, I0);
      F0 = F0 + F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F1 * F0;
      DM(I1, M6) = F0;
      R0 = 0x3fc00000;                  // 1.5
      DM(I1, M6) = F0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-23, I0);
      F0 = F0 - F1;
      R1 = 0x3b03126f;                  // 0.0020000000949949026
      F0 = F0 * F1;
      R1 = 0x3f7fdf3b;                  // 0.9994999766349792
      F0 = F1 - F0;
      DM(I1, M6) = F0;
      R0 = 0x3ecccccd;                  // 0.4000000059604645
      R1 = DM(-8, I0);
      F0 = F0 * F1;
      R1 = 0x3d4ccccd;                  // 0.05000000074505806
      F0 = F1 + F0;
      DM(I1, M6) = F0;
      R0 = 0x3df5c28f;                  // 0.11999999731779099
      DM(I1, M6) = F0;
      R0 = 0x3e99999a;                  // 0.30000001192092896
      R1 = DM(-7, I0);
      F0 = F0 + F1;
      DM(I1, M6) = F0;
      R0 = DM(-29, I0);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 - F1;
      DM(I1, M6) = F0;
      R0 = 0x3faaaaab;                  // 1.3333333730697632
      DM(I1, M6) = F0;
      R0 = DM(39, I2);
      DM(I1, M6) = F0;
      R0 = DM(38, I2);
      DM(I1, M6) = F0;
      R0 = 0x2;
      DM(10, I5) = R0;
.GLOBAL wr_uslt_else_488.;
wr_uslt_else_488.:
.GLOBAL wr_uslt_else_487.;
wr_uslt_else_487.:
      R0 = DM(-30, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x9);                   // -> wr_uslt_else_489.
      R0 = 0x3f800000;                  // 1.0
      JUMP (PC, 0x4);                         // -> wr_uslt_fi_490.
.GLOBAL wr_uslt_else_489.;
wr_uslt_else_489.:
      R0 = R0 - R0;                     // 0.0
.GLOBAL wr_uslt_fi_490.;
wr_uslt_fi_490.:
      DM(139, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-29, I5) = R0;
      R0 = 0x20;
      DM(-34, I5) = R0;
      R0 = 0x8;
      DM(-33, I5) = R0;
.GLOBAL wr_uslt_loop_491.;
wr_uslt_loop_491.:
      R0 = DM(-34, I5);
      R1 = 0x7;
      R1 = R0 AND R1;
      IF NE JUMP (PC, 0x31);                   // -> wr_uslt_else_492.
      R1 = 0x20;
      COMP(R0, R1);
      IF EQ JUMP (PC, 0x2b);                   // -> wr_uslt_else_493.
      R8 = EMUCLK;                      // the deadline
      R9 = DM(0x2de13c);
      R8 = R8 - R9;
      R10 = DM(0x2de000);
      R11 = DM(0x2de000);
      R10 = MAX(R10, R11);
      COMP(R8, R10);
      IF LE JUMP (PC, 0x19);                   // -> wr_uslt_else_494.
      R13 = DM(0x26fe90);
      R12 = 0x1;
      R13 = R13 + R12;
      DM(0x26fe90) = R13;
      R0 = 0x1;
      DM(-29, I5) = R0;
      R12 = DM(-22, I5);
      I3 = R12;
      R1 = DM(-1, I3);
      DM(-0x6fffc6e0) = R1;
.GLOBAL wr_uslt_else_494.;
wr_uslt_else_494.:
.GLOBAL wr_uslt_else_493.;
wr_uslt_else_493.:
.GLOBAL wr_uslt_else_492.;
wr_uslt_else_492.:
      R0 = DM(-29, I5);
      R0 = PASS R0;
      IF NE JUMP (PC, 0xc5a);                   // -> wr_uslt_else_495.
      R0 = DM(12, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x1e8);                   // -> wr_uslt_else_496.
      I1 = -0x6efffe64;
      R0 = R0 - R0;                     // 0
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      I1 = -0x6efffe44;
      R0 = R0 - R0;                     // 0
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      R0 = DM(-6, I5);
      R1 = DM(-5, I5);
      COMP(R0, R1);
      IF GE JUMP (PC, 0x4f);                   // -> wr_uslt_else_497.
      R12 = R12 - R12;                  // 0
      F1 = FLOAT R0 BY R12;
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 + F2;
      I2 = -0x6efffa64;
      DM(0, I2) = R1;
      R0 = DM(0, I5);
      DM(1, I2) = R0;
      R0 = DM(1, I5);
      DM(2, I2) = R0;
      I1 = -0x6efffe64;
      I12 = 0x827e45;                        // return address - 1: wr_uslt_ret_498. - 1
      JUMP (PC, 0x1327);                         // -> wr_uslt_sub_k_sine.
.GLOBAL wr_uslt_ret_498.;
wr_uslt_ret_498.:
      I1 = -0x6efffe64;
      I2 = -0x6efffce4;
      R8 = DM(-6, I5);
      R9 = DM(-5, I5);
      R4 = DM(2, I5);
      R5 = 0x3ecccccd;                  // 0.4000000059604645
      R6 = DM(3, I5);
      R10 = 0x18;
      R11 = 0x4;
.GLOBAL wr_uslt_loop_499.;
wr_uslt_loop_499.:
      R0 = R0 - R0;                     // 0.0
      COMP(R8, R9);
      IF GE JUMP (PC, 0x5);                   // -> wr_uslt_else_500.
      R0 = DM(0, I1);
.GLOBAL wr_uslt_else_500.;
wr_uslt_else_500.:
      DM(I1, M6) = F0;
      COMP(R8, R9);
      IF GE JUMP (PC, 0xa);                   // -> wr_uslt_else_501.
      COMP(R8, R10);
      IF GE JUMP (PC, 0x5);                   // -> wr_uslt_else_502.
      DM(7, I1) = R4;
.GLOBAL wr_uslt_else_502.;
wr_uslt_else_502.:
      R8 = R8 + 1;
.GLOBAL wr_uslt_else_501.;
wr_uslt_else_501.:
      R1 = DM(I2, M6);
      R11 = R11 - 1;
      IF NE JUMP (PC, -0x15);                   // -> wr_uslt_loop_499.
      DM(-6, I5) = R8;
.GLOBAL wr_uslt_else_497.;
wr_uslt_else_497.:
      I1 = -0x6efffe64;
      I2 = -0x6efffae4;
      I3 = -0x6efffd64;
      I4 = -0x6efffce4;
      R0 = 0x4;
      DM(-32, I5) = R0;
.GLOBAL wr_uslt_loop_503.;
wr_uslt_loop_503.:
      I12 = 0x827e8a;                        // return address - 1: wr_uslt_ret_504. - 1
      JUMP (PC, 0x13db);                         // -> wr_uslt_sub_k_grain.
.GLOBAL wr_uslt_ret_504.;
wr_uslt_ret_504.:
      R0 = DM(9, I3);
      R1 = DM(10, I3);
      COMP(F0, F1);
      IF GE JUMP (PC, 0x50);                   // -> wr_uslt_else_505.
      R8 = DM(-8, I3);
      R14 = LSHIFT R8 BY 13;
      R8 = R8 XOR R14;
      R14 = LSHIFT R8 BY -17;
      R8 = R8 XOR R14;
      R14 = LSHIFT R8 BY 5;
      R8 = R8 XOR R14;
      R14 = -0x1f;
      F1 = FLOAT R8 BY R14;
      R12 = 0x3f000000;                 // 0.5
      F1 = F1 * F12;
      F1 = F1 + F12;
      DM(-8, I3) = R8;
      R2 = 0x3f333333;                  // 0.699999988079071
      F1 = F1 * F2;
      R2 = 0x3e99999a;                  // 0.30000001192092896
      F1 = F2 + F1;
      R2 = DM(-14, I5);
      R3 = DM(-3, I5);
      F2 = F2 * F3;
      R3 = 0x3f800000;                  // 1.0
      F2 = F3 + F2;
      F1 = F1 * F2;
      R2 = 0x3c449ba6;                  // 0.012000000104308128
      F1 = F1 * F2;
      R2 = DM(-13, I5);
      F1 = F1 * F2;
      R2 = DM(-12, I5);
      F1 = F1 * F2;
      R2 = DM(11, I3);
      F1 = F1 + F2;
      DM(0, I1) = R1;
      R2 = DM(8, I3);
      R3 = DM(-11, I5);
      F2 = F2 + F3;
      R3 = 0x3fc00000;                  // 1.5
      F2 = MIN(F2, F3);
      R3 = DM(6, I3);
      F2 = F2 * F3;
      DM(7, I3) = R2;
      DM(8, I1) = R2;
.GLOBAL wr_uslt_else_505.;
wr_uslt_else_505.:
      R0 = DM(0, I1);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP (PC, 0x36);                   // -> wr_uslt_else_506.
      I12 = 0x827eec;                        // return address - 1: wr_uslt_ret_507. - 1
      JUMP (PC, 0x13e5);                         // -> wr_uslt_sub_k_hits.
.GLOBAL wr_uslt_ret_507.;
wr_uslt_ret_507.:
      R9 = DM(5, I5);
      R8 = 0x6;
      R8 = R8 - R9;
      R8 = PASS R8;
      IF LE JUMP (PC, 0x24);                   // -> wr_uslt_else_508.
      R10 = DM(-32, I5);
      R10 = LSHIFT R10 BY 2;
      R9 = LSHIFT R9 BY 5;
      R9 = R9 - R10;
      R12 = -0x6efffb14;
      R9 = R9 + R12;
      I0 = R9;
      R0 = DM(4, I0);
      DM(-8, I3) = R0;
      R0 = -0x80000000;
      R11 = 0x20;
.GLOBAL wr_uslt_loop_509.;
wr_uslt_loop_509.:
      I0 = R9;
      DM(0, I0) = R0;
      R9 = R9 + R11;
      R8 = R8 - 1;
      IF NE JUMP (PC, -0x6);                   // -> wr_uslt_loop_509.
.GLOBAL wr_uslt_else_508.;
wr_uslt_else_508.:
      JUMP (PC, 0x12);                         // -> wr_uslt_fi_510.
.GLOBAL wr_uslt_else_506.;
wr_uslt_else_506.:
      R0 = -0x80000000;
      DM(16, I1) = R0;
      DM(24, I1) = R0;
      DM(0, I2) = R0;
      DM(8, I2) = R0;
      DM(16, I2) = R0;
      DM(24, I2) = R0;
.GLOBAL wr_uslt_fi_510.;
wr_uslt_fi_510.:
      R0 = DM(10, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x40);                   // -> wr_uslt_else_511.
      R8 = DM(-8, I3);
      R14 = LSHIFT R8 BY 13;
      R8 = R8 XOR R14;
      R14 = LSHIFT R8 BY -17;
      R8 = R8 XOR R14;
      R14 = LSHIFT R8 BY 5;
      R8 = R8 XOR R14;
      R14 = -0x1f;
      F0 = FLOAT R8 BY R14;
      R12 = 0x3f000000;                 // 0.5
      F0 = F0 * F12;
      F0 = F0 + F12;
      DM(-8, I3) = R8;
      R5 = DM(2, I3);
      R1 = DM(-3, I5);
      R12 = 0x7fffffff;
      R2 = R5 AND R12;
      R3 = DM(18, I5);
      F2 = F2 * F3;
      R3 = DM(19, I5);
      F2 = F2 + F3;
      R3 = DM(20, I5);
      F2 = F2 * F3;
      COMP(F0, F2);
      IF GE JUMP (PC, 0xa);                   // -> wr_uslt_else_512.
      R3 = DM(21, I5);
      F1 = F1 + F3;
      R3 = DM(22, I5);
      F1 = MIN(F1, F3);
.GLOBAL wr_uslt_else_512.;
wr_uslt_else_512.:
      R3 = DM(23, I5);
      F1 = F1 * F3;
      DM(-3, I5) = R1;
      DM(32, I4) = R1;
.GLOBAL wr_uslt_else_511.;
wr_uslt_else_511.:
      R0 = DM(I1, M6);
      R0 = DM(I2, M6);
      R0 = DM(I4, M6);
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      DM(-32, I5) = R0;
      IF NE JUMP (PC, -0xf1);                   // -> wr_uslt_loop_503.
      I1 = -0x6efffca4;
      R0 = R0 - R0;                     // 0
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      I3 = -0x6efffc64;
      I1 = -0x6efffde4;
      I2 = -0x6efffe24;
      I12 = 0x827f8f;                        // return address - 1: wr_uslt_ret_513. - 1
      JUMP (PC, 0x140d);                         // -> wr_uslt_sub_k_modes.
.GLOBAL wr_uslt_ret_513.;
wr_uslt_ret_513.:
      I1 = -0x6efffdc4;
      I2 = -0x6efffae4;
      I12 = 0x827f9b;                        // return address - 1: wr_uslt_ret_514. - 1
      JUMP (PC, 0x1401);                         // -> wr_uslt_sub_k_modes.
.GLOBAL wr_uslt_ret_514.;
wr_uslt_ret_514.:
      I1 = -0x6efffda4;
      I2 = -0x6efffaa4;
      I12 = 0x827fa7;                        // return address - 1: wr_uslt_ret_515. - 1
      JUMP (PC, 0x13f5);                         // -> wr_uslt_sub_k_modes.
.GLOBAL wr_uslt_ret_515.;
wr_uslt_ret_515.:
      I1 = -0x6efffe04;
      I2 = -0x6efffc64;
      I3 = -0x6efffd64;
      I4 = -0x6efffaf4;
      R0 = DM(10, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x1d);                   // -> wr_uslt_else_516.
      I0 = -0x6efffec4;
      R0 = 0x4;
      DM(13, I5) = R0;
.GLOBAL wr_uslt_loop_517.;
wr_uslt_loop_517.:
      I12 = 0x827fc8;                        // return address - 1: wr_uslt_ret_518. - 1
      JUMP (PC, 0x1450);                         // -> wr_uslt_sub_k_grit1.
.GLOBAL wr_uslt_ret_518.;
wr_uslt_ret_518.:
      R0 = DM(I1, M6);
      R0 = DM(I2, M6);
      R0 = DM(13, I5);
      R0 = R0 - 1;
      DM(13, I5) = R0;
      IF NE JUMP (PC, -0xd);                   // -> wr_uslt_loop_517.
      JUMP (PC, 0x20);                         // -> wr_uslt_fi_519.
.GLOBAL wr_uslt_else_516.;
wr_uslt_else_516.:
      I12 = 0x827fdb;                        // return address - 1: wr_uslt_ret_520. - 1
      JUMP (PC, 0x1482);                         // -> wr_uslt_sub_k_grit0.
.GLOBAL wr_uslt_ret_520.;
wr_uslt_ret_520.:
      R0 = DM(10, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x12);                   // -> wr_uslt_else_521.
      I1 = -0x6efffec4;
      I2 = -0x6efffc64;
      I3 = -0x6efffe04;
      I12 = 0x827ff2;                        // return address - 1: wr_uslt_ret_522. - 1
      JUMP (PC, 0x150d);                         // -> wr_uslt_sub_k_cloud.
.GLOBAL wr_uslt_ret_522.;
wr_uslt_ret_522.:
.GLOBAL wr_uslt_else_521.;
wr_uslt_else_521.:
.GLOBAL wr_uslt_fi_519.;
wr_uslt_fi_519.:
      JUMP (PC, 0x800);                         // -> wr_uslt_fi_523.
.GLOBAL wr_uslt_else_496.;
wr_uslt_else_496.:
      I1 = -0x6efffae4;
      I2 = -0x6efffc64;
      I3 = -0x6efffe04;
      R0 = DM(10, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x23);                   // -> wr_uslt_else_524.
      I0 = -0x6efffec4;
      I1 = -0x6efffe04;
      I3 = -0x6efffae4;
      R0 = 0x4;
      DM(13, I5) = R0;
.GLOBAL wr_uslt_loop_525.;
wr_uslt_loop_525.:
      I12 = 0x828019;                        // return address - 1: wr_uslt_ret_526. - 1
      JUMP (PC, 0x15ef);                         // -> wr_uslt_sub_k_noise1.
.GLOBAL wr_uslt_ret_526.;
wr_uslt_ret_526.:
      R0 = DM(I1, M6);
      R0 = DM(I2, M6);
      R0 = DM(13, I5);
      R0 = R0 - 1;
      DM(13, I5) = R0;
      IF NE JUMP (PC, -0xd);                   // -> wr_uslt_loop_525.
      JUMP (PC, 0x9);                         // -> wr_uslt_fi_527.
.GLOBAL wr_uslt_else_524.;
wr_uslt_else_524.:
      I12 = 0x82802c;                        // return address - 1: wr_uslt_ret_528. - 1
      JUMP (PC, 0x1649);                         // -> wr_uslt_sub_k_noise0.
.GLOBAL wr_uslt_ret_528.;
wr_uslt_ret_528.:
.GLOBAL wr_uslt_fi_527.;
wr_uslt_fi_527.:
      R0 = DM(12, I5);
      R0 = PASS R0;
      IF NE JUMP (PC, 0xe3);                   // -> wr_uslt_else_529.
      R0 = DM(5, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF LE JUMP (PC, 0x2c);                   // -> wr_uslt_else_530.
      I1 = -0x6efffe24;
      I2 = -0x6efffce4;
      R3 = DM(-4, I5);
      R4 = DM(5, I5);
      R5 = DM(-3, I5);
      R6 = 0x3fb33333;                  // 1.399999976158142
      R7 = DM(269, I5);
      R8 = 0x4;
.GLOBAL wr_uslt_loop_531.;
wr_uslt_loop_531.:
      R0 = DM(I2, M6);
      R3 = R3 - 1;
      R3 = PASS R3;
      IF GT JUMP (PC, 0x6);                   // -> wr_uslt_else_532.
      F5 = PASS F0;
      R3 = PASS R4;
.GLOBAL wr_uslt_else_532.;
wr_uslt_else_532.:
      F2 = F5 * F6;
      F2 = F2 * F7;
      DM(I1, M6) = F2;
      R8 = R8 - 1;
      IF NE JUMP (PC, -0xe);                   // -> wr_uslt_loop_531.
      DM(-4, I5) = R3;
      DM(-3, I5) = R5;
.GLOBAL wr_uslt_else_530.;
wr_uslt_else_530.:
      R0 = DM(-31, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0x91);                   // -> wr_uslt_else_533.
      R7 = DM(-31, I5);
      F6 = F7 * F7;
      R12 = 0x3b83126f;                 // 0.004000000189989805
      F6 = F6 * F12;
      R9 = DM(-10, I5);
      I4 = R9;
      R0 = DM(10, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x8);                   // -> wr_uslt_else_534.
      R8 = DM(15, I5);
      JUMP (PC, 0x5);                         // -> wr_uslt_fi_535.
.GLOBAL wr_uslt_else_534.;
wr_uslt_else_534.:
      R8 = DM(5, I4);
.GLOBAL wr_uslt_fi_535.;
wr_uslt_fi_535.:
      I1 = -0x6efffe44;
      I2 = -0x6efffe84;
      I4 = -0x6efffce4;
      R0 = 0x4;
      DM(-32, I5) = R0;
.GLOBAL wr_uslt_loop_536.;
wr_uslt_loop_536.:
      R5 = DM(I2, M6);
      R4 = DM(I4, M6);
      R1 = -0x80000000;
      R2 = R2 - R2;                     // 0.0
      COMP(F5, F2);
      IF EQ JUMP (PC, 0x32);                   // -> wr_uslt_else_537.
      R14 = LSHIFT R8 BY 13;
      R8 = R8 XOR R14;
      R14 = LSHIFT R8 BY -17;
      R8 = R8 XOR R14;
      R14 = LSHIFT R8 BY 5;
      R8 = R8 XOR R14;
      R14 = -0x1f;
      F0 = FLOAT R8 BY R14;
      R12 = 0x3f000000;                 // 0.5
      F0 = F0 * F12;
      F0 = F0 + F12;
      COMP(F0, F6);
      IF GE JUMP (PC, 0x19);                   // -> wr_uslt_else_538.
      R14 = LSHIFT R8 BY 13;
      R8 = R8 XOR R14;
      R14 = LSHIFT R8 BY -17;
      R8 = R8 XOR R14;
      R14 = LSHIFT R8 BY 5;
      R8 = R8 XOR R14;
      R14 = -0x1f;
      F0 = FLOAT R8 BY R14;
      R12 = 0x3eb33333;                 // 0.3499999940395355
      F0 = F0 * F12;
      F1 = F0 * F7;
.GLOBAL wr_uslt_else_538.;
wr_uslt_else_538.:
.GLOBAL wr_uslt_else_537.;
wr_uslt_else_537.:
      DM(I1, M6) = F1;
      R0 = DM(10, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x9);                   // -> wr_uslt_else_539.
      I12 = 0x8280da;                        // return address - 1: wr_uslt_rret_540. - 1
      JUMP (PC, 0xd93);                         // -> wr_uslt_rt_s_cloud.
.GLOBAL wr_uslt_rret_540.;
wr_uslt_rret_540.:
.GLOBAL wr_uslt_else_539.;
wr_uslt_else_539.:
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      DM(-32, I5) = R0;
      IF NE JUMP (PC, -0x4d);                   // -> wr_uslt_loop_536.
      R9 = DM(-10, I5);
      I4 = R9;
      R0 = DM(10, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x8);                   // -> wr_uslt_else_541.
      DM(15, I5) = R8;
      JUMP (PC, 0x5);                         // -> wr_uslt_fi_542.
.GLOBAL wr_uslt_else_541.;
wr_uslt_else_541.:
      DM(5, I4) = R8;
.GLOBAL wr_uslt_fi_542.;
wr_uslt_fi_542.:
      JUMP (PC, 0x1a);                         // -> wr_uslt_fi_543.
.GLOBAL wr_uslt_else_533.;
wr_uslt_else_533.:
      R0 = DM(10, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x12);                   // -> wr_uslt_else_544.
      I1 = -0x6efffec4;
      I2 = -0x6efffc64;
      I3 = -0x6efffe04;
      I12 = 0x82810f;                        // return address - 1: wr_uslt_ret_545. - 1
      JUMP (PC, 0x13f0);                         // -> wr_uslt_sub_k_cloud.
.GLOBAL wr_uslt_ret_545.;
wr_uslt_ret_545.:
.GLOBAL wr_uslt_else_544.;
wr_uslt_else_544.:
.GLOBAL wr_uslt_fi_543.;
wr_uslt_fi_543.:
      JUMP (PC, 0x27d);                         // -> wr_uslt_fi_546.
.GLOBAL wr_uslt_else_529.;
wr_uslt_else_529.:
      R0 = DM(12, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xa2);                   // -> wr_uslt_else_547.
      R0 = DM(279, I5);
      R1 = 0x3e99999a;                  // 0.30000001192092896
      COMP(F0, F1);
      IF LE JUMP (PC, 0x7e);                   // -> wr_uslt_else_548.
      R7 = DM(279, I5);
      F6 = F7 * F7;
      F6 = F6 * F7;
      R12 = 0x3b03126f;                 // 0.0020000000949949026
      F6 = F6 * F12;
      R9 = DM(-10, I5);
      I4 = R9;
      R0 = DM(10, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x8);                   // -> wr_uslt_else_549.
      R8 = DM(15, I5);
      JUMP (PC, 0x5);                         // -> wr_uslt_fi_550.
.GLOBAL wr_uslt_else_549.;
wr_uslt_else_549.:
      R8 = DM(5, I4);
.GLOBAL wr_uslt_fi_550.;
wr_uslt_fi_550.:
      I1 = -0x6efffe44;
      I2 = -0x6efffe84;
      I4 = -0x6efffce4;
      R0 = 0x4;
      DM(-32, I5) = R0;
.GLOBAL wr_uslt_loop_551.;
wr_uslt_loop_551.:
      R5 = DM(I2, M6);
      R4 = DM(I4, M6);
      R1 = -0x80000000;
      R14 = LSHIFT R8 BY 13;
      R8 = R8 XOR R14;
      R14 = LSHIFT R8 BY -17;
      R8 = R8 XOR R14;
      R14 = LSHIFT R8 BY 5;
      R8 = R8 XOR R14;
      R14 = -0x1f;
      F0 = FLOAT R8 BY R14;
      R12 = 0x3f000000;                 // 0.5
      F0 = F0 * F12;
      F0 = F0 + F12;
      COMP(F0, F6);
      IF GE JUMP (PC, 0x9);                   // -> wr_uslt_else_552.
      R12 = 0x3e4ccccd;                 // 0.20000000298023224
      F1 = F4 * F12;
      F1 = F1 * F7;
.GLOBAL wr_uslt_else_552.;
wr_uslt_else_552.:
      DM(I1, M6) = F1;
      R0 = DM(10, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x9);                   // -> wr_uslt_else_553.
      I12 = 0x828181;                        // return address - 1: wr_uslt_rret_554. - 1
      JUMP (PC, 0xcec);                         // -> wr_uslt_rt_s_cloud.
.GLOBAL wr_uslt_rret_554.;
wr_uslt_rret_554.:
.GLOBAL wr_uslt_else_553.;
wr_uslt_else_553.:
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      DM(-32, I5) = R0;
      IF NE JUMP (PC, -0x38);                   // -> wr_uslt_loop_551.
      R9 = DM(-10, I5);
      I4 = R9;
      R0 = DM(10, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x8);                   // -> wr_uslt_else_555.
      DM(15, I5) = R8;
      JUMP (PC, 0x5);                         // -> wr_uslt_fi_556.
.GLOBAL wr_uslt_else_555.;
wr_uslt_else_555.:
      DM(5, I4) = R8;
.GLOBAL wr_uslt_fi_556.;
wr_uslt_fi_556.:
      JUMP (PC, 0x1a);                         // -> wr_uslt_fi_557.
.GLOBAL wr_uslt_else_548.;
wr_uslt_else_548.:
      R0 = DM(10, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x12);                   // -> wr_uslt_else_558.
      I1 = -0x6efffec4;
      I2 = -0x6efffc64;
      I3 = -0x6efffe04;
      I12 = 0x8281b6;                        // return address - 1: wr_uslt_ret_559. - 1
      JUMP (PC, 0x1349);                         // -> wr_uslt_sub_k_cloud.
.GLOBAL wr_uslt_ret_559.;
wr_uslt_ret_559.:
.GLOBAL wr_uslt_else_558.;
wr_uslt_else_558.:
.GLOBAL wr_uslt_fi_557.;
wr_uslt_fi_557.:
      JUMP (PC, 0x1d6);                         // -> wr_uslt_fi_560.
.GLOBAL wr_uslt_else_547.;
wr_uslt_else_547.:
      I1 = -0x6efffe24;
      R0 = R0 - R0;                     // 0
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      DM(-3, I5) = R0;
      R9 = DM(-10, I5);
      I4 = R9;
      R0 = DM(10, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x8);                   // -> wr_uslt_else_561.
      R8 = DM(15, I5);
      JUMP (PC, 0x5);                         // -> wr_uslt_fi_562.
.GLOBAL wr_uslt_else_561.;
wr_uslt_else_561.:
      R8 = DM(5, I4);
.GLOBAL wr_uslt_fi_562.;
wr_uslt_fi_562.:
      I1 = -0x6efffe44;
      I2 = -0x6efffe84;
      I4 = -0x6efffce4;
      R0 = 0x4;
      DM(-32, I5) = R0;
.GLOBAL wr_uslt_loop_563.;
wr_uslt_loop_563.:
      R5 = DM(I2, M6);
      R4 = DM(I4, M6);
      R1 = -0x80000000;
      R0 = DM(5, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x162);                   // -> wr_uslt_else_564.
      R1 = -0x80000000;
      R14 = LSHIFT R8 BY 13;
      R8 = R8 XOR R14;
      R14 = LSHIFT R8 BY -17;
      R8 = R8 XOR R14;
      R14 = LSHIFT R8 BY 5;
      R8 = R8 XOR R14;
      R14 = -0x1f;
      F0 = FLOAT R8 BY R14;
      R12 = 0x3f000000;                 // 0.5
      F0 = F0 * F12;
      F0 = F0 + F12;
      R2 = DM(8, I5);
      R3 = 0x40800000;                  // 4.0
      F2 = F2 * F3;
      R3 = 0x3f800000;                  // 1.0
      F2 = F3 + F2;
      R3 = DM(277, I5);
      F2 = F3 * F2;
      R3 = 0x37aec33e;                  // 2.0833333110203966e-05
      F2 = F2 * F3;
      COMP(F0, F2);
      IF GE JUMP (PC, 0x12f);                   // -> wr_uslt_else_565.
      R9 = DM(-10, I5);
      I2 = R9;
      DM(5, I2) = R8;
      R9 = 0x4;
      R8 = DM(-32, I5);
      R9 = R9 - R8;
      DM(-4, I5) = R9;
      I12 = 0x828231;                        // return address - 1: wr_uslt_rret_566. - 1
      JUMP (PC, 0xc90);                         // -> wr_uslt_rt_s_bubs.
.GLOBAL wr_uslt_rret_566.;
wr_uslt_rret_566.:
      R0 = DM(-4, I5);
      DM(-3, I5) = R0;
      R9 = DM(-10, I5);
      I2 = R9;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x828240;                        // return address - 1: wr_uslt_ret_567. - 1
      JUMP (PC, 0xe00);                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_567.;
wr_uslt_ret_567.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = 0x407fef9e;                  // 3.999000072479248
      F0 = F0 * F1;
      R0 = TRUNC F0;
      DM(14, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x828254;                        // return address - 1: wr_uslt_ret_568. - 1
      JUMP (PC, 0xdec);                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_568.;
wr_uslt_ret_568.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(-0x6fffc7c8) = R0;
      DM(-18, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP (PC, 0xa);                   // -> wr_uslt_else_569.
      R0 = R0 - R0;                     // 0.0
      DM(-0x6fffc77c) = R0;
      JUMP (PC, 0x22);                         // -> wr_uslt_fi_570.
.GLOBAL wr_uslt_else_569.;
wr_uslt_else_569.:
      R0 = DM(-18, I5);
      I12 = 0x828272;                        // return address - 1: wr_uslt_ret_571. - 1
      JUMP (PC, 0xd5e);                         // -> wr_uslt_sub_s_log2.
.GLOBAL wr_uslt_ret_571.;
wr_uslt_ret_571.:
      R1 = DM(-0x6fffc7cc);
      R2 = 0x3fc00000;                  // 1.5
      F1 = F1 * F2;
      R2 = 0x3f000000;                  // 0.5
      F1 = F2 + F1;
      F0 = F1 * F0;
      I12 = 0x828286;                        // return address - 1: wr_uslt_ret_572. - 1
      JUMP (PC, 0xce4);                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_572.;
wr_uslt_ret_572.:
      DM(-0x6fffc77c) = R0;
.GLOBAL wr_uslt_fi_570.;
wr_uslt_fi_570.:
      R0 = DM(-0x6fffc7a0);
      R1 = 0x40c00000;                  // 6.0
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(-0x6fffc77c);
      F0 = F1 * F0;
      R0 = TRUNC F0;
      R0 = R0 + 1;
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(-0x6fffc6fc) = R0;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x8282aa;                        // return address - 1: wr_uslt_ret_573. - 1
      JUMP (PC, 0xd96);                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_573.;
wr_uslt_ret_573.:
      R1 = 0x3b83126f;                  // 0.004000000189989805
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(-0x6fffc76c);
      R2 = DM(-0x6fffc6fc);
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(-0x6fffc6dc) = R0;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x8282c7;                        // return address - 1: wr_uslt_ret_574. - 1
      JUMP (PC, 0xd79);                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_574.;
wr_uslt_ret_574.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = 0x3f333333;                  // 0.699999988079071
      F0 = F1 * F0;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F1 + F0;
      R2 = DM(-17, I5);
      F1 = F1 + F2;
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      DM(-0x6fffc758) = R0;
      R9 = DM(14, I5);
      R9 = LSHIFT R9 BY 2;
      R12 = DM(-10, I5);
      R9 = R9 + R12;
      R12 = 0x170;
      R9 = R9 + R12;
      I3 = R9;
      R0 = DM(-0x6fffc6dc);
      DM(0, I3) = R0;
      R0 = DM(-0x6fffc758);
      DM(4, I3) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(12, I3) = R0;
      R0 = DM(-0x6fffc7dc);
      F0 = F0 * F1;
      R1 = DM(8, I5);
      F0 = F1 + F0;
      R1 = 0x3fc00000;                  // 1.5
      F0 = MIN(F1, F0);
      DM(8, I5) = R0;
      R0 = DM(-0x6fffc758);
      R1 = 0x3e19999a;                  // 0.15000000596046448
      F0 = F0 * F1;
      DM(11, I5) = R0;
      R8 = DM(5, I2);
      DM(13, I5) = R8;
      R9 = 0x4;
      R8 = DM(-32, I5);
      R9 = R9 - R8;
      R9 = LSHIFT R9 BY 2;
      R12 = -0x6efffe44;
      R12 = R9 + R12;
      I1 = R12;
      R9 = 0x4;
      R8 = DM(-32, I5);
      R9 = R9 - R8;
      R9 = LSHIFT R9 BY 2;
      R12 = -0x6efffe84;
      R12 = R9 + R12;
      I2 = R12;
      R9 = 0x4;
      R8 = DM(-32, I5);
      R9 = R9 - R8;
      R9 = LSHIFT R9 BY 2;
      R12 = -0x6efffce4;
      R12 = R9 + R12;
      I4 = R12;
      R5 = DM(I2, M6);
      R4 = DM(I4, M6);
      R8 = DM(13, I5);
      R1 = DM(11, I5);
.GLOBAL wr_uslt_else_565.;
wr_uslt_else_565.:
      JUMP (PC, 0x6);                         // -> wr_uslt_fi_575.
.GLOBAL wr_uslt_else_564.;
wr_uslt_else_564.:
      R1 = -0x80000000;
.GLOBAL wr_uslt_fi_575.;
wr_uslt_fi_575.:
      R2 = DM(8, I5);
      R3 = DM(278, I5);
      F2 = F2 * F3;
      DM(8, I5) = R2;
      DM(I1, M6) = F1;
      R0 = DM(10, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x9);                   // -> wr_uslt_else_576.
      I12 = 0x828367;                        // return address - 1: wr_uslt_rret_577. - 1
      JUMP (PC, 0xb06);                         // -> wr_uslt_rt_s_cloud.
.GLOBAL wr_uslt_rret_577.;
wr_uslt_rret_577.:
.GLOBAL wr_uslt_else_576.;
wr_uslt_else_576.:
      R0 = DM(-32, I5);
      R0 = R0 - 1;
      DM(-32, I5) = R0;
      IF NE JUMP (PC, -0x189);                   // -> wr_uslt_loop_563.
      R9 = DM(-10, I5);
      I4 = R9;
      R0 = DM(10, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x8);                   // -> wr_uslt_else_578.
      DM(15, I5) = R8;
      JUMP (PC, 0x5);                         // -> wr_uslt_fi_579.
.GLOBAL wr_uslt_else_578.;
wr_uslt_else_578.:
      DM(5, I4) = R8;
.GLOBAL wr_uslt_fi_579.;
wr_uslt_fi_579.:
      R0 = 0x4;
      DM(-4, I5) = R0;
      I12 = 0x82838c;                        // return address - 1: wr_uslt_rret_580. - 1
      JUMP (PC, 0xb35);                         // -> wr_uslt_rt_s_bubs.
.GLOBAL wr_uslt_rret_580.;
wr_uslt_rret_580.:
.GLOBAL wr_uslt_fi_560.;
wr_uslt_fi_560.:
.GLOBAL wr_uslt_fi_546.;
wr_uslt_fi_546.:
      R0 = DM(-6, I5);
      R1 = DM(-5, I5);
      COMP(R0, R1);
      IF GE JUMP (PC, 0x60);                   // -> wr_uslt_else_581.
      R12 = R12 - R12;                  // 0
      F1 = FLOAT R0 BY R12;
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 + F2;
      I2 = -0x6efffa64;
      DM(0, I2) = R1;
      R0 = DM(0, I5);
      DM(1, I2) = R0;
      R0 = DM(1, I5);
      DM(2, I2) = R0;
      I1 = -0x6efffe64;
      I12 = 0x8283b1;                        // return address - 1: wr_uslt_ret_582. - 1
      JUMP (PC, 0xdbb);                         // -> wr_uslt_sub_k_sine.
.GLOBAL wr_uslt_ret_582.;
wr_uslt_ret_582.:
      I1 = -0x6efffe64;
      I2 = -0x6efffce4;
      R8 = DM(-6, I5);
      R9 = DM(-5, I5);
      R4 = DM(2, I5);
      R5 = 0x3ecccccd;                  // 0.4000000059604645
      R6 = DM(3, I5);
      R7 = 0x3f666666;                  // 0.8999999761581421
      R10 = DM(12, I5);
      R10 = PASS R10;
      IF EQ JUMP (PC, 0x6);                   // -> wr_uslt_else_583.
      R7 = 0x3f800000;                  // 1.0
.GLOBAL wr_uslt_else_583.;
wr_uslt_else_583.:
      R10 = 0x18;
      R11 = 0x4;
.GLOBAL wr_uslt_loop_584.;
wr_uslt_loop_584.:
      R0 = R0 - R0;                     // 0.0
      COMP(R8, R9);
      IF GE JUMP (PC, 0x10);                   // -> wr_uslt_else_585.
      R0 = DM(0, I1);
      COMP(R8, R10);
      IF GE JUMP (PC, 0x9);                   // -> wr_uslt_else_586.
      R1 = DM(0, I2);
      F1 = F1 * F4;
      F1 = F1 * F5;
      F1 = F1 * F6;
      F0 = F0 + F1;
.GLOBAL wr_uslt_else_586.;
wr_uslt_else_586.:
      F0 = F0 * F7;
.GLOBAL wr_uslt_else_585.;
wr_uslt_else_585.:
      DM(I1, M6) = F0;
      COMP(R8, R9);
      IF GE JUMP (PC, 0x4);                   // -> wr_uslt_else_587.
      R8 = R8 + 1;
.GLOBAL wr_uslt_else_587.;
wr_uslt_else_587.:
      R1 = DM(I2, M6);
      R11 = R11 - 1;
      IF NE JUMP (PC, -0x1a);                   // -> wr_uslt_loop_584.
      DM(-6, I5) = R8;
.GLOBAL wr_uslt_else_581.;
wr_uslt_else_581.:
      R0 = DM(12, I5);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x224);                   // -> wr_uslt_else_588.
      I3 = -0x6efffe04;
      R4 = DM(-8, I5);
      R5 = DM(-7, I5);
      R2 = DM(-28, I5);
      R6 = R4 - R2;
      R12 = 0x800;
      R6 = PASS R6;
      IF GE JUMP (PC, 0x5);                   // -> wr_uslt_else_589.
      R6 = R12 + R6;
.GLOBAL wr_uslt_else_589.;
wr_uslt_else_589.:
      R2 = DM(-27, I5);
      R7 = R5 - R2;
      R12 = 0x800;
      R7 = PASS R7;
      IF GE JUMP (PC, 0x5);                   // -> wr_uslt_else_590.
      R7 = R12 + R7;
.GLOBAL wr_uslt_else_590.;
wr_uslt_else_590.:
      R9 = DM(-25, I5);
      R10 = 0x9000;
      R10 = R10 + R9;
      R1 = MAX(R4, R5);
      R1 = MAX(R1, R6);
      R1 = MAX(R1, R7);
      R12 = 0x7fc;
      R0 = DM(11, I5);
      R2 = R2 - R2;                     // 0.0
      COMP(F0, F2);
      IF LE JUMP (PC, 0x5);                   // -> wr_uslt_else_591.
      R1 = 0x800;
.GLOBAL wr_uslt_else_591.;
wr_uslt_else_591.:
      COMP(R1, R12);
      IF GT JUMP (PC, 0x40);                   // -> wr_uslt_else_592.
      R8 = LSHIFT R4 BY 2;
      R8 = R8 + R9;
      I0 = R8;
      R8 = LSHIFT R6 BY 2;
      R8 = R8 + R9;
      I1 = R8;
      R8 = LSHIFT R7 BY 2;
      R8 = R8 + R10;
      I2 = R8;
      R8 = LSHIFT R5 BY 2;
      R8 = R8 + R10;
      I4 = R8;
      I12 = 0x82844f;                        // return address - 1: wr_uslt_ret_593. - 1
      JUMP (PC, 0x12c7);                         // -> wr_uslt_sub_k_fib40.
.GLOBAL wr_uslt_ret_593.;
wr_uslt_ret_593.:
      R8 = DM(-8, I5);
      R12 = 0x4;
      R8 = R8 + R12;
      R12 = 0x800;
      COMP(R8, R12);
      IF LT JUMP (PC, 0x4);                   // -> wr_uslt_else_594.
      R8 = R8 - R12;
.GLOBAL wr_uslt_else_594.;
wr_uslt_else_594.:
      DM(-8, I5) = R8;
      R8 = DM(-7, I5);
      R12 = 0x4;
      R8 = R8 + R12;
      R12 = 0x800;
      COMP(R8, R12);
      IF LT JUMP (PC, 0x4);                   // -> wr_uslt_else_595.
      R8 = R8 - R12;
.GLOBAL wr_uslt_else_595.;
wr_uslt_else_595.:
      DM(-7, I5) = R8;
      JUMP (PC, 0xba);                         // -> wr_uslt_fi_596.
.GLOBAL wr_uslt_else_592.;
wr_uslt_else_592.:
      R0 = R0 - R0;                     // 0
      DM(-19, I5) = R0;
      R0 = 0x4;
      DM(13, I5) = R0;
.GLOBAL wr_uslt_loop_597.;
wr_uslt_loop_597.:
      R9 = DM(-19, I5);
      R12 = -0x6efffe04;
      I3 = R12;
      R12 = R9 + R12;
      I4 = R12;
      R0 = DM(-24, I4);
      DM(8, I3) = R0;
      R0 = DM(-16, I4);
      DM(9, I3) = R0;
      R0 = DM(-8, I4);
      DM(30, I3) = R0;
      R0 = DM(0, I4);
      DM(31, I3) = R0;
      R0 = DM(-32, I4);
      DM(-28, I3) = R0;
      R4 = DM(-8, I5);
      R5 = DM(-7, I5);
      R2 = DM(-28, I5);
      R6 = R4 - R2;
      R12 = 0x800;
      R6 = PASS R6;
      IF GE JUMP (PC, 0x5);                   // -> wr_uslt_else_598.
      R6 = R12 + R6;
.GLOBAL wr_uslt_else_598.;
wr_uslt_else_598.:
      R2 = DM(-27, I5);
      R7 = R5 - R2;
      R12 = 0x800;
      R7 = PASS R7;
      IF GE JUMP (PC, 0x5);                   // -> wr_uslt_else_599.
      R7 = R12 + R7;
.GLOBAL wr_uslt_else_599.;
wr_uslt_else_599.:
      R9 = DM(-25, I5);
      R10 = 0x9000;
      R10 = R10 + R9;
      R8 = LSHIFT R4 BY 2;
      R8 = R8 + R9;
      I0 = R8;
      R8 = LSHIFT R6 BY 2;
      R8 = R8 + R9;
      I1 = R8;
      R8 = LSHIFT R7 BY 2;
      R8 = R8 + R10;
      I2 = R8;
      R8 = LSHIFT R5 BY 2;
      R8 = R8 + R10;
      I4 = R8;
      I3 = -0x6efffe04;
      R0 = DM(11, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0xc);                   // -> wr_uslt_else_600.
      I12 = 0x8284de;                        // return address - 1: wr_uslt_ret_601. - 1
      JUMP (PC, 0x1412);                         // -> wr_uslt_sub_k_fib11.
.GLOBAL wr_uslt_ret_601.;
wr_uslt_ret_601.:
      JUMP (PC, 0x9);                         // -> wr_uslt_fi_602.
.GLOBAL wr_uslt_else_600.;
wr_uslt_else_600.:
      I12 = 0x8284e7;                        // return address - 1: wr_uslt_ret_603. - 1
      JUMP (PC, 0x1494);                         // -> wr_uslt_sub_k_fib10.
.GLOBAL wr_uslt_ret_603.;
wr_uslt_ret_603.:
.GLOBAL wr_uslt_fi_602.;
wr_uslt_fi_602.:
      R8 = DM(-8, I5);
      R12 = 0x1;
      R8 = R8 + R12;
      R12 = 0x800;
      COMP(R8, R12);
      IF LT JUMP (PC, 0x4);                   // -> wr_uslt_else_604.
      R8 = R8 - R12;
.GLOBAL wr_uslt_else_604.;
wr_uslt_else_604.:
      DM(-8, I5) = R8;
      R8 = DM(-7, I5);
      R12 = 0x1;
      R8 = R8 + R12;
      R12 = 0x800;
      COMP(R8, R12);
      IF LT JUMP (PC, 0x4);                   // -> wr_uslt_else_605.
      R8 = R8 - R12;
.GLOBAL wr_uslt_else_605.;
wr_uslt_else_605.:
      DM(-7, I5) = R8;
      R9 = DM(-19, I5);
      R12 = -0x6efffe04;
      I3 = R12;
      R12 = R9 + R12;
      I4 = R12;
      R0 = DM(8, I3);
      DM(-24, I4) = R0;
      R0 = DM(9, I3);
      DM(-16, I4) = R0;
      R9 = DM(-19, I5);
      R12 = 0x4;
      R9 = R9 + R12;
      DM(-19, I5) = R9;
      R0 = DM(13, I5);
      R0 = R0 - 1;
      DM(13, I5) = R0;
      IF NE JUMP (PC, -0xad);                   // -> wr_uslt_loop_597.
.GLOBAL wr_uslt_fi_596.;
wr_uslt_fi_596.:
      R0 = DM(8, I5);
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      COMP(F0, F1);
      IF LE JUMP (PC, 0x65);                   // -> wr_uslt_else_606.
      R1 = DM(-0x6fffc624);
      R2 = TRUNC F1;
      R12 = R12 - R12;                  // 0
      F3 = FLOAT R2 BY R12;
      F7 = F1 - F3;
      R9 = DM(-8, I5);
      R12 = 0x3;
      R2 = R12 + R2;
      R9 = R9 - R2;
      R12 = 0x800;
      R9 = PASS R9;
      IF GE JUMP (PC, 0x4);                   // -> wr_uslt_else_607.
      R9 = R9 + R12;
.GLOBAL wr_uslt_else_607.;
wr_uslt_else_607.:
      R11 = DM(-25, I5);
      R4 = DM(8, I5);
      R5 = 0x3f800000;                  // 1.0
      F5 = F5 - F4;
      R6 = 0x3f4ccccd;                  // 0.800000011920929
      F6 = F4 * F6;
      I1 = -0x6efffe44;
      I2 = -0x6efffe44;
      R10 = PASS R9;
      R10 = R10 - 1;
      R12 = 0x800;
      R10 = PASS R10;
      IF GE JUMP (PC, 0x4);                   // -> wr_uslt_else_608.
      R10 = R10 + R12;
.GLOBAL wr_uslt_else_608.;
wr_uslt_else_608.:
      R8 = LSHIFT R10 BY 2;
      R8 = R8 + R11;
      I4 = R8;
      R3 = DM(0, I4);
      R10 = 0x4;
.GLOBAL wr_uslt_loop_609.;
wr_uslt_loop_609.:
      R8 = LSHIFT R9 BY 2;
      R8 = R8 + R11;
      I4 = R8;
      R0 = DM(0, I4);
      F1 = F3 - F0;
      F3 = PASS F0;
      F1 = F1 * F7;
      F0 = F0 + F1;
      R1 = DM(I2, M6);
      F2 = F1 * F5;
      F0 = F1 + F0;
      F0 = F6 * F0;
      F0 = F2 + F0;
      DM(I1, M6) = F0;
      R9 = R9 + 1;
      R12 = 0x800;
      COMP(R9, R12);
      IF LT JUMP (PC, 0x4);                   // -> wr_uslt_else_610.
      R9 = R9 - R12;
.GLOBAL wr_uslt_else_610.;
wr_uslt_else_610.:
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x21);                   // -> wr_uslt_loop_609.
.GLOBAL wr_uslt_else_606.;
wr_uslt_else_606.:
      I1 = -0x6efffae4;
      I2 = -0x6efffc64;
      I3 = -0x6efffe04;
      R0 = DM(4, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x4b);                   // -> wr_uslt_else_611.
      R0 = DM(10, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x23);                   // -> wr_uslt_else_612.
      I0 = -0x6efffec4;
      I1 = -0x6efffe04;
      I3 = -0x6efffae4;
      R0 = 0x4;
      DM(13, I5) = R0;
.GLOBAL wr_uslt_loop_613.;
wr_uslt_loop_613.:
      I12 = 0x8285ba;                        // return address - 1: wr_uslt_ret_614. - 1
      JUMP (PC, 0x143b);                         // -> wr_uslt_sub_k_after11.
.GLOBAL wr_uslt_ret_614.;
wr_uslt_ret_614.:
      R0 = DM(I1, M6);
      R0 = DM(I2, M6);
      R0 = DM(13, I5);
      R0 = R0 - 1;
      DM(13, I5) = R0;
      IF NE JUMP (PC, -0xd);                   // -> wr_uslt_loop_613.
      JUMP (PC, 0x20);                         // -> wr_uslt_fi_615.
.GLOBAL wr_uslt_else_612.;
wr_uslt_else_612.:
      I0 = -0x6efffec4;
      I1 = -0x6efffe04;
      I3 = -0x6efffae4;
      R0 = 0x4;
      DM(13, I5) = R0;
.GLOBAL wr_uslt_loop_616.;
wr_uslt_loop_616.:
      I12 = 0x8285da;                        // return address - 1: wr_uslt_ret_617. - 1
      JUMP (PC, 0x1471);                         // -> wr_uslt_sub_k_after10.
.GLOBAL wr_uslt_ret_617.;
wr_uslt_ret_617.:
      R0 = DM(I1, M6);
      R0 = DM(I2, M6);
      R0 = DM(13, I5);
      R0 = R0 - 1;
      DM(13, I5) = R0;
      IF NE JUMP (PC, -0xd);                   // -> wr_uslt_loop_616.
.GLOBAL wr_uslt_fi_615.;
wr_uslt_fi_615.:
      JUMP (PC, 0x31);                         // -> wr_uslt_fi_618.
.GLOBAL wr_uslt_else_611.;
wr_uslt_else_611.:
      R0 = DM(10, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x23);                   // -> wr_uslt_else_619.
      I0 = -0x6efffec4;
      I1 = -0x6efffe04;
      I3 = -0x6efffae4;
      R0 = 0x4;
      DM(13, I5) = R0;
.GLOBAL wr_uslt_loop_620.;
wr_uslt_loop_620.:
      I12 = 0x828602;                        // return address - 1: wr_uslt_ret_621. - 1
      JUMP (PC, 0x148f);                         // -> wr_uslt_sub_k_after01.
.GLOBAL wr_uslt_ret_621.;
wr_uslt_ret_621.:
      R0 = DM(I1, M6);
      R0 = DM(I2, M6);
      R0 = DM(13, I5);
      R0 = R0 - 1;
      DM(13, I5) = R0;
      IF NE JUMP (PC, -0xd);                   // -> wr_uslt_loop_620.
      JUMP (PC, 0x9);                         // -> wr_uslt_fi_622.
.GLOBAL wr_uslt_else_619.;
wr_uslt_else_619.:
      I12 = 0x828615;                        // return address - 1: wr_uslt_ret_623. - 1
      JUMP (PC, 0x14a5);                         // -> wr_uslt_sub_k_after00.
.GLOBAL wr_uslt_ret_623.;
wr_uslt_ret_623.:
.GLOBAL wr_uslt_fi_622.;
wr_uslt_fi_622.:
.GLOBAL wr_uslt_fi_618.;
wr_uslt_fi_618.:
      JUMP (PC, 0x1dd);                         // -> wr_uslt_fi_624.
.GLOBAL wr_uslt_else_588.;
wr_uslt_else_588.:
      R0 = DM(12, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xef);                   // -> wr_uslt_else_625.
      I3 = -0x6efffd64;
      R4 = DM(-8, I5);
      R2 = DM(-28, I5);
      R6 = R4 - R2;
      R12 = 0x800;
      R6 = PASS R6;
      IF GE JUMP (PC, 0x5);                   // -> wr_uslt_else_626.
      R6 = R12 + R6;
.GLOBAL wr_uslt_else_626.;
wr_uslt_else_626.:
      R7 = PASS R4;
      R2 = DM(4, I5);
      R7 = R4 - R2;
      R12 = 0x800;
      R7 = PASS R7;
      IF GE JUMP (PC, 0x5);                   // -> wr_uslt_else_627.
      R7 = R12 + R7;
.GLOBAL wr_uslt_else_627.;
wr_uslt_else_627.:
      R9 = DM(-25, I5);
      R1 = MAX(R4, R6);
      R1 = MAX(R1, R7);
      R12 = 0x7fc;
      COMP(R1, R12);
      IF GT JUMP (PC, 0x46);                   // -> wr_uslt_else_628.
      R8 = LSHIFT R6 BY 2;
      R8 = R8 + R9;
      I1 = R8;
      R8 = LSHIFT R4 BY 2;
      R8 = R8 + R9;
      I2 = R8;
      R8 = LSHIFT R7 BY 2;
      R8 = R8 + R9;
      I4 = R8;
      R0 = 0x4;
      DM(13, I5) = R0;
.GLOBAL wr_uslt_loop_629.;
wr_uslt_loop_629.:
      R9 = DM(13, I5);
      R9 = LSHIFT R9 BY 2;
      R12 = -0x6efffdf4;
      R12 = R12 - R9;
      I0 = R12;
      I12 = 0x828671;                        // return address - 1: wr_uslt_ret_630. - 1
      JUMP (PC, 0x148b);                         // -> wr_uslt_sub_k_skin1.
.GLOBAL wr_uslt_ret_630.;
wr_uslt_ret_630.:
      R0 = DM(I1, M6);
      R0 = DM(I2, M6);
      R0 = DM(I4, M6);
      R0 = DM(13, I5);
      R0 = R0 - 1;
      DM(13, I5) = R0;
      IF NE JUMP (PC, -0x19);                   // -> wr_uslt_loop_629.
      R8 = DM(-8, I5);
      R12 = 0x4;
      R8 = R8 + R12;
      R12 = 0x800;
      COMP(R8, R12);
      IF LT JUMP (PC, 0x4);                   // -> wr_uslt_else_631.
      R8 = R8 - R12;
.GLOBAL wr_uslt_else_631.;
wr_uslt_else_631.:
      DM(-8, I5) = R8;
      JUMP (PC, 0x65);                         // -> wr_uslt_fi_632.
.GLOBAL wr_uslt_else_628.;
wr_uslt_else_628.:
      R0 = R0 - R0;                     // 0
      DM(-19, I5) = R0;
      R0 = 0x4;
      DM(13, I5) = R0;
.GLOBAL wr_uslt_loop_633.;
wr_uslt_loop_633.:
      R4 = DM(-8, I5);
      R2 = DM(-28, I5);
      R6 = R4 - R2;
      R12 = 0x800;
      R6 = PASS R6;
      IF GE JUMP (PC, 0x5);                   // -> wr_uslt_else_634.
      R6 = R12 + R6;
.GLOBAL wr_uslt_else_634.;
wr_uslt_else_634.:
      R7 = PASS R4;
      R2 = DM(4, I5);
      R7 = R4 - R2;
      R12 = 0x800;
      R7 = PASS R7;
      IF GE JUMP (PC, 0x5);                   // -> wr_uslt_else_635.
      R7 = R12 + R7;
.GLOBAL wr_uslt_else_635.;
wr_uslt_else_635.:
      R9 = DM(-25, I5);
      R8 = LSHIFT R6 BY 2;
      R8 = R8 + R9;
      I1 = R8;
      R8 = LSHIFT R4 BY 2;
      R8 = R8 + R9;
      I2 = R8;
      R8 = LSHIFT R7 BY 2;
      R8 = R8 + R9;
      I4 = R8;
      R9 = DM(-19, I5);
      R12 = -0x6efffe04;
      R12 = R9 + R12;
      I0 = R12;
      I12 = 0x8286d2;                        // return address - 1: wr_uslt_ret_636. - 1
      JUMP (PC, 0x142a);                         // -> wr_uslt_sub_k_skin1.
.GLOBAL wr_uslt_ret_636.;
wr_uslt_ret_636.:
      R8 = DM(-8, I5);
      R12 = 0x1;
      R8 = R8 + R12;
      R12 = 0x800;
      COMP(R8, R12);
      IF LT JUMP (PC, 0x4);                   // -> wr_uslt_else_637.
      R8 = R8 - R12;
.GLOBAL wr_uslt_else_637.;
wr_uslt_else_637.:
      DM(-8, I5) = R8;
      R9 = DM(-19, I5);
      R12 = 0x4;
      R9 = R9 + R12;
      DM(-19, I5) = R9;
      R0 = DM(13, I5);
      R0 = R0 - 1;
      DM(13, I5) = R0;
      IF NE JUMP (PC, -0x58);                   // -> wr_uslt_loop_633.
.GLOBAL wr_uslt_fi_632.;
wr_uslt_fi_632.:
      I0 = -0x6efffec4;
      I1 = -0x6efffe04;
      I2 = -0x6efffc64;
      I3 = -0x6efffab0;
      R0 = DM(10, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x9);                   // -> wr_uslt_else_638.
      I12 = 0x828709;                        // return address - 1: wr_uslt_ret_639. - 1
      JUMP (PC, 0x1569);                         // -> wr_uslt_sub_k_swarm.
.GLOBAL wr_uslt_ret_639.;
wr_uslt_ret_639.:
.GLOBAL wr_uslt_else_638.;
wr_uslt_else_638.:
      JUMP (PC, 0xe9);                         // -> wr_uslt_fi_640.
.GLOBAL wr_uslt_else_625.;
wr_uslt_else_625.:
      I3 = -0x6efffd64;
      R4 = DM(-8, I5);
      R2 = DM(-28, I5);
      R6 = R4 - R2;
      R12 = 0x800;
      R6 = PASS R6;
      IF GE JUMP (PC, 0x5);                   // -> wr_uslt_else_641.
      R6 = R12 + R6;
.GLOBAL wr_uslt_else_641.;
wr_uslt_else_641.:
      R7 = PASS R4;
      R9 = DM(-25, I5);
      R1 = MAX(R4, R6);
      R1 = MAX(R1, R7);
      R12 = 0x7fc;
      COMP(R1, R12);
      IF GT JUMP (PC, 0x3f);                   // -> wr_uslt_else_642.
      R8 = LSHIFT R6 BY 2;
      R8 = R8 + R9;
      I1 = R8;
      R8 = LSHIFT R4 BY 2;
      R8 = R8 + R9;
      I2 = R8;
      R0 = 0x4;
      DM(13, I5) = R0;
.GLOBAL wr_uslt_loop_643.;
wr_uslt_loop_643.:
      R9 = DM(13, I5);
      R9 = LSHIFT R9 BY 2;
      R12 = -0x6efffdf4;
      R12 = R12 - R9;
      I0 = R12;
      I12 = 0x82874b;                        // return address - 1: wr_uslt_ret_644. - 1
      JUMP (PC, 0x1563);                         // -> wr_uslt_sub_k_fluid1.
.GLOBAL wr_uslt_ret_644.;
wr_uslt_ret_644.:
      R0 = DM(I1, M6);
      R0 = DM(I2, M6);
      R0 = DM(13, I5);
      R0 = R0 - 1;
      DM(13, I5) = R0;
      IF NE JUMP (PC, -0x18);                   // -> wr_uslt_loop_643.
      R8 = DM(-8, I5);
      R12 = 0x4;
      R8 = R8 + R12;
      R12 = 0x800;
      COMP(R8, R12);
      IF LT JUMP (PC, 0x4);                   // -> wr_uslt_else_645.
      R8 = R8 - R12;
.GLOBAL wr_uslt_else_645.;
wr_uslt_else_645.:
      DM(-8, I5) = R8;
      JUMP (PC, 0x53);                         // -> wr_uslt_fi_646.
.GLOBAL wr_uslt_else_642.;
wr_uslt_else_642.:
      R0 = R0 - R0;                     // 0
      DM(-19, I5) = R0;
      R0 = 0x4;
      DM(13, I5) = R0;
.GLOBAL wr_uslt_loop_647.;
wr_uslt_loop_647.:
      R4 = DM(-8, I5);
      R2 = DM(-28, I5);
      R6 = R4 - R2;
      R12 = 0x800;
      R6 = PASS R6;
      IF GE JUMP (PC, 0x5);                   // -> wr_uslt_else_648.
      R6 = R12 + R6;
.GLOBAL wr_uslt_else_648.;
wr_uslt_else_648.:
      R7 = PASS R4;
      R9 = DM(-25, I5);
      R8 = LSHIFT R6 BY 2;
      R8 = R8 + R9;
      I1 = R8;
      R8 = LSHIFT R4 BY 2;
      R8 = R8 + R9;
      I2 = R8;
      R9 = DM(-19, I5);
      R12 = -0x6efffe04;
      R12 = R9 + R12;
      I0 = R12;
      I12 = 0x828799;                        // return address - 1: wr_uslt_ret_649. - 1
      JUMP (PC, 0x1515);                         // -> wr_uslt_sub_k_fluid1.
.GLOBAL wr_uslt_ret_649.;
wr_uslt_ret_649.:
      R8 = DM(-8, I5);
      R12 = 0x1;
      R8 = R8 + R12;
      R12 = 0x800;
      COMP(R8, R12);
      IF LT JUMP (PC, 0x4);                   // -> wr_uslt_else_650.
      R8 = R8 - R12;
.GLOBAL wr_uslt_else_650.;
wr_uslt_else_650.:
      DM(-8, I5) = R8;
      R9 = DM(-19, I5);
      R12 = 0x4;
      R9 = R9 + R12;
      DM(-19, I5) = R9;
      R0 = DM(13, I5);
      R0 = R0 - 1;
      DM(13, I5) = R0;
      IF NE JUMP (PC, -0x46);                   // -> wr_uslt_loop_647.
.GLOBAL wr_uslt_fi_646.;
wr_uslt_fi_646.:
      I0 = -0x6efffec4;
      I1 = -0x6efffe04;
      I2 = -0x6efffc64;
      R0 = DM(10, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x1a);                   // -> wr_uslt_else_651.
      R0 = 0x4;
      DM(13, I5) = R0;
.GLOBAL wr_uslt_loop_652.;
wr_uslt_loop_652.:
      I12 = 0x8287d1;                        // return address - 1: wr_uslt_ret_653. - 1
      JUMP (PC, 0x15b4);                         // -> wr_uslt_sub_k_mist1.
.GLOBAL wr_uslt_ret_653.;
wr_uslt_ret_653.:
      R0 = DM(I1, M6);
      R0 = DM(I2, M6);
      R0 = DM(13, I5);
      R0 = R0 - 1;
      DM(13, I5) = R0;
      IF NE JUMP (PC, -0xd);                   // -> wr_uslt_loop_652.
      JUMP (PC, 0x17);                         // -> wr_uslt_fi_654.
.GLOBAL wr_uslt_else_651.;
wr_uslt_else_651.:
      R0 = 0x4;
      DM(13, I5) = R0;
.GLOBAL wr_uslt_loop_655.;
wr_uslt_loop_655.:
      I12 = 0x8287e8;                        // return address - 1: wr_uslt_ret_656. - 1
      JUMP (PC, 0x15c9);                         // -> wr_uslt_sub_k_mist0.
.GLOBAL wr_uslt_ret_656.;
wr_uslt_ret_656.:
      R0 = DM(I1, M6);
      R0 = DM(I2, M6);
      R0 = DM(13, I5);
      R0 = R0 - 1;
      DM(13, I5) = R0;
      IF NE JUMP (PC, -0xd);                   // -> wr_uslt_loop_655.
.GLOBAL wr_uslt_fi_654.;
wr_uslt_fi_654.:
.GLOBAL wr_uslt_fi_640.;
wr_uslt_fi_640.:
.GLOBAL wr_uslt_fi_624.;
wr_uslt_fi_624.:
.GLOBAL wr_uslt_fi_523.;
wr_uslt_fi_523.:
      R0 = DM(-23, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x212);                   // -> wr_uslt_else_657.
      I2 = -0x6efffc64;
      I3 = -0x6efffe04;
      R0 = DM(-21, I5);
      R12 = 0x1;
      COMP(R0, R12);
      IF EQ JUMP (PC, 0x16);                   // -> wr_uslt_else_658.
      R0 = PASS R0;
      IF NE JUMP (PC, 0xc);                   // -> wr_uslt_else_659.
      I12 = 0x828810;                        // return address - 1: wr_uslt_ret_660. - 1
      JUMP (PC, 0x15c2);                         // -> wr_uslt_sub_k_drive1.
.GLOBAL wr_uslt_ret_660.;
wr_uslt_ret_660.:
      JUMP (PC, 0x9);                         // -> wr_uslt_fi_661.
.GLOBAL wr_uslt_else_659.;
wr_uslt_else_659.:
      I12 = 0x828819;                        // return address - 1: wr_uslt_ret_662. - 1
      JUMP (PC, 0x15d8);                         // -> wr_uslt_sub_k_drive0.
.GLOBAL wr_uslt_ret_662.;
wr_uslt_ret_662.:
.GLOBAL wr_uslt_fi_661.;
wr_uslt_fi_661.:
.GLOBAL wr_uslt_else_658.;
wr_uslt_else_658.:
      R0 = R0 - R0;                     // 0
      DM(9, I5) = R0;
      R0 = DM(-21, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x16);                   // -> wr_uslt_else_663.
      R0 = DM(6, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP (PC, 0xf);                   // -> wr_uslt_else_664.
      R0 = DM(-34, I5);
      R1 = 0x1a;
      COMP(R0, R1);
      IF LE JUMP (PC, 0x7);                   // -> wr_uslt_else_665.
      R0 = 0x1;
      DM(9, I5) = R0;
.GLOBAL wr_uslt_else_665.;
wr_uslt_else_665.:
.GLOBAL wr_uslt_else_664.;
wr_uslt_else_664.:
.GLOBAL wr_uslt_else_663.;
wr_uslt_else_663.:
      R0 = DM(-23, I5);
      DM(-32, I5) = R0;
      R0 = -0x6efffa24;
      DM(-9, I5) = R0;
.GLOBAL wr_uslt_vloop_666.;
wr_uslt_vloop_666.:
      R0 = DM(7, I5);
      R1 = DM(9, I5);
      R0 = R0 OR R1;
      IF EQ JUMP (PC, 0x67);                   // -> wr_uslt_else_667.
      R12 = DM(-9, I5);
      I2 = R12;
      R8 = DM(8, I2);
      R9 = DM(-20, I5);
      R0 = DM(7, I5);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x4);                   // -> wr_uslt_else_668.
      R8 = PASS R9;
.GLOBAL wr_uslt_else_668.;
wr_uslt_else_668.:
      COMP(R8, R9);
      IF GE JUMP (PC, 0x4a);                   // -> wr_uslt_else_669.
      R8 = R8 + 1;
      R12 = R12 - R12;                  // 0
      F1 = FLOAT R8 BY R12;
      I2 = -0x6efffa64;
      DM(0, I2) = R1;
      R0 = DM(-2, I5);
      DM(1, I2) = R0;
      R0 = DM(-1, I5);
      DM(2, I2) = R0;
      I1 = -0x6efffc84;
      I12 = 0x828875;                        // return address - 1: wr_uslt_ret_670. - 1
      JUMP (PC, 0x8f7);                         // -> wr_uslt_sub_k_sine.
.GLOBAL wr_uslt_ret_670.;
wr_uslt_ret_670.:
      R12 = DM(-9, I5);
      I2 = R12;
      R8 = DM(8, I2);
      R9 = DM(-20, I5);
      I1 = -0x6efffc84;
      R1 = -0x80000000;
      R4 = R4 - R4;                     // 0
      R10 = 0x4;
.GLOBAL wr_uslt_loop_671.;
wr_uslt_loop_671.:
      R0 = DM(0, I1);
      COMP(R8, R9);
      IF GE JUMP (PC, 0xd);                   // -> wr_uslt_else_672.
      R8 = R8 + 1;
      COMP(R8, R4);
      IF GT JUMP (PC, 0x5);                   // -> wr_uslt_else_673.
      F0 = PASS F1;
.GLOBAL wr_uslt_else_673.;
wr_uslt_else_673.:
      JUMP (PC, 0x5);                         // -> wr_uslt_fi_674.
.GLOBAL wr_uslt_else_672.;
wr_uslt_else_672.:
      F0 = PASS F1;
.GLOBAL wr_uslt_fi_674.;
wr_uslt_fi_674.:
      DM(I1, M6) = F0;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x14);                   // -> wr_uslt_loop_671.
      DM(8, I2) = R8;
      JUMP (PC, 0xd);                         // -> wr_uslt_fi_675.
.GLOBAL wr_uslt_else_669.;
wr_uslt_else_669.:
      I1 = -0x6efffc84;
      R0 = -0x80000000;
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
      DM(I1, M6) = F0;
.GLOBAL wr_uslt_fi_675.;
wr_uslt_fi_675.:
.GLOBAL wr_uslt_else_667.;
wr_uslt_else_667.:
      R12 = DM(-9, I5);
      I2 = R12;
      R4 = DM(7, I2);
      R2 = DM(9, I2);
      R6 = R4 - R2;
      R12 = 0x400;
      R6 = PASS R6;
      IF GE JUMP (PC, 0x5);                   // -> wr_uslt_else_676.
      R6 = R12 + R6;
.GLOBAL wr_uslt_else_676.;
wr_uslt_else_676.:
      R9 = DM(10, I2);
      R1 = MAX(R4, R6);
      R12 = 0x3fc;
      R0 = DM(9, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x5);                   // -> wr_uslt_else_677.
      R1 = 0x400;
.GLOBAL wr_uslt_else_677.;
wr_uslt_else_677.:
      COMP(R1, R12);
      IF GT JUMP (PC, 0x5a);                   // -> wr_uslt_else_678.
      R8 = LSHIFT R6 BY 2;
      R8 = R8 + R9;
      I0 = R8;
      R8 = LSHIFT R4 BY 2;
      R8 = R8 + R9;
      I1 = R8;
      I3 = -0x6efffc64;
      R0 = DM(-24, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x1d);                   // -> wr_uslt_else_679.
      R0 = DM(-21, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xc);                   // -> wr_uslt_else_680.
      I12 = 0x8288f3;                        // return address - 1: wr_uslt_ret_681. - 1
      JUMP (PC, 0x151d);                         // -> wr_uslt_sub_k_ply4b1.
.GLOBAL wr_uslt_ret_681.;
wr_uslt_ret_681.:
      JUMP (PC, 0x9);                         // -> wr_uslt_fi_682.
.GLOBAL wr_uslt_else_680.;
wr_uslt_else_680.:
      I12 = 0x8288fc;                        // return address - 1: wr_uslt_ret_683. - 1
      JUMP (PC, 0x16af);                         // -> wr_uslt_sub_k_ply4f1.
.GLOBAL wr_uslt_ret_683.;
wr_uslt_ret_683.:
.GLOBAL wr_uslt_fi_682.;
wr_uslt_fi_682.:
      JUMP (PC, 0x1a);                         // -> wr_uslt_fi_684.
.GLOBAL wr_uslt_else_679.;
wr_uslt_else_679.:
      R0 = DM(-21, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xc);                   // -> wr_uslt_else_685.
      I12 = 0x82890d;                        // return address - 1: wr_uslt_ret_686. - 1
      JUMP (PC, 0x1718);                         // -> wr_uslt_sub_k_ply4b0.
.GLOBAL wr_uslt_ret_686.;
wr_uslt_ret_686.:
      JUMP (PC, 0x9);                         // -> wr_uslt_fi_687.
.GLOBAL wr_uslt_else_685.;
wr_uslt_else_685.:
      I12 = 0x828916;                        // return address - 1: wr_uslt_ret_688. - 1
      JUMP (PC, 0x18d7);                         // -> wr_uslt_sub_k_ply4f0.
.GLOBAL wr_uslt_ret_688.;
wr_uslt_ret_688.:
.GLOBAL wr_uslt_fi_687.;
wr_uslt_fi_687.:
.GLOBAL wr_uslt_fi_684.;
wr_uslt_fi_684.:
      R8 = DM(7, I2);
      R12 = 0x4;
      R8 = R8 + R12;
      R12 = 0x400;
      COMP(R8, R12);
      IF LT JUMP (PC, 0x4);                   // -> wr_uslt_else_689.
      R8 = R8 - R12;
.GLOBAL wr_uslt_else_689.;
wr_uslt_else_689.:
      DM(7, I2) = R8;
      JUMP (PC, 0xd2);                         // -> wr_uslt_fi_690.
.GLOBAL wr_uslt_else_678.;
wr_uslt_else_678.:
      R0 = R0 - R0;                     // 0
      DM(-19, I5) = R0;
      R0 = 0x4;
      DM(13, I5) = R0;
.GLOBAL wr_uslt_loop_691.;
wr_uslt_loop_691.:
      R9 = DM(-19, I5);
      R12 = -0x6efffc64;
      I3 = R12;
      R12 = R9 + R12;
      I4 = R12;
      R0 = DM(-24, I4);
      DM(26, I3) = R0;
      R0 = DM(-8, I4);
      DM(27, I3) = R0;
      R0 = DM(-16, I4);
      DM(28, I3) = R0;
      R12 = DM(-9, I5);
      I2 = R12;
      R4 = DM(7, I2);
      R2 = DM(9, I2);
      R6 = R4 - R2;
      R12 = 0x400;
      R6 = PASS R6;
      IF GE JUMP (PC, 0x5);                   // -> wr_uslt_else_692.
      R6 = R12 + R6;
.GLOBAL wr_uslt_else_692.;
wr_uslt_else_692.:
      R9 = DM(10, I2);
      R0 = DM(9, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x28);                   // -> wr_uslt_else_693.
      R10 = DM(-19, I5);
      R10 = LSHIFT R10 BY -2;
      R12 = 0x20;
      R10 = R10 + R12;
      R12 = DM(-34, I5);
      R10 = R10 - R12;
      R0 = -0x80000000;
      R12 = 0x6;
      COMP(R10, R12);
      IF GE JUMP (PC, 0x12);                   // -> wr_uslt_else_694.
      R12 = R12 - R12;                  // 0
      F1 = FLOAT R10 BY R12;
      R0 = 0x3e2aaaab;                  // 0.1666666716337204
      F1 = F1 * F0;
      R0 = 0x3f800000;                  // 1.0
      F1 = F0 - F1;
      R0 = DM(11, I2);
      F0 = F0 * F1;
.GLOBAL wr_uslt_else_694.;
wr_uslt_else_694.:
      DM(12, I2) = R0;
.GLOBAL wr_uslt_else_693.;
wr_uslt_else_693.:
      R8 = LSHIFT R6 BY 2;
      R8 = R8 + R9;
      I0 = R8;
      R8 = LSHIFT R4 BY 2;
      R8 = R8 + R9;
      I1 = R8;
      I3 = -0x6efffc64;
      R0 = DM(-24, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x1d);                   // -> wr_uslt_else_695.
      R0 = DM(-21, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xc);                   // -> wr_uslt_else_696.
      I12 = 0x8289a7;                        // return address - 1: wr_uslt_ret_697. - 1
      JUMP (PC, 0x18e4);                         // -> wr_uslt_sub_k_ply1b1.
.GLOBAL wr_uslt_ret_697.;
wr_uslt_ret_697.:
      JUMP (PC, 0x9);                         // -> wr_uslt_fi_698.
.GLOBAL wr_uslt_else_696.;
wr_uslt_else_696.:
      I12 = 0x8289b0;                        // return address - 1: wr_uslt_ret_699. - 1
      JUMP (PC, 0x1946);                         // -> wr_uslt_sub_k_ply1f1.
.GLOBAL wr_uslt_ret_699.;
wr_uslt_ret_699.:
.GLOBAL wr_uslt_fi_698.;
wr_uslt_fi_698.:
      JUMP (PC, 0x1a);                         // -> wr_uslt_fi_700.
.GLOBAL wr_uslt_else_695.;
wr_uslt_else_695.:
      R0 = DM(-21, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xc);                   // -> wr_uslt_else_701.
      I12 = 0x8289c1;                        // return address - 1: wr_uslt_ret_702. - 1
      JUMP (PC, 0x1962);                         // -> wr_uslt_sub_k_ply1b0.
.GLOBAL wr_uslt_ret_702.;
wr_uslt_ret_702.:
      JUMP (PC, 0x9);                         // -> wr_uslt_fi_703.
.GLOBAL wr_uslt_else_701.;
wr_uslt_else_701.:
      I12 = 0x8289ca;                        // return address - 1: wr_uslt_ret_704. - 1
      JUMP (PC, 0x19ce);                         // -> wr_uslt_sub_k_ply1f0.
.GLOBAL wr_uslt_ret_704.;
wr_uslt_ret_704.:
.GLOBAL wr_uslt_fi_703.;
wr_uslt_fi_703.:
.GLOBAL wr_uslt_fi_700.;
wr_uslt_fi_700.:
      R8 = DM(7, I2);
      R12 = 0x1;
      R8 = R8 + R12;
      R12 = 0x400;
      COMP(R8, R12);
      IF LT JUMP (PC, 0x4);                   // -> wr_uslt_else_705.
      R8 = R8 - R12;
.GLOBAL wr_uslt_else_705.;
wr_uslt_else_705.:
      DM(7, I2) = R8;
      R9 = DM(-19, I5);
      R12 = -0x6efffc64;
      I3 = R12;
      R12 = R9 + R12;
      I4 = R12;
      R0 = DM(28, I3);
      DM(-16, I4) = R0;
      R9 = DM(-19, I5);
      R12 = 0x4;
      R9 = R9 + R12;
      DM(-19, I5) = R9;
      R0 = DM(13, I5);
      R0 = R0 - 1;
      DM(13, I5) = R0;
      IF NE JUMP (PC, -0xc5);                   // -> wr_uslt_loop_691.
.GLOBAL wr_uslt_fi_690.;
wr_uslt_fi_690.:
      R9 = DM(-9, I5);
      R12 = 0x38;
      R9 = R9 + R12;
      DM(-9, I5) = R9;
      R0 = DM(-32, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP (PC, -0x1c4);                   // -> wr_uslt_vloop_666.
.GLOBAL wr_uslt_else_657.;
wr_uslt_else_657.:
      I2 = -0x6efffc64;
      I3 = -0x6efffe04;
      I12 = 0x828a13;                        // return address - 1: wr_uslt_ret_706. - 1
      JUMP (PC, 0x19c0);                         // -> wr_uslt_sub_k_mix.
.GLOBAL wr_uslt_ret_706.;
wr_uslt_ret_706.:
      I1 = -0x6efffb64;
      I12 = 0x828a1c;                        // return address - 1: wr_uslt_ret_707. - 1
      JUMP (PC, 0x19fa);                         // -> wr_uslt_sub_k_body.
.GLOBAL wr_uslt_ret_707.;
wr_uslt_ret_707.:
      I1 = -0x6efffb3c;
      I12 = 0x828a25;                        // return address - 1: wr_uslt_ret_708. - 1
      JUMP (PC, 0x19f1);                         // -> wr_uslt_sub_k_body.
.GLOBAL wr_uslt_ret_708.;
wr_uslt_ret_708.:
      R12 = DM(-22, I5);
      I0 = R12;
      I1 = -0x6efffc64;
      I2 = -0x6efffb64;
      I12 = 0x828a35;                        // return address - 1: wr_uslt_ret_709. - 1
      JUMP (PC, 0x1a7d);                         // -> wr_uslt_sub_k_tail.
.GLOBAL wr_uslt_ret_709.;
wr_uslt_ret_709.:
      R0 = DM(-26, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x24);                   // -> wr_uslt_else_710.
      R8 = 0x21;
      R9 = DM(-34, I5);
      R8 = R8 - R9;
      R12 = R12 - R12;                  // 0
      F1 = FLOAT R8 BY R12;
      R12 = DM(-22, I5);
      I1 = R12;
      R3 = 0x3d000000;                  // 0.03125
      R4 = 0x3f800000;                  // 1.0
      R8 = 0x4;
.GLOBAL wr_uslt_loop_711.;
wr_uslt_loop_711.:
      F2 = F1 * F3;
      F2 = F4 - F2;
      R0 = DM(0, I1);
      F0 = F0 * F2;
      DM(I1, M6) = F0;
      F1 = F1 + F4;
      R8 = R8 - 1;
      IF NE JUMP (PC, -0xa);                   // -> wr_uslt_loop_711.
.GLOBAL wr_uslt_else_710.;
wr_uslt_else_710.:
      JUMP (PC, 0x18);                         // -> wr_uslt_fi_712.
.GLOBAL wr_uslt_else_495.;
wr_uslt_else_495.:
      R12 = DM(-22, I5);
      I1 = R12;
      R0 = DM(-0x6fffc6e0);
      R1 = 0x3f000000;                  // 0.5
      R8 = 0x4;
.GLOBAL wr_uslt_loop_713.;
wr_uslt_loop_713.:
      F0 = F0 * F1;
      DM(I1, M6) = F0;
      R8 = R8 - 1;
      IF NE JUMP (PC, -0x3);                   // -> wr_uslt_loop_713.
      DM(-0x6fffc6e0) = R0;
.GLOBAL wr_uslt_fi_712.;
wr_uslt_fi_712.:
      R13 = DM(-22, I5);
      R12 = 0x10;
      R13 = R12 + R13;
      DM(-22, I5) = R13;
      R8 = DM(-34, I5);
      R12 = 0x4;
      R8 = R8 - R12;
      DM(-34, I5) = R8;
      R0 = DM(-33, I5);
      R0 = R0 - 1;
      DM(-33, I5) = R0;
      IF NE JUMP (PC, -0xcbd);                   // -> wr_uslt_loop_491.
      R12 = DM(-10, I5);
      I2 = R12;
      R12 = -0x6fffc780;
      I0 = R12;                         // the cold words' window (area 0)
      I1 = -0x6efffb64;
      R0 = DM(-5, I1);
      DM(22, I2) = R0;
      R0 = DM(-4, I1);
      DM(23, I2) = R0;
      R0 = DM(-3, I1);
      DM(24, I2) = R0;
      R0 = DM(-2, I1);
      DM(25, I2) = R0;
      R0 = DM(0, I1);
      DM(72, I2) = R0;
      R0 = DM(1, I1);
      DM(73, I2) = R0;
      R0 = DM(5, I1);
      DM(74, I2) = R0;
      R0 = DM(6, I1);
      DM(75, I2) = R0;
      R0 = DM(10, I1);
      DM(76, I2) = R0;
      R0 = DM(11, I1);
      DM(77, I2) = R0;
      R0 = DM(15, I1);
      DM(78, I2) = R0;
      R0 = DM(16, I1);
      DM(79, I2) = R0;
      R0 = DM(-8, I5);
      DM(14, I2) = R0;
      R0 = DM(-6, I5);
      DM(17, I2) = R0;
      R0 = DM(10, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x12);                   // -> wr_uslt_else_714.
      I1 = -0x6efffec4;
      R0 = DM(14, I1);
      DM(39, I2) = R0;
      R0 = DM(15, I1);
      DM(38, I2) = R0;
      R0 = DM(0, I1);
      DM(5, I2) = R0;
.GLOBAL wr_uslt_else_714.;
wr_uslt_else_714.:
      R0 = DM(10, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0xa);                   // -> wr_uslt_else_715.
      I1 = -0x6efffec4;
      R0 = DM(14, I1);
      DM(54, I2) = R0;
.GLOBAL wr_uslt_else_715.;
wr_uslt_else_715.:
      R0 = DM(12, I5);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x50);                   // -> wr_uslt_else_716.
      R0 = DM(-7, I5);
      DM(15, I2) = R0;
      R0 = DM(-4, I5);
      DM(18, I2) = R0;
      R0 = DM(-3, I5);
      DM(51, I2) = R0;
      I1 = -0x6efffe04;
      R0 = DM(24, I1);
      DM(19, I2) = R0;
      R0 = DM(27, I1);
      DM(49, I2) = R0;
      R0 = DM(28, I1);
      DM(50, I2) = R0;
      I1 = -0x6efffae4;
      R0 = DM(0, I1);
      DM(4, I2) = R0;
      R0 = DM(4, I1);
      DM(20, I2) = R0;
      R0 = DM(13, I1);
      DM(21, I2) = R0;
      R0 = DM(14, I1);
      DM(41, I2) = R0;
      R0 = DM(15, I1);
      DM(42, I2) = R0;
      R0 = DM(16, I1);
      DM(43, I2) = R0;
      R0 = DM(17, I1);
      DM(44, I2) = R0;
      R0 = DM(18, I1);
      DM(45, I2) = R0;
      R0 = DM(19, I1);
      DM(46, I2) = R0;
      R0 = DM(20, I1);
      DM(47, I2) = R0;
      R0 = DM(21, I1);
      DM(48, I2) = R0;
      JUMP (PC, 0xdb);                         // -> wr_uslt_fi_717.
.GLOBAL wr_uslt_else_716.;
wr_uslt_else_716.:
      R0 = DM(12, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x59);                   // -> wr_uslt_else_718.
      I1 = -0x6efffd64;
      R0 = DM(-8, I1);
      DM(4, I2) = R0;
      R0 = DM(2, I1);
      DM(20, I2) = R0;
      R0 = DM(7, I1);
      DM(34, I2) = R0;
      R0 = DM(26, I1);
      DM(21, I2) = R0;
      R0 = DM(-32, I1);
      DM(80, I2) = R0;
      R0 = DM(-28, I1);
      DM(82, I2) = R0;
      R0 = DM(-24, I1);
      DM(84, I2) = R0;
      R0 = DM(-20, I1);
      DM(86, I2) = R0;
      R0 = DM(-16, I1);
      DM(88, I2) = R0;
      R0 = DM(-12, I1);
      DM(90, I2) = R0;
      R0 = DM(-31, I1);
      DM(81, I2) = R0;
      R0 = DM(-27, I1);
      DM(83, I2) = R0;
      R0 = DM(-23, I1);
      DM(85, I2) = R0;
      R0 = DM(-19, I1);
      DM(87, I2) = R0;
      R0 = DM(-15, I1);
      DM(89, I2) = R0;
      R0 = DM(-11, I1);
      DM(91, I2) = R0;
      R0 = DM(-3, I5);
      DM(54, I2) = R0;
      JUMP (PC, 0x7d);                         // -> wr_uslt_fi_719.
.GLOBAL wr_uslt_else_718.;
wr_uslt_else_718.:
      I1 = -0x6efffd64;
      R0 = DM(-32, I1);
      DM(29, I2) = R0;
      R0 = DM(-23, I1);
      DM(26, I2) = R0;
      R0 = DM(-22, I1);
      DM(27, I2) = R0;
      R0 = DM(-21, I1);
      DM(30, I2) = R0;
      R0 = DM(-31, I1);
      DM(124, I2) = R0;
      R0 = DM(-30, I1);
      DM(125, I2) = R0;
      R0 = DM(-29, I1);
      DM(126, I2) = R0;
      R0 = DM(-28, I1);
      DM(127, I2) = R0;
      R0 = DM(-27, I1);
      DM(128, I2) = R0;
      R0 = DM(-26, I1);
      DM(129, I2) = R0;
      R0 = DM(-25, I1);
      DM(130, I2) = R0;
      R0 = DM(-24, I1);
      DM(131, I2) = R0;
      R0 = DM(12, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x24);                   // -> wr_uslt_else_720.
      I1 = -0x6efffd64;
      R0 = DM(-19, I1);
      DM(31, I2) = R0;
      R0 = DM(-18, I1);
      DM(32, I2) = R0;
      R0 = DM(-17, I1);
      DM(28, I2) = R0;
      I1 = -0x6efffae4;
      R0 = DM(0, I1);
      DM(4, I2) = R0;
      R0 = DM(4, I1);
      DM(20, I2) = R0;
      R0 = DM(13, I1);
      DM(21, I2) = R0;
      JUMP (PC, 0x19);                         // -> wr_uslt_fi_721.
.GLOBAL wr_uslt_else_720.;
wr_uslt_else_720.:
      I1 = -0x6efffd64;
      R0 = DM(-19, I1);
      DM(21, I2) = R0;
      I1 = -0x6efffae4;
      R0 = DM(0, I1);
      DM(4, I2) = R0;
      R0 = DM(4, I1);
      DM(20, I2) = R0;
      R0 = DM(8, I5);
      DM(34, I2) = R0;
.GLOBAL wr_uslt_fi_721.;
wr_uslt_fi_721.:
.GLOBAL wr_uslt_fi_719.;
wr_uslt_fi_719.:
.GLOBAL wr_uslt_fi_717.;
wr_uslt_fi_717.:
      R0 = DM(-23, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x3c);                   // -> wr_uslt_else_722.
      DM(-32, I5) = R0;
      R11 = -0x6efffa24;
      R10 = DM(-16, I5);
.GLOBAL wr_uslt_vloop_723.;
wr_uslt_vloop_723.:
      I3 = R11;
      I4 = R10;
      R0 = DM(2, I3);
      DM(132, I4) = R0;
      R0 = DM(3, I3);
      DM(140, I4) = R0;
      R0 = DM(4, I3);
      DM(156, I4) = R0;
      R0 = DM(5, I3);
      DM(164, I4) = R0;
      R0 = DM(7, I3);
      DM(212, I4) = R0;
      R0 = DM(8, I3);
      DM(204, I4) = R0;
      R12 = 0x38;
      R11 = R11 + R12;
      R12 = 0x4;
      R10 = R10 + R12;
      R0 = DM(-32, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-32, I5) = R0;
      IF NE JUMP (PC, -0x2f);                   // -> wr_uslt_vloop_723.
.GLOBAL wr_uslt_else_722.;
wr_uslt_else_722.:
      R0 = DM(-29, I5);
      R0 = PASS R0;
      IF EQ JUMP (PC, 0x21);                   // -> wr_uslt_else_724.
      R8 = DM(220, I2);
      R12 = 0x1;
      R8 = R12 + R8;
      DM(220, I2) = R8;
      R0 = DM(220, I2);
      R1 = 0x40000000;
      COMP(R0, R1);
      IF LT JUMP (PC, 0xa);                   // -> wr_uslt_else_725.
      R0 = 0x1;
      DM(6, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(8, I2) = R0;
.GLOBAL wr_uslt_else_725.;
wr_uslt_else_725.:
      JUMP (PC, 0x7);                         // -> wr_uslt_fi_726.
.GLOBAL wr_uslt_else_724.;
wr_uslt_else_724.:
      R0 = R0 - R0;                     // 0
      DM(220, I2) = R0;
.GLOBAL wr_uslt_fi_726.;
wr_uslt_fi_726.:
      R0 = DM(230, I5);
      R1 = 0x7f800000;
      R2 = R0 AND R1;
      COMP(R2, R1);
      IF NE JUMP (PC, 0x71);                   // -> wr_uslt_else_727.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_uslt_loop_728.;
wr_uslt_loop_728.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x2);                   // -> wr_uslt_loop_728.
      R0 = DM(222, I2);
      DM(0x26fe94) = R0;
      R12 = DM(-16, I5);
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0xdd;
.GLOBAL wr_uslt_loop_729.;
wr_uslt_loop_729.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP (PC, -0x2);                   // -> wr_uslt_loop_729.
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
      IF EQ JUMP (PC, 0x7);                   // -> wr_uslt_else_730.
      R0 = 0x3000;
      DM(8, I2) = R0;
.GLOBAL wr_uslt_else_730.;
wr_uslt_else_730.:
      R0 = R0 - R0;                     // 0
      DM(8, I2) = R0;
      DM(222, I2) = R0;
.GLOBAL wr_uslt_else_727.;
wr_uslt_else_727.:
      R0 = DM(13, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x10);                   // -> wr_uslt_else_731.
      R0 = DM(25, I2);
      R1 = 0x38d1b717;                  // 9.999999747378752e-05
      COMP(F0, F1);
      IF GE JUMP (PC, 0x7);                   // -> wr_uslt_else_732.
      R0 = 0x1;
      DM(6, I2) = R0;
.GLOBAL wr_uslt_else_732.;
wr_uslt_else_732.:
.GLOBAL wr_uslt_else_731.;
wr_uslt_else_731.:
      I12 = DM(-63, I5);
      JUMP (M14, I12);
.GLOBAL wr_uslt_rt_s_wand1_1.;
wr_uslt_rt_s_wand1_1.:
      DM(-62, I5) = I12;                // the return address, in its own word
      R0 = DM(117, I5);
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 * F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = MIN(F1, F0);
      DM(-0x6fffc788) = R0;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x828d3c;                        // return address - 1: wr_uslt_ret_733. - 1
      JUMP (PC, 0x271);                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_733.;
wr_uslt_ret_733.:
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
      R1 = DM(117, I5);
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
      IF GT JUMP (PC, 0x9);                   // -> wr_uslt_else_734.
      R0 = R0 - R0;                     // 0.0
      DM(-24, I0) = R0;
      JUMP (PC, 0x65);                         // -> wr_uslt_fi_735.
.GLOBAL wr_uslt_else_734.;
wr_uslt_else_734.:
      R0 = DM(-28, I0);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP (PC, 0xb);                   // -> wr_uslt_else_736.
      R0 = 0x3f800000;                  // 1.0
      DM(-24, I0) = R0;
      JUMP (PC, 0x54);                         // -> wr_uslt_fi_737.
.GLOBAL wr_uslt_else_736.;
wr_uslt_else_736.:
      R0 = DM(69, I2);
      R0 = PASS R0;
      IF NE JUMP (PC, 0x19);                   // -> wr_uslt_else_738.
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
      JUMP (PC, 0x37);                         // -> wr_uslt_fi_739.
.GLOBAL wr_uslt_else_738.;
wr_uslt_else_738.:
      R0 = DM(69, I2);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP (PC, 0x2a);                   // -> wr_uslt_else_740.
      R0 = DM(-28, I0);
      DM(-18, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP (PC, 0x9);                   // -> wr_uslt_else_741.
      R0 = R0 - R0;                     // 0.0
      DM(-24, I0) = R0;
      JUMP (PC, 0x18);                         // -> wr_uslt_fi_742.
.GLOBAL wr_uslt_else_741.;
wr_uslt_else_741.:
      R0 = DM(-18, I5);
      I12 = 0x828dc4;                        // return address - 1: wr_uslt_ret_743. - 1
      JUMP (PC, 0x20c);                         // -> wr_uslt_sub_s_log2.
.GLOBAL wr_uslt_ret_743.;
wr_uslt_ret_743.:
      R1 = 0x40200000;                  // 2.5
      F0 = F1 * F0;
      I12 = 0x828dcf;                        // return address - 1: wr_uslt_ret_744. - 1
      JUMP (PC, 0x19b);                         // -> wr_uslt_sub_exp2.
.GLOBAL wr_uslt_ret_744.;
wr_uslt_ret_744.:
      DM(-24, I0) = R0;
.GLOBAL wr_uslt_fi_742.;
wr_uslt_fi_742.:
      JUMP (PC, 0x7);                         // -> wr_uslt_fi_745.
.GLOBAL wr_uslt_else_740.;
wr_uslt_else_740.:
      R0 = DM(-28, I0);
      DM(-24, I0) = R0;
.GLOBAL wr_uslt_fi_745.;
wr_uslt_fi_745.:
.GLOBAL wr_uslt_fi_739.;
wr_uslt_fi_739.:
.GLOBAL wr_uslt_fi_737.;
wr_uslt_fi_737.:
.GLOBAL wr_uslt_fi_735.;
wr_uslt_fi_735.:
      I12 = DM(-61, I5);
      JUMP (M14, I12);
.GLOBAL wr_uslt_rt_s_wand2_1.;
wr_uslt_rt_s_wand2_1.:
      DM(-60, I5) = I12;                // the return address, in its own word
      R0 = DM(117, I5);
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 * F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = MIN(F1, F0);
      DM(-0x6fffc788) = R0;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x828df8;                        // return address - 1: wr_uslt_ret_746. - 1
      JUMP (PC, 0x248);                         // -> wr_uslt_sub_sb2.
.GLOBAL wr_uslt_ret_746.;
wr_uslt_ret_746.:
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
      R1 = DM(117, I5);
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
      R0 = DM(117, I5);
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 * F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = MIN(F1, F0);
      DM(-0x6fffc788) = R0;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x828e3f;                        // return address - 1: wr_uslt_ret_747. - 1
      JUMP (PC, 0x16e);                         // -> wr_uslt_sub_sb1.
.GLOBAL wr_uslt_ret_747.;
wr_uslt_ret_747.:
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
      R1 = DM(117, I5);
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
.GLOBAL wr_uslt_rt_s_cloud.;
wr_uslt_rt_s_cloud.:
      DM(-58, I5) = I12;                // the return address, in its own word
      R14 = LSHIFT R8 BY 13;
      R8 = R8 XOR R14;
      R14 = LSHIFT R8 BY -17;
      R8 = R8 XOR R14;
      R14 = LSHIFT R8 BY 5;
      R8 = R8 XOR R14;
      R14 = -0x1f;
      F0 = FLOAT R8 BY R14;
      R12 = 0x3f000000;                 // 0.5
      F0 = F0 * F12;
      F0 = F0 + F12;
      R1 = DM(29, I5);
      R12 = 0x7fffffff;
      R2 = R5 AND R12;
      R3 = DM(18, I5);
      F2 = F2 * F3;
      R3 = DM(19, I5);
      F2 = F2 + F3;
      R3 = DM(20, I5);
      F2 = F2 * F3;
      COMP(F0, F2);
      IF GE JUMP (PC, 0xa);                   // -> wr_uslt_else_748.
      R3 = DM(21, I5);
      F1 = F1 + F3;
      R3 = DM(22, I5);
      F1 = MIN(F1, F3);
.GLOBAL wr_uslt_else_748.;
wr_uslt_else_748.:
      R3 = DM(23, I5);
      F1 = F1 * F3;
      DM(29, I5) = R1;
      R0 = DM(30, I5);
      F4 = F4 - F0;
      R3 = DM(24, I5);
      F4 = F4 * F3;
      F0 = F0 + F4;
      DM(30, I5) = R0;
      F0 = F0 * F1;
      R3 = DM(25, I5);
      F0 = F0 * F3;
      R3 = DM(26, I5);
      F0 = F0 * F3;
      R3 = DM(27, I5);
      F0 = F0 * F3;
      R3 = DM(28, I5);
      F0 = F0 * F3;
      DM(119, I1) = R0;
      I12 = DM(-58, I5);
      JUMP (M14, I12);
.GLOBAL wr_uslt_rt_s_bubs.;
wr_uslt_rt_s_bubs.:
      DM(-57, I5) = I12;                // the return address, in its own word
      R0 = R0 - R0;                     // 0
      DM(14, I5) = R0;
      I12 = 0x828ec9;                        // return address - 1: wr_uslt_rret_749. - 1
      JUMP (PC, 0x25);                         // -> wr_uslt_rt_s_bub.
.GLOBAL wr_uslt_rret_749.;
wr_uslt_rret_749.:
      R0 = 0x1;
      DM(14, I5) = R0;
      I12 = 0x828ed3;                        // return address - 1: wr_uslt_rret_750. - 1
      JUMP (PC, 0x1b);                         // -> wr_uslt_rt_s_bub.
.GLOBAL wr_uslt_rret_750.;
wr_uslt_rret_750.:
      R0 = 0x2;
      DM(14, I5) = R0;
      I12 = 0x828edd;                        // return address - 1: wr_uslt_rret_751. - 1
      JUMP (PC, 0x11);                         // -> wr_uslt_rt_s_bub.
.GLOBAL wr_uslt_rret_751.;
wr_uslt_rret_751.:
      R0 = 0x3;
      DM(14, I5) = R0;
      I12 = 0x828ee7;                        // return address - 1: wr_uslt_rret_752. - 1
      JUMP (PC, 0x7);                         // -> wr_uslt_rt_s_bub.
.GLOBAL wr_uslt_rret_752.;
wr_uslt_rret_752.:
      I12 = DM(-57, I5);
      JUMP (M14, I12);
.GLOBAL wr_uslt_rt_s_bub.;
wr_uslt_rt_s_bub.:
      DM(-56, I5) = I12;                // the return address, in its own word
      R9 = DM(-3, I5);
      R8 = LSHIFT R9 BY 2;
      DM(-19, I5) = R8;
      R8 = DM(-4, I5);
      R8 = R8 - R9;
      R8 = PASS R8;
      IF LE JUMP (PC, 0x53);                   // -> wr_uslt_else_753.
      DM(13, I5) = R8;
      R9 = DM(14, I5);
      R9 = LSHIFT R9 BY 2;
      R12 = DM(-10, I5);
      R9 = R9 + R12;
      R12 = 0x170;
      R9 = R9 + R12;
      I1 = R9;
      R0 = DM(4, I1);
      R1 = 0x38d1b717;                  // 9.999999747378752e-05
      COMP(F0, F1);
      IF LE JUMP (PC, 0x3b);                   // -> wr_uslt_else_754.
.GLOBAL wr_uslt_down_755.;
wr_uslt_down_755.:
      R9 = DM(14, I5);
      R9 = LSHIFT R9 BY 2;
      R12 = DM(-10, I5);
      R9 = R9 + R12;
      R12 = 0x170;
      R9 = R9 + R12;
      I1 = R9;
      R0 = DM(4, I1);
      R1 = 0x38d1b717;                  // 9.999999747378752e-05
      COMP(F0, F1);
      IF LE JUMP (PC, 0x14);                   // -> wr_uslt_else_756.
      R9 = DM(-19, I5);
      R12 = -0x6efffe04;
      R9 = R9 + R12;
      I0 = R9;
      I2 = -0x6efffa64;
      I12 = 0x828f3a;                        // return address - 1: wr_uslt_ret_757. - 1
      JUMP (PC, 0x17be);                         // -> wr_uslt_sub_k_bub1.
.GLOBAL wr_uslt_ret_757.;
wr_uslt_ret_757.:
.GLOBAL wr_uslt_else_756.;
wr_uslt_else_756.:
      R9 = DM(-19, I5);
      R12 = 0x4;
      R9 = R9 + R12;
      DM(-19, I5) = R9;
      R0 = DM(13, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(13, I5) = R0;
      IF NE JUMP (PC, -0x35);                   // -> wr_uslt_down_755.
.GLOBAL wr_uslt_else_754.;
wr_uslt_else_754.:
.GLOBAL wr_uslt_else_753.;
wr_uslt_else_753.:
      I12 = DM(-56, I5);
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
      IF EQ JUMP (PC, 0x6);                   // -> wr_uslt_else_758.
      R0 = LSHIFT R0 BY -16;
.GLOBAL wr_uslt_else_758.;
wr_uslt_else_758.:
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
      IF GE JUMP (PC, 0xa);                   // -> wr_uslt_else_759.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_uslt_else_759.;
wr_uslt_else_759.:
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
      IF GT JUMP (PC, 0x9);                   // -> wr_uslt_else_760.
      R15 = -0x3d040000;                // -126.0
      JUMP (PC, 0x62);                         // -> wr_uslt_fi_761.
.GLOBAL wr_uslt_else_760.;
wr_uslt_else_760.:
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
.GLOBAL wr_uslt_fi_761.;
wr_uslt_fi_761.:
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
      IF GE JUMP (PC, 0x7);                   // -> wr_uslt_else_762.
      R12 = 0x3f800000;                 // 1.0
      F13 = F13 - F12;
.GLOBAL wr_uslt_else_762.;
wr_uslt_else_762.:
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
      IF LE JUMP (PC, 0xb);                   // -> wr_uslt_else_763.
      R12 = 0x3f000000;                 // 0.5
      F15 = F12 - F15;
      JUMP (PC, 0xf);                         // -> wr_uslt_fi_764.
.GLOBAL wr_uslt_else_763.;
wr_uslt_else_763.:
      R12 = -0x41800000;                // -0.25
      COMP(F15, F12);
      IF GE JUMP (PC, 0x8);                   // -> wr_uslt_else_765.
      R12 = -0x41000000;                // -0.5
      F15 = F12 - F15;
.GLOBAL wr_uslt_else_765.;
wr_uslt_else_765.:
.GLOBAL wr_uslt_fi_764.;
wr_uslt_fi_764.:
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
.GLOBAL wr_uslt_sub_k_sine.;
wr_uslt_sub_k_sine.:
      R4 = DM(0, I2);
      R1 = DM(3, I2);
      F3 = F1 * F4, F6 = DM(5, I2);
      R7 = DM(1, I2);
      F10 = F3 * F7, F11 = DM(6, I2);
      F12 = F10 * F6, F0 = DM(7, I2);
      F8 = F12 + F11, F5 = DM(8, I2);
      R15 = TRUNC F8, F8 = DM(15, I2);
      R3 = R3 - R3;                     // 0
      F2 = FLOAT R15 BY R3, F9 = DM(9, I2);
      F13 = F2 * F0, F14 = DM(14, I2);
      F15 = F2 * F5, F10 = F10 - F13, F13 = DM(13, I2);
      F2 = F10 - F15, F15 = DM(12, I2);
      F12 = F2 * F6;
      F10 = F8 - F12;
      F2 = F11 - F12, F4 = DM(11, I2);
      F12 = MIN(F12, F2);
      F2 = MAX(F12, F10);
      F2 = F2 * F9;
      F10 = F2 * F2;
      F12 = F14 * F10;
      F12 = F12 + F13;
      F12 = F12 * F10, F13 = DM(10, I2);
      F12 = F12 + F15;
      F12 = F12 * F10;
      F12 = F12 + F4;
      F12 = F12 * F10, F4 = DM(2, I2);
      F12 = F12 + F13;
      F10 = F2 * F10;
      F12 = F10 * F12, F10 = DM(0, I2);
      F2 = F2 + F12, F12 = DM(4, I2);
      F10 = F2 * F4, F2 = F10 + F12;
      F12 = F1 * F2, DM(0, I1) = F10;
      F10 = F12 * F7;
      F12 = F10 * F6;
      F12 = F12 + F11;
      R12 = TRUNC F12, F4 = DM(13, I2);
      F12 = FLOAT R12 BY R3;
      F13 = F12 * F5;
      F12 = F12 * F0;
      F10 = F10 - F12;
      F12 = F10 - F13;
      F13 = F12 * F6;
      F12 = F11 - F13, F10 = DM(11, I2);
      F0 = F8 - F13;
      F12 = MIN(F13, F12), F13 = DM(10, I2);
      F0 = MAX(F12, F0), F12 = DM(7, I2);
      F0 = F0 * F9;
      F9 = F0 * F0;
      F8 = F14 * F9;
      F8 = F8 + F4;
      F8 = F8 * F9;
      F8 = F8 + F15;
      F8 = F8 * F9;
      F8 = F8 + F10;
      F8 = F8 * F9, F15 = DM(2, I2);
      F8 = F8 + F13;
      F9 = F0 * F9, F13 = DM(15, I2);
      F8 = F9 * F8;
      F0 = F0 + F8;
      F0 = F15 * F0, F8 = DM(4, I2);
      F9 = F2 + F8, DM(1, I1) = F0;
      F2 = F1 * F9, F0 = DM(9, I2);
      F2 = F2 * F7;
      F15 = F2 * F6;
      F15 = F15 + F11;
      R15 = TRUNC F15;
      F15 = FLOAT R15 BY R3;
      F8 = F15 * F5;
      F15 = F15 * F12;
      F2 = F2 - F15;
      F2 = F2 - F8;
      F15 = F2 * F6, F8 = DM(12, I2);
      F2 = F11 - F15;
      F5 = F13 - F15;
      F2 = MIN(F15, F2), F15 = DM(8, I2);
      F5 = MAX(F2, F5), F2 = DM(10, I2);
      F5 = F5 * F0;
      F0 = F5 * F5;
      F13 = F14 * F0;
      F13 = F13 + F4;
      F13 = F13 * F0;
      F13 = F0 * F5, F4 = F8 + F13, F14 = DM(4, I2);
      F14 = F0 * F4, F4 = F9 + F14;
      F1 = F1 * F4, F4 = F10 + F14, F9 = DM(15, I2);
      F1 = F1 * F7, F7 = DM(9, I2);
      F14 = F1 * F6, F10 = DM(2, I2);
      F14 = F0 * F4, F0 = F11 + F14;
      R0 = TRUNC F0;
      F3 = FLOAT R0 BY R3, F0 = DM(14, I2);
      F12 = F3 * F12;
      F15 = F3 * F15, F4 = DM(13, I2);
      F3 = F14 + F2;
      F12 = F1 - F12;
      F1 = F12 - F15, F12 = DM(11, I2);
      F14 = F1 * F6;
      F15 = F13 * F3;
      F5 = F5 + F15;
      F15 = F9 - F14;
      F1 = F10 * F5;
      F13 = F11 - F14, DM(2, I1) = F1;
      F9 = MIN(F14, F13);
      F1 = MAX(F9, F15);
      F6 = F1 * F7;
      F5 = F6 * F6;
      F13 = F0 * F5;
      F3 = F13 + F4;
      F14 = F3 * F5;
      F3 = F14 + F8;
      F9 = F3 * F5;
      F0 = F9 + F12;
      F4 = F6 * F5;
      F11 = F0 * F5;
      F1 = F11 + F2;
      F15 = F4 * F1;
      F2 = F6 + F15;
      F11 = F10 * F2;
      DM(3, I1) = R11;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_grain.;
wr_uslt_sub_k_grain.:
      R2 = DM(-8, I3);
      R3 = LSHIFT R2 BY 13;
      R13 = R2 XOR R3, F2 = DM(-7, I3);
      R12 = LSHIFT R13 BY -17;
      R12 = R13 XOR R12, F8 = DM(2, I3);
      R13 = LSHIFT R12 BY 5;
      R14 = R12 XOR R13, F3 = DM(8, I1);
      R0 = LSHIFT R14 BY 13;
      R5 = R14 XOR R0, F0 = DM(7, I3);
      F7 = FLOAT R14 BY R2, F4 = DM(13, I3);
      F1 = F3 * F7, F6 = ABS F8, F10 = DM(-3, I3);
      R13 = LSHIFT R5 BY -17;
      R5 = R5 XOR R13, F3 = DM(31, I3);
      R15 = LSHIFT R5 BY 5;
      F4 = F1 * F4, F13 = DM(0, I1);
      F1 = F0 * F10, F10 = DM(-5, I3);
      F9 = F4 * F3, F11 = DM(-4, I3);
      R4 = R5 XOR R15, F3 = DM(3, I3);
      F14 = F6 * F10, F6 = DM(-2, I3);
      F15 = F1 * F6, F14 = F11 + F14, F5 = DM(-6, I3);
      F3 = F3 - F8, F6 = DM(4, I3);
      F12 = F3 * F6, F3 = F9 + F13, F6 = DM(1, I3);
      F10 = F3 * F6, F3 = F8 + F12, F9 = DM(0, I3);
      F2 = FLOAT R4 BY R2, F6 = DM(6, I3);
      F13 = F2 * F5, F1 = DM(-1, I3);
      F12 = F14 + F15, F2 = DM(5, I3);
      F8 = F13 + F5, DM(-8, I1) = F3;
      F15 = F9 + F10, DM(-8, I3) = F4;
      F4 = F0 * F6, DM(9, I3) = F8;
      F9 = F1 * F12, DM(7, I3) = F4;
      F1 = F7 * F2, DM(8, I1) = F4;
      DM(0, I4) = R7;
      DM(8, I4) = R1;
      DM(11, I3) = R10;
      DM(2, I3) = R3;
      DM(8, I3) = R0;
      DM(0, I1) = R15;
      DM(10, I3) = R9;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_hits.;
wr_uslt_sub_k_hits.:
      R14 = DM(-8, I3);
      R5 = LSHIFT R14 BY 13;
      R1 = R14 XOR R5, F5 = DM(-7, I3);
      R9 = LSHIFT R1 BY -17;
      R1 = R1 XOR R9, F15 = DM(-6, I3);
      R4 = LSHIFT R1 BY 5;
      R4 = R1 XOR R4;
      R11 = LSHIFT R4 BY 13;
      R0 = R4 XOR R11;
      R7 = LSHIFT R0 BY -17;
      R7 = R0 XOR R7, F2 = DM(12, I3);
      R14 = LSHIFT R7 BY 5;
      R10 = R7 XOR R14;
      R8 = LSHIFT R10 BY 13;
      R11 = R10 XOR R8;
      R9 = LSHIFT R11 BY -17;
      R1 = R11 XOR R9, F13 = DM(13, I3);
      R9 = LSHIFT R1 BY 5;
      R1 = R1 XOR R9;
      R3 = LSHIFT R1 BY 13;
      R6 = R1 XOR R3;
      R0 = LSHIFT R6 BY -17;
      R12 = R6 XOR R0, F6 = DM(0, I1);
      R7 = LSHIFT R12 BY 5;
      R9 = R12 XOR R7;
      R0 = LSHIFT R9 BY 13;
      R7 = R9 XOR R0;
      R8 = LSHIFT R7 BY -17;
      R8 = R7 XOR R8, F0 = DM(19, I3);
      R14 = LSHIFT R8 BY 5;
      R11 = R8 XOR R14, F7 = DM(17, I3);
      R8 = LSHIFT R11 BY 13;
      R12 = R11 XOR R8, F3 = DM(18, I3);
      R8 = LSHIFT R12 BY -17;
      R12 = R12 XOR R8, F14 = DM(16, I3);
      R8 = LSHIFT R12 BY 5;
      R8 = R12 XOR R8, F12 = DM(15, I3);
      F12 = FLOAT R9 BY R5;
      F14 = FLOAT R8 BY R5;
      F3 = FLOAT R1 BY R5;
      F7 = FLOAT R10 BY R5;
      F0 = FLOAT R11 BY R5;
      F7 = F7 * F15;
      F12 = F12 * F15, DM(20, I2) = F9;
      F9 = F3 * F15, DM(-8, I3) = F8;
      F3 = FLOAT R4 BY R5, F4 = DM(19, I3);
      F8 = F14 * F15, F5 = DM(17, I3);
      F14 = F12 + F15, DM(4, I2) = F10;
      F10 = F0 * F15, DM(28, I2) = F11;
      F11 = F3 * F15, DM(12, I2) = F1;
      F7 = F7 + F15, F0 = DM(18, I3);
      F8 = F2 * F7, F7 = F8 + F15, F1 = DM(16, I3);
      F9 = F2 * F7, F7 = F9 + F15, F3 = DM(15, I3);
      F10 = F2 * F7, F7 = F10 + F15, F12 = DM(22, I3);
      F11 = F2 * F7, F7 = F11 + F15, F15 = DM(25, I3);
      F8 = F2 * F7, F7 = F8 + F13;
      F2 = F14 * F2, F14 = DM(23, I3);
      F2 = F13 + F2;
      F2 = F2 * F6, F9 = F9 + F13;
      F5 = F2 * F5, F2 = F11 + F13, F11 = DM(24, I3);
      F10 = F2 * F6, F2 = F10 + F13;
      F8 = F2 * F6, F2 = F8 + F13, F13 = DM(21, I3);
      F9 = F6 * F9;
      F7 = F6 * F7;
      F4 = F9 * F4, F9 = DM(20, I3);
      F2 = F6 * F2;
      F0 = F10 * F0;
      F6 = F8 * F1;
      F7 = F7 * F3;
      F10 = F6 * F12;
      F8 = F4 * F15, DM(0, I2) = F10;
      F1 = F5 * F14, DM(24, I2) = F8;
      F4 = F0 * F11, DM(8, I2) = F1;
      F13 = F7 * F13, DM(16, I2) = F4;
      F5 = F2 * F9, DM(24, I1) = F13;
      DM(16, I1) = R5;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_modes.;
wr_uslt_sub_k_modes.:
      R1 = DM(0, I1);
      R4 = DM(1, I1);
      R6 = DM(3, I1);
      F14 = F6 * F1, F7 = DM(2, I1);
      F11 = F7 * F4, F5 = DM(4, I1);
      F9 = F1 * F7, F3 = F11 + F14, F0 = DM(6, I1);
      F15 = F6 * F4, F4 = DM(5, I1);
      F9 = F0 * F4, F15 = F9 - F15, F8 = DM(-16, I3);
      F8 = F8 + F3, F2 = DM(7, I1);
      F14 = F2 * F5, F11 = DM(0, I2);
      F13 = F2 * F4, F4 = F9 + F14, F10 = DM(8, I2);
      F11 = F0 * F5, F1 = F11 + F15, F9 = DM(-15, I3);
      F13 = F3 * F7, F15 = F11 - F13;
      F11 = F1 * F6, F5 = F10 + F15;
      F15 = F2 * F5, F12 = F11 + F13;
      F9 = F0 * F4, F13 = F9 + F12, F10 = DM(9, I2);
      F9 = F1 * F7, F11 = F9 + F15, F14 = DM(1, I2);
      F15 = F3 * F6, F13 = F11 + F13;
      F15 = F2 * F4, F9 = F9 - F15, DM(-15, I3) = F13;
      F9 = F0 * F5, F1 = F9 + F14, F13 = DM(-14, I3);
      F15 = F1 * F6, F14 = F9 - F15;
      F9 = F1 * F7, F5 = F10 + F14;
      F8 = F8 + F4;
      F10 = F7 * F12, DM(-16, I3) = F8;
      F8 = F2 * F5, F1 = F10 + F15, F10 = DM(10, I2);
      F14 = F0 * F11, F15 = DM(2, I2);
      F8 = F0 * F5, F5 = F8 + F14;
      F14 = F2 * F11;
      F8 = F1 * F7, F14 = F8 - F14;
      F10 = F0 * F5, F4 = F10 + F14;
      F12 = F6 * F12, F14 = DM(-13, I3);
      F11 = F0 * F4, F9 = F9 - F12;
      F15 = F2 * F4, F0 = F9 + F15;
      F12 = F0 * F6, F10 = F10 + F15, F15 = DM(11, I2);
      F12 = F2 * F5, F8 = F8 + F12, F9 = DM(3, I2);
      F14 = F1 * F6, F6 = F8 + F14;
      F11 = F0 * F7, F3 = F11 - F12, DM(5, I1) = F10;
      F12 = F13 + F1, DM(1, I1) = F8;
      F12 = F12 + F5;
      F13 = F11 - F14, DM(-14, I3) = F12;
      F8 = F6 + F10;
      F6 = F13 + F9, DM(-13, I3) = F8;
      F1 = F3 + F15, DM(0, I1) = F6;
      DM(4, I1) = R1;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_grit1.;
wr_uslt_sub_k_grit1.:
      R12 = DM(26, I3);
      R7 = DM(0, I4);
      R0 = DM(-32, I2);
      F1 = F0 - F12, F4 = DM(-24, I1);
      F9 = F1 * F7, F8 = DM(27, I3);
      F7 = F0 * F4, F12 = F9 + F12, F2 = DM(-6, I3);
      F3 = F0 - F12, F4 = DM(-16, I2);
      F1 = F2 * F4, F2 = ABS F8, F4 = DM(-16, I1);
      F5 = F12 * F2, F2 = DM(0, I2);
      F4 = F0 * F4, F6 = DM(28, I3);
      F14 = F1 * F6, F6 = DM(9, I0);
      F10 = F3 * F6, F1 = DM(30, I3);
      F12 = F1 * F5, F6 = F10 + F12, F1 = DM(29, I3);
      F10 = F7 * F1, F9 = DM(-32, I1);
      F3 = F2 * F6, F11 = F10 + F14, F0 = DM(10, I0);
      F1 = F3 * F0, F5 = DM(11, I0);
      F1 = F1 * F5, DM(26, I3) = F6;
      R3 = DM(3, I4);
      F2 = F4 * F3, DM(27, I3) = F9;
      R15 = DM(2, I4);
      R6 = DM(1, I4);
      F8 = F2 * F6, DM(-16, I2) = F15;
      F15 = F12 + F8, DM(0, I2) = F1;
      F2 = F11 + F15;
      DM(-16, I1) = R2;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_grit0.;
wr_uslt_sub_k_grit0.:
      R1 = DM(-32, I2);
      R14 = DM(26, I3);
      F2 = F1 - F14, F11 = DM(27, I3);
      F0 = ABS F11, F7 = DM(-16, I1);
      F5 = F1 * F7, F4 = DM(-24, I1);
      F7 = F1 * F4, F1 = DM(-16, I2);
      R6 = DM(0, I4);
      F8 = F2 * F6, F4 = DM(-6, I3);
      F3 = F1 * F4, F15 = F8 + F14, F1 = DM(29, I3);
      F2 = F15 * F0, F0 = DM(28, I3);
      F9 = F7 * F1, F7 = DM(30, I3);
      F12 = F3 * F0, F8 = DM(-32, I1);
      F14 = F2 * F7, F11 = F9 + F12, F3 = DM(-31, I2);
      F2 = F3 - F15, F10 = DM(-15, I1);
      F9 = F2 * F6, F2 = ABS F8, F13 = DM(-23, I1);
      F12 = F3 * F10, F10 = DM(-15, I2);
      F15 = F15 + F9;
      F9 = F10 * F4;
      F2 = F15 * F2;
      F10 = F3 * F13;
      F9 = F9 * F0;
      F13 = F2 * F7;
      F10 = F10 * F1;
      F10 = F9 + F10;
      R3 = DM(3, I4);
      F5 = F5 * F3;
      F2 = F12 * F3, F9 = DM(-31, I1);
      R12 = DM(1, I4);
      F8 = F5 * F12, F5 = DM(-30, I2);
      F14 = F14 + F8, F8 = DM(-14, I1);
      F14 = F11 + F14, F11 = DM(-22, I1);
      F2 = F2 * F12, DM(-16, I1) = F14;
      F13 = F13 + F2, F2 = DM(-14, I2);
      F10 = F2 * F4, F2 = F10 + F13;
      F14 = F5 - F15, DM(-15, I1) = F2;
      F13 = F14 * F6;
      F15 = F15 + F13;
      F2 = ABS F9;
      F13 = F5 * F8;
      F2 = F15 * F2;
      F8 = F13 * F3;
      F5 = F5 * F11, F11 = DM(-30, I1);
      F10 = F10 * F0, F9 = DM(-29, I2);
      F13 = F1 * F5, F5 = F9 - F15, F14 = DM(-13, I1);
      F13 = F2 * F7, F10 = F10 + F13, F2 = DM(-13, I2);
      F8 = F8 * F12, DM(26, I2) = F15;
      F13 = F13 + F8, F8 = DM(-21, I1);
      F4 = F2 * F4, F2 = F10 + F13;
      F10 = F5 * F6, DM(-14, I1) = F2;
      F10 = F0 * F4, F6 = F10 + F15;
      F4 = F9 * F14;
      F2 = F3 * F4, F3 = ABS F11;
      F3 = F6 * F3, F4 = DM(-29, I1);
      F5 = F9 * F8, DM(26, I3) = F6;
      F15 = F5 * F1, DM(27, I3) = F4;
      F15 = F3 * F7, F14 = F10 + F15;
      F8 = F2 * F12;
      F9 = F15 + F8;
      F15 = F14 + F9;
      R2 = DM(2, I4);
      DM(-16, I2) = R2;
      DM(-15, I2) = R2;
      DM(-14, I2) = R2;
      DM(-13, I1) = R15;
      DM(-13, I2) = R2;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_cloud.;
wr_uslt_sub_k_cloud.:
      R5 = DM(0, I1);
      R14 = LSHIFT R5 BY 13;
      R8 = R5 XOR R14, F10 = DM(-32, I3);
      R15 = LSHIFT R8 BY -17;
      R8 = R8 XOR R15, F15 = DM(1, I1);
      R12 = LSHIFT R8 BY 5;
      R6 = R8 XOR R12, F2 = DM(3, I1);
      F7 = ABS F10, F8 = DM(-32, I2);
      R12 = LSHIFT R6 BY 13;
      F1 = FLOAT R6 BY R15, F13 = DM(4, I1);
      R5 = R6 XOR R12, F14 = DM(14, I1);
      F11 = F7 * F2, F6 = DM(2, I1);
      F11 = F1 * F6, F0 = F11 + F13, F12 = DM(15, I1);
      R9 = LSHIFT R5 BY -17;
      R3 = R5 XOR R9, F9 = DM(6, I1);
      F10 = F14 + F9, F7 = DM(5, I1);
      F0 = F0 * F7, F5 = F8 - F12, F4 = DM(7, I1);
      F8 = MIN(F10, F4), F1 = DM(9, I1);
      F11 = F11 + F6, F10 = DM(-31, I3);
      F10 = F1 * F5, F5 = ABS F10, F7 = DM(8, I1);
      F10 = F2 * F5, F12 = F10 + F12, F5 = DM(10, I1);
      R2 = LSHIFT R3 BY 5;
      COMP(F0, F11);
      IF LE F8 = PASS F14;
      F0 = F8 * F7, F8 = DM(-31, I2);
      R14 = R3 XOR R2, F3 = DM(11, I1);
      R11 = LSHIFT R14 BY 13;
      F2 = FLOAT R14 BY R15, F7 = DM(5, I1);
      F10 = F2 * F6, F2 = F10 + F13, F15 = DM(-30, I3);
      F8 = F2 * F7, F2 = F8 - F12, F13 = DM(12, I1);
      R14 = R14 XOR R11, F11 = DM(8, I1);
      R7 = LSHIFT R14 BY -17;
      F15 = F12 * F0;
      F15 = F15 * F5;
      F5 = F0 + F9;
      R7 = R14 XOR R7, F14 = DM(13, I1);
      F10 = F10 + F6, F9 = DM(-30, I3);
      F5 = MIN(F5, F4), F6 = DM(3, I1);
      F15 = F15 * F3, F4 = DM(1, I1);
      COMP(F8, F10);
      IF LE F5 = PASS F0;
      R0 = LSHIFT R7 BY 5;
      F8 = F2 * F1, F10 = DM(4, I1);
      F2 = F15 * F13, F15 = DM(-30, I2);
      R0 = R7 XOR R0, F7 = DM(6, I1);
      F12 = F12 + F8, F8 = DM(10, I1);
      F5 = F5 * F11, F13 = DM(2, I1);
      F2 = F2 * F14, F11 = DM(5, I1);
      R14 = LSHIFT R0 BY 13;
      F9 = ABS F9, DM(0, I2) = F2;
      F9 = F9 * F6, F2 = DM(7, I1);
      F6 = F12 * F5;
      R14 = R0 XOR R14;
      F0 = FLOAT R0 BY R4;
      F9 = F9 + F10, F4 = DM(-29, I3);
      F10 = F5 + F7, F4 = DM(12, I1);
      F0 = F0 * F13, F7 = DM(-29, I3);
      R7 = LSHIFT R14 BY -17;
      F6 = F6 * F8;
      R14 = R14 XOR R7, F7 = DM(-29, I3);
      F0 = F0 + F13, F8 = DM(8, I1);
      F9 = F11 * F9, F13 = DM(13, I1);
      F15 = F15 - F12, F11 = DM(3, I1);
      F6 = F6 * F3;
      F10 = MIN(F10, F2), F3 = DM(4, I1);
      F15 = F15 * F1, F2 = DM(1, I1);
      R1 = LSHIFT R14 BY 5;
      COMP(F9, F0);
      IF LE F10 = PASS F5;
      F6 = F6 * F4, F9 = DM(-29, I2);
      F15 = F12 + F15, F12 = DM(7, I1);
      R14 = R14 XOR R1, F5 = DM(6, I1);
      F7 = ABS F7, F0 = DM(10, I1);
      F10 = F10 * F8, F1 = DM(5, I1);
      F6 = F6 * F13, F8 = DM(2, I1);
      F11 = F7 * F11, DM(1, I2) = F6;
      F7 = FLOAT R14 BY R2, F2 = DM(11, I1);
      F6 = F15 * F10, F13 = DM(9, I1);
      F6 = F0 * F6, F9 = F9 - F15;
      F11 = F11 + F3, F3 = DM(8, I1);
      F5 = F10 + F5, F0 = DM(13, I1);
      F12 = MIN(F5, F12), F5 = DM(10, I1);
      F1 = F1 * F11, DM(0, I1) = F14;
      F14 = F7 * F8;
      F6 = F2 * F6, F8 = F8 + F14;
      COMP(F1, F8);
      IF LE F12 = PASS F10;
      F7 = F6 * F4;
      F9 = F9 * F13;
      F15 = F0 * F7, F6 = F9 + F15;
      F1 = F12 * F3, DM(2, I2) = F15;
      F3 = F6 * F1, DM(14, I1) = F1;
      F5 = F3 * F5, DM(15, I1) = F6;
      F1 = F5 * F2;
      F7 = F1 * F4;
      F12 = F7 * F0;
      DM(3, I2) = R12;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_noise1.;
wr_uslt_sub_k_noise1.:
      R5 = DM(0, I3);
      R13 = LSHIFT R5 BY 13;
      R12 = R5 XOR R13, F13 = DM(4, I3);
      R5 = LSHIFT R12 BY -17;
      R15 = R12 XOR R5, F10 = DM(3, I3);
      R7 = LSHIFT R15 BY 5;
      R8 = R15 XOR R7, F5 = DM(2, I3);
      R4 = LSHIFT R8 BY 13;
      R1 = R8 XOR R4, F3 = DM(3, I0);
      F0 = F10 - F13, F9 = DM(1, I0);
      R7 = LSHIFT R1 BY -17;
      F11 = F0 * F5, F12 = DM(14, I0);
      R14 = R1 XOR R7, F10 = DM(4, I0);
      R5 = LSHIFT R14 BY 5;
      F11 = F13 + F11, F1 = DM(2, I0);
      F7 = ABS F11, F6 = DM(1, I3);
      R2 = R14 XOR R5, F4 = DM(6, I0);
      F13 = F7 * F3, DM(-32, I1) = F11;
      F7 = FLOAT R2 BY R9, F15 = DM(7, I0);
      F13 = F1 * F7, F0 = F10 + F13, DM(4, I3) = F11;
      F1 = F13 + F1, DM(0, I3) = F2;
      F6 = FLOAT R8 BY R6, F7 = DM(5, I3);
      F11 = F12 + F4, DM(-32, I2) = F6;
      F9 = MIN(F11, F15), F5 = DM(5, I0);
      F8 = F7 * F6, F15 = DM(7, I3);
      F11 = F0 * F5, F2 = F8 + F15, F7 = DM(8, I0);
      COMP(F11, F1);
      IF LE F9 = PASS F12;
      F12 = F9 * F7, DM(0, I1) = F2;
      DM(14, I0) = R12;
      DM(0, I2) = R12;
      R15 = DM(8, I3);
      DM(-16, I1) = R15;
      R2 = DM(6, I3);
      F1 = F6 * F2, F15 = DM(22, I3);
      DM(-16, I2) = R15;
      DM(-8, I1) = R1;
      DM(-24, I2) = R1;
      R6 = DM(23, I3);
      DM(-24, I1) = R6;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_noise0.;
wr_uslt_sub_k_noise0.:
      R5 = DM(0, I1);
      R9 = LSHIFT R5 BY 13;
      R10 = R5 XOR R9, F15 = DM(4, I1);
      R0 = LSHIFT R10 BY -17;
      R6 = R10 XOR R0, F11 = DM(3, I1);
      R8 = LSHIFT R6 BY 5;
      R7 = R6 XOR R8, F13 = DM(1, I1);
      F5 = F11 - F15, F0 = DM(5, I1);
      F6 = FLOAT R7 BY R13, F3 = DM(2, I1);
      F8 = F0 * F6, DM(-32, I2) = F6;
      F9 = F5 * F3, F12 = DM(7, I1);
      F15 = F15 + F9, F2 = DM(6, I1);
      F8 = F2 * F6, F9 = F8 + F12, DM(-32, I3) = F15;
      R5 = LSHIFT R7 BY 13;
      R10 = R7 XOR R5, DM(-24, I2) = F8;
      R4 = LSHIFT R10 BY -17;
      R6 = R10 XOR R4, DM(0, I3) = F9;
      R1 = LSHIFT R6 BY 5;
      R9 = R6 XOR R1, DM(-8, I3) = F8;
      F4 = F11 - F15, F5 = DM(22, I1);
      F6 = FLOAT R9 BY R13, DM(-16, I2) = F5;
      F10 = F4 * F3, F14 = DM(8, I1);
      F8 = F0 * F6, F15 = F10 + F15, DM(-16, I3) = F14;
      F10 = F2 * F6, F7 = F8 + F12, F1 = DM(23, I1);
      R4 = LSHIFT R9 BY 13;
      R9 = R9 XOR R4, DM(-24, I3) = F1;
      R8 = LSHIFT R9 BY -17;
      R4 = R9 XOR R8, DM(-31, I3) = F15;
      R9 = LSHIFT R4 BY 5;
      R8 = R4 XOR R9, DM(-15, I2) = F5;
      F4 = F11 - F15, DM(1, I3) = F7;
      F7 = FLOAT R8 BY R13, DM(-7, I3) = F10;
      F9 = F0 * F7, DM(-15, I3) = F14;
      F9 = F3 * F4, F4 = F9 + F12, DM(-23, I3) = F1;
      F9 = F2 * F7, F15 = F9 + F15, DM(-31, I2) = F6;
      R6 = LSHIFT R8 BY 13;
      R6 = R8 XOR R6, DM(-23, I2) = F10;
      R8 = LSHIFT R6 BY -17;
      R6 = R6 XOR R8, DM(-14, I3) = F14;
      R10 = LSHIFT R6 BY 5;
      R8 = R6 XOR R10, DM(-6, I3) = F9;
      F6 = FLOAT R8 BY R13, DM(2, I3) = F4;
      F11 = F2 * F6, F4 = F11 - F15, DM(-14, I2) = F5;
      F10 = F4 * F3, DM(-30, I3) = F15;
      F10 = F0 * F6, F0 = F10 + F15, DM(-22, I2) = F9;
      F15 = F12 + F10, DM(-22, I3) = F1;
      DM(-30, I2) = R7;
      DM(-29, I2) = R6;
      DM(-5, I3) = R11;
      DM(-13, I3) = R14;
      DM(3, I3) = R15;
      DM(-29, I3) = R0;
      DM(-13, I2) = R5;
      DM(0, I1) = R8;
      DM(-21, I2) = R11;
      DM(-21, I3) = R1;
      DM(4, I1) = R0;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_fib40.;
wr_uslt_sub_k_fib40.:
      R11 = DM(25, I3);
      R15 = DM(0, I1);
      F6 = F11 - F15, F3 = DM(10, I3);
      F9 = F6 * F3, F8 = DM(26, I3);
      F10 = F15 + F9, F14 = DM(0, I2);
      F1 = F8 - F14, F6 = DM(11, I3);
      F9 = F1 * F6, F12 = DM(24, I3);
      F13 = F14 + F9, F7 = DM(12, I3);
      F2 = F10 - F12, F0 = DM(14, I3);
      F11 = F2 * F7, F5 = DM(13, I3);
      F12 = F12 + F11, F8 = DM(-32, I3);
      F9 = F12 * F5, F11 = DM(15, I3);
      F2 = F9 - F13, F1 = DM(19, I3);
      F4 = F8 - F2, F2 = DM(17, I3);
      F5 = F4 * F0;
      F5 = ABS F5, F0 = DM(16, I3);
      F5 = F5 + F11, F14 = DM(0, I3);
      F5 = F5 * F5;
      F5 = F5 * F5, F11 = DM(-8, I3);
      R6 = R1 - R5;
      F1 = F5 * F6;
      F1 = F2 - F1;
      F1 = F1 * F6, F6 = ABS F8, F8 = DM(29, I3);
      F7 = F5 * F1;
      F7 = F2 - F7;
      F1 = F1 * F7;
      F7 = F5 * F1, F15 = DM(23, I3);
      F7 = F2 - F7;
      F7 = F1 * F7, F1 = DM(-16, I3);
      COMP(F5, F0);
      IF LE F7 = PASS F0;
      F14 = F7 * F14, F5 = DM(21, I3);
      F7 = F0 - F14, F3 = DM(20, I3);
      F7 = F11 * F7, F11 = DM(-24, I3);
      F14 = F4 * F14;
      F4 = F6 * F15, DM(-16, I3) = F10;
      F10 = MIN(F4, F0), F6 = DM(18, I3);
      F4 = MAX(F10, F8);
      F7 = F7 * F3;
      F10 = F7 * F5;
      F14 = F14 + F10;
      F14 = F14 * F4;
      F14 = F14 + F1;
      F10 = F14 + F11, F1 = DM(10, I3);
      F11 = F10 - F13, DM(-24, I3) = F10;
      F11 = MAX(F11, F6), F7 = DM(0, I1);
      F9 = F9 + F10, F4 = DM(12, I3);
      F10 = MAX(F9, F6), F9 = DM(0, I2);
      F13 = MIN(F11, F2), F11 = DM(11, I3);
      F10 = MIN(F10, F2), DM(0, I0) = F13;
      DM(0, I4) = R10;
      R14 = DM(1, I1);
      F7 = F7 - F14, F13 = DM(1, I2);
      F9 = F1 * F7, F7 = F9 - F13, F10 = DM(-31, I3);
      F7 = F7 * F11, F1 = DM(13, I3);
      F9 = F14 + F9, F11 = DM(14, I3);
      F14 = F9 - F12, F6 = DM(19, I3);
      F14 = F14 * F4, F15 = DM(15, I3);
      F12 = F12 + F14;
      F14 = F12 * F1;
      F7 = F13 + F7;
      F1 = F14 - F7;
      F1 = F10 - F1;
      F4 = F1 * F11;
      F4 = ABS F4;
      F4 = F4 + F15;
      F4 = F4 * F4;
      F4 = F4 * F4;
      R15 = R6 - R4, F11 = DM(-7, I3);
      F6 = F4 * F15, F13 = DM(1, I3);
      F6 = F2 - F6;
      F6 = F15 * F6;
      F15 = F4 * F6;
      F15 = F2 - F15;
      F6 = F6 * F15, F15 = DM(-15, I3);
      F15 = F4 * F6;
      F15 = F2 - F15;
      F15 = F6 * F15, F6 = DM(23, I3);
      COMP(F4, F0);
      IF LE F15 = PASS F0;
      F10 = ABS F10;
      F13 = F15 * F13;
      F4 = F0 - F13, F15 = DM(-15, I3);
      F4 = F11 * F4;
      F4 = F4 * F3, F11 = DM(18, I3);
      F4 = F4 * F5, F3 = DM(-23, I3);
      F10 = F10 * F6;
      F10 = MIN(F10, F0);
      F10 = MAX(F10, F8);
      F13 = F1 * F13;
      F1 = F13 + F4, DM(-15, I3) = F9;
      F10 = F1 * F10;
      F10 = F10 + F15;
      F9 = F10 + F3, F10 = DM(1, I1);
      F13 = F14 + F9, DM(-23, I3) = F9;
      F15 = MAX(F13, F11), F1 = DM(10, I3);
      F9 = F9 - F7, F13 = DM(1, I2);
      F9 = MAX(F9, F11), F7 = DM(12, I3);
      F9 = MIN(F9, F2), F4 = DM(11, I3);
      F15 = MIN(F15, F2), DM(1, I0) = F9;
      DM(1, I4) = R15;
      R15 = DM(2, I1);
      F10 = F10 - F15, F3 = DM(13, I3);
      F9 = F10 * F1, F14 = DM(2, I2);
      F10 = F15 + F9, F9 = DM(-30, I3);
      F13 = F13 - F14, F15 = DM(14, I3);
      F1 = F10 - F12;
      F1 = F1 * F7, F11 = DM(15, I3);
      F13 = F13 * F4;
      F13 = F14 + F13;
      F12 = F12 + F1, F1 = DM(19, I3);
      F4 = F12 * F3;
      F3 = F4 - F13;
      F3 = F9 - F3;
      F14 = F3 * F15;
      F14 = ABS F14;
      F14 = F14 + F11;
      F14 = F14 * F14;
      F14 = F14 * F14;
      R11 = R1 - R14;
      F1 = F14 * F11, F15 = DM(2, I3);
      F1 = F2 - F1;
      F1 = F11 * F1, F11 = DM(20, I3);
      F7 = F14 * F1;
      F7 = F2 - F7, F8 = DM(-6, I3);
      F1 = F1 * F7, F9 = ABS F9;
      F7 = F14 * F1;
      F7 = F2 - F7;
      F7 = F1 * F7;
      COMP(F14, F0);
      IF LE F7 = PASS F0;
      F7 = F7 * F15, F14 = DM(-14, I3);
      F1 = F0 - F7, F15 = DM(29, I3);
      F9 = F9 * F6, F2 = DM(-22, I3);
      F1 = F8 * F1, F8 = DM(18, I3);
      F1 = F1 * F11, DM(-14, I3) = F10;
      F10 = F1 * F5;
      F9 = MIN(F9, F0);
      F9 = F3 * F7, F3 = MAX(F9, F15), F1 = DM(17, I3);
      F7 = F9 + F10;
      F9 = F7 * F3;
      F14 = F9 + F14;
      F9 = F14 + F2, F7 = DM(10, I3);
      F10 = F4 + F9, DM(-22, I3) = F9;
      F10 = MAX(F10, F8), F3 = DM(2, I1);
      F9 = F9 - F13, F4 = DM(12, I3);
      F9 = MAX(F9, F8), F14 = DM(2, I2);
      F2 = MIN(F9, F1);
      F10 = MIN(F10, F1), DM(2, I0) = F2;
      DM(2, I4) = R10;
      R13 = DM(3, I1);
      F2 = F3 - F13, F9 = DM(3, I2);
      F10 = F2 * F7, F3 = DM(13, I3);
      F7 = F14 - F9, F2 = DM(11, I3);
      F14 = F2 * F7, F10 = F10 + F13, F7 = DM(-29, I3);
      F2 = F10 - F12, F13 = DM(14, I3);
      F14 = F2 * F4, F2 = F9 + F14, F4 = DM(15, I3);
      F14 = F12 + F14, F12 = DM(19, I3);
      F3 = F14 * F3;
      F9 = F3 - F2;
      F9 = F7 - F9;
      F13 = F9 * F13;
      F13 = ABS F13;
      F4 = F13 + F4, F13 = DM(3, I3);
      F4 = F4 * F4;
      F4 = F4 * F4;
      R12 = R12 - R4;
      F8 = F4 * F12;
      F8 = F1 - F8;
      F8 = F12 * F8;
      F12 = F4 * F8;
      F12 = F1 - F12;
      F12 = F8 * F12;
      F8 = F4 * F12, F11 = DM(-5, I3);
      F8 = F1 - F8;
      F12 = F12 * F8, F8 = DM(-13, I3);
      COMP(F4, F0);
      IF LE F12 = PASS F0;
      F12 = F12 * F13, F4 = DM(20, I3);
      F9 = F9 * F12, F13 = DM(-21, I3);
      F12 = F0 - F12;
      F11 = F11 * F12, F12 = DM(18, I3);
      F7 = ABS F7;
      F6 = F7 * F6, DM(-13, I3) = F10;
      F10 = MIN(F6, F0), DM(24, I3) = F14;
      F0 = MAX(F10, F15), F15 = DM(3, I1);
      F4 = F11 * F4, DM(25, I3) = F15;
      F14 = F4 * F5, F15 = DM(3, I2);
      F6 = F9 + F14, DM(26, I3) = F15;
      F15 = F6 * F0;
      F11 = F15 + F8;
      F11 = F11 + F13;
      F9 = F11 - F2, DM(-21, I3) = F11;
      F10 = MAX(F9, F12);
      F0 = MIN(F10, F1);
      F11 = F3 + F11, DM(3, I0) = F0;
      F8 = MAX(F11, F12);
      F5 = MIN(F8, F1);
      DM(3, I4) = R5;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_fib11.;
wr_uslt_sub_k_fib11.:
      R12 = DM(0, I1);
      R9 = DM(25, I3);
      F4 = F9 - F12, F5 = DM(10, I3);
      F8 = F4 * F5, F14 = DM(24, I3);
      F10 = F12 + F8, F2 = DM(12, I3);
      F4 = F10 - F14, F13 = DM(27, I3);
      F9 = F4 * F2, F6 = DM(28, I3);
      F3 = F14 + F9, F2 = DM(22, I3);
      F9 = F2 * F3, F14 = DM(0, I2);
      F15 = F2 * F6, F9 = F9 + F13, F8 = DM(26, I3);
      F0 = F8 - F14, F6 = DM(11, I3);
      F11 = F0 * F6, F4 = F9 - F15, F1 = DM(13, I3);
      F9 = F1 * F4, F15 = F11 + F14, F8 = DM(-28, I3);
      F13 = F9 - F15, F0 = DM(14, I3);
      F5 = F8 - F13, F13 = DM(15, I3);
      F11 = F0 * F5, F0 = ABS F8, F2 = DM(19, I3);
      F8 = ABS F11, F11 = DM(17, I3);
      F6 = F8 + F13, F7 = DM(31, I3);
      F1 = F6 * F6, F13 = DM(16, I3);
      F6 = F1 * F1, F1 = DM(30, I3);
      R2 = R2 - R6, F8 = DM(23, I3);
      F14 = F6 * F2, F12 = DM(20, I3);
      F14 = F11 - F14;
      F2 = F2 * F14, F14 = DM(21, I3);
      F14 = F6 * F2;
      F14 = F11 - F14;
      F2 = F2 * F14, F14 = DM(21, I3);
      F14 = F6 * F2;
      F14 = F11 - F14, DM(24, I3) = F3;
      F2 = F2 * F14, DM(27, I3) = F3;
      COMP(F6, F13);
      IF LE F2 = PASS F13;
      F3 = F2 * F7, DM(28, I3) = F4;
      F4 = F13 - F3, F6 = DM(21, I3);
      F4 = F1 * F4, F14 = DM(29, I3);
      F8 = F0 * F8, F1 = DM(9, I3);
      F13 = F3 * F5, F8 = MIN(F8, F13), DM(9, I3) = F10;
      F0 = F4 * F12, F12 = DM(8, I3);
      F8 = F0 * F6, F6 = MAX(F8, F14), F14 = DM(18, I3);
      F0 = F13 + F8, F3 = DM(0, I1);
      F13 = F0 * F6, DM(25, I3) = F3;
      F8 = F13 + F1, F10 = DM(0, I2);
      F12 = F8 + F12, DM(26, I3) = F10;
      F10 = F12 - F15, DM(8, I3) = F12;
      F8 = F9 + F12;
      F9 = MAX(F10, F14);
      F8 = MAX(F8, F14);
      F2 = MIN(F9, F11);
      F11 = MIN(F8, F11), DM(0, I0) = F2;
      DM(0, I4) = R11;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_fib10.;
wr_uslt_sub_k_fib10.:
      R13 = DM(0, I1);
      R8 = DM(25, I3);
      F2 = F8 - F13, F0 = DM(10, I3);
      F10 = F2 * F0, F14 = DM(24, I3);
      F10 = F13 + F10, F15 = DM(0, I2);
      F6 = F10 - F14, F9 = DM(26, I3);
      F2 = F9 - F15, F0 = DM(12, I3);
      F9 = F6 * F0, F6 = DM(11, I3);
      F9 = F2 * F6, F4 = F9 + F14, F1 = DM(13, I3);
      F9 = F1 * F4, F12 = F9 + F15, F11 = DM(-28, I3);
      F14 = F9 - F12, F0 = DM(14, I3);
      F6 = F11 - F14, F14 = DM(15, I3);
      F11 = F0 * F6, F3 = ABS F11, F2 = DM(19, I3);
      F8 = ABS F11, F11 = DM(17, I3);
      F7 = F8 + F14, F14 = DM(16, I3);
      F0 = F7 * F7, F5 = DM(31, I3);
      F1 = F0 * F0, DM(26, I3) = F15;
      R7 = R2 - R1, DM(24, I3) = F4;
      F15 = F1 * F7, DM(25, I3) = F13;
      F2 = F11 - F15, F0 = DM(30, I3);
      F7 = F7 * F2, F4 = DM(23, I3);
      F15 = F1 * F7, F2 = DM(20, I3);
      F8 = F3 * F4, F3 = F11 - F15, F4 = DM(21, I3);
      F7 = F3 * F7, F8 = MIN(F8, F14), F13 = DM(29, I3);
      F15 = F1 * F7, F3 = MAX(F8, F13), F8 = DM(9, I3);
      F15 = F11 - F15, DM(9, I3) = F10;
      F13 = F7 * F15, F10 = DM(8, I3);
      COMP(F1, F14);
      IF LE F13 = PASS F14;
      F13 = F13 * F5, F15 = DM(18, I3);
      F7 = F14 - F13;
      F5 = F0 * F7;
      F2 = F5 * F2;
      F14 = F2 * F4;
      F5 = F6 * F13;
      F4 = F5 + F14;
      F13 = F4 * F3;
      F14 = F13 + F8;
      F10 = F14 + F10;
      F8 = F10 - F12, DM(8, I3) = F10;
      F9 = F9 + F10;
      F9 = MAX(F9, F15);
      F10 = MAX(F8, F15);
      F4 = MIN(F9, F11);
      F7 = MIN(F10, F11);
      DM(0, I0) = R7;
      DM(0, I4) = R4;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_after11.;
wr_uslt_sub_k_after11.:
      R14 = DM(-16, I1);
      R10 = DM(14, I3);
      F11 = F10 + F14, F15 = DM(18, I3);
      F2 = F11 - F15, F13 = DM(13, I3);
      R10 = DM(15, I3);
      R5 = DM(9, I3);
      F12 = F5 * F2, F9 = DM(-32, I2);
      F8 = F10 + F12, F15 = DM(19, I3);
      F4 = F9 - F13, F2 = DM(11, I3);
      F10 = F2 * F4, F3 = F8 - F15, F15 = DM(20, I3);
      F13 = F3 * F5, F11 = F10 + F13, F10 = DM(16, I3);
      F10 = F10 + F13, F3 = DM(-32, I1);
      F0 = F10 - F15, F7 = DM(9, I0);
      F1 = F9 - F11, F10 = DM(17, I3);
      F15 = F5 * F0, F0 = DM(21, I3);
      F2 = F1 * F7, F8 = F10 + F15, F10 = DM(10, I3);
      F6 = F11 + F2, F2 = DM(0, I2);
      F1 = F4 * F10, DM(14, I3) = F12;
      F7 = ABS F3, DM(21, I3) = F15;
      F0 = F8 - F0, DM(20, I3) = F13;
      F3 = F6 * F2, DM(16, I3) = F15;
      F4 = F1 * F7, DM(13, I3) = F6;
      F15 = F5 * F0, DM(15, I3) = F13;
      DM(17, I3) = R15;
      DM(18, I3) = R14;
      DM(19, I3) = R12;
      R0 = DM(12, I3);
      F10 = F4 * F0, F5 = DM(10, I0);
      F5 = F3 * F5, F8 = F10 + F15, F2 = DM(11, I0);
      F14 = F5 * F2, DM(-16, I1) = F8;
      DM(0, I2) = R14;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_after10.;
wr_uslt_sub_k_after10.:
      R13 = DM(18, I3);
      R11 = DM(-16, I1);
      R15 = DM(15, I3);
      R14 = DM(19, I3);
      R12 = DM(14, I3);
      F9 = F12 + F11, F5 = DM(9, I3);
      F3 = F9 - F13, F13 = DM(13, I3);
      F9 = F5 * F3, F12 = DM(20, I3);
      F8 = F15 + F9, F10 = DM(16, I3);
      F2 = F8 - F14, F3 = DM(10, I3);
      F15 = F5 * F2, F14 = DM(21, I3);
      F8 = F10 + F15, F10 = DM(-32, I2);
      F1 = F8 - F12, F0 = DM(11, I3);
      F12 = F1 * F5, F7 = F10 - F13, F8 = DM(-32, I1);
      F1 = F3 * F7, F2 = ABS F8, F8 = DM(17, I3);
      F10 = F0 * F7, F8 = F8 + F12, F0 = DM(12, I3);
      F3 = F8 - F14, DM(16, I3) = F12;
      F8 = F3 * F5, F5 = F10 + F13, DM(15, I3) = F15;
      F6 = F1 * F2, DM(18, I3) = F11;
      F14 = F6 * F0, DM(20, I3) = F15;
      F2 = F8 + F14, DM(21, I3) = F12;
      DM(14, I3) = R9;
      DM(-16, I1) = R2;
      DM(17, I3) = R8;
      DM(19, I3) = R9;
      DM(13, I3) = R5;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_after01.;
wr_uslt_sub_k_after01.:
      R12 = DM(13, I3);
      R9 = DM(-32, I2);
      F1 = F9 - F12, F3 = DM(11, I3);
      F8 = F1 * F3, F7 = DM(9, I0);
      F13 = F12 + F8, F8 = DM(-32, I1);
      F3 = F9 - F13, F5 = DM(10, I3);
      F11 = F3 * F7, F0 = ABS F8, F6 = DM(0, I2);
      F5 = F1 * F5, F1 = F11 + F13, F2 = DM(12, I3);
      F7 = F5 * F0, F15 = DM(-16, I1);
      F3 = F1 * F6, F4 = DM(10, I0);
      F9 = F7 * F2, F2 = DM(11, I0);
      F7 = F3 * F4, F5 = F9 + F15, DM(13, I3) = F1;
      F6 = F7 * F2, DM(-16, I1) = F5;
      DM(0, I2) = R6;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_after00.;
wr_uslt_sub_k_after00.:
      R10 = DM(-32, I3);
      F1 = ABS F10, F14 = DM(13, I1);
      R10 = DM(-32, I2);
      F7 = F10 - F14, F6 = DM(12, I1);
      R2 = DM(10, I1);
      F5 = F7 * F2, F0 = DM(11, I1);
      F10 = F7 * F0, F11 = DM(-16, I3);
      F1 = F1 * F5, F15 = F10 + F14, F8 = DM(-31, I2);
      F14 = F1 * F6, F7 = F8 - F15, F9 = DM(-31, I3);
      F3 = F2 * F7, F12 = F11 + F14, F10 = DM(-15, I3);
      F8 = F0 * F7, F4 = ABS F9, DM(-16, I3) = F12;
      F3 = F3 * F4, F12 = F8 + F15, F11 = DM(-30, I2);
      F13 = F3 * F6, F7 = F11 - F12, F8 = DM(-30, I3);
      F5 = F2 * F7, F10 = F10 + F13, F9 = DM(-14, I3);
      F8 = F0 * F7, F3 = ABS F8, DM(-15, I3) = F10;
      F3 = F3 * F5, F15 = F8 + F12, F10 = DM(-29, I2);
      F13 = F3 * F6, F4 = F10 - F15, F11 = DM(-29, I3);
      F2 = F2 * F4, F8 = F9 + F13, F10 = DM(-13, I3);
      F11 = F0 * F4, F4 = ABS F11, DM(-14, I3) = F8;
      F2 = F2 * F4, F12 = F11 + F15;
      F15 = F2 * F6, DM(13, I1) = F12;
      F8 = F10 + F15;
      DM(-13, I3) = R8;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_skin1.;
wr_uslt_sub_k_skin1.:
      R13 = DM(0, I1);
      R9 = DM(-20, I3);
      F2 = F9 - F13, F5 = DM(-16, I3);
      F11 = F2 * F5, F14 = DM(-32, I3);
      F10 = F13 + F11, F7 = DM(-15, I3);
      F1 = F10 - F14, F2 = DM(-30, I3);
      F9 = F1 * F7, F15 = DM(-31, I3);
      F3 = F14 + F9, F4 = DM(-14, I3);
      F9 = F4 * F3, F1 = DM(-28, I3);
      F15 = F2 * F4, F9 = F9 + F15, F14 = DM(-29, I3);
      F12 = F1 * F4, F1 = F9 - F15, F0 = DM(-26, I3);
      F9 = F4 * F1, F15 = DM(-27, I3);
      F14 = F0 * F4, F11 = F9 + F14, F8 = DM(-25, I3);
      F2 = F11 - F12, F0 = DM(-24, I3);
      F11 = F4 * F2, F5 = DM(-13, I3);
      F12 = F0 * F4, F11 = F11 + F15, F7 = DM(5, I3);
      F0 = F11 - F14, F14 = DM(15, I3);
      F15 = F4 * F0, F6 = DM(14, I3);
      F11 = F15 + F8, F4 = DM(23, I3);
      F12 = F11 - F12, F15 = DM(22, I3);
      F8 = F12 * F5, F9 = DM(21, I3);
      F8 = F8 * F7, F11 = DM(20, I3);
      F8 = MAX(F8, F14), F14 = DM(-6, I3);
      F5 = MIN(F8, F6), F8 = DM(-7, I3);
      F7 = F5 * F5, DM(24, I3) = F1;
      F4 = F4 * F7, DM(25, I3) = F3;
      F15 = F4 + F15, DM(26, I3) = F12;
      F15 = F15 * F7, DM(27, I3) = F0;
      F6 = F15 + F9, F4 = DM(19, I3);
      F15 = F6 * F7, F9 = DM(18, I3);
      F6 = F15 + F11, F11 = DM(17, I3);
      R15 = R14 - R6, F13 = DM(16, I3);
      F1 = F6 * F15, F3 = DM(-22, I3);
      F1 = F8 - F1, F12 = DM(6, I3);
      F1 = F15 * F1, F15 = DM(-23, I3);
      F4 = F4 * F7, F0 = DM(-12, I3);
      F9 = F4 + F9, F4 = DM(-32, I0);
      F14 = F6 * F1, F4 = DM(-11, I3);
      F9 = F9 * F7;
      F14 = F8 - F14;
      F9 = F9 + F11, F11 = DM(-32, I0);
      F1 = F1 * F14, F14 = DM(-10, I3);
      F6 = F1 * F6, F14 = ABS F11;
      F9 = F9 * F7, F7 = DM(-10, I3);
      F9 = F9 + F13, F13 = DM(-9, I3);
      F6 = F8 - F6;
      F6 = F1 * F6, F1 = DM(-21, I3);
      F5 = F5 * F9, F9 = DM(-6, I3);
      F5 = F5 * F6, F6 = DM(-2, I3);
      F12 = F5 * F12, F5 = DM(-4, I3);
      F3 = F0 * F3, F0 = DM(-3, I3);
      F15 = F12 - F15;
      F3 = F15 + F3, F15 = DM(-8, I3);
      F4 = F3 * F4;
      F4 = F11 - F4;
      F7 = F4 * F7, F11 = DM(-18, I3);
      F7 = ABS F7, F11 = DM(-19, I3);
      F7 = F7 + F13, F13 = DM(-18, I3);
      F7 = F7 * F7;
      F7 = F7 * F7;
      R11 = R9 - R7;
      F6 = F1 - F6;
      F1 = F7 * F11;
      F6 = MAX(F5, F6);
      F10 = F0 * F6, F0 = F10 - F13, F6 = DM(-19, I3);
      F1 = F8 - F1, F5 = DM(9, I3);
      F1 = F11 * F1, F11 = DM(0, I0);
      F10 = F1 * F7, F11 = F10 + F15;
      R9 = R9 - R11, F15 = DM(-24, I0);
      F10 = F8 - F10;
      F15 = F11 * F9;
      F1 = F1 * F10, F10 = DM(10, I3);
      F15 = F1 * F7, F13 = F8 - F15;
      F10 = F5 * F6;
      F15 = F0 * F5, F5 = F8 - F15, F6 = DM(10, I3);
      F9 = F9 * F13, F13 = DM(-18, I3);
      F10 = F0 * F6, F6 = F10 + F13, F0 = DM(0, I0);
      F13 = F11 * F9, F8 = DM(3, I3);
      F0 = F0 * F8, F8 = DM(-24, I0);
      F1 = F1 * F5, F5 = ABS F8;
      F10 = F6 + F10, F6 = DM(12, I3);
      F5 = F14 + F5, F14 = DM(-8, I3);
      F0 = F0 * F6, F6 = DM(11, I3);
      F0 = F0 * F5, F5 = DM(-7, I3);
      COMP(F7, F14);
      IF LE F1 = PASS F14;
      F7 = F10 * F6, F6 = DM(-8, I0);
      F13 = F5 - F13, DM(-23, I3) = F12;
      F12 = F9 * F13, DM(-22, I3) = F3;
      F9 = F7 + F0, DM(-27, I3) = F2;
      F7 = F1 * F4, F4 = ABS F9, DM(-28, I3) = F2;
      F1 = F14 - F1, F0 = DM(-1, I3);
      F1 = F6 * F1, F6 = DM(7, I3);
      F13 = F11 * F12, F2 = DM(0, I3);
      F11 = F5 - F13, F13 = DM(2, I3);
      F7 = F7 * F0, F0 = DM(-21, I3);
      F6 = F1 * F6, F1 = DM(1, I3);
      F4 = F4 * F2, F2 = DM(4, I3);
      F4 = F4 - F0, F5 = DM(-32, I0);
      F7 = F7 + F6, F6 = DM(-16, I0);
      F12 = F12 * F11, DM(-16, I0) = F9;
      F9 = F4 * F13, F13 = DM(-4, I3);
      F11 = F4 * F1, F1 = DM(-19, I3);
      F12 = F7 * F12, F7 = DM(8, I3);
      F4 = F8 * F2;
      F12 = F4 + F12, F2 = DM(-17, I3);
      F5 = ABS F5;
      F11 = F0 + F11;
      F9 = F0 + F9, F0 = DM(-5, I3);
      F11 = MAX(F11, F9), F9 = DM(13, I3);
      F11 = F1 * F7, F7 = MIN(F11, F14), F14 = DM(4, I3);
      COMP(F5, F13);
      IF LE F12 = PASS F4;
      F13 = F12 + F6, DM(-21, I3) = F7;
      F4 = F3 + F13, DM(-24, I0) = F13;
      F6 = F7 - F2, F12 = DM(-18, I3);
      F11 = F11 + F15, F15 = DM(-7, I3);
      F13 = MAX(F4, F0), F0 = DM(27, I3);
      F9 = F6 * F9, DM(-26, I3) = F0;
      F11 = F11 + F11, DM(-25, I3) = F0;
      F14 = F8 * F14, F0 = DM(26, I3);
      F8 = F10 + F10, DM(-24, I3) = F0;
      F10 = F8 - F12, F3 = DM(25, I3);
      F6 = F2 + F9, DM(-31, I3) = F3;
      F2 = MIN(F13, F15), DM(-17, I3) = F6;
      F4 = F11 - F1, DM(-18, I3) = F10;
      DM(-19, I3) = R4;
      DM(-32, I3) = R3;
      R8 = DM(0, I4);
      F0 = F8 - F14, F5 = DM(24, I3);
      DM(-29, I3) = R5;
      DM(-30, I3) = R5;
      R15 = DM(0, I1);
      DM(0, I4) = R0;
      DM(0, I2) = R2;
      DM(-20, I3) = R15;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_swarm.;
wr_uslt_sub_k_swarm.:
      R10 = DM(-32, I2);
      R15 = DM(0, I3);
      F4 = F10 - F15, F0 = DM(9, I0);
      F8 = F4 * F0, F4 = DM(0, I2);
      F13 = F15 + F8, F6 = DM(10, I0);
      F3 = F13 * F4, F10 = DM(-31, I2);
      F7 = F3 * F6, F5 = F10 - F13, F3 = DM(11, I0);
      F11 = F5 * F0, F4 = DM(1, I2);
      F12 = F3 * F7, F15 = F11 + F13, F8 = DM(-30, I2);
      F1 = F15 * F4, DM(0, I2) = F12;
      F4 = F1 * F6, F5 = F8 - F15, F7 = DM(2, I2);
      F9 = F5 * F0, F11 = DM(-29, I2);
      F12 = F3 * F4, F13 = F9 + F15, F2 = DM(3, I2);
      F1 = F13 * F7, DM(1, I2) = F12;
      F7 = F1 * F6, F4 = F11 - F13;
      F9 = F4 * F0;
      F14 = F3 * F7, F4 = F9 + F13;
      F2 = F4 * F2, DM(2, I2) = F14;
      F6 = F2 * F6, DM(0, I3) = F4;
      F12 = F6 * F3;
      DM(3, I2) = R12;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_fluid1.;
wr_uslt_sub_k_fluid1.:
      R15 = DM(0, I1);
      R9 = DM(-20, I3);
      F5 = F9 - F15, F2 = DM(-16, I3);
      F11 = F5 * F2, F14 = DM(-32, I3);
      F11 = F15 + F11, F1 = DM(-15, I3);
      F7 = F11 - F14, F0 = DM(-30, I3);
      F9 = F7 * F1, F8 = DM(-31, I3);
      F5 = F14 + F9, F6 = DM(-14, I3);
      F14 = F6 * F5, F12 = DM(-29, I3);
      F14 = F0 * F6, F10 = F8 + F14, F3 = DM(-28, I3);
      F14 = F3 * F6, F3 = F10 - F14, F2 = DM(-26, I3);
      F9 = F6 * F3, F13 = DM(-27, I3);
      F12 = F2 * F6, F10 = F9 + F12, F2 = DM(-24, I3);
      F14 = F2 * F6, F2 = F10 - F14, F8 = DM(-25, I3);
      F10 = F6 * F2, F0 = DM(-23, I3);
      F9 = F10 + F13, F7 = DM(-22, I3);
      F1 = F9 - F12, F4 = DM(-13, I3);
      F13 = F1 * F6, F6 = ABS F11, F9 = DM(-12, I3);
      F10 = F13 + F8, F12 = DM(-11, I3);
      F10 = F10 - F14, F8 = DM(-32, I0);
      F14 = F10 * F4, F4 = DM(-10, I3);
      F9 = F9 * F7, F13 = DM(-9, I3);
      F0 = F14 - F0, F7 = DM(-21, I3);
      F9 = F0 + F9, F0 = DM(-6, I3);
      F12 = F9 * F12, F15 = DM(-4, I3);
      F12 = F8 - F12;
      F4 = F12 * F4, F8 = DM(-2, I3);
      F4 = ABS F4;
      F4 = F4 + F13, F13 = DM(-7, I3);
      F4 = F4 * F4;
      F4 = F4 * F4;
      R13 = R0 - R4;
      F8 = F7 - F8, F0 = DM(-7, I3);
      F8 = MAX(F15, F8), F7 = DM(-8, I3);
      F15 = F4 * F13;
      F15 = F0 - F15;
      F13 = F13 * F15, F15 = DM(-3, I3);
      F15 = F15 * F8, F8 = DM(-6, I3);
      F15 = F7 + F15, DM(-29, I3) = F3;
      F7 = F4 * F13, DM(-32, I3) = F5;
      R8 = R8 - R15, DM(-23, I3) = F14;
      F14 = F15 * F8, DM(-30, I3) = F3;
      F3 = F0 - F14, DM(-22, I3) = F9;
      F7 = F0 - F7, DM(-24, I3) = F10;
      F3 = F8 * F3, DM(-26, I3) = F1;
      F7 = F13 * F7, DM(-27, I3) = F2;
      F14 = F15 * F3, DM(-25, I3) = F1;
      F10 = F0 - F14, DM(-31, I3) = F5;
      F5 = F3 * F10, DM(-28, I3) = F2;
      F13 = F4 * F7, F14 = DM(-8, I3);
      F2 = F0 - F13, F1 = DM(-24, I0);
      F2 = F7 * F2, F7 = DM(5, I3);
      F15 = F15 * F5, F13 = DM(4, I3);
      COMP(F4, F14);
      IF LE F2 = PASS F14;
      F2 = F12 * F2, F10 = DM(-32, I0);
      F7 = F2 * F7, F12 = ABS F10, F8 = DM(-21, I3);
      F2 = F0 - F15, F3 = DM(0, I3);
      F2 = F5 * F2, F15 = DM(-16, I0);
      F10 = F7 * F2, F2 = DM(-4, I3);
      F13 = F1 * F13, F7 = DM(-8, I0);
      F10 = F3 * F6, F3 = F10 + F13, F5 = DM(-1, I3);
      F4 = F10 - F8, F1 = DM(2, I3);
      COMP(F12, F2);
      IF LE F3 = PASS F13;
      F13 = F3 + F15, F12 = DM(-5, I3);
      F15 = F1 * F4, F9 = F9 + F13, F2 = DM(1, I3);
      F12 = F2 * F4, F10 = MAX(F9, F12), F2 = DM(7, I3);
      F9 = F2 * F7, F4 = F8 + F12, F1 = DM(6, I3);
      F12 = F1 * F7, F1 = F8 + F15, F6 = DM(0, I1);
      F11 = F11 * F5, DM(-20, I3) = F6;
      F5 = MAX(F4, F1);
      F8 = MIN(F5, F14);
      F6 = F13 + F9, DM(-21, I3) = F8;
      F13 = F11 + F12, DM(-24, I0) = F6;
      F14 = MIN(F10, F0), DM(-16, I0) = F13;
      DM(0, I2) = R14;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_mist1.;
wr_uslt_sub_k_mist1.:
      R11 = DM(-32, I2);
      R14 = DM(-19, I3);
      F6 = F11 - F14, F1 = DM(8, I3);
      F9 = F6 * F1, F10 = DM(-32, I1);
      F14 = F14 + F9, F7 = DM(9, I0);
      F3 = F11 - F14, F11 = DM(-8, I1);
      F10 = F3 * F7, F15 = ABS F10, F3 = DM(0, I2);
      F5 = F14 + F10, F8 = DM(-16, I1);
      F0 = F3 * F5, F2 = F11 + F15, F4 = DM(3, I3);
      F1 = F14 * F2, DM(-19, I3) = F5;
      F7 = F1 * F4, F3 = DM(7, I3);
      F14 = F7 * F3, F6 = DM(10, I0);
      F3 = F0 * F6, F6 = F8 + F14, F4 = DM(11, I0);
      F12 = F3 * F4, DM(-16, I1) = F6;
      DM(0, I2) = R12;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_mist0.;
wr_uslt_sub_k_mist0.:
      R12 = DM(-19, I3);
      R8 = DM(-32, I2);
      F5 = F8 - F12, F10 = DM(-32, I1);
      F9 = ABS F10, F10 = DM(-8, I1);
      F1 = F9 + F10, F3 = DM(8, I3);
      F9 = F5 * F3, F15 = DM(-16, I1);
      F4 = F12 + F9, F2 = DM(3, I3);
      F6 = F4 * F1, F0 = DM(7, I3);
      F7 = F6 * F2, DM(-19, I3) = F4;
      F9 = F7 * F0;
      F5 = F15 + F9;
      DM(-16, I1) = R5;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_drive1.;
wr_uslt_sub_k_drive1.:
      R5 = DM(-16, I3);
      R2 = DM(24, I2);
      F0 = F5 * F2, F5 = DM(25, I2);
      F12 = F0 * F5, F4 = DM(-15, I3);
      F0 = F4 * F2, DM(-24, I2) = F12;
      F3 = F0 * F5, F4 = DM(-14, I3);
      F0 = F4 * F2, DM(-23, I2) = F3;
      F13 = F0 * F5, F6 = DM(-13, I3);
      F1 = F6 * F2, DM(-22, I2) = F13;
      F10 = F1 * F5;
      DM(-21, I2) = R10;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_drive0.;
wr_uslt_sub_k_drive0.:
      R5 = DM(-24, I3);
      R2 = DM(24, I2);
      F0 = F5 * F2, F5 = DM(25, I2);
      F12 = F0 * F5, F4 = DM(-23, I3);
      F0 = F4 * F2, DM(-24, I2) = F12;
      F3 = F0 * F5, F4 = DM(-22, I3);
      F0 = F4 * F2, DM(-23, I2) = F3;
      F13 = F0 * F5, F6 = DM(-21, I3);
      F1 = F6 * F2, DM(-22, I2) = F13;
      F10 = F1 * F5;
      DM(-21, I2) = R10;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_ply4b1.;
wr_uslt_sub_k_ply4b1.:
      R10 = DM(6, I2);
      R12 = DM(0, I0);
      F6 = F10 - F12, F7 = DM(0, I2);
      F9 = F6 * F7, F13 = DM(2, I2);
      F9 = F12 + F9, F15 = DM(3, I2);
      F0 = F9 - F13, F10 = DM(1, I2);
      F5 = F10 - F15, F4 = DM(8, I3);
      F11 = F0 * F4, F3 = DM(11, I3);
      F11 = F3 * F5, F14 = F11 + F13, F0 = DM(9, I3);
      F8 = F15 + F11, F6 = DM(12, I3);
      F15 = F14 * F0, F11 = DM(13, I3);
      F2 = F8 + F15, F1 = DM(17, I3);
      F5 = F2 * F6, DM(26, I3) = F9;
      F13 = ABS F5, DM(27, I3) = F15;
      F5 = F13 + F11, DM(28, I3) = F2;
      F5 = F5 * F5, DM(29, I3) = F8;
      F5 = F5 * F5, DM(30, I3) = F14;
      R13 = R1 - R5, DM(31, I3) = F5;
      F9 = F5 * F13, F1 = DM(15, I3);
      F9 = F1 - F9, F15 = DM(1, I0);
      F9 = F13 * F9;
      F13 = F12 - F15;
      F12 = F5 * F9;
      F13 = F13 * F7;
      F12 = F1 - F12;
      F12 = F9 * F12;
      F9 = F15 + F13;
      F13 = F9 - F14;
      F7 = F5 * F12;
      F7 = F1 - F7, F15 = DM(14, I3);
      F1 = F10 - F8;
      F13 = F13 * F4;
      F1 = F1 * F3, F4 = DM(-24, I3);
      F7 = F12 * F7;
      F13 = F14 + F13;
      F12 = F13 * F0, DM(30, I3) = F9;
      COMP(F5, F15);
      IF LE F7 = PASS F15;
      F14 = F8 + F1, DM(31, I3) = F13;
      F8 = F2 * F7, F5 = ABS F8, F2 = DM(19, I3);
      F1 = F15 - F7, DM(28, I3) = F8;
      F7 = F14 + F12, DM(29, I3) = F5;
      F4 = F4 * F1, F1 = DM(18, I3);
      F9 = F7 * F6, F0 = DM(-28, I3);
      F9 = F2 * F5, F5 = ABS F9;
      F4 = F1 * F4, F9 = MIN(F9, F15), DM(29, I3) = F12;
      F4 = F8 + F4, F8 = DM(-8, I3);
      F9 = MAX(F9, F0), DM(28, I3) = F7;
      F5 = F5 + F11, F12 = DM(27, I3);
      F4 = F4 * F9, F9 = DM(17, I3);
      F5 = F5 * F5, F11 = DM(-16, I3);
      F5 = F5 * F5, F0 = DM(16, I3);
      F8 = F4 + F8, F4 = DM(26, I3);
      F8 = F8 - F12, F12 = DM(15, I3);
      R7 = R9 - R5, DM(27, I3) = F14;
      F8 = MAX(F8, F0);
      F0 = F5 * F7;
      F4 = F11 + F4;
      F0 = F12 - F0, DM(-16, I3) = F4;
      F0 = F0 * F7, F8 = MIN(F8, F12), F11 = DM(1, I0);
      F4 = F5 * F0, DM(0, I1) = F8;
      F7 = F12 - F4, F8 = DM(2, I0);
      F0 = F0 * F7, F7 = F10 - F14, DM(26, I3) = F5;
      F4 = F11 - F8, F11 = DM(0, I2);
      F4 = F4 * F11, F10 = DM(8, I3);
      F4 = F8 + F4;
      F11 = F5 * F0, F8 = DM(9, I3);
      F9 = F4 - F13;
      F9 = F9 * F10;
      F9 = F3 * F7, F13 = F9 + F13;
      F7 = F12 - F11, DM(31, I3) = F4;
      F0 = F0 * F7, F11 = F9 + F14, F7 = DM(-23, I3);
      F9 = F13 * F8;
      COMP(F5, F15);
      IF LE F0 = PASS F15;
      F5 = F11 + F9, DM(26, I3) = F13;
      F4 = F15 - F0;
      F14 = ABS F14, F8 = DM(28, I3);
      F7 = F7 * F4, DM(27, I3) = F9;
      F14 = F14 * F2, F4 = DM(-28, I3);
      F9 = F5 * F6, F2 = DM(13, I3);
      F9 = F1 * F7, F7 = ABS F9, F6 = DM(-7, I3);
      F14 = MIN(F14, F15);
      F0 = F8 * F0;
      F8 = MAX(F14, F4), DM(28, I3) = F5;
      F0 = F0 + F9, F9 = DM(17, I3);
      F7 = F7 + F2, F14 = DM(29, I3);
      F7 = F7 * F7, F2 = DM(-15, I3);
      F8 = F0 * F8, F0 = DM(16, I3);
      F7 = F7 * F7, F4 = DM(30, I3);
      F8 = F8 + F6;
      R6 = R9 - R7;
      F8 = F8 - F14;
      F8 = MAX(F8, F0), DM(29, I3) = F11;
      F14 = F7 * F6;
      F4 = F2 + F4;
      F2 = MIN(F8, F12), DM(-15, I3) = F4;
      F8 = F12 - F14, DM(1, I1) = F2;
      F2 = F6 * F8, F14 = DM(3, I0);
      F6 = F7 * F2, F8 = DM(2, I0);
      F4 = F8 - F14, DM(30, I3) = F7;
      F6 = F12 - F6, F8 = DM(0, I2);
      F8 = F4 * F8, F4 = DM(1, I2);
      F2 = F2 * F6, F8 = F8 + F14;
      F6 = F2 * F7, F14 = F8 - F13;
      F4 = F4 - F11, F0 = DM(9, I3);
      F6 = F12 - F6;
      F6 = F2 * F6, F2 = ABS F11;
      F10 = F14 * F10, F14 = DM(-22, I3);
      F13 = F3 * F4, F4 = F10 + F13, F3 = DM(19, I3);
      F13 = F0 * F4, F10 = F11 + F13, DM(26, I3) = F8;
      COMP(F7, F15);
      IF LE F6 = PASS F15;
      F7 = F10 + F13, DM(29, I3) = F4;
      F0 = F15 - F6, DM(30, I3) = F13;
      F11 = F2 * F3, F2 = DM(12, I3);
      F11 = F2 * F7, F2 = MIN(F11, F15), F4 = DM(-28, I3);
      F14 = F14 * F0, F0 = DM(13, I3);
      F6 = F5 * F6, F5 = DM(-6, I3);
      F14 = F14 * F1, DM(28, I3) = F7;
      F11 = ABS F11;
      F6 = F6 + F14;
      F2 = MAX(F2, F4), F14 = DM(27, I3);
      F0 = F11 + F0, F11 = DM(16, I3);
      F0 = F0 * F0, F8 = DM(-14, I3);
      F6 = F6 * F2;
      F5 = F6 + F5, F6 = DM(31, I3);
      F2 = F0 * F0;
      R0 = R9 - R2;
      F9 = F5 - F14;
      F9 = MAX(F9, F11), DM(27, I3) = F10;
      F14 = F2 * F0;
      F5 = F12 - F14;
      F5 = F0 * F5, F0 = MIN(F9, F12);
      F8 = F8 + F6, DM(2, I1) = F0;
      F14 = F2 * F5, DM(-14, I3) = F8;
      F0 = F12 - F14, F6 = DM(-21, I3);
      F5 = F0 * F5, F8 = ABS F10;
      F14 = F2 * F5, DM(31, I3) = F8;
      F0 = F12 - F14;
      F9 = F5 * F0;
      COMP(F2, F15);
      IF LE F9 = PASS F15;
      F0 = F15 - F9;
      F5 = F6 * F0;
      F8 = F8 * F3, F14 = DM(-5, I3);
      F8 = F1 * F5, F6 = MIN(F8, F15);
      F15 = F7 * F9, F9 = DM(-13, I3);
      F1 = F15 + F8, F15 = DM(26, I3);
      F7 = MAX(F6, F4), DM(3, I2) = F10;
      F8 = F1 * F7, F9 = F9 + F15, F7 = DM(29, I3);
      F10 = F8 + F14, DM(2, I2) = F7;
      F10 = F10 - F13, DM(-13, I3) = F9;
      F8 = MAX(F10, F11), F2 = DM(3, I0);
      F8 = MIN(F8, F12), DM(6, I2) = F2;
      DM(3, I1) = R8;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_ply4f1.;
wr_uslt_sub_k_ply4f1.:
      R8 = DM(0, I0);
      R11 = DM(6, I2);
      F1 = F11 - F8, F4 = DM(0, I2);
      F15 = F1 * F4, F11 = DM(1, I0);
      F9 = F8 + F15, F14 = DM(2, I2);
      F2 = F8 - F11, F7 = DM(8, I3);
      F12 = F2 * F4, F3 = F9 - F14, F13 = DM(-8, I3);
      F8 = F3 * F7, F10 = F11 + F12, F12 = DM(-24, I3);
      F14 = F14 + F8, F1 = DM(9, I3);
      F2 = F10 - F14, F15 = DM(-16, I3);
      F8 = F12 + F13, F13 = DM(-23, I3);
      F9 = F2 * F7, F15 = F9 + F15, F0 = DM(-7, I3);
      F12 = F14 * F1, F6 = DM(16, I3);
      F8 = F8 - F12, F12 = DM(15, I3);
      F14 = F14 + F9, DM(-16, I3) = F15;
      F9 = MAX(F8, F6), F8 = DM(-22, I3);
      F15 = F14 * F1, F5 = DM(-6, I3);
      F3 = F13 + F0, F13 = DM(-15, I3);
      F2 = MIN(F9, F12), DM(26, I3) = F10;
      F9 = F3 - F15, DM(0, I1) = F2;
      F9 = MAX(F9, F6), F15 = DM(2, I0);
      F2 = F11 - F15;
      F11 = F2 * F4, F3 = F10 + F13;
      F11 = F15 + F11, DM(-15, I3) = F3;
      F3 = F11 - F14, F13 = DM(-21, I3);
      F10 = F3 * F7, F2 = MIN(F9, F12), F9 = DM(-5, I3);
      F14 = F14 + F10, DM(1, I1) = F2;
      F8 = F8 + F5, F10 = DM(3, I0);
      F0 = F15 - F10, F15 = DM(-14, I3);
      F13 = F0 * F4, F9 = F9 + F13, F5 = DM(-13, I3);
      F13 = F10 + F13, DM(6, I2) = F10;
      F3 = F13 - F14;
      F10 = F3 * F7, F15 = F11 + F15;
      F11 = F14 * F1, DM(-14, I3) = F15;
      F11 = F8 - F11;
      F4 = F14 + F10;
      F11 = MAX(F11, F6), DM(2, I2) = F4;
      F14 = F1 * F4, F11 = MIN(F11, F12);
      F10 = F9 - F14, DM(2, I1) = F11;
      F9 = MAX(F10, F6);
      F11 = MIN(F9, F12);
      F5 = F5 + F13, DM(3, I1) = F11;
      DM(-13, I3) = R5;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_ply4b0.;
wr_uslt_sub_k_ply4b0.:
      R8 = DM(6, I2);
      R9 = DM(0, I0);
      F0 = F8 - F9, F7 = DM(0, I2);
      F13 = F0 * F7, F14 = DM(2, I2);
      F11 = F9 + F13, F12 = DM(3, I2);
      F5 = F11 - F14, F4 = DM(8, I3);
      F10 = F5 * F4, F15 = DM(4, I2);
      F14 = F14 + F10, F10 = DM(1, I2);
      F1 = F10 - F12, F2 = DM(9, I3);
      F13 = F14 * F2, F5 = DM(5, I2);
      F15 = F13 - F15, F3 = DM(10, I3);
      F8 = F5 * F3, F6 = DM(11, I3);
      F8 = F1 * F6, F15 = F8 + F15, F5 = DM(12, I3);
      F8 = F12 + F8, F12 = DM(13, I3);
      F0 = F8 - F15, DM(26, I3) = F11;
      F1 = F0 * F5, DM(27, I3) = F13;
      F1 = ABS F1, DM(28, I3) = F0;
      F1 = F1 + F12, DM(29, I3) = F15;
      F1 = F1 * F1, DM(30, I3) = F8;
      F1 = F1 * F1, DM(31, I3) = F14;
      R11 = DM(1, I0);
      F9 = F9 - F11, F0 = DM(17, I3);
      F9 = F9 * F7, F12 = DM(15, I3);
      R7 = R0 - R1;
      F9 = F11 + F9;
      F0 = F1 * F7, F11 = F9 - F14;
      F0 = F12 - F0;
      F11 = F11 * F4;
      F7 = F0 * F7, F14 = F11 + F14;
      F11 = F1 * F7, DM(31, I3) = F9;
      F0 = F12 - F11;
      F11 = F10 - F8;
      F9 = F14 * F2;
      F7 = F0 * F7, F13 = F9 - F13;
      F0 = F15 * F3, DM(27, I3) = F9;
      F9 = F1 * F7, F3 = ABS F8, F2 = DM(14, I3);
      F11 = F11 * F6, F10 = DM(-24, I3);
      F13 = F13 + F0, F0 = DM(13, I3);
      F8 = F8 + F11;
      F11 = F8 - F13, DM(30, I3) = F14;
      F9 = F12 - F9, F6 = DM(28, I3);
      F15 = F11 * F5, F4 = DM(19, I3);
      F7 = F7 * F9, F9 = DM(18, I3);
      F15 = ABS F15, F5 = DM(1, I0);
      COMP(F1, F2);
      IF LE F7 = PASS F2;
      F1 = F15 + F0, F15 = DM(17, I3);
      F0 = F2 - F7;
      F1 = F1 * F1, F14 = DM(0, I2);
      F1 = F1 * F1;
      F0 = F10 * F0, F10 = DM(-28, I3);
      F6 = F6 * F7;
      F7 = F3 * F4, DM(28, I3) = F11;
      F0 = F0 * F9, F3 = DM(-8, I3);
      F7 = MIN(F7, F2);
      R11 = R15 - R1, F9 = DM(30, I3);
      F0 = F6 + F0, F6 = DM(8, I3);
      F7 = MAX(F7, F10), F15 = DM(29, I3);
      F7 = F0 * F7;
      F0 = F1 * F11, F10 = DM(-16, I3);
      F0 = F12 - F0, F4 = DM(16, I3);
      F7 = F7 + F3, F3 = DM(1, I2);
      F15 = F15 + F7;
      F7 = F11 * F0;
      F0 = F1 * F7, DM(29, I3) = F13;
      F11 = MAX(F15, F4), F15 = DM(9, I3);
      F4 = F3 - F8, F2 = DM(11, I3);
      F11 = F2 * F4, F4 = MIN(F11, F12), F3 = DM(26, I3);
      F0 = F12 - F0, F2 = DM(10, I3);
      F3 = F10 + F3, DM(0, I1) = F4;
      F10 = F13 * F2, F4 = DM(2, I0);
      F5 = F5 - F4, DM(26, I3) = F1;
      F5 = F5 * F14, DM(-16, I3) = F3;
      F3 = F4 + F5, F5 = DM(27, I3);
      F2 = F3 - F9, F13 = DM(12, I3);
      F2 = F2 * F6;
      F2 = F9 + F2;
      F9 = F2 * F15, DM(30, I3) = F3;
      F5 = F9 - F5, F3 = DM(13, I3);
      F7 = F7 * F0, DM(27, I3) = F9;
      F0 = F1 * F7, F9 = ABS F8, F15 = DM(14, I3);
      F5 = F5 + F10, F10 = DM(-23, I3);
      F8 = F8 + F11, F11 = DM(19, I3);
      F6 = F8 - F5;
      F0 = F12 - F0;
      F12 = F6 * F13, F14 = DM(18, I3);
      F0 = F7 * F0, F7 = DM(28, I3);
      F12 = ABS F12;
      F12 = F12 + F3;
      COMP(F1, F15);
      IF LE F0 = PASS F15;
      F1 = F15 - F0, DM(26, I3) = F6;
      F12 = F12 * F12, F6 = DM(0, I2);
      F9 = F9 * F11, F3 = DM(17, I3);
      F9 = F0 * F7, F7 = MIN(F9, F15);
      F0 = F10 * F1, F10 = DM(-7, I3);
      F1 = F12 * F12, DM(28, I3) = F5;
      F12 = F0 * F14, F0 = DM(-28, I3);
      F9 = F9 + F12, F12 = DM(15, I3);
      R14 = R3 - R1;
      F3 = F1 * F14, F11 = DM(29, I3);
      F7 = MAX(F7, F0), F15 = DM(8, I3);
      F7 = F9 * F7, F9 = DM(16, I3);
      F3 = F12 - F3, F0 = DM(-15, I3);
      F7 = F7 + F10;
      F3 = F14 * F3;
      F10 = F11 + F7, F11 = DM(31, I3);
      F10 = MAX(F10, F9);
      F7 = MIN(F10, F12), F10 = DM(9, I3);
      F14 = F1 * F3, DM(29, I3) = F7;
      F0 = F0 + F11, DM(1, I1) = F7;
      F7 = F12 - F14, F14 = DM(3, I0);
      F11 = F4 - F14, DM(31, I3) = F1;
      F11 = F11 * F6, DM(-15, I3) = F0;
      F4 = F3 * F7, F11 = F11 + F14, F0 = DM(1, I2);
      F6 = F11 - F2, F7 = DM(11, I3);
      F15 = F6 * F15, F3 = DM(27, I3);
      F6 = F2 + F15, F2 = DM(10, I3);
      F10 = F6 * F10, DM(29, I3) = F11;
      F0 = F0 - F8;
      F15 = F0 * F7, F0 = DM(14, I3);
      F15 = F2 * F5, F7 = F8 + F15, F2 = DM(-22, I3);
      F3 = F10 - F3, F14 = DM(13, I3);
      F8 = F1 * F4, F11 = ABS F8, DM(27, I3) = F6;
      F15 = F3 + F15, F3 = DM(19, I3);
      F6 = F7 - F15;
      F8 = F12 - F8, F9 = DM(18, I3);
      F4 = F4 * F8;
      F8 = F6 * F13, F13 = DM(26, I3);
      F8 = ABS F8, F5 = DM(17, I3);
      COMP(F1, F0);
      IF LE F4 = PASS F0;
      F1 = F8 + F14, F14 = DM(-28, I3);
      F8 = F0 - F4, DM(31, I3) = F10;
      F1 = F1 * F1, F10 = DM(-6, I3);
      F11 = F11 * F3;
      F2 = F2 * F8;
      F1 = F1 * F1, F8 = DM(28, I3);
      F2 = F2 * F9;
      F11 = MIN(F11, F0), F9 = DM(-14, I3);
      F13 = F13 * F4, F4 = DM(16, I3);
      R5 = R5 - R1, DM(26, I3) = F15;
      F11 = F1 * F5, F15 = MAX(F11, F14), F3 = DM(30, I3);
      F2 = F13 + F2;
      F15 = F2 * F15;
      F13 = F15 + F10;
      F2 = F12 - F11;
      F5 = F2 * F5, F11 = F8 + F13;
      F13 = F1 * F5;
      F10 = MAX(F11, F4);
      F9 = F9 + F3;
      F3 = F12 - F13, DM(-14, I3) = F9;
      F5 = F3 * F5, F9 = MIN(F10, F12), F3 = DM(-21, I3);
      F13 = F1 * F5, DM(2, I1) = F9;
      F2 = F12 - F13, F11 = DM(19, I3);
      F15 = F5 * F2, F2 = DM(18, I3);
      COMP(F1, F0);
      IF LE F15 = PASS F0;
      F1 = ABS F7, F9 = DM(-5, I3);
      F5 = F0 - F15, F8 = DM(26, I3);
      F5 = F3 * F5, F13 = DM(-13, I3);
      F10 = F1 * F11, F11 = DM(29, I3);
      F11 = F2 * F5, F5 = F11 + F13, F3 = DM(31, I3);
      F10 = MIN(F10, F0), DM(4, I2) = F3;
      F13 = F6 * F15, DM(5, I2) = F8;
      F3 = MAX(F10, F14), DM(-13, I3) = F5;
      F5 = F13 + F11, DM(3, I2) = F7;
      F14 = F5 * F3, F13 = DM(27, I3);
      F14 = F14 + F9, DM(2, I2) = F13;
      F11 = F8 + F14, F1 = DM(3, I0);
      F9 = MAX(F11, F4), DM(6, I2) = F1;
      F4 = MIN(F9, F12);
      DM(3, I1) = R4;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_ply4f0.;
wr_uslt_sub_k_ply4f0.:
      R8 = DM(6, I2);
      R10 = DM(0, I0);
      F4 = F8 - F10, F7 = DM(0, I2);
      F13 = F4 * F7, F14 = DM(2, I2);
      F11 = F10 + F13, F6 = DM(8, I3);
      F1 = F11 - F14, F15 = DM(1, I0);
      F10 = F1 * F6, F1 = F10 - F15, F4 = DM(5, I2);
      F10 = F1 * F7, F12 = F10 + F14, F5 = DM(9, I3);
      F13 = F12 * F5, F14 = DM(4, I2);
      F8 = F13 - F14, F0 = DM(10, I3);
      F14 = F0 * F4, F9 = F10 + F15, F10 = DM(-24, I3);
      F4 = F8 + F14, F14 = DM(-8, I3);
      F14 = F0 * F4, F10 = F10 + F14, F2 = DM(16, I3);
      F10 = F4 + F10, F4 = DM(-16, I3);
      F1 = F9 - F12, DM(26, I3) = F14;
      F10 = MAX(F10, F2), DM(27, I3) = F9;
      F8 = F1 * F6, F1 = DM(15, I3);
      F4 = F4 + F11, DM(28, I3) = F13;
      F10 = MIN(F10, F1), DM(-16, I3) = F4;
      F12 = F12 + F8, DM(0, I1) = F10;
      F10 = F12 * F5, F11 = DM(2, I0);
      F3 = F15 - F11, F15 = DM(-23, I3);
      F13 = F3 * F7, F8 = F10 - F13, F3 = DM(-7, I3);
      F15 = F15 + F3, DM(29, I3) = F10;
      F4 = F8 + F14, F14 = DM(-15, I3);
      F8 = F0 * F4, F13 = F11 + F13, DM(30, I3) = F12;
      F4 = F4 + F15, DM(31, I3) = F8;
      F3 = F13 - F12, DM(28, I3) = F4;
      F9 = F3 * F6, F14 = F9 + F14, DM(26, I3) = F13;
      F15 = MAX(F4, F2), DM(-15, I3) = F14;
      F3 = MIN(F15, F1), F14 = DM(-6, I3);
      F12 = F12 + F9, DM(1, I1) = F3;
      F9 = F12 * F5, F15 = DM(3, I0);
      F3 = F11 - F15, F11 = DM(-22, I3);
      F11 = F3 * F7, F14 = F11 + F14, F4 = DM(-14, I3);
      F3 = F9 - F10, DM(27, I3) = F12;
      F10 = F3 + F8, F8 = DM(-5, I3);
      F11 = F15 + F11, DM(28, I3) = F9;
      F7 = F10 + F14, DM(30, I3) = F11;
      F3 = F11 - F12, DM(29, I3) = F10;
      F7 = MAX(F7, F2), DM(31, I3) = F3;
      F3 = F3 * F6, F14 = DM(-21, I3);
      F4 = F4 + F13, DM(6, I2) = F15;
      F13 = MIN(F7, F1), DM(-14, I3) = F4;
      F3 = F12 + F3, DM(2, I1) = F13;
      F8 = F3 * F5, F12 = F8 + F14, DM(2, I2) = F3;
      F13 = F8 - F9, DM(4, I2) = F8;
      F9 = F10 * F0, F14 = DM(-13, I3);
      F10 = F13 + F9;
      F8 = F10 + F12, DM(5, I2) = F10;
      F10 = MAX(F8, F2);
      F5 = F14 + F11;
      F8 = MIN(F10, F1), DM(-13, I3) = F5;
      DM(3, I1) = R8;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_ply1b1.;
wr_uslt_sub_k_ply1b1.:
      R13 = DM(0, I0);
      R11 = DM(6, I2);
      F7 = F11 - F13, F5 = DM(0, I2);
      F10 = F7 * F5, F12 = DM(2, I2);
      F10 = F13 + F10, F15 = DM(3, I2);
      F7 = F10 - F12, F3 = DM(8, I3);
      F8 = F7 * F3, F11 = DM(1, I2);
      F1 = F11 - F15, F5 = DM(11, I3);
      F9 = F1 * F5, F2 = F8 + F12, F5 = DM(9, I3);
      F12 = F2 * F5, F11 = F9 + F15, F5 = DM(12, I3);
      F3 = F11 + F12, F8 = DM(13, I3);
      F9 = F3 * F5, F14 = DM(17, I3);
      F15 = ABS F9, F9 = DM(15, I3);
      F4 = F15 + F8, F15 = DM(14, I3);
      F0 = F4 * F4, F7 = DM(26, I3);
      F5 = F0 * F0, F1 = DM(19, I3);
      R0 = R14 - R5, F6 = DM(18, I3);
      F14 = F0 * F5, F4 = ABS F11;
      F8 = F1 * F4, F4 = F9 - F14, F14 = DM(-28, I3);
      F1 = F0 * F4, F8 = MIN(F8, F15), F4 = DM(27, I3);
      F14 = F1 * F5, F0 = MAX(F8, F14), F8 = DM(12, I2);
      F14 = F9 - F14, F13 = DM(16, I3);
      F1 = F1 * F14, F14 = DM(28, I3);
      F14 = F1 * F5, F10 = F10 + F14, DM(3, I2) = F11;
      F14 = F9 - F14, DM(28, I3) = F10;
      F1 = F1 * F14, DM(2, I2) = F2;
      COMP(F5, F15);
      IF LE F1 = PASS F15;
      F2 = F15 - F1, F11 = DM(0, I0);
      F2 = F7 * F2, DM(6, I2) = F11;
      F14 = F3 * F1;
      F10 = F2 * F6;
      F6 = F14 + F10;
      F14 = F6 * F0;
      F14 = F14 + F8;
      F11 = F14 + F4;
      F8 = F11 - F12;
      F10 = MAX(F8, F13);
      F10 = MIN(F10, F9);
      DM(0, I1) = R10;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_ply1f1.;
wr_uslt_sub_k_ply1f1.:
      R12 = DM(0, I0);
      R9 = DM(6, I2);
      F3 = F9 - F12, F13 = DM(2, I2);
      R7 = DM(0, I2);
      F11 = F3 * F7, F14 = DM(26, I3);
      F11 = F12 + F11, F10 = DM(12, I2);
      F7 = F11 - F13, F15 = DM(27, I3);
      F10 = F14 + F10, F1 = DM(8, I3);
      F9 = F1 * F7, F10 = F10 + F15, F7 = DM(9, I3);
      F2 = F13 + F9, F14 = DM(28, I3);
      F14 = F2 * F7, F4 = F11 + F14, F13 = DM(15, I3);
      F9 = F10 - F14, F14 = DM(16, I3);
      F11 = MAX(F9, F14), DM(2, I2) = F2;
      F9 = MIN(F11, F13), DM(28, I3) = F4;
      DM(6, I2) = R12;
      DM(0, I1) = R9;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_ply1b0.;
wr_uslt_sub_k_ply1b0.:
      R12 = DM(0, I0);
      R10 = DM(6, I2);
      F2 = F10 - F12, F15 = DM(2, I2);
      R5 = DM(0, I2);
      F11 = F2 * F5, F6 = DM(9, I3);
      F8 = F12 + F11, F0 = DM(8, I3);
      F4 = F8 - F15, F14 = DM(3, I2);
      F9 = F4 * F0, F13 = DM(4, I2);
      F1 = F15 + F9, F2 = DM(10, I3);
      F9 = F1 * F6, F11 = DM(1, I2);
      F15 = F9 - F13, F6 = DM(5, I2);
      F10 = F2 * F6, F5 = F11 - F14, F3 = DM(11, I3);
      F10 = F3 * F5, F13 = F10 + F15, F6 = DM(12, I3);
      F11 = F14 + F10, F14 = DM(13, I3);
      F2 = F11 - F13, F0 = DM(17, I3);
      F3 = F2 * F6, F6 = ABS F11, F10 = DM(15, I3);
      F4 = ABS F3, F15 = DM(14, I3);
      F3 = F4 + F14, DM(2, I2) = F1;
      F1 = F3 * F3, DM(4, I2) = F9;
      F5 = F1 * F1, F1 = DM(26, I3);
      R0 = R0 - R5, DM(3, I2) = F11;
      F14 = F5 * F0, DM(6, I2) = F12;
      F7 = F10 - F14, DM(5, I2) = F13;
      F3 = F0 * F7, F4 = DM(18, I3);
      F12 = F5 * F3, F0 = DM(19, I3);
      F11 = F0 * F6, F7 = F10 - F12, F12 = DM(-28, I3);
      F3 = F3 * F7, F11 = MIN(F11, F15), F9 = DM(27, I3);
      F12 = F3 * F5, F0 = MAX(F11, F12), F11 = DM(12, I2);
      F6 = F10 - F12, F12 = DM(28, I3);
      F7 = F3 * F6, F12 = F8 + F12, F14 = DM(16, I3);
      COMP(F5, F15);
      IF LE F7 = PASS F15;
      F6 = F15 - F7, DM(28, I3) = F12;
      F1 = F1 * F6;
      F15 = F1 * F4;
      F8 = F2 * F7;
      F5 = F8 + F15;
      F12 = F5 * F0;
      F15 = F12 + F11;
      F8 = F15 + F9;
      F8 = F13 + F8;
      F9 = MAX(F8, F14);
      F5 = MIN(F9, F10);
      DM(0, I1) = R5;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_ply1f0.;
wr_uslt_sub_k_ply1f0.:
      R12 = DM(0, I0);
      R11 = DM(6, I2);
      F7 = F11 - F12, F13 = DM(2, I2);
      R1 = DM(0, I2);
      F10 = F7 * F1, F15 = DM(26, I3);
      F9 = F12 + F10, F1 = DM(8, I3);
      F7 = F9 - F13, F14 = DM(4, I2);
      F8 = F7 * F1, F4 = DM(9, I3);
      F2 = F13 + F8, F6 = DM(5, I2);
      F10 = F2 * F4, F3 = DM(10, I3);
      F13 = F3 * F6, F11 = F10 - F14, F7 = DM(12, I2);
      F15 = F15 + F7, F14 = DM(27, I3);
      F8 = F11 + F13, F5 = DM(28, I3);
      F13 = F15 + F14, F14 = DM(16, I3);
      F11 = F8 + F13, F13 = DM(15, I3);
      F11 = MAX(F11, F14), DM(2, I2) = F2;
      F11 = MIN(F11, F13), DM(4, I2) = F10;
      F4 = F5 + F9, DM(0, I1) = F11;
      DM(5, I2) = R8;
      DM(6, I2) = R12;
      DM(28, I3) = R4;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_mix.;
wr_uslt_sub_k_mix.:
      R4 = DM(-16, I2);
      R3 = DM(21, I2);
      F5 = F4 * F3, F4 = DM(-16, I3);
      R2 = DM(22, I2);
      F10 = F5 * F2, F0 = DM(20, I2);
      F12 = F4 * F0, F14 = DM(0, I2);
      F9 = F12 + F10, F5 = DM(-15, I2);
      F4 = F3 * F5, F10 = F9 + F14, F7 = DM(-15, I3);
      F14 = F7 * F0, F13 = DM(23, I2);
      F9 = F4 * F2, F12 = DM(1, I2);
      F8 = F14 + F9, F6 = DM(-14, I2);
      F6 = F3 * F6, F11 = F8 + F12, DM(-16, I2) = F13;
      F9 = F6 * F2, DM(-16, I3) = F10;
      R7 = DM(-14, I3);
      F15 = F7 * F0, F14 = DM(2, I2);
      F10 = F15 + F9, F7 = DM(-13, I2);
      F4 = F3 * F7, F1 = F10 + F14, DM(-15, I2) = F13;
      F9 = F4 * F2, DM(-15, I3) = F11;
      R4 = DM(-13, I3);
      F15 = F4 * F0, F12 = DM(3, I2);
      F9 = F15 + F9, DM(-14, I2) = F13;
      F4 = F9 + F12, DM(-14, I3) = F1;
      DM(-13, I2) = R13;
      DM(-13, I3) = R4;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_body.;
wr_uslt_sub_k_body.:
      R1 = DM(0, I1);
      R3 = DM(6, I1);
      R4 = DM(3, I1);
      F13 = F4 * F1, F6 = DM(7, I1);
      F10 = F6 * F3, F0 = DM(1, I1);
      F15 = F4 * F0, F2 = DM(5, I1);
      F9 = F6 * F2, F7 = DM(2, I1);
      F11 = F7 * F0, F14 = DM(-16, I2);
      F8 = F1 * F7, F0 = F11 + F13, F5 = DM(8, I1);
      F12 = F5 * F2, F1 = DM(4, I1);
      F13 = F3 * F5, F2 = F10 + F12, F3 = DM(9, I1);
      F11 = F14 + F0, F12 = DM(-16, I3);
      F10 = F11 + F2;
      F11 = F12 * F1, DM(-16, I2) = F10;
      F13 = F2 * F6, F9 = F9 - F13;
      F14 = F0 * F7, F15 = F8 - F15;
      F12 = F12 * F3, F8 = DM(-15, I2);
      F15 = F2 * F5, F2 = F11 + F15;
      F10 = F2 * F4, F9 = F9 + F12;
      F11 = F5 * F9, DM(26, I2) = F2;
      F9 = F6 * F9, DM(27, I2) = F0;
      F9 = F9 - F15, F15 = DM(-15, I3);
      F12 = F0 * F4, F0 = F11 + F13;
      F11 = F2 * F7, F2 = F10 + F14;
      F10 = F8 + F2;
      F13 = F15 * F3;
      F8 = F2 * F7, F14 = F11 - F12;
      F11 = F0 * F6, F12 = F9 + F13;
      F13 = F10 + F0, F10 = DM(-14, I2);
      F9 = F15 * F1, DM(-15, I2) = F13;
      F14 = F2 * F4, F2 = F9 + F14;
      F13 = F4 * F2;
      F8 = F2 * F7, F2 = F8 + F13;
      F15 = F5 * F12, F9 = DM(-14, I3);
      F13 = F0 * F5, F0 = F11 + F15;
      F15 = F9 * F1, DM(28, I2) = F8;
      F11 = F10 + F2, DM(29, I2) = F15;
      F10 = F6 * F12, DM(30, I2) = F2;
      F12 = F2 * F7, F10 = F10 - F13, DM(31, I2) = F14;
      F14 = F0 * F6, F8 = F8 - F14, DM(27, I2) = F12;
      F13 = F2 * F4, F2 = F8 + F15;
      F11 = F11 + F0;
      F15 = F9 * F3, DM(-14, I2) = F11;
      F11 = F2 * F7, F10 = F10 + F15, F7 = DM(-13, I3);
      F9 = F6 * F10, F8 = DM(-13, I2);
      F15 = F0 * F5, F13 = F11 - F13;
      F11 = F2 * F4, F15 = F9 - F15;
      F11 = F1 * F7, F12 = F11 + F12;
      F9 = F3 * F7, F8 = F8 + F12;
      F10 = F5 * F10, DM(1, I1) = F12;
      F1 = F15 + F9;
      F14 = F10 + F14, DM(5, I1) = F1;
      F6 = F8 + F14, DM(6, I1) = F14;
      F8 = F13 + F11, DM(-13, I2) = F6;
      DM(0, I1) = R8;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_tail.;
wr_uslt_sub_k_tail.:
      R7 = DM(-16, I1);
      R2 = DM(-7, I2);
      F0 = F2 * F7, F4 = DM(-6, I2);
      F10 = F0 * F4, F14 = DM(-16, I3);
      F7 = F14 + F10, F14 = DM(-4, I2);
      F0 = F7 - F14, F3 = DM(-31, I2);
      F12 = F3 * F0, F6 = DM(-5, I2);
      R1 = DM(-32, I2);
      F10 = F1 * F6, F5 = DM(-28, I2);
      F12 = F10 + F12, F11 = DM(-27, I2);
      F9 = F12 * F5, F15 = DM(-29, I2);
      F8 = F9 * F11, F13 = DM(-21, I2);
      F10 = F7 * F15, F9 = DM(-19, I2);
      F7 = F10 + F8, F8 = DM(-20, I2);
      F10 = F7 * F13, F7 = DM(-11, I2);
      F10 = MAX(F10, F9), F13 = DM(-12, I2);
      F10 = MIN(F10, F8), F9 = DM(-13, I2);
      F8 = F10 * F10, F15 = DM(-14, I2);
      F11 = F7 * F8, F5 = DM(-8, I2);
      F11 = F11 + F13, F7 = DM(-9, I2);
      F11 = F11 * F8;
      F11 = F11 + F9, F13 = DM(-15, I2);
      F11 = F11 * F8, F9 = DM(-16, I2);
      F11 = F11 + F15;
      R15 = R5 - R11;
      F5 = F11 * F15;
      F5 = F7 - F5, F1 = DM(-24, I3);
      F5 = F15 * F5;
      F15 = F13 * F8, F4 = DM(-17, I2);
      F15 = F15 + F9;
      F9 = F11 * F5, F13 = DM(-2, I2);
      F15 = F15 * F8, F2 = DM(-26, I2);
      F9 = F7 - F9, F14 = DM(-3, I2);
      F5 = F5 * F9, F9 = DM(-10, I2);
      F1 = ABS F1;
      F15 = F15 + F4;
      F8 = F15 * F8, F15 = DM(-23, I2);
      F11 = F11 * F5, F4 = DM(-18, I2);
      F1 = F1 * F2;
      F1 = MIN(F1, F9), F2 = DM(-30, I2);
      F9 = F15 - F13;
      F8 = F8 + F4, F15 = DM(-4, I2);
      F4 = F3 * F6;
      F11 = F7 - F11, F3 = DM(-22, I2);
      F1 = F1 - F14, F7 = DM(-25, I2);
      F5 = F5 * F11, F11 = DM(-24, I2);
      F0 = F2 * F0;
      F4 = F15 + F4;
      F10 = F10 * F8, F8 = DM(-1, I2);
      F9 = F9 * F3;
      F9 = F1 * F7, F13 = F9 + F13;
      F4 = F4 + F0;
      F1 = F1 * F11;
      F0 = F10 * F5;
      F10 = F4 + F4;
      F9 = F14 + F9;
      F5 = F12 + F12;
      F14 = F14 + F1, F1 = DM(-15, I1);
      F12 = F0 * F13, F4 = DM(-7, I2);
      F1 = F1 * F4, F8 = F8 + F12, DM(0, I0) = F12;
      F15 = F10 - F15, F10 = DM(-15, I3);
      F14 = MAX(F9, F14), F0 = DM(-6, I2);
      F5 = F5 - F6, F6 = DM(-31, I2);
      F12 = F1 * F0, F1 = DM(-32, I2);
      F12 = F1 * F5, F10 = F10 + F12, F9 = DM(-28, I2);
      F1 = F10 - F15, F0 = DM(-27, I2);
      F4 = F6 * F1, F7 = DM(-29, I2);
      F12 = F12 + F4, F4 = DM(-21, I2);
      F11 = F12 * F9, F3 = DM(-19, I2);
      F11 = F11 * F0, F9 = DM(-20, I2);
      F10 = F10 * F7, F0 = DM(-11, I2);
      F10 = F10 + F11, F11 = DM(-12, I2);
      F10 = F10 * F4, F7 = DM(-13, I2);
      F10 = MAX(F10, F3);
      F10 = MIN(F10, F9), F3 = DM(-14, I2);
      F9 = F10 * F10, F4 = DM(-8, I2);
      F2 = F0 * F9;
      F2 = F2 + F11, F0 = DM(-9, I2);
      F2 = F2 * F9;
      F2 = F2 + F7, F11 = DM(-15, I2);
      F2 = F2 * F9, F7 = DM(-16, I2);
      F2 = F2 + F3;
      R3 = R4 - R2, F6 = DM(-23, I3);
      F4 = F2 * F3;
      F4 = F0 - F4;
      F4 = F3 * F4, F3 = DM(-17, I2);
      F6 = F11 * F9;
      F6 = F6 + F7, F11 = DM(-23, I3);
      F11 = F2 * F4, F7 = ABS F11;
      F6 = F6 * F9;
      F11 = F0 - F11;
      F6 = F6 + F3;
      F4 = F4 * F11, F11 = DM(-26, I2);
      F9 = F6 * F9, F6 = DM(-31, I2);
      F2 = F2 * F4, F3 = DM(-10, I2);
      F7 = F7 * F11;
      F2 = F0 - F2, F11 = DM(-23, I2);
      F2 = F2 * F4, F4 = F11 - F13, F0 = DM(-18, I2);
      F11 = F6 * F5;
      F7 = MIN(F7, F3), F6 = DM(-30, I2);
      F11 = F1 * F6, F1 = F11 + F15, F3 = DM(-22, I2);
      F9 = F9 + F0, F6 = DM(-24, I2);
      F7 = F7 - F14, F0 = DM(-25, I2);
      F9 = F10 * F9;
      F10 = F4 * F3;
      F10 = F0 * F7, F13 = F10 + F13;
      F7 = F7 * F6;
      F11 = F1 + F11;
      F2 = F9 * F2;
      F1 = F2 * F13;
      F9 = F11 + F11, DM(1, I0) = F1;
      F2 = F14 + F7, F4 = DM(-14, I1);
      F11 = F12 + F12, F7 = DM(-7, I2);
      F10 = F14 + F10, F12 = DM(-6, I2);
      F5 = F11 - F5, F11 = DM(-14, I3);
      F15 = F9 - F15;
      F14 = MAX(F10, F2), F2 = DM(-31, I2);
      F8 = F8 + F1, F1 = DM(-32, I2);
      F4 = F7 * F4, F9 = DM(-28, I2);
      F10 = F4 * F12, F4 = DM(-27, I2);
      F11 = F11 + F10, F10 = DM(-29, I2);
      F12 = F1 * F5, F7 = F11 - F15;
      F1 = F2 * F7, F6 = DM(-21, I2);
      F12 = F12 + F1, F1 = DM(-19, I2);
      F0 = F12 * F9, F3 = DM(-20, I2);
      F0 = F0 * F4, F9 = DM(-11, I2);
      F11 = F11 * F10, F4 = DM(-12, I2);
      F0 = F11 + F0;
      F11 = F0 * F6, F0 = DM(-13, I2);
      F11 = MAX(F11, F1);
      F11 = MIN(F11, F3), F1 = DM(-14, I2);
      F3 = F11 * F11, F6 = DM(-8, I2);
      F10 = F9 * F3;
      F10 = F10 + F4, F9 = DM(-9, I2);
      F10 = F10 * F3;
      F10 = F10 + F0, F4 = DM(-15, I2);
      F10 = F10 * F3;
      F10 = F10 + F1, F0 = DM(-16, I2);
      R1 = R6 - R10, F2 = DM(-22, I3);
      F6 = F10 * F1;
      F6 = F9 - F6;
      F6 = F1 * F6, F1 = DM(-17, I2);
      F1 = F4 * F3;
      F4 = F10 * F6;
      F1 = F1 + F0;
      F1 = F1 * F3, F0 = DM(-17, I2);
      F4 = F9 - F4;
      F2 = ABS F2, F9 = DM(-26, I2);
      F1 = F1 + F0;
      F6 = F6 * F4, F4 = DM(-10, I2);
      F2 = F2 * F9, F0 = DM(-31, I2);
      F10 = F10 * F6, F9 = DM(-9, I2);
      F3 = F1 * F3, F1 = DM(-23, I2);
      F2 = MIN(F2, F4);
      F4 = F0 * F5;
      F10 = F9 - F10, F0 = DM(-18, I2);
      F9 = F1 - F13;
      F3 = F3 + F0, F1 = DM(-30, I2);
      F7 = F1 * F7, F0 = DM(-22, I2);
      F2 = F2 - F14, F1 = DM(-25, I2);
      F9 = F9 * F0;
      F4 = F15 + F4, F0 = DM(-24, I2);
      F3 = F11 * F3;
      F6 = F6 * F10;
      F6 = F3 * F6, F13 = F9 + F13;
      F9 = F2 * F1;
      F11 = F2 * F0;
      F10 = F4 + F7;
      F9 = F14 + F9;
      F10 = F10 + F10;
      F3 = F6 * F13;
      F14 = F14 + F11, DM(2, I0) = F3;
      F11 = F12 + F12, F4 = DM(-13, I1);
      F12 = MAX(F9, F14), F2 = DM(-7, I2);
      F7 = F2 * F4, F14 = F10 - F15, F4 = DM(-6, I2);
      F8 = F8 + F3, F9 = DM(-13, I3);
      F5 = F11 - F5, F3 = DM(-32, I2);
      F15 = F7 * F4, F6 = DM(-28, I2);
      F9 = F3 * F5, F11 = F9 + F15, F3 = DM(-31, I2);
      F7 = F11 - F14, F4 = DM(-29, I2);
      F15 = F3 * F7, F2 = DM(-27, I2);
      F15 = F9 + F15, F10 = DM(-21, I2);
      F6 = F15 * F6, F9 = DM(-19, I2);
      F11 = F11 * F4, F4 = DM(-20, I2);
      F2 = F6 * F2, F6 = DM(-11, I2);
      F2 = F11 + F2, F11 = DM(-12, I2);
      F10 = F2 * F10, F2 = DM(-13, I2);
      F10 = MAX(F10, F9);
      F4 = MIN(F10, F4), F10 = DM(-14, I2);
      F9 = F4 * F4, F0 = DM(-8, I2);
      F6 = F6 * F9;
      F6 = F6 + F11, F11 = DM(-9, I2);
      F6 = F6 * F9;
      F6 = F6 + F2, F2 = DM(-15, I2);
      F6 = F6 * F9, F1 = DM(-16, I2);
      F6 = F6 + F10;
      R0 = R0 - R6;
      F10 = F6 * F0;
      F10 = F11 - F10, F3 = DM(-21, I3);
      F0 = F0 * F10, F10 = DM(-17, I2);
      F2 = F2 * F9;
      F1 = F2 + F1;
      F2 = F6 * F0;
      F1 = F1 * F9;
      F2 = F11 - F2;
      F0 = F0 * F2, F2 = DM(-26, I2);
      F1 = F1 + F10, F10 = DM(-31, I2);
      F3 = ABS F3;
      F9 = F1 * F9, F1 = DM(-18, I2);
      F6 = F6 * F0;
      F2 = F3 * F2, F3 = DM(-10, I2);
      F10 = F10 * F5;
      F1 = F9 + F1, F9 = DM(-23, I2);
      F4 = F1 * F4, F1 = F9 - F13, F9 = DM(-30, I2);
      F2 = MIN(F2, F3), F3 = DM(-22, I2);
      F6 = F11 - F6, F11 = DM(-25, I2);
      F0 = F0 * F6, F10 = F10 + F14;
      F2 = F2 - F12, F6 = DM(-24, I2);
      F7 = F9 * F7;
      F9 = F1 * F3;
      F9 = F2 * F6, F3 = F9 + F13;
      F6 = F0 * F4, F13 = F9 + F12;
      F9 = F2 * F11;
      F12 = F3 * F6, F9 = F9 + F12;
      F10 = F10 + F7;
      F11 = F10 + F10, DM(-2, I2) = F3;
      F10 = F15 + F15, DM(3, I0) = F12;
      F9 = MAX(F9, F13);
      F3 = F8 + F12, DM(-3, I2) = F9;
      F12 = F10 - F5, DM(-1, I2) = F3;
      F2 = F11 - F14, DM(-5, I2) = F12;
      DM(-4, I2) = R2;
      JUMP (M14, I12);
.GLOBAL wr_uslt_sub_k_bub1.;
wr_uslt_sub_k_bub1.:
      R14 = DM(12, I1);
      R0 = DM(-4, I2);
      F10 = F14 + F0, F13 = DM(-2, I2);
      F6 = MIN(F10, F13), F7 = DM(-3, I2);
      F12 = F7 * F6, F15 = DM(4, I2);
      F1 = F15 + F12, F2 = DM(0, I1);
      F5 = F2 * F1, F12 = DM(8, I1);
      F9 = F5 * F0, F7 = DM(9, I2);
      F11 = F12 + F9, F2 = DM(5, I2);
      R1 = TRUNC F11, F8 = DM(6, I2);
      R15 = R15 - R15;                  // 0
      F14 = FLOAT R1 BY R15, F6 = DM(7, I2);
      F0 = F11 - F14, F5 = DM(8, I2);
      F9 = F7 * F0, F11 = DM(15, I2);
      F14 = F9 * F2, F3 = DM(14, I2);
      F14 = F14 + F8, F13 = DM(13, I2);
      R1 = TRUNC F14, F14 = DM(12, I2);
      F1 = FLOAT R1 BY R15, F15 = DM(11, I2);
      F12 = F1 * F6, F6 = DM(10, I2);
      F12 = F1 * F5, F9 = F9 - F12, F1 = DM(4, I1);
      F4 = F9 - F12, F9 = DM(-8, I0);
      F12 = F4 * F2, F4 = DM(-1, I2);
      F8 = F1 * F4, F4 = F8 - F12, DM(12, I1) = F10;
      F11 = F11 - F12, DM(8, I1) = F0;
      F10 = MIN(F12, F4), DM(4, I1) = F8;
      F2 = MAX(F10, F11);
      F0 = F2 * F7;
      F5 = F0 * F0;
      F10 = F3 * F5;
      F3 = F0 * F5, F2 = F10 + F13;
      F8 = F2 * F5;
      F2 = F8 + F14;
      F8 = F2 * F5;
      F2 = F8 + F15;
      F13 = F2 * F5;
      F5 = F13 + F6;
      F15 = F3 * F5;
      F6 = F0 + F15;
      F15 = F1 * F6;
      F13 = F9 + F15;
      DM(-8, I0) = R13;
      JUMP (M14, I12);
